exec(open('/tmp/claude-0/s/892961304054/scratchpad/yvna_scan.py').read())
AMORA=r"(?:רבא|רבה|אביי|שמואל|רבינא|עולא|לוי|אמימר|זעירא|זירא|זעירי|חזקיה|מרימר|ר\"[א-ת]{1,3}|ר''[א-ת]{1,3}|ריו\"ח|ריש לקיש|רב [א-ת]+|רבי [א-ת]+|ר' [א-ת]+|א[א-ת]{0,3}(?:\"|'')[א-ת]{1,2}|רנב\"י|מר [א-ת]+|[א-ת]+(?:\"|'')[א-ת])"
NAME=re.compile(r"(?<![א-ת\"'])[ו-]?"+AMORA+r"(?![א-ת\"'])")
def strip(s): return re.sub(r'\{[^:{}\s]{1,3}:|\}','',s)
for ch in range(1,17):
    daf=None
    for u,t in units(ch).items():
        d=re.search(r'\[דף:([^\]]+)\]',t)
        if d: daf=d[1]
        if daf in ('לה.','קו:','קיח:','קכב:'): continue
        if '[משנה' in t and '[גמרא]' not in t: continue
        for li,l in enumerate(t.split('\n')):
            p=strip(l)
            m=re.match(r"^\s*(?:[•]\s*)?(?:\(תשובה\))?\s*(?:[-–]\s*)?(?:(?:[א-ט]|י[א-ב]?)\.\s*)?(.{0,30}?):",p)
            if m and NAME.search(m[1]) and len(m[1].split())<=3 and l.lstrip().startswith(('{אם','•','(תשובה','-','{ב')) :
                print(f"{ch} {u}.{li} {daf} | {l[:90]}")
