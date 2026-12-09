# -*- coding: utf-8 -*-
"""semantic_io.py - קלט/פלט לתיקון הסמנטי הבסיסי (21.11.2026, בקשת מיכאל על שבת).

שני מצבים, דרך push-edits-server.yml (שם יש מפתח המנהל ורשת):
  dump:<slug>   טוען את הדף החי בדפדפן (כמו כל גולש, אחרי /live), וכותב ליומן את מצב כל השורות
                כפי שהן על המסך (מפתח, סגנון פסקה, HTML, טקסט, כותרת הצד של השורה) - דחוס, בין סמנים.
  file:<path>   מעלה לנקודת הקליטה רק את העריכות שבקובץ (PUT /edits, מיזוג לפי מפתח וזמן).
"""
import os, sys, json, gzip, base64, time, subprocess, urllib.request

API = 'https://leokmei-suggest.m7654301.workers.dev'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

JS = r"""
() => {
  const out = [];
  const rows = [...document.querySelectorAll('#flow .row')];
  rows.forEach((r, ri) => {
    const anc = r.querySelector('.anchor');
    const side = anc ? anc.textContent : '';
    const dm = r.querySelector('.dafmark');
    const ps = [...r.querySelectorAll('.main p')];
    /* 9.12.2026 (פרומפט 135): גם ה-HTML והמפתח של כותרת הצד (sh/sek) ושל שורת כותרת (hh/hek), ומזהה השורה */
    const sx = anc ? {sh: anc.innerHTML, sek: anc.dataset.ek || ''} : {};
    const mn = r.querySelector('.main');
    if (!ps.length) out.push(Object.assign({ri, rid: r.id, rc: r.className, side, t: r.textContent.trim(), daf: dm ? (dm.dataset.daf || dm.textContent) : '',
      hh: mn ? mn.innerHTML : '', hek: mn ? (mn.dataset.ek || '') : '', ht: mn ? mn.textContent : ''}, sx));
    ps.forEach((p, pi) => out.push({ri, rid: r.id, sh: pi === 0 ? (sx.sh || '') : '', sek: pi === 0 ? (sx.sek || '') : '', pi, rc: r.className, side: pi === 0 ? side : '', ek: p.dataset.ek || '',
      c: p.className, h: p.innerHTML, t: p.textContent, daf: dm ? (dm.dataset.daf || dm.textContent) : ''}));
  });
  return out;
}
"""


def merge_windows(data):
    """כל בחירה בבורר הפרקים מציגה חלון של שני פרקים, והחלונות חופפים. מאחדים לרצף אחד בלי כפילות:
    מכל חלון לוקחים מן השורה הראשונה שמפתחה עוד לא נראה (עם שורות הכותרת שלפניה) והלאה."""
    by = {}
    for x in data:
        by.setdefault(x.get('ch', 0), []).append(x)
    out, seen = [], set()
    for ch in sorted(by):
        part = by[ch]
        i = next((k for k, x in enumerate(part) if x.get('ek') and x['ek'] not in seen), None)
        if i is None:
            continue
        # שורת p ראשונה שאינה פותחת את קבוצתה - חוזרים לפתיחת הקבוצה
        while i > 0 and part[i - 1]['ri'] == part[i]['ri']:
            i -= 1
        tail = {(y.get('rc'), y.get('t')) for y in out[-8:] if not y.get('ek')}
        while i > 0 and not part[i - 1].get('ek') and (part[i - 1].get('rc'), part[i - 1].get('t')) not in tail:
            i -= 1
        for x in part[i:]:
            if x.get('ek') and x['ek'] in seen:
                continue
            if x.get('ek'):
                seen.add(x['ek'])
            out.append(x)
    return out


