# -*- coding: utf-8 -*-
"""build_seo.py - כתובת קנונית והופעה בגוגל (מנה 4, 7.10.2026).

רץ בסוף הבנייה על site/ המוכן: מזריק לכל דף קנוני, תיאור, תגי שיתוף ונתונים
מובנים; כותב sitemap.xml, robots.txt, CNAME ודף "אודות". הכתובת הקנונית
היחידה היא BASE, בלי www. דפי עבודה (הגהה, מנהל, הגדרות) מסומנים noindex.
"""
import os, io, re, json, datetime, urllib.request
import perush_store

BASE = 'https://leokmei.com'
NAME = 'לאוקמי גירסא'
HOME_TITLE = 'לאוקמי גירסא · קיצור התלמוד הבבלי, קיצור הדף היומי וקיצור הש"ס'
HOME_DESC = ('לאוקמי גירסא - קיצור התלמוד הבבלי, דף אחר דף. '
             'קיצור הדף היומי, קיצור הש"ס, ומערכת לימוד אישית. חינם.')
API = 'https://leokmei-suggest.m7654301.workers.dev'
ORG = 'מכון לאוקמי גירסא'
# אתרי המכון ודף העמותה בגיידסטאר. ערוץ היוטיוב של השיעורים יתווסף כאן כשתהיה לו כתובת.
SAME_AS = ['https://nach.leokmei.com/', 'https://xn--8dbacdxfna0hp.com/', 'https://www.guidestar.org.il/organization/580693760']
NOINDEX = ('lamed.html', 'settings.html', 'done.html', 'admin-lamdim.html', 'admin-quiz.html', 'admin-prints.html', 'masechet.html', 'quiz.html')

ICONS = ('<meta property="og:image" content="%s/brand/og-image.png"><meta property="og:image:width" content="1200">'
         '<meta property="og:image:height" content="630"><meta property="og:image:alt" content="לאוקמי גירסא - קיצור התלמוד הבבלי">'
         '<meta property="og:image" content="%s/brand/icons/lamed-600.png"><meta property="og:image:width" content="600">'
         '<meta property="og:image:height" content="600">'
         '<meta name="twitter:card" content="summary_large_image">'
         '<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="/brand/icons/favicon-32.png">'
         '<link rel="icon" type="image/svg+xml" href="/brand/icons/favicon.svg"><link rel="mask-icon" href="/brand/icons/mask-icon.svg" color="#0b1c2a">'
         '<link rel="apple-touch-icon" href="/brand/icons/apple-touch-icon.png"><link rel="manifest" href="/manifest.webmanifest">'
         '<meta name="theme-color" content="#f4e5c5">') % (BASE, BASE)

# מעטפת קטנה לדפי טקסט פשוטים (אודות, מקורות): סרגל כחול עם השער הקטן
MINI_STYLE = ('@font-face{font-family:LGVilnaXB;src:url(fonts/vilna-xb.woff2) format("woff2");font-display:swap}'
              'html{background:#f4e5c5}body{margin:0;min-height:100vh;display:flex;flex-direction:column;background:#f4e5c5 url(brand/klaf/klaf.webp);color:#2a1708;font-family:serif;line-height:1.8}'
              'header.mh{background:linear-gradient(#fdf5e1,#f1dcae);border-bottom:2px solid #b98028;padding:8px 18px}'
              'header.mh a{display:inline-flex;align-items:center;gap:10px;text-decoration:none;font:400 25px/1.1 LGVilnaXB,serif;background:linear-gradient(180deg,#8f5a14 15%,#643a0a 50%,#99651c 68%,#54300a 90%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 1px 0 #fff1cc)}'
              'header.mh img{height:34px;width:auto;filter:brightness(.62) contrast(1.25)}main{flex:1 0 auto;box-sizing:border-box;width:100%;max-width:640px;margin:0 auto;padding:30px 18px}h1{font-size:28px;color:#3a1f08}a{color:#6e430c}')
MINI_HEADER = ('<header class="mh"><a href="index.html"><img src="brand/shaar-v2/shaar-zohar-96.webp" alt="">לאוקמי גירסא</a>'
               '<button type="button" class="mhsh lk-sh-btn" id="lkshbtn" onclick="if(window.LKShare)LKShare.site()" aria-label="שיתוף האתר" title="שיתוף האתר">שיתוף</button></header>')


