# -*- coding: utf-8 -*-
"""צורת הדף: מיקום משוער לכל מילה, מתוך מלבני השורות שכבר שמורים - כשאין PDF בהישג יד.

  python tools/tzura/approx_words.py <slug>

השורות שבקובץ (l) מדויקות: הן נמדדו מן ה-PDF. בתוך הקטע, המילים מחולקות לפי אורכן
(שלד האותיות) לאורך השורות, מימין לשמאל. השגיאה היא בדרך כלל מילה או שתיים בקצוות,
לעומת חצי עמוד בהדגשה הישנה. בנייה מן ה-PDF (build.py) כותבת את המילים המדויקות
ודורסת את המשוער. צד שנבנה כך מסומן wq=a.
"""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(__file__))
from rowspan import seg_words, key

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def approx(lines, words):
    lens = [len(key(w)) + 1 for w in words]
    tot = float(sum(lens)) or 1.0
    widths = [l[2] - l[0] for l in lines]
    W = sum(widths) or 1.0
    out = []
    acc = 0.0

    def at(f):          # מקום יחסי בקטע -> (שורה, x) ; הטקסט רץ מימין לשמאל
        d = f * W
        for i, w in enumerate(widths):
            if d <= w + 1e-9 or i == len(widths) - 1:
                return i, lines[i][2] - min(d, w)
            d -= w
    for n in lens:
        i0, xa = at(acc / tot)
        i1, xb = at((acc + n - 1) / tot)
        if i1 != i0:              # מילה שנופלת על גבול שורה: אל השורה שבה רובה
            i1, xb = i0, lines[i0][0]
        l = lines[i0]
        out.append([round(xb, 4), l[1], round(xa, 4), l[3]])
        acc += n
    return out


def main(slug):
    src = json.load(open(os.path.join(ROOT, 'data', 'sources', slug + '.json'), encoding='utf8'))
    W = {}
    for p in src['pages'].values():
        for g, r in zip(p['gemara'], p['refs']):
            W[r] = seg_words(g)
    n = 0
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'tzura', slug, '*.json'))):
        d = json.load(open(f, encoding='utf8'))
        if d.get('wq') == 'x':        # נבנה מן ה-PDF: לא נוגעים
            continue
        for r, s in d['segs'].items():
            if r in W and s.get('l'):
                s['w'] = approx(s['l'], W[r])
        d['wq'] = 'a'
        json.dump(d, open(f, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
        n += 1
    print('צדדים', n)


if __name__ == '__main__':
    main(sys.argv[1])
