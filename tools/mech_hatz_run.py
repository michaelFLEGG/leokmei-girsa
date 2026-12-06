import sys,json,pickle,os
sys.path.insert(0,'/home/user/wt-p113/tools')
import mech_rules as M, p106_rules as P, fold as F
C='/tmp/claude-0/-home-user/f1c27dfb-5758-5ed8-b542-3998ad28b452/scratchpad/pk/'
for slug in sys.argv[1].split(','):
    pages=pickle.load(open(C+slug+'.pkl','rb'))
    pend=M.pending_ids(slug)
    sk=set(p['perek'] for p in pages for u in p['units'] if u['id'] in pend)|M.skip_perek(slug)
    srv=F.live_doc(slug)
    ed,opn,st=P.scan(slug,pages,srv,{},tuple(sk),mine_only=True,rules='ה')
    print(slug,'skip',sorted(sk),json.dumps({k:v for k,v in st.items() if v},ensure_ascii=False),len(ed))
    sp_g={e['p106']['g'] for e in ed if 'רווח' in e['p106'].get('why','') or 'שורה אחת' in e['p106'].get('why','')}
    ed=[e for e in ed if e['p106']['g'] not in sp_g]
    for e in ed: e['p106']['by']='p113'
    if not ed: continue
    res,qa,_=P.try_apply(slug,pages,ed)
    if res.get('lost'):
        ok=set(res.get('b') or []);ed=[e for e in ed if e.get('t') in ok]
        res,qa,_=P.try_apply(slug,pages,ed)
    print('  del-only',len(ed),{k:res.get(k) for k in ('n','done','taken','lost')})
    if '--apply' in sys.argv and not res.get('lost'):
        p='/home/user/wt-p113/data/edits/'+slug+'.json'
        doc=json.load(open(p,encoding='utf-8'))
        doc['edits']=(doc.get('edits') or [])+ed
        open(p,'w',encoding='utf-8',newline='\n').write(json.dumps(doc,ensure_ascii=False,indent=1))
        print('  written',len(ed))
