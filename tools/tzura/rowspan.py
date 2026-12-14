# -*- coding: utf-8 -*-
"""צורת הדף: עיגון כל יחידה (וכל שורה שבה) אל המילים המדויקות שבגמרא.

עד כאן הדגשה בצורת הדף הלכה לפי קטע ספריא שלם, ומשם עד ההפניה הבאה - ולכן יחידה
קצרה ("ג. לר' יצחק: שאלו יכלו ליטהר...") הדגישה חצי עמוד. כאן, בזמן הבנייה ובלי
שום מודל, כל יחידה מיושרת אל רצף מילות הגמרא של המסכת:

  א. שני הצדדים עוברים לשלד עיצורי (בלי ניקוד, ו/י וסופיות) - אותו שלד שבו
     tools/tzura/build.py מיישר את ספריא אל ה-PDF, ולכן מספרי המילים זהים.
  ב. לכל מילה ביחידה נאספים מקומותיה בחלון של הדף (הצד, הקודם והבא).
  ג. נבחרת שרשרת עולה (סדר היחידה = סדר הגמרא) עם פער קטן בין מילים, שמשקלה
     הגבוה ביותר: מילה נדירה שוקלת יותר, ומילת פירוש שנוספה ביחידה פשוט נופלת.
  ד. היחידה מקבלת tz = [ref, מילה, ref, מילה] - תחילת הטווח וסופו - ולכל שורה
     שלה (פסקה) tzl באותה צורה, או null.

אין ניחוש: שרשרת חלשה (פחות משתי מילים, או משקל נמוך) - אין tz, והתצוגה חוזרת
להתנהגות הקודמת.
"""
import re, math, collections

NIK = re.compile('[֑-ׇ]')
FINAL = str.maketrans('ךםןףץ', 'כמנפצ')


def key(w):
    w = NIK.sub('', w)
    return re.sub(r'[^א-ת]', '', w).translate(FINAL)


def skel(w):
    return key(w).replace('ו', '').replace('י', '')


