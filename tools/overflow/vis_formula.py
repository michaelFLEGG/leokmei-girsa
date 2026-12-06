# -*- coding: utf-8 -*-
"""נוסחת הנראות ואיחוד חצאי שורות (פרומפט 116, 6.12.2026).

מיכאל: "רגע לפני שאני מדפיס אני מייצר כעין סדר חדש על הדף, כדי לייצר נראות במאקרו יותר טובה, שלא יהיו יותר מדי שורות
שבורות". והנוסחה: "איפה אפשר לאחד" חצי שורה לשורות שלפניה, ואיפה זה גולש ממילא ולכן מקטעים.

הכלי הזה:
  א. classify  - סיווג כל ההכרעות של מיכאל (מצב דפוס data/overflow/pm, שכבת העריכות data/edits) ל"טקסט" או ל"מאקרו-נראות".
  ב. score     - ציון הנראות (שורות, חצאי שורות <40%, זנבות <25%, שונות מילוי, פסקה שנגמרת בזנב), ובדיקתו מול הכרעות מצב הדפוס.
  ג. backtest  - הנוסחה לאיחוי שתי פסקאות סמוכות באותה יחידה, מול האיחויים שמיכאל עשה בפועל (חיוביים) ומול הזוגות
                 שהשאיר באותם דפים (שליליים). מדידה במנוע האמיתי (print_engine.js, הצרה עד 2.5%), בשני הפרופילים.
                 מחפש ספים שבהם precision של ההצעות "הבטוחות" עובר את היעד (85%), וכותב data/overflow/formula.json.
  ד. scan      - על מסכת: מדידת המצב הנוכחי (plines של המנוע), כל זוג שאפשר לאחד, מדידת האיחוי בשני הגדלים, סיווג
                 בטוח/הצעה/לא, ולפני-ואחרי (שורות, חצאי שורות, זנבות) לפי פרק. הפלט data/overflow/join/<מסכת>.json.
הכלי אינו כותב לספר ולא לשכבה החיה. החלה אוטומטית רק דרך auto.py (שכבת העריכות), ורק אם formula.json אומר safe_ok.

הרצה (Chromium של Playwright, מראה של האתר: tools/overflow/mirror_site.py):
  uv run --with playwright python tools/overflow/vis_formula.py classify
  uv run --with playwright python tools/overflow/vis_formula.py backtest --site _work/m-eruvin --slug eruvin --mirrors _work
  uv run --with playwright python tools/overflow/vis_formula.py scan --slug eruvin --site _work/m-eruvin --eng _work/eng
"""
import argparse, collections, glob, html as H, io, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
ODIR = os.path.join(ROOT, 'data', 'overflow')
FORMULA = os.path.join(ODIR, 'formula.json')
NIK = re.compile(r'[֑-ׇ⁠]')

# ---------- ציון הנראות ----------
# ברירת המחדל; backtest מכוונן ושומר ב-formula.json
W0 = {'line': 1.0, 'half': 0.6, 'tail': 0.6, 'var': 0.3, 'ptail': 0.4, 'half_t': 0.40, 'tail_t': 0.25}


def weights():
    try:
        return dict(W0, **json.load(io.open(FORMULA, encoding='utf-8')).get('score', {}))
    except Exception:
        return dict(W0)


def score(paras, w=None):
    """paras: [[מילוי שורה 1, 2, ...], ...] (כל שורה 0..1). נמוך = טוב."""
    w = w or weights()
    fills = [f for p in paras for f in p]
    if not fills:
        return 0.0
    L = len(fills)
    half = sum(1 for f in fills if f < w['half_t'])
    tail = sum(1 for f in fills if f < w['tail_t'])
    var = sum(abs(a - b) for a, b in zip(fills, fills[1:])) / max(1, L - 1)
    ptail = sum(1 for p in paras if len(p) >= 2 and p[-1] < w['tail_t'])
    return w['line'] * L + w['half'] * half + w['tail'] * tail + w['var'] * var + w['ptail'] * ptail


def kind_paras(kind):
    """מצב השורות של מצב הדפוס, "2:0.32 1:0.95!" -> [[1,..,0.32],[0.95]] (שורות מלאות לפני האחרונה)"""
    out = []
    for m in re.finditer(r'(\d+):([\d.]+)', kind or ''):
        n, f = int(m.group(1)), float(m.group(2))
        if n <= 0:
            continue
        out.append([0.97] * (n - 1) + [f])
    return out


# ---------- סיווג ההכרעות ----------
MACRO_DET = {'Delete': 'איחוי', 'Backspace': 'איחוי', 'Enter': 'חיתוך', 'Ctrl+0': 'רווח', 'ok': 'אישור נראות', 'auto2': 'איחוי מכני'}
NAV_DET = re.compile(r'^Ctrl\+(?:Shift\+)?Arrow')


def classify_pm(x):
    det, kind = x.get('det') or '', x.get('kind') or ''
    a, b = (kind.split('>') + [''])[:2] if '>' in kind else (kind, '')
    la, lb = sum(len(p) for p in kind_paras(a)), sum(len(p) for p in kind_paras(b))
    if det in MACRO_DET:
        return 'מאקרו', MACRO_DET[det]
    if NAV_DET.match(det):
        return 'רישום', 'תנועת סמן'
    if det.startswith('Ctrl+Digit') or det == 'Ctrl+Slash':
        return 'טקסט', 'סגנון'
    if det == 'type':
        txt, now = x.get('txt') or '', x.get('now') or ''
        if la and lb and lb < la:
            return 'מאקרו', 'קיצור כדי להיכנס'
        if re.sub(r'\s', '', txt) == re.sub(r'\s', '', now):
            return 'מאקרו', 'רווח בנקודת איחוי'
        return 'טקסט', 'ניסוח'
    return 'טקסט', det or '?'


