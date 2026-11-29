"""תיקון אוטומטי זהיר של עוגנים שאינם נמצאים בספר.
לכל עוגן חסר: מחפשים את רצף המילים הראשון של דיבור התוספות (dh) שמופיע בספר פעם אחת בלבד בכל המאגר.
אם נמצא - מחליפים את t (וגם ב-live) והסיבה נרשמת ב-why. אחרת - לא נוגעים.
שימוש: python3 -I tools/tosafot/repair_anchors.py <מסכת> [--write]
"""
import glob, json, os, re, sys, zipfile
from xml.etree import ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
WORD = re.compile(r'[^\s\-"\'.,:;()\[\]׳״]+')


def paras(path):
    root = ET.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    for p in root.iter(W + 'p'):
        yield ''.join(n.text or '' for n in p.iter(W + 't'))


def clean(w):
    return re.sub(r'[֑-ׇ]', '', w)  # הסרת ניקוד לצורך השוואה


def main():
    slug = sys.argv[1]
    write = '--write' in sys.argv
    words = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'input', 'docx', '*.docx'))):
        for para in paras(f):
            words += [clean(w) for w in WORD.findall(para)]
    joined = ' ' + ' '.join(words) + ' '
    tdir = os.path.join(ROOT, 'tosafot', slug)
    stats = {'ok': 0, 'fixed': 0, 'unfixed': 0}
    for live in sorted(glob.glob(os.path.join(tdir, 'live-*.json'))):
        anc_path = live.replace('live-', 'anchors-')
        anc = json.load(open(anc_path, encoding='utf-8'))
        ld = json.load(open(live, encoding='utf-8'))
        changed = False
        for it in ld['items']:
            key = str(it['disp'])
            a = anc.get(key) or {}
            t = a.get('t', '')
            if t and (' ' + ' '.join(clean(w) for w in WORD.findall(t)) + ' ') in joined:
                stats['ok'] += 1
                continue
            dhw = [clean(w) for w in WORD.findall(it.get('dh', ''))]
            done = False
            for n in range(min(len(dhw), 6), 1, -1):
                needle = ' ' + ' '.join(dhw[:n]) + ' '
                if joined.count(needle) == 1:
                    new = ' '.join(dhw[:n])
                    a['t'] = new
                    a['why'] = 'תיקון אוטומטי: דיבור ההתחלה מופיע פעם אחת בספר'
                    anc[key] = a
                    it['t'] = new
                    done = changed = True
                    stats['fixed'] += 1
                    break
            if not done:
                stats['unfixed'] += 1
        if write and changed:
            json.dump(anc, open(anc_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            json.dump(ld, open(live, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(slug, stats)


if __name__ == '__main__':
    main()
