import re,sys
src=open(f'/home/user/leokmei-girsa/_work/sakem/{sys.argv[1]}/leokmei.md').read()
cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
P=r"(?<![א-ת\"'])[ודשמלכבה]{0,3}(ר'|רבי|רב |רבן|ריש |ר\"[א-ת]|רי\"[א-ת]|ראב\"[א-ת]|רשב\"[א-ת]|ריב\"[א-ת]|רי[א-ת]\"[א-ת]|רמ[א-ת]\"[א-ת]|רשב[א-ת]\"[א-ת]|ב\"ש|ב\"ה|רבא|אביי|שמואל|רבינא|עולא|חזקיה|רבין|אמימר|מר |אבוה|ינאי|הלל|שמאי|לוי|רבה|תנחום|כהנא|אשי|יוחנן)"
for u,t in cur.items():
    for l in t.split('\n'):
        if re.match(r'^\[(צד|כותרת|דף|קבוע|מקור|משנה|גמרא)',l) and l.endswith(']'): continue
        s=re.sub(r'\{(אם|פס|דה):[^{}]*\}','_',l)
        for m in re.finditer(P,s):
            print(u,'|',s[max(0,m.start()-18):m.end()+18])
