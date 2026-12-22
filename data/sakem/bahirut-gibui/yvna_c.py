exec(open('/tmp/claude-0/s/892961304054/scratchpad/yvna_scan.py').read())
import sys
ch=int(sys.argv[1]); n=0
SKIP=('לה.','קו:','קיח:','קכב:')
daf=None
for u,t in units(ch).items():
    d=re.search(r'\[דף:([^\]]+)\]',t)
    if d: daf=d[1]
    if daf in SKIP: continue
    for li,l in enumerate(t.split('\n')):
        if l.startswith('(נושא)'): continue
        hits=[h.group() for h in rx.finditer(mask(l))]
        if hits:
            print(f"{u}.{li} {daf} {'/'.join(hits)} | {l}"); n+=1
print(n,file=sys.stderr)
