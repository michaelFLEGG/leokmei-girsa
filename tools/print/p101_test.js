// פרומפט 101 (29.11.2026): בדיקה אוטומטית - כניסה מהירה למצב דפוס ו-Ctrl+3 שאינו מסרב.
// נכשלת (קוד יציאה 1) אם:
//   1. F8 על פרק שהוכן מראש (ההכנה ברקע של מצב הדפוס) לוקח יותר מ-2 שניות עד שהעמודים מוצגים;
//   2. ב-F8 הזה יש משימה שחוסמת את הדף יותר מ-300 אלפיות (בכניסה בלי הכנה: יותר משנייה וחצי - עד התיקון היו 6-7 שניות.
//      שלב מדידת השורות נשאר בנתחים של כחצי שנייה: הפסקה באמצעו נותנת לקוד האתר לגעת בשורות שכבר נמדדו);
//   3. Ctrl+3 נדחה על שורת טקסט (כותרת נושא, ד"ה משנה, גוף, שורה עם כותרת צד), בתצוגה הרגילה במצב עריכה או במצב דפוס,
//      או שהשורה אינה הופכת לכותרת נושא / חוזרת לגוף.
// מדווחת גם את הכניסה הראשונה (בלי מטמון) ואת הכניסה השנייה (מטמון המדידות חם).
// הרצה:  node tools/print/p101_test.js [--tree] [--path /ketubot.html#p=2] [--keys u1377.0,u1372.1,u1372.0,u1765.0]
//   --tree: mas.js של האתר החי מוחלף בזיכרון במנוע ובמצב הדפוס מן העץ (ובעורך מן העץ, אם build_site.py זמין) - לפני פרסום.
// שום דבר אינו נכתב לאתר: כל בקשה שאינה GET נחסמת, והשינויים נשארים בדפדפן הזמני.
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');const os=require('os');
const ROOT=path.resolve(__dirname,'..','..');
const A=process.argv.slice(2),arg=(k,d)=>{const i=A.indexOf(k);return i>-1?A[i+1]:d};
const TREE=A.includes('--tree'),PTH=arg('--path','/ketubot.html#p=2'),KEYS=arg('--keys','u1377.0,u1372.1,u1372.0,u1765.0').split(','),SITE=arg('--site','https://leokmei.com');
function treeMas(live){
  const eng=fs.readFileSync(ROOT+'/tools/print_engine.js','utf8'),pm=fs.readFileSync(ROOT+'/tools/print_mode.js','utf8');
  let a=live.indexOf('/* =================== מנוע הדפסה ל-PDF');a=live.lastIndexOf('\n',a)+1;let b=live.indexOf('/* =================== הורד וורד');b=live.lastIndexOf('\n',b)+1;
  let js=live.slice(0,a)+eng+'\n'+live.slice(b);let s0=js.indexOf('/* =================== מצב דפוס');s0=js.lastIndexOf('\n',s0)+1;const s1=js.indexOf('  })();\n',s0)+'  })();\n'.length;
  js=js.slice(0,s0)+pm+'\n'+js.slice(s1);
  const bs=fs.readFileSync(ROOT+'/tools/build_site.py','utf8'),m0=bs.indexOf('  /* פרומפט 101 (29.11.2026, מיכאל'),m1=bs.indexOf('  function keysCard(){');
  const h0=js.indexOf('  function headKey(k){'),h1=js.indexOf('  function keysCard(){');
  if(m0>-1&&h0>-1&&!js.includes('function psTarget(')){js=js.slice(0,h0)+bs.slice(m0,m1)+js.slice(h1);
    js=js.replace("  function setPs(c){\n    const el=edEl();","  function setPs(c,el0){\n    const el=el0||edEl();").replace(`"setPs('"+p[0]+"')"`,`"psMenu('"+p[0]+"')"`)}
  return js}
async function ctxOf(udd,warm){
  const ctx=await chromium.launchPersistentContext(udd,{viewport:{width:1400,height:900},serviceWorkers:'block'});
  await ctx.addInitScript(w=>{try{localStorage.setItem('lg-admin','1');localStorage.setItem('lg-pm-on','0');if(w)localStorage.setItem('lg-pm-used',String(Date.now()));else window.__PMNOWARM=1}catch(e){}
    window.__lt=[];try{new PerformanceObserver(l=>{for(const e of l.getEntries())window.__lt.push([e.startTime,e.duration])}).observe({type:'longtask',buffered:true})}catch(e){}},warm);
  await ctx.route('**/*',async r=>{const q=r.request();if(!['GET','HEAD','OPTIONS'].includes(q.method()))return r.abort();
    if(TREE&&/\/mas\.js(\?|$)/.test(q.url())){const res=await r.fetch();return r.fulfill({response:res,body:treeMas(await res.text())})}return r.continue()});
  return ctx}
async function open(ctx){
  const pg=ctx.pages()[0]||await ctx.newPage();
  await pg.goto(SITE+PTH,{waitUntil:'load',timeout:120000});
  await pg.waitForFunction(()=>window.lkPrintMode&&document.querySelector('#flow .row'),null,{timeout:90000});
  await pg.waitForTimeout(3000);return pg}
async function f8(pg){
  const lt0=await pg.evaluate(()=>performance.now()),t0=Date.now();
  await pg.keyboard.press('F8');
  await pg.waitForFunction(()=>{const s=window.lkPrintMode.state();let n=0;try{n=document.getElementById('pmf').contentDocument.querySelectorAll('#prnout > .pg, #prnout > .shp').length}catch(e){}return !s.busy&&s.pages>0&&n>0},null,{timeout:300000,polling:50});
  const sec=(Date.now()-t0)/1000;
  const lt=(await pg.evaluate(()=>window.__lt)).filter(x=>x[0]>lt0).map(x=>Math.round(x[1]));
  return {sec,longMax:lt.length?Math.max(...lt):0}}
