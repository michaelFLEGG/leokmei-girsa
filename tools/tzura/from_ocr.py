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
pub = os.path.join(ROOT, 'data', 'tzura', slug); os.makedirs(pub, exist_ok=True)
priv = os.path.join(ROOT, '_work', 'tzura', 'assets', slug); os.makedirs(priv, exist_ok=True)
def poster(im):
    return im.point(lambda v: min(255, (v // 64) * 64 + 32) if v < 250 else 255)
def webp(im, w, path):
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    b = io.BytesIO(); poster(im).save(b, 'WEBP', lossless=True, method=6); open(path, 'wb').write(b.getvalue())
sides = []; ok = weak = 0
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
    for j, s in enumerate(live):
        c = 'ok' if s['matched'] / s['chars'] >= 0.6 else 'weak'
        # נמדד: קטע תקין עד 1.25. הראשון והאחרון בעמוד גולשים לתוספות/רש"י שמעל ומתחת - שם סף מחמיר
        lim = 1.25 if j in (0, len(live) - 1) else 1.6
        if c == 'ok' and (s['y1'] - s['y0']) > lim * (med * s['chars'] + 58): c = 'weak'
        ok += c == 'ok'; weak += c == 'weak'
        a, b = s['y0'] + y0, s['y1'] + y0; n = max(1, round((b - a) / 58)); h = (b - a) / n
        L = [[round(x0 / W, 4), round((a + i * h) / H, 4), round(x1 / W, 4), round((a + (i + 1) * h) / H, 4)] for i in range(n)]
        segs['%s.%s.%d' % (Slug, daf, s['seg'])] = {'c': c, 'l': L}
    data = {'side': d['key'], 'daf': daf, 'ar': round(W / H, 5),
            'col': [round(x0 / W, 4), round(y0 / H, 4), round(x1 / W, 4), round(y1 / H, 4)], 'segs': segs}
    json.dump(data, open(os.path.join(pub, f + '.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    sides.append({'k': d['key'], 'f': f, 'daf': daf})
    if time.time()-T0>130: noimg=True
    if not noimg and not os.path.exists(os.path.join(priv, f + '.z.webp')):
        pdf = glob.glob(os.path.join(pdfd, '*_%s.pdf' % f))[0]
        pg = fitz.open(pdf)[0]
        im = Image.open(io.BytesIO(pg.get_images(full=True) and fitz.Pixmap(pg.parent, pg.get_images(full=True)[0][0]).tobytes('png'))).convert('L')
        webp(im, 1240, os.path.join(priv, f + '.v.webp')); webp(im, 2480, os.path.join(priv, f + '.z.webp'))
mp = os.path.join(ROOT, 'data', 'tzura', 'manifest.json')
man = json.load(open(mp, encoding='utf8'))
man[slug] = {'name': masechet, 'sides': sides, 'total_sides': len(src['pages']), 'have_sides': len(sides)}
json.dump(man, open(mp, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print('צדדים', len(sides), 'ok', ok, 'weak', weak)
