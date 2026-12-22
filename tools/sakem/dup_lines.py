#!/usr/bin/env python3
# dup_lines.py <slug> <packets.json> - כותרת חדשה מעל כותרת צד, שהשורה שתחתיה חוזרת במקום אחר במסכת.
# במקרה כזה כלי הקבלה של האתר עלול לאבד את כותרת הצד (אירע בחזרה על תענית ד:). יש כאלה: יציאה 1.
import json, re, sys, html, glob, os
slug, pk = sys.argv[1:3]
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tag = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()
mark = lambda s: re.sub(r'\s+', ' ', re.sub(r"\[תוס':\d+\]|\{[^:{}]{1,3}:|\}", '', re.sub(r'^\((?:רווח|מעוין|נושא)\)\s*', '', s))).strip()
P = json.load(open(pk)); P = P['packets'] if isinstance(P, dict) else P
cnt = {}
for x in P:
    for u in x['packet']['units']:
        for l in u['l']: cnt[tag(l[1])] = cnt.get(tag(l[1]), 0) + 1
bad = 0
for f in glob.glob(f'{R}/data/sakem/out/{slug}-s*.json'):
    if len(sys.argv) > 3 and os.path.basename(f)[:-5] not in sys.argv[3:]: continue
    for it in json.load(open(f)).get('items', []):
        if 'text' not in it: continue  # קטע שלא השתנה
        L = it['text'].split('\n'); O = set(it['orig'].split('\n'))
        for i, t in enumerate(L[:-2]):
            if t.startswith('(נושא)') and t not in O and L[i + 1].startswith('[צד:'):
                k = mark(L[i + 2])
                if cnt.get(k, 0) > 1: bad += 1; print('שורה כפולה תחת כותרת חדשה:', it['iid'], t[:70], '|', k[:60])
print('בסך הכול', bad); sys.exit(1 if bad else 0)
