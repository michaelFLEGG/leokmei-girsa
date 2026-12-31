# -*- coding: utf-8 -*-
"""החוקר - ההליכה הלילית (החלק המכני, בלי טוקנים).

עובר כמו גולש על האתרים: כל מסכת, כל גודל מסך, תצוגת זרימה וספר, כל כפתור בסרגל, וכל פרופיל הדפסה,
ומריץ בכל מסך את בודק הכללים (probe.js). שומר צילומים, גיליונות-מגע (sheets.py) לעיון בעיניים, ודוח JSON.

  python tools/chokker/walk.py --site leokmei --only bava-batra --out data/chokker/runs/2026-11-26
  python tools/chokker/walk.py --site all            (כל האתרים, כל המסכתות - הסבב הלילי)
  --parts flow,buttons,print   --print-profiles a4lg,b5lg,book   --max-tiles 60

עדינות כלפי האתר: דפדפן אמיתי, בקשה אחת בכל פעם, השהיה בין דפים (חסימת Cloudflare חסמה בעבר את המשרד).
User-Agent מסומן LeokmeiChokker, כדי שמונה ההדפסות ונתוני הגלישה יוכלו לסנן את החוקר.
"""
import warnings; warnings.filterwarnings('ignore')   # המוח 31.12.2026: בלי רעש DeprecationWarning ביומנים
import os, sys, io, json, time, re, argparse, datetime, random, subprocess, traceback
from urllib.parse import urlparse, urljoin

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PROBE = io.open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
SITES = json.load(io.open(os.path.join(HERE, 'sites.json'), encoding='utf-8'))
UA_TAG = ' LeokmeiChokker/1.0'

VIEWPORTS = [  # שם, רוחב, גובה, צפיפות, נייד
    ('phone', 390, 844, 2, True),
    ('tablet-p', 820, 1180, 2, True),
    ('tablet-l', 1180, 820, 2, True),
    ('desktop', 1440, 900, 1, False),
    ('wide', 1920, 1080, 1, False),
]
SKIP_BTN = re.compile(r'מחק|פרסם|שלח|הצע|סכם|קבל|דחה|התנתק|יציאה|הורד|וורד|שתף|ווטסאפ|הדפס|print|delete|publish', re.I)


