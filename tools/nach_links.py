# -*- coding: utf-8 -*-
"""nach_links.py - קישור מכל עמוד סטטי של הגמרא אל פסוקי הנ"ך שהוא מצטט, באתר נ"ך המפורש (מטה הקידום, 6.12.2026).

הבעיה: nach.leokmei.com חדש, ואין אליו כמעט קישורים. גוגל סורק את דפיו ומשאיר אותם מחוץ לאינדקס.
leokmei.com מחזיק אלפי עמודים באינדקס, והגמרא מצטטת בהם פסוקי נביאים וכתובים בכל דף.
כאן, לכל עמוד סטטי, מזוהים הפסוקים בהתאמה לנוסח המקרא עצמו (verses_check.find_spans, אותו זיהוי
שבודק סימון פסוקים בוורד, לא ניחוש), ונכתבת רשימה קצרה בתחתית העמוד: "פסוקי נ"ך שבדף", כל פסוק
מקושר לדף הפרק שלו בנ"ך המפורש (עם עוגן לפסוק). תורה אינה בנ"ך המפורש ולכן אינה מקושרת.

הרשימה אינה חלק מגוף העמוד ואינה נכנסת לטביעת התוכן (lastmod), ואינה נוגעת בדף האינטראקטיבי.
כשל בטעינת נוסח המקרא אינו מפיל את הבנייה: העמודים נבנים בלי הרשימה, ונרשמת אזהרה בקול."""
import os, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

NACH = 'https://nach.leokmei.com'
MAX_LINKS = 12
BOOKS = {
    'Joshua': 'יהושע', 'Judges': 'שופטים', 'I Samuel': 'שמואל א', 'II Samuel': 'שמואל ב', 'I Kings': 'מלכים א',
    'II Kings': 'מלכים ב', 'Isaiah': 'ישעיהו', 'Jeremiah': 'ירמיהו', 'Ezekiel': 'יחזקאל', 'Hosea': 'הושע', 'Joel': 'יואל',
    'Amos': 'עמוס', 'Obadiah': 'עובדיה', 'Jonah': 'יונה', 'Micah': 'מיכה', 'Nahum': 'נחום', 'Habakkuk': 'חבקוק',
    'Zephaniah': 'צפניה', 'Haggai': 'חגי', 'Zechariah': 'זכריה', 'Malachi': 'מלאכי', 'Psalms': 'תהלים', 'Proverbs': 'משלי',
    'Job': 'איוב', 'Song of Songs': 'שיר השירים', 'Ruth': 'רות', 'Lamentations': 'איכה', 'Ecclesiastes': 'קהלת',
    'Esther': 'אסתר', 'Daniel': 'דניאל', 'Ezra': 'עזרא', 'Nehemiah': 'נחמיה', 'I Chronicles': 'דברי הימים א',
    'II Chronicles': 'דברי הימים ב',
}
HEBL = [('ק', 100), ('צ', 90), ('פ', 80), ('ע', 70), ('ס', 60), ('נ', 50), ('מ', 40), ('ל', 30), ('כ', 20), ('י', 10),
        ('ט', 9), ('ח', 8), ('ז', 7), ('ו', 6), ('ה', 5), ('ד', 4), ('ג', 3), ('ב', 2), ('א', 1)]

_OK = None


def letters(n):
    """כמו lettersOf באתר נ"ך המפורש (seo.js): טו, טז, בלי גרשיים."""
    if n == 15:
        return 'טו'
    if n == 16:
        return 'טז'
    s = ''
    for c, v in HEBL:
        while n >= v:
            s += c
            n -= v
    return s


def ready():
    global _OK
    if _OK is None:
        try:
            import verses_check
            verses_check.load()
            _OK = True
        except BaseException as e:      # SystemExit כשאין data/tanakh-ktiv.json
            print('אזהרה נ"ך: נוסח המקרא לא נטען, העמודים הסטטיים ייבנו בלי "פסוקי נ"ך שבדף":', e)
            _OK = False
    return _OK


def refs(text):
    """[(ספר בעברית, פרק, פסוק)] לפי סדר ההופעה, בלי כפילות, רק נ"ך."""
    if not text or not ready():
        return []
    import verses_check
    out, seen = [], set()
    for sp in verses_check.find_spans(text, [False] * len(text)):
        bk, cv = sp['ref'].rsplit(' ', 1)
        he = BOOKS.get(bk)
        if not he:
            continue
        ch, v = (int(x) for x in cv.split(':'))
        if (he, ch, v) in seen:
            continue
        seen.add((he, ch, v))
        out.append((he, ch, v))
    return out


def url(he, ch, v):
    q = urllib.parse.quote
    return '%s/%s/%s#v%d' % (NACH, q(he.replace(' ', '-')), q(letters(ch)), v)


def block(text):
    """קטע HTML לתחתית העמוד, או מחרוזת ריקה כשאין פסוק נ"ך."""
    rs = refs(text)[:MAX_LINKS]
    if not rs:
        return ''
    unit = lambda he: 'מזמור' if he == 'תהלים' else 'פרק'
    lis = ''.join('<li><a href="%s">%s %s, %s</a> <span>- %s %s בפירוש משולב</span></li>' % (
        url(he, ch, v), he, letters(ch), letters(v), unit(he), letters(ch)) for he, ch, v in rs)
    return ('<nav class="near nachrefs" aria-label="פסוקי נ״ך שבדף"><h2>פסוקי נ״ך שבדף</h2><ul>%s</ul>'
            '<p class="note">הפירוש המשולב על כל פסוק, מתוך כל המפרשים: <a href="%s/">נ״ך המפורש</a></p></nav>') % (lis, NACH)


if __name__ == '__main__':
    t = ' '.join(sys.argv[1:]) or "אמר רבי יוחנן מאי דכתיב 'ה' רעי לא אחסר' ואומר שנאמר אשרי האיש אשר לא הלך בעצת רשעים"
    print(refs(t))
    print(block(t))
