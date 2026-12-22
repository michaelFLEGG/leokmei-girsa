# bodycmp.py <before.json> <after.json>: מילות הגוף והצד, תגיות מוסרות בלי רווח
import json,sys,re,collections,html
def W(p):
  c=collections.Counter()
  for u in p['packet']['units']:
    if 'title' in u['k'] or 'nose' in u['k']: continue
    for s in [u['a']]+[l[1] for l in u['l']]: c.update(re.findall(r'[א-ת]+',re.sub('<[^>]+>','',html.unescape(s))))
  return c
A,B=[json.load(open(f)) for f in sys.argv[1:3]]
for a,b in zip(A,B):
  x,y=W(a),W(b); print(a['perek'],sum(x.values()),sum(y.values()),'נעלמו',dict(x-y),'נוספו',dict(list((y-x).items())[:12]))
