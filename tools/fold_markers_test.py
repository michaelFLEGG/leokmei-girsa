"""פרומפט 108 (1.12.2026): בדיקה שספירת ציוני הדף של הקיפול (fold.markers) תואמת את עמודי הבנייה, תווית בתווית,
בכל מסכת שבספר (data/book.json) או במסכתות שנמסרו. כשל - יציאה בקוד 1 ושם המסכת והעמוד הראשון שאינו תואם.
מניעת חזרה של כשל 26-30.11: השער עצר את מגילה, שבועות, נזיר ויבמות כי הספירה כאן לא ספרה כמו הבנייה.
הרצה: python tools/fold_markers_test.py [slug ...]"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fold as F
import cloud_word as C


def labels(slug, docx=None):
    m = C.masechet_of_slug(slug)
    F.set_slug_styles(slug)
    if docx is None:
        pin = F.pin_of(slug, m)
        docx = pin[1] if pin else C.docx_of(m)
    W0, _ = F.view(docx, slug, m, None)
    b = F.convert(docx)
    F.PAD['on'] = False
    mk = F.markers(b)
    if len(W0) == len(mk) + 1 and mk and W0[0].get('daf') != b[mk[0]]['text'].strip():
        F.PAD['on'] = True
        mk = F.markers(b)
    wl = [p.get('daf') for p in W0]
    ml = F.page_labels(b, mk, W0, m)
    F.PAD['on'] = False
    return wl, ml


def jobs(slugs, parts):
    for s in slugs:
        if s not in parts:
            yield s, s, None
            continue
        for spec in parts[s]:
            path = os.path.join(F.HERE, 'input', 'docx', spec['file'])
            plo, phi = F.part_ranges(path, spec)
            tmp = os.path.join(C.WORK, 'mtest-%s-%d.docx' % (s, plo))
            F.extract_part(path, plo, phi, tmp)
            yield s, '%s[%d-%d]' % (s, plo, phi), tmp


def main(slugs):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bk = json.load(open(os.path.join(root, 'data', 'book.json'), encoding='utf-8'))
    slugs = slugs or list(bk['slugs'])
    bad = 0
    for slug, s, docx in jobs(slugs, bk.get('parts') or {}):
        try:
            wl, ml = labels(slug, docx)
        except Exception as e:
            print('%-14s שגיאה: %s' % (s, str(e)[:150])); bad += 1; continue
        if wl == ml:
            print('%-14s תואם (%d עמודים)' % (s, len(wl)))
        else:
            n = next((i for i in range(min(len(wl), len(ml))) if wl[i] != ml[i]), min(len(wl), len(ml)))
            print('%-14s אינו תואם: בנייה %d, ציונים %d, ראשון שונה במקום %d (בנייה %r, ציון %r)'
                  % (s, len(wl), len(ml), n, wl[n] if n < len(wl) else None, ml[n] if n < len(ml) else None))
            bad += 1
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
