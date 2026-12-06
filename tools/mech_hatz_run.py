# -*- coding: utf-8 -*-
"""mech_hatz_run.py - פרומפט 113: מחיקת עיטור ודאי צמוד לכותרת בספר החי, דרך p106_rules.scan(rules='ה') בלבד.
רק עיטור ליד כותרת / ד"ה / תיבת משנה / פתח או סוף פרק (עיטור ברצף שורות בודדות - "רווח לפני" - אינו נכתב כאן).
מדלג על פרקים שיש בהם הצעת סכם שלא הוכרעה, ועל בבא בתרא ג-י.
    python tools/mech_hatz_run.py pesachim,gittin [--apply]     (MECH_CACHE=<מטמון דפים>)"""
import sys,json,pickle,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mech_rules as M, p106_rules as P, fold as F
C=os.environ.get('MECH_CACHE','')
for slug in sys.argv[1].split(','):
    pages=M.load_pages(slug,C)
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
        p=os.path.join(M.ROOT,'data','edits',slug+'.json')
        doc=json.load(open(p,encoding='utf-8'))
        have={(e.get('p106') or {}).get('g') for e in doc.get('edits') or [] if (e.get('p106') or {}).get('by')=='p113'}
        ed=[e for e in ed if e['p106']['g'] not in have]
        doc['edits']=(doc.get('edits') or [])+ed
        open(p,'w',encoding='utf-8',newline='\n').write(json.dumps(doc,ensure_ascii=False,indent=1))
        print('  written',len(ed))
