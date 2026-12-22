import json,re,sys
p=json.load(open('/home/user/leokmei-girsa/data/sources/nazir.json'))['pages']
ks=list(p);a,b=ks.index(sys.argv[1]),ks.index(sys.argv[2])
for k in ks[a:b+1]:
    print('##',k)
    for i,s in enumerate(p[k]['gemara'],1): print(i,re.sub(r'[\u0591-\u05c7]|<[^>]+>','',s))
