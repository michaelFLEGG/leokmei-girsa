# -*- coding: utf-8 -*-
"""mech_rules.py - פרומפט 113 (6.12.2026): השכבה המכנית על הספר החי, דרך שכבת העריכות והקיפול.

אותם כללים בדיוק כמו SKC.mechFix (tools/sakem_core.js, הצעות סכם), על ה-HTML של היחידות:
  א. סוגריים מרובעים: כל טווח "[...]" בשורה (כולל הסוגריים) - <i class="hs"> (בוורד: "הסבר", ובתיבת משנה "הסבר במשנה"
     לפי ההקשר הקיים - הקיפול מתרגם). בתוך פסוק (ps) ולשון הגמרא בשורה (kt) - לא נוגעים. הדגשה (b) או סגנון שעוטף את
     הסוגר כולו (אמורא, תנא, ד"ה) נבלע. סגנון שנפתח בתוך הסוגר (שם אמורא) נשאר, והטקסט שסביבו בהסבר (פיצול לריצות).
     סוגר שלא נסגר באותה שורה - לא נוגעים, ונרשם. כבר בהסבר - לא מוסיפים. סוגריים עגולים ומסולסלים - לא נוגעים.
     הטקסט הנקי של השורה אינו משתנה באות אחת (נבדק לכל שורה).
  ב. עיטור לפני כותרת ושאר כללי p106 (כותרת משנה, תיבת משנה ריקה) - tools/p106_rules.py (כלל כתוב פעם אחת), --p106.
  ג. ד"ה וכותרת בסדר הפוך בספר - אין בשכבה פעולת החלפת יחידות, ולכן נרשם בדוח בלבד (mech_audit.py סופר).

לא נוגעים: יחידה שיש לה עריכה בשכבה (שרת או מאגר), יחידה שבהצעת סכם שעוד לא הוכרעה או בעבודה, בבא בתרא פרקים ג-י
(מיכאל עובד בהם), מסכת נעולה בהגירה (.locks/p51-<מסכת>.lock).

    python tools/mech_rules.py --only eruvin [--apply] [--p106]
    python tools/mech_rules.py --all [--apply]
"""
import argparse, html as _html, io, json, os, re, sys, time, datetime, pickle, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
TAG = 'p113'

KEEP = {'am', 'ps', 'tn', 'dm', 'ns', 'mf', 'kt', 'ot'}
SKIP = {'ps', 'kt'}
TOK = re.compile(r'<(/?)([a-zA-Z]+)([^>]*)>|([^<]+)')


def plain(h):
    return _html.unescape(re.sub(r'<[^>]+>', '', h or '')).replace('\xa0', ' ')


def toks(h):
    """[(תו, מחסנית מחלקות)] או None כשיש בשורה תגית שאינה i / b / br."""
    out, st = [], []
    for m in TOK.finditer(h or ''):
        if m.group(4) is not None:
            for ch in _html.unescape(m.group(4)):
                out.append([ch, list(st)])
            continue
        close, tag, at = m.group(1), m.group(2).lower(), m.group(3) or ''
        if tag == 'br':
            out.append(['\n', list(st)])
            continue
        if tag not in ('i', 'b'):
            return None
        if close:
            if not st:
                return None
            st.pop()
            continue
        cm = re.search(r'class\s*=\s*"([^"]*)"', at)
        st.append('b' if tag == 'b' else (cm.group(1).strip() if cm else ''))
    if st:
        return None
    return out


def ser(T):
    out, cur = '', []
    for ch, st in T:
        k = 0
        while k < len(cur) and k < len(st) and cur[k] == st[k]:
            k += 1
        while len(cur) > k:
            out += '</i>'
            cur.pop()
        while len(cur) < len(st):
            out += '<i class="%s">' % st[len(cur)]
            cur.append(st[len(cur)])
        out += '<br>' if ch == '\n' else _html.escape(ch, quote=True)
    out += '</i>' * len(cur)
    return out


