# -*- coding: utf-8 -*-
"""word_apply.py - השער היחיד לכתיבה לקובצי הוורד.

כל מה שנכנס לוורד עובר דרך כאן בלבד: אישורי הגהה, עריכות שנעשו באתר,
ובעתיד הצעות שאושרו. הסיבה פשוטה: קובץ הוורד הוא מקור האמת של בעל
הפרויקט, וכל נגיעה בו חייבת להיות הפיכה, מסומנת במעקב, ומאומתת.

מה הכלי מבטיח:
א. קובץ שפתוח בוורד (יש לידו קובץ נעילה ~$) אינו נכתב. הכלי ממתין,
   ואם לא התפנה - מדלג ורושם. לעולם לא כותב על קובץ פתוח.
ב. גיבוי מלא לפני כל נגיעה, ב-_שומר\\גיבויים (ולא בשורש תיקיית הדרייב,
   שם הוא היה נבנה כמסכת נוספת באתר).
ג. (בוטל 12.11.2026) w:trackRevisions אינו מופעל עוד, והוא מוסר מכל קובץ שנכתב.
ד. החלפה מינימלית בלבד: רק המילים שהשתנו נמחקות ונוספות. שאר הפסקה אינה נוגעת.
ד2. הכרעת בעל הפרויקט 12.11.2026: "מרגע שאישרתי יש רק קובץ אחד של וורד מתוקן".
   לכן כל כתיבה מסתיימת בקבלת השינויים (finalize, בתוך swap): מה שאושר נכנס
   כטקסט סופי, בלי ערמות של הצעות. הצעות של אחרים שלא אושרו (UNAPPROVED)
   נשארות במעקב. השער: ההמרה אחרי הקבלה זהה בדיוק להמרה שלפניה, ואם לא -
   נכתב הנוסח שבמעקב, והכישלון נאמר בקול.
ה. אחרי הכתיבה הקובץ מומר שוב ומושווה למה שהיה. אם השתנה משהו שלא
   אושר, או שמספר השינויים אינו כמספר התיקונים - הקובץ מוחזר מן
   הגיבוי, והכישלון נאמר בקול.
ו. אם הקובץ השתנה על הדיסק מאז שנקרא, הוא נקרא מחדש והתיקונים נבנים
   מחדש עליו.

אין כאן דחייה של שינוי קיים.
"""
import os, sys, json, shutil, time, zipfile, datetime, argparse, io, re, contextlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lxml import etree
from docx2json import convert, _run_text
import hagaha

NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
ns = {'w': NS}
W = '{%s}' % NS

DRIVE = os.environ.get('LG_DRIVE') or r'C:\Users\Owner\Desktop\שיננא לHTML'
BACKUPS = os.path.join(DRIVE, '_שומר', 'גיבויים')


class Refused(Exception):
    """הכלי סירב לכתוב. תמיד בקול, לעולם לא בשקט."""


# ---------------------------------------------------------------- נעילה

def lock_path(path):
    d, n = os.path.split(path)
    # וורד קוצץ את שם קובץ הנעילה בשני תווים כשהשם ארוך
    return [os.path.join(d, '~$' + n), os.path.join(d, '~$' + n[2:])]


def is_open_in_word(path):
    return any(os.path.exists(p) for p in lock_path(path))


def wait_free(path, minutes=60, step=600, log=print):
    """ממתין עד שהקובץ ייסגר בוורד. מחזיר True אם התפנה."""
    waited = 0
    while is_open_in_word(path):
        if waited >= minutes * 60:
            log('הקובץ עדיין פתוח בוורד אחרי %d דקות - מדלג' % minutes)
            return False
        log('הקובץ פתוח בוורד. ממתין %d שניות' % step)
        time.sleep(step)
        waited += step
    return True


# ---------------------------------------------------------------- גיבוי

# נמדד 28.10.2026: גיבוי לפני כל קריאה, גם כשלא נכתב דבר, הצטבר ל-25,604
# קבצים ו-10 ג'יגה בדרייב (9,321 של בכורות; שלושה בשנייה בסוכה). לכן:
# גיבוי זהה לאחרון אינו נוצר שוב, ובתיקייה נשארים החמישה האחרונים לכל
# מסכת. הישנים מועברים (לא נמחקים) לארכיון, במנות, כדי שהדרייב יספוג.
KEEP = 5
ARCHIVE = os.path.join(DRIVE, '_שומר', 'ארכיון גיבויים')
ROTATE_STEP = 200


def _own_backups(masechet):
    pat = re.compile(re.escape(masechet) + r' \d\d\.\d\d\.\d{4} \d\d-\d\d-\d\d(?: \d+)?\.docx$')
    try:
        names = [n for n in os.listdir(BACKUPS) if pat.match(n)]
    except OSError:
        return []
    return sorted((os.path.join(BACKUPS, n) for n in names), key=os.path.getmtime)


def _same_bytes(a, b):
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, 'rb') as fa, open(b, 'rb') as fb:
            return fa.read() == fb.read()
    except OSError:
        return False


def rotate(masechet, keep=KEEP, step=ROTATE_STEP):
    """מעביר לארכיון את הגיבויים שמעבר לחמישה האחרונים. מחזיר כמה הועברו."""
    old = _own_backups(masechet)[:-keep] if keep else _own_backups(masechet)
    if not old:
        return 0
    dst_dir = os.path.join(ARCHIVE, masechet)
    os.makedirs(dst_dir, exist_ok=True)
    moved = 0
    for p in old[:step]:
        dst = os.path.join(dst_dir, os.path.basename(p))
        if os.path.exists(dst):
            if not _same_bytes(p, dst):
                continue        # שם תפוס בתוכן אחר: נשאר במקומו, לא נדרס
            os.remove(p)        # עותק זהה כבר בארכיון
        else:
            shutil.move(p, dst)
        moved += 1
    return moved


def backup(path, masechet):
    os.makedirs(BACKUPS, exist_ok=True)
    mine = _own_backups(masechet)
    if mine and _same_bytes(path, mine[-1]):
        return mine[-1]
    stamp = datetime.datetime.now().strftime('%d.%m.%Y %H-%M-%S')
    dst = os.path.join(BACKUPS, '%s %s.docx' % (masechet, stamp))
    n = 1
    while os.path.exists(dst):
        n += 1
        dst = os.path.join(BACKUPS, '%s %s %d.docx' % (masechet, stamp, n))
    shutil.copy2(path, dst)
    try:
        rotate(masechet)
    except OSError as e:
        print('הערה: העברת גיבויים ישנים לארכיון נכשלה (%s). הגיבוי החדש נשמר.' % e)
    return dst


# נמדד 28.10.2026: שני הקולטים (תיקוני האתר והצעות המגיהים) רצו יחד על
# בכורות, ושניהם כתבו לאותו '<קובץ>.new'. האחד החליף את החי בקובץ הזמני
# של השני, והשני קרס (FileNotFoundError). לכן: כותב אחד לוורד בכל רגע
# (נעילה מקומית, משתחררת לבד כשהתהליך מת), ושם זמני ייחודי לכל תהליך.
LOCK = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'leokmei', 'word-writer.lock')


def tmp_path(path):
    return '%s.%d.new' % (path, os.getpid())


@contextlib.contextmanager
def writer_lock(minutes=20, log=print):
    """רק תהליך אחד כותב לקובצי הוורד. השני ממתין עד 20 דקות, ואם לא
    התפנה - נכשל בקול ולא כותב (הקליטה תנסה שוב בסבב הבא)."""
    import msvcrt
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    f = open(LOCK, 'a+b')
    deadline = time.time() + minutes * 60
    said = False
    while True:
        try:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            break
        except OSError:
            if time.time() > deadline:
                f.close()
                raise Refused('כותב אחר לוורד פעיל כבר %d דקות. לא נכתב דבר; ינוסה שוב בסבב הבא.' % minutes)
            if not said:
                log('כותב אחר לוורד פעיל. ממתין לתורי')
                said = True
            time.sleep(5)
    try:
        yield
    finally:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        f.close()


# ------------------------------------------- קבלת שינויים (12.11.2026)

def unapproved(author):
    """הצעה של אדם אחר שבעל הפרויקט טרם אישר. נשארת במעקב, כדי שיראה ויכריע.
    כל השאר (המנועים, קלוד, עריכה מהאתר בידי המנהל, בעל הפרויקט עצמו) - אושר."""
    a = author or ''
    return 'דבורה שירה' in a or a.startswith('הצעה מהאתר') or a == 'הגהת סוכה'


_RUNWRAP_DEL = ('del', 'moveFrom')
_RUNWRAP_INS = ('ins', 'moveTo')
_PROPCHG = ('pPrChange', 'rPrChange', 'sectPrChange', 'tblPrChange', 'tcPrChange', 'trPrChange',
            'tblGridChange', 'numberingChange', 'tblPrExChange')


def _accept_tree(root, keep=unapproved):
    """מקבל במקום את כל השינויים שבעץ XML אחד, חוץ מאלה ש-keep מחזיר עליהם אמת.
    מחזיר (התקבלו, נשארו). סימן פסקה שנמחק: הפסקה מתאחדת עם הבאה אחריה, וסגנון
    הבאה גובר - בדיוק כמו בהמרה (docx2json) וכמו בוורד."""
    n_ok = n_keep = 0
    # א. סימני פסקה (pPr/rPr/ins|del). מהסוף להתחלה, כדי ששרשרת איחויים תתגלגל נכון
    for p in reversed(list(root.iter(W + 'p'))):
        rpr = p.find('w:pPr/w:rPr', ns)
        if rpr is None:
            continue
        for m in rpr.findall('w:ins', ns) + rpr.findall('w:moveTo', ns):
            if keep(m.get(W + 'author')):
                n_keep += 1
            else:
                rpr.remove(m); n_ok += 1
        for m in rpr.findall('w:del', ns) + rpr.findall('w:moveFrom', ns):
            if keep(m.get(W + 'author')):
                n_keep += 1
                continue
            nxt = p.getnext()
            while nxt is not None and nxt.tag != W + 'p' and nxt.tag != W + 'sectPr':
                nxt = None if nxt.tag == W + 'tbl' else nxt.getnext()
            if nxt is None or nxt.tag != W + 'p' or p.find('w:pPr/w:sectPr', ns) is not None:
                n_keep += 1          # אין עם מי להתאחד, או שבסימן יושב מעבר מקטע: נשאר כמות שהוא
                continue
            body = [c for c in p if c.tag != W + 'pPr']
            npr = nxt.find('w:pPr', ns)
            at = (list(nxt).index(npr) + 1) if npr is not None else 0
            for c in body:
                nxt.insert(at, c); at += 1
            p.getparent().remove(p)
            n_ok += 1
            break
    # ב. עטיפות של מחיקה והוספה ברמת הריצה
    for el in list(root.iter(*[W + t for t in _RUNWRAP_DEL])):
        par = el.getparent()
        if par is None or par.tag == W + 'rPr':
            continue
        if keep(el.get(W + 'author')):
            n_keep += 1
        else:
            par.remove(el); n_ok += 1
    for el in list(root.iter(*[W + t for t in _RUNWRAP_INS])):
        par = el.getparent()
        if par is None or par.tag == W + 'rPr':
            continue
        if keep(el.get(W + 'author')):
            n_keep += 1
            continue
        i = list(par).index(el)
        for c in list(el):
            par.insert(i, c); i += 1
        par.remove(el); n_ok += 1
    # ג. סימני הוספה/מחיקה בתוך מאפייני ריצה (לא של סימן הפסקה)
    for rpr in list(root.iter(W + 'rPr')):
        if rpr.getparent() is not None and rpr.getparent().tag == W + 'pPr':
            continue
        for m in rpr.findall('w:ins', ns):
            if not keep(m.get(W + 'author')):
                rpr.remove(m); n_ok += 1
    # ד. שינויי עיצוב (המצב הנוכחי נשאר, ההיסטוריה יורדת)
    for el in list(root.iter(*[W + t for t in _PROPCHG])):
        if keep(el.get(W + 'author')):
            n_keep += 1
        else:
            el.getparent().remove(el); n_ok += 1
    return n_ok, n_keep


def _untrack(settings_xml):
    root = etree.fromstring(settings_xml)
    for el in root.findall('w:trackRevisions', ns):
        root.remove(el)
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


def _stamp_core(core_xml):
    """תאריך העדכון של הקובץ (קובץ > מידע בוורד) = רגע הכתיבה."""
    try:
        root = etree.fromstring(core_xml)
    except Exception:
        return core_xml
    DC = '{http://purl.org/dc/terms/}'
    XSI = '{http://www.w3.org/2001/XMLSchema-instance}'
    el = root.find(DC + 'modified')
    if el is None:
        el = etree.SubElement(root, DC + 'modified')
        el.set(XSI + 'type', 'dcterms:W3CDTF')
    el.text = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


PARTS_RX = re.compile(r'^word/(document|footnotes|endnotes|comments|header\d*|footer\d*)\.xml$')


def finalize(path, keep=unapproved, log=print):
    """מקבל את השינויים המאושרים בקובץ (במקום), מסיר את trackRevisions ומעדכן את תאריך
    העדכון. השער: convert לפני ואחרי זהים לגמרי. אחרת הקובץ אינו נוגע, ומוחזר False."""
    before = convert(path)
    z = zipfile.ZipFile(path)
    rep, tot_ok, tot_keep = {}, 0, 0
    for name in z.namelist():
        if PARTS_RX.match(name):
            root = etree.fromstring(z.read(name))
            ok, kp = _accept_tree(root, keep)
            tot_ok += ok; tot_keep += kp
            if ok:
                rep[name] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    if 'word/settings.xml' in z.namelist():
        s = z.read('word/settings.xml')
        if b'trackRevisions' in s:
            rep['word/settings.xml'] = _untrack(s)
    if 'docProps/core.xml' in z.namelist():
        rep['docProps/core.xml'] = _stamp_core(z.read('docProps/core.xml'))
    z.close()
    out = path + '.fin'
    _rezip(path, out, rep)
    after = convert(out)
    if after != before:
        os.remove(out)
        diff = next((i for i, (a, b) in enumerate(zip(before, after)) if a != b), min(len(before), len(after)))
        log('קבלת השינויים לא נכתבה: ההמרה אחריה שונה (פסקה %d, %d מול %d פסקאות). הקובץ נשאר במעקב.'
            % (diff, len(before), len(after)))
        return False, tot_ok, tot_keep
    os.replace(out, path)
    return True, tot_ok, tot_keep


def swap(tmp, path, tries=6, wait=2):
    """מחליף את הקובץ החי בגרסה החדשה. הסנכרון של הדרייב מחזיק לפעמים
    את הקובץ לרגע (נמדד 28.10: PermissionError, ושריד .new נשאר ליד החי).
    ממתין ומנסה שוב; ואם לא הצליח - מסיר את השריד ונכשל בקול.
    לפני ההחלפה: קבלת השינויים המאושרים (ד2 שבראש הקובץ)."""
    try:
        ok, n_ok, n_keep = finalize(tmp)
        if n_keep:
            print('   נשארו במעקב %d הצעות של אחרים שטרם אושרו' % n_keep)
    except Exception as e:
        print('   קבלת השינויים נכשלה (%s). נכתב הנוסח שבמעקב' % e)
    for i in range(tries):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i == tries - 1:
                break
            time.sleep(wait)
    try:
        os.remove(tmp)
    except OSError:
        pass
    raise Refused('הקובץ החי תפוס (כנראה בידי סנכרון הדרייב) ולא הוחלף. שום דבר לא נכתב, והתיקונים יינסו שוב בסבב הבא.')


# ------------------------------------------------------ עריכת ה-XML

def _rpr(run):
    rp = run.find('w:rPr', ns)
    return etree.fromstring(etree.tostring(rp)) if rp is not None else None


def _mkrun(text, rpr, deleted=False):
    r = etree.SubElement(etree.Element('x'), W + 'r')
    if rpr is not None:
        r.append(etree.fromstring(etree.tostring(rpr)))
    # U+2063 = טאב יישור לשמאל (Ctrl+L באתר): נכתב כ-w:ptab, ולא כטקסט
    parts = text.split('\u2063')
    for n, part in enumerate(parts):
        if n:
            pt = etree.SubElement(r, W + 'ptab')
            pt.set(W + 'relativeTo', 'margin')
            pt.set(W + 'alignment', 'left')
            pt.set(W + 'leader', 'none')
        if part or len(parts) == 1:
            t = etree.SubElement(r, W + ('delText' if deleted else 't'))
            t.text = part
            t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    return r


