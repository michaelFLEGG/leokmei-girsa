import re,json
exec(open('sbna_scan.py').read().split("for p in range")[0])
for p in range(1,6):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-shabbat-{p}/leokmei.md').read()
    cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',s)}
    ed=json.load(open(f'sb{p}-names.json'))
    for e in ed: cur[e['u']]=cur[e['u']].replace(e['old'],e['new'])
    print('=== פרק',p)
    for u in dict.fromkeys(e['u'] for e in ed): 
        if re.search(r'\{אם:[^{}]*\{אם:',cur[u]): print('NEST',u)
        print(u,re.sub(r'\[(מקור|תוס\'|רשי|קבוע)[^\]]*\]','',cur[u]).strip().replace('\n',' ⏎ ')[:260])
