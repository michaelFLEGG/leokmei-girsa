# -*- coding: utf-8 -*-
"""תיקון סמנטי זול למסכת פסחים (פרומפט 135, 9.12.2026) - נגזר מ-shabbat_fix.py, בקוד בלבד, בלי מודל.

מחשב עריכות מתוך מצב הדף החי (dump של tools/semantic_io.py), בחמישה כללים מכניים:
  כ1  סמליל (• ⋅) לפני שם אמורא/תנא או נוסחת אמירה בכותרת צד - יורד (שם האמורא עצמו יוצר את ההבחנה).
  כ2  נוסחאות אמירה, שמות, ו"והך" / "והך דרב" / "והך ד<שם>:" בתחילת קטע - בסגנון אמוראים (am).
  כ3  ד"ה משנה אוטומטי (u7000xx) ומיד אחריו כותרת נושא שאינה מתאחדת בתצוגה - שורה אחת "ד"ה - נושא",
      בדיוק כמו עריכת מיכאל בי: (רווח קשיח, איחוי, ואז " - ").
  כ4  לכותרת צד: (א) דובר / נוסחת אמירה / קשה בפתח שורה, (ב) מקף התירוץ ושורה שפותחת "אלא" / "דחי" -> "- אלא".
  ספק: לא מוכרע בקוד - נכתב ל-data/semantic/pesachim-ספק.json, ושופט אחד מכריע על האצווה כולה (--judge).

הגנה: יחידה שמיכאל ערך ב-12 השעות האחרונות (לפי t בשכבה החיה) אינה נגעת. תיבת משנה (row) אינה נגעת.
הטקסט עצמו אינו משתנה בכ2 (נבדק: plain לפני ואחרי זהה).

    uv run python tools/semantic/pesachim_fix.py <dump.json> [--judge <הכרעות.json>] [--now <ms>]
"""
import json, re, html, collections, sys, os, time, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'engine', 'laukmi-engine'))
import laukmi_rules as R

ap = argparse.ArgumentParser()
ap.add_argument('dump')
ap.add_argument('--judge', default='')
ap.add_argument('--now', type=int, default=0)
ap.add_argument('--out', default=os.path.join(ROOT, 'data', 'semantic', 'pesachim-9.12.json'))
ap.add_argument('--safek', default=os.path.join(ROOT, 'data', 'semantic', 'pesachim-ספק.json'))
ap.add_argument('--report', default=os.path.join(ROOT, '_work', 'p135', 'report.json'))
A = ap.parse_args()

D = json.load(open(A.dump, encoding='utf-8'))
ROWS = D['rows']
for _r in ROWS:
    for f in ('h', 'sh', 'hh'):
        if _r.get(f):
            _r[f] = re.sub(r'<span class="bkx[^"]*"[^>]*></span>', '', _r[f])
BASE = {int(k): v for k, v in (D.get('base') or {}).items()}
NOW = A.now or int(time.time() * 1000)
RECENT = NOW - 12 * 3600 * 1000

Q = r'(?:&quot;|"|״)'
TAG = re.compile(r'(<[^>]+>)')
NIK = re.compile(r'[֑-ׇ]')


def plain(h):
    return html.unescape(re.sub(r'<[^>]+>', '', h or ''))


def uid(k):
    m = re.match(r'^u(\d+)\.', k or '')
    return int(m.group(1)) if m else None


# ---------- רצף, דפים, קבוצות ----------
daf = ''
by_ri = collections.defaultdict(list)
for r in ROWS:
    if r.get('daf'):
        daf = r['daf']
    r['_daf'] = daf
    by_ri[r['ri']].append(r)
BYEK = {r['ek']: r for r in ROWS if r.get('ek')}

# ---------- הגנה: עריכות מיכאל ב-12 השעות האחרונות ----------
PROT = set()          # מזהי יחידות
TXT2U = collections.defaultdict(set)
for r in ROWS:
    for t, k in ((r.get('t'), r.get('ek')), (r.get('ht'), r.get('hek')), (r.get('side'), r.get('sek'))):
        if t and k and uid(k):
            TXT2U[re.sub(r'\s+', ' ', t.replace('\xa0', ' ')).strip()].add((uid(k), r['_daf']))
