import json, html, re, collections, sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from styles_map import MISHNA_CS_NAMES, MISHNA_CS_BY_CLASS,  ROLE, CS, MISSING_FONTS, hatz_kind, role_of, STAR_CHARS
from styles_map import MISHNA_RAISE_PT, TANAI_BELOW_PT, HS_BELOW_PT
# סמן החץ שוורד מציב במסגרת צפה ליד שורה. אינו תוכן.
ARROW = chr(0x25c4)
MU_CH = chr(0x25c6)   # פרומפט 53: סימן המעוין (◆) - בוורד חלון שכל תוכנו התו הזה
# העיטור האחיד של החציצה: שלוש כוכביות, שגופן וילנא הופך בליגטורת rlig
# לעיטור האמצעי - בדיוק כפי שנראה בסוכה. כל חציצה מוצגת כך, בכל מספר
# כוכביות שנכתב בוורד (הכרעת בעל הפרויקט, 28.9.2026: אחידות). הנתונים
# עצמם אינם משתנים: זו תצוגה בלבד.
HATZ_HTML = '***'
# עד כמה חלונות כותרת שאין תחתיהם טקסט נערמים בחלון אחד. מעבר לזה זהו
# אינדקס ולא חלון (בכתובות: 106 מסגרות "ב:1", "ג:3" בסוף הקובץ), והוא
# מדווח ואינו מוצג.
STACK_MAX = 4
# עד כמה ציוני דף ריקים רצופים מצטרפים כטווח לציון שאחריהם. שרשרת ארוכה
# מזה היא אינדקס דפים שכתוב בקובץ (ביבמות: מאה ציונים רצופים), ואינה
# עמודים ריקים.
DAF_RANGE_MAX = 3
import match_sources
import perush_store
import font_ink
import nikud_mishna
import mishna_box
import mishna_guard
MISSING_FONTS_REV={v:k for k,v in MISSING_FONTS.items()}

# ---------------------------------------------------------------- ו4
EDITS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         'data', 'edits')



# פרומפט 67 א (19.11.2026): קולופון של ספריא אינו דיבור תוס' ואינו נכנס כפריט: "הדרן עלך...", "סליקו תוספות...",
# "סליק/סליקא מסכת...", "תם ונשלם". "סליקו נפשייכו" (גיטין) הוא דיבור אמיתי ואינו נוגע כאן.
import re as _re_col
_TOS_COLOPHON=_re_col.compile(r'^\s*(הדרן\b|הדרן|סליקו\s+תוספ|סליקא?\s+מסכת|סליק\s+מסכת|תם\s+ונשלם)')
def is_tos_colophon(dh):
  return bool(_TOS_COLOPHON.match(str(dh or '').strip()))

def _slots(pages):
    """כל המקומות הניתנים לעריכה, באותו סדר ובאותם מפתחות שבדפדפן."""
    out = []
    for pi, p in enumerate(pages):
        for u in p['units']:
            def add(kk, holder, key, u=u):
                out.append({'pi': pi, 'daf': p['daf'], 'k': 'u%s%s' % (u['id'], kk),
                            'holder': holder, 'key': key, 'unit': u})
            if u['k'] == 'u':
                if u.get('a'): add('.0', u, 'a')
                for i, l in enumerate(u['l']): add('.%d' % (i + 1), l, 1)
            elif u['k'] == 'm':
                for i, l in enumerate(u['l']): add('.%d' % (i + 1), l, 1)
                if u.get('mbw'): add('.mb', u, 'mbw')      # תווית "משנה ג" (מסגרת הצד)
            elif u['k'] in ('dh', 'nose'):
                add('.0', u, 'a')
            if u['k'] != 'u' and u.get('w'): add('.w', u, 'w')
    return out


def _mishna_line(pages, s, h):
    """שורת משנה (ps='mi', 6.11.2026): השורה האחרונה של יחידת גוף, שמיד אחריה תיבת משנה,
    עוברת לראש התיבה. יחידה שהתרוקנה (בלי שורות ובלי חלון) יורדת. מחזיר את המפתח החדש,
    או None כשהשורה אינה במקום כזה (ואז התיקון נאמר כתלוש ואינו מוחל בשקט)."""
    u = s.get('unit')
    if not u or u.get('k') != 'u' or not isinstance(s['key'], int) or not u['l'] or u['l'][-1] is not s['holder']:
        return None
    flat = [(pi, p, x) for pi, p in enumerate(pages) for x in p['units']]
    i = next((j for j, (_, _, x) in enumerate(flat) if x is u), None)
    if i is None or i + 1 >= len(flat) or flat[i + 1][2].get('k') != 'm':
        return None
    m = flat[i + 1][2]
    u['l'].pop()
    m['l'].insert(0, ['b0 a0', h])
    if not u['l'] and not (u.get('a') or '').strip():
        flat[i][1]['units'].remove(u)
    return 'u%s.1' % m['id']


import punct_norm as _punct


import functools as _ft


def _bare(h):
    # פרומפט 44: שמור לפי הטקסט (פונקציה טהורה). קלט שאינו מחרוזת - כמו קודם, בלי שמירה
    return _bare_c(h) if isinstance(h, str) else _bare0(h)


@_ft.lru_cache(maxsize=400000)
def _bare_c(h):
    return _bare0(h)


def _bare0(h):
    return html.unescape(re.sub('<[^>]+>', '', h or ''))


def _wn(t):
    return _wn_c(t) if isinstance(t, str) else _wn0(t)


@_ft.lru_cache(maxsize=400000)
def _wn_c(t):
    return _wn0(t)


def _wn0(t):
    """השוואת טקסט של תיקון מול הוורד: רווח קשיח (nbsp) ורצפי רווחים נחשבים רווח אחד,
    והשוליים נחתכים. הדפדפן רושם nbsp בסוף פסקה, והוורד רווח רגיל; בלי הנרמול הזה
    התיקון נחשב תלוש ולא הוחל - בשקט, בכל בנייה."""
    # 6.11.2026: גם הפיסוק האחיד (; -> נקודה, מקף ארוך, רווח לפני נקודה) אינו מפריד: הדף מוצג
    # בפיסוק האחיד והוורד עדיין לא, ותיקון שנעשה על הדף חייב להיות מאותר בוורד ולהפך.
    return _punct.text(re.sub(r'\s+', ' ', t or '').strip())


def _norm_h(h):
    """צורה קנונית של HTML להשוואה: ללא ישויות, ציטוט אחיד ורווחים מכווצים."""
    h = html.unescape(h or '').replace("'", '"')
    return _punct.text(re.sub(r'\s+', ' ', h).strip())


def _daf_key(d):
    # פרומפט 44: נקרא עשרות מיליוני פעמים בהחלת שכבה גדולה. שמור לפי המחרוזת
    return _daf_key_c(d) if isinstance(d, str) else _daf_key0(d)


@_ft.lru_cache(maxsize=20000)
def _daf_key_c(d):
    return _daf_key0(d)


def _daf_key0(d):
    V = {'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,
         'ל':30,'מ':40,'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400}
    if not d: return None
    t = d.strip(); am = 1 if t.endswith(':') else 0
    n = sum(V.get(c, 0) for c in re.sub(r'[.:"\'\u05f3\u05f4]', '', t))
    return n * 2 + am if n else None


@_ft.lru_cache(maxsize=400000)
def _wnb(h):
    """_wn(_bare(h)) שמור לפי ה-HTML (פרומפט 44). נמדד: בהחלת שכבה של אלפי עריכות כל שינוי
    מבנה סרק את כל שורות המסכת וניקה כל אחת מחדש, וזה לבדו לקח את רוב זמן הבנייה."""
    return _wn(_bare(h))


@_ft.lru_cache(maxsize=400000)
def _wnc(t):
    return _wn(t)


def _find_run(pages, texts, daf):
    """רצף פסקאות סמוכות ביחידה אחת שנוסחן הוא texts. דורש ייחוד, ובריבוי
    מופעים מצומצם לדף אחד לכל צד. לא נמצא יחיד - מוחזר None, ולעולם לא
    ניחוש: פיצול או איחוי שנופל על פסקה זרה הורס שתי פסקאות בבת אחת."""
    hits = []
    want = [_wnc(t) for t in texts]
    for p in pages:
        for u in p['units']:
            if u['k'] not in ('u', 'm'):
                continue
            L = u['l']
            for i in range(len(L) - len(texts) + 1):
                if all(_wnb(L[i + j][1]) == want[j] for j in range(len(texts))):
                    hits.append((u, i, p['daf']))
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1 and daf:
        k0 = _daf_key(daf)
        near = [h for h in hits
                if k0 is not None and _daf_key(h[2]) is not None
                and abs(_daf_key(h[2]) - k0) <= 1]
        if len(near) == 1:
            return near[0]
    return None



# ------------------------------------------------ עיטור (***): מחיקה והחלפה בכותרת
# מנה 2, 7.10.2026. הרשומה: kind=hdel|hrep, texts=[הפסקה שלפני העיטור, הפסקה שאחריו],
# ועבור hrep: res=[[head, HTML]], resT=[נוסח], t = מזהה היחידה החדשה.
# העיטור הוא יחידה משלו (k=hatz) או שורה בתוך משנה (['hatz', ...]). הפסקאות השכנות הן
# הפריטים הקרובים ביותר שאינם עיטור, בכל צד.
def _deco_items(pages):
    items = []
    for p in pages:
        for u in p['units']:
            k = u['k']
            if k == 'hatz':
                items.append({'t': '', 'deco': True, 'p': p, 'u': u, 'j': None})
            elif k in ('u', 'm'):
                for j, x in enumerate(u['l']):
                    if x[0] == 'hatz':
                        items.append({'t': '', 'deco': True, 'p': p, 'u': u, 'j': j})
                    else:
                        items.append({'t': _wn(_bare(x[1])), 'deco': False, 'p': p, 'u': u, 'j': j})
            elif _bare(u.get('a') or ''):
                items.append({'t': _wn(_bare(u['a'])), 'deco': False, 'p': p, 'u': u, 'j': None})
    return items


def _deco_nb(items, i):
    a = next((items[k]['t'] for k in range(i - 1, -1, -1) if not items[k]['deco']), '')
    b = next((items[k]['t'] for k in range(i + 1, len(items)) if not items[k]['deco']), '')
    return a, b


def _deco_find(pages, e):
    texts = e.get('texts') or []
    if len(texts) != 2:
        return None
    w0, w1 = _wn(texts[0]), _wn(texts[1])
    items = _deco_items(pages)
    hits = [it for i, it in enumerate(items) if it['deco'] and _deco_nb(items, i) == (w0, w1)]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1 and e.get('daf'):
        k0 = _daf_key(e['daf'])
        near = [h for h in hits if k0 is not None and _daf_key(h['p']['daf']) is not None
                and abs(_daf_key(h['p']['daf']) - k0) <= 1]
        if len(near) == 1:
            return near[0]
    return None


def _deco_find_loose(pages, e):
    """פרומפט 33 (12.11.2026): עוגן רופף למחיקת עיטור. בשבת פרק ד שלוש מחיקות עיטור של המנהל נשארו תלושות
    (העיטור נשאר באתר, ובדפדפן שלו לא): הסדר שבין הכותרת החדשה, העיטור והשורה שאחריו נקבע בדפדפן אחרת מן הבנייה,
    ולכן אחד משני השכנים לא נמצא. כאן די בשכן אחד זהה (שורה של 8 תווים ומעלה), בטווח דף אחד לכל צד, ובהתאמה
    יחידה. רק כשהעיטור לא נמחק כבר (_deco_done) - ראו _deco_apply."""
    texts = e.get('texts') or []
    if len(texts) != 2:
        return None
    w0, w1 = _wn(texts[0]), _wn(texts[1])
    k0 = _daf_key(e.get('daf'))
    if k0 is None:
        return None
    items = _deco_items(pages)
    hits = []
    for i, it in enumerate(items):
        if not it['deco']:
            continue
        k = _daf_key(it['p']['daf'])
        if k is None or abs(k - k0) > 1:
            continue
        a, b = _deco_nb(items, i)
        # כותרת צד שנלקחה מפתח השורה שאחרי העיטור (ריב"י ישב לפני רבי, ואף... - ואף...): השכן שבבנייה הוא סופו של השכן שנרשם
        if (len(w0) >= 8 and a == w0) or (len(w1) >= 8 and b == w1) or (len(b) >= 20 and w1.endswith(b)):
            hits.append(it)
    return hits[0] if len(hits) == 1 else None


def _deco_apply(pages, e):
    it = _deco_find(pages, e)
    if it is None and e.get('kind') == 'hdel' and not _deco_done(pages, e):
        it = _deco_find_loose(pages, e)
    if it is None:
        return False
    u, p = it['u'], it['p']
    if it['j'] is not None:
        if e.get('kind') == 'hrep':
            return False                       # בתוך משנה: רק מחיקה
        u['l'].pop(it['j'])
        u.pop('lv', None)
        return True
    if e.get('kind') == 'hdel':
        p['units'].remove(u)
        return True
    res = e.get('res') or []
    if not res or not res[0] or res[0][0] not in ('nose', 'dh'):
        return False
    nu = {'k': res[0][0], 'a': res[0][1], 'l': [], 'id': e['t'], 's': 'prop' if e.get('cl') else ''}
    p['units'][p['units'].index(u)] = nu
    return True


def _deco_done(pages, e):
    texts = e.get('texts') or []
    if len(texts) != 2:
        return False
    w0, w1 = _wn(texts[0]), _wn(texts[1])
    mid = [_wn((e.get('resT') or [''])[0])] if e.get('kind') == 'hrep' else []
    items = _deco_items(pages)
    for i in range(len(items) - len(mid) - 1):
        seq = items[i:i + len(mid) + 2]
        if any(x['deco'] for x in seq):
            continue
        if [x['t'] for x in seq] == [w0] + mid + [w1]:
            return True
    return False


# ------------------------------------------------ כותרת צד (Ctrl+נקודה)
# מילה (או פסקה) הופכת לחלון כותרת במסילה הימנית. הרשומה:
#   texts=[נוסח הפסקה שהיה]
#   res=[[סגנון, גוף אחרי החיתוך (ריק אם הפסקה כולה)], [HTML של החלון],
#        [היסט החיתוך בנוסח שהיה, אורכו]]
#   resT=[נוסח הגוף, נוסח החלון]
# החלון נכנס לפני הפסקה: בראש היחידה הוא נערם על החלון הקיים, ובאמצעה
# הוא פותח יחידה חדשה (בדיוק כפי שוורד מחלק יחידות). מזהה היחידה החדשה
# הוא זמן הרשומה, כדי שהדפדפן והבנייה יגזרו אותו זהה.
def _page_of(pages, u):
    for p in pages:
        for n, v in enumerate(p['units']):
            if v is u:
                return p, n
    return None, None


def _wkey(u):
    return 'a' if u['k'] == 'u' else 'w'


def _fold_empty(p, u):
    """יחידה שלא נשאר בה גוף אינה נשארת שורה לבנה: חלונה נערם מעל החלון
    של היחידה שאחריה, כפי שהבנייה עושה לחלון שאין תחתיו טקסט."""
    if u['l']:
        return
    n = next((i for i, v in enumerate(p['units']) if v is u), None)
    w = u.get(_wkey(u)) or ''
    if n is None or not w or n + 1 >= len(p['units']):
        return
    nx = p['units'][n + 1]
    nk = _wkey(nx)
    nx[nk] = w + ('<br>' + nx[nk] if nx.get(nk) else '')
    del p['units'][n]


def _side_apply(pages, e):
    texts = e.get('texts') or []
    res = e.get('res') or []
    hit = _find_run(pages, texts, e.get('daf'))
    if hit is None or len(res) < 2:
        return False
    u, i, _ = hit
    p, n = _page_of(pages, u)
    L = u['l']
    body = [res[0][0], res[0][1]] if res[0] and res[0][1] else None
    k = _wkey(u)
    if i == 0:
        if body:
            L[0] = body
        else:
            L.pop(0)
        u[k] = (u[k] + '<br>' if u.get(k) else '') + res[1][0]
        tgt = u
    else:
        nu = dict(u)
        nu.pop('lv', None)
        nu.pop('mn', None)
        nu.pop('mnh', None)
        nu['id'] = e['t']
        nu['l'] = ([body] if body else []) + L[i + 1:]
        nu[k] = res[1][0]
        if u['k'] == 'm':
            nu['a'] = ''
        u['l'] = L[:i]
        p['units'].insert(n + 1, nu)
        tgt = nu
    u.pop('lv', None)
    _fold_empty(p, tgt)
    return True


def _side_done(pages, e):
    rt = e.get('resT') or []
    if len(rt) < 2:
        return False
    for p in pages:
        for u in p['units']:
            if u['k'] not in ('u', 'm'):
                continue
            if _wn(rt[1]) in [_wn(_bare(x)) for x in (u.get(_wkey(u)) or '').split('<br>')]:
                if not rt[0] or (u['l'] and _wn(_bare(u['l'][0][1])) == _wn(rt[0])):
                    return True
    return False


def _find_win_unit(pages, win_t, next_t, daf):
    hits = []
    for p in pages:
        for u in p['units']:
            if u['k'] not in ('u', 'm'):
                continue
            w = u.get(_wkey(u)) or ''
            if not w or _wn(_bare(w.split('<br>')[-1])) != _wn(win_t):
                continue
            if _wn(_bare(u['l'][0][1]) if u['l'] else '') != _wn(next_t):
                continue
            hits.append((u, p['daf']))
    if len(hits) == 1:
        return hits[0][0]
    if len(hits) > 1 and daf:
        k0 = _daf_key(daf)
        near = [h for h in hits if k0 is not None and _daf_key(h[1]) is not None
                and abs(_daf_key(h[1]) - k0) <= 1]
        if len(near) == 1:
            return near[0][0]
    return None


def _unside_apply(pages, e):
    t = e.get('texts') or []
    res = e.get('res') or []
    if len(t) < 2 or not res:
        return False
    u = _find_win_unit(pages, t[0], t[1], e.get('daf'))
    if u is None:
        return False
    p, n = _page_of(pages, u)
    k = _wkey(u)
    lines = u[k].split('<br>')
    lines.pop()
    u[k] = '<br>'.join(lines)
    u['l'].insert(0, [res[0][0], res[0][1]])
    u.pop('lv', None)
    if not u[k] and n and p['units'][n - 1]['k'] == u['k'] and u['k'] in ('u', 'm'):
        pv = p['units'][n - 1]
        pv['l'] = pv['l'] + u['l']
        pv.pop('lv', None)
        del p['units'][n]
    return True


def _unside_done(pages, e):
    t = e.get('texts') or []
    return bool(t) and _find_run(pages, [t[0]] + ([t[1]] if len(t) > 1 and t[1] else []),
                                 e.get('daf')) is not None


# ------------------------------------------------ Delete על שורה שיש לה כותרת צד (25.10.2026)
# הכותרת נמחקת (לא חוזרת לגוף) והשורה מתאחה לקודמת. זהה ל-usmData שבדפדפן:
#   texts=[עליונה, תחתונה, ...כותרות שנמחקו]
#   res=[[סגנון העליונה, HTML מאוחד], [HTML הכותרות שנמחקו], ['up'|'down']]
#   resT=[נוסח מאוחד]
# up: המאוחדת ביחידה העליונה (ובאותו עמוד, בלי מוגן ביניהן - יחידה אחת);
# down: ביחידה התחתונה, ששומרת את ציון הדף, מספר המשנה וכותרת "גופא" / "ת"ר".
_MBF = ('mbw', 'mbi', 'mp', 'mb', 'mbc', 'mbh', 'mbn')


def _usm_find(pages, e):
    t = e.get('texts') or []
    if len(t) < 2:
        return None
    gone = [_wn(_bare(x)) for x in ((e.get('res') or [None, []])[1] or [])]
    flat = [(pi, u) for pi, p in enumerate(pages) for u in p['units']]
    hits = []
    for n in range(1, len(flat)):
        (pa, P), (pb, U) = flat[n - 1], flat[n]
        if U['k'] not in ('u', 'm') or P['k'] != U['k'] or not U['l'] or not P['l']:
            continue
        if _wn(_bare(U['l'][0][1])) != _wn(t[1]) or _wn(_bare(P['l'][-1][1])) != _wn(t[0]):
            continue
        w = [_wn(_bare(x)) for x in (U.get(_wkey(U)) or '').split('<br>')]
        if not all(g in w for g in gone):
            continue
        hits.append(((pa, P), (pb, U), pages[pb]['daf']))
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1 and e.get('daf'):
        k0 = _daf_key(e['daf'])
        near = [h for h in hits if k0 is not None and _daf_key(h[2]) is not None
                and abs(_daf_key(h[2]) - k0) <= 1]
        if len(near) == 1:
            return near[0]
    return None


def _usm_apply(pages, e):
    hit = _usm_find(pages, e)
    res = e.get('res') or []
    if hit is None or not res or not res[0]:
        return False
    (pa, P), (pb, U), _ = hit
    where = ((res[2] if len(res) > 2 else None) or ['up'])[0]
    k = _wkey(U)
    lines = [x for x in (U.get(k) or '').split('<br>') if _bare(x).strip()]
    for g in [_wn(_bare(x)) for x in (res[1] if len(res) > 1 else [])]:
        j = next((i for i, x in enumerate(lines) if _wn(_bare(x)) == g), None)
        if j is not None:
            lines.pop(j)
    U[k] = '<br>'.join(lines)
    m = [res[0][0], res[0][1]]
    uA, uB = pages[pa]['units'], pages[pb]['units']
    if where == 'down':
        P['l'].pop()
        U['l'][0] = m
        if not P['l']:
            pw = P.get(_wkey(P)) or ''
            if _bare(pw).strip():
                U[k] = pw + ('<br>' + U[k] if U[k] else '')
            if P.get('mbw') and not U.get('mbw'):
                for f in _MBF:
                    if f in P:
                        U[f] = P[f]
            if P.get('ref') and not U.get('ref'):
                U['ref'] = P['ref']
                if P.get('rs'):
                    U['rs'] = P['rs']
            uA.remove(P)
    else:
        P['l'][-1] = m
        U['l'].pop(0)
        if pa == pb and not _bare(U.get(k) or '').strip() and not U.get('mbw'):
            P['l'] = P['l'] + U['l']
            uB.remove(U)
        elif not U['l']:
            uB.remove(U)
    P.pop('lv', None)
    U.pop('lv', None)
    return True


def _usm_done(pages, e):
    r = _wn((e.get('resT') or [''])[0])
    return bool(r) and any(u['k'] in ('u', 'm') and any(_wn(_bare(x[1])) == r for x in u['l'])
                           for p in pages for u in p['units'])


# ------------------------------------------------ כותרות: פיצול ואיחוי (5.10.2026)
# hsplit: כותרת (nose/dh) לשתיים. res=[[סוג הכותרת, HTML הראשון],
#   [מחלקת גוף, HTML השני]], texts=[נוסח הכותרת שהיה], resT=[שני הנוסחים].
#   החלק השני נעשה יחידת גוף חדשה, מזהה = זמן הרשומה (כמו בדפדפן).
# hmerge: כותרת עם שכנה (פסקה או כותרת): texts=[עליון, תחתון], res=[[סגנון, HTML מאוחד]].
def _is_head(u):
    return u['k'] in ('dh', 'nose')


def _pick_h(hits, daf):
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1 and daf:
        k0 = _daf_key(daf)
        near = [h for h in hits if k0 is not None and _daf_key(h[0]['daf']) is not None
                and abs(_daf_key(h[0]['daf']) - k0) <= 1]
        if len(near) == 1:
            return near[0]
    return None


def _hsplit_apply(pages, e):
    texts, res = e.get('texts') or [], e.get('res') or []
    if len(texts) != 1 or len(res) < 2:
        return False
    hits = [(p, u) for p in pages for u in p['units']
            if _is_head(u) and _wn(_bare(u['a'])) == _wn(texts[0])]
    hit = _pick_h(hits, e.get('daf'))
    if hit is None:
        return False
    p, u = hit
    u['a'] = res[0][1]
    u.pop('lv', None)
    nu = {'k': 'u', 'a': '', 'l': [[res[1][0], res[1][1]]], 'id': e['t']}
    if u.get('ref'):
        nu['ref'] = u['ref']
    p['units'].insert(p['units'].index(u) + 1, nu)
    return True


def _hsplit_done(pages, e):
    rt = e.get('resT') or []
    if len(rt) < 2:
        return False
    for p in pages:
        us = p['units']
        for i, u in enumerate(us[:-1]):
            if _is_head(u) and _wn(_bare(u['a'])) == _wn(rt[0]):
                nx = us[i + 1]
                if nx['k'] in ('u', 'm') and nx['l'] and _wn(_bare(nx['l'][0][1])) == _wn(rt[1]):
                    return True
    return False


def _h_hosts(u, last):
    """המארחים של יחידה בקצה אחד: כותרת, או הפסקה האחרונה/הראשונה בגוף."""
    out = []
    if _is_head(u):
        out.append(('head', None))
    if u['k'] in ('u', 'm') and u['l']:
        out.append(('p', len(u['l']) - 1 if last else 0))
    return out


def _h_html(u, kind, i):
    return u['a'] if kind == 'head' else u['l'][i][1]


def _hmerge_apply(pages, e):
    texts, res = e.get('texts') or [], e.get('res') or []
    if len(texts) != 2 or not res:
        return False
    hits = []
    # 17.11.2026: גם מעבר לגבול דף - רק כותרת שפותחת את הדף שלה וכשנשאר בו עוד (כמו hMerge בדפדפן)
    flat = [(p, u, i) for p in pages for i, u in enumerate(p['units'])]
    for n in range(len(flat) - 1):
        p, x, _i = flat[n]
        py, y, yi = flat[n + 1]
        if py is not p and not (_is_head(y) and yi == 0 and len(py['units']) > 1):
            continue
        if True:
            for uk, ui in _h_hosts(x, True):
                for lk, li in _h_hosts(y, False):
                    if uk == 'p' and lk == 'p':
                        continue
                    if _wn(_bare(_h_html(x, uk, ui))) != _wn(texts[0]) or _wn(_bare(_h_html(y, lk, li))) != _wn(texts[1]):
                        continue
                    if _bare(y.get('a') if y['k'] == 'u' else y.get('w') or '').strip():
                        continue
                    hits.append((p, x, uk, ui, y, lk, li, py))
    cand = [(h[0], h) for h in hits]
    hit = _pick_h([(c[0], c[1]) for c in cand], e.get('daf'))
    if hit is None:
        return False
    p, x, uk, ui, y, lk, li, py = hit[1]
    merged = _h_html(x, uk, ui) + _h_html(y, lk, li)
    if uk == 'head':
        x['a'] = merged
    else:
        x['l'][ui][1] = merged
    x.pop('lv', None)
    if lk == 'head':
        py['units'].remove(y)
    else:
        y['l'].pop(li)
        y.pop('lv', None)
        if not y['l']:
            py['units'].remove(y)
    return True


def _hmerge_done(pages, e):
    rt = e.get('resT') or []
    if not rt:
        return False
    for p in pages:
        for u in p['units']:
            if _is_head(u) and _wn(_bare(u['a'])) == _wn(rt[0]):
                return True
            if u['k'] in ('u', 'm') and any(_bare(l[1]) == rt[0] for l in u['l']):
                return True
    return False


def _parts_present(slots, parts, daf, kind):
    """כל אחד מן ה-parts קיים בנתונים כפסקה יחידה (באותו דף או סמוך). משמש לזיהוי
    שהתוצאה של פיצול כבר קיימת, גם כשהחלקים יושבים ביחידות שונות."""
    parts = [_wn(t) for t in parts if _wn(t)]
    if len(parts) < 2:
        return False
    k0 = _daf_key(daf)
    win = [x for x in slots
           if k0 is None or _daf_key(x['daf']) is None or abs(_daf_key(x['daf']) - k0) <= 1]
    for t in parts:
        if len([x for x in win if x['t'] == t]) != 1:
            return False
    return True


def _lineage(was, history):
    """הנוסחים שבהם יכולה להיות הפסקה שנוסחה המקורי הוא was, אחרי כל מה שקרה
    עד עכשיו: שינוי מבנה מוסיף את חלקיו, ותיקון טקסט מוסיף את תוצאתו. הדפדפן
    שומר בכל תיקון את נוסח המקור של הפסקה (ולא את הנוסח שאחרי הפיצול או חיתוך
    החלון), ולכן שרשרת של פיצולים ותיקונים נשענת על "was" שאינו קיים עוד בנתונים."""
    D = {was}
    for ev in history:
        if ev[0] == 's':
            sx = ev[1]
            texts = [_wn(t) for t in (sx.get('texts') or [])]
            if D & set(texts):
                hs = [x[-1] for x in (sx.get('res') or []) if x and isinstance(x[-1], str)]
                parts = [_wn(t) for t in (sx.get('resT') or [])] or [_wn(_bare(h)) for h in hs]
                D |= {x for x in parts if x}
        else:
            if ev[1] in D:
                D.add(ev[2])
    D.discard('')
    return D


def _rebase_slot(e, history, slots):
    """תיקון טקסט שנקודת המוצא שלו אינה נמצאת עוד בנתונים: מחפשים את הפסקה לפי
    שושלת הנוסחים שלה (_lineage), ובין החלקים הנוכחיים בוחרים את החלק שהתיקון
    דומה לו. נבחר רק חלק יחיד שדומה בבירור (>=0.6) ובפער ברור מן האחרים; אחרת -
    נשאר תלוש. ניחוש אסור: טעות כאן כותבת טקסט על פסקה זרה."""
    import difflib
    was, now = _wn(e.get('was', '')), _wn(e.get('now', ''))
    if not was or not now:
        return None
    k0 = _daf_key(e.get('daf'))
    win = [x for x in slots
           if k0 is None or _daf_key(x['daf']) is None or abs(_daf_key(x['daf']) - k0) <= 1]
    D = _lineage(was, history)
    scored = []
    for t in D:
        c = [x for x in win if x['t'] == t]
        if len(c) == 1:
            scored.append((difflib.SequenceMatcher(None, t, now).ratio(), c[0]))
    if not scored:
        return None
    scored.sort(key=lambda z: -z[0])
    top = scored[0]
    if top[0] < 0.6:
        return None
    others = [z for z in scored if z[1] is not top[1]]
    if others and others[0][0] > top[0] - 0.15:
        return None
    return top[1]


def _echo(e, history):
    """רשומה שנכתבה אחרי שינוי מבנה ושתוצאתה היא נוסח הפסקה כפי שהיה לפניו (הדפדפן
    רושם שוב את מצב הפסקה שלפני הפיצול או החיתוך). החלתה היתה מבטלת את השינוי
    שכבר נעשה, ולכן היא מתייתרת. נבדק לפני חיפוש הפסקה: אחרת היא נתלית על אחד
    מחלקי הפסקה ומשחזרת את מה שהשינוי הסיר."""
    was, now = _wn(e.get('was', '')), _wn(e.get('now', ''))
    if not now or now == was:
        return False
    D = _lineage(was, history)
    for ev in history:
        if ev[0] == 's':
            texts = [_wn(t) for t in (ev[1].get('texts') or [])]
            if (D & set(texts)) and now in texts:
                return True
    return False


def _ctx_exact(e, slots):
    """פרומפט 46 (16.11.2026): תיקון שנראה כ"הד" (_echo) אבל עומד בדיוק במקומו: פסקה אחת ויחידה
    בנוסח was (בדף ובסמוך), שהשורה שלפניה ושאחריה הן ההקשר שנרשם עמו, ושנוסח now אינו עומד
    לידה (שלוש שורות לכל צד). כזה הוא שחזור מכוון של שורה שאבדה (פרומפט 43, מד: "ששה דברים
    מרפאין" במקום "דתניא:"), ולא רישום חוזר של הדפדפן: הד אמיתי היה משכפל שורה שעומדת לידו.
    בלי הבדיקה הזאת השחזור נספר "כבר בוורד", נכנס לרשימת b, וגם הדפדפן דילג עליו - והשורה נעלמה."""
    cx = e.get('ctx') if isinstance(e.get('ctx'), dict) else None
    if not cx or not (cx.get('b') or cx.get('a')):
        return False
    was, now = _wn(e.get('was', '')), _wn(e.get('now', ''))
    if not was or not now or was == now:
        return False
    k0 = _daf_key(e.get('daf'))
    hits = []
    for i, x in enumerate(slots):
        if not _teq(x['t'], was):
            continue
        if k0 is not None and _daf_key(x['daf']) is not None and abs(_daf_key(x['daf']) - k0) > 1:
            continue
        p = slots[i - 1] if i > 0 else None
        n = slots[i + 1] if i + 1 < len(slots) else None
        if cx.get('b') and (p is None or p['t'][-40:] != _wn(cx['b'])):
            continue
        if cx.get('a') and (n is None or n['t'][:40] != _wn(cx['a'])):
            continue
        hits.append(i)
    if not hits and cx.get('b'):
        # פרומפט 112 (6.12.2026): השורה שאחרי כבר תוקנה (עריכה מאוחרת שנאפתה), ולכן ההקשר שלאחריה אינו תואם -
        # השורה שלפניה (בלי הבדלי רווח) מכריעה, אם היא מצביעה על מקום יחיד. סנהדרין צג.: שתי שורות "אמר להו:"
        for i, x in enumerate(slots):
            if not _teq(x['t'], was):
                continue
            if k0 is not None and _daf_key(x['daf']) is not None and abs(_daf_key(x['daf']) - k0) > 1:
                continue
            p = slots[i - 1] if i > 0 else None
            if p is not None and _wn(p['t'][-40:]) == _wn(cx['b']):
                hits.append(i)
    if len(hits) != 1:
        return False
    i = hits[0]
    near = slots[max(0, i - 3):i] + slots[i + 1:i + 4]
    return not any(_teq(x['t'], now) for x in near)


# ------------------------------------------------ פרומפט 86 (23.11.2026): שרשרת פיצול ושורה מקוטעת
# עד כאן הדפדפן החיל עריכה שה-was שלה הוא תחילת פסקה או סופה (spliceLocate), והבנייה לא: מה שהמנהל
# ראה בדף לא נכנס לבנייה של הקיפול, נרשם "תלוש", ונעלם מן השכבה. וכך גם שרשרת של הדבקה או Enter:
# הדפדפן רושם פיצולים עוקבים במילישניות (was מקוטע: "כנגד", "כ", "מו", "תו.") ואחריהם עריכות שממלאות כל
# קטע. כשנוסח הפסקה בבנייה שונה במעט, הפיצול הראשון נכשל, והשרשרת כולה נשרה (שבת מט., 366 התראות).

_TAGRE = re.compile(r'<[^>]+>|&[#a-zA-Z0-9]+;|[\s\S]')


def _html_chars(h):
    """[(תו, תחילה ב-HTML, סוף ב-HTML, מחסנית התגיות הפתוחות לפני התו)]"""
    out, stack = [], []
    for m in _TAGRE.finditer(h or ''):
        x = m.group(0)
        if x.startswith('<') and len(x) > 1:
            if x.startswith('</'):
                if stack: stack.pop()
            elif not x.endswith('/>') and not re.match(r'<br\b', x):
                stack.append(x)
            continue
        c = html.unescape(x) if x.startswith('&') else x
        out.append((c, m.start(), m.end(), list(stack)))
    return out


def _splice_html(raw, w, now_h, pre):
    """מחליף ב-raw את החלק שנוסחו w (בתחילה כש-pre, אחרת בסוף) ב-now_h. None - לא נמצא."""
    ch = _html_chars(raw)
    txt = ''.join(c for c, _, _, _ in ch)
    cut = -1
    if pre:
        for i in range(1, len(txt) + 1):
            if _wn(txt[:i]) == w:
                cut = i; break
    else:
        for j in range(len(txt) - 1, -1, -1):
            if _wn(txt[j:]) == w:
                cut = j; break
    if cut <= 0 or cut >= len(txt):
        return None
    pos = ch[cut][1]
    st = ch[cut][3]
    if pre:
        rest = ''.join(st) + raw[pos:]
        sep = '' if (now_h.endswith((' ', '\xa0', '&nbsp;')) or txt[cut:cut + 1].isspace()) else ' '
        return now_h + sep + rest
    head = raw[:pos] + ''.join('</%s>' % re.match(r'<(\w+)', t).group(1) for t in reversed(st))
    sep = '' if (txt[cut - 1:cut].isspace() or now_h.startswith((' ', '\xa0', '&nbsp;'))) else ' '
    return head + sep + now_h


def _splice_slot(e, slots):
    """כמו spliceLocate בדפדפן: was הוא תחילת פסקה או סופה, במקום יחיד (באותו דף ובשכניו)."""
    w = _wn(e.get('was', ''))
    if len(w) < 8 or e.get('now') is None or e.get('ps') is not None:
        return None
    # ד"ה משנה אוטומטי (u7xxxxx) מוחל אחר כך בידי _syn_dh_edits; תיבת משנה אינה נחתכת לעולם
    if re.match(r'^u7\d{5}\.', str(e.get('k') or '')):
        return None
    nw = _wn(e.get('now', ''))
    k0 = _daf_key(e.get('daf'))
    hits = []
    for x in slots:
        if k0 is not None and _daf_key(x['daf']) is not None and abs(_daf_key(x['daf']) - k0) > 1:
            continue
        if (x.get('unit') or {}).get('k') != 'u' or not isinstance(x['key'], int):
            continue
        t = x['t']
        if nw and nw in t:
            continue
        if t == w or len(t) <= len(w):
            continue
        if t.startswith(w): hits.append((x, True))
        elif t.endswith(w): hits.append((x, False))
    if len(hits) != 1:
        return None
    x, pre = hits[0]
    raw = x['holder'][x['key']] if isinstance(x['key'], int) else x['holder'].get(x['key'], '')
    nh = e.get('nowH')
    if nh is None:
        nh = html.escape(e.get('now') or '', quote=False)
    h = _splice_html(raw, w, nh, pre)
    return (x, h) if h is not None else None


def _arch_index(slug):
    """ארכיון הקליטה (data/word-cloud/ingested): לכל מפתח בסיס - [(זמן, was, now)] של עריכות שכבר בספר."""
    out = collections.defaultdict(list)
    try:
        fp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'word-cloud', 'ingested', slug + '.json')
        if os.path.exists(fp):
            for x in json.load(io.open(fp, encoding='utf-8')).get('edits') or []:
                if x.get('op') or x.get('del') or not x.get('now'):
                    continue
                out[str(x.get('k') or '').split('~')[0]].append((x.get('t') or 0, _wn(x.get('was', '')), _wn(x['now'])))
    except Exception as _e:
        print('ארכיון הקליטה לא נקרא: %s' % _e)
    return out


def _prior_slot(e, slots, prev):
    """המקום שמחזיק את הנוסח הקודם של אותה שורה: רשומה בארכיון באותו מפתח ובאותו was, בזמן מוקדם יותר,
    שה-now שלה נמצא במקום יחיד בדף ובשכניו. מן המאוחרת למוקדמת."""
    if not prev:
        return None
    was = _wn(e.get('was', ''))
    k0 = _daf_key(e.get('daf'))
    for t, w, n in sorted(prev.get(str(e.get('k') or '').split('~')[0], []), reverse=True):
        if t >= (e.get('t') or 0) or w != was or not n:
            continue
        hits = [x for x in slots if _teq(x['t'], n) and (k0 is None or _daf_key(x['daf']) is None
                                                       or abs(_daf_key(x['daf']) - k0) <= 1)]
        if len(hits) == 1:
            return hits[0]
    return None


CHAIN_MS = 2000


def _compact_chains(edits):
    """שרשרת פיצול (Enter / הדבקה של כמה שורות): פיצולים עוקבים באותו דף (עד שתי שניות בין רשומה לרשומה),
    שכל אחד מפצל קטע שיצא מן הקודם, ועריכות טקסט שממלאות את הקטעים. מוחלת כיחידה אחת: רשומת מבנה
    אחת (texts = הפסקה המקורית, res = השורות בסוף השרשרת), שמאותרת לפי הפסקה כולה ולא לפי קטע של מילה.
    רשומה שאינה חלק מן השרשרת ונוגעת באחד הקטעים עוצרת אותה (הסדר נשמר). מחזיר רשימה חדשה."""
    out, used = [], set()
    n = len(edits)
    for i, e in enumerate(edits):
        if id(e) in used:
            continue
        if not (e.get('op') == 'struct' and e.get('kind') == 'split' and not e.get('ins')
                and len(e.get('texts') or []) == 1 and len(e.get('res') or []) >= 2
                and all(isinstance(r, list) and len(r) >= 2 for r in e['res'])):
            out.append(e); continue
        lines = [[r[0], r[-1], _wnb(r[-1])] for r in e['res']]
        mem, last, ntext, locked = [e], e.get('t') or 0, 0, set()
        for j in range(i + 1, n):
            x = edits[j]
            if (x.get('t') or 0) - last > CHAIN_MS:
                break
            if id(x) in used:
                continue
            same = (x.get('daf') or '') == (e.get('daf') or '')
            if same and x.get('op') == 'struct' and x.get('kind') == 'split' and not x.get('ins') \
                    and len(x.get('texts') or []) == 1 and all(isinstance(r, list) and len(r) >= 2 for r in x.get('res') or []):
                tw = _wnc(x['texts'][0])
                ix = [q for q, l in enumerate(lines) if l[2] == tw]
                if ix and tw not in locked:
                    q = ix[-1]
                    lines[q:q + 1] = [[r[0], r[-1], _wnb(r[-1])] for r in x['res']]
                    mem.append(x); last = x.get('t') or 0
                    continue
            if same and not x.get('op') and x.get('ps') is None and x.get('was') and x.get('now') is not None:
                tw = _wnc(x['was'])
                ix = [q for q, l in enumerate(lines) if l[2] == tw]
                if ix and tw not in locked:
                    q = ix[0]
                    h = x.get('nowH')
                    if h is None: h = html.escape(x['now'], quote=False)
                    lines[q] = [lines[q][0], h, _wnb(h)]
                    mem.append(x); last = x.get('t') or 0; ntext += 1
                    continue
            # רשומה זרה: הקטעים שהיא נשענת עליהם נעולים מכאן והלאה
            for tt in (x.get('texts') or []) + [x.get('was') or '']:
                if tt: locked.add(_wnc(tt))
        if len(mem) < 2 or not ntext:
            out.append(e); continue
        for x in mem: used.add(id(x))
        out.append({'k': 'c%s' % e.get('t'), 't': e.get('t'), 'daf': e.get('daf'), 'op': 'struct', 'kind': 'split',
                    'texts': list(e['texts']), 'res': [[l[0], l[1]] for l in lines], 'resT': [l[2] for l in lines],
                    '_chain': mem})
    return out


def _chain_fuzzy(pages, e):
    """הפסקה המקורית של השרשרת לא נמצאה בדיוק: פסקה יחידה בדף ובשכניו שדומה לה מאוד (0.85). השורות
    שבשרשרת הן עדיין הנוסח המקורי מקבלות את הנוסח שבדף עכשיו (לא דורסים את מה שנעשה בה מאז)."""
    import difflib as _dl
    want = _wnc(e['texts'][0])
    k0 = _daf_key(e.get('daf'))
    hits = []
    for p in pages:
        if k0 is not None and _daf_key(p['daf']) is not None and abs(_daf_key(p['daf']) - k0) > 1:
            continue
        for u in p['units']:
            if u['k'] not in ('u', 'm'):
                continue
            for i, l in enumerate(u['l']):
                t = _wnb(l[1])
                if t and abs(len(t) - len(want)) < 0.3 * len(want) + 4 and _dl.SequenceMatcher(None, t, want).ratio() >= 0.85:
                    hits.append((u, i))
    return hits[0] if len(hits) == 1 else None


def _absorbed(e, history):
    """תיקון שנרשם אחרי שינוי מבנה ומתאר בדיוק את תוצאתו (נוסח ו-HTML): השינוי כבר
    נעשה בנתונים, ואין מה להחיל. כלל צר; אחרת התיקון נשאר תלוש."""
    was, now = _wn(e.get('was', '')), _wn(e.get('now', ''))
    nowh = _norm_h(e['nowH']) if e.get('nowH') is not None else None
    D = _lineage(was, history)
    for ev in history:
        if ev[0] != 's':
            continue
        sx = ev[1]
        texts = [_wn(t) for t in (sx.get('texts') or [])]
        if not (D & set(texts)):
            continue
        res = sx.get('res') or []
        hs = [x[-1] for x in res if x and isinstance(x[-1], str)]
        parts = [_wn(t) for t in (sx.get('resT') or [])] or [_wn(_bare(h)) for h in hs]
        cands = [(parts[i], hs[i] if i < len(hs) else None) for i in range(len(parts))]
        cands.append((_wn(''.join(parts)), ''.join(hs)))
        cands.append((_wn(' '.join(parts)), ''.join(hs)))
        for t, h in cands:
            if t and t == now and (nowh is None or h is None or _norm_h(h) == nowh):
                return True
    return False


# תוכנית ההחלה האפקטיבית, לפי הסדר: מה הוחל בפועל על הנתונים. כל פריט: ('struct', e) או
# ('text', e, {'was': נוסח הפסקה בפועל לפני התיקון, 'wasH': ה-HTML שלה}). הקולט לוורד
# (ingest_repo) משתמש בה כדי לכתוב לוורד בדיוק את מה שהאתר מציג, ובאותו סדר.
PLAN = []
MG_BLOCKED = []          # פרומפט 77: עריכות ששומר המשנה חסם בבנייה האחרונה (לתור הבדיקה של המנהל)

# מספור קטעי המשנה באותיות לפני ד"ה משנה - מוקפא בידי בעל הפרויקט (5.11.2026). להחזרה: False
MN_FROZEN = True


def _dedupe_windows(pages):
    """כותרת צד שנכפלה (חלון זהה ברצף באותה יחידה) מוצגת פעם אחת (5.11.2026)."""
    for p in pages:
        for u in p['units']:
            if u['k'] not in ('u', 'm'):
                continue
            k = _wkey(u)
            w = u.get(k) or ''
            if '<br>' not in w:
                continue
            out = []
            for x in w.split('<br>'):
                if out and _wn(_bare(x)) and _wn(_bare(x)) == _wn(_bare(out[-1])):
                    continue
                out.append(x)
            u[k] = '<br>'.join(out)


_LBL = re.compile(r'^([א-ת]{1,2}\.)\s+')


def _nolbl(t):
    """הטקסט בלי אות הקטע שבראשו ("ב. "). בדף האות יושבת במסילה, ולכן תיקון שנעשה
    בדף נרשם בלעדיה, ובוורד היא חלק מן הפסקה (6.11.2026)."""
    return _LBL.sub('', t or '', 1)


def _teq(a, b):
    """השוואת נוסח פסקה בוורד (a) לנוסח בתיקון (b): זהים, או זהים בלי אות הקטע."""
    return a == b or (bool(b) and _nolbl(a) == _nolbl(b))


# ------------------------------------------------ פרומפט 102 (29.11.2026): כותרת צד משוכפלת
# א. "איבעיא · איבעיא:" - שארית של פריסת ערימה לשורה אחת שנשמרה כטקסט (התיקון בתצוגה: sksep). החלקים
#    הזהים מתאחדים לאחד (עם נקודתיים אם היו), וחלקים שונים חוזרים להיות ערימה (<br>).
# ב. "איבעיא איבעיא:" - כותרת שכולה חזרה על עצמה - פעם אחת. ("הלל לבר הא הא" אינו חזרה של כולו, ונשאר.)
# ג. כותרת צד שנשארה בשורת כותרת (נושא/ד"ה) ומיד ביחידה שאחריה אותו דובר ("בעי רבא:" ואז "א. רבא:";
#    "רבא מר"נ:" פעמיים) - שם הדובר פעם אחת, בשורת התוכן, בנוסח המלא ("א. בעי רבא:").
# SIDE_DUP כבוי בבנייה מן הספר לבדו בקיפול (fold.view), כדי שההבדל ייראה ויסונכרן אל הספר.
SIDE_DUP = True
SIDE_DUP_STAT = [0, 0, 0]
_SDOT = re.compile(r'\s*·\s*')
_SLBL = re.compile(r'^\s*(?:[א-ת]{1,2}\.)\s*')


def _sd_core(t):
    t = _SLBL.sub('', _wn(t or ''))
    t = re.sub(r"''|[\u05f4\u05f3'`]", '"', t)            # מר'נ / מר''נ / מר"נ - אותו קיצור
    return re.sub(r'[\s:]+$', '', t).strip()


def _sd_lbl(t):
    m = _SLBL.match(_wn(t or ''))
    return m.group(0).strip() if m else ''


def _sd_rep(t):
    """מחזיר את הכותרת בלי חזרה של כולה, או None."""
    w = _wn(t).split()
    if len(w) < 2:
        return None
    ww = [x.rstrip(':') for x in w]
    for k in range(1, len(ww) // 2 + 1):
        if len(ww) % k:
            continue
        unit = ww[:k]
        if unit * (len(ww) // k) == ww:
            return ' '.join(unit) + (':' if any(x.endswith(':') for x in w) else '')
    return None


def side_fix_seg(h):
    """תיקון חלק אחד של חלון (HTML). מחזיר רשימת חלקים (ריקה - נמחק)."""
    t = _bare(h)
    if '·' in t and sum(1 for x in _SDOT.split(t) if re.search('[א-ת]', x)) >= 2:
        # רק נקודה בין שני חלקים של ממש. נקודה בודדת בראש הכותרת ("· רבא:") היא סימון, ולא נוגעים בה.
        out, seen = [], {}
        for part in _SDOT.split(h):
            pt = _bare(part).strip()
            if not re.search('[א-ת]', pt):
                continue
            c = _sd_core(pt)
            if c in seen:
                j = seen[c]
                if pt.rstrip().endswith(':') and not _bare(out[j]).rstrip().endswith(':'):
                    out[j] = part.strip()
                continue
            seen[c] = len(out)
            out.append(part.strip())
        return out
    r = _sd_rep(t)
    if r is not None:
        return [r if '<' in h else r]
    return [h]


def _side_dup(pages):
    if not SIDE_DUP:
        return
    st = SIDE_DUP_STAT
    for p in pages:
        for u in p['units']:
            for k in ('a', 'w'):
                if u.get('k') not in ('u', 'm') and k == 'a':
                    continue
                w = u.get(k) or ''
                if not w or not ('·' in w or ' ' in _bare(w)):
                    continue
                segs = w.split('<br>')
                new = []
                for x in segs:
                    fx = side_fix_seg(x)
                    if fx != [x]:
                        st[0 if '·' in _bare(x) else 1] += 1
                    new.extend(fx)
                if new != segs:
                    u[k] = '<br>'.join(new)
    # ג: כותרת צד בשורת כותרת, ואותו דובר ביחידה שאחריה
    flat = [(p, u) for p in pages for u in p['units']]
    for i, (p, u) in enumerate(flat[:-1]):
        if u.get('k') in ('u', 'm') or not u.get('w'):
            continue
        nu = flat[i + 1][1]
        if nu.get('k') not in ('u', 'm'):
            continue
        nk = _wkey(nu)
        nw = nu.get(nk) or ''
        if not nw:
            continue
        hs = u['w'].split('<br>')
        ns = nw.split('<br>')
        a, b = _sd_core(_bare(hs[-1])), _sd_core(_bare(ns[0]))
        if not a or not b:
            continue
        aw, bw = a.split(), b.split()
        if not (a == b or (len(aw) > len(bw) and aw[-len(bw):] == bw) or (len(bw) > len(aw) and bw[-len(aw):] == aw)):
            continue
        if len(aw) > len(bw):
            keep = hs[-1]
            lb = _sd_lbl(_bare(ns[0]))
            if lb and not _sd_lbl(_bare(keep)):
                keep = lb + ' ' + keep
            ns[0] = keep
        hs.pop()
        u['w'] = '<br>'.join(hs)
        if not u['w']:
            u.pop('w')
        nu[nk] = '<br>'.join(ns)
        nu.pop('lv', None)
        st[2] += 1


def _side_tidy(pages, qa):
    """כותרות צד אחרי החלת התיקונים (6.11.2026, בעל הפרויקט):
    א. אותה כותרת שנערמה פעמיים באותה יחידה - נשארת פעם אחת.
    ב. שורת גוף ראשונה שהיא בדיוק הכותרת שמעליה - נמחקת (שארית של קליטה כפולה).
    ג. כותרת צד היא שם האומר או מספר תירוץ - שתיים-שלוש מילים. כותרת של חמש מילים
       ומעלה איננה כותרת צד: היא חוזרת לראש שורת הגוף שתחתיה."""
    stats = [0, 0, 0]
    for p in pages:
        for u in p['units']:
            if u.get('k') not in ('u', 'm'):
                continue
            k = _wkey(u)
            w = u.get(k) or ''
            if not w:
                continue
            seen, keep = set(), []
            for x in w.split('<br>'):
                t = _wn(_bare(x))
                if t and t in seen:
                    stats[0] += 1
                    continue
                seen.add(t)
                keep.append(x)
            L = u.get('l') or []
            while L and len(L[0]) > 1 and _wn(_bare(L[0][1])) and _wn(_bare(L[0][1])) in seen:
                L.pop(0)
                stats[1] += 1
                u.pop('lv', None)
            if L:
                short, long_ = [], []
                for x in keep:
                    (long_ if len(_bare(x).split()) >= 5 else short).append(x)
                if long_:
                    L[0] = [L[0][0], ' '.join(long_) + ' ' + L[0][1]]
                    u.pop('lv', None)
                    stats[2] += len(long_)
                    keep = short
            u[k] = '<br>'.join(keep)
    if any(stats):
        print('כותרות צד: %d כפולות הוסרו, %d שורות גוף כפולות הוסרו, %d ארוכות הוחזרו לגוף' % tuple(stats))
    _drop_empty(pages, qa)


_EMPTY_RE = re.compile(r'[\s\u200e\u200f\u2060\u2063\u2064\ufeff]+')


def _is_empty_html(h):
    return not _EMPTY_RE.sub('', _bare(h or ''))


def _drop_empty(pages, qa):
    """17.11.2026 (מיכאל): "אם יש שורה ריקה בטעות... עליך למחוק אותה. לא להשאיר אף פעם סתם שתי שורות או שני
    מעברי פסקה בזה אחר זה". פסקת גוף ריקה (בלי שום אות) נמחקת; כותרת (נושא, ד"ה) ריקה נמחקת, ויחידה שלא נשאר בה
    דבר - גם היא. כאן, אחרי החלת התיקונים: הקיפול מסנכרן את הוורד אל מה שהמנהל רואה, ולכן גם בוורד היא נמחקת.
    לא נמחקים: יחידה שיש לה כותרת צד או חלון משנה בלי גוף (נשארת פסקה אחת), היחידה היחידה בדף (ציון הדף), ועיטור."""
    n = 0
    for p in pages:
        us = p['units']
        for u in list(us):
            k = u.get('k')
            if k in ('u', 'm') and u.get('l'):
                L = u['l']
                keep = [x for x in L if not (len(x) > 1 and _is_empty_html(x[1]))]
                if len(keep) == len(L):
                    continue
                win = u.get(_wkey(u)) or ''
                if not keep:
                    if _is_empty_html(win) and not u.get('mbw') and len(us) > 1:
                        us.remove(u)
                        n += len(L)
                        continue
                    keep = [L[0]]
                # מחלקת המרווח של הפסקה הראשונה שנמחקה עוברת לבאה אחריה (רווח לפני)
                if keep[0] is not L[0] and 'sp' in (L[0][0] or '').split() and 'sp' not in (keep[0][0] or '').split():
                    keep[0] = [(keep[0][0] + ' sp').strip()] + list(keep[0][1:])
                n += len(L) - len(keep)
                u['l'] = keep
                u.pop('lv', None)
            elif k in ('dh', 'nose') and _is_empty_html(u.get('a')) and _is_empty_html(u.get('w')) \
                    and not u.get('syn') and len(us) > 1:
                us.remove(u)
                n += 1
    if n:
        print('שורות ריקות שנמחקו: %d' % n)
        qa.append(('שורה ריקה', '%d שורות ריקות נמחקו (כלל: לעולם לא שורה ריקה בספר)' % n))


_BLOCKS_SHA = {'v': None}


def blocks_sha(blocks):
    """טביעת הנוסח של קובץ וורד מומר: סגנון וטקסט של כל פסקה (לא בתים, שמשתנים בכל שמירה)."""
    import hashlib
    return hashlib.sha1('\n'.join('%s\t%s' % (b.get('style'), b.get('text')) for b in blocks)
                        .encode('utf-8')).hexdigest()



def _syn_dh_edits(pages, slug, ed_stat, qa):
    """עריכות טקסט של המנהל על ד"ה משנה אוטומטי (u7xxxxx.0). העריכה האחרונה לכל מפתח, באותו דף בלבד."""
    path = os.path.join(EDITS_DIR, slug + '.json')
    if not os.path.exists(path):
        return
    eds = json.load(io.open(path, encoding='utf-8')).get('edits') or []
    last = {}
    for e in sorted(eds, key=lambda x: x.get('t') or 0):
        k = str(e.get('k') or '')
        m = re.match(r'^u(7\d{5})\.0$', k)
        if not m or e.get('op') or e.get('del') or 'now' not in e:
            continue
        last[k] = (int(m.group(1)), e)
    n = 0
    for k, (uid, e) in last.items():
        hit = [u for p in pages if (p.get('daf') or '').strip() == (e.get('daf') or '').strip()
               for u in p['units'] if u.get('id') == uid and u.get('syn') and u.get('k') == 'dh']
        if len(hit) != 1 or not _wn(e.get('now') or ''):
            continue
        u = hit[0]
        h = e.get('nowH')
        if h is None:
            h = html.escape(e['now'], quote=False)
        u['a'] = h.rstrip() + ' '
        u['s'] = ' '.join(c for c in (u.get('s') or '').split() if c != 'dhauto')
        u.pop('syn', None)
        n += 1
        if isinstance(ed_stat, dict):
            b = ed_stat.get('b')
            if isinstance(b, list) and e.get('t') not in b:
                b.append(e.get('t'))
                b.sort()
                ed_stat['lost'] = max(0, (ed_stat.get('lost') or 0) - 1)
                ed_stat['done'] = (ed_stat.get('done') or 0) + 1
    if n:
        qa.append(('ד"ה משנה שנערך', '%d ד"ה משנה אוטומטיים קיבלו את הנוסח שכתב המנהל' % n))

def _mg_review(slug):
    """פרומפט 77: תור "לבדיקה" של שומר המשנה - data/fold/review/<slug>.json. נכתב רק כשנבנה מן המאגר
    (לא בבנייה זמנית של הקיפול), ונקרא בלוח המנהל ובדוח. כשאין חסומות הקובץ מתרוקן."""
    try:
        d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'fold', 'review')
        p = os.path.join(d, slug + '.json')
        _seen, _list = set(), []
        for _x in MG_BLOCKED:
            if (_x.get('k'), _x.get('t')) not in _seen:
                _seen.add((_x.get('k'), _x.get('t'))); _list.append(_x)
        if _list:
            os.makedirs(d, exist_ok=True)
            io.open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(
                {'v': 1, 'slug': slug, 'why': 'שומר המשנה (פרומפט 77): עריכות שלא נכתבו לתוך תיבת משנה',
                 'edits': _list}, ensure_ascii=False, indent=1) + '\n')
        elif os.path.exists(p):
            io.open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(
                {'v': 1, 'slug': slug, 'edits': []}, ensure_ascii=False, indent=1) + '\n')
    except Exception as _e:
        print('תור הבדיקה של שומר המשנה לא נכתב: %s' % _e)


def _apply_site_edits(pages, slug, qa):
    """מחיל על הנתונים את התיקונים שנעשו באתר, ומוחק מן הקובץ את מה
    שכבר הגיע מן הוורד. דילוג שקט אסור: כל תיקון שלא אותר נאמר בבקרה."""
    del PLAN[:]
    del MG_BLOCKED[:]
    _dedupe_windows(pages)
    path = os.path.join(EDITS_DIR, slug + '.json')
    # 13.11.2026 - עריכות שנקלטו לוורד בענן (data/word-pin/absorbed-<מסכת>.json). הוורד החדש כבר נושא אותן,
    # ולכן הן אינן מוחלות שוב - לא כאן ולא בדפדפן (הן נכנסות לרשימת b). החלה חוזרת של היסטוריית עריכות
    # על וורד שכבר נושא אותן היא שכפלה את דף ב: (כותרות צד, איחויים ופיצולים שנראו "לא נעשו").
    # פעיל רק כשהוורד הנבנה הוא אותו נוסח (טביעת הטקסט של הפסקאות), כדי שוורד אחר לא יאבד עריכות.
    _abs = set()
    try:
        _ap = os.path.join(os.path.dirname(EDITS_DIR), 'word-pin', 'absorbed-' + slug + '.json')
        if os.path.exists(_ap):
            _ad = json.load(io.open(_ap, encoding='utf-8'))
            if _ad.get('text_sha') and _ad.get('text_sha') == _BLOCKS_SHA.get('v'):
                _abs = set(_ad.get('t') or [])
                print('עריכות שנקלטו לוורד בענן ואינן מוחלות שוב ב-%s: %d' % (slug, len(_abs)))
            else:
                qa.append(('עריכות שנקלטו', 'רשימת העריכות שנקלטו לוורד אינה תואמת את הוורד הנבנה, ואינה פעילה'))
    except Exception as _e:
        qa.append(('עריכות שנקלטו', 'לא נקראו: %s' % _e))
    if not os.path.exists(path):
        return {'n': 0, 'taken': 0, 'lost': 0, 'done': 0, 'b': sorted(_abs)} if _abs else None
    try:
        doc = json.load(io.open(path, encoding='utf-8'))
    except Exception as e:
        qa.append(('קובץ התיקונים', 'לא ניתן לקרוא את קובץ התיקונים של האתר: %s' % e))
        return None
    if _abs:
        _n0 = len(doc.get('edits') or [])
        doc['edits'] = [x for x in (doc.get('edits') or []) if x.get('t') not in _abs]
        if len(doc['edits']) != _n0:
            io.open(path, 'w', encoding='utf-8', newline='\n').write(json.dumps(doc, ensure_ascii=False, indent=1))
            print('קובץ התיקונים של %s: הוסרו %d עריכות שכבר בוורד' % (slug, _n0 - len(doc['edits'])))
    # 7.11.2026: מסכת שנבנית מצילום וורד מוצמד - גם התיקונים שנעשו אחרי הצילום, נקלטו לוורד החי המשובש
    # והוסרו מקובץ התיקונים (data/word-pin/recovered-<מסכת>.json). בלעדיהם הם נעלמו מן האתר ומן ההדפסה.
    # מוחלים רק כל עוד ההצמדה לאותו צילום קיימת, ואינם נכתבים חזרה לקובץ התיקונים.
    _rec = []
    try:
        _wp = os.path.join(os.path.dirname(EDITS_DIR), 'word-pin')
        _rp = os.path.join(_wp, 'recovered-' + slug + '.json')
        if os.path.exists(_rp):
            _rd = json.load(io.open(_rp, encoding='utf-8'))
            _pins = json.load(io.open(os.path.join(_wp, 'pins.json'), encoding='utf-8'))
            if _rd.get('pin') in _pins.values():
                _have = {(x.get('k'), x.get('t')) for x in (doc.get('edits') or [])}
                _rec = [dict(x, _rec=1) for x in _rd.get('edits') or [] if (x.get('k'), x.get('t')) not in _have and not x.get('del')]
                print('תיקונים משוחזרים ל-%s (נקלטו לוורד המשובש): %d' % (slug, len(_rec)))
    except Exception as _e:
        qa.append(('תיקונים משוחזרים', 'לא נקראו: %s' % _e))
    # סדר הזמן: שינוי מבנה נשען על הנוסח שאחרי התיקון שקדם לו (כמו בדפדפן)
    _rec = [x for x in _rec if x.get('t') not in _abs]
    edits = sorted((doc.get('edits') or []) + _rec, key=lambda e: e.get('t') or 0)
    # פרומפט 47 (16.11.2026): מצבה ({"k", "del": 1, "t"}) אינה עריכה. היא מבטלת כל רשומה באותו מפתח שזמנה
    # אינו מאוחר ממנה (כמו בשרת), ואינה מוחלת בעצמה. בלי זה רשומה בלי was/now עלולה לנחות על שורה ריקה.
    _tomb = {}
    for _x in edits:
        if _x.get('del') and _x.get('k'):
            _tomb[_x['k']] = max(_tomb.get(_x['k'], 0), _x.get('t') or 0)
    _tombs = [_x for _x in edits if _x.get('del')]
    if _tomb:
        edits = [_x for _x in edits if not _x.get('del')
                 and not (_x.get('k') in _tomb and (_x.get('t') or 0) <= _tomb[_x.get('k')])]
    if not edits:
        return {'n': 0, 'taken': 0, 'lost': 0, 'done': 0, 'b': sorted(_abs)}
    _arch_prev = _arch_index(slug)
    _late = [False]           # פרומפט 86: חיתוך שורה (spliceLocate) רק בסבב האחרון, אחרי כל הסבבים הרגילים
    _edits0 = edits
    edits = _compact_chains(edits)          # פרומפט 86: שרשרת פיצול כיחידה אחת
    _nchain = sum(1 for x in edits if x.get('_chain'))
    if _nchain:
        print('שרשראות פיצול ב-%s: %d (%d רשומות)' % (slug, _nchain, sum(len(x['_chain']) for x in edits if x.get('_chain'))))
    slots = _slots(pages)
    by_key = {}
    for s in slots:
        s['t'] = _wn(_bare(s['holder'][s['key']] if isinstance(s['key'], int)
                           else s['holder'].get(s['key'], '')))
        by_key[s['k']] = s
    keep, done, taken, lost = [], 0, 0, []
    virtual = []              # איחויים בין יחידות שלא הוחלו (ראו למטה)
    history = []              # אירועים שהוחלו או כבר בוורד, לפי הסדר: ('s', מבנה) / ('t', was, now)

    def reslot():
        del slots[:]
        slots.extend(_slots(pages))
        by_key.clear()
        for s in slots:
            s['t'] = _wn(_bare(s['holder'][s['key']] if isinstance(s['key'], int)
                               else s['holder'].get(s['key'], '')))
            by_key[s['k']] = s

    def _one(e):
        nonlocal done, taken
        # --- פרומפט 86: שרשרת פיצול. נמצאה הפסקה המקורית (בדיוק, או בדמיון גבוה ויחיד) - כל השרשרת מוחלת
        # בבת אחת. לא נמצאה - כל רשומה לבדה, כמו קודם (ולא נאבד דבר לעומת מה שהיה) ---
        if e.get('_chain'):
            mem = e['_chain']
            # רק כגיבוי: כשהפיצול הראשון נמצא (או כבר בספר) - הדרך הישנה, רשומה אחר רשומה, בדיוק כמו קודם.
            # השרשרת כיחידה נכנסת רק כשהפיצול הראשון היה נכשל (נוסח הפסקה שונה במעט), ואז היתה נושרת כולה.
            if _find_run(pages, mem[0].get('texts') or [], e.get('daf')) is not None \
                    or _find_run(pages, mem[0].get('resT') or [], e.get('daf')) is not None \
                    or _find_run(pages, e.get('resT') or [], e.get('daf')) is not None:
                for x in mem:
                    _one(x)
                return
            fz = _chain_fuzzy(pages, e)
            if fz is None:
                for x in mem:
                    _one(x)
                return
            u, i = fz
            cur = u['l'][i]
            w0 = _wnc(e['texts'][0])
            u['l'][i:i + 1] = [[x[0], cur[1]] if _wnc(_bare(x[1])) == w0 else list(x) for x in e['res']]
            u.pop('lv', None)
            done += len(mem)
            keep.extend(mem)
            PLAN.append(('struct', e))
            history.append(('s', e))
            reslot()
            return
        # --- שינוי מבנה: פיצול פסקה או איחוי שתיים ---
        if e.get('op') == 'struct':
            kind = e.get('kind')
            if kind in ('side', 'unside', 'unside-merge'):
                ap, dn = ((_side_apply, _side_done) if kind == 'side' else (_unside_apply, _unside_done)
                          if kind == 'unside' else (_usm_apply, _usm_done))
                # כותרת צד: "כבר בוורד" נבדק קודם - הגוף נשאר מאותר גם אחרי ההחלה,
                # והכותרת נכפלה בכל בנייה (5.11.2026)
                if kind == 'side' and dn(pages, e):
                    taken += 1
                    history.append(('s', e))
                    return
                if ap(pages, e):
                    done += 1
                    keep.append(e)
                    PLAN.append(('struct', e))
                    history.append(('s', e))
                    reslot()
                elif dn(pages, e):
                    taken += 1                  # כבר בקובץ הוורד
                    history.append(('s', e))
                else:
                    lost.append(e)
                    keep.append(e)
                return
            if kind in ('hsplit', 'hmerge', 'hdel', 'hrep'):
                ap, dn = ((_hsplit_apply, _hsplit_done) if kind == 'hsplit' else (_hmerge_apply, _hmerge_done)
                          if kind == 'hmerge' else (_deco_apply, _deco_done))
                if ap(pages, e):
                    done += 1
                    keep.append(e)
                    PLAN.append(('struct', e))
                    history.append(('s', e))
                    reslot()
                elif dn(pages, e):
                    taken += 1                  # כבר בקובץ הוורד
                    history.append(('s', e))
                else:
                    lost.append(e)
                    keep.append(e)
                return
            texts = e.get('texts') or []
            res = e.get('res') or []
            # פסקה חדשה (Enter): הפסקה הקיימת נשארת בנוסחה, ולכן "texts" מאותר גם אחרי
            # שהפסקה החדשה כבר בוורד. בלי בדיקת "כבר בוורד" קודם, התיקון הוחל שוב בכל
            # בנייה, ולא יצא מקובץ התיקונים לעולם (נמדד 11.10.2026: 217 כותרות כפולות).
            if e.get('ins') and _find_run(pages, e.get('resT') or [], e.get('daf')) is not None:
                taken += 1
                history.append(('s', e))
                return
            hit = _find_run(pages, texts, e.get('daf'))
            if hit is not None:
                u, i, _ = hit
                u['l'][i:i + len(texts)] = [list(x) for x in res]
                done += 1
                keep.append(e)
                PLAN.append(('struct', e))
                history.append(('s', e))
                reslot()
            elif _find_run(pages, e.get('resT') or [], e.get('daf')) is not None:
                taken += 1                  # כבר בקובץ הוורד
                history.append(('s', e))
            elif _parts_present(slots, e.get('resT') or [], e.get('daf'), e.get('kind')):
                # פיצול שתוצאתו כבר קיימת כפסקאות נפרדות (בשתי יחידות סמוכות), כך
                # שאיחוי קודם שלא היה אפשר להחיל בין יחידות מתבטל בו
                taken += 1
                history.append(('s', e))
                for v in [x for x in virtual if _wn((x.get('resT') or [''])[0]) == _wn((texts or [''])[0])]:
                    virtual.remove(v)
                    keep.remove(v)
                    taken += 1
            elif e.get('kind') == 'merge' and _parts_present(slots, texts, e.get('daf'), 'split'):
                # איחוי בין שתי פסקאות שיושבות ביחידות שונות: אי אפשר להחיל בנתוני האתר.
                # נרשם כ"וירטואלי": אם פיצול מאוחר יותר מחזיר את החלקים, שניהם בטלים.
                virtual.append(e)
                history.append(('s', e))
                keep.append(e)
            else:
                lost.append(e)
                keep.append(e)
            return
        was, now = _wn(e.get('was', '')), _wn(e.get('now', ''))
        if e.get('ps') is None and _echo(e, history) and not _ctx_exact(e, slots):
            taken += 1                  # הד של מצב שלפני שינוי מבנה
            return
        s = by_key.get(e.get('k'))
        # פרומפט 43: מפתח קפוא (u12.3~<זמן>) נבדק קודם במקומו המקורי, כמו בדפדפן (locate)
        if s is None and '~' in str(e.get('k') or ''):
            s = by_key.get(str(e.get('k')).split('~')[0])
        # פרומפט 112 (6.12.2026): מפתח שמצביע לדף רחוק (יותר משני דפים, ארבעה עמודים) אינו מקומה של העריכה. בסנהדרין
        # צג. מפתח קפוא ישן הוזז בקיפול אל שורה "אמר להם:" בדף צ:, והעריכה נחשבה "כבר בספר" ונעלמה מצג.
        # (ציון הדף של עריכה סוטה לפעמים בעמוד או שניים - שם המפתח הוא שמאתר נכון, ולכן הגבול רחב)
        if s is not None and e.get('daf') and s.get('daf'):
            _k0, _k1 = _daf_key(e.get('daf')), _daf_key(s.get('daf'))
            if _k0 is not None and _k1 is not None and abs(_k0 - _k1) > 4:
                s = None
        if s is None or not (_teq(s['t'], was) or _teq(s['t'], now)):
            k0 = _daf_key(e.get('daf'))
            win = [x for x in slots
                   if k0 is None or _daf_key(x['daf']) is None
                   or abs(_daf_key(x['daf']) - k0) <= 1]
            s = None
            for want in (was, now):
                hits = [x for x in win if x['t'] == want]
                if not hits and want:
                    hits = [x for x in win if _teq(x['t'], want)]
                cx = e.get('ctx') if isinstance(e.get('ctx'), dict) else None
                if len(hits) > 1 and cx and (cx.get('b') or cx.get('a')):
                    ix = {id(x): i for i, x in enumerate(slots)}
                    def _ok(x):
                        i = ix[id(x)]
                        p = slots[i - 1] if i > 0 else None
                        n = slots[i + 1] if i + 1 < len(slots) else None
                        return ((not cx.get('b') or (p is not None and p['t'][-40:] == _wn(cx['b'])))
                                and (not cx.get('a') or (n is not None and n['t'][:40] == _wn(cx['a']))))
                    hits = [x for x in hits if _ok(x)]
                if len(hits) == 1:
                    s = hits[0]; break
        rebased = False
        if s is None:
            s = _rebase_slot(e, history, slots)
            rebased = s is not None
        if s is None:
            if _absorbed(e, history):
                taken += 1              # התוצאה כבר נעשתה בידי שינוי המבנה
                history.append(('t', was, now))
                return
            if not now and any(h[0] == 't' and not h[2] and _teq(h[1], was) for h in history):
                taken += 1              # מחיקה שנרשמה פעמיים: הראשונה כבר הוחלה (6.11.2026)
                return
            # פרומפט 86: עריכה חוזרת באותו מפתח אחרי קיפול. הדפדפן שומר את was המקורי של המפתח, אבל
            # הנוסח הקודם של מיכאל באותה שורה (באותו מפתח ובאותו was) כבר נכנס לספר - שם היא נמצאת.
            # רק בסוף, כשאין דרך אחרת, ורק מחוץ לתיבת משנה.
            ps_ = _prior_slot(e, slots, _arch_prev)
            if ps_ is not None and (ps_.get('unit') or {}).get('k') != 'm' and not _teq(ps_['t'], now):
                s = ps_
                rebased = True
            sp = None if (s is not None or not _late[0]) else _splice_slot(e, slots)
            if sp is not None:
                x, h = sp
                _eff = {'was': _bare(x['holder'][x['key']] if isinstance(x['key'], int) else x['holder'].get(x['key'], '')),
                        'wasH': x['holder'][x['key']] if isinstance(x['key'], int) else x['holder'].get(x['key'], '')}
                x['holder'][x['key']] = h
                x['t'] = _wn(_bare(h))
                history.append(('t', was, now))
                done += 1
                keep.append(e)
                PLAN.append(('text', e, _eff))
                return
            if s is None:
                lost.append(e); keep.append(e); return
        if e.get('ps') == 'mi' and s['t'] in (was, now) and (s.get('unit') or {}).get('k') == 'm':
            taken += 1                  # שורת משנה שכבר בתוך התיבה (הגיעה מן הוורד)
            history.append(('t', was, now))
            return
        if _teq(s['t'], now) and e.get('ps') is None:
            # הטקסט זהה גם כשרק סגנון התו השתנה (הדגשה, מפרשים וכד'), ולכן
            # "כבר בוורד" נקבע רק כשגם ה-HTML זהה. אחרת התיקון מוחל.
            raw = s['holder'][s['key']] if isinstance(s['key'], int) else s['holder'].get(s['key'], '')
            if e.get('nowH') is None or _norm_h(raw) == _norm_h(e['nowH']):
                taken += 1                  # כבר הגיע מן הוורד - יוצא מן הקובץ
                history.append(('t', was, now))
                return
        if not (_teq(s['t'], was) or _teq(s['t'], now)) and not rebased:
            lost.append(e); keep.append(e); return
        # פרומפט 77 (22.11.2026), כלל ברזל לתיבת משנה: עריכה אינה מחליפה פסקת משנה בטקסט שאינו
        # במשניות המסכת (שבת ק.: ברייתא "מבוי ששוה" נכתבה לתוך משנה ג אחרי רצף איחויים). תיקון קל מותר.
        # נחסמה - אינה נכתבת, ונרשמת לתור "לבדיקה" גלוי למנהל (data/fold/review), לא נפילה שקטה.
        if (s.get('unit') or {}).get('k') == 'm' and s['key'] not in ('mb', 'mbw') and now \
                and not _teq(s['t'], now) and e.get('ps') in (None, '', 'mi'):
            _ok, _why = mishna_guard.guard(slug, _bare(s['holder'][s['key']] if isinstance(s['key'], int)
                                                       else s['holder'].get(s['key'], '')), now)
            if not _ok:
                lost.append(e); keep.append(e)
                MG_BLOCKED.append(dict(e, why=_why, slot=s['k']))
                qa.append(('שומר המשנה', 'עריכה בדף %s לא נכתבה לתוך תיבת המשנה: %s. %r'
                           % (e.get('daf'), _why, now[:60])))
                return
        _eff = {'was': _bare(s['holder'][s['key']] if isinstance(s['key'], int) else s['holder'].get(s['key'], '')),
                'wasH': s['holder'][s['key']] if isinstance(s['key'], int) else s['holder'].get(s['key'], '')}
        h = e.get('nowH')
        if h is None: h = html.escape(now)
        # אות הקטע שבוורד נשמרת כשהתיקון נרשם בלעדיה (ראה _nolbl)
        _lm = _LBL.match(s['t'])
        if _lm and now and not _LBL.match(now) and not _LBL.match(was) and _nolbl(s['t']) == was:
            h = _lm.group(1) + ' ' + h
        if isinstance(s['key'], int): s['holder'][s['key']] = h
        else: s['holder'][s['key']] = h
        s['t'] = _wn(_bare(h))
        history.append(('t', was, now))
        if s['key'] == 'mbw':
            _m = mishna_box.MBW.match(_bare(h))
            if _m and mishna_box.num(_m.group(1)):
                s['holder']['mb'] = mishna_box.num(_m.group(1))
                s['holder']['mbh'] = 'word'
        ps = e.get('ps')
        if ps == 'mi':
            # פרומפט 77: שורה שנכנסת לתיבת המשנה חייבת להימצא במשניות המסכת
            _c = mishna_guard.coverage(slug, now)
            if _c is not None and _c < mishna_guard.COV_MIN:
                lost.append(e); keep.append(e)
                MG_BLOCKED.append(dict(e, why='שורה שאינה במשניות (כיסוי %.2f) סומנה להיכנס לתיבת המשנה' % _c, slot=s['k']))
                qa.append(('שומר המשנה', 'שורה שאינה במשניות לא הוכנסה לתיבת המשנה בדף %s: %r' % (e.get('daf'), now[:60])))
                return
            moved = _mishna_line(pages, s, h)
            if moved is None:
                lost.append(e); keep.append(e)
                qa.append(('שורת משנה', 'שורה שסומנה להיכנס לתיבת המשנה אינה השורה האחרונה לפני תיבה: %r'
                           % (now[:60],)))
                return
            e['k'] = moved
            done += 1
            keep.append(e)
            PLAN.append(('text', e, _eff))
            reslot()
            return
        if ps is not None and s['key'] == 'a' and s['holder'].get('k') in ('dh', 'nose'):
            # נושא משנה / ד"ה משנה שהוחזר לגוף: היחידה הופכת ליחידת גוף רגילה,
            # והחלון שלה (אם יש) עובר למקום של יחידת גוף.
            u = s['holder']
            u['l'] = [[(ps or '').strip(), h]]
            u['a'] = u.pop('w', '')
            u['k'] = 'u'
            u.pop('s', None)
            e['k'] = 'u%s.1' % u['id']
            done += 1
            keep.append(e)
            PLAN.append(('text', e, _eff))
            reslot()
            return
        if ps is not None and isinstance(s['key'], int):
            keepsp = ' '.join(c for c in (s['holder'][0] or '').split()
                              if c[:1] in 'ba' and c[1:].isdigit())
            # "רווח לפני" הוא חצי שורה; הסרתו מחזירה לאפס
            if 'mu' in (ps or '').split():
                keepsp = 'b0 a0'          # מעוין (פרומפט 53): בלי רווח לפני
            elif 'sp' in (ps or '').split():
                keepsp = 'b1 a0'
            elif 'sp' in (s['holder'][0] or '').split():
                keepsp = 'b0 a0'
            s['holder'][0] = (ps + ' ' + keepsp).strip()
        done += 1
        e['k'] = s['k']
        keep.append(e)
        PLAN.append(('text', e, _eff))

    for e in edits:
        _one(e)
    # ח (6.11.2026): תיקון שנשען על תוצאה של תיקון אחר שנרשם בזמן מאוחר יותר
    # (כותרת צד על שורה שתיקון אחר כתב, הצעת סכם) לא אותר במעבר הראשון והיה
    # תלוש - בדף נראה, באתר ובהדפסה לא. מעבר חוזר על התלושים עד שאין התקדמות.
    # בטוח: תיקון מוחל רק כשהנוסח שלו נמצא בדיוק.
    for _round in range(5):
        _pend=[x for x in lost if not any(x is v for v in virtual)]
        if not _pend: break
        _before=len(_pend)
        for x in _pend:
            lost[:]=[y for y in lost if y is not x]; keep[:]=[y for y in keep if y is not x]
        for x in sorted(_pend, key=lambda z: z.get('t') or 0):
            _one(x)
        if len([x for x in lost if not any(x is v for v in virtual)])>=_before: break
    # פרומפט 86: סבב אחרון - was שהוא תחילת פסקה או סופה (כמו spliceLocate בדפדפן), למה שעדיין תלוש
    _late[0] = True
    _pend = [x for x in lost if not any(x is v for v in virtual) and not x.get('op')]
    if _pend:
        for x in _pend:
            lost[:] = [y for y in lost if y is not x]; keep[:] = [y for y in keep if y is not x]
        for x in sorted(_pend, key=lambda z: z.get('t') or 0):
            _one(x)
    keep.sort(key=lambda z: z.get('t') or 0)
    lost.extend(virtual)
    if lost:
        qa.append(('תיקון תלוש',
                   '%d תיקונים שנעשו באתר לא אותרו בקובץ הוורד ואינם מוחלים. '
                   'הפסקה שלהם השתנתה מאז. הראשון: %r'
                   % (len(lost), (lost[0].get('was')
                                  or ' | '.join(lost[0].get('texts') or []))[:60])))
    if taken:
        qa.append(('תיקון שנקלט',
                   '%d תיקונים כבר נמצאים בקובץ הוורד והוסרו מקובץ התיקונים' % taken))
    _nrec = len(_rec)
    keep[:] = [x for x in keep if not x.get('_rec') and not x.get('_chain')]
    # שרשרת שלא הוחלה כיחידה (lost) - הרשומות שלה עצמן נשארות בקובץ
    for x in lost:
        if x.get('_chain'):
            keep.extend(x['_chain'])
    lost[:] = [y for x in lost for y in (x['_chain'] if x.get('_chain') else [x])]
    keep.sort(key=lambda z: z.get('t') or 0)
    edits = _edits0
    if len(keep) != len(edits) - _nrec:
        # המצבות נשארות בקובץ עד שהאפייה רואה שהשרת מחק (tools/pull_edits.py)
        doc['edits'] = sorted(keep + _tombs, key=lambda z: z.get('t') or 0)
        io.open(path, 'w', encoding='utf-8', newline='\n').write(
            json.dumps(doc, ensure_ascii=False, indent=1))
        print('קובץ התיקונים של %s: %d נשארו, %d נקלטו בוורד' % (slug, len(keep), taken))
    print('תיקוני האתר ב%s: %d הוחלו, %d נקלטו כבר, %d תלושים'
          % (slug, done, taken, len(lost)))
    # b (6.11.2026): התיקונים שכבר בנתונים (הוחלו בבנייה או נמצאו בוורד). הדפדפן אינו מחיל אותם שוב
    # מעל הנתונים שכבר נושאים אותם: החלה חוזרת של כותרת צד / איחוי / פיצול כפלה שורות בדף ובהדפסה.
    _mg_review(slug)
    _lost_t = {x.get('t') for x in lost}
    baked = sorted(({x.get('t') for x in edits if x.get('t') is not None} - _lost_t) | _abs)
    return {'n': len(edits), 'taken': taken, 'lost': len(lost), 'done': done, 'b': baked}


# סיווג המכשיר (טלפון / טאבלט / מחשב) לפני הציור הראשון, כדי שהמעטפת לא תקפוץ.
# זהה ל-classify ב-mobile.js. פרומפט 93 (25.11.2026): הסיווג לפי המכשיר הפיזי, לא לפי innerWidth -
# הגדלת הדף (Ctrl ועוד +) במחשב מקטינה את innerWidth, ואסור שתהפוך מחשב לטלפון ותעלים את מסילת הצד.
# מגע (pointer:coarse): המידות הן של המסך (screen), בכיוון הנוכחי. טלפון: רוחב עד 767 או צד קצר מתחת ל-500.
# טאבלט: מגע וגדול. בלי מגע: טלפון רק כשהמסך עצמו צר מאוד (פחות מ-460, למשל הדמיית טלפון), אחרת מחשב.
DEV_CLASS_JS = (
  "(function(){try{var d=document.documentElement,w=innerWidth,h=innerHeight,S=screen,sa=S.width||w,sb=S.height||h,"
  "mn=Math.min(sa,sb),mx=Math.max(sa,sb),sw=w>h?mx:mn,co=matchMedia('(pointer:coarse)').matches,"
  "ph=co?(sw<768||mn<500):mn<460,tb=!ph&&co&&mn>=500&&mx<=1400;"
  "d.classList.add(ph?'dev-phone':tb?'dev-tab':'dev-desk');d.classList.add(w>h?'land':'port');"
  # מחשב צר (חלון צר או דף מוגדל): המסילה נשארת בצד בעמודה מצומצמת, כמו בטלפון, והטקסט מתכווץ
  # הרוחב הקובע הוא רוחב עמודת הטקסט בפועל (כשמגירת "מקור" או צורת הדף פתוחות לצדה, היא צרה), חלקי הגדלת הדף שבתצוגה.
  "var n=function(){var z=1;try{z=+localStorage.getItem('lg-vz')||1}catch(e){}"
  "var f=document.getElementById('flow'),fw=f&&f.clientWidth?f.clientWidth:innerWidth;"
  "d.classList.toggle('dev-narrow',d.classList.contains('dev-desk')&&self===top&&fw/z<640&&!/[?&]print=1/.test(location.search))};n();"
  "addEventListener('resize',n);document.addEventListener('DOMContentLoaded',function(){n();"
  "if(window.MutationObserver)new MutationObserver(n).observe(document.body,{attributes:true,attributeFilter:['class']})})}catch(e){}})();")

# פרומפט 93: כללי הטלפון שבשאילתות max-width חלים רק על טלפון/טאבלט (html:not(.dev-desk)).
# במחשב מוגדל הרוחב ב-CSS קטן, אבל המסילה, כפתור המפרשים והחלונות בצד נשארים במקומם.
_DEV_MQ = ('@media screen and (max-width:760px){', '@media screen and (max-width:900px){')
_DEV_PRE = 'html:not(.dev-desk)'


def _dev_sel(sel):
    out = []
    for one in re.split(r',(?![^()]*\))', sel):
        t = one.strip()
        if not t:
            continue
        # :where - בלי תוספת ספציפיות, כדי שבטלפון סדר הכללים יישאר בדיוק כפי שהיה
        if t.startswith(':root'):
            out.append(':root:where(:not(.dev-desk))' + t[5:])
        elif re.match(r'html(?![\w-])', t):
            m = re.match(r'html((?::[\w-]+(?:\([^()]*\))?|\.[\w-]+)*)', t)
            out.append('html' + m.group(1) + ':where(:not(.dev-desk))' + t[m.end():])
        else:
            out.append(':where(' + _DEV_PRE + ') ' + t)
    return ','.join(out)


def _dev_block(inner):
    """מוסיף את התחילית לכל בורר בגוף שאילתת מדיה (כללים שטוחים, עם הערות)."""
    o, i, n = [], 0, len(inner)
    while i < n:
        if inner.startswith('/*', i):
            j = inner.index('*/', i) + 2; o.append(inner[i:j]); i = j; continue
        if inner[i].isspace():
            o.append(inner[i]); i += 1; continue
        a = inner.index('{', i); b = inner.index('}', a)
        if '{' in inner[a + 1:b]:
            raise SystemExit('עצירה: שאילתת מדיה מקוננת בתוך כללי הטלפון - _dev_block אינו תומך')
        o.append(_dev_sel(inner[i:a]) + inner[a:b + 1]); i = b + 1
    return ''.join(o)


def dev_scope(css):
    """פרומפט 93: כל שאילתת max-width:760/900 במסך - רק לטלפון/טאבלט. שער: לא נשארת אף אחת בלי תחילית."""
    for mq in _DEV_MQ:
        k = 0
        while True:
            k = css.find(mq, k)
            if k < 0:
                break
            st = k + len(mq); dep, j = 1, st
            while dep:
                c = css[j]; dep += (c == '{') - (c == '}'); j += 1
            body = css[st:j - 1]
            nb = _dev_block(body)
            css = css[:st] + nb + css[j - 1:]
            k = st + len(nb)
    return css


# ---------------------------------------------------------------------------------------------
# הסרגל העליון של דף המסכת (פרומפט 28, 9.11.2026): שלוש קבוצות ברורות, בלי גלישה ובלי חיתוך.
#   ימין - "היכן אני": לוגו, הצטרפות לקיצור הדף היומי, נ"ך המפורש, ובורר אחד משולב מסכת · פרק · דף.
#   מרכז - חיפוש.
#   שמאל - כלי הלימוד: מקור, תוס', תצוגה, שיתוף, עוד. כלי המנהל באזור נפרד בקצה, ואינם נראים לגולש.
# כל המזהים וכל הפונקציות של הסרגל הקודם נשמרו (רק עברו מקום); הרשימה המלאה לפני ואחרי בדוח פרומפט 28.
# העיצוב: tools/topbar.css, וההתנהגות (הזזת כלי המנהל, הצטרפות, רצועת הווטסאפ, הסתרה בגלילה): tools/topbar.js.
WA_JOIN = 'https://chat.whatsapp.com/GDrBQEh14zI5r7tx4JP9oU'
NACH_URL = 'https://nach.leokmei.com/'


def bar_html(masechet, tzbtn='', tosbtn='', altbtn='', bkbtn='', hgbtn=''):
  ic = lambda n, c='ic': '<svg class="%s" aria-hidden="true"><use href="#i-%s"/></svg>' % (c, n)
  return (
  '<div class="bar" id="bar">'
  # ---- ימין: היכן אני
  '<div class="bg loc" data-pri="0">'
  # 21.12.2026 (בקשת המנהל): כפתור בית קבוע - תמיד גלוי, גם במצב עריכה וגם כשהשם של הלוגו מוסתר
  '<button type="button" id="homebtn" class="ib stk" onclick="location.href=\'index.html\'" title="דף הבית" aria-label="דף הבית">' + ic('home') + '</button>'
  '<a href="index.html" class="brand" title="דף הבית" style="text-decoration:none"><img class="lg" src="brand/shaar-v2/shaar-zohar-96.webp" alt="" width="20" height="30"><span class="nm">לאוקמי גירסא</span></a>'
  '<a id="wajoin" class="tbpill tbwa" href="' + WA_JOIN + '" target="_blank" rel="noopener" data-join="bar" title="הצטרפות לקיצור הדף היומי בווטסאפ" aria-label="הצטרפות לקיצור הדף היומי בווטסאפ">' + ic('wa') + '<span class="t"><span class="lng">הצטרפות לקיצור הדף היומי</span><span class="sht">הצטרפות</span></span></a>'
  '<a class="tbpill tbnach rs-sis" href="' + NACH_URL + '" target="_blank" rel="noopener" data-rs="נך-סרגל" title="נ״ך המפורש" aria-label="נ״ך המפורש">' + ic('nach') + '<span class="t">נ״ך המפורש</span></a>'
  '<div class="where" role="group" aria-label="היכן אני: מסכת, פרק ודף">'
  '<button type="button" class="mn pkb" id="pkmas" aria-haspopup="listbox" aria-expanded="false" title="מסכת">' + masechet + '<i class="pkar"></i></button>'
  '<span class="wsep" aria-hidden="true">·</span>'
  '<select id="peresel" title="פרק" aria-label="פרק"></select>'
  '<span class="wsep" aria-hidden="true">·</span>'
  '<div class="seg nav" role="group" aria-label="ניווט בין דפים"><button onclick="goDaf(-1)" aria-label="הדף הקודם" title="דף קודם (Ctrl+חץ ימינה)">' + ic('right') + '</button>'
  '<select id="dafsel" title="קפיצה לדף" aria-label="דף" hidden></select>'
  '<button type="button" class="pkb pkd" id="pkdaf" aria-haspopup="listbox" aria-expanded="false" title="דף"><span id="pkdl"></span><i class="pkar"></i></button>'
  '<button onclick="goDaf(1)" aria-label="הדף הבא" title="דף הבא (Ctrl+חץ שמאלה)">' + ic('left') + '</button></div></div>'
  '<span class="daf" id="curdaf" hidden></span></div>'
  # ---- מרכז: חיפוש
  '<div class="bg sr" data-pri="0"><label class="sfield">' + ic('search', 'ic sm') + '<input id="q" type="search" placeholder="חיפוש ב' + masechet + '" aria-label="חיפוש ב' + masechet + '" oninput="search(this.value)" onfocus="search(this.value)" title="חיפוש במסכת"></label></div>'
  # ---- שמאל: כלי הלימוד, עד חמישה גלויים
  '<div class="bg tools" data-pri="1">'
  '<button id="gmbtn" class="ib stk" onclick="gemaraBtn()" title="הגמרא בצד הדף (מ)">' + ic('book') + '<span class="t">מקור</span></button>'
  + tosbtn +
  # 23.12.2026 (מיכאל): "להורדה" - כפתור בולט לכל לומד; "הדפסה" (טווחים, B5, חוברת כיס) נשארה למנהל בלבד
  '<button id="dlbtn" type="button" onclick="if(window.dlOpen)dlOpen()" title="הורדת פרק לקובץ, עם תוספות או בלי">' + ic('download') + '<span>להורדה</span></button>'
  '<span class="dd" data-label="תצוגה"><button id="vwbtn" class="ddb ib stk" onclick="ddToggle(this)" aria-haspopup="menu" title="תצוגה">' + ic('view') + '<span class="t">תצוגה</span></button>'
  '<div class="ddp vwp">'
  '<div class="sml">אופן התצוגה</div>'
  '<div class="vseg" role="group" aria-label="אופן התצוגה"><button id="vbtn" class="keep" onclick="setView(\'vert\')" title="טור אחד בגלילה">טור אחד</button><button id="bkbtn" class="keep" onclick="setView(\'book\')" title="עמודי ספר זה לצד זה">ספר</button></div>'
  '<button id="cbtn" hidden onclick="setView(\'col\')" title="טורים">טורים</button>'
  '<select id="shsel" style="display:none" onchange="setSheets(this.value)" title="מספר גיליונות"><option value="1">גיליון אחד</option><option value="2">שני גיליונות</option><option value="3">שלושה גיליונות</option></select>'
  '<div class="sml">גודל הגופן</div>'
  '<div class="row3"><button onclick="fs(-2)" title="הקטנה (Ctrl+מינוס)" aria-label="הקטנת הגופן">א<span class="pm">-</span></button><button id="fsnow" data-fs="18" onclick="setFs(18)" title="חזרה לגודל הרגיל">רגיל</button><button onclick="fs(2)" title="הגדלה (Ctrl+פלוס)" aria-label="הגדלת הגופן">א<span class="pm">+</span></button></div>'
  '<div class="sml">הגדלת הדף (הטקסט והמסילה יחד)</div>'
  '<div class="row3" id="vzrow"><button onclick="vz(-1)" title="הקטנת הדף כולו" aria-label="הקטנת הדף">הקטן</button><button id="vznow" onclick="vz(0)" title="חזרה לגודל הרגיל">100%</button><button onclick="vz(1)" title="הגדלת הדף כולו: הטקסט, המסילה וכפתורי הצד נשארים במקומם" aria-label="הגדלת הדף">הגדל</button></div>'
  '<button id="nkbtn" class="swrow keep" role="switch" aria-checked="false" style="display:none" onclick="nikud()" title="ניקוד המשניות"><span>ניקוד</span><i class="sw" aria-hidden="true"></i></button>'
  '<div class="acc"><div class="sml">נגישות</div><button id="hcbtn" class="swrow sm keep" role="switch" aria-checked="false" onclick="hcToggle()" title="ניגודיות גבוהה"><span>ניגודיות גבוהה</span><i class="sw" aria-hidden="true"></i></button></div>'
  '</div></span>'
  '<button id="lkshbtn" class="ib stk lk-sh-btn" type="button" onclick="if(window.LKShare)LKShare.page()" aria-label="שיתוף הדף" title="שיתוף">' + ic('share') + '<span class="t">שיתוף</span></button>'
  '<span class="dd" data-label="עוד"><button id="morebtn" class="ddb ib stk" onclick="ddToggle(this)" aria-haspopup="menu" aria-label="עוד" title="עוד">' + ic('dots') + '<span class="t">עוד</span></button>'
  '<div class="ddp morep">'
  '<button onclick="panel(\'toc\')" title="נושאי הסוגיות">' + ic('list') + 'תוכן העניינים</button>'
  '<button onclick="panel(\'am\')" title="אמוראים ותנאים">' + ic('users') + 'אמוראים</button>'
  '<button id="rsmenu" style="display:none" onclick="rashiOpen()" title="רש״י שזור בגמרא המנוקדת, כל דיבור מתחת לשורה שהוא מפרש">' + ic('book') + 'רש״י על הגמרא</button>'
  '<style>#prbtn{display:none}body.adm #prbtn{display:flex}</style><button id="prbtn" onclick="prnOpen()" title="הדפסה לקובץ PDF (מנהל)">' + ic('print') + 'הדפסה</button>'
  '<style>#prallbtn{display:none}body.adm #prallbtn{display:flex}</style><button id="prallbtn" onclick="if(window.prnWholeQuick)prnWholeQuick()" title="כל המסכת בקובץ אחד: A4, עם תוס\', השיננא בסוף. אם יש קובץ מוכן מן הנוסח הנוכחי - הוא יורד מיד (מנהל)">' + ic('print') + 'הפק מסכת שלמה</button>'
  + altbtn +
  '<button id="quizbtn" onclick="quizDaf()" title="שאלות על הדף">' + ic('quiz') + 'שאלות על הדף</button>'
  '<button id="offbtn" onclick="if(window.offOpen)offOpen()" title="שמירת המסכת במכשיר, ללימוד גם בלי חיבור לאינטרנט">' + ic('down') + 'לימוד בלי חיבור</button>'
  '<button id="zgbtn" onclick="zgOpen()" title="הזוהר על הסוגיא">' + ic('star') + 'הזוהר על הסוגיא</button>'
  + tzbtn +
  '<button id="dybtn" onclick="dafYomi()" title="הדף של היום">' + ic('cal') + 'הדף היומי</button>'
  '<button id="helpbtn" onclick="helpCard()" title="עזרה">' + ic('help') + 'עזרה</button>'
  '<hr>'
  '<button onclick="suggest()" title="שאלה, הערה או מקור">' + ic('flag') + 'שאלה, הערה או מקור</button>'
  '<button onclick="mineOpen()" title="ההצעות ששלחת">' + ic('inbox') + 'ההצעות שלי</button>'
  '<button class="nonadm-b" onclick="askAdminWord()" title="כניסת מנהל">' + ic('user') + 'כניסת מנהל</button>'
  '</div></span></div>'
  # ---- מצב העריכה (מנהל, בזמן עריכה בלבד). "איחוי שורות" עבר לכאן: כלי מנהל בעורך בלבד
  '<div class="bg edonly dd" id="edstat" data-pri="0"><button class="ddb ib" id="edpubbtn" onclick="ddToggle(this)" aria-haspopup="menu" title="מצב הפרסום">' + ic('upload') + '<span id="edpub" class="edpub"></span></button><span id="edn" hidden></span>'
  '<div class="ddp"><button id="edpushbtn" class="primary" onclick="pubNow(1)" title="שמירה ופרסום מיידי (Ctrl+ד)">פרסם עכשיו</button>'
  '<button onclick="panel(\'ed\')" title="רשימת העריכות שלי">העריכות שלי</button>'
  '<button onclick="keysCard()" title="קיצורי מקשים (Ctrl+/)">קיצורי מקשים</button>'
  '<button id="fbtn" class="adm-only-b keep" onclick="squeeze()" title="דחיסה עדינה של מילה בודדת שגלשה לשורה (מנהל)">איחוי שורות</button>'
  '<button id="ntedit" class="adm-b" onmousedown="event.preventDefault()" onclick="ntAdd()" title="הערה פרטית לקלוד (Ctrl+Alt+י)">הערה לקלוד</button>'
  '<button id="mineedit" style="display:none" onclick="mineOpen()" title="ההצעות ששלחת">ההצעות שלי</button></div>'
  '<span id="procnote" class="edpub"></span>'
  '<button class="ib" onmousedown="event.preventDefault()" onclick="edUndoBtn()" aria-label="בטל" title="בטל (Ctrl+ז)">' + ic('undo') + '<span class="t">בטל</span></button>'
  # 26.11.2026: גודל האותיות גם במצב עריכה (תפריט "תצוגה" מוסתר בעריכה, ולכן הכפתורים כאן)
  '<span class="edfs" role="group" aria-label="גודל האותיות"><button class="ib" onmousedown="event.preventDefault()" onclick="fs(-2)" aria-label="הקטנת האותיות" title="הקטנת האותיות (Ctrl+מינוס)">א<span class="pm">-</span></button><button class="ib" onmousedown="event.preventDefault()" onclick="fs(2)" aria-label="הגדלת האותיות" title="הגדלת האותיות (Ctrl+פלוס)">א<span class="pm">+</span></button></span></div>'
  # ---- מנהל: אזור נפרד בקצה השמאלי. לגולש רגיל נשאר בו רק "הצע תיקון" העדין.
  '<div class="bg admz edsw" data-pri="0" id="admz">'
  # פרומפט 40: "עריכה" ראשון באזור (הקרוב למרכז), כדי שלעולם לא יידחק אל מחוץ למסך
  '<button id="edbtn" class="tgl" role="switch" aria-checked="false" onclick="editBtn()" title="עריכה (F2 או Ctrl+Alt+ק)">עריכה</button>'
  '<span class="admlbl" aria-hidden="true">מנהל</span>'
  # 21.12.2026: תור ההצעות של הגולשים - כפתור גלוי באזור המנהל (לא רק בתוך "כלים"), עם מונה
  '<button id="sqtop" class="ib" style="display:none" onclick="sqOpen()" title="הצעות תיקון שהגולשים שלחו וממתינות להכרעתך">' + ic('inbox') + '<span class="t">הצעות</span><span class="badge" id="sqtopn"></span></button>'
  '<span class="admslot" id="admslot"></span>'
  '<span class="dd admdd"><button id="admbtn" class="ddb ib" onclick="ddToggle(this)" aria-haspopup="menu" title="כלי המנהל">' + ic('gear') + '<span class="t">כלים</span></button>'
  '<div class="ddp admp">'
  '<button id="sqbtn" style="display:none" onclick="sqOpen()" title="הצעות שממתינות להכרעתך">' + ic('inbox') + 'הצעות ממתינות</button>'
  # 21.12.2026: הנתונים בראש התפריט, כדי שיימצאו
  '<button onclick="location.href=\'admin-prints.html\'" title="כמה הדפיסו והורידו להדפסה: מה, מתי, מאיזו עיר והאם הושלם">' + ic('print') + 'נתוני הדפסות והורדות</button>'
  '<button onclick="location.href=\'admin-stats.html\'" title="כמה נכנסו, לאילו דפים ומאיפה">' + ic('users') + 'נתוני גלישה</button>'
  '<button onclick="prnOpenBook()" title="חוברת A5 להדפסה וקיפול">' + ic('print') + 'הדפס לחוברת</button>'
  '<button onclick="toPdf()" title="כל המסכת ל-PDF">' + ic('print') + 'כל המסכת ל-PDF</button>'
  # פרומפט 51: הוורד הוא תוצר, מופק בדפדפן מן הדף כפי שהוא עכשיו (כולל עריכות היום), בסגנונות הספר
  '<button onclick="wordExport(this)" title="הוורד של המסכת כפי שהיא עכשיו, כולל עריכות היום">הורד וורד</button>'
  '<button id="lnbtn" onclick="lnOpen()" title="מה נלמד מהתיקונים שלך">הלמידה היומית</button>'
  '<button id="ntbtn" onclick="ntOpen()" title="הערות פרטיות לקלוד">הערות לקלוד</button>'
  '<button onclick="panel(\'qa\')" title="חריגות שנמצאו בהמרת הקובץ">חריגות המרה</button>'
  + bkbtn +
  ('<span class="admhg">' + hgbtn + '</span>' if hgbtn else '') +
  '<div id="admx"></div>'
  '</div></span>'
  '</div>'
  '<div class="bg" id="edtools" hidden></div></div>')


def build(json_path, out_path, masechet, hagaha=False, sources=None, spacing=None):
  blocks = json.load(open(json_path, encoding='utf-8'))
  _BLOCKS_SHA['v'] = blocks_sha(blocks)
  spacing = spacing or {}

  # ---------- ג1: סולם הכותרות נמדד לעין, לא בנקודות נקובות ----------
  # וילנא מודגש גדול לעין בהרבה מפרנקריהל באותו גודל נקוב: גובה תיבת
  # הדיו שלו הוא 1.017 של ה-em מול 0.933. לכן גודל האות של כל כותרת
  # נגזר כאן מגובה האותיות שנמדד בקובץ הגופן עצמו, וכך היחס שהלומד
  # רואה הוא היחס שנקבע: נושא = גוף כפול 10/9, משנה = כגוף, ודיבור
  # המתחיל של משנה = משנה כפול 8/9. סוכן סריקת התצוגה מאמת את אותם
  # מספרים בדפדפן, ב-canvas measureText.
  _fd = os.path.join(os.path.dirname(os.path.abspath(out_path)), 'fonts')
  def _ink(name, dflt):
      pth = os.path.join(_fd, name)
      try: return font_ink.ink_per_em(pth) if os.path.exists(pth) else dflt
      except Exception: return dflt
  I_body = _ink('frank.ttf', 0.9331)       # גוף: FrankRuehl
  I_fb   = _ink('frank-b.ttf', 1.1960)     # מודגש: PFT_Frank Bold
  I_v700 = _ink('vilna-b.otf', 1.0173)     # משנה ונושא: BA Vilna Bold
  I_v900 = _ink('vilna-xb.otf', 1.0173)    # דיבור המתחיל: BA Vilna Extra-Bold
  # 6.10.2026 (לווקר): המשנה גדלה בשתי נקודות (9 -> 11), ד"ה משנה זהה לה, ונושא
  # אינו גדול מד"ה משנה. תנאי המשנה (M-2) והסבר (M-1) נגזרים ב-CSS מן המשנה עצמה.
  MISHNA_PT = 9.0 + MISHNA_RAISE_PT
  K_INK    = I_body / I_v700
  K_MISHNA = K_INK * MISHNA_PT / 9.0
  K_DH     = I_body / I_v900 * MISHNA_PT / 9.0      # ד"ה משנה = משנה
  assert abs(K_DH - K_MISHNA * I_v700 / I_v900) < 1e-9
  # ההדגשה שהדפדפן מייצר מפרנקריהל קיצונית ומכוערת, ולכן ההדגשה היא
  # גופן ממש: PFT_Frank Bold. הוא גדול בהרבה ליחידת em (1.196 מול
  # 0.933), ו-size-adjust מקטין אותו בדיוק כך שגובה האותיות יהיה כשל
  # הגוף. בלי זה כל מילה מודגשת היתה קופצת בגודל. המספר נמדד ואינו
  # נבחר: זהו בדיוק ה"שתיים פחות" שבעל הפרויקט ראה בעין (7 מול 9).
  K_BOLD   = I_body / I_fb
  # כותרת נושא (13.10.2026, הכרעת בעל הפרויקט): ממורכזת, בגופן PFT Frank
  # מודגש, באותו מספר גופן כמו הטקסט הרץ (9 ב-PFT, שבבסיסו גדול חזותית
  # בכשני מספרים מפרנקריהל). הפנים 'Frank' 700 כבר מכויל ב-size-adjust
  # לגובה האותיות של הגוף, ולכן כאן המקדם הוא היחס הטבעי (1/K_BOLD) -
  # אך כלל קבוע: נושא לעולם אינו גדול חזותית מד"ה משנה (M/9), וכשהוא
  # יוצא גדול - מוקטן עד שווה. היחס נמדד ונרשם בהדפסת הבנייה.
  K_NOSE_NATURAL = 1.0 / K_BOLD
  K_NOSE   = min(K_NOSE_NATURAL, MISHNA_PT / 9.0)    # ביחידות גובה-הדיו של הגוף
  K_NOSE_CAPPED = K_NOSE < K_NOSE_NATURAL - 1e-9
  assert K_NOSE <= MISHNA_PT / 9.0 + 1e-9
  print('נושא: PFT Frank מודגש, גובה דיו %.3f מגוף (טבעי %.3f, ד"ה משנה %.3f)%s' % (
      K_NOSE, K_NOSE_NATURAL, MISHNA_PT / 9.0, ' - הוקטן כדי שלא יעלה על ד"ה משנה' if K_NOSE_CAPPED else ''))

  # ---------- ג3: רשת השורות ----------
  # כל מרווח אנכי בדף נגזר מ-w:spacing של הסגנון בוורד, ולא ממספר
  # שנבחר לעין, והוא מעוגל לחצאי שורה כדי שהטקסט יחזור לרשת.
  _bl = ((spacing.get('Normal') or {}).get('line')) or 11.0
  def _half(v):
      return max(0, min(4, int(round(((v or 0.0) / _bl) * 2))))
  # "רווח לפני" (6.10.2026): הרווח שבין שתי סוגיות הוא חצי שורה בכל
  # המסכתות, בתצוגה, בהדפסה ובעורך. בוורד הסגנון הזה נושא ערכים שונים
  # מקובץ לקובץ (3 או 6 נקודות, ולעתים אפס), ולכן הערך אינו נגזר ממנו:
  # הסגנון קובע רק שיש רווח, וגודלו אחיד.
  SP_BEFORE = ('רווח לפני', 'מרווח 3')
  def sp_cls(style):
      if style in SP_BEFORE:
          return 'b1 a0'
      sp = spacing.get(style) or {}
      return 'b%d a%d' % (_half(sp.get('before')), _half(sp.get('after')))
  def line_ratio(role, dflt=1.0):
      """מרווח השורה של תפקיד, ביחידות שורת הגוף."""
      best = None
      for name, sp in spacing.items():
          if ROLE.get(name) == role and sp.get('line'):
              best = sp['line'] if best is None else max(best, sp['line'])
      return round(best / _bl, 4) if best else dflt

  # מפת הסגנונות יושבת בקובץ אחד, tools/styles_map.py, שגם מסך ההגהה קורא
  # ממנו. עותק שני היה נפרד בשקט ושובר את העיגון שבין שני המסכים.

  def fuse_stars(runs):
      """כוכביות שוורד פיצל לשני קטעי-תו מתאחות לקטע אחד. בלי זה
      שרשרת הליגטורות נקטעת באמצע, והעיטור אינו נוצר."""
      out=[]
      for r in runs:
          if out and set(out[-1]['t'])<=set('* ') and set(r['t'])<=set('* ') \
             and ('*' in out[-1]['t'] or '*' in r['t']):
              out[-1]=dict(out[-1],t=out[-1]['t']+r['t'])
          else: out.append(dict(r))
      return out

  def disp(t):
      """הטקסט כפי שהוא מוצג. סמן החץ הוא סמן פריסה של וורד - מסגרת צפה
      שמצביעה על שורה - ואין לו טעם בדף; וטאב ממילא מתמוטט לרווח בהטמעת
      HTML. הנתונים עצמם אינם משתנים."""
      return re.sub(r'[ ]{2,}', ' ', t.replace(ARROW, ' ').replace('	', ' '))

  def runs_html(runs):
      out=[]
      for r in fuse_stars(runs):
          t=html.escape(disp(r['t'])); c=CS.get(r['cs'])
          if r['b'] and not c: c='b'
          out.append(f'<i class="{c}">{t}</i>' if c else t)
      return ''.join(out)

  # ---------- QA: daf sequence ----------
  HEB='אבגדהוזחטיכלמנסעפצקרשת'
  def gem(s):
      s=s.strip().rstrip('.:').replace('"','').replace("'",'')
      v={'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,'ל':30,'מ':40,'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400}
      return sum(v.get(ch,0) for ch in s)
  def tog(n):
      out='';
      for val,ch in ((400,'ת'),(300,'ש'),(200,'ר'),(100,'ק'),(90,'צ'),(80,'פ'),(70,'ע'),(60,'ס'),(50,'נ'),(40,'מ'),(30,'ל'),(20,'כ'),(10,'י'),(9,'ט'),(8,'ח'),(7,'ז'),(6,'ו'),(5,'ה'),(4,'ד'),(3,'ג'),(2,'ב'),(1,'א')):
          while n>=val: out+=ch; n-=val
      return out.replace('יה','טו').replace('יו','טז')
  qa=[]
  seq=[(b['i'],b['text'].strip()) for b in blocks if b['style']=='דף בצד']
  seen=collections.Counter(); prev=None
  for i,d in seq:
      seen[d]+=1
      if seen[d]>1: qa.append(('כפילות ציון דף',f'"{d}" מופיע שוב (יחידה {i})'))
      key=gem(d)*2+(1 if d.endswith(':') else 0)
      if prev is not None and key!=prev+1 and seen[d]==1:
          miss=[]; k=prev+1
          while k<key: miss.append(tog(k//2)+('.' if k%2==0 else ':')); k+=1
          if miss: qa.append(('עמוד ללא ציון דף','חסר: '+', '.join(miss)+f' (לפני {d})'))
          if key<prev: qa.append(('סדר דפים הפוך',f'"{d}" אחרי {tog(prev//2)}{"." if prev%2==0 else ":"}'))
      prev=max(prev or 0,key)
  unknown=collections.Counter(b['style'] for b in blocks if b['style'] not in ROLE)
  for s,n in unknown.items(): qa.append(('סגנון לא ממופה',f'{s} ({n})'))
  # סגנון שאינו ממופה ומופיע הרבה אינו תקלה קטנה: מדור שלם מאבד את
  # צורתו. המסכת נבנית ומתפרסמת בכל זאת - השמטתה היתה גרועה מכך -
  # אבל היא מסומנת באדום בשער ובבקרה.
  heavy=[f'{s} ({n})' for s,n in unknown.most_common() if n>20]
  # סגנון תו שאינו במפה מאבד את עיצובו בלי שיאמר דבר. הוא נמנה כאן כדי שלא ייפער חור שקט.
  unk_cs=collections.Counter(r['cs'] for b in blocks for r in b['runs'] if r['cs'] and r['cs'] not in CS)
  for s,n in unk_cs.items(): qa.append(('סגנון תו לא ממופה',f'{s} ({n})'))
  heavy+= [f'{s} תו ({n})' for s,n in unk_cs.most_common() if n>20]
  if heavy: qa.insert(0,('טעון תשומת לב','סגנון שאינו ממופה ומופיע הרבה: '+', '.join(heavy[:8])))
  long_anchor=[b for b in blocks if b['style']=='חלון 3' and len(b['text'])>25]
  for b in long_anchor: qa.append(('חלון ארוך',b['text'][:40]))
  # ---------- א: החציצה אחידה בכל המסכתות ----------
  # פסקה שכל תוכנה כוכביות היא חציצה, יהא סגנונה אשר יהא, ומוצגת בעיטור
  # של סוכה. זו אינה משימה של בעל הפרויקט ולכן אינה משימה בבקרה: היא
  # מידע בלבד, באפור. המונים נמדדים כאן ונכתבים גם לדוח.
  hz_all=[(b,hatz_kind(b['text'])) for b in blocks]
  hz_all=[(b,k) for b,k in hz_all if k]
  hz_restyled=[b for b,k in hz_all if k=='star' and ROLE.get(b['style'],'body')!='hatz']
  hz_orn=[b for b,k in hz_all if k=='orn']
  hz_counts=collections.Counter(sum(1 for ch in b['text'] if ch in STAR_CHARS) for b,k in hz_all if k=='star')
  hz_inline=sum(1 for b in blocks if not hatz_kind(b['text']) and any(ch in STAR_CHARS for ch in b['text']))
  hz_stat={'total':len(hz_all),'restyled':len(hz_restyled),'orn':len(hz_orn),
           'byCount':{str(k):v for k,v in sorted(hz_counts.items())},'inline':hz_inline}
  if hz_restyled:
      qa.append(('טופל בתצוגה: כוכביות שסגנונן אינו חציצה',
                 '%d פסקאות כוכביות יושבות בוורד בסגנון אחר (%s) ומוצגות בעיטור החציצה. הוורד לא נגע'
                 % (len(hz_restyled), ', '.join('%s %d'%(s,n) for s,n in
                    collections.Counter(b['style'] for b in hz_restyled).most_common(4)))))
  odd=[(k,v) for k,v in sorted(hz_counts.items()) if k!=3]
  if odd:
      qa.append(('טופל בתצוגה: מספר כוכביות שונה משלוש',
                 'בוורד: '+', '.join('%d פסקאות של %d כוכביות'%(v,k) for k,v in odd)+
                 '. כולן מוצגות בעיטור האחיד של סוכה'))
  if hz_orn:
      qa.append(('טופל בתצוגה: עיטור בגופן שאינו באתר',
                 '%d פסקאות חציצה כתובות בסימני העיטור של גופן BA שאינו באתר, ומוצגות בעיטור האחיד'
                 % len(hz_orn)))
  if hz_inline:
      qa.append(('כוכבית בתוך שורת טקסט',
                 '%d פסקאות שיש בהן כוכבית בתוך הטקסט. אינן חציצה ולא נגעו - לבקרה בלבד' % hz_inline))
  empty_anchor=[b for b in blocks if b['style']=='חלון 3' and not b['text'].strip()]
  if empty_anchor: qa.append(('חלון ריק',f'{len(empty_anchor)} חלונות ריקים'))

  # ---------- pages ----------
  pages=[]  # {daf, perek, perekName, units:[...]}
  cur=None; perek=''; perekName=''; unit=None
  order=[]
  toc=[]
  # ב2 - סמן החץ שבחלון הצד הוא סמן פריסה של וורד, לא הבחנה תוכנית.
  # נמדד בשלושה קבצים (סוכה, ביצה, בבא בתרא): הפסקה שאחרי חלון שכולו חץ
  # היא משנה ב-69 מקרים, גוף ב-52 ונושא ב-2 - כלומר אין לו מובן אחיד.
  # לפיכך חלון שכולו חץ אינו פותח יחידה (בלעדי זה נפתחו עשרות שורות
  # ריקות בדף) ואף אינו מדליק סימון תצוגה. הנתונים נשארים כמות שהם,
  # והמונה מוצג בבקרה כדי שההשמטה לא תהיה שקטה.
  n_hal=0
  pend=None      # חלון הממתין למה שיבוא אחריו: (html, id, כמה חלונות נערמו)
  n_stack=0      # חלון שאין תחתיו טקסט ונערם מעל החלון הבא (ב2)
  n_stack_drop=0 # חלון שנערם מעבר לתקרה ואינו מוצג
  n_tail_win=0   # חלון בסוף המסכת שאין אחריו דבר
  n_hatz_dup=0   # חציצה מיד אחרי חציצה (עיטור ואחריו כוכביות) - מוצגת פעם אחת
  mu_pend=False      # פרומפט 53: חלון מעוין ממתין לפסקת הגוף שאחריו
  def take_pend():
      """החלון הממתין נמסר ליחידה. מונה כמה חלונות נערמו בו."""
      nonlocal pend, n_stack
      p=pend; pend=None
      if p[2]>1: n_stack+=p[2]-1
      return p
  # ב: פסקת חציצה שיושבת בתוך משנה - בין פסקת משנה לפסקת משנה - נשארת
  # בתוך יחידת המשנה, על הרקע שלה, באותו עיטור.
  nb=[i for i,b in enumerate(blocks)]
  def next_role(i):
      """תפקיד הפסקה הבאה שיש בה טקסט, מדלג על ריהוט וציוני דף."""
      for j in range(i+1,len(blocks)):
          r=role_of(blocks[j])
          if r in ('skip','daf'): continue
          if not blocks[j]['text'].strip(): continue
          return r
      return None
  HEADR=('perek-num','perek-name','perek-range','perek-start','hadran','nose','dh')
  def prev_role(i):
      """תפקיד הפסקה הקודמת שיש בה טקסט, מדלג על ריהוט וציוני דף."""
      for j in range(i-1,-1,-1):
          r=role_of(blocks[j])
          if r in ('skip','daf'): continue
          if not blocks[j]['text'].strip(): continue
          return r
      return None
  n_hatz_head=0  # חציצה צמודה לכותרת - אינה מוצגת (הכותרת עצמה היא ההפרדה)
  def toc_text(raw):
      """כותרת לתוכן העניינים, מן הטקסט הגולמי ולפני כל בריחה.
      כך אין ישויות HTML, ואין חץ ואין טאבים."""
      return re.sub(r'\s+',' ',raw.replace('◄',' ').replace('\t',' ')).strip()
  def add_toc(kind,b):
      t=toc_text(b['text'])
      if t: toc.append([len(pages)-1,b['i'],t,kind])
  n_skip=collections.Counter()
  mbw_pend=None
  # ז (6.11.2026): הפתיחה שלפני ציון הדף הראשון (כותרת הפרק והמשנה, ולעתים
  # כל הגמרא של העמוד הראשון) נזרקה בשקט. מעתה היא נכנסת לעמוד הראשון:
  # ציון ראשון "X:" - העמוד "X."; ציון ראשון ב. ג. או ג: - העמוד ב.
  # (בעירובין ובתענית הציון הראשון ג.); ציון "X." אחר - אותו עמוד, וציון
  # הדף ממשיך אותו. הפתיחה מתחילה בכותרת הפרק, במשנה או בד"ה. מה שלפניה
  # (דף שער, רשימת ספרים, קטעי "דפים בפרק") אינו מוצג, חוץ משורת "דפים
  # בפרק" האחרונה שלפני הפתיחה. מזהי הפסקאות אינם משתנים.
  _fb=next((x for x in blocks if role_of(x)=='daf' and x['text'].strip()),None)   # 16.12.2026 (החוקר): פסקת דף ריקה בראש הוורד (פסחים) אינה ציון דף
  _first=_fb['text'].strip() if _fb else ''
  _fk=_daf_key(_first)
  if not _first or not _fk: pre_daf=''
  elif _fk<=_daf_key('ג:'): pre_daf='ב.'
  elif _first.endswith(':'): pre_daf=_first[:-1]+'.'
  else: pre_daf=_first
  PRE_REAL=('perek-num','perek-name','perek-start','dh','mishna')
  PRE_DROP=set()
  if pre_daf:
      _pre=[x for x in blocks[:blocks.index(_fb)] if role_of(x)!='skip']
      _op=next((k for k,x in enumerate(_pre) if role_of(x) in PRE_REAL and x['text'].strip()),None)
      if _op is None: pre_daf=''
      else:
          _rng=[x['i'] for x in _pre[:_op] if role_of(x)=='perek-range' and x['text'].strip()]
          PRE_DROP={x['i'] for x in _pre[:_op]}-set(_rng[-1:])
  pre_page=None; n_pre=0; n_pre_drop=0; daf_fix=[]
  # ציון דף שגוי בוורד: (הציון, התיקון, תחילת הטקסט שאחריו). מעוגן בטקסט ולא
  # במספר הפסקה, כי קליטת תיקוני האתר לוורד מוסיפה פסקאות ומזיזה את המספרים.
  # פרומפט 63 (18.11.2026): ערכין - חמישה ציונים שגויים, נבדקו מול לשון הגמרא (תחילת כל עמוד בספריא)
  DAF_FIX={'כתובות':[('ג:','ג.','אלא רבא מסברא'),('יג.','יג:','ג. דתניא: נכנסה')],
           'ערכין':[('ג:','ג.','הכל חייבין במקרא'),('טז:','טז.','ארבר'),('כא:','כא.','הקדישו הדר בו'),
                    ('כב.','כב:','תנן'),('כט.','כט:','כט')]}
  def _next_text(bi):
      for _y in blocks[bi+1:]:
          if _y['text'].strip() and role_of(_y)!='skip': return _wn(_y['text'])
      return ''
  for bi,b in enumerate(blocks):
      r=role_of(b); h=runs_html(b['runs']); t=b['text'].strip()
      # א: חציצה - העיטור האחיד, בלי תלות במספר הכוכביות שבוורד
      if r=='hatz': h=HATZ_HTML
      # ריהוט עמוד (כותרת רצה, שם המסכת, תווית המסילה) אינו תוכן ואינו
      # נכתב לדף. הוא נספר ומדווח, כדי שההשמטה לא תהיה שקטה.
      if r=='skip':
          n_skip[b['style']]+=1
          # תווית "משנה ג" שבוורד (6.10.2026) נקראת ומוצמדת ליחידת המשנה הבאה;
          # תווית ישנה ("מתני'.") נספרת בלבד והמספר נגזר מנוסח המשנה
          if b['style']=='משנה בצד' and mishna_box.MBW.match(b['text']):
              mbw_pend=(b['text'].strip(),b['i'])
          continue
      # כותרת ריקה אינה יוצרת יחידה. בלעדי זה נפער בדף חלל בלא טקסט,
      # ופסקת "פרק" ריקה אף היתה מאפסת את שם הפרק ומזיזה את גבול המקטע.
      if not t and r in ('perek-num','perek-name','perek-range','perek-start','hadran','nose','dh','mishna','hatz'):
          continue
      if r=='perek-num': perek=t
      if r=='perek-name': perekName=t
      if r=='perek-start' and b['style']=='פתיחת פרק':
          _pp=t.split(' - ',1); perek=_pp[0].strip(); perekName=(_pp[1].strip() if len(_pp)>1 else '')
      if r=='daf' and not t and cur is None:
          n_pre_drop+=1; continue   # 16.12.2026 (החוקר): ציון דף ריק לפני העמוד הראשון לא פותח עמוד (בפסחים יצר עמוד בלי ציון וטלפון נפתח על מסך ריק)
      if r=='daf':
          # ז (6.11.2026): הפתיחה שלפני ציון הדף הראשון (ראה למטה) כבר פתחה
          # את העמוד הזה. ציון הדף הממשי ממשיך אותו, ואינו פותח עמוד כפול.
          if cur is not None and cur is pre_page and t==cur['daf']:
              pre_page=None; continue
          pre_page=None
          # ז (6.11.2026): ציוני דף שגויים בוורד, מתוקנים בתצוגה לפי מזהה
          # הפסקה, עד שיתוקנו בוורד עצמו. המזהים אינם משתנים. תיקון שהטקסט
          # שבוורד כבר אינו תואם לו (תוקן בוורד, או הפסקה זזה) אינו מופעל.
          for _fx in DAF_FIX.get(masechet,[]):
              if t==_fx[0] and _next_text(bi).startswith(_fx[2]):
                  daf_fix.append((t,_fx[1],b['i'])); t=_fx[1]; break
          # ב2: חלון שאין תחתיו טקסט אינו נעצר בציון הדף. הוא ממשיך
          # להמתין ליחידה הבאה, שתקבל אותו במסילתה יחד עם ציון הדף.
          cur={'daf':t,'perek':perek,'perekName':perekName,'units':[]}; pages.append(cur); unit=None
          continue
      if b['i'] in PRE_DROP:
          n_pre_drop+=1; continue
      if cur is None:
          # ז (6.11.2026): הפתיחה שלפני ציון הדף הראשון (ראה למעלה)
          if pre_daf:
              cur={'daf':pre_daf,'perek':perek,'perekName':perekName,'units':[]}; pages.append(cur); unit=None
              pre_page=cur; n_pre+=1
          else:
              n_pre_drop+=1; continue
      elif cur is pre_page:
          n_pre+=1
      cur['perek']=perek; cur['perekName']=perekName
      # חציצה צמודה לכותרת (לפניה או אחריה) אינה מוצגת. זהו כלל תצוגה לכל
      # המסכתות; קובץ הוורד לא נגע.
      # ו (14.10.2026): גם חציצה שלפני תיבת משנה (כשהקודמת אינה משנה) או שאחריה (כשהבאה אינה משנה) אינה מוצגת:
      # התיבה המוצללת היא ההפרדה. חציצה בין שתי פסקאות של אותה משנה (א5) נשארת.
      if r=='hatz' and t and (prev_role(bi) in HEADR or next_role(bi) in HEADR
                              or (next_role(bi)=='mishna' and prev_role(bi)!='mishna')
                              or (prev_role(bi)=='mishna' and next_role(bi)!='mishna')):
          n_hatz_head+=1; continue
      # חלון הכותרת הוא מסגרת צפה בוורד, והוא מצביע על מה שאחריו. עד כאן
      # הוא פתח מיד יחידה משלו, וכשאחריו באה כותרת "נושא" נשארה בדף שורה
      # שכל תוכנה חלון - שורה לבנה לכל דבר. מעתה הוא ממתין: אם אחריו גוף,
      # הוא פותח את היחידה כמקודם; ואם אחריו כותרת, הוא יושב במסילה שלה.
      # ב2: ואם אחריו חלון נוסף - הוא נערם מעליו, באותה מסילה. לעולם אין
      # יחידה ריקה בדף. ערימה מעבר לתקרה היא אינדקס ולא חלון, ומדווחת.
      if r=='anchor':
          if t and set(t) <= {ARROW}:
              n_hal+=1; continue            # סמן פריסה של וורד, אינו יחידה
          # פרומפט 53 (17.11.2026): סימן המעוין. בוורד הוא חלון (כותרת צד) שכל תוכנו התו ◆, לפני פסקה קצרה
          # ברצף פסקאות קצרות. באתר אינו כותרת צד ואינו פותח יחידה: הפסקה שאחריו מקבלת את המחלקה mu
          # (בלי רווח לפניה, והסמליל במסילה בעיצוב). ראה items_of_page בקיפול ו-word_export.js.
          if t and t.strip()==MU_CH and pend is None:
              mu_pend=True; continue
          if pend is not None:
              if pend[2]>=STACK_MAX:
                  n_stack_drop+=1
                  parts=pend[0].split('<br>')[1:]
                  pend=('<br>'.join(parts+[h]),b['i'],pend[2])
              else:
                  pend=(pend[0]+'<br>'+h,b['i'],pend[2]+1)
          else:
              pend=(h,b['i'],1)
          unit=None
      elif r.startswith('body'):
          if pend is not None:
              w=take_pend(); unit={'k':'u','a':w[0],'l':[],'id':w[1]}; cur['units'].append(unit)
          elif unit is None or unit['k']!='u':
              unit={'k':'u','a':'','l':[],'id':b['i']}; cur['units'].append(unit)
          if mu_pend:
              # מעוין: בלי רווח לפני, גם כשסגנון הפסקה בוורד נושא רווח
              _bc=(r[5:] if len(r)>4 else '').replace('sp','').strip()
              unit['l'].append([(_bc+' mu b0 a0').strip(),h]); mu_pend=False
          else:
              unit['l'].append([((r[5:] if len(r)>4 else '')+' '+sp_cls(b['style'])).strip(),h])
      elif r=='mishna':
          if cur['units'] and cur['units'][-1]['k']=='m' and pend is None:
              cur['units'][-1]['l'].append([sp_cls(b['style']),h])
          else:
              u={'k':'m','a':'','l':[[sp_cls(b['style']),h]],'id':b['i']}
              if mbw_pend is not None: u['mbw'],u['mbi']=mbw_pend; mbw_pend=None
              if pend is not None: u['w']=take_pend()[0]
              cur['units'].append(u); add_toc('m',b)
          unit=None
      elif r=='hatz' and pend is None and cur['units'] and cur['units'][-1]['k']=='m' \
           and unit is None and next_role(bi)=='mishna':
          # א5: חציצה בתוך משנה - אותו עיטור, על רקע המשנה. פעם אחת.
          if cur['units'][-1]['l'] and cur['units'][-1]['l'][-1][0]=='hatz': n_hatz_dup+=1
          else: cur['units'][-1]['l'].append(['hatz',HATZ_HTML])
      elif r=='hatz' and pend is None and cur['units'] and cur['units'][-1]['k']=='hatz':
          # א3: עיטור ואחריו כוכביות (בקידושין: 212 זוגות) - חציצה אחת
          n_hatz_dup+=1
      elif r in ('dh','nose','hatz','perek-num','perek-name','perek-range','perek-start','hadran'):
          u={'k':r,'a':h,'l':[],'id':b['i'],'s':sp_cls(b['style'])}
          if b.get('prop'): u['s']=(u['s']+' prop').strip()   # כותרת מוצעת (חום) - נראית למנהל בלבד
          if b['style']=='פתיחת פרק': u['op']=1      # פתיחת פרק בשורה אחת (7.10.2026)
          if pend is not None: u['w']=take_pend()[0]
          cur['units'].append(u); unit=None
          if r in ('dh','nose'): add_toc(r,b)
  if pend is not None:
      # ב4: חלון בסוף המסכת שאין אחריו דבר - אין למה לצרפו. אינו מוצג
      # כריק, ונרשם.
      n_tail_win+=pend[2]; pend=None

  # יחידה בלי חלון ובלי פסקת גוף שיש בה טקסט אינה נכתבת לדף: בדף היא
  # נראית כשורה ריקה, ולומד אינו יודע שחסר כאן דבר. המונה מוצג בבקרה.
  def bare(x): return re.sub('<[^>]+>','',x).replace('\u200f','').strip()
  n_units=sum(len(p['units']) for p in pages); n_empty=0
  drop_ids=set()
  for p in pages:
      keep=[]
      for u in p['units']:
          if not bare(u['a']) and not any(bare(x[1]) for x in u['l']):
              n_empty+=1; drop_ids.add(u['id']); continue
          keep.append(u)
      p['units']=keep
  if n_empty:
      qa.append(('יחידות ריקות',f'{n_empty} יחידות ריקות הושמטו מן הדף'))
  # ---------- ב1: ציון דף שאין אחריו טקסט ----------
  # אינו יוצר שורה ריקה: הוא מצטרף לציון שאחריו במסילה, כטווח עם מקף
  # רגיל ("יד:-טו."). ציון הדף האמיתי של העמוד נשאר בנתונים (daf), כדי
  # שהעיגון, ההצמדה והניקוד ימשיכו לעבוד; רק התווית (label) היא הטווח.
  # ציון בסוף המסכת שאין אחריו דבר - אין למה לצרפו, ואינו מוצג.
  n_range=0; n_tail_daf=0; n_index_daf=0; n_dup_daf=0; carry=[]; kept=[]; newpi={}
  for oldpi,p in enumerate(pages):
      if not p['units']:
          carry.append(p['daf']); newpi[oldpi]=len(kept); continue
      if carry:
          # ציון כפול (אותו דף פעמיים, הראשון ריק) אינו טווח
          carry2=[d for d in carry if d!=p['daf']]
          n_dup_daf+=len(carry)-len(carry2)
          if len(carry2)>DAF_RANGE_MAX:
              # שרשרת ארוכה של ציונים ריקים היא אינדקס דפים שבקובץ, לא
              # עמודים ריקים (ביבמות: מאה ציונים רצופים). אינה מוצגת.
              n_index_daf+=len(carry2)
          elif carry2:
              p['label']=carry2[0]+'-'+p['daf']; p['dafs']=carry2+[p['daf']]
              n_range+=len(carry2)
          carry=[]
      newpi[oldpi]=len(kept); kept.append(p)
  n_tail_daf=len(carry)
  pages=kept
  # תוכן העניינים נרשם לפי מקום העמוד ברשימה המקורית
  toc=[[min(newpi.get(e[0],0),max(0,len(pages)-1))]+e[1:] for e in toc]
  if n_range:
      qa.append(('טופל בתצוגה: ציון דף שאין תחתיו טקסט',
                 f'{n_range} ציוני דף אין אחריהם טקסט עד הציון הבא, והם מוצגים כטווח '
                 'יחד עם הציון שאחריהם. הוורד לא נגע'))
  if n_tail_daf:
      qa.append(('לא ניתן לצרף',
                 f'{n_tail_daf} ציוני דף בסוף המסכת אין אחריהם טקסט ואין ציון לצרפם אליו. אינם מוצגים'))
  if n_index_daf:
      qa.append(('לא ניתן לצרף',
                 f'{n_index_daf} ציוני דף ריקים ברצף של יותר מ-{DAF_RANGE_MAX} - זהו אינדקס דפים שבקובץ ולא עמודים - ואינם מוצגים'))
  if n_dup_daf:
      qa.append(('טופל בתצוגה: ציון דף כפול',
                 f'{n_dup_daf} ציוני דף ריקים כפולים לציון שאחריהם, ואינם מוצגים פעמיים'))
  if n_hatz_head:
      qa.append(('טופל בתצוגה: חציצה צמודה לכותרת',
                 f'{n_hatz_head} פסקאות חציצה צמודות לכותרת אינן מוצגות (הכותרת עצמה היא ההפרדה). הוורד לא נגע'))
  if n_hatz_dup:
      qa.append(('טופל בתצוגה: חציצה כפולה',
                 f'{n_hatz_dup} פסקאות חציצה באות מיד אחרי חציצה אחרת (עיטור וכוכביות זה אחר זה) ומוצגות פעם אחת'))
  if n_stack:
      qa.append(('טופל בתצוגה: חלון שאין תחתיו טקסט',
                 f'{n_stack} חלונות כותרת אין אחריהם טקסט עד החלון הבא, והם מוצגים מעל '
                 'החלון הבא באותה מסילה. הוורד לא נגע'))
  if n_stack_drop:
      qa.append(('לא ניתן לצרף',
                 f'{n_stack_drop} חלונות נערמו מעבר ל-{STACK_MAX} זה על זה - זהו אינדקס ולא חלון - ואינם מוצגים'))
  if n_pre:
      qa.append(('פתיחה לפני ציון הדף הראשון',
                 f'{n_pre} פסקאות שלפני ציון הדף הראשון ({_first}) מוצגות בעמוד {pre_daf}. עד 6.11.2026 נזרקו בשקט'))
  if n_pre_drop:
      qa.append(('ריהוט לפני הפתיחה',
                 f'{n_pre_drop} פסקאות שלפני הפתיחה (משנה או כותרת פרק) ולפני ציון הדף הראשון אינן מוצגות'))
  for _a,_b,_i in daf_fix:
      qa.append(('ציון דף תוקן בתצוגה',f'ציון הדף "{_a}" (פסקה {_i}) מוצג כ-"{_b}". לתקן גם בוורד'))
  if n_tail_win:
      qa.append(('לא ניתן לצרף',
                 f'{n_tail_win} חלונות כותרת בסוף המסכת אין אחריהם דבר. אינם מוצגים'))
  if n_hal:
      qa.append(('סמני חץ של וורד',
                 f'{n_hal} סמני חץ הושמטו מן התצוגה. בוורד זו מסגרת צפה '
                 'שמצביעה על שורה, ולא הבחנה בתוכן'))
  for st,n in n_skip.most_common():
      why=('הגופן %s אינו באתר, והטקסט היה נקרא כג\'יבריש'%MISSING_FONTS_REV[st]) \
          if st in MISSING_FONTS_REV else 'ריהוט עמוד; הדף מצייר אותו בעצמו'
      qa.append(('הושמט במתכוון',f'{st}: {n} פסקאות. {why}'))
  if n_units and n_empty > n_units*0.05:
      raise SystemExit('עצירה: %d מתוך %d היחידות ריקות (מעל חמישה אחוזים) ב%s. '
                       'לא מפרסמים לפני בדיקה.' % (n_empty,n_units,masechet))
  toc=[e for e in toc if e[1] not in drop_ids]
  # שער: ערך שנשארה בו ישות HTML עוצר את הבנייה. הכותרת נבנית מן
  # הטקסט הגולמי, ולכן ישות כאן פירושה שמשהו נשבר בצינור.
  for e in toc:
      if re.search(r'&[a-zA-Z#0-9]+;', e[2]):
          raise SystemExit('עצירה: ישות HTML בתוכן העניינים של %s: %r' % (masechet,e[2]))
  n_nose=sum(1 for e in toc if e[3]=='nose')
  # amoraim index
  am=collections.Counter()
  for b in blocks:
      for r in b['runs']:
          if r['cs']=='אמוראים תו':
              n=r['t'].strip(' ,.:;!?-')
              if 2<=len(n)<=18: am[n]+=1
  amlist=[[k,v] for k,v in am.most_common(80)]
  psk=collections.Counter()
  for b in blocks:
      for r in b['runs']:
          if r['cs']=='פסוק תו':
              n=r['t'].strip(" ,.:;!?-'’‘")
              if len(n)>=4: psk[n]+=1

  # ---------- הצמדת הגמרא המנוקדת (ט2) ----------
  # ההצמדה נעשית כאן, בבנייה, ולא בדפדפן. לדף נכתב רק המזהה; הטקסט
  # עצמו יושב בקובץ נפרד ונטען רק בלחיצה הראשונה.
  srcmeta=None
  nk=None
  if sources:
      st=match_sources.attach(pages,sources)
      srcmeta={'slug':os.path.basename(out_path)[:-5],
               'attribution':re.sub(r',\s*William Davidson','',sources.get('attribution','')),  # בעל הפרויקט (8.10.2026): די בספריא
               'matched':st['matched'],'eligible':st['eligible']}
      qa.append(('מקור מן הגמרא',
                 '%d יחידות מתוך %d הוצמדו למקטע בגמרא; %d לא עברו את הסף ואין להן כפתור "מקור"'
                 % (st['matched'],st['eligible'],st['low'])))
      # צורת הדף (14.12.2026): כל יחידה ושורה מעוגנת למילים המדויקות שבגמרא, כדי שההדגשה בצורת הדף
      # תהיה לפי המילים ולא לפי קטע ספריא שלם. רק למסכת שיש לה צורת הדף. tools/tzura/rowspan.py
      # רק למסכת שקובצי צורת הדף שלה כבר נושאים מיקום לכל מילה (wq) - כך מרחיבים מסכת אחר מסכת
      _tzd=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','tzura',srcmeta['slug'])
      _tzf=sorted(f for f in os.listdir(_tzd) if f.endswith('.json')) if os.path.isdir(_tzd) else []
      if _tzf and '"wq":' in io.open(os.path.join(_tzd,_tzf[0]),encoding='utf-8').read():
          sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'tzura'))
          import rowspan
          rs=rowspan.attach(pages,sources)
          qa.append(('צורת הדף: עיגון למילים','%d יחידות מתוך %d עוגנו למילים בגמרא, ו-%d שורות בתוכן'%(rs['spans'],rs['units'],rs['lines'])))
  # ---------- מספור קטעי המשנה באותיות (6.10.2026) ----------
  # האותיות הן אלה שבפירוש הגמרא, והן מועתקות ולא מחושבות. הצמדה מכנית
  # (ref ומילים); מה שלא הותאם נרשם בבקרה ואינו מנוחש.
  mnseg={}
  if sources:
      import mishna_numbers
      _mr=mishna_numbers.assign(pages,sources,masechet)
      mnseg=_mr.get('seg_letters',{})
      # 7.10.2026: מספר קטע מופיע רק לפני ד"ה משנה. לא בתוך יחידת משנה ולא בפתיחת פסקה
      _n_mn_drop=0
      for _p in pages:
          for _u in _p['units']:
              # 5.11.2026: בעל הפרויקט הקפיא את מספור קטעי המשנה (לא עקבי) - MN_FROZEN
              if _u.get('mn') and (MN_FROZEN or _u['k']!='dh'):
                  for _k in ('mn','mnh','mnr','mns'): _u.pop(_k,None)
                  _n_mn_drop+=1
      if _n_mn_drop:
          qa.append(('טופל בתצוגה: מספר קטע מחוץ לד"ה',
                     f'{_n_mn_drop} מספרי קטע שהיו לפני יחידות משנה או פסקאות לא הוצגו: מספר קטע מופיע רק לפני ד"ה משנה'))
      _nd=sum(1 for p in pages for u in p['units'] if u.get('mn') and u['k']=='dh')
      _nm=sum(1 for p in pages for u in p['units'] if u.get('mn') and u['k']!='dh')
      def _loc_of(daf):
          for _pi,_p in enumerate(pages):
              if (_p.get('daf') or '').strip()==daf and _p['units']:
                  return [_pi,_p['units'][0]['id'],daf]
          return None
      qa.append(('מספור קטעי המשנה',
                 'מוספרו %d ד"ה משנה (%d לפי מקטע הגמרא, %d לפי מילים; עוד %d כבר מוספרו בוורד) ו-%d יחידות משנה או פסקאות פתיחה '
                 '(עוד %d כבר בוורד); %d ד"ה לא הותאמו, ו-%d קטעי משנה שבפירוש הגמרא לא נמצאה להם יחידה באתר'
                 % (_nd,_mr['dh_ref'],_mr['dh_words'],_mr.get('dh_in_word',0),_nm,_mr.get('m_in_word',0),_mr['dh_none'],len(_mr['m_missing']))))
      if _mr['m_missing']:
          qa.append(('קטע משנה חסר',
                     '%d קטעים שממוספרים בפירוש הגמרא כקטעי משנה, ואין להם יחידה באתר שאפשר לתלות בה את המספר'
                     % len(_mr['m_missing']),
                     [[_l[0],_l[1],'%s - קטע %s'%(x[0],x[2])] for x in _mr['m_missing'][:40] for _l in [_loc_of(x[0])] if _l]))
      if _mr['dh_unmatched']:
          qa.append(('ד"ה משנה בלי מספר קטע',
                     '%d ד"ה משנה שלא נמצא להם מקטע בפירוש הגמרא' % len(_mr['dh_unmatched']),
                     [[_pi,_id,_t] for _d,_id,_t,*_x in _mr['dh_unmatched'][:40]
                      for _pi in [next((i for i,p in enumerate(pages) if (p.get('daf') or '').strip()==_d),0)]]))
      _gaps=_mr['jumps']+_mr['dups']
      if _gaps:
          qa.append(('מספור לא רציף',
                     '%d מקומות בפירוש הגמרא שבהם רצף האותיות קופץ או חוזר (למשל א ואז ג): %s'
                     % (len(_gaps),', '.join('%s קטע %s'%(g[0],g[2]) for g in _gaps[:8])),
                     [[_l[0],_l[1],'%s - %s'%(g[0],g[2])] for g in _gaps[:40] for _l in [_loc_of(g[0])] if _l]))
      # הנתונים לכתיבה לוורד (tools/mishna_apply.py)
      try:
          _op=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','sections')
          os.makedirs(_op,exist_ok=True)
          io.open(os.path.join(_op,os.path.basename(out_path)[:-5]+'.json'),'w',encoding='utf-8').write(
              json.dumps({'masechet':masechet,'report':{k:(v if not isinstance(v,list) else len(v)) for k,v in _mr.items() if k!='seg_letters'},
                          'unmatched':_mr['dh_unmatched'],'missing':_mr['m_missing'],'jumps':_mr['jumps'],'dups':_mr['dups'],
                          'ops':[{'daf':p.get('daf'),'k':u['k'],'letter':u['mn'],'how':u.get('mnh'),'r':u.get('mnr'),'seg':u.get('mns'),'i':u['id'],
                                  'text':html.unescape(re.sub(r'<[^>]+>','',(u.get('a') if u['k']=='dh' else (u['l'][0][1] if u.get('l') else '')) or '')),
                                  'next':html.unescape(re.sub(r'<[^>]+>','',(u['l'][1][1] if u['k']!='dh' and len(u.get('l') or [])>1 else '')))}
                                 for p in pages for u in p['units'] if u.get('mn')]},
                         ensure_ascii=False,indent=0))
      except Exception as _e:
          qa.append(('מספור קטעי המשנה','נתוני הכתיבה לוורד לא נשמרו: %s'%_e))
  # ---------- מספור המשנה בפרק: "משנה ג" (6.10.2026) ----------
  _slug=os.path.basename(out_path)[:-5]
  heb_=mishna_box.heb
  # גבולות הפרקים לפי סימוני הפרק בקובץ (פרק, או תחילת פרק), גם כשכותרת הפרק הראשון באה לפני ציון
  # הדף הראשון או שהקובץ משתמש ב"תחילת פרק". סימון שבא תוך שש פסקאות אחרי קודמו - אותו פרק.
  # מספר הפרק בבבלי. עדיפות א: מספר הפרק הכתוב בכותרות הפרקים שבקובץ ("פרק שלישי"), אם הרצף שלהן
  # תקין (עולה, בלי קפיצות). עדיפות ב: גבולות הפרקים: "הדרן עלך" (סוף פרק) הוא הגבול האמין ביותר;
  # סימון תחילת פרק נוסף כגבול רק כשאין לפניו הדרן קרוב (יומא: בלי הדרנים). סימון שבא תוך 60 פסקאות
  # אחרי גבול הוא אותו פרק (בסוכה יש לכל פרק שני סימונים). הסימון הראשון בקובץ אינו גבול.
  from chapter_ord import chapter_ordinal as _ord_of     # מקור אחד למספר הפרק (הורחב ב-11.10.2026 עד 24)
  # ---------- פתיחת פרק לפני המשנה (הכרעה 6.10.2026) ----------
  # פתיחת הפרק ושם הפרק הם גוש עצמאי שבא תמיד לפני המשנה הראשונה של הפרק,
  # ואינם חלק משורת המשנה. בוורד הם מסגרות צפות: שם הפרק נכתב לעתים אחרי
  # המשנה הראשונה, וה"תחילת פרק" של סוכה יושבת בתוך המשנה שבעמוד. התצוגה
  # אינה סומכת על כך שהוורד כבר מסודר: כל יחידת פתיחה של הפרק הפתוח שיושבת
  # אחרי המשנה הראשונה שלו עוברת לגוש הפתיחה, לפני המשנה. הטקסט אינו
  # משתנה, רק הסדר; פתיחה שהיא חזרה מדויקת על "פרק X" ושם שכבר מוצגים
  # מיד לפניה מוצגת פעם אחת (היחידה נשארת בנתונים, ואינה נמחקת מן הוורד).
  def _pk(t): return re.sub(r'[^א-ת]','',re.sub(r'[֑-ׇ]','',t or ''))
  flat=[(pi,u) for pi,pg in enumerate(pages) for u in pg['units']]
  moves=[]; open_=None
  def _utxt(u): return re.sub('<[^>]+>','',u.get('a',''))
  for pos,(pi,u) in enumerate(flat):
      k=u['k']
      if k=='hadran':
          open_=None; continue
      if k in ('perek-num','perek-start'):
          if open_ is None or open_['first_m'] is not None:
              if open_ is not None and k=='perek-start' and open_['ord'] and _ord_of(_utxt(u))==open_['ord']:
                  moves.append((u,open_['first_m'])); continue    # חזרה על הפרק הפתוח, אחרי המשנה הראשונה
              open_={'first_m':None,'ord':_ord_of(_utxt(u))}      # פרק חדש
          elif not open_['ord']:
              open_['ord']=_ord_of(_utxt(u))
          continue
      if open_ is None: continue
      if k=='m':
          if open_['first_m'] is None: open_['first_m']=u
      elif open_['first_m'] is not None and k=='perek-name':
          moves.append((u,open_['first_m']))
  n_head_moved=0
  for u,dst in moves:
      src_pg=next(pg for pg in pages if any(x is u for x in pg['units']))
      src_pg['units']=[x for x in src_pg['units'] if x is not u]
      dpg=next(pg for pg in pages if any(x is dst for x in pg['units']))
      di=next(i for i,x in enumerate(dpg['units']) if x is dst)
      dpg['units'].insert(di,u); n_head_moved+=1
  # חזרה מדויקת בגוש הפתיחה: "פרק שני הישן" אחרי "פרק שני" ו"הישן"
  # סדר קבוע בגוש הפתיחה: מספר הפרק, אחריו שמו, ואחריו טווח הדפים (בוורד
  # המסגרות הצפות נכתבות בסדר שרירותי: שם לפני מספר)
  _RK={'perek-num':0,'perek-name':1,'perek-range':2}
  for pg in pages:
      us=pg['units']; i=0
      while i<len(us):
          if us[i]['k'] in _RK:
              j=i
              while j<len(us) and us[j]['k'] in _RK: j+=1
              us[i:j]=sorted(us[i:j],key=lambda x:_RK[x['k']])
              i=j
          else: i+=1
  # ---------- פתיחת פרק בשורה אחת (7.10.2026) ----------
  # מעתה זו שורה אחת, "פרק ראשון - מאמתי", בסגנון "פתיחת פרק". קובץ שבו עדיין יש "פרק" ו"שם פרק"
  # נפרדים מוצג באותה צורה: הצמד הסמוך מאוחד לשורה אחת בתצוגה. הוורד לא נגע.
  n_open_merged=0; n_tag_hidden=0
  for pg in pages:
      us=pg['units']; i=0
      while i<len(us)-1:
          if us[i]['k']=='perek-num' and us[i+1]['k']=='perek-name':
              a_=us[i]['a'].rstrip(); b_=us[i+1]['a'].strip()
              us[i]=dict(us[i],k='perek-start',a=a_+' - '+b_,mg=us[i+1]['id'])
              drop_ids.add(us[i+1]['id']); us.pop(i+1); n_open_merged+=1
          i+=1
  # מסגרות "פרק" ו"שם פרק" ישנות (וגם צמד שאוחד לעיל) שפתיחת פרק אמיתית כבר מציגה את אותו פרק: לא מוצגות שוב.
  # פתיחת הפרק עשויה לבוא לפניהן או אחריהן (הן צפות בוורד), ולכן החלון הוא שמונה יחידות לכל כיוון, בלי לחצות הדרן.
  _flat=[(pg,u) for pg in pages for u in pg['units']]
  _hide=set()
  for _j,(_pg,_u) in enumerate(_flat):
      if not (_u['k']=='perek-start' and _u.get('op')): continue
      _t_=_utxt(_u); _o_=_ord_of(_t_); _pk_=_pk(_t_)
      for _dir in (-1,1):
          _q=_j+_dir
          while 0<=_q<len(_flat) and abs(_q-_j)<=8:
              _v=_flat[_q][1]
              if _v['k']=='hadran' or _v.get('op') or _v['k'] in ('m','dh'): break
              if _v['k'] in ('perek-num','perek-name','perek-start'):
                  _tv=_utxt(_v)
                  if _v['k']=='perek-name': _h=bool(_pk(_tv)) and _pk(_tv) in _pk_
                  else: _h=bool(_o_) and _ord_of(_tv)==_o_
                  if _h: _hide.add(id(_v))
              _q+=_dir
  for pg in pages:
      keep=[]
      for u_ in pg['units']:
          if id(u_) in _hide:
              drop_ids.add(u_['id']); n_tag_hidden+=1; continue
          keep.append(u_)
      pg['units']=keep
  if n_open_merged:
      qa.append(('טופל בתצוגה: פרק ושם פרק נפרדים',
                 f'{n_open_merged} פתיחות פרק היו בוורד שתי פסקאות נפרדות (פרק ושם פרק), והוצגו כשורה אחת. הוורד לא נגע'))
  if n_tag_hidden:
      qa.append(('טופל בתצוגה: מסגרת פרק כפולה',
                 f'{n_tag_hidden} מסגרות "פרק" או "שם פרק" ישנות חזרו על פתיחת פרק שכבר מוצגת בשורה אחת, ולא הוצגו שוב. הוורד לא נגע'))
  n_head_dup=0
  _HK=('perek-num','perek-name','perek-range')
  for pg in pages:
      us=pg['units']; i=0
      while i<len(us):
          if us[i]['k']=='perek-start':
              mine=_pk(_utxt(us[i]))
              behind=''; j=i-1
              while j>=0 and us[j]['k'] in _HK:
                  behind=_pk(_utxt(us[j]))+behind; j-=1
              ahead=''; j=i+1
              while j<len(us) and us[j]['k'] in _HK:
                  ahead+=_pk(_utxt(us[j])); j+=1
              if mine and mine in (behind,ahead):
                  drop_ids.add(us[i]['id']); us.pop(i); n_head_dup+=1; continue
          i+=1
  if n_head_moved:
      qa.append(('טופל בתצוגה: פתיחת פרק אחרי המשנה',
                 f'{n_head_moved} יחידות פתיחה או שם פרק ישבו אחרי המשנה הראשונה של הפרק, והוצגו לפניה. הוורד לא נגע'))
  if n_head_dup:
      qa.append(('טופל בתצוגה: פתיחת פרק כפולה',
                 f'{n_head_dup} פתיחות פרק היו חזרה מדויקת על פרק ושם שכבר מוצגים מיד לפניהן, והוצגו פעם אחת'))
  _hd=[]
  for _b in blocks:
      if role_of(_b) in ('perek-num','perek-start') and _b['text'].strip():
          _o=_ord_of(_b['text'])
          if _o: _hd.append((_b['i'],_o))
  _hd_ok=False
  if _hd:
      _seq=[o for _,o in _hd]
      _dd=[_seq[0]]
      for o in _seq[1:]:
          if o!=_dd[-1]: _dd.append(o)
      _hd_ok=all(y-x==1 for x,y in zip(_dd,_dd[1:])) and _dd[0] in (1,2,3) and len(_dd)>=2
  _mk=[]
  _seen1=False
  _nb=len(blocks)
  for _b in blocks:
      _r=role_of(_b); _t=_b['text'].strip()
      if not _t: continue
      if _r=='hadran' and 'הדרן' in _t[:6]:
          if not _mk or _b['i']-_mk[-1]>3: _mk.append(_b['i'])
      elif _r in ('perek-num','perek-start'):
          if not _seen1:
              _seen1=True                      # סימון הפרק הראשון בקובץ: תחילת פרק 1, לא גבול
              continue
          if not _mk or _b['i']-_mk[-1]>60: _mk.append(_b['i'])
  if _mk and _nb-_mk[-1]<=6: _mk.pop()      # הדרן סיום המסכת: אחריו אין פרק
  import bisect as _bs
  _hdi=[i for i,_ in _hd]
  if _hd_ok:
      _chap=lambda _id:(_hd[max(0,_bs.bisect_right(_hdi,_id)-1)][1])
  else:
      _chap=lambda _id:_bs.bisect_right(_mk,_id)+1
  _bx=mishna_box.assign(pages,_slug,chap_of=_chap,display_by_text=(not _hd_ok and len(_mk)+1!=(len(mishna_box.load(_slug) or []))))
  _bx['perakim_markers']=(_dd[-1] if _hd_ok else len(_mk)+1)
  _bx['chap_source']='כותרות הפרקים' if _hd_ok else 'גבולות הפרקים'
  if _bx['chap_count'] and _bx['perakim_markers']!=_bx['chap_count']:
      qa.append(('מספר הפרקים שונה','בקובץ %d סימוני פרק ובמשנה %d פרקים: מספור המשניות עלול להיות מוסט בפרקים שאחרי ההפרש'%(_bx['perakim_markers'],_bx['chap_count'])))
  mbt=mishna_box.table(pages)
  if _bx['mismatch']:
      qa.append(('מספר משנה סותר','%d מסגרות "משנה" שבוורד נושאות מספר שונה ממה שנגזר מנוסח המשנה (הוורד גובר): %s'
                 %(len(_bx['mismatch']),'; '.join('%s: בוורד %s, מהנוסח %s'%(x[0],heb_(x[2]) ,heb_(x[3])) for x in _bx['mismatch'][:6]))))
  if _bx['order_notes']:
      qa.append(('סדר פרקים שונה','סדר הפרקים בבבלי שונה מסדר המשנה: '+'; '.join(_bx['order_notes'])))
  qa.append(('מסגרת משנה ממוספרת',
             '%d יחידות משנה: %d מספרן בוורד, %d נקבע לפי נוסח המשנה, %d בלי מספר%s'
             % (_bx['units'],_bx['from_word'],_bx['matched'],len(_bx['unmatched']),
                ' (אין נוסח משנה לפרקים)' if _bx['no_data'] else '')))
  if _bx['unmatched']:
      qa.append(('יחידת משנה בלי מספר','%d יחידות משנה שלא הותאמו למשנה בפרק שלהן; המסגרת תופיע בלי מספר'%len(_bx['unmatched']),
                 [[next((i for i,pg in enumerate(pages) if (pg.get('daf') or '').strip()==(_d or '').strip()),0),_id,str(_t)] for _d,_id,_t in _bx['unmatched'][:40]]))
  if _bx['split_notes']:
      qa.append(('חלוקת משנה חריגה','%d מקומות שבהם המספר חוזר אחורה ביחס ליחידה הקודמת (חלוקת הבבלי שונה מן המקובלת, או התאמה שגויה): %s'
                 %(len(_bx['split_notes']),'; '.join('%s - %s'%(x[0],x[2]) for x in _bx['split_notes'][:6]))))
  try:
      _op=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','mbox')
      os.makedirs(_op,exist_ok=True)
      _mbj=(json.dumps({
          'masechet':masechet,'report':{k:(v if not isinstance(v,list) else len(v)) for k,v in _bx.items()},
          'unmatched':_bx['unmatched'],'split_notes':_bx['split_notes'],
          'ops':[{'daf':(pg.get('daf') or '').strip(),'perek':u.get('mp'),'n':u.get('mb'),'nc':u.get('mbc'),'how':u.get('mbh'),'i':u['id'],
                  'text':html.unescape(re.sub(r'<[^>]+>','',(u['l'][0][1] if u.get('l') else '') or '')),
                  'next':html.unescape(re.sub(r'<[^>]+>','',(u['l'][1][1] if len(u.get('l') or [])>1 else '')))}
                 for pg in pages for u in pg['units'] if u['k']=='m']},ensure_ascii=False,indent=0))
      io.open(os.path.join(_op,_slug+'.json'),'w',encoding='utf-8').write(_mbj)
  except Exception as _e:
      qa.append(('מספור המשנה','נתוני הכתיבה לוורד לא נשמרו: %s'%_e))
  # ---------- ד"ה משנה חסרים (6.10.2026, חלק א): איתור והצעה בלבד ----------
  if sources:
      try:
          import dh_missing
          _dm=dh_missing.analyze(pages,sources)
          _dd=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','dhmiss')
          os.makedirs(_dd,exist_ok=True)
          _dj=json.dumps({'masechet':masechet,**_dm},ensure_ascii=False,indent=0)
          io.open(os.path.join(_dd,_slug+'.json'),'w',encoding='utf-8').write(_dj)
          qa.append(('ד"ה משנה חסרים','%d קטעי משנה בפירוש הגמרא: %d קיימים באתר, %d הוצע להם ד"ה, %d בלי הצעה (ראה data/dhmiss)'
                     %(_dm['report']['labeled'],_dm['report']['present'],_dm['report']['proposed'],len(_dm['skipped']))))
      except Exception as _e:
          qa.append(('ד"ה משנה חסרים','האיתור לא רץ: %s'%_e))
  # ---------- ו3: מפת הסגנונות לסרגל העריכה הצף ----------
  # שמות הסגנונות שונים מקובץ לקובץ. לכל תפקיד נבחר השם השכיח ביותר
  # באותו תפקיד בקובץ הזה עצמו, כדי שכתיבה לוורד תשתמש בסגנון שכבר
  # קיים בו ולא תמציא חדש. סגנון שאין לו שם בקובץ הזה אינו מוצע כלל:
  # עדיף שלא יופיע מלהציע דבר שלא ניתן לכתוב אותו חזרה.
  CSLAB=[('am','אמוראים'),('ps','פסוק'),('tn','משנה'),('dm','ד"ה משנה'),('ns','נושא משנה'),
         ('kt','כותרת בשורה'),('hs','רקע והסבר'),('ot','אות פותחת')]
  PSLAB=[('','גוף'),('hr','רקע והסבר'),('in','פיסקת תשובה'),
         ('sp','רווח לפני'),('nk','נקודה')]
  cs_cnt=collections.defaultdict(collections.Counter)
  ps_cnt=collections.defaultdict(collections.Counter)
  for b in blocks:
      r=ROLE.get(b['style'],'body')
      if r.startswith('body'):
          ps_cnt[r[5:] if len(r)>4 else ''][b['style']]+=1
      for rn in b['runs']:
          c=CS.get(rn['cs'])
          # הגרסאות שבתוך משנה אינן נבחרות כשם הסגנון הרגיל (6.10.2026)
          if c and rn['cs'] not in MISHNA_CS_NAMES: cs_cnt[c][rn['cs']]+=1
  def top(cnt):
      return cnt.most_common(1)[0][0] if cnt else ''
  sty={'c':[[c,lab,top(cs_cnt[c])] for c,lab in CSLAB if cs_cnt[c]]+
           # 18.11.2026: "רקע והסבר" (Ctrl+4) מוצע תמיד, גם בקובץ שלא השתמש בו (ערכין). הקיפול מוסיף את הסגנון
           # לספר כשהוא חסר (word_apply._copy_style), בשמו הקנוני "הסבר"
           ([] if cs_cnt['hs'] else [['hs','רקע והסבר','הסבר']])+
           [['mf','מפרשים',''],['b','מודגש','']],          # הדגשה ישירה, אינה סגנון בוורד
       'p':[[c,lab,top(ps_cnt[c])] for c,lab in PSLAB if ps_cnt[c]],
       # סגנונות התו שבתוך משנה: הכתיבה לוורד מחליפה אליהם (word_apply)
       'm':dict(MISHNA_CS_BY_CLASS)}
  # "נושא משנה" נוסף לכל קובצי הוורד (6.10.2026), ולכן מוצע תמיד בעורך
  if not any(c[0]=='ns' for c in sty['c']):
      _mf=next((i for i,c in enumerate(sty['c']) if c[0]=='mf'),len(sty['c']))
      sty['c'].insert(_mf,['ns','נושא משנה','נושא משנה'])
  # כותרת נושא וכותרת ד"ה משנה (6.10.2026): סגנון פסקה שמחליף גוף לכותרת, Ctrl+3 ו-Ctrl+5.
  # שם הסגנון בוורד נבחר מן הסגנון השכיח בקובץ בתפקיד הזה; אם אין, השם הקבוע.
  _hn=collections.defaultdict(collections.Counter)
  for b in blocks:
      _r=ROLE.get(b['style'])
      if _r in ('nose','dh'): _hn[_r][b['style']]+=1
  sty['p'].append(['nose','כותרת נושא',top(_hn['nose']) or 'נושא'])
  sty['p'].append(['dh','כותרת ד"ה משנה',top(_hn['dh']) or "ד''ה משנה"])
  # שורת משנה (6.11.2026): שורה שעומדת לפני תיבת המשנה ונכנסת אליה (סכם / תיקון מנהל, ps='mi').
  # אינה ב-sty['p'] (שם היא הייתה נעשית מחלקת פסקה בדף); שם הסגנון בוורד - השכיח בשורות המשנה.
  _mi=collections.Counter(b['style'] for b in blocks if ROLE.get(b['style'])=='mishna')
  sty['mi']=('חלק משנה מודגשת' if _mi.get('חלק משנה מודגשת') else top(_mi)) or 'חלק משנה מודגשת'
  # סגנון "רווח לפני" מוצע בעורך בכל קובץ שהוא מוגדר בו, גם כשאין בו עדיין
  # אף פסקה כזאת: אחרת אי אפשר להפעיל אותו בקובץ שבו טרם נעשה בו שימוש.
  if not any(p[0]=='sp' for p in sty['p']):
      # בקובץ שאין בו הסגנון, הוא נוצר בוורד בעת הכתיבה הראשונה (word_apply)
      _spn=next((n for n in SP_BEFORE if n in spacing),'רווח לפני')
      sty['p'].append(['sp','רווח לפני',_spn])
  # מעוין (פרומפט 53, 17.11.2026): מוצע תמיד. בוורד אינו סגנון פסקה אלא חלון ובו ◆ לפני הפסקה (הקיפול והורדת הוורד)
  if not any(p[0]=='mu' for p in sty['p']):
      sty['p'].append(['mu','מעוין',''])
  absent=[lab for c,lab in CSLAB if not cs_cnt[c]]
  if absent:
      qa.append(('סגנון תו שאינו בקובץ',
                 'אינם מוצעים בסרגל העריכה מפני שאין להם סגנון בקובץ הזה: '
                 +', '.join(absent)))

  # ---------- ו4: התיקונים שנעשו באתר, מוחלים כאן ולא בדפדפן ----------
  # התיקון נכנס אל הנתונים עצמם, ולכן הוא נראה לכל לומד, נכנס להדפסה
  # ולחיפוש, ואינו תלוי במכשיר שבו נעשה. העיגון: מפתח היחידה תחילה,
  # ואם זז - התאמה אחת ויחידה של הנוסח שהיה, בטווח דף אחד לכל צד.
  # תיקון שאיבד את עוגנו אינו מוחל בשקט: הוא נשאר בקובץ ונאמר בבקרה.
  ed_stat=_apply_site_edits(pages,os.path.basename(out_path)[:-5],qa)
  _side_dup(pages)
  _side_tidy(pages,qa)
  # פיסוק אחיד בכל האתר (6.11.2026, בעל הפרויקט): ; -> נקודה, מקף ארוך -> מקף רגיל, בלי רווח לפני נקודה.
  # אחרי תיקוני האתר (שמעוגנים בנוסח הוורד כפי שהוא) ולפני שכבת הניקוד (שנגזרת מן הטקסט הסופי).
  try:
      import punct_norm
      _pn=punct_norm.pages(pages)
      # פירוש הגמרא שמוצג לצד הדף - אותו כלל (לשון הגמרא עצמה אינה נוגעת)
      for _sv in ((sources or {}).get('pages') or {}).values():
          if isinstance(_sv,dict) and isinstance(_sv.get('perush'),list):
              _sv['perush']=[punct_norm.html(_x) if isinstance(_x,str) else _x for _x in _sv['perush']]
      for _t in toc:
          if isinstance(_t,dict):
              for _k,_v in list(_t.items()):
                  if isinstance(_v,str): _t[_k]=punct_norm.html(_v)
          elif isinstance(_t,list):
              for _i,_v in enumerate(_t):
                  if isinstance(_v,str): _t[_i]=punct_norm.html(_v)
  except Exception as _e:
      qa.append(('פיסוק אחיד','לא רץ: %s'%_e))
  # ט, י, יא (14.10.2026): ד"ה משנה חסר/כפול, וסגנון "תנאי המשנה" לשמות התנאים. אחרי תיקוני האתר (כדי שלא
  # לשבור עיגון של תיקון בטקסט) ולפני הניקוד (שנגזר מפסקאות המשנה).
  try:
      import mishna_semantics
      mishna_semantics.apply(pages,toc,qa)
      mishna_semantics.check_daf_order(pages,qa)
  except Exception as _e:
      qa.append(('סמנטיקת משנה','לא רצה: %s'%_e))
  # פרומפט 47 (16.11.2026): ד"ה משנה אוטומטי (dhauto, מפתח u700000+n) נוצר רק כאן, אחרי תיקוני האתר, ולכן
  # עריכה של המנהל בשורה הזו לא הוחלה בבנייה (ל., לד., יג.): הגולש וההדפסה ראו את מילות המשנה, והמנהל את נוסחו
  # או את הנוסח הישן. כאן היא מוחלת על היחידה הסינתטית שבאותו דף ובאותו מפתח, והשורה נעשית ד"ה רגיל.
  try:
      _syn_dh_edits(pages,os.path.basename(out_path)[:-5],ed_stat,qa)
  except Exception as _e:
      qa.append(('ד"ה משנה שנערך','לא הוחל: %s'%_e))
  mbt=mishna_box.table(pages)     # מחדש: תיקון מספר משנה שנעשה באתר משנה את הטבלה

  # ג-ג: בדיקות בקרה נוספות, עם קישור למקום המדויק (tools/qa_checks.py)
  try:
      import qa_checks
      qa.extend(qa_checks.run(pages,blocks,CS,role_of,masechet))
  except Exception as _e:
      qa.append(('בדיקות בקרה נוספות','לא רצו: %s'%_e))

  # ז - הניקוד מועתק מן הגמרא המנוקדת לפי מקום, ויושב בשכבה נפרדת
  # (u['lv']). נוסח הוורד נשאר כשהיה: הוא שמשמש לחיפוש, לתוכן
  # העניינים ולעריכה, ואליו חוזרים במצב עריכה.
  # הוא נבנה **אחרי** החלת תיקוני האתר, ולא לפניה: פסקת משנה שתוקנה
  # באתר היתה נשארת עם שכבת ניקוד ישנה, והלומד היה רואה את הנוסח
  # הישן כל עוד הניקוד דלוק.
  if sources:
      _est={}
      _ep=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','nikud-nakdan',os.path.basename(out_path)[:-5]+'.json')
      if os.path.exists(_ep):
          _est=json.load(io.open(_ep,encoding='utf-8'))
      nk=nikud_mishna.apply(pages,sources,_est)
      if nk.get('psk'):
          qa.append(('ניקוד פסוקים',
                     '%d קטעי פסוק בסגנון "פסוק": ב-%d נוספו ניקוד אוטומטי (%d מילים) מן הגמרא '
                     'המנוקדת או מן המקרא המנוקד, ועוד %d מילים בניקוד משוער (דיקטה); %d קטעים נשארו בלי'
                     % (nk['psk'],nk['psk_voc'],nk['psk_words'],nk.get('psk_est',0),nk['psk_left'])))
      if nk['mishnayot']:
          qa.append(('ניקוד המשניות',
                     '%d משניות מתוך %d נוקדו מן הגמרא המנוקדת (%.0f אחוזים), '
                     'ובהן %d מילים מתוך %d (%.0f אחוזים). מילה שכתיבה שונה '
                     'מן המקור נשארת בלי ניקוד במתכוון'
                     % (nk['voc'],nk['mishnayot'],100.0*nk['voc']/nk['mishnayot'],
                        nk['wdone'],nk['words'],100.0*nk['wdone']/max(1,nk['words']))))
          qa.append(('ניקוד משוער',
                     '%d מילים במשנה מנוקדות בניקוד משוער (nikud_generate), ו-%d מילים '
                     'נשארו בלי ניקוד (ראשי תיבות, קיצורים או מילה שלא נמצאה לה התאמה בטוחה)'
                     % (nk.get('est',0),nk.get('left',0))))

  # א (8.10.2026): "הדרן עלך [שם הפרק]" בסוף כל פרק. שם הפרק נלקח משורת פתיחת
  # הפרק עצמה. שורה שכבר קיימת בוורד (בכל סגנון, גם נושא או ד"ה) מקבלת את
  # סגנון "הדרן"; היכן שחסרה - נוספת שורה מן הבנייה בלבד (syn), והוורד אינו
  # נכתב כאן. כשהשורה תיכתב בוורד, זו שמן הבנייה נעלמת מעצמה.
  _HAD_RE=re.compile(r'^[^א-ת]*הדר[ןך]\s+עלך(?=\s|$)')
  def _had_text(u):
      return re.sub(r'\s+',' ',html.unescape(re.sub(r'[֑-ׇ]','',_utxt(u)))).strip()
  # החוקר 8.12.2026 (L25): הדרן מעוטר (אותיות קישוט F/E או סימני +) שאחריו מיד אותו הדרן רגיל - מוצג פעמיים בגיטין ובבבא קמא.
  # תיקון בשכבת העריכה אינו תופס (שורת הדרן אינה ניתנת לעיגון, והעריכה נשארת תלושה), ולכן הבנייה מסירה את המעוטר הכפול בעצמה.
  def _had_key(u):
      return re.sub('[^א-ת]','',_had_text(u).replace('+',''))
  _fl0=[(pg,u) for pg in pages for u in pg['units']]
  _hd_drop=[]
  for (_pa,_ua),(_pb,_ub) in zip(_fl0,_fl0[1:]):
      _ta,_tb=_had_text(_ua),_had_text(_ub)
      if not (_HAD_RE.match(_ta.replace('+','')) and _HAD_RE.match(_tb.replace('+',''))): continue
      if not ('+' in _ta or re.search('[A-Za-z]',_ta)): continue
      _ka,_kb=_had_key(_ua),_had_key(_ub)
      if _ka and _ka==_kb: _hd_drop.append((_pa,_ua))
  for _pa,_ua in _hd_drop:
      _pa['units']=[x for x in _pa['units'] if x is not _ua]
  if _hd_drop:
      qa.append(('טופל בתצוגה: הדרן כפול',f'{len(_hd_drop)} שורות הדרן מעוטרות שאחריהן אותו הדרן רגיל הוסרו מן הבנייה בלבד'))
  _fl=[(pg,u) for pg in pages for u in pg['units']]
  _ops=[j for j,(pg,u) in enumerate(_fl) if u['k']=='perek-start' and (u.get('op') or u.get('mg'))]
  n_had_new=n_had_conv=n_had_noname=0
  _ins=[]
  for _n,_j in enumerate(_ops):
      _end=(_ops[_n+1] if _n+1<len(_ops) else len(_fl))
      _t=html.unescape(_utxt(_fl[_j][1])).strip()
      _m=re.match(r'^[^-–:]*?\s*[-–:]\s*(.+)$',_t)
      _name=re.sub(r'[+]','',_m.group(1)) if _m else ''
      _name=re.sub(r'\s+',' ',_name).strip().rstrip('.,:;').strip()
      _have=[q for q in range(_j+1,_end) if _HAD_RE.match(_had_text(_fl[q][1])) and 'מסכת' not in _had_text(_fl[q][1])[:14]]
      if _have:
          _hu=_fl[_have[-1]][1]
          if _hu['k']!='hadran':
              _hu['k']='hadran'; n_had_conv+=1
          continue
      if not _name:
          n_had_noname+=1; continue
      _pg,_lu=_fl[_end-1]
      _ins.append((_pg,_lu,{'k':'hadran','a':html.escape('הדרן עלך '+_name,quote=False),'l':[],'id':900000+_n,'s':'','syn':1}))
  for _pg,_lu,_nu in _ins:
      _pg['units'].insert([id(x) for x in _pg['units']].index(id(_lu))+1,_nu); n_had_new+=1
  if n_had_new or n_had_conv or n_had_noname:
      qa.append(('טופל בתצוגה: הדרן עלך',
                 f'{n_had_new} שורות "הדרן עלך" נוספו מן הבנייה בלבד (חסרות בוורד), {n_had_conv} שורות הדרן שהיו בסגנון אחר קיבלו את סגנון ההדרן'
                 +(f'; {n_had_noname} פרקים בלי שם בשורת הפתיחה - לא נוספה שורה' if n_had_noname else '')))

  if MN_FROZEN:
      # 5.11.2026: מספר הקטע (א. ב. ...) שבא מן הוורד בסגנון mk לפני ד"ה - מוסתר באתר ובהדפסה
      _mkre=re.compile(r'<i class="mk"[^>]*>.*?</i>\s*',re.S)
      mnseg={}
      for _p in pages:
          for _u in _p['units']:
              # פרומפט 51: המספר נשמר בצד (mka / mkl), כדי ש"הורד וורד" יחזיר אותו לוורד כמו שהיה
              if isinstance(_u.get('a'),str) and 'class="mk"' in _u['a']:
                  _mm=_mkre.search(_u['a'])
                  if _mm and _u['a'].startswith(_mm.group(0)): _u['mka']=_mm.group(0).strip()
                  _u['a']=_mkre.sub('',_u['a'])
              for _li,_ln in enumerate(_u.get('l') or []):
                  if len(_ln)>1 and isinstance(_ln[1],str) and 'class="mk"' in _ln[1]:
                      _mm=_mkre.search(_ln[1])
                      if _mm and _ln[1].startswith(_mm.group(0)): _u.setdefault('mkl',{})[str(_li)]=_mm.group(0).strip()
                      _ln[1]=_mkre.sub('',_ln[1])
  # 7.11.2026 (בקשת בעל הפרויקט): אין עיטור לפני משנה. חציצה שמיד אחריה משנה אינה מוצגת, ובמקומה רווח
  # לפני תיבת המשנה (באתר ב-CSS, בהדפסה gapm). חציצה שיש בה חלון צד נשארת, כדי שלא ייעלם תוכן. הוורד לא נגע.
  _fl2=[(pg,u) for pg in pages for u in pg['units']]
  _drop=set(id(u) for j,(pg,u) in enumerate(_fl2[:-1]) if u['k']=='hatz' and not u.get('w') and _fl2[j+1][1]['k']=='m')
  if _drop:
      for _p in pages: _p['units']=[u for u in _p['units'] if id(u) not in _drop]
      qa.append(('טופל בתצוגה: עיטור לפני משנה','%d עיטורים שלפני משנה אינם מוצגים, ובמקומם רווח. הוורד לא נגע'%len(_drop)))
  # פרומפט 48 סבב ב (16.11.2026, משימה 060): קודי עיטור של גופני BA (למשל "F...E" או "FGH...CGE" סביב
  # "הדרן עלך" בברכות, ב"ב, ב"ק, גיטין, חגיגה ומו"ק) הם אותיות לטיניות שהגופן מצייר כקישוט. הגופן אינו
  # באתר, ולכן בדף ובהדפסה נראו "Eהדרן עלך היה קוראF". כאן מוסרות אותיות לטיניות גדולות (רצף, עם רווחים
  # ונקודות שביניהן) בקצה הטקסט הנראה של יחידה עברית. הוורד אינו נכתב. הבודק בהדפסה מונה כל אות לטינית.
  _ORN_RUN=r'[A-H](?:[A-H\s.]*[A-H])?'
  def _orn_clean(h):
      if not isinstance(h,str): return h
      parts=re.split(r'(<[^>]+>)',h)
      txt=[k for k,x in enumerate(parts) if x and not x.startswith('<') and x.strip()]
      if not txt or not re.search(r'[\u05d0-\u05ea]',''.join(parts[k] for k in txt)): return h
      a,b=txt[0],txt[-1]
      m=re.match(r'^\s*'+_ORN_RUN+r'\s*(?=[\u0590-\u05ff"\'(\[]|$)',parts[a])
      if m and (m.end()<len(parts[a]) or len(txt)>1): parts[a]=parts[a][m.end():]
      b=[k for k,x in enumerate(parts) if x and not x.startswith('<') and x.strip()][-1] if any(x and not x.startswith('<') and x.strip() for x in parts) else b
      m=re.search(r'(?:(?<=[\u0590-\u05ff.,:;!?)\]\'"])|^)\s*'+_ORN_RUN+r'\s*$',parts[b])
      if m and (m.start()>0 or b!=a): parts[b]=parts[b][:m.start()]
      return ''.join(parts)
  n_orn=0
  for _p in pages:
      for _u in _p['units']:
          _old=_u.get('a')
          _u['a']=_orn_clean(_old)
          if _u['a']!=_old: n_orn+=1
          for _ln in (_u.get('l') or []):
              if len(_ln)>1 and isinstance(_ln[1],str):
                  _o=_ln[1]; _ln[1]=_orn_clean(_o)
                  if _ln[1]!=_o: n_orn+=1
  if n_orn:
      qa.append(('טופל בתצוגה: קודי עיטור לטיניים','%d יחידות שבקצה הטקסט שלהן קוד עיטור לטיני (כמו F...E סביב הדרן) - הקוד אינו מוצג. הוורד לא נגע'%n_orn))
  # פרומפט 78 ותוספתו (22.11.2026): טווח הדפים של כל פרק (מן הקובץ, מאומת מול וילנא; סתירה - לפי וילנא) ושם הפרק
  # המלא כששני פרקים מתחילים באותן מילים. לכותרת הרצה בהדפסה ולשורת "דפים בפרק" בדף (בכתיב אחיד "(ב. - כ:)").
  chap={}
  try:
      import perek_range as _PR, chapter_ord as _CO
      chap=_PR.compute(_slug, pages, _CO.chapter_ordinal)
      _nfix=0
      for _p in pages:
          _c=chap.get(_p.get('perek') or '')
          if not _c: continue
          for _u in _p['units']:
              if _u.get('k')=='perek-range' and _u.get('a') is not None:
                  _new=_c['range']
                  if re.sub(r'\s|<[^>]+>','',html.unescape(_u['a']))!=re.sub(r'\s','',_new): _nfix+=1
                  _u['a']=_new
      _nv=[('%s: %s'%(k,v['note'])) for k,v in chap.items() if v.get('note')]
      if _nfix: qa.append(('דפים בפרק','%d שורות "דפים בפרק" הוצגו בטווח המדויק (הוורד לא נגע)'%_nfix))
      if _nv: qa.append(('דפים בפרק - וילנא','; '.join(_nv)[:600]))
  except Exception as _e:
      qa.append(('דפים בפרק','לא חושב: %s'%_e))
  # פרומפט 80 א (23.11.2026): ד"ה משנה מנוקד. אחרי כל תיקוני התצוגה של u['a'] (מספר הקטע, עיטורים), כדי שהשכבה תתאים לנוסח המוצג.
  # ד"ה משנה מנוקד - שכבה נפרדת u['av'] (tools/dh_nikud.py). מקור: משניות ספריא
  # (data/mishna), ומילה שאינה במשנה - המנקד (data/nikud-dh, מסומן nks לבדיקת המנהל). נוסח הוורד (u['a']) אינו משתנה.
  try:
      import dh_nikud
      _dn=dh_nikud.apply(pages,os.path.basename(out_path)[:-5],mbt)
      if _dn['dh']:
          qa.append(('ניקוד ד"ה משנה',
                     '%d ד"ה משנה מתוך %d נוקדו: %d מילים מן המשנה (ספריא), %d מן המנקד (מסומנות לבדיקה), '
                     '%d נשארו בלי ניקוד (ראשי תיבות, מספרים או שלא נמצאו)'
                     % (_dn['voc'],_dn['dh'],_dn['mishna'],_dn['est'],_dn['left'])))
  except Exception as _e:
      qa.append(('ניקוד ד"ה משנה','לא רץ: %s'%_e))

  data={'chap':{k:{'range':v['range'],'full':v['full']} for k,v in chap.items()},'mbt':mbt,'mnseg':mnseg,'masechet':masechet,'pages':pages,'toc':toc,'sty':sty,'ed':ed_stat,'am':amlist,'qa':qa,'nPsk':len(psk),'nAm':sum(am.values()),'src':srcmeta,'nk':nk}
  J=json.dumps(data,ensure_ascii=False).replace('</','<\\/')

  CSS=r'''
  @font-face{font-family:'Frank';src:url(fonts/frank.woff2) format('woff2'),url(fonts/frank.ttf);font-weight:400;font-display:swap}
  @font-face{font-family:'Vilna';src:url(fonts/vilna-r.woff2) format('woff2'),url(fonts/vilna-r.otf);font-weight:400;font-display:swap}
  @font-face{font-family:'Vilna';src:url(fonts/vilna-m.woff2) format('woff2'),url(fonts/vilna-m.ttf);font-weight:500;font-display:swap}
  @font-face{font-family:'Vilna';src:url(fonts/vilna-b.woff2) format('woff2'),url(fonts/vilna-b.otf);font-weight:700;font-display:swap}
  @font-face{font-family:'Vilna';src:url(fonts/vilna-xb.woff2) format('woff2'),url(fonts/vilna-xb.otf);font-weight:900;font-display:swap}
  @font-face{font-family:'VilnaG';src:url(fonts/vilna-g.woff2) format('woff2'),url(fonts/vilna-g.ttf);font-display:swap}
  @font-face{font-family:'Franknatan';src:url(fonts/franknatan.woff2) format('woff2'),url(fonts/franknatan.otf);font-display:swap}
  @font-face{font-family:'Leukmey';src:url(fonts/leukmey.woff2) format('woff2'),url(fonts/leukmey.otf);font-display:swap}
  /* היחס בין גודל האות לרוחב השורה נעול. כל המידות נמדדות ב-em של גוף
     הטקסט, ולכן הגדלה והקטנה משנות הכל יחד ושבירת השורות אינה זזה.

     הערכים נמדדו מקובץ הוורד עצמו (27.9.2026), ולא נבחרו לעין:
       sectPr - עמוד 170x260 מ"מ, שוליים 20 ימין ו-10 שמאל, שני טורים
                ומסילה של 20 מ"מ ביניהם. רוחב הטור: (140-20)/2 = 60 מ"מ.
       Normal - szCs 18, כלומר גוף של 9 נקודות, ומרווח שורה מדויק 11.
     9 נקודות הן 3.175 מ"מ, ומכאן: הטור הוא 60/3.175 = 18.9em והמסילה
     20/3.175 = 6.3em, והשוליים 10/3.175 = 3.15em.

     עד היום עמדו כאן 15.46em ו-5.15em. אלה 60 מ"מ ו-20 מ"מ חלקי 11
     נקודות - כלומר היחס נגזר ממרווח השורה במקום מגודל האות, והשורה
     באתר יצאה צרה בכ-18 אחוזים מזו שבספר. משם באו השורות שנשברו
     לשתיים ו"השורה היתומה".

     והערך שנקבע כאן אינו 18.9 אלא 20.75, מפני שהחשבון לבדו אינו מספיק
     ונדרש כיול. נמדדו 43 פסקאות גוף ארוכות מכל רוחב המסכת: נספרו
     השורות שוורד פורש בהן כל פסקה, ומולן נספרו השורות שהדפדפן פורש
     באותו טקסט ברוחבים שונים. התוצאה:
         15.46em - 9 אחוזי התאמה   (המצב עד היום)
         18.90em - 79 אחוזים       (החשבון הגאומטרי לבדו)
         20.75em - 95 אחוזים       (הנבחר)
     ההפרש נובע מן הגופן: frank.ttf שבדפדפן רחב בכעשרה אחוזים ל-em
     מ-FrankRuehl שוורד מצייר. המסילה והשוליים גדלו באותו יחס בדיוק,
     כדי שפרופורציית העמוד תישמר: מסילה = טור חלקי שלוש, שוליים = חלקי שש.

     --fs נקבע ל-18 כדי שרוחב הטור על המסך יישאר כשהיה (כ-373 פיקסל
     במקום 371), והשורה תחזיק מעתה כשליש יותר טקסט - כמו בספר. */
  /* סולם הכותרות נגזר ממידת הגוף שבוורד, ולא ממספרים שנבחרו לעין:
     נושא = נקודה אחת מעל הגוף, משנה = כגוף, וד"ה משנה = נקודה אחת
     מתחת למשנה. שינוי --body-pt מזיז את שלושתם יחד. */
  :root{--fs:18px;--body-pt:9;--measure:20.75em;--rail:6.92em;--gut:3.46em;--dafgap:1.1em;
        --ink:#1d1a16;--paper:#fbf8f1;--grey:#767171;--gold:#c9a24a;--red:#a83c2f;--bar:46px}
  *{box-sizing:border-box}
  html,body{margin:0;height:100%;background:#e9e4d8;color:var(--ink);font-family:'Frank','Frank Ruhl Libre',serif;overflow:hidden}
  /* פריסת עמודה: בטלפון הסרגל נשבר לשתי שורות ויותר, וגובה קבוע לו
     הסתיר את ראש הטקסט. מעתה הסרגל תופס את גובהו והטקסט את השאר. */
  body{display:flex;flex-direction:column}
  body.hc{--ink:#000;--paper:#fff;--grey:#333}
  /* סרגל הקריאה (7.10.2026): שורה אחת, ארבע קבוצות. הצבעים והכפתורים ב-ui.css. */
  .bar{position:relative;z-index:11;flex:0 0 auto;display:flex;flex-wrap:nowrap;gap:8px;align-items:center;min-height:var(--bar);overflow:visible}
  .bar .sp{flex:1}
  .bar .bg{display:flex;align-items:center;gap:6px;flex:0 0 auto}
  .bar .bg.loc{flex:0 1 auto;min-width:0}
  .bar .bg.sr{flex:1 1 200px;min-width:120px;max-width:340px}
  .bar .sfield{position:relative;width:100%;display:block}
  .bar .sfield .ic{position:absolute;inset-inline-start:11px;top:50%;transform:translateY(-50%);pointer-events:none;color:var(--ink2)}
  .bar .sfield input{width:100%;padding-inline-start:36px}
  .bar .dd,.bar .more{position:relative}
  .bar .bg.adm-only{display:none} body.adm .bar .bg.adm-only{display:flex}
  .bar .edonly{display:none}
  body.ed .bar .edonly{display:flex}
  .bar .edfs{display:inline-flex;gap:2px;margin-inline-start:6px}
  .bar .edfs button{min-width:30px;font-family:'VilnaG','Vilna',serif;font-size:17px;font-weight:700}
  .bar .edfs .pm{font-size:13px;margin-inline-start:1px}
  /* 26.11.2026 (בקשת מיכאל): במצב עריכה חוזרים כלי העבודה - דף קודם/הבא, חיפוש, מקור, תוס', תצוגה
     (גודל האותיות, הגדלת הדף, טור/ספר, ניקוד) ו"עוד" (תוכן, אמוראים, הדפסה). בסמלים בלבד, הכיתוב בריחוף,
     כדי שהכל ייכנס בשורה אחת גם בחלון של כ-930 פיקסלים. מוסתרים בעריכה רק פריטי הלומדים (ווטסאפ, נ"ך המפורש,
     שיתוף, קוד), הלוגו ובורר הפרק (בורר הדף נשאר). החיפוש סמל, ונפתח לרוחב כשלוחצים עליו. */
  body.ed .bar .bg:not(.loc):not(.edonly):not(.edsw):not(.tools):not(.sr){display:none!important}
  html body.ed #bar.bar .ib.stk .t{display:none!important}
  html body.ed #bar.bar .tools .ib.stk{min-width:34px;padding:2px 4px}
  body.ed .bar #lkshbtn,body.ed .bar #qrbtn{display:none!important}
  body.ed .bar .loc #peresel,html body.ed #bar.bar .loc .brand{display:none!important}
  html body.ed #bar.bar .bg.sr{flex:0 0 auto;min-width:0;width:44px;transition:width .15s}
  html body.ed #bar.bar .bg.sr:focus-within{width:210px}
  html body.ed #bar.bar .bg.sr input::placeholder{color:transparent}
  html body.ed .bar #edstat>.ddb .edpub{max-width:8.5em!important;display:block;white-space:normal!important;font-size:13px!important;line-height:1.15}
  html body.ed #bar .edfs button{min-width:26px;padding:0 3px}
  body.ed .bar .loc #curdaf{display:none}
  #curdaf{font-family:'VilnaG','Vilna',serif;font-size:19px}
  /* --lhpx הוא גובה שורת הגוף במידה מוחלטת. פריטי המסילה זקוקים לו:
     line-height שהוא מספר מתייחס לגודל האות של האלמנט עצמו, ולכן ציון דף
     של 1.3em היה מקבל שורה גבוהה ב-30 אחוזים ומגביה את כל היחידה. */
  .flow{--lhpx:calc(var(--fs) * 1.06);
        font-size:var(--fs);line-height:1.06;flex:1 1 auto;min-height:0;background:var(--paper);
        padding:.9em var(--gut);overflow:auto;
        column-width:calc(var(--rail) + var(--measure));column-gap:calc(var(--gut) * 2);
        column-fill:auto;column-rule:1px solid #e6ddc9}
  /* מצב רצף: מבטלים את מכולת-הטורים לגמרי. 'column-count:1' לבדו אינו מספיק -
     המכולה נשארת רב-טורית, ותוכן שאינו נכנס בגובה גולש לטורים נוספים לצדדים
     במקום לגלול למטה. רק 'auto' בשניהם מוציא אותה ממצב טורים. */
  /* המכולה נשארת ברוחב מלא, והשורות עצמן ממורכזות. כך אין תלות ברוחב
     פס-הגלילה ולעולם אין גלילה אופקית. */
  .flow.vert{column-width:auto;column-count:auto;column-rule:0;column-fill:balance;
             width:auto;padding:.9em .6em;overflow-x:hidden}
  /* 'margin:auto' לבדו אינו ממרכז אלמנט-בלוק שרוחבו אוטומטי - הוא נמתח.
     fit-content מצמצם את השורה לרוחב שתי המסילות, ואז המירכוז תופס. */
  .flow.vert .row{width:fit-content;margin:0 auto}
  /* ב1 - המסילה בשני נתיבים, זה לצד זה ולא זה על זה.
     עד כאן היה ציון הדף display:block, ולכן חלון הכותרת ירד לשורה שנייה
     של המסילה. ביחידה בת שורה אחת נפערה שורה לבנה, והחלון עמד ליד חלל
     או ליד היחידה הבאה - לא ליד השורה שהוא מסמן.

     מעתה המסילה היא גריד בן שני נתיבים, בכיוון הקריאה: החיצוני (הימני,
     בקצה העמוד) לציון הדף, והפנימי (הצמוד לטקסט) לחלון או לתווית "משנה".
     כך יושבים שני סמני צד של אותה שורה זה לצד זה, כמו בוורד.

     align-items:baseline בשני המקומות מיישר את שניהם לקו הבסיס של השורה
     הראשונה של הטקסט. line-height:0 לפריטי המסילה הוא הדרך היחידה שבה
     גובה המסילה לעולם אינו עולה על גובה הטקסט: תיבת השורה שלהם אפס,
     האותיות נראות (אין overflow:hidden), וקו הבסיס נשמר. */
  .row{display:grid;grid-template-columns:var(--rail) var(--measure);
       align-items:baseline;break-inside:avoid-column}
  .rail{display:grid;grid-template-columns:minmax(0,1fr) calc(var(--dafw,2.9em) + var(--dafgap));
        align-items:baseline;column-gap:.14em;padding-left:.36em}
  .rail>*{line-height:0}
  .win.w2{line-height:var(--lhpx)}
  /* יחידה שאין לה ציון דף: נתיב הדף מתאפס, והחלון מקבל את כל המסילה */
  .rail:not(:has(.dafmark)){grid-template-columns:minmax(0,1fr) 0}
  /* כותרת הצד קודמת: היא צמודה לטקסט, וציון הדף מימין לה. בצפיפות מאוד - ציון הדף מועלה מעט
     (dup), כך שכותרת הצד ומרקמה עם הטקסט אינם נפגעים לעולם. */
  .rail.hw{grid-template-columns:calc(var(--dafw,2.9em) + .4em) minmax(0,1fr)}
  .rail.hw .dafmark{grid-column:1;justify-self:start}
  .rail.hw .win{grid-column:var(--hwc,2);justify-self:end}
  .rail.hw.dup{grid-template-columns:0 minmax(0,1fr)}
  .rail.hw.dup .dafmark{transform:translateY(-.95em);white-space:nowrap}
  /* 18.11.2026 (מהירות): הטור של החלון נמסר במשתנה ולא בבורר ":has() .win" - הבורר ההוא חייב את הדפדפן לחשב מחדש את כל
     חלונות המסכת בכל הקשה. התוצאה זהה. */
  .rail.hw:not(:has(.dafmark)){grid-template-columns:minmax(0,1fr) 0;--hwc:1}
  /* ההתאמה של החלונות רצה אחרי הציור הראשון (fitSoon); עד אז הם מוסתרים כדי שלא יקפצו */
  .flow.fitting .rail .win{visibility:hidden}
  /* זנב הפרק שטרם נפרס (revealTail): בדף, בלי פריסה וציור. display:none ולא
     content-visibility:hidden - מדידה בתוך תת-עץ נעול כופה פריסה שלו בכל קריאה,
     ושכבת "מקור" קוראת מידות של כל השורות (נמדד: 13 שניות). */
  .flow .row.lz{display:none}
  /* דף שאין בו יחידות: הטקסט ריק, והמסילה אינה תופסת גובה. בלי המינימום
     הזה היה ציון הדף נופל על השורה הבאה. */
  .row>.main:empty{min-height:var(--lhpx)}
  /* עורך המנהל (12.10.2026): בעריכה השורה היא flex ולא grid. נמדד בדפדפן:
     כל הקשה בפסקה אחת כופה פריסה מחדש של כל גריד-שורה בעמוד, ובשבת פרק
     שלם עלה 24 מילישניות לפריסה (בפרק ללא טורים). עם flex, אותה פריסה
     עולה 3.5. הגיאומטריה זהה (נבדק במבחן העורך: tools/editor_qa). בקריאה
     השורה נשארת grid, ולכן שום דבר במראה הקריאה אינו משתנה. */
  @media screen{
    html body.ed .flow:not(.book) .row{display:flex;align-items:baseline;grid-template-columns:none;
      width:calc(var(--rail) + var(--measure))}
    html body.ed .flow:not(.book) .row>.rail{flex:0 0 var(--rail);min-width:0}
    html body.ed .flow:not(.book) .row>.main{flex:1 1 0;min-width:0;box-sizing:border-box}
    html:is(.dev-phone,.dev-narrow) body.ed .flow:not(.book) .row{flex-direction:row;align-items:baseline;column-gap:.35em;
      width:calc(var(--mrail,3.1em) + .35em + var(--measure,20.75em));max-width:100%;margin:0 auto}
    html:is(.dev-phone,.dev-narrow) body.ed .flow:not(.book) .row>.rail{flex:0 0 var(--mrail,3.1em)}
    html:is(.dev-phone,.dev-narrow) body.ed .flow .row.hatz,html:is(.dev-phone,.dev-narrow) body.ed .flow .row.perek-num,html:is(.dev-phone,.dev-narrow) body.ed .flow .row.perek-name{
      flex-direction:column;align-items:stretch;width:auto;margin:0}
    html:is(.dev-phone,.dev-narrow) body.ed .flow .row.hatz>.rail,html:is(.dev-phone,.dev-narrow) body.ed .flow .row.perek-num>.rail,html:is(.dev-phone,.dev-narrow) body.ed .flow .row.perek-name>.rail,
    html:is(.dev-phone,.dev-narrow) body.ed .flow .row.hatz>.main,html:is(.dev-phone,.dev-narrow) body.ed .flow .row.perek-num>.main,html:is(.dev-phone,.dev-narrow) body.ed .flow .row.perek-name>.main{flex:0 0 auto}
  }
  @media screen and (max-width:760px){
    html:not(.dev-phone) body.ed .flow:not(.book) .row{flex-direction:column;align-items:stretch;width:auto}
    html:not(.dev-phone) body.ed .flow:not(.book) .row>.rail,html:not(.dev-phone) body.ed .flow:not(.book) .row>.main{flex:0 0 auto}
  }
  .main{text-align:justify;text-align-last:right}
  .main p{margin:0} .main p:empty::before{content:'\200b'} .main p.nk{font-size:1.09em} .main p.hr{font-size:.82em;color:#4a4137}
  /* פסקה מוזחת (פיסקת תשובה, וסעיפי רשימה): הזחה תלויה, כמו בוורד */
  .main p.in{padding-right:.9em;text-indent:-.9em}
  /* פרומפט 53 (17.11.2026), כלל 24: סימן המעוין - פסקה קצרה ברצף פסקאות קצרות. בלי רווח לפניה (b0), ובמסילה, במקום
     כותרת הצד ובצמוד לטקסט כמוה, סמליל מעוין קטן באפור כהה. מצויר בעיצוב (ריבוע מסובב), ולא כתו: בגופני וילנא שבידינו
     אין מעוין, ותו מגופן מערכת היה משתנה ממכשיר למכשיר. אינו תופס מקום בשורה ואינו מזיז דבר (מיקום מוחלט). */
  .main p.mu{position:relative}
  .main p.mu::before{content:'';position:absolute;left:calc(100% + .5em);top:calc(var(--lhpx) * .5 - .2em);
    width:.3em;height:.3em;background:#4d4d4d;transform:rotate(45deg);pointer-events:none}
  /* פרומפט 84 ב: המעוין שבתוך השורה - אותו סימן ואותו גוון כמו במסילה (אפור כהה, 70% שחור: סימן קטן בגוון בהיר יוצא בבית
     הדפוס כנקודות מטושטשות), קטן מגובה האות ובאמצע גובה השורה. מצויר בעיצוב ולא כתו (בגופני וילנא שבידינו אין מעוין) */
  .bkx.dm{position:relative;display:inline;white-space:nowrap;line-height:0;padding:0 var(--dmx,0px)}
  /* line-height:0: הרווחים הקשיחים שבתוכו אינם מגביהים את השורה (נמדד: בלעדיו השורה גבהה בשני פיקסלים ונחשבה כשורה נוספת) */
  /* פרומפט 95 (25.11.2026, מיכאל): קטן מעט (אלכסון כ-72% מגובה האות העברית, כ-85% מן המעוין הקודם), אפור (62% שחור: אפור ברור על המסך, ובהדפסה עדיין
     מלא ולא נקודות), במרכז גובה האותיות העבריות ובמרכז הריק שבין שתי השיטות, וריק עודף בשורה ניתן קודם לשני צדיו עד כטאב.
     המדידה והמרווח - dmFit (tools/dm_fit.js), רכיב אחד לתצוגה, למצב דפוס ולמנוע ההדפסה. הערכים שכאן הם ברירת המחדל עד
     שהמדידה רצה (ביחידות הרהיט, שגופנו 1.12 מגופן הפסקה) */
  .bkx.dm::before{content:'';position:absolute;right:calc(var(--dmc,.12em) - var(--dmd,.21em) / 2);bottom:var(--dmb,.46em);
    width:var(--dmd,.21em);height:var(--dmd,.21em);background:#626262;transform:rotate(45deg);pointer-events:none}
  /* המדידה של dmFit: הפסקה מיושרת לימין לרגע (שבירת השורות אינה תלויה ביישור), כדי שכל הריק של השורה יהיה בסופה */
  .main p.dmq,p.dmq{text-align:right!important;text-align-last:right!important}
  /* בשורה שבמסילתה ציון דף: המעוין צמוד לטקסט, וציון הדף זז החוצה ממנו (מיכאל, 17.11.2026: "המעוין צריך להיות צמוד
     לשורה ולא סימון הדף - תחליף ביניהם"). עד כאן המעוין עמד מעבר לציון הדף */
  .row:has(>.main>p.mu:first-child)>.rail .dafmark{translate:1.1em 0}
  /* לשורה יש כותרת צד: הכותרת היא ההפרדה, והמעוין אינו מצויר (אחרת הוא עולה על הכותרת) */
  .row:has(>.rail .anchor)>.main>p.mu:first-child::before{display:none}
  /* פסקה שהוחלף סגנונה לכותרת מן האתר וטרם עלתה מן הוורד: נראית ככותרת מיד */
  .main p.nose,.main p.dh{text-align:center;text-align-last:center;font-family:'Vilna',serif}
  .main p.nose{font-family:'Frank','Frank Ruhl Libre',serif;font-weight:700;font-size:calc(var(--k-nose) * 1em)}
  .main p.dh{font-weight:900;font-size:calc(var(--k-dh) * 1em)}
  @media screen{#flow .row.dy{box-shadow:3px 0 0 0 rgba(176,138,58,.75)}#flow .dafmark.dy0{position:relative}
    #flow .dafmark.dy0::after{content:'הדף היומי';position:absolute;top:1.25em;right:0;font:400 .52em/1 'Vilna',serif;color:#8f6a1e;white-space:nowrap;letter-spacing:0}}   /* פרומפט 89 */
  .dafmark{grid-column:2;justify-self:end;font-family:'Vilna',serif;font-weight:900;
           font-size:1.197em;color:#000;margin:0}
  /* אין עוד overflow:hidden ואין ellipsis: חלון שנחתך בשקט הוא כישלון
     שקט. חלון שאינו נכנס מטופל במדידה (fitAnchors), ובסוף מוצג קטן יותר
     ולא נחתך. */
  /* הנתיב הפנימי: חלון הכותרת ותווית "משנה" יחד, זה לצד זה */
  .win{grid-column:1;justify-self:end;white-space:nowrap;text-align:left}
  .anchor{font-family:'Vilna',serif;font-weight:900;font-size:.9em;color:#5a5044}
  /* חלון שנמדד ואינו נכנס בשורה אחת, וליחידה יש שתי שורות טקסט לפחות */
  .win.w2{white-space:normal;line-height:var(--lhpx);text-align:left}
  .mlabel{font-size:.55em;color:#8a7d66;margin-right:.3em}
  /* מסגרת הצד "משנה" (6.10.2026): ריבוע עדין במסילה, מחליפה את "מתני'". אינה
     תופסת מקום בשורת הטקסט, ולחיצה עליה פותחת תפריט ניווט. */
  .mlabel.mbox{font:700 .62em/1.3 'Vilna',serif;color:#7a6a45;border:1px solid #b9ac8e;border-radius:2px;
     background:transparent;padding:0 .35em;margin-right:.3em;cursor:pointer;white-space:nowrap}
  .mlabel.mbox:hover,.mlabel.mbox:focus-visible{background:rgba(201,162,74,.22);outline:none}
  #mbmenu{position:fixed;z-index:30;background:#fbf8f1;border:1px solid #c9bfa8;border-radius:6px;
     box-shadow:0 4px 18px rgba(0,0,0,.25);padding:4px;min-width:11em;font-size:15px;direction:rtl}
  #mbmenu .mbh{padding:3px 10px;color:#7a6a45;font-size:13px;border-bottom:1px solid #e0d8c4;margin-bottom:2px}
  #mbmenu button{display:block;width:100%;text-align:right;background:none;border:0;padding:5px 10px;
     font:inherit;color:#1d1a16;cursor:pointer;border-radius:4px}
  #mbmenu button:hover:not(:disabled){background:rgba(201,162,74,.22)} #mbmenu button:disabled{color:#a99f89;cursor:default}
  /* ג: גודל האות של כל כותרת נגזר מגובה האותיות שנמדד בקובץ הגופן
     (--k-*, נכתבים בסוף גיליון הסגנונות), ולא מנקודות נקובות. מרווח
     השורה של כולן הוא רשת הגוף, וכל מרווח אנכי בא ממחלקות b/a שנגזרו
     מ-w:spacing שבוורד. בלי זה נפערו חללים שנראו כשורות לבנות. */
  .main.mishna{background:#eeeae1;padding:0 .15em;margin:0;font-family:'Vilna',serif;font-weight:700;
          font-size:calc(var(--k-mishna) * 1em);border-right:.1em solid var(--gold)}
  /* ‏.dh ו-.nose יושבים גם על השורה וגם על הטקסט שבתוכה. כלל שאינו
     מוגבל ל-.main היה מוכפל פעמיים, וגודל הכותרת יצא בריבוע המקדם -
     שורש נוסף לכותרות הגדולות. סוכן סריקת התצוגה מדד זאת. */
  /* ד"ה משנה ממורכז, ונושא מודגש וממורכז. (6.10.2026: ד"ה היה מיושר לימין
     רגע אחד והוחזר למרכז; המספור יושב בקצה, ראה .main[data-mn].dh) */
  .main.dh{text-align:center;text-align-last:center;font-family:'Vilna',serif;font-weight:900;
      font-size:calc(var(--k-dh) * 1em);margin:0;position:relative}
  /* ד"ה משנה: רקע אפור עדין שנמוג בצדדים (8.10.2026, בקשת בעל הפרויקט) - כדי
     שלא יתבלבל עם נושא, ולא יתבלבל עם משנה (רקע מלא מקצה לקצה). אותו גוון של
     המשנה, ושקיפות בקצוות. */
  .main.dh,.main p.dh{background:linear-gradient(to right,rgba(238,234,225,0) 0,#eeeae1 24%,#eeeae1 76%,rgba(238,234,225,0) 100%);
      -webkit-print-color-adjust:exact;print-color-adjust:exact}
  /* פרומפט 102 ג: ד"ה משנה שמיד אחריו משנה - ראש תיבת המשנה (dhmJoinable) */
  .row.dhm .main.dh{background:#eeeae1;border-right:.1em solid var(--gold);margin-bottom:0;padding-bottom:0}
  .row.dhm{margin-bottom:0!important;padding-bottom:0!important}
  .row.mdh,.row.mdh .main.mishna,.row.mdh .main.mishna>p:first-child{margin-top:0!important;padding-top:0!important}
  /* כותרת שקלוד ניסח (חום בוורד): חומה גם באתר, במצב מנהל בלבד, כדי להבחין ולהכריע */
  body.adm .main.prop,body.adm .main.prop *{color:#7B3F00!important}
  .main.nose{text-align:center;text-align-last:center;font-family:'Frank','Frank Ruhl Libre',serif;font-weight:700;
        font-size:calc(var(--k-nose) * 1em);margin:0;color:var(--ink)}
  /* פרומפט 80 ב: כותרת הנושא בתוך שורת הד"ה - בגופן הנושא, כתיבה אחת שאינה נשברת בין השורות, באותו גובה שורה */
  .main.dh .nsi{display:inline-block;font-family:'Frank','Frank Ruhl Libre',serif;font-weight:700;font-size:calc(var(--k-nose) / var(--k-dh) * 1em);
        color:var(--ink);line-height:inherit;text-align:center;text-align-last:center;text-indent:0;max-width:100%}
  .main.dh .dhsp{word-spacing:1.1em;white-space:normal}.main.dh .dhsp.dsh{word-spacing:normal;font-weight:400;color:#4d4d4d}
  /* ב. הכוכביות אינן כוכביות: בגופני וילנא יש שרשרת ליגטורות ב-rlig,
     וכל מספר כוכביות נותן עיטור אחר. letter-spacing ביטל אותה, ולכן
     הוא חוזר ל-normal והליגטורות נדלקות במפורש. */
  .main.hatz,.main.mishna p.hatz{text-align:center;text-align-last:center;font-family:'Vilna',serif;font-weight:900;
        font-size:1.1em;letter-spacing:normal;word-spacing:normal;color:#8a7d66;margin:0;
        font-variant-ligatures:common-ligatures;font-feature-settings:"rlig" 1,"liga" 1}
  /* א8: חציצה אינה נשארת לבדה בתחתית טור. בעמוד המודפס מנוע הגיליונות
     מצמיד אותה לפסקה שאחריה. */
  .row.hatz{break-after:avoid-column}
  /* 7.11.2026: רווח בין שתי דעות באותה שורה (ראה lgLook), ואות מספור מודגשת בכותרת צד */
  .og{display:inline-block;width:1.3em;height:0}
  /* פרומפט 60 ה: רשימה ממוספרת (ראה enlLook) - יישור לימין באותה נקודה, בלי מתיחת רווחים ובלי הרווח הקבוע */
  .row.enl .main p.enp{text-align:right!important;text-align-last:right!important}
  .row.enl .og{display:none!important}
  .main p[data-e]{display:none}
  @media screen{body:not(.prn) .dupmark{outline:2px solid #d0342c;outline-offset:1px;background:rgba(208,52,44,.09)}}
  @media print{.dupmark{outline:0!important;background:none!important}}
  .rail b.rlt{font-weight:900}
  /* 7.11.2026: העיטור שלפני משנה הוסר מן הבנייה; במקומו רווח (כמו Ctrl+0 בוורד) לפני תיבת המשנה. בהדפסה הרווח בא מ-gapm */
  /* ח (7.11.2026): הרווח לפני משנה ואחריה לבן, מחוץ לתיבה האפורה. הרווח שבא מן הוורד (b/a בפסקה הראשונה
     והאחרונה) יושב עכשיו על התיבה עצמה ולא בתוכה. גובה כולל לא השתנה. במסך בלבד; בהדפסה gapm. */
  @media screen{
    body:not(.prn) .main.mishna>p:first-child{margin-top:0}
    body:not(.prn) .main.mishna>p:last-child{margin-bottom:0}
    body:not(.prn) .main.mishna:has(>p.b1:first-child){margin-top:calc(var(--lhpx) * .5)}
    body:not(.prn) .main.mishna:has(>p.b2:first-child){margin-top:var(--lhpx)}
    body:not(.prn) .main.mishna:has(>p.b3:first-child){margin-top:calc(var(--lhpx) * 1.5)}
    body:not(.prn) .main.mishna:has(>p.b4:first-child){margin-top:calc(var(--lhpx) * 2)}
    body:not(.prn) .main.mishna:has(>p.a1:last-child){margin-bottom:calc(var(--lhpx) * .5)}
    body:not(.prn) .main.mishna:has(>p.a2:last-child){margin-bottom:var(--lhpx)}
    body:not(.prn) .main.mishna:has(>p.a3:last-child){margin-bottom:calc(var(--lhpx) * 1.5)}
    body:not(.prn) .main.mishna:has(>p.a4:last-child){margin-bottom:calc(var(--lhpx) * 2)}
    body:not(.prn) .flow:not(.book) .row:not(:has(>.main.mishna)):not(.perek-start):not(.perek-num):not(.perek-name):not(.perek-range)+.row>.main.mishna:has(>p.b0:first-child){margin-top:calc(var(--lhpx) * .5)}}
  /* י (7.11.2026): ציון הדף של וילנא (ב. ג: ...) מרוחק מעט יותר מן הטקסט */
  .rail:not(.hw) .dafmark{margin-left:.45em}
  .main.mishna p.hatz{font-size:calc(1.1em * var(--mr))}
  /* פתיחת פרק (6.10.2026): גוש עצמאי לפני המשנה הראשונה, ואינו מתנתק ממנה
     בהדפסה ובטורים: שמור עם הבא. */
  /* ב (8.10.2026): כל פרק מסיים את הטור שלו, וכל פרק חדש מתחיל בראש טור
     חדש. ברצף (טור אחד): רווח ניכר ומכובד, וקו דק, בין הפרקים. */
  .flow:not(.vert):not(.book) .row.chap1{break-before:column}
  .flow.vert .row.chap1{margin-top:6em;padding-top:2.4em;border-top:1px solid #d8cdb4}
  .row.perek-num,.row.perek-name,.row.perek-range,.row.perek-start{break-after:avoid;break-after:avoid-column;break-after:avoid-page}
  /* ב2: חלונות שנערמו זה מעל זה במסילה אחת. line-height:0 של המסילה
     היה מניח אותם זה על זה, ולכן ערימה מקבלת את רשת הגוף. */
  .win.stk{line-height:var(--lhpx)}
  .anchor br.skb{display:none}.sksep::before{content:'\00a0·\00a0'}
  /* ב1: ציון דף שהוא טווח ("יד:-טו.") - קטן יותר, כדי שלא ירחיב את נתיב
     הדף של כל המסכת. רוחבו נמדד ומוגדר לשורה שלו בלבד. */
  .dafmark.rng{font-size:.884em;letter-spacing:-.02em}
  .perek-num .main{font-family:'Franknatan','Vilna',serif;color:var(--red);font-size:1.45em;line-height:1.1}
  .perek-name .main{font-family:'Franknatan','Vilna',serif;color:#8a7d66;font-size:1.09em}
  .perek-range .main{color:var(--red);font-size:.73em}
  .perek-start .main{text-align:center;text-align-last:center;font-family:'Vilna',serif;font-weight:900;color:#000;font-size:calc(var(--k-dh) * 1em)}
  .hadran .main{text-align:center;text-align-last:center;font-family:'Vilna',serif;font-weight:700;color:#000;
           font-size:calc(var(--k-dh) * .92em);margin:0}
  .row.hadran{margin-top:.5em;margin-bottom:.4em}
  /* מרווחי וורד, בחצאי שורה של רשת הגוף. b=לפני, a=אחרי.
     הכללים נכתבים כצאצא של .row כדי שמשקלם יגבר על '.main p{margin:0}'
     ועל כללי הכותרות. בלי זה הם לא חלו כלל, והמרווח שבוורד נעלם. */
  /* מספר קטע משנה (6.10.2026): אות קטנה ועדינה לפני ד"ה משנה, יחידת משנה
     או פסקה שמתחילה בה קטע. תוכן מדומה (::before) ולא טקסט: אי אפשר למחוק
     אותו בטעות בעריכה, והוא אינו משנה את שבירת השורות של הד"ה. */
  .main[data-mn].mishna p:first-child::before,.row.u .main[data-mn]>p:first-child::before{
     content:attr(data-mn) '.';font-family:'Vilna',serif;font-weight:700;font-size:calc(.78em * var(--mr));color:#7a5a14;
     margin-inline-end:.35em;letter-spacing:.02em;unicode-bidi:isolate;white-space:nowrap}
  /* ד"ה משנה ממורכז (כמו לפני המספור). האות מוצבת בהצבה מוחלטת בקצה הימני,
     ומרווח סימטרי משני הצדדים שומר שמרכז הד"ה יישאר מרכז השורה. */
  .main[data-mn].dh{padding-inline:1.5em}
  .main[data-mn].dh::before{content:attr(data-mn) '.';position:absolute;right:.1em;top:0;
     font-family:'Vilna',serif;font-weight:700;font-size:calc(.78em * var(--mr));color:#7a5a14;letter-spacing:.02em;
     unicode-bidi:isolate;white-space:nowrap}
  /* גם כשהמספר כתוב בוורד (סגנון התו "מספר קטע" בתחילת הד"ה): בהצבה מוחלטת, כדי
     שהד"ה יישאר ממורכז */
  .main.dh:has(>.mk:first-child){padding-inline:1.5em}
  /* י3 (14.10.2026): אות הקטע של ד"ה משנה - קטנה, בתוך עיגול דק ובקצה השמאלי של השורה, רחוק ממקום אותיות הרשימה
     (א. ב. ג.) שבמסילה (בקצה הימני), כדי שלא יתבלבלו */
  .main.dh>.mk:first-child{position:absolute;right:auto;left:.1em;top:.12em;white-space:nowrap;
     font-size:calc(.6em * var(--mr));line-height:1.35;padding:0 .35em;border:1px solid currentColor;border-radius:.9em;font-weight:700}
  .mk{font-family:'Vilna',serif;font-weight:700;font-size:calc(.78em * var(--mr));color:#7a5a14;letter-spacing:.02em}
  /* סגנונות תו בתוך משנה. 1 נקודה = --fs / 9 (הגוף 9 נקודות), ובגופן המשנה
     (וילנא מודגש) מוכפלת במקדם הדיו --k-ink. היחסים קבועים (הכרעה 6.10.2026,
     והם נגזרים מגודל המשנה עצמה ולא מגודל הגמרא): משנה = M, ד"ה משנה = M,
     נושא משנה = M בדרגת עובי אחת מעליה (700 -> 900), תנאי המשנה = M פחות
     שתי נקודות, הסבר במשנה = M פחות נקודה. כשהמשנה תשתנה, הם זזים איתה.
     פסקה שכולה "נושא משנה" ממורכזת ככותרת; שורה שחלקה בלבד - נשארת במקומה. */
  /* ד"ה משנה שנוסף אוטומטית בבנייה (14.10.2026): מסומן בקו נקודות, כדי שהמנהל יבחין בינו לבין ד"ה שנכתב בוורד */
  .main.dh.dhauto,.main.dh.dhauto>*:not(.mk){text-decoration:underline dotted;text-underline-offset:.22em}
  .main.mishna .ns{font-weight:900}
  .main.mishna p.nsc{text-align:center;text-align-last:center}
  .main.mishna .am{font-weight:700;font-size:calc(1em - var(--k-ink) * var(--fs) * 2 / 9)}
  .main.mishna .hs{font-size:calc(1em - var(--k-ink) * var(--fs) * 3 / 9)}
  .row .b0{margin-top:0}.row .b1{margin-top:calc(var(--lhpx) * .5)}
  /* "רווח לפני": חצי שורה (b1). כותרת,
     ד"ה משנה או חציצה שלפניה הן עצמן ההפרדה, ולכן הרווח אינו נוסף. */
  .row.dh+.row .main>p.sp:first-child,.row.nose+.row .main>p.sp:first-child,.row.hatz+.row .main>p.sp:first-child{margin-top:0}
  /* 16.11.2026 (פרומפט 48, תיקון 5): כל כותרת (נושא, ד"ה משנה) מקבלת תמיד לפחות "רווח לפני", גם כשלא סומן בוורד.
     לא מכפילים: כותרת שכבר יש לה רווח (b1 ומעלה) או שבאה מיד אחרי כותרת, חציצה או פתיחת פרק - בלי תוספת. בהדפסה המנוע קובע זאת ביחידה */
  .row:is(.dh,.nose)>.main>p:first-child:not(.b1,.b2,.b3,.b4),.row:is(.dh,.nose)>.main:not(:has(>p)):not(.b1,.b2,.b3,.b4){margin-top:calc(var(--lhpx) * .5)}
  .row:is(.dh,.nose,.hatz,.perek-start,.perek-range)+.row:is(.dh,.nose)>.main>p:first-child:not(.b1,.b2,.b3,.b4),.row:is(.dh,.nose,.hatz,.perek-start,.perek-range)+.row:is(.dh,.nose)>.main:not(:has(>p)):not(.b1,.b2,.b3,.b4){margin-top:0}
  .row .b2{margin-top:var(--lhpx)}.row .b3{margin-top:calc(var(--lhpx) * 1.5)}
  /* החוקר 8.12.2026 (L18): כותרת נושא שעבודת סכם כתבה בתוך שורה רגילה (row u) מגיעה כ-p.nose.b0 ונצמדת לפסקה שלפניה (יומא 28, מועד קטן 6).
     כל כותרת נושא מקבלת לפחות חצי שורה לפניה, כמו בשורת nose; אחרי כותרת נושא אחרת, חציצה או פתיחת פרק - בלי תוספת. */
  body:not(.prn) .row.u>.main>p.nose.b0{margin-top:calc(var(--lhpx) * .5)}
  body:not(.prn) .row.u>.main>p.nose.b0+p.nose.b0,body:not(.prn) .row:is(.dh,.nose,.hatz,.perek-start,.perek-range)+.row.u>.main>p.nose.b0:first-child,body:not(.prn) .row.u:has(>.main>p.nose:last-child)+.row.u>.main>p.nose.b0:first-child{margin-top:0}
  .row .b4{margin-top:calc(var(--lhpx) * 2)}
  .row .a0{margin-bottom:0}.row .a1{margin-bottom:calc(var(--lhpx) * .5)}
  .row .a2{margin-bottom:var(--lhpx)}.row .a3{margin-bottom:calc(var(--lhpx) * 1.5)}
  .row .a4{margin-bottom:calc(var(--lhpx) * 2)}
  i{font-style:normal}
  .am{font-family:'Vilna',serif;font-weight:400;font-size:.77em}   /* ג-א: נקודה אחת פחות מ-.88 (בסיס 9) - תמיד קטן מן הטקסט הרץ וגם מן .hs */
  .ps{font-family:'Vilna',serif;font-weight:700;font-size:.9em;color:#2e3f6b} body.hc .ps{color:#000;text-decoration:underline}
  .df{font-family:'VilnaG','Vilna',serif;color:var(--red)} body.hc .df{color:#000}
  .kt{font-weight:700} .hs{font-size:.82em;color:#4a4137} .ot{font-weight:700;font-size:.8em} .tn{font-weight:900} .dm{font-family:'Vilna',serif;font-weight:900;font-size:calc(var(--k-dh) * 1em)}
  /* ד"ה משנה בתוך שורה (הכרעה 6.10.2026): אותו גופן וגודל של פסקת ד"ה משנה, מיושר עם השורה ולא ממורכז, בלי פסקה משלו */
  .main.mishna .dm,.main.dh .dm{font-size:calc(var(--k-dh) / var(--k-mishna) * 1em)} .mf{color:#6a4a1f} .ns{font-weight:700} .b{font-weight:700}
  .u .main:hover{background:rgba(201,162,74,.14)} .hit{background:rgba(201,162,74,.3)}
  mark{background:#ffe27a;color:inherit}
  .panel{position:fixed;top:var(--bar);right:0;bottom:0;width:min(420px,100vw);background:#fbf8f1;box-shadow:-2px 0 16px rgba(0,0,0,.25);overflow:auto;padding:14px 18px;z-index:6;display:none;font-size:15px;line-height:1.6}
  .panel.open{display:block} .panel h3{margin:12px 0 4px;font-size:15px;color:#5a5044;font-weight:500;border-bottom:1px solid #d9d1bd}
  .panel a{color:var(--ink);text-decoration:none;display:block;padding:2px 0;cursor:pointer} .panel a:hover{color:var(--red)}
  /* שלושת סוגי הערכים בתוכן. נושא הוא העיקר ולכן אין לו תווית;
     ד"ה ומשנה מוזחים ונושאים תווית קטנה, ומשנה בצבע פס-המשנה. */
  .panel a.t-dh,.panel a.t-m{padding-right:1.3em;font-size:14px}
  .panel a.t-dh{font-family:'Vilna',serif;font-weight:700}
  .tl{display:inline-block;font-size:11px;background:#eeeae1;color:#8a7d66;border-radius:3px;padding:0 5px;margin-left:5px;font-family:'Frank',serif;font-weight:400}
  .tl.tlm{background:#f4e9cd;color:#8a6d2f}
  .panel .x{float:left;background:none;border:0;font-size:22px;cursor:pointer;color:#5a5044}
  .panel .n{color:#8a7d66;font-size:12px} .res{padding:5px 0;border-bottom:1px dotted #d9d1bd} .res small{color:#8a7d66}
  /* ב3: מקרה שטופל בתצוגה הוא מידע בלבד, באפור - לא משימה */
  .res.qgrey{color:#8a7d66} .res.qgrey b{color:#8a7d66;font-weight:400}
  .tag{display:inline-block;background:#eeeae1;border-radius:3px;padding:0 6px;margin:2px;font-size:13px}
  .chips{display:flex;flex-wrap:wrap}
  /* ---- מצב עריכה (מנהל) ---- */
  .ed [contenteditable]{outline:none;border-radius:2px}
  .ed [contenteditable]:focus{background:rgba(31,78,121,.10)}
  /* שורה ששונתה: נקודה קטנה בשוליים, לא מסגרת. ::after אינו תפוס בדף (::before משמש למספור) */
  .ed [data-edited]{position:relative}
  .ed [data-edited]::after{content:'';position:absolute;inset-inline-end:-1.7em;top:.45em;width:.38em;height:.38em;border-radius:50%;background:var(--blue)}
  .edrow{padding:8px 0;border-bottom:1px solid var(--line);line-height:1.5}
  .edrow .was{color:var(--rd);text-decoration:line-through} .edrow .now{color:var(--gn);font-weight:700}
  .edrow small{color:var(--tx2)}
  .edlost{background:var(--rd-soft);border-inline-start:3px solid var(--rd);padding-inline-start:8px}
  .edsum{background:var(--blue-soft);color:var(--tx);border-radius:var(--r);padding:8px 12px;margin-bottom:8px;font-size:14px;line-height:1.6}
  body.adm .nks{text-decoration:underline;text-decoration-color:#b9b2a2;text-decoration-thickness:1px;text-underline-offset:3px}
  @media print{body.adm .nks{text-decoration:none}}
  .sideask{position:fixed;z-index:15;display:flex;gap:8px;align-items:center;direction:rtl;
    background:var(--pal);color:var(--pal-ink);border-radius:12px;padding:8px 12px;box-shadow:var(--shadow)}
  .sideask input{width:9em}
  .edflash{position:fixed;z-index:14;left:50%;transform:translateX(-50%);bottom:64px;display:none;
     background:var(--pal);color:var(--pal-ink);border-radius:var(--r);padding:8px 18px;font-size:15px;
     box-shadow:var(--shadow)}
  /* סרגל העריכה שבסרגל העליון: מונה, בטל, מתג */
  .edpub{font-size:14px}.edpub.bad{color:var(--rd);font-weight:700}
  #procnote{font-size:13px;color:var(--tx2)}
  /* החלונית הצפה של הסגנונות: הבית היחיד של הסגנונות. כהה, ליד הבחירה. */
  .stybar{position:fixed;z-index:12;display:none;flex-direction:column;width:244px;max-height:calc(100vh - 110px);overflow:auto;
     background:var(--pal);color:var(--pal-ink);border:1px solid var(--pal-line);border-radius:14px;
     padding:0 0 8px;box-shadow:var(--shadow);font-size:14px;direction:rtl}
  /* פס הסגנונות כשאין שוליים (פרומפט 24): שורה אחת מתחת לסרגל, גלילה אופקית, והטור מתחתיו */
  .stybar.strip{width:100vw;max-width:none;max-height:none;border-radius:0;flex-direction:row;align-items:center;
     overflow-x:auto;overflow-y:hidden;padding:0;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,.18)}
  .stybar.strip .sthd{position:static;border-radius:0;padding:4px 8px;flex:none}
  .stybar.strip .stbody{flex-direction:row;align-items:center;flex-wrap:nowrap;padding:3px 4px;gap:4px}
  .stybar.strip .stgrp{flex-direction:row;align-items:center;flex-wrap:nowrap;border-bottom:0;border-right:1px solid var(--pal-line);padding:0 6px;margin:0}
  .stybar.strip .stgrp:first-child{border-right:0}
  .stybar.strip.more .strare{flex-direction:row}
  .stybar.strip button{width:auto;white-space:nowrap;flex:none}
  .stybar.strip .stmore{width:auto;margin:0}
  .stybar.strip .stclr{border-top:0;margin:0;padding-top:4px}
  .stybar .sthd{display:flex;align-items:center;justify-content:space-between;padding:6px 8px 6px 10px;position:sticky;top:0;background:var(--pal);border-radius:14px 14px 0 0}
  .stybar .stgrip{cursor:grab;color:var(--pal-ink);font-weight:700;font-size:13px;flex:1;user-select:none;touch-action:none}
  .stybar .stbody{display:flex;flex-direction:column;gap:2px;padding:2px 6px}
  .stybar .stgrp{display:flex;flex-direction:column;gap:2px;padding-bottom:6px;margin-bottom:4px;border-bottom:1px solid var(--pal-line)}
  .stybar .stgrp:last-child{border-bottom:0;margin-bottom:0;padding-bottom:0}
  .stybar .ttl{color:var(--pal-mute);font-size:12px;font-weight:700;padding:3px 6px}
  .stybar button{display:flex;justify-content:space-between;align-items:center;gap:8px;width:100%;text-align:right;
     font:500 14px/1.2 var(--ui);color:var(--pal-ink);background:transparent;border:0;border-radius:8px;padding:6px 8px;min-height:32px;cursor:pointer;
     transition:background var(--t)}
  .stybar button:hover{background:var(--pal-hover)}
  .stybar button.on{background:var(--pal-ink);color:var(--pal)}
  .stybar button.on kbd{color:var(--pal);border-color:var(--pal)}
  .stybar kbd{font-size:11px;padding:2px 5px;min-width:0;color:var(--pal-mute);border-color:var(--pal-line);background:transparent}
  .stybar .stmin,.stybar .stmore{width:auto;color:var(--pal-mute);font-size:13px;padding:4px 8px;min-height:28px;justify-content:center}
  .stybar .stmore{width:100%;margin-top:2px}
  .stybar .strare{display:none;flex-direction:column;gap:2px}
  .stybar.more .strare{display:flex}
  .stybar .m2{display:none}.stybar.more .m1{display:none}.stybar.more .m2{display:inline}
  .stybar .stclr{border-top:1px solid var(--pal-line);border-radius:0 0 8px 8px;margin-top:4px;padding-top:8px;justify-content:center;font-weight:700}
  .stybar.col{width:auto;padding:0}
  .stybar.col .stico{width:auto;padding:8px 14px;border-radius:14px}
  @media print{.stybar{display:none!important}}
  /* ---- הצע תיקון (לכל הלומדים) ---- */
  .pick #flow .main p:hover,.pick #flow .anchor:hover,.pick #flow .main.dh:hover,.pick #flow .main.nose:hover{
    background:rgba(201,162,74,.28);cursor:crosshair;border-radius:2px}
  .hint{position:fixed;top:calc(var(--bar) + 8px);right:50%;transform:translateX(50%);z-index:9;
        background:#2b2620;color:#f1ead9;padding:7px 16px;border-radius:5px;font-size:15px;box-shadow:0 2px 10px rgba(0,0,0,.3)}
  .modal{position:fixed;inset:0;z-index:10;background:rgba(29,26,22,.45);display:flex;align-items:center;justify-content:center;padding:14px}
  .modal .box{background:var(--paper);border-radius:9px;max-width:540px;width:100%;max-height:88vh;overflow:auto;
              padding:16px 20px;box-shadow:0 6px 30px rgba(0,0,0,.35);font-size:15px;line-height:1.6}
  .modal h3{margin:0 0 4px;font-family:'Vilna',serif;font-weight:700;font-size:20px}
  .modal .ref{color:#8a7d66;font-size:13px;margin-bottom:9px}
  .modal .sel{background:#fff;border:1px dashed #d9d1bd;border-radius:5px;padding:8px 11px;margin-bottom:10px;max-height:150px;overflow:auto}
  .modal label{display:block;margin:9px 0 3px;font-size:14px;color:#5a5044}
  .modal textarea,.modal input{font:inherit;width:100%;border:1px solid #d9d1bd;border-radius:5px;padding:6px 9px;background:#fff}
  .modal textarea{min-height:92px;resize:vertical}
  .modal .btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:13px}
  .modal button{font:inherit;font-size:15px;border:0;border-radius:5px;padding:7px 16px;cursor:pointer;background:#eeeae1;color:#4a4137}
  .modal button.go{background:#4a6b3f;color:#fff}
  .sgrow{padding:7px 0;border-bottom:1px dotted #d9d1bd;line-height:1.5}
  .qloc{margin:3px 0 6px;font-size:12px;line-height:1.7} .qloc a{display:inline-block;margin:0 0 2px 6px;padding:0 6px;border:1px solid #d9d1bd;border-radius:3px;cursor:pointer;color:#5a5044} .qloc a:hover{background:var(--gold)}
  .sgrow q{color:#5a5044} .sgrow b{display:block} .sgrow small{color:#8a7d66}
  .sgrow button{font:inherit;font-size:13px;background:#eeeae1;border:1px solid #e0d8c4;border-radius:4px;padding:2px 9px;cursor:pointer;margin-left:5px;margin-top:4px}
  .sqctx{background:#fff;border:1px dashed #d9d1bd;border-radius:4px;padding:5px 8px;margin:4px 0;font-size:14px;line-height:1.5}
  /* ד4: שורה שיש עליה הצעה ממתינה - צהוב עדין, רק במצב מנהל */
  .sgp{background:rgba(255,226,122,.38);border-radius:2px}
  #sqbtn.on{background:#a83c2f;color:#fff}
  #sqtop.on{background:#a83c2f;color:#fff;border-color:#a83c2f}#sqtop .badge:empty{display:none}
  /* ---- מגירת "מקור": הגמרא המנוקדת ---- */
  /* סימון "מקור": שכבה צפה מחוץ ל-#flow. לא בזרימה, לא בעריכה, לא בסמן, לא בהעתקה. */
  #srcl{position:fixed;left:0;top:0;width:0;height:0;z-index:5;pointer-events:none}
  /* סמל "מקור": אינו תווית גלויה. מופיע בריחוף על השורה, בשוליים, ולא תופס מקום בשורה. בטלפון: לחיצה ארוכה. */
  #srcl .srcb{position:fixed;pointer-events:auto;user-select:none;-webkit-user-select:none;display:flex;align-items:center;justify-content:center;
        width:28px;height:28px;padding:0;margin:0;background:var(--sheet);border:1px solid var(--line);color:var(--blue);
        border-radius:8px;cursor:pointer;opacity:0;transition:opacity .15s,background .15s}
  #srcl .srcb .ic{width:16px;height:16px}
  #srcl .srcb.hot,#srcl .srcb:hover,#srcl .srcb:focus-visible{opacity:1}
  #srcl .srcb:hover,#srcl .srcb:focus-visible{background:var(--blue-soft);border-color:var(--blue)}
  @media (hover:none){#srcl .srcb{display:none}}
  body.srcoff #srcl{display:none}
  .src{position:fixed;z-index:9;background:var(--paper);box-shadow:0 -2px 18px rgba(0,0,0,.25);
       display:flex;flex-direction:column;font-size:17px;line-height:1.75}
  .src.peek{left:0;right:0;bottom:0;height:var(--srch,38vh)}
  .src.split{left:0;top:var(--barH,52px);bottom:0;width:var(--srcw,50vw);box-shadow:2px 0 18px rgba(0,0,0,.22)}
  /* מצב מלא: מתחת לסרגל העליון ולא מאחוריו, כדי שכפתור הסגירה ותפריט התצוגה יישארו נגישים (12.10.2026) */
  .src.full{left:0;right:0;top:var(--barH,52px);bottom:0}
  body.splitsrc .flow{width:calc(100vw - var(--srcw,50vw));margin-left:auto}
  .srchd{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;padding:7px 14px;background:#2b2620;color:#f1ead9;font-size:14px;flex:0 0 auto}
  .srchd b{font-family:'VilnaG','Vilna',serif;font-size:17px;font-weight:400}
  .srchd .sp{flex:1}
  .srchd button{font:inherit;font-size:13px;background:#4a4137;color:#f1ead9;border:0;border-radius:4px;padding:3px 10px;cursor:pointer}
  .srchd button.on{background:var(--gold);color:#2b2620}
  .srcbody{flex:1 1 auto;overflow:auto;padding:12px 18px}
  .srcbody h4{margin:14px 0 6px;font-size:14px;font-weight:500;color:#8a7d66;border-bottom:1px solid #e0d8c4;padding-bottom:3px}
  .srcseg{background:#fdf6e3;border-right:3px solid var(--gold);border-radius:4px;padding:9px 12px}
  .srcall p,.srcseg p{margin:0 0 .5em;padding:2px 5px;border-radius:3px}
  .srcall .sgx{margin:0 0 .5em;padding:2px 0;border-radius:3px}
  .srcall .sgx.hit{background:#fdf1d8;box-shadow:inset 3px 0 0 var(--gold)}
  .prs{font-size:.84em;line-height:1.5;color:#4a4137;background:#f2ede0;border-right:2px solid #cdc3a8;
       border-radius:3px;margin:2px 5px 6px;padding:5px 9px}
  .sscope{display:flex;gap:6px;margin:0 0 8px}.sscope button{font:inherit;font-size:14px;padding:2px 12px;border:1px solid var(--line);border-radius:999px;background:var(--sheet);color:var(--tx);cursor:pointer}.sscope button.on{background:var(--blue);color:var(--blue-ink);border-color:var(--blue)}
  .srchd .srcsep{width:1px;align-self:stretch;background:#5a5147;margin:0 4px}
  .srcft{flex:0 0 auto;padding:6px 14px;font-size:12px;color:#8a7d66;background:#f3eee2;border-top:1px solid #e0d8c4}
  .srcbody .ld{color:#8a7d66;font-size:15px}
  .spg .sgx{margin:0 0 .5em;padding:2px 0;border-radius:3px}
  .spg p{margin:0 0 .5em;padding:2px 5px}
  .spg h4{position:sticky;top:-12px;background:var(--paper);z-index:1;margin:14px 0 6px}
  .spg .sgx.cov{background:#fdf7e8;box-shadow:inset 3px 0 0 #e3d3a6}
  .spg .sgx.hit{background:#f8e6b8;box-shadow:inset 4px 0 0 var(--gold)}
  .sdaf{font-family:'VilnaG','Vilna',serif;font-size:17px;min-width:2.4em;text-align:center}
  /* רש"י שזור בגמרא (21.12.2026) */
  #srcx .srchd>button.rsbtn{font-family:'Frank',serif;font-size:14px;font-weight:700;height:24px;padding:0 12px!important;border-radius:999px!important;border:1px solid currentColor!important;background:transparent!important;color:inherit;opacity:.85}
  #srcx .srchd>button.rsbtn.on{background:#b0863a!important;border-color:#b0863a!important;color:#fff!important;opacity:1}
  .rsb{position:relative;margin:0 4px 12px 14px;padding:6px 12px 6px 4px;border-right:2px solid #c9a96a;
       font-family:'Frank',serif;font-size:.8em;line-height:1.6;color:#4e4236}
  .rsb .rlb{display:inline-block;font-size:.78em;font-weight:700;color:#9a7a3e;letter-spacing:.02em;margin:0 0 2px}
  .spg .rsb p.rshc{margin:0 0 .2em;padding:1px 4px;border-radius:3px;cursor:default}
  .rdh{font-weight:700;color:#7a4a1e}
  .rdhm{background:linear-gradient(transparent 64%,rgba(201,169,106,.38) 0);border-radius:2px;cursor:pointer}
  .rdhm.hv,.spg .rsb p.rshc.hv{background:#f3e3bb}
  .rdhm.fl,.spg .rsb p.rshc.fl{background:#efd28f;transition:background .25s}
  @media print{.rsb{display:none}}
  .smenu{position:relative}
  .smpop{display:none;position:absolute;top:100%;left:0;z-index:20;background:#2b2620;border-radius:6px;padding:8px;min-width:190px;box-shadow:0 6px 22px rgba(0,0,0,.35)}
  .smpop.open{display:block}
  .smpop button{display:block;width:100%;margin:2px 0;text-align:right}
  .sml{font-size:12px;color:#c9bfa8;margin:6px 4px 2px}
  /* מפריד נגרר (7.10.2026): רחב לאצבע, קו גלוי תמיד, לחיצה כפולה מחזירה לחצי-חצי */
  .srcdrag{position:absolute;top:0;bottom:0;right:-12px;width:24px;cursor:col-resize;z-index:12;touch-action:none}
  .srcdrag::after{content:"";position:absolute;top:0;bottom:0;left:10px;width:4px;background:rgba(201,162,74,.55);border-radius:2px;transition:background .15s}
  .srcdragv{position:absolute;left:0;right:0;top:-12px;height:24px;cursor:row-resize;z-index:12;touch-action:none}
  .srcdragv::after{content:"";position:absolute;left:0;right:0;top:10px;height:4px;background:rgba(201,162,74,.55);border-radius:2px;transition:background .15s}
  .srcdrag:hover::after,.srcdragv:hover::after,body.srcdragging .srcdrag::after,body.srcdragging .srcdragv::after{background:var(--gold)}
  body.srcdragging{user-select:none;-webkit-user-select:none}
  body.srcdragging .src .srcbody{pointer-events:none}
  .src:focus{outline:none}
  @media screen and (max-width:760px){.src.split{left:0;right:0;top:auto;bottom:0;width:auto;height:60vh}
    body.splitsrc .flow{width:auto;margin-left:0}}
  @media print{.src,.srcb,#srcl{display:none!important}}
  /* ---- תצוגת ספר והדפסה: עמוד הספר, 90x130 מ"מ ----
     הכרעת בעל הפרויקט, 27.9.2026: שורה נטו 6 ס"מ, שוליים ימין 2 ושמאל 1,
     וגובה הדף 13 ס"מ - וההדפסה כמו בוורד וכמו בתצוגה. נמדדו כל 28 קובצי
     הוורד, וזו הגיאומטריה של רובם המכריע; סוכה בת שני הטורים היא החריגה,
     ושני טוריה הם בעצם שני עמודים של 90 זה לצד זה.

     הגיליון הוא עתה העמוד כולו: 90x130 מ"מ, שוליים עליון 10, תחתון 5,
     שמאל 10; ובתוכו מסילה 20 ומידה 60. הכותרת הרצה יושבת בתוך 10 המ"מ
     העליונים ואינה אוכלת מגובה הטקסט, שהוא 115 מ"מ נטו.
     במידות ה-em של היחס הנעול (60 מ"מ = 20.75em): עמוד 31.125x44.979,
     כותרת רצה 3.458, שוליים תחתונים 1.729, וגוף הטקסט 39.792. */
  .flow.book{--lh:1.342;--lhpx:calc(var(--fs) * var(--lh));
             column-width:auto;column-count:auto;column-rule:0;
             column-fill:balance;line-height:var(--lh);
             display:grid;grid-template-columns:repeat(var(--sheets,2),31.125em);
             gap:1.4em;justify-content:center;align-content:start;
             padding:1em var(--gut);overflow:auto;direction:rtl}
  .sheet{width:31.125em;height:44.979em;background:var(--paper);overflow:hidden;
         box-shadow:0 1px 6px rgba(0,0,0,.14);border:1px solid #e6ddc9;border-radius:2px;
         padding:0 0 1.729em 3.458em;display:flex;flex-direction:column}
  .shhd{flex:0 0 auto;height:3.458em;display:flex;align-items:center;gap:.5em;font-size:.62em;
        color:#8a7d66;overflow:hidden;white-space:nowrap}
  /* הנושא הוא החלק שמתקצר, ולא שם המסכת וציון הדף */
  .shhd>span:nth-child(2){overflow:hidden;text-overflow:ellipsis;min-width:0}
  .shhd .nm{font-family:'Vilna',serif;font-weight:700;color:#5a5044}
  .shhd .sp{flex:1}
  .shhd .df{font-family:'VilnaG','Vilna',serif;color:var(--red);font-size:1.25em}
  .shbody{flex:1 1 auto;overflow:hidden;width:27.667em}
  .flow.book .row{break-inside:auto}
  #gauge{position:fixed;top:0;left:0;visibility:hidden;pointer-events:none;
         z-index:-1;overflow:hidden;contain:layout style;background:var(--paper)}
  /* בטלפון גיליון אחד, וגודל האות מוקטן כדי שרוחב הגיליון ייכנס למסך.
     זה בדיוק מה שהכלל הנעול מתיר: היחס קבוע, ורק --fs זז. בלעדי זה
     הגיליון יצא 553 פיקסל במסך של 375, והלומד היה נדרש לגלול לצדדים. */
  @media screen and (max-width: 900px){.flow.book{--sheets:1!important}}
  @media screen and (max-width:900px){.flow.book{font-size:min(var(--fs),calc((100vw - 2.2rem) / 31.125))}}
  /* ד - ההדפסה היא מנוע הגיליונות, גיליון אחד בעמוד. גודל האות נגזר
     מן היחס הנעול (60 מ"מ חלקי 20.75) ורשת השורות 11 נקודות, כבוורד. */
  @media print{
    .flow.book{display:grid!important;grid-template-columns:90mm!important;gap:0;
               width:90mm;padding:0;justify-content:start;
               line-height:11pt;--lhpx:11pt;overflow:visible}
    .sheet{width:90mm;height:130mm;box-shadow:none;border:0;border-radius:0;
           padding:0 0 5mm 10mm;break-inside:avoid;break-after:page}
    .flow.book .sheet:last-child{break-after:auto}
    .shbody{width:80mm}
    .shhd{height:10mm;font-size:6.5pt}
  }
  /* ---- הדפסה: עמוד הספר עצמו ----
     הכרעת בעל הפרויקט, 27.9.2026: עמוד 90x130 מ"מ, טור אחד, מידה 60,
     שוליים ימין 20 (הם המסילה עצמה) ושמאל 10, עליון 10 ותחתון 5. זו
     הגיאומטריה של רוב קובצי הוורד; העמוד של 170 בשני טורים, שכויל
     בשלב ח1 על סוכה, היה החריג ולא הכלל.

     ההדפסה כולה עוברת עתה במנוע הגיליונות: הוא לבדו יודע לעמד בזהירות
     (כותרת אינה נפרדת מן התוכן שאחריה) ולתת כותרת רצה, ושני הדברים
     אינם אפשריים בטורי-CSS. לכן אין כאן עוד מסלול הדפסה של .flow.

     גודל האות בהדפסה נגזר מן היחס הנעול ולא נקבע לחוד: המידה 60 מ"מ
     והיחס 20.75, ולכן האות היא 60/20.75 מ"מ (כ-8.2 נקודות). בוורד היא
     9 נקודות, וההפרש הוא זה שנמדד בח0 - frank.ttf שבדפדפן רחב בכעשרה
     אחוזים ל-em מ-FrankRuehl. כך השורות מתלכדות עם הספר, ורשת השורות
     נשארת 11 נקודות כבוורד. */
  @media print{
    .bar,.panel{display:none}
    html,body{overflow:visible;background:#fff;height:auto}
    body{display:block}
    :root{--measure:60mm;--rail:20mm;--gut:0;--fs:calc(60mm / 20.75)}
    .flow{width:90mm;height:auto;overflow:visible;padding:0;
          font-size:var(--fs);line-height:11pt;--lhpx:11pt;
          columns:auto;column-count:1;column-gap:0;column-rule:0}
    .flow.vert{width:90mm;columns:auto;column-count:1;padding:0}
    .flow.vert .row{width:auto;margin:0}
    .row{grid-template-columns:20mm 60mm;break-inside:avoid}
    @page{size:90mm 130mm;margin:0}
  }
  /* שאילתת הטלפון מוגבלת למסך במפורש. בלעדי זה היא תפסה גם בהדפסה:
     עמוד של 170 מ"מ הוא כ-643 פיקסל, כלומר פחות מ-760, והיא באה אחרי
     גוש ההדפסה - ולכן היא ביטלה את שני הטורים ואת רוחב המסילה, והעמוד
     המודפס יצא טור אחד רחב. */
  @media screen and (max-width:760px){:root{--fs:20px}
    .flow{column-width:auto;column-count:1;column-rule:0;width:auto;padding:.7em .8em}
    .row{grid-template-columns:1fr;align-items:start}
    /* בטלפון המסילה מעל הטקסט, בשורה אחת, וציון הדף והחלון זה לצד זה */
    .rail{display:block;text-align:right;padding:0;line-height:1.06}
    .rail>*{line-height:inherit}
    .win{display:inline;white-space:normal}
    .win.w2{line-height:inherit}
    /* מעוין בטלפון: אין מסילה לצד הטקסט, ולכן הסמליל בפתח הפסקה */
    .main p.mu::before{position:static;display:inline-block;vertical-align:.25em;margin-left:.45em}
    .anchor{display:inline;font-size:.82em;color:#4a4137}
    .dafmark{display:inline-block;margin-left:.5em}
    .mlabel{display:inline-block;margin-left:.4em}}
  '''

  # שער: סוגר מיותר בגיליון הסגנונות מבטל בשקט את הכלל שאחריו. כך אבדה
  # פעם שאילתת הטלפון כולה, והדף נראה תקין בכל מסך אחר.
  if CSS.count('{') != CSS.count('}'):
      raise SystemExit('עצירה: גיליון הסגנונות אינו מאוזן - %d פתיחות מול %d סגירות'
                       % (CSS.count('{'), CSS.count('}')))

  # ג: המקדמים שנמדדו מן הגופנים, ומרווחי השורה שנמדדו מן הוורד של
  # המסכת הזאת. הם נכתבים בסוף גיליון הסגנונות, ולכן גוברים על מה
  # שנכתב למעלה. מרווח השורה של כותרות פרק אינו נוגע כאן במתכוון:
  # פתיחת פרק תופסת מקום גם בספר.
  # פרומפט 56 א5: יחס המוגדל לרגיל הישן (גוף 11.5 מול 10.5872 נק', tools/print/profiles/a4-large.json ו-archive/a4.json)
  _S56 = 11.5 / 10.5872
  SCREEN_BIG = {'fs': 18 * _S56, 'fsm': 20 * _S56, 'meas': 20.75 / _S56, 'rail': 6.92 / _S56, 'gut': 3.46 / _S56,
                'k': 1 / _S56, 'mrail': 3.1 / _S56, 'amp': 1 / 11.5, 'ps': 0.2 / 11.5, 'tot': (20.75 + 6.92 + 3.46) / _S56}
  CSS = CSS + ('''
  @font-face{font-family:'Frank';src:url(fonts/frank-b.woff2) format('woff2'),url(fonts/frank-b.ttf);font-weight:700;
             font-display:swap;size-adjust:%.2f%%}
  @font-face{font-family:'Frank';src:url(fonts/frank-b.woff2) format('woff2'),url(fonts/frank-b.ttf);font-weight:900;
             font-display:swap;size-adjust:%.2f%%}
  :root{--k-nose:%.4f;--k-dh:%.4f;--k-mishna:%.4f;--k-ink:%.4f;--mr:%.5f}
  .main.nose,.main.dh,.main.mishna{line-height:var(--lhpx)}
  /* המשנה וד"ה משנה גדלו (6.10.2026) ושורת הזרימה על המסך נשארה 1.06: ניקוד
     המשנה נגע בשורה שמעליו (גובה הדיו 21.4 מול תיבת שורה 19.1 ב-18 פיקסל).
     בזרימה על המסך הן מקבלות שורה גבוהה מרשת הגוף (פי 1.13); בתצוגת הספר (1.342) ובהדפסה
     (11 נקודות) אין צורך, והרשת שלהן נשארת. */
  @media screen{.flow:not(.book) .main.dh,.flow:not(.book) .main.mishna{line-height:calc(var(--fs) * 1.2)}}
  .main.hatz{line-height:calc(var(--lhpx) * %.4f)}
  /* ד"ה משנה וכותרת נושא (13.10.2026): תמיד ממורכזים, ולפניהם חצי שורה בדיוק
     (לא שורה לבנה, ולא הערך שבוורד). הרווח אינו מצטבר: בראש טור הדפדפן קוצץ
     אותו, ואחרי שורת פתיחת פרק או אחרי חציצה הוא מבוטל. */
  .row>.main.dh,.row>.main.nose{text-align:center;text-align-last:center;margin-top:calc(var(--lhpx) * .5)}
  :is(.perek-num,.perek-name,.perek-range,.perek-start,.hatz)+.row>:is(.main.dh,.main.nose),
  .row:has(>.main>p.hatz:last-child)+.row>:is(.main.dh,.main.nose){margin-top:0}
  /* מסכת בלי תוספות: הכפתור נראה אפור ואינו מוביל לשכבה ריקה (13.10.2026) */
  #tosbtn.tosnone{opacity:.5;cursor:default}
  /* הודעה בראש הדפסה רגילה של מבקר (13.10.2026) */
  #prnnote{display:none}
  @media print{#prnnote{display:block;font:11px/1.4 Frank,serif;color:#555;text-align:center;border-bottom:1px solid #ccc;margin:0 0 4px;padding:2px 0}}
  ''' % (K_BOLD * 100, K_BOLD * 100, K_NOSE, K_DH, K_MISHNA, K_INK, 9.0 / MISHNA_PT, line_ratio('hatz')))

  # פרומפט 56 א5 (17.11.2026, מיכאל): "גודל האותיות צריך להיות החלטה לגבי כל האתר, וכל המסכתות, וכן גודל האותיות של
  # האמוראים שצריכים לגדול בעוד מספר אחד בהתאמה". הטקסט הרץ על המסך גדל ביחס של המוגדל לרגיל הישן (11.5 / 10.5872),
  # ורוחב הטור נשאר בפיקסלים (הטור הוא 19.103em כמו בהדפסה המוגדלת, במקום 20.75em) - כמו בהדפסה: פחות אותיות בשורה.
  # כותרת הצד (המסילה), ההסבר, המשנה, ד"ה משנה, הנושא והחציצה נשארים בגודלם המוחלט (--sk). אמוראים: הגודל המוחלט ועוד
  # נקודה אחת (--amp = נקודה אחת ביחס לגוף 11.5). פסוק: ריווח אותיות 0.2 נק' (ביחס לגוף 11.5), רק במילות הפסוק.
  # מנוע ההדפסה (html.prn) מגדיר את כל אלה בעצמו מן הפרופיל, ולכן שם --sk=1 ו---amp=0.
  CSS = CSS + '''
  @media screen{
    :root{--fs:%(fs).3fpx;--measure:%(meas).4fem;--rail:%(rail).4fem;--gut:%(gut).4fem;--sk:%(k).5f;--amp:%(amp).5fem}
    html.prn{--sk:1;--amp:0em}
    .main p.nose,.main.nose{font-size:calc(var(--k-nose) * var(--sk) * 1em)}
    .main p.dh,.main.dh,.dm{font-size:calc(var(--k-dh) * var(--sk) * 1em)}
    .main.mishna{font-size:calc(var(--k-mishna) * var(--sk) * 1em)}
    .main.mishna .dm,.main.dh .dm{font-size:calc(var(--k-dh) / var(--k-mishna) * 1em)}
    .main.hatz{font-size:calc(var(--sk) * 1em)}
    .main:not(.mishna) .hs{font-size:calc(.82em * var(--sk))}
    .main:not(.mishna) .am{font-size:calc(.77em * var(--sk) + var(--amp))}
    .rail{font-size:calc(var(--sk) * 1em)}
    html:not(.prn) .ps{letter-spacing:%(ps).5fem}
  }
  @media screen and (max-width:760px){:root{--fs:%(fsm).3fpx}}
  @media screen{html:is(.dev-phone,.dev-narrow){--mrail:%(mrail).4fem}}
  @media screen and (max-width:900px){.flow.book{font-size:min(var(--fs),calc((100vw - 2.2rem) / %(tot).4f))}}
  ''' % SCREEN_BIG
  CSS = CSS + '''
  /* פרומפט 93: "הגדל / הקטן" בתצוגה - עמודת התוכן כולה (הטקסט, המסילה, החלונות) גדלה כגוש. מסך בלבד, לא בהדפסה */
  /* ההגדלה חלה על תוכן העמודה ולא על תיבת העמודה עצמה: כך רוחב העמודה, גובהה ומגירת "מקור" שלצדה אינם זזים */
  @media screen{html:not(.prn) .flow:not(.book)>*{zoom:var(--vz,1)}}
  '''
  CSS = dev_scope(CSS)   # פרומפט 93: הגדלה במחשב אינה מפעילה את פריסת הטלפון

  JS=r'''
  const D=DATA;const MNSEG=D.mnseg||{};const $=s=>document.querySelector(s);
  const params=new URLSearchParams(location.hash.slice(1));
  const ME_HASH=location.hash;
  function esc(s){return s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}

  /* מקטע = פרק. מעבר עמוד קיים רק בין מקטעים, ובתוך המקטע הטקסט רץ ברצף. */
  const SEC=[];
  D.pages.forEach((p,i)=>{const L=SEC[SEC.length-1];
    if(!L||L.perek!==p.perek||L.perekName!==p.perekName)SEC.push({perek:p.perek,perekName:p.perekName,from:i,to:i});
    else L.to=i});
  function secOf(pi){for(let i=0;i<SEC.length;i++)if(pi>=SEC[i].from&&pi<=SEC[i].to)return i;return 0}
  /* פרומפט 89 (24.11.2026): דף שלם = עמוד א ועמוד ב, גם כשהדף חוצה פרק (ערכין ז: עמוד א סוף פרק א, עמוד ב תחילת פרק ב).
     dafSec מחזיר את פרק תחילת הדף ומבקש מן הציור הבא חלון שמגיע עד סוף הדף (WFORCE). */
  function dafNum(pi){const p=D.pages[pi];return p?String(p.daf||'').replace(/[.:]$/,''):''}
  function dafEnd(pi){const n=dafNum(pi);let e=pi;while(e+1<D.pages.length&&dafNum(e+1)===n)e++;return e}
  let WFORCE=null,CURB=0;   /* CURB: הפרק האחרון שצויר בתצוגה שאינה רצף-בחלון (טלפון וטאבלט: טור אחד בלי חלון) */
  function dafSec(pi){const a=secOf(pi),b=secOf(dafEnd(pi));WFORCE=b>a?[a,b]:null;return a}
  let cur=0;

  /* כיוון הגלילה בטורים מימין לשמאל אינו זהה בכל הדפדפנים, ולכן הוא נמדד ולא מנוחש */
  let SGN=-1;
  (function(){const t=document.createElement('div');t.style.cssText='position:absolute;top:-999px;width:60px;height:10px;overflow:auto;direction:rtl';
    t.innerHTML='<div style="width:300px;height:4px"></div>';document.body.appendChild(t);t.scrollLeft=2;SGN=t.scrollLeft>0?1:-1;t.remove()})();

  /* scrollIntoView אינו גולל מכולת-טורים, ולכן המיקום מחושב במידות פיזיות:
     מיישרים את קצה האלמנט לקצה הימני של המסגרת. הנוסחה נכונה בשני מוסכמות ה-RTL. */
  /* מחוון הדף בשדה העליון (8.10.2026). הדף נגזר מסמן "דף בצד" האחרון
     שלפני הקטע שנראה בראש התצוגה, ובעריכה - לפני הפסקה שהסמן בה. זה נכון
     גם בטורים (גלילה אופקית) וגם ברצף (גלילת העמוד). אחרי קפיצה יזומה
     (בורר הדפים, תוכן העניינים) הוא שותק רגע כדי לא לבטל אותה. */
  let DAFNAV=0,DAFT=0,NAVP=0;
  function dafTrack(){
    if(Date.now()-DAFNAV<900)return;
    const f=$('#flow'),ds=$('#dafsel');if(!f||!ds||!f.children.length)return;
    let ref=null;
    if(typeof EDIT!=='undefined'&&EDIT){const sl=getSelection();
      if(sl&&sl.anchorNode&&f.contains(sl.anchorNode)){const n=sl.anchorNode.nodeType===1?sl.anchorNode:sl.anchorNode.parentElement;
        ref=n&&n.closest?n.closest('#flow>*'):null}}
    if(!ref){
      /* נקודת הקריאה: שליש מן הגובה הנראה, בטור הימני ביותר (בטורים) או
         באמצע העמוד (ברצף). הדגימה בנקודה אחת קובעת את הקטע שהעין עליו,
         ולא קטע שרק קצהו נראה בפינה. */
      const br=document.querySelector('.bar'),top0=(br?br.getBoundingClientRect().bottom:0)+2,W=innerWidth,H=innerHeight;
      const y=Math.round(top0+(H-top0)*0.33),vert=f.classList.contains('vert');
      const xs=vert?[W/2,W/2-120,W/2+120,W/2-250,W/2+250]:[W-70,W-200,W-330,W-460,W-590,W-720];
      for(const x of xs){
        const el=document.elementFromPoint(Math.max(1,Math.min(W-1,x)),y);
        const r=el&&el.closest?el.closest('#flow>*'):null;
        if(r){ref=r;break}}}
    if(!ref)return;
    let pi=-1;
    for(let r=ref;r;r=r.previousElementSibling){const d=r.querySelector('.dafmark');
      if(d&&/^d\d+$/.test(d.id)){pi=+d.id.slice(1);break}}
    if(pi<0){const sc=SEC[cur];pi=sc?sc.from:0}
    if(!D.pages[pi]||+ds.value===pi)return;
    ds.value=pi;const cd=$('#curdaf');if(cd)cd.textContent=D.pages[pi].label||D.pages[pi].daf;hashDaf(pi)}
  /* רשת המקומות (3.11.2026): הכתובת נושאת גם את הדף שבמסך, ולא רק את הפרק (p=), כדי שרענון,
     שיתוף וקישור מאתר אחר ינחתו על אותו דף. replaceState - בלי רשומה חדשה בהיסטוריה. */
  function hashDaf(pi){try{const d=D.pages[pi]&&D.pages[pi].daf;if(!d||/[?&]?me=/.test(location.hash))return;
    history.replaceState(history.state,'',location.pathname+location.search+'#p='+cur+'&daf='+encodeURIComponent(d))}catch(e){}}
  /* קישור לדף אחר באותה מסכת, כשהדף כבר פתוח (הכתובת משתנה בלי טעינה) */
  addEventListener('hashchange',()=>{const hp=new URLSearchParams(location.hash.slice(1)),d=hp.get('daf');
    /* "חזור" לרשומה שיש בה רק פרק (p=, הכניסה הראשונה או בחירת פרק): לראש הפרק */
    let pi;if(d)pi=dafIdx(d);else{const pp=hp.get('p');if(pp===null||!/^\d+$/.test(pp)||!SEC[+pp])return;pi=SEC[+pp].from}
    if(pi<0||+$('#dafsel').value===pi)return;
    toDaf(pi,-1)});   /* "חזור": בלי רשומה חדשה (30.11.2026) */
  /* החוקר 29.11.2026: קישור לדף שאין בו יחידה משלו (למשל בבא בתרא כ., שהקיצור מדלג עליו) נוחת על הדף הקרוב שאחריו,
     ולא בראש המסכת. התאמה מדויקת קודמת; "כ" בלי נקודה = עמוד א. */
  function dafVal(s){const g={'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,'ל':30,'מ':40,'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400};
    let n=0;String(s||'').replace(/[א-ת]/g,c=>{n+=g[c]||0});return n?n*2+(/:/.test(s)?1:0):0}
  function dafIdx(d){if(!d)return -1;let i=D.pages.findIndex(p=>p.daf===d);if(i>=0)return i;
    const v=dafVal(d);if(!v)return -1;i=D.pages.findIndex(p=>dafVal(p.daf)>=v);return i>=0?i:D.pages.length-1}
  function dafSoon(){clearTimeout(DAFT);DAFT=setTimeout(dafTrack,100)}
  (function(){const f=$('#flow');if(f)f.addEventListener('scroll',dafSoon,{passive:true});
    addEventListener('scroll',dafSoon,{passive:true});addEventListener('resize',dafSoon);
    document.addEventListener('selectionchange',()=>{if(typeof EDIT!=='undefined'&&EDIT)dafSoon()});
    if(f&&window.MutationObserver)new MutationObserver(dafSoon).observe(f,{childList:true})})();
  function toEl(e,top){const f=$('#flow');
    if(LZ&&e.closest&&e.closest('.row.lz'))revealTail();   /* היעד בזנב שטרם נפרס: מכאן אי אפשר למדוד מיקום */
    /* מעבר לדף (top): ראש הדף בראש המסך, ולא באמצעו (פרומפט 28 - הנחיתה מן הווטסאפ "בראש הדף") */
    /* טלפון וטאבלט: הזרימה כבר רצף אנכי (columnWidth auto), ו-scrollLeft אינו מזיז דבר - הנחיתה כמו בטור אחד */
    if(f.classList.contains('vert')||getComputedStyle(f).columnWidth==='auto'){e.scrollIntoView({block:top?'start':'center'});
      /* בזמן הטעינה שורות ומפרשים מעל היעד עוד מתמלאים ומזיזים אותו: מיישרים שוב כל עוד הלומד לא גלל בעצמו */
      if(top){const t0=Date.now();if(!window.__uin){window.__uin=1;['wheel','touchmove','keydown','pointerdown'].forEach(ev=>f.addEventListener(ev,()=>{window.__ut=Date.now()},{passive:true}))}
        [250,700,1500,3000].forEach(ms=>setTimeout(()=>{if((window.__ut||0)>t0||!e.isConnected)return;
          const d=e.getBoundingClientRect().top-f.getBoundingClientRect().top;if(Math.abs(d)>3)e.scrollIntoView({block:'start'})},ms))}
      return}
    f.scrollLeft += e.getBoundingClientRect().right - f.getBoundingClientRect().right;}
  /* ---- איחוי שורה יתומה ----
     מילה בודדת שגלשה לשורה משלה נמשכת אל השורה שמעליה בדחיסה עדינה:
     קודם מצטמצם הרווח בין המילים, ורק אם לא די בכך מצטמצם גם הרווח בין
     האותיות. הסולם עוצר בערך הראשון שמצליח, ואם אף אחד לא הצליח הפסקה
     נשארת כשהיתה - כדי שהדחיסה לא תהיה ניכרת לעין.

     המדידה אינה נעשית על הדף עצמו: פריסה מחדש של מכולת-הטורים עולה
     מילישניות רבות לכל מדידה, ומאות פסקאות היו מקפיאות את הדף לשניות.
     לכן נבנה "סרגל" - עותק מבודד ברוחב זהה, מחוץ למסך - וכל הניסיונות
     נעשים בו. אל הדף עצמו נכתב רק הערך שנבחר. */
  /* הסולם נשען קודם כל על הרווח שבין האותיות ולא על זה שבין המילים:
     צמצום של מאית em באות אינו נראה כלל, ועל פני ארבעים אותיות הוא חוסך
     כשלוש אותיות שלמות - ואילו צמצום הרווח שבין המילים ניכר מיד, והמילים
     נראות נדבקות. לכן הרווח בין המילים מצטמצם לכל היותר בארבע מאיות. */
  const STEPS=[[0,-0.006],[-0.010,-0.010],[-0.020,-0.014],[-0.030,-0.018],[-0.040,-0.022]];
  /* ג-ג: כיווץ הריווח (דחיסה עדינה) הוא שריד מהעבר, והתצוגה מציגה בגודל ובריווח מלאים. הוא כבוי כברירת מחדל, ומפתח חדש מבטל את ההעדפה הישנה. */
  /* פרומפט 28: איחוי שורות הוא כלי מנהל בעורך בלבד. במכשיר שאינו של מנהל הוא כבוי תמיד (גם אם הודלק בעבר) */
  let SQ=localStorage.getItem('lg-sq2')==='1'&&localStorage.getItem('lg-admin')==='1', GEN=0, GAUGE=null, GP=null, GM=null;
  function gauge(){
    if(GAUGE)return;
    GAUGE=document.createElement('div');
    GAUGE.className='flow';
    /* הסרגל יושב ב-fixed ובלא נראוּת: כך הוא נמדד אך אינו נצבע, ואינו מותח
       את רוחב המסמך. הצבתו ב-left:-99999px מתחה אותו למאה אלף פיקסלים. */
    GAUGE.style.cssText='position:fixed;left:0;top:0;visibility:hidden;pointer-events:none;'+
      'height:auto;overflow:hidden;column-count:1;column-width:auto;column-rule:0;'+
      'padding:0;contain:layout style;z-index:-1;';
    GAUGE.innerHTML='<div class="row"><div class="rail"></div><div class="main"><p></p></div></div>';
    document.body.appendChild(GAUGE);
    GP=GAUGE.querySelector('p');GM=GAUGE.querySelector('.main');
  }
  function lastLineIsLone(p){
    /* משווים את הגובה של המילה האחרונה לזה של המילה שלפניה. אם הן בשורות
       שונות - השורה האחרונה נושאת מילה אחת. */
    const w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);
    const nodes=[];let nd;while(nd=w.nextNode())if(nd.nodeValue.trim())nodes.push(nd);
    if(!nodes.length)return false;
    const full=nodes.map(x=>x.nodeValue).join('');
    const m=[...full.matchAll(/\S+/g)];
    if(m.length<3)return false;
    const r=document.createRange();
    function topAt(i){let off=m[i].index;
      for(const x of nodes){const L=x.nodeValue.length;
        if(off<L){r.setStart(x,off);r.setEnd(x,Math.min(off+1,L));
          const b=r.getBoundingClientRect();return b.height?b.top:null}
        off-=L}
      return null}
    const a=topAt(m.length-1),b=topAt(m.length-2);
    return a!==null&&b!==null&&Math.abs(a-b)>2;
  }
  /* (26.10.2026) המדידה נעשית בסרגל בלבד, והכתיבה אל הדף - פעם אחת, בסוף
     הריצה. בעבר נכתב הסגנון אל הפסקה שבזרם בין מדידה למדידה, וכל מדידה
     שאחריה כפתה פריסה של כל המסכת: כ-0.8 שניות לפסקה בבכורות, עשרות דקות
     של קיפאון. התוצאה של כל פסקה נשמרת במכשיר לפי טביעת התוכן, הסגנון
     והרוחב, ולכן בכניסה הבאה אין מדידה כלל, ואחרי עריכה נמדדת רק הפסקה
     שנערכה. */
  const SQKEY='lg-sqc-'+SLUG;let SQC=null,SQCT=null;
  function sqCache(){if(!SQC){try{SQC=JSON.parse(localStorage.getItem(SQKEY)||'{}')}catch(e){SQC={}}}return SQC}
  function sqCacheSave(){clearTimeout(SQCT);SQCT=setTimeout(()=>{try{
    const k=Object.keys(SQC);if(k.length>9000){const o={};k.slice(-6000).forEach(x=>o[x]=SQC[x]);SQC=o}
    localStorage.setItem(SQKEY,JSON.stringify(SQC))}catch(e){}},1500)}
  function sqHash(s){let h=0x811c9dc5;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return (h>>>0).toString(36)+s.length.toString(36)}
  const sqIdle=window.requestIdleCallback?(fn=>requestIdleCallback(fn,{timeout:400})):(fn=>setTimeout(fn,16));
  /* רוחב וגודל הגופן של פסקה מסוג נתון (לפי מחלקות היחידה והפסקה), בסרגל */
  function sqW(p,WM){const k=p.parentElement.className+'|'+p.className;let w=WM.get(k);
    if(w===undefined){GM.className=p.parentElement.className;GP.className=p.className;GP.innerHTML='';
      w=GP.offsetWidth+'/'+getComputedStyle(GP).fontSize;WM.set(k,w)}
    return w}
  /* פרומפט 95: המדידה על הרוחב הבסיסי של המעוין, בלי המרווח החכם (dmPlain מסיר את משתני dmFit) */
  function sqKey(p,WM){return sqHash(sqW(p,WM)+'|'+p.parentElement.className+'|'+p.className+'|'+(window.dmPlain?dmPlain(p):p.innerHTML))}
  /* מדידה של פסקה אחת בסרגל: מספר השלב בסולם שמאחה אותה, או -1 */
  function sqMeasure(p){
    GM.className=p.parentElement.className;   /* mishna וכדומה משנים גופן */
    GP.className=p.className;
    GP.style.wordSpacing='';GP.style.letterSpacing='';
    GP.innerHTML=window.dmPlain?dmPlain(p):p.innerHTML;
    const h0=GP.offsetHeight;
    if(!lastLineIsLone(GP))return -1;
    for(let j=0;j<STEPS.length;j++){const [ws,ls]=STEPS[j];
      GP.style.wordSpacing=ws?ws+'em':'';GP.style.letterSpacing=ls?ls+'em':'';
      if(GP.offsetHeight<h0)return j}
    return -1}
  /* כתיבה אל הפסקה שבדף: רק כשהערך משתנה */
  function sqWrite(p,j){
    const st=j>-1?STEPS[j]:[0,0],W=st[0]?st[0]+'em':'',L=st[1]?st[1]+'em':'';
    if(p.style.wordSpacing!==W)p.style.wordSpacing=W;
    if(p.style.letterSpacing!==L)p.style.letterSpacing=L;
    if(p.__dmw)dmQueue(p);   /* פרומפט 95: האיחוי שינה את הריווח - המעוין נמדד מחדש */
    if(j>-1){if(p.dataset.sq!=='1')p.dataset.sq='1'}else if(p.dataset.sq)delete p.dataset.sq}
  /* רוחב וגופן לכל סוג פסקה: נמדדים פעם אחת לריצה (משתנים רק בשינוי גודל או גופן, ואז הריצה מתחילה מחדש) */
  let SQWM=new Map();
  function sqPass(ps,g,done){
    const C=sqCache(),WM=SQWM,res=new Array(ps.length);let i=0,meas=0;
    function chunk(dl){
      if(g!==GEN)return;                     /* הדף נבנה מחדש - הריצה בטלה */
      gauge();
      const t0=performance.now();
      while(i<ps.length&&(dl&&dl.timeRemaining&&!dl.didTimeout?dl.timeRemaining()>1:performance.now()-t0<8)){
        const p=ps[i];
        if(!p.isConnected){res[i++]=null;continue}
        const k=sqKey(p,WM);let j=C[k];
        if(j===undefined){j=sqMeasure(p);C[k]=j;meas++}
        res[i++]=j}
      if(i<ps.length){const b=$('#fbtn');if(b)b.title='מאחה... '+i+'/'+ps.length;sqIdle(chunk);return}
      requestAnimationFrame(()=>{if(g!==GEN)return;
        let fixed=0;
        for(let x=0;x<ps.length;x++){if(res[x]===null||!ps[x].isConnected)continue;sqWrite(ps[x],res[x]);if(res[x]>-1)fixed++}
        if(meas)sqCacheSave();
        done(fixed,meas)})}
    sqIdle(chunk)}
  function sqFonts(fn){(document.fonts&&document.fonts.ready?document.fonts.ready:Promise.resolve()).then(fn,fn)}
  function sqRows(ps){const s=new Set();for(const p of ps){const r=p.closest('.row');if(r)s.add(r)}return [...s]}
  /* הריצה על הפרק: מה שכבר במטמון נכתב בבת אחת (כתיבה אחת, פריסה אחת). פסקה שאינה במטמון
     נמדדת רק כשהיא מתקרבת למסך (IntersectionObserver) - לעולם לא מעבר מדידה על כל המסכת. */
  let SQIO=null,SQHOLD=[];
  /* הסקירה נסגרה: מה שהמתין נמדד עכשיו */
  window.sqResume=function(){if(!SQHOLD.length||!SQ)return;const v=SQHOLD.filter(p=>p.isConnected);SQHOLD=[];if(v.length)sqPass(v,GEN,(fixed)=>{if(fixed)fitAnchors(sqRows(v.filter(p=>p.dataset.sq==='1')))})};
  /* פרומפט 95 (25.11.2026): המרווח החכם של המעוין שבתוך השורה (dmFit, tools/dm_fit.js) - רק בפסקאות שקרובות למסך,
     ובכל פעם שהאיחוי משנה פסקה, או שהרוחב או הגופנים משתנים. לא במצב עריכה (שם אין מעוין) */
  let DMIO=null,DMT=0,DMW0=0;const DMQ=new Set();
  function dmQueue(p){DMQ.add(p);if(!DMT)DMT=requestAnimationFrame(()=>{DMT=0;const a=[...DMQ].filter(x=>x.isConnected);DMQ.clear();
    if(a.length&&window.dmFit&&!EDIT)try{dmFit(a)}catch(e){}})}
  function dmWatch(){
    if(DMIO){DMIO.disconnect();DMIO=null}
    const f=$('#flow');if(!f||EDIT||!window.IntersectionObserver||!window.dmFit)return;
    DMIO=new IntersectionObserver(es=>{for(const e of es)if(e.isIntersecting)dmQueue(e.target)},{rootMargin:'900px 0px'});
    f.querySelectorAll('.main p .bkx.dm').forEach(s=>{const p=s.closest('p');if(p){p.__dmw=1;DMIO.observe(p)}})}
  document.addEventListener('DOMContentLoaded',()=>{const f=$('#flow');if(!f)return;
    if(window.ResizeObserver)new ResizeObserver(()=>{const w=f.clientWidth;if(Math.abs(w-DMW0)<1)return;DMW0=w;dmWatch()}).observe(f);
    if(document.fonts&&document.fonts.ready)document.fonts.ready.then(dmWatch)});
  function squeezeRun(){
    const g=++GEN;
    if(SQIO){SQIO.disconnect();SQIO=null}
    if(!SQ)return;
    sqFonts(()=>{
      if(g!==GEN)return;
      const ps=[...$('#flow').querySelectorAll('.main p')].filter(p=>p.textContent.trim().length>30);
      SQWM=new Map();
      const C=sqCache(),WM=SQWM,hits=[],miss=[];let i=0;
      function scan(dl){
        if(g!==GEN)return;
        gauge();
        const t0=performance.now();
        while(i<ps.length&&(dl&&dl.timeRemaining&&!dl.didTimeout?dl.timeRemaining()>1:performance.now()-t0<8)){
          const p=ps[i++];if(!p.isConnected)continue;
          const j=C[sqKey(p,WM)];
          if(j===undefined)miss.push(p);else hits.push([p,j])}
        if(i<ps.length){sqIdle(scan);return}
        requestAnimationFrame(()=>{
          if(g!==GEN)return;
          const ch=[];
          for(const [p,j] of hits){if(!p.isConnected)continue;const was=p.dataset.sq==='1'||!!p.style.letterSpacing;sqWrite(p,j);if(j>-1||was)ch.push(p)}
          /* האיחוי מקצר פסקאות, ולכן יחידה שהיו לה שתי שורות יכולה להיות
             בת שורה אחת. החלון נפרש לשתי שורות רק כשיש לטקסט שתיים, ולכן
             ההתאמה נעשית כאן שוב - אחרת נפערה שורה לבנה ליד החלון. */
          if(ch.length)fitAnchors(sqRows(ch));
          const btn=$('#fbtn');if(btn){btn.classList.toggle('on',SQ);btn.title=hits.filter(x=>x[1]>-1).length+' שורות אוחו מתוך '+ps.length+(miss.length?' (עוד '+miss.length+' יאוחו כשיגיעו למסך)':'')}
          sqWatch(miss,g)})}
      sqIdle(scan)})}
  function sqWatch(miss,g){
    if(!miss.length||!window.IntersectionObserver)return;
    const fl=$('#flow');
    /* בזמן סקירה (bk-on) המדידה ממתינה: כל קבל משנה את הדף, והמדידה אחריו כופה פריסה של כל הזרם.
       הפסקאות שהגיעו למסך בינתיים נמדדות כשהסקירה נסגרת */
    const run=vis=>sqPass(vis,g,(fixed)=>{if(fixed)fitAnchors(sqRows(vis.filter(p=>p.dataset.sq==='1')))});
    SQIO=new IntersectionObserver(es=>{
      if(g!==GEN){if(SQIO)SQIO.disconnect();return}
      const vis=es.filter(e=>e.isIntersecting).map(e=>e.target);
      if(!vis.length)return;
      vis.forEach(p=>SQIO&&SQIO.unobserve(p));
      if(document.body.classList.contains('bk-on')){SQHOLD.push(...vis);return}
      run(vis)},
      {root:fl,rootMargin:'900px'});
    miss.forEach(p=>SQIO.observe(p))}
  /* איחוי שורות מקומי: רק בפסקאות של השורות שנערכו, ובזמן מנוחה של
     הדפדפן. לא מבטל ריצה כללית ואינו נוגע בשאר הפרק. */
  function squeezeRows(rows){
    if(!SQ||!rows||!rows.length)return;
    const ps=[];
    for(const r of rows)for(const p of r.querySelectorAll('.main p'))if(p.textContent.trim().length>30)ps.push(p);
    if(!ps.length)return;
    sqFonts(()=>sqPass(ps,GEN,()=>{}))}
  function squeeze(){SQ=!SQ;localStorage.setItem('lg-sq2',SQ?'1':'0');
    GEN++;if(SQIO){SQIO.disconnect();SQIO=null}
    $('#flow').querySelectorAll('.main p').forEach(p=>{p.style.wordSpacing='';p.style.letterSpacing=''});
    if(!SQ){$('#fbtn').classList.remove('on');$('#fbtn').title='האיחוי כבוי'}else squeezeRun()}
  /* ---- ב1: רוחב נתיב הדף, והתאמת החלון לנתיב שלו ----
     רוחב נתיב ציון הדף אינו מספר שנבחר: הוא נמדד מציון הדף הרחב ביותר
     במסכת, בגופן שבפועל, ונמדד מחדש אחרי שהגופנים נטענו. */
  /* גובה שורת הגוף בפיקסלים. --lhpx כתוב ביחידות שונות במצבים שונים
     (calc בזרימה ובספר, 11pt בהדפסה), ו-parseFloat על "11pt" נתן 11 -
     כלומר ספירת שורות מוגזמת בשליש בהדפסה, וממנה כותרות יתומות
     ורצועות שלא נפרשו. נמדד. */
  function lhOf(el){
    const v=(getComputedStyle(el).getPropertyValue('--lhpx')||'').trim();
    if(/^-?[\d.]+px$/.test(v))return parseFloat(v);
    if(/^-?[\d.]+pt$/.test(v))return parseFloat(v)*96/72;
    const lh=parseFloat(getComputedStyle(el).lineHeight);
    if(lh&&!isNaN(lh))return lh;
    const fs=parseFloat(getComputedStyle(el).fontSize)||18;
    return fs*1.06}
  let DAFW=0;
  function setDafW(){
    const fs=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--fs'))||18;
    const cv=document.createElement('canvas'),cx=cv.getContext('2d');
    cx.font='900 '+(1.197*fs)+"px 'Vilna',serif";
    /* תווית טווח ("יד:-טו.") אינה קובעת את רוחב נתיב הדף של כל המסכת;
       היא מקבלת רוחב לשורה שלה בלבד (fitAnchors). */
    let w=0;for(const p of D.pages){const x=cx.measureText(p.daf||'').width;if(x>w)w=x}
    DAFW=Math.max(w+2,fs*1.1);
    document.documentElement.style.setProperty('--dafw',(DAFW/fs).toFixed(3)+'em');
  }
  function dafWidth(txt){
    const fs=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--fs'))||18;
    const cv=document.createElement('canvas'),cx=cv.getContext('2d');
    cx.font='900 '+(1.197*fs)+"px 'Vilna',serif";
    return cx.measureText(txt||'').width+2;
  }
  /* חלון שאינו נכנס לנתיב הפנימי מטופל בסדר שנקבע: קודם מצטמצם נתיב הדף
     של אותה יחידה בלבד; אחר כך - ורק אם לטקסט שתי שורות לפחות - מותר לו
     לשורה שנייה; ואם גם זה לא, הוא מוקטן. לעולם אינו נחתך ואין ellipsis.
     הקריאות והכתיבות מופרדות, כדי שלא תהיה פריסה מחדש לכל יחידה. */
  const ASCALE=[1,.88,.8,.72];
  /* פרומפט 60 א: גבול ההקטנה של כותרת צד קצרה (עד שלוש מילים) לפני שבירה לשתי שורות. אותו ערך במנוע ההדפסה */
  const LBL1=.62;
  function lblWords(a){return (a.textContent||'').trim().split(/\s+/).filter(Boolean).length}
  /* חתימת מצב ההתאמה (גופנים שנטענו, רוחב, גודל): ההתאמה החוזרת שאחרי
     הגופנים מדלגת כשלא השתנתה. שלושה טריגרים הריצו התאמה מלאה כל אחד
     (1.5-2 שניות בטלפון איטי) גם כשדבר לא השתנה (11.10.2026). */
  let FITSIG='';
  function fitSig(){let n=0;try{if(document.fonts)document.fonts.forEach(f=>{if(f.status==='loaded'&&f.family.indexOf('LG')<0)n++})}catch(e){}
    return n+':'+innerWidth+':'+(document.documentElement.style.getPropertyValue('--fs')||'')}
  function trackW(rail){
    const g=getComputedStyle(rail).gridTemplateColumns.split(' ');
    return parseFloat(g[rail.classList.contains('hw')&&rail.querySelector('.dafmark')?1:0])||0;
  }
  /* ההתאמה נעשית על מכולת-טורים, ופריסה מחדש שלה כולה עולה כ-0.2 שנייה במחשב
     ופי ארבע בטלפון. לכן כל הקריאות נעשות על פריסה נקייה לפני כל כתיבה,
     והתוצאות שהיו נקראות מפריסה חדשה מחושבות (נתיב הדף המצטמצם מרחיב את
     נתיב הטקסט בדיוק בהפרש), והמדידה היחידה שנשארת - גובה חלון שנפרש - נעשית
     על עותק של השורה בלבד, מחוץ למכולה (11.10.2026). */
  let SBX=null;
  function sbx(){
    if(SBX&&SBX.isConnected)return SBX;
    const d=document.createElement('div');d.className='flow';d.setAttribute('aria-hidden','true');
    d.style.cssText='position:fixed;left:-99999px;top:0;width:3000px;height:auto;overflow:visible;padding:0;margin:0;'+
      'column-width:auto;column-count:1;column-rule:0;visibility:hidden;pointer-events:none';
    document.body.appendChild(d);return SBX=d}
  function fitAnchors(only){
    const f=$('#flow');if(!f)return;
    if(!only)FITSIG=fitSig();
    /* זנב הפרק שטרם נפרס אינו נמדד: אין לו פריסה. הוא מותאם כשהוא נפרס (revealTail) */
    if(!only&&LZ)only=[...f.querySelectorAll('.row:not(.lz)')];
    /* only: רשימת שורות בלבד (אחרי עריכה מקומית); בלעדיה - כל הפרק */
    const rowsList=only?[...only]:[...f.querySelectorAll('.row')];
    const items=[];let dirty=false;
    for(const r of rowsList){
      const a=r.querySelector(':scope > .rail > .win');
      if(!a||!a.textContent.trim())continue;
      const rail=a.parentElement,rng=!!r.querySelector('.dafmark.rng');
      items.push({r,a,rail,rng});
      if(a.classList.contains('w2')||a.style.fontSize||rail.classList.contains('dup')||(!rng&&r.style.getPropertyValue('--dafw')))dirty=true;
    }
    /* ב1: תווית טווח רחבה מנתיב הדף - הנתיב מורחב לשורה שלה בלבד */
    const rngW=[];
    for(const r0 of rowsList)for(const d of r0.querySelectorAll('.dafmark.rng')){
      const r=d.closest('.row');if(!r)continue;
      rngW.push([r,Math.max(dafWidth(d.textContent.trim())*0.74,DAFW)])}
    const wRng=()=>{for(const [r,w] of rngW)r.style.setProperty('--dafw',w.toFixed(1)+'px')};
    const wReset=()=>{for(const o of items){
      o.a.classList.remove('w2');o.a.style.fontSize='';o.rail.classList.remove('dup');
      if(!o.rng)o.r.style.removeProperty('--dafw')}};
    /* שורות שכבר הותאמו נאפסות ורק אז נמדדות; בטעינה ראשונה אין מה לאפס,
       וכל הקריאות באות לפני כל כתיבה */
    if(dirty){wRng();wReset()}
    if(!items.length){if(!dirty)wRng();return}
    const lhpx=lhOf(f);
    const rngSet=new Map(rngW);
    /* קריאה. אין כאן אף כתיבה בין קריאה לקריאה: הערימות שנפרשות
       לשורה אחת נאספות, ונכתבות יחד אחרי כל הקריאות. */
    const stk=[];
    for(const o of items){
      o.aw=o.a.getBoundingClientRect().width;
      o.tw=trackW(o.rail);
      /* נתיב הדף הרחב של תווית טווח (נכתב אחרי הקריאות) מצמצם את נתיב הטקסט בהפרש */
      if(!dirty&&rngSet.has(o.r))o.tw-=(rngSet.get(o.r)-DAFW);
      o.rw=o.r.getBoundingClientRect().width;
      const m=o.r.querySelector(':scope > .main');
      /* מספר שורות הטקסט נמדד על השורות עצמן ולא על גובה האלמנט: מרווח
         שנגזר מוורד יושב בתוך .main, ופסקה בת שורה אחת עם חצי שורת
         מרווח נראתה כשתי שורות - והחלון הורשה להיפרש על שתיים. */
      let ln=1;
      if(m){const rg=document.createRange();rg.selectNodeContents(m);
        const rs=[...rg.getClientRects()].filter(x=>x.height>0.5);
        if(rs.length){const t=Math.min(...rs.map(x=>x.top)),bt=Math.max(...rs.map(x=>x.bottom));
          ln=Math.max(1,Math.round((bt-t)/lhpx))}}
      o.lines=ln;
      o.dm=o.r.querySelector('.dafmark');
      o.hw=o.rail.classList.contains('hw');
      if(o.hw&&o.dm){const cs=getComputedStyle(o.rail);
        o.full=o.rail.clientWidth-(parseFloat(cs.paddingLeft)||0)-(parseFloat(cs.paddingRight)||0)}
      /* ב2: ערימת חלונות גבוהה מן הטקסט שלה - נפרשת לשורה אחת, עם מפריד,
         כדי שהמסילה לא תגבה על היחידה. */
      if(o.a.classList.contains('stk')){
        const an=o.a.querySelector('.anchor');
        const n=an?an.querySelectorAll('br').length+1:1;
        if(n>ln&&an)stk.push([o,an])
      }
    }
    /* כל הכתיבות לדף נאספות ומתבצעות בסוף, אחרי מדידת החלונות המורחבים:
       כתיבה לפני קריאה כופה פריסה מחדש של מכולת-הטורים כולה בכל קריאה
       (כ-0.7 שנייה בטלפון איטי), והמדידה בסביבת הניסוי אינה מבודדת ממנה
       (11.10.2026). המדידה רצה על עותקים קלים ועל המצב המחושב בלבד. */
    const ops=[];
    if(!dirty)ops.push(wRng);
    const commit=()=>{for(const fn of ops)fn()};
    if(stk.length){
      commit();ops.length=0;                 /* הרחבת ערימה נמדדת מן הדף עצמו: נדירה */
      /* פרומפט 102 (29.11.2026): הפריסה לשורה אחת היא מראה בלבד. עד כאן הוחלף <br> בנקודה בתוך הטקסט, העורך קרא
         את הנקודות ככותרת ושמר אותן, והקיפול הכניס לוורד "איבעיא · איבעיא" (כדור מתגלגל). עכשיו ה-<br> נשאר בנתונים
         ומוסתר, והנקודה היא קישוט (sksep) שהעורך מסיר (edClone). */
      for(const [o,an] of stk){an.querySelectorAll('br').forEach(b=>{if(b.classList.contains('skb'))return;b.classList.add('skb');
        const sp=document.createElement('span');sp.className='sksep';sp.setAttribute('contenteditable','false');sp.setAttribute('aria-hidden','true');b.after(sp)});
        o.a.classList.remove('stk')}
      for(const [o] of stk)o.aw=o.a.getBoundingClientRect().width
    }
    /* צמצום נתיב הדף ליחידה שצריכה זאת. הנתיב המצטמצם מרחיב
       את נתיב הטקסט בדיוק בהפרש הרוחב, ולכן אין צורך בקריאה חוזרת. */
    const still=[];
    for(const o of items){
      if(o.aw<=o.tw+.5)continue;
      if(o.dm&&!o.dm.classList.contains('rng')){const w=dafWidth(o.dm.textContent.trim());
        if(w<DAFW-.5){o.dafw=w.toFixed(1)+'px';ops.push(()=>o.r.style.setProperty('--dafw',o.dafw));o.tw+=DAFW-w;still.push(o);continue}}
      still.push(o);
    }
    if(!still.length){commit();return}
    const wrapped=[];
    for(const o of still){
      if(o.aw<=o.tw+.5)continue;
      /* כותרת הצד לא תיפגע: אם היא נכנסת במסילה כולה, ציון הדף מועלה מעט ויוצא מן הצפיפות */
      /* בהדפסת PDF (14.10.2026) ציון הדף המועלה (dup) נחבט בכותרת הצד של השורה שמעליו: שם הוא מוקטן/נפרש במקום */
      if(o.hw&&o.dm&&!window.__PRN_ON){
        if(o.aw<=o.full+.5){ops.push(()=>o.rail.classList.add('dup'));continue}}
      /* פרומפט 60 א (17.11.2026): כותרת צד קצרה (עד שלוש מילים, כמו "מתקיף רנב"י:") לעולם אינה נשברת לשתי שורות
         כשהקטנה מתונה (עד LBL1) מכניסה אותה בשורה אחת. רק כותרת ארוכה, או קצרה שגם בהקטנה אינה נכנסת - שתי שורות */
      const need=o.tw/o.aw,short=lblWords(o.a)<=3;
      if(o.lines>=2&&!o.a.classList.contains('stk')&&!(short&&need>=LBL1)){o.w2=true;ops.push(()=>o.a.classList.add('w2'));wrapped.push(o);continue}
      let sc=ASCALE[ASCALE.length-1];
      for(const c of ASCALE)if(c<=need){sc=c;break}
      if(short&&need<sc&&need>=LBL1)sc=Math.floor(need*100)/100;
      ops.push(()=>{o.a.style.fontSize=sc.toFixed(3)+'em'});
    }
    if(!wrapped.length){commit();return}
    /* חלון שנפרש נשאר בגבול שתי שורות, ולעולם אינו עולה על מספר שורות
       הטקסט: אחרת הוא בעצמו פוער את השורה הלבנה שבאנו למנוע. הוא מוקטן
       עד שהוא נכנס, ולעולם אינו נחתך. ההקטנה נעשית בסבבים לכל החלונות יחד,
       על עותקי השורות בלבד (פריסה של שורה, לא של הפרק). */
    const inplace=BOOK||PRINTING||f.classList.contains('book')||wrapped.length>60;
    if(inplace){
      commit();
      let act=wrapped.map(o=>({o,el:o.a,cap:Math.min(2,o.lines)*lhpx+1,sc:1}));
      while(act.length){
        const over=act.filter(x=>x.el.getBoundingClientRect().height>x.cap&&x.sc>0.62);
        if(!over.length)break;
        for(const x of over){x.sc-=0.07;x.el.style.fontSize=x.sc.toFixed(3)+'em'}
        act=over;
      }
      return}
    const box=sbx();
    /* עותק קל של השורה: מעטפת השורה (מחלקות וסגנון) והמסילה בלבד, בלי טקסט הגוף.
       גובה החלון תלוי ברוחב המסילה ובגופן בלבד. הכתיבות הממתינות (נתיב הדף
       המצטמצם, המחלקה w2) מוחלות על העותק בלבד. */
    let act=wrapped.map(o=>{
      const c=o.r.cloneNode(false);
      c.removeAttribute('id');
      const rc=o.rail.cloneNode(true);
      rc.querySelectorAll('[id]').forEach(e=>e.removeAttribute('id'));
      c.appendChild(rc);
      c.style.width=o.rw+'px';c.style.margin='0';
      if(o.dafw!==undefined)c.style.setProperty('--dafw',o.dafw);
      else if(!dirty&&rngSet.has(o.r))c.style.setProperty('--dafw',rngSet.get(o.r).toFixed(1)+'px');
      const el=rc.querySelector(':scope > .win');
      if(o.w2)el.classList.add('w2');
      box.appendChild(c);
      return {o,el,cap:Math.min(2,o.lines)*lhpx+1,sc:1}});
    const fin=[];
    while(act.length){
      const over=act.filter(x=>x.el.getBoundingClientRect().height>x.cap&&x.sc>0.62);
      if(!over.length)break;
      for(const x of over){x.sc-=0.07;x.el.style.fontSize=x.sc.toFixed(3)+'em';x.o._sc=x.sc}
      act=over;
    }
    box.textContent='';
    commit();
    for(const o of wrapped)if(o._sc!==undefined){o.a.style.fontSize=o._sc.toFixed(3)+'em';delete o._sc}
  }
  /* התאמה מושהית לטעינת הפרק (11.10.2026): הפרק מצויר וטקסטו נראה תחילה,
     וההתאמה רצה אחרי הציור הראשון ואחרי טעינת הגופנים - פעם אחת, במקום
     פעם לפני הגופנים ופעם אחריהם. עד אז החלונות שבצד מוסתרים (fitting). */
  let FITW=0,JEL=null,JPOS=null;
  /* זנב הפרק (11.10.2026): הפריסה של מכולת-טורים אינה מצטברת אלא נעשית כולה
     מחדש בכל שינוי (כ-0.6 שנייה בפרק גדול בטלפון איטי). לכן רק ראש הפרק
     נפרס בציור הראשון, ויתר השורות נושאות lz (display:none:
     הן בדף, אבל בלי פריסה). הזנב נפרס מיד אחרי הציור הראשון. */
  const HEADN=40;
  let LZ=false,LZW=0;
  function revealTail(){
    const f=$('#flow');LZW=0;
    if(!f){LZ=false;return}
    const rows=[...f.querySelectorAll('.row.lz')];
    LZ=false;
    if(!rows.length)return;
    for(const r of rows)r.classList.remove('lz');
    try{if(!(BOOK||PRINTING))fitAnchors(rows)}catch(e){}
    /* הפריסה משנה גבהים: מי שקפץ למקום נשאר עליו */
    try{if(JEL&&JEL.isConnected&&JPOS){const g2=$('#flow');
      if(Math.abs(g2.scrollLeft-JPOS[0])<3&&Math.abs(g2.scrollTop-JPOS[1])<3){toEl(JEL);JPOS=[g2.scrollLeft,g2.scrollTop]}}}catch(e){}
  }
  function revealSoon(ms){
    if(!LZ||LZW)return;
    LZW=1;
    /* אחרי שהציור הראשון באמת הוצג: שתי מסגרות, ואז משימה חדשה */
    requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(()=>{if(LZW)revealTail()},ms||0)))}
  /* מקש נלחץ לפני שהזנב נפרס: הוא נפרס מיד, כי המטפלים שאחריו קוראים מיקומים.
     גלגלת ומגע גוללים בלי תלות בו, ולכן הוא נפרס מיד אחריהם. */
  addEventListener('keydown',()=>{if(LZ)revealTail()},{passive:true,capture:true});
  ['wheel','touchstart','pointerdown'].forEach(n=>addEventListener(n,()=>{if(LZ)revealSoon(0)},{passive:true,capture:true}));
  function fitSoon(){
    if(FITW)return;
    const f=$('#flow');if(!f)return;
    f.classList.add('fitting');FITW=1;
    const run=()=>{
      if(!FITW)return;FITW=0;
      try{setDafW();fitAnchors()}catch(e){}
      const g=$('#flow');if(g)g.classList.remove('fitting');
      if(LZ)revealSoon(0);
      /* ההתאמה משנה גבהים: מי שקפץ למקום נשאר עליו */
      try{if(JEL&&JEL.isConnected&&JPOS){const g2=$('#flow');
        if(Math.abs(g2.scrollLeft-JPOS[0])<3&&Math.abs(g2.scrollTop-JPOS[1])<3){toEl(JEL);JPOS=[g2.scrollLeft,g2.scrollTop]}}}catch(e){}
    };
    /* ממתינים לגופני הטקסט עצמם (לא לגופני הממשק): מדידה לפני שנטענו נותנת
       מספרים שגויים ודורשת מעבר שני על כל הפרק */
    requestAnimationFrame(()=>setTimeout(()=>{
      if(document.fonts&&document.fonts.load){
        const fp=['400 1em Frank','700 1em Frank','400 1em Vilna','500 1em Vilna','700 1em Vilna','900 1em Vilna'];
        Promise.race([Promise.all(fp.map(x=>document.fonts.load(x,'א').catch(()=>0))),
                      new Promise(r=>setTimeout(r,1800))]).then(run,run)}
      else run()},0));
    setTimeout(run,3500);
  }
  function jumpMark(e){JEL=e;const g=$('#flow');JPOS=g?[g.scrollLeft,g.scrollTop]:null}
  /* ---- ד6: ההדפסה עוברת כולה במנוע הגיליונות ----
     רק הוא יודע לעמד בזהירות (כותרת אינה נפרדת מן התוכן שאחריה) ולתת
     כותרת רצה. שני הכפתורים וגם Ctrl+פ של הדפדפן עוברים דרכו. */
  let PRINTING=0, PREBOOK=0;
  function printNow(all){
    const wasB=BOOK, wasA=ALL;
    BOOK=true; ALL=all; render(cur);
    setTimeout(()=>{PRINTING=1;window.print();PRINTING=0;
                    BOOK=wasB;ALL=wasA;render(cur)},700);
  }
  function toPdf(){printNow(isAdmin())}
  function printPerek(){printNow(false)}
  /* הדפסה רגילה מן הדפדפן (Ctrl+פ), 13.10.2026: מבקר שאינו מנהל מדפיס רק את
     הפרק שעליו הוא עומד, גם אם התצוגה היא "רצף" של כל המסכת. לאחר ההדפסה
     התצוגה חוזרת למה שהיתה. למנהל אין הגבלה. */
  let PRENA=0;
  function prnNote(on){
    let n=document.getElementById('prnnote');
    if(!on){if(n)n.remove();return}
    if(!n){n=document.createElement('div');n.id='prnnote';
      n.textContent='מודפס הפרק הנוכחי בלבד. להדפסה מסודרת (טווח לבחירה, עם תוספות או בלעדיהן) יש כפתור הדפסה בסרגל העליון.';
      document.body.insertBefore(n,document.body.firstChild)}}
  addEventListener('beforeprint',()=>{
    let chg=false;
    if(!PRINTING&&!BOOK){PREBOOK=1;BOOK=true;chg=true}
    if(!isAdmin()){
      if(ALL){PRENA=1;ALL=false;chg=true}
      if(!PRINTING)prnNote(true)}
    if(chg)render(cur)});
  addEventListener('afterprint',()=>{
    let chg=false;
    if(PREBOOK){PREBOOK=0;BOOK=false;chg=true}
    if(PRENA){PRENA=0;ALL=true;chg=true}
    prnNote(false);
    if(chg)render(cur)});
  /* ב1: ציון הדף שמוצג הוא התווית - טווח כשציון קודם נשאר בלי טקסט -
     וציון הדף האמיתי נשמר ב-data-daf, שממנו קוראים העריכה וההצעות. */
  function dafMark(pi){const p=D.pages[pi];const lab=p.label||p.daf;
    return `<b class="dafmark${p.label?' rng':''}" id="d${pi}" data-daf="${esc(p.daf)}">${esc(lab)}</b>`}
  /* ---- מסגרת הצד "משנה ג" ---- */
  function mbNum(u){return u&&(u.mbn||u.mb)||0}
  function mbBox(u){const n=mbNum(u);
    const t=n?'משנה '+HD.letters(n):'משנה';
    const tip=u&&u.mp?('פרק '+HD.letters(u.mp)+(n?', משנה '+HD.letters(n):'')):'משנה';
    return `<button type="button" class="mlabel mbox" data-u="${u?u.id:''}" title="${tip}">${t}</button>`}
  const MBT=D.mbt||[];
  function mbPi(id){return D.pages.findIndex(p=>p.units.some(x=>x.id==id))}
  function mbIdx(p,n){return MBT.findIndex(x=>x.p===p&&x.n===n)}
  function mbCloseMenu(){const m=$('#mbmenu');if(m)m.remove()}
  let MBCUR=null;
  function mbGo(i){const e=MBT[i];if(!e)return;MBCUR=i;mbCloseMenu();jump(mbPi(e.id),e.id)}
  function mbUnit(id){for(const p of D.pages)for(const u of p.units)if(u.id==id)return u;return null}
  function mbLink(i){const e=MBT[i];if(!e)return;
    const url=location.href.split('#')[0]+'#mn='+e.p+'-'+e.n;
    const done=()=>flash('הקישור למשנה הועתק');
    mbCloseMenu();
    if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(url).then(done,()=>prompt('הקישור הקבוע למשנה:',url));
    else prompt('הקישור הקבוע למשנה:',url)}
  function mbMenu(btn){
    mbCloseMenu();
    const u=mbUnit(btn.dataset.u);if(!u)return;
    const i=u.mp&&mbNum(u)?mbIdx(u.mp,mbNum(u)):-1;
    const m=document.createElement('div');m.id='mbmenu';
    const head=u.mp?('פרק '+HD.letters(u.mp)+(mbNum(u)?', משנה '+HD.letters(mbNum(u)):'')):'משנה';
    m.innerHTML='<div class="mbh">'+esc(head)+'</div>'+
      '<button type="button" data-a="prev"'+(i>0?'':' disabled')+'>המשנה הקודמת</button>'+
      '<button type="button" data-a="next"'+(i>-1&&i<MBT.length-1?'':' disabled')+'>המשנה הבאה</button>'+
      '<button type="button" data-a="link"'+(i>-1?'':' disabled')+'>קישור קבוע למשנה</button>'+
      (typeof EDIT!=='undefined'&&EDIT&&typeof isAdmin==='function'&&isAdmin()?'<button type="button" data-a="edit">עריכת מספר המשנה</button>':'');
    document.body.appendChild(m);
    const r=btn.getBoundingClientRect();
    m.style.top=Math.min(r.bottom+4,innerHeight-m.offsetHeight-6)+'px';
    m.style.left=Math.max(6,Math.min(r.left,innerWidth-m.offsetWidth-6))+'px';
    m.onclick=e=>{const a=e.target.closest('button');if(!a||a.disabled)return;
      if(a.dataset.a==='prev')mbGo(i-1);else if(a.dataset.a==='next')mbGo(i+1);
      else if(a.dataset.a==='link')mbLink(i);else if(a.dataset.a==='edit'){mbCloseMenu();mbEdit(u.id)}}}
  /* עריכת מספר המשנה (מנהל): תיקון טקסט רגיל של תווית "משנה ג" שבוורד.
     נרשם כמו כל תיקון, ונכתב לוורד בקליטה. משנה שאין לה עדיין תווית בוורד -
     אין לה מה לתקן שם, ונאמר. */
  function mbEdit(id){
    const u=mbUnit(id);if(!u)return;
    if(!u.mbw){flash('למשנה הזאת עדיין אין מסגרת בוורד, ולכן אי אפשר לערוך את מספרה כאן');return}
    const cur=mbNum(u)?HD.letters(mbNum(u)):'';
    const v=prompt('מספר המשנה באותיות (למשל ג או יב):',cur);
    if(v===null)return;
    const t=v.replace(/["'׳״\s]/g,'');
    const n=/^[א-ת]{1,3}$/.test(t)?HD.num(t):0;
    if(!n||n>99){flash('המספר צריך להיות באותיות עבריות, למשל ג');return}
    const was=plain(u.mbw), now='משנה '+t;
    if(was===now)return;
    const pi=mbPi(id), k='u'+id+'.mb';
    const old=ED.find(x=>x.k===k);
    if(old){old.now=now;old.nowH=now;old.t=Date.now();old.pub=0;
      if(now===old.was){ED=ED.filter(x=>x!==old)}}
    else ED.push({k,was,now,wasH:was,nowH:now,daf:D.pages[pi].daf,ctx:'',t:Date.now(),pub:0});
    dataSet(k,now);const cu=ED.find(x=>x.k===k);if(cu){cu._ap=1;cu._cur=now}
    SLOTS=null;saveED();
    document.querySelectorAll('.mbox[data-u="'+id+'"]').forEach(b=>{b.textContent='משנה '+HD.letters(mbNum(u))});
    drawEd();pubSoon();syncSoon();flash('מספר המשנה עודכן')}
  document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('.mbox');
    if(b){e.preventDefault();e.stopPropagation();mbMenu(b);return}
    if(!e.target.closest||!e.target.closest('#mbmenu'))mbCloseMenu()},true);
  /* קיצור מקלדת: Alt+PageDown / Alt+PageUp - המשנה הבאה / הקודמת. אינו נוגע בקיצורי העריכה. */
  document.addEventListener('keydown',e=>{
    if(!e.altKey||e.ctrlKey||e.shiftKey||e.metaKey||(e.key!=='PageDown'&&e.key!=='PageUp'))return;
    const boxes=[...document.querySelectorAll('.mbox')];if(!boxes.length&&!MBT.length)return;
    e.preventDefault();
    const f=$('#flow'),top=f?f.getBoundingClientRect().top:0;
    let cur=-1;
    if(MBCUR!=null&&MBT[MBCUR]){const el=document.getElementById('u'+MBT[MBCUR].id);
      if(el){const r=el.getBoundingClientRect(),fr=f?f.getBoundingClientRect():{top:0,bottom:innerHeight};
        if(r.bottom>fr.top&&r.top<fr.bottom)cur=MBCUR}}
    if(cur<0)for(const b of boxes){const r=b.getBoundingClientRect();const u=mbUnit(b.dataset.u);
      if(u&&u.mp&&mbNum(u)&&r.top>=top-4){cur=mbIdx(u.mp,mbNum(u));if(e.key==='PageUp')cur=Math.max(cur,0);break}}
    if(cur<0)cur=e.key==='PageDown'?-1:MBT.length;
    mbGo(cur+(e.key==='PageDown'?1:-1))});
  /* פסקה שכולה "נושא משנה" (ואין בה דבר אחר מלבד מספר הקטע) ממורכזת ככותרת */
  function nsAll(h){if(h.indexOf('class="ns"')<0)return false;
    const d=document.createElement('div');d.innerHTML=h;
    d.querySelectorAll('i.ns,i.mk').forEach(x=>x.remove());
    return !d.textContent.replace(/[\s‏‎]/g,'')}
  function unitHTML(u,daf,pi){const h=LTX(unitHTML0(u,daf,pi));return EDIT?enlLook(u,h):emptyLook(hsLook(u.k==='u'?asymLook(lgLook(enlLook(u,h))):h))}
  /* פרומפט 60 ה (17.11.2026, מיכאל): רשימה ממוספרת חייבת להיות סימטרית. יחידה שיש בה שתי אותיות מספור או יותר (א. ב. ג.,
     בסגנון אמוראים או עוד לא) היא רשימה: השורה מקבלת enl, וב-CSS - כל השורות מיושרות לימין באותה נקודה (בלי יישור לשני
     הצדדים, שמותח רווחים), בלי הרווח הקבוע שלפני דעה שנייה (lgLook: כאן האות היא ההפרדה), וסימני ההפניה לתוס' באותו קו,
     זה אחר זה. תצוגה בלבד: אינו נוגע בנתונים ובוורד. הרווח האחיד אחרי האות - בנתונים (tools/overflow/enum_am.py) */
  /* פרומפט 72 (סעיף ט של 67, 20.11.2026): רשימה רק כשאות המספור פותחת פסקה (פריט בשורה משלו). א. ב. ג. באמצע משפט
     ("'עץ חיים...', ב. ..., ג. ...", תענית ז.) אינם רשימה. והיישור לימין חל רק על פסקאות הרשימה עצמן (p.enp), לא על
     כל היחידה: כל פסקה רגילה מיושרת לשני הצדדים תמיד. */
  const ENL_P=/^<p class="[^"]*">(?:\s|&nbsp;)*(?:<i class="am">(?:\s|&nbsp;)*)?(?:[אבגדהוזחטיכ]|י[אבגדזחט]|כ[א-ט]|טו|טז)\.(?=<\/i>|\s|&nbsp;|[א-ת])/;
  function enlCount(h){const k=h.indexOf('<div class="main"');if(k<0)return 0;let n=0;
    h.slice(k).replace(/<p class="[^"]*">[^]*?(?=<\/p>)/g,function(x){if(ENL_P.test(x))n++;return x});return n}
  function enlLook(u,h){if(u.k!=='u'||enlCount(h)<2)return h;
    const k=h.indexOf('<div class="main"');
    const body=h.slice(k).replace(/<p class="([^"]*)">([^]*?)(?=<\/p>)/g,function(x,c,t){return ENL_P.test(x)?'<p class="'+c+' enp">'+t:x});
    return h.slice(0,k).replace('<div class="row u"','<div class="row u enl"')+body}
  /* 17.11.2026 (מיכאל): "לא להשאיר אף פעם סתם שתי שורות או שני מעברי פסקה בזה אחר זה". פסקה בלי שום אות (עריכה
     שרוקנה אותה, ועוד לא קופלה) אינה נראית ואינה תופסת שורה - בדף ובהדפסה. בעריכה היא נשארת, כדי שאפשר יהיה לכתוב
     בה או למחוק אותה. בבנייה ובקיפול היא נמחקת מן הנתונים ומן הספר (_drop_empty ב-build_site.py) */
  function emptyLook(h){return h.indexOf('<p ')<0?h:h.replace(/<p class="([^"]*)">((?:\s|&nbsp;|&#160;|\u200e|\u200f|\u2060|\u2063|\u2064|<i class="[a-z]+"><\/i>|<span class="[a-z]+">[\u2063\u2064]<\/span>)*)<\/p>/g,'<p class="$1" data-e="1">$2</p>')}
  /* 17.11.2026 (מיכאל): כותרת צד שכולה כוכבית (סמליל זמני, שיוחלף במעוין) - בתצוגה ובהדפסה מוצגת כסימן המעוין
     (p.mu, כלל 24) ואינה תופסת מקום במסילה. עד כאן הכוכבית בגופן וילנא תפסה את הנתיב הפנימי, וציון הדף נדחק החוצה
     עד שכמעט לא נראה. בעריכה הכוכבית נשארת כמו שהיא (אפשר למחוק או להעתיק אותה), והנתונים והוורד אינם משתנים */
  function asymLook(h){
    const re=/<span class="anchor">(?:\s|&nbsp;)*[*\u2731\uFF0A\u25C6]+(?:\s|&nbsp;)*<\/span>/;
    if(h.indexOf('class="anchor"')<0||!re.test(h))return h;
    const h2=h.replace(re,'');
    if(!/<span class="win[^"]*">\s*<\/span>/.test(h2))return h;
    h=h2.replace('<div class="rail hw">','<div class="rail">');
    return h.replace(/(<div class="main"[^>]*>\s*<p class=")(?![^"]*\bmu\b)/,'$1mu ')}
  /* תצוגה בלבד (7.11.2026, בקשת בעל הפרויקט). אינו נוגע בנתונים ובוורד, ואינו פועל במצב עריכה.
     א. שתי דעות באותה שורה: רווח קבוע לפני הדעה השנייה (פסיק או נקודה, ואחריו שם בסגנון אמוראים
        או אות מספור). הרווח הוא רהיט (bkx) ולכן אינו נכנס לעולם לנוסח שנשלח לוורד. רווחים
        שהוקלדו ידנית באותו מקום מתאחדים לתוכו, כדי שכל המקומות ייראו אותו דבר.
     ב. אות מספור בראש כותרת צד (א. ב. ג.) - מודגשת.
     ג. המילים לכו"ע ונחלקו - בסגנון אמוראים, כשאינן כבר בתוך סגנון אחר. */
  const LG_AMW=/(^|[^א-ת])(ו?(?:לכו(?:"|&quot;|''|&#x27;&#x27;|״|”)ע|נחלקו))(?![א-ת])/g;
  function lgAmWords(h){
    if(h.indexOf('לכו')<0&&h.indexOf('נחלקו')<0)return h;
    let dep=0;
    return h.replace(/(<[^>]+>)|([^<]+)/g,(m,tag,txt)=>{
      if(tag){if(/^<(i|b)[\s>]/.test(tag))dep++;else if(/^<\/(i|b)>/.test(tag))dep=Math.max(0,dep-1);return tag}
      return dep?txt:txt.replace(LG_AMW,'$1<i class="am">$2</i>')})}
  function lgLook(h){
    const k=h.indexOf('<div class="main"');if(k<0)return h;
    let r=h.slice(0,k),m=h.slice(k);
    r=r.replace(/(<span class="anchor">(?:<i class="[a-z]+">)?)([א-ת]{1,2}\.)(?=[\s<&])/,'$1<b class="rlt">$2</b>');
    if(h.indexOf('class="row u enl"')<0)m=m.replace(/([,.])(?:\s|&nbsp;| )*(?=<i class="(?:am|kt|ot)">)/g,lgSep);
    return lgAmWords(r)+lgAmWords(m)}
  /* פרומפט 84 ב (22.11.2026, מיכאל): הרווח הגדול שבתוך השורה (span.bkx.og, כשלוש אותיות) מוחלף. ההגדרה הקבועה של המעוין
     בלאוקמי גירסא: המעוין מסמן תחילת יחידה קטנה חדשה שאין לה כותרת - במסילה (p.mu) יחידה שמתחילה בשורה חדשה, ובתוך השורה
     יחידה שמתחילה באמצע שורה. אותו סימן, אותו גוון.
     א. החלק השני הוא אמירה/דעה/מעשה עצמאי (שם אומר, "ולא", "אמר", "א"ל", אות מספור וכד') - מעוין קטן אפור, ברווח רגיל לפניו
        ואחריו (span.bkx.dm: שני רווחים קשיחים, הראשון נושא את המעוין והשני הרווח שאחריו - כך המעוין לעולם אינו נשאר לבד בסוף
        שורה, ושום דבר מהם אינו נכנס לנוסח: הרווח שלפני המעוין הוא הרווח הרגיל של הטקסט, והרהיט כולו נמחק בשמירה).
     ב. החלק השני הוא רק מקור או ייחוס לאותו רעיון ("כדתנן", "כרי"ה", "שמודה ל...", "דתניא", "שנא'", ציון דף בסוגריים) - רווח
        רגיל אחד, בלי מעוין: אין כאן יחידה חדשה.
     ג. כל השאר - מעוין (ברירת המחדל: שם בסגנון אמוראים אחרי פסיק או נקודה פותח דעה חדשה).
     תצוגה בלבד, כמו הרווח שקדם לו: אינו נוגע בנתונים ובוורד, ואינו פועל במצב עריכה. המעוין והרווחים צרים מן הרווח הגדול, ולכן
     אינם מאריכים שורה. QS dm=0 מחזיר את הרווח הישן (לבדיקה). אותו כלל בדיוק ב-pmLook שב-tools/print_mode.js */
  const LG_SRC=/^(?:ו?כ(?!אן|יוצ|ן(?:\s|$)|ל(?:\s|$)|י(?:\s|$)|ך|מה|מי|ש(?:\s|$)|ה(?:\s|$))[א-ת"'׳]|ו?ש?מוד(?:ה|ים)(?![א-ת])|שנא(?:מר)?(?![א-ת])|ו?ד(?:תנן|תניא|כתיב|איתא|אמרינן|אמר|א"ר|אר"[א-ת]?|ס"ל|ס''ל|סבר|סברי)(?![א-ת])|ו?דל(?=ר['"]|ר[א-ת])|ו?סימנך|שהרי\s+(?:תניא|תנן)|\([א-ת]{1,3}[.:]\)|ע"ש|עיין)/;
  const LG_DM=(()=>{try{return new URLSearchParams(location.search).get('dm')!=='0'}catch(e){return true}})();
  function lgSep(x,p,off,str){
    /* 9.12.2026 (מיכאל): המעוין שבתוך השורה בוטל לגמרי ("סתם יוצר בלבול ומרחיב שורות"): בין שתי שיטות - רווח רגיל אחד */
    return p+' ';
    if(!LG_DM)return p+'<span class="bkx og" contenteditable="false"></span> ';
    const nx=/^<i class="[a-z]+">([^]*?)<\/i>/.exec(str.slice(off+x.length)),
          t=(nx?nx[1]:'').replace(/<[^>]+>/g,'').replace(/&quot;/g,'"').replace(/&#x27;|&#39;/g,"'").replace(/&nbsp;/g,' ').trim();
    /* פרומפט 104 ז (מיכאל, 29.11.2026): מעוין באמצע שורה רק כשאין אחריו אות מספור (א. ב. ג.) או סימן חלוקה אחר - האות עצמה
       כבר מסמנת את החלוקה ("א.בע"ח נדחים, ◆ב.דחוי מעיקרא" - המעוין מיותר). שם: רווח רגיל לפני האות */
    if(LG_ENUM.test(t))return p+' ';
    return LG_SRC.test(t)?p+' ':p+' <span class="bkx dm" contenteditable="false">&nbsp;&nbsp;</span>'}
  const LG_ENUM=/^(?:[\u05d0-\u05ea]{1,2}[.)](?![.)])|[-\u2013\u2022\u00b0\u25e6])/;
  function unitHTML0(u,daf,pi){
    const mk=daf!=null?dafMark(pi):'';
    const H=(u.ref?' data-ref="'+u.ref+'"':''),
          sb='';   /* סימון "מקור" הוא שכבה צפה (#srcl) מחוץ לטקסט - ראה srcLayer */
    /* המסילה היא גריד בן שני נתיבים: ציון הדף בחיצוני, וכל סמני הצד
       הפנימיים בתוך .win אחד - כדי שחלון ותווית "משנה" יישבו זה לצד זה
       באותה שורה, ולא ידחפו זה את זה לשורה שנייה.
       ב2: חלון שנערם על חלון (אין תחתיו טקסט) מסומן stk ומקבל רשת שורות. */
    const win=(w,lab,uu)=>`<div class="rail${(w||lab)?' hw':''}">${mk}<span class="win${w&&w.indexOf('<br>')>-1?' stk':''}">`+
      (w?`<span class="anchor">${w}</span>`:'')+(lab?mbBox(uu):'')+
      `</span></div>`;
    const MN=u.mn?' data-mn="'+u.mn+'"':'';
    if(u.k==='u'){
      /* פסוקים מנוקדים (6.10.2026): שכבת הניקוד של יחידת גוף, באותו תנאי כמו במשנה */
      const LU=(nkOn()&&!EDIT&&nkLv(u))||u.l;
      return `<div class="row u" id="u${u.id}"${H}>${win(u.a,0)}<div class="main"${MN}>${LU.map((l,n)=>`<p class="${l[0]}">${l[1]}${n===LU.length-1?sb:''}</p>`).join('')}</div></div>`}
    if(u.k==='m'){
      /* ז3 - הניקוד הוא שכבה נפרדת. במצב עריכה חוזרים לנוסח הוורד,
         כדי שהעיגון (הנוסח שהיה) יעבוד על הטקסט האמיתי ושלא ייכנס
         ניקוד לוורד בלי כוונה. */
      /* שכבת הניקוד תקפה רק כשהיא מקבילה לנוסח הוורד פסקה בפסקה.
         פיצול או איחוי משנים את אורך u.l, ואילו lv נבנה בבנייה הקודמת -
         ואז היה מספר הפסקאות המוצג שונה מזה שהמפתחות נגזרו ממנו. */
      const L=(nkOn()&&!EDIT&&nkLv(u))||u.l;
      return `<div class="row" id="u${u.id}"${H}>${win(u.w,1,u)}<div class="main mishna"${MN}>${L.map((l,n)=>`<p class="${l[0]}${nsAll(l[1])?' nsc':''}">${l[1]}${n===L.length-1?sb:''}</p>`).join('')}</div></div>`;
    }
    /* א: החציצה אחידה - העיטור של סוכה בכל מקום. הנוסח שבוורד לא נגע. */
    if(u.k==='hatz')return `<div class="row hatz" id="u${u.id}"${H}>${win(u.w,0)}<div class="main hatz ${u.s||''}">${u.a}</div></div>`;
    /* פרומפט 80 א: ד"ה משנה מנוקד - שכבת u.av, רק כשהיא תואמת את הנוסח (בלי ניקוד ותגיות) ולא במצב עריכה */
    const AH=(u.k==='dh'&&nkOn()&&!EDIT&&avOk(u))?u.av:u.a;
    return `<div class="row ${u.k}" id="u${u.id}"${H}>${win(u.w,0)}<div class="main ${u.k==='dh'||u.k==='nose'?u.k:''} ${u.s||''}"${u.k==='dh'?MN:''}>${AH}${sb}</div></div>`;
  }
  /* פרומפט 80 ב (23.11.2026): ד"ה משנה ומיד אחריו כותרת נושא - שורה אחת, כל אחת בגופן שלה, עם רווח מוגדל ביניהן (span.dhsp).
     הכותרת היא תיבה אחת (span.nsi, inline-block): אם אינה נכנסת בשורה של הד"ה היא יורדת כולה לשורה הבאה - כך שתי שורות
     כמו קודם, ולעולם אינה נשברת באמצע בין השורות. החצי שורה שלפני הכותרת נשמר לפני השורה המאוחדת (של הד"ה). תצוגה בלבד:
     היחידות נשארות שתיים בנתונים ובעריכה (לא במצב עריכה). אותו קוד מזין את ההדפסה ואת מצב הדפוס (unitHTML/print_engine).
     ?dhj=0 - בלי; ?dhsep=dash - מקף במקום הרווח (להשוואה). */
  const DHQ=new URLSearchParams(location.search);
  function dhJoinable(u,nx,any){
    if((EDIT&&!any)||!u||!nx||u.k!=='dh'||nx.k!=='nose'||DHQ.get('dhj')==='0')return false;
    const t=x=>String(x||'').replace(/<[^>]+>/g,'').replace(/&nbsp;|\u00a0/g,' ').trim();
    if(!t(u.a)||!t(nx.a)||t(nx.w))return false;
    if(/מכאן כתוב|כתוב כאן/.test(t(nx.a)))return false;
    return true}
  function dhJoinHTML(uh,nx){const i=uh.lastIndexOf('</div></div>');if(i<0)return uh;
    /* פרומפט 106 ד (30.11.2026): בין הד"ה לכותרת - מקף (הכרעת מיכאל: "ובין שתיהן מקף"). ?dhsep=space - הרווח המוגדל הישן */
    const sep=DHQ.get('dhsep')==='space'?'<span class="dhsp"> </span>':'<span class="dhsp dsh"> - </span>';
    return uh.slice(0,i)+sep+'<span class="nsi" id="u'+nx.id+'" data-nu="'+nx.id+'">'+LTX(nx.a)+'</span>'+uh.slice(i)}
  /* פרומפט 106 ד: הכותרת שלא נכנסה בשורת הד"ה יורדת לשורה הבאה (span.nsi) - אז המקף שבסוף שורת הד"ה מוסתר, כדי שלא
     יישאר תלוי. רק המקף שבאותה שורה עם הכותרת נראה. רץ על מה שקרוב למסך (גלילה, שינוי רוחב), ובהדפסה על כל העמודים. */
  window.dhSepFix=function(root,all){const H=innerHeight||900;
    (root||document).querySelectorAll('.dhsp.dsh').forEach(s=>{const n=s.nextElementSibling;if(!n)return;
      const a=s.getBoundingClientRect();if(!all&&(a.bottom<-H||a.top>2*H))return;
      const b=n.getClientRects()[0];if(!b)return;s.style.visibility=(b.top-a.top>a.height*0.5)?'hidden':''})};
  (function(){let T=0;const go=()=>{if(T)return;T=setTimeout(()=>{T=0;try{dhSepFix()}catch(e){}},250)};
    addEventListener('scroll',go,{passive:true});addEventListener('resize',go);addEventListener('load',go);
    if(document.fonts&&document.fonts.ready)document.fonts.ready.then(go)})();
  /* פרומפט 102 ג (29.11.2026): ד"ה משנה הוא חלק מן המשנה. ד"ה שמיד אחריו יחידת משנה (כתובות מא.: "האומר פתיתי את בתו של
     פלוני" ואחריו "משלם בושת ופגם...") נראה כראש תיבת המשנה - אותו רקע ואותו פס, ממורכז, בלי רווח ביניהם - ותגית "משנה ט"
     עוברת לשורת הד"ה, כלומר תמיד במקביל לתחילת המשנה ולעולם לא לפני החלק השני שלה. תצוגה בלבד: היחידות, מפתחות העריכה
     והנתונים נשארים כמות שהם. אותו קוד מזין את ההדפסה ואת מצב הדפוס (print_engine); במנוע הד"ה הוא כותרת (HEADS), ולכן
     אינו נשאר לבד בתחתית טור. ?dhm=0 - בלי (להשוואה). */
  function dhmJoinable(u,nx){
    if(!u||!nx||u.k!=='dh'||nx.k!=='m'||DHQ.get('dhm')==='0')return false;
    return !!String(u.a||'').replace(/<[^>]+>/g,'').replace(/&nbsp;| /g,' ').trim()}
  function dhmHead(uh,nx){
    uh=uh.replace('<div class="row dh','<div class="row dhm dh');
    if(uh.indexOf('class="mlabel mbox"')>-1)return uh;
    const i=uh.indexOf('</span></div>');if(i<0)return uh;
    return uh.slice(0,i).replace('<div class="rail">','<div class="rail hw">')+mbBox(nx)+uh.slice(i)}
  function dhmBody(uh){
    uh=uh.replace(/<button type="button" class="mlabel mbox"[^>]*>[^<]*<\/button>/,'').replace('<div class="row"','<div class="row mdh"');
    if(uh.indexOf('class="anchor"')<0)uh=uh.replace('<div class="rail hw">','<div class="rail">');
    return uh}
  function avOk(u){if(!u.av)return false;const z=x=>String(x||'').replace(/<[^>]+>/g,'').replace(/[\u0591-\u05C7]/g,'');return z(u.av)===z(u.a)}
  /* ALL: מצב רצף - כל המסכת בטור אחד, מן הדף הראשון עד האחרון בגלילה אחת. */
  let ALL=false;
  /* פרומפט 79 (23.11.2026): "רצף" לפי פרקים. קודם צוירה בו כל המסכת בבת אחת (בשבת 242 עמודים, 1,550 סימני תוס').
     עכשיו מצוירים הפרק שהלומד בו והסמוכים לו (חלון WA..WB), והחלון זז מעצמו בגלילה, כשהלומד מתקרב לקצהו,
     בלי שהמקום שעליו הוא עומד יזוז. מצב ספר, הדפסה ומנוע ההדפסה אינם בחלון (כמו קודם, כל הטווח).
     בעריכה ובהצעות החלון קפוא: הוא אינו נבנה מחדש מתחת לסמן. */
  let WA=-1,WB=-1,WINR=false,WKEEP=0,WQ='';
  function winRange(){return WINR&&WA>=0?[SEC[WA].from,SEC[WB].to]:(ALL?[0,D.pages.length-1]:[SEC[cur].from,SEC[cur].to])}
  function winScroller(){const f=$('#flow');if(!f)return null;
    return (f.scrollHeight>f.clientHeight+4&&/(auto|scroll)/.test(getComputedStyle(f).overflowY))?f:(document.scrollingElement||document.documentElement)}
  /* השורה העליונה שנראית במסך, ומקומה - כדי להחזיר אותה בדיוק לאותו מקום אחרי בנייה מחדש */
  function winTopRow(){const f=$('#flow');if(!f)return null;const sc=winScroller();
    const top=sc===f?f.getBoundingClientRect().top:0;
    for(const r of f.children){if(!r.id||r.id[0]!=='u')continue;const b=r.getBoundingClientRect();if(b.bottom>top+2)return {id:r.id,top:b.top}}
    return null}
  let UPI=null;
  function unitPi(id){if(!UPI){UPI=new Map();D.pages.forEach((p,i)=>p.units.forEach(u=>UPI.set('u'+u.id,i)))}return UPI.get(id)}
  function winCheck(){
    if(!WINR||!ALL||BOOK||PRINTING||EDIT||(typeof SUGM!=='undefined'&&SUGM))return;
    const sc=winScroller();if(!sc)return;
    const tr=winTopRow();if(!tr)return;const pi=unitPi(tr.id);if(pi===undefined)return;
    const c=secOf(pi);let a=Math.max(0,c-1),b=Math.min(SEC.length-1,c+1);
    const left=sc.scrollHeight-sc.scrollTop-sc.clientHeight,vh=sc.clientHeight||innerHeight;
    /* בונים מחדש רק כשצריך: הלומד קרוב לקצה החלון, או שהחלון רחוק מן הפרק שלו.
       פרק קצר מגובה המסך: בקצה מוסיפים פרק נוסף מעבר לחלון, כדי שהגלילה לעולם לא תיעצר */
    const nearEnd=left<vh*1.5&&WB<SEC.length-1,nearTop=sc.scrollTop<vh*1.5&&WA>0;
    if(!nearEnd&&!nearTop&&WA>=c-2&&WB<=c+2&&WA<=c&&WB>=c)return;   /* סבולת של פרק: בלי בנייה הלוך ושוב */
    if(nearEnd)b=Math.min(SEC.length-1,Math.max(b,WB+1));
    if(nearTop)a=Math.max(0,Math.min(a,WA-1));
    if(a===WA&&b===WB)return;
    WA=a;WB=b;cur=c;winRebuild(c,tr,sc)}
  /* בנייה מחדש של החלון: השורה העליונה חוזרת לאותו מקום בדיוק, וסימון "נמצא" (hit) ועוגן הקפיצה נשמרים */
  function winRebuild(c,tr,sc){
    const hits=[...document.querySelectorAll('#flow .hit')].map(e=>e.id).filter(Boolean),jid=JEL&&JEL.id;
    WKEEP=1;try{render(c,WQ||undefined)}finally{WKEEP=0}
    hits.forEach(id=>{const e=document.getElementById(id);if(e)e.classList.add('hit')});
    if(jid){const e=document.getElementById(jid);if(e)JEL=e}
    if(tr&&sc){const e=document.getElementById(tr.id);if(e){const d=e.getBoundingClientRect().top-tr.top;if(Math.abs(d)>1)sc.scrollTop+=d}}
    if(jid&&JEL&&JEL.isConnected){const g=$('#flow');JPOS=g?[g.scrollLeft,g.scrollTop]:null}}
  let WCT=0;
  function winSoon(){clearTimeout(WCT);WCT=setTimeout(winCheck,120)}
  /* ההרחבה הראשונה (הפרק הסמוך) נעשית ברקע, אחרי שהפרק הנוכחי צויר ונפרס */
  function winIdle(){const go=()=>{if(WINR&&WA===WB)winCheckForce()};
    if(window.requestIdleCallback)requestIdleCallback(go,{timeout:2500});else setTimeout(go,1200)}
  function winCheckForce(){if(!WINR||!ALL||BOOK||PRINTING||EDIT||(typeof SUGM!=='undefined'&&SUGM))return;
    const tr=winTopRow();const c=cur,a=Math.max(0,c-1),b=Math.min(SEC.length-1,c+1);if(a===WA&&b===WB)return;
    const sc=winScroller();WA=a;WB=b;winRebuild(c,tr,sc)}
  function pagesHTML(from,to,lazy){let h='',nr=0;
    for(let pi=from;pi<=to;pi++){const p=D.pages[pi];
      if(!p.units.length)continue;   /* ב1: עמוד בלי טקסט אינו נכתב (הבנייה כבר צירפה אותו לטווח) */
      let first=true;
      for(let ui=0;ui<p.units.length;ui++){const u=p.units[ui];let uh=unitHTML(u,first?p.daf:null,first?pi:null);first=false;
        /* פרומפט 80 ב: ד"ה משנה וכותרת הנושא שאחריו - בשורה אחת כשנכנס (dhJoin) */
        if(dhJoinable(u,p.units[ui+1])){uh=dhJoinHTML(uh,p.units[ui+1]);ui++}
        /* פרומפט 102 ג: ד"ה משנה ואחריו משנה - ראש תיבת המשנה, והתגית בשורת הד"ה */
        else if(dhmJoinable(u,p.units[ui+1]))uh=dhmHead(uh,p.units[ui+1]);
        if(ui>0&&dhmJoinable(p.units[ui-1],u))uh=dhmBody(uh);
        if(lazy&&++nr>HEADN)uh=uh.replace('<div class="row','<div class="row lz');
        /* ב (8.10.2026): פרק חדש בתוך זרימה אחת מסומן chap1, וה-CSS פותח אותו
           בראש טור חדש (טורים) או ברווח ניכר (רצף). הפרק הראשון בזרימה אינו מסומן. */
        if(h&&(u.k==='perek-num'||(u.k==='perek-start'&&(u.op||u.mg))))uh=uh.replace('class="row ','class="row chap1 ');
        h+=uh}}
    return h}
  /* ---- סימון "מקור": שכבה צפה, לא חלק מהטקסט ----
     כפתור לכל יחידה שנראית במסך, ממוקם לפי הפינה השמאלית-תחתונה של היחידה
     (סוף השורה האחרונה בעברית), בשוליים כשיש מקום, ואחרת קטן ושקוף. הוא
     יושב ב-#srcl שמחוץ ל-#flow, ולכן אינו מושפע מעריכה, סמן, בחירה או העתקה,
     ואינו משנה שבירת שורות. */
  let SRCQ=0;const SRCPOOL=new Map();
  function srcLayer(){if(SRCQ)return;SRCQ=setTimeout(()=>{SRCQ=0;srcLayerNow()},30)}
  function srcLayerNow(){
    const L=document.getElementById('srcl'),f=document.getElementById('flow');if(!L||!f)return;
    const off=BOOK||PRINTING;document.body.classList.toggle('srcoff',!!off);
    if(off)return;
    const fr=f.getBoundingClientRect(),rows=f.querySelectorAll('.row[data-ref]'),seen=new Set(),W=44,need=[];
    for(const r of rows){
      /* סינון גס לפי תיבת השורה עצמה, לפני שנוגעים בתוכן: במצב עריכה שורות
         שמחוץ למסך נדלגות (content-visibility, ראה edCvNow) וגודלן ידוע בלי
         פריסת תוכנן, אבל מדידת .main שבתוכן כופה פריסה של תת-העץ בכל קריאה.
         נמדד (12.10.2026): 29 שניות במשימה אחת בבכורות, בהאטת מעבד פי 4. */
      const rb=r.getBoundingClientRect();
      if(rb.bottom<fr.top||rb.top>fr.bottom||rb.right<fr.left||rb.left>fr.right)continue;
      const m=r.querySelector(':scope > .main');if(!m)continue;
      const b=m.getBoundingClientRect();
      if(b.bottom<fr.top||b.top>fr.bottom||b.right<fr.left||b.left>fr.right||b.height===0)continue;
      need.push([r,b])}
    for(const [r,b] of need){const ref=r.dataset.ref;seen.add(ref+'|'+r.id);
      const k=ref+'|'+r.id;let e=SRCPOOL.get(k);
      if(!e){e=document.createElement('button');e.className='srcb';e.type='button';e.innerHTML='<svg class="ic" aria-hidden="true"><use href="#i-book"/></svg>';
        e.setAttribute('aria-label','מקור: הגמרא המנוקדת');
        e.title='מקור: הגמרא המנוקדת (מקש מ)';e.tabIndex=-1;
        e.addEventListener('mousedown',ev=>ev.preventDefault());
        e.addEventListener('click',()=>openSrc(ref));
        L.appendChild(e);SRCPOOL.set(k,e)}
      const room=b.left-fr.left>W+4,x=room?b.left-W+10:b.left+2;
      e.classList.toggle('tight',!room);
      e.style.left=Math.round(x)+'px';
      e.style.top=Math.round(Math.max(fr.top,b.bottom-30))+'px';
      e.style.display=''}
    for(const [k,e] of SRCPOOL)if(!seen.has(k)){e.remove();SRCPOOL.delete(k)}
  }
  addEventListener('resize',srcLayer);
  let SRCHOT=null;
  function srcHot(k){if(k===SRCHOT)return;SRCHOT=k;for(const [kk,e] of SRCPOOL)e.classList.toggle('hot',kk===k)}
  document.addEventListener('DOMContentLoaded',()=>{const f=document.getElementById('flow');
    f.addEventListener('mouseover',ev=>{const r=ev.target.closest&&ev.target.closest('.row[data-ref]');srcHot(r?r.dataset.ref+'|'+r.id:null)});
    f.addEventListener('mouseleave',()=>srcHot(null));
    /* בטלפון אין ריחוף: לחיצה ארוכה על שורה פותחת את המקור */
    let lp=null,lx=0,ly=0;
    f.addEventListener('touchstart',ev=>{if(EDIT||BOOK)return;const r=ev.target.closest&&ev.target.closest('.row[data-ref]');if(!r)return;
      const tt=ev.touches[0];lx=tt.clientX;ly=tt.clientY;clearTimeout(lp);lp=setTimeout(()=>{lp=null;openSrc(r.dataset.ref)},550)},{passive:true});
    f.addEventListener('touchmove',ev=>{const tt=ev.touches[0];if(Math.abs(tt.clientX-lx)+Math.abs(tt.clientY-ly)>10){clearTimeout(lp);lp=null}},{passive:true});
    ['touchend','touchcancel'].forEach(n=>f.addEventListener(n,()=>{clearTimeout(lp);lp=null}));
  });
  document.addEventListener('DOMContentLoaded',()=>{const f=document.getElementById('flow');
    f.addEventListener('scroll',srcLayer,{passive:true});
    if(window.ResizeObserver)new ResizeObserver(srcLayer).observe(f);
    new MutationObserver(srcLayer).observe(f,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['class','style']});
    if(document.fonts&&document.fonts.ready)document.fonts.ready.then(srcLayer)});
  function render(si,q){
    cur=Math.max(0,Math.min(SEC.length-1,si));const s=SEC[cur];
    const f=$('#flow');
    f.classList.toggle('book',BOOK);
    if(BOOK)f.style.setProperty('--sheets',sheetsNow());
    /* ראש הפרק בלבד נפרס בציור הראשון (ראה revealTail) */
    const lazy=!BOOK&&!PRINTING&&!EDIT&&!WKEEP&&!f.classList.contains('book');
    /* פרומפט 79: ברצף - חלון של פרקים (ראה winCheck). בנייה רגילה (מעבר פרק, קפיצה) פותחת חלון של הפרק עצמו,
       והסמוך נוסף ברקע; בנייה מתוך winCheck שומרת את החלון שנקבע שם */
    WINR=ALL&&!BOOK&&!PRINTING&&!f.classList.contains('book');
    if(WINR&&!WKEEP){if(!(EDIT||(typeof SUGM!=='undefined'&&SUGM))||WA<0||cur<WA||cur>WB){WA=cur;WB=cur}
      if(WFORCE){WA=Math.max(0,Math.min(WA,WFORCE[0]));WB=Math.min(SEC.length-1,Math.max(WB,WFORCE[1]))}}   /* פרומפט 89 */
    /* בלי חלון (טלפון, טאבלט): הדף שחוצה פרק מצויר עד סופו - הפרק שלו והפרק שבו נגמר */
    const span=(!WINR&&!BOOK&&!WKEEP&&WFORCE)?WFORCE:null;CURB=span?span[1]:cur;
    if(!WKEEP)WFORCE=null;
    if(!WKEEP)WQ=q||'';
    const h=BOOK?bookHTML(ALL?0:s.from,ALL?D.pages.length-1:s.to)
                :(WINR?pagesHTML(SEC[WA].from,SEC[WB].to,lazy):span?pagesHTML(SEC[span[0]].from,SEC[span[1]].to,lazy):pagesHTML(s.from,s.to,lazy));
    LZ=lazy&&h.indexOf('<div class="row lz')>-1;LZW=0;
    f.innerHTML=q?hl(h,esc(q).replace(/"/g,'&quot;').replace(/'/g,'&#x27;')):h;
    if(!ALL&&!BOOK){f.scrollTop=0;f.scrollLeft=SGN>0?f.scrollWidth:0}
    if(BOOK){f.scrollTop=0;f.scrollLeft=0}
    /* הרחבת החלון ברקע (WKEEP) אינה מזיזה את הקורא - לא מחזירים את תווית הדף לראש הפרק (30.11.2026) */
    $('#peresel').value=cur;if(!WKEEP){$('#curdaf').textContent=D.pages[s.from].label||D.pages[s.from].daf;$('#dafsel').value=s.from}
    document.title=`לאוקמי גירסא · ${D.masechet} · ${ALL?'רצף':(s.perekName||s.perek||D.pages[s.from].daf)}`;
    if(WKEEP||NAVP){try{history.replaceState(history.state,'',location.pathname+location.search+'#p='+cur+location.hash.replace(/^#p=\d+/,''))}catch(e){}}else location.hash=`p=${cur}`;
    if(BOOK||PRINTING)fitAnchors();else fitSoon();
    markEditable();applyEdits();
    if(typeof sqMark==='function')sqMark();
    if(typeof bkMark==='function')bkMark();
    if(typeof tsMark==='function')tsMark();   /* תוספות (11.10.2026): סימנים והערות שוליים, מוסרים במצב עריכה */
    dyMark();
    if(EDIT)setEdit(true);
    if(!BOOK)squeezeRun();
    dmWatch();
    REFS=null;if(typeof srcSyncSoon==='function')srcSyncSoon();
    srcLayer();
    if(WINR&&!WKEEP&&WA===WB)winIdle();
  }
  /* פרומפט 89 (24.11.2026): הדף היומי מסומן בדף המסכת - קו זהב דק לצד כל שורותיו (עמוד א ועמוד ב)
     ותווית קטנה "הדף היומי" מתחת לסימן הדף. בתצוגה בלבד: לא בעריכה, לא בספר ולא בהדפסה; בלי רקע ובלי שינוי שבירת שורות. */
  function dyMark(){const f=$('#flow');if(!f)return;
    f.querySelectorAll('.row.dy').forEach(r=>r.classList.remove('dy'));
    f.querySelectorAll('.dafmark.dy0').forEach(m=>{m.classList.remove('dy0');m.removeAttribute('title')});
    if(EDIT||BOOK||PRINTING)return;
    let t=null;try{t=window.LGDaf&&LGDaf.today()}catch(e){t=null}
    if(!t||t.slug!==SLUG)return;
    const n=String(t.daf||'').replace(/[.:]$/,'');const a=D.pages.findIndex((p,i)=>dafNum(i)===n);if(a<0)return;
    const b=dafEnd(a),m=document.getElementById('d'+a);if(!m)return;
    const r0=m.closest('.row');if(!r0)return;
    for(let x=r0;x;x=x.nextElementSibling){const dm=x!==r0&&x.querySelector('.dafmark');
      if(dm&&/^d\d+$/.test(dm.id)&&+dm.id.slice(1)>b)break;
      if(x.classList.contains('row'))x.classList.add('dy')}
    m.classList.add('dy0');m.title='הדף היומי'}
  function hl(h,q){const r=new RegExp('('+q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','g');return h.replace(/>([^<]+)</g,(m,t)=>'>'+t.replace(r,'<mark>$1</mark>')+'<')}
  /* הכרעת מיכאל 30.11.2026 (שאלת החוקר): מעבר דף בכפתור, בבחירת דף או בדף היומי נרשם בהיסטוריה, ו"חזור" של
     הדפדפן או הטלפון מחזיר לדף הקודם (דרך hashchange). גלילה אינה נרשמת (hashDaf - replaceState), ולכן אין עשרים לחיצות. */
  function toDaf(pi,push){DAFNAV=Date.now();const si=dafSec(pi),se=secOf(dafEnd(pi));
    if(push>0&&D.pages[pi]&&(push===2||+$('#dafsel').value!==pi)&&!/[?&]?me=/.test(location.hash)){
      try{history.pushState(history.state,'',location.pathname+location.search+'#p='+si+'&daf='+encodeURIComponent(D.pages[pi].daf));NAVP=1}catch(e){}}
    if(push<0)NAVP=1;
    try{if(si!==cur||(!EDIT&&(WINR?(WA>si||WB<se):CURB<se)))render(si);else WFORCE=null}finally{NAVP=0}
    setTimeout(()=>{const e=$('#d'+pi);if(e){toEl(e,1);jumpMark(e)}$('#curdaf').textContent=D.pages[pi].label||D.pages[pi].daf;$('#dafsel').value=pi;hashDaf(pi)},20)}
  function dafYomi(){const t=window.LGDaf&&LGDaf.today();if(!t)return;
    if(t.slug===SLUG){const pi=D.pages.findIndex(p=>p.daf===t.daf);
      if(pi<0){alert('הדף '+t.daf+' אינו במסכת '+D.masechet);return}
      toDaf(pi,1);return}
    fetch(t.slug+'.html',{method:'HEAD'}).then(r=>{if(r.ok)location.href=t.slug+'.html#daf='+encodeURIComponent(t.daf);
      else alert('מסכת '+t.name+' עדיין אינה באתר')}).catch(()=>alert('מסכת '+t.name+' עדיין אינה באתר'))}
  function goDaf(d){const now=+$('#dafsel').value||0;toDaf(Math.max(0,Math.min(D.pages.length-1,now+d)),1)}
  function goScreen(d){const f=$('#flow');
    if(f.classList.contains('vert'))f.scrollBy({top:d*f.clientHeight*.9,behavior:'smooth'});
    else f.scrollBy({left:-d*f.clientWidth,behavior:'smooth'})}
  /* פרומפט 56 א5: הגודל הנבחר נשמר בסולם הישן (18 = רגיל), ומוצג מוגדל ביחס המוגדל לרגיל הישן (11.5 / 10.5872).
     כך כפתורי הגודל ובחירה שנשמרה במכשיר ממשיכים לעבוד, יחסית לברירת המחדל החדשה */
  const FSK=1.08622;
  function fs(d){const r=document.documentElement;
    const v=Math.max(12,Math.min(60,Math.round(parseFloat(getComputedStyle(r).getPropertyValue('--fs'))/FSK)+d));setFs(v)}
  function setFs(v){document.documentElement.style.setProperty('--fs',(v*FSK).toFixed(3)+'px');localStorage.setItem('lg-fs',v);sizeBtns(v);setDafW();fitAnchors()}
  /* פרומפט 93 (25.11.2026): הגדלת הדף כגוש - עמודת התוכן עם המסילה (zoom), נשמרת לדפדפן. הגדלת צפייה בלבד:
     ההדפסה ומצב דפוס אינם מושפעים (‎--vz חל רק על המסך, ולא ב-html.prn). חלופה נוחה לזום הדפדפן ולטאבלט. */
  const VZS=[.8,.9,1,1.1,1.25,1.5,1.75,2];
  function vzApply(z){z=+z||1;const H=document.documentElement;
    if(z===1)H.style.removeProperty('--vz');else H.style.setProperty('--vz',String(z));
    const n=document.getElementById('vznow');if(n){n.textContent=Math.round(z*100)+'%';n.classList.toggle('on',z!==1)}
    try{window.dispatchEvent(new Event('resize'))}catch(e){}}
  function vz(d){let z=+(localStorage.getItem('lg-vz')||1);
    if(!d)z=1;else{let i=VZS.indexOf(z);if(i<0)i=2;z=VZS[Math.max(0,Math.min(VZS.length-1,i+d))]}
    try{if(z===1)localStorage.removeItem('lg-vz');else localStorage.setItem('lg-vz',String(z))}catch(e){}
    vzApply(z)}
  function sizeBtns(v){document.querySelectorAll('[data-fs]').forEach(b=>b.classList.toggle('on',+b.dataset.fs===+v));
    const n=$('#fsnow');if(n){n.textContent=(+v===18||!v)?'רגיל':String(+v);n.title=(+v===18||!v)?'הגודל הרגיל':'חזרה לגודל הרגיל'}}
  /* ניגודיות גבוהה: מתג תחת "נגישות", נזכר במכשיר (פרומפט 28) */
  function hcUi(){const on=document.body.classList.contains('hc'),b=$('#hcbtn');if(b){b.classList.toggle('on',on);b.setAttribute('aria-checked',on?'true':'false')}}
  function hcToggle(){const on=document.body.classList.toggle('hc');try{localStorage.setItem('lg-hc',on?'1':'0')}catch(e){}hcUi()}
  function vert_(){const v=$('#flow').classList.toggle('vert');EDVERT=false;
    ALL=v;localStorage.setItem('lg-vert',v?'1':'');$('#vbtn').classList.toggle('on',v);
    const keep=+$('#dafsel').value||0;render(cur);
    if(v)setTimeout(()=>{const e=$('#d'+keep);if(e)e.scrollIntoView({block:'start'})},30)}
  function vert(){vert_();viewUi()}
  function panel(id){const p=$('#'+id),o=p.classList.contains('open');document.querySelectorAll('.panel').forEach(x=>x.classList.remove('open'));if(!o)p.classList.add('open');
    if(!o&&id==='ed'&&EDDIRTY)drawEd();if(!o&&id==='qa'&&window.qaAudit)qaAudit()}
  function dec(s){return s.replace(/&quot;/g,'"').replace(/&#x27;/g,"'").replace(/&amp;/g,'&')}
  function txt(u){return dec(u.a.replace(/<[^>]+>/g,'')+' '+u.l.map(l=>l[1].replace(/<[^>]+>/g,'')).join(' '))}
  /* חיפוש במסכת (7.10.2026): בלאוקמי, בגמרא או בשניהם; מתעלם מניקוד, מטעמים ומגרשיים */
  const NKR=new RegExp('['+String.fromCharCode(0x591)+'-'+String.fromCharCode(0x5bd)+String.fromCharCode(0x5bf)+String.fromCharCode(0x5c1,0x5c2,0x5c4,0x5c5,0x5c7,0x5f3,0x5f4,0x200e,0x200f)+"'"+'"'+']');
  function nrm(s){let o='';const m=[];for(let i=0;i<s.length;i++){const c=s[i];
    if(NKR.test(c))continue;o+=(c===String.fromCharCode(0x5be)?' ':c);m.push(i)}return {o,m}}
  function sscope(){let v='both';try{v=localStorage.getItem('lg-sscope')||'both'}catch(e){}return /^(lk|gm|both)$/.test(v)?v:'both'}
  function setScope(v){try{localStorage.setItem('lg-sscope',v)}catch(e){}search($('#q').value)}
  function gmTxt(h){return dec((h||'').replace(/<[^>]+>/g,''))}
  function search(q){q=q.trim();LASTQ=q;const out=$('#sres');if(q.length<2){out.innerHTML='';return}
   const sc=sscope(),nq=nrm(q).o;if(nq.length<2){out.innerHTML='';return}
   const bar='<div class="sscope" role="group" aria-label="היכן לחפש">'+[['both','שניהם'],['lk','לאוקמי'],['gm','גמרא']].map(x=>'<button type="button" class="'+(sc===x[0]?'on':'')+'" onclick="setScope(\''+x[0]+'\')">'+x[1]+'</button>').join('')+'</div>';
   const mine=[];let n=0;
   if(sc!=='gm')D.pages.forEach((p,pi)=>{for(const u of p.units){const t=txt(u),N=nrm(t),k=N.o.indexOf(nq);
     if(k>-1){n++;if(mine.length<120){const a=N.m[k],b=N.m[k+nq.length-1]+1;mine.push({pi,id:u.id,daf:p.daf,s:t.slice(Math.max(0,a-40),a),m:t.slice(a,b),e:t.slice(b,b+60)})}}}});
   RES=mine;
   const draw=(gm,gn)=>{
     let h=bar;
     if(sc!=='gm'){h+='<div class="n">בלאוקמי: '+n+' תוצאות</div>'+mine.map((r,i)=>'<div class="res"><a onclick="jumpR('+i+')"><small>'+esc(r.daf)+'</small> …'+esc(r.s)+'<mark>'+esc(r.m)+'</mark>'+esc(r.e)+'…</a></div>').join('')}
     if(sc!=='lk'){h+='<div class="n">'+(gm===null?'בגמרא: טוען…':'בגמרא: '+gn+' תוצאות')+'</div>'+(gm||[]).map((r,i)=>'<div class="res"><a onclick="gmJump('+i+')"><small>'+esc(r.heb)+'</small> …'+esc(r.s)+'<mark>'+esc(r.m)+'</mark>'+esc(r.e)+'…</a></div>').join('')}
     if(typeof tsSearchHtml==='function')h+=tsSearchHtml(q);
     out.innerHTML=h};
   draw(sc==='lk'?[]:null,0);$('#search').classList.add('open');
   if(sc==='lk')return;
   loadSrc().then(j=>{if(q!==LASTQ)return;
     const g=[];let gn=0;
     for(const heb of Object.keys(j.pages)){const pg=j.pages[heb];
       pg.gemara.forEach((h,k)=>{const t=gmTxt(h),N=nrm(t),x=N.o.indexOf(nq);
         if(x>-1){gn++;if(g.length<120){const a=N.m[x],b=N.m[x+nq.length-1]+1;g.push({heb,ref:pg.refs[k],s:t.slice(Math.max(0,a-40),a),m:t.slice(a,b),e:t.slice(b,b+60)})}}})}
     GRES=g;draw(g,gn)}).catch(()=>{if(q===LASTQ)draw([],0)})}
  let RES=[],GRES=[],LASTQ='';function jumpR(i){jump(RES[i].pi,RES[i].id,RES[i].m||LASTQ)}
  /* תוצאה בגמרא: פותחת את הגמרא במקום, בלי לצאת מהחיפוש */
  function gmJump(i){const r=GRES[i];if(!r)return;SRCMODE=SRCMODE||srcDefault();openSrc(r.ref)}
  function jump(pi,id,q){DAFNAV=Date.now();const si=secOf(pi);render(si,q);
    setTimeout(()=>{const e=$('#u'+id);if(e){e.classList.add('hit');toEl(e);jumpMark(e)}$('#dafsel').value=pi;$('#curdaf').textContent=D.pages[pi].daf},20)}
  function amq(i){$('#q').value=D.am[i][0];search(D.am[i][0])}
  function build(){
   setDafW();
   /* מדידה חוזרת אחרי טעינת הגופנים נעשית פעם אחת, במטפל המאוחד (again, בנוסף ל-ltFitSoon): מעבר נוסף על כל השורות נמדד ב-100 עד 250 מילישניות בטלפון (10.10.2026) */
   const ds=$('#dafsel');D.pages.forEach((p,i)=>ds.add(new Option(p.label||p.daf,i)));ds.onchange=()=>toDaf(+ds.value,2);
   const ps=$('#peresel');SEC.forEach((s,i)=>ps.add(new Option((s.perek||'רצף')+(s.perekName?' · '+s.perekName:''),i)));ps.onchange=()=>render(+ps.value);
   let t='',lp=-1;const TL={dh:'ד\u05f4ה',m:'משנה'};
   for(const [pi,id,s,kind] of D.toc){const si=secOf(pi);
     if(si!==lp){lp=si;t+=`<h3>${esc(SEC[si].perek||'')} ${esc(SEC[si].perekName||'')}</h3>`}
     const lab=TL[kind]?`<span class="tl${kind==='m'?' tlm':''}">${TL[kind]}</span>`:'';
     t+=`<a class="t-${kind}" onclick="jump(${pi},${id})"><small class="n">${esc(D.pages[pi].daf)}</small> ${lab}${esc(s)}</a>`}
   $('#tocb').innerHTML=t;
   $('#amb').innerHTML=`<div class="n">${D.nAm} אזכורי אמוראים מסומנים בקובץ; ${D.nPsk} ציטוטי פסוקים שונים</div><div class="chips">`+D.am.map((a,i)=>`<a class="tag" onclick="amq(${i})">${esc(a[0])} <span class="n">${a[1]}</span></a>`).join('')+'</div>';
   /* ב3: מה שטופל בתצוגה הוא מידע בלבד, באפור - לא משימה של בעל הפרויקט */
   $('#qab').innerHTML=D.qa.length?D.qa.map(q=>`<div class="res${q[0].indexOf('טופל בתצוגה')===0?' qgrey':''}"><b>${q[0]}</b>: ${esc(q[1])}`+
     (q[2]&&q[2].length?'<div class="qloc">'+q[2].map(l=>`<a onclick="jump(${l[0]},${l[1]})" title="קפיצה למקום">${esc(D.pages[l[0]].daf)} · ${esc(l[2])}</a>`).join(' ')+'</div>':'')+
     '</div>').join(''):'לא נמצאו חריגות';
   /* מונֵי סוכן סריקת התצוגה, מן הסריקה האחרונה. הקריאה עצלה ואינה
      חוסמת דבר: בפתיחת קובץ מקומי היא נכשלת, והבקרה נשארת כשהיתה. */
   const MDNM={flow:'זרימה',book:'תצוגת ספר',print:'הדפסה'};
   /* נקרא רק כשחלונית הבקרה נפתחת (panel): בטעינת כל דף הבקשה החזירה 404 בקונסול, גם ללומד (26.10.2026) */
   window.qaAudit=()=>{if(window.__qaa||!(location.protocol==='http:'||location.protocol==='https:'))return;window.__qaa=1;
   fetch('layout-audit.json').then(r=>r.ok?r.json():null).then(a=>{if(!a)return;
     const m=a.m&&a.m[SLUG];if(!m||!m.modes)return;
     let t='<h3>סריקת תצוגה - '+esc(String(a.stamp||'').slice(0,16).replace('T',' '))+'</h3>';
     for(const md in m.modes){const c=m.modes[md];
       const li=Object.keys(c).filter(k=>c[k]).map(k=>esc(a.codes[k])+' '+c[k]).join(', ');
       t+='<div class="res"><b>'+esc(MDNM[md]||md)+'</b>: '+(li||'נקי')+'</div>'}
     $('#qab').insertAdjacentHTML('beforeend',t);
   }).catch(()=>{})};
   const sv=+localStorage.getItem('lg-fs');if(sv)setFs(sv);else sizeBtns(18);
   try{const z0=+localStorage.getItem('lg-vz');if(z0&&z0!==1)vzApply(z0)}catch(e){}
   /* פרומפט 28 (9.11.2026): בחלון התצוגה שתי אפשרויות - "טור אחד" ו"ספר". במחשב, מי שבחר "טורים" עובר אוטומטית ל"טור אחד".
      בטלפון ובטאבלט אין שינוי (mobile.js קובע טור אחד). "טורים" נשאר בקוד בלבד, ואינו מוצג. */
   const VW1=!localStorage.getItem('lg-vert')&&!BOOK&&document.documentElement.classList.contains('dev-desk')&&params.get('print')!=='1'&&new URLSearchParams(location.search).get('print')!=='1';
   if(VW1){try{localStorage.setItem('lg-vert','1')}catch(e){}}
   if(localStorage.getItem('lg-vert')){$('#flow').classList.add('vert');$('#vbtn').classList.add('on');ALL=true}
   try{if(localStorage.getItem('lg-hc')==='1')document.body.classList.add('hc')}catch(e){}hcUi();
   nkSnapAll();
   if(D.nk&&D.nk.voc){$('#nkbtn').style.display='';$('#nkbtn').classList.toggle('on',NK);$('#nkbtn').setAttribute('aria-checked',NK?'true':'false')}
   if(BOOK){$('#bkbtn').classList.add('on');$('#shsel').style.display=''}
   $('#shsel').value=SHEETS;
   addEventListener('resize',()=>{if(BOOK){$('#flow').style.setProperty('--sheets',sheetsNow())}});
   if(SQ)$('#fbtn').classList.add('on');
   let rsz;addEventListener('resize',()=>{clearTimeout(rsz);rsz=setTimeout(squeezeRun,250)});
   $('#flow').addEventListener('wheel',e=>{const f=$('#flow');if(f.classList.contains('vert'))return;
     if(Math.abs(e.deltaY)>Math.abs(e.deltaX)){f.scrollLeft-=e.deltaY;e.preventDefault()}},{passive:false});
   /* 26.11.2026: Ctrl+פלוס / Ctrl+מינוס מגדילים ומקטינים את האותיות גם בעריכה (גם כשהסמן בתוך הטקסט),
      לפי המקש הפיזי - עובד גם במקלדת עברית. Ctrl+0 נשאר "רווח לפני" של העורך. */
   window.addEventListener('keydown',e=>{
     if(!(e.ctrlKey||e.metaKey)||e.altKey)return;
     if(/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName))return;
     if(document.getElementById('tzv')&&document.getElementById('tzv').offsetParent)return;
     const up=e.code==='Equal'||e.code==='NumpadAdd'||e.key==='+'||e.key==='=';
     const dn=e.code==='Minus'||e.code==='NumpadSubtract'||e.key==='-';
     if(up||dn){fs(up?2:-2);e.preventDefault();e.stopPropagation()}},true);
   document.addEventListener('keydown',e=>{
     if(/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)||e.target.isContentEditable||e.target.closest('.modal'))return;
     if(e.key==='PageDown'||e.key===' '){goScreen(1);e.preventDefault()}
     if(e.key==='PageUp'){goScreen(-1);e.preventDefault()}
     if(e.ctrlKey&&e.key==='ArrowLeft'){goDaf(1);e.preventDefault()}
     if(e.ctrlKey&&e.key==='ArrowRight'){goDaf(-1);e.preventDefault()}
     if(e.key==='Escape')document.querySelectorAll('.panel').forEach(x=>x.classList.remove('open'))});
   /* קישור עמוק מדף ההגהה: p=מקטע, u=מזהה היחידה. היחידה מודגשת ונגללת אליה. */
   /* שינויי המבנה מוחלים על הנתונים לפני הרנדור הראשון, כדי שמפתחות
      הפסקאות שייקבעו בדף יהיו אלה שאחרי הפיצול. */
   applyStruct();
   const u0=params.get('u'), mn0=params.get('mn');
   if(mn0&&/^\d+-\d+$/.test(mn0)&&MBT.some(x=>x.p+'-'+x.n===mn0)){const e=MBT.find(x=>x.p+'-'+x.n===mn0);jump(mbPi(e.id),e.id)}
   else if(u0){let pi=0;D.pages.forEach((p,i)=>{if(p.units.some(x=>x.id==u0))pi=i});jump(pi,+u0)}
   else if(params.get('daf')){let pi=Math.max(0,dafIdx(params.get('daf')));render(dafSec(pi));toDaf(pi)}
   else render(+(params.get('p')||0));
   sqBadge();netInit();viewUi();
   /* פרומפט 79: חלון הפרקים של הרצף זז בגלילה */
   $('#flow').addEventListener('scroll',winSoon,{passive:true});addEventListener('scroll',winSoon,{passive:true});addEventListener('resize',winSoon);
   if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{barFit();barH()});barFit();barH();setTimeout(barFit,500);setTimeout(barFit,2000);addEventListener('load',()=>setTimeout(barFit,100));
  }
  /* =================== מצב עריכה למנהל ===================
     האתר סטטי ונבנה מחדש מן הוורד. עריכה כאן אינה נוגעת במקור: היא
     נשמרת במכשיר, נדחפת לקובץ תיקונים שבמאגר, מוחלת שם בבנייה הבאה
     על נתוני הדף, ונכנסת לוורד במעקב דרך הכלי היחיד שכותב לשם.

     העיגון אינו נשען על מספר הפסקה בלבד: לכל עריכה נשמרים גם הנוסח
     שהיה, הנוסח החדש, ציון הדף וכארבעים תווים מסביב. אם הפסקאות זזו
     בוורד, העריכה מאותרת מחדש באותו דף ועמוד לכל צד - ורק אם נמצאה
     התאמה אחת ויחידה. אחרת היא מוצגת בקול כ"תלושה" ואינה מוחלת, כדי
     ששינוי מבני בוורד לא יפזר עריכות על פסקאות זרות.

     כל ההשוואות נעשות על הטקסט הנקי - בלי כפתור "מקור", בלי תווית
     "משנה" ובלי סימון החיפוש. בלעדי זה נכנסה המילה "מקור" אל תוך
     הנוסח שנשלח לוורד. */
  /* מילת המנהל אינה בקוד הציבורי. היא נבדקת בנקודת הקליטה בלבד, והמכשיר
     שהקליד אותה מקבל אסימון מכשיר מוכר. */
  const AKEY='lg-admin', EKEY='lg-ed-'+SLUG, TKEY='lg-gh';
  const REPO='michaelFLEGG/leokmei-girsa', EDPATH='data/edits/'+SLUG+'.json';
  const CSTY=(D.sty&&D.sty.c)||[], PSTY=(D.sty&&D.sty.p)||[];
  const OKCLS=CSTY.map(x=>x[0]).concat(['mk']);     /* mk: מספר קטע, בא מן הוורד ואינו סגנון להחלה */
  const PCLS=PSTY.map(x=>x[0]).filter(Boolean);
  /* 13.11.2026: אותה עריכה נשמרה לפעמים פעמיים באותו רגע תחת שני מזהי מקום (מספר היחידה זז בין
     בניות), והדף החיל את שתיהן: "ב: כפול" בכתובות, אצל גולשים ובהדפסה. רשומה אחת לכל מפתח, ובין
     רשומות זהות באותו רגע (אותו t ואותו תוכן) נשארת האחרונה - או זו שכבר הוחלה. רשומות שונות באותו
     רגע נשמרות (איחוי ומחיקה באותה פעולה). זהה ל-dedupEdits בשרת ול-dedup ב-tools/cloud_word.py. */
  const EDSF=['op','kind','was','now','wasH','nowH','texts','resT','res','ps','psw','ins','where'];
  function edCSig(e){return (e.t||0)+'|'+JSON.stringify(EDSF.map(f=>e[f]===undefined?null:e[f]))}
  function edDedup(list){const byk=new Map(),nok=[];
    for(const e of list||[]){if(!e)continue;if(e.k==null){nok.push(e);continue}
      const o=byk.get(e.k);if(!o||(o.t||0)<=(e.t||0))byk.set(e.k,e)}
    const out=[],at=new Map();
    for(const e of [...byk.values(),...nok]){if(e.del){out.push(e);continue}
      const s=edCSig(e);
      if(at.has(s)){const j=at.get(s);if(!(out[j]._ap&&!e._ap))out[j]=e;continue}
      at.set(s,out.length);out.push(e)}
    return out}
  let ED=[]; try{ED=edDedup(JSON.parse(localStorage.getItem(EKEY)||'[]'))}catch(e){ED=[]}
  /* _ap = "הוחל על הנתונים בטעינה הזאת"; הסימון זמני ואינו נשמר בין טעינות */
  ED.forEach(e=>{delete e._ap;delete e._cur});
  /* עריכות שכבר נמצאו בבסיס (נקלטו בוורד, או נאפו לנתונים בבנייה) נרשמות במכשיר לפי המפתח
     והזמן שבאו בהם מנקודת הקליטה, ואינן נבדקות ואינן מוחלות שוב בכל כניסה. בבכורות 7,000 עריכות
     חזרו בכל סנכרון ונבדקו כולן מחדש (26.10.2026). הבסיס רק מתקדם: עריכה שכבר בו נשארת בו, ואם
     המחבר שינה אחר כך את הפסקה בוורד - הוורד קובע, וגם הבדיקה המלאה הייתה מוצאת אותה תלושה.
     עריכה חדשה של אותה פסקה באה בזמן אחר, ולכן נבדקת כרגיל. */
  const EDDK='lg-eddone-'+SLUG;
  let EDD=null,EDDT=null;
  function edDone(){
    if(!EDD){let o=null;try{o=JSON.parse(localStorage.getItem(EDDK)||'null')}catch(e){}
      EDD=(o&&o.v==='d2')?{v:'d2',s:new Set(o.s||[]),srv:o.srv||0}:{v:'d2',s:new Set(),srv:0}}
    return EDD}
  function edSig(e){return e._sig||(String(e.k)+'|'+(e.t||0))}
  function edDoneSave(){clearTimeout(EDDT);EDDT=setTimeout(()=>{try{if(PRNRO)return;const d=edDone();
    localStorage.setItem(EDDK,JSON.stringify({v:d.v,s:[...d.s].slice(-30000),srv:d.srv}))}catch(e){}},800)}
  let EDIT=false, EDSTAT={taken:0,lost:0}, EDTAKEN=0, EDWORD=0;
  /* מצב הצעה (מנה 2, 7.10.2026): מציע תיקון עובד באותו עורך בדיוק; כל פעולה נרשמת כהצעה ואינה מתפרסמת (suggest_edit.js) */
  let SUGM=false;
  function isAdmin(){try{return localStorage.getItem(AKEY)==='1'}catch(e){return false}}
  /* 7.11.2026: סימון שורות כפולות - למנהל בלבד, במסך בלבד. שתי שורות סמוכות כמעט זהות (אחת בנוסח ישן
     ואחת בחדש, או שורה שחוזרת גם בכותרת הצד): העליונה מסומנת באדום, כדי למחוק אותה. הסימון אינו
     משנה דבר בנתונים או בפריסה (outline), ואינו מופיע בהדפסה. */
  function dupNorm(t){return (t||'').replace(/[֑-ׇ]/g,'').replace(/[\s '"׳״\-–—.,:;!?()\[\]•·]/g,'')}
  function dupSim(a,b){
    if(a===b)return 1;
    const s=a.length<b.length?a:b,l=a.length<b.length?b:a;
    if(s.length>=6&&l.indexOf(s)>-1&&s.length/l.length>=.6)return .95;
    const g=x=>{const m=new Map();for(let i=0;i<x.length-1;i++){const k=x.substr(i,2);m.set(k,(m.get(k)||0)+1)}return m};
    const A=g(a),B=g(b);let n=0;A.forEach((v,k)=>{n+=Math.min(v,B.get(k)||0)});
    return 2*n/Math.max(1,(a.length-1)+(b.length-1))}
  let DUPT=0;
  function dupMark(){
    if(!isAdmin()||document.body.classList.contains('prn'))return;
    const f=document.getElementById('flow');if(!f)return;
    f.querySelectorAll('.dupmark').forEach(x=>{x.classList.remove('dupmark');x.removeAttribute('title')});
    const els=[...f.querySelectorAll('.row .anchor, .row .main p')];
    let pv=null,pt='',n=0;
    /* 18.11.2026 (מהירות): הנרמול והדמיון נשמרים במטמון לפי הנוסח - הסריקה רצה אחרי כל שינוי בדף, ועד כאן חישבה
       מחדש את כל פסקאות המסכת בכל פעם (יותר משנייה בשבת) */
    if(DUPN.size>60000)DUPN.clear();if(DUPS.size>60000)DUPS.clear();
    for(const el of els){const raw=el.textContent;let t=DUPN.get(raw);if(t===undefined){t=dupNorm(raw);DUPN.set(raw,t)}if(!t)continue;
      let sim=0;if(pv&&t.length>=6&&pt.length>=6){const kk=pt+'\u0001'+t;sim=DUPS.get(kk);if(sim===undefined){sim=dupSim(pt,t);DUPS.set(kk,sim)}}
      if(sim>=.86){pv.classList.add('dupmark');pv.title='שורה כפולה: מחק את השורה המסומנת';n++}
      pv=el;pt=t}
    window.__DUPS=n}
  const DUPN=new Map(),DUPS=new Map();
  function dupSoon(){clearTimeout(DUPT);DUPT=setTimeout(dupMark,700)}
  /* 18.11.2026: רק שינוי בתוך הטקסט (#flow) מפעיל את הסריקה, ולא כל שינוי בסרגל, בהודעות או בשעון */
  try{new MutationObserver(m=>{if(EDIT)return;for(const r of m){const t=r.target;if(t&&t.closest&&t.closest('#flow')||(t&&t.id==='flow')){dupSoon();return}}}).observe(document.documentElement,{childList:true,subtree:true})}catch(e){}
  function ghTok(){try{return localStorage.getItem(TKEY)||''}catch(e){return ''}}
  /* אצל לומד שאינו מנהל ED הוא שכבת התיקונים שהתקבלו (מנקודת הקליטה),
     והיא אינה נשמרת במכשיר */
  /* 17.11.2026 (נמצא בבדיקה, "עריכות שנעלמו ברענון"): דף ההדפסה (print=1) - גם המסגרת של מצב הדפוס - הוא אותו דף, ועד כאן
     גם הוא כתב את רשימת העריכות למכשיר: בטעינה, ובכל טעינה מחדש של המסגרת (מעבר פרק, השלם עימוד), הוא כתב את הרשימה
     שהייתה בידו - ישנה או ריקה - מעל הרשימה של דף המנהל. רענון אחרי זה איבד כל מה שטרם פורסם לשרת (והפרסום ביציאה
     מן הדף מדלג על רשימה גדולה). דף ההדפסה קורא בלבד: אינו כותב למכשיר ואינו שולח עריכות */
  const PRNRO=(()=>{try{return new URLSearchParams(location.search).get('print')==='1'}catch(e){return false}})();
  function saveED(){if(SUGM||PRNRO)return;if(typeof EDRO!=='undefined'&&EDRO)return;try{localStorage.setItem(EKEY,JSON.stringify(ED))}catch(e){}}
  /* plain: הטקסט שבמחרוזת HTML. טקסט בלי תגיות וישויות חוזר כמות שהוא (המנתח
     אינו משנה אותו); השאר מנותח פעם אחת ונשמר. בעבר נוצר אלמנט חדש ונותח
     HTML לכל מקום ולכל תיקון: עשרות אלפי ניתוחים בטעינה (11.10.2026). */
  const PLC=new Map();let PLD=null;
  /* 17.11.2026: השוואת נוסח בהחלה חוזרת של עריכות - רווחים (גם קשיחים) ורצפים נחשבים רווח אחד, והשוליים נחתכים, כמו
     _wn בבנייה. עד כאן הדפדפן השווה בדיוק: עריכה שנרשמה על "כר"י, " (רווח בסוף) לא נמצאה אחרי שהבנייה קיצצה את הרווח,
     נעשתה "תלושה" ונעלמה ברענון (ברכות ח:, איחוי "א. השלימו... ג. והזהרו" של מיכאל, 17.11) */
  const WN=s=>String(s==null?'':s).replace(/[\s\u00a0\u200e\u200f]+/g,' ').trim();
  const weq=(a,b)=>a===b||WN(a)===WN(b);
  function plain(h){
    if(h===null)return '';
    if(typeof h!=='string')h=String(h);
    /* 18.11.2026: גם מחרוזת בלי תגיות נשמרת במטמון - בדיקת הביטוי על כל פסקאות המסכת בכל בניית מקומות עלתה שנייה בשבת */
    let r=PLC.get(h);
    if(r!==undefined)return r;
    if(!/[<&\r\0]/.test(h)){if(PLC.size>250000)PLC.clear();PLC.set(h,h);return h}
    if(r===undefined){
      if(!PLD)PLD=document.createElement('div');
      PLD.innerHTML=h;r=PLD.textContent;
      if(PLC.size>250000)PLC.clear();
      PLC.set(h,r)}
    return r}

  /* ---- קריאה נקייה של אלמנט ניתן לעריכה ---- */
  function edClone(el){const d=el.cloneNode(true);
    d.querySelectorAll('.srcb,.mlabel,.bkx,.sksep').forEach(x=>x.remove());
    d.querySelectorAll('br.skb').forEach(x=>x.removeAttribute('class'));
    d.querySelectorAll('mark').forEach(m=>m.replaceWith(...m.childNodes));
    d.querySelectorAll('span.ltab,span.altab').forEach(m=>m.replaceWith(...m.childNodes));   /* טאב-לשמאל ויישור הדעה השנייה: בנתונים נשאר רק התו */
    return d}
  function txtOf(el){return edClone(el).textContent}
  /* פרומפט 102 (29.11.2026): כותרת צד משוכפלת. זהה ל-side_fix_seg שבבנייה. נקודה בין שני חלקים של ממש: חלקים זהים
     מתאחדים (עם נקודתיים אם היו), ושונים נשארים זה אחר זה. כותרת שכולה חזרה ("איבעיא איבעיא:") - פעם אחת. */
  function sideCore(t){return t.replace(/^\s*[א-ת]{1,2}\.\s*/,'').replace(/''|[״׳'`]/g,'"').replace(/[\s:]+$/,'').trim()}
  function sideFix(t,h){
    const parts=t.split(/\s*·\s*/).filter(x=>/[א-ת]/.test(x));
    if(parts.length>=2){const out=[],seen={};
      for(const x of parts){const c=sideCore(x);if(c in seen){if(/:\s*$/.test(x)&&!/:\s*$/.test(out[seen[c]]))out[seen[c]]=x.trim();continue}
        seen[c]=out.length;out.push(x.trim())}
      const nt=out.join(' ');
      let nh=h;
      if(h.indexOf('<')<0)nh=nt.replace(/&/g,'&amp;').replace(/</g,'&lt;');
      else{const hp=h.split(/\s*·\s*/);const ho=[],hs={};
        for(const x of hp){const xt=x.replace(/<[^>]+>/g,'');if(!/[א-ת]/.test(xt))continue;const c=sideCore(xt);if(c in hs)continue;hs[c]=1;ho.push(x.trim())}
        nh=ho.join(' ')}
      return [nt,nh]}
    const w=t.trim().split(/\s+/);
    if(w.length>=2){const ww=w.map(x=>x.replace(/:+$/,''));
      for(let k=1;k<=ww.length/2;k++){if(ww.length%k)continue;const u=ww.slice(0,k);let ok=true;
        for(let i=k;i<ww.length;i++)if(ww[i]!==u[i%k]){ok=false;break}
        if(ok){const nt=u.join(' ')+(w.some(x=>/:$/.test(x))?':':'');
          return [nt,h.indexOf('<')<0?nt.replace(/&/g,'&amp;').replace(/</g,'&lt;'):h]}}}
    return [t,h]}
  /* השוואה בלי ניקוד. במשנה, הטקסט שעל המסך מגיע משכבת הניקוד ואילו
     התיקון נרשם על נוסח הוורד; בלי הנרמול הזה תיקון של משנה פשוט לא
     היה נראה אחרי היציאה ממצב עריכה - ובשקט. */
  function nonik(t){return (t||'').replace(/[֑-ׇ]/g,'')}
  function edSan(root){
    /* רק סגנונות התו שבמפה נשארים. כל תגית אחרת מוסרת והטקסט נשמר.
       כפתור "מקור" ותווית "משנה" אינם טקסט של הספר אלא ריהוט של הדף,
       ולכן הם נשארים שלמים: בלעדי החרגה זו פורק הכפתור והמילה "מקור"
       נכנסה אל תוך נוסח הפסקה שנשלח לוורד. */
    [...root.querySelectorAll('*')].forEach(n=>{
      if(!n.isConnected||(n.closest&&n.closest('.srcb,.mlabel,.bkx')))return;
      const tag=n.tagName.toLowerCase();
      const lt=(tag==='span'&&(n.classList.contains('ltab')||n.classList.contains('altab')));
      if(!lt)n.removeAttribute('style');
      const ok=lt||(tag==='i'&&n.classList.length===1&&OKCLS.indexOf(n.className)>-1)||
               (tag==='b'&&!n.className);
      if(!ok)n.replaceWith(...n.childNodes)});
    root.normalize();return root}
  function htmlOf(el){return edSan(edClone(el)).innerHTML}
  function setHTML(el,h){const b=el.querySelector('.srcb');
    el.innerHTML=LTX(h); if(b)el.appendChild(b)}
  /* מחלקת הפסקה, בלי מחלקות המרווח שנגזרו מוורד (b0-b4 / a0-a4) */
  /* נושא משנה וד"ה משנה הם סגנון פסקה בוורד ומוצגים כ-div. הם נספרים כסגנון
     הפסקה ('nose'/'dh'), כדי שהחזרתם לגוף תירשם כשינוי סגנון פסקה. */
  function pcls(el){const c=[...el.classList].filter(c=>PCLS.indexOf(c)>-1);
    if(el.tagName==='DIV')['nose','dh'].forEach(k=>{if(el.classList.contains(k)&&c.indexOf(k)<0)c.push(k)});
    return c.join(' ')}
  function isHeadEl(el){return !!el&&el.tagName==='DIV'&&(el.classList.contains('nose')||el.classList.contains('dh'))}
  function isTxt(el){return !!el&&(el.tagName==='P'||(el.tagName==='DIV'&&el.classList.contains('main')))}
  function headTo(el,kinds){const row=el.closest('.row');
    ['nose','dh'].forEach(k=>{const on=kinds.indexOf(k)>-1;el.classList.toggle(k,on);if(row)row.classList.toggle(k,on)})}

  /* כל המקומות הניתנים לעריכה, בכל המסכת, באותו סדר שבו הם מסומנים בדף */
  function slots(){const out=[];
    D.pages.forEach((p,pi)=>p.units.forEach(u=>{
      const add=(kk,h)=>out.push({pi,daf:p.daf,k:'u'+u.id+kk,t:plain(h)});
      if(u.k==='u'){ if(u.a)add('.0',u.a);
        u.l.forEach((l,i)=>add('.'+(i+1),l[1])); }
      else if(u.k==='m'){ u.l.forEach((l,i)=>add('.'+(i+1),l[1])); if(u.mbw)add('.mb',u.mbw); }
      else if(u.k==='dh'||u.k==='nose'){ add('.0',u.a); }
      if(u.k!=='u'&&u.w)add('.w',u.w);
    }));
    return out}
  /* גרסת הנתונים (26.10.2026): כל שינוי בנתוני המסכת מאפס את SLOTS או עובר
     ב-dataSet, ולכן שניהם מעלים את DV. מי שמחשב דבר על פני כל המסכת (איתור
     ממצאי הסקירה, נקודות הנוסחאות, תור ההצעות) שומר את התוצאה לפי DV ואינו
     מחשב שוב כשהטקסט לא השתנה. SLOTS הוא מאפיין של window ולא let, כדי
     שכל "SLOTS=null" בכל קובץ (גם ב-x.js) יעבור דרך המונה. */
  let SLOTK=null, DV=1, SLOTS0=null, DVN=0;
  /* מי שצריך לדעת שהטקסט השתנה (הסקירה, הנוסחאות) מאזין לאירוע lg-dv: הודעה אחת אחרי סבב השינויים */
  function dvBump(){DV++;if(!DVN){DVN=1;setTimeout(()=>{DVN=0;try{document.dispatchEvent(new Event('lg-dv'))}catch(e){}},0)}}
  Object.defineProperty(window,'SLOTS',{configurable:true,get(){return SLOTS0},set(v){if(v===null)dvBump();SLOTS0=v}});
  /* אינדקס המקומות לפי מפתח; נבנה מחדש אוטומטית כש-SLOTS הוחלף */
  function slotIdx(){if(!SLOTS)SLOTS=slots();
    if(!SLOTK||SLOTK.src!==SLOTS){const m=new Map();for(const s of SLOTS)if(!m.has(s.k))m.set(s.k,s);SLOTK={src:SLOTS,m}}
    return SLOTK.m}
  /* עדכון מקום אחד במקום, אחרי תיקון טקסט שהוחל על הנתונים: אין צורך
     לחשב מחדש את כל מקומות המסכת (היה ריבועי: תיקונים x כל המקומות). */
  function slotPut(k,h){if(!SLOTS)return;const s=slotIdx().get(k);if(s)s.t=plain(h)}
  const DKC=new Map();
  function dafKey(d){if(!d)return null;let r=DKC.get(d);if(r===undefined){r=dafKey0(d);DKC.set(d,r)}return r}
  function dafKey0(d){const V={'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,'ל':30,'מ':40,'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400};
    const t=d.trim();const am=t.endsWith(':')?1:0;let n=0;
    for(const c of t.replace(/[.:"'׳״]/g,''))n+=V[c]||0;return n?n*2+am:null}

  /* מאתר את המקום של עריכה. מחזיר מפתח, או null אם היא תלושה. */
  /* 18.11.2026 (מהירות): חלון המקומות של דף ושכניו נשלף ממפתח לפי דף, ולא בסינון כל מקומות המסכת לכל עריכה.
     התוצאה זהה (אותם מקומות, באותו סדר). */
  let SWIN=null;
  function slotWin(daf){
    if(!SLOTS)SLOTS=slots();
    const k0=dafKey(daf);if(k0===null)return SLOTS;
    if(!SWIN||SWIN.src!==SLOTS){const m=new Map(),nul=[];
      SLOTS.forEach((s,i)=>{const k=dafKey(s.daf);if(k===null)nul.push(i);else{let a=m.get(k);if(!a)m.set(k,a=[]);a.push(i)}});
      SWIN={src:SLOTS,m,nul}}
    const ix=SWIN.nul.concat(SWIN.m.get(k0-1)||[],SWIN.m.get(k0)||[],SWIN.m.get(k0+1)||[]).sort((a,b)=>a-b);
    return ix.map(i=>SLOTS[i])}
  function locate(e){
    if(!SLOTS)SLOTS=slots();
    const wants=[e.was,e.now].concat(e._cur!==undefined?[e._cur]:[]);
    /* פרומפט 43 (15.11.2026): מפתח קפוא (u12.3~<זמן>) - בשחזור לפי סדר הזמן המקום המקורי שלו הוא עדיין המקום הנכון,
       ושם הוא נבדק קודם (בתנאי שהנוסח תואם). בלי זה תיקון של שורה קצרה שחוזרת בדף ("והך:", "ר"א:") נשאר "תלוש",
       ואחרי שינוי מבנה נשארה כותרת ישנה כשורה ונעלמה השורה שאושרה */
    const bk=String(e.k||'').split('~')[0];
    const byKey=slotIdx().get(e.k)||(bk!==e.k?slotIdx().get(bk):null);
    /* פרומפט 112 (6.12.2026): מפתח שמצביע לדף רחוק (יותר משני דפים) אינו מקומה של העריכה - כמו בבנייה */
    const kd0=dafKey(e.daf),kd1=byKey?dafKey(byKey.daf):null;
    if(byKey&&wants.indexOf(byKey.t)>-1&&(kd0===null||kd1===null||Math.abs(kd0-kd1)<=4))return byKey.k;
    const win=slotWin(e.daf);
    for(const want of wants){
      let hits=win.filter(s=>s.t===want);
      /* כמה מקומות באותו נוסח: ההקשר (השורה שלפני ושאחרי) מכריע, אם נרשם */
      if(hits.length>1&&e.ctx&&(e.ctx.b||e.ctx.a)){const ix=new Map(SLOTS.map((s,i)=>[s,i]));
        hits=hits.filter(s=>{const i=ix.get(s),p=SLOTS[i-1],n=SLOTS[i+1];
          return (!e.ctx.b||(p&&p.t.slice(-40)===e.ctx.b))&&(!e.ctx.a||(n&&n.t.slice(0,40)===e.ctx.a))})}
      if(hits.length===1)return hits[0].k;
    }
    /* אותו נוסח בלי הבדלי רווחים (ראה WN) - רק כשיש התאמה אחת */
    for(const want of wants){const w=WN(want);if(!w)continue;
      const hits=win.filter(s=>WNC(s.t)===w);if(hits.length===1)return hits[0].k}
    return null}

  /* פרומפט 77 (22.11.2026), שומר תיבת המשנה בדפדפן: עריכה שמחליפה שורה בתיבת משנה בנוסח של שורה אחרת
     שכבר נמצאת באותו דף (וכמעט בלי מילים משותפות לנוסח הקודם) היא סימן ל"מחוץ לאחד" אחרי שינוי מבנה, כמו
     בשבת ק. (ברייתא "מבוי ששוה" נכתבה לתוך משנה ג). היא אינה נכתבת: לא בהקלדה, ולא בהחלה מן השרת (תלושה, ונרשמת). */
  function mgSusp(k,was,now,daf){
    const m=/^u(\d+)\.(\d+)$/.exec(k||'');if(!m||+m[2]<1||!now||now===was)return false;
    const u=unitById(+m[1]);if(!u||u.k!=='m')return false;
    const W=x=>new Set(nonik(x||'').replace(/[^\u05d0-\u05ea\s]/g,' ').split(/\s+/).filter(Boolean));
    const a=W(was),b=W(now);let inter=0;for(const x of b)if(a.has(x))inter++;
    const uni=new Set([...a,...b]).size;if(uni&&inter/uni>=0.5)return false;
    const wn=WN(now);if(!wn)return false;
    return slotWin(daf).some(s=>s.k!==k&&WNC(s.t)===wn)}
  function spliceLocate(e){
    const w=WN(e.was);if(!w||w.length<8||e.now===undefined)return null;
    if(!SLOTS)SLOTS=slots();
    const win=slotWin(e.daf);
    const hits=[];for(const s of win){const t=WNC(s.t);if(t===w||t.length<=w.length)continue;
      if(t.startsWith(w))hits.push([s,1]);else if(t.endsWith(w))hits.push([s,0])}
    if(hits.length!==1)return null;
    const [s,pre]=hits[0],d=document.createElement('div');d.innerHTML=dataHtml(s.k);
    const raw=d.textContent;let cut=-1;
    if(pre){for(let i=1;i<=raw.length;i++)if(WN(raw.slice(0,i))===w){cut=i;break}}
    else{for(let j=raw.length-1;j>=0;j--)if(WN(raw.slice(j))===w){cut=j;break}}
    if(cut<0)return null;
    const tw=document.createTreeWalker(d,NodeFilter.SHOW_TEXT);let n,acc=0,node=null,off=0;
    while((n=tw.nextNode())){const L=n.nodeValue.length;if(acc+L>=cut){node=n;off=cut-acc;break}acc+=L}
    if(!node)return null;
    const r=document.createRange();
    if(pre){r.setStart(node,off);r.setEnd(d,d.childNodes.length)}else{r.setStart(d,0);r.setEnd(node,off)}
    const box=document.createElement('div');box.appendChild(r.cloneContents());
    const rest=box.innerHTML,nowH=e.nowH!==undefined?e.nowH:esc(e.now);
    const ws=x=>/(\s|&nbsp;)$/.test(x),wsS=x=>/^(\s|&nbsp;)/.test(x);
    const h=pre?nowH+(ws(nowH)||wsS(rest)?'':' ')+rest:rest+(ws(rest)||wsS(nowH)?'':' ')+nowH;
    return {k:s.k,h}}
  /* ---- מודל הנתונים ----
     הדף נבנה מ-D, וכל עריכה מוחלת עליו - לא רק על ה-DOM. כך פעולה חדשה
     (פיצול, איחוי, כותרת צד) נשענת על הנוסח שאחרי התיקון הממתין, ולא על
     הנוסח שבוורד: אין עוד "תיקון שטרם נקלט חוסם את הפעולה". */
  /* היחידה לפי מזהה, מאינדקס שנבנה פעם אחת. רשומה שהמבנה זז ממנה (פיצול,
     איחוי, שחזור) נבדקת בכל שליפה, ואינדקס שאינו תואם נבנה מחדש: כך אין
     מעבר על כל המסכת לכל תיקון (7,000 תיקונים בטעינה). */
  let UIX=null;
  function unitById(id){
    let r=UIX&&UIX.get(id);
    if(r&&D.pages[r.pi]===r.p&&r.p.units.indexOf(r.u)>-1&&r.u.id===id)return r.u;
    UIX=new Map();D.pages.forEach((p,pi)=>p.units.forEach(u=>{if(!UIX.has(u.id))UIX.set(u.id,{u,p,pi})}));
    r=UIX.get(id);return r?r.u:null}
  function dataSet(k,h){
    const m=/^u(\d+)\.(\d+|w|mb)$/.exec(k||'');if(!m)return false;
    const id=+m[1];dvBump();
    {const u=unitById(id);
      if(!u)return false;
      if(m[2]==='w'){u.w=h;delete u.lv;return true}
      if(m[2]==='mb'){u.mbw=h;const mm=/^\s*משנה\s+([א-ת"׳']{1,4})/.exec(plain(h));if(mm&&HD.num(mm[1]))u.mbn=HD.num(mm[1]);return true}
      const n=+m[2];
      if(n===0){if(u.k==='u'||u.k==='dh'||u.k==='nose'){u.a=h;delete u.lv;delete u.av;return true}return false}
      if(u.l&&u.l[n-1]){u.l[n-1][1]=h;delete u.lv;return true}
      return false}
    return false}
  /* ה-HTML של מקום בנתונים (לבדיקה אם עריכת סגנון תו כבר בוורד: הטקסט
     זהה גם כשרק הסגנון השתנה) */
  function dataHtml(k){
    const m=/^u(\d+)\.(\d+|w|mb)$/.exec(k||'');if(!m)return null;
    const id=+m[1];
    {const u=unitById(id);if(!u)return null;
      if(m[2]==='w')return u.w||'';
      if(m[2]==='mb')return u.mbw||'';
      const n=+m[2];
      if(n===0)return u.a||'';
      return u.l&&u.l[n-1]?u.l[n-1][1]:null}
    return null}
  function normH(h){const d=document.createElement('div');d.innerHTML=h||'';return d.innerHTML}
  /* האם סגנון הפסקה שבנתונים כבר הוא הסגנון שהעריכה קובעת (מחלקות הסגנון בלבד, בלי המרווח).
     בלעדי זה עריכה שקבעה סגנון פסקה לא נחשבה לעולם "כבר בוורד", והוחלה מחדש בכל כניסה:
     834 מתוך 891 העריכות שהוחלו בבכורות כבר היו בבסיס (26.10.2026). */
  function psSame(k,ps){
    const m=/^u(\d+)\.(\d+)$/.exec(k||'');if(!m||+m[2]<1)return false;
    const u=unitById(+m[1]);if(!u||!u.l||!u.l[+m[2]-1])return false;
    const f=x=>(x||'').split(' ').filter(c=>c&&PCLS.indexOf(c)>-1).sort().join(' ');
    return f(u.l[+m[2]-1][0])===f(ps)}
  /* סגנון פסקה בנתונים: מחליף את מחלקות הסגנון, ושומר את מחלקות המרווח
     (b0-b4 / a0-a4) - כמו הבנייה בצד השרת */
  function dataCls(k,ps){
    const m=/^u(\d+)\.(\d+)$/.exec(k||'');if(!m||+m[2]<1)return false;
    const id=+m[1];dvBump();
    for(const p of D.pages)for(const u of p.units){
      if(u.id!==id||!u.l||!u.l[+m[2]-1])continue;
      let keep=(u.l[+m[2]-1][0]||'').split(' ').filter(c=>c.length===2&&'ba'.indexOf(c[0])>-1&&/\d/.test(c[1])).join(' ');
      /* "רווח לפני" הוא חצי שורה; הסרתו מחזירה לאפס */
      if((ps||'').split(' ').indexOf('mu')>-1)keep='b0 a0';   /* מעוין (פרומפט 53): בלי רווח לפני */
      else if((ps||'').split(' ').indexOf('sp')>-1)keep='b1 a0';
      else if((u.l[+m[2]-1][0]||'').split(' ').indexOf('sp')>-1)keep='b0 a0';
      u.l[+m[2]-1][0]=((ps||'')+' '+keep).trim();delete u.lv;return true}
    return false}
  /* תיקון טקסט שקיים כבר, ואחריו נעשה שינוי מבנה באותה פסקה: הוא
     "קופא". מפתחו משתנה כדי שהקלדה נוספת בפסקה תיצור תיקון חדש (שנקודת
     המוצא שלו היא הנוסח המתוקן), והסדר בין התיקונים נשמר בשחזור. */
  function freezeEdits(texts){
    for(const x of ED){
      if(x.op==='struct'||x.fz||x.lost||String(x.k).indexOf('~')>-1)continue;
      if(texts.indexOf(x.now)<0)continue;
      tomb(x.k);x.k=x.k+'~'+x.t;x.fz=1}}

  /* מסמן כל מקום שניתן לעריכה, ומחיל את מה שנשמר.
     בתצוגת ספר לא מסמנים: שם יחידה ארוכה מתחלקת בין גיליונות, ושני
     חלקיה היו נושאים את אותו מפתח בדיוק. */
  function markEditable(){
    const f=$('#flow');
    if(f.classList.contains('book'))return;
    f.querySelectorAll('.row').forEach(row=>{
      const id=row.id;if(!id)return;
      /* חלון שיושב במסילה של כותרת אינו הכותרת עצמה, ולכן הוא נושא
         מפתח משלו. בלעדי זה היו שני אלמנטים באותו מפתח, ועריכת כותרת
         היתה נופלת על החלון. */
      const a=row.querySelector('.anchor');
      if(a)a.dataset.ek=id+(row.classList.contains('u')?'.0':'.w');
      const m=row.querySelector('.main');
      if(!m)return;
      const ps=m.querySelectorAll('p');
      /* חציצה שבתוך משנה אינה טקסט לעריכה */
      if(ps.length)ps.forEach((x,i)=>{if(!x.classList.contains('hatz'))x.dataset.ek=id+'.'+(i+1)});
      else if(m.classList.contains('dh')||m.classList.contains('nose'))m.dataset.ek=id+'.0';
    });
    /* הכפתור יושב בתוך הפסקה הנערכת. בלי הסימון הזה מחיקה אחת אחורה
       בסוף הפסקה היתה מוחקת אותו. */
    f.querySelectorAll('.srcb,.mlabel,.bkx').forEach(x=>x.setAttribute('contenteditable','false'))}
  /* שלב ה-DOM: הנתונים כבר נושאים את העריכות (applyStruct), ובשלב הזה
     רק מסמנים את הפסקאות שנערכו ומחילים מה שאינו שמור בנתונים (כותרת
     שהוחזרה לגוף). לא נכתב כאן טקסט. */
  function applyEdits(root){
    if(!ED.length)return;
    const f=root||$('#flow');
    let lost=0,EM=null;
    for(const e of ED){
      if(e.lost)lost++;
      if(e.op==='struct'||e.lost||!e._ap)continue;
      /* 18.11.2026: מפה אחת של כל המקומות במקום חיפוש בכל הדף לכל עריכה (2.6 שניות בשבת) */
      if(!EM){EM=new Map();for(const x of f.querySelectorAll('[data-ek]'))if(!EM.has(x.dataset.ek))EM.set(x.dataset.ek,x)}
      const el=EM.get(String(e.k));
      if(!el)continue;
      if(e.ps!==undefined&&isHeadEl(el))headTo(el,[]);
      el.dataset.edited='1'}
    EDSTAT={taken:EDTAKEN,lost};
    if($('#edn'))$('#edn').textContent=ED.length}

  function ctxOf(el){
    const rows=[...$('#flow').querySelectorAll('.main p, .main.dh, .main.nose, .anchor')];
    const i=rows.indexOf(el);
    return {b:(i>0?txtOf(rows[i-1]):'').slice(-40),a:(i>=0&&i<rows.length-1?txtOf(rows[i+1]):'').slice(0,40)}}

  /* ---- לכידת מצבו של אלמנט אחרי עריכה ----
     נקודת המוצא נרשמת לכל מקום ניתן לעריכה ברגע הכניסה למצב עריכה,
     ולא באירוע המיקוד: מיקוד אינו מובטח (מגע בטאבלט, שינוי סגנון
     בסרגל, הדבקה) ובלעדיו נערך טקסט בלי שתישמר נקודת החזרה. אם
     המקום כבר נערך בעבר, נקודת המוצא היא הנוסח המקורי שנשמר
     בעריכה - ולא הנוסח המתוקן שעל המסך. בלעדי זה היה "הנוסח שהיה"
     שנשלח לוורד מתאר טקסט שאינו קיים בו. */
  function edBase(el,byk){
    /* byk: מפה ממפתח לעריכה, נבנית פעם אחת בכניסה למצב עריכה (18.11.2026: עד כאן נסרקה כל רשימת העריכות לכל פסקה) */
    const e=byk?byk.get(el.dataset.ek):ED.find(x=>x.k===el.dataset.ek);
    el.__was=e?e.was:txtOf(el);
    el.__wasH=e?(e.wasH!==undefined?e.wasH:htmlOf(el)):htmlOf(el);
    el.__wasP=(e&&e.wasP!==undefined)?e.wasP:pcls(el)}
  function edFocus(ev){const el=ev.target.closest&&ev.target.closest('[contenteditable]');
    if(el&&el.__was===undefined)edBase(el)}
  function edBlur(ev){if(typeof PBUSY!=='undefined'&&PBUSY)return;
    const el=ev.target.closest&&ev.target.closest('[contenteditable]');if(el)capture(el)}
  function capture(el){
    if(!el.isConnected)return;      /* שורה שהוחלפה בינתיים (פיצול, איחוי) - אין מה ללכוד */
    if(el.__was===undefined)edBase(el);
    edSan(el);
    if(hrepCapture(el))return;
    if(pinCapture(el))return;       /* פסקה חדשה מ-Enter: נרשמת ברשומת הוספה, לא כתיקון טקסט */
    let now=txtOf(el), nowH=htmlOf(el); const nowP=pcls(el);
    /* פרומפט 102: שומר בשמירת כותרת צד - "איבעיא · איבעיא" או "איבעיא איבעיא:" אינם נשמרים ככותרת. */
    if(el.classList.contains('anchor')){const fx=sideFix(now,nowH);now=fx[0];nowH=fx[1]}
    const was=el.__was, wasH=el.__wasH, wasP=el.__wasP;
    const same=(now===was&&nowH===wasH&&nowP===wasP);
    const k=el.dataset.ek;const row=el.closest('.row');
    const daf=(()=>{let r=row;while(r){const d=r.querySelector('.dafmark');if(d)return d.dataset.daf||d.textContent;r=r.previousElementSibling}return ''})();
    const old=ED.find(x=>x.k===k);
    if(!same&&mgSusp(k,old?old.was:was,now,daf)){
      flash('השורה בתיבת המשנה לא נשמרה: הנוסח החדש הוא של שורה אחרת בדף. בדוק ונסה שוב.');
      const dh=dataHtml(k);if(dh!=null)setHTML(el,dh);return}
    if(same){
      if(old){ED=ED.filter(x=>x!==old);delete el.dataset.edited}
    }else if(old){
      if(old.wasP===undefined)old.wasP=wasP;
      old.now=now;old.nowH=nowH;old.t=Date.now();old.pub=0;
      if(nowP!==old.wasP){old.ps=nowP;old.psw=wsty(nowP)} else {delete old.ps;delete old.psw}
      if(now===old.was&&nowH===old.wasH&&old.ps===undefined){
        ED=ED.filter(x=>x!==old);delete el.dataset.edited}
      else el.dataset.edited='1';
    }else{
      const e={k,was,now,wasH,nowH,wasP,daf,ctx:ctxOf(el),t:Date.now(),pub:0};
      if(nowP!==wasP){e.ps=nowP;e.psw=wsty(nowP)}
      ED.push(e);el.dataset.edited='1';
    }
    /* הנתונים עוקבים אחרי המסך: שינוי המבנה הבא (פיצול, כותרת צד) נשען
       על הנוסח שאחרי התיקון, גם כשהוא טרם נקלט בוורד */
    if(!same||old){
      dataSet(k,nowH);
      if(el.tagName==='P'&&(nowP!==wasP||(old&&old.ps!==undefined)))dataCls(k,nowP);
      SLOTS=null;
      const cu=ED.find(x=>x.k===k);if(cu){cu._ap=1;cu._cur=cu.now}
    }
    saveED();if($('#edn'))$('#edn').textContent=ED.length;drawEd();pubSoon();syncSoon();ltFitSoon()}
  let CAPT=null;
  /* אחרי הקלדה, ובזמן מנוחה בלבד: הקליטה, ואיחוי השורות של הפסקה
     ושל שכנתה - לא של כל הפרק */
  function captureSoon(el){clearTimeout(CAPT);CAPT=setTimeout(()=>{
    capture(el);
    const r=el.closest&&el.closest('.row');
    if(r)squeezeRows([r,r.previousElementSibling,r.nextElementSibling].filter(x=>x&&x.classList&&x.classList.contains('row')))},700)}

  /* =================== Enter: פסקה חדשה (6.10.2026) ===================
     Enter בסוף פסקה פותח פסקה ריקה מתחתיה, בתחילתה - מעליה, ובאמצעה
     מפצל, בדיוק כמו בוורד. פסקה ריקה היא רק מצב עבודה (PH): היא אינה
     נרשמת ואינה נשלחת לשום מקום, ואם נשארה ריקה היא נעלמת בשקט בטעינה
     הבאה. ברגע שנכתב בה טקסט היא נרשמת ברשומת הוספה אחת (ins=1): הנוסח
     של הפסקה הסמוכה לפני ולא את ההוספה, ואחריהן שתי הפסקאות. המשך
     ההקלדה באותה פסקה מעדכן את אותה רשומה (PINS) ולא יוצר תיקון נפרד,
     כדי שהוורד יקבל פסקה אחת עם הטקסט הסופי. */
  const PH=new WeakMap(), PINS=new WeakMap();
  const spaceCls=c=>(c||'').split(' ').filter(x=>x.length===2&&'ba'.indexOf(x[0])>-1&&/\d/.test(x[1])).join(' ');
  function pinEntry(el){
    const k=el&&el.dataset&&el.dataset.ek||'';const m=k.match(/^u(\d+)\.(\d+)$/);
    if(!m||+m[2]<1)return null;
    for(const o of unitsAll())if(o.u.id===+m[1]&&o.u.l[+m[2]-1])return {ent:o.u.l[+m[2]-1],u:o.u,i:+m[2]-1,pi:o.pi};
    return null}
  function pinCapture(el){
    const h=pinEntry(el);if(!h)return false;
    const ph=PH.get(h.ent), pn=PINS.get(h.ent);
    if(!ph&&!pn)return false;
    const nowH=htmlOf(el), nowT=txtOf(el), nowP=pcls(el);
    h.ent[1]=nowH;
    if(el.tagName==='P'&&!ph&&!pn.head||el.tagName==='P'&&ph&&!ph.head)h.ent[0]=((nowP||'')+' '+spaceCls(h.ent[0])).trim()||h.ent[0];
    delete h.u.lv;SLOTS=null;
    if(ph){
      if(!nowT.trim())return true;                 /* עדיין ריקה: מצב עבודה בלבד */
      const head=!!ph.head, before=ph.where==='before', A=ph.a;
      const aT=head?plain(ph.head.a):plain(A[1]);
      freezeEdits([aT]);
      const aRow=head?[ph.head.k,ph.head.a]:[A[0],A[1]];
      const nRow=[h.ent[0],nowH];
      const se={op:'struct',kind:head?'hsplit':'split',ins:1,where:ph.where,texts:[aT],
        res:before?[nRow,aRow]:[aRow,nRow],resT:before?[nowT,aT]:[aT,nowT],
        psw:wsty(head?'':nowP),daf:ph.daf,t:head?h.u.id:Date.now(),pub:0,_ap:1};
      ED.push(se);PH.delete(h.ent);PINS.set(h.ent,{se,a:A,head:ph.head});
      saveED();drawEd();pubSoon();syncSoon();return true}
    /* פסקה שכבר נרשמה: מעדכנים את הרשומה שלה */
    const se=pn.se, idx=se.where==='before'?0:1;
    if(!nowT.trim()){                              /* נמחק כל הטקסט: חוזרת להיות פסקה ריקה */
      const i=ED.indexOf(se);if(i>-1){edKeys();tomb(se.k);ED.splice(i,1)}
      PINS.delete(h.ent);
      PH.set(h.ent,{a:pn.a,head:pn.head,where:se.where,daf:se.daf});
      saveED();drawEd();pubSoon();return true}
    se.res[idx]=[h.ent[0],nowH];se.resT[idx]=nowT;se.pub=0;
    if(se.kind!=='hsplit')se.psw=wsty(nowP);
    saveED();pubSoon();return true}
  function phInfo(el){const h=pinEntry(el);return h?PH.get(h.ent):null}
  /* פסקה ריקה שנמחקה (Backspace/Delete) - נעלמת, והסמן חוזר לסמוכה */
  function phRemove(el){
    const h=pinEntry(el);if(!h)return false;
    const ph=PH.get(h.ent);if(!ph)return false;
    const snp=[snapOf(h.pi)];
    h.u.l.splice(h.i,1);PH.delete(h.ent);
    let key,off=0;
    if(ph.head){key='u'+ph.head.id+'.0';off=plain(ph.head.a).length}
    else if(ph.where==='before'){key='u'+h.u.id+'.'+(h.i+1)}
    else{key='u'+h.u.id+'.'+h.i;off=plain(ph.a[1]).length}
    if(!h.u.l.length){const us=D.pages[h.pi].units;us.splice(us.indexOf(h.u),1)}
    delete h.u.lv;SLOTS=null;
    reflow(key,off,snp);return true}
  function newParaP(el,where){
    const h=pinEntry(el);if(!h)return false;
    clearTimeout(CAPT);capture(el);
    const A=h.u.l[h.i];
    const snp=[snapOf(h.pi)];const usnap=JSON.stringify(D.pages[h.pi].units);
    const N=[where==='after'?(spaceCls(A[0])||'b0 a0'):A[0],''];
    h.u.l.splice(where==='after'?h.i+1:h.i,0,N);
    PH.set(N,{a:A,head:null,where,daf:dafOf(el)});
    delete h.u.lv;SLOTS=null;
    UNDO.length=0;UNDO.push({e:null,snaps:[{pi:h.pi,snap:usnap}],key:'u'+h.u.id+'.'+(h.i+1),t:Date.now()});
    reflow('u'+h.u.id+'.'+(where==='after'?h.i+2:h.i+1),0,snp);
    return true}
  function newParaHead(el,where){
    const hd=hostOf(el);if(!hd||hd.kind!=='head')return false;
    clearTimeout(CAPT);capture(el);
    if(where==='before'){
      /* מעל כותרת: פסקה חדשה בסוף מה שלפניה */
      const up=neighbor(hd,-1);
      if(up&&up.kind==='p'&&up.pi===hd.pi){
        const pe=document.querySelector('[data-ek="'+hKey(up)+'"]');
        if(pe)return newParaP(pe,'after')}
      return false}
    const snp=[snapOf(hd.pi)];const usnap=JSON.stringify(D.pages[hd.pi].units);
    const nu={k:'u',a:'',l:[['b0 a0','']],id:Date.now()};
    if(hd.u.ref)nu.ref=hd.u.ref;
    const us=D.pages[hd.pi].units;us.splice(us.indexOf(hd.u)+1,0,nu);
    PH.set(nu.l[0],{a:null,head:hd.u,where:'after',daf:dafOf(el)});
    SLOTS=null;
    UNDO.length=0;UNDO.push({e:null,snaps:[{pi:hd.pi,snap:usnap}],key:hKey(hd),t:Date.now()});
    reflow('u'+nu.id+'.1',0,snp);
    return true}

  /* =================== ו2 ג-ד: פיצול פסקה ואיחויה ===================
     Enter מפצל פסקה לשתיים באותו סגנון; מחיקה אחורה בראש פסקה מאחדת
     אותה עם הקודמת. שתי הפעולות אינן עריכת טקסט אלא שינוי מבנה, ולכן
     הן נרשמות ברשומה משלהן ומוחלות על הנתונים עצמם (D) ולא על ה-DOM:
     בלעדי זה היו מפתחות הפסקאות שאחרי הפיצול זזים באחד, וכל תיקון
     שנרשם עליהן היה נופל על פסקה שכנה.

     העיגון אינו מספר הפסקה אלא הטקסט עצמו: הרשומה נושאת את נוסח
     הפסקאות לפני הפעולה ואת נוסחן אחריה, והאיתור דורש התאמה אחת
     ויחידה ברצף פסקאות סמוכות באותה יחידה. אם הנוסח זז בוורד -
     הפעולה אינה מוחלת, ונאמרת בקול כ"תלושה". */
  function unitsAll(){const out=[];
    D.pages.forEach((p,pi)=>p.units.forEach(u=>{if(u.k==='u'||u.k==='m')out.push({u,pi,daf:p.daf})}));
    return out}
  /* מאתר רצף פסקאות סמוכות ביחידה אחת שנוסחן הוא texts. דורש ייחוד. */
  /* 18.11.2026 (מהירות): הנוסח המנורמל של כל פסקה נשמר, במקום ביטוי רגולרי על כל פסקאות המסכת לכל עריכה */
  const WNM=new Map();
  function WNC(x){let r=WNM.get(x);if(r===undefined){r=WN(x);if(WNM.size>80000)WNM.clear();WNM.set(x,r)}return r}
  function findRun(texts,daf){
    const hits=[],tn=texts.map(WN);
    for(const o of unitsAll()){
      const L=o.u.l;
      for(let i=0;i+texts.length<=L.length;i++){
        let ok=true;
        for(let j=0;j<texts.length;j++){const x=plain(L[i+j][1]);if(x!==texts[j]&&WNC(x)!==tn[j]){ok=false;break}}
        if(ok)hits.push({u:o.u,i,daf:o.daf,pi:o.pi});
      }
    }
    if(hits.length===1)return hits[0];
    if(hits.length>1&&daf){
      const k0=dafKey(daf);
      const near=hits.filter(h=>{const k=dafKey(h.daf);return k0===null||k===null?false:Math.abs(k-k0)<=1});
      if(near.length===1)return near[0];
    }
    return null}
  /* מחיל את שינויי המבנה על D. חייב לרוץ לפני הרנדור הראשון. */
  /* מחיל על הנתונים את כל העריכות שטרם הוחלו, בסדר הזמן שנעשו: תיקון טקסט
     ושינוי מבנה גם יחד. הסדר חיוני - פיצול נשען על הנוסח שאחרי התיקון.
     מה שכבר נמצא בקובץ הוורד (נקלט) יוצא מן הרשימה; מה שלא אותר מסומן
     "תלוש" ואינו מוחל. */
  /* מחולל: כל עריכה היא נקודת עצירה. בהרצה סינכרונית (applyStruct) המחולל
     נצרך עד סופו; בהרצה בנקודת הקליטה של הלומד (applyStructAsync) הוא נצרך
     בפרוסות של כ-18 מילישניות, כדי שמאות עריכות לא יהיו משימה אחת
     (11.10.2026). */
  /* 24.11.2026 (בדיקת השימור, בבא קמא קב.): עריכה שכבר נבדקה בטעינה הזאת ולא נמצא לה מקום, אינה נבדקת שוב בהחלה
     חוזרת (applyIncoming, כשמגיעה עריכה ממכשיר אחר). בהחלה החוזרת היא נבדקה על המצב הסופי של הדף, ולא על המצב
     שבזמנה, ו-spliceLocate מצא לה מקום בשורה זרה: למשל, אין כופין נדרס בברייתא שמעליו. בטעינה טרייה הכול
     נבדק מחדש לפי סדר הזמן. הסימון אינו נשמר, כי אובייקט עריכה חדש לא נמצא ב-WeakSet. */
  const EDTRIED=new WeakSet();
  function* applyStructG(){
    let any=false;
    const todo=ED.filter(e=>!e._ap&&!e.done&&!(e.lost&&EDTRIED.has(e))).sort((a,b)=>(a.t||0)-(b.t||0));
    const BAKED=(D.ed&&D.ed.b)?(D.__bk||(D.__bk=new Set(D.ed.b))):null;
    for(const e of todo){
      EDTRIED.add(e);
      yield;
      /* כבר בנתונים מן הבנייה (6.11.2026): לא מוחל שוב, ונשאר ברשימה עד שייקלט בוורד */
      if(BAKED&&BAKED.has(e.t)){e._ap=1;e.lost=0;if(e.op!=='struct')e._cur=e.now;continue}
      if(e.op!=='struct'){
        const k=locate(e);
        if(k===null){
          /* 17.11.2026: עריכה שנרשמה על חלק של פסקה שאוחתה מאז (האיחוי שלפניה לא נמצא אז בגלל רווח בסוף השורה, ומיכאל
             עבד על המצב שראה). הנוסח שהיה הוא תחילת הפסקה הנוכחית או סופה, במקום יחיד: מחליפים רק את החלק הזה. בלי זה
             כל השרשרת שאחריה (הקלדה, איחוי חוזר) נעשתה תלושה ונעלמה */
          const sp=spliceLocate(e);
          if(sp){dataSet(sp.k,sp.h);slotPut(sp.k,sp.h);if(e.ps!==undefined)dataCls(sp.k,e.ps);e.lost=0;e._ap=1;e._cur=plain(sp.h);any=true;continue}
          e.lost=1;continue}
        e.lost=0;if(k!==e.k&&String(e.k).indexOf('~')<0)e.k=k;     /* מפתח קפוא אינו מוחלף במקום הנוכחי */
        const cur=(slotIdx().get(k)||{}).t;
        if(mgSusp(k,cur,e.now,e.daf)){e.lost=1;e.mg=1;continue}
        const htmlSame=e.nowH===undefined||normH(dataHtml(k))===normH(e.nowH);
        if((cur===e.now||nonik(cur)===nonik(e.now))&&(e.ps===undefined||psSame(k,e.ps))&&htmlSame){e.done=1;EDTAKEN++,e.ing&&EDWORD++;continue}   /* כבר בוורד */
        dataSet(k,e.nowH!==undefined?e.nowH:esc(e.now));
        slotPut(k,e.nowH!==undefined?e.nowH:esc(e.now));
        if(e.ps!==undefined)dataCls(k,e.ps);
        e._ap=1;e._cur=e.now;any=true;continue}
      if(e.kind==='hdel'||e.kind==='hrep'){
        let hit=decoFind(e.texts||[],e.daf);
        if(!hit&&e.kind==='hdel'&&typeof decoFindLoose==='function'&&!decoDone(e))hit=decoFindLoose(e.texts||[],e.daf);
        if(hit){decoApplyData(hit,e);e.lost=0;e._ap=1;any=true;SLOTS=null}
        else if(decoDone(e)){e.lost=0;e.done=1;EDTAKEN++,e.ing&&EDWORD++}
        else e.lost=1;
        continue}
      if(e.kind==='hsplit'||e.kind==='hmerge'){
        const sp=e.kind==='hsplit';
        const hit=sp?hFindSplit(e):hFindMerge(e);
        if(hit){
          if(sp)hSplitData(hit.u,hit.pi,e); else hMergeData(hit.up,hit.lo);
          e.lost=0;e._ap=1;any=true;SLOTS=null}
        else if(sp?hSplitDone(e):hMergeDone(e)){e.lost=0;e.done=1;EDTAKEN++,e.ing&&EDWORD++}
        else e.lost=1;
        continue}
      if(e.kind==='unside-merge'){
        const hit=usmFind(e);
        if(hit){usmData(e,hit.pv,hit.cu);e.lost=0;e._ap=1;any=true;SLOTS=null}
        else if(usmDone(e)){e.lost=0;e.done=1;EDTAKEN++,e.ing&&EDWORD++}
        else e.lost=1;
        continue}
      if(e.kind==='side'||e.kind==='unside'){
        const sd=e.kind==='side';
        if(sd&&!e._ap&&sideDone(e)){e.lost=0;e.done=1;EDTAKEN++,e.ing&&EDWORD++;continue}
        const h=sd&&e._ap?null:sd?findRun(e.texts,e.daf):findWinUnit(e.texts[0],e.texts[1],e.daf);
        if(h){if(sd)sideApply(e,h); else unsideApply(e,h);e.lost=0;e._ap=1;any=true;SLOTS=null}
        else if(sd?sideDone(e):unsideDone(e)){e.lost=0;e.done=1;EDTAKEN++,e.ing&&EDWORD++}
        else e.lost=1;
        continue}
      /* פסקה חדשה (Enter): הפסקה הקיימת נשארת בנוסחה, ולכן e.texts מאותר גם אחרי
         שהפסקה החדשה כבר בוורד; בדיקת "כבר בוורד" באה קודם (11.10.2026) */
      if(e.ins&&e.resT&&findRun(e.resT,e.daf)){e.lost=0;e.done=1;EDTAKEN++,e.ing&&EDWORD++;continue}
      const hit=findRun(e.texts,e.daf);
      if(hit){hit.u.l.splice(hit.i,e.texts.length,...e.res.map(x=>x.slice()));
        delete hit.u.lv;        /* שכבת הניקוד אינה תואמת עוד */
        e.lost=0;e._ap=1;any=true;SLOTS=null;continue}
      if(findRun(e.resT,e.daf)){e.lost=0;e.done=1;EDTAKEN++,e.ing&&EDWORD++;continue}   /* כבר בוורד */
      e.lost=1;
    }
    if(ED.some(e=>e.done)){const dd=edDone();for(const e of ED)if(e.done)dd.s.add(edSig(e));edDoneSave();ED=ED.filter(e=>!e.done);saveED()}
    if(any)SLOTS=null;
    return any}
  let APG=null;
  function applyStruct(){
    let any=false;
    /* ריצה אסינכרונית באמצע: מסיימים אותה, ואחריה ריצה חדשה לעריכות שנוספו */
    if(APG){const g=APG;let r;do{r=g.next()}while(!r.done);if(APG===g)APG=null;any=!!r.value}
    const g=applyStructG();let r;do{r=g.next()}while(!r.done);
    return any||!!r.value}
  function applyStructAsync(){
    return new Promise(res=>{
      if(APG){const w=()=>{APG?setTimeout(w,20):applyStructAsync().then(res)};w();return}
      const g=APG=applyStructG();
      const step=()=>{
        if(APG!==g){res(true);return}      /* נצרך סינכרונית בינתיים */
        const t0=performance.now();let r;
        do{r=g.next()}while(!r.done&&performance.now()-t0<18);
        if(r.done){APG=null;res(!!r.value)}else setTimeout(step,0)};
      step()})}

  /* --- הפעולות עצמן, מן הדף --- */
  function pInfo(el){
    /* היחידה והמקום של פסקה שנערכת, מתוך המפתח שסומן עליה */
    const k=el.dataset.ek||'';const m=k.match(/^u(\d+)\.(\d+)$/);
    if(!m)return null;
    const id=+m[1], n=+m[2]-1;
    for(const o of unitsAll())if(o.u.id===id&&n>=0&&n<o.u.l.length)
      return {u:o.u,i:n,daf:o.daf,pi:o.pi};
    return null}
  function dafOf(el){let r=el.closest('.row');
    while(r){const d=r.querySelector('.dafmark');if(d)return d.dataset.daf||d.textContent;r=r.previousElementSibling}
    return ''}
  function splitAtCaret(el){
    const info=pInfo(el);if(!info)return false;
    const s=getSelection();if(!s.rangeCount)return false;
    const r=s.getRangeAt(0);
    if(!el.contains(r.startContainer))return false;
    /* שני חצאי הפסקה, כל אחד עם סגנונות התו שבו */
    const a=r.cloneRange();a.selectNodeContents(el);a.setEnd(r.startContainer,r.startOffset);
    const b=r.cloneRange();b.selectNodeContents(el);b.setStart(r.endContainer,r.endOffset);
    const box=x=>{const d=document.createElement('div');d.appendChild(x.cloneContents());
      d.querySelectorAll('.srcb,.mlabel,.bkx').forEach(n=>n.remove());return edSan(d)};
    const da=box(a), db=box(b);
    const ha=da.innerHTML, hb=db.innerHTML;
    if(!da.textContent.trim()||!db.textContent.trim()){
      /* בקצה: אין מה לפצל, נפתחת פסקה חדשה (כמו בוורד), בלי הודעה */
      if(!db.textContent.trim()){
        if(da.innerHTML!==info.u.l[info.i][1]){setHTML(el,da.innerHTML);capture(el)}
        return newParaP(el,'after')}
      return newParaP(el,'before')}
    const cls=info.u.l[info.i][0];
    const was=plain(info.u.l[info.i][1]);
    const snp=[snapOf(info.pi)];
    const usnap=JSON.stringify(D.pages[info.pi].units);
    freezeEdits([was]);
    const se={op:'struct',kind:'split',texts:[was],
             res:[[cls,ha],[cls,hb]],resT:[da.textContent,db.textContent],
             daf:dafOf(el),t:Date.now(),pub:0,_ap:1};
    ED.push(se);
    info.u.l.splice(info.i,1,[cls,ha],[cls,hb]);
    UNDO.length=0;UNDO.push({e:se,snaps:[{pi:info.pi,snap:usnap}],key:'u'+info.u.id+'.'+(info.i+1),t:Date.now()});
    delete info.u.lv;
    SLOTS=null;saveED();
    reflow('u'+info.u.id+'.'+(info.i+2),0,snp);
    return true}
  /* איחוי שמבטל בדיוק פיצול שנעשה זה עתה - מוחק את הפיצול במקום
     לרשום פעולה נגדית. בלעדי זה היו נשמרות שתי פעולות שמבטלות זו את
     זו, והן היו נשלחות לוורד ומסמנות שם שני שינויים לחינם. */
  function cancelSplit(texts){
    for(let i=ED.length-1;i>=0;i--){
      const e=ED[i];
      if(e.op!=='struct')continue;
      if(!e.ins&&(e.kind==='split'||e.kind==='hsplit')&&e.resT.length===2&&
         e.resT[0]===texts[0]&&e.resT[1]===texts[1]){const g=ED.splice(i,1)[0];return g}
      break}
    return false}
  function mergeBack(el){
    const info=pInfo(el);if(!info)return false;
    UNDO.length=0;
    let u=info.u, i=info.i;
    if(i===0){
      /* פסקה ראשונה ביחידה (25.10.2026): עד כאן סירוב ("הפסקה פותחת קטע משלה").
         עכשיו האיחוי נעשה, וכותרת הצד שלה נמחקת - usmCmd. הסירוב היחיד הוא
         בין יחידות מסוגים שונים (משנה וגמרא, כותרת, עיטור), במילים פשוטות. */
      const all=flatU();const n=all.findIndex(o=>o.u===u);
      const prev=n>0?all[n-1]:null;
      if(!prev){flash('אין שורה לפניה לאחד איתה');return false}
      const why=usmWhyNot(prev.u,u);
      if(why){flash(why);return false}
      return usmCmd(info,prev)}
    const texts=[plain(u.l[i-1][1]),plain(u.l[i][1])];
    const cls=u.l[i-1][0];
    const h=u.l[i-1][1]+u.l[i][1];
    const d=document.createElement('div');d.innerHTML=h;
    const snp=[snapOf(info.pi)];
    const pre=[{pi:info.pi,snap:JSON.stringify(D.pages[info.pi].units)}];
    freezeEdits(texts);
    const ce=cancelSplit(texts);let me=null;
    if(!ce){me={op:'struct',kind:'merge',texts:texts,res:[[cls,h]],
               resT:[d.textContent],daf:dafOf(el),t:Date.now(),pub:0,_ap:1};ED.push(me)}
    UNDO.push({e:me,re:ce||null,snaps:pre,key:'u'+u.id+'.'+(i+1),t:Date.now()});
    u.l.splice(i-1,2,[cls,h]);
    delete u.lv;
    SLOTS=null;saveED();
    reflow('u'+u.id+'.'+i,texts[0].length,snp);
    return true}

  /* =================== Delete על שורה שיש לה כותרת צד (25.10.2026) ===================
     Delete בסוף שורה (או Backspace בתחילת הבאה), כשהשורה הבאה פותחת יחידה משלה:
     כותרת הצד שלה נמחקת (לא חוזרת לגוף כמו ב-Ctrl+/), והשורה עולה ומתאחה.
     לחיצה אחת, ביטול אחד (Ctrl+ז מחזיר את הכותרת ואת הפיצול). רשומה אחת:
       kind  'unside-merge'
       texts [נוסח העליונה, נוסח התחתונה, ...נוסחי הכותרות שנמחקו]
       res   [[סגנון העליונה, HTML מאוחד], [HTML הכותרות שנמחקו], [מקום]]
       resT  [נוסח מאוחד]
     המקום: 'up' - הפסקה המאוחדת נשארת ביחידה העליונה, ואם אין ביניהן דבר מוגן
     שתי היחידות נעשות אחת; 'down' - היא עוברת ליחידה התחתונה, ששומרת את מה
     שמוגן: ציון הדף (העמוד שלה), מספר המשנה (mbw), וכותרת "גופא" / "ת"ר"
     שבערימה. מוגן לעולם אינו נמחק. בוורד: הכותרות נמחקות במעקב, המוגן עובר אל
     לפני העליונה ('down') או אל אחרי התחתונה ('up'), וסימן הפסקה העליונה נמחק.
     הבנייה (_usm_apply) והקולט לוורד (pusm) מחילים את אותה רשומה בדיוק. */
  const WSPEC=/^\s*(גופא|ת"ר|ת״ר|תנו רבנן)/;
  const MBF=['mbw','mbi','mp','mb','mbc','mbh','mbn'];
  function usmWhyNot(P,U){
    if(P.k===U.k&&(U.k==='u'||U.k==='m')&&P.l.length){
      if(P.l[P.l.length-1][0]==='hatz')return 'יש עיטור בין השורות. לחץ עליו ומחק אותו (Delete), ואז אחד';
      return ''}
    if(P.k==='hatz')return 'יש עיטור (***) בין השורות. לחץ עליו ומחק אותו (Delete), ואז אחד';
    if(P.k==='m'&&U.k==='u')return 'אי אפשר לאחד משנה עם גמרא: אלה שני סוגי קטעים, וכל אחד נשאר בשורה משלו';
    if(P.k==='u'&&U.k==='m')return 'אי אפשר לאחד גמרא עם משנה: אלה שני סוגי קטעים, וכל אחד נשאר בשורה משלו';
    return 'אי אפשר לאחד כאן: לפני השורה יש כותרת או פתיחת פרק, ולא שורת טקסט'}
  /* מה יקרה, בלי לשנות דבר: אילו כותרות נמחקות, מה נשאר, ואיפה הפסקה המאוחדת */
  function usmPlan(pv,cu){
    const P=pv.u,U=cu.u,k=wkey(U);
    const lines=(U[k]||'').split('<br>').filter(x=>plain(x).trim());
    let del,keep,note='';
    if(lines.length<=1){del=lines;keep=[]}
    else{
      del=lines.filter(x=>!WSPEC.test(plain(x)));keep=lines.filter(x=>WSPEC.test(plain(x)));
      /* ערימה שכולה "גופא" / "ת"ר": נמחקת רק הקרובה לשורה, ונאמר */
      if(!del.length){del=[lines[lines.length-1]];keep=lines.slice(0,-1);note='near'}}
    const same=pv.pi===cu.pi;
    if(same&&!U.mbw&&!keep.length)return {del,keep,note,where:'up',fuse:true};
    const pOnly=P.l.length===1;
    if(pOnly&&P.mbw&&U.mbw)return {err:'אי אפשר לאחד כאן: אלה שתי משניות שכל אחת מהן שורה אחת, ומספר המשנה של אחת מהן היה הולך לאיבוד'};
    if(!(pOnly&&D.pages[pv.pi].units.length===1))return {del,keep,note,where:'down',fuse:false};
    /* העליונה היא כל העמוד שלה: הפסקה המאוחדת נשארת בו, והתחתונה ממשיכה בעמודה */
    if(U.l.length<2)return {err:'אי אפשר לאחד כאן: שתי השורות הן כל אחת עמוד שלם, וציון הדף היה נעלם'};
    return {del,keep,note,where:'up',fuse:false}}
  /* ההחלה על הנתונים - זהה לבנייה (_usm_apply) */
  function usmData(e,pv,cu){
    const P=pv.u,U=cu.u,k=wkey(U),where=((e.res||[])[2]||[])[0]||'up';
    const lines=(U[k]||'').split('<br>').filter(x=>plain(x).trim());
    for(const g of ((e.res||[])[1]||[]).map(plain)){const j=lines.findIndex(x=>plain(x)===g);if(j>-1)lines.splice(j,1)}
    U[k]=lines.join('<br>');
    const m=[e.res[0][0],e.res[0][1]];
    const uA=D.pages[pv.pi].units,uB=D.pages[cu.pi].units;
    let host,idx;
    if(where==='down'){
      P.l.pop();U.l[0]=m;host=U;idx=0;
      if(!P.l.length){
        /* העליונה התרוקנה: הכותרת שלה נערמת מעל הכותרות של התחתונה, ומה שמוגן בה עובר */
        const pw=P[wkey(P)]||'';
        if(plain(pw).trim())U[k]=pw+(U[k]?'<br>'+U[k]:'');
        if(P.mbw&&!U.mbw)MBF.forEach(f=>{if(f in P)U[f]=P[f]});
        if(P.ref&&!U.ref){U.ref=P.ref;if(P.rs)U.rs=P.rs}
        uA.splice(uA.indexOf(P),1)}
    }else{
      P.l[P.l.length-1]=m;U.l.shift();host=P;idx=P.l.length-1;
      if(pv.pi===cu.pi&&!plain(U[k]||'').trim()&&!U.mbw){P.l=P.l.concat(U.l);uB.splice(uB.indexOf(U),1)}
      else if(!U.l.length)uB.splice(uB.indexOf(U),1)}
    delete P.lv;delete U.lv;SLOTS=null;
    return 'u'+host.id+'.'+(idx+1)}
  function usmFind(e){
    const t=e.texts||[];if(t.length<2)return null;
    const gone=((e.res||[])[1]||[]).map(plain);
    const all=flatU(),hits=[];
    for(let n=1;n<all.length;n++){
      const cu=all[n],pv=all[n-1],U=cu.u,P=pv.u;
      if((U.k!=='u'&&U.k!=='m')||P.k!==U.k||!U.l.length||!P.l.length)continue;
      if(!weq(plain(U.l[0][1]),t[1])||!weq(plain(P.l[P.l.length-1][1]),t[0]))continue;
      const w=(U[wkey(U)]||'').split('<br>').map(plain);
      if(!gone.every(g=>w.indexOf(g)>-1))continue;
      hits.push({pv,cu,daf:D.pages[cu.pi].daf})}
    if(hits.length===1)return hits[0];
    if(hits.length>1&&e.daf){const k0=dafKey(e.daf);
      const near=hits.filter(h=>{const k=dafKey(h.daf);return k0!==null&&k!==null&&Math.abs(k-k0)<=1});
      if(near.length===1)return near[0]}
    return null}
  function usmDone(e){
    const r=(e.resT||[])[0];if(!r)return false;
    return unitsAll().some(o=>o.u.l.some(x=>weq(plain(x[1]),r)))}
  function usmCmd(info,pv){
    const U=info.u,cu={u:U,pi:info.pi},P=pv.u;
    let pl=usmPlan(pv,cu);
    const ph=P.l[P.l.length-1],nh=U.l[0];
    /* 17.11.2026: השורה העליונה ריקה (שורה ריקה שנמחקת ב-Delete): רק היא נעלמת. השורה שמתחתיה נשארת כפי שהיא, עם כותרת
       הצד שלה במקומה. עד כאן הכותרת ירדה לתוך השורה בסגנון אמוראים, וברענון העריכה לא נמצאה (אין שורה ריקה בספר) */
    if(!plain(ph[1]).trim()&&plain(nh[1]).trim())pl={del:[],keep:[],note:'',where:'down',fuse:false};
    if(pl.err){flash(pl.err);return false}
    const texts=[plain(ph[1]),plain(nh[1])].concat(pl.del.map(plain));
    /* 17.11.2026 (בעל הפרויקט): כותרת הצד היא ההמשך של הטקסט. Delete בסוף השורה (או Backspace בתחילת הבאה) מעלה אותה
       לתוך השורה, במקומה (לפני הנוסח של השורה הבאה), בסגנון התו "אמוראים" - ולא מוחק אותה. שורה תחתונה ריקה (מחיקת שורה)
       - הכותרת נמחקת איתה כמו קודם. רשומת המבנה לא השתנתה: הנוסח המאוחד (res[0][1]) נושא את הכותרת בתוכו, והבנייה
       והקיפול מחילים אותו כפי שהוא */
    const amT=texts[1].trim()?pl.del.map(x=>plain(x).trim()).filter(Boolean).join(' '):'';
    const lower=amT?'<i class="am">'+amT.replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</i>'+(/^\s/.test(texts[1])?'':' ')+nh[1]:nh[1];
    /* רווח בנקודת החיבור, אם אין (בלעדיו "קצרה.ששמע"); בוורד נוסף כרווח במעקב */
    const h=ph[1]+(/\s$/.test(texts[0])||(!amT&&/^\s/.test(texts[1]))||!texts[0].trim()?'':' ')+lower;
    const pis=[...new Set([pv.pi,info.pi])];
    const snp=pis.map(snapOf),pre=pis.map(pi=>({pi,snap:JSON.stringify(D.pages[pi].units)}));
    freezeEdits(texts);
    const e={op:'struct',kind:'unside-merge',texts,res:[[ph[0],h],pl.del.slice(),[pl.where]],
             resT:[plain(h)],daf:D.pages[info.pi].daf,t:Date.now(),pub:0,_ap:1};
    ED.push(e);
    const key=usmData(e,pv,cu);
    UNDO.length=0;UNDO.push({e,snaps:pre,key,t:Date.now()});
    saveED();
    reflow(key,texts[0].length,snp);
    const q=s=>"'"+s+"'";
    const gone=pl.del.map(x=>q(plain(x).trim()));
    let msg=amT?'השורה אוחתה, וכותרת הצד '+q(amT)+' עלתה לתוכה בסגנון אמוראים'
              :gone.length?(gone.length>1?'כותרות הצד '+gone.join(', ')+' נמחקו והשורה אוחתה':'כותרת הצד '+gone[0]+' נמחקה והשורה אוחתה')
                      :'השורה אוחתה';
    if(pl.note==='near')msg+=' (בערימה נמחקה רק הקרובה לשורה)';
    else if(pl.keep.length)msg+='; '+pl.keep.map(x=>q(plain(x).trim())).join(', ')+' נשאר בצד';
    if(pv.pi!==info.pi)msg+='; ציון הדף נשמר';
    flash(msg+'. Ctrl+ז מחזיר');
    return true}

  /* =================== חופש עריכה מלא: כותרות (5.10.2026) ===================
     נושא משנה וד"ה משנה הם יחידות משלהן (u.k = nose / dh), ולא פסקאות בתוך
     יחידת גוף. לכן פיצול כותרת ואיחוי כותרת עם שכנתה הם שינוי מבנה משלהם:
       hsplit  כותרת בשתיים: החלק הראשון נשאר כותרת, השני נעשה פסקת גוף רגילה
               (יחידת גוף חדשה, מזהה = זמן הרשומה), כמו בוורד אחרי כותרת.
       hmerge  כותרת עם הפסקה שלפניה או שאחריה (או עם כותרת שכנה): הפסקה
               העליונה קובעת את הסגנון.
     כמו כל שינוי מבנה, הם מוחלים על הנתונים (D) ולא על ה-DOM, והעיגון הוא
     הנוסח ולא המספר. */
  const isHeadU=u=>u.k==='dh'||u.k==='nose';
  const winOf=u=>(u.k==='u'?u.a:u.w)||'';
  function flatU(){const out=[];D.pages.forEach((p,pi)=>p.units.forEach((u,n)=>out.push({u,pi,n})));return out}
  /* מארח עריכה מן המפתח שלו: כותרת, פסקה או חלון צד */
  function hostOf(el){
    const m=/^u(\d+)\.(\d+|w)$/.exec((el&&el.dataset&&el.dataset.ek)||'');if(!m)return null;
    const id=+m[1];
    for(let pi=0;pi<D.pages.length;pi++){const us=D.pages[pi].units;
      for(let n=0;n<us.length;n++){const u=us[n];if(u.id!==id)continue;
        if(m[2]==='w')return {kind:'win',u,pi,n};
        const i=+m[2];
        if(i===0)return {kind:isHeadU(u)?'head':'win',u,pi,n};
        if(u.l&&u.l[i-1])return {kind:'p',u,pi,n,i:i-1}}}
    return null}
  /* השכן הקודם (dir=-1) או הבא (dir=1) של מארח, בסדר הדף */
  function neighbor(h,dir){
    if(h.kind==='p'){const j=h.i+dir;if(j>=0&&j<h.u.l.length)return {kind:'p',u:h.u,pi:h.pi,n:h.n,i:j}}
    const F=flatU(),at=F.findIndex(x=>x.u===h.u),o=F[at+dir];if(!o)return null;
    if(isHeadU(o.u))return {kind:'head',u:o.u,pi:o.pi,n:o.n};
    if((o.u.k==='u'||o.u.k==='m')&&o.u.l.length)return {kind:'p',u:o.u,pi:o.pi,n:o.n,i:dir<0?o.u.l.length-1:0};
    return null}
  const hHtml=h=>h.kind==='head'?h.u.a:h.u.l[h.i][1];
  function hKey(h,sub){return h.kind==='head'?'u'+h.u.id+'.0':'u'+h.u.id+'.'+(h.i+1)}
  /* הניתוח הנתוני של איחוי: עליון + תחתון נעשים אחד. מחזיר false אם אי אפשר. */
  function hMergeData(up,lo){
    const mergedH=hHtml(up)+hHtml(lo);
    if(up.kind==='head')up.u.a=mergedH; else up.u.l[up.i][1]=mergedH;
    delete up.u.lv;
    const us=D.pages[lo.pi].units;
    if(lo.kind==='head')us.splice(us.indexOf(lo.u),1);
    else{lo.u.l.splice(lo.i,1);delete lo.u.lv;
      if(!lo.u.l.length)us.splice(us.indexOf(lo.u),1)}
    SLOTS=null;return mergedH}
  function hMerge(up,lo,el){
    if(!up||!lo)return false;
    /* 17.11.2026 (מיכאל: "מדוע הוא לא מאפשר לי למחוק את הכותרת"): כותרת שפותחת דף, והכותרת או השורה שלפניה בדף
       הקודם - האיחוי מותר. התחתונה יוצאת מן הדף שלה, וציון הדף עובר לשורה שאחריה (הוא שייך לדף ולא לשורה). רק כשהיא
       כל הדף - אסור, כי ציון הדף היה נעלם. בבנייה ובקיפול: _hmerge_apply, ובהחלה בדפדפן: hFindMerge - אותו כלל */
    if(up.pi!==lo.pi){
      const us=D.pages[lo.pi].units;
      if(lo.kind!=='head'||us[0]!==lo.u||us.length<2){flash('אי אפשר לאחד מעבר לגבול דף');return false}}
    if((lo.kind==='head'||lo.i===0)&&plain(winOf(lo.u)).trim()){
      flash('אי אפשר לאחד כאן: לשורה התחתונה יש כותרת צד משלה, והאיחוד היה מנתק אותה');return false}
    if(up.kind==='p'&&up.u.k==='m'&&lo.kind==='head'){flash('אי אפשר לאחד כותרת לתוך משנה');return false}
    const texts=[plain(hHtml(up)),plain(hHtml(lo))];
    const cls=up.kind==='head'?up.u.k:up.u.l[up.i][0];
    const hpis=[...new Set([up.pi,lo.pi])];
    const snp=hpis.map(snapOf);
    const pre=hpis.map(pi=>({pi,snap:JSON.stringify(D.pages[pi].units)}));
    freezeEdits(texts);
    const ce=cancelSplit(texts);
    UNDO.length=0;
    const h=hMergeData(up,lo);
    let me=null;
    if(!ce){me={op:'struct',kind:'hmerge',texts,res:[[cls,h]],resT:[plain(h)],
                daf:dafOf(el),t:Date.now(),pub:0,_ap:1};ED.push(me)}
    UNDO.push({e:me,re:ce||null,snaps:pre,key:hKey(up),t:Date.now()});
    saveED();
    reflow(hKey(up),texts[0].length,snp);
    return true}
  /* Enter בתוך כותרת: החלק הראשון נשאר כותרת, השני נעשה פסקת גוף רגילה */
  function splitHead(el){
    const h=hostOf(el);if(!h||h.kind!=='head')return false;
    const s=getSelection();if(!s.rangeCount)return false;
    const r=s.getRangeAt(0);if(!el.contains(r.startContainer))return false;
    const a=r.cloneRange();a.selectNodeContents(el);a.setEnd(r.startContainer,r.startOffset);
    const b=r.cloneRange();b.selectNodeContents(el);b.setStart(r.endContainer,r.endOffset);
    const box=x=>{const d=document.createElement('div');d.appendChild(x.cloneContents());
      d.querySelectorAll('.srcb,.mlabel,.bkx').forEach(n=>n.remove());return edSan(d)};
    const da=box(a),db=box(b);
    if(!da.textContent.trim()||!db.textContent.trim()){
      return newParaHead(el,db.textContent.trim()?'before':'after')}
    const was=plain(h.u.a);
    const snp=[snapOf(h.pi)];const usnap=JSON.stringify(D.pages[h.pi].units);
    freezeEdits([was]);
    const t=Date.now();
    const body='b0 a0';
    const se={op:'struct',kind:'hsplit',texts:[was],res:[[h.u.k,da.innerHTML],[body,db.innerHTML]],
              resT:[da.textContent,db.textContent],psw:wsty(''),daf:dafOf(el),t,pub:0,_ap:1};
    ED.push(se);
    hSplitData(h.u,h.pi,se);
    UNDO.length=0;UNDO.push({e:se,snaps:[{pi:h.pi,snap:usnap}],key:'u'+t+'.1',t});
    saveED();
    reflow('u'+t+'.1',0,snp);
    return true}
  function hSplitData(u,pi,e){
    u.a=e.res[0][1];delete u.lv;
    const nu={k:'u',a:'',l:[[e.res[1][0],e.res[1][1]]],id:e.t};
    if(u.ref)nu.ref=u.ref;
    const us=D.pages[pi].units;us.splice(us.indexOf(u)+1,0,nu);
    SLOTS=null}
  /* איתור כותרת שנוסחה הוא texts[0], בייחוד (ובריבוי: דף אחד לכל צד) */
  function hPick(hits,daf){
    if(hits.length===1)return hits[0];
    if(hits.length>1&&daf){const k0=dafKey(daf);
      const near=hits.filter(h=>{const k=dafKey(D.pages[h.pi].daf);return k0===null||k===null?false:Math.abs(k-k0)<=1});
      if(near.length===1)return near[0]}
    return null}
  function hFindSplit(e){
    const hits=flatU().filter(x=>isHeadU(x.u)&&weq(plain(x.u.a),e.texts[0]));
    return hPick(hits,e.daf)}
  function hSplitDone(e){
    const F=flatU();
    return F.some((x,i)=>isHeadU(x.u)&&weq(plain(x.u.a),e.resT[0])&&F[i+1]&&F[i+1].pi===x.pi&&
      F[i+1].u.l&&F[i+1].u.l.length&&plain(F[i+1].u.l[0][1])===e.resT[1])}
  /* איחוי: כל צירוף של שני שכנים שלפחות אחד מהם כותרת, שנוסחם texts */
  function hFindMerge(e){
    const F=flatU(),hits=[];
    F.forEach((x,i)=>{const y=F[i+1];if(!y)return;
      /* מעבר לגבול דף: רק כותרת שפותחת את הדף שלה, כשנשאר בו עוד (ראה hMerge) */
      if(y.pi!==x.pi&&!(isHeadU(y.u)&&y.n===0&&D.pages[y.pi].units.length>1))return;
      const ups=[];
      if(isHeadU(x.u))ups.push({kind:'head',u:x.u,pi:x.pi,n:x.n});
      if((x.u.k==='u'||x.u.k==='m')&&x.u.l.length)ups.push({kind:'p',u:x.u,pi:x.pi,n:x.n,i:x.u.l.length-1});
      const los=[];
      if(isHeadU(y.u))los.push({kind:'head',u:y.u,pi:y.pi,n:y.n});
      if((y.u.k==='u'||y.u.k==='m')&&y.u.l.length)los.push({kind:'p',u:y.u,pi:y.pi,n:y.n,i:0});
      for(const up of ups)for(const lo of los){
        if(up.kind==='p'&&lo.kind==='p')continue;
        if(!weq(plain(hHtml(up)),e.texts[0])||!weq(plain(hHtml(lo)),e.texts[1]))continue;
        if(plain(winOf(lo.u)).trim())continue;
        hits.push({up,lo,pi:x.pi})}});
    return hPick(hits,e.daf)}
  function hMergeDone(e){
    return flatU().some(x=>isHeadU(x.u)?weq(plain(x.u.a),e.resT[0]):
      ((x.u.k==='u'||x.u.k==='m')&&x.u.l.some(l=>weq(plain(l[1]),e.resT[0]))))}
  /* Ctrl+/: הפסקה חוזרת לסגנון רגיל (כמו בוורד). בכותרת צד - חוזרת לגוף. */
  function plainPara(){
    const el=edEl();
    if(!el){flash('העמד את הסמן בתוך שורה');return}
    if(el.classList.contains('anchor')){unsideCmd(el);return}
    if(isHeadEl(el)){headToBody(el);flash('הסגנון הוסר: השורה חזרה לגוף');return}
    if(el.tagName==='P'){
      if(!pcls(el)){flash('השורה כבר בסגנון רגיל');return}
      setPs('');flash('הסגנון הוסר: השורה חזרה לגוף');return}
    /* שורה אחרת (חלון, משנה): הניקוי הקרוב ביותר - סגנונות התו */
    clearFmt()}
  /* "נקה עיצוב": סגנון הפסקה וסגנונות התו יחד */
  function clearAll(){
    const el=edEl();
    if(el&&el.classList.contains('anchor')){unsideCmd(el);return}
    clearFmt()}

  /* =================== עדכון מקומי של השורות (בלי בנייה מחדש) ===================
     פעולת עריכה לעולם אינה כותבת מחדש את כל הפרק: היא מחליפה רק את השורות
     (יחידות) שנגעה בהן. כתיבה של כל הפרק מחדש היא שגרמה לריצוד, לאובדן
     הסמן ולמיקום הגלילה. */
  /* תצלום של יחידות העמוד לפני הפעולה, להשוואה אחריה */
  function snapOf(pi){
    const us=D.pages[pi].units,js={};
    us.forEach((u,i)=>js[u.id]=JSON.stringify([u,i===0]));
    return {pi,ids:us.map(u=>u.id),js}}
  function rowFromHTML(h){const t=document.createElement('template');t.innerHTML=h.trim();return t.content.firstElementChild}
  function caretIn(el){const s=getSelection();return !!(s&&s.rangeCount&&el&&el.contains(s.anchorNode))}
  /* מחיל על ה-DOM את ההפרש שבין תצלום "לפני" ובין הנתונים עכשיו.
     keepCaret: שורה שהסמן בתוכה אינה נכתבת מחדש (סנכרון שהגיע מבחוץ). */
  /* בזמן שהשורות מוחלפות, הדפדפן יורה "יציאה ממיקוד" על האלמנט הישן, שמפתחו
     כבר מצביע על פסקה אחרת. לכידה כזאת היתה כותבת את נוסחו על הפסקה החדשה
     (נמדד: פסקה ריקה שנפתחה ב-Enter קיבלה את נוסח הפסקה שלפניה). */
  let PBUSY=0;
  /* קריאת הבחירה מאלצת פריסה כשהדף השתנה; בסנכרון של כל המסכת היא נקראת פעם אחת לפני כל ההחלפות (PCAN) */
  let PCAN=undefined;
  function selAnchor(){const s=getSelection();return s&&s.rangeCount?s.anchorNode:null}
  /* כמה עמודים יחד: ההכנה וההתאמה (postRows) נעשות פעם אחת על כל השורות, ולא פריסה מחדש לכל עמוד (18.11.2026) */
  function patchPages(list,keepCaret){if(list instanceof Map)list=[...list.values()];list=[...(list||[])].filter(x=>x&&D.pages[x.pi]);const acc=[];if(keepCaret)PCAN=selAnchor();
    try{for(const s of list||[])patchPage(s,keepCaret,acc)}finally{PCAN=undefined}
    postRows(acc);return acc}
  function patchPage(snap,keepCaret,acc){PBUSY++;try{return patchPage0(snap,keepCaret,acc)}finally{PBUSY--}}
  function patchPage0(snap,keepCaret,acc){
    /* 18.11.2026 (מהירות): מקום הסמן נקרא פעם אחת לפני ההחלפות. קריאה לכל שורה אחרי החלפה אילצה פריסה מחדש של כל המסכת
       בכל שורה (כ-3 שניות בברכות בכל סנכרון) */
    const CAN=keepCaret?(PCAN!==undefined?PCAN:selAnchor()):null;
    const f=$('#flow'),pi=snap.pi,pg=D.pages[pi],us=pg.units,rows=[];let APK0=null;
    const nowJ={};us.forEach((u,i)=>nowJ[u.id]=JSON.stringify([u,i===0]));
    for(const id of snap.ids)if(!(id in nowJ)){const r=f.querySelector('#u'+id);if(r)r.remove()}
    us.forEach((u,i)=>{
      if(snap.js[u.id]===nowJ[u.id])return;
      const old=f.querySelector('#u'+u.id);
      if(old&&CAN&&old.contains(CAN))return;
      const nr=rowFromHTML(unitHTML(u,i===0?pg.daf:null,i===0?pi:null));
      if(!nr)return;
      prepRow(nr,APK0||(APK0=apkSet()));
      if(old)old.replaceWith(nr);
      else{
        let prev=null;for(let j=i-1;j>=0&&!prev;j--)prev=f.querySelector('#u'+us[j].id);
        if(prev)prev.after(nr);
        else{let nx=null;for(let j=i+1;j<us.length&&!nx;j++)nx=f.querySelector('#u'+us[j].id);
          if(nx)nx.before(nr);else return}
      }
      rows.push(nr)});
    if(acc)acc.push(...rows);else postRows(rows);
    return rows}
  /* הכנת שורות חדשות: מפתחות עיגון, סימון עריכות, מצב עריכה, התאמת
     חלונות ואיחוי שורות - הכול רק עליהן */
  /* 18.11.2026 (מהירות): הכנת שורה (מפתחות, סימון עריכה, contenteditable) נעשית לפני שהיא נכנסת לדף.
     contenteditable שנקבע על שורה שכבר בדף, כשהסמן בדף והפריסה מלוכלכת, אילץ פריסה מלאה של כל המסכת
     לכל אלמנט - כחצי שנייה בכל Enter או מחיקה בסוף שורה. */
  function apkSet(){const APK=new Set();for(const e of ED)if(e.op!=='struct'&&e._ap&&!e.lost)APK.add(e.k);return APK}
  function prepRow(r,APK){
    if(r.__prep)return;r.__prep=1;
    const a=r.querySelector('.anchor');
    if(a)a.dataset.ek=r.id+(r.classList.contains('u')?'.0':'.w');
    const m=r.querySelector('.main');
    if(m){const ps=m.querySelectorAll('p');
      if(ps.length)ps.forEach((x,i)=>{if(!x.classList.contains('hatz'))x.dataset.ek=r.id+'.'+(i+1)});
      else if(m.classList.contains('dh')||m.classList.contains('nose'))m.dataset.ek=r.id+'.0'}
    r.querySelectorAll('.srcb,.mlabel,.bkx').forEach(x=>x.setAttribute('contenteditable','false'));
    r.querySelectorAll('[data-ek]').forEach(el=>{
      if(APK.has(el.dataset.ek))el.dataset.edited='1';
      if(EDIT){el.setAttribute('contenteditable','true');el.setAttribute('spellcheck','false');edBase(el)}})}
  function postRows(rows){
    if(!rows.length)return;
    let APK=null;
    for(const r of rows)if(!r.__prep)prepRow(r,APK||(APK=apkSet()));
    fitAnchors(rows);
    squeezeRows(rows)}
  /* מחזיר את הסמן לפסקה לפי מפתח ולאחר מכן מוודא שהוא בשטח הנראה */
  function placeCaret(key,off){
    const el=$('#flow').querySelector('[data-ek="'+key+'"]');
    if(!el)return;
    el.focus({preventScroll:true});
    try{
      const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
      let n,left=off,node=null,pos=0;
      while((n=w.nextNode())){
        if(n.parentElement&&n.parentElement.closest('.srcb,.mlabel,.bkx'))continue;
        const L=n.textContent.length;
        if(left<=L){node=n;pos=left;break}left-=L}
      const r=document.createRange();
      if(node)r.setStart(node,pos); else r.selectNodeContents(el),r.collapse(false);
      r.collapse(true);
      const s=getSelection();s.removeAllRanges();s.addRange(r);
      followCaret();
    }catch(e){}}
  /* אחרי פיצול או איחוי: עדכון השורות שנגעו בהן, והחזרת הסמן */
  function reflow(key,off,snaps){
    patchPages(snaps);
    placeCaret(key,off);
    drawEd();pubSoon()}
  function flash(msg){
    let b=$('#edflash');
    if(!b){b=document.createElement('div');b.id='edflash';b.className='edflash';document.body.appendChild(b)}
    b.textContent=msg;b.style.display='block';
    clearTimeout(b.__t);b.__t=setTimeout(()=>{b.style.display='none'},3200)}
  function atEnd(el){
    const s=getSelection();if(!s.rangeCount)return false;
    const r=s.getRangeAt(0);if(!r.collapsed)return false;
    const q=document.createRange();q.selectNodeContents(el);q.setStart(r.endContainer,r.endOffset);
    return q.toString().replace(/[\s\u00a0\u200e\u200f\u200b\ufeff]+$/,'').length===0}
  /* מחיקה אחורה בראש פסקה: רק כשהסמן באמת בתו הראשון ואין בחירה */
  function atStart(el){
    const s=getSelection();if(!s.rangeCount)return false;
    const r=s.getRangeAt(0);if(!r.collapsed)return false;
    const q=document.createRange();q.selectNodeContents(el);q.setEnd(r.startContainer,r.startOffset);
    /* 7.11.2026: רווחים, רווח קשיח וסימני כיוון בראש הפסקה אינם תו. בלעדי זה מחיקה אחורה בפסקה
       שנפתחת ברווח לא איחדה אותה עם הקודמת, אלא רק מחקה רווח, והאיחוי "לא עבד" */
    return q.toString().replace(/[\s\u00a0\u200e\u200f\u200b\ufeff]/g,'').length===0}

  /* =================== כותרת צד: Ctrl+נקודה ===================
     מילה (או בחירה, או פסקה שלמה) עוברת לחלון כותרת במסילה הימנית,
     מחוץ לשדה השורה. כמו כל שינוי מבנה היא מוחלת על הנתונים (D) ולא על
     ה-DOM, ונרשמת ברשומת struct משלה (kind side). הפירוט והסדר של השדות:
     ליד _side_apply בבנייה. החלון נכנס לפני הפסקה: בראש היחידה הוא
     נערם על החלון הקיים, ובאמצעה הוא פותח יחידה חדשה - מזהה היחידה
     הוא זמן הרשומה, כדי שהדפדפן והבנייה יגזרו אותו זהה. */
  const WCH=/[^\s.,:;!?()\[\]{}]/;
  const wkey=u=>u.k==='u'?'a':'w';
  const UNDO=[]; let LASTIN=0;
  /* ביטול לסגנונות: Ctrl+ז מחזיר את הפסקה למצבה לפני החלת סגנון תו או פסקה */
  const SUNDO=[];
  function sPush(el){if(el&&el.dataset&&el.dataset.ek){SUNDO.push({k:el.dataset.ek,h:el.innerHTML,c:el.className,t:Date.now()});
    if(SUNDO.length>60)SUNDO.shift()}}
  function sUndo(){
    const x=SUNDO.pop();if(!x)return false;
    const el=$('#flow').querySelector('[data-ek="'+x.k+'"]');if(!el)return false;
    SREDO.push({k:x.k,h:el.innerHTML,c:el.className,t:Date.now()});if(SREDO.length>60)SREDO.shift();
    el.innerHTML=x.h;el.className=x.c;
    const s=getSelection();s.removeAllRanges();
    const r=document.createRange();r.selectNodeContents(el);r.collapse(false);s.addRange(r);
    capture(el);STYSIG='';hideSty();flash('בוטל');return true}
  const SREDO=[];
  function sRedo(){
    const x=SREDO.pop();if(!x)return false;
    const el=$('#flow').querySelector('[data-ek="'+x.k+'"]');if(!el)return false;
    SUNDO.push({k:x.k,h:el.innerHTML,c:el.className,t:Date.now()});
    el.innerHTML=x.h;el.className=x.c;
    const s=getSelection();s.removeAllRanges();
    const r=document.createRange();r.selectNodeContents(el);r.collapse(false);s.addRange(r);
    capture(el);STYSIG='';hideSty();flash('הפעולה הוחזרה');return true}
  function cutOff(el,node,off){
    const r=document.createRange();r.setStart(el,0);r.setEnd(node,off);
    const d=document.createElement('div');d.appendChild(r.cloneContents());
    d.querySelectorAll('.srcb,.mlabel,.bkx').forEach(x=>x.remove());
    return d.textContent.length}
  function posAt(el,k){
    const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let n,left=k,last=null;
    while((n=w.nextNode())){
      if(n.parentElement&&n.parentElement.closest('.srcb,.mlabel,.bkx'))continue;
      const L=n.textContent.length;if(left<=L)return [n,left];left-=L;last=n}
    return last?[last,last.textContent.length]:[el,0]}
  function pieceHTML(el,a,b){
    const r=document.createRange();r.selectNodeContents(el);
    if(a)r.setStart(a[0],a[1]); if(b)r.setEnd(b[0],b[1]);
    const d=document.createElement('div');d.appendChild(r.cloneContents());
    d.querySelectorAll('.srcb,.mlabel,.bkx').forEach(x=>x.remove());
    return edSan(d).innerHTML}
  function sideFold(pi,u){
    if(u.l.length)return;
    const us=D.pages[pi].units, n=us.indexOf(u), w=u[wkey(u)]||'';
    if(n<0||!w||n+1>=us.length)return;
    const nx=us[n+1], nk=wkey(nx);
    nx[nk]=w+(nx[nk]?'<br>'+nx[nk]:'');
    us.splice(n,1)}
  /* מחיל רשומת side על הנתונים. מחזיר את מפתח פסקת הגוף שאחרי החלון */
  function sideApply(e,hit){
    const u=hit.u,i=hit.i,L=u.l,pi=hit.pi,k=wkey(u);
    const body=(e.res[0]&&e.res[0][1])?[e.res[0][0],e.res[0][1]]:null;
    let tgt,key='';
    if(i===0){
      if(body)L[0]=body; else L.shift();
      u[k]=(u[k]?u[k]+'<br>':'')+e.res[1][0];
      tgt=u;if(body)key='u'+u.id+'.1';
    }else{
      const nu=Object.assign({},u);delete nu.lv;delete nu.mn;delete nu.mnh;nu.id=e.t;
      nu.l=(body?[body]:[]).concat(L.slice(i+1));nu[k]=e.res[1][0];
      if(u.k==='m')nu.a='';
      u.l=L.slice(0,i);
      const us=D.pages[pi].units;us.splice(us.indexOf(u)+1,0,nu);
      tgt=nu;if(body)key='u'+e.t+'.1';
    }
    delete u.lv;sideFold(pi,tgt);SLOTS=null;return key}
  function sideDone(e){
    const rt=e.resT||[];if(rt.length<2)return false;
    for(const o of unitsAll()){const u=o.u;
      if((u[wkey(u)]||'').split('<br>').map(plain).indexOf(rt[1])>-1&&
         (!rt[0]||(u.l.length&&plain(u.l[0][1])===rt[0])))return true}
    return false}
  function findWinUnit(winT,nextT,daf){
    const hits=[];
    for(const o of unitsAll()){const u=o.u,w=u[wkey(u)]||'';
      if(!w||plain(w.split('<br>').pop())!==winT)continue;
      if((u.l.length?plain(u.l[0][1]):'')!==nextT)continue;
      hits.push(o)}
    if(hits.length===1)return hits[0];
    if(hits.length>1&&daf){const k0=dafKey(daf);
      const near=hits.filter(h=>{const k=dafKey(h.daf);return k0===null||k===null?false:Math.abs(k-k0)<=1});
      if(near.length===1)return near[0]}
    return null}
  function unsideApply(e,hit){
    const u=hit.u,k=wkey(u),pi=hit.pi;
    const lines=(u[k]||'').split('<br>');lines.pop();u[k]=lines.join('<br>');
    u.l.unshift([e.res[0][0],e.res[0][1]]);delete u.lv;
    const us=D.pages[pi].units,n=us.indexOf(u);
    if(!u[k]&&n>0&&us[n-1].k===u.k&&(u.k==='u'||u.k==='m')){
      const pv=us[n-1];pv.l=pv.l.concat(u.l);delete pv.lv;us.splice(n,1)}
    SLOTS=null}
  function unsideDone(e){
    const t=e.texts||[];
    return !!t.length&&!!findRun([t[0]].concat(t[1]?[t[1]]:[]),e.daf)}

  /* הפעולה מן הדף: לוכדת מצב לביטול, מחילה, רושמת ומציירת מחדש */
  function sideCommit(e,pi,hit,keyOf,back){
    const snap=JSON.stringify(D.pages[pi].units), before=snapOf(pi);
    freezeEdits(e.texts||[]);
    const key=keyOf(e,hit);
    e._ap=1;
    ED.push(e);UNDO.push({e,pi,snap,t:Date.now()});
    saveED();
    patchPage(before);
    if(back)back(key);else if(key)placeCaret(key,0);
    drawEd();pubSoon();syncSoon()}
  function edUndoBtn(){if(!undoLast())document.execCommand('undo')}
  function undoLast(){
    const x=UNDO.pop();if(!x)return false;
    const snaps=x.snaps||[{pi:x.pi,snap:x.snap}];
    const befores=snaps.map(z=>snapOf(z.pi));
    const nowSnaps=snaps.map(z=>({pi:z.pi,snap:JSON.stringify(D.pages[z.pi].units)}));
    snaps.forEach(z=>{D.pages[z.pi].units=JSON.parse(z.snap)});
    if(x.e){const i=ED.indexOf(x.e);
      if(i>-1){edKeys();tomb(x.e.k);ED.splice(i,1)}}
    if(x.re){ED.push(x.re);x.re.pub=0}      /* האיחוי ביטל פיצול שנמחק מן הרשימה - מחזירים אותו */
    if(x.fn)x.fn();
    /* חזרה נתמכת בפעולות הניקוי (fn2). פעולת מבנה נושאת זמן-רשומה שהוא גם
       מזהה היחידה, ומחיקתה כבר נרשמה כמצבה בשרת, ולכן אינה חוזרת. */
    if(x.fn2){REDO.push({x,nowSnaps,t:Date.now()});if(REDO.length>40)REDO.shift()}
    SLOTS=null;saveED();
    patchPages(befores);
    if(x.key)placeCaret(x.key,0);
    drawEd();pubSoon();syncSoon();
    flash('בוטל');return true}
  /* חזרה (Ctrl+ט) לפעולת מבנה או סגנון שבוטלה זה עתה, כל עוד לא נעשה דבר אחריה */
  const REDO=[];
  function redoLast(){
    const r=REDO.pop();if(!r)return false;
    const x=r.x;
    const befores=r.nowSnaps.map(z=>snapOf(z.pi));
    r.nowSnaps.forEach(z=>{D.pages[z.pi].units=JSON.parse(z.snap)});
    if(x.re){const i=ED.indexOf(x.re);if(i>-1)ED.splice(i,1)}
    if(x.e&&ED.indexOf(x.e)<0){x.e.pub=0;x.e.t=x.e.t||Date.now();ED.push(x.e)}
    if(x.fn2)x.fn2();
    UNDO.push(x);x.t=Date.now();
    SLOTS=null;saveED();
    patchPages(befores);
    drawEd();pubSoon();syncSoon();
    flash('הפעולה הוחזרה');return true}
  function sideAsk(el,info){
    const old=$('#sideask');if(old)old.remove();
    const box=document.createElement('div');box.id='sideask';box.className='sideask';
    box.innerHTML='<label>כותרת צד:</label><input type="text" maxlength="40" aria-label="כותרת צד"><button type="button">אישור</button>';
    document.body.appendChild(box);
    const rc=el.getBoundingClientRect();
    box.style.top=Math.max(8,Math.min(innerHeight-60,rc.top-4))+'px';
    box.style.right=Math.max(8,innerWidth-rc.right)+'px';
    const inp=box.querySelector('input');inp.setAttribute('dir','rtl');
    /* פרומפט 24: אחרי "אישור" (או Esc) הסמן חוזר לגוף השורה, למקום שבו היה, כדי להמשיך להקליד בלי עכבר */
    const s0=getSelection(),r0=s0&&s0.rangeCount?s0.getRangeAt(0):null;
    const coff=r0&&el.contains(r0.startContainer)?cutOff(el,r0.startContainer,r0.startOffset):0;
    const back=key=>{const t=key&&$('#flow').querySelector('[data-ek="'+key+'"]');
      if(t)placeCaret(key,Math.min(coff,txtOf(t).length));
      else if(el.isConnected){const q=posAt(el,coff);el.focus({preventScroll:true});const ss=getSelection();ss.collapse(q[0],q[1])}};
    inp.focus();
    const close=()=>{box.remove()};
    const ok=()=>{const v=inp.value.trim();close();if(v)sideDo(el,info,txtOf(el),0,0,esc(v),true,back);else back(null)};
    inp.addEventListener('keydown',ev=>{ev.stopPropagation();
      if(ev.key==='Enter'){ev.preventDefault();ok()}
      else if(ev.key==='Escape'){ev.preventDefault();close();back(null)}});
    box.querySelector('button').onclick=ok}
  function sideDo(el,info,text,a,b,winH,typed,back){
    const was=plain(info.u.l[info.i][1]);
    if(was!==text){flash('הטקסט שעל המסך אינו תואם את הנתונים. רענן את הדף ונסה שוב');return}
    let cs=a,ce=b;
    if(typed){cs=0;ce=0}
    else if(text[ce]===' ')ce++; else if(cs>0&&text[cs-1]===' ')cs--;
    const bodyT=typed?text:text.slice(0,cs)+text.slice(ce);
    const whole=!typed&&!bodyT.trim();
    let bodyH='';
    if(typed)bodyH=info.u.l[info.i][1];
    else if(!whole)bodyH=pieceHTML(el,null,posAt(el,cs))+pieceHTML(el,posAt(el,ce),null);
    const wH=whole?esc(text.trim()):winH;
    const cls=info.u.l[info.i][0];
    const e={op:'struct',kind:'side',texts:[was],
      res:[[cls,whole?'':bodyH],[wH],[whole?0:cs,whole?text.length:ce-cs]],
      resT:[whole?'':bodyT,plain(wH)],daf:dafOf(el),t:Date.now(),pub:0};
    sideCommit(e,info.pi,{u:info.u,i:info.i,pi:info.pi},(e,h)=>sideApply(e,h),back)}
  /* הכניסה: מקש, כפתור הסרגל או כל קריאה אחרת */
  function sideCmd(){
    if(!EDIT)return;
    let el=edEl();
    if(!el){flash('העמד את הסמן בתוך מילה, ואז כותרת צד');return}
    if(el.classList.contains('anchor'))return unsideCmd(el);
    let wasHead=false;
    if(isHeadEl(el)){
      /* מילה בתוך כותרת: קודם השורה חוזרת לגוף, ואז המילה יוצאת לכותרת צד.
         אף פעם לא "לא": הפעולה מתבצעת, וההודעה היא מידע בלבד. */
      const s0=getSelection(),r0=s0.rangeCount?s0.getRangeAt(0):null;
      let a0=0,b0=0;
      if(r0&&el.contains(r0.startContainer)){a0=cutOff(el,r0.startContainer,r0.startOffset);b0=cutOff(el,r0.endContainer,r0.endOffset)}
      const nk=headToBody(el);
      const nel=nk&&$('#flow').querySelector('[data-ek="'+nk+'"]');
      if(!nel){flash('השורה נשארה כותרת: נסה שוב אחרי רענון');return}
      el=nel;wasHead=true;
      try{const pa=posAt(el,a0),pb=posAt(el,b0),rr=document.createRange();
        rr.setStart(pa[0],pa[1]);rr.setEnd(pb[0],pb[1]);
        const ss=getSelection();ss.removeAllRanges();ss.addRange(rr)}catch(e){}}
    if(el.tagName!=='P'){flash('העמד את הסמן בתוך פסקת גוף');return}
    if(wasHead)flash('הכותרת חזרה לגוף, והמילה יצאה לכותרת צד');
    /* תיקון טקסט שעוד לא נשמר (ההקלדה נקלטת אחרי רגע של מנוחה) נקלט
       עכשיו, והפעולה נשענת על הנוסח שאחריו - גם אם הוא טרם בוורד */
    clearTimeout(CAPT);capture(el);
    const info=pInfo(el);if(!info){flash('לא ניתן לזהות את הפסקה');return}
    const s=getSelection();if(!s.rangeCount)return;
    const r=s.getRangeAt(0);
    if(!el.contains(r.startContainer)||!el.contains(r.endContainer)){flash('סמן מילה בתוך פסקה אחת');return}
    const text=txtOf(el);
    let a=cutOff(el,r.startContainer,r.startOffset), b=cutOff(el,r.endContainer,r.endOffset);
    if(a===b){
      while(a>0&&WCH.test(text[a-1]))a--;
      while(b<text.length&&WCH.test(text[b]))b++;
    }else{
      while(a<b&&/\s/.test(text[a]))a++;
      while(b>a&&/\s/.test(text[b-1]))b--;
    }
    if(b<=a){sideAsk(el,info);return}
    sideDo(el,info,text,a,b,esc(text.slice(a,b)),false)}
  function unsideCmd(el){
    const m=(el.dataset.ek||'').match(/^u(\d+)\.(0|w)$/);
    let hit=null;
    if(m)for(const o of unitsAll())if(o.u.id===+m[1])hit=o;
    if(!hit){toast('כותרת צד של מקטע מסוג זה נשארת במקומה; נקה את הסגנון שלה בוורד.',3800);return}
    clearTimeout(CAPT);capture(el);
    const u=hit.u,k=wkey(u),lines=(u[k]||'').split('<br>');
    /* ערימת כותרות: מחזירים לגוף את האחרונה בערימה (הקרובה לפסקה), ואומרים זאת */
    if(lines.length>1)toast('בערימת כותרות חוזרת לגוף האחרונה בערימה.',2600);
    const winH=lines[lines.length-1], winT=plain(winH);
    if(!winT.trim()){flash('הכותרת ריקה');return}
    const nextT=u.l.length?plain(u.l[0][1]):'';
    const cls=u.l.length?u.l[0][0]:'';
    const e={op:'struct',kind:'unside',texts:[winT,nextT],res:[[cls,winH]],
             resT:[winT],daf:hit.daf,t:Date.now(),pub:0};
    sideCommit(e,hit.pi,hit,(e,h)=>{unsideApply(e,h);return 'u'+h.u.id+'.1'})}
  /* =================== מקשי עריכה: סגנונות תו, הדגשה, שמירה ===================
     נתפסים לפי event.code ולא לפי התו, כי בפריסה העברית Z הוא ז. */
  const CK={Digit1:'am',Digit2:'ps',Digit4:'hs',Digit6:'dm',Digit7:'ns'};   /* הכרעה 5.10.2026: Ctrl+1 = אמוראים (לא מפרשים). 6.10.2026: Ctrl+3 / Ctrl+5 = סגנון פסקה כותרת נושא / כותרת ד"ה משנה (headKey); ד"ה משנה בתו = Ctrl+6, נושא משנה = Ctrl+7 */
  /* פסקה שכולה "נושא משנה" ממורכזת ככותרת; חלק משורה - נשארת במקומה (מיידי, בלי רענון) */
  function nscFix(el){if(el&&el.tagName==='P'&&el.closest&&el.closest('.main.mishna'))el.classList.toggle('nsc',nsAll(el.innerHTML))}
  function csToggle(c){
    const el=edEl();
    if(!isTxt(el)){flash('הסגנונות חלים על פסקת טקסט. העמד את הסמן בתוכה');return}
    if(c&&OKCLS.indexOf(c)<0){flash('אין סגנון כזה בקובץ הזה');return}
    const s=getSelection();if(!s.rangeCount)return;
    let r=s.getRangeAt(0);
    let probe=r.collapsed?r.startContainer:r.commonAncestorContainer;
    if(r.collapsed){
      const text=txtOf(el);let a=cutOff(el,r.startContainer,r.startOffset),b=a;
      while(a>0&&WCH.test(text[a-1]))a--;
      while(b<text.length&&WCH.test(text[b]))b++;
      if(b<=a){flash('העמד את הסמן בתוך מילה, או סמן טקסט');return}
      const pa=posAt(el,a),pb=posAt(el,b);
      r=document.createRange();r.setStart(pa[0],pa[1]);r.setEnd(pb[0],pb[1]);
      s.removeAllRanges();s.addRange(r)}
    const host=probe.nodeType===3?probe.parentElement:probe;
    const on=c&&host.closest&&host.closest('i.'+c);
    if(on){sPush(el);on.replaceWith(...on.childNodes);el.normalize();s.removeAllRanges();capture(el);hideSty();nscFix(el);return}
    setCs(c)}
  /* Ctrl+3 / Ctrl+5: הפסקה הופכת לכותרת נושא / כותרת ד"ה משנה; שוב על אותו מקש - חוזרת לגוף */
  /* פרומפט 101 (29.11.2026, מיכאל: "Ctrl+3 תמיד מחיל כותרת נושא על השורה, בלי משחקים"): השורה שהפקודה חלה עליה.
     סמן בכותרת צד - השורה שלה; עיטור (***) - מוחלף בשורת כותרת ריקה (כמו "החלף בכותרת"); רק שורת מערכת (טווח הדפים,
     שם הפרק, ההדרן) אינה מקבלת סגנון - ואז הודעה מה השורה ולמה. לעולם לא סירוב סתמי */
  function psTarget(k){
    let el=edEl();
    if(el&&el.tagName==='SPAN'&&el.classList.contains('anchor')){
      const row=el.closest('.row'),p=row&&row.querySelector('.main > p[contenteditable="true"]');
      if(p)return p;flash('זו כותרת צד בלי שורת גוף לצידה. העמד את הסמן בשורה עצמה');return null}
    if(!isTxt(el)){flash('העמד את הסמן בתוך שורה');return null}
    if(el.tagName==='P'&&el.classList.contains('hatz')){flash('זו שורת עיטור (***) בתוך משנה: אפשר רק למחוק אותה (לחיצה על העיטור ואז Delete)');return null}
    if(el.tagName==='DIV'&&!isHeadEl(el)){
      const h=hostOf(el),uk=h&&h.u?h.u.k:'';
      if(uk==='hatz'||el.classList.contains('hatz')){
        if((k==='nose'||k==='dh')&&typeof decoDo==='function'&&typeof DECO!=='undefined'){DECO.el=el;decoDo('hrep',k);return null}
        flash('זו שורת עיטור (***), לא שורת טקסט: לחיצה על העיטור ואז "החלף בכותרת" או Delete');return null}
      const why=uk==='perek-range'?'זו שורת טווח הדפים של הפרק':uk==='perek-start'?'זו שורת שם הפרק':uk==='hadran'?'זו שורת ההדרן שבסוף הפרק':'זו שורת מערכת ('+(uk||'ללא סוג')+')';
      flash(why+' - היא נבנית אוטומטית ואין לה סגנון פסקה. העמד את הסמן בשורת טקסט');return null}
    return el}
  function psMenu(c){const el=psTarget(c);if(el)setPs(c,el)}
  function headKey(k){
    const el=psTarget(k);if(!el)return;
    if(!PSTY.some(p=>p[0]===k)){flash('אין סגנון כזה בקובץ הזה');return}
    /* כותרת אחרת (ד"ה משנה) - יוצאת לגוף ומקבלת את הסגנון (setPs -> headToBody); שורה במשנה - הסגנון
       מחליף את סגנון המשנה בוורד (pstyle), והיא יוצאת מן התיבה בבנייה הבאה */
    const on=el.classList.contains(k);
    setPs(on?'':k,el);
    flash(on?'השורה חזרה לגוף':(k==='nose'?'השורה היא עכשיו כותרת נושא':'השורה היא עכשיו כותרת ד"ה משנה'))}
  function keysCard(){
    const old=$('#keyscard');if(old){old.remove();return}
    const m=document.createElement('div');m.className='modal';m.id='keyscard';
    const rows=[['F2 או Ctrl+Alt+ק','כניסה למצב עריכה ויציאה ממנו (כמו לחיצה על "עריכה"; פועל בכל שפת מקלדת)'],['Ctrl+נקודה','המילה שהסמן בה (או הבחירה) הופכת לכותרת בצד ימין; שוב על כותרת - חוזרת לגוף'],
      ['Ctrl+1','סגנון תו: אמוראים בגמרא, ו"תנאי המשנה" בתוך משנה (שוב - מסיר)'],['Ctrl+2','סגנון תו: פסוק'],['Ctrl+3','סגנון פסקה: כותרת נושא (שוב - חוזרת לגוף)'],
      ['Ctrl+4','סגנון תו: רקע והסבר (בתוך משנה: הסבר במשנה)'],['Ctrl+5','סגנון פסקה: כותרת ד"ה משנה (שוב - חוזרת לגוף)'],['Ctrl+6','סגנון תו: ד"ה משנה בתוך שורה'],['Ctrl+7','סגנון תו: נושא משנה, בכל מקום'],['Ctrl+Alt+י','הערה פרטית לקלוד על הרעיון שמאחורי התיקון'],['Alt+PageDown / Alt+PageUp','המשנה הבאה / הקודמת (מסגרת "משנה" בשוליים: תפריט)'],['Ctrl+0','רווח לפני הפסקה (חצי שורה); שוב - מסיר'],['Ctrl+נ','מודגש (בתוך משנה: נושא משנה)'],['Ctrl+רווח','הסרת סגנון תו מהבחירה (בלי בחירה: מהמילה שהסמן בה)'],['Ctrl+/','הסרת סגנון הפסקה: חוזרת לרגיל, גם בכותרת'],['Ctrl+Shift+רווח','ניקוי כל העיצוב בפסקה כולה והחזרתה לגוף'],
      ['Ctrl+ך (או Ctrl+Shift+ך)','טאב יישור לשמאל: מה שאחרי הסמן נדחף לקצה השמאלי של השורה, כמו טאב שמאלי בוורד'],
      ['Alt+ח','במגירת המקור: מעבר בין "פירוש הגמרא" ל"חברותא" (מנהל בלבד; פותח את המגירה אם סגורה)'],
      ['Alt+מ','רשימת כל דפי המסכת (כמו לחיצה על הדף בסרגל): קפיצה בלי לצאת מהעריכה ובלי לאבד שינויים'],['Ctrl+Alt+ל','הצע כותרת: שלוש הצעות לכותרת על הקטע שאחרי המקום (על עיטור, או על שורה)'],
      ['עיטור (***)','לחיצה על העיטור מסמנת אותו: Delete או "מחק עיטור" מוחקים, "החלף בכותרת" הופך לשורה ריקה בסגנון נושא או ד"ה משנה'],
      ['Ctrl+ז','ביטול (כותרת צד שנעשתה זה עתה, ואחרת ביטול ההקלדה)'],['Ctrl+ט','חזרה'],
      ['Ctrl+חץ ימינה/שמאלה','קפיצה למילה'],['Ctrl+ד','שמירה ופרסום מיידי'],
      ['Alt+1 עד Alt+4, Alt+נקודה','גיבוי למקרה שהדפדפן תופס את Ctrl (בזמן בקרה עם כרטיס ממצא פתוח, Alt+1/2/3 = אשר / דחה / ערוך)'],
      ['Enter','בסוף פסקה - פסקה חדשה מתחתיה; בתחילתה - פסקה חדשה מעליה; באמצעה - פיצול. בכותרת: החלק החדש נעשה גוף רגיל'],
      ['Backspace בתחילת פסקה / Delete בסופה','איחוי עם הקודמת / איחוי עם הבאה. אם לשורה השנייה יש כותרת צד - הכותרת עולה לתוך השורה בסגנון אמוראים והשורות מתאחות (Ctrl+ז מחזיר הכול)'],
      ['חצים, Home, End, PageUp, PageDown (עריכה)','הסמן זז, והדף נגלל אחריו; חץ בקצה הפרק עובר לפרק הסמוך'],
      ['חצים, Home, End, PageUp, PageDown (קריאה)','גלילת שורה / תחילת הפרק וסופו / גלילת מסך'],
      ['Alt+חץ ימינה / שמאלה (במגירת המקור)','הדף הקודם / הבא בגמרא'],
      ['חץ למעלה / למטה, PageUp, PageDown (במגירת המקור)',perOk()?'גלילה בגמרא ובפירוש':'גלילה בגמרא'],
      ['Esc (במגירת המקור)','סגירת המגירה']];
    m.innerHTML='<div class="box"><h3>קיצורי מקשים בעריכה</h3><table style="width:100%;border-collapse:collapse">'+
      rows.map(r=>'<tr><td style="padding:3px 8px;font-weight:700;white-space:nowrap">'+esc(r[0])+'</td><td style="padding:3px 8px">'+esc(r[1])+'</td></tr>').join('')+
      '</table><div class="btns"><button onclick="keysCard()">סגירה</button></div></div>';
    document.body.appendChild(m);
    m.addEventListener('click',e=>{if(e.target===m)m.remove()})}
  function structName(e){
    if(e.ins)return 'פסקה חדשה';
    return e.kind==='hdel'?'מחיקת עיטור':e.kind==='hrep'?'עיטור שהוחלף בכותרת':e.kind==='split'?'פיצול פסקה':e.kind==='merge'?'איחוי שתי פסקאות':
           e.kind==='side'?'כותרת צד':e.kind==='unside'?'החזרת כותרת צד לגוף':e.kind==='unside-merge'?'מחיקת כותרת צד ואיחוי':
           e.kind==='hsplit'?'פיצול כותרת':e.kind==='hmerge'?'איחוי כותרת עם שורה סמוכה':'שינוי מבנה'}
  function structShow(e){
    if(e.kind==='hdel')return '*** ⟵ (נמחק)';
    if(e.kind==='hrep')return '*** ⟵ '+(e.resT&&e.resT[0]||'');
    if(e.kind==='side')return (e.resT&&e.resT[1]||'')+' ⟵ כותרת צד';
    if(e.kind==='unside')return (e.resT&&e.resT[0]||'')+' ⟵ גוף';
    if(e.kind==='unside-merge')return ((e.texts||[]).slice(2).join(', ')||'(בלי כותרת)')+' ⟵ (נמחק) · '+(e.texts||[]).slice(0,2).join(' ⟂ ');
    if(e.ins)return e.resT[e.where==='before'?0:1];
    return ((e.kind==='split'||e.kind==='hsplit')?e.resT:e.texts).join(' ⟂ ')}

  /* מהירות ההקשה (8.10.2026). בעמוד של טורים כל הקשה מחשבת מחדש את פריסת
     כל הטורים שאחרי השורה: נמדד כ-200 מילישניות להקשה בבכורות. בעריכה
     בלבד, שורות שמחוץ למסך נדלגות (content-visibility) ובגובהן המדוד
     המדויק, כך שחלוקת הטורים אינה זזה והעריכה מיידית (נמדד: 6 מילישניות). */
  let CVT=0;
  function edCvNow(){
    const f=$('#flow');if(!f)return;
    const rows=[...f.children];
    rows.forEach(r=>{r.style.contentVisibility='';r.style.containIntrinsicSize=''});
    /* ברצף אנכי אין טורים שהחלוקה שלהם יכולה לזוז, ולכן אין צורך במדידת כל
       השורות אחרי כל שינוי מבנה (נמדד: עשרות מילישניות בכל פעם, פי ארבעה
       במחשב חלש). הפריסה הרציפה כבר מקומית לשורה שנערכה. */
    if(!EDIT||f.classList.contains('book')||f.classList.contains('vert'))return;
    const hs=rows.map(r=>[...r.getClientRects()].reduce((a,b)=>a+b.height,0));
    rows.forEach((r,i)=>{if(hs[i]>0){r.style.contentVisibility='auto';r.style.containIntrinsicSize='auto '+hs[i].toFixed(2)+'px'}})}
  function edCv(ms){clearTimeout(CVT);CVT=setTimeout(edCvNow,ms==null?250:ms)}
  (function(){const f=$('#flow');if(f&&window.MutationObserver)new MutationObserver(()=>{if(EDIT)edCv(300)}).observe(f,{childList:true})})();
  addEventListener('resize',()=>{if(EDIT)edCv(400)});
  document.addEventListener('click',e=>{if(EDIT&&!(e.target.closest&&e.target.closest('#flow')))edCv(500)});
  /* פריסת עריכה (12.10.2026): בתצוגת הטורים (multicol) כל הקשה כופה חלוקה
     מחדש של כל הפרק לטורים: 12 עד 20 מילישניות בכל תו, גם כשהפרק קטן
     (נמדד בדפדפן, ראה docs/אבחון-עורך-המנהל.md). בעריכה הפרק מוצג ברצף
     אנכי, כמו בוורד, ובשובה לקריאה חוזרים לטורים באותו מקום. הפרק עצמו
     אינו משתנה: אותן שורות, ללא טעינת המסכת כולה. */
  let EDVERT=false;
  function edFirstRow(f){
    const fr=f.getBoundingClientRect();
    for(const r of f.querySelectorAll(':scope>.row')){
      if(r.classList.contains('lz'))continue;
      const b=r.getBoundingClientRect();
      if(b.height&&b.bottom>fr.top&&b.top<fr.bottom&&b.right>fr.left&&b.left<fr.right)return r}
    return null}
  function edLayout(on){
    const f=$('#flow');if(!f||BOOK||f.classList.contains('book'))return;
    if(on){
      if(f.classList.contains('vert'))return;
      if(getComputedStyle(f).columnWidth==='auto')return;   /* טלפון וטאבלט: כבר רצף */
      const keep=edFirstRow(f);
      f.classList.add('vert');EDVERT=true;
      if($('#vbtn'))$('#vbtn').classList.add('on');if($('#cbtn'))$('#cbtn').classList.remove('on');
      if(keep)keep.scrollIntoView({block:'start'});
      fitSoon()}
    else if(EDVERT){
      const keep=edFirstRow(f);
      f.classList.remove('vert');EDVERT=false;
      if($('#vbtn'))$('#vbtn').classList.remove('on');if($('#cbtn'))$('#cbtn').classList.add('on');
      if(keep){const r1=f.getBoundingClientRect(),r2=keep.getBoundingClientRect();f.scrollLeft+=r2.right-r1.right}
      fitSoon()}}
  function setEdit(on){
    const was=EDIT;
    if(on&&LZ)revealTail();   /* העריכה קוראת מיקומים: הזנב נפרס קודם */
    if(on&&$('#flow').classList.contains('book')){
      alert('בתצוגת ספר אין עריכה, מפני שפסקה אחת עשויה להתחלק בין שני גיליונות. סגור את תצוגת הספר ונסה שוב.');
      return}
    EDIT=on;document.body.classList.toggle('ed',on);
    edLayout(on);
    if(on&&!was&&!SUGM&&isAdmin()){try{edOffPrep()}catch(e){}}
    if(typeof tsMark==='function')tsMark();   /* מוסר את סימני התוספות לפני שהטקסט נקרא לעריכה */
    if(!on&&SUGM){sugPush(0);SUGM=false;document.body.classList.remove('sugm')}
    /* המשניות מוצגות מנוקדות, ובמצב עריכה הן חייבות לחזור לנוסח
       הוורד. הבנייה מחדש נעשית לפני סימון המקומות הניתנים לעריכה. */
    if(was!==on&&typeof NK!=='undefined'&&NK&&D.nk&&D.nk.voc)render(cur);
    const f=$('#flow');
    const EBK=new Map();if(on)for(const x of ED)if(!EBK.has(x.k))EBK.set(x.k,x);
    f.querySelectorAll('[data-ek]').forEach(el=>{
      if(on){el.setAttribute('contenteditable','true');el.setAttribute('spellcheck','false');edBase(el,EBK)}
      else {el.removeAttribute('contenteditable');delete el.__was;delete el.__wasH;delete el.__wasP}});
    /* הסטטוס והפרסום יושבים בסרגל העליון (#edstat), לא ברצועה תחתונה */
    const eb=$('#edpushbtn');
    if(on){
      if(eb){eb.textContent=SUGM?'שלח הצעות':'פרסם עכשיו';eb.setAttribute('onclick',SUGM?'sugPush(1)':'pubNow(1)');
        eb.title=SUGM?'שליחת ההצעות לעורך (Ctrl+ד)':'שמירה ופרסום מיידי (Ctrl+ד)'}
      const nt=$('#ntedit');if(nt)nt.style.display=(isAdmin()&&!SUGM)?'':'none';
      const mn=$('#mineedit');if(mn)mn.style.display=SUGM?'':'none';
      pubDraw()}
    if(!on)hideSty();
    if(!on&&typeof navOpen==='function'){navOpen(false);decoHide()}
    edToolsDraw(on);
    if(on)procCheck();
    if($('#edbtn')){$('#edbtn').classList.toggle('on',on);$('#edbtn').setAttribute('aria-checked',on?'true':'false')}
    edCv(on?250:0);
    if(on)drawEd()}
  /* כניסה למצב עריכה. מכשיר מוכר נכנס מיד. מכשיר חדש מקליד את מילת
     המנהל פעם אחת, ונקודת הקליטה מנפיקה לו אסימון ארוך-טווח: מאז הוא
     מזוהה תמיד. הדף שמוגש מן הגשר שבמחשב הראשי מזוהה מעצמו. */


  /* "המסכת בעיבוד": דגל מנקודת הקליטה. בעריכה בלבד, ובמסכת שהמנוע רץ עליה */
  let PROCT=null;
  async function procCheck(){
    clearTimeout(PROCT);
    const n=$('#procnote');if(!EDIT||!n)return;
    try{const j=await api('/proc?slug='+SLUG);
      n.textContent=j.on?' · המסכת בעיבוד - אפשר להמשיך לערוך, העריכות יוחלו מיד אחרי העיבוד':''}
    catch(e){}
    PROCT=setTimeout(procCheck,60000)}
  /* סרגל העריכה: בזמן עריכה השורה העליונה מתחלפת בכלי העריכה (ולא
     נוספת שורה שנייה); הרצועה שבתחתית נשארת לסטטוס ולפרסום */
  function edToolsDraw(on){
    /* הסגנונות כולם בחלונית הצפה בלבד (#stybar). הסרגל העליון אינו נושא עוד כפתורי סגנון. */
    const et=$('#edtools');if(et)et.innerHTML='';barFit()}
  /* ---- סרגל: תפריטים וגלישה ל"עוד" ---- */
  function ddClose(){document.querySelectorAll('.bar .dd.open,.bar .more.open').forEach(x=>{x.classList.remove('open');
    const bb=x.querySelector(':scope>.ddb');if(bb)bb.setAttribute('aria-expanded','false')})}
  function ddToggle(b){
    const g=b.parentElement,o=g.classList.contains('open');
    ddClose();
    if(!o){g.classList.add('open');b.setAttribute('aria-expanded','true')}}
  document.addEventListener('click',e=>{if(!e.target.closest)return;
    if(!e.target.closest('.bar .dd,.bar .more')){ddClose();return}
    /* פריט בתפריט סוגר אותו; כפתורי גודל הגופן נשארים פתוחים כדי שאפשר להגדיל כמה פעמים */
    const it=e.target.closest('.bar .ddp>button');if(it&&!it.closest('.row3,.keep'))ddClose()});
  document.addEventListener('keydown',e=>{if(e.key==='Escape')ddClose()});
  /* אופן תצוגה: אחד משלושה */
  function setView(m){
    const vert=$('#flow').classList.contains('vert');
    if(m==='col'){if(vert)vert_();if(BOOK)book()}
    else if(m==='vert'){if(BOOK)book();if(!$('#flow').classList.contains('vert'))vert_()}
    else if(m==='book'){if($('#flow').classList.contains('vert'))vert_();if(!BOOK)book()}
    viewUi()}
  function viewUi(){
    const v=$('#flow').classList.contains('vert');
    $('#cbtn').classList.toggle('on',!v&&!BOOK);
    $('#vbtn').classList.toggle('on',v);
    $('#bkbtn').classList.toggle('on',BOOK)}
  /* שורה אחת בכל רוחב: קבוצות בעדיפות נמוכה עוברות ל"עוד", ולעולם אינן יורדות לשורה שנייה */
  function barFit(){
    const bar=$('#bar'),more=$('#morebg'),mp=$('#morep');if(!bar||!more)return;
    /* מחזירים הכול למקומו (לפי האינדקס המקורי), ורק אז מודדים */
    for(const g of [...mp.children].sort((a,b)=>+a.dataset.at-+b.dataset.at)){
      bar.insertBefore(g,bar.children[+g.dataset.at]||more)}
    const all=[...bar.querySelectorAll(':scope > .bg:not(#morebg)')];
    all.forEach((g,i)=>g.dataset.at=i);
    more.style.display='none';
    /* בכיוון RTL גלישה שמאלה אינה נספרת ב-scrollWidth, ולכן נמדד הקצה
       השמאלי של הפריט האחרון הנראה */
    const room=()=>{const br=bar.getBoundingClientRect();
      const vis=[...bar.children].filter(c=>c.offsetParent!==null||getComputedStyle(c).display!=='none');
      let left=Infinity;for(const c of vis)left=Math.min(left,c.getBoundingClientRect().left);
      return left>=br.left+6};
    if(room())return;
    more.style.display='';
    const cand=all.filter(g=>+g.dataset.pri>0&&!g.classList.contains('edtools'))
      .sort((a,b)=>+b.dataset.pri-+a.dataset.pri);
    for(const g of cand){
      if(room())break;
      g.dataset.at=all.indexOf(g);mp.appendChild(g)}}
  let BFT=null;addEventListener('resize',()=>{clearTimeout(BFT);BFT=setTimeout(()=>{barFit();barH()},120)});
  async function askAdmin(){
    if(EDIT){setEdit(false);return}
    if(isAdmin()&&(admKey()||ONGESHER)){SUGM=false;setEdit(true);return}
    return edChoose()}
  /* חלון קלט בתוך הדף. prompt() של הדפדפן נחסם או אינו מוצג בדפדפנים משובצים
     ובחלק מהדפדפנים בטלפון, ואז כניסת המנהל "לא נפתחת" בלי שום הודעה (12.10.2026). */
  function askWord(title,msg,def){
    return new Promise(res=>{
      const old=document.getElementById('askword');if(old)old.remove();
      const m=document.createElement('div');m.className='modal sgmodal';m.id='askword';
      m.innerHTML='<div class="box"><h3></h3><p style="margin:4px 0 8px;white-space:pre-line"></p>'+
        '<input type="password" id="aw-in" autocomplete="off" style="width:100%;font:inherit;padding:8px;box-sizing:border-box" dir="rtl">'+
        '<div class="btns"><button id="aw-ok" style="font-weight:700">אישור</button><button id="aw-x">ביטול</button></div></div>';
      m.querySelector('h3').textContent=title;m.querySelector('p').textContent=msg;
      document.body.appendChild(m);
      const inp=m.querySelector('#aw-in');inp.value=def||'';
      const done=v=>{m.remove();res(v)};
      m.querySelector('#aw-ok').onclick=()=>done(inp.value);
      m.querySelector('#aw-x').onclick=()=>done(null);
      m.addEventListener('click',e=>{if(e.target===m)done(null)});
      inp.addEventListener('keydown',e=>{e.stopPropagation();if(e.key==='Enter')done(inp.value);if(e.key==='Escape')done(null)});
      setTimeout(()=>inp.focus(),30)})}
  async function askAdminWord(){
    const a=await askWord('מילת המנהל','מוקלדת פעם אחת בלבד בכל מכשיר.');
    if(a===null||!a.trim())return;
    try{
      const dev=(/iPad|Tablet|Android|Mobile/i.test(navigator.userAgent)?'טאבלט או טלפון':'מחשב')+' · '+HD.date(Date.now());
      const j=await api('/auth',{method:'POST',body:JSON.stringify({word:a.trim(),label:dev})});
      try{localStorage.setItem(ADMKEY,j.token);localStorage.setItem(AKEY,'1')}catch(e){}
      document.body.classList.add('adm');
      toast('המכשיר הזה זוהה. אין צורך להקליד שוב את המילה.',4500);
      setEdit(true);sqBadge();netInit(true)
    }catch(e){
      alert(/נכונה/.test(e.message||'')?'המילה אינה נכונה.':'לא ניתן להתחבר כרגע: '+(e.message||'שגיאה'))}}

  /* =================== סרגל הסגנונות הצף ===================
     נפתח מעל הבחירה ואינו מכסה את הטקסט הנערך. שמות הסגנונות הם
     השמות שבעל הפרויקט מכיר מן הוורד, והרשימה נגזרת ממפת הסגנונות
     של הפרויקט ואינה נכתבת כאן ביד. */
  function edEl(){const s=getSelection();if(!s||!s.rangeCount)return null;
    let n=s.getRangeAt(0).commonAncestorContainer;
    if(n.nodeType===3)n=n.parentNode;
    return n&&n.closest?n.closest('[contenteditable="true"]'):null}
  /* selectionchange נורה גם על שינוי DOM ליד הבחירה. בלי חתימה
     שמונעת בנייה מחדש מיותרת, כל פתיחה של הסרגל היתה מפעילה את
     האירוע מחדש - והדף נתקע בלולאה אינסופית. נמדד. */
  let STYSIG='', STYT=null;
  function styLater(){clearTimeout(STYT);STYT=setTimeout(showSty,60)}
  /* בפס (מסך צר) המקום נשמר גם כשהחלונית נסתרת, כדי שהטקסט לא יקפוץ בכל תזוזת סמן (פרומפט 24) */
  function hideSty(){STYSIG='';const b=$('#stybar');if(b)b.style.display='none';if(!(b&&b.classList.contains('strip')&&EDIT)){document.body.classList.remove('stystrip');stripFlow(0)}}
  /* הטור מתקצר בגובה הפס ויורד מתחתיו. הגובה עצמו מתקצר, ולא רק נדחף: דחיפה בלבד הגדילה את
     הדף מעבר לחלון, והדפדפן גלל את הדף כולו (והסרגל העליון ברח מן המסך) */
  function stripFlow(H){
    const f=$('#flow');if(!f)return;
    if(!H){if(f.__sh){f.style.marginTop=f.__m0||'';f.style.height=f.__h0||'';f.__sh=0}return}
    if(f.__sh===H&&f.__w===innerWidth&&f.__bh===(($('#bar')||{}).offsetHeight||0))return;
    if(!f.__sh){f.__m0=f.style.marginTop;f.__h0=f.style.height}
    f.style.marginTop=f.__m0||'';f.style.height=f.__h0||'';
    const h=f.getBoundingClientRect().height;
    f.style.marginTop=H+'px';f.style.height=Math.max(120,h-H)+'px';f.__sh=H;f.__w=innerWidth;f.__bh=(($('#bar')||{}).offsetHeight||0);
    const se=document.scrollingElement;if(se&&se.scrollTop)se.scrollTop=0;
    if(document.body.scrollTop)document.body.scrollTop=0;
    const bar=$('#stybar'),bb=$('#bar');if(bar&&bb)bar.style.top=Math.max(0,bb.getBoundingClientRect().bottom)+'px'}
  /* הסרגל העליון משנה גובה (כפתור "סכם פרק" שנוסף אחרי הטעינה, שבירת שורה בסרגל): הפס והטור נמדדים מחדש */
  try{new ResizeObserver(()=>{const sb=$('#stybar');if(document.body.classList.contains('stystrip')&&sb&&sb.classList.contains('strip'))stripFlow(sb.offsetHeight)}).observe($('#bar'))}catch(e){}
  /* בפס: גוף הדף אינו נגלל (גלילה למרכז של שורה גללה אותו בכמה פיקסלים, והפס נפרד מן הסרגל) */
  document.body.addEventListener('scroll',()=>{if(document.body.classList.contains('stystrip')&&document.body.scrollTop)document.body.scrollTop=0},{passive:true});
  /* חלונית הסגנונות (6.10.2026): אינה צמודה לשורה ואינה מכסה טקסט.
     מקומה המועדף: בשוליים השמאליים, כ-3 ס"מ (113 פיקסלים) משמאל לטקסט
     הנראה הקרוב ביותר לשוליים - בצד שאין בו מסילת העוגנים, שהיא תמיד
     מימין. כשאין שם מקום (תצוגת עמודות צפופה, חלון צר, טלפון) היא פס דק
     בתחתית המסך. אפשר לגרור אותה, והמקום נשמר; אפשר לכווץ אותה. ליד כל
     שם סגנון מופיע הקיצור שלו, והסגנון הפעיל במקום הסמן מסומן. */
  const SPOS='lg-stypos', SCOL='lg-stycol';
  function lsGet(k){try{return localStorage.getItem(k)}catch(e){return null}}
  function lsSet(k,v){try{if(v===null)localStorage.removeItem(k);else localStorage.setItem(k,v)}catch(e){}}
  function shortOf(code){if(code==='ns')return 'Ctrl+7, במשנה Ctrl+נ';for(const k in CK)if(CK[k]===code)return 'Ctrl+'+k.slice(5);return code==='b'?'Ctrl+נ':''}
  function activeChar(el){
    const s=getSelection();if(!s.rangeCount)return {};
    const r=s.getRangeAt(0);let n=r.collapsed?r.startContainer:r.commonAncestorContainer;
    if(n.nodeType===3)n=n.parentElement;
    const out={};
    for(let x=n;x&&x!==el&&x.nodeType===1;x=x.parentElement){
      if(x.tagName==='I'&&OKCLS.indexOf(x.className)>-1)out[x.className]=1;
      if(x.tagName==='B')out.b=1}
    return out}
  /* הסגנונות השכיחים נראים תמיד; הנדירים מאחורי "עוד". שכיח = יש לו קיצור מקשים */
  const ST_C=['am','ps','hs','dm','ns','b'], ST_P=['nose','dh'];
  function styMore(){const b=$('#stybar');if(!b)return;b.classList.toggle('more');lsSet('lg-stymore',b.classList.contains('more')?'1':null)}
  function styHtml(el,sel){
    const ac=activeChar(el);
    const btn=(on,fn,label,key,title,cls)=>'<button class="'+(on?'on ':'')+(cls||'')+'" onmousedown="event.preventDefault()" onclick="'+fn+'"'+
      (title?' title="'+esc(title)+'"':'')+'><span>'+esc(label)+'</span>'+(key?'<kbd>'+esc(key)+'</kbd>':'')+'</button>';
    let h='<div class="sthd"><span class="stgrip" title="גרור להזזה; לחיצה כפולה מחזירה למקום הרגיל">סגנונות</span>'+
      '<button class="stmin" onmousedown="event.preventDefault()" onclick="styCollapse(1)" title="כיווץ לסמל קטן">כיווץ</button></div><div class="stbody">';
    let rare='';
    if(isTxt(el)){
      const cb=c=>btn(!!ac[c[0]],"csToggle('"+c[0]+"')",c[1],shortOf(c[0]).split(',')[0]);
      h+='<div class="stgrp"><span class="ttl">סגנון תו</span>'+CSTY.filter(c=>ST_C.indexOf(c[0])>-1).map(cb).join('')+
        btn(false,'sideCmd()','כותרת צד','Ctrl+.')+btn(false,"noStyle()",'ללא סגנון','Ctrl+רווח','טקסט רגיל: מסיר את סגנון התו מהמילים שנבחרו, ואם אין כזה - את סגנון הפסקה')+'</div>';
      rare+=CSTY.filter(c=>ST_C.indexOf(c[0])<0).map(cb).join('')}
    /* שם הקבוצה לפי שם הסגנון בקובץ: div.nose הוא "כותרת נושא" (סגנון "נושא" בוורד), לא "נושא משנה" -
       התווית השגויה הסתירה מבעל הפרויקט שהשורה כבר כותרת (פרומפט 32, שבת מז.) */
    if(isHeadEl(el)){const hk=el.classList.contains('nose')?'nose':'dh',hp=PSTY.find(p=>p[0]===hk);
      h+='<div class="stgrp"><span class="ttl">'+esc(hp?hp[1]:(hk==='nose'?'כותרת נושא':'כותרת ד"ה משנה'))+'</span>'+
      btn(false,'headBody()','הפוך לגוף','Ctrl+/','הופך את הפסקה לגוף רגיל, ואז אפשר להחיל סגנונות תו על מילים')+'</div>'}
    /* קבוצת "כותרת" (פרומפט 32, 12.11.2026): "כותרת נושא" קבוע בכל שורת טקסט - פסקת גוף, שורה במשנה,
       ד"ה משנה או כותרת קיימת. שוב על הכפתור (כשהשורה כבר כותרת נושא) - חוזרת לגוף. */
    if(isTxt(el)&&PSTY.some(p=>p[0]==='nose'))h+='<div class="stgrp"><span class="ttl">כותרת</span>'+
      btn(el.classList.contains('nose'),"headKey('nose')",'כותרת נושא','Ctrl+3',el.classList.contains('nose')?'השורה היא כותרת נושא; לחיצה מחזירה אותה לגוף':'השורה הופכת לכותרת נושא (מכל מבנה); שוב - חוזרת לגוף')+
      (isAdmin()&&typeof tsOpen==='function'?btn(false,'tsOpen()','הצע כותרת','Ctrl+Alt+ל','שלוש הצעות לכותרת על הקטע שאחרי המקום'):'')+'</div>';
    else if(isTxt(el)&&isAdmin()&&typeof tsOpen==='function')h+='<div class="stgrp"><span class="ttl">כותרת</span>'+btn(false,'tsOpen()','הצע כותרת','Ctrl+Alt+ל','שלוש הצעות לכותרת על הקטע שאחרי המקום')+'</div>';
    if(el.tagName==='P'){
      const now=pcls(el);
      const pb=p=>btn(p[0]==='sp'?el.classList.contains('sp'):now===p[0],
          p[0]==='sp'?'spToggle()':"psMenu('"+p[0]+"')",p[1],p[0]==='sp'?'Ctrl+0':p[0]==='nose'?'Ctrl+3':p[0]==='dh'?'Ctrl+5':'');
      h+='<div class="stgrp"><span class="ttl">סגנון פסקה</span>'+PSTY.filter(p=>ST_P.indexOf(p[0])>-1).map(pb).join('')+'</div>';
      rare+=PSTY.filter(p=>p[0]&&ST_P.indexOf(p[0])<0).map(pb).join('')}
    if(isTxt(el)){
      rare+=btn(false,'plainPara()','הסר סגנון פסקה','Ctrl+/')+
        (isAdmin()?btn(false,'ntAdd()','הערה לקלוד','Ctrl+Alt+י','הערה פרטית שמסבירה לקלוד את הרעיון שמאחורי התיקון'):'')}
    if(rare)h+='<button class="stmore" onmousedown="event.preventDefault()" onclick="styMore()"><span class="m1">עוד ▾</span><span class="m2">פחות ▴</span></button>'+
      '<div class="strare">'+rare+'</div>';
    if(isTxt(el))h+=btn(false,'clearFmt()','נקה','Ctrl+Shift+רווח','מסיר כל סגנון תו והדגשה מכל הפסקה, ומחזיר אותה לגוף','stclr');
    return h+'</div>'}
  function styCollapse(on){lsSet(SCOL,on?'1':'0');STYSIG='';showSty()}
  function stySavedPos(){try{const j=JSON.parse(lsGet(SPOS)||'null');return j&&isFinite(j.x)&&isFinite(j.y)?j:null}catch(e){return null}}
  /* השורות שנמדדות למיקום החלונית. ברצף אנכי כל השורות נושאות אותו שוליים,
     ולכן די בשורות שליד הסמן (נמדד: 42 מילישניות בכל פעולה בהאטת פי 4, כשכל
     שורות הפרק נמדדו אחרי כל שינוי). בטורים נמדדות כולן. */
  function styRows(el){
    const f=$('#flow'),row=el&&el.closest&&el.closest('.row');
    if(!f||!row||!f.classList.contains('vert'))return f?f.querySelectorAll('.row'):[];
    const out=[row];let a=row,b=row;
    for(let i=0;i<8;i++){a=a&&a.previousElementSibling;b=b&&b.nextElementSibling;if(a)out.push(a);if(b)out.push(b)}
    return out}
  function styPlace(bar,el){
    document.body.classList.remove('stystrip');bar.classList.remove('strip');stripFlow(0);
    const bw=bar.offsetWidth,bh=bar.offsetHeight,sv=stySavedPos();
    const topMin=(($('#bar')||{}).offsetHeight||44)+6;
    if(sv){bar.style.left=Math.max(4,Math.min(innerWidth-bw-4,sv.x))+'px';
      bar.style.top=Math.max(topMin,Math.min(innerHeight-bh-4,sv.y))+'px';bar.style.bottom='auto';return}
    /* הקצה השמאלי של הטקסט הנראה, כדי שהחלונית לעולם לא תהיה מעל טקסט */
    let L=Infinity;
    /* תיבת השורה נבדקת קודם: שורה שמחוץ למסך נדלגת בעריכה (content-visibility),
       ומדידת .main שבתוכה כופה פריסה של תת-העץ בכל קריאה (נמדד: 34 שניות
       במשימה אחת בבכורות, בהאטת מעבד פי 4) */
    for(const w of styRows(el)){
      const wr=w.getBoundingClientRect();
      if(!(wr.right>0&&wr.left<innerWidth&&wr.bottom>0&&wr.top<innerHeight))continue;
      const m=w.querySelector(':scope > .main');if(!m)continue;
      const r=m.getBoundingClientRect();
      if(r.right>0&&r.left<innerWidth&&r.bottom>0&&r.top<innerHeight)L=Math.min(L,r.left)}
    if(!isFinite(L))L=innerWidth;
    let x=L-113-bw;
    if(x<8)x=(L-24-bw>=8)?8:-1;
    if(x>=0&&innerWidth>=700){
      const rc=el.getBoundingClientRect();
      let y=Math.max(topMin,Math.min(innerHeight-bh-40,rc.top));
      bar.style.left=x+'px';bar.style.top=y+'px';bar.style.bottom='auto';return}
    /* אין מקום בשוליים (פרומפט 24, 8.11.2026): פס אופקי צמוד מתחת לסרגל העליון, והטור יורד
       מתחתיו - כדי שהחלונית לא תצוף על המילים. לפני כן היא צפה ליד הבחירה, באמצע הטקסט. */
    bar.classList.add('strip');document.body.classList.add('stystrip');
    const bb=$('#bar');const top0=bb?bb.getBoundingClientRect().bottom:0;
    bar.style.left='0px';bar.style.top=Math.max(0,top0)+'px';bar.style.bottom='auto';
    stripFlow(bar.offsetHeight)}
  function styDrag(ev){
    const bar=$('#stybar');if(!bar)return;
    if(!ev.target.closest('.stgrip'))return;
    ev.preventDefault();
    const r=bar.getBoundingClientRect(),dx=ev.clientX-r.left,dy=ev.clientY-r.top;
    const mv=e=>{bar.classList.remove('strip');bar.style.bottom='auto';
      bar.style.left=Math.max(4,Math.min(innerWidth-bar.offsetWidth-4,e.clientX-dx))+'px';
      bar.style.top=Math.max(4,Math.min(innerHeight-bar.offsetHeight-4,e.clientY-dy))+'px'};
    const up=()=>{document.removeEventListener('pointermove',mv);document.removeEventListener('pointerup',up);
      document.body.classList.remove('stystrip');
      lsSet(SPOS,JSON.stringify({x:Math.round(bar.getBoundingClientRect().left),y:Math.round(bar.getBoundingClientRect().top)}))};
    document.addEventListener('pointermove',mv);document.addEventListener('pointerup',up)}
  function showSty(){
    if(!EDIT)return;
    const el=edEl();const s=getSelection();
    if(!el||!s||!s.rangeCount||el.classList.contains('anchor')){hideSty();return}
    const r=s.getRangeAt(0);
    const _sc=lsGet(SCOL);const col=_sc==='1'||(_sc===null&&innerWidth<700);
    const ac=activeChar(el);
    const sig=[el.dataset.ek||'',r.collapsed,pcls(el),el.classList.contains('sp'),Object.keys(ac).join(','),col].join('|');
    if(sig===STYSIG)return;
    STYSIG=sig;
    let bar=$('#stybar');
    if(!bar){bar=document.createElement('div');bar.id='stybar';bar.className='stybar';
      bar.addEventListener('pointerdown',styDrag);
      bar.addEventListener('dblclick',e=>{if(e.target.closest('.stgrip')){lsSet(SPOS,null);STYSIG='';bar.__placed=0;showSty()}});
      document.body.appendChild(bar)}
    if(col){bar.classList.add('col');
      bar.innerHTML='<button class="stico" onmousedown="event.preventDefault()" onclick="styCollapse(0)" title="פתיחת חלונית הסגנונות">סגנונות</button>'}
    else{bar.classList.remove('col');
      const h=styHtml(el,!r.collapsed);
      if(!h){hideSty();return}
      bar.innerHTML=h;bar.classList.toggle('more',lsGet('lg-stymore')==='1')}
    bar.style.display='flex';
    if(bar.__ek!==(el.dataset.ek||'')||col!==bar.__col||!bar.__placed){styPlace(bar,el);bar.__placed=1}
    bar.__ek=el.dataset.ek||'';bar.__col=col}
  addEventListener('resize',()=>{const b=$('#stybar');if(b)b.__placed=0;STYSIG='';stripFlow(0);if(EDIT)styLater()});
  /* "ללא סגנון": סגנון התו מהמילים שנבחרו; ואם אין בהן סגנון תו - סגנון הפסקה */
  function noStyle(){
    const el=edEl();if(!el)return;
    if(Object.keys(activeChar(el)).length||!pcls(el))setCs('');else plainPara()}
  function setCs(c){
    const el=edEl();if(!el)return;
    const s=getSelection();if(!s.rangeCount)return;
    if(s.getRangeAt(0).collapsed){
      /* בלי בחירה: הפעולה חלה על המילה שהסמן בה, כמו בוורד. אין מילה - נאמר. */
      if(!isTxt(el)){flash('העמד את הסמן בתוך פסקת טקסט');return}
      const rr=s.getRangeAt(0),text=txtOf(el);
      let a=cutOff(el,rr.startContainer,rr.startOffset),b=a;
      while(a>0&&WCH.test(text[a-1]))a--;
      while(b<text.length&&WCH.test(text[b]))b++;
      if(b<=a){flash('העמד את הסמן בתוך מילה, או סמן טקסט');return}
      const pa=posAt(el,a),pb=posAt(el,b),nr=document.createRange();
      nr.setStart(pa[0],pa[1]);nr.setEnd(pb[0],pb[1]);
      s.removeAllRanges();s.addRange(nr)}
    if(c==='am')amColon(el,s);
    sPush(el);
    const r=s.getRangeAt(0);
    /* בחירה שהיא כל תוכנו של סגנון תו קיים: מחליפים את האלמנט כולו, כדי
       שלא ייווצר סגנון בתוך סגנון (Ctrl+1 ואחריו Ctrl+2 על אותן מילים). */
    {const ca=r.commonAncestorContainer,h=ca.nodeType===3?ca.parentElement:ca,
       w=h&&h.closest&&h.closest('i');
     if(w&&OKCLS.indexOf(w.className)>-1&&el.contains(w)&&r.toString()===w.textContent)r.selectNode(w)}
    const box=document.createElement('div');
    box.appendChild(r.extractContents());
    /* סגנון קיים בתוך הבחירה מוסר, כדי שלא ייווצרו שכבות על שכבות */
    [...box.querySelectorAll('i,b')].forEach(n=>{
      if((n.tagName==='I'&&OKCLS.indexOf(n.className)>-1&&n.className!=='mk')||n.tagName==='B')
        n.replaceWith(...n.childNodes)});
    let node;
    if(c){node=document.createElement('i');node.className=c;
      while(box.firstChild)node.appendChild(box.firstChild)}
    else {node=document.createDocumentFragment();
      while(box.firstChild)node.appendChild(box.firstChild)}
    r.insertNode(node);
    /* כמו בוורד: הבחירה נשארת על המילים שקיבלו את הסגנון, ולכן לחיצה שנייה
       על אותו מקש מסירה אותו (מתג). */
    const keep=c&&node.nodeType===1?node:null;
    el.normalize();
    getSelection().removeAllRanges();
    capture(el);hideSty();
    nscFix(el);
    if(keep&&keep.isConnected){const rr=document.createRange();rr.selectNodeContents(keep);
      const ss=getSelection();ss.removeAllRanges();ss.addRange(rr)}}
  /* ניקוי עיצוב לכל הפסקה: כל סגנונות התו וההדגשה מוסרים, והפסקה חוזרת לגוף.
     אחר כך אפשר להחיל סגנון תו על מילים מסוימות. */
  function clearFmt(){
    const el=edEl();
    if(!isTxt(el)){flash('העמד את הסמן בתוך פסקת טקסט');return}
    sPush(el);
    [...el.querySelectorAll('i,b')].forEach(n=>{
      if((n.tagName==='I'&&OKCLS.indexOf(n.className)>-1&&n.className!=='mk')||n.tagName==='B')
        n.replaceWith(...n.childNodes)});
    PCLS.forEach(x=>el.classList.remove(x));
    el.normalize();
    /* כותרת: הופכת מיד לפסקת גוף של ממש (בלי חסימה, וניתנת לביטול) */
    if(isHeadEl(el)){headToBody(el);STYSIG='';hideSty();flash('העיצוב נוקה: הפסקה חזרה לגוף');return}
    capture(el);STYSIG='';hideSty();flash('העיצוב נוקה: הפסקה חזרה לגוף')}
  function headBody(){setPs('')}
  /* כותרת (נושא משנה / ד"ה משנה) הופכת לפסקת גוף רגילה, מיד ובלי חסימה.
     זה שינוי של הנתונים עצמם (D) ולא רק של מחלקה על ה-DOM: בלעדיו נשארה
     השורה אלמנט של כותרת, וכל פעולה שדורשת פסקת גוף (כותרת צד, איחוי)
     נחסמה בהודעה אדומה. השורה מצוירת מחדש כפסקת גוף, הסמן נשאר במקומו,
     והפעולה ניתנת לביטול ב-Ctrl+ז ולחזרה ב-Ctrl+ט. מחזיר את מפתח הפסקה
     החדשה, או '' אם אי אפשר. */
  function headToBody(el,c){
    const h=hostOf(el);
    if(!h||h.kind!=='head')return '';
    const k0=el.dataset.ek||'';
    clearTimeout(CAPT);
    const s=getSelection();
    const off=(s&&s.rangeCount&&el.contains(s.anchorNode))?cutOff(el,s.anchorNode,s.anchorOffset):0;
    const hadPrior=ED.some(x=>x.k===k0&&x.op!=='struct');
    sPush(el);
    headTo(el,[]);                      /* כך הלכידה רושמת שינוי סגנון פסקה: חזרה לגוף */
    capture(el);
    const ent=ED.find(x=>x.k===k0&&x.op!=='struct');
    const snp=[snapOf(h.pi)], usnap=JSON.stringify(D.pages[h.pi].units);
    const u=h.u, a=u.a||'', w=u.w||'';
    const sp0=spaceCls(u.s||'')||'b0 a0';
    u.k='u';u.a=w;delete u.w;delete u.s;u.l=[[sp0,a]];delete u.lv;
    const nk='u'+u.id+'.1';
    dataCls(nk,c||'');
    if(ent){
      edKeys();tomb(k0);ent.k=nk;ent.pub=0;ent.t=Date.now();ent._ap=1;ent._cur=ent.now;
      if(c){ent.ps=c;ent.psw=wsty(c)}}
    SLOTS=null;
    for(let i=SUNDO.length-1;i>=0;i--)if(SUNDO[i].k===k0)SUNDO.splice(i,1);
    UNDO.length=0;
    UNDO.push({e:null,snaps:[{pi:h.pi,snap:usnap}],key:k0,t:Date.now(),
      fn:()=>{if(!ent)return;edKeys();tomb(nk);
        if(hadPrior){ent.k=k0;delete ent.ps;delete ent.psw;ent.pub=0;ent.t=Date.now()}
        else{const i=ED.indexOf(ent);if(i>-1)ED.splice(i,1)}},
      fn2:()=>{if(!ent)return;edKeys();tomb(k0);
        if(ED.indexOf(ent)<0)ED.push(ent);
        ent.k=nk;ent.ps=c||'';ent.psw=wsty(c||'');ent.pub=0;ent.t=Date.now()}});
    saveED();
    reflow(nk,off,snp);
    return nk}
  /* המעוין (p.mu): מוסיף, ואם כבר יש - מסיר. on=true: רק מוסיף (בהדבקה) */
  const MU_RE=/^[\s*\u25C6\u25C7\u2666\u2756\u2B25\u2B26\u2B29\u2B2A\u2731\uFF0A]+$/;
  function muToggle(on){const el=edEl();if(!el||el.tagName!=='P'||!isTxt(el))return false;
    const has=el.classList.contains('mu');if(has&&on)return true;
    if(!has){const rw=el.closest('.row'),an=rw&&rw.querySelector('.rail .anchor');
      if(an&&an.textContent.trim()&&el===rw.querySelector('.main > p')){flash('לשורה הזו יש כותרת צד - היא ההפרדה, ומעוין לא נוסף');return true}}
    if(!has&&!PSTY.some(p=>p[0]==='mu'))return false;
    setPs(has?'':'mu');flash(has?'המעוין הוסר':'מעוין בצד השורה (Alt+0 שוב מסיר)');return true}
  function setPs(c,el0){
    const el=el0||edEl();if(!isTxt(el))return;
    if(el.tagName==='DIV'){
      /* כותרת שנבחר לה סגנון אחר: היא חוזרת לגוף ומקבלת אותו */
      if(isHeadEl(el)){headToBody(el,c||'');STYSIG='';styLater()}
      return}
    sPush(el);
    const hadSp=el.classList.contains('sp'), wantSp=(c||'').split(' ').indexOf('sp')>-1;
    PCLS.forEach(x=>el.classList.remove(x));
    if(c)c.split(' ').filter(Boolean).forEach(x=>el.classList.add(x));
    if(wantSp!==hadSp){
      [...el.classList].filter(x=>/^[ba]\d$/.test(x)).forEach(x=>el.classList.remove(x));
      (wantSp?['b1','a0']:['b0','a0']).forEach(x=>el.classList.add(x))}
    capture(el);STYSIG='';styLater()}
  /* Ctrl+0 (כמו בוורד): דו-כיווני (מיכאל, 17.11.2026). יש רווח לפני השורה - מכל מקור: "רווח לפני" (sp), רווח לפני
     שבא מסגנון הוורד (b1-b9), או רווח אחרי של הפסקה שמעליה (a1-a9) - הוא מוסר. אין רווח - נוסף "רווח לפני".
     עד כאן הלחיצה הראשונה על שורה עם רווח מן הוורד רק הוסיפה רווח */
  function spToggle(){
    const el=edEl();
    if(!el||el.tagName!=='P')return;
    const hs=editHosts();let pv=null;
    for(let j=hs.indexOf(el)-1;j>=0;j--){if(hs[j].tagName==='P'){pv=hs[j];break}if(!hs[j].classList.contains('anchor'))break}
    const hasB=el.classList.contains('sp')||/(^|\s)b[1-9](\s|$)/.test(el.className),hasA=!!pv&&/(^|\s)a[1-9](\s|$)/.test(pv.className);
    if(hasB||hasA){
      if(el.classList.contains('sp'))setPs('');
      else if(hasB){sPush(el);[...el.classList].filter(x=>/^b\d$/.test(x)).forEach(x=>el.classList.remove(x));el.classList.add('b0');capture(el)}
      if(hasA){sPush(pv);[...pv.classList].filter(x=>/^a\d$/.test(x)).forEach(x=>pv.classList.remove(x));pv.classList.add('a0');capture(pv)}
      STYSIG='';styLater();flash('הרווח לפני השורה הוסר (Ctrl+0 שוב מוסיף)');return}
    if(!PSTY.some(p=>p[0]==='sp'))return;
    setPs('sp')}

  /* רשימת העריכות נבנית רק כשהחלונית פתוחה (26.10.2026): בבכורות 7,000 שורות, שנבנו מחדש
     אחרי כל קבל גם כשאיש אינו רואה אותן. נפתחה - נבנית אז (panel). */
  let EDDIRTY=false;
  function drawEd(){
    const box=$('#edb');if(!box)return;
    {const pn=box.closest('.panel');if(pn&&!pn.classList.contains('open')){EDDIRTY=true;return}}
    EDDIRTY=false;
    const EDV=SUGM?ED.filter(e=>!e.pub||e.sgi):ED;
    const by={};for(const e of EDV)(by[e.daf||'']=by[e.daf||'']||[]).push(e);
    const np=EDV.filter(e=>!e.pub).length;
    let h='<div class="edsum">'+EDV.length+(SUGM?' הצעות בעורך':' תיקונים')+
      (ED.length?(np?' · <b>'+np+' טרם פורסמו</b>':' · כולם פורסמו'):'')+
      (EDSTAT.taken?' · '+EDSTAT.taken+' כבר נקלטו':'')+
      (EDSTAT.lost?' · <b style="color:#a83c2f">'+EDSTAT.lost+' תלושים</b> - הפסקה שלהם השתנתה בוורד ולכן אינם מוחלים':'')+
      '</div>';
    for(const d of Object.keys(by)){
      h+='<h3>'+esc(d||'בלא ציון דף')+'</h3>';
      by[d].forEach(e=>{const i=ED.indexOf(e);
        const head=(e.lost?'<small>תלוש - לא הוחל</small><br>':'')+
          (e.pub?'':'<small>ממתין לפרסום</small><br>');
        if(e.op==='struct'){
          h+='<div class="edrow'+(e.lost?' edlost':'')+'">'+head+
            '<small>'+structName(e)+'</small><br>'+
            '<span class="now">'+esc(structShow(e).slice(0,110))+'</span><br>'+
            '<button onclick="undoEd('+i+')">ביטול</button></div>';
          return}
        h+='<div class="edrow'+(e.lost?' edlost':'')+'">'+head+
          (e.ps!==undefined?'<small>סגנון פסקה: '+esc(psName(e.ps))+'</small><br>':'')+
          '<span class="was">'+esc(e.was.slice(0,90))+'</span><br>'+
          '<span class="now">'+esc(e.now.slice(0,90))+'</span><br>'+
          '<button onclick="undoEd('+i+')">ביטול</button></div>'})}
    if(!EDV.length)h='<div class="edsum">'+(SUGM?'עוד לא ערכת דבר בפגישה הזאת.':'אין עדיין תיקונים.')+'</div>';
    if(SUGM){box.innerHTML=h+'<div style="margin-top:12px"><button onclick="sugPush(1)">שלח את ההצעות עכשיו</button> <button onclick="mineOpen()">ההצעות שלי</button></div>';return}
    h+='<div style="margin-top:12px;display:flex;gap:7px;flex-wrap:wrap">'+
       '<button onclick="pubNow(1)">פרסם עכשיו</button>'+
       '<button onclick="edDownload()" title="גיבוי בלבד; הקליטה לוורד קוראת מנקודת הקליטה">הורד לקובץ (גיבוי)</button>'+
       '<button onclick="devModal()" title="המכשירים שהקלידו את מילת המנהל. אפשר לבטל מכשיר שאבד">המכשירים המוכרים</button>'+
       '<button onclick="edClear()">נקה הכל</button></div>';
    box.innerHTML=h}
  function psName(c){const f=PSTY.find(p=>p[0]===(c||''));return f?f[1]:(c||'גוף')}
  /* שם הסגנון בוורד, כפי שהוא בקובץ הזה. נשמר עם התיקון כדי שהקליטה
     לא תצטרך לנחש, ולא תמציא סגנון שאינו קיים. */
  function wsty(c){if(c==='mi')return (D.sty&&D.sty.mi)||'חלק משנה מודגשת';const f=PSTY.find(p=>p[0]===(c||''));return f?f[2]:''}
  function undoEd(i){const e=ED[i];if(!e)return;
    /* ביטול שינוי מבנה מחזיר את הנתונים למקורם, והדרך הבטוחה לכך
       היא לטעון את הדף מחדש: הוא נבנה מן הנתונים שבקובץ. */
    if(e.op==='struct'){edKeys();tomb(e.k);ED.splice(i,1);saveED();location.reload();return}
    dataSet(e.k,e.wasH!==undefined?e.wasH:esc(e.was));
    if(e.ps!==undefined)dataCls(e.k,e.wasP||'');
    SLOTS=null;
    const el=$('#flow').querySelector('[data-ek="'+e.k+'"]');
    if(el){setHTML(el,e.wasH!==undefined?e.wasH:esc(e.was));delete el.dataset.edited;
      delete el.__was;
      if(e.ps!==undefined&&el.tagName==='P'){PCLS.forEach(c=>el.classList.remove(c));
        (e.wasP||'').split(' ').filter(Boolean).forEach(c=>el.classList.add(c))}
      if(e.ps!==undefined&&el.tagName==='DIV'&&/\b(nose|dh)\b/.test(e.wasP||''))headTo(el,(e.wasP||'').split(' ').filter(Boolean))}
    ED.splice(i,1);tomb(e.k);saveED();if($('#edn'))$('#edn').textContent=ED.length;drawEd();pubSoon();syncSoon()}
  function edClear(){if(!confirm('למחוק את כל '+ED.length+' התיקונים? הם יימחקו גם מן הפרסום ומכל המכשירים.'))return;
    /* הנתונים נושאים את העריכות, והדרך הבטוחה להחזיר אותם למקורם היא
       לטעון את הדף מחדש. המחיקה כבר נרשמה והיא נשלחת בטעינה. */
    edKeys();ED.forEach(e=>tomb(e.k));ED=[];saveED();
    api('/edits',{method:'PUT',body:JSON.stringify({slug:SLUG,edits:TOMB,sty:D.sty})}).catch(()=>{}).then(()=>location.reload())}
  function edText(){
    let t='תיקוני '+D.masechet+' - לאוקמי גירסא\n'+HD.dateTime(Date.now())+'\n';
    t+=ED.length+' תיקונים\n\n';
    for(const e of ED){t+='דף '+(e.daf||'-')+(e.lost?'  [תלוש - הפסקה השתנתה בוורד]':'')+'\n';
      if(e.op==='struct'){
        t+='  '+structName(e)+'\n';
        t+='  היה: '+e.texts.join(' | ')+'\n  יהיה: '+e.resT.join(' | ')+'\n\n';
        continue}
      if(e.ps!==undefined)t+='  סגנון פסקה: '+psName(e.ps)+'\n';
      t+='  היה: '+e.was+'\n  יהיה: '+e.now+'\n\n'}
    t+='\n==== נתוני עיבוד (אין לערוך) ====\n';
    t+=JSON.stringify({v:1,slug:SLUG,masechet:D.masechet,when:new Date().toISOString(),edits:ED});
    return t}
  function edDownload(){const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([edText()],{type:'text/plain;charset=utf-8'}));
    a.download='תיקוני-'+D.masechet+'.txt';a.click()}
  function edCopy(){const t=edText();const done=()=>{const b=$('#edcp');b.textContent='הועתק ✓';setTimeout(()=>b.textContent='העתק ללוח',2200)};
    if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(t).then(done,fb);else fb();
    function fb(){const ta=document.createElement('textarea');ta.value=t;document.body.appendChild(ta);ta.select();
      try{document.execCommand('copy');done()}catch(e){alert('לא הצלחתי להעתיק. השתמש בכפתור ההורדה.')}ta.remove()}}

  /* =================== פרסום מיידי ===================
     האתר סטטי ואין לו שרת. התיקונים נדחפים לקובץ אחד שבמאגר דרך
     ממשק גיטהאב, ומשם רצה בנייה קצרה שמחילה אותם על נתוני הדף
     ומפרסמת. מפתח הכתיבה נשמר רק בדפדפן של המנהל, לעולם לא בקוד
     ולא במאגר. */
  /* כשהדף מוגש מן הגשר עצמו - הפנייה אליו היא באותו מקור, ואין שום
     חסימה. מדף שנטען מן הכתובת הציבורית אי אפשר לפנות אליו כלל:
     הדפדפן חוסם פנייה מ-https אל 127.0.0.1. נמדד. */
  const ONGESHER=(location.hostname==='127.0.0.1'&&location.port==='8760');
  const GESHER=ONGESHER?'':(location.protocol==='http:'?'http://127.0.0.1:8760':null);
  let PUBT=null, PUBBUSY=false, PUBMSG='', GOK=null, PUBLAST=null;
  /* הגשר הוא תוכנית קטנה שרצה ברקע במחשב של בעל הפרויקט, וכותבת
     למאגר בהרשאה שכבר קיימת שם. כשהוא עונה - אין צורך בשום מפתח,
     ובעל הפרויקט אינו עושה דבר. במכשיר אחר (טאבלט) הוא אינו עונה,
     ואז נדרש מפתח כתיבה שנשמר באותו מכשיר. */
  async function gesher(path,opt){
    if(GESHER===null)return {ok:false,why:'אין גשר'};
    /* הכתיבה עצמה עוברת שתי פניות לגיטהאב, ובחיבור אטי היא נמשכת.
       פסק זמן קצר מדי נראה בדיוק כמו "אין גשר", והמשתמש היה נשלח
       להזין מפתח בלי סיבה. */
    const c=new AbortController(), t=setTimeout(()=>c.abort(),opt&&opt.body?30000:1500);
    try{const r=await fetch(GESHER+path,Object.assign({signal:c.signal,cache:'no-store'},opt||{}));
      clearTimeout(t);
      if(!r.ok)return {ok:false,why:'הגשר השיב '+r.status};
      return await r.json();
    }catch(e){clearTimeout(t);
      return {ok:false,why:(e&&e.name==='AbortError'&&opt&&opt.body)?'הפרסום לא הספיק':'אין גשר'}}}
  async function gesherAlive(){const r=await gesher('/shalom');GOK=!!r.ok;return GOK}
  /* פרסום מרוכז (6.10.2026): כל תיקון נשמר מיד במכשיר (saveED), אך אינו נשלח.
     התיקונים נאספים לתור, והשליחה היחידה יוצאת לכל היותר פעם ב-5 דקות,
     בספירה מן התיקון הראשון שבתור. ביציאה מהדף התור נשלח מיד (pubFlush),
     ואם הדפדפן לא מאפשר - הוא נשמר ויישלח בכניסה הבאה. תיקון חוזר לאותה
     שורה מתאחד מאליו: ED מחזיק רשומה אחת לכל מקום. */
  /* 7.11.2026: מ-5 דקות ל-10 שניות. בעל הפרויקט מדפיס מיד אחרי עריכה; השרת מקבל
     עכשיו פרסום בזול (שמירה אחת ויומן בתקרה), ולכן אין צורך לרכז. */
  const PUBWIN=10*1000;
  let ADMASKED=false;
  let PUBNEXT=0, PUBDIRTY=false, PUBAT=0, PUBFAIL=0, PUBTK=null;
  function agoText(ms){const m=Math.floor(ms/60000);
    return m<1?'זה עתה':(m===1?'לפני דקה':'לפני '+m+' דקות')}
  function inText(ms){const m=Math.max(1,Math.ceil(ms/60000));
    return m===1?'בעוד דקה':'בעוד '+m+' דקות'}
  function pubPending(){const np=ED.filter(x=>!x.pub).length;return np||(PUBDIRTY?1:0)}
  const PDKEY='lg-pdirty-'+SLUG;
  function pdSave(){if(PRNRO)return;try{if(PUBDIRTY)localStorage.setItem(PDKEY,'1');else localStorage.removeItem(PDKEY)}catch(e){}}
  function queuePub(){
    if(SUGM){sugSoon();return}
    if(PUBMSG&&PUBMSG.indexOf('לא פורסם')!==0)PUBMSG='';
    PUBDIRTY=true;pdSave();
    if(!PUBNEXT)PUBNEXT=Date.now()+PUBWIN;
    if(!PUBTK)PUBTK=setInterval(pubTick,5000);
    pubDraw()}
  function pubTick(){
    if(PUBNEXT&&Date.now()>=PUBNEXT&&!PUBBUSY){pubNow(0);return}
    pubDraw()}
  function pubDraw(){const e=$('#edpub');if(!e)return;
    if(SUGM){sugDraw();return}
    if(edOffline()&&!PRNRO&&EDIT)PUBMSG=offMsg();
    else if(PUBMSG.indexOf('אין קליטה')===0)PUBMSG='';
    const np=pubPending();
    let t=PUBMSG||(PUBBUSY?'מפרסם…':np?(np===1?'תיקון אחד ממתין':np+' תיקונים ממתינים')+(PUBNEXT?' · יפורסמו '+inText(PUBNEXT-Date.now()):''):
      (ED.length?(PUBAT?'פורסם '+agoText(Date.now()-PUBAT):'נשמר ומוצג לכל הלומדים'):'אין תיקונים ממתינים'));
    /* שלושת השלבים: נשמר ומוצג לכולם, נכלל בבניית האתר, נקלט בוורד */
    if(!PUBBUSY&&!np&&ED.length&&PUBMSG.indexOf('לא פורסם')!==0){
      const inWord=EDWORD+ED.filter(x=>x.ing).length, inBuild=Math.max(0,EDTAKEN-EDWORD);
      if(inBuild)t+=' · '+inBuild+' נכללו בבניית האתר';
      if(inWord)t+=' · '+inWord+' נקלטו בוורד'}
    e.textContent=t+(GOK===false&&!ghTok()&&!admKey()?' · מפרסם כשהמחשב הראשי יידלק':'');
    e.className='edpub'+(PUBMSG.indexOf('לא פורסם')===0?' bad':'')}
  function pubSoon(){queuePub()}
  /* פרומפט 65 (19.11.2026): ריפוי עריכה שנדרסה בשרת. השרת שומר את כל העריכות של מסכת ברשומה אחת (קריאה-שינוי-כתיבה),
     ומאגר הרשומות מתעדכן בעולם בתוך עד דקה: פרסום אחר (מכשיר שני, כלי אוטומטי) שקרא את הרשומה הישנה דורס עריכות שנשמרו
     זה עתה. המכשיר כבר סימן אותן "פורסמו" ולא שלח אותן שוב (סוכה, 19.11.2026: הכרעות "התקבל" בלי נוסח).
     כעבור 75 שניות מכל פרסום הדף קורא את הרשומה מן השרת: עריכה של המכשיר (גם מבנה) מן הימים האחרונים שאינה שם,
     ואין עליה מצבה - חוזרת לתור ונשלחת שוב. */
  let PUBHEAL=null;
  function pubHealSoon(){clearTimeout(PUBHEAL);PUBHEAL=setTimeout(pubHeal,75000)}
  async function pubHeal(){
    if(PRNRO||SUGM||!isAdmin()||!admKey())return;
    try{const j=await api('/edits?slug='+SLUG);const srv=(j.doc&&j.doc.edits)||[];if(!j.doc)return;
      const at=new Map();srv.forEach(e=>{const o=at.get(e.k);if(!o||(e.t||0)>(o.t||0))at.set(e.k,e)});
      const lim=Date.now()-3*24*3600*1000;let lost=0;
      for(const e of ED){if(!e.pub||e.lost||(e.t||0)<lim||!e.k)continue;
        const o=at.get(e.k);if(!o||(o.t||0)<(e.t||0)){e.pub=0;lost++}}
      if(lost){saveED();try{console.warn('ריפוי: '+lost+' עריכות לא נמצאו בשרת ונשלחות שוב')}catch(e){}queuePub()}}
    catch(e){}}
  /* יציאה מהדף (סגירה, מעבר מסכת, רענון): מה שבתור נשלח מיד. הבקשה נושאת
     keepalive, שהדפדפן משלים גם אחרי שהדף נסגר. אם התור גדול מדי לכך, או
     שאין מפתח במכשיר - הוא נשאר שמור ויישלח בכניסה הבאה. */
  function pubFlush(){
    if(PRNRO)return;
    if(SUGM){sugFlush();return}
    if(!isAdmin()||PUBBUSY||!pubPending())return;
    const k=admKey();if(!k)return;
    try{
      /* פרומפט 65 (19.11.2026): מעל 60 ק"ב הדפדפן אינו שולח בקשת keepalive, ועד כאן התור פשוט לא נשלח (בשקט).
         מעתה: הבקשה הראשונה נושאת את העריכות האחרונות (החדשות קודם) עד התקרה, והשאר שמור ויישלח בכניסה הבאה */
      const all=edOut(1);let list=all;
      for(let n=0;n<12&&list.length&&new Blob([JSON.stringify({slug:SLUG,edits:list,sty:D.sty})]).size>60000;n++)
        list=list.slice(Math.floor(list.length/2));
      if(!list.length)return;
      const body=JSON.stringify({slug:SLUG,edits:list,sty:D.sty});
      fetch(SUGGEST_API+'/edits',{method:'PUT',keepalive:true,
        headers:{'content-type':'application/json; charset=utf-8','x-admin-key':k},body});
    }catch(e){}}
  addEventListener('pagehide',pubFlush);
  addEventListener('beforeunload',pubFlush);
  let HIDT=null;
  document.addEventListener('visibilitychange',()=>{
    clearTimeout(HIDT);
    if(document.visibilityState!=='hidden')return;
    /* במחשב: מעבר ללשונית אחרת אינו יציאה, ולכן ממתינים חצי דקה. בטלפון
       הדף עלול להיסגר ברקע בלי התראה, ולכן שולחים מיד. */
    const touch=window.matchMedia&&matchMedia('(pointer:coarse)').matches;
    if(touch)pubFlush(); else HIDT=setTimeout(pubFlush,30000)});
  function b64(s){return btoa(unescape(encodeURIComponent(s)))}
  function pubBody(){
    return JSON.stringify({v:1,slug:SLUG,masechet:D.masechet,
      when:new Date().toISOString(),sty:D.sty,
      edits:ED.filter(e=>!e.lost).map(e=>e.op==='struct'
        ? {k:e.k||('s'+e.t),op:'struct',kind:e.kind,ins:e.ins,where:e.where,texts:e.texts,res:e.res,resT:e.resT,psw:e.psw,cl:e.cl,
           daf:e.daf,t:e.t}
        : {k:e.k,was:e.was,now:e.now,wasH:e.wasH,nowH:e.nowH,
           ps:e.ps,psw:e.psw,wasP:e.wasP,daf:e.daf,ctx:e.ctx,t:e.t})},null,1)}
  /* 26.11.2026 (בקשת מיכאל): עבודה בלי קליטה. כל עריכה נשמרת קודם במכשיר (כמו תמיד). כשאין קליטה לא מנסים לשלוח
     ולא מציגים "המחשב הראשי אינו פועל": מציגים כמה תיקונים שמורים במכשיר, וברגע שהקליטה חוזרת הכל נשלח לבד
     (וגם בכל דקה שעוברת, וגם בפתיחה הבאה של הדף). */
  function edOffline(){return typeof navigator!=='undefined'&&navigator.onLine===false}
  function offMsg(){const n=pubPending();
    return 'אין קליטה · '+(n?(n===1?'תיקון אחד שמור':n+' תיקונים שמורים')+' במכשיר, ויעלו לבד כשהקליטה תחזור':'אפשר להמשיך לערוך, הכל נשמר במכשיר')}
  addEventListener('offline',()=>{if(PRNRO)return;PUBMSG=offMsg();pubDraw()});
  addEventListener('online',()=>{if(PRNRO)return;PUBMSG='';pubDraw();
    setTimeout(()=>{if(edOffline())return;
      if(SUGM){try{sugPush(0)}catch(e){}return}
      if(isAdmin()&&pubPending())pubNow(0)},2500)});
  /* כניסה לעריכה: א. המסכת נשמרת במכשיר בשקט (כמו "לימוד בלי חיבור"), כדי שאם הקליטה תתנתק הדף ייפתח גם בלי רשת.
     ב. אזהרה אם אותה מסכת פתוחה לעריכה גם בלשונית אחרת - שתי לשוניות כותבות לאותה שמירה במכשיר */
  let EDBC=null;
  function edOffPrep(){
    if(!edOffline()&&typeof window.offAuto==='function')window.offAuto();
    if(!EDBC&&'BroadcastChannel' in window){EDBC=new BroadcastChannel('lg-edtab-'+SLUG);
      EDBC.onmessage=ev=>{if(!EDIT)return;
        if(ev.data==='hi'){EDBC.postMessage('here')}
        if(ev.data==='hi'||ev.data==='here')toast('שים לב: מסכת '+D.masechet+' פתוחה לעריכה גם בלשונית אחרת. כדי שלא יתערבבו העריכות, עבוד בלשונית אחת וסגור את השנייה.',9000)}}
    if(EDBC)EDBC.postMessage('hi')}
  async function pubNow(loud){
    if(PRNRO)return;
    if(SUGM)return sugPush(loud);
    clearTimeout(PUBT);
    if(PUBBUSY)return;
    if(edOffline()){PUBDIRTY=true;pdSave();PUBNEXT=Date.now()+60000;if(!PUBTK)PUBTK=setInterval(pubTick,5000);
      PUBMSG=offMsg();pubDraw();return}
    const body=pubBody();
    /* אותה רשימה בדיוק אינה נדחפת פעמיים. בלי השער הזה נרשמה עשירייה
       של הפניות ריקות למאגר בתוך דקות, וכל אחת מהן הפעילה בנייה. */
    const sig=body.replace(/"when":"[^"]*",?/,'');
    if(!loud&&sig===PUBLAST){PUBNEXT=0;PUBDIRTY=false;pdSave();pubDraw();return}
    /* מה שנשלח עכשיו הוא מה שנרשם כמפורסם: תיקון שנעשה בזמן השליחה נשאר בתור */
    const sent=ED.map(e=>[e,e.t]);
    const markPub=()=>{for(const [e,t] of sent)if(e.t===t)e.pub=Date.now();saveED()};
    PUBDIRTY=false;PUBNEXT=0;pdSave();
    const failed=()=>{PUBDIRTY=true;pdSave();PUBFAIL++;
      if(!PUBNEXT||PUBNEXT>Date.now()+45000)PUBNEXT=Date.now()+45000;
      if(!PUBTK)PUBTK=setInterval(pubTick,5000)};
    PUBBUSY=true;PUBMSG='';pubDraw();
    /* הדרך הראשונה: נקודת הקליטה, ממכשיר מוכר. אין בה מפתח להזין, אין
       תלות במחשב הראשי, והתיקון מוצג לכל הלומדים מיד בטעינת הדף. משם
       נאפה לנתוני האתר ונקלט לוורד. */
    /* 7.11.2026: מכשיר מנהל בלי מפתח מכשיר (מפרסם רק דרך המאגר) - העריכה הגיעה לאתר
       ולהדפסה רק אחרי בנייה, וההדפסה הוגבלה לפרק אחד. מבקשים פעם אחת את מילת המנהל,
       ומאז הפרסום ישיר ומיידי וההדפסה ללא הגבלה. */
    if(!admKey()&&!ADMASKED&&typeof askAdminWord==='function'){ADMASKED=true;try{await askAdminWord()}catch(e){}}
    if(admKey()){
      try{
        const j=await api('/edits',{method:'PUT',body:JSON.stringify({slug:SLUG,edits:edOut(1),sty:D.sty})});
        markPub();PUBLAST=sig;PUBMSG='';PUBAT=Date.now();PUBFAIL=0;
        PUBBUSY=false;
        if(mergeIn(j.doc&&j.doc.edits))applyIncoming();
        pubHealSoon();
        pubDraw();drawEd();return}
      catch(err){
        if(/אין הרשאה/.test(err.message||'')){PUBBUSY=false;PUBMSG='';PUBDIRTY=true;devRevoked();return}
        if(edOffline()){PUBBUSY=false;failed();PUBMSG=offMsg();pubDraw();drawEd();return}
        /* אין חיבור לנקודת הקליטה: ממשיכים לדרכים האחרות, והעריכות שמורות */
      }
    }
    /* הדרך השנייה: הגשר שבמחשב. אין בה מפתח ואין בה הכנה. */
    const g=await gesher('/edits',{method:'POST',
      headers:{'Content-Type':'application/json'},body:body});
    GOK=g.ok||g.why!=='אין גשר';
    if(g.ok){markPub();PUBLAST=sig;PUBAT=Date.now();PUBFAIL=0;
      PUBMSG='· פורסם '+new Date().toLocaleTimeString('he-IL').slice(0,5)+
             ' · יופיע לכל הלומדים בתוך כשתי דקות';
      PUBBUSY=false;pubDraw();drawEd();return}
    const t=ghTok();
    if(!t){
      PUBBUSY=false;failed();
      /* כישלון ראשון אינו מטריד: הניסיון חוזר מאליו. רק כשנכשל שוב (או
         בלחיצה על "פרסם עכשיו") מוצגת הודעה ברורה. */
      PUBMSG=(PUBFAIL<2&&!loud)?'':(g.why==='אין גשר')
        ? (GESHER===null
           ? 'לא פורסם: התיקון שמור כאן. לפרסום מיידי פתח את הקיצור "לאוקמי גירסא - עריכה" שבשולחן העבודה'
           : 'לא פורסם: המחשב הראשי אינו פועל. התיקון שמור כאן, ויעלה מעצמו כשיידלק')
        : 'לא פורסם: '+g.why+' · התיקון שמור כאן וינוסה שוב';
      pubDraw();drawEd();
      if(loud&&g.why==='אין גשר')edKey();
      PUBT=setTimeout(()=>pubNow(0),45000);
      return}
    const url='https://api.github.com/repos/'+REPO+'/contents/'+EDPATH;
    const H={Authorization:'Bearer '+t,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'};
    let ok=false, why='';
    try{
      for(let n=0;n<3&&!ok;n++){
        let sha=null;
        const g=await fetch(url+'?ref=main&z='+Date.now(),{headers:H,cache:'no-store'});
        let cur=null;
        if(g.status===200){const j=await g.json();sha=j.sha;
          /* 7.11.2026: איחוד עם מה שכבר בקובץ, ולא דריסה. במכשיר יש רק חלק מן העריכות (כ-100 מתוך 1,700
             בכתובות), ודחיפה של הרשימה שלו בלבד מחקה את השאר עד האיחוד הבא של משימת האפייה - ובדקות
             האלה האתר וההדפסה נבנו בלעדיהן. לכל מפתח נשמרת הגרסה החדשה יותר. */
          try{const rr=await fetch(url+'?ref=main&r='+Date.now(),{headers:Object.assign({},H,{Accept:'application/vnd.github.raw'}),cache:'no-store'});
            if(rr.ok)cur=await rr.json()}catch(e){cur=null}
          if(!cur){why='לא נקרא הקובץ הקיים - מנסה שוב';break}}
        else if(g.status===404)sha=null;
        else if(g.status===401||g.status===403){why='המפתח נדחה';break}
        else {why='שגיאה '+g.status;break}
        let out=body;
        if(cur&&Array.isArray(cur.edits)){const mine=JSON.parse(body),kf=e=>e.k||('s'+e.t),by=new Map();
          cur.edits.forEach(e=>by.set(kf(e),e));
          mine.edits.forEach(e=>{const o=by.get(kf(e));if(!o||(e.t||0)>=(o.t||0))by.set(kf(e),e)});
          mine.edits=[...by.values()].filter(e=>!e.del).sort((a,b)=>(a.t||0)-(b.t||0));
          out=JSON.stringify(mine,null,1)}
        const pl={message:'תיקוני '+D.masechet+' מן האתר',content:b64(out),branch:'main'};
        if(sha)pl.sha=sha;
        const r=await fetch(url,{method:'PUT',headers:H,body:JSON.stringify(pl)});
        if(r.ok)ok=true;
        else if(r.status===409||r.status===422)why='התנגשות - מנסה שוב';
        else if(r.status===401||r.status===403){why='למפתח אין הרשאת כתיבה';break}
        else {why='שגיאה '+r.status;break}
      }
    }catch(e){why='אין חיבור'}
    if(ok){markPub();PUBLAST=sig;PUBAT=Date.now();PUBFAIL=0;
      PUBMSG='· פורסם '+new Date().toLocaleTimeString('he-IL').slice(0,5)+
             ' · יופיע לכל הלומדים בתוך כשתי דקות';}
    else{failed();PUBMSG=(PUBFAIL<2&&!loud)?'':'לא פורסם: '+why+' · העריכות שמורות במכשיר וינוסו שוב'}
    PUBBUSY=false;pubDraw();drawEd();
    if(!ok&&ED.some(e=>!e.pub))PUBT=setTimeout(()=>pubNow(0),45000)}
  function edKey(){
    const cur=ghTok();
    const msg='מפתח פרסום למכשיר הזה.\n\n'+
      'במחשב הראשי אין צורך במפתח: התיקונים עולים מאליהם.\n'+
      'המפתח נחוץ רק במכשיר אחר, כשהמחשב הראשי כבוי.\n\n'+
      'אם יש לך מפתח - הדבק אותו כאן. אם לא, אפשר להשאיר ריק:\n'+
      'התיקון נשמר במכשיר ויעלה מעצמו כשהמחשב יידלק.';
    const v=prompt(msg,cur);
    if(v===null)return;
    try{if(v.trim())localStorage.setItem(TKEY,v.trim());else localStorage.removeItem(TKEY)}catch(e){}
    if(v.trim()){try{localStorage.setItem(AKEY,'1')}catch(e){}PUBMSG='';pubNow(0)}
    else{PUBMSG='';pubDraw()}}

  /* הקלדה: Enter חסום כדי שלא תיווצר פסקה חדשה, והדבקה נכנסת כטקסט נקי */
  document.addEventListener('keydown',e=>{
    /* פרומפט 40: ב-Windows Ctrl+Alt הוא AltGr, ובמקלדת עברית e.key יוצא תו אחר (€). לכן נבדק המקש הפיזי (KeyE),
       ובגיבוי F2 בלי שום מקש לוואי - זהה ללחיצה על "עריכה" */
    if(e.key==='F2'&&!e.ctrlKey&&!e.altKey&&!e.shiftKey&&!e.metaKey){e.preventDefault();if(typeof editBtn==='function')editBtn();else askAdmin();return}
    if(((e.ctrlKey&&e.altKey)||(e.getModifierState&&e.getModifierState('AltGraph')))&&!e.metaKey&&(e.code==='KeyE'||e.key==='e'||e.key==='E'||e.key==='ק')){askAdmin();e.preventDefault();return}
    /* Ctrl+0 (כמו בוורד): "רווח לפני". חוסם את איפוס הזום של הדפדפן */
    if(EDIT&&e.ctrlKey&&!e.altKey&&!e.shiftKey&&!e.metaKey&&(e.code==='Digit0'||e.code==='Numpad0')){
      e.preventDefault();spToggle();return}
    /* 17.11.2026 (מיכאל): Alt+0 - סימן המעוין בצד השורה (סגנון הפסקה "מעוין"); שוב - מסיר. גם הדבקה של המעוין עושה את זה */
    if(EDIT&&e.altKey&&!e.ctrlKey&&!e.metaKey&&(e.code==='Digit0'||e.code==='Numpad0')){e.preventDefault();muToggle();return}
    if(!EDIT||!e.target.isContentEditable)return;
    const el=e.target.closest('[contenteditable="true"]');
    if(!el)return;
    /* Ctrl+נקודה (ובגיבוי Alt+נקודה): כותרת צד. נתפס לפי המקש הפיזי,
       ובפריסה העברית גם לפי התו, מפני שהנקודה שם יושבת על מקש אחר. */
    if(((e.ctrlKey&&!e.altKey)||(e.altKey&&!e.ctrlKey))&&!e.shiftKey&&!e.metaKey&&
       (e.code==='Period'||e.key==='.')){e.preventDefault();sideCmd();return}
    if(!e.shiftKey&&!e.metaKey&&((e.ctrlKey&&!e.altKey)||(e.altKey&&!e.ctrlKey))&&(e.code==='Digit3'||e.code==='Digit5')){
      e.preventDefault();headKey(e.code==='Digit3'?'nose':'dh');return}
    if(!e.shiftKey&&!e.metaKey&&((e.ctrlKey&&!e.altKey)||(e.altKey&&!e.ctrlKey))&&CK[e.code]){
      e.preventDefault();csToggle(CK[e.code]);return}
    /* Ctrl+נ בתוך משנה = "נושא משנה" (שוב - מסיר); מחוץ למשנה - מודגש רגיל */
    if(e.ctrlKey&&!e.altKey&&!e.shiftKey&&e.code==='KeyB'){e.preventDefault();
      csToggle(el.closest&&el.closest('.main.mishna')&&OKCLS.indexOf('ns')>-1?'ns':'b');return}
    if(e.ctrlKey&&!e.altKey&&e.shiftKey&&e.code==='Space'){e.preventDefault();clearFmt();return}
    if(e.ctrlKey&&!e.altKey&&!e.shiftKey&&e.code==='Space'){e.preventDefault();setCs('');return}
    if(e.ctrlKey&&!e.altKey&&!e.shiftKey&&e.code==='KeyS'){e.preventDefault();capture(el);pubNow(1);flash('נשמר');return}
    if(e.ctrlKey&&!e.altKey&&e.key==='/'){e.preventDefault();keysCard();return}
    /* Ctrl+ז מבטל כותרת צד שנעשתה זה עתה, כל עוד לא הוקלד דבר אחריה */
    if(e.ctrlKey&&!e.altKey&&!e.shiftKey&&e.code==='KeyZ'&&SUNDO.length&&
       SUNDO[SUNDO.length-1].t>LASTIN&&(!UNDO.length||SUNDO[SUNDO.length-1].t>=UNDO[UNDO.length-1].t)){
      e.preventDefault();sUndo();return}
    if(e.ctrlKey&&!e.altKey&&!e.shiftKey&&e.code==='KeyZ'&&UNDO.length&&
       UNDO[UNDO.length-1].t>LASTIN){e.preventDefault();undoLast();return}
    /* Ctrl+ט (וגם Ctrl+Shift+ז): חזרה לפעולת ניקוי או סגנון שבוטלה זה עתה,
       כל עוד לא נעשה דבר אחריה. בכל מקרה אחר - ההקלדה שייכת לדפדפן. */
    if(e.ctrlKey&&!e.altKey&&!e.metaKey&&((!e.shiftKey&&e.code==='KeyY')||(e.shiftKey&&e.code==='KeyZ'))){
      const ru=REDO.length?REDO[REDO.length-1]:null, rs=SREDO.length?SREDO[SREDO.length-1]:null;
      const okU=ru&&ru.t>LASTIN&&(!UNDO.length||UNDO[UNDO.length-1].t<=ru.t);
      const okS=rs&&rs.t>LASTIN&&(!SUNDO.length||SUNDO[SUNDO.length-1].t<=rs.t);
      if(okU||okS){e.preventDefault();
        if(okU&&(!okS||ru.t>=rs.t))redoLast(); else sRedo();
        return}}
    /* Enter מפצל פסקה לשתיים באותו סגנון. בכותרת ובחלון אין פיצול:
       הם פסקה אחת בוורד מעצם טיבם. */
    if(e.key==='Enter'&&!e.shiftKey){
      e.preventDefault();
      clearTimeout(CAPT);capture(el);
      if(isHeadEl(el)){
        if(atEnd(el))newParaHead(el,'after');
        else if(atStart(el))newParaHead(el,'before');
        else splitHead(el);
        return}
      if(el.classList.contains('anchor')){
        /* כותרת צד היא שורה אחת בשוליים: Enter מעביר את הסמן לפסקה שלידה */
        const nx=el.closest('.row')&&el.closest('.row').querySelector('.main p[data-ek]');
        if(nx)placeCaret(nx.dataset.ek,0);
        return}
      if(el.tagName!=='P')return;
      if(atEnd(el))newParaP(el,'after');
      else if(atStart(el))newParaP(el,'before');
      else splitAtCaret(el);
      return}
    /* Ctrl+/: מסיר את סגנון הפסקה ומחזיר לרגיל, כמו בוורד */
    if(e.ctrlKey&&!e.altKey&&!e.shiftKey&&!e.metaKey&&e.code==='KeyQ'){e.preventDefault();plainPara();return}
    /* Delete בסוף פסקה מעלה את הפסקה הבאה ומצרפת אותה לנוכחית, כמו בוורד.
       הפסקה המאוחדת נושאת את סגנון העליונה (mergeBack), וסגנונות התו של
       המילים שעלו נשמרים כי האיחוי הוא איחוי של ה-HTML של שתיהן. */
    if(e.key==='Delete'&&!e.ctrlKey&&!e.altKey&&!e.shiftKey&&(el.tagName==='P'||isHeadEl(el))&&atEnd(el)){
      e.preventDefault();
      { const hs0=editHosts(),nx0=hs0[hs0.indexOf(el)+1];
        if(nx0&&phInfo(nx0)){phRemove(nx0);return} }
      const h=hostOf(el),lo=h&&neighbor(h,1);
      /* כותרת בצד אחד של האיחוי: שינוי מבנה של כותרות */
      if(h&&lo&&(isHeadEl(el)||lo.kind==='head')){
        clearTimeout(CAPT);capture(el);hMerge(h,lo,el);return}
      if(el.tagName!=='P'){flash('אין שורה אחריה לצרף');return}
      /* כותרת צד של השורה הבאה (חלון במסילה) אינה השורה הבאה: מדלגים עליה, והאיחוי מוחק אותה */
      const hs=editHosts();let j=hs.indexOf(el)+1;
      while(hs[j]&&hs[j].classList.contains('anchor'))j++;
      const nx=hs[j];
      if(!nx||nx.tagName!=='P'){flash('אין פסקה אחריה לצרף');return}
      clearTimeout(CAPT);capture(el);capture(nx);
      mergeBack(nx);
      return}
    /* מחיקה אחורה בתו הראשון של פסקה מאחדת אותה עם הקודמת */
    if(e.key==='Backspace'&&(el.tagName==='P'||isHeadEl(el))&&atStart(el)){
      e.preventDefault();
      if(phInfo(el)){phRemove(el);return}
      { const hs1=editHosts(),pv=hs1[hs1.indexOf(el)-1];
        if(pv&&phInfo(pv)){phRemove(pv);return} }
      clearTimeout(CAPT);capture(el);
      const h=hostOf(el),up=h&&neighbor(h,-1);
      if(h&&(isHeadEl(el)||(up&&up.kind==='head'))){
        if(!up){flash('אין שורה לפניה לאחד איתה');return}
        hMerge(up,h,el);return}
      mergeBack(el);
      return}
  });
  document.addEventListener('paste',e=>{
    if(!EDIT||!e.target.isContentEditable)return;
    e.preventDefault();
    const t=(e.clipboardData||window.clipboardData).getData('text/plain').replace(/\s+/g,' ');
    /* 17.11.2026: מעוין שהועתק (לחיצה על המעוין שבצד השורה) - מודבק כסימן בצד השורה, לא כאות בתוכה */
    if(t.trim()&&MU_RE.test(t)&&/[\u25C6\u25C7\u2666\u2756\u2B25\u2B26\u2B29\u2B2A]/.test(t)&&muToggle(true))return;
    document.execCommand('insertText',false,t)});
  /* לחיצה על המעוין שבצד השורה (בדף הרגיל ובמצב דפוס): מעתיקה אותו, להדבקה בתחילת שורות אחרות */
  window.lgMuCopy=function(ev){try{const rw=ev.target&&ev.target.closest&&ev.target.closest('.row');if(!rw)return false;
    const p=[...rw.querySelectorAll(':scope > .main > p.mu')].find(q=>{const r=q.getBoundingClientRect(),lh=parseFloat(getComputedStyle(q).lineHeight)||20;
      return ev.clientY>=r.top-2&&ev.clientY<=r.top+lh+2&&ev.clientX>r.right+1&&ev.clientX<r.right+40});if(!p)return false;
    ev.preventDefault();ev.stopPropagation();
    const ta=document.createElement('textarea');ta.value='\u25C6';ta.style.cssText='position:fixed;top:0;left:0;opacity:0';document.body.appendChild(ta);ta.select();
    try{document.execCommand('copy')}catch(x){}ta.remove();try{navigator.clipboard.writeText('\u25C6')}catch(x){}
    (window.top.flash||flash)('המעוין הועתק. עמוד בשורה אחרת ולחץ Ctrl+V - הוא יעמוד בצד השורה');return true}catch(x){return false}};
  document.addEventListener('mousedown',ev=>{if(EDIT)window.lgMuCopy(ev)},true);
  document.addEventListener('focusin',edFocus);
  document.addEventListener('focusout',edBlur);
  document.addEventListener('input',e=>{const el=e.target.closest&&e.target.closest('[contenteditable="true"]');
    if(EDIT&&el){LASTIN=Date.now();captureSoon(el)}});
  document.addEventListener('selectionchange',()=>{if(EDIT)styLater()});
  document.addEventListener('mousedown',e=>{
    if($('#stybar')&&e.target.closest&&!e.target.closest('#stybar')&&!e.target.closest('[contenteditable="true"]'))hideSty()});
  if(location.hash.indexOf('admin')>-1){try{localStorage.setItem(AKEY,'1')}catch(e){}}
  if(isAdmin())document.body.classList.add('adm');
  /* דף שמוגש מן הגשר רץ במחשב של בעל הפרויקט עצמו, ואין שום טעם
     לשאול בו מילת מנהל: מי שהגיע לכאן כבר עבר את כל מה שמילה כזאת
     אמורה לבדוק. */
  if(ONGESHER){try{localStorage.setItem(AKEY,'1')}catch(e){}}
  /* כניסה אחרי יציאה שבה התור לא נשלח: התיקונים שמורים במכשיר, ונשלחים עכשיו */
  {let pd=false;try{pd=localStorage.getItem(PDKEY)==='1'}catch(e){}
   if(isAdmin()&&(pd||ED.some(e=>!e.pub))){
     PUBDIRTY=true;
     setTimeout(()=>{toast('תיקונים שהמתינו מהביקור הקודם נשלחים עכשיו.',3000);pubNow(0)},3000)}
   else PUBLAST=pubBody().replace(/"when":"[^"]*",?/,'')}

  /* =================== נקודת הקליטה: הצעות, תור המנהל, סנכרון ===================
     האתר סטטי, ולכן עד כאן הצעת תיקון נשמרה רק בדפדפן של המציע ואיש לא
     ראה אותה. מעתה יש נקודת קליטה אחת, קטנה וחינמית (Cloudflare Worker,
     worker/leokmei-suggest), נפרדת לגמרי מממלכת הזוהר:
       - כל לומד: "הצע תיקון" שולח לשם. אין רשת - נשמר במכשיר ונשלח
         בטעינה הבאה. אין מייל, אין העתקה, אין הורדה.
       - המנהל: תג "הצעות ממתינות (N)" בסרגל, פאנל שבו כל הצעה על
         השורה שלה, ושלושה כפתורים: קבל / ערוך וקבל / דחה. "קבל" הופך
         את ההצעה לעריכת מנהל רגילה - מוחלת מיד, ונקלטת לוורד בלילה
         בשם "הצעה מהאתר - <שם המציע>".
       - עריכות המנהר נשמרות גם בנקודת הקליטה, ולכן מה שנערך בטאבלט
         נראה במחשב. הקליטה הלילית לוורד קוראת משם.
       - כל לומד מקבל את העריכות שהתקבלו ישר משם בטעינת הדף (בלי
         שמות), עוד לפני שהבנייה מן הוורד הגיעה.
     קריאת התור ושינוי סטטוס דורשים מפתח סודי שנשמר ב-Worker בלבד;
     המנהל מזין אותו פעם אחת בכל מכשיר. מילת המנהל נשארת שער נוחות
     להצגת כפתור העריכה בלבד. */
  /* בבדיקה מקומית בלבד (localhost) אפשר להפנות לנקודת קליטה מקומית: localStorage 'lg-api' */
  const SUGGEST_API=(location.hostname==='localhost'&&lsGet('lg-api'))||'https://leokmei-suggest.m7654301.workers.dev';
  const ADMKEY='lg-adm', SGOUT='lg-sgout-'+SLUG, TKEY2='lg-tomb-'+SLUG;
  function admKey(){try{return localStorage.getItem(ADMKEY)||''}catch(e){return ''}}
  async function api(path,opt){
    const o=Object.assign({headers:{}},opt||{});
    o.headers['content-type']='application/json; charset=utf-8';
    const k=admKey();
    /* המילה (בעברית) הוקלדה פעם כמפתח: אינה כותרת תקינה. מנקים, ומבקשים כניסה מחדש */
    if(k&&/[^\x00-\xff]/.test(k)){try{localStorage.removeItem(ADMKEY)}catch(e){}
      throw new Error('נשמרה כאן מילה במקום מפתח. לחץ שוב והקלד את מילת המנהל.')}
    if(k)o.headers['x-admin-key']=k;
    const r=await fetch(SUGGEST_API+path,o);
    let j=null;try{j=await r.json()}catch(e){}
    if(!r.ok||!j||!j.ok){const e=new Error((j&&j.error)||('שגיאה '+r.status));e.status=r.status;e.j=j;throw e}
    return j}
  function toast(msg,ms){let h=$('#toast');
    if(!h){h=document.createElement('div');h.className='hint';h.id='toast';document.body.appendChild(h)}
    h.textContent=msg;clearTimeout(h.__t);h.__t=setTimeout(()=>h.remove(),ms||3200)}

  /* ---- המבקר: הצע תיקון ---- */
  let SG=[]; try{SG=JSON.parse(localStorage.getItem(SGOUT)||'[]')}catch(e){SG=[]}
  let PICK=false, SGBUSY=false;
  function saveSG(){try{localStorage.setItem(SGOUT,JSON.stringify(SG))}catch(e){}}
  function unitOf(el){const r=el.closest('.row');if(!r)return{daf:'',uid:''};
    let x=r,daf='';while(x){const d=x.querySelector('.dafmark');if(d){daf=d.dataset.daf||d.textContent;break}x=x.previousElementSibling}
    return {daf,uid:(r.id||'').replace(/^u/,'')}}
  function suggest(){
    const s=window.getSelection();
    const t=s&&String(s).trim();
    if(t&&s.rangeCount&&$('#flow').contains(s.getRangeAt(0).commonAncestorContainer)){
      let el=(s.getRangeAt(0).commonAncestorContainer.nodeType===1
                ?s.getRangeAt(0).commonAncestorContainer
                :s.getRangeAt(0).commonAncestorContainer.parentElement);
      el=(el.closest&&el.closest('[data-ek]'))||el;
      openSg(t,el);return}
    setPick(true)}
  function setPick(on){PICK=on;document.body.classList.toggle('pick',on);
    let h=$('#hint');
    if(on&&!h){h=document.createElement('div');h.className='hint';h.id='hint';
      h.textContent='לחץ על הקטע שברצונך להעיר עליו. Esc לביטול.';document.body.appendChild(h)}
    else if(!on&&h)h.remove()}
  $('#flow').addEventListener('click',e=>{
    if(!PICK)return;
    const el=e.target.closest('.main p, .anchor, .main.dh, .main.nose');
    if(!el)return;
    e.preventDefault();setPick(false);openSg(txtOf(el).trim(),el)});
  function openSg(text,el){
    const u=unitOf(el);
    const m=document.createElement('div');m.className='modal';m.id='sgm';
    m.innerHTML='<div class="box"><h3>הצעת תיקון</h3>'+
      '<div class="ref">'+esc(D.masechet)+(u.daf?' · דף '+esc(u.daf):'')+'</div>'+
      '<div class="sel">'+esc(text)+'</div>'+
      '<label for="sgn">הנוסח המוצע, או ההערה</label><textarea id="sgn" maxlength="1900" placeholder="כתוב כאן את הנוסח המוצע במקום הקטע, או הערה"></textarea>'+
      '<label for="sgw">שמך (לא חובה)</label><input id="sgw" maxlength="80" value="'+esc(localStorage.getItem('lg-sg-name')||'')+'">'+
      '<input id="sgh" name="website" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px;top:-9999px;opacity:0;height:0" aria-hidden="true">'+
      '<div class="btns"><button class="go" id="sgok">שלח לעורך</button>'+
      '<button onclick="closeSg()">ביטול</button></div></div>';
    document.body.appendChild(m);
    m.addEventListener('click',e=>{if(e.target===m)closeSg()});
    $('#sgn').focus();
    $('#sgok').onclick=()=>{
      const note=$('#sgn').value.trim();
      if(!note){alert('כתוב מה להציע.');return}
      if(/(https?:\/\/|www\.)/i.test(note)){alert('הצעה שיש בה קישור אינה מתקבלת.');return}
      const name=$('#sgw').value.trim();
      try{localStorage.setItem('lg-sg-name',name)}catch(e){}
      const rec={slug:SLUG,masechet:D.masechet,daf:u.daf,uid:u.uid,k:(el&&el.dataset&&el.dataset.ek)||'',
                 ctx:ctxOf(el),was:text,note,name,hp:$('#sgh').value,t:Date.now(),sent:0};
      SG.push(rec);saveSG();closeSg();sgSend()};
  }
  function closeSg(){const m=$('#sgm');if(m)m.remove()}
  async function sgSend(){
    if(SGBUSY)return;SGBUSY=true;let ok=0,fail=0,why='';
    for(const g of SG){
      if(g.sent)continue;
      try{const j=await api('/suggest',{method:'POST',body:JSON.stringify(g)});g.sent=1;g.id=j.id;ok++}
      catch(e){why=e.message||'';if(/קישור|נדחה|מדי/.test(why)){g.sent=1;g.bad=why}else fail++}
    }
    saveSG();SGBUSY=false;
    if(ok)toast('ההצעה נשלחה לעורך. תודה רבה.');
    else if(fail)toast('אין חיבור כרגע. ההצעה נשמרה במכשיר ותישלח בטעינה הבאה.',4500);
    else if(why)toast(why,4500);
    drawSg()}
  function drawSg(){const box=$('#sgb');if(!box)return;
    let h='';
    SG.forEach((g,i)=>{h+='<div class="sgrow"><small>'+esc(g.daf||'')+' · '+HD.date(g.t)+
      ' · '+(g.bad?'<span style="color:#a83c2f">לא התקבלה: '+esc(g.bad)+'</span>':(g.sent?'נשלחה לעורך':'ממתינה לשליחה'))+'</small> <q>'+esc((g.was||'').slice(0,80))+'</q>'+
      '<b>'+esc(g.note)+'</b></div>'});
    if(!SG.length)h='<div class="edsum">עדיין לא הצעת דבר. סמן טקסט בדף, ולחץ "הצע תיקון".</div>';
    else h+='<div style="margin-top:12px"><button onclick="sgClear()">נקה את הרשימה במכשיר</button></div>';
    box.innerHTML=h}
  function sgClear(){if(SG.some(g=>!g.sent)&&!confirm('יש הצעה שטרם נשלחה. למחוק בכל זאת?'))return;SG=[];saveSG();drawSg()}
  document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(PICK)setPick(false);closeSg()}});
  if(SG.some(g=>!g.sent))setTimeout(sgSend,2500);

  /* ---- החלפת קטע בתוך HTML, בלי לאבד את סגנונות התו ---- */
  function replaceInHTML(h,was,now){
    const d=document.createElement('div');d.innerHTML=h;
    const w=document.createTreeWalker(d,NodeFilter.SHOW_TEXT);const ns=[];let n;
    while(n=w.nextNode())ns.push(n);
    const full=ns.map(x=>x.nodeValue).join('');
    const k=full.indexOf(was);if(k<0)return null;
    let pos=0,first=true;
    for(const x of ns){const L=x.nodeValue.length,a=pos,b=pos+L;pos=b;
      if(b<=k||a>=k+was.length)continue;
      const lo=Math.max(k-a,0),hi=Math.min(k+was.length-a,L);
      x.nodeValue=x.nodeValue.slice(0,lo)+(first?now:'')+x.nodeValue.slice(hi);first=false}
    d.normalize();return d.innerHTML}

  /* ---- המנהל: תור ההצעות ---- */
  let QQ=[],QQTOT=0,QQERR='',QQTIMER=null;
  /* נשמר לפי גרסת הנתונים (DV): כל הקוראים קוראים בלבד, ואינם משנים את הרשומות */
  let SFC=null;
  function slotsFull(){if(SFC&&SFC.v===DV&&SFC.p===D.pages&&SFC.n===D.pages.length)return SFC.out;const out=[];
    D.pages.forEach((p,pi)=>p.units.forEach(u=>{
      const add=(kk,h,c)=>out.push({pi,daf:p.daf,id:u.id,k:'u'+u.id+kk,h,c:c||'',t:plain(h)});
      if(u.k==='u'){ if(u.a)add('.0',u.a);
        u.l.forEach((l,i)=>add('.'+(i+1),l[1],l[0])); }
      else if(u.k==='m'){ u.l.forEach((l,i)=>add('.'+(i+1),l[1],l[0])); }
      else if(u.k==='dh'||u.k==='nose'){ add('.0',u.a); }
      if(u.k!=='u'&&u.w)add('.w',u.w);
    }));
    SFC={v:DV,p:D.pages,n:D.pages.length,out};return out}
  /* מאתר את השורה של הצעה: מפתח המקום תחילה, אחר כך היחידה, ולבסוף
     ההקשר - ורק התאמה אחת ויחידה. לא אותרה - לעולם אינה נתלית בשורה
     אחרת; היא עולה ל"הצעות שלא אותרו". */
  function sqLocate(g,S){
    const has=s=>s.t.indexOf(g.was)>-1||nonik(s.t).indexOf(nonik(g.was))>-1;
    if(g.k){const s=S.find(x=>x.k===g.k);if(s&&has(s))return s}
    if(g.uid){const c=S.filter(x=>String(x.id)===String(g.uid)&&has(x));if(c.length===1)return c[0]}
    const k0=dafKey(g.daf);
    let c=S.filter(x=>{const k=dafKey(x.daf);return (k0===null||k===null||Math.abs(k-k0)<=1)&&has(x)});
    if(c.length>1&&g.ctx){const i=x=>S.indexOf(x);
      c=c.filter(x=>{const p=S[i(x)-1],n=S[i(x)+1];
        return (!g.ctx.b||(p&&p.t.slice(-40)===g.ctx.b))&&(!g.ctx.a||(n&&n.t.slice(0,40)===g.ctx.a))})}
    return c.length===1?c[0]:null}
  async function queueLoad(){
    if(!isAdmin()||!admKey()){sqBadge();return}
    try{const j=await api('/queue?slug='+SLUG);QQ=j.items||[];QQTOT=j.total||0;QQERR=''}
    catch(e){QQERR=e.message||'שגיאה'}
    sqBadge();sqMark();
    if($('#sgq')&&$('#sgq').classList.contains('open'))drawSq()}
  function sqBadge(){const b=$('#sqbtn');if(!b)return;
    if(!isAdmin()){b.style.display='none';return}
    b.style.display='';
    b.innerHTML='<svg class="ic" aria-hidden="true"><use href="#i-inbox"/></svg>'+(admKey()?('הצעות ממתינות<span class="badge">'+QQ.length+'</span>'+(QQTOT>QQ.length?' <small>(בכל המסכתות: '+QQTOT+')</small>':'')):'הצעות ממתינות - הזן מפתח');
    b.classList.toggle('on',QQ.length>0)}
  function sqMark(){const f=$('#flow');if(!f)return;
    f.querySelectorAll('.sgp').forEach(x=>x.classList.remove('sgp'));
    if(!isAdmin()||!QQ.length)return;
    const S=slotsFull();
    for(const g of QQ){const s=sqLocate(g,S);if(!s)continue;
      const el=f.querySelector('[data-ek="'+s.k+'"]');if(el)el.classList.add('sgp')}}
  function sqOpen(){if(!admKey()){admKeyAsk();return}panel('sgq');drawSq();queueLoad()}
  function drawSq(){const box=$('#sgqb');if(!box)return;
    const S=slotsFull();let h='';
    if(QQERR)h+='<div class="edsum" style="color:#a83c2f">לא ניתן לקרוא את התור: '+esc(QQERR)+'</div>';
    const lost=[],ok=[];
    QQ.forEach(g=>{const s=sqLocate(g,S);(s?ok:lost).push([g,s])});
    if(lost.length){h+='<h3>הצעות שלא אותרו</h3>';
      lost.forEach(([g])=>{h+=sqRow(g,null)})}
    h+='<h3>'+ok.length+' הצעות ממתינות ב'+esc(D.masechet)+'</h3>';
    if(!ok.length&&!lost.length)h+='<div class="edsum">אין הצעות ממתינות.</div>';
    ok.forEach(([g,s])=>{h+=sqRow(g,s)});
    box.innerHTML=h}
  function sqRow(g,s){
    const when=HD.dateTime(g.t);
    const ctxH=s?esc(s.t).replace(esc(g.was),'<mark>'+esc(g.was)+'</mark>'):'';
    return '<div class="sgrow'+(s?'':' edlost')+'" data-id="'+esc(g.id)+'">'+
      '<small>'+esc(g.daf||'')+(g.name?' · '+esc(g.name):' · בלי שם')+' · '+when+'</small>'+
      (s?'<div class="sqctx">'+ctxH+'</div>':'<q>'+esc(g.was.slice(0,120))+'</q><small>לא אותר בקובץ הנוכחי</small>')+
      '<b>'+esc(g.note)+'</b>'+
      (s?'<button onclick="sqDecide(\''+esc(g.id)+'\',\'accepted\')">קבל</button>'+
         '<button onclick="sqDecide(\''+esc(g.id)+'\',\'edited\')">ערוך וקבל</button>'+
         '<button onclick="sqJump(\''+esc(g.id)+'\')">הצג</button>':'')+
      '<button onclick="sqDecide(\''+esc(g.id)+'\',\'rejected\')">דחה</button></div>'}
  /* תיקון טקסט שהתקבל עכשיו: הנתונים והשורה שלו בלבד */
  function applyTextNow(e){
    const h=e.nowH!==undefined?e.nowH:esc(e.now);
    dataSet(e.k,h);
    if(e.ps!==undefined)dataCls(e.k,e.ps);
    e._ap=1;e._cur=e.now;SLOTS=null;
    const el=$('#flow').querySelector('[data-ek="'+e.k+'"]');
    if(el){setHTML(el,h);el.dataset.edited='1'}}
  function sqJump(id){const g=QQ.find(x=>x.id===id);if(!g)return;const s=sqLocate(g,slotsFull());if(s)jump(s.pi,s.id)}
  async function sqDecide(id,st){
    const g=QQ.find(x=>x.id===id);if(!g)return;
    let edit=null,now='';
    if(st!=='rejected'){
      const s=sqLocate(g,slotsFull());
      if(!s){alert('ההצעה לא אותרה בקובץ הנוכחי ואי אפשר להחיל אותה.');return}
      now=g.note;
      if(st==='edited'){const v=prompt('הנוסח שייכנס במקום הקטע המסומן:',g.note);if(v===null)return;now=v.trim();if(!now)return}
      /* נקודת המוצא היא הנוסח שעל המסך: אם השורה כבר נערכה, ההצעה
         חלה על הנוסח המתוקן, ו"הנוסח שהיה" נשאר זה שבוורד. */
      const old=ED.find(x=>x.k===s.k);
      const curT=old?old.now:s.t, curH=old?(old.nowH!==undefined?old.nowH:esc(old.now)):s.h;
      const wasT=old?old.was:s.t, wasH=old?(old.wasH!==undefined?old.wasH:s.h):s.h;
      if(curT.indexOf(g.was)<0){alert('הקטע שהוצע עליו התיקון כבר אינו בשורה הזאת.');return}
      const nowH=replaceInHTML(curH,g.was,now);
      const nowT=curT.replace(g.was,now);
      const cls=(s.c||'').split(' ').filter(c=>PCLS.indexOf(c)>-1).join(' ');
      edit={k:s.k,was:wasT,now:nowT,wasH,nowH:nowH!==null?nowH:esc(nowT),wasP:old?old.wasP:cls,
            daf:s.daf,ctx:{b:'',a:''},t:Date.now(),pub:0,by:'הצעה מהאתר'+(g.name?' - '+g.name:''),sg:g.id};
      if(old&&old.ps!==undefined){edit.ps=old.ps;edit.psw=old.psw}
      if(old)ED=ED.filter(x=>x!==old);
      ED.push(edit);saveED();
    }
    try{await api('/decide',{method:'POST',body:JSON.stringify({id,st,now,edit,sty:D.sty})})}
    catch(e){alert('ההכרעה לא נרשמה: '+e.message);return}
    QQ=QQ.filter(x=>x.id!==id);QQTOT=Math.max(0,QQTOT-1);
    if(edit){applyTextNow(edit);drawEd();pubSoon();syncSoon();toast('התיקון הוחל.')}
    else toast('ההצעה נדחתה ועברה לארכיון.');
    sqBadge();drawSq()}
  /* כניסה במילת המנהל: המילה נבדקת בנקודת הקליטה והמכשיר מקבל אסימון מכשיר */
  async function admWordLogin(word){
    try{
      const dev=(/iPad|Tablet|Android|Mobile/i.test(navigator.userAgent)?'טאבלט או טלפון':'מחשב')+' · '+HD.date(Date.now());
      const j=await api('/auth',{method:'POST',body:JSON.stringify({word:word.trim(),label:dev})});
      try{localStorage.setItem(ADMKEY,j.token);localStorage.setItem(AKEY,'1')}catch(e){}
      document.body.classList.add('adm');
      toast('המכשיר הזה זוהה. אין צורך להקליד שוב את המילה.',4500);
      sqBadge();netInit(true);return true
    }catch(e){
      alert(/נכונה/.test(e.message||'')?'המילה אינה נכונה.':'לא ניתן להתחבר כרגע: '+(e.message||'שגיאה'));return false}}
  async function admKeyAsk(){
    const cur=admKey();
    const v=await askWord('מילת המנהל של לאוקמי גירסא','פעם אחת בכל מכשיר. אפשר גם להדביק את המפתח הארוך. נשמר רק בדפדפן הזה. להסרה - מחק את התוכן ולחץ אישור.',/[^\x00-\xff]/.test(cur)?'':'');
    if(v===null)return Promise.resolve(false);
    const t=v.trim();
    if(!t){try{localStorage.removeItem(ADMKEY)}catch(e){}sqBadge();return Promise.resolve(false)}
    if(/[^\x00-\xff]/.test(t))return admWordLogin(t);
    try{localStorage.setItem(ADMKEY,t);localStorage.setItem(AKEY,'1')}catch(e){}
    netInit(true);sqBadge();return Promise.resolve(true)}

  /* רשימת המכשירים המוכרים, וביטול של מכשיר */
  async function devModal(){
    const old=$('#devm');if(old){old.remove();return}
    const m=document.createElement('div');m.className='modal';m.id='devm';
    m.innerHTML='<div class="box"><h3>המכשירים המוכרים</h3><div id="devl">טוען…</div><div class="btns"><button onclick="devModal()">סגירה</button></div></div>';
    document.body.appendChild(m);
    m.addEventListener('click',e=>{if(e.target===m)m.remove()});
    try{
      const j=await api('/devices');
      /* פרומפט 74: סוג המכשיר ושימוש אחרון, וקישור למסך קישורי הכניסה האישיים (k.html) */
      $('#devl').innerHTML=(j.devices.length?j.devices.map(d=>'<div class="sgrow"><b>'+esc(d.label||'מכשיר')+'</b> <small>'+(d.kind?esc(d.kind)+' · ':'')+'הוכר ב-'+
        HD.date(d.created)+(d.seen?' · שימוש אחרון '+HD.date(d.seen):'')+'</small> <button data-id="'+esc(d.id)+'" onclick="devRevoke(this.dataset.id)">ביטול המכשיר</button></div>').join('')
        :'<div class="edsum">אין מכשירים מוכרים בנקודת הקליטה.</div>')+
        '<div class="edsum" style="margin-top:8px"><a href="/k.html" target="_blank" rel="noopener">קישורי כניסה אישיים: הנפקה וביטול</a></div>';
    }catch(e){$('#devl').textContent='לא ניתן לקרוא את הרשימה: '+(e.message||'')}}
  async function devRevoke(id){
    if(!confirm('לבטל את המכשיר הזה? הוא יתבקש להקליד שוב את מילת המנהל.'))return;
    try{await api('/devices/revoke',{method:'POST',body:JSON.stringify({id})});toast('המכשיר בוטל.');devModal();devModal()}
    catch(e){alert('הביטול לא נרשם: '+(e.message||''))}}
  /* ---- סנכרון עריכות המנהל בין מכשירים ---- */
  let TOMB=[]; try{TOMB=JSON.parse(localStorage.getItem(TKEY2)||'[]')}catch(e){TOMB=[]}
  let SYNCT=null,SYNCBUSY=false,EDRO=false;
  /* 23.12.2026 (שקלים כב.): ביטול ועריכה חדשה באותו מקום ובאותה אלפית שנייה - השרת בחר בביטול, והכותרת נעלמה. זמן הביטול
     נלקח מאותו מונה של הקבלה (__SKMT, tools/sakem_ui.js), ולכן הוא אחרי העריכה שהוא מבטל ולפני זו שבאה במקומה */
  function tomb(k){const t=Math.max(Date.now(),(window.__SKMT||0)+1);window.__SKMT=t;window.__SKMTOMB=1;TOMB.push({k,del:1,t});TOMB=TOMB.slice(-300);if(PRNRO)return;try{localStorage.setItem(TKEY2,JSON.stringify(TOMB))}catch(e){}}
  /* שינוי מבנה (פיצול/איחוי) אין לו מפתח מקום, ומפתחו לסנכרון נגזר מזמנו */
  function edKeys(){ED.forEach(e=>{if(e.op==='struct'&&!e.k)e.k='s'+e.t})}
  /* 18.11.2026 (מהירות): pend - רק מה שטרם פורסם (והמצבות). השרת מאחד לפי מפתח וזמן, ולכן אין צורך לשלוח
     בכל פרסום את כל עריכות המסכת: בשבת זה היה כ-2.7MB בכל טעינה ובכל פרסום, דרך קו ההעלאה החלש. */
  /* 22.12.2026 (ערכין, תמורה, ברכות: אישורים שנרשמו "התקבל" ונעלמו מן הנוסח): השרת קורא את רשומת המסכת, ממזג וכותב
     אותה כולה, והקריאה יכולה להיות ישנה בדקה ויותר. פרסום שבא מיד אחרי קודמו דרס אותו, והריפוי (pubHeal) נדחה כל עוד
     ממשיכים לאשר. לכן כל פרסום נושא גם את מה שפורסם מן המכשיר הזה בעשרים הדקות האחרונות (pub הוא זמן הפרסום) */
  function edOut(pend){edKeys();const rc=Date.now()-20*60000;return ED.filter(e=>!e.lost&&!(pend&&e.pub&&!(e.pub>rc))).map(e=>e.op==='struct'
      ? {k:e.k,op:'struct',kind:e.kind,texts:e.texts,res:e.res,resT:e.resT,psw:e.psw,cl:e.cl,daf:e.daf,t:e.t,by:e.by,ins:e.ins,where:e.where}
      : {k:e.k,was:e.was,now:e.now,wasH:e.wasH,nowH:e.nowH,
         ps:e.ps,psw:e.psw,wasP:e.wasP,daf:e.daf,ctx:e.ctx,t:e.t,by:e.by,sg:e.sg}).concat(TOMB)}
  function mergeIn(list){edKeys();let changed=false;const by={};ED.forEach(e=>by[e.k]=e);const dd=edDone().s;const gone=new Set();let pos=null;
    const have=new Set(ED.filter(e=>!e.del).map(edCSig));
    for(const e of edDedup(list)){const o=by[e.k];
      if(!o&&!e.del&&dd.has(edSig(e)))continue;      /* כבר בבסיס */
      if(!o&&!e.del&&have.has(edCSig(e)))continue;   /* אותה עריכה, תחת מפתח אחר (13.11.2026) */
      if(e.del){if(o&&(o.t||0)<=(e.t||0)){gone.add(o);delete by[e.k];changed=true}continue}
      if(!o||(o.t||0)<(e.t||0)){const n=Object.assign({pub:o?o.pub:1},e);n._sig=String(e.k)+'|'+(e.t||0);
        if(o&&o._ap&&o.op!=='struct')n._cur=o.now;    /* הנתונים כבר נושאים את הנוסח הישן שלה */
        if(o&&o._ap&&o.op==='struct')n._ap=1;           /* מבנה שכבר הוחל - אינו מוחל פעמיים */
        if(o){if(!pos)pos=new Map(ED.map((x,i)=>[x,i]));const ix=pos.get(o);ED[ix]=n;pos.set(n,ix)}else ED.push(n);by[e.k]=n;changed=true}
      else if(e.ing&&!o.ing){o.ing=e.ing}}
    if(gone.size)ED=ED.filter(x=>!gone.has(x));
    if(changed)saveED();return changed}
  /* הסנכרון בין מכשירים הוא חלק מאותו פרסום מרוכז (pubNow כותב את אותה
     רשימה לאותה נקודת קליטה), ולכן אינו נשלח בנפרד על כל תיקון */
  function syncSoon(){queuePub()}
  async function syncNow(){
    if(!isAdmin()||!admKey()||SYNCBUSY)return;SYNCBUSY=true;
    try{const j=await api('/edits',{method:'PUT',body:JSON.stringify({slug:SLUG,edits:PRNRO?[]:edOut(1),sty:D.sty})});
      const srv=(j.doc&&j.doc.edits)||[];
      /* ריפוי: עריכה שסומנה כמפורסמת ואינה בשרת (שחזור, מחיקה בשרת) נשלחת שוב בפרסום הבא - כמו בשליחה המלאה שהייתה כאן */
      if(!PRNRO&&j.doc){const sk=new Set(srv.map(e=>e.k));let lost=0;
        for(const e of ED)if(e.pub&&!e.lost&&e.op!=='struct'&&!sk.has(e.k)&&!edDone().s.has(edSig(e))){e.pub=0;lost++}
        if(lost)queuePub()}
      if(mergeIn(srv))applyIncoming()}
    catch(e){if(/אין הרשאה/.test(e.message||''))devRevoked()}
    SYNCBUSY=false}
  /* עריכות שהגיעו ממכשיר אחר: מוחלות על הנתונים, ועל המסך רק בשורות
     שהשתנו - ולעולם לא בשורה שהסמן בתוכה */
  function applyIncoming(){
    const snaps=D.pages.map((p,i)=>snapOf(i));
    applyStruct();
    patchPages(snaps,true);
    applyEdits();drawEd()}
  /* המכשיר הזה כבר אינו מוכר (בוטל מרשימת המכשירים) */
  function devRevoked(){
    try{localStorage.removeItem(ADMKEY);localStorage.removeItem(AKEY)}catch(e){}
    document.body.classList.remove('adm');
    toast('המכשיר הזה כבר אינו מוכר כמכשיר מנהל. להפעלת העריכה מחדש הקלד את מילת המנהל.',6000);
    sqBadge()}
  /* ---- בטעינה: המנהל מושך את התור ואת העריכות; הלומד מקבל את מה
     שהתקבל ---- */
  async function netInit(force){
    /* 17.11.2026: המסגרת של מצב הדפוס מקבלת את הנתונים מדף המנהל (כולל כל העריכות). עד כאן גם היא משכה מן השרת את
       כל רשימת העריכות של המסכת (מאות קילובייט) והחילה אותה שוב - עבודה כפולה בכל פתיחה של מצב הדפוס */
    if(PRNRO&&new URLSearchParams(location.search).get('pm')==='1')return;
    /* פרומפט 77: עריכות שלא נקלטו - התראה למנהל (אחרי שהעריכות מן השרת כבר בדף) */
    if(isAdmin()&&!PRNRO&&!admKey())setTimeout(foldAlerts,2500);
    if(isAdmin()&&admKey()){
      await syncNow();window.__LGSYNC=Date.now();queueLoad();if(!PRNRO)setTimeout(foldAlerts,2500);   /* פרומפט 36: בדיקת ההתיישנות של סכם ממתינה לזה */
      clearInterval(QQTIMER);QQTIMER=setInterval(queueLoad,60000);
      return}
    if(isAdmin())return;
    /* הפקת PDF (6.11.2026): שירות ההדפסה פותח את הדף כמבקר. עד היום מנוע העימוד התחיל לעבוד לפני
       שהתיקונים שפורסמו הגיעו מהשרת, וכשהגיעו הם נכתבו לתוך הדף באמצע העימוד: הקובץ יצא בלי
       התיקונים, או משובש. מעכשיו העימוד מחכה להבטחה הזו (window.__LIVE), והתיקונים מוחלים בבת אחת לפני
       שהוא מתחיל. */
    const PRNQ=new URLSearchParams(location.search).get('print')==='1';
    const job=liveLoad(PRNQ);
    if(PRNQ)window.__LIVE=job;
    return job}
  async function liveLoad(PRNQ){
    try{let j=await api('/live?slug='+SLUG);
      /* 8.11.2026: שירות ההדפסה רץ במקום אחר בעולם, ושם השרת עלול להחזיק עד כדקה את הגרסה הקודמת של התיקונים.
         הלקוח שולח את חותמת הגרסה שהוא רואה (et); כאן מחכים עד שהיא מגיעה, ומדווחים מה הוחל (__LIVET). */
      const want=PRNQ?+(new URLSearchParams(location.search).get('et')||0):0;
      for(let k=0;want&&k<15&&((j.doc&&j.doc.t)||0)<want;k++){await new Promise(r=>setTimeout(r,2000));j=await api('/live?slug='+SLUG+'&_='+Date.now())}
      if(PRNQ)window.__LIVET=(j.doc&&j.doc.t)||0;
      const L=edDedup((j.doc&&j.doc.edits)||[]).filter(e=>!e.del);
      if(L.length){EDRO=true;ED=L.map(e=>Object.assign({pub:1},e));
        /* תיקונים מהשרת מוחלים על השורות שהשתנו בלבד: בעבר נבנה כל הפרק
           מחדש (2.5 שניות בטלפון איטי) והלומד נזרק לתחילתו (11.10.2026) */
        if(typeof applyStruct==='function'){
          if(BOOK||PRINTING||PRNQ){applyStruct();render(cur)}
          else{
            const [from,to]=winRange(),snaps=[];
            for(let i=from;i<=to;i++)snaps.push(snapOf(i));
            const c0=cur,a0=ALL;
            applyStructAsync().then(()=>{
              /* הלומד עבר פרק בינתיים: מציירים את הפרק החדש מן הנתונים המתוקנים */
              if(c0!==cur||a0!==ALL||BOOK||PRINTING||winRange()[0]!==from||winRange()[1]!==to){render(cur);return}
              patchPages(snaps,true);
              applyEdits()})}
        }else render(cur)}}
    catch(e){}}

  /* פרומפט 77 (22.11.2026): עריכה של המנהל שלא נקלטה - מופיעה לו מיד, ולא נעלמת בשקט ב-tlushot.
     הרשימה (fold/<מסכת>.json) נבנית מן התלושות של הקיפול ומן החסומות של שומר המשנה. מה שכבר נראה בדף
     (הנוסח החדש כבר נמצא באותו דף) אינו מוצג. "החל": מעבר לשורה, סימונה, והעתקת הנוסח החדש להדבקה בעריכה
     רגילה (כך העריכה נרשמת כמו כל עריכה, עם הנוסח שבדף עכשיו). "בטל": ההתראה יורדת (נשמר במכשיר). */
  function foldAlerts(){
    if(document.getElementById('flal'))return;
    const DK='lg-tl-dis-'+SLUG;let dis;try{dis=new Set(JSON.parse(localStorage.getItem(DK)||'[]'))}catch(e){dis=new Set()}
    fetch('fold/'+SLUG+'.json?_='+Date.now(),{cache:'no-store'}).then(r=>r.ok?r.json():null).then(j=>{
      if(!j||!j.edits)return;
      if(!SLOTS)SLOTS=slots();
      const WK=7*864e5,NOW=Date.now();
      /* פרומפט 86 (23.11.2026): מה שכבר בדף נבדק מול כל המסכת (ציון הדף והמפתח מתחלפים בקיפול), אחרי נרמול ניקוד,
         nbsp, פיסוק ומקפים; was==now (סגנון או רווח בלבד) אינו "עריכה שלא נקלטה". שרשרת פיצול באה כפריט אחד: now
         הוא השורות שלה, אחת בכל שורה, ונבדקת כל שורה לבדה */
      const AN=t=>nonik(String(t||'')).replace(/[\u00a0\u200e\u200f]/g,' ').replace(/[^\u05d0-\u05ea0-9a-zA-Z ]/g,' ').replace(/\s+/g,' ').trim();
      const ALLT=' '+SLOTS.map(s=>AN(s.t)).join(' ')+' ';
      const here=x=>String(x.now||'').split('\n').every(n=>{const a=AN(n);return a.length<6||ALLT.indexOf(' '+a+' ')>-1});
      const L=j.edits.filter(x=>!dis.has(x.t)&&(x.src==='mg'||!x.folded||NOW-Date.parse(x.folded)<WK)&&(x.src==='mg'||(AN(x.was)!==AN(x.now)&&!here(x))));
      if(!L.length)return;
      const st=document.createElement('style');st.textContent='#flal{position:fixed;bottom:14px;left:14px;z-index:9000;font:14px/1.4 inherit;direction:rtl}'+
        '#flal>button{background:#fff3cd;border:1px solid #c9a227;border-radius:16px;padding:5px 12px;cursor:pointer}'+
        '#flal .fp{display:none;position:absolute;bottom:38px;left:0;width:min(560px,92vw);max-height:60vh;overflow:auto;background:#fff;border:1px solid #bbb;border-radius:8px;box-shadow:0 4px 18px #0003;padding:8px}'+
        '#flal.op .fp{display:block}#flal .it{border-bottom:1px solid #eee;padding:6px 2px}#flal .it b{color:#7a5c00}'+
        '#flal .w{color:#a33;text-decoration:line-through}#flal .n{color:#155724}#flal .it button{margin-inline-start:6px;font-size:12px}'+
        '.flhl{outline:3px solid #c9a227!important;outline-offset:2px}';
      document.head.appendChild(st);
      const box=document.createElement('div');box.id='flal';
      const esc2=t=>String(t||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
      const draw=()=>{const R=L.filter(x=>!dis.has(x.t));
        if(!R.length){box.remove();return}
        box.innerHTML='<button type="button" data-a="tg">'+R.length+(R.length===1?' עריכה שלך לא נקלטה':' עריכות שלך לא נקלטו')+'</button>'+
          '<div class="fp"><div style="margin-bottom:6px">עריכות שלך שלא נכנסו לדף. "החל" מעביר לשורה ומעתיק את הנוסח החדש להדבקה. "בטל" מוריד את ההתראה.'+
          (R.length>1?' <button type="button" data-a="all">בטל הכל</button>':'')+'</div>'+
          R.slice(0,300).map(x=>'<div class="it" data-t="'+x.t+'"><b>דף '+esc2(x.daf)+'</b>'+(x.src==='mg'?' (נחסם בשומר המשנה)':'')+
            '<div class="w">'+esc2(x.was)+'</div><div class="n">'+esc2(x.now).replace(/\n/g,'<br>')+'</div>'+
            '<button type="button" data-a="ap">החל</button><button type="button" data-a="no">בטל</button></div>').join('')+'</div>'};
      const save=()=>{try{localStorage.setItem(DK,JSON.stringify([...dis]))}catch(e){}};
      box.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;const a=b.dataset.a;
        if(a==='tg'){box.classList.toggle('op');return}
        if(a==='all'){for(const x of L)dis.add(x.t);save();draw();return}
        const it=b.closest('.it');if(!it)return;const x=L.find(y=>String(y.t)===it.dataset.t);if(!x)return;
        if(a==='no'){dis.add(x.t);save();draw();box.classList.add('op');return}
        if(a==='ap'){
          const pi=D.pages.findIndex(p=>p.daf===x.daf);if(pi>=0)toDaf(pi);
          try{navigator.clipboard&&navigator.clipboard.writeText(x.now)}catch(e){}
          setTimeout(()=>{const k=locate({k:x.k,was:x.was,now:x.was,daf:x.daf,ctx:x.ctx});
            const el=k&&document.querySelector('[data-ek="'+k+'"]');
            if(el){el.classList.add('flhl');el.scrollIntoView({block:'center'});setTimeout(()=>el.classList.remove('flhl'),8000);
              flash('הנוסח החדש הועתק. היכנס לעריכה והדבק אותו בשורה המסומנת.')}
            else flash('הנוסח הקודם כבר אינו בדף '+x.daf+'. הנוסח החדש הועתק, להדבקה במקום הנכון.')},400)}});
      document.body.appendChild(box);draw()}).catch(()=>{})}

  /* =================== "מקור": הגמרא המנוקדת ===================
     המזהה של המקטע נכתב לדף בזמן הבנייה; הטקסט עצמו יושב בקובץ נפרד
     ונטען רק בלחיצה הראשונה, כדי שדף המסכת יישאר קל בטלפון.

     שורת הייחוס בתחתית המגירה היא תנאי הרישיון (CC BY-NC), והיא לעולם
     אינה נכנסת להדפסה - שם היא מוסתרת ב-@media print. */
  let SRC=null, SRCLOAD=null, SRCMODE=localStorage.getItem('lg-srcmode')||'';
  /* מה מוצג במגירה: גמרא, גמרא ופירוש (ברירת מחדל), או פירוש בלבד.
     הבחירה נשמרת במכשיר. */
  let SRCVIEW=localStorage.getItem('lg-srcview')||'both';
  if(['gem','both','per'].indexOf(SRCVIEW)<0)SRCVIEW='both';
  /* צמוד לטקסט (ברירת מחדל) או דפדוף חופשי */
  let SRCSYNC=localStorage.getItem('lg-srcsync')!=='0';
  let SX=null, REFS=null, SRCT=null;
  /* פרומפט 93: במחשב מוגדל המקור נפתח בצד (לא על כל המסך), כל עוד יש לו מקום */
  function srcDefault(){return (document.documentElement.classList.contains('dev-desk')?innerWidth<480:innerWidth<900)?'full':'split'}
  function loadSrc(){
    if(SRC)return Promise.resolve(SRC);
    if(SRCLOAD)return SRCLOAD;
    SRCLOAD=Promise.all([fetch('sources/'+SLUG+'.json').then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}),perFetch()])
      .then(([j,per])=>{if(per)for(const k in per)if(j.pages[k])j.pages[k].perush=per[k];SRC=j;return j});
    return SRCLOAD}
  /* פירוש הגמרא (פרומפט 17, 2.11.2026): גלוי למנהל בלבד, ואינו בקובצי האתר. נמשך מנקודת הקליטה במפתח
     המנהל, ונשמר בזיכרון הדף בלבד. אצל גולש אין לו זכר בממשק. המתג: commentary_public שב-tools/site_settings.json */
  function perOk(){return COMMENTARY_PUBLIC||(isAdmin()&&!!admKey())}
  function srcView(){return perOk()?SRCVIEW:'gem'}
  function perFetch(){
    if(COMMENTARY_PUBLIC||!perOk())return Promise.resolve(null);
    return fetch(SUGGEST_API+'/perush/masechet?slug='+encodeURIComponent(SLUG),{headers:{'x-admin-key':admKey()},cache:'no-store'})
      .then(r=>{if(r.status===404)return null;if(!r.ok)throw new Error(r.status);return r.json()})
      .catch(e=>{toast('פירוש הגמרא לא נטען ('+String(e.message||e)+')',6000);return null})}
  function barH(){const b=document.querySelector('.bar');
    document.documentElement.style.setProperty('--barH',(b?b.getBoundingClientRect().height:52)+'px')}
  function refDaf(ref){const m=/\.(\d+[ab])\.(\d+)$/.exec(ref||'');return m?[m[1],+m[2]]:null}
  /* הדף במגירה שמכיל את הקטע. בבבלי לפי ציון הדף שבמפתח; בירושלמי (שקלים, 7.12.2026) המפתח הוא פרק.הלכה.קטע
     ואין בו דף, ולכן לפי רשימת הקטעים של הדף, ואם הקטע אינו בה - הדף הראשון של אותה הלכה. בלי זה המגירה נתקעה בשקט על "טוען". */
  function srcPageOf(pages,keys,ref){
    const d=refDaf(ref);if(d)return keys.findIndex(k=>pages[k].daf===d[0]);
    let i=keys.findIndex(k=>(pages[k].refs||[]).indexOf(ref)>-1);if(i>-1||!ref)return i;
    const pre=ref.replace(/\.\d+$/,'.');return keys.findIndex(k=>(pages[k].refs||[]).some(r=>r.indexOf(pre)===0))}
  /* מפתח סדר של קטע: דף (2a=4, 2b=5) ומספר הקטע בו */
  function refKey(ref){const m=/\.(\d+)([ab])\.(\d+)$/.exec(ref||'');return m?(+m[1]*2+(m[2]==='b'?1:0))*1000+(+m[3]):null}
  function refList(){
    if(REFS)return REFS;
    REFS=[];D.pages.forEach(p=>p.units.forEach(u=>{if(u.ref)REFS.push(u.ref)}));
    return REFS}
  /* היקף הסוגיה: כל קטעי הגמרא שהיחידה מכסה - מן הקטע שלה ועד הקטע
     שלפני ההפניה של היחידה הבאה */
  function coverOf(ref){
    const out=new Set([ref]),k=refKey(ref);
    if(k===null||!SX)return out;
    const L=refList(),at=L.indexOf(ref);let nk=null;
    for(let i=at+1;i<L.length&&at>-1;i++){const x=refKey(L[i]);if(x!==null&&x>k){nk=x;break}}
    if(nk===null)nk=(Math.floor(k/1000)+1)*1000;
    for(const heb of SX.keys){
      const pg=SRC.pages[heb];
      for(const r of pg.refs){const x=refKey(r);if(x!==null&&x>=k&&x<nk)out.add(r)}}
    return out}
  function srcPageHTML(i){
    const heb=SX.keys[i],pg=SRC.pages[heb];
    const per=pg.perush||null,wantP=srcView()!=='gem',wantG=srcView()!=='per';
    const mnl=n=>MNSEG[pg.refs[n]]?'<i class="mk">'+esc(MNSEG[pg.refs[n]])+'.</i> ':'';
    const ro=rsOn();
    const one=n=>{const rs=ro?rsSeg(heb,pg.refs[n]):null,hr=!!(rs&&rs.length);
      return (wantG?'<p class="g">'+mnl(n)+(hr?rsMarkHTML(pg.gemara[n]||'',rs):(pg.gemara[n]||''))+'</p>':'')+
      (hr?rsBlockHTML(rs,heb):'')+
      (wantP&&per&&per[n]?'<div class="prs">'+per[n]+'</div>':'')};
    return '<section class="spg" data-i="'+i+'"><h4>דף '+esc(heb)+'</h4>'+
      pg.gemara.map((g,n)=>'<div class="sgx" data-n="'+n+'" data-ref="'+esc(pg.refs[n]||'')+'">'+
        (one(n)||('<p class="g">'+mnl(n)+g+'</p>'))+'</div>').join('')+
      (wantP&&!per?'<div class="ld">אין פירוש לדף הזה.</div>':'')+'</section>'}
  /* =================== רש"י שזור בגמרא (21.12.2026, בקשת המנהל) ===================
     דפוס וילנא דרך ספריא, נחלת הכלל (data/rashi, tools/fetch_rashi_site.py). כפתור "רש״י" בכותרת המגירה
     (וגם בתפריט "עוד"): כל דיבור המתחיל מופיע מתחת לקטע הגמרא שהוא מפרש, והמילים שהוא מפרש מסומנות
     בגמרא בקו זהב עדין. לחיצה על המילים בגמרא מאירה את הדיבור, ולחיצה על הדיבור מאירה את המילים.
     הקובץ נטען רק בהדלקה הראשונה. הבחירה נשמרת במכשיר. */
  let RS=null,RSLOAD=null,RSON=(()=>{try{return localStorage.getItem('lg-rashi')==='1'}catch(e){return false}})();
  function rsOn(){return typeof RASHI_OK!=='undefined'&&RASHI_OK&&RSON&&!!RS}
  function rsLoad(){
    if(RS)return Promise.resolve(RS);if(RSLOAD)return RSLOAD;
    RSLOAD=fetch('rashi/'+SLUG+'.json').then(r=>{if(!r.ok)throw new Error(r.status);return r.json()})
      .then(j=>{RS=j;return j}).catch(e=>{RSLOAD=null;toast('רש״י לא נטען ('+String(e.message||e)+')',5000);return null});
    return RSLOAD}
  function rsSeg(heb,ref){
    const pg=RS&&RS.pages&&RS.pages[heb];if(!pg)return null;
    const m=/\.(\d+)$/.exec(ref||'');return m?(pg[+m[1]-1]||null):null}
  const RS_FIN={'ך':'כ','ם':'מ','ן':'נ','ף':'פ','ץ':'צ'};
  function rsNorm(t){let o='';for(const ch of String(t||'')){
      if(ch>='א'&&ch<='ת'){o+=RS_FIN[ch]||ch}
      else if(/[\u0591-\u05BD\u05BF-\u05C7'"׳״]/.test(ch)){}
      else if(o&&o[o.length-1]!==' ')o+=' '}
    return o.trim()}
  function rsSplit(c){const m=/ [-–—] /.exec(c),i=m?m.index:-1;return i>0&&i<160?[c.slice(0,i),c.slice(i+3)]:['',c]}
  /* מילות הדיבור לחיפוש בגמרא: בלי "מתני'"/"גמ'" שבראשו ובלי "וכו'" שבסופו, עד ארבע מילים */
  function rsKey(dh){let w=rsNorm(dh).split(' ').filter(Boolean);
    if(w[0]==='הכי'&&w[1]==='גרסינן')w.splice(0,2);
    while(w.length&&/^(מתני|מתניתין|גמ|גמרא|הג|גרסינן|גרס)$/.test(w[0]))w.shift();
    const k=w.findIndex(x=>/^(וכו|כו|וגו|גו)$/.test(x));if(k>-1)w=w.slice(0,k);
    return w.slice(0,4)}
  /* סימון המילים שרש"י מפרש, בתוך ה-HTML של הקטע (טקסט בלבד, בלי לשבור תגיות) */
  function rsMarkHTML(h,list){
    const parts=String(h).split(/(<[^>]*>)/),idx=[];let nrm='';
    parts.forEach((t,pi)=>{if(pi%2)return;for(let o=0;o<t.length;o++){const ch=t[o];
      if(ch>='א'&&ch<='ת'){nrm+=RS_FIN[ch]||ch;idx.push([pi,o])}
      else if(/[\u0591-\u05BD\u05BF-\u05C7'"׳״]/.test(ch)){}
      else if(nrm&&nrm[nrm.length-1]!==' '){nrm+=' ';idx.push([pi,o])}}});
    const marks=parts.map(t=>new Array(t.length).fill(-1));let cur=0,any=false;
    list.forEach((c,j)=>{const w=rsKey(rsSplit(c)[0]);let k='',s=-1;
      /* תחילת מילה, או אחרי אות שימוש אחת (ו, ד, ה, ב, ל, מ, ש, כ) שבגמרא ואינה בדיבור */
      const find=from=>{let i=from;while((i=nrm.indexOf(k,i))>-1){
        if(i===0||nrm[i-1]===' '||('ודהבלמשכ'.indexOf(nrm[i-1])>-1&&(i===1||nrm[i-2]===' ')))return i;i++}return -1};
      /* הדיבור כולו, ואם אינו רצוף בגמרא (רש"י מקצר) - פחות מילים, עד מילה אחת של שלוש אותיות לפחות.
         ו' החיבור שבראש הדיבור ואינה בגמרא - נסיון נוסף בלעדיה */
      const tries=[w];if(w.length&&w[0].length>2&&w[0][0]==='ו')tries.push([w[0].slice(1)].concat(w.slice(1)));
      for(const ww of tries)for(let n=ww.length;n>0&&s<0;n--){k=ww.slice(0,n).join(' ');if(n===1&&k.length<3)break;
        s=find(cur);if(s<0)s=find(0)}
      if(s<0)return;
      const e=s+k.length-1;cur=e+1;any=true;
      const [ps,os]=idx[s],[pe,oe0]=idx[e];let oe=oe0;
      while(oe+1<parts[pe].length&&/[\u0591-\u05BD\u05BF-\u05C7]/.test(parts[pe][oe+1]))oe++;
      for(let pi=ps;pi<=pe;pi+=2){const a=pi===ps?os:0,b=pi===pe?oe:parts[pi].length-1;for(let o=a;o<=b;o++)marks[pi][o]=j}});
    if(!any)return h;
    return parts.map((t,pi)=>{if(pi%2)return t;let o='',m=-1;
      for(let i=0;i<t.length;i++){const x=marks[pi][i];
        if(x!==m){if(m>-1)o+='</span>';if(x>-1)o+='<span class="rdhm" data-c="'+x+'">';m=x}o+=t[i]}
      if(m>-1)o+='</span>';return o}).join('')}
  function rsBlockHTML(list,heb){
    return '<div class="rsb"><span class="rlb">'+((RS&&RS.by&&RS.by[heb])||'רש״י')+'</span>'+list.map((c,j)=>{const [dh,rest]=rsSplit(c);
      return '<p class="rshc" data-c="'+j+'">'+(dh?'<b class="rdh">'+esc(dh)+'</b> ':'')+esc(rest)+'</p>'}).join('')+'</div>'}
  function rsFlash(els){els.forEach(e=>{e.classList.remove('fl');void e.offsetWidth;e.classList.add('fl')});
    setTimeout(()=>els.forEach(e=>e.classList.remove('fl')),1600)}
  function rsWire(box){
    const bd=box.querySelector('.srcbody');if(!bd||bd._rs)return;bd._rs=1;
    const pair=t=>{const g=t.closest('.sgx');if(!g)return null;const c=t.dataset.c;
      return [g.querySelectorAll('.rdhm[data-c="'+c+'"]'),g.querySelector('.rshc[data-c="'+c+'"]')]};
    bd.addEventListener('click',ev=>{
      const m=ev.target.closest('.rdhm');
      if(m){const p=pair(m);if(!p||!p[1])return;const r=p[1].getBoundingClientRect(),br=bd.getBoundingClientRect();
        if(r.top<br.top||r.bottom>br.bottom){srcFree();p[1].scrollIntoView({block:'nearest',behavior:'smooth'})}
        rsFlash([p[1],...p[0]]);return}
      const r=ev.target.closest('.rshc');
      if(r){const p=pair(r);if(p&&p[0].length)rsFlash([r,...p[0]])}});
    const hov=(ev,on)=>{const t=ev.target.closest('.rdhm,.rshc');if(!t)return;const p=pair(t);if(!p)return;
      p[0].forEach(e=>e.classList.toggle('hv',on));if(p[1])p[1].classList.toggle('hv',on)};
    bd.addEventListener('mouseover',ev=>hov(ev,true));bd.addEventListener('mouseout',ev=>hov(ev,false))}
  function srcRerender(){const bd=srcBody();if(!bd||!SX||!SRC||SX.hi<SX.lo)return;
    let h='';for(let i=SX.lo;i<=SX.hi;i++)h+=srcPageHTML(i);bd.innerHTML=h;srcMark(true,false)}
  function rsUi(){const b=$('#srsb');if(b){b.classList.toggle('on',RSON);b.setAttribute('aria-pressed',RSON?'true':'false')}}
  function rashiToggle(v){
    RSON=v===undefined?!RSON:!!v;try{localStorage.setItem('lg-rashi',RSON?'1':'0')}catch(e){}
    rsUi();
    if(RSON)rsLoad().then(j=>{if(j)srcRerender()});else srcRerender()}
  function rashiOpen(){try{ddClose()}catch(e){}
    if(!$('#srcx'))gemaraBtn();
    rashiToggle(true)}
  setTimeout(()=>{const m=$('#rsmenu');if(m&&typeof RASHI_OK!=='undefined'&&RASHI_OK)m.style.display=''},0);
  function srcBody(){return document.querySelector('#srcx .srcbody')}
  /* הדף שנראה בראש המגירה */
  function srcTopPage(){
    const b=srcBody();if(!b)return null;
    const bt=b.getBoundingClientRect().top+4;
    let hit=null;
    for(const s of b.querySelectorAll('.spg')){hit=s;if(s.getBoundingClientRect().bottom>bt)break}
    return hit}
  function srcTitle(){
    const t=srcTopPage(),el=$('#sdaf');
    const heb=t?SX.keys[+t.dataset.i]:'';
    if(el)el.textContent=heb;
    const h=document.querySelector('#srcx .srchd b');if(h&&!HV.tab)h.textContent='מקור · דף '+heb}
  /* סימון: כל ההיקף ברקע עדין, והקטע המדויק חזק יותר */
  function srcMark(scroll,smooth){
    const box=$('#srcx');if(!box||!SX)return;
    const cov=coverOf(SX.ref);
    box.querySelectorAll('.sgx').forEach(s=>{
      const r=s.dataset.ref;
      s.classList.toggle('cov',cov.has(r));
      s.classList.toggle('hit',r===SX.ref)});
    const h=box.querySelector('.sgx.hit');
    if(h&&scroll)h.scrollIntoView({block:'center',behavior:smooth?'smooth':'auto'});
    srcTitle()}
  function srcGo(ref,smooth){
    if(!SX||!SRC)return;
    SX.ref=ref;
    const i=srcPageOf(SRC.pages,SX.keys,ref);
    if(i<0)return;
    const b=srcBody();
    if(i<SX.lo||i>SX.hi){SX.lo=SX.hi=i;b.innerHTML=srcPageHTML(i)}   /* דף אחר: נטען ברקע */
    srcMark(true,smooth)}
  /* הקטע שבו נמצא הסמן (בעריכה) או מרכז המסך (בקריאה) */
  function curFlowRef(){
    let row=null;
    const s=getSelection(),f=$('#flow');
    if(EDIT&&s&&s.rangeCount){let n=s.anchorNode;if(n&&n.nodeType===3)n=n.parentElement;
      if(n&&n.closest&&f.contains(n))row=n.closest('.row')}
    if(!row){
      const fr=f.getBoundingClientRect(),cx=fr.left+fr.width/2,cy=fr.top+fr.height/2;
      for(const dx of [0,-40,40,-90,90,-160,160]){
        const e=document.elementFromPoint(cx+dx,cy);
        row=e&&e.closest?e.closest('.row'):null;if(row)break}}
    while(row&&!row.dataset.ref)row=row.previousElementSibling;
    return row&&row.dataset.ref||''}
  function srcSyncSoon(){
    if(HV.tab){const e=hvFlowEl();if(e)hvFollowSoon(e);return}     /* לשונית "חברותא": גוללת עם הקריאה כמו הפירוש */
    if(!SX||!SRCSYNC||!$('#srcx'))return;
    clearTimeout(SRCT);SRCT=setTimeout(srcSyncNow,250)}
  function srcSyncNow(){
    if(!SX||!SRCSYNC)return;
    const r=curFlowRef();
    if(r&&r!==SX.ref)srcGo(r,true)}
  /* ---- קיצורים בסרגל, ליד "תצוגה" (8.10.2026): גמרא ופירוש בצד, צורת הדף, ושאלות על הדף ---- */
  function barRef(){
    let r='';try{r=curFlowRef()}catch(e){}
    if(r)return r;
    const rows=document.querySelectorAll('#flow .row[data-ref]');return rows.length?rows[0].dataset.ref:''}
  function gemaraBtn(){
    if($('#srcx')){closeSrc();barBtnUi();return}
    const r=barRef();if(!r){toast('אין כאן קטע גמרא לפתוח',3000);return}
    SRCMODE=SRCMODE||srcDefault();openSrc(r);barBtnUi()}
  function tzBtn(){
    if(!window.tzOpen)return;
    if(window.tzIsOpen&&tzIsOpen()){tzClose();return}
    const r=barRef();if(r)tzOpen(r)}
  function quizDaf(){
    const i=+($('#dafsel')||{}).value||0,p=D_PAGES()[i];if(!p)return;
    window.open('quiz.html?mode=daf&m='+encodeURIComponent(SLUG)+'&daf='+encodeURIComponent((p.daf||'').trim()),'_blank','noopener')}
  function D_PAGES(){return DATA.pages||[]}
  function barBtnUi(){const b=$('#gmbtn');if(b)b.classList.toggle('on',!!$('#srcx'))}
  /* גלילה רציפה: בהגעה לסוף הדף הבא נטען מתחתיו, ובהגעה לראשו - הקודם */
  function srcScroll(){
    const b=srcBody();if(!b||!SX)return;
    if(b.scrollTop+b.clientHeight>b.scrollHeight-240&&SX.hi<SX.keys.length-1){
      SX.hi++;b.insertAdjacentHTML('beforeend',srcPageHTML(SX.hi));srcMark(false)}
    else if(b.scrollTop<140&&SX.lo>0){
      SX.lo--;const h0=b.scrollHeight,t0=b.scrollTop;
      b.insertAdjacentHTML('afterbegin',srcPageHTML(SX.lo));
      b.scrollTop=t0+(b.scrollHeight-h0);srcMark(false)}
    srcTitle()}
  function srcFree(){            /* פעולת דפדוף ידנית מפסיקה את הצמידות */
    if(SRCSYNC){SRCSYNC=false;try{localStorage.setItem('lg-srcsync','0')}catch(e){}srcSyncUi()}}
  function srcSyncUi(){
    const a=$('#ssync'),b=$('#sback');
    if(a){a.title=SRCSYNC?'צמוד לטקסט (לחיצה: דפדוף חופשי)':'דפדוף חופשי (לחיצה: צמוד לטקסט)';a.classList.toggle('on',SRCSYNC)}
    if(b)b.style.display=SRCSYNC?'none':''}
  function srcPage(d){
    const b=srcBody();if(!b||!SX)return;
    const t=srcTopPage();if(!t)return;
    const i=+t.dataset.i+d;
    if(i<0||i>=SX.keys.length)return;
    srcFree();
    while(i>SX.hi){SX.hi++;b.insertAdjacentHTML('beforeend',srcPageHTML(SX.hi))}
    while(i<SX.lo){SX.lo--;const h0=b.scrollHeight,t0=b.scrollTop;
      b.insertAdjacentHTML('afterbegin',srcPageHTML(SX.lo));b.scrollTop=t0+(b.scrollHeight-h0)}
    srcMark(false);
    const el=b.querySelector('.spg[data-i="'+i+'"]');
    if(el)b.scrollTo({top:el.offsetTop-b.offsetTop,behavior:'smooth'})}
  function srcSeg(d){
    const b=srcBody();if(!b||!SX)return;
    const all=[...b.querySelectorAll('.sgx')];
    let i=all.findIndex(s=>s.dataset.ref===SX.ref);
    if(i<0)i=0;
    const n=all[i+d];if(!n)return;
    srcFree();SX.ref=n.dataset.ref;srcMark(true,true)}
  function srcApplyW(){
    let w=+localStorage.getItem('lg-srcw');
    if(!(w>=25&&w<=75))w=50;
    document.documentElement.style.setProperty('--srcw',w+'vw');
    let h=0;try{h=+localStorage.getItem('lg-srch')}catch(e){}
    if(!(h>=18&&h<=80))h=38;
    document.documentElement.style.setProperty('--srch',h+'vh')}
  function srcMenuHTML(mode){
    const g=(grp,list,cur)=>list.map(x=>'<button data-'+grp+'="'+x[0]+'" class="'+(x[0]===cur?'on':'')+'">'+x[1]+'</button>').join('');
    return '<div class="smpop" id="smpop">'+(perOk()?'<div class="sml">מה מוצג</div>'+
      g('v',[['gem','גמרא'],['both','גמרא ופירוש'],['per','פירוש']],SRCVIEW):'')+
      '<div class="sml">גודל המגירה</div>'+
      g('m',[['peek','הצצה'],['split','מסך מפוצל'],['full','מלא']],mode)+'</div>'}
  function openSrc(ref){
    if(!ref)return;
    barH();srcApplyW();
    let box=$('#srcx');
    if(!box){box=document.createElement('div');box.id='srcx';box.tabIndex=0;document.body.appendChild(box)}
    const mode=SRCMODE||srcDefault();
    box.className='src '+mode;
    document.body.classList.toggle('splitsrc',mode==='split');
    SX={ref,lo:0,hi:-1,keys:[]};REFS=null;
    /* (17.11.2026) כותרת המגירה: שורה אחת של סמלים עדינים, המילה בריחוף - בקשת בעל הפרויקט. שם הדף באמצע הוא הכותרת */
    const SVI=(d)=>'<svg class="sic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+d+'</svg>';
    box.innerHTML='<div class="srchd"><b>מקור</b>'+hvTabsHTML()+
      '<button id="sp-prev" class="sic-b" title="הדף הקודם בגמרא (Alt+חץ ימינה)" aria-label="הדף הקודם">»</button>'+
      '<span class="sdaf" id="sdaf"></span>'+
      '<button id="sp-next" class="sic-b" title="הדף הבא בגמרא (Alt+חץ שמאלה)" aria-label="הדף הבא">«</button>'+
      '<span class="srcsep"></span>'+
      '<button id="ss-prev" class="sic-b" title="הקטע הקודם בגמרא" aria-label="הקטע הקודם">›</button>'+
      '<button id="ss-next" class="sic-b" title="הקטע הבא בגמרא" aria-label="הקטע הבא">‹</button>'+
      (typeof RASHI_OK!=='undefined'&&RASHI_OK?'<span class="srcsep"></span><button id="srsb" class="rsbtn'+(RSON?' on':'')+'" aria-pressed="'+(RSON?'true':'false')+'" title="רש״י שזור בגמרא: כל דיבור מתחת לשורה שהוא מפרש (בבבא בתרא ובסוף פסחים - רשב״ם)">רש״י</button>':'')+
      '<span class="sp"></span>'+
      '<button id="ssync" class="sic-b" title="צמוד לטקסט: המגירה עוקבת אחרי הסמן. דפדוף חופשי: אפשר לגלול בה בלי שתזוז">'+SVI('<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>')+'</button>'+
      '<button id="sback" class="sic-b" style="display:none" title="חזור למקום: מחזיר את המגירה לקטע של הסמן ומחזיר את הצמידות" aria-label="חזור למקום">'+SVI('<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>')+'</button>'+
      '<span class="smenu"><button id="smb" class="sic-b" title="תצוגה: '+(perOk()?'מה מוצג, וגודל המגירה':'גודל המגירה')+'" aria-label="תצוגה">'+SVI('<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>')+'</button>'+srcMenuHTML(mode)+'</span>'+
      '<button class="sic-b" onclick="closeSrc()" title="סגירה (Esc)" aria-label="סגירה">×</button></div>'+
      '<div class="srcbody" tabindex="-1"><div class="ld">טוען את הגמרא…</div></div>'+
      (mode==='split'?'<div class="srcdrag" id="srcdrag" title="גרור לשינוי היחס בין הטקסט והמקור; לחיצה כפולה: חצי-חצי"></div>':
       mode==='peek'?'<div class="srcdragv" id="srcdragv" title="גרור לשינוי גובה המקור; לחיצה כפולה: גובה רגיל"></div>':'');
    srcSyncUi();
    $('#sp-prev').onclick=()=>{if(!hvTabPage(-1))srcPage(-1)};$('#sp-next').onclick=()=>{if(!hvTabPage(1))srcPage(1)};
    $('#ss-prev').onclick=()=>srcSeg(-1);$('#ss-next').onclick=()=>srcSeg(1);
    if($('#srsb'))$('#srsb').onclick=()=>rashiToggle();
    rsWire(box);
    $('#ssync').onclick=()=>{SRCSYNC=!SRCSYNC;try{localStorage.setItem('lg-srcsync',SRCSYNC?'1':'0')}catch(e){}
      srcSyncUi();if(SRCSYNC)srcSyncNow()};
    $('#sback').onclick=()=>{SRCSYNC=true;try{localStorage.setItem('lg-srcsync','1')}catch(e){}
      srcSyncUi();const r=curFlowRef();if(r)srcGo(r,true)};
    const pop=$('#smpop');
    $('#smb').onclick=ev=>{ev.stopPropagation();pop.classList.toggle('open')};
    pop.addEventListener('click',ev=>{
      const b=ev.target.closest('button');if(!b)return;ev.stopPropagation();
      if(b.dataset.m){SRCMODE=b.dataset.m;try{localStorage.setItem('lg-srcmode',SRCMODE)}catch(e){}openSrc(SX.ref);return}
      if(b.dataset.v){SRCVIEW=b.dataset.v;try{localStorage.setItem('lg-srcview',SRCVIEW)}catch(e){}
        const bd=srcBody();let h='';for(let i=SX.lo;i<=SX.hi;i++)h+=srcPageHTML(i);bd.innerHTML=h;
        pop.querySelectorAll('[data-v]').forEach(x=>x.classList.toggle('on',x.dataset.v===SRCVIEW));
        srcMark(true,false)}});
    box.addEventListener('click',ev=>{if(!ev.target.closest('.smenu'))pop.classList.remove('open')});
    /* מקשים כשהמיקוד במגירה: לא מגיעים לטקסט הראשי */
    box.addEventListener('keydown',ev=>{
      if(ev.key==='Escape'){closeSrc();ev.stopPropagation();ev.preventDefault();return}
      if(ev.altKey&&ev.key==='ArrowRight'){srcPage(-1);ev.preventDefault();ev.stopPropagation();return}
      if(ev.altKey&&ev.key==='ArrowLeft'){srcPage(1);ev.preventDefault();ev.stopPropagation();return}
      const bd=srcBody();
      if(ev.key==='ArrowDown'){srcFree();bd.scrollBy({top:70});ev.preventDefault()}
      else if(ev.key==='ArrowUp'){srcFree();bd.scrollBy({top:-70});ev.preventDefault()}
      else if(ev.key==='PageDown'){srcFree();bd.scrollBy({top:bd.clientHeight*.9,behavior:'smooth'});ev.preventDefault()}
      else if(ev.key==='PageUp'){srcFree();bd.scrollBy({top:-bd.clientHeight*.9,behavior:'smooth'});ev.preventDefault()}
      ev.stopPropagation()});
    /* גלילה ידנית בגלגלת או במגע מפסיקה את הצמידות */
    hvTabMount(box);    /* לשונית "חברותא" למנהל בלבד (hv_ui.js) */
    const body0=srcBody();
    body0.addEventListener('wheel',()=>srcFree(),{passive:true});
    body0.addEventListener('touchmove',()=>srcFree(),{passive:true});
    const dr=$('#srcdrag');
    const dragRaf=fn=>{let q=0,a=null;return e=>{a=e;if(!q){q=1;requestAnimationFrame(()=>{q=0;fn(a)})}}};
    if(dr){
      const setW=pct=>document.documentElement.style.setProperty('--srcw',pct.toFixed(1)+'vw');
      const pctOf=e2=>Math.max(25,Math.min(75,e2.clientX/innerWidth*100));
      dr.addEventListener('pointerdown',ev=>{
        ev.preventDefault();dr.setPointerCapture(ev.pointerId);document.body.classList.add('srcdragging');
        const mv=dragRaf(e2=>setW(pctOf(e2)));
        const up=e2=>{dr.removeEventListener('pointermove',mv);dr.removeEventListener('pointerup',up);dr.removeEventListener('pointercancel',up);
          document.body.classList.remove('srcdragging');
          const pct=pctOf(e2);setW(pct);
          try{localStorage.setItem('lg-srcw',pct.toFixed(1))}catch(e){}
          fitAnchors();squeezeRun()};
        dr.addEventListener('pointermove',mv);dr.addEventListener('pointerup',up);dr.addEventListener('pointercancel',up)});
      dr.addEventListener('dblclick',()=>{setW(50);try{localStorage.setItem('lg-srcw','50')}catch(e){}fitAnchors();squeezeRun()})}
    const dv=$('#srcdragv');
    if(dv){
      const setH=pct=>document.documentElement.style.setProperty('--srch',pct.toFixed(1)+'vh');
      const pctOf=e2=>Math.max(18,Math.min(80,(innerHeight-e2.clientY)/innerHeight*100));
      dv.addEventListener('pointerdown',ev=>{
        ev.preventDefault();dv.setPointerCapture(ev.pointerId);document.body.classList.add('srcdragging');
        const mv=dragRaf(e2=>setH(pctOf(e2)));
        const up=e2=>{dv.removeEventListener('pointermove',mv);dv.removeEventListener('pointerup',up);dv.removeEventListener('pointercancel',up);
          document.body.classList.remove('srcdragging');
          const pct=pctOf(e2);setH(pct);try{localStorage.setItem('lg-srch',pct.toFixed(1))}catch(e){}};
        dv.addEventListener('pointermove',mv);dv.addEventListener('pointerup',up);dv.addEventListener('pointercancel',up)});
      dv.addEventListener('dblclick',()=>{setH(38);try{localStorage.setItem('lg-srch','38')}catch(e){}})}
    Promise.all([loadSrc(),RSON&&typeof RASHI_OK!=='undefined'&&RASHI_OK?rsLoad():null]).then(([j])=>{
      SX.keys=Object.keys(j.pages);
      const i=srcPageOf(j.pages,SX.keys,ref);
      if(i<0){srcBody().innerHTML='<div class="ld">הקטע אינו בגמרא שנטענה.</div>';return}
      SX.lo=SX.hi=i;
      srcBody().innerHTML=srcPageHTML(i);
      /* שורת הרישיון הוסרה מהמגירה (11.10.2026, בעל הפרויקט): הייחוס לספריא מופיע פעם אחת בדף המקורות */
      srcMark(true,false);
      srcBody().addEventListener('scroll',srcScroll,{passive:true});
    }).catch(e=>{srcBody().innerHTML=
      '<div class="ld">לא הצלחתי לטעון את הגמרא ('+esc(String(e.message||e))+').</div>'});
  }
  function closeSrc(){const b=$('#srcx');if(b)b.remove();SX=null;document.body.classList.remove('splitsrc');hvTabOff()}

  /* =================== הסמן והמסך: כמו בוורד ===================
     א. אחרי כל תזוזת סמן (חצים, Home, End, PageUp, PageDown, הקלדה, Enter)
        נמדד מלבן הסמן. אם הוא קרוב לשולי המסגרת - המסגרת נגללת, ברכות,
        והסמן חוזר לשטח הנוח. בטורים: אופקית. בטור רצוף: אנכית.
     ב. חץ למטה/למעלה בקצה הפרק עובר לפרק הבא/הקודם, בלי עכבר.
     ג. במצב קריאה: חצים גוללים, PageUp/PageDown מסך, Home/End קצה הפרק. */
  function caretRect(){
    const s=getSelection();if(!s||!s.rangeCount)return null;
    const r=s.getRangeAt(0).cloneRange();r.collapse(true);
    let b=r.getClientRects()[0];
    if(!b||(!b.width&&!b.height)){
      const n=r.startContainer.nodeType===1?r.startContainer:r.startContainer.parentElement;
      b=n&&n.getBoundingClientRect?n.getBoundingClientRect():null}
    return b||null}
  let LASTF=0;
  function followCaret(smooth){
    const f=$('#flow');if(!f||!EDIT)return;
    const b=caretRect();if(!b||(!b.width&&!b.height&&!b.top&&!b.left))return;
    const fr=f.getBoundingClientRect(),lh=lhOf(f)||24;
    /* רכה כשהקפיצה קצרה; מיידית כשהיא ארוכה או כשגלילה רכה כבר רצה (מקשים לחוצים ברצף) */
    let beh=smooth===false?'auto':'smooth';
    if(performance.now()-LASTF<350)beh='auto';
    LASTF=performance.now();
    if(f.classList.contains('vert')){
      const m=lh*3;
      if(b.top<fr.top+m)f.scrollBy({top:b.top-fr.top-m,behavior:beh});
      else if(b.bottom>fr.bottom-m)f.scrollBy({top:b.bottom-fr.bottom+m,behavior:beh});
    }else{
      /* בטורים הסמן עובר לטור הבא בשמאל. אותה נוסחה כמו toEl, שנכונה בשתי
         מוסכמות ה-RTL: הפרש בין קצה הסמן לקצה המסגרת, נוסף לגלילה */
      const m=Math.max(48,lh*3);
      let d=0;
      if(b.left<fr.left+m)d=b.left-(fr.left+m);
      else if(b.right>fr.right-m)d=b.right-(fr.right-m);
      if(Math.abs(d)>f.clientWidth*1.2)beh='auto';
      if(Math.abs(d)>1)f.scrollTo({left:f.scrollLeft+d,behavior:beh})}}
  let KEYNAV=0;
  /* =================== החצים כמו בוורד (פרומפט 24, 8.11.2026) ===================
     כל פסקה היא מארח עריכה נפרד, והדפדפן אינו חוצה בין מארחים. לכן:
     א. למעלה/למטה: שורה חזותית אחת בכל לחיצה. השורה הבאה נמצאת לפי מלבני השורות של המארח, ואם
        אין עוד שורה בו - בשורה הראשונה (או האחרונה) של המארח הסמוך, באותה עמודה אופקית. העמודה
        נשמרת לאורך לחיצות רצופות (יורדים דרך שורה קצרה וחוזרים לאותו מקום). קודם לכן הלחיצה
        הראשונה בשורה של שורה-אחת רק קפצה לסוף השורה או לתחילתה. Shift מרחיב את הבחירה שורה.
     ב. ימין/שמאל: תנועה חזותית ב-Selection.modify ('left'/'right' חזותיים בכל הדפדפנים): חץ ימין
        זז ימינה, חץ שמאל שמאלה. בקצה המארח, גם עם Ctrl או Shift - למארח הסמוך.
     ג. Ctrl+חץ: פונקציית מילה משלנו על טקסט המארח (wStarts). Ctrl+שמאל - לתחילת המילה הבאה;
        Ctrl+ימין - לתחילת המילה הנוכחית, ואם כבר בתחילתה - הקודמת. גרש וגרשיים בתוך מילה הם
        חלק ממנה; מקף וסימני פיסוק לבדם אינם עצירה.
     ד. Home/End: תחילת השורה החזותית (ימין) וסופה (שמאל), לא של כל הפסקה.
     ה. בקצה הפרק - הפרק הבא או הקודם, כמו קודם. */
  let VCOL=null,VEXT=null;
  document.addEventListener('mousedown',()=>{VCOL=null;VEXT=null},true);
  /* מארח הבחירה (אלמנט). בשם נפרד מ-hostOf (פרומפט 32): הצהרה בשם hostOf כאן דרסה מ-8.11.2026 את hostOf של
     מבנה הנתונים, וכל פעולת כותרת (הפוך לגוף, Ctrl+3 על כותרת, Enter/Delete/Backspace ליד כותרת) נכשלה בשקט */
  function selHost(n){const e=n&&(n.nodeType===3?n.parentElement:n);return e&&e.closest?e.closest('[contenteditable="true"]'):null}
  /* מלבן נקודה בטקסט; בגבול שורה או בגבול אלמנט - לפי התו שאחריה או שלפניה (עברית: תחילת תו = קצהו הימני) */
  function ptRect(node,off){
    const r=document.createRange();
    try{r.setStart(node,off);r.collapse(true)}catch(e){return null}
    let b=[...r.getClientRects()].find(x=>x.height>0);if(b)return b;
    const t=node.nodeType===3?node:null;
    try{
      if(t&&off<t.length){r.setStart(t,off);r.setEnd(t,off+1);b=[...r.getClientRects()].find(x=>x.height>0);
        if(b)return {left:b.right,right:b.right,top:b.top,bottom:b.bottom,width:0,height:b.height}}
      if(t&&off>0){r.setStart(t,off-1);r.setEnd(t,off);b=[...r.getClientRects()].find(x=>x.height>0);
        if(b)return {left:b.left,right:b.left,top:b.top,bottom:b.bottom,width:0,height:b.height}}
    }catch(e){}
    const e=node.nodeType===1?node:node.parentElement;return e?e.getBoundingClientRect():null}
  /* השורות החזותיות של מארח, מלמעלה למטה */
  function hostLines(h){
    const r=document.createRange();r.selectNodeContents(h);
    const L=[];
    [...r.getClientRects()].filter(x=>x.height>0&&x.width>0).sort((a,b)=>a.top-b.top).forEach(x=>{
      const mid=(x.top+x.bottom)/2,l=L.find(l=>mid>l.top&&mid<l.bottom);
      if(l){l.top=Math.min(l.top,x.top);l.bottom=Math.max(l.bottom,x.bottom)}else L.push({top:x.top,bottom:x.bottom})});
    if(!L.length){const b=h.getBoundingClientRect();if(b.height>0)L.push({top:b.top,bottom:b.bottom})}
    return L}
  /* המארח הסמוך למעלה או למטה: הראשון שחופף אופקית את העמודה (כותרת צד - בטור הצד, גוף - בגוף) */
  function nextHost(host,dir,x){
    const els=editHosts(),i=els.indexOf(host);if(i<0)return null;
    let first=null;
    for(let j=i+dir,n=0;j>=0&&j<els.length&&n<40;j+=dir,n++){
      const h=els[j];
      if(!first&&!h.classList.contains('anchor'))first=h;
      const b=h.getBoundingClientRect();
      if(b.width>0&&x>=b.left-1&&x<=b.right+1)return h}
    return first||els[i+dir]||null}
  /* הנקודה בטקסט הקרובה ל-x,y בתוך המארח (null אם אינה בו) */
  function ptAt(h,x,y){
    const hb=h.getBoundingClientRect();x=Math.max(hb.left+1,Math.min(hb.right-1,x));
    try{
      if(document.caretPositionFromPoint){const c=document.caretPositionFromPoint(x,y);
        if(c&&h.contains(c.offsetNode))return [c.offsetNode,c.offset]}
      else if(document.caretRangeFromPoint){const c=document.caretRangeFromPoint(x,y);
        if(c&&h.contains(c.startContainer))return [c.startContainer,c.startOffset]}
    }catch(e){}
    return null}
  /* שורה שמחוץ לחלון הטור: גוללים אליה קודם, כדי שמדידת הנקודה תעבוד */
  function lineIntoView(ln){
    const f=$('#flow'),fr=f.getBoundingClientRect(),m=4;
    let d=0;if(ln.top<fr.top+m)d=ln.top-fr.top-m;else if(ln.bottom>fr.bottom-m)d=ln.bottom-fr.bottom+m;
    if(Math.abs(d)>0.5){f.scrollBy({top:d,behavior:'auto'});return d}
    return 0}
  /* מרחיב את הבחירה אל נקודה; אם הדפדפן אינו מאפשר בחירה בין שני מארחים - הסימון של סכם
     מסמן את השורות השלמות, שורה אחר שורה */
  function extendTo(s,node,off,tgtHost,dir){
    try{s.extend(node,off)}catch(e){}
    if(selHost(s.focusNode)===tgtHost){VEXT=null;return}
    if(typeof skmMark!=='function'||typeof skmRowOf!=='function')return;
    const rows=skmAllRows();
    if(!VEXT){const a=skmRowOf(s.anchorNode);if(!a)return;VEXT={a,f:a}}
    const tr=skmRowOf(tgtHost);
    if(tr&&rows.indexOf(tr)>-1)VEXT.f=tr;
    else{const j=rows.indexOf(VEXT.f)+dir;if(j>=0&&j<rows.length)VEXT.f=rows[j]}
    SKM.anchor=VEXT.a;SKM.dragged=true;skmMark(skmSpan(VEXT.a,VEXT.f),true)}
  function vMove(dir,ext){
    const s=getSelection();if(!s||!s.rangeCount)return false;
    const host=selHost(s.focusNode);if(!host)return false;
    const b=ptRect(s.focusNode,s.focusOffset);if(!b)return false;
    const x=VCOL!=null?VCOL:b.left,mid=(b.top+b.bottom)/2;
    const L=hostLines(host);
    let ci=L.findIndex(l=>mid>=l.top-1&&mid<=l.bottom+1);
    if(ci<0)ci=dir>0?L.length-1:0;
    let tgt=host,ln=L[ci+dir];
    if(!ln){
      tgt=nextHost(host,dir,x);
      if(!tgt){if(!ext){VCOL=null;edgeChapter(dir)}return true}
      let L2=hostLines(tgt);ln=dir>0?L2[0]:L2[L2.length-1];
      if(!ln)return false;
      if(lineIntoView(ln)){L2=hostLines(tgt);ln=dir>0?L2[0]:L2[L2.length-1]}
    }else if(lineIntoView(ln)){const L3=hostLines(host);ln=L3[ci+dir]||ln}
    let p=ptAt(tgt,x,(ln.top+ln.bottom)/2);
    if(!p){const r=document.createRange();r.selectNodeContents(tgt);r.collapse(dir>0);p=[r.startContainer,r.startOffset]}
    if(ext){if(tgt===host){s.extend(p[0],p[1]);VEXT=null}else extendTo(s,p[0],p[1],tgt,dir)}
    else{if(tgt!==host)tgt.focus({preventScroll:true});s.collapse(p[0],p[1]);VEXT=null}
    VCOL=x;followCaret();
    return true}
  /* תחילות המילים בטקסט: רצף שאינו רווח או מקף ויש בו לפחות אות או ספרה. גרש וגרשיים בתוך הרצף
     שייכים למילה (ה"מ, ר'), ופיסוק לבדו אינו מילה */
  const WSEP=/[\s\-־‐-―]/,WLET=/[א-תA-Za-z0-9À-ɏ]/;
  function wStarts(t){const out=[];let i=0;
    while(i<t.length){while(i<t.length&&WSEP.test(t[i]))i++;if(i>=t.length)break;
      const st=i;let has=false;while(i<t.length&&!WSEP.test(t[i])){if(WLET.test(t[i]))has=true;i++}
      if(has)out.push(st)}
    return out}
  /* Ctrl+שמאל (fw=1): תחילת המילה הבאה; Ctrl+ימין (fw=-1): תחילת המילה הנוכחית, ואם כבר בה - הקודמת */
  function wordStep(t,p,fw){const W=wStarts(t);
    if(fw>0){const n=W.find(w=>w>p);return n===undefined?null:n}
    let r=null;for(const w of W){if(w<p)r=w;else break}return r}
  function wordMove(fw,ext){
    const s=getSelection();if(!s||!s.rangeCount)return;
    let host=selHost(s.focusNode);if(!host)return;
    let p=wordStep(txtOf(host),cutOff(host,s.focusNode,s.focusOffset),fw);
    if(p===null){
      /* קצה המארח: למארח הסמוך - Ctrl+שמאל לתחילת המילה הראשונה בשורה הבאה, Ctrl+ימין לתחילת המילה האחרונה בשורה הקודמת */
      const els=editHosts().filter(h=>h.classList.contains('anchor')===host.classList.contains('anchor')),i=els.indexOf(host);
      const nh=els[i+fw];
      if(!nh){if(ext)return;p=fw>0?txtOf(host).length:0}
      else{const W=wStarts(txtOf(nh));host=nh;p=fw>0?(W.length?W[0]:0):(W.length?W[W.length-1]:0)}}
    const q=posAt(host,p);
    if(ext){if(selHost(s.focusNode)===host)s.extend(q[0],q[1]);else extendTo(s,q[0],q[1],host,fw)}
    else{if(document.activeElement!==host)host.focus({preventScroll:true});s.collapse(q[0],q[1])}
    followCaret()}
  document.addEventListener('keydown',e=>{
    if(!EDIT||!e.target.isContentEditable)return;
    if(/^(Arrow|Home$|End$|Page|Enter$|Backspace$|Delete$)/.test(e.key)||(e.key.length===1&&!e.ctrlKey&&!e.altKey))KEYNAV=Date.now();
    if(e.key!=='ArrowUp'&&e.key!=='ArrowDown')VCOL=null;
    if(!e.shiftKey||!/^(Arrow|Home$|End$)/.test(e.key))VEXT=null;
    if(e.altKey||e.metaKey)return;
    /* רצף אנכי: עריכה במחשב (vert), וגם הטלפון והמסך הצר - טור אחד שנגלל למטה */
    const fl=$('#flow'),fcs=getComputedStyle(fl),vert=fl.classList.contains('vert')||(fcs.columnCount==='1'||fcs.columnCount==='auto')&&fcs.columnWidth==='auto';
    /* ד: Home/End בשורה החזותית */
    if((e.key==='Home'||e.key==='End')&&!e.ctrlKey){
      const s=getSelection();
      if(s&&s.modify){e.preventDefault();s.modify(e.shiftKey?'extend':'move',e.key==='Home'?'backward':'forward','lineboundary');followCaret();return}}
    /* ב-ג: ימין ושמאל */
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
      const fw=e.key==='ArrowLeft'?1:-1;
      if(e.ctrlKey){e.preventDefault();wordMove(fw,e.shiftKey);return}
      const s0=getSelection();
      if(s0&&s0.modify){
        const a0=s0.focusNode,o0=s0.focusOffset,host0=e.target.closest('[contenteditable="true"]'),b0=caretRect();
        e.preventDefault();
        s0.modify(e.shiftKey?'extend':'move',e.key==='ArrowLeft'?'left':'right','character');
        if(s0.focusNode===a0&&s0.focusOffset===o0){
          if(!e.shiftKey)crossHost(e.key==='ArrowLeft'?'l':'r',b0,host0);
          else if(host0){const els=editHosts().filter(h=>h.classList.contains('anchor')===host0.classList.contains('anchor')),nh=els[els.indexOf(host0)+fw];
            if(nh){const r=document.createRange();r.selectNodeContents(nh);r.collapse(fw>0);extendTo(s0,r.startContainer,r.startOffset,nh,fw);followCaret()}}}
        else followCaret();
        return}}
    /* א: למעלה ולמטה */
    if((e.key==='ArrowDown'||e.key==='ArrowUp')&&!e.ctrlKey&&vert){
      if(vMove(e.key==='ArrowDown'?1:-1,e.shiftKey)){e.preventDefault();return}}
    const dirs={ArrowDown:'d',ArrowUp:'u',PageDown:'pd',PageUp:'pu'};
    if(dirs[e.key]&&!e.ctrlKey&&!e.shiftKey){
      const s=getSelection(),a=s.anchorNode,o=s.anchorOffset,k=dirs[e.key];
      const before=caretRect(),host=e.target.closest('[contenteditable="true"]');
      if(k==='pd'||k==='pu'){e.preventDefault();pageMove(k==='pd'?1:-1,before,host);return}
      setTimeout(()=>{const s2=getSelection();
        if(s2.anchorNode===a&&s2.anchorOffset===o)crossHost(k,before,host)},40)}
  },true);
  /* =================== שדות כתיבה בעורך (פרומפט 24) ===================
     החלונית "כותרת צד:", חלונות סכם, ההצעות והחיפוש: כיוון מימין לשמאל במפורש, והחצים מטופלים
     כאן ולא בדפדפן - חץ ימין = תו אחד אחורה (ימינה בעברית), חץ שמאל = תו אחד קדימה, Ctrl = מילה
     (כמו בגוף), Shift = הרחבה, Home = תחילה, End = סוף. כך הכיוון אינו תלוי בהגדרת הדפדפן
     לתנועת סמן חזותית או לוגית, ולא בשפת המקלדת. */
  function fldOK(t){return !!t&&(t.tagName==='TEXTAREA'||t.tagName==='INPUT'&&/^(text|search|)$/i.test(t.getAttribute('type')||''))}
  document.addEventListener('focusin',e=>{if(EDIT&&fldOK(e.target)&&!e.target.getAttribute('dir'))e.target.setAttribute('dir','rtl')},true);
  document.addEventListener('keydown',e=>{
    const t=e.target;
    if(!EDIT||!fldOK(t)||e.altKey||e.metaKey||!/^(ArrowLeft|ArrowRight|Home|End)$/.test(e.key))return;
    if(!t.getAttribute('dir'))t.setAttribute('dir','rtl');
    const v=t.value,a=t.selectionStart,b=t.selectionEnd,back=t.selectionDirection==='backward';
    const fo=back?a:b,an=back?b:a,k=e.key,ta=t.tagName==='TEXTAREA';
    let n;
    if(k==='Home'||k==='End'){
      if(ta&&!e.ctrlKey){n=k==='Home'?v.lastIndexOf('\n',fo-1)+1:(v.indexOf('\n',fo)<0?v.length:v.indexOf('\n',fo))}
      else n=k==='Home'?0:v.length}
    else if(!e.shiftKey&&!e.ctrlKey&&a!==b)n=k==='ArrowRight'?a:b;
    else if(e.ctrlKey){const w=wordStep(v,fo,k==='ArrowLeft'?1:-1);n=w===null?(k==='ArrowLeft'?v.length:0):w}
    else n=k==='ArrowRight'?Math.max(0,fo-1):Math.min(v.length,fo+1);
    e.preventDefault();
    if(e.shiftKey)t.setSelectionRange(Math.min(an,n),Math.max(an,n),n<an?'backward':'forward');
    else t.setSelectionRange(n,n)},true);
  document.addEventListener('selectionchange',()=>{
    if(EDIT&&Date.now()-KEYNAV<700)setTimeout(()=>followCaret(),0);
    if(SX)srcSyncSoon()});
  function editHosts(){return [...$('#flow').querySelectorAll('[data-ek][contenteditable="true"]')]}
  /* ממקם את הסמן בפסקה, בנקודה שקרובה ל-x,y (או בקצה הפסקה אם אין התאמה) */
  function caretNear(el,x,y,atEnd){
    el.focus({preventScroll:true});
    let r=null;
    try{
      if(document.caretPositionFromPoint){const c=document.caretPositionFromPoint(x,y);
        if(c&&el.contains(c.offsetNode)){r=document.createRange();r.setStart(c.offsetNode,c.offset)}}
      else if(document.caretRangeFromPoint){const c=document.caretRangeFromPoint(x,y);
        if(c&&el.contains(c.startContainer))r=c}
    }catch(err){}
    if(!r){r=document.createRange();r.selectNodeContents(el);r.collapse(!atEnd)}
    r.collapse(true);
    const s=getSelection();s.removeAllRanges();s.addRange(r);
    followCaret()}
  function crossHost(k,before,host){
    if(!host)return;
    const els=editHosts(),i=els.indexOf(host);if(i<0)return;
    const x=before?before.left:host.getBoundingClientRect().left;
    if(k==='d'||k==='l'){
      const nx=els[i+1];
      if(!nx){edgeChapter(1);return}
      const rc=nx.getBoundingClientRect();
      caretNear(nx,k==='d'?x:rc.right-2,rc.top+4,false);
      if(k==='l'){const r=document.createRange();r.selectNodeContents(nx);r.collapse(true);const s=getSelection();s.removeAllRanges();s.addRange(r)}
    }else{
      const pv=els[i-1];
      if(!pv){edgeChapter(-1);return}
      const rc=pv.getBoundingClientRect();
      if(k==='u')caretNear(pv,x,rc.bottom-4,true);
      else{const r=document.createRange();r.selectNodeContents(pv);r.collapse(false);const s=getSelection();s.removeAllRanges();s.addRange(r);pv.focus({preventScroll:true});followCaret()}}}
  /* PageDown/PageUp בעריכה: גלילת מסך, והסמן עובר לפסקה שבאותה נקודה */
  function pageMove(d,before,host){
    const f=$('#flow'),vert=f.classList.contains('vert');
    const x=before?before.left:f.getBoundingClientRect().left+f.clientWidth/2,y=before?before.top:f.getBoundingClientRect().top+f.clientHeight/2;
    if(vert)f.scrollBy({top:d*f.clientHeight*.9,behavior:'auto'});
    else f.scrollBy({left:-d*f.clientWidth*.92,behavior:'auto'});
    setTimeout(()=>{
      const e2=document.elementFromPoint(x,y),t=e2&&e2.closest?e2.closest('[data-ek][contenteditable="true"]'):null;
      if(t)caretNear(t,x,y,false)},30)}
  function edgeChapter(d){
    const to=cur+d;if(to<0||to>=SEC.length)return;
    render(to);                       /* מעבר פרק: מותר לבנות מחדש */
    const els=[...$('#flow').querySelectorAll('[data-ek]')].filter(x=>!x.classList.contains('anchor'));
    const el=d>0?els[0]:els[els.length-1];if(!el)return;
    placeCaret(el.dataset.ek,d>0?0:txtOf(el).length)}
  /* ---- מצב קריאה ---- */
  function chapterEdge(end){
    const f=$('#flow'),s=SEC[cur];
    if(f.classList.contains('vert')){
      if(end){
        if(cur<SEC.length-1){const u=D.pages[SEC[cur+1].from].units[0];const r=u&&$('#u'+u.id);
          if(r){f.scrollTo({top:f.scrollTop+r.getBoundingClientRect().top-f.getBoundingClientRect().top-lhOf(f)*2,behavior:'smooth'});return}}
        f.scrollTo({top:f.scrollHeight,behavior:'smooth'})
      }else{
        const u=D.pages[s.from].units[0];const r=u&&$('#u'+u.id);
        if(r)f.scrollTo({top:f.scrollTop+r.getBoundingClientRect().top-f.getBoundingClientRect().top-lhOf(f),behavior:'smooth'});
        else f.scrollTo({top:0,behavior:'smooth'})}
      return}
    const span=f.scrollWidth-f.clientWidth;
    /* תחילת הפרק בקצה הימני: scrollWidth-clientWidth כשהדפדפן מדווח חיובי, ו-0 כשמדווח שלילי */
    const startL=SGN>0?span:0, endL=SGN>0?0:-span;
    f.scrollTo({left:end?endL:startL,behavior:'smooth'})}
  document.addEventListener('keydown',e=>{
    if(EDIT||e.ctrlKey||e.altKey||e.metaKey||e.defaultPrevented)return;
    const t=e.target;
    if(/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)||t.isContentEditable||(t.closest&&t.closest('.modal,.panel,#srcx,.stybar,.sideask')))return;
    const f=$('#flow');if(!f)return;
    const vert=f.classList.contains('vert');
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      const d=e.key==='ArrowDown'?1:-1;
      if(vert)f.scrollBy({top:d*lhOf(f),behavior:'smooth'});
      else f.scrollBy({left:-d*f.clientWidth/6,behavior:'smooth'});
      e.preventDefault()}
    else if(e.key==='Home'){chapterEdge(false);e.preventDefault()}
    else if(e.key==='End'){chapterEdge(true);e.preventDefault()}});
  $('#flow').addEventListener('scroll',()=>{if(SX&&!EDIT)srcSyncSoon()},{passive:true});
  /* מקש אחד פותח מקור ליחידה שבמוקד: זו שהעכבר עליה, ואם אין - הראשונה
     הנראית בדף. */
  let HOVER=null;
  document.addEventListener('mouseover',e=>{const r=e.target.closest&&e.target.closest('.row[data-ref]');if(r)HOVER=r});
  function focusedRef(){
    if(HOVER&&document.contains(HOVER))return HOVER.dataset.ref;
    const rows=[...$('#flow').querySelectorAll('.row[data-ref]')];
    const f=$('#flow').getBoundingClientRect();
    const vis=rows.find(r=>{const b=r.getBoundingClientRect();
      return b.top<f.bottom&&b.bottom>f.top&&b.right<=f.right+2&&b.left>=f.left-2});
    return (vis||rows[0]||{dataset:{}}).dataset.ref}
  document.addEventListener('keydown',e=>{
    if(e.target.tagName==='INPUT'||e.target.tagName==='TEXTAREA'||e.target.isContentEditable)return;
    if(e.ctrlKey||e.altKey||e.metaKey)return;
    if(e.key==='מ'||e.key==='m'||e.key==='M'){const r=focusedRef();if(r){openSrc(r);e.preventDefault()}}
    if(e.key==='Escape')closeSrc()});
  addEventListener('resize',barH);

  /* =================== תצוגת ספר (משימה י) ===================
     מנוע עימוד: ממלא גיליון עד שהיחידה הבאה אינה נכנסת, ואינו שובר
     יחידה בין גיליונות.

     המדידה אינה נעשית בדף עצמו. פריסה מחדש של מכולת-טורים עולה
     מילישניות רבות לכל מדידה, ומאות יחידות היו מקפיאות את הדף
     לשניות. לכן נבנה סרגל מבודד באותו רוחב ובאותם class - כולל של
     .main, שאחרת הגופן שונה - וכל היחידות נכתבות אליו בבת אחת.
     ואז, בפריסה אחת, נקראים offsetTop ו-offsetHeight של כולן. זה
     ההבדל בין פריסה אחת ובין מאות.

     הסרגל עצמו ב-position:fixed וב-visibility:hidden ולא ב-
     left:-99999px, שמתח בעבר את רוחב המסמך למאה אלף פיקסלים. */
  /* #book בכתובת מדליק את תצוגת הספר, כדי שאפשר יהיה לשלוח קישור
     ישיר אליה וגם להדפיס אותה בלא לגעת בהעדפה שבמכשיר. */
  /* ז - הניקוד של המשניות. ברירת המחדל: מנוקד. */
  let NK=localStorage.getItem('lg-nk')!=='0';
  /* 9.12.2026 (מיכאל): בהדפסה (print=1) ובמצב דפוס (pm=1) המשניות תמיד מנוקדות, גם אם כפתור הניקוד כבוי במכשיר */
  const NK_PRN=(()=>{try{const q=new URLSearchParams(location.search);return q.get('print')==='1'||q.get('pm')==='1'}catch(e){return false}})();
  function nkOn(){return NK||NK_PRN}
  /* 9.12.2026 (מיכאל): משנה שנערכה (עריכה חיה, פיצול, איחוי) איבדה את שכבת הניקוד כולה (ערכין: 24 מתוך 53 משניות הודפסו בלי ניקוד).
     עכשיו, לפני שעריכות חלות, נשמרת לכל יחידה מפת מילים (אותיות בלי ניקוד -> המילה המנוקדת, מתוך אותה יחידה בלבד), ושכבת הניקוד
     נבנית מחדש מן הנוסח הנוכחי: מילה שאותיותיה זהות למילה שהייתה מנוקדת ביחידה מקבלת את ניקודה, מילה חדשה נשארת כמות שהיא.
     הנוסח עצמו אינו משתנה באות אחת, והשכבה אינה נכתבת לוורד */
  const NK_W=/[\u05d0-\u05ea][\u05d0-\u05ea\u0591-\u05c7]*/g, NK_M=/[\u0591-\u05c7]/g, NK_HM=/[\u0591-\u05c7]/;
  function nkSnapAll(){
    try{for(const p of D.pages)for(const u of p.units){
      if((u.k!=='m'&&u.k!=='u')||!u.lv||u.__nkw)continue;
      const m=Object.create(null);
      for(const l of u.lv){const t=String(l[1]).replace(/<[^>]*>/g,'');
        for(const w of (t.match(NK_W)||[])){if(!NK_HM.test(w))continue;const k=w.replace(NK_M,'');if(k.length>=2&&!m[k])m[k]=w}}
      u.__nkw=m}}catch(e){}}
  function nkApply(h,m){return String(h).replace(/(<[^>]*>)|([^<]+)/g,(a,tag,txt)=>tag?tag:txt.replace(NK_W,w=>NK_HM.test(w)?w:(m[w]||w)))}
  function nkLv(u){
    if(!u||!u.l)return null;
    if(u.lv&&u.lv.length===u.l.length)return u.lv;
    const m=u.__nkw;if(!m)return null;
    return u.l.map(l=>[l[0],nkApply(l[1],m)])}
  /* 9.12.2026 (מיכאל): טקסט בסגנון הסבר אינו צריך סוגריים מרובעים - הגופן הקטן כבר מסמן אותו, והסוגריים תופסים מקום.
     תצוגה והדפסה בלבד (במצב עריכה הסוגריים נשארים בנוסח, ואינם נמחקים מן הספר) */
  function hsLook(h){
    if(h.indexOf('class="hs"')<0)return h;
    const st=[];
    return h.replace(/<(\/?)(i|b)\b([^>]*)>|([^<]+)/g,(m,cl,tg,at,tx)=>{
      if(tx!==undefined)return st.some(x=>x)?tx.replace(/[\[\]]/g,''):tx;
      if(cl){st.pop();return m}
      st.push(/class="hs"/.test(at));return m})}
  function nikud(){NK=!NK;localStorage.setItem('lg-nk',NK?'1':'0');
    const b=$('#nkbtn');if(b){b.classList.toggle('on',NK);b.setAttribute('aria-checked',NK?'true':'false')}render(cur)}
  let BOOK=localStorage.getItem('lg-book')==='1'||location.hash.indexOf('book')>-1;
  let SHEETS=+localStorage.getItem('lg-sheets')||2;
  function sheetsNow(){return innerWidth<900?1:SHEETS}
  function measureRows(html){
    let g=$('#gauge');
    if(!g){g=document.createElement('div');g.id='gauge';document.body.appendChild(g)}
    g.className='flow book';
    g.style.cssText+=';display:block;height:auto;width:auto;padding:0;';
    g.innerHTML='<div class="sheet" style="height:auto;box-shadow:none;border:0;padding:0">'+
                '<div class="shbody">'+html+'</div></div>';
    const body=g.querySelector('.shbody');
    const rows=[...body.children];
    /* פריסה אחת בלבד: כל הקריאות שאחריה אינן מחייבות פריסה נוספת.
       לכל שורה נמדד גם מקומן של הפסקאות שבתוכה ומספר שורות הטקסט שלה,
       כדי שהעימוד יוכל לחתוך יחידה ארוכה בין פסקאות ולדעת אם לכותרת
       יש די טקסט אחריה. */
    const box=body.getBoundingClientRect();
    const out=rows.map(r=>{
      const b=r.getBoundingClientRect();
      /* גובה המלבן אינו כולל את המרווחים האנכיים, ולכן סכום הגבהים היה
         קטן מן הגובה בפועל והעמוד גלש. הגובה נגזר מן ההפרש בין ראשי
         השורות, שכולל את המרווח שביניהן. */
      const main=r.querySelector(':scope > .main');
      const ps=main?[...main.querySelectorAll(':scope > p')]:[];
      const lh=lhOf(r);
      return {h:b.height, top:b.top-box.top,
              lines:main?Math.max(main.textContent.trim()?1:0,Math.round(main.getBoundingClientRect().height/lh)):0,
              pt:ps.map(x=>x.getBoundingClientRect().top-b.top)};});
    for(let i=0;i<out.length;i++){
      out[i].h=(i+1<out.length?out[i+1].top:box.height)-out[i].top;
      out[i].el=rows[i];out[i].box=box.top;}
    /* הסרגל אינו מתרוקן כאן: החיתוך בין שורות (ג) זקוק לאלמנטים
       המדודים. הוא מתרוקן בסוף העימוד. */
    return out}
  function gaugeClear(){const g=$('#gauge');if(g)g.innerHTML=''}
  /* ---- ג: חיתוך פסקה בין שורות ----
     הכרעת בעל הפרויקט: כמו בוורד. פסקה ארוכה רשאית להישבר בין עמודים,
     רק בין שורות, ולפחות שתי שורות בכל צד; והכותרת נשארת עם שתי
     השורות הראשונות של הפסקה. מקומן של השורות נמדד בסרגל, ונקודת
     החיתוך היא תחילת השורה הראשונה שאינה נכנסת - נמצאת בחיפוש בינארי
     על היסט התו, ולא בניחוש. שני החלקים נבנים ב-Range.cloneContents,
     ולכן סגנון תו שנחצה נסגר ונפתח מחדש כדין. */
  function lineTops(p){
    const w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);const ns=[];let n;
    while(n=w.nextNode())if(n.nodeValue.trim())ns.push(n);
    const r=document.createRange();const raw=[];
    for(const x of ns){r.selectNodeContents(x);for(const b of r.getClientRects())if(b.height>0.5&&b.width>0.05)raw.push(b)}
    raw.sort((a,b)=>a.top-b.top);
    const L=[];for(const b of raw){const last=L[L.length-1];
      if(last&&Math.abs(b.top-last.top)<=Math.max(2,last.h*0.4)){last.top=Math.min(last.top,b.top);last.bottom=Math.max(last.bottom,b.bottom);last.h=last.bottom-last.top}
      else L.push({top:b.top,bottom:b.bottom,h:b.bottom-b.top})}
    return {ns,L}}
  function lineSplit(pEl,rowTop,room){
    if(!pEl||pEl.classList.contains('hatz'))return null;
    const {ns,L}=lineTops(pEl);
    if(L.length<4)return null;
    let nfit=0;for(const l of L){if(l.bottom-rowTop<=room+0.5)nfit++;else break}
    if(nfit<2||L.length-nfit<2)return null;
    const lineTop=L[nfit].top;
    /* היסט התו הראשון שראשו בשורה שאינה נכנסת */
    const lens=ns.map(x=>x.nodeValue.length);const total=lens.reduce((a,b)=>a+b,0);
    const r=document.createRange();
    function at(off){let o=off;for(let i=0;i<ns.length;i++){if(o<lens[i]){return [ns[i],o]}o-=lens[i]}return [ns[ns.length-1],lens[lens.length-1]]}
    function topAt(off){const [nd,o]=at(off);if(o>=nd.nodeValue.length)return Infinity;
      r.setStart(nd,o);r.setEnd(nd,o+1);const b=r.getBoundingClientRect();return b.height?b.top:null}
    let lo=0,hi=total-1;
    while(lo<hi){const mid=(lo+hi)>>1;const t=topAt(mid);
      if(t===null||t<lineTop-1)lo=mid+1;else hi=mid}
    let off=lo;
    /* רווח בתפר אינו נשאר בראש החלק השני */
    const [nd0,o0]=at(off);
    const first=nd0.nodeValue.charAt(o0);
    if(!first.trim()){off++}
    if(off<=0||off>=total)return null;
    const [na,oa]=at(off);
    const ra=document.createRange();ra.setStart(pEl,0);ra.setEnd(na,oa);
    const rb=document.createRange();rb.setStart(na,oa);rb.setEnd(pEl,pEl.childNodes.length);
    const da=document.createElement('div');da.appendChild(ra.cloneContents());
    const db=document.createElement('div');db.appendChild(rb.cloneContents());
    da.querySelectorAll('.srcb').forEach(x=>x.remove());db.querySelectorAll('.srcb').forEach(x=>x.remove());
    const aH=lineTop-rowTop;
    return {a:da.innerHTML.replace(/\s+$/,''),b:db.innerHTML.replace(/^\s+/,''),aH,aLines:nfit,bLines:L.length-nfit}}
  function noMargin(cls,which){return (cls||'').split(' ').filter(c=>!(c.length===2&&c[0]===which&&/\d/.test(c[1]))).join(' ')}

  /* ---- ד4: עימוד זהיר ----
     כותרת לעולם אינה הפריט האחרון בעמוד, ציון דף אינו עומד לבדו
     בתחתיתו, פרק פותח עמוד חדש, ויחידה ארוכה מחצי עמוד רשאית להתחלק -
     אך רק בין פסקאות, ועם לפחות שתי שורות בכל צד. הכללים פועלים על
     מדידה בפועל ולא על הערכה. */
  /* כותרת שהתוכן שלה בא אחריה. 'הדרן' אינו כאן: הוא סיום פרק ואין
     אחריו דבר. 'פרק שם' ו'דפים בפרק' שייכים לגוש פתיחת הפרק, וגוש זה
     נשמר יחד ממילא מפני ש'פרק' פותח עמוד חדש. */
  /* א8: גם החציצה נצמדת לפסקה שאחריה ואינה נשארת לבדה בתחתית העמוד */
  const HEADK=['nose','dh','perek-num','perek-start','hatz'];
  const isHead=u=>HEADK.indexOf(u.k)>-1||(!u.lines&&u.daf);
  function paginate(units){
    const fs=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--fs'))||18;
    /* גובה הטקסט נטו בעמוד: 115 מ"מ, והכותרת הרצה כבר מחוץ לו */
    const H=39.79*fs;
    const m=measureRows(units.map(u=>u.html).join(''));
    units.forEach((u,i)=>{u.h=m[i]?m[i].h:0;u.lines=m[i]?m[i].lines:0;u.pt=m[i]?m[i].pt:[];u.el=m[i]?m[i].el:null});

    const sheets=[];let cur=[],h=0;
    const push=()=>{if(cur.length){sheets.push(cur);cur=[];h=0}};
    for(let i=0;i<units.length;i++){
      const u=units[i], nx=units[i+1];
      /* ד. פרק חדש פותח עמוד חדש, כמו sectPr בוורד */
      /* החוקר 29.11.2026: אבל לא כשכל מה שבעמוד עד כאן הוא עצמו גוש פתיחת
         הפרק (ציון הדפים בפרק ושורת "פרק ראשון"), אחרת ציון הדף נשאר לבדו
         בעמוד ריק, וזה מה שנראה בעמוד הראשון של בבא בתרא וברכות. */
      const opener=x=>x.k==='perek-num'||(x.k==='perek-start'&&x.u&&(x.u.op||x.u.mg));
      if(opener(u)&&cur.length&&!cur.every(x=>opener(x)||x.k==='perek-name'||x.k==='perek-range'||x.k==='perek-start'||(!x.lines&&x.daf)))push();
      /* א+ג. כותרת, או ציון דף שאין תחתיו טקסט, אינם נשארים לבדם בתחתית
         העמוד: אם אין מקום להם ולשתי שורות מן הבא אחריהם - העמוד נסגר
         כאן, והם יורדים יחד עם התוכן שלהם. הבדיקה לפני החלוקה, ולכן
         אינה מותירה עמוד שחציו ריק. */
      if(cur.length&&nx&&isHead(u)){
        /* הבדיקה אינה "האם יש מקום לשתי שורות" אלא "האם התוכן עצמו
           ייכנס": יחידה אינה נחתכת בידי הדפדפן, ולכן אם היא אינה נכנסת
           כולה ואי אפשר לחתוך אותה כדין - היא תרד לעמוד הבא והכותרת
           תישאר לבדה. שרשרת כותרות (נושא ואחריו ד"ה) נבדקת כגוש אחד. */
        let need=0,j=i;
        while(j<units.length&&isHead(units[j])){need+=units[j].h;j++}
        let got=0;
        for(;j<units.length&&got<2;j++){
          const v=units[j], room=H-h-need;
          /* שורת כותרת אינה "שורת טקסט": כותרת נוספת שנכנסת עדיין
             אינה מספקת את התוכן שהכותרת הראשונה מבטיחה. */
          if(v.h<=room){need+=v.h;if(!isHead(v))got+=v.lines||0;continue}
          const cut=splitAt(v,room);
          if(cut){got+=cut[0].lines||0}
          break;
        }
        if(got<2&&j<units.length)push();
      }
      /* ב. יחידה שאינה נכנסת ביתרת העמוד מתחלקת בין פסקאות, עם שתי
         שורות לפחות בכל צד. אם אי אפשר - העמוד נסגר לפניה. */
      if(cur.length&&h+u.h>H){
        const cut=splitAt(u,H-h);
        if(cut){cur.push(cut[0]);h+=cut[0].h;push();units.splice(i+1,0,cut[1]);continue}
        push();
      }
      /* יחידה ארוכה מעמוד שלם חייבת להתחלק, אחרת היא נחתכת בשקט */
      if(!cur.length&&u.h>H){
        const cut=splitAt(u,H);
        if(cut){cur.push(cut[0]);push();units.splice(i+1,0,cut[1]);continue}
      }
      cur.push(u);h+=u.h;
    }
    push();
    gaugeClear();
    return sheets;
  }
  /* חותך יחידה בגובה 'room': מחזיר שתי יחידות, או null אם אין חיתוך
     חוקי. סמני הצד נשארים עם החלק הראשון.
     ג: קודם ניסיון לחתוך בתוך הפסקה שנחצית, בין שורות, עם שתי שורות
     לפחות בכל צד (כמו בוורד); ואם אי אפשר - בין פסקאות, כמקודם.
     חלק שנחתך פעם ומצריך חיתוך נוסף (יחידה ארוכה משני עמודים) נמדד
     מחדש בסרגל נפרד, ולא מנוחש. */
  function remeasure(u){
    let g=$('#gauge2');
    if(!g){g=document.createElement('div');g.id='gauge2';g.className='flow book';
      g.style.cssText=$('#gauge').style.cssText+';display:block;height:auto;width:auto;padding:0;position:fixed;top:0;left:0;visibility:hidden;pointer-events:none;z-index:-1';
      document.body.appendChild(g)}
    g.innerHTML='<div class="sheet" style="height:auto;box-shadow:none;border:0;padding:0"><div class="shbody">'+u.html+'</div></div>';
    const body=g.querySelector('.shbody');const r=body.firstElementChild;if(!r)return;
    const b=r.getBoundingClientRect();const main=r.querySelector(':scope > .main');
    const ps=main?[...main.querySelectorAll(':scope > p')]:[];
    const lh=lhOf(r);
    u.el=r;u.box=b.top;u.h=body.getBoundingClientRect().height;
    u.lines=main?Math.max(main.textContent.trim()?1:0,Math.round(main.getBoundingClientRect().height/lh)):0;
    u.pt=ps.map(x=>x.getBoundingClientRect().top-b.top)}
  function splitAt(u,room){
    if(!u.u||!u.u.l||!u.pt||!u.pt.length)return null;
    if(!u.el||!u.el.isConnected)remeasure(u);
    const lh=u.h/Math.max(1,u.lines);
    const NKL=(nkOn()&&!EDIT&&nkLv(u.u))||u.u.l;
    /* הפסקה שנחצית בגבול העמוד */
    let k=-1;for(let n=0;n<u.pt.length;n++){if(u.pt[n]<room-0.5)k=n;else break}
    if(k<0)return null;
    const rowTop=u.el?u.el.getBoundingClientRect().top:null;
    const ps=u.el?u.el.querySelectorAll(':scope > .main > p'):[];
    const ls=(u.el&&ps[k]&&u.k!=='hatz')?lineSplit(ps[k],rowTop,room):null;
    if(ls){
      const cls=NKL[k][0]||'';
      const la=NKL.slice(0,k).concat([[noMargin(cls,'a'),ls.a]]);
      const lb=[[noMargin(cls,'b'),ls.b]].concat(NKL.slice(k+1));
      const A=Object.assign({},u,{u:Object.assign({},u.u,{l:la,lv:la,ref:undefined})});
      const B=Object.assign({},u,{u:Object.assign({},u.u,{l:lb,lv:lb,a:'',w:''})});
      A.html=unitHTML(A.u,A.daf0,A.pi0); A.h=ls.aH; A.lines=(k?Math.round(u.pt[k]/lh):0)+ls.aLines;
      A.pt=u.pt.slice(0,k+1); A.el=null;
      B.html=unitHTML(B.u,null,null); B.h=u.h-ls.aH; B.lines=Math.max(1,Math.round(B.h/lh));
      B.daf0=null;B.pi0=null;B.split=1;B.el=null;
      B.pt=[0].concat(u.pt.slice(k+1).map(x=>x-ls.aH));
      return [A,B];
    }
    /* חיתוך בין פסקאות: לפני הפסקה k, אם משני צדדיה שתי שורות לפחות.
       אם החלק שאחרי k קצר משתי שורות - מקדימים את החיתוך לפסקה
       קודמת, ולא מוותרים: ויתור השאיר יחידה ארוכה מעמוד שלם כמות
       שהיא, והיא גלשה מן הגיליון (נמדד בהוריות). */
    if(u.u.l.length<2)return null;
    while(k>=1&&(u.pt[k]<2*lh||u.h-u.pt[k]<2*lh))k--;
    if(k<1)return null;
    const A=Object.assign({},u,{u:Object.assign({},u.u,{l:NKL.slice(0,k),lv:NKL.slice(0,k),ref:undefined})});
    const B=Object.assign({},u,{u:Object.assign({},u.u,{l:NKL.slice(k),lv:NKL.slice(k),a:'',w:''})});
    A.html=unitHTML(A.u,A.daf0,A.pi0); A.h=u.pt[k];
    A.lines=Math.max(1,Math.round(A.h/lh)); A.pt=u.pt.slice(0,k); A.el=null;
    B.html=unitHTML(B.u,null,null);    B.h=u.h-u.pt[k];
    B.lines=Math.max(1,Math.round(B.h/lh)); B.daf0=null; B.pi0=null; B.split=1; B.el=null;
    B.pt=u.pt.slice(k).map(x=>x-u.pt[k]);
    return [A,B];
  }
  function bookHTML(from,to){
    /* אוספים את היחידות עם ההקשר שלהן: דף נוכחי ונושא נוכחי */
    const units=[];let nose='';
    for(let pi=from;pi<=to;pi++){const p=D.pages[pi];
      if(!p.units.length)continue;   /* ב1: עמוד בלי טקסט כבר צורף לטווח בבנייה */
      let first=true;
      for(const u of p.units){
        if(u.k==='nose')nose=dec(u.a.replace(/<[^>]+>/g,''));
        units.push({html:unitHTML(u,first?p.daf:null,first?pi:null),daf:p.daf,label:p.label||'',nose,
                    k:u.k,u:u,daf0:first?p.daf:null,pi0:first?pi:null});
        first=false}}
    if(!units.length)return '';
    const sheets=paginate(units);
    return sheets.map(sh=>{
      const d=sh[0].label||sh[0].daf||'', n=sh[0].nose||'';
      return '<div class="sheet"><div class="shhd"><span class="nm">'+esc(D.masechet)+'</span>'+
        (n?'<span>· '+esc(n.slice(0,42))+'</span>':'')+
        '<span class="sp"></span><span class="df">'+esc(d)+'</span></div>'+
        '<div class="shbody">'+sh.map(u=>u.html).join('')+'</div></div>'}).join('')}
  function book(){
    BOOK=!BOOK;localStorage.setItem('lg-book',BOOK?'1':'');
    $('#bkbtn').classList.toggle('on',BOOK);
    $('#shsel').style.display=BOOK?'':'none';
    render(cur);viewUi()}
  function setSheets(n){SHEETS=+n;localStorage.setItem('lg-sheets',SHEETS);
    $('#flow').style.setProperty('--sheets',sheetsNow());render(cur)}

  build();
  '''

  # קישור למסך ההגהה נוסף רק כשיש מסך כזה למסכת הזאת.
  slug=os.path.basename(out_path)[:-5]
  hgbtn=(f'<a href="{slug}-hagaha.html" style="background:var(--gold);color:#2b2620;border-radius:4px;'
         f'padding:3px 10px;text-decoration:none;font-weight:700">הגהה</a>') if hagaha else ''
  import build_lamed
  LAMED_READER_CSS=build_lamed.reader_css()
  _tdir=os.path.dirname(os.path.abspath(__file__))
  import hashlib as _hl
  UIV=_hl.md5(io.open(os.path.join(_tdir,'ui.css'),'rb').read()).hexdigest()[:8]
  ICON_SPRITE=io.open(os.path.join(_tdir,'ui-icons.svg'),encoding='utf-8').read()
  GOLD_CSS=".skel{max-width:30em;margin:0 auto;padding:1.4em .8em}.skel i{display:block;height:.9em;margin:1em 0;border-radius:.45em;background:linear-gradient(90deg,#ece5d3,#f7f2e6,#ece5d3);background-size:200% 100%;animation:lgsk 1.1s linear infinite}@keyframes lgsk{to{background-position:-200% 0}}@media (prefers-reduced-motion:reduce){.skel i{animation:none}}"+".bar .adm-b{display:none}body.adm .bar .adm-b{display:block}.bar .nonadm-b{display:block}body.adm .bar .nonadm-b{display:none}"
  JS=io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"hdate.js"),encoding="utf-8").read()+chr(10)+JS
  _td=os.path.dirname(os.path.abspath(__file__))
  JS=JS.replace(chr(10)+"  build();",chr(10)+io.open(os.path.join(_td,"suggest_ui.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"suggest_edit.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"suggest_queue.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"m2_ui.js"),encoding="utf-8").read()+chr(10)+
         # מנוע ההדפסה ל-PDF (11.10.2026): קוד משותף לכל המסכתות. במצב ?print=1 הוא מחליף את התצוגה בעמודי A4; אחרת - רק חלון ההדפסה.
         io.open(os.path.join(_td,"dm_fit.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"print_engine.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"word_export.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"suggest_title.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"pickers.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"hv_ui.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"sakem_core.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"sakem_ui.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"sakem_perek.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"sakem_units_core.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"sakem_units.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"overflow_ui.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"sikum_view.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"print_mode.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"touch_review.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"offline_ui.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(_td,"review_ui.js"),encoding="utf-8").read()+chr(10)+"  build();",1)
  _SHARED_BODY=JS[:JS.rindex(chr(10)+"  build();")]   # הקוד המשותף לכל המסכתות; מה שאחריו (בקרה, צורת הדף, תוספות) פרטי למסכת
  # בקרת תוכן (6.10.2026): הקוד נכלל רק במסכת שיש לה קובץ ממצאים. הממצאים עצמם
  # אינם נכנסים לדף: הם נמשכים מנקודת הקליטה רק למנהל שהמכשיר שלו הוכר.
  import glob as _glob
  _root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
  has_bakara=bool(_glob.glob(os.path.join(_root,'data','bakara',slug+'-*.json')))
  if has_bakara:
    JS=JS.replace(chr(10)+"  build();",chr(10)+io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"bakara_ui.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"skira_ui.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"skira_pass.js"),encoding="utf-8").read()+chr(10)+io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"hv_glue.js"),encoding="utf-8").read()+chr(10)+"  build();",1)
  # צורת הדף (8.10.2026): הקוד והכפתור נכללים רק במסכת שיש לה צורת דף במניפסט. אחרת - כלום.
  _tzm=os.path.join(_root,'data','tzura','manifest.json')
  tz_man=None
  if os.path.exists(_tzm):
    tz_man=json.load(io.open(_tzm,encoding='utf-8')).get(slug)
  if tz_man:
    JS=JS.replace(chr(10)+"  build();",chr(10)+"  window.__TZMAN="+json.dumps(tz_man,ensure_ascii=False,separators=(',',':'))+";"+chr(10)+io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"tzura_ui.js"),encoding="utf-8").read()+chr(10)+"  build();",1)
  # תוספות בהערות שוליים (11.10.2026): הקוד והכפתור נכללים רק במסכת שיש לה קובץ tosafot/<slug>/live-*.json.
  # הנתונים: רק תוספות שנכתב להם סיכום; הספירה הקבועה בקובץ count-*.json, והנוסחים הנבחרים נמשכים מנקודת הקליטה.
  tos_items=[]
  for _lf in sorted(_glob.glob(os.path.join(_root,'tosafot',slug,'live-*.json'))):
    _ld=json.load(io.open(_lf,encoding='utf-8'))
    # "הדרן עלך" אינו דיבור של פירוש - לא מוצג כהערת תוס' (5.11.2026)
    tos_items+=[_x for _x in _ld.get('items',[]) if not is_tos_colophon(_x.get('dh',''))]
  # פנים התוספות וקישור ספריא מחוץ לדף (13.10.2026): כשמסכת שלמה נכנסת, הם היו מוסיפים מאות קילובייט לזנב הדף.
  # הם נשמרים ב-tos-face-<מסכת>.json ונטענים בעצלתיים בלחיצה על "פנים". לא נכנס לשום קובץ אחר.
  tos_face={}
  for _it in tos_items:
    tos_face[str(_it['n'])]={'text':_it.pop('text',''),'url':_it.pop('url','')}
    _it.pop('ref',None)
  tos_face_v=_hl.md5(json.dumps(tos_face,ensure_ascii=False,sort_keys=True).encode('utf-8')).hexdigest()[:8] if tos_face else ''
  if tos_items:
    JS=JS.replace(chr(10)+"  build();",chr(10)+"  window.__TOS="+json.dumps({'slug':slug,'items':tos_items,'face':'tos-face-'+slug+'.json?v='+tos_face_v},ensure_ascii=False,separators=(',',':'))+";"+chr(10)+io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"tosafot_ui.js"),encoding="utf-8").read()+chr(10)+"  build();",1)
  # מבחן מנועים עיוור לתוספות (12.10.2026): הקוד נכלל רק במסכת שיש לה tosafot/<slug>/test-options.json, ופעיל רק בכניסת מנהל.
  # הקבצים עצמם (האופציות, והחשיפה) נטענים בנפרד לפי צורך ואינם בתוך הדף; שם המנוע אינו נטען עד "חשוף את התוצאות".
  _tt_opt=os.path.join(_root,'tosafot',slug,'test-options.json')
  _tt_rev=os.path.join(_root,'tosafot',slug,'test-reveal.json')
  has_tostest=bool(tos_items) and os.path.exists(_tt_opt) and os.path.exists(_tt_rev)
  if has_tostest:
    # סבבי אימות נוספים (12.10.2026): test-options-<סיומת>.json; קובץ החשיפה שלהם אופציונלי, ואינו מועלה עד שהמנהל סיים לבחור
    _rounds=[{'file':'tos-test-'+slug+'.json','reveal':'tos-reveal-'+slug+'.json','label':'מבחן מנועים'}]
    for _xf in sorted(_glob.glob(os.path.join(_root,'tosafot',slug,'test-options-*.json'))):
      _sfx=os.path.basename(_xf)[len('test-options'):-len('.json')]
      _xr=os.path.join(_root,'tosafot',slug,'test-reveal'+_sfx+'.json')
      _xl=json.load(io.open(_xf,encoding='utf-8')).get('label','סבב אימות')
      _rounds.append({'file':'tos-test-'+slug+_sfx+'.json','reveal':('tos-reveal-'+slug+_sfx+'.json') if os.path.exists(_xr) else '','label':_xl})
    JS=JS.replace(chr(10)+"  build();",chr(10)+"  window.__TOSTEST="+json.dumps({'file':'tos-test-'+slug+'.json','reveal':'tos-reveal-'+slug+'.json','rounds':_rounds},ensure_ascii=False,separators=(',',':'))+";"+chr(10)+io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"tosafot_test_ui.js"),encoding="utf-8").read()+chr(10)+"  build();",1)
  # נוסחאות חלופיות למנהל "בחר נוסח" (13.10.2026): נכללות רק במסכת שיש לה data/alts/<slug>.json
  alts_doc=None
  _alf=os.path.join(_root,'data','alts',slug+'.json')
  if os.path.exists(_alf):
    alts_doc=json.load(io.open(_alf,encoding='utf-8'))
    if alts_doc.get('items'):
      alts_doc['slug']=slug
      JS=JS.replace(chr(10)+"  build();",chr(10)+"  window.__ALTS="+json.dumps(alts_doc,ensure_ascii=False,separators=(',',':'))+";"+chr(10)+io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"alts_ui.js"),encoding="utf-8").read()+chr(10)+"  build();",1)
  # פרומפט 25 (8.11.2026): הכפתור נכנס למצב ההכרעה על הטקסט עצמו (altMode); המספר מתעדכן בדף לפי הנקודות הפתוחות
  altbtn=('<button id="altgo" class="ib" style="display:none" onclick="altMode()" title="בחר נוסח (N)"><svg class="ic" aria-hidden="true"><use href="#i-list"/></svg><span class="t">בחר נוסח (%d)</span></button><style>body.adm #altgo{display:inline-flex!important}</style>' % len(alts_doc['items'])) if (alts_doc and alts_doc.get('items')) else ''
  # כפתור תוס' אחד מפוצל (26.10.2026): עיקר הכפתור מדליק ומכבה, והחץ שבתוכו פותח את תפריט האופנים. כפתור "אופן" בוטל.
  tosbtn=('<button id="tosbtn" class="ib stk" aria-pressed="false" aria-haspopup="menu" onclick="tosBtn(event)" title="תוס&#39; (החץ: אופן התצוגה)"><svg class="ic" aria-hidden="true"><use href="#i-tos"/></svg><span class="t">תוס&#39;</span><span class="tsmi" aria-hidden="true"></span><span class="tsdd" aria-hidden="true">&#9662;</span></button>') if tos_items else \
          ('<button id="tosbtn" class="ib stk tosnone" aria-disabled="true" onclick="try{toast(&quot;עדיין אין תוס&#39; במסכת זו&quot;,3500)}catch(e){}" title="עדיין אין תוס&#39; במסכת זו"><svg class="ic" aria-hidden="true"><use href="#i-tos"/></svg><span class="t">תוס&#39;</span></button>')
  tzbtn='<button id="tzbtn" class="ib" onclick="tzBtn()" title="צורת הדף (Alt+צ)"><svg class="ic" aria-hidden="true"><use href="#i-page"/></svg><span class="t">צורת הדף</span></button>' if tz_man else ''
  bkbtn='<button id="bkbtn2" style="display:none" onclick="bkToggle()" title="הערות הסקירה של קלוד בתוך הדף (למנהל בלבד)">סקירה</button>' if has_bakara else ''
  bkpanel=('<div class="panel" id="bkp"><button class="x" onclick="panel(&quot;bkp&quot;)">×</button><h3>סקירת קלוד</h3><div id="bkpb"></div></div>') if has_bakara else ''

  import shutil as _sh
  _outdir=os.path.dirname(os.path.abspath(out_path))
  for _f in ('mobile.css','mobile.js','topbar.css','topbar.js'):
    _sh.copy(os.path.join(_tdir,_f),os.path.join(_outdir,_f))
  # הצעות כותרת מוכנות מראש (12.10.2026): data/titlesug/<מסכת>.json -> titlesug-<מסכת>.json. נטען רק במצב מנהל.
  _tsrc=os.path.join(os.path.dirname(_tdir),'data','titlesug',slug+'.json')
  if os.path.exists(_tsrc):
    _sh.copy(_tsrc,os.path.join(_outdir,'titlesug-'+slug+'.json'))
  if tos_face:
    io.open(os.path.join(_outdir,'tos-face-'+slug+'.json'),'w',encoding='utf-8').write(json.dumps(tos_face,ensure_ascii=False,separators=(',',':')))
  if has_tostest:
    _sh.copy(_tt_opt,os.path.join(_outdir,'tos-test-'+slug+'.json'))
    _sh.copy(_tt_rev,os.path.join(_outdir,'tos-reveal-'+slug+'.json'))
    for _xf in sorted(_glob.glob(os.path.join(_root,'tosafot',slug,'test-options-*.json'))):
      _sfx=os.path.basename(_xf)[len('test-options'):-len('.json')]
      _sh.copy(_xf,os.path.join(_outdir,'tos-test-'+slug+_sfx+'.json'))
      _xr=os.path.join(_root,'tosafot',slug,'test-reveal'+_sfx+'.json')
      if os.path.exists(_xr):
        _sh.copy(_xr,os.path.join(_outdir,'tos-reveal-'+slug+_sfx+'.json'))
  # הסרגל העליון (פרומפט 28): עיצוב והתנהגות בקובץ נפרד, עם גרסה מתוכן הקובץ
  TBV=_hl.md5(io.open(os.path.join(_tdir,'topbar.css'),'rb').read()+io.open(os.path.join(_tdir,'topbar.js'),'rb').read()).hexdigest()[:8]
  MOBV=_hl.md5(io.open(os.path.join(_tdir,'mobile.css'),'rb').read()+io.open(os.path.join(_tdir,'mobile.js'),'rb').read()).hexdigest()[:8]
  DEVJS=DEV_CLASS_JS
  _ic=lambda n:'<svg class="ic" aria-hidden="true"><use href="#i-%s"/></svg>'%n
  STATIC_M=('<div id="mtop"><button type="button" class="mhome" aria-label="לדף הבית"><img src="brand/shaar-v2/shaar-zohar-96.webp" alt="" width="20" height="30"></button>'
            '<button type="button" class="mttl" id="mttl" aria-label="בחירת מסכת או דף"><span class="mmn">'+masechet+'</span><span class="mdf" id="mdf"></span>'+_ic('down')+'</button>'
            '<button type="button" class="msr" id="msr" aria-label="חיפוש">'+_ic('search')+'</button></div><div id="mprog"><i></i></div>'
            '<nav id="mbot" aria-label="ניווט">'+''.join('<button type="button" data-a="%s">%s<span>%s</span></button>'%(a,_ic(i),t) for a,i,t in
            [('shas','home','בית'),('prev','right','דף קודם'),('next','left','דף הבא'),('src','book','גמרא'),('tos','list','תוס&#39;'),('dl','download','להורדה'),('more','dots','עוד')])+'</nav>'
            '<div id="mscrim"></div><div id="msheet" role="dialog" aria-modal="true"></div>')
  LJV=build_lamed.js_hash()
  # קוד ונתונים מחוץ לדף (11.10.2026): הדף היה 1.1MB מוטבעים ולא נשמרו במטמון.
  # הקוד המשותף (mas.js) זהה בכל המסכתות ונשמר פעם אחת; הנתונים (<מסכת>.data.js)
  # משתנים רק כשהתוכן משתנה; הזנב הפרטי למסכת (בקרה, צורת הדף, תוספות) קטן.
  # הגרסה בכתובת (?v=) היא תוכן הקובץ, ו-sw.js שומר כל כתובת כזאת במטמון לצמיתות.
  assert JS.startswith(_SHARED_BODY)
  _tail=JS[len(_SHARED_BODY):]
  def _wr(name,text):
    fp=os.path.join(_outdir,name)
    b=text.encode('utf-8')
    try:
      if os.path.exists(fp) and io.open(fp,'rb').read()==b:return
    except OSError:pass
    io.open(fp,'wb').write(b)
    return
  # רש"י שזור בגמרא (21.12.2026): דפוס וילנא דרך ספריא, נחלת הכלל (tools/fetch_rashi_site.py). מועתק לאתר
  # כקובץ נפרד שנטען רק כשהגולש מדליק את "רש״י" במגירת המקור.
  _rp=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','rashi',slug+'.json')
  _rtxt=io.open(_rp,encoding='utf-8').read() if os.path.exists(_rp) else ''
  _rashi_ok=bool(_rtxt and json.loads(_rtxt).get('pages'))   # תמיד: אין רש"י, ואין כפתור
  if _rashi_ok:
    os.makedirs(os.path.join(_outdir,'rashi'),exist_ok=True)
    _wr(os.path.join('rashi',slug+'.json'),_rtxt)
  _data_js='const DATA='+J+',SLUG="'+slug+'",COMMENTARY_PUBLIC='+('true' if perush_store.commentary_public() else 'false')+',RASHI_OK='+('true' if _rashi_ok else 'false')+';'
  _wr(slug+'.data.js',_data_js); _wr('mas.js',_SHARED_BODY+chr(10))
  # גבולות הפרקים להדפסה (13.10.2026): ה-Worker של ההדפסה קורא אותם כדי לדחות
  # בקשה של מבקר שחורגת מפרק אחד. מפתח הפרק זהה לזה שבחלון ההדפסה (perek|perekName).
  _wr(slug+'.prn.json',json.dumps({'v':1,'pages':[[pg.get('daf',''),(pg.get('perek') or '')+'|'+(pg.get('perekName') or '')] for pg in pages]},ensure_ascii=False))
  # סכם (26.10.2026): לכל עמוד קובץ קטן לנקודת הקליטה - היחידות כפי שנבנו (לאימות שהטקסט
  # שהדפדפן שולח אכן קיים באתר), ולשון הגמרא של אותו דף (הפירוש נשלף מן המחסן הפרטי). ה-Worker קורא רק את
  # העמודים של הקטע, ואינו מפענח את קובץ המסכת כולו (מגבלת זמן המעבד בתוכנית החינמית).
  os.makedirs(os.path.join(_outdir,'sk',slug),exist_ok=True)
  _SKV={'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,'ל':30,'מ':40,'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400}
  _srcp=(sources or {}).get('pages') or {}
  for _pg in pages:
    _d=(_pg.get('daf') or '').strip()
    _n=sum(_SKV.get(_c,0) for _c in re.sub(r'[.:"\'׳״]','',_d))
    if not _n: continue
    _sp=_srcp.get(_d) or {}
    _wr('sk/%s/%d.json'%(slug,_n*2+(1 if _d.endswith(':') else 0)),json.dumps(
      {'daf':_d,'units':[{k:_u.get(k) for k in ('id','k','a','w','l','mbw') if _u.get(k) is not None} for _u in _pg.get('units') or []],
       'refs':_sp.get('refs') or [],'g':_sp.get('gemara') or [],**({'p':_sp.get('perush') or []} if perush_store.commentary_public() else {})},ensure_ascii=False,separators=(',',':')))
  _DV=_hl.md5(_data_js.encode('utf-8')).hexdigest()[:8]
  _MV=_hl.md5((_SHARED_BODY+chr(10)).encode('utf-8')).hexdigest()[:8]
  _tail_s=_tail.strip()
  if len(_tail_s)>64:
    _wr(slug+'.x.js',_tail+chr(10)); _XV=_hl.md5((_tail+chr(10)).encode('utf-8')).hexdigest()[:8]
    TAILJS='<script src="%s.x.js?v=%s"></script>'%(slug,_XV)
  else:
    TAILJS='<script>'+_tail_s+'</script>'
  PRELOAD_JS='<link rel="preload" href="%s.data.js?v=%s" as="script"><link rel="preload" href="mas.js?v=%s" as="script">'%(slug,_DV,_MV)
  SKEL=''.join('<i style="width:%d%%"></i>'%w for w in (92,100,96,64,98,100,88,72,94,100,90,58))
  PRN_EARLY=io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'print','prn_early.html'),encoding='utf-8').read().strip()  # פרומפט 86: פס ההתקדמות של ההדפסה
  BAR=bar_html(masechet,tzbtn=tzbtn,tosbtn=tosbtn,altbtn=altbtn,bkbtn=bkbtn,hgbtn=hgbtn)
  page=f'''<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>לאוקמי גירסא · {masechet}</title>
  {PRELOAD_JS}
  <link rel="preload" href="fonts/frank.woff2" as="font" fetchpriority="low" type="font/woff2" crossorigin>
  <link rel="preload" href="fonts/vilna-r.woff2" as="font" fetchpriority="low" type="font/woff2" crossorigin>
  <link rel="preload" href="fonts/vilna-b.woff2" as="font" fetchpriority="low" type="font/woff2" crossorigin>
  <link rel="preload" href="fonts/vilna-xb.woff2" as="font" fetchpriority="low" type="font/woff2" crossorigin>
  <link rel="preload" href="fonts/frank-b.woff2" as="font" fetchpriority="low" type="font/woff2" crossorigin>
  <script>{DEVJS}</script>
  <script>try{{var _t=localStorage.getItem('lg-theme');document.documentElement.setAttribute('data-theme',_t==='dark'||_t==='auto'?_t:'light')}}catch(e){{document.documentElement.setAttribute('data-theme','light')}}</script>
  <style>{CSS}{LAMED_READER_CSS}{GOLD_CSS}</style><link rel="stylesheet" href="ui.css?v={UIV}"><link rel="stylesheet" href="mobile.css?v={MOBV}"><link rel="stylesheet" href="topbar.css?v={TBV}"><script src="daf-yomi.js"></script></head><body>{PRN_EARLY}{ICON_SPRITE}{STATIC_M}
  {BAR}
  <div class="panel" id="search"><button class="x" onclick="panel('search')">×</button><h3>תוצאות חיפוש</h3><div id="sres"></div></div>
  <div class="panel" id="toc"><button class="x" onclick="panel('toc')">×</button><h3>תוכן העניינים - נושאי הסוגיות</h3><div id="tocb"></div></div>
  <div class="panel" id="am"><button class="x" onclick="panel('am')">×</button><h3>אמוראים ותנאים - לפי הסימון בקובץ</h3><div id="amb"></div></div>
  <div class="panel" id="qa"><button class="x" onclick="panel('qa')">×</button><h3>בקרת הקובץ - חריגות שנמצאו בהמרה</h3><div id="qab"></div></div>
  <div class="panel" id="ed"><button class="x" onclick="panel('ed')">×</button><h3>העריכות שלי</h3><div id="edb"></div></div>
  <div class="panel" id="ln"><button class="x" onclick="panel('ln')">×</button><h3>מה נלמד מהתיקונים שלך</h3><div id="lnb"></div></div>
  <div class="panel" id="nt"><button class="x" onclick="panel('nt')">×</button><h3>ההערות שלי לקלוד</h3><button onclick="ntAdd()">הערה חדשה</button><div id="ntb"></div></div>
  <div class="panel" id="sg"><button class="x" onclick="panel('sg')">×</button><h3>ההצעות שלי</h3><div id="sgb"></div></div>
  <div class="panel" id="sgq"><button class="x" onclick="panel('sgq')">×</button><h3>הצעות תיקון ממתינות</h3><div id="sgqb"></div></div>
  {bkpanel}
  <div class="flow" id="flow"><div class="skel" aria-hidden="true">{SKEL}</div></div><div id="srcl" aria-hidden="true"></div>
  <script src="{slug}.data.js?v={_DV}"></script><script src="mas.js?v={_MV}"></script>{TAILJS}
  <script src="shas.js"></script><script src="lamed.js?v={LJV}"></script><script src="mobile.js?v={MOBV}" defer></script><script src="topbar.js?v={TBV}" defer></script><script>if("serviceWorker"in navigator)addEventListener("load",function(){{navigator.serviceWorker.register("sw.js").catch(function(){{}})}})</script></body></html>'''

  open(out_path,'w',encoding='utf-8').write(page)
  # נתוני עזר למערכת הלומד: אורך כל עמוד במילים, ופתיחת כל פרק
  def _w(h): return len(html.unescape(re.sub(r'<[^>]+>',' ',h or '')).split())
  _dafim=[]; _perakim=[]
  for _p in pages:
      _n=0
      for _u in _p['units']:
          if _u['k'] in ('u','m','dh','nose'):
              _n+=_w(_u.get('a'))+sum(_w(_x[1]) for _x in _u.get('l',[]))
      _dafim.append([(_p.get('daf') or '').strip(),_n])
      _pn=(_p.get('perek') or '')+'|'+(_p.get('perekName') or '')
      if not _perakim or _perakim[-1][2]!=_pn:
          _perakim.append([(_p.get('perek') or '').strip(),(_p.get('perekName') or '').strip(),_pn,(_p.get('daf') or '').strip()])
  meta={'dafim':_dafim,'perakim':[[a,b,d] for a,b,_c,d in _perakim]}
  return {'meta':meta,'pages':len(pages),'toc':n_nose,'qa':qa,'empty':n_empty,'heavy':heavy,
          'hatz':hz_stat,
          'joined':{'dafRange':n_range,'dafTail':n_tail_daf,'dafIndex':n_index_daf,'dafDup':n_dup_daf,
                    'winStack':n_stack,'winDrop':n_stack_drop,'winTail':n_tail_win,'hatzDup':n_hatz_dup}}

if __name__=='__main__':
  r=build(sys.argv[1],sys.argv[2],sys.argv[3]); print(r['pages'],'pages',len(r['qa']),'qa')
