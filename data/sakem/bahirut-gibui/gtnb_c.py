import re
S='/home/user/leokmei-girsa/_work/sakem/prep-gittin-%d/leokmei.md'
for ch in range(5,10):
    src=open(S%ch).read()
    page=None; out=[]
    for m in re.finditer(r'⟦(\d+)⟧([^\n]*)\n([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src):
        u,h,b=m.groups()
        p=re.search(r'\[דף:([^\]]*)\]',b)
        if p: page=p[1]
        if page in('סב.','צ:'): continue
        ls=[l for l in b.split('\n') if l.strip() and not re.match(r'\[(מקור|קבוע|דף):[^\]]*\]$',l)]
        if ls: out.append(f'⟦{u}⟧'+'\n'.join(ls))
    n=1;cur=''
    for x in out:
        if len(cur)+len(x)>15500: open(f'gtnb_{ch}_{n}.txt','w').write(cur);n+=1;cur=''
        cur+=x+'\n'
    open(f'gtnb_{ch}_{n}.txt','w').write(cur)
    print(ch,n,len(''.join(out)))
