# sd.py <X> <slug>: stdin  p u|pre|raw|post   => השם raw עובר לכותרת צד. raw שמתחיל ב-~ = תירוץ (מקף). ללא ':' אם raw מסתיים ב-? או ,
import json,re,sys
X,slug=sys.argv[1:3];S='/tmp/claude-0/s/892961304054/scratchpad/';C={};D={}
W=lambda s:re.sub(r'[\s•\-]+','',re.sub(r'\{[^:{}]{1,3}:|\}|\[צד:|\]|:','',s))
def load(p):
    if p in C: return
    src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-{slug}-{p}/leokmei.md').read()
    cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
    d=json.load(open(f'{S}{X}{p}-names.json'))
    for e in d:
        if e['u'] in cur: cur[e['u']]=cur[e['u']].replace(e['old'],e['new'],1)
    C[p]=cur;D[p]=d
ok=0
for l in sys.stdin.read().strip('\n').split('\n'):
    if not l.strip(): continue
    h,pre,raw,post=l.split('|',3); p,u=h.split(); u=int(u); load(p)
    dash=raw.startswith('~'); raw=raw.lstrip('~'); old=pre+raw+post; t=C[p].get(u,'')
    if t.count(old)!=1: print('!!',p,u,t.count(old),old); continue
    i=t.index(old); ls=t.rfind('\n',0,i)+1; head=t[ls:i]
    if not pre and re.fullmatch(r'\s*(\{ב:)?•?\}?\s*',head) and head: old=head+old; 
    name=re.sub(r'\{[^:{}]{1,3}:|\}|•','',raw).strip().rstrip(',:-').strip()
    name=re.sub(r'\s+',' ',name)
    if not re.search(r'[?]$',name): name+=':'
    pr=re.sub(r'\s*-?\s*$','',pre)
    lead=(pr+'\n') if pr.strip() else ('' if (not head.strip() or old.startswith(head) and head) else '\n')
    if not pre and head.strip() and lead=='\n':
        # מסיר רווח תלוי לפני
        if t.count(' '+old)==1: old=' '+old
    new=lead+'[צד:'+('- ' if dash else '')+name+']\n'+re.sub(r'^\s*[:,\-]?\s*','',post)
    if t.count(old)!=1: print('!! ייחוד',p,u,old); continue
    a,b=W(old),W(new)
    if a.replace(',','')!=b.replace(',',''): print('!! מילים',p,u,repr(old),repr(new)); continue
    if t.replace(old,new).count('{')!=t.replace(old,new).count('}'): print('!! סוגר',p,u,repr(new)); continue
    C[p][u]=t.replace(old,new); D[p].append(dict(u=u,old=old,new=new,why='בה10: האמורא בכותרת הצד')); ok+=1
for p in D: json.dump(D[p],open(f'{S}{X}{p}-names.json','w'),ensure_ascii=False,indent=1)
print('נוספו',ok)
