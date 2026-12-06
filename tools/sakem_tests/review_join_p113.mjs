/* פרומפט 113 ו2 (6.12.2026): בתצוגת הסקירה (skmGhostBody ב-tools/sakem_ui.js) ד"ה משנה ומיד אחריו כותרת נושא - שורה אחת
   עם מקף, כמו בדף (dhJoinable ב-build_site.py), והקריאה חזרה (skmReadBack) מחזירה את שתי היחידות בדיוק.
   node tools/sakem_tests/review_join_p113.mjs   (דפדפן Playwright, בלי רשת) */
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require('/opt/node22/lib/node_modules/playwright')); }
const T = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const core = fs.readFileSync(path.join(T, 'sakem_core.js'), 'utf8'), ui = fs.readFileSync(path.join(T, 'sakem_ui.js'), 'utf8');
const CASES = [
  ['נעולים: ד"ה ואחריו כותרת', '[כותרת-דה:נתנו באילן]\n[מקור:25a.3]\n[כותרת-נושא:אילן שבמשנתנו - היכן עומד]\n[גמרא]\nשורה', 1],
  ['שורות: (דה) ואחריה (נושא)', '(דה) {אם:ר"א אומר:} לחיין\n(נושא) לחיין - עם קורה או בלא קורה\nשורה רגילה', 1],
  ['כותרת ואחריה ד"ה - לא מאוחד', '[כותרת-נושא:רחיצת ידים]\n[כותרת-דה:ופטורין]\nשורה', 0],
  ['"מכאן כתוב" - לא מאוחד', '[כותרת-דה:משנה]\n[כותרת-נושא:מכאן כתוב בגמרא]\nשורה', 0],
];
const b = await chromium.launch();
const PRE = 'var EDIT=1,SUGM=0;function styHtml(){return ""}function esc(s){return String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]))}function isAdmin(){return 1}function admKey(){return ""}function $(s){return document.querySelector(s)}\n';
const STUB = (n) => 'var ' + n + '=(function(){var f=function(){return []};["filter","forEach","map","some","find","push","indexOf"].forEach(function(k){f[k]=Array.prototype[k].bind([])});return f})();';
/* הקטע נטען בדף האתר ונשען על משתנים גלובליים שלו - מה שחסר מקבל ערך ריק (דף חדש בכל ניסיון), עד שהקטע נטען */
let pg = null, stubs = '';
for (let k = 0; k < 40; k++) {
  if (pg) await pg.close();
  pg = await b.newPage();
  await pg.setContent('<html><body><div id="flow"></div></body></html>');
  const err = await pg.evaluate((src) => { try { (0, eval)(src); return ''; } catch (e) { return String(e && e.message || e); } },
    PRE + stubs + core + '\n;window.SKC=SKC;\n' + ui + '\n;window.__g=skmGhostBody;window.__rb=skmReadBack;');
  if (!err) break;
  const m = /^(\S+?)(?:\.\w+)? is not (?:defined|a function)/.exec(err);
  if (!m || k === 39) { console.log('הקטע לא נטען: ' + err); process.exit(1); }
  stubs += STUB(m[1]);
}
let bad = 0;
for (const [n, t, want] of CASES) {
  const r = await pg.evaluate((t) => { const g = document.createElement('div'); g.innerHTML = '<div class="skmbody">' + window.__g(t, '') + '</div>'; document.body.appendChild(g);
    const j = g.querySelectorAll('.skmjn').length, back = window.__rb(g); g.remove(); return { j, back }; }, t);
  const canon = (x) => x.split('\n').filter((l) => !/^\[מקור:/.test(l)).join('\n');
  if (r.j !== want) { bad++; console.log('נכשל (איחוד): ' + n + ' - ' + r.j); }
  if (canon(r.back) !== canon(t)) { bad++; console.log('נכשל (קריאה חזרה): ' + n + '\n' + r.back); }
}
await b.close();
console.log(bad ? bad + ' כשלים' : 'הכל עבר');
process.exit(bad ? 1 : 0);
