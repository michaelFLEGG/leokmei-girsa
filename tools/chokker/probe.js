/* החוקר - בודק הכללים בתוך הדף (פרומפט "החוקר", 26.11.2026).
   מוזרק לכל מסך שהחוקר פותח. מחזיר רשימת הפרות: {rule, sev, where, text, rect}.
   כל בדיקה כאן היא כלל מ-tools/chokker/invariants.json (השדה probe). בדיקה חדשה = פונקציה חדשה כאן ושורה שם.
   הבדיקות קוראות את הדף כפי שהגולש רואה אותו (getBoundingClientRect, getComputedStyle), לא את ה-CSS. */
(function (opts) {
  opts = opts || {};
  var V = [], MAXPER = opts.maxPer || 25, cnt = {};
  function add(rule, sev, el, text, extra) {
    cnt[rule] = (cnt[rule] || 0) + 1;
    if (cnt[rule] > MAXPER) return;
    var r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : null;
    var o = { rule: rule, sev: sev, text: (text || '').slice(0, 160) };
    if (r) o.rect = [Math.round(r.left), Math.round(r.top + scrollY), Math.round(r.width), Math.round(r.height)];
    if (el && el.closest) {
      var row = el.closest('.row'); var dm = null, p = row;
      while (p && !dm) { dm = p.querySelector && p.querySelector('.dafmark'); p = p.previousElementSibling; }
      if (dm) o.daf = dm.textContent.trim();
      var u = el.closest('[data-u],[data-id]'); if (u) o.unit = u.getAttribute('data-u') || u.getAttribute('data-id');
    }
    if (extra) for (var k in extra) o[k] = extra[k];
    V.push(o);
  }
  function vis(el) { var s = getComputedStyle(el); if (s.display === 'none' || s.visibility === 'hidden') return false; var r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; }
  function txt(el) { return (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim(); }
  var site = opts.site || 'leokmei';
  /* החוקר 6.12.2026: דף החסימה של הגנת הגירוד בממלכת הזוהר (403 לחוקר) אינו דף של גולש - אין בודקים בו טקסט (111 מקפים "ארוכים" כוזבים).
     נמנה פעם אחת ב-N03 */
  if (/קראת בידי אדם, ואם היא מוצדקת/.test((document.body && document.body.innerText) || '')) return { v: [], counts: {}, rows: 0, fonts: {}, url: location.href, w: innerWidth, h: innerHeight, blocked: true };
  var flow = document.querySelector('#flow') || document.querySelector('main') || document.body;
  var rows = [].slice.call(document.querySelectorAll('#flow .row')).filter(vis);

  /* ---------- א. כללי טקסט (כל האתרים) ---------- */
  var T = txt(flow);
  var TEXTRULES = [
    ['T01-em-dash', 'high', /—/g, 'מקף ארוך אסור בכל מקום'],
    ['T02-en-dash', 'high', /–/g, 'מקף בינוני אסור בכל מקום'],
    ['T03-latin', 'med', /[A-Za-z]{2,}/g, 'אותיות לועזיות בגוף הטקסט'],
    ['T04-steinsaltz', 'high', /שטיינזלץ/g, 'אין לכתוב "שטיינזלץ"'],
    ['T05-shlad', 'high', /שלד הסוגיה/g, 'אין לכתוב "שלד הסוגיה"'],
    ['T06-gregorian', 'med', /(^|[^\d.:/])(19|20)\d\d(?![\d])(?=[\s.,]|$)|(^|[\s\d])ב?(ינואר|פברואר|מרץ|אפריל|מאי|יוני|יולי|אוגוסט|ספטמבר|אוקטובר|נובמבר|דצמבר)(?=[\s,.]+\d)|\d\s*ב?(ינואר|פברואר|מרץ|אפריל|מאי|יוני|יולי|אוגוסט|ספטמבר|אוקטובר|נובמבר|דצמבר)(?![א-ת])/g, 'תאריך לועזי (רק תאריכים עבריים)'],
    ['T07-double-space', 'low', /[^\s] {2,}[^\s]/g, 'רווח כפול'],
    ['T08-space-before-punct', 'low', /[א-ת"'] [.,:](?=\s|$)/g, 'רווח לפני סימן פיסוק'],
    ['T09-entity', 'high', /&(amp|nbsp|quot|lt|gt|#\d+);/g, 'ישות HTML גלויה'],
    ['T10-replacement-char', 'high', /�/g, 'תו פגום (�)'],
    ['T11-final-letter-mid', 'med', /[ךםןףץ][א-ת]/g, 'אות סופית באמצע מילה'],
    ['T12-orphan-nikud', 'med', /(^|[\s.,:])[ְ-ׇּׁׂ]/g, 'ניקוד יתום'],
    // החוקר 30.11.2026: מקש תקוע (בבבא בתרא נמצאו "ווווואין", "המדי::::::", "-אלאאלאאלאאלאאלא", "א. א. א. א. אביי")
    ['T14-stuck-key', 'high', /([א-ת])(?:[\u0591-\u05C7]*\1){3,}|([א-ת]{2,3})\2{3,}|:{3,}/g, 'מקש תקוע (אות, הברה או סימן שחוזרים)']   /* החוקר 7.12.2026: הוסר \"ו. ו.\" - סימן הדף (dafmark) ואות המספור של כותרת הצד נראים כשני סימנים זהים (מנחות: דף ו. וכותרת ו.). הכפילות האמיתית נתפסת בספר (srcscan, 3 ומעלה) והבנייה מאחדת סימן כפול בעצמה */
  ];
  if (site === 'leokmei') TEXTRULES = TEXTRULES.concat([
    ['L01-lashon-acher', 'med', /לשון אחרת/g, '"איכא דאמרי" ולא "לשון אחרת"'],
    ['L02-shone-kan', 'med', /שונה כאן/g, '"שאני כאן" ולא "שונה כאן"'],
    ['L03-yesh-beineihem', 'med', /יש ביניהם/g, '"נפק"מ" ולא "יש ביניהם"'],
    ['L04-shaninu-sham', 'med', /שנינו שם/g, '"תנן שם"/"תנא שם" ולא "שנינו שם"'],
    ['L05-peliga', 'med', /(^|\s)(חלקו|חולק|חולקים)\s+עליו(?=[\s.,:]|$)/g, '"חלקו/חולק עליו" במקום פליגא/פלגו'],
    ['L06-arbab', 'low', /ארבב"ח אמר רי"ו/g, '"מרי"ו" במקום "ארבב"ח אמר רי"ו"'],
    ['L07-semicolon', 'med', /;/g, 'נקודה-פסיק - לעולם לא, אלא נקודה'],
    ['L08-mishna-letter', 'low', /(^|\s)[אבגדה]\.\s*ד"ה/g, 'מספור קטע משנה באות לפני ד"ה (הוקפא - לא להציג)']
  ]);
  /* כל יחידת טקסט בנפרד, כדי שהממצא יישא את מקומו (דף, יחידה, מלבן) */
  var UNITS = rows.length ? rows : [].slice.call(flow.querySelectorAll('p,li,h1,h2,h3,h4,td,blockquote,figcaption')).filter(vis);
  if (!UNITS.length) UNITS = [flow];
  UNITS.forEach(function (el) {
    var t = txt(el); if (!t) return;
    TEXTRULES.forEach(function (r) {
      /* החוקר 8.12.2026: T11 נבדק בתוך צומת טקסט אחד בלבד. בין שני רכיבים סמוכים (כותרת ופסקה, כפתור ותווית) אין רווח בטקסט אך יש רווח בעיצוב,
         ו-56 ממצאים בנ"ך ("שדה המפרשיםהמשך", "הערות שולייםרש"י") היו חיבור כוזב של רכיבים. */
      /* החוקר 8.12.2026: בדפי הטקסט של ממלכת הזוהר (/זוהר/...) הרווח לפני פיסוק הוא במקור הארמי, והזוהר אינו משתנה משיקול טכני (חוקה חלק שני ז) */
      if (r[0] === 'T08-space-before-punct' && site === 'zohar' && /^\/(זוהר|%D7%96%D7%95%D7%94%D7%A8)\//.test(location.pathname)) return;
      if (r[0] === 'T11-final-letter-mid' || r[0] === 'T06-gregorian') {   /* T06: מספרי הערות סמוכים ("20" ו-"21") חוברו ל-"2021" בנ"ך */
        var wk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, { acceptNode: function (n) { return n.parentElement && n.parentElement.closest('script,style,svg,noscript,code,pre') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT; } }), nd, hit = null; /* 9.12: קוד ונתוני SVG אינם טקסט הדף (T06/T11 כוזבים בממלכת הזוהר) */
        while ((nd = wk.nextNode())) { var v = nd.nodeValue.replace(/\s+/g, ' '); r[2].lastIndex = 0; var mm = r[2].exec(v); if (mm) { hit = v.slice(Math.max(0, mm.index - 30), mm.index + 30); break; } }
        if (hit) add(r[0], r[1], el, r[3] + ': …' + hit + '…');
        return;
      }
      /* החוקר 8.12.2026: כתובת דוא"ל וכתובת אתר הן לועזיות מטבען ואינן "אותיות לועזיות בגוף הטקסט" (T03 בדף "אודות" של נ"ך) */
      var tt = r[0] === 'T03-latin' ? t.replace(/[\w.+-]+@[\w.-]+/g, ' ').replace(/(https?:\/\/)?[\w.-]+\.(com|co\.il|org|net|il)\b\S*/g, ' ') : t;
      var re = r[2]; re.lastIndex = 0; var m = re.exec(tt);
      if (m) add(r[0], r[1], el, r[3] + ': …' + tt.slice(Math.max(0, m.index - 30), m.index + 30) + '…');
    });
  });

  /* T13: "+" בתוך מילה. בגופן וילנא זהו סימן מתיחת אות מכוון (כותרות פרק, הדרן, פסוקים) ונראה כקו - לא ממצא.
     בכל גופן אחר הוא נראה כפלוס של ממש. */
  (function () {
    var w = document.createTreeWalker(flow, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) {
      if (!/[א-ת][\u0591-\u05c7]*\+[א-ת]/.test(n.nodeValue)) continue;
      var e = n.parentElement; if (!e || !vis(e)) continue;
      if (/vilna/i.test(getComputedStyle(e).fontFamily.split(',')[0])) continue;
      if (e.closest && e.closest('.ps')) continue;   /* המוח 31.12.2026: פסוק (i.ps): + הוא מתיחת אות מכוונת, גם כשהגופן טרם נטען במסך הטאבלט */
      add('T13-plus-in-word', 'high', e, 'סימן + גלוי בתוך מילה: ' + n.nodeValue.trim().slice(0, 60));
    }
  })();

  /* ---------- ב. גיאומטריה (כל האתרים) ---------- */
  var de = document.documentElement;
  if (de.scrollWidth > innerWidth + 2) add('G01-hscroll', 'high', null, 'גלילה אופקית: רוחב הדף ' + de.scrollWidth + ' מול ' + innerWidth);
  /* החוקר 29.11.2026: רכיב שבתוך מכל גלילה או חיתוך (overflow שאינו visible, כמו עמודי תצוגת הספר שנגללים לרוחב),
     או בתוך מגירה קבועה/מוזזת (fixed/sticky/transform) - אינו חורג מן המסך: הוא פשוט מחוץ לחלון הגלילה.
     נבדק רק רכיב שאין לו אב כזה, ורק העליון ברצף (ילדיו של רכיב חורג אינם ממצא נוסף). */
  function parked(el) {
    for (var p = el.parentElement; p && p !== document.body && p !== de; p = p.parentElement) {
      var cs = getComputedStyle(p);
      if (cs.overflowX !== 'visible' || cs.position === 'fixed' || cs.position === 'sticky' || (cs.transform && cs.transform !== 'none')) return true;
    }
    var cs0 = getComputedStyle(el); return cs0.position === 'fixed' || cs0.position === 'sticky';
  }
  var offEls = [];
  [].slice.call(document.querySelectorAll('body *')).slice(0, 6000).forEach(function (el) {
    if (!vis(el)) return; var r = el.getBoundingClientRect();
    if (!(r.right > innerWidth + 3 || r.left < -3)) return;
    if (el.closest('[hidden],.lz') || parked(el)) return;
    if (offEls.some(function (o) { return o.contains(el); })) return;
    offEls.push(el);
    add('G02-offscreen', 'med', el, 'אלמנט חורג מרוחב המסך: ' + (el.className || el.tagName) + ' (' + Math.round(r.left) + '..' + Math.round(r.right) + ' מתוך ' + innerWidth + ')');
  });
  [].slice.call(document.querySelectorAll('img')).forEach(function (im) { if (im.complete && im.naturalWidth === 0 && vis(im) && (im.getAttribute('src') || '') !== '' && im.getAttribute('loading') !== 'lazy') add('G03-broken-img', 'high', im, 'תמונה שבורה: ' + (im.getAttribute('src') || '').slice(0, 80)); });
  /* החוקר 30.11.2026: סף WCAG 2.5.8 (AA) - 24 פיקסלים, וכפתור קטן יותר עובר אם עיגול בקוטר 24 סביב מרכזו אינו נוגע
     בכפתור אחר (חריג הריווח). הסף הקודם (28, בלי ריווח) הפיק מאות ממצאים על כפתורים תקינים */
  var tapAll = opts.mobile ? [].slice.call(document.querySelectorAll('button,a,[role=button],input,select')).filter(vis).map(function (e) { return e.getBoundingClientRect(); }) : [];
  function crowded(r) {
    var cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    return tapAll.some(function (o) {
      if (o.left === r.left && o.top === r.top && o.width === r.width) return false;
      var dx = Math.max(o.left - cx, 0, cx - o.right), dy = Math.max(o.top - cy, 0, cy - o.bottom);
      return dx * dx + dy * dy < 12 * 12;
    });
  }
  if (opts.mobile) [].slice.call(document.querySelectorAll('button,a,[role=button],input,select')).forEach(function (b) {
    if (!vis(b)) return; var r = b.getBoundingClientRect(); if (r.top > innerHeight * 3) return;
    /* החוקר 29.11.2026: רק כפתור שהגולש יכול לגעת בו עכשיו (בתוך רוחב המסך, לא בעמוד ספר שגלול הצידה),
       ולא סימן קטן בתוך שורת הטקסט עצמה (תווית משנה, סמל הזוהר): מטרה בתוך טקסט פטורה מגודל מגע (WCAG 2.5.8) */
    if (r.right < 0 || r.left > innerWidth || parked(b) && (r.right > innerWidth + 3 || r.left < -3)) return;
    if (b.closest('#flow .row')) return;
    if (/^inline/.test(getComputedStyle(b).display) && b.parentElement && txt(b.parentElement).length > txt(b).length + 20) return;
    if ((r.width < 24 || r.height < 24) && crowded(r)) add('G04-tap-small', 'low', b, 'כפתור קטן מדי למגע (' + Math.round(r.width) + 'x' + Math.round(r.height) + '): ' + (b.title || txt(b)).slice(0, 30));
  });
  /* גופן חלופי: הגופן הראשון ברשימה לא נטען, והדפדפן צייר בגופן מערכת */
  var fams = {};
  [].slice.call(flow.querySelectorAll('p,span,b,div,h1,h2,h3,button')).slice(0, 3000).forEach(function (el) {
    if (!el.firstChild || el.firstChild.nodeType !== 3 || !el.firstChild.nodeValue.trim()) return;
    var f = getComputedStyle(el).fontFamily.split(',')[0].replace(/["']/g, '').trim(); fams[f] = (fams[f] || 0) + 1;
  });
  Object.keys(fams).forEach(function (f) {
    /* החוקר 7.12.2026: "לא נטען" בלבד אינו כשל - גופן מוצהר שטרם נדרש (תפריט סגור, תת-קבוצת תווים, טעינה עצלה) מחזיר check=false.
       כשל אמיתי: קובץ הגופן נכשל בטעינה (status=error), או שהוא נדרש והדפדפן עדיין אינו מציג אותו אחרי שהדף נטען. */
    try {
      if (document.fonts && !document.fonts.check('12px "' + f + '"', 'אב')) {
        var faces = []; document.fonts.forEach(function (ff) { if (String(ff.family).replace(/["']/g, '').trim() === f) faces.push(ff); });
        var bad = faces.filter(function (ff) { return ff.status === 'error'; });
        if (bad.length) add('G05-font-fallback', 'high', null, 'גופן נכשל בטעינה: ' + f + ' (' + fams[f] + ' רכיבים)');
      }
    } catch (e) {}
    if (site === 'leokmei' && !/vilna|frank|ptf|לאוקמי|leokmei|david/i.test(f) && fams[f] > 3) add('G06-font-foreign', 'med', null, 'גופן מחוץ למשפחות האתר: ' + f + ' (' + fams[f] + ')');
  });

  /* G07 (השובר 7.12.2026): טקסט גלוי קטן מ-8 פיקסלים - ממצא אחד לכל מחלקה */
  var tinySeen = {};
  [].slice.call(document.querySelectorAll('#flow span,#flow b,#flow i,#flow a,#flow button,#flow div')).slice(0, 4000).forEach(function (el) {
    if (el.children.length || !el.offsetParent) return;
    var tt = (el.textContent || '').trim(); if (tt.length < 3) return;
    var fs = parseFloat(getComputedStyle(el).fontSize); if (!(fs < 8)) return;
    var cl = (el.className && el.className.baseVal === undefined ? String(el.className) : '').split(' ')[0] || el.tagName;
    if (tinySeen[cl]) return; tinySeen[cl] = 1;
    add('G07-tiny-text', 'low', el, 'טקסט קטן מ-8 פיקסלים (בערך ' + Math.floor(fs) + '): מחלקה ' + cl, { sample: tt.slice(0, 20), px: Math.round(fs * 10) / 10 });   /* 8.12.2026: בלי המילה בטקסט - ממצא אחד לכל מחלקה, לא 20 ממצאים */
  });

  /* ---------- ג. לאוקמי - מבנה הדף ---------- */
  if (site === 'leokmei' && rows.length) {
    var prev = null, prevTxt = '', blankRun = 0;
    rows.forEach(function (row, i) {
      var main = row.querySelector('.main'), rail = row.querySelector('.rail');
      var t = main ? txt(main) : '';
      var r = row.getBoundingClientRect();
      /* שורה ריקה ברצף */
      if (!t && !row.matches('.hatz,.perek-num,.perek-name') && !row.querySelector('.dafmark')) { blankRun++; if (blankRun >= 2) add('L10-blank-run', 'high', row, 'שתי שורות ריקות ברצף'); } else blankRun = 0;
      /* שורה כפולה */
      if (t && t.length > 12 && t === prevTxt) add('L11-dup-row', 'high', row, 'שורה כפולה: ' + t.slice(0, 60));
      /* חפיפה בין שורות באותו טור */
      if (prev) { var pr = prev.getBoundingClientRect(); if (Math.abs(pr.left - r.left) < 4 && r.top < pr.bottom - 3 && r.bottom > pr.top + 3 && t) add('L12-overlap', 'high', row, 'שורות חופפות: ' + t.slice(0, 50)); }
      /* כותרת צד */
      if (rail) [].slice.call(rail.querySelectorAll('.anchor')).forEach(function (a) {
        var at = txt(a).replace(/[.:]+$/, ''); if (!at) return;
        /* החוקר 29.11.2026: אות המספור ("א.", "יא.") והקו אינם מילים בכותרת הצד */
        var words = at.split(/\s+/).filter(function (w) { return w && !/^[-–]$/.test(w) && !/^[א-ת]{1,2}[.:]$/.test(w); });
        /* החוקר 28.12.2026: שם חכם ארוך ("אבא יוסי בן דוסאי") אינו כותרת צד ארוכה: אי אפשר לקצר שם */
        var isName = words.length <= 5 && /^(אבא|רבי|רבן|ר'|רב|שמואל|אביי|רבא)\s/.test(at) && !/[,:'"]/.test(at.slice(0, -1));
        if (words.length > 3 && !isName) add('L13-side-long', 'med', a, 'כותרת צד ארוכה מ-3 מילים: ' + at);
        var ar = a.getBoundingClientRect();
        if (main) { var mr = main.getBoundingClientRect(); if (ar.left < mr.right - 2 && ar.right > mr.left + 2 && ar.top < mr.bottom && ar.bottom > mr.top) add('L14-side-in-text', 'high', a, 'כותרת צד נכנסת לשדה הטקסט: ' + at); }
        if (a.scrollHeight > a.clientHeight + 3 || ar.height > parseFloat(getComputedStyle(row).lineHeight || 20) * 1.9) add('L15-side-two-lines', 'med', a, 'כותרת צד נשברת לשתי שורות: ' + at);
        var first = t.split(/\s+/).slice(0, words.length).join(' ').replace(/[.:]+$/, '');
        if (words.length && first && first === at) add('L16-side-repeat', 'med', a, 'הטקסט חוזר על כותרת הצד: ' + at);
        if (/\*/.test(at)) add('L17-side-star', 'low', a, 'כוכבית בכותרת צד (להחליף במעוין)');        /* פרומפט 102: כותרת צד משוכפלת - "איבעיא · איבעיא" (הנקודה בטקסט עצמו, לא הקישוט sksep), חזרה של כולה,
           או אותו דובר בשורת הכותרת ומיד בשורה שאחריה */
        var raw = (a.textContent || '').replace(/\s+/g, ' ').trim(), core = function (x) { return x.replace(/^\s*[א-ת]{1,2}\.\s*/, '').replace(/''|[\u05f4\u05f3'`]/g, '"').replace(/[\s:]+$/, '').trim(); };
        if (raw.split(/\s*·\s*/).filter(function (x) { return /[א-ת]/.test(x); }).length >= 2) add('L19-side-dup', 'high', a, 'כותרת צד משוכפלת (נקודה בטקסט): ' + raw);
        else { var ww = raw.split(/\s+/).map(function (x) { return x.replace(/:+$/, ''); }); if (ww.length >= 2 && ww.length % 2 === 0 && ww.slice(0, ww.length / 2).join(' ') === ww.slice(ww.length / 2).join(' ')) add('L19-side-dup', 'high', a, 'כותרת צד שחוזרת על עצמה: ' + raw); }
        if (row.querySelector('.main.dh,.main.nose') && rows[i + 1]) { var na = rows[i + 1].querySelector('.rail .anchor'); if (na && core(raw) && core(raw) === core(na.textContent || '')) add('L19-side-dup', 'high', a, 'אותו דובר בשורת הכותרת ובשורה שאחריה: ' + raw); }
      });
      /* כותרת נושא בלי רווח לפני */
      /* החוקר 29.11.2026: אחרי מפריד (***) הרווח כבר קיים בעין - אינו ממצא */
      /* החוקר 8.12.2026: נמדד לכל כותרת (p.nose) מול הרכיב שממש לפניה - הפסקה הקודמת באותה שורה, ואם אין - השורה הקודמת.
         כותרת באמצע שורה (עבודת סכם: row u עם גוף ואחריו נושא) נמדדה קודם מול רווח השורות ודווחה לשווא או הוחמצה */
      if (main && prev) [].slice.call(main.querySelectorAll('p.nose')).forEach(function (np) {
        var pv = np.previousElementSibling || (prevTxt && !prev.matches('.hatz') && !/^[*\s◇◆⬥-]+$/.test(prevTxt) ? prev : null);
        if (!pv || pv.matches('.nose,.hatz,.dh,.perek-start,.perek-range')) return; /* 9.12: אחרי שורת ד"ה/פרק הכותרת צמודה בכוונה (כלל ה-CSS), לא ממצא */
        var gap = np.getBoundingClientRect().top - pv.getBoundingClientRect().bottom;
        if (gap < 2 && Math.abs(pv.getBoundingClientRect().left - np.getBoundingClientRect().left) < 4) add('L18-heading-no-space', 'med', row, 'כותרת בלי רווח לפניה: ' + t.slice(0, 40));
      });
      /* הדרן כהערת תוס' / סליקו */
      if (/סליקו(?!ם)|כאן נשלמו דברי/.test(t)) add('L19-sliku', 'high', row, '"סליקו/כאן נשלמו" מוצג: ' + t.slice(0, 50));
      /* פסוק בצבע */
      [].slice.call(row.querySelectorAll('.ps,.pasuk,[data-s="פסוק"]')).forEach(function (p) { var c = getComputedStyle(p).color; if (!/rgb\(0, 0, 0\)|rgb\(17, 17, 17\)|rgb\(34, 34, 34\)|rgb\(46, 63, 107\)/.test(c)) add('L20-pasuk-color', 'low', p, 'פסוק לא בשחור: ' + c); });
      prev = row; prevTxt = t;
    });
    /* ציוני הדף: רצף בלי קפיצות */
    var dafs = [].slice.call(document.querySelectorAll('#flow .dafmark')).map(function (d) { return txt(d); }).filter(Boolean);
    function dafNum(s) { var g = { 'א': 1, 'ב': 2, 'ג': 3, 'ד': 4, 'ה': 5, 'ו': 6, 'ז': 7, 'ח': 8, 'ט': 9, 'י': 10, 'כ': 20, 'ל': 30, 'מ': 40, 'נ': 50, 'ס': 60, 'ע': 70, 'פ': 80, 'צ': 90, 'ק': 100, 'ר': 200, 'ש': 300, 'ת': 400 }; var n = 0, side = /:/.test(s) ? 1 : 0; s.replace(/[א-ת]/g, function (c) { n += g[c] || 0; }); return n * 2 + side; }
    for (var di = 1; di < dafs.length; di++) { var a0 = dafNum(dafs[di - 1].split('-').pop()), a1 = dafNum(dafs[di].split('-')[0]); /* 15.12: תווית טווח (יג.-יג:) - מול הקודם נלקח קצה התחלתי, ומול הבא קצה סופי */ if (a1 && a0 && (a1 < a0 || a1 - a0 > 2)) add('L21-daf-jump', 'high', null, 'רצף ציוני הדף נשבר: ' + dafs[di - 1] + ' ← ' + dafs[di]); }
    /* פרקים: כל פרק נגמר בהדרן */
    var pn = [].slice.call(document.querySelectorAll('#flow .row.perek-name')).length;
    var hadran = (T.match(/הדרן עלך/g) || []).length;
    if (pn && hadran < pn) add('L22-hadran-missing', 'high', null, 'פרקים: ' + pn + ', שורות "הדרן עלך": ' + hadran);
    /* החוקר 29.11.2026: "הדרן עלך" כפול באותו פרק (שורת הדרן בתוך יחידה, ד"ה שהוא הדרן, או שתי יחידות הדרן רצופות) */
    var hrows = rows.filter(function (r) { return /הד\+?ר\+?ן\s+עלך/.test(txt(r).replace(/\+/g, '')); });
    for (var hi = 1; hi < hrows.length; hi++) {
      var a0 = txt(hrows[hi - 1]).replace(/[^א-ת]/g, ''), a1 = txt(hrows[hi]).replace(/[^א-ת]/g, '');
      if (a0.slice(-12) === a1.slice(-12)) add('L25-hadran-dup', 'high', hrows[hi], '"הדרן" כפול: ' + txt(hrows[hi]).slice(0, 60));
    }
    /* כותרת לפני ילדיה בסוף טור (תצוגת ספר/טורים) */
    if (document.querySelector('#flow.book,.flow.book,.flow.cols')) rows.forEach(function (row, i) {
      var main = row.querySelector('.main'); if (!main || !main.querySelector('p.nose,p.dh')) return; var nx = rows[i + 1]; if (!nx) return;
      if (Math.abs(nx.getBoundingClientRect().left - row.getBoundingClientRect().left) > 30) add('L23-heading-orphan', 'high', row, 'כותרת נותקה מילדיה בסוף טור: ' + txt(main).slice(0, 40));
    });
    /* זנב הפרק שלא נפרס */
    var lz = document.querySelectorAll('#flow .row.lz').length; if (lz) add('L24-lazy-left', 'info', null, 'שורות שלא נפרסו בסוף הסריקה: ' + lz);
    /* L26 (16.12.2026): מסך ראשון ריק - בפסחים בטלפון נפתח עמוד עם שורה אחת (עמוד בלי ציון דף), כל השאר ריק */
    if (rows.length < 4) add('L26-first-screen-empty', 'high', null, 'בדף נפרסו רק ' + rows.length + ' שורות - מסך ריק לגולש');
    /* L27 (18.12.2026): מסך ראשון דליל - הוורד נפתח על שורה בודדת והשאר מתחת לקפל / בעמוד הבא (יבמות ומגילה בטאבלט: כותרת ואז לבן).
       נמדד במה שנראה בפועל בחלון, רק כשהדף בראשו ויש מעל 20 שורות בפריסה */
    if (rows.length > 20 && (window.scrollY || 0) < 50) {
      var inView = rows.filter(function (r) { var b = r.getBoundingClientRect(); return b.bottom > 0 && b.top < innerHeight && txt(r).length > 3; });
      /* בתצוגת ספר פרק נפתח בעמוד חדש (תכנון): עמוד שלפני פתיחת פרק דליל בכוונה */
      var opener = rows.some(function (r) { return /perek-start/.test(r.className) && inView.indexOf(r) < 0 && r.getBoundingClientRect().left < 0 === false || /perek-start/.test(r.className) && inView.indexOf(r) < 0; });
      var visH = inView.reduce(function (a, r) { var b = r.getBoundingClientRect(); return a + Math.max(0, Math.min(b.bottom, innerHeight) - Math.max(b.top, 0)); }, 0); /* 25.12.2026: שורה היא פסקה - שתי פסקאות ארוכות ממלאות מסך (סנהדרין בטלפון: כוזב) */
      if (inView.length < 3 && visH < innerHeight * 0.35 && !(document.querySelector('#flow.book') && opener)) add('L27-first-screen-sparse', 'medium', null, 'במסך הראשון נראות רק ' + inView.length + ' שורות מתוך ' + rows.length + ' (' + innerWidth + 'x' + innerHeight + ')');
    }
  }
  return { v: V, counts: cnt, rows: rows.length, fonts: fams, url: location.href, w: innerWidth, h: innerHeight };
})
