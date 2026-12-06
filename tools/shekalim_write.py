# -*- coding: utf-8 -*-
"""shekalim_write.py - כותב פרק של שקלים מפורמט הביניים אל שלד הספר (פרומפט 107, 6.12.2026). מכני, בלי מודל.

הקלט: data/shekalim/p<N>.txt - שורה לכל פסקה, בפורמט הביניים של סכם, ועוד כמה סימני מבנה:
    [דף:ב:]            - "דף בצד" (ציון עמוד במקומו)
    [משנה:משנה א]      - תיבת משנה: "משנה בצד" עם התווית, ואחריה שורות (מ) - "משניות"
    (מ) ...             - שורת משנה בתוך התיבה (הראשונה היא כותרת המשנה)
    [צד:...]            - כותרת צד ("חלון 3"), כמה ברצף = ערימה
    (נושא) / (דה) / (רווח) / (רקע) / (תשובה) / (מעוין) - כבסכם
    [הדרן] ...          - "הדרן"
    בתוך שורה: {אם:} {הס:} {פס:} {נש:} {דה:} {כב:} {ב:} (וקינון ביניהם).
כל פסקה היא העתק של פסקה מאותו סגנון בתבנית (ספר מגילה): pPr ו-rPr של הריצה הפשוטה הראשונה, וסגנונות
התו לפי שמם ב-styles.xml של השלד. הפרק נכתב במקום כל מה שבין "פתיחת פרק" שלו לבין "דפים בפרק" של
הפרק הבא (כך שהרצה חוזרת מחליפה את הפרק). אם הפרק נגמר בעמוד שהפרק הבא פותח בו ("דף בצד" זהה בשלד) -
הציון הכפול שבשלד נמחק, כי העמוד כבר צוין במקומו.
אחרי הכתיבה: קריאה חוזרת ב-docx2json (המנוע של האתר) והשוואה פסקה-פסקה לקלט. אי-התאמה - הקובץ אינו נכתב.

    python tools/shekalim_write.py <N> [--dry]
"""
import os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
TPL = os.path.join(ROOT, 'input', 'docx', 'שיננא מגילה.docx')
BOOK = os.path.join(ROOT, 'data', 'shekalim', 'שיננא שקלים.docx')
ORD = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שביעי', 'שמיני']

P_STYLES = {'L': 'Normal', 'S': 'חלון 3', 'H': 'נושא', 'D': "ד''ה משנה", 'M': 'משניות', 'MB': 'משנה בצד',
            'P': 'דף בצד', 'SP': 'רגיל ורווח', 'HR': 'רקע והסבר', 'IN': 'פיסקת תשובה', 'HD': 'הדרן'}
C_STYLES = {'אם': 'אמוראים תו', 'הס': 'רקע והסבר תו', 'פס': 'פסוק תו', 'נש': 'נושא תו', 'דה': "ד''ה משנה תו",
            'כב': 'חלון 3 תו'}
C_MISHNA = {'אם': 'תנאי המשנה', 'הס': 'הסבר במשנה', 'נש': 'נושא במשנה תו'}


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def parse_lines(path):
    """-> [(סוג, טקסט ביניים)]"""
    out = []
    for raw in open(path, encoding='utf-8'):
        s = raw.rstrip('\n').rstrip()
        if not s.strip():
            continue
        m = re.match(r'^\[דף:([^\]]+)\]$', s)
        if m:
            out.append(('P', m.group(1))); continue
        m = re.match(r'^\[משנה:([^\]]+)\]$', s)
        if m:
            out.append(('MB', m.group(1))); continue
        m = re.match(r'^\[הדרן\]\s*(.*)$', s)
        if m:
            out.append(('HD', m.group(1))); continue
        while True:                                   # ערימת כותרות צד בראש השורה
            m = re.match(r'^\[צד:((?:[^\[\]]|\[[^\]]*\])*)\]\s*', s)
            if not m:
                break
            out.append(('S', m.group(1).strip()))
            s = s[m.end():]
        if not s:
            continue
        kind = 'L'
        for tag, k in (('(מ)', 'M'), ('(נושא)', 'H'), ('(דה)', 'D'), ('(רווח)', 'SP'), ('(רקע)', 'HR'),
                       ('(תשובה)', 'IN'), ('(מעוין)', 'MU')):
            if s.startswith(tag):
                kind, s = k, s[len(tag):].strip(); break
        if kind == 'MU':
            out.append(('S', '◆')); kind = 'L'
        out.append((kind, s))
    return out


