# -*- coding: utf-8 -*-
"""בדיקת ההדפסה המוכנה מראש (פרומפט 115).

לכל פרק ווריאנט: (1) "הדפס" כמו גולש (בלי dry, בלי שירות) - חייב להוריד את הקובץ המוכן, בלי עימוד, ובתוך שניות;
(2) אותו דף בעימוד חי (noready=1) - כל עמוד בקובץ המוכן זהה לעמוד המקביל בעימוד החי (גיבוב של כל מילה ומיקומה בעמוד).
מול האתר החי (ברירת המחדל) או מול מראה מקומית (--site, ו---dev למנוע מן העץ). בקשות ההגבלה והרישום (/prn/) נחסמות בבדיקה,
כדי שלא ייספרו כהדפסה של גולש.
  uv run --with playwright --with pymupdf python tools/print/ready_test.py --slug berakhot --n 1 --vars a4t0,a4t1,b5t0,b5t1
"""
import argparse, hashlib, json, os, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def page_hashes(path):
    import pymupdf
    d = pymupdf.open(path)
    out = []
    for pg in d:
        w = pg.get_text('words')
        s = '\n'.join('%s %.1f %.1f' % (x[4], x[0], x[1]) for x in sorted(w, key=lambda x: (round(x[1], 1), round(x[0], 1), x[4])))
        out.append(hashlib.sha256(s.encode('utf-8')).hexdigest()[:16])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slug', required=True)
    ap.add_argument('--n', type=int, required=True)
    ap.add_argument('--vars', default='a4t0,a4t1,b5t0,b5t1')
    ap.add_argument('--site', default='', help='מראה מקומית; בלעדיה - האתר החי')
    ap.add_argument('--dev', action='store_true')
    ap.add_argument('--out', default='_work/ready-test')
    ap.add_argument('--mobile', action='store_true', help='דפדפן בגודל טלפון')
    ap.add_argument('--no-live', action='store_true', help='בלי השוואה לעימוד חי')
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    import render_pdf as RP
    os.makedirs(a.out, exist_ok=True)
    host = 'print.local' if a.site else 'leokmei.com'
    base = ('http://%s/' % host) if a.site else 'https://leokmei.com/'
    site = os.path.abspath(a.site) if a.site else ''
    man = None
    res = []
    foreign = set()

    def handler(route):
        u = urllib.parse.urlparse(route.request.url)
        if '/prn/' in u.path:
            return route.abort()
        if u.hostname not in (host,):
            if 'workers.dev' in (u.hostname or ''):
                return route.continue_()
            foreign.add(u.hostname)
            return route.abort()
        if not site:
            return route.continue_()
        path = urllib.parse.unquote(u.path).lstrip('/')
        if a.dev and path == 'mas.js':
            return route.fulfill(status=200, headers={'content-type': RP.MIME['.js']}, body=RP.patched_mas(site))
        if a.dev and path == a.slug + '.x.js':
            return route.fulfill(status=200, headers={'content-type': RP.MIME['.js']}, body=RP.patched_tail(site, a.slug, os.path.join(RP.ROOT, 'tosafot')))
        fp = os.path.normpath(os.path.join(site, path))
        if not fp.startswith(site) or not os.path.isfile(fp):
            return route.fulfill(status=404, body=b'')
        ext = os.path.splitext(fp)[1].lower()
        route.fulfill(status=200, headers={'content-type': RP.MIME.get(ext, 'application/pdf' if ext == '.pdf' else 'application/octet-stream')}, body=open(fp, 'rb').read())

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('PRINT_CHROMIUM') or None, args=['--font-render-hinting=none'])
        vp = {'width': 390, 'height': 844} if a.mobile else {'width': 794, 'height': 1123}
        ctx = b.new_context(viewport=vp, accept_downloads=True, is_mobile=a.mobile, has_touch=a.mobile)
        ctx.route('**/*', handler)
        pg = ctx.new_page()
        if a.site:
            man = json.load(open(os.path.join(site, 'print', a.slug + '.json'), encoding='utf-8'))
        else:
            pg.goto(base + 'print/' + a.slug + '.json')
            man = json.loads(pg.inner_text('body'))
        # מפתח הפרק ודפיו - מן הסריקה שבדף עצמו
        pg.goto(base + a.slug + '.html?' + urllib.parse.urlencode({'print': '1', 'from': 'ב.', 'prnsigs': '1', 'dry': '1'}), wait_until='domcontentloaded', timeout=180000)
        pg.wait_for_function("window.__PRN&&(window.__PRN.state==='done'||window.__PRN.state==='error')", timeout=300000)
        sg = pg.evaluate('window.__PRN.sigs')
        c = sg['ch'][str(a.n)]
        for v in a.vars.split(','):
            if v not in c['sig']:
                continue
            e = man['ch'].get(str(a.n), {}).get(v)
            q = {'print': '1', 'from': c['from'], 'to': c['to'], 'pk': c['pk'], 'tos': '1' if v.endswith('t1') else '0',
                 'duplex': '0', 'profile': ('b5' if v.startswith('b5') else 'a4') + 'lg', 'autoprint': '1'}
            r = {'var': v, 'scanSig': c['sig'][v], 'manSig': e and e.get('sig')}
            # (1) כמו גולש
            pg2 = ctx.new_page()
            t0 = time.time()
            try:
                with pg2.expect_download(timeout=90000) as dl:
                    pg2.goto(base + a.slug + '.html?' + urllib.parse.urlencode(q), wait_until='domcontentloaded', timeout=180000)
                fp = os.path.join(a.out, '%s-%d-%s-ready.pdf' % (a.slug, a.n, v))
                dl.value.save_as(fp)
                r['downloadSecs'] = round(time.time() - t0, 1)
                r['downloadName'] = dl.value.suggested_filename
                r['ready'] = pg2.evaluate('window.__PRN&&window.__PRN.ready')
                r['readyFile'] = fp
            except Exception as ex:
                r['downloadError'] = str(ex)[:200]
                r['state'] = pg2.evaluate('window.__PRN&&{s:window.__PRN.state,stale:window.__PRN.report&&window.__PRN.report.readyStale,sig:window.__PRN.report&&window.__PRN.report.sig}')
            pg2.close()
            # (2) עימוד חי באותו רגע
            if not a.no_live:
                q2 = dict(q, noready='1')
                q2.pop('autoprint')
                pg3 = ctx.new_page()
                pg3.emulate_media(media='print')
                t0 = time.time()
                pg3.goto(base + a.slug + '.html?' + urllib.parse.urlencode(q2), wait_until='domcontentloaded', timeout=180000)
                pg3.wait_for_function("window.__PRN&&(window.__PRN.state==='done'||window.__PRN.state==='error'||window.__PRN.state==='blocked')", timeout=1200000)
                r['liveSecs'] = round(time.time() - t0, 1)
                r['liveSig'] = pg3.evaluate('window.__PRN.report&&window.__PRN.report.sig')
                pg3.evaluate('document.fonts.ready')
                pg3.evaluate('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
                pg3.wait_for_timeout(400)
                lf = os.path.join(a.out, '%s-%d-%s-live.pdf' % (a.slug, a.n, v))
                pg3.pdf(path=lf, prefer_css_page_size=True, print_background=True)
                pg3.close()
                if r.get('readyFile'):
                    h1, h2 = page_hashes(r['readyFile']), page_hashes(lf)
                    r['pages'] = [len(h1), len(h2)]
                    r['identical'] = h1 == h2
                    r['diffPages'] = [i + 1 for i in range(max(len(h1), len(h2))) if i >= len(h1) or i >= len(h2) or h1[i] != h2[i]]
            print(json.dumps(r, ensure_ascii=False))
            res.append(r)
        b.close()
    ok = all(x.get('ready') and (a.no_live or x.get('identical')) for x in res) and res
    print('זרים שנחסמו:', sorted(foreign) or 'אין')
    print('תוצאה:', 'עבר' if ok else 'נכשל')
    json.dump({'results': res, 'foreign': sorted(foreign)}, open(os.path.join(a.out, 'ready-test-%s-%d.json' % (a.slug, a.n)), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
