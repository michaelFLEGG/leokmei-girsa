/* פרומפט 118 (7.12.2026, העתק של order_p107.mjs, עם סינון פרקים): הזמנת סכם מלא לכל פרקי מסכת, בדיוק כמו הכפתור "סכם פרק".
   הכפתור שולח kind 'perek' (window.skpEnqueue('perek')), ולכן כאן kind 'perek' ולא 'seg'.
   הדף החי כמבקר, כל בקשה שאינה GET נלכדת ואינה נשלחת (כמו order ב-rule76.mjs, שלא שונה).
   node tools/sakem/order_p118.mjs arakhin:5,6,7,8,9 [--dry] */
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const OUT = path.join(ROOT, 'data', 'sakem', 'jobs-put');
const ARGV = process.argv.slice(2), DRY = ARGV.includes('--dry');
const SPEC = ARGV.filter((x) => !/^--/.test(x)).map((x) => { const [a, b] = x.split(':'); return { slug: a, only: b ? b.split(',').map(Number) : null }; });
const SLUGS = SPEC.map((x) => x.slug);
const { chromium } = require('playwright');
const br = await chromium.launch();
const report = [];
for (const slug of SLUGS) {
  const pg = await br.newPage(), caps = [];
  await pg.route('**/*', (r) => { const q = r.request(); if (q.method() !== 'GET') { if (/sakem\/job/.test(q.url())) caps.push(q.postData()); return r.fulfill({ status: 200, contentType: 'application/json', body: '{"ok":true}' }); } return r.continue(); });
  await pg.goto('https://leokmei.com/' + slug + '.html', { waitUntil: 'networkidle', timeout: 180000 });
  await pg.waitForTimeout(12000);
  const secs = await pg.evaluate(() => (window.skpAuto ? window.skpAuto.sections() : null));
  if (!secs) { report.push({ slug, err: 'הדף לא טען את סכם' }); await pg.close(); continue; }
  const ONLY = (SPEC.find((x) => x.slug === slug) || {}).only;
  for (const s of secs) {
    const n = s.si + 1, k0 = caps.length;
    if (ONLY && !ONLY.includes(n)) continue;
    await pg.evaluate((si) => window.skpAuto.enqueue(si, window.skpAuto.title(si) + ' · סכם מלא מחדש (פרומפט 118)', 'perek'), s.si);
    if (caps.length === k0) { report.push({ slug, perek: n, err: 'לא נלכדה חבילה' }); continue; }
    const body = caps[caps.length - 1], j = JSON.parse(body), u = j.packet.units || [];
    const txt = (x) => JSON.stringify(x);
    const pages = (j.packet.pages || []).map((p) => p.daf);
    report.push({ slug, perek: n, name: s.name, title: j.title, kind: j.kind, units: u.length, pages: pages.length,
      from: pages[0], to: pages[pages.length - 1], hadran: /הדרן/.test(txt(u.slice(-3))) });
    const f = path.join(OUT, slug + '-p' + n + '-p118.json');
    if (!DRY) fs.writeFileSync(f, body);
  }
  await pg.close();
}
await br.close();
console.log(JSON.stringify(report, null, 1));
