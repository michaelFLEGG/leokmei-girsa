# -*- coding: utf-8 -*-
"""shekalim_book.py - שלד ספר ריק למסכת שקלים במבנה הקנוני (פרומפט 107, 1.12.2026). מכני, בלי מודל.

התבנית: ספר מסכת קיים (ברירת מחדל: input/docx/שיננא מגילה.docx). נשמרים כל חלקי הקובץ שאינם התוכן -
סגנונות הלאוקמי (styles.xml), מספור, הגדרות, ערכת נושא, כותרות עליונות ותחתונות ופריסת העמוד והטורים
(sectPr האחרון). הגוף מוחלף בשלד: "מסכת" שקלים, ולכל אחד משמונת הפרקים: "דפים בפרק" (טווח הדפים),
"דף בצד" (הדף הראשון), "פתיחת פרק" (פרק ראשון - באחד באדר), ופסקה ריקה בסגנון רגיל שאליה נכתבות היחידות.
כל פסקה בשלד היא העתק מדויק של פסקה מאותו סגנון בתבנית (pPr ו-rPr), ורק הטקסט מוחלף.
הערות השוליים והסיום מתרוקנות (נשארים המפרידים בלבד), ובכותרות "מגילה" מוחלף ב"שקלים" ושאר התוכן
השמור בשדות מתרוקן (Word מחשב אותו מחדש).

הקובץ אינו נכנס ל-input/docx (build_all.py הופך כל וורד שם לדף באתר) ואינו נוסף ל-data/book.json.

    python tools/shekalim_book.py [--template <docx>] [--out <docx>]
"""
import os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, 'input', 'docx', 'שיננא מגילה.docx')
OUT = os.path.join(ROOT, 'data', 'shekalim', 'שיננא שקלים.docx')
OLD = 'מגילה'
# פרקי שקלים בדפוס וילנא של הש"ס (דף הפתיחה של כל פרק לפי סימני העמודים של ספריא, data/sources/shekalim.json)
PRAKIM = [('ראשון', 'באחד באדר', 'ב.', 'ה.'), ('שני', 'מצרפין שקלים', 'ה.', 'ז:'),
          ('שלישי', 'בשלשה פרקים', 'ז:', 'ט:'), ('רביעי', 'התרומה', 'ט:', 'יג.'),
          ('חמישי', 'אלו הן הממונין', 'יג.', 'טו:'), ('שישי', 'שלשה עשר שופרות', 'טו:', 'יט.'),
          ('שביעי', 'מעות שנמצאו', 'יט.', 'כא.'), ('שמיני', 'כל הרוקין', 'כא.', 'כב:')]


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def arg(name, dflt):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else dflt


def main():
    tpl, out = arg('--template', TPL), arg('--out', OUT)
    z = zipfile.ZipFile(tpl)
    doc = z.read('word/document.xml').decode('utf-8')
    st = z.read('word/styles.xml').decode('utf-8')
    names = {n: i for i, n in re.findall(r'<w:style [^>]*w:styleId="([^"]+)"[^>]*>\s*<w:name w:val="([^"]+)"', st)}   # שם -> מזהה
    body0 = doc.index('<w:body>') + len('<w:body>')
    sect = doc.rindex('<w:sectPr')
    paras = re.findall(r'<w:p[ >](?:(?!<w:p[ >]).)*?</w:p>', doc[body0:sect], re.S)

    def proto(style_name):
        sid = names.get(style_name)
        for p in paras:
            if sid and ('<w:pStyle w:val="%s"/>' % sid) in p and '<w:t' in p:
                ppr = re.search(r'<w:pPr>.*?</w:pPr>', p, re.S)
                rpr = re.search(r'<w:r>\s*(<w:rPr>.*?</w:rPr>)', p, re.S) or re.search(r'<w:r [^>]*>\s*(<w:rPr>.*?</w:rPr>)', p, re.S)
                ppr = re.sub(r'<w:sectPr.*?</w:sectPr>', '', ppr.group(0), flags=re.S) if ppr else ''
                return ppr, (rpr.group(1) if rpr else '')
        sys.exit('עצירה: אין בתבנית פסקה בסגנון "%s"' % style_name)

    P = {k: proto(k) for k in ('מסכת', 'דפים בפרק ב', 'דף בצד', 'פתיחת פרק')}

    def para(kind, text):
        ppr, rpr = P[kind]
        return '<w:p>%s<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r></w:p>' % (ppr, rpr, esc(text))

    body = [para('מסכת', 'שקלים')]
    for ord_, name, a, b in PRAKIM:
        body += [para('דפים בפרק ב', '(%s- %s)' % (a, b)), para('דף בצד', a),
                 para('פתיחת פרק', 'פרק %s - %s' % (ord_, name)), '<w:p/>']
    new_doc = doc[:body0] + ''.join(body) + doc[sect:]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    zo = zipfile.ZipFile(out + '.tmp', 'w', zipfile.ZIP_DEFLATED)
    for it in z.infolist():
        data = z.read(it.filename)
        n = it.filename
        if n == 'word/document.xml':
            data = new_doc.encode('utf-8')
        elif n in ('word/footnotes.xml', 'word/endnotes.xml'):
            x = data.decode('utf-8')
            tag = 'footnote' if 'footnotes' in n else 'endnote'
            keep = re.findall(r'<w:%s [^>]*w:type="(?:separator|continuationSeparator|continuationNotice)"[^>]*>.*?</w:%s>' % (tag, tag), x, re.S)
            head = x[:x.index('<w:%s ' % tag)]
            data = (head + ''.join(keep) + '</w:%ss>' % tag).encode('utf-8')
        elif re.match(r'word/(header|footer)\d+\.xml$', n):
            x = data.decode('utf-8')
            x = re.sub(r'(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)',
                       lambda m: m.group(1) + (m.group(2).replace(OLD, 'שקלים') if OLD in m.group(2) else ('' if not re.fullmatch(r'\s*שיננא\s*', m.group(2)) else m.group(2))) + m.group(3), x)
            data = x.encode('utf-8')
        elif n == 'docProps/core.xml':
            data = re.sub(rb'<dc:title>[^<]*</dc:title>', '<dc:title>שקלים</dc:title>'.encode('utf-8'), data)
        zo.writestr(it, data)
    zo.close()
    os.replace(out + '.tmp', out)
    print('נכתב %s: %d פרקים, %d פסקאות בגוף' % (os.path.relpath(out, ROOT), len(PRAKIM), len(body)))


if __name__ == '__main__':
    main()
