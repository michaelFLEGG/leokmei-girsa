# -*- coding: utf-8 -*-
"""הדפסה מוכנה מראש (פרומפט 115, 6.12.2026).

כל פרק בכל מסכת מעומד מראש בארבעה וריאנטים (A4/B5 x עם תוס'/בלי), והקבצים מוגשים מן האתר עצמו:
  leokmei.com/print/<מסכת>.json         - המניפסט: לכל פרק ווריאנט - החתימה, שם הקובץ, מספר העמודים
  leokmei.com/print/<מסכת>/<n>-<var>-<sig>.pdf
החתימה נגזרת בדף ההדפסה (prnSig ב-tools/print_engine.js) מגרסת הקוד, הפרופיל, נתוני הפרק אחרי העריכות החיות ותוס' הפרק.
"מלוכלך" = החתימה שבדף החי עכשיו שונה מזו שבמניפסט. אין רשימה ידנית ואין כותב נוסף (לא נוגע ב-fold.py).

המאגר (store) הוא תיקייה אחת: <slug>.json, <slug>/<files>.pdf, _state.json. בענן היא נשמרת במטמון של GitHub Actions
(print-ready-*), ונכנסת לאתר בכל פרסום (watch.yml, ובפרסום המהיר שב-print-prerender.yml).

  uv run --with playwright python tools/print/ready.py scan   --store S --scans D [--slugs a,b] [--force]
  uv run python tools/print/ready.py plan   --store S --scans D --out tasks.json [--max 400] [--shards 8]
  uv run --with playwright python tools/print/ready.py render --tasks tasks.json --shard 0 --out R [-j 3]
  uv run python tools/print/ready.py collect --store S --results R1 R2 ... --tasks tasks.json
  uv run python tools/print/ready.py status  --store S --scans D --out docs/ענן/print-status.md
  uv run python tools/print/ready.py site    --store S --site site
"""
import argparse, concurrent.futures as cf, datetime, glob, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = 'https://leokmei.com/'
API = 'https://leokmei-suggest.m7654301.workers.dev'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; leokmei-prerender)'}
VARS = ('a4t0', 'a4t1', 'b5t0', 'b5t1', 'a4t1q')
# 10.12.2026: a4t1q = המסכת השלמה (פרק 0 במניפסט), A4 עם תוס' ושיננא בסוף. מעומדת רק אחרי חצי שעה שקט במסכת,
# אחרי הפרקים, ועד ALL_MAX בסבב (עימוד מסכת שלמה: 6 עד 20 דקות)
ALL_MAX = 6
PROF = {'a4': 'a4-large', 'b5': 'b5-large'}
DEBOUNCE = 600            # עשר דקות בלי עריכה נוספת בפרק
POPULAR = ['berakhot', 'shabbat', 'eruvin', 'pesachim', 'sukkah', 'bava-kamma', 'bava-metzia']
# הדף היומי: הטבלה נקראת מ-tools/daf_yomi.js ([שם, מסכת, דף ראשון, מספר ימים]); מחזור 14 החל ב-5.1.2020, 2711 ימים
def dy_table():
    t = open(os.path.join(ROOT, 'tools', 'daf_yomi.js'), encoding='utf-8').read()
    return [(m.group(1), int(m.group(2))) for m in re.finditer(r"\['[^']*','([a-z-]+)',\d+,(\d+)\]", t)]


def now():
    return time.time()


def ilnow():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo('Asia/Jerusalem'))
    except Exception:
        return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))


