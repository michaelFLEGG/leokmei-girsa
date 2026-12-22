import re,sys
for n in (3,4):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{n}/gemara.md').read()
    s=re.sub('[\u0591-\u05c7]','',s)
    open(f'/tmp/claude-0/s/892961304054/scratchpad/sb34-g{n}.txt','w').write(s)
    print(n,len(s))
