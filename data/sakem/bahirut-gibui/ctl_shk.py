import re
def vis(s):
    p=None
    while p!=s:
        p=s; s=re.sub(r'\{(?:אם|הס|ב|פס|דה|כב):([^{}]*)\}',r'\1',s)
    return s
for n in range(1,5):
    L=open(f'skd{n}.txt',encoding='utf8').read().split('\n')
    m=[l[1:] for l in L if l.startswith('-') and not l.startswith('---')]
    # file 2 has '--- ' of next only in concat
    p=[l[1:] for l in L if l.startswith('+') and not l.startswith('+++')]
    H=[x for x in p if 'נושא' in x[:14]]
    new=[x for x in H if x.startswith('(נושא)')]
    b0=[vis(x) for x in m if 'כותרת-נושא' not in x]; b1=[vis(x) for x in p if x not in H]
    print('== פרק',n,'כותרות קיימות',len(H)-len(new),'חדשות',len(new),'שורות גוף',len(b1),'זהה',b0==b1)
    print(' סימונים שנוספו',sum(x.count('{אם:') for x in p if x not in H)-sum(x.count('{אם:') for x in m if 'כותרת-נושא' not in x), 'בכותרות',sum(x.count('{אם:') for x in H))
    old=[re.sub(r'\]$','',x[13:]) for x in m if 'כותרת-נושא' in x]
    hh=[x for x in H if x not in new]
    for o,x in zip(old,hh): 
        if not x[13:].startswith(o): print('CHANGED',o,x)
    for x in H:
        v=vis(x[7:] if x in new else x[13:-1]).strip()
        if len(v)>62: print(len(v),v)
    # untagged names in final text
    full=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shekalim-{n}/leokmei.md',encoding='utf8').read()
    for a,c in zip([x for x in m if 'כותרת-נושא' not in x],[x for x in p if x not in H]): full=full.replace(a,c,1)
    u=''
    for l in full.split('\n'):
        k=re.match('⟦(\d+)⟧',l)
        if k:u=k[1];continue
        if l.startswith('['): continue
        t=re.sub(r'\{(אם|פס):[^{}]*\}','',l)
        for q in re.finditer(r"(?<![א-ת])[ושכלמדב]{0,2}(ר' [א-ת]+|רבי|רב|ב\"[שה]|ר\"[א-ת]|ר[א-ת]{1,3}\"[א-ת]|שמואל|בן עזאי|שמעון הצדיק|רבא|אביי|ריב\S*|רח\S*)(?![א-ת])",t): print('  untagged',u,q[0],'|',t[max(0,q.start()-15):q.end()+15])