recent = [e for e in D['live'] if e.get('t', 0) >= RECENT]
for e in recent:
    if e.get('op') != 'struct' and e.get('k'):
        u = uid(e['k'].split('~')[0])
        if u:
            PROT.add(u)
    for t in (e.get('texts') or []) + (e.get('resT') or []) + [e.get('now') or '', e.get('was') or '']:
        t = re.sub(r'\s+', ' ', (t or '').replace('\xa0', ' ')).strip()
        if t:
            # טקסט קצר ("ת"ר:") חוזר בכל המסכת - רק באותו דף
            PROT |= {u for u, df in TXT2U.get(t, set()) if df == e.get('daf') or len(t) >= 25}
# העריכה החיה האחרונה לכל מפתח (לנוסח "was" שהנתונים נושאים עכשיו)
LIVE = {}
for e in D['live']:
    if e.get('op') != 'struct' and e.get('k'):
        k = e['k']          # מפתח מדויק: מפתח קפוא (k~t) הוא רשומה אחרת בשרת, ואינו מוחלף
        if k not in LIVE or e.get('t', 0) > LIVE[k].get('t', 0):
            LIVE[k] = e


def prot(k):
    return uid(k) in PROT


# ---------- כ2: סגנון אמוראים (מתוך shabbat_fix) ----------
def segs(h):
    """[(text, eligible)]: eligible = מחוץ לכל תג, או רק בתוך <i class="b">"""
    out, stack = [], []
    for part in TAG.split(h):
        if not part:
            continue
        if part.startswith('<'):
            if part.startswith('</'):
                if stack:
                    stack.pop()
            elif not part.endswith('/>') and not part.startswith('<br'):
                m = re.match(r'<(\w+)(?:\s+class="([^"]*)")?', part)
                stack.append((m.group(1), m.group(2) or '') if m else ('?', ''))
            out.append((part, None))
        else:
            ok = all(t == 'i' and c == 'b' for t, c in stack)
            out.append((part, ok))
    return out


def join(sg):
    return ''.join(s for s, _ in sg)


AM = lambda s: '<i class="am">' + s + '</i>'
W = r'[^\s:,.;!?\'"()\[\]\-–<>&]+'
VERB = (r'(?:אמר(?:ו|ה|י)?|א' + Q + r'ל|שאל(?:ו)?|השיב(?:ו|ם|ה)?|תנן|תנא|תניא|ת' + Q + r'ש|איתמר|מתיב|מתקיף|אמרי|שלחו|שלח)')
PRE = r'(?:ו|ש|וש|כש|ד|כד|מד|ושנה |ממה ש|כמו ש|והרי |וה|מ)?'
SPEECH = re.compile(r'(?<![א-ת"\'&;])(' + PRE + VERB + r'(?:\s+(?:' + W + r'|[א-ת]+' + Q + r'[א-ת]+)){0,3}:)')
BAD_IN = re.compile(r'תורה|רחמנא|הכתוב|קרא|המשנה|שנאמר|דכתיב|כתיב|(?:^|\s)(?:מה|מי|מאי|היכן|למה):')
TANA = re.compile(r'^(?:ו|ש|וש|כש|ד|כד|מד|והרי |וה|מ)?(?:תנן|תנא|תניא|ת(?:&quot;|"|״)ש)(?:\s+(?:שם|כמותו|אידך))?:$')
TANAV = re.compile(r'(?:תנן|תנא|תניא|ת(?:&quot;|"|״)ש)')


def speech(sg, start_line):
    n = 0
    out = []
    for i, (s, ok) in enumerate(sg):
        if not ok:
            out.append((s, ok)); continue
        def rep(m):
            nonlocal n
            g = m.group(1)
            if BAD_IN.search(g) or len(g.split()) > 5:
                return g
            if TANAV.match(re.sub(r'^(?:ו|ש|וש|כש|ד|כד|מד|והרי |וה|מ)', '', g)) and not TANA.match(g):
                return g
            n += 1
            return AM(g)
        s2 = SPEECH.sub(rep, s)
        if start_line and i == 0 or (start_line and all(not x[0].strip() or x[1] is None for x in sg[:i]) and i <= 1):
            m = re.match(r'^(\s*)(קשה:|וקשה:)', s2)
            if m:
                s2 = m.group(1) + AM(m.group(2)) + s2[m.end():]; n += 1
        out.append((s2, ok))
    return out, n


