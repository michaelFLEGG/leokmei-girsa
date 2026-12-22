# sweep: names left outside any marking after edits
import re,json
names=r"(?:רבי|ר'|ר\"[א-ת]|ר''[א-ת]|רב |רבה|רבא|אביי|שמואל|עולא|רבינא|ריש לקיש|רשב|ראב|רי\"|רחב|רנב|ריב|רהב|ריא|רבר|רבב|רמב|אמימר|זעירי|לוי|הלל|שמאי|אבימי|גניבא|חזקיה|יוסף|אשי|פפא|ששת|נחמן|מאיר|יהודה|יוסי|עקיבא|ינאי|זירא|אלעזר|אליעזר|יוחנן|נתן|ירמיה|אסי|אמי|זביד|כהנא|ששת|הונא|חסדא|פפי|ביבי|מרדכי|עיליש|טרפון|ישמעאל|רע\"ק|מ\"ז)"
pre=r"(?<![א-ת\"'])[ובדלכשמה]{0,3}"
for ch in range(5,10):
    src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-gittin-{ch}/leokmei.md').read()
    E=json.load(open(f'gt{ch}-names.json'))
    cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
    for e in E: cur[e['u']]=cur[e['u']].replace(e['old'],e['new'])
    page=None
    for u,t in cur.items():
        p=re.search(r'\[דף:([^\]]*)\]',t)
        if p: page=p[1]
        if page in ('סב.','צ:'): continue
        s=re.sub(r'\[(צד|כותרת[^:\]]*|תוס\'|מקור|קבוע|דף):[^\]]*(\][^\]\n]*:\])?\]','',t)
        for _ in range(4):
            s=re.sub(r'\{(אם|ב|פס|דה|מש|נש|דמ)::?[^{}]*\}','',s); s=re.sub(r'\{הס:([^{}]*)\}',r' \1 ',s)
        for m in re.finditer(pre+names+r"[א-ת\"']*",s):
            print(ch,u,'|',s[max(0,m.start()-18):m.end()+14].replace('\n',' '))
