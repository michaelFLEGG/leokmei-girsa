/* סכם - דיאטת כללים (פרומפט 70, 19.11.2026). הצינור החסכוני (--lean) קורא ליבה קומפקטית + קבצי נושא לפי הצורך,
   במקום כל docs/sakem-lessons.md וכל data/sakem/learn/rules.json.

   המבנה (docs/sakem-lean/):
     core.md            ליבת סכם: כללי בעל הפרויקט הקבועים והגדרות ברכות פרק א - כלשונם (ראש sakem-lessons.md עד הסימון),
                        כללי העימוד הנלמדים (docs/כללי-עימוד-נלמדים.md) כלשונם, והלקחים שזוקקו לנושא "ליבה"
     topic-<נושא>.md    משנה / אגדתא / כותרות / עימוד / מחלוקות / השלמות / תהליך / מסכת-<slug>
     distilled.json     הכללים המזוקקים: {text, src:[מזהי מקור], topic, code, pairs} ו-{cancelled:[...], by, why}
     map.json           כל לקח מקורי (מזהה יציב לפי תוכן) -> core / topic:<נושא> / code / cancelled (ובמי)
   המקור המלא לא נמחק: sakem-lessons.md ו-rules.json נשארים כמות שהם (והעתק בארכיון docs/sakem-lean/archive/).

   אפס אובדן: `check` מוודא שכל לקח מקורי ממופה. לקח שנוסף אחרי הזיקוק (הלמידה ממשיכה לכתוב ל-sakem-lessons.md
   ול-rules.json) אינו הולך לאיבוד: `rules --lean` מדפיס אותו כלשונו תחת "לקחים חדשים שטרם זוקקו", עד הדחיסה הבאה.

   node tools/sakem/lean.mjs units            מפיק את רשימת הלקחים עם מזהים (לזיקוק)
   node tools/sakem/lean.mjs build <out*.json>  בונה את docs/sakem-lean מתוצאות הזיקוק ובודק אפס אובדן
   node tools/sakem/lean.mjs check            בודק שכל לקח ממופה (קוד יציאה 2 אם חסר; חדשים - רק אזהרה)

   פרומפט 109 (1.12.2026) - ספר כללים אחד (גרסה 2): docs/sakem-lessons.md נכתב מחדש כספר מאוחד (כרבע מאורכו),
   ונבנה מן המקור docs/sakem-lean/book-src.md, שבו כל כלל נושא את מזהי הלקחים שאוחדו בו (⟨D#⟩ ⟨F#⟩ ⟨L…⟩ ⟨R…⟩).
   בסוף הספר הכותרת הקבועה "לקחים חדשים שטרם אוחדו" - לשם כותבים לקחים חדשים (lessons-done), ומעל 30 מאחדים.
   node tools/sakem/lean.mjs book             בונה את הספר, map.json (גרסה 2) ו-units-snapshot.json; עוצר על לקח שאינו מכוסה
   בגרסה 2 rules (גם בלי --lean) מדפיס: הספר + כללי העימוד הנלמדים + לקחים חדשים + כללי rules.json שטרם אוחדו. */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const LESS = path.join(ROOT, 'docs', 'sakem-lessons.md');
