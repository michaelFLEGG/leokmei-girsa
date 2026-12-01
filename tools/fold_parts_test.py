"""פרומפט 110 (1.12.2026): בדיקה שמונעת חזרה של "מפתחות החלק השני זזים".

במסכת מכמה קבצים (סנהדרין) מספרי היחידות רציפים על פני הקבצים. כשהקיפול משנה את מספר הבלוקים בחלק הראשון,
כל יחידות החלק השני זזות בבנייה המאוחדת. fold_parts מעביר את העריכות שנשארות למספור החדש (part_starts, _shift_key).

הבדיקה, על הקבצים שבמאגר ובלי שרת:
א. הקובץ הזמני של כל חלק (extract_part) נותן בדיוק את הבלוקים של אותו חלק בבנייה המאוחדת, מן המספר part_starts.
ב. מוסיפים לחלק הראשון שתי פסקאות (כמו פיצול שורות בקיפול). תחילת החלק השני זזה ב-2, וכל יחידה של החלק השני
   נמצאת אחרי המעבר (_shift_key) על אותו נוסח בדיוק בבנייה המאוחדת החדשה.
ג. מפתח קפוא (_frozen) אינו מוקפא פעמיים.
הרצה: python tools/fold_parts_test.py [slug ...]  (ברירת מחדל: כל המסכתות מכמה קבצים שב-data/book.json)
"""
import os, sys, copy, shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fold as F
import cloud_word as C
from docx2json import convert


def check(slug, specs):
    m = C.masechet_of_slug(slug)
    errs = []
    if 'cut' in specs[0] or len(specs) < 2:
        return errs
    ddir = os.path.join(F.HERE, 'input', 'docx')
    whole = F.whole_blocks(slug, m, specs, {})
    st = F.part_starts(slug, m, specs, {})
    en = st[1:] + [len(whole)]
    # א
    for k, spec in enumerate(specs):
        path = os.path.join(ddir, spec['file'])
        plo, phi = F.part_ranges(path, spec)
        tmp = os.path.join(C.WORK, 'fpt-%s-%d.docx' % (slug, k))
        F.extract_part(path, plo, phi, tmp)
        loc = convert(tmp)
        if len(loc) != en[k] - st[k]:
            errs.append('%s חלק %d: %d בלוקים בקובץ הזמני, %d בבנייה המאוחדת' % (m, k + 1, len(loc), en[k] - st[k]))
            continue
        bad = [j for j, b in enumerate(loc) if (b['text'], b['style']) != (whole[st[k] + j]['text'], whole[st[k] + j]['style'])]
        if bad:
            errs.append('%s חלק %d: %d בלוקים אינם במקומם (הראשון %d)' % (m, k + 1, len(bad), bad[0]))
    # ב
    p0 = os.path.join(ddir, specs[0]['file'])
    plo, phi = F.part_ranges(p0, specs[0])
    d = F._read_doc(p0)
    ps = F._body_paras(d)
    j = next(i for i in range(plo + 5, phi) if ''.join(ps[i].itertext()).strip())
    for _ in range(2):
        ps[j].addnext(copy.deepcopy(ps[j]))
    mod = os.path.join(C.WORK, 'fpt-mod-' + slug + '.docx')
    F._write_doc(p0, mod, d)
    ovr = {specs[0]['file']: mod}
    nwhole = F.whole_blocks(slug, m, specs, ovr)
    nst = F.part_starts(slug, m, specs, ovr)
    if nst[1] != st[1] + 2:
        errs.append('%s: תחילת החלק השני %d -> %d (צפוי +2)' % (m, st[1], nst[1]))
    moved = 0
    for i in range(st[1], en[1]):
        nk = F._shift_key({'k': 'u%d.1' % i}, st[1], nst[1], st[1], en[1])
        n = int(nk[1:].split('.')[0])
        if (whole[i]['text'], whole[i]['style']) != (nwhole[n]['text'], nwhole[n]['style']):
            errs.append('%s: יחידה %d של החלק השני לא נמצאה במקומה החדש %d' % (m, i, n)); break
        moved += 1
    if F._shift_key({'k': 'u%d.1' % (st[1] - 1)}, st[1], nst[1], st[1], en[1]) is not None:
        errs.append('%s: יחידה של החלק הראשון הועברה' % m)
    print('%s: חלקים מתחילים ב-%s, אחרי הוספת 2 פסקאות בחלק א %s. %d יחידות של חלק ב נמצאו במקומן החדש' % (m, st, nst, moved))
    return errs


def main():
    cfg = C.rjson(F.CFG, {}) or {}
    parts = cfg.get('parts') or {}
    slugs = sys.argv[1:] or [s for s in parts if 'cut' not in parts[s][0] and len(parts[s]) > 1]
    errs = []
    errs += [] if F._frozen('u5.1~77', 99) == 'u5.1~77' else ['מפתח קפוא הוקפא שוב']
    errs += [] if F._frozen('u5.1', 99) == 'u5.1~99' else ['מפתח לא הוקפא']
    for s in slugs:
        errs += check(s, parts[s])
    for e in errs:
        print('שגיאה:', e)
    print('עבר' if not errs else 'נכשל')
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
