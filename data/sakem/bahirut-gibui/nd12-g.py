import json,re,sys
p=json.load(open('data/sources/nedarim.json'))['pages'];ks=list(p)
a,b=ks.index(sys.argv[1]),ks.index(sys.argv[2])
for k in ks[a:b+1]:
    t=' '.join(p[k]['gemara']); t=re.sub('<[^>]*>|[\u0591-\u05c7]','',t)
    print('##',k,t)
