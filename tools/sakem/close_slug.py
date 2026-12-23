# -*- coding: utf-8 -*-
"""close_slug.py - סגירת כל הצעות סכם של מסכת עד הסוף (פרומפט 63, 18.11.2026).

מיכאל (ערכין): "ביקשתי שפשוט תקבל את כל ההצעות בערכין, וממילא שזה לא יופיע לי במוכן לסקירה".
לכל עבודה של המסכת שיש לה הצעות (מוכנה, נסקרה חלקית, או שהדף מסמן "הכל הוכרע" והשרת לא): skpAuto.closeAll -
כבר בנוסח: accept · אינו מאותר: stale · המנהל ערך אחריו: keep (עריכתו גוברת) · השאר: מוחל ונרשם accept.
העריכות מתפרסמות לשכבה החיה (pubNow). עבודה שעדיין ממתינה לסכם (wait) - נסגרת בהרצה הבאה, אחרי שהצעותיה עולות.
מסכתות שב-data/sakem/auto-accept.json נסגרות כך אוטומטית בכל סנכרון (sakem-sync.yml).

    python tools/sakem/close_slug.py --slug arakhin [--dry] --out report.json

29.11.2026 (מיכאל: "ברגע שקיבלתי שינויים, זה צריך לצאת מהתור"): --reconcile - יישור בלבד, בלי להחיל שום הצעה.
מה שכבר בנוסח נרשם accept, מה שערך אחריו - keep, מה שאינו מאותר - stale; עבודה שלא נשאר בה דבר פתוח יוצאת מן התור.
--slug all - כל מסכת שיש בה עבודה "מוכנה" בתור. רץ בכל סנכרון (sakem-sync.yml) על כל המסכתות.
"""
import argparse, json, os, sys, time, urllib.request
from playwright.sync_api import sync_playwright
from edits_guard import guard

ap = argparse.ArgumentParser()
ap.add_argument('--slug', required=True)
ap.add_argument('--dry', action='store_true', help='רק ספירה')
ap.add_argument('--out', default='close-report.json')
ap.add_argument('--reconcile', action='store_true', help='יישור בלבד: רק מה שכבר הגיע לנוסח יוצא מן התור, בלי להחיל הצעות')
ap.add_argument('--marker', default='', help='רק עבודות שהמחרוזת הזאת בשמן; עם --slug all - רק מסכתות שיש בהן עבודה כזאת')
ap.add_argument('--gate-file', default='', help='רשימת מזהים שעברו את שער הבטיחות (bahirut.mjs gate all). עבודה שאינה בה נשארת ממתינה')
ap.add_argument('--backup', default='', help='תיקייה: שכבת העריכות של המסכת כפי שהיא בשרת, לפני הקבלה (לשחזור: bahirut_restore.py)')
a = ap.parse_args()
KEY = os.environ.get('LEOKMEI_ADMIN_KEY', '')


def layer(slug):
    """שכבת העריכות של המסכת כפי שהיא בשרת עכשיו"""
    rq = urllib.request.Request(API + '/edits?slug=' + slug, headers={'x-admin-key': KEY, 'user-agent': 'leokmei-sakem'})
    with urllib.request.urlopen(rq, timeout=60) as f:
        return (json.load(f).get('doc') or {}).get('edits') or []


if not KEY:
    sys.exit('עצירה: אין מפתח מנהל')
API = 'https://leokmei-suggest.m7654301.workers.dev'
if a.slug == 'all':
    rq = urllib.request.Request(API + '/sakem/jobs', headers={'x-admin-key': KEY, 'user-agent': 'leokmei-sakem'})
    J = json.load(urllib.request.urlopen(rq, timeout=60))
    SLUGS = sorted({x['slug'] for x in J.get('items', []) if x.get('st') == 'ready' and a.marker in (x.get('title') or '')})
else:
    SLUGS = [a.slug]
if a.marker and not SLUGS:
    print('אין עבודות מוכנות של', a.marker)
    sys.exit(0)
