# -*- coding: utf-8 -*-
"""פרומפט 104: הפקה ומדידה מול האתר החי (בלי בנייה מקומית), עם המנוע והפרופילים מן העץ.

  uv run --with playwright python tools/print/live_render.py --slug kiddushin --from "ב." --to "ג." \
      --profile a4-large --tos 1 --out out.pdf [--engine live] [--shot 1]

--engine live: המנוע שבאתר כמות שהוא (מצב "לפני"). ברירת המחדל: המנוע מן העץ.
הדוח כולל "pitch": המרחקים בין קווי שורות עוקבות בכל טור (בנקודות), ומונה של כל מרחק.
שורות עוקבות באותה פסקה תמיד במרווח השורה; הבדיקה היא בין פסקה לפסקה.
"""
import argparse, collections, json, os, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ENGINE = os.environ.get('LR_ENGINE') or os.path.join(ROOT, 'tools', 'print_engine.js')   # LR_ENGINE / LR_PROFILES: גרסה ישנה למדידת "לפני"
PROFILES = os.environ.get('LR_PROFILES') or os.path.join(HERE, 'profiles')
SITE = 'leokmei.com'

PROBE_DEFAULT = r"""
(() => {
  const PT = 96/72, out = [];
  document.querySelectorAll('.pg').forEach((pg, pi) => {
    pg.querySelectorAll('.pcol .ptx').forEach((tx, ci) => {
      const tr = tx.getBoundingClientRect(), lines = [];
      tx.querySelectorAll('.row').forEach(row => {
        const blocks = row.querySelectorAll(':scope > .main > p, :scope.dh > .main, :scope.nose > .main, :scope.hatz > .main, :scope.perek-start > .main');
        blocks.forEach(b => {
          if (!b.textContent.trim()) return;
          if (b.matches('.main') && b.querySelector(':scope > p')) return;
          const cs = getComputedStyle(b), r = b.getBoundingClientRect();
          const sc = b.offsetHeight ? b.getBoundingClientRect().height / b.offsetHeight : 1;   // B5: העמוד מוקטן בהתמרה - גובה השורה בפועל
          const lh = parseFloat(cs.lineHeight) * sc; if (!lh) return;
          const pt = (parseFloat(cs.paddingTop)||0)*sc, pb = (parseFloat(cs.paddingBottom)||0)*sc;
          const h = r.height - pt - pb, n = Math.max(1, Math.round(h/lh));
          const t0 = r.top + pt;
          if (r.bottom < tr.top - 1 || r.top > tr.top + tx.offsetHeight + 1) return;
          for (let k = 0; k < n; k++) {
            const y = t0 + (k+1)*lh;     // תחתית תיבת השורה
            if (y < tr.top + 1 || y > tr.top + tx.offsetHeight + 1.5) continue;   // שורה שנחתכה בתחתית הטור (ממשיכה בטור הבא) אינה נמדדת
            lines.push({y: y, lh: lh, fs: parseFloat(cs.fontSize), cls: (row.className + ' / ' + b.className).slice(0,60)});
          }
        });
      });
      lines.sort((a,b) => a.y - b.y);
      const d = [];
      for (let i = 1; i < lines.length; i++) d.push({pt: +((lines[i].y - lines[i-1].y)/PT).toFixed(2), lhPt: +(lines[i].lh/PT).toFixed(2), cls: lines[i].cls, fs: lines[i].fs});
      out.push({page: pi+1, col: ci, n: lines.length, d: d});
    });
  });
  return out;
})()
"""


