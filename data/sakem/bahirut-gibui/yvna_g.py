import re,sys
for a in sys.argv[1:]:
    ch,daf,key=a.split('@')
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-yevamot-{ch}/gemara.md').read()
    n=lambda x: re.sub(r'[\u0591-\u05c7]','',x)
    t=n(s)
    i=0;c=0
    for m in re.finditer(key,t):
        print(f'== {a}:',t[max(0,m.start()-150):m.end()+150].replace('\n',' ')); c+=1
        if c==2: break
    if not c: print('== אין',a)