def seg_words(html):
    """זהה ל-lib.seg_words: מספור המילים כאן חייב להיות כמספורן ב-build.py"""
    t = re.sub(r'<sup[^>]*>.*?</sup>', ' ', html or '', flags=re.S)
    t = re.sub(r'<i class="footnote".*?</i>', ' ', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = t.replace('&nbsp;', ' ').replace('&thinsp;', ' ').replace('־', ' ')
    return [w for w in t.split() if key(w)]


def unit_tokens(html):
    t = re.sub(r'<[^>]+>', ' ', html or '')
    t = t.replace('&quot;', '"').replace('&#x27;', "'").replace('&#39;', "'").replace('&nbsp;', ' ')
    t = re.sub(r'[־\-–—]', ' ', t)
    out = []
    for w in t.split():
        if '"' in w or "'" in w or '״' in w or '׳' in w:   # ראשי תיבות וקיצורים: אינם כתובים כך בגמרא
            continue
        s = skel(w)
        if len(s) >= 2:
            out.append(s)
    return out


GAP = 18          # פער מרבי בין שתי מילים סמוכות בשרשרת (במילות גמרא)
MIN_W = 2         # מינימום מילים בשרשרת
SKIP = ('perek-num', 'perek-name', 'perek-range', 'perek-start', 'hadran', 'hatz')


def _chain(toks, idx, lo, hi, idf, near):
    """השרשרת הכבדה ביותר: מיקומים עולים בגמרא לפי סדר המילים ביחידה."""
    cand = []
    for ti, s in enumerate(toks):
        for p in idx.get(s, ()):
            if lo <= p < hi:
                cand.append((ti, p, idf.get(s, 1.0)))
    if not cand:
        return None
    cand.sort(key=lambda c: (c[1], c[0]))
    best = [0.0] * len(cand)
    prev = [-1] * len(cand)
    cnt = [1] * len(cand)
    for j, (tj, pj, wj) in enumerate(cand):
        best[j] = wj
        for i in range(j - 1, -1, -1):
            ti, pi, _ = cand[i]
            if pj - pi > GAP:
                break
            if pi < pj and ti < tj and best[i] + wj > best[j]:
                best[j] = best[i] + wj
                prev[j] = i
                cnt[j] = cnt[i] + 1
    # קרבה לסמן (סוף היחידה הקודמת) מכריעה בין שתי שרשראות שוות
    def val(j):
        e = j
        while prev[e] != -1:
            e = prev[e]
        if near is None:
            return best[j]
        dd = cand[e][1] - near     # קדימה עד כ-40 מילים - טבעי; מעבר לזה, ואחורה, עולה ביוקר
        return best[j] - max(0, dd - 40) / 70.0 - max(0, -dd - 10) / 35.0
    j = max(range(len(cand)), key=val)
    if cnt[j] < MIN_W:
        return None
    end = cand[j][1]
    e = j
    while prev[e] != -1:
        e = prev[e]
    return cand[e][1], end, cnt[j], best[j]


def attach(pages, sources):
    sp = (sources or {}).get('pages') or {}
    keys = list(sp.keys())
    seq = []            # [(skel, ref, wi)]
    side_lo = {}        # צד -> מקום המילה הראשונה שלו ברצף
    for k in keys:
        side_lo[k] = len(seq)
        for g, r in zip(sp[k]['gemara'], sp[k]['refs']):
            for wi, w in enumerate(seg_words(g)):
                seq.append((skel(w), r, wi))
    side_lo[None] = len(seq)
    if not seq:
        return {'units': 0, 'spans': 0, 'lines': 0}
    idx = collections.defaultdict(list)
    for p, (s, _, _) in enumerate(seq):
        idx[s].append(p)
    n = len(seq)
    idf = {s: max(0.2, math.log(n / (1.0 + len(v))) / 3.0) for s, v in idx.items()}
    side_hi = {k: (side_lo[keys[i + 1]] if i + 1 < len(keys) else n) for i, k in enumerate(keys)}
    pos_of = {}
    for p, (_, r, wi) in enumerate(seq):
        if wi == 0:
            pos_of[r] = p
    st = {'units': 0, 'spans': 0, 'lines': 0}
    cur = None
    for pg in pages:
        d = (pg.get('daf') or '').strip()
        if d not in side_lo:
            continue
        i = keys.index(d)
        lo = side_lo[keys[i - 1]] if i > 0 else 0
        hi = side_hi[keys[i + 1]] if i + 1 < len(keys) else n
        for u in pg['units']:
            u.pop('tz', None)
            u.pop('tzl', None)
            if u.get('k') in SKIP:
                continue
            st['units'] += 1
            paras = [x[1] for x in (u.get('l') or [])]
            toks = unit_tokens(u.get('a') or '') + [t for h in paras for t in unit_tokens(h)]
            near = pos_of.get(u.get('ref'), cur)
            # כל שורה (פסקה) לחוד, לפי הסדר: יחידה ארוכה מדלגת בין חלקי הסוגיה, ושרשרת אחת על כולה
            # היתה תופסת רק את החלק הכבד שבה
            tl = []
            if len(paras) > 1:
                nl = near
                for h in paras:
                    t2 = unit_tokens(h)
                    cl = _chain(t2, idx, lo, hi, idf, nl) if t2 else None
                    if cl and (cl[3] >= 0.8 or (nl is not None and -5 <= cl[0] - nl <= 30 and cl[3] >= 0.4)) and (nl is None or abs(cl[0] - nl) < 260):
                        tl.append([cl[0], cl[1]])
                        nl = cl[1]
                    else:
                        tl.append(None)
            got = [x for x in tl if x]
            if got:
                med = sorted(x[0] for x in got)[len(got) // 2]
                got = [x for x in got if abs(x[0] - med) < 200]
                tl = [x if (x and x in got) else None for x in tl]
                a, b = min(x[0] for x in got), max(x[1] for x in got)
            else:
                c = _chain(toks, idx, lo, hi, idf, near)
                if not c or c[3] < 1.2:
                    continue
                a, b = c[0], c[1]
            u['tz'] = [seq[a][1], seq[a][2], seq[b][1], seq[b][2]]
            st['spans'] += 1
            cur = b
            if any(tl):
                u['tzl'] = [[seq[x[0]][1], seq[x[0]][2], seq[x[1]][1], seq[x[1]][2]] if x else None for x in tl]
                st['lines'] += sum(1 for x in tl if x)
    return st
