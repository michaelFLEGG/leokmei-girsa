exec(open('/tmp/claude-0/s/892961304054/scratchpad/ktna_scan.py').read())
NM=r'(?:ו)?(?:ארנב"י|אר"[א-ת]"?[א-ת]?|רבא|רבה|'+ACR+r'|(?:רב |רבי )?(?:'+NAMES+r'|חזקיה|אמימר|מרימר))'
rx1=re.compile(r'\{אם:\s*(?:[•\-]\s*)?[א-ה]\.\s*(?:\}\s*\{אם:)?-?\s*'+NM+r'\s*:?\s*\}\s*:?')
for p in range(1,14):
    U=units2(p)
    for u,t in U.items():
        n=[l for l in t.split('\n') if rx1.match(clean(l))]
        if len(n)>=2: print(p,u,[clean(l)[:40] for l in n])
