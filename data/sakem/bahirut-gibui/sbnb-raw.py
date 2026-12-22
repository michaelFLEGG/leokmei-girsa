import re,sys
ch=sys.argv[1]
src=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{ch}/leokmei.md').read()
cur={int(m[1]):m[0] for m in re.finditer(r'⟦(\d+)⟧([^\n]*)\n?([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
for u in sys.argv[2:]: print(repr(cur[int(u)]))
