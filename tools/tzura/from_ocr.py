# -*- coding: utf-8 -*-
"""צורת הדף ממקור סרוק (היברו בוקס): ממיר פלט זיהוי+יישור (ar_work/out) לאותו פורמט של build.py.
  uv run --with pymupdf --with pillow python tools/tzura/from_ocr.py arakhin <תיקיית out> <תיקיית דפי PDF> [--noimg]
"""
import sys, os, re, json, glob, io, time
T0=time.time()
import fitz
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
slug, outd, pdfd = sys.argv[1], sys.argv[2], sys.argv[3]
noimg = '--noimg' in sys.argv
src = json.load(open(os.path.join(ROOT, 'data', 'sources', slug + '.json'), encoding='utf8'))
masechet = src.get('masechet', '')
Slug = slug.capitalize()
Slug_ = '_'.join(w.capitalize() for w in slug.split('-'))   # כמו בספריא: Moed_Katan
pub = os.path.join(ROOT, 'data', 'tzura', slug); os.makedirs(pub, exist_ok=True)
priv = os.path.join(ROOT, '_work', 'tzura', 'assets', slug); os.makedirs(priv, exist_ok=True)
def poster(im):
    return im.point(lambda v: min(255, (v // 64) * 64 + 32) if v < 250 else 255)
def webp(im, w, path):
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    b = io.BytesIO(); poster(im).save(b, 'WEBP', lossless=True, method=6); open(path, 'wb').write(b.getvalue())
def page_filter(segs, hg):
    """מילה שאינה בגוש הגמרא של סביבתה (כל המילים שזוהו בעמוד, שתי שורות וחצי מעליה ומתחתיה) - מושמטת.
    בתוך שורה אחת אי אפשר להבחין: בהוריות ג. טור תוספות הרא"ש צמוד לגמרא בפחות מגובה אות."""
    allw = [(i, w) for i, s in enumerate(segs) for w in s.get('words', [])]
    drop = set()
    for k, (i, w) in enumerate(allw):
        cy = w[1] + w[3] / 2
        band = sorted((x[0], x[0] + x[2]) for _, x in allw if abs(x[1] + x[3] / 2 - cy) <= 2.5 * hg)
        iv = []
        for a, b in band:
            if iv and a - iv[-1][1] <= 1.0 * hg: iv[-1][1] = max(iv[-1][1], b); iv[-1][2] += 1
            else: iv.append([a, b, 1])
        main = max(iv, key=lambda v: v[2])
        if not (w[0] + w[2] > main[0] and w[0] < main[1]): drop.add(k)
    out = {}
    for k, (i, w) in enumerate(allw):
        if k not in drop: out.setdefault(i, []).append(w)
    return out, len(drop)
def seg_lines(words, hg, rowext=None):
    """מילים שזוהו לקטע -> מלבני שורות. מסננים מילה שנבלעה מכותרת או מדיבור המתחיל מודגש ברש"י/תוספות:
    (ב) בין שורות: פער אנכי מעל 2.5 גובה אות מפריד גושים, ונשאר הגדול;
    (ג) שורה של עד 2 מילים שאינה חופפת אופקית לשורות המלאות - מושמטת.
    מחזיר (שורות, מספר המילים שהושמטו)."""
    rows = []
    for w in sorted(words, key=lambda w: w[1] + w[3] / 2):
        c = w[1] + w[3] / 2
        if rows and abs(c - rows[-1][0]) <= 0.55 * hg:
            R = rows[-1]; R[1].append(w); R[0] = sum(x[1] + x[3] / 2 for x in R[1]) / len(R[1])
        else:
            rows.append([c, [w]])
    stray = 0; lines = []
    for _, ws in rows:
        g = ws   # מילים בשולי השורה כבר סוננו ב-page_filter; פיצול לפי רווח בתוך שורה פסל שורות מיושרות תקינות
        lines.append([min(x[0] for x in g), min(x[1] for x in g), max(x[0] + x[2] for x in g), max(x[1] + x[3] for x in g), len(g)])
    lines.sort(key=lambda q: q[1]); cl = [[lines[0]]]
    for q in lines[1:]:
        if q[1] - max(r[3] for r in cl[-1]) > 2.5 * hg: cl.append([q])
        else: cl[-1].append(q)
    cl.sort(key=lambda g: -sum(r[4] for r in g)); stray += sum(r[4] for g in cl[1:] for r in g)
    main = cl[0]; full = [q for q in main if q[4] >= 3]
    if full:
        fx0, fx1 = min(q[0] for q in full), max(q[2] for q in full)
        keep = [q for q in main if q[4] >= 3 or (q[2] > fx0 and q[0] < fx1)]
        stray += sum(q[4] for q in main if q not in keep); main = keep
    main = sorted(main, key=lambda q: q[1])
    # כמו בחירת טקסט: שורה אמצעית - כל רוחב הגמרא בשורה; ראשונה - מתחילת הקטע (המילה הימנית) עד סוף השורה; אחרונה - מתחילת השורה עד סוף הקטע.
    # כך מילה שהזיהוי החמיץ אינה משאירה חור בהדגשה. רוחב השורה: כל המילים שזוהו בה בעמוד (מכל הקטעים)
    if rowext and len(main) > 1:
        for k, q in enumerate(main):
            e = rowext((q[1] + q[3]) / 2)
            if not e: continue
            if k > 0: q[0] = min(q[0], e[0])
            if k < len(main) - 1: q[2] = max(q[2], e[1])
    return main, stray
sides = []; ok = weak = 0; imgjobs = []
for fp in sorted(glob.glob(os.path.join(outd, '*.json'))):
    d = json.load(open(fp, encoding='utf8'))
    m = re.search(r'_(\d{3})([ab])$', d['page'])
    f = m.group(1) + m.group(2); daf = '%d%s' % (int(m.group(1)), m.group(2))
    W, H = d['W'], d['H']; bx0, y0, bx1, y1 = d['box']
    # פרומפט 119 (9.12.2026): קואורדינטות הזיהוי יחסיות לחיתוך (box), לא לעמוד. בלי ההיסט כל ההדגשות
    # זזו כ-5% למעלה ונפלו על הכותרת. רוחב: עמודת המילים שזוהו (col, יחסית לחיתוך), לא כל החיתוך.
    cx = d.get('col') or [0, bx1 - bx0]
    x0, x1 = bx0 + cx[0], bx0 + cx[1]
    # קטע שגובהו גדול בהרבה ממה שאורכו מצדיק נמתח על מילה שזוהתה במקום אחר (כותרת, שוליים) - חלש
    dens = sorted((s['y1'] - s['y0']) / s['chars'] for s in d['segs']
                  if s.get('chars') and s.get('y0') is not None and s['matched'] / s['chars'] >= 0.6)
    med = dens[len(dens) // 2] if dens else 3.0
    segs = {}
    live = [s for s in d['segs'] if s.get('chars') and s.get('y0') is not None]
    kept, _ = page_filter(live, d.get('hg') or 35) if d.get('mode') == 'wide' else ({}, 0)
    _kw = [w for v in kept.values() for w in v]; _hg = d.get('hg') or 35
    def rowext(cy):
        r = [w for w in _kw if abs(w[1] + w[3] / 2 - cy) <= 0.55 * _hg]
        return (min(w[0] for w in r), max(w[0] + w[2] for w in r)) if r else None
    for j, s in enumerate(live):
        c = 'ok' if s['matched'] / s['chars'] >= 0.6 else 'weak'
        # נמדד: קטע תקין עד 1.25. הראשון והאחרון בעמוד גולשים לתוספות/רש"י שמעל ומתחת - שם סף מחמיר
        lim = 1.25 if j in (0, len(live) - 1) else 1.6
        if c == 'ok' and d.get('mode') != 'wide' and (s['y1'] - s['y0']) > lim * (med * s['chars'] + 58): c = 'weak'
        if s.get('words'):
            # רוחב מלא: מלבן לכל שורה לפי המילים שזוהו בה (הרוחב האמיתי של הגמרא, גם כשהיא מתרחבת בתחתית הדף)
            kw = kept.get(j, [])
            if not kw: c = 'weak'; kw = s['words']
            ls, stray = seg_lines(kw, d.get('hg') or 35, rowext)
            stray += len(s['words']) - len(kept.get(j, []))
            # המילים התועות כבר הושמטו מן ההדגשה. רק כשהן חלק ניכר (שליש) מן הקטע - לא ברור איזה גוש נכון, והקטע חלש
            if stray * 2 > sum(q[4] for q in ls): c = 'weak'
            L = [[round((bx0 + q[0]) / W, 4), round((y0 + q[1]) / H, 4), round((bx0 + q[2]) / W, 4), round((y0 + q[3]) / H, 4)] for q in ls]
        else:
            a, b = s['y0'] + y0, s['y1'] + y0; n = max(1, round((b - a) / 58)); h = (b - a) / n
            L = [[round(x0 / W, 4), round((a + i * h) / H, 4), round(x1 / W, 4), round((a + (i + 1) * h) / H, 4)] for i in range(n)]
        ok += c == 'ok'; weak += c == 'weak'
        # המזהה מן המקור עצמו (כמו באתר): Moed_Katan ולא Moed-katan, ובירושלמי (שקלים) Jerusalem_Talmud_Shekalim.פרק.הלכה.קטע
        segs[src['pages'][d['key']]['refs'][s['seg'] - 1]] = {'c': c, 'l': L}
    data = {'side': d['key'], 'daf': daf, 'ar': round(W / H, 5),
            'col': [round(x0 / W, 4), round(y0 / H, 4), round(x1 / W, 4), round(y1 / H, 4)], 'segs': segs}
    json.dump(data, open(os.path.join(pub, f + '.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    sides.append({'k': d['key'], 'f': f, 'daf': daf})
    if not noimg and not os.path.exists(os.path.join(priv, f + '.z.webp')):
        imgjobs.append(f)
def mkimg(f):
    pdf = glob.glob(os.path.join(pdfd, '*_%s.pdf' % f))[0]
    pg = fitz.open(pdf)[0]
    im = Image.open(io.BytesIO(fitz.Pixmap(pg.parent, pg.get_images(full=True)[0][0]).tobytes('png'))).convert('L')
    webp(im, 1240, os.path.join(priv, f + '.v.webp')); webp(im, 2480, os.path.join(priv, f + '.z.webp'))
# התמונות במקביל (12 שניות לצד בטור אחד; לכל הש"ס זה היה יומיים)
if imgjobs:
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(int(os.environ.get('TZ_IMG_JOBS', '8'))) as ex:
        list(ex.map(mkimg, imgjobs))
# פרומפט 119: עצירה רועשת - צד בלי תמונה לא נכנס למניפסט בשקט (בעבר: מגבלת זמן של 130 שניות דילגה על תמונות בלי הודעה)
if not noimg:
    lack = [x['f'] for x in sides if not all(os.path.exists(os.path.join(priv, x['f'] + '.' + k + '.webp')) for k in 'vz')]
    if lack: sys.exit('חסרות תמונות לצדדים: ' + ' '.join(lack))
mp = os.path.join(ROOT, 'data', 'tzura', 'manifest.json')
man = json.load(open(mp, encoding='utf8'))
man[slug] = {'name': masechet, 'sides': sides, 'total_sides': len(src['pages']), 'have_sides': len(sides)}
# ירושלמי (שקלים): המזהה באתר הוא פרק.הלכה.קטע ואין בו דף, ולכן הכפתור צריך טבלה הפוכה מזהה -> דף. בבבלי אין טבלה
if any(not r.startswith(Slug_ + '.') for v in src['pages'].values() for r in v.get('refs', [])):
    man[slug]['rmap'] = {r: v['daf'] for v in src['pages'].values() for r in v.get('refs', [])}
json.dump(man, open(mp, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print('צדדים', len(sides), 'ok', ok, 'weak', weak)
