import re,sys
for i in range(1,5):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-eruvin-{i}/leokmei.md').read()
    out=[]
    for m in re.finditer(r'⟦(\d+)⟧([^\n]*)\n?([\s\S]*?)(?=\n⟦\d+⟧|\Z)',s):
        b=m[3]
        b=re.sub(r'\[מקור:[^\]]*\]\n?|\[תוס\':\d+\]|\[קבוע:\d+\]\n?','',b).strip()
        if not b or re.fullmatch(r'(\[(דף|כותרת-דה)[^\]]*\]\s*)+',b): continue
        out.append(f'⟦{m[1]}⟧ {b}')
    t='\n'.join(out)
    open(f'v{i}.txt','w').write(t)
    # chunk
    c=[];n=0;k=1
    for l in t.split('\n'):
        if n+len(l)>15000 and c:
            open(f'v{i}-{k:02}.txt','w').write('\n'.join(c));k+=1;c=[];n=0
        c.append(l);n+=len(l)+1
    open(f'v{i}-{k:02}.txt','w').write('\n'.join(c))
    print(i,len(t),k)
