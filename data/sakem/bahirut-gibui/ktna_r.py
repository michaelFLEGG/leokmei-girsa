exec(open('/tmp/claude-0/s/892961304054/scratchpad/ktna_scan.py').read())
rx1=re.compile(r"(?<![א-ת])(?:ו|ד|ל|כ|ש|מ|ב){0,2}(?:ר'|רב|רבי|רבן|מר|אבא) [א-ת\"']+")
for p in range(1,14):
    for u,t in units2(p).items():
        for ln in mask(clean(t)).split('\n'):
            for m in rx1.finditer(ln): print(p,u,m[0],end=' | ')