NOT = set(R.NOT_NAME) | {'אמר', 'בר"ה', 'ר"ה', 'מר"ה', 'בר"ח', 'ר"ח'} - {'ר"ה', 'ר"ח'}
AMBIG = {'ר"ה', 'ר"ח', 'בר"ה', 'בר"ח', 'ור"ה', 'ור"ח', 'לר"ה', 'לר"ח', 'מר"ח', 'דר"ח', 'כר"ח', 'ער"ה'}
ABBR = re.compile(r'(?<![א-ת"\'&;])((?:[ודלכמשב]{0,2})?[א-ת]{0,4}ר[א-ת]{0,4}' + Q + r'[א-ת]{1,3})(?![א-ת"\'&])')
EXTRA_ABBR = re.compile(r'(?<![א-ת"\'&;])((?:[ודלכמש]{0,2})?(?:ב' + Q + r'[שה]|ת' + Q + r'ק))(?![א-ת"\'&])')
NONAME = re.compile(r'רה"[רי]|ער"[שפלהח]|יר"ש|ירא"ש|קר"ש|רי"ש$|^ב?יר"ש|ר"ת|כר"ת|ברהמ"ז|ברכהמ"ז|תרוה"ד')
HEAD = r'(?:רבי|רב|ר\'|רבן)'
FIRST = set()
for r in ROWS:
    for m in re.findall(r'<i class="am">(.*?)</i>', (r.get('h') or '') + (r.get('sh') or '')):
        t = html.unescape(re.sub('<[^>]+>', '', m)).strip().rstrip(':,')
        mm = re.search(r'(?:^|\s|^[ודלכמש]{1,2})' + HEAD + r'\s+([א-ת]{2,})', t)
        if mm and mm.group(1) not in ('אמר', 'אומר', 'שאמר', 'ואמר', 'הוא', 'מכל', 'גדול', 'כח', 'טוב'):
            FIRST.add(mm.group(1))
for nm in R.MELEIM:
    p = nm.split()
    if len(p) >= 2 and p[0] in ('רב', 'רבי', "ר'"):
        FIRST.add(p[1])
FIRST -= {'אמר', 'אומר', 'בר', 'בן', 'היה', 'לא', 'שם'}
FULL = re.compile(r'(?<![א-ת"\'])((?:[ודלכמש]|של |מן )?' + HEAD + r' (?:' + '|'.join(sorted(map(re.escape, FIRST), key=len, reverse=True)) +
                  r')(?: (?:בר|בן|ברבי|בריה דרב) [א-ת]{2,})?)(?![א-ת])')
SINGLE = re.compile(r'(?<![א-ת"\'])((?:[ודלכמש])?(?:אביי|רבא|שמואל|חזקיה|עולא|זעירי|רבינא|אמימר|רפרם|מרימר|רבנן|(?<!תלמידי )(?<!של )חכמים|בית שמאי|בית הלל|ריש לקיש|בן עזאי|בן זומא|רבין|לוי בר [א-ת]+))(?![א-ת"\'])')
SINGLE_COLON = re.compile(r'(?<![א-ת"\'])((?:[ודלכמש])?(?:רב|רבה|רבי|שמאי|הלל|חכמים|לוי):)')


