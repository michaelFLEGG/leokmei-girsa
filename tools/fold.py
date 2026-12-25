# -*- coding: utf-8 -*-
"""fold.py - הקיפול הלילי (פרומפט 51, 16.11.2026).

העיקרון: עורכים רק באתר. העריכות נשמרות בשרת ומוגשות לכל גולש ב-/live מיד. פעם בלילה
(ובכפתור "קפל עכשיו" למנהל) השכבה נכנסת לספר (הוורד הקנוני שבמאגר, input/docx), והשכבה
מתרוקנת. אין כותב אחר לספר: לא אדם, לא המחשב, לא הדרייב.

השיטה היא זו שהוכחה בהמרות של ברכות ושבת (docs/ענן/כלים-ברכות-15.11, כלים-שבת-16.11):
א. A = מה שהמנהל רואה: הבנייה מן הספר עם כל השכבה (מאגר + שרת).
ב. כל עמוד שבו A שונה מן הספר לבדו מסונכרן אל A (word_apply.sync_to_target).
ג. בנייה מן הספר החדש לבדו. עמוד שעדיין שונה מ-A חוזר לנוסח הקודם שלו, ועריכותיו נשארות
   בשכבה (עד הלילה הבא, ובקול ביומן).
ד. השער: הספר החדש עם מה שנשאר בשכבה זהה ל-A בכל עמוד, ואין יותר פסקאות צמודות כפולות.
   נכשל - שום דבר אינו נשמר, והכלי יוצא בקוד שגיאה.
ה. עברו: הספר נשמר, השכבה שבמאגר = מה שנשאר, כל השאר עובר לארכיון (data/word-cloud/ingested,
   ממנו נכתבות המצבות בשרת אחרי הדחיפה: --tombstones). עריכה תלושה (אינה נראית היום בבנייה)
   אינה מוחלת בספר, ולעולם אינה יוצאת מן השכבה (פרומפט 92): היא נשארת בשכבה מסומנת tlusha, ונרשמת
   גם לעיון ב-data/fold/tlushot/<slug>.json (התראת המנהל).

    python tools/fold.py --only berakhot --dry
    python tools/fold.py                       כל המסכתות שב-data/book.json
    python tools/fold.py --tombstones          מצבות בשרת (אחרי הדחיפה)
"""
import os, sys, io, re, json, copy, shutil, tempfile, zipfile, argparse, datetime, urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cloud_word as C            # מגדיר LG_DRIVE לתיקייה זמנית
import word_apply as WA
from docx2json import convert
from lxml import etree

CFG = os.path.join(HERE, 'data', 'book.json')
DEBUG = {}
FOLD = os.path.join(HERE, 'data', 'fold')
LOG = os.path.join(FOLD, 'log.jsonl')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

# ---------------------------------------------------------------- התאמות הסגנונות (כמו בהמרות 15-16.11)
import styles_map as SM
import difflib
WA.SYNC_TYPE['חלון 3'] = 'S'; WA.SYNC_TYPE["משנה ד''ה"] = 'D'
WA.SYNC_NEW_STYLE['S'] = 'חלון 3'
# סגנון ההסבר נקרא בחלק מן הספרים "הסבר ורקע" (ברכות) ולא "רקע והסבר". בלי השם הזה נב. בברכות סורב בכל לילה (22.12.2026)
if 'הסבר ורקע' not in WA.SYNC_PS:
    WA.SYNC_PS = WA.SYNC_PS + ('הסבר ורקע',)
if 'נקודה' not in WA.SYNC_PS:
    WA.SYNC_PS = WA.SYNC_PS + ('נקודה',)
_CS_BASE = {'hs': 'הסבר', 'kt': 'כותרת 3 תו', 'ot': 'אות בודדת תו', 'tn': 'תנאי משנה תו'}
_DM0 = WA._SYNC_CS.get('dm')
_CS_BY_SLUG = {'berakhot': {'dm': "משנה ד''ה תו"}}
WA.SYNC_KEEP_NIKUD = True
ARROW = '→'


def _sig(pairs):
    ch = []
    for t, c in pairs:
        t = (t or '').replace('\xa0', ' ').replace('\t', ' ').replace(ARROW, ' ')
        for x in t:
            ch.append((x, None if x == ' ' else c))
    out = []
    for x, c in ch:
        if x == ' ' and out and out[-1][0] == ' ':
            continue
        out.append((x, c))
    s, cur = '', None
    for x, c in out:
        if c != cur:
            if cur: s += '}'
            if c: s += '{' + c + ':'
            cur = c
        s += x
    if cur: s += '}'
    return s


def _bsig(b):
    pairs = []
    for r in b['runs']:
        if r.get('cs') == WA.NUMBER_STYLE: continue
        c = SM.CS.get(r.get('cs'))
        if r.get('b') and not c: c = 'b'
        pairs.append((r['t'], c))
    ws = any(c and not (t or '').strip() for t, c in pairs)
    return _sig(pairs) + ('\x01' if ws else '')


def sync_plan(blocks, lo, hi, target):
    have = [(b['i'], WA._sync_block_type(b)) for b in blocks[lo:hi]]
    have = [(i, t) for i, t in have if t]
    # 22.12.2026: שתי פסקאות חציצה צמודות מוצגות בדף כעיטור אחד. השנייה אינה פריט להשוואה ואינה נמחקת: כשנמחקה, נשארה
    # חציצה אחת לפני משנה, והבנייה מסתירה חציצה כזאת - העיטור נעלם, והשער החזיר את העמוד (יומא כה:, ועוד 14 בב"מ)
    have = [x for k, x in enumerate(have) if not (k and x[1] == 'X:חציצה' and have[k - 1] == (x[0] - 1, 'X:חציצה'))]
    hk = ['X:חציצה' if t == 'X:חציצה' else WA.sync_key(t, WA._sync_block_text(blocks[i]), blocks[i]['style']) + '\x00' + _bsig(blocks[i]) for i, t in have]
    tk = ['X:חציצה' if x['t'] == 'X:חציצה' else WA.sync_key(WA.sync_type(x), ''.join(s for s, _ in WA.sync_runs(x['m'])), x.get('ps')) + '\x00' + _sig(WA.sync_runs(x['m'])) for x in target]
    sm = difflib.SequenceMatcher(None, hk, tk, autojunk=False)
    return have, hk, tk, sm.get_opcodes()


WA.sync_plan = sync_plan
WA.NUMBER_STYLE = '__none__'
WA._SYNC_T2C['מק'] = 'mk'
WA._SYNC_CS['mk'] = 'מספר קטע'
import mishna_box as _MB
XST = ('חציצה', 'משנה בצד', 'דפים בפרק ב', 'פתיחת פרק', 'הדרן')
_bt0 = WA._sync_block_type


def _sync_block_type(b):
    st = b['style']
    if st in XST:
        if st == 'משנה בצד' and not _MB.MBW.match(b['text']): return None
        if not b['text'].strip(): return None
        return 'X:' + st
    return _bt0(b)


WA._sync_block_type = _sync_block_type


def set_slug_styles(slug):
    WA._SYNC_CS.update(_CS_BASE)
    WA._SYNC_CS['dm'] = _DM0
    WA._SYNC_CS.update(_CS_BY_SLUG.get(slug, {}))

# ---------------------------------------------------------------- היעד מתוך הדף (target.py של ההמרות)
import html as _html
INV = {'mk': 'מק', 'am': 'אם', 'hs': 'הס', 'ps': 'פס', 'dm': 'דה', 'ns': 'נש', 'mf': 'מפ', 'b': 'ב', 'tn': 'מש', 'kt': 'כב', 'ot': 'אות'}


def to_inter(h):
    def rep(m):
        c = m.group(1).split()[0] if m.group(1) else ''
        t = m.group(2)
        if not _html.unescape(re.sub(r'<[^>]+>', '', t)).strip(): return t
        tag = INV.get(c)
        return '{%s:%s}' % (tag, t) if tag else t
    s = re.sub(r'<i class="([^"]*)">(.*?)</i>', rep, h or '', flags=re.S)
    s = re.sub(r'<br\s*/?>', ' ', s)
    s = re.sub(r'<[^>]+>', '', s)
    return _html.unescape(s).replace('‏', '')


def plain(h):
    return re.sub(r'\s+', ' ', _html.unescape(re.sub(r'<[^>]+>', ' ', h or '')).replace('\xa0', ' ')).strip()


def ps_of(cls):
    t = (cls or '').split()
    if 'nk' in t: return 'נקודה'
    if 'hr' in t: return 'רקע והסבר'
    if 'in' in t: return 'פיסקת תשובה'
    if 'sp' in t: return 'רווח לפני'
    return None


def items_of_page(pg):
    out = []

    def side(a):
        for part in re.split(r'<br\s*/?>', a or ''):
            if plain(part):
                out.append({'t': 'S', 'm': to_inter(part)})
    for u in pg['units']:
        k = u.get('k')
        if k == 'u':
            side(u.get('a'))
            for li, (cls, h) in enumerate(u.get('l') or []):
                if cls == 'hatz':
                    # חציצה (***) שהבנייה שמה בתוך היחידה - בוורד היא פסקת חציצה, כמו יחידת חציצה
                    if plain(h): out.append({'t': 'X:חציצה', 'm': to_inter(h), 'ps': 'חציצה'})
                    continue
                cl = (cls or '').split()
                # שורה שהמנהל עשה לה "כותרת נושא" / "כותרת ד"ה משנה" בעורך: בוורד היא פסקת כותרת
                if 'nose' in cl or 'dh' in cl:
                    out.append({'t': 'H' if 'nose' in cl else 'D', 'm': to_inter(h)})
                    continue
                if not plain(h):
                    continue            # שורה ריקה לגמרי: אין לה פסקה בוורד
                # פרומפט 53 (17.11.2026): מעוין - בוורד חלון שכל תוכנו ◆ לפני הפסקה (הבנייה מחזירה אותו למחלקה mu).
                # פסקה ראשונה של יחידה שיש לה כותרת צד: הכותרת במקום המעוין
                if 'mu' in cl and not (li == 0 and plain(u.get('a'))):
                    out.append({'t': 'S', 'm': '\u25c6'})
                it = {'t': 'L', 'm': to_inter(h)}
                p = ps_of(cls)
                if p: it['ps'] = p
                out.append(it)
        elif k == 'm':
            if u.get('mbw') and u.get('mbh') == 'word':
                out.append({'t': 'X:משנה בצד', 'm': u['mbw'], 'ps': 'משנה בצד'})
            side(u.get('w'))
            for cls, h in u.get('l') or []:
                if cls == 'hatz':
                    if plain(h): out.append({'t': 'X:חציצה', 'm': to_inter(h), 'ps': 'חציצה'})
                    continue
                out.append({'t': 'L', 'm': to_inter(h), 'ps': 'משניות'})
        elif k in ('hatz', 'perek-range', 'perek-start', 'hadran'):
            st = {'hatz': 'חציצה', 'perek-range': 'דפים בפרק ב', 'perek-start': 'פתיחת פרק', 'hadran': 'הדרן'}[k]
            out.append({'t': 'X:' + st, 'm': to_inter(u.get('a')), 'ps': st})
        elif k in ('dh', 'nose'):
            side(u.get('w'))
            out.append({'t': 'D' if k == 'dh' else 'H', 'm': to_inter(u.get('a'))})
    return out

# ---------------------------------------------------------------- בנייה ונרמול


