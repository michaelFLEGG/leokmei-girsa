import json,re
S='/tmp/claude-0/s/892961304054/scratchpad/'; R='/home/user/leokmei-girsa/'
sy=json.load(open(R+'data/sakem/sync-state.json'))['jobsPut']; J={re.search(r'-p(\d)-',k)[1]:v for k,v in sy.items() if 'meilah' in k and '1451' in k}
T={259:'[כותרת-נושא:מיצוי חטאת העוף {הס:- מעכב, או רק שהנשאר ימצה}]'}
strip=lambda s: re.sub(r'\{[^:{}]{1,3}:|\}','',s)
for p,j in sorted(J.items()):
    src=open(f'{R}_work/sakem/{j}/leokmei.md').read(); cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
    full='\n'.join(cur.values()); E=[]
    def ap(u,o,n,w): assert cur[u].count(o)==1,(u,cur[u].count(o),o); cur[u]=cur[u].replace(o,n); E.append(dict(u=u,old=o,new=n,why=w))
    if p=='2':
        o=[l for l in cur[259].split('\n') if l.startswith('[כותרת-נושא:')][0]; ap(259,o,T[259],'בה1: סימן תוס\' חוזר למקומו')
        u=[k for k,v in cur.items() if '(נושא) מיצוי חטאת העוף' in v][0]; o=[l for l in cur[u].split('\n') if '(נושא) מיצוי חטאת העוף' in l][0]
        ap(u,o,'(נושא) מיצוי בחטאת העוף {אם:לרבי ישמעאל} {הס:- אם מעכב, ושני תנאי}','בה1: סימן תוס\' חוזר למקומו')
    else:
        lo,hi={'1':(197,231),'5':(792,842)}[p]
        for e in json.load(open(f'{S}m{p}-names.json')):
            if not lo<=e['u']<=hi: continue
            if e['new'] in cur[e['u']]: print('כבר בנוסח',e['u']); continue
            ap(e['u'],e['old'],e['new'],e['why'])
        for e in json.load(open(f'{S}m{p}-titles.json')):
            if not lo<=e['u']<=hi or e.get('title','').split(' {')[0] in full and 'old' not in e: continue
            if 'old' in e:
                if e['new'] in cur[e['u']]: continue
                ap(e['u'],e['old'],e['new'],'בה1: ניסוח הכותרת'); continue
            L=cur[e['u']].split('\n'); k=[i for i,l in enumerate(L) if e['key'] in strip(l)]; assert len(k)==1,e; i=k[0]
            while i>0 and L[i-1].startswith('[צד:'): i-=1
            o=L[i]; n=1
            while cur[e['u']].count('\n'.join(L[i:i+n]))!=1: n+=1
            o='\n'.join(L[i:i+n]); ap(e['u'],o,'(נושא) '+e['title']+'\n'+o,'בה1: כותרת לסוגיה')
    json.dump(E,open(f'{S}f{p}-edits.json','w'),ensure_ascii=False,indent=1); print(p,j,len(E)); [print('  ',e['u'],e['new'][:150].replace('\n',' / ')) for e in E]