def classify_edit(e):
    if e.get('op') == 'struct':
        k = e.get('kind') or ''
        return ('מאקרו' if k in ('merge', 'split', 'unside-merge', 'hmerge') else 'טקסט'), 'מבנה:' + k
    was, now = e.get('was') or '', e.get('now') or ''
    if re.sub(r'[\s,]', '', was) == re.sub(r'[\s,]', '', now):
        return 'מאקרו', 'רווח/פסיק'
    return 'טקסט', 'נוסח'


def cmd_classify(a):
    res = {'pm': {}, 'edits': {}}
    for fp in sorted(glob.glob(os.path.join(ODIR, 'pm', '*.json'))):
        d = json.load(io.open(fp, encoding='utf-8'))
        c = collections.Counter(classify_pm(x) for x in d.get('items') or [])
        res['pm'][d.get('slug')] = {'n': d.get('n'), 'by': {'%s/%s' % k: v for k, v in c.most_common()}}
    for fp in sorted(glob.glob(os.path.join(ROOT, 'data', 'edits', '*.json'))):
        slug = os.path.basename(fp)[:-5]
        e = [x for x in (json.load(io.open(fp, encoding='utf-8')).get('edits') or []) if not x.get('by') and not x.get('del')]
        if not e:
            continue
        c = collections.Counter(classify_edit(x) for x in e)
        res['edits'][slug] = {'n': len(e), 'by': {'%s/%s' % k: v for k, v in c.most_common()}}
    # ציון הנראות מול הכרעות מצב הדפוס שבהן מצב השורות השתנה
    rows = []
    for fp in sorted(glob.glob(os.path.join(ODIR, 'pm', '*.json'))):
        for x in json.load(io.open(fp, encoding='utf-8')).get('items') or []:
            k = x.get('kind') or ''
            if '>' not in k or x.get('det') == 'ok':
                continue
            b, f = k.split('>')[:2]
            pb, pf = kind_paras(b), kind_paras(f)
            ctx = x.get('ctx') or {}
            if ctx.get('b') and ctx.get('a'):      # ctx.a = לפני, ctx.b = אחרי (המלא; kind מקוצר לפעמים)
                pb = [[0.97] * (q['n'] - 1) + [q['f']] for q in ctx['a'] if q]
                pf = [[0.97] * (q['n'] - 1) + [q['f']] for q in ctx['b'] if q]
            if not pb or not pf or pb == pf:
                continue
            rows.append({'id': x['id'], 'det': x.get('det'), 'before': b.strip(), 'after': f.strip(), 'pb': pb, 'pf': pf})
    res['pm_score'] = rows
    out = a.out or os.path.join(ROOT, '_work', 'p116', 'classify.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    io.open(out, 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
    for k, v in res['pm'].items():
        print('מצב דפוס', k, v)
    tot = collections.Counter()
    for k, v in res['edits'].items():
        for kk, n in v['by'].items():
            tot[kk.split('/')[0]] += n
    print('שכבת העריכות (מיכאל):', dict(tot), 'ב-%d מסכתות' % len(res['edits']))
    print('הכרעות דפוס שמצב השורות בהן השתנה:', len(rows))


# ---------- מדידה במנוע ----------
PROBE = r"""
(function(){var LIST=__LIST__;var X=window.__PRNX;if(!X)return {err:'אין __PRNX'};
 var sq=document.getElementById('prnsq');
 if(!sq){sq=document.createElement('div');sq.className='flow';sq.id='prnsq';
   sq.style.cssText='position:fixed;left:0;top:0;visibility:hidden;pointer-events:none;height:auto;overflow:hidden;columns:auto;column-count:1;padding:0;z-index:-1';
   sq.innerHTML='<div class="row"><div class="rail"></div><div class="main"><p></p></div></div>';document.body.appendChild(sq)}
 var GM=sq.querySelector('.main'),GP=sq.querySelector('p');
 var row=document.getElementById('vfrow');
 if(!row){row=document.createElement('div');row.className='row';row.id='vfrow';row.innerHTML='<div class="rail"></div><div class="main"><p></p></div>';sq.appendChild(row)}
 var HM=row.querySelector('.main'),HP=row.querySelector('p'),out=[];
 LIST.forEach(function(c){
   HM.className=c.mc||'main';HP.className=c.pc||'';HP.style.wordSpacing='';HP.style.letterSpacing='';HP.removeAttribute('data-sq25');HP.innerHTML=c.h;
   var W=HM.getBoundingClientRect().width;
   if(HP.textContent.trim().length>=12)X.squeeze25(HP,GM,GP,W);
   X.loneFix(HP,GM,GP);
   var inf=X.lineInfo(HP);
   out.push({id:c.id,n:inf?inf.n:0,bw:inf?inf.bw:[],W:+W.toFixed(1)})});
 return out})()
"""


def measure(site, slug, items, profile, tmp):
    """items: [{id, h, mc, pc}] -> {id: {'n', 'f': [מילוי כל שורה]}}"""
    from overflow_gen import run_engine
    res = {}
    os.makedirs(tmp, exist_ok=True)
    for i in range(0, len(items), 1200):
        chunk = items[i:i + 1200]
        pf = os.path.join(tmp, 'vfprobe.js')
        io.open(pf, 'w', encoding='utf-8').write(PROBE.replace('__LIST__', json.dumps(chunk, ensure_ascii=False)))
        out = run_engine(site, slug, profile, os.path.join(tmp, 'vf.pdf'), probe=pf, frm='ב.')
        m = re.search(r'^PROBE (.*)$', out, flags=re.M)
        if not m:
            raise SystemExit('עצירה: המדידה לא החזירה תוצאה:\n' + out[-1200:])
        got = json.loads(m.group(1))
        if isinstance(got, dict) and got.get('err'):
            raise SystemExit('עצירה: ' + got['err'])
        for g in got:
            W = g['W'] or 1
            res[g['id']] = {'n': g['n'], 'f': [round(min(1.0, b / W), 3) for b in g['bw']]}
    return res


def esc(t):
    return H.escape(t, quote=False)


def plain(h):
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', h or ''))).strip()


# ---------- הכללים: מתי לא מאחים ----------
ENUM = re.compile(r'^\s*(?:<[^>]+>\s*)*[א-ת]{1,2}[.)]\s')        # אות מספור: פריט/דעה ברשימה
ALT = re.compile(r'^\s*(?:או[: ]|אי נמי|א"נ|ל"א|לישנא|מ"ד|ומ"ד|ויש (?:אומרים|מפרשים)|וי"א|י"א|איכא דאמרי|ואיכא דאמרי|אמרי לה|ואמרי לה|'
                 r'ורבנן|וחכמים|ת"ק|ור\'|ורבי|ורב |ושמואל|ואביי|ורבא|ור"[א-ת]|ורב"[א-ת]|ותניא|ותנן|מיתיבי|ויקשה|ותקשה|והקשו|לימא|תיובתא|'
                 r'איתמר|ת"ר|תנו רבנן|תניא|תנן|תא שמע|ת"ש|אלא|ודחי|ודוחה|ומשני|ומתרץ|ותירץ|-\s*לא\b|ואם תאמר|וא"ת)')
COLON_SPEAKER = re.compile(r'^[^:]{1,22}:')   # תווית דובר בראש השורה
VERD = re.compile(r'^(?:ו?)(?:תיקו|קשיא|תיובתא|קשיין|שמע מינה|ש"מ|תסתיים)\W*$')   # הכרעה בשורה משלה


def guard(pa, pb, unit_k, cls_a, cls_b):
    """None = מותר לאחות, אחרת הסיבה"""
    if unit_k != 'u':
        return 'יחידה שאינה רגילה (%s)' % unit_k
    for c in (cls_a, cls_b):
        if re.search(r'\b(?:nose|dh|mu|m|hatz)\b', c or ''):
            return 'כותרת/משנה'
    ta, tb = plain(pa), plain(pb)
    if not ta or not tb:
        return 'ריקה'
    if 'class="ps"' in pb and len(plain(re.sub(r'<i class="ps">.*?</i>', '', pb))) < 4:
        return 'פסוק לבדו'
    if ENUM.match(pb) or ENUM.match(tb):
        return 'פריט ממוספר (דעה אחרת)'
    if ALT.match(tb):
        return 'דעה/חלופה/קושיה חדשה'
    if COLON_SPEAKER.match(tb) and not ta.endswith(':'):
        return 'דובר חדש'
    if '<i class=' in (pa or '') and not re.sub(r'[\s.:,\-]', '', plain(re.sub(r'<i class="(?:dm|b|kt|bk)">.*?</i>|<b>.*?</b>', '', pa or ''))):
        return 'דיבור מודגש לבדו (כעין כותרת)'
    if VERD.match(tb):
        return 'הכרעה (תיקו, קשיא) בשורה משלה'
    if len(ta.split()) == 1 and not ta.endswith(':') and len(tb.split()) >= 3:
        return 'מילת מפתח לבדה (כעין כותרת)'
    return None


def is_label(pa, pb):
    """תווית דובר לבדה בשורה ("רבה:", "ולר"י:", "א"ל:") והמימרא בשורה הבאה - האיחוי שמיכאל עושה בעקביות (96% בבדיקת האמת).
    שאר האיחויים (שתי שורות של טקסט) מדויקים פחות (74%), ולכן הם הצעה בלבד"""
    ta, tb = plain(pa), plain(pb)
    # תווית ממוספרת ("א. אביי:", "ב. רבא:") היא צלע ברשימת דעות - מיכאל מחזיק אותה כשורה של רשימה (שלוש מחמש השגיאות)
    return ta.endswith(':') and len(ta.split()) <= 3 and not tb.startswith('ש') and not ENUM.match(ta)


def join_html(pa, pb):
    """כמו העורך במחיקת שבירה, וכלל 6: רווח אחרי פסיק/נקודה בנקודת החיבור"""
    pa = pa.rstrip()
    if pa.endswith(':'):
        return pa + pb.lstrip()
    return pa + ' ' + pb.lstrip()


def features(fa, fb, fab):
    """fa, fb, fab: מילוי שורות. מחזיר את התכונות של ההחלטה"""
    return {'na': len(fa), 'nb': len(fb), 'nab': len(fab), 'save': len(fa) + len(fb) - len(fab),
            'la': fa[-1] if fa else 0, 'lb': fb[-1] if fb else 0, 'lab': fab[-1] if fab else 0,
            'room': sum(1 - x for x in fa[:-1]) + (1 - fa[-1] if fa else 0)}


def decide(ft, th):
    """'safe' / 'sugg' / None לפי הספים"""
    if ft['save'] < 1 and not (th.get('balance') and ft['nab'] == ft['na'] + ft['nb'] - 0 and False):
        return None
    if ft['lab'] < th['new_tail']:
        return None                       # האיחוי יוצר זנב חדש
    short = min(ft['la'], ft['lb']) if ft['nb'] == 1 or ft['na'] == 1 else ft['lb']
    lbl = ft.get('islab', True) or not th.get('label_only')
    if ft['nb'] == 1 and ft['lb'] <= th['safe_x'] and ft['nab'] <= th['max_lines'] and lbl:
        return 'safe'
    if ft['na'] == 1 and ft['la'] <= th['safe_x'] and ft['nab'] <= th['max_lines'] and lbl:
        return 'safe'
    if short <= th['sugg_x']:
        return 'sugg'
    return None


TH0 = {'safe_x': 0.40, 'sugg_x': 0.60, 'new_tail': 0.25, 'max_lines': 3, 'label_only': True}


# ---------- backtest ----------
def load_data(fp):
    t = io.open(fp, encoding='utf-8').read()
    return json.loads(t[t.index('{'):t.rindex('}') + 1])


def norm(t):
    return re.sub(r'[^א-ת]', '', NIK.sub('', t or ''))


def collect(mirrors):
    """חיוביים: איחויים של מיכאל בתוך יחידה (שכבת העריכות). שליליים: זוגות סמוכים באותה יחידה, באותם דפים, שלא אוחו"""
    pos, neg = [], []
    for fp in sorted(glob.glob(os.path.join(ROOT, 'data', 'edits', '*.json'))):
        slug = os.path.basename(fp)[:-5]
        E = [x for x in (json.load(io.open(fp, encoding='utf-8')).get('edits') or []) if not x.get('by') and not x.get('del')]
        merges = [x for x in E if x.get('op') == 'struct' and x.get('kind') == 'merge' and len(x.get('texts') or []) == 2]
        mp = os.path.join(mirrors, 'mirror-' + slug, slug + '.data.js')
        dafs = collections.Counter(x.get('daf') for x in E if x.get('op') == 'struct' and x.get('kind') in ('merge', 'split'))
        seen = set()
        for x in merges:
            a, b = x['texts']
            if len(norm(a)) < 3 or len(norm(b)) < 3:
                continue
            if 'class="ps"' in json.dumps(x.get('res')) and len(norm(re.sub(r"'[^']*'", '', b))) < 3:
                continue
            seen.add((norm(a)[-40:], norm(b)[:40]))
            pos.append({'slug': slug, 'daf': x.get('daf'), 'a': esc(a), 'b': esc(b), 'k': 'u', 'ca': 'b0 a0', 'cb': 'b0 a0', 'y': 1, 'src': x['k']})
        if not os.path.exists(mp) or not merges:
            continue
        D = load_data(mp)
        for pg in D.get('pages', []):
            if dafs.get(pg.get('daf'), 0) < 1:
                continue
            for u in pg.get('units') or []:
                L = u.get('l') or []
                for i in range(len(L) - 1):
                    a, b = plain(L[i][1]), plain(L[i + 1][1])
                    if (norm(a)[-40:], norm(b)[:40]) in seen or len(norm(a)) < 3 or len(norm(b)) < 3:
                        continue
                    neg.append({'slug': slug, 'daf': pg.get('daf'), 'a': esc(a), 'b': esc(b), 'k': u.get('k'), 'ca': L[i][0], 'cb': L[i + 1][0], 'y': 0, 'unit': u.get('id')})
    return pos, neg


def grid(rows, profs):
    best = []
    for sx in (0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5):
        for nt in (0.15, 0.25, 0.35, 0.5):
            for ml, lo in [(m, l) for m in (2, 3, 4) for l in (False, True)]:
                th = {'safe_x': sx, 'sugg_x': 0.6, 'new_tail': nt, 'max_lines': ml, 'label_only': lo}
                tp = fp = fn = 0
                for r in rows:
                    d = (not r['why']) and all(decide(r['ft'][p], th) == 'safe' for p in profs)
                    if d:
                        tp += r['y']
                        fp += 1 - r['y']
                    elif r['y']:
                        fn += 1
                P = tp / (tp + fp) if tp + fp else 0
                R = tp / (tp + fn) if tp + fn else 0
                best.append((P, R, tp, fp, th))
    return best


def cmd_backtest(a):
    pos, neg = collect(a.mirrors)
    rows = pos + neg
    print('חיוביים (איחויי מיכאל בתוך יחידה): %d | שליליים (זוגות שהשאיר באותם דפים): %d' % (len(pos), len(neg)))
    items = []
    for i, r in enumerate(rows):
        r['id'] = i
        r['why'] = guard(r['a'], r['b'], r['k'], r['ca'], r['cb'])
        items += [{'id': '%d|a' % i, 'h': r['a']}, {'id': '%d|b' % i, 'h': r['b']}, {'id': '%d|ab' % i, 'h': join_html(r['a'], r['b'])}]
    tmp = os.path.join(ROOT, '_work', 'p116', 'bt')
    M = {}
    for prof in a.profiles.split(','):
        M[prof] = measure(a.site, a.slug, items, prof, tmp)
    for r in rows:
        r['ft'] = {}
        for prof in M:
            fa, fb, fab = (M[prof]['%d|%s' % (r['id'], s)]['f'] for s in ('a', 'b', 'ab'))
            r['ft'][prof] = features(fa, fb, fab)
    io.open(os.path.join(tmp, 'rows.json'), 'w', encoding='utf-8').write(json.dumps(rows, ensure_ascii=False))
    report_bt(rows, a)


def both(ft):
    """ההכרעה בשני הגדלים: הבטוחה רק אם בטוחה בשניהם"""
    return ft


def report_bt(rows, a):
    profs = list(rows[0]['ft'])
    prof = profs[0]
    for r in rows:      # הכללים עשויים להשתנות אחרי המדידה
        r['why'] = guard(r['a'], r['b'], r['k'], r['ca'], r['cb'])
        for p in r['ft']:
            r['ft'][p]['islab'] = is_label(r['a'], r['b'])
    # האוכלוסייה ההוגנת: רק מסכתות שיש בהן גם שליליים (מראה של האתר), אחרת החיוביים מנפחים את הדיוק
    fair = {r['slug'] for r in rows if not r['y']}
    allrows, rows = rows, [r for r in rows if r['slug'] in fair]
    g = grid(rows, profs)
    # מרווח ביטחון: היעד 85%, ובוחרים את הסף הקטן ביותר שעובר 88% (המדגם קטן), אחרת הטוב ביותר מעל 85%
    # ובנוסף: גם תת-הקבוצה שאינה תווית חייבת לעבור 85% כשהיא נכללת בבטוחות (אחרת הממוצע מסתיר אותה)
    def sub_ok(th):
        t = f = 0
        for r in rows:
            if r['why'] or r['ft'][prof].get('islab'):
                continue
            if all(decide(r['ft'][p], th) == 'safe' for p in profs):
                t += r['y']
                f += 1 - r['y']
        return (t + f) == 0 or t / (t + f) >= 0.85
    ok = [x for x in g if x[0] >= 0.88 and x[2] >= 20 and sub_ok(x[4])] or [x for x in g if x[0] >= 0.85 and x[2] >= 20 and sub_ok(x[4])]
    ok.sort(key=lambda x: (-x[1], -x[0]))
    allg = sorted(g, key=lambda x: (-(x[0] if x[2] >= 5 else 0), -x[1]))
    pick = ok[0] if ok else allg[0]
    P, R, tp, fp, th = pick
    # כל הגדלים: בטוח רק כשבטוח בכולם
    tp2 = fp2 = fn2 = 0
    for r in rows:
        d = all(decide(r['ft'][p], th) == 'safe' for p in profs) and not r['why']
        if d:
            tp2 += r['y']
            fp2 += 1 - r['y']
        elif r['y']:
            fn2 += 1
    P2 = tp2 / (tp2 + fp2) if tp2 + fp2 else 0
    R2 = tp2 / (tp2 + fn2) if tp2 + fn2 else 0
    pos = [r for r in rows if r['y']]
    neg = [r for r in rows if not r['y']]
    sv = collections.Counter(min(2, r['ft'][prof]['save']) for r in pos)
    svn = collections.Counter(min(2, r['ft'][prof]['save']) for r in neg)
    why_p = collections.Counter(r['why'] or 'מותר' for r in pos)
    why_n = collections.Counter(r['why'] or 'מותר' for r in neg)
    # התפלגות זנב החיובי מול השלילי (בין הזוגות שהאיחוי חוסך שורה ומותר)
    def hist(rs):
        h = collections.Counter()
        for r in rs:
            ft = r['ft'][prof]
            if ft['save'] >= 1 and not r['why']:
                h[min(9, int(min(ft['lb'] if ft['nb'] == 1 else 1, ft['la'] if ft['na'] == 1 else 1) * 10))] += 1
        return [h.get(i, 0) for i in range(10)]
    by_slug = {}
    for sl in sorted(fair):
        t = f = n_ = 0
        for r in rows:
            if r['slug'] != sl:
                continue
            d = (not r['why']) and all(decide(r['ft'][p], th) == 'safe' for p in profs)
            t += d and r['y']
            f += d and not r['y']
            n_ += (not d) and r['y']
        by_slug[sl] = {'tp': t, 'fp': f, 'fn': n_}
    out = {'made': time.strftime('%Y-%m-%d %H:%M'), 'profiles': profs, 'n_pos': len(pos), 'n_neg': len(neg), 'fair_slugs': sorted(fair),
           'n_pos_all': sum(1 for r in allrows if r['y']), 'by_slug': by_slug,
           'pos_save': dict(sv), 'neg_save': dict(svn), 'pos_guard': dict(why_p), 'neg_guard': dict(why_n),
           'hist_pos': hist(pos), 'hist_neg': hist(neg),
           'pick': {'P': round(P, 3), 'R': round(R, 3), 'tp': tp, 'fp': fp, 'th': th},
           'pick_all_profiles': {'P': round(P2, 3), 'R': round(R2, 3), 'tp': tp2, 'fp': fp2},
           'safe_ok': bool(ok) and P2 >= 0.85,
           'top': [{'P': round(x[0], 3), 'R': round(x[1], 3), 'tp': x[2], 'fp': x[3], 'th': x[4]} for x in allg[:12]]}
    tmp = os.path.join(ROOT, '_work', 'p116', 'bt')
    io.open(os.path.join(tmp, 'result.json'), 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])


