# chk-names.py <jid> <edits.json> [titles.json]: בודק עוגנים, ושאף מילה לא השתנתה; מדפיס מה פסול
import json,re,sys,collections
src=open(f'/home/user/leokmei-girsa/_work/sakem/{sys.argv[1]}/leokmei.md').read()
cur={int(m[1]):m[2] for m in re.finditer(r'⟦(\d+)⟧[^\S\n]*([\s\S]*?)(?=\n⟦\d+⟧|\Z)',src)}
W=lambda s: collections.Counter(re.findall(r"[א-ת\"'׳״]+",re.sub(r'\[צד:|\{[^:{}\s]{1,3}:|\(נושא\)|\(תשובה\)','',s)))
bad=0
for i,e in enumerate(json.load(open(sys.argv[2]))):
    t=cur.get(e['u']); n=t.count(e['old']) if t is not None else -1
    if n!=1: print(i,'עוגן',n,e['u'],e['old'][:60]); bad+=1; continue
    if W(e['old'])!=W(e['new']): print(i,'מילים',dict(W(e['old'])-W(e['new'])),dict(W(e['new'])-W(e['old']))); bad+=1
    cur[e['u']]=t.replace(e['old'],e['new'])
strip=lambda s: re.sub(r'\{[^:{}]{1,3}:|\}','',s)
if len(sys.argv)>3:
    for i,e in enumerate(json.load(open(sys.argv[3]))):
        if 'old' in e:
            if cur.get(e['u'],'').count(e['old'])!=1: print('כותרת',i,'עוגן',e['old'][:60]); bad+=1
            v=e['new']
        else:
            n=sum(e['key'] in strip(l) for l in cur.get(e['u'],'').split('\n'))
            if n!=1: print('כותרת',i,'עוגן',n,e['u'],e['key']); bad+=1
            v=e['title']
        g=len(strip(re.sub(r'\[כותרת-נושא:|\]$|^\(נושא\) ','',v)))
        if g>62: print('כותרת',i,'ארוכה',g,v); bad+=1
print('תקין' if not bad else f'{bad} פסולים')