def get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def jload(fp, d=None):
    try:
        with open(fp, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def jsave(fp, o):
    os.makedirs(os.path.dirname(os.path.abspath(fp)), exist_ok=True)
    tmp = fp + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(tmp, fp)


def slugs_all():
    return jload(os.path.join(ROOT, 'data', 'book.json'))['slugs']


def daf_yomi_slugs(days=8):
    """מסכתות הדף היומי היום ובשבוע הקרוב, לפי הסדר"""
    out = []
    start = datetime.date(2020, 1, 5)
    for k in range(days):
        d = (ilnow().date() + datetime.timedelta(days=k) - start).days % 2711
        for s, n in dy_table():
            if d < n:
                if s not in out:
                    out.append(s)
                break
            d -= n
    return out


def shabbat_now():
    """שבת: מיום שישי בצהריים ועד מוצאי שבת 17:30 (שעון ישראל) - אין רינדור"""
    t = ilnow()
    return (t.weekday() == 4 and t.hour >= 12) or (t.weekday() == 5 and (t.hour, t.minute) < (17, 30))


# ---------------------------------------------------------------- scan
def mirror(slug, out):
    """מראה של דף המסכת החי (כמו tools/overflow/mirror_site.py), בהדפסת B5 עם תוס' - כך נשמרים שני הפרופילים וגופן ההערות"""
    from playwright.sync_api import sync_playwright
    saved = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('PRINT_CHROMIUM') or None)
        pg = b.new_page()

        def on(resp):
            u = urllib.parse.urlparse(resp.url)
            if u.hostname != 'leokmei.com' or resp.status != 200:
                return
            path = urllib.parse.unquote(u.path).lstrip('/') or 'index.html'
            try:
                body = resp.body()
            except Exception:
                return
            fp = os.path.join(out, path)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            with open(fp, 'wb') as f:
                f.write(body)
            saved.append(path)
        pg.on('response', on)
        q = urllib.parse.urlencode({'print': '1', 'from': 'ב.', 'to': 'ב.', 'profile': 'b5lg', 'tos': '1', 'dry': '1'})
        pg.goto(BASE + slug + '.html?' + q, wait_until='domcontentloaded', timeout=180000)
        pg.wait_for_function("window.__PRN && (window.__PRN.state==='done'||window.__PRN.state==='error'||window.__PRN.state==='blocked')", timeout=600000)
        b.close()
    for need in (slug + '.html', 'mas.js', slug + '.data.js', 'print-profiles/a4-large.json', 'print-profiles/b5-large.json'):
        if need not in saved:
            raise RuntimeError('המראה חסרה את ' + need)
    if not os.path.exists(os.path.join(out, 'pdf-lib.min.js')):
        try:
            open(os.path.join(out, 'pdf-lib.min.js'), 'wb').write(get(BASE + 'pdf-lib.min.js'))
        except Exception:
            pass
    return len(saved)


def render_pdf(args, timeout=1800):
    cmd = [sys.executable, os.path.join(HERE, 'render_pdf.py')] + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def scan_one(slug, mdir, sdir, dev=False):
    if not os.path.exists(os.path.join(mdir, slug + '.html')):
        mirror(slug, mdir)
    rep = os.path.join(sdir, slug + '.scan.json')
    code, log = render_pdf(['--site', mdir, '--slug', slug, '--from', 'ב.', '--qs', 'prnsigs=1', '--no-pdf',
                            '--out', os.path.join(sdir, slug + '.x.pdf'), '--report', rep] + (['--dev'] if dev else []), timeout=600)
    r = jload(rep, {}) or {}
    sg = r.get('sigs')
    if not sg or sg.get('error') or not sg.get('ch'):
        raise RuntimeError('הסריקה נכשלה: ' + str((sg or {}).get('error') or log[-400:]))
    return sg


def fingerprint(slug):
    """מה שאם לא השתנה - אין צורך לסרוק שוב: דף המסכת (קוד ונתונים), חותמת העריכות החיות, חותמת נוסחי התוס'"""
    h = hashlib.sha256(get(BASE + slug + '.html?_=' + str(int(now())))).hexdigest()[:16]
    edt = json.loads(get(API + '/edt?slug=' + slug)).get('t') or 0
    tos = json.loads(get(API + '/tos?slug=' + slug)).get('t') or 0
    return {'html': h, 'edt': edt, 'tos': tos}


