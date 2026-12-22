# nm.py X p u substr [newold newnew] : מחיקת עריכת שם ביחידה (old מכיל substr) או החלפתה
import sys,json
S='/tmp/claude-0/s/892961304054/scratchpad/';X,p,u,s=sys.argv[1:5];f=f'{S}{X}{p}-names.json';d=json.load(open(f));o=[]
n=0
for e in d:
  if str(e['u'])==u and s in e['old']:
    n+=1;print('-',e['old'],'=>',e['new'])
    if len(sys.argv)>5: e=dict(e,old=sys.argv[5],new=sys.argv[6]);o.append(e)
  else: o.append(e)
json.dump(o,open(f,'w'),ensure_ascii=False,indent=1);print(n)
