import re
from collections import Counter
for c in '1245':
    t=open(f'/tmp/claude-0/s/892961304054/scratchpad/md{c}.txt').read()
    B,H=Counter(),Counter()
    for l in t.split('\n'):
        if l[:3] in('---','+++') or not l or l[0] not in '+-' : continue
        k=1 if l[0]=='+' else -1
        d=H if 'נושא' in l[:14] else B
        for x in re.findall(r'\{אם:([^{}]*)\}',l): d[x]+=k
    print(c,sum(v for v in B.values() if v>0),{k:v for k,v in B.items() if v},'| H',sum(v for v in H.values() if v>0),dict(H))
for s in ["נותר ופיגול שמועלין בהם - ראיה להיתר אכילה - אם היה שהות לזרוק","אין מעילה ויש איסור - והרי ממון כהן, או ממון בעלים","מלקות באיברין לרי\"ו - בכזית, ובשמונה שרצים בכעדשה"]: print(len(s))