def cmd_scan(a):
    st = jload(os.path.join(a.store, '_state.json'), {}) or {}
    fps = st.setdefault('fp', {})
    os.makedirs(a.scans, exist_ok=True)
    slugs = a.slugs.split(',') if a.slugs else slugs_all()
    todo, errors = [], {}
    for s in slugs:
        try:
            fp = fingerprint(s)
        except Exception as e:
            errors[s] = 'טביעה: %s' % e
            continue
        old = fps.get(s) or {}
        pend = any(k.startswith(s + '|') for k in (st.get('seen') or {}))
        if a.force or old.get('html') != fp['html'] or old.get('edt') != fp['edt'] or old.get('tos') != fp['tos'] or pend or not os.path.exists(os.path.join(a.store, s + '.json')):
            todo.append((s, fp))
        else:
            # לא השתנה דבר מאז הסריקה הקודמת: מעתיקים את הסריקה השמורה
            prev = st.get('scan', {}).get(s)
            if prev:
                jsave(os.path.join(a.scans, s + '.json'), dict(prev, edt=fp['edt'], at=old.get('at')))
            else:
                todo.append((s, fp))

    def one(x):
        s, fp = x
        md = os.path.join(a.mirrors, s)
        if not a.keep_mirrors:
            shutil.rmtree(md, ignore_errors=True)
        t0 = now()
        for att in range(2):
            try:
                sg = scan_one(s, md, a.scans, a.dev)
                sg.update(slug=s, edt=fp['edt'], at=int(now()), secs=round(now() - t0, 1))
                jsave(os.path.join(a.scans, s + '.json'), sg)
                return s, fp, sg, None
            except Exception as e:
                err = str(e)
                time.sleep(3)
        return s, fp, None, err
    with cf.ThreadPoolExecutor(max_workers=a.j) as ex:
        for s, fp, sg, err in ex.map(one, todo):
            if err:
                errors[s] = err
                print('סריקה נכשלה:', s, err[:300])
                continue
            fps[s] = dict(fp, at=sg['at'])
            st.setdefault('scan', {})[s] = {k: sg[k] for k in ('code', 'np', 'ch', 'slug')}
            print('נסרקה %s: %d פרקים, %.0f שניות' % (s, sg['np'], sg['secs']))
    st['scanErrors'] = errors
    st['scannedAt'] = int(now())
    jsave(os.path.join(a.store, '_state.json'), st)
    print('נסרקו %d, ללא שינוי %d, שגיאות %d' % (len(todo) - len(errors), len(slugs) - len(todo), len(errors)))
    if errors and len(errors) == len(slugs):
        sys.exit('כל הסריקות נכשלו')


