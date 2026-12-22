import re,difflib
for c in '5678':
    n=[];o=[];names=0
    L=open(f'skd{c}.txt').read().split('\n')
    new=[l[1:] for l in L if l.startswith('+') and not l.startswith('+++')]
    old=[l[1:] for l in L if l.startswith('-') and not l.startswith('---')]
    isH=lambda l:l.startswith('[כותרת') or l.startswith('(נושא)')
    h=[l for l in new if isH(l)]
    no=sum(l.count('{אם:') for l in new if not isH(l))-sum(l.count('{אם:') for l in old if not isH(l))
    print(c,'heads',len(h),'newheads',sum(l.startswith('(נושא)') for l in h),'names body',no, 'body lines',len(new)-len(h),'side',sum(l.startswith('[צד') for l in new))
    st=lambda s:re.sub(r'\{אם:([^{}]*)\}',r'\1',s)
    def full(s):
        while st(s)!=s:s=st(s)
        return s
    a=[full(l) for l in new if not isH(l)];b=[full(l) for l in old if not isH(l)]
    print(' body identical:',a==b)
    for l in h:
        v=re.sub(r'\{[^:{}]*:|\}|\[כותרת-נושא:|\]$|\(נושא\) ','',l)
        if len(v)>58: print('  ',len(v),v)
