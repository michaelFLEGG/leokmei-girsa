import re,sys
def n(x): return re.sub(r'[\u0591-\u05c7]','',x)
NM=r'(אמר (ליה )?(רבא|אביי|רב|רבי|ריש|שמואל|עולא|אמימר|זעירי)|(רבא|אביי|רב|רבי|שמואל|עולא|אמימר|זעירי|ריש לקיש)[^:,.]{0,30} (אמר|אמרי)[:,]|אלא (אמר|לאו אמר)|איתמר)'
for a in sys.argv[1:]:
    ch,pref=a.split('@')
    s=n(open(f'/home/user/leokmei-girsa/_work/sakem/prep-yevamot-{ch}/gemara.md').read())
    print('#####',a)
    for l in s.split('\n'):
        m=re.match(r'\[(\S+) (\d+) ',l)
        if m and m[1]==pref and re.search(NM,l):
            t=l.split('] ',1)[1]
            for mm in re.finditer(NM,t): print(f' {m[2]}: {t[mm.start():mm.start()+75]}'); 