# ---------------------------------------------------------------- plan
def cmd_plan(a):
    st = jload(os.path.join(a.store, '_state.json'), {}) or {}
    seen = st.setdefault('seen', {})
    fail = st.setdefault('fail', {})
    order = []
    for s in daf_yomi_slugs() + POPULAR + slugs_all():
        if s not in order:
            order.append(s)
    T, waiting, failed_skip, live = [], 0, 0, set()
    t = now()
    for pri, s in enumerate(order):
        sc = jload(os.path.join(a.scans, s + '.json'))
        if not sc:
            continue
        man = jload(os.path.join(a.store, s + '.json'), {}) or {}
        quiet = (t - (sc.get('edt') or 0) / 1000.0) >= a.debounce
        for n in sorted(sc['ch'], key=int):
            c = sc['ch'][n]
            for v in VARS:
                sig = c['sig'].get(v)
                if not sig:
                    continue
                key = '%s|%s|%s' % (s, n, v)
                live.add(key)
                e = ((man.get('ch') or {}).get(n) or {}).get(v) or {}
                if e.get('sig') == sig:
                    seen.pop(key, None)
                    continue
                if fail.get(key, {}).get('sig') == sig and fail[key].get('n', 0) >= 2:
                    failed_skip += 1
                    continue
                sn = seen.get(key)
                if not sn or sn.get('sig') != sig:
                    seen[key] = sn = {'sig': sig, 't': int(t)}
                # עשר דקות בלי עריכה: או שהחתימה לא זזה עשר דקות, או שהעריכה האחרונה במסכת לפני יותר מעשר דקות
                # (המסכת השלמה: חצי שעה)
                db = a.debounce * 3 if str(n) == '0' else a.debounce
                if not ((t - (sc.get('edt') or 0) / 1000.0) >= db or t - sn['t'] >= db):
                    waiting += 1
                    continue
                T.append({'slug': s, 'n': int(n), 'var': v, 'sig': sig, 'pk': c['pk'], 'from': c['from'], 'to': c['to'] or c['from'],
                          'tos': 't1' in v, 'profile': PROF[v[:2]], 'pri': pri, 'units': c.get('units', 0), 'tc': c.get('tc', 0),
                          'redo': bool(e.get('sig'))})
    for k in list(seen):
        if k not in live:
            seen.pop(k)
    # תיקון אחרי עריכה קודם לעימוד הראשוני; אחר כך לפי סדר המסכתות. המסכתות השלמות אחרי כל הפרקים, ועד ALL_MAX בסבב
    T.sort(key=lambda x: (x['n'] == 0, not x['redo'], x['pri'], x['n'], x['var']))
    TA = [x for x in T if x['n'] == 0][:ALL_MAX]
    T = [x for x in T if x['n'] != 0][:max(0, a.max - len(TA))] + TA
    # חלוקה לרסיסים מאוזנת לפי אורך הפרק (יחידות + תוס')
    sh = [[] for _ in range(a.shards)]
    load = [0] * a.shards
    for x in sorted(T, key=lambda x: -(x['units'] + 2 * x['tc'] * x['tos'])):
        i = load.index(min(load))
        sh[i].append(x)
        load[i] += x['units'] + 2 * x['tc'] * x['tos'] + 60
    for i, l in enumerate(sh):
        for x in l:
            x['shard'] = i
    used = sorted({x['shard'] for x in T})
    jsave(a.out, {'tasks': T, 'shards': used, 'waiting': waiting, 'failedSkip': failed_skip, 'at': int(t)})
    jsave(os.path.join(a.store, '_state.json'), st)
    print('משימות %d (ברסיסים %s), ממתינות לעשר דקות שקט %d, נכשלו פעמיים ומדולגות %d' % (len(T), used, waiting, failed_skip))
    if a.github_output:
        with open(a.github_output, 'a') as f:
            f.write('n=%d\nshards=%s\n' % (len(T), json.dumps(used)))


