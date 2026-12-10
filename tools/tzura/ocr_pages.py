# -*- coding: utf-8 -*-
"""צורת הדף מסריקה (פרומפט 119, 9.12.2026): זיהוי (tesseract) ויישור לטקסט ספריא, לכל צד של מסכת.
מאחד את מה שנוסה בערכין מחוץ למאגר (shas-stage/ar_work: ocr_align.py + pilot_run.py), בלי שינוי בשיטה.
  uv run --with pypdfium2 python tools/tzura/ocr_pages.py <slug> <תיקיית הסריקות של המסכת> <תיקיית פלט> [--jobs 6]
הפלט (json לכל צד) נקרא ב-tools/tzura/from_ocr.py. צד שכבר יש לו פלט - מדולג (אפשר לעצור ולהמשיך).
"""
import os, re, csv, json, sys, glob, difflib, subprocess, tempfile, time
from multiprocessing import Pool

TESS = os.environ.get('TESSERACT', r'C:\Program Files\Tesseract-OCR\tesseract.exe')
TD = os.environ.get('TESSDATA_PREFIX', os.path.expanduser(r'~\AppData\Local\zohar-tools\tessdata'))
X0, X1, Y0, Y1 = 0.02, 0.98, 0.03, 0.97      # חיתוך הזיהוי: כל העמוד בלי השוליים
X_C0, X_C1, Y_C1 = 0.33, 0.68, 0.80           # טור הגמרא האמצעי, למדידת גובה האות
NIK = re.compile(r'[\u0591-\u05C7]')
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def norm(s):
    s = re.sub(r'<[^>]+>', '', s); s = NIK.sub('', s)
    return re.sub(r'[^א-ת]', '', s).translate(FIN)


