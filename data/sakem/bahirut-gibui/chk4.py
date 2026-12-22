import re
P='/home/user/leokmei-girsa/_work/sakem/prep-eruvin-4/leokmei.md'
src=open(P).read()
L=open('/tmp/claude-0/s/892961304054/scratchpad/erd4.txt').read().split('\n')
def strip(s):
    s=re.sub(r'\[(צד|תוס\'|מקור):([^\]]*)\]',lambda m:m[2] if m[1]=='צד' else '',s)
    while re.search(r'\{[^{}:]*:([^{}]*)\}',s): s=re.sub(r'\{[^{}:]*:([^{}]*)\}',r'\1',s)
    return re.findall(r'[\u05d0-\u05ea"\']+',s)
def vis(s):
    s=re.sub(r'^\[כותרת-נושא:|^\(נושא\) ','',s); s=re.sub(r'\]$','',s) if s.count(']')>s.count('[') else s
    while re.search(r'\{[^{}:]*:([^{}]*)\}',s): s=re.sub(r'\{[^{}:]*:([^{}]*)\}',r'\1',s)
    return s
A=[];B=[];nh=nt=0;names=[]
hunk=[]
for l in L[2:]:
    if l[:1]=='-':
        if l[1:] not in src: print('NOT IN SRC',l)
    if l[:1] in '+-' and l:
        if 'כותרת-נושא' in l or l.startswith('+(נושא)'):
            if l[0]=='+':
                v=vis(l[1:]); nh+=('כותרת-נושא' in l); nt+=l.startswith('+(נושא)')
                print(len(v),v, '' if l.count('{')==l.count('}') else 'UNBAL')
            continue
        (A if l[0]=='-' else B).extend(strip(l[1:]))
        if l[0]=='+' and l.count('{')!=l.count('}'): print('UNBAL',l)
        names+= [(l[0],x) for x in re.findall(r'\{אם:([^{}]*)\}',l)]
print(nh,nt,A==B,len(A),len(B))
from collections import Counter
c=Counter(x for s,x in names if s=='+');c.subtract(x for s,x in names if s=='-');print({k:v for k,v in c.items() if v}, sum(c.values()))
print(len(re.findall('כותרת-נושא',src)))