# ---------------------------------------------------------------- render
def cmd_render(a):
    P = jload(a.tasks)
    T = [x for x in P['tasks'] if x['shard'] == a.shard]
    os.makedirs(a.out, exist_ok=True)
    print('רסיס %d: %d משימות' % (a.shard, len(T)))
    need = sorted({x['slug'] for x in T})
    for s in need:
        md = os.path.join(a.mirrors, s)
        if not os.path.exists(os.path.join(md, s + '.html')):
            for att in range(3):
                try:
                    mirror(s, md)
                    break
                except Exception as e:
                    print('מראה נכשלה', s, e)
                    time.sleep(5)

    def one(x):
        s, n, v = x['slug'], x['n'], x['var']
        md = os.path.join(a.mirrors, s)
        tmp = os.path.join(a.out, '_%s-%d-%s.pdf' % (s, n, v))
        rp = tmp + '.json'
        res = dict(x)
        t0 = now()
        why = ''
        for att in range(2):
            try:
                if n == 0:
                    code, log = render_pdf(['--site', md, '--slug', s, '--all', '--tos', '1', '--profile', 'a4-large', '--qs', 'noready=1&qrend=1',
                                            '--timeout', '55', '--out', tmp, '--report', rp] + (['--dev'] if a.dev else []), timeout=max(a.timeout, 3600))
                else:
                    code, log = render_pdf(['--site', md, '--slug', s, '--from', x['from'], '--to', x['to'], '--pk', x['pk'],
                                        '--tos', '1' if x['tos'] else '0', '--profile', x['profile'], '--qs', 'noready=1',
                                        '--out', tmp, '--report', rp] + (['--dev'] if a.dev else []), timeout=a.timeout)
            except subprocess.TimeoutExpired:
                code, log = 9, 'חריגת זמן'
            r = jload(rp, {}) or {}
            ok = code in (0, 3) and os.path.exists(tmp) and os.path.getsize(tmp) > 2000 and r.get('sig')
            if ok and int(r.get('sigN') or 0) == n and r.get('sigVar') == v:
                sig = r['sig']
                f = '%d-%s-%s.pdf' % (n, v, sig[:16])
                os.makedirs(os.path.join(a.out, s), exist_ok=True)
                os.replace(tmp, os.path.join(a.out, s, f))
                iss = {}
                for it in r.get('issues') or []:
                    iss[it.get('type', '?')] = iss.get(it.get('type', '?'), 0) + 1
                res.update(ok=True, sig=sig, f=f, pages=len(r.get('pages') or []), bytes=os.path.getsize(os.path.join(a.out, s, f)),
                           secs=round(now() - t0, 1), gate=code, issues=iss, holes=len(r.get('holes') or []), att=att + 1,
                           planned=x['sig'])
                break
            why = ('קוד %s: ' % code) + (r.get('warn') and '; '.join(map(str, r['warn'][-2:])) or log.strip().splitlines()[-1:] and log.strip().splitlines()[-1] or '')
            if ok:
                why = 'החתימה בדוח אינה של הפרק המבוקש (%s %s)' % (r.get('sigN'), r.get('sigVar'))
        else:
            res.update(ok=False, why=why[:300], secs=round(now() - t0, 1))
        for p in (tmp, rp):
            try:
                os.remove(p)
            except OSError:
                pass
        print(('V' if res.get('ok') else 'X'), s, n, v, res.get('secs'), res.get('pages', ''), res.get('why', ''))
        return res
    out = []
    with cf.ThreadPoolExecutor(max_workers=a.j) as ex:
        for r in ex.map(one, T):
            out.append(r)
    jsave(os.path.join(a.out, 'results-%d.json' % a.shard), out)
    print('רסיס %d: הצליחו %d מתוך %d' % (a.shard, sum(1 for r in out if r.get('ok')), len(out)))


# ---------------------------------------------------------------- collect
def cmd_collect(a):
    st = jload(os.path.join(a.store, '_state.json'), {}) or {}
    fail = st.setdefault('fail', {})
    added, failed = 0, 0
    mans = {}
    for d in a.results:
        for rf in glob.glob(os.path.join(d, '**', 'results-*.json'), recursive=True):
            base = os.path.dirname(rf)
            for r in jload(rf, []):
                s, n, v = r['slug'], str(r['n']), r['var']
                key = '%s|%s|%s' % (s, n, v)
                if not r.get('ok'):
                    f0 = fail.get(key) or {}
                    fail[key] = {'sig': r['sig'], 'n': (f0.get('n', 0) + 1) if f0.get('sig') == r['sig'] else 1, 'why': r.get('why', ''), 't': int(now())}
                    failed += 1
                    continue
                fail.pop(key, None)
                src = os.path.join(base, s, r['f'])
                if not os.path.exists(src):
                    continue
                os.makedirs(os.path.join(a.store, s), exist_ok=True)
                shutil.copy2(src, os.path.join(a.store, s, r['f']))
                man = mans.get(s) or jload(os.path.join(a.store, s + '.json'), None) or {'v': 1, 'slug': s, 'ch': {}}
                mans[s] = man
                cur = man['ch'].setdefault(n, {}).get(v)
                if cur and cur.get('ts', 0) > r.get('ts', int(now())):
                    continue
                ent = {'sig': r['sig'], 'f': r['f'], 'pages': r['pages'], 'bytes': r['bytes'], 'ts': int(now()), 'secs': r['secs']}
                if r.get('issues'):
                    ent['issues'] = r['issues']
                if cur and cur.get('f') != r['f']:
                    ent['prev'] = {k: cur[k] for k in ('sig', 'f', 'ts') if k in cur}
                    # שומרים את הקודם (גרסה אחת אחורה); ישן ממנו כבר אינו מוגש ואינו נשמר במאגר
                    old = (cur.get('prev') or {}).get('f')
                    if old and old not in (r['f'], cur.get('f')):
                        try:
                            os.remove(os.path.join(a.store, s, old))
                        except OSError:
                            pass
                man['ch'][n][v] = ent
                added += 1
    for s, man in mans.items():
        man['at'] = int(now())
        jsave(os.path.join(a.store, s + '.json'), man)
    st['lastCollect'] = {'at': int(now()), 'added': added, 'failed': failed}
    jsave(os.path.join(a.store, '_state.json'), st)
    print('נוספו %d קבצים, נכשלו %d' % (added, failed))
    if a.github_output:
        with open(a.github_output, 'a') as f:
            f.write('added=%d\n' % added)


