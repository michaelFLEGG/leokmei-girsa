import re,sys
def units(c):
    src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-sotah-{c}/leokmei.md').read()
    return {int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
for spec in sys.argv[1:]:
    c,u,k=spec.split(':',2)
    for l in units(int(c))[int(u)].split('\n'):
        if k in l: print(c,u,repr(l))
