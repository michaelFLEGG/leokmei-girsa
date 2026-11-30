# -*- coding: utf-8 -*-
"""qa_checks.py - בדיקות בקרה נוספות לדף המסכת, עם קישור למקום המדויק.

כל ממצא הוא (כותרת, טקסט, מקומות). מקום הוא [אינדקס עמוד, מזהה יחידה, תווית]
והדף מצייר ממנו קישור שקופץ ליחידה. הבדיקות רצות בבנייה, על הנתונים
שנכתבו לדף:

  פסוק שלא סומן      - התאמה לנוסח המקרא (verses_check)
  אמוראים חסר        - שם אמורא בראשי תיבות שאינו בסגנון אמוראים
  פסקה בלי סגנון     - סגנון פסקה שאינו ממופה לתפקיד
  פסקה ריקה          - פסקה שכולה רווחים
  כותרת מנותקת       - כותרת נושא שאחריה אין טקסט עד הכותרת הבאה
  חציצה ליד כותרת   - חציצה צמודה לכותרת משנה, ד"ה משנה או כותרת נושא

כיווץ תווים וריווח מכווץ מוורד אינם נבדקים ואינם מדווחים: התצוגה מציגה
בגודל ובריווח מלאים (ג-ג, 5.10.2026).
"""
import os, sys, re, html

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'engine', 'laukmi-engine'))

LIMIT = 40          # מקסימום קישורים לממצא


def _plain(h):
    return html.unescape(re.sub(r'<[^>]+>', '', h or '')).replace('\u200f', '')


def _key(t):
    k = re.sub(r'[^\u05d0-\u05ea]', '', _plain(t))
    return k[:30]


def _units_index(pages):
    """מפתח אותיות-בלבד של פסקה -> (אינדקס עמוד, מזהה יחידה)."""
    idx = {}
    for pi, p in enumerate(pages):
        for u in p['units']:
            texts = [x[1] for x in u.get('l', [])]
            if u.get('a'):
                texts.append(u['a'])
            for t in texts:
                k = _key(t)
                if len(k) >= 8:
                    idx.setdefault(k, (pi, u['id']))
    return idx


def _loc(idx, text, label):
    hit = idx.get(_key(text))
    return [hit[0], hit[1], label] if hit else None


