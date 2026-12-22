import re,sys,os
ch=sys.argv[1]
src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{ch}/leokmei.md').read()
out=[]
for m in re.finditer(r'⟦(\d+)⟧([^\n]*)\n?([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src):
    u=int(m[1]); t=m[3]
    if ch=='11' and u>=7297: continue
    L=[l for l in t.split('\n') if l.strip() and not re.match(r'\[(מקור|קבוע):[^\]]*\]$',l)]
    if not L: continue
    s='¶'.join(L)
    s=re.sub(r"\[תוס':\d+\]","",s)
    out.append(f'{u}|{s}')
txt='\n'.join(out)
os.makedirs('sbnb-v',exist_ok=True)
parts=[];cur=''
for l in out:
    if len(cur)+len(l)>13000: parts.append(cur);cur=''
    cur+=l+'\n'
parts.append(cur)
for i,p in enumerate(parts): open(f'sbnb-v/{ch}-{i:02d}.txt','w').write(p)
print(ch,len(parts),len(txt))
