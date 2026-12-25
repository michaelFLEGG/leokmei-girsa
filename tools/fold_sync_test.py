# -*- coding: utf-8 -*-
"""בדיקת הכתיבה לספר (22.12.2026): שמונה הסיבות שבגללן עמודים נדחו בכל לילה, ואלפי עריכות לא נכנסו לוורד.

הבדיקה עובדת על עותק זמני של ספר מן המאגר, בלי שרת ובלי כתיבה למאגר. כל מקרה כותב יעד בעמוד אחד וקורא אותו חזרה.
הרצה: python tools/fold_sync_test.py
"""
import os, sys, shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fold as F
import cloud_word as C
import word_apply as WA
from docx2json import convert

L = lambda m, **k: dict({'t': 'L', 'm': m}, **k)
S = lambda m: {'t': 'S', 'm': m}
HZ = {'t': 'X:חציצה', 'm': '***', 'ps': 'חציצה'}


def write(slug, target, n=5):
    """כותב את היעד בעמוד n בעותק של הספר, ומחזיר (הנתיב, הבלוקים של העמוד)."""
    F.set_slug_styles(slug)
    m = C.masechet_of_slug(slug)
    work = os.path.join(C.WORK, 'sync-test-%s.docx' % slug)
    shutil.copyfile(C.docx_of(m), work)
    b = convert(work)
    d = F.markers(b)
    WA.sync_to_target(work, m, [(d[n] + 1, d[n + 1], F.sync_target(target, b))], log=lambda *a: None)
    b = convert(work)
    d = F.markers(b)
    return work, [x for x in b[d[n] + 1:d[n + 1]] if x['text'].strip()]


