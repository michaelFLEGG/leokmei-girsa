# -*- coding: utf-8 -*-
"""p106_rules.py - פרומפט 106 (30.11.2026): חמשת הכללים של מיכאל, סבב ממוקד על מסכתות שכבר עברו סכם.

מכני (בלי מודל), ונכתב כעריכת מנהל רגילה בשכבה (data/edits/<מסכת>.json), בדיוק כמו העורך:
  א. כותרת משנה (ד"ה משנה, Ctrl+6) בכל תיבת משנה שאין בה:
     א1. השורה הראשונה בתיבה קצרה (עד 7 מילים) ונגמרת בנקודתיים ("אלו הן הנחנקין:") - רק שינוי סגנון השורה ל-dh.
     א2. השורה פותחת בקטע מודגש אחד (ns / b / tn) של 2-6 מילים, ואחריו " - " או ":" - מילות הפתיחה עוברות לשורת dh
         נפרדת בראש התיבה (פיצול כמו Enter, ואחריו Ctrl+6), בלי לכפול אותן ובלי לשנות אות. המקף שהפריד יוצא.
     א3. השאר - הצעה של מודל קל בקובץ נפרד (data/fold/p106/<מסכת>.heads.json), שנכתבת בשורת dh חדשה לפני גוף המשנה
         (הוספת פסקה, כמו Enter בתחילת השורה), וגוף המשנה אינו משתנה. בלי הצעה - נשאר ונרשם.
  ג. תיבת משנה ריקה: אין בגמרא משנה חסרה במקום (המשנה כבר בתיבה אחרת) - נמחקת; אחרת נרשמת לעיון (לא מנחשים).
  ה. עיטור (***) ודאי מיותר: ליד כותרת נושא / ד"ה משנה / תיבת משנה, בפתח פרק או בסופו, או בין שתי יחידות של שורה
     אחת כל אחת ברצף של שלוש ומעלה (במקרה האחרון נשאר "רווח לפני" על השורה שאחריו). השאר נרשם לעיון.
  ב (מקף שמונע איחוי) - במחולל "שורה שהתארכה" (tools/overflow/overflow_gen.py, סוג dash). ד (ד"ה וכותרת בשורה אחת,
  מקף ביניהן) - בתצוגה (dhJoinHTML ב-build_site.py, print_engine, word_export). לא כאן.

לא נוגעים: שורה שמיכאל ערך (כל מפתח שיש לו עריכה בשכבה), יחידה בפרק שסכם עדיין עובד עליו או ממתין לסקירה שלו
(--skip-perek), מסכת נעולה ב-.locks.

    python tools/p106_rules.py --only shabbat --pages-dir <מטמון> [--apply]
"""
import argparse, html as _html, io, json, os, re, sys, time, copy, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

TAG = 'p106'
NIK = re.compile('[֑-ׇ]')
DH_PSW = "ד''ה משנה"
SP_PSW = 'רווח לפני'


def plain(h):
    return _html.unescape(re.sub(r'<[^>]+>', '', h or '')).replace('\xa0', ' ')


def words(t):
    return [w for w in NIK.sub('', t).split() if re.search('[א-ת]', w)]


def cls0(c):
    return (c or '').split()[0] if (c or '').split() else ''


def spacing(c):
    return ' '.join(x for x in (c or '').split() if len(x) == 2 and x[0] in 'ba' and x[1].isdigit()) or 'b0 a0'


class Rec:
    def __init__(self, t0):
        self.t = t0

    def nt(self):
        self.t += 1
        return self.t


def ctx_of(lines, i):
    b = plain(lines[i - 1][1])[-40:] if i > 0 else ''
    a = plain(lines[i + 1][1])[:40] if i + 1 < len(lines) else ''
    return {'b': b, 'a': a}


# ---------------------------------------------------------------- א. כותרת משנה

LEAD = re.compile(r'^\s*<i class="(ns|b|tn)">(.*?)</i>(.*)$', re.S)


