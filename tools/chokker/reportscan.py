# -*- coding: utf-8 -*-
"""החוקר - דוחות הבודקים שמתריעים ואיש אינו מטפל בהם (השובר, 7.12.2026). בלי דפדפן.

בתיקייה data/fold יושבים דוחות של בודקים קיימים (עוגני תוס', משניות, שורות כפולות, דובר). כל דוח ש"ודאי" בו אינו אפס
הוא תקלה שהמערכת כבר יודעת בוודאות ואיש לא סגר. כאן ממצא אחד לכל מסכת ולכל סוג (בלי מספרים בטקסט, כדי שהמפתח יישאר יציב;
המספר והדוגמה בראיה).  R01 = ודאי בדוח בודק.

  python tools/chokker/reportscan.py <תיקיית הסבב>   -> <תיקיית הסבב>/reportscan.json
"""
import os, sys, io, json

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
    # R03: עריכות תלושות (data/fold/tlushot) שאיש לא סימן "handled" - עריכת מנהל שלא נראית בדף ונרשמה לעיון (השובר, 8.12.2026: 1,360 כאלה, בעיקר בבבא קמא, שבת וסוכה)
    try:
        import glob as _g
        tot_, per_ = 0, {}
        for f_ in _g.glob(os.path.join(FOLD, 'tlushot', '*.json')):
            n_ = sum(1 for e in (json.load(io.open(f_, encoding='utf-8')).get('edits') or []) if not e.get('handled'))
            if n_:
                per_[os.path.basename(f_)[:-5]] = n_; tot_ += n_
        if tot_:
            top_ = sorted(per_.items(), key=lambda x: -x[1])[:5]
            hits.append({'rule': 'R03-tlushot-unhandled', 'page': '*', 'text': 'עריכות תלושות שלא טופלו (data/fold/tlushot, בלי handled): לבדוק אם אחת מהן עריכת מנהל שאבדה',
                         'n': tot_, 'sample': ', '.join('%s %d' % kv for kv in top_)})
    except Exception:
        pass
    # E05: זרימת עבודה (GitHub Actions) שהריצה האחרונה שלה נכשלה ב-48 השעות האחרונות (השובר, 8.12.2026).
    # fold.yml נכשל ב-5 וב-6.12 ואיש לא ראה; הבדיקה דורשת gh או GH_TOKEN, ובלעדיהם מדלגת בשקט (לא ממצא).
    try:
        import subprocess, datetime as _dt
        repo = os.environ.get('GITHUB_REPOSITORY') or 'michaelflegg/leokmei-girsa'
        raw = subprocess.run(['gh', 'api', 'repos/%s/actions/runs?per_page=100' % repo, '--jq',
                              '[.workflow_runs[]|{n:.name,c:.conclusion,t:.created_at,s:.status}]'],
                             capture_output=True, text=True, timeout=60).stdout
        runs_ = json.loads(raw) if raw.strip() else []
        last = {}
        for r_ in runs_:                       # מהחדש לישן: הראשונה לכל שם היא האחרונה
            if r_['s'] == 'completed' and r_['n'] not in last:
                last[r_['n']] = r_
        cut = (_dt.datetime.utcnow() - _dt.timedelta(hours=48)).isoformat()
        for n_, r_ in sorted(last.items()):
            if r_['c'] == 'failure' and r_['t'] >= cut:
                hits.append({'rule': 'E05-workflow-failing', 'page': 'זרימה: ' + n_, 'text': 'הריצה האחרונה של זרימת העבודה "%s" נכשלה (%s) - לבדוק מדוע' % (n_, r_['t'][:16])})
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
    io.open(os.path.join(run, 'reportscan.json'), 'w', encoding='utf-8').write(json.dumps({'files': sorted(files), 'hits': hits}, ensure_ascii=False, indent=1))
    print('reportscan:', len(hits))


if __name__ == '__main__':
    main()
