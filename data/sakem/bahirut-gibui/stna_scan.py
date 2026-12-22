import re
names=r"(?<![א-ת\"'])(?:[ובכלדמשה]{0,3})(?:ר['\"׳״]{1,2}[א-ת\"']*[א-ת']?|רב(?:י|א|ה|ינא)?|אביי|שמואל|עולא|אמימר|מר|בן [א-ת]+|בר [א-ת]+|הלל|שמאי|סומכוס|מנימין|לוי|חזקיה|זעירי|תנא קמא|רשב[א-ת\"']*|ראב[א-ת\"']*|ריב[א-ת\"']*|רש[א-ת]*\"[א-ת]|רנב[א-ת\"']*|אר[א-ת]*['\"]+[א-ת]+)(?![א-ת\"'])"
for c in range(1,10):
    s=open(f'stna_v{c}.txt').read()
    u=None
    for line in s.split('\n'):
        m=re.match(r'⟦(\d+)⟧',line)
        if m: u=m[1]; line=line[m.end():]
        if line.startswith('[כותרת') or line.startswith('(נושא)') or line.startswith('[צד:'): continue
        t=re.sub(r'\{אם:[^{}]*\}','§',line)
        t=re.sub(r'\{(?:פס|דה):[^{}]*\}','',t)
        for x in re.finditer(names,t):
            print(c,u,x[0],'|',t[max(0,x.start()-25):x.end()+25])
