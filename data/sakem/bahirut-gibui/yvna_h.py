exec(open('/tmp/claude-0/s/892961304054/scratchpad/yvna_scan.py').read())
for ch in range(1,17):
    daf=None
    for u,t in units(ch).items():
        d=re.search(r'\[דף:([^\]]+)\]',t)
        if d: daf=d[1]
        if daf in ('לה.','קו:','קיח:','קכב:'): continue
        for li,l in enumerate(t.split('\n')):
            # שם מסומן או לא בראש שורה, לפני נקודתיים
            m=re.match(r"^\s*(?:[•\-–]\s*)?(?:\(תשובה\)\s*)?(?:[-–]\s*)?(?:\{(?:אם|ב):\s*[-•]?\s*(?:[א-ט]\.)?\s*\}\s*)?(?:\{אם:)?\s*((?:אמר|א\"ר|ואמר)?\s*[^:{}]{0,22}?)\}?\s*[:\-]",l)
            if m and rx.search(m[1]+' '):
                print(f"{ch} {u}.{li} {daf} | {l[:110]}")
