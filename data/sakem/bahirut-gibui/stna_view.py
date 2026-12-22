import re,sys
for c in range(1,10):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-sotah-{c}/leokmei.md').read()
    s=re.sub(r"\[מקור:[^\]]*\]\n?|\[תוס':\d+\]|\[קבוע:\d+\]\n?|\(כותרת / עיטור\)",'',s)
    out=[]
    for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',s):
        b=m[2].strip()
        if b: out.append(f'⟦{m[1]}⟧'+b)
    t='\n'.join(out)
    open(f'stna_v{c}.txt','w').write(t)
    print(c,len(t))