def _runs_of(p):
    """הרצות החיות של הפסקה, ומיקום כל אחת בתוך הטקסט המלא."""
    out, pos = [], 0
    for r in p.iter(W + 'r'):
        el, dead = r.getparent(), False
        while el is not None and el.tag != W + 'p':
            if el.tag in (W + 'del', W + 'moveFrom'):
                dead = True
                break
            el = el.getparent()
        if dead:
            continue
        txt = _run_text(r)
        if not txt:
            continue
        out.append((pos, txt, r))
        pos += len(txt)
    return out


def _chain(p):
    """הפסקאות שהן פסקה אחת בהמרה: פסקאות שסימנן נמחק במעקב מתאחות עם הבאה אחריהן
    (docx2json: carry), והמפה מצביעה על האחרונה בשרשרת. מוחזרות לפי הסדר, ו-p בסופן.
    בלי זה תיקון טקסט אחרי איחוי שתי שורות (באתר, או ב"סכם") לא אותר בוורד (26.10.2026)."""
    out = [p]
    q = p.getprevious()
    while q is not None and q.tag == W + 'p' and q.find('w:pPr/w:rPr/w:del', ns) is not None:
        out.insert(0, q)
        q = q.getprevious()
    return out


def _chain_runs(p):
    """הרצות החיות של כל השרשרת, ומיקום כל אחת בטקסט המאוחד - כמו בהמרה."""
    out, off = [], 0
    for q in _chain(p):
        rs = _runs_of(q)
        out += [(off + pos, txt, r) for pos, txt, r in rs]
        off += sum(len(t) for _, t, _ in rs)
    return out


def _replace_in_paragraph(p, find, repl, author, when, nextid, at=None):
    """מחליף מופע אחד של find ב-repl, במעקב. מחזיר True אם הצליח.

    הסימון עשוי להתפרש על כמה קטעי-תו, מפני שוורד מפצל הרצות גם בלא
    שינוי עיצוב. לכן ההחלפה חותכת כל קטע שנוגע בסימון, מוחקת את החלק
    שבתוכו, ושותלת את הנוסח החדש במקום הראשון - בעיצוב שהיה שם.
    קטע שכבר יושב בתוך שינוי-מעקב קיים אינו נוגע, ומדווח.
    פסקה שאוחתה במעקב (שרשרת) נקראת כולה, כמו בהמרה."""
    runs = _chain_runs(p)
    full = ''.join(t for _, t, _ in runs)
    k = full.find(find) if at is None else at
    if k < 0 or full[k:k + len(find)] != find:
        return False
    lo, hi = k, k + len(find)
    touched = [(pos, txt, r) for pos, txt, r in runs if pos < hi and pos + len(txt) > lo]
    if not touched:
        return False
    # קטע שיושב בתוך w:ins או w:del קיים - לא נוגעים, כדי שלא לשנות
    # שינוי שבעל הפרויקט טרם קיבל או דחה.
    for _, _, r in touched:
        if r.getparent().tag != W + 'p':
            return False
    first = True
    for pos, txt, r in touched:
        a = max(lo - pos, 0)
        b = min(hi - pos, len(txt))
        rpr = _rpr(r)
        parent = r.getparent()
        idx = list(parent).index(r)
        new = []
        if txt[:a]:
            new.append(_mkrun(txt[:a], rpr))
        d = etree.Element(W + 'del')
        d.set(W + 'id', str(nextid()))
        d.set(W + 'author', author)
        d.set(W + 'date', when)
        d.append(_mkrun(txt[a:b], rpr, deleted=True))
        new.append(d)
        if first and repl:
            i = etree.Element(W + 'ins')
            i.set(W + 'id', str(nextid()))
            i.set(W + 'author', author)
            i.set(W + 'date', when)
            i.append(_mkrun(repl, rpr))
            new.append(i)
        first = False
        if txt[b:]:
            new.append(_mkrun(txt[b:], rpr))
        parent.remove(r)
        for n, el in enumerate(new):
            parent.insert(idx + n, el)
    return True


def _ensure_track(settings_xml):
    """בוטל 12.11.2026 (ד2 שבראש הקובץ): אין מעקב שינויים. מחזיר את ההגדרות בלי trackRevisions."""
    return _untrack(settings_xml), False
    root = etree.fromstring(settings_xml)
    if root.find('w:trackRevisions', ns) is not None:
        return settings_xml, False
    el = etree.Element(W + 'trackRevisions')
    # הסדר בסכימה מחייב: trackRevisions בא אחרי proofState/documentProtection
    after = ['zoom', 'proofState', 'defaultTabStop', 'documentProtection']
    pos = 0
    for n, child in enumerate(root):
        if etree.QName(child).localname in after:
            pos = n + 1
    root.insert(pos, el)
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True), True


def _rezip(src, dst, replace):
    """כותב עותק של הקובץ, ובו רק החלקים שהוחלפו שונים."""
    zin = zipfile.ZipFile(src)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = replace.get(item.filename, zin.read(item.filename))
            zout.writestr(item, data)
    zin.close()


# ------------------------------------------------------ סגנונות (ו3ד)

def _style_ids(styles_xml):
    """מפה משם הסגנון כפי שבעל הפרויקט רואה אותו בוורד אל ה-styleId.

    הסגנונות נבחרים באתר לפי השם השכיח בקובץ הזה עצמו, ולכן שם שאינו
    כאן פירושו שמשהו זז - ואין להמציא סגנון חדש. מדווחים ומדלגים."""
    root = etree.fromstring(styles_xml)
    out = {}
    for st in root.findall('w:style', ns):
        nm = st.find('w:name', ns)
        sid = st.get(W + 'styleId')
        if nm is not None and sid:
            out[nm.get(W + 'val')] = (sid, st.get(W + 'type') or 'paragraph')
        if sid:
            out.setdefault(sid, (sid, st.get(W + 'type') or 'paragraph'))
    return out


SPACE_STYLE = 'רווח לפני'
NUMBER_STYLE = 'מספר קטע'


def _add_number_style(styles_xml):
    """מוסיף ל-styles.xml את סגנון התו "מספר קטע": וילנא מודגש, קטן ב-2 נקודות
    מהטקסט הרץ (9), בחום-זהב עמוק. מחזיר (xml, האם נוסף)."""
    root = etree.fromstring(styles_xml)
    ids = {st.get(W + 'styleId') for st in root.findall('w:style', ns)}
    sid = 'MisparKeta'
    while sid in ids:
        sid += '1'
    st = etree.SubElement(root, W + 'style')
    st.set(W + 'type', 'character')
    st.set(W + 'customStyle', '1')
    st.set(W + 'styleId', sid)
    etree.SubElement(st, W + 'name').set(W + 'val', NUMBER_STYLE)
    dflt = None
    for s in root.findall('w:style', ns):
        if s.get(W + 'type') == 'character' and s.get(W + 'default') == '1':
            dflt = s.get(W + 'styleId')
    if dflt:
        etree.SubElement(st, W + 'basedOn').set(W + 'val', dflt)
    etree.SubElement(st, W + 'uiPriority').set(W + 'val', '1')
    etree.SubElement(st, W + 'qFormat')
    rp = etree.SubElement(st, W + 'rPr')
    rf = etree.SubElement(rp, W + 'rFonts')
    rf.set(W + 'cs', 'BA Vilna Bold')
    etree.SubElement(rp, W + 'bCs')
    c = etree.SubElement(rp, W + 'color')
    c.set(W + 'val', '7A5A14')
    etree.SubElement(rp, W + 'szCs').set(W + 'val', '14')
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True), True


def _nzw(t):
    t = (t or '').replace('‏', '').replace('‎', '').replace(' ', ' ')
    return re.sub(r'\s+', ' ', t).strip()


def apply_numbers(path, ops, author, masechet, log=print, dry=False):
    """מוסיף לפני פסקאות את מספר הקטע ("א. ") בסגנון התו "מספר קטע", כהוספה
    במעקב. כל אופ: {daf, context (נוסח הפסקה כולה), letter}. אין נגיעה בשום
    דבר אחר. פסקה שכבר נפתחת במספר מדולגת, ופסקה שאינה מאותרת בייחוד אינה
    נכתבת ונרשמת בדוח."""
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    before = convert(path)
    plan, missed, skipped = [], [], 0
    used = set()
    for op in ops:
        ctx = op.get('context') or ''
        k0 = hagaha.daf_key(op.get('daf')) if op.get('daf') else None
        win = [b for b in before if k0 is None or hagaha.daf_key(b.get('daf')) is None
               or abs(hagaha.daf_key(b['daf']) - k0) <= 1]
        # אינדקס הפסקה מן הבנייה הוא העוגן הראשון: אם הנוסח באותו אינדקס זהה,
        # זו הפסקה. פסקה כפולה בנוסחה (למשל "מתני'.") נקבעת כך ולא בניחוש.
        ix = op.get('i')
        if ix is not None and 0 <= ix < len(before):
            at = before[ix]['text'].strip()
            if at == ('%s. %s' % (op['letter'], ctx)).strip():
                skipped += 1
                continue
            if at == ctx.strip() and ix not in used:
                used.add(ix)
                plan.append((before[ix], op))
                continue
        hits = [b for b in win if b['text'].strip() == ctx.strip() and b['i'] not in used]
        if not hits:
            # נרמול רווחים וטאבים (האתר מכווץ אותם; הוורד שומר כפי שהם) - 6.10.2026
            hits = [b for b in win if _nzw(b['text']) == _nzw(ctx) and b['i'] not in used]
        nxt = (op.get('next') or '').strip()
        if len(hits) > 1 and nxt:
            hits = [b for b in hits if b['i'] + 1 < len(before) and _nzw(before[b['i'] + 1]['text']) == _nzw(nxt)] or hits
        if len(hits) > 1 and op.get('i') is not None:
            hits = sorted(hits, key=lambda b: abs(b['i'] - op['i']))
            if len(hits) > 1 and abs(hits[0]['i'] - op['i']) == abs(hits[1]['i'] - op['i']):
                hits = []
            else:
                hits = hits[:1]
        if not hits:
            done_before = [b for b in win if b['text'].strip() == ('%s. %s' % (op['letter'], ctx)).strip()]
            if done_before:          # כבר ממוספרת (הרצה קודמת)
                skipped += 1
                continue
        if len(hits) != 1:
            missed.append((op, 'לא אותרה פסקה יחידה (%d מועמדות)' % len(hits)))
            continue
        b = hits[0]
        first = (b.get('runs') or [{}])[0]
        if (first.get('cs') or '') in (NUMBER_STYLE, NUMBER_STYLE + ' תו'):
            skipped += 1
            continue
        used.add(b['i'])
        plan.append((b, op))
    if not plan or dry:
        return {'applied': 0 if dry else 0, 'planned': len(plan), 'skipped': skipped,
                'missed': missed, 'backup': None, 'verified': True if not dry else None}
    bk = backup(path, masechet)
    log('גיבוי: ' + bk)
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    settings = z.read('word/settings.xml')
    styles = z.read('word/styles.xml')
    z.close()
    sids = _style_ids(styles)
    extra = {}
    if NUMBER_STYLE not in sids:
        styles, ok = _add_number_style(styles)
        if not ok:
            raise Refused('לא ניתן להוסיף את סגנון התו "%s"' % NUMBER_STYLE)
        extra['word/styles.xml'] = styles
        sids = _style_ids(styles)
        log('נוסף לקובץ סגנון התו "%s"' % NUMBER_STYLE)
    sid = sids[NUMBER_STYLE][0]
    counter = [9800]

    def nextid():
        counter[0] += 1
        return counter[0]

    when = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    xml_ps = _paragraph_map(doc, before)
    done, expect = 0, {}
    for b, op in plan:
        p = xml_ps.get(b['i'])
        if p is None:
            missed.append((op, 'הפסקה לא נמצאה ב-XML'))
            continue
        label = op['letter'] + '. '
        rp = etree.Element(W + 'rPr')
        etree.SubElement(rp, W + 'rStyle').set(W + 'val', sid)
        r = _mkrun(label, rp)
        ins = _mark(etree.Element(W + 'ins'), author, when, nextid)
        ins.append(r)
        pos = 1 if p.find('w:pPr', ns) is not None else 0
        p.insert(pos, ins)
        expect[b['i']] = label + b['text']
        done += 1
    tmp = tmp_path(path)
    _rezip(path, tmp, dict({'word/document.xml':
                            etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True),
                            'word/settings.xml': _ensure_track(settings)[0]}, **extra))
    after = convert(tmp)
    bad = []
    if len(after) != len(before):
        bad.append('מספר הפסקאות השתנה: %d ⟵ %d' % (len(before), len(after)))
    else:
        for bb, aa in zip(before, after):
            want = expect.get(bb['i'], bb['text'])
            if aa['text'] != want:
                bad.append('פסקה %d: ציפינו %r, קיבלנו %r' % (bb['i'], want[:50], aa['text'][:50]))
            if aa['style'] != bb['style']:
                bad.append('פסקה %d: הסגנון השתנה' % bb['i'])
    if bad:
        os.remove(tmp)
        log('האימות נכשל. הקובץ לא נגע:')
        for line in bad[:8]:
            log('   ' + line)
        return {'applied': 0, 'planned': len(plan), 'skipped': skipped, 'missed': missed,
                'backup': bk, 'verified': False, 'errors': bad}
    swap(tmp, path)
    log('נכתבו %d מספרי קטע, ואומתו' % done)
    return {'applied': done, 'planned': len(plan), 'skipped': skipped, 'missed': missed,
            'backup': bk, 'verified': True}


def _add_space_style(styles_xml):
    """מוסיף ל-styles.xml את הסגנון "רווח לפני": חצי שורה (5.5 נקודות,
    כשהשורה 11) לפני הפסקה, על בסיס הסגנון הרגיל. מחזיר (xml, האם נוסף)."""
    root = etree.fromstring(styles_xml)
    base = None
    for st in root.findall('w:style', ns):
        if st.get(W + 'type') == 'paragraph' and st.get(W + 'default') == '1':
            base = st.get(W + 'styleId')
    if base is None:
        return styles_xml, False
    ids = {st.get(W + 'styleId') for st in root.findall('w:style', ns)}
    sid = 'SpaceBefore'
    while sid in ids:
        sid += '1'
    st = etree.SubElement(root, W + 'style')
    st.set(W + 'type', 'paragraph')
    st.set(W + 'customStyle', '1')
    st.set(W + 'styleId', sid)
    etree.SubElement(st, W + 'name').set(W + 'val', SPACE_STYLE)
    etree.SubElement(st, W + 'basedOn').set(W + 'val', base)
    etree.SubElement(st, W + 'qFormat')
    pp = etree.SubElement(st, W + 'pPr')
    etree.SubElement(pp, W + 'spacing').set(W + 'before', '110')
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True), True


def _copy_no_change(el, tag):
    """עותק של pPr/rPr בלי רישום שינוי קודם שבתוכו."""
    c = etree.fromstring(etree.tostring(el))
    for ch in c.findall('w:' + tag, ns):
        c.remove(ch)
    return c


def _mark(el, author, when, nextid):
    el.set(W + 'id', str(nextid()))
    el.set(W + 'author', author)
    el.set(W + 'date', when)
    return el


def _set_pstyle(p, sid, author, when, nextid):
    """מחליף את סגנון הפסקה ורושם את הקודם ב-w:pPrChange."""
    pPr = p.find('w:pPr', ns)
    if pPr is None:
        pPr = etree.Element(W + 'pPr')
        p.insert(0, pPr)
    old = _copy_no_change(pPr, 'pPrChange')
    cur = pPr.find('w:pStyle', ns)
    if cur is not None and cur.get(W + 'val') == sid:
        return False
    for ch in pPr.findall('w:pPrChange', ns):
        pPr.remove(ch)
    if cur is None:
        cur = etree.Element(W + 'pStyle')
        pPr.insert(0, cur)
    cur.set(W + 'val', sid)
    ch = _mark(etree.Element(W + 'pPrChange'), author, when, nextid)
    ch.append(old)
    pPr.append(ch)
    return True


