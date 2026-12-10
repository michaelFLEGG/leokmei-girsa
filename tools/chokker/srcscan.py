# -*- coding: utf-8 -*-
"""החוקר - סריקת קובצי הספר עצמם (30.11.2026). בלי דפדפן.

ההליכה רואה רק את מה שהדף צייר בפועל (המסכים הראשונים), ולכן שיבוש טקסט באמצע מסכת חומק ממנה.
כאן נסרק כל הספר (input/docx, המקור היחיד) לשיבושים מכניים ודאיים, והתוצאה נכנסת ליומן כממצא רגיל:
  T14  מקש תקוע: אות שחוזרת 4 פעמים ומעלה, הברה של 2-3 אותיות שחוזרת 4 פעמים, נקודתיים משולשות, סימן רשימה משולש.
התיקון עצמו: tools/chokker/textfix.py (T12) בשכבת העריכה.

  python tools/chokker/srcscan.py <תיקיית הסבב>     -> <תיקיית הסבב>/srcscan.json
"""
import os, sys, io, re, json, zipfile, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NIK = '֑-ׇ'
PATS = [re.compile(r'([א-ת])\1{3,}'), re.compile(r'([א-ת]{2,3})\1{3,}'), re.compile(r':{3,}'), re.compile(r'(?:^|\s)(([א-ת])\. )\1{2,}')]   # סימן כפול אחד ("ב. ב.") הבנייה מאחדת בעצמה


def slug_of(fn, book):
    """שם הקובץ (שם המסכת בעברית, כפי שהבנייה מזהה אותו) - כך הממצא נשאר יציב גם כשהקובץ מוחלף."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        import build_all
        return 'ספר: ' + str(build_all.masechet_of(os.path.basename(fn)))
    except Exception:
        return 'ספר: ' + os.path.basename(fn)


def _fixed_in_layer():
    """(זוגות was/now באותיות בלבד) של כל עריכות השכבה: שיבוש שהשכבה כבר תיקנה אינו ממצא (החוקר 10.12.2026, T14 כוזב בבבא בתרא)."""
    out = []
    for f in glob.glob(os.path.join(ROOT, 'data', 'edits', '*.json')):
        try:
            for e in json.load(io.open(f, encoding='utf-8')).get('edits') or []:
                if e.get('was') and e.get('now') is not None:
                    out.append((re.sub('[^א-ת]', '', e['was']), re.sub('[^א-ת]', '', e['now'])))
        except Exception:
            pass
    return out


def main():
    layer = _fixed_in_layer()
    run = sys.argv[1] if len(sys.argv) > 1 else '.'
    try:
        book = json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8'))
    except Exception:
        book = {}
    out, files = [], []
    for f in sorted(glob.glob(os.path.join(ROOT, 'input', 'docx', '*.docx'))):
        files.append(slug_of(f, book))
        try:
            x = zipfile.ZipFile(f).read('word/document.xml').decode('utf-8')
        except Exception as e:
            out.append({'rule': 'E02-walk', 'page': os.path.basename(f), 'text': 'קובץ הספר אינו נקרא: %s' % e})
            continue
        for p in re.findall(r'<w:p[ >].*?</w:p>', x, flags=re.S):
            t = re.sub('[%s]' % NIK, '', ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', p)))
            for pat in PATS:
                m = pat.search(t)
                if m:
                    ctx = re.sub('[^א-ת]', '', t[max(0, m.start() - 15):m.end() + 15])
                    if any(ctx in w and not pat.search(n) for w, n in layer):
                        break   # השכבה כבר מתקנת את המופע הזה
                    out.append({'rule': 'T14-stuck-key', 'page': slug_of(f, book),
                                'text': 'בספר: …%s…' % t[max(0, m.start() - 35):m.end() + 25].strip()})
                    break
    io.open(os.path.join(run, 'srcscan.json'), 'w', encoding='utf-8').write(json.dumps({'files': files, 'hits': out}, ensure_ascii=False, indent=1))
    print('srcscan:', len(out))


if __name__ == '__main__':
    main()