def head_plan(u):
    """('a1'|'a2'|None, פרטים). u - יחידת k='m'."""
    L = [l for l in u['l'] if l and len(l) > 1]
    if not L or any(cls0(l[0]) == 'dh' for l in L):
        return None, None
    if cls0(L[0][0]) == 'hatz' or not plain(L[0][1]).strip():
        return None, None
    h0, t0 = L[0][1], plain(L[0][1]).strip()
    # שורה ראשונה קצרה (עד 7 מילים) בתיבה שיש בה עוד שורות - היא עצמה הכותרת ("אלו הן הנחנקין:", "כל שחבתי
    # בשמירתו הכשרתי את נזקו."). חיתוך שלה היה משאיר שארית קטועה.
    if len(words(t0)) <= 7 and len(L) > 1 and len(t0) <= 48:
        return 'a1', {}
    m = LEAD.match(h0)
    if m and '<i' not in m.group(2):
        lead = plain(m.group(2)).strip()
        rest_h = m.group(3)
        rest_t = plain(rest_h)
        nlead = len(words(lead))
        others = len(re.findall(r'<i class="(?:ns|b|tn)">', rest_h))
        sep = None
        if lead.endswith(':'):
            sep = 'colon_in'
        elif re.match(r'^\s*:', rest_t):
            sep = 'colon'
        elif re.match(r'^\s*-\s', rest_t):
            sep = 'dash'
        elif lead.endswith(' -') or lead.endswith('-'):
            sep = 'dash_in'
        if 2 <= nlead <= 6 and sep in ('colon', 'colon_in') and others == 0 and len(words(rest_t)) >= 2:
            return 'a2', {'lead': lead, 'rest_h': rest_h, 'sep': sep}
    # א3 מכני: הקטע המודגש שבפתח השורה (נושא המשנה שמיכאל סימן) הוא הכותרת - שורת dh חדשה לפני הגוף, והגוף לא משתנה.
    # כך גם כשאחריו מקף ("הרחיק הסיכוך מהדפנות ג"ט - פסולה"): הזזת המילים הייתה משאירה בגוף "פסולה" בלי נושא.
    if m and '<i' not in m.group(2):
        hd = plain(m.group(2)).strip()
        hd = re.sub(r'\[[^\]]*\]|\([^)]*\)', '', hd)       # סוגריים (ביאור) אינם חלק מן הכותרת
        hd = re.split(r'[\[(]', hd)[0]                       # סוגר שנפתח ולא נסגר בקטע
        hd = re.sub(r'[\s,:;\-]+$', '', ' '.join(hd.split()))
        if 1 <= len(words(hd)) <= 6 and len(hd) >= 3:
            return 'a3m', {'head': hd}
    return 'a3', {}


def a2_parts(d):
    lead, rest_h, sep = d['lead'], d['rest_h'], d['sep']
    if sep == 'colon_in':
        head_t = lead
        body_h = rest_h.lstrip()
    elif sep == 'colon':
        head_t = lead + ':'
        body_h = re.sub(r'^\s*:\s*', '', rest_h, count=1)
    elif sep == 'dash':
        head_t = lead
        body_h = re.sub(r'^\s*-\s*', '', rest_h, count=1)
    else:
        head_t = re.sub(r'\s*-\s*$', '', lead)
        body_h = rest_h.lstrip()
    return head_t, _html.escape(head_t, quote=False), body_h


