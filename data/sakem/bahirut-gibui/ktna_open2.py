import re,sys
sys.path.insert(0,'.')
from ktna_scan import *
NM=r'(?:ארחב"י|ארנב"י|ארשב"ל|אר"[א-ת]"?[א-ת]?|רבא|'+ACR+r'|'+NAMES+r'|חזקיה|רבין|אמימר|מרימר|ר"[א-ת])'
for p in map(int,sys.argv[1:]):
    print('=== פרק',p)
    mish=False
    for u,t in units2(p).items():
        for ln in clean(t).split('\n'):
            if '[משנה' in ln: mish=True
            if '[גמרא' in ln: mish=False
            if mish or ln.startswith('[צד'): continue
            s=re.sub(r'\{(?:אם|ב|נש|מש|הס):|[{}]|\[[^\]]*\]|\(תשובה\)|\(רווח\)|\(רקע\)',' ',ln)
            s=re.sub(r'^[\s•\-|]*(?:[א-כ]{1,2}\.\s*)?[\s•\-]*','',s)
            s=re.sub(r'\s+',' ',s)
            m=re.match(r'^(?:ו?(?:ה)?(?:אמר|אמרה|א"ל|א"ר|ענה|מתקיף|תני|בעי|שלח|תנא) )?(?:ו|ד)?'+NM+r'(?![א-ת"\'])[^:?!.]{0,24}:',s)
            if m: print(u,'|',ln[:80])
