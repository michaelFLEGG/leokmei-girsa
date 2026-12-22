import re
for p in range(1,6):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{p}/leokmei.md').read()
    cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',s)}
    print('=== פרק',p)
    for u,t in cur.items():
        for l in t.split('\n'):
            if l.startswith('[כותרת') or l.startswith('(נושא)'): continue
            c=re.sub(r'\[(צד|מקור|תוס\'|רש"י|רשי|קבוע|דף|משנה)[^\]\n]*\]','',l)
            c=re.sub(r'\{(אם|פס|דה|ב:אם):[^{}]*\}','_',c)
            for m in re.finditer(r'(?<![א-ת"\'])([ודשמלכבה]{0,2}(?:מ"ז|מ"ע|אר"[א-ת]+|בר|בן|בריה|אבא|זקן|תלמיד|חזקיה|אליהו|אלישע|נחמני|מר|אחרים|ת"ק|בנו)\b[^א-ת"]?)',c):
                print(u,c[max(0,m.start()-20):m.end()+20])
            for m in re.finditer(r'(?<![א-ת])[א-ת]*[א-ת]{2}"[א-ת](?![א-ת])',c):
                if not re.search(r'^(רה"ר|רה"י|ע"ג|ד"א|א"כ|ש"מ|ואצ"ל|אצ"ל|אע"פ|מוצ"ש|אא"כ|כיוצ"ב|ה"ה|שא"כ|א"צ|כה"ג|לה"ר|ביה"ש|וא"כ|משא"כ|גו"ק|שא"א|יו"ט|ביו"ט|עוה"ז|בעוה"ז|בעוה"ב|נפק"מ|קמ"ל|וקמ"ל|לכו"ע|כו"ע|וכו"ע|ביה"מ)$',m[0]): print('  abbr',u,m[0])
