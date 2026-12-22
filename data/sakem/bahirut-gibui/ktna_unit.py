exec(open('/tmp/claude-0/s/892961304054/scratchpad/ktna_scan.py').read())
import sys
for a in sys.argv[1:]:
    p,u=map(int,a.split(':'))
    U=units2(p);ks=list(U);i=ks.index(u)
    print('#########',a)
    print(U[u])
    for n in ks[i+1:i+4]:
        l=[x for x in U[n].split('\n') if not x.startswith(('[מקור','[דף'))]
        print('  NEXT',n,l[:2])
        if l and not l[0].startswith('[כותרת'): pass
        if len(l)>1: break
