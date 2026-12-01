# -*- coding: utf-8 -*-
"""fetch_shekalim.py - מסכת שקלים מספריא, בדפי הבבלי (ב. עד כב:). פרומפט 107, 1.12.2026. מכני, בלי מודל.

שקלים אינה בבלי: בדפוס וילנא של הש"ס נדפס הירושלמי שלה, בדפים ב.-כב:. בספריא היא יושבת תחת
"Jerusalem Talmud Shekalim" (פרק:הלכה:מקטע, 226 מקטעים), בלי "Shekalim" בבלי ובלי רש"י ותוספות.
- לשון הגמרא: הגרסה "William Davidson Edition - Hebrew" (נוסח הדפוס שבש"ס, עם סימני [דף ב.]).
  לא מנוקדת: לשקלים אין בספריא גרסה מנוקדת של נוסח הבבלי (גוגנהיימר מנוקד, אבל הוא נוסח ליידן).
- החלוקה לעמודים: לפי סימני [דף ..] שבטקסט, ובבדיקה מול החלוקה "Daf Yomi" של ספריא (42 עמודים, מ-2a).
  עמוד שאין לו סימן בטקסט (יג: וטו:) מתחיל בראש המקטע שהחלוקה של ספריא מצביעה עליו.
  מקטע שהסימן באמצעו נחתך בסימן: החלק הראשון בעמוד הקודם, השני בעמוד החדש, ושניהם נושאים אותה הפניה.
- פירוש הגמרא: "Steinsaltz on Jerusalem Talmud Shekalim" (עברית), מקטע מול מקטע. במקטע שנחתך בין
  שני עמודים הפירוש המלא מוצמד לשני החלקים.
- מפרשים (ריפו פרטי בלבד): קרבן העדה, פני משה, ר"ש סיריליו, שיירי קרבן - לפי עמוד, לפי סדר המקטעים.

    python tools/fetch_shekalim.py            כותב data/sources/shekalim.json (ציבורי, כמו כל לשון גמרא)
                                              ולריפו הפרטי (../leokmei-chavruta): perush-out/shekalim.json
                                              (לענף perush-store, perush/shekalim.json) ו-mefarshim/shekalim.json
    --check                                   רק בדיקה, בלי כתיבה
"""
import os, sys, io, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_sources import get, clean as _clean


def clean(h):
    """clean של fetch_sources, ואחריו שיטוח הדגשה מקוננת (<strong>..<big>..</big></strong> נותן <b>..<b>..</b>)."""
    out, depth = [], 0
    for t in re.split(r'(</?b>)', _clean(h)):
        if t == '<b>':
            depth += 1
            if depth == 1:
                out.append(t)
        elif t == '</b>':
            depth = max(0, depth - 1)
            if depth == 0:
                out.append(t)
        else:
            out.append(t)
    if depth:
        out.append('</b>')
    return re.sub(r'<b>\s*</b>', '', ''.join(out)).strip()

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAV = os.environ.get('LK_CHAVRUTA') or os.path.join(os.path.dirname(HERE), 'leokmei-chavruta')
BOOK = 'Jerusalem_Talmud_Shekalim'
WD = 'William Davidson Edition - Hebrew'
MEF = [('korban_haedah', 'Korban_HaEdah', 'קרבן העדה'), ('penei_moshe', 'Penei_Moshe', 'פני משה'),
       ('sirilio', 'Sirilio', 'ר"ש סיריליו'), ('sheyarei_korban', 'Sheyarei_Korban', 'שיירי קרבן')]
HEB = 'ב ג ד ה ו ז ח ט י יא יב יג יד טו טז יז יח יט כ כא כב'.split()
AMUD = [h + p for h in HEB for p in '.:']
NUM = {h: i + 2 for i, h in enumerate(HEB)}
MARK = re.compile(r'<sup>\s*<b>\s*\[דף ([^\]]+)\]\s*</b>\s*</sup>|\[דף ([^\]]+)\]')


def api(ref, version):
    from urllib.parse import quote
    return get('https://www.sefaria.org/api/v3/texts/%s?version=%s' % (quote(ref), quote(version)))


def text_of(d):
    v = (d or {}).get('versions') or []
    return v[0].get('text') if v else []


def daf_en(a):
    return '%d%s' % (NUM[a[:-1]], 'a' if a.endswith('.') else 'b')


