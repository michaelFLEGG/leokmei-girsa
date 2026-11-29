// פרומפט 103 (29.11.2026): הפקה ובדיקה מול האתר החי, בלי בנייה מקומית.
// הדף נטען מ-leokmei.com, ומנוע ההדפסה והפרופילים מוזרקים מן העץ (או ממנוע אחר, להשוואת לפני/אחרי).
//
//   node tools/print/booklet_live.mjs --slug berakhot --profile k9 --perakim all --out /tmp/x [--engine <קובץ>] [--live-engine] [--par 3]
//
// --perakim all : כל פרק לבדו, כמה במקביל, ואיחוד לקובץ אחד עם מספור רציף (pg0) - כמו "מסכת שלמה" בחלון ההדפסה.
// --perakim 1,2 : פרקים נבחרים (מספר סידורי), כל אחד לקובץ משלו.
// --live-engine : בלי הזרקה - המנוע שבאתר החי (לבדיקה אחרי הפריסה).
// בסוף: לכל פרק מספר העמודים וטביעה של שבירות השורות בכל עמוד (להשוואת A4/B5 לפני ואחרי).
import { createRequire as _cr } from 'module';
const { chromium } = _cr(import.meta.url)(process.env.PW_PATH || 'playwright');   // PW_PATH: נתיב להתקנה גלובלית
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const A = {};
for (let i = 2; i < process.argv.length; i++) { const k = process.argv[i]; if (k.startsWith('--')) { const v = process.argv[i + 1]; if (!v || v.startsWith('--')) A[k.slice(2)] = '1'; else { A[k.slice(2)] = v; i++; } } }
const SLUG = A.slug || 'berakhot', PROFILE = A.profile || 'k9', OUT = A.out || '/tmp/booklet', PAR = +(A.par || 3);
const SITE = 'https://leokmei.com';
const ENGINE = A['live-engine'] ? null : fs.readFileSync(A.engine || path.join(ROOT, 'tools', 'print_engine.js'), 'utf8');
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({ args: ['--font-render-hinting=none'] });

async function newCtx() {
  const ctx = await browser.newContext({ viewport: { width: 794, height: 1123 } });
  await ctx.route('**/*', async (route) => {
    const u = new URL(route.request().url());
    if (u.hostname !== 'leokmei.com' && !u.hostname.endsWith('workers.dev')) return route.abort();
    if (ENGINE && u.hostname === 'leokmei.com' && u.pathname === '/mas.js') {
      const r = await route.fetch(); let js = await r.text();
      const mk = '/* =================== מנוע הדפסה ל-PDF'; let s0 = js.indexOf(mk);
      if (s0 >= 0) { s0 = js.lastIndexOf('\n', s0) + 1; js = js.slice(0, s0) + ENGINE + '\n'; } else js = js + '\n' + ENGINE + '\n';
      return route.fulfill({ status: 200, contentType: 'application/javascript; charset=utf-8', body: js });
    }
    if (ENGINE && u.hostname === 'leokmei.com' && u.pathname.startsWith('/print-profiles/')) {
      const fp = path.join(ROOT, 'tools', 'print', 'profiles', decodeURIComponent(u.pathname.slice('/print-profiles/'.length)));
      if (fs.existsSync(fp)) return route.fulfill({ status: 200, contentType: 'application/json; charset=utf-8', body: fs.readFileSync(fp) });
    }
    return route.continue();
  });
  return ctx;
}

// רשימת הפרקים וטווחיהם, כמו בחלון ההדפסה
const ctx0 = await newCtx();
const p0 = await ctx0.newPage();
await p0.goto(`${SITE}/${SLUG}.html`, { waitUntil: 'load', timeout: 120000 });
await p0.waitForFunction('typeof D!=="undefined" && D.pages && D.pages.length', null, { timeout: 60000 });
const PER = await p0.evaluate(() => {
  const out = [], seen = {};
  D.pages.forEach((p) => { if (!(p.units || []).length) return; const k = (p.perek || '') + '|' + (p.perekName || ''); if (!p.perek) return;
    if (!seen[k]) { seen[k] = { key: k, from: p.daf, to: p.daf }; out.push(seen[k]); } else seen[k].to = p.daf; });
  return { list: out, masechet: D.masechet };
});
await ctx0.close();
console.log('פרקים:', PER.list.length, PER.list.map((x) => x.key.split('|')[0] + ' ' + x.from + '-' + x.to).join(' / '));

