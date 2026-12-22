import json,sys,re,random,os
sys.argv=[sys.argv[0]]+sys.argv[1:]
S='/tmp/claude-0/s/892961304054/scratchpad'
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open(S+'/cal.py').read())
seed=int(sys.argv[1]); OL=[a.split(':') for a in sys.argv[2:]]; random.seed(seed); random.shuffle(R); random.shuffle(O)
U={t for f in glob.glob(S+'/key*.json') if f!=S+f'/key{seed}.json' for _,t,_ in json.load(open(f))}
R=[r for r in R if r[2] not in U]; pass
norm=lambda s:re.sub(r'[^א-ת]','',re.sub(r'\{[^{}:]{1,4}:','',s))

def tx(j,i):
    x=[x for x in json.load(open(f'data/sakem/out/{j}.json'))['items'] if x['iid']==i][0]; L=x['text'].split('\n')
    return next(L[n+1] for n,l in enumerate(L) if l.startswith('[צד:העולה') and L[n+1] not in x['orig'])
O=[(j,i,tx(j,i)) for j,i in OL]
out=[];key=[];used=set();k=0
def seg(jid,iid):
    o=json.load(open(f'data/sakem/out/{jid}.json')); x=[x for x in o['items'] if x['iid']==iid][0]
    q=json.load(open(f'data/sakem/queue/{jid}.json'))
    ids=set(map(str,x['ids'])); dafs=[]
    last=None
    for u in q['units']:
        d=u.get('daf') or u.get('a') or last; last=d
        if str(u['id']) in ids and d and d not in dafs: dafs.append(d)
    return o['slug'],x,dafs
P={}
def gem(slug,dafs):
    if slug not in P:P[slug]=json.load(open(f'data/sources/{slug}.json'))['pages']
    return '\n'.join(f'## {d}\n'+(('\n'.join(P[slug][d]['gemara']) if isinstance(P[slug][d]['gemara'],list) else str(P[slug][d]['gemara'])) if d in P[slug] else '(חסר)') for d in dafs)
for jid,iid,t in R:
    if k==15: break
    if (jid,iid) in used: continue
    try: slug,x,dafs=seg(jid,iid)
    except Exception as e: continue
    if not dafs: continue
    L=x['text'].split('\n'); i=[j for j,l in enumerate(L) if t in l and ('נושא' in l)][0]
    nxt=next((l for l in L[i+1:] if not re.match(r'^\[(דף|מקור|קבוע|צד|משנה|גמרא|כותרת)|^\(נושא',l) and len(norm(l))>8),None)
    if not nxt: continue
    ol=x['orig'].split('\n'); key12=norm(nxt)[:14]
    c=[j for j,l in enumerate(ol) if key12 in norm(l)]
    if len(c)!=1: continue
    j=c[0]; old=None
    for b in range(j-1,max(-1,j-5),-1):
        if re.match(r'^\(נושא\)|^\[כותרת-נושא',ol[b]): old=ol[b]; break
        if not re.match(r'^\[',ol[b]): break
    k+=1; used.add((jid,iid))
    ol.insert(j,f'<<< כאן כותרת {k}'+(f' (הנוסח הקיים: {old})' if old else ' (אין כותרת קיימת)')+' >>>')
    out.append(f'# פריט {k} · {slug}\n### הנוסח שלפני התיקון\n'+'\n'.join(ol)+'\n### הגמרא\n'+gem(slug,dafs)); key.append((k,t,old))
for m,(jid,iid,t) in enumerate(O[:3],1):
    slug,x,dafs=seg(jid,iid)
    L=x['text'].split('\n'); i=L.index(t); prev=next(l for l in reversed(L[:i-1]) if len(norm(l))>8 and not l.startswith('['))
    ol=x['orig'].split('\n'); c=[j for j,l in enumerate(ol) if norm(prev)[-14:] in norm(l)]
    if c: ol.insert(c[-1]+1,f'<<< כאן "העולה" {m} >>>')
    out.append(f'# "העולה" {m} · {slug}'+('' if c else ' (בסוף הסוגיה העיקרית שבקטע)')+'\n### הנוסח שלפני התיקון\n'+'\n'.join(ol)+'\n### הגמרא\n'+gem(slug,dafs)); key.append(('ע'+str(m),t,None))
txt='\n\n'.join(out); open(f'{S}/cal{seed}.md','w').write(txt); json.dump(key,open(f'{S}/key{seed}.json','w'),ensure_ascii=False); print(len(txt),k,len(out))
