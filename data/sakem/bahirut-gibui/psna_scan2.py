import re,collections
C=collections.defaultdict(list)
for p in range(1,6):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-pesachim-{p}/leokmei.md').read()
    cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',s)}
    for u,t in cur.items():
        for l in t.split('\n'):
            if l.startswith('[כותרת') : continue
            c=re.sub(r'\[(צד|מקור|תוס\'|רש"י|דף|משנה)[^\]\n]*\]','',l)
            c=re.sub(r'\{(אם|פס|דה|ב:אם):[^{}]*\}','_',c)
            for m in re.finditer(r'[א-ת]+(?:"|\'\')[א-ת]+',c):
                C[m[0]].append(u)
            for m in re.finditer(r'(?<![א-ת])[ודשמלכבה]{0,3}(רבין|אייבו|עקביא|הלל|רחבה|איסי|ענני|מבר|דוסא|סומכוס|חנין|זכאי|ישבב|שילא|רפרם|יוחנן|בתירא|עזאי|אושעיא|אלעאי|ששת|נתן|כהנא|תדא|תנא דבי|דבי)(?![א-ת])[^_\n]{0,14}',c):
                C['~'+m[0]].append(u)
for k,v in sorted(C.items()): print(k,v[:8],len(v))
