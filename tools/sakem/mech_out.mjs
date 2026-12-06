/* פרומפט 113 (6.12.2026): השכבה המכנית על הצעות סכם שבתור הסקירה.
   לכל פריט שעדיין לא הוכרע (אין לו רשומה ב-data/sakem/decisions/<jid>.json) ושאינו בעבודה (status 'work' או נעילת
   עובד חיה), מריץ את SKC.mechFix (tools/sakem_core.js) על text: הקטנת סוגריים מרובעים, מחיקת עיטור צמוד לכותרת,
   ד"ה לפני הכותרת. כל תיקון נרשם ב-changes ("מכני: ...") ובשדה mech ({brk,hatz,dh}) לשורת הסיכום בראש הסקירה.
   בקרה: השומר (SKC.check + acceptErrs) לפני ואחרי - תיקון שמוסיף כשל אינו נכתב. פריט שהוכרע - לא נוגעים (גיבוב לפני
   ואחרי, והכלי עוצר אם השתנה).

     node tools/sakem/mech_out.mjs [--apply] [--only=eruvin,shabbat] [--report=data/sakem/audit/p113-out.json]
*/
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const SKC = require(path.join(ROOT, 'tools', 'sakem_core.js'));
const D = path.join(ROOT, 'data', 'sakem');
const arg = (k) => (process.argv.find((x) => x.startsWith('--' + k + '=')) || '').split('=').slice(1).join('=');
const APPLY = process.argv.includes('--apply');
const ONLY = arg('only') ? new Set(arg('only').split(',')) : null;
/* הדוח נכתב רק בהחלה (או ב---report), כדי שהרצת בדיקה לא תדרוס את דוח ההחלה האחרונה */
const REPORT = arg('report') || (APPLY ? path.join(D, 'audit', 'p113-out.json') : '');
const rd = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const sha = (x) => crypto.createHash('sha1').update(JSON.stringify(x)).digest('hex').slice(0, 16);

function lockLive(jid) {
  const f = path.join(ROOT, '.locks', 'sakem-' + jid + '.lock');
  if (!fs.existsSync(f)) return false;
  const m = fs.readFileSync(f, 'utf8').match(/\d{4}-\d\d-\d\dT[\d:.]+Z/);
  return !m || Date.now() - Date.parse(m[0]) < 3 * 3600e3;
}

