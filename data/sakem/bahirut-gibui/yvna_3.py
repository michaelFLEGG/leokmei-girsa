exec(open('/tmp/claude-0/s/892961304054/scratchpad/yvna_scan.py').read())
rx3=re.compile(r"(?<![א-ת\"'])(?:[ושדכלמבה]{0,4}?)(?:רב|רבי)(?![א-ת\"'])")
for ch in range(1,17):
    daf=None
    for u,t in units(ch).items():
        d=re.search(r'\[דף:([^\]]+)\]',t)
        if d: daf=d[1]
        if daf in ('לה.','קו:','קיח:','קכב:'): continue
        for li,l in enumerate(t.split('\n')):
            if l.startswith('(נושא)'): continue
            hits=[h.group() for h in rx3.finditer(mask(l))]
            if hits: print(f"{ch} {u}.{li} {daf} {'/'.join(hits)} | {l}")