def ocr_page(pdf_path, scale=float(os.environ.get('TZ_SCALE', '5.7'))):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(pdf_path)
    img = pdf[0].render(scale=scale).to_pil().convert('L'); W, H = img.size
    box = (int(W * X0), int(H * Y0), int(W * X1), int(H * Y1)); c = img.crop(box)
    d = tempfile.mkdtemp(); p = os.path.join(d, 'c.png'); c.save(p)
    env = dict(os.environ, TESSDATA_PREFIX=TD)
    r = subprocess.run([TESS, p, os.path.join(d, 'c'), '-l', 'heb', '--psm', '6', '--dpi', '300',
                        '-c', 'tessedit_create_tsv=1'], env=env, capture_output=True)
    tsv = os.path.join(d, 'c.tsv')
    if not os.path.exists(tsv):
        raise RuntimeError('tesseract נכשל: ' + r.stderr.decode('utf8', 'replace')[:300])
    rows = list(csv.DictReader(open(tsv, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
    ws = [dict(t=r['text'], l=int(r['left']), t0=int(r['top']), w=int(r['width']), h=int(r['height']))
          for r in rows if r['level'] == '5' and (r['text'] or '').strip()]
    return ws, (W, H), box


def align(ws, segs):
    ws = sorted(ws, key=lambda w: (round((w['t0'] + w['h'] / 2) / 28), -(w['l'] + w['w'])))
    stream = []; wl = []
    for wi, w in enumerate(ws):
        n = norm(w['t']); wl.append(len(n))
        stream += [(ch, wi) for ch in n]
    B = ''.join(c[0] for c in stream)
    A = ''; idx = []
    for s in segs:
        n = norm(s); idx.append((len(A), len(A) + len(n))); A += n
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False); mp = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1): mp[i1 + k] = j1 + k
    res = []; mw = []
    for si, (a0, a1) in enumerate(idx):
        js = [mp[i] for i in range(a0, a1) if i in mp]
        if js:
            cnt = {}
            for j in js: cnt[stream[j][1]] = cnt.get(stream[j][1], 0) + 1
            # מילה נחשבת לקטע רק כשרוב אותיותיה הותאמו אליו (לא אות בודדת שנבלעה ממילה של רש"י)
            wsl = [ws[wi] for wi, c in cnt.items() if c * 2 >= wl[wi]] or [ws[stream[j][1]] for j in js]
            mw += wsl
            res.append(dict(seg=si + 1, chars=a1 - a0, matched=len(js),
                            y0=min(w['t0'] for w in wsl), y1=max(w['t0'] + w['h'] for w in wsl), _w=wsl))
        else:
            res.append(dict(seg=si + 1, chars=a1 - a0, matched=0))
    return res, len(A), len(mp), mw


def one(job):
    """רוחב מלא (פרומפט 119, אחרי הוריות): החיתוך הצר ראה רק את רצועת האמצע, וגמרא שמתרחבת בתחתית הדף נשארה חלשה.
    עכשיו: זיהוי כל העמוד, גובה אות הגמרא נמדד במילים שהותאמו בטור האמצעי, ורק מילים בגובה הזה (לא רש"י ותוספות) מיושרות."""
    name, key, pdfp, segs, outp = job
    ws, (W, H), box = ocr_page(pdfp)
    ox, oy = box[0], box[1]
    cen = [w for w in ws if X_C0 * W <= ox + w['l'] + w['w'] / 2 <= X_C1 * W and oy + w['t0'] < Y_C1 * H]
    res, tot, m, mw = align(cen, segs)
    hs = sorted(w['h'] for w in mw) or [30]
    hg = hs[len(hs) // 2]
    cx = sorted(w['l'] + w['w'] / 2 for w in mw) or [X_C0 * W - ox, X_C1 * W - ox]
    lo, hi = cx[int(len(cx) * 0.04)], cx[min(len(cx) - 1, int(len(cx) * 0.96))]
    big = [w for w in ws if w['h'] >= 0.78 * hg]
    res2, tot2, m2, _ = align(big, segs)
    for r in res2:
        wsl = r.pop('_w', None)
        if wsl: r['words'] = [[w['l'], w['t0'], w['w'], w['h']] for w in wsl]   # השורות נבנות ב-from_ocr.py
    pad = 60
    json.dump(dict(page=name, key=key, W=W, H=H, box=box, col=[int(lo - pad), int(hi + pad)], hg=hg, total=tot2,
                   matched=m2, matched_pass1=m, mode='wide', segs=res2), open(outp + '.tmp', 'w', encoding='utf8'), ensure_ascii=False)
    os.replace(outp + '.tmp', outp)   # קובץ שנקטע באמצע (הפסקת חשמל, סגירת שיחה) לא ייחשב גמור
    return name, tot2, m2


def main():
    slug, scand, outd = sys.argv[1], sys.argv[2], sys.argv[3]
    jobs_n = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 6
    os.makedirs(outd, exist_ok=True)
    src = json.load(open(os.path.join(ROOT, 'data', 'sources', slug + '.json'), encoding='utf8'))
    jobs = []; missing = []
    for key, pg in src['pages'].items():
        daf = pg.get('daf'); m = re.match(r'^(\d+)([ab])$', daf or '')
        if not m or not pg.get('gemara'): continue
        f = '%03d%s' % (int(m.group(1)), m.group(2))
        pdfs = glob.glob(os.path.join(scand, '*_%s.pdf' % f))
        if not pdfs: missing.append(key); continue
        name = os.path.splitext(os.path.basename(pdfs[0]))[0]
        outp = os.path.join(outd, name + '.json')
        if os.path.exists(outp): continue
        jobs.append((name, key, pdfs[0], pg['gemara'], outp))
    if missing:
        print('אזהרה: צדדים בלי סריקה:', ' '.join(missing), flush=True)
    T0 = time.time(); done = 0; tot = m = 0
    with Pool(jobs_n) as pool:
        for name, t, mm in pool.imap_unordered(one, jobs):
            done += 1; tot += t; m += mm
            if done % 10 == 0 or done == len(jobs):
                print('%s %d/%d  %.0f%%  %ds' % (slug, done, len(jobs), 100.0 * m / max(1, tot), time.time() - T0), flush=True)
    print('סיום', slug, 'צדדים חדשים', done, 'חסרי סריקה', len(missing), flush=True)


if __name__ == '__main__':
    main()
