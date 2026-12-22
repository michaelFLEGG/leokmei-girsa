import re
N=r"(רבה|רבא|רב |רב:|רב\}|אביי|רבינא|שמואל|עולא|זעירי|חזקיה|ר\"ל|ר''ל|ריב\"ל|ריב''ל|רי\"ו|רי''ו|ריו|ר\"נ|ר''נ|ר\"ח|ר''ח|ר\"ז|ר''ז|ר\"פ|ר''פ|רפ|ארנב|רנב|רהב|רחב|ראב\"א|ראבד|רב |אר\"|א\"ר|ר\"כ|רי\"ר|רבר|רב\"ח|רב''ח|מב|אר''|רשב\"ל|ר\"א|ר''א|רוש|רה\"מ|רמ|מ\"ז|מר|רז)"
for ch in range(1,10):
    src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-nazir-{ch}/leokmei.md').read()
    daf=None
    for m in re.finditer(r'⟦(\d+)⟧([^\n]*)\n([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src):
        u,h,b=int(m[1]),m[2],m[3]
        d=re.findall(r'\[דף:([^\]]+)\]',b)
        if d: daf=d[-1]
        if 'כותרת' in h: continue
        for l in b.split('\n'):
            x=re.match(r"^(?:\(תשובה\)|\(רקע\)|•|-|\s|\{ב:[^}]*\}|\{הס:[^}]*\})*\{אם:([^}]*)\}",l)
            if x and re.search(N,x[1]+' ') : print(ch,u,daf,'|',l[:150])
