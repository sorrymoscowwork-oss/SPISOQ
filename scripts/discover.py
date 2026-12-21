#!/usr/bin/env python3
"""Fetch configured RSS/Atom feeds and maintain a deduplicated editorial candidate queue."""
import json, os, re, sys, hashlib
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCES=json.loads((ROOT/'data/sources.json').read_text())['sources']
OUT=ROOT/'data/candidates.json'
NOW=datetime.now(timezone.utc)
LOCAL=NOW.astimezone(ZoneInfo('Africa/Cairo'))
# GitHub cron runs at both possible UTC offsets; publish/discovery only at 10:00 Cairo.
if os.getenv('GITHUB_ACTIONS') == 'true' and os.getenv('FORCE_DISCOVERY') != 'true' and LOCAL.hour != 10:
    print(f"Skip: Cairo time is {LOCAL:%Y-%m-%d %H:%M}; expected 10:xx.")
    sys.exit(0)

def text(el, names):
    for name in names:
        v=el.find(name)
        if v is not None and v.text: return v.text.strip()
    return ''

def parse_date(value):
    if not value: return None
    try:
        d=parsedate_to_datetime(value)
        if d.tzinfo is None: d=d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).isoformat()
    except Exception: pass
    try:
        return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc).isoformat()
    except Exception: return None

def parse_feed(body):
    root=ET.fromstring(body)
    items=[]
    # RSS
    for item in root.findall('.//item'):
        title=text(item,['title']); link=text(item,['link']); summary=text(item,['description','{http://purl.org/rss/1.0/modules/content/}encoded'])
        date=text(item,['pubDate','{http://purl.org/dc/elements/1.1/}date'])
        if title and link: items.append((title,link,summary,date))
    # Atom
    ns={'a':'http://www.w3.org/2005/Atom'}
    if not items:
        for item in root.findall('.//a:entry',ns):
            title=text(item,['{http://www.w3.org/2005/Atom}title'])
            link=''
            for l in item.findall('a:link',ns):
                if l.attrib.get('rel','alternate')=='alternate': link=l.attrib.get('href',''); break
            summary=text(item,['{http://www.w3.org/2005/Atom}summary','{http://www.w3.org/2005/Atom}content'])
            date=text(item,['{http://www.w3.org/2005/Atom}published','{http://www.w3.org/2005/Atom}updated'])
            if title and link: items.append((title,link,summary,date))
    return items

existing=[]
if OUT.exists():
    try: existing=json.loads(OUT.read_text()).get('candidates',[])
    except Exception: existing=[]
by_url={x.get('url'):x for x in existing if x.get('url')}
results=[]
for source in SOURCES:
    if not source.get('active') or not source.get('rss'): continue
    try:
        req=Request(source['rss'],headers={'User-Agent':'SPISOQ-EditorialBot/1.0 (+https://spisoq.com)','Accept':'application/rss+xml, application/atom+xml, application/xml, text/xml'})
        with urlopen(req,timeout=18) as response: body=response.read(3_000_000)
        entries=parse_feed(body)
        for title,link,summary,date in entries[:15]:
            published=parse_date(date)
            # Keep only recent-ish feed entries; undated entries remain available for manual review.
            if published:
                age=(NOW-datetime.fromisoformat(published)).total_seconds()/86400
                if age > 30: continue
            uid=hashlib.sha256(link.encode()).hexdigest()[:16]
            item={'id':uid,'title':re.sub(r'\s+',' ',title),'url':link,'summary':re.sub(r'<[^>]+>',' ',summary)[:700],
                  'published_at':published,'source_id':source['id'],'source_name':source['name'],'source_url':source['url'],
                  'priority':source['priority'],'region':source.get('region','Unknown'),'categories':source.get('categories',[]),
                  'status':by_url.get(link,{}).get('status','new')}
            by_url[link]=item
        results.append({'source':source['id'],'status':'ok','items':len(entries)})
    except Exception as e:
        results.append({'source':source['id'],'status':'error','error':str(e)[:240]})

# Sort newest first, then A/B/C. Keep queue bounded and preserve editorial decisions.
rank={'A':0,'B':1,'C':2}
items=sorted(by_url.values(),key=lambda x:(rank.get(x.get('priority'),9),x.get('published_at') or ''),reverse=False)[:500]
# Within each tier, newest items appear first.
items.sort(key=lambda x:(rank.get(x.get('priority'),9),x.get('published_at') or ''), reverse=False)
# Sort date descending inside each tier without allowing newer C-tier items to outrank A-tier work.
items=[]
for tier in ('A','B','C'):
    items.extend(sorted((x for x in by_url.values() if x.get('priority')==tier), key=lambda x:x.get('published_at') or '', reverse=True))
items.extend(x for x in by_url.values() if x.get('priority') not in ('A','B','C'))
items=items[:500]
payload={'updated_at':NOW.isoformat(),'local_time':LOCAL.isoformat(),'candidate_count':len(items),'feed_results':results,'candidates':items}
OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
print(f"Fetched {len(results)} feeds; {sum(x['status']=='ok' for x in results)} successful; queue: {len(items)} candidates.")
