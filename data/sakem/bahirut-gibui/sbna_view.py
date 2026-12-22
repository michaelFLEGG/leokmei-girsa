import re
for p in range(1,6):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{p}/leokmei.md').read()
    s=re.sub(r'\[(מקור|תוס\'|רש"י|רשי|קבוע)[^\]\n]*\]','',s)
    s=re.sub(r' \(כותרת / עיטור\)','',s)
    s=re.sub(r'\n{2,}','\n',s)
    s=re.sub(r'(⟦\d+⟧)\n',r'\1 ',s)
    s=s.replace('{אם:','{@').replace('[כותרת-נושא:','[נ:')
    open(f'sbna{p}.txt','w').write(s)
    print(p,len(s))
