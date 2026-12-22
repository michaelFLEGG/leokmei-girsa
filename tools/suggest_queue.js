  /* =================== מסך הצעות הגולשים למנהל (22.12.2026) ===================
     נטען אחרי suggest_edit.js ולפני sakem_units.js (שמוסיף את "כל שינוי" לתוך sqRow).

     בקשת מיכאל: "לא מצליח לקרוא מה כתוב שם... מי נגד מי, מה לפני ומה אחרי, מי הציע ומתי, לראות את הסוגיה בפנים,
     להיכנס לסוגיה ולתקן בפנים". לכן מסך מלא במקום מגירה צרה: רשימת ההצעות מימין, והצעה אחת בכל פעם במרכז -
     מי, מתי והיכן; הנוסח היום מול הנוסח המוצע, זה לצד זה, באותיות גדולות; הסוגיה עצמה סביב השורה; וארבע פעולות.
     הצבעים קבועים (כהה על לבן) ואינם תלויים בערכת הנושא: במגירה הקודמת יצא טקסט בהיר על רקע בהיר.

     מסלולי השמירה לא השתנו: אישור, דחייה וביטול עוברים ב-sqDecide / sqDecideEdit / sqUndo. "תקן ואשר" בונה מן השורה
     המתוקנת הצעת עורך רגילה (g.edit) ומעביר אותה באותו מסלול. */
  let SQID='',SQM='',SQAFTER=true,SQUP=0,SQDN=0,SQNOTE='',SQIN=null,SQDRAFT='',SQLIST=false,SQSIG='';

  /* ---------- קלט מן הגולש: רק סגנונות תו ושבירת שורה ----------
     ההצעה מגיעה מכל אדם, וה-HTML שבה מוצג ומוחל במכשיר של המנהל. DOMParser אינו מריץ דבר. */
  function sqSafe(h){
    if(typeof h!=='string'||!/[<&]/.test(h))return h;
    const b=new DOMParser().parseFromString(h,'text/html').body;
    [...b.querySelectorAll('script,style,template,noscript,iframe,svg,math')].forEach(x=>x.remove());
    [...b.querySelectorAll('*')].forEach(n=>{
      const t=n.tagName,c=n.getAttribute('class')||'';
      const ok=t==='BR'||(t==='B'&&!c)||(t==='I'&&/^[\w -]+$/.test(c));
      if(!ok){n.replaceWith(...n.childNodes);return}
      [...n.attributes].forEach(a=>{if(!(t==='I'&&a.name==='class'))n.removeAttribute(a.name)})});
    return b.innerHTML}
  function sqCls(c){return typeof c==='string'?c.replace(/[^\w -]/g,''):c}
  function sqClean(g){
    const E=g&&g.edit;if(!E||typeof E!=='object')return g;
    ['bh','wasH','nowH'].forEach(f=>{if(E[f]!==undefined)E[f]=sqSafe(String(E[f]))});
    ['ps','bp','wasP'].forEach(f=>{if(E[f]!==undefined)E[f]=sqCls(String(E[f]))});
    if(Array.isArray(E.res))E.res=E.res.map(r=>Array.isArray(r)?r.map((x,i)=>typeof x!=='string'?x:(i===0&&r.length>1?sqCls(x):sqSafe(x))):r);
    return g}

  /* ---------- מה ההצעה עושה לשורה שלפנינו ---------- */
  /* kind: text - יש לפני ואחרי; struct - שינוי מבנה; talk - שאלה או הערה, בלי נוסח; near - השורה נמצאה אבל הקטע השתנה;
     lost - המקום לא נמצא */
  function sqView(g,S){
    S=S||slotsFull();
    const s=sqLocate(g,S);
    if(g.edit&&g.edit.op==='struct')return {s,kind:s?'struct':'lost'};
    if(!s)return {s:null,kind:'lost'};
    if(g.edit){const r=sugResolve(g,S);if(!r)return {s,kind:'near'};
      return {s:r.s,kind:'text',bh:r.s.h,nh:r.nowH,rebased:r.rebased}}
    if(g.type!=='nusach')return {s,kind:'talk',bh:s.h};
    if(s.t.indexOf(g.was)<0)return {s,kind:'near'};
    const nh=replaceInHTML(s.h,g.was,g.note);
    return {s,kind:'text',bh:s.h,nh:nh!==null?nh:esc(s.t.replace(g.was,()=>g.note))}}
  /* אילו מילים השתנו: שתי קבוצות של מקומות תו (בנוסח היום, ובמוצע) */
  function sqDiff(a,b){
    const tk=t=>{const o=[];t.replace(/\S+/g,(w,i)=>{o.push([w,i,i+w.length]);return w});return o};
    const A=tk(a),B=tk(b),n=A.length,m=B.length,X=new Set(),Y=new Set();
    const put=(S,x,y)=>{for(let i=x;i<y;i++)S.add(i)};
    if(n*m>400000){const f=sugFrag(a,b);put(X,f.s,f.ea);put(Y,f.s,f.eb);return [X,Y]}
    const W=m+1,T=new Uint16Array((n+1)*W);
    for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)
      T[i*W+j]=A[i][0]===B[j][0]?T[(i+1)*W+j+1]+1:Math.max(T[(i+1)*W+j],T[i*W+j+1]);
    let i=0,j=0;const da=[],db=[];
    while(i<n||j<m){
      if(i<n&&j<m&&A[i][0]===B[j][0]){i++;j++}
      else if(j>=m||(i<n&&T[(i+1)*W+j]>=T[i*W+j+1]))da.push(i++);
      else db.push(j++)}
    /* מילים סמוכות שהשתנו מסומנות ברצף, עם הרווח שביניהן */
    const run=(L,D,S)=>D.forEach((x,q)=>put(S,L[x][1],q+1<D.length&&D[q+1]===x+1?L[x+1][1]:L[x][2]));
    run(A,da,X);run(B,db,Y);return [X,Y]}
  function sqPair(v){
    const a=lbOf(v.bh),b=lbOf(v.nh);let X,Y;
    if(a.t===b.t){X=new Set();Y=new Set();lbRanges(a.l,b.l).forEach(r=>{for(let i=r.a;i<r.b;i++){X.add(i);Y.add(i)}})}
    else [X,Y]=sqDiff(a.t,b.t);
    return {o:lbHtml(a.t,a.l,X,a.t===b.t?'sqmk':'sqdel'),n:lbHtml(b.t,b.l,Y,'sqadd'),del:X.size,add:Y.size,same:a.t===b.t}}

  /* ---------- מי, מתי, היכן ---------- */
  function sqAgo(t){const m=Math.max(0,Math.round((Date.now()-t)/60000));
    if(m<2)return 'עכשיו';if(m<60)return 'לפני '+m+' דקות';
    const h=Math.round(m/60);if(h<24)return h===1?'לפני שעה':h===2?'לפני שעתיים':'לפני '+h+' שעות';
    const d=Math.round(h/24);return d===1?'אתמול':d===2?'לפני יומיים':d<60?'לפני '+d+' ימים':'לפני '+Math.round(d/30)+' חודשים'}
  function sqWho(g){return (g.name||'').trim()||'לא כתב את שמו'}
  function sqMas(slug){try{return LAMED.nameOf(slug)}catch(e){return slug}}
  function sqPerek(s){try{const x=SEC[secOf(s.pi)];return [x.perek,x.perekName].filter(Boolean).join(' · ')}catch(e){return ''}}

  /* ---------- הסוגיה סביב השורה ---------- */
  function sqFlat(){const o=[];D.pages.forEach((p,pi)=>p.units.forEach((u,i)=>o.push({u,pi,first:i===0,daf:p.daf})));return o}
  function sqSugya(v,g){
    const F=sqFlat();let at=v.s?F.findIndex(x=>x.u.id===v.s.id):-1;
    const exact=at>-1;
    if(!exact){const k0=dafKey(g.daf);at=F.findIndex(x=>dafKey(x.daf)===k0);if(at<0)return ''}
    const head=x=>x.u.k==='nose'||x.u.k==='dh'||/^perek/.test(x.u.k);
    let a=at,b=at;
    while(a>0&&at-a<14&&!(head(F[a])&&at-a>=1))a--;
    while(b<F.length-1&&b-at<14&&!(b-at>=2&&head(F[b+1])))b++;
    a=Math.max(0,a-SQUP);b=Math.min(F.length-1,b+SQDN);
    const P=v.kind==='text'?sqPair(v):null;
    let h='';
    for(let i=a;i<=b;i++){let u=F[i].u;
      if(exact&&i===at){
        const n=v.s.k.slice(('u'+u.id).length+1);
        const cur=n==='w'?u.w:n==='0'?u.a:(u.l[+n-1]||[])[1]||'';
        const inner=P?(SQAFTER?P.n:P.o):cur;
        const w='<span class="sqhere">'+inner+'</span>';
        u=Object.assign({},u);delete u.lv;delete u.av;
        if(n==='w')u.w=w;else if(n==='0')u.a=w;else u.l=u.l.map((l,j)=>j===+n-1?[l[0],w].concat(l.slice(2)):l)}
      h+=unitHTML(u,F[i].first?F[i].daf:null,F[i].first?F[i].pi:null)}
    /* עותק לתצוגה: בלי מזהים ובלי מפתחות, כדי שהקוד של הדף לא ימצא אותו במקום השורה האמיתית */
    const d=new DOMParser().parseFromString(h,'text/html').body;
    d.querySelectorAll('*').forEach(x=>{x.removeAttribute('id');x.removeAttribute('onclick');x.removeAttribute('data-ref');x.classList.remove('lz','chap1')});
    d.querySelectorAll('button').forEach(x=>x.setAttribute('tabindex','-1'));
    return '<div class="sqsgh"><b>'+(exact?'הסוגיה בפנים':'הדף שבו נכתבה ההצעה')+'</b>'+
        (P?'<span class="sqtog" role="group" aria-label="איזה נוסח להציג"><button type="button" class="'+(SQAFTER?'on':'')+'" onclick="sqShow(1)">עם התיקון</button>'+
          '<button type="button" class="'+(SQAFTER?'':'on')+'" onclick="sqShow(0)">כמו היום</button></span>':'')+
        '<button type="button" class="sqgo" onclick="sqEnter(\''+esc(g.id)+'\')">כנס לסוגיה ←</button></div>'+
      (a>0?'<button type="button" class="sqx" onclick="SQUP+=8;drawSq()">עוד מלמעלה</button>':'')+
      '<div class="flow vert sqflow">'+d.innerHTML+'</div>'+
      (b<F.length-1?'<button type="button" class="sqx" onclick="SQDN+=8;drawSq()">עוד מלמטה</button>':'')}
  function sqShow(on){SQAFTER=!!on;drawSq()}

  /* ---------- כרטיס ההצעה ---------- */
  function sqStructHtml(E){
    return '<div class="sqba"><div class="o"><h4>הנוסח היום באתר</h4><p>'+(E.texts||[]).map(esc).join('<br>')+'</p></div>'+
      '<div class="n"><h4>הנוסח המוצע · '+esc(structName(E))+'</h4><p>'+esc(structShow(E)).split(' ⟂ ').join('<br>')+'</p></div></div>'}
  function sqTextHtml(g,v){
    const P=sqPair(v),E=g.edit||{};
    const eff=E.ps!==undefined?E.ps:E.wasP,para=g.edit&&(eff||'')!==(E.bp||'');
    return (v.rebased?'<div class="sqwarn">השורה השתנתה מאז שנכתבה ההצעה. מוצג כאן התיקון על הנוסח של היום.</div>':'')+
      '<div class="sqba"><div class="o"><h4>הנוסח היום באתר</h4><p>'+P.o+'</p></div>'+
      '<div class="n"><h4>'+(SQM==='edit'?'התיקון שלך - אפשר לכתוב כאן':'הנוסח המוצע')+'</h4>'+
      (SQM==='edit'?'':'<p>'+P.n+'</p>')+(SQM==='edit'?sqEdBox(v):'')+'</div></div>'+
      (P.same&&!para?'<div class="sqsum">המילים לא השתנו. ההצעה היא רק על העיצוב: '+esc(g.note)+'</div>':'')+
      (para?'<div class="sqsum">סגנון הפסקה: היום '+esc(psName(E.bp||''))+', והמוצע '+esc(psName(eff))+'</div>':'')+
      (P.add===0&&P.del>0&&!P.same?'<div class="sqsum">ההצעה היא למחוק את המילים המסומנות באדום.</div>':'')}
  function sqEdBox(v){return '<div id="sqed" contenteditable="true" spellcheck="false" dir="rtl" role="textbox" aria-label="הנוסח שייכנס לאתר">'+(SQDRAFT||v.nh||v.bh)+'</div>'}
  function sqRow(g,s){
    const v=sqView(g),id=esc(g.id),st=STYPES[g.type]||STYPES.nusach,b=(fn,t,c,x)=>'<button type="button" class="'+(c||'')+'" onclick="'+fn+'"'+(x?' title="במקלדת: '+x+'"':'')+'>'+t+'</button>';
    const loc=v.s?sqPerek(v.s):'';
    const fact=(k,t,x)=>'<div><dt>'+k+'</dt><dd>'+t+(x?'<small>'+x+'</small>':'')+'</dd></div>';
    let h='<article class="sgrow" data-id="'+id+'"><dl class="sqfacts">'+
      fact('מי הציע',esc(sqWho(g)),g.tr?'מציע שסימנת כמהימן':'')+
      fact('מתי',esc(HD.long(g.t))+', בשעה '+HD.time(g.t),sqAgo(g.t)+(g.up&&g.edited?' · עודכנה '+sqAgo(g.edited):''))+
      fact('היכן',esc(D.masechet)+' דף '+esc(g.daf||(v.s&&v.s.daf)||''),esc(loc))+
      fact('מה הציע',st[0],g.sk&&SKL[g.sk]&&SKL[g.sk]!==st[0]?esc(SKL[g.sk]):'')+'</dl>';
    if(SQNOTE)h+='<div class="sqwarn bad" role="alert">'+esc(SQNOTE)+'</div>';
    if(v.kind==='struct')h+=sqStructHtml(g.edit);
    else if(v.kind==='text')h+=sqTextHtml(g,v);
    else{
      h+='<div class="sqsay"><h4>'+(v.kind==='talk'?'מה כתב הגולש':'הנוסח שהגולש הציע')+'</h4><p>'+esc(v.kind!=='talk'&&g.edit&&g.edit.now||g.note)+'</p>'+
        (g.was?'<small>על המילים: "'+esc(sugShort(v.kind!=='talk'&&g.edit&&g.edit.bt||g.was,300))+'"</small>':'')+'</div>';
      if(v.kind==='lost')h+='<div class="sqwarn">השורה הזאת אינה כתובה היום בדף. כנראה תוקנה כבר, או שהנוסח השתנה. אפשר להיכנס לדף ולבדוק.</div>';
      if(v.kind==='near')h+='<div class="sqwarn">השורה השתנתה מאז שנכתבה ההצעה, ולכן אי אפשר להכניס אותה מעצמה. אפשר לתקן כאן ביד.</div>';
      if(SQM==='edit'&&v.s)h+='<div class="sqba one"><div class="n"><h4>התיקון שלך - אפשר לכתוב כאן</h4>'+sqEdBox({bh:v.s.h})+'</div></div>'}
    /* הצעות נוספות על אותה שורה */
    if(v.s){const S=slotsFull(),more=QQ.filter(x=>{if(x===g)return false;const y=sqLocate(x,S);return y&&y.k===v.s.k});
      if(more.length)h+='<div class="sqsum">יש עוד '+(more.length===1?'הצעה':more.length+' הצעות')+' על אותה שורה: '+more.map(x=>b("sqPick('"+esc(x.id)+"')",esc(sqWho(x))+' - '+esc(sugShort(x.note,30)),'lnk')).join(' ')+'</div>'}
    if(g.vers&&g.vers.length)h+='<div class="sqsum">הגולש עדכן את ההצעה. קודם כתב: "'+esc(sugShort(g.vers[g.vers.length-1].note,200))+'"</div>';
    if((g.thread||[]).length)h+='<div class="sqthr"><h4>ההתכתבות ביניכם</h4>'+g.thread.map(x=>'<p class="'+(x.from==='m'?'m':'p')+'"><b>'+(x.from==='m'?'אתה':esc(sqWho(g)))+':</b> '+esc(x.txt)+(x.t?' <small>'+sqAgo(x.t)+'</small>':'')+'</p>').join('')+'</div>';
    h+='<section class="sqsg">'+sqSugya(v,g)+'</section>';
    /* הפעולות: תמיד בתחתית המסך */
    h+='<div class="sgact'+(SQM?'':' std')+'">';
    if(SQM==='edit')h+=b('sqEditSave()','שמור את התיקון שלי ואשר','ok')+b("sqMode('')",'חזור בלי לשמור');
    else if(SQM==='rej')h+=sqAskBox('סיבת הדחייה (לא חובה, הגולש יראה אותה)','sqRejSend()','דחה את ההצעה','no');
    else if(SQM==='rep')h+=sqAskBox('תשובה לגולש, בלי להכריע','sqRepSend()','שלח תשובה','ok');
    else{
      const can=v.kind==='text'||v.kind==='struct';
      if(can)h+=b("sqDecide('"+id+"','accepted')",'אשר','ok','A');
      if(v.s&&v.kind!=='struct')h+=b("sqEditHere('"+id+"')",can?'תקן ואשר':'תקן בעצמי',can?'':'ok','E');
      if(v.kind==='talk')h+=b("sqDecide('"+id+"','accepted')",'טופל, בלי שינוי','keep');
      if(v.kind==='lost'||v.kind==='near')h+=b("sqDecide('"+id+"','stale')",'כבר לא שייך','keep');
      h+=b("sqDecide('"+id+"','rejected')",'דחה','no','D')+b("sqSkip('"+id+"')",'אחר כך','keep','S');
      h+='<details class="sgmore"><summary>עוד</summary><div>'+b("sqReply('"+id+"')",'השב לגולש')+
        (v.s&&g.edit&&g.pid?b("sqSame('"+id+"')",'אשר את כל ההצעות שלו מאותו סוג'):'')+
        (g.pid?b("sqTrust('"+esc(g.pid)+"',"+(g.tr?0:1)+")",g.tr?'בטל סימון מהימן':'סמן את המציע כמהימן'):'')+'</div></details>'}
    return h+'</div></article>'}
  function sqAskBox(lab,fn,go,cls){
    return '<label class="sqask"><span>'+lab+'</span><input type="text" id="sqtx" maxlength="200" value="'+esc(SQDRAFT).replace(/"/g,'&quot;')+'" oninput="SQDRAFT=this.value" onkeydown="if(event.key===\'Enter\'){event.preventDefault();'+fn+'}"></label>'+
      '<button type="button" class="'+cls+'" onclick="'+fn+'">'+go+'</button><button type="button" onclick="sqMode(\'\')">ביטול</button>'}

  /* ---------- הרשימה והמסך ---------- */
  function sqOrdered(){const S=slotsFull(),ok=[],lost=[];
    QQ.forEach(g=>{if(SQSKIP.has(g.id))return;const s=sqLocate(g,S);(s?ok:lost).push([g,s])});
    return {S,ok,lost}}
  function sqItem(g,s){
    const st=STYPES[g.type]||STYPES.nusach,id=esc(g.id);
    const t=g.edit&&g.edit.op!=='struct'&&g.type==='nusach'?(sugShort(g.was,34)+' ← '+sugShort(g.note,34)):g.type==='nusach'?(sugShort(g.was,34)+' ← '+sugShort(g.note,34)):sugShort(g.note,70);
    return '<div class="sqi'+(g.id===SQID?' cur':'')+(s?'':' old')+'"><input type="checkbox" class="sqsel" data-id="'+id+'" aria-label="סמן הצעה">'+
      '<button type="button" onclick="sqPick(\''+id+'\')"'+(g.id===SQID?' aria-current="true"':'')+'><b>דף '+esc(g.daf||'?')+'</b><span class="w">'+esc(sqWho(g))+'</span><span class="t">'+sqAgo(g.t)+'</span>'+
      '<span class="k" style="color:'+st[2]+'">'+st[0]+(g.mnew?' · הודעה חדשה':'')+(g.up?' · עודכנה':'')+(s?'':' · השורה השתנתה')+'</span><span class="x">'+esc(t)+'</span></button></div>'}
  function sqIds(){const o=sqOrdered();return o.ok.concat(o.lost)}
  function drawSq(){
    const box=$('#sgqb');if(!box)return;
    const L=sqIds();let i=L.findIndex(x=>x[0].id===SQID);
    if(i<0){i=Math.max(0,Math.min(L.length-1,SQCUR));const was=SQID;SQID=L.length?L[i][0].id:'';if(was!==SQID){SQM='';SQDRAFT='';SQUP=SQDN=0;SQAFTER=true}}
    SQCUR=i;SQSIG=sqSigNow();
    const old=[...box.querySelectorAll('.sqsel:checked')].map(x=>x.dataset.id);
    const y1=(box.querySelector('.sqmain')||{}).scrollTop||0,y2=(box.querySelector('.sqlist')||{}).scrollTop||0,same=box.dataset.id===SQID;
    const cur=L[i];
    const others=Object.keys(SQCNT).filter(k=>k!==SLUG&&SQCNT[k]>0).sort((a,b)=>SQCNT[b]-SQCNT[a]);
    let h='<header class="sqtop"><h2>הצעות הגולשים</h2>'+
      '<span class="sqn">'+esc(D.masechet)+': '+(SQMATCH===1?'הצעה אחת ממתינה':SQMATCH+' ממתינות')+'</span>'+
      others.slice(0,8).map(k=>'<button type="button" class="lnk" onclick="sqOther(\''+k+'\')">'+esc(sqMas(k))+' '+SQCNT[k]+'</button>').join('')+'<span class="sp"></span>'+
      (SQUNDO?'<button type="button" onclick="sqUndo()">בטל את הפעולה האחרונה</button>':'')+
      '<button type="button" class="sqclose" onclick="sqClose()">סגור ✕</button></header>';
    if(QQERR)h+='<div class="sqwarn bad" role="alert">לא ניתן לקרוא את ההצעות כרגע: '+esc(QQERR)+'</div>';
    h+='<div class="sqnav"><button type="button" onclick="sqMove(-1)"'+(i>0?'':' disabled')+'>→ הקודמת</button><span>'+(L.length?(i+1)+' מתוך '+L.length:'')+'</span>'+
      '<button type="button" onclick="sqMove(1)"'+(i<L.length-1?'':' disabled')+'>הבאה ←</button><button type="button" class="sqall" onclick="SQLIST=!SQLIST;drawSq()">'+(SQLIST?'סגור רשימה':'כל הרשימה')+'</button></div>';
    h+='<div class="sqcols'+(SQLIST?' lst':'')+'"><aside class="sqlist" aria-label="רשימת ההצעות">'+sqBulkBar()+
      L.map(([g,s])=>sqItem(g,s)).join('')+
      (SQSKIP.size?'<button type="button" class="sqx" onclick="SQSKIP.clear();drawSq()">הצג '+(SQSKIP.size===1?'הצעה אחת שהשארת':SQSKIP.size+' הצעות שהשארת')+' לאחר כך</button>':'')+
      (SQMATCH>SQSIZE?sqPager():'')+
      '<details class="sqflt"'+(SQFOPEN||SQF.pid||SQF.ty||SQF.daf||SQF.up?' open':'')+' ontoggle="SQFOPEN=this.open"><summary>סינון ופעולות על כמה הצעות</summary>'+sqFilterBar()+'</details></aside>'+
      '<main class="sqmain">'+(cur?sqRow(cur[0],cur[1]):'<div class="sqnone">'+(QQERR?'':'אין הצעות ממתינות ב'+esc(D.masechet)+'.'+(others.length?'<br>יש הצעות במסכתות אחרות, לחץ על שם המסכת למעלה.':''))+'</div>')+'</main></div>';
    box.innerHTML=h;box.dataset.id=SQID;
    old.forEach(x=>{const e=[...box.querySelectorAll('.sqsel')].find(y=>y.dataset.id===x);if(e)e.checked=true});sqBulkShow();
    const m=box.querySelector('.sqmain'),l=box.querySelector('.sqlist');if(same)m.scrollTop=y1;l.scrollTop=y2;
    const c=l.querySelector('.sqi.cur');if(c&&!same&&!SQLIST)c.scrollIntoView({block:'nearest'});
    const ed=$('#sqed');
    if(ed){ed.addEventListener('keydown',e=>{if(e.key==='Enter')e.preventDefault();e.stopPropagation();if(e.key==='Escape')sqMode('')});
      ed.addEventListener('paste',e=>{e.preventDefault();document.execCommand('insertText',false,(e.clipboardData.getData('text/plain')||'').replace(/\s+/g,' '))});
      ed.addEventListener('input',()=>{SQDRAFT=ed.innerHTML});ed.focus()}
    const tx=$('#sqtx');if(tx){tx.focus();tx.setSelectionRange(tx.value.length,tx.value.length)}}
  let SQFOPEN=false;
  function sqSigNow(){return JSON.stringify([QQ.map(g=>[g.id,g.ver||0]),SQCNT,SQMATCH,QQERR,DV])}
  /* רענון התור כל דקה: לא מצייר מחדש כשאין שינוי, ולעולם לא באמצע כתיבה */
  function sqRefresh(){if(SQM||SQSIG===sqSigNow()||document.querySelector('#sgqb .skimrow'))return;drawSq()}
  function sqCurPaint(){drawSq()}
  function sqPick(id){SQID=id;SQM='';SQDRAFT='';SQNOTE='';SQUP=SQDN=0;SQAFTER=true;SQLIST=false;drawSq()}
  function sqMove(d){const L=sqIds(),i=Math.max(0,Math.min(L.length-1,SQCUR+d));if(L[i]&&L[i][0].id!==SQID)sqPick(L[i][0].id)}
  function sqMode(m){SQM=m;SQDRAFT='';SQNOTE='';drawSq()}
  function sqSkip(id){const L=sqIds(),i=L.findIndex(x=>x[0].id===id);SQSKIP.add(id);SQID='';SQCUR=Math.max(0,i);SQNOTE='';drawSq()}
  function sqReply(id){SQID=id;sqMode('rep')}
  function sqIsOpen(){const p=$('#sgq');return !!(p&&p.classList.contains('open'))}
  function sqOpen(){if(!admKey()){admKeyAsk();return}
    sqLeave();SQNOTE='';if(!sqIsOpen())panel('sgq');drawSq();queueLoad()}
  function sqClose(){SQM='';SQDRAFT='';if(sqIsOpen())panel('sgq')}
  /* הצעות של מסכת אחרת: עוברים אליה, והמסך נפתח שם מעצמו */
  function sqOther(slug){try{sessionStorage.setItem('lg-sqopen',slug)}catch(e){}location.href=slug+'.html'}
  setTimeout(()=>{try{if(sessionStorage.getItem('lg-sqopen')===SLUG){sessionStorage.removeItem('lg-sqopen');if(isAdmin()&&admKey())sqOpen()}}catch(e){}},900);

  /* ---------- תיקון בתוך המסך ---------- */
  function sqEditHere(id){const g=QQ.find(x=>x.id===id);if(!g)return;
    const v=sqView(g);if(!v.s||v.kind==='struct'){sqEnter(id);return}
    SQID=id;sqMode('edit');const e=$('#sqed');if(e)e.scrollIntoView({block:'nearest'})}
  async function sqEditSave(){
    const g=QQ.find(x=>x.id===SQID),el=$('#sqed');if(!g||!el)return;
    const v=sqView(g),s=v.s;if(!s)return;
    let nowH=edSan(edClone(el)).innerHTML;
    if(s.h.indexOf('&nbsp;')<0)nowH=nowH.replace(/&nbsp;/g,' ');
    nowH=nowH.replace(/(<br>\s*)+$/,'').replace(/^\s+|\s+$/g,'');
    const now=plain(nowH);
    if(!now.trim()){SQNOTE='השורה ריקה. כדי למחוק שורה שלמה, היכנס לסוגיה ומחק אותה שם.';drawSq();return}
    if(now===s.t&&normH(nowH)===normH(s.h)){SQNOTE='לא שינית דבר בשורה.';drawSq();return}
    const E0=g.edit,E=E0||{};
    g.edit={k:s.k,bt:s.t,bh:s.h,bp:E.bp,was:s.t,wasH:s.h,now,nowH,ps:E.ps,psw:E.psw,wasP:E.wasP,daf:s.daf,mod:1};
    const dr=SQDRAFT;
    try{await sqDecide(g.id,'edited')}
    finally{if(QQ.find(x=>x.id===g.id)){if(E0)g.edit=E0;else delete g.edit;SQM='edit';SQDRAFT=dr;drawSq()}}}
  async function sqRejSend(){const id=SQID,r=SQDRAFT.trim();await sqDecide(id,'rejected',r)}
  async function sqRepSend(){const t=SQDRAFT.trim();if(!t)return;
    try{const j=await api('/reply',{method:'POST',body:JSON.stringify({id:SQID,text:t})});
      const i=QQ.findIndex(x=>x.id===SQID);if(i>-1&&j.rec)QQ[i]=sqClean(j.rec);sqMode('');toast('התשובה נשלחה לגולש.')}
    catch(e){SQNOTE='התשובה לא נשלחה: '+e.message;drawSq()}}

  /* ---------- כניסה לסוגיה ---------- */
  /* המסך נסגר, הדף נפתח על השורה, וסרגל קטן למטה מחזיק את ההצעה: אשר, תקן כאן, חזרה */
  function sqEnter(id){
    const g=QQ.find(x=>x.id===id);if(!g)return;const v=sqView(g);
    sqClose();SQIN={id,k:v.s?v.s.k:'',ed:false,done:''};
    if(v.s)jump(v.s.pi,v.s.id);
    else{const k0=dafKey(g.daf),pi=D.pages.findIndex(p=>dafKey(p.daf)===k0);if(pi>-1)toDaf(pi,1)}
    setTimeout(sqMark,60);sqInBar()}
  function sqLeave(){SQIN=null;const b=$('#sqin');if(b)b.remove();document.body.classList.remove('sqinon');sqMark()}
  function sqInBar(){
    if(!SQIN)return;let b=$('#sqin');
    if(!b){b=document.createElement('div');b.id='sqin';b.dir='rtl';b.setAttribute('role','region');b.setAttribute('aria-label','ההצעה שבטיפול');document.body.appendChild(b)}
    document.body.classList.add('sqinon');
    const g=QQ.find(x=>x.id===SQIN.id);
    if(!g||SQIN.done){b.innerHTML='<p><b>'+esc(SQIN.done||'ההצעה כבר טופלה.')+'</b></p><div class="bt"><button type="button" class="ok" onclick="sqOpen()">חזרה להצעות</button><button type="button" onclick="sqLeave()">הישאר בדף</button></div>';return}
    const v=sqView(g),id=esc(g.id);
    let t='';
    if(v.kind==='text'){const P=sqPair(v);t='<p class="chg"><span>'+(SQIN.ed?'הצעת הגולש':'המוצע')+':</span> '+P.n+'</p>'}
    else if(v.kind==='struct')t='<p class="chg"><span>'+esc(structName(g.edit))+':</span> '+esc(structShow(g.edit))+'</p>';
    else t='<p class="chg"><span>כתב:</span> '+esc(g.note)+'</p>';
    b.innerHTML='<p><b>ההצעה של '+esc(g.name?g.name:'גולש שלא כתב את שמו')+'</b> · דף '+esc(g.daf||'')+' · '+sqAgo(g.t)+'</p>'+t+'<div class="bt">'+
      (SQIN.ed?'<button type="button" class="ok" onclick="sqSelfDone()">סיימתי לתקן, סגור את ההצעה</button>'
        :((v.kind==='text'||v.kind==='struct')?'<button type="button" class="ok" onclick="sqDecide(\''+id+'\',\'accepted\')">אשר</button>':'')+
         '<button type="button" onclick="sqSelfEdit()">תקן כאן בדף</button>')+
      '<button type="button" onclick="sqBack()">חזרה להצעות</button></div>'}
  function sqBack(){const id=SQIN&&SQIN.id;if(EDIT&&SQIN&&SQIN.ed)setEdit(false);sqLeave();if(id)SQID=id;sqOpen()}
  function sqSelfEdit(){if(!SQIN)return;SQIN.ed=true;SUGM=false;if(!EDIT)setEdit(true);sqInBar();
    setTimeout(()=>{sqMark();const el=SQIN&&SQIN.k&&$('#flow').querySelector('[data-ek="'+SQIN.k+'"]');if(el){toEl(el);el.focus({preventScroll:true})}},80)}
  /* המנהל תיקן בעצמו בעורך הרגיל: העריכה כבר נשמרה במסלול שלה, וכאן רק נסגרת ההצעה */
  async function sqSelfDone(){
    if(!SQIN)return;const g=QQ.find(x=>x.id===SQIN.id);if(!g)return;
    if(EDIT)setEdit(false);
    const s=SQIN.k?slotsFull().find(x=>x.k===SQIN.k):null;
    try{await api('/decide',{method:'POST',body:JSON.stringify({id:g.id,st:'edited',now:s?s.t:'',reason:''})})}
    catch(e){toast('ההצעה לא נסגרה: '+e.message,6000);return}
    SQUNDO={id:g.id,g,prev:null,k:'',wasH:''};sqGone(g.id);sqBadge();
    SQIN.done='התיקון שלך נשמר, וההצעה נסגרה.';sqInBar()}
  /* סימון השורות שיש עליהן הצעה, והשורה שבטיפול */
  function sqMark(){const f=$('#flow');if(!f)return;
    f.querySelectorAll('.sgp,.sqinl').forEach(x=>x.classList.remove('sgp','sqinl'));
    if(!isAdmin())return;
    if(QQ.length){const S=slotsFull();
      for(const g of QQ){const s=sqLocate(g,S);if(!s)continue;const el=f.querySelector('[data-ek="'+s.k+'"]');if(el)el.classList.add('sgp')}}
    if(SQIN&&SQIN.k){const el=f.querySelector('[data-ek="'+SQIN.k+'"]');if(el)el.classList.add('sqinl')}}

  /* ---------- הצעה שהוכרעה לא חוזרת ----------
     רשימת ההצעות בשרת מתעדכנת באיחור של דקה ויותר, והצעה שאושרה הייתה חוזרת לתור ומבלבלת. המכשיר זוכר מה הוכרע. */
  let SQGONE={};try{SQGONE=JSON.parse(localStorage.getItem('lg-sqgone')||'{}')}catch(e){SQGONE={}}
  function sqGoneSave(){const n=Date.now();for(const k in SQGONE)if(n-SQGONE[k]>15*60000)delete SQGONE[k];try{localStorage.setItem('lg-sqgone',JSON.stringify(SQGONE))}catch(e){}}
  function sqGone(id){SQGONE[id]=Date.now();sqGoneSave();if(QQ.some(x=>x.id===id)){QQ=QQ.filter(x=>x.id!==id);QQTOT=Math.max(0,QQTOT-1);SQMATCH=Math.max(0,SQMATCH-1);if(SQCNT[SLUG])SQCNT[SLUG]--}}
  function sqUngone(id){delete SQGONE[id];sqGoneSave()}
  function sqFresh(items){let n=0;const o=(items||[]).filter(g=>{if(SQGONE[g.id]){n++;return false}return true}).map(sqClean);return {items:o,hid:n}}

  /* ---------- מקשים ---------- */
  document.addEventListener('keydown',e=>{
    if(!sqIsOpen()||!isAdmin()||document.querySelector('.modal'))return;
    const t=e.target;
    if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();if(SQM)sqMode('');else sqClose();return}
    if(/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)||t.isContentEditable||document.querySelector('#sgqb .skimrow'))return;
    if(e.ctrlKey&&!e.altKey&&e.code==='KeyZ'){e.preventDefault();e.stopImmediatePropagation();sqUndo();return}
    if(e.ctrlKey||e.altKey||e.metaKey||SQM)return;
    const go=f=>{e.preventDefault();e.stopImmediatePropagation();f()};
    if(e.key==='ArrowDown'||e.code==='KeyJ')go(()=>sqMove(1));
    else if(e.key==='ArrowUp'||e.code==='KeyK')go(()=>sqMove(-1));
    else if(!SQID)return;
    else if(e.code==='KeyA')go(()=>{if(['text','struct'].indexOf(sqView(QQ.find(x=>x.id===SQID)).kind)>-1)sqDecide(SQID,'accepted')});
    else if(e.code==='KeyD')go(()=>sqDecide(SQID,'rejected'));
    else if(e.code==='KeyS')go(()=>sqSkip(SQID));
    else if(e.code==='KeyE')go(()=>sqEditHere(SQID));
    else if(e.code==='KeyR')go(()=>sqReply(SQID))},true);

  /* ---------- מראה: כהה על לבן, אותיות גדולות, בלי תלות בערכת הנושא ---------- */
  (function(){const st=document.createElement('style');const F='"Segoe UI",Arial,"Noto Sans Hebrew",sans-serif';st.textContent=
    '#sgq.panel{left:0;right:0;width:auto;padding:0;border:0;overflow:hidden;background:#f3f4f6;color:#111;color-scheme:light;font:400 18px/1.5 '+F+
      ';--ui:'+F+';--paper:#fff;--ink:#111;--sheet:#fff;--parch:#fff;--tx:#111;--tx2:#444;--line:#cfd4da;--blue:#174a7c;--gn:#1d6b36;--rd:#a3221a}'+
    '#sgq #sgqb{font:inherit}#sgq .sqba p,#sgq .sqsay p,#sgq #sqed,#sgq .sqflow{--ui:Frank,"David",serif}#sgq.panel.open{display:block}#sgq>.x,#sgq>h3{display:none}#sgqb{height:100%;display:flex;flex-direction:column}'+
    '#sgq button,#sqin button{font:600 17px/1.25 '+F+';letter-spacing:0;color:#174a7c;background:#fff;border:1.5px solid #8fa3b8;border-radius:8px;padding:8px 16px;min-height:44px;margin:0;box-shadow:none;text-shadow:none;display:inline-flex;align-items:center;justify-content:center;gap:6px;cursor:pointer}'+
    '#sgq button:hover:not(:disabled),#sqin button:hover{background:#e8f0f8;border-color:#174a7c}#sgq button:disabled{opacity:.4;cursor:default}'+
    '#sgq button:focus-visible,#sqin button:focus-visible{outline:3px solid #f0a500;outline-offset:2px}'+
    '#sgq button.ok,#sqin button.ok{background:#1d6b36;border-color:#1d6b36;color:#fff}#sgq button.ok:hover,#sqin button.ok:hover{background:#155227}'+
    '#sgq button.no{color:#a3221a;border-color:#a3221a}#sgq button.no:hover{background:#fdecea}'+
    '#sgq button.lnk{min-height:34px;padding:3px 12px;font-size:16px;font-weight:500}'+
    '.sqtop{flex:none;display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:8px 18px;background:#fff;border-bottom:1px solid #cfd4da}'+
    '#sgq .sqtop h2{margin:0;font:700 23px/1.3 '+F+';color:#111}.sqtop .sqn{font-size:18px;font-weight:600;color:#174a7c}.sqtop .sp{flex:1}'+
    '.sqnav{display:none;flex:none;align-items:center;gap:8px;padding:6px 10px;background:#fff;border-bottom:1px solid #cfd4da;font-weight:600}.sqnav span{flex:1;text-align:center}'+
    '.sqcols{flex:1;min-height:0;display:grid;grid-template-columns:330px minmax(0,1fr)}'+
    '.sqlist{overflow:auto;background:#fff;border-inline-end:1px solid #cfd4da;padding:0 0 20px}'+
    '.sqi{display:flex;align-items:flex-start;border-bottom:1px solid #dfe3e8;border-inline-start:6px solid transparent}.sqi.cur{background:#e3eefa;border-inline-start-color:#174a7c}'+
    '.sqi .sqsel{width:20px;height:20px;margin:16px 8px 0 0;flex:none;accent-color:#174a7c}'+
    '#sgq .sqi>button{flex:1;min-width:0;display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:1px 10px;text-align:start;justify-content:stretch;justify-items:start;border:0;border-radius:0;background:none;color:#111;padding:10px 10px 11px;font-weight:400}'+
    '#sgq .sqi>button:hover{background:rgba(23,74,124,.07)}.sqi b{font-size:18px}.sqi .w{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:100%}.sqi .t{color:#444;font-size:15px}'+
    '.sqi .k{grid-column:1/-1;font-size:15px;font-weight:600}.sqi .x{grid-column:1/-1;font-size:16px;color:#333;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:100%}'+
    '.sqmain{overflow:auto;padding:16px 22px 0;scroll-behavior:auto}#sgq .sgrow{max-width:1180px;margin:0 auto;padding:0;border:0;background:none;display:block;line-height:1.5}'+
    '.sqfacts{display:flex;flex-wrap:wrap;gap:0;margin:0 0 14px;background:#fff;border:1px solid #cfd4da;border-radius:10px}'+
    '.sqfacts>div{flex:1 1 140px;padding:9px 16px;border-inline-start:1px solid #e2e6ea}.sqfacts>div:first-child{border-inline-start:0}'+
    '.sqfacts dt{font-size:15px;color:#555}.sqfacts dd{margin:0;font-size:19px;font-weight:700;color:#111}#sgq .sqfacts small{display:block;font-size:15px;font-weight:400;color:#444}'+
    '#sgq h4{margin:0 0 6px;font:700 17px/1.4 '+F+';color:#111}'+
    '#sgq .sqba{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:0 0 14px}#sgq .sqba.one{grid-template-columns:1fr}'+
    '#sgq .sqba>div{border-radius:10px;padding:12px 18px 14px;background:#fff;color:#111;border:2px solid}#sgq .sqba .o{border-color:#c9564c}#sgq .sqba .n{border-color:#2f8a4c}'+
    '#sgq .sqba .o h4{color:#a3221a}#sgq .sqba .n h4{color:#1d6b36}'+
    '#sgq .sqba p,.sqsay p,#sqed{margin:0;font-family:Frank,"David",serif;font-size:27px;line-height:1.5;color:#111;overflow-wrap:anywhere}'+
    '.sqdel{background:#fbd5d0;color:#7d130c;text-decoration:line-through;text-decoration-thickness:2px;border-radius:3px;padding:0 2px}'+
    '.sqadd{background:#c5ecd0;color:#0c4a20;box-shadow:inset 0 -3px 0 #2f8a4c;border-radius:3px;padding:0 2px}'+
    '.sqmk{background:#fbe3c0;border-radius:3px;padding:0 2px}'+   /* שינוי עיצוב בלבד: בלי קו מחיקה */
    '.sqdel *,.sqadd *{color:inherit!important}'+
    '#sqed{border:2px dashed #2f8a4c;border-radius:8px;padding:6px 12px;background:#f6fff8;outline:0;min-height:1.6em}#sqed:focus{border-style:solid;box-shadow:0 0 0 3px #c5ecd0}'+
    '.sqsay{background:#fff;border:2px solid #b0721a;border-radius:10px;padding:12px 18px 14px;margin:0 0 14px}#sgq .sqsay small{display:block;margin-top:6px;font-size:17px;color:#333}'+
    '#sgq .sqwarn{background:#fff4d1;border:1px solid #d9a520;border-radius:8px;padding:9px 16px;margin:0 0 14px;font-size:18px;color:#3d2c00}#sgq .sqwarn.bad{background:#fdecea;border-color:#a3221a;color:#7d130c}'+
    '.sqsum{margin:0 0 14px;font-size:18px;color:#222}'+
    '.sqthr{background:#fff;border:1px solid #cfd4da;border-radius:10px;padding:10px 18px;margin:0 0 14px}.sqthr p{margin:4px 0}.sqthr p b{display:inline!important}.sqthr small{color:#555;font-size:15px}'+
    '.sqsg{background:#fff;border:1px solid #cfd4da;border-radius:10px;padding:0 0 10px;margin:0 0 16px;overflow:hidden}'+
    '.sqsgh{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;padding:8px 18px;border-bottom:1px solid #e2e6ea}.sqsgh>b{font-size:18px}.sqgo{margin-inline-start:auto!important}'+
    '.sqtog{display:inline-flex}#sgq .sqtog button{border-radius:0;min-height:38px;padding:4px 14px;font-size:16px}#sgq .sqtog button:first-child{border-radius:0 8px 8px 0}#sgq .sqtog button:last-child{border-radius:8px 0 0 8px;border-inline-start:0}'+
    '#sgq .sqtog button.on{background:#174a7c;border-color:#174a7c;color:#fff}'+
    '#sgq .sqx{display:flex;width:max-content;margin:10px auto 0;min-height:36px;font-size:16px;font-weight:500}'+
    '#sgq .flow.sqflow{display:block;width:auto!important;height:auto;margin:0!important;padding:14px 8px 4px;overflow:visible;background:#fff;color:#111;flex:none;zoom:1.3}'+
    '#sgq .sqflow .mlabel{min-height:0;padding:1px 5px;font-size:11px;pointer-events:none}'+
    '.sqhere{background:#fff3b8;box-shadow:0 0 0 4px #fff3b8;border-radius:2px;-webkit-box-decoration-break:clone;box-decoration-break:clone}'+
    '#sgq .sgact{position:sticky;bottom:0;z-index:3;display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:0;padding:12px 0 14px;background:#f3f4f6;border-top:1px solid #cfd4da}'+
    '#sgq .sgact>button{flex:0 1 auto;min-width:120px;min-height:50px!important;font-size:19px!important}#sgq .sgact>button.ok{min-width:170px;background:#1d6b36!important;border-color:#1d6b36!important;color:#fff!important}'+
    '#sgq .sgmore{flex:none;position:relative}#sgq .sgmore>summary{color:#174a7c;font-size:18px;padding:10px 12px}#sgq .sgmore>div{position:absolute;bottom:100%;inset-inline-end:0;width:max-content;max-width:86vw;flex-direction:column;background:#fff;border:1px solid #8fa3b8;border-radius:10px;padding:10px;box-shadow:0 6px 24px rgba(0,0,0,.2)}'+
    '.sqask{flex:1 1 320px;display:flex;flex-direction:column;gap:3px}.sqask span{font-size:16px;color:#333}#sgq .sqask input{font:400 19px/1.4 '+F+';padding:8px 12px;border:1.5px solid #8fa3b8;border-radius:8px;background:#fff;color:#111;width:100%;box-sizing:border-box}'+
    '.sqnone{padding:60px 20px;text-align:center;font-size:22px;color:#333}'+
    '#sgq .sqflt{padding:12px 14px}#sgq .sqflt>summary{cursor:pointer;color:#174a7c;font-weight:600}#sgq .sgbar{gap:8px}#sgq .sgbar button,#sgq .sgbar select,#sgq .sgbar input[type=text]{font:500 16px/1.3 '+F+'!important;color:#111;background:#fff;border:1px solid #8fa3b8;border-radius:8px;padding:6px 10px;min-height:40px!important;max-width:100%}'+
    '#sgq .sgbulk{margin:0;border-radius:0;background:#e3eefa;border:0;border-bottom:1px solid #174a7c}#sgq .dr{color:#333;font-size:16px}'+
    /* הסרגל שבתוך הסוגיה */
    '#sqin{position:fixed;bottom:14px;left:50%;transform:translateX(-50%);z-index:60;width:min(860px,94vw);box-sizing:border-box;background:#fff;color:#111;border:2px solid #174a7c;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,.35);padding:10px 16px 12px;font:400 17px/1.45 '+F+'}'+
    '#sqin p{margin:0 0 6px}#sqin .chg{font-family:Frank,"David",serif;font-size:22px;max-height:4.4em;overflow:auto}#sqin .chg>span:first-child{font:600 16px/1 '+F+';color:#444}#sqin .bt{display:flex;flex-wrap:wrap;gap:8px}'+
    '.flow .sqinl{outline:3px solid #174a7c;outline-offset:3px;border-radius:3px;background:#fff3b8}'+
    'body.sqinon .flow{padding-bottom:210px!important}'+
    'body:has(#sgq.open) #lk-fab,html:has(#sgq.open) #lk-fab,body.sqinon #lk-fab,body:has(#sgq.open) #flal,body.sqinon #flal,html:has(body.sqinon) #lk-fab,body:has(#sgq.open) #mbot{display:none!important}'+
    '@media (max-width:900px){.sqnav{display:flex}.sqcols{grid-template-columns:minmax(0,1fr)}.sqcols .sqlist{display:none}.sqcols.lst .sqlist{display:block}.sqcols.lst .sqmain{display:none}'+
      '.sqtop{padding:6px 10px;gap:6px 8px}#sgq .sqtop h2{font-size:20px}.sqmain{padding:10px 10px 0}#sgq .sqba{grid-template-columns:1fr;gap:10px}.sqfacts>div{flex:1 1 44%;padding:7px 12px;border:0}.sqfacts dd{font-size:17px}'+
      '#sgq .sqba p,.sqsay p,#sqed{font-size:24px}#sgq .sgact{gap:8px}#sgq .sgact>button{flex:1 1 28%;min-width:0;padding:8px 6px}#sgq .sgact>button.ok{min-width:0}}'+
    /* טלפון: הנוסח לפני ואחרי צריך להיראות בלי גלילה, ולכן הכותרת והפרטים מצטמצמים */
    '@media (max-width:600px){#sgq .sqtop h2{display:none}.sqtop .lnk{display:none!important}#sgqb:has(.sqcols.lst) .sqtop .lnk{display:inline-flex!important}.sqnav{padding:4px 10px}#sgq .sqnav button,#sgq .sqtop button{min-height:40px;padding:4px 12px}'+
      '.sqfacts{padding:4px 0;margin-bottom:10px}.sqfacts>div{flex:1 1 100%;display:flex;flex-wrap:wrap;align-items:baseline;gap:0 8px;padding:1px 12px}.sqfacts dt{min-width:4.6em}.sqfacts dd{font-size:16px}#sgq .sqfacts small{display:inline;margin-inline-start:6px;font-size:14px}.sqfacts>div:nth-child(3) small{display:none!important}}'+
    /* במגע יש סרגל פעולות קבוע (touch_review.js): הכפתורים הכפולים מוסתרים */
    'html.tch-sq #sgq .sgact.std>button:not(.keep){display:none}html.tch-sq #sgq .sqnav button:not(.sqall){display:none}html.tch-sq #sgq .sgact.std{position:static}'+
    '@media print{#sqin,#sgq{display:none!important}}';
    document.head.appendChild(st)})();
