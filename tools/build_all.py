"""build_all.py - ממיר כל קובץ וורד ב-input/docx לעמוד מסכת, בונה שער ומעתיק גופנים ל-site/"""
import os, sys, json, shutil, re, html, datetime, argparse, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docx2json import convert
from build_site import build
import perush_store as PS
import hagaha
import font_unicode
import style_spacing

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, 'input'); SITE = os.path.join(ROOT, 'site')
os.makedirs(os.path.join(SITE, 'fonts'), exist_ok=True)

SEDER = [('זרעים', ['ברכות']),
         ('מועד', ['שבת', 'עירובין', 'פסחים', 'שקלים', 'יומא', 'סוכה', 'ביצה', 'ראש השנה', 'תענית', 'מגילה', 'מועד קטן', 'חגיגה']),
         ('נשים', ['יבמות', 'כתובות', 'נדרים', 'נזיר', 'סוטה', 'גיטין', 'קידושין']),
         ('נזיקין', ['בבא קמא', 'בבא מציעא', 'בבא בתרא', 'סנהדרין', 'מכות', 'שבועות', 'עבודה זרה', 'הוריות']),
         ('קדשים', ['זבחים', 'מנחות', 'חולין', 'בכורות', 'ערכין', 'תמורה', 'כריתות', 'מעילה', 'תמיד']),
         ('טהרות', ['נדה'])]
ALL = [m for _, ms in SEDER for m in ms]
LATIN = ['berakhot','shabbat','eruvin','pesachim','shekalim','yoma','sukkah','beitzah','rosh-hashanah','taanit','megillah','moed-katan','chagigah',
         'yevamot','ketubot','nedarim','nazir','sotah','gittin','kiddushin','bava-kamma','bava-metzia','bava-batra','sanhedrin','makkot','shevuot','avodah-zarah','horayot',
         'zevachim','menachot','chullin','bekhorot','arakhin','temurah','keritot','meilah','tamid','niddah']
SLUG = dict(zip(ALL, LATIN))

# הגופנים שקובצי הוורד מבקשים, ושם הקובץ שהם מועתקים אליו באתר.
# ההתאמה נעשית לפי המפתח הארוך ביותר שנמצא בשם הקובץ, כדי ש"Franknatan" לא ייחשב "frank".
FONT_MAP = {'vilna-xb.otf': ['ExtraBold'], 'vilna-b.otf': ['Vilna-Bold', 'Vilna Bold'], 'vilna-m.ttf': ['Medium'],
            # וילנא לייט (11.10.2026): הערות השוליים של התוספות בהדפסה (שני טורים). נטען רק במצב הדפסה.
            'vilna-l.otf': ['Vilna-Light'],
            'vilna-r.otf': ['Vilna Regular', 'vilna-regular'], 'vilna-g.ttf': ['DBSVILNA'],
            'frank.ttf': ['frank.ttf', 'FrankRuehl'], 'franknatan.otf': ['Franknatan'], 'leukmey.otf': ['Leukmey'],
            # ההדגשה של פרנקריהל נעשית עד כה בידי הדפדפן, והיא קיצונית
            # ומכוערת. הגופן המודגש של PFT (ברישיון שבידי בעל הפרויקט)
            # בא במקומה. הוא גדול בהרבה ליחידת em, וגיליון הסגנונות
            # מקטין אותו ב-size-adjust לפי גובה האותיות שנמדד.
            # ‏PFT_Frank Regular אינו ממופה במתכוון: גוף הטקסט נשאר
            # פרנקריהל, שעליו כויל היחס הנעול של רוחב השורה.
            'frank-b.ttf': ['PFT_Frank Bold']}

