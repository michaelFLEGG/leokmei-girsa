import re,sys
sys.path.insert(0,'.')
from ktna_scan import *
NM=r'(?:'+ACR+r'|'+NAMES+r'|חזקיה|רבין|אמימר|מרימר)'
for p in map(int,sys.argv[1:]):
    print('=== פרק',p)
    mish=False; prevside=None
    for u,t in units2(p).items():
        for ln in clean(t).split('\n'):
            if '[משנה' in ln: mish=True
            if '[גמרא' in ln: mish=False
            if mish: continue
            s=ln
            s2=re.sub(r'\{אם:([^{}]*)\}',r'‹\1›',s)
            s2=re.sub(r'^(?:\s|•|\(תשובה\)|\(רווח\)|\(רקע\)|-|\[[^\]]*\]|\{ב:[^{}‹]{0,8}\})*','',s2)
            s2=re.sub(r'^\{(?:ב|נש|מש|הס):\s*[•\-]?\s*','',s2)
            m=re.match(r'^(?:[אבגדהוז]\.\s*)?(?:ואמר |אמר |א"ל |א"ר |וא"ל )?(‹[^›]*›|(?:ו)?'+NM+r'(?![א-ת"\']))([^:‹]{0,22}(?:‹[^›]*›)?[^:‹]{0,12}):',s2)
            if m: print(u,'|',ln[:95])