def run(pages, blocks, CS, role_of, masechet):
    out = []
    idx = _units_index(pages)
    am_names = {k for k, v in CS.items() if v == 'am'}
    ps_names = {k for k, v in CS.items() if v == 'ps'}

    # --- פסוקים שלא סומנו ---
    try:
        import verses_check
        res = verses_check.scan_blocks(blocks, role_of, ps_names)
        locs = []
        for bi, txt, s in res:
            l = _loc(idx, txt, s['ref'])
            if l:
                locs.append(l)
        if res:
            out.append(('פסוקים שלא סומנו',
                        '%d פסוקים זוהו לפי נוסח המקרא ואינם בסגנון "פסוק" (הסימון נכתב לוורד בעקוב אחר שינויים בידי '
                        'tools/verses_apply.py)' % len(res), locs[:LIMIT]))
    except SystemExit:
        pass       # אין נוסח מקרא בסביבה הזאת: הבדיקה מדולגת, אך נאמר
        out.append(('פסוקים שלא סומנו', 'הבדיקה לא רצה: חסר data/tanakh-ktiv.json', []))

    # --- אמוראים חסר ---
    try:
        import laukmi_rules as R
        rx = re.compile(R.NAME_RT[0])
        not_name = set(R.NOT_NAME)
        miss, locs = 0, []
        for b in blocks:
            if not str(role_of(b)).startswith('body'):
                continue
            fl = []
            for r in b['runs']:
                fl.extend([r.get('cs') in am_names] * len(r['t']))
            t = b['text']
            if len(fl) != len(t):
                continue
            for m in rx.finditer(t):
                w = m.group(1)
                if w in not_name or any(fl[m.start(1):m.end(1)]):
                    continue
                miss += 1
                if len(locs) < LIMIT:
                    l = _loc(idx, t, w)
                    if l:
                        locs.append(l)
        if miss:
            out.append(('סגנון אמוראים חסר',
                        '%d שמות אמוראים בראשי תיבות (למשל ר"י, אר"ל) אינם בסגנון "אמוראים"' % miss, locs))
    except Exception as e:
        out.append(('סגנון אמוראים חסר', 'הבדיקה לא רצה: %s' % e, []))

    # --- פסקאות בלי סגנון ממופה, ופסקאות ריקות ---
    from styles_map import ROLE
    unm, locs = 0, []
    for b in blocks:
        if b['style'] not in ROLE and b['style'] != 'Normal':
            unm += 1
            if len(locs) < LIMIT:
                l = _loc(idx, b['text'], b['style'])
                if l:
                    locs.append(l)
    if unm:
        out.append(('טקסט בלי סגנון ממופה',
                    '%d פסקאות בסגנון שאינו ממופה לתפקיד (מוצגות כגוף רגיל)' % unm, locs))

    # --- כותרת נושא מנותקת: אין אחריה טקסט ---
    n_det, locs = 0, []
    for pi, p in enumerate(pages):
        us = p['units']
        for i, u in enumerate(us):
            if u['k'] == 'nose' and not u.get('l'):
                nxt = us[i + 1] if i + 1 < len(us) else None
                if nxt is None or nxt['k'] in ('nose', 'hatz', 'perek-num', 'perek-name', 'hadran'):
                    n_det += 1
                    if len(locs) < LIMIT:
                        locs.append([pi, u['id'], _plain(u.get('a'))[:30]])
    if n_det:
        out.append(('כותרת מנותקת מן התוכן',
                    '%d כותרות נושא שאחריהן אין טקסט עד הכותרת או החציצה הבאה' % n_det, locs))

    out.extend(_heading_checks(pages))
    out.extend(_spacing_checks(pages))
    out.extend(_p106_checks(pages))
    return out


def _bare_words(t):
    return re.sub(r'\s+', ' ', re.sub(r'[^א-ת ]', '', _plain(t).replace('-', ' '))).strip().split()


def _heading_checks(pages):
    """כותרת נושא מול ד"ה משנה (6.10.2026): נושא אינו ציטוט מן המשנה, וד"ה
    משנה הוא ציטוט מימנה. נושא שרוב מילותיו במשנה שלפניו, או ד"ה שאין בו
    מילה מן המשנה, הם סימן למיפוי סגנונות שגוי בוורד."""
    out = []
    last_m = set()
    nose_q, dh_far, locs1, locs2 = 0, 0, [], []
    for pi, p in enumerate(pages):
        for u in p['units']:
            k = u['k']
            if k == 'perek-num':
                last_m = set()
            elif k == 'm':
                last_m = set(w for l in u.get('l', []) for w in _bare_words(l[1]))
            elif k in ('dh', 'nose') and last_m:
                w = _bare_words(u.get('a'))
                if not w:
                    continue
                hit = sum(1 for x in w if x in last_m) / len(w)
                if k == 'nose' and len(w) >= 4 and hit >= 0.8:
                    nose_q += 1
                    if len(locs1) < LIMIT:
                        locs1.append([pi, u['id'], _plain(u.get('a'))[:30]])
                if k == 'dh' and len(w) >= 5 and hit == 0 and 'וכו' not in _plain(u.get('a')):
                    dh_far += 1
                    if len(locs2) < LIMIT:
                        locs2.append([pi, u['id'], _plain(u.get('a'))[:30]])
    if nose_q:
        out.append(('כותרת נושא שנראית כציטוט משנה',
                    '%d כותרות בסגנון נושא שרוב מילותיהן במשנה שלפניהן - אולי ד"ה משנה במיפוי שגוי' % nose_q, locs1))
    if dh_far:
        out.append(('ד"ה משנה שאינו מן המשנה',
                    '%d ד"ה משנה שאף מילה מהם אינה במשנה שלפניהם - אולי כותרת נושא במיפוי שגוי' % dh_far, locs2))
    return out


