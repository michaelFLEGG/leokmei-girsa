import re
for p in range(1,6):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{p}/leokmei.md').read()
    cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',s)}
    print('=== פרק',p)
    for u,t in cur.items():
        if '[משנה' in t: continue
        for l in t.split('\n'):
            if l.startswith('[') : continue
            c=re.sub(r'^(\(תשובה\)|\(רווח\))?\s*[-•]?\s*(\{ב:[^{}]*\}\s*)?','',l)
            if re.match(r'(\{אם:|[ו]?(רב|ר\'|רבי|אביי|רבא|אמר) |[א-ת]{0,4}"[א-ת]{1,2}:)',c) or re.search(r'(\{אם:[^}]*\}|ר"[א-ת]+|אביי|רבא)\s*:',l[:40]) or 'ריב"ח:' in l: print(u,l[:110])
