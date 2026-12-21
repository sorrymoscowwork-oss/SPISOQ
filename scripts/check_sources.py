#!/usr/bin/env python3
"""Check SPISOQ source homepages and candidate RSS/Atom feeds concurrently."""
import concurrent.futures
import datetime
import json
import pathlib
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'data/sources.json').read_text())
TIMEOUT = 10
MAX_BYTES = 3_000_000
WORKERS = 12
ATOM = '{http://www.w3.org/2005/Atom}'
DC_DATE = '{http://purl.org/dc/elements/1.1/}date'

class Redirect308Handler(urllib.request.HTTPRedirectHandler):
    def http_error_308(self, req, fp, code, msg, headers):
        return self.http_error_302(req, fp, code, msg, headers)

OPENER = urllib.request.build_opener(Redirect308Handler())


def check(task):
    source, kind, url = task
    row = {'id': source['id'], 'name': source['name'], 'kind': kind,
           'url': url, 'status': 'ERROR', 'http_status': None,
           'items': 0, 'latest_title': '', 'latest_updated': '', 'detail': ''}
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (compatible; SPISOQ-SourceChecker/1.1; +https://spisoq.com)',
            'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml, text/html, */*'
        })
        with OPENER.open(req, timeout=TIMEOUT) as response:
            row['http_status'] = response.status
            body = response.read(MAX_BYTES)
            row['final_url'] = response.geturl()
        if kind == 'rss':
            root = ET.fromstring(body)
            items = root.findall('.//item')
            if not items:
                items = root.findall('.//' + ATOM + 'entry')
            row['items'] = len(items)
            if items:
                latest = items[0]
                title = latest.find('title')
                if title is None:
                    title = latest.find(ATOM + 'title')
                updated = next((node for node in [latest.find('pubDate'), latest.find('published'),
                           latest.find('updated'), latest.find(ATOM + 'published'),
                           latest.find(ATOM + 'updated'), latest.find(DC_DATE)] if node is not None), None)
                row['latest_title'] = (''.join(title.itertext()).strip() if title is not None else '')[:240]
                row['latest_updated'] = (''.join(updated.itertext()).strip() if updated is not None else '')[:100]
                row['status'] = 'OK'
            else:
                row['status'] = 'EMPTY_OR_UNKNOWN'
        else:
            row['status'] = 'OK'
    except urllib.error.HTTPError as exc:
        row['http_status'] = exc.code
        row['detail'] = str(exc)[:240]
        row['status'] = 'BLOCKED' if exc.code in (401, 403) else ('RATE_LIMITED' if exc.code == 429 else ('NOT_FOUND' if exc.code == 404 else 'HTTP_ERROR'))
    except Exception as exc:
        row['detail'] = f'{type(exc).__name__}: {exc}'[:240]
        if 'timed out' in str(exc).lower(): row['status'] = 'TIMEOUT'
        elif 'ssl' in str(exc).lower(): row['status'] = 'TLS_ERROR'
        elif isinstance(exc, ET.ParseError): row['status'] = 'INVALID_OR_TRUNCATED_FEED'
        elif isinstance(exc, OSError): row['status'] = 'NETWORK_ERROR'
    return row


tasks = []
for source in DATA['sources']:
    tasks.append((source, 'site', source['url']))
    if source.get('rss'):
        tasks.append((source, 'rss', source['rss']))

with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
    results = list(pool.map(check, tasks))

counts = {}
for row in results:
    counts[row['status']] = counts.get(row['status'], 0) + 1
report = {
    'checked_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'source_count': len(DATA['sources']),
    'rss_candidate_count': sum(bool(s.get('rss')) for s in DATA['sources']),
    'check_count': len(results), 'workers': WORKERS, 'timeout_seconds': TIMEOUT,
    'summary': counts, 'checks': results
}
report_dir = ROOT / 'reports'
report_dir.mkdir(exist_ok=True)
(report_dir / 'source-check.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(f"Checked {len(results)} endpoints for {len(DATA['sources'])} sources using {WORKERS} workers.")
for status, count in sorted(counts.items()):
    print(f'{status}: {count}')
print('\nRSS candidate results:')
for row in results:
    if row['kind'] == 'rss':
        print(f"{row['status']:18} HTTP={str(row['http_status']):>3} items={row['items']:>4} {row['name']} — {row['detail']}")
print('\nReport: reports/source-check.json')