def view(docx, slug, masechet, doc, blocks=None):
    """הבנייה כמו באתר: (עמודים גולמיים, סיכום ההחלה). doc=None - הספר לבדו. blocks - בלוקים מוכנים
    (מסכת מכמה קבצים או מקובץ משותף, כמו בבנייה)."""
    import build_site as B
    T = tempfile.mkdtemp(prefix='lg-fold-', dir=C.WORK)
    if doc is not None:
        C.wjson(os.path.join(T, slug + '.json'), doc)
    if blocks is None:
        blocks = convert(docx)
    bj = os.path.join(T, slug + '_blocks.json')
    json.dump(blocks, io.open(bj, 'w', encoding='utf-8'), ensure_ascii=False)
    cap = {}
    real_tidy, real_ase, old_dir = B._side_tidy, B._apply_site_edits, B.EDITS_DIR

    def tidy(p, qa):
        r = real_tidy(p, qa); cap['pages'] = copy.deepcopy(p); return r

    def ase(*a, **k):
        r = real_ase(*a, **k); cap['stat'] = dict(r or {}); return r
    B._side_tidy, B._apply_site_edits, B.EDITS_DIR = tidy, ase, T
    # פרומפט 102: ניקוי כותרות הצד המשוכפלות (B._side_dup) חל במה שהמנהל רואה (A) ולא בספר לבדו, כדי שההבדל
    # ייראה בעמוד ויסונכרן אל הספר. כך הספר עצמו מתנקה בקיפול, ואינו נשען על ניקוי בכל בנייה.
    sd0 = getattr(B, 'SIDE_DUP', None)
    B.SIDE_DUP = doc is not None
    try:
        B.build(bj, os.path.join(T, slug + '.html'), masechet, hagaha=False, sources=None, spacing={})
    finally:
        B._side_tidy, B._apply_site_edits, B.EDITS_DIR = real_tidy, real_ase, old_dir
        if sd0 is not None: B.SIDE_DUP = sd0
    st = cap.get('stat') or {}
    # העריכות שהבנייה השאירה בקובץ: כל מה שלא נמצא כבר בוורד ("נקלט")
    st['keep'] = [e for e in ((C.rjson(os.path.join(T, slug + '.json'), {}) or {}).get('edits') or []) if not e.get('del')] if doc is not None else []
    shutil.rmtree(T, ignore_errors=True)
    return cap['pages'], st


def _fix(x):
    if isinstance(x, dict): return {k: _fix(v) for k, v in x.items()}
    if isinstance(x, list): return [_fix(v) for v in x]
    if isinstance(x, str):
        t = x
        for _ in range(3): t = re.sub(r'<i [^>]*>(\s*)</i>', r'\1', t)
        t = re.sub(r'  +', ' ', t)
        for _ in range(6): t = re.sub(r'<i class="([a-z]+)">([^<]*)</i>( ?)<i class="\1">', r'<i class="\1">\2\3', t)
        return t
    return x


def norm(pages):
    return json.dumps(_fix(json.loads(C._norm_pages(pages))), ensure_ascii=False, sort_keys=True)


def _wsn(t):
    t = (t or '').replace('\xa0', ' ').replace('\u200f', '').replace('\u2060', '')
    for _ in range(3): t = re.sub(r'\{[^:{}]+:(\s*)\}', r'\1', t)            # קטע מעוצב ריק
    t = re.sub(r'\s+', ' ', t)
    # רווח בקצה הפנימי של קטע מעוצב שקול לרווח שמחוצה לו (אין לו ביטוי בדף)
    for _ in range(3):
        t = re.sub(r'\{([^:{}]+):([^{}]*?) \}', r'{\1:\2} ', t)
        t = re.sub(r'\{([^:{}]+): ([^{}]*)\}', r' {\1:\2}', t)
    t = re.sub(r' +', ' ', t).strip()
    for _ in range(6): t = re.sub(r'\{([^:{}]+):([^{}]*)\}( ?)\{\1:', r'{\1:\2\3', t)   # אותו עיצוב משני צדי רווח
    return t


def sync_target(items, blocks):
    """היעד כפי שהספר יכול לשאת אותו (22.12.2026).
    א. כותרת צד שכולה כוכבית ("*", סימן לפריט ברשימה): בבנייה פסקה שכולה כוכביות היא חציצה, יהא סגנונה אשר יהא, ולכן
    בספר היא נעשתה עיטור, והשער החזיר את העמוד בכל לילה (ברכות ו.-י.). תו מחבר בלתי נראה (U+2060) אחרי הכוכבית
    משאיר אותה כותרת צד, וההשוואה (_wsn) מתעלמת ממנו.
    ב. סגנון ההסבר בשם שיש לו בספר הזה."""
    st = {b['style'] for b in blocks}
    alt = 'הסבר ורקע' if 'הסבר ורקע' in st and 'רקע והסבר' not in st else None
    out = []
    for x in items:
        if x.get('t') == 'S' and re.fullmatch(r'\s*\*+\s*', x.get('m') or ''):
            x = dict(x, m=x['m'].strip() + '\u2060')
        if alt and x.get('ps') == 'רקע והסבר':
            x = dict(x, ps=alt)
        out.append(x)
    return out


def first_page_ranges(pgA, pg0, first, hi):
    """העמוד הראשון (22.12.2026): מה שלפני ציון הדף הראשון (first), פתיחת הפרק ולעתים המשנה, מוצג בו, אבל הסנכרון כתב הכול
    אחרי הציון, ופתיחת הפרק נכתבה פעמיים (יומא ב.). היעד נחלק לשניים: היחידות שמקורן לפני הציון נכתבות במקומן, והשאר
    אחריו. יחידה חדשה (מפתחה זמן ולא מספר פסקה) שבגבול הולכת אחרי הציון, אלא אם מה שלפניו השתנה."""
    old = [u for u in pg0['units'] if isinstance(u.get('id'), int) and u['id'] < first]
    if not old:
        return [(first + 1, hi, items_of_page(pgA))]
    sig = page_sig({'units': old})
    ids = {u.get('id') for u in pg0['units']}
    us = pgA['units']
    known = [k for k, u in enumerate(us) if u.get('id') in ids]
    cut = max([k + 1 for k in known if us[k]['id'] < first] or [0])
    if page_sig({'units': us[:cut]}) != sig:
        cut = next((k for k in known if us[k]['id'] > first), len(us))
    lo = min(min(u['id'], u.get('mbi', u['id'])) for u in old)
    pre, post = ({'units': pgA['units'][:cut]}, {'units': pgA['units'][cut:]})
    out = [(first + 1, hi, items_of_page(post))]
    if page_sig(pre) != sig:
        out.append((lo, first, items_of_page(pre)))
    return out


def names_only(a, b):
    """b שונה מ-a רק בסימון שמות ({אם:...}): אותן שורות, אותן אותיות, ואותם סימונים אחרים. סימון של אות מספור
    ("ד.") אינו סימון שם, ואינו מתקבל."""
    nm = re.compile(r'\{אם:([^{}]*)\}')
    bare = lambda t: _wsn(nm.sub(r'\1', t))
    x, y = json.loads(page_sig(a)), json.loads(page_sig(b))
    if len(x) != len(y):
        return False
    for p, q in zip(x, y):
        if p == q:
            continue
        if p[0] != q[0] or p[2] != q[2] or bare(p[1]) != bare(q[1]):
            return False
        old = nm.findall(p[1])
        if any(re.match(r'^\s*[א-ת]{1,2}\.(\s|$)', t) for t in nm.findall(q[1]) if t not in old):
            return False
    return True


def names_once(slug, day=None):
    """העמודים שהמנהל אישר להכניס פעם אחת, אף שתלושה תסמן בהם שם (data/fold/names-once.json). אחרי המועד - אין."""
    d = C.rjson(os.path.join(FOLD, 'names-once.json')) or {}
    if (day or now_iso()[:10]) > (d.get('until') or ''):
        return set()
    return set((d.get('pages') or {}).get(slug) or [])


def page_sig(pg):
    """מה שהוורד נושא מן העמוד: כל שורה, לפי הסדר, עם סוגה, נוסחה, סגנונות התו וסגנון הפסקה.
    החלוקה ליחידות (בלי כותרת צד) נגזרת בבנייה מן הוורד עצמו, ולכן אינה חלק מן ההשוואה."""
    return json.dumps([(x['t'], _wsn(x['m']), x.get('ps') or '') for x in items_of_page(pg)], ensure_ascii=False)


def same_page(a, b):
    return page_sig(a) == page_sig(b)


def same_shown(a, b):
    """a - מה שהמנהל רואה, b - מה שהספר החדש נותן. זהים, חוץ מעיטור (***) הצמוד לכותרת או למשנה (22.12.2026).
    הבנייה אינה מציגה עיטור כזה, כי הכותרת היא ההפרדה. כשהכותרת באה מן השכבה, הכלל עוד לא חל בדף, והעמוד הוחזר בכל לילה
    (ב"מ, ב"ב, סנהדרין). העיטור עצמו כתוב בספר (השער של sync_to_target), ורק הצגתו לפי הכלל."""
    if same_page(a, b):
        return True
    x, y = json.loads(page_sig(a)), json.loads(page_sig(b))
    body = [i for i, z in enumerate(x) if z[0] not in ('S', 'X:משנה בצד')]
    head = lambda z: z[0] in ('H', 'D') or z[0].startswith('X:') or z[2] == 'משניות'
    i = j = 0
    while i < len(x):
        if j < len(y) and x[i] == y[j]:
            i += 1; j += 1
            continue
        if x[i][0] != 'X:חציצה':
            return False
        k = body.index(i)
        near = [x[body[q]] if 0 <= q < len(body) else None for q in (k - 1, k + 1)]
        if not any(z is None or head(z) for z in near):     # None: קצה העמוד, והכותרת בעמוד הסמוך
            return False
        i += 1
    return j == len(y)


def _page_plain(pg):
    out = []
    for u in pg.get('units') or []:
        for k in ('a', 'w', 'mbw'):
            if isinstance(u.get(k), str): out.append(plain(u[k]))
        for l in u.get('l') or []:
            out.append(plain(l[1]))
    return ' \n '.join(out)


PAD = {'on': False}


