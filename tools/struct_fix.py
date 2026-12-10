# -*- coding: utf-8 -*-
"""struct_fix.py - תיקון שורות המבנה של הספר (פתיחת פרק, טווח דפים, הדרן, תוויות משנה) ישירות בוורד הקנוני.

נולד 10.12.2026 (מיכאל: "לתקן שורות מבנה שגויות"). העורך באתר אינו נוגע בשורות המבנה (הן נבנות מסגנון הפסקה
בוורד), ולכן התיקון נעשה כאן, בוורד שבמאגר (input/docx), במקום שהקיפול הלילי כותב בו.

כל פעולה מזוהה במספר היחידה (כפי שבונה docx2json) ובנוסח הצפוי שלה; נוסח שאינו תואם - עצירה, בלי כתיבה.
השער: אחרי התיקון, רצף הפסקאות (סגנון + טקסט) זהה לרצף שלפניו בכל מקום שאינו אחת הפעולות. שער שנכשל - אין כתיבה.
מספרי היחידות שאחרי שורה שנמחקה או נוספה זזים; העריכות בשכבה החיה, התוס' והסעיפים מעוגנים בטקסט ואינם נפגעים
(כמו בקיפול הלילי).

    uv run --with lxml python tools/struct_fix.py --spec data/struct-fix/pesachim.json [--dry]
"""
import os, sys, io, re, json, copy, zipfile, difflib, argparse, shutil, datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docx2json import convert
from lxml import etree

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
NS = {'w': W[1:-1]}


def style_ids(z):
    s = etree.fromstring(z.read('word/styles.xml'))
    out = {}
    for st in s.iter(W + 'style'):
        n = st.find(W + 'name')
        if n is not None:
            out[n.get(W + 'val')] = st.get(W + 'styleId')
    return out


def ptext(p):
    return ''.join(t.text or '' for t in p.iter(W + 't') if not any(a.tag == W + 'del' for a in t.iterancestors()))


def set_runs_text(p, texts):
    """הטקסט החדש בריצות הקיימות לפי הסדר (ריצה עודפת מתרוקנת, טקסט עודף נכנס לריצה האחרונה)."""
    rs = [r for r in p.findall(W + 'r') if r.find(W + 't') is not None]
    if not rs:
        raise SystemExit('אין ריצות טקסט בפסקה')
    for k, r in enumerate(rs):
        t = r.find(W + 't')
        t.text = texts[k] if k < len(texts) else ''
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    if len(texts) > len(rs):
        rs[-1].find(W + 't').text += ''.join(texts[len(rs):])
    for r in rs:
        if not r.find(W + 't').text:
            p.remove(r)