const LRULES = path.join(ROOT, 'data', 'sakem', 'learn', 'rules.json');
const PAGIN = path.join(ROOT, 'docs', 'כללי-עימוד-נלמדים.md');
export const LD = path.join(ROOT, 'docs', 'sakem-lean');
/* הסימון בסוף החלק הקבוע של sakem-lessons.md: הכותרת הראשונה של לקחים שנלמדו מעריכות (מכאן - מזוקק) */
const FIXED_END = /^## מעריכות המנהל אחרי סכם בשבת פרקים ב-ג/; /* גרסה 1 (פרומפט 70) */
/* גרסה 2 (פרומפט 109): הכותרת הקבועה בסוף הספר. מה שמתחתיה - לקחים חדשים שטרם אוחדו */
/* פרומפט 109: עותק בארכיון לעולם אינו נדרס - אם השם תפוס, מוסיפים מספר (-2, -3...) */
function archPath(name, ext) {
  let p = path.join(LD, 'archive', name + ext);
  for (let i = 2; fs.existsSync(p); i++) p = path.join(LD, 'archive', name + '-' + i + ext);
  return p;
}
export const BOOK_END = '## לקחים חדשים שטרם אוחדו';
const BOOK_END_RE = /^## לקחים חדשים שטרם אוחדו/;
export const FRESH_MAX = 30;
const BOOK_SRC = path.join(LD, 'book-src.md');
/* גבולות הספר: v2 - הכותרת הקבועה (ושורות "> " מתחתיה הן הערה, לא לקח); v1 - הסימון הישן */
function bounds(L) {
  const j = L.findIndex((s) => BOOK_END_RE.test(s));
  if (j >= 0) return { v: 2, fixedEnd: j, start: j + 1 };
  const i = L.findIndex((s) => FIXED_END.test(s));
  return { v: 1, fixedEnd: i < 0 ? L.length : i, start: i < 0 ? L.length : i };
}
export const TOPICS = { 'ליבה': 'core', 'משנה': 'mishna', 'אגדתא': 'aggada', 'כותרות': 'titles', 'עימוד': 'layout', 'מחלוקות': 'disputes', 'השלמות': 'adds', 'תהליך': 'process' };