async function renderOne(pk, pg0, file) {
  const ctx = await newCtx(); const page = await ctx.newPage(); const logs = [];
  page.on('pageerror', (e) => logs.push('pageerror: ' + e));
  await page.emulateMedia({ media: 'print' });
  await page.addInitScript(() => { try { localStorage.setItem('lg-prn-svc', '1'); } catch (e) { } });
  const q = new URLSearchParams({ print: '1', tos: '0', duplex: A.duplex || '0', profile: PROFILE, from: pk.from, to: pk.to, pk: pk.key });
  if (pg0) q.set('pg0', String(pg0));
  if (A.qs) for (const [k, v] of new URLSearchParams(A.qs)) q.set(k, v);
  const t0 = Date.now();
  await page.goto(`${SITE}/${SLUG}.html?${q}`, { waitUntil: 'domcontentloaded', timeout: 180000 });
  await page.waitForFunction("window.__PRN && (window.__PRN.state==='done' || window.__PRN.state==='error')", null, { timeout: 600000 });
  const st = await page.evaluate('window.__PRN.state');
  if (st !== 'done') { const er = await page.evaluate('window.__PRN.error'); await ctx.close(); throw new Error(pk.key + ': ' + er + ' ' + logs.join(' ')); }
  // טביעת העמודים: לכל עמוד הטקסט של השורה הראשונה והאחרונה בכל טור, ומספר העמוד המודפס
  const fp = await page.evaluate(() => [].map.call(document.querySelectorAll('#prnout > .pg, .pg'), (pg) => {
    const n = (pg.querySelector('.pnum') || {}).textContent || '';
    const t = (pg.innerText || '').replace(/\s+/g, ' ').trim();
    return n + '|' + t.length + '|' + t.slice(0, 40) + '|' + t.slice(-40);
  }));
  const rep = await page.evaluate('({pages: window.__PRN.report.pages.length, warn: window.__PRN.report.warn, issues: (window.__PRN.report.issues||[]).length, pg0: window.__PRN.report.pg0, booklet: window.__PRN.report.booklet, qr: window.__PRN.report.qr})');
  await page.evaluate('document.fonts.ready');
  await page.waitForTimeout(400);
  if (file) await page.pdf({ path: file, preferCSSPageSize: true, printBackground: true });
  await ctx.close();
  return { key: pk.key, secs: Math.round((Date.now() - t0) / 1000), fp, ...rep };
}

let sel = PER.list.map((x, i) => ({ ...x, n: i + 1 }));
if (A.perakim && A.perakim !== 'all') { const want = A.perakim.split(',').map(Number); sel = sel.filter((x) => want.includes(x.n)); }
const results = [];
if (A.perakim === 'all' && A.merge !== '0') {
  // כמו בחלון ההדפסה: מעבר ראשון במקביל למספר העמודים, ומעבר שני במקביל עם pg0 הנכון לכל פרק (חוץ מן הראשון)
  const T0 = Date.now();
  const pool = async (items, fn) => { const res = new Array(items.length); let i = 0; await Promise.all(Array.from({ length: PAR }, async () => { while (i < items.length) { const k = i++; res[k] = await fn(items[k], k); } })); return res; };
  const first = await pool(sel, (pk, k) => renderOne(pk, 0, k === 0 ? path.join(OUT, `p${pk.n}.pdf`) : null));
  const counts = first.map((r) => r.pages); let acc = 0; const pg0s = counts.map((c) => { const v = acc; acc += c; return v; });
  console.log('עמודים לפי פרק:', counts.join(','), 'סה"כ', acc, 'אחרי', Math.round((Date.now() - T0) / 1000), 'שניות');
  const second = await pool(sel.slice(1), (pk, k) => renderOne(pk, pg0s[k + 1], path.join(OUT, `p${pk.n}.pdf`)));
  results.push(first[0], ...second);
  const { PDFDocument } = createRequire(import.meta.url)(path.join(HERE, 'pdf-lib.min.js'));   // אותה ספרייה שבאתר
  const outDoc = await PDFDocument.create();
  for (const pk of sel) { const d = await PDFDocument.load(fs.readFileSync(path.join(OUT, `p${pk.n}.pdf`))); (await outDoc.copyPages(d, d.getPageIndices())).forEach((p) => outDoc.addPage(p)); }
  const name = path.join(OUT, `${PER.masechet} - חוברת כיס 9x13.pdf`);
  fs.writeFileSync(name, await outDoc.save());
  console.log('איחוד:', name, outDoc.getPageCount(), 'עמודים,', Math.round((Date.now() - T0) / 1000), 'שניות');
} else {
  for (const pk of sel) { const r = await renderOne(pk, +(A.pg0 || 0), A.nopdf ? null : path.join(OUT, `${PROFILE}-p${pk.n}.pdf`)); results.push(r); console.log(pk.key, r.pages, 'עמודים', r.secs, 'שנ\''); }
}
fs.writeFileSync(path.join(OUT, `report-${PROFILE}.json`), JSON.stringify(results, null, 1));
await browser.close();
