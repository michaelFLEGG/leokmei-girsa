# fix.py <קידומת> <פרק> <תיקייה> < שורות: u|small|קטן   u|title|נוסח מלא   u|drop|   u|add|נוסח  (add: מעל השורה הראשונה ביחידה)
import json,re,sys
X,p,j=sys.argv[1:4]; S='/tmp/claude-0/s/892961304054/scratchpad/'; f=f'{S}{X}{p}-titles.json'; T=json.load(open(f))
src=open(f'/home/user/leokmei-girsa/_work/sakem/{j}/leokmei.md').read()
strip=lambda s: re.sub(r'\{[^:{}]{1,3}:|\}','',s)
for l in sys.stdin:
    if '|' not in l: continue
    u,op,v=[x.strip() for x in l.rstrip('\n').split('|',2)]
    if u.startswith('?'): M=[e for e in T if u[1:] in strip(e.get('title') or e.get('new') or '')]
    else: u=int(u); M=[e for e in T if e['u']==u]
    if op=='addk':
        k,t=v.split('^^'); n=[x for x in strip(re.search(rf'⟦{u}⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)[1]).split('\n') if k in x]
        print('נוסף' if len(n)==1 else '!! מפתח',u,len(n)); 
        if len(n)==1: T.append(dict(u=u,key=k,title=t))
        continue
    if op=='add':
        b=re.search(rf'⟦{u}⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)[1].split('\n')
        t=next(x for x in b if x and not x.startswith('[') ); k=re.split(r"\[תוס'",strip(t))[0][:34].strip()
        T.append(dict(u=u,key=k,title=v)); print('נוסף',u,k); continue
    if len(M)!=1: print('!!',u,len(M)); continue
    e=M[0]
    if op=='drop': T.remove(e); print('ירד',u); continue
    k='title' if 'title' in e else 'new'; cur=e[k]; ex=k=='new' and not cur.startswith('(נושא)'); body=re.sub(r'^\[כותרת-נושא:|\]$','',cur) if ex else cur
    if op=='small':
        i=body.index('{הס:-'); body=body[:i]+'{הס:- '+v+'}'
    else: body=v
    e[k]='[כותרת-נושא:'+body+']' if ex else body; print(u,e[k])
json.dump(T,open(f,'w'),ensure_ascii=False,indent=1)
