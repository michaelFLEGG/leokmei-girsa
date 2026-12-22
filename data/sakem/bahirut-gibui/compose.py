# compose.py <פרק> <jid>: שמות + כותרות -> m<פרק>-edits.json (הכותרת מעל כותרת הצד)
import json,re,sys
p,j=sys.argv[1:3]; X=sys.argv[3] if len(sys.argv)>3 else 'm'; S='/tmp/claude-0/s/892961304054/scratchpad/'
src=open(f'/home/user/leokmei-girsa/_work/sakem/{j}/leokmei.md').read()
cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
strip=lambda s: re.sub(r'\{[^:{}]{1,3}:|\}','',s); E=[]
def ap(u,o,n,w):
    assert cur[u].count(o)==1,(u,cur[u].count(o),o); cur[u]=cur[u].replace(o,n); E.append(dict(u=u,old=o,new=n,why=w))
for e in json.load(open(f'{S}{X}{p}-names.json')): ap(e['u'],e['old'],e['new'],e['why'])
for e in json.load(open(f'{S}{X}{p}-titles.json')):
    if 'old' in e: ap(e['u'],e['old'],e['new'],'בה1: ניסוח הכותרת'); continue
    L=cur[e['u']].split('\n'); k=[i for i,l in enumerate(L) if e['key'] in strip(l)]; assert len(k)==1,(e,k); i=j0=k[0]
    while i>0 and L[i-1].startswith('[צד:'): i-=1
    n=1
    while cur[e['u']].count('\n'.join(L[i:i+n]))!=1: n+=1
    o='\n'.join(L[i:i+n]); ap(e['u'],o,'(נושא) '+e['title']+'\n'+o,'בה1: כותרת לסוגיה')
json.dump(E,open(f'{S}{X}{p}-edits.json','w'),ensure_ascii=False,indent=1); print(p,len(E),'עריכות')
import difflib
new=re.sub(r'(⟦(\d+)⟧[^\S\n]*)([\s\S]*?)(?=\n⟦\d+⟧|\Z)',lambda m:m[1]+cur[int(m[2])],src)
open(f'{S}{X}d{p}.txt','w').write('\n'.join(difflib.unified_diff(src.split('\n'),new.split('\n'),n=3,lineterm='')))
