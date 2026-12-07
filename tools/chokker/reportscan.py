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
    io.open(os.path.join(run, 'reportscan.json'), 'w', encoding='utf-8').write(json.dumps({'files': sorted(files), 'hits': hits}, ensure_ascii=False, indent=1))
    print('reportscan:', len(hits))


if __name__ == '__main__':
    main()