def about_html():
    """דף האודות נבנה מהתבנית tools/about_template.html (8.10.2026). עדכון תוכן - רק בתבנית."""
    t = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'about_template.html'), encoding='utf-8').read()
    hdr_style = ('header.mh{background:linear-gradient(#fdf5e1,#f1dcae);border-bottom:2px solid #b98028;padding:8px 18px;display:flex;align-items:center;justify-content:space-between;gap:12px}'
                 'header.mh .mhsh{background:none;border:1px solid #b98028;border-radius:6px;color:#4a2a0a;font:700 15px serif;padding:6px 14px;min-height:40px;cursor:pointer}'
                 'header.mh a{display:inline-flex;align-items:center;gap:10px;color:#3a1f08;text-decoration:none;font:400 25px LGVilnaXB,serif}'
                 'header.mh img{height:32px;width:auto;filter:brightness(.62) contrast(1.25)}')
    return t.replace('/*MINI_STYLE*/', hdr_style).replace('<!--MINI_HEADER-->', MINI_HEADER)


# קישור גלוי ב-HTML של דף הבית אל נ"ך המפורש (נ"ך, פרומפט 10, 2.11.2026): שאר הדף נבנה ב-JavaScript
NACH_LINE = ('<p id="lmNachLink" style="text-align:center;margin:0;padding:10px 14px;font-size:15px">'
             '<a href="https://nach.leokmei.com/" style="color:#6e430c">נ״ך המפורש - פירוש משולב על כל הנ״ך</a></p>')

NOSCRIPT = ('<noscript><main style="max-width:640px;margin:20px auto;padding:0 18px;font-family:serif;line-height:1.8">'
            '<h1>לאוקמי גירסא - קיצור התלמוד הבבלי</h1>'
            '<p>קיצור הדף היומי וקיצור הש"ס, דף אחר דף. האתר פועל עם JavaScript.</p>'
            '<p><a href="masechtot.html">כל המסכתות</a> · <a href="yomi.html">הדף היומי היום</a> · '
            '<a href="about.html">אודות</a></p></main></noscript>')


def esc(s):
    return s.replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;')


def head_block(path, title, desc, noindex, ld=None):
    url = BASE + ('/' if path == 'index.html' else '/' + path)
    h = ['<link rel="canonical" href="%s">' % url,
         '<meta name="description" content="%s">' % esc(desc),
         '<meta property="og:type" content="website"><meta property="og:locale" content="he_IL">',
         '<meta property="og:site_name" content="%s">' % NAME,
         '<meta property="og:title" content="%s">' % esc(title),
         '<meta property="og:description" content="%s">' % esc(desc),
         '<meta property="og:url" content="%s">' % url,
         ICONS]
    if noindex:
        h.append('<meta name="robots" content="noindex,follow">')
    if ld:
        h.append('<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False))
    return ''.join(h)


def rewrite(site, fn, title, desc, noindex=False, ld=None, body_extra=None):
    p = os.path.join(site, fn)
    if not os.path.exists(p):
        return False
    h = io.open(p, encoding='utf-8').read()
    if 'rel="canonical"' in h:
        h = re.sub(r'<link rel="canonical"[^>]*>', '', h)
    h = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), h, count=1, flags=re.S)
    h = h.replace('</head>', head_block(fn, title, desc, noindex, ld) + '</head>', 1)
    if body_extra:
        h = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + body_extra, h, count=1)
    if fn == 'index.html' and NACH_LINE not in h:
        h = h.replace('</body>', NACH_LINE + '</body>', 1)
    io.open(p, 'w', encoding='utf-8').write(h)
    return True