print('מסכתות:', SLUGS, '(יישור בלבד)' if a.reconcile else '')
HELD = []
ALL = {'slugs': {}, 'started': time.strftime('%Y-%m-%d %H:%M'), 'reconcile': a.reconcile}
for SLUG_ in SLUGS:
  a.slug = SLUG_
  rep = {'slug': a.slug, 'jobs': [], 'started': time.strftime('%Y-%m-%d %H:%M')}
  ALL['slugs'][a.slug] = rep
  with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('PRINT_CHROMIUM') or None)
    c = b.new_context(viewport={'width': 1400, 'height': 900})
    guard(c, KEY)
    c.add_init_script("localStorage.setItem('lg-admin','1');localStorage.setItem('lg-adm'," + json.dumps(KEY) + ");")
    pg = c.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.on('dialog', lambda d: d.accept())
    pg.goto('https://leokmei.com/' + a.slug + '.html', wait_until='networkidle', timeout=180000)
    pg.wait_for_function("()=>!!window.skpAuto&&!!skpAuto.closeAll", timeout=120000)
    for k in range(30):
        if pg.evaluate("()=>!!window.__LGSYNC"):
            break
        pg.wait_for_timeout(2000)
    # יישור בלבד דורש דף שבנוי עם closeAll(jid,opt). בדף ישן closeAll מתעלם מ-opt ומחיל הכל - לכן עצירה, לא החלה
    if a.reconcile and pg.evaluate("()=>skpAuto.closeAll.length")  < 2:
        print('דילוג: הדף החי עדיין בלי מצב יישור (יגיע בבנייה הבאה)')
        rep['skipped'] = 'no-reconcile-in-page'
        b.close()
        continue
    # 22.12.2026: סבב בהירות הש"ס מתקבל רק בדף שמספר העריכה בו אינו חוזר (tools/sakem_ui.js, __SKMT). בדף ישן נעלמו מילים
    if a.marker and not pg.evaluate("async()=>{for(const s of document.scripts){if(/mas\\.js/.test(s.src)&&(await (await fetch(s.src)).text()).includes('__SKMTOMB'))return true}return false}"):
        print('דילוג: הדף החי עדיין בלי תיקון מספר העריכה (יגיע בבנייה הבאה)')
        rep['skipped'] = 'no-unique-t-in-page'
        b.close()
        continue
    jobs = pg.evaluate("""async()=>{const r=await fetch(SUGGEST_API+'/sakem/jobs?slug='+SLUG,{headers:{'x-admin-key':localStorage.getItem('lg-adm')}});
      const j=await r.json();return (j.items||[])}""")
    rep['all'] = [x['jid'] + ':' + x['st'] + ':' + str(x.get('dec', 0)) + '/' + str(x.get('shown', 0)) for x in jobs]
    print('עבודות:', rep['all'])
    # פרומפט 76 (22.11.2026): סבב כלל 30 (מילת המקף ו"והקשה") נועד לסקירה של מיכאל - אינו נסגר אוטומטית גם במסכת שב-auto-accept
    if a.marker:
        jobs = [x for x in jobs if a.marker in (x.get('title') or '')]
    if a.gate_file:
        ok = set(json.load(open(a.gate_file, encoding='utf-8')))
        held = [x['jid'] for x in jobs if x.get('st') == 'ready' and x['jid'] not in ok]
        if held:
            print('לא עברו את שער הבטיחות, ואינן מתקבלות:', held)
            HELD += held
        jobs = [x for x in jobs if x['jid'] in ok]
    if not a.reconcile:
        jobs = [x for x in jobs if 'פרומפט 76' not in (x.get('title') or '')]
        # סבב "בהירות הסוגיה" על ברכות (22.12.2026) עולה כהצעות לסקירה של מיכאל, ולכן גם הוא אינו נסגר אוטומטית
        if a.slug == 'berakhot' and not a.marker:
            jobs = [x for x in jobs if 'בהירות הסוגיה' not in (x.get('title') or '')]
    snap = ''
    if a.backup:
        # אם המנהל ערך במסכת בחצי השעה האחרונה - לא נוגעים בה עכשיו: השרת קורא רשומה ישנה עד כדקה,
        # וכתיבה בזמן שהוא עובד יכולה למחוק את עריכתו. הסנכרון הבא (חצי שעה) ינסה שוב
        lay = layer(a.slug)
        ago = (time.time() * 1000 - max([e.get('t') or 0 for e in lay] or [0])) / 60000
        if ago < 30:
            print('דילוג: עריכה במסכת %s לפני %d דקות' % (a.slug, ago))
            rep['skipped'] = 'recent-edit'
            b.close()
            continue
        if any(x['st'] == 'ready' for x in jobs):
            os.makedirs(a.backup, exist_ok=True)
            snap = os.path.join(a.backup, '%s-%s.json' % (a.slug, time.strftime('%Y%m%d%H%M', time.gmtime())))
            json.dump({'slug': a.slug, 'before': lay}, open(snap, 'w', encoding='utf-8'), ensure_ascii=False)
    todo = [x['jid'] for x in jobs if x['st'] != 'wait' and (x['st'] == 'ready' or (x.get('dec') or 0) < (x.get('shown') or 0))]
    for jid in todo:
        r = {'jid': jid}
        try:
            if a.dry:
                r['dry'] = pg.evaluate("""async j=>{const o=await (await fetch(SUGGEST_API+'/sakem/out?jid='+encodeURIComponent(j),{headers:{'x-admin-key':localStorage.getItem('lg-adm')}})).json();const d=o.dec||{};
                  return (o.out.items||[]).filter(x=>!x.nochange&&!d[x.iid]).length}""", jid)
            else:
                r.update(pg.evaluate("([j,n])=>skpAuto.closeAll(j,{noApply:n})", [jid, a.reconcile]))
                # פרסום לשכבה החיה, והמתנה עד שהתור ריק (פרסום שכבר רץ ברקע - ממתינים לו; נמדד 18.11: 293 עריכות, כחצי דקה)
                r['pending_after'] = pg.evaluate("""async()=>{if(typeof pubPending!=='function')return -1;
                  for(let k=0;k<40&&pubPending();k++){try{await pubNow(1)}catch(e){}if(pubPending())await new Promise(r=>setTimeout(r,3000))}
                  return pubPending()}""")
        except Exception as e:
            r['error'] = str(e)[:300]
        print(json.dumps(r, ensure_ascii=False))
        rep['jobs'].append(r)
    jobs2 = pg.evaluate("""async()=>{const r=await fetch(SUGGEST_API+'/sakem/jobs?slug='+SLUG,{headers:{'x-admin-key':localStorage.getItem('lg-adm')}});
      const j=await r.json();return (j.items||[])}""")
    rep['after'] = [x['jid'] + ':' + x['st'] + ':' + str(x.get('dec', 0)) + '/' + str(x.get('shown', 0)) for x in jobs2]
    # פרומפט 68 (19.11.2026): עבודה שנשארה "מוכנה" בשרת בלי אף הצעה פתוחה (למשל 0 הצעות) - closeAll מסתיר אותה רק
    # מקומית, ולכן היא חוזרת לתור. כאן היא יוצאת מן התור בשרת (אין בה מה ללמוד), כדי שלא יוצג "מחכה לסקירה" סתם.
    if not a.dry:
        rep['emptied'] = pg.evaluate("""async(ids)=>{const H={'x-admin-key':localStorage.getItem('lg-adm'),'content-type':'application/json'};const out=[];
          for(const j of ids){try{const o=await (await fetch(SUGGEST_API+'/sakem/out?jid='+encodeURIComponent(j),{headers:H})).json();const d=o.dec||{};
            const open=((o.out&&o.out.items)||[]).filter(x=>!x.nochange&&!d[x.iid]).length;
            if(!open){await fetch(SUGGEST_API+'/sakem/cancel',{method:'POST',headers:H,body:JSON.stringify({jid:j})});out.push(j)}}catch(e){}}
          return out}""", [x['jid'] for x in jobs2 if x['st'] == 'ready'])
        if rep['emptied']:
            print('עבודות ריקות שיצאו מן התור:', rep['emptied'])
            jobs2 = pg.evaluate("""async()=>{const r=await fetch(SUGGEST_API+'/sakem/jobs?slug='+SLUG,{headers:{'x-admin-key':localStorage.getItem('lg-adm')}});
              const j=await r.json();return (j.items||[])}""")
    rep['ready_after'] = [x['jid'] for x in jobs2 if x['st'] == 'ready']
    print('אחרי:', rep['after'])
    rep['errors'] = errs[:20]
    b.close()
    if snap:
        # הצילום המלא מצטמצם למה שהקבלה שינתה, רשומה מול רשומה. ההמתנה: השרת מגיש רשומה ישנה עד כדקה אחרי כתיבה
        time.sleep(75)
        was, now = {e['k']: e for e in lay}, {e['k']: e for e in layer(a.slug)}
        diff = [{'k': k, 'before': was.get(k), 'after': now.get(k)} for k in sorted(set(was) | set(now)) if was.get(k) != now.get(k)]
        json.dump({'slug': a.slug, 'jobs': todo, 'changed': diff}, open(snap, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print('לשחזור: %s (%d רשומות)' % (snap, len(diff)))
json.dump(ALL if len(SLUGS) > 1 or a.reconcile else rep, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
bad, left, n = [], [], 0
for R_ in ALL['slugs'].values():
    n += len(R_['jobs'])
    left += R_.get('ready_after') or []
    for j in R_['jobs']:
        if j.get('error') or (not a.reconcile and ((j.get('after') or 0) != 0 or (j.get('pending_after') or 0) > 0)):
            bad.append(j['jid'])
if HELD:
    print('::warning::עבודות שלא עברו את שער הבטיחות ולא התקבלו: ' + ', '.join(HELD))
if bad and not a.dry:
    sys.exit('עצירה: עבודות שלא נסגרו עד הסוף: ' + ', '.join(bad))
print('%s %d עבודות. מוכנות לסקירה שנשארו: %s' % ('יושרו' if a.reconcile else 'נסגרו', n, left or 'אין'))