const norm = (t) => String(t || '').replace(/[֑-ׇ]/g, '').replace(/[*`_~]/g, '').replace(/\s+/g, ' ').trim();
export const hid = (pre, t) => pre + crypto.createHash('sha1').update(norm(t)).digest('hex').slice(0, 10);

/* כל הלקחים הניתנים לזיקוק: יחידות sakem-lessons.md אחרי החלק הקבוע, וכללי rules.json הפעילים */
export function units() {
  const L = fs.readFileSync(LESS, 'utf8').split('\n');
  const B = bounds(L), i0 = B.start;
  const out = []; let sec = B.v === 2 ? BOOK_END.slice(3) : '', cur = null;
  for (let i = i0; i < L.length; i++) { const s = L[i].replace(/\r$/, '');
    if (/^## /.test(s)) { sec = s.slice(3); cur = null; continue; }
    if (!s.trim() || (B.v === 2 && /^>/.test(s))) { cur = null; continue; }
    if (/^- /.test(s) || !cur) { cur = { line: i + 1, sec, text: s }; out.push(cur); } else cur.text += '\n' + s; }
  out.forEach((u) => { u.id = hid('L', u.text); });
  let R = []; try { R = JSON.parse(fs.readFileSync(LRULES, 'utf8')).rules || []; } catch (e) {}
  R.forEach((x, i) => { if (x.off) return; const text = x.text + (x.was && x.kind !== 'החלפת מילה' ? '\n  לפני: ' + x.was + '\n  אחרי: ' + x.now : '');
    out.push({ ri: i, sec: 'rules.json: ' + x.kind, text, id: hid('R', x.id || x.text), kind: x.kind }); });
  return { units: out, fixed: L.slice(0, B.fixedEnd).join('\n').replace(/\s+$/, ''), v: B.v };
}

function topicKey(t) {
  t = String(t || 'ליבה').trim();
  if (/^מסכת:/.test(t)) return 'masechet-' + t.slice(5).trim().toLowerCase().replace(/[^a-z-]/g, '');
  return TOPICS[t] || 'core';
}

export function loadMap() { try { return JSON.parse(fs.readFileSync(path.join(LD, 'map.json'), 'utf8')); } catch (e) { return null; } }

/* בדיקת אפס אובדן: כל לקח מקורי ממופה. מחזיר {missing:[...לקחים שאינם במפה], ok} */
export function check() {
  const M = loadMap();
  if (!M) return { ok: false, missing: [], why: 'אין docs/sakem-lean/map.json - טרם נבנה' };
  const { units: U } = units();
  const missing = U.filter((u) => !M.map[u.id]);
  const freshL = missing.filter((u) => u.id[0] === 'L').length;
  return { ok: true, missing, total: U.length, mapped: U.length - missing.length, v: M.v || 1, freshL, over: freshL > FRESH_MAX };
}

function build(files) {
  const { units: U, fixed } = units();
  const byOld = {}; /* מזהי הזיקוק (L<שורה> / R<אינדקס>) -> המזהה היציב */
  const snap = (() => { try { return JSON.parse(fs.readFileSync(path.join(LD, 'units-snapshot.json'), 'utf8')); } catch (e) { return null; } })();
  (snap || U).forEach((u) => { byOld[u.ri !== undefined ? 'R' + u.ri : 'L' + u.line] = u.id; });
  const D = []; files.forEach((f) => { D.push(...JSON.parse(fs.readFileSync(f, 'utf8'))); });
  const map = {}, dup = [], unknown = [];
  const put = (old, dest) => { const id = byOld[old] || (U.some((u) => u.id === old) || (snap || []).some((u) => u.id === old) ? old : null); if (!id) { unknown.push(old); return null; } if (map[id]) dup.push(old); map[id] = dest; return id; };
  const rules = [];
  D.forEach((x) => {
    if (x.cancelled) { const by = byOld[x.by] || x.by; (x.cancelled || []).forEach((o) => put(o, { to: 'cancelled', by, why: x.why || '' })); return; }
    const tk = x.code ? 'code' : topicKey(x.topic);
    const src = (x.src || []).map((o) => put(o, x.code ? { to: 'code', topic: topicKey(x.topic) } : { to: tk === 'core' ? 'core' : 'topic:' + tk })).filter(Boolean);
    rules.push({ text: String(x.text || '').trim(), src, topic: x.topic || 'ליבה', key: tk, code: !!x.code, pairs: x.pairs || undefined });
  });
  /* חסר = לקח שהיה לפני הזיקוק ולא מופה (עצירה). לקח שנוסף אחרי צילום הזיקוק - "חדש", מודפס כלשונו עד הדחיסה הבאה */
  const base = snap || U, inSnap = new Set(base.map((u) => u.id));
  const missing = base.filter((u) => !map[u.id]);
  const fresh = U.filter((u) => !inSnap.has(u.id) && !map[u.id]);
  if (fresh.length) console.log('לקחים שנוספו אחרי צילום הזיקוק (' + fresh.length + ') - יודפסו כלשונם ב-rules --lean עד הדחיסה הבאה.');
  fs.mkdirSync(path.join(LD, 'archive'), { recursive: true });
  const stamp = new Date().toISOString().slice(0, 10);
  fs.copyFileSync(LESS, archPath('sakem-lessons-' + stamp, '.md'));
  fs.copyFileSync(LRULES, archPath('learn-rules-' + stamp, '.json'));
  if (!snap) fs.writeFileSync(path.join(LD, 'units-snapshot.json'), JSON.stringify(U.map((u) => ({ id: u.id, line: u.line, ri: u.ri, sec: u.sec, text: u.text })), null, 0));
  fs.writeFileSync(path.join(LD, 'distilled.json'), JSON.stringify(rules, null, 1));
  fs.writeFileSync(path.join(LD, 'map.json'), JSON.stringify({ v: 1, built: new Date().toISOString(), units: U.length, map }, null, 0));
  /* הקבצים לקריאה */
  const by = {}; rules.forEach((r) => { (by[r.key] = by[r.key] || []).push(r); });
  const HE = Object.fromEntries(Object.entries(TOPICS).map(([a, b]) => [b, a]));
  const lines = (arr) => arr.map((r) => '- ' + r.text).join('\n');
  let core = '# ליבת סכם (פרומפט 70) - נבנה מ-sakem-lessons.md ומ-learn/rules.json ב-' + stamp + ' (tools/sakem/lean.mjs)\n' +
    'כל לקח מקורי ממופה לכאן, לקובץ נושא, לבדיקה בקוד או לביטול (docs/sakem-lean/map.json). **לקח כאן גובר על הכללים הכלליים, והמאוחר גובר.**\n\n' +
    '## א. כללי בעל הפרויקט הקבועים והגדרות ברכות פרק א - כלשונם\n' + fixed.replace(/^# .*\n/, '') + '\n\n';
  if (fs.existsSync(PAGIN)) core += '## ב. כללי העימוד שנלמדו ממיכאל במצב דפוס - כלשונם\n' + fs.readFileSync(PAGIN, 'utf8').replace(/^# .*\n/, '') + '\n\n';
  core += '## ג. לקחים מעריכות המנהל - מזוקקים\n' + lines(by.core || []) + '\n';
  fs.writeFileSync(path.join(LD, 'core.md'), core);
  Object.keys(by).filter((k) => k !== 'core' && k !== 'code').forEach((k) => {
    fs.writeFileSync(path.join(LD, 'topic-' + k + '.md'), '# ' + (HE[k] || k.replace('masechet-', 'מסכת ')) + ' - לקחים מזוקקים (פרומפט 70)\n\n' + lines(by[k]) + '\n'); });
  const code = by.code || [];
  fs.writeFileSync(path.join(LD, 'code.md'), '# נאכף אוטומטית בקוד - אינו נקרא בידי הכותב, רק שמו מופיע ב-rules --lean\n\n' + code.map((r) => '- ' + r.text + (r.pairs ? '\n  ' + r.pairs.map((p) => p[0] + '->' + p[1]).join(', ') : '')).join('\n') + '\n');
  const sz = (f) => fs.statSync(path.join(LD, f)).size;
  console.log('נבנה: ' + rules.length + ' כללים מזוקקים מ-' + U.length + ' לקחים. core.md ' + sz('core.md') + ' בתים; ' +
    fs.readdirSync(LD).filter((f) => /^topic-/.test(f)).map((f) => f + ' ' + sz(f)).join(', '));
  if (unknown.length) console.log('מזהים שאינם קיימים במקור (התעלמתי): ' + unknown.join(' '));
  if (dup.length) console.log('מזהים שמופו פעמיים (נשאר האחרון): ' + dup.join(' '));
  if (missing.length) { console.log('עצירה: ' + missing.length + ' לקחים לא מופו: ' + missing.map((u) => (u.line ? 'L' + u.line : 'R' + u.ri) + ' ' + u.text.slice(0, 60).replace(/\n/g, ' ')).join(' | ')); process.exit(2); }
  console.log('אפס אובדן: כל ' + base.length + ' הלקחים שזוקקו ממופים.');
}


/* ===== פרומפט 109: ספר כללים אחד ===== */
/* יחידות החלק הקבוע הישן (כללי בעל הפרויקט והגדרות ברכות א) - F + מזהה יציב, כמו units() */
function fixedUnits(text) {
  const L = String(text || '').split('\n'), out = []; let sec = '', cur = null;
  L.forEach((s, i) => { if (/^#{1,3} /.test(s)) { sec = s.replace(/^#+ /, ''); cur = null; return; }
    if (!s.trim()) { cur = null; return; }
    if (/^- /.test(s) || !cur) { cur = { line: i + 1, sec, text: s }; out.push(cur); } else cur.text += '\n' + s; });
  out.forEach((u) => { u.id = hid('F', u.text); });
  return out;
}
const readJ = (f, dflt) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { return dflt; } };

/* בונה את docs/sakem-lessons.md מ-book-src.md. כל לקח (חלק קבוע ישן F, לקח מזוקק L, כלל rules.json R, ולקח חדש מתחת לכותרת
   הקבועה) חייב להיות מכוסה בכלל אחד לפחות או בשורת ⟦רקע/בוטל⟧ - אחרת עצירה רועשת, ושום קובץ אינו נכתב. */
function book(opts) {
  const o = opts || {};
  const M0 = loadMap() || { map: {} };
  const snap = readJ(path.join(LD, 'units-snapshot.json'), []);
  const D = readJ(path.join(LD, 'distilled.json'), []);
  const cur = units();
  /* היחידות הבסיסיות: הצילום הקודם + F מן החלק הקבוע הישן (כשהספר עדיין בגרסה 1) + כל לקח חדש שטרם מופה */
  const base = new Map(); snap.forEach((u) => base.set(u.id, u));
  if (cur.v === 1) fixedUnits(cur.fixed).forEach((u) => { if (!base.has(u.id)) base.set(u.id, { id: u.id, line: u.line, sec: u.sec, text: u.text }); });
  cur.units.forEach((u) => { if (!base.has(u.id)) base.set(u.id, { id: u.id, line: u.line, ri: u.ri, sec: u.sec, text: u.text }); });
  const Fs = [...base.values()].filter((u) => u.id[0] === 'F');
  const src = fs.readFileSync(BOOK_SRC, 'utf8').split(/\r?\n/);
  const map = {}, bad = [];
  let rule = '';
  const take = (tok, dest) => {
    let ids = [];
    if (/^D\d+$/.test(tok)) { const d = D[+tok.slice(1) - 1]; if (!d || d.cancelled) { bad.push(tok); return; } ids = d.src || []; }
    else if (/^F\d+$/.test(tok)) { const u = Fs[+tok.slice(1) - 1]; if (!u) { bad.push(tok); return; } ids = [u.id]; }
    else if (/^[LRF][0-9a-f]{10}$/.test(tok)) { if (!base.has(tok)) { bad.push(tok); return; } ids = [tok]; }
    else { bad.push(tok); return; }
    ids.forEach((id) => {
      if (!map[id]) map[id] = Object.assign({ via: tok }, dest);
      else if (dest.rule && map[id].rule && map[id].rule !== dest.rule && !(map[id].also || []).includes(dest.rule)) (map[id].also = map[id].also || []).push(dest.rule);
    });
  };
  const out = [];
  src.forEach((line) => {
    if (/^%%/.test(line)) return;
    const bg = /^⟦\s*(רקע|בוטל)\s+([^:⟧]+)(?::\s*([^⟧]*))?⟧/.exec(line);
    if (bg) { bg[2].trim().split(/\s+/).forEach((t) => take(t, { to: bg[1] === 'בוטל' ? 'cancelled' : 'background', why: (bg[3] || '').trim() })); return; }
    const m = /^- \*\*([^\s.*]+)\./.exec(line); if (m) rule = m[1];
    const tl = []; const clean = line.replace(/\s*⟨([^⟩]*)⟩/g, (x, t) => { tl.push(...t.trim().split(/\s+/)); return ''; });
    tl.forEach((t) => take(t, { to: 'book', rule: rule || '?' }));
    out.push(clean);
  });
  /* הכיסוי: כל יחידה בסיסית ממופה (או שבוטלה כבר בזיקוק הקודם) */
  const missing = [];
  base.forEach((u, id) => { if (map[id]) return; const pc = M0.map[id]; if (pc && pc.to === 'cancelled') { map[id] = pc; return; } missing.push(u); });
  if (bad.length) { console.log('עצירה: אסימונים שאינם קיימים: ' + [...new Set(bad)].join(' ')); process.exit(2); }
  if (missing.length) { console.log('עצירה: ' + missing.length + ' לקחים אינם מכוסים בספר (הוסף ⟨מזהה⟩ לכלל או שורת ⟦רקע/בוטל⟧):\n' +
    missing.map((u) => u.id + ' ' + String(u.text).slice(0, 80).replace(/\n/g, ' ')).join('\n')); process.exit(2); }
  let txt = out.join('\n').replace(/\n{3,}/g, '\n\n').replace(/\s+$/, '');
  txt += '\n\n' + BOOK_END + '\n> כאן נכתבים לקחים חדשים (runner.mjs lessons-done) - כל לקח בשורה "- ...", קצר, עם מספר הכלל שהוא משנה. מעל ' + FRESH_MAX +
    ' - מאחדים אותם לגוף הספר: מוסיפים את מזהיהם ב-docs/sakem-lean/book-src.md ומריצים node tools/sakem/lean.mjs book.\n';
  if (/[⟨⟩⟦]/.test(txt)) { console.log('עצירה: נשארו אסימוני מקור בספר המודפס'); process.exit(2); }
  if (o.dry) { console.log('הרצה יבשה: ' + base.size + ' לקחים מכוסים, ' + Buffer.byteLength(txt) + ' בתים (היה ' + fs.statSync(LESS).size + ')'); return; }
  fs.mkdirSync(path.join(LD, 'archive'), { recursive: true });
  const stamp = new Date().toISOString().slice(0, 10);
  fs.copyFileSync(LESS, archPath('sakem-lessons-' + stamp + (cur.v === 1 ? '-v1' : ''), '.md'));
  fs.writeFileSync(LESS, txt);
  const snapOut = [...base.values()].map((u) => ({ id: u.id, line: u.line, ri: u.ri, sec: u.sec, text: u.text }));
  fs.writeFileSync(path.join(LD, 'units-snapshot.json'), JSON.stringify(snapOut, null, 0));
  fs.writeFileSync(path.join(LD, 'map.json'), JSON.stringify({ v: 2, built: new Date().toISOString(), book: 'docs/sakem-lessons.md', src: 'docs/sakem-lean/book-src.md', units: base.size, map }, null, 0));
  const cnt = {}; Object.values(map).forEach((x) => { cnt[x.to] = (cnt[x.to] || 0) + 1; });
  console.log('נבנה ספר הכללים: ' + Buffer.byteLength(txt) + ' בתים. ' + base.size + ' לקחים ממופים: ' + Object.entries(cnt).map(([k, v]) => k + ' ' + v).join(', ') + '. אפס אובדן.');
}

/* גרסה 2: הספר כולו (בלי פיצול לנושאים - הוא כבר קצר) + כללי העימוד הנלמדים + מה שטרם אוחד */
function bookText(M) {
  const cu = units(), parts = [cu.fixed];
  if (fs.existsSync(PAGIN)) parts.push('# כללי העימוד הנלמדים במצב דפוס (דרגה 2 בסולם העדיפות, כמו הגדרות ברכות א)\n' + fs.readFileSync(PAGIN, 'utf8').replace(/^# .*\r?\n/, ''));
  const fresh = cu.units.filter((u) => !M.map[u.id]);
  const fl = fresh.filter((u) => u.id[0] === 'L'), fr = fresh.filter((u) => u.id[0] === 'R');
  if (fl.length) parts.push('# ' + BOOK_END.slice(3) + ' (' + fl.length + ') - גוברים על מה שלמעלה כשהם מאוחרים\n' + fl.map((u) => u.text).join('\n') + (fl.length > FRESH_MAX ? '\n(מעל ' + FRESH_MAX + ' - יש לאחד לגוף הספר)' : ''));
  if (fr.length) parts.push('# מה סכם למד מעריכות המנהל - כללים שטרם אוחדו לספר (' + fr.length + ')\n' + fr.map((u) => '- ' + u.text).join('\n'));
  parts.push('# תזכורת צורה לכל קטע (מן הספר - לא חדש, אבל אסור לפספס)\n' + [
    'דובר או מילת מהלך שפותחים שורה - לכותרת צד קצרה (ב14, כ5), ומה שבכותרת נמחק מפתח השורה (ב11, כ3).',
    '(רווח) לפני גופא / ת"ר / אמר מר ולפני כל יחידה חדשה בלי כותרת (ב16). (מעוין) ברצף מימרות קצרות עצמאיות (הגדרה 30).',
    'יחידת רעיון אחת - שורה אחת (הגדרה 31); כשגולש - מקצרים (הגדרות 32, 40, 41), לא חותכים ולא משאירים שורה אלמנה.',
    'כל אזהרה שהשומר החזיר - מתקנים ושולחים שוב לפני הקטע הבא. אזהרה שנשארת - רק בנימוק ב-keep.'
  ].map((x) => '- ' + x).join('\n'));
  return { text: parts.join('\n\n'), topics: ['ספר הכללים'], fresh: fresh.length, v: 2 };
}

/* פלט rules --lean: ליבה + קבצי הנושא שהעבודה צריכה + לקחים חדשים שטרם זוקקו (כלשונם) */
export function leanText(pk, opts) {
  const o = opts || {};
  const M = loadMap(); if (!M) return null;
  if (M.v === 2) return bookText(M);
  const parts = [fs.readFileSync(path.join(LD, 'core.md'), 'utf8')];
  const units0 = (pk && pk.units) || [];
  const hasMishna = !units0.length || units0.some((u) => u.k === 'm' || /\[משנה|מתני/.test(u.t || u.text || ''));
  const want = ['titles', 'layout', 'disputes', 'aggada', 'adds'];
  if (hasMishna) want.unshift('mishna');
  if (o.process !== false) want.push('process');
  if (pk && pk.slug) want.push('masechet-' + pk.slug);
  const got = [];
  want.forEach((k) => { const f = path.join(LD, 'topic-' + k + '.md'); if (fs.existsSync(f)) { parts.push(fs.readFileSync(f, 'utf8')); got.push(k); } });
  /* נאכף בקוד - שם הכלל בלבד */
  try { const code = JSON.parse(fs.readFileSync(path.join(LD, 'distilled.json'), 'utf8')).filter((r) => r.code);
    const chk = code.filter((r) => !r.pairs), prs = code.filter((r) => r.pairs && r.pairs.length);
    if (chk.length) parts.push('# נאכף אוטומטית (השומר בודק ומזהיר או עוצר; אין צורך לזכור את הפירוט)\n' + chk.map((r) => '- ' + r.text.split(/[.:]/)[0].slice(0, 90)).join('\n'));
    /* החלפות המילה: רק בניסוח חדש, לא בנוסח מקור שלא נגעו בו, ותלויות הקשר. זוגות שנסתרו בכללים הקבועים הוצאו (cancelledPairs) */
    if (prs.length) parts.push('# החלפות מילה שמיכאל עושה - רק בניסוח חדש שלך; נוסח מקור שלא נגעת בו אינו משתנה, וכללי בעל הפרויקט הקבועים (26-29, 21) גוברים\n' + prs.map((r) => r.pairs.map((p) => p[0] + '->' + p[1]).join(', ')).join(', ')); } catch (e) {}
  const { units: U } = units();
  const fresh = U.filter((u) => !M.map[u.id]);
  if (fresh.length) parts.push('# לקחים חדשים שטרם זוקקו (' + fresh.length + ') - כלשונם, גוברים על מה שלמעלה\n' + fresh.map((u) => u.text).join('\n'));
  /* מבחן האיכות (פרומפט 70): בצינור החסכוני נמצאו פחות כותרות צד חדשות ויותר אזהרות שנשארו - תזכורת קצרה בסוף, מן הכללים הקבועים */
  parts.push('# תזכורת צורה לכל קטע (מן הכללים הקבועים - לא חדש, אבל אסור לפספס)\n' + [
    'דובר (תנא, אמורא, מפרש) או מילת מהלך (קשה, אלא, והא, ת"ש, מיתיבי) שפותחים שורה - לכותרת צד קצרה, גם כשהמימרא נכנסת בשורה אחת, ומה שבכותרת נמחק מפתח השורה.',
    '(רווח) לפני גופא / ת"ר / אמר מר ולפני כל יחידה חדשה בלי כותרת. (מעוין) ברצף מימרות קצרות עצמאיות (הגדרה 30).',
    'איחוד לשורה אחת (הגדרות 31, 34) - ואם גולש מ-52 התווים: מקצרים (ראשי תיבות, זנב ב-{הס:}, הגדרות 32, 40, 41), לא משאירים שורה גולשת ולא שורה אלמנה.',
    'כל אזהרה שהשומר החזיר (אלמנה, דובר לכותרת צד, שורה ארוכה, צירוף חוזר) - מתקנים ושולחים שוב לפני הקטע הבא. אזהרה שנשארת - רק בנימוק ב-keep.'
  ].map((x) => '- ' + x).join('\n'));
  return { text: parts.join('\n\n'), topics: got, fresh: fresh.length };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const c = process.argv[2];
  if (c === 'units') { const { units: U } = units(); console.log(JSON.stringify(U)); }
  else if (c === 'build') build(process.argv.slice(3));
  else if (c === 'book') book({ dry: process.argv.includes('--dry') });
  else if (c === 'check') { const r = check(); if (!r.ok) { console.log(r.why); process.exit(2); }
    console.log('ממופים ' + r.mapped + ' מתוך ' + r.total + (r.missing.length ? ' · ' + r.missing.length + ' חדשים שטרם אוחדו (מוצגים כלשונם ב-rules)' : ' · אפס אובדן') + (r.over ? '\nאזהרה: ' + r.freshL + ' לקחים תחת "' + BOOK_END.slice(3) + '" - מעל ' + FRESH_MAX + ', יש לאחד לגוף הספר (lean.mjs book)' : '')); }
  else console.log('units | build <out.json...> | book [--dry] | check');
}