def _set_cstyle(p, find, sid, author, when, nextid, at=None):
    """מחיל סגנון תו על קטע טקסט, ורושם את העיצוב הקודם ב-w:rPrChange.

    sid ריק פירושו הסרת הסגנון. הטקסט עצמו אינו נוגע כלל."""
    runs = _runs_of(p)
    full = ''.join(t for _, t, _ in runs)
    if at is not None:
        # מופע מסוים (כשהקטע חוזר בפסקה): ההיסט בטקסט החי, ומאומת מול הטקסט
        k = at if full[at:at + len(find)] == find else -1
    else:
        k = full.find(find)
        if k >= 0 and full.count(find) > 1:
            return False
    if k < 0:
        return False
    lo, hi = k, k + len(find)
    touched = [(pos, txt, r) for pos, txt, r in runs if pos < hi and pos + len(txt) > lo]
    if not touched:
        return False
    for _, _, r in touched:
        # ריצה בתוך הוספה במעקב (w:ins) היא טקסט חי: מפצלים אותה במקומה
        if r.getparent().tag not in (W + 'p', W + 'ins'):
            return False
    # כבר בסגנון הזה (7.11.2026): בלי הבדיקה, כל קליטה עטפה את אותו קטע בשינוי-מעקב
    # חדש, והקובץ השתנה בכל עשר דקות גם כשלא היה מה לכתוב. None = אין מה לעשות.
    def _rs(r):
        x = r.find('w:rPr/w:rStyle', ns)
        return x.get(W + 'val') if x is not None else ''
    if all(_rs(r) == (sid or '') for _, _, r in touched):
        return None
    for pos, txt, r in touched:
        a = max(lo - pos, 0)
        b = min(hi - pos, len(txt))
        rpr = _rpr(r)
        parent = r.getparent()
        idx = list(parent).index(r)
        new = []
        if txt[:a]:
            new.append(_mkrun(txt[:a], rpr))
        mid = _mkrun(txt[a:b], rpr)
        mp = mid.find('w:rPr', ns)
        if mp is None:
            mp = etree.Element(W + 'rPr')
            mid.insert(0, mp)
        old = _copy_no_change(mp, 'rPrChange')
        for ch in mp.findall('w:rPrChange', ns):
            mp.remove(ch)
        cur = mp.find('w:rStyle', ns)
        if sid:
            if cur is None:
                cur = etree.Element(W + 'rStyle')
                mp.insert(0, cur)
            cur.set(W + 'val', sid)
        elif cur is not None:
            mp.remove(cur)
        ch = _mark(etree.Element(W + 'rPrChange'), author, when, nextid)
        ch.append(old)
        mp.append(ch)
        new.append(mid)
        if txt[b:]:
            new.append(_mkrun(txt[b:], rpr))
        parent.remove(r)
        for n, el in enumerate(new):
            parent.insert(idx + n, el)
    return True


def _anchor_one(blocks, op):
    """עוגן לשינוי סגנון: התאמה אחת ויחידה של הפסקה כולה. שינוי סגנון
    אינו משנה טקסט, ולכן אין לו "מה להחליף" שיאמת אותו - והדרך היחידה
    שלא ליפול על פסקה זרה היא לדרוש ייחוד."""
    ctx = op.get('context') or ''
    if not ctx:
        return None
    hits = [b for b in blocks if b['text'] == ctx]
    if len(hits) != 1:
        hits = [b for b in blocks if ctx in b['text']]
    return hits[0] if len(hits) == 1 else None


# ---------------------------------------------------------------- הראשי

def apply(path, ops, author, masechet, log=print, dry=False):
    """מחיל רשימת תיקונים על קובץ וורד. כל תיקון: {id, daf, context, find, replace}.

    מחזיר דוח. אינו מרים חריגה על תיקון שלא אותר - הוא נספר ומדווח,
    כי דילוג שקט הוא האויב."""
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    mtime = os.path.getmtime(path)
    before = convert(path)

    # איתור כל תיקון בפסקה שלו, לפי ההקשר ולא לפי מספר פסקה
    plan, splan, missed = [], [], []
    for op in ops:
        kind = op.get('kind') or 'text'
        if kind in ('pstyle', 'cstyle'):
            b = _anchor_one(before, op)
            if b is None:
                missed.append((op, 'לא אותרה פסקה יחידה לשינוי הסגנון'))
                continue
            if kind == 'cstyle' and (op.get('find') or '') not in b['text']:
                missed.append((op, 'הטקסט לסגנון אינו בפסקה שאותרה'))
                continue
            # בתוך פסקת משנה: אמוראים והסבר נכתבים בסגנונות "במשנה" (6.10.2026)
            if kind == 'cstyle' and op.get('style'):
                from styles_map import CS as _CS, MISHNA_CS_BY_CLASS as _MB, MISHNA_CS_NAMES as _MN, role_of as _role
                alt = _MB.get(_CS.get(op['style']))
                if alt and op['style'] not in _MN and _role(b) == 'mishna':
                    op = dict(op, style=alt)
            splan.append((b['i'], op))
            continue
        hit = hagaha.anchor(before, op)
        if hit is None:
            missed.append((op, 'לא אותרה הפסקה'))
            continue
        b, how = hit
        if op['find'] not in b['text']:
            missed.append((op, 'הטקסט להחלפה אינו בפסקה שאותרה'))
            continue
        plan.append((b['i'], op, how))
    if not plan and not splan:
        return {'applied': 0, 'missed': missed, 'backup': None, 'verified': True}
    if dry:
        return {'applied': len(plan) + len(splan), 'missed': missed, 'backup': None,
                'verified': None,
                'plan': [(i, o['find'], o['replace']) for i, o, _ in plan]
                        + [(i, o.get('kind'), o.get('style')) for i, o in splan]}

    if os.path.getmtime(path) != mtime:
        log('הקובץ השתנה על הדיסק בזמן התכנון. קורא מחדש')
        return apply(path, ops, author, masechet, log=log)

    bk = backup(path, masechet)
    log('גיבוי: ' + bk)

    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    settings = z.read('word/settings.xml')
    styles = z.read('word/styles.xml')
    z.close()
    sids = _style_ids(styles)
    extra = {}
    # סגנונות המשנה (נושא משנה, תנאי המשנה, הסבר במשנה): נוספים לקובץ שחסר בו אחד מהם
    _m6 = ('נושא משנה', 'תנאי המשנה', 'הסבר במשנה')
    if any(op.get('style') in _m6 and op['style'] not in sids for _, op in splan):
        import m6_word
        styles, _added = m6_word.ensure_styles(styles)
        extra['word/styles.xml'] = styles
        sids = _style_ids(styles)
        log('נוספו לקובץ סגנונות המשנה: %s' % ', '.join(_added))
    # "רווח לפני" הוא סגנון אחיד בכל המסכתות. קובץ שאין בו אותו - הוא נוסף
    # (תוספת בלבד, בלי נגיעה בסגנונות קיימים), ורק כשיש פסקה שמבקשת אותו.
    if any(op.get('style') == SPACE_STYLE for _, op in splan) and SPACE_STYLE not in sids:
        styles, ok = _add_space_style(styles)
        if ok:
            extra['word/styles.xml'] = styles
            sids = _style_ids(styles)
            log('נוסף לקובץ הסגנון "%s" (חצי שורה לפני הפסקה)' % SPACE_STYLE)

    counter = [9000]

    def nextid():
        counter[0] += 1
        return counter[0]

    when = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    # מיפוי אינדקס-הפסקה שבהמרה אל אלמנט ה-XML. ההמרה מדלגת על toc
    # ועל פסקאות שנמחקו כליל, ולכן המיפוי נבנה באותו סדר בדיוק.
    xml_ps = _paragraph_map(doc, before)
    done, expect = 0, {}
    for i, op, how in plan:
        p = xml_ps.get(i)
        if p is None:
            missed.append((op, 'הפסקה לא נמצאה ב-XML'))
            continue
        if _replace_in_paragraph(p, op['find'], op['replace'], author, when, nextid):
            done += 1
            expect.setdefault(i, []).append((op['find'], op['replace']))
        else:
            missed.append((op, 'הסימון פרוש על כמה קטעי-תו ולא הוחלף'))

    # --- שינויי סגנון ---
    want_style = {}
    for i, op in splan:
        p = xml_ps.get(i)
        if p is None:
            missed.append((op, 'הפסקה לא נמצאה ב-XML'))
            continue
        name = op.get('style') or ''
        sid = ''
        if name:
            if name not in sids:
                missed.append((op, 'הסגנון %r אינו קיים בקובץ הזה' % name))
                continue
            sid = sids[name][0]
        if op['kind'] == 'pstyle':
            if not name:
                missed.append((op, 'סגנון פסקה ריק - אין לאן להחזיר'))
                continue
            if _set_pstyle(p, sid, author, when, nextid):
                want_style[i] = name
                done += 1
            else:
                missed.append((op, 'הפסקה כבר בסגנון הזה'))
        else:
            r_ = _set_cstyle(p, op.get('find') or '', sid, author, when, nextid, op.get('at'))
            if r_ is None:
                continue                # כבר בוורד בסגנון הזה
            if r_:
                done += 1
            else:
                missed.append((op, 'הקטע אינו יחיד בפסקה, או שהוא בתוך שינוי-מעקב'))

    if not done:
        # אין שינוי: הקובץ אינו נכתב מחדש (7.11.2026). קודם נכתב גם כך, והקולט "שינה" את
        # הוורד בכל סבב בלי לשנות דבר.
        return {'applied': 0, 'missed': missed, 'backup': bk, 'verified': True}
    tmp = tmp_path(path)
    _rezip(path, tmp, dict({'word/document.xml':
                       etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True),
                       'word/settings.xml': _ensure_track(settings)[0]}, **extra))

    # --- אימות: להמיר מחדש ולהשוות ---
    after = convert(tmp)
    bad = _diff_check(before, after, expect, want_style)
    if bad:
        os.remove(tmp)
        log('האימות נכשל. הקובץ לא נגע:')
        for line in bad[:8]:
            log('   ' + line)
        return {'applied': 0, 'missed': missed, 'backup': bk, 'verified': False, 'errors': bad}

    swap(tmp, path)
    log('נכתבו %d תיקונים, ואומתו' % done)
    return {'applied': done, 'missed': missed, 'backup': bk, 'verified': True}


# ------------------------------------------- מבנה: פיצול פסקה ואיחויה (ו2ו)

def _mark_para(p, tag, author, when, nextid):
    """מסמן את סימן-הפסקה עצמו כמוסף (ins) או כנמחק (del).

    זו הדרך שבה וורד עצמו רושם פיצול ואיחוי במעקב-שינויים: הסימן יושב
    ב-pPr/rPr של הפסקה הראשונה, ובעל הפרויקט יכול לקבל או לדחות אותו
    ככל שינוי אחר."""
    pPr = p.find('w:pPr', ns)
    if pPr is None:
        pPr = etree.Element(W + 'pPr')
        p.insert(0, pPr)
    rPr = pPr.find('w:rPr', ns)
    if rPr is None:
        rPr = etree.Element(W + 'rPr')
        # בסכימה rPr בא אחרי pStyle ולפני שאר המאפיינים
        after = pPr.find('w:pStyle', ns)
        pPr.insert(list(pPr).index(after) + 1 if after is not None else 0, rPr)
    for t in ('ins', 'del'):
        for old in rPr.findall('w:' + t, ns):
            rPr.remove(old)
    el = _mark(etree.Element(W + tag), author, when, nextid)
    rPr.insert(0, el)


def _split_paragraph(p, at, author, when, nextid):
    """מפצל פסקה בנקודה at (מספר תווים מתחילתה) לשתי פסקאות.

    הפסקה הראשונה מקבלת סימן-פסקה חדש המסומן כמוסף; השנייה יורשת את
    הסימן המקורי ואת כל מאפייני הפסקה."""
    runs = _runs_of(p)
    full = ''.join(t for _, t, _ in runs)
    if at <= 0 or at >= len(full):
        return None
    parent = p.getparent()
    idx = list(parent).index(p)
    p2 = etree.Element(W + 'p')
    pPr = p.find('w:pPr', ns)
    if pPr is not None:
        p2.append(etree.fromstring(etree.tostring(pPr)))
    moved = False
    for pos, txt, r in runs:
        if r.getparent().tag != W + 'p':
            return None                  # יושב בתוך שינוי-מעקב קיים
        if pos >= at:
            p.remove(r)
            p2.append(r)
            moved = True
        elif pos < at < pos + len(txt):
            k = at - pos
            rpr = _rpr(r)
            head = _mkrun(txt[:k], rpr)
            tail = _mkrun(txt[k:], rpr)
            i = list(p).index(r)
            p.remove(r)
            p.insert(i, head)
            p2.append(tail)
            moved = True
    if not moved:
        return None
    _mark_para(p, 'ins', author, when, nextid)
    parent.insert(idx + 1, p2)
    return p2


def _insert_paragraph(p, op, res, sty_ids, author, when, nextid):
    """מוסיף פסקה חדשה לפני הפסקה p או אחריה (Enter בסוף או בתחילת פסקה).

    כמו בוורד: ההוספה היא סימן-פסקה שסומן כמוסף, והטקסט החדש עטוף ב-w:ins,
    כך שבעל הפרויקט מקבל או דוחה אותה. res הוא נוסח שתי הפסקאות לפי הסדר
    שבהן הן יושבות, ו-where אומר איזו מהן חדשה."""
    before = op.get('where') == 'before'
    new_text = res[0] if before else res[1]
    parent = p.getparent()
    idx = list(parent).index(p)
    p2 = etree.Element(W + 'p')
    pPr = p.find('w:pPr', ns)
    if pPr is not None:
        c = _copy_no_change(pPr, 'pPrChange')
        rp = c.find('w:rPr', ns)
        if rp is not None:
            for t in ('ins', 'del'):
                for old in rp.findall('w:' + t, ns):
                    rp.remove(old)
        p2.append(c)
    sid = (sty_ids.get(op.get('style') or '') or (None,))[0]
    if sid:
        pp = p2.find('w:pPr', ns)
        if pp is None:
            pp = etree.Element(W + 'pPr')
            p2.insert(0, pp)
        cur = pp.find('w:pStyle', ns)
        if cur is None:
            cur = etree.Element(W + 'pStyle')
            pp.insert(0, cur)
        cur.set(W + 'val', sid)
    ins = _mark(etree.Element(W + 'ins'), author, when, nextid)
    ins.append(_mkrun(new_text, None))
    p2.append(ins)
    if before:
        _mark_para(p2, 'ins', author, when, nextid)
        parent.insert(idx, p2)
    else:
        _mark_para(p, 'ins', author, when, nextid)
        parent.insert(idx + 1, p2)
    return p2


def _norm_map(raw):
    """הטקסט המנורמל, ולצדו מיקומו של כל תו בטקסט הגולמי.

    האתר מציג את הטקסט אחרי שרווחים כפולים וטאבים כווצו לרווח אחד,
    והוורד שומר אותם כמות שהם. בלי הנרמול הזה שום פסקה לא היתה
    מאותרת - נמדד: "פסולה,    לר\"י" בוורד מול "פסולה,  לר\"י" באתר."""
    out, idx, prev = [], [], ' '
    for i, ch in enumerate(raw or ''):
        if ch == '‏':
            continue
        c = ' ' if ch.isspace() else ch
        if c == ' ' and prev == ' ':
            continue
        out.append(c)
        idx.append(i)
        prev = c
    s = ''.join(out)
    t = s.rstrip()
    return t, idx[:len(t)]


def _nw(t):
    return _norm_map(t)[0]


