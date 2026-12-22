import json,re
src=open('/home/user/leokmei-girsa/_work/sakem/prep-shabbat-1/leokmei.md').read()
st=lambda s:re.sub(r"\{[^:{}\s]{1,3}:|[{}\[\]'.,:?!-]",' ',s)
A=[(m[1],st(re.sub(r"\[תוס':\d+\]",'',src[max(0,m.start()-60):m.start()]).split('\n')[-1]).split()[-6:]) for m in re.finditer(r"\[תוס':(\d+)\]",src)]
for e in json.load(open('sb1a-titles.json')):
    t=st(e.get('title') or e['new'].replace('כותרת-נושא','')).split()
    b={tuple(t[i:i+2]) for i in range(len(t)-1)}
    for n,a in A:
        for i in range(len(a)-1):
            if (a[i],a[i+1]) in b: print(e['u'],n,a[i],a[i+1],'קיים' if 'old' in e and f'{a[i]} {a[i+1]}' in st(e['old']) else 'חדש')
