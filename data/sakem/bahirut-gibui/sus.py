# sus.py <slug> : קורא שורות u|now|gemara|note מהקלט ומוסיף לרשימת החשדות
import json,sys,glob,re
slug=sys.argv[1]; R='/home/user/leokmei-girsa/'; p=R+'data/sakem/bahirut-suspects.json'; L=json.load(open(p))
daf={int(u['id']):u.get('daf') for x in json.load(open(R+f'_work/bahirut/{slug}.json'))['packets'] for u in x['packet']['units']}
have={(x['slug'],x['u'],x['now']) for x in L}; n=0
for l in sys.stdin:
    if '|' not in l: continue
    u,now,g,t=[x.strip() for x in (l.rstrip('\n')+'|||').split('|')[:4]]; u=int(u)
    if (slug,u,now) in have: continue
    L.append(dict(slug=slug,daf=daf.get(u,''),u=u,now=now,gemara=g,note=t)); n+=1
json.dump(L,open(p,'w'),ensure_ascii=False,indent=1); print(n,len(L))