def main():
    errs = []

    def ok(name, cond):
        print('%s: %s' % (name, 'תקין' if cond else 'נכשל'))
        if not cond:
            errs.append(name)
    role = F.SM.ROLE.get
    # ביומא אין הסגנונות "חלון 3" ו"רווח לפני"
    _, p = write('yoma', [S('רבא:'), L('שורה ראשונה'), L('שורה שנייה', ps='רווח לפני'), L('בשם {מפ:מפרש} פלוני')])
    ok('כותרת צד בספר שאין בו הסגנון', role(p[0]['style']) == 'anchor')
    ok('רווח לפני בספר שאין בו הסגנון', role(p[2]['style']) == 'body-sp')
    ok('סגנון המפרשים', any(F.SM.CS.get(r['cs']) == 'mf' for r in p[3]['runs']))
    # במגילה "הסבר" הוא סגנון פסקה
    _, p = write('megillah', [L('{הס:[הסבר]} וגוף', ps='רקע והסבר')])
    ok('סגנון תו ההסבר כשהשם תפוס בסגנון פסקה', F.SM.CS.get(p[0]['runs'][0]['cs']) == 'hs')
    work, p = write('megillah', [L('שורת גוף', ps='רגיל ורווח')])
    b = convert(work); d = F.markers(b)
    WA.sync_to_target(work, 'מגילה', [(d[5] + 1, d[6], [L('שורת גוף')])], log=lambda *a: None)
    b = convert(work)
    ok('סגנון פסקה בשם חלופי חוזר לגוף', role(b[d[5] + 1]['style']) == 'body')
    # ניקוד המשנה נכתב
    _, p = write('shabbat', [L('לֹא יֵשֵׁב אָדָם', ps='משניות')])
    ok('ניקוד המשנה', p[0]['text'].strip() == 'לֹא יֵשֵׁב אָדָם')
    # זוג חציצות צמודות הוא עיטור אחד, ונמחק יחד
    a = [{'i': k, 'style': st, 'text': t, 'runs': [{'t': t, 'cs': None, 'b': False}]}
         for k, (st, t) in enumerate([('Normal', 'א'), ('חציצה', '***'), ('חציצה', '***'), ('Normal', 'ב')])]
    have, hk, tk, _ = F.sync_plan(a, 0, 4, [L('א'), HZ, L('ב')])
    ok('שתי חציצות צמודות הן אחת', len(have) == 3 and hk == tk)
    # עיטור הצמוד לכותרת מותר שלא יוצג, וכל הבדל אחר - לא
    pg = lambda *us: {'units': list(us)}
    u = {'k': 'u', 'a': '', 'l': [['b0 a0', 'גוף']]}
    h = {'k': 'nose', 'a': 'כותרת', 'l': []}
    z = {'k': 'hatz', 'a': '***', 'l': []}
    ok('עיטור לפני כותרת', F.same_shown(pg(u, z, h), pg(u, h)))
    ok('עיטור בין שורות גוף אינו נעלם', not F.same_shown(pg(u, z, u, h), pg(u, u, h)))
    ok('שורה חסרה אינה מתקבלת', not F.same_shown(pg(u, h, u), pg(u, h)))
    ok('שורה נוספת אינה מתקבלת', not F.same_shown(pg(u, h), pg(u, h, u)))
    # העמוד הראשון: מה שלפני ציון הדף נשאר לפניו
    o = {'k': 'perek-start', 'a': 'פרק ראשון', 'l': [], 'id': 0}
    g0, g1 = dict(u, id=5), dict(u, id=6, l=[['b0 a0', 'חדש']])
    r = F.first_page_ranges(pg(o, g1), pg(o, g0), 2, 9)
    ok('פתיחת הפרק אינה נכתבת פעמיים', len(r) == 1 and r[0][:2] == (3, 9) and len(r[0][2]) == 1)
    # כפולה שהמנהל רואה בעצמו
    ok('זוג כפול שבאתר', ('תר', 'תר') in F.page_dups(pg({'k': 'u', 'a': '', 'l': [['b0 a0', 'ת"ר:'], ['b0 a0', 'ת"ר:']]})))
    # שני ציוני דף צמודים (ריק ו"פו.", או "יג." ו"יג:"): התוכן מתחיל אחרי האחרון, ושניהם נשארים בספר
    b = [{'style': st, 'text': t, 'runs': []} for st, t in
         [('דף בצד', ''), ('דף בצד', 'פו.'), ('Normal', 'גוף'), ('דף בצד', 'פו:'), ('Normal', 'גוף')]]
    ok('ציון דף שני ברצף אינו תוכן', F.marker_end(b, 0) == 1 and F.marker_end(b, 1) == 1 and F.marker_end(b, 3) == 3)
    # נקודה יחידה בגוף היא שורה, וסימני החציצה כמו שהיו
    ro = lambda st, t: F.SM.role_of({'style': st, 'text': t})
    ok('נקודה יחידה בגוף אינה חציצה', ro('Normal', '• ') == 'body' and ro('Normal', '•') == 'body')
    ok('שאר החציצות כמו שהיו', all(ro(*x) == 'hatz' for x in (('Normal', '• • •'), ('חלון 3', '•'), ('חציצה', '•'), ('Normal', '***'))))
    # סימון שם בלבד, בעמודים שאושרו פעם אחת
    ln = lambda h: pg({'k': 'u', 'a': '', 'l': [['b0 a0', h]]})
    ok('סימון שם בלבד', F.names_only(ln('אמר רבא: כן'), ln('אמר <i class="am">רבא</i>: כן')))
    ok('סימון אות מספור אינו שם', not F.names_only(ln('ד. לרבי'), ln('<i class="am">ד.</i> לרבי')))
    ok('סימון אחר אינו מתקבל', not F.names_only(ln('אמר רבא: כן'), ln('אמר <i class="b">רבא</i>: כן')))
    ok('שינוי אות אינו מתקבל', not F.names_only(ln('אמר רבא: כן'), ln('אמר <i class="am">רבה</i>: כן')))
    ok('האישור פג במועדו', len(F.names_once('zevachim', '2026-12-26')) == 9 and not F.names_once('zevachim', '2026-12-29'))
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
