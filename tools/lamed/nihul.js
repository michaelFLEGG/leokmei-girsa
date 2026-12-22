/* nihul - המספרים של המנהל, במקום שבו הוא עובד (22.12.2026).
   המנהל ביקש שלוש פעמים לראות כמה הדפיסו באתר. הנתון היה רק בדף נפרד, והקישור אליו בתפריט "כלים", שבמסכים רגילים
   נדחק אל מחוץ לסרגל. לכן: א. בדף המסכת - כפתור "הדפסות" עם המספר בסרגל, ליד "הצעות". ב. בדף הבית - כרטיס עם מספרי
   ההדפסות ועם ההצעות הממתינות לפי מסכת. למנהל בלבד (מפתח במכשיר). המספרים נשמרים במכשיר לעשר דקות. */
(function () {
  'use strict';
  var LG = window.LAMED, UI = LG && LG.ui, E = LG && LG.esc;
  if (!LG || !LG.sync) return;
  var CK = 'lg-nihul', TTL = 10 * 60000, ST = { done: 'הושלמה', cancel: 'בוטלה', error: 'נכשלה', start: 'לא הסתיימה', blocked: 'נחסמה' };
  function key() { try { return localStorage.getItem('lg-adm') || ''; } catch (e) { return ''; } }
  function nf(n) { return LG.nf(n || 0); }
  function perek(pk) { var a = String(pk || '').split(',').filter(Boolean); return a.length ? 'פרק ' + a.map(function (n) { try { return /^\d+$/.test(n) ? HD.q(+n) : n; } catch (e) { return n; } }).join(', ') : ''; }
  function get(path) { return LG.sync.api(path, { method: 'GET', headers: { 'x-admin-key': key() } }); }

  /* סיכום אחד לכל התצוגות. שנה אחורה = מתחילת הרישום (כסלו תשפ"ז) */
  function sum(j) {
    var today = LG.ymd(Date.now()), w = LG.addDays(today, -6), m = LG.addDays(today, -29), o = { t: Date.now(), day: 0, week: 0, month: 0, all: 0, done: 0, adm: 0, dev: 0, top: [], rec: [] };
    (j.byDay || []).forEach(function (d) { if (d.day === today) o.day += d.n; if (d.day >= w) o.week += d.n; if (d.day >= m) o.month += d.n; });
    var t = j.totals || {}; o.all = t.n || 0; o.done = t.done || 0; o.adm = t.adm || 0; o.dev = t.devices || 0;
    var by = {}; (j.bySlug || []).forEach(function (r) { by[r.slug] = (by[r.slug] || 0) + r.n; });
    o.top = Object.keys(by).sort(function (a, b) { return by[b] - by[a]; }).slice(0, 5).map(function (s) { return [s, by[s]]; });
    o.rec = (j.recent || []).filter(function (r) { return r.state !== 'blocked'; }).slice(0, 5).map(function (r) { return { t: r.t, s: r.slug, pk: r.pk, city: r.city, st: r.state, adm: r.adm }; });
    return o;
  }
  function prints() {
    try { var c = JSON.parse(localStorage.getItem(CK) || 'null'); if (c && Date.now() - c.t < TTL) return Promise.resolve(c); } catch (e) { }
    return get('/prn/stats?days=365').then(function (j) { var o = sum(j); try { localStorage.setItem(CK, JSON.stringify(o)); } catch (e) { } return o; });
  }
  function nums(o) {
    return '<div class="nh-n">' + [['היום', o.day], ['השבוע', o.week], ['30 יום', o.month], ['סך הכול', o.all]].map(function (x) { return '<div><b>' + nf(x[1]) + '</b><span>' + x[0] + '</span></div>'; }).join('') + '</div>' +
      '<p>מתוך סך הכול הושלמו ' + nf(o.done) + ', ב-' + nf(o.dev) + ' מכשירים' + (o.adm ? '. ' + nf(o.adm) + ' מהן שלך' : '') + '.</p>';
  }
  function lists(o) {
    return (o.top.length ? '<h4>המסכתות שהודפסו הכי הרבה</h4><ul>' + o.top.map(function (r) { return '<li><span>' + E(LG.nameOf(r[0])) + '</span><b>' + nf(r[1]) + '</b></li>'; }).join('') + '</ul>' : '') +
      (o.rec.length ? '<h4>ההדפסות האחרונות</h4><ul>' + o.rec.map(function (r) { return '<li><span>' + E(LG.nameOf(r.s)) + ' ' + E(perek(r.pk)) + '</span><span>' + E(HD.dateTime(r.t)) + (r.adm ? ' · שלך' : '') + (r.st !== 'done' ? ' · ' + (ST[r.st] || '') : '') + '</span></li>'; }).join('') + '</ul>' : '');
  }
  function css() {
    if (document.getElementById('nh-css')) return;
    var s = document.createElement('style'); s.id = 'nh-css'; var F = 'font-family:"Segoe UI",Arial,"Noto Sans Hebrew",sans-serif';
    s.textContent = '.nh{' + F + ';--ui:"Segoe UI",Arial,"Noto Sans Hebrew",sans-serif;background:#fff!important;color:#111!important;font-size:17px;line-height:1.5;direction:rtl;text-align:right}.nh *{font-family:inherit!important;letter-spacing:0}' +
      '.nh h3,.nh h4{color:#111!important;margin:0 0 8px;font-weight:700}.nh h3{font-size:21px}.nh h4{font-size:17px;margin-top:14px}.nh p{margin:8px 0;color:#333}' +
      '.nh-n{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.nh-n>div{background:#eef4fa;border-radius:8px;padding:8px 4px;text-align:center}.nh-n b{display:block;font-size:28px;line-height:1.2;color:#174a7c}.nh-n span{font-size:15px;color:#333}' +
      '.nh ul{list-style:none;margin:0;padding:0}.nh li{display:flex;justify-content:space-between;gap:14px;padding:4px 0;border-bottom:1px solid #e2e6ea}' +
      '.nh a.go,.nh button.go{display:inline-flex;align-items:center;min-height:44px;margin:12px 0 0;padding:6px 18px;border-radius:8px;border:1.5px solid #174a7c;background:#174a7c;color:#fff!important;font-size:17px;font-weight:600;text-decoration:none;cursor:pointer}' +
      '.nh button.ms{min-height:40px;margin:0 0 8px 8px;padding:4px 14px;border-radius:8px;border:1.5px solid #a3221a;background:#fff;color:#a3221a;font-size:17px;font-weight:600;cursor:pointer}' +
      '.bar #prtop .ddp.nh{inset-inline-start:auto;inset-inline-end:0;width:min(440px,92vw);max-width:none;padding:16px 18px;max-height:80vh;overflow:auto;border-radius:12px}' +
      '.nh-home{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;max-width:900px;margin:22px auto}.nh-home>section{border:1px solid #cfd4da;border-radius:12px;padding:16px 20px;box-shadow:0 1px 4px rgba(0,0,0,.08)}' +
      '@media print{.nh-home,#prtop{display:none!important}}';
    document.head.appendChild(s);
  }

  /* ---- דף המסכת: כפתור בסרגל ---- */
  function bar() {
    var sq = document.getElementById('sqtop');
    if (!sq || !key() || document.getElementById('prtop') || !document.body.classList.contains('adm')) return;
    css();
    var d = document.createElement('span'); d.className = 'dd'; d.id = 'prtop';
    d.innerHTML = '<button type="button" class="ddb ib" aria-haspopup="menu" title="כמה הדפסות נעשו באתר"><svg class="ic" aria-hidden="true"><use href="#i-print"/></svg><span class="t">הדפסות</span><span class="badge"></span></button><div class="ddp nh">טוען...</div>';
    sq.after(d);
    var b = d.firstChild, p = d.lastChild, n = b.querySelector('.badge');
    p.addEventListener('click', function (e) { e.stopPropagation(); });
    function fill() {
      return prints().then(function (o) { n.textContent = nf(o.all); p.innerHTML = '<h3>הדפסות באתר</h3>' + nums(o) + lists(o) + '<a class="go" href="admin-prints.html">לכל נתוני ההדפסות</a>'; })
        .catch(function (e) { p.innerHTML = '<h3>הדפסות באתר</h3><p>המספרים לא נטענו כרגע: ' + E(e.message || '') + '</p><a class="go" href="admin-prints.html">לדף נתוני ההדפסות</a>'; });
    }
    b.onclick = function () { ddToggle(b); fill(); };
    fill();
  }

  /* ---- דף הבית: כרטיס למנהל ---- */
  function home(host) {
    if (!key() || !host) return;
    css();
    var w = document.createElement('div'); w.className = 'nh-home';
    w.innerHTML = '<section class="nh"><h3>הדפסות באתר</h3><div>טוען...</div><a class="go" href="admin-prints.html">לכל נתוני ההדפסות</a></section><section class="nh"><h3>הצעות הגולשים</h3><div>טוען...</div></section>';
    host.prepend(w);   /* מעל השער, כדי שייראה בלי גלילה */
    var a = w.children[0].children[1], b = w.children[1].children[1];
    prints().then(function (o) { a.innerHTML = nums(o); }).catch(function (e) { a.innerHTML = '<p>המספרים לא נטענו כרגע: ' + E(e.message || '') + '</p>'; });
    get('/queue?size=5').then(function (j) {
      var c = j.counts || {}, L = Object.keys(c).filter(function (s) { return c[s] > 0 && LG.masechet(s); }).sort(function (x, y) { return c[y] - c[x]; });
      if (!L.length) { b.innerHTML = '<p>אין הצעות שממתינות לך.</p>'; return; }
      b.innerHTML = '<p>ממתינות להכרעתך. לחץ על מסכת כדי לפתוח אותן:</p>' + L.map(function (s) { return '<button type="button" class="ms" data-s="' + E(s) + '">' + E(LG.nameOf(s)) + ' ' + nf(c[s]) + '</button>'; }).join('');
      b.addEventListener('click', function (e) { var x = e.target.closest('[data-s]'); if (!x) return; var s = x.getAttribute('data-s'); try { sessionStorage.setItem('lg-sqopen', s); } catch (y) { } location.href = s + '.html'; });
    }).catch(function (e) { b.innerHTML = '<p>ההצעות לא נטענו כרגע: ' + E(e.message || '') + '</p>'; });
  }
  LG.nihul = { bar: bar, home: home };
  if (document.getElementById('flow')) { setTimeout(bar, 1200); setInterval(bar, 4000); }   /* המנהל עשוי להיכנס אחרי הטעינה */
})();
