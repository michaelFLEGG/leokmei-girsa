/* פרומפט 114: בדיקת "חזרה מהירה" בלי כותרת כפולה ברצף.
   מריץ את qrDedupe (מתוך tools/print_engine.js, בין הסימנים QRDEDUPE) על שלושה פרקים מוכרים
   (tools/print/fixtures: הפלט של qrData באתר החי לפני התיקון) ומוודא:
   1. אין שני פריטים עוקבים שאחד מהם מוכל בשני (כולל שם המשנה מול הפריט הראשון).
   2. לא נעלם שום נושא או ד"ה בעל תוכן ייחודי: כל פריט שהיה - מילותיו נמצאות (לפי הסדר) בפריט שנשאר,
      או בשם המשנה ובהמשך שאחריו.
   3. עירובין ב: "רבי יהודה אומר" אינו מופיע פעמיים ברצף.
   הרצה: node tools/print/qr_dedupe_test.js */
const fs=require('fs'),path=require('path');
const src=fs.readFileSync(path.join(__dirname,'..','print_engine.js'),'utf8');
const a=src.indexOf('/*QRDEDUPE-START*/'),b=src.indexOf('/*QRDEDUPE-END*/');
if(a<0||b<0){console.error('qrDedupe לא נמצא');process.exit(1)}
const qrDedupe=new Function(src.slice(a,b)+'\nreturn qrDedupe;')();
const STOP={'וכו':1,'כו':1,'וגו':1,'וכולי':1};
const dec=s=>String(s||'').replace(/<[^>]*>/g,' ').replace(/&nbsp;/g,' ').replace(/&quot;/g,'"').replace(/&#0?39;|&apos;/g,"'").replace(/&amp;/g,'&');
function tok(h){const R=dec(h).replace(/^\s*המשך:/,'').split(/\s+/).filter(Boolean),o=[];
  R.forEach((w,i)=>{w=w.replace(/[֑-ׇ]/g,'');if(i===0&&R.length>1&&/^\(?[א-ת]{1,2}[.)]$/.test(w))return;
    w.split(/[^א-ת]+/).forEach(x=>{if(x&&!STOP[x])o.push(x)})});return o}
const eq=(x,y)=>{if(x===y)return true;const s=x.length<y.length?x:y,l=x.length<y.length?y:x;return (s.length===1&&l.length>1&&l[0]===s)||(l.length===s.length+1&&(l[0]==='ו'||l[0]==='ה')&&l.slice(1)===s)};
const eqIn=(a,b)=>a===b||(a.length===1&&b.length>1&&b[0]===a)||(b==='ר'&&(a==='רבי'||a==='רב'))||(a.length!==1&&b.length!==1&&eq(a,b));
function within(s,l){if(!s.length||s.length>l.length)return false;let j=0;for(let i=0;i<l.length&&j<s.length;i++)if(eqIn(s[j],l[i]))j++;return j===s.length}
const contained=(x,y)=>{const X=tok(x),Y=tok(y);return X.length&&Y.length&&(within(X,Y)||within(Y,X))};
function seq(d){const s=[];d.pre.forEach(it=>s.push({t:it.k,h:it.h}));
  d.ms.forEach(m=>{s.push({t:'mh',h:m.dh});m.ns.forEach(x=>s.push({t:'ns',h:x}));m.subs.forEach(it=>s.push({t:it.k,h:it.h}))});return s}
let fail=0;const say=(ok,msg)=>{console.log((ok?'עבר  ':'נכשל ')+msg);if(!ok)fail++};
for(const f of fs.readdirSync(path.join(__dirname,'fixtures')).filter(x=>/^qr-.*\.json$/.test(x))){
  const before=JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures',f),'utf8'));
  const after=qrDedupe(JSON.parse(JSON.stringify(before)));
  /* 1 */
  const s=seq(after),bad=[];
  for(let i=1;i<s.length;i++){if(s[i].t==='mh')continue;if(contained(s[i-1].h,s[i].h))bad.push(tok(s[i-1].h).join(' ')+' || '+tok(s[i].h).join(' '))}
  const known=[/^פשט/];   /* שני נושאים שונים במשנה (העני / בעל הבית) - חפיפה במילים בלבד */
  say(!bad.filter(x=>!known.some(r=>r.test(x))).length,f+': אין פריט עוקב מוכל'+(bad.length?' ('+bad.join(' ; ')+')':''));
  /* 2 */
  const lost=[];
  before.ms.forEach((m,i)=>{const am=after.ms[i],H=tok(am.dh),pool=[...am.ns,...am.subs.map(x=>x.h)];
    [...m.ns,...m.subs.map(x=>x.h)].forEach(h=>{const X=tok(h);if(!X.length)return;
      const ok=within(X,H)||pool.some(p=>{const P=tok(p);return within(X,P)||within(X,H.concat(P))});
      if(!ok)lost.push(X.join(' '))})});
  before.pre.forEach(it=>{const X=tok(it.h);if(X.length&&!after.pre.some(p=>within(X,tok(p.h))))lost.push(X.join(' '))});
  say(!lost.length,f+': לא נעלם תוכן ייחודי'+(lost.length?' ('+lost.join(' ; ')+')':''));
  const n0=seq(before).length,n1=seq(after).length;console.log('      פריטים: '+n0+' -> '+n1);
  if(f==='qr-eruvin-2.json'){const t=s.map(x=>tok(x.h).join(' '));let rep=0;
    for(let i=1;i<t.length;i++)if(t[i]==='רבי יהודה אומר'&&t[i-1]==='רבי יהודה אומר')rep++;
    say(!rep,f+': "רבי יהודה אומר" אינו פעמיים ברצף')}
}
/* מקרים קטנים: המשך, איחוד ד"ה וכותרת, נושא קצר */
const T=qrDedupe({pre:[],ms:[{num:1,dh:'אנשי חצר ואנשי מרפסת וכו\'',ns:[],subs:[
  {k:'dh',h:'ד. אַנְשֵׁי חָצֵר וְאַנְשֵׁי מִרְפֶּסֶת שֶׁשָּׁכְחוּ וְלֹא עֵרְבוּ',daf:'פג:',uid:1},
  {k:'nose',h:'מרפסת - מהי',daf:'פג:',uid:2,jw:1},
  {k:'dh',h:'חללי גירי וחרורי',daf:'פד.',uid:3},{k:'nose',h:'חללי',daf:'פד.',uid:4}]}]});
const S=T.ms[0].subs;
say(/^<span class="qrcont">המשך: <\/span>שֶׁשָּׁכְחוּ וְלֹא עֵרְבוּ<span class="qrjs"> - <\/span><span class="qrjn">מרפסת - מהי<\/span>$/.test(S[0].h),'המשך אחרי שם המשנה, ואיחוד ד"ה וכותרת בשורה אחת');
say(S.length===2&&S[1].k==='dh'&&tok(S[1].h).join(' ')==='חללי גירי וחרורי','נושא של מילה אחת המוכל בד"ה - נשאר הד"ה');
process.exit(fail?1:0);
