/* פרומפט 109 ו: בניית שלושת קטעי מבחן האיכות מעריכות מיכאל (data/sakem/learn/<מסכת>.jsonl):
   לכל שורה (k) - הנוסח לפני עריכתו הראשונה (wasH) והנוסח הסופי שלו (nowH), בסימני סכם. */
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..', '..', '..');
const ent = (s) => String(s || '').replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&nbsp;/g, ' ').replace(/&#(\d+);/g, (m, n) => String.fromCharCode(+n));
const MAP = { ps: 'פס', am: 'אם', b: 'ב', hs: 'הס', kt: 'כת', ns: 'נש', kb: 'כב', dm: 'דמ', dh: 'דה', ot: '' };
function conv(h) {
  let s = String(h || '').replace(/<b>/g, '<i class="b">').replace(/<\/b>/g, '</i>').replace(/<br\s*\/?>/g, ' ');
  for (let k = 0; k < 4; k++) s = s.replace(/<i class="([a-z]+)">([^<]*)<\/i>/g, (m, c, t) => { const n = MAP[c]; if (n === '') return t; if (!t.trim()) return t; return '{' + (n || c) + ':' + t + '}'; });
  return ent(s.replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
}
function seg(slug, dafRe, n, label) {
  const L = fs.readFileSync(path.join(ROOT, 'data', 'sakem', 'learn', slug + '.jsonl'), 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
  /* כל רשומה היא עריכה אחת עקבית (wasH -> nowH באותו רגע); מזהה השורה k אינו יציב בין בניות, ולכן לא מצרפים רשומות */
  const seen = new Set();
  let rows = L.filter((x) => dafRe.test(x.daf || '') && x.cls !== 'מכני' && x.wasH && x.nowH)
    .map((x) => ({ k: x.k, t: x.t, daf: x.daf, was: conv(x.wasH), now: conv(x.nowH) }))
    .filter((r) => { const d = r.was !== r.now && r.was.length > 30 && r.now.length > 30 && !seen.has(r.was); seen.add(r.was); return d; })
    .sort((a, b) => a.t - b.t);
  /* הדמיון בין לפני לאחרי - לא שורה אחרת לגמרי (שריד של הסטת מזהים) */
  const sim = (a, b) => { const A = new Set(a.split(' ')), B = b.split(' '); return B.filter((w) => A.has(w)).length / Math.max(B.length, 1); };
  rows = rows.filter((r) => sim(r.was, r.now) >= 0.35);
  /* החלון המאוחר ביותר של n רשומות - העריכות האחרונות של המנהל */
  rows = rows.slice(-n);
  return { label, slug, dafs: [...new Set(rows.map((r) => r.daf))], rows };
}
const S = [
  seg('berakhot', /^(ו|ז|ח|ט)[.:]$/, 10, 'ברכות פרק א'),
  seg('bava-batra', /^(עג|עד|עה|עו|עז|עח|עט|פ|פא|פב|פג|פד|פה|פו|פז|פח|פט|צ|צא)[.:]$/, 10, 'בבא בתרא פרק ה'),
  seg('arakhin', /^יד[.:]$/, 10, 'ערכין יד'),
];
S.forEach((s, i) => {
  fs.writeFileSync(path.join(__dirname, 'seg' + (i + 1) + '-input.md'), '# ' + s.label + ' (' + s.dafs.join(', ') + ')\n\n' + s.rows.map((r, j) => (j + 1) + '. ' + r.was).join('\n') + '\n');
  fs.writeFileSync(path.join(__dirname, 'seg' + (i + 1) + '-ref.md'), '# ' + s.label + ' - הנוסח הסופי של המנהל\n\n' + s.rows.map((r, j) => (j + 1) + '. ' + r.now).join('\n') + '\n');
  console.log(s.label, s.dafs.join(','), s.rows.length, 'שורות');
});
