# spl.py <X> <פרק> <prep-dir>: stdin  u|old|new  ( ' // ' = שורה חדשה) - מוסיף לעריכות השמות, עם בדיקת יחידות
import json,re,sys
X,p,j=sys.argv[1:4];S='/tmp/claude-0/s/892961304054/scratchpad/';f=f'{S}{X}{p}-names.json';d=json.load(open(f))
src=open(f'/home/user/leokmei-girsa/_work/sakem/{j}/leokmei.md').read()
cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
for e in d: cur[e['u']]=cur[e['u']].replace(e['old'],e['new'],1)
W=lambda s:re.sub(r'[\s•\-]+','',re.sub(r'\{[^:{}]{1,3}:|\}|\[צד:|\]|:','',s))
for l in sys.stdin.read().strip().split('\n'):
    u,o,n=[x for x in l.split('|')]; u=int(u.strip()); o=o.strip('\r').replace(' // ','\n'); n=n.replace(' // ','\n')
    if n.startswith('\n') and cur.get(u,'').count(' '+o)==1: o=' '+o
    c=cur.get(u,'').count(o)
    if c!=1: print('!!',u,c,o); continue
    if W(o)!=W(n): print('!! מילים',u,o,n); continue
    if u in [] : continue
    cur[u]=cur[u].replace(o,n); d.append(dict(u=u,old=o,new=n,why='בה10: האמורא בכותרת הצד'))
json.dump(d,open(f,'w'),ensure_ascii=False,indent=1)
