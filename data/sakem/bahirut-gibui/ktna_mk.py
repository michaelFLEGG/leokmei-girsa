import re,json,sys
exec(open('/tmp/claude-0/s/892961304054/scratchpad/ktna_scan.py').read())
P=r'(?:ו|ד|ל|כ|ש|מ|ב|ה){0,3}'
# unit: names (without prefix); '!x' = skip occurrence followed by x
M={1:{64:'שמואל',107:'רב חסדא',139:'רב|חייא',192:'ר"י',333:'רב',550:'רבא',573:'רב שרביא',627:'שמואל',629:'שמואל',636:'שמואל'},
2:{1003:'רבי',1106:'שמואל',1009:'רבי',1017:'רבי',1025:'רבא',1210:'רבי|בר נפחא',1226:'רבי',1257:'רבי יוסי',1302:'רבי',1310:'אביי'},
3:{1373:'ר"מ',1405:'עקיבא בן יוסף',1531:'ר"מ',1730:'רבה',1736:'אביי',1767:'רבן גמליאל|ר\' יהושע',1773:'ר"ש',1784:'רבי יהודה|רבי דוסא',1859:'חזקיה',1960:'ר"ח'},
4:{2150:'רבה',2159:'ר"ש',2181:'שמואל|רב',2210:'רפרם',2298:'ר\' אליעזר בן יעקב',2394:'שמואל',2435:'רבין',2476:'רב יוסף',2482:'רב',2507:'רבי'},
5:{2738:'רב',2756:'רבי יוסי',2870:'שמואל',2928:'נחום איש גליא',2941:'עולא|רב|שמואל',3024:'רב מלכיו|רב מלכיא',3083:'רבא',3115:'בן עזאי',3227:'אביי'},
6:{3449:'רבי',3460:'רבי',3471:'רבי!|הונא',3498:'רבי יוסי|רבי מאיר'},
7:{3816:'יהודה|שמואל',3860:'אלעזר'},
8:{3988:'חנניה',4038:'ר"פ|רבא',4114:'עולא'},
9:{4167:'רב יוסף',4262:'רבא',4441:'אבא שאול|חנן'},
10:{4646:'שמואל',4518:'רב יהודה',4566:'רב יוסף',4668:'אביי קשישא|בן ננס',4690:'רב יוסף'},
11:{4737:'רבא',4776:'רב יוסף',4885:'רבי'},
12:{4928:'רב|שמואל',4943:'רבי מנחם',4978:'ר"ל',4994:'רבינא',5009:'רבינא',5032:'רבי',5048:'רבי אפס|ר\' אפס|רבי|לוי|שמעון|גמליאל|חנינא בר חמא',5077:'חייא',5086:'רבי|ר\''},
13:{5120:'רב',5144:'חנן בן אבישלום|אדמון',5149:'חנן',5154:'אדמון בן גדאי|חנן המצרי|חנן בן אבישלום|אדמון|חנן|נחום',5172:'שמואל',5270:'רבי',5295:'חנן',5301:'חנן',5324:'אדמון',5328:'אדמון',5346:'אדמון',5349:'אדמון|חנן',5384:'אדמון',5433:'רשב"ג',5484:'רב יוסף',5541:'רבי יצחק נפחא|רבי אושעיא ברבי|ר"ל'}}
SKIP={(5048,'רבי מפני')}
C={2:{1069:['א. אביי','ב. רבא','ג. רב אסי'],1083:['א. אביי','ב. ר"א'],1291:['א. רב פפי','ב. ר"פ','ג. ר"א']},
5:{2988:['ר"ה','ר"א']},7:{3784:['אביי','רבא']},9:{4167:['רב נחמן','אביי','אמימר'],4174:['א. אביי','ב. ר"א']}}
DASH={1069,1083,1291,4174}
BAD={'28b','77b','82b','112b'}
def daf_of(p):
    d=None;out={}
    for u,t in units2(p).items():
        m=re.findall(r'\[מקור:(\d+[ab])',t); h=re.findall(r'\[דף:([^\]]+)\]',t)
        if m: d=m[0]
        elif h:
            g={'כח:':'28b','עז:':'77b','פב:':'82b','קיב:':'112b'}; d=g.get(h[0],h[0])
        out[u]=d
    return out
