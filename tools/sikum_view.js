/* ===== תוספת סיכום: מתג "סיכומים" לגולש, והסתרה בהדפסה (פרומפט 99, 29.11.2026) =====
   פסקת סיכום היא שורה שהטקסט שלה מתחיל ב"לסיכום:" (נכנסת לאתר כ"השלמה" שאושרה בסקירה).
   הגולש רואה אותה כברירת מחדל; מתג "סיכומים" בסרגל מסתיר אותה ונשמר בדפדפן.
   בהדפסה: הדף מסמן את השורות בתוך .sikum-row, וההדפסה נעשית בלי אותן שורות כשהמתג כבוי.
   21.12.2026 (בקשת המנהל): שני הכפתורים, "סיכומים" ו"תוספת סיכום", הם למנהל בלבד. גולש רגיל אינו רואה אותם,
   והסיכומים מוצגים לו תמיד (גם אם כיבה אותם פעם בדפדפן). */
(function(){
  var KEY='lk-sikum', CSS_ID='lk-sikum-css';
  function adm(){try{return typeof isAdmin==='function'&&!!isAdmin()}catch(e){return false}}
  function on(){if(!adm())return true;try{return localStorage.getItem(KEY)!=='0'}catch(e){return true}}
  function setOn(v){try{localStorage.setItem(KEY,v?'1':'0')}catch(e){}}
  function ensureCss(){
    if(document.getElementById(CSS_ID))return;
    var s=document.createElement('style');s.id=CSS_ID;
    s.textContent='body.lk-sikum-off .row.sikum-row{display:none!important}'+
      '@media print{body.lk-sikum-off .row.sikum-row{display:none!important}}'+
      '.row.sikum-row .main{text-align:justify}'+
      '#sikumtog{font:inherit;padding:2px 8px;border:1px solid currentColor;background:transparent;cursor:pointer;border-radius:4px}'+
      '#sikumtog[aria-pressed="false"]{opacity:.6}';
    document.head.appendChild(s);
  }
  function isSikum(row){
    var m=row.querySelector('.main');if(!m)return false;
    return /^\s*לסיכום:/.test(m.textContent||'');
  }
  function mark(){
    document.querySelectorAll('#flow .row').forEach(function(r){
      if(isSikum(r))r.classList.add('sikum-row');else r.classList.remove('sikum-row');
    });
  }
  function apply(){
    ensureCss();mark();
    document.body.classList.toggle('lk-sikum-off',!on());
    var b=document.getElementById('sikumtog');
    if(b)b.style.display=adm()?'':'none';
    if(b){b.setAttribute('aria-pressed',on()?'true':'false');b.textContent=on()?'סיכומים: מוצגים':'סיכומים: מוסתרים'}
  }
  function addButton(){
    if(document.getElementById('sikumtog'))return;
    var host=document.querySelector('#bar .tools')||document.getElementById('bar');
    if(!host)return;
    var b=document.createElement('button');b.id='sikumtog';b.type='button';
    b.title='הצג או הסתר את פסקאות הסיכום בסוגיות (נשמר בדפדפן)';
    b.addEventListener('click',function(){setOn(!on());apply()});
    host.appendChild(b);
  }
  /* כפתור "תוספת סיכום" גלוי בסרגל העליון במצב עריכה (לא רק בחלונית הסגנונות) */
  function addSikumBtn(){
    var b=document.getElementById('sikumadd');
    if(!b){
      var anchor=document.getElementById('skpbtn')||document.getElementById('sikumtog');
      if(!anchor)return;
      b=document.createElement('button');b.id='sikumadd';b.type='button';
      b.textContent='תוספת סיכום';b.title='סמן סוגיה, ולחץ: הסיכום נכתב בענן ויופיע ב"סקור סכם"';
      b.style.cssText='font:inherit;padding:2px 8px;margin-inline-start:4px;border:1px solid currentColor;background:transparent;cursor:pointer;border-radius:4px';
      b.addEventListener('mousedown',function(e){e.preventDefault()});
      b.addEventListener('click',function(){if(window.skmSikum)window.skmSikum()});
      anchor.after(b);
    }
    b.style.display=(adm()&&document.body.classList.contains('ed'))?'':'none';
  }
  function init(){
    addButton();addSikumBtn();apply();
    var f=document.getElementById('flow');
    if(f&&window.MutationObserver){
      var t=null;new MutationObserver(function(){clearTimeout(t);t=setTimeout(function(){addButton();addSikumBtn();apply()},120)})
        .observe(f,{childList:true,subtree:true});
    }
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