def main():
    check = '--check' in sys.argv
    ix = get('https://www.sefaria.org/api/v2/raw/index/' + BOOK)
    dy = ix['alt_structs']['Daf Yomi']
    assert dy['startingAddress'] == '2a' and len(dy['refs']) == 42, 'החלוקה Daf Yomi של ספריא השתנתה'
    starts = {}
    for a, r in zip(AMUD, dy['refs']):
        m = re.match(r'Jerusalem Talmud Shekalim (\d+):(\d+):(\d+)', r)
        starts[a] = tuple(int(x) for x in m.groups())
    segs = []           # [(c,h,s, html)]
    com = {k: {} for k, _, _ in MEF}
    stz = {}
    for c in range(1, 9):
        t = text_of(api('%s.%d' % (BOOK, c), 'hebrew|' + WD))
        st = text_of(api('Steinsaltz_on_%s.%d' % (BOOK, c), 'hebrew'))
        for h, hs in enumerate(t):
            for s, x in enumerate(hs):
                segs.append((c, h + 1, s + 1, x or ''))
                try:
                    stz[(c, h + 1, s + 1)] = clean(st[h][s] or '')
                except (IndexError, TypeError):
                    stz[(c, h + 1, s + 1)] = ''
        for k, en, _ in MEF:
            mt = text_of(api('%s_on_%s.%d' % (en, BOOK, c), 'hebrew'))
            for h, hs in enumerate(mt or []):
                for s, xs in enumerate(hs or []):
                    xs = [clean(y) for y in (xs if isinstance(xs, list) else [xs]) if y]
                    if xs:
                        com[k][(c, h + 1, s + 1)] = [y for y in xs if y]
    # חיתוך לעמודים
    pages = {a: {'daf': daf_en(a), 'gemara': [], 'refs': []} for a in AMUD}
    keyseg = {a: [] for a in AMUD}
    cur = None
    found, synth = [], []
    for c, h, s, x in segs:
        ref = '%s.%d.%d.%d' % (BOOK, c, h, s)
        for a in AMUD:   # עמוד בלי סימן בטקסט: מתחיל בראש המקטע של ספריא
            if starts[a] == (c, h, s) and not MARK.search(x) and a != cur and (cur is None or AMUD.index(a) == AMUD.index(cur) + 1):
                cur = a
                synth.append(a)
        pos, parts = 0, []
        for m in MARK.finditer(x):
            parts.append((cur, x[pos:m.start()]))
            cur = (m.group(1) or m.group(2)).strip()
            found.append(cur)
            pos = m.end()
        parts.append((cur, x[pos:]))
        for a, piece in parts:
            g = clean(piece)
            if not g or a is None:
                continue
            pages[a]['gemara'].append(g)
            pages[a]['refs'].append(ref)
            keyseg[a].append((c, h, s))
    order_ok = [a for a in AMUD if a in found or a in synth] == AMUD
    empty = [a for a in AMUD if not pages[a]['gemara']]
    print('עמודים: %d · סימנים בטקסט: %d · עמודים שנקבעו לפי ראש המקטע: %s · ריקים: %s · סדר תקין: %s'
          % (len(AMUD), len(found), ' '.join(synth) or '-', ' '.join(empty) or '-', order_ok))
    nost = [a for a in AMUD if not all(stz.get(k) for k in keyseg[a])]
    print('עמודים שבהם חסר פירוש הגמרא למקטע כלשהו:', ' '.join(nost) or '-')
    for k, _, he in MEF:
        n = sum(1 for a in AMUD if any(com[k].get(q) for q in keyseg[a]))
        print('%s: %d עמודים מתוך %d' % (he, n, len(AMUD)))
    if empty or not order_ok:
        sys.exit('עצירה: החלוקה לעמודים לא שלמה')
    if check:
        return
    src = {'schema_version': '1.0', 'tractate': 'Shekalim', 'masechet': 'שקלים', 'source': 'Sefaria',
           'version': WD + ' (Jerusalem Talmud Shekalim, בדפי הבבלי וילנא ב.-כב.; לא מנוקד)',
           'license': 'CC-BY-NC',
           'attribution': 'הטקסט: ספריא, William Davidson, ברישיון CC BY-NC (ירושלמי שקלים כפי שנדפס בש"ס)',
           'pages': pages}
    io.open(os.path.join(HERE, 'data', 'sources', 'shekalim.json'), 'w', encoding='utf-8', newline='\n').write(
        json.dumps(src, ensure_ascii=False, indent=1) + '\n')
    if not os.path.isdir(CHAV):
        sys.exit('הריפו הפרטי לא נמצא (%s) - הפירוש והמפרשים לא נכתבו' % CHAV)
    per = {a: [stz.get(k, '') for k in keyseg[a]] for a in AMUD}
    rows = [json.dumps(k, ensure_ascii=False) + ':' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) for k, v in per.items()]
    os.makedirs(os.path.join(CHAV, 'perush-out'), exist_ok=True)
    io.open(os.path.join(CHAV, 'perush-out', 'shekalim.json'), 'w', encoding='utf-8', newline='\n').write('{\n' + ',\n'.join(rows) + '\n}\n')
    mef = {'source': 'Sefaria, Jerusalem Talmud Shekalim', 'names': {k: he for k, _, he in MEF},
           'note': 'לכל עמוד: לכל מפרש רשימת דיבורים לפי סדר המקטעים שבעמוד. מקטע שנחתך בין שני עמודים מופיע בשניהם.',
           'pages': {}}
    for a in AMUD:
        seen, row = set(), {}
        for k, _, _ in MEF:
            out = []
            for q in keyseg[a]:
                if (k, q) in seen:
                    continue
                seen.add((k, q))
                out += com[k].get(q, [])
            if out:
                row[k] = out
        mef['pages'][a] = row
    os.makedirs(os.path.join(CHAV, 'mefarshim'), exist_ok=True)
    io.open(os.path.join(CHAV, 'mefarshim', 'shekalim.json'), 'w', encoding='utf-8', newline='\n').write(
        json.dumps(mef, ensure_ascii=False, indent=1) + '\n')
    print('נכתב: data/sources/shekalim.json, ובריפו הפרטי perush-out/shekalim.json ו-mefarshim/shekalim.json')


if __name__ == '__main__':
    main()