MASK=r'\{(?:פס|דה|דמ):[^{}]*\}|\{אם:[^{}]*\}|\[(?:צד|כותרת|מקור|דף|תוס|קבוע|משנה|גמרא)[^\]\n]*\]|(?m:^\(נושא\).*$)'
total={}
for p in range(1,14):
    U=units2(p); D=daf_of(p); edits=[]
    for u in sorted(set(M.get(p,{}))|set(C.get(p,{}))):
        assert D[u] not in BAD,(p,u)
        t=U[u]; ch=[]  # (start,end,repl,why)
        for lab in C.get(p,{}).get(u,[]):
            m=list(re.finditer(r'\{אם:\s*('+re.escape(lab)+r')\s*:\s*\}[ \t]*',t)); assert len(m)==1,(p,u,lab,len(m))
            m=m[0]; pre='' if m.start()==0 or t[m.start()-1]=='\n' else '\n'
            dash='- ' if u in DASH else ''
            why='בה5, בה10: שם התנא/האמורא בכותרת הצד, באותה תבנית' 
            ch.append((m.start(),m.end(),f'{pre}[צד:{dash}{m[1]}:]\n','c'))
        if u in M.get(p,{}):
            masked=[(m.start(),m.end()) for m in re.finditer(MASK,t)]
            names=M[p][u].split('|')
            for n in sorted(names,key=len,reverse=True):
                n=n.rstrip('!')
                rx=re.compile(r'(?<![א-ת"\'׳״])'+P+re.escape(n)+r'(?![א-ת"׳״])'+('' if n.endswith("'") else r"(?!')"))
                got=0
                for m in rx.finditer(t):
                    a,b=m.span()
                    if any(a<y and b>x for x,y in masked): continue
                    if any(a<y and b>x for x,y,*_ in ch): continue
                    if any(u==su and t[a:].lstrip('ודלכשמבה').startswith(s) for su,s in SKIP) or (u==5048 and t[a:a+9]=='רבי מפני '): continue
                    ch.append((a,b,'{אם:'+m[0]+'}','m')); got+=1
                if not got: print('לא נמצא',p,u,n)
        ch.sort()
        # build segments
        def uniq(a,b):
            while t.count(t[a:b])!=1:
                moved=False
                if a>0 and t[a-1]!='\n':
                    a-=1
                    while a>0 and t[a-1] not in ' \n': a-=1
                    moved=True
                if t.count(t[a:b])==1: break
                if b<len(t) and t[b]!='\n':
                    b+=1
                    while b<len(t) and t[b] not in ' \n': b+=1
                    moved=True
                if not moved:
                    if a>0: a-=1
                    else: b+=1
            return a,b
        def bounds(a,b):
            while a>0 and t[a-1] not in ' \n}{[]': a-=1
            while b<len(t) and t[b] not in ' \n}{[]': b+=1
            return a,b
        segs=[]
        for c in ch:
            a,b=uniq(*bounds(c[0],c[1]))
            seg=[a,b,[c]]
            while segs and segs[-1][1]>seg[0]:
                s=segs.pop(); a,b=uniq(min(s[0],seg[0]),max(s[1],seg[1])); seg=[a,b,s[2]+seg[2]]
            segs.append(seg)
        for a,b,cs in segs:
            new='';pos=a
            for x,y,r,k in sorted(cs):
                new+=t[pos:x]+r; pos=y
            new+=t[pos:b]
            kinds={k for *_,k in cs}
            why='בה5, בה10: שם החכם בכותרת הצד, שיטות באותה תבנית' if 'c' in kinds else 'בה10: שם מסומן'
            edits.append({'u':u,'old':t[a:b],'new':new,'why':why})
    json.dump(edits,open(f'/tmp/claude-0/s/892961304054/scratchpad/kt{p}-names.json','w'),ensure_ascii=False,indent=0)
    total[p]=(len(edits),sum(e['new'].count('{אם:')-e['old'].count('{אם:') for e in edits if '[צד:' not in e['new']),sum(e['new'].count('[צד:') for e in edits))
print(total)
