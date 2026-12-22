import sys,re
sys.path.insert(0,'/tmp/claude-0/s/892961304054/scratchpad')
from ktna_scan import *
for p in map(int,sys.argv[1:]):
    print('=== פרק',p)
    daf=''
    for u,t in units2(p).items():
        m=re.findall(r'\[דף:([^\]]*)\]',t)
        if m: daf=m[-1]
        mk=mask(clean(t))
        for ln in mk.split('\n'):
            hits=list(rx.finditer(ln))
            if not hits: continue
            out=ln
            for h in reversed(hits):
                out=out[:h.start()]+'«'+h[0]+'»'+out[h.end():]
            # trim
            i=out.find('«')
            if len(out)>150: out=('…'+out[max(0,i-60):i+90]+'…') 
            print(u,daf,'|',out)