# ---------------------------------------------------------------- status
def cmd_status(a):
    st = jload(os.path.join(a.store, '_state.json'), {}) or {}
    rows, tot_need, tot_ok, tot_bytes, tot_files = [], 0, 0, 0, 0
    secs = []
    for s in slugs_all():
        sc = jload(os.path.join(a.scans, s + '.json')) or (st.get('scan') or {}).get(s)
        man = jload(os.path.join(a.store, s + '.json'), {}) or {}
        cnt = {v: [0, 0] for v in VARS}
        stale = 0
        for n, c in ((sc or {}).get('ch') or {}).items():
            for v, sig in c['sig'].items():
                e = ((man.get('ch') or {}).get(n) or {}).get(v) or {}
                cnt[v][1] += 1
                if e.get('sig') == sig:
                    cnt[v][0] += 1
                elif e.get('sig'):
                    stale += 1
        for n, vs in (man.get('ch') or {}).items():
            for v, e in vs.items():
                tot_bytes += e.get('bytes', 0)
                tot_files += 1
                if e.get('secs'):
                    secs.append(e['secs'])
        need = sum(x[1] for x in cnt.values())
        ok = sum(x[0] for x in cnt.values())
        tot_need += need
        tot_ok += ok
        rows.append('| %s | %d | %s | %d/%d | %d |' % (s, (sc or {}).get('np', 0), ' | '.join('%d/%d' % tuple(cnt[v]) for v in VARS), ok, need, stale))
    fails = st.get('fail') or {}
    L = ['# מצב ההדפסה המוכנה מראש (פרומפט 115)', '',
         'עודכן: %s (שעון ישראל). נכתב אוטומטית בידי `tools/print/ready.py status` בסוף כל סבב של `print-prerender.yml`.' % ilnow().strftime('%d.%m.%Y %H:%M'), '',
         '**מוכנים: %d מתוך %d קבצים (%.0f%%).** נפח במאגר: %.1f מ"ב ב-%d קבצים. זמן ממוצע לעימוד וריאנט: %s שניות.' % (
             tot_ok, tot_need, 100.0 * tot_ok / max(1, tot_need), tot_bytes / 1048576.0, tot_files, round(sum(secs) / len(secs), 1) if secs else '-'), '',
         '"מוכן" = החתימה בקובץ זהה לחתימה של הפרק בדף החי עכשיו. "ישן" = יש קובץ של נוסח קודם (לא מוגש; הגולש מקבל עימוד חי עד שהקובץ החדש מוכן).', '',
         '| מסכת | פרקים | A4 בלי | A4 עם תוס\' | B5 בלי | B5 עם תוס\' | סה"כ | ישן |', '|---|---|---|---|---|---|---|---|'] + rows
    if fails:
        L += ['', '## נכשלו (שני ניסיונות, לא נוסים שוב עד שהפרק ישתנה)', '']
        L += ['- %s: %s' % (k, v.get('why', '')) for k, v in sorted(fails.items()) if v.get('n', 0) >= 2] or ['- אין']
        L += ['', 'נכשלו פעם אחת (יינסו שוב): %d' % sum(1 for v in fails.values() if v.get('n', 0) < 2)]
    if st.get('scanErrors'):
        L += ['', '## סריקות שנכשלו בסבב האחרון', ''] + ['- %s: %s' % (k, v[:200]) for k, v in st['scanErrors'].items()]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L[:6]))


