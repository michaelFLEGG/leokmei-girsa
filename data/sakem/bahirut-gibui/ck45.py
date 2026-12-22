import re
def strip(s):
    s=re.sub(r'\[תוס\':\d+\]','',s)
    while re.search(r'\{[^:{}]+:[^{}]*\}',s): s=re.sub(r'\{[^:{}]+:([^{}]*)\}',r'\1',s)
    return s
for f in('bzd4.txt','bzd5.txt'):
    L=open(f).read().split('\n')[2:]
    m=[l[1:] for l in L if l.startswith('-')]; p=[l[1:] for l in L if l.startswith('+')]
    H=[l for l in p if 'נושא' in l[:13]]; new=[l for l in H if l.startswith('(')]
    body=[l for l in p if l not in H]; mb=[l for l in m if 'כותרת-נושא' not in l]
    print(f,'new',len(new),'reworded',len(H)-len(new),'body lines',len(body),[strip(a)==strip(b) for a,b in zip(mb,body)].count(False),len(mb))
    print(' marks',sum(b.count('{אם:') for b in body)-sum(b.count('{אם:') for b in mb), 'צד changes',[l for l in p if l.startswith('[צד')])
    for h in H:
        t=strip(re.sub(r'^\(נושא\) |^\[כותרת-נושא:|\]$','',h)); print(len(t),t)