def markers(blocks):
    """ציון הדף שפותח כל עמוד, כמו בבנייה (build_site): עמוד n כאן הוא עמוד n באתר.
    פרומפט 108 (1.12.2026): הספירה הקודמת לא תאמה את הבנייה בשלושה מקרים, והשער עצר מסכתות שלמות בלי שום
    טעות בספר: (א) שני ציונים רצופים שאין ביניהם טקסט (עמוד ריק, למשל "יג." ומיד "יג:" במגילה ובשבועות אחרי
    תיקוני הדף של 24.11) - הבנייה מצרפת את הריק לבא אחריו כטווח, ולכן זה עמוד אחד; (ב) ציון דף שאין בו
    טקסט - הבנייה פותחת לו עמוד (בנזיר וביבמות); (ג) שרשרת ארוכה של ציונים ריקים (אינדקס הדפים שבסוף יבמות)
    או ציונים ריקים בסוף הקובץ - אינם עמודים כלל. מוחזר הציון הראשון שבכל שרשרת, כך שטווח העמוד מתחיל בו.
    הבדיקה שהספירה תואמת את הבנייה תווית בתווית: fold_one (השער) ו-tools/fold_markers_test.py."""
    import build_site as _B
    dk = [k for k, x in enumerate(blocks) if SM.role_of(x) == 'daf']
    # ציון דף שנכתב פעמיים ברצף (סנהדרין לג.) - הבנייה רואה בו עמוד אחד, וכך גם כאן
    dk = [k for j, k in enumerate(dk) if not (j and dk[j - 1] == k - 1 and blocks[k]['text'].strip() == blocks[k - 1]['text'].strip())]
    # 16.12.2026 (הרכז): פסקת דף ריקה לפני ציון הדף הראשון (בראש הוורד של פסחים) אינה פותחת עמוד בבנייה
    # (build_site, החוקר 16.12 09:44), ולכן אינה ציון דף גם כאן. בלי זה השער נכשל: 239 ציונים מול 238 עמודים.
    while dk and not blocks[dk[0]]['text'].strip():
        dk = dk[1:]

    def has_text(lo, hi):
        for x in blocks[lo:hi]:
            if x['text'].strip() and SM.role_of(x) not in ('skip', 'daf', 'anchor'):
                return True
        return False
    mk, carry = [], []
    for j, k in enumerate(dk):
        hi = dk[j + 1] if j + 1 < len(dk) else len(blocks)
        carry.append(k)
        if not has_text(k + 1, hi):
            continue
        # שרשרת ריקה ארוכה (אינדקס דפים) אינה חלק מן העמוד: העמוד מתחיל בציון שלו
        mk.append(carry[0] if len(carry) - 1 <= _B.DAF_RANGE_MAX else k)
        carry = []
    return ([-1] + mk) if PAD['on'] else mk


def marker_label(blocks, k):
    """תווית העמוד שנפתח בציון k, כמו בבנייה: ציונים ריקים רצופים מצטרפים לציון האחרון שבשרשרת (פרומפט 108)."""
    lab = blocks[k]['text'].strip()
    for x in blocks[k + 1:]:
        r = SM.role_of(x)
        if r == 'daf':
            lab = x['text'].strip(); continue
        if x['text'].strip() and r not in ('skip', 'anchor'):
            break
    return lab


def marker_end(blocks, k):
    """האינדקס של הציון האחרון בשרשרת הציונים שנפתחת ב-k. תוכן העמוד מתחיל אחריו.
    23.12.2026: הסנכרון התחיל מיד אחרי הציון הראשון, ולכן מחק את השני כאילו היה תוכן ישן (סנהדרין פו. וצט., מגילה יג:)."""
    last = k
    for j in range(k + 1, len(blocks)):
        r = SM.role_of(blocks[j])
        if r == 'daf':
            last = j
        elif blocks[j]['text'].strip() and r not in ('skip', 'anchor'):
            break
    return last


def build_daf_fix():
    """תיקוני התווית שהבנייה עושה בתצוגה בלבד (DAF_FIX שבתוך build_site.build), כדי שהשער לא יראה בהם אי-התאמה."""
    import ast
    src = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_site.py'), encoding='utf-8').read()
    mm = re.search(r"DAF_FIX=(\{.*?\]\})\n", src, re.S)
    return ast.literal_eval(mm.group(1)) if mm else {}


def page_labels(blocks, mk, W0, masechet):
    """תוויות העמודים לפי ציוני הדף שבספר, אחרי תיקוני התצוגה של הבנייה. פרומפט 108: השער משווה אותן לעמודי הבנייה."""
    fx = {(a, b) for a, b, _t in build_daf_fix().get(masechet, [])}
    ml = [(W0[0].get('daf') if W0 else '') if k == -1 else marker_label(blocks, k) for k in mk]
    return [W0[n].get('daf') if n < len(W0) and (x, W0[n].get('daf')) in fx else x for n, x in enumerate(ml)]


def revert_pages(src, dst, pages):
    """העמודים שנמסרו חוזרים בספר החדש (dst) לנוסח שלהם בספר הקודם (src), פסקה בפסקה."""
    if not pages:
        return
    bs = convert(src); pms = dict(convert.last.get('pmap') or {}); pms[-1] = -1
    ms = [pms[i] for i in markers(bs)]
    bd = convert(dst); pmd = dict(convert.last.get('pmap') or {}); pmd[-1] = -1
    md = [pmd[i] for i in markers(bd)]
    if len(ms) != len(md):
        raise RuntimeError('מספר ציוני הדף שונה בין הספר הקודם לחדש')
    z = zipfile.ZipFile(src); ds = etree.fromstring(z.read('word/document.xml')); z.close()
    z = zipfile.ZipFile(dst); dd = etree.fromstring(z.read('word/document.xml')); z.close()
    ps = ds.find(W + 'body').findall(W + 'p')
    body = dd.find(W + 'body')
    for n in sorted(pages, reverse=True):
        pd = body.findall(W + 'p')
        s_lo, s_hi = ms[n] + 1, (ms[n + 1] if n + 1 < len(ms) else len(ps))
        d_lo, d_hi = md[n] + 1, (md[n + 1] if n + 1 < len(md) else len(pd))
        anchor = pd[d_lo - 1] if d_lo > 0 else None
        for p in pd[d_lo:d_hi]:
            body.remove(p)
        for p in reversed(ps[s_lo:s_hi]):
            if anchor is None: body.insert(0, copy.deepcopy(p))
            else: anchor.addnext(copy.deepcopy(p))
    tmp = dst + '.rev'
    zin = zipfile.ZipFile(dst); zout = zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED)
    for it in zin.infolist():
        data = zin.read(it.filename)
        if it.filename == 'word/document.xml':
            data = etree.tostring(dd, xml_declaration=True, encoding='UTF-8', standalone=True)
        zout.writestr(it, data)
    zin.close(); zout.close()
    os.replace(tmp, dst)

# ---------------------------------------------------------------- השכבה


def live_doc(slug):
    """המסמך שבשרת: עם מפתח המנהל (כולל מצבות), ובלעדיו /live הציבורי."""
    if C.admin_key():
        return C.server_doc(slug)
    req = urllib.request.Request(C.API + '/live?slug=' + slug, headers={'user-agent': 'Mozilla/5.0 leokmei-fold/1.0'})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode('utf-8')).get('doc') or {'edits': []}


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def log_rec(rec):
    os.makedirs(FOLD, exist_ok=True)
    io.open(LOG, 'a', encoding='utf-8', newline='\n').write(json.dumps(rec, ensure_ascii=False) + '\n')


# ---------------------------------------------------------------- קיפול מסכת אחת


def _dup_key(t):
    return re.sub(r'[^א-ת0-9]+', '', re.sub(r'\{[^:{}]+:', '', t or ''))


def page_dups(pg):
    """זוגות השורות הצמודות בעמוד כפי שהמנהל רואה אותו, לפי אותיותיהן."""
    ks = [_dup_key(x['m']) for x in items_of_page(pg)]
    return set(zip(ks, ks[1:]))


def dup_pages_new(before, after, A=None):
    """מספרי העמודים (לפי ציוני הדף) שבהם יש ב-after זוג פסקאות צמודות כפולות שאינו ב-before.
    A (22.12.2026): זוג כפול שהמנהל רואה בעצמו באותו עמוד באתר אינו תקלה של הקיפול. הספר נושא את מה שבאתר."""
    import bisect, collections
    import ingest_repo as IR
    def pairs(path):
        b = convert(path)
        dix = markers(b)
        out = []
        for k in range(len(b) - 1):
            x, y = b[k], b[k + 1]
            v1, v2 = WA._nw(x['text']), WA._nw(y['text'])
            hit = bool(v1) and v1 == v2
            if not hit and x.get('style') == y.get('style') and not (x.get('style') or '').startswith('דף'):
                hit = bool(IR.near_dup_kind(x.get('text'), y.get('text')))
            if hit:
                out.append((bisect.bisect_right(dix, k) - 1, v1 + '|' + v2))
        return out
    have = collections.Counter(sig for _, sig in pairs(before))
    pages = set()
    for n, sig in pairs(after):
        if have[sig] > 0:
            have[sig] -= 1
        elif n >= 0:
            if A is not None and n < len(A) and tuple(_dup_key(x) for x in sig.split('|', 1)) in page_dups(A[n]):
                continue
            pages.add(n)
    return sorted(pages)


# ---------------------------------------------------------------- פרומפט 64 (19.11.2026): מוצמדות, כמה קבצים, קובץ משותף
WPIN = os.path.join(HERE, 'data', 'word-pin')


def pin_of(slug, m):
    """מסכת שנבנית מצילום מוצמד: (שם הקובץ החי, נתיב הצילום) או None. הצילום הוא מה שהמנהל רואה היום,
    ולכן הוא נקודת המוצא של הקיפול. בשמירה הוא (עם העריכות) נכתב אל הקובץ הקנוני, וההצמדה יורדת."""
    import build_all
    pins = C.rjson(os.path.join(WPIN, 'pins.json'), {}) or {}
    for f, rel in pins.items():
        if build_all.masechet_of(f) == m and not build_all.split_of(f):
            p = os.path.join(HERE, rel)
            if os.path.exists(p):
                return f, p
    return None


def pin_adjust(slug, docx, raw, log=print):
    """הבנייה בתוך הקיפול (view) אינה קוראת את data/word-pin. כדי שהקיפול יראה בדיוק מה שהאתר בונה:
    א. recovered-<slug>.json (פעיל כל עוד ההצמדה לאותו צילום): העריכות נכנסות לשכבה שמקפלים.
    ב. absorbed-<slug>.json (פעיל כשהוורד הוא אותו נוסח): העריכות כבר בוורד, ואינן מוחלות שוב. הן יוצאות
       מן החישוב, ובסוף יוצאות מן השכבה (מצבה), כי אחרי הקיפול הרשימה אינה פעילה עוד.
    מחזיר (raw מתוקן, העריכות שנקלטו)."""
    import build_site as B
    edits = list(raw['edits'])
    absorbed = []
    ap = os.path.join(WPIN, 'absorbed-' + slug + '.json')
    if os.path.exists(ap):
        ad = C.rjson(ap) or {}
        sha = B.blocks_sha(convert(docx))
        if ad.get('text_sha') and ad.get('text_sha') == sha:
            ts = set(ad.get('t') or [])
            absorbed = [e for e in edits if e.get('t') in ts]
            edits = [e for e in edits if e.get('t') not in ts]
            log('%s: %d עריכות כבר בוורד המוצמד (absorbed) - אינן מוחלות שוב, ויוצאות מן השכבה' % (slug, len(absorbed)))
    rp = os.path.join(WPIN, 'recovered-' + slug + '.json')
    pins = C.rjson(os.path.join(WPIN, 'pins.json'), {}) or {}
    if os.path.exists(rp):
        rd = C.rjson(rp) or {}
        if rd.get('pin') in pins.values():
            have = {(e.get('k'), e.get('t')) for e in edits}
            ts = {e.get('t') for e in absorbed}
            add = [dict(x) for x in rd.get('edits') or [] if (x.get('k'), x.get('t')) not in have
                   and not x.get('del') and x.get('t') not in ts]
            edits += add
            log('%s: %d עריכות משוחזרות (recovered) נכנסות לשכבה שמקפלים' % (slug, len(add)))
    edits.sort(key=lambda e: e.get('t') or 0)
    return dict(raw, edits=edits), absorbed


def _body_paras(dx):
    return [c for c in dx.find(W + 'body') if c.tag == W + 'p']


def _read_doc(path):
    z = zipfile.ZipFile(path); d = etree.fromstring(z.read('word/document.xml')); z.close()
    return d