def names(sg):
    n = 0
    out = []
    for s, ok in sg:
        if not ok:
            out.append((s, ok)); continue
        def wrap_abbr(m):
            nonlocal n
            w = m.group(1)
            ww = html.unescape(w)
            if ww in NOT or ww.replace('״', '"') in NOT or NONAME.search(ww.replace('״', '"')):
                return w
            core = re.sub(r'^[ודלכמשב]{0,2}', '', ww)
            if ww in AMBIG or core in ('ר"ה', 'ר"ח', 'ה"ר', 'ע"ר'):
                tail = s[m.end():m.end() + 6]
                if not re.match(r'\s*(:|אמר|אומר|סבר)', tail):
                    return w
            if not re.search(r'ר' + '(?:&quot;|"|״)', w) and not re.search('ר[א-ת]{1,4}(?:&quot;|"|״)', w):
                return w
            n += 1
            return AM(w)
        s1 = ABBR.sub(wrap_abbr, s)
        parts = TAG.split(s1)
        res = []
        depth = 0
        for p in parts:
            if p.startswith('<'):
                depth += -1 if p.startswith('</') else 1
                res.append(p); continue
            if depth:
                res.append(p); continue
            def w2(m):
                nonlocal n
                if m.group(1) in ('דרבנן',):      # "דרבנן" - דין דרבנן, לא דובר
                    return m.group(0)
                n += 1
                return AM(m.group(1))
            p = EXTRA_ABBR.sub(w2, p)
            p = FULL.sub(w2, p)
            sub = TAG.split(p)
            p = ''.join(x if x.startswith('<') else SINGLE.sub(w2, x) for x in sub)
            sub = TAG.split(p)
            p = ''.join(x if x.startswith('<') else SINGLE_COLON.sub(w2, x) for x in sub)
            res.append(p)
        out.append((''.join(res), ok))
    return out, n


def is_name(s):
    s = html.unescape(s).replace('״', '"').strip()
    if not s:
        return False
    w0 = s.split()[0].rstrip(':,')
    if (ABBR.match(w0) and not NONAME.search(w0) and w0 not in NOT) or EXTRA_ABBR.match(w0):
        return True
    return bool(FULL.match(s) or SINGLE.match(s) or SINGLE_COLON.match(s) or re.match(r'^ו?' + HEAD + r' [א-ת]{2,}', s))


SPEECH_HEAD = re.compile(r'^(?:ו|ועוד )?(?:ת' + Q + r'ר|תניא|תנא|תנן|דרש|א' + Q + r'ל|אמר|שלח|ושלח|ועוד שלח)(?:\s|:|$)')

# והך / והך דרב / והך ד<שם>: בתחילת קטע
VEHACH_D = r'ד(?:רב|רבא|רבה|תנן|תניא|אביי|שמואל|[א-ת]{0,4}ר[א-ת]{0,3}' + Q + r'[א-ת]{1,3})'
VEH1 = re.compile(r'<i class="am">והך</i>(\s+)(' + VEHACH_D + r')(:?)(?![א-ת"\'&])')
VEH2 = re.compile(r'(^|(?<=[.:!?]) )(והך(?:\s+' + VEHACH_D + r')?:)(?![א-ת"\'&])')


def vehach(h):
    n = 0
    def r1(m):
        nonlocal n
        n += 1
        return AM('והך' + m.group(1) + m.group(2) + m.group(3))
    h = VEH1.sub(r1, h)
    out = []
    sg = segs(h)
    first = True
    for s, ok in sg:
        if ok:
            def r2(m):
                nonlocal n
                if m.group(1) == '' and not first:
                    return m.group(0)
                n += 1
                return m.group(1) + AM(m.group(2))
            s = VEH2.sub(r2, s)
        if s.strip() and not s.startswith('<'):
            first = False
        out.append((s, ok))
    return join(out), n


# ---------- הרצה ----------
t0 = NOW
seq = [0]


def T():
    seq[0] += 1
    return t0 + seq[0]


report = collections.Counter()
samples = collections.defaultdict(list)
skipped = collections.Counter()
safek = []
newh = {}          # ek -> html חדש (כ2)
side_text = {}     # sek -> (wasH, nowH, row)   (כ1, כ4ב)
line_trim = {}     # ek -> nowH                 (כ4ב)
sides = []         # (row, sideHtml, bodyHtml, rule)   (כ4א)
hmerges = []       # (dh row, nose row)          (כ3)


def body_row(r):
    return 'h' in r and r.get('ek') and r['rc'] in ('row u', 'row u enl') and \
        not any(c in (r.get('c') or '').split() for c in ('nose', 'dh', 'hr', 'hatz'))


