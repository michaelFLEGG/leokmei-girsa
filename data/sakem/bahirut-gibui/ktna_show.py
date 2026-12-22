exec(open('/tmp/claude-0/s/892961304054/scratchpad/ktna_pure.py').read())
import sys
r=run()
ps=set(map(int,sys.argv[1:]))
def sh(s,n=55):
    s=clean(s); s=re.sub(r'\{(?:אם|ב|נש|מש|הס):|\}','',s); return s[:n]
last=None
for k,(p,u,i,lines,m) in enumerate(r):
    if p not in ps: continue
    if last!=(p,u): print(f'## {p}:{u}')
    last=(p,u)
    if i and not lines[i-1].startswith(('[מקור','[דף')): print('   ',sh(lines[i-1],45))
    print(f' >{k}', sh(lines[i],75))
    for l in lines[i+1:i+3]: 
        if not l.startswith('[מקור'): print('    ',sh(l,45))