def _write_doc(src, dst, d, styles=None):
    tmp = dst + '.tmp'
    zin = zipfile.ZipFile(src); zout = zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED)
    for it in zin.infolist():
        data = zin.read(it.filename)
        if it.filename == 'word/document.xml':
            data = etree.tostring(d, xml_declaration=True, encoding='UTF-8', standalone=True)
        elif it.filename == 'word/styles.xml' and styles is not None:
            data = styles
        zout.writestr(it, data)
    zin.close(); zout.close()
    os.replace(tmp, dst)


def merge_styles(path, part_docx, paras):
    """הקיפול מוסיף לקובץ החלק סגנונות שחסרו בו (word_apply), ובלעדיהם בקובץ השלם הפסקאות החדשות איבדו את סגנונן
    (סנהדרין, 66 עמודים, 22.12.2026). מזהה שכבר תפוס בקובץ השלם בסגנון אחר מוחלף, גם בפסקאות. מחזיר styles.xml או None."""
    def read(f):
        with zipfile.ZipFile(f) as z:
            return etree.fromstring(z.read('word/styles.xml'))
    name = lambda st: st.find(W + 'name').get(W + 'val') if st.find(W + 'name') is not None else None
    root = read(path)
    here = {st.get(W + 'styleId'): name(st) for st in root.findall(W + 'style')}
    by_name = {(st.get(W + 'type'), name(st)): st.get(W + 'styleId') for st in root.findall(W + 'style')}
    ren, added = {}, 0
    for st in read(part_docx).findall(W + 'style'):
        sid = st.get(W + 'styleId')
        if here.get(sid, 0) == name(st):
            continue
        same = by_name.get((st.get(W + 'type'), name(st)))
        new = same or sid
        while not same and new in here:
            new += '1'
        if new != sid:
            ren[sid] = new
        if not same:
            st = copy.deepcopy(st); st.set(W + 'styleId', new)
            root.append(st); here[new] = name(st); added += 1
    if ren:
        for p in paras:
            for el in p.iter(W + 'pStyle', W + 'rStyle'):
                el.set(W + 'val', ren.get(el.get(W + 'val'), el.get(W + 'val')))
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True) if added else None


def part_ranges(path, spec):
    """טווח הפסקאות (בגוף המסמך) שהחלק הזה של המסכת תופס בקובץ, בדיוק כמו שהבנייה בוחרת
    (build_all.merge_masechet לכמה קבצים, build_all.split_file לקובץ משותף). (lo, hi) של אינדקסי w:p."""
    import build_all
    from build_all import daf_key
    blocks = convert(path); pmap = dict(convert.last.get('pmap') or {})
    if 'cut' in spec:
        sp = build_all.split_file(path, spec['split'])
        if not sp:
            raise RuntimeError('לא נמצאה נקודת חיתוך בקובץ %s' % os.path.basename(path))
        n0 = sum(len(b) for _, b in sp[:spec['cut']])
        n1 = n0 + len(sp[spec['cut']][1])
        sel = list(range(n0, n1))
    else:
        lo, hi = spec.get('lo'), spec.get('hi')
        sel, pending, started, last = [], [], False, None
        for b in blocks:
            k = daf_key(b['daf'])
            if k is not None: last = k
            k = k if k is not None else last
            keep = spec.get('first', False) if k is None else ((lo is None or k >= lo) and (hi is None or k <= hi))
            if not keep:
                if b['style'] in ('פרק', 'פתיחת פרק'): pending = [b['i']]
                elif b['style'] == 'פרק שם': pending.append(b['i'])
                continue
            if not started:
                started = True; sel += pending; pending = []
            sel.append(b['i'])
    ps = sorted(pmap[i] for i in sel if i in pmap)
    if not ps:
        raise RuntimeError('החלק ריק')
    plo, phi = ps[0], ps[-1] + 1
    return plo, phi


def extract_part(path, plo, phi, out):
    d = _read_doc(path)
    body = d.find(W + 'body')
    ps = _body_paras(d)
    for k, p in enumerate(ps):
        if k < plo or k >= phi:
            body.remove(p)
    # סימניות ברמת הגוף (bookmarkEnd) אינן תוכן: יוצאות מן הקובץ הזמני ונשארות במקומן בקובץ השלם.
    # טבלה וכד' - אין דרך בטוחה להחזיר, ולכן עוצרים
    for c in list(body):
        if c.tag in (W + 'bookmarkStart', W + 'bookmarkEnd'):
            body.remove(c)
    if any(c.tag not in (W + 'p', W + 'sectPr') for c in body):
        raise RuntimeError('בטווח יש רכיבים שאינם פסקאות')
    _write_doc(path, out, d)


def splice_part(path, plo, phi, part_docx, out):
    """הפסקאות של החלק המקופל נכנסות לקובץ השלם במקום הטווח (plo, phi)."""
    d = _read_doc(path)
    body = d.find(W + 'body')
    ps = _body_paras(d)
    new = _body_paras(_read_doc(part_docx))
    styles = merge_styles(path, part_docx, new)
    anchor = ps[plo - 1] if plo > 0 else None
    for p in ps[plo:phi]:
        body.remove(p)
    if anchor is None:
        for p in reversed(new): body.insert(0, copy.deepcopy(p))
    else:
        for p in reversed(new): anchor.addnext(copy.deepcopy(p))
    _write_doc(path, out, d, styles)


def edit_in(e, spec, m):
    """העריכה שייכת לחלק הזה (לפי ציון הדף שלה)."""
    if 'cut' in spec:
        return True
    from build_all import daf_key
    k = daf_key(e.get('daf') or '')
    if k is None:
        return bool(spec.get('first'))
    lo, hi = spec.get('lo'), spec.get('hi')
    return (lo is None or k >= lo) and (hi is None or k <= hi)



def _unit_sig(u):
    t = (u.get('a') or '') + ' ' + ' '.join((x[1] if isinstance(x, (list, tuple)) and len(x) > 1 else str(x)) for x in (u.get('l') or []))
    return (u.get('k'), _wsn(plain(t))[:120])


def relabel_after_daffix(slug, m, docx0, docx1, raw, log=print, raw0=None):
    """פרומפט 92 (24.11.2026): תיקוני ציוני הדף (daf_fix) משנים את תווית העמוד של קטעים שלמים, וכל עריכה מאותרת
    בעמוד שנרשם בה (e.daf) ובשכניו בלבד - בבנייה ובדפדפן. בשבת נמדד: 58 עריכות של מיכאל שנמצאות היום בדף לא נמצאו
    אחרי תיקוני הדף, והיו נעלמות מן הדף. כאן כל עריכה כזאת מקבלת את התווית החדשה של אותו מקום בספר:
    היחידות של הספר לפני התיקון ואחריו זהות (רק ציוני הדף זזו), ולכן הן מותאמות ברצף, ולכל תווית ישנה ידוע אילו
    תוויות חדשות יש באותו קטע. העריכה מנסה אותן לפי הסדר, ונשארת עם הראשונה שבה היא נמצאת. מחזיר מספר."""
    W0o, _ = view(docx0, slug, m, None)
    W0f, _ = view(docx1, slug, m, None)
    so = [(p.get('daf'), _unit_sig(u)) for p in W0o for u in p.get('units') or []]
    sf = [(p.get('daf'), _unit_sig(u)) for p in W0f for u in p.get('units') or []]
    import collections, daf_check as DC
    by = collections.defaultdict(collections.Counter)
    sm = difflib.SequenceMatcher(None, [x[1] for x in so], [x[1] for x in sf], autojunk=False)
    for blk in sm.get_matching_blocks():
        for j in range(blk.size):
            ko = DC.dk(so[blk.a + j][0] or '')
            if ko is not None:
                by[ko][sf[blk.b + j][0]] += 1
    def cands(d):
        k = DC.dk(d or '')
        if k is None:
            return []
        out = []
        for kk in (k, k + 1, k - 1, k + 2, k - 2):
            for lab, _n in by.get(kk, collections.Counter()).most_common():
                if lab and lab not in out and lab != d:
                    out.append(lab)
        return out
    _, a0 = view(docx0, slug, m, raw0 or raw)
    _, a1 = view(docx1, slug, m, raw)
    b0, b1 = set(a0.get('b') or []), set(a1.get('b') or [])
    todo = [e for e in raw['edits'] if e.get('t') in b0 and e.get('t') not in b1 and not e.get('del')]
    if not todo:
        return 0
    log('%s: %d עריכות שנמצאות בדף לא נמצאות אחרי תיקוני ציוני הדף - מעבירים אותן לתווית החדשה' % (m, len(todo)))
    orig = {id(e): e.get('daf') for e in todo}
    fixed = 0
    for r in range(6):
        live = []
        for e in todo:
            c = cands(orig[id(e)])
            if r < len(c):
                e['daf'] = c[r]; live.append(e)
        if not live:
            break
        _, ar = view(docx1, slug, m, raw)
        br = set(ar.get('b') or [])
        nxt = []
        for e in todo:
            if e.get('t') in br:
                if e.get('daf') != orig[id(e)]:
                    e['daf0'] = orig[id(e)]
                fixed += 1
            else:
                e['daf'] = orig[id(e)]; nxt.append(e)
        todo = nxt
        if not todo:
            break
    for e in todo:
        e['daf'] = orig[id(e)]
    log('%s: %d עריכות עברו לתווית החדשה, %d לא נמצאו גם כך (יישארו בשכבה, מסומנות)' % (m, fixed, len(todo)))
    return fixed



def apply_daffix(slug, m, work, rdoc, rec, log=print):
    """פרומפט 92: תיקוני ציוני הדף (data/daf-fix, tools/daf_fix.py) על הספר שבסוף הקיפול, אחרי שהעריכות כבר בו.
    ציון דף שנוסף מזיז את מספרי היחידות שאחריו, ולכן העריכות שנשארות בשכבה (rdoc) עוברות למפתח החדש של אותה
    יחידה (מפתח קפוא, כמו בעמודים שחזרו), ואחר כך לתווית העמוד החדשה כשצריך (relabel_after_daffix).
    מחזיר (הספר, העריכות שנשארות, [(ישנה, חדשה)] להעלאה לשרת במפתח החדש)."""
    import daf_fix as DFX
    edits = list((rdoc or {}).get('edits') or [])
    fx = os.path.join(C.WORK, 'daffix-' + slug + '.docx')
    try:
        dfix, dskip = DFX.apply(slug, work, fx, log=log)
    except Exception as e:
        log('%s: תיקוני ציוני הדף לא הוחלו - %s' % (m, str(e)[:200]))
        return work, edits, []
    for o_, w_ in dskip:
        log('%s: תיקון ציון דף %s %s לא הוחל - %s' % (m, o_.get('op'), o_.get('daf'), w_))
    rec['_art']['dfix'] = (dfix, dskip)
    if dfix or dskip:
        rec['daf_fix'] = {'applied': dfix, 'skipped': len(dskip)}
    if not dfix:
        return work, edits, []
    log('%s: %d תיקוני ציוני דף הוחלו על הספר' % (m, dfix))
    rek = []
    if edits:
        W0o, _ = view(work, slug, m, None)
        W0f, _ = view(fx, slug, m, None)
        uo = [(u.get('id'), _unit_sig(u)) for p in W0o for u in p.get('units') or []]
        uf = [(u.get('id'), _unit_sig(u)) for p in W0f for u in p.get('units') or []]
        idmap = {}
        sm = difflib.SequenceMatcher(None, [x[1] for x in uo], [x[1] for x in uf], autojunk=False)
        for blk in sm.get_matching_blocks():
            for j in range(blk.size):
                a_, b_ = uo[blk.a + j][0], uf[blk.b + j][0]
                if a_ is not None and b_ is not None:
                    idmap[str(a_)] = str(b_)
        out = []
        for e in edits:
            mm = re.match(r'^u(\d+)(\..*)$', e.get('k') or '')
            if mm and idmap.get(mm.group(1)) and idmap[mm.group(1)] != mm.group(1):
                suf = mm.group(2) if '~' in mm.group(2) else '%s~%s' % (mm.group(2), e.get('t'))
                ne = dict(e, k='u' + idmap[mm.group(1)] + suf)
                out.append(ne); rek.append((e, ne))
            else:
                out.append(e)
        if rek:
            log('%s: %d עריכות שבשכבה עברו למספר היחידה החדש אחרי תיקוני הדף' % (m, len(rek)))
        try:
            n = relabel_after_daffix(slug, m, work, fx, dict(rdoc, edits=out), log=log, raw0=dict(rdoc, edits=edits))
            if n: rec['daf_relabel'] = n
        except Exception as e_:
            log('%s: העברת העריכות לתוויות החדשות נכשלה - %s' % (m, str(e_)[:200]))
        edits = out
    dst = os.path.join(C.WORK, 'fold-daffix-' + slug + '.docx')
    shutil.copyfile(fx, dst)
    return dst, edits, rek


