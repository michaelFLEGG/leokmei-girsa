import re,sys,json,glob
pat=re.compile(r'(?<![א-ת"\'])[ושדלכמבה]{0,3}(רבי|ר\'|רב|רבה|רבא|אביי|שמואל|ריב"[א-ת]|רי"[א-ת]{1,2}|ר"[א-ת]{1,3}|רנב"י|ראב"[א-ת]|רשב"[א-ת]{1,2}|רמב"[א-ת]{1,2}|רבר"ה|רחב"[א-ת]|רא"ב[א-ת"]*|ב"ש|ב"ה|בית שמאי|בית הלל|שמאי|הלל|אמימר|מרימר|זעירי|רבינא|עולא|חנניה|תודוס|שבתאי|ילתא|לוי|חכ"א|חכמים|רבנן|ת"ק|ר"ת|ר"ל|ר"ז|ר"י|תדבר"י|ריא"ש|יהודה|יוסף|נחמן|אלעזר|אליעזר|שמעון|מאיר|זוטרא|קפרא)(?![א-ת"\'])')
def strip(l):
    # remove marked names
    prev=None
    while prev!=l:
        prev=l; l=re.sub(r'\{אם:[^{}]*\}','_',l)
    l=re.sub(r'\[צד:(?:[^\[\]{}]|\{[^{}]*\})*\]','',l)
    l=re.sub(r'\{(פס|דה):[^{}]*\}','_',l)
    l=re.sub(r'\[תוס\':\d+\]','',l)
    return l
for n in (2,3,4,5):
    src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-beitzah-{n}/leokmei.md').read()
    E=json.load(open(f'bz{n}-names.json')) if glob.glob(f'bz{n}-names.json') else []
    cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
    for e in E: cur[e['u']]=cur[e['u']].replace(e['old'],e['new'])
    print('==',n)
    for u,t in cur.items():
        for l in t.split('\n'):
            if l.startswith('[כותרת'): continue
            s=strip(l); h=[m[0] for m in pat.finditer(s)]
            if h: print(u,h,s[:90])