const rep = { when: new Date().toISOString(), apply: APPLY, jobs: [], tot: { items: 0, fixed: 0, brk: 0, hatz: 0, dh: 0, refused: 0, decidedSame: 0 }, open: [] };
for (const fn of fs.readdirSync(path.join(D, 'out')).sort()) {
  if (!fn.endsWith('.json') || fn.endsWith('.old.json')) continue;
  const f = path.join(D, 'out', fn), o = rd(f), jid = o.jid;
  if (jid + '.json' !== fn) continue;
  if (ONLY && !ONLY.has(o.slug)) continue;
  if (o.status === 'work' || lockLive(jid)) { rep.jobs.push({ jid, skipped: 'בעבודה' }); continue; }
  let dec = {};
  try { dec = rd(path.join(D, 'decisions', jid + '.json')).dec || {}; } catch (e) {}
  const qf = path.join(D, 'queue', jid + '.json');
  const pk = fs.existsSync(qf) ? rd(qf) : null;
  const U = pk ? pk.units : [];
  const heads = U.filter((u) => /^perek-(start|range)$/.test(u.k)).map((u) => u.id);
  const decHash = sha((o.items || []).filter((x) => dec[x.iid]));
  const J = { jid, items: 0, fixed: 0, brk: 0, hatz: 0, dh: 0, refused: [] };
  for (const it of o.items || []) {
    if (dec[it.iid] || !it.text || it.nochange) continue;
    J.items++;
    let cx = {};
    if (it.kind === 'seg' && pk && Array.isArray(it.ids) && it.ids.length) {
      const a = U.findIndex((u) => u.id === it.ids[0]), b = U.findIndex((u) => u.id === it.ids[it.ids.length - 1]);
      if (a >= 0 && b >= a) cx = { hatz: U.slice(a, b + 1).filter((u) => u.k === 'hatz').map((u) => u.id), heads,
        before: SKC.toInter(U.slice(Math.max(0, a - 3), a)).text, after: SKC.toInter(U.slice(b + 1, b + 4)).text };
    }
    /* פריט "חסר מן הגמרא" - רק סוגריים (אין בו עיטורים ואין בו כותרות נעולות) */
    const r = it.kind === 'seg' ? SKC.mechFix(it.text, cx) : (() => { const b = SKC.mechBrk(it.text); return { text: b.text, changed: b.n > 0, n: { brk: b.n, hatz: 0, dh: 0 }, notes: b.n ? ['מכני: הקטנת סוגריים מרובעים (' + b.n + ')'] : [], open: b.open.length ? { brk: b.open } : {} }; })();
    if (r.open && Object.keys(r.open).length) rep.open.push({ jid, iid: it.iid, open: r.open });
    if (!r.changed) continue;
    if (it.kind === 'seg' && it.orig) {
      const errs = (t) => { const hd = SKC.hatzDel(it.orig, t); const e = SKC.check(hd.orig, hd.text, { before: cx.before, after: cx.after }).errs;
        return e.concat(SKC.acceptErrs(hd.orig, SKC.acceptPrep(hd.orig, hd.text).text)).filter((x) => !/קצר מהמקור|ארוך מהמקור|שם אמורא שאינו במקור|נוסח פסוק/.test(x)); };
      const e0 = new Set(errs(it.text)), e1 = errs(r.text).filter((x) => !e0.has(x));
      if (e1.length) { J.refused.push({ iid: it.iid, why: e1.slice(0, 3) }); continue; }
    }
    J.fixed++; J.brk += r.n.brk; J.hatz += r.n.hatz; J.dh += r.n.dh;
    it.text = r.text;
    it.changes = (it.changes || []).filter((c) => !/^מכני:/.test(c)).concat(r.notes);
    const m0 = it.mech || { brk: 0, hatz: 0, dh: 0 };
    it.mech = { brk: m0.brk + r.n.brk, hatz: m0.hatz + r.n.hatz, dh: m0.dh + r.n.dh, t: Date.now() };
    if (it.stat && r.n.hatz) it.stat.hatz = (it.stat.hatz || 0) + r.n.hatz;
  }
  if (sha((o.items || []).filter((x) => dec[x.iid])) !== decHash) { console.error('עצירה: פריט שהוכרע השתנה ב-' + jid); process.exit(2); }
  rep.tot.decidedSame += (o.items || []).filter((x) => dec[x.iid]).length;
  ['items', 'fixed', 'brk', 'hatz', 'dh'].forEach((k) => { rep.tot[k] += J[k]; });
  rep.tot.refused += J.refused.length;
  if (J.items) rep.jobs.push(J);
  if (APPLY && J.fixed) {
    const mt = { brk: 0, hatz: 0, dh: 0 };
    o.items.forEach((x) => { if (x.mech) { mt.brk += x.mech.brk; mt.hatz += x.mech.hatz; mt.dh += x.mech.dh; } });
    o.mech = mt;
    fs.writeFileSync(f, JSON.stringify(o, null, 1) + "\n");
  }
}
if (REPORT) { fs.mkdirSync(path.dirname(REPORT), { recursive: true }); fs.writeFileSync(REPORT, JSON.stringify(rep, null, 1) + '\n'); }
console.log(JSON.stringify(rep.tot));
rep.jobs.filter((j) => j.fixed || (j.refused && j.refused.length)).forEach((j) => console.log(j.jid, 'פריטים', j.items, 'תוקנו', j.fixed, 'סוגריים', j.brk, 'עיטורים', j.hatz, 'ד"ה', j.dh, j.refused.length ? 'נדחו ' + j.refused.length + ': ' + JSON.stringify(j.refused[0]) : ''));