def brk_html(h):
    """מחזיר (HTML חדש, מספר טווחים שהוקטנו, מספר סוגרים פתוחים, רשימת טווחים)."""
    T = toks(h)
    if T is None:
        return h, 0, (1 if '[' in plain(h) else 0), []
    n, opn, lst, i = 0, 0, [], 0
    while i < len(T):
        if T[i][0] != '[':
            i += 1
            continue
        outer = T[i][1]
        d, j = 0, i + 1
        while j < len(T):
            if T[j][0] == '[':
                d += 1
            elif T[j][0] == ']':
                if not d:
                    break
                d -= 1
            j += 1
        if j >= len(T):
            if 'hs' not in outer:
                opn += 1
            i += 1
            continue
        if any(x in SKIP for x in outer):
            i = j + 1
            continue

        def ok(st):
            return [x for x in st if x != 'b' and not (x in KEEP and x in outer)]
        need = False
        for q in range(i, j + 1):
            s0 = ok(T[q][1])
            if T[q][0].strip() and 'hs' not in s0 and not any(x in KEEP for x in s0):
                need = True
        if not need:
            i = j + 1
            continue
        for q in range(i, j + 1):
            s1 = ok(T[q][1])
            T[q][1] = s1 if ('hs' in s1 or any(x in KEEP for x in s1)) else s1 + ['hs']
        lst.append(''.join(c for c, _ in T[i:j + 1]))
        n += 1
        i = j + 1
    if not n:
        return h, 0, opn, []
    nh = ser(T)
    if plain(nh) != plain(h):
        return h, 0, opn + 1, []
    return nh, n, opn, lst


def ctx_of(lines, i):
    b = plain(lines[i - 1][1])[-40:] if i > 0 else ''
    a = plain(lines[i + 1][1])[:40] if i + 1 < len(lines) else ''
    return {'b': b, 'a': a}


def layer_keys(slug, srv):
    import p106_rules as P
    docs = [srv or {}]
    rp = os.path.join(ROOT, 'data', 'edits', slug + '.json')
    if os.path.exists(rp):
        docs.append(json.load(io.open(rp, encoding='utf-8')))
    keys, texts = set(), set()
    for d in docs:
        k, t = P.protected_keys(slug, d)
        keys |= k
        texts |= t
    return keys, texts


def pending_ids(slug):
    """מזהי יחידות שבהצעות סכם שעוד לא הוכרעו (או בעבודה) - לא נוגעים בהן, כדי שההצעה לא תתיישן."""
    ids = set()
    D = os.path.join(ROOT, 'data', 'sakem')
    for f in glob.glob(os.path.join(D, 'out', slug + '-*.json')):
        if f.endswith('.old.json'):
            continue
        try:
            o = json.load(io.open(f, encoding='utf-8'))
        except Exception:
            continue
        dp = os.path.join(D, 'decisions', str(o.get('jid')) + '.json')
        dec = (json.load(io.open(dp, encoding='utf-8')).get('dec') or {}) if os.path.exists(dp) else {}
        for it in o.get('items') or []:
            if o.get('status') == 'work' or (not dec.get(it.get('iid')) and not it.get('nochange')):
                ids.update(int(x) for x in it.get('ids') or [])
        if o.get('status') == 'work':
            for p in o.get('plan') or []:
                ids.update(range(int(p.get('from') or 0), int(p.get('to') or 0) + 1))
    return ids


def skip_perek(slug):
    return {'bava-batra': {'פרק ' + x for x in 'שלישי רביעי חמישי שישי שביעי שמיני תשיעי עשירי'.split()}}.get(slug, set())