def _apply_split_merge(path, ops, author, masechet, log=print, dry=False):
    """מחיל פיצול פסקה ואיחויה. נפרד מ-apply מפני שכאן מספר הפסקאות
    משתנה, והאימות הוא השוואה מלאה של רשימת הנוסחים לרשימה הצפויה.

    כל אופ: {kind: psplit|pmerge, texts: [...], res: [...]}"""
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    before = convert(path)
    texts_before = [b['text'] for b in before]
    norm_before = [_nw(t) for t in texts_before]

    plan, missed = [], []
    for op in ops:
        want = [_nw(x) for x in (op.get('texts') or [])]
        res = op.get('res') or []
        hits = [i for i in range(len(before) - len(want) + 1)
                if norm_before[i:i + len(want)] == want]
        if len(hits) != 1:
            # מקרה שכיח ומובן: באתר שתי הפסקאות סמוכות, ובוורד יושבת
            # ביניהן פסקה שהאתר אינו מציג - חלון צד או סמן פריסה.
            # איחוי כזה היה מוחק תוכן של בעל הפרויקט, ולכן אינו נכתב.
            why = 'לא אותר רצף פסקאות יחיד (%d מועמדים)' % len(hits)
            if len(want) == 2 and not hits:
                at = [n for n, t in enumerate(norm_before) if t == want[0]]
                for n in at:
                    nxt = [m for m in range(n + 1, min(n + 4, len(before)))
                           if norm_before[m] == want[1]]
                    if nxt:
                        mid = [before[m]['style'] for m in range(n + 1, nxt[0])]
                        why = ('בוורד יושבת בין שתי הפסקאות פסקה שאינה מוצגת '
                               'באתר (%s). האיחוי מוצג באתר ואינו נכתב לוורד, '
                               'כדי שלא יימחק תוכן' % ', '.join(mid))
                        break
            missed.append((op, why))
            continue
        if op.get('kind') == 'pins' and len(res) == 2:
            # פסקה חדשה: הפסקה הקיימת נשארת בנוסחה, ולכן היא מאותרת גם אחרי שהחדשה
            # כבר בוורד. אם הפסקה הסמוכה כבר נושאת את הנוסח החדש - לא מוסיפים עוד
            # אחת (11.10.2026: הרצה כל עשר דקות הוסיפה 217 כותרות זהות לבכורות).
            before_new = op.get('where') == 'before'
            j = hits[0] - 1 if before_new else hits[0] + 1
            new_n = _nw(res[0] if before_new else res[1])
            if 0 <= j < len(norm_before) and norm_before[j] == new_n:
                log('   כבר בוורד (לא נוספה פסקה): ' + new_n[:40])
                continue
        plan.append((hits[0], op, res))
    if not plan:
        return {'applied': 0, 'missed': missed, 'backup': None, 'verified': True}

    # הנוסחים הצפויים אחרי הפעולה. ההמרה מכבדת סימן-פסקה שנמחק במעקב
    # ומאחדת את שתי הפסקאות כבר עתה - נמדד. לכן איחוי גורע פסקה בדיוק
    # כשם שפיצול מוסיף אחת, והאתר יראה את השינוי מיד.
    want_after = list(norm_before)
    for i, op, res in sorted(plan, key=lambda x: -x[0]):
        want_after[i:i + len(op.get('texts') or [])] = [_nw(x) for x in res]
    if dry:
        return {'applied': len(plan), 'missed': missed, 'backup': None,
                'verified': None,
                'plan': [(i, o['kind']) for i, o, _ in plan]}

    bk = backup(path, masechet)
    log('גיבוי: ' + bk)
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    settings = z.read('word/settings.xml')
    try:
        sty_ids = _style_ids(z.read('word/styles.xml'))
    except KeyError:
        sty_ids = {}
    z.close()
    counter = [9500]

    def nextid():
        counter[0] += 1
        return counter[0]

    when = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    xml_ps = _paragraph_map(doc, before)
    done = 0
    # מן הסוף להתחלה: פיצול מוסיף פסקה ומזיז את כל מה שאחריה.
    for i, op, res in sorted(plan, key=lambda x: -x[0]):
        p = xml_ps.get(before[i]['i'])
        if p is None:
            missed.append((op, 'הפסקה לא נמצאה ב-XML'))
            continue
        if op['kind'] == 'pins':
            if _insert_paragraph(p, op, res, sty_ids, author, when, nextid) is None:
                missed.append((op, 'לא ניתן להוסיף פסקה כאן'))
                continue
        elif op['kind'] == 'psplit':
            # נקודת החיתוך נמדדת על הטקסט המנורמל, ומתורגמת למקומה
            # בטקסט הגולמי שבוורד.
            nm, idx = _norm_map(before[i]['text'])
            k = len(_nw(res[0]))
            at = idx[k] if k < len(idx) else len(before[i]['text'])
            if _split_paragraph(p, at, author, when, nextid) is None:
                missed.append((op, 'לא ניתן לפצל כאן'))
                continue
        else:
            _mark_para(p, 'del', author, when, nextid)
        done += 1

    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml':
                       etree.tostring(doc, xml_declaration=True, encoding='UTF-8',
                                      standalone=True),
                       'word/settings.xml': _ensure_track(settings)[0]})
    after = convert(tmp)
    got = [_nw(b['text']) for b in after]
    if got != want_after:
        os.remove(tmp)
        bad = next((n for n in range(min(len(got), len(want_after)))
                    if got[n] != want_after[n]), min(len(got), len(want_after)))
        log('האימות נכשל. הקובץ לא נגע.')
        log('   ציפינו: %r' % (want_after[bad:bad + 1],))
        log('   קיבלנו: %r' % (got[bad:bad + 1],))
        return {'applied': 0, 'missed': missed, 'backup': bk, 'verified': False}
    swap(tmp, path)
    log('נכתבו %d שינויי מבנה, ואומתו' % done)
    return {'applied': done, 'missed': missed, 'backup': bk, 'verified': True}



# ------------------------------------- מחיקת עיטור והחלפתו בכותרת (pdel / prep)
# מנה 2, 7.10.2026. העיטור (פסקת החציצה שבאה במקום ***) נמחק במעקב: כל התוכן
# שלו וסימן הפסקה. ההחלפה בכותרת היא אותה מחיקה, ובצדה פסקה חדשה בסגנון
# הכותרת (נושא או ד"ה משנה) אחרי הפסקה שלפניה. העיגון הוא הטקסט של שתי
# הפסקאות השכנות (texts=[לפני, אחרי]), לא מספר הפסקה; ורצף של כמה פסקאות
# חציצה בין שתיהן (האתר מציג אותן כעיטור אחד) נמחק כולו.

def _delete_paragraph(p, author, when, nextid):
    """מוחק פסקה במעקב: כל ריצה חיה נעטפת ב-w:del, וסימן הפסקה מסומן כנמחק."""
    for pos, txt, r in _runs_of(p):
        parent = r.getparent()
        # ריצה בתוך הוספה-במעקב (w:ins) נמחקת כמו שוורד עצמו עושה: w:del בתוך ה-w:ins.
        # כל מבנה אחר (מחיקה קיימת, העברה) - לא נוגעים.
        if parent.tag not in (W + 'p', W + 'ins'):
            return False
        idx = list(parent).index(r)
        d = etree.Element(W + 'del')
        d.set(W + 'id', str(nextid()))
        d.set(W + 'author', author)
        d.set(W + 'date', when)
        d.append(_mkrun(txt, _rpr(r), deleted=True))
        parent.remove(r)
        parent.insert(idx, d)
    _mark_para(p, 'del', author, when, nextid)
    return True


def _apply_deco(path, ops, author, masechet, log=print, dry=False):
    from styles_map import role_of
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    before = convert(path)
    nb = [_nw(b['text']) for b in before]
    role = [role_of(b) for b in before]
    hz = [r == 'hatz' for r in role]
    # בלוקים שהאתר אינו מציג כפריט טקסט (ריהוט עמוד, חלונות כותרת, ציוני דף): שקופים לעיגון
    clear = [r in ('skip', 'anchor', 'daf') for r in role]

    plan, missed = [], []
    for op in ops:
        t = op.get('texts') or []
        if len(t) != 2:
            missed.append((op, 'עיגון העיטור דורש את שתי הפסקאות השכנות'))
            continue
        w0, w1 = _nw(t[0]), _nw(t[1])
        hits = []
        for i in range(len(before)):
            if hz[i] or clear[i]:
                continue
            if w0 and nb[i] != w0:
                continue
            if not w0 and i != 0 and any(not (hz[k] or clear[k]) for k in range(i)):
                continue
            j, span = i + 1, []
            while j < len(before) and (hz[j] or clear[j]):
                if hz[j]:
                    span.append(j)
                j += 1
            if not span:
                continue
            if (w1 and (j >= len(before) or nb[j] != w1)) or (not w1 and j < len(before)):
                continue
            hits.append((i, span))
        if len(hits) != 1:
            missed.append((op, 'לא אותר עיטור יחיד בין שתי הפסקאות (%d מועמדים)' % len(hits)))
            continue
        plan.append((hits[0][0], hits[0][1], op))
    if not plan:
        return {'applied': 0, 'missed': missed, 'backup': None, 'verified': True}

    gone = set()
    for i, span, op in plan:
        gone.update(span)
    want_after = []
    for n, b in enumerate(before):
        for i, span, op in plan:
            if op['kind'] == 'prep' and n == i:
                want_after.append(nb[n])
                want_after.append(_nw((op.get('res') or [''])[0]))
                break
        else:
            if n not in gone:
                want_after.append(nb[n])
    if dry:
        return {'applied': len(plan), 'missed': missed, 'backup': None, 'verified': None,
                'plan': [(i, o['kind']) for i, _, o in plan]}

    bk = backup(path, masechet)
    log('גיבוי: ' + bk)
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    settings = z.read('word/settings.xml')
    try:
        sty_ids = _style_ids(z.read('word/styles.xml'))
    except KeyError:
        sty_ids = {}
    z.close()
    counter = [9700]

    def nextid():
        counter[0] += 1
        return counter[0]

    when = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    xml_ps = _paragraph_map(doc, before)
    done = 0
    for i, span, op in sorted(plan, key=lambda x: -x[0]):
        ok = True
        for j in span:
            p = xml_ps.get(before[j]['i'])
            if p is None or not _delete_paragraph(p, author, when, nextid):
                ok = False
                break
        if not ok:
            missed.append((op, 'לא ניתן למחוק את העיטור כאן (שינוי מעקב קיים או פסקה חסרה)'))
            continue
        if op['kind'] == 'prep':
            pp = xml_ps.get(before[i]['i'])
            new_text = (op.get('res') or [''])[0]
            if pp is None or _insert_paragraph(pp, {'where': 'after', 'style': op.get('style') or ''},
                                              [nb[i], new_text], sty_ids, author, when, nextid) is None:
                missed.append((op, 'לא ניתן להוסיף את הכותרת במקום העיטור'))
                continue
        done += 1

    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml':
                       etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True),
                       'word/settings.xml': _ensure_track(settings)[0]})
    after = convert(tmp)
    got = [_nw(b['text']) for b in after]
    if got != want_after:
        os.remove(tmp)
        log('האימות נכשל. הקובץ לא נגע.')
        return {'applied': 0, 'missed': missed, 'backup': bk, 'verified': False}
    swap(tmp, path)
    log('נכתבו %d שינויי עיטור, ואומתו' % done)
    return {'applied': done, 'missed': missed, 'backup': bk, 'verified': True}


# ------------------------------------- מחיקת כותרת צד שלמה (pdelwin, 8.11.2026)
# באתר: עריכת טקסט של חלון הכותרת (u<N>.0 / u<N>.w) לנוסח ריק - "כותרת הצד נמחקת"
# בסקירה (כותרת נושא נכנסה מעליה), או מחיקה ידנית של כל הכותרת בעורך.
# כתיקון טקסט רגיל היא נכשלה תמיד באימות: הטקסט נמחק, הפסקה התרוקנה ונעלמה מן
# ההמרה, ומספר הפסקאות "השתנה". כאן הפסקה נמחקת כולה במעקב, כמו עיטור.
# op: {kind: pdelwin, texts: [נוסח הכותרת], after: תחילת השורה שאחריה, daf}

def _apply_delwin(path, ops, author, masechet, log=print, dry=False):
    from styles_map import role_of
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    before = convert(path)
    nb = [_nw(b['text']) for b in before]
    role = [role_of(b) for b in before]

    def next_body(i):
        j = i + 1
        while j < len(before) and role[j] in ('anchor', 'skip', 'daf'):
            j += 1
        return nb[j] if j < len(before) else ''

    plan, missed = [], []
    for op in ops:
        w = _nw((op.get('texts') or [''])[0])
        if not w:
            missed.append((op, 'אין נוסח כותרת למחיקה'))
            continue
        cands = [i for i in range(len(before)) if role[i] == 'anchor' and nb[i] == w]
        k0 = hagaha.daf_key(op.get('daf')) if op.get('daf') else None
        if len(cands) > 1 and k0 is not None:
            near = [i for i in cands if hagaha.daf_key(before[i].get('daf')) is not None
                    and abs(hagaha.daf_key(before[i]['daf']) - k0) <= 1]
            cands = near or cands
        aw = _nw(op.get('after') or '')
        if len(cands) > 1 and aw:
            cands = [i for i in cands if next_body(i).startswith(aw)] or cands
        if not cands:
            missed.append((op, 'כותרת הצד אינה בוורד (אולי כבר נמחקה, או שנוסחה שונה)'))
            continue
        if len(cands) != 1:
            missed.append((op, 'לא אותרה כותרת צד יחידה למחיקה (%d מועמדים)' % len(cands)))
            continue
        plan.append((cands[0], op))
    if not plan:
        return {'applied': 0, 'missed': missed, 'backup': None, 'verified': True}
    gone = {i for i, _ in plan}
    want_after = [t for n, t in enumerate(nb) if n not in gone]
    if dry:
        return {'applied': len(plan), 'missed': missed, 'backup': None, 'verified': None,
                'plan': [(i, o['kind']) for i, o in plan]}

    bk = backup(path, masechet)
    log('גיבוי: ' + bk)
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    settings = z.read('word/settings.xml')
    z.close()
    counter = [9800]

    def nextid():
        counter[0] += 1
        return counter[0]

    when = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    xml_ps = _paragraph_map(doc, before)
    done = 0
    for i, op in sorted(plan, key=lambda x: -x[0]):
        p = xml_ps.get(before[i]['i'])
        if p is None or not _delete_paragraph(p, author, when, nextid):
            missed.append((op, 'לא ניתן למחוק את כותרת הצד כאן (שינוי מעקב קיים או פסקה חסרה)'))
            want_after = None
            continue
        done += 1
    if want_after is None or not done:
        return {'applied': 0, 'missed': missed, 'backup': bk, 'verified': True}

    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml':
                       etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True),
                       'word/settings.xml': _ensure_track(settings)[0]})
    after = convert(tmp)
    got = [_nw(b['text']) for b in after]
    if got != want_after:
        os.remove(tmp)
        log('האימות נכשל. הקובץ לא נגע.')
        return {'applied': 0, 'missed': missed, 'backup': bk, 'verified': False}
    swap(tmp, path)
    log('נמחקו %d כותרות צד, ואומתו' % done)
    return {'applied': done, 'missed': missed, 'backup': bk, 'verified': True}


# ------------------------------------- כותרת צד: Ctrl+נקודה (pside / punside)

def apply_struct(path, ops, author, masechet, log=print, dry=False):
    """מפצל לפי סוג: פיצול ואיחוי בפונקציה הישנה, כותרת צד בחדשה.
    סוג לא מוכר אינו נופל לאיחוי - הוא נספר כלא-הוחל."""
    hs = [o for o in ops if o.get('kind') == 'phsplit']
    old = [o for o in ops if o.get('kind') in ('psplit', 'pmerge', 'pins')]
    side = [o for o in ops if o.get('kind') in ('pside', 'punside')]
    deco = [o for o in ops if o.get('kind') in ('pdel', 'prep')]
    usm = [o for o in ops if o.get('kind') == 'pusm']
    delwin = [o for o in ops if o.get('kind') == 'pdelwin']
    rest = [o for o in ops if o not in old and o not in side and o not in hs and o not in deco
            and o not in usm and o not in delwin]
    out = {'applied': 0, 'missed': [(o, 'סוג שינוי מבנה לא מוכר') for o in rest],
           'backup': None, 'verified': True}
    # כותרת בשתיים: קודם הפיצול (הפסקה השנייה יורשת את סגנון הכותרת), ואחריו
    # שינוי סגנון הפסקה השנייה לגוף. הכול במעקב, ואומת בכל שלב.
    for o in hs:
        r = _apply_split_merge(path, [dict(o, kind='psplit')], author, masechet, log=log, dry=dry)
        out['applied'] += r.get('applied') or 0
        out['missed'] += r.get('missed') or []
        out['backup'] = out['backup'] or r.get('backup')
        if r.get('verified') is False:
            out['verified'] = False
        if 'plan' in r:
            out.setdefault('plan', []).extend(r['plan'])
        if dry or not r.get('applied') or not (o.get('res') or [''])[1:]:
            continue
        if not o.get('style'):
            out['missed'].append(({'kind': 'pstyle', 'style': ''},
                                  'הפסקה השנייה נשארה בסגנון הכותרת: אין שם סגנון גוף בקובץ'))
            continue
        r2 = apply(path, [{'kind': 'pstyle', 'daf': o.get('daf', ''), 'context': o['res'][1],
                           'style': o['style']}], author, masechet, log=log)
        out['missed'] += r2.get('missed') or []
        if r2.get('verified') is False:
            out['verified'] = False
    for fn, batch in ((_apply_split_merge, old), (_apply_side, side), (_apply_deco, deco), (_apply_usm, usm),
                      (_apply_delwin, delwin)):
        if not batch:
            continue
        r = fn(path, batch, author, masechet, log=log, dry=dry)
        out['applied'] += r.get('applied') or 0
        out['missed'] += r.get('missed') or []
        out['backup'] = out['backup'] or r.get('backup')
        if r.get('verified') is False:
            out['verified'] = False
        if 'plan' in r:
            out.setdefault('plan', []).extend(r['plan'])
    return out


