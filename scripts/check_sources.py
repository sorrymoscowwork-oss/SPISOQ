#!/usr/bin/env python3
"""Check SPISOQ source homepages and candidate RSS/Atom feeds."""
import json, urllib.request, urllib.error, xml.etree.ElementTree as ET, pathlib, datetime
ROOT=pathlib.Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'data/sources.json').read_text())
results=[]
for s in data['sources']:
    for kind,url in [('site',s['url']),('rss',s.get('rss'))]:
        if not url: continue
        row={'id':s['id'],'name':s['name'],'kind':kind,'url':url,'status':'ERROR','http_status':None,'items':0,'detail':''}
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'SPISOQ-SourceChecker/1.0 (+https://spisoq.com)'})
            with urllib.request.urlopen(req,timeout=18) as r:
                body=r.read(500000); row['http_status']=r.status
                if kind=='rss':
                    root=ET.fromstring(body)
                    row['items']=len(root.findall('.//item'))+len(root.findall('.//{http://www.w3.org/2005/Atom}entry'))
                    row['status']='OK' if row['items'] else 'EMPTY_OR_UNKNOWN'
                else: row['status']='OK'
        except urllib.error.HTTPError as e: row['http_status']=e.code; row['detail']=str(e)
        except Exception as e: row['detail']=str(e)[:240]
        results.append(row)
report={'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_count':len(data['sources']),'checks':results}
(ROOT/'reports/source-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for r in results:
    print(f"{r['status']:18} {r['kind']:4} {r['name'][:28]:28} HTTP={r['http_status']} items={r['items']} {r['detail']}")
print(f"\nSources: {len(data['sources'])}; checks: {len(results)}; report: reports/source-check.json")
