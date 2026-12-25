# -*- coding: utf-8 -*-
"""החוקר - תיקוני טקסט מכניים ודאיים בשכבת העריכה (29.11.2026). בלי בינה מלאכותית, בלי וורד.

שלושה סוגים בלבד, שאין בהם שיקול דעת:
  T08  רווח לפני פסיק, נקודה או נקודתיים ("כ'הסכת' ," -> "כ'הסכת',")
  T11  אות סופית באמצע מילה = רווח שנשמט ("וסכיןולא" -> "וסכין ולא"),
       רק כששני החלקים בני שתי אותיות לפחות, בלי גרש/גרשיים במילה, ורק בשורה שאינה משובשת כולה
       (שורה שרוב רווחיה חסרים נרשמת לעיון ב-data/chokker/textfix.json ואינה נוגעת).

  T12  מקש תקוע (30.11.2026, בבא בתרא): אות עברית שחוזרת 4 פעמים ומעלה ("ווווואין" -> "ואין", "אווווצר" -> "אוצר"),
       הברה של 2-3 אותיות שחוזרת 4 פעמים ומעלה ("-אלאאלאאלאאלאאלא מפריח" -> "- מפריח", נמחקת כולה),
       שלוש נקודתיים ומעלה ("המדי::::::" -> "המדי:"; ואם יש נקודתיים אחרות מיד אחריהן - נמחקות: "א"ל::::: ר"ז:" -> "א"ל ר"ז:"),
       וסימן רשימה כפול ("א. א. א. אביי" -> "א. אביי"). בעברית אין אות שחוזרת ארבע פעמים, ולכן זו תמיד טעות הקלדה.

  L03  "ויש ביניהם" ככינוי לנפק"מ, כשהוא מסומן מודגש (<i class="b">ויש</i> <i class="b">ביניהם</i>) -> <i class="kt">ונפק"מ</i>
       (כלל מיכאל 17.11.2026; "ואם יש ביניהם אמת המים" ביטוי רגיל ואינו נוגע).

  T13  סימן + שנשאר בתוך מילה מסימון עריכה ("אח+ד" -> "אחד"), רק מחוץ לפסוק (בפסוק, בגופן וילנא, + הוא מתיחת אות מכוונת).

  L25  "הדרן עלך" כפול בסוף פרק: לפני שורת ההדרן הרגילה עומדת שורה נוספת של אותו הדרן - מעוטרת
       (סימני מתיחה + ואותיות קישוט לועזיות F/E שנראות באתר), ד"ה "א. הדרן עלך...", או שורת גוף "הדרן עלך...".
       הנוספת נמחקת והרגילה נשארת (כלל השורה הכפולה: "ודאי טעות").

כמו tools/dup_lines.py --apply: רשומה רגילה בשכבה data/edits/<מסכת>.json, מפתח קפוא, ושומרת הכל (was/wasH).
לא נוגעים: מסכת נעולה ב-.locks, שורה או יחידה שנערכו בשרת ב-12 השעות האחרונות (hot_keys).

  python tools/chokker/textfix.py               (דוח בלבד)
  python tools/chokker/textfix.py --apply [--only sukkah,berakhot]
"""
import os, sys, io, re, json, time, argparse, datetime, html as _html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

HEB = 'א-ת'
NIK = '\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7'   # ניקוד וטעמים, בלי מקף (05BE), פסק, סוף פסוק ונון הפוכה
T08 = re.compile('((?:[\u05d0-\u05ea"\'\u05f3\u05f4' + NIK + r']|&#x27;|&#39;|&quot;)) ([.,:])(?=\s|$)')   # גם אחרי ישות HTML של גרש/גרשיים
TOK = re.compile('[%s%s]+' % (HEB, NIK))
FINAL = 'ךםןףץ'


def plain(h):
    return _html.unescape(re.sub(r'<[^>]+>', '', h or '')).replace('\xa0', ' ')


def on_text(h, fn):
    """מפעיל fn על קטעי הטקסט בלבד (לא בתוך תגיות)."""
    parts = re.split(r'(<[^>]+>)', h)
    return ''.join(p if p.startswith('<') else fn(p) for p in parts)


def letters(s):
    return re.sub('[%s]' % NIK, '', s)


def split_final(tok):
    """מחזיר את המילה עם רווח אחרי כל אות סופית שבאמצעה, או None אם אינו ודאי."""
    base = letters(tok)
    if not re.search('[%s][%s]' % (FINAL, HEB), base):
        return None
    out, cur = [], ''
    for ch in tok:
        if cur and re.match('[%s]' % HEB, ch) and letters(cur) and letters(cur)[-1] in FINAL:
            out.append(cur); cur = ''
        cur += ch
    out.append(cur)
    if any(len(letters(p)) < 2 for p in out):
        return None
    return ' '.join(out)


