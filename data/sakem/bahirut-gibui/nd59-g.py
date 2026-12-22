import json,re,sys
p=json.load(open('/home/user/leokmei-girsa/data/sources/nedarim.json'))['pages'];ks=list(p)
for k in ks[ks.index(sys.argv[1]):ks.index(sys.argv[2])+1]:
    print('##',k); print('\n'.join(re.sub(r'<[^>]+>|[\u0591-\u05c7]','',x) for x in p[k]['gemara']))
