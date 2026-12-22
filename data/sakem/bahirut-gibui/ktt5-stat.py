import json,re,glob,os
strip=lambda s: re.sub(r'\{[^:{}]{1,3}:|\}','',s)
W='/home/user/leokmei-girsa/_work/sakem/'
P={'gt':'gittin','nz':'nazir','sb':'shabbat','ps':'pesachim','nd':'nedarim','yo':'yoma','kd':'kiddushin','st':'sotah'}
for p,sl in P.items():
  n=d=k=0;ex=[]
  for f in glob.glob(p+'[0-9]*-titles.json'):
    m=re.match(p+r'(\d+)-titles',f)
    if not m: continue
    q=f'{W}prep-{sl}-{m[1]}/leokmei.md'
    if not os.path.exists(q): continue
    cur=[(int(a[1]),a[2]) for a in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',open(q).read())]
    ix={u:i for i,(u,_) in enumerate(cur)}
    for e in json.load(open(f)):
      if 'key' not in e or e['u'] not in ix: continue
      n+=1;i=ix[e['u']];ls=[l for l in cur[i][1].split('\n') if not re.match(r'\[(דף|מקור|גמרא|צד)|\(כותרת',l) and l.strip()]
      if ls and e['key'] in strip(ls[0]) and i:
        pr=cur[i-1][1]
        if 'כותרת-דה' in pr: d+=1; ex.append((pr.split('\n')[-1][:70],strip(e['title'])))
        if 'קבוע' in pr:k+=1
  print(sl,n,'after dh',d,'after kavua',k)
  for x in ex[:6]: print('   ',x)