# כ2
for r in ROWS:
    if not body_row(r):
        continue
    if prot(r['ek']):
        skipped['prot'] += 1; continue
    h = r['h']
    h1, nh = vehach(h)
    sg = segs(h1)
    sg, nv = speech(sg, True)
    sg = segs(join(sg))
    sg, nn = names(sg)
    h2 = join(sg)
    if re.search(r'<i class="am">[^<]*<i class="am">', h2):
        skipped['nested'] += 1; continue
    if h2 != h:
        if plain(h2) != plain(h):
            skipped['text-changed'] += 1; continue
        newh[r['ek']] = h2
        for k, v in (('כ2-אמירה', nv), ('כ2-שמות', nn), ('כ2-והך', nh)):
            if v:
                report[k] += v
                if len(samples[k]) < 400:
                    samples[k].append({'daf': r['_daf'], 'k': r['ek'], 'before': h, 'after': h2})

# כ1: סמליל לפני שם בכותרת צד
BUL = re.compile(r'^(\s*)[•⋅◆✦❖·]\s*')
for r in ROWS:
    sh = r.get('sh') or ''
    if not sh or not r.get('sek') or not BUL.match(sh):
        continue
    if prot(r['sek']):
        skipped['prot-side'] += 1; continue
    nowH = BUL.sub(r'\1', sh, count=1)
    first = plain(nowH.split('<br')[0])
    if is_name(first) or SPEECH_HEAD.match(html.unescape(first).strip()):
        side_text[r['sek']] = (sh, nowH, r, 'כ1')
        report['כ1'] += 1
        samples['כ1'].append({'daf': r['_daf'], 'k': r['sek'], 'before': sh, 'after': nowH})
    else:
        safek.append({'key': r['sek'], 'daf': r['_daf'], 'rule': 'כ1', 'seg': plain(sh).strip()[:40],
                      'prop': 'להוריד את הסמליל לפני "%s" (אינו שם אמורא מובהק)' % plain(nowH).strip()[:30]})

# כ4ב: מקף התירוץ ושורה שפותחת "אלא" / "דחי"
for r in ROWS:
    if not body_row(r) or r.get('pi') != 0 or not r.get('sek'):
        continue
    if plain(r.get('sh')).strip() != '-':
        continue
    if prot(r['ek']):
        skipped['prot'] += 1; continue
    h = newh.get(r['ek'], r['h'])
    m = re.match(r'^(\s*)(אלא|דחי)(\s+)(?=[א-ת<])', h)
    if not m:
        continue
    rest = h[m.end():]
    if len(plain(rest).split()) < 2:
        continue
    sh = r['sh']
    nowS = re.sub(r'-\s*$', '- ' + m.group(2), sh.rstrip()) if sh.rstrip().endswith('-') else None
    if not nowS:
        continue
    side_text[r['sek']] = (sh, nowS, r, 'כ4ב')
    line_trim[r['ek']] = rest
    report['כ4ב'] += 1
    samples['כ4ב'].append({'daf': r['_daf'], 'k': r['ek'], 'before': '[' + plain(sh) + '] ' + plain(h)[:80],
                          'after': '[' + plain(nowS) + '] ' + plain(rest)[:80]})

