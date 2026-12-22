/* 22.12.2026 (הוריות ד.): בקבלה מרוכזת כמה קטעים מוחלים באותה אלפית שנייה, ומספר העריכה (t) הוא המפתח שלה בשרת.
   הקוד נלקח מתוך tools/sakem_ui.js עצמו (לא העתק), ורץ עם שעון קפוא: אסור שמספר יחזור בין קטעים, או יתפוס עריכה קיימת.
   הרצה: node tools/sakem_tests/unique_t.mjs  (קוד יציאה 1 בכישלון) */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const src = fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'sakem_ui.js'), 'utf8');
const a = src.indexOf('    const RECS=[],OLDS=[];let T0=Date.now();'), b = src.indexOf('    const add=e=>', a);
if (a < 0 || b < 0) { console.error('הקוד לא נמצא ב-sakem_ui.js'); process.exit(1); }
const seg = new Function('ED', 'window', 'Date', src.slice(a, b) + '\nreturn nt;');
const now = 1797946043000, clock = { now: () => now }, win = {}, ED = [{ t: now + 5 }, { t: now + 6 }], got = [];
for (let s = 0; s < 4; s++) { const nt = seg(ED, win, clock); for (let i = 0; i < 40; i++) got.push(nt()); }
const all = got.concat(ED.map(e => e.t)), ok = new Set(all).size === all.length;
console.log((ok ? 'עבר  ' : 'נכשל ') + '4 קטעים באותה אלפית שנייה: ' + got.length + ' מספרים, ' + (all.length - new Set(all).size) + ' כפולים');
process.exit(ok ? 0 : 1);
