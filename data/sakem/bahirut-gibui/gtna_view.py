import re,sys
c=sys.argv[1]
s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-gittin-{c}/leokmei.md').read()
out='\n'.join(l for l in s.split('\n') if not re.match(r'\[(מקור|קבוע|דף|תוס)',l))
out=re.sub(r'\[תוס\':\d+\]','',out).replace(' (כותרת / עיטור)','')
open(f'gtna{c}.txt','w').write(out)
g=open(f'/home/user/leokmei-girsa/_work/sakem/prep-gittin-{c}/gemara.md').read()
g='\n'.join(l for l in g.split('\n') if re.match(r'\[[א-ק]',l))
g=re.sub(r'(?m)^\[([^]·]*?) · Gittin[^]]*\]',r'\1',g)
open(f'gtna-g{c}s.txt','w').write(g)
print(c,len(out),len(g))