def garbled(t):
    ws = [w for w in t.split() if re.search('[%s]' % HEB, w)]
    if not ws:
        return False
    long_ = sum(1 for w in ws if len(letters(re.sub('[^%s%s]' % (HEB, NIK), '', w))) >= 10)
    return long_ >= 2 or long_ / len(ws) > .2


def fix_line(h):
    """מחזיר (nowH, [סוגים]) או (None, [], review)"""
    kinds = []
    t = plain(h)
    review = None

    def f08(s):
        n = T08.sub(r'\1\2', s)
        if n != s:
            kinds.append('T08')
        return n

    def f11(s):
        def rep(m):
            tok = m.group(0)
            st = m.start()
            prev = s[st - 1] if st else ''
            nxt = s[m.end()] if m.end() < len(s) else ''
            if (prev and prev in '"\'\u05f3\u05f4') or (nxt and nxt in '"\'\u05f3\u05f4'):
                return tok
            r = split_final(tok)
            if r:
                kinds.append('T11')
                return r
            return tok
        return TOK.sub(rep, s)
    def f12(s):
        n = re.sub('([%s])(?:[%s]*\\1){3,}' % (HEB, NIK), r'\1', s)
        def syl(m, src):
            a_, b_ = m.start(), m.end()
            return ' ' if a_ and src[a_ - 1] in '-־' and b_ < len(src) and src[b_] != ' ' else ''
        n = re.sub('(([%s]{2,3})\\2{3,})' % HEB, lambda m, src=n: syl(m, src), n)
        n = re.sub(r':{3,}(?=\s*[^:\s]{1,12}:)', '', n)
        n = re.sub(r':{3,}', ':', n)
        n = re.sub(r'(?<![^\s])(([%s])[.] )\1+' % HEB, r'\1', n)
        if n != s:
            kinds.append('T12')
        return n
    nh = on_text(h, f08)
    # T08 מעבר לתג סוגר (25.12.2026): 'ארי"ו</i> , שחידשו' - הרווח אחרי התג ולפני הפסיק
    n8 = re.sub('((?:[%s%s"\'\u05f3\u05f4]|&#x27;|&#39;|&quot;)</i>) ([.,:])(?=\\s|$)' % (HEB, NIK), r'\1\2', nh)
    if n8 != nh:
        nh = n8; kinds.append('T08')
    nh = on_text(nh, f12)
    # T13: סימן + שנשאר בתוך מילה מסימון עריכה ("אח+ד" -> "אחד"). לא בתוך פסוק (<i class="ps">, גופן וילנא):
    # שם + הוא סימן מתיחת אות מכוון (החוקר 30.11.2026 - תוקן אחרי שעשרה תיקונים בפסוקים הוחזרו)
    def f13(seg):
        if seg.startswith('<i class="ps">'):
            return seg
        return on_text(seg, lambda t_: re.sub('(?<=[%s%s])\\+(?=[%s])' % (HEB, NIK, HEB), '', t_))
    n13 = ''.join(f13(x) for x in re.split(r'(<i class="ps">.*?</i>)', nh, flags=re.S))
    if n13 != nh:
        nh = n13; kinds.append('T13')
    n3 = re.sub(r'<i class="b">(ו?)יש</i> <i class="b">ביניהם</i>', lambda m: '<i class="kt">%sנפק"מ</i>' % m.group(1), nh)
    if n3 != nh:
        nh = n3; kinds.append('L03')
    # סימן רשימה שחוזר אחרי הסימן המעוצב: <i class="am">א.</i> א. א. א. אביי -> <i class="am">א.</i> אביי
    n2 = re.sub(r'(<i class="am">([%s])\.</i>)(?: \2\.)+(?= )' % HEB, r'\1', nh)
    if n2 != nh:
        nh = n2; kinds.append('T12')
    if re.search('[%s][%s]' % (FINAL, HEB), letters(t)):
        if garbled(t):
            review = 'שורה משובשת (רווחים רבים חסרים) - לעיון'
        else:
            nh = on_text(nh, f11)
    return (nh if nh != h else None), sorted(set(kinds)), review