def split_at_head(h, hd):
    """מפצל את ה-HTML של השורה אחרי מילות הכותרת hd (השוואה בלי ניקוד ובלי רווחים כפולים). מחזיר
    (נוסח הכותרת כפי שהוא בשורה, עם ניקוד; HTML הגוף שאחריה, בלי מקף/נקודתיים/פסיק שבראשו) או None."""
    target = ' '.join(NIK.sub('', hd).split())
    if not target:
        return None
    toks = re.split(r'(<[^>]+>)', h)
    raw, acc, stack = '', '', []
    for ti, tk in enumerate(toks):
        if tk.startswith('<'):
            m = re.match(r'<(/?)([a-z]+)', tk)
            if m and m.group(2) != 'br':
                if m.group(1):
                    if stack:
                        stack.pop()
                else:
                    stack.append(tk)
            continue
        txt = _html.unescape(tk)
        for ci, ch in enumerate(txt):
            raw += ch
            if not NIK.match(ch):
                acc += ch
            na = ' '.join(acc.split())
            if na == target:
                nxt = txt[ci + 1:ci + 2]
                if nxt and NIK.match(nxt):
                    continue           # הניקוד של האות האחרונה עוד לא נגמר
                if nxt and re.match(r'[א-ת"\']', nxt):
                    return None        # לא בגבול מילה
                rest_txt = txt[ci + 1:]
                body = ''.join(stack) + _html.escape(rest_txt, quote=False) + ''.join(toks[ti + 1:])
                # מה שבראש הגוף: רווחים, מקף, נקודתיים, פסיק - יוצאים (כמו כלל 25: "עשה כב"ש - יצא" -> "יצא")
                body = re.sub(r'^((?:<[^>]+>)*)[\s\-\u2013:,]+', r'\1', body)
                body = re.sub(r'<i class="[a-z]+">\s*</i>', '', body)
                if not plain(body).strip():
                    return raw.strip(), ''
                return raw.strip(), body
            if len(na) > len(target) + 2:
                return None
    return None


def head_edits(slug, page, u, kind, d, R, heads):
    L = u['l']
    i0 = next(i for i, l in enumerate(L) if l and len(l) > 1)
    c, h0 = L[i0][0], L[i0][1]
    t0 = plain(h0)
    key = 'u%s.%d' % (u['id'], i0 + 1)
    daf = page['daf']
    out = []
    if kind == 'a1':
        out.append({'k': '%s~%d' % (key, R.nt()), 'was': t0, 'now': t0, 'wasH': h0, 'nowH': h0, 'daf': daf,
                    'ps': 'dh ' + spacing(c), 'psw': DH_PSW, 'wasP': '', 'ctx': ctx_of(L, i0),
                    TAG: {'rule': 'א1', 'why': 'כותרת משנה: השורה הראשונה בתיבה קצרה, והיא עצמה הכותרת'}})
        return out, t0
    if kind == 'a2':
        head_t, head_h, body_h = a2_parts(d)
        body_t = plain(body_h)
        ts = R.nt()
        out.append({'k': 's%d' % ts, 't': ts, 'daf': daf, 'op': 'struct', 'kind': 'split', 'texts': [t0],
                    'res': [[c, head_h], [c, body_h]], 'resT': [head_t, body_t],
                    TAG: {'rule': 'א2', 'why': 'כותרת משנה: מילות הפתיחה עברו לשורת ד"ה משנה'}})
        out.append({'k': '%s~%d' % (key, R.nt()), 'was': head_t, 'now': head_t, 'wasH': head_h, 'nowH': head_h,
                    'daf': daf, 'ps': 'dh ' + spacing(c), 'psw': DH_PSW, 'wasP': '', 'ctx': {'b': '', 'a': body_t[:40]},
                    TAG: {'rule': 'א2', 'why': 'כותרת משנה (Ctrl+6)'}})
        return out, head_t
    # a3m: הקטע המודגש שבפתח השורה; a3: הצעת מודל
    hd = d.get('head') if kind == 'a3m' else ((heads or {}).get(key) or (heads or {}).get(t0[:60]))
    if not hd:
        return None, None
    hd = hd.strip()
    if not hd or len(words(hd)) > 6 or len(words(hd)) < 1:
        return None, None
    # הכותרת היא מילות הפתיחה של השורה - עוברות לשורת הכותרת, והשורה ממשיכה מן המקום שבו הכותרת נגמרה (כלל 25 של
    # סכם; "בלי לכפול אותן"). פסקה שהיא תחילת הפסקה שאחריה הייתה נמחקת בבודק הכפולות ועוצרת את הקיפול.
    sp = split_at_head(h0, hd)
    if sp is not None:
        head_t, body_h = sp
        head_h = _html.escape(head_t, quote=False)
        rule = 'א3' if kind == 'a3' else 'א3מ'
        if not body_h:
            if len([l for l in L if len(l) > 1 and plain(l[1]).strip()]) < 2:
                return None, None
            out.append({'k': '%s~%d' % (key, R.nt()), 'was': t0, 'now': t0, 'wasH': h0, 'nowH': h0, 'daf': daf,
                        'ps': 'dh ' + spacing(c), 'psw': DH_PSW, 'wasP': '', 'ctx': ctx_of(L, i0),
                        TAG: {'rule': rule, 'why': 'כותרת משנה: השורה הראשונה כולה היא הכותרת'}})
            return out, t0
        body_t = plain(body_h)
        ts = R.nt()
        out.append({'k': 's%d' % ts, 't': ts, 'daf': daf, 'op': 'struct', 'kind': 'split', 'texts': [t0],
                    'res': [[c, head_h], [c, body_h]], 'resT': [head_t, body_t],
                    TAG: {'rule': rule, 'why': 'כותרת משנה: מילות הפתיחה עברו לשורת ד"ה משנה'}})
        out.append({'k': '%s~%d' % (key, R.nt()), 'was': head_t, 'now': head_t, 'wasH': head_h, 'nowH': head_h,
                    'daf': daf, 'ps': 'dh ' + spacing(c), 'psw': DH_PSW, 'wasP': '', 'ctx': {'b': '', 'a': body_t[:40]},
                    TAG: {'rule': rule, 'why': 'כותרת משנה (Ctrl+6)'}})
        return out, head_t
    ts = R.nt()
    nc = 'dh ' + spacing(c)
    out.append({'k': 's%d' % ts, 't': ts, 'daf': daf, 'op': 'struct', 'kind': 'split', 'ins': 1, 'where': 'before',
                'texts': [t0], 'res': [[nc, _html.escape(hd, quote=False)], [c, h0]], 'resT': [hd, t0], 'psw': DH_PSW,
                TAG: {'rule': 'א3' if kind == 'a3' else 'א3מ', 'why': 'כותרת משנה קצרה מלשון המשנה (%s), גוף המשנה לא השתנה'
                      % ('מודל קל' if kind == 'a3' else 'נושא המשנה המודגש שבפתח השורה')}})
    return out, hd


