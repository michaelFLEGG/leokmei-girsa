import re
def strip(s):
    s=re.sub(r'\{[א-ת]+:','',s).replace('}','')
    return s
for c in '789':
    L=open(f'psd{c}.txt').read().split('\n')[2:]
    o=[];n=[];heads=0;new=0;side=0;am=0;u=None
    for l in L:
        m=re.search(r'⟦(\d+)⟧',l)
        if m:u=m.group(1)
        if l[:1] not in '+-':continue
        b=l[1:]
        t=re.match(r'\[כותרת-נושא:(.*)\]$',b) or re.match(r'\(נושא\) (.*)$',b)
        if t:
            v=re.sub(r'\s+',' ',strip(t.group(1))).strip()
            if l[0]=='+':
                heads+=1; new+=b.startswith('(נושא')
                print(c,u,len(v), 'LONG' if len(v)>62 else '', '' )
            continue
        (o if l[0]=='-' else n).append(b)
        if l[0]=='+' and b.startswith('[צד'):side+=1
    f=lambda x:re.sub(r'[\s•:\[\].\-]|צד','',strip(''.join(x)))
    A,B=f(o),f(n)
    print('body same',A==B,'heads',heads,'new',new,'side',side,'am',''.join(n).count('{אם:')-''.join(o).count('{אם:'))
    if A!=B:
        import difflib
        for op in difflib.SequenceMatcher(None,A,B,autojunk=False).get_opcodes():
            if op[0]!='equal':print(op,A[op[1]-10:op[2]+10],'|',B[op[3]-10:op[4]+10])
