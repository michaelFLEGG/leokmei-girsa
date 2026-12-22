# cmp.py <slug> <אחרי-החזרה.json>: האתר החי מול החזרה המקומית
import json,sys,re,difflib
P=json.load(open(f'/home/user/leokmei-girsa/_work/bahirut/{sys.argv[1]}.json'))['packets'];R=json.load(open(sys.argv[2]))
n=lambda s: re.sub(r'\s+',' ',s.replace('&#x27;',"'").replace('&#39;',"'").replace('&quot;','"').replace('\xa0',' ')).strip()
W=lambda P: re.findall(r'[א-ת"\']+',re.sub('<[^>]+>','',' '.join(n(l[1]) for x in P for u in x['packet']['units'] if u['k']!='title' for l in u['l'])))
for i,(a,b) in enumerate(zip(P,R)):
  f=lambda p:[str((n(u['a']),[n(l[1]) for l in u['l']])) for u in p['packet']['units']]
  X,Y=f(a),f(b); d=[t for t in difflib.SequenceMatcher(None,X,Y,autojunk=False).get_opcodes() if t[0]!='equal']
  print('פרק',a['perek'],'הבדלים',len(d))
  for t in d[:5]: print('  חי:',str(X[t[1]:t[2]])[:260],'\n  חזרה:',str(Y[t[3]:t[4]])[:260])