def lessons_static():
    """שיעורי היוטיוב מן השרת (קריאה פתוחה), לנתונים מובנים ולטקסט סטטי בדף השיעורים.
    כשל בקריאה אינו מפיל את הבנייה, אך נרשם בקול: הדף יעלה בלי הרשימה הסטטית."""
    try:
        req = urllib.request.Request(API + '/lessons', headers={'User-Agent': 'leokmei-build/1.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode('utf-8')).get('items', [])
    except Exception as e:
        print('אזהרה SEO: קריאת השיעורים נכשלה, דף השיעורים ללא רשימה סטטית:', e)
        return []

def run(site, built, slug):
    now = datetime.date.today().isoformat()
    _about = about_html()
    if not perush_store.commentary_public():
        _about = _about.replace('הגמרא המנוקדת והפירוש מוצגים ברישיון, ומפורטים', 'הגמרא המנוקדת מוצגת ברישיון, ומפורטת')
    io.open(os.path.join(site, 'about.html'), 'w', encoding='utf-8').write(_about)
    io.open(os.path.join(site, 'CNAME'), 'w', encoding='utf-8').write('leokmei.com\n')
    import indexnow     # קובץ המפתח של IndexNow (בינג): ציבורי מעצם הגדרתו
    io.open(os.path.join(site, indexnow.KEY + '.txt'), 'w', encoding='utf-8').write(indexnow.KEY)
    io.open(os.path.join(site, 'robots.txt'), 'w', encoding='utf-8').write(
        'User-agent: *\nAllow: /\nDisallow: /galeria-lamed/\nDisallow: /sources/\nDisallow: /sk/\n\nSitemap: %s/sitemap.xml\n' % BASE)
    ld_home = [{'@context': 'https://schema.org', '@type': 'WebSite', '@id': BASE + '/#website', 'name': NAME, 'url': BASE + '/',
                'inLanguage': 'he', 'alternateName': ['לאוקמי גרסא', 'קיצור הדף היומי', 'קיצור התלמוד הבבלי', 'קיצור הש"ס'],
                'publisher': {'@id': BASE + '/#org'}},
               {'@context': 'https://schema.org', '@type': 'Organization', '@id': BASE + '/#org', 'name': ORG,
                'alternateName': NAME, 'legalName': 'מכון "לאוקמי גירסא" ירושלים (ע"ר)', 'url': BASE + '/', 'logo': BASE + '/brand/icons/lamed-600.png',
                'founder': {'@type': 'Person', 'name': 'הרב מיכאל פלעג'},
                'identifier': {'@type': 'PropertyValue', 'propertyID': 'מספר עמותה', 'value': '580693760'},
                'sameAs': SAME_AS}]
    urls = [('index.html', '1.0'), ('yomi.html', '0.9'), ('masechtot.html', '0.8'), ('shas.html', '0.7'),
            ('about.html', '0.4'), ('mekorot.html', '0.3')]
    rewrite(site, 'index.html', HOME_TITLE, HOME_DESC, ld=ld_home, body_extra=NOSCRIPT)
    # yomi.html הוא לוח הלומד; הדף שאמור לעלות על "קיצור הדף היומי" הוא hadaf-hayomi.html,
    # ולכן הכותרות שונות, כדי ששני הדפים לא יתחרו זה בזה.
    rewrite(site, 'yomi.html', 'לוח הדף היומי ומעקב לימוד · ' + NAME,
            'לוח הדף היומי של לאוקמי גירסא: הדף של היום, מעקב אחר הלימוד, ומעבר לקיצור של כל דף.')
    rewrite(site, 'masechtot.html', 'כל מסכתות הש"ס בקיצור · ' + NAME,
            'רשימת כל מסכתות התלמוד הבבלי, עם המסכתות שכבר עלו לאתר בקיצור לאוקמי גירסא.')
    rewrite(site, 'shas.html', 'מפת הש"ס · ' + NAME, 'מפת הש"ס לפי סדרים ומסכתות, עם התקדמות הלימוד.')
    rewrite(site, 'about.html', 'אודות · ' + NAME, 'על לאוקמי גירסא - קיצור התלמוד הבבלי: דרך הקיצור, ראשית המפעל, הסכמות גדולי ישראל וספרי המחבר.')
    rewrite(site, 'mekorot.html', 'מקורות · ' + NAME, 'המקורות והרישיונות של הגמרא והפירוש המוצגים באתר.' if perush_store.commentary_public() else 'המקור והרישיון של הגמרא המוצגת באתר.')
    items = lessons_static()
    ld_v = [{'@context': 'https://schema.org', '@type': 'VideoObject', 'name': l['title'],
             'description': 'שיעור על %s %s' % (l['slug'], l['from']), 'thumbnailUrl': l['thumb'],
             'uploadDate': datetime.date.fromtimestamp(l['t'] / 1000).isoformat(),
             'embedUrl': 'https://www.youtube-nocookie.com/embed/' + l['vid'],
             'contentUrl': 'https://www.youtube.com/watch?v=' + l['vid']} for l in items]
    ns = '<noscript><main style="max-width:640px;margin:20px auto;padding:0 18px;font-family:serif"><h1>שיעורים</h1><ul>' + ''.join(
        '<li><a href="https://www.youtube.com/watch?v=%s">%s</a></li>' % (l['vid'], esc(l['title'])) for l in items) + '</ul></main></noscript>'
    rewrite(site, 'shiurim.html', 'שיעורי גמרא בקיצור · ' + NAME,
            'שיעורי וידאו על הדף לפי מסכת ודף, ללומדי הדף היומי והש"ס, בצמוד לקיצור לאוקמי גירסא.',
            ld=ld_v or None, body_extra=ns)
    urls.append(('shiurim.html', '0.6'))
    for fn in NOINDEX:
        rewrite(site, fn, NAME, NAME, noindex=True)
    for m in built:
        fn = slug[m] + '.html'
        desc = ('מסכת %s בקיצור, דף אחר דף, מתוך קיצור התלמוד הבבלי של לאוקמי גירסא.' % m)
        ld = {'@context': 'https://schema.org', '@type': 'Book', 'name': 'מסכת %s בקיצור' % m,
              'inLanguage': 'he', 'url': BASE + '/' + fn, 'isPartOf': {'@type': 'WebSite', 'name': NAME, 'url': BASE + '/'}}
        hub = ('<noscript><main style="max-width:640px;margin:20px auto;padding:0 18px;font-family:serif"><h1>מסכת %s בקיצור</h1>'
               '<p><a href="%s/">רשימת כל דפי המסכת</a></p></main></noscript>') % (esc(m), slug[m])
        if rewrite(site, fn, 'מסכת %s בקיצור - לימוד אינטראקטיבי | %s' % (m, NAME), desc, ld=ld, body_extra=hub):
            urls.append((fn, '0.8'))
    import build_static
    st_urls, mlm = build_static.run(site, built, slug)
    # פרומפט 82: מפתח המושגים לכל הש"ס (מכותרות הנושא) - עמודים נקיים, במפה משלו
    import mafteach
    st_urls = list(st_urls) + mafteach.run(site, built, slug)
    write_sitemaps(site, urls, st_urls, mlm, slug)


def write_sitemaps(site, urls, st_urls, mlm, slug):
    """פרומפט 10: sitemap.xml הוא אינדקס; מפה אחת לדפים הראשיים ומפה לכל מסכת.
    רק כתובות סופיות שקיימות באתר; lastmod אמיתי מן המרשם (ובדפים הכלליים - בלי
    lastmod, כי אין להם תאריך תוכן אמיתי). כתובת שאינה קיימת עוצרת את הבנייה בקול."""
    rows = {}
    rev = {v: k for k, v in slug.items()}
    for fn, pr in urls:
        sl = fn[:-5] if fn.endswith('.html') and fn[:-5] in rev else None
        rows.setdefault('main', []).append((fn, pr, mlm.get(sl) if sl else None))
    for fn, pr, lm, grp in st_urls:
        rows.setdefault(grp, []).append((fn, pr, lm))
    missing, seen = [], set()
    for grp in rows:
        for fn, pr, lm in rows[grp]:
            path = os.path.join(site, fn, 'index.html') if fn.endswith('/') else os.path.join(site, fn)
            if not os.path.exists(path):
                missing.append(fn)
            if fn in seen:
                missing.append('כפול: ' + fn)
            seen.add(fn)
    if missing:
        raise SystemExit('עצירה: מפת האתר מכילה כתובות שאינן באתר: ' + ', '.join(missing[:10]))
    idx = ['<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    total = 0
    for grp in ['main'] + sorted(g for g in rows if g != 'main'):
        sm = ['<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        lms = []
        for fn, pr, lm in rows[grp]:
            loc = BASE + '/' if fn == 'index.html' else BASE + '/' + fn
            sm.append('<url><loc>%s</loc>%s<priority>%s</priority></url>' % (loc, ('<lastmod>%s</lastmod>' % lm) if lm else '', pr))
            if lm:
                lms.append(lm)
        sm.append('</urlset>')
        name = 'sitemap-%s.xml' % grp
        io.open(os.path.join(site, name), 'w', encoding='utf-8').write('\n'.join(sm))
        idx.append('<sitemap><loc>%s/%s</loc>%s</sitemap>' % (BASE, name, ('<lastmod>%s</lastmod>' % max(lms)) if lms else ''))
        total += len(rows[grp])
    idx.append('</sitemapindex>')
    io.open(os.path.join(site, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(idx))
    print('SEO: %d כתובות במפת האתר, ב-%d מפות' % (total, len(rows)))
