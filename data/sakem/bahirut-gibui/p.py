S='/tmp/claude-0/s/892961304054/scratchpad'
s=open(S+'/mkcal.py').read()
s=s.replace("out=[];key=[]","""
def tx(j,i):
    x=[x for x in json.load(open(f'data/sakem/out/{j}.json'))['items'] if x['iid']==i][0]; L=x['text'].split('\\n')
    return next(L[n+1] for n,l in enumerate(L) if l.startswith('[צד:העולה') and L[n+1] not in x['orig'])
O=[(j,i,tx(j,i)) for j,i in OL]
out=[];key=[]""",1).replace("seed=int(sys.argv[1])","seed=int(sys.argv[1]); OL=[a.split(':') for a in sys.argv[2:]]")
s=s.replace("O=[o for o in O if o[2] not in U]+[o for o in O if o[2] in U]","pass")
open(S+'/mkcal.py','w').write(s)
