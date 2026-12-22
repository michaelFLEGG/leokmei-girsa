import re,sys
ch=sys.argv[1]
NAMES=r"""ישמעאל|טרפון|חנניה|מונבז|קפרא|נחמני|בתירא|גמליאל|צדוק|חלפתא|סטדא|עקיבא|שאול|עזאי|הילל|מרימר|רפרם|אמימר|זונין|דוסתאי|ברוקא|תנחומא|פפי|מלוך|אויא|כהנא|מנשה|ירמיה|אבין|רי"ש|תוספאה|מהבאי|נהוראי"""
rx=re.compile(r"(?<![א-ת\"'])((?:ו|ד|ש|כ|ל|מ|ה|א)?(?:ו|ד|ש|כ|ל|מ|ה)?(?:"+NAMES+r"))(?![א-ת\"'])")
src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{ch}/leokmei.md').read()
def blank(t):
    # mask marked names / headings / verses
    prev=None
    while prev!=t:
        prev=t
        t=re.sub(r'\{(?:אם|פס|דה):[^{}]*\}',lambda m:'_'*len(m[0]),t)
    t=re.sub(r'\[(?:צד|כותרת[^:\]]*|מקור|קבוע|תוס\'|דף):[^\]]*\]',lambda m:'_'*len(m[0]),t)
    return t
for m in re.finditer(r'⟦(\d+)⟧([^\n]*)\n?([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src):
    u=int(m[1]); t=m[3]
    if ch=='11' and u>=7297: continue
    b=blank(t)
    for l,bl in zip(t.split('\n'),b.split('\n')):
        if bl.startswith('(נושא)'): continue
        for x in rx.finditer(bl):
            s=x.start(1); e=x.end(1)
            print(f"{u}|{l[max(0,s-22):s]}«{l[s:e]}»{l[e:e+18]}")
