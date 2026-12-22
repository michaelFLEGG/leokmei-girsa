# -*- coding: utf-8 -*-
"""accept_all.py - "קבל את כל הנותרים בפרק" לכל עבודות סכם של מסכת, דרך הדף עצמו (פרומפט 56 ד1, 17.11.2026).

מיכאל: "לקבל את כל הצעות סקור סכם שממתינות בכל פרקי מסכת שבת".
אותו מסלול בדיוק של הכפתור במצב מנהל: הדף נפתח בדפדפן עם מפתח המנהל (LEOKMEI_ADMIN_KEY, רק בפעולת גיטהאב),
כל עבודה נפתחת לסקירה (skpOpen), "קבל את כל הנותרים בפרק" (skpAll) מחיל במנה אחת, ההכרעות נרשמות accept
(כמו בלחיצה, כדי שהלמידה תעבוד), והעריכות מתפרסמות לשכבה החיה (pubNow). קטע שנערך בינתיים או שאינו מתאים לנוסח
החי - לא מוחל ונרשם בדוח.

    python tools/sakem/accept_all.py --slug shabbat [--jobs shabbat-p1,shabbat-p2] [--dry] --out report.json
"""
import argparse, json, os, sys, time
from playwright.sync_api import sync_playwright
from edits_guard import guard

ap = argparse.ArgumentParser()
ap.add_argument('--slug', default='shabbat')
ap.add_argument('--jobs', default='', help='רשימה מופרדת בפסיקים. ריק = כל העבודות המוכנות של המסכת')
ap.add_argument('--dry', action='store_true', help='רק פתיחה וספירה, בלי קבלה')
ap.add_argument('--out', default='accept-report.json')
ap.add_argument('--force', action='store_true', help='18.11.2026: הצעה שהקטע שלה השתנה מאז - מוחלת כפי שהיא (ההצעה האחרונה גוברת)')
ap.add_argument('--only', default='', help='הזמנה רק לפרקים האלה (מספרים מופרדים בפסיקים), למשל אחרי 429')
ap.add_argument('--round', default='', help='פרומפט 56 ד2: "1-15" - אחרי הקבלה, עבודת "סבב שני" לכל פרק בטווח, ועבודת סכם מלאה לפרקים שאחריו')
a = ap.parse_args()
KEY = os.environ.get('LEOKMEI_ADMIN_KEY', '')
if not KEY:
    sys.exit('עצירה: אין מפתח מנהל')
rep = {'slug': a.slug, 'jobs': [], 'started': time.strftime('%Y-%m-%d %H:%M')}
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
    pg.wait_for_function("()=>!!window.skpAuto", timeout=120000)
    try:
        pg.wait_for_function("()=>window.skpAuto.jobs().length>0", timeout=60000)
    except Exception:
        pass
    diag = pg.evaluate("""async()=>{const o={admin:typeof isAdmin==='function'&&isAdmin(),key:!!localStorage.getItem('lg-adm'),jobs:skpAuto.jobs().length};
      try{const r=await fetch(SUGGEST_API+'/sakem/jobs',{headers:{'x-admin-key':localStorage.getItem('lg-adm')}});o.status=r.status;const j=await r.json();
        const it=(j.items||[]);o.all=it.length;o.slug=it.filter(x=>x.slug===SLUG).map(x=>x.jid+':'+x.st).slice(0,60)}catch(e){o.err=String(e)}
      return o}""")
    print('אבחון:', json.dumps(diag, ensure_ascii=False))
    rep['diag'] = diag
    jobs = pg.evaluate("()=>skpAuto.jobs()")
    if not jobs and diag.get('slug'):
        jobs = [{'jid': x.split(':')[0], 'st': x.split(':')[1]} for x in diag['slug']]
    want = [x for x in a.jobs.split(',') if x] or [j['jid'] for j in jobs if j['st'] in ('ready',)]
    print('עבודות:', want)
    for jid in (want if not a.only else []):
        r = {'jid': jid}
        try:
            pg.evaluate("j=>skpAuto.open(j)", jid)
            pg.wait_for_function("j=>{const s=skpAuto.state();return s&&s.jid===j}", arg=jid, timeout=180000)
            pg.wait_for_timeout(1500)
            st = pg.evaluate("()=>skpAuto.state()")
            r.update(st or {})
            if not a.dry and st and st.get('open'):
                res = pg.evaluate("()=>skpAuto.all()")
                r['result'] = res
                pg.wait_for_timeout(2500)
                if a.force and pg.evaluate("()=>{const s=skpAuto.state();return s?s.open:0}"):
                    r['forced'] = pg.evaluate("()=>skpAuto.force()")
                    pg.wait_for_timeout(2500)
            pg.evaluate("async()=>{if(typeof pubPending==='function'&&pubPending())await pubNow(1)}")
            pg.wait_for_timeout(2000)
            r['pending_after'] = pg.evaluate("()=>typeof pubPending==='function'?pubPending():-1")
        except Exception as e:
            r['error'] = str(e)[:300]
        print(json.dumps(r, ensure_ascii=False))
        rep['jobs'].append(r)
    if a.round and not a.dry:
        lo, hi = [int(x) for x in a.round.split('-')]
        secs = pg.evaluate("()=>skpAuto.sections()")
        rep['enqueued'] = []
        for sc in secs:
            n = sc['si'] + 1
            if a.only and str(n) not in a.only.split(','):
                continue
            base = pg.evaluate("i=>skpAuto.title(i)", sc['si'])
            if lo <= n <= hi:
                t, kind = '%s פרק %d - סבב שני (פרומפט 56)' % ('שבת' if a.slug == 'shabbat' else a.slug, n), 'seg'
            elif n > hi:
                t, kind = base, 'perek'
            else:
                continue
            try:
                r = pg.evaluate("([i,t,k])=>skpAuto.enqueue(i,t,k)", [sc['si'], t, kind])
                rep['enqueued'].append({'perek': n, 'title': t, 'kind': kind, 'jid': (r or {}).get('jid'), 'again': (r or {}).get('again')})
            except Exception as e:
                rep['enqueued'].append({'perek': n, 'title': t, 'error': str(e)[:200]})
            print('הוזמן:', json.dumps(rep['enqueued'][-1], ensure_ascii=False))
    rep['errors'] = errs[:20]
    b.close()
json.dump(rep, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
tot = sum(((j.get('result') or {}).get('ok') or 0) for j in rep['jobs'])
skp = sum(((j.get('result') or {}).get('skip') or 0) for j in rep['jobs'])
print('סה"כ התקבלו %d, נשארו %d. שגיאות דף: %d' % (tot, skp, len(errs)))
bad = [j['jid'] for j in rep['jobs'] if j.get('error') or (j.get('pending_after') or 0) > 0]
if bad:
    sys.exit('עצירה: עבודות שלא הושלמו או שלא פורסמו: ' + ', '.join(bad))