def heads_present(t, box_t):
    """הכותרת לקוחה מלשון המשנה: רצף מילים (בלי ניקוד ופיסוק) שקיים כמות שהוא בתיבה."""
    nz = lambda x: ' ' + ' '.join(re.sub(r'[^א-ת"\' ]', ' ', NIK.sub('', x)).split()) + ' '
    return len(words(t)) >= 1 and nz(t) in nz(box_t)


# ---------------------------------------------------------------- ה. עיטורים

HEADS = ('nose', 'dh', 'm', 'perek-start', 'hadran', 'perek-range')


def single_line(u):
    return u['k'] == 'u' and len([l for l in u['l'] if plain(l[1]).strip()]) == 1


def deco_plan(flat, i):
    """flat - [(page, unit)]. מחזיר ('del'|'sp', סיבה) או (None, סיבה) לעיון."""
    prv = flat[i - 1][1] if i > 0 else None
    nxt = flat[i + 1][1] if i + 1 < len(flat) else None
    if prv is None or nxt is None:
        return 'del', 'עיטור בקצה המסכת'
    if prv['k'] in HEADS or nxt['k'] in HEADS:
        return 'del', 'עיטור ליד כותרת / ד"ה משנה / תיבת משנה / פתח או סוף פרק'
    if prv['k'] == 'hatz' or nxt['k'] == 'hatz':
        return 'del', 'עיטור כפול'
    if flat[i - 1][0].get('perek') != flat[i + 1][0].get('perek'):
        return 'del', 'עיטור בין פרקים'
    # רצף של יחידות בנות שורה אחת: שלוש ומעלה, כשהעיטור באמצע הרצף
    def run(direction):
        n, j = 0, i + direction
        while 0 <= j < len(flat):
            x = flat[j][1]
            if x['k'] == 'hatz':
                j += direction
                continue
            if not single_line(x):
                break
            n += 1
            j += direction
        return n
    if single_line(prv) and single_line(nxt) and run(-1) + run(1) >= 3:
        return 'sp', 'עיטור בין יחידות של שורה אחת ברצף (נשאר רווח לפני)'
    return None, 'לעיון'


