"""בדיקת עוגני התוספות מול הספר הקנוני (input/docx).
לכל live-<פרק>.json: כל עוגן (t) חייב להופיע בטקסט ספר המאגר; המספרים (disp) ברצף בלי כפילות.
שימוש: python3 -I tools/tosafot/check_anchors.py [מסכת]
"""
import glob, json, os, re, sys, zipfile
from xml.etree import ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def docx_text(path):
    root = ET.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    out = []
    for p in root.iter(W + 'p'):
        out.append(''.join(n.text or '' for n in p.iter(W + 't')))
    return '\n'.join(out)


def norm(s):
    return re.sub(r'[\s\\\[\]\(\)\*\.\'"׳״\-–—,:;]', '', s)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    book = ''
    for f in sorted(glob.glob(os.path.join(ROOT, 'input', 'docx', '*.docx'))):
        try:
            book += docx_text(f) + '\n'
        except Exception as e:
            print('skip', os.path.basename(f), e)
    nbook = norm(book)
    bad_total = 0
    for live in sorted(glob.glob(os.path.join(ROOT, 'tosafot', '*', 'live-*.json'))):
        slug = os.path.basename(os.path.dirname(live))
        if only and slug != only:
            continue
        anc = json.load(open(os.path.join(os.path.dirname(live), live.split(os.sep)[-1].replace('live', 'anchors')), encoding='utf-8'))
        items = json.load(open(live, encoding='utf-8'))['items']
        missing, seen = [], set()
        for it in items:
            t = (anc.get(str(it['disp'])) or {}).get('t', '')
            if not t or norm(t) not in nbook:
                missing.append((it['disp'], t[:40]))
            if it['disp'] in seen:
                missing.append((it['disp'], 'כפול'))
            seen.add(it['disp'])
        if missing:
            bad_total += len(missing)
            print(os.path.basename(live), slug, 'חסרים/כפולים:', missing)
    print('סה"כ בעיות:', bad_total)


if __name__ == '__main__':
    main()
