#!/usr/bin/env python3
"""Build article pages and the homepage index from approved multilingual story JSON."""
import json, html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
articles=[]
for p in sorted((ROOT/'data/articles').glob('*.json')):
    a=json.loads(p.read_text())
    slug=a['slug']; en=a['translations']['en']
    articles.append({'slug':slug,'date':a['date'],'category':a.get('category','Culture'),'title':en['title'],'dek':en['dek'],'url':f"/articles/{slug}.html"})
    langs=['en','ru','fr','it','de','es']
    source_links=[(a.get('source_name',''),a['source_url'])]+[(x['name'],x['url']) for x in a.get('additional_sources',[])]
    source_html=''.join('<p>'+html.escape(name)+' — <a href="'+html.escape(url,quote=True)+'" target="_blank" rel="noopener">Read the original report ↗</a></p>' for name,url in source_links)
    opts=''.join(f'<option value="{l}">{l.upper()}</option>' for l in langs)
    page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#fff"><title>{html.escape(en['title'])} — SPISOQ</title><meta name="description" content="{html.escape(en['dek'])}"><link rel="stylesheet" href="/style.css?v=shared-fixed-logo"></head><body><header class="site-header"><a href="/" aria-label="SPISOQ home"><img class="site-logo" src="/spisoq-logo.svg" alt="SPISOQ by PRYCOT"></a></header><main class="article-wrap"><div class="article-meta"><span id="category">{html.escape(a.get('category','Culture'))}</span><span>{html.escape(a['date'])}</span><label class="language">LANGUAGE <select id="language">{opts}</select></label></div><h1 id="title">{html.escape(en['title'])}</h1><p class="article-dek" id="dek">{html.escape(en['dek'])}</p><div class="article-byline">SPISOQ EDITORIAL · {html.escape(a.get('region','Global'))}</div><div id="body" class="article-body">{''.join('<p>'+html.escape(x)+'</p>' for x in en['body'])}</div><aside class="source-note"><strong>Sources & further reading</strong>{source_html}</aside></main><footer class="site-footer">SPISOQ · Independent culture, closely observed.</footer><script>const T={json.dumps(a['translations'],ensure_ascii=False)};const S=document.getElementById('language');function setLang(l){{const t=T[l]||T.en;document.documentElement.lang=l;document.getElementById('title').textContent=t.title;document.getElementById('dek').textContent=t.dek;document.getElementById('body').innerHTML=t.body.map(p=>'&lt;p&gt;'+p.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')+'&lt;/p&gt;').join('').replaceAll('&lt;p&gt;','<p>').replaceAll('&lt;/p&gt;','</p>');}}S.addEventListener('change',()=>setLang(S.value));</script></body></html>'''
    (ROOT/'articles'/f'{slug}.html').write_text(page)
articles.sort(key=lambda item:item['date'], reverse=True)
(ROOT/'data/articles-index.json').write_text(json.dumps({'articles':articles},ensure_ascii=False,indent=2)+'\n')
print(f'Built {len(articles)} article pages.')