def scan_brk(slug, pages, srv, t0=None):
    keys, texts = layer_keys(slug, srv)
    pend = pending_ids(slug)
    sp = skip_perek(slug)
    t = t0 or int(time.time() * 1000)
    edits, opn = [], []
    st = {'lines': 0, 'spans': 0, 'open': 0, 'skip_layer': 0, 'skip_pending': 0, 'skip_perek': 0, 'skip_tags': 0}
    for p in pages:
        for u in p['units']:
            if u.get('k') not in ('u', 'm'):
                continue
            L = u.get('l') or []
            hits = []
            for j, l in enumerate(L):
                if len(l) < 2 or '[' not in (l[1] or ''):
                    continue
                nh, n, o, lst = brk_html(l[1])
                if o:
                    st['open'] += o
                    opn.append({'daf': p['daf'], 'key': 'u%s.%d' % (u['id'], j + 1), 'text': plain(l[1])[:120],
                                'why': 'סוגר שלא נסגר בשורה או תגית לא מוכרת - לא נוגעים'})
                if n:
                    hits.append((j, nh, n, lst))
            if not hits:
                continue
            why = None
            if p.get('perek') in sp:
                why = 'skip_perek'
            elif u['id'] in pend:
                why = 'skip_pending'
            else:
                for j, l in enumerate(L):
                    if 'u%s.%d' % (u['id'], j + 1) in keys or (len(l) > 1 and ' '.join(plain(l[1]).split()) in texts):
                        why = 'skip_layer'
                        break
            if why:
                st[why] += len(hits)
                for j, nh, n, lst in hits:
                    opn.append({'daf': p['daf'], 'key': 'u%s.%d' % (u['id'], j + 1), 'text': plain(L[j][1])[:120], 'why': why})
                continue
            for j, nh, n, lst in hits:
                t += 1
                h = L[j][1]
                edits.append({'k': 'u%s.%d~%d' % (u['id'], j + 1, t), 't': t, 'was': plain(h), 'now': plain(nh), 'wasH': h, 'nowH': nh,
                              'daf': p['daf'], 'wasP': '', 'ctx': ctx_of(L, j),
                              TAG: {'rule': 'סוגריים', 'n': n, 'spans': [x[:60] for x in lst[:4]], 'g': 'u%s.%d' % (u['id'], j + 1)}})
                st['lines'] += 1
                st['spans'] += n
    return edits, opn, st


def load_pages(slug, cache):
    if cache:
        f = os.path.join(cache, slug + '.pkl')
        if os.path.exists(f):
            return pickle.load(open(f, 'rb'))
    import mishna_check as MC
    pages = MC.pages_of(slug, True)
    if cache:
        os.makedirs(cache, exist_ok=True)
        pickle.dump(pages, open(os.path.join(cache, slug + '.pkl'), 'wb'))
    return pages


def write_layer(slug, edits):
    p = os.path.join(ROOT, 'data', 'edits', slug + '.json')
    doc = json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else {'v': 1, 'slug': slug, 'edits': []}
    have = {(e.get('k') or '').split('~')[0] for e in doc.get('edits') or [] if e.get(TAG)}
    new = [e for e in edits if e['k'].split('~')[0] not in have]
    doc['edits'] = (doc.get('edits') or []) + new
    io.open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(doc, ensure_ascii=False, indent=1))
    return len(new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--cache', default='')
    ap.add_argument('--out', default=os.path.join(ROOT, 'data', 'fold', 'p113'))
    a = ap.parse_args()
    import fold as F, p106_rules as P
    book = json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8'))
    slugs = book['slugs'] if a.all else [s for s in a.only.split(',') if s]
    os.makedirs(a.out, exist_ok=True)
    tot = {}
    for slug in slugs:
        if os.path.exists(os.path.join(ROOT, '.locks', 'p51-%s.lock' % slug)):
            print(slug, 'נעולה בהגירה - מדולגת')
            continue
        pages = load_pages(slug, a.cache)
        srv = F.live_doc(slug)
        edits, opn, st = scan_brk(slug, pages, srv)
        res, qa, _ = P.try_apply(slug, pages, edits) if edits else (None, [], None)
        dropped = []
        for _r in range(3):
            if not res or not res.get('lost'):
                break
            okt = set(res.get('b') or [])
            dropped += [e for e in edits if e.get('t') not in okt]
            edits = [e for e in edits if e.get('t') in okt]
            res, qa, _ = P.try_apply(slug, pages, edits) if edits else (None, [], None)
        for e in dropped:
            opn.append({'daf': e['daf'], 'key': e['k'].split('~')[0], 'text': e['was'][:120], 'why': 'לא אותר בהחלה הניסיונית - לא נכתב'})
        st['dropped'] = len(dropped)
        st['apply'] = {k: res.get(k) for k in ('n', 'done', 'taken', 'lost')} if res else None
        tot[slug] = st
        print(slug, json.dumps(st, ensure_ascii=False))
        rep = {'when': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'slug': slug,
               'stat': st, 'open': opn, 'edits': len(edits)}
        io.open(os.path.join(a.out, slug + '.report.json'), 'w', encoding='utf-8', newline='\n').write(
            json.dumps(rep, ensure_ascii=False, indent=1) + '\n')
        if a.apply and edits:
            if res and res.get('lost'):
                print('  עצירה: רשומות לא אותרו בהחלה הניסיונית - לא נכתב')
                continue
            print('  נכתבו לשכבה:', write_layer(slug, edits))
    return tot


if __name__ == '__main__':
    main()
