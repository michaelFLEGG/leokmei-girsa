import re,sys
def strip(s):
    s=re.sub(r'\[תוס[^\]]*\]','',s)
    for _ in range(5): s=re.sub(r'\{(?:אם|ב|הס|פס|כב|דה):([^{}]*)\}',r'\1',s)
    s=re.sub(r'\[צד:(.*?)\]',r'\1',s)
    return re.sub(r'[^א-ת"]','',s)
for c in '1245':
    t=open(f'/tmp/claude-0/s/892961304054/scratchpad/md{c}.txt').read()
    b=a='';heads=0;names=0
    for h in re.split(r'\n@@.*\n',t)[1:]:
        m=p=''
        for l in h.split('\n'):
            if l[:1]=='#' : break
            if l[:1]=='-' and l[:3]!='---' and 'כותרת-נושא' not in l: m+=l[1:]
            if l[:1]=='+' and l[:3]!='+++':
                if 'נושא' in l[:14]:
                    x=l[1:].replace('(נושא) ','').replace('[כותרת-נושא:','').rstrip(']')
                    for _ in range(4): x=re.sub(r'\{(?:אם|הס):([^{}]*)\}',r'\1',x)
                    heads+=1; print(c,len(x),x) if len(x)>62 else 0
                else: p+=l[1:]
        if strip(m)!=strip(p): print('DIFF',c,m[:200],'|',p[:200])
    print(c,'heads',heads,'new',t.count('+(נושא)'))
