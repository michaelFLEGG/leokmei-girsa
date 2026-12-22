import re,json
def run(ch,items):
    src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-gittin-{ch}/leokmei.md').read()
    cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
    out=[]
    for u,o,n,*w in items:
        t=cur[u]
        c=t.count(o)
        if c!=1: print('!!',u,c,repr(o)); continue
        cur[u]=t.replace(o,n)
        out.append({"u":u,"old":o,"new":n,"why":w[0] if w else "בה10: שם מסומן"})
    json.dump(out,open(f'gt{ch}-names.json','w'),ensure_ascii=False,indent=1)
    print(ch,len(out))
def m(u,o,name,*w):
    return (u,o,o.replace(name,'{אם:'+name+'}',1),*w)
