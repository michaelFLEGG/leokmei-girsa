import re,sys
exec(open('psnb-view.py').read().split("if __name__")[0])
N=r"(?:ו|ד)?(?:ר'|ר[\"״]|רבי |רבין|רב |רבה|רבא|אביי|אמימר|רבינא|שמואל|עולא|אר[\"״]|א[\"״]ר|אמר ר|ריב|ראב|רחב|רשב|רהב|איסי|ריש|חזקיה|לוי|אריב|ואר|ארשב|רש\"י)"
for ch in (6,7,8,9,10):
    print('=====',ch)
    s=load(ch); msh=False; hdr=None
    for m in re.finditer(r'⟦(\d+)⟧([\s\S]*?)(?=⟦|\Z)',s):
        u,t=m[1],m[2]
        for line in t.split('\n'):
            if line.startswith('[משנה') or line.startswith('משנה') or line.startswith('{דה:משנה'): msh=True
            if line.startswith('[גמרא'): msh=False
            if line.startswith('[צד:'): hdr=line; continue
            if line.startswith('[כותרת'): hdr=None; msh=False; continue
            if msh: continue
            p=re.sub(r'^(?:\(רווח\) )?(?:\{[^{}]*•[^{}]*\})?\s*(?:\{ב:[א-ת]\.?\s*\}\s*)?(?:\{אם:[א-ת]\.\s*\})?\s*','',line)
            if re.match(r'(\{(אם|ב):)?\s*'+N,p): print(u[-6:],hdr or '-','||',line[:75])
