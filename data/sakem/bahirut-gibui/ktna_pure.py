import re,sys
sys.path.insert(0,'.')
from ktna_scan import *
NM=r'(?:ו)?(?:ארנב"י|ארשב"ל|אר"[א-ת]"?[א-ת]?|רבא|רבה|'+ACR+r'|(?:רב |רבי |ר\' |רבן )?(?:'+NAMES+r'|חזקיה|רבין|אמימר|מרימר))'
pure=re.compile(r'^(?:•\s*|\(תשובה\)\s*|\(רווח\)\s*|-\s*)*\{אם:\s*((?:[•\-]\s*)?(?:[א-כ]{1,2}\.\s*)?'+NM+r')\s*:\s*\}(\s*)')
def run():
    out=[]
    for p in range(1,14):
        mish=False
        for u,t in units2(p).items():
            lines=t.split('\n')
            for i,ln in enumerate(lines):
                if '[משנה' in ln: mish=True
                if '[גמרא' in ln: mish=False
                if mish: continue
                c=clean(ln)
                m=pure.match(c)
                if m: out.append((p,u,i,lines,m))
    return out