def _common_style(blocks, pred):
    from collections import Counter
    c = Counter(b['style'] for b in blocks if pred(b['style']))
    return c.most_common(1)[0][0] if c else None


def _apply_side(path, ops, author, masechet, log=print, dry=False):
    """כותרת צד. pside: res=[נוסח הגוף, נוסח החלון], cut=[היסט, אורך] בתוך
    הנוסח שהיה. פסקה שכולה הופכת לחלון בשינוי סגנון; אחרת נוספת פסקת חלון
    לפניה, והמילה נמחקת מן הגוף - הכול במעקב. punside: חלון חוזר לגוף
    בשינוי סגנון."""
    from styles_map import ROLE
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    if not dry:
        heal_dup_windows(path, author, masechet, log=log)
    before = convert(path)
    norm_before = [_nw(b['text']) for b in before]
    win_style = _common_style(before, lambda s: ROLE.get(s) == 'anchor' and s == 'חלון 3') \
        or _common_style(before, lambda s: ROLE.get(s) == 'anchor')
    body_default = _common_style(before, lambda s: ROLE.get(s, 'body') == 'body') or 'Normal'
    plan, missed = [], []
    for op in ops:
        want = [_nw(x) for x in (op.get('texts') or [])]
        res = op.get('res') or []
        if not want or not res:
            missed.append((op, 'רשומה חסרה'))
            continue
        if op['kind'] == 'pside':
            hits = [i for i in range(len(before)) if norm_before[i] == want[0]
                    and ROLE.get(before[i]['style'], 'body').startswith('body')]
            if len(hits) != 1:
                missed.append((op, 'לא אותרה פסקה יחידה (%d מועמדים)' % len(hits)))
                continue
            # כבר בוורד (5.11.2026): כותרת חדשה מעל פסקה שלא השתנתה - הפסקה עדיין
            # מאותרת אחרי ההחלה, ולכן בלי בדיקה זו הכותרת נכפלה בכל קליטה
            h0 = hits[0]
            if (len(res) > 1 and _nw(res[0]) == want[0] and h0 > 0
                    and ROLE.get(before[h0 - 1]['style']) == 'anchor'
                    and norm_before[h0 - 1] == _nw(res[1])):
                continue
            # 7.11.2026: גם כשהכותרת יושבת בערימת הכותרות שמעל (לא הראשונה), או
            # כשהיא כבר שורת גוף ממש מעל (unside החזיר אותה לגוף) - אין להוסיף שוב.
            # בלי זה נוצר "ה"ק:" כותרת ואותה שורה בגוף (כתובות יא:).
            if len(res) > 1 and _nw(res[0]) == want[0] and h0 > 0:
                win_n = _nw(res[1])
                j = h0 - 1
                seen = False
                while j >= 0 and ROLE.get(before[j]['style']) == 'anchor':
                    if norm_before[j] == win_n:
                        seen = True
                        break
                    j -= 1
                if seen or norm_before[h0 - 1] == win_n:
                    continue
            if not win_style:
                missed.append((op, 'אין בקובץ סגנון חלון'))
                continue
            plan.append((hits[0], op))
        else:
            nxt = want[1] if len(want) > 1 else ''
            hits = [i for i in range(len(before) - 1)
                    if norm_before[i] == want[0] and ROLE.get(before[i]['style']) == 'anchor'
                    and (not nxt or norm_before[i + 1] == nxt)]
            if len(hits) != 1:
                missed.append((op, 'לא אותר חלון יחיד (%d מועמדים)' % len(hits)))
                continue
            plan.append((hits[0], op))
    if not plan:
        return {'applied': 0, 'missed': missed, 'backup': None, 'verified': True}

    want_after = list(norm_before)
    want_style = {}
    for i, op in sorted(plan, key=lambda x: -x[0]):
        res = op.get('res') or []
        if op['kind'] == 'pside':
            body_t, win_t = _nw(res[0]), _nw(res[1])
            if body_t:
                want_after[i:i + 1] = [win_t, body_t]
            else:
                want_style[i] = win_style
        else:
            nxt_i = i + 1
            want_style[i] = (before[nxt_i]['style']
                             if ROLE.get(before[nxt_i]['style'], 'body').startswith('body')
                             else body_default)
    if dry:
        return {'applied': len(plan), 'missed': missed, 'backup': None, 'verified': None,
                'plan': [(i, o['kind']) for i, o in plan]}

    bk = backup(path, masechet)
    log('גיבוי: ' + bk)
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    settings = z.read('word/settings.xml')
    sids = _style_ids(z.read('word/styles.xml'))
    z.close()
    counter = [9800]

    def nextid():
        counter[0] += 1
        return counter[0]

    when = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    xml_ps = _paragraph_map(doc, before)
    done = 0
    for i, op in sorted(plan, key=lambda x: -x[0]):
        p = xml_ps.get(before[i]['i'])
        if p is None:
            missed.append((op, 'הפסקה לא נמצאה ב-XML'))
            continue
        res = op.get('res') or []
        if op['kind'] == 'punside':
            sid = sids.get(want_style[i])
            if not sid or not _set_pstyle(p, sid[0], author, when, nextid):
                missed.append((op, 'לא ניתן להחליף סגנון'))
                continue
            done += 1
            continue
        sid = sids.get(win_style)
        if not sid:
            missed.append((op, 'סגנון החלון חסר בקובץ'))
            continue
        if not _nw(res[0]):
            if not _set_pstyle(p, sid[0], author, when, nextid):
                missed.append((op, 'לא ניתן להחליף סגנון'))
                continue
            done += 1
            continue
        cut = op.get('cut') or [0, 0]
        if cut[1]:
            nm, idx = _norm_map(before[i]['text'])
            if cut[0] + cut[1] > len(idx):
                missed.append((op, 'חיתוך מחוץ לפסקה'))
                continue
            lo, hi = idx[cut[0]], idx[cut[0] + cut[1] - 1] + 1
            runs = _runs_of(p)
            full = ''.join(t for _, t, _ in runs)
            if full != before[i]['text'] or not _replace_in_paragraph(
                    p, full[lo:hi], '', author, when, nextid, at=lo):
                missed.append((op, 'לא ניתן למחוק את המילה במעקב'))
                continue
        np_ = etree.Element(W + 'p')
        ppr = etree.SubElement(np_, W + 'pPr')
        ps_ = etree.SubElement(ppr, W + 'pStyle')
        ps_.set(W + 'val', sid[0])
        _mark_para(np_, 'ins', author, when, nextid)
        ins = _mark(etree.Element(W + 'ins'), author, when, nextid)
        ins.append(_mkrun(op['res'][1], None))
        np_.append(ins)
        # לפני ראש השרשרת: פסקה שאוחתה במעקב היא אחת, והחלון אינו נכנס לתוכה
        _chain(p)[0].addprevious(np_)
        done += 1

    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml':
                       etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True),
                       'word/settings.xml': _ensure_track(settings)[0]})
    after = convert(tmp)
    got = [_nw(b['text']) for b in after]
    bad = None
    if got != want_after:
        bad = 'נוסח'
    else:
        for i, st in want_style.items():
            # אינדקס הפסקה בקובץ החדש: זז רק בפסקאות שנוספו לפניה
            shift = sum(1 for j, o in plan if j < i and o['kind'] == 'pside' and _nw((o.get('res') or [''])[0]))
            if after[i + shift]['style'] != st:
                bad = 'סגנון'
                break
    if bad:
        os.remove(tmp)
        log('האימות נכשל (%s). הקובץ לא נגע.' % bad)
        return {'applied': 0, 'missed': missed, 'backup': bk, 'verified': False}
    swap(tmp, path)
    log('נכתבו %d שינויי כותרת-צד, ואומתו' % done)
    return {'applied': done, 'missed': missed, 'backup': bk, 'verified': True}


def heal_dup_windows(path, author, masechet, log=print):
    """ריפוי (5.11.2026): כותרת צד שנכפלה בקליטות חוזרות - פסקת חלון זהה לחלון
    שמעליה, שכולה הוספה במעקב שלא אושרה עדיין, מוסרת (דחיית ההוספה בלבד; דבר
    שכתב בעל הפרויקט אינו נוגע). אימות נוסח לפני ההחלפה."""
    from styles_map import ROLE
    before = convert(path)
    nb = [_nw(b['text']) for b in before]
    an = lambda j: ROLE.get(before[j]['style']) == 'anchor'
    dups = [j for j in range(1, len(before)) if nb[j] and nb[j] == nb[j - 1] and an(j) and an(j - 1)]
    if not dups:
        return 0
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    z.close()
    xml_ps = _paragraph_map(doc, before)
    gone = []
    for j in dups:
        p = xml_ps.get(before[j]['i'])
        if p is None or p.find('w:pPr/w:rPr/w:ins', ns) is None:
            continue
        runs = list(p.iter(W + 'r'))
        if not runs or any(r.getparent().tag != W + 'ins' for r in runs):
            continue
        p.getparent().remove(p)
        gone.append(j)
    if not gone:
        return 0
    want = [t for k, t in enumerate(nb) if k not in gone]
    bk = backup(path, masechet)
    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml':
                       etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)})
    if [_nw(b['text']) for b in convert(tmp)] != want:
        os.remove(tmp)
        log('ריפוי כותרות כפולות: האימות נכשל, הקובץ לא נגע')
        return 0
    swap(tmp, path)
    log('ריפוי: הוסרו %d כותרות צד כפולות (גיבוי: %s)' % (len(gone), bk))
    return len(gone)


# ------------------------------------- Delete על שורה שיש לה כותרת צד (pusm, 25.10.2026)
# באתר: כותרת הצד של השורה הבאה נמחקת, והשורה מתאחה לקודמת. בוורד, כמו שהיה
# נעשה ביד: פסקאות הכותרת שנמחקו (side) נמחקות במעקב; כל פסקה אחרת שביניהן
# (ציון "דף בצד", "משנה בצד", כותרת "גופא" שנשארה, סמן פריסה) אינה נמחקת לעולם -
# היא עוברת במעקב אל לפני הפסקה העליונה (where=down) או אל אחרי התחתונה (up),
# כמו באתר; וסימן הפסקה העליונה נמחק (איחוי). העיגון: נוסח שתי הפסקאות.

def _clone_as_ins(p, author, when, nextid):
    """עותק של פסקה כהוספה במעקב (חציו השני של העברה). פסקה שיש בה כבר שינוי
    מעקב אינה מועתקת: וורד גובר, והאיחוי נשאר באתר."""
    import copy
    c = copy.deepcopy(p)
    if c.find('.//' + W + 'ins') is not None or c.find('.//' + W + 'del') is not None:
        return None
    for b in c.findall('.//' + W + 'bookmarkStart') + c.findall('.//' + W + 'bookmarkEnd'):
        b.getparent().remove(b)
    for a in list(c.attrib):
        if a.endswith('}paraId') or a.endswith('}textId'):
            del c.attrib[a]
    for r in [x for x in c if x.tag == W + 'r']:
        idx = list(c).index(r)
        ins = _mark(etree.Element(W + 'ins'), author, when, nextid)
        c.remove(r)
        ins.append(r)
        c.insert(idx, ins)
    _mark_para(c, 'ins', author, when, nextid)
    return c


def _apply_usm(path, ops, author, masechet, log=print, dry=False):
    from styles_map import role_of
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    before = convert(path)
    # הפסקה שבה ההמרה פולטת כל גוש (כשהמחבר כבר איחה במעקב, זו האחרונה בשרשרת):
    # את סימן הפסקה שלה מוחקים, ולא את של הראשונה - שכבר מחוק
    pmap = dict(convert.last.get('pmap') or {})
    nb = [_nw(b['text']) for b in before]
    role = [role_of(b) for b in before]
    body = lambda n: role[n].startswith('body') or role[n] == 'mishna'
    # בין שתי הפסקאות מותר רק מה שהאתר אינו מציג כשורה: חלון, ציון דף, ריהוט, ריק
    between = lambda n: role[n] in ('anchor', 'daf', 'skip') or (not nb[n] and not body(n))
    plan, missed = [], []
    for op in ops:
        t = op.get('texts') or []
        if len(t) < 2 or not op.get('res'):
            missed.append((op, 'רשומה חסרה'))
            continue
        w0, w1 = _nw(t[0]), _nw(t[1])
        side = [_nw(x) for x in (op.get('side') or [])]
        hits = []
        for i in range(len(before)):
            if nb[i] != w0 or not body(i):
                continue
            j = i + 1
            while j < len(before) and between(j):
                j += 1
            if j >= len(before) or nb[j] != w1 or not body(j):
                continue
            mids = list(range(i + 1, j))
            dels, ok = [], True
            for s in side:
                c = [m for m in mids if role[m] == 'anchor' and nb[m] == s and m not in dels]
                if not c:
                    ok = False
                    break
                dels.append(c[-1])                  # הקרובה לפסקה
            if ok:
                hits.append((i, j, dels, [m for m in mids if m not in dels]))
        if len(hits) != 1:
            missed.append((op, 'לא אותר זוג פסקאות יחיד עם הכותרת שנמחקה (%d מועמדים)' % len(hits)))
            continue
        plan.append(hits[0] + (op,))
    if not plan:
        return {'applied': 0, 'missed': missed, 'backup': None, 'verified': True}

    want_after, n = [], 0
    starts = {x[0]: x for x in plan}
    while n < len(before):
        if n in starts:
            i, j, dels, moves, op = starts[n]
            mv = [nb[m] for m in moves]
            merged = [_nw((op.get('res') or [''])[0])]
            want_after += (mv + merged) if op.get('where') == 'down' else (merged + mv)
            n = j + 1
            continue
        want_after.append(nb[n])
        n += 1
    if dry:
        return {'applied': len(plan), 'missed': missed, 'backup': None, 'verified': None,
                'plan': [(x[0], 'pusm') for x in plan]}

    bk = backup(path, masechet)
    log('גיבוי: ' + bk)
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    settings = z.read('word/settings.xml')
    z.close()
    counter = [9900]

    def nextid():
        counter[0] += 1
        return counter[0]

    when = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    body_ps = doc.find(W + 'body').findall(W + 'p')
    emit = lambda n: body_ps[pmap[n]] if n in pmap and pmap[n] < len(body_ps) else None
    done = 0
    for i, j, dels, moves, op in sorted(plan, key=lambda x: -x[0]):
        pi_, pj = emit(i), emit(j)
        mp = {m: emit(m) for m in dels + moves}
        if pi_ is None or pj is None or any(v is None for v in mp.values()):
            missed.append((op, 'הפסקה לא נמצאה ב-XML'))
            continue
        clones = [_clone_as_ins(mp[m], author, when, nextid) for m in moves]
        if any(c is None for c in clones):
            missed.append((op, 'בין השורות יש פסקה עם שינוי מעקב שטרם התקבל; וורד גובר'))
            continue
        if not all(_delete_paragraph(mp[m], author, when, nextid) for m in dels + moves):
            missed.append((op, 'לא ניתן למחוק כאן במעקב (שינוי מעקב קיים)'))
            continue
        # פסקה שתוכנה כבר מחוק במעקב (ולכן ההמרה אינה רואה אותה) יושבת לפעמים בין
        # השתיים, וסימנה החי עוצר את האיחוי: גם סימנה נמחק. אין בה טקסט חי.
        for pn in range(pmap[i] + 1, pmap[j]):
            q = body_ps[pn]
            if q not in mp.values() and not ''.join(t for _, t, _ in _runs_of(q)).strip():
                _mark_para(q, 'del', author, when, nextid)
        if op.get('where') == 'down':
            for c in clones:
                pi_.addprevious(c)
        else:
            for c in reversed(clones):
                pj.addnext(c)
        # האתר מוסיף רווח בנקודת החיבור כשאין: כאן הוא רווח שנוסף במעקב בסוף העליונה
        t0, t1 = before[i]['text'], before[j]['text']
        if (_nw((op.get('res') or [''])[0]) == _nw(t0 + ' ' + t1) and _nw(t0 + t1) != _nw(t0 + ' ' + t1)):
            runs = _runs_of(pi_)
            sp = _mark(etree.Element(W + 'ins'), author, when, nextid)
            sp.append(_mkrun(' ', _rpr(runs[-1][2]) if runs else None))
            pi_.append(sp)
        _mark_para(pi_, 'del', author, when, nextid)
        done += 1

    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml':
                       etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True),
                       'word/settings.xml': _ensure_track(settings)[0]})
    after = convert(tmp)
    got = [_nw(b['text']) for b in after]
    if got != want_after:
        os.remove(tmp)
        bad = next((k for k in range(min(len(got), len(want_after))) if got[k] != want_after[k]),
                   min(len(got), len(want_after)))
        log('האימות נכשל. הקובץ לא נגע.')
        log('   ציפינו: %r' % (want_after[bad:bad + 2],))
        log('   קיבלנו: %r' % (got[bad:bad + 2],))
        return {'applied': 0, 'missed': missed, 'backup': bk, 'verified': False}
    swap(tmp, path)
    log('נכתבו %d מחיקות כותרת-צד עם איחוי, ואומתו' % done)
    return {'applied': done, 'missed': missed, 'backup': bk, 'verified': True}


