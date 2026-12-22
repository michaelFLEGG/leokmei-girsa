import json,re
p=json.load(open('/home/user/leokmei-girsa/data/sources/yevamot.json'))['pages']
k=list(p);a,b=k.index('צו:'),k.index('קכב:')
s=''
for d in k[a:b+1]:
    s+=f'\n#{d} '+' | '.join(re.sub(r'[\u0591-\u05c7]|<[^>]*>','',x) for x in p[d]['gemara'])
b=s.encode()
print(len(s),len(b))
lines=s.split('\n');i=0;cur='';n=0
for l in lines:
    if len(cur)+len(l)>28500: open(f'yvt11_g{n}.txt','w').write(cur);n+=1;cur=''
    cur+=l+'\n'
open(f'yvt11_g{n}.txt','w').write(cur);print(n)