GEM = {'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,'ל':30,'מ':40,
       'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400}


_NIK = re.compile('[\u0591-\u05c7]')


def _alert_norm(t):
    """פרומפט 86: נרמול להשוואת עריכה מול הדף - בלי ניקוד, nbsp, פיסוק, מקפים וגרשיים."""
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t or ''))
    t = _NIK.sub('', t).replace('\xa0', ' ').replace('\u200f', '').replace('\u200e', '')
    t = re.sub(r'[^\u05d0-\u05ea0-9a-zA-Z ]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def _site_text(slug):
    """כל הטקסט של המסכת כפי שנבנה (site/<slug>.data.js), מנורמל, כמחרוזת אחת. None - אין בנייה."""
    fp = os.path.join(SITE, slug + '.data.js')
    if not os.path.exists(fp):
        return None
    s = io.open(fp, encoding='utf-8').read()
    d, _ = json.JSONDecoder().raw_decode(s[s.index('{'):])
    out = []
    for p in d.get('pages') or []:
        for u in p.get('units') or []:
            for k in ('a', 'w', 'mbw'):
                if isinstance(u.get(k), str): out.append(_alert_norm(u[k]))
            for l in u.get('l') or []:
                if len(l) > 1: out.append(_alert_norm(l[1]))
    return ' ' + ' '.join(out) + ' '


def _fold_alerts(slug):
    """פרומפט 77: site/fold/<slug>.json - עריכות טקסט ידניות שלא הוחלו (data/fold/tlushot) וחסומות בשומר
    המשנה (data/fold/review). בלי שינויי מבנה, בלי עריכות של כלים (by), ובלי מה שסומן "טופל".
    פרומפט 86 (23.11.2026): רק מה שאבד באמת. לא מוצגת עריכה שהנוסח החדש שלה כבר נמצא בכל מקום במסכת
    (לא רק בחלון הדף - ציון הדף או המפתח מתחלפים בקיפול), אחרי נרמול ניקוד, nbsp ופיסוק; לא was==now
    (שינוי סגנון או רווח); לא קטע של שתי אותיות. שרשרת פיצול (פיצולים ועריכות במילישניות עוקבות באותו דף)
    מוצגת כפריט אחד: הנוסח שהיה = הפסקה המקורית, הנוסח החדש = השורות שלה זו אחר זו, כך שזוג was/now
    הוא תמיד של אותה שורה."""
    out = []
    txt = _site_text(slug)
    for kind, sub in (('t', 'tlushot'), ('mg', 'review')):
        fp = os.path.join(ROOT, 'data', 'fold', sub, slug + '.json')
        if not os.path.exists(fp):
            continue
        eds = json.load(io.open(fp, encoding='utf-8')).get('edits') or []
        # שרשראות: פיצול שמתחיל רצף, ואחריו (עד שתי שניות בין רשומה לרשומה, באותו דף) עוד פיצולים ועריכות
        chain_of, orig = {}, {}
        srt = sorted(eds, key=lambda e: e.get('t') or 0)
        cur = None
        for e in srt:
            if cur and e.get('daf') == cur[1] and (e.get('t') or 0) - cur[2] <= 2000:
                chain_of[(e.get('k'), e.get('t'))] = cur[0]; cur[2] = e.get('t') or 0
            elif e.get('op') == 'struct' and e.get('kind') == 'split' and len(e.get('texts') or []) == 1:
                cur = [e.get('t'), e.get('daf'), e.get('t') or 0]
                orig[e.get('t')] = e['texts'][0]
                chain_of[(e.get('k'), e.get('t'))] = e.get('t')
            else:
                cur = None
        groups, seen = {}, set()
        for e in srt:
            if e.get('op') == 'struct' or e.get('handled') or e.get('del') or not (e.get('now') or '').strip():
                continue
            if kind == 't' and e.get('by'):
                continue
            if (e.get('t'), e.get('now')) in seen:
                continue
            seen.add((e.get('t'), e.get('now')))
            n, w = _alert_norm(e.get('now')), _alert_norm(e.get('was'))
            if kind == 't':
                if n == w or len(n) < 6:
                    continue
                if txt is not None and (' ' + n + ' ') in txt:
                    continue
            c = chain_of.get((e.get('k'), e.get('t')))
            if kind == 't' and c is not None:
                g = groups.get(c)
                if g is None:
                    g = groups[c] = {x: e[x] for x in ('k', 't', 'daf', 'ctx', 'folded') if x in e}
                    g.update(was=orig.get(c) or e.get('was'), now=e.get('now'), src=kind, chain=1)
                    out.append(g)
                else:
                    g['now'] = g['now'] + '\n' + e.get('now')
                continue
            out.append({x: e[x] for x in ('k', 't', 'daf', 'was', 'now', 'ctx', 'folded', 'why') if x in e})
            out[-1]['src'] = kind
    out.sort(key=lambda x: -(x.get('t') or 0))
    p = os.path.join(SITE, 'fold', slug + '.json')
    if out:
        os.makedirs(os.path.join(SITE, 'fold'), exist_ok=True)
        io.open(p, 'w', encoding='utf-8').write(json.dumps({'v': 1, 'slug': slug, 'edits': out}, ensure_ascii=False))
    elif os.path.exists(p):
        os.remove(p)       # אין עוד מה להתריע: הקובץ הישן (מן המטמון של הבנייה הקודמת) אינו נשאר

def daf_key(d):
    """מפתח מספרי לציון דף: גימטריה כפול שתיים, ועוד אחד לעמוד ב. זהה לחישוב שב-build_site."""
    if not d: return None
    t = d.strip()
    amud = 1 if t.endswith(':') else 0
    t = t.rstrip('.:').replace('"', '').replace("'", '').replace('\u05f4', '').replace('\u05f3', '').strip()
    n = sum(GEM.get(c, 0) for c in t)
    return n * 2 + amud if n else None

# קיצורי מסכת כפי שהם מופיעים בשמות הקבצים
ABBR = {'בבא קמא': ["ב''ק", 'ב"ק', 'ב\u05f4ק'],
        'בבא מציעא': ["ב''מ", 'ב"מ', 'ב\u05f4מ'],
        'בבא בתרא': ["ב''ב", 'ב"ב', 'ב\u05f4ב'],
        'סנהדרין': ["סנה'", 'סנה\u05f3'],
        'עבודה זרה': ["ע''ז", 'ע"ז', 'ע\u05f4ז'],
        'ראש השנה': ["ר''ה", 'ר"ה', 'ר\u05f4ה'],
        'מועד קטן': ["מו''ק", 'מו"ק', 'מו\u05f4ק']}

# מסכת שנבנית משני קובצי מקור. לכל חלק: סימן זיהוי בשם הקובץ, ומאיזה מפתח דף עד איזה.
# סנהדרין: הקובץ הראשון מוגה עד סוף דף סח. (לפני פרק בן סורר), והשני נוטל משם ועד סוף המסכת.
MERGE = {'סנהדרין': [('עד בן סורר', None, 136),
                     ('עז.', 137, None)]}

# קובץ אחד הנושא שתי מסכתות. החיתוך נמדד ואינו מנוחש: הוא נעשה במקום היחיד
# שבו ציון הדף חוזר לתחילת המסכת. אם לא נמצאה נקודה כזאת, הקובץ נבנה כמסכת אחת.
SPLIT = {("ע''ז הוריות", 'ע"ז הוריות', 'ע״ז הוריות'): ['עבודה זרה', 'הוריות']}

def split_of(filename):
    """מחזיר את רשימת המסכתות שבקובץ, אם שמו מסמן קובץ שתי מסכתות."""
    for signs, ms in SPLIT.items():
        if any(k in filename for k in signs):
            return ms
    return None


def _pinned(fname):
    """הצמדה לצילום וורד תקין (data/word-pin/pins.json, 6.11.2026): כשקובץ הוורד החי שובש,
    המסכת נבנית מן הצילום התקין האחרון, ותיקוני האתר מוחלים עליו כרגיל."""
    try:
        pins = json.load(open(os.path.join(ROOT, 'data', 'word-pin', 'pins.json'), encoding='utf-8'))
    except Exception:
        return None
    rel = pins.get(fname)
    if not rel:
        return None
    pth = os.path.join(ROOT, rel)
    if not os.path.exists(pth):
        print('אזהרה: צילום הוורד המוצמד חסר:', rel)
        return None
    print('נבנה מצילום מוצמד:', fname, '<-', rel)
    return pth


def split_file(path, masechtot):
    """חותך קובץ שתי מסכתות במקום שבו ציון הדף חוזר לתחילת המסכת.
    מחזיר None אם מספר נקודות החיתוך אינו כמספר המסכתות פחות אחת."""
    blocks = convert(path)
    cuts, prev = [], None
    for b in blocks:
        k = daf_key(b['daf'])
        if k is None: continue
        if prev is not None and k <= 6 and prev - k > 20:
            cuts.append(b['i'])
        prev = k
    if len(cuts) != len(masechtot) - 1:
        return None
    bounds = [0] + cuts + [len(blocks)]
    return [(m, [dict(b, i=j) for j, b in enumerate(blocks[bounds[n]:bounds[n + 1]])])
            for n, m in enumerate(masechtot)]


def masechet_of(filename):
    name = filename.replace('.docx', '')
    hits = [m for m in sorted(ALL, key=len, reverse=True) if m in name]
    if hits:
        return hits[0]
    for m, keys in ABBR.items():
        if any(k in name for k in keys):
            return m
    return None

def merge_masechet(m, files, ddir):
    """מאחד כמה קובצי מקור למסכת אחת לפי טווחי הדפים שנקבעו ב-MERGE.
    בלי כלל איחוד אין ניחוש: נבנה הקובץ הגדול, והשאר מדווח בקול."""
    plan = MERGE.get(m)
    if not plan:
        big = max(files, key=lambda f: os.path.getsize(os.path.join(ddir, f)))
        print('אזהרה: יותר מקובץ אחד למסכת', m, 'ואין כלל איחוד. נבנה', big,
              '| לא נכללו:', ', '.join(f for f in files if f != big))
        return convert(os.path.join(ddir, big)), big
    out, used = [], []
    for sign, lo, hi in plan:
        match = [f for f in files if sign in f]
        if not match:
            print('אזהרה: כלל האיחוד של', m, 'מחפש', sign, 'ולא נמצא קובץ מתאים'); continue
        f = match[0]; used.append(f)
        blocks = convert(os.path.join(ddir, f))
        started, pending, last = False, [], None
        for b in blocks:
            k = daf_key(b['daf'])
            if k is not None: last = k
            k = k if k is not None else last   # ציון דף ריק יורש את מקומו, ואינו מפיל את מה שאחריו
            if k is None:
                keep = not out          # פתיח נלקח מן החלק הראשון בלבד
            else:
                keep = (lo is None or k >= lo) and (hi is None or k <= hi)
            if not keep:
                # 12.11.2026: גם "פתיחת פרק" (מספר ושם בפסקה אחת). בלעדיו נפלה כותרת
                # "פרק שמיני - בן סורר" שבראש חלקה השני של סנהדרין, והפרק כולו הוצג תחת "נגמר הדין"
                if b['style'] in ('פרק', 'פתיחת פרק'): pending = [b]
                elif b['style'] == 'פרק שם': pending.append(b)
                continue
            if not started:             # החזרת כותרת הפרק שנחתכה יחד עם הפתיח
                started = True
                for pb in pending: out.append(dict(pb, i=len(out)))
                pending = []
            out.append(dict(b, i=len(out)))
    for f in files:
        if f not in used:
            print('אזהרה: הקובץ', f, 'שייך למסכת', m, 'ואינו מכוסה בכלל האיחוד')
    return out, ' + '.join(used)

def main():
    # בנייה חלקית. בנייה מלאה של 26 מסכתות נמדדה ב-14 דקות, וזה זמן
    # שאי אפשר להמתין לו כשמתפרסם תיקון בודד מן האתר. עם --only נבנות
    # רק המסכתות שנמסרו, ושאר הרשומות לשער נקראות מ-status.json שכבר
    # יש באתר. אם אין שם, הבנייה החלקית עוצרת בקול: שער חסר מסכתות
    # גרוע מהמתנה.
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', action='append', default=[],
                    help='מזהה מסכת (slug) לבנייה. אפשר לחזור על הדגל')
    args = ap.parse_args()
    only = set()
    for v in args.only:
        only |= {x.strip() for x in v.split(',') if x.strip()}
    preconv = {}
    # fonts
    fdir = os.path.join(IN, 'fonts')
    # בבנייה חלקית אין טעם להטליא שוב את הגופנים: הם כבר באתר, והטלאה
    # חוזרת לקחה ארבעים שניות מתוך שבעים וחמש.
    if only and all(os.path.exists(os.path.join(SITE, 'fonts', t)) for t in FONT_MAP):
        fdir = None
    if fdir and os.path.isdir(fdir):
        for f in sorted(os.listdir(fdir)):
            if f.startswith('._'): continue
            best = None
            for target, keys in FONT_MAP.items():
                for k in keys:
                    if k.lower() in f.lower() and (best is None or len(k) > best[1]):
                        best = (target, len(k))
            if best:
                src = os.path.join(fdir, f); dst = os.path.join(SITE, 'fonts', best[0])
                # כל גופן נכנס דרך תיקון: (א) גופן עברי מן הדור הישן אינו
                # יודע יוניקוד ואותיותיו יושבות במשבצות לטיניות, ולכן
                # נוספת לו טבלת יוניקוד; (ב) רוחב פסיעה מופרך נחתך.
                # שני הדברים התגלו בסוכן סריקת התצוגה, ולא בעין.
                try:
                    note = font_unicode.repair(src, dst)
                    if note:
                        print('הגופן', best[0] + ':', note)
                except Exception as e:
                    print('אזהרה: תיקון הגופן', best[0], 'נכשל -', e)
                    shutil.copy(src, dst)
                # פרומפט 78 ט: גופן CFF נשמר ב-PDF של Chrome כ-Type 3, שבתי דפוס פוסלים. אותו גופן בקווי TrueType
                # (רוחב כל אות זהה, שבירת השורות לא משתנה) - tools/font_ttf.py
                try:
                    import font_ttf
                    if font_ttf.to_glyf(dst):
                        print('הגופן', best[0] + ': הומר לקווי TrueType (בלי Type 3 ב-PDF)')
                except Exception as e:
                    print('אזהרה: המרת הגופן', best[0], 'לקווי TrueType נכשלה -', e)
        absent = [t for t in FONT_MAP if not os.path.exists(os.path.join(SITE, 'fonts', t))]
        if absent: print('אזהרה: גופן חסר באתר:', ', '.join(absent))
    import font_woff2    # גרסת woff2 מקוצצת לכל גופן (גם בבנייה חלקית: הגופנים כבר באתר)
    font_woff2.run(os.path.join(SITE, 'fonts'), list(FONT_MAP))
    # masechtot
    built = {}
    if only:
        st = os.path.join(SITE, 'status.json')
        if not os.path.exists(st) or not os.path.exists(os.path.join(SITE, 'index.html')):
            raise SystemExit('עצירה: בנייה חלקית בלי אתר קיים. הרץ בנייה מלאה')
        built = json.load(open(st, encoding='utf-8')).get('built') or {}
        missing = [m for m in built if not os.path.exists(os.path.join(SITE, SLUG[m] + '.html'))]
        if missing:
            raise SystemExit('עצירה: חסרים דפים באתר הקיים (%s). הרץ בנייה מלאה'
                             % ', '.join(missing[:5]))
        for m in list(built):
            if SLUG.get(m) in only:
                built.pop(m)
    # בהרצה מקומית אפשר להצביע על תיקיית הדרייב עצמה, כדי לבנות מן
    # הקובץ החי בלי להמתין לשומר ובלי לגעת בעותק שבמאגר.
    ddir = os.environ.get('LG_DOCX') or os.path.join(IN, 'docx')
    # רשימת הקבצים שנמצאים כרגע בתיקיית הדרייב, כפי שרשם אותה fetch.py.
    # קובץ שהמנהל שינה את שמו נשאר כאן כגיבוי ואינו נמחק, אך אינו נבנה,
    # כדי שהאתר יבנה תמיד מן הקובץ החי ולא מעותק ישן שנושא שם שנעלם.
    live = None
    lp = os.path.join(IN, 'current-docx.json')
    if os.path.exists(lp) and not os.environ.get('LG_DOCX'):   # הרצה מקומית על תיקייה אחרת: אין רשימת שמות חיה
        names = json.load(open(lp, encoding='utf-8'))
        if len(names) >= 5: live = set(names)
    groups = {}
    for f in sorted(os.listdir(ddir)):
        if not f.endswith('.docx') or f.startswith('~$'): continue
        if live is not None and f not in live:
            print('אינו עוד בתיקיית הדרייב, לא נבנה:', f); continue
        sp = split_of(f)
        if sp:
            parts = split_file(os.path.join(ddir, f), sp)
            if parts:
                for m, blocks in parts:
                    preconv[m] = (blocks, f)
                continue
            print('אזהרה: הקובץ', f, 'אמור לשאת את', ' ועוד '.join(sp),
                  'ולא נמצאה בו נקודת חיתוך ברורה. נבנה כמסכת אחת')
        m = masechet_of(f)
        if not m:
            print('לא זוהתה מסכת:', f); continue
        groups.setdefault(m, []).append(f)
    for m in sorted(set(groups) | set(preconv), key=ALL.index):
        files = groups.get(m, [])
        if only and SLUG.get(m) not in only:
            continue
        try:
            if m in preconv:
                blocks, f = preconv[m]
            elif len(files) == 1:
                blocks = convert(_pinned(files[0]) or os.path.join(ddir, files[0])); f = files[0]
            else:
                blocks, f = merge_masechet(m, files, ddir)
            jp = os.path.join(SITE, SLUG[m] + '.json')
            json.dump(blocks, open(jp, 'w', encoding='utf-8'), ensure_ascii=False)
            # פרומפט 51: הספר עצמו (הוורד הקנוני) לאתר, כתבנית לכפתור "הורד וורד" (סגנונות, הגדרות, גופנים)
            try:
                if m not in preconv and len(files) == 1:
                    os.makedirs(os.path.join(SITE, 'word'), exist_ok=True)
                    shutil.copyfile(_pinned(files[0]) or os.path.join(ddir, files[0]), os.path.join(SITE, 'word', SLUG[m] + '.docx'))
            except Exception as _e:
                print('   אזהרה: הספר לא הועתק לאתר -', _e)
            # פרומפט 77 (22.11.2026): עריכות של המנהל שלא נקלטו (תלושות מן הקיפול, וחסומות בשומר המשנה) - לאתר,
            # כדי שיופיעו לו מיד כהתראה בדף ("העריכה שלך בדף X לא נקלטה - החל/בטל"), ולא ייעלמו בשקט.
            try:
                _fold_alerts(SLUG[m])
            except Exception as _e:
                print('   אזהרה: התראת התלושות לא נכתבה -', _e)
            # פרומפט 80 ד: מילון ראשי התיבות של המסכת (tools/abbr_build.py) - לעמוד "מפתח ראשי תיבות" בהדפסה (ולנגיעה באתר, פרומפט 81)
            try:
                _ab = os.path.join(ROOT, 'data', 'abbr', SLUG[m] + '.json')
                if os.path.exists(_ab):
                    os.makedirs(os.path.join(SITE, 'abbr'), exist_ok=True)
                    _abd = json.load(io.open(_ab, encoding='utf-8'))
                    io.open(os.path.join(SITE, 'abbr', SLUG[m] + '.json'), 'w', encoding='utf-8').write(
                        json.dumps({'abbr': _abd.get('abbr') or {}, 'at': _abd.get('at') or {}}, ensure_ascii=False, separators=(',', ':')))
            except Exception as _e:
                print('   אזהרה: מילון ראשי התיבות לא הועתק -', _e)
            # מסך הגהה נבנה רק למסכת שיש לה קובץ ממצאים ידני. בלעדיו אין
            # למגיה מה לעשות שם, והגלאים לבדם רק היו מציפים אותו.
            cur = os.path.join(ROOT, 'data', 'hagaha-' + SLUG[m] + '.json')
            has_hagaha = os.path.exists(cur)
            # הגמרא המנוקדת נמשכת ביד ב-fetch_sources ונשמרת במאגר.
            # השומר רק מעתיק אותה לאתר, ואינו פונה לספריא בכל בנייה.
            sp = os.path.join(ROOT, 'data', 'sources', SLUG[m] + '.json')
            sources = None
            if os.path.exists(sp):
                sources = json.load(open(sp, encoding='utf-8'))
                os.makedirs(os.path.join(SITE, 'sources'), exist_ok=True)
                # פירוש הגמרא (פרומפט 17) נמשך מן המחסן הפרטי לזיכרון הבנייה בלבד: מספור קטעי המשנה
                # נגזר ממנו. קובץ האתר הוא הקובץ הנקי שבמאגר, אלא אם המתג commentary_public דולק.
                PS.attach(sources, SLUG[m])
                if PS.commentary_public():
                    json.dump(sources, open(os.path.join(SITE, 'sources', SLUG[m] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
                else:
                    shutil.copy(sp, os.path.join(SITE, 'sources', SLUG[m] + '.json'))
            # המרווחים האנכיים שבדף נגזרים מ-w:spacing שבסגנונות הקובץ
            # הזה, ולא ממספרים שנבחרו לעין. קובץ מאוחד: המרווחים נלקחים
            # מן החלק הראשון, שהוא הגדול.
            spacing = {}
            try:
                src_doc = os.path.join(ddir, f.split(' + ')[0])
                if os.path.exists(src_doc):
                    spacing, _ = style_spacing.read(src_doc)
            except Exception as e:
                print('   אזהרה: המרווחים לא נגזרו מן הוורד של', m, '-', e)
            r = build(jp, os.path.join(SITE, SLUG[m] + '.html'), m, hagaha=has_hagaha,
                      sources=sources, spacing=spacing)
            # פרומפט 86: ההתראה נכתבת שוב אחרי הבנייה, מול הדף שנבנה עכשיו (כל המסכת)
            try:
                _fold_alerts(SLUG[m])
            except Exception as _e:
                print('   אזהרה: התראת התלושות לא נכתבה -', _e)
            if has_hagaha:
                h = hagaha.build(blocks, os.path.join(SITE, SLUG[m] + '-hagaha.html'), m, SLUG[m], cur, f)
                print('   מסך הגהה:', h['findings'], 'ממצאים,', h['severe'], 'טעונים תיקון')
            os.remove(jp)
            built[m] = {'file': f, 'pages': r['pages'], 'toc': r['toc'], 'qa': len(r['qa']),
                        'meta': r.get('meta'),
                        'hagaha': has_hagaha, 'heavy': r.get('heavy', []),
                        'hatz': r.get('hatz'), 'joined': r.get('joined')}
            if r.get('heavy'):
                print('   טעון תשומת לב:', '; '.join(r['heavy'][:6]))
            print('נבנה', m, r['pages'], 'עמודים', len(r['qa']), 'חריגות')
        except Exception as e:
            print('נכשל', m, repr(e))
    # index
    now = datetime.datetime.now().strftime('%d.%m.%Y %H:%M')
    now_ts = int(datetime.datetime.now().timestamp() * 1000)   # התצוגה: תאריך עברי (hdate.js)
    rows = ''
    for seder, ms in SEDER:
        cells = ''
        for m in ms:
            if m in built:
                b = built[m]
                extra = f'<a class="hg" href="{SLUG[m]}-hagaha.html">הגהה</a>' if b.get('hagaha') else ''
                red = ' warn' if b.get('heavy') else ''
                tip = (' title="' + html.escape('סגנון שאינו ממופה ומופיע הרבה: '
                       + '; '.join(b['heavy'][:5])) + '"') if b.get('heavy') else ''
                body = (f'<a class="m on{red}" href="{SLUG[m]}.html"{tip}><b>{m}</b><small>{b["pages"]} עמודים · '
                        f'{b["toc"]} נושאים{" · " + str(b["qa"]) + " לבקרה" if b["qa"] else ""}</small></a>')
                cells += body + extra if not extra else f'<div class="mw">{body}{extra}</div>'
            else:
                cells += f'<span class="m"><b>{m}</b><small>בעריכה</small></span>'
        rows += f'<section><h2>סדר {seder}</h2><div class="grid">{cells}</div></section>'
    GOLD = ''
    idx = f'''<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>לאוקמי גירסא · קיצור התלמוד הבבלי</title>
<link rel="stylesheet" href="ui.css">
<style>@font-face{{font-family:'Vilna';src:url(fonts/vilna-xb.woff2) format('woff2'),url(fonts/vilna-xb.otf);font-weight:900}}@font-face{{font-family:'Frank';src:url(fonts/frank.woff2) format('woff2'),url(fonts/frank.ttf)}}@font-face{{font-family:'Leukmey';src:url(fonts/leukmey.woff2) format('woff2'),url(fonts/leukmey.otf)}}
body{{margin:0;background:var(--velvet-bg);background-color:#0b1c2a;color:#f3ead0;font-family:var(--ui);min-height:100vh}} html{{background:#0b1c2a}}
header{{background:transparent;border-bottom:1px solid #8f6a1e;padding:26px 20px 22px;text-align:center}} header img{{height:64px;width:auto;display:block;margin:0 auto 6px}} header h1{{font-family:'LGVilnaXB','Vilna',serif;font-weight:400;font-size:46px;margin:0;letter-spacing:.02em}} header p{{margin:8px 0 0;color:#e9c35a;font-size:18px}}
#dy{{display:inline-block;margin-top:14px;padding:9px 22px;font-size:18px}}
.m.now{{box-shadow:inset 0 0 0 2px #e9c35a,0 0 14px rgba(233,195,90,.3)}} .now-tag{{display:block;color:#f9e08a;font-size:14px;font-weight:700;margin-bottom:2px}}
#nowrow{{margin:18px 0 0}} #nowrow .grid{{grid-template-columns:minmax(180px,260px)}}
main{{max-width:980px;margin:0 auto;padding:18px 16px 60px}} h2{{font-weight:500;font-size:20px;color:#e9c35a;border-bottom:1px solid #8f6a1e;margin:26px 0 10px;padding-bottom:4px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}}
.m{{display:block;position:relative;background:transparent;border-radius:5px;padding:12px 14px;text-decoration:none;color:#c7bc9c;border:1px dashed rgba(209,162,58,.5)}} .m b{{color:#8d8569}} .m.on{{background:linear-gradient(180deg,#183d5c,#0f263b 70%);color:#f5edd6;border:0;box-shadow:inset 0 0 0 1px #8f6a1e,inset 0 0 0 4px #0f263b,inset 0 0 0 5px rgba(209,162,58,.55),0 4px 10px rgba(0,0,0,.35);transition:transform .2s,box-shadow .2s}} .m.on b{{font-family:'LGVilnaXB','Vilna',serif;font-weight:400;font-size:23px;background:var(--foil);-webkit-background-clip:text;background-clip:text;color:transparent;filter:var(--foil-glow)}} .m.on:hover{{transform:translateY(-3px);box-shadow:inset 0 0 0 1px #e9c35a,inset 0 0 0 4px #0f263b,inset 0 0 0 5px #e9c35a,0 10px 20px rgba(0,0,0,.4),0 0 18px rgba(233,195,90,.18)}}
.m b{{display:block;font-size:20px;font-weight:700}} .m small{{font-size:15px;color:#9a9275}} .m.on small{{color:#c7bc9c}}
.mw{{position:relative}} .mw .m{{padding-bottom:26px}}
.m.warn{{border-color:#a83c2f;box-shadow:inset 3px 0 0 #a83c2f}} .m.warn small{{color:#f0a39a}}
.hg{{position:absolute;bottom:7px;right:14px;font-size:15px;background:var(--foil);color:#2a1c04;border-radius:4px;padding:1px 9px;text-decoration:none;font-weight:700}}
.hg:hover{{filter:brightness(1.1)}}
body{{display:flex;flex-direction:column}} main{{flex:1 0 auto;width:100%;box-sizing:border-box}} footer{{margin-top:auto}} h2{{font-family:'LGVilnaXB','Vilna',serif!important;font-weight:400!important;background:var(--foil);-webkit-background-clip:text;background-clip:text;color:transparent!important;filter:var(--foil-glow)}}
footer{{text-align:center;color:#c9bd98;font-size:15px;padding:20px;border-top:1px solid #8f6a1e}} footer a{{color:#e9c35a}}
{GOLD}</style></head><body>
<header><img src="brand/shaar-v2/shaar-zohar-96.webp" alt=""><h1 class="foil">לאוקמי גירסא</h1><p>קיצור התלמוד הבבלי</p><button id="dy" class="btn primary" type="button" style="display:none">הדף היומי</button></header>
<main>{rows}</main><script src="hdate.js"></script><script src="daf-yomi.js"></script><script>
(function(){{var BUILT={json.dumps([SLUG[m] for m in built])};var b=document.getElementById('dy');if(!window.LGDaf)return;var t=LGDaf.today();if(!t)return;
b.style.display='';
b.onclick=function(){{if(BUILT.indexOf(t.slug)>-1)location.href=t.slug+'.html#daf='+encodeURIComponent(t.daf);else alert('מסכת '+t.name+' עדיין אינה באתר')}};
var a=document.querySelector('a.m[href="'+t.slug+'.html"]');
if(a){{a.classList.add('now');var tag=document.createElement('span');tag.className='now-tag';tag.textContent='נלמדת עכשיו בדף היומי: '+t.daf;a.insertBefore(tag,a.firstChild);
 var row=document.createElement('section');row.id='nowrow';var h=document.createElement('h2');h.textContent='נלמדת עכשיו בדף היומי';var g=document.createElement('div');g.className='grid';
 var c=a.cloneNode(true);c.classList.remove('now');c.querySelector('.now-tag').textContent='הדף היום: '+t.daf;g.appendChild(c);row.appendChild(h);row.appendChild(g);var m=document.querySelector('main');m.insertBefore(row,m.firstChild)}}
}})();
</script><footer>עודכן <span id="upd" data-ts="{now_ts}"></span> · האתר נבנה אוטומטית מקובצי הוורד · <a href="mekorot.html" style="color:inherit">מקורות</a> · <a href="privacy.html" style="color:inherit">פרטיות</a><br>אתרים נוספים של המכון: <a href="https://nach.leokmei.com/" target="_blank" rel="noopener">נ״ך המפורש - פירוש משולב על כל הנ״ך</a> · <a href="https://xn--8dbacdxfna0hp.com/" target="_blank" rel="noopener">ממלכת הזוהר</a></footer><script>(function(){{var u=document.getElementById('upd');if(u&&window.HD)u.textContent=HD.dateTime(+u.getAttribute('data-ts'))}})()</script></body></html>'''
    # הלוח הישן (כל המסכתות, הגהה ובקרה) עבר ל-masechtot.html. השער החדש
    # (index.html) הוא דף הבית של מערכת הלומד.
    idx = idx.replace('<footer>', '<footer><a href="index.html" style="color:inherit">לדף הבית</a> · ', 1)
    open(os.path.join(SITE, 'masechtot.html'), 'w', encoding='utf-8').write(idx)
    shutil.copy(os.path.join(ROOT, 'tools', 'daf_yomi.js'), os.path.join(SITE, 'daf-yomi.js'))
    shutil.copy(os.path.join(ROOT, 'tools', 'hdate.js'), os.path.join(SITE, 'hdate.js'))
    # מנוע ההדפסה ל-PDF: פרופילי העמוד וספריית ה-QR (נטענים רק בהדפסה)
    _pp = os.path.join(SITE, 'print-profiles')
    os.makedirs(_pp, exist_ok=True)
    for _f in os.listdir(os.path.join(ROOT, 'tools', 'print', 'profiles')):
        _src = os.path.join(ROOT, 'tools', 'print', 'profiles', _f)
        if os.path.isdir(_src):  # פרומפט 56: archive/ (a4 הישן, בסיס המדידה של "שורה שהתארכה")
            shutil.copytree(_src, os.path.join(_pp, _f), dirs_exist_ok=True)
        else:
            shutil.copy(_src, os.path.join(_pp, _f))
    shutil.copy(os.path.join(ROOT, 'tools', 'print', 'qrcode.js'), os.path.join(SITE, 'print-qr.js'))
    # פרומפט 86 (נטפרי): ספריית ה-PDF (pdf-lib 1.17.1, רישיון MIT) מוגשת מן האתר עצמו ולא מאתר חיצוני
    shutil.copy(os.path.join(ROOT, 'tools', 'print', 'pdf-lib.min.js'), os.path.join(SITE, 'pdf-lib.min.js'))
    # פרומפט 41: רשימת "שורה שהתארכה" (נקראת בדף במצב מנהל; המקור הראשי הוא הקובץ שבמאגר)
    _ov = os.path.join(ROOT, 'data', 'overflow')
    if os.path.isdir(_ov):
        os.makedirs(os.path.join(SITE, 'overflow'), exist_ok=True)
        for _f in os.listdir(_ov):
            if _f.endswith('.json') and _f not in ('abbr.json', 'approved-abbr.json'):
                shutil.copy(os.path.join(_ov, _f), os.path.join(SITE, 'overflow', _f))
    shutil.copy(os.path.join(ROOT, 'tools', 'print', 'page2.html'), os.path.join(SITE, 'print-page2.html'))
    shutil.copy(os.path.join(ROOT, 'tools', 'print', 'print-board.html'), os.path.join(SITE, 'print-board.html'))
    # צורת הדף: קואורדינטות בלבד (התמונות אינן באתר הציבורי ואינן במאגר)
    _tz = os.path.join(ROOT, 'data', 'tzura')
    if os.path.isdir(_tz):
        shutil.copytree(_tz, os.path.join(SITE, 'tzura'), dirs_exist_ok=True)
    import build_lamed
    build_lamed.build(SITE)
    # "שמע" ליד כל יחידה (פרומפט 83): נתוני ההתאמה והשמע המתארח
    import shma
    shma.build(SITE)
    import quiz_build
    quiz_build.run(SITE)
    # עמוד "מקורות": הייחוס הנדרש ברישיון, פעם אחת, בשורה שקטה. השם המקורי
    # של הפירוש מופיע רק כאן; בממשק עצמו הוא "פירוש הגמרא".
    open(os.path.join(SITE, 'mekorot.html'), 'w', encoding='utf-8').write(
        '<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><title>מקורות · לאוקמי גירסא</title>'
        '<style>' + build_seo_mini_style() + '</style></head><body>' + build_seo_mini_header() + '<main>'
        '<h1>מקורות</h1>'
        + ('<p>הגמרא המנוקדת והפירוש המוצגים במגירת "מקור" נלקחו מספריא (Sefaria), ' if PS.commentary_public()
           else '<p>הגמרא המנוקדת המוצגת במגירת "מקור" נלקחה מספריא (Sefaria), ') +
        'ברישיון CC BY-NC 4.0. הלימוד באתר חינמי.</p>'
        '<p><a href="index.html">חזרה לשער</a></p></main></body></html>')
    write_privacy(SITE)
    write_404(SITE)
    json.dump({'built': built, 'time': now}, open(os.path.join(SITE, 'status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    write_shas(built)
    import build_seo
    build_seo.run(SITE, built, SLUG)
    # צליל לחיצה ורטט קל (feel.js): העתקה ושתילת התג בכל הדפים, אחרי שכל הדפים כבר נוצרו
    shutil.copy(os.path.join(ROOT, 'tools', 'feel.js'), os.path.join(SITE, 'feel.js'))
    # רשת המקומות (3.11.2026): זיהוי הפסוקים שבגמרא ומפתח הדפים לאתרים האחים, ושתילת rashut.js
    import rashut_links
    rashut_links.run(SITE)
    # פרומפט 82: "תנן התם" שמוביל למקום - קישור ודאי בין מקומות הש"ס (נתונים בלבד; rashut.js מסמן בדפדפן)
    import shas_links
    shas_links.run(SITE)
    import add_feel
    add_feel.run(SITE)
    # נתוני גלישה ועיפרון המנהל: אחרון, כדי שיעטוף גם את הדפים הסטטיים (8.10.2026)
    import lk_inject
    lk_inject.run(SITE)
    # הדף היומי בווטסאפ (פרומפט 23, 8.11.2026): דפי הטלפון הקלים (/daf), הכרטיסים והלוח (/daf-board.html).
    # אחרי lk_inject בכוונה: הדפים הקלים אינם נושאים את מעטפת האתר. תקלה כאן מדווחת בקול ואינה מפילה את בניית האתר.
    import importlib.util
    _spec = importlib.util.spec_from_file_location('daf_wa_build', os.path.join(ROOT, 'tools', 'daf_wa', 'build.py'))
    daf_wa_build = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(daf_wa_build)
    daf_wa_build.run(SITE)
    print(len(built), 'מסכתות נבנו')

def write_privacy(site):
    # עמוד "פרטיות" (8.10.2026): נוסח קצר וקבוע; ניתן לעריכה בעיפרון המנהל
    open(os.path.join(site, 'privacy.html'), 'w', encoding='utf-8').write(
        '<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><title>פרטיות · לאוקמי גירסא</title>'
        '<meta name="robots" content="noindex">'
        '<style>' + build_seo_mini_style() + '</style></head><body>' + build_seo_mini_header() + '<main>'
        '<h1>פרטיות</h1>'
        '<p>האתר משתמש בכלי ניתוח של Cloudflare ושל Microsoft לשיפור הנוחות, בלי עוגיות ובלי איסוף פרטים מזהים. '
        'נתוני ההקלדה בשדות האתר מוסתרים.</p>'
        '<p><a href="index.html">חזרה לשער</a></p></main></body></html>')


def write_404(site):
    # החוקר 29.11.2026: כתובת שאינה קיימת הציגה את דף השגיאה של GitHub באנגלית. דף 404 בעברית, בכתובות מוחלטות
    # (הוא מוגש בכל נתיב), בלי משאב חיצוני.
    open(os.path.join(site, '404.html'), 'w', encoding='utf-8').write(
        '<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><title>הדף לא נמצא · לאוקמי גירסא</title>'
        '<meta name="robots" content="noindex"><base href="/">'
        '<style>' + build_seo_mini_style() + '</style></head><body>' + build_seo_mini_header() + '<main>'
        '<h1>הדף לא נמצא</h1>'
        '<p>הכתובת שהוקלדה אינה קיימת באתר. ייתכן שהקישור ישן או שנפלה בו טעות.</p>'
        '<p><a href="/index.html">לשער האתר</a> · <a href="/masechtot.html">לרשימת המסכתות</a> · <a href="/yomi.html">לדף היומי</a></p>'
        '</main></body></html>')


def build_seo_mini_style():
    import build_seo
    return build_seo.MINI_STYLE


def build_seo_mini_header():
    import build_seo
    return build_seo.MINI_HEADER


def write_shas(built):
    """site/shas.json - מפת הש"ס למערכת הלומד: הסדרים, המסכתות, ולמסכת
    שעלתה לאתר - כל עמוד ואורכו במילים, ופתיחת כל פרק."""
    out = {'seder': [], 'time': datetime.datetime.now().isoformat(timespec='seconds')}
    for seder, ms in SEDER:
        row = []
        for m in ms:
            b = built.get(m) or {}
            meta = b.get('meta') or {}
            row.append({'name': m, 'slug': SLUG[m], 'built': m in built,
                        'dafim': meta.get('dafim') or [], 'perakim': meta.get('perakim') or []})
        out['seder'].append({'name': seder, 'masechtot': row})
    json.dump(out, open(os.path.join(SITE, 'shas.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(SITE, 'shas.js'), 'w', encoding='utf-8').write(
        'window.LGSHAS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')


if __name__ == '__main__':
    main()