def fold_one(slug, dry=False, log=print, srv=None, docx=None, efilter=None, tag='', ktrans=None, xb=None):
    import time
    t0 = time.time()
    PAD['on'] = False
    m = C.masechet_of_slug(slug)
    set_slug_styles(slug)
    pin = None
    if docx is None:
        pin = pin_of(slug, m)
        docx = pin[1] if pin else C.docx_of(m)
    if srv is None:
        srv = live_doc(slug)
    # פרומפט 91 (24.11.2026): תיקוני ציוני הדף (data/daf-fix/<מסכת>.json, tools/daf_fix.py) נכנסים לספר כאן, בקיפול
    # בלבד. הם מוחלים על עותק לפני הקיפול, וכל הקיפול נעשה עליו: מה שהמנהל רואה (A) ומה שבספר (W0) נמדדים שניהם
    # על הספר המתוקן, ולכן מספר העמודים תואם. עריכות השכבה מאותרות בטקסט בטווח של עמוד אחד לכל צד, ולכן ציון
    # שזז בעמוד אחד אינו מנתק אותן.
    # פרומפט 92: תיקוני הדף מוחלים בסוף הקיפול (apply_daffix), על הספר שכבר נושא את העריכות. כשהוחלו בתחילה (פרומפט
    # 91), העריכות אותרו על ספר שתוויות העמודים שלו כבר זזו, ובשבת 58 עריכות שמיכאל רואה בדף לא נמצאו ונעלמו.
    docx0, dfix, dskip = docx, 0, []
    rep, doc, gone, raw = C.layer(slug, m, srv)
    raw, absorbed = pin_adjust(slug, docx, raw, log=log)
    if ktrans is not None:
        # פרומפט 110: חלק של מסכת מכמה קבצים - מפתחות היחידות עוברים למספור הקובץ הזמני (אחרי שהשכבה הורכבה
        # במפתחות המקוריים, כדי שהארכיון וה-rekey יושוו כמו תמיד)
        raw = dict(raw, edits=[ktrans(e) for e in raw['edits']])
    outside = []
    if efilter is not None:
        outside = [e for e in raw['edits'] if not efilter(e)]
        raw = dict(raw, edits=[e for e in raw['edits'] if efilter(e)])
    rec = {'when': now_iso(), 'slug': slug, 'file': os.path.basename(docx) + tag, 'layer': len(raw['edits'])}
    rec['_art'] = {'rep': rep, 'raw': raw, 'absorbed': absorbed, 'outside': outside, 'pin': pin, 'docx': docx0, 'm': m,
                   'dfix': (0, [])}
    if absorbed: rec['absorbed'] = len(absorbed)
    if not raw['edits']:
        log('%s: השכבה ריקה, אין מה לקפל' % m)
        rec['result'] = 'ריק'
        wk, dfix = docx, 0
        if efilter is None:
            wk, _e, _r = apply_daffix(slug, m, docx, None, rec, log)
            dfix = rec['_art']['dfix'][0]
        if pin or absorbed or dfix:
            # אין מה לקפל, אבל הצילום המוצמד נעשה לספר (וההצמדה יורדת), והנקלטות יוצאות מן השכבה
            rec['_art'].update(work=wk, remain=[], retired=list(absorbed), lost=[], rekeyed=[])
            rec['result'] = 'עבר'
            if not dry:
                save_one(slug, rec)
        return rec
    A, ast = view(docx, slug, m, raw)
    raw_full, xret = raw, []
    if xb:
        # פרומפט 110: חלק של מסכת מכמה קבצים. הבנייה מדלגת על עריכה שנראית "הד" לפי ההיסטוריה של כל המסכת
        # (build_site._echo), והדפדפן מדלג עליה גם הוא (רשימת b). בקובץ הזמני ההיסטוריה היא של החלק בלבד, ולכן
        # עריכה כזאת הוחלה כאן ונכנסה לספר, אף שהמנהל אינו רואה אותה (סנהדרין עב., 1.12.2026: "רבא" -> "רבא:").
        # xb - העריכות שהמסכת השלמה מדלגת עליהן. מה שהחלק לבדו היה מחיל מהן אינו מוחל כאן, ויוצא מן השכבה כמו כל
        # עריכה שכבר "בוורד" (לארכיון, לא נמחקת), כדי שמה שהמנהל רואה לא ישתנה אחרי הקיפול.
        # מוחלת כאן = ברשימת b ונשארת בקובץ התיקונים (keep). "כבר בוורד" / הד = ב-b ויוצאת מן הקובץ.
        app_loc = set(ast.get('b') or []) & {e.get('t') for e in ast.get('keep') or []}
        xret = [e for e in raw['edits'] if e.get('t') in xb and e.get('t') in app_loc and not e.get('del')]
        if xret:
            log('%s: %d עריכות שהמסכת השלמה מדלגת עליהן (הד) אינן מוחלות בחלק: %s'
                % (m, len(xret), ', '.join(sorted({str(e.get('daf')) for e in xret})[:12])))
            xt = {e.get('t') for e in xret}
            raw = dict(raw, edits=[e for e in raw['edits'] if e.get('t') not in xt])
            A, ast = view(docx, slug, m, raw)
            rec['xret'] = len(xret)
    W0, _ = view(docx, slug, m, None)
    b0 = convert(docx)
    PAD['on'] = False
    mk = markers(b0)
    if len(A) == len(W0) == len(mk) + 1 and mk and W0[0].get('daf') != b0[mk[0]]['text'].strip():
        PAD['on'] = True
        mk = markers(b0)
        log('%s: לעמוד הראשון (%s) אין ציון דף בקובץ - מתחיל בראש הקובץ' % (m, W0[0].get('daf')))
    if len(A) != len(W0) or len(A) != len(mk):
        rec.update(result='נכשל', why='מספר העמודים שונה (מה שהמנהל רואה %d, הספר %d, ציוני דף %d)' % (len(A), len(W0), len(mk)))
        log('%s: %s' % (m, rec['why']))
        return rec
    # פרומפט 108: לא רק מספר העמודים - כל ציון דף בספר פותח בדיוק את העמוד שהבנייה פותחת. אי-התאמה כאן היא
    # הזזה אמיתית (סנכרון עמוד n היה נכתב על עמוד אחר), והמסכת נעצרת עם שם העמוד.
    ml = page_labels(b0, mk, W0, m)
    wl = [p.get('daf') for p in W0]
    if ml != wl:
        n = next(i for i in range(len(wl)) if ml[i] != wl[i])
        rec.update(result='נכשל', why='ציון הדף בספר אינו פותח את עמוד הבנייה (עמוד %d: בנייה %s, ספר %s)' % (n, wl[n], ml[n]))
        log('%s: %s' % (m, rec['why']))
        return rec
    changed = [n for n in range(len(A)) if not same_page(A[n], W0[n])]
    rec['changed_pages'] = len(changed)
    log('%s: שכבה %d עריכות, %d עמודים שונים מן הספר' % (m, len(raw['edits']), len(changed)))
    work = os.path.join(C.WORK, 'fold-' + slug + '.docx')
    shutil.copyfile(docx, work)
    DEBUG.update(A=A, W0=W0, work=work, raw=raw, ast=ast)
    failed_sync = []
    if DEBUG.get('work_in') and os.path.exists(DEBUG['work_in']):
        shutil.copyfile(DEBUG['work_in'], work); changed_sync = []
    else:
        changed_sync = changed

    once = names_once(slug)

    def sync_group(ns):
        """מסנכרן קבוצת עמודים בכתיבה אחת. סורבה - נחלקת לשניים, עד העמוד הבודד שסורב."""
        b = convert(work)
        dix = markers(b)
        ranges = []
        for n in ns:
            hi = dix[n + 1] if n + 1 < len(dix) else len(b)
            rs = first_page_ranges(A[n], W0[n], dix[n], hi) if n == 0 else [(dix[n] + 1, hi, items_of_page(A[n]))]
            end = marker_end(b, dix[n]) + 1
            rs = [(end if lo == dix[n] + 1 else lo, hi_, t) for lo, hi_, t in rs]
            ranges += [(lo, hi_, sync_target(t, b)) for lo, hi_, t in rs]
        try:
            WA.sync_to_target(work, m, ranges, log=lambda *a: None)
        except WA.Refused as e:
            if len(ns) == 1:
                failed_sync.append((ns[0], A[ns[0]]['daf'], str(e)[:160]))
                return
            h = len(ns) // 2
            sync_group(ns[:h]); sync_group(ns[h:])
    for k in range(0, len(changed_sync), 12):
        sync_group(changed_sync[k:k + 12])
    if failed_sync:
        log('%s: %d עמודים לא סונכרנו: %s' % (m, len(failed_sync), ', '.join(d for _, d, _ in failed_sync[:20])))
    if DEBUG.get('work_out'):
        shutil.copyfile(work, DEBUG['work_out'])
    reverted = set(n for n, _, _ in failed_sync)
    for _round in range(4):
        N, _ = view(work, slug, m, None)
        if len(N) != len(A):
            rec.update(result='נכשל', why='אחרי הסנכרון מספר העמודים השתנה (%d מול %d)' % (len(N), len(A)))
            log('%s: %s' % (m, rec['why']))
            return rec
        # גם תווית העמוד נשמרת: ציון דף שנמחק אינו ניכר בהשוואת התוכן
        bad = [n for n in range(len(A)) if n not in reverted
               and (not same_shown(A[n], N[n]) or (N[n].get('daf') or '') != (W0[n].get('daf') or ''))]
        DEBUG.setdefault('N', N)
        if DEBUG.get('stop_after_sync'):
            import pickle; shutil.copyfile(work, DEBUG['stop_after_sync'] + '.docx')
            pickle.dump({k: v for k, v in DEBUG.items() if k != 'stop_after_sync'}, open(DEBUG['stop_after_sync'] + '.pkl', 'wb'))
            raise SystemExit('נעצר לבדיקה')
        if not bad:
            break
        bad = sorted({j for n in bad for j in (n - 1, n, n + 1) if 0 <= j < len(A)} - reverted)
        log('%s: %d עמודים (עם שכניהם) אינם זהים אחרי הסנכרון וחוזרים: %s' % (m, len(bad), ', '.join(A[n]['daf'] for n in bad[:20])))
        revert_pages(docx, work, bad)
        reverted |= set(bad)
    else:
        rec.update(result='נכשל', why='עמודים שאינם מתייצבים אחרי ארבעה סבבים')
        return rec
    # השכבה שנשארת: העריכות שנעשו בעמודים שחזרו לנוסחם הקודם. עמוד שהשער מוצא שונה ממה שהמנהל רואה
    # חוזר גם הוא, יחד עם שכניו (העיגון בטקסט מחפש עמוד לכל צד), ושוב - עד שהשער עובר, או שישה סבבים.
    # (נבדק 16.11: החלת כל השכבה על הספר החדש מכפילה עריכות מבנה, ולכן לא.)
    for _outer in range(4):
        baked = set(ast.get('b') or [])
        lost = [e for e in raw['edits'] if e.get('t') not in baked and not e.get('del')]
        lost_t = {e.get('t') for e in lost}
        diff, remain = [], []
        for _round in range(9):
            rdaf = {A[n]['daf'] for n in reverted}
            remain0 = [e for e in raw['edits'] if e.get('daf') in rdaf and e.get('t') not in lost_t]
            # מספרי היחידות זזים בספר החדש. בעמודים שחזרו הנוסח זהה, ולכן היחידות מתאימות לפי מקומן בעמוד:
            # מפתח העריכה עובר למספר החדש, כדי שתמצא את מקומה בדיוק כמו קודם (ולא בחיפוש לפי טקסט).
            W1, _ = view(work, slug, m, None)
            idmap = {}
            for n in reverted:
                ua, ub = W0[n]['units'], W1[n]['units']
                if len(ua) == len(ub) and all(x.get('k') == y.get('k') for x, y in zip(ua, ub)):
                    for x, y in zip(ua, ub):
                        if x.get('id') is not None and y.get('id') is not None:
                            idmap[str(x['id'])] = str(y['id'])
                else:
                    log('%s: בעמוד %s שחזר היחידות אינן מתאימות (%d מול %d) - העריכות שבו נשארות במפתח הישן' % (m, A[n]['daf'], len(ua), len(ub)))
            remain, rekeyed = [], []
            for e in remain0:
                mm = re.match(r'^u(\d+)(\..*)$', e.get('k') or '')
                if mm and idmap.get(mm.group(1)) and idmap[mm.group(1)] != mm.group(1):
                    # פרומפט 86: המפתח החדש קפוא (~<זמן>). מספרי היחידות מתחלפים בכל קיפול, ומפתח חדש כמו u5000.2
                    # עלול להיות מפתח של פסקה אחרת שכבר בארכיון בזמן מאוחר יותר. אז השכבה (C.layer) השמיטה את העריכה
                    # בשקט, והמצבות מחקו אותה בשרת - עריכה מנותקת. מפתח קפוא ייחודי לעריכה, והאיתור בודק קודם את
                    # המפתח שלפני ה-~ (כמו בדפדפן), כך שהמקום המדויק נשמר.
                    suf = mm.group(2) if '~' in mm.group(2) else '%s~%s' % (mm.group(2), e.get('t'))
                    ne = dict(e, k='u' + idmap[mm.group(1)] + suf)
                    remain.append(ne); rekeyed.append((e, ne))
                else:
                    remain.append(e)
            # 22.12.2026: גם התלושות נשארות בשכבה, והאתר ייבנה מן הספר החדש יחד איתן. בנוסח החדש תלושה עלולה למצוא
            # פתאום את מקומה ולשנות את מה שהמנהל רואה (מגילה כח.). לכן הן בשער, ועמוד שהשתנה בגללן חוזר לנוסחו.
            V, _ = view(work, slug, m, dict(raw, edits=remain + lost))
            # חוץ מן העמודים שהמנהל אישר פעם אחת: שם מותר שתלושה תסמן שם, ושום דבר אחר
            gate_same = lambda n: same_shown(A[n], V[n]) or (A[n]['daf'] in once and names_only(A[n], V[n]))
            if len(V) != len(A):
                diff = ['מספר העמודים']; break
            badn = [n for n in range(len(A)) if not gate_same(n)]
            diff = [A[n]['daf'] for n in badn]
            if not badn:
                break
            newb = []
            # 18.11.2026: אם השכנים הקרובים כבר חזרו והעמוד עדיין שונה, מרחיבים לשכנים רחוקים יותר (עריכת מבנה
            # שנרשמה על עמוד סמוך). עד כאן נעצר כאן כל הקיפול בגלל עמוד אחד (ברכות ז:, 18.11)
            for rad in (0, 1, 2, 3):
                newb = sorted({j for n in badn for j in range(n - rad, n + rad + 1) if 0 <= j < len(A)} - reverted)
                if newb:
                    break
            log('%s: השער מצא %d עמודים שונים (%s)%s' % (m, len(badn), ', '.join(diff[:12]), ', חוזרים עם שכניהם' if newb else ''))
            if not newb:
                break
            revert_pages(docx, work, newb)
            reverted |= set(newb)
        rdaf = {A[n]['daf'] for n in reverted}
        gdiff = []
        if diff and len(V) == len(A):
            for n in [n for n in range(len(A)) if not gate_same(n)][:6]:
                a_, b_ = json.loads(page_sig(A[n])), json.loads(page_sig(V[n]))
                for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [json.dumps(x, ensure_ascii=False) for x in a_], [json.dumps(x, ensure_ascii=False) for x in b_], autojunk=False).get_opcodes():
                    if op != 'equal':
                        log('   %s %s | המנהל רואה: %s | הספר נותן: %s' % (A[n]['daf'], op, json.dumps(a_[i1:i2][:2], ensure_ascii=False)[:300], json.dumps(b_[j1:j2][:2], ensure_ascii=False)[:300]))
                        gdiff.append({'daf': A[n]['daf'], 'op': op, 'admin': a_[i1:i2][:3], 'book': b_[j1:j2][:3]})
                        break
        # הכרעת מיכאל 18.11.2026: עמוד שנשאר שונה אחרי שהוא ושכניו חזרו לנוסחם (הספר שם כמו אתמול, וההבדל בא
        # מהחלה חוזרת של השכבה) אינו עוצר את כל המסכת. עד 3 עמודים כאלה - מקפלים, והם נרשמים לעיונו
        # ב-data/fold/gate-diff/<מסכת>.json. מספר עמודים שונה, או עמוד שלא חזר - נכשל כמו קודם.
        badn_all = [n for n in range(len(A)) if len(V) == len(A) and not gate_same(n)]
        if diff and len(V) == len(A) and len(badn_all) <= 3 and all(n in reverted for n in badn_all):
            rec['gate_diff'] = diff[:]
            if not dry:
                gp = os.path.join(FOLD, 'gate-diff', slug + '.json')
                old = C.rjson(gp) or {'v': 1, 'slug': slug, 'masechet': m, 'items': []}
                for g in gdiff:
                    old['items'].append(dict(g, when=now_iso()))
                os.makedirs(os.path.dirname(gp), exist_ok=True)
                C.wjson(gp, old)
            log('%s: %d עמודים נשארו שונים (%s) - נרשמו לעיון, והקיפול ממשיך' % (m, len(diff), ', '.join(diff)))
            diff = []
        if diff:
            rec.update(result='נכשל', why='השער: %d עמודים שונים ממה שהמנהל רואה (%s)' % (len(diff), ', '.join(diff[:12])))
            log('%s: %s' % (m, rec['why']))
            return rec
        d0, d1 = C.adjacent_dups(docx), C.adjacent_dups(work)
        dnew = dup_pages_new(docx, work, A) if d1 > d0 else []
        if dnew:
            # 18.11.2026: העמודים שבהם נוספו כפולות חוזרים לנוסחם (עם שכניהם), והעריכות שבהם נשארות בשכבה.
            # עד כאן נכשל כל הקיפול של המסכת (שבת: 2 לפני, 5 אחרי), ואלפי עריכות נשארו בשכבה ונטענו בכל כניסה.
            newd = sorted({j for n in dnew for j in (n - 1, n, n + 1) if 0 <= j < len(A)} - reverted)
            if newd and _outer < 3:
                log('%s: פסקאות צמודות כפולות %d לפני, %d אחרי - חוזרים: %s' % (m, d0, d1, ', '.join(A[n]['daf'] for n in newd[:20])))
                revert_pages(docx, work, newd)
                reverted |= set(newd)
                continue
            rec.update(result='נכשל', why='פסקאות צמודות כפולות: %d לפני, %d אחרי' % (d0, d1))
            log('%s: %s' % (m, rec['why']))
            return rec
        break
    # פרומפט 92 (24.11.2026), הכרעה בשם מיכאל: עריכה תלושה לעולם אינה יוצאת מן השכבה. ב-24.11 בבוקר הקיפול
    # הוציא כך את המשנה השלמה שמיכאל כתב בנב. (הדפדפן החיל אותה, הבנייה לא איתרה אותה), והיא נמחקה בשרת במצבה.
    # מעכשיו היא נשארת בשכבה כפי שהיא (הדפדפן ממשיך להציגה כמו שמיכאל ראה), מסומנת tlusha, ונרשמת גם ב-tlushot
    # להתראת המנהל. היא אינה נכנסת לשער (אינה מוחלת בבנייה), ולכן אינה משנה את מה שהספר נותן.
    if efilter is None:
        # פרומפט 92: תיקוני ציוני הדף - עכשיו, על הספר שכבר נושא את העריכות. העריכות שנשארות מקבלות מפתח ותווית חדשים
        work, remain, rk_ = apply_daffix(slug, m, work, dict(raw, edits=remain), rec, log)
        nxt_ = {id(a_): b_ for a_, b_ in rk_}
        rekeyed = [(a_, nxt_.pop(id(b_), b_)) for a_, b_ in rekeyed] + [(a_, b_) for a_, b_ in rk_ if id(b_) in {id(x) for x in nxt_.values()}]
    else:
        # חלק של מסכת מכמה קבצים: רק מילוי ציון ריק, שאינו מזיז פסקאות ולכן אינו משנה שום מפתח
        import daf_fix as DFX
        fx = os.path.join(C.WORK, 'daffill-%s-%s.docx' % (slug, os.path.basename(work)[:40]))
        nf, _sk = DFX.apply(slug, work, fx, log=log, only=('fill',))
        if nf:
            work = fx
            rec['daf_fix'] = {'applied': nf, 'skipped': 0}
    lost_keep = []
    for e in lost:
        lost_keep.append(dict(e, tlusha=e.get('tlusha') or now_iso()))
    keep_k = {(C.ekey(e), e.get('t')) for e in remain} | {(C.ekey(e), e.get('t')) for e in lost}
    # עריכה שמפתחה הוחלף יוצאת במפתח הישן (מצבה), ונכתבת לשרת במפתח החדש (--tombstones)
    retired = [e for e in raw['edits'] if (C.ekey(e), e.get('t')) not in keep_k]
    rec['rekeyed'] = len(rekeyed)
    rec.update(result='עבר', reverted=sorted(rdaf), remain=len(remain), retired=len(retired), tlushot=len(lost),
               dups=[d0, d1], secs=int(time.time() - t0))
    log('%s: השער עבר. %d עמודים נכנסו לספר, %d חזרו, %d עריכות יצאו מן השכבה, %d נשארו, %d תלושות נשארות בשכבה ולעיון'
        % (m, len(changed) - len(reverted), len(reverted), len(retired), len(remain), len(lost)))
    retired = retired + list(absorbed) + xret
    rec['retired'] = len(retired)
    rec['_art'].update(work=work, remain=remain + lost_keep, retired=retired, lost=lost, rekeyed=rekeyed, raw=raw_full)
    if dry:
        rec['dry'] = True
        return rec
    if efilter is None:
        save_one(slug, rec)
    return rec


