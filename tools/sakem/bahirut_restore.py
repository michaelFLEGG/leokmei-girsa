#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""חזרה לאחור מקבלה אוטומטית של סבב בהירות הש"ס (22.12.2026, docs/bahirut-shas.md).

    python tools/sakem/bahirut_restore.py data/sakem/bahirut-backup/<slug>-<שעה>.json          רק דוח
    python tools/sakem/bahirut_restore.py data/sakem/bahirut-backup/<slug>-<שעה>.json --apply

כל רשומת עריכה שהקבלה שינתה חוזרת למה שהייתה לפניה, ורשומה שנוספה מתבטלת. רשומה שהשתנתה שוב אחרי הקבלה (עריכת המנהל)
אינה מוחזרת, ונרשמת. עובד רק עד הקיפול הלילי: אחריו העריכות כבר בתוך הספר, והכלי עוצר.
"""
import argparse, json, os, sys, time, urllib.request

API = 'https://leokmei-suggest.m7654301.workers.dev'
ap = argparse.ArgumentParser()
ap.add_argument('file')
ap.add_argument('--apply', action='store_true')
a = ap.parse_args()
KEY = os.environ.get('LEOKMEI_ADMIN_KEY') or sys.exit('אין מפתח מנהל')


def call(method, path, body=None):
    rq = urllib.request.Request(API + path, method=method, data=json.dumps(body, ensure_ascii=False).encode() if body else None,
                                headers={'x-admin-key': KEY, 'user-agent': 'leokmei-sakem', 'content-type': 'application/json'})
    with urllib.request.urlopen(rq, timeout=120) as f:
        return json.load(f)


def layer():
    return {e['k']: e for e in (call('GET', '/edits?slug=' + S['slug']).get('doc') or {}).get('edits') or []}


def live(e):
    return bool(e) and not e.get('del')


def same(x, y):
    """אותה עריכה, בלי הזמן ובלי שדות רישום"""
    if live(x) != live(y):
        return False
    skip = ('t', 'by', 'sg', 'ing')
    return not live(x) or {k: v for k, v in x.items() if k not in skip} == {k: v for k, v in y.items() if k not in skip}


S = json.load(open(a.file, encoding='utf-8'))
if 'changed' not in S:
    sys.exit('הקבלה נקטעה לפני שנרשם מה היא שינתה. השדה before הוא השכבה המלאה שלפניה, ויש להשוות אותה ביד לשכבה שבשרת')
now, out, touched, folded = layer(), [], [], []
stamp = int(time.time() * 1000)
for c in S['changed']:
    cur = now.get(c['k'])
    if same(cur, c['before']):
        continue
    if not same(cur, c['after']):
        (folded if not live(cur) else touched).append(c['k'])
        continue
    out.append({**c['before'], 't': stamp} if live(c['before']) else {'k': c['k'], 'del': 1, 't': stamp})
print('%s: %d רשומות להחזרה, %d השתנו מאז ואינן מוחזרות %s' % (S['slug'], len(out), len(touched), touched or ''))
if folded:
    sys.exit('עצירה: %d רשומות כבר אינן בשכבה, ככל הנראה קופלו לספר. ראה "אחרי הקיפול" ב-docs/bahirut-shas.md' % len(folded))
if a.apply and out:
    call('PUT', '/edits', {'slug': S['slug'], 'edits': out})
    time.sleep(75)
    got = layer()
    bad = [e['k'] for e in out if not same(got.get(e['k']), e)]
    if bad:
        sys.exit('עצירה: %d רשומות לא חזרו: %s' % (len(bad), bad))
    print('הוחזר ואומת מול השרת')