# ---------------------------------------------------------------- site
def cmd_site(a):
    """מעתיק את המאגר לאתר (site/print). רק קבצים שהמניפסט מפנה אליהם; המניפסט נבדק מול הקבצים - חסר = נמחק מן המניפסט שבאתר"""
    out = os.path.join(a.site, 'print')
    os.makedirs(out, exist_ok=True)
    nf, nb, miss = 0, 0, 0
    for mf in glob.glob(os.path.join(a.store, '*.json')):
        s = os.path.basename(mf)[:-5]
        if s.startswith('_'):
            continue
        man = jload(mf)
        if not man:
            continue
        for n in list(man.get('ch', {})):
            for v in list(man['ch'][n]):
                e = man['ch'][n][v]
                src = os.path.join(a.store, s, e['f'])
                if not os.path.exists(src):
                    del man['ch'][n][v]
                    miss += 1
                    continue
                os.makedirs(os.path.join(out, s), exist_ok=True)
                shutil.copy2(src, os.path.join(out, s, e['f']))
                nf += 1
                nb += os.path.getsize(src)
                e.pop('prev', None)
        with open(os.path.join(out, s + '.json'), 'w', encoding='utf-8') as f:
            json.dump(man, f, ensure_ascii=False, separators=(',', ':'))
    print('הדפסה מוכנה באתר: %d קבצים, %.1f מ"ב%s' % (nf, nb / 1048576.0, (', חסרים %d' % miss) if miss else ''))


def cmd_gate(a):
    """יוצא ב-1 בשבת (מיום שישי בצהריים עד מוצ"ש 17:30)"""
    if shabbat_now():
        print('שבת - אין רינדור')
        sys.exit(1)
    print('לא שבת')


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('scan'); p.add_argument('--store', required=True); p.add_argument('--scans', required=True)
    p.add_argument('--mirrors', default='_work/print-mirrors'); p.add_argument('--slugs', default=''); p.add_argument('--force', action='store_true')
    p.add_argument('-j', type=int, default=4); p.add_argument('--dev', action='store_true', help='בדיקה בלבד: המנוע מן העץ'); p.add_argument('--keep-mirrors', action='store_true')
    p = sp.add_parser('plan'); p.add_argument('--store', required=True); p.add_argument('--scans', required=True); p.add_argument('--out', required=True)
    p.add_argument('--max', type=int, default=400); p.add_argument('--debounce', type=int, default=DEBOUNCE); p.add_argument('--shards', type=int, default=8); p.add_argument('--github-output', default=os.environ.get('GITHUB_OUTPUT', ''))
    p = sp.add_parser('render'); p.add_argument('--tasks', required=True); p.add_argument('--shard', type=int, required=True); p.add_argument('--out', required=True)
    p.add_argument('--mirrors', default='_work/print-mirrors'); p.add_argument('-j', type=int, default=3); p.add_argument('--timeout', type=int, default=1800); p.add_argument('--dev', action='store_true')
    p = sp.add_parser('collect'); p.add_argument('--store', required=True); p.add_argument('--results', nargs='+', required=True)
    p.add_argument('--tasks', default=''); p.add_argument('--github-output', default=os.environ.get('GITHUB_OUTPUT', ''))
    p = sp.add_parser('status'); p.add_argument('--store', required=True); p.add_argument('--scans', required=True); p.add_argument('--out', required=True)
    p = sp.add_parser('site'); p.add_argument('--store', required=True); p.add_argument('--site', required=True)
    sp.add_parser('gate')
    a = ap.parse_args()
    {'scan': cmd_scan, 'plan': cmd_plan, 'render': cmd_render, 'collect': cmd_collect, 'status': cmd_status, 'site': cmd_site, 'gate': cmd_gate}[a.cmd](a)


if __name__ == '__main__':
    main()