def dhash(path):
    """טביעת מראה קטנה (64 סיביות): המוח הלילי מסתכל בעיניים קודם על כל מסך שהמראה שלו השתנה מאתמול."""
    try:
        from PIL import Image
        im = Image.open(path).convert('L').resize((9, 8))
        px = list(im.getdata())
        return '%016x' % sum(1 << i for i in range(64) if px[(i // 8) * 9 + i % 8] > px[(i // 8) * 9 + i % 8 + 1])
    except Exception:
        return None


def log(*a):
    print(*a, flush=True)


class Run:
    def __init__(self, out, seed):
        self.out = out
        os.makedirs(out, exist_ok=True)
        self.res = {'started': datetime.datetime.utcnow().isoformat() + 'Z', 'screens': [], 'print': [], 'buttons': [], 'net': {}, 'errors': []}
        self.rng = random.Random(seed)

    def shot(self, pg, name, full=False):
        p = os.path.join(self.out, 'shots', name + '.jpg')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            pg.screenshot(path=p, type='jpeg', quality=55, full_page=full)
            return os.path.relpath(p, self.out)
        except Exception as e:
            return None


def new_ctx(br, vp, run, allowed):
    name, w, h, dpr, mob = vp
    ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr, is_mobile=mob, has_touch=mob,
                         locale='he-IL', user_agent=None)
    ua = br.new_page().evaluate('navigator.userAgent') if False else None
    net = run.res['net'].setdefault(name, {'foreign': {}, 'bad': {}, 'requests': 0})

    def on_req(r):
        net['requests'] += 1
        host = urlparse(r.url).hostname or ''
        if r.url.startswith('data:') or r.url.startswith('blob:'):
            return
        if not any(host == a or host.endswith('.' + a) for a in allowed):
            net['foreign'][host] = net['foreign'].get(host, 0) + 1

    def on_resp(r):
        if r.status >= 400:
            k = '%d %s' % (r.status, r.url[:140])
            net['bad'][k] = net['bad'].get(k, 0) + 1
    ctx.on('request', on_req)
    ctx.on('response', on_resp)
    return ctx


def attach_console(pg, sink):
    pg.on('pageerror', lambda e: sink.append('pageerror: ' + str(e)[:200]))
    pg.on('console', lambda m: sink.append('console.' + m.type + ': ' + m.text[:200]) if m.type in ('error',) else None)


def reveal_all(pg, limit_s=90):
    """פורש את כל זנב הפרק (שורות lz) בגלילה עד הסוף."""
    t0 = time.time()
    last = -1
    while time.time() - t0 < limit_s:
        n = pg.evaluate("document.querySelectorAll('#flow .row.lz').length")
        if n == 0:
            break
        pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        pg.wait_for_timeout(350)
        if n == last:
            pg.evaluate("typeof revealTail==='function'&&revealTail(1e9)")
            pg.wait_for_timeout(500)
        last = n
    pg.evaluate("window.scrollTo(0,0)")
    return round(time.time() - t0, 1)


def probe(pg, site, mobile):
    # גופן שעוד נטען אינו "גופן חלופי": מחכים שהגופנים יסיימו (עד 5 שניות) לפני הבדיקה
    try:
        pg.evaluate("Promise.race([document.fonts.ready.then(()=>1), new Promise(r=>setTimeout(r,5000))])")
    except Exception:
        pass
    return pg.evaluate(PROBE + '({site:%s, mobile:%s})' % (json.dumps(site), 'true' if mobile else 'false'))


def tiles(pg, run, prefix, max_tiles, sample):
    """צילומי מסך לאורך כל הדף: הראשונים, ועוד מדגם מתחלף כל לילה (לפי זרע התאריך)."""
    H = pg.evaluate("document.documentElement.scrollHeight")
    vh = pg.evaluate("innerHeight")
    n = max(1, int(H / vh) + 1)
    idx = list(range(min(n, max_tiles)))
    if n > max_tiles:
        rest = list(range(max_tiles, n))
        idx += sorted(run.rng.sample(rest, min(sample, len(rest))))
    out = []
    for i in idx:
        pg.evaluate("window.scrollTo(0,%d)" % (i * vh))
        pg.wait_for_timeout(180)
        p = run.shot(pg, '%s-%04d' % (prefix, i))
        if p:
            out.append({'i': i, 'of': n, 'path': p, 'dh': dhash(os.path.join(run.out, p))})
    pg.evaluate("window.scrollTo(0,0)")
    return out


def leokmei_masechet(br, run, base, slug, parts, a):
    allowed = SITES['leokmei']['allowed']
    url = base.rstrip('/') + '/' + slug + '.html'
    perek_keys = []
    perek_rng = {}
    for vp in VIEWPORTS:
        name, w, h, dpr, mob = vp
        if a.viewports and name not in a.viewports.split(','):
            continue
        ctx = new_ctx(br, vp, run, allowed)
        pg = ctx.new_page()
        errs = []
        attach_console(pg, errs)
        rec = {'site': 'leokmei', 'page': slug, 'vp': name, 'mode': 'flow'}
        try:
            t0 = time.time()
            pg.goto(url, wait_until='domcontentloaded', timeout=90000)
            rec['t_dom'] = round(time.time() - t0, 2)
            pg.wait_for_selector('#flow .row', timeout=60000)
            rec['t_first_row'] = round(time.time() - t0, 2)
            rec['t_reveal'] = reveal_all(pg)
            if 'flow' in parts:
                rec['probe'] = probe(pg, 'leokmei', mob)
                rec['tiles'] = tiles(pg, run, '%s/%s/flow' % (slug, name), a.max_tiles if name in ('desktop', 'wide') else 6, a.sample)
            if not perek_keys:
                perek_keys = pg.evaluate("""()=>{try{if(typeof D!=='undefined'&&D.pages){var s=[],k={};D.pages.forEach(function(p){var x=(p.perek||'')+'|'+(p.perekName||'');if(p.perek&&!k[x]){k[x]=1;s.push(x)}});return s}}catch(e){}return []}""")
                # החוקר 14.12.2026: חלון ההדפסה מעביר עם pk גם from/to (דף הפתיחה והסיום של הפרק). בלי אלה הפרק האחרון בתענית (ועוד 15 פרקים) הודפס כמסכת שלמה:
                # 26 עמודים במקום 7, עימוד איטי (P06/P08 כוזבים). הטווח נגזר כאן כמו בחלון.
                perek_rng = pg.evaluate("""()=>{try{var r={};D.pages.forEach(function(p){if(!p.perek||!p.units||!p.units.length)return;var x=(p.perek||'')+'|'+(p.perekName||'');if(!r[x])r[x]=[p.daf,p.daf];r[x][1]=p.daf});return r}catch(e){}return {}}""")
            if 'daf_order' not in run.res:
                run.res['daf_order'] = {}
            if name == 'desktop' and slug not in run.res['daf_order']:
                # השובר 15.12.2026 (D01): תווית דף שנשברה בתוך המסכת (נידה פרק ז: מז. בין נה: ל-נז:) שברה את טווח ההדפסה של הפרק
                run.res['daf_order'][slug] = pg.evaluate("""()=>{try{var V={'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,'ל':30,'מ':40,'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400};
                  function k(d){var m=/^\\s*([א-ת]+)\\s*([.:])\\s*$/.exec(d||'');if(!m)return null;var n=0;for(var i=0;i<m[1].length;i++)n+=V[m[1][i]]||0;return n*2+(m[2]===':'?1:0)}
                  var o=[],prev=null,seen={};D.pages.forEach(function(p,i){var c=k(p.daf);if(c===null)return;if((/^[א-ת]+/.exec(p.daf)||[''])[0].length>3){o.push([i,prev?prev[1]:'',p.daf,'תווית שאינה דף']);return}
                    if(prev!==null&&c<prev[0]-3&&p.daf.length<=6)o.push([i,prev[1],p.daf,'חזרה אחורה']);
                    seen[p.daf]=i;prev=[c,p.daf]});return o.slice(0,10)}catch(e){return []}}""")
            rec['errors'] = errs[:]
            run.res['screens'].append(rec)
            # תצוגת ספר
            if 'flow' in parts and name != 'phone':
                errs.clear()
                pg.evaluate("typeof setView==='function'&&setView('book')")
                pg.wait_for_timeout(1500)
                reveal_all(pg, 40)
                rb = {'site': 'leokmei', 'page': slug, 'vp': name, 'mode': 'book', 'probe': probe(pg, 'leokmei', mob)}
                rb['tiles'] = tiles(pg, run, '%s/%s/book' % (slug, name), 8, max(4, a.sample // 3))
                rb['errors'] = errs[:]
                run.res['screens'].append(rb)
            # כל כפתור בסרגל (מבקר, בלי פעולות כותבות)
            if 'buttons' in parts and name in ('desktop', 'phone'):
                walk_buttons(pg, run, slug, name, mob, url, errs, a)
        except Exception:
            rec['fatal'] = traceback.format_exc()[-600:]
            rec['errors'] = errs[:]
            run.res['screens'].append(rec)
        ctx.close()
        time.sleep(a.pause)
    if 'print' in parts:
        leokmei_print(br, run, base, slug, perek_keys, a, perek_rng)


TAG_JS = """()=>{var seen={};return [].slice.call(document.querySelectorAll('button,[role=button],a.tbpill')).filter(b=>{var r=b.getBoundingClientRect();
    return r.width>0&&r.height>0&&!b.closest('#flow')}).map((b,i)=>{var t=(b.title||b.getAttribute('aria-label')||b.innerText||'').trim().slice(0,40);
    var k=t+'#'+(seen[t]=(seen[t]||0)+1);b.setAttribute('data-chk',k);return {k:k,t:t}})}"""

SIG_JS = """()=>location.href+'|'+document.body.className+'|'+document.documentElement.className+'|'+[].slice.call(document.querySelectorAll('body *')).filter(e=>{var c=getComputedStyle(e);
    if(c.position!=='fixed'&&c.position!=='absolute'||c.display==='none'||c.visibility==='hidden'||+c.opacity===0)return false;var r=e.getBoundingClientRect();return r.width>40&&r.height>40}).length"""


def baseline(pg, url):
    """מצב התחלה נקי: הדף טעון מחדש מן הכתובת המקורית, וכל כפתור מסומן במפתח יציב (טקסט + מספר מופע).
    החוקר 29.11.2026: אסור go_back - הדף מחליף את ה-hash ב-replaceState, וחזרה אחורה יצאה ל-about:blank,
    ומשם כל הכפתורים הבאים "נכשלו" בשרשרת (553 ממצאי B01 כוזבים)."""
    pg.goto(url, wait_until='domcontentloaded', timeout=90000)
    pg.wait_for_selector('#flow .row', timeout=60000)
    pg.wait_for_timeout(800)
    return pg.evaluate(TAG_JS)


def walk_buttons(pg, run, slug, name, mob, url, errs, a):
    pg.evaluate("typeof setView==='function'&&setView('col')")
    btns = baseline(pg, url)
    sig0 = pg.evaluate(SIG_JS)
    dirty = False
    for n, b in enumerate(btns[:a.max_buttons]):
        if SKIP_BTN.search(b['t'] or ''):
            continue
        r = {'site': 'leokmei', 'page': slug, 'vp': name, 'btn': b['t'], 'i': n, 'key': b['k']}
        last = None
        for attempt in (1, 2):
            try:
                if dirty or attempt == 2:
                    baseline(pg, url); dirty = False
                errs.clear()
                sel = '[data-chk="%s"]' % b['k'].replace('"', '\\"')
                if not pg.query_selector(sel):
                    r['skip'] = 'הכפתור אינו קיים במצב ההתחלה'
                    last = None
                    break
                before = pg.evaluate("location.href")
                pg.click(sel, timeout=4000)
                pg.wait_for_timeout(900)
                r['shot'] = run.shot(pg, '%s/%s/btn-%03d' % (slug, name, n))
                r['probe'] = probe(pg, 'leokmei', mob)
                r['nav'] = pg.evaluate("location.href") != before
                r['errors'] = errs[:]
                pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
                # לחיצה ששינתה מצב (דף, תפריט פתוח, תצוגה) - הכפתור הבא מתחיל מדף נקי; אחרת ממשיכים בלי טעינה
                dirty = pg.evaluate(SIG_JS) != sig0
                last = None
                break
            except Exception as e:
                last = str(e)[:200]
                dirty = True
        if last:
            r['fail'] = last
        run.res['buttons'].append(r)


def leokmei_print(br, run, base, slug, keys, a, rng=None):
    """כל פרופיל הדפסה, לכל פרק: עימוד במנוע של האתר עצמו, PDF, ומדידה."""
    allowed = SITES['leokmei']['allowed']
    profs = a.print_profiles.split(',')
    if not keys:
        run.res['errors'].append('print: לא נמצאה מפת פרקים (D.pages) ב-%s' % slug)
        return
    for ki, key in enumerate(keys):
        for prof in profs:
            if prof == 'book' and ki > 0 and not a.all_booklets:
                continue
            # dry=1: בלי מכסת "פרק אחד ביום" ובלי רישום במונה ההדפסות (החוקר אינו מבקר; 17 "כשלים" ב-28.11 היו המכסה)
            q = {'print': '1', 'pk': key, 'tos': '1', 'duplex': '0', 'dry': '1', 'profile': 'a4lg' if prof == 'book' else prof}
            if rng and key in rng:
                q['from'], q['to'] = rng[key][0], rng[key][1]
            if prof == 'book':
                q['lay'] = 'book'
            from urllib.parse import urlencode
            url = base.rstrip('/') + '/' + slug + '.html?' + urlencode(q)
            ctx = new_ctx(br, ('desktop', 1400, 900, 1, False), run, allowed)
            pg = ctx.new_page(); errs = []; attach_console(pg, errs)
            rec = {'site': 'leokmei', 'page': slug, 'perek': key, 'profile': prof, 'url': url}
            try:
                t0 = time.time()
                pg.goto(url, wait_until='domcontentloaded', timeout=90000)
                st = None
                for _ in range(600):
                    st = pg.evaluate("window.__PRN&&window.__PRN.state")
                    if st in ('done', 'error', 'blocked'):
                        break
                    pg.wait_for_timeout(500)
                rec['state'] = st
                rec['t_layout'] = round(time.time() - t0, 1)
                rep = pg.evaluate("(()=>{var r=window.__PRN&&window.__PRN.report;if(!r)return null;return {warn:(r.warn||[]).slice(0,60),keys:Object.keys(r).slice(0,40),error:window.__PRN.error||null}})()")
                rec['report'] = rep
                if st == 'done':
                    pg.emulate_media(media='print')
                    pdf = os.path.join(run.out, 'print', '%s-%d-%s.pdf' % (slug, ki + 1, prof))
                    os.makedirs(os.path.dirname(pdf), exist_ok=True)
                    pg.pdf(path=pdf, prefer_css_page_size=True, print_background=True)
                    rec['pdf'] = os.path.relpath(pdf, run.out)
                    # החוקר 30.11.2026: תקלה במדידה היא תקלה בחוקר (E02), לא כשל הדפסה של הגולש (P01)
                    try:
                        rec['measure'] = measure_pdf(pdf, run.out, '%s/print/%d-%s' % (slug, ki + 1, prof))
                    except Exception:
                        rec['measure_error'] = traceback.format_exc()[-300:]
            except Exception:
                rec['fatal'] = traceback.format_exc()[-500:]
            rec['errors'] = errs[:20]
            run.res['print'].append(rec)
            log('print', slug, ki + 1, prof, rec.get('state'), rec.get('t_layout'))
            ctx.close()
            time.sleep(a.pause)


def measure_pdf(pdf, out, prefix):
    """מדידה על הקובץ שהופק בפועל: עמודים, גודל, תווים אסורים, חללים לבנים, איזון הטורים בעמוד האחרון."""
    import fitz
    from PIL import Image
    d = fitz.open(pdf)
    m = {'pages': len(d), 'size_mm': [round(d[0].rect.width / 72 * 25.4, 1), round(d[0].rect.height / 72 * 25.4, 1)] if len(d) else None,
         'empty_pages': [], 'em_dash': 0, 'en_dash': 0, 'latin': [], 'white_gaps': [], 'balance_last': None, 'fonts': {}, 'thumbs': [], 'fallback': {}}
    latin_ok = re.compile(r'leokmei\.com|PDF|QR|B5|A4', re.I)
    # החוקר 29.11.2026: סוף הפרק הוא העמוד שבו "הדרן עלך" (אחריו בא עמוד "שיננא" - סיכום הפרק). חלל אחרי ההדרן
    # הוא סוף טבעי ולא "חלל לבן", ואיזון הטורים נמדד בעמוד ההדרן ולא בעמוד הסיכום.
    texts = [pp.get_text() for pp in d]
    endp = max([i for i, t in enumerate(texts) if 'הדרן' in t] or [len(d) - 1])
    import collections as _c
    _sz = _c.Counter()
    fallback = {}
    for pi_, pp in enumerate(d):
        for b in pp.get_text('dict')['blocks']:
            for ln in b.get('lines', []):
                for sp in ln['spans']:
                    _sz[round(sp['size'], 1)] += len(sp['text'])
                    # השובר 14.12.2026 (P09): אות שאין בגופני הדפוס (וילנא, פרנק ריהל) נכתבת בגופן מערכת חלופי (נמצא: ◦ במגילה בגופן Liberation)
                    fn_ = sp.get('font') or ''
                    if sp['text'].strip() and not fn_.startswith('Type3') and not re.search(r'Vilna|Frank', fn_):
                        for ch_ in set(sp['text']):
                            if not ch_.isspace():
                                fallback.setdefault('U+%04X' % ord(ch_), [pi_ + 1, fn_.split('+')[-1]])
    body = _sz.most_common(1)[0][0] if _sz else 10
    m['fallback'] = fallback
    # P10 (השובר 14.12.2026): הדפסת פרק היא פרק אחד. כמה שורות "הדרן עלך" שונות = הודפסו כמה פרקים (נמצא: מסכת שלמה כשחסר from/to)
    _hd = set(); _hd_late = set()
    for ti_, t_ in enumerate(texts):
        for mm_ in re.finditer(r'הדרן עלך ([^\n]{2,40})', t_):
            nm_ = re.sub(r'[^א-ת ]', '', mm_.group(1)).strip()
            _hd.add(nm_)
            if ti_ > 0:
                _hd_late.add(nm_)
    m['hadran_distinct'] = sorted(_hd)
    # תיקון 15.12.2026: ההדפסה מתחילה בראש הדף, ולכן עמוד 1 נושא את הדרן הפרק הקודם (נמדד ב-27 הדפסות: מבנה, לא תקלה). רק הדרן זר אחרי עמוד 1 מעיד על כמה פרקים.
    m['hadran_late'] = sorted(_hd_late)
    for i, p in enumerate(d):
        t = p.get_text()
        if not t.strip():
            m['empty_pages'].append(i + 1)
        m['em_dash'] += t.count('—'); m['en_dash'] += t.count('–')
        for w in re.findall(r'[A-Za-z]{2,}[\w.]*', t):
            if not latin_ok.search(w) and len(m['latin']) < 20:
                m['latin'].append([i + 1, w])
        for f in p.get_fonts():
            m['fonts'][f[3]] = m['fonts'].get(f[3], 0) + 1
        pix = p.get_pixmap(dpi=50, colorspace=fitz.csGRAY)
        im = Image.frombytes('L', (pix.width, pix.height), pix.samples)
        W, H = im.size
        px = im.load()
        # שורות לבנות רצופות בתוך תחום הטקסט (בין 8% ל-92% מגובה העמוד)
        run_, best, best_at = 0, 0, 0
        for y in range(int(H * .08), int(H * .92)):
            white = all(px[x, y] > 235 for x in range(int(W * .08), int(W * .92), 3))
            run_ = run_ + 1 if white else 0
            if run_ > best:
                best, best_at = run_, y
        gap_mm = round(best / 50 * 25.4, 1)
        if gap_mm > 25 and i < endp:
            m['white_gaps'].append([i + 1, gap_mm])
        if i == endp:
            # איזון: היכן נגמר טקסט הגוף בכל טור (רק אותיות בגודל הגוף, בלי כותרת רצה, שוליים והערות התוס' הקטנות)
            cols = {'r': 0, 'l': 0}
            ph = p.rect.height
            for b in p.get_text('dict')['blocks']:
                for ln in b.get('lines', []):
                    for sp in ln['spans']:
                        if not sp['text'].strip() or sp['size'] < body * .9:
                            continue
                        y = sp['bbox'][3]
                        if y < ph * .08 or y > ph * .93:
                            continue
                        c = 'r' if (sp['bbox'][0] + sp['bbox'][2]) / 2 > p.rect.width / 2 else 'l'
                        cols[c] = max(cols[c], y)
            if cols['r'] and cols['l']:
                mm = lambda v: round(v / 72 * 25.4, 1)
                m['balance_last'] = {'page': i + 1, 'right_bottom_mm': mm(cols['r']), 'left_bottom_mm': mm(cols['l']), 'diff_mm': mm(abs(cols['r'] - cols['l']))}
        if i < 40:
            tp = os.path.join(out, 'shots', '%s-p%03d.jpg' % (prefix, i + 1))
            os.makedirs(os.path.dirname(tp), exist_ok=True)
            p.get_pixmap(dpi=60).save(tp.replace('.jpg', '.png'))
            Image.open(tp.replace('.jpg', '.png')).convert('RGB').save(tp, quality=55)
            os.remove(tp.replace('.jpg', '.png'))
            m['thumbs'].append(os.path.relpath(tp, out))
    return m


def breaker(br, run, base, a):
    """השובר (29.11.2026): מסלולי גולש שההליכה הרגילה אינה עוברת בהם. כל תקלה נרשמת כהפרה רגילה (נכנסת ליומן).
    יומן הרעיונות: data/chokker/breaker-log.md."""
    from urllib.parse import quote
    V = []
    def v(rule, sev, text):
        V.append({'rule': rule, 'sev': sev, 'text': text})
    slug = a.breaker_slug
    url = base.rstrip('/') + '/' + slug + '.html'
    def fresh(vp=(1440, 900), mob=False, **kw):
        ctx = br.new_context(viewport={'width': vp[0], 'height': vp[1]}, is_mobile=mob, has_touch=mob, locale='he-IL', **kw)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:150]))
        return ctx, pg, errs
    # 1. קישור עמוק לדף שאין לו יחידה משלו - לא נוחת בראש המסכת
    try:
        ctx, pg, errs = fresh()
        pg.goto(url + '#daf=' + quote(a.breaker_missing), wait_until='domcontentloaded', timeout=90000)
        pg.wait_for_selector('#flow .row', timeout=60000); pg.wait_for_timeout(3000)
        cd = pg.evaluate("(document.querySelector('#curdaf')||{}).textContent||''").strip()
        if cd in ('ב.', ''):
            v('X01-deeplink-missing', 'high', 'קישור ל-%s#daf=%s נחת בראש המסכת (%s) ולא ליד הדף' % (slug, a.breaker_missing, cd))
        for e in errs:
            v('E01-console', 'high', 'קישור עמוק: ' + e)
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker deeplink: ' + str(e)[:150])
    # 2. נטפרי חוסם workers.dev: הדף נטען, ההדפסה עובדת
    try:
        ctx, pg, errs = fresh()
        ctx.route('**/*.workers.dev/**', lambda r: r.abort())
        pg.goto(url, wait_until='domcontentloaded', timeout=90000); pg.wait_for_selector('#flow .row', timeout=60000); pg.wait_for_timeout(2000)
        for e in errs:
            v('X02-netfree-workers', 'high', 'כשנטפרי חוסם את workers.dev: ' + e)
        pg.goto(url + '?print=1&pk=1&tos=1&dry=1&profile=a4lg', wait_until='domcontentloaded', timeout=90000)
        st = None
        for _ in range(240):
            st = pg.evaluate("window.__PRN&&window.__PRN.state")
            if st in ('done', 'error', 'blocked'):
                break
            pg.wait_for_timeout(500)
        if st != 'done':
            v('X02-netfree-workers', 'high', 'כשנטפרי חוסם את workers.dev ההדפסה אינה מסתיימת (מצב %s)' % st)
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker netfree: ' + str(e)[:150])
    # 3. טלפון קטן (320) וגופן מערכת מוגדל 150%: בלי גלילה לרוחב ובלי כפתור שבורח מהמסך
    try:
        ctx, pg, errs = fresh((320, 568), True)
        pg.goto(url, wait_until='domcontentloaded', timeout=90000); pg.wait_for_selector('#flow .row', timeout=60000); pg.wait_for_timeout(2000)
        for big in (False, True):
            if big:
                pg.add_style_tag(content='html{font-size:150%!important}'); pg.wait_for_timeout(800)
            sw = pg.evaluate('document.documentElement.scrollWidth')
            out = pg.evaluate("[].slice.call(document.querySelectorAll('button,[role=button]')).filter(b=>{var r=b.getBoundingClientRect();return r.width&&(r.right>innerWidth+1||r.left<-1)&&getComputedStyle(b).visibility!='hidden'&&!b.closest('#flow')&&!b.closest('[hidden]')}).map(b=>(b.title||b.innerText).trim().slice(0,20))")
            tag = 'גופן מוגדל' if big else 'רגיל'
            if sw > 322:
                v('X03-small-phone', 'med', 'טלפון 320 (%s): גלילה לרוחב, רוחב הדף %d' % (tag, sw))
            if out:
                v('X03-small-phone', 'med', 'טלפון 320 (%s): כפתורים מחוץ למסך: %s' % (tag, ', '.join(out[:6])))
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker small: ' + str(e)[:150])
    # 4. רשת איטית (3G): השורה הראשונה תוך 20 שניות
    try:
        ctx, pg, errs = fresh((390, 844), True)
        cdp = ctx.new_cdp_session(pg); cdp.send('Network.enable')
        cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 300, 'downloadThroughput': 750 * 1024 / 8, 'uploadThroughput': 250 * 1024 / 8})
        t0 = time.time(); pg.goto(url, wait_until='domcontentloaded', timeout=180000); pg.wait_for_selector('#flow .row', timeout=180000)
        tr = round(time.time() - t0, 1)
        kb = pg.evaluate("Math.round((performance.getEntriesByType('resource').reduce((a,e)=>a+(e.transferSize||0),0)+((performance.getEntriesByType('navigation')[0]||{}).transferSize||0))/1024)")
        run.res.setdefault('breaker_metrics', {})['slow3g'] = {'first_row_s': tr, 'kb': kb}
        if tr > 20:
            v('X04-slow-3g', 'med', 'ברשת איטית (3G) השורה הראשונה אחרי %.1f שניות (%d ק"ב)' % (tr, kb))
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker 3g: ' + str(e)[:150])
    # 4ב. חיפוש במסכת (השובר 8.12.2026): מילה שחייבת להופיע בכל מסכת מחזירה תוצאות, וחיפוש עם גרשיים וניקוד אינו שובר את הדף
    try:
        ctx, pg, errs = fresh()
        pg.goto(url, wait_until='domcontentloaded', timeout=90000); pg.wait_for_selector('#flow .row', timeout=60000); pg.wait_for_timeout(2500)
        for word, must in (('אמר', True), ('ר"י', False), ('אֲמַר', False), ('"', False), ('\\', False)):
            pg.fill('#q', word); pg.wait_for_timeout(2500)
            n = pg.evaluate("document.querySelectorAll('#sres .res').length")
            if must and n == 0:
                v('X26-search-empty', 'high', 'חיפוש "%s" במסכת %s מחזיר אפס תוצאות' % (word, slug))
            pg.fill('#q', ''); pg.wait_for_timeout(300)
        for e in errs:
            v('E01-console', 'high', 'חיפוש: ' + e)
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker search: ' + str(e)[:150])
    # 5. דף שאינו קיים: דף 404 בעברית של האתר, לא דף ברירת המחדל באנגלית של GitHub
    try:
        ctx, pg, errs = fresh()
        r = pg.goto(base.rstrip('/') + '/no-such-page-chokker.html', timeout=60000); pg.wait_for_timeout(1500)
        # כוזב 1.12.2026: innerText מיד אחרי goto החזיר '' אף שהדף העברי הוגש; textContent אחרי המתנה
        body = pg.evaluate("document.body?document.body.textContent.replace(/\\s+/g,' ').slice(0,300):''")
        if 'GitHub' in body or 'File not found' in body or not re.search('[א-ת]', body):
            v('X05-404', 'med', 'דף שאינו קיים מציג דף שגיאה באנגלית (%s): %s' % (r.status if r else '?', body[:60].replace('\n', ' ')))
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker 404: ' + str(e)[:150])
    # 6. כפתור "חזור" של הדפדפן אחרי "דף הבא": נשאר באתר
    try:
        ctx, pg, errs = fresh()
        pg.goto(url, wait_until='domcontentloaded', timeout=90000); pg.wait_for_selector('#flow .row', timeout=60000); pg.wait_for_timeout(1500)
        b = pg.query_selector('button[title^="דף הבא"]') or pg.query_selector('text=דף הבא')
        if b:
            # הכרעת מיכאל 30.11.2026: "חזור" מחזיר לדף הקודם (נסיגה = ממצא)
            d0 = pg.evaluate("(document.querySelector('#curdaf')||{}).textContent||''").strip()
            b.click(); pg.wait_for_timeout(1500)
            d1 = pg.evaluate("(document.querySelector('#curdaf')||{}).textContent||''").strip()
            pg.go_back(); pg.wait_for_timeout(1500)
            if not pg.url.startswith(base):
                run.res.setdefault('breaker_metrics', {})['back_leaves_site'] = pg.url
                v('X06-back-leaves', 'med', 'אחרי "דף הבא", כפתור "חזור" של הדפדפן יוצא מן האתר (%s) במקום לחזור לדף הקודם' % pg.url[:40])
            else:
                d2 = pg.evaluate("(document.querySelector('#curdaf')||{}).textContent||''").strip()
                if d1 != d0 and d2 != d0:
                    v('X06-back-leaves', 'med', 'אחרי "דף הבא" (%s -> %s), "חזור" נשאר ב-%s ולא חזר לדף הקודם' % (d0, d1, d2))
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker back: ' + str(e)[:150])
    # 7. (השובר 1.12.2026) קישור עמוק פגום - מילה במקום דף, דף מעבר לסוף המסכת, יחידה שאינה קיימת: הדף נטען בלי שגיאה
    for h in ('#daf=zzz', '#daf=' + quote('קנט.'), '#p=99999'):
        try:
            ctx, pg, errs = fresh()
            pg.goto(url + h, wait_until='domcontentloaded', timeout=90000)
            try:
                pg.wait_for_selector('#flow .row', timeout=60000); ok = True
            except Exception:
                ok = False
            pg.wait_for_timeout(1500)
            if not ok:
                v('X07-bad-deeplink', 'high', 'קישור עמוק פגום (%s%s) - הדף לא נטען' % (slug, h))
            for e in errs:
                v('X07-bad-deeplink', 'high', 'קישור עמוק פגום (%s%s): %s' % (slug, h, e))
            ctx.close()
        except Exception as e:
            run.res['errors'].append('breaker baddeep: ' + str(e)[:150])
    # 8. (השובר 1.12.2026) מפת האתר: 25 כתובות במדגם קבוע - כל אחת עונה 200 ו-canonical שלה מצביע על עצמה
    try:
        ctx, pg, errs = fresh()
        rq = ctx.request
        subs = re.findall(r'<loc>([^<]+)</loc>', rq.get(base.rstrip('/') + '/sitemap.xml').text())
        urls = []
        for sm in subs:
            r_ = rq.get(sm)
            if r_.status != 200:
                v('X08-sitemap', 'med', 'מפת אתר משנית אינה נטענת (%d): %s' % (r_.status, sm)); continue
            urls += re.findall(r'<loc>([^<]+)</loc>', r_.text())
        for u in urls[::max(1, len(urls) // 25)][:25]:
            r_ = rq.get(u)
            if r_.status != 200:
                v('X08-sitemap', 'med', 'כתובת במפת האתר עונה %d: %s' % (r_.status, u)); continue
            c_ = re.search(r'<link rel="canonical" href="([^"]+)"', r_.text())
            if c_ and c_.group(1) != u:
                v('X08-sitemap', 'low', 'canonical שונה מן הכתובת שבמפת האתר: %s -> %s' % (u, c_.group(1)))
        run.res.setdefault('breaker_metrics', {})['sitemap_urls'] = len(urls)
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker sitemap: ' + str(e)[:150])
    # 9. (השובר 10.12.2026) מצב כהה וניגודיות גבוהה של המערכת: הטקסט אינו נבלע ברקע (ניגודיות מתחת ל-3 בין צבע הגוף לרקע)
    for scheme, extra in (('dark', {}), ('light', {'forced_colors': 'active'})):
        try:
            ctx, pg, errs = fresh(color_scheme=scheme, **extra)
            pg.goto(url, wait_until='domcontentloaded', timeout=90000); pg.wait_for_selector('#flow .row', timeout=60000); pg.wait_for_timeout(2000)
            cr = pg.evaluate("""() => {
              const lum = c => { const m = c.match(/[\\d.]+/g); if (!m) return null; const f = x => { x /= 255; return x <= .03928 ? x/12.92 : Math.pow((x+.055)/1.055, 2.4); }; return .2126*f(+m[0]) + .7152*f(+m[1]) + .0722*f(+m[2]); };
              const bg = el => { for (let e = el; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor; const m = c.match(/[\\d.]+/g); if (m && (m.length < 4 || +m[3] > .5)) return c; } return 'rgb(255,255,255)'; };
              const el = document.querySelector('#flow .row p, #flow .row') || document.body;
              const a = lum(getComputedStyle(el).color), b = lum(bg(el));
              if (a == null || b == null) return null;
              const hi = Math.max(a, b), lo = Math.min(a, b); return (hi + .05) / (lo + .05); }""")
            if cr is not None and cr < 3:
                v('X27-scheme-contrast', 'high', 'במצב %s של המערכת ניגודיות הטקסט נמוכה (%.1f)' % ('ניגודיות גבוהה' if extra else 'כהה', cr))
            for e in errs:
                v('E01-console', 'high', 'מצב %s: %s' % (scheme, e))
            run.res.setdefault('breaker_metrics', {})['contrast_' + ('hc' if extra else scheme)] = cr
            ctx.close()
        except Exception as e:
            run.res['errors'].append('breaker scheme: ' + str(e)[:150])
    # 10. (השובר 10.12.2026) גופן מוגדל בפי שניים (זום טקסט של מבוגר בטלפון): אין גלילה לרוחב של הדף כולו
    try:
        ctx, pg, errs = fresh(vp=(390, 800), mob=True)
        pg.goto(url, wait_until='domcontentloaded', timeout=90000); pg.wait_for_selector('#flow .row', timeout=60000)
        pg.add_style_tag(content='html{font-size:200% !important}'); pg.wait_for_timeout(2500)
        ov = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        run.res.setdefault('breaker_metrics', {})['text200_overflow'] = ov
        if ov > 4:
            v('X28-text-zoom', 'med', 'בגופן מוגדל פי 2 בטלפון הדף גולש לרוחב ב-%d פיקסלים' % ov)
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker textzoom: ' + str(e)[:150])
    # 11. (השובר 10.12.2026) בלי JavaScript (חסימה של סקריפטים בנטפרי או בדפדפן): הדף אינו לבן, יש הודעה או תוכן
    try:
        ctx, pg, errs = fresh(java_script_enabled=False)
        pg.goto(url, wait_until='domcontentloaded', timeout=90000); pg.wait_for_timeout(1500)
        n = pg.evaluate("document.body.innerText.trim().length")
        run.res.setdefault('breaker_metrics', {})['nojs_text'] = n
        if n < 40:
            v('X29-no-js', 'med', 'בלי JavaScript דף המסכת ריק (%d תווים) וללא הודעה' % n)
        ctx.close()
    except Exception as e:
        run.res['errors'].append('breaker nojs: ' + str(e)[:150])
    run.res['screens'].append({'site': 'leokmei', 'page': 'breaker', 'vp': 'mixed', 'mode': 'breaker', 'probe': {'v': V}, 'errors': []})
    log('breaker', len(V), 'violations')


def generic_site(br, run, key, a):
    """אתר כללי (ממלכת הזוהר, נ"ך המפורש, שפע יואל): זחילה מעמוד הבית, כל גודל מסך, כל הכללים הכלליים."""
    cfg = SITES[key]
    base = cfg['base']
    seen, queue, pages = set(), [base] + [urljoin(base, p) for p in cfg.get('seed', [])], []
    host = urlparse(base).hostname
    ctx = new_ctx(br, VIEWPORTS[3], run, cfg['allowed'])
    pg = ctx.new_page()
    while queue and len(pages) < cfg.get('max_pages', a.max_pages):
        u = queue.pop(0).split('#')[0]
        if u in seen:
            continue
        seen.add(u)
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=60000); pg.wait_for_timeout(1500)
            pages.append(u)
            for h in pg.evaluate("[].slice.call(document.querySelectorAll('a[href]')).map(a=>a.href)"):
                pu = urlparse(h)
                if pu.hostname == host and not re.search(r'\.(pdf|docx?|zip|jpg|png|mp3|mp4)$', pu.path, re.I) and h.split('#')[0] not in seen:
                    queue.append(h)
        except Exception as e:
            run.res['errors'].append('%s crawl %s: %s' % (key, u, str(e)[:120]))
        time.sleep(a.pause)
    ctx.close()
    for vp in VIEWPORTS:
        if a.viewports and vp[0] not in a.viewports.split(','):
            continue
        ctx = new_ctx(br, vp, run, cfg['allowed'])
        for i, u in enumerate(pages):
            pg = ctx.new_page(); errs = []; attach_console(pg, errs)
            rec = {'site': key, 'page': u, 'vp': vp[0], 'mode': 'page'}
            try:
                t0 = time.time(); pg.goto(u, wait_until='load', timeout=60000); rec['t_load'] = round(time.time() - t0, 2)
                pg.wait_for_timeout(1200)
                rec['probe'] = probe(pg, key, vp[4])
                rec['tiles'] = [{'i': 0, 'of': 1, 'path': run.shot(pg, '%s/%s/%03d' % (key, vp[0], i))}]
            except Exception:
                rec['fatal'] = traceback.format_exc()[-400:]
            rec['errors'] = errs[:20]
            run.res['screens'].append(rec)
            pg.close()
            time.sleep(a.pause / 2)
        ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', default='leokmei')
    ap.add_argument('--only', default='')
    ap.add_argument('--out', default='')
    ap.add_argument('--parts', default='flow,buttons,print')
    ap.add_argument('--viewports', default='')
    ap.add_argument('--print-profiles', default='a4lg,b5lg,book')
    ap.add_argument('--all-booklets', action='store_true')
    ap.add_argument('--max-tiles', type=int, default=40)
    ap.add_argument('--sample', type=int, default=24)
    ap.add_argument('--max-buttons', type=int, default=60)
    ap.add_argument('--max-pages', type=int, default=40)
    ap.add_argument('--pause', type=float, default=1.5)
    ap.add_argument('--shard', default='', help='i/n - חלק מן המסכתות, להרצה מקבילה')
    ap.add_argument('--no-breaker', action='store_true', help='בלי מסלולי השובר')
    ap.add_argument('--breaker-slug', default='bava-batra')
    ap.add_argument('--breaker-missing', default='כ.', help='דף שאין לו יחידה משלו במסכת השובר (data/daf-check)')
    a = ap.parse_args()
    day = datetime.date.today().isoformat()
    # 18.12.2026: הליכה ממוקדת (--only) בלי --out דרסה את walk.json.gz של ההליכה הלילית המלאה (קובץ במעקב). ברירת המחדל שלה: תיקיית <יום>-brain.
    out = a.out or os.path.join(ROOT, 'data', 'chokker', 'runs', day + ('-brain' if a.only else ''))
    run = Run(out, seed=day)
    parts = a.parts.split(',')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--font-render-hinting=none'])
        sites = list(SITES) if a.site == 'all' else a.site.split(',')
        for s in sites:
            if s == 'leokmei':
                slugs = a.only.split(',') if a.only else SITES['leokmei']['masechtot']
                if a.shard:
                    i, n = [int(x) for x in a.shard.split('/')]
                    slugs = slugs[i::n]
                for slug in slugs:
                    log('== leokmei', slug)
                    leokmei_masechet(br, run, SITES['leokmei']['base'], slug, parts, a)
                if not a.no_breaker and (not a.shard or a.shard.startswith('0/')):
                    breaker(br, run, SITES['leokmei']['base'], a)
            else:
                log('== site', s)
                generic_site(br, run, s, a)
        br.close()
    run.res['finished'] = datetime.datetime.utcnow().isoformat() + 'Z'
    run.res['args'] = vars(a)
    json.dump(run.res, io.open(os.path.join(out, 'walk.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log('walk done:', out, len(run.res['screens']), 'screens', len(run.res['print']), 'prints', len(run.res['buttons']), 'buttons')


if __name__ == '__main__':
    main()