def _spacing_checks(pages):
    """"רווח לפני" (6.10.2026): ספירה לכל מסכת, ואיתור רווח כפול - פסקה עם
    "רווח לפני" שאחרי כותרת, ד"ה משנה או חציצה (הן עצמן ההפרדה), או שתי
    פסקאות כאלה ברצף."""
    n = dbl = 0
    locs = []
    prev_head = False
    prev_sp = False
    for pi, p in enumerate(pages):
        for u in p['units']:
            k = u['k']
            if k in ('u', 'm'):
                for i, l in enumerate(u.get('l', [])):
                    sp = 'sp' in (l[0] or '').split()
                    if sp:
                        n += 1
                        if (i == 0 and prev_head) or prev_sp:
                            dbl += 1
                            if len(locs) < LIMIT:
                                locs.append([pi, u['id'], _plain(l[1])[:30]])
                    prev_sp = sp
                    prev_head = False
            else:
                prev_head = k in ('dh', 'nose', 'hatz')
                prev_sp = False
    out = [('רווח לפני', 'נספרו %d פסקאות עם "רווח לפני" במסכת' % n, [])]
    if dbl:
        out.append(('רווח לפני כפול', '%d פסקאות עם "רווח לפני" שאחרי כותרת, ד"ה משנה, חציצה או פסקה כזאת' % dbl, locs))
    return out


def _p106_checks(pages):
    """פרומפט 106 (30.11.2026): בדיקות קבועות לחמשת כללי הסדר. התיקון עצמו - tools/p106_rules.py (וכלל 31 בסכם).
    א. תיבת משנה בלי שורת ד"ה משנה (Ctrl+6) בתוכה.  ג. תיבת משנה ריקה.
    ה. עיטור שצמוד לכותרת נושא / ד"ה משנה / תיבת משנה / פתח או סוף פרק (ודאי מיותר)."""
    out = []
    nodh, empty, deco = [], [], []
    flat = [(pi, u) for pi, p in enumerate(pages) for u in p['units']]
    heads = ('nose', 'dh', 'm', 'perek-start', 'hadran', 'perek-range')
    for n, (pi, u) in enumerate(flat):
        if u['k'] == 'm':
            ls = [l for l in u.get('l', []) if l and len(l) > 1]
            if not _plain(''.join(l[1] for l in ls)).strip():
                empty.append([pi, u['id'], u.get('mbw') or ''])
            elif not any((l[0] or '').split()[:1] == ['dh'] for l in ls):
                nodh.append([pi, u['id'], _plain(ls[0][1])[:30]])
        elif u['k'] == 'hatz':
            a = flat[n - 1][1]['k'] if n else 'perek-start'
            b = flat[n + 1][1]['k'] if n + 1 < len(flat) else 'hadran'
            if a in heads or b in heads:
                deco.append([pi, u['id'], '***'])
    if nodh:
        out.append(('משנה בלי כותרת משנה', '%d תיבות משנה שאין בהן שורת ד"ה משנה (פרומפט 106 א)' % len(nodh), nodh[:LIMIT]))
    if empty:
        out.append(('תיבת משנה ריקה', '%d תיבות משנה בלי טקסט (פרומפט 106 ג)' % len(empty), empty[:LIMIT]))
    if deco:
        out.append(('עיטור ליד כותרת', '%d עיטורים צמודים לכותרת, לד"ה משנה, לתיבת משנה או לפתח/סוף פרק (פרומפט 106 ה)'
                    % len(deco), deco[:LIMIT]))
    return out
