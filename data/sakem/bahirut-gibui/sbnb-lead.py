import re,sys
ch=sys.argv[1]
src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{ch}/leokmei.md').read()
for m in re.finditer(r'⟦(\d+)⟧([^\n]*)\n?([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src):
    u=int(m[1]); t=m[3]
    if ch=='11' and u>=7297: continue
    L=[l for l in t.split('\n') if l.strip() and not re.match(r'\[(מקור|קבוע|דף):[^\]]*\]$',l)]
    mishna=any('[משנה' in l for l in L)
    for i,l in enumerate(L):
        x=re.match(r'^(?:\(תשובה\)\s*|•\s*|-\s*|\(רווח\)\s*|\{ב:[^{}]*\}\s*)*(\{אם:[^{}]*\}:?|(?:ו)?(?:ר\'|רבי|רב|אמר|א"ר|אר"[א-ת])\s[^\s:]+:|(?:ו)?[א-ת"\']{2,8}:)',l)
        if x:
            prev=L[i-1] if i else ''
            print(f"{u}.{i}{'M' if mishna else ''}|{prev[-30:]} ¶ {l[:75]}")