def dump(slug):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        v = '/tmp/semvenv'
        if not os.path.exists(v):
            subprocess.run([sys.executable, '-m', 'venv', v], check=True)
            subprocess.run([v + '/bin/pip', 'install', '-q', 'playwright'], check=True)
        os.execv(v + '/bin/python', [v + '/bin/python', os.path.abspath(__file__), 'dump:' + slug])
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(channel='chrome')
        except Exception:
            subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium'], check=True)
            b = pw.chromium.launch()
        pg = b.new_page(viewport={'width': 1400, 'height': 900})
        pg.goto('https://leokmei.com/' + slug, wait_until='networkidle', timeout=180000)
        last = -1
        for _ in range(40):
            time.sleep(3)
            n = pg.evaluate("() => document.querySelectorAll('#flow .main p').length + '|' + document.querySelectorAll('#flow .row').length")
            if n == last:
                break
            last = n
        time.sleep(8)
        # 9.12.2026 (פרומפט 135): הדף מציג פרק אחד בכל פעם (בורר הפרקים #peresel). עוברים על כל הפרקים,
        # ומספרי השורות (ri) מוזזים לפי הפרק כדי שיישארו ייחודיים. מסכת בלי בורר - כמו קודם.
        nch = pg.evaluate("() => { const s = document.querySelector('#peresel'); return s ? s.options.length - 1 : 0 }")
        if nch > 1:
            data = []
            for ch in range(1, nch + 1):
                pg.select_option('#peresel', str(ch))
                last = -1
                for _ in range(40):
                    time.sleep(2)
                    n = pg.evaluate("() => document.querySelectorAll('#flow .main p').length + '|' + document.querySelectorAll('#flow .row').length")
                    if n == last:
                        break
                    last = n
                time.sleep(3)
                part = pg.evaluate(JS)
                for x in part:
                    x['ri'] += ch * 100000
                    x['ch'] = ch
                print('chapter', ch, 'lines', len(part), file=sys.stderr)
                data += part
            data = merge_windows(data)
        else:
            data = pg.evaluate(JS)
        base = pg.evaluate("""async () => {
          const src = [...document.scripts].map(s => s.src).find(s => /\\.data\\.js/.test(s));
          const t = await fetch(src).then(r => r.text());
          const D = (new Function(t + ';return DATA'))();
          const out = {};
          for (const p of D.pages) for (const u of p.units) if (u.lv) out[u.id] = {l: u.l, lv: u.lv};
          return out;
        }""")
        b.close()
    live = json.loads(urllib.request.urlopen(urllib.request.Request(API + '/live?slug=' + slug,
                      headers={'user-agent': 'Mozilla/5.0 leokmei-sem/1.0'}), timeout=120).read().decode('utf-8'))
    blob = base64.b64encode(gzip.compress(json.dumps({'rows': data, 'base': base, 'live': live.get('doc', {}).get('edits', [])},
                                                     ensure_ascii=False).encode('utf-8'))).decode('ascii')
    print('lines', len(data), 'live', len(live.get('doc', {}).get('edits', [])))
    print('=====SEMDUMP-BEGIN=====')
    for i in range(0, len(blob), 4000):
        print(blob[i:i + 4000])
    print('=====SEMDUMP-END=====')


def put_file(path):
    key = os.environ.get('LEOKMEI_ADMIN_KEY', '').strip()
    if not key:
        sys.exit('אין מפתח מנהל')
    req = json.load(open(os.path.join(HERE, path), encoding='utf-8'))
    body = json.dumps({'slug': req['slug'], 'edits': req['edits']}, ensure_ascii=False).encode('utf-8')
    r = urllib.request.Request(API + '/edits', data=body, method='PUT', headers={
        'content-type': 'application/json; charset=utf-8', 'x-admin-key': key, 'user-agent': 'Mozilla/5.0 leokmei-sem/1.0'})
    with urllib.request.urlopen(r, timeout=180) as resp:
        d = json.loads(resp.read().decode('utf-8'))
    print('OK sent', len(req['edits']), 'server', len((d.get('doc') or {}).get('edits') or []))


if __name__ == '__main__':
    a = sys.argv[1]
    if a.startswith('dump:'):
        dump(a[5:])
    elif a.startswith('file:'):
        put_file(a[5:])
