import json,sys
S='/tmp/claude-0/s/892961304054/scratchpad/'
x,*J=sys.argv[1:]
b=json.load(open(S+x+'r-before.json'))
P=set(l.strip() for k in b for l in '\n'.join(str(u.get('text',u.get('t',''))) for u in k['packet']['units']).split('\n'))
n=0
for j in J:
  d=json.load(open(f'data/sakem/out/{j}.json'))
  for it in d['items']:
    if it.get('nochange') or 'orig' not in it: continue
    m=[l for l in it['orig'].split('\n') if l.strip() and l.strip() not in P]
    if m: n+=1; print(j[-4:],it['iid'],len(m),[z[:170] for z in m[:3]])
print('שונים',n)
