#!/usr/bin/env python3
"""סימני תוס' אחרי סבב בהירות: האם כותרת חדשה גנבה עוגן.
שימוש: tos_shift.py <מסכת> <אחרי.json (פלט read)>     הנוסח שלפני: ההזמנות ב-data/sakem/jobs-put/done
העוגן נמצא בדף לפי לשונו ומספר ההופעה שלו בעמוד (findAt ב-tosafot_ui.js). כותרת חדשה שיש בה אותה לשון, מעל המקום, מזיזה אותו אליה."""
import json, re, sys, html, glob, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
slug, after = sys.argv[1:3]
strip = lambda s: re.sub(r'<[^>]+>', '', html.unescape(s or ''))
def norm(s):
    s = re.sub(r'[\u0591-\u05bd\u05bf-\u05c7]', '', s); s = re.sub(r'[\s\-\u05be]+', ' ', s)
    return re.sub(r' +', ' ', re.sub(r'[^א-ת ]', '', s)).strip()
def lines(units):
    P = {}
    for u in units:
        L = [(u['k'] == 'nose', u.get('a'))] if u['k'] in ('nose', 'dh') else [('nose' in (l[0] or ''), l[1]) for l in u.get('l') or []]
        P.setdefault(u.get('daf'), []).extend((n, norm(strip(t))) for n, t in L)
    return P
def find(L, ctx, occ):
    seen = 0
    for i, (nose, t) in enumerate(L):
        for m in re.finditer('(?<![^ ])(?=' + re.escape(ctx) + '(?: |$))', t):
            seen += 1
            if seen == occ: return nose, t, m.start()
    return None
last = {}
for f in sorted(glob.glob(f'{R}/data/sakem/jobs-put/done/{slug}-p*-bshas-*.json')): last[re.search(r'-p(\d+)-', f)[1]] = f
A = lines([u for p in json.load(open(after))['packets'] for u in p['packet']['units']])
B = lines([u for f in last.values() for u in json.load(open(f))['packet']['units']])
bad = n = 0
for f in glob.glob(f'{R}/tosafot/{slug}/live-*.json'):
    for it in json.load(open(f)).get('items', []):
        c = norm(it.get('t') or '')
        if not c or it['daf'] not in B: continue
        n += 1; b, a = find(B[it['daf']], c, it.get('occ') or 1), find(A.get(it['daf'], []), c, it.get('occ') or 1)
        if a and a[0] and not (b and b[0]) or bool(a) != bool(b):
            bad += 1; print(it['n'], it['daf'], 'עוגן:', it['t'], '· הופעה', it.get('occ') or 1, '· היה:', b and b[1][:60], '· עכשיו:', a and a[1][:60])
print(f'{slug}: {n} סימנים, {bad} זזו לכותרת או אבדו')
sys.exit(1 if bad else 0)
