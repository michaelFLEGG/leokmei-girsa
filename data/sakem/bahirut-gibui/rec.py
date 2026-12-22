# rec.py <slug> <changed> <backup> <at> [פתוח...]
import json,sys
f='/home/user/leokmei-girsa/data/sakem/bahirut-shas.json';raw=open(f).read();d=json.loads(raw)
L=d
s,c,b,at,*o=sys.argv[1:]; n=0
import glob
ps=sorted({(json.load(open(q)).get('perek')) for q in glob.glob(f'/home/user/leokmei-girsa/data/sakem/queue/{s}-s*-mxy*.json')}-{None})
L[:]=[x for x in L if x['slug']!=s]+[dict(slug=s,state='done',done=[f'p{p}' for p in ps],left=[],changed=int(c),olam=0,open=o,backup=b,word='wait',at=at)]
json.dump(d,open(f,'w'),ensure_ascii=False,indent=1);print(L[-1])
