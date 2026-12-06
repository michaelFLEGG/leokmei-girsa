# -*- coding: utf-8 -*-
"""mech_audit.py - פרומפט 113 (6.12.2026): ספירה לכל מסכת של מה שהשכבה המכנית אמורה לאפס, בספר החי (הספר + השכבה).

לכל מסכת: (1) טווחי "[...]" בלי הסבר (mech_rules.brk_html), וסוגרים שלא נסגרו בשורה; (2) עיטורים צמודים לכותרת
(הכלל הוודאי של p106: ליד כותרת נושא / ד"ה / תיבת משנה / פתח או סוף פרק); (3) זוגות ד"ה וכותרת - ד"ה ואחריו כותרת
(מאוחדים בתצוגה), וכותרת ואחריה ד"ה (סדר הפוך, אינם מאוחדים). "אחרי" מחושב בהחלה ניסיונית של השכבה המעודכנת
(data/edits/<מסכת>.json) על אותם דפים, באותו קוד כמו הבנייה. ומן ההצעות שבתור הסקירה: data/sakem/audit/p113-out.json.

    python tools/mech_audit.py --cache <תיקיית מטמון> [--before <קובץ json קודם>] [--md docs/פרומפט-113/לפני-ואחרי.md]
"""
import argparse, io, json, os, sys, copy, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)


def count(pages):
    import mech_rules as M, p106_rules as P
    c = {'brk': 0, 'brk_open': 0, 'hatz': 0, 'hatz_head': 0, 'dh_nose': 0, 'nose_dh': 0}
    for p in pages:
        for u in p['units']:
            if u.get('k') in ('u', 'm'):
                for l in u.get('l') or []:
                    if len(l) > 1 and '[' in (l[1] or ''):
                        _, n, o, _ = M.brk_html(l[1])
                        c['brk'] += n
                        c['brk_open'] += o
    flat = [(p, u) for p in pages for u in p['units']]
    for i, (p, u) in enumerate(flat):
        if u['k'] == 'hatz':
            c['hatz'] += 1
            prv = flat[i - 1][1] if i > 0 else None
            nxt = flat[i + 1][1] if i + 1 < len(flat) else None
            if (prv and prv['k'] in P.HEADS) or (nxt and nxt['k'] in P.HEADS):
                c['hatz_head'] += 1
        if i + 1 < len(flat):
            nk = flat[i + 1][1]['k']
            if u['k'] == 'dh' and nk == 'nose':
                c['dh_nose'] += 1
            if u['k'] == 'nose' and nk == 'dh':
                c['nose_dh'] += 1
    return c


def main():
    import mech_rules as M, p106_rules as P
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', required=True)
    ap.add_argument('--only', default='')
    ap.add_argument('--json', default=os.path.join(ROOT, 'data', 'fold', 'p113', 'audit.json'))
    ap.add_argument('--md', default=os.path.join(ROOT, 'docs', 'פרומפט-113', 'לפני-ואחרי.md'))
    a = ap.parse_args()
    book = json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8'))
    slugs = [s for s in book['slugs'] if not a.only or s in a.only.split(',')]
    res = {}
    for slug in slugs:
        pages = M.load_pages(slug, a.cache)
        before = count(pages)
        lp = os.path.join(ROOT, 'data', 'edits', slug + '.json')
        mine = []
        if os.path.exists(lp):
            mine = [e for e in json.load(io.open(lp, encoding='utf-8')).get('edits') or [] if e.get('p113') or e.get('p106')]
        after = before
        if mine:
            # רק מה שעוד לא נמצא בדפים (המטמון נבנה לפני הכתיבה): ההחלה מדלגת על מה שכבר נקלט
            st, qa, pg = P.try_apply(slug, copy.deepcopy(pages), mine)
            after = count(pg)
        res[slug] = {'before': before, 'after': after}
        print(slug, json.dumps(res[slug], ensure_ascii=False))
    os.makedirs(os.path.dirname(a.json), exist_ok=True)
    io.open(a.json, 'w', encoding='utf-8', newline='\n').write(json.dumps(
        {'when': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'masechtot': res}, ensure_ascii=False, indent=1) + '\n')
    # הטבלה
    out = io.StringIO()
    out.write('# פרומפט 113 - השכבה המכנית: לפני ואחרי (%s)\n\n' % datetime.date.today().strftime('%d.%m.%Y'))
    out.write('הספר החי (הספר והשכבה). "לפני" - לפני כתיבת עריכות 113, "אחרי" - בהחלה ניסיונית של השכבה המעודכנת, באותו קוד כמו הבנייה.\n')
    out.write('סוגריים: טווחי [...] בלי הסבר. פתוחים: סוגר שלא נסגר בשורה (לא נוגעים, לעיון). עיטור ליד כותרת: הכלל הוודאי של p106. ')
    out.write('כותרת ואחריה ד"ה: סדר הפוך, אינו מאוחד בתצוגה (בספר אין פעולת החלפה בשכבה - נרשם בלבד).\n\n')
    out.write('| מסכת | סוגריים לפני | סוגריים אחרי | פתוחים | עיטור ליד כותרת לפני | אחרי | ד"ה ואחריו כותרת | כותרת ואחריה ד"ה |\n|---|---|---|---|---|---|---|---|\n')
    T = {'b': 0, 'a': 0, 'o': 0, 'hb': 0, 'ha': 0, 'dn': 0, 'nd': 0}
    for s, r in res.items():
        b, f = r['before'], r['after']
        out.write('| %s | %d | %d | %d | %d | %d | %d | %d |\n' % (s, b['brk'], f['brk'], f['brk_open'], b['hatz_head'], f['hatz_head'], f['dh_nose'], f['nose_dh']))
        T['b'] += b['brk']; T['a'] += f['brk']; T['o'] += f['brk_open']; T['hb'] += b['hatz_head']; T['ha'] += f['hatz_head']
        T['dn'] += f['dh_nose']; T['nd'] += f['nose_dh']
    out.write('| **סה"כ** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** |\n' % (T['b'], T['a'], T['o'], T['hb'], T['ha'], T['dn'], T['nd']))
    op = os.path.join(ROOT, 'data', 'sakem', 'audit', 'p113-out.json')
    if os.path.exists(op):
        o = json.load(io.open(op, encoding='utf-8'))
        out.write('\nהצעות סכם שבתור הסקירה (פריטים שלא הוכרעו): %s.\n' % json.dumps(o.get('tot'), ensure_ascii=False))
    if a.md:
        os.makedirs(os.path.dirname(a.md), exist_ok=True)
        io.open(a.md, 'w', encoding='utf-8', newline='\n').write(out.getvalue())
    print(out.getvalue())


if __name__ == '__main__':
    main()
