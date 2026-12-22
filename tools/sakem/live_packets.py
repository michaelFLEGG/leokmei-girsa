# -*- coding: utf-8 -*-
"""live_packets.py - הנוסח החי כפי שהמנהל רואה אותו, כחבילות סכם (22.12.2026). קריאה בלבד: כל בקשה שאינה GET נחסמת.

    python tools/sakem/live_packets.py --slug temurah [--b64]

לכל פרק: החבילה שהכפתור "סכם פרק" בונה עכשיו מן הדף החי. לכל עבודה פתוחה של המסכת: ההכרעות שבשרת.
--b64: הכול ביומן ההרצה, דחוס (שורות PKT), לשיחת ענן שאינה מגיעה לאתר."""
import argparse, base64, gzip, json, os, sys, urllib.parse, urllib.request
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser()
ap.add_argument('--slug', required=True)
ap.add_argument('--b64', action='store_true')
ap.add_argument('--out', default='')
a = ap.parse_args()
API = 'https://leokmei-suggest.m7654301.workers.dev'
KEY = os.environ.get('LEOKMEI_ADMIN_KEY', '')
if not KEY:
    sys.exit('עצירה: אין מפתח מנהל')
caps, blocked = [], []


def get(u):
    q = urllib.request.Request(API + u, headers={'x-admin-key': KEY, 'user-agent': 'leokmei-sakem'})
    return json.load(urllib.request.urlopen(q, timeout=60))


jobs = get('/sakem/jobs?slug=' + a.slug).get('items') or []
dec = {j['jid']: get('/sakem/out?jid=' + urllib.parse.quote(j['jid'])).get('dec') or {} for j in jobs if j.get('st') == 'ready'}


def route(r):
    q = r.request
    if q.method in ('GET', 'OPTIONS'):
        return r.continue_()
    if '/sakem/job' in q.url:
        caps.append(json.loads(q.post_data))
    else:
        blocked.append(q.method + ' ' + q.url.split('?')[0])
    return r.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'}, body='{"ok":true}')


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('PRINT_CHROMIUM') or None)
    # כמבקר, ולא כמנהל: הדף של המנהל מושך את העריכות בבקשת PUT /edits, וזו נחסמת כאן. המבקר מקבל אותן מ-/live
    pg = b.new_context(viewport={'width': 1400, 'height': 900}).new_page()
    pg.route('**/*', route)
    pg.on('dialog', lambda d: d.accept())
    pg.goto('https://leokmei.com/' + a.slug + '.html', wait_until='networkidle', timeout=180000)
    pg.wait_for_function("()=>!!window.skpAuto&&!!skpAuto.enqueue", timeout=120000)

    # שתי לכידות רצופות זהות = הדף סיים להחיל את העריכות
    def grab():
        caps.clear()
        for x in pg.evaluate("()=>skpAuto.sections()"):
            pg.evaluate("si=>skpAuto.enqueue(si,skpAuto.title(si),'seg')", x['si'])
        return json.dumps([x['packet']['units'] for x in caps], ensure_ascii=False, sort_keys=True)
    prev = None
    for k in range(6):
        pg.wait_for_timeout(8000)
        cur = grab()
        if cur == prev:
            break
        prev = cur
    else:
        sys.exit('עצירה: הנוסח בדף לא התייצב')
    b.close()
for x in caps:
    x['packet'].pop('hv', None)
    for q in x['packet'].get('pages') or []:
        q.pop('p', None)
R = {'slug': a.slug, 'jobs': jobs, 'dec': dec, 'packets': caps, 'blocked': blocked[:20]}
print(a.slug, len(caps), 'חבילות', {k: len(v) for k, v in dec.items()}, 'נחסמו', len(blocked))
if a.out:
    json.dump(R, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False)
if a.b64:
    t = base64.b64encode(gzip.compress(json.dumps(R, ensure_ascii=False).encode('utf-8'))).decode()
    for i in range(0, len(t), 4000):
        print('PKT', t[i:i + 4000])
