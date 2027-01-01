# -*- coding: utf-8 -*-
"""החוקר - יומן הממצאים הקבוע.

ממזג את ההליכה (walk.json) לתוך data/chokker/findings.json, שבו כל ממצא נשאר לתמיד:
  פתוח -> תוקן (המוח תיקן) -> אומת (הליכה אחרי התיקון לא מצאה אותו) ; חזר = נסיגה, בעדיפות עליונה.
  "לבעלים" = שאלה אמיתית למיכאל (רק המוח מסמן כך, עם הצדדים). "הוכרע" = מיכאל ענה; ההכרעה נכנסת לכללים.
כל ממצא שתוקן הופך לבדיקת נסיגה קבועה: הכלל שלו נשאר ב-invariants.json לתמיד.

  python tools/chokker/ledger.py data/chokker/runs/2026-11-26
פלט: findings.json (מעודכן), <run>/summary.md (למוח), <run>/stats.json.
"""
import os, sys, io, json, hashlib, datetime, re, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DB = os.path.join(ROOT, 'data', 'chokker', 'findings.json')
INV = json.load(io.open(os.path.join(HERE, 'invariants.json'), encoding='utf-8'))
RULE = {r['id']: r for r in INV['rules']}
SITES = json.load(io.open(os.path.join(HERE, 'sites.json'), encoding='utf-8'))



def _analytics_noise(errs):
    """החוקר 17.12.2026: Clarity/Cloudflare Analytics נחסמים בארגז הענן (CORS, 502, ERR_FAILED בלי כתובת): לא תקלה באתר. אם ברשימה שגיאת איסוף כזו, גם 'Failed to load resource' הגנרית שלצדה נשמטת."""
    has = any(re.search(r'(clarity\.ms|cloudflareinsights\.com)', e) for e in errs)
    out = []
    for e in errs:
        if re.search(r'(clarity\.ms|cloudflareinsights\.com)', e):
            continue
        if has and re.search(r'Failed to load resource: (net::ERR_FAILED|the server responded with a status of (502|503|400))', e):
            continue
        out.append(e)
    return out


def _still_bad(k):
    """N02: בקשה שנכשלה ב-5xx נבדקת שוב; אם עכשיו תקינה זו תקלה חולפת של הרשת (החוקר 17.12.2026)."""
    m = re.match(r'^(404|5\d\d) (https?://\S+)', k)
    if not m:
        return True
    # 1.1.2027: בממלכת הזוהר אסור לגשת לנתיב תוכן מחוץ לדפדפן (הגנת הגירוד חסמה את המשרד בעבר): אין בדיקה חוזרת בקוד, והמוח בודק בדפדפן
    if 'xn--8dbacdxfna0hp.com' in m.group(2):
        return True
    import urllib.request
    for _ in range(2):
        try:
            r = urllib.request.urlopen(urllib.request.Request(m.group(2), headers={'User-Agent': 'LeokmeiChokker/1.0'}), timeout=25)
            if r.status < 400:
                return False
        except Exception:
            pass
    return True


def key(*parts):
    s = '|'.join(str(p) for p in parts)
    return hashlib.sha1(s.encode('utf-8')).hexdigest()[:12]


def norm(t):
    return re.sub(r'\d+', '#', (t or ''))[:90]


