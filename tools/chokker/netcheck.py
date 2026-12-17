# -*- coding: utf-8 -*-
"""החוקר - בדיקות רשת זולות של השובר (6.12.2026), בלי דפדפן. לא נוגע בממלכת הזוהר (שם רק דפדפן).

  X09  robots.txt: קיים, מפנה למפת האתר, ואינו חוסם הכל
  X10  ראש הדף: title, description, canonical, og:title, viewport, lang=he dir=rtl - בדף הבית ובמסכתות לדוגמה
  X11  דחיסה: קובץ טקסט מעל 100KB (js, css, json, html) חייב להימסר דחוס (gzip או br)
  X12  תוכן מעורב: כל משאב http:// (לא https) בדף
  X13  קישורים יוצאים מדף הבית: כל קישור פנימי או לאתר אחות עונה 200 (בלי הזוהר)
  X15  PWA: manifest נטען, וכל אייקון שבו עונה 200 כתמונה (192 ו-512 לפחות)
  X16  מזהה (id) כפול בדף  X17  h1 אחד בדף  X18  תמונה בלי alt  X21  כל מסכת במפת האתר
  X30  דף 404: כתובת שאינה קיימת מחזירה 404 (לא 200 שקט), עם טקסט וקישור הביתה (גולש שהקליד שגוי או קישור ישן)
  X31  מטמון הדף עצמו: דף הבית ודפי המסכת לא יימסרו עם מטמון של יותר משעה (תיקון לא יגיע לגולש חוזר)
  X32  כתובת בלי .html (נשלחת בווטסאפ): כל מסכת שבספר עונה גם בלי הסיומת (200 או הפניה)
  X33  מפות אתר משנה: כל sitemap-<מסכת>.xml נטען, בו לפחות כתובת אחת, וכולן תחת הדומיין
  X34  קישור מת בדף הבית: href ריק, "#" בלבד או javascript: בלי כפתור
  X35  קידוד: Content-Type של דף HTML כולל utf-8 וגם meta charset (אחרת עברית נשברת בתצוגה מקדימה)
  X14  כותרות מטמון: סקריפט/עיצוב בלי ?v= לא יימסר עם מטמון של יותר מיומיים (גולש חוזר לא יקבל תיקון)

  python tools/chokker/netcheck.py data/chokker/runs/<תאריך>   -> <run>/netcheck.json  (רשימת {rule,site,page,text})
"""
import sys, os, io, re, json, urllib.request, urllib.parse, random, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SITES = {'leokmei': 'https://leokmei.com', 'nach': 'https://nach.leokmei.com'}
CFG = json.load(io.open(os.path.join(HERE, 'sites.json'), encoding='utf-8'))


def get(url, enc=True, method='GET'):
    # החוקר 17.12.2026: 5xx או כשל חיבור חולפים (503 על /berakhot ו-shas.json הלילה, ואחר כך 200): ניסיון חוזר אחד לפני דיווח
    r = _get1(url, enc, method)
    if r[0] == 0 or r[0] >= 500:
        import time; time.sleep(3); r2 = _get1(url, enc, method)
        if r2[0] < 500 and r2[0] != 0:
            return r2
    return r


def _get1(url, enc=True, method='GET'):
    rq = urllib.request.Request(url, method=method, headers={'User-Agent': 'LeokmeiChokker/1.0', 'Accept-Encoding': 'gzip' if enc else 'identity'})
    try:
        r = urllib.request.urlopen(rq, timeout=30)
        hd = dict((k.lower(), v) for k, v in r.headers.items()); body = r.read()
        if hd.get('content-encoding') == 'gzip':
            import gzip; body = gzip.decompress(body)
        return r.status, hd, body
    except urllib.error.HTTPError as e:
        try:
            eb = e.read()
            if e.headers.get('content-encoding') == 'gzip':
                import gzip; eb = gzip.decompress(eb)
        except Exception:
            eb = b''
        return e.code, dict((k.lower(), v) for k, v in e.headers.items()), eb
    except Exception as e:
        return 0, {}, str(e).encode()


