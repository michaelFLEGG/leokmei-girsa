# mkdiff.py <קידומת> <פרק> <jid>
import json,difflib,sys,re
X,p,j=sys.argv[1:4]; S='/tmp/claude-0/s/892961304054/scratchpad/'; w=lambda s:re.sub(r'[\s.]+','',re.sub(r'\{[^:{}]{1,3}:|\}|\[צד:-? ?|[\]:]','',re.sub(r'(?m)^(\(נושא\)|\[כותרת-נושא:).*$','',s)))
f=open(f'{S}{X}d{p}.txt','w'); bad=[]
for x in json.load(open(f'/home/user/leokmei-girsa/data/sakem/out/{j}.json'))['items']:
    if 'text' not in x: continue
    x.setdefault('orig',x['text'])
    if w(x['orig'])!=w(x['text']): bad.append(x['iid'])
    print('### קטע',x['iid'],file=f)
    for l in difflib.unified_diff(x['orig'].split('\n'),x['text'].split('\n'),n=2,lineterm=''): print(l,file=f)
print(p,'גוף שונה:',bad)
