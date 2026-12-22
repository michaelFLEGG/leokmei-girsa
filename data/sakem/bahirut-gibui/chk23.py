import re,collections
def vis(s):
    s=re.sub(r"\[תוס':\d+\]",'',s)
    s=re.sub(r'\{(אם|הס|ב|כב|פס|דה):','',s).replace('}','')
    return re.sub(r'\s+',' ',s).strip()
def words(s):
    s=vis(s); s=re.sub(r'\[צד:([^\]]*)\]',r'\1',s)
    return re.findall(r'[א-ת"\']+',s)
for f in ('erd2.txt','erd3.txt'):
    L=open(f).read().split('\n')[2:]
    c=collections.Counter(); names=0
    i=0
    while i<len(L):
        if L[i][:1] in '-+' and L[i]:
            m=[];p=[]
            while i<len(L) and L[i][:1] in('-','+') and L[i]:
                (m if L[i][0]=='-' else p).append(L[i][1:]); i+=1
            hm=[x for x in m if 'כותרת-נושא' in x or x.startswith('(נושא)')]
            hp=[x for x in p if 'כותרת-נושא' in x or x.startswith('(נושא)')]
            for x in hp:
                t=vis(re.sub(r'^\[כותרת-נושא:|\]$|^\(נושא\) ','',x))
                if len(t)>62: print('LONG',len(t),t)
            c['new-topic' if len(hp)>len(hm) else 'topic-edit' if hp else 'body']+=max(1,len(hp))
            bm=[x for x in m if x not in hm]; bp=[x for x in p if x not in hp]
            if words(' '.join(bm))!=words(' '.join(bp)): print('WORDS',bm,bp)
            names+=sum(x.count('{אם:') for x in p)-sum(x.count('{אם:') for x in m)
            nh=sum(x.count('{אם:') for x in bp)-sum(x.count('{אם:') for x in bm)
            c['names-body']+=nh; c['names-head']+=sum(x.count('{אם:') for x in hp)-sum(x.count('{אם:') for x in hm)
            c['side']+=sum('[צד:' in x for x in bp)-sum('[צד:' in x for x in bm)
        else: i+=1
    print(f,dict(c),'names',names)
for t in ["לשון 'ועוד' במשנה - כשלא הפסיקוהו בעניין אחר","כפניות - האם מערבין בהן - ובטומאה שאני, שראוי למתקן באור",'מים ומלח יחד - בעירוב ובכסף מעשר - כשנתן לתוכן שמן','ריבה ומיעט או כלל ופרט - בכסף מעשר - נפק"מ בציר ובעופות','פסי ביראות - רק לעולי רגלים - לבהמתם, ולאדם ברחבין']: print(len(t),t)
