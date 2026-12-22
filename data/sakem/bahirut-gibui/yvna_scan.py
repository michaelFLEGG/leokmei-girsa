import re,sys,json
Q="(?:\"|''|״)"
pre="(?:[ושדכלמבה]{0,4}?)"
abbr=r"ר[א-ת]{0,3}"+Q+r"[א-ת]{1,2}(?![א-ת])"
tit=r"(?:רבי|רב|רבן|ר'|מר בר|בר|בן|אבא|רבנא)[ ]+[א-ת\"']+(?:[ ]+(?:בר|בן|ב\"ר)[ ]+[א-ת\"']+)*"
solo=r"(?:רבא|רבה|אביי|שמואל|רבינא|עולא|לוי|אמימר|זעירא|זירא|זעירי|חזקיה|קרנא|ינאי|גניבא|סומכוס|הלל|שמאי|רמי|מרימר|אסי|אמי|ריש לקיש|יהושע|אליעזר|עקיבא|מאיר|יהודה|שמעון|יוסי|יוחנן|ישמעאל|תחליפא|נחמני|כהנא|פפא|אשי|חסדא|הונא|חנינא|נחמן|יוסף)"
rx=re.compile(r"(?<![א-ת\"'])(?<!'')"+pre+"(?:"+abbr+"|"+tit+"|"+solo+")(?![א-ת\"'])")
def units(ch):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-yevamot-{ch}/leokmei.md').read()
    return {int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',s)}
def mask(line):
    m=list(line)
    st=[];
    i=0
    while i<len(line):
        c=line[i]
        if c=='{':
            mm=re.match(r'\{([^:{}\s]{1,3}):',line[i:])
            st.append((i,mm[1] if mm else ''))
        elif c=='}' and st:
            j,t=st.pop()
            if t in('אם','פס','דה','דמ','ב','מש'):
                for k in range(j,i+1): m[k]='§'
        i+=1
    for j,t in st:
        if t in('אם','פס','דה','דמ','ב','מש'):
            for k in range(j,len(line)): m[k]='§'
    r=''.join(m)
    r=re.sub(r'\[(?:כותרת|צד|תוס|מקור|דף|קבוע)[^\]]*\]',lambda x:'§'*len(x[0]),r)
    return r