def set_pstyle(p, sid):
    ppr = p.find(W + 'pPr')
    if ppr is None:
        ppr = etree.SubElement(p, W + 'pPr')
        p.remove(ppr)
        p.insert(0, ppr)
    ps = ppr.find(W + 'pStyle')
    if ps is None:
        ps = etree.Element(W + 'pStyle')
        ppr.insert(0, ps)
    ps.set(W + 'val', sid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--spec', required=True)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding='utf-8'))
    path = os.path.join(HERE, 'input', 'docx', spec['docx'])
    B0 = convert(path)
    pm = dict(convert.last['pmap'])
    z = zipfile.ZipFile(path)
    sid = style_ids(z)
    doc = etree.fromstring(z.read('word/document.xml'))
    z.close()   # בוינדוס קובץ פתוח אינו מוחלף
    body = doc.find('w:body', NS)
    P = body.findall('w:p', NS)

    def para(i, want):
        b = B0[i]
        if b['text'].strip() != want.strip():
            raise SystemExit('יחידה %d: הנוסח "%s" ולא "%s" - הספר השתנה, אין כתיבה' % (i, b['text'], want))
        p = P[pm[i]]
        if p.find('.//' + W + 'sectPr') is not None or p.find('.//' + W + 'ins') is not None or p.find('.//' + W + 'del') is not None:
            raise SystemExit('יחידה %d: פסקה עם סימן מקטע או מעקב שינויים - לא נוגעים בה כאן' % i)
        return p

    touched = {}      # מספר יחידה -> (סגנון, טקסט) צפויים אחרי התיקון, או None = נמחקה
    inserts = {}      # לפני יחידה -> [(סגנון, טקסט)]
    actions = []
    for op in spec['ops']:
        k = op['op']
        if k == 'delete':
            p = para(op['i'], op['text'])
            actions.append(('del', p))
            touched[op['i']] = None
        elif k == 'retext':
            p = para(op['i'], op['text'])
            actions.append(('retext', p, op['runs'], op.get('style')))
            touched[op['i']] = (op.get('style') or B0[op['i']]['style'], ''.join(op['runs']))
        elif k == 'restyle':
            for i in range(op['from'], op['to'] + 1):
                p = para(i, B0[i]['text'])
                actions.append(('style', p, op['style'], op.get('cs')))
                touched[i] = (op['style'], B0[i]['text'])
        elif k == 'copyas':
            # מחליף פסקה בעותק של פסקת דגם (עם טקסט חדש) - כך הצורה זהה לשורות מאותו סוג בספר
            p = para(op['i'], op['text'])
            tp = P[pm[op['tpl']]]
            actions.append(('copyas', p, tp, op['runs']))
            touched[op['i']] = (B0[op['tpl']]['style'], ''.join(op['runs']))
        elif k == 'insert':
            p = para(op['before'], B0[op['before']]['text'])
            tp = P[pm[op['tpl']]]
            actions.append(('insert', p, tp, op['runs']))
            inserts.setdefault(op['before'], []).append((B0[op['tpl']]['style'], ''.join(op['runs'])))
        elif k == 'move':
            # העברת פסקה כמות שהיא אל לפני פסקה אחרת (למשל שורת "דפים בפרק" אל העמוד שבו הפרק מתחיל)
            p = para(op['i'], op['text'])
            q = para(op['before'], B0[op['before']]['text'])
            actions.append(('move', p, q))
            touched[op['i']] = None
            inserts.setdefault(op['before'], []).append((B0[op['i']]['style'], B0[op['i']]['text']))
        else:
            raise SystemExit('פעולה לא מוכרת: ' + k)

    for act in actions:
        if act[0] == 'del':
            act[1].getparent().remove(act[1])
        elif act[0] == 'retext':
            set_runs_text(act[1], act[2])
            if act[3]:
                set_pstyle(act[1], sid[act[3]])
        elif act[0] == 'style':
            set_pstyle(act[1], sid[act[2]])
            for frm, to in (act[3] or {}).items():
                for rs in act[1].iter(W + 'rStyle'):
                    if rs.get(W + 'val') == sid[frm]:
                        rs.set(W + 'val', sid[to])
        elif act[0] == 'copyas':
            n = copy.deepcopy(act[2])
            set_runs_text(n, act[3])
            act[1].addprevious(n)
            act[1].getparent().remove(act[1])
        elif act[0] == 'move':
            act[2].addprevious(act[1])
        elif act[0] == 'insert':
            n = copy.deepcopy(act[2])
            set_runs_text(n, act[3])
            act[1].addprevious(n)

    # כתיבה לקובץ זמני, ובדיקה
    xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    tmp = path + '.%d.new' % os.getpid()
    with zipfile.ZipFile(path) as zi, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            zo.writestr(it, xml if it.filename == 'word/document.xml' else zi.read(it.filename))
    B1 = convert(tmp)
    want = []
    for i, b in enumerate(B0):
        for x in inserts.get(i, []):
            want.append(x)
        if i in touched:
            if touched[i] is not None:
                want.append(touched[i])
        else:
            want.append((b['style'], b['text']))
    got = [(b['style'], b['text']) for b in B1]
    if got != want:
        os.remove(tmp)
        d = list(difflib.unified_diff(['%s|%s' % x for x in want], ['%s|%s' % x for x in got], lineterm='', n=1))
        print('\n'.join(d[:40]))
        raise SystemExit('השער נכשל: הספר אחרי התיקון אינו בדיוק מה שתוכנן. אין כתיבה')
    print('השער עבר: %d פסקאות לפני, %d אחרי; נמחקו %d, נוספו %d, תוקנו %d' % (
        len(B0), len(B1), sum(1 for v in touched.values() if v is None), sum(len(v) for v in inserts.values()),
        sum(1 for v in touched.values() if v is not None)))
    if a.dry:
        os.remove(tmp)
        print('(ניסיון בלבד - הספר לא השתנה)')
        return
    bk = os.path.join(HERE, '_work', 'struct-fix-backup')
    os.makedirs(bk, exist_ok=True)
    shutil.copy2(path, os.path.join(bk, datetime.datetime.now().strftime('%Y%m%d-%H%M%S-') + os.path.basename(path)))
    os.replace(tmp, path)
    print('נכתב:', path)


if __name__ == '__main__':
    main()
