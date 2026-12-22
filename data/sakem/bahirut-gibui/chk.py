import json,sys,re,html,collections
o=sys.argv[1]; L=json.load(open(o+'-layer.json')); strip=lambda s:' '.join(re.sub(r'<[^>]+>','',html.unescape(s)).split())
def words(f):
    R=[]
    for x in json.load(open(f)):
        c=collections.Counter()
        for u in x['packet']['units']:
            for l in [u.get('a') or '',u.get('w') or '']+[y[1] for y in u.get('l') or []]: c.update(re.sub(r'[^א-ת\'" ]',' ',strip(l)).split())
        R.append(c)
    return R
b,a=words(o+'-before.json'),words(o+'-after.json')
for i,(x,y) in enumerate(zip(b,a)): print('פרק',i+1,sum(x.values()),sum(y.values()),'נעלמו:',dict(x-y))
t=collections.Counter(e['t'] for e in L if e.get('op')=='struct' and not e.get('del')); print('מבנה',sum(t.values()))
s=json.dumps(json.load(open(o+'-after.json')),ensure_ascii=False); print('כותרת "- אמר רבא:"', s.count('- אמר רבא:'))
