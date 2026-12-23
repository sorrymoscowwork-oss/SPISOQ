#!/usr/bin/env python3
"""Build SPISOQ's static pages, search metadata, feeds and discovery files."""
import html, json
from datetime import datetime, timezone
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://spisoq.com'
LANGS = ['en', 'ru', 'fr', 'it', 'de', 'es']
articles = []
EXPECTED_LANGS = {'en', 'ru', 'fr', 'it', 'de', 'es'}

# Fail the build early if an editorial JSON file is malformed or incomplete.
def validate_content():
    seen_slugs = set()
    for path in sorted((ROOT / 'data/articles').glob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except Exception as exc:
            raise SystemExit(f"Invalid JSON in {path.relative_to(ROOT)}: {exc}")
        required = {'slug', 'date', 'source_url', 'translations'}
        missing = required - data.keys()
        if missing:
            raise SystemExit(f"{path.name}: missing required fields: {', '.join(sorted(missing))}")
        slug = data['slug']
        if not isinstance(slug, str) or not slug or not all(ch.islower() or ch.isdigit() or ch == '-' for ch in slug) or slug.startswith('-') or slug.endswith('-') or '--' in slug:
            raise SystemExit(f"{path.name}: slug must be lowercase words separated by single hyphens")
        if path.stem != slug:
            raise SystemExit(f"{path.name}: filename must match slug '{slug}'")
        if slug in seen_slugs:
            raise SystemExit(f"Duplicate article slug: {slug}")
        seen_slugs.add(slug)
        try:
            datetime.strptime(data['date'], '%Y-%m-%d')
        except (TypeError, ValueError):
            raise SystemExit(f"{path.name}: date must use YYYY-MM-DD")
        if not isinstance(data['source_url'], str) or not data['source_url'].startswith(('https://', 'http://')):
            raise SystemExit(f"{path.name}: source_url must be an HTTP(S) URL")
        translations = data['translations']
        if not isinstance(translations, dict) or set(translations) != EXPECTED_LANGS:
            raise SystemExit(f"{path.name}: translations must contain exactly EN, RU, FR, IT, DE and ES")
        paragraph_counts = set()
        for lang in sorted(EXPECTED_LANGS):
            item = translations[lang]
            if not isinstance(item, dict) or not all(isinstance(item.get(key), str) and item[key].strip() for key in ('title', 'dek')):
                raise SystemExit(f"{path.name}: {lang} title and dek must be non-empty strings")
            body = item.get('body')
            if not isinstance(body, list) or not body or not all(isinstance(p, str) and p.strip() for p in body):
                raise SystemExit(f"{path.name}: {lang} body must be a non-empty array of paragraphs")
            paragraph_counts.add(len(body))
        if len(paragraph_counts) != 1:
            raise SystemExit(f"{path.name}: all six translations must have the same paragraph count")
        sources = data.get('additional_sources', [])
        if not isinstance(sources, list):
            raise SystemExit(f"{path.name}: additional_sources must be an array")
        for source in sources:
            if not isinstance(source, dict) or not isinstance(source.get('name'), str) or not source['name'].strip() or not isinstance(source.get('url'), str) or not source['url'].startswith(('https://', 'http://')):
                raise SystemExit(f"{path.name}: each additional source needs a name and HTTP(S) URL")
    print(f"Validated {len(seen_slugs)} editorial JSON files and all six language versions.")

validate_content()

for path in sorted((ROOT / 'data/articles').glob('*.json')):
    data = json.loads(path.read_text(encoding='utf-8'))
    slug = data['slug']
    en = data['translations']['en']
    url = f'{BASE}/articles/{slug}.html'
    articles.append({
        'slug': slug, 'date': data['date'], 'category': data.get('category', 'Culture'),
        'title': en['title'], 'dek': en['dek'], 'url': f'/articles/{slug}.html',
        'absolute_url': url, 'source_name': data.get('source_name', ''),
        'source_url': data['source_url'], 'region': data.get('region', 'Global'),
        'translations': data['translations'], 'additional_sources': data.get('additional_sources', [])
    })
    esc = html.escape
    source_links = [(data.get('source_name', ''), data['source_url'])] + [(x['name'], x['url']) for x in data.get('additional_sources', [])]
    source_html = ''.join(f'<p>{esc(name)} — <a href="{esc(link, quote=True)}" target="_blank" rel="noopener noreferrer">Read the original report ↗</a></p>' for name, link in source_links)
    opts = ''.join(f'<option value="{lang}">{lang.upper()}</option>' for lang in LANGS)
    body_html = ''.join(f'<p>{esc(paragraph)}</p>' for paragraph in en['body'])
    title = esc(en['title'])
    dek = esc(en['dek'])
    category = esc(data.get('category', 'Culture'))
    date = esc(data['date'])
    canonical = url
    schema = {
        '@context': 'https://schema.org', '@type': 'Article',
        'mainEntityOfPage': {'@type': 'WebPage', '@id': canonical},
        'headline': en['title'], 'description': en['dek'],
        'datePublished': data['date'], 'dateModified': data['date'],
        'inLanguage': 'en', 'articleSection': data.get('category', 'Culture'),
        'author': {'@type': 'Organization', 'name': 'SPISOQ Editorial'},
        'publisher': {'@type': 'Organization', 'name': 'SPISOQ', 'url': BASE},
        'isPartOf': {'@type': 'Periodical', 'name': 'SPISOQ', 'issn': None},
        'citation': [x['url'] for x in [{'url': data['source_url']}] + data.get('additional_sources', [])]
    }
    schema['isPartOf'].pop('issn')
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#fff">
<title>{title} — SPISOQ</title><meta name="description" content="{dek}"><meta name="robots" content="index,follow,max-image-preview:none"><link rel="canonical" href="{canonical}">
<meta property="og:type" content="article"><meta property="og:site_name" content="SPISOQ"><meta property="og:title" content="{title}"><meta property="og:description" content="{dek}"><meta property="og:url" content="{canonical}"><meta property="article:published_time" content="{date}"><meta property="article:section" content="{category}">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{dek}">
<link rel="alternate" type="application/rss+xml" title="SPISOQ — Latest stories" href="{BASE}/feed.xml"><link rel="stylesheet" href="/style.css?v=seo-20261221">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False, separators=(',', ':'))}</script></head><body><div id="spisoq-launch-splash" aria-hidden="true"><img src="/spisoq-launch-logo.svg" alt=""></div><div id="site-header"></div><script src="/header.js?v=pwa-update-20261223" defer></script>
<main class="article-wrap"><div class="article-meta"><span id="category">{category}</span><time datetime="{date}">{date}</time><label class="language">LANGUAGE <select id="language">{opts}</select></label></div><h1 id="title">{title}</h1><p class="article-dek" id="dek">{dek}</p><div class="article-byline">SPISOQ EDITORIAL · {esc(data.get('region', 'Global'))}</div><div id="body" class="article-body">{body_html}</div><aside class="source-note"><strong>Sources &amp; further reading</strong>{source_html}</aside></main>
<footer class="site-footer">SPISOQ · Independent culture, closely observed.</footer><script>const T={json.dumps(data['translations'], ensure_ascii=False)};const S=document.getElementById('language');function setLang(l){{const t=T[l]||T.en;document.documentElement.lang=l;document.getElementById('title').textContent=t.title;document.getElementById('dek').textContent=t.dek;document.getElementById('body').innerHTML=t.body.map(p=>'<p>'+p.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')+'</p>').join('');}}S.addEventListener('change',()=>setLang(S.value));</script></body></html>'''
    (ROOT / 'articles' / f'{slug}.html').write_text(page, encoding='utf-8')

articles.sort(key=lambda x: (x['date'], x['slug']), reverse=True)
(ROOT / 'data/articles-index.json').write_text(json.dumps({'articles': [{k: a[k] for k in ['slug','date','category','title','dek','url']} for a in articles]}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

# Render the homepage's story text in the initial HTML (not only after JavaScript).
lead = articles[0] if articles else None
lead_html = ''
archive_html = ''
if lead:
    lead_html = f'<a class="lead-card lead-card-link" href="{lead["url"]}" aria-label="Read article: {html.escape(lead["title"], quote=True)}"><div class="lead-copy"><div class="card-category">{html.escape(lead["category"])} · {lead["date"]}</div><h1>{html.escape(lead["title"])}</h1><p>{html.escape(lead["dek"])}</p></div></a>'
    archive_html = ''.join(f'<a class="archive-card archive-card-link" href="{a["url"]}"><div class="card-category">{html.escape(a["category"])} · {a["date"]}</div><h2>{html.escape(a["title"])}</h2><p>{html.escape(a["dek"])}</p></a>' for a in articles[1:])
item_list = {'@context':'https://schema.org','@type':'CollectionPage','name':'SPISOQ — Independent Culture','description':'Independent culture, closely observed. A daily edition on music, art, film, design, technology and material culture.','url':BASE+'/', 'mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i,'url':a['absolute_url'],'name':a['title']} for i,a in enumerate(articles,1)]}}
home = f'''<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#fff"><style id="spisoq-launch-style">
html,body{{background:#fff}}
#spisoq-launch-splash{{display:none}}
html.spisoq-app-mode #spisoq-launch-splash{{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;overflow:hidden;background:#fff;pointer-events:none;animation:spisoq-splash-out .45s ease 2.05s forwards}}
#spisoq-launch-splash img{{display:block;width:min(100vw,760px);height:auto;max-height:100svh;object-fit:contain;animation:spisoq-logo-reveal 1.55s cubic-bezier(.2,.7,.2,1) both}}
@keyframes spisoq-logo-reveal{{0%{{opacity:0;filter:blur(24px);transform:scale(1.035)}}55%{{opacity:1;filter:blur(5px)}}100%{{opacity:1;filter:blur(0);transform:scale(1)}}}}
@keyframes spisoq-splash-out{{to{{opacity:0;visibility:hidden}}}}
@media(prefers-reduced-motion:reduce){{html.spisoq-app-mode #spisoq-launch-splash,html.spisoq-app-mode #spisoq-launch-splash img{{animation:none}}html.spisoq-app-mode #spisoq-launch-splash{{display:none}}}}
</style><script>try{{if(window.matchMedia('(display-mode: standalone)').matches||window.matchMedia('(display-mode: fullscreen)').matches||navigator.standalone===true){{document.documentElement.classList.add('spisoq-app-mode')}}}}catch(e){{}}</script><link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" sizes="180x180" href="/spisoq-app-icon-180-v8.png"><link rel="icon" type="image/png" sizes="192x192" href="/spisoq-app-icon-192-v8.png"><meta name="apple-mobile-web-app-title" content="SPISOQ"><meta name="apple-mobile-web-app-capable" content="yes"><title>SPISOQ — Independent Culture, Closely Observed</title><meta name="description" content="An independent daily culture journal covering music, art, film, design, technology and material culture. Closely observed, internationally minded."><meta name="robots" content="index,follow,max-image-preview:none"><link rel="canonical" href="{BASE}/"><meta property="og:type" content="website"><meta property="og:site_name" content="SPISOQ"><meta property="og:title" content="SPISOQ — Independent Culture, Closely Observed"><meta property="og:description" content="An independent daily culture journal covering music, art, film, design, technology and material culture."><meta property="og:url" content="{BASE}/"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="SPISOQ — Independent Culture"><meta name="twitter:description" content="Independent culture, closely observed."><link rel="alternate" type="application/rss+xml" title="SPISOQ — Latest stories" href="{BASE}/feed.xml"><link rel="stylesheet" href="/style.css?v=seo-20261221"><script type="application/ld+json">{json.dumps(item_list, ensure_ascii=False, separators=(',', ':'))}</script></head><body><div id="spisoq-launch-splash" aria-hidden="true"><img src="/spisoq-launch-logo.svg" alt=""></div><div id="site-header"></div><script src="/header.js?v=pwa-update-20261223" defer></script><main class="home-wrap"><div class="section-kicker">Independent culture · Daily edition</div><div id="lead">{lead_html}</div><section id="archive" class="archive" aria-label="Latest stories">{archive_html}</section></main><footer class="site-footer">SPISOQ · Independent culture, closely observed.</footer></body></html>'''
(ROOT / 'index.html').write_text(home, encoding='utf-8')

# XML sitemap with canonical, public HTML pages only.
urlset = Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
for loc, modified in [(BASE+'/', max([a['date'] for a in articles], default='2026-12-21'))] + [(a['absolute_url'], a['date']) for a in articles]:
    node = SubElement(urlset, 'url'); SubElement(node, 'loc').text = loc; SubElement(node, 'lastmod').text = modified
(ROOT / 'sitemap.xml').write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(urlset, encoding='utf-8'))
(ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n', encoding='utf-8')

# RSS 2.0 feed for readers and discovery systems.
rss = Element('rss', version='2.0'); channel = SubElement(rss, 'channel')
SubElement(channel, 'title').text = 'SPISOQ — Independent Culture'
SubElement(channel, 'link').text = BASE + '/'
SubElement(channel, 'description').text = 'Independent culture, closely observed.'
SubElement(channel, 'language').text = 'en'
for a in articles:
    item = SubElement(channel, 'item'); SubElement(item, 'title').text = a['title']; SubElement(item, 'link').text = a['absolute_url']; SubElement(item, 'guid', isPermaLink='true').text = a['absolute_url']; SubElement(item, 'description').text = a['dek']; SubElement(item, 'pubDate').text = datetime.strptime(a['date'], '%Y-%m-%d').replace(tzinfo=timezone.utc).strftime('%a, %d %b %Y 00:00:00 +0000')
(ROOT / 'feed.xml').write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(rss, encoding='utf-8'))

llms = '''# SPISOQ\n\n> SPISOQ is an independent daily culture journal. It publishes original editorial coverage of music, art, film, design, architecture, technology, photography as a subject, fashion, objects and material culture.\n\n- Canonical website: https://spisoq.com/\n- Articles: https://spisoq.com/sitemap.xml\n- RSS feed: https://spisoq.com/feed.xml\n- Editorial format: text-only articles; no editorial photographs or illustrations.\n- Languages currently available inside each article: English, Russian, French, Italian, German and Spanish. The canonical, indexable article URL currently serves English HTML; language switching is client-side.\n- Cite SPISOQ articles by their canonical article URL and preserve attribution.\n'''
(ROOT / 'llms.txt').write_text(llms, encoding='utf-8')
print(f'Built {len(articles)} article pages, static homepage, sitemap, robots.txt, RSS and llms.txt.')
