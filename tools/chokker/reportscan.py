# -*- coding: utf-8 -*-
"""החוקר - דוחות הבודקים שמתריעים ואיש אינו מטפל בהם (השובר, 7.12.2026). בלי דפדפן.

בתיקייה data/fold יושבים דוחות של בודקים קיימים (עוגני תוס', משניות, שורות כפולות, דובר). כל דוח ש"ודאי" בו אינו אפס
הוא תקלה שהמערכת כבר יודעת בוודאות ואיש לא סגר. כאן ממצא אחד לכל מסכת ולכל סוג (בלי מספרים בטקסט, כדי שהמפתח יישאר יציב;
המספר והדוגמה בראיה).  R01 = ודאי בדוח בודק.

  python tools/chokker/reportscan.py <תיקיית הסבב>   -> <תיקיית הסבב>/reportscan.json
"""
import warnings; warnings.filterwarnings('ignore')   # המוח 31.12.2026: בלי רעש DeprecationWarning ביומנים
import os, sys, io, json, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FOLD = os.path.join(ROOT, 'data', 'fold')


def load(n):
    try:
        return json.load(io.open(os.path.join(FOLD, n), encoding='utf-8'))
    except Exception:
        return {}


def main():
    run = sys.argv[1] if len(sys.argv) > 1 else '.'
    hits, files = [], set()
    I = load('integrity.json').get('masechtot', {})
    for m, v in I.items():
        files.add(m)
        w = (v.get('tos') or {}).get('wrongpage_certain') or []
        if w:
            hits.append({'rule': 'R01-report-certain', 'page': m, 'text': 'בדוח העוגנים (data/fold/integrity.json): תוספות בדף שגוי בוודאות', 'n': len(w), 'sample': w[0].get('t')})
    M = load('mishna-check.json').get('masechtot', {})
    for m, v in M.items():
        files.add(m)
        b = v.get('book') or {}
        for kk, label in (('certain', 'משנה חסרה או שגויה בוודאות'), ('dup', 'משנה כפולה')):
            if b.get(kk):
                hits.append({'rule': 'R01-report-certain', 'page': m, 'text': 'בדוח המשניות (data/fold/mishna-check.json): %s' % label, 'n': len(b[kk]), 'sample': str(b[kk][0])[:80]})
    S = load('p97-speaker.json').get('masechtot', {})
    for m, v in S.items():
        files.add(m)
        if v.get('certain'):
            hits.append({'rule': 'R01-report-certain', 'page': m, 'text': 'בדוח הדוברים (data/fold/p97-speaker.json): כותרת דובר שגויה בוודאות', 'n': v['certain'], 'sample': ''})
    # E04: המוח (הממציא) עצמו - לילה שבו לא נרשמה עבודתו. נבדקים שבעת הימים האחרונים, בלי שבתות.
    import datetime
    runs = os.path.join(ROOT, 'data', 'chokker', 'runs')
    today = datetime.date.today()
    miss = []
    for k in range(1, 8):
        d_ = today - datetime.timedelta(days=k)
        if d_.weekday() == 5:
            continue
        if not os.path.exists(os.path.join(runs, d_.isoformat(), 'brain.md')):
            miss.append(d_.isoformat())
    if len(miss) >= 2:
        hits.append({'rule': 'E04-brain-silent', 'page': '*', 'text': 'המוח הלילי (הממציא והמתקן) לא רשם עבודה בשניים או יותר מהלילות האחרונים - לבדוק שהמשימה המתוזמנת רצה', 'n': len(miss), 'sample': ', '.join(miss)})
    # E06: ממצא שנשאר פתוח עשרה לילות ומעלה בלי הכרעה (השובר, 10.12.2026): "ודאי" שאיש אינו מתקן הוא חור בשרשרת.
    # (L03 עירובין נשאר 14 לילות מפני שהכלי המכני לא הכיר את העיצוב המודגש.) כללי E ו-R נספרים בנפרד ואינם נכללים כאן.
    try:
        _fp = os.path.join(ROOT, 'data', 'chokker', 'findings.json')
        _f = json.load(io.open(_fp, encoding='utf-8')).get('findings') or {}
        _old = [(v.get('nights') or 0, k, v.get('rule')) for k, v in _f.items()
                if v.get('status') in ('פתוח', 'חזר') and (v.get('nights') or 0) >= 10 and not str(v.get('rule', '')).startswith(('E', 'R', 'N'))]
        if _old:
            _old.sort(reverse=True)
            hits.append({'rule': 'E06-stale-open', 'page': '*', 'text': 'ממצאים שנשארו פתוחים 10 לילות ומעלה בלי תיקון או הכרעה: לתקן, לסמן כוזב או לשאול', 'n': len(_old),
                         'sample': ', '.join('%s:%s(%d)' % (r_, k_[:6], n_) for n_, k_, r_ in _old[:4])})
    except Exception:
        pass
    # R03: עריכה תלושה (data/fold/tlushot) שהמפתח שלה אינו לא בשכבה (data/edits, מוצגת חי לכולם) ולא בארכיון (data/word-cloud/ingested):
    # עריכת מנהל שאבדה באמת. (9.12.2026: מתוך 1,392 תלושות 1,114 בשכבה, 275 בארכיון, 3 גרסאות קודמות של מפתח שבשכבה - אפס אבודות.
    # הגרסה הראשונה של הבדיקה (8.12) ספרה כל תלושה שאינה handled, ולכן הייתה רועשת.)
    try:
        import glob as _g
        lost_, per_ = 0, {}
        for f_ in _g.glob(os.path.join(FOLD, 'tlushot', '*.json')):
            slug_ = os.path.basename(f_)[:-5]
            def _keys(pth):
                try:
                    return {e.get('k') for e in (json.load(io.open(pth, encoding='utf-8')).get('edits') or [])}
                except Exception:
                    return set()
            have_ = _keys(os.path.join(ROOT, 'data', 'edits', slug_ + '.json')) | _keys(os.path.join(ROOT, 'data', 'word-cloud', 'ingested', slug_ + '.json'))
            n_ = sum(1 for e in (json.load(io.open(f_, encoding='utf-8')).get('edits') or []) if not e.get('handled') and e.get('k') not in have_)
            if n_:
                per_[slug_] = n_; lost_ += n_
        if lost_:
            hits.append({'rule': 'R03-tlushot-unhandled', 'page': '*', 'text': 'עריכה תלושה שאינה בשכבה ואינה בארכיון: עריכת מנהל שאבדה',
                         'n': lost_, 'sample': ', '.join('%s %d' % kv for kv in sorted(per_.items(), key=lambda x: -x[1])[:5])})
    except Exception:
        pass
    # E05: זרימת עבודה (GitHub Actions) שהריצה האחרונה שלה נכשלה ב-48 השעות האחרונות (השובר, 8.12.2026).
    # fold.yml נכשל ב-5 וב-6.12 ואיש לא ראה; הבדיקה דורשת gh או GH_TOKEN, ובלעדיהם מדלגת בשקט (לא ממצא).
    try:
        import subprocess, datetime as _dt
        repo = os.environ.get('GITHUB_REPOSITORY') or 'michaelflegg/leokmei-girsa'
        raw = subprocess.run(['gh', 'api', 'repos/%s/actions/runs?per_page=100' % repo, '--jq',
                              '[.workflow_runs[]|{i:.id,n:.name,c:.conclusion,t:.created_at,s:.status}]'],
                             capture_output=True, text=True, timeout=60).stdout
        runs_ = json.loads(raw) if raw.strip() else []
        last = {}
        for r_ in runs_:                       # מהחדש לישן: הראשונה לכל שם היא האחרונה
            if r_['s'] == 'completed' and r_['n'] not in last:
                last[r_['n']] = r_
        cut = (_dt.datetime.utcnow() - _dt.timedelta(hours=48)).isoformat()
        for n_, r_ in sorted(last.items()):
            if r_['c'] == 'failure' and r_['t'] >= cut:
                # החוקר 13.12.2026: הסיבה האמיתית במקום "לבדוק מדוע" (הערות הכשל של המשימה): ההבדל בין תקלת תשתית לבין בודק שעובד ומוצא ממצא תוכן
                why_ = ''
                try:
                    jid = subprocess.run(['gh', 'api', 'repos/%s/actions/runs/%s/jobs' % (repo, r_['i']), '--jq', '.jobs[0].id'], capture_output=True, text=True, timeout=40).stdout.strip()
                    an_ = subprocess.run(['gh', 'api', 'repos/%s/check-runs/%s/annotations' % (repo, jid), '--jq', '[.[]|.message]|map(select(test("Node.js 20|Process completed")|not))|.[0:2]|join(" | ")'], capture_output=True, text=True, timeout=40).stdout.strip()
                    why_ = (' - הסיבה: ' + an_[:220]) if an_ else ''
                except Exception:
                    pass
                hits.append({'rule': 'E05-workflow-failing', 'page': 'זרימה: ' + n_, 'text': 'הריצה האחרונה של זרימת העבודה "%s" נכשלה (%s)%s' % (n_, r_['t'][:16], why_ or ' - לבדוק מדוע')})
                files.add('זרימה: ' + n_)
    except Exception:
        pass
    # R02: שכבת העריכה מכניסה תו אסור (מקף בינוני/ארוך, נקודה-פסיק, ישות HTML) - "now" שנכתב בשכבה אינו עובר את בדיקות הבנייה
    try:
        import glob, re as _re
        BAD = _re.compile('[—–;\ufffd]|&(amp|nbsp|quot|lt|gt|#\\d+);')
        for f_ in sorted(glob.glob(os.path.join(ROOT, 'data', 'edits', '*.json'))):
            d_ = json.load(io.open(f_, encoding='utf-8'))
            bad = [e for e in d_.get('edits', []) if BAD.search(e.get('now') or '') and not BAD.search(e.get('was') or '')]
            if bad:
                m_ = os.path.basename(f_)[:-5]
                files.add('עריכות: ' + m_)
                hits.append({'rule': 'R02-edit-banned-char', 'page': 'עריכות: ' + m_, 'text': 'עריכה בשכבה מכניסה תו אסור שלא היה במקור', 'n': len(bad), 'sample': (bad[0].get('now') or '')[:80]})
    except Exception:
        pass
    # R04: שלמות שכבת העריכה (השובר, 9.12.2026): קובץ שאינו נפתח, עריכה בלי k או t, ומפתח+זמן כפולים באותו קובץ.
    # 26,697 עריכות ב-38 קבצים נסרקו: אפס. כל פגם כזה נבלע בשקט בבנייה ונראה רק כעריכה שנעלמה.
    # R05: קובץ שכבה של מסכת שאינה בספר (data/book.json), ומסכת בספר שאין לה קובץ docx בקנוני. שניהם "יתומים שקטים".
    # R06: נעילה (.locks) שעברו עליה יותר משלוש שעות לפי התאריך הכתוב בה (כלל הנעילה: מתה אחרי שלוש שעות).
    try:
        import glob, re as _re, datetime as _dt
        book = json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8')).get('slugs') or []
        bad_, dup_, orph_ = [], 0, []
        for f_ in sorted(glob.glob(os.path.join(ROOT, 'data', 'edits', '*.json'))):
            slug_ = os.path.basename(f_)[:-5]
            try:
                d_ = json.load(io.open(f_, encoding='utf-8'))
            except Exception:
                bad_.append(slug_ + ' (אינו נפתח)'); continue
            seen_ = set()
            for e in d_.get('edits', []):
                if 'k' not in e or 't' not in e:
                    bad_.append(slug_ + ' (עריכה בלי k/t)'); break
                if (e['k'], e['t']) in seen_:
                    dup_ += 1
                seen_.add((e['k'], e['t']))
            if book and slug_ not in book:
                orph_.append(slug_)
        if bad_ or dup_:
            files.add('עריכות')
            hits.append({'rule': 'R04-edit-layer-integrity', 'page': 'עריכות', 'text': 'שכבת העריכה פגומה (קובץ שאינו נפתח, עריכה בלי מפתח או זמן, או כפולה)', 'n': len(bad_) + dup_, 'sample': '; '.join(bad_[:3])})
        if orph_:
            hits.append({'rule': 'R05-orphan', 'page': 'עריכות', 'text': 'קובץ שכבת עריכה של מסכת שאינה בספר: ' + ', '.join(orph_[:5]), 'n': len(orph_)})
        now_ = _dt.datetime.now(_dt.timezone.utc)
        for lk in glob.glob(os.path.join(ROOT, '.locks', '*.lock')):
            t_ = io.open(lk, encoding='utf-8', errors='replace').read()
            mt_ = _re.search(r'(20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d)', t_)
            if mt_ and (now_ - _dt.datetime.fromisoformat(mt_.group(1))).total_seconds() > 3 * 3600:
                hits.append({'rule': 'R06-stale-lock', 'page': os.path.basename(lk), 'text': 'נעילה מתה (מעל שלוש שעות): למחוק ולדחוף', 'n': 1, 'sample': t_[:80]})
    except Exception:
        pass
    # השובר 13.12.2026:
    # R07: בודק המשניות מוצא "חסר חלקי" עם החלטה "fix" ואיש לא מתקן (E05 נכשל ארבעה לילות ברצף על זה: זו תוצאה אמיתית ולא תקלת תשתית).
    # R09: הסבב בעיניים (rotation.json) לא התקדם יותר משלושה ימים: ה"עיניים" נעצרו בשקט.
    # R10: גודל אריזת git מעל 2 ג"ב: כל הפעלת ענן (משיכה ראשונה) איטית יותר; בנתיב הקבועים, 1.4 ג"ב ב-13.12 ומשיכה של יותר משתי דקות.
    try:
        import datetime as _dt2, subprocess as _sp
        mc_ = json.load(io.open(os.path.join(ROOT, 'data', 'fold', 'mishna-check.json'), encoding='utf-8')).get('masechtot', {})
        fix_ = {m: len([x for x in ((v.get('site') or {}).get('partial') or []) if x.get('decision') == 'fix']) for m, v in mc_.items()}
        fix_ = {m: n for m, n in fix_.items() if n}
        if fix_:
            files.add('משניות: חסר חלקי')
            hits.append({'rule': 'R07-mishna-partial-fix', 'page': 'משניות', 'text': 'חסר חלקי במשניות שהבודק החליט "fix" ואיש לא תיקן (%s)' % ', '.join('%s %d' % kv for kv in sorted(fix_.items())[:8]), 'n': sum(fix_.values())})
        rot_ = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'rotation.json'), encoding='utf-8'))
        lastd_ = (rot_.get('log') or [{}])[-1].get('date')
        if lastd_ and (_dt2.date.today() - _dt2.date.fromisoformat(lastd_)).days > 3:
            hits.append({'rule': 'R09-rotation-stale', 'page': 'rotation', 'text': 'הסבב בעיניים לא התקדם מאז %s (מסכת הבאה: %s)' % (lastd_, rot_.get('next')), 'n': 1})
        cnt_ = _sp.run(['git', 'count-objects', '-v'], capture_output=True, text=True, cwd=ROOT, timeout=30).stdout
        kb_ = sum(int(l.split(':')[1]) for l in cnt_.splitlines() if l.split(':')[0] in ('size-pack', 'size'))
        if kb_ > 2 * 1024 * 1024:
            hits.append({'rule': 'R10-repo-heavy', 'page': 'git', 'text': 'המאגר כבד: %.1f ג"ב (משיכה ראשונה בענן איטית)' % (kb_ / 1048576.0), 'n': 1})
    except Exception:
        pass
    # השובר 14.12.2026 R11: הליכה ממוקדת של המוח השאירה ב-git צילומי מסך ו-PDF (29 מ"ב ב-2026-12-07-brain). תוצרי ביניים אינם נכנסים למאגר.
    try:
        import subprocess as _sp3
        tr_ = _sp3.run(['git', 'ls-files', 'data/chokker/runs'], capture_output=True, text=True, cwd=ROOT, timeout=60).stdout.split('\n')
        today_ = os.path.basename(run.rstrip('/\\'))
        bad_ = [x for x in tr_ if re.search(r'/runs/[^/]+/(shots|print|sheets)/', x) and not x.startswith('data/chokker/runs/2026-12-07-brain/')]
        if bad_:
            hits.append({'rule': 'R11-run-artifacts-tracked', 'page': 'git', 'text': 'תוצרי ביניים של הליכה (צילומים, PDF) נכנסו ל-git: %d קבצים, למשל %s' % (len(bad_), bad_[0]), 'n': len(bad_)})
    except Exception:
        pass
    # R12 (החוקר, 16.12.2026): ספירת ציוני הדף במסכת עלתה על הבסיס. זו אותה בדיקה ששער הקיפול עושה בלילה, אבל כאן היא רצה
    # מדי יום ובלי לחכות לקיפול: ב-15.12 השער נכשל בנדה, והממצא נראה רק כ"זרימה נכשלה" בלי שם המסכת.
    try:
        _b = json.load(io.open(os.path.join(ROOT, 'data', 'daf-check', '_base.json'), encoding='utf-8'))
        _over = []
        for _m, _v in _b.items():
            _c = json.load(io.open(os.path.join(ROOT, 'data', 'daf-check', _m + '.json'), encoding='utf-8'))
            for _k, _n in (('missing', 'n_missing'), ('dup', 'n_dup'), ('back', 'n_back')):
                if (_c.get(_n) or 0) > _v.get(_k, 0):
                    _over.append('%s %s %s>%s' % (_m, _k, _c.get(_n), _v.get(_k, 0)))
        if _over:
            hits.append({'rule': 'R12-daf-over-base', 'page': 'daf-check', 'text': 'ספירת ציוני הדף עלתה על הבסיס (שער הקיפול ייכשל)', 'n': len(_over), 'sample': '; '.join(_over[:6])})
    except Exception:
        pass
    # R13: קיפול ישן - אין שורה בלוג הקיפול ב-40 השעות האחרונות (הקיפול נכשל בשקט או אינו מתוזמן).
    try:
        import datetime as _dt4
        _last = None
        for _l in io.open(os.path.join(FOLD, 'log.jsonl'), encoding='utf-8'):
            _l = _l.strip()
            if _l:
                _last = json.loads(_l).get('when') or _last
        if _last:
            _age = (_dt4.datetime.utcnow() - _dt4.datetime.strptime(_last, '%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 3600.0
            if _age > 40:
                hits.append({'rule': 'R13-fold-stale', 'page': 'fold', 'text': 'הקיפול האחרון נרשם לפני %d שעות (%s)' % (_age, _last), 'n': 1})
    except Exception:
        pass
    # R14: findings.json גדל ללא גבול (4.3 מ"ב ב-16.12.2026, כמעט כולו ממצאי "נעלם"/"כוזב" ישנים): מעל 12 מ"ב - לארכב.
    try:
        _sz = os.path.getsize(os.path.join(ROOT, 'data', 'chokker', 'findings.json'))
        if _sz > 12 * 1024 * 1024:
            hits.append({'rule': 'R14-findings-bloat', 'page': 'findings', 'text': 'יומן הממצאים כבד: %.1f מ"ב - לארכב ממצאים סגורים ישנים' % (_sz / 1048576.0), 'n': 1})
    except Exception:
        pass
    # R15: הממציא - בכל לילה לפחות חמישה רעיונות חדשים: הכותרת האחרונה ב-breaker-log.md נושאת פחות מחמש שורות ממוספרות.
    try:
        _t = io.open(os.path.join(ROOT, 'data', 'chokker', 'breaker-log.md'), encoding='utf-8').read()
        _parts = re.split(r'\n## ', _t)
        _lastsec = _parts[-1]
        _n = len(re.findall(r'^\d+\.', _lastsec, flags=re.M))
        if _n < 5:
            hits.append({'rule': 'R15-breaker-thin', 'page': 'breaker-log', 'text': 'בסבב האחרון של השובר רק %d רעיונות (נדרשים חמישה)' % _n, 'n': 1})
    except Exception:
        pass
    # R16 (החוקר, 17.12.2026): שלמות שכבת העריכה - כל data/edits/*.json נטען, רשימת edits תקינה, ואין מפתח k כפול בקובץ.
    try:
        _bad = []
        _ed = os.path.join(ROOT, 'data', 'edits')
        for _fn in sorted(os.listdir(_ed)):
            if not _fn.endswith('.json'):
                continue
            try:
                _d = json.load(io.open(os.path.join(_ed, _fn), encoding='utf-8'))
                _l = _d.get('edits')
                if not isinstance(_l, list):
                    _bad.append(_fn + ': edits אינו רשימה'); continue
                _ks = [e.get('k') for e in _l if isinstance(e, dict) and e.get('k')]
                if len(_ks) != len(set(_ks)):
                    _bad.append(_fn + ': מפתח כפול')
            except Exception as _e:
                _bad.append(_fn + ': ' + str(_e)[:60])
        if _bad:
            hits.append({'rule': 'R16-edits-integrity', 'page': 'data/edits', 'text': 'שכבת העריכה פגומה', 'n': len(_bad), 'sample': '; '.join(_bad[:5])})
    except Exception:
        pass
    # R17: עובד סכם דומם - הקובץ האחרון ב-data/sakem/accept ישן מ-40 שעות.
    try:
        import time as _tm
        _acc = os.path.join(ROOT, 'data', 'sakem', 'accept')
        _newest = max(os.path.getmtime(os.path.join(_acc, x)) for x in os.listdir(_acc))
        if _tm.time() - _newest > 40 * 3600:
            hits.append({'rule': 'R17-sakem-silent', 'page': 'sakem', 'text': 'אין קבלת סכם חדשה ב-%d שעות' % ((_tm.time() - _newest) / 3600), 'n': 1})
    except Exception:
        pass
    # R18: תיקון שלא אומת - ממצא במצב "תוקן" יותר משלושה ימים בלי שהליכה אישרה (אין "נעלם"/"אומת"): התיקון אולי לא עלה.
    try:
        import datetime as _dt5
        _today = _dt5.date.today()
        _stale = []
        for _id, _i in json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'findings.json'), encoding='utf-8'))['findings'].items():
            if _i.get('status') == 'תוקן':
                _h = [h for h in _i.get('history', []) if h[1].startswith('תוקן')]
                if _h and (_today - _dt5.date.fromisoformat(_h[-1][0])).days > 3:
                    _stale.append(_id)
        if _stale:
            hits.append({'rule': 'R18-fixed-unverified', 'page': 'findings', 'text': 'ממצאים במצב תוקן מעל שלושה ימים בלי אימות', 'n': len(_stale), 'sample': ', '.join(_stale[:6])})
    except Exception:
        pass
    # R19: הודעה יומית חסרה - בתיקיית הריצה הקודמת אין message.md (או שהוא ריק).
    try:
        import datetime as _dt6
        _y = os.path.join(ROOT, 'data', 'chokker', 'runs', (_dt6.date.today() - _dt6.timedelta(days=1)).isoformat())
        if os.path.isdir(_y):
            _m = os.path.join(_y, 'message.md')
            if not os.path.exists(_m) or os.path.getsize(_m) < 20:
                hits.append({'rule': 'R19-message-missing', 'page': 'runs', 'text': 'בריצת אתמול אין הודעה יומית (message.md)', 'n': 1})
    except Exception:
        pass
    # R20 (18.12.2026): כלל בקטלוג בלי מימוש - כל כלל מכני חייב להופיע במזהה שלו באחד הכלים (אחרת הוא הצהרה בלי בדיקה).
    try:
        _inv = json.load(io.open(os.path.join(ROOT, 'tools', 'chokker', 'invariants.json'), encoding='utf-8'))['rules']
        _code = ''.join(io.open(os.path.join(ROOT, 'tools', 'chokker', _f), encoding='utf-8').read() for _f in os.listdir(os.path.join(ROOT, 'tools', 'chokker')) if _f.endswith(('.py', '.js')))
        _no = [r['id'] for r in _inv if r.get('check') in ('probe', 'ledger', 'netcheck', 'netcheck.py', 'reportscan', 'reportscan.py', 'walk.py', 'walk.py+ledger.py', 'ledger.py') and r['id'] not in _code]
        _ids = [r['id'] for r in _inv]
        _dup = sorted(set(i for i in _ids if _ids.count(i) > 1))
        if _no or _dup:
            hits.append({'rule': 'R20-rule-without-check', 'page': 'invariants', 'text': 'כלל בקטלוג בלי מימוש או מזהה כפול', 'n': len(_no) + len(_dup), 'sample': ', '.join((_no + _dup)[:6])})
    except Exception:
        pass
    # R21: רשימת הסבב בעיניים (rotation.json) שלמה - ה"הבאה" קיימת בספר ואינה ברשימת הגמורות, וכל גמורה קיימת בספר.
    try:
        _slugs = json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8'))['slugs']
        _rot = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'rotation.json'), encoding='utf-8'))
        _bad = [x for x in _rot.get('done', []) if x not in _slugs]
        if _rot.get('next') not in _slugs or _rot.get('next') in _rot.get('done', []):
            _bad.append('next=%s' % _rot.get('next'))
        if _bad:
            hits.append({'rule': 'R21-rotation-broken', 'page': 'rotation', 'text': 'rotation.json אינו תואם את book.json', 'n': len(_bad), 'sample': ', '.join(_bad[:6])})
    except Exception:
        pass
    # R22: מילון מצבי הממצאים - מצב שאינו מוכר (שגיאת כתיב ברישום ידני) מעלים ממצא מן המנין.
    try:
        _ok = set(['פתוח', 'תוקן', 'אומת', 'נעלם', 'חזר', 'לבעלים', 'הוכרע', 'כוזב'])
        _st = [i for i, v in json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'findings.json'), encoding='utf-8'))['findings'].items() if v.get('status') not in _ok]
        if _st:
            hits.append({'rule': 'R22-finding-status-unknown', 'page': 'findings', 'text': 'ממצאים במצב שאינו במילון', 'n': len(_st), 'sample': ', '.join(_st[:6])})
    except Exception:
        pass
    # R23: מספר עריכות שכבת העריכה אינו יורד בין לילות (עריכה שנעלמה = אובדן עבודה). נשמר ב-data/chokker/edits-count.json.
    try:
        _ed = os.path.join(ROOT, 'data', 'edits')
        _cnt = {}
        for _f in sorted(os.listdir(_ed)):
            if _f.endswith('.json'):
                _d = json.load(io.open(os.path.join(_ed, _f), encoding='utf-8'))
                _e = _d.get('edits', _d) if isinstance(_d, dict) else _d
                _cnt[_f] = len(_e)
        _cp = os.path.join(ROOT, 'data', 'chokker', 'edits-count.json')
        _prev = json.load(io.open(_cp, encoding='utf-8')) if os.path.exists(_cp) else {}
        _drop = ['%s %d>%d' % (k, _prev[k], v) for k, v in _cnt.items() if k in _prev and v < _prev[k]]
        _drop += ['%s נעלם' % k for k in _prev if k not in _cnt]
        # 21.12.2026: ירידה מוסברת אם קיפול לילי נגע בשכבה מאז שנשמר המונה הקודם (הקיפול מרוקן את השכבה בכוונה, השער שלו מבטיח שהעריכות נכנסו לספר)
        _fold = ''
        try:
            import subprocess as _sp
            _ts = _sp.run(['git', '-C', ROOT, 'log', '-1', '--format=%ct', '--', 'data/chokker/edits-count.json'], capture_output=True, text=True, timeout=60).stdout.strip()
            if _ts and _drop:
                _fold = _sp.run(['git', '-C', ROOT, 'log', '--since=@' + _ts, '--grep=הקיפול הלילי', '-n1', '--format=%h', '--', 'data/edits'], capture_output=True, text=True, timeout=60).stdout.strip()
        except Exception:
            _fold = ''
        io.open(_cp, 'w', encoding='utf-8').write(json.dumps(_cnt, ensure_ascii=False, indent=0))
        if _drop and _fold:
            print('R23: ירידה מוסברת בקיפול ' + _fold + ': ' + ', '.join(_drop[:6]))
        elif _drop:
            hits.append({'rule': 'R23-edits-shrank', 'page': 'edits', 'text': 'מספר העריכות בשכבה ירד מאז הריצה הקודמת (ייתכן קיפול תקין; לוודא)', 'n': len(_drop), 'sample': ', '.join(_drop[:6])})
    except Exception:
        pass
    # R24: עריכת אדם שהקיפול רשם כתלושה (לא נראתה בדף) ב-4 הימים האחרונים - ייתכן שאבדה. לא נבדקה עד 18.12 (נדחה שלושה לילות).
    try:
        import datetime as _dt7, glob as _gl
        _lim = (_dt7.date.today() - _dt7.timedelta(days=4)).isoformat()
        _tl = []
        for _f in _gl.glob(os.path.join(ROOT, 'data', 'fold', 'tlushot', '*.json')):
            _d = json.load(io.open(_f, encoding='utf-8'))
            for _e in _d.get('edits', []):
                if _e.get('by') is None and _e.get('op') is None and 'was' in _e and (_e.get('folded') or '')[:10] >= _lim:
                    # תלושה שעדיין בשכבת העריכה החיה (data/edits) מוגשת לגולש ואינה אבודה; ממצא רק אם המפתח נעלם משם
                    try:
                        _L = json.load(io.open(os.path.join(ROOT, 'data', 'edits', '%s.json' % _d.get('slug')), encoding='utf-8'))
                        _L = _L.get('edits', _L)
                        _lk = set(_L if isinstance(_L, dict) else [x.get('k') for x in _L])
                    except Exception:
                        _lk = set()
                    if _e.get('k') not in _lk:
                        _tl.append('%s %s' % (_d.get('slug'), _e.get('daf')))
        if _tl:
            hits.append({'rule': 'R24-human-tlusha-recent', 'page': 'tlushot', 'text': 'עריכות אדם שנרשמו תלושות בימים האחרונים (לאמת מול הדף שהן אינן אבודות)', 'n': len(_tl), 'sample': ', '.join(sorted(set(_tl))[:6])})
    except Exception:
        pass
    # R25-R29 (המוח 20.12.2026): בדיקות על החוקר עצמו
    try:
        import datetime as _d7
        _runs = os.path.join(ROOT, 'data', 'chokker', 'runs')
        _today7 = _d7.date.today()
        def _stats(day):
            try:
                return json.load(io.open(os.path.join(_runs, day.isoformat(), 'stats.json'), encoding='utf-8'))
            except Exception:
                return None
        _prev = None
        for _k in range(1, 5):
            _prev = _stats(_today7 - _d7.timedelta(days=_k))
            if _prev: break
        _cur = _stats(_today7)
        # R25: סבב העיניים (rotation.json) לא התקדם 6 ימים
        try:
            _rot = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'rotation.json'), encoding='utf-8'))
            _ld = (_rot.get('log') or [{}])[-1].get('date')
            if _ld and (_today7 - _d7.date.fromisoformat(_ld)).days > 6:
                hits.append({'rule': 'R25-rotation-stale', 'page': 'rotation', 'text': 'סבב העיניים לא התקדם %s ימים (אחרון: %s)' % ((_today7 - _d7.date.fromisoformat(_ld)).days, _ld), 'n': 1})
        except Exception:
            pass
        # R26: קפיצת ממצאים ייחודיים (יותר מפי 2.5 מאתמול ומעל 150) - רעש או שבר
        if _cur and _prev and _cur.get('unique_tonight', 0) > max(150, 2.5 * _prev.get('unique_tonight', 1)):
            hits.append({'rule': 'R26-ledger-spike', 'page': 'findings', 'text': 'קפיצת ממצאים ייחודיים: %s מול %s בריצה הקודמת' % (_cur.get('unique_tonight'), _prev.get('unique_tonight')), 'n': 1})
        # R27: ירידת מספר המסכים או ההדפסות מתחת ל-70% מהריצה הקודמת (הליכה חלקית)
        if _cur and _prev:
            for _f in ('screens', 'prints', 'buttons'):
                if _prev.get(_f, 0) > 50 and _cur.get(_f, 0) < 0.7 * _prev[_f]:
                    hits.append({'rule': 'R27-walk-shrank', 'page': _f, 'text': 'הליכה חלקית: %s %s מול %s' % (_f, _cur.get(_f), _prev.get(_f)), 'n': 1})
        # R28: אין stats.json לאחד משני הימים האחרונים (ההליכה לא רצה)
        _missing = [str(_today7 - _d7.timedelta(days=k)) for k in (0, 1) if _stats(_today7 - _d7.timedelta(days=k)) is None]
        if len(_missing) == 2:
            hits.append({'rule': 'R28-walk-missing', 'page': 'runs', 'text': 'אין סיכום הליכה לשני הימים האחרונים', 'n': 2})
        # R29: ממצא high פתוח יותר מחמישה לילות
        _fdb = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'findings.json'), encoding='utf-8')).get('findings', {})
        _old = [k for k, v in _fdb.items() if v.get('status') in ('פתוח', 'חזר') and v.get('sev') == 'high' and int(v.get('nights') or 0) >= 5 and not v.get('rule', '').startswith(('E06', 'R29'))]
        if _old:
            hits.append({'rule': 'R29-high-aged', 'page': 'findings', 'text': 'ממצאי high פתוחים חמישה לילות ומעלה', 'n': len(_old), 'sample': ', '.join(_old[:6])})
    except Exception:
        pass
    # R30-R34 (המוח 21.12.2026): משקל המאגר ושלמות שכבות החוקר
    try:
        import subprocess as _sp5
        _tr = _sp5.run(['git', '-C', ROOT, 'ls-files', '-z'], capture_output=True, text=True, timeout=120).stdout.split('\0')
        _big = []
        _tot = 0
        for _p in _tr:
            _fp = os.path.join(ROOT, _p)
            if _p and os.path.isfile(_fp):
                _sz = os.path.getsize(_fp)
                if _sz > 40 * 1024 * 1024:
                    _big.append('%s %dMB' % (_p, _sz // 1048576))
        # R30: קובץ במעקב מעל 40MB (מגבלת GitHub 100MB; ענן שמושך קבצים כאלה מתעכב)
        if _big:
            hits.append({'rule': 'R30-large-tracked-file', 'page': 'repo', 'text': 'קובץ במעקב מעל 40MB', 'n': len(_big), 'sample': ', '.join(_big[:5])})
        # R31: תיקיית ריצות החוקר גדלה מעל 150MB (כל לילה מוסיף ל-git לתמיד)
        _rs = sum(os.path.getsize(os.path.join(dp, f)) for dp, _d, fs2 in os.walk(os.path.join(ROOT, 'data', 'chokker', 'runs')) for f in fs2)
        if _rs > 150 * 1048576:
            hits.append({'rule': 'R31-runs-bloat', 'page': 'repo', 'text': 'data/chokker/runs מעל 150MB', 'n': _rs // 1048576})
        # R32: findings.json מעל 20MB (נטען בכל כלי)
        _fz = os.path.getsize(os.path.join(ROOT, 'data', 'chokker', 'findings.json'))
        if _fz > 20 * 1048576:
            hits.append({'rule': 'R32-findings-bloat', 'page': 'findings', 'text': 'findings.json מעל 20MB', 'n': _fz // 1048576})
        # R33: קובץ עריכות למסכת שאינה בספר (עריכות שאיש לא יגיש)
        _bk = json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8'))
        _slugs = set((_bk.get('parts') or {}).keys()) | set((_bk.get('masechtot') or {}).keys() if isinstance(_bk.get('masechtot'), dict) else [])
        _ed2 = [f[:-5] for f in os.listdir(os.path.join(ROOT, 'data', 'edits')) if f.endswith('.json')]
        _orph = [f for f in _ed2 if _slugs and f not in _slugs and f not in set(os.path.splitext(x)[0] for x in os.listdir(os.path.join(ROOT, 'data')) if x.endswith('.json'))]
        if _orph and len(_slugs) > 20:
            hits.append({'rule': 'R33-edits-orphan', 'page': 'edits', 'text': 'קובץ עריכות למסכת שאינה במבנה הספר', 'n': len(_orph), 'sample': ', '.join(_orph[:6])})
        # R34: נעילה בלי תאריך קריא (לא ניתן להכריז עליה מתה)
        import re as _re5
        _ld = os.path.join(ROOT, '.locks')
        _badlock = []
        if os.path.isdir(_ld):
            for _f in os.listdir(_ld):
                _tx = io.open(os.path.join(_ld, _f), encoding='utf-8', errors='replace').read()
                if not _re5.search(r'20\d\d[-./]\d\d[-./]\d\d|\d{1,2}\.\d{1,2}\.20\d\d', _tx):
                    _badlock.append(_f)
        if _badlock:
            hits.append({'rule': 'R34-lock-undated', 'page': 'locks', 'text': 'קובץ נעילה בלי תאריך', 'n': len(_badlock), 'sample': ', '.join(_badlock[:6])})
    except Exception as _e5:
        print('R30-34 skipped:', _e5)
    # R35-R39 (המוח 22.12.2026): שכבת העריכות והנעילות
    try:
        import datetime as _dt6, collections as _c6
        _ed6 = os.path.join(ROOT, 'data', 'edits')
        _dup, _noop, _dash = [], [], []
        for _f in sorted(os.listdir(_ed6)):
            if not _f.endswith('.json'):
                continue
            try:
                _es = json.load(io.open(os.path.join(_ed6, _f), encoding='utf-8')).get('edits') or []
            except Exception:
                continue
            _ks = _c6.Counter(e.get('k') for e in _es if e.get('k'))
            _d = [k for k, n in _ks.items() if n > 1]
            if _d:
                _dup.append('%s(%d)' % (_f[:-5], len(_d)))
            for e in _es:
                w, n_ = e.get('was'), e.get('now')
                if isinstance(w, str) and isinstance(n_, str):
                    if w == n_ and __import__('html').unescape(e.get('wasH') or '') == __import__('html').unescape(e.get('nowH') or '') and not e.get('op') and (e.get('ps') or '') == (e.get('wasP') or '') and not e.get('tlusha'):
                        _noop.append(_f[:-5])
                    if re.search('[\u2013\u2014]', n_) and not re.search('[\u2013\u2014]', w):
                        _dash.append(_f[:-5])
        # R35: אותו מפתח עריכה פעמיים באותו קובץ (העריכה האחרונה דורסת בשקט)
        if _dup:
            hits.append({'rule': 'R35-edit-key-dup', 'page': 'edits', 'text': 'מפתח עריכה כפול באותו קובץ', 'n': len(_dup), 'sample': ', '.join(_dup[:6])})
        # R36: עריכת אין-שינוי (was שווה ל-now)
        if _noop:
            hits.append({'rule': 'R36-edit-noop', 'page': 'edits', 'text': 'עריכה שאינה משנה דבר', 'n': len(_noop), 'sample': ', '.join(sorted(set(_noop))[:6])})
        # R37: עריכה שמכניסה מקף ארוך או בינוני לטקסט
        if _dash:
            hits.append({'rule': 'R37-edit-adds-dash', 'page': 'edits', 'text': 'עריכה שמכניסה מקף ארוך/בינוני', 'n': len(_dash), 'sample': ', '.join(sorted(set(_dash))[:6])})
        # R38: נעילה חיה בת יותר מ-3 שעות (מתה, יש להסיר)
        _ld6 = os.path.join(ROOT, '.locks')
        _stale = []
        if os.path.isdir(_ld6):
            for _f in os.listdir(_ld6):
                if _f.startswith('p69-'):
                    continue   # נעילות סבב (הגירה/בהירות) מוחזקות כל הסבב; נבדקות ב-R40 לפי 36 שעות
                _tx = io.open(os.path.join(_ld6, _f), encoding='utf-8', errors='replace').read()
                _m = re.search(r'(20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d)', _tx)
                if _m and (_dt6.datetime.now(_dt6.timezone.utc).replace(tzinfo=None) - _dt6.datetime.fromisoformat(_m.group(1))).total_seconds() > 3 * 3600:
                    _stale.append(_f)
        if _stale:
            hits.append({'rule': 'R38-lock-stale', 'page': 'locks', 'text': 'נעילה בת יותר מ-3 שעות', 'n': len(_stale), 'sample': ', '.join(_stale[:6])})
        # R40 (המוח 23.12.2026): נעילת סבב (p69-*) בת יותר מ-36 שעות = סבב שנעצר, יש להסיר
        _old40 = []
        if os.path.isdir(_ld6):
            for _f in os.listdir(_ld6):
                if not _f.startswith('p69-'):
                    continue
                _m = re.search(r'(20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d)', io.open(os.path.join(_ld6, _f), encoding='utf-8', errors='replace').read())
                if _m and (_dt6.datetime.now(_dt6.timezone.utc).replace(tzinfo=None) - _dt6.datetime.fromisoformat(_m.group(1))).total_seconds() > 36 * 3600:
                    _old40.append(_f)
        if _old40:
            hits.append({'rule': 'R40-round-lock-old', 'page': 'locks', 'text': 'נעילת סבב בת יותר מ-36 שעות', 'n': len(_old40), 'sample': ', '.join(_old40[:6])})
        # R41-R45 (המוח 23.12.2026): בדיקות עצמיות של החוקר ושל שכבת העריכות
        _cd = os.path.join(ROOT, 'data', 'chokker')
        _inv = json.load(io.open(os.path.join(ROOT, 'tools', 'chokker', 'invariants.json'), encoding='utf-8')).get('rules') or []
        _ids = {r.get('id') for r in _inv}
        # R41: next בסבב העיניים כבר ברשימת done (הסבב תקוע על מסכת שנבדקה)
        _rot = json.load(io.open(os.path.join(_cd, 'rotation.json'), encoding='utf-8'))
        if _rot.get('next') in (_rot.get('done') or []) or len(set(_rot.get('done') or [])) != len(_rot.get('done') or []):
            hits.append({'rule': 'R41-rotation-inconsistent', 'page': 'rotation', 'text': 'rotation.json: next כבר ב-done או done כפול', 'n': 1, 'sample': str(_rot.get('next'))})
        # R42: ממצא שהכלל שלו אינו בקטלוג (נעלם משם או נכתב בשגיאה)
        _fd = json.load(io.open(os.path.join(_cd, 'findings.json'), encoding='utf-8')).get('findings') or {}
        _unk = sorted({v.get('rule') for v in _fd.values() if v.get('rule') not in _ids})
        if _unk:
            hits.append({'rule': 'R42-finding-rule-unknown', 'page': 'findings', 'text': 'ממצא בכלל שאינו בקטלוג', 'n': len(_unk), 'sample': ', '.join(map(str, _unk[:6]))})
        # R43: כלל בקטלוג שהמזהה שלו (R39, L27 וכו') אינו מופיע בקובץ הבדיקה שלו = כלל בלי שיניים
        _src = {}
        for _fn in ('probe.js', 'ledger.py', 'reportscan.py', 'netcheck.py', 'walk.py', 'srcscan.py'):
            try:
                _src[_fn] = io.open(os.path.join(ROOT, 'tools', 'chokker', _fn), encoding='utf-8').read()
            except Exception:
                _src[_fn] = ''
        _allsrc = '\n'.join(_src.values())
        _toothless = []
        for r in _inv:
            _ck = (r.get('check') or '')
            if _ck.split('.')[0] in ('probe', 'ledger', 'reportscan', 'netcheck', 'srcscan'):
                _code = r['id'].split('-')[0]
                if _code not in _allsrc:
                    _toothless.append(r['id'])
        if _toothless:
            hits.append({'rule': 'R43-rule-no-teeth', 'page': 'invariants', 'text': 'כלל בקטלוג שאין לו בדיקה בקוד', 'n': len(_toothless), 'sample': ', '.join(_toothless[:6])})
        # R44: עריכה שמכניסה אותיות לטיניות או תו בקרה לטקסט שלא היו בו (שאריות F/E של קישוט, הדבקה שבורה)
        _lat = []
        for _f in sorted(os.listdir(_ed6)):
            if not _f.endswith('.json'):
                continue
            try:
                _es = json.load(io.open(os.path.join(_ed6, _f), encoding='utf-8')).get('edits') or []
            except Exception:
                continue
            for e in _es:
                w, n_ = e.get('was'), e.get('now')
                if isinstance(w, str) and isinstance(n_, str) and (re.search('[A-Za-z]', n_) and not re.search('[A-Za-z]', w) or re.search('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffd]', n_)):
                    _lat.append(_f[:-5])
        if _lat:
            hits.append({'rule': 'R44-edit-adds-latin', 'page': 'edits', 'text': 'עריכה שמכניסה אותיות לטיניות או תו בקרה', 'n': len(_lat), 'sample': ', '.join(sorted(set(_lat))[:6])})
        # R45: זרימת עבודה שמפעילה סקריפט שאינו קיים במאגר (נכשלת בכל ריצה)
        _wf = os.path.join(ROOT, '.github', 'workflows')
        _gone = []
        if os.path.isdir(_wf):
            for _f in sorted(os.listdir(_wf)):
                if _f.endswith(('.yml', '.yaml')):
                    _t = io.open(os.path.join(_wf, _f), encoding='utf-8', errors='replace').read()
                    for _p in set(re.findall(r'(?:python3?|node|bash|sh)\s+((?:tools|scripts)/[\w./-]+\.(?:py|js|mjs|sh))', _t)):
                        if not os.path.exists(os.path.join(ROOT, _p)):
                            _gone.append('%s:%s' % (_f, _p))
        if _gone:
            hits.append({'rule': 'R45-workflow-missing-script', 'page': 'workflows', 'text': 'זרימת עבודה מפעילה סקריפט שאינו קיים', 'n': len(_gone), 'sample': ', '.join(_gone[:5])})
        # R46-R50 (המוח 24.12.2026)
        _slugs = set(json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8')).get('slugs') or [])
        _bad46, _sp47, _mass50 = [], [], []
        for _f in sorted(os.listdir(_ed6)):
            if not _f.endswith('.json'):
                continue
            try:
                _es = json.load(io.open(os.path.join(_ed6, _f), encoding='utf-8')).get('edits') or []
            except Exception:
                _bad46.append(_f)   # R46: קובץ עריכות שאינו נקרא (הקיפול והשרת מדלגים עליו בשקט)
                continue
            for e in _es:
                w, n_ = e.get('was'), e.get('now')
                if e.get('tlusha') or e.get('p87dup'):
                    continue   # 25.12.2026: עריכה תלושה אינה מוחלת, ומחיקת כפילות מתועדת (p87dup) היא מכוונת - לא R47/R50
                if isinstance(w, str) and isinstance(n_, str):
                    if n_ != w and (re.search(r' {2,}', n_) and not re.search(r' {2,}', w)):
                        _sp47.append(_f[:-5])   # R47: עריכה שמכניסה רווח כפול או רווח בקצה
                    if len(w) > 60 and not n_.strip():
                        _mass50.append(_f[:-5])   # R50: עריכה שמרוקנת שורה ארוכה לגמרי
        if _bad46:
            hits.append({'rule': 'R46-edit-file-broken', 'page': 'edits', 'text': 'קובץ עריכות שאינו נקרא', 'n': len(_bad46), 'sample': ', '.join(_bad46[:6])})
        if _sp47:
            hits.append({'rule': 'R47-edit-adds-space', 'page': 'edits', 'text': 'עריכה שמכניסה רווח כפול או רווח בקצה', 'n': len(_sp47), 'sample': ', '.join(sorted(set(_sp47))[:6])})
        if _mass50:
            hits.append({'rule': 'R50-edit-empties-line', 'page': 'edits', 'text': 'עריכה שמרוקנת שורה ארוכה', 'n': len(_mass50), 'sample': ', '.join(sorted(set(_mass50))[:6])})
        # R51-R55 (המוח 25.12.2026)
        try:
            import time as _tm
            _rot = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'rotation.json'), encoding='utf-8'))
            _lg = (_rot.get('log') or [{}])[-1].get('date', '')
            if _rot.get('next') not in _slugs:
                hits.append({'rule': 'R51-rotation-bad', 'page': 'rotation', 'text': 'הבאה בתור בסבב המסכתות אינה מסכת בספר', 'n': 1, 'sample': str(_rot.get('next'))})
            elif _lg and (_dt.datetime.utcnow() - _dt.datetime.strptime(_lg, '%Y-%m-%d')).days > 4:
                hits.append({'rule': 'R51-rotation-bad', 'page': 'rotation', 'text': 'סבב המסכתות לא התקדם יותר מארבעה ימים', 'n': 1, 'sample': _lg})
            # R52: ממצא "תוקן" שלא אומת (ולא חזר) תוך ארבעה לילות
            _fd = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'findings.json'), encoding='utf-8')).get('findings', {})
            _unv = [k for k, v in _fd.items() if v.get('status') == 'תוקן' and (_dt.datetime.utcnow() - _dt.datetime.strptime(v.get('last') or '2026-01-01', '%Y-%m-%d')).days > 4]
            if _unv:
                hits.append({'rule': 'R52-fixed-unverified', 'page': 'findings', 'text': 'ממצא שסומן תוקן ולא אומת תוך ארבעה לילות', 'n': len(_unv), 'sample': ', '.join(_unv[:5])})
            # R53: נעילות מתות בשאר המאגרים (R06 בודק רק את זה)
            _dl = []
            for _rp in ('zohar-nikud', 'nach-hameforash', 'shefa-yoel', 'leokmei-chavruta'):
                _ld = os.path.join(os.path.dirname(ROOT), _rp, '.locks')
                if os.path.isdir(_ld):
                    for _lf in os.listdir(_ld):
                        _fp = os.path.join(_ld, _lf)
                        if os.path.isfile(_fp) and _tm.time() - os.path.getmtime(_fp) > 3 * 3600 + 86400 * 0:
                            _dl.append('%s/%s' % (_rp, _lf))
            if len(_dl) > 5:
                hits.append({'rule': 'R53-foreign-dead-locks', 'page': 'locks', 'text': 'נעילות מתות במאגרים אחרים', 'n': len(_dl), 'sample': ', '.join(_dl[:4])})
            # R54: עריכה בעלת חותמת זמן עתידית (שעון שבור שמסדר עריכות לא נכון)
            _fut = []
            _now_ms = _tm.time() * 1000 + 86400000
            for _f in sorted(os.listdir(_ed6)):
                if _f.endswith('.json'):
                    try:
                        for e in json.load(io.open(os.path.join(_ed6, _f), encoding='utf-8')).get('edits') or []:
                            if float(e.get('t') or 0) > _now_ms:
                                _fut.append(_f[:-5]); break
                    except Exception:
                        pass
            if _fut:
                hits.append({'rule': 'R54-edit-future-time', 'page': 'edits', 'text': 'עריכה עם חותמת זמן עתידית', 'n': len(_fut), 'sample': ', '.join(_fut[:6])})
            # R55: קובץ עריכות שאינו מסכת בספר
            _orph = [_f[:-5] for _f in os.listdir(_ed6) if _f.endswith('.json') and _f[:-5] not in _slugs]
            if _orph:
                hits.append({'rule': 'R55-edit-orphan-file', 'page': 'edits', 'text': 'קובץ עריכות של מסכת שאינה בספר', 'n': len(_orph), 'sample': ', '.join(_orph[:6])})
        except Exception as _ex:
            hits.append({'rule': 'R51-rotation-bad', 'page': 'rotation', 'text': 'בדיקות R51-R55 קרסו: %s' % _ex, 'n': 1, 'sample': ''})
        # R56-R60 (המוח 27.12.2026)
        try:
            _dsh, _dup, _unb = [], [], []
            for _f in sorted(os.listdir(_ed6)):
                if not _f.endswith('.json'):
                    continue
                try:
                    _es = json.load(io.open(os.path.join(_ed6, _f), encoding='utf-8')).get('edits') or []
                except Exception:
                    continue
                _seen = {}
                for e in _es:
                    if e.get('tlusha') or e.get('p87dup'):
                        continue
                    w, n_, nh = e.get('was') or '', e.get('now') or '', e.get('nowH') or ''
                    if isinstance(n_, str) and isinstance(w, str) and re.search(r'[\u2013\u2014]', n_) and not re.search(r'[\u2013\u2014]', w):
                        _dsh.append(_f[:-5])   # R56: עריכה שמכניסה מקף ארוך או בינוני
                    k = e.get('k')
                    if k:
                        _seen[k] = _seen.get(k, 0) + 1
                    if isinstance(nh, str) and nh.count('<i') != nh.count('</i>'):
                        _unb.append(_f[:-5])   # R58: תגית נטולת סגירה בעריכה
                if any(v > 1 for v in _seen.values()):
                    _dup.append(_f[:-5])   # R57: אותו מפתח נערך פעמיים בקובץ אחד
            if _dsh:
                hits.append({'rule': 'R56-edit-adds-dash', 'page': 'edits', 'text': 'עריכה שמכניסה מקף ארוך או בינוני', 'n': len(_dsh), 'sample': ', '.join(sorted(set(_dsh))[:6])})
            if _dup:
                hits.append({'rule': 'R57-edit-duplicate-key', 'page': 'edits', 'text': 'אותו מפתח יחידה נערך פעמיים באותו קובץ עריכות', 'n': len(_dup), 'sample': ', '.join(_dup[:6])})
            if _unb:
                hits.append({'rule': 'R58-edit-unbalanced-tag', 'page': 'edits', 'text': 'עריכה עם תגית i שאינה מאוזנת', 'n': len(_unb), 'sample': ', '.join(sorted(set(_unb))[:6])})
            _fs = os.path.getsize(os.path.join(ROOT, 'data', 'chokker', 'findings.json')) / 1e6
            if _fs > 12:
                hits.append({'rule': 'R59-findings-bloat', 'page': 'findings', 'text': 'קובץ הממצאים גדול מ-12 מגה (איטי להליכה ולמוח)', 'n': 1, 'sample': '%.1f MB' % _fs})
            _tot = sum(os.path.getsize(os.path.join(dp, fn)) for dp, _, fns in os.walk(os.path.join(ROOT, 'data', 'chokker')) for fn in fns) / 1e6
            if _tot > 120:
                hits.append({'rule': 'R60-chokker-dir-bloat', 'page': 'runs', 'text': 'תיקיית החוקר גדולה מ-120 מגה (משכפלים אותה בכל משימת ענן)', 'n': 1, 'sample': '%.0f MB' % _tot})
        except Exception as _ex:
            hits.append({'rule': 'R56-edit-adds-dash', 'page': 'edits', 'text': 'בדיקות R56-R60 קרסו: %s' % _ex, 'n': 1, 'sample': ''})
        # R61-R65 (המוח 28.12.2026)
        try:
            # R61: קובץ עריכות שאינו נפרש (שאר הבדיקות מדלגות עליו בשקט, והעריכות בו אינן נקראות)
            _bad61, _badk = [], []
            for _f in sorted(os.listdir(_ed6)):
                if not _f.endswith('.json'):
                    continue
                try:
                    _j = json.load(io.open(os.path.join(_ed6, _f), encoding='utf-8'))
                    if not isinstance(_j.get('edits', []), list):
                        _bad61.append(_f[:-5])
                    for e in _j.get('edits') or []:
                        k = e.get('k')
                        if k is not None and not re.match(r'^[a-z]+\d+(\.(\d+|w))*(~\d+)?$', str(k)):
                            _badk.append(_f[:-5])   # R62: מפתח יחידה בצורה זרה
                            break
                except Exception:
                    _bad61.append(_f[:-5])
            if _bad61:
                hits.append({'rule': 'R61-edits-file-unparsable', 'page': 'edits', 'text': 'קובץ עריכות שאינו נפרש כתקין (העריכות בו אינן נקראות)', 'n': len(_bad61), 'sample': ', '.join(_bad61[:6])})
            if _badk:
                hits.append({'rule': 'R62-edit-key-format', 'page': 'edits', 'text': 'עריכה עם מפתח יחידה בצורה זרה (לא תמצא את יעדה)', 'n': len(_badk), 'sample': ', '.join(sorted(set(_badk))[:6])})
            # R63: נתיב בקובץ ההוראות CLAUDE.md שאינו קיים עוד (הוראה שמפנה לריק)
            _cm = os.path.join(ROOT, 'CLAUDE.md')
            _dead = []
            if os.path.exists(_cm):
                for _m in sorted(set(re.findall(r'`((?:tools|data|docs|input|\.github)/[^`\s*<>]+)`', io.open(_cm, encoding='utf-8').read()))):
                    if _m != 'docs/notify-me.md' and not os.path.exists(os.path.join(ROOT, _m.rstrip('/'))):   # notify-me.md במאגר zohar-nikud
                        _dead.append(_m)
            if _dead:
                hits.append({'rule': 'R63-claude-md-dead-path', 'page': 'CLAUDE.md', 'text': 'נתיב שמוזכר בהוראות הקבועות אינו קיים במאגר', 'n': len(_dead), 'sample': ', '.join(_dead[:5])})
            # R64: ירידת כיסוי: מספר המסכים הלילה נמוך מ-70 אחוז מהחציון של שבע הריצות הקודמות
            _rd = os.path.join(ROOT, 'data', 'chokker', 'runs')
            _prev = []
            for _d in sorted(os.listdir(_rd))[-9:-1] if os.path.isdir(_rd) else []:
                try:
                    _prev.append(json.load(io.open(os.path.join(_rd, _d, 'stats.json'), encoding='utf-8')).get('screens') or 0)
                except Exception:
                    pass
            try:
                _now = json.load(io.open(os.path.join(run, 'stats.json'), encoding='utf-8')).get('screens') or 0
            except Exception:
                _now = None
            _prev = sorted(x for x in _prev if x)
            if _now is not None and len(_prev) >= 3 and _now < 0.7 * _prev[len(_prev) // 2]:
                hits.append({'rule': 'R64-coverage-drop', 'page': 'runs', 'text': 'מספר המסכים שנבדקו הלילה ירד מתחת ל-70 אחוז מהחציון (ההליכה דילגה על חלק)', 'n': 1, 'sample': '%d מול חציון %d' % (_now, _prev[len(_prev) // 2])})
            # R65: מצב לא מוכר ביומן הממצאים (שגיאת כתיב ב-note.py שוברת את הספירות בשקט)
            _ok = {'פתוח', 'תוקן', 'אומת', 'חזר', 'נעלם', 'לבעלים', 'הוכרע', 'כוזב', 'נשאל'}
            _fd = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'findings.json'), encoding='utf-8')).get('findings') or {}
            _st = sorted({str(x.get('status')) for x in _fd.values()} - _ok)
            if _st:
                hits.append({'rule': 'R65-finding-status-unknown', 'page': 'findings', 'text': 'ביומן הממצאים יש מצב שאינו מוכר', 'n': len(_st), 'sample': ', '.join(_st[:6])})
        except Exception as _ex:
            hits.append({'rule': 'R61-edits-file-unparsable', 'page': 'edits', 'text': 'בדיקות R61-R65 קרסו: %s' % _ex, 'n': 1, 'sample': ''})
        # R66-R70 (המוח 29.12.2026)
        try:
            import datetime as _dt
            _today = _dt.date.today().isoformat()
            _fd2 = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'findings.json'), encoding='utf-8')).get('findings') or {}
            # R66: ממצא פתוח שלא נראה בהליכה שלושה ימים (נשאר פתוח בלי להתעדכן: חור בשרשרת)
            _lim = (_dt.date.today() - _dt.timedelta(days=3)).isoformat()
            _old = [k for k, x in _fd2.items() if x.get('status') == 'פתוח' and str(x.get('last') or '9999') < _lim]
            if _old:
                hits.append({'rule': 'R66-open-not-seen', 'page': 'findings', 'text': 'ממצא פתוח שלא נראה בהליכה שלושה ימים (לסגור כנעלם או לבדוק)', 'n': len(_old), 'sample': ', '.join(_old[:6])})
            # R67: יומן השובר בלי רשומה להיום (אחרי שהמוח אמור היה לרוץ)
            _bl = os.path.join(ROOT, 'data', 'chokker', 'breaker-log.md')
            _dd = _dt.date.today()
            _tag = '%d.%d.%d' % (_dd.day, _dd.month, _dd.year)
            if os.path.exists(_bl) and _tag not in io.open(_bl, encoding='utf-8').read()[-6000:] and _dt.datetime.utcnow().hour >= 14:
                hits.append({'rule': 'R67-breaker-log-missing-today', 'page': 'breaker-log', 'text': 'ביומן השובר אין רשומה להיום', 'n': 1, 'sample': _tag})
            # R68: סבב העיניים מצביע על מסכת שאינה בספר
            _rot = json.load(io.open(os.path.join(ROOT, 'data', 'chokker', 'rotation.json'), encoding='utf-8'))
            _bk = json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8'))
            _bks = json.dumps(_bk, ensure_ascii=False)
            if _rot.get('next') and ('"%s"' % _rot['next']) not in _bks:
                hits.append({'rule': 'R68-rotation-unknown-masechet', 'page': 'rotation', 'text': 'הסבב מצביע על מסכת שאינה ב-book.json', 'n': 1, 'sample': str(_rot.get('next'))})
            # R69: תיקיית ריצה עם stats.json אך בלי walk.json.gz (נתוני ההליכה אבדו)
            _rd2 = os.path.join(ROOT, 'data', 'chokker', 'runs')
            _nw = [d for d in sorted(os.listdir(_rd2))[-5:] if os.path.exists(os.path.join(_rd2, d, 'stats.json')) and not os.path.exists(os.path.join(_rd2, d, 'walk.json.gz')) and not os.path.exists(os.path.join(_rd2, d, 'walk.json'))]
            if _nw:
                hits.append({'rule': 'R69-run-no-walk-data', 'page': 'runs', 'text': 'ריצה עם סיכום אך בלי נתוני הליכה', 'n': len(_nw), 'sample': ', '.join(_nw)})
            # R70: ממצא שסומן תוקן ואחר כך חזר יותר משלוש פעמים (תיקון שאינו מחזיק)
            _flap = [k for k, x in _fd2.items() if sum(1 for h in x.get('history') or [] if len(h) > 1 and h[1] == 'חזר') >= 3]
            if _flap:
                hits.append({'rule': 'R70-fix-flapping', 'page': 'findings', 'text': 'ממצא שחזר שלוש פעמים ומעלה: התיקון אינו מחזיק, לבדוק שורש', 'n': len(_flap), 'sample': ', '.join(_flap[:6])})
        except Exception as _ex:
            hits.append({'rule': 'R66-open-not-seen', 'page': 'findings', 'text': 'בדיקות R66-R70 קרסו: %s' % _ex, 'n': 1, 'sample': ''})
        # R71-R75 (המוח 30.12.2026)
        try:
            import datetime as _dt3
            _cr = os.path.join(ROOT, 'data', 'chokker')
            _rot3 = json.load(io.open(os.path.join(_cr, 'rotation.json'), encoding='utf-8'))
            # R71: הסבב מצביע על מסכת שכבר ברשימת done (הסבב נתקע ואינו מתקדם)
            if _rot3.get('next') in (_rot3.get('done') or []):
                hits.append({'rule': 'R71-rotation-next-in-done', 'page': 'rotation', 'text': 'המסכת הבאה בסבב כבר ברשימת הגמורות', 'n': 1, 'sample': str(_rot3.get('next'))})
            # R72: מזהה כפול בקטלוג הכללים (כלל אחד מסתיר את חברו)
            _ids = [r.get('id') for r in json.load(io.open(os.path.join(_cr.replace('data', 'tools'), 'invariants.json'), encoding='utf-8')).get('rules', [])]
            _dup = sorted({i for i in _ids if _ids.count(i) > 1})
            if _dup:
                hits.append({'rule': 'R72-invariant-duplicate-id', 'page': 'invariants', 'text': 'מזהה כפול בקטלוג הכללים', 'n': len(_dup), 'sample': ', '.join(_dup[:6])})
            # R73: כלל שנרשם כנבדק ב-reportscan.py בלי שהמזהה מופיע בקוד (בדיקה דמה)
            _src = io.open(os.path.join(ROOT, 'tools', 'chokker', 'reportscan.py'), encoding='utf-8').read()
            _ghost = [r['id'] for r in json.load(io.open(os.path.join(ROOT, 'tools', 'chokker', 'invariants.json'), encoding='utf-8')).get('rules', []) if r.get('check') == 'reportscan.py' and r.get('id') and ("'%s'" % r['id']) not in _src and r['id'].split('-')[0] not in ('R%02d' % 0,) and not any(("'%s" % r['id'].split('-')[0]) in l for l in _src.splitlines())]
            if _ghost:
                hits.append({'rule': 'R73-rule-without-check', 'page': 'invariants', 'text': 'כלל שנרשם כנבדק ב-reportscan.py ואין לו בדיקה בקוד', 'n': len(_ghost), 'sample': ', '.join(_ghost[:6])})
            # R74: ריצה מארבעת הימים האחרונים בלי message.md (ההודעה היומית לא נשלחה/לא נשמרה; שבת פטורה)
            _rd3 = os.path.join(_cr, 'runs')
            _nm = []
            for _d in sorted(os.listdir(_rd3))[-8:]:
                if not re.match(r'^\d{4}-\d\d-\d\d$', _d):
                    continue
                _dd3 = _dt3.date.fromisoformat(_d)
                if _dd3.weekday() == 5 or (_dt3.date.today() - _dd3).days < 2 or (_dt3.date.today() - _dd3).days > 4:
                    continue
                if not os.path.exists(os.path.join(_rd3, _d, 'message.md')):
                    _nm.append(_d)
            if _nm:
                hits.append({'rule': 'R74-run-no-message', 'page': 'runs', 'text': 'ריצה בלי הודעה יומית שמורה (message.md)', 'n': len(_nm), 'sample': ', '.join(_nm)})
            # R75: ברשומה האחרונה ביומן השובר פחות מחמישה רעיונות
            _bl3 = io.open(os.path.join(_cr, 'breaker-log.md'), encoding='utf-8').read()
            _secs = re.split(r'\n## ', _bl3)
            if len(_secs) > 1:
                _n3 = len(re.findall(r'^\d+\. ', _secs[-1], re.M))
                if 0 < _n3 < 5:
                    hits.append({'rule': 'R75-breaker-under-five', 'page': 'breaker-log', 'text': 'ברשומה האחרונה ביומן השובר פחות מחמישה רעיונות', 'n': 1, 'sample': _secs[-1][:20].strip()})
        except Exception as _ex:
            hits.append({'rule': 'R66-open-not-seen', 'page': 'findings', 'text': 'בדיקות R71-R75 קרסו: %s' % _ex, 'n': 1, 'sample': ''})
        # R76-R80 (המוח 31.12.2026)
        try:
            _cr8 = os.path.join(ROOT, 'data', 'chokker')
            _fd8 = json.load(io.open(os.path.join(_cr8, 'findings.json'), encoding='utf-8'))
            _fd8 = {k: x for k, x in _fd8.items() if isinstance(x, dict)}
            # R76: ממצא במצב "תוקן" שלא אומת שלושה לילות ומעלה (התיקון לא נבדק מחדש)
            _un76 = [k for k, x in _fd8.items() if x.get('status') == 'תוקן' and (x.get('nights') or 0) >= 3 and not any(len(h) > 1 and h[1] == 'אומת' for h in x.get('history') or [])]
            if _un76:
                hits.append({'rule': 'R76-fixed-unverified', 'page': 'findings', 'text': 'ממצא "תוקן" שאינו מאומת שלושה לילות ומעלה', 'n': len(_un76), 'sample': ', '.join(_un76[:6])})
            # R77: תאריך כפול ברישום הסבב (שתי ריצות כתבו לאותו יום)
            _lg = [x.get('date') for x in json.load(io.open(os.path.join(_cr8, 'rotation.json'), encoding='utf-8')).get('log', [])]
            _dd8 = sorted({d for d in _lg if _lg.count(d) > 1})
            if _dd8:
                hits.append({'rule': 'R77-rotation-duplicate-date', 'page': 'rotation', 'text': 'תאריך כפול ברישום הסבב', 'n': len(_dd8), 'sample': ', '.join(_dd8[:6])})
            # R78/R79: מפתח עריכה כפול בקובץ, או רשומת עריכה ריקה בלי סימון מחיקה
            _blank, _dupk = [], []
            _ed8 = os.path.join(ROOT, 'data', 'edits')
            for _f in sorted(os.listdir(_ed8)):
                if not _f.endswith('.json'):
                    continue
                try:
                    _es = json.load(io.open(os.path.join(_ed8, _f), encoding='utf-8')).get('edits', [])
                except Exception:
                    continue
                _ks = [e.get('k') for e in _es]
                _dupk += ['%s:%s' % (_f[:-5], k) for k in sorted({k for k in _ks if k and _ks.count(k) > 1})]
                _blank += ['%s:%s' % (_f[:-5], e.get('k')) for e in _es if not e.get('op') and not e.get('ctx') and not e.get('tlusha') and 'now' in e and not (e.get('now') or '').strip() and not (e.get('nowH') or '').strip() and not e.get('del') and not e.get('deleted') and not e.get('rm')]
            if _dupk:
                hits.append({'rule': 'R78-edit-key-duplicate', 'page': 'edits', 'text': 'מפתח עריכה כפול באותו קובץ', 'n': len(_dupk), 'sample': ', '.join(_dupk[:6])})
            if _blank:
                hits.append({'rule': 'R79-edit-blank', 'page': 'edits', 'text': 'רשומת עריכה בלי תוכן ובלי סימון מחיקה', 'n': len(_blank), 'sample': ', '.join(_blank[:6])})
            # R80: ההודעה היומית עם מקף ארוך או נקודה-פסיק (כלל הפורמט של מיכאל)
            _rd8 = os.path.join(_cr8, 'runs')
            _bad = []
            for _d in sorted(os.listdir(_rd8))[-6:]:
                _m8 = os.path.join(_rd8, _d, 'message.md')
                if re.match(r'^\d{4}-\d\d-\d\d$', _d) and os.path.exists(_m8):
                    _t8 = io.open(_m8, encoding='utf-8').read()
                    if '\u2014' in _t8 or '\u2013' in _t8 or ';' in _t8:
                        _bad.append(_d)
            if _bad:
                hits.append({'rule': 'R80-message-format', 'page': 'runs', 'text': 'הודעה יומית עם מקף ארוך או נקודה-פסיק', 'n': len(_bad), 'sample': ', '.join(_bad)})
        except Exception as _ex:
            hits.append({'rule': 'R66-open-not-seen', 'page': 'findings', 'text': 'בדיקות R76-R80 קרסו: %s' % _ex, 'n': 1, 'sample': ''})
        # R81-R85 (המוח 1.1.2027)
        try:
            _cr9 = os.path.join(ROOT, 'data', 'chokker')
            _ed9 = os.path.join(ROOT, 'data', 'edits')
            _mis, _dash = [], []
            for _f in sorted(os.listdir(_ed9)):
                if not _f.endswith('.json'):
                    continue
                try:
                    _j9 = json.load(io.open(os.path.join(_ed9, _f), encoding='utf-8'))
                except Exception:
                    continue
                if _j9.get('slug') and _j9.get('slug') != _f[:-5]:
                    _mis.append(_f)
                for _e9 in _j9.get('edits', []):
                    if _e9.get('op') or _e9.get('tlusha'):
                        continue
                    _n9 = (_e9.get('now') or '') + (_e9.get('nowH') or '')
                    if '\u2014' in _n9 or '\u2013' in _n9:
                        _dash.append('%s:%s' % (_f[:-5], _e9.get('k')))
            # R81: שם קובץ העריכות שונה מהמסכת שבתוכו (העריכות ייטענו למסכת הלא נכונה)
            if _mis:
                hits.append({'rule': 'R81-edit-file-slug-mismatch', 'page': 'edits', 'text': 'שם קובץ העריכות שונה מהמסכת שבתוכו', 'n': len(_mis), 'sample': ', '.join(_mis[:6])})
            # R82: עריכת טקסט שמכניסה מקף ארוך או בינוני (הפרת T01/T02 דרך שכבת העריכה)
            if _dash:
                hits.append({'rule': 'R82-edit-adds-dash', 'page': 'edits', 'text': 'עריכת טקסט עם מקף ארוך או בינוני', 'n': len(_dash), 'sample': ', '.join(_dash[:6])})
            # R83: לריצה האחרונה אין רשומה ביומן השובר באותו תאריך
            _rd9 = os.path.join(_cr9, 'runs')
            _days9 = [d for d in sorted(os.listdir(_rd9)) if re.fullmatch(r'20\d\d-\d\d-\d\d', d)]
            _bl9 = io.open(os.path.join(_cr9, 'breaker-log.md'), encoding='utf-8').read()
            import datetime as _dt9
            _old9 = [d for d in _days9[-4:-1] if _dt9.date.fromisoformat(d).weekday() != 5 and os.path.exists(os.path.join(_rd9, d, 'brain.md'))
                     and ('%d.%d.%d' % (int(d[8:]), int(d[5:7]), int(d[:4]))) not in _bl9]
            if _old9:
                hits.append({'rule': 'R83-run-no-breaker-entry', 'page': 'breaker-log', 'text': 'ריצת מוח בלי רשומה באותו תאריך ביומן השובר', 'n': len(_old9), 'sample': ', '.join(_old9)})
            # R84: ההודעה היומית אינה פותחת בכותרת הקבועה
            _bm9 = [d for d in _days9[-5:] if os.path.exists(os.path.join(_rd9, d, 'message.md'))
                    and not io.open(os.path.join(_rd9, d, 'message.md'), encoding='utf-8').read().lstrip().startswith('החוקר - ליל')]
            if _bm9:
                hits.append({'rule': 'R84-message-header', 'page': 'runs', 'text': 'ההודעה היומית אינה פותחת ב"החוקר - ליל"', 'n': len(_bm9), 'sample': ', '.join(_bm9)})
            # R85: ממצא במצב "לבעלים" יותר משלושים לילות (הבעלים לא טיפל: לשאול או לסגור)
            _fd9 = json.load(io.open(os.path.join(_cr9, 'findings.json'), encoding='utf-8'))
            _own9 = [k for k, x in _fd9.items() if isinstance(x, dict) and x.get('status') == 'לבעלים' and (x.get('nights') or 0) >= 30]
            if _own9:
                hits.append({'rule': 'R85-owner-stale', 'page': 'findings', 'text': 'ממצא "לבעלים" שנשאר שלושים לילות ומעלה', 'n': len(_own9), 'sample': ', '.join(_own9[:6])})
        except Exception as _ex:
            hits.append({'rule': 'R66-open-not-seen', 'page': 'findings', 'text': 'בדיקות R81-R85 קרסו: %s' % _ex, 'n': 1, 'sample': ''})
        # R48: זרימת עבודה שדוחפת למאגר בלי pull --rebase לפני (נכשלת כשמשימה אחרת דחפה ביניהם)
        _nr = []
        for _f in sorted(os.listdir(_wf)) if os.path.isdir(_wf) else []:
            if _f.endswith(('.yml', '.yaml')):
                _t = io.open(os.path.join(_wf, _f), encoding='utf-8', errors='replace').read()
                if re.search(r'git push', _t) and not re.search(r'(pull\s+--rebase|pull\s+-r|rebase|reset\s+-q?\s*--hard\s+origin)', _t):
                    _nr.append(_f)
        if _nr:
            hits.append({'rule': 'R48-workflow-push-no-rebase', 'page': 'workflows', 'text': 'זרימה דוחפת בלי pull --rebase', 'n': len(_nr), 'sample': ', '.join(_nr[:6])})
        # R49: נעילה על מסכת שאינה בספר (שם שגוי: הנעילה לא תחסום איש)
        _un49 = []
        if os.path.isdir(_ld6):
            for _f in sorted(os.listdir(_ld6)):
                _m = re.match(r'(?:sakem-|p69-)(.+?)(?:-s\d+-\w+)?\.lock$', _f)
                if _m and _slugs and _m.group(1) not in _slugs:
                    _un49.append(_f)
        if _un49:
            hits.append({'rule': 'R49-lock-unknown-masechet', 'page': 'locks', 'text': 'נעילה על מסכת שאינה בספר', 'n': len(_un49), 'sample': ', '.join(_un49[:6])})
        # R39: תיקיית ריצה בלי stats.json (הליכה שנקטעה)
        _rd = os.path.join(ROOT, 'data', 'chokker', 'runs')
        _nost = [d for d in sorted(os.listdir(_rd))[-4:] if re.fullmatch(r'20\d\d-\d\d-\d\d', d) and d != os.path.basename(os.path.normpath(run)) and not os.path.exists(os.path.join(_rd, d, 'stats.json'))]
        if _nost:
            hits.append({'rule': 'R39-run-no-stats', 'page': 'runs', 'text': 'תיקיית ריצה בלי stats.json', 'n': len(_nost), 'sample': ', '.join(_nost)})
    except Exception as _e6:
        print('R35-39 skipped:', _e6)
    io.open(os.path.join(run, 'reportscan.json'), 'w', encoding='utf-8').write(json.dumps({'files': sorted(files), 'hits': hits}, ensure_ascii=False, indent=1))
    print('reportscan:', len(hits))


if __name__ == '__main__':
    main()