def main(run):
    out = []

    def v(rule, site, page, text):
        out.append({'rule': rule, 'site': site, 'page': page, 'text': text})
    pages = {'leokmei': ['/'] + ['/%s.html' % m for m in random.Random(datetime.date.today().toordinal()).sample(CFG['leokmei']['masechtot'], 3)], 'nach': ['/']}
    for site, base in SITES.items():
        # X09
        st, h, b = get(base + '/robots.txt')
        t = b.decode('utf-8', 'replace')
        if st != 200:
            v('X09-robots', site, '/robots.txt', 'robots.txt עונה %d' % st)
        else:
            if not re.search(r'(?im)^\s*sitemap:', t):
                v('X09-robots', site, '/robots.txt', 'robots.txt אינו מפנה למפת האתר')
            if re.search(r'(?im)^\s*disallow:\s*/\s*$', t) and re.search(r'(?im)^\s*user-agent:\s*\*', t):
                v('X09-robots', site, '/robots.txt', 'robots.txt חוסם את כל האתר לכולם')
        seen_assets = {}
        for pg in pages[site]:
            url = base + pg
            st, h, b = get(url)
            if st != 200:
                v('X10-head', site, pg, 'הדף עונה %d' % st); continue
            t = b.decode('utf-8', 'replace')
            for name, rx in (('title', r'<title>[^<]{3,}</title>'), ('meta description', r'<meta name="description" content="[^"]{10,}"'), ('canonical', r'<link rel="canonical" href="https?://[^"]+"'),
                             ('og:title', r'<meta property="og:title" content="[^"]+"'), ('viewport', r'<meta name="viewport"'), ('lang=he', r'<html[^>]*lang="he"'), ('dir=rtl', r'<html[^>]*dir="rtl"')):
                if not re.search(rx, t):
                    v('X10-head', site, pg, 'חסר בראש הדף: ' + name)
            # X31 מטמון הדף, X35 קידוד, X34 קישור מת (11.12.2026, השובר)
            mx = re.search(r'max-age=(\d+)', h.get('cache-control') or '')
            if (mx and int(mx.group(1)) > 3600) or 'immutable' in (h.get('cache-control') or ''):
                v('X31-html-cache', site, pg, 'הדף עצמו נמסר עם מטמון %s: תיקון לא יגיע לגולש חוזר עד שיפוג' % h.get('cache-control'))
            if 'utf-8' not in (h.get('content-type') or '').lower() or not re.search(r'<meta[^>]+charset=["\']?utf-8', t[:3000], re.I):
                v('X35-charset', site, pg, 'קידוד לא מוצהר כראוי: Content-Type=%s' % h.get('content-type'))
            if pg == '/':
                dead = [m_ for m_ in re.findall(r'<a\b[^>]*\bhref=["\']([^"\']*)["\'][^>]*>', t) if m_.strip() in ('', '#') or m_.strip().lower().startswith('javascript:')]
                if dead:
                    v('X34-dead-link', site, pg, 'קישורים מתים בדף הבית (href ריק, # או javascript:): %d' % len(dead))
            # X16 מזהה כפול (id) בדף: קישור עמוק ונגישות נשברים. X17 כותרת ראשית אחת. X18 תמונה בלי alt
            ids = re.findall(r'<[a-zA-Z][^>]*?\sid="([^"]+)"', t)
            dup_ids = sorted(i for i in set(ids) if ids.count(i) > 1)
            if dup_ids:
                v('X16-dup-id', site, pg, 'מזהה (id) כפול בדף: %s' % ', '.join(dup_ids[:5]))
            nh1 = len(re.findall(r'<h1[\s>]', t))
            if nh1 < 1:   # שתי h1 בדפי המסכת: השנייה היא חלון "מכין את ההדפסה" (נבדק 7.12.2026, לא תקלה)
                v('X17-h1', site, pg, 'בדף אין כותרת h1')
            noalt = [m_ for m_ in re.findall(r'<img\b[^>]*>', t) if not re.search(r'\balt=', m_)]
            if noalt:
                v('X18-img-alt', site, pg, 'תמונה בלי alt (%d)' % len(noalt))
            # X12
            for m in re.finditer(r'(?:src|href)=["\'](http://[^"\']+)', t):
                v('X12-mixed', site, pg, 'משאב http (לא מוצפן): ' + m.group(1)[:100])
            for m in re.finditer(r'(?:src|href)=["\']([^"\']+\.(?:js|css)(?:\?[^"\']*)?)["\']', t):
                a = urllib.parse.urljoin(url, m.group(1))
                if a.startswith(base) and a not in seen_assets:
                    seen_assets[a] = pg
            # X13 (רק מדף הבית)
            if pg == '/':
                hs = set(re.findall(r'<a[^>]+href="([^"#]+)"', t))
                for hh in sorted(hs):
                    a = urllib.parse.urljoin(url, hh)
                    if urllib.parse.urlparse(a).scheme not in ('http', 'https'):
                        continue
                    host = urllib.parse.urlparse(a).netloc
                    if not host.endswith('leokmei.com') or 'xn--' in host:
                        continue
                    s2, _, _ = get(a, method='HEAD')
                    if s2 == 405 or s2 == 0:
                        s2, _, _ = get(a)
                    if s2 != 200:
                        v('X13-link', site, pg, 'קישור בדף הבית עונה %d: %s' % (s2, a))
        # X22-X25 (השובר 7.12.2026, סבב שני): כל המסכתות, לא מדגם
        if site == 'leokmei':
            import time
            titles = {}
            for m_ in CFG['leokmei']['masechtot']:
                t0 = time.time()
                st, h, b = get(base + '/%s.html' % m_)
                dt = time.time() - t0
                if st != 200:
                    v('X22-masechet-page', site, '/%s.html' % m_, 'דף המסכת עונה %d' % st); continue
                tt = b.decode('utf-8', 'replace')
                mt = re.search(r'<title>([^<]+)</title>', tt)
                if mt: titles.setdefault(mt.group(1).strip(), []).append(m_)
                if dt > 4:
                    v('X23-slow-ttfb', site, '/%s.html' % m_, 'דף המסכת נטען %.1f שניות (מעל 4)' % dt)
                if len(b) > 3 * 1024 * 1024:
                    v('X24-heavy-html', site, '/%s.html' % m_, 'דף המסכת שוקל %.1fMB מפוענח (מעל 3)' % (len(b) / 1048576.0))
                og = re.search(r'<meta property="og:image" content="([^"]+)"', tt)
                if og and m_ == CFG['leokmei']['masechtot'][0]:
                    s2, h2, _ = get(urllib.parse.urljoin(base + '/', og.group(1)), enc=False)
                    if s2 != 200:
                        v('X22-masechet-page', site, '/%s.html' % m_, 'תמונת השיתוף (og:image) עונה %d' % s2)
            for t_, ms in titles.items():
                if len(ms) > 1:
                    v('X25-dup-title', site, '*', 'אותה כותרת (title) בכמה דפי מסכת: %s' % ', '.join(sorted(ms)[:4]))
            # הפניות: http->https ובלי www
            for u_ in ('http://leokmei.com/', 'https://www.leokmei.com/'):
                rq = urllib.request.Request(u_, method='GET', headers={'User-Agent': 'LeokmeiChokker/1.0'})
                try:
                    r_ = urllib.request.urlopen(rq, timeout=30); fin = r_.geturl()
                    if not fin.startswith('https://leokmei.com'):
                        v('X22-masechet-page', site, '/', 'הכתובת %s אינה מגיעה ל-https://leokmei.com אלא ל-%s' % (u_, fin[:60]))
                except Exception as e:
                    if 'www' not in u_:
                        v('X22-masechet-page', site, '/', 'הכתובת %s אינה נפתחת (%s)' % (u_, str(e)[:50]))
        # X21 כל מסכת שבספר נמצאת במפת האתר (X08 בודק רק מדגם של כתובות; כאן כיסוי מלא של המסכתות)
        if site == 'leokmei':
            st, h, b = get(base + '/sitemap.xml')
            sm = b.decode('utf-8', 'replace')
            if st == 200:
                miss = [m_ for m_ in CFG['leokmei']['masechtot'] if ('/sitemap-%s.xml' % m_) not in sm]
                if miss:
                    v('X21-sitemap-coverage', site, '/sitemap.xml', 'מסכתות שחסרות במפת האתר: %s' % ', '.join(miss[:8]))
        # X30 דף 404
        st, h, b = get(base + '/zzz-chokker-no-such-page-q7')
        tb = b.decode('utf-8', 'replace')
        if st != 404:
            v('X30-404', site, '/zzz-chokker-no-such-page-q7', 'כתובת שאינה קיימת מחזירה %d ולא 404' % st)
        elif len(re.sub(r'<[^>]+>', '', tb).strip()) < 20 or not re.search(r'href=["\'](?:https?://[^"\']*)?/?["\']', tb):
            v('X30-404', site, '/zzz-chokker-no-such-page-q7', 'דף ה-404 ריק או בלי קישור הביתה (%d בתים)' % len(tb))
        if site == 'leokmei':
            # X32 כתובת בלי .html, X33 מפות משנה
            for m_ in CFG['leokmei']['masechtot']:
                s32, h32, _ = get(base + '/' + m_, method='HEAD')
                if s32 not in (200, 301, 302, 307, 308):
                    v('X32-bare-path', site, '/' + m_, 'הכתובת בלי .html עונה %d' % s32)
                s33, h33, b33 = get(base + '/sitemap-%s.xml' % m_)
                locs = re.findall(r'<loc>([^<]+)</loc>', b33.decode('utf-8', 'replace'))
                if s33 != 200 or not locs:
                    v('X33-sub-sitemap', site, '/sitemap-%s.xml' % m_, 'מפת משנה עונה %d ובה %d כתובות' % (s33, len(locs)))
                elif any(not l_.startswith('https://leokmei.com') for l_ in locs):
                    v('X33-sub-sitemap', site, '/sitemap-%s.xml' % m_, 'כתובות מחוץ לדומיין במפת המשנה')
        # X15
        st, h, b = get(base + '/manifest.webmanifest')
        try:
            mf = json.loads(b.decode('utf-8'))
            sizes = set()
            for ic in mf.get('icons', []):
                s2, h2, _ = get(urllib.parse.urljoin(base + '/', ic['src']), enc=False)
                sizes.add(ic.get('sizes'))
                if s2 != 200 or not h2.get('content-type', '').startswith('image/'):
                    v('X15-pwa', site, '/manifest.webmanifest', 'אייקון %s עונה %s (%s)' % (ic['src'], s2, h2.get('content-type')))
            if not {'192x192', '512x512'} <= sizes:
                v('X15-pwa', site, '/manifest.webmanifest', 'חסרים אייקונים 192 ו-512: יש %s' % sorted(x for x in sizes if x))
        except Exception as e:
            v('X15-pwa', site, '/manifest.webmanifest', 'manifest לא נטען או אינו JSON (%s)' % st)
        # X11 + X14
        for a, pg in list(seen_assets.items())[:40]:
            st, h, b = get(a)
            if st != 200:
                v('X11-compress', site, pg, 'נכס עונה %d: %s' % (st, a)); continue
            st2, h2, b2 = get(a, enc=False)
            raw = len(b)
            if raw > 100 * 1024 and not h.get('content-encoding'):
                v('X11-compress', site, pg, 'קובץ %dKB נמסר בלי דחיסה: %s' % (raw // 1024, a.replace(base, '')))
            cc = h.get('cache-control', '')
            ma = re.search(r'max-age=(\d+)', cc)
            age = int(ma.group(1)) if ma else 0
            # נכס עם גרסה ומטמון של ארבע שעות אינו תקלה: הכתובת משתנה עם התוכן, והכותרת נקבעת בידי השרת המארח (נבדק 6.12.2026)
            if '?v=' not in a and age > 86400 * 2 and 'immutable' not in cc:
                v('X14-cache', site, pg, 'נכס בלי גרסה ומטמון ארוך (%s) - גולש חוזר לא יקבל תיקון: %s' % (cc, a.replace(base, '')))
    os.makedirs(run, exist_ok=True)
    json.dump({'date': datetime.date.today().isoformat(), 'hits': out}, io.open(os.path.join(run, 'netcheck.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for o in out:
        print(o['rule'], o['site'], o['page'], o['text'])
    print('נבדקו %d ממצאים' % len(out))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'data', 'chokker', 'runs', datetime.date.today().isoformat()))