def save_one(slug, rec, write_book=True):
    """שמירת קיפול שעבר: הספר, השכבה שנשארה, הארכיון (למצבות), מפתחות חדשים ותלושות.
    write_book=False: הספר נכתב בידי הקורא (חלק של קובץ משותף או של כמה קבצים)."""
    a = rec['_art']
    m, docx, work, raw, rep = a['m'], a['docx'], a['work'], a['raw'], a['rep']
    remain, retired, lost, rekeyed = a['remain'], a['retired'], a['lost'], a['rekeyed']
    if write_book:
        dst = docx
        if a.get('pin'):
            # הצילום המוצמד (עם העריכות שנקלטו בו עכשיו) הוא הספר: הוא נכתב אל הקובץ הקנוני, וההצמדה יורדת.
            # הקובץ הקודם נשמר בהיסטוריה של המאגר.
            dst = os.path.join(HERE, 'input', 'docx', a['pin'][0])
            pp = os.path.join(WPIN, 'pins.json')
            pins = C.rjson(pp, {}) or {}
            pins.pop(a['pin'][0], None)
            C.wjson(pp, pins)
            rec['unpinned'] = a['pin'][0]
        if os.path.abspath(work) != os.path.abspath(dst):
            shutil.copyfile(work, dst)
    if write_book and a.get('dfix'):
        import daf_fix as DFX
        DFX.record(slug, a['dfix'][0], a['dfix'][1])
    remain = remain + list(a.get('outside') or [])
    C.wjson(os.path.join(C.EDITS, slug + '.json'),
            dict(rep, edits=sorted(remain, key=lambda e: e.get('t') or 0), when=now_iso()))
    ap = os.path.join(C.ARCH, slug + '.json')
    arch = C.rjson(ap) or {'v': 1, 'slug': slug, 'masechet': m, 'edits': []}
    arch['sty'] = raw.get('sty') or arch.get('sty')
    have = {(C.ekey(e), e.get('t')) for e in arch['edits']}
    for e in retired:
        if (C.ekey(e), e.get('t')) not in have:
            arch['edits'].append(dict(e, cw=now_iso(), fold=1))
    arch['edits'].sort(key=lambda e: e.get('t') or 0)
    C.wjson(ap, arch)
    if rekeyed:
        C.wjson(os.path.join(FOLD, 'rekey', slug + '.json'),
                {'v': 1, 'slug': slug, 'when': now_iso(), 'edits': [ne for _, ne in rekeyed], 'sty': raw.get('sty')})
    if lost:
        tp = os.path.join(FOLD, 'tlushot', slug + '.json')
        old = C.rjson(tp) or {'v': 1, 'slug': slug, 'masechet': m, 'edits': []}
        seen = {(C.ekey(e), e.get('t')) for e in old['edits']}
        for e in lost:
            if (C.ekey(e), e.get('t')) not in seen:
                old['edits'].append(dict(e, folded=now_iso()))
        C.wjson(tp, old)
    return rec