def deco_nb_texts(B, pages, flat_items_index, it_i):
    a, b = B._deco_nb(flat_items_index, it_i)
    return a, b


def side_text(items, i, step):
    k = i + step
    while 0 <= k < len(items):
        if not items[k]['deco']:
            return items[k]
        k += step
    return None


# ---------------------------------------------------------------- סריקה של מסכת

def protected_keys(slug, srv):
    """מפתחות שיש עליהם עריכה בשכבה (של מיכאל או של כל אחד) - לא נוגעים בהם, ונוסחי השורות שנוצרו בשינויי מבנה."""
    keys, texts = set(), set()
    for e in (srv or {}).get('edits') or []:
        k = str(e.get('k') or '').split('~')[0]
        if k and not k.startswith('s'):
            keys.add(k)
        for t in (e.get('resT') or []) + [e.get('now') or '']:
            if t and len(t) > 6:
                texts.add(' '.join(plain(t).split()))
    return keys, texts


def scan(slug, pages, srv=None, heads=None, skip_perek=(), t0=None, mine_only=False, decos=None, rules='אגה'):
    import build_site as B
    R = Rec(t0 or int(time.time() * 1000))
    pkeys, ptexts = protected_keys(slug, srv) if mine_only else (set(), set())
    stat = {'a1': 0, 'a2': 0, 'a3m': 0, 'a3': 0, 'a3_open': 0, 'c_del': 0, 'c_open': 0, 'e_del': 0, 'e_sp': 0, 'e_open': 0,
            'skipped_michael': 0, 'skipped_perek': 0}
    edits, open_items = [], []

    def skip_unit(p, u):
        if p.get('perek') in skip_perek:
            stat['skipped_perek'] += 1
            return True
        if mine_only:
            for j, l in enumerate(u['l']):
                if 'u%s.%d' % (u['id'], j + 1) in pkeys or ' '.join(plain(l[1]).split()) in ptexts:
                    stat['skipped_michael'] += 1
                    return True
        return False

    flat = [(p, u) for p in pages for u in p['units']]
    # א + ג
    for p, u in flat:
        if u['k'] != 'm' or not ('א' in rules or 'ג' in rules):
            continue
        txt = plain(''.join(l[1] for l in u['l'] if len(l) > 1)).strip()
        if not txt:
            if skip_unit(p, u):
                continue
            stat['c_open'] += 1
            open_items.append({'rule': 'ג', 'daf': p['daf'], 'unit': u['id'], 'label': u.get('mbw') or '',
                               'why': 'תיבת משנה ריקה - לעיון (מחיקה רק כשמאומת שהמשנה כבר הובאה)'})
            continue
        kind, d = head_plan(u)
        if not kind or skip_unit(p, u):
            continue
        es, ht = head_edits(slug, p, u, kind, d, R, heads)
        if es is None:
            stat['a3_open'] += 1
            open_items.append({'rule': 'א', 'daf': p['daf'], 'unit': u['id'], 'label': u.get('mbw') or '',
                               'first': plain(u['l'][0][1])[:120], 'why': 'אין כותרת טבעית ואין הצעה'})
            continue
        if kind in ('a3', 'a3m') and not heads_present(ht, txt):
            stat['a3_open'] += 1
            open_items.append({'rule': 'א', 'daf': p['daf'], 'unit': u['id'], 'first': plain(u['l'][0][1])[:120],
                               'why': 'הצעת המודל אינה מלשון המשנה: ' + ht})
            continue
        stat[kind] += 1
        for e in es:
            e[TAG]['g'] = 'm%s' % u['id']
        edits.extend(es)
    # ה
    items = B._deco_items(pages)
    pos = {}
    for n, it in enumerate(items):
        if it['deco'] and it['j'] is None:
            pos[id(it['u'])] = n
    for i, (p, u) in enumerate(flat):
        if u['k'] != 'hatz' or 'ה' not in rules:
            continue
        n = pos.get(id(u))
        if n is None:
            continue
        what, why = deco_plan(flat, i)
        hd = None
        if not what and decos:
            dv = (decos.get('u%s' % u['id']) or '').strip()
            if dv == 'SPACE':
                what, why = 'sp', 'עיטור בלי שם ראוי לכותרת - נמחק, ונשאר רווח לפני (מודל קל על חלון של שתי יחידות)'
            elif dv.startswith('HEAD:'):
                cand = dv[5:].strip()
                nx = flat[i + 1][1] if i + 1 < len(flat) else None
                if nx is not None and nx['k'] == 'u' and 2 <= len(words(cand)) <= 5 and \
                        heads_present(cand, ' '.join(plain(l[1]) for l in nx['l'] if len(l) > 1)):
                    what, why, hd = 'head', 'עיטור לפני עניין חדש - הוחלף בכותרת נושא מלשון היחידה שאחריו (מודל קל)', cand
        if what and (p.get('perek') in skip_perek):
            stat['skipped_perek'] += 1
            continue
        a, b = B._deco_nb(items, n)
        if not what or not a or not b:
            stat['e_open'] += 1
            open_items.append({'rule': 'ה', 'daf': p['daf'], 'unit': u['id'], 'before': a[-60:], 'after': b[:60],
                               'why': why if what is None else 'עיטור בלי שכן מזוהה'})
            continue
        prv, nxt = side_text(items, n, -1), side_text(items, n, 1)
        ts = R.nt()
        if what == 'head':
            edits.append({'k': 's%d' % ts, 't': ts, 'daf': p['daf'], 'op': 'struct', 'kind': 'hrep', 'texts': [a, b],
                          'res': [['nose', _html.escape(hd, quote=False)]], 'resT': [hd], 'psw': 'נושא',
                          TAG: {'rule': 'ה', 'why': why, 'g': 'h%s' % u['id']}})
            stat['e_head'] = stat.get('e_head', 0) + 1
            continue
        edits.append({'k': 's%d' % ts, 't': ts, 'daf': p['daf'], 'op': 'struct', 'kind': 'hdel',
                      'texts': [a, b], 'res': [], 'resT': [], TAG: {'rule': 'ה', 'why': why, 'g': 'h%s' % u['id']}})
        stat['e_del' if what == 'del' else 'e_sp'] += 1
        if what == 'sp' and nxt and nxt['u']['k'] == 'u' and nxt['j'] is not None:
            nu, j = nxt['u'], nxt['j']
            c = nu['l'][j][0]
            if cls0(c) not in ('sp', 'nose', 'dh', 'mu'):
                h = nu['l'][j][1]
                k = 'u%s.%d' % (nu['id'], j + 1)
                if not (mine_only and k in pkeys):
                    edits.append({'k': '%s~%d' % (k, R.nt()), 'was': plain(h), 'now': plain(h), 'wasH': h, 'nowH': h,
                                  'daf': p['daf'], 'ps': 'sp ' + spacing(c), 'psw': SP_PSW, 'wasP': '',
                                  'ctx': ctx_of(nu['l'], j), TAG: {'rule': 'ה', 'why': 'רווח לפני במקום העיטור', 'g': 'h%s' % u['id']}})
    for e in edits:
        e.setdefault('t', int(str(e['k']).split('~')[-1]) if '~' in str(e['k']) else e.get('t'))
    return edits, open_items, stat