def runs_of(m):
    """טקסט ביניים -> [(טקסט, תג-סגנון או None, מודגש)]"""
    out, stack, buf = [], [], ''

    def flush():
        nonlocal buf
        if buf:
            cs = next((t for t in reversed(stack) if t != 'ב'), None)
            out.append((buf, cs, 'ב' in stack)); buf = ''
    for t in re.finditer(r'\{([^{}:]{1,4}):|\}|[^{}]+|[{}]', m):
        s = t.group(0)
        if t.group(1) is not None:
            flush(); stack.append(t.group(1)); continue
        if s == '}':
            flush()
            if stack:
                stack.pop()
            continue
        buf += s
    flush()
    return out


def plain_of(m):
    return ''.join(t for t, _, _ in runs_of(m))


def main():
    n = int(sys.argv[1])
    dry = '--dry' in sys.argv
    src = os.path.join(ROOT, 'data', 'shekalim', 'p%d.txt' % n)
    items = parse_lines(src)

    tz = zipfile.ZipFile(TPL)
    tdoc = tz.read('word/document.xml').decode('utf-8')
    tst = tz.read('word/styles.xml').decode('utf-8')
    bz = zipfile.ZipFile(BOOK)
    doc = bz.read('word/document.xml').decode('utf-8')
    st = bz.read('word/styles.xml').decode('utf-8')

    def name2id(styles):
        return {nm: i for i, nm in re.findall(r'<w:style [^>]*w:styleId="([^"]+)"[^>]*>\s*<w:name w:val="([^"]+)"', styles)}
    tnames, bnames = name2id(tst), name2id(st)
    tparas = re.findall(r'<w:p[ >](?:(?!<w:p[ >]).)*?</w:p>', tdoc[tdoc.index('<w:body>'):tdoc.rindex('<w:sectPr')], re.S)

    def proto(style_name):
        sid = tnames.get(style_name)
        for p in tparas:
            has = ('<w:pStyle w:val="%s"/>' % sid) in p if style_name != 'Normal' else '<w:pStyle ' not in p
            if sid and has and '<w:t' in p:
                ppr = re.search(r'<w:pPr>.*?</w:pPr>', p, re.S)
                ppr = re.sub(r'<w:sectPr.*?</w:sectPr>', '', ppr.group(0), flags=re.S) if ppr else ''
                ppr = re.sub(r'<w:rPr>.*?</w:rPr>', '', ppr, flags=re.S)
                rpr = ''
                for r in re.findall(r'<w:r(?: [^>]*)?>(.*?)</w:r>', p, re.S):
                    mm = re.search(r'<w:rPr>.*?</w:rPr>', r, re.S)
                    if '<w:t' in r and not (mm and '<w:rStyle' in mm.group(0)):
                        rpr = mm.group(0) if mm else ''
                        break
                rpr = re.sub(r'<w:(?:b|bCs|color|rStyle)(?: [^>]*)?/>', '', rpr)
                if style_name != 'Normal' and bnames.get(style_name) != sid:
                    ppr = ppr.replace('w:val="%s"' % sid, 'w:val="%s"' % bnames[style_name])
                return ppr, rpr
        sys.exit('עצירה: אין בתבנית פסקה בסגנון "%s"' % style_name)
    P = {k: proto(v) for k, v in P_STYLES.items() if k in {kk for kk, _ in items}}

    def para(kind, m):
        ppr, rpr0 = P[kind]
        mishna = kind == 'M'
        runs = []
        for text, cs, bold in runs_of(m):
            rp = rpr0[len('<w:rPr>'):-len('</w:rPr>')] if rpr0 else ''
            if cs:
                nm = (C_MISHNA.get(cs) if mishna else None) or C_STYLES.get(cs)
                if not nm or nm not in bnames:
                    sys.exit('עצירה: סגנון תו "%s" (%s) אינו בשלד' % (cs, nm))
                rp = '<w:rStyle w:val="%s"/>' % bnames[nm] + rp
            if bold:
                rp += '<w:b/><w:bCs/>'
            runs.append('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % ('<w:rPr>%s</w:rPr>' % rp if rp else '', esc(text)))
        return '<w:p>%s%s</w:p>' % (ppr, ''.join(runs))

    body = ''.join(para(k, m) for k, m in items)

    # מקום הפרק בשלד
    paras = list(re.finditer(r'<w:p/>|<w:p[ >](?:(?!<w:p[ >]).)*?</w:p>', doc, re.S))
    ptext = lambda mm: ''.join(re.findall(r'<w:t(?: [^>]*)?>([^<]*)</w:t>', mm.group(0)))
    pid = lambda mm: (re.search(r'<w:pStyle w:val="([^"]+)"', mm.group(0)) or [None, None])[1]
    perek_id, range_id, daf_id = bnames['פתיחת פרק'], bnames['דפים בפרק ב'], bnames['דף בצד']
    start = next(i for i, mm in enumerate(paras) if pid(mm) == perek_id and ptext(mm).startswith('פרק %s ' % ORD[n - 1]))
    end = next((i for i in range(start + 1, len(paras)) if pid(paras[i]) == range_id), len(paras))
    a = paras[start].end()
    b = paras[end].start() if end < len(paras) else doc.rindex('<w:sectPr')
    new_doc = doc[:a] + body + doc[b:]
    note = ''
    last_daf = next((m for k, m in reversed(items) if k == 'P'), None)
    if end < len(paras) and end + 1 < len(paras) and pid(paras[end + 1]) == daf_id and ptext(paras[end + 1]).strip() == last_daf:
        mm = paras[end + 1]
        off = len(body) - (b - a)
        new_doc = new_doc[:mm.start() + off] + new_doc[mm.end() + off:]
        note = ' (נמחק ציון "%s" הכפול בפתיחת הפרק הבא)' % last_daf

    out = BOOK + '.tmp'
    zo = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
    for it in bz.infolist():
        zo.writestr(it, new_doc.encode('utf-8') if it.filename == 'word/document.xml' else bz.read(it.filename))
    zo.close()

    # השער: הקריאה החוזרת נותנת בדיוק את הקלט
    from docx2json import convert
    blocks = convert(out)
    want = [(P_STYLES[k], plain_of(m)) for k, m in items]
    i0 = next(i for i, x in enumerate(blocks) if x['style'] == 'פתיחת פרק' and x['text'].startswith('פרק %s ' % ORD[n - 1]))
    got = [(x['style'], x['text']) for x in blocks[i0 + 1:i0 + 1 + len(want)]]
    norm = lambda s: re.sub(r'\s+', ' ', s).strip()
    bad = [(k, w, g) for k, (w, g) in enumerate(zip(want, got)) if w[0] != g[0] or norm(w[1]) != norm(g[1])]
    if len(got) < len(want) or bad:
        os.remove(out)
        sys.exit('עצירה: הקריאה החוזרת אינה תואמת: %s' % (bad[:5] or 'חסרות פסקאות'))
    daf = [x['daf'] for x in blocks if x['style'] == 'דף בצד']
    if dry:
        os.remove(out)
    else:
        os.replace(out, BOOK)
    print('%s פרק %s: %d פסקאות%s. עמודים בספר: %s' % ('הרצה יבשה -' if dry else 'נכתב', ORD[n - 1], len(items), note,
                                                   ' '.join(x['text'] for x in blocks if x['style'] == 'דף בצד')))


if __name__ == '__main__':
    main()
