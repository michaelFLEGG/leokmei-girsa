exec(open('/tmp/claude-0/s/892961304054/scratchpad/ktna_scan.py').read())
NM=r'(?:ו)?(?:ארנב"י|אר"[א-ת]"?[א-ת]?|רבא|רבה|אמר|'+ACR+r'|(?:רב |רבי )?(?:'+NAMES+r'|חזקיה|אמימר|מרימר))'
rx1=re.compile(r'^(?:\(רקע\)\s*)?(?:\(תשובה\)\s*-?\s*(?:\{אם:\s*)?|\{אם:\s*-\s*)'+NM+r'[^:{}]{0,8}:')
for p in range(1,14):
    U=units2(p)
    for u,t in U.items():
        ls=t.split('\n')
        for i,l in enumerate(ls):
            if rx1.match(clean(l)): print(p,u,'|',clean(l)[:60],'| +',len(ls)-i-1)
