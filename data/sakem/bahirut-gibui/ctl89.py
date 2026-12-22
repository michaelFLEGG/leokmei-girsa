import re,difflib
def vis(s):
    s=re.sub(r"^\(נושא\) |^\[כותרת-נושא:",'',s)
    if s.endswith(']'): s=s[:-1]
    while re.search(r'\{(אם|הס|ב|פס|דה|כב):',s): s=re.sub(r'\{(אם|הס|ב|פס|דה|כב):','',s)
    return s.replace('}','')
def norm(l):
    l=re.sub(r'^\[צד:(.*)\]$',r'\1',l); l=re.sub(r'\{(אם|הס|ב|פס|דה|כב):','',l).replace('}','')
    return re.findall(r'[\w"\']+',l)
for f in('erd8.txt','erd9.txt'):
    n=0;new=0;ti=0;o=[];w=[];marks=0
    for l in open(f,encoding='utf8').read().split('\n')[2:]:
        if l.startswith('@@') : 
            if norm(' '.join(o))!=norm(' '.join(w)):print('BODY',[x for x in difflib.ndiff(o,w) if x[0]!=' '])
            o=[];w=[];continue
        s=l[1:]
        t=s.startswith('(נושא)') or s.startswith('[כותרת-נושא')
        if t:
            if l[0]=='+':
                n+=1; new+=s.startswith('(נושא)'); v=vis(s)
                if len(v)>62: print(len(v),v)
            continue
        if l[:1] in ' -': o+= [' '.join(norm(s))] if s.strip() else []
        if l[:1] in ' +': w+= [' '.join(norm(s))] if s.strip() else []
        if l[:1] in '+-':marks+=(1 if l[0]=='+' else -1)*s.count('{אם:')
        if l[0:1]=='+' and s.startswith('[צד'):print('side',s)
    print(f,'titles',n,'new',new,'netmarks',marks)