def locked(slug):
    d = os.path.join(ROOT, '.locks')
    if not os.path.isdir(d):
        return False
    now = time.time()
    for f in os.listdir(d):
        if slug in f and now - os.path.getmtime(os.path.join(d, f)) < 3 * 3600:
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--hot-hours', type=float, default=12)
    a = ap.parse_args()
    import mishna_check as MC, mishna_gaps as MG
    from dup_lines import hot_keys
    book = json.load(io.open(os.path.join(ROOT, 'data', 'book.json'), encoding='utf-8'))
    slugs = [s for s in book['slugs'] if not a.only or s in a.only.split(',')]
    rep = {'when': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'masechtot': {}}
    t0 = int(time.time() * 1000)
    total = 0
    for s in slugs:
        if locked(s):
            rep['masechtot'][s] = {'skipped': 'נעולה ב-.locks'}
            print('%-14s נעולה - דילוג' % s)
            continue
        try:
            rows = MG.rows_from_pages(MC.pages_of(s, True))
        except Exception as e:
            rep['masechtot'][s] = {'error': str(e)[:200]}
            print(s, 'שגיאה', e)
            continue
        hot = hot_keys(s, None, a.hot_hours)
        eds, rev, held = [], [], []
        for r in rows:
            if r.get('k') not in ('u', 'm'):
                continue
            for it in r['items']:
                nh, kinds, review = fix_line(it['h'])
                if it.get('anchor') and not (set(kinds) <= {'T12', 'T13'}):
                    continue   # כותרת הצד (u.0): רק מקש תקוע
                if review:
                    rev.append({'daf': r.get('daf'), 'ek': it['ek'], 'why': review, 't': plain(it['h'])[:200]})
                if not nh:
                    continue
                ek = it['ek']
                if ek in hot or ek.split('.')[0] in hot:
                    held.append({'daf': r.get('daf'), 'ek': ek, 'why': 'נערך היום בידי מיכאל - לא נגעתי'})
                    continue
                t0 += 1
                eds.append({'k': '%s~%d' % (ek, t0), 't': t0, 'was': plain(it['h']), 'now': plain(nh), 'wasH': it['h'], 'nowH': nh,
                            'daf': r.get('daf') or '', 'wasP': '', 'chokker': {'why': '+'.join(kinds), 'by': 'החוקר'}})
        # L25: הדרן כפול
        def hkey(t):
            return re.sub('[^א-ת]', '', re.sub('[%s]' % NIK, '', t.replace('+', '')).replace('הדרןעלך', '', 1) if False else
                          re.sub('[^א-ת]', '', re.sub('[%s]' % NIK, '', t.replace('+', ''))))
        hads = []
        for r in rows:
            for it in r['items']:
                t = plain(it['h'])
                if re.search('הדרן\\s*עלך', re.sub('[%s+]' % NIK, '', t)):
                    hads.append((r, it, t))
        for (r1, i1, t1), (r2, i2, t2) in zip(hads, hads[1:]):
            k1, k2 = hkey(t1), hkey(t2)
            k1 = k1[k1.find('הדרןעלך'):] if 'הדרןעלך' in k1 else k1
            if r2.get('k') != 'hadran' or r1 is r2 or not k2 or k1 != k2:
                continue
            if '+' not in t1 and not re.search('[A-Za-z]', t1) and r1.get('k') == 'hadran':
                continue
            ek = i1['ek']
            if ek in hot or ek.split('.')[0] in hot:
                held.append({'daf': r1.get('daf'), 'ek': ek, 'why': 'הדרן כפול שנערך היום - לא נגעתי'})
                continue
            t0 += 1
            eds.append({'k': '%s~%d' % (ek, t0), 't': t0, 'was': t1, 'now': '', 'wasH': i1['h'], 'nowH': '',
                        'daf': r1.get('daf') or '', 'wasP': '', 'chokker': {'why': 'L25', 'by': 'החוקר', 'keep': i2['ek']}})
        rep['masechtot'][s] = {'fixed': [{'daf': e['daf'], 'k': e['k'], 'was': e['was'], 'now': e['now'], 'why': e['chokker']['why']} for e in eds],
                               'review': rev, 'held': held}
        print('%-14s תיקונים %3d  לעיון %3d  נשמרו (חמים) %d' % (s, len(eds), len(rev), len(held)))
        if a.apply and eds:
            p = os.path.join(ROOT, 'data', 'edits', s + '.json')
            doc = json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else {'v': 1, 'slug': s, 'edits': []}
            have = {str(e.get('was')) + '|' + str(e.get('k', '')).split('~')[0] for e in doc.get('edits') or [] if e.get('chokker')}
            new = [e for e in eds if e['was'] + '|' + e['k'].split('~')[0] not in have]
            doc['edits'] = (doc.get('edits') or []) + new
            io.open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(doc, ensure_ascii=False, indent=1))
            total += len(new)
    # החוקר 8.12.2026: הרצה עם --only דרסה את הדוח של כל שאר המסכתות (310 שורות אבדו עד שוחזרו מ-git) - ממזגים לדוח הקיים
    _rp = os.path.join(ROOT, 'data', 'chokker', 'textfix.json')
    try:
        _old = json.load(io.open(_rp, encoding='utf-8'))
        _old.setdefault('masechtot', {}).update(rep['masechtot'])
        _old['when'] = rep['when']
        rep = _old
    except Exception:
        pass
    io.open(_rp, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(rep, ensure_ascii=False, indent=1) + '\n')
    print('נכתבו לשכבה:', total)


if __name__ == '__main__':
    main()