# ---------------------------------------------------------------- בדיקה: החלה על הדפים

def try_apply(slug, pages, edits):
    """מחיל את הרשומות החדשות על עותק של הדפים (אותו קוד כמו הבנייה), ומחזיר את מספר מה שלא אותר."""
    import build_site as B, tempfile
    pg = copy.deepcopy(pages)
    T = tempfile.mkdtemp()
    io.open(os.path.join(T, slug + '.json'), 'w', encoding='utf-8').write(
        json.dumps({'v': 1, 'slug': slug, 'edits': edits}, ensure_ascii=False))
    old = B.EDITS_DIR
    B.EDITS_DIR = T
    qa = []
    try:
        st = B._apply_site_edits(pg, slug, qa)
    finally:
        B.EDITS_DIR = old
    return st, qa, pg


def main():
    import pickle
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', required=True)
    ap.add_argument('--pages-dir', default='')
    ap.add_argument('--heads-dir', default=os.path.join(ROOT, 'data', 'fold', 'p106'))
    ap.add_argument('--skip-perek', default='', help='פרקים שלא נוגעים בהם, מופרדים ב-|')
    ap.add_argument('--skip-daf', default='', help='דפים שלא כותבים בהם (קיפול יבש החזיר אותם), מופרדים בפסיק')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--rules', default='אגה', help='פרומפט 113: רק חלק מן הכללים (למשל ה - עיטורים בלבד)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'data', 'fold', 'p106'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import fold as F
    for slug in a.only.split(','):
        if a.pages_dir and os.path.exists(os.path.join(a.pages_dir, slug + '.pkl')):
            pages = pickle.load(open(os.path.join(a.pages_dir, slug + '.pkl'), 'rb'))
        else:
            import mishna_check as MC
            pages = MC.pages_of(slug, True)
        srv = F.live_doc(slug)
        hp = os.path.join(a.heads_dir, slug + '.heads.json')
        heads = json.load(io.open(hp, encoding='utf-8')) if os.path.exists(hp) else {}
        skip = tuple(x for x in a.skip_perek.split('|') if x)
        dp = os.path.join(a.heads_dir, slug + '.deco.json')
        decos = json.load(io.open(dp, encoding='utf-8')) if os.path.exists(dp) else {}
        edits, opn, st = scan(slug, pages, srv, heads, skip, mine_only=True, decos=decos, rules=a.rules)
        dropped = []
        sd = {x.strip() for x in a.skip_daf.split(',') if x.strip()}
        if sd:
            bad_g = {e[TAG]['g'] for e in edits if e.get('daf') in sd}
            dropped += [e for e in edits if e[TAG]['g'] in bad_g]
            edits = [e for e in edits if e[TAG]['g'] not in bad_g]
        res, qa, _ = try_apply(slug, pages, edits)
        for _round in range(3):
            if not res or not res.get('lost'):
                break
            ok_t = set(res.get('b') or [])
            bad_g = {e[TAG]['g'] for e in edits if e.get('t') not in ok_t}
            dropped += [e for e in edits if e[TAG]['g'] in bad_g]
            edits = [e for e in edits if e[TAG]['g'] not in bad_g]
            res, qa, _ = try_apply(slug, pages, edits)
        for e in dropped:
            opn.append({'rule': e[TAG]['rule'], 'daf': e.get('daf'), 'why': 'לא אותר בהחלה הניסיונית - לא נכתב',
                        'text': (e.get('was') or ' | '.join(e.get('texts') or []))[:120]})
        st['dropped'] = len(dropped)
        st['apply'] = {k: res.get(k) for k in ('n', 'done', 'taken', 'lost')} if res else None
        print(slug, json.dumps(st, ensure_ascii=False))
        rep = {'when': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'slug': slug,
               'stat': st, 'open': opn, 'edits': len(edits)}
        io.open(os.path.join(a.out, slug + '.report.json'), 'w', encoding='utf-8', newline='\n').write(
            json.dumps(rep, ensure_ascii=False, indent=1) + '\n')
        if a.apply and edits:
            if res and res.get('lost'):
                print('  עצירה: %d רשומות לא אותרו בהחלה הניסיונית - לא נכתב' % res['lost'])
                continue
            p = os.path.join(ROOT, 'data', 'edits', slug + '.json')
            doc = json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else {'v': 1, 'slug': slug, 'edits': []}
            have = {json.dumps([e.get('texts'), e.get('was'), e.get('ps')], ensure_ascii=False)
                    for e in doc.get('edits') or [] if e.get(TAG)}
            new = [e for e in edits if json.dumps([e.get('texts'), e.get('was'), e.get('ps')], ensure_ascii=False) not in have]
            doc['edits'] = (doc.get('edits') or []) + new
            io.open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(doc, ensure_ascii=False, indent=1))
            print('  נכתבו לשכבה: %d' % len(new))


if __name__ == '__main__':
    main()
