  /* =================== מנוע הדפסה ל-PDF (11.10.2026) ===================
     מוזרק לדף המסכת. במצב הדפסה (?print=1) הוא מחליף את התצוגה בעמודי A4 בשני טורים, ואת העימוד הוא מחשב בעצמו:
     סרגל אחד רציף (#flow) ברוחב המסילה והמידה, מדידת כל שורה, ואז מילוי טור אחר טור עד לגובה הנטו פחות הערות
     השוליים של אותו טור. הטור מוצג כחלון חיתוך על הסרגל הרציף, ולכן שבירת השורות זהה לאתר.
     כל המידות בקובץ הפרופיל (print-profiles/a4.json). פרופיל B5 יהיה קובץ נוסף ולא מנוע חדש.
     הפקת ה-PDF עצמו: tools/print/render_pdf.py (דפדפן אחד קבוע, לא דפדפן הלומד). */
  (function(){
  var QS=new URLSearchParams(location.search);
  var ON=QS.get('print')==='1';
  var MM=96/25.4;                         /* פיקסלים למילימטר */
  var PT=96/72;
  var FAM=[['Frank',400],['Frank',700],['Frank',900],['Vilna',300],['Vilna',400],['Vilna',500],['Vilna',700],['Vilna',900]];
  var HEADS={'nose':1,'dh':1,'perek-range':1,'perek-start':1,'hatz':1};
  function ge(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function lsGet(k,d){try{var v=localStorage.getItem(k);return v===null?d:v}catch(e){return d}}
  function lsSet(k,v){try{localStorage.setItem(k,v)}catch(e){}}

  /* ---------- פרומפט 86 (23.11.2026): פס ההתקדמות, הגבלת המבקר ורישום ההדפסות ---------- */
  /* היום לפי הלוח של ישראל (המגבלה היומית מתחלפת בחצות בישראל, בכל מקום שהלומד נמצא) */
  function ilDay(t){try{return new Date(t||Date.now()).toLocaleDateString('en-CA',{timeZone:'Asia/Jerusalem'})}catch(e){return new Date((t||Date.now())+3*3600000).toISOString().slice(0,10)}}
  function prnRnd(n){var s='',a='abcdefghijklmnopqrstuvwxyz0123456789';
    try{var u=new Uint8Array(n);crypto.getRandomValues(u);for(var i=0;i<n;i++)s+=a[u[i]%36]}catch(e){for(var j=0;j<n;j++)s+=a[Math.floor(Math.random()*36)]}
    return s}
  /* מזהה מכשיר אנונימי: של מערכת הלומד (lg-pid) אם יש, ואחרת מזהה אקראי של ההדפסה. בלי שם ובלי כתובת */
  function prnDid(){var v=lsGet('lg-pid','');if(/^[a-z0-9]{8,20}$/.test(v))return v;
    v=lsGet('lg-did','');if(!/^[a-z0-9]{8,20}$/.test(v)){v=prnRnd(14);lsSet('lg-did',v)}return v}
  function prnDev(){var w=Math.min(screen.width||innerWidth,screen.height||innerHeight),t=('ontouchstart' in window)||(navigator.maxTouchPoints>0);
    return !t?'d':(w<600?'m':'t')}
  /* שירות ההפקה בשרת (leokmei-print) פותח את הדף כמבקר, בהזמנת המנהל: הוא מסמן את עצמו, ואינו נספר ואינו מוגבל כאן
     (שם יש אכיפה משלו לפי מפתח המנהל, וההדפסה נרשמת מחלון המנהל) */
  function prnSvc(){return lsGet('lg-prn-svc','')==='1'}
  function prnApiUrl(){try{return SUGGEST_API}catch(e){return 'https://leokmei-suggest.m7654301.workers.dev'}}
  /* בקשה לשרת העריכות. בלי מפתח מנהל - text/plain (בקשה פשוטה, בלי בקשת בדיקה מוקדמת). תשובה שלא הגיעה תוך ms - null */
  function prnPost(path,body,ms){
    var h={'content-type':'text/plain;charset=utf-8'},k=admHdr();if(k['x-admin-key'])h['x-admin-key']=k['x-admin-key'];
    var ctl=null;try{ctl=new AbortController()}catch(e){}
    var tm=setTimeout(function(){try{ctl&&ctl.abort()}catch(e){}},ms||6000);
    return fetch(prnApiUrl()+path,{method:'POST',headers:h,body:JSON.stringify(body),cache:'no-store',signal:ctl?ctl.signal:undefined})
      .then(function(r){return r.ok?r.json():null}).catch(function(){return null}).then(function(j){clearTimeout(tm);return j})}
  /* סדר העמודים לחוברת / שניים בעמוד. n = מספר העמודים; מחזיר רשימת צדדים, לכל צד [שמאל, ימין] (מספרי עמוד מ-1, 0 = ריק).
     חוברת עברית (כריכה מימין): בחוץ - עמוד 1 משמאל לקפל ועמוד האחרון מימין; מאחוריו 2 מימין ו-(אחרון פחות 1) משמאל, וכן הלאה פנימה.
     שניים בעמוד: לפי סדר הקריאה, הראשון מימין והשני משמאל. (משותף להפקה בשרת ולהדפסה בדפדפן) */
  function prnImpOrder(n,mode){
    var o=[],N,s;
    if(mode==='book'){N=Math.ceil(n/4)*4;
      for(s=0;s<N/4;s++){o.push([1+2*s,N-2*s]);o.push([N-1-2*s,2+2*s])}
      return o.map(function(sd){return sd.map(function(p){return p<=n?p:0})})}
    for(s=0;s<n;s+=2)o.push([s+2<=n?s+2:0,s+1]);
    return o}
  /* ---------- פרומפט 115 (6.12.2026): הדפסה מוכנה מראש ----------
     כל פרק מעומד מראש בענן (.github/workflows/print-prerender.yml) בארבעה וריאנטים: A4/B5 x עם תוס'/בלי. הקבצים יושבים באתר עצמו
     (leokmei.com/print/<מסכת>/...), והמניפסט print/<מסכת>.json אומר לכל פרק ווריאנט מה החתימה של הקובץ.
     החתימה (prnSig) מחושבת כאן, בדף ההדפסה עצמו, באותה נקודה בדיוק גם בענן (כשהקובץ מעומד) וגם אצל הגולש (כשהוא לוחץ "הדפס"):
     גרסת הקוד (כתובות הקוד והעיצוב של הדף, בגרסתן, וגיליון העיצוב שבתוך הדף), הפרופיל, ונתוני הפרק כפי שהם עכשיו - אחרי
     העריכות החיות - ותוס' הפרק עם הנוסחים שנבחרו. קובץ מוגש רק כשהחתימה שלו זהה לחתימה שחושבה עכשיו; אחרת - עימוד חי כמו תמיד.
     כך אין קובץ ישן שנראה כחדש. שם הקובץ כולל את החתימה, ולכן גם מטמון של דפדפן או של Cloudflare אינו יכול להגיש קובץ אחר. */
  var PRN_SIGV='p115v1';
  function prnSha256(str){
    var u=unescape(encodeURIComponent(str)),n=u.length,i,j;
    var K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,
      0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
      0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,
      0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
      0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,
      0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
    var H=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
    var nb=((n+9+63)>>6)<<6,B=new Uint8Array(nb);for(i=0;i<n;i++)B[i]=u.charCodeAt(i);B[n]=0x80;
    var bits=n*8;B[nb-4]=(bits>>>24)&255;B[nb-3]=(bits>>>16)&255;B[nb-2]=(bits>>>8)&255;B[nb-1]=bits&255;
    B[nb-5]=Math.floor(n/0x20000000)&255;
    var W=new Array(64);
    for(var o=0;o<nb;o+=64){
      for(i=0;i<16;i++)W[i]=(B[o+4*i]<<24)|(B[o+4*i+1]<<16)|(B[o+4*i+2]<<8)|B[o+4*i+3];
      for(i=16;i<64;i++){var x=W[i-15],y=W[i-2];
        var s0=((x>>>7)|(x<<25))^((x>>>18)|(x<<14))^(x>>>3),s1=((y>>>17)|(y<<15))^((y>>>19)|(y<<13))^(y>>>10);
        W[i]=(W[i-16]+s0+W[i-7]+s1)|0}
      var a=H[0],b=H[1],c=H[2],d=H[3],e=H[4],f=H[5],g=H[6],h=H[7];
      for(j=0;j<64;j++){
        var S1=((e>>>6)|(e<<26))^((e>>>11)|(e<<21))^((e>>>25)|(e<<7)),ch=(e&f)^(~e&g),t1=(h+S1+ch+K[j]+W[j])|0;
        var S0=((a>>>2)|(a<<30))^((a>>>13)|(a<<19))^((a>>>22)|(a<<10)),mj=(a&b)^(a&c)^(b&c),t2=(S0+mj)|0;
        h=g;g=f;f=e;e=(d+t1)|0;d=c;c=b;b=a;a=(t1+t2)|0}
      H[0]=(H[0]+a)|0;H[1]=(H[1]+b)|0;H[2]=(H[2]+c)|0;H[3]=(H[3]+d)|0;H[4]=(H[4]+e)|0;H[5]=(H[5]+f)|0;H[6]=(H[6]+g)|0;H[7]=(H[7]+h)|0}
    return H.map(function(v){return ('00000000'+(v>>>0).toString(16)).slice(-8)}).join('')}
  /* גרסת הקוד: מן הדף כפי שהוא בשרת (לא מן הדף אחרי שהקוד שינה אותו). כתובות יחסיות בלבד, בלי נתוני המסכת (data.js, x.js),
     שהשינוי שלהם נמדד בנתוני הפרק עצמם. ועוד גיליון העיצוב שבתוך הדף */
  var PRN_CV=null;
  function prnCodeVer(){
    if(PRN_CV)return PRN_CV;
    PRN_CV=fetch(location.pathname,{cache:'force-cache'}).then(function(r){if(!r.ok)throw new Error('html '+r.status);return r.text()}).then(function(h){
      var urls=[],st=[],m,re=/<(?:script|link)\b[^>]*?\b(?:src|href)="([^"]+)"[^>]*>/g,rs=/<style\b[^>]*>([\s\S]*?)<\/style>/g;
      while((m=re.exec(h))){var u=m[1];if(/^(?:[a-z]+:)?\/\//i.test(u)||/^data:/.test(u))continue;
        var base=u.replace(/^\//,'').split('?')[0];if(base===SLUG+'.data.js'||base===SLUG+'.x.js'||/\.html$/.test(base))continue;
        if(!/\.(?:js|css)$/.test(base))continue;urls.push(u.replace(/^\//,''))}
      while((m=rs.exec(h)))st.push(m[1]);
      urls.sort();
      return prnSha256(JSON.stringify([urls,prnSha256(st.join('\n'))])).slice(0,24)});
    PRN_CV.catch(function(){PRN_CV=null});
    return PRN_CV}
  function prnProfCanon(name){
    return prnProfText(name).then(function(t){var j=null;try{j=JSON.parse(t)}catch(e){}
      return (j&&j.from)?prnProfText(j.from).then(function(t2){return [name,t,t2]}):[name,t]})}
  function prnVarOf(pname,tos){return (pname==='b5-large'?'b5':'a4')+(tos?'t1':'t0')}
  function prnUnitsOf(n){
    var M=perekMap(),out=[];
    D.pages.forEach(function(p){var us=[];(p.units||[]).forEach(function(u){if(M.upk[u.id]===n)us.push(u)});
      if(us.length)out.push([p.daf||'',p.perek||'',p.perekName||'',us])});
    return out}
  function prnSigRepl(k,v){return (k&&k.charAt(0)==='_')?undefined:v}
  /* n = מספר הפרק (perekMap), tos = האם עם תוס', pname = שם הפרופיל המלא (a4-large / b5-large), picks = הנוסחים שנבחרו (PUBN) */
  function prnSig(n,tos,pname,picks){
    return Promise.all([prnCodeVer(),prnProfCanon(pname)]).then(function(cp){
      var ctx={chap:D.chap,mbt:D.mbt,mnseg:D.mnseg,masechet:D.masechet,sty:D.sty,am:D.am,ed:D.ed,nk:D.nk};
      var T=0;if(tos){T=tosItems().filter(function(it){return +it.perek===n}).map(function(it){return [it,(picks&&picks[it.n])||'']})}
      return prnSha256(JSON.stringify([PRN_SIGV,cp[0],cp[1],n,tos?1:0,ctx,prnUnitsOf(n),T],prnSigRepl)).slice(0,32)})}
  /* 10.12.2026 (מיכאל: "כפתור שמפיק לי מסכת, ואם כבר מוכן - מביא את המוכן"): חתימת המסכת השלמה (A4, עם תוס', שיננא בסוף -
     הוריאנט a4t1q, פרק 0 במניפסט). נגזרת מחתימות כל הפרקים (A4 עם תוס') ומקובץ ראשי התיבות של המסכת: עריכה בפרק כלשהו,
     נוסח תוס' שנבחר, או שינוי בקוד - משנים אותה */
  function prnAbbrHash(){return fetch('abbr/'+SLUG+'.json',{cache:'no-cache'}).then(function(r){return r.ok?r.text():''}).catch(function(){return ''}).then(function(t){return prnSha256(t).slice(0,16)})}
  async function prnSigAll(picks){var M=perekMap(),ss=[];for(var n=1;n<=M.np;n++)ss.push(await prnSig(n,true,'a4-large',picks));
    return prnSha256(JSON.stringify(['allq2',ss,await prnAbbrHash()])).slice(0,32)}
  /* סריקה (?print=1&prnsigs=1&dry=1): החתימות של כל הפרקים בכל הוריאנטים, בלי עימוד. כך התור בענן יודע מה השתנה */
  async function prnSigScan(){
    var picks={};
    try{var r=await fetch(SUGGEST_API+'/tos?slug='+encodeURIComponent(SLUG),{cache:'no-store'});var j=await r.json();
      if(j&&j.ok&&j.pub)Object.keys(j.pub).forEach(function(k){if(j.pub[k]&&j.pub[k].t)picks[k]=j.pub[k].t});
      if(!j||!j.ok)throw new Error('tos')}catch(e){return {error:'לא נמשכו הנוסחים שנבחרו'}}
    var M=perekMap(),keys={},out={code:await prnCodeVer(),np:M.np,ch:{}};
    D.pages.forEach(function(p,q){if(!(p.perek||p.perekName)||!(p.units&&p.units.length))return;var k=perekKey(p);
      if(!keys[k])keys[k]={k:k,a:q,b:q};else keys[k].b=q});
    var byN={};Object.keys(keys).forEach(function(k){var n=perekNum(k);if(n&&!byN[n])byN[n]=keys[k]});
    var hasTos=tosItems().length>0;
    for(var n=1;n<=M.np;n++){var e=byN[n],tc=tosItems().filter(function(it){return +it.perek===n}).length;
      var c={pk:e?e.k:'#'+n,from:e?D.pages[e.a].daf:'',to:e?D.pages[e.b].daf:'',tc:tc,units:prnUnitsOf(n).reduce(function(s,x){return s+x[3].length},0),sig:{}};
      if(!c.from){var s0=M.flat[M.starts[n-1]];if(s0){c.from=c.to=D.pages[s0.q].daf}}
      var vs=[['a4-large',0],['b5-large',0]];if(hasTos&&tc)vs.push(['a4-large',1],['b5-large',1]);
      for(var i=0;i<vs.length;i++)c.sig[prnVarOf(vs[i][0],vs[i][1])]=await prnSig(n,!!vs[i][1],vs[i][0],picks);
      out.ch[n]=c}
    /* המסכת השלמה - "פרק 0" */
    var NU=0;D.pages.forEach(function(p){NU+=(p.units||[]).length});
    var DFS=D.pages.filter(function(p){return p.daf}).map(function(p){return p.daf});
    out.ch[0]={pk:'all',from:DFS[0]||'',to:DFS[DFS.length-1]||'',tc:tosItems().length,units:NU,sig:{a4t1q:await prnSigAll(picks)}};
    return out}
  function prnPdfLib(){
    if(window.PDFLib)return Promise.resolve(window.PDFLib);
    return new Promise(function(ok,no){var sc=document.createElement('script');sc.src='pdf-lib.min.js';
      sc.onload=function(){window.PDFLib?ok(window.PDFLib):no(new Error('pdf-lib'))};sc.onerror=function(){no(new Error('pdf-lib'))};document.head.appendChild(sc)})}
  async function prnImposeReady(bytes,mode){
    var L=await prnPdfLib(),src=await L.PDFDocument.load(bytes),out=await L.PDFDocument.create();
    var emb=await out.embedPages(src.getPages()),SW=841.89,SH=595.28,HW=SW/2;
    prnImpOrder(emb.length,mode).forEach(function(sd){var pg=out.addPage([SW,SH]);
      sd.forEach(function(p,side){if(!p)return;var e=emb[p-1],sc=Math.min(HW/e.width,SH/e.height),w=e.width*sc,h=e.height*sc;
        pg.drawPage(e,{x:side*HW+(HW-w)/2,y:(SH-h)/2,width:w,height:h})})});
    return await out.save()}
  function prnFetchT(u,ms,opt){var ctl=null;try{ctl=new AbortController()}catch(e){}
    var tm=setTimeout(function(){try{ctl&&ctl.abort()}catch(e){}},ms);
    return fetch(u,Object.assign({signal:ctl?ctl.signal:undefined},opt||{})).then(function(r){clearTimeout(tm);return r},function(e){clearTimeout(tm);throw e})}
  /* האם יש קובץ מוכן לחתימה הזאת. מחזיר {url, e} או {stale:1} (יש קובץ, אבל של נוסח קודם) או null */
  function prnReadyFind(n,vr,sig){
    return prnFetchT('print/'+SLUG+'.json',5000,{cache:'no-cache'}).then(function(r){return r.ok?r.json():null}).then(function(m){
      var e=m&&m.ch&&m.ch[n]&&m.ch[n][vr];if(!e)return null;
      if(e.sig===sig&&e.f)return {url:'print/'+SLUG+'/'+e.f,e:e};
      return {stale:1,e:e}}).catch(function(){return null})}
  /* הורדת הקובץ המוכן בחלון ההדפסה. נכשל - מחזיר false, והעימוד החי ממשיך */
  async function prnReadyGet(hit,fname,lay){
    var r=await prnFetchT(hit.url,60000,{cache:'force-cache'});if(!r.ok)throw new Error('קוד '+r.status);
    var buf=await r.arrayBuffer();
    if(buf.byteLength<2000||String.fromCharCode.apply(null,new Uint8Array(buf.slice(0,5)))!=='%PDF-')throw new Error('הקובץ פגום');
    if(lay==='book'||lay==='2up'){buf=await prnImposeReady(buf,lay);fname=fname.replace(/\.pdf$/,lay==='book'?' - חוברת A5.pdf':' - שניים בעמוד.pdf')}
    var blob=new Blob([buf],{type:'application/pdf'}),u=URL.createObjectURL(blob);
    var a=document.createElement('a');a.href=u;a.download=fname;document.body.appendChild(a);a.click();
    return {u:u,fname:fname,bytes:blob.size}}
  /* ---------- סוף פרומפט 115 ---------- */
  var PRN_MSG='ניתן להדפיס פרק אחד ביום. מחר אפשר להדפיס פרק נוסף.';
  /* הרשאת הדפסה למבקר (פרק n של המסכת הזאת). שתי שכבות: המכשיר (lg-prn-day) והשרת. אחת מהן חוסמת - חסום.
     השרת אינו זמין - לפי המכשיר בלבד (לא חוסמים לומד בגלל תקלה). הדפסה חוזרת של אותו פרק באותו יום - מותרת */
  function prnAllow(n){
    var key=SLUG+'|'+n,day=ilDay(),loc=null;try{loc=JSON.parse(lsGet('lg-prn-day','')||'null')}catch(e){}
    var ldeny=!!(loc&&loc.d===day&&loc.k&&loc.k!==key);
    return prnPost('/prn/allow',{slug:SLUG,pk:n,did:prnDid(),dev:prnDev(),ldeny:ldeny?1:0},6000).then(function(j){
      var sdeny=!!(j&&j.ok&&j.allowed===false);
      if(ldeny||sdeny)return {allowed:false,msg:PRN_MSG,offline:!j};
      lsSet('lg-prn-day',JSON.stringify({d:day,k:key}));
      return {allowed:true,offline:!j}})}
  /* פס ההתקדמות של חלון ההדפסה (#prnprog נוצר בראש הדף, לפני טעינת הנתונים - ראה PRN_EARLY ב-build_site.py) */
  function prnProg(txt,frac){var s=document.getElementById('prnps'),i=document.getElementById('prnpi');try{if(txt!=null&&window.__PRN)window.__PRN.prog=txt}catch(e){}
    if(s&&txt!=null)s.textContent=txt;if(i&&frac!=null)i.style.width=Math.max(3,Math.min(100,Math.round(frac*100)))+'%'}
  function prnProgEnd(title,msg,isErr){var p=document.getElementById('prnprog');if(!p)return;
    try{clearInterval(window.__prnTick)}catch(e){}
    var h=p.querySelector('h1'),e=document.getElementById('prnpe'),s=document.getElementById('prnps'),b=p.querySelector('.pbar'),t=document.getElementById('prnpt');
    if(h)h.textContent=title;if(s)s.textContent='';if(b)b.style.display='none';if(t)t.textContent='';
    if(e){e.textContent=msg;e.hidden=false;e.style.color=isErr?'':'#1d1a16'}}
  function prnProgHide(){var p=document.getElementById('prnprog');if(p)p.remove();try{clearInterval(window.__prnTick)}catch(e){}}
  /* הפסקה קצרה לדפדפן: מצייר את פס ההתקדמות ומגיב לגולש. אינה משנה דבר בעימוד */
  function yieldUI(){return new Promise(function(r){var d=0,f=function(){if(!d){d=1;r()}};
    try{requestAnimationFrame(function(){setTimeout(f,0)})}catch(e){}setTimeout(f,60)})}

  /* ---------- טעינת נתוני התוספות והנוסחים שנבחרו ---------- */
  function tosItems(){return (window.__TOS&&window.__TOS.items)||[]}
  /* ב1: מקום ההפניה מדלג על פיסוק צמוד (גם אחרי רווח שגוי) ועל "וכו'" / "וגו'" שאחרי העוגן */
  var PUNCT_AFTER=[/^[.,:;!?\u05C3]+/,/^\s+[.,:;!?]+/,/^[\s,]*(?:וכו|וגו)['\u05F3](?:[.,:;!?]+)?/];
  /* ב7 (5.11.2026): תווית ארוכה בעמודת השוליים אינה מתכווצת לגופן זעיר: מתחת ל-labelMinScale היא נשברת לשתי שורות
     בגודלה הרגיל; ואם גם בשתי שורות אינה נכנסת - הקטנה מתונה עד labelMinScale בלבד */
  var PROF=null;
  /* פרומפט 60 א (17.11.2026): כותרת צד קצרה (עד שלוש מילים, "מתקיף רנב"י:") אינה נשברת: קודם הקטנה מתונה עד LBL1 בשורה
     אחת, ורק אם גם זה אינו נכנס - שתי שורות. אותו כלל ב-fitAnchors (build_site.py), ולכן גם באתר, במצב דפוס ובהדפסה */
  var LBL1=0.62;
  function lblShort(w){return (w.textContent||'').trim().split(/\s+/).filter(Boolean).length<=3}
  function labelWrap(f){var LMIN=(PROF&&PROF.labelMinScale)||0.74;
    [].slice.call(f.querySelectorAll('.rail > .win')).forEach(function(w){
      var fs=parseFloat(w.style.fontSize);if(!fs||fs>=LMIN)return;
      if(fs>=LBL1-0.001&&lblShort(w))return;
      w.style.fontSize='';w.classList.add('w2');
      var rail=w.parentElement,tw=rail.getBoundingClientRect().width;
      var sc=1;while(w.scrollWidth>tw+1&&sc>LMIN){sc=Math.max(LMIN,sc-0.06);w.style.fontSize=sc.toFixed(2)+'em'}})}
  /* 6.11.2026 (בעל הפרויקט): כותרת צד ארוכה לעולם אינה פותחת שורה ריקה בטקסט שמולה.
     שורה שהמסילה שלה גבוהה מן הטקסט: אם המסילה של השורה הבאה ריקה ויש בה מקום - הכותרת גולשת אליה
     והשורה נשארת בגובה הטקסט. אחרת הכותרת מוקטנת לשורה אחת (עד 0.6), ורק אם גם זה אינו מספיק - נשארת. */
  function railNoGap(f){
    var rows=[].slice.call(f.children).filter(function(r){return r.classList&&r.classList.contains('row')});
    var H=[];
    rows.forEach(function(r){var rl=r.querySelector(':scope > .rail');if(rl){rl.style.height='';rl.style.overflow=''}});
    /* פרומפט 49 (16.11.2026, מהירות בלי שינוי בתוצאה): המדידה של כל שורה תלויה רק בשורה עצמה (גובה הטקסט שלה, ותחתית
       הכותרות שבמסילה שלה ביחס לראש השורה). לכן קודם מודדים את כולן במעבר אחד (כתיבה אחת, קריאה אחת) - ורק השורות
       שהכותרת שלהן אינה נכנסת עוברות את הטיפול המלא, אחת אחרי השנייה כמו קודם. עד כאן כל שורה כפתה עימוד מחדש של כל
       הסרגל (כ-4.5 שניות לפרק). בדיקת הזהות: tools/print/pm_identity.py */
    var C=[];
    rows.forEach(function(r,i){var rl=r.querySelector(':scope > .rail');if(!rl)return;
      var ws=[].slice.call(rl.querySelectorAll('.win')).filter(function(w){return w.textContent.trim()});
      if(ws.length)C.push({r:r,i:i,rl:rl,ws:ws})});
    C.forEach(function(c){c.rl.style.height='0px';c.rl.style.overflow='visible'});
    C.forEach(function(c){var rt=c.r.getBoundingClientRect();c.fit=Math.max.apply(null,c.ws.map(function(w){return w.getBoundingClientRect().bottom}))-rt.top<=rt.height+1});
    C.forEach(function(c){c.rl.style.height='';c.rl.style.overflow=''});
    var BAD=new Set();C.forEach(function(c){if(!c.fit)BAD.add(c.r)});
    rows.forEach(function(r,i){
      if(!BAD.has(r))return;
      var rl=r.querySelector(':scope > .rail');if(!rl)return;
      var ws=[].slice.call(rl.querySelectorAll('.win')).filter(function(w){return w.textContent.trim()});
      if(!ws.length)return;
      rl.style.height='0px';rl.style.overflow='visible';
      var rt=r.getBoundingClientRect(),h=rt.height;
      var bottom=function(){return Math.max.apply(null,ws.map(function(w){return w.getBoundingClientRect().bottom}))-rt.top};
      var need=bottom();
      if(need<=h+1){rl.style.height='';rl.style.overflow='';return}
      var nx=rows[i+1],nr=nx&&nx.querySelector(':scope > .rail');
      var free=nx&&(!nr||!nr.textContent.trim())&&need-h<=nx.getBoundingClientRect().height+1;
      if(free)return;
      ws.forEach(function(w){w.classList.remove('w2');w.style.whiteSpace='nowrap'});
      var sc=1;
      while(sc>0.6&&(bottom()>h+1||ws.some(function(w){return w.scrollWidth>rl.clientWidth+1}))){
        sc=Math.max(0.6,sc-0.05);ws.forEach(function(w){w.style.fontSize=sc.toFixed(2)+'em'})}
      if(bottom()>h+1){ws.forEach(function(w){w.style.whiteSpace=''});rl.style.height='';rl.style.overflow=''}})}
  function afterPunct(t,o){
    for(var guard=0;guard<6;guard++){var r=t.slice(o),m=null;
      for(var i=0;i<PUNCT_AFTER.length&&!m;i++)m=r.match(PUNCT_AFTER[i]);
      if(!m||!m[0].length)break;o+=m[0].length}
    return o}
  function tosHeb(it){return it.hnHeb||it.hn}
  /* כותרת שאין בה שום אות (רק תגיות, רווחים או ניקוד) */
  function emptyHead(u){
    var t=String(u.a||'')+(u.l||[]).map(function(l){return l&&l[1]||''}).join('');
    return !t.replace(/<[^>]*>/g,'').replace(/&nbsp;|&#160;|[\s֑-ׇ]/g,'')}
  function pageIdxOf(daf){for(var i=0;i<D.pages.length;i++)if(D.pages[i].daf===daf)return i;return -1}

  /* ---------- עוגן הסימן בטקסט (אותו אלגוריתם כמו באתר: טקסט הקשר ומספר מופע) ---------- */
  var NIKD=/[֑-ׇ]/, LET=/[א-ת]/, SEP=/[\s\-־]/;
  function normCtx(s){var o='',c;for(var i=0;i<s.length;i++){c=s[i];
      if(NIKD.test(c))continue;
      if(LET.test(c))o+=c;
      else if(SEP.test(c)){if(o.length&&o[o.length-1]!==' ')o+=' '}}
    return o.trim()}
  function buildIndex(rows){
    var s='',map=[];
    rows.forEach(function(r){var m=r[1].querySelector(':scope > .main');if(!m)return;
      var w=document.createTreeWalker(m,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
        return n.parentElement&&n.parentElement.closest('.tm,.mlabel,.srcb')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT}});
      var n,lastP=null;
      while((n=w.nextNode())){
        var p=n.parentElement.closest('p');
        if(p!==lastP&&s.length&&s[s.length-1]!==' '){s+=' ';map.push(null)}
        lastP=p;
        var t=n.nodeValue;
        for(var i=0;i<t.length;i++){var c=t[i];
          if(NIKD.test(c))continue;
          if(LET.test(c)){s+=c;map.push([n,i+1])}
          else if(SEP.test(c)){if(s.length&&s[s.length-1]!==' '){s+=' ';map.push([n,i+1])}}}}
      if(s.length&&s[s.length-1]!==' '){s+=' ';map.push(null)}});
    return {s:s,map:map}}
  function findAt(idx,ctx,occ){
    var k=-1,from=0,seen=0;
    while(true){k=idx.s.indexOf(ctx,from);if(k<0)return null;
      var before=k===0||idx.s[k-1]===' ',after=k+ctx.length>=idx.s.length||idx.s[k+ctx.length]===' ';
      if(before&&after){seen++;if(seen===occ){
          var e=k+ctx.length-1;
          while(e>=k&&!idx.map[e])e--;
          return idx.map[e]||null}}
      from=k+1}}
  function lineOf(ref){var m=/\.(\d+)$/.exec(ref||'');return m?+m[1]:0}

  /* ---------- שיוך לפרק (פרומפט 31, 11.11.2026) ----------
     כלל: שיוך תוספות לפרק - לפי perek של הפריט בלבד (בית החרושת קבע אותו). לא לפי הדף ולא לפי תיוג העמוד.
     הפרק של כל יחידת טקסט נגזר מרשימת המשניות (D.mbt: המשנה הראשונה של כל פרק) ומשורת ה"הדרן" שחותמת את הפרק
     הקודם. תיוג העמוד (p.perek) אינו אמין בדף שמתחלף בו פרק: בשבת לו: שארית פרק ב יושבת בעמוד "לה." ושורות
     פתיחת פרק ג בסופו, ובמז. שארית פרק ג יושבת בעמוד שמתויג "פרק רביעי". */
  var PMAP=null;
  function perekMap(){
    if(PMAP)return PMAP;
    var flat=[],pos={},keys=[];
    D.pages.forEach(function(p,q){var kk=perekKey(p);if(keys[keys.length-1]!==kk)keys.push(kk);
      p.units.forEach(function(u,k){pos[u.id]=flat.length;flat.push({q:q,k:k,u:u})})});
    var HDR={'perek-range':1,'perek-start':1,'perek-num':1,'perek-name':1};
    var m1={};(D.mbt||[]).forEach(function(m){var i=pos[m.id];if(i!==undefined&&(m1[m.p]===undefined||i<m1[m.p]))m1[m.p]=i});
    var starts=[0],how=[];
    /* מספר הפרקים - לפי רשימת המשניות כשהיא קיימת. תוויות הפרק בוורד אינן אמינות למניין: בעירובין פרק ז מתויג
       "פרק שישי", בסנהדרין שני פרקים מתויגים "פרק שני" ופרק ג "פרק ראשון", ובפסחים יש קטע בלי תווית לפני פרק א */
    var labKeys=keys.filter(function(k){return k!=='|'}),NP=0;
    Object.keys(m1).forEach(function(p){if(+p>NP)NP=+p});
    if(!NP)NP=labKeys.length;
    function byLabel(n,prev){   /* גיבוי בלי משנה: העמוד הראשון שתיוגו לפרק, ומשם אחורה על שורות פתיחת הפרק */
      for(var q=0;q<D.pages.length;q++)if(perekKey(D.pages[q])===labKeys[n-1]&&D.pages[q].units.length){
        var s=pos[D.pages[q].units[0].id];while(s-1>prev&&HDR[flat[s-1].u.k])s--;return s}
      return -1}
    for(var n=2;n<=NP;n++){
      var prev=starts[starts.length-1],s=-1,m=m1[n];
      if(m!==undefined&&m>prev){
        for(var i=m-1;i>prev;i--)if(flat[i].u.k==='hadran'){s=i+1;break}
        if(s<0){s=m;while(s-1>prev&&HDR[flat[s-1].u.k])s--}
        how.push('mbt')}
      else{s=byLabel(n,prev);how.push('label')}
      if(s<=prev)s=prev+1;
      starts.push(s)}
    var upk={},n0=1;
    flat.forEach(function(x,i){while(n0<starts.length&&i>=starts[n0])n0++;upk[x.u.id]=n0});
    /* תווית כל פרק (לכותרת הרצה): תווית העמוד שבו המשנה הראשונה שלו, ובלי משנה - העמוד שבו הפרק מתחיל */
    var lab=[];for(var n1=1;n1<=NP;n1++){var at=m1[n1]!==undefined?m1[n1]:starts[n1-1],pg=D.pages[flat[at]?flat[at].q:0]||{};
      lab.push({perek:pg.perek||'',perekName:pg.perekName||''})}
    PMAP={flat:flat,pos:pos,keys:keys,starts:starts,upk:upk,how:how,np:NP,m1:m1,lab:lab};
    return PMAP}
  /* =================== פרומפט 80 ג (23.11.2026): "חזרה מהירה" בסוף כל פרק ===================
     כל הפרק בעמוד-שניים: לכל משנה - מספרה, ד"ה המשנה (מנוקד: תחילת המשנה עד הפיסוק הראשון) ונושאי המשנה (המילים שסומנו
     כעיקר המשנה, i.ns). מתחתיה, לפי הסדר: ד"ה המשנה של הסוגיות (מנוקדים) וכותרות הנושא, עם ציון הדף בצד. בלי שאלות
     (הבנק אינו טוב לדעת מיכאל, ושאלות שכתב או אישר לפרק - אין במאגר). נבנה מן הנתונים שבדף בזמן ההדפסה (כולל עריכות היום).
     גם עמוד נפרד באתר: <מסכת>.html?qr=1 (וכל פרק: ?qr=1&qrp=3). ?qrp=0 בהדפסה - בלי. */
  function qrTxt(h){return String(h||'').replace(/<span class="nks">([^<]*)<\/span>/g,'$1').replace(/<i class="mk"[^>]*>[^]*?<\/i>\s*/g,'')
      .replace(/<sup[^>]*>[^]*?<\/sup>/g,'').replace(/<(?!\/?(?:i|b)\b)[^>]+>/g,'').replace(/<i class="(?!dm|ns|am|tn)[^"]*">/g,'<i>').trim()}
  function qrPlain(h){var t=document.createElement('template');t.innerHTML=String(h||'');return (t.content.textContent||'').replace(/\s+/g,' ').trim()}
  function qrHeb(n){var o='',a=[[400,'ת'],[300,'ש'],[200,'ר'],[100,'ק'],[90,'צ'],[80,'פ'],[70,'ע'],[60,'ס'],[50,'נ'],[40,'מ'],[30,'ל'],[20,'כ'],[10,'י'],[9,'ט'],[8,'ח'],[7,'ז'],[6,'ו'],[5,'ה'],[4,'ד'],[3,'ג'],[2,'ב'],[1,'א']];
    if(n===15)return 'טו';if(n===16)return 'טז';a.forEach(function(x){while(n>=x[0]){o+=x[1];n-=x[0]}});return o}
  function qrData(n){
    var M=perekMap(),mb={};(D.mbt||[]).forEach(function(m){mb[m.id]=m});
    var out={n:n,lab:M.lab[n-1]||{},pre:[],ms:[]},cur=null;
    var okL=function(u){return u.lv&&u.l&&u.lv.length===u.l.length&&!(typeof EDIT!=='undefined'&&EDIT)};
    /* פרומפט 114: uid - היחידה שממנה הפריט; jw - כותרת נושא שבדף מאוחדת עם הד"ה שלפניה (dhJoinable), לאיחוד גם כאן */
    function sub(k,h,daf,u){var t=qrTxt(h).replace(/#[\u05D0-\u05EA\u0591-\u05C7]{1,6}#\s*/g,'');if(!qrPlain(t))return;var it={k:k,h:t,daf:daf};
      if(u){it.uid=u.id;if(k==='nose'&&typeof dhJoinable==='function'){var pv=M.flat[M.pos[u.id]-1];
        try{if(pv&&pv.u.k==='dh'&&dhJoinable(pv.u,u))it.jw=pv.u.id}catch(e){}}}
      (cur?cur.subs:out.pre).push(it)}
    D.pages.forEach(function(p){p.units.forEach(function(u){
      if(M.upk[u.id]!==n)return;
      if(u.k==='m'){var L=okL(u)?u.lv:(u.l||[]);
        var ns=[];L.forEach(function(l){String(l[1]||'').replace(/<i class="ns">([^]*?)<\/i>/g,function(_,x){var t=qrTxt(x);if(qrPlain(t))ns.push(t);return _})});
        var m=mb[u.id];
        if(m||!cur){
          /* פרומפט 114: "מתני'." / "משנה." / "#ב#" בראש המשנה אינם שמה - מדלגים עליהם (ואם השורה כולה כזאת - השורה הבאה) */
          var JUNK=function(w){return /^\/?(מתני'?|מתניתין|משנה)\/?[.:]?$|^#[\u05D0-\u05EA]*#$/.test(w.replace(/[\u0591-\u05C7]/g,''))};
          var first='';for(var li=0;li<L.length&&li<3;li++){var ww=qrPlain(qrTxt(L[li][1])).split(/\s+/).filter(Boolean);
            while(ww.length&&JUNK(ww[0]))ww.shift();if(ww.length){first=ww.join(' ');break}}
          /* עד הפיסוק הראשון שאחרי שלוש מילים לפחות ("ב"ש: בערב כל אדם יטה" - לא נעצר אחרי "ב"ש") */
          var cut=-1,rp=/[.,:;?!]/g,mt;while((mt=rp.exec(first))){if(first.slice(0,mt.index).split(/\s+/).filter(Boolean).length>=3){cut=mt.index;break}}
          var w=(cut>-1?first.slice(0,cut):first).split(/\s+/).filter(Boolean);
          if(w.length>8)w=w.slice(0,6).concat(['וכו\'']);
          var dhw=w.join(' '),bare=function(x){return qrPlain(x).replace(/[\u0591-\u05C7]/g,'').replace(/[^א-ת ]/g,'').trim()};
          /* נושא שזהה לפתיחה כבר כתוב בשורת המשנה */
          ns=ns.filter(function(x){return bare(x)!==bare(dhw)});
          cur={num:m?m.n:(out.ms.length+1),dh:ge(dhw),ns:ns,subs:[],daf:p.daf,id:u.id};out.ms.push(cur)}
        else cur.ns=cur.ns.concat(ns);
        /* כותרת שהיא פסקה בתוך המשנה (p.nose) */
        (u.l||[]).forEach(function(l){if(/(^|\s)(nose|dh)(\s|$)/.test(l[0]||''))sub(/nose/.test(l[0])?'nose':'dh',l[1],p.daf)});
        return}
      if(u.k==='dh'){if(!qrPlain(u.a))return;sub('dh',(typeof avOk==='function'&&avOk(u)&&!(typeof EDIT!=='undefined'&&EDIT))?u.av:u.a,p.daf,u);return}
      if(u.k==='nose'){sub('nose',u.a,p.daf,u);return}
      if(u.k==='u')(u.l||[]).forEach(function(l){if(/(^|\s)(nose|dh)(\s|$)/.test(l[0]||''))sub(/nose/.test(l[0])?'nose':'dh',l[1],p.daf)})})});
    /* ניקוי: נושא שחוזר על עצמו (ns שנמשך בשתי פסקאות) */
    out.ms.forEach(function(m){var seen={};m.ns=m.ns.filter(function(x){var k=qrPlain(x);if(seen[k])return false;seen[k]=1;return true})});
    return qrDedupe(out)}
  /*QRDEDUPE-START*/
  /* פרומפט 114 (6.12.2026): בלי כותרת כפולה ברצף. מיכאל: "פעמים רבות יש פעמיים כותרת מסוימת ברציפות. זה לא לעניין".
     על בסיס מילים (בלי ניקוד, בלי פיסוק, "וכו'" אינה מילה; ר' = רבי). "מוכל" = כל מילות הקצר בארוך, לפי הסדר.
     1. שם המשנה (משנה ד ופתיחתה) נשאר תמיד.
     2. נושא משנה (ns) שמוכל בשם המשנה, או שחוזר כפריט נושא בסוגיות, או שמוכל בפריט שמיד אחריו - יורד.
     3. הפריט הראשון בסוגיות, ד"ה שמוכל בשם המשנה - יורד. שם המשנה פותח אותו ויש בו עוד מילים - נשאר רק ההמשך ("המשך: ...").
     4. שני פריטים עוקבים שאחד מוכל בשני - נשאר אחד: הנושא (תיאור התוכן) על פני הד"ה, אלא אם הנושא קצר משתי מילים;
        בשני פריטים מאותו סוג - הארוך. הנשאר עומד במקום הראשון ועם ציון הדף שלו.
     5. ד"ה וכותרת נושא שבדף מאוחדים לשורה אחת (dhJoinable) - כאן שורה אחת עם מקף, כמו בדף.
     פונקציה טהורה (בלי DOM), נבדקת ב-tools/print/qr_dedupe_test.js */
  function qrDedupe(out){
    var STOP={'וכו':1,'כו':1,'וגו':1,'וכולי':1};
    var dec=function(s){return String(s||'').replace(/<[^>]*>/g,' ').replace(/&nbsp;|\u00a0/g,' ').replace(/&quot;/g,'"').replace(/&#0?39;|&apos;/g,"'").replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&')};
    var raw=function(h){return dec(h).split(/\s+/).filter(Boolean)};
    /* תווית מספור בראש ד"ה ("ד.", "(א)") אינה מילה */
    var LBL=/^\(?[\u05D0-\u05EA]{1,2}[.)]$/;
    var isLbl=function(w){return LBL.test(w.replace(/[\u0591-\u05C7]/g,''))};
    /* מילים של מילה אחת בטקסט: ב"ש - ב ש, ר' - ר */
    var parts=function(w){return w.replace(/[\u0591-\u05C7]/g,'').split(/[^\u05D0-\u05EA]+/).filter(function(x){return x&&!STOP[x]})};
    var tok=function(h){var R=raw(h),o=[];R.forEach(function(w,i){if(i===0&&R.length>1&&isLbl(w))return;o.push.apply(o,parts(w))});return o};
    var eq=function(a,b){if(a===b)return true;var s=a.length<b.length?a:b,l=a.length<b.length?b:a;
      /* ר' = רבי, ב"ש = ב ש, והכל = הכל, התמיד = תמיד */
      return (s.length===1&&l.length>1&&l[0]===s)||(l.length===s.length+1&&(l[0]==='ו'||l[0]==='ה')&&l.slice(1)===s)};
    /* כל מילות s ב-l לפי הסדר */
    /* בהכלה: הקיצור רק בקצר ("ר' יוסי" בתוך "רבי יוסי" - כן; "מקום" בתוך "ר"מ" - לא) */
    var eqIn=function(a,b){return a===b||(a.length===1&&b.length>1&&b[0]===a)||(b==='ר'&&(a==='רבי'||a==='רב'))||(a.length!==1&&b.length!==1&&eq(a,b))};
    var within=function(s,l){if(!s.length||s.length>l.length)return false;var j=0;
      for(var i=0;i<l.length&&j<s.length;i++)if(eqIn(s[j],l[i]))j++;return j===s.length};
    var rel=function(a,b){var A=tok(a),B=tok(b);if(!A.length||!B.length)return 0;if(within(B,A))return 1;if(within(A,B))return 2;return 0};
    /* מספר המילים (לפי רווחים) בפתיחת html שתואמות את המילים H, ברצף מן ההתחלה; 0 - אינן פותחות אותו */
    var prefixLen=function(H,h){var R=raw(h),j=0,i=0;if(R.length>1&&isLbl(R[0]))i=1;
      for(;i<R.length;i++){var P=parts(R[i]);
        for(var q=0;q<P.length;q++){if(j>=H.length||!eq(H[j],P[q]))return 0;j++}
        if(j===H.length)return i+1}
      return 0};
    /* html בלי n המילים הראשונות (התגיות נשמרות) */
    var dropWords=function(h,n){var o='',c=0,inW=false,i=0;
      while(i<h.length){var ch=h[i];
        if(ch==='<'){var e=h.indexOf('>',i);if(e<0)e=h.length-1;o+=h.slice(i,e+1);i=e+1;continue}
        var ent=null;if(ch==='&'){var m=/^&[#a-zA-Z0-9]+;/.exec(h.slice(i));if(m)ent=m[0]}
        var t=ent||ch,sp=/^\s$/.test(t)||ent==='&nbsp;';
        if(c<n){if(sp){if(inW){inW=false;c++}}else inW=true}
        else if(!(sp&&!o.replace(/<[^>]*>/g,'').trim()))o+=t;
        i+=t.length}
      return o};
    var nW=function(h){return tok(h).length};
    /* מי נשאר מזוג מוכל: 1 - הראשון, 2 - השני */
    var keep=function(a,b){
      if(a.k!==b.k){var nose=a.k==='nose'?a:b,other=nose===a?b:a;return (nW(nose.h)>=2?nose:other)===a?1:2}
      return nW(b.h)>nW(a.h)?2:1};
    var pass=function(L){var o=[];
      L.forEach(function(it){var pv=o[o.length-1];
        if(pv&&rel(pv.h,it.h)){var w=keep(pv,it);
          if(w===2){var keepDaf=pv.daf||it.daf;o[o.length-1]=it;if(keepDaf)it.daf=keepDaf;it.dd=(pv.dd||0)+1}else pv.dd=(pv.dd||0)+1;
          return}
        o.push(it)});
      return o};
    var join=function(L){var o=[];
      L.forEach(function(it){var pv=o[o.length-1];
        if(pv&&pv.k==='dh'&&it.k==='nose'&&it.jw&&pv.uid===it.jw&&!pv.jn){pv.h=pv.h+'<span class="qrjs"> - </span><span class="qrjn">'+it.h+'</span>';pv.jn=1;return}
        o.push(it)});
      return o};
    out.pre=join(pass(out.pre));
    out.ms.forEach(function(m){
      var H=tok(m.dh),subs=pass(m.subs);
      /* 3: הפריט הראשון בסוגיות מול שם המשנה (שוב ושוב: אחרי שירד, הבא אחריו הוא הראשון) */
      var cont=function(h){var k=prefixLen(H,h);if(!k)return '';var rest=dropWords(h,k);return tok(rest).length?'<span class="qrcont">המשך: </span>'+rest:''};
      /* ד"ה שכל שם המשנה בתוכו ועוד מילה אחת לכל היותר שאינה המשך ("הרי אלו...", "איתמר מי ש...") - אותו טקסט */
      var same=function(it){var F=tok(it.h);return F.length&&(within(F,H)||(it.k==='dh'&&F.length<=H.length+1&&within(H,F)&&!prefixLen(H,it.h)))};
      while(subs.length&&H.length&&same(subs[0])){subs.shift();m.cut=(m.cut||0)+1}
      /* 2: נושאי המשנה */
      var noses=subs.filter(function(x){return x.k==='nose'}).map(function(x){return tok(x.h).join(' ')});
      var ns=m.ns.filter(function(x){var X=tok(x);return X.length&&!within(X,H)&&noses.indexOf(X.join(' '))<0});
      ns=ns.filter(function(x,i){return !ns.some(function(y,j){if(j===i)return false;var r=rel(y,x);return r===1&&(tok(y).length>tok(x).length||j<i)})});
      if(ns.length&&subs.length&&within(tok(ns[ns.length-1]),tok(subs[0].h)))ns.pop();
      if(ns.length&&H.length){var c0=cont(ns[0]);if(c0)ns[0]=c0}
      if(subs.length&&H.length){var c=cont(subs[0].h);if(c){subs[0].h=c;subs[0].cont=1}}
      m.ns=ns;m.subs=join(subs)});
    return out}
  /*QRDEDUPE-END*/
  /* הפריטים של פרק כרצף בלוקים (HTML), לעימוד בשני טורים */
  function qrBlocks(d){
    var b=[],lastDaf='';
    function item(it){var df=it.daf&&it.daf!==lastDaf?it.daf:'';if(it.daf)lastDaf=it.daf;
      return '<div class="qri qr-'+it.k+'"><span class="qrt">'+it.h+'</span><span class="qrf">'+(df?ge(df):'')+'</span></div>'}
    d.pre.forEach(function(it){b.push(item(it))});
    d.ms.forEach(function(m){lastDaf='';
      /* פרומפט 114 ד1: משנה שלא נשאר תחתיה דבר - שורה אחת, בלי קו תחתון */
      b.push('<div class="qrm'+(!m.ns.length&&!m.subs.length?' qrm1':'')+'"><div class="qrmh"><span class="qrn">משנה '+qrHeb(+m.num||0)+'</span> <span class="qrd">'+m.dh+'</span><span class="qrf">'+ge(m.daf||'')+'</span></div>'+
        (m.ns.length?'<div class="qrns">'+m.ns.join('<span class="qrsep"> · </span>')+'</div>':'')+'</div>');
      lastDaf=m.daf;
      m.subs.forEach(function(it){b.push(item(it))})});
    return b}
  var QR_CSS='.qrp{font-family:Frank,serif}'+
    '.qrp .qrtt{position:absolute;text-align:center;font-family:Vilna,serif;font-weight:900;font-size:15pt;line-height:1.2}'+
    '.qrp .qrtt .qrsub{font-weight:700;font-size:10pt}'+
    '.qrp .qrtt small{display:block;font-weight:700;font-size:10.5pt;color:#333;margin-top:1mm}'+
    '.qrp .qrc{position:absolute;column-count:2;column-gap:7mm;column-fill:auto;column-rule:0.4pt solid #999;direction:rtl}'+
    '.qrm{break-inside:avoid;margin:2.6mm 0 1mm}.qrm:first-child{margin-top:0}'+
    '.qrmh{display:flex;align-items:baseline;gap:1.6mm;font-family:Vilna,serif;font-weight:900;font-size:10.5pt;line-height:1.35;border-bottom:0.5pt solid #000;padding-bottom:0.4mm}'+
    '.qrmh .qrn{white-space:nowrap}.qrmh .qrd{flex:1}'+
    '.qrns{font-family:Frank,serif;font-weight:700;font-size:8.6pt;line-height:1.35;color:#222;margin-top:0.6mm}.qrns .qrsep{color:#888;font-weight:400}'+
    '.qri{display:flex;align-items:baseline;gap:2mm;break-inside:avoid;line-height:1.38}'+
    '.qrc.qrtight .qri{line-height:1.24}.qrc.qrtight .qrmh,.qrc.qrtight .qrns{line-height:1.22}.qrc.qrtight .qrm{margin:1.6mm 0 0.6mm}.qrc.qrtight .qrm:first-child{margin-top:0}.qrc.qrtight .qr-dh{margin-top:0.5mm}'+
    '.qrc.qrtight2 .qri{line-height:1.13}.qrc.qrtight2 .qrmh,.qrc.qrtight2 .qrns{line-height:1.12}.qrc.qrtight2 .qrm{margin:1mm 0 0.4mm}.qrc.qrtight2 .qrm:first-child{margin-top:0}.qrc.qrtight2 .qr-dh{margin-top:0.2mm}'+
    '.qri .qrt{flex:1}.qrf{font-family:Vilna,serif;font-weight:700;font-size:8pt;color:#4d4d4d;white-space:nowrap;min-width:6mm;text-align:left}'+
    '.qr-dh{font-family:Vilna,serif;font-weight:700;font-size:9.2pt;margin-top:0.9mm}'+
    '.qr-nose{font-family:Frank,serif;font-weight:700;font-size:8.8pt;padding-right:3.5mm}'+
    '.qrm1 .qrmh{border-bottom:0}.qrcont{font-family:Frank,serif;font-weight:400;font-size:.85em;color:#555}.qrjs{font-weight:400}.qrjn{font-family:Frank,serif;font-size:.95em}'+
    '.qrp i.ns,.qrp i.am,.qrp i.tn,.qrp i.dm{font-style:normal}.qrp i{font-style:normal}'+
    '.qrw{font-family:Frank,serif;direction:rtl;max-width:46em;margin:0 auto;padding:16px}'+
    '.qrw .qrc{column-count:2;column-gap:2em;column-rule:1px solid #ccc}.qrw h2{font-family:Vilna,serif;text-align:center;margin:1.4em 0 .6em}'+
    '@media (max-width:640px){.qrw .qrc{column-count:1}}';
  window.qrData=qrData;window.qrBlocks=qrBlocks;
  /* מספר הפרק (1...) של מפתח פרק מן החלון ("פרק שלישי|כירה"), או "#3". מפתח התווית: הפרק שהמשנה הראשונה שלו
     בעמוד הראשון שנושא את התווית; ובלי משנה שם - הפרק של רוב היחידות בעמודים שנושאים אותה */
  /* פרומפט 86: הערכה מיידית של מספר העמודים, בלי עימוד - אורך הטקסט שבטווח (ותוס', אם נבחרו) חלקי מה שנכנס בעמוד A4.
     המקדמים נמדדו על פרקים מכמה מסכתות (tools/print/p86_bench.py). הערכה בלבד: לחלון ההדפסה ולפס ההתקדמות */
  var EST_CH=5200,EST_TCH=9000;
  function unitLen(u){var t=String(u.a||'');(u.l||[]).forEach(function(l){if(l&&l[1])t+=l[1]});
    return t.replace(/<[^>]*>/g,'').replace(/&[a-z#0-9]+;/g,' ').replace(/[֑-ׇ]/g,'').length}
  function prnEst(a,b,rpn,tos){
    if(a<0||b<a)return 0;var M=perekMap(),ch=0,tc=0;
    for(var q=a;q<=b;q++)(D.pages[q].units||[]).forEach(function(u){if(rpn&&M.upk[u.id]!==rpn)return;ch+=unitLen(u)});
    if(tos){var inR={};for(var i=a;i<=b;i++)inR[D.pages[i].daf]=1;
      tosItems().forEach(function(it){if(rpn?+it.perek===rpn:inR[it.daf])tc+=String(it.sum||'').length+String(it.dh||'').length})}
    window.__prnEstRaw={ch:ch,tc:tc};   /* לכיול האומדן (tools/print/p86_bench.py) */
    return Math.max(1,Math.round(ch/EST_CH+tc/EST_TCH))}
  function perekNum(pk){
    var M=perekMap(),mm=/^#(\d+)$/.exec(pk||'');if(mm)return +mm[1]<=M.np?+mm[1]:0;
    var q0=-1,cnt={};
    D.pages.forEach(function(p,q){if(perekKey(p)!==pk)return;if(q0<0)q0=q;p.units.forEach(function(u){var n=M.upk[u.id];cnt[n]=(cnt[n]||0)+1})});
    if(q0<0)return 0;
    var best=0;Object.keys(M.m1).forEach(function(n){if(M.flat[M.m1[n]].q===q0&&(!best||+n<best))best=+n});
    if(best)return best;
    Object.keys(cnt).forEach(function(n){if(!best||cnt[n]>cnt[best])best=+n});
    return best}
  /* טקסט היחידה כפי שבית החרושת ראה אותו (extract_context.py: בלי תגיות, ישויות מפוענחות), מנורמל כמו norm_idx */
  var DEC=null;
  function plainH(h){h=String(h||'').replace(/<[^>]+>/g,'');if(h.indexOf('&')<0)return h;
    if(!DEC)DEC=document.createElement('textarea');DEC.innerHTML=h;return DEC.value}
  function normAdd(s,t){for(var i=0;i<t.length;i++){var c=t[i];
      if(NIKD.test(c))continue;
      if(LET.test(c))s+=c;else if(SEP.test(c)){if(s.length&&s[s.length-1]!==' ')s+=' '}}
    if(s.length&&s[s.length-1]!==' ')s+=' ';
    return s}
  var PNORM={};
  function unitsNorm(list){   /* list: יחידות. מחזיר {s, rg:[{id,a,b}]} */
    var s='',rg=[];
    list.forEach(function(u){var a=s.length;(u.l||[]).forEach(function(x){s=normAdd(s,plainH(x&&x[1]))});rg.push({id:u.id,a:a,b:s.length})});
    return {s:s,rg:rg}}
  function pageNorm(q){return PNORM[q]||(PNORM[q]=unitsNorm(D.pages[q].units))}
  function occsOf(s,ctx){var out=[],k=-1,from=0;
    while(true){k=s.indexOf(ctx,from);if(k<0)return out;
      if((k===0||s[k-1]===' ')&&(k+ctx.length>=s.length||s[k+ctx.length]===' '))out.push(k);from=k+1}}
  /* המופע ה-occ של ctx בתוך N: לאיזו יחידה הוא שייך, ומה מספרו בתוך היחידה עצמה */
  function hitUnit(N,ctx,occ){
    var oc=occsOf(N.s,ctx);if(occ>oc.length)return null;
    var st=oc[occ-1],en=st+ctx.length-1,g=null;
    for(var i=0;i<N.rg.length;i++)if(en>=N.rg[i].a&&en<N.rg[i].b){g=N.rg[i];break}
    if(!g)return null;
    var k=0;oc.forEach(function(o){if(o>=g.a&&o<=st)k++});
    return {uid:g.id,k:Math.max(1,k)}}
  var NOTXT={'perek-range':1,'perek-start':1,'perek-num':1,'perek-name':1,'hadran':1,'hatz':1,'nose':1,'dh':1};
  /* היחידה שבה יבוא סימן התוספות. בדיוק כמו בית החרושת והאתר: טקסט העוגן (t) ומספר המופע (occ) בעמוד הראשון
     שתוויתו דף התוספות. אבל העוגן תקף רק אם היחידה שמצא שייכת לפרק של התוספות; אחרת (ובכל עוגן שלא נמצא)
     מחפשים רק בעמודי הפרק שלה: מילות הדיבור המתחיל, ואם אינן - סוף שורת הגמרא הקרובה. לעולם לא בפרק אחר.
     מחזיר {uid, ctx, k, how:'t'|'dh'|'line', why} או {uid:null, why} */
  /* פרומפט 77 (22.11.2026): העוגן המדויק לא נמצא (הנוסח השתנה בסכם או בעורך: "שלא קיבלה" נעשה "לא קיבלה")
     - חיפוש מקורב מילה מול מילה: בלי אותיות שימוש ש/ו/ד/ה/ב/ל/כ/מ בתחילת מילה, בלי ו/י באמצע, סופיות כרגילות;
     העוגן כולו, ואם לא - בלי המילה הראשונה או האחרונה (לפחות שתי מילים). רק התאמה יחידה. מחזיר את הקטע
     כפי שהוא כתוב בעמוד, כך שהעוגן שנמצא תקף גם באתר וגם בהדפסה (מנוע אחד). אותו כלל: tools/tosafot/anchor_check.py */
  var FZFIN={'ך':'כ','ם':'מ','ן':'נ','ף':'פ','ץ':'צ'};
  function fzWord(w){w=w.replace(/[ךםןףץ]/g,function(c){return FZFIN[c]});
    var k=0;while(k<2&&w.length>3&&/^[שודהבלכמ]/.test(w)){w=w.slice(1);k++}
    if(w.length>3)w=w[0]+w.slice(1,-1).replace(/[וי]/g,'')+w[w.length-1];
    return w}
  function fzCtx(s,ctx){
    var ws=[],re=/[^ ]+/g,m;while((m=re.exec(s)))ws.push({w:fzWord(m[0]),a:m.index,e:m.index+m[0].length});
    var cw=ctx.split(' ').filter(Boolean).map(fzWord),tries=[cw];
    if(cw.length>=3){tries.push(cw.slice(1));tries.push(cw.slice(0,-1))}
    for(var t=0;t<tries.length;t++){var q=tries[t],hits=[];if(q.length<2)continue;
      for(var i=0;i+q.length<=ws.length;i++){var ok=true;for(var j=0;j<q.length;j++)if(ws[i+j].w!==q[j]){ok=false;break}if(ok)hits.push(i)}
      if(hits.length===1)return s.slice(ws[hits[0]].a,ws[hits[0]+q.length-1].e)}
    return null}
  function tosResolve(it){
    if(it._rs)return it._rs;
    var M=perekMap(),pk=+it.perek||0,lab=it.page||it.daf,q0=pageIdxOf(lab),ctx=normCtx(it.t||''),why='';
    if(q0>-1&&ctx&&(it.occ||1)===1&&!occsOf(pageNorm(q0).s,ctx).length){var fz=fzCtx(pageNorm(q0).s,ctx);if(fz)ctx=fz}
    if(q0>-1&&ctx){var h=hitUnit(pageNorm(q0),ctx,it.occ||1);
      if(!h)why='טקסט העוגן לא נמצא בדף';
      else if(pk&&M.upk[h.uid]!==pk)why='העוגן שנקבע ("'+(it.t||'')+'") נמצא בפרק אחר';
      else if(M.flat[M.pos[h.uid]].u.k==='perek-range')why='העוגן בשורת טווח הדפים, שאינה מודפסת';
      else return (it._rs={uid:h.uid,ctx:ctx,k:h.k,how:'t'})}
    else why=q0<0?'דף התוספות אינו בנתונים':'אין טקסט עוגן';
    /* פרומפט 91 (24.11.2026): ציון דף חסר, כפול או במקום לא נכון בספר (שבת: 118 עמודים חסרים) - טקסט העוגן יושב
       בעמוד אחר מזה שתוויתו דף התוספות. מחפשים (1) בכל העמודים שתוויתם דף התוספות יחד (תווית כפולה), ואם לא -
       (2) בעמודים שתוויתם עמוד אחד לפני או אחרי, רק מופע ראשון ורק התאמה יחידה, ורק ביחידות הפרק שלה.
       כך הסימן נשאר במקומו גם לפני תיקון ציוני הדף וגם אחריו (tools/daf_check.py) */
    if(ctx){var nb=tosNear(it,lab,ctx,pk,M);if(nb)return (it._rs=nb)}
    /* היחידות של הפרק שלה: בעמודים שתוויתם דף התוספות; ואם אין בהם יחידה מן הפרק שלה (התוספות האחרונה של פרק
       על דף שהעמוד שלו פותח את הפרק הבא) - העמוד הקרוב לפניו שיש בו מן הפרק שלה, ואם אין - אחריו */
    var C=[],dir=0;
    function own(q){return D.pages[q].units.filter(function(u){return (!pk||M.upk[u.id]===pk)&&u.k!=='perek-range'})}
    if(q0>-1){
      D.pages.forEach(function(p,q){if(p.daf===lab)C=C.concat(own(q))});
      if(!C.length)for(var q=q0-1;q>=0&&!C.length;q--){C=own(q);dir=-1}
      if(!C.length)for(var q2=q0+1;q2<D.pages.length&&!C.length;q2++){C=own(q2);dir=1}}
    if(!C.length)return (it._rs={uid:null,why:why+'; אין בנתונים טקסט מן הפרק שלה ליד הדף'});
    var N=unitsNorm(C);
    /* מילות הדיבור המתחיל (הרצף הארוך ביותר, שתי מילים לפחות) */
    var ws=normCtx(it.dh||'').split(' ').filter(Boolean);
    for(var len=ws.length;len>=2;len--)for(var i=0;i+len<=ws.length;i++){
      var c=ws.slice(i,i+len).join(' ');if(c.replace(/ /g,'').length<5)continue;
      var h2=hitUnit(N,c,1);if(h2)return (it._rs={uid:h2.uid,ctx:c,k:h2.k,how:'dh',why:why})}
    /* סוף שורת הגמרא הקרובה בפרק שלה */
    var txt=C.filter(function(u){return !NOTXT[u.k]&&(u.l||[]).length}),tgt=null;
    if(!txt.length)txt=C;
    if(dir<0)tgt=txt[txt.length-1];
    else if(dir>0)tgt=txt[0];
    else{var best=null,fst=null;txt.forEach(function(u){var ln=lineOf(u.ref);if(!ln)return;if(!fst)fst=u;if(ln<=(it.line||0))best=u});
      tgt=best||fst||txt[txt.length-1]}
    return (it._rs={uid:tgt.id,ctx:'',k:0,how:'line',why:why})}
  function dkOf(d){var V={'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10,'כ':20,'ל':30,'מ':40,'נ':50,'ס':60,'ע':70,'פ':80,'צ':90,'ק':100,'ר':200,'ש':300,'ת':400};
    d=String(d||'').trim();var m=/^([א-ת]+)\s*([.:])$/.exec(d);if(!m)return null;var n=0;
    for(var i=0;i<m[1].length;i++)n+=V[m[1][i]]||0;return n?n*2+(m[2]===':'?1:0):null}
  function tosNear(it,lab,ctx,pk,M){
    function own(q){return D.pages[q].units.filter(function(u){return (!pk||M.upk[u.id]===pk)&&u.k!=='perek-range'})}
    function tryIn(units,c,occ){if(!units.length)return null;var N=unitsNorm(units),h=hitUnit(N,c,occ);
      if(!h){if(occ!==1||occsOf(N.s,c).length)return null;var f=fzCtx(N.s,c);if(!f)return null;h=hitUnit(N,f,1);if(!h)return null;c=f}
      return {uid:h.uid,ctx:c,k:h.k}}
    var same=[];D.pages.forEach(function(p,q){if(p.daf===lab)same=same.concat(own(q))});
    var r=tryIn(same,ctx,it.occ||1);if(r){r.how='t2';return r}
    if((it.occ||1)!==1)return null;
    var k0=dkOf(lab);if(k0===null)return null;
    var hits=[];
    D.pages.forEach(function(p,q){var k=dkOf(p.daf);if(k===null||p.daf===lab||Math.abs(k-k0)!==1)return;
      var u=own(q);if(!u.length)return;var N=unitsNorm(u),oc=occsOf(N.s,ctx);
      if(oc.length){oc.forEach(function(){hits.push([u,ctx])})}
      else{var f=fzCtx(N.s,ctx);if(f)hits.push([u,f])}});
    if(hits.length!==1)return null;
    r=tryIn(hits[0][0],hits[0][1],1);if(r){r.how='nb';return r}
    return null}
  function tosReset(){PMAP=null;PNORM={};tosItems().forEach(function(it){delete it._rs})}
  /* גם תצוגת האתר (tosafot_ui.js) מצמידה לפי אותו שיוך: מקור אחד לכלל */
  window.lkTos={resolve:tosResolve,perekMap:perekMap,reset:tosReset};

  /* זיהוי מילה בודדת בשורה האחרונה: כמו lastLineIsLone של האתר, אך לפי מרכז האות ולא קצה עליון
     (קטע בגופן קטן באמצע שורה נתן הפרש של קצה עליון ואותה שורה זוהתה בטעות כשורה נפרדת) */
  function loneStrict(p,t2){
    var w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),nodes=[],nd;
    /* 9.12.2026: גם צומת של רווח בלבד נכנס. במשנה המנוקדת כל מילה עטופה לבדה (span.nks) והרווחים צמתים נפרדים; בלעדיהם
       המילים התחברו ל"מילה" אחת ארוכה, וזוהתה מילה בודדת שאינה (פסחים סה.) - או שלא זוהתה מילה בודדת אמיתית */
    /* ומספרי ההפניה (sup) אינם מילים: "המובחר. 18 19" נספרו כשלוש מילים ודווחה מילה בודדת שאינה (42 בפסחים) */
    while((nd=w.nextNode()))if(!(nd.parentElement&&nd.parentElement.closest('sup')))nodes.push(nd);
    if(!nodes.some(function(x){return x.nodeValue.trim()}))return false;
    var full=nodes.map(function(x){return x.nodeValue}).join(''),m=[],re=/\S+/g,mm;
    /* 9.12.2026: סימן בלי אות (מקף, נקודתיים, סוגר) אינו מילה: "- חייב." בשורה לבדה היא מילה בודדת (עד כאן נספרה כשתיים) */
    while((mm=re.exec(full)))if(/[א-תA-Za-z0-9]/.test(mm[0]))m.push(mm.index+mm[0].search(/[א-תA-Za-z0-9]/));
    if(m.length<3)return false;
    var r=document.createRange();
    function cy(i){var off=m[i];
      for(var k=0;k<nodes.length;k++){var L=nodes[k].nodeValue.length;
        if(off<L){r.setStart(nodes[k],off);r.setEnd(nodes[k],Math.min(off+1,L));
          var b=r.getBoundingClientRect();return b.height?(b.top+b.bottom)/2:null}
        off-=L}
      return null}
    var a=cy(m.length-1),b=cy(m.length-2);
    /* t2 (9.12.2026): שתי מילים קצרות לבדן בשורה האחרונה (כמו "דברי רבי"), ברוחב של פחות מרבע השורה */
    if(t2){if(m.length<4||a===null||b===null||Math.abs(a-b)>6)return false;var c=cy(m.length-3);if(c===null||Math.abs(b-c)<=6)return false;
      var off=m[m.length-2];for(var k2=0;k2<nodes.length;k2++){var L2=nodes[k2].nodeValue.length;if(off<L2){r.setStart(nodes[k2],off);break}off-=L2}
      var ln=nodes[nodes.length-1];r.setEnd(ln,ln.nodeValue.length);
      return r.getBoundingClientRect().width<0.25*p.getBoundingClientRect().width}
    return a!==null&&b!==null&&Math.abs(a-b)>6}

  /* רווח קשיח בין שתי המילים האחרונות של הפסקה: השורה האחרונה תכיל שתי מילים לפחות */
  function glueLastWords(el){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),ns=[],n;
    while((n=w.nextNode()))ns.push(n);
    var seenWord=false;
    for(var i=ns.length-1;i>=0;i--){
      var v=ns[i].nodeValue;
      for(var k=v.length-1;k>=0;k--){
        var c=v[k];
        if(/\s/.test(c)){
          if(c===' '){seenWord=true;continue}
          if(seenWord){ns[i].nodeValue=v.slice(0,k)+'\u00A0'+v.slice(k+1);return true}
        }else if(c!=='\u2060')seenWord=true}}
    return false}

  /* תיקוני תצוגה להדפסה בלבד (14.10.2026), על ה-HTML של היחידה: טקסט המקור אינו משתנה, רק עטיפה ורווחים:
     יב. "(ב.- יג.)" בראש הפרק - רווח עקבי "(ב. - יג.)".
     יג. סימן ספירה "[ד]" בסוף כותרת - קטן ואפור-קל (cnt), לא בגודל הכותרת.
     יד. "° " בתחילת פסקה - מוצא מן השדה אל המסילה (data-bul), בגודל ובמשקל של אותיות הרשימה. */
  function prnFix(kind,h){
    if(kind==='perek-range')h=h.replace(/\(\s*([א-ת]{1,3}[.:])\s*[-–‐]\s*([א-ת]{1,3}[.:])\s*\)/g,'($1 - $2)');
    if(kind==='nose'||kind==='dh'||kind==='perek-start')h=h.replace(/(\s|&nbsp;)\[([א-ת]{1,3})\](\s*)(?=<\/div>)/g,'$1<span class="cnt">[$2]</span>$3');
    if(h.indexOf('°')>-1)h=h.replace(/(<p class="[^"]*")>(\s|&nbsp;)*°(\s|&nbsp;)*/g,'$1 data-bul="1">');
    /* פרומפט 84 א (22.11.2026): שורת המשך מוזחת. בפסקת גוף שגולשת לשורה שנייה ואילך, שורות ההמשך מוזחות מימין ב-1.25 רוחב
       אות של הטקסט הרץ, והשורה הראשונה במקומה (הזחה תלויה, p.hg ב-CSS שלמטה). רק ביחידת גוף: לא בכותרות, לא במסילה ולא בתיבת
       המשנה (שם - להשאיר כמו שהיא). פסקה שכבר מוזחת (p.in, פיסקת תשובה) - נשארת בהזחה שלה. QS hang=0 - בלי (לבדיקה) */
    if(kind==='u'&&HANG){var k0=h.indexOf('<div class="main"');
      if(k0>-1)h=h.slice(0,k0)+h.slice(k0).replace(/<p class="([^"]*)"/g,function(x,c){return /(^|\s)(in|nose|dh|hr|hg)(\s|$)/.test(c)?x:'<p class="'+(c?c+' ':'')+'hg"'})}
    return h}
  var HANG=QS.get('hang')!=='0';
  /* פרומפט 52 (17.11.2026): מצב דפוס מהיר. דף המנהל מבקש מן המסגרת את ה-HTML של יחידה אחת אחרי עריכה, באותה פונקציה
     שהעימוד משתמש בה (unitHTML + prnFix), כדי לשבץ אותה במקומה בטור בלי עימוד מחדש. רק במסגרת של מצב הדפוס (pm=1);
     אינו משנה דבר בהדפסה */
  if(QS.get('pm')==='1')window.__pmEng={
    data:function(){return D},
    row:function(u,pi){var pg=D.pages[pi],first=false;
      if(pg){for(var k=0;k<pg.units.length;k++){var x=pg.units[k];if(x.k==='perek-range'||((x.k==='nose'||x.k==='dh')&&emptyHead(x)))continue;first=x===u;break}}
      var h=unitHTML(u,first?pg.daf:null,first?pi:null);
      /* פרומפט 102 ג: ד"ה משנה ואחריו משנה - ראש תיבת המשנה, גם בשורה שנבנית מחדש אחרי עריכה */
      if(pg&&typeof dhmJoinable==='function'){var ix=pg.units.indexOf(u);
        if(dhmJoinable(u,pg.units[ix+1]))h=dhmHead(h,pg.units[ix+1]);
        if(ix>0&&dhmJoinable(pg.units[ix-1],u))h=dhmBody(h)}
      return prnFix(u.k,h)},
    /* 17.11.2026: אותו "ליטוש" שהעימוד המלא נותן לכל פסקה, על שורה אחת שנבנתה מחדש אחרי עריכה: הצרה עד 2.5%,
       מילה בודדת בשורה אחרונה (דחיסה עדינה או רווח קשיח) וכותרת של שתי שורות. בלעדיו שורה שנכנסה בעימוד המלא
       בזכות ההצרה נשברה מחדש אחרי כל עריכה (שורה נוספת, חפיפה עם השורה שמתחתיה). glue=false: בלי רווח קשיח
       (בזמן הקלדה, כדי לא לגעת בטקסט שתחת הסמן) */
    fit:function(row,glue){var C=window.__pmFitCtx;if(!C||!row||!row.isConnected)return 0;var n=0,a=fitOn(C);
      /* 17.11.2026: יישור הדעה השנייה (U+2064) נמדד לפני הליטוש, כמו בעימוד המלא (ltFit) */
      try{if(typeof window.alFit==='function')window.alFit(row)}catch(e){}
      try{[].slice.call(row.querySelectorAll(':scope > .main > p')).forEach(function(p){fitP(p,C,glue)&&n++});
        [].slice.call(row.querySelectorAll(':scope.nose > .main,:scope.dh > .main')).forEach(function(h){h.style.wordSpacing='';h.style.letterSpacing='';if(headSqueeze(h))n++})}
      finally{if(a)C.sq.remove()}
      return n},
    fitP:function(p,glue){var C=window.__pmFitCtx;if(!C)return false;var a=fitOn(C);try{try{if(typeof window.alFit==='function')window.alFit(p)}catch(e){}return fitP(p,C,glue)}finally{if(a)C.sq.remove()}}};
  /* סרגל המדידה של העימוד מוסר בסופו: לליטוש של שורה אחת הוא מוחזר לרגע */
  function fitOn(C){if(C.sq.isConnected)return false;document.body.appendChild(C.sq);return true}
  function fitP(p,C,glue){
    p.style.wordSpacing='';p.style.letterSpacing='';delete p.dataset.sq25;delete p.dataset.sq;delete p.dataset.og;
    ogSet(p,null);
    if(p.textContent.trim().length<12)return false;
    if(squeeze25(p,C.GM,C.GP,C.W))return true;
    if(!loneStrict(p))return false;
    if(glue===false){
      C.GM.className=p.parentElement.className;C.GP.className=p.className;C.GP.style.wordSpacing='';C.GP.style.letterSpacing='';C.GP.innerHTML=p.innerHTML;
      var h0=C.GP.offsetHeight;
      for(var s2=0;s2<STEPS.length;s2++){C.GP.style.wordSpacing=STEPS[s2][0]?STEPS[s2][0]+'em':'';C.GP.style.letterSpacing=STEPS[s2][1]?STEPS[s2][1]+'em':'';
        if(C.GP.offsetHeight<h0){p.style.wordSpacing=C.GP.style.wordSpacing;p.style.letterSpacing=C.GP.style.letterSpacing;p.dataset.sq='1';return true}}
      return false}
    return loneFix(p,C.GM,C.GP)}

  /* ---------- מנוע ההדפסה ---------- */
  /* פרומפט 41: מידע השורות של פסקה - מספר השורות, רוחב השורה האחרונה, והיכן היא מתחילה (היסט בטקסט הנקי).
     השורות מזוהות לפי מרכז האותיות (כמו loneStrict), כדי שקטע בגופן קטן לא ייחשב שורה נפרדת */
  function lineInfo(p){
    var w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),nodes=[],nd;
    while((nd=w.nextNode()))nodes.push(nd);
    var full=nodes.map(function(x){return x.nodeValue}).join('');
    if(!full.trim())return null;
    var r=document.createRange();
    function at(off){for(var k=0;k<nodes.length;k++){var L=nodes[k].nodeValue.length;if(off<L)return [nodes[k],off];off-=L}return null}
    function cy(off){var a=at(off);if(!a)return null;var pe=a[0].parentElement;if(pe&&pe.closest&&pe.closest('sup.tm,.tmg'))return null;r.setStart(a[0],a[1]);r.setEnd(a[0],Math.min(a[1]+1,a[0].nodeValue.length));
      var b=r.getBoundingClientRect();return b.height?(b.top+b.bottom)/2:null}
    /* הבחירה בכל הפסקה: פסי השורות */
    /* רק צומתי טקסט, ובלי ההפניות לתוספות (sup.tm מורם אל מעל השורה ונספר בטעות כשורה נוספת) */
    var rs=[];nodes.forEach(function(t){if(!t.nodeValue.trim())return;var e=t.parentElement;if(e&&e.closest&&e.closest('sup.tm,.tmg'))return;
      r.selectNodeContents(t);[].slice.call(r.getClientRects()).forEach(function(x){if(x.width>0.5&&x.height>0.5)rs.push(x)})});
    if(!rs.length)return null;
    var lh=parseFloat(getComputedStyle(p).lineHeight)||rs[0].height,bands=[];
    rs.forEach(function(x){var c=(x.top+x.bottom)/2,hit=null;for(var i=0;i<bands.length;i++)if(Math.abs(bands[i].c-c)<lh*0.45){hit=bands[i];break}
      if(hit){hit.l=Math.min(hit.l,x.left);hit.r=Math.max(hit.r,x.right)}else bands.push({c:c,l:x.left,r:x.right})});
    bands.sort(function(a,b){return a.c-b.c});
    var last=bands[bands.length-1],n=bands.length;
    /* תחילת השורה האחרונה: חיפוש בינארי על היסט התו, לפי מרכז האות (תווים בלי גובה מדולגים) */
    var lo=0,hi=full.length-1;
    while(lo<hi){var mid=(lo+hi)>>1,m2=mid,y=null;while(m2<=hi&&(y=cy(m2))===null)m2++;
      if(y===null){hi=mid;break}
      if(Math.abs(y-last.c)<lh*0.45)hi=mid;else lo=m2+1}
    while(lo>0&&/\S/.test(full[lo-1]))lo--;   /* תחילת המילה */
    return {n:n,lastW:last.r-last.l,start:lo,text:full,lh:lh,bw:bands.map(function(b){return +(b.r-b.l).toFixed(1)})}}
  /* כלי 1 (פרומפט 41): הצרה עד 2.5% מרוחב השורה - word-spacing שלילי קודם, ואחריו letter-spacing. אינו נוגע בטקסט.
     אם 2.5% אינם מחזירים את השורה האחרונה - לא מצרים כלל */
  var SQ25=0.025;
  /* פרומפט 56 א8 (17.11.2026, מיכאל): "סגנון פסוק - הבסיס שלו גם צריך להיות 0.2, ורק כשאין מקום מצמצמים אותו".
     פסקה עם פסוק נמדדת פעמיים: בלי ריווח בפסוק (כמו עד היום) ועם הריווח המלא. אם הריווח הוסיף שורה - הריווח בפסוקים שלה
     יורד במדרגות עד שמספר השורות חוזר להיות כבלעדיו. הריווח לעולם אינו שובר שורה ואינו מבטל איחוי. ההצרה (כלי 1) באה אחריו */
  function psSpace(f){
    var full=PROF&&PROF.psLetterSpacingPt;if(!full)return null;
    var ps=[].slice.call(f.querySelectorAll('.main p .ps'));if(!ps.length)return null;
    var paras=[],seen=new Set();ps.forEach(function(s){var p=s.closest('p');if(p&&!seen.has(p)){seen.add(p);paras.push(p)}});
    var setP=function(p,v){[].forEach.call(p.querySelectorAll('.ps'),function(s){s.style.letterSpacing=v?v+'pt':''})};
    /* המצב הסופי של השורה (אחרי ההצרה והטיפול ביתומה) נמדד פעם אחת, ואחר כך כל הפסוקים מקבלים את הריווח המלא יחד */
    var h0=paras.map(function(p){return p.offsetHeight}),l0=paras.map(function(p){return p.textContent.trim().length>=12&&loneStrict(p)});
    paras.forEach(function(p){setP(p,full)});
    var h1=paras.map(function(p){return p.offsetHeight});
    var st={full:0,reduced:0,to:{}};
    var ok=function(i){var p=paras[i];return p.offsetHeight<=h0[i]+0.5&&(l0[i]||!(p.textContent.trim().length>=12&&loneStrict(p)))};
    /* 24.11.2026, מהירות: אותה החלטה בדיוק, אבל בשלבים משותפים - בכל שלב כל הפסקאות שעוד לא נכנסו מקבלות את הריווח הבא יחד,
       ונמדדות יחד (פריסה אחת לשלב, במקום פריסה לכל פסקה בכל שלב). כל פסקה נשברת לשורות בעצמה, ולכן התוצאה זהה */
    var bad=[];paras.forEach(function(p,i){if(h1[i]<=h0[i]+0.5&&ok(i))st.full++;else bad.push(i)});
    var V={};
    for(var x=Math.round(full*100)-5;x>0&&bad.length;x-=5){
      bad.forEach(function(i){setP(paras[i],x/100)});
      var still=[];bad.forEach(function(i){if(ok(i))V[i]=x/100;else still.push(i)});bad=still}
    bad.forEach(function(i){setP(paras[i],0);V[i]=0});
    Object.keys(V).forEach(function(i){var v=V[i];st.reduced++;st.to[v]=(st.to[v]||0)+1});
    return st}
  /* 17.11.2026 (מיכאל): הרווח הקבוע לפני הדעה השנייה (span.og של lgLook, 1.3em) הוא חלק ממנגנון האיחוי: אם בלעדיו
     (או בחציו) הפסקה נכנסת בשורה אחת פחות - הוא מצטמצם או נמחק, כי "הנראות של כלל הקטע חשובה לא פחות". קודם הצרה
     רגילה עם הרווח המלא; אחר כך חצי רווח, ואחר כך בלי רווח (רק הרווח הרגיל), כל אחד עם הצרה עד 2.5%. סגנון בלבד:
     הטקסט והנתונים אינם משתנים. מסומן data-og="half" / "0" */
  var OGW=['0.55em','0','0'];
  /* פרומפט 84 ב: המעוין שבתוך השורה (span.dm, במקום הרווח הגדול) משתתף באותו מנגנון: בחצי - הרווח שאחריו מצטמצם, ובאפס - נשאר רק
     המעוין עם רווח דק. שולי הצד השמאלי (סוף השורה בעברית). רק אם גם זה אינו מספיק כדי שהשורה תישאר כפי שאוחתה (כלל קבוע: שורה
     שאוחתה נשארת מאוחה תמיד) - המעוין אינו מצויר בשורה הזאת ונשאר הרווח הרגיל בלבד, כמו הרווח הגדול שנמחק שם עד כאן. נספר
     (R.dmHidden) ונרשם בלוח התקלות לעיון */
  var DMW=['-0.12em','-0.2em','hide'];
  function ogSet(root,k){[].forEach.call(root.querySelectorAll('.og'),function(x){x.style.width=k==null?'':OGW[k]});
    [].forEach.call(root.querySelectorAll('.bkx.dm'),function(x){if(k!=null&&DMW[k]==='hide'){x.style.display='none';x.style.marginLeft=''}else{x.style.display='';x.style.marginLeft=k==null?'':DMW[k]}})}
  /* 17.11.2026, מהירות: בעימוד המלא ההחלה על הפסקאות נדחית לסוף הסבב (SQDEFER), כדי שכל מדידה לא תכריח פריסה מחדש
     של כל הפרק אחרי שהפסקה הקודמת שונתה. התוצאה זהה: כל פסקה נמדדת בסרגל שלה (GP), בלי תלות באחרות */
  var SQDEFER=null,R0={};
  function sqApply(p,r){var f=function(){p.style.wordSpacing=r.ws;p.style.letterSpacing=r.ls;if(r.sq)p.dataset.sq25=r.sq;
      if(r.og!=null){p.dataset.og=r.og===2?'0d':(r.og?'0':'half');ogSet(p,r.og);if(r.og===2&&p.querySelector('.bkx.dm')){R0.dmHidden=(R0.dmHidden||0)+1}}};
    if(SQDEFER)SQDEFER.push(f);else f();return true}
  function squeeze25(p,GM,GP,W){
    var og=p.querySelectorAll('.og,.bkx.dm');
    if(p.dataset.og){ogSet(p,null);delete p.dataset.og}
    if(!og.length)return sqCore(p,GM,GP,W,null,null);
    if(sqCore(p,GM,GP,W,null,null))return true;
    GM.className=p.parentElement.className;GP.className=p.className;GP.style.wordSpacing='';GP.style.letterSpacing='';GP.innerHTML=p.innerHTML;
    var h0=GP.offsetHeight;
    var hasDm=!!p.querySelector('.bkx.dm');
    for(var k=0;k<OGW.length;k++){if(k===2&&!hasDm)break;if(sqCore(p,GM,GP,W,h0,k))return true}
    return false}
  /* h00: גובה הבסיס (עם הרווח המלא) כשבודקים צמצום של הרווח; אז גם בלי הצרה כלל (f=0) נחשב הצלחה. ogk: רוחב הרווח (OGW) בסרגל */
  function sqCore(p,GM,GP,W,h00,ogk){
    /* פסקה של שורה אחת (רוב הפסקאות) אינה צריכה הצרה: הגובה מספיק כדי לדעת, בלי lineInfo */
    if(h00==null){var lhq=parseFloat(getComputedStyle(p).lineHeight)||0;if(lhq&&p.offsetHeight<lhq*1.6)return false}
    var inf=lineInfo(p);if(!inf||(h00==null&&inf.n<2))return false;
    /* הסינון המהיר רחב בכוונה: השורה הקודמת אינה מלאה עד הקצה, ולכן מה שחסר קטן מרוחב השורה האחרונה. הבדיקה האמיתית בסרגל */
    var cap=SQ25*W;if(h00==null&&inf.lastW/(inf.n-1)>8*cap)return false;
    GM.className=p.parentElement.className;GP.className=p.className;GP.style.wordSpacing='';GP.style.letterSpacing='';GP.innerHTML=p.innerHTML;
    if(ogk!=null)ogSet(GP,ogk);
    var h0=h00!=null?h00:GP.offsetHeight,fs=parseFloat(getComputedStyle(GP).fontSize)||16;
    if(h00!=null&&GP.offsetHeight<h0-1)return sqApply(p,{ws:'',ls:'',og:ogk});
    var t=inf.text,sp=(t.match(/ /g)||[]).length/inf.n,ch=t.replace(/[\s\u0591-\u05C7\u2060]/g,'').length/inf.n;
    if(sp<1)sp=1;if(ch<1)ch=1;
    var WSMAX=0.14*fs;   /* רוב ההצרה ברווחים, עד גבול שהמילים לא ייצמדו */
    for(var f=0.25;f<=1.0001;f+=0.25){
      var R=cap*f,ws=Math.min(R/sp,WSMAX),ls=Math.max(0,(R-ws*sp)/ch);
      GP.style.wordSpacing=(-ws).toFixed(3)+'px';GP.style.letterSpacing=ls?(-ls).toFixed(3)+'px':'';
      if(GP.offsetHeight<h0-1)return sqApply(p,{ws:GP.style.wordSpacing,ls:GP.style.letterSpacing,sq:String(Math.round(f*25)/10),og:ogk})}
    return false}
  /* לבודק ההצעות של "שורה שהתארכה" (tools/overflow/overflow_gen.py): אותה מדידה ואותה הצרה כמו בהדפסה */
  /* אותו טיפול במילה בודדת בשורה אחרונה כמו בלולאת העימוד (דחיסה עדינה, ואם אינה מספיקה - רווח קשיח), לבודק ההצעות */
  function loneFix(p,GM,GP){
    if(p.dataset.sq25||p.textContent.trim().length<12||!loneStrict(p))return false;
    GM.className=p.parentElement.className;GP.className=p.className;GP.style.wordSpacing='';GP.style.letterSpacing='';GP.innerHTML=p.innerHTML;
    if(!loneStrict(GP))return false;
    var h0=GP.offsetHeight;
    for(var s2=0;s2<STEPS.length;s2++){
      GP.style.wordSpacing=STEPS[s2][0]?STEPS[s2][0]+'em':'';GP.style.letterSpacing=STEPS[s2][1]?STEPS[s2][1]+'em':'';
      if(GP.offsetHeight<h0){p.style.wordSpacing=GP.style.wordSpacing;p.style.letterSpacing=GP.style.letterSpacing;return true}}
    GP.style.wordSpacing='';GP.style.letterSpacing='';GP.innerHTML=p.innerHTML;
    var gn=0,gok=false;
    while(gn<3&&glueLastWords(GP)){gn++;if(!loneStrict(GP)&&GP.offsetHeight<=h0){gok=true;break}}
    if(gok){for(var g2=0;g2<gn;g2++)glueLastWords(p);return true}
    return false}
  /* פרומפט 48 (תיקון 4): מספר השורות של כותרת (נושא, ד"ה), והצרה עד 2.5% לכותרת של שתי שורות.
     משותף ללולאת ההדפסה ולבודק ההצעות של "שורה שהתארכה" לכותרות - אותה מדידה בדיוק */
  function headNL(e){var rg=document.createRange();rg.selectNodeContents(e);var ts=[];
    [].forEach.call(rg.getClientRects(),function(r){if(r.width<1||r.height<2)return;var c=r.top+r.height/2;if(!ts.some(function(t){return Math.abs(t-c)<r.height*0.45}))ts.push(c)});return ts.length}
  function headSqueeze(h){var n0=headNL(h);if(n0!==2)return false;
    var fs=parseFloat(getComputedStyle(h).fontSize)||16,W=h.getBoundingClientRect().width,t=h.textContent,sp=Math.max(1,(t.match(/ /g)||[]).length),ch=Math.max(1,t.replace(/[\s\u0591-\u05C7\u2060]/g,'').length);
    for(var q=0.25;q<=1.0001;q+=0.25){var Rr=SQ25*W*q,ws=Math.min(Rr/sp,0.14*fs),ls=Math.max(0,(Rr-ws*sp)/ch);
      h.style.wordSpacing=(-ws).toFixed(3)+'px';h.style.letterSpacing=ls?(-ls).toFixed(3)+'px':'';
      if(headNL(h)<2){h.dataset.sq25=String(Math.round(q*25)/10);return true}}
    h.style.wordSpacing='';h.style.letterSpacing='';return false}
  window.__PRNX={lineInfo:lineInfo,squeeze25:squeeze25,loneFix:loneFix,headNL:headNL,headSqueeze:headSqueeze};
  /* פרומפט 101: פרופיל ההדפסה. במצב דפוס דף המנהל כבר מביא אותו ברגע הלחיצה (שתי בקשות ברצף ב-B5, כשליש שנייה),
     והמסגרת לוקחת את הטקסט משם; אחרת - כמו קודם */
  function prnProfText(name){var u='print-profiles/'+name+'.json';return fetch(u,{cache:'no-store'}).then(function(r){if(!r.ok)throw new Error(u+' '+r.status);return r.text()})}
  window.__prnProfPrefetch=function(param){
    try{var nm=String(param||'a4lg').replace(/v[0-9a-z]+$/,'')||'a4lg';if(/^k9/.test(nm))nm='booklet-9x13';
      nm=({a4:'a4-large',a4lg:'a4-large',b5:'b5-large',b5lg:'b5-large',a4ref:'archive/a4'})[nm]||nm;
      var C=window.__prnProfC={t:Date.now()},one=function(n){return C[n]||(C[n]=prnProfText(n))};
      /* הפרופיל שהוא "הקטנה" של אחר (B5 מ-A4): השני מתבקש במקביל לפי מה שנראה בפעם הקודמת */
      var fk='lg-prn-from-'+nm,f0=null;try{f0=localStorage.getItem(fk)}catch(e){}if(f0)one(f0);
      one(nm).then(function(t){var j=JSON.parse(t);try{if(j.from)localStorage.setItem(fk,j.from);else localStorage.removeItem(fk)}catch(e){}if(j.from)one(j.from)}).catch(function(){})}catch(e){}};
  async function prnProfGet(name){
    if(QS.get('pm')==='1'){try{var C=window.parent&&window.parent!==window&&window.parent.__prnProfC;
      if(C&&C[name]&&Date.now()-C.t<60000){var t=await C[name];return JSON.parse(t)}}catch(e){}}
    return JSON.parse(await prnProfText(name))}
  async function runPrint(){
    var R={warn:[],pages:[],notes:0,placed:0,moved:[],issues:[],holes:[],t:{},tm:{}};R0=R;var T0=performance.now();function TM(k){R.t[k]=Math.round(performance.now()-T0)}
    /* פרומפט 86: תתי-שלבים של המדידה (מצטבר על כל הנתחים, מילישניות), למדידת לפני/אחרי. אינו משנה דבר בעימוד */
    R.t0=Math.round(T0);var TA0=0;function TA(k){var n=performance.now();if(k)R.tm[k]=Math.round(((R.tm[k]||0)+(n-TA0))*10)/10;TA0=n}
    var HEAD0=[].slice.call(document.querySelectorAll('style'));   /* פרומפט 49: מה שהעימוד הזה מוסיף לדף מסומן, כדי שעימוד חוזר יסיר אותו */
    window.__PRN={state:'running',report:R};
    /* פרומפט 41, בדיקה בלבד: render_pdf.py --ovapply מחיל על עותק הנתונים בזיכרון את ההצעה הראשונה של כל שורה גולשת,
       כדי למדוד כמה עמודים יוצאים. הוורד והאתר אינם משתנים */
    if(window.__OVAPPLY){var OA=window.__OVAPPLY,nOA=0;D.pages.forEach(function(pg){pg.units.forEach(function(u){var m=OA[u.id];if(!m||!u.l)return;
      Object.keys(m).map(Number).sort(function(a,b){return b-a}).forEach(function(li){var l=u.l[li-1];if(!l)return;
        var rep=m[li].map(function(h,i){return [i?'b0 a0':l[0],h]});u.l.splice.apply(u.l,[li-1,1].concat(rep));nOA++})})});R.ovApplied=nOA}
    /* פרומפט 49 (16.11.2026): מצב דפוס. הדף רץ במסגרת פנימית בתוך דף המנהל (pm=1), והנתונים הם הנתונים שבדף המנהל
       כפי שהם עכשיו - כולל עריכה שטרם פורסמה. המנוע, הפרופיל והמדידה זהים להדפסה, ולכן מה שרואים הוא מה שיודפס */
    if(QS.get('pm')==='1'){try{var PMS=window.parent!==window&&window.parent.__pmSnapshot&&window.parent.__pmSnapshot();
      if(PMS&&PMS.length===D.pages.length){for(var pmi=0;pmi<PMS.length;pmi++)D.pages[pmi].units=PMS[pmi];R.pmData=1}
      else if(PMS)W('מצב דפוס: מבנה הנתונים בדף המנהל שונה ממבנה הדף. מוצג הנוסח שפורסם')}catch(e){W('מצב דפוס: '+e)}}
    tosReset();   /* מפת הפרקים נבנית מחדש מן הנתונים כפי שהם עכשיו (אחרי העריכות החיות) */
    /* פרומפט 115: סריקת החתימות של כל הפרקים (התור בענן), בלי עימוד */
    function W(m){R.warn.push(m);try{console.warn('[print] '+m)}catch(e){}}
    /* 7.11.2026: לשם הפרופיל עשויה להיצמד גרסת העריכות (a4v...), ראה prnGo. הקובץ הוא שם הפרופיל בלעדיה */
    /* פרומפט 41: שירות ההפקה מקבל שם פרופיל של עד 8 תווים, אותיות קטנות וספרות. "A4 מוגדל" עובר בשם הקצר a4lg */
    /* פרומפט 55 (17.11.2026): ברירת המחדל בכל נתיבי ההדפסה היא המוגדל. a4 (רגיל) רק כשמבקשים אותו במפורש */
    /* פרומפט 56 (17.11.2026, מיכאל): גודל אחד - המוגדל הוא היחיד. a4/b5 הישנים (a4.json, b5.json) עברו לארכיון, וכל בקשה
       בשמם מקבלת את המוגדל. a4ref = הפרופיל הישן מן הארכיון, למדידה בלבד ("שורה שהתארכה" משווה אליו את השורה שכיוון הכותב) */
    var PNAME=((QS.get('profile')||'a4lg').replace(/v[0-9a-z]+$/,'')||'a4lg');
    /* פרומפט 103 (29.11.2026): חוברת כיס 9x13. שירות ההפקה מקבל שם פרופיל של עד 8 תווים, ולכן k9 = booklet-9x13,
       ו-k9p<N> = אותה חוברת כשמספור העמודים מתחיל אחרי N עמודים (מסכת שלמה: כל פרק לבדו, ואיחוד לקובץ אחד).
       pg0=N בכתובת עושה אותו דבר בהדפסה בדפדפן */
    var PG0=Math.max(0,parseInt(QS.get('pg0')||'0',10)||0);
    /* k9...t (או lp=10.1 בכתובת): פרק שזנבו קצר - מרווח השורות של הפרק הזה בלבד מצומצם ל-10.1 נק' (ה1). חלון ההדפסה מנסה זאת
       לכל פרק ובוחר בו רק כשהוא חוסך עמוד שלם. בחוברת בלבד */
    var K9=/^k9(?:p(\d{1,5}))?(t)?$/.exec(PNAME),K9T=0;if(K9){if(K9[1])PG0=+K9[1];if(K9[2])K9T=1;PNAME='booklet-9x13'}
    PNAME=({a4:'a4-large',a4lg:'a4-large',b5:'b5-large',b5lg:'b5-large',a4ref:'archive/a4'})[PNAME]||PNAME;
    var prof=await prnProfGet(PNAME);PROF=prof;
    /* 9.12.2026 (פסחים): מבנה הפרקים ושם הפרק בהדפסה בלבד - הנתונים עצמם אינם משתנים. ?pkname=0 - בלי.
       (א) שורות מבנה שגויות בספר אינן מודפסות, ונרשמות באזהרה כדי שיתוקנו בספר: שורת פתיחה של פרק שמספרו קטן מן הפרק שלפניה
           (פסחים: "פרק ראשון - אור לי"ד" לפני פרק עשירי), ההדרן שהבנייה יצרה בשבילה (syn), שורת טווח דפים שחוזרת על הטווח
           הקודם, ושורת perek-num (פסחים: "סה:- כג:").
       (ב) "+" בשם הפרק הוא קוד של גופן העיטור בוורד - בהדפסה יצא ריבוע; מוסר.
       (ג) כששורת הפתיחה נושאת שם שאינו של הפרק (פסחים: פרק רביעי "תמיד נשחט", פרק חמישי "סה:"), קובע השם שבשורת "הדרן עלך"
           שסוגרת אותו פרק לפי סדר השורות (לא לפי תווית העמוד: עמוד שבו מתחיל פרק מתויג כולו בפרק החדש). שמות שווים, או שאחד
           תחילתו של השני ("מי שהיה" / "מי שהיה טמא") - נשאר השם של שורת הפתיחה */
    if(QS.get('pkname')!=='0'&&D&&D.pages){try{
      var pkClean=function(t){var x=document.createElement('textarea');x.innerHTML=String(t||'').replace(/<[^>]+>/g,'');return x.value.replace(/\+/g,'').replace(/\s+/g,' ').trim()};
      var pkNorm=function(t){return pkClean(t).replace(/[֑-ׇ"'׳״.,:\s]/g,'').replace(/^ו/,'')};
      var ORDW={'ראשון':1,'שני':2,'שלישי':3,'רביעי':4,'חמישי':5,'שישי':6,'ששי':6,'שביעי':7,'שמיני':8,'תשיעי':9,'עשירי':10},ORDU={'אחד':1,'שנים':2,'שלשה':3,'שלושה':3,'ארבעה':4,'חמשה':5,'חמישה':5,'ששה':6,'שישה':6,'שבעה':7,'שמונה':8,'תשעה':9};
      var pkOrd=function(t){var m=/^פרק\s+([א-ת]+)(\s+עשר)?/.exec(pkClean(t));if(!m)return 0;return m[2]?10+(ORDU[m[1]]||0):(ORDW[m[1]]||0)};
      var seq=[];D.pages.forEach(function(p){(p.units||[]).forEach(function(u){seq.push([p,u])})});
      var drop={},lastOrd=0,lastRange=null;R.pkStruct=[];
      seq.forEach(function(e,i){var u=e[1];
        if(u.k==='perek-num'){drop[u.id]='perek-num';return}
        if(u.k==='perek-range'){var rt=pkNorm(u.a);if(lastRange!==null&&rt===lastRange)drop[u.id]='טווח כפול';lastRange=rt;return}
        if(u.k==='perek-start'){var o=pkOrd(u.a);if(!o)return;
          if(lastOrd&&o<lastOrd){drop[u.id]='פתיחה בסדר הפוך';
            for(var k2=i+1;k2<Math.min(seq.length,i+4);k2++){var v=seq[k2][1];if(v.k==='hadran'&&v.syn)drop[v.id]='הדרן שנוצר לפתיחה השגויה';if(v.k==='perek-start')break}}
          else lastOrd=o}});
      D.pages.forEach(function(p){if(!p.units)return;var n0=p.units.length;
        p.units=p.units.filter(function(u){if(!drop[u.id])return true;R.pkStruct.push({daf:p.daf||'',unit:u.id,k:u.k,text:pkClean(u.a).slice(0,40),why:drop[u.id]});return false})});
      /* (ד) פתיחת פרק שיושבת רחוק מן ההדרן (פסחים: "הדרן עלך אלו עוברין" בנ., ושורת "פרק רביעי" רק בנג. - ושלושה דפים של פרק
           רביעי בלי פתיחה, תחת הכותרת "פרק שלישי"). מה שבא אחרי "הדרן עלך" שייך לפרק הבא (כך גם perekMap), ולכן שורת הפתיחה
           מוזזת בהדפסה אל מיד אחרי ההדרן (ואחרי שורות הטווח שאחריו), והעמודים שבינתיים מתויגים בפרק החדש */
      (function(){var sq=[];D.pages.forEach(function(p,q){(p.units||[]).forEach(function(u,k){sq.push({p:p,q:q,u:u})})});
        var HDRS={'perek-range':1,'perek-num':1,'perek-name':1};
        for(var i=0;i<sq.length;i++){if(sq[i].u.k!=='hadran'||sq[i].u.syn)continue;
          var j=i+1,cnt=0;while(j<sq.length&&sq[j].u.k!=='perek-start'&&sq[j].u.k!=='hadran'){if(!HDRS[sq[j].u.k])cnt++;j++}
          if(j>=sq.length||sq[j].u.k!=='perek-start'||cnt<3)continue;
          var ins=i+1;while(ins<j&&HDRS[sq[ins].u.k])ins++;
          var st=sq[j],tp=sq[ins].p,lb=pkClean(st.u.a).split(' - ')[0].trim();
          st.p.units.splice(st.p.units.indexOf(st.u),1);
          var at=sq[ins].p===tp?tp.units.indexOf(sq[ins].u):tp.units.length;tp.units.splice(at,0,st.u);
          for(var q=sq[i].q;q<st.q;q++){var pg=D.pages[q];if(lb&&D.chap&&D.chap[lb]){pg.perek=lb;pg.perekName=st.p.perekName}}
          R.pkStruct.push({daf:sq[i].p.daf||'',unit:st.u.id,k:'perek-start',text:pkClean(st.u.a).slice(0,40),why:'פתיחת הפרק הוזזה אל אחרי ההדרן (היתה בדף '+(st.p.daf||'?')+', '+cnt+' יחידות אחריו)'});
          sq=[];D.pages.forEach(function(p,q){(p.units||[]).forEach(function(u,k){sq.push({p:p,q:q,u:u})})});i=-1}})();
      if(R.pkStruct.length&&typeof tosReset==='function')tosReset();
      if(R.pkStruct.length)W('שורות מבנה שגויות בספר שאינן מודפסות (לתיקון בספר): '+R.pkStruct.map(function(x){return (x.daf||'?')+' "'+x.text+'" ('+x.why+')'}).join('; '));
      var hadN={},cur='';
      D.pages.forEach(function(p){if(!cur&&p.perek)cur=p.perek;(p.units||[]).forEach(function(u){
        if(u.k==='perek-start'){var lb=pkClean(u.a).split(' - ')[0].trim();if(D.chap&&D.chap[lb])cur=lb;return}
        if(u.k!=='hadran'||u.syn||!cur)return;
        var h=pkClean(u.a).replace(/^הדרן\s+עלך\s+/,'').replace(/\s+וסליקא\b.*$/,'').replace(/[.:]+$/,'').trim();if(h)hadN[cur]=h})});
      var pkFix={};R.pkName=[];
      Object.keys(D.chap||{}).forEach(function(k){var c=D.chap[k],f0=c.full||'',f=pkClean(f0),h=hadN[k]||'',nf=pkNorm(f),nh=pkNorm(h);
        var use=f;if(h&&nh&&nf!==nh&&nf.indexOf(nh)!==0&&nh.indexOf(nf)!==0)use=h;
        if(use!==f0){pkFix[k]=use;c.full=use;R.pkName.push({perek:k,was:f0,now:use})}});
      D.pages.forEach(function(p){if(p.perek&&p.perekName!=null){var n=pkFix[p.perek]!=null?pkFix[p.perek]:pkClean(p.perekName);if(n!==p.perekName)p.perekName=n}})}catch(e){W('שם הפרק: '+e.message)}}
    /* פרומפט 115: סריקת החתימות של כל הפרקים (התור בענן), בלי עימוד. 10.12.2026: אחרי תיקון מבנה הפרקים (pkname), כמו בחלון
       ההדפסה - אחרת החתימה בסריקה שונה מזו שבקובץ, והתור מעמד את אותו קובץ שוב ושוב */
    if(QS.get('prnsigs')==='1'){var SGS=await prnSigScan();R.sigs=SGS;window.__PRN={state:SGS&&!SGS.error?'done':'error',error:SGS&&SGS.error,sigs:SGS,report:R};prnProgHide();return}
    /* פרומפט 103: בחוברת הכיס - בלי תוס' ובלי עמודי שיננא, גם בלי פרמטר */
    var BOOK=prof.id==='booklet-9x13',NOQR=QS.get('noqr')==='1'||BOOK;R.pg0=PG0;if(BOOK)R.booklet=1;
    if(BOOK){var LP=K9T?10.1:+(QS.get('lp')||0);if(LP>=10.1&&LP<prof.body.linePt){prof.body.linePt=LP;R.tight=LP}}
    /* פרומפט 48 (16.11.2026 20:45, הכרעת בעל הפרויקט): B5 לעולם אינו מעומד מחדש. פרופיל B5 הוא רק "הקטנה" של פרופיל A4
       (שדה from): העימוד כולו נעשה בפרופיל ה-A4, ושבירת השורות זהה לו בדיוק. בסוף כל עמוד מוקטן כגוש אחד לדף B5 (ראה applyShrink) */
    var SHRINK=null;
    if(prof.from){SHRINK=prof.shrink;SHRINK.name=PNAME;SHRINK.from=prof.from;prof=await prnProfGet(prof.from);PROF=prof;R.shrink={name:PNAME,from:SHRINK.from,scale:SHRINK.scale}}
    /* 16.11.2026: גודל העמוד מן הפרופיל (B5 ועוד). עד כאן היה קבוע A4 בעיצוב, וכותרת רצה וחיתוך העמוד נשענו עליו */
    if(prof.page&&(prof.page.w!==210||prof.page.h!==297)){var stPg=document.createElement('style');stPg.textContent='@page{size:'+prof.page.w+'mm '+prof.page.h+'mm;margin:0}.pg{width:'+prof.page.w+'mm!important;height:'+prof.page.h+'mm!important}';document.head.appendChild(stPg)}
    (function(){var P=prof,n=P.notes,h=P.header,ft=P.footer;
      var c=document.createElement('style');
      c.textContent=
        '#flow,#flow .row,#prnsq,#prnsq .row{--measure:'+P.measure+'mm;--rail:'+P.rail+'mm}'+
        '#flow,#prnsq{width:'+(P.rail+P.measure)+'mm;font-size:calc('+P.measure+'mm / '+P.body.fsFromMeasure+');line-height:'+P.body.linePt+'pt;--lhpx:'+P.body.linePt+'pt;--fs:calc('+P.measure+'mm / '+P.body.fsFromMeasure+')}'+
        '#flow .row,#prnsq .row,.ptx .row{grid-template-columns:'+P.rail+'mm '+P.measure+'mm}'+
        /* ד (14.10.2026): ציון הדף (ב. / ב:) קרוב יותר לטקסט: מוזז בעד dafPullMm שמאלה, ורק במה שפנוי בינו לבין כותרת הצד של אותה שורה */
        '#flow .row .dafmark,.ptx .row .dafmark{position:relative;right:var(--dafpull,0px)}'+
        '#flow .rail.hw.dup .dafmark,.ptx .rail.hw.dup .dafmark{transform:translateY(-1.3em)}'+
        '.pcol .ptx.flow{position:relative;display:block;width:100%;min-height:0;overflow:hidden;padding:0;margin:0;columns:auto;column-count:1;column-width:auto;column-gap:0;column-rule:0;'+
          'background:none;direction:rtl;--measure:'+P.measure+'mm;--rail:'+P.rail+'mm;--gut:0;--lhpx:'+P.body.linePt+'pt;--fs:calc('+P.measure+'mm / '+P.body.fsFromMeasure+');'+
          'font-size:calc('+P.measure+'mm / '+P.body.fsFromMeasure+');line-height:'+P.body.linePt+'pt}'+
        '#flow .row.pcont .main{font-size:'+P.continuationPt+'pt}'+
        /* ב (14.10.2026): אוויר קבוע (כחצי שורה, mishnaGapPt) אחרי סוף משנה ולפני תיבת המשנה; המחלקה gapm נקבעת לפי סדר היחידות, לא לפי אח בעץ */
        /* פרומפט 104 ב: כל רווח קבוע - חצי שורה בדיוק, כדי שהשורות בשני הטורים יישבו על אותה רשת (מרווח השורה נקבע בפרומפט 102,
           ו-7.1 נק' כבר אינו חצי ממנו). mishnaGapPt בפרופיל גובר רק כשמוגדר mishnaGapFixed */
        '#flow .row.gapm>.main,.ptx .row.gapm>.main{margin-top:'+(P.mishnaGapFixed?(P.mishnaGapPt||5.5):P.body.linePt*0.5)+'pt}'+
        /* ג (14.10.2026): גובה שורה מוגדר במפורש לתיבת המשנה ולד"ה/נושא, זהה במסך ובהדפסה. עד כאן קוד האתר נתן להם במסך
           1.2 מגודל הגוף (16.9px) ובהדפסה את רשת הגוף (18.9px): המדידה נעשתה במסך והקובץ הודפס בהדפסה, ותיבת המשנה
           (7 שורות) גדלה בשורה וחצי מעל מה שנמדד ודרסה את השורה שאחריה */
        '#flow .main.mishna,#flow .main.dh,#flow .main.nose,.pcol .ptx.flow .main.mishna,.pcol .ptx.flow .main.dh,.pcol .ptx.flow .main.nose{line-height:var(--lhpx)}'+
        /* פרומפט 104: רשת שורות אחידה. מילה בגופן גדול יותר מן הגוף (פסוק, אמוראים, ציון) הגדילה את תיבת השורה בפיקסל (19.95 במקום
           18.95), ונוצר "רווח" של 0.75 נק' בין שורות שאין ביניהן שום הפרדה. האלמנטים שבתוך השורה אינם קובעים את גובהה: רק הפסקה */
        '#flow .main p :is(span,b,i,em,strong,a,font,small,big,u,s,q,bdi,bdo):not(.mk),#prnsq .main p :is(span,b,i,em,strong,a,font,small,big,u,s,q,bdi,bdo):not(.mk),.pcol .ptx.flow .main p :is(span,b,i,em,strong,a,font,small,big,u,s,q,bdi,bdo):not(.mk),'+
        '#flow .main.dh :is(span,b,i,em,strong,a,font,small,big):not(.mk),#flow .main.nose :is(span,b,i,em,strong,a,font,small,big):not(.mk),#prnsq .main.dh :is(span,b,i,em,strong,a,font,small,big):not(.mk),#prnsq .main.nose :is(span,b,i,em,strong,a,font,small,big):not(.mk),.pcol .ptx.flow .main.dh :is(span,b,i,em,strong,a,font,small,big):not(.mk),.pcol .ptx.flow .main.nose :is(span,b,i,em,strong,a,font,small,big):not(.mk){line-height:0}'+
        '.phd{font-family:'+h.family+',serif;font-weight:'+h.weight+';font-size:'+h.pt+'pt}'+
        '.pfn{width:'+P.measure+'mm;font-family:'+n.family+',serif;font-weight:'+n.weight+';font-size:'+n.pt+'pt;line-height:'+n.linePt+'pt;letter-spacing:'+n.letterSpacingPt+'pt;column-count:'+n.cols+';column-gap:'+n.colGapMm+'mm}'+
        '#prnmeas{width:'+P.measure+'mm}'+
        '.pfn .fdh{font-family:'+(n.dhFamily||n.family)+',serif;font-weight:'+n.dhWeight+(n.dhPt?';font-size:'+n.dhPt+'pt':'')+';letter-spacing:'+(n.dhLetterSpacingPt!=null?n.dhLetterSpacingPt:0)+'pt}'+
        /* ח4: קו מפריד דק מעל בלוק ההערות; ט"ו: מחרוזת ארוכה נשברת ואינה חורגת מעמודת ההערות */
        '.pfn{border-top:.35pt solid #000;padding-top:.5mm;overflow-wrap:anywhere}'+
        '.cnt{font-size:.62em;font-weight:400;letter-spacing:0}'+
        '.pcut{position:absolute;left:0;right:0;bottom:11.5mm;text-align:center;font-family:Vilna,serif;font-size:'+ft.pt+'pt}'+
        '.main p[data-bul]{position:relative}.main p[data-bul]::before{content:"\\00b0";position:absolute;right:-1.15em;top:0;font-family:Vilna,serif;font-weight:900;font-size:.95em}'+
        /* סימן ההפנייה אינו תופס רוחב ואינו נוגע בגובה השורה: תיבה ברוחב אפס, מורמת אל הרווח שבין השורות (השורות חושבו במדויק) */
        /* ב10 (5.11.2026): גופני וילנא צפופים - ריווח אחיד (vilnaLetterSpacingPt, 0.2) בכל השכבות שבהן הם משמשים.
           פרומפט 22 (8.11.2026): גוף הערות התוספות בפרנקריהל, ללא ריווח; הריווח חל רק על הד"ה (dhLetterSpacingPt) */
        '.phd,.pnum,.psite,.pcut,#flow .row.pcont .main,.cv2,.cv3,.toct,.tocm,.tocr{letter-spacing:'+(P.vilnaLetterSpacingPt!=null?P.vilnaLetterSpacingPt:0.2)+'pt}'+
        /* א (6.11.2026, הכרעת בעל הפרויקט): ההפנייה אינה תופסת דבר מן השורה. תיבה ברוחב אפס ובגובה אפס במקום שאחרי המילה;
           הספרות גולשות ממנה ימינה (כיוון שמאל-לימין), כלומר אל מעל סוף המילה שלפניה, צמודות לראש האותיות.
           צירוף של כמה הפניות הוא תיבה אחת ברוחב אפס, וההפניות שבתוכו זו לצד זו - לעולם אינן עולות זו על זו */
        'span.tmg{display:inline-block;position:relative;width:0;height:0;overflow:visible;direction:ltr;unicode-bidi:isolate;white-space:nowrap;line-height:0;vertical-align:baseline;margin:0;padding:0}'+
        'sup.tm{display:inline-block;position:relative;width:0;height:0;overflow:visible;direction:ltr;unicode-bidi:isolate;white-space:nowrap;font-family:'+(n.markFamily||n.family)+',serif;font-weight:'+n.markWeight+';font-size:'+n.markScale+'em;line-height:0;vertical-align:baseline;top:-'+n.markRise+'em;letter-spacing:0;margin:0;padding:0;color:#7a7a7a}'+
        'span.tmg sup.tm{display:inline;width:auto;margin:0}span.tmg sup.tm+sup.tm{margin-left:.12em}'+
        'span.tmg sup.tm.tmh{font-size:0!important;margin:0!important;letter-spacing:0}'+
        /* פרומפט 60 ה: ברשימה ממוספרת (row.enl) ההפניות תופסות את מקומן אחרי המילה, זו אחר זו באותו קו - לא ערימה ברוחב אפס שמרחפת מעל טקסט אחר */
        /* פרומפט 72 (סעיף ט של 67): בוטל - גם ברשימה ההפניה ברוחב אפס ומעל השורה (הכלל של 6.11.2026). ההפניה שתפסה 9px
           דחקה את "הריגה" לשורה נפרדת (תענית ז.). שתי הפניות צמודות כבר נערמות זו לצד זו בצירוף span.tmg */
        '.pg sup.tm,.pg sup.tm *{color:#7a7a7a!important}sup.tm a{text-decoration:none}'+
        '.pfn .fnum{font-size:'+n.numberScale+'em;line-height:0;position:relative;top:-'+n.numberRise+'em;vertical-align:baseline;margin-left:.18em;font-weight:'+n.numberWeight+';text-decoration:none}'+
        '.pfn .fnn{margin:'+n.betweenMm+'mm 0 0}.pfn .fnn:first-child{margin-top:0}'+
        '.pg .pfn .fnm{font-size:'+n.nameScale+'em;color:'+n.nameColor+'!important;font-weight:'+n.weight+'}'+
        /* פרומפט 16: סימן ההמשך של הערה מפוצלת - קטן ואפור */
        '.pfn .fcn,.pg .pfn .fcn{font-size:'+n.nameScale+'em;color:'+n.nameColor+'!important;font-weight:'+n.weight+'}'+
        '.pfn .fnp{font-size:'+(n.pt-n.parenLessPt)+'pt}'+
        '.pg a.tml{position:absolute;display:block;text-decoration:none;color:transparent!important}'+
        '.pg a.fnl,.pg a.dml{text-decoration:none;color:inherit}'+
        /* עטיפת הקישור של ציון הדף אינה אלמנט גריד: בלעדי זה ציון הדף נהיה inline ואיבד את מקומו ואת ההגבהה (dup) */
        '.pg a.dml{display:contents}'+
        '.pnum{font-family:Vilna,serif;font-weight:400;font-size:'+ft.pt+'pt}'+
        '.psite{bottom:'+(ft.siteFromBottomMm!=null?ft.siteFromBottomMm:6)+'mm;font-family:Vilna,serif;font-size:'+ft.sitePt+'pt}'+
        '.psite .qr{width:'+ft.qrMm+'mm;height:'+ft.qrMm+'mm}';
      document.head.appendChild(c)})();
    /* פרומפט 41 (15.11.2026): keepAbsoluteFrom - פרופיל שהגוף בו מוגדל (A4 מוגדל) משאיר את משנה, ד"ה משנה, נושא, חציצה,
       הסבר ואמוראים בגודלם המוחלט של a4. הגודל היחסי שלהם (--k-*, .hs, .am, .hatz) מוכפל ב-keepAbsoluteFrom חלקי גוף הפרופיל */
    (function(){var P=prof;if(!P.keepAbsoluteFrom)return;
      var bodyPt=P.measure/P.body.fsFromMeasure*72/25.4,K=P.keepAbsoluteFrom/bodyPt;if(Math.abs(K-1)<1e-4)return;
      var cs=getComputedStyle(document.documentElement),v=function(n,d){var x=parseFloat(cs.getPropertyValue(n));return isFinite(x)?x:d};
      var c=document.createElement('style');
      c.textContent='html.prn{--k-nose:'+(v('--k-nose',1.2222)*K).toFixed(5)+';--k-dh:'+(v('--k-dh',1.1211)*K).toFixed(5)+';--k-mishna:'+(v('--k-mishna',1.1211)*K).toFixed(5)+'}'+
        'html.prn .main.hatz{font-size:'+(1.1*K).toFixed(5)+'em}'+
        'html.prn .main:not(.mishna) .hs{font-size:'+(0.82*K).toFixed(5)+'em}'+
        /* פרומפט 56 א4: אמוראים גדל במספר אחד (amPlusPt) מעל גודלו המוחלט של a4 הישן. השאר נשארים בדיוק בגודלם */
        'html.prn .main:not(.mishna) .am{font-size:'+((0.77*P.keepAbsoluteFrom+(P.amPlusPt||0))/bodyPt).toFixed(5)+'em}';
      document.head.appendChild(c);R.keepAbs=+K.toFixed(4)})();
    TM('profile');
    var withTos=QS.get('tos')==='1'&&tosItems().length>0&&!BOOK;
    var duplex=QS.get('duplex')==='1';
    var N=prof.notes, PG=prof.page, MG=prof.margins;
    function P_MEAS_PX(){return prof.measure*MM}
    var A_mm=PG.h-MG.top-MG.bottom;                       /* גובה הנטו של טור */
    var A=A_mm*MM;
    /* ---- טווח ---- */
    var fi=0,ti=D.pages.length-1;
    var PKS=null;
    if(QS.get('all')!=='1'){
      var from=QS.get('from'),to=QS.get('to')||from;
      if(from){fi=pageIdxOf(from);if(fi<0)throw new Error('דף לא נמצא: '+from)}
      if(to){ti=pageIdxOf(to);if(ti<0)throw new Error('דף לא נמצא: '+to)}
      /* 23.12.2026 ("להורדה", דף אחד): fd=1 - הדף כולו, גם כשמתחלף בו פרק. עמוד שמשותף לשני פרקים מופיע פעמיים, והסוף הוא המופע האחרון */
      if(QS.get('fd')==='1'&&to)D.pages.forEach(function(p,i){if(p.daf===to&&i>ti)ti=i});
      /* 5.11.2026: הדפסת פרק - רק עמודי הפרק עצמו. דף שבו מתחלף הפרק מופיע פעמיים, ו-pageIdxOf מחזיר את הראשון
         (שאריות הפרק הקודם). כך הפרק נפתח בראש העמוד בטור הימני */
      var PK=QS.get('pk'),PKI=false;
      /* שירות ה-PDF אינו מעביר את pk: טווח של כמה דפים שכולו בפרק אחד - הפרק נגזר מדף הסוף, והטווח רק נחתך (לא מורחב) */
      if(!PK&&from&&to&&from!==to&&ti>fi){var kT=perekKey(D.pages[ti]),one=true;
        for(var q0=fi+1;q0<=ti;q0++)if(perekKey(D.pages[q0])!==kT){one=false;break}
        if(one){PK=kT;PKI=true}}
      if(PK){var a=-1,b=-1;for(var q=0;q<D.pages.length;q++)if(perekKey(D.pages[q])===PK){if(a<0)a=q;b=q}
        var fi0=fi,ti0=ti;
        /* פרומפט 31: הגבול נקבע במפת הפרקים (perekMap: המשנה הראשונה ושורת ההדרן), ולא בהתאמה שבירה בין כותרות
           פתיחת פרק לתיוג העמודים. PKS.n = מספר הפרק המודפס; כל יחידה שאינה ממנו אינה מודפסת. */
        var M0=perekMap(),nP=perekNum(PK);
        if(nP){
          var s0=M0.flat[M0.starts[nP-1]],s1=M0.starts[nP]!==undefined?M0.flat[M0.starts[nP]]:null;
          PKS={n:nP,p0:s0.q,k0:s0.k,p1:s1?s1.q:D.pages.length,k1:s1?s1.k:0};
          var e0=PKS.k1===0?PKS.p1-1:PKS.p1;
          /* פרק שלם: בקשה מן החלון (pk), או טווח שמכסה את כל עמודי הפרק לפי תיוגם (שירות ה-PDF הישן, בלי pk) */
          /* (pageIdxOf מחזיר את העמוד הראשון בתווית; לפרק יכולים להיות כמה עמודים אחרונים באותה תווית) */
          PKS.whole=!PKI||(a>-1&&fi0<=a&&(ti0>=b||D.pages[ti0].daf===D.pages[b].daf));
          if(PKS.whole){fi=PKS.p0;ti=e0}
          else{fi=Math.max(fi0,PKS.p0);ti=Math.min(ti0,e0)}}
        else if(a>-1&&!PKI){fi=a;ti=b}}
      if(ti<fi)throw new Error('סוף הטווח לפני תחילתו')}
    /* ---- נוסחי התוספות שנבחרו (נקודת הקליטה) ---- */
    var PUBN={};
    if(withTos){
      try{
        var r=await fetch(SUGGEST_API+'/tos?slug='+encodeURIComponent(SLUG),{cache:'no-store'});
        var j=await r.json();
        if(j&&j.ok&&j.pub)Object.keys(j.pub).forEach(function(n){if(j.pub[n]&&j.pub[n].t)PUBN[n]=j.pub[n].t});
      }catch(e){W('לא נמשכו הנוסחים שנבחרו מנקודת הקליטה: מודפס נוסח ברירת המחדל')}}
    TM('picks');
    /* פרומפט 115: חתימת הפרק (פרק שלם, לא דו-צדדי, לא חוברת כיס) - לפני כל עבודה על היחידות, כדי שתהיה זהה בענן ואצל הגולש */
    if(PKS&&PKS.whole&&QS.get('all')!=='1'&&!BOOK&&!duplex){try{R.sigN=PKS.n;R.sigVar=prnVarOf(PNAME,withTos);R.sig=await prnSig(PKS.n,withTos,PNAME,PUBN)}catch(e){R.sig='';W('חתימת הפרק לא חושבה: '+e)}}
    /* 10.12.2026: מסכת שלמה, A4, עם תוס', שיננא בסוף - חתימת המסכת (פרק 0, a4t1q) */
    else if(QS.get('all')==='1'&&withTos&&PNAME==='a4-large'&&QS.get('qrend')==='1'&&!BOOK&&!duplex&&!QS.get('from')){try{R.sigN=0;R.sigVar='a4t1q';R.sig=await prnSigAll(PUBN)}catch(e){R.sig='';W('חתימת המסכת לא חושבה: '+e)}}
    /* ---- יחידות ---- */
    var recs=[],groups=[];
    var firstUnit=null,chapOpen=false;
    for(var pi=fi;pi<=ti;pi++){var p=D.pages[pi];if(!p.units.length)continue;var first=true;var g0=recs.length;
      for(var k=0;k<p.units.length;k++){var u=p.units[k];
        if(PKS&&perekMap().upk[u.id]!==PKS.n)continue;
        /* ב (6.11.2026): "(לה. - מה.)" הוא סגנון מוסתר בוורד ("דפים בפרק"), עזר לעורך בלבד: אינו מודפס, והפרק נפתח ישר בכותרתו
           ובמשנה. ציון הדף שהיה עליו עובר ליחידה הבאה (first נשאר) */
        if(u.k==='perek-range')continue;
        /* 26.11.2026 (בעל הפרויקט, בבא בתרא כח.): שורה בסגנון "שם פרק" שכל תוכנה טווח דפים ("כח.- סא.") - היא שורת הטווח
           שסומנה בטעות בסגנון אחר. אינה מודפסת כמו שורת הטווח; אחרת היא נשארת לבדה בטור הימני, והפרק עצמו נפתח בטור השני */
        if(u.k==='perek-name'&&/^[\s(]*[א-ת]{1,3}[.:]\s*[-–‐]\s*[א-ת]{1,3}[.:][\s)]*$/.test(String(u.a||'').replace(/<[^>]*>/g,'').replace(/&nbsp;/g,' ')))continue;
        /* פרומפט 84 ד (22.11.2026): שורת שם הפרק שבגוף העמוד ("פרק ראשון - מאימתי") אינה מודפסת: הפרק נפתח תמיד בראש עמוד חדש,
           והכותרת הרצה שבראשו כבר אומרת זאת. היחידה נשארת בנתונים, בוורד ובאתר; כאן היא רק אינה נכנסת לסרגל. תפקידיה בעימוד
           (טור/עמוד חדש, תוכן העניינים וסימניות ה-PDF, בודק "פרק שלם נפתח בכותרת הפרק") עוברים ליחידה הבאה (chapOpen).
           ציון הדף שהיה עליה עובר ליחידה הבאה (first נשאר), ותיבת המשנה הראשונה עולה למקום שהתפנה. QS popen=1 - בלי השינוי (לבדיקה) */
        if(u.k==='perek-start'&&QS.get('popen')!=='1'){R.perekHidden=(R.perekHidden||0)+1;
          /* החוקר 1.12.2026 (מגילה פרק א, יבמות 12 פרקים): כותרת נושא או ד"ה משנה שבאו בוורד לפני כותרת הפרק, באותו עמוד ובלי גוף
             לפניהן בפרק - הן ראש הפרק. עד כאן הפתיחה (chapOpen) עברה לשורה שאחריהן, והמנוע ראה בכותרת "סוף פרק" שלא התאזן:
             העמוד הראשון נשאר חצי ריק (מגילה: 25 שורות בכל טור). עכשיו הפתיחה עוברת לכותרת הראשונה שבהן */
          var hj=recs.length;while(hj>0&&recs[hj-1].pi===pi&&(recs[hj-1].kind==='nose'||recs[hj-1].kind==='dh')&&!recs[hj-1].chapOpen)hj--;
          if(hj<recs.length&&(hj===0||recs[hj-1].kind==='hadran')){recs[hj].chapOpen=true;R.chapOpenHead=(R.chapOpenHead||0)+1}
          else chapOpen=true;
          continue}
        /* 13.11.2026 (בעל הפרויקט, כתובות ב.): כותרת נושא או ד"ה ריקה (בוורד, או שהתרוקנה בעריכה) אינה מודפסת.
           עד כאן היא הודפסה כשורה עם "כתוב כאן את הכותרת" (סגנון העורך), נחשבה ליחידה הראשונה של הטווח,
           ולכן נוסף "המשך פרק" לפני כותרת הפרק ונשבר טור. ציון הדף שעליה עובר ליחידה הבאה (first נשאר) */
        if((u.k==='nose'||u.k==='dh')&&emptyHead(u))continue;
        /* תווית הפרק של השורה - לפי הפרק של היחידה עצמה (שארית פרק בעמוד שמתויג לפרק הבא) */
        var LB=perekMap().lab[perekMap().upk[u.id]-1]||{perek:p.perek||'',perekName:p.perekName||''};
        if(!firstUnit)firstUnit={u:u,p:LB};
        /* פרומפט 80 ב (23.11.2026): ד"ה משנה ומיד אחריו כותרת נושא - שורה אחת כשנכנס (dhJoinable/dhJoinHTML שבקוד האתר, אותו כלל
           בדיוק): הכותרת נכנסת לשורת הד"ה כתיבה אחת, ואם אינה נכנסת היא יורדת כולה לשורה הבאה. יחידת הנושא אינה נכנסת לסרגל
           בנפרד; החצי שורה שלפני הכותרת נשמר לפני השורה המאוחדת. ספירה: R.dhJoin */
        var uhtml=unitHTML(u,first?p.daf:null,first?pi:null),nxu=p.units[k+1],joined=null;
        if(typeof dhJoinable==='function'&&dhJoinable(u,nxu)&&!(PKS&&perekMap().upk[nxu.id]!==PKS.n)){uhtml=dhJoinHTML(uhtml,nxu);joined=nxu;k++}
        /* פרומפט 102 ג: ד"ה משנה ואחריו משנה - ראש תיבת המשנה, ותגית "משנה X" בשורת הד"ה (dhmJoinable שבקוד האתר) */
        else if(typeof dhmJoinable==='function'&&dhmJoinable(u,nxu))uhtml=dhmHead(uhtml,nxu);
        if(typeof dhmJoinable==='function'&&k>0&&dhmJoinable(p.units[k-1],u))uhtml=dhmBody(uhtml);
        recs.push({u:u,pi:pi,daf:p.daf,perek:LB.perek,perekName:LB.perekName,kind:u.k,chapOpen:chapOpen,joined:joined,
          html:prnFix(u.k,uhtml)});
        first=false;chapOpen=false}
      groups.push([g0,recs.length])}
    if(!recs.length)throw new Error('אין בטווח טקסט');
    /* 16.11.2026 (פרומפט 48, תיקון 5): כל כותרת (נושא, ד"ה משנה) מקבלת תמיד לפחות "רווח לפני" (חצי שורה), גם כשלא סומן בוורד.
       לא מכפילים: כותרת שכבר יש לפניה רווח (b1 ומעלה) או שבאה מיד אחרי כותרת, חציצה או פתיחת פרק - בלי תוספת.
       נקבע ביחידה עצמה (style), כדי שהמדידה בסרגל וההצבה בטור יהיו זהות; בראש טור הרווח נחתך ממילא */
    (function(){var PRE={dh:1,nose:1,hatz:1,'perek-start':1,'perek-range':1,cont:1},tp=document.createElement('template');
      R.headSpace=0;
      for(var r=1;r<recs.length;r++){var x=recs[r];if(x.kind!=='dh'&&x.kind!=='nose')continue;if(PRE[recs[r-1].kind]||x.chapOpen)continue;
        tp.innerHTML=x.html;var row=tp.content.firstElementChild;if(!row)continue;
        var mn=row.querySelector(':scope > .main');if(!mn)continue;
        var t=mn.querySelector(':scope > p:first-child')||mn;
        if(/\bb[1-4]\b/.test(t.className)||/\bb[1-4]\b/.test(mn.className))continue;
        t.style.marginTop='calc('+prof.body.linePt+'pt * .5)';x.html=row.outerHTML;R.headSpace++}
      /* פרומפט 67 ב (19.11.2026): גם כותרת שהיא פסקה בתוך יחידה (p.nose / p.dh שאינה ראשונה ב-.main) מקבלת חצי שורה לפניה.
         לא מכפילים: אם הפסקה שלפניה כותרת, או שכבר יש רווח (b1-b4). בראש טור הרווח נחתך כרגיל */
      R.innerHeadSpace=0;
      for(var r2=0;r2<recs.length;r2++){var y=recs[r2];if(y.html.indexOf('nose')<0&&y.html.indexOf('dh')<0)continue;
        tp.innerHTML=y.html;var row2=tp.content.firstElementChild;if(!row2)continue;
        var mn2=row2.querySelector(':scope > .main');if(!mn2)continue;var ch=0;
        Array.prototype.forEach.call(mn2.querySelectorAll(':scope > p.nose, :scope > p.dh'),function(q){
          var prv=q.previousElementSibling;if(!prv)return;
          if(/\b(nose|dh|hatz)\b/.test(prv.className))return;
          if(/\bb[1-4]\b/.test(q.className))return;
          if(q.style.marginTop)return;
          q.style.marginTop='calc('+prof.body.linePt+'pt * .5)';ch++});
        if(ch){y.html=row2.outerHTML;R.innerHeadSpace+=ch}}})();
    TM('units');
    /* פרומפט 86: הגבלת המבקר ורישום ההדפסה - לפני העבודה הכבדה. מבקר: לא מסכת שלמה, לא טווח שחוצה פרק (גם כשהכתובת
       נכתבה ביד), ופרק אחד ביום. מנהל - בלי הגבלה. מצב דפוס (pm), ושירות ההפקה בשרת - אינם נספרים כאן */
    var PNS={};recs.forEach(function(x){if(x.u){var n=perekMap().upk[x.u.id];if(n)PNS[n]=1}});
    var PNL=Object.keys(PNS).map(Number).sort(function(a,b){return a-b});
    if(QS.get('pm')!=='1'&&QS.get('dry')!=='1'&&!prnSvc()){
      var prnBlock=function(msg){window.__PRN={state:'blocked',error:msg,report:R};prnProgEnd('לא ניתן להדפיס עכשיו',msg,false);try{document.title='לאוקמי גירסא - הדפסה'}catch(e){}};
      if(!isAdm()){
        if(QS.get('all')==='1'){prnBlock('מסכת שלמה אינה זמינה להדפסה. '+PRN_MSG);return}
        if(PNL.length>1){prnBlock(ONE_MSG+'. אפשר לבחור פרק שלם, דף, עמוד או חלק מן הפרק - בתוך פרק אחד.');return}
        prnProg('בודק הרשאת הדפסה...',0.08);
        var AL=await prnAllow(PNL[0]||0);
        if(!AL.allowed){prnBlock(AL.msg);return}}
      var PLOG={id:'b'+prnRnd(13),slug:SLUG,from:D.pages[fi].daf,to:D.pages[ti].daf,all:QS.get('all')==='1'?1:0,pk:PNL.join(','),tos:withTos?1:0,
        paper:SHRINK?'b5':'a4',kind:'browser',dev:prnDev(),did:prnDid(),state:'start'};
      R.logId=PLOG.id;window.__prnLog=PLOG;prnPost('/prn/log',PLOG,6000);
      /* החלון נסגר לפני שהעימוד הסתיים - "בוטל" (sendBeacon: נשלח גם כשהדף נסגר) */
      addEventListener('pagehide',function(){if(PLOG.state!=='start')return;PLOG.state='cancel';PLOG.secs=Math.round(performance.now()/100)/10;
        try{navigator.sendBeacon(prnApiUrl()+'/prn/log',new Blob([JSON.stringify(PLOG)],{type:'text/plain'}))}catch(e){}})}
    /* פרומפט 115: יש קובץ מוכן לפרק הזה בדיוק (אותה חתימה) - מורידים אותו, בלי עימוד. אחרת - עימוד חי כמו תמיד */
    if(R.sig&&QS.get('noready')!=='1'&&QS.get('dry')!=='1'&&QS.get('pm')!=='1'&&!prnSvc()&&
      Array.from(QS.keys()).every(function(k){return /^(print|from|to|pk|tos|duplex|profile|autoprint|lay|et|all|qrend)$/.test(k)})){
      prnProg('בודק אם יש קובץ מוכן...',0.1);
      var RH=await prnReadyFind(R.sigN,R.sigVar,R.sig);
      if(RH&&RH.url){
        var RLY=QS.get('lay'),RPL=(PKS&&D.pages[PKS.p0]&&D.pages[PKS.p0].perek)||'',RPC=(D.chap&&D.chap[RPL])||{};
        var RFN=(R.sigN===0?'לאוקמי גירסא - מסכת '+(D.masechet||SLUG)+" - A4 עם תוס' ושיננא בסוף.pdf":
          ('לאוקמי גירסא - מסכת '+(D.masechet||SLUG)+' - '+RPL+(RPC.full?' '+RPC.full:'')+' - '+(SHRINK?'B5':'A4')+(withTos?" - עם תוס'":'')+'.pdf')).replace(/:/g,'꞉');
        try{prnProg('מוריד את הקובץ המוכן...',0.5);
          var RG=await prnReadyGet(RH,RFN,SHRINK?'':RLY);
          R.ready={f:RH.e.f,bytes:RG.bytes,secs:Math.round(performance.now()/100)/10};
          window.__PRN={state:'done',ready:R.ready,report:R};
          if(window.__prnLog&&window.__prnLog.state==='start'){var RLG=window.__prnLog;RLG.state='done';RLG.kind='ready';RLG.secs=R.ready.secs;RLG.pages=RH.e.pages||0;prnPost('/prn/log',RLG,6000)}
          try{document.title=RFN.replace(/\.pdf$/,'')}catch(e){}
          prnProgEnd('הקובץ מוכן','הקובץ ירד למכשיר ("'+RG.fname+'"). אפשר לפתוח אותו ולהדפיס.',false);
          var RPE=document.getElementById('prnpe');
          if(RPE){var ra=document.createElement('div');ra.style.cssText='margin-top:.8em;display:flex;gap:1.2em;justify-content:center;flex-wrap:wrap;font-size:19px';
            var q2=new URLSearchParams(location.search);q2.set('noready','1');
            ra.innerHTML='<a href="'+RG.u+'" target="_blank" rel="noopener">פתח את הקובץ</a><a href="'+location.pathname+'?'+ge(q2.toString())+'">עימוד חי במקום זאת</a>';
            RPE.appendChild(ra)}
          return}
        catch(e){R.readyErr=String(e&&e.message||e);W('הקובץ המוכן לא ירד ('+R.readyErr+'): עימוד חי')}}
      else if(RH&&RH.stale){R.readyStale=1;prnProg(R.sigN===0?'נעשו שינויים במסכת מאז הקובץ המוכן. מעמד עכשיו את כל המסכת (כמה דקות)...':'הקובץ המוכן מתעדכן אחרי עריכה (מוכן בעוד כמה דקות). מעמד עכשיו...',0.1);await new Promise(function(r){setTimeout(r,1200)})}}
    prnProg('מכין את הטקסט...',0.1);await yieldUI();
    /* פתיחת הטווח באמצע פרק: שורה קטנה "המשך פרק", כדי שהדף לא ייפתח יתום */
    /* 13.11.2026: הדפסת פרק שלם נפתחת תמיד בראש הפרק - לעולם לא "המשך פרק" */
    /* פרומפט 48 סבב ג (16.11.2026, תיקון 3, הכרעת בעל הפרויקט): העמוד הראשון פותח בדיוק במה שנבחר - בדף: סימן הדף בשורה הראשונה.
       שורת "המשך פרק ..." בראש הטווח בוטלה (הכותרת הרצה כבר נושאת את שם הפרק). QS cont=1 מחזיר אותה לבדיקה בלבד */
    if(QS.get('cont')==='1'&&firstUnit&&firstUnit.u.k!=='perek-range'&&firstUnit.u.k!=='perek-start'&&firstUnit.p.perek&&!(PKS&&PKS.whole)){
      var contLine='<div class="row pcont"><div class="rail"></div><div class="main">המשך '+ge(firstUnit.p.perek)+'</div></div>';
      recs.unshift({u:null,pi:recs[0].pi,daf:recs[0].daf,perek:firstUnit.p.perek,perekName:firstUnit.p.perekName||'',kind:'cont',html:contLine});
      groups.forEach(function(g){g[0]++;g[1]++});groups[0][0]=0}
    /* מקבצים לנתחים של כמה מאות יחידות לפי גבולות עמוד: פריסה של מסכת שלמה בגוש אחד נמדדה בדקות */
    var chunks=[],cur0=0;
    var CHN=+(QS.get('chunk')||150);groups.forEach(function(g){if(g[1]-cur0>=CHN){chunks.push([cur0,g[1]]);cur0=g[1]}});
    if(cur0<recs.length)chunks.push([cur0,recs.length]);
    /* אלמנט הסרגל נוצר כאן מחדש (id=flow, כדי ש-fitAnchors של האתר ימדוד אותו) */
    var f=document.createElement('div');f.id='flow';f.className='flow';
    var oldF=document.getElementById('flow');
    if(oldF)oldF.replaceWith(f);else document.body.insertBefore(f,document.body.firstChild);
    document.body.classList.add('prn');document.documentElement.classList.add('prn');
    await Promise.all(FAM.map(function(x){return document.fonts.load(x[1]+' 20px '+x[0],'אבגדה')}));
    TM('fontsload');
    var items=[],L=[],odd={},fixedLone=0,fixedGlue=0,Ybase=0,sqMs=0;
    /* פרומפט 31: תוספות נכנסת להדפסה אם היחידה שבה יבוא הסימן (tosResolve, רק מן הפרק שלה) מודפסת.
       לא לפי הדף: דף שמתחלף בו פרק מחזיק תוספות של שני הפרקים */
    var PM=perekMap(),PRINTED={};recs.forEach(function(x){if(x.u)PRINTED[x.u.id]=1});
    var INDAF={};recs.forEach(function(x){if(x.daf)INDAF[x.daf]=1});
    function itPk(it){return +it.perek||PM.upk[(tosResolve(it)||{}).uid]||0}
    R.tosWarn=[];
    if(withTos){
      var PRP={};recs.forEach(function(x){if(x.u)PRP[PM.upk[x.u.id]]=1});
      tosItems().forEach(function(it){
        var pk=itPk(it);if(!PRP[pk])return;
        var rs=tosResolve(it);
        if(!rs.uid){if(PKS&&PKS.whole)W('תוספות '+tosHeb(it)+' (פרק '+pk+', '+it.daf+') לא הודפסה: '+rs.why);return}
        if(!PRINTED[rs.uid])return;          /* שייכת לטקסט שמחוץ לטווח */
        /* פרומפט 48 סבב ג: בטווח שאינו פרק שלם - תוספות של דף שמחוץ לטווח אינה נכנסת, גם כשעוגנה (אחרי עריכה) נפל על יחידה שבטווח */
        if(!(PKS&&PKS.whole)&&QS.get('all')!=='1'&&it.daf&&!INDAF[it.daf]){R.tosOutside=(R.tosOutside||0)+1;return}
        if(rs.how!=='t')R.tosWarn.push(tosHeb(it)+' (פרק '+pk+', '+it.daf+'): '+rs.why+' - הוצמדה '+(rs.how==='dh'?'למילות הדיבור המתחיל':'לסוף השורה הקרובה')+' בפרק שלה');
        items.push(it)});
      /* שמירה (ג4): בהדפסת פרק אין שום תוספות מפרק אחר - ואם בכל זאת נכנסה, היא מושמטת באזהרה ולא מודפסת בשקט */
      if(PKS){var bad=items.filter(function(it){return itPk(it)!==PKS.n});
        if(bad.length){items=items.filter(function(it){return itPk(it)===PKS.n});
          bad.forEach(function(it){W('תוספות '+tosHeb(it)+' שייכת לפרק '+itPk(it)+' ולא לפרק המודפס ('+PKS.n+'): הושמטה')})}}
      /* עוגן שנקבע בפרק אחר - אזהרה לכל אחת; עוגן שאינו נמצא כלל (הטקסט נערך אחרי העיגון) - שורה אחת מסכמת */
      var drift=R.tosWarn.filter(function(x){return x.indexOf('בפרק אחר')<0});
      R.tosWarn.forEach(function(x){if(x.indexOf('בפרק אחר')>-1)W('עוגן תוספות: '+x)});
      if(drift.length)W(drift.length+' תוספות שטקסט העוגן שלהן אינו נמצא עוד בדף (הטקסט נערך אחרי העיגון), והוצמדו בפרק שלהן: '+
        drift.map(function(x){return x.split(' (')[0]}).join(', '))}
    R.notes=items.length;
    /* פרומפט 86: כמות הטקסט וההערות שהודפסו - לכיול האומדן שבחלון ההדפסה (prnEst) */
    R.estCh=0;recs.forEach(function(x){if(x.u)R.estCh+=unitLen(x.u);if(x.joined)R.estCh+=unitLen(x.joined)});
    R.estTc=0;items.forEach(function(it){R.estTc+=String(it.sum||'').length+String(it.dh||'').length});
    /* ח1 (14.10.2026): מספור ההערות מתחיל ב-1 בכל פרק (מספר התצוגה it.dn); המזהה it.n נשאר לקישורים.
       פרומפט 31: הפרק הוא perek של הפריט, לא תווית העמוד */
    (function(){var order=items.slice().sort(function(a,b){return (itPk(a)-itPk(b))||(PM.pos[a._rs.uid]-PM.pos[b._rs.uid])||(a.n-b.n)}),cnt={};
      order.forEach(function(it){var pk=itPk(it);cnt[pk]=(cnt[pk]||0)+1;it.dn=cnt[pk]})})();
    /* סרגל קטן למדידת איחוי שורה יתומה (פריסה של פסקה אחת בלבד) */
    var sq=document.createElement('div');sq.className='flow';sq.id='prnsq';
    sq.style.cssText='position:fixed;left:0;top:0;visibility:hidden;pointer-events:none;height:auto;overflow:hidden;columns:auto;column-count:1;padding:0;z-index:-1';
    sq.innerHTML='<div class="row"><div class="rail"></div><div class="main"><p></p></div></div>';
    document.body.appendChild(sq);
    var GM=sq.querySelector('.main'),GP=sq.querySelector('p');
    if(QS.get('pm')==='1')window.__pmFitCtx={sq:sq,GM:GM,GP:GP,W:P_MEAS_PX()};   /* מצב דפוס: ליטוש שורה אחת אחרי עריכה (__pmEng.fit) */
    /* ב2-ב3 (5.11.2026): המספור הנראה (dn) נקבע לפי סדר ההפניות בטקסט עצמו, ולא לפי שורת הגמרא של התוספות;
       כך צירוף הפניות במקום אחד עולה תמיד, וסדר ההערות בטור תואם לסדר ההפניות */
    var LNOF={};
    var DNC={},ITN={};items.forEach(function(it){ITN[it.n]=it});
    function renumberMarks(root){
      [].slice.call(root.querySelectorAll('sup.tm')).forEach(function(mk){
        var it=ITN[mk.getAttribute('data-n')];if(!it)return;
        var pk=itPk(it);
        DNC[pk]=(DNC[pk]||0)+1;it.dn=DNC[pk];
        mk.textContent=prof.notes.numbering==='digits'?String(it.dn):tosHeb(it)});
      /* צירוף: הפניות סמוכות (רק מפריד-מילה ביניהן) נעטפות בקבוצה אחת בכיוון קבוע מן הפרופיל */
      var dir=(prof.notes.clusterDir||'ltr');
      [].slice.call(root.querySelectorAll('sup.tm')).forEach(function(mk){
        if(!mk.isConnected||mk.parentNode.classList.contains('tmg'))return;
        var run=[mk],nx=mk.nextSibling,endN=mk.nextSibling;
        while(nx){
          if(nx.nodeType===3&&/^[\u2060\s]*$/.test(nx.nodeValue)){nx=nx.nextSibling;continue}
          if(nx.nodeType===1&&nx.matches&&nx.matches('sup.tm')){run.push(nx);nx=nx.nextSibling;endN=nx;continue}
          break}
        /* ו (פרומפט 78): רק מה שבין ההפניות נמחק. עד כאן נמחק גם הרווח שאחרי ההפניה האחרונה, והמילה שאחריה (לרוב בסגנון
           אחר, כמו הסבר בסוגריים) נדבקה: "המטר[כשבאים בנחת]", "העביםשאחר המטר" (תענית ג:) */
        nx=endN;
        if(run.length<2)return;
        var g=document.createElement('span');g.className='tmg';g.setAttribute('dir',dir);
        run[0].parentNode.insertBefore(g,run[0]);
        run.sort(function(a,b){return ITN[a.getAttribute('data-n')].dn-ITN[b.getAttribute('data-n')].dn});
        /* הצמתים שבין ההפניות (מפרידי מילה) נמחקים; ההפניות נכנסות לקבוצה לפי הסדר */
        var n0=g.nextSibling;while(n0&&n0!==nx){var nn=n0.nextSibling;if(n0.nodeType===3)n0.remove();n0=nn}
        run.forEach(function(m2,i){if(i)g.appendChild(document.createTextNode(' '));g.appendChild(m2)});
        /* ה (פרומפט 78): יותר משלושה סימנים רצופים על מילה אחת - סימן אחד "26-31". ההפניות האחרות נשארות בדף (המיקום
           והשיוך לטור ההערות נשענים עליהן) אבל אינן נראות ואינן תופסות מקום. ההערות למטה כרגיל, כל אחת במספרה */
        var dns=run.map(function(m2){return ITN[m2.getAttribute('data-n')].dn}),seq=true;
        for(var q2=1;q2<dns.length;q2++)if(dns[q2]!==dns[q2-1]+1){seq=false;break}
        if(run.length>3&&seq){
          var lastIt=ITN[run[run.length-1].getAttribute('data-n')];
          run[0].textContent=run[0].textContent+'-'+(prof.notes.numbering==='digits'?String(lastIt.dn):tosHeb(lastIt));
          for(var q3=1;q3<run.length;q3++)run[q3].classList.add('tmh');
          [].slice.call(g.childNodes).forEach(function(x){if(x.nodeType===3)x.nodeValue=''});
          R.markRuns=(R.markRuns||0)+1}})}
    for(var ci0=0;ci0<chunks.length;ci0++){
      prnProg('טוען את הפרק: מודד את השורות'+(chunks.length>1?' (חלק '+(ci0+1)+' מתוך '+chunks.length+')':'')+'...',0.12+0.45*ci0/chunks.length);await yieldUI();
      var c0=chunks[ci0],crecs=recs.slice(c0[0],c0[1]);TA();
      var curF=document.getElementById('flow');
      if(curF!==f){if(curF)curF.remove();document.body.insertBefore(f,document.body.firstChild)}
      f.innerHTML=crecs.map(function(x){return x.html}).join('');
      var els=[].slice.call(f.children);
      if(els.length!==crecs.length)throw new Error('מספר השורות אינו תואם: '+els.length+' מול '+crecs.length);
      crecs.forEach(function(x,i){x.el=els[i];x.el.removeAttribute('id');if(x.u)x.el.setAttribute('data-u',x.u.id)});   /* data-u: מצב דפוס מזהה את היחידה (פרומפט 49) */
      /* ב: אוויר סביב תיבת המשנה (ראה gapm ב-CSS) */
      crecs.forEach(function(x,i){
        var pv=i>0?crecs[i-1]:(c0[0]>0?recs[c0[0]-1]:null);
        if(!pv)return;
        var NOGAP={'perek-num':1,'perek-name':1,'perek-range':1,'perek-start':1,'hadran':1,'hatz':1,'cont':1};
        if(NOGAP[x.kind]||NOGAP[pv.kind]||x.chapOpen)return;
        if((pv.kind==='m'&&x.kind!=='m')||(x.kind==='m'&&pv.kind!=='m'))x.el.classList.add('gapm')});
      /* סימוני התוספות של דפי הנתח */
      if(withTos){
        var byUnitEls={};crecs.forEach(function(x){if(x.u)byUnitEls[x.u.id]=x.el});
        /* פרומפט 31: כל תוספות מסומנת ביחידה שנקבעה לה (tosResolve), פעם אחת, בנתח שבו היחידה נמצאת */
        var byU={};items.forEach(function(it){var uid=it._rs.uid;if(byUnitEls[uid])(byU[uid]=byU[uid]||[]).push(it)});
        Object.keys(byU).forEach(function(uid){
          var rows=[[PM.flat[PM.pos[uid]].u,byUnitEls[uid]]];
          byU[uid].slice().sort(function(a,b){return b.n-a.n}).forEach(function(it){
            var rs=it._rs,idx=buildIndex(rows),hit=null;
            if(rs.ctx)hit=findAt(idx,rs.ctx,rs.k||1);
            var mk=document.createElement('sup');mk.className='tm';mk.setAttribute('data-n',it.n);
            mk.textContent=prof.notes.numbering==='digits'?String(it.dn||it.n):tosHeb(it);
            mk.id='tm-'+it.n;
            if(hit){
              /* אחרי הניקוד של האות האחרונה, כדי שהסימן לא יפריד אות מניקודה */
              var hv=hit[0].nodeValue,ho=hit[1];while(ho<hv.length&&NIKD.test(hv[ho]))ho++;
              /* ב1 (5.11.2026): ההפניה באה אחרי סימן הפיסוק ואחרי "וכו'"/"וגו'", לעולם לא לפניהם */
              ho=afterPunct(hv,ho);
              var rg=document.createRange();rg.setStart(hit[0],ho);rg.collapse(true);rg.insertNode(mk);
              mk.parentNode.insertBefore(document.createTextNode('\u2060'),mk);   /* צמד-מילה: הסימן לא יישבר מן המילה שלו */
              R.placed++;return}
            /* עוגן שלא נמצא (או כלל 3): סוף היחידה שנקבעה - תמיד בפרק של התוספות - ומדווח (לעולם לא נעלם בשקט) */
            var m=rows[0][1].querySelector(':scope > .main');
            if(!m){W('עוגן תוספות '+tosHeb(it)+' לא נמצא ואין שורה להצמדה');return}
            var ps=m.querySelectorAll(':scope > p'),host=ps.length?ps[ps.length-1]:m;
            host.appendChild(document.createTextNode('\u2060'));host.appendChild(mk);R.placed++;R.moved.push(tosHeb(it))})})}
      if(withTos)renumberMarks(f);
      TA('build');
      await document.fonts.ready;TA('fontsready');
      /* קוד האתר עשוי להחליף את אלמנט הסרגל בזמן ההמתנה: מחזירים את שלנו (וכל המדידות אחריו) */
      var curF2=document.getElementById('flow');
      if(curF2!==f||!f.isConnected){
        R.reattach=(R.reattach||0)+1;
        if(curF2&&curF2!==f)curF2.remove();
        if(!f.isConnected)document.body.insertBefore(f,document.body.firstChild)}
      if(ci0===0){
        var missingFont=FAM.filter(function(x){return !document.fonts.check(x[1]+' 20px '+x[0],'אבגדה')});
        if(missingFont.length)W('גופן שלא נטען: '+missingFont.map(function(x){return x[0]+' '+x[1]}).join(', '))}
      if(typeof setDafW==='function')setDafW();
      if(typeof fitAnchors==='function')fitAnchors();
      TA('fitAnchors');
      if(typeof ltFit==='function')ltFit(f);
      TA('ltFit');
      labelWrap(f);railNoGap(f);TA('railNoGap');
      /* איחוי שורה יתומה (כלל עימוד 4): בדיקה במקום, וניסיונות בסרגל; רק התוצאה נכתבת לפסקה */
      var tSq=performance.now();
      /* כלי 1 (פרומפט 41): הצרה עד 2.5% לפסקה שהשורה האחרונה שלה קצרה מספיק. לפני איחוי היתומה, ובמקומו */
      if(QS.get('sq25')!=='0'){var W25=P_MEAS_PX();SQDEFER=[];
        try{[].slice.call(f.querySelectorAll('.main p')).forEach(function(p){
          if(p.textContent.trim().length>=12&&squeeze25(p,GM,GP,W25))R.sq25=(R.sq25||0)+1})}
        finally{var sqq=SQDEFER;SQDEFER=null;sqq.forEach(function(fn){fn()})}}
      TA('sq25');
      /* פרומפט 48 (תיקון 4, 16.11.2026): כותרת (נושא, ד"ה משנה) שתופסת יותר משורה: קודם הצרה עד 2.5% (רווחים ואותיות, בלי לגעת בטקסט);
         ואם אינה מספיקה - שבירה במקום הנכון: אחרי מקף או נקודתיים, כשכל חלק נכנס בשורה אחת; ואחרת שורות מאוזנות (לא מילה בודדת בשנייה).
         מה שנשאר ביותר משורה נרשם בלוח התקלות, להצעת ניסוח קצר יותר בידי המנהל */
      (function(){
        var nl=headNL,hU=function(h){var rw=h.parentElement;return rw&&rw.dataset.u?+rw.dataset.u:null};
        var hd=[].slice.call(f.querySelectorAll('.row.nose > .main,.row.dh > .main'));R.headMulti=R.headMulti||{before:0,after:0,squeezed:0,broken:0,list:[]};
        hd.forEach(function(h){var n0=nl(h);if(n0<2)return;
          /* פרומפט 80 ב: ד"ה עם כותרת שצורפה אליו - הצרה בלבד (אולי ייכנס בשורה אחת). אחרת שתי שורות כמו קודם, בלי שבירה פנימית */
          if(h.querySelector('.nsi')){if(headSqueeze(h))R.dhJoinSq=(R.dhJoinSq||0)+1;return}
          R.headMulti.before++;
          var t=h.textContent;
          if(headSqueeze(h)){R.headMulti.squeezed++;return}
          /* שבירה אחרי " - " או ": " הקרוב ביותר לאמצע, אם כך יוצאות בדיוק שתי שורות */
          var tw=document.createTreeWalker(h,NodeFilter.SHOW_TEXT),nd,cand=[],pos=0,tot=t.length;
          while((nd=tw.nextNode())){var re=/( - |: )/g,mm;while((mm=re.exec(nd.data)))cand.push({n:nd,i:mm.index+mm[0].length,at:pos+mm.index});pos+=nd.data.length}
          cand.sort(function(a,b){return Math.abs(a.at-tot/2)-Math.abs(b.at-tot/2)});
          for(var k=0;k<cand.length;k++){var c=cand[k],rest=c.n.splitText(c.i),br=document.createElement('br');br.className='hbr';c.n.parentNode.insertBefore(br,rest);
            if(nl(h)===n0&&n0===2){R.headMulti.broken++;R.headMulti.after++;R.headMulti.list.push({t:t.trim().slice(0,60),u:hU(h),how:'שבירה אחרי מקף/נקודתיים'});return}
            br.remove();c.n.data+=rest.data;rest.remove()}
          h.style.textWrap='balance';R.headMulti.after++;R.headMulti.list.push({t:t.trim().slice(0,60),u:hU(h),how:'שורות מאוזנות'})})})();
      TA('heads');
      var ps0=[].slice.call(f.querySelectorAll('.main p')).filter(function(p){return !p.dataset.sq25&&p.textContent.trim().length>=12&&loneStrict(p)});
      var todo=[];
      ps0.forEach(function(p){
        GM.className=p.parentElement.className;GP.className=p.className;GP.style.wordSpacing='';GP.style.letterSpacing='';
        GP.innerHTML=p.innerHTML;
        if(!loneStrict(GP))return;
        var h0=GP.offsetHeight;
        for(var s2=0;s2<STEPS.length;s2++){
          GP.style.wordSpacing=STEPS[s2][0]?STEPS[s2][0]+'em':'';GP.style.letterSpacing=STEPS[s2][1]?STEPS[s2][1]+'em':'';
          if(GP.offsetHeight<h0){todo.push([p,STEPS[s2],false]);return}}
        /* הדחיסה אינה מספיקה: מורידים עוד מילה אל השורה האחרונה (רווח קשיח לפני המילה האחרונה) */
        GP.style.wordSpacing='';GP.style.letterSpacing='';GP.innerHTML=p.innerHTML;
        var gn=0,gok=false;
        while(gn<3&&glueLastWords(GP)){gn++;if(!loneStrict(GP)&&GP.offsetHeight<=h0){gok=true;break}}
        if(gok)todo.push([p,[0,0],gn])});
      todo.forEach(function(t){
        if(t[1][0]||t[1][1]){t[0].style.wordSpacing=t[1][0]?t[1][0]+'em':'';t[0].style.letterSpacing=t[1][1]?t[1][1]+'em':'';t[0].dataset.sq='1'}
        if(t[2]){for(var g2=0;g2<t[2];g2++)glueLastWords(t[0]);t[0].dataset.glue=String(t[2]);fixedGlue++}
        fixedLone++});
      sqMs+=performance.now()-tSq;TA('lone');
      if(todo.length&&typeof fitAnchors==='function'){fitAnchors();labelWrap(f);railNoGap(f)}
      TA('refit');
      /* פרומפט 109 (1.12.2026): ההכרעה על ההזחה התלויה באה לפני ריווח הפסוק ולפני רישום השורות (lines=1). עד כאן היא באה
         אחריהם: ריווח הפסוק נשפט מול גובה שכבר כלל את השורה שההזחה הוסיפה, וההזחה נשפטה מול פסקה שכבר כללה את ריווח הפסוק,
         וכך כל אחד מהם 'לא הוסיף שורה' בעיני עצמו אבל שניהם יחד הוסיפו. ורישום השורות קרא את הפסקה עוד עם ההזחה שתוסר.
         מכאן ש'שורה שהתארכה' ראתה שורה גולשת שבדיקת ההצעות (בלי הזחה) לא שחזרה, והמחולל עצר מאז 30.11 */
      /* פרומפט 104 ט (מיכאל, 29.11.2026): הזחה שמוסיפה שורה לפסקה - מתבטלת באותה פסקה. מדידה אחת בבת אחת לפני מדידת השורות:
         כל פסקה מוזחת (p.hg) בגובהה הנוכחי, ומולה אותה פסקה בסרגל בלי ההזחה. אם בלי ההזחה היא נמוכה בשורה - ההזחה מוסרת */
      (function(){if(!HANG)return;var HG=[];
        crecs.forEach(function(x){var m=x.el&&x.el.querySelector(':scope > .main');if(!m)return;
          [].slice.call(m.querySelectorAll(':scope > p.hg')).forEach(function(b){HG.push([b,m])})});
        if(!HG.length)return;
        var fr0=document.createDocumentFragment(),RW=[];
        HG.forEach(function(z){var b=z[0],rw=document.createElement('div');rw.className='row';rw.innerHTML='<div class="rail"></div><div class="main"><p></p></div>';
          var mm=rw.lastChild,pp=mm.firstChild;mm.className=z[1].className;pp.className=b.className.replace(/\b(hg|rag)\b/g,'');pp.setAttribute('style',b.getAttribute('style')||'');pp.innerHTML=b.innerHTML;
          RW.push(pp);fr0.appendChild(rw)});
        sq.appendChild(fr0);
        var H1=HG.map(function(z){return [z[0].offsetHeight,parseFloat(getComputedStyle(z[0]).lineHeight)||0]}),H0=RW.map(function(pp){return pp.offsetHeight});
        /* פרומפט 109 (1.12.2026): ההצרה (כלי 1) והטיפול ביתומה כבר נשפטו כשההזחה במקומה. פסקה שבלי ההזחה הייתה נכנסת בהצרה
           בשורה אחת פחות - ההזחה היא שמנעה את ההצרה, ולכן גם היא "מוסיפה שורה". בסרגל: אותה פסקה בלי ההזחה, נקייה מן ההצרה
           שנשפטה עם ההזחה, ועליה אותה הצרה ואותו טיפול ביתומה כמו בהדפסה. עד כאן הושוו שתיהן בלי הצרה, ההזחה נשארה, והשורה
           הודפסה ארוכה בשורה מכפי שהייתה בלי ההזחה (ובדיקת ההצעות של "שורה שהתארכה" לא שחזרה אותה) */
        var SQON=QS.get('sq25')!=='0',W25h=P_MEAS_PX(),REDO={};
        HG.forEach(function(z,i){var lh=H1[i][1],pp=RW[i];if(!lh||H1[i][0]-H0[i]>lh*0.5||H1[i][0]<lh*1.6||pp.textContent.trim().length<12)return;
          pp.style.wordSpacing='';pp.style.letterSpacing='';delete pp.dataset.sq25;delete pp.dataset.og;delete pp.dataset.sq;ogSet(pp,null);
          var a=SQON&&squeeze25(pp,GM,GP,W25h),b2=!a&&loneFix(pp,GM,GP);
          if((a||b2)&&H1[i][0]-pp.offsetHeight>lh*0.5){H0[i]=pp.offsetHeight;REDO[i]=a?1:2}});
        RW.forEach(function(pp){pp.parentNode.parentNode.remove()});
        HG.forEach(function(z,i){var lh=H1[i][1];if(lh&&H1[i][0]-H0[i]>lh*0.5){var b=z[0];b.classList.remove('hg');R.hangOff=(R.hangOff||0)+1;
          if(REDO[i]){b.style.wordSpacing='';b.style.letterSpacing='';delete b.dataset.sq25;delete b.dataset.og;delete b.dataset.sq;ogSet(b,null);
            if(REDO[i]===1){if(squeeze25(b,GM,GP,W25h))R.hangSq=(R.hangSq||0)+1}else if(loneFix(b,GM,GP))R.hangSq=(R.hangSq||0)+1}}})})();
      /* פרומפט 56 א8: ריווח הפסוק בא אחרי כל תיקוני השורה (הצרה, יתומה), ותופס רק מקום פנוי */
      var psSt=psSpace(f);if(psSt)R.psSpace=psSt;
      TA('psSpace');
      /* שער: מילה בודדת שנותרה אחרי הדחיסה והרווח הקשיח נרשמת בלוח התקלות (לעולם לא בשקט) */
      /* 9.12.2026 (בקשת מיכאל: "איחוי שורות בכל מקום שיש שורה + מילה בודדת"): פסקה שנשארה בה מילה בודדת אחרי הדחיסה העדינה
         והרווח הקשיח - דחיסה מעט חזקה יותר (רווח בין מילים עד 0.12em, בין אותיות עד 0.04em), רק בפסקה הזאת ורק כשהיא מאחה את
         המילה לשורה שלפניה. ?loneext=0 - בלי */
      var LXT=QS.get('loneext')!=='0',lxn=0,LXS=[[-0.06,-0.026],[-0.08,-0.03],[-0.10,-0.034],[-0.12,-0.04]];
      [].slice.call(f.querySelectorAll('.main p')).forEach(function(p){
        if(LXT&&p.textContent.trim().length>=12&&loneStrict(p)){var h0=p.offsetHeight,ws0=p.style.wordSpacing,ls0=p.style.letterSpacing,hit=false;
          for(var xi=0;xi<LXS.length;xi++){p.style.wordSpacing=LXS[xi][0]+'em';p.style.letterSpacing=LXS[xi][1]+'em';if(p.offsetHeight<h0-1&&!loneStrict(p)){hit=true;break}}
          if(hit){p.dataset.lx='1';lxn++;return}p.style.wordSpacing=ws0;p.style.letterSpacing=ls0;
          /* ואם גם זה אינו מאחה - רווח קשיח (עד שלוש מילים יורדות), כמו בלולאת העימוד, כשהגובה אינו גדל */
          var hx0=p.innerHTML,gx=0,gxo=false;while(gx<3&&glueLastWords(p)){gx++;if(!loneStrict(p)&&p.offsetHeight<=h0){gxo=true;break}}
          if(gxo){p.dataset.glue=String(gx);lxn++;return}p.innerHTML=hx0}
        /* שתי מילים קצרות בשורה האחרונה: רק הצרה (בלי רווח קשיח), ורק כשהיא מעלה אותן לשורה שלפניהן */
        else if(LXT&&p.textContent.trim().length>=12&&loneStrict(p,1)){var h1=p.offsetHeight,ws1=p.style.wordSpacing,ls1=p.style.letterSpacing,hit1=false;
          for(var xj=0;xj<LXS.length;xj++){p.style.wordSpacing=LXS[xj][0]+'em';p.style.letterSpacing=LXS[xj][1]+'em';if(p.offsetHeight<h1-1&&!loneStrict(p)){hit1=true;break}}
          if(hit1){p.dataset.lx='2';lxn++;return}p.style.wordSpacing=ws1;p.style.letterSpacing=ls1}
        if(p.textContent.trim().length>=12&&loneStrict(p)){
          var rw=p.closest('.row'),rc2=null;for(var q2=0;q2<crecs.length;q2++)if(crecs[q2].el===rw){rc2=crecs[q2];break}
          R.issues.push({type:'מילה בודדת בשורה אחרונה',daf:rc2?rc2.daf:'',unit:rc2&&rc2.u&&rc2.u.id,detail:p.textContent.trim().slice(-30)})}});
      if(lxn){R.loneExt=(R.loneExt||0)+lxn;if(typeof fitAnchors==='function'){fitAnchors();labelWrap(f);railNoGap(f)}}
      /* פרומפט 41: רישום השורות של כל פסקה (lines=1, למחולל הרשימה של "שורה שהתארכה") */
      /* 9.12.2026 (מיכאל: "בהדפסה באתר זה לוקח רגע וכאן שעות"): רישום השורות והכותרות נעשה במנות. עד כאן כל פסקה בתורה
         הועברה לשורה אחת (nowrap), נמדדה והוחזרה - ובכל פעם הדפדפן עימד מחדש את כל הזרם (כ-7,000 פסקאות בפסחים: כ-15 דקות).
         עכשיו: קריאה של כל הפסקאות במצבן, אחר כך כולן לשורה אחת יחד, מדידה של כולן, והחזרה של כולן - שני עימודים בסך הכול.
         הרוחב הטבעי של פסקה אינו תלוי בשכנותיה, ולכן התוצאה זהה */
      if(QS.get('lines')==='1'){R.plines=R.plines||[];var PL=[];
        crecs.forEach(function(x){if(!x.u||!x.el)return;var m=x.el.querySelector(':scope > .main');if(!m)return;var mW=+m.getBoundingClientRect().width.toFixed(1);
          [].slice.call(m.querySelectorAll(':scope > p')).forEach(function(p,li){var inf=lineInfo(p);if(!inf)return;
            PL.push({x:x,m:m,p:p,li:li,inf:inf,W:mW,fs:+parseFloat(getComputedStyle(p).fontSize).toFixed(3)})})});
        /* הרוחב הטבעי של הפסקה בשורה אחת (בלי שבירה, בלי יישור), כולל ההצרה שהוחלה: ממנו "כמה חסר" */
        PL.forEach(function(z){var p=z.p;z.s0=[p.style.whiteSpace,p.style.textAlign,p.style.textAlignLast];p.style.whiteSpace='nowrap';p.style.textAlign='right';p.style.textAlignLast='right'});
        var rgL=document.createRange();PL.forEach(function(z){rgL.selectNodeContents(z.p);z.inf.nw=rgL.getBoundingClientRect().width});
        PL.forEach(function(z){var p=z.p;p.style.whiteSpace=z.s0[0];p.style.textAlign=z.s0[1];p.style.textAlignLast=z.s0[2]});
        PL.forEach(function(z){var x=z.x,p=z.p,li=z.li,inf=z.inf,m=z.m;
          R.plines.push({u:x.u.id,li:li+1,k:x.kind,cls:p.className,mc:m.className,daf:x.daf,n:inf.n,lastW:+inf.lastW.toFixed(1),start:inf.start,
            text:inf.text,h:p.innerHTML,dh:(x.u.l&&x.u.l[li]?x.u.l[li][1]:null),dc:(x.u.l&&x.u.l[li]?x.u.l[li][0]:null),st:p.getAttribute('style')||'',bw:inf.bw,nw:+inf.nw.toFixed(1),W:z.W,sq:p.dataset.sq25||'',fs:z.fs})})}
      /* פרומפט 48 (תיקון 4): רישום הכותרות (lines=1), למחולל "שורה שהתארכה" - הצעות קיצור לכותרת שתופסת יותר משורה. במנות, כמו למעלה */
      if(QS.get('lines')==='1'){R.hlines=R.hlines||[];var HL=[];
        crecs.forEach(function(x){if(!x.u||!x.el||(x.kind!=='nose'&&x.kind!=='dh'))return;var m=x.el.querySelector(':scope > .main');if(!m)return;
          HL.push({x:x,m:m,nShown:headNL(m),text:m.textContent.replace(/\s+/g,' ').trim(),W:+m.getBoundingClientRect().width.toFixed(1),fs:+parseFloat(getComputedStyle(m).fontSize).toFixed(3)})});
        HL.forEach(function(z){var m=z.m;z.hb=[].slice.call(m.querySelectorAll('br.hbr'));z.ta=m.style.textWrap;z.hb.forEach(function(b){b.style.display='none'});m.style.textWrap=''});
        HL.forEach(function(z){z.n=headNL(z.m)});
        HL.forEach(function(z){z.ws0=z.m.style.whiteSpace;z.m.style.whiteSpace='nowrap'});
        var rgH=document.createRange();HL.forEach(function(z){rgH.selectNodeContents(z.m);z.nw=rgH.getBoundingClientRect().width});
        HL.forEach(function(z){var m=z.m;m.style.whiteSpace=z.ws0;z.hb.forEach(function(b){b.style.display=''});m.style.textWrap=z.ta});
        HL.forEach(function(z){var x=z.x,m=z.m;
          R.hlines.push({u:x.u.id,k:x.kind,daf:x.daf,n:z.n,nShown:z.nShown,text:z.text,a:x.u.a||'',j:x.joined?1:0,jh:x.joined?m.innerHTML:'',mc:m.className,W:z.W,nw:+z.nw.toFixed(1),sq:m.dataset.sq25||'',fs:z.fs})})}
      TA('loneGate');
      R.semicolons=(R.semicolons||0)+(f.textContent.split(';').length-1);
      /* כותרת צד ששום הקטנה לא מכניסה לצד ציון הדף: ציון הדף מועלה (dup) רק אם אינו נוחת על פריט מסילה של שורה שמעליו;
         אחרת כותרת הצד מוקטנת עוד. (כלל 14.10.2026: מסילה אינה חופפת, ובדיקת החפיפות אחרי ההדפסה תופסת כל שארית) */
      (function(){
        function hit(a,b){return Math.min(a.right,b.right)-Math.max(a.left,b.left)>0.75&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>0.75}
        /* ציון הדף ושורת המסילה הם line-height:0 - גובהם הנמדד אפס; מחליפים בגובה הגופן */
        function RC(e){var r=e.getBoundingClientRect(),h=Math.max(r.height,parseFloat(getComputedStyle(e).fontSize)*0.95);
          return {left:r.left,right:r.right,top:r.top-(h-r.height)/2,bottom:r.bottom+(h-r.height)/2}}
        var rows=[].slice.call(f.querySelectorAll('.row'));
        rows.forEach(function(row,ri){
          var rl=row.querySelector(':scope > .rail'),dm=rl&&rl.querySelector('.dafmark'),w=rl&&rl.querySelector('.win');
          if(!dm||!w||!w.textContent.trim())return;
          var wa=w.querySelector('.anchor')||w;
          if(!hit(RC(dm),RC(wa)))return;
          var near=[];
          for(var k=Math.max(0,ri-3);k<ri;k++){var q=rows[k].querySelector(':scope > .rail');
            if(q)[].slice.call(q.querySelectorAll('.dafmark,.anchor')).forEach(function(e){if(e.textContent.trim())near.push(e)})}
          rl.classList.add('dup');
          var rd=RC(dm),bad=near.some(function(e){return hit(rd,RC(e))});
          if(!bad)return;
          rl.classList.remove('dup');
          var cs=parseFloat(w.style.fontSize)||1;
          /* ב7: קודם שבירה לשתי שורות בעמודה, ורק אחר כך הקטנה מתונה (לא פחות מ-labelMinScale) */
          var LMIN=prof.labelMinScale||0.74;
          /* פרומפט 60 א: כותרת קצרה - קודם הקטנה בשורה אחת עד LBL1, ורק אחר כך שתי שורות */
          if(!w.classList.contains('w2')&&lblShort(w)){if([.9,.82,LMIN,.68,LBL1].some(function(sc){if(sc>=cs)return false;w.style.fontSize=sc+'em';return !hit(RC(dm),RC(wa))}))return;w.style.fontSize=cs===1?'':cs+'em'}
          if(!w.classList.contains('w2')){w.classList.add('w2');w.style.fontSize='';if(!hit(RC(dm),RC(wa)))return}
          [.9,.82,LMIN].some(function(sc){if(sc>=cs||sc<LMIN)return false;w.style.fontSize=sc+'em';return !hit(RC(dm),RC(wa))});
          if(hit(RC(dm),RC(wa)))R.issues.push({type:'תווית מתנגשת בציון הדף',detail:wa.textContent.trim().slice(0,30)})})})();
      /* ד: משיכת ציון הדף אל הטקסט, לפי המרווח הפנוי בפועל במסילה (אחרי ההתאמה של כותרות הצד) */
      (function(){var mx=(prof.dafPullMm||0)*MM;if(!mx)return;var DPW=[];
        [].slice.call(f.querySelectorAll('.row')).forEach(function(row){
          var dm=row.querySelector(':scope > .rail .dafmark');if(!dm)return;
          var rl=dm.closest('.rail'),w=rl.querySelector('.win');
          var rd=dm.getBoundingClientRect(),rr=rl.getBoundingClientRect();
          var lim=rd.left-rr.left-2;
          if(w&&w.textContent.trim()){var wr=w.getBoundingClientRect();lim=Math.min(lim,rd.left-wr.right-2)}
          /* 16.11.2026 (פרומפט 48, תיקון 6): בין קצה הסימון לתחילת הטקסט לפחות שלוש אותיות (כגובה אות אחת של הגוף, כ-3.7 מ"מ ב-A4).
             הסימון נמשך אל הטקסט רק עד הגבול הזה, ואם כבר קרוב ממנו - נדחף ימינה, לא מעבר לקצה המסילה */
          var mn=row.querySelector(':scope > .main'),minGap=prof.measure/prof.body.fsFromMeasure*MM*(prof.dafMinGapEm||1);
          var gap=mn?rd.left-mn.getBoundingClientRect().right:1e9;
          var pull=Math.min(mx,lim,gap-minGap);
          if(pull<0)pull=Math.max(pull,-(rr.right-rd.right-1));
          else pull=Math.max(0,pull);
          /* 24.11.2026, מהירות: הכתיבה נדחית לסוף (כל שורה נמדדת לעצמה; המשיכה של שורה אחת אינה משנה מדידה של אחרת) */
          if(Math.abs(pull)>0.5)DPW.push([row,pull.toFixed(1)+'px']);
          if(mn&&gap-pull<minGap-0.5)R.issues.push({type:'סימן דף קרוב משלוש אותיות לטקסט',daf:dm.textContent.trim(),detail:((gap-pull)/MM).toFixed(1)+' מ"מ'})});
        DPW.forEach(function(z){z[0].style.setProperty('--dafpull',z[1])})})();
      TA('dafmark');
      /* פרומפט 80 ב: ספירת הצירופים - כמה ד"ה+כותרת נכנסו בשורה אחת (שורה נחסכה) וכמה נשארו בשתיים */
      crecs.forEach(function(x){if(!x.joined||!x.el)return;var m=x.el.querySelector(':scope > .main');if(!m)return;
        R.dhJoin=R.dhJoin||{pairs:0,one:0,two:0,list:[]};R.dhJoin.pairs++;
        var n=headNL(m);if(n<=1){R.dhJoin.one++;if(R.dhJoin.list.length<40)R.dhJoin.list.push({daf:x.daf,u:x.u.id,t:m.textContent.trim().slice(0,70)})}else R.dhJoin.two++});
      /* ---- מדידת שורות הנתח ---- */
      var fr=f.getBoundingClientRect(),Lc0=L.length,LDEF=[];
      crecs.forEach(function(x,i){
        var ri=c0[0]+i;
        var row=x.el,main=row.querySelector(':scope > .main'),rail=row.querySelector(':scope > .rail');
        var rr=row.getBoundingClientRect();
        /* פרומפט 84 א: בהזחה תלויה (p.hg) השורה הראשונה נכנסת אל ריפוד ההזחה, ו-scrollWidth מונה זאת כחריגה. חריגה אמיתית = הטקסט עצמו מחוץ לתיבה */
        if(main&&main.scrollWidth>main.clientWidth+2&&!(main.querySelector('p.hg')&&(function(){var mr=main.getBoundingClientRect(),rg=document.createRange();rg.selectNodeContents(main);
          var rr2=rg.getBoundingClientRect();return rr2.left>=mr.left-2&&rr2.right<=mr.right+2})()))R.issues.push({type:'טקסט חורג מרוחב הטור',daf:x.daf,unit:x.u&&x.u.id,detail:'רוחב '+main.scrollWidth+' מול '+main.clientWidth});
        var blocks=main?[].slice.call(main.querySelectorAll(':scope > p')):[];
        if(main&&!blocks.length)blocks=[main];
        var railBottom=rail?rail.getBoundingClientRect().bottom-fr.top:0;
        var rowFirst=L.length;
        blocks.forEach(function(b,bi){
          var cs=getComputedStyle(b),br=b.getBoundingClientRect();
          var lh=parseFloat(cs.lineHeight);if(!lh||isNaN(lh))lh=11*PT;
          var pt=parseFloat(cs.paddingTop)||0,pb=parseFloat(cs.paddingBottom)||0;
          var bt=parseFloat(cs.borderTopWidth)||0,bb=parseFloat(cs.borderBottomWidth)||0;
          var h=br.height-pt-pb-bt-bb;
          if(h<1&&!b.textContent.trim()){return}                /* פסקה ריקה אינה שורה */
          if(h<1&&!b.isConnected)throw new Error('אלמנט הסרגל נותק באמצע המדידה');
          var n=Math.max(1,Math.round(h/lh));
          if(Math.abs(h/lh-n)>0.2){var key=x.kind+':'+cs.fontSize;
            if(!odd[key]){odd[key]=1;W('גובה פסקה אינו כפולה של גובה השורה ('+x.kind+'): '+(h/lh).toFixed(2)+' ('+x.daf+(x.u?', יחידה '+x.u.id:'')+')')}}
          var top=Ybase+br.top-fr.top+pt+bt;
          /* פרומפט 84 א ב: שורת רעיון (פסקת גוף של שורה-שתיים) - צמודה לימין, בלי יישור לשני הצדדים. יישור לשני הצדדים רק בפסקה
             רציפה של שלוש שורות ומעלה. היישור אינו משנה שבירת שורה, ולכן נקבע אחרי המדידה */
          /* 24.11.2026, מהירות: כתיבה בתוך לולאת המדידה (הוספת rag, ומדידה בסרגל GP) הכריחה פריסה מחדש של כל הנתח בכל פסקה -
             כ-1000 פסקאות hg בפרק, כ-28 שניות. עכשיו נאספות ב-LDEF ומוחלות אחרי המדידה (היישור אינו משנה שבירת שורה, והסרגל
             נפרד מן הנתח). גם תוקן: בביטוי הישן נכתב תו backspace במקום \b, וההזחה לא הוסרה במדידה */
          if(b.classList&&b.classList.contains('hg')){
            if(n<=2)LDEF.push([0,b]);
            /* פרומפט 84 א ד: האם ההזחה הוסיפה לפסקה שורה (מדידה בסרגל הקטן בלי ההזחה) - לספירה ולמנגנון "שורה שהתארכה" */
            if(n>=2)LDEF.push([1,b,main,lh,n,x.daf,x.u&&x.u.id,bi+1])}
          var wc=n===1?(b.textContent.trim().split(/\s+/).filter(Boolean).length):99;   /* ב5: מילים בפסקה של שורה אחת */
          var lbl=!!(rail&&rail.textContent.trim()&&bi===0);
          /* פרומפט 60 ב: פסקת כותרת בתוך יחידה רגילה (p.nose / p.dh, למשל "מחזקת ראשו ורובו ושולחנו" בסוכה ג.) היא כותרת
             לכל דבר בעימוד: אינה נשארת בתחתית טור בלי שתי שורות מן התוכן שלה אחריה */
          var hb=!HEADS[x.kind]&&b!==main&&/(^|\s)(nose|dh)(\s|$)/.test(b.className);
          for(var k=0;k<n;k++){
            L.push({ri:ri,kind:x.kind,block:bi,k:k,n:n,y0:top+k*lh,y1:top+(k+1)*lh,
                    daf:x.daf,perek:x.perek,perekName:x.perekName,notes:[],first:false,last:false,wc:wc,lbl:lbl&&k===0,hb:hb,co:!!x.chapOpen})}});
        if(L.length>rowFirst){
          L[rowFirst].first=true;L[L.length-1].last=true;
          var lastL=L[L.length-1];
          lastL.y1=Math.max(lastL.y1,Ybase+railBottom,Ybase+rr.bottom-fr.top)}
        x.gtop=Ybase+rr.top-fr.top});
      /* 24.11.2026, מהירות: כל המדידות בלי ההזחה בבת אחת - שורת סרגל לכל פסקה בתוך הסרגל (אותו מבנה כמו GM/GP), פריסה אחת
         וקריאה אחת, במקום פריסה לכל פסקה */
      var LMS=LDEF.filter(function(z){return z[0]===1}),LROWS=[];
      if(LMS.length){var lfr=document.createDocumentFragment();
        LMS.forEach(function(z){var b=z[1],rw=document.createElement('div');rw.className='row';rw.innerHTML='<div class="rail"></div><div class="main"><p></p></div>';
          var mm=rw.lastChild,pp=mm.firstChild;mm.className=z[2].className;pp.className=b.className.replace(/\b(hg|rag)\b/g,'');pp.setAttribute('style',b.getAttribute('style')||'');pp.innerHTML=b.innerHTML;
          LROWS.push(pp);lfr.appendChild(rw)});
        sq.appendChild(lfr);
        var LH=LROWS.map(function(pp){return pp.offsetHeight});
        LMS.forEach(function(z,i){var n0=Math.max(1,Math.round(LH[i]/z[3]));
          if(n0<z[4]){R.hangExtra=(R.hangExtra||0)+1;(R.hangList=R.hangList||[]).push({daf:z[5],u:z[6],li:z[7],was:n0,now:z[4]})}});
        LROWS.forEach(function(pp){pp.parentNode.parentNode.remove()})}
      LDEF.forEach(function(z){if(z[0]===0)z[1].classList.add('rag')});
      TA('lines');
      /* כל סימן שייך לשורה שבה הוא יושב */
      [].slice.call(f.querySelectorAll('sup.tm')).forEach(function(s){
        var rg=document.createRange();rg.selectNode(s);var rcs=rg.getClientRects();
        var yy=rcs.length?Ybase+(rcs[0].top+rcs[0].bottom)/2-fr.top:null;
        var ri=-1;for(var i=0;i<crecs.length;i++)if(crecs[i].el.contains(s)){ri=c0[0]+i;break}
        var n=+s.getAttribute('data-n'),best=-1,bd=1e9;
        for(var j=Lc0;j<L.length;j++){if(L[j].ri!==ri)continue;
          var d=yy===null?0:(yy<L[j].y0?L[j].y0-yy:(yy>L[j].y1?yy-L[j].y1:0));
          if(d<bd){bd=d;best=j}}
        if(best<0){W('סימן תוספות '+n+' ללא שורה');return}
        L[best].notes.push(n);LNOF[n]=best});
      TA('marks');
      crecs.forEach(function(x){x.html2=x.el.outerHTML;x.el=null});
      Ybase+=fr.height;
      f.innerHTML='';TA('save')}
    sq.remove();
    R.loneFixed=fixedLone;R.glued=fixedGlue;R.msSqueeze=Math.round(sqMs);R.chunks=chunks.length;
    if(withTos&&R.placed!==items.length)W('ספירת התוספות אינה שלמה: '+R.placed+' מתוך '+items.length);
    if(!L.length)throw new Error('לא נמדדו שורות');
    TM('measure');

    /* ---- הערות שוליים: בניית HTML ומדידת גובה ---- */
    var byN={};items.forEach(function(it){byN[it.n]=it});
    /* שמות המפרשים בתוך ההערה: גופן קטן יותר ואפור. הרשימה סגורה (לא כל "ר'" הוא מפרש: תנאים אינם נכללים) */
    /* 21.11.2026 (מיכאל): בתוס' סגנון "בעלי השמועה" רק לרש"י, לתוס' ולר"ת ושאר הראשונים - לא לשמות תנאים ואמוראים, שהם
       בגופן הרגיל של התוס'. ר"י ור"ח (הר"י בעל התוספות, רבנו חננאל) - רק כשאחריהם פועל של פירוש או נקודתיים; ר"מ - לעולם לא */
    var NAMES=new RegExp('(?<![א-ת"\'׳])((?:[ולבכמשה]{0,3})(?:תוס[\'׳](?=[\\s:,.])|רש"י|ר"ת|רי"ף|רמב"ם|רמב"ן|רשב"א|ריטב"א|רא"ש|רשב"ם|ריב"א|ריצב"א|ר"ש משאנץ|מהר"י|מהר"ם|רבנו תם|רבינו תם|רבנו [א-ת]+|רבינו [א-ת]+|ה"ר [א-ת]+|(?:ר"י|ר"ח)(?=:|\\s+(?:מפרש|פירש|פי\'|תירץ|מתרץ|הקשה|מקשה|אומר|כתב|דחה|מבאר|מסביר|העמיד))|ר[\'׳] (?:נתנאל|ברוך|יהודה מקורבי"ל|יצחק|שמשון|אליעזר|יעקב|פרץ)):?)(?![א-ת"])','g');
    /* נקודתיים אחרי "לרש"י" / "לר"ת" וכד' כשאחריהם דבריו: "לר"ת: יש בו בית קבול" (לא כשבא אחריו שם נוסף: "לרש"י ולר"ת:") */
    var TCOLON=/(^|[^א-ת"'׳])(ו?ל(?:רש"י|ר"ת|ר"י|ריב"א|רבנו תם|רבינו תם|תוס['׳]))(?![:א-ת"'׳])(\s+)(?!ו?ל(?:רש"י|ר"ת|ר"י|ריב"א|תוס))/g;
    function tosColon(t){return String(t).replace(TCOLON,'$1$2:$3')}
    /* ציון מקור של פסוק (ספר פרק:פסוק) בסוגריים נמחק: ההערות מקוצרות. מקורות גמרא נשארים */
    var VERSE=/\s*\((?:פסוק\s+)?(?:בראשית|שמות|ויקרא|במדבר|דברים|יהושע|שופטים|שמואל(?: [אב])?|מלכים(?: [אב])?|ישעיה|ירמיה|יחזקאל|הושע|יואל|עמוס|עובדיה|יונה|מיכה|נחום|חבקוק|צפניה|חגי|זכריה|מלאכי|תהלים|משלי|איוב|שיר השירים|רות|איכה|קהלת|אסתר|דניאל|עזרא|נחמיה|דברי הימים(?: [אב])?)\s+[א-ת]{1,3}\s*[:.,]\s*[א-ת]{1,3}(?:\s*[-–]\s*[א-ת]{1,3})?\)/g;
    function noteText(t){
      t=tosColon(String(t).replace(/;/g,'.').replace(VERSE,''));   /* אין נקודה-פסיק: נקודה בלבד */
      var o='',last=0,m;NAMES.lastIndex=0;
      /* סוגריים עגולות: קטנות ב-2 נקודות מגופן ההערה */
      function paren(x){return ge(x).replace(/\([^()]*\)/g,function(q){return '<span class="fnp">'+q+'</span>'})}
      while((m=NAMES.exec(t))){o+=paren(t.slice(last,m.index))+'<span class="fnm">'+ge(m[1])+'</span>';last=m.index+m[0].length}
      return o+paren(t.slice(last))}
    /* פרומפט 16 (29.10.2026): הערה ארוכה מתפצלת כמו בגמרות וילנא. pt.t = רק t המילים הראשונות (בטור של השורה המפנה);
       pt.f = מן המילה f ועד הסוף (בראש אזור ההערות של הטור הבא; פרומפט 67: בלי מספר ובלי "המשך", כמו בוילנא). המספר אינו משתנה */
    var nhMemo={};
    function noteHTML(n,pt){var mk=n+'<'+(pt&&pt.t!==undefined?pt.t:'')+'>'+(pt&&pt.f!==undefined?pt.f:'');
      if(nhMemo.hasOwnProperty(mk))return nhMemo[mk];return (nhMemo[mk]=noteHTML0(n,pt))}
    function noteHTML0(n,pt){
      var it=byN[n];var t=PUBN[n]||it.sum||'';
      var num=prof.notes.numbering==='digits'?String(it.dn||it.n):tosHeb(it);
      if(pt&&pt.f!==undefined)
        return '<div class="fnn fcont" id="fn-'+it.n+'-c"><a class="fnl" href="#tm-'+it.n+'" aria-label="המשך"></a>'+noteText(noteWords(n).w.slice(pt.f).join(' '))+'</div>';
      if(pt&&pt.t!==undefined)t=noteWords(n).w.slice(0,pt.t).join(' ');
      return '<div class="fnn" id="fn-'+it.n+'"><a class="fnl" href="#tm-'+it.n+'"><span class="fnum">'+ge(num)+'</span></a> <span class="fdh">'+noteText(it.dhs||it.dh)+'</span> - '+noteText(t)+'</div>'}
    /* מילות ההערה, ובאילו מהן מותר לפצל (רק מחוץ לסוגריים) */
    var wcache={};
    function noteWords(n){
      if(wcache[n])return wcache[n];
      var it=byN[n],t=String(PUBN[n]||it.sum||'').replace(/;/g,'.').replace(VERSE,'');
      var w=t.split(/\s+/).filter(Boolean),ok=[],d=0;
      w.forEach(function(x){d+=x.split('(').length+x.split('[').length-x.split(')').length-x.split(']').length;ok.push(d<=0)});
      return (wcache[n]={w:w,ok:ok})}
    /* פרומפט 86 (מהירות): אזור המדידה של ההערות יושב בתוך "צל" (shadow root) שיש בו רק עיצוב ההדפסה. עד כאן כל מילוי
       של האזור (אלפי פעמים בפרק עם תוס') עבר על כל אלף ושש מאות כללי העיצוב של האתר; עכשיו רק על הכללים של ההדפסה
       (פי שניים ויותר מהר). הגופנים והתכונות היורשות מגוף הדף - אותם גופנים ואותם ערכים. fnshadow=0 - הדרך הקודמת.
       fnverify=1 - כל מדידה נעשית בשתי הדרכים ומושווית (R.fnVerify), לבדיקת הזהות */
    var FNSH=QS.get('fnshadow')!=='0'&&!!document.body.attachShadow,FNV=QS.get('fnverify')==='1',measHost=null,measV=null;
    var meas=document.createElement('div');meas.id='prnmeas';
    if(FNSH){measHost=document.createElement('div');measHost.id='prnmh';measHost.style.cssText='position:absolute;left:0;top:0;width:0;height:0;overflow:visible;visibility:hidden;contain:strict';document.body.appendChild(measHost);
      var mroot=measHost.attachShadow({mode:'open'});
      [].forEach.call(document.querySelectorAll('style'),function(x){if(x.textContent.indexOf('.pfn')>-1){var c=document.createElement('style');c.textContent=x.textContent;mroot.appendChild(c)}});
      mroot.appendChild(meas);
      if(FNV){measV=document.createElement('div');measV.id='prnmeas';document.body.appendChild(measV);R.fnVerify={n:0,bad:0,ex:[]}}}
    else document.body.appendChild(meas);
    var fcache={};
    function partsOf(d){var t=0;[].forEach.call(d.getClientRects(),function(r){t+=r.height});return t}
    /* מילוי האזור M בהערות ומדידה, כולל דחיסת מילה בודדת בשורה האחרונה (ב6) */
    /* פרומפט 101 (29.11.2026, כתובות פרק ג: 35 שניות כניסה, מתוכן 31 במדידת ההערות): ההכרעה "מילה בודדת בשורה האחרונה?"
       והכיווץ שמצליח הם תכונה של ההערה עצמה (רוחב טור ההערות קבוע), לא של שכנותיה. עד כאן כל צירוף הערות נמדד מחדש
       בעשרות פריסות של אזור בן שני טורים (כ-36 אלף פריסות בפרק). עכשיו כל הערה נמדדת פעם אחת לבדה ברוחב הטור (מטמון),
       והאזור נפרס פעם אחת. שמירה: אחרי הפריסה האחת כל הערה נבדקת - הגובה בדיוק כמו לבדה, אותה הכרעת "מילה בודדת",
       ואינה חוצה טור כשהיא בכיווץ; אחרת - הדרך הקודמת לאותו צירוף. fnfast=0 - הדרך הקודמת תמיד */
    var FNF=QS.get('fnfast')!=='0',measI=null,icache={},FNGL=QS.get('fnglue')!=='0';
    function fnIntr(d,M,one){
      var key=(one?'1|':'0|')+d.outerHTML;if(icache[key])return icache[key];
      if(!measI){measI=document.createElement('div');measI.id='prnmi';measI.style.position='absolute';
        if(measHost)measHost.shadowRoot.appendChild(measI);else{measI.style.visibility='hidden';document.body.appendChild(measI)}}
      var wk=one?'__w1':'__w0',W=icache[wk];
      if(!W){var cs=getComputedStyle(M),cn=+cs.columnCount||1,g=parseFloat(cs.columnGap)||0;
        W=icache[wk]={w:(parseFloat(cs.width)-(cn-1)*g)/cn,cn:cn}}
      measI.className='pfn one';measI.style.width=W.cn>1?W.w+'px':'';
      measI.innerHTML=d.outerHTML;var k=measI.firstChild,SQN=N.squeeze||[[-0.03,0],[-0.06,-0.01],[-0.09,-0.02]];
      var h0=k.getBoundingClientRect().height,lone=loneStrict(k),q=-1,h=h0;
      if(lone)for(var j=0;j<SQN.length;j++){k.style.wordSpacing=SQN[j][0]+'em';k.style.letterSpacing=SQN[j][1]?SQN[j][1]+'em':'';
        var hj=k.getBoundingClientRect().height;if(hj<h0-1){q=j;h=hj;break}}
      /* 9.12.2026: מילה בודדת בשורה האחרונה של הערה שהדחיסה לא אחתה - רווח קשיח לפני המילה האחרונה (עד שתיים), כמו בגוף:
         יורדת עוד מילה, ובשורה האחרונה שתי מילים לפחות. רק אם הגובה אינו גדל. ?fnglue=0 - בלי */
      var g=0;if(lone&&q<0&&FNGL){k.style.wordSpacing='';k.style.letterSpacing='';
        while(g<2&&glueLastWords(k)){g++;if(!loneStrict(k)&&k.getBoundingClientRect().height<=h0+0.5){h=k.getBoundingClientRect().height;break}}
        if(loneStrict(k)||k.getBoundingClientRect().height>h0+0.5)g=0}
      measI.innerHTML='';
      return (icache[key]={lone:lone,q:q,h0:h0,h:h,g:g})}
    function measureFast(M,html,one,FS){
      var kids=[].slice.call(M.children),nk=kids.length,info=kids.map(function(d){return fnIntr(d,M,one)}),sqd=0;
      var SQN=N.squeeze||[[-0.03,0],[-0.06,-0.01],[-0.09,-0.02]];
      /* אותו רצף השמות בסגנון כמו בדרך הקודמת (גם style="" של הערה שלא הצליחה), כדי שה-HTML יהיה זהה */
      for(var i=0;i<nk;i++){var I=info[i],d=kids[i];if(!I.lone)continue;
        var last=I.q<0?SQN.length-1:I.q;
        for(var j=0;j<=last;j++){d.style.wordSpacing=SQN[j][0]+'em';d.style.letterSpacing=SQN[j][1]?SQN[j][1]+'em':''}
        if(I.q<0){d.style.wordSpacing='';d.style.letterSpacing='';if(I.g){for(var g2=0;g2<I.g;g2++)glueLastWords(d);sqd++;FS.glue=(FS.glue||0)+1}}else sqd++}
      for(var t=0;t<nk;t++){var J=info[t],e=kids[t],rc=e.getClientRects(),frag=rc.length>1;
        if(frag&&J.lone)return null;
        if(!frag&&Math.abs(e.getBoundingClientRect().height-((J.q>=0||J.g)?J.h:J.h0))>0.01)return null;
        if(J.q<0&&loneStrict(e)!==(J.g?false:J.lone))return null}
      FS.fast=(FS.fast||0)+1;FS.ok+=sqd;
      return {html:sqd?M.innerHTML:html,sqd:sqd,nk:nk,h:M.getBoundingClientRect().height,parts:kids.map(partsOf)}}
    function measureInto(M,html,one,FS){
      M.className='pfn'+(one?' one':'');M.innerHTML=html;
      if(FNF&&M!==measV){var rf=measureFast(M,html,one,FS);if(rf)return rf;FS.fb=(FS.fb||0)+1;M.innerHTML=html}
      /* ב6 (5.11.2026): מילה בודדת בשורה אחרונה של הערה - נדחסת לשורה הקודמת בכיווץ מתון, בגבולות notes.squeeze שבפרופיל */
      var SQN=N.squeeze||[[-0.03,0],[-0.06,-0.01],[-0.09,-0.02]],sqd=0;
      /* פרומפט 86 (מהירות, אותו פלט בדיוק): מדידה אחת לכל מצב של הפריסה. עד כאן כל הערה נמדדה ("מילה בודדת?") אחרי
         שההערה שלפניה נוסתה בכיווץ והוחזרה, ולכן הדפדפן עימד מחדש את כל אזור ההערות לפני כל הערה. ניסיון שנכשל מחזיר
         את הפריסה בדיוק למצב שלפניו, ולכן המדידה של כל ההערות הבאות (ושל גובה האזור) נעשית פעם אחת, ונמדדת מחדש רק
         אחרי כיווץ שהצליח ושינה את הפריסה. סדר הבדיקות וההכרעות - כמו קודם */
      var kids=[].slice.call(M.children),nk=kids.length,lc=[],hh=[],H0=0,P0=null,valid=false;
      function snapFrom(s){FS.snaps++;for(var t=s;t<nk;t++){lc[t]=loneStrict(kids[t]);hh[t]=lc[t]?kids[t].getBoundingClientRect().height:0}
        H0=M.getBoundingClientRect().height;P0=kids.map(partsOf);valid=true}
      for(var di=0;di<nk;di++){
        if(!valid)snapFrom(di);
        if(!lc[di])continue;
        var d=kids[di],h0=hh[di],okq=false;
        for(var q=0;q<SQN.length;q++){d.style.wordSpacing=SQN[q][0]+'em';d.style.letterSpacing=SQN[q][1]?SQN[q][1]+'em':'';FS.trials++;
          if(d.getBoundingClientRect().height<h0-1){sqd++;okq=true;FS.ok++;break}}
        if(okq){valid=false;continue}
        d.style.wordSpacing='';d.style.letterSpacing='';
        if(FNGL){var dh0=d.innerHTML,gg=0,gok=false;while(gg<2&&glueLastWords(d)){gg++;if(!loneStrict(d)&&d.getBoundingClientRect().height<=h0+0.5){gok=true;break}}
          if(gok){sqd++;FS.glue=(FS.glue||0)+1;valid=false;continue}d.innerHTML=dh0}}
      var r={html:sqd?M.innerHTML:html,sqd:sqd,nk:nk};
      if(valid){r.h=H0;r.parts=P0}else{r.h=M.getBoundingClientRect().height;r.parts=kids.map(partsOf)}
      return r}
    function fnSpec(sp){
      var k=sp.map(function(e){return e.n+(e.t!==undefined?'<'+e.t:'')+(e.f!==undefined?'>'+e.f:'')}).join(',');
      if(fcache[k])return fcache[k];
      var o={html:'',h:0,spec:sp,parts:[]};var FS=R.fnStat||(R.fnStat={miss:0,kids:0,snaps:0,trials:0,ok:0,ms:0}),fT=performance.now();FS.miss++;
      if(sp.length){
        var html=sp.map(function(e){return noteHTML(e.n,e)}).join(''),one1=sp.length<2,pk1=fnPKey(html,one1),r=fnPGet(pk1,html);
        if(!r){if(YON&&performance.now()-YB>YBUDGET)throw YIELDX;   /* פרומפט 101: העימוד נעצר כאן ונמשך אחרי הפסקה קצרה לדפדפן */
          r=measureInto(meas,html,one1,FS);fnPPut(pk1,html,r)}
        if(measV){var v=measureInto(measV,html,sp.length<2,{snaps:0,trials:0,ok:0});R.fnVerify.n++;
          if(v.h!==r.h||v.html!==r.html||JSON.stringify(v.parts)!==JSON.stringify(r.parts)){R.fnVerify.bad++;if(R.fnVerify.ex.length<5)R.fnVerify.ex.push({k:k,h:[r.h,v.h],p:[r.parts,v.parts],html:v.html!==r.html})}}
        o.html=r.html;o.sq=r.sq||null;o.h=r.h;o.parts=r.parts;
        if(r.sqd)R.noteSqueeze=(R.noteSqueeze||0)+r.sqd;
        o.one=sp.length<2;FS.kids+=r.nk}
      FS.ms+=performance.now()-fT;fcache[k]=o;return o}
    /* פרומפט 101: מטמון קבוע (IndexedDB, בדפדפן הזה בלבד) של מדידות ההערות לפרק: הכניסה השנייה למצב דפוס (ואחרי עריכה -
       כל צירוף שלא השתנה) אינה מודדת שוב. המפתח: ה-HTML של ההערות עצמו, ובחתימה - עיצוב ההערות, הדפדפן וגרסת המדידה,
       כך שכל שינוי בעיצוב, בגופן או בדפדפן מתחיל מטמון חדש. בכל ריצה המדידות הראשונות מן המטמון נמדדות גם בפועל
       ומושוות; הבדל אחד - המטמון כולו נזרק לריצה הזאת. fncache=0 - בלי מטמון */
    var FNC=QS.get('fncache')!=='0'&&typeof indexedDB!=='undefined',PCM=null,PCU={},PCVAL=6,FNCV='p101a';
    var YON=false,YB=0,YBUDGET=+(QS.get('ybudget')||120),YIELDX={yield:1};
    function fnHash(t){var a=0x811c9dc5,b=0x9747b28c;for(var i=0;i<t.length;i++){var c=t.charCodeAt(i);a=Math.imul(a^c,16777619);b=Math.imul(b^c,2246822519)^(b>>>13)}return (a>>>0).toString(36)+(b>>>0).toString(36)}
    function fnPKey(html,one){return (one?'1':'0')+html.length+'.'+fnHash(html)}
    function fnPHtml(html,sq){if(!sq)return html;var dv=document.createElement('div');dv.innerHTML=html;var ks=dv.children;sq.forEach(function(x){if(ks[x[0]])ks[x[0]].setAttribute('style',x[1])});return dv.innerHTML}
    /* ה-HTML המכווץ נבנה רק כשהעמוד נבנה באמת (colGeom); רוב הצירופים נמדדים לחיפוש בלבד */
    function fnPDec(html,e){return {h:e[0],parts:e[1],sqd:e[3]||0,nk:e[1].length,sq:e[2]||null,html:html}}
    function fnPGet(key,html){
      if(!PCM)return null;var e=PCM[key];if(!e)return null;
      var r=fnPDec(html,e);
      if(PCVAL>0){PCVAL--;var FS0={snaps:0,trials:0,ok:0},m=measureInto(meas,html,html&&key.charAt(0)==='1',FS0);
        if(m.h!==r.h||m.html!==fnPHtml(html,r.sq)||JSON.stringify(m.parts)!==JSON.stringify(r.parts)){R.fnCache.bad=(R.fnCache.bad||0)+1;PCM=null;PCU={};return null}}
      R.fnCache.hit++;PCU[key]=e;return r}
    function fnPPut(key,html,r){
      if(!FNC)return;var sq=null;
      if(r.html!==html){sq=[];[].forEach.call(meas.children,function(d,i){var a=d.getAttribute('style');if(a!==null)sq.push([i,a])});
        if(fnPHtml(html,sq)!==r.html)return}   /* רק מה שמשוחזר בדיוק נשמר */
      PCU[key]=[r.h,r.parts,sq,r.sqd||0];R.fnCache.put++}
    function fnSig(){var t=[].map.call(document.querySelectorAll('style'),function(x){return x.textContent.indexOf('.pfn')>-1?x.textContent:''}).join('');
      return fnHash(FNCV+'|'+navigator.userAgent+'|'+(window.devicePixelRatio||1)+'|'+t)}
    function fnIdb(){return new Promise(function(ok){var done=false,fin=function(v){if(!done){done=true;ok(v)}};setTimeout(function(){fin(null)},1500);
      try{var q=indexedDB.open('lg-prn',1);q.onupgradeneeded=function(){try{q.result.createObjectStore('fn')}catch(e){}};q.onsuccess=function(){fin(q.result)};q.onerror=function(){fin(null)};q.onblocked=function(){fin(null)}}catch(e){fin(null)}})}
    var PCB='';
    async function fnCacheLoad(){
      R.fnCache={hit:0,put:0,on:0};if(!FNC)return;
      PCB=SLUG+'|'+(QS.get('pk')||QS.get('from')||'')+'|'+PNAME+'|'+fnSig();
      var db=await fnIdb();if(!db)return;
      var v=await new Promise(function(ok){var done=false,fin=function(x){if(!done){done=true;ok(x)}};setTimeout(function(){fin(null)},1500);
        try{var g=db.transaction('fn','readonly').objectStore('fn').get(PCB);g.onsuccess=function(){fin(g.result||null)};g.onerror=function(){fin(null)}}catch(e){fin(null)}});
      PCM=(v&&v.m)||{};R.fnCache.on=1;R.fnCache.n=Object.keys(PCM).length}
    async function fnCacheSave(){
      if(!FNC||!R.fnCache||!R.fnCache.on)return;
      if(!R.fnCache.put&&PCM&&Object.keys(PCU).length===Object.keys(PCM).length)return;
      var db=await fnIdb();if(!db)return;
      try{db.transaction('fn','readwrite').objectStore('fn').put({m:PCU,t:Date.now()},PCB)}catch(e){}}
    function fnBox(ids){return fnSpec(ids.map(function(n){return {n:n}}))}
    /* ההערות של טור: ההמשך שעבר אליו (carry) ראשון, ואחריו הערותיו; הערה שמתפצלת בו (split) - רק חלקה הראשון */
    function specOf(ids,carry,split){
      var s=[];if(carry)s.push({n:carry.n,f:carry.k});
      ids.forEach(function(n){s.push(split&&split.n===n?{n:n,t:split.k}:{n:n})});
      return s}
    /* כמה שורות תתפוס יתרת ההערה בטור הבא (ברוחב עמודת הערות אחת) */
    function remLines(n,k){
      function one(M){M.className='pfn one';M.style.width=((prof.measure-N.colGapMm)/2)+'mm';
        M.innerHTML=noteHTML(n,{f:k});
        var h=M.firstChild.getBoundingClientRect().height;
        M.style.width='';return h}
      var h=one(meas);
      if(measV){var hv=one(measV);R.fnVerify.n++;if(hv!==h){R.fnVerify.bad++;if(R.fnVerify.ex.length<5)R.fnVerify.ex.push({rem:n+'>'+k,h:[h,hv]})}}
      return h/NLH}
    var GAP=N.gapAboveMm*MM;
    /* חור = ריק של יותר משורה וחצי (בקרה, קבוע). המתיחה: עד stretch.maxLines שורות, ועד stretch.maxPtPerGap נק' לכל גבול פסקה (מן הפרופיל) */
    /* פרומפט 104 (29.11.2026, מיכאל: "תשאיר את המרחב בין שורה לשורה אותו דבר בכל המקומות... תרכז את כל הרווח למטה"):
       stretch.maxLines=0 בפרופיל = אין שום מתיחה (חור, יחידות, סוף פרק), ו-"squeeze":false = אין דחיסה אנכית. הריק נשאר
       מעל קו התוס' או בתחתית הטור. הערכים 0 נקראים כ-0 (לא כברירת המחדל), כך שאפשר לחזור אחורה בשינוי מספר בפרופיל */
    function strV(v,d){return (v===undefined||v===null)?d:+v}
    var STR=prof.stretch||{},NLH=N.linePt*PT,LH=prof.body.linePt*PT,HOLE=1.5*LH,STRMAX=strV(STR.maxLines,1.5)*LH,STRETCH=strV(STR.maxPtPerGap,3)*PT,STRHOLE=strV(STR.maxPtPerGapHole,8)*PT;
    var NOSTR=STRMAX<=0||STRETCH<=0;R.uniformLines=NOSTR?1:0;
    var HFIX=QS.get('holefix')!=='0';
    /* 17.11.2026 (מיכאל: "רווחים לא נכונים בין שורה לשורה"): בלאוקמי גירסא כמעט כל שורה היא פסקה, ולכן מתיחה "בין
       גבולות הפסקאות" פיזרה רווח בין כל שתי שורות, ובכל טור במידה אחרת - רשת השורות לא הייתה אחידה. מעכשיו מותחים
       רק במקום שכבר יש בו הפסקה: לפני כותרת (ד"ה, נושא, חציצה, פתיחת פרק), לפני שורה עם "רווח לפני" (sp / b1-b4),
       ולפני תיבת משנה. טור שאין בו מקום כזה - הריק נשאר בתחתיתו, והשורות במרווח הרגיל */
    function brkRi(ri){var x=recs[ri];if(!x)return false;var h=String(x.html2||x.html||'');
      var cls=(h.match(/^\s*<div[^>]*class="([^"]*)"/)||[])[1]||'';
      if(/\b(dh|nose|hatz|perek-start|perek-range|gapm)\b/.test(cls)||(x.el&&x.el.classList&&x.el.classList.contains('gapm')))return true;
      if(/\b(dh|nose|hatz)\b/.test(x.kind||''))return true;
      var m=h.match(/<p class="([^"]*)"/);return !!(m&&/\b(sp|b[1-4])\b/.test(m[1]))}
    function nbBrk(r0,r1){var n=0;for(var q=r0+1;q<=r1;q++)if(brkRi(q))n++;return n}                    /* holefix=0: בלי פיצול ומתיחה, לבקרת לפני/אחרי בלבד */
    function noteIds(a,b){var s=[];for(var i=a;i<b;i++)for(var t=0;t<L[i].notes.length;t++)s.push(L[i].notes[t]);
      return s.sort(function(x,y){return ((byN[x]&&byN[x].dn)||0)-((byN[y]&&byN[y].dn)||0)||x-y})}

    /* ---- כללי השבירה ---- */
    function isForce(i){var l=L[i];
      return l.first&&(l.co||l.kind==='perek-range'||(l.kind==='perek-start'&&!(i>0&&L[i-1].kind==='perek-range')))}
    /* ה (14.10.2026): שורה בודדת שנותרה מקטע (עד הכותרת הבאה) אינה פותחת טור: קודם דחיסה זעירה בטור הקודם
       (עד 2 נקודות, בהזזה מדורגת של השורות - לא בכיווץ אותיות), ואם אינה מספיקה - שורה נוספת עוברת אל הטור הבא */
    var SQ=prof.squeeze===false?0:2*PT,SOFT=false;   /* פרומפט 104: squeeze:false - בלי דחיסה אנכית */   /* SOFT: כללי ב5 החדשים מוותרים כשבלעדיהם נשאר חור (חור גרוע מהם) */
    /* פרומפט 60 ב: כותרת = יחידת כותרת (HEADS) או פסקת כותרת בתוך יחידה (hb). isHS: השורה הראשונה של כותרת */
    function isH(l){return !!(HEADS[l.kind]||l.hb)}
    function isHS(l){return !!((l.first&&HEADS[l.kind])||(l.hb&&l.k===0))}
    function segLen(i){
      if(i>=L.length)return 0;
      /* פרומפט 16: כותרת שפותחת את הטור אינה "שורה בודדת". ד"ה של שורה אחת שאחריו מיד כותרת נושא נספר כאן כקטע של
         שורה אחת, והמנוע סירב לפתוח בו טור והחזיר את השבירה אל תוך תיבת המשנה: חור של שבע שורות (סוכה כו.) */
      if(HFIX&&isHS(L[i]))return 2;
      var c=0;
      for(var q=i;q<L.length;q++){if(q>i&&isHS(L[q]))break;c++;if(c>1)break}
      return c}
    function canBreak(i,noLone){
      if(i<=0||i>=L.length)return true;
      if(!noLone&&segLen(i)===1&&!(L[i-1].ri===L[i].ri&&L[i-1].block===L[i].block))return false;
      var a=L[i-1],b=L[i];
      if(a.ri===b.ri&&a.block===b.block){                  /* בתוך פסקה: שתי שורות לפחות מכל צד */
        return b.k>=prof.widowOrphan&&(b.n-b.k)>=prof.widowOrphan}
      /* ב5: בין שתי פסקאות של אותה יחידה (תיבת משנה, ערימה) - שתי שורות לפחות מכל צד, כמו בתוך פסקה */
      /* פרומפט 60 ג (17.11.2026): גם בכללים הרכים - שורה בודדת של יחידה לעולם אינה נשארת לבדה בראש טור או בסוף טור
         (סוכה ז.: "ג. צריכה אף צורת הפתח" גלשה לבדה). עד כאן SOFT ויתר על הכלל כדי לסגור חור */
      if(HFIX&&a.ri===b.ri){var ca=0,cb=0,ja=i-1,jb=i;while(ja>=0&&L[ja].ri===b.ri){ca++;ja--}while(jb<L.length&&L[jb].ri===b.ri){cb++;jb++}
        if(ca<prof.widowOrphan||cb<prof.widowOrphan)return false}
      if(b.kind==='hadran')return false;                    /* הדרן אינו נפתח טור */
      /* ב5 (5.11.2026): פסקה קצרה של שורה אחת (עד shortLineWords מילים, בלי תווית) שהיא המשך של הקטע אינה נשארת לבד
         בתחתית טור - היא יורדת עם ההמשך שלה. וכן תווית צד של שורה אחת שאחריה ממשיך אותו קטע בלי תווית */
      if(HFIX&&!SOFT&&a.n===1&&!HEADS[a.kind]&&!HEADS[b.kind]&&a.wc<=(prof.shortLineWords||2)&&!b.lbl)return false;
      /* כותרת אינה נפרדת מן התוכן שאחריה: שתי שורות תוכן לפחות אחריה באותו טור */
      var c=0,j=i-1;
      while(j>=0&&!isH(L[j])){c++;j--;if(c>=prof.keepAfterHeading)break}
      if(j>=0&&isH(L[j])&&c<prof.keepAfterHeading)return false;
      /* בתוך תוכן: כבר בדקנו; בין יחידות מותר */
      return true}

    /* ---- מילוי טורים ---- */
    var cols=[],i=0,carry=null;
    function fillCol(i,cap,noLone){
      var y0=L[i].y0,best=-1,j=i,ids=[];
      while(j<L.length){
        if(j>i&&isForce(j))break;
        var nids=ids.concat(L[j].notes);
        var nf=(nids.length||carry)?fnSpec(specOf(nids.slice().sort(function(x,y){return ((byN[x]&&byN[x].dn)||0)-((byN[y]&&byN[y].dn)||0)||x-y}),carry,null)):null;
        var fh=nf?nf.h+GAP:0;
        var th=L[j].y1-y0;
        if(th+fh>cap+0.5)break;
        ids=nids;j++;
        if(j>=L.length||(canBreak(j,noLone)&&!isForce(j)))best=j;
        else if(j<L.length&&isForce(j))best=j}
      return {best:best,j:j}}
    /* גובה הטור בפועל: טקסט, ומעליו הערות (כולל המשך שעבר אליו) */
    function colUsed(s,e,split){
      var sp=specOf(noteIds(s,e),carry,split),fb=sp.length?fnSpec(sp):null;
      return (L[e-1].y1-L[s].y0)+(fb?fb.h+GAP:0)}
    /* פרומפט 16: פיצול ההערה האחרונה של הטור. השורות המפנות נשארות במקומן, וההערה מתחילה כאן וממשיכה בראש
       אזור ההערות של הטור הבא. תנאים: שתי שורות לפחות מן ההערה בכל צד, שבירה חוקית בסוף הטור (כולל איסור שורה
       בודדת בראש טור), ויתרה שאינה בולעת את הטור הבא. מחזיר את נקודת השבירה הרחוקה ביותר שעומדת בכל אלה */
    function trySplit(i,cap){
      var res=null;
      for(var jj=i;jj<L.length;jj++){
        if(jj>i&&isForce(jj))break;
        var e=jj+1;if(e>=L.length)break;
        var th=L[jj].y1-L[i].y0,ids=noteIds(i,e);
        if(!ids.length){if(th>cap+0.5)break;continue}
        var avail=cap-th-GAP-1;if(avail<2*NLH)break;                     /* פיקסל אחד של ביטחון: בלוק ההערות לעולם אינו נוגע בטקסט */
        if(fnSpec(specOf(ids,carry,null)).h<=avail)continue;          /* נכנסת שלמה: אין צורך בפיצול כאן */
        var n=ids[ids.length-1],nw=noteWords(n),lo=1,hi=nw.w.length-1,k=0;
        while(lo<=hi){var mid=(lo+hi)>>1;
          if(fnSpec(specOf(ids,carry,{n:n,k:mid})).h<=avail){k=mid;lo=mid+1}else hi=mid-1}
        while(k>0&&!nw.ok[k-1])k--;
        if(k<1)break;
        var bx=fnSpec(specOf(ids,carry,{n:n,k:k}));
        if(bx.h>avail)break;
        if(bx.parts[bx.parts.length-1]/NLH<1.8)break;                     /* פחות משתי שורות בטור הראשון */
        var rl=remLines(n,k);
        if(rl<1.8)continue;                                                  /* פחות משתי שורות עוברות */
        if(rl*NLH>0.45*cap)break;
        if(canBreak(e,false))res={e:e,split:{n:n,k:k}}}
      return res}
    /* פרומפט 84 ג (22.11.2026, מיכאל: "עדיף עשרת מונים"): קו התוס' בגובה אחד בשני הטורים. עד כאן כל טור מילא את עצמו עם ההערות
       שלו, ואזור ההערות של כל טור היה בגובה אחר (תענית עמוד 1: בטור השמאלי חור לבן של כחמש שורות מעל התוס'). מעכשיו, בעמוד
       שיש בו תוס' (שני טורים): כל ההערות של העמוד הן מאגר אחד שזורם בארבעת טורי ההערות ברצף ומתחלק שווה ככל האפשר בין שני
       הטורים (הערה יכולה לעבור באמצעה מן הטור הימני לשמאלי, שתי שורות לפחות בכל צד). אזור ההערות מתחיל באותו גובה בשני
       הטורים, הטקסט זורם מן הטור הימני לשמאלי, ונקודת המעבר נקבעת כך ששני הטורים נגמרים מעל הקו. כל הערה באותו עמוד שבו
       הסימן שלה. עמוד שאין בו פריסה כזאת (הערות ארוכות מאוד, כללי עימוד) - חוזר לדרך הקודמת ונרשם (R.poolFallback).
       סוף פרק וסוף הטווח - האיזון הקיים (balanceTo), שבו ההערות של שני הטורים כבר צמודות מתחת לרצועה באותו גובה.
       QS pool=0 - בלי (לבדיקה) */
    var POOL=HFIX&&withTos&&prof.cols===2&&QS.get('pool')!=='0';
    /* פרומפט 86 המשך (סוכה פרק ב: כ-30 תוס' בעמוד, כ-12 שניות לעמוד): גיזום חיפוש החיתוך בתוך הערה, באותו פלט.
       חיתוך בתוך הערה j נותן גובה שאינו קטן מ-max(גובה ההערות שלפניה, גובה ההערות שאחריה) - שתיהן תת-קבוצה של שני
       הצדדים. U = הטוב שבחיתוכים בין הערות שלמות (כולם נבדקים ממילא). הערה שהחסם שלה גבוה מ-U בשתי שורות הערה ויותר
       אינה יכולה להיבחר ולא להכריע שוויון (כלל השוויון הוא עד חצי פיקסל), ולכן החיפוש בתוכה מדולג. psprune=0 - בלי גיזום;
       psverify=1 - מחשב גם בלי גיזום ומשווה (R.psVerify) */
    var PSPR=QS.get('psprune')!=='0',PSV=QS.get('psverify')==='1';
    function poolSplit(ids){
      if(!PSV)return poolSplit0(ids,PSPR);
      var a=poolSplit0(ids,true),b=poolSplit0(ids,false),V=R.psVerify||(R.psVerify={n:0,bad:0,ex:[]});V.n++;
      var ka=a?JSON.stringify([a.h,a.s1,a.s2]):'',kb=b?JSON.stringify([b.h,b.s1,b.s2]):'';
      if(ka!==kb){V.bad++;if(V.ex.length<5)V.ex.push({ids:ids.join(','),a:ka.slice(0,300),b:kb.slice(0,300)})}
      return b}
    function poolSplit0(ids,prune){
      if(!ids.length)return {h:0,s1:[],s2:[]};
      var best=null,skip=null;
      if(prune&&ids.length>2){
        var Hp=[],Hs=[],U=Infinity,nI=ids.length;
        for(var j0=0;j0<=nI;j0++){Hp[j0]=j0?fnSpec(specOf(ids.slice(0,j0),null,null)).h:0;Hs[j0]=j0<nI?fnSpec(specOf(ids.slice(j0),null,null)).h:0;
          U=Math.min(U,Math.max(Hp[j0],Hs[j0]))}
        skip=[];var thr=U+2*NLH;
        for(var j1=0;j1<nI;j1++)if(Math.max(Hp[j1],Hs[j1+1])>thr){skip[j1]=1;R.psSkip=(R.psSkip||0)+1}}
      function ev(s1,s2,cut){var a=s1.length?fnSpec(s1):null,b=s2.length?fnSpec(s2):null,h1=a?a.h:0,h2=b?b.h:0;
        /* הערה שעוברת באמצעה: שתי שורות לפחות בכל צד */
        if(cut&&((a&&a.parts[a.parts.length-1]/NLH<1.8)||(b&&b.parts[0]/NLH<1.8)))return null;
        var o={h:Math.max(h1,h2),d:Math.abs(h1-h2),s1:s1,s2:s2,h1:h1,h2:h2};
        if(!best||o.h<best.h-0.5||(Math.abs(o.h-best.h)<=0.5&&h1>=h2&&best.h1<best.h2))best=o;return o}
      for(var j=0;j<=ids.length;j++){
        ev(specOf(ids.slice(0,j),null,null),specOf(ids.slice(j),null,null),false);
        if(j===ids.length)break;
        if(skip&&skip[j])continue;
        var n=ids[j],nw=noteWords(n),lo=1,hi=nw.w.length-1;
        while(lo<=hi){var mid=(lo+hi)>>1,k=mid;while(k>0&&!nw.ok[k-1])k--;if(k<1){lo=mid+1;continue}
          var s1=specOf(ids.slice(0,j+1),null,{n:n,k:k}),s2=specOf(ids.slice(j+1),{n:n,k:k},null);
          var a=fnSpec(s1).h,b=fnSpec(s2).h;ev(s1,s2,true);
          if(a<b)lo=mid+1;else hi=mid-1}}
      return best}
    var DBGPP=QS.get('dbgpp')?(R.dbgpp=[]):null,BALMID=QS.get('balmid')!=='0',TOLQ=Math.max(0,SQ-1.5);   /* TOLQ: עד כמה הטור יכול לחרוג ולהידחס (yS מתחיל פיקסל מעל) */
    /* פרומפט 85 (23.11.2026): חור לבן מעל קו התוס'. עד כאן הטור הימני מולא עד הקו והשמאלי קיבל את השארית, וכשהשורה הבאה מביאה
       איתה תוס' (שמורידות את הקו בשני הטורים) היא אינה נכנסת, וכל הריק נשאר בטור השמאלי (תענית ב.: כחמש שורות). מעכשיו נקודת המעבר
       בין הטורים נבחרת כך שהריק מתחלק בין שני הטורים (הריק הגדול מבין השניים קטן ככל האפשר; בשוויון - הימני הגבוה, כמו בוילנא),
       והמתיחה האנכית שבכל טור ממלאת את חלקו. רק שבירה חוקית, בלי לשבור שורות ובלי לנתק כותרת */
    /* כמה ריק המתיחה יכולה למלא בטור: עד STRHOLE לכל גבול, ולא יותר מ-STRMAX (שלוש שורות) בטור */
    function strCap(r0,r1){return Math.min(STRMAX,nbBrk(r0,r1)*STRHOLE+(r1-r0)*STRETCH)}
    function balMid(s,e,cap,m0){
      var best=m0,bs=null;
      for(var q=s+1;q<e;q++){if(isForce(q)||!canBreak(q,true))continue;
        var r=L[q-1].y1-L[s].y0,l=L[e-1].y1-L[q].y0;if(r>cap+TOLQ+0.5||l>cap+TOLQ+0.5)continue;
        /* הריק שיישאר אחרי המתיחה (עד STRHOLE לכל גבול פסקאות שבטור) קובע; אחריו - הריק הגולמי */
        var rr=Math.max(0,cap-r-strCap(L[s].ri,L[q-1].ri)),rl=Math.max(0,cap-l-strCap(L[q].ri,L[e-1].ri));
        var sc=10*Math.max(rr,rl)+Math.max(cap-r,cap-l)+(r<l?0.25*LH:0);
        if(bs===null||sc<bs-0.5){bs=sc;best=q}}
      return best}
    /* פרומפט 85: רווח הקו בטור של מאגר הערות (בעמוד "צפוף" - חצי, כמו בסוף פרק) */
    function cGap(c){return c&&c.ptight?fnGap(true):GAP}
    function ppResid(i,g){var m=g.m,e=g.e,cap=g.capT;
      var r=Math.max(0,cap-(L[m-1].y1-L[i].y0)-strCap(L[i].ri,L[m-1].ri)),l=Math.max(0,cap-(L[e-1].y1-L[m].y0)-strCap(L[m].ri,L[e-1].ri));
      return Math.max(r,l)}
    function pagePair(i){
      var g1=pagePair1(i,GAP);
      /* פרומפט 85: נשאר ריק של יותר משורה גם אחרי החלוקה והמתיחה - מנסים שוב ברווח קו מצומצם (חצי, כמו fnGap בסוף פרק),
         כדי שהשורות הבאות ייכנסו לחור. רק כשהעמוד מקבל יותר שורות */
      if(g1&&BALMID&&g1.e<L.length&&!isForce(g1.e)&&ppResid(i,g1)>LH){var g2=pagePair1(i,fnGap(true));
        if(g2&&g2.e>g1.e){g2.tight=1;R.poolTight=(R.poolTight||0)+1;return g2}}
      return g1}
    /* פרומפט 86 המשך: pagePair1 חישב את פיצול ההערות (poolSplit) לכל סוף-עמוד אפשרי e, מן הקצר אל הארוך, אף שרק
       ההצלחה האחרונה לפני העצירה נשמרת. באותו פלט: (1) מוצאים בזול את ה-e הראשון שבו העצירה "capT<6 שורות" אפשרית -
       חסם עליון לגובה המאגר (חיתוך אחד בין הערות שלמות סמוך לאמצע; poolSplit אינו בוחר גבוה ממנו ביותר מפיקסל).
       לפניו אין עצירה, ולכן (2) מחשבים בדיוק מן ה-e הזה והלאה, כמו קודם (כולל העצירה), ו(3) רק אם לא נמצאה שם
       הצלחה - יורדים ממנו אחורה עד ההצלחה הראשונה. ppfast=0 - הדרך הקודמת; ppverify=1 - שתיהן ומשווה (R.ppVerify) */
    var PPF=QS.get('ppfast')!=='0',PPV=QS.get('ppverify')==='1';
    function pagePair1(i,GAPp){
      if(DBGPP||!(PPF||PPV))return pagePair1Full(i,GAPp);
      if(!PPV)return pagePair1Fast(i,GAPp);
      var a=pagePair1Fast(i,GAPp),b=pagePair1Full(i,GAPp),V=R.ppVerify||(R.ppVerify={n:0,bad:0,ex:[]});V.n++;
      function kf(g){return g?JSON.stringify([g.m,g.e,g.capT,g.ps.h,g.ps.s1,g.ps.s2]):''}
      if(kf(a)!==kf(b)){V.bad++;if(V.ex.length<5)V.ex.push({i:i,a:kf(a).slice(0,200),b:kf(b).slice(0,200)})}
      return b}
    function psUB(ids){
      if(!ids.length)return 0;
      var W=0,c=0,j=0,ws=ids.map(function(n){var w=noteWords(n).w.length;W+=w;return w});
      while(j<ids.length&&c+ws[j]<=W/2){c+=ws[j];j++}
      function hs(a,b){return a<b?fnSpec(specOf(ids.slice(a,b),null,null)).h:0}
      var u=Math.max(hs(0,j),hs(j,ids.length));
      if(j<ids.length)u=Math.min(u,Math.max(hs(0,j+1),hs(j+1,ids.length)));
      return u}
    function pagePair1Fast(i,GAPp){
      if(!POOL||carry||i>=L.length)return null;
      var es=[];
      for(var e=i+2;e<=L.length;e++){
        if(e<L.length&&e>i+1&&isForce(e-1)&&e-1>i)break;
        if(L[e-1].y1-L[i].y0>2*A)break;
        if(e>=L.length||isForce(e)||canBreak(e,true))es.push(e)}
      var thr=A-GAPp-6*LH,s0=es.length;
      for(var x=0;x<es.length;x++)if(psUB(noteIds(i,es[x]))+1.5>=thr){s0=x;break}
      var memo={};
      function tryE(e){
        /* כמו בדרך הקודמת: בלי הערות כלל - ps אינו מחושב (lastIds מתחיל ריק), והסוף הזה אינו נבחר */
        var ids=noteIds(i,e);if(!ids.length)return {};
        var key=ids.join(','),ps=memo[key]||(memo[key]=poolSplit(ids));
        if(!ps)return {};
        var capT=A-(ps.h?ps.h+GAPp:0);
        if(capT<6*LH)return {brk:1};
        var m=-1,tolT=BALMID?TOLQ:0;
        for(var q=i+1;q<e;q++){if(L[q-1].y1-L[i].y0>capT+tolT+0.5)break;if(!isForce(q)&&canBreak(q,true))m=q}
        if(m<0)return {};
        if(L[e-1].y1-L[m].y0>capT+tolT+0.5)return {};
        return {got:{m:m,e:e,ps:ps,capT:capT}}}
      var got=null;
      for(var x2=s0;x2<es.length;x2++){var r=tryE(es[x2]);if(r.brk)break;if(r.got)got=r.got}
      if(!got)for(var x3=s0-1;x3>=0;x3--){var r3=tryE(es[x3]);if(r3.got){got=r3.got;break}}
      R.ppFast=(R.ppFast||0)+1;
      return ppFinish(i,got)}
    function ppFinish(i,got){
      if(got&&BALMID){var m2=balMid(i,got.e,got.capT,got.m);if(m2!==got.m){got.m=m2;R.balMid=(R.balMid||0)+1}}
      if(got&&!got.ps.s1.length&&got.ps.s2.length)got=null;
      return got}
    function pagePair1Full(i,GAPp){
      if(!POOL||carry||i>=L.length)return null;
      var got=null,lastIds='',ps=null;
      for(var e=i+2;e<=L.length;e++){
        if(e<L.length&&e>i+1&&isForce(e-1)&&e-1>i)break;
        if(L[e-1].y1-L[i].y0>2*A)break;
        var legalE=e>=L.length||isForce(e)||canBreak(e,true);
        if(!legalE)continue;
        var ids=noteIds(i,e),key=ids.join(',');
        if(key!==lastIds){ps=poolSplit(ids);lastIds=key}
        if(!ps)continue;
        var capT=A-(ps.h?ps.h+GAPp:0);
        if(capT<6*LH)break;
        var m=-1;
        var tolT=BALMID?TOLQ:0;   /* פרומפט 85: חריגה של עד SQ (2 נק') נבלעת בדחיסה הקיימת של רווחי הפסקאות (colGeom, overSq) */
        for(var q=i+1;q<e;q++){if(L[q-1].y1-L[i].y0>capT+tolT+0.5)break;if(!isForce(q)&&canBreak(q,true))m=q}
        if(DBGPP)DBGPP.push({i:i,e:e,daf:L[e-1].daf,kind:L[e-1].kind,psh:+(ps.h/LH).toFixed(2),capT:+(capT/LH).toFixed(2),m:m,left:m<0?null:+((L[e-1].y1-L[m].y0)/LH).toFixed(2),right:m<0?null:+((L[m-1].y1-L[i].y0)/LH).toFixed(2),ok:m>=0&&L[e-1].y1-L[m].y0<=capT+0.5});
        if(m<0)continue;
        if(L[e-1].y1-L[m].y0>capT+tolT+0.5)continue;
        got={m:m,e:e,ps:ps,capT:capT}}
      return ppFinish(i,got)}
    /* פרומפט 86: פס ההתקדמות בעימוד - "מעמד: עמוד N מתוך כ-M". M הוא אומדן: גובה הטקסט שנמדד, ועוד חלק ההערות (כשיש תוס') */
    await fnCacheLoad();
    var PGEST=Math.max(1,Math.round((L.length?L[L.length-1].y1-L[0].y0:0)*(withTos?1.45:1.04)/(A*(prof.cols||1)))),lastPgShown=-1;
    while(i<L.length){
      var pgNow=Math.floor(cols.length/(prof.cols||1))+1;
      if(pgNow!==lastPgShown){lastPgShown=pgNow;var pgOf=Math.max(PGEST,pgNow);
        prnProg('מעמד: עמוד '+pgNow+' מתוך כ-'+pgOf,0.58+0.34*Math.min(1,(i/L.length)));await yieldUI()}
      /* פרומפט 84 ג: עמוד חדש (הטור הימני) - קודם הפריסה של עמוד שלם עם מאגר הערות אחד */
      var pp2=null;
      /* פרומפט 101: פרוסות קצרות - חישוב העמוד נעצר אחרי YBUDGET אלפיות (רק בין מדידות), הדפדפן מגיב, והחישוב חוזר
         על אותו עמוד: כל מדידה שכבר נעשתה במטמון, ולכן התוצאה זהה */
      if(POOL&&cols.length%2===0)for(;;){YB=performance.now();YON=true;try{pp2=pagePair(i);YON=false;break}catch(ex){YON=false;if(ex!==YIELDX)throw ex;R.ySlices=(R.ySlices||0)+1;await yieldUI()}}
      if(POOL&&cols.length%2===0&&noteIds(i,Math.min(L.length,i+1)).length>=0){
        if(pp2&&noteIds(i,pp2.e).length){var H=pp2.ps.h;
          cols.push({s:i,e:pp2.m,notes:noteIds(i,pp2.m),sq:0,carry:null,split:null,why:'',pspec:pp2.ps.s1,pH:H,pall:noteIds(i,pp2.e),ptight:pp2.tight||0});
          cols.push({s:pp2.m,e:pp2.e,notes:noteIds(pp2.m,pp2.e),sq:0,carry:null,split:null,why:'',pspec:pp2.ps.s2,pH:H,pall:noteIds(i,pp2.e),ptight:pp2.tight||0});
          R.pooled=(R.pooled||0)+1;i=pp2.e;carry=null;
          if(i<L.length&&isForce(i)){if(balanceTo(i))carry=null}
          continue}
        else if(i<L.length&&noteIds(i,Math.min(L.length,i+80)).length)R.poolFallback=(R.poolFallback||0)+1}
      var r1=fillCol(i,A,true),best=r1.best,j=r1.j,sq=0,split=null;
      if(best>i&&best<L.length&&segLen(best)===1&&!(L[best-1].ri===L[best].ri&&L[best-1].block===L[best].block)){
        var r2=fillCol(i,A+SQ,true);
        if(r2.best>best&&(r2.best>=L.length||segLen(r2.best)!==1)){
          best=r2.best;j=r2.j;
          sq=Math.max(0,Math.min(SQ,colUsed(i,best,null)-A));R.squeezed=(R.squeezed||0)+1}
        else{var r3=fillCol(i,A,false);if(r3.best>i){best=r3.best;j=r3.j;R.loneMoved=(R.loneMoved||0)+1}}}
      if(best<=i){                                          /* אין שבירה חוקית: מה שנכנס, ולכל הפחות שורה */
        best=Math.max(j,i+1);
        if(best<L.length)R.issues.push({type:'שבירה לא חוקית',daf:L[best].daf,detail:'לא נמצאה נקודת שבירה תקינה בטור'})}
      /* פרומפט 16: נשאר חור של יותר משורה וחצי (ולא בסוף פרק) - מנסים לפצל את ההערה האחרונה */
      if(HFIX&&!sq&&best<L.length&&!isForce(best)&&A-colUsed(i,best,null)>HOLE){
        var ts=trySplit(i,A);
        if(ts&&ts.e>best){best=ts.e;split=ts.split;R.splits=(R.splits||0)+1}}
      if(HFIX&&!sq&&!split&&best<L.length&&!isForce(best)&&A-colUsed(i,best,null)>HOLE){
        SOFT=true;var rs=fillCol(i,A,true);SOFT=false;
        if(rs.best>best){best=rs.best;j=rs.j;R.softBreaks=(R.softBreaks||0)+1}
        /* פרומפט 60 ג: נשאר חור כי שורה בודדת אינה נשארת לבדה - דחיסת רווחים אנכיים עד 2 נקודות (כמו SQ) כדי שתיכנס */
        else{var rq=fillCol(i,A+SQ,true);
          if(rq.best>best&&colUsed(i,rq.best,null)<=A+SQ+0.5){best=rq.best;j=rq.j;sq=Math.max(0,Math.min(SQ,colUsed(i,best,null)-A));R.squeezed=(R.squeezed||0)+1;R.loneSq=(R.loneSq||0)+1}}}
      /* הסיבה לחור שנשאר (לבקרה): השורה הבאה אינה נכנסת בגלל ההערות שלה, או שכלל עימוד אוסר לשבור כאן */
      var why='';
      if(best<L.length&&!isForce(best)){
        var nx=colUsed(i,best+1,null);
        why=nx<=A+0.5?'כלל עימוד (כותרת עם שתי שורות אחריה, יתומה/אלמנה, שורה בודדת או הדרן)':
          ((L[best].y1-L[i].y0)<=A?'ההערות של השורה הבאה אינן נכנסות':'השורה הבאה עצמה אינה נכנסת')}
      var cn=noteIds(i,best);
      cols.push({s:i,e:best,notes:cn,sq:sq,carry:carry,split:split,why:why});
      carry=split?{n:split.n,k:split.k}:null;
      i=best;
      /* 16.11.2026 (פרומפט 48, תיקון 2): סוף כל פרק מאוזן, כמו סוף הטווח: שני הטורים של העמוד האחרון של הפרק בגובה
         קרוב ככל האפשר, והפרק הבא נפתח בעמוד חדש בטור הימני */
      /* פרומפט 72 (20.11.2026): גם כשהטור האחרון פיצל הערה - האיזון מחשב מחדש בהערות שלמות, ואם הצליח אין המשך */
      if(prof.cols===2&&i<L.length&&isForce(i)){if(balanceTo(i))carry=null}}
    /* פרומפט 72 (20.11.2026, תענית סוף פרק א): סוף פרק מאוזן לפי הטקסט בלבד. עד כאן האיזון השווה טקסט והערות יחד,
       וההערות ישבו בתחתית העמוד: טור עם הרבה תוס' נגמר גבוה, השני נמוך, ומתחת חלל לבן עד ההערות. עכשיו:
       א. שני טורי הטקסט בגובה קרוב ככל האפשר (טקסט בלבד).
       ב. שורת "הדרן עלך" יוצאת מן הטור לרצועה ברוחב שני הטורים, ממורכזת, מתחת לטקסט.
       ג. אזור ההערות של שני הטורים צמוד מתחת לרצועה (רווח קבוע GAP), לא בתחתית העמוד.
       ד. אם אין חלוקה שנכנסת בעמוד - מעבירים את סוף הפרק לעמוד הבא (הטור השמאלי בעמוד הנוכחי מתקצר), ורק אם גם זה נכשל - תקלה גלויה.
       כל ויתור נרשם ב-R.issues ועוצר את המסירה (לא רק R.balDbg). */
    function hadStart(end){var h=end;while(h>0&&L[h-1].kind==='hadran')h--;return h}
    /* tight: כשחסר עד כשורה - הרווח מעל הרצועה ומעל ההערות מצטמצם (0.2 שורה, חצי GAP) כדי שסוף הפרק ייכנס בעמוד */
    function hadGap(tight){return (tight?0.2:0.5)*LH}
    function fnGap(tight){return tight?GAP*0.5:GAP}
    function hadH(hs,end,tight){return hs<end?(L[end-1].y1-L[hs].y0)+hadGap(tight):0}
    function pairFit(s0,a1,hs,end,cr0,tight){
      var t1=L[a1-1].y1-L[s0].y0,t2=L[hs-1].y1-L[a1].y0;
      var sp1=specOf(noteIds(s0,a1),cr0,null),sp2=specOf(noteIds(a1,hs),null,null);
      var n1=sp1.length?fnSpec(sp1).h:0,n2=sp2.length?fnSpec(sp2).h:0,nm=Math.max(n1,n2);
      var tot=Math.max(t1,t2)+hadH(hs,end,tight)+(nm?fnGap(tight)+nm:0);
      return {t1:t1,t2:t2,n1:n1,n2:n2,tot:tot,ok:tot<=A+0.5,gap:Math.abs(t1-t2)}}
    /* החלוקה הטובה ביותר של s0..hs לשני טורים: קודם בכללים המלאים, ואם ההפרש מעל שתי שורות - גם בכללים הרכים */
    function bestPair(s0,hs,end,cr0,tight){
      var best=null;
      for(var pass=0;pass<2;pass++){if(pass===1){if(best&&best.gap<=2*LH)break;SOFT=true}
        for(var a1=s0+1;a1<hs;a1++){
          if(isForce(a1)||!canBreak(a1,true))continue;
          var m=pairFit(s0,a1,hs,end,cr0,tight);if(!m.ok)continue;m.tight=!!tight;
          /* ההפרש קובע; בשוויון (עד חצי שורה) - הטור הימני הגבוה, כמו בוילנא */
          var sc=m.gap+(m.t1<m.t2?0.5*LH:0);
          if(!best||sc<best.sc-0.5){m.a1=a1;m.sc=sc;best=m}}
        SOFT=false}
      return best}
    /* פריסה על שני עמודים מ-P: העמוד הראשון מלא (הטור השמאלי מתקצר עד maxShort), והשני מאוזן ובו minLines שורות לפחות */
    function twoPage(P,crP,hs,end,maxShort,minLines){
      for(var capR=A;capR>=A-maxShort-0.5;capR-=LH/2){
        carry=crP;var r1=fillCol(P,capR,true).best;carry=null;
        if(r1<=P||r1>=hs)continue;
        for(var capL=A;capL>=A-maxShort-0.5;capL-=LH/2){
          var r2=fillCol(r1,capL,true).best;
          if(r2<=r1||r2>=hs||hs-r2<minLines)continue;
          /* פרומפט 84 ג: גם העמוד שלפני סוף הפרק - קו התוס' בגובה אחד (מאגר הערות): רק חלוקה ששני טוריה נכנסים מעל קו משותף */
          if(POOL&&!crP){var idsT=noteIds(P,r2);if(idsT.length){var psT=poolSplit(idsT),capT2=A-psT.h-GAP;
            if(!psT.s1.length||L[r1-1].y1-L[P].y0>capT2+0.5||L[r2-1].y1-L[r1].y0>capT2+0.5)continue}}
          var bq=bestPair(r2,hs,end,null);
          if(bq&&bq.gap<=2*LH){carry=null;return {r1:r1,r2:r2,bp:bq}}}}
      carry=null;return null}
    function twoPagePool(P,hs,end,minLines,loose){
      var best=null;
      for(var e=P+2;e<=hs-minLines;e++){
        if(L[e-1].y1-L[P].y0>2*A)break;
        if(isForce(e)||!canBreak(e,true))continue;
        var ids=noteIds(P,e);if(!ids.length)continue;
        var ps=poolSplit(ids);if(!ps||(!ps.s1.length&&ps.s2.length))continue;
        var capT=A-(ps.h+GAP);if(capT<6*LH)break;
        var m=balMid(P,e,capT,-1);if(m<0){if(DBGPP)(R.tpdbg=R.tpdbg||[]).push({P:P,e:e,nom:1,cap:+(capT/LH).toFixed(2)});continue}
        var bq=bestPair(e,hs,end,null);if(!bq||bq.gap>2*LH){if(DBGPP)(R.tpdbg=R.tpdbg||[]).push({P:P,e:e,nobq:1});continue}
        var rs=ppResid(P,{m:m,e:e,capT:capT});if(DBGPP)(R.tpdbg=R.tpdbg||[]).push({P:P,e:e,m:m,rs:+(rs/LH).toFixed(2),cap:+(capT/LH).toFixed(2),r:+((L[m-1].y1-L[P].y0)/LH).toFixed(2),l:+((L[e-1].y1-L[m].y0)/LH).toFixed(2),bq:+(bq.gap/LH).toFixed(2)});if(rs>LH&&!loose)continue;   /* רק עמוד שמתמלא עד הקו; אחרת - הדרך הקודמת (loose: הטוב ביותר, לפני הקיצור הגדול) */
        if(!best||rs<best.rs-0.5||(Math.abs(rs-best.rs)<=0.5&&e>best.r2))best={r1:m,r2:e,bp:bq,rs:rs}}
      return best}
    function balanceTo(end){
      var k=cols.length-1,k0=k%2===0?k:k-1,c0=cols[k0];
      R.balDbg=R.balDbg||[];
      if(!c0)return false;
      var s0=c0.s,cr0=c0.carry,hs=hadStart(end),daf=L[end-1].daf,had=hs<end?{s:hs,e:end}:null;
      function put2(at,s,cr,bp){cols.length=at;
        cols.push({s:s,e:bp.a1,notes:noteIds(s,bp.a1),sq:0,carry:cr,split:null,why:'',bal:1,had:had,tight:bp.tight});
        cols.push({s:bp.a1,e:hs,notes:noteIds(bp.a1,hs),sq:0,carry:null,split:null,why:'',bal:1,tight:bp.tight})}
      function put4(at,s,cr,t){cols.length=at;
        cols.push({s:s,e:t.r1,notes:noteIds(s,t.r1),sq:0,carry:cr,split:null,why:''});
        cols.push({s:t.r1,e:t.r2,notes:noteIds(t.r1,t.r2),sq:0,carry:null,split:null,why:'סוף הפרק עבר לעמוד הבא כדי להתאזן',pre:1});
        put2(at+2,t.r2,null,t.bp)}
      /* א. העמוד הנוכחי */
      var bp=hs>s0+1?bestPair(s0,hs,end,cr0):null;
      if(!bp&&hs>s0+1){bp=bestPair(s0,hs,end,cr0,true);if(bp)R.balDbg.push({daf:daf,why:'tight'})}
      if(bp&&bp.gap<=2*LH){put2(k0,s0,cr0,bp);R.perekBalanced=(R.perekBalanced||0)+1;return true}
      /* ב. העמוד הקודם: כל סוף הפרק נכנס בעמוד אחד מאוזן (מושכים אחורה), או פריסה על שני עמודים שבה העמוד האחרון אינו
         שורות בודדות. רק כשהעמוד הקודם אינו מפצל הערה לעמוד הזה ואינו נדחס */
      var pp=k0>=2?cols[k0-2]:null,okP=pp&&!pp.split&&!cols[k0-1].split&&!cols[k0-1].sq&&!pp.sq;
      if(okP){for(var q=pp.s+1;q<=s0;q++)if(isForce(q)){okP=false;break}}
      if(okP){var bb=bestPair(pp.s,hs,end,pp.carry);
        if(bb&&bb.gap<=2*LH){put2(k0-2,pp.s,pp.carry,bb);R.balDbg.push({daf:daf,why:'pulled'});R.perekBalanced=(R.perekBalanced||0)+1;R.perekPulled=(R.perekPulled||0)+1;return true}}
      /* ג. שני עמודים: קודם בקיצור של עד שלוש שורות (המתיחה ממלאת אותו), ורק אחר כך קיצור גדול יותר (נרשם כחור) */
      /* 21.11.2026 (שבת קי., קכה.): קיצור של עד 40% מהטור השאיר חור של עשר שורות באמצע העמוד. מעכשיו: עד שש שורות (המתיחה
         ממלאת את רובן); אם לא - איזון בעמוד הנוכחי כשההפרש בו עד ארבע שורות; ורק אחרי זה הקיצור הגדול */
      /* פרומפט 85: בעמוד עם תוס' - העמוד שלפני סוף הפרק נקבע כמו כל עמוד של מאגר הערות (קו משותף, הריק מתחלק בין הטורים
         והמתיחה ממלאת), ולא בקיצור הטורים מגובה הנטו: עד כאן הקיצור נמדד מן הנטו ולא מן הקו, ונשאר חור לבן מעל התוס' */
      if(POOL&&BALMID&&hs-s0>=6&&!cr0){var tq=twoPagePool(s0,hs,end,6);
        if(tq){put4(k0,s0,cr0,tq);R.balDbg.push({daf:daf,why:'moved-pool'});R.perekBalanced=(R.perekBalanced||0)+1;R.perekMoved=(R.perekMoved||0)+1;return true}}
      if(POOL&&BALMID&&okP&&!pp.carry&&hs-pp.s>=6){var tq2=twoPagePool(pp.s,hs,end,6);
        if(tq2){put4(k0-2,pp.s,pp.carry,tq2);R.balDbg.push({daf:daf,why:'moved-prev-pool'});R.perekBalanced=(R.perekBalanced||0)+1;R.perekMoved=(R.perekMoved||0)+1;return true}}
      var lim=[3*LH,6*LH,0.4*A];
      for(var li=0;li<lim.length;li++){
        if(li===2&&bp&&bp.gap<=4*LH)break;
        /* פרומפט 85: לפני הקיצור הגדול (עד 40% מהטור, חור גדול מעל התוס') - העמוד שלפני סוף הפרק כמאגר הערות, בחלוקה שהריק בה הקטן ביותר */
        if(li===2&&POOL&&BALMID){var tl=!cr0&&hs-s0>=6?twoPagePool(s0,hs,end,6,true):null,tl2=okP&&!pp.carry&&hs-pp.s>=6?twoPagePool(pp.s,hs,end,6,true):null;
          if(tl&&(!tl2||tl.rs<=tl2.rs)){put4(k0,s0,cr0,tl);R.balDbg.push({daf:daf,why:'moved-pool-loose',rs:+(tl.rs/LH).toFixed(1)});R.perekBalanced=(R.perekBalanced||0)+1;R.perekMoved=(R.perekMoved||0)+1;return true}
          if(tl2){put4(k0-2,pp.s,pp.carry,tl2);R.balDbg.push({daf:daf,why:'moved-prev-pool-loose',rs:+(tl2.rs/LH).toFixed(1)});R.perekBalanced=(R.perekBalanced||0)+1;R.perekMoved=(R.perekMoved||0)+1;return true}}
        var t=hs-s0>=6?twoPage(s0,cr0,hs,end,lim[li],6):null;
        if(t){put4(k0,s0,cr0,t);R.balDbg.push({daf:daf,why:'moved',short:li});R.perekBalanced=(R.perekBalanced||0)+1;R.perekMoved=(R.perekMoved||0)+1;return true}
        if(okP){t=twoPage(pp.s,pp.carry,hs,end,lim[li],6);
          if(t){put4(k0-2,pp.s,pp.carry,t);R.balDbg.push({daf:daf,why:'moved-prev',short:li});R.perekBalanced=(R.perekBalanced||0)+1;R.perekMoved=(R.perekMoved||0)+1;return true}}}
      /* ד. אין טוב מזה: החלוקה הטובה ביותר בעמוד הנוכחי, גם אם ההפרש גדול (הבודק מסמן ועוצר את המסירה) */
      if(bp){put2(k0,s0,cr0,bp);R.balDbg.push({daf:daf,why:'gap',gap:+(bp.gap/LH).toFixed(1)});R.perekBalanced=(R.perekBalanced||0)+1;return true}
      R.balDbg.push({daf:daf,why:'nofit',k0:k0,k:k});
      R.issues.push({type:'סוף פרק לא מאוזן',daf:daf,detail:'לא נמצאה חלוקה לשני טורים, גם לא בהעברה בין העמודים'});
      return false}
    /* 16.11.2026 (פרומפט 48): עמוד אחרון שיש בו רק שורות בודדות (למשל שורה אחת וההדרן, B5 מוגדל של ברכות) - מורידים אליו
       שורות מן הטור הקודם, כדי שיהיו בו לפחות שש שורות לאיזון לשני טורים. הטור הקודם מתקצר בכמה שורות בלבד */
    (function(){
      if(prof.cols!==2||cols.length<3||cols.length%2!==1)return;
      var K=cols.length-1,cp=cols[K-1];
      if(cp.sq||cp.split||cols[K].split||L.length-cols[K].s>4||isForce(cols[K].s))return;
      var keep=carry,got=null;
      for(var cap=A-LH/2;cap>=A*0.6;cap-=LH/2){
        carry=cp.carry;var b=fillCol(cp.s,cap,true).best;
        if(b>cp.s&&b<cols[K].s&&L.length-b>=6){got=b;break}}
      carry=keep;
      if(got===null)return;
      cols.length=K-1;
      cols.push({s:cp.s,e:got,notes:noteIds(cp.s,got),sq:0,carry:cp.carry,split:null,why:'',bal:1});
      cols.push({s:got,e:L.length,notes:noteIds(got,L.length),sq:0,carry:null,split:null,why:'',bal:1});
      R.lastPagePulled=1})();
    /* 5.11.2026: סוף הטווח - שני הטורים של העמוד האחרון מאוזנים ככל האפשר. פרומפט 72: באותו מנגנון כמו סוף פרק
       (טקסט בלבד, הדרן ברצועה, הערות צמודות) */
    if(prof.cols===2&&cols.length){if(balanceTo(L.length)){carry=null;R.balanced=1}}

    /* פרומפט 84 ג: עמוד שנשאר בדרך הקודמת (העמוד שלפני סוף פרק שעבר לעמוד הבא, עמוד שהפריסה המשותפת לא נמצאה בו) - אם שני
       טוריו נכנסים מעל קו משותף, גם הוא עובר למאגר הערות אחד, כדי שהקו יהיה באותו גובה. עמוד מאוזן של סוף פרק - כבר אחיד */
    if(POOL)for(var kp=0;kp+1<cols.length;kp+=2){var c1=cols[kp],c2=cols[kp+1];
      if(c1.pH!==undefined||c2.pH!==undefined||(c1.bal&&c2.bal)||c1.carry||c1.split||c2.carry||c2.split||c1.sq||c2.sq)continue;
      var idsP=noteIds(c1.s,c2.e);if(!idsP.length)continue;
      var psP=poolSplit(idsP);if(!psP||!psP.s1.length)continue;
      var capP=A-psP.h-GAP,t1=L[c1.e-1].y1-L[c1.s].y0,t2=L[c2.e-1].y1-L[c2.s].y0;
      if(t1>capP+0.5||t2>capP+0.5){R.poolLeft=(R.poolLeft||0)+1;continue}
      /* פרומפט 85: גם כאן הריק מתחלק בין שני הטורים (העמוד שלפני סוף פרק שהתקצר, עמוד שנשאר בדרך הקודמת) */
      if(BALMID&&!c1.bal&&!c2.bal){var mq=balMid(c1.s,c2.e,capP,c1.e);if(mq!==c1.e){c1.e=mq;c2.s=mq;c1.notes=noteIds(c1.s,c1.e);c2.notes=noteIds(c2.s,c2.e);R.balMid=(R.balMid||0)+1}}
      c1.pspec=psP.s1;c2.pspec=psP.s2;c1.pH=c2.pH=psP.h;c1.pall=c2.pall=idsP;R.pooledLate=(R.pooledLate||0)+1}
    /* ---- בדיקות אחרי העימוד (לוח התקלות): כותרת מנותקת, שורה יתומה או אלמנה, הערה שנפרדה מסימנה ---- */
    /* פרומפט 48 סבב ג (תיקון 3): בודק קבוע - העמוד הראשון פותח במשהו מחוץ לטווח = תקלה שעוצרת את המסירה.
       פרק שלם: השורה הראשונה היא פתיחת הפרק. דף או טווח: השורה הראשונה מן הדף הראשון שנבחר, בלי שורת "המשך". ותוספות מדף שמחוץ לטווח */
    (function(){if(!L.length||QS.get('all')==='1')return;var r0=recs[L[0].ri]||{};
      function bad(d){R.issues.push({type:'פתיחה מחוץ לטווח',page:1,daf:r0.daf||'',unit:r0.u&&r0.u.id,detail:d})}
      if(r0.kind==='cont')bad('העמוד הראשון נפתח בשורת "המשך"');
      if(PKS&&PKS.whole){if(r0.kind!=='perek-start'&&r0.kind!=='perek-range'&&!r0.chapOpen)bad('פרק שלם שאינו נפתח בכותרת הפרק ('+r0.kind+')')}
      else if(r0.daf!==D.pages[fi].daf)bad('השורה הראשונה מדף '+r0.daf+' ולא מן הדף שנבחר ('+D.pages[fi].daf+')');
      if(!(PKS&&PKS.whole)){var INR={};recs.forEach(function(x){if(x.daf)INR[x.daf]=1});
        items.forEach(function(it){if(it.daf&&!INR[it.daf])bad('תוספות '+tosHeb(it)+' מדף '+it.daf+' שמחוץ לטווח')})}})();
    cols.forEach(function(c,ci){
      var a=L[c.s],b=L[c.e-1],pg=Math.floor(ci/prof.cols)+1;
      function iss(t,l,d){R.issues.push({type:t,page:pg,daf:l.daf,unit:recs[l.ri]&&recs[l.ri].u&&recs[l.ri].u.id,detail:d||''})}
      /* 16.11.2026 (פרומפט 48): בודקים קבועים - עמוד סוף פרק שהפרש הגובה בין טוריו מעל שתי שורות (כשהעמוד אינו מלא; טקסט והערות יחד); כותרת בלי רווח לפניה */
      if(prof.cols===2&&ci%2===1&&(ci+1>=cols.length||isForce(cols[ci+1].s))){
        var kc=carry;carry=cols[ci-1].carry;var hu1=colUsed(cols[ci-1].s,cols[ci-1].e,cols[ci-1].split);carry=c.carry;var hu2=colUsed(c.s,c.e,c.split);carry=kc;
        /* פרומפט 72: בעמוד סוף פרק מאוזן ההערות צמודות מתחת לטקסט, ולכן האיזון נמדד בטקסט בלבד */
        var balPair=c.bal&&cols[ci-1].bal;
        if(balPair){hu1=L[cols[ci-1].e-1].y1-L[cols[ci-1].s].y0;hu2=L[c.e-1].y1-L[c.s].y0}
        /* פרומפט 48 סבב ב (16.11.2026): כשאין נקודת שבירה שמאזנת עד שתי שורות, הטור הקצר של סוף הפרק נמתח בגבולות הפסקאות
           (עד stretch.maxPtPerGap לכל גבול, כמו מתיחת חור), כך שתחתית שני הטורים מתקרבת. הבודק מודד אחרי המתיחה */
        if(!NOSTR&&HFIX&&c.bal&&cols[ci-1].bal&&Math.abs(hu1-hu2)>2*LH+0.5){
          var sc=hu1<hu2?cols[ci-1]:c,nbS=nbBrk(L[sc.s].ri,L[sc.e-1].ri);
          if(nbS>0){sc.balPer=Math.min(STRETCH,Math.abs(hu1-hu2)/nbS);R.perekStretched=(R.perekStretched||0)+1;
            if(hu1<hu2)hu1+=sc.balPer*nbS;else hu2+=sc.balPer*nbS}}
        if(Math.abs(hu1-hu2)>2*LH+0.5&&(balPair||Math.min(hu1,hu2)<A-2*LH))iss('סוף פרק לא מאוזן',b,'הפרש '+(Math.abs(hu1-hu2)/LH).toFixed(1)+' שורות');
        /* פרומפט 72: סוף פרק שלא אוזן כלל (לא עבר את balanceTo) - תקלה גלויה, גם כשהעמוד מלא */
        if(!balPair&&ci+1<cols.length)iss('סוף פרק לא מאוזן',b,'העמוד לא עבר איזון')}
      /* פרומפט 72: שורת "הדרן עלך" שנשארה בתוך טור (לא ברצועה שמתחת לשני הטורים) - תקלה */
      for(var hq0=c.s;hq0<c.e;hq0++)if(L[hq0].kind==='hadran'&&L[hq0].first){iss('הדרן בתוך טור',L[hq0]);break}
      for(var hq=c.s+1;hq<c.e;hq++){var hl=L[hq],hp=L[hq-1];
        if(hl.first&&(hl.kind==='dh'||hl.kind==='nose')&&!HEADS[hp.kind]&&hp.kind!=='hatz'&&hl.y0-hp.y1<0.4*LH)iss('כותרת בלי רווח לפניה',hl);
        /* פרומפט 72 (סעיף ב של 67): גם פסקת כותרת בתוך יחידה (p.nose / p.dh) שאינה ראשונה ביחידה ואין לפניה כותרת */
        else if(hl.hb&&hl.k===0&&hl.ri===hp.ri&&hl.block!==hp.block&&!hp.hb&&!HEADS[hp.kind]&&hl.y0-hp.y1<0.4*LH)iss('כותרת בלי רווח לפניה',hl,'כותרת פנימית')}
      /* פרומפט 60 ב: כלל ברזל - אחרי כותרת (גם פסקת כותרת בתוך יחידה) לפחות שתי שורות מן התוכן שלה באותו טור */
      if(c.e<L.length){for(var hq2=c.e-1;hq2>=c.s&&hq2>=c.e-prof.keepAfterHeading-2;hq2--){var hl2=L[hq2];if(!isH(hl2)||hl2.kind==='hatz')continue;
        var ac=0;for(var z2=hq2+1;z2<c.e;z2++)if(!isH(L[z2]))ac++;
        if(ac<prof.keepAfterHeading)iss('כותרת בתחתית טור',hl2,ac?'שורה אחת בלבד אחריה':'');break}}
      if(c.s>0&&a.ri===L[c.s-1].ri&&a.block===L[c.s-1].block&&a.k<prof.widowOrphan)iss('שורה אלמנה בראש טור',a);
      if(c.e<L.length&&L[c.e].ri===b.ri&&L[c.e].block===b.block&&(b.n-b.k-1)<prof.widowOrphan)iss('שורה יתומה בסוף טור',b);
      /* ח2, ח3: הערה זהה פעמיים באותו עמוד, וסוגר שנפתח ולא נסגר - דיווח למנהל (לא תיקון שקט) */
      (function(){var seenT={};c.notes.forEach(function(n){var it=byN[n];if(!it)return;
        var tx=String(PUBN[n]||it.sum||'');
        var key=String(it.dhs||it.dh||'')+'|'+tx;
        if(seenT[key])iss('הערה כפולה בעמוד',a,'הערות '+(seenT[key].dn||seenT[key].n)+' ו-'+(it.dn||it.n)+': '+tx.slice(0,40));
        else seenT[key]=it;
        [['[',']'],['(',')']].forEach(function(br){
          if(tx.split(br[0]).length!==tx.split(br[1]).length)iss('סוגר חסר בהערה',a,'הערה '+(it.dn||it.n)+': '+tx.slice(0,40))})})})();
      var inCol={};(c.pall||c.notes).forEach(function(n){inCol[n]=1});
      for(var i3=c.s;i3<c.e;i3++)L[i3].notes.forEach(function(n){if(!inCol[n])iss('הערה נפרדה מסימנה',L[i3],String(n))})});
    TM('paginate');prnProg('בודק את העמודים...',0.93);await yieldUI();
    window.__PRNDBG={L:L,cols:cols,recs:recs.map(function(x){return {kind:x.kind,u:x.u&&x.u.id,daf:x.daf}})};   /* לבדיקות (tools/print/p60_check.py) */
    /* ---- בניית העמודים ---- */
    var out=document.createElement('div');out.id='prnout';
    var tpl=document.createElement('template');
    var MARKROOM=prof.notes.markRoomPt||1.5;   /* ב4: מקום להפניה המורמת של השורה הראשונה בטור */
    var nPages=Math.ceil(cols.length/prof.cols);
    var mname=D.masechet;
    var lastPerek=null;
    /* ב9 (5.11.2026): "לאוקמי גירסא · leokmei.com" - הכתובת עטופה בכיוון שמאל-לימין, כדי שהנקודה לא תקפוץ לראשה */
    function siteLine(){var F=prof.footer,t=String(F.siteText||'').replace(/\.?com$/,'').trim(),u=F.siteUrlText||'leokmei.com';
      return ge(t)+' \u00B7 <bdi dir="ltr">'+ge(u)+'</bdi>'}
    function dafSpan(a,b){return a===b?a:(a+' - '+b)}
    for(var pgi=0;pgi<nPages;pgi++){
      var cs2=cols.slice(pgi*prof.cols,pgi*prof.cols+prof.cols);
      var firstLine=L[cs2[0].s],lastLine=L[cs2[cs2.length-1].e-1];
      var pe=firstLine.perek,pn=firstLine.perekName;
      var pgEl=document.createElement('section');pgEl.className='pg';
      var dx=0;if(duplex){dx=(pgi%2===0?-1:1)*prof.duplexInnerExtra}
      var pageInfo={n:pgi+1,daf0:firstLine.daf,daf1:lastLine.daf,perek:pe,notes:[],cols:[]};
      /* א (14.10.2026): כותרת רצה מיושרת לשדה הטקסט של הטורים: שם הפרק בקצה הימני של שדה הטקסט של הטור הימני (לא מעל המסילה),
           וציון הדפים בקצה השמאלי של שדה הטקסט של הטור השמאלי */
      /* פרומפט 78 (22.11.2026): ב. שלוש משבצות קבועות (ימין / מרכז / שמאל) ולא פריסה לפי רוחב התוכן - הכותרת עומדת במקום אחד
         בדפדוף. ד. שם הפרק המלא כששני פרקים מתחילים באותן מילים (D.chap, tools/perek_range.py). תוספת: טווח דפי הפרק בכתב קטן
         בסוגריים אחרי שם הפרק. א. ספר כרוך (דו-צדדי, או B5 לבית הדפוס): ציון הדפים ושורת האתר בצד החיצוני - בעמוד אי-זוגי
         בשמאל, ובעמוד זוגי בימין (לפי מספר העמוד המודפס). */
        var CHP=(D.chap&&D.chap[pe])||{},pnm=CHP.full||pn,mir=(duplex||!!SHRINK)&&((pgi+1+PG0)%2===0);
        var sPk='<span class="phk">'+ge(pe)+(pnm?' \u00B7 '+ge(pnm):'')+(CHP.range?' <span class="phr">'+ge(CHP.range)+'</span>':'')+'</span>',
            sMs='<span class="phm">'+ge(mname)+'</span>',sDf='<span class="phd2">'+ge(dafSpan(firstLine.daf,lastLine.daf))+'</span>';
        var hd='<div class="phd" style="left:'+(MG.left+dx)+'mm;right:'+(MG.right-dx+prof.rail)+'mm;top:'+prof.header.topMm+'mm">'+
        (mir?sDf+sMs+sPk:sPk+sMs+sDf)+'</div>';
      var body='';
      /* פרומפט 72: עמוד סוף פרק מאוזן - גובה הטקסט הגבוה מבין השניים, ומתחתיו רצועת ההדרן ואזור ההערות */
      var pgBal=cs2.length===2&&cs2[0].bal&&cs2[1].bal,pgT=0,pgHad=pgBal&&cs2[0].had?cs2[0].had:null,pgHadH=pgHad?hadH(pgHad.s,pgHad.e,cs2[0].tight):0,pgFG=pgBal&&cs2[0].tight?fnGap(true):GAP;
      function colGeom(c,dry){
        var ln=L[c.s],le=L[c.e-1];
        var yS=ln.y0-1,yE=le.y1,sqz=c.sq||0,spanY=Math.max(1,le.y1-ln.y0);
        var spc=c.pspec||specOf(c.notes,c.carry,c.split),fb=spc.length?fnSpec(spc):null;
        if(fb&&fb.sq){fb.html=fnPHtml(fb.html,fb.sq);fb.sq=null}   /* פרומפט 101: הכיווץ מן המטמון */
        /* פרומפט 84 ג: בעמוד של מאגר הערות - גובה אזור ההערות זהה בשני הטורים (pH), והקו בראשו */
        if(c.pH!==undefined)fb=fb?{html:fb.html,h:c.pH,one:fb.one,spec:fb.spec,parts:fb.parts,pool:1}:(c.pH?{html:'',h:c.pH,one:false,pool:1,empty:1}:null);
        /* פרומפט 16, ב: ריק קטן שנשאר (עד שורה וחצי) מתפזר בשווה בין גבולות הפסקאות שבטור - לא בתוך פסקה, ועד 3 נק'
           לכל גבול. טור שמסיים פרק (או את הטווח) נשאר כמות שהוא. ג: ריק גדול מזה נרשם בבקרה */
        var endCol=c.bal||c.e>=L.length||isForce(c.e);
        var gapPx=A-(yE-yS-sqz)-(fb?fb.h+cGap(c):0),nb=nbBrk(ln.ri,le.ri),per=0;
        /* 21.11.2026 (שבת, הכרעת מיכאל: "לא חללים לבנים"): טור שיש בו כבר דחיסה זעירה בגלל חריגה של פיקסל-שניים - כן נדחס.
           ריק גדול משורה וחצי שנשאר בגלל כללי העימוד (כותרת עם שתי שורות אחריה, יתומה/אלמנה) - מתפזר גם הוא, רק בגבולות
           הקיימים (לפני כותרת, רווח לפני, תיבת משנה), עד STRHOLE לכל גבול. מה שנשאר מעבר לזה - נרשם כחור כמו קודם */
        var natH=(yE-yS)+(fb?fb.h+cGap(c):0);
        /* פרומפט 104: בלי דחיסה - חריגה של עד 1.5 פיקסל (סבולת השבירה) נבלעת במרווח העליון של הטור (yS מתחיל פיקסל מעל השורה):
           כל הטור עולה בשבר פיקסל, ומרווח השורות אינו משתנה */
        if(NOSTR&&natH>A+0.25&&natH-A<=1.5){yS+=natH-A;gapPx=A-(yE-yS)-(fb?fb.h+cGap(c):0);if(!dry)R.overLift=(R.overLift||0)+1}
        if(SQ>0&&HFIX&&natH-sqz>A+0.25&&natH-sqz-A<=SQ){sqz=natH-A+0.25;gapPx=A-(yE-yS-sqz)-(fb?fb.h+cGap(c):0);if(!dry)R.overSq=(R.overSq||0)+1}
        /* פרומפט 85: בטור שיש מתחתיו תוס' - ריק של יותר משורה מעל הקו מתפזר עד STRHOLE לכל גבול (כמו חור גדול), ולא רק עד STRETCH */
        if(!NOSTR&&HFIX&&BALMID&&fb&&!endCol&&gapPx>LH&&nb>0&&!(c.sq)&&sqz<0.5){per=Math.min(STRHOLE,gapPx/nb);gapPx-=per*nb;if(!dry)R.holeStretched=(R.holeStretched||0)+1}
        else if(!NOSTR&&HFIX&&!endCol&&gapPx>0.5&&gapPx<=STRMAX&&nb>0&&!(c.sq)){per=Math.min(STRETCH,gapPx/nb);gapPx-=per*nb;if(!dry)R.stretched=(R.stretched||0)+1}
        else if(!NOSTR&&HFIX&&!endCol&&!c.sq&&gapPx>STRMAX&&nb>0){per=Math.min(STRHOLE,gapPx/nb);gapPx-=per*nb;if(!dry)R.holeStretched=(R.holeStretched||0)+1}
        else if(!NOSTR&&c.balPer&&nb>0&&!sqz){per=Math.min(c.balPer,Math.max(0,gapPx)/nb);gapPx-=per*nb}
        /* פרומפט 85: מה שנשאר מעל קו התוס' (יותר מחצי שורה) מתפזר גם בין כל היחידות שבטור, עד STRETCH (3 נק') לכל גבול */
        var nu=le.ri-ln.ri,per2=0;
        if(!NOSTR&&HFIX&&BALMID&&fb&&!fb.empty&&!endCol&&!c.sq&&sqz<0.5&&gapPx>0.5*LH&&nu>0){per2=Math.min(STRETCH,gapPx/nu);gapPx-=per2*nu;if(!dry)R.unitStretched=(R.unitStretched||0)+1}
        return {ln:ln,le:le,yS:yS,yE:yE,sqz:sqz,spanY:spanY,spc:spc,fb:fb,endCol:endCol,gapPx:gapPx,nb:nb,per:per,nu:nu,per2:per2}}
      if(pgBal)cs2.forEach(function(c){var g=colGeom(c,true);pgT=Math.max(pgT,g.yE-g.yS-g.sqz+g.per*g.nb)});
      cs2.forEach(function(c,ci){
        var G=colGeom(c,false),ln=G.ln,le=G.le,yS=G.yS,yE=G.yE,sqz=G.sqz,spanY=G.spanY,spc=G.spc,fb=G.fb,endCol=G.endCol,gapPx=G.gapPx,nb=G.nb,per=G.per,nu=G.nu,per2=G.per2;
        var fnTop=pgBal&&fb?pgT+pgHadH+pgFG:(fb&&fb.pool?A-fb.h:null);
        if(pgBal){gapPx=A-pgT-pgHadH-(fb?fb.h+pgFG:0);if(gapPx<-0.5)W('עמוד סוף פרק גבוה מגובה הנטו: עמוד '+(pgi+1)+', '+ln.daf+': '+(-gapPx).toFixed(1)+'px')}
        /* שמירה (פרומפט 41): הטור לעולם אינו גבוה מגובה הנטו. מתיחה שהייתה מוציאה אותו מן השוליים מוקטנת, וחריגה שנשארת נרשמת */
        if((per||per2)&&(yE-yS-sqz+per*nb+per2*nu)+(fb?fb.h+cGap(c):0)>A+0.25){per2=0;per=Math.max(0,(A-(yE-yS-sqz)-(fb?fb.h+cGap(c):0))/(nb||1));R.stretchCut=(R.stretchCut||0)+1}
        if((yE-yS-sqz+per*nb+per2*nu)+(fb?fb.h+cGap(c):0)>A+0.5)W('טור גבוה מגובה הנטו: עמוד '+(pgi+1)+', '+ln.daf+': '+((yE-yS-sqz+per*nb+per2*nu)+(fb?fb.h+cGap(c):0)-A).toFixed(2)+'px (טקסט '+(yE-yS).toFixed(1)+', דחיסה '+sqz.toFixed(1)+', מתיחה '+(per*nb).toFixed(1)+')');
        /* פרומפט 104: בודק קבוע - גובה שורה אחיד. כל מתיחה (per/per2) או דחיסה (sqz) בטור = כישלון שעוצר את המסירה.
           (בפרופיל עם stretch.maxLines=0. הרווחים הקבועים לפני כותרת / תיבת משנה / הדרן הם חלק מן הסרגל ואינם נמדדים כאן) */
        if(NOSTR&&(per>0.01||per2>0.01||sqz>0.01)){R.issues.push({type:'מרווח שורות לא אחיד',page:pgi+1,daf:ln.daf,unit:recs[ln.ri]&&recs[ln.ri].u&&recs[ln.ri].u.id,detail:'טור '+(ci===0?'ימני':'שמאלי')+': מתיחה '+(per*nb+per2*nu).toFixed(1)+'px, דחיסה '+sqz.toFixed(1)+'px'})}
        /* פרומפט 104: הריק מעל הקו מותר עד שלוש שורות (בלי מתיחה). פרומפט 85 ג: בודק קבוע - בעמוד שיש בו תוס', ריק של יותר משורה אחת מעל הקו (אחרי המתיחה) = כישלון שעוצר את המסירה.
           סוף פרק וסוף הטווח - לפי הכלל הקיים (טורים מאוזנים, הדרן ממורכז), ואינם נבדקים כאן */
        if(BALMID&&fb&&!fb.empty&&!endCol&&!pgBal&&gapPx>(NOSTR?3:1)*LH+0.5){R.tosHoles=R.tosHoles||[];
          R.tosHoles.push({page:pgi+1,col:ci===0?'ימני':'שמאלי',daf:ln.daf,lines:+(gapPx/LH).toFixed(2),why:c.why||'',nb:nb,s:c.s,e:c.e,pre:c.pre||0,pool:c.pH!==undefined?1:0,tight:c.ptight||0});
          R.issues.push({type:"ריק מעל קו התוס'",page:pgi+1,daf:ln.daf,unit:recs[ln.ri]&&recs[ln.ri].u&&recs[ln.ri].u.id,detail:'טור '+(ci===0?'ימני':'שמאלי')+': ריק של '+(gapPx/LH).toFixed(1)+' שורות מעל הקו'})}
        if(!endCol&&gapPx>HOLE){
          var hl={page:pgi+1,col:ci===0?'ימני':'שמאלי',daf:ln.daf,lines:+(gapPx/LH).toFixed(1),why:c.why||'',nb:nb,per:+per.toFixed(2),pool:fb&&fb.pool?1:0};
          R.holes.push(hl);
          R.issues.push({type:'חור בטור',page:hl.page,daf:hl.daf,unit:recs[ln.ri]&&recs[ln.ri].u&&recs[ln.ri].u.id,detail:'טור '+hl.col+': ריק של '+hl.lines+' שורות'+(hl.why?' ('+hl.why+')':'')})}
        /* ci 0 = הטור הימני: מכולה של 80 מ"מ שימינה עד שולי הימין */
        /* כל המרווח הפנוי נמצא בין שני הטורים; הטור הימני מתחיל בשולי הימין, והשמאלי בשולי השמאל */
        var boxLeft=ci===0?(PG.w-MG.right-(prof.rail+prof.measure)):MG.left;
        boxLeft+=dx;
        var rowsHtml='';
        for(var ri=ln.ri;ri<=le.ri;ri++){
          var rc=recs[ri];
          tpl.innerHTML=rc.html2;
          var cl=tpl.content.firstElementChild;
          /* 16.11.2026: שורה שפותחת טור, ושבסרגל באה אחרי כותרת (dh/nose/hatz), אינה מקבלת את חצי השורה של "רווח לפני":
             בסרגל הכלל .row.nose+.row ביטל אותו, ובטור החדש אין לה שכנה קודמת - והיא ירדה חצי שורה על השורה שאחריה (B5, ברכות נז:) */
          if(ri===ln.ri&&ri>0&&recs[ri-1]&&recs[ri-1].html2){var pvc=(String(recs[ri-1].html2).match(/^\s*<div[^>]*class="([^"]*)"/)||[])[1]||'';
            if(/\b(dh|nose|hatz)\b/.test(pvc)){var fp0=cl.querySelector(':scope > .main > p.sp:first-child');if(fp0)fp0.style.marginTop='0'}}
          /* ב4 (5.11.2026): הפניה מודפסת רק בטור שבו יושבת השורה שלה. שורה שגולשת לטור הבא נמצאת בשני הטורים,
             וההפניה המורמת של השורה הראשונה בטור הבא נראתה גם בתחתית הטור הקודם */
          [].slice.call(cl.querySelectorAll('sup.tm')).forEach(function(mk){var li=LNOF[mk.getAttribute('data-n')];
            if(li===undefined||li<c.s||li>=c.e){mk.style.visibility='hidden';mk.removeAttribute('id')}});
          cl.style.position='absolute';cl.style.top=(rc.gtop-yS-sqz*Math.max(0,Math.min(1,(rc.gtop-ln.y0)/spanY))+per*nbBrk(ln.ri,ri)+per2*(ri-ln.ri))+'px';cl.style.right='0';cl.style.width=(prof.rail+prof.measure)+'mm';
          rowsHtml+=cl.outerHTML}
        body+='<div class="pcol" style="left:'+boxLeft+'mm;top:'+MG.top+'mm;width:'+(prof.rail+prof.measure)+'mm;height:'+A_mm+'mm">'+
          '<div class="ptx flow" style="height:'+(yE-yS-sqz+per*nb+per2*nu)+'px;overflow:visible;clip-path:inset(-'+MARKROOM+'pt 0 0 0)">'+rowsHtml+'</div>'+
          (fb?'<div class="pfnw" style="width:'+prof.measure+'mm'+(fnTop!==null?';top:'+fnTop.toFixed(1)+'px;bottom:auto':'')+'"><div class="pfn'+(fb.one?' one':'')+(fb.empty?' pfe':'')+'">'+fb.html+'</div></div>':'')+'</div>';
        c.notes.forEach(function(n){pageInfo.notes.push(n)});
        pageInfo.cols.push({lines:c.e-c.s,textMm:+((yE-yS)/MM).toFixed(1),notes:c.notes.length,noteMm:fb?+(fb.h/MM).toFixed(1):0,
          gapMm:+(gapPx/MM).toFixed(1),stretchPt:+(per/PT).toFixed(2),split:c.split?c.split.n:0,carry:c.carry?c.carry.n:0})});
      /* פרומפט 72 (סעיף ז של 67): רצועת "הדרן עלך" ברוחב שני הטורים, ממורכזת על שדה הטקסט של שניהם (בלי מסילת הטור הימני, כמו הכותרת הרצה), חצי שורה מתחת לטקסט ומעל ההערות */
      if(pgHad){var hh='';
        for(var hr=L[pgHad.s].ri;hr<=L[pgHad.e-1].ri;hr++){tpl.innerHTML=recs[hr].html2;var hc=tpl.content.firstElementChild;if(hc)hh+=hc.outerHTML}
        body+='<div class="pcol phadw" style="left:'+(MG.left+dx)+'mm;top:calc('+MG.top+'mm + '+(pgT+hadGap(cs2[0].tight)).toFixed(1)+'px);width:'+(PG.w-MG.left-MG.right-prof.rail)+'mm">'+
          '<div class="ptx flow" style="overflow:visible">'+hh+'</div></div>';
        R.hadranStrips=(R.hadranStrips||0)+1}
      var foot='<div class="pnum" style="bottom:'+prof.footer.numberFromBottomMm+'mm">'+(pgi+1+PG0)+'</div>'+
        '<div class="psite" style="'+(mir?'right:'+(MG.right-dx+prof.rail)+'mm':'left:'+(MG.left+dx)+'mm')+'">'+(prof.footer.pageQr?'<span class="qr"></span>':'')+'<span class="st" dir="rtl">'+siteLine()+'</span></div>';
      pgEl.innerHTML=hd+body+foot;
      pgEl.setAttribute('data-daf',firstLine.daf);
      /* פרומפט 80 ג: הפרק של השורה הראשונה והאחרונה בעמוד, והאם יש בו "הדרן" (סוף פרק) - לשיבוץ "חזרה מהירה" */
      (function(){var r0=recs[firstLine.ri],r1=recs[lastLine.ri],M=perekMap();
        if(r0&&r0.u)pgEl.setAttribute('data-pk0',M.upk[r0.u.id]||'');if(r1&&r1.u)pgEl.setAttribute('data-pk1',M.upk[r1.u.id]||'');
        for(var q=cs2[0].s;q<cs2[cs2.length-1].e;q++)if(L[q].kind==='hadran'){pgEl.setAttribute('data-had','1');break}})();
      out.appendChild(pgEl);
      R.pages.push(pageInfo)}
    /* טז (14.10.2026): טווח שנגמר באמצע סוגיה (היחידה שאחריו גוף ולא כותרת) - מסומן בסוף העמוד האחרון ומדווח */
    if(QS.get('all')!=='1'&&ti+1<D.pages.length){
      var nextU=null,nextDaf='';
      for(var qn=ti+1;qn<D.pages.length&&!nextU;qn++)if(D.pages[qn].units.length){nextU=D.pages[qn].units[0];nextDaf=D.pages[qn].daf}
      if(nextU&&!HEADS[nextU.k]&&nextU.k!=='hadran'&&out.lastChild){
        var cutEl=document.createElement('div');cutEl.className='pcut';cutEl.textContent='הסוגיה נמשכת בדף '+nextDaf;
        out.lastChild.appendChild(cutEl);
        R.issues.push({type:'הטווח נחתך באמצע סוגיה',daf:lastLine.daf,detail:'ממשיך בדף '+nextDaf})}}
    /* ---- פרומפט 80 ג: "חזרה מהירה" אחרי העמוד האחרון של כל פרק שנגמר בטווח (גם בהדפסת פרק לבד). בדו-צדדי - מספר זוגי של עמודים,
       כדי שהזוגיות (שוליים מראה, כותרת) של העמודים שאחריו לא תשתנה. המספור והתוכן מחושבים מחדש אחרי השיבוץ ---- */
    var ORIGPG=[].slice.call(out.querySelectorAll(':scope > .pg'));
    if(QS.get('qrp')!=='0'){
      try{
        var stq=document.createElement('style');stq.textContent=QR_CSS;document.head.appendChild(stq);
        var hold=document.createElement('div');hold.style.cssText='position:absolute;left:-3000mm;top:0';
        /* 26.11.2026: בהדפסה כל ילד של body חוץ מן העמודים מוסתר (display:none!important), ולכן המדידה כאן החזירה אפס, הכל "נכנס"
           לעמוד אחד, והיתר גלש לטור שלישי מחוץ לדף. התצוגה נכפית כאן על מכל המדידה בלבד */
        hold.style.setProperty('display','block','important');document.body.appendChild(hold);
        var donePk={};R.qr=[];
        /* 9.12.2026 (בקשת מיכאל): ?qrend=1 - כל עמודי השיננא ברצף בסוף המסכת, אחרי העמוד האחרון של הגוף (ולפני מפתח העניינים),
           במקום אחרי כל פרק. כל פרק פותח עמוד משלו, והסדר לפי סדר הפרקים */
        var QREND=QS.get('qrend')==='1',qrEndRef=QREND&&ORIGPG.length?ORIGPG[ORIGPG.length-1].nextSibling:null,QRALL=[];
        var QM=perekMap(),lastIx={};
        recs.forEach(function(x){if(!x.u)return;var n=QM.upk[x.u.id],i=QM.pos[x.u.id];if(n&&(lastIx[n]===undefined||i>lastIx[n]))lastIx[n]=i;
          if(x.joined){var i2=QM.pos[x.joined.id];if(i2>lastIx[n])lastIx[n]=i2}});
        /* הפרק נגמר בטווח: אחרי היחידה האחרונה שלו שהודפסה אין עוד תוכן של אותו פרק (רק הדרן, טווח דפים או כותרת ריקה) */
        var pkDone=function(n){if(lastIx[n]===undefined)return false;var end=n<QM.starts.length?QM.starts[n]:QM.flat.length;
          for(var i=lastIx[n]+1;i<end;i++){var u=QM.flat[i].u;if(u.k==='hadran'||u.k==='perek-range'||((u.k==='nose'||u.k==='dh')&&emptyHead(u)))continue;return false}return true};
        for(var qi=0;qi<ORIGPG.length;qi++){var qpe=ORIGPG[qi];
          var qn=+qpe.getAttribute('data-pk1');if(!qn||donePk[qn])continue;
          var qnx=ORIGPG[qi+1];if(qnx&&+qnx.getAttribute('data-pk0')===qn)continue;
          if(!pkDone(qn))continue;
          if(NOQR)continue;   /* פרומפט 103: noqr=1, ובחוברת הכיס תמיד */
          donePk[qn]=1;
          var qd=qrData(qn),qb=qrBlocks(qd);if(!qb.length)continue;
          var qlab=qd.lab||{},CHQ=(D.chap&&D.chap[qlab.perek])||{},qttl='שיננא <span class="qrsub">(לחזרה מהירה)</span><small>'+ge(qlab.perek||'')+((CHQ.full||qlab.perekName)?' - '+ge(CHQ.full||qlab.perekName):'')+'</small>';
          /* qrend=1: הפרקים נאספים, ונערכים בסוף ברצף אחד (בלי עמוד חדש לכל פרק) */
          if(QREND){QRALL.push({qn:qn,qd:qd,qb:qb,perek:qlab.perek||'',name:CHQ.full||qlab.perekName||''});continue}
          /* החוקר 30.11.2026: שיננא שגולשת בכמה שורות לעמוד נוסף (כמעט ריק) - מנסים שוב בריווח צפוף יותר (אותו גודל אות),
             ומשתמשים בו רק אם הוא חוסך עמוד */
          var layQ=function(tight){var made=[],bi=0,guard=0;
          while(bi<qb.length&&guard++<12){
            var qpg=document.createElement('section');qpg.className='pg qrp';
            qpg.innerHTML=(made.length?'':'<div class="qrtt" style="left:'+MG.left+'mm;right:'+(MG.right+prof.rail)+'mm;top:'+MG.top+'mm">'+qttl+'</div>')+
              '<div class="qrc'+(tight?' qrtight':'')+(tight>1?' qrtight2':'')+'" style="left:'+MG.left+'mm;right:'+(MG.right+prof.rail)+'mm;top:'+(MG.top+(made.length?0:17))+'mm;bottom:'+MG.bottom+'mm"></div>';
            hold.appendChild(qpg);
            var qc=qpg.querySelector('.qrc'),qr=qc.getBoundingClientRect(),n0=bi;
            for(;bi<qb.length;bi++){qc.insertAdjacentHTML('beforeend',qb[bi]);var le=qc.lastElementChild,lr=le.getBoundingClientRect();
              if(lr.left<qr.left-1||lr.bottom>qr.bottom+1){if(bi>n0){le.remove();break}}}
            /* כותרת משנה לא תישאר לבד בתחתית הטור האחרון בעמוד */
            if(bi<qb.length&&qc.lastElementChild&&qc.lastElementChild.classList.contains('qrm')&&qc.children.length>1){qc.lastElementChild.remove();bi--}
            made.push(qpg)}
          return made};
          var made=layQ(0);
          for(var tl=1;tl<=2&&made.length>1;tl++){var madeT=layQ(tl);
            if(madeT.length<made.length){made.forEach(function(m){m.remove()});made=madeT;break}else madeT.forEach(function(m){m.remove()})}
          /* העמוד האחרון: טורים מאוזנים (לא טור מלא ולידו ריק) */
          if(made.length){var lq=made[made.length-1].querySelector('.qrc');if(lq)lq.style.columnFill='balance'}
          if(duplex&&made.length%2){var bl=document.createElement('section');bl.className='pg qrp qrblank';made.push(bl)}
          var ref=QREND?qrEndRef:qpe.nextSibling;made.forEach(function(m){out.insertBefore(m,ref)});
          if(QREND&&made.length)made[0].setAttribute('data-qrstart',qn);
          R.qr.push({perek:qn,pages:made.length,items:qb.length,mishnayot:qd.ms.length})}
        /* 9.12.2026 (בקשת מיכאל: "תרכז את כל השיננא ברציפות בסוף המסכת"): כל הפרקים בזרם אחד בשני טורים. לכל פרק כותרת
           (qrph) בתוך הזרם, שאינה נשארת לבדה בתחתית טור; הכותרת הגדולה "שיננא" רק בעמוד הראשון. העמוד האחרון מאוזן */
        if(QREND&&QRALL.length){
          var stp=document.createElement('style');stp.textContent='.qrp .qrph{font-family:Vilna,serif;font-weight:900;font-size:12.5pt;line-height:1.25;text-align:center;margin:4.5mm 0 2mm;padding-bottom:0.8mm;border-bottom:1pt double #000;break-after:avoid;break-inside:avoid}.qrp .qrph:first-child{margin-top:0}.qrp .qrph small{font-weight:700;font-size:10pt;color:#333}';document.head.appendChild(stp);
          var QB=[];QRALL.forEach(function(x){QB.push('<div class="qrph" data-pk="'+x.qn+'">'+ge(x.perek)+(x.name?' <small>- '+ge(x.name)+'</small>':'')+'</div>');QB=QB.concat(x.qb)});
          var QT='שיננא <span class="qrsub">(לחזרה מהירה)</span><small>מסכת '+ge(D.masechet||mname||'')+'</small>';
          var layAll=function(tight){var made=[],bi=0,guard=0;
            while(bi<QB.length&&guard++<80){
              var qpg=document.createElement('section');qpg.className='pg qrp';
              qpg.innerHTML=(made.length?'':'<div class="qrtt" style="left:'+MG.left+'mm;right:'+(MG.right+prof.rail)+'mm;top:'+MG.top+'mm">'+QT+'</div>')+
                '<div class="qrc'+(tight?' qrtight':'')+(tight>1?' qrtight2':'')+'" style="left:'+MG.left+'mm;right:'+(MG.right+prof.rail)+'mm;top:'+(MG.top+(made.length?0:17))+'mm;bottom:'+MG.bottom+'mm"></div>';
              hold.appendChild(qpg);
              var qc=qpg.querySelector('.qrc'),qr=qc.getBoundingClientRect(),n0=bi;
              for(;bi<QB.length;bi++){qc.insertAdjacentHTML('beforeend',QB[bi]);var le=qc.lastElementChild,lr=le.getBoundingClientRect();
                if(lr.left<qr.left-1||lr.bottom>qr.bottom+1){if(bi>n0){le.remove();break}}}
              /* כותרת פרק או כותרת משנה לא תישאר לבד בתחתית הטור האחרון בעמוד (כותרת פרק ואחריה כותרת משנה - שתיהן יורדות) */
              for(var rr=0;rr<2;rr++){var lc=qc.lastElementChild;if(bi<QB.length&&lc&&(lc.classList.contains('qrm')||lc.classList.contains('qrph'))&&qc.children.length>1){lc.remove();bi--}}
              made.push(qpg)}
            return made};
          var madeA=layAll(0);
          for(var tlA=1;tlA<=2&&madeA.length>1;tlA++){var madeTA=layAll(tlA);
            if(madeTA.length<madeA.length){madeA.forEach(function(m){m.remove()});madeA=madeTA;break}else madeTA.forEach(function(m){m.remove()})}
          if(madeA.length){var lqA=madeA[madeA.length-1].querySelector('.qrc');if(lqA)lqA.style.columnFill='balance';madeA[0].setAttribute('data-qrstart','1')}
          if(duplex&&madeA.length%2){var blA=document.createElement('section');blA.className='pg qrp qrblank';madeA.push(blA)}
          madeA.forEach(function(m){out.insertBefore(m,qrEndRef)});
          QRALL.forEach(function(x){R.qr.push({perek:x.qn,items:x.qb.length,mishnayot:x.qd.ms.length})});R.qrFlow={pages:madeA.length,items:QB.length}}
        hold.remove()}catch(e){W('חזרה מהירה: '+e.message)}
      /* מספור מחדש של העמודים (גוף + חזרה מהירה) */
      [].slice.call(out.querySelectorAll(':scope > .pg')).forEach(function(pe,k){pe.setAttribute('data-num',k+1);var pn=pe.querySelector('.pnum');
        if(pn)pn.textContent=k+1+PG0;else if(pe.classList.contains('qrp')&&!pe.classList.contains('qrblank')){var d=document.createElement('div');d.className='pnum';d.style.bottom=prof.footer.numberFromBottomMm+'mm';d.textContent=k+1+PG0;pe.appendChild(d)}})}
    /* ---- פרומפט 82 ב4: "מפתח עניינים" בסוף מסכת שלמה (all=1). כותרות הנושא של המסכת לפי האלף-בית, עם הדף, באותו מקור כמו
       מפתח המושגים באתר (כותרות שנוסחן זהה בשלד - מאוחדות). נבנה מן הנתונים שבדף בזמן ההדפסה. ?mfp=0 - בלי ---- */
    /* 10.12.2026 (מיכאל, פסחים): במסכת שלמה עם שיננא בסוף (qrend) - בלי מפתח עניינים. ?mfp=1 - עם */
    if(QS.get('all')==='1'&&QS.get('mfp')!=='0'&&!(QS.get('qrend')==='1'&&QS.get('mfp')!=='1')){
      try{
        if(!document.getElementById('qrcss')){var stm=document.createElement('style');stm.id='qrcss';stm.textContent=QR_CSS;document.head.appendChild(stm)}
        var stm2=document.createElement('style');stm2.textContent='.mfl{font-family:Vilna,serif;font-weight:900;font-size:11pt;border-bottom:0.5pt solid #000;margin:2.2mm 0 0.8mm;break-after:avoid}.mfl:first-child{margin-top:0}'+
          '.mfp .qri{font-size:8.8pt}.mfp .qrt{font-weight:700}';document.head.appendChild(stm2);
        var FINm={'ך':'כ','ם':'מ','ן':'נ','ף':'פ','ץ':'צ'};
        var bareM=function(t){return String(t||'').replace(/[֑-ׇ]/g,'').replace(/[ךםןףץ]/g,function(c){return FINm[c]})};
        var keyM=function(t){var w=bareM(t).replace(/["״][א-ת]/g,function(m){return m}).match(/[א-ת"'׳״]+/g)||[];
          w=w.map(function(x){return /["״][א-ת]/.test(x)?x:(x.replace(/['׳]/g,'').replace(/[וי]/g,'')||x)});if(w[0]&&w[0].length>1&&/^ו/.test(bareM(t).trim()))w[0]=w[0].slice(1);return w.join(' ')};
        var GENM={'פסק ההלכה':1,'פסק הלכה':1,'המקור לכך':1,'דעות נוספות':1,'צריכותא':1,'טעם המחלוקת':1,'טעמי המחלוקת':1,'ועד כמה':1,'בחזקת מי':1,'מקור הדין':1,'הלכה':1,'המקור':1,'מקור':1,'סיכום':1,'קושיא':1,'תירוץ':1,'עוד':1,'ועוד':1,'שאלה':1,'מעשה':1,'מעשים':1,'דרשות':1,'הסבר':1,'ביאור':1,'סיום':1,'הקדמה':1,'שיטות':1,'בירור':1,'הבהרה':1,'סייג':1,'הוכחה':1,'ראיה':1,'דין':1,'דינים':1};
        var ents={},order=[];
        D.pages.forEach(function(p){p.units.forEach(function(u){if(u.k!=='nose')return;
          var t=qrPlain(qrTxt(u.a)).replace(/\s*[,.;:?!]+\s*$/,'').trim();if(!t)return;
          if(GENM[bareM(t).replace(/[^א-ת ]/g,'').trim()])return;
          var k=keyM(t);if(!k)return;
          if(!ents[k]){ents[k]={t:t,d:[]};order.push(k)}
          if(ents[k].d.indexOf(p.daf)<0)ents[k].d.push(p.daf)})});
        var sk=function(t){return bareM(t).replace(/^ו(?=[א-ת]{2})/,'').replace(/[^א-ת ]/g,'')};
        order.sort(function(a,b){var x=sk(ents[a].t),y=sk(ents[b].t);return x<y?-1:x>y?1:0});
        var mb=[],lastL='';
        order.forEach(function(k){var e=ents[k],l=sk(e.t).charAt(0);
          if(l&&l!==lastL){mb.push('<div class="mfl">'+l+'</div>');lastL=l}
          mb.push('<div class="qri qr-nose"><span class="qrt">'+ge(e.t)+'</span><span class="qrf">'+e.d.map(function(d){return ge(d)}).join(', ')+'</span></div>')});
        if(mb.length){
          var holdM=document.createElement('div');holdM.style.cssText='position:absolute;left:-3000mm;top:0';holdM.style.setProperty('display','block','important');document.body.appendChild(holdM);
          var madeM=[],bm=0,gm=0;
          while(bm<mb.length&&gm++<60){
            var mpg=document.createElement('section');mpg.className='pg qrp mfp';
            mpg.innerHTML=(madeM.length?'':'<div class="qrtt" style="left:'+MG.left+'mm;right:'+(MG.right+prof.rail)+'mm;top:'+MG.top+'mm">מפתח עניינים<small>מסכת '+ge(D.masechet||'')+'</small></div>')+
              '<div class="qrc" style="left:'+MG.left+'mm;right:'+(MG.right+prof.rail)+'mm;top:'+(MG.top+(madeM.length?0:17))+'mm;bottom:'+MG.bottom+'mm"></div>';
            holdM.appendChild(mpg);
            var mc=mpg.querySelector('.qrc'),mr=mc.getBoundingClientRect(),m0=bm;
            for(;bm<mb.length;bm++){mc.insertAdjacentHTML('beforeend',mb[bm]);var me=mc.lastElementChild,mrr=me.getBoundingClientRect();
              if(mrr.left<mr.left-1||mrr.bottom>mr.bottom+1){if(bm>m0){me.remove();break}}}
            /* אות לא תישאר לבד בתחתית עמוד */
            if(bm<mb.length&&mc.lastElementChild&&mc.lastElementChild.classList.contains('mfl')&&mc.children.length>1){mc.lastElementChild.remove();bm--}
            madeM.push(mpg)}
          if(madeM.length){var lm=madeM[madeM.length-1].querySelector('.qrc');if(lm)lm.style.columnFill='balance'}
          madeM.forEach(function(m){out.appendChild(m)});holdM.remove();
          var allPg=[].slice.call(out.querySelectorAll(':scope > .pg'));
          madeM.forEach(function(m){var k=allPg.indexOf(m)+1;m.setAttribute('data-num',k);var d=document.createElement('div');d.className='pnum';d.style.bottom=prof.footer.numberFromBottomMm+'mm';d.textContent=k;m.appendChild(d)});
          R.mafteach={entries:order.length,pages:madeM.length}}
      }catch(e){W('מפתח עניינים: '+e.message)}}
    function qrPageNum(k){var e=ORIGPG[k-1];return e&&e.getAttribute('data-num')?+e.getAttribute('data-num'):k}
    /* ---- מסכת שלמה: שער, עמוד 2 הקבוע ותוכן עניינים (לפני גוף המסכת) ---- */
    var p2frame=null;
    if(QS.get('all')==='1'){
      var toc=[];
      cols.forEach(function(c,ci){for(var i2=c.s;i2<c.e;i2++){var l=L[i2];
        if((l.kind==='perek-start'||l.co)&&l.first)toc.push({perek:l.perek,name:l.perekName,page:qrPageNum(Math.floor(ci/prof.cols)+1),daf:l.daf})}});
      /* qrend=1: שורה אחת בתוכן העניינים לעמודי השיננא שבסוף המסכת */
      var qrS=out.querySelector(':scope > .pg.qrp[data-qrstart]');
      if(qrS&&qrS.getAttribute('data-num'))toc.push({perek:'שיננא',name:'חזרה מהירה על כל פרקי המסכת',page:+qrS.getAttribute('data-num'),daf:''});
      var first=out.firstChild;
      var cov=document.createElement('section');cov.className='pg cover';
      cov.innerHTML='<div class="cv"><div class="cv1">לאוקמי גירסא</div><div class="cv2">מסכת '+ge(mname)+'</div>'+
        '<div class="cv3">מכון לאוקמי גירסא</div><div class="cv4">leokmei.com</div></div>';
      out.insertBefore(cov,first);
      var p2=document.createElement('section');p2.className='pg p2';
      var left='<div style="font-size:15px;line-height:1.5">©</div><div>כל הזכויות שמורות</div><div style="margin-top:6px">כתיבה ועריכה:</div>'+
        '<div style="font-family:\'Vilna Bold\',serif">מ. ח. מיכאל פלעג</div><div style="margin-top:6px;font-family:\'Vilna Bold\',serif">מכון לאוקמי גירסא</div>'+
        '<div dir="ltr" style="margin-top:2px">leokmei.com</div><div id="p2qr" style="width:62px;height:62px;margin-top:10px"></div>';
      var p2html=await (await fetch('print-page2.html',{cache:'no-store'})).text();
      p2html=p2html.replace('<!--LEFT-->',left);
      if(prof.footer.bookQr){
        try{await new Promise(function(ok,no){if(window.qrcode)return ok();var sc=document.createElement('script');sc.src='print-qr.js';sc.onload=ok;sc.onerror=no;document.head.appendChild(sc)});
          var qq=qrcode(0,'M');qq.addData(prof.footer.siteUrl+SLUG+'.html');qq.make();
          p2html=p2html.replace('<div id="p2qr" style="width:62px;height:62px;margin-top:10px"></div>','<div style="width:62px;height:62px;margin-top:10px">'+qq.createSvgTag({cellSize:1,margin:0,scalable:true})+'</div>')}catch(e){W('QR לעמוד 2: '+e.message)}}
      p2frame=document.createElement('iframe');p2frame.className='p2f';p2frame.setAttribute('srcdoc',p2html);
      p2.appendChild(p2frame);
      out.insertBefore(p2,first);
      var tc=document.createElement('section');tc.className='pg tocp';
      tc.innerHTML='<div class="toct">תוכן עניינים</div><div class="tocm">מסכת '+ge(mname)+'</div>'+
        toc.map(function(t){return '<div class="tocr"><span class="tn">'+ge(t.perek)+(t.name?' - '+ge(t.name):'')+'</span><span class="td"></span><span class="tp">'+t.page+'</span></div>'}).join('');
      out.insertBefore(tc,first);
      R.toc=toc;
      /* פרומפט 80 ד: "מפתח ראשי תיבות" אחרי תוכן העניינים - רק ראשי התיבות שבמסכת הזאת, בשני טורים, עם כל הפתיחות שנמצאו לכל אחד
         בגמרא (tools/abbr_build.py; פתיחה שנמצאה פעם אחת בלבד - אינה נכנסת). עמוד פתיחה (בלי מספר, כמו תוכן העניינים). ?abbr=0 - בלי */
      if(QS.get('abbr')!=='0'){
        try{
          var abr=await fetch('abbr/'+SLUG+'.json',{cache:'no-store'});
          var abj=abr.ok?await abr.json():null,ab=(abj&&abj.abbr)||{};
          var ks=Object.keys(ab).map(function(a){var ex=Object.keys(ab[a]).filter(function(e){return ab[a][e]>=2}).sort(function(x,y){return ab[a][y]-ab[a][x]}).slice(0,4);return [a,ex]})
            .filter(function(x){return x[1].length}).sort(function(x,y){return x[0].replace(/"/g,'').localeCompare(y[0].replace(/"/g,''),'he')});
          if(ks.length){
            var stA=document.createElement('style');stA.textContent='.abp .qrc{column-count:2;column-gap:8mm;column-fill:auto;column-rule:0.4pt solid #999;position:absolute;direction:rtl}'+
              '.abr{break-inside:avoid;font-family:Frank,serif;font-size:9.6pt;line-height:1.45}.abr b{font-family:Vilna,serif;font-weight:900;margin-left:1.5mm}.abr .abs{color:#888}';
            document.head.appendChild(stA);
            var hold2=document.createElement('div');hold2.style.cssText='position:fixed;left:-3000mm;top:0;display:block;visibility:hidden';document.documentElement.appendChild(hold2);   /* 10.12.2026: מחוץ ל-body - בזמן ההכנה גוף הדף מוסתר, והמדידה החזירה אפס */
            var rowsA=ks.map(function(x){return '<div class="abr"><b>'+ge(x[0])+'</b>'+x[1].map(ge).join('<span class="abs"> · </span>')+'</div>'});
            var ai=0,ag=0,abPages=[];
            while(ai<rowsA.length&&ag++<20){
              var ap=document.createElement('section');ap.className='pg tocp abp';ap.style.padding='0';
              ap.innerHTML=(abPages.length?'':'<div class="toct" style="position:absolute;left:0;right:0;top:30mm">מפתח ראשי תיבות</div><div class="tocm" style="position:absolute;left:0;right:0;top:41mm">מסכת '+ge(mname)+'</div>')+
                '<div class="qrc" style="left:30mm;right:30mm;top:'+(abPages.length?30:58)+'mm;bottom:25mm"></div>';
              hold2.appendChild(ap);var qa=ap.querySelector('.qrc'),qar=qa.getBoundingClientRect(),a0=ai;
              for(;ai<rowsA.length;ai++){qa.insertAdjacentHTML('beforeend',rowsA[ai]);var la=qa.lastElementChild.getBoundingClientRect();
                if((la.left<qar.left-1||la.bottom>qar.bottom+1)&&ai>a0){qa.lastElementChild.remove();break}}
              ap.__ok=qar.bottom-qar.top>100;(R.abDbg=R.abDbg||[]).push({qar:[qar.left,qar.right,qar.top,qar.bottom],n:ai-a0,last:qa.lastElementChild&&[qa.lastElementChild.getBoundingClientRect().left,qa.lastElementChild.getBoundingClientRect().bottom],cc:getComputedStyle(qa).columnCount,pg:[ap.getBoundingClientRect().left,ap.getBoundingClientRect().width,ap.offsetWidth]});
              abPages.push(ap)}
            if(abPages.length){var lqa=abPages[abPages.length-1].querySelector('.qrc');if(lqa)lqa.style.columnFill='balance'}
            hold2.remove();/* 10.12.2026 (מיכאל): מפתח ראשי התיבות בסוף הקובץ, אחרי מפתח העניינים. ?abbrpos=start - בהתחלה כמקודם */
            /* 10.12.2026: מדידה שהחזירה אפס (העמוד לא הוצג) - כל השורות נכנסו לעמוד אחד והטור השלישי נחתך. עכשיו זו עצירה רועשת */
            if(abPages.some(function(ap){return !ap.__ok}))W('מפתח ראשי תיבות: המדידה נכשלה - העמוד עלול להיחתך');
            abPages.forEach(function(ap){if(QS.get('abbrpos')==='start')out.insertBefore(ap,first);else out.appendChild(ap)});
            R.abbr={kinds:ks.length,pages:abPages.length}}
        }catch(e){W('מפתח ראשי תיבות: '+e.message)}}
    }
    document.body.appendChild(out);
    if(p2frame){
      await new Promise(function(ok){if(p2frame.contentDocument&&p2frame.contentDocument.readyState==='complete'&&p2frame.contentDocument.body&&p2frame.contentDocument.body.children.length)return ok();p2frame.onload=function(){ok()};setTimeout(ok,15000)});
      try{await p2frame.contentDocument.fonts.ready}catch(e){}}
    f.style.display='none';meas.remove();if(measHost)measHost.remove();if(measV)measV.remove();
    /* ---- קישורים בקובץ: סימן הפנייה -> ההערה; ציון דף -> מקומו באתר ---- */
    try{
      var siteBase=prof.footer.siteUrl+SLUG+'.html#daf=';
      [].forEach.call(out.querySelectorAll('.pg'),function(pe){
        var pr=pe.getBoundingClientRect();
        [].forEach.call(pe.querySelectorAll('sup.tm'),function(s){
          var n=s.getAttribute('data-n');if(!n)return;
          var rg=document.createRange();rg.selectNodeContents(s);
          var r=rg.getBoundingClientRect();
          if(!r.width||!r.height)return;
          var a=document.createElement('a');a.className='tml';a.setAttribute('href','#fn-'+n);a.setAttribute('title',(byN[n]&&(PUBN[n]||byN[n].sum))||'');
          a.style.cssText='left:'+(r.left-pr.left-1)+'px;top:'+(r.top-pr.top-1)+'px;width:'+(r.width+2)+'px;height:'+(r.height+2)+'px';
          pe.appendChild(a)});
        [].forEach.call(pe.querySelectorAll('b.dafmark'),function(b){
          var d=b.getAttribute('data-daf');if(!d||b.parentNode.tagName==='A')return;
          var a=document.createElement('a');a.className='dml';a.setAttribute('href',siteBase+encodeURIComponent(d));
          b.parentNode.insertBefore(a,b);a.appendChild(b)})})
    }catch(e){W('קישורים בקובץ: '+e.message)}
    TM('pages');R.cols=cols.length;R.lines=L.length;try{fnCacheSave()}catch(e){}
    /* פרומפט 95 (25.11.2026): המעוין שבתוך השורה - כיול הגובה והמרכז, והריק העודף בשורה לשני צדיו (dmFit, tools/dm_fit.js).
       רץ אחרי כל ההצרות והאיחויים ואחרי חלוקת העמודים, ולכן אינו משנה שום שבירה: כל תוספת קטנה מן הריק שבשורה עצמה */
    try{if(window.dhSepFix)dhSepFix(out,1)}catch(e){}
    try{if(window.dmFit){R.dmFit=dmFit([out]);var dmH=0;[].forEach.call(out.querySelectorAll('.pg .ptx p'),function(p){if(p.querySelector('.bkx.dm'))dmH++});R.dmParas=dmH}}catch(e){W('המעוין שבתוך השורה: '+e.message)}
    /* 9.12.2026: מעבר אחרון על הערות התוס' בעמודים המוכנים. הערה שנשארה בה מילה בודדת בשורה האחרונה (המסלול שבו נמדדה לא
       החיל עליה את הרווח הקשיח) - רווח קשיח לפני המילה האחרונה, עד שלוש, רק כשגובה ההערה ומספר חלקיה ואזור ההערות כולו אינם
       משתנים: העמוד אינו זז. מה שנשאר - "מילה בודדת בהערה" בלוח התקלות, לא בשקט. ?fnglue=0 - בלי */
    if(QS.get('fnglue')!=='0'){try{var fgl=0;
      [].forEach.call(out.querySelectorAll('.pg .pfn .fnn'),function(d){if(d.textContent.trim().length<12||!loneStrict(d))return;
        var col=d.closest('.pfn'),h0=d.getBoundingClientRect().height,rc0=d.getClientRects().length,ch0=col?col.getBoundingClientRect().height:0,html0=d.innerHTML,g=0,ok=false;
        while(g<3&&glueLastWords(d)){g++;if(!loneStrict(d)&&d.getBoundingClientRect().height<=h0+0.5&&d.getClientRects().length===rc0&&(!col||col.getBoundingClientRect().height<=ch0+0.5)){ok=true;break}}
        if(ok){fgl++;return}d.innerHTML=html0;
        var pe=d.closest('.pg');R.issues.push({type:'מילה בודדת בהערה',page:pe?+pe.getAttribute('data-num')||'':'',daf:pe?pe.getAttribute('data-daf')||'':'',detail:d.textContent.trim().slice(-30)})});
      R.fnGlueFinal=fgl}catch(e){W('מילה בודדת בהערה: '+e.message)}}
    /* ---- בודק חפיפות וחריגות (14.10.2026): מעבר על כל תיבות הטקסט בכל עמוד והשוואת המלבנים שלהן.
       חפיפה בין שני בלוקים, או בלוק שיצא מתיבת השוליים, או פריט בכותרת הרצה שעלה אל מעל המסילה - כשל, לעולם לא בשקט.
       התוצאה ב-R.overlaps / R.bounds, וכל פריט נרשם גם ב-R.issues (לוח התקלות). render_pdf.py נכשל כשיש אחד. */
    /* פרומפט 84 ג ו: בודק קבוע אחרי כל הפקה - בכל עמוד שיש בו אזור הערות בשני הטורים, הקו שבראשו באותו גובה בדיוק (עד חצי מ"מ).
       עמוד שנכשל - "קו התוס' בגובה שונה" ב-issues, ו-render_pdf עוצר את המסירה. הריק שמעל הקו נמדד בבקרת החורים ("חור בטור") */
    (function ruleAudit(){R.ruleChecked=0;R.ruleBad=0;
      [].slice.call(out.querySelectorAll('.pg')).forEach(function(pe,pn){
        var fs=[].slice.call(pe.querySelectorAll('.pfnw > .pfn'));if(fs.length!==2)return;R.ruleChecked++;
        var y=fs.map(function(x){return x.getBoundingClientRect().top});
        if(Math.abs(y[0]-y[1])>0.5*MM){R.ruleBad++;R.issues.push({type:"קו התוס' בגובה שונה",page:pn+1,daf:pe.getAttribute('data-daf')||'',detail:((Math.abs(y[0]-y[1]))/MM).toFixed(1)+' מ"מ'})}})})();
    (function auditLayout(){
      var tol=0.75,ov=[],bd=[];
      [].slice.call(out.querySelectorAll('.pg')).forEach(function(pe,pn){
        if(pe.classList.contains('cover')||pe.classList.contains('p2')||pe.classList.contains('tocp'))return;
        var pr=pe.getBoundingClientRect(),B=[],dafs=pe.getAttribute('data-daf')||'';
        function add(el,label,owner,kind){var r=el.getBoundingClientRect();
          /* שורה שחוצה את גבול הטור גזורה בידי חלון החיתוך של הטור (.ptx): רק החלק הנראה נבדק */
          var cx=el.closest('.ptx');
          if(cx){var c=cx.getBoundingClientRect();
            r={left:Math.max(r.left,c.left),right:Math.min(r.right,c.right),top:Math.max(r.top,c.top),bottom:Math.min(r.bottom,c.bottom)};
            r.width=r.right-r.left;r.height=r.bottom-r.top}
          if(r.width<1||r.height<1)return;
          B.push({l:label,o:owner,k:kind,x0:r.left-pr.left,x1:r.right-pr.left,y0:r.top-pr.top,y1:r.bottom-pr.top})}
        [].slice.call(pe.querySelectorAll('.pcol .ptx > .row')).forEach(function(row){
          var kind=(row.className.replace(/\b(row|chap1|lz)\b/g,'').trim()||'u');
          var m=row.querySelector(':scope > .main'),ps=m?[].slice.call(m.querySelectorAll(':scope > p')):[];
          var tx=(m?m.textContent:'').trim().slice(0,18);
          if(ps.length)ps.forEach(function(p){add(p,kind+': '+tx,row,'t')});else if(m)add(m,kind+': '+tx,row,'t');
          if(m&&m.classList.contains('mishna'))add(m,'תיבת משנה: '+tx,row,'box');
          [].slice.call(row.querySelectorAll(':scope > .rail .dafmark,:scope > .rail .anchor,:scope > .rail .mbox')).forEach(function(x){
            add(x,'מסילה: '+x.textContent.trim().slice(0,12),row,'r')})});
        [].slice.call(pe.querySelectorAll('.pfn')).forEach(function(x,i){add(x,'הערות שוליים',x,'f')});
        var hd=[];[].slice.call(pe.querySelectorAll('.phd > span')).forEach(function(x){add(x,'כותרת רצה: '+x.textContent.trim(),x,'h');hd.push(B[B.length-1])});
        [].slice.call(pe.querySelectorAll('.pnum,.psite')).forEach(function(x){add(x,x.className,x,'p')});
        for(var i=0;i<B.length;i++)for(var j=i+1;j<B.length;j++){
          var a=B[i],b=B[j];
          if(a.k==='p'&&b.k==='p')continue;
          if(a.o===b.o&&(a.k==='box'||b.k==='box'))continue;
          if(a.o===b.o&&a.k==='t'&&b.k==='t')continue;
          var w=Math.min(a.x1,b.x1)-Math.max(a.x0,b.x0),h=Math.min(a.y1,b.y1)-Math.max(a.y0,b.y0);
          if(w>tol&&h>tol)ov.push({page:pn+1,daf:dafs,a:a.l,b:b.l,mm:+(h/MM).toFixed(2)})}
        var xl=MG.left*MM-tol,xr=(PG.w-MG.right)*MM+tol,yt=MG.top*MM-tol,yb=(PG.h-MG.bottom)*MM+tol;
        B.forEach(function(b){
          if(b.k==='h'){if(b.x0<xl||b.x1>(PG.w-MG.right-prof.rail)*MM+tol)bd.push({page:pn+1,daf:dafs,el:b.l,why:'פריט בכותרת הרצה מעל המסילה או מחוץ לשדה הטקסט'});return}
          if(b.k==='p')return;
          if(b.x0<xl||b.x1>xr||b.y0<yt||b.y1>yb)bd.push({page:pn+1,daf:dafs,el:b.l,why:'מחוץ לשוליים'})})});
      R.overlaps=ov;R.bounds=bd;
      ov.forEach(function(o){R.issues.push({type:'חפיפה',page:o.page,daf:o.daf,detail:o.a+' <> '+o.b+' ('+o.mm+' מ"מ)'})});
      bd.forEach(function(o){R.issues.push({type:'חריגה מהשוליים',page:o.page,daf:o.daf,detail:o.el+' - '+o.why})})})();
    /* קוד QR לכל עמוד: מוביל לדף שבו העמוד מתחיל. הספרייה נטענת רק בהדפסה (print-qr.js) */
    if(prof.footer.pageQr){
      try{
        await new Promise(function(ok,no){var sc=document.createElement('script');sc.src='print-qr.js';sc.onload=ok;sc.onerror=function(){no(new Error('print-qr.js'))};document.head.appendChild(sc)});
        var pgsQ=out.querySelectorAll('.pg');
        R.pages.forEach(function(pg,k){
          var q=qrcode(0,'M');q.addData(prof.footer.siteUrl+SLUG+'.html#daf='+encodeURIComponent(pg.daf0));q.make();
          var hold=pgsQ[k]&&pgsQ[k].querySelector('.qr');
          if(hold)hold.innerHTML=q.createSvgTag({cellSize:1,margin:0,scalable:true})})
      }catch(e){W('קוד QR לא נוצר: '+e.message)}}
    window.__prnSetQr=function(list){
      var pgs=out.querySelectorAll('.pg');
      list.forEach(function(svg,k){var q=pgs[k]&&pgs[k].querySelector('.qr');if(q&&svg)q.innerHTML=svg})};
    /* ---- פרומפט 48: הקטנה ל-B5 (או לכל דף אחר) - כל עמוד A4 מוקטן כגוש אחד, בלי עימוד מחדש ----
       עמוד גוף: מלבן המקור (src: x0..x1, y0..y1 מ"מ בעמוד ה-A4) מוקטן ביחס scale, וצמוד לימין במרחק right ולמעלה במרחק top.
       שער, עמוד 2 ותוכן עניינים: כל העמוד ביחס frontScale, במרכז. ההקטנה בעיצוב (transform) ולכן וקטורית, והקישורים זזים יחד עם העמוד.
       הבודקים (חפיפות, חריגות, חורים) רצו קודם, על עמוד ה-A4 עצמו. */
    if(SHRINK){
      (function applyShrink(){
        var S=SHRINK,W=S.page.w,H=S.page.h,s=S.scale,fs=S.frontScale||Math.min(W/PG.w,H/PG.h);
        var tx=W-S.right-S.src.x1*s,ty=S.top-S.src.y0*s;
        var c=document.createElement('style');
        c.textContent='@page{size:'+W+'mm '+H+'mm;margin:0}'+
          '.shp{position:relative;width:'+W+'mm;height:'+H+'mm;overflow:hidden;contain:strict;break-after:page;page-break-after:always;break-inside:avoid;background:#fff}'+
          '.shp:last-child{break-after:auto;page-break-after:auto}'+
          '.shp > .pg{position:absolute;left:0;top:0;transform-origin:0 0;contain:strict;break-after:auto;page-break-after:auto}';
        document.head.appendChild(c);
        var n=0;
        [].slice.call(out.querySelectorAll(':scope > .pg')).forEach(function(pe){
          var w=document.createElement('div');w.className='shp';pe.parentNode.insertBefore(w,pe);w.appendChild(pe);
          var front=pe.classList.contains('cover')||pe.classList.contains('p2')||pe.classList.contains('tocp');
          /* transform ולא zoom: zoom מעמד מחדש את טורי ההערות (נמדד: מילים זזות). contain:strict מונע מ-Chrome לפצל לעמודים
             לפי גובה הפריסה שלפני ההקטנה (בלעדיו עמוד A4 של 297 מ"מ נחתך בדף של 250). b5_compare.py מוודא שאף מילה לא זזה */
          pe.style.transform=front?('translate('+((W-PG.w*fs)/2)+'mm,'+((H-PG.h*fs)/2)+'mm) scale('+fs+')'):('translate('+tx+'mm,'+ty+'mm) scale('+s+')');
          n++});
        R.shrink.pages=n;R.shrink.page=[W,H];
        R.shrink.margins={right:S.right,left:+(W-S.right-(S.src.x1-S.src.x0)*s).toFixed(2),top:S.top,bottom:+(H-S.top-(S.src.y1-S.src.y0)*s).toFixed(2)};
        R.shrink.bodyPt=+(prof.measure/prof.body.fsFromMeasure*72/25.4*s).toFixed(2);R.shrink.tosPt=+(prof.notes.pt*s).toFixed(2)})()}
    await document.fonts.ready;
    /* מדפיסים רק אחרי שהעמודים צוירו: הדפסה מיידית הניבה קובץ ריק (בלי טקסט) */
    await new Promise(function(r){requestAnimationFrame(function(){requestAnimationFrame(r)})});
    if(QS.get('pm')!=='1')await new Promise(function(r){setTimeout(r,300)});   /* פרומפט 101: במצב דפוס אין לכידת PDF - בלי ההמתנה */
    try{R.fonts=Array.from(document.fonts).map(function(f){return f.family+" "+f.weight+" "+f.status})}catch(e){}
    [].forEach.call(document.querySelectorAll('style'),function(x){if(HEAD0.indexOf(x)<0)x.setAttribute('data-prnrun','1')});
    window.__PRN.state='done';
    /* ח (פרומפט 78): שם הקובץ - "לאוקמי גירסא - מסכת תענית - B5 - עם תוס'". מה שהודפס (מסכת / פרק / דפים), הגודל, והתוס'.
       עד כאן "תענית - null - null" בהדפסת מסכת שלמה (בלי from/to), בלשונית ובבית הדפוס */
    (function(){var what;
      if(QS.get('all')==='1')what='מסכת '+mname;
      else if(PKS&&PKS.whole){var pl=(D.pages[PKS.p0]&&D.pages[PKS.p0].perek)||'';var pc=(D.chap&&D.chap[pl])||{};
        what='מסכת '+mname+' - '+pl+((pc.full||(D.pages[PKS.p0]&&D.pages[PKS.p0].perekName))?' '+(pc.full||D.pages[PKS.p0].perekName):'')}
      else{var f0=D.pages[fi]?D.pages[fi].daf:QS.get('from'),t0=D.pages[ti]?D.pages[ti].daf:(QS.get('to')||QS.get('from'));
        what='מסכת '+mname+' '+(f0===t0?f0:f0+' - '+t0)}
      var sz=SHRINK?'B5':'A4';
      document.title='לאוקמי גירסא - '+what+' - '+sz+(withTos?" - עם תוס'":'')})();
    /* פרומפט 51 (16.11.2026): הדפסה בדפדפן עצמו, בלי שרת. הדף נפתח בחלון חדש עם autoprint=1, מעמד במנוע הזה,
       ופותח את חלון ההדפסה של הדפדפן (שם בוחרים מדפסת או "שמירה כ-PDF"). */
    /* פרומפט 86: ההדפסה הושלמה - נרשמת, ופס ההתקדמות אומר "מוכן". אחרי שחלון ההדפסה של הדפדפן נסגר, הפס יורד והעמודים נראים */
    /* 23.11.2026 (מיכאל: "לא מדפיס מצב חוברת למרות שלחצתי"): החוברת ו"שניים בעמוד" נעשו רק בהפקה בשרת (pdf-lib על הקובץ),
       ו"הדפס" בדפדפן התעלם מהבחירה. מעכשיו גם בדפדפן: אותם עמודים בדיוק, מוקטנים ביחס אחיד (0.707) לחצי גיליון A4 לרוחב,
       באותו סדר עמודים (prnImpOrder) */
    var LAYQ=QS.get('lay');
    if((LAYQ==='book'||LAYQ==='2up')&&!SHRINK){
      var IOUT=document.getElementById('prnout'),IPG=[].slice.call(IOUT.children).filter(function(x){return x.classList.contains('pg')||x.classList.contains('shp')});
      var ist=document.createElement('style');ist.setAttribute('data-prnrun','1');
      ist.textContent='@page{size:297mm 210mm;margin:0}'+
        /* 24.11.2026 (מיכאל: "יוצא שניים בעמוד בצורה מוזרה, לא כמו שזה נראה במסך"): בלי contain:strict ה-Chrome מפצל
           לעמודים לפי גובה הפריסה שלפני ההקטנה (297 מ"מ בתוך חצי גיליון של 210), והעמודים יצאו זזים וחתוכים בהדפסה בלבד.
           כמו ב-B5 (applyShrink): contain:strict, עוגן בפינה וההקטנה מן הפינה, ובלי break-inside על העמוד */
        'html.prn,html.prn body,body.prn,#prnout{width:297mm!important;margin:0!important;padding:0!important}'+
        '#prnout{direction:ltr!important}'+
        '.imps{position:relative;width:297mm;height:210mm;overflow:hidden;display:flex;direction:ltr;background:#fff;contain:strict;break-after:page;page-break-after:always;break-inside:avoid;margin:0}'+
        '.imps:last-child{break-after:auto;page-break-after:auto}'+
        '.imph{position:relative;width:148.5mm;height:210mm;overflow:hidden;flex:none;contain:strict}'+
        '.imph>.pg,.imph>.shp{position:absolute!important;left:0!important;top:0!important;margin:0!important;transform-origin:0 0!important;transform:scale(.7070)!important;contain:strict;break-after:auto!important;page-break-after:auto!important;break-inside:auto!important}'+
        '@media print{.imph>.pg,.imph>.shp{break-inside:auto!important}}';
      document.head.appendChild(ist);
      var ifr=document.createDocumentFragment();
      prnImpOrder(IPG.length,LAYQ).forEach(function(sd){var sh=document.createElement('div');sh.className='imps';
        sd.forEach(function(p){var h=document.createElement('div');h.className='imph';if(p)h.appendChild(IPG[p-1]);sh.appendChild(h)});
        ifr.appendChild(sh)});
      IOUT.innerHTML='';IOUT.appendChild(ifr);R.imposed={mode:LAYQ,pages:IPG.length};
      document.title+=LAYQ==='book'?' - חוברת A5':' - שניים בעמוד'}
    if(window.__prnLog&&window.__prnLog.state==='start'){var PL=window.__prnLog;PL.state='done';PL.secs=Math.round(performance.now()/100)/10;PL.pages=R.pages.length;prnPost('/prn/log',PL,6000)}
    if(QS.get('autoprint')==='1'){
      prnProg('מוכן, נפתח חלון ההדפסה',1);
      setTimeout(function(){try{window.print()}catch(e){}setTimeout(prnProgHide,300)},250)}
    else prnProgHide()
  }

  /* ---------- עיצוב מצב ההדפסה ---------- */
  if(ON){
    window.__PRN_ON=1;
    render=function(){};          /* build() אינו מצייר את התצוגה הרגילה */
    var st=document.createElement('style');
    st.textContent=
      '@page{size:210mm 297mm;margin:0}'+
      "@font-face{font-family:'Vilna';src:url(fonts/vilna-l.woff2) format('woff2'),url(fonts/vilna-l.otf);font-weight:300;font-display:block}"+
      'html.prn,html.prn body,body.prn{margin:0;padding:0;background:#fff;height:auto;overflow:visible;display:block;color:#000}'+
      /* פרומפט 86: פס ההתקדמות (#prnprog) נשאר גלוי על המסך בזמן העימוד; בהדפסה עצמה הוא מוסתר (@media print בעיצוב שלו) */
      'body:not(.prn) > *:not(#flow):not(#prnprog):not(script):not(style){display:none!important}'+
      'body.prn > *:not(#prnout):not(#prnmeas):not(#prnmh):not(#prnsq):not(#flow):not(#prnprog):not(script):not(style){display:none!important}'+
      'body #flow,body #prnsq{position:absolute;top:0;right:0;height:auto;min-height:0;overflow:visible;padding:0;margin:0;'+
        'columns:auto;column-count:1;column-width:auto;column-gap:0;column-rule:0;background:#fff;visibility:hidden;direction:rtl;'+
        '--gut:0;display:block}'+
      '#flow .row{break-inside:auto}'+
      '#flow .row.pcont .main{font-family:Vilna,serif;font-weight:400;font-size:6.5pt;line-height:var(--lhpx);text-align:right}'+
      '#prnout{position:static;direction:rtl}'+
      '.pg{position:relative;width:210mm;height:297mm;overflow:hidden;break-after:page;page-break-after:always;background:#fff;color:#000}'+
      '.pg:last-child{break-after:auto;page-break-after:auto}'+
      '.pg *{color:#000!important;text-shadow:none}'+
      '.pcol{position:absolute;direction:rtl}'+
      '.ptx{position:relative;overflow:hidden;width:100%}'+
      '.pfnw{position:absolute;left:0;bottom:0}'+
      /* פרומפט 72: רצועת ההדרן - שורה אחת ממורכזת על פני שני הטורים */
      '.phadw .ptx .row{display:block!important;position:static!important;margin:0!important}.phadw .ptx .row>.rail{display:none!important}'+
      '.phadw .ptx .row>.main{text-align:center!important;text-align-last:center!important;width:auto!important;margin:0!important}'+
      '#prnmeas{position:absolute;left:0;top:0;visibility:hidden;contain:layout style}'+
      /* ג (6.11.2026): הערה עוברת באמצעה מטור ההערות הימני לשמאלי שתחת אותו טור, כמו בוילנא - בלי "המשך"; שתי שורות לפחות בכל צד, והטורים מתאזנים */
      /* פרומפט 84 א: הזחה תלויה לשורות ההמשך (1.25 רוחב אות של הטקסט הרץ), ושורת רעיון קצרה (שורה-שתיים) צמודה לימין בלי מתיחה */
      /* פרומפט 104 ט (מיכאל: "לא יותר ממילימטר או שניים"): 1.5 מ"מ ב-A4 (גוף 77.5/19.103 = 4.06 מ"מ לאות, ולכן 0.37em), ויחסית לגוף בשאר הפרופילים */
      'html.prn .main p.hg{padding-right:0.37em;text-indent:-0.37em}'+
      'html.prn .main p.rag{text-align:right!important;text-align-last:right!important}'+
      '.pfn .fnn{break-inside:auto;orphans:2;widows:2;margin:0}'+
      '.pfn{direction:rtl;text-align:justify;hyphens:none;column-fill:balance}'+
      '.pfn.one{column-count:1!important}'+
      '.pnum{position:absolute;left:0;right:0;text-align:center;line-height:1}'+
      '.psite{position:absolute;display:flex;align-items:flex-end;gap:1.5mm;direction:ltr;line-height:1}'+
      '.phd{position:absolute;display:grid;grid-template-columns:1fr auto 1fr;column-gap:4mm;align-items:baseline;line-height:1;white-space:nowrap}'+
      '.phd>span:first-child{justify-self:start}.phd>span:nth-child(2){justify-self:center}.phd>span:last-child{justify-self:end}'+
      /* ג (פרומפט 78): משקל אחד בכל העמודים - בלי סינתזה ובלי ירושה ממקום אחר */
      '.phd,.phd *{font-synthesis:none}.phd>span{font-weight:inherit}.phd .phr{font-size:.72em}'+
      '.psite .qr{display:block}.psite .qr svg{display:block;width:100%;height:100%}'+
      '.pg.cover .cv{position:absolute;left:0;right:0;top:78mm;text-align:center}'+
      '.cv1{font-family:Franknatan,Vilna,serif;font-size:46pt;line-height:1.1}'+
      '.cv2{font-family:Vilna,serif;font-weight:900;font-size:30pt;margin-top:10mm}'+
      '.cv3{font-family:Vilna,serif;font-weight:700;font-size:15pt;margin-top:60mm}'+
      '.cv4{font-family:Frank,serif;font-size:11pt;margin-top:3mm;direction:ltr}'+
      '.pg.p2{background:#fff}.p2f{position:absolute;right:0;top:0;width:512px;height:840px;border:0;transform-origin:top right;transform:scale(1.3363)}'+
      '.pg.tocp{padding:30mm 30mm 0 30mm;box-sizing:border-box}'+
      '.toct{font-family:Vilna,serif;font-weight:900;font-size:22pt;text-align:center}'+
      '.tocm{font-family:Vilna,serif;font-weight:700;font-size:13pt;text-align:center;margin:3mm 0 12mm}'+
      '.tocr{display:flex;align-items:baseline;gap:2mm;font-family:Vilna,serif;font-weight:500;font-size:12pt;line-height:1.9}'+
      '.tocr .td{flex:1;border-bottom:1px dotted #000;transform:translateY(-3px)}.tocr .tp{font-weight:900}'+
      '@media print{.pg{break-inside:avoid}}';
    document.head.appendChild(st);
    /* ההרצה אחרי טעינת כל הסקריפטים (הזנב הפרטי של המסכת, build ושאר הקוד של הדף): קודם לכן נתוני התוספות עדיין אינם קיימים,
       וקוד אחר של הדף עלול לשנות את גוף המסמך אחרי העימוד */
    /* 6.11.2026: קודם מחכים שהתיקונים שפורסמו יוחלו (window.__LIVE, ראה netInit), ורק אז מעמדים. עד 25 שניות. */
    /* 8.11.2026: בלי הפקה שקטה בלי התיקונים. אם התיקונים לא נטענו בזמן, או שנטענה גרסה ישנה מזו שהמנהל ראה
       (et), ההפקה נעצרת בהודעה - ולא מוציאה קובץ חסר. */
    var go=function(){var late=false;
      prnProg('טוען את התיקונים האחרונים...',0.05);
      Promise.race([Promise.resolve(window.__LIVE).then(function(){return 'ok'}),new Promise(function(r){setTimeout(function(){late=true;r('late')},50000)})]).catch(function(){return 'ok'}).then(function(w){
        var et=+(new URLSearchParams(location.search).get('et')||0);
        if(window.__LIVE&&w==='late'){window.__PRN={state:'error',error:'התיקונים שפורסמו לא נטענו בזמן. נסה שוב בעוד דקה'};prnFail('התיקונים האחרונים לא נטענו בזמן');return}
        if(window.__LIVE&&et&&(window.__LIVET||0)<et){window.__PRN={state:'error',error:'התיקונים האחרונים עוד לא הגיעו לשירות ההדפסה. נסה שוב בעוד דקה'};prnFail('התיקונים האחרונים עוד לא הגיעו');return}
        go2()})};
    /* פרומפט 49: במצב דפוס - עימוד חוזר בלי טעינה מחדש של הדף (אחרי עריכה). מה שהעימוד הקודם הוסיף לדף מוסר קודם */
    /* 24.11.2026: עימוד חוזר יכול לקבל הגדרות חדשות (תוס', גודל דף) - בלי לטעון את הדף מחדש */
    if(QS.get('pm')==='1')window.__prnRerun=function(opt){
      if(opt)Object.keys(opt).forEach(function(k){QS.set(k,String(opt[k]))});
      [].forEach.call(document.querySelectorAll('style[data-prnrun]'),function(x){x.remove()});
      ['prnout','prnmeas','prnsq'].forEach(function(id){var e=document.getElementById(id);if(e)e.remove()});
      return runPrint().catch(function(e){window.__PRN={state:'error',error:String(e&&e.message||e),report:(window.__PRN&&window.__PRN.report)||null};throw e})};
    if(window.__prnRerun)window.__prnRerun.opts=1;
    /* פרומפט 86: כישלון אינו שתיקה - פס ההתקדמות אומר מה קרה ומה לעשות, וההדפסה נרשמת "נכשלה" */
    var prnFail=function(msg){prnProgEnd('ההדפסה לא הצליחה',msg+'. אפשר לסגור את החלון ולנסות שוב בעוד רגע; אם זה חוזר - לנסות טווח קטן יותר (דף או עמוד).',true);
      var L0=window.__prnLog;if(L0&&L0.state==='start'){L0.state='error';L0.err=String(msg).slice(0,150);L0.secs=Math.round(performance.now()/100)/10;prnPost('/prn/log',L0,6000)}};
    var go2=function(){setTimeout(function(){runPrint().catch(function(e){window.__PRN={state:'error',error:String(e&&e.message||e),report:(window.__PRN&&window.__PRN.report)||null};
      prnFail(String(e&&e.message||e));
      try{console.error('[print] '+e)}catch(x){}})},100)};
    if(document.readyState==='complete')go();else window.addEventListener('load',go);
  }

  /* ---------- חלון ההדפסה (הלומד) ---------- */
  var PRINT_API='https://leokmei-print.m7654301.workers.dev';
  /* הגבלת הדפסה (13.10.2026): מבקר רגיל מדפיס פרק אחד לכל היותר בכל הפקה, עם תוספות או בלעדיהן;
     מנהל - בלי הגבלה. האכיפה האמיתית ב-Worker; כאן רק הממשק, שאינו מציג למבקר אפשרות שתיחסם. */
  var ONE_MSG='ניתן להדפיס פרק אחד בכל פעם';
  function isAdm(){try{return typeof isAdmin==='function'&&!!isAdmin()}catch(e){return false}}
  function admHdr(){try{var k=localStorage.getItem('lg-adm')||'';return (k&&!/[^\x00-\xff]/.test(k))?{'x-admin-key':k}:{}}catch(e){return {}}}
  function perekKey(p){return (p.perek||'')+'|'+(p.perekName||'')}
  /* פרומפט 80 ג: "חזרה מהירה" כעמוד נפרד באתר - <מסכת>.html?qr=1 (כל הפרקים) או ?qr=1&qrp=3 (פרק אחד). אותו תוכן כמו בהדפסה,
     וכל ציון דף מוביל אל מקומו בדף המסכת. (הכפתורים באתר - פרומפט 81) */
  if(!ON&&QS.get('qr')==='1'){
    var qrShow=function(){
      if(typeof D==='undefined'||!D.pages)return setTimeout(qrShow,200);
      var st=document.createElement('style');st.textContent=QR_CSS+'#qrv{position:fixed;inset:0;z-index:9999;background:#fff;overflow:auto}'+
        '#qrv .qrtop{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:8px 16px;display:flex;justify-content:space-between;align-items:center;font-family:Vilna,serif;font-weight:700}'+
        '#qrv a{color:inherit;text-decoration:none}#qrv .qrf a{color:#4d4d4d}#qrv .qrw{font-size:17px}#qrv .qrmh{font-size:1.12em}#qrv .qr-dh{font-size:1em}#qrv .qr-nose{font-size:.95em}#qrv .qrns{font-size:.9em}#qrv .qrf{font-size:.8em}';
      document.head.appendChild(st);
      var M=perekMap(),only=+QS.get('qrp')||0,h='';
      for(var n=1;n<=M.np;n++){if(only&&n!==only)continue;var d=qrData(n),b=qrBlocks(d);if(!b.length)continue;
        var lab=d.lab||{},CH=(D.chap&&D.chap[lab.perek])||{};
        h+='<h2>'+ge(lab.perek||('פרק '+qrHeb(n)))+((CH.full||lab.perekName)?' - '+ge(CH.full||lab.perekName):'')+'</h2><div class="qrc">'+b.join('')+'</div>'}
      var v=document.createElement('div');v.id='qrv';v.dir='rtl';
      v.innerHTML='<div class="qrtop"><span>חזרה מהירה · מסכת '+ge(D.masechet||'')+'</span><a href="'+location.pathname+'">חזרה לדף ←</a></div><div class="qrw">'+(h||'<p>אין פרק להצגה</p>')+'</div>';
      [].forEach.call(v.querySelectorAll('.qrf'),function(f){var t=f.textContent.trim();if(t)f.innerHTML='<a href="'+location.pathname+'#daf='+encodeURIComponent(t)+'">'+ge(t)+'</a>'});
      document.body.appendChild(v);document.title='חזרה מהירה · '+(D.masechet||'')};
    if(document.readyState==='complete')setTimeout(qrShow,0);else window.addEventListener('load',qrShow)}
  if(!ON){
    function dafParts(key){var m=/^(.*?)([.:])$/.exec(key||'');return m?{base:m[1],amud:m[2]===':'?'ב':'א',mark:m[2]}:null}
    function textPages(){var o=[];D.pages.forEach(function(p,i){if(p.units&&p.units.length)o.push(i)});return o}
    function prnCss(){
      if(document.getElementById('prn-css'))return;
      var c=document.createElement('style');c.id='prn-css';
      c.textContent=
        '#prnd{position:fixed;inset:0;z-index:60;display:none;align-items:center;justify-content:center;background:rgba(10,20,40,.55);direction:rtl}'+
        '#prnd.open{display:flex}'+
        '#prnd .pbox{background:var(--paper,#fbf8f1);color:var(--ink,#1d1a16);width:min(30em,94vw);max-height:92vh;overflow:auto;border-radius:10px;border:1px solid #c9bfa6;box-shadow:0 10px 40px rgba(0,0,0,.35);padding:1em 1.2em 1.1em;font-family:inherit;font-size:16px;line-height:1.5}'+
        '#prnd h2{margin:0 0 .5em;font-size:1.15em;color:#7a5a14}'+
        '#prnd .pr{display:flex;flex-wrap:wrap;gap:.35em .9em;margin:.3em 0}'+
        '#prnd label{display:inline-flex;align-items:center;gap:.35em;cursor:pointer}'+
        '#prnd select{font:inherit;padding:.15em .4em;border:1px solid #c9bfa6;border-radius:5px;background:#fff;color:inherit;min-height:34px}'+
        '#prnd .pnote{color:#7a6f58;font-size:.88em;margin:.2em 0}'+
        '#prnd .pcnt{margin:.6em 0;font-weight:700}'+
        '#prnd .pbtn{display:flex;gap:.6em;margin-top:.8em}'+
        '#prnd button{font:inherit;padding:.4em 1.1em;border-radius:6px;border:1px solid #a98a36;background:#fff;cursor:pointer;min-height:38px}'+
        '#prnd button.go{background:#c9a24a;color:#2b2620;font-weight:700}'+
        '#prnd button:disabled{opacity:.55;cursor:default}'+
        '#prnd .pbar{height:8px;border-radius:4px;background:#e8e0cc;overflow:hidden;margin-top:.6em;display:none}'+
        '#prnd .pbar i{display:block;height:100%;width:40%;background:#c9a24a;animation:prnbar 1.1s linear infinite}'+
        '@keyframes prnbar{0%{margin-right:-40%}100%{margin-right:100%}}'+
        '#prnd .perr{color:#a83c2f;margin-top:.5em}';
      document.head.appendChild(c)}
    var PRD=null,PRSEL={};
    window.prnOpen=function(){
      prnCss();
      var tp=textPages();
      if(!tp.length)return;
      var ADM=isAdm();
      if(PRD&&PRD.getAttribute('data-adm')!==(ADM?'1':'0')){PRD.remove();PRD=null}
      if(!PRD){
        PRD=document.createElement('div');PRD.id='prnd';PRD.setAttribute('data-adm',ADM?'1':'0');
        PRD.innerHTML=
          '<div class="pbox" role="dialog" aria-modal="true" aria-label="הדפסה ל-PDF">'+
          '<h2>הדפסה (שני טורים)</h2>'+
          '<div class="pr" id="prn-type">'+
            /* פרומפט 86: מבקר - פרק אחד לכל היותר. "מסכת שלמה" רק למנהל */
            (ADM?'<label><input type="radio" name="prt" value="all">מסכת שלמה</label>':'')+
            '<label><input type="radio" name="prt" value="perek">'+(ADM?'פרק':'פרק שלם')+'</label>'+
            '<label><input type="radio" name="prt" value="daf">דף אחד (שני עמודיו)</label>'+
            '<label><input type="radio" name="prt" value="amud">עמוד אחד</label>'+
            '<label><input type="radio" name="prt" value="range">'+(ADM?'מדף ועמוד עד דף ועמוד':'חלק מן הפרק: מדף ועמוד עד דף ועמוד')+'</label></div>'+
          '<div class="pr" id="prn-perek"><label>פרק <select id="prn-p"></select></label></div>'+
          '<div class="pr" id="prn-from"><label>מדף <select id="prn-fd"></select></label><label>עמוד <select id="prn-fa"></select></label></div>'+
          '<div class="pr" id="prn-to"><label>עד דף <select id="prn-td"></select></label><label>עמוד <select id="prn-ta"></select></label></div>'+
          '<div class="pr" id="prn-tl"><label><input type="radio" name="prtos" id="prn-tos-n" value="0" checked>בלי תוס\'</label>'+
            '<label><input type="radio" name="prtos" id="prn-tos-y" value="1">עם תוס\' (הערות שוליים)</label></div>'+
          '<div class="pr"><label><input type="checkbox" id="prn-dup">דו-צדדי (שוליים פנימיים רחבים יותר לכריכה)</label></div>'+
          /* 6.11.2026: פריסה למנהל בלבד. כל עמוד A4 מוקטן באותו יחס (0.707) לחצי גיליון A4 לרוחב, כלומר A5; היחסים בדף נשמרים */
          /* 16.11.2026 (פרומפט 51 בצ'אט): גודל דף B5 בחלון ההדפסה עצמו, לצד A4. הפרופילים b5 ו-b5-large כבר קיימים */
          '<div class="pr" id="prn-paper"><span>גודל דף:</span><label><input type="radio" name="prpaper" value="a4" checked>A4</label>'+
            '<label><input type="radio" name="prpaper" value="b5">B5</label>'+
            /* פרומפט 103 (29.11.2026): חוברת כיס 9x13 - טור אחד, גמרא בלבד. בבחירתה התוס' כבויות ונעולות והפריסה מוסתרת */
            '<label><input type="radio" name="prpaper" value="k9">חוברת כיס 9x13 (בלי תוס\')</label></div>'+
          /* פרומפט 56 (17.11.2026): גודל אחד. אין בורר גודל אות, לא לגולש ולא למנהל */
          (ADM?'<div class="pr" id="prn-lay"><span>פריסה:</span><label><input type="radio" name="prlay" value="a4" checked>A4 רגיל</label>'+
            '<label><input type="radio" name="prlay" value="2up">שניים בעמוד</label>'+
            '<label><input type="radio" name="prlay" value="book">הדפס לחוברת (A5, כריכה מימין)</label></div>'+
            '<div class="pnote" id="prn-ln" hidden>להדפיס על A4 לרוחב, דו-צדדי, היפוך בצד הקצר, בגודל 100%; לקפל באמצע ולהדק.</div>':'')+
          '<div class="pnote" id="prn-tn"></div>'+
          '<div class="pcnt" id="prn-cnt"></div>'+
          (ADM?'':'<div class="pnote" id="prn-day"></div>')+
          '<div class="pbar" id="prn-bar"><i></i></div>'+
          '<div class="perr" id="prn-err" hidden></div>'+
          '<div class="pnote">"הדפס" פותח את העמודים בחלון חדש ואת חלון ההדפסה של הדפדפן. שם בוחרים מדפסת, או "שמירה כ-PDF".</div>'+
          '<div class="pbtn"><button class="go" id="prn-pr" type="button">הדפס</button>'+(ADM?'<button id="prn-go" type="button">הפק קובץ PDF בשרת</button>':'')+'<button id="prn-x" type="button">סגור</button></div>'+
          '</div>';
        document.body.appendChild(PRD);
        PRD.addEventListener('click',function(e){if(e.target===PRD)prnClose()});
        document.getElementById('prn-x').onclick=prnClose;
        document.getElementById('prn-pr').onclick=prnPrint;
        if(document.getElementById('prn-go'))document.getElementById('prn-go').onclick=prnGo;
        document.addEventListener('keydown',function(e){if(e.key==='Escape'&&PRD.classList.contains('open'))prnClose()});
        prnFill();
        [].forEach.call(PRD.querySelectorAll('input,select'),function(x){x.addEventListener('change',prnSync)})}
      var cur=0;try{cur=+document.getElementById('dafsel').value||0}catch(e){}
      var key=D.pages[cur]&&D.pages[cur].daf;
      var pp=dafParts(key);
      if(pp){var fd=document.getElementById('prn-fd'),fa=document.getElementById('prn-fa');
        var o=[].slice.call(fd.options).map(function(x){return x.value});
        if(o.indexOf(pp.base)>-1){fd.value=pp.base;prnAmud(fd,fa);fa.value=pp.amud;
          var td=document.getElementById('prn-td'),ta=document.getElementById('prn-ta');
          td.value=pp.base;prnAmud(td,ta);ta.value=pp.amud}}
      if(!ADM){      /* בחירת הפרק הנוכחי, ורשימות הדפים מוגבלות אליו */
        var cp=D.pages[cur]?perekKey(D.pages[cur]):'';
        var ps=document.getElementById('prn-p');
        if(cp&&[].slice.call(ps.options).some(function(o){return o.value===cp}))ps.value=cp;
        prnDafs();
        if(pp&&dafInPerek(pp.base+pp.mark,ps.value)){
          var fd2=document.getElementById('prn-fd'),fa2=document.getElementById('prn-fa'),td2=document.getElementById('prn-td'),ta2=document.getElementById('prn-ta');
          fd2.value=pp.base;prnAmud(fd2,fa2);fa2.value=pp.amud;td2.value=pp.base;prnAmud(td2,ta2);ta2.value=pp.amud}}
      var r=PRD.querySelector('input[name=prt][value=amud]');if(r)r.checked=true;
      PRD.classList.add('open');
      prnSync()};
    /* ---- "להורדה" (23.12.2026, מיכאל: "שלא יהיה מצב של הדפסה, אלא כפתור בולט שכתוב עליו להורדה, מורידים את הקובץ ובזה תם הטקס") ----
       פרק או דף ("תעשה אפשרות להוריד דף או להוריד פרק"), A4 בשני טורים, עם תוספות או בלי, בלי חלון הדפסה.
       דף - שירות ההפקה (leokmei-print, fd=1) מכין אותו בכעשר שניות, ובפעם הבאה הוא יורד מן המטמון שלו.
       פרק - הקובץ שכבר מוכן באתר (פרומפט 115, print/<מסכת>/...), בלי עימוד בדפדפן. אין כאן השוואת חתימה: אחרי עריכה יורד הנוסח המוכן האחרון, עד שהתור בענן מחליף אותו.
       הגבלת המבקר (פרק אחד ביום) והרישום בנתוני ההדפסות - כמו בהדפסה. */
    var DLD=null,DLM=null,DLP=null,DLBUSY=0,DLT=0;
    var DL_MSG='אפשר להוריד ביום פרק אחד, או דפים מתוך אותו פרק. מחר אפשר להוריד מפרק נוסף.';
    function dlCss(){
      prnCss();if(document.getElementById('dl-css'))return;
      var c=document.createElement('style');c.id='dl-css';
      var X='html body #dlnd';
      c.textContent=
        X+'{position:fixed;inset:0;z-index:60;display:none;align-items:center;justify-content:center;background:rgba(10,20,40,.55);direction:rtl}'+
        X+'.open{display:flex}'+
        X+' .dbox{background:var(--paper,#fbf8f1);color:var(--ink,#1d1a16);width:min(25em,92vw);max-height:92vh;overflow:auto;border-radius:12px;border:1px solid #c9bfa6;box-shadow:0 10px 40px rgba(0,0,0,.35);padding:1.1em 1.3em 1.2em;font-size:17px;line-height:1.5;text-align:center}'+
        X+' h2{margin:0 0 .6em;font-size:1.3em;color:#7a5a14}'+
        X+' label{display:block;margin-bottom:.9em}'+
        X+' select{font:inherit;width:100%;padding:.35em .5em;border:1px solid #c9bfa6;border-radius:7px;background:#fff;color:#1d1a16;min-height:44px}'+
        X+' .dty{display:flex;gap:0;margin:0 0 .9em;border:1px solid #a98a36;border-radius:9px;overflow:hidden}'+
        X+' .dty button{flex:1 1 0;min-height:44px;border:0;border-radius:0;background:#fff;color:#4a4335;font-weight:600}'+
        X+' .dty button[aria-pressed=true]{background:#173a58;color:#f9e08a;font-weight:700}'+
        X+' [hidden]{display:none!important}'+
        X+' .dgo{display:flex;gap:.7em}'+
        X+' button{font:inherit;cursor:pointer;border-radius:9px}'+
        X+' .dgo button{flex:1 1 0;min-height:62px;font-weight:700;font-size:1.08em;border:1px solid #a98a36;background:#e2bb55;color:#1d1a16}'+
        X+' .dgo button:hover:not(:disabled){background:#efcf77}'+
        X+' .dgo button:disabled{opacity:.45;cursor:default}'+
        X+' .dst{min-height:1.5em;margin:.8em 0 .3em}'+
        X+' .dst.bad{color:#a83c2f}'+
        X+' .dst a{color:#1f4f7a;text-decoration:underline}'+
        X+' .dx{border:0;background:transparent;color:#6b6250;padding:.4em 1.2em;min-height:40px}';
      document.head.appendChild(c)}
    function dlSt(t,bad){var s=document.getElementById('dl-st');if(!s)return;s.textContent=t||'';s.className='dst'+(bad?' bad':'')}
    /* fresh - עוקף את המטמון: אחרי שקובץ הוחלף, הרשימה הישנה מפנה לקובץ שכבר אינו */
    function dlMan(fresh){
      return prnFetchT('print/'+SLUG+'.json'+(fresh?'?t='+Date.now():''),15000,{cache:'no-cache'})
        .then(function(r){if(!r.ok)throw new Error('רשימת הקבצים: '+r.status);return r.json()}).then(function(m){DLM=m;return m})}
    function dlEnt(n,tos){var c=DLM&&DLM.ch&&DLM.ch[n];return (c&&c[tos?'a4t1':'a4t0'])||null}
    /* הדפים: לכל דף העמוד הראשון והאחרון שיש בהם טקסט, והפרק של ראש הדף */
    function dlDafs(){var o=[],by={};
      textPages().forEach(function(i){var q=dafParts(D.pages[i].daf);if(!q||!/^[א-ת]{1,3}$/.test(q.base))return;
        var e=by[q.base];if(!e){e=by[q.base]={d:q.base,from:D.pages[i].daf,pk:perekKey(D.pages[i])};o.push(e)}
        e.to=D.pages[i].daf});
      return o}
    function dlDaf(){var v=document.getElementById('dl-d').value;return dlDafs().filter(function(e){return e.d===v})[0]}
    function dlType(d){DLT=d?1:0;
      document.getElementById('dl-tp').setAttribute('aria-pressed',d?'false':'true');document.getElementById('dl-td').setAttribute('aria-pressed',d?'true':'false');
      document.getElementById('dl-p').hidden=!!d;document.getElementById('dl-d').hidden=!d;dlSt('');dlSync()}
    function dlSync(){
      ['dl-tp','dl-td','dl-p','dl-d'].forEach(function(id){document.getElementById(id).disabled=!!DLBUSY});
      if(DLT){var e=dlDaf(),ht=!!e&&tosItems().some(function(it){return it.daf===e.from||it.daf===e.to});
        document.getElementById('dl-y').disabled=DLBUSY||!ht;document.getElementById('dl-n').disabled=DLBUSY||!e;
        if(!DLBUSY)dlSt(ht?'':'בדף הזה אין תוספות.');
        return}
      var n=perekNum(document.getElementById('dl-p').value),y=document.getElementById('dl-y'),x=document.getElementById('dl-n');
      y.disabled=DLBUSY||(!!DLM&&!dlEnt(n,1));x.disabled=DLBUSY||(!!DLM&&!dlEnt(n,0));
      if(DLBUSY||!DLM)return;
      if(!dlEnt(n,1)&&!dlEnt(n,0))dlSt('הקובץ של הפרק הזה עדיין בהכנה. נסו שוב בעוד כמה דקות.',1);
      else dlSt(dlEnt(n,1)?'':'לפרק הזה אין עדיין קובץ עם תוספות.')}
    function dlClose(){if(DLD)DLD.classList.remove('open')}
    window.dlOpen=function(){
      var ps=[],seen={};
      textPages().forEach(function(i){var p=D.pages[i],k=perekKey(p);if((p.perek||p.perekName)&&!seen[k]){seen[k]=1;ps.push([k,(p.perek||'')+(p.perekName?' - '+p.perekName:'')])}});
      if(!ps.length)return;
      dlCss();
      if(!DLD){
        DLD=document.createElement('div');DLD.id='dlnd';
        DLD.innerHTML='<div class="dbox" role="dialog" aria-modal="true" aria-label="להורדה">'+
          '<h2>להורדה - מסכת '+ge(D.masechet||'')+'</h2>'+
          '<div class="dty" role="group" aria-label="מה להוריד"><button id="dl-tp" type="button" aria-pressed="true">פרק</button><button id="dl-td" type="button" aria-pressed="false">דף</button></div>'+
          '<label><select id="dl-p" aria-label="פרק"></select><select id="dl-d" aria-label="דף" hidden></select></label>'+
          '<div class="dgo"><button id="dl-y" type="button">עם תוספות</button><button id="dl-n" type="button">בלי תוספות</button></div>'+
          '<div class="dst" id="dl-st" role="status"></div><button class="dx" id="dl-x" type="button">סגור</button></div>';
        document.body.appendChild(DLD);
        document.getElementById('dl-p').innerHTML=ps.map(function(x){return '<option value="'+ge(x[0])+'">'+ge(x[1])+'</option>'}).join('');
        document.getElementById('dl-d').innerHTML=dlDafs().map(function(e){return '<option value="'+ge(e.d)+'">דף '+ge(e.d)+'</option>'}).join('');
        document.getElementById('dl-p').onchange=document.getElementById('dl-d').onchange=function(){dlSt('');dlSync()};
        document.getElementById('dl-tp').onclick=function(){dlType(0)};
        document.getElementById('dl-td').onclick=function(){dlType(1)};
        document.getElementById('dl-y').onclick=function(){dlGet(1)};
        document.getElementById('dl-n').onclick=function(){dlGet(0)};
        document.getElementById('dl-x').onclick=dlClose;
        DLD.addEventListener('click',function(e){if(e.target===DLD)dlClose()});
        document.addEventListener('keydown',function(e){if(e.key==='Escape')dlClose()})}
      var cur=0;try{cur=+document.getElementById('dafsel').value||0}catch(e){}
      var ck=D.pages[cur]?perekKey(D.pages[cur]):'';
      if(seen[ck])document.getElementById('dl-p').value=ck;
      var cq=D.pages[cur]&&dafParts(D.pages[cur].daf);
      if(cq&&dlDafs().some(function(e){return e.d===cq.base}))document.getElementById('dl-d').value=cq.base;
      DLD.classList.add('open');dlSt('');dlSync();
      try{document.getElementById(DLT?'dl-td':'dl-tp').focus({preventScroll:true})}catch(e){}
      DLP=dlMan().then(dlSync,function(){})};
    async function dlGet(tos){
      if(DLBUSY)return;
      var F=DLT?dlDaf():null,pk=F?F.pk:document.getElementById('dl-p').value,n=perekNum(pk),t0=performance.now(),LG=null,IV=0;
      DLBUSY=1;dlSync();dlSt(F?'מכין את הדף...':'מוריד...');
      var bad='';
      try{
        if(!F){await DLP;if(!DLM)await dlMan(1)}
        if(!F&&!dlEnt(n,tos)){bad='הקובץ הזה עדיין בהכנה. נסו שוב בעוד כמה דקות.';throw new Error('אין קובץ מוכן')}
        if(!isAdm()){var al=await prnAllow(n);if(!al.allowed){bad=DL_MSG;return}}
        var a=-1,b=-1;textPages().forEach(function(i){if(perekKey(D.pages[i])===pk){if(a<0)a=i;b=i}});
        LG={id:'b'+prnRnd(13),slug:SLUG,from:F?F.from:D.pages[a].daf,to:F?F.to:D.pages[b].daf,all:0,pk:String(n),tos:tos?1:0,paper:'a4',kind:F?'server':'ready',dev:prnDev(),did:prnDid(),state:'start'};
        var e=F?null:dlEnt(n,tos),buf=null,src='';
        if(F){
          IV=setInterval(function(){dlSt('מכין את הדף... '+Math.round((performance.now()-t0)/1000)+' שניות')},1000);
          src=PRINT_API+'/pdf?'+new URLSearchParams({m:SLUG,from:F.from,to:F.to,fd:'1',tos:tos?'1':'0',profile:'a4lg'});
          var rs=await prnFetchT(src,120000,{cache:'no-store'});
          if(!rs.ok){if(rs.status===429)bad='יש עומס כרגע. נסו שוב בעוד דקה.';throw new Error('שירות ההפקה: '+rs.status)}
          buf=await rs.arrayBuffer();if(String.fromCharCode.apply(null,new Uint8Array(buf.slice(0,5)))!=='%PDF-')throw new Error('הקובץ פגום')}
        for(var k=0;k<2&&!buf;k++){
          var r=await prnFetchT('print/'+SLUG+'/'+e.f,60000);
          if(r.ok){buf=await r.arrayBuffer();
            if(buf.byteLength<2000||String.fromCharCode.apply(null,new Uint8Array(buf.slice(0,5)))!=='%PDF-')throw new Error('הקובץ פגום')}
          else if(k===0){await dlMan(1);e=dlEnt(n,tos);if(!e)throw new Error('הקובץ הוחלף')}
          else throw new Error('קוד '+r.status)}
        var P=D.pages[a],full=((D.chap&&D.chap[P.perek])||{}).full||P.perekName||'';
        var fn=('לאוקמי גירסא - מסכת '+(D.masechet||SLUG)+' - '+(F?'דף '+F.d:(P.perek||'')+(full?' '+full:''))+(tos?' - עם תוספות':' - בלי תוספות')+'.pdf').replace(/:/g,'\uA789').replace(/[\\\/*?"<>|]/g,'');
        var u=URL.createObjectURL(new Blob([buf],{type:'application/pdf'}));
        var l=document.createElement('a');l.href=u;l.download=fn;document.body.appendChild(l);l.click();l.remove();
        setTimeout(function(){URL.revokeObjectURL(u)},120000);
        LG.state='done';LG.secs=Math.round((performance.now()-t0)/100)/10;
        /* דפדפן שבתוך יישום אחר (ווטסאפ וכדומה) מתעלם לפעמים מהורדה: קישור ישיר לאותו קובץ */
        dlSt('הקובץ ירד. ');
        var d=document.createElement('a');d.href=F?src:'print/'+SLUG+'/'+e.f;d.download=fn;d.target='_blank';d.rel='noopener';d.textContent='לא ירד? לחצו כאן';
        document.getElementById('dl-st').appendChild(d)}
      catch(x){if(!bad)bad='ההורדה לא הצליחה. בדקו את החיבור ונסו שוב.';if(LG){LG.state='error';LG.err=String(x&&x.message||x).slice(0,150)}}
      finally{
        clearInterval(IV);DLBUSY=0;var st=document.getElementById('dl-st'),keep=[].slice.call(st.childNodes);dlSync();
        if(bad)dlSt(bad,1);else{st.className='dst';st.replaceChildren.apply(st,keep)}
        if(LG)prnPost('/prn/log',LG,6000)}}
    /* 6.11.2026: כפתור נפרד "הדפס לחוברת" (מנהל) בתפריט כלים ובתפריט הנייד: פותח את חלון ההדפסה
       כשהפריסה לחוברת כבר מסומנת והפרק הנוכחי נבחר */
    window.prnOpenBook=function(){
      prnOpen();if(!PRD)return;
      var b=PRD.querySelector('input[name=prlay][value=book]');if(!b)return;
      b.checked=true;
      var r=PRD.querySelector('input[name=prt][value=perek]');if(r)r.checked=true;
      var d=document.getElementById('prn-dup');if(d)d.checked=false;
      prnSync()};
    /* פרומפט 86: סגירת החלון עוצרת כל עבודה פתוחה (הבקשה לשירות ההפקה, וטיימר שטרם רץ) */
    function prnClose(){if(PRD)PRD.classList.remove('open');if(PRSEL.xhr){try{PRSEL.xhr.abort()}catch(e){}PRSEL.xhr=null}clearTimeout(DRYT)}
    function prnFill(){
      var tp=textPages(),dafs=[],seen={};
      tp.forEach(function(i){var q=dafParts(D.pages[i].daf);if(q&&!seen[q.base]){seen[q.base]=1;dafs.push(q.base)}});
      ['prn-fd','prn-td'].forEach(function(id){var s=document.getElementById(id);s.innerHTML=dafs.map(function(d){return '<option>'+ge(d)+'</option>'}).join('')});
      ['prn-fd','prn-td'].forEach(function(id){document.getElementById(id).addEventListener('change',function(){prnAmud(this,document.getElementById(id==='prn-fd'?'prn-fa':'prn-ta'))})});
      prnAmud(document.getElementById('prn-fd'),document.getElementById('prn-fa'));
      prnAmud(document.getElementById('prn-td'),document.getElementById('prn-ta'));
      var seenP={},ps=[];
      tp.forEach(function(i){var p=D.pages[i],k=perekKey(p);if((p.perek||p.perekName)&&!seenP[k]){seenP[k]=1;ps.push([k,(p.perek||'')+(p.perekName?' - '+p.perekName:'')])}});
      document.getElementById('prn-p').innerHTML=ps.map(function(x){return '<option value="'+ge(x[0])+'">'+ge(x[1])+'</option>'}).join('');
      if(!isAdm())document.getElementById('prn-p').addEventListener('change',function(){prnDafs();prnSync()})}
    /* דף (בסיס) ששייך לפרק: מבקר רגיל בוחר דפים רק מתוך הפרק שנבחר */
    function dafInPerek(key,pk){
      var i=pageIdxOf(key);return i>-1&&perekKey(D.pages[i])===pk}
    function prnDafs(){
      var pk=document.getElementById('prn-p').value,dafs=[],seen={};
      textPages().forEach(function(i){var q=dafParts(D.pages[i].daf);
        if(q&&perekKey(D.pages[i])===pk&&!seen[q.base]){seen[q.base]=1;dafs.push(q.base)}});
      ['prn-fd','prn-td'].forEach(function(id){var s=document.getElementById(id);s.innerHTML=dafs.map(function(d){return '<option>'+ge(d)+'</option>'}).join('')});
      prnAmud(document.getElementById('prn-fd'),document.getElementById('prn-fa'));
      prnAmud(document.getElementById('prn-td'),document.getElementById('prn-ta'));
      var tdl=document.getElementById('prn-td'),tal=document.getElementById('prn-ta');
      if(tdl.options.length){tdl.selectedIndex=tdl.options.length-1;prnAmud(tdl,tal);if(tal.options.length)tal.selectedIndex=tal.options.length-1}}
    function prnAmud(daf,am){
      var b=daf.value,av=[];
      var pkSel=isAdm()?null:(document.getElementById('prn-p')||{}).value;
      textPages().forEach(function(i){var q=dafParts(D.pages[i].daf);
        if(pkSel&&perekKey(D.pages[i])!==pkSel)return;
        if(q&&q.base===b&&av.indexOf(q.amud)<0)av.push(q.amud)});
      av.sort();
      am.innerHTML=av.map(function(a){return '<option>'+a+'</option>'}).join('')}
    function keyOf(d,a){return d+(a==='א'?'.':':')}
    function prnRange(){
      var t=PRD.querySelector('input[name=prt]:checked').value,tp=textPages();
      var first=D.pages[tp[0]].daf,last=D.pages[tp[tp.length-1]].daf;
      var fd=document.getElementById('prn-fd').value,fa=document.getElementById('prn-fa').value;
      var td=document.getElementById('prn-td').value,ta=document.getElementById('prn-ta').value;
      var from,to;
      if(t==='all'){from=first;to=last}
      else if(t==='perek'){
        var pk=document.getElementById('prn-p').value,a=-1,b=-1;
        tp.forEach(function(i){if(perekKey(D.pages[i])===pk){if(a<0)a=i;b=i}});
        from=D.pages[a].daf;to=D.pages[b].daf;var rpk=pk}
      else if(t==='daf'){
        var f1=keyOf(fd,'א'),f2=keyOf(fd,'ב');
        var pk2=isAdm()?null:document.getElementById('prn-p').value;
        var has1=pk2?dafInPerek(f1,pk2):pageIdxOf(f1)>-1,has2=pk2?dafInPerek(f2,pk2):pageIdxOf(f2)>-1;
        from=has1?f1:f2;to=has2?f2:f1}
      else if(t==='amud'){from=keyOf(fd,fa);to=from}
      else{from=keyOf(fd,fa);to=keyOf(td,ta)}
      return {t:t,from:from,to:to,pk:t==='perek'?rpk:null}}
    function prnQuery(r,extra){
      var q=new URLSearchParams();q.set('print','1');
      if(r.t==='all')q.set('all','1');else{q.set('from',r.from);q.set('to',r.to)}
      if(r.pk)q.set('pk',r.pk);
      q.set('tos',tosOn()?'1':'0');
      q.set('duplex',document.getElementById('prn-dup').checked?'1':'0');
      if(extra)for(var k in extra)q.set(k,extra[k]);
      return q}
    var DRYT=0;
    function prnSync(){
      var t=PRD.querySelector('input[name=prt]:checked').value;
      document.getElementById('prn-perek').style.display=(t==='perek'||!isAdm())?'':'none';
      document.getElementById('prn-from').style.display=(t==='daf'||t==='amud'||t==='range')?'':'none';
      document.getElementById('prn-fa').parentElement.style.display=(t==='daf')?'none':'';
      document.getElementById('prn-to').style.display=t==='range'?'':'none';
      var lnEl=document.getElementById('prn-ln');if(lnEl)lnEl.hidden=prnLay()!=='book';
      var r=prnRange(),err=document.getElementById('prn-err'),go=document.getElementById('prn-pr'),cnt=document.getElementById('prn-cnt');
      err.hidden=true;
      var a=pageIdxOf(r.from),b=pageIdxOf(r.to);
      if(a<0||b<0||b<a){cnt.textContent='';go.disabled=true;
        err.textContent=(a>-1&&b>-1&&b<a)?'סוף הטווח צריך להיות אחרי תחילתו':'הדף שנבחר אינו במסכת';err.hidden=false;return}
      /* פרומפט 31: הדפסת פרק (r.pk) היא תמיד פרק אחד בדיוק - המנוע מדפיס רק את יחידות הפרק. בלי החריג, פרק שנפתח
         בדף שמשותף לפרק הקודם (שבת פרק ב, יט:) נחסם למבקר, כי הדף הראשון בתווית שייך לפרק הקודם */
      /* פרומפט 86 (23.11.2026): ההגבלה חוזרת - מבקר מדפיס פרק אחד לכל היותר (טווח שחוצה פרק נחסם כאן ובדף ההדפסה עצמו),
         ופרק אחד ביום. (פרומפט 51 כיבה אותה כשההדפסה עברה לדפדפן) */
      var vpn=0;
      if(!isAdm()){
        if(r.t==='all'){cnt.textContent='';go.disabled=true;err.textContent=ONE_MSG;err.hidden=false;return}
        if(!r.pk){var k0=perekKey(D.pages[a]),multi=false;
          for(var j=a;j<=b;j++)if(perekKey(D.pages[j])!==k0){multi=true;break}
          if(multi){cnt.textContent='';go.disabled=true;err.textContent=ONE_MSG;err.hidden=false;return}}
        vpn=perekNum(r.pk||perekKey(D.pages[a]));
        var dayEl=document.getElementById('prn-day'),loc=null;try{loc=JSON.parse(lsGet('lg-prn-day','')||'null')}catch(e){}
        var today=loc&&loc.d===ilDay()&&loc.k&&loc.k.split('|')[0]===SLUG?+loc.k.split('|')[1]:0;
        var otherM=loc&&loc.d===ilDay()&&loc.k&&loc.k.split('|')[0]!==SLUG;
        if(dayEl)dayEl.textContent=(today||otherM)?'היום כבר הודפס פרק'+(otherM?' במסכת אחרת':'')+'. אפשר להדפיס אותו שוב; מחר אפשר להדפיס פרק נוסף.':'ניתן להדפיס פרק אחד ביום.';
        if((today&&vpn&&today!==vpn)||otherM){cnt.textContent='';go.disabled=true;err.textContent=PRN_MSG;err.hidden=false;return}}
      go.disabled=false;
      var inR={};for(var i=a;i<=b;i++)inR[D.pages[i].daf]=1;
      /* פרומפט 31: בהדפסת פרק - כל התוספות שה-perek שלהן הוא הפרק הזה (ולא לפי הדף) */
      var rpn=r.pk?perekNum(r.pk):0;
      var n=tosItems().filter(function(it){return rpn?+it.perek===rpn:inR[it.daf]}).length;
      var tosY=document.getElementById('prn-tos-y'),tosN=document.getElementById('prn-tos-n'),tl=document.getElementById('prn-tl'),tn=document.getElementById('prn-tn');
      var K9S=prnK9();
      var layEl=document.getElementById('prn-lay');if(layEl)layEl.style.display=K9S?'none':'';
      var h2=PRD.querySelector('h2');if(h2)h2.textContent=K9S?'הדפסה (חוברת כיס, טור אחד)':'הדפסה (שני טורים)';
      if(K9S&&lnEl)lnEl.hidden=true;
      tosY.disabled=!n||K9S;tl.style.opacity=(n&&!K9S)?'':'.55';
      if(K9S){tosN.checked=true;tn.textContent="חוברת כיס: גמרא בלבד, בלי תוס'"+(r.t==='all'?'. מסכת שלמה מופקת פרק אחר פרק ומאוחדת לקובץ אחד':'')}
      else if(!n){tosN.checked=true;tn.textContent="תוס' עדיין לא נכתבו לדפים אלה"}
      else tn.textContent='בטווח הזה '+n+' תוספות';
      /* פרומפט 86: אין עימוד לפני "הדפס". עד כאן כל פתיחה ושינוי בחלון טענו במסגרת נסתרת את כל דף המסכת מחדש והריצו את
         כל המנוע (דקות בפרק עם תוס'), רק כדי לכתוב את מספר העמודים - והמסגרת המשיכה לעמד ברקע גם אחרי "הדפס". עכשיו:
         הערכה מיידית מן הנתונים (אורך הטקסט והתוס' בטווח) */
      clearTimeout(DRYT);
      var est=prnEst(a,b,rpn,tosOn());if(K9S&&est)est=Math.round(est*4.2);   /* כיול 29.11.2026: ברכות כולה - אומדן A4 של 41, בחוברת 174 */
      cnt.textContent=est?'בערך '+est+(est===1?' עמוד':' עמודים'):''}
    function tosOn(){var y=document.getElementById('prn-tos-y');return !!(y&&y.checked&&!y.disabled)}
    function prnK9(){return !!(PRD&&PRD.querySelector('input[name=prpaper][value=k9]:checked'))}
    function prnLay(){if(!isAdm())return 'a4';if(PRD&&PRD.querySelector('input[name=prpaper][value=b5]:checked'))return 'a4';if(prnK9())return 'a4';var x=PRD&&PRD.querySelector('input[name=prlay]:checked');return x?x.value:'a4'}
    /* ---- פריסה לחוברת / שניים בעמוד (6.11.2026, למנהל) ----
       נעשית בדפדפן על הקובץ שהופק, ב-pdf-lib: אין שינוי בעימוד עצמו, ולכן העמודים זהים לגמרי לקובץ ה-A4, רק מוקטנים.
       גיליון: A4 לרוחב; כל חצי = A5; העמוד מוקטן ביחס אחיד ומונח במרכז החצי. */
    function prnLib(){
      if(window.PDFLib)return Promise.resolve(window.PDFLib);
      return new Promise(function(ok,no){var sc=document.createElement('script');
        /* פרומפט 86 (נטפרי): עותק מקומי תחת leokmei.com - בלי סקריפט מדומיין חיצוני */
        sc.src='pdf-lib.min.js';
        sc.onload=function(){window.PDFLib?ok(window.PDFLib):no(new Error('ספריית החוברת לא נטענה'))};
        sc.onerror=function(){no(new Error('ספריית החוברת לא נטענה'))};document.head.appendChild(sc)})}
    /* סדר העמודים. n = מספר העמודים; מחזיר רשימת צדדים, לכל צד [שמאל, ימין] (מספרי עמוד מ-1, 0 = ריק).
       חוברת עברית (כריכה מימין): בחוץ - עמוד 1 משמאל לקפל ועמוד האחרון מימין; מאחוריו 2 מימין ו-(אחרון פחות 1) משמאל, וכן הלאה פנימה.
       שניים בעמוד: לפי סדר הקריאה, הראשון מימין והשני משמאל. */
    window.prnImposeOrder=prnImpOrder;
    window.prnImpose=async function(bytes,mode,PDFLib){
      PDFLib=PDFLib||await prnLib();
      var src=await PDFLib.PDFDocument.load(bytes),out=await PDFLib.PDFDocument.create();
      var n=src.getPageCount(),emb=await out.embedPages(src.getPages());
      var SW=841.89,SH=595.28,HW=SW/2;              /* A4 לרוחב, בנקודות */
      prnImposeOrder(n,mode).forEach(function(sd){
        var pg=out.addPage([SW,SH]);
        sd.forEach(function(p,side){if(!p)return;var e=emb[p-1];
          var sc=Math.min(HW/e.width,SH/e.height);
          var w=e.width*sc,h=e.height*sc;
          pg.drawPage(e,{x:side*HW+(HW-w)/2,y:(SH-h)/2,width:w,height:h})})});
      return await out.save()};
    /* פרומפט 86: prnDry (מסגרת נסתרת שעימדה את כל הטווח לחישוב מספר העמודים) בוטל - ראה prnEst */
    /* פרומפט 55: מוגדל תמיד, חוץ ממנהל שבחר במפורש "רגיל (קטן)" */
    function prnBig(){return true}   /* פרומפט 56: גודל אחד */
    /* פרומפט 51: הדפסה בדפדפן. אותו מנוע ואותם כללי עימוד, בלי שירות ההפקה ובלי משימת ענן */
    function prnPrint(){
      var r=prnRange(),err=document.getElementById('prn-err');
      var a=pageIdxOf(r.from),b=pageIdxOf(r.to);
      if(r.t!=='all'&&(a<0||b<a)){err.textContent='הדף שנבחר אינו במסכת';err.hidden=false;return}
      /* פרומפט 103: מסכת שלמה בחוברת כיס - בשירות ההפקה, פרק אחר פרק, לקובץ אחד (העימוד בגוש אחד אינו מסתיים בזמן סביר) */
      if(prnK9()&&r.t==='all'){prnBookAll();return}
      var q=prnQuery(r);
      var big=prnBig();
      var b5=PRD&&PRD.querySelector('input[name=prpaper][value=b5]:checked');
      q.set('profile',prnK9()?'k9':(b5?'b5':'a4')+(big?'lg':''));
      if(prnK9())q.set('tos','0');
      q.set('autoprint','1');
      var lay=prnLay();if(lay!=='a4')q.set('lay',lay);
      /* 23.11.2026 (מיכאל: "מדפיס לא את המצב המעודכן", שבת פרק ה'): חלון ההדפסה טוען רק תיקונים שכבר פורסמו, ותיקונים
         שעדיין בתור של המכשיר (פורסמו רק אחרי עשר שניות, או ביציאה מן הדף - ושם עד 60 ק"ב) לא נכנסו. כמו בהפקה בשרת:
         קודם מפרסמים את התור, ומעבירים לחלון את חותמת הגרסה (et) - הוא מחכה לה, ואם אינה מגיעה אומר זאת ואינו מדפיס חסר.
         החלון נפתח מיד (חוסם החלונות מתיר רק פתיחה בתוך הלחיצה) ועובר לדף ההדפסה אחרי הפרסום */
      var needPub=isAdm()&&typeof pubNow==='function'&&typeof pubPending==='function'&&pubPending();
      if(!needPub){
        var u=location.pathname+'?'+q.toString();
        var w=null;try{w=window.open(u,'_blank')}catch(e){}
        if(!w)location.href=u;
        prnClose();return}
      var w2=null;try{w2=window.open('','_blank')}catch(e){}
      try{if(w2)w2.document.write('<!doctype html><meta charset="utf-8"><title>לאוקמי גירסא - הדפסה</title><body dir="rtl" style="font-family:Vilna,serif;font-size:20px;padding:3em;text-align:center">מפרסם את התיקונים האחרונים לפני ההדפסה...</body>')}catch(e){}
      var needKey=!admHdr()['x-admin-key']&&typeof askAdminWord==='function';
      Promise.resolve().then(function(){return needKey?askAdminWord():null}).catch(function(){})
        .then(function(){return pubNow(1)}).catch(function(){})
        .then(function(){return fetch(SUGGEST_API+'/live?slug='+encodeURIComponent(SLUG),{cache:'no-store'})}).then(function(r){return r.ok?r.text():''}).catch(function(){return ''})
        .then(function(t){try{var et=JSON.parse(t).doc.t;if(et)q.set('et',String(et))}catch(e){}
          var u2=location.pathname+'?'+q.toString();
          if(w2&&!w2.closed)w2.location.href=u2;else location.href=u2});
      prnClose()}
    /* 10.12.2026 (מיכאל: "כפתור בתוך ממשק העורך שמפיק לי לבד מסכת, ואם זה כבר מוכן מביא את המוכן"): "הפק מסכת שלמה" -
       בלי חלון בחירה: A4, עם תוס', השיננא בסוף. קודם מפורסם תור העריכות של המכשיר, וחותמת הגרסה (et) עוברת לחלון.
       בחלון: חתימת המסכת (a4t1q) זהה לקובץ המוכן שבאתר - הוא יורד מיד; אחרת - עימוד חי של המסכת (כמה דקות) */
    window.prnWholeQuick=function(){
      if(!isAdm())return;
      var q=new URLSearchParams();q.set('print','1');q.set('all','1');q.set('tos','1');q.set('profile','a4lg');q.set('qrend','1');q.set('autoprint','1');
      var w2=null;try{w2=window.open('','_blank')}catch(e){}
      try{if(w2)w2.document.write('<!doctype html><meta charset="utf-8"><title>לאוקמי גירסא - מסכת שלמה</title><body dir="rtl" style="font-family:Vilna,serif;font-size:20px;padding:3em;text-align:center">מכין את מסכת '+ge(D.masechet||'')+'...</body>')}catch(e){}
      var needPub=typeof pubNow==='function'&&typeof pubPending==='function'&&pubPending();
      var needKey=needPub&&!admHdr()['x-admin-key']&&typeof askAdminWord==='function';
      Promise.resolve().then(function(){return needKey?askAdminWord():null}).catch(function(){})
        .then(function(){return needPub?pubNow(1):null}).catch(function(){})
        .then(function(){return fetch(SUGGEST_API+'/live?slug='+encodeURIComponent(SLUG),{cache:'no-store'})}).then(function(r){return r.ok?r.text():''}).catch(function(){return ''})
        .then(function(t){try{var et=JSON.parse(t).doc.t;if(et)q.set('et',String(et))}catch(e){}
          var u2=location.pathname+'?'+q.toString();
          if(w2&&!w2.closed)w2.location.href=u2;else location.href=u2})};
    /* ---- פרומפט 103 (29.11.2026): מסכת שלמה כחוברת כיס 9x13 ----
       כל פרק מופק לבדו בשירות ההפקה (כמה במקביל), ומאוחד בדפדפן לקובץ אחד ב-pdf-lib (העותק המקומי). מעבר ראשון: כל פרק
       במרווח הרגיל ובמרווח המצומצם (ה1: 10.1 נק', נבחר רק כשהוא חוסך עמוד שלם) - למספר העמודים. מעבר שני: כל פרק חוץ מן
       הראשון שוב, עם מספור העמודים שמתחיל אחרי הפרקים שלפניו (k9p<N>). בלי עמודי שיננא ובלי תוס'. נשמר במטמון השירות,
       ולכן הפקה חוזרת בלי עריכה חדשה מהירה */
    var HEBN=['','א','ב','ג','ד','ה','ו','ז','ח','ט','י','יא','יב','יג','יד','טו','טז','יז','יח','יט','כ','כא','כב','כג','כד','כה','כו','כז','כח','כט','ל'];
    function prnBookAll(){
      var go=document.getElementById('prn-go')||document.getElementById('prn-pr'),pr=document.getElementById('prn-pr'),bar=document.getElementById('prn-bar'),err=document.getElementById('prn-err');
      var tp=textPages(),pks=[],seen={};
      tp.forEach(function(i){var p=D.pages[i];if(!p.perek)return;var k=perekKey(p);if(!seen[k]){seen[k]={key:k,from:p.daf,to:p.daf};pks.push(seen[k])}else seen[k].to=p.daf});
      if(!pks.length){err.textContent='לא נמצאו פרקים במסכת';err.hidden=false;return}
      var NP=pks.length,dup=document.getElementById('prn-dup').checked?'1':'0',fname=(D.masechet+' - חוברת כיס 9x13.pdf');
      [go,pr].forEach(function(b){if(b)b.disabled=true});bar.style.display='block';err.hidden=true;
      var bi=bar.querySelector('i'),done=0,total=NP*3-1,t0=Date.now(),stage='';
      var show=function(){var s=Math.round((Date.now()-t0)/1000);go.textContent=stage+' · '+s+' שניות';if(bi){bi.style.animation='none';bi.style.width=Math.round(100*done/total)+'%'}};
      var iv=setInterval(show,1000);
      var ctrl=new AbortController();PRSEL.xhr={abort:function(){ctrl.abort()}};
      var lgB={id:'s'+prnRnd(13),slug:SLUG,from:pks[0].from,to:pks[NP-1].to,all:1,pk:'',tos:0,paper:'k9',kind:'server',dev:prnDev(),did:prnDid(),state:'start'};
      prnPost('/prn/log',lgB,6000);
      var lgEnd=function(st,e){lgB.state=st;lgB.secs=Math.round((Date.now()-t0)/100)/10;if(e)lgB.err=String(e).slice(0,150);prnPost('/prn/log',lgB,6000)};
      var et='',PL=null;
      var one=function(pk,prof){
        var q=new URLSearchParams();q.set('m',SLUG);q.set('from',pk.from);q.set('to',pk.to);q.set('pk',pk.key);q.set('tos','0');q.set('duplex',dup);q.set('profile',prof);if(et)q.set('et',et);
        var tryN=0;
        var att=function(){return fetch(PRINT_API+'/pdf?'+q.toString(),{signal:ctrl.signal,headers:admHdr(),cache:'no-store'}).then(function(res){
          if(res.ok)return res.arrayBuffer();
          return res.text().then(function(t){var m='';try{m=JSON.parse(t).error||''}catch(e){}
            if((res.status===429||res.status===503||res.status>=500)&&tryN++<4)return new Promise(function(ok){setTimeout(ok,4000*tryN)}).then(att);
            throw new Error(m||('קוד '+res.status))})})};
        return att().then(function(buf){return PL.PDFDocument.load(buf).then(function(d){done++;show();return {buf:buf,doc:d,n:d.getPageCount()}})})};
      var pool=function(jobs,fn,par){var res=new Array(jobs.length),i=0;
        var w=function(){if(i>=jobs.length)return Promise.resolve();var k=i++;return fn(jobs[k],k).then(function(x){res[k]=x;return w()})};
        var ws=[];for(var j=0;j<Math.min(par,jobs.length);j++)ws.push(w());return Promise.all(ws).then(function(){return res})};
      var needKey=!admHdr()['x-admin-key']&&typeof askAdminWord==='function';
      stage='מכין';show();
      Promise.resolve().then(function(){return needKey?askAdminWord():null}).catch(function(){})
        .then(function(){return (typeof pubNow==='function'&&typeof pubPending==='function'&&pubPending())?pubNow(1):null}).catch(function(){})
        .then(function(){return fetch(SUGGEST_API+'/live?slug='+encodeURIComponent(SLUG),{cache:'no-store'})}).then(function(r){return r.ok?r.text():''}).catch(function(){return ''})
        .then(function(t){try{var e=JSON.parse(t).doc.t;if(e)et=String(e)}catch(e){}return prnLib()})
        .then(function(L){PL=L;
          /* מעבר ראשון: לכל פרק שתי גרסאות (רגיל ומצומצם), כדי לדעת כמה עמודים יש לו ואם הצמצום חוסך עמוד */
          var jobs=[];pks.forEach(function(pk,k){jobs.push([k,'k9']);jobs.push([k,'k9t'])});
          var started=0;
          return pool(jobs,function(j){started++;var pk=pks[j[0]];stage='מעמד פרק '+HEBN[j[0]+1]+' מתוך '+HEBN[NP];show();return one(pk,j[1])},4)})
        .then(function(r1){
          var pick=pks.map(function(pk,k){var a=r1[2*k],b=r1[2*k+1];return b.n<a.n?{t:1,x:b}:{t:0,x:a}});
          var acc=0,pg0=pick.map(function(p){var v=acc;acc+=p.x.n;return v});
          total=done+(NP-1);
          /* מעבר שני: מספור רציף. הפרק הראשון כבר מוכן */
          var jobs2=[];for(var k=1;k<NP;k++)jobs2.push(k);
          return pool(jobs2,function(k){stage='מספר עמודים: פרק '+HEBN[k+1]+' מתוך '+HEBN[NP];show();
            return one(pks[k],'k9p'+pg0[k]+(pick[k].t?'t':''))},4).then(function(r2){
            var parts=[pick[0].x].concat(r2);
            stage='מאחד לקובץ אחד';show();
            return PL.PDFDocument.create().then(function(out){
              var chain=Promise.resolve();
              parts.forEach(function(p){chain=chain.then(function(){return out.copyPages(p.doc,p.doc.getPageIndices()).then(function(ps){ps.forEach(function(x){out.addPage(x)})})})});
              return chain.then(function(){try{out.setTitle(D.masechet+' - חוברת כיס 9x13 - לאוקמי גירסא')}catch(e){}return out.save()})})})})
        .then(function(u8){
          var blob=new Blob([u8],{type:'application/pdf'}),a=document.createElement('a'),u=URL.createObjectURL(blob);
          a.href=u;a.download=fname;document.body.appendChild(a);a.click();lgEnd('done');
          setTimeout(function(){URL.revokeObjectURL(u);a.remove()},4000)})
        .catch(function(e){if(e&&e.name==='AbortError'){lgEnd('cancel');return}lgEnd('error',e&&e.message);err.textContent='הפקת החוברת לא הצליחה: '+((e&&e.message)||'שירות ההפקה אינו זמין כרגע')+'. אפשר לנסות שוב בעוד רגע.';err.hidden=false})
        .then(function(){clearInterval(iv);bar.style.display='none';if(bi){bi.style.width='';bi.style.animation=''}[go,pr].forEach(function(b){if(b)b.disabled=false});
          if(document.getElementById('prn-go'))document.getElementById('prn-go').textContent='הפק קובץ PDF בשרת';if(pr)pr.textContent='הדפס'})}
    window.prnBookAll=prnBookAll;
    function prnGo(){
      var r=prnRange(),go=document.getElementById('prn-go'),bar=document.getElementById('prn-bar'),err=document.getElementById('prn-err');
      if(prnK9()&&r.t==='all'){prnBookAll();return}
      if(!isAdm()&&!r.pk){
        var a0=pageIdxOf(r.from),b0=pageIdxOf(r.to),bad=r.t==='all'||a0<0||b0<a0;
        for(var j0=a0+1;!bad&&j0<=b0;j0++)if(perekKey(D.pages[j0])!==perekKey(D.pages[a0]))bad=true;
        if(bad){err.textContent=ONE_MSG;err.hidden=false;return}}
      var q=prnQuery(r);q.delete('print');q.set('m',SLUG);
      var fname=('לאוקמי גירסא - '+D.masechet+(r.t==='all'?'':' '+r.from+(r.to!==r.from?' - '+r.to:''))+'.pdf').replace(/:/g,'꞉');   /* נקודותיים אסורות בשם קובץ בוינדוס */
      go.disabled=true;bar.style.display='block';err.hidden=true;
      go.textContent='מכין את הקובץ...';
      var t0=Date.now(),iv=setInterval(function(){go.textContent='מכין את הקובץ... '+Math.round((Date.now()-t0)/1000)+' שניות'},1000);
      /* פרומפט 86: גם ההפקה בשרת נרשמת במונה ההדפסות */
      var lgId='s'+prnRnd(13),lgB={id:lgId,slug:SLUG,from:r.from,to:r.to,all:r.t==='all'?1:0,pk:r.pk?String(perekNum(r.pk)||''):'',tos:tosOn()?1:0,
        paper:(PRD&&PRD.querySelector('input[name=prpaper][value=b5]:checked'))?'b5':(prnLay()!=='a4'?prnLay():'a4'),kind:'server',dev:prnDev(),did:prnDid(),state:'start'};
      prnPost('/prn/log',lgB,6000);
      var lgEnd=function(st,e){lgB.state=st;lgB.secs=Math.round((Date.now()-t0)/100)/10;if(e)lgB.err=String(e).slice(0,150);prnPost('/prn/log',lgB,6000)};
      var ctrl=new AbortController();PRSEL.xhr={abort:function(){ctrl.abort()}};
      /* 7.11.2026 - ההדפסה לא כללה עריכה שפורסמה זה עתה. השורש: שירות ההפקה שומר כל PDF שהפיק (14 יום) לפי
         גרסת דף המסכת בלבד. עריכה שפורסמה אינה משנה את הדף עד הבנייה הבאה (5 עד 30 דקות ויותר), ולכן חזר
         הקובץ הישן; ועוד, הדפדפן עצמו שמר את התשובה 5 דקות. מעכשיו: גרסת העריכות שפורסמו (טביעה של
         תשובת /live) נצמדת לשם הפרופיל, שהוא חלק ממפתח השמירה של השירות - כל פרסום נותן קובץ חדש,
         ובלי פרסום חדש הקובץ השמור עדיין מוגש מיד. והבקשה עצמה אינה נשמרת בדפדפן. */
      /* 7.11.2026: עריכה שעוד ממתינה בתור הפרסום נשלחת קודם, וההדפסה מחכה לה */
      /* ומנהל שהמכשיר שלו אינו רשום בשרת: בלי מפתח המכשיר שירות ההפקה מגביל לפרק אחד.
         מבקשים פעם אחת את מילת המנהל לפני ההפקה. */
      var needKey=isAdm()&&!admHdr()['x-admin-key']&&typeof askAdminWord==='function';
      var prePub=Promise.resolve().then(function(){return needKey?askAdminWord():null}).catch(function(){})
        .then(function(){return (isAdm()&&typeof pubNow==='function'&&typeof pubPending==='function'&&pubPending())?pubNow(1):null}).catch(function(){});
      prePub.then(function(){return fetch(SUGGEST_API+'/live?slug='+encodeURIComponent(SLUG),{cache:'no-store'})}).then(function(r){return r.ok?r.text():''}).catch(function(){return ''})
      .then(function(t){
        /* חותמת גרסת התיקונים שהמנהל רואה: השירות מחכה לה (ראה liveLoad) */
        try{var et=JSON.parse(t).doc.t;if(et)q.set('et',String(et))}catch(e){}
        if(!t)t=String(Date.now());
        var h=2166136261;for(var i=0;i<t.length;i++){h^=t.charCodeAt(i);h=Math.imul(h,16777619)}
        var big=prnBig();
        var b5=isAdm()&&PRD&&PRD.querySelector('input[name=prpaper][value=b5]:checked');
        /* שם הפרופיל לשירות: עד 8 תווים. a4 / a4lg / b5 / b5lg ואחריהם טביעת גרסת העריכות */
        var base=prnK9()?'k9':(b5?'b5':'a4')+(big?'lg':''),room=8-base.length-1,hh=(h>>>0).toString(36);
        q.set('profile',base+'v'+('000000'+hh).slice(-room));
        if(prnK9()){q.set('tos','0');fname=fname.replace(/\.pdf$/,' - חוברת כיס 9x13.pdf')}
        else if(b5)fname=fname.replace(/\.pdf$/,' - B5.pdf');
        return fetch(PRINT_API+'/pdf?'+q.toString(),{signal:ctrl.signal,headers:admHdr(),cache:'no-store'})}).then(function(res){
        if(!res.ok){return res.text().then(function(t){var m='';try{m=JSON.parse(t).error||''}catch(e){}throw new Error(m||('קוד '+res.status))})}
        return res.blob()}).then(function(blob){
        var lay=prnLay();
        if(lay==='a4')return blob;
        go.textContent=lay==='book'?'מסדר לחוברת...':'מסדר שניים בעמוד...';
        fname=fname.replace(/\.pdf$/,lay==='book'?' - חוברת A5.pdf':' - שניים בעמוד.pdf');
        return blob.arrayBuffer().then(function(b){return prnImpose(b,lay)}).then(function(u8){return new Blob([u8],{type:'application/pdf'})})}).then(function(blob){
        var a=document.createElement('a'),u=URL.createObjectURL(blob);
        a.href=u;a.download=fname;document.body.appendChild(a);a.click();lgEnd('done');
        setTimeout(function(){URL.revokeObjectURL(u);a.remove()},4000)})
      .catch(function(e){if(e&&e.name==='AbortError'){lgEnd('cancel');return}lgEnd('error',e&&e.message);err.textContent='ההפקה לא הצליחה: '+((e&&e.message)||'שירות ההפקה אינו זמין כרגע')+'. אפשר לנסות שוב בעוד רגע.';err.hidden=false})
      .then(function(){clearInterval(iv);bar.style.display='none';go.disabled=false;go.textContent='הפק קובץ PDF'})}
  }
  })();
