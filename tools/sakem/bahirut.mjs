#!/usr/bin/env node
// bahirut.mjs - סבב "בהירות הסוגיה" על מסכת שלמה מן הענן (22.12.2026). הנוהל: docs/bahirut-shas.md
//
//   read <slug> <log>            פענוח יומן dump-pages (rules=PACKETS) אל _work/bahirut/<slug>.json
//   order <slug> [1-6]           הזמנת עבודה לכל פרק מן הנוסח החי, ב-data/sakem/jobs-put (הנוסח שבהן הוא גם הגיבוי)
//   scan <slug> [פרק]            מועמדים לתיקון שהקוד מוצא לבד: כותרות כפולות, תירוץ בשם אמורא באמצע שורה, שם לא מסומן
//   build <jid> <edits.json>     הרכבת plan.json ו-batch.json (ל-runner plan / put) מן העריכות בלבד
//   verify <slug>                אחרי הקבלה: כל שורה שהוצעה נמצאת בנוסח החי שנמשך מחדש ב-read
//
// עריכה: {"u":<מזהה>,"old":"...","new":"...","why":"בה1: ..."} · {"before":<מזהה>,"text":"...","why":"..."} · {"after":<מזהה>,"text":"...","why":"..."}
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const SKC = createRequire(import.meta.url)(path.join(ROOT, 'tools/sakem_core.js'));
const MARK = 'בהירות הש"ס (קבלה אוטומטית)';
const WORK = path.join(ROOT, '_work/bahirut');
const json = p => JSON.parse(fs.readFileSync(p, 'utf8'));
const die = m => { console.error('עצירה: ' + m); process.exit(1); };
const live = slug => { const p = path.join(WORK, slug + '.json'); return fs.existsSync(p) ? json(p) : die('אין נוסח חי. קודם read ' + slug); };
const inter = units => SKC.toInter(units).text;
const plain = s => s.replace(/\[תוס'[^\]]*\]/g, '').replace(/\{[^{}:]{1,4}:/g, '').replace(/[{}]/g, '');
const bare = s => s.replace(/\[(?:דף|מקור|קבוע)[^\]]*\]\n?/g, '');
const isTitle = s => /^(?:\[כותרת-נושא|\(נושא\))/.test(bare(s));

function read(slug, log) {
  const b64 = [...fs.readFileSync(log, 'utf8').matchAll(/PKT ([A-Za-z0-9+/=]+)/g)].map(m => m[1]).join('');
  if (!b64) die('אין שורות PKT ביומן');
  const R = JSON.parse(zlib.gunzipSync(Buffer.from(b64, 'base64')));
  if (R.slug !== slug) die('ביומן נמצאת מסכת ' + R.slug);
  fs.mkdirSync(WORK, { recursive: true });
  fs.writeFileSync(path.join(WORK, slug + '.json'), JSON.stringify(R));
  R.packets.forEach(p => console.log(p.perek, p.title, p.packet.units.length + ' יחידות'));
  const open = R.jobs.filter(j => j.st === 'ready' || j.st === 'wait');
  console.log(open.length ? 'עבודות פתוחות במסכת: ' + open.map(j => j.jid + ' · ' + j.title).join(' | ') : 'אין עבודות פתוחות במסכת');
}

function order(slug, range) {
  const R = live(slug), day = new Date().toISOString().slice(0, 10);
  const open = R.jobs.filter(j => j.st === 'ready' && !(j.title || '').includes(MARK));
  if (open.length) die('יש במסכת הצעות שממתינות לסקירת המנהל, ואין לגעת בה: ' + open.map(j => j.jid).join(', '));
  const [lo, hi] = (range || '1-999').split('-').map(Number);
  for (const p of R.packets) {
    if (p.perek < lo || p.perek > (hi || lo)) continue;
    const packet = { ...p.packet };
    delete packet.job;
    // השרת דוחה עבודה שהיחידה הראשונה שלה נוספה בעורך (מזהה ארוך), והסנכרון כולו נופל: יחידה כזאת בראש הפרק נשארת מחוץ לסבב
    const first = packet.units.findIndex(u => Number(u.id) < 1e9);
    if (first > 0) console.log(`פרק ${p.perek}: ${first} יחידות בראש הפרק אינן בסבב (מזהה ארוך)`);
    packet.units = packet.units.slice(first);
    const f = `data/sakem/jobs-put/${slug}-p${p.perek}-bshas-${day}.json`;
    fs.writeFileSync(path.join(ROOT, f), JSON.stringify({ slug, kind: 'seg', perek: p.perek, title: `${p.title.replace(/\.$/, '')} · ${MARK}`, packet }));
    console.log(f);
  }
}

const AM = /(?:רבי|רב|ר'|רבא|רבה|אביי|שמואל|עולא|רבינא|ר"[א-ת]|ריב"ל|רי"ו|רנב"י|רבב"ח)(?![א-ת"'])/.source;
function scan(slug, perek) {
  for (const p of live(slug).packets) {
    if (perek && String(p.perek) !== String(perek)) continue;
    const T = p.packet.units.map(u => ({ id: u.id, t: inter([u]) }));
    T.forEach((x, i) => {
      const next = T[i + 1];
      if (next && isTitle(x.t) && isTitle(next.t) && bare(x.t).trim().split('\n').length === 1) console.log(`${p.perek} ⟦${x.id}⟧ כותרת כפולה: ${bare(x.t).trim()} || ${bare(next.t).split('\n')[0]}`);
      for (const l of bare(x.t).split('\n')) {
        if (/^\[(?:צד|כותרת|משנה)|^\(נושא\)/.test(l)) continue;
        if (new RegExp(`[!?] - \\{אם:\\s*[א-ת]?${AM}`).test(l)) console.log(`${p.perek} ⟦${x.id}⟧ תירוץ בשם אמורא באמצע שורה: ${l.slice(0, 160)}`);
        const out = l.replace(/\{(?:אם|פס|דה|מש|דמ):[^{}]*\}/g, '#');
        const m = new RegExp(`(?:^|[\\s,(])([ושכלמד]{0,2}${AM})(?=[\\s,:.]|$)`).exec(out);
        if (m && !/אהבה רבה|ורבה|מרבה/.test(out)) console.log(`${p.perek} ⟦${x.id}⟧ שם שאולי אינו מסומן (${m[1]}): ${l.slice(0, 160)}`);
      }
    });
  }
}

// קטעים של כ-15 עד 40 יחידות, שנחתכים רק לפני כותרת נושא או משנה, ועד 30 קטעים בפרק (מעל זה runner מחלק לחלקים)
function split(U) {
  const min = Math.max(12, Math.ceil(U.length / 30)), S = [];
  let a = 0;
  U.forEach((u, i) => { if (i - a >= min && U.length - i >= 6 && /^(?:\[כותרת-|\(נושא\)|\[משנה)/.test(bare(inter([u])))) { S.push([a, i - 1]); a = i; } });
  S.push([a, U.length - 1]);
  return S;
}

function build(jid, file) {
  const q = path.join(ROOT, `data/sakem/queue/${jid}.json`);
  if (!fs.existsSync(q)) die('העבודה עוד לא ירדה לתור: ' + jid);
  const U = json(q).packet.units, E = json(file), err = [], by = new Map();
  const S = split(U).map(([a, b], n) => {
    const units = U.slice(a, b + 1), T = new Map();
    let prev = 0;
    units.forEach((u, i) => { const L = inter(units.slice(0, i + 1)).split('\n'); T.set(String(u.id), L.slice(prev).join('\n')); prev = L.length; by.set(String(u.id), n); });
    return { from: units[0].id, to: units[units.length - 1].id, T, orig: inter(units), why: [] };
  });
  for (const e of Array.isArray(E) ? E : E.edits) {
    const id = String(e.u ?? e.before ?? e.after), s = S[by.get(id)];
    if (!s) { err.push('אין יחידה ' + id); continue; }
    const t = s.T.get(id);
    if (e.u !== undefined) {
      const n = t.split(e.old).length - 1;
      if (n !== 1) { err.push(`⟦${id}⟧ הנוסח הישן נמצא ${n} פעמים: ${e.old.slice(0, 70)}`); continue; }
      s.T.set(id, t.replace(e.old, () => e.new));
    } else if (e.before !== undefined) {
      const m = /^((?:\[(?:דף|מקור):[^\]]*\]\n)*)([\s\S]*)$/.exec(t);
      s.T.set(id, m[1] + e.text + '\n' + m[2]);
    } else s.T.set(id, t + '\n' + e.text);
    s.why.push(e.why || '');
  }
  if (err.length) die('עריכות שלא נקלטו:\n' + err.join('\n'));
  const check = Object.fromEntries(SKC.SELF_CHECK.map(x => [x[0], true]));
  const dir = path.join(WORK, jid);
  fs.mkdirSync(dir, { recursive: true });
  const title = s => plain((bare(s.orig).match(/(?:\[כותרת-[^:]*:|\(נושא\) )([^\n\]]+)/) || [, 'קטע'])[1]).trim();
  fs.writeFileSync(path.join(dir, 'plan.json'), JSON.stringify(S.map((s, i) => ({ from: s.from, to: s.to, sugya: i + 1, title: title(s) }))));
  const batch = S.map((s, i) => {
    const text = [...s.T.values()].filter(x => x !== '').join('\n');
    if (text === s.orig) return { seg: i + 1, nochange: true, check };
    return { seg: i + 1, text, point: title(s), check, keep: [], adds: [], read: [], missing: [], changes: [...new Set(s.why.filter(Boolean))].slice(0, 22) };
  });
  fs.writeFileSync(path.join(dir, 'batch.json'), JSON.stringify(batch));
  console.log(`${dir}: ${S.length} קטעים, ${batch.filter(x => !x.nochange).length} עם שינוי`);
}

function verify(slug) {
  const norm = s => plain(s).replace(/[\s*]+/g, ' ').trim();
  const have = new Set(live(slug).packets.flatMap(p => inter(p.packet.units).split('\n').map(norm)));
  let bad = 0, all = 0;
  for (const f of fs.readdirSync(path.join(ROOT, 'data/sakem/out')).filter(f => f.startsWith(slug + '-') && f.endsWith('.json'))) {
    const J = json(path.join(ROOT, 'data/sakem/out', f));
    if (!(J.title || '').includes(MARK)) continue;
    for (const x of J.items) {
      if (x.nochange) continue;
      const old = new Set(x.orig.split('\n').map(norm));
      for (const l of x.text.split('\n').map(norm)) if (l && !old.has(l)) { all++; if (!have.has(l)) { bad++; console.log(`חסר בנוסח החי · ${f} ${x.iid}: ${l.slice(0, 140)}`); } }
    }
  }
  console.log(`${slug}: ${all} שורות חדשות, ${bad} אינן בנוסח החי`);
  process.exit(bad ? 1 : 0);
}

const [cmd, a, b] = process.argv.slice(2);
const run = { read, order, scan, build, verify }[cmd];
if (!run || !a || ((cmd === 'read' || cmd === 'build') && !b)) die('שימוש: read <slug> <log> | order <slug> | scan <slug> [פרק] | build <jid> <edits.json> | verify <slug>');
run(a, b);
