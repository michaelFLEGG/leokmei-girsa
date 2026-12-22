exec(open('/tmp/claude-0/s/892961304054/scratchpad/yvna_scan.py').read())
def strip(s): return re.sub(r'\[(?:תוס\'|מקור)[^\]]*\]','',re.sub(r'\{(?:הס|ב|נש|מש):|(?<!\])\}','',s)) 
C={}
for l in open('yvna_5.txt'):
    a,b=l.split()[:2]; u,li=b.split('.'); C.setdefault((int(a),int(u)),set()).add(int(li))
out=[]
for (ch,u),S in C.items():
    L=units(ch)[u].split('\n')
    keep=set()
    for i in S:
        keep.update(range(max(0,i-2),min(len(L),i+4)))
    out.append(f"== {ch}/{u}")
    last=None
    for i in sorted(keep):
        if last is not None and i>last+1: out.append(' …')
        t=re.sub(r'\[(?:תוס\'|מקור)[^\]]*\]','',L[i])
        t=re.sub(r'\{(?:הס|ב|נש|מש):','',t); t=t.replace('{אם:','{')
        out.append(('>>' if i in S else '  ')+str(i)+' '+t[:170]); last=i
open('yvna_v.txt','w').write('\n'.join(out))