def whole_blocks(slug, m, specs, override):
    """הבלוקים של המסכת השלמה כמו בבנייה (build_all), מן הקבצים שבמאגר או מן הקבצים שב-override."""
    import build_all
    ddir = os.path.join(HERE, 'input', 'docx')
    pth = lambda f: override.get(f) or os.path.join(ddir, f)
    if 'cut' in specs[0]:
        sp = build_all.split_file(pth(specs[0]['file']), specs[0]['split'])
        return sp[specs[0]['cut']][1]
    T = tempfile.mkdtemp(prefix='lg-whole-', dir=C.WORK)
    for spec in specs:
        shutil.copyfile(pth(spec['file']), os.path.join(T, spec['file']))
    blocks, _ = build_all.merge_masechet(m, [spec['file'] for spec in specs], T)
    shutil.rmtree(T, ignore_errors=True)
    return blocks


_UK = re.compile(r'^u(\d+)(\..*)$')


def part_starts(slug, m, specs, override):
    """פרומפט 110: מספר היחידה (b['i']) שבו כל חלק מתחיל בבנייה המאוחדת. במסכת מכמה קבצים (סנהדרין)
    build_all.merge_masechet ממספר ברצף על פני הקבצים, ולכן תחילת חלק ב' היא מספר הבלוקים של החלקים שלפניו.
    קובץ משותף (cut) - כל מסכת נבנית מן החלק שלה לבדו, ומתחילה ב-0."""
    if 'cut' in specs[0]:
        return [0] * len(specs)
    out = []
    for k in range(len(specs)):
        out.append(len(whole_blocks(slug, m, specs[:k], override)) if k else 0)
    return out


def _shift_key(e, frm, to, lo, hi):
    """המפתח של העריכה (uNNNN.x) אם יחידתה בטווח [lo, hi) של מספור frm: עובר למספור to (to - frm נוסף).
    מחזיר את המפתח החדש, או None כשהעריכה אינה בטווח / אינה במפתח יחידה."""
    mm = _UK.match(e.get('k') or '')
    if not mm:
        return None
    n = int(mm.group(1))
    if not (lo <= n < hi):
        return None
    return 'u%d%s' % (n - frm + to, mm.group(2))


def _frozen(k, t):
    """פרומפט 86: מפתח שעבר נעשה קפוא (~<זמן>), כדי שלא יתנגש במפתח של פסקה אחרת בארכיון."""
    mm = _UK.match(k or '')
    if not mm or '~' in mm.group(2):
        return k
    return 'u%s%s~%s' % (mm.group(1), mm.group(2), t)


