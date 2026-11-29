# -*- coding: utf-8 -*-
"""add.py - מוסיף ממצאים לסקירה בלי להחליף את הפרק (פרומפט 104, 29.11.2026).

push.py מחליף פרק שלם; כאן הממצאים מצטרפים למה שכבר בשרת (לפי מזהה, בלי כפילות), וההכרעות אינן נגעות.
הקלט: data/bakara/add/<שם>.json = {slug, perek, catalog?: [...], findings: [...]}. אחרי העלאה מוצלחת הקובץ עובר
ל-data/bakara/add/done/. גיבוי של מסמך המסכת כפי שהיה בשרת - ב-data/bakara/add/backup/.
שיחה בענן בלי מפתח: לכתוב את הקובץ ולדחוף. הפעולה bakara-add.yml מריצה את הכלי עם המפתח.

    LG_ADMIN_KEY=... python tools/bakara/add.py [--dry]
"""
import glob, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _api

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AD = os.path.join(ROOT, 'data', 'bakara', 'add')


def main():
    dry = '--dry' in sys.argv
    files = sorted(glob.glob(os.path.join(AD, '*.json')))
    if not files:
        print('אין קבצים להוספה')
        return
    os.makedirs(os.path.join(AD, 'done'), exist_ok=True)
    os.makedirs(os.path.join(AD, 'backup'), exist_ok=True)
    for fp in files:
        q = json.load(open(fp, encoding='utf-8'))
        slug, perek = q['slug'], str(int(q['perek']))
        doc = _api.call('/bakara/data?slug=' + slug).get('doc') or {}
        json.dump(doc, open(os.path.join(AD, 'backup', '%s-%s.json' % (slug, time.strftime('%Y%m%d-%H%M%S'))), 'w', encoding='utf-8'), ensure_ascii=False)
        ch = (doc.get('perakim') or {}).get(perek)
        if not ch:
            ch = {'perek': int(perek), 'catalog': [], 'findings': []}
            print('פרק חדש בשרת:', slug, perek)
        have = {f.get('id') for f in ch.get('findings') or []}
        new = [f for f in q.get('findings') or [] if f.get('id') not in have]
        cat = ch.setdefault('catalog', [])
        for c in q.get('catalog') or []:
            if not any(x and x[0] == c[0] for x in cat):
                cat.append(c)
        ch.setdefault('findings', []).extend(new)
        print('%s פרק %s: %d ממצאים חדשים (היו %d)' % (slug, perek, len(new), len(have)))
        if dry or not new:
            continue
        r = _api.call('/bakara/data', 'PUT', {'slug': slug, 'perek': int(perek), 'data': ch})
        if not r.get('n') or r.get('n') < len(have) + len(new):
            raise SystemExit('עצירה: השרת אישר %s ממצאים, צפוי %d' % (r.get('n'), len(have) + len(new)))
        shutil.move(fp, os.path.join(AD, 'done', os.path.basename(fp)))
        print('הועלה:', os.path.basename(fp), '- בשרת', r.get('n'))
        time.sleep(1.3)


if __name__ == '__main__':
    main()
