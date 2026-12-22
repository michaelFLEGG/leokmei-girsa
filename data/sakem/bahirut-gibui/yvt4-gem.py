import json,re,sys
p=json.load(open('/home/user/leokmei-girsa/data/sources/yevamot.json'))['pages']
o=''
ks=list(p); a=ks.index('לה:'); b=ks.index('נג:')
for k in ks[a:b+1]:
    o+='\n##'+k+' '+' '.join(p[k]['gemara'])
o=re.sub(r'[\u0591-\u05c7]','',o); o=re.sub(r'<[^>]+>','',o)
open('/tmp/claude-0/s/892961304054/scratchpad/yvt4-gem.txt','w').write(o); print(len(o))