# כ4א: דובר / נוסחת אמירה / קשה בפתח שורה -> כותרת צד
ENUM = re.compile(r'^(?:[אבגדהוזחטיכ]|י[אבגדזחט]|כ[א-ט]|טו|טז)\.$')
OKSIDE = {'קשה:', 'וקשה:', 'ויקשה:', 'ת"ש:', 'א"ל:', 'וא"ל:', 'מתיב:', 'והך:', 'תניא:', 'ת"ר:', 'דתניא:', 'כדתניא:', 'תנן:', 'ותנן:'}
for ri, ls in by_ri.items():
    for x in ls:
        if not body_row(x) or x['ek'] in line_trim:
            continue
        if x['pi'] == 0 and (x.get('side') or '').strip():
            continue
        h = newh.get(x['ek'], x['h'])
        m = re.match(r'^(\s*)<i class="am">([^<]+)</i>', h)
        if not m:
            continue
        sideT = html.unescape(m.group(2)).strip()
        if not sideT.endswith(':'):
            continue
        body = h[m.end():].lstrip()
        if len(plain(body).strip().split()) < 2:
            continue
        nw = len(sideT.split())
        # כותרת צד של דובר - השם לבדו (לקח כ1): עם פועל, נמען או שרשרת מסירה היא דורשת ניסוח מחדש, ולכן אינה מועברת
        verb = re.search(r'(?:^|\s)(?:ו?אמר\S*|ו?א"ל \S|אומר\S*|שאל\S*|השיב\S*|הקב"ה)', sideT) or \
            re.search(r"\sמ(?:ר|רב|רבי|ר'|ר[א-ת]{0,3}\")", ' ' + sideT) or \
            re.match(r'^ד(?!תניא|תנן)', sideT)      # ד' הציטוט ("דלר"א:") - לקח כ1
        okname = not verb and (is_name(sideT) or sideT.replace('״', '"') in OKSIDE or sideT.replace('״', '"') in ('א"ל:', 'וא"ל:'))
        if verb:
            report['כ4א-נדחה-פועל'] += 1
        if nw <= 2 and len(sideT) <= 16 and okname:
            if prot(x['ek']):
                skipped['prot'] += 1; continue
            sides.append((x, sideT, body, 'כ4א'))
            report['כ4א'] += 1
            samples['כ4א'].append({'daf': x['_daf'], 'k': x['ek'], 'before': plain(h)[:90],
                                  'after': '[' + sideT + '] ' + plain(body)[:80]})
        elif nw == 3 and okname and re.match(r'^\S+(?: \S+)? ו\S+:$', sideT) and not prot(x['ek']):
            safek.append({'key': x['ek'], 'daf': x['_daf'], 'rule': 'כ4א', 'seg': plain(h).strip()[:60],
                          'prop': 'להעביר "%s" לכותרת צד (שלוש מילים)' % sideT})

# כ3: ד"ה משנה אוטומטי ומיד אחריו כותרת נושא שאינה מתאחדת בתצוגה
for i, r in enumerate(ROWS[:-1]):
    nx = ROWS[i + 1]
    if r['rc'] != 'row dh' or nx['rc'] != 'row nose' or 'nsi' in (r.get('hh') or ''):
        continue
    if not r.get('hek') or not nx.get('hek') or (nx.get('sh') or '').strip():
        continue
    if prot(r['hek']) or prot(nx['hek']):
        skipped['prot-head'] += 1; continue
    if not re.match(r'^u7\d{5}\.0$', r['hek']):
        safek.append({'key': r['hek'], 'daf': r['_daf'], 'rule': 'כ3', 'seg': plain(r['hh'])[:40] + ' | ' + plain(nx['hh'])[:40],
                      'prop': 'לאחד את הד"ה עם כותרת הנושא שאחריו לשורה אחת'})
        continue
    hmerges.append((r, nx))
    report['כ3'] += 1
    samples['כ3'].append({'daf': r['_daf'], 'k': r['hek'], 'before': plain(r['hh']) + ' || ' + plain(nx['hh']),
                          'after': plain(r['hh']).rstrip() + ' - ' + plain(nx['hh'])})

# כותרת צד ארוכה (נושא) - ספק בלבד
for r in ROWS:
    s = plain(r.get('sh')).strip()
    if not s or not r.get('sek') or '<br' in (r.get('sh') or '') or prot(r['sek']):
        continue
    s = BUL.sub('', s)
    w = s.replace('- ', '').split()
    if len(w) >= 4 and not s.endswith(':') and not is_name(s) and not ENUM.match(w[0]):
        safek.append({'key': r['sek'], 'daf': r['_daf'], 'rule': 'כ4ג', 'seg': s[:50],
                      'prop': 'כותרת צד ארוכה - להעביר לכותרת נושא רגילה?'})

# ---------- הכרעת השופט ----------
VERD = {}
if A.judge and os.path.exists(A.judge):
    for v in json.load(open(A.judge, encoding='utf-8')):
        VERD[(v['key'], v['rule'])] = v.get('ok')