def collect(w):
    """ממצאים גולמיים מן ההליכה: (rule, site, page, scope, text, evidence)"""
    out = []
    for s in w['screens']:
        scope = '%s/%s' % (s.get('vp'), s.get('mode'))
        if s.get('fatal'):
            out.append(('E00-fatal', s['site'], s['page'], scope, s['fatal'][-200:], {}))
        for e in _analytics_noise(s.get('errors') or []):
            # החוקר 29.11.2026: 403 בממלכת הזוהר הוא הגנת הגירוד שחוסמת את הדפדפן של החוקר, לא תקלה של גולש (נספר ב-N03)
            if s['site'] == 'zohar' and 'status of 403' in e:
                continue
            # החוקר 1.12.2026: שפע יואל נעול בכוונה לעורכים ולמנהל (functions/api/_lib/sitelock.js) - דף הכניסה מוגש ב-401
            if s['site'] == 'shefa' and 'status of 401' in e:
                continue
            out.append(('E01-console', s['site'], s['page'], scope, e, {}))
        for v in (s.get('probe') or {}).get('v') or []:
            out.append((v['rule'], s['site'], s['page'], scope, v.get('text', ''), {k: v[k] for k in ('rect', 'daf', 'unit') if k in v}))
        if s.get('t_first_row') and s['t_first_row'] > (6 if s['vp'] in ('phone', 'tablet-p', 'tablet-l') else 4):
            out.append(('S01-slow-first', s['site'], s['page'], scope, 'השורה הראשונה הופיעה אחרי %.1f שניות' % s['t_first_row'], {}))
        if s.get('t_load') and s['t_load'] > 6:
            out.append(('S01-slow-first', s['site'], s['page'], scope, 'טעינה %.1f שניות' % s['t_load'], {}))
    for slug_, lst_ in (w.get('daf_order') or {}).items():
        for i_, a_, b_, why_ in lst_:
            out.append(('D01-daf-order', 'leokmei', slug_, 'flow', 'תווית דף שבורה (%s): %s אחרי %s (עמוד %s)' % (why_, b_, a_, i_), {}))
    for b in w.get('buttons', []):
        sc = '%s/btn' % b['vp']
        if b.get('fail'):
            out.append(('B01-btn-fail', b['site'], b['page'], sc, '%s: %s' % (b['btn'], b['fail'][:100]), {}))
        for e in _analytics_noise(b.get('errors') or []):
            if 'Failed to load resource' in e:
                continue   # 25.12.2026: שגיאת משאב (503 חולף) בלי כתובת - N02 מדווח אותה עם הכתובת; לא B02
            out.append(('B02-btn-error', b['site'], b['page'], sc, '%s: %s' % (b['btn'], e), {}))
        for v in (b.get('probe') or {}).get('v') or []:
            if v['rule'].startswith('G'):
                out.append((v['rule'], b['site'], b['page'], sc + ':' + b['btn'], v.get('text', ''), {}))
    for p in w.get('print', []):
        sc = 'print/%s/%s' % (p['profile'], p['perek'])
        if p.get('state') == 'blocked' and 'ביום' in str((p.get('report') or {}).get('error') or ''):
            # מכסת המבקר ("פרק אחד ביום") - החוקר אמור לרוץ עם dry=1; אם הגיע לכאן, זו תקלה בחוקר ולא בהדפסה
            out.append(('E02-walk', p['site'], p['page'], sc, 'ההדפסה נחסמה במכסת המבקר - החוקר רץ בלי dry=1', {}))
            continue
        if p.get('fatal') or p.get('state') != 'done':
            out.append(('P01-print-fail', p['site'], p['page'], sc, 'מצב %s %s' % (p.get('state'), (p.get('report') or {}).get('error') or (p.get('fatal') or '')[-150:]), {}))
            continue
        if p.get('measure_error'):
            out.append(('E02-walk', '*', '*', 'walk', 'מדידת ה-PDF נכשלה (תקלה בחוקר): %s' % p['measure_error'][-150:], {}))
        m = p.get('measure') or {}
        # P10: הדפסת פרק שמכילה יותר מפרק אחד (שורות "הדרן עלך" שונות)
        if len(m.get('hadran_late') or []) > 1 if 'hadran_late' in m else len(m.get('hadran_distinct') or []) > 2:
            out.append(('P10-print-multi-chapter', p['site'], p['page'], sc, 'הדפסת פרק אחד הכילה כמה פרקים (הדרן: %s)' % ' | '.join(m['hadran_distinct'][:4]), {}))
        # P09: אות בגופן חלופי בהדפסה. מותר: ◦ (U+25E6, תבליט רשימה בטקסט הסכם, נמדד ב-14.12: מגילה, בגופן Liberation) - מקרה ידוע ומוסכם.
        fb_ = {k: v for k, v in (m.get('fallback') or {}).items() if k not in ('U+25E6',)}
        if fb_:
            out.append(('P09-print-fallback-font', p['site'], p['page'], sc, 'בהדפסה אות בגופן חלופי (אינה בגופני הדפוס): %s' % ', '.join('%s (%s, עמוד %s)' % (k, v[1], v[0]) for k, v in sorted(fb_.items())[:6]), {}))
        if m.get('empty_pages'):
            out.append(('P02-empty-page', p['site'], p['page'], sc, 'עמודים ריקים: %s' % m['empty_pages'], {}))
        if m.get('em_dash') or m.get('en_dash'):
            out.append(('T01-em-dash', p['site'], p['page'], sc, 'בהדפסה: %d ארוכים, %d בינוניים' % (m['em_dash'], m['en_dash']), {}))
        if m.get('latin'):
            out.append(('P03-print-latin', p['site'], p['page'], sc, 'לועזית בהדפסה: %s' % m['latin'][:5], {}))
        for g in m.get('white_gaps') or []:
            out.append(('P04-white-gap', p['site'], p['page'], sc, 'חלל לבן של %s מ"מ בעמוד %s' % (g[1], g[0]), {'page': g[0]}))
        bl = m.get('balance_last')
        # בחוברת (lay=book) כל גיליון נושא שני עמודים זה לצד זה, ולכן "שני הטורים" של המדידה הם שני עמודים - לא איזון (החוקר 30.11.2026)
        if bl and bl['diff_mm'] > 10 and p.get('profile') != 'book':
            out.append(('P05-unbalanced-end', p['site'], p['page'], sc, 'סוף הפרק צולע: הפרש %s מ"מ בין הטורים' % bl['diff_mm'], {}))
        if p.get('t_layout', 0) > 60:
            out.append(('P06-print-slow', p['site'], p['page'], sc, 'העימוד נמשך %s שניות' % p['t_layout'], {}))
        for wv in ((p.get('report') or {}).get('warn') or [])[:15]:
            out.append(('P07-engine-warn', p['site'], p['page'], sc, wv, {}))
    # P08: גל איטיות (השובר 10.12.2026): ב-10.12 נמצאו 67 פרקים מעל 60 שניות מול 1-2 בלילות הקודמים, בלי שהחציון זז. ממצא אחד מערכתי
    # (לא ממצא לכל מסכת) כשיותר מ-15 פרקי הדפסה מתעמדים מעל 60 שניות באותה הליכה: משהו במנוע או בעומס, לא בפרק מסוים.
    _slow = [p for p in w.get('print', []) if (p.get('t_layout') or 0) > 60]
    if len(_slow) > 15:
        _ts = sorted(p.get('t_layout') or 0 for p in w.get('print', []))
        out.append(('P08-print-slow-wave', 'leokmei', '*', 'print', 'גל איטיות בהדפסה: %d פרקים מעל 60 שניות (חציון %.1f, מקסימום %.0f)' % (len(_slow), _ts[len(_ts) // 2], _ts[-1]), {}))
    kf = {}
    for s in SITES.values():
        kf.update(s.get('known_foreign', {}))
    for vp, n in (w.get('net') or {}).items():
        # החוקר 30.11.2026: לפי הדומיין הרשום (clarity.ms ולא a.clarity.ms ... u.clarity.ms - 17 ממצאים על שירות אחד)
        agg = collections.OrderedDict()
        for host, c in n.get('foreign', {}).items():
            if host == 'leokmei.com' or host.endswith('.leokmei.com'):
                continue   # החוקר 8.12.2026: nach.leokmei.com ושאר תתי-הדומיין הם חלק מ-leokmei.com (נטפרי: הכל תחת הדומיין), לא "דומיין זר"
            note = next((v for k, v in kf.items() if host.endswith(k)), '')
            base = '.'.join(host.split('.')[-2:]) if not note or note.startswith('מאושר') else host
            a_ = agg.setdefault(base, [0, set(), note])
            a_[0] += c; a_[1].add(host)
        for base, (c, hs, note) in agg.items():
            if note.startswith('מאושר'):
                continue   # שירות חיצוני שבעל הפרויקט אישר במפורש
            out.append(('N01-foreign-domain', '*', '*', 'net', '%s (%d בקשות%s) %s' % (base, c, ', %d שרתים' % len(hs) if len(hs) > 1 else '', note), {}))
        blocked = [k for k in n.get('bad', {}) if k.startswith('403 ') and any(h in k for h in SITES['zohar']['allowed'])]
        if blocked:
            out.append(('N03-bot-block', 'zohar', '*', 'net', 'הגנת הגירוד חסמה את החוקר ב-%d כתובות (403). דוגמה: %s' % (len(blocked), blocked[0][4:120]), {}))
        for k, c in n.get('bad', {}).items():
            if k in blocked:
                continue
            # החוקר 13.12.2026: בקשת איסוף של שירות חיצוני מאושר (Clarity / Cloudflare Analytics) נדחית בדפדפן אוטומטי (400): אינה תקלה באתר
            if re.search(r'^\d+ https?://[^/]*(clarity\.ms|cloudflareinsights\.com)/', k):
                continue
            if not _still_bad(k):
                continue
            out.append(('N02-http-error', '*', '*', 'net', k, {}))
    for e in w.get('errors') or []:
        out.append(('E02-walk', '*', '*', 'walk', e, {}))
    # החוקר 8.12.2026: האטה חד-פעמית בפרופיל אחד (13 שניות בבבא בתרא ברוחב רחב, בעוד שבמדידה חוזרת 1.6) היא עומס של הרצת ההליכה המקבילית.
    # אטיות אמיתית חוזרת בלפחות שני מסכים של אותו דף.
    cnt_ = collections.Counter((t[1], t[2]) for t in out if t[0] == 'S01-slow-first')
    out = [t for t in out if t[0] != 'S01-slow-first' or cnt_[(t[1], t[2])] >= 2]
    return out


def main():
    run = sys.argv[1]
    w = json.load(io.open(os.path.join(run, 'walk.json'), encoding='utf-8'))
    db = json.load(io.open(DB, encoding='utf-8')) if os.path.exists(DB) else {'about': 'יומן הממצאים הקבוע של החוקר. לא מוחקים ממנו לעולם.', 'findings': {}}
    F = db['findings']
    today = os.path.basename(run.rstrip('/'))[:10]  # runs/<תאריך>-push (סבב דחיפה) נרשם בתאריך עצמו
    raw = collect(w)
    # החוקר 1.12.2026: לילה שדולג. התזמון של GitHub דילג כליל על 1.12 ואיחר 6-9 שעות בלילות הקודמים.
    if not os.path.basename(run.rstrip('/')).endswith('-push'):
        runs_dir = os.path.dirname(run.rstrip('/'))
        prev = sorted(d_ for d_ in os.listdir(runs_dir) if re.match(r'^\d{4}-\d{2}-\d{2}$', d_) and d_ < today
                      and os.path.exists(os.path.join(runs_dir, d_, 'summary.md')))
        if prev:
            gap = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(prev[-1])).days
            if gap > 1:
                raw.append(('E03-night-skipped', '*', '*', 'net', 'ההליכה הלילית דולגה: בין %s ל-%s לא נרשמה הליכה מלאה (%d לילות)' % (prev[-1], today, gap - 1), {}))
    # החוקר 29.11.2026: קפיצות בציוני הדף - ממצא אחד לכל מסכת (עם הרשימה), לא אחד לכל קפיצה.
    # המקור המלא והשער הם tools/daf_check.py (data/daf-check/<מסכת>.json); כאן רק סימן שהגולש רואה את זה.
    jumps = collections.OrderedDict()
    for t in raw:
        if t[0] == 'L21-daf-jump':
            jumps.setdefault((t[1], t[2]), []).append(t[4].split(':', 1)[-1].strip())
    raw = [t for t in raw if t[0] != 'L21-daf-jump']
    for (site, page), js in jumps.items():
        u = sorted(set(js))
        raw.append(('L21-daf-jump', site, page, 'flow', 'רצף ציוני הדף נשבר ב-%d מקומות (פירוט: data/daf-check/%s.json): %s' % (len(u), page, ' ; '.join(u[:12])), {}))
    # החוקר 30.11.2026: אזהרות מנוע ההדפסה על עוגני תוס' (P07) - ממצא אחד למסכת, לא אחד לכל אזהרה ופרופיל (315 ממצאים).
    # המקור והמעקב המלא הם בודק העוגנים (data/fold/anchor-check.json); כאן רק סימן שהבעיה נראית בהדפסה.
    warns = collections.OrderedDict()
    for t in raw:
        if t[0] == 'P07-engine-warn':
            warns.setdefault((t[1], t[2]), set()).add(re.sub(r'\s+', ' ', t[4])[:120])
    raw = [t for t in raw if t[0] != 'P07-engine-warn']
    for (site, page), ws in warns.items():
        ws = sorted(ws)
        raw.append(('P07-engine-warn', site, page, 'print', 'מנוע ההדפסה הזהיר על עוגני תוספות שאינם במקומם (מעקב: data/fold/anchor-check.json): %d אזהרות' % len(ws), {'sample': ws[:3]}))
    # סריקת קובצי הספר (srcscan.py) - שיבושים שההליכה אינה רואה, כי היא רואה רק את המסכים הראשונים
    src = {}
    if os.path.exists(os.path.join(run, 'srcscan.json')):
        src = json.load(io.open(os.path.join(run, 'srcscan.json'), encoding='utf-8'))
        for h in src.get('hits', []):
            raw.append((h['rule'], 'leokmei', h['page'], 'src', h['text'], {}))
    # דוחות הבודקים הקיימים שמתריעים בוודאות (reportscan.py, 7.12.2026)
    if os.path.exists(os.path.join(run, 'reportscan.json')):
        rs_ = json.load(io.open(os.path.join(run, 'reportscan.json'), encoding='utf-8'))
        src.setdefault('files', [])
        src['files'] = list(src['files']) + rs_.get('files', [])
        for h in rs_.get('hits', []):
            raw.append((h['rule'], 'leokmei', h['page'], 'report', h['text'], {'n': h.get('n'), 'sample': h.get('sample')}))
    # בדיקות הרשת של השובר (netcheck.py, 6.12.2026): robots, ראש הדף, דחיסה, תוכן מעורב, קישורי דף הבית, מטמון
    if os.path.exists(os.path.join(run, 'netcheck.json')):
        for h in json.load(io.open(os.path.join(run, 'netcheck.json'), encoding='utf-8')).get('hits', []):
            raw.append((h['rule'], h['site'], h['page'], 'net', h['text'], {}))
    seen = set()
    scope_pages = {(s['site'], s['page']) for s in w['screens']} | {(p['site'], p['page']) for p in w.get('print', [])}
    # ממצא כלל-אתרי (page='*') נבדק בכל הליכה על האתר; ממצא רשת ('*','*') רק בהליכה שעברה על כל האתרים
    scope_pages |= {('leokmei', f_) for f_ in src.get('files', [])}
    walked_sites = {sp[0] for sp in scope_pages}
    scope_pages |= {(st, '*') for st in walked_sites}
    full_walk = len(walked_sites) >= 3
    newc, regr = 0, 0
    # רכיב משותף לכל דפי אתר כללי (סרגל, כפתור, מקף בתבנית) - ממצא אחד לאתר, לא אחד לכל דף
    SITEWIDE = {'G07-tiny-text', 'G04-tap-small', 'G02-offscreen', 'T01-em-dash', 'G05-font-fallback', 'G06-font-foreign'}
    # החוקר 30.11.2026: גם בלאוקמי רכיבי הממשק (סרגל, מגירה, כפתורי הדפדוף) זהים בכל המסכתות - כללי הממשק (G) ממצא אחד לאתר.
    # וממצא גודל-מגע שגם רוחבו וגם גובהו 24 ומעלה אינו ממצא (WCAG 2.5.8), גם אם הגיע מהליכה בבודק הישן.
    def _wide(r_, s_):
        return r_ in SITEWIDE and s_ != '*' and (s_ != 'leokmei' or r_.startswith('G'))

    def _big(r_, t_):
        m_ = re.search(r'\((\d+)x(\d+)\)', t_ or '')
        return r_ == 'G04-tap-small' and m_ and min(int(m_.group(1)), int(m_.group(2))) >= 24
    # החוקר 6.12.2026: G04 - ממצא אחד לכל סוג כפתור קטן (גודל + שתי מילים ראשונות של התווית), לא אחד לכל פסוק ("כתיבה במחברת על פסוק א/ב/ג" = 89 ממצאים)
    raw = [(r_, s_, p_, sc_, re.sub(r'\): (\S+(?: \S+)?).*', r'): \1', t_) if r_ == 'G04-tap-small' else t_, e_) for r_, s_, p_, sc_, t_, e_ in raw]
    # וכל מה שנאסף מדף חסימה (נתונים ישנים של הליכה קודמת)
    raw = [x for x in raw if not (x[0] == 'T01-em-dash' and x[1] == 'zohar' and re.search(r'הטקסטים שבאתר — ההגהה|סירוב עקרוני — פנה|מוצדקת — החסימה', x[4] or ''))]
    raw = [(r_, s_, '*' if _wide(r_, s_) else p_, sc_ + ' ' + str(p_)[-40:] if _wide(r_, s_) else sc_, t_, e_)
           for r_, s_, p_, sc_, t_, e_ in raw if not _big(r_, t_)]
    for rule, site, page, scope, text, ev in raw:
        k = key(rule, site, page, norm(text))
        if k in seen:
            F[k]['scopes'] = sorted(set(F[k].get('scopes', [])) | {scope})[:20]
            continue
        seen.add(k)
        r = RULE.get(rule, {})
        if k not in F:
            F[k] = {'rule': rule, 'site': site, 'page': page, 'text': text[:240], 'evidence': ev, 'first': today, 'status': 'פתוח',
                    'sev': r.get('sev', 'med'), 'title': r.get('text', rule), 'scopes': [scope], 'history': [[today, 'נמצא']]}
            newc += 1
        else:
            f = F[k]
            if f['status'] in ('אומת', 'תוקן'):
                f['status'] = 'חזר'
                f['history'].append([today, 'חזר - נסיגה'])
                regr += 1
            f['scopes'] = sorted(set(f.get('scopes', [])) | {scope})[:20]
        F[k]['last'] = today
        F[k]['nights'] = F[k].get('nights', 0) + 1
    gone = 0
    # 7.12.2026: ממצא שמפתחו התאחד (G04 לכל פסוק, מרכיבי אתר-כללי בכל דף, דף חסימה בממלכת הזוהר) אינו יכול לחזור בשמו הישן - נסגר כמוזג
    def _merged(f_):
        t_ = f_.get('text') or ''
        if f_['rule'] in SITEWIDE and f_['page'] != '*' and f_['site'] != '*' and (f_['site'] != 'leokmei' or f_['rule'].startswith('G')) and f_['rule'] != 'T01-em-dash':
            return True
        if f_['rule'] == 'T01-em-dash' and f_['site'] == 'zohar' and re.search(r'הטקסטים שבאתר — ההגהה|סירוב עקרוני — פנה|מוצדקת — החסימה', t_):
            return True
        if f_['rule'] == 'G04-tap-small' and _big(f_['rule'], t_):
            return True
        return False
    for k, f in F.items():
        if k not in seen and f['status'] in ('פתוח', 'חזר') and _merged(f):
            f['status'] = 'נעלם'
            f['history'].append([today, 'נעלם - מוזג/כוזב'])
            gone += 1
    for k, f in F.items():
        if k in seen or (f['site'], f['page']) not in scope_pages and f['site'] != '*':
            continue
        if f['site'] == '*' and not full_walk:
            continue
        if f['status'] in ('פתוח', 'תוקן', 'חזר'):
            f['status'] = 'אומת' if f['status'] in ('תוקן', 'חזר') else 'נעלם'
            f['history'].append([today, f['status']])
            gone += 1
    json.dump(db, io.open(DB, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open_ = [f for f in F.values() if f['status'] in ('פתוח', 'חזר') and f.get('last') == today]
    by = collections.Counter((f['rule'], f['title']) for f in open_)
    sevc = collections.Counter(f['sev'] for f in open_)
    st = {'date': today, 'raw': len(raw), 'unique_tonight': len(seen), 'new': newc, 'regressed': regr, 'gone': gone,
          'open_by_sev': dict(sevc), 'screens': len(w['screens']), 'prints': len(w.get('print', [])), 'buttons': len(w.get('buttons', []))}
    json.dump(st, io.open(os.path.join(run, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L = ['# החוקר - סיכום הלילה %s' % today, '',
         'מסכים: %(screens)d · הדפסות: %(prints)d · כפתורים: %(buttons)d · ממצאים ייחודיים: %(unique_tonight)d · חדשים: %(new)d · נסיגות: %(regressed)d · נעלמו/אומתו: %(gone)d' % st, '',
         '## לפי כלל (פתוחים הלילה)', '']
    for (rid, title), c in by.most_common():
        L.append('- %s (%d) - %s' % (rid, c, title))
    L += ['', '## דוגמאות (עד 5 לכל כלל)', '']
    shown = collections.Counter()
    for k, f in sorted(F.items(), key=lambda x: ({'high': 0, 'med': 1, 'low': 2}.get(x[1]['sev'], 3), x[1]['rule'])):
        if f not in open_ or shown[f['rule']] >= 5:
            continue
        shown[f['rule']] += 1
        L.append('- `%s` [%s] %s %s · %s · %s' % (k, f['status'], f['rule'], f['page'], ','.join(f.get('scopes', [])[:3]), f['text'][:150]))
    io.open(os.path.join(run, 'summary.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(json.dumps(st, ensure_ascii=False))


if __name__ == '__main__':
    main()
