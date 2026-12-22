#!/usr/bin/env node
// bahirut.mjs - סבב "בהירות הסוגיה" על מסכת שלמה מן הענן (22.12.2026). הנוהל: docs/bahirut-shas.md
//
//   read <slug> <log>            פענוח יומן dump-pages (rules=PACKETS) אל _work/bahirut/<slug>.json
//   order <slug> [1-6] [--until=<דף>]  הזמנת עבודה לכל פרק מן הנוסח החי, ב-data/sakem/jobs-put (הנוסח שבהן הוא גם הגיבוי)
//   scan <slug> [פרק]            מועמדים לתיקון שהקוד מוצא לבד: כותרות כפולות, תירוץ בשם אמורא באמצע שורה, שם לא מסומן
//   build <jid> <edits.json>     הרכבת plan.json ו-batch.json (ל-runner plan / put) מן העריכות בלבד
//   verify <slug>                אחרי הקבלה: כל שורה שהוצעה נמצאת בנוסח החי שנמשך מחדש ב-read
//   gate <jid|all>               שער הבטיחות: בסבב הזה גוף הסיכום אינו משתנה במילה. רץ אצל הכותב לפני finish, ושוב בשרת לפני הקבלה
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

function order(slug, range, until) {
  const R = live(slug), stamp = new Date().toISOString().slice(0, 16).replace(/[-:T]/g, '');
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
    // --until=<דף>: דף אחרון שאין לו פירוש במאגר הפרטי (הוריות יד.) נשאר מחוץ לסבב, במקום לעקוף את בדיקת המקורות (22.12.2026)
    if (until) {
      const k = packet.units.findIndex(u => u.daf === until);
      if (k <= 0) die('אין בפרק יחידה שמתחילה בדף ' + until);
      console.log(`פרק ${p.perek}: ${packet.units.length - k} יחידות מדף ${until} ואילך אינן בסבב`);
      packet.units = packet.units.slice(0, k);
    }
    const f = `data/sakem/jobs-put/${slug}-p${p.perek}-bshas-${stamp}.json`;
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
  const U = json(q).units, E = json(file), err = [], by = new Map();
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

// ---- שער הבטיחות (22.12.2026). הסבב מתקבל בלי סקירה, ולכן מה שמותר לו נאכף כאן ולא רק בהוראות:
// מותר: כותרות נושא, סימון שם, העברת שם לכותרת הצד, חלוקת שורה, ושורת "העולה". אסור: כל שינוי אחר במילים.
const words = s => plain(s).replace(/\((?:רווח|נקודה|מעוין|תשובה|רקע|משנה|דה)\)/g, ' ').replace(/[^א-תa-z0-9"'\s]/gi, ' ').replace(/''/g, '"').split(/\s+/).filter(w => /[א-ת0-9a-z]/i.test(w));
const bag = a => a.reduce((m, w) => m.set(w, (m.get(w) || 0) + 1), new Map());
const minus = (a, b) => { const m = bag(b); return a.filter(w => { const n = m.get(w) || 0; if (n) m.set(w, n - 1); return !n; }); };
function parts(text) {
  const r = { body: [], side: [], olam: [], titles: [], mishna: [], marks: [], names: [] };
  let inOlam = false, inMishna = false;
  for (const l of text.split('\n')) {
    r.marks.push(...(l.match(/\[(?:תוס'|מס|דף|משנה|קבוע)[^\]]*\]/g) || []));
    if (/^\[משנה/.test(l)) { inMishna = true; inOlam = false; continue; }
    if (/^\[גמרא/.test(l)) { inMishna = false; inOlam = false; continue; }
    if (/^\[(?:דף|מקור|קבוע)/.test(l)) continue;
    if (/^(?:\[כותרת-|\(נושא\))/.test(l)) { r.titles.push(l); inOlam = false; continue; }
    const m = /^\[צד:(.*)\]\s*$/.exec(l);
    if (inMishna) { r.mishna.push(l); continue; }
    if (m) { inOlam = /^\s*העולה/.test(m[1]); if (!inOlam) r.side.push(m[1]); continue; }
    if (inOlam) { r.olam.push(l); inOlam = false; continue; }
    r.body.push(l);
    r.names.push(...[...l.matchAll(/\{אם:([^{}]*)\}/g)].map(x => x[1]));
  }
  return r;
}
function gateOne(jid) {
  const O = json(path.join(ROOT, `data/sakem/out/${jid}.json`)), q = path.join(ROOT, `data/sakem/queue/${jid}.json`);
  const src = json(path.join(ROOT, `data/sources/${O.slug}.json`)).pages, U = fs.existsSync(q) ? json(q).units || [] : [];
  const E = [], items = O.items.filter(x => !x.nochange);
  let olam = 0;
  if (O.status !== 'ready') E.push('העבודה אינה גמורה');
  if (!U.length) E.push('חבילת העבודה חסרה בתור');
  for (const x of items) {
    const e = m => E.push(`${x.iid}: ${m}`), a = parts(x.orig), b = parts(x.text);
    if ((x.adds || []).length || /\{\+:/.test(x.text)) e('השלמה (adds) אינה חלק מן הסבב');
    if (a.marks.join('|') !== b.marks.join('|')) e('סימני תוס\', דף או משנה השתנו');
    if (words(a.mishna.join('\n')).join(' ') !== words(b.mishna.join('\n')).join(' ')) e('לשון המשנה השתנתה');
    const wa = words(a.body.join('\n')), wb = words(b.body.join('\n')), sa = words(a.side.join('\n')), sb = words(b.side.join('\n'));
    const lost = minus([...wa, ...sa], [...wb, ...sb]), added = minus([...wb, ...sb], [...wa, ...sa]);
    // שום מילה אינה משתנה, גם לא שם: מילה רק עוברת בין הגוף לכותרת הצד
    if (lost.length) e('מילים שנעלמו: ' + lost.join(' '));
    if (added.length) e('מילים חדשות מחוץ לכותרת נושא ול"העולה": ' + added.join(' '));
    // הסדר: הגוף החדש, אחרי הוצאת המילים שעברו לכותרת הצד, הוא תת-סדרה של הנוסח המקורי
    const all = words([x.orig].join('').split('\n').filter(l => !/^(?:\[(?:כותרת-|מקור|דף|משנה|גמרא|קבוע)|\(נושא\))/.test(l)).map(l => l.replace(/^\[צד:(.*)\]\s*$/, '$1')).join('\n'));
    let k = 0;
    for (const w of [...wb]) { const j = all.indexOf(w, k); if (j < 0) { if (!added.length) e('סדר המילים בגוף השתנה, ליד: ' + w); break; } k = j + 1; }
    for (const t of b.titles.filter(t => !a.titles.includes(t))) {
      const p = plain(t.replace(/^\(נושא\) |^\[כותרת-[^:]*:|\]$/g, '')).trim();
      if (p.length > 62) e(`כותרת ארוכה משורה (${p.length}): ${p}`);
      if (/ולכן|הסיבה|דיון ב|שיטות התנאים|שיטות האמוראים/.test(p)) e('לשון שאינה של הערכה בכותרת: ' + p);
    }
    if (b.titles.length < a.titles.length) e('כותרת קיימת נעלמה');
    const newOlam = b.olam.filter(l => !a.olam.includes(l));
    if (b.olam.length < a.olam.length) e('שורת "העולה" קיימת נעלמה');
    if (newOlam.length) {
      olam += newOlam.length;
      const dafs = new Set(U.filter(u => (x.ids || []).includes(u.id)).map(u => u.daf || u.a).filter(Boolean));
      const gem = JSON.stringify([...dafs].map(d => (src[d] || {}).gemara || '')).replace(/[\u0591-\u05c7]/g, '');
      for (const l of newOlam) {
        const p = plain(l);
        if (p.length > 140) e('"העולה" ארוכה: ' + p);
        for (const [re, g] of [[/תיקו/, /תיקו/], [/תיובת/, /תיובת/], [/קשיא/, /קשיא|קשי/], [/הלכ/, /הי?לכ/]]) if (re.test(p) && !g.test(gem)) e(`"העולה" אומרת ${re.source}, והמילה אינה בגמרא של הקטע: ${p}`);
      }
    }
  }
  const cap = Math.max(1, Math.ceil(O.total / 6));
  if (olam > cap) E.push(`"העולה" יתר על המידה: ${olam} בפרק של ${O.total} קטעים (עד ${cap})`);
  return { jid, n: items.length, olam, errs: E };
}
function gate(what) {
  const ids = what === 'all'
    ? fs.readdirSync(path.join(ROOT, 'data/sakem/out')).filter(f => f.endsWith('.json') && !f.endsWith('.old.json') && (json(path.join(ROOT, 'data/sakem/out', f)).title || '').includes(MARK)).map(f => f.slice(0, -5))
    : [what];
  const R = ids.map(gateOne);
  R.forEach(r => { console.log(`${r.errs.length ? 'נעצר' : 'עבר'} · ${r.jid}: ${r.n} שינויים, ${r.olam} "העולה"`); r.errs.forEach(e => console.log('   ' + e)); });
  if (what === 'all') fs.writeFileSync(path.join(ROOT, '_gate-ok.json'), JSON.stringify(R.filter(r => !r.errs.length).map(r => r.jid)));
  else process.exit(R[0].errs.length ? 1 : 0);
}

function verify(slug) {
  // הסימון נבדק יחד עם המילים: סימון שם הוא חלק מן הסבב. סימן התוס' מחושב מן הנוסח ואינו שמור בו - tools/sakem/tos_shift.py בודק אותו
  const norm = s => s.replace(/\[תוס':\d+\]/g, '').replace(/\s+/g, ' ').trim();
  const have = new Set(live(slug).packets.flatMap(p => inter(p.packet.units).split('\n').map(norm)));
  let bad = 0, all = 0;
  // עבודה שהוחזרה לאחור (restored ב-bahirut-shas.json) אינה אמורה להיות בנוסח: העבודה שהוזמנה אחריה היא הקובעת
  const back = new Set((json(path.join(ROOT, 'data/sakem/bahirut-shas.json')).find(x => x.slug === slug) || {}).restored || []);
  for (const f of fs.readdirSync(path.join(ROOT, 'data/sakem/out')).filter(f => f.startsWith(slug + '-') && f.endsWith('.json'))) {
    const J = json(path.join(ROOT, 'data/sakem/out', f));
    if (!(J.title || '').includes(MARK) || back.has(J.jid)) continue;
    for (const x of J.items) {
      if (x.nochange) continue;
      const old = new Set(x.orig.split('\n').map(norm));
      for (const l of x.text.split('\n').map(norm)) if (l && !old.has(l)) { all++; if (!have.has(l)) { bad++; console.log(`חסר בנוסח החי · ${f} ${x.iid}: ${l.slice(0, 140)}`); } }
    }
  }
  console.log(`${slug}: ${all} שורות חדשות, ${bad} אינן בנוסח החי`);
  // הפרק כולו, גם מחוץ לשורות שהשתנו: מילות הסיכום והמשנה שבאתר עכשיו מול הנוסח שממנו הוזמנה העבודה
  const text = us => { const r = parts(inter(us)); return words([...r.mishna, ...r.body, ...r.side].join('\n')); };
  const DONE = path.join(ROOT, 'data/sakem/jobs-put/done');
  for (const p of live(slug).packets) {
    const f = fs.readdirSync(DONE).filter(f => f.startsWith(`${slug}-p${p.perek}-bshas-`)).sort().pop();
    if (!f) continue;
    // כשרק חלק מן הפרק הוזמן, משווים את אותו טווח יחידות בלבד
    const J = json(path.join(DONE, f)).packet.units, P = p.packet.units, at = id => P.findIndex(u => String(u.id) === String(id));
    const a = at(J[0].id); let z = at(J[J.length - 1].id);
    // יחידה אחרונה שנחלקה בקבלה: חלקיה (מזהה שהוא חותמת זמן, ולא היה בהזמנה) שייכים לטווח
    const had = new Set(J.map(u => String(u.id)));
    while (z >= 0 && P[z + 1] && +P[z + 1].id > 1e12 && !had.has(String(P[z + 1].id))) z++;
    if (a < 0 || z < 0) console.log(`פרק ${p.perek}: יחידת הקצה של ההזמנה אינה בנוסח החי - משווים את הפרק כולו`);
    const was = text(J), now = text(a < 0 || z < 0 ? P : P.slice(a, z + 1)), lost = minus(was, now), added = minus(now, was);
    console.log(`פרק ${p.perek}: ${was.length} מילים לפני, ${now.length} אחרי` + (lost.length ? ' · נעלמו: ' + lost.join(' ') : '') + (added.length ? ' · נוספו: ' + added.join(' ') : ''));
    if (lost.length || added.length) bad++;
  }
  if (bad) console.log('לא נקי. מילה שמיכאל ערך בעצמו מאז ההזמנה היא תקינה - לבדוק ב-data/sakem/bahirut-backup ובעריכות, וכל השאר הוא תנאי עצירה');
  process.exit(bad ? 1 : 0);
}

const until = (process.argv.find(x => x.startsWith('--until=')) || '').slice(8);
const [cmd, a, b] = process.argv.slice(2).filter(x => !x.startsWith('--until='));
const run = { read, order, scan, build, gate, verify }[cmd];
if (!run || !a || ((cmd === 'read' || cmd === 'build') && !b)) die('שימוש: read <slug> <log> | order <slug> | scan <slug> [פרק] | build <jid> <edits.json> | gate <jid|all> | verify <slug>');
run(a, b, until);