safek_left = []
for s in safek:
    ok = VERD.get((s['key'], s['rule']))
    if ok and s['rule'] == 'כ1':
        r = next(x for x in ROWS if x.get('sek') == s['key'])
        side_text[s['key']] = (r['sh'], BUL.sub(r'\1', r['sh'], count=1), r, 'כ1-שופט')
        report['כ1-שופט'] += 1
    elif ok and s['rule'] == 'כ4א':
        x = BYEK[s['key']]
        h = newh.get(x['ek'], x['h'])
        m = re.match(r'^(\s*)<i class="am">([^<]+)</i>', h)
        sides.append((x, html.unescape(m.group(2)).strip(), h[m.end():].lstrip(), 'כ4א-שופט'))
        report['כ4א-שופט'] += 1
    else:
        s['judge'] = 'לא' if ok is False else ('לא הוכרע' if ok is None else 'אין מימוש')
        safek_left.append(s)

# ---------- בניית העריכות ----------
KEEPC = re.compile(r'^(?:b\d|a\d|sp|in|nose|dh|hr|mu|enp)$')


def dcls(c):
    return ' '.join(x for x in (c or '').split() if KEEPC.match(x))


ROWLIST = [r for r in ROWS]
IDX = {id(r): i for i, r in enumerate(ROWLIST)}


def ctx(r):
    i = IDX[id(r)]
    def tx(y):
        return (y.get('t') or y.get('ht') or '') if y else ''
    return {'b': tx(ROWLIST[i - 1] if i else None)[-40:], 'a': tx(ROWLIST[i + 1] if i + 1 < len(ROWLIST) else None)[:40]}


E = []
# שכבת הניקוד: יחידה מנוקדת שנוגעים בה - כל שורותיה נשלחות כפי שהן על המסך, כדי שהניקוד יישאר
touched = {uid(k) for k in list(newh) + list(line_trim) + list(side_text)} | {uid(x['ek']) for x, *_ in sides}
lvu = {u for u in touched if u in BASE}
for r in ROWS:
    if r.get('ek') and uid(r['ek']) in lvu and r['ek'] not in newh and r['ek'] not in line_trim and 'h' in r:
        newh[r['ek']] = r['h']
        report['lv-carry'] += 1


def data_was(k, shownH):
    """הנוסח שהנתונים נושאים עכשיו במפתח (ולא מה שעל המסך): ביחידה מנוקדת (שכבת lv) המסך מנוקד והנתונים לא.
    עריכה חיה קודמת - נוסחה; אחרת שורת הבסיס; אחרת מה שעל המסך."""
    u = uid(k)
    m = re.match(r'^u\d+\.(\d+)$', k)
    if u in BASE and m:
        if k in LIVE:
            o = LIVE[k]
            return o.get('nowH') if o.get('nowH') is not None else html.escape(o.get('now', ''), quote=False)
        n = int(m.group(1))
        if 0 < n <= len(BASE[u]['l']):
            bl = BASE[u]['l'][n - 1][1]
            if NIK.sub('', plain(bl)) == NIK.sub('', plain(shownH)):
                return bl
        # השורה זזה (פיצול / איחוי אחרי הבנייה): הנתונים הם מה שעל המסך בלי שכבת הניקוד
        return NIK.sub('', shownH)
    return shownH


def text_edit(k, r, wasH, nowH, ps=None):
    """השרת שומר עריכה אחת לכל מפתח (PUT /edits מחליף לפי מפתח). לכן עריכה על מפתח שכבר נערך יורשת את נוסח המקור
    של העריכה הקודמת (was, wasH, wasP, ctx) ואת סגנון הפסקה שלה (ps) - אחרת הקודמת נמחקת ושלי נשארת תלושה."""
    old = LIVE.get(k)
    if old:
        e = {'k': k, 'was': old.get('was', ''), 'now': plain(nowH),
             'wasH': old.get('wasH') if old.get('wasH') is not None else html.escape(old.get('was', ''), quote=False),
             'nowH': nowH, 'wasP': old.get('wasP', dcls(r.get('c'))), 'daf': r['_daf'],
             'ctx': old.get('ctx') or ctx(r), 't': T()}
        for f in ('ps', 'psw'):
            if old.get(f) is not None:
                e[f] = old[f]
        report['inherit-live'] += 1
        return e
    wasH = data_was(k, wasH)
    e = {'k': k, 'was': plain(wasH), 'now': plain(nowH), 'wasH': wasH, 'nowH': nowH, 'wasP': dcls(r.get('c')),
         'daf': r['_daf'], 'ctx': ctx(r), 't': T()}
    return e


