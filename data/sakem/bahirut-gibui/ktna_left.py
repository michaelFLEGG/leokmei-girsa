exec(open('/tmp/claude-0/s/892961304054/scratchpad/ktna_scan.py').read())
import json
for p in range(1,14):
    U=units2(p)
    for e in json.load(open(f'/tmp/claude-0/s/892961304054/scratchpad/kt{p}-names.json')): U[e['u']]=U[e['u']].replace(e['old'],e['new'])
    for u,t in U.items():
        for ln in mask(clean(t)).split('\n'):
            h=[m[0] for m in rx.finditer(ln)]
            if h: print(p,u,','.join(h),end='; ')
    print()