def patched_mas(orig):
    js = orig.decode('utf-8')
    eng = open(ENGINE, encoding='utf-8').read()
    mk = '/* =================== מנוע הדפסה ל-PDF'
    s0 = js.find(mk)
    if s0 < 0:
        raise SystemExit('לא נמצא סמן המנוע ב-mas.js החי')
    s0 = js.rfind('\n', 0, s0) + 1
    return (js[:s0] + eng + '\n').encode('utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slug', required=True)
    ap.add_argument('--from', dest='frm', default='')
    ap.add_argument('--to', default='')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--pk', default='')
    ap.add_argument('--tos', default='1')
    ap.add_argument('--profile', default='a4-large')
    ap.add_argument('--engine', default='tree')
    ap.add_argument('--qs', default='')
    ap.add_argument('--out', required=True)
    ap.add_argument('--shot', default='', help='מספרי עמודים לצילום (מופרדים בפסיק)')
    ap.add_argument('--no-pdf', action='store_true')
    ap.add_argument('--probe', default='')
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    q = {'print': '1', 'tos': a.tos, 'duplex': '0', 'profile': a.profile, 'dry': '1'}
    if a.all:
        q['all'] = '1'
    else:
        q['from'] = a.frm; q['to'] = a.to or a.frm
        if a.pk:
            q['pk'] = a.pk
    if a.qs:
        q.update(dict(urllib.parse.parse_qsl(a.qs)))
    url = 'https://%s/%s.html?%s' % (SITE, a.slug, urllib.parse.urlencode(q))
    logs = []

    def handler(route):
        u = urllib.parse.urlparse(route.request.url)
        if u.hostname != SITE:
            return route.abort()
        path = urllib.parse.unquote(u.path).lstrip('/')
        if a.engine == 'tree' and path == 'mas.js':
            r = route.fetch()
            return route.fulfill(status=200, headers={'content-type': 'application/javascript; charset=utf-8'}, body=patched_mas(r.body()))
        if a.engine == 'tree' and path.startswith('print-profiles/'):
            fp = os.path.join(PROFILES, path.split('/', 1)[1])
            if os.path.exists(fp):
                return route.fulfill(status=200, headers={'content-type': 'application/json; charset=utf-8'}, body=open(fp, 'rb').read())
        return route.continue_()

    t0 = time.time()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('PRINT_CHROMIUM') or None, args=['--font-render-hinting=none'])
        ctx = b.new_context(viewport={'width': 794, 'height': 1123}, device_scale_factor=2 if a.shot else 1)
        ctx.route('**/*', handler)
        page = ctx.new_page()
        page.emulate_media(media='print')
        page.on('console', lambda m: logs.append('%s: %s' % (m.type, m.text)))
        page.on('pageerror', lambda e: logs.append('pageerror: %s' % e))
        page.goto(url, wait_until='domcontentloaded', timeout=180000)
        page.wait_for_function("window.__PRN && (window.__PRN.state==='done' || window.__PRN.state==='error' || window.__PRN.state==='blocked')", timeout=int(os.environ.get("LR_TIMEOUT","900000")))
        if page.evaluate('window.__PRN.state') != 'done':
            print('שגיאה:', page.evaluate('window.__PRN.error')); print('\n'.join(logs[-12:])); sys.exit(2)
        rep = page.evaluate('window.__PRN.report')
        page.evaluate('document.fonts.ready')
        page.wait_for_timeout(400)
        rep["pitch"] = page.evaluate(PROBE_DEFAULT)
        if a.probe:
            rep["probe"] = page.evaluate(open(a.probe, encoding="utf-8").read())
        if a.shot:
            for n in [int(x) for x in a.shot.split(',') if x]:
                el = page.query_selector_all('.pg')
                if n - 1 < len(el):
                    page.emulate_media(media='screen')
                    el[n-1].screenshot(path=a.out.replace('.pdf', '') + '-p%d.png' % n)
                    page.emulate_media(media='print')
        if not a.no_pdf:
            page.pdf(path=a.out, prefer_css_page_size=True, print_background=True)
        b.close()
    rep['seconds'] = round(time.time() - t0, 1)
    rep['console'] = [l for l in logs if not l.startswith('log:')][-15:]
    json.dump(rep, open(a.out + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    C = collections.Counter()
    for c in rep['pitch']:
        for d in c['d']:
            C[round(d['pt'], 1)] += 1
    print('עמודים=%d  שניות=%s' % (len(rep.get('pages') or []), rep['seconds']))
    print('מתיחה: stretched=%s holeStretched=%s unitStretched=%s perekStretched=%s squeezed=%s overSq=%s' % tuple(
        rep.get(k, 0) for k in ('stretched', 'holeStretched', 'unitStretched', 'perekStretched', 'squeezed', 'overSq')))
    print('מרחקים בין שורות (נק\' : מספר):', ', '.join('%s:%d' % (k, v) for k, v in sorted(C.items())))
    iss = collections.Counter(x.get('type') for x in rep.get('issues') or [])
    print('תקלות:', dict(iss))


if __name__ == '__main__':
    main()