# כ1 / כ4ב: כותרת הצד (מפתח .0 / .w)
for sek, (wasH, nowH, r, rule) in side_text.items():
    e = text_edit(sek, r, wasH, nowH)
    e['wasP'] = ''
    E.append(e)
# טקסט השורות (כ2, כ4ב, נשיאת ניקוד)
for ek in list(newh) + [k for k in line_trim if k not in newh]:
    r = BYEK[ek]
    h2 = line_trim.get(ek, newh.get(ek))
    if h2 == r['h']:
        if uid(ek) not in lvu:
            continue
    if ek not in line_trim and plain(h2).replace('\xa0', ' ') != r['t'].replace('\xa0', ' '):
        report['text-mismatch'] += 1; continue
    E.append(text_edit(ek, r, r['h'], h2))
# כ4א: כותרות צד (struct side)
for x, s, body, rule in sides:
    t = x['t']
    lead = len(t) - len(t.lstrip())
    cs = t.find(s.split()[0], lead)
    bodyH = newh.get(x['ek'], x['h'])
    bodyH = bodyH[bodyH.index(body):] if body in bodyH else body
    ln = len(t) - len(plain(bodyH)) - cs
    tt = T()
    E.append({'k': 's' + str(tt), 't': tt, 'op': 'struct', 'kind': 'side', 'texts': [t],
              'res': [[dcls(x['c']), bodyH], [html.escape(s, quote=False)], [cs, max(0, ln)]],
              'resT': [plain(bodyH), s], 'daf': x['_daf']})
# כ3: כמו עריכת מיכאל בי: - רווח קשיח בסוף הד"ה, איחוי, ואז " - "
for r, nx in hmerges:
    upH = r['hh'].rstrip()
    upH_nb = upH + '&nbsp;'
    e1 = text_edit(r['hek'], r, r['hh'], upH_nb); e1['wasP'] = 'dh'
    # ד"ה מנוקד מוצג משכבת u.av, והנתונים (u.a) בלי ניקוד: "was" הוא נוסח הנתונים, ו-now המנוקד נכנס ל-u.a (פיילוט כח.)
    if NIK.search(r['hh']):
        e1['wasH'] = NIK.sub('', r['hh']); e1['was'] = plain(e1['wasH'])
    # שתי עריכות על אותו מפתח בשרשרת: הראשונה במפתח קפוא (k~t), כמו freezeEdits בעורך - אחרת השרת שומר רק את האחרונה
    e1['k'] = r['hek'] + '~' + str(e1['t'])
    tt = T()
    mergedH = upH_nb + nx['hh']
    e2 = {'k': 's' + str(tt), 't': tt, 'op': 'struct', 'kind': 'hmerge', 'texts': [plain(upH_nb), plain(nx['hh'])],
          'res': [['dh', mergedH]], 'resT': [plain(mergedH)], 'daf': r['_daf']}
    e3 = text_edit(r['hek'], r, mergedH, upH + ' - ' + nx['hh']); e3['wasP'] = 'dh'
    e3['t'] = T()
    E += [e1, e2, e3]

os.makedirs(os.path.dirname(A.out), exist_ok=True)
json.dump({'slug': 'pesachim', 'edits': E}, open(A.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
json.dump(safek_left if A.judge else safek, open(A.safek, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
os.makedirs(os.path.dirname(A.report), exist_ok=True)
json.dump({'report': report, 'skipped': skipped, 'prot_units': sorted(PROT), 'recent': len(recent),
           'safek': len(safek), 'safek_left': len(safek_left), 'edits': len(E), 'samples': samples},
          open(A.report, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(json.dumps({'report': report, 'skipped': skipped, 'prot': len(PROT), 'recent': len(recent), 'safek': len(safek),
                  'safek_left': len(safek_left), 'edits': len(E)}, ensure_ascii=False))
