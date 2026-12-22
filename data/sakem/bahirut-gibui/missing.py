# missing.py <after.json> <jid...>: כותרות וכותרות צד שלנו שאינן בדף
import json,re,sys,html
d=json.load(open(sys.argv[1])); d=d if isinstance(d,list) else d['packets']
n=lambda s: re.sub(r'[^א-ת]','',re.sub(r"\[תוס':\d+\]",'',re.sub('<[^>]+>','',html.unescape(s or ''))))
A=n(' '.join((u.get('a') or '')+' '+' '.join(' '.join(map(str,l)) for l in u.get('l') or []) for x in d for u in x['packet']['units']))
t=m=0
for j in sys.argv[2:]:
    for x in json.load(open(f'/home/user/leokmei-girsa/data/sakem/out/{j}.json'))['items']:
        if 'text' not in x: continue
        for l in x['text'].split('\n'):
            if l in x['orig'].split('\n') or not re.match(r'\(נושא\)|\[כותרת-נושא:',l): continue
            k=n(re.sub(r'\{[^:{}]{1,3}:|^\(נושא\) |^\[כותרת-נושא:','',l)); t+=1
            if k not in A: m+=1; print(j[-4:],x['iid'],'חסר בדף:',l[:90])
print('כותרות',t,'חסרות',m)