async function ctrl3(pg,mode,fails){
  const fr=mode==='pm'?pg.frame({url:/print=1/}):null;
  if(mode==='ed'){await pg.evaluate(()=>setEdit(true));await pg.waitForTimeout(1500)}
  const flash=()=>pg.evaluate(()=>{const b=document.getElementById('edflash');const t=b&&b.style.display!=='none'?b.textContent:'';if(b){b.textContent='';b.style.display='none'}return t});
  const isNose=u=>(mode==='pm'?fr:pg).evaluate(([u,pm])=>{const r=pm?document.querySelector('#prnout .row[data-u="'+u+'"]'):document.getElementById('u'+u);if(!r)return null;
    return r.classList.contains('nose')||!!r.querySelector(':scope > .main > p.nose')},[u,mode==='pm']);
  for(const key of KEYS){
    const m=/^u(\d+)\.(\w+)$/.exec(key),u=m[1];let k=m[2];
    for(let rep=0;rep<2;rep++){
      const was=await isNose(u);
      const root=mode==='pm'?fr:pg,scope=mode==='pm'?'#prnout .row[data-u="'+u+'"]':'#u'+u;
      let sel=k==='0'?(key.endsWith('.0')&&rep===0?scope+' .anchor, '+scope+' > .main':scope+' > .main > p'):scope+' > .main > p:nth-of-type('+k+')';
      if(rep===1&&k==='0'&&!(await root.locator(scope+' .anchor').count()))sel=scope+' > .main > p, '+scope+' > .main';
      const loc=root.locator(sel).first();if(!(await loc.count())){fails.push(mode+' '+key+': השורה לא נמצאה');break}
      await loc.scrollIntoViewIfNeeded();const bb=await loc.boundingBox();await loc.click({position:{x:bb.width*0.5,y:Math.max(2,bb.height-6)}});await pg.waitForTimeout(300);
      await pg.keyboard.press('Control+Digit3');await pg.waitForTimeout(900);
      const f=await flash(),now=await isNose(u);
      const ok=!/חל על פסקת גוף|העמד את הסמן|אין סגנון/.test(f)&&now!==was;
      console.log((ok?'  ok  ':'  FAIL')+' '+mode+' '+key+' #'+(rep+1)+': '+(was?'כותרת':'גוף')+' -> '+(now?'כותרת':'גוף')+(f?' ("'+f+'")':''));
      if(!ok)fails.push(mode+' '+key+' #'+(rep+1)+': '+f)}}}
(async()=>{
  const fails=[],tmp=fs.mkdtempSync(path.join(os.tmpdir(),'p101-'));
  console.log('פרומפט 101 - בדיקה: '+SITE+PTH+(TREE?' (קוד מן העץ)':''));
  // א. כניסה ראשונה (בלי מטמון) ושנייה (מטמון חם), בלי הכנה מראש
  let ctx=await ctxOf(tmp+'/a',false),pg=await open(ctx);
  const c1=await f8(pg);console.log('  כניסה ראשונה (בלי מטמון): '+c1.sec.toFixed(2)+' שנ\', משימה ארוכה '+c1.longMax+' מ"ש');
  if(c1.longMax>1500)fails.push('משימה חוסמת בכניסה ראשונה: '+c1.longMax+' מ"ש');
  await ctx.close();ctx=await ctxOf(tmp+'/a',false);pg=await open(ctx);
  const c2=await f8(pg);console.log('  כניסה שנייה (מטמון חם): '+c2.sec.toFixed(2)+' שנ\', משימה ארוכה '+c2.longMax+' מ"ש');
  if(c2.longMax>1500)fails.push('משימה חוסמת בכניסה שנייה: '+c2.longMax+' מ"ש');
  await ctrl3(pg,'pm',fails);
  await ctx.close();
  // ב. הכנה מראש (מנהל שעבד במצב דפוס): F8 חייב להיות מתחת ל-2 שניות
  ctx=await ctxOf(tmp+'/b',true);pg=await open(ctx);
  await pg.waitForFunction(()=>{const w=window.lkPrintMode.warmState&&window.lkPrintMode.warmState();return w&&w.done},null,{timeout:300000,polling:500});
  const c3=await f8(pg);const ad=await pg.evaluate(()=>window.lkPrintMode.adopted&&window.lkPrintMode.adopted());
  console.log('  F8 אחרי הכנה מראש: '+c3.sec.toFixed(2)+' שנ\' (הוכן מראש: '+(ad?'כן':'לא')+'), משימה ארוכה '+c3.longMax+' מ"ש');
  if(c3.sec>2)fails.push('F8 אחרי הכנה מראש: '+c3.sec.toFixed(2)+' שנ\' (יעד: עד 2)');
  if(c3.longMax>300)fails.push('משימה חוסמת ב-F8: '+c3.longMax+' מ"ש');
  await ctx.close();
  // ג. Ctrl+3 בתצוגה הרגילה במצב עריכה
  ctx=await ctxOf(tmp+'/c',false);pg=await open(ctx);await ctrl3(pg,'ed',fails);await ctx.close();
  fs.rmSync(tmp,{recursive:true,force:true});
  console.log(fails.length?'נכשל:\n - '+fails.join('\n - '):'עבר');
  process.exit(fails.length?1:0)})().catch(e=>{console.error(e);process.exit(2)});