def cmd_rereport(a):
    rows = json.load(io.open(os.path.join(ROOT, '_work', 'p116', 'bt', 'rows.json'), encoding='utf-8'))
    report_bt(rows, a)
    if a.write:
        write_formula(json.load(io.open(os.path.join(ROOT, '_work', 'p116', 'bt', 'result.json'), encoding='utf-8')), n_decisions())


# ---------- scan: מסכת אחת, המצב הנוכחי ----------
def cmd_scan(a):
    th = dict(TH0)
    fj = {}
    if os.path.exists(FORMULA):
        fj = json.load(io.open(FORMULA, encoding='utf-8'))
        th.update(fj.get('join') or {})
    D = load_data(os.path.join(a.site, a.slug + '.data.js'))
    unit = {}
    perek_of = {}
    for pg in D.get('pages', []):
        for u in pg.get('units') or []:
            unit[u['id']] = (u, pg)
    rep = {}
    for prof in ('a4-large',):          # המצב הנוכחי לפי העימוד המלא בגודל המוגדל; הגודל הקטן נמדד בבדיקת האיחוי
        rp = os.path.join(a.eng, '%s-%s.pdf.json' % (a.slug, prof))
        if not os.path.exists(rp) and prof == 'a4ref':      # המחולל שומר את a4ref בשם a4
            rp = os.path.join(a.eng, '%s-a4.pdf.json' % a.slug)
        rep[prof] = json.load(io.open(rp, encoding='utf-8'))
    PL = {}
    for prof in rep:
        PL[prof] = {(x['u'], x['li']): x for x in rep[prof]['plines']}
    # שורות שמיכאל ערך או נעל: שכבת העריכות, מרשם keep, נעילת auto
    touched = set()
    ed = os.path.join(ROOT, 'data', 'edits', a.slug + '.json')
    if os.path.exists(ed):
        for e in json.load(io.open(ed, encoding='utf-8')).get('edits') or []:
            if e.get('by'):
                continue
            for t in [e.get('now'), e.get('was')] + list(e.get('texts') or []) + list(e.get('resT') or []):
                if t:
                    touched.add(norm(t)[:60])
    keepn = set()
    for kp in (os.path.join(ODIR, 'keep', a.slug + '.json'),):
        if os.path.exists(kp):
            for it in json.load(io.open(kp, encoding='utf-8')).get('items') or []:
                for t in it.get('lines') or []:
                    keepn.add(norm(t)[:60])
    cands, meta = [], []
    big = PL['a4-large']
    for (u, li), x in sorted(big.items()):
        nx = big.get((u, li + 1))
        if not nx or u not in unit:
            continue
        U, pg = unit[u]
        L = U.get('l') or []
        if li > len(L) - 1:
            continue
        ha, hb = L[li - 1][1], L[li][1]
        why = guard(ha, hb, U.get('k'), L[li - 1][0], L[li][0])
        na, nb = norm(plain(ha))[:60], norm(plain(hb))[:60]
        if not why and (na in touched or nb in touched):
            why = 'שורה שמיכאל ערך'
        if not why and (na in keepn or nb in keepn):
            why = 'שורה נעולה (keep)'
        fa = [round(min(1, b / x['W']), 3) for b in x['bw']]
        fb = [round(min(1, b / nx['W']), 3) for b in nx['bw']]
        i = len(meta)
        meta.append({'u': u, 'li': li, 'daf': pg.get('daf'), 'perek': pg.get('perek'), 'mc': x.get('mc') or 'main', 'why': why,
                     'fa': {'a4-large': fa}, 'fb': {'a4-large': fb}, 'a': plain(ha), 'b': plain(hb), 'ha': ha, 'hb': hb})
        if why:
            continue
        # טרום-סינון זול: האיחוי יכול לחסוך שורה רק אם הזנב קצר מן הרווח שבשורה האחרונה של הראשונה (ועוד 2.5% הצרה לשורה)
        # גם "שורה-שורה וחצי": שתי פסקאות של כמה שורות שסך המילוי שלהן נכנס בשורה אחת פחות
        tot = sum(fa) + sum(fb) - 0.025 * (len(fa) + len(fb))
        if tot > len(fa) + len(fb) - 1 + 0.05:
            continue
        cands.append(i)
    tmp = os.path.join(ROOT, '_work', 'p116', 'scan-' + a.slug)
    from overflow_gen import lg_look
    items = []
    for i in cands:
        m = meta[i]
        cls = (unit[m['u']][0].get('l') or [])[m['li'] - 1][0]
        items.append({'id': '%d|ab' % i, 'h': lg_look(join_html(m['ha'], m['hb'])), 'mc': m['mc'], 'pc': cls})
        items.append({'id': '%d|b' % i, 'h': lg_look(m['hb']), 'mc': m['mc'], 'pc': cls})
        items.append({'id': '%d|a' % i, 'h': lg_look(m['ha']), 'mc': m['mc'], 'pc': cls})
    M = {}
    for prof in ('a4-large', 'a4ref'):
        M[prof] = measure(a.site, a.slug, items, 'a4' if prof == 'a4ref' else prof, tmp)
    out = []
    for i in cands:
        m = meta[i]
        fts, ds = {}, {}
        for prof in M:
            fa, fb, fab = (M[prof]['%d|%s' % (i, s)]['f'] for s in ('a', 'b', 'ab'))
            fts[prof] = features(fa, fb, fab)
            fts[prof]['islab'] = is_label(m['ha'], m['hb'])
            ds[prof] = decide(fts[prof], th)
            m.setdefault('fab', {})[prof] = fab
            m['fa'][prof], m['fb'][prof] = fa, fb
        # בטוח רק אם בטוח בשני הגדלים; הצעה אם חוסכת בגודל המוגדל ואינה פוגעת ברגיל (לא מוסיפה שורה)
        if all(d == 'safe' for d in ds.values()):
            lvl = 'safe'
        elif ds['a4-large'] in ('safe', 'sugg') and fts['a4ref']['save'] >= 0:
            lvl = 'sugg'
        else:
            continue
        # ביקורת: המדידה שלנו משחזרת את מספר השורות של העימוד המלא
        if len(m['fa']['a4-large']) != len(meta[i]['fa']['a4-large']):
            continue
        out.append({'key': 'u%d.%d' % (m['u'], m['li']), 'u': m['u'], 'li': m['li'], 'daf': m['daf'], 'perek': m['perek'], 'level': lvl,
                    'save': fts['a4-large']['save'], 'save_a4': fts['a4ref']['save'], 'ft': fts, 'a': m['a'], 'b': m['b'],
                    'ha': m['ha'], 'hb': m['hb'], 'fa': m['fa'], 'fb': m['fb'], 'fab': m['fab']})
    # בלי שרשראות: כל פסקה באיחוי אחד בלבד (הראשון לפי התועלת)
    out.sort(key=lambda r: (-r['save'], r['u'], r['li']))
    used, fin = set(), []
    for r in out:
        if (r['u'], r['li']) in used or (r['u'], r['li'] + 1) in used:
            continue
        used.add((r['u'], r['li']))
        used.add((r['u'], r['li'] + 1))
        fin.append(r)
    # לפני ואחרי, לפי פרק, בגודל המוגדל
    w = weights()
    per = collections.OrderedDict()
    for (u, li), x in sorted(big.items(), key=lambda kv: kv[0]):
        if u not in unit:
            continue
        pk = unit[u][1].get('perek') or '?'
        fl = [round(min(1, b / x['W']), 3) for b in x['bw']]
        s = per.setdefault(pk, {'lines': 0, 'half': 0, 'tail': 0, 'ptail': 0, 'paras': 0, 'lines2': 0, 'half2': 0, 'tail2': 0, 'ptail2': 0, 'safe': 0, 'sugg': 0})
        s['paras'] += 1
        s['lines'] += len(fl)
        s['half'] += sum(1 for f in fl if f < w['half_t'])
        s['tail'] += sum(1 for f in fl if f < w['tail_t'])
        s['ptail'] += 1 if len(fl) >= 2 and fl[-1] < w['tail_t'] else 0
    for pk, s in per.items():
        s['lines2'], s['half2'], s['tail2'], s['ptail2'] = s['lines'], s['half'], s['tail'], s['ptail']
    for r in fin:
        s = per[r['perek'] or '?']
        s[r['level']] += 1
        if r['level'] != 'safe':
            continue
        fa, fb, fab = r['fa']['a4-large'], r['fb']['a4-large'], r['fab']['a4-large']
        s['lines2'] += len(fab) - len(fa) - len(fb)
        s['half2'] += sum(1 for f in fab if f < w['half_t']) - sum(1 for f in fa + fb if f < w['half_t'])
        s['tail2'] += sum(1 for f in fab if f < w['tail_t']) - sum(1 for f in fa + fb if f < w['tail_t'])
        s['ptail2'] += (1 if len(fab) >= 2 and fab[-1] < w['tail_t'] else 0) - (1 if len(fa) >= 2 and fa[-1] < w['tail_t'] else 0) - (1 if len(fb) >= 2 and fb[-1] < w['tail_t'] else 0)
    skipped = collections.Counter(m['why'] for m in meta if m['why'])
    res = {'slug': a.slug, 'made': time.strftime('%Y-%m-%d %H:%M'), 'th': th, 'safe_ok': bool(fj.get('safe_ok')),
           'n_pairs': len(meta), 'n_measured': len(cands), 'n_safe': sum(1 for r in fin if r['level'] == 'safe'),
           'n_sugg': sum(1 for r in fin if r['level'] == 'sugg'), 'skipped': dict(skipped), 'perek': per,
           'items': [{k: v for k, v in r.items() if k not in ('ha', 'hb')} for r in fin]}
    os.makedirs(os.path.join(ODIR, 'join'), exist_ok=True)
    io.open(os.path.join(ODIR, 'join', a.slug + '.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(res, ensure_ascii=False, indent=1) + '\n')
    print('%s: זוגות %d, נמדדו %d, בטוחות %d, הצעות %d' % (a.slug, len(meta), len(cands), res['n_safe'], res['n_sugg']))
    for pk, s in per.items():
        print(' ', pk, s)


def n_decisions():
    """מספר ההכרעות שהנוסחה לומדת מהן: מצב דפוס (כל המסכתות) ואיחויי מיכאל בשכבת העריכות"""
    n = 0
    for fp in glob.glob(os.path.join(ODIR, 'pm', '*.json')):
        n += json.load(io.open(fp, encoding='utf-8')).get('n') or 0
    for fp in glob.glob(os.path.join(ROOT, 'data', 'edits', '*.json')):
        n += sum(1 for x in json.load(io.open(fp, encoding='utf-8')).get('edits') or []
                 if not x.get('by') and x.get('op') == 'struct' and x.get('kind') in ('merge', 'split', 'unside-merge'))
    return n


def cmd_relearn(a):
    """שימור הלמידה (פרומפט 116 ה): כשנצברו 20 הכרעות חדשות - backtest מחדש, ועדכון הספים ב-formula.json.
    הספים מתעדכנים רק אם הבדיקה החדשה עדיין עומדת ביעד, אחרת safe_ok כבה (ההחלה האוטומטית נעצרת) ונרשם למה"""
    fj = json.load(io.open(FORMULA, encoding='utf-8')) if os.path.exists(FORMULA) else {}
    n, was = n_decisions(), fj.get('n_decisions') or 0
    if n - was < 20 and not a.force:
        print('נוסחת הנראות: %d הכרעות (%d חדשות) - אין צורך בבדיקה מחדש' % (n, n - was))
        return
    pos, neg = collect(a.mirrors)
    fair = {r['slug'] for r in neg}
    npos = sum(1 for r in pos if r['slug'] in fair)
    if len(neg) < 300 or npos < 100:
        fj['relearn_note'] = '%s: %d הכרעות (%d חדשות), אבל רק %d חיוביים ו-%d שליליים במסכתות שיש להן מראה (צריך 100 ו-300) - הספים לא עודכנו. להריץ relearn עם מראות של כמה מסכתות.' % (
            time.strftime('%Y-%m-%d %H:%M'), n, n - was, npos, len(neg))
        io.open(FORMULA, 'w', encoding='utf-8', newline='\n').write(json.dumps(fj, ensure_ascii=False, indent=1) + '\n')
        print('::warning::' + fj['relearn_note'])
        return
    a.profiles = 'a4-large,a4'
    cmd_backtest(a)
    res = json.load(io.open(os.path.join(ROOT, '_work', 'p116', 'bt', 'result.json'), encoding='utf-8'))
    if res['n_neg'] < 300 or res['n_pos'] < 100:
        # אוכלוסייה קטנה מדי (למשל בענן, כשיש מראה של מסכת אחת): לא משנים ספים על סמך מדגם קטן - עצירה רועשת ורישום
        fj['relearn_note'] = '%s: %d חיוביים ו-%d שליליים בלבד (צריך 100 ו-300) - הספים לא עודכנו. להריץ עם מראות של כמה מסכתות.' % (
            res['made'], res['n_pos'], res['n_neg'])
        io.open(FORMULA, 'w', encoding='utf-8', newline='\n').write(json.dumps(fj, ensure_ascii=False, indent=1) + '\n')
        print('::warning::' + fj['relearn_note'])
        return
    write_formula(res, n)


def write_formula(res, n):
    fj = json.load(io.open(FORMULA, encoding='utf-8')) if os.path.exists(FORMULA) else {}
    fj.update({'_הערה': 'פרומפט 116: נוסחת הנראות ואיחוד חצאי שורות. נכתב בידי tools/overflow/vis_formula.py (backtest/relearn). '
                        'safe_ok=true רק כש-precision של ההצעות הבטוחות, בשני הגדלים, עובר 85%. אחרת כל ההצעות הן הצעות למנהל בלבד.',
               'made': res['made'], 'n_decisions': n, 'score': {k: W0[k] for k in W0},
               'join': dict(TH0, **res['pick']['th']), 'backtest': {k: res[k] for k in ('n_pos', 'n_neg', 'pick', 'pick_all_profiles')},
               'safe_ok': bool(res['safe_ok'])})
    io.open(FORMULA, 'w', encoding='utf-8', newline='\n').write(json.dumps(fj, ensure_ascii=False, indent=1) + '\n')
    print('formula.json: safe_ok=%s' % fj['safe_ok'])


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    c = sp.add_parser('classify')
    c.add_argument('--out', default='')
    b = sp.add_parser('backtest')
    b.add_argument('--site', required=True)
    b.add_argument('--slug', required=True)
    b.add_argument('--mirrors', required=True)
    b.add_argument('--profiles', default='a4-large,a4')
    rr = sp.add_parser('rereport')
    rr.add_argument('--write', action='store_true')
    r = sp.add_parser('relearn')
    r.add_argument('--site', required=True)
    r.add_argument('--slug', required=True)
    r.add_argument('--mirrors', required=True)
    r.add_argument('--force', action='store_true')
    s = sp.add_parser('scan')
    s.add_argument('--slug', required=True)
    s.add_argument('--site', required=True)
    s.add_argument('--eng', required=True)
    a = ap.parse_args()
    {'classify': cmd_classify, 'backtest': cmd_backtest, 'rereport': cmd_rereport, 'scan': cmd_scan, 'relearn': cmd_relearn}[a.cmd](a)


if __name__ == '__main__':
    main()
