import json,glob,re,os
ex=''.join(open('docs/sakem-lean/'+f).read() for f in ('bahirut-dugmaot.md','kit-bahirut.md','bahirut-tadrich.md'))
n=lambda s:re.sub(r'\s+',' ',s)
R=[];O=[]
for f in sorted(glob.glob('data/sakem/out/sukkah*.json')+glob.glob('data/sakem/out/berakhot*.json')):
    o=json.load(open(f)); 
    if 'בהירות' not in o.get('title',''): continue
    d='data/sakem/decisions/'+o['jid']+'.json'
    if not os.path.exists(d): continue
    dec=json.load(open(d))['dec']
    for x in o['items']:
        if dec.get(x['iid'],{}).get('act')!='accept' or x.get('nochange'): continue
        ol=x['orig'].split('\n'); 
        L=x['text'].split('\n')
        for i,l in enumerate(L):
            m=re.match(r'^(?:\(נושא\) |\[כותרת-נושא:)(.*?)\]?$',l)
            if m and l not in ol and '{הס:' in l:
                core=m[1].split('{הס')[0].strip()
                if core[:14] in ex: continue
                hs=re.search(r'\{הס:- ?([^}]*)',l)
                R.append((o['jid'],x['iid'],m[1]))
            if l.startswith('[צד:העולה') and i+1<len(L) and l not in ol:
                if L[i+1][8:40] not in ex: O.append((o['jid'],x['iid'],L[i+1]))
print(len(R),len(O))
for r in R[::max(1,len(R)//70)]: print('|'.join(r))
print('---');[print('|'.join(r)) for r in O]