# ------------------------------------------------ השתלת הגהה ממסמך אחר

def _anc_marks(r):
    """מחבר ההוספה ומחבר המחיקה העוטפים קטע-תו (או None)."""
    ins = dele = None
    e = r.getparent()
    while e is not None and e.tag != W + 'p':
        if e.tag == W + 'ins':
            ins = e.get(W + 'author')
        elif e.tag == W + 'del':
            dele = e.get(W + 'author')
        e = e.getparent()
    return ins, dele


def _ptext(p, author, mode):
    """mode X: הנוסח אחרי קבלת כל השינויים. mode A: הנוסח שלפני שינוייו של
    author (שלו נדחים, של אחרים מתקבלים)."""
    out = []
    for r in p.iter(W + 'r'):
        ins, dele = _anc_marks(r)
        if mode == 'X':
            if dele:
                continue
        else:
            if ins == author or (dele and dele != author):
                continue
        for x in r:
            if x.tag in (W + 't', W + 'delText'):
                out.append(x.text or '')
            elif x.tag == W + 'tab':
                out.append('\t')
    return ''.join(out)


def _pmark(p):
    rp = p.find('w:pPr/w:rPr', ns)
    if rp is None:
        return None, None
    i, d = rp.find('w:ins', ns), rp.find('w:del', ns)
    return (i.get(W + 'author') if i is not None else None,
            d.get(W + 'author') if d is not None else None)


def _touched(p, author):
    for r in p.iter(W + 'r'):
        ins, dele = _anc_marks(r)
        if ins == author or dele == author:
            return True
    mi, md = _pmark(p)
    return mi == author or md == author


def _others_sig(ps, author):
    sig = []
    for p in ps:
        for el in p.iter(W + 'ins', W + 'del'):
            if el.get(W + 'author') != author and el.getparent().tag != W + 'rPr':
                sig.append((etree.QName(el).localname, el.get(W + 'author'),
                            ''.join(el.itertext())))
    return sig


def _clean_ins_text(t):
    t = t.replace('\u00a0', ' ')
    t = re.sub(r' {2,}', ' ', t)
    t = re.sub(r' +([,.:;)\]])', r'\1', t)
    return t


def _normalize_ins(p, author):
    """טקסט שנוסף: רווחים מתוקנים, ועיצוב הסביבה במקום העיצוב של הכותב."""
    for ins in list(p.iter(W + 'ins')):
        if ins.get(W + 'author') != author or ins.getparent().tag == W + 'rPr':
            continue
        runs = ins.findall('w:r', ns)
        # סביבה: הקטע החי הקרוב ביותר שאינו בתוך שינוי של הכותב
        base = None
        prev = ins.getprevious()
        while prev is not None and base is None:
            if prev.tag == W + 'r':
                base = prev
            prev = prev.getprevious()
        if base is None:
            nxt = ins.getnext()
            while nxt is not None and base is None:
                if nxt.tag == W + 'r':
                    base = nxt
                nxt = nxt.getnext()
        for r in runs:
            for t in r.findall('w:t', ns):
                t.text = _clean_ins_text(t.text or '')
                t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            old = r.find('w:rPr', ns)
            if old is not None:
                r.remove(old)
            if base is not None and base.find('w:rPr', ns) is not None:
                rp = etree.fromstring(etree.tostring(base.find('w:rPr', ns)))
                for ch in rp.findall('w:rPrChange', ns):
                    rp.remove(ch)
                r.insert(0, rp)


def _strip_map(t):
    """הטקסט בלי רווחים, ולכל תו בו מיקומו בטקסט המקורי."""
    out, idx = [], []
    for i, ch in enumerate(t):
        if not ch.isspace() and ch != '\u00a0':
            out.append(ch)
            idx.append(i)
    return ''.join(out), idx


def _fuzzy_spans(A, B, main_full):
    """שינוייו של הכותב (A -> B) כהחלפות על הטקסט הגולמי של הפסקה בקובץ
    הראשי, בהשוואה שאינה רגישה לרווחים. מחזיר [(lo, hi, repl)] או None."""
    import difflib
    As, Ai = _strip_map(A)
    Bs, Bi = _strip_map(B)
    Ms, Mi = _strip_map(main_full)
    if not As or difflib.SequenceMatcher(None, As, Ms, autojunk=False).ratio() < 0.85:
        return None
    # מיפוי מיקום ב-As למיקום ב-Ms
    amap = {}
    for blk in difflib.SequenceMatcher(None, As, Ms, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            amap[blk.a + k] = blk.b + k
    spans = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, As, Bs, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        # הטקסט החדש כפי שנכתב (כולל רווחים פנימיים)
        if j2 > j1:
            repl = B[Bi[j1]:Bi[j2 - 1] + 1]
        else:
            repl = ''
        if i2 > i1:
            if any(k not in amap for k in range(i1, i2)):
                return None
            ms, me = amap[i1], amap[i2 - 1]
            if me - ms != i2 - i1 - 1:
                return None
            lo, hi = Mi[ms], Mi[me] + 1
        else:
            k = i1
            if k not in amap and k > 0 and (k - 1) in amap:
                lo = hi = Mi[amap[k - 1]] + 1
            elif k in amap:
                lo = hi = Mi[amap[k]]
            else:
                return None
        spans.append((lo, hi, repl))
    return spans


def apply_transplant(path, src, author, masechet, log=print, dry=False):
    """משתיל את שינויי המעקב של author ממסמך src אל path, ברמת ה-XML.

    פסקה (או קבוצת פסקאות שפוצלו) ש-author נגע בה, ושנוסחה הבסיסי זהה
    לפסקה בקובץ הראשי, מוחלפת בעותק שלה עם סימוני המעקב. פסקה בודדת
    שהקובץ הראשי השתנה בה מאז (רווחים, סימון של מחבר אחר) מקבלת את
    שינוייו כהחלפות מינימליות במעקב. שינוי עיצוב בלבד אינו עובר, וכל מה
    שלא אותר בוודאות אינו מוחל ומדווח."""
    import difflib
    from copy import deepcopy
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    zs = zipfile.ZipFile(src)
    sdoc = etree.fromstring(zs.read('word/document.xml'))
    zs.close()
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    settings = z.read('word/settings.xml')
    z.close()
    HP = list(sdoc.find('w:body', ns).iter(W + 'p'))
    MP = list(doc.find('w:body', ns).iter(W + 'p'))
    groups, i = [], 0
    while i < len(HP):
        j = i
        while j + 1 < len(HP) and _pmark(HP[j])[0] == author:
            j += 1
        groups.append((i, j))
        i = j + 1
    key = lambda t: re.sub(r'\s+', '', (t or '').replace('\u00a0', ''))
    norm = lambda t: re.sub(r'\s+', ' ', (t or '').replace('\u00a0', ' ')).strip()
    her = [key(''.join(_ptext(HP[k], author, 'A') for k in range(a, b + 1))) for a, b in groups]
    mine = [key(_ptext(p, author, 'X')) for p in MP]
    sm = difflib.SequenceMatcher(None, her, mine, autojunk=False)
    gmap = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            gmap[blk.a + k] = blk.b + k
    mine_set = {}
    for n, t in enumerate(mine):
        mine_set.setdefault(t, []).append(n)
    rep = {'touched': 0, 'applied': 0, 'fuzzy_applied': 0, 'already': 0, 'conflicts': [],
           'ws_only': 0, 'unfound': [], 'fuzzy_skipped': [], 'ins': 0, 'del': 0}
    plan, fuzzy = [], []
    for gi, (a, b) in enumerate(groups):
        ps = HP[a:b + 1]
        if not any(_touched(p, author) for p in ps):
            continue
        rep['touched'] += 1
        A = her[gi]
        Bfull = ''.join(_ptext(p, author, 'X') for p in ps)
        B = key(Bfull)
        if A == B and len(ps) == 1 and _pmark(ps[0]) == (None, None):
            rep['ws_only'] += 1
            continue
        m = gmap.get(gi)
        lo = max((x for x in gmap if x < gi), default=None)
        hi = min((x for x in gmap if x > gi), default=None)
        if m is None and lo is not None and hi is not None:
            cand = gmap[lo] + (gi - lo)
            if gmap[hi] - cand == hi - gi and cand < len(mine) and mine[cand] == A:
                m = cand
        if m is None and A and len(mine_set.get(A, [])) == 1:
            m = mine_set[A][0]
        if m is not None:
            if _others_sig(ps, author) == _others_sig([MP[m]], author):
                plan.append((gi, a, b, m))
                continue
        if a == b and _pmark(ps[0]) == (None, None):
            cand = m
            if cand is None and lo is not None and hi is not None:
                c2 = gmap[lo] + (gi - lo)
                if gmap[hi] - c2 == hi - gi and c2 < len(mine):
                    cand = c2
            if cand is not None:
                fuzzy.append((gi, cand, _ptext(ps[0], author, 'A'), Bfull))
                continue
        if m is not None:
            rep['conflicts'].append((A, B, 'סימון מחבר אחר שונה'))
        elif B and B in mine_set:
            rep['already'] += 1
        else:
            rep['unfound'].append((A, B))
    expect = [norm(_ptext(p, author, 'X')) for p in MP]
    if dry:
        rep['plan'] = len(plan)
        rep['fuzzy'] = len(fuzzy)
        return rep
    if not plan and not fuzzy:
        rep['backup'] = None
        return rep
    bk = backup(path, masechet)
    log('גיבוי: ' + bk)
    mx = [int(x) for x in re.findall(r'w:id="(\d+)"', etree.tostring(doc).decode('utf8'))]
    counter = [max(mx + [9000]) + 1000]

    def nextid():
        counter[0] += 1
        return counter[0]

    when = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    new_texts = {}
    for gi, cand, A, B in fuzzy:
        M = MP[cand]
        full = ''.join(t for _, t, _ in _runs_of(M))
        spans = _fuzzy_spans(A, _clean_ins_text(B), full)
        if not spans:
            rep['fuzzy_skipped'].append((A, B))
            continue
        ok = True
        snap = deepcopy(M)
        for lo, hi, repl in sorted(spans, reverse=True):
            if lo == hi:
                if lo > 0:
                    find, r2, at = full[lo - 1:lo], full[lo - 1:lo] + repl, lo - 1
                else:
                    find, r2, at = full[:1], repl + full[:1], 0
            else:
                find, r2, at = full[lo:hi], repl, lo
            if not find or not _replace_in_paragraph(M, find, r2, author, when, nextid, at=at):
                ok = False
                break
        if not ok:
            M.getparent().replace(M, snap)
            MP[cand] = snap
            rep['fuzzy_skipped'].append((A, B))
            continue
        new_texts[cand] = [norm(_ptext(M, author, 'X'))]
        rep['fuzzy_applied'] += 1
    for gi, a, b, m in sorted(plan, key=lambda x: -x[3]):
        M = MP[m]
        parent = M.getparent()
        pos = list(parent).index(M)
        news = []
        for k in range(a, b + 1):
            c = deepcopy(HP[k])
            ppr = c.find('w:pPr', ns)
            if k == b:
                mi, md = _pmark(HP[k])
                newppr = deepcopy(M.find('w:pPr', ns)) if M.find('w:pPr', ns) is not None \
                    else etree.Element(W + 'pPr')
                if ppr is not None:
                    c.remove(ppr)
                c.insert(0, newppr)
                if md == author:
                    _mark_para(c, 'del', author, HP[k].find('w:pPr/w:rPr/w:del', ns).get(W + 'date'), nextid)
            else:
                if ppr is not None:
                    for ch in ppr.findall('w:pPrChange', ns):
                        ppr.remove(ch)
            _normalize_ins(c, author)
            for el in c.iter(W + 'ins', W + 'del', W + 'rPrChange', W + 'pPrChange'):
                el.set(W + 'id', str(nextid()))
            for el in list(c.iter(W + 'bookmarkStart', W + 'bookmarkEnd')):
                el.getparent().remove(el)
            news.append(c)
        for n, c in enumerate(news):
            parent.insert(pos + n, c)
        parent.remove(M)
        new_texts[m] = [norm(_ptext(c, author, 'X')) for c in news]
        rep['applied'] += 1
        rep['ins'] += sum(1 for c in news for e in c.iter(W + 'ins') if e.get(W + 'author') == author and e.getparent().tag != W + 'rPr')
        rep['del'] += sum(1 for c in news for e in c.iter(W + 'del') if e.get(W + 'author') == author and e.getparent().tag != W + 'rPr')
    for m in sorted(new_texts, reverse=True):
        if new_texts[m] is not None:
            expect[m:m + 1] = new_texts[m]
    if any(v is None for v in new_texts.values()):
        # החלפה חלקית בפסקה שנכשלה: אי אפשר להבטיח מה נשאר בה
        rep['verified'] = False
        rep['backup'] = bk
        log('החלפה חלקית נכשלה בפסקה. הקובץ לא נגע.')
        return rep
    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml':
                       etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True),
                       'word/settings.xml': _ensure_track(settings)[0]})
    z2 = zipfile.ZipFile(tmp)
    d2 = etree.fromstring(z2.read('word/document.xml'))
    z2.close()
    got = [norm(_ptext(p, author, 'X')) for p in d2.find('w:body', ns).iter(W + 'p')]
    ok = got == expect
    if not ok:
        bad = next((n for n in range(min(len(got), len(expect))) if got[n] != expect[n]), None)
        log('סטייה בפסקה %s: ציפינו %r קיבלנו %r' % (
            bad, (expect[bad] if bad is not None else '')[:70], (got[bad] if bad is not None else '')[:70]))
        log('אורכים: %d מול %d' % (len(got), len(expect)))
    try:
        convert(tmp)
    except Exception as e:
        ok = False
        log('ההמרה נכשלה: %s' % e)
    if not ok:
        os.remove(tmp)
        log('האימות נכשל. הקובץ לא נגע.')
        rep['verified'] = False
        rep['backup'] = bk
        return rep
    swap(tmp, path)
    rep['verified'] = True
    rep['backup'] = bk
    log('הושתלו %d קבוצות פסקאות ו-%d החלפות מינימליות, ואומתו' % (rep['applied'], rep['fuzzy_applied']))
    return rep


def _paragraph_map(doc, blocks):
    """מקשר בין מספר הפסקה שבהמרה ובין אלמנט w:p שבמסמך.

    המפה נבנית בידי ההמרה עצמה ולא משוחזרת כאן מחדש. שחזור היה מחייב
    להעתיק את כללי הדילוג, וכל שינוי בהם היה מזיז את הכתיבה בשקט
    לפסקה שכנה."""
    ps = doc.find('w:body', ns).findall('w:p', ns)
    pmap = convert.last.get('pmap') or {}
    if len(pmap) != len(blocks):
        raise Refused('מפת הפסקאות אינה תואמת את ההמרה (%d מול %d)' % (len(pmap), len(blocks)))
    return {i: ps[n] for i, n in pmap.items() if n < len(ps)}