def fold_parts(slugs, parts, dry=False, log=print):
    """מסכת מכמה קבצים (סנהדרין) וקובץ אחד לכמה מסכתות (ע"ז והוריות). כל חלק מקופל לבדו: הטווח שלו
    בקובץ (בדיוק כמו בבנייה) נחתך לקובץ זמני, השכבה של החלק (לפי ציון הדף) מקופלת עליו באותו שער,
    והחלק שעבר חוזר אל הקובץ במקומו. מבנה הקבצים אינו משתנה. מחזיר רשימת רשומות לכל מסכת.

    פרומפט 110 (1.12.2026): מספרי היחידות (b['i'], מפתח העריכה uNNNN) רציפים על פני כל קובצי המסכת. בקובץ הזמני
    של חלק ב' הם מתחילים מ-0, ולכן מפתחות העריכות של חלק ב' לא התאימו ליחידות בקיפול החלק (אותרו רק בטקסט), וכשחלק
    א' שינה את מספר הבלוקים שלו, כל מפתחות חלק ב' שנשארו בשכבה הצביעו בבנייה המאוחדת על יחידה אחרת (סנהדרין,
    1.12.2026: 9 עמודים). עכשיו: (1) לפני קיפול חלק, מפתחות העריכות של יחידות החלק עוברים למספור של הקובץ הזמני;
    (2) אחרי ההדבקה, כל עריכה שנשארת (של חלק שעבר, או של חלק שלא קופל) עוברת למספור החדש של המסכת המאוחדת, במפתח
    קפוא (~<זמן>), נרשמת ב-rekeyed כדי שתעלה לשרת במפתח החדש לפני המצבות, ובדיקת המסכת השלמה רצה עליה.
    עריכה שעברה מפתח בקיפול החלק שלה ממופה פעם אחת בלבד (מן המספר המקומי החדש שלה)."""
    ddir = os.path.join(HERE, 'input', 'docx')
    byfile = {}
    for s in slugs:
        for spec in parts.get(s) or []:
            byfile.setdefault(spec['file'], []).append((s, spec))
    srvs, done, spliced = {}, {}, {}
    old_st = {}

    xbs = {}

    def skip_of(s):
        """העריכות שהבנייה של המסכת השלמה (לפני הקיפול, עם כל השכבה) מונה "כבר בוורד" ואינה מחילה, לפי זמן."""
        if s not in xbs:
            m_ = C.masechet_of_slug(s)
            _r, _d, _g, raw_ = C.layer(s, m_, srvs[s])
            _A, ast_ = view(None, s, m_, raw_, blocks=whole_blocks(s, m_, parts[s], {}))
            # מה שהבנייה השלמה מונה "כבר בוורד" (כולל הד): ב-b ואינו נשאר בקובץ התיקונים
            xbs[s] = set(ast_.get('b') or []) - {e.get('t') for e in ast_.get('keep') or []}
        return xbs[s]

    def starts_of(s):
        if s not in old_st:
            m_ = C.masechet_of_slug(s)
            st = part_starts(s, m_, parts[s], {})
            old_st[s] = (st, st[1:] + [len(whole_blocks(s, m_, parts[s], {}))])
        return old_st[s]

    for f, items in byfile.items():
        path = os.path.join(ddir, f)
        rngs = []
        for s, spec in items:
            try:
                plo, phi = part_ranges(path, spec)
            except Exception as e:
                done.setdefault(s, []).append({'when': now_iso(), 'slug': s, 'file': f, 'result': 'שגיאה', 'why': str(e)[:300]})
                continue
            rngs.append((plo, phi, s, spec))
        passed = []
        for plo, phi, s, spec in rngs:
            if s not in srvs:
                srvs[s] = live_doc(s)
            tmp = os.path.join(C.WORK, 'part-%s-%d.docx' % (s, plo))
            extract_part(path, plo, phi, tmp)
            m = C.masechet_of_slug(s)
            idx = parts[s].index(spec)
            st, en = starts_of(s)
            os_, oe_ = st[idx], en[idx]
            # (1) מפתחות היחידות של החלק - למספור הקובץ הזמני (בשכבה שהורכבה, ראו fold_one)
            rev = {}

            def ktrans(e, os_=os_, oe_=oe_, rev=rev):
                nk = _shift_key(e, os_, 0, os_, oe_) if os_ else None
                if nk is None:
                    return e
                ne = dict(e, k=nk); rev[(nk, e.get('t'))] = e
                return ne
            try:
                rec = fold_one(s, dry=True, log=log, srv=srvs[s], docx=tmp, ktrans=ktrans, xb=skip_of(s),
                               efilter=(lambda e, spec=spec, m=m: edit_in(e, spec, m)), tag=' [%d-%d]' % (plo, phi))
                if rev:
                    log('%s: חלק %d מתחיל ביחידה %d בבנייה המאוחדת - %d מפתחות עברו למספור החלק' % (m, idx + 1, os_, len(rev)))
            except Exception as e:
                import traceback; traceback.print_exc()
                rec = {'when': now_iso(), 'slug': s, 'file': f, 'result': 'שגיאה', 'why': str(e)[:300]}
            rec['range'] = [plo, phi]
            rec['_p110'] = {'idx': idx, 'rev': rev}
            done.setdefault(s, []).append(rec)
            if rec.get('result') == 'עבר' and rec.get('_art', {}).get('work'):
                passed.append((plo, phi, rec))
        if passed:
            cur = os.path.join(C.WORK, 'whole-' + re.sub(r'[^\w]', '_', f) + '.docx')
            shutil.copyfile(path, cur)
            for plo, phi, rec in sorted(passed, key=lambda x: -x[0]):
                splice_part(cur, plo, phi, rec['_art']['work'], cur)
            spliced[f] = (path, cur, passed)

    def untr(rev, e):
        return rev.get((e.get('k'), e.get('t')), e)

    # (2) המספור החדש של המסכת המאוחדת, ומיפוי כל מה שנשאר בשכבה אליו
    X = {}
    for s, recs in done.items():
        ok = [r for r in recs if r.get('result') == 'עבר' and r.get('_art', {}).get('work')]
        if not ok:
            continue
        m = ok[0]['_art']['m']
        files = sorted({spec['file'] for spec in parts[s]})
        ovr = {f: spliced[f][1] for f in files if f in spliced}
        st, en = starts_of(s)
        nst = part_starts(s, m, parts[s], ovr)
        rv0 = ok[0].get('_p110', {}).get('rev') or {}
        a0 = ok[0]['_art']
        allx = [untr(rv0, e) for e in list(a0['raw']['edits']) + list(a0['outside'])]
        remain, retired, lost, rekeyed, taken = [], [], [], [], set()
        for r in ok:
            a, p = r['_art'], r.get('_p110') or {}
            rev, idx = p.get('rev') or {}, p.get('idx', 0)
            taken |= {(C.ekey(untr(rev, e)), e.get('t')) for e in a['raw']['edits']}
            lost += [untr(rev, e) for e in a['lost']]
            retired += [untr(rev, e) for e in a['retired']]
            pair = {id(b_): a_ for a_, b_ in a['rekeyed']}
            for e in a['remain']:
                # גם תלושה עוברת עם החלק: מפתחה הישן מצביע עכשיו על יחידה אחרת, והבנייה מאתרת לפי המפתח קודם
                if id(e) in pair:
                    a_ = pair[id(e)]
                    o = untr(rev, a_)
                    # מפתח שעבר בקיפול החלק נגזר ממספור הקובץ הזמני. אם העריכה לא הועברה אליו (מפתחה מחוץ לחלק),
                    # המיפוי המקומי אינו שלה - נשארת במפתחה
                    trans = (a_.get('k'), a_.get('t')) in rev or not st[idx]
                    if not trans:
                        e = o
                else:
                    o = untr(rev, e)
                    trans = o is not e
                mm = _UK.match(e.get('k') or '') if trans else None
                nk = ('u%d%s' % (int(mm.group(1)) + nst[idx], mm.group(2))) if mm else e.get('k')
                if nk == o.get('k'):
                    remain.append(o)
                else:
                    ne = dict(e, k=_frozen(nk, e.get('t')))
                    remain.append(ne); rekeyed.append((o, ne))
        # עריכות של חלק שלא קופל: היחידות שלהן זזו אם חלק שלפניהן השתנה
        outside, shifted = [], 0
        for e in allx:
            if (C.ekey(e), e.get('t')) in taken:
                continue
            nk = None
            for k in range(len(st)):
                if nst[k] != st[k]:
                    nk = _shift_key(e, st[k], nst[k], st[k], en[k])
                    if nk is not None:
                        break
            if nk is None or e.get('del'):
                outside.append(e)
            else:
                ne = dict(e, k=_frozen(nk, e.get('t'))); outside.append(ne); rekeyed.append((e, ne)); shifted += 1
        have = {(C.ekey(e), e.get('t')) for e in retired}
        for o, _ne in rekeyed:
            if (C.ekey(o), o.get('t')) not in have:
                retired.append(o); have.add((C.ekey(o), o.get('t')))
        if st != nst:
            log('%s: תחילת החלקים בבנייה המאוחדת %s -> %s. %d עריכות שנשארות עברו למפתח החדש (מהן %d של חלק שלא קופל)'
                % (m, st, nst, len(rekeyed), shifted))
        X[s] = dict(allx=allx, remain=remain, retired=retired, lost=lost, rekeyed=rekeyed, outside=outside, ovr=ovr, files=files)

    # בדיקת המסכת השלמה, כמו שהאתר בונה אותה (איחוד הקבצים / חיתוך הקובץ המשותף): הספר החדש עם מה
    # שנשאר בשכבה זהה בכל עמוד לספר הקודם עם כל השכבה. נכשל - הקבצים של המסכת אינם נכתבים.
    bad_files = set()
    for s, x in X.items():
        ok = [r for r in done[s] if r.get('result') == 'עבר' and r.get('_art', {}).get('work')]
        a0 = ok[0]['_art']; m = a0['m']
        rem = x['remain'] + x['outside']
        A, _ = view(None, s, m, dict(a0['raw'], edits=sorted(x['allx'], key=lambda e: e.get('t') or 0)), blocks=whole_blocks(s, m, parts[s], {}))
        V, _ = view(None, s, m, dict(a0['raw'], edits=sorted(rem, key=lambda e: e.get('t') or 0)),
                    blocks=whole_blocks(s, m, parts[s], x['ovr']))
        diff = ['מספר העמודים'] if len(A) != len(V) else [A[n]['daf'] for n in range(len(A)) if not same_shown(A[n], V[n])]
        log('%s: בדיקת המסכת השלמה: %s' % (m, ('%d עמודים שונים (%s)' % (len(diff), ', '.join(diff[:12]))) if diff else 'זהה בכל %d העמודים' % len(A)))
        DEBUG.setdefault('whole', {})[s] = {'A': A, 'V': V, 'x': x}
        # פרומפט 112 (6.12.2026): הכרעת מיכאל מ-18.11 (CLAUDE.md סעיף ג) גם בבדיקת המסכת השלמה של מסכת מפוצלת.
        # עמוד שחזר לנוסחו בחלק שלו (הספר שם כמו אתמול, וכל עריכותיו נשארות בשכבה) ובכל זאת שונה - ההבדל בא
        # מהחלה חוזרת של השכבה (סנהדרין צג., 6.12: שתי שורות "אמר להו:" באותו עמוד, מפתחות ישנים, והאיתור לפי
        # הטקסט הכריע אחרת כשקבוצת העריכות שנשארו שונה). עד 3 עמודים כאלה אינם עוצרים, ונרשמים לעיונו
        # ב-data/fold/gate-diff. מספר עמודים שונה, יותר מ-3, או עמוד שלא חזר בחלק שלו - נכשל כמו קודם.
        rev_all = {d for r in ok for d in (r.get('reverted') or [])}
        if diff and len(A) == len(V) and len(diff) <= 3 and all(d in rev_all for d in diff):
            gdiff = []
            for n in [n for n in range(len(A)) if A[n]['daf'] in diff]:
                a_, b_ = json.loads(page_sig(A[n])), json.loads(page_sig(V[n]))
                for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [json.dumps(y, ensure_ascii=False) for y in a_], [json.dumps(y, ensure_ascii=False) for y in b_], autojunk=False).get_opcodes():
                    if op != 'equal':
                        log('   %s %s | המנהל רואה: %s | הספר נותן: %s' % (A[n]['daf'], op, json.dumps(a_[i1:i2][:2], ensure_ascii=False)[:300], json.dumps(b_[j1:j2][:2], ensure_ascii=False)[:300]))
                        gdiff.append({'daf': A[n]['daf'], 'op': op, 'admin': a_[i1:i2][:3], 'book': b_[j1:j2][:3], 'whole': True})
                        break
            for r in ok:
                r['whole_gate_diff'] = diff[:]
            if not dry:
                gp = os.path.join(FOLD, 'gate-diff', s + '.json')
                old = C.rjson(gp) or {'v': 1, 'slug': s, 'masechet': m, 'items': []}
                for g in gdiff:
                    old['items'].append(dict(g, when=now_iso()))
                os.makedirs(os.path.dirname(gp), exist_ok=True)
                C.wjson(gp, old)
            log('%s: בדיקת המסכת השלמה: %d עמודים שחזרו לנוסחם נשארו שונים (%s) - נרשמו לעיון, והקיפול ממשיך'
                % (m, len(diff), ', '.join(diff)))
            diff = []
        if diff:
            for r in ok:
                r['result'] = 'נכשל'; r['why'] = 'בדיקת המסכת השלמה: %s' % ', '.join(diff[:12])
            bad_files |= set(x['files'])
    if not dry:
        for f, (path, cur, passed) in spliced.items():
            if f not in bad_files:
                shutil.copyfile(cur, path)
    out = []
    for s, recs in done.items():
        ok = [r for r in recs if r.get('result') == 'עבר' and r.get('_art', {}).get('work')]
        bad = [r for r in recs if r not in ok]
        summ = {'when': now_iso(), 'slug': s, 'parts': [{k: v for k, v in r.items() if k not in ('_art', '_p110')} for r in recs]}
        summ['result'] = 'עבר' if ok and not bad else ('חלקי' if ok else (recs[0].get('result') or 'נכשל'))
        if ok:
            x = X[s]
            art = dict(ok[0]['_art'], work=None, remain=x['remain'], retired=x['retired'], lost=x['lost'],
                       rekeyed=x['rekeyed'], outside=x['outside'])
            summ.update(remain=len(art['remain']) + len(art['outside']), retired=len(art['retired']), tlushot=len(art['lost']),
                        rekeyed=len(art['rekeyed']))
            if not dry:
                save_one(s, {'_art': art}, write_book=False)
            else:
                summ['dry'] = True
        out.append(summ)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--tombstones', action='store_true')
    a = ap.parse_args()
    cfg = C.rjson(CFG, {}) or {}
    slugs = [s for s in (a.only.split(',') if a.only else cfg.get('slugs') or []) if s]
    if a.tombstones:
        bad = 0
        for s_ in slugs:
            rp = os.path.join(FOLD, 'rekey', s_ + '.json')
            rk = C.rjson(rp) or {}
            if rk.get('edits') and not rk.get('pushed'):
                try:
                    C.call('PUT', '/edits', {'slug': s_, 'edits': rk['edits'], 'sty': rk.get('sty')})
                    rk['pushed'] = now_iso(); C.wjson(rp, rk)
                    print('%s: %d עריכות נכתבו לשרת במפתח החדש' % (s_, len(rk['edits'])))
                except Exception as e:
                    print('%s: העריכות במפתח החדש לא נכתבו (%s). המצבות לא נכתבות' % (s_, e)); bad = 1
                    slugs = [x for x in slugs if x != s_]
        return C.tombstones(slugs) or bad
    bad = 0
    parts = cfg.get('parts') or {}
    for rec in fold_parts([s for s in slugs if s in parts], parts, dry=a.dry):
        if not a.dry:
            log_rec(rec)
        print(json.dumps(rec, ensure_ascii=False))
        if rec.get('result') not in ('עבר', 'ריק'):
            bad += 1
    for s in [s for s in slugs if s not in parts]:
        try:
            rec = fold_one(s, dry=a.dry)
        except Exception as e:
            import traceback; traceback.print_exc()
            rec = {'when': now_iso(), 'slug': s, 'result': 'שגיאה', 'why': str(e)[:300]}
        rec.pop('_art', None)
        if not a.dry:
            log_rec(rec)
        print(json.dumps(rec, ensure_ascii=False))
        if rec.get('result') in ('נכשל', 'שגיאה'):
            bad += 1
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