def _diff_check(before, after, expect, want_style=None):
    """כל הבדל שאינו אחד התיקונים שאושרו הוא כישלון."""
    want_style = want_style or {}
    bad = []
    if len(before) != len(after):
        bad.append('מספר הפסקאות השתנה: %d ⟵ %d' % (len(before), len(after)))
        return bad
    for b, a in zip(before, after):
        want = b['text']
        for find, repl in expect.get(b['i'], []):
            if find not in want:
                bad.append('פסקה %d: "%s" לא נמצא בטקסט המקורי' % (b['i'], find))
                continue
            want = want.replace(find, repl, 1)
        if a['text'] != want:
            bad.append('פסקה %d שונה ממה שאושר:\n     ציפינו: %r\n     קיבלנו: %r'
                       % (b['i'], want[:90], a['text'][:90]))
        if b['style'] != a['style'] and want_style.get(b['i']) != a['style']:
            bad.append('פסקה %d: הסגנון השתנה ולא אושר (%s ⟵ %s)'
                       % (b['i'], b['style'], a['style']))
        if b['i'] in want_style and a['style'] != want_style[b['i']]:
            bad.append('פסקה %d: הסגנון לא הוחל (ציפינו %s, יש %s)'
                       % (b['i'], want_style[b['i']], a['style']))
    n_changed = sum(1 for b, a in zip(before, after) if b['text'] != a['text'])
    if n_changed != len(expect):
        bad.append('מספר הפסקאות ששונו (%d) אינו כמספר הפסקאות שאושרו (%d)'
                   % (n_changed, len(expect)))
    return bad


def turn_on_tracking(path, masechet, log=print):
    """מוסיף w:trackRevisions בלבד, בלי שום שינוי בטקסט."""
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    z = zipfile.ZipFile(path)
    settings = z.read('word/settings.xml')
    z.close()
    new, changed = _ensure_track(settings)
    if not changed:
        log('מעקב-אחר-שינויים כבר פעיל')
        return False
    bk = backup(path, masechet)
    before = convert(path)
    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/settings.xml': new})
    after = convert(tmp)
    if [b['text'] for b in before] != [a['text'] for a in after]:
        os.remove(tmp)
        raise Refused('הפעלת המעקב שינתה טקסט. הקובץ לא נגע')
    swap(tmp, path)
    log('מעקב-אחר-שינויים הופעל. גיבוי: ' + bk)
    return True



# ------------------------------------------------------ סנכרון פסקאות אל נוסח יעד (13.11.2026)
# הקליטה הרגילה מחילה עריכה אחר עריכה. כשהנוסח הקובע ידוע כולו (מה שבעל הפרויקט רואה
# במצב מנהל, ובו "קבלת סכם" של פרק שלם), כותבים אותו ישירות: משווים את פסקאות הוורד
# בטווח אל רשימת היעד, ומחליפים רק את הפסקאות שאינן תואמות. בלי מעקב (הכרעת 12.11),
# עם גיבוי, ובשער: ההמרה אחרי הכתיבה נותנת בדיוק את רשימת היעד, וכל מה שמחוץ לטווח זהה.
#
# פריט ביעד: {'t': סוג, 'm': שורה בפורמט הביניים של סכם (tools/sakem_core.js), 'ps': סגנון פסקה}
#   S כותרת צד ("דף בצד תוכן"), H כותרת נושא ("נושא"), D ד"ה משנה, P ציון דף ("דף בצד"),
#   L שורת גוף (Normal / רקע והסבר / רווח לפני / משניות ...).

SYNC_TYPE = {'דף בצד תוכן': 'S', 'נושא': 'H', "ד''ה משנה": 'D', 'משניות כותרת': 'M', 'משניות': 'M',
             'דף בצד': 'P'}
SYNC_SKIP = ('חציצה', 'משנה בצד', 'דפים בפרק ב', 'פתיחת פרק', 'הדרן', 'מסכת', 'פרק')
SYNC_NEW_STYLE = {'S': 'דף בצד תוכן', 'H': 'נושא', 'D': "ד''ה משנה", 'P': 'דף בצד'}
_SYNC_T2C = {'אם': 'am', 'הס': 'hs', 'פס': 'ps', 'דה': 'dm', 'נש': 'ns', 'מפ': 'mf', 'ב': 'b',
             'מש': 'tn', 'כב': 'kt', 'אות': 'ot'}
_SYNC_CS = {'am': 'אמוראים תו', 'hs': 'רקע והסבר תו', 'ps': 'פסוק תו', 'dm': "ד''ה משנה תו",
            'ns': 'נושא תו', 'tn': 'משניות כותרת תו'}
_SYNC_CS_MISHNA = {'am': 'תנאי המשנה', 'hs': 'הסבר במשנה'}
_SYNC_CLS = {v: k for k, v in _SYNC_CS.items()}
_SYNC_CLS.update({v: k for k, v in _SYNC_CS_MISHNA.items()})


def sync_runs(m):
    """שורת ביניים -> [(טקסט, מחלקה או None)]. עוגני תוס' ומספרי קטע אינם טקסט."""
    m = re.sub(r"\[תוס':\d+\]", '', m or '').replace('{ריק}', '').replace('{טאב}', '\t')
    m = re.sub(r'\[מס:[^\]]*\]', '', m)
    out, stack, buf = [], [], ''
    for t in re.finditer(r'\{([^{}:]{1,4}):|\}|[^{}]+|[{}]', m):
        s = t.group(0)
        if t.group(1) is not None:
            if buf:
                out.append((buf, stack[-1] if stack else None)); buf = ''
            tg = t.group(1)
            stack.append(_SYNC_T2C.get(tg) if tg not in ('+', '!') else (stack[-1] if stack else None))
            continue
        if s == '}':
            if buf:
                out.append((buf, stack[-1] if stack else None)); buf = ''
            if stack:
                stack.pop()
            continue
        buf += s
    if buf:
        out.append((buf, stack[-1] if stack else None))
    res = []
    for t, c in out:
        if res and res[-1][1] == c:
            res[-1] = (res[-1][0] + t, c)
        else:
            res.append((t, c))
    return res


def _sync_nw(s):
    return re.sub(r'\s+', ' ', (s or '').replace('\xa0', ' ')).strip()


SYNC_PS = ('רקע והסבר', 'רווח לפני', 'פיסקת תשובה')


def sync_type(x):
    """סוג פריט ביעד. ד"ה משנה, כותרת המשנה ושורות המשנה הם סוג אחד (M): הבנייה מציגה את כותרת
    המשנה פעם כד"ה ופעם כשורה ראשונה, ושכבת הניקוד מחליפה את פיסוקה."""
    if x.get('mk') or (x['t'] == 'L' and x.get('ps') == 'משניות'):
        return 'M'
    return x['t']


_SYNC_PS_ROLE = {'body-hr': 'רקע והסבר', 'body-in': 'פיסקת תשובה', 'body-sp': 'רווח לפני', 'body-nk': 'נקודה'}


def _sync_ps(style):
    """סגנון הפסקה לפי מה שהדף מציג (22.12.2026): כמה שמות בוורד הם אותה מחלקה בדף ("הסבר" ו"רקע והסבר", "רגיל ורווח"
    ו"רווח לפני", List Paragraph ו"פיסקת תשובה"). עד כאן הושוו שמות, פסקה כזאת נראתה גוף רגיל, וסגנונה לא התחלף."""
    import styles_map
    return _SYNC_PS_ROLE.get(styles_map.ROLE.get(style or '')) or (style if style in SYNC_PS else None)


# הקיפול מדליק (fold.py): ניקוד שהמנהל רואה במשנה נכתב לספר גם כשהשורה הישנה לא נוקדה
SYNC_KEEP_NIKUD = False


def sync_key(t, text, ps=None):
    p = _sync_nw(re.sub('[\u0591-\u05c7]', '', text or ''))
    if t == 'M':
        p = re.sub(r'^[א-ת]{1,2}\. ', '', p)
        return t + ' ' + re.sub(r'[\s,.;:!?\'"\-\u2013\u2014()\[\]]+', '', p)
    if t == 'L' and _sync_ps(ps):
        t = 'L/' + _sync_ps(ps)
    if t in ('D', 'H'):
        p = re.sub(r'^[א-ת]{1,2}\. ', '', p)
    return t + ' ' + p


def _sync_block_type(b):
    if b['style'] in SYNC_SKIP:
        return None
    return SYNC_TYPE.get(b['style'], 'L')


def _sync_block_text(b):
    return ''.join(r['t'] for r in b['runs'] if r.get('cs') != NUMBER_STYLE)


def sync_plan(blocks, lo, hi, target):
    """מחזיר את הפסקאות שבטווח [lo, hi) שאפשר להשוות, ואת פעולות ההשוואה (difflib)."""
    import difflib
    have = [(b['i'], _sync_block_type(b)) for b in blocks[lo:hi]]
    have = [(i, t) for i, t in have if t]
    hk = [sync_key(t, _sync_block_text(blocks[i]), blocks[i]['style']) for i, t in have]
    tk = [sync_key(sync_type(x), ''.join(s for s, _ in sync_runs(x['m'])), x.get('ps')) for x in target]
    sm = difflib.SequenceMatcher(None, hk, tk, autojunk=False)
    return have, hk, tk, sm.get_opcodes()


from copy import deepcopy as deepcopy_
_CS_REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'input', 'docx', 'ברכות בר מצוה יהודה.docx')


# ספרים שמהם מושאל סגנון שחסר בספר, לפי הסדר: הראשון שבו הוא מוגדר
_STYLE_REFS = ('ברכות בר מצוה יהודה.docx', 'שיננא פסחים ניסן פו.docx', 'שיננא קידושין.docx', 'נדרים שיננא לאוקמי גירסא ערה פו.docx')


def _copy_style(styles_xml, name, typ='character'):
    """מעתיק את הגדרת הסגנון name (typ: character או paragraph) מספר אחר אל styles_xml. מחזיר xml חדש, או None
    אם לא נמצא. מזהי הסגנונות שונים מקובץ לקובץ (אותו מזהה הוא סגנון אחר), ולכן basedOn מתורגם לפי השם."""
    name_of = lambda st: (st.find('w:name', ns).get(W + 'val') if st.find('w:name', ns) is not None else None)
    d = os.path.dirname(_CS_REF)
    src = None
    for f in _STYLE_REFS:
        try:
            with zipfile.ZipFile(os.path.join(d, f)) as zr:
                ref = etree.fromstring(zr.read('word/styles.xml'))
        except Exception:
            continue
        refs = ref.findall('w:style', ns)
        src = next((deepcopy_(st) for st in refs if st.get(W + 'type') == typ and name_of(st) == name), None)
        if src is not None:
            ref_name = {st.get(W + 'styleId'): name_of(st) for st in refs}
            break
    if src is None and (typ, name) == ('character', 'מפרשים'):
        # אינו מוגדר באף ספר: נוצר כמו שהאתר מציג אותו
        src, ref_name = etree.fromstring(
            '<w:style xmlns:w="%s" w:type="character" w:customStyle="1" w:styleId="MefarshimCS"><w:name w:val="מפרשים"/>'
            '<w:qFormat/><w:rPr><w:color w:val="6A4A1F"/></w:rPr></w:style>' % W[1:-1]), {}
    if src is None:
        return None
    root = etree.fromstring(styles_xml)
    here = root.findall('w:style', ns)
    ids = {st.get(W + 'styleId') for st in here}
    by_name = {(st.get(W + 'type'), name_of(st)): st.get(W + 'styleId') for st in here}
    sid = src.get(W + 'styleId') or 'HesberCS'
    while sid in ids:
        sid += '1'
    src.set(W + 'styleId', sid)
    for tag in ('link', 'next'):
        for el in src.findall('w:' + tag, ns):
            src.remove(el)
    for el in src.findall('w:basedOn', ns):
        base = by_name.get((typ, ref_name.get(el.get(W + 'val')))) or by_name.get((typ, 'Normal'))
        if base:
            el.set(W + 'val', base)
        else:
            src.remove(el)
    root.append(src)
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


def _fit_frame(styles_xml, name, doc):
    """סגנון חלון (מסגרת) שהועתק מספר ברוחב אחר: מקומו נקבע מיד אחרי טור הטקסט של הספר הזה (58 יחידות, כמו בברכות)."""
    w = [(sz, mg) for sz, mg in ((s.find('w:pgSz', ns), s.find('w:pgMar', ns)) for s in doc.iter(W + 'sectPr'))
         if sz is not None and mg is not None]
    root = etree.fromstring(styles_xml)
    fr = next((st.find('w:pPr/w:framePr', ns) for st in root.findall('w:style', ns)
               if st.find('w:name', ns) is not None and st.find('w:name', ns).get(W + 'val') == name), None)
    if fr is None or not w or fr.get(W + 'hAnchor') != 'text':
        return styles_xml
    sz, mg = w[-1]
    fr.set(W + 'x', str(int(sz.get(W + 'w')) - int(mg.get(W + 'left')) - int(mg.get(W + 'right')) + 58))
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


def _new_style_name(item, side):
    """סגנון הפסקה של פריט יעד שנכתב כפסקה חדשה."""
    if item['t'] == 'D':
        return 'משניות כותרת' if item.get('mk') else "ד''ה משנה"
    if item['t'] == 'S':
        return side
    return SYNC_NEW_STYLE.get(item['t']) or item.get('ps') or 'Normal'


def sync_to_target(path, masechet, ranges, log=print, dry=False):
    """ranges: [(lo, hi, target)] - טווחי פסקאות בהמרה (lo כולל, hi לא כולל) ונוסח היעד של כל טווח.
    מחזיר דוח. כישלון בשער: הקובץ אינו נוגע (Refused)."""
    from copy import deepcopy
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    blocks = convert(path)
    pmapd = dict(convert.last.get('pmap') or {})
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    styles_xml = z.read('word/styles.xml')
    z.close()
    sids = _style_ids(styles_xml)
    # כותרת צד חדשה: בסגנון הרגיל, ואם אינו מוגדר בספר הזה - בסגנון כותרת הצד השגור בו (כתובות: "דף בצד תוכן")
    side = SYNC_NEW_STYLE['S']
    if side not in sids:
        own = [b['style'] for b in blocks if SYNC_TYPE.get(b['style']) == 'S']
        if own:
            side = max(set(own), key=own.count)
    # סגנון שהיעד צריך ואינו מוגדר בספר (18.11.2026 סגנון תו ההסבר; 22.12.2026 כל הסגנונות: ביומא אין "חלון 3", ובאחת
    # עשרה מסכתות אין "רווח לפני") מועתק מספר אחר. בלעדיו הפסקה נכתבה Normal, והשער החזיר את העמוד בכל לילה.
    styles_new = None
    need = []
    for _lo, _hi, target in ranges:
        for x in target:
            need.append(('paragraph', _new_style_name(x, side)))
            mish = x.get('ps') == 'משניות' or bool(x.get('mk'))
            for _t, c in sync_runs(x['m']):
                if c and c != 'b':
                    need.append(('character', c, mish))
    import styles_map

    def cs_names(c, mish):
        """שמות סגנון התו של המחלקה c, המועדף ראשון. במגילה, בשקלים ובסוכה "הסבר" הוא סגנון פסקה, ולכן נבחר שם אחר."""
        first = [(_SYNC_CS_MISHNA.get(c) if mish else None), _SYNC_CS.get(c)]
        return list(dict.fromkeys([n for n in first if n] + [n for n, k in styles_map.CS.items() if k == c]))

    def cs_id(c, mish):
        return next((sids[n][0] for n in cs_names(c, mish) if n in sids and sids[n][1] == 'character'), None)

    for typ, key, *mish in dict.fromkeys(need):
        if typ == 'character':
            if cs_id(key, mish[0]):
                continue
            names = cs_names(key, mish[0])
        else:
            names = [key]
        for nm in names:
            if nm == 'Normal' or nm in sids:
                continue
            got = _copy_style(styles_xml, nm, typ)
            if got is not None:
                if typ == 'paragraph':
                    got = _fit_frame(got, nm, doc)
                styles_new = styles_xml = got
                sids = _style_ids(styles_xml)
                log('נוסף לקובץ הסגנון "%s"' % nm)
                break
    ps_all = doc.find('w:body', ns).findall('w:p', ns)
    pof = lambda i: ps_all[pmapd[i]]

    # תבנית לכל סגנון פסקה: pPr ו-rPr של הריצה הפשוטה הראשונה
    tmpl = {}
    for b in blocks:
        if b['style'] in tmpl:
            continue
        p = pof(b['i'])
        ppr = p.find('w:pPr', ns)
        rpr = None
        for r in p.iter(W + 'r'):
            rp = r.find('w:rPr', ns)
            if rp is None or rp.find('w:rStyle', ns) is None:
                rpr = rp
                break
        tmpl[b['style']] = (ppr, rpr)

    def base_rpr(rp):
        if rp is None:
            return etree.Element(W + 'rPr')
        rp = deepcopy(rp)
        for tag in ('rStyle', 'b', 'bCs', 'color'):
            for el in rp.findall('w:' + tag, ns):
                rp.remove(el)
        return rp

    def make_runs(m, rpr0, mishna):
        out = []
        for text, cls in sync_runs(m):
            if not text:
                continue
            rp = base_rpr(rpr0)
            if cls and cls != 'b':
                sid = cs_id(cls, mishna)
                if sid:
                    st = etree.Element(W + 'rStyle'); st.set(W + 'val', sid)
                    rp.insert(0, st)
            if cls == 'b':
                rp.append(etree.Element(W + 'b')); rp.append(etree.Element(W + 'bCs'))
            out.append(_mkrun(text, rp if len(rp) else None))
        return out

    id2name, framed = {}, set()
    for st_ in etree.fromstring(styles_xml).findall('w:style', ns):
        nm_ = st_.find('w:name', ns)
        if nm_ is not None:
            id2name[st_.get(W + 'styleId')] = nm_.get(W + 'val')
            if st_.find('w:pPr/w:framePr', ns) is not None:
                framed.add(nm_.get(W + 'val'))

    def rewrite(p, item, mishna):
        """מחליף את תוכן הפסקה (שומר pPr, סימניות, ומספר קטע שבראשה)"""
        keep_num = []
        rpr0 = None
        for r in p.iter(W + 'r'):
            rp = r.find('w:rPr', ns)
            st = rp.find('w:rStyle', ns) if rp is not None else None
            nm = id2name.get(st.get(W + 'val')) if st is not None else None
            if nm == NUMBER_STYLE and item['t'] in ('D', 'H') and not keep_num and _run_text(r).strip():
                keep_num.append(deepcopy(r))
            elif rpr0 is None and st is None and _run_text(r):
                rpr0 = rp
        rpr0 = deepcopy(rpr0) if rpr0 is not None else None
        old_txt = ''.join(_run_text(r) for r in p.iter(W + 'r'))
        if sync_type(item) == 'M' and not SYNC_KEEP_NIKUD and not re.search('[\u05b0-\u05bc\u05c1\u05c2]', old_txt):
            item = dict(item, m=re.sub('[\u0591-\u05c7]', '', item['m']))
        for ch in list(p):
            if ch.tag in (W + 'pPr', W + 'bookmarkStart', W + 'bookmarkEnd'):
                continue
            p.remove(ch)
        for r in keep_num:
            p.append(r)
        for r in make_runs(item['m'], rpr0, mishna):
            p.append(r)
        if item['t'] == 'L':
            want = item.get('ps') if _sync_ps(item.get('ps')) else None
            ppr = p.find('w:pPr', ns)
            cur = ppr.find('w:pStyle', ns) if ppr is not None else None
            curname = id2name.get(cur.get(W + 'val')) if cur is not None else 'Normal'
            if want and _sync_ps(curname) != _sync_ps(want) and want in sids:
                if ppr is None:
                    ppr = etree.Element(W + 'pPr'); p.insert(0, ppr)
                if cur is None:
                    cur = etree.Element(W + 'pStyle'); ppr.insert(0, cur)
                cur.set(W + 'val', sids[want][0])
            elif not want and _sync_ps(curname) and cur is not None:
                cur.set(W + 'val', sids['Normal'][0] if 'Normal' in sids else 'Normal')

    def new_para(item):
        st = _new_style_name(item, side)
        if st in tmpl:
            ppr, rpr = tmpl[st]
        elif st in sids and sids[st][1] == 'paragraph':
            # הסגנון מוגדר בספר, ועדיין אין בו פסקה שתשמש תבנית
            ppr, rpr = etree.Element(W + 'pPr'), etree.Element(W + 'rPr')
            etree.SubElement(ppr, W + 'pStyle').set(W + 'val', sids[st][0])
            if st in framed:
                # כמו בכל פסקת חלון שבספרים: המסגרת נרשמת גם בפסקה, ומקומה בא מן הסגנון
                etree.SubElement(ppr, W + 'framePr').set(W + 'wrap', 'notBeside')
            etree.SubElement(etree.SubElement(ppr, W + 'rPr'), W + 'rtl')
            etree.SubElement(rpr, W + 'rtl')
        else:
            st = 'Normal'
            ppr, rpr = tmpl[st]
        p = etree.Element(W + 'p')
        if ppr is not None:
            p.append(deepcopy(ppr))
        for r in make_runs(item['m'], rpr, st.startswith('משני')):
            p.append(r)
        return p

    def joined_before(p):
        """הפסקאות שלפני p שסימן הפסקה שלהן נמחק במעקב: ההמרה מאחדת אותן עם p לפסקה אחת (docx2json). מי שמשכתב או
        מוחק את p מוחק גם אותן, אחרת נוסחן הישן נדבק לחדש (סוכה ב: ו-ט., 22.12.2026)."""
        out, q = [], p.getprevious()
        while q is not None and q.tag == W + 'p' and q.find('w:pPr/w:rPr/w:del', ns) is not None:
            out.append(q); q = q.getprevious()
        return out

    rep = {'replaced': 0, 'deleted': 0, 'inserted': 0, 'ranges': []}
    expect_keys = []
    # מן הסוף להתחלה, כדי שמספרי הפסקאות שלפני לא יזוזו
    for lo, hi, target in sorted(ranges, key=lambda x: -x[0]):
        have, hk, tk, ops = sync_plan(blocks, lo, hi, target)
        for op, a1, a2, b1, b2 in reversed(ops):
            if op == 'equal':
                continue
            olds = [pof(have[k][0]) for k in range(a1, a2)]
            # חציצה שנמחקת, ואחריה חציצה צמודה שאינה פריט להשוואה (fold.sync_plan): שתיהן אותו עיטור, ונמחקות יחד
            seen = {i for i, _t in have}
            twins = []
            for k in range(a1, a2):
                j = have[k][0] + 1
                while have[k][1] == 'X:חציצה' and j < hi and j not in seen and _sync_block_type(blocks[j]) == 'X:חציצה':
                    twins.append(pof(j)); j += 1
            news = target[b1:b2]
            same_types = op == 'replace' and [have[k][1] for k in range(a1, a2)] == [sync_type(x) for x in news]
            if same_types:
                for k, item in zip(range(a1, a2), news):
                    for q in joined_before(pof(have[k][0])):
                        q.getparent().remove(q)
                    rewrite(pof(have[k][0]), item, blocks[have[k][0]]['style'].startswith('משני'))
                    rep['replaced'] += 1
                continue
            # מקום ההוספה: לפני הפסקה הראשונה שנמחקת, או אחרי הפסקה האחרונה התואמת שלפני
            for p in olds + twins:
                for q in joined_before(p):
                    q.getparent().remove(q)
            if olds:
                anchor, before = olds[0], True
            elif a1 < len(have):
                anchor, before = pof(have[a1][0]), True
                anchor = (joined_before(anchor) or [anchor])[-1]
            else:
                anchor, before = pof(have[a1 - 1][0]), False
            newps = [new_para(x) for x in news]
            if before:
                for np_ in newps:
                    anchor.addprevious(np_)
            else:
                for np_ in reversed(newps):
                    anchor.addnext(np_)
            for p in olds + twins:
                p.getparent().remove(p)
            rep['deleted'] += len(olds); rep['inserted'] += len(newps)
        rep['ranges'].append((lo, hi, len(target)))
    if dry:
        return rep
    bk = backup(path, masechet)
    tmp = tmp_path(path)
    parts = {'word/document.xml': etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)}
    if styles_new is not None:
        parts['word/styles.xml'] = styles_new
    _rezip(path, tmp, parts)
    # השער: כל טווח נותן בדיוק את היעד, ושאר הקובץ לא זז
    import difflib
    after = convert(tmp)
    bk_ = [(x['style'], x['text']) for x in blocks]
    ak_ = [(x['style'], x['text']) for x in after]
    mp = {}
    bad = []
    if len(ranges) == 1:
        # טווח אחד: מה שלפניו ומה שאחריו נבדקים במקומם. ההשוואה הכללית טועה כשבגבול הטווח חוזר אותו נוסח
        # ("***", "א."), והעמוד סורב לשווא (סנהדרין פד., 22.12.2026)
        lo, hi, _t = ranges[0]
        tail = len(bk_) - hi
        if len(ak_) >= lo + tail and bk_[:lo] == ak_[:lo] and bk_[hi:] == ak_[len(ak_) - tail:]:
            ops_ = [('equal', 0, lo, 0, lo), ('replace', lo, hi, lo, len(ak_) - tail), ('equal', hi, len(bk_), len(ak_) - tail, len(ak_))]
        else:
            ops_ = difflib.SequenceMatcher(None, bk_, ak_, autojunk=False).get_opcodes()
    else:
        ops_ = difflib.SequenceMatcher(None, bk_, ak_, autojunk=False).get_opcodes()
    inr = lambda i: any(lo <= i < hi for lo, hi, _ in ranges)
    for op, a1, a2, b1, b2 in ops_:
        if op == 'equal':
            for k in range(a2 - a1):
                mp[a1 + k] = b1 + k
        elif any(not inr(i) for i in range(a1, a2)) or (a1 == a2 and not (inr(a1) or inr(a1 - 1))):
            bad.append('שינוי מחוץ לטווחים ליד פסקה %d' % a1)
    for lo, hi, target in ranges:
        if (lo > 0 and lo - 1 not in mp) or (hi < len(blocks) and hi not in mp):
            bad.append('גבולות הטווח %d-%d זזו' % (lo, hi)); continue
        a_lo = mp[lo - 1] + 1 if lo > 0 else 0
        a_hi = mp[hi] if hi < len(blocks) else len(after)
        have2, hk2, tk2, ops2 = sync_plan(after, a_lo, a_hi, target)
        if hk2 != tk2:
            diffs = [o for o in ops2 if o[0] != 'equal'][:3]
            bad.append('הטווח %d-%d אינו זהה ליעד אחרי הכתיבה: %s' % (lo, hi, [
                (o[0], hk2[o[1]:o[2]][:2], tk2[o[3]:o[4]][:2]) for o in diffs]))
    if bad:
        os.remove(tmp)
        raise Refused('הסנכרון לא נכתב (הקובץ לא נגע): ' + ' | '.join(bad))
    swap(tmp, path)
    rep['backup'] = bk
    log('סנכרון אל היעד: %d פסקאות נכתבו מחדש, %d נמחקו, %d נוספו. גיבוי: %s'
        % (rep['replaced'], rep['deleted'], rep['inserted'], bk))
    return rep




def delete_paragraphs(path, masechet, picks, log=print):
    """מחיקת שרידים (13.11.2026): picks = [(מספר פסקה בהמרה, הנוסח שבה)]. הנוסח נבדק לפני המחיקה,
    והשער: ההמרה אחרי זהה לזו שלפני בלי הפסקאות האלה בלבד. בלי מעקב (הכרעת 12.11)."""
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    blocks = convert(path)
    pmapd = dict(convert.last.get('pmap') or {})
    for i, txt in picks:
        if blocks[i]['text'] != txt:
            raise Refused('פסקה %d אינה "%s" אלא "%s". לא נמחק דבר' % (i, txt, blocks[i]['text'][:40]))
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    z.close()
    ps_all = doc.find('w:body', ns).findall('w:p', ns)
    for i, _ in picks:
        p = ps_all[pmapd[i]]
        p.getparent().remove(p)
    bk = backup(path, masechet)
    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml': etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)})
    gone = {i for i, _ in picks}
    want = [(b['style'], b['text']) for b in blocks if b['i'] not in gone]
    got = [(b['style'], b['text']) for b in convert(tmp)]
    if want != got:
        os.remove(tmp)
        raise Refused('מחיקת השרידים שינתה גם דבר אחר. הקובץ לא נגע')
    swap(tmp, path)
    log('נמחקו %d פסקאות שריד. גיבוי: %s' % (len(picks), bk))
    return bk


def set_paragraph_style(path, masechet, i, text, style, log=print):
    """שינוי סגנון פסקה אחת, בלי מעקב (13.11.2026). הנוסח נבדק לפני, והשער: רק הסגנון של פסקה i השתנה."""
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    blocks = convert(path)
    pmapd = dict(convert.last.get('pmap') or {})
    if blocks[i]['text'] != text:
        raise Refused('פסקה %d אינה "%s". לא שונה דבר' % (i, text))
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    sids = _style_ids(z.read('word/styles.xml'))
    z.close()
    if style not in sids:
        raise Refused('אין בקובץ סגנון בשם %s' % style)
    p = doc.find('w:body', ns).findall('w:p', ns)[pmapd[i]]
    ppr = p.find('w:pPr', ns)
    if ppr is None:
        ppr = etree.Element(W + 'pPr'); p.insert(0, ppr)
    st = ppr.find('w:pStyle', ns)
    if st is None:
        st = etree.Element(W + 'pStyle'); ppr.insert(0, st)
    st.set(W + 'val', sids[style][0])
    bk = backup(path, masechet)
    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml': etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)})
    after = convert(tmp)
    want = [(b['style'] if b['i'] != i else style, b['text']) for b in blocks]
    if [(b['style'], b['text']) for b in after] != want:
        os.remove(tmp)
        raise Refused('שינוי הסגנון שינה גם דבר אחר. הקובץ לא נגע')
    swap(tmp, path)
    log('פסקה %d קיבלה את הסגנון %s. גיבוי: %s' % (i, style, bk))
    return bk


def move_paragraph(path, masechet, i, text, after_i, after_text, style=None, log=print):
    """מעביר פסקה אחת אל אחרי פסקה אחרת (ואפשר גם לקבוע את סגנונה), בלי מעקב (13.11.2026).
    השער: אותן פסקאות בדיוק, ורק הפסקה הזאת זזה (ושינתה סגנון אם ביקשו)."""
    if is_open_in_word(path) and not wait_free(path, log=log):
        raise Refused('הקובץ פתוח בוורד ולא התפנה')
    blocks = convert(path)
    pmapd = dict(convert.last.get('pmap') or {})
    if blocks[i]['text'] != text or blocks[after_i]['text'] != after_text:
        raise Refused('הפסקאות אינן כמצופה. לא הועבר דבר')
    z = zipfile.ZipFile(path)
    doc = etree.fromstring(z.read('word/document.xml'))
    sids = _style_ids(z.read('word/styles.xml'))
    z.close()
    ps_all = doc.find('w:body', ns).findall('w:p', ns)
    p, q = ps_all[pmapd[i]], ps_all[pmapd[after_i]]
    if style:
        ppr = p.find('w:pPr', ns)
        if ppr is None:
            ppr = etree.Element(W + 'pPr'); p.insert(0, ppr)
        st = ppr.find('w:pStyle', ns)
        if st is None:
            st = etree.Element(W + 'pStyle'); ppr.insert(0, st)
        st.set(W + 'val', sids[style][0])
    p.getparent().remove(p)
    q.addnext(p)
    bk = backup(path, masechet)
    tmp = tmp_path(path)
    _rezip(path, tmp, {'word/document.xml': etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)})
    order = [b for b in blocks if b['i'] != i]
    k = next(n for n, b in enumerate(order) if b['i'] == after_i)
    order.insert(k + 1, dict(blocks[i], style=style or blocks[i]['style']))
    if [(b['style'], b['text']) for b in convert(tmp)] != [(b['style'], b['text']) for b in order]:
        os.remove(tmp)
        raise Refused('ההעברה שינתה גם דבר אחר. הקובץ לא נגע')
    swap(tmp, path)
    log('פסקה %d הועברה אל אחרי פסקה %d. גיבוי: %s' % (i, after_i, bk))
    return bk

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', required=True)
    ap.add_argument('--masechet', required=True)
    ap.add_argument('--author', default='עריכה מהאתר')
    ap.add_argument('--ops')
    ap.add_argument('--track-only', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.track_only:
        turn_on_tracking(a.file, a.masechet)
        sys.exit(0)
    ops = json.load(io.open(a.ops, encoding='utf-8'))
    r = apply(a.file, ops, a.author, a.masechet, dry=a.dry)
    print(json.dumps({k: v for k, v in r.items() if k != 'missed'}, ensure_ascii=False))
    for op, why in r['missed']:
        print('לא הוחל:', why, '|', op.get('find'))
