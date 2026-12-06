  /* =================== סכם: פורמט הביניים והשומר (26.10.2026) ===================
     המודל אינו רואה HTML ואינו מחזיר HTML. הקטע המסומן מומר לפורמט ביניים קריא,
     והתשובה מומרת ממנו בחזרה. אותו קובץ רץ בשלושה מקומות: בדף (העורך), בשרת
     (נקודת הקליטה, השומר שאחרי המודל) ובבדיקות (node), ולכן אין בו DOM.

     השורות:
       [דף:כה.]            ציון דף - נעול
       [משנה:ב] / [משנה]   פתיחת יחידת משנה (עם מספר / בלי) - נעול
       [גמרא]              חזרה לגמרא אחרי משנה - נעול
       [כותרת-נושא:...]    כותרת נושא / ד"ה משנה שהיא שורה משלה (כותרת-דה) - מקומה נעול, נוסחה פתוח
       [קבוע:N]            עיטור, פתיחת פרק, הדרן וכד' - נעול
       [מקור:25a.5]        הפניה לגמרא - נעול (סדר בלבד)
       [צד:...]            כותרת צד לשורה שאחריו; כמה ברצף = ערימת כותרות
       (תשובה) / (רווח) / (נושא) / (דה) / (רקע) / (נקודה)   סגנון הפסקה, בראש השורה
       (משנה)              שורת משנה: השורה האחרונה לפני [משנה] נכנסת לתיבת המשנה (6.11.2026)
       כל שורה אחרת = פסקה.
     בתוך שורה: {אם:..} אמוראים (במשנה: תנאי המשנה), {הס:..} הסבר, {פס:..} פסוק,
     {דה:..} ד"ה משנה, {נש:..} נושא משנה, {מש:..} משנה, {כב:..} כותרת בשורה, {אות:..} אות פותחת,
     {מפ:..} מפרשים, {ב:..} מודגש, {טאב} טאב לשמאל,
     [מס:..] מספר קטע במשנה (נעול), [תוס':N] עוגן תוספות (נעול).
     סימון בתשובת המודל בלבד: {+:..} תוספת תוכן, {!:..} תיקון תוכן. */
  var SKC=(function(){
    var C2T={am:'אם',hs:'הס',ps:'פס',dm:'דה',ns:'נש',mf:'מפ',b:'ב',tn:'מש',kt:'כב',ot:'אות'};
    var T2C={};Object.keys(C2T).forEach(function(k){T2C[C2T[k]]=k});
    /* mu (פרומפט 53, 17.11.2026): מעוין - פסקה קצרה ברצף פסקאות קצרות: בלי רווח לפניה, וסמליל מעוין במסילה */
    var P2T={'in':'תשובה',sp:'רווח',nose:'נושא',dh:'דה',hr:'רקע',nk:'נקודה',mi:'משנה',mu:'מעוין'};
    var T2P={};Object.keys(P2T).forEach(function(k){T2P[P2T[k]]=k});
    var ENT={amp:'&',lt:'<',gt:'>',quot:'"',apos:"'",nbsp:' '};
    function dec(s){return String(s).replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi,function(m,e){
      if(e[0]==='#')return String.fromCharCode(e[1]==='x'||e[1]==='X'?parseInt(e.slice(2),16):parseInt(e.slice(1),10));
      return ENT[e.toLowerCase()]!==undefined?ENT[e.toLowerCase()]:m})}
    function escT(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
    /* הטקסט הנקי של HTML (בלי תגיות) */
    function bare(h){return dec(String(h||'').replace(/<br\s*\/?>/gi,' ').replace(/<[^>]*>/g,''))}
    /* HTML של שורה -> שורת ביניים. תגית שאינה מוכרת נספרת ב-bad (הטקסט נשמר) */
    function h2i(h,bad){
      var out='',st=[],re=/<(\/?)([a-z0-9]+)([^>]*)>|([^<]+)/gi,m;
      /* צ'יפ עוגן התוס' (i2h עם keepMarks) חוזר להיות [תוס':N] */
      h=String(h||'').replace(/<i\b[^>]*class="tzc"[^>]*>[\s\S]*?<\/i>/gi,function(x){
        var n=/data-n="([^"]*)"/.exec(x);return n?''+dec(n[1])+'':''});
      while((m=re.exec(h))){
        if(m[4]!==undefined){out+=dec(m[4]).replace(/\t/g,'{טאב}').replace(/\n/g,' ');continue}
        var close=!!m[1],tag=m[2].toLowerCase(),at=m[3]||'';
        var cm=/class\s*=\s*"([^"]*)"/i.exec(at),cls=cm?cm[1].trim():'';
        if(tag==='br'){out+=' ';continue}
        if(close){var t=st.pop();if(t)out+=t;continue}
        if(tag==='i'&&cls==='mk'){st.push(']');out+='[מס:';continue}
        if(tag==='i'&&C2T[cls]){st.push('}');out+='{'+C2T[cls]+':';continue}
        if(tag==='b'&&!cls){st.push('}');out+='{ב:';continue}
        if(tag==='span'&&cls==='ltab'){st.push('');continue}
        if(tag==='ins'&&(cls==='skmadd'||cls==='skmfix')){st.push('}');out+=cls==='skmadd'?'{+:':'{!:';continue}
        if(bad)bad.push(tag+(cls?'.'+cls:''));
        st.push('')}
      return out.replace(/\{[^{}:]+:\}/g,'').replace(/([^]*)/g,function(x,n){return '[תוס\':'+n+']'})}
    /* שורת ביניים -> HTML. keepMarks: {+:} / {!:} נשמרים כ-<ins> (לתצוגת ההצעה); אחרת נפתחים */
    function i2h(s,keepMarks,bad){
      var out='',st=[],i=0;s=String(s||'');
      while(i<s.length){
        var c=s[i];
        if(c==='{'){
          if(s.substr(i,5)==='{טאב}'){out+='\t';i+=5;continue}
          if(s.substr(i,5)==='{ריק}'){i+=5;continue}
          var m=/^\{([^{}:\s]{1,4}):/.exec(s.slice(i,i+8));
          if(m){
            var t=m[1];i+=m[0].length;
            if(t==='+'||t==='!'){
              if(keepMarks){out+='<ins class="'+(t==='+'?'skmadd':'skmfix')+'">';st.push('</ins>')}else st.push('');continue}
            if(T2C[t]){out+='<i class="'+T2C[t]+'">';st.push('</i>');continue}
            if(bad)bad.push('{'+t+':');st.push('');continue}
        }
        if(c==='}'&&st.length){out+=st.pop();i++;continue}
        if(c==='['){
          var mk=/^\[מס:([^\]]{1,12})\]/.exec(s.slice(i,i+20));
          if(mk){out+='<i class="mk">'+escT(mk[1])+'</i>';i+=mk[0].length;continue}
          var tz=/^\[תוס':([^\]]{1,12})\]/.exec(s.slice(i,i+20));
          /* עוגן תוס': בתצוגת ההצעה (keepMarks) - צ'יפ אטומי שאינו נערך ונקרא חזרה ב-h2i,
             כדי שעריכה במקום לא תאבד אותו (פרומפט 20, 5.11.2026). בדף עצמו - אינו נכתב */
          if(tz){if(keepMarks)out+='<i class="tzc" contenteditable="false" data-n="'+escT(tz[1]).replace(/"/g,'&quot;')+'" title="עוגן תוס\' '+escT(tz[1])+' - נשמר אוטומטית">ת</i>';
            i+=tz[0].length;continue}
        }
        if(c==='}'){if(bad)bad.push('}');i++;continue}
        out+=escT(c);i++}
      while(st.length)out+=st.pop();
      return out}
    /* הטקסט הנקי של שורת ביניים (בלי סימנים ובלי עוגנים) */
    function plainI(s){return bare(i2h(s,false))}
    var LOCK_RE=/^\[(דף|משנה|גמרא|קבוע|מקור|כותרת-נושא|כותרת-דה)(?::(.*))?\]\s*$/;
    /* יחידות הדף -> פורמט ביניים. units: [{id,k,a,w,l,mbw,ref,daf,first,tos:[{n,t}]}] */
    function toInter(units,o){
      o=o||{};var L=[],bad=[],lastRef='',lastK='';
      units.forEach(function(u){
        if(u.first&&u.daf)L.push('[דף:'+u.daf+']');
        if(u.ref&&u.ref!==lastRef){L.push('[מקור:'+String(u.ref).replace(/^[^.]*\./,'')+']');lastRef=u.ref}
        if(u.k==='m'){L.push(u.mbw?'[משנה:'+bare(u.mbw).replace(/^\s*משנה\s*/,'').trim()+']':'[משנה]')}
        else if(u.k==='u'&&lastK==='m')L.push('[גמרא]');
        if(u.k==='u'||u.k==='m'){
          var w=u.k==='u'?u.a:u.w;
          String(w||'').split(/<br\s*\/?>/i).forEach(function(x){var t=h2i(x,bad).trim();if(t)L.push('[צד:'+t+']')});
          (u.l||[]).forEach(function(l){
            var sty=String(l[0]||'').split(' ').filter(function(c){return P2T[c]&&!(c==='mi'&&u.k==='m')})[0];   /* שורת משנה שכבר בתוך התיבה - בלי (משנה) */
            var t=h2i(l[1],bad).replace(/\s+/g,' ').trim();
            (u.tos||[]).forEach(function(z){if(!z.t)return;var p=t.indexOf(z.t);if(p<0||t.indexOf('[תוס\':'+z.n+']')>-1)return;
              var e=p+z.t.length;t=t.slice(0,e)+'[תוס\':'+z.n+']'+t.slice(e)});
            L.push((sty?'('+P2T[sty]+') ':'')+(t||'{ריק}'))})}
        else if(u.k==='nose'||u.k==='dh'){
          L.push('[כותרת-'+(u.k==='nose'?'נושא':'דה')+':'+h2i(u.a,bad).replace(/\s+/g,' ').trim()+']')}
        else L.push('[קבוע:'+u.id+']');
        lastK=(u.k==='u'||u.k==='m')?u.k:lastK});
      return {text:L.join('\n'),bad:bad}}
    /* פורמט ביניים -> אסימונים. כל אסימון: {t:'lock',kind,val} / {t:'title',v} / {t:'line',sty,v} */
    function parse(text){
      var out=[];
      String(text||'').replace(/\r/g,'').split('\n').forEach(function(raw){
        var s=raw.replace(/\s+$/,'').replace(/^\s+/,'');if(!s)return;
        var m=LOCK_RE.exec(s);
        if(m){out.push({t:'lock',kind:m[1],val:(m[2]||'').trim()});return}
        m=/^\[צד:(.*)\]$/.exec(s);
        if(m){out.push({t:'title',v:m[1].trim()});return}
        var sty='';
        m=/^\((תשובה|רווח|מעוין|נושא|דה|רקע|נקודה|משנה)\)\s*/.exec(s);
        if(m){sty=T2P[m[1]];s=s.slice(m[0].length)}
        else{m=/^\{נושא:(.*)\}$/.exec(s);if(m){sty='nose';s=m[1]}}
        out.push({t:'line',sty:sty,v:s})});
      return out}
    /* האלמנטים הנעולים בסדרם: [דף], [משנה], [גמרא], [קבוע], [מקור], מקום הכותרות, [מס], [תוס'] */
    function locks(toks){
      var a=[];
      toks.forEach(function(k){
        if(k.t==='lock')a.push(k.kind==='כותרת-נושא'||k.kind==='כותרת-דה'?k.kind:k.kind+':'+k.val);
        else if(k.t==='line'||k.t==='title'){var r=/\[(מס|תוס'):([^\]]*)\]/g,m;while((m=r.exec(k.v)))a.push(m[1]+':'+m[2])}});
      return a}
    /* פרומפט 38: locks בצורה קנונית - [מקור] שצמוד לכותרת נושא או ד"ה (בלי שורה ביניהם) נכתב תמיד אחריה.
       רק החלפה כזו מותרת: [מקור] שעבר מעל [דף], [משנה] או שורות תוכן - עדיין "הסדר השתנה" */
    function locksC(toks){
      var a=[],run=[];var flush=function(){var ch=true;while(ch){ch=false;
          for(var i=0;i+1<run.length;i++)if(/^מקור:/.test(run[i])&&/^כותרת/.test(run[i+1])){var t=run[i];run[i]=run[i+1];run[i+1]=t;ch=true}}
        a=a.concat(run);run=[]};
      toks.forEach(function(k){
        if(k.t==='lock'){run.push(k.kind==='כותרת-נושא'||k.kind==='כותרת-דה'?k.kind:k.kind+':'+k.val);return}
        flush();
        if(k.t==='line'||k.t==='title'){var r=/\[(מס|תוס'):([^\]]*)\]/g,m;while((m=r.exec(k.v)))a.push(m[1]+':'+m[2])}});
      flush();return a}
    /* הקטעים שבין האלמנטים הנעולים (מקור אינו מפריד): לכל קטע - יחידות ושורות */
    function segments(toks){
      var segs=[],cur=null;
      function open(){cur={units:[],lock:null};segs.push(cur)}
      open();
      toks.forEach(function(k){
        if(k.t==='lock'){if(k.kind==='מקור')return;cur.lock=k;open();return}
        if(k.t==='title'){var lu=cur.units[cur.units.length-1];
          if(lu&&!lu.lines.length)lu.titles.push(k.v); else cur.units.push({titles:[k.v],lines:[]});return}
        if(!cur.units.length)cur.units.push({titles:[],lines:[]});
        cur.units[cur.units.length-1].lines.push({sty:k.sty,v:k.v})});
      return segs}

    /* =========== כותרת צד קצרה בלבד, וללא כפילות אחרי כותרת (פרומפט 22, 8.11.2026) ===========
       הכרעת בעל הפרויקט: כותרת צד = עוגן (דובר, מפרש, מילת מהלך, מספור), עד שתי מילים; שלוש - רק
       דובר + מילת מהלך. כל מה שמעבר הוא נושא: שורת (נושא) מעל, ומתחתיה כותרת צד קצרה. ומה שכתוב
       בכותרת אינו חוזר בפתח השורה שאחריה. */
    var MOVE_W={'קשה':1,'קשיא':1,'אלא':1,'והא':1,'הא':1,'תש':1,'מיתיבי':1,'איתיביה':1,'גופא':1,'תר':1,'ואבא':1,'ומיירי':1,'והיינו':1,'היינו':1,'נפקמ':1,'דחה':1,'דחייה':1,'תיובתא':1,'ורמינהי':1,'רמינהי':1,'פשיטא':1,'קמל':1,'איבעיא':1,'תיקו':1,'וצריכי':1,'צריכא':1,'וצריכא':1,'ולכוע':1,'נחלקו':1,'ותיובתא':1,'אמר':1,'אומר':1,'אמרי':1,'סבר':1,'סברי':1};
    function twWords(p){return String(p||'').replace(NIK,'').replace(/^\s*-\s*/,'').replace(/^\s*(?:[יכלמ]?[א-ט]|[יכלמ])\.\s*/,'').replace(/\s*[:.]\s*$/,'').replace(/\s+/g,' ').trim().split(' ').filter(function(w){return w&&!/^[-:,.]+$/.test(w)})}
    function moveKey(w){return String(w).replace(NIK,'').replace(/["'״׳.:,]/g,'')}
    function isMoveW(w){var k=moveKey(w);return !!MOVE_W[k]||(k.length>3&&k[0]==='ו'&&!!MOVE_W[k.slice(1)])}
    var SPK_RE=/^(ר'|רבי|רב|רבא|אביי|שמואל|מר|ר"[א-ת]+|רבה|ריש|רבן|אמימר|בר|ת"ר|תנא|תנן|דתניא|אמר)/;
    function isSpkW(w){var k=String(w).replace(NIK,'');return SPK_RE.test(k)||/^[א-ת]"[א-ת]/.test(k)||/^ר[א-ת]{1,2}'?$/.test(k)}
    /* כותרת צד ארוכה: 'long' (מעל שלוש), 'three' (שלוש שאינן דובר + מהלך), או '' */
    function titleLen(p){var w=twWords(p),n=w.length;
      if(n<=2)return '';
      if(n>3)return 'long';
      var mv=w.some(isMoveW);return mv?'':'three'}
    /* השלמת 8.11.2026: תואר (רב, רבי, ר', רבן, מר, ריש) אינו נפרד מן השם שאחריו, וגם לא "בר/בן" ושם האב.
       בלי זה "רב יוסף לא הלך" נחתך לכותרת צד "רב:" ולכותרת נושא "יוסף לא הלך". מחזיר את מקום המילה האחרונה שנלקחה */
    var TITLE_W={"ר'":1,'רבי':1,'רב':1,'רבן':1,'מר':1,'ריש':1};
    /* תואר עם תחילית (ור', דרב, לרבי). לא "ריש"/"מר": "דריש", "ומר" הן מילים רגילות */
    var PFX_TITLE={"ר'":1,'רבי':1,'רב':1,'רבן':1};
    function takeName(w,i,a){
      var k=String(w[i]).replace(NIK,'').replace(/[:,]$/,'');
      /* תואר עם תחילית (ור', ורב, דרבי): גם הוא אינו נפרד מן השם */
      if(!TITLE_W[k]&&/^[ודכלמש]/.test(k)&&PFX_TITLE[k.slice(1)])k=k.slice(1);
      if(!TITLE_W[k]||/[:,]$/.test(w[i])||i+1>=w.length)return i;
      /* "רבי" ו"רב" עומדים גם לבדם (רבי, רב): לא לוקחים אחריהם פועל, מילת קשר או שם אחר (ושמואל, דרבנן) */
      var nk=String(w[i+1]).replace(NIK,'').replace(/[:,.!?]+$/,'');
      if((k==='רבי'||k==='רב')&&((/^[וד]/.test(nk)&&!NAME_W[nk])||NOT_NAME[nk]||(TRANS_W&&TRANS_W[nk])||(REL_W&&REL_W[nk])))return i;
      /* "מר בר רב אשי": התואר הוא השם, ו"בר" מתחיל את שם האב */
      if(/^(בר|בן|ב"ר)$/.test(nk)){
        if(i+2<w.length){a.push(w[++i]);a.push(w[++i]);if(TITLE_W[String(w[i]).replace(NIK,'')]&&i+1<w.length)a.push(w[++i])}
        return i}
      a.push(w[++i]);
      while(i+2<w.length&&/^(בר|בן|ב"ר)$/.test(String(w[i+1]).replace(NIK,''))&&!/[:,]$/.test(w[i])){a.push(w[++i]);a.push(w[++i])}
      return i}
    /* עוגן קצר מתוך כותרת ארוכה: [מספור] + עד שתי המילים הראשונות אם הן דובר/מהלך. מחזיר {anchor,rest} */
    function splitTitle(p){var num=(/^\s*([א-י]\.)\s*/.exec(p)||[])[1]||'';
      var w=twWords(p),a=[];
      for(var i=0;i<w.length&&a.length<2;i++){
        var x=w[i];
        if(i===0&&(isMoveW(x)||isSpkW(x))){a.push(x);i=takeName(w,i,a);continue}
        if(i>0&&(isMoveW(x)||isSpkW(x)||/^[א-ת]"[א-ת]$/.test(x.replace(NIK,'').replace(/:$/,'')))){a.push(x);i=takeName(w,i,a)}else break}
      if(!a.length)return {anchor:num,rest:w.join(' ')};
      var anchor=(num?num+' ':'')+a.join(' ').replace(/:$/,'')+(/:$/.test(String(p).trim())||a.length&&isSpkW(a[0])&&!/אמר$/.test(a.join(' '))?':':'');
      return {anchor:anchor.replace(/\s+/g,' ').trim().replace(/,(:?)$/,'$1'),rest:w.slice(a.length).join(' ')}}
    /* ===== כותרת צד מול כותרת נושא (הכרעת בעל הפרויקט, 8.11.2026, אחרי סקירת בכורות) =====
       שני עולמות: כותרת צד היא עוגן (בעל השמועה, דובר, מילת מהלך); כותרת נושא היא כותרת שעומדת
       בראש כמה שורות. שם של אמורא אינו כותרת נושא לעולם: מקצרים את כותרת הצד עד בעל השמועה
       ("תרגמה שמואל אליבא דרב" -> "שמואל אליבא דרב"; "והך דתני ר' אבהו" -> "והך דר' אבהו";
       "תני תנא לפני ר"י" -> "תני לפני ר"י"; "תרגמה רהב"ס בדרבא בריגלא" -> "רהב"ס"). תוכן שנכתב
       ככותרת צד ושם בסופו ("ומפצי ביומי תשרי- כשמואל") חוזר לשורה. כותרת נושא מוצעת רק כשאין בה
       שם ושמועה, ויש תחתיה לפחות שלוש שורות עד הכותרת הבאה. */
    var NOT_NAME={};'בשם דריש הורה גזר שונה מתני חזר דייק לא אומר היא הוא אמר סבר בעי קאמר'.split(' ').forEach(function(x){NOT_NAME[x]=1});
    var EPITHET={};'הקטן הגדול הזקן הבבלי איש הכהן החסיד בגדתאה בנו בריה אחוה'.split(' ').forEach(function(x){EPITHET[x]=1});
    var NAME_W={};('שמואל רבא אביי רבה רבינא אמימר עולא זעירי חזקיה לוי רבנן חכמים שמעיה הלל שמאי זומא עזאי אחאי '+
      'יוסי יהודה מאיר שמעון אליעזר יהושע עקיבא טרפון ישמעאל יוחנן אלעזר חנינא יצחק נחמן ששת יוסף הונא חסדא פפא זירא אשי '+
      'כהנא ירמיה אבהו אמי אסי ספרא דימי אבין יונתן נתן גמליאל חייא אושעיא ינאי שמלאי אידי מני אחא אבא הושעיא פנחס ב"ש ב"ה').split(' ').forEach(function(x){NAME_W[x]=1});
    var TRANS_W={};('תני תאני תנא תנן תניא תרגמה תרגמא תרגמי נהג משמיה משום אליבא מתקיף איתיביה אמר אמרי אמרו קרי אישתמיטתיה '+
      'בעי בעא דבעי סבר סברי סברה קתני דקתני דתנן שאל שאלו א"ל וא"ל א"ר וא"ר דא"ר ה"ק וה"ק').split(' ').forEach(function(x){TRANS_W[x]=1});
    var REL_W={'לפני':1,'לפניו':1,'אליבא':1,'משום':1,'משמיה':1,'בשם':1,'על':1,'והך':1,'הך':1,'הא':1,'תני':1,'אמר':1};
    function bareW(w){return String(w).replace(NIK,'').replace(/[:,.!?;]+$/,'').replace(/''/g,'"').replace(/״/g,'"').replace(/׳/g,"'")}
    /* האם המילה היא שם חכם (כולל תחילית ד/ו/כ/ל/מ/ש): תואר, שם ידוע או ראשי תיבות של חכם (ר"ט, רהב"ס, אר"א) */
    function isNameW(w){var k=bareW(w);
      for(var cut=0;cut<=2;cut++){var x=k.slice(cut);if(cut&&!/^[דוכלמש]/.test(k.slice(cut-1)))break;
        if((cut?PFX_TITLE[x]:TITLE_W[x])||NAME_W[x]||/^(ר|אר|רש|ראב|רהב|ריב|רי)[א-ת]*"[א-ת]+$/.test(x)||/^ר'$/.test(x))return true;
        if(cut<2&&!/^[דוכלמש]/.test(x))break}
      return false}
    function isTransW(w){var k=bareW(w);return !!TRANS_W[k]||(k.length>3&&/^[וד]/.test(k)&&!!TRANS_W[k.slice(1)])||/^דתני(א)?$/.test(k)||/^וכך$|^כך$/.test(k)}
    /* כותרת שיש בה שם חכם או לשון שמועה */
    function speakerTitle(p){return twWords(p).some(function(w){return isNameW(w)||isTransW(w)})}
    /* קיצור כותרת צד של שמועה עד בעל השמועה. מחזיר {text} או {unside:1} או null (להכרעה) */
    function shortSide(p){
      var raw=String(p||'').replace(NIK,'').replace(/\s+/g,' ').trim(),num=(/^\s*([א-י]\.)\s*/.exec(raw)||[])[1]||'';
      var w=twWords(raw);if(!w.length)return null;
      /* תוכן ואחריו מקף ושם ("ומפצי ביומי תשרי- כשמואל"): התוכן חוזר לשורה */
      var dm=/^(.*\S)\s*-\s*(\S+(?:\s+\S+)?)\s*:?$/.exec(raw.replace(/^\s*[א-י]\.\s*/,''));
      if(dm&&!isNameW(w[0])&&!isTransW(w[0])&&twWords(dm[2]).every(isNameW))return {unside:1};
      var i=0;
      while(i<w.length&&/^(ו?כך|והכי|נהג|תרגמה|תרגמא|תרגמי)$/.test(bareW(w[i])))i++;
      if(i>=w.length)return null;
      var a=[];
      for(;i<w.length;i++){var x=w[i],k=bareW(x);
        if(/^(תני|תאני)$/.test(k)&&w[i+1]&&bareW(w[i+1])==='תנא'){a.push('תני');i++;continue}
        /* "והך דתני X" בלבד (בפתח): לא "רבי וראבר"ש דתניא, רבי" */
        if(/^(ו?)דתני(א)?$/.test(k)&&w[i+1]&&isNameW(w[i+1])&&a.every(function(y){return /^ו?הך$/.test(bareW(y))})){
          var nx=String(w[i+1]);a.push((k[0]==='ו'?'וד':'ד')+nx);i++;
          if(TITLE_W[bareW(nx)]&&w[i+1]){a.push(w[++i])}continue}
        if(isNameW(x)){
          /* שם שני צמוד בלי ו/ד/ל/מ/אר ובלי מילת קשר לפניו ("ור"א ר"א היא") - נשוא, לא המשך השרשרת */
          var pv=a.length?bareW(a[a.length-1]):'';
          if(a.some(isNameW)&&!REL_W[pv]&&!/^(ו|ד|ל|מ|ב|אר)/.test(k)){break}
          a.push(x);var ii=takeName(w,i,a);i=ii;continue}
        if(REL_W[k]&&a.length<4){a.push(x);continue}
        if(/^(ד|מ)/.test(k)&&isNameW(k.slice(1))&&!/^(ריש|מר)$/.test(k.slice(1))){a.push(x);continue}
        break}
      /* תואר נלווה לשם ("שמואל הקטן", "רב יוסף איש הוצל"): אין לחתוך - להכרעה */
      if(i<w.length&&EPITHET[bareW(w[i])])return null;
      /* מילות קישור בסוף ("לפני", "בשם") בלי שם אחריהן: המקור שאחריהן אינו מוכר כשם - להכרעה */
      if(a.length&&/^(בשם|משום|משמיה|אליבא|לפני|לפניו)$/.test(bareW(a[a.length-1]))&&i<w.length)return null;
      /* המשך השרשרת אחרי החיתוך ("מבר קפרא", "מר"ח"): בעל השמועה הוא שם, לא חותכים - להכרעה */
      if(w.slice(i).some(function(x){return /^מ(בי|בר|בן|ר'|רב|רבי|ר"|רש|רי)/.test(bareW(x))}))return null;
      while(a.length&&REL_W[bareW(a[a.length-1])]&&!isNameW(a[a.length-1]))a.pop();
      if(!a.length||!a.some(isNameW))return null;
      if(i<w.length&&!w.slice(i).every(function(x){return isNameW(x)||REL_W[bareW(x)]})){
        /* אחרי בעל השמועה בא תוכן: נשאר רק בעל השמועה (כמו "רהב"ס"), ובתנאי שהתחלנו בשם,
           ושבהמשך אין עוד שם, ראשי תיבות או סוגריים - אחרת אולי חותכים את שרשרת המסירה */
        if(w.slice(i).some(function(x){return isNameW(x)||/["'\[\]()]/.test(bareW(x))||/^(בר|בן)$/.test(bareW(x))}))return null;
        if(!isNameW(w[0])&&!/^(ו?כך|נהג|תרגמה|תרגמא|תרגמי|תני|תאני|ו?דתני|ו?הך)$/.test(bareW(w[0])))return null}
      if(a.length>4)return null;
      var t=a.join(' ').replace(/(^|\s)(ו?ד?)רבי(?=\s)/g,"$1$2ר'").replace(/[:,]+$/,'');
      t=/[?!]$/.test(t)?t:t+':';
      if(bareW(t)===bareW(raw)||twWords(t).length>=w.length)return null;
      return {text:(num?num+' ':'')+t}}
    /* כמה שורות גוף מתחת לשורה i עד הכותרת הבאה (נושא, ד"ה, משנה, גמרא, דף) */
    function linesUnder(T,i){var n=0;
      for(var k=i+1;k<T.length;k++){var s=T[k].trim();if(!s)continue;
        if(/^\((נושא|דה)\)|^\[(כותרת-|משנה|גמרא|דף|קבוע|מקור)/.test(s))break;
        if(/^\[צד:/.test(s))continue;n++}
      return n}
    /* חפיפה בין כותרת לפתח השורה שאחריה: כמה מילים מתחילת הכותרת (או חלקה) חוזרות בראש השורה.
       מחזיר מספר מילים חוזרות בראש השורה (0 = אין). כפילות: 2 ומעלה, או הכותרת כולה (גם מילה אחת) */
    function overlapN(titleP,lineV){
      var tw=twWords(titleP).map(function(w){return nbaseQ(w)}).filter(Boolean);
      var lw=twWords(plainI(lineV)).map(function(w){return nbaseQ(w)}).filter(Boolean).slice(0,tw.length+3);
      if(!tw.length||!lw.length)return 0;
      var best=0;
      for(var i=0;i<tw.length;i++){var k=0;while(i+k<tw.length&&k<lw.length&&tw[i+k]===lw[k])k++;if(k>best)best=k}
      return (best>=2||(best>=1&&best===tw.length))?best:0}
    function nbaseQ(w){return qnorm(String(w)).replace(/\s/g,'')}
    /* הסרת n מילים מראש שורת ביניים (בלי לשבור סימון), כולל "אמר/אומר" אחרי שם הדובר */
    function stripWords(v,n,dropSay){
      var o='',i=0,left=n,seenWord=false,inW=false;v=String(v);
      /* דילוג על מספור בפתח */
      var m=/^([א-י]\.\s*)/.exec(v);if(m){o=m[1];i=m[1].length}
      while(i<v.length&&left>0){
        var c=v[i];
        if(c==='{'){var mm=/^\{[^{}:\s]{1,4}:/.exec(v.slice(i,i+8));if(mm){o+=mm[0];i+=mm[0].length;continue}}
        if(c==='}'){o+=c;i++;continue}
        if(/\s/.test(c)){i++;if(inW){inW=false;left--}continue}
        inW=true;i++}
      if(inW)left--;
      var rest=v.slice(i);
      if(dropSay){rest=rest.replace(/^((?:\}|\s)*)(אמר|אומר)(?=[\s}:]|$)/,function(x,a){return a.replace(/\s/g,'')})}
      var r=(o+rest.replace(/^[\s:,\-]+/,'')).replace(/\{[^{}:]+:\}/g,'').replace(/^\s+/,'').replace(/^((?:\}\s*)*)[-:,]+\s*/,'$1');
      return r}
    /* תיקון אוטומטי של כותרות צד ארוכות וכפילויות ברורות. מחזיר {text,notes,changed} */
    function autofixTitles(text){
      var T=String(text||'').replace(/\r/g,'').split('\n'),out=[],notes=[],ch=0,items=[];
      var P=parse(text);
      /* עוברים על השורות בסדר, ומזהים כותרות צד לפי התחביר */
      for(var i=0;i<T.length;i++){
        var raw=T[i],s=raw.trim(),m=/^\[צד:(.*)\]$/.exec(s);
        if(m){var p=plainI(m[1]).replace(/\s+/g,' ').trim();
          /* פרומפט 28: כותרת צד של מקף תירוץ ([צד:-], [צד:- היינו]) - של בעל הפרויקט, לעולם לא נוגעים בה */
          if(isDashTitle(m[1])){out.push(raw);continue}
          if(titleLen(p)==='long'){
            /* עוגן קצר + נושא. אם כבר בא מיד לפני שורת (נושא) - לא מוסיפים עוד אחת */
            var sp=splitTitle(p);
            var restW=twWords(sp.rest).filter(function(w){return w.replace(/[^א-ת]/g,'').length>=2});
            /* (8.11.2026) שם ושמועה אינם נושא, וכותרת נושא רק מעל שלוש שורות לפחות */
            /* נושא אמיתי: בלי שם, בלי לשון שמועה, בלי ראשי תיבות (ת"ל, וה"ק, ב"ש - לשון הסוגיה ולא נושא),
               ובלי עוגן שנגמר בתואר או באמירה (א"ר, ר', אמר: מה שאחריו הוא שם) */
            var ancW=twWords(sp.anchor),ancLast=ancW.length?bareW(ancW[ancW.length-1]):'';
            var notTopic=speakerTitle(sp.rest)||/"/.test(bareW(sp.rest).replace(/''/g,'"'))||/^(בן|בר)\s/.test(sp.rest)||
              !!TITLE_W[ancLast]||!!TITLE_W[ancLast.slice(1)]||/^(ו?ד?א"ר|ו?אמר|ו?ד?אמר)$/.test(ancLast);
            if(notTopic||restW.length<3||linesUnder(T,i)<3){
              var ss=speakerTitle(p)?shortSide(p):null;
              if(ss&&ss.text){out.push('[צד:'+ss.text+']');items.push({kind:'long',title:p,heading:'',side:ss.text});
                notes.push('כותרת צד של שמועה קוצרה עד בעל השמועה: '+p.slice(0,40));ch++;continue}
              if(ss&&ss.unside){items.push({kind:'long',title:p,heading:'',side:'',unside:1});
                notes.push('כותרת צד שהיא תוכן - מוצע להחזירה לשורה: '+p.slice(0,40));out.push(raw);continue}
              notes.push('כותרת צד ארוכה - דורשת עריכה ידנית: '+p.slice(0,40));
              items.push({kind:'long',manual:1,title:p,why:speakerTitle(p)?'name':(restW.length<3?'short':'few')});out.push(raw);continue}
            if(restW.length<3){notes.push('כותרת צד ארוכה - דורשת עריכה ידנית: '+p.slice(0,40));items.push({kind:'long',manual:1,title:p});out.push(raw);continue}
            if(sp.rest){
              var prev=out.length?out[out.length-1]:'';
              /* (8.11.2026, אחרי סקירת בכורות) כותרת נושא אינה נוצרת בקוד: הקוד אינו יודע אם היא באמת עומדת
                 בראש כמה שורות. מסומן להכרעה, עם החלוקה האפשרית כרמז בלבד */
              if(!/^\((נושא)\)/.test(prev)&&!/^\[כותרת-נושא:/.test(prev)){
                /* פותחת בשם (רבא: ...): הפעולה המוכנה היא קיצור עד בעל השמועה, כמו בתיקוני בכורות */
                var ss2=speakerTitle(p)?shortSide(p):null;
                if(ss2&&ss2.text){out.push('[צד:'+ss2.text+']');items.push({kind:'long',title:p,heading:'',side:ss2.text,maybe:sp.rest.replace(/:$/,'')});
                  notes.push('כותרת צד של שמועה קוצרה עד בעל השמועה: '+p.slice(0,40));ch++;continue}
                notes.push('ייתכן שזו כותרת נושא - להכרעה: '+p.slice(0,40));
                items.push({kind:'long',manual:1,why:'topic',title:p,heading:sp.rest.replace(/:$/,''),side:sp.anchor});out.push(raw);continue}
              notes.push('כותרת ארוכה הוחלפה בעוגן; הנושא כבר קיים: '+sp.rest.slice(0,30));
              if(sp.anchor&&sp.anchor!==''&&twWords(sp.anchor).length)out.push('[צד:'+sp.anchor+']');
              items.push({kind:'long',title:p,heading:sp.rest.replace(/:$/,''),side:sp.anchor});
              notes.push('כותרת צד ארוכה פוצלה: '+p.slice(0,40));ch++;continue}}
        }
        out.push(raw)}
      /* כפילות: כותרת (צד / נושא) והשורה הבאה */
      for(var j=0;j<out.length-1;j++){
        var a=out[j].trim(),tm=/^\[צד:(.*)\]$/.exec(a),tn=/^\((נושא)\)\s*(.*)$/.exec(a),tl=/^\[כותרת-(?:נושא|דה):(.*)\]$/.exec(a);
        var tp=tm?tm[1]:tn?tn[2]:tl?tl[1]:null;if(tp===null)continue;
        /* השורה הבאה: דילוג על כותרות צד נוספות רק כשזו כותרת צד */
        var k=j+1;while(k<out.length&&/^\[צד:/.test(out[k].trim()))k++;
        if(k>=out.length)continue;
        var nl=out[k].trim();if(/^\[(?:דף|משנה|גמרא|קבוע|מקור|כותרת-נושא|כותרת-דה)/.test(nl))continue;
        var sty=/^\((תשובה|רווח|מעוין|נושא|דה|רקע|נקודה|משנה)\)\s*/.exec(nl),body=sty?nl.slice(sty[0].length):nl;
        if(tn&&sty&&sty[1]==='נושא')continue;
        var n=overlapN(tp,body);if(!n)continue;
        var tw=twWords(plainI(tp));
        /* תיקון רק כשהחפיפה פותחת את השורה והשארית אינה ריקה (ברור) */
        var firstOverlap=n===tw.length||n>=2;
        var fixed=stripWords(body,n,tw.length<=2);
        var fp=plainI(fixed).trim(),fw=twWords(fp).length;
        /* ברור: החפיפה פותחת את השורה, ומיד אחריה מפריד (מקף / נקודתיים / פסיק) או שהכותרת כולה חזרה */
        var pb=plainI(body),pw=pb.split(/(\s+)/),cnt=0,endAt=0;
        for(var q=0;q<pw.length&&cnt<n;q++){endAt+=pw[q].length;if(pw[q]&&!/^\s+$/.test(pw[q]))cnt++}
        var sepOk=/^\s*[-:,.]/.test(pb.slice(endAt))||n===tw.length&&/^\s*(אמר|אומר)?\s*[א-ת{]/.test(pb.slice(endAt));
        if(firstOverlap&&!sepOk){items.push({kind:'dup',manual:1,title:plainI(tp),line:pb});continue}
        if(firstOverlap&&fw>=4&&!/^[\[(•]/.test(fp)&&fixed!==body){
          items.push({kind:'dup',title:plainI(tp),line:plainI(body),fixed:plainI(fixed)});
          out[k]=(sty?sty[0]:'')+fixed;notes.push('כפילות אחרי כותרת הוסרה: '+tw.join(' ').slice(0,30));ch++}}
      return {text:out.join('\n'),notes:notes,changed:ch,items:items}}
    /* שגיאות/אזהרות של כותרות צד וכפילות, על נוסח. orig: הנוסח המקורי (כותרות שלא השתנו - אזהרה, לא שגיאה) */
    function titleIssues(newText,origText){
      var E=[],W=[],origT={};
      if(origText!=null)parse(origText).forEach(function(k){if(k.t==='title')origT[pnorm(plainI(k.v))]=1});
      var P=parse(newText);
      P.forEach(function(k,i){
        if(k.t==='title'){var p=plainI(k.v).replace(/\s+/g,' ').trim(),L=titleLen(p);
          if(L==='long'){(origT[pnorm(p)]?W:E).push('כותרת צד ארוכה (מעל שלוש מילים) - נושא לכותרת נושא: '+p.slice(0,40))}
          /* 9.11.2026 (בעל הפרויקט): כותרת צד - עד שתי מילים, בלי יוצא מן הכלל. שלוש - לקצר: שם בראשי תיבות
             (רב אחא בר יעקב - רב אחא, או רא"ב"י), להשמיט "אמר" / "ותירץ", או להעביר את המילה השלישית לשורה */
          else if(twWords(p).length===3)(origT[pnorm(p)]?W:E).push('כותרת צד של שלוש מילים - עד שתיים בלבד; לקצר (ראשי תיבות לשם, בלי "אמר", או המילה השלישית לשורה): '+p.slice(0,40))}
        if(k.t==='title'||(k.t==='line'&&k.sty==='nose')||(k.t==='lock'&&(k.kind==='כותרת-נושא'||k.kind==='כותרת-דה'))){
          var tp=k.t==='lock'?k.val:k.v,j=i+1;
          if(k.t==='title')while(j<P.length&&P[j].t==='title')j++;
          var nx=P[j];if(!nx||nx.t!=='line'||(k.t==='line'&&nx.sty==='nose'))return;
          if(overlapN(plainI(tp),nx.v))E.push('כפילות בין כותרת לשורה שאחריה: '+plainI(tp).slice(0,30)+' | '+plainI(nx.v).slice(0,30))}});
      return {errs:E,warns:W}}
    var META=/(הטקסט|הקטע|הסוגיה)\s+(עוסק|עוסקת|דן|דנה|מתאר|מתארת)|לסיכום|בקטע זה|בסוגיה זו/;
    /* שורה מודפסת אחת, בתווים (עם רווחים, בלי ניקוד ובלי סימני הביניים). נגזר ממנוע התצוגה
       וההדפסה ולא נוחש: הטור הוא 20.75em של frank.ttf (בדפדפן; 60 מ"מ בהדפסה, כיול מול וורד
       בפרנקריהל 9 - build_site.py, --measure), והרוחב הממוצע של תו בגוף בכורות בגופן הזה הוא
       0.362em (149,565 תווים נמדדו מטבלת הרוחבים של הגופן, 26.10.2026). 20.75/0.362 = 57.
       אותו קבוע משמש את ההנחיה (כלל 17) ואת השומר. */
    var LINE=57;
    /* שורה מודפסת בהדפסה המוגדלת (a4-large, פרומפט 53, 17.11.2026), באותו חישוב: באותו טור (77.5 מ"מ) גוף
       הטקסט גדול יותר - הטור הוא 19.103em במקום 20.75em (tools/print/profiles/a4-large.json, fsFromMeasure),
       ו-19.103/0.362 = 52.8, כלומר 52 תווים שלמים. גבול האיחוד בכללים 21-25 ואזהרת השומר על שורה שאוחדה. */
    var LINE_BIG=52;
    /* פסקה קצרה לסימן המעוין (כלל 24): עד שורה וחצי מודפסת */
    var MU_MAX=Math.floor(LINE*1.5);
    var NIK=/[֑-ׇ]/g;
    var HV={'א':1,'ב':2,'ג':3,'ד':4,'ה':5,'ו':6,'ז':7,'ח':8,'ט':9,'י':10};
    /* פתיחת פריט נוסף שבמקומה בא מספר (כלל 18ב) */
    var ALT=/^(ו?אב"א|ו?איבעית אימא|ו?א"נ|ו?אי נמי)(?=[\s:,]|$)/;
    /* כל {T:...} בשורה, עם קינון: [{a,b,v}] */
    function spans(s,tag){
      var out=[],open='{'+tag+':',i=s.indexOf(open);
      while(i>-1){var d=0,j=i;
        for(;j<s.length;j++){if(s[j]==='{')d++;else if(s[j]==='}'){d--;if(!d)break}}
        out.push({a:i,b:j+1,v:s.slice(i+open.length,j)});i=s.indexOf(open,j+1)}
      return out}
    function cutSp(s,sp){var o='',at=0;sp.forEach(function(x){o+=s.slice(at,x.a);at=x.b});return o+s.slice(at)}
    function lineLen(v){return plainI(v).replace(NIK,'').replace(/\s+/g,' ').trim().length}
    /* שורות וכותרות צד, עם הטקסט הנקי */
    function rows(text){return parse(text).filter(function(k){return k.t==='line'||k.t==='title'}).map(function(k){
      return {k:k.t,v:k.v,p:plainI(k.v).replace(/\s+/g,' ').trim()}})}
    function numOf(p){var m=/^([א-י])\.(?:\s|$)/.exec(p);return m?HV[m[1]]:0}
    function afterNum(p){return p.replace(/^[א-י]\.\s*/,'')}
    /* המספרים שבפתח שורה ובכותרות צד, לפי הסדר */
    /* גם פריטים ממוספרים בתוך שורה אחת ("א. ... ב. ...") - כלל בעל הפרויקט: לא להרבות בשורות (6.11.2026) */
    function numsIn(p){var a=[],n=numOf(p);if(!n)return a;a.push(n);
      var r=/\s([א-י])\.\s/g,m;while((m=r.exec(p))){if(HV[m[1]]===a[a.length-1]+1)a.push(HV[m[1]])}return a}
    function nums(text){var a=[];rows(text).forEach(function(r){a=a.concat(numsIn(r.p))});return a}
    /* מספור שלם ורציף. start: הרשימה התחילה לפני הקטע (המספר הבא שמותר לפתוח בו);
       next: המספר שבא מיד אחרי הקטע (רשימה שנמשכת אחריו אינה "פריט אחד") */
    function numbering(text,start,next){
      var bad=0,R=[];
      nums(text).forEach(function(n){
        if(n===1||(!R.length&&start&&n===start)){R.push([n]);return}
        var c=R[R.length-1];if(c&&n===c[c.length-1]+1){c.push(n);return}
        bad++;R.push([n])});
      R.forEach(function(r,i){if(r.length>1)return;
        if(i===0&&start&&r[0]===start&&r[0]>1)return;          /* ממשיך רשימה שלפני הקטע */
        if(i===R.length-1&&next===r[r.length-1]+1)return;       /* נמשך אחרי הקטע */
        bad++});
      return bad}
    function lastNum(text){var a=nums(text||'');return a.length?a[a.length-1]:0}
    /* שם (מתוך {אם:}) או מילה: בלי ניקוד, בלי סימני פיסוק, ובלי אותיות השימוש שבראשה */
    function nbase(w){w=String(w).replace(NIK,'').replace(/[:,.;!?()[\]]/g,'').trim();
      var k=0;while(k<2&&/^[ודלבהמשכ]/.test(w)&&w.length>3){w=w.slice(1);k++}return w}
    /* מילות מסגרת שסומנו בטעות בסגנון אמורא (אבל, דוקא, נחלקו...) אינן שם: הסרת הסגנון מהן היא תיקון ולא אובדן (פרומפט עבודה גרסה 2) */
    var NOTNAME={'אבל':1,'דוקא':1,'נחלקו':1,'חלקו':1,'אי':1,'או':1,'אלא':1,'והך':1,'דהך':1};
    function nameOk(b){return !NOTNAME[b]&&(b.length>=3||/["']/.test(b))}
    /* כמה פעמים כל שם מופיע כטקסט רגיל (מחוץ ל-{אם:}) בשורות */
    function plainNames(text){var c={};
      rows(text).filter(function(r){return r.k==='line'}).forEach(function(r){
        plainI(cutSp(r.v,spans(r.v,'אם'))).split(/[\s\-]+/).forEach(function(w){var b=nbase(w);if(b)c[b]=(c[b]||0)+1})});
      return c}
    function pnorm(s){s=String(s);if(s.normalize)s=s.normalize('NFC');
      return s.replace(/['׳]/g,'').replace(/\s+/g,' ').trim().replace(/^[\s,.:;!?\-]+|[\s,.:;!?\-]+$/g,'')}
    /* תוכני {הס:} בקטע: ריבוי (מילה שחוזרת נספרת פעמיים) */
    function hsBag(text){var b={};rows(text).forEach(function(r){spans(r.v,'הס').forEach(function(x){var k=pnorm(plainI(x.v));b[k]=(b[k]||0)+1})});return b}
    /* {הס:} שנוספו בפלט (אינם במקור): [{line, v}] */
    function newHs(origText,newText){var bag=hsBag(origText),out=[];
      rows(newText).forEach(function(r,ri){spans(r.v,'הס').forEach(function(x){var k=pnorm(plainI(x.v));
        if(bag[k]){bag[k]--;return}out.push({ri:ri,a:x.a,b:x.b,v:k})})});
      return out}
    /* מקום הדובר: t - המילים שבכותרות הצד, l - השם {אם:} שפותח שורה */
    function spkPos(text){var t={},l={};
      rows(text).forEach(function(r){
        if(r.k==='title'){afterNum(r.p).split(/[\s,]+/).forEach(function(w){var b=nbase(w);if(b)t[b]=1});return}
        var s=r.v.replace(/^[א-י]\.\s*/,'');if(s.indexOf('{אם:')!==0)return;
        var x=spans(s,'אם')[0];if(x){var b=nbase(plainI(x.v));if(nameOk(b))l[b]=1}});
      return {t:t,l:l}}
    function amNames(text){var o={};rows(text).forEach(function(r){spans(r.v,'אם').forEach(function(x){var b=nbase(plainI(x.v));if(nameOk(b))o[b]=1})});
      rows(text).forEach(function(r){if(r.k==='title')afterNum(r.p).split(/[\s,]+/).forEach(function(w){var b=nbase(w);if(/"/.test(b))o[b]=1})});
      return o}
    /* דוברים שעברו מכותרת צד לשורה, או להפך, בין נוסח a לנוסח b */
    function movedNames(a,b){var A=spkPos(a),B=spkPos(b),N=amNames(a),M=amNames(b);Object.keys(M).forEach(function(k){N[k]=1});
      return Object.keys(N).filter(function(n){return A.t[n]&&B.l[n]&&!A.l[n]||A.l[n]&&B.t[n]&&!B.l[n]})}
    /* סוגי התיקון שבין שני נוסחים - ליומן הלמידה: מספור / דובר / הסבר */
    /* ---- פרומפט 26 (8.11.2026): לשון הקודש ולא ארמית, ומובנות לפני הידוק ----
       aramNew: מילה ארמית מן הרשימה שמספר מופעיה בהצעה גדול ממספרם במקור (נוספה, או שהחליפה מילה עברית).
       נספר על הטקסט הנקי, בלי פסוקים ({פס:}) ובלי לשון גמרא מובאת ({כב:}). מונחי הסוגיה הקבועים אינם ברשימה. */
    var ARAM='איכא ליכא הוי הואי נמי הכי היכי מיהו דהא תרי תרתי קמא שקיל שקלה שקלי שדי שדיא שדו אמאי מאי היכא לאו אית ליה ביה בהו להו להון דידיה נפשיה איהו איהי הוה הות קאמר קתני טייעא גמלא מסא בריש תנורא זימנא זימני השתא מיבעיא איפכא כוותיה כוותייהו תלינן חדא לאיתויי אתי אתא אזל אזיל הכא התם אמינא ניהו מיניה מינה גביה בהדי כוליה טובא פורתא מנלן ומפרשא אתריה אתרא אפילו'.split(' ').filter(function(w){return w!=='אפילו'});
    var ARAM_S={};ARAM.forEach(function(w){ARAM_S[w]=1});
    function aramWords(text){var c={};
      rows(text).forEach(function(r){var v=cutSp(cutSp(r.v,spans(r.v,'כב')),[]);v=cutSp(v,spans(v,'פס'));
        plainI(v).replace(NIK,'').replace(/'[^']*'/g,' ').split(/[\s,.:!?;()\[\]\-]+/).forEach(function(w){
          w=w.replace(/["״׳]/g,'');if(!w)return;var k=null;
          if(ARAM_S[w])k=w;else if(w.length>2&&/^[ודשהבלכ]/.test(w)&&ARAM_S[w.slice(1)])k=w.slice(1);
          else if(w==='אי'||w==='ואי'||w==='דאי')k='אי';
          if(k)c[k]=(c[k]||0)+1})});
      return c}
    function aramNew(origText,newText){var a=aramWords(origText),b=aramWords(newText);
      return Object.keys(b).filter(function(k){return b[k]>(a[k]||0)})}
    /* squeeze: הידוק יתר. כל שורה בהצעה מוצמדת לשורת המקור שחולקת איתה הכי הרבה מילים; שורת מקור (25 תווים ומעלה)
       שכל השורות שהוצמדו לה יחד קצרות ממחצית אורכה - חשודה. וגם הקטע כולו: גוף ההצעה (בלי {הס:} חדש) מתחת ל-65%
       ממקורו. הסף כויל על ההכרעות בבכורות (data/sakem/decisions/bekhorot-review-8.11.json). שורה חשודה עוברת
       לקורא נפרד שאינו רואה את המקור (runner: השדה read; בדף: קריאה נוספת למודל). */
    var SQ_SEG=0.65,SQ_LINE=0.5,SQ_MIN=25;
    function sqW(t){return qnorm(t).split(' ').filter(function(w){return w.length>1})}
    function squeeze(origText,newText){
      var A=rows(origText).filter(function(r){return r.k==='line'}),nh=newHs(origText,newText);
      var Ball=rows(newText),B=[];
      Ball.forEach(function(r,ri){if(r.k!=='line')return;var v=cutSp(r.v,nh.filter(function(x){return x.ri===ri}));
        B.push({v:r.v,p:r.p,len:plainI(v).replace(NIK,'').replace(/\s+/g,'').length})});
      var lenOf=function(r){return r.p.replace(NIK,'').replace(/\s+/g,'').length};
      var la=A.reduce(function(n,r){return n+lenOf(r)},0),lb=B.reduce(function(n,r){return n+r.len},0);
      var aw=A.map(function(r){var o={};sqW(r.p).forEach(function(w){o[w]=(o[w]||0)+1});return o});
      var got=A.map(function(){return {n:0,rows:[]}});
      B.forEach(function(b){var best=-1,bs=1;sqW(b.p).forEach(function(){});
        var ws=sqW(b.p);aw.forEach(function(o,i){var c={},sc=0;ws.forEach(function(w){if(o[w]&&(c[w]||0)<o[w]){c[w]=(c[w]||0)+1;sc++}});if(sc>bs){bs=sc;best=i}});
        if(best>-1){got[best].n+=b.len;got[best].rows.push(b.v)}});
      var lines=[];A.forEach(function(r,i){var L=lenOf(r);if(L<SQ_MIN||!got[i].rows.length)return;
        if(got[i].n<L*SQ_LINE)lines.push({orig:r.v,now:got[i].rows.join('\n'),r:Math.round(100*got[i].n/L)})});
      var ratio=la?lb/la:1;
      return {ratio:Math.round(ratio*100)/100,lines:lines,seg:ratio<SQ_SEG,flag:ratio<SQ_SEG||lines.length>0}}
    function diffKinds(a,b){var k=[];
      var sig=function(t){return rows(t).map(function(r){return r.k[0]+numOf(r.p)}).filter(function(x){return +x.slice(1)}).join(',')};
      if(sig(a)!==sig(b))k.push('מספור');
      if(movedNames(a,b).length)k.push('דובר');
      var ha=hsBag(a),hb=hsBag(b),ks=function(o){return Object.keys(o).sort().join('|')};
      if(ks(ha)!==ks(hb)||Object.keys(ha).some(function(x){return ha[x]!==hb[x]}))k.push('הסבר');
      return k}
    /* השומר: אחרי המודל ולפני התצוגה. מחזיר רשימת כשלים (ריקה = עבר); אזהרות שאינן פוסלות
       ב-errs.warns. o: {gemara, before, after, edited} */
    function guard(origText,newText,o){
      var r=check(origText,newText,o),e=r.errs;e.warns=r.warns;return e}
    function check(origText,newText,o){
      o=o||{};var errs=[],warns=[];
      var A=parse(origText),B=parse(newText);
      /* פרומפט 38 (15.11.2026): [מקור] אינו מפריד ואינו נכתב בהחלה (segments ו-skmApply מדלגים עליו). לכן רק
         קיומו נבדק, לא מקומו: הצעה שנכתבה כש-[מקור] היה לפני כותרת הנושא, והדף מציג אותו עכשיו אחריה, אינה
         נדחית ("הסדר השתנה"), ואין בגללה שיבוץ מחדש שמעביר כותרת לקטע אחר ("קטע שלם נעלם"). ההיתר רק בתוך רצף
         של נעולים צמודים (locksC): [מקור] שעבר מעל שורות תוכן עדיין נתפס */
      var la=locksC(A),lb=locksC(B);
      /* בשער הקבלה (o.srcFree) [מקור] נבדק רק לקיומו: ההחלה אינה כותבת אותו כלל */
      if(o.srcFree){var nos=function(x){return !/^מקור:/.test(x)},so=function(L){return L.filter(function(x){return !nos(x)}).sort()};
        var s1=so(la),s2=so(lb);la=la.filter(nos);lb=lb.filter(nos);if(s1.join('|')!==s2.join('|')){la=la.concat(s1);lb=lb.concat(s2)}}
      if(la.join('|')!==lb.join('|')){
        var miss=la.filter(function(x){return lb.indexOf(x)<0}),extra=lb.filter(function(x){return la.indexOf(x)<0});
        errs.push('האלמנטים הנעולים אינם במקומם'+(miss.length?' (חסר: '+miss.slice(0,4).join(', ')+')':'')+
          (extra.length?' (נוסף: '+extra.slice(0,4).join(', ')+')':'')+(!miss.length&&!extra.length?' (הסדר השתנה)':''))}
      var sa=segments(A),sb=segments(B);
      if(sa.length===sb.length)sa.forEach(function(s,i){
        var na=s.units.reduce(function(n,u){return n+u.lines.length},0),nb=sb[i].units.reduce(function(n,u){return n+u.lines.length},0);
        if(na&&!nb)errs.push('קטע שלם נעלם (לפני '+(s.lock?'['+s.lock.kind+(s.lock.val?':'+s.lock.val:'')+']':'הסוף')+')');
        if(!na&&nb)errs.push('נוספו שורות במקום שלא היו בו שורות')});
      var bad=[];
      B.forEach(function(k){if(k.t==='line'||k.t==='title')i2h(k.v,true,bad)});
      if(bad.length)errs.push('תג לא מוכר: '+bad.slice(0,3).join(' '));
      if(/[–—]/.test(newText))errs.push('מקף ארוך');
      /* פרומפט 28: מקף התירוץ של בעל הפרויקט ([צד:- ...]) אינו נמחק ואינו משתנה */
      var dl=dashLost(origText,newText).filter(function(x){return (o.dropDash||[]).indexOf(x)<0});
      if(dl.length)errs.push('מקף תירוץ נמחק או שונה: '+dl.map(function(x){return '[צד:'+x+']'}).join(', ')+' - להחזיר בדיוק כפי שהוא');
      /* 6.11.2026 (בעל הפרויקט): אין ; בשום מקום באתר - נקודה רגילה במקומה */
      if(/;/.test(newText))errs.push('נקודה-פסיק (;) - לכתוב נקודה');
      if(META.test(newText))errs.push('לשון מטא ("הטקסט עוסק", "לסיכום")');
      /* שמות אמוראים: כל {אם:..} בפלט קיים במקור או בלשון הגמרא */
      /* על הטקסט הנקי: שם שהמחבר סימן בשני חלקים ({אם:רמ}{אם:ב"ר}) מתאחד כאן לרמב"ר */
      var src=(plainI(A.map(function(k){return k.v||''}).join(' '))+' '+origText+' '+(o.gemara||'')).replace(/[֑-ׇ]/g,'').replace(/["'״׳]/g,'');
      var amNew=[];B.forEach(function(k){if(k.t==='line'||k.t==='title'){var r=/\{אם:([^{}]*)\}/g,m;while((m=r.exec(k.v)))amNew.push(m[1])}});
      /* כלל 30 (פרומפט 76): מילת הסוג אחרי המקף שבתוך השורה ({אם:שאני} וכו') אינה שם אמורא */
      var unknown=amNew.filter(function(n){if(/^\s*(?:אלא|שאני|מדובר|כאן|דחי|חסורי)\s*$/.test(n))return false;
        var w=n.replace(/[֑-ׇ]/g,'').replace(/["'״׳:!?.,]/g,'').trim().split(/\s+/).filter(function(x){return x.length>1});
        return w.length&&!w.some(function(x){var y=x.replace(/^[ודשהכלבמ](?=..)/,''),y2=x.replace(/^[ודשהכלבמ]{1,3}(?=..)/,'');return src.indexOf(x)>-1||src.indexOf(y)>-1||src.indexOf(y2)>-1})});
      if(unknown.length)errs.push('שם אמורא שאינו במקור: '+unknown.slice(0,3).join(', '));
      /* מספור א. ב. ג. (כלל 18): שלם ורציף, ובלי ואב"א / א"נ שנשארו במקום מספר */
      var st=lastNum(o.before),nx=nums(o.after||'')[0]||0;
      if(numbering(newText,st?st+1:0,nx)&&!numbering(origText,st?st+1:0,nx))errs.push('מספור חסר או כפול');
      var altA=rows(origText).some(function(r){return ALT.test(afterNum(r.p))}),altB=rows(newText).some(function(r){return ALT.test(afterNum(r.p))});
      if(altB&&(altA||nums(newText).length))errs.push('ואב"א / א"נ נשאר במקום מספור (ב.)');
      /* שמות: שם שהיה {אם:} במקור אינו נשאר בשורה כטקסט רגיל */
      var am={};rows(origText).forEach(function(r){spans(r.v,'אם').forEach(function(x){var b=nbase(plainI(x.v));if(nameOk(b))am[b]=1})});
      var po=plainNames(origText),pn=plainNames(newText);
      var lost=Object.keys(am).filter(function(b){return (pn[b]||0)>(po[b]||0)});
      if(lost.length)errs.push('שם אמורא איבד סגנון: '+lost.slice(0,3).join(', '));
      /* פסוקים: נוסח וניקוד זהים אות-באות לפסוק שבמקור, או ללשון הגמרא (שאין בה ניקוד) */
      var srcP=pnorm(plainI(A.map(function(k){return k.v||''}).join(' '))),gemP=pnorm(String(o.gemara||'').replace(NIK,''));
      var psBad=[];B.forEach(function(k){if(k.t!=='line'&&k.t!=='title')return;
        spans(k.v,'פס').forEach(function(x){var v=pnorm(plainI(x.v));if(!v||srcP.indexOf(v)>-1)return;
          if(!/[֑-ׇ]/.test(v)&&gemP&&gemP.indexOf(v)>-1)return;psBad.push(v)})});
      if(psBad.length)errs.push('נוסח פסוק או ניקודו שונה מן המקור: '+psBad.slice(0,2).join(' / '));
      /* אורך: קצר מהמקור, אלא אם יש תוספת מסומנת (ואז לכל היותר כאורך המקור). הסבר חדש
         ({הס:} שאינו במקור) אינו נספר: הקיצור נמדד על הגוף, וההסבר אינו נענש (כלל 6) */
      var nh=newHs(origText,newText),R=rows(newText);
      var lenA=plainI(A.filter(function(k){return k.t!=='lock'}).map(function(k){return k.v}).join(' ')).replace(/\s+/g,'').length;
      var lenB=plainI(R.map(function(r,ri){return cutSp(r.v,nh.filter(function(x){return x.ri===ri}))}).join(' ')).replace(/\s+/g,'').length;
      var marked=/\{[+!]:/.test(newText);
      /* פרומפט 26: אין חובה לקצר (מובנות לפני הידוק). רק הצעה שהתארכה ממש נעצרת: מעבר ל-15% (ועוד 10 תווים),
         ועם תוספת מסומנת - 30% (ועוד 20). מילות {הס:} חדשות אינן נספרות */
      if(!o.edited&&lenB>(marked?lenA*1.3+20:lenA*1.15+10))errs.push(marked?'ארוך מהמקור, גם עם התוספת':'ארוך מהמקור');
      var an=aramNew(origText,newText);
      if(an.length)errs.push('ארמית במקום לשון הקודש: '+an.slice(0,5).join(', '));
      var sq=squeeze(origText,newText);
      if(sq.seg)warns.push('הידוק יתר: הקטע ירד ל-'+Math.round(sq.ratio*100)+'% מאורכו - לבדיקת מובנות');
      sq.lines.forEach(function(x){warns.push('הידוק יתר ('+x.r+'%): '+plainI(x.now).slice(0,60))});
      /* אזהרות בלבד: דובר ארוך בתוך השורה (כלל 17), הסבר ארוך (כלל 6) */
      R.forEach(function(r){if(r.k!=='line')return;var s=r.v.replace(/^[א-י]\.\s*/,'');if(s.indexOf('{אם:')!==0)return;
        var x=spans(s,'אם')[0];if(!x||!/:\s*$/.test(plainI(x.v)))return;
        var n=lineLen(r.v);if(n>LINE)warns.push('דובר לכותרת צד? ('+plainI(x.v).trim()+' בשורה של '+n+' תווים, שורה מודפסת '+LINE+')')});
      nh.forEach(function(x){if(x.v.split(/\s+/).filter(Boolean).length>4)warns.push('הסבר ארוך: '+x.v.slice(0,40))});
      /* שורה אלמנה (כלל 17ז, פרומפט 20): השורה המודפסת האחרונה של פסקה ובה מילה או שתיים */
      R.forEach(function(r){if(r.k!=='line')return;var n=lineLen(r.v);if(n<=LINE)return;
        var w=plainI(r.v).replace(NIK,'').replace(/\s+/g,' ').trim().split(' '),cur=0,last=[];
        w.forEach(function(x){if(cur&&cur+1+x.length>LINE){cur=x.length;last=[x]}else{cur+=(cur?1:0)+x.length;last.push(x)}});
        if(last.length<=2)warns.push('שורה אלמנה ('+last.join(' ')+') - להדק או לשבור מוקדם')});
      /* פרומפט 53 (17.11.2026): שורה שאוחדה (נושאת שתי שורות או יותר של המקור) ועוברת את השורה המודפסת המוגדלת */
      mergedLong(origText,newText).forEach(function(m){warns.push('שורה שאוחדה ארוכה מן השורה בהדפסה המוגדלת ('+m.n+' תווים, עד '+LINE_BIG+'): '+m.p.slice(0,40))});
      /* ---- פרומפט עבודה גרסה 2 (5.11.2026): שלמות, עקביות וסימטריה - חובה לפני העימוד ---- */
      var ti=titleIssues(newText,origText);ti.errs.forEach(function(e){errs.push(e)});ti.warns.forEach(function(e){warns.push(e)});
      quality(newText,o).forEach(function(e){errs.push(e)});
      var ci=coinIssues(origText,newText);ci.errs.forEach(function(e){errs.push(e)});ci.warns.forEach(function(e){warns.push(e)});
      enumIssues(newText).forEach(function(e){warns.push(e)});
      return {errs:errs,warns:warns}}
    /* פרומפט 60 ד (17.11.2026, מיכאל): כלל 49 - אות מספור של שיטה/דעה (א. ב. ג. ...) בתוך שורה: {אם:ב.}, לא רגיל.
       אזהרה (לא עצירה): ההחלה האוטומטית (tools/overflow/enum_am.py, בפעולה overflow.yml) משלימה בשכבה החיה. לא בתיבת המשנה */
    var ENUM=/(?:^|,\s?|\s)((?:[אבגדהוזחטיכ]|י[אבגדזחט]|כ[א-ט]|טו|טז)\.)(?=\s?[א-ת"'])/;
    function enumIssues(newText){var W=[],inM=false;
      String(newText||'').split('\n').forEach(function(v){var t=v.trim();
        if(/^\[משנה/.test(t))inM=true;else if(/^\[גמרא\]/.test(t))inM=false;
        if(inM||!t||/^\[/.test(t))return;
        var body=cutSp(t.replace(/^[א-י]\.\s*(?=\{|\[)/,''),spans(t,'אם').concat(spans(t,'כב'),spans(t,'פס')));
        var m=ENUM.exec(body.replace(/\[[^\]]*\]/g,''));
        if(m&&!/(?:דף|\()\s*$/.test(body.slice(0,m.index+m[0].indexOf(m[1]))))W.push('אות מספור בלי סגנון אמוראים (כלל 49): "'+m[1]+'" בשורה "'+t.slice(0,40)+'" - כתוב {אם:'+m[1]+'}')});
      return W}
    /* פרומפט 56 ב3 (17.11.2026, מיכאל): מטבעות לשון - כללים 26-29. "שונה כאן" -> שאני, "לשון אחרת" -> איכא דאמרי (א"ד),
       "יש ביניהם" / "מה ביניהם" -> נפק"מ, "שנינו שם" -> תנן שם (משנה) / תנא שם, תניא שם (ברייתא). בשורה שהכותב כתב או שינה -
       עוצר. בשורה שלא נגע בה (זהה למקור) - אזהרה שמבקשת לתקן. לא בתיבת המשנה ולא בלשון הגמרא המובאת ({כב:}) */
    var COIN=[[/שונה כאן/,'"שונה כאן" -> [צד:שאני כאן:] או "שאני" (כלל 26)'],[/לשון אחרת/,'"לשון אחרת" -> "איכא דאמרי" / א"ד (כלל 27)'],
      [/(?:^|[\s:])(?:ו?יש|מה) ביניהם/,'"יש ביניהם" / "מה ביניהם" -> [צד:נפק"מ:] (כלל 28)'],[/שנינו שם/,'"שנינו שם" -> "תנן שם" (משנה) או "תנא שם" / "תניא שם" (ברייתא), לפי הגמרא (כלל 29)']];
    function coinIssues(origText,newText){
      var errs=[],warns=[],norm=function(v){return plainI(v).replace(NIK,'').replace(/\s+/g,' ').trim()};
      var orig={};String(origText||'').split('\n').forEach(function(v){orig[norm(v)]=1});
      var inM=false;
      String(newText||'').split('\n').forEach(function(v){
        if(/^\[משנה/.test(v.trim()))inM=true;else if(/^\[גמרא\]/.test(v.trim()))inM=false;
        if(inM)return;
        var p=norm(cutSp(v,spans(v,'כב')));if(!p)return;
        COIN.forEach(function(c){if(c[0].test(p)){var msg=c[1]+' בשורה "'+p.slice(0,40)+'"';
          if(orig[norm(v)])warns.push('מטבע לשון בשורה שלא שונתה - לתקן: '+msg);else errs.push('מטבע לשון: '+msg)}})});
      return {errs:errs,warns:warns}}
    /* בדיקות האיכות של הפרק, משותפות לשומר (על ההצעה) ולבדיקת הפרק (tools/print/lint_chapter.mjs, על הנתונים).
       o.mishna: לשון המשניות של הקטע (מ-data/mishna), לבדיקת תיבת המשנה */
    var NIKQ=/[\u0591-\u05C7]/g;
    function qnorm(t){return String(t).replace(NIKQ,'').replace(/["'״׳]/g,'').replace(/[^א-ת\s]/g,' ').replace(/\s+/g,' ').trim()}
    /* א1 (פרומפט 38: פונקציה אחת לשומר ולכפתור "שורות כפולות" בסרגל): ps - הטקסט הנקי של השורות.
       מחזיר [{i, j, kind}]: same - שורה שזהה לשורה j שלפניה; in - שורה שכולה בתוך שורה j ארוכה ממנה (כמעט כפולה) */
    function dupFlags(ps){var out=[],seen={},N=ps.map(function(p){return qnorm(p)});
      N.forEach(function(n,i){if(n.length<8)return;if(seen[n]!==undefined){out.push({i:i,j:seen[n],kind:'same'});return}seen[n]=i});
      N.forEach(function(n,i){if(n.length<14)return;
        N.forEach(function(m,j){if(i===j)return;if(m.length>n.length&&m.indexOf(n)>-1&&m.length-n.length<n.length)out.push({i:i,j:j,kind:'in'})})});
      return out}
    function quality(text,o){
      o=o||{};var E=[],seen={};
      /* שורות תיבת המשנה אינן נבדקות לכפילות: הגמרא מצטטת את המשנה, וזו חזרה מכוונת */
      var R=rows(text),RD=[],inM0=false;parse(text).forEach(function(k){
        if(k.t==='lock'){if(k.kind!=='מקור')inM0=k.kind==='משנה';return}
        if((k.t==='line'||k.t==='title')&&!inM0)RD.push({k:k.t,v:k.v,p:plainI(k.v).replace(/\s+/g,' ').trim()})});
      /* א1: שורות כפולות או כמעט כפולות (שורה שכולה בתוך שורה אחרת) */
      dupFlags(RD.map(function(r){return r.p})).forEach(function(d){var r=RD[d.i];
        E.push(d.kind==='same'?'שורה כפולה: '+r.p.slice(0,40):'שורה שחוזרת בתוך שורה אחרת: '+r.p.slice(0,40))});
      /* א5: סמלילים מיותרים */
      R.forEach(function(r){var p=r.p;
        if(/(^|\s)•(\s|$)/.test(p)||/:\s*•/.test(p))E.push('סמליל מיותר (•): '+p.slice(0,40));
        if(/[א-ת'"]\.-[א-ת]/.test(p)||/(^|\s)-[א-ת]/.test(r.k==='title'?p.replace(/^\s*-/,''):p))E.push('מקף מיותר צמוד למילה: '+p.slice(0,40));
        /* א6: ניקיון */
        if(/\s[,.:;!?](?![.])/.test(p))E.push('רווח לפני פיסוק: '+p.slice(0,40));
        if(/[,;:!?][א-ת]/.test(p.replace(/[א-ת]"[א-ת]/g,'')))E.push('חסר רווח אחרי פיסוק: '+p.slice(0,40));
        if(/\.\(/.test(p))E.push('חסר רווח בין נקודה לסוגריים: '+p.slice(0,40));
        if(/[א-ת]''[א-ת]/.test(p))E.push("גרשיים כפולים ('') במקום גרשיים (\"): "+p.slice(0,40));
        if(/[א-ת]\.[א-ת]/.test(p.replace(/(^|\s)[א-י]\.\s?/g,' ')))E.push('חסר רווח אחרי נקודה: '+p.slice(0,40))});
      /* א4: מספור א. ב. ג. של אותה רשימה - כולו בכותרת צד או כולו בגוף */
      var pos=[];parse(text).forEach(function(k){if(k.t==='title'){var m=/^([א-י])\./.exec(plainI(k.v).trim());if(m)pos.push([HV[m[1]],'צד'])}
        else if(k.t==='line'){var m2=/^([א-י])\.\s/.exec(plainI(k.v).trim());if(m2)pos.push([HV[m2[1]],'גוף'])}});
      for(var i=1;i<pos.length;i++)if(pos[i][0]===pos[i-1][0]+1&&pos[i][1]!==pos[i-1][1])
        E.push('מספור לא עקבי: '+'אבגדהוזחטי'[pos[i-1][0]-1]+'. ב'+pos[i-1][1]+' ו-'+'אבגדהוזחטי'[pos[i][0]-1]+'. ב'+pos[i][1]);
      /* א2-א3: תיבת המשנה - רק לשון המשנה, מנוקדת */
      /* השוואה לפי שלד: כתיב מלא מול חסר (מדובללת / מדבללת) ואותיות סופיות אינם הבדל */
      var skel=function(t){return qnorm(t).replace(/[וי]/g,'').replace(/ך/g,'כ').replace(/ם/g,'מ').replace(/ן/g,'נ').replace(/ף/g,'פ').replace(/ץ/g,'צ')};
      /* שורת משנה (משנה): רק השורה האחרונה שלפני [משנה] (6.11.2026) */
      var TK=parse(text).filter(function(k){return !(k.t==='lock'&&k.kind==='מקור')});
      TK.forEach(function(k,i){if(k.t!=='line'||k.sty!=='mi')return;var nx=TK[i+1];
        if(!nx||nx.t!=='lock'||nx.kind!=='משנה')E.push('(משנה) מותר רק בשורה שמיד לפני [משנה]: '+plainI(k.v).slice(0,40))});
      if(o.mishna){var src=' '+skel(o.mishna)+' ',inM=false;
        var ratio=function(p){var w=skel(p).split(' ').filter(function(x){return x.length>1});if(w.length<2)return -1;
          return w.filter(function(x){return src.indexOf(' '+x+' ')>-1||src.indexOf(x)>-1}).length/w.length};
        TK.forEach(function(k,i){
          if(k.t==='lock'){inM=k.kind==='משנה';return}
          if(k.t!=='line')return;
          var p=plainI(k.v),r=ratio(p);if(r<0)return;
          if(inM||k.sty==='mi'){
            /* הניקוד מועתק בבנייה מן המשנה המנוקדת רק למילה שאותיותיה זהות למקור (nikud_mishna.py): שורה רחוקה מן המקור
               היא גם טקסט זר וגם משנה שלא תנוקד */
            if(r<0.6)E.push('טקסט שאינו מן המשנה בתוך תיבת המשנה (וגם לא ינוקד): '+p.slice(0,40));return}
          /* שורה מלשון המשנה שעומדת מחוץ לתיבה, מיד לפניה (סוכה כו: "מעשה והביאו לריב"ז") - נכנסת לתיבה */
          /* רק שורה בסגנון "רווח לפני" (כך נכתבה בוורד שורת הפתיחה של המשנה שנשארה מחוץ לתיבה), מלשון המשנה,
             שמיד אחריה [משנה]. שורת גמרא שמסכמת את המשנה (סוכה כא: "א. עבדים פטורים...") אינה בסגנון הזה */
          var nx=TK[i+1];
          if(k.sty==='sp'&&nx&&nx.t==='lock'&&nx.kind==="משנה"&&r>=0.6&&p.split(/\s+/).length>=3)
            E.push('שורה מלשון המשנה מחוץ לתיבה, מיד לפניה - לסמן (משנה) בראש השורה: '+p.slice(0,40))})}
      return E}
    /* ---- החזרת עוגנים שבתוך השורה ([תוס':N], [מס:N]) אחרי עריכה ידנית (פרומפט 20, 5.11.2026) ----
       עריכה של המנהל לעולם אינה נפסלת בגלל עוגן שנמחק או זז: עוגן שחסר מוחזר אחרי המילים
       שקדמו לו במקור (אם הן עדיין בנוסח), ואם לא - במקום היחסי שלו, בסוף מילה. כשסדר העוגנים
       בנוסח הערוך שונה מן המקור, כולם מוסרים ומוחזרים לפי אותו כלל, בסדר המקור.
       מחזיר {text, moved:[שמות העוגנים שהוחזרו למקום משוער]} */
    var INL=/\[(תוס'|מס):([^\]]{1,12})\]/g;
    function inlScan(text){
      /* מפת התווים הנקיים (בלי סימנים, בלי ניקוד, בלי שורות נעולות) -> מקומם בטקסט */
      var P=[],I=[],A=[],B=[],lines=String(text).split('\n'),off=0;
      lines.forEach(function(ln){
        var t=ln.trim(),lock=LOCK_RE.test(t);
        /* 26.11.2026 (בבא בתרא לז.): גבולות הקטעים שבין הנעולים ([מקור] אינו מפריד) - כדי שעוגן תוס' שמוחזר
           בניחוש לא יעבור מעל [דף] או כותרת */
        if(lock&&!/^\[מקור[:\]]/.test(t))B.push(P.length);
        if(!lock){
          var i=0,ls=P.length;
          var m0=/^\s*(\((?:תשובה|רווח|מעוין|נושא|דה|רקע|נקודה)\)\s*|\[צד:)/.exec(ln),end=ln.length;if(m0)i=m0[0].length;
          if(m0&&m0[1]==='[צד:'&&/\]\s*$/.test(ln))end=ln.lastIndexOf(']');
          while(i<end){
            var c=ln[i];
            if(c==='['){var mm=/^\[(תוס'|מס):([^\]]{1,12})\]/.exec(ln.slice(i,i+20));
              if(mm){A.push({k:mm[1]+':'+mm[2],s:mm[0],at:off+i,pl:P.length,ls:P.length===ls});i+=mm[0].length;continue}}
            if(c==='{'){var tb=/^\{(טאב|ריק)\}/.exec(ln.slice(i,i+6));if(tb){i+=tb[0].length;continue}
              var op=/^\{[^{}:\s]{1,4}:/.exec(ln.slice(i,i+8));if(op){i+=op[0].length;continue}}
            if(c==='}'){i++;continue}
            if(/[֑-ׇ"'״׳]/.test(c)){i++;continue}
            P.push(/\s/.test(c)?' ':c);I.push(off+i);i++}
          P.push(' ');I.push(off+ln.length)}
        off+=ln.length+1});
      return {p:P.join(''),i:I,a:A,b:B}}
    /* ---- פרומפט 38 (15.11.2026): בדיקת הקבלה המשותפת - הדף ("קבל") והכותב (put) ----
       fixLocks: מחזיר את האלמנטים הנעולים של המקור (הנוסח שבדף) אל ההצעה, כשהם זזו בינתיים (עבר מ-sakem_perek.js,
       שם נקרא skpFixLocks). לפני היישור [מקור] שצמוד לכותרת נכתב אחריה בשני הצדדים: הוא אינו מפריד ואינו נכתב
       בהחלה. קודם לכן [מקור] שהתחלף במקומו עם כותרת נושא (בשבת ז: - "רה"י עולה עד לרקיע") גרם ליישור לזווג את
       כותרת הנושא הראשונה של ההצעה עם השנייה שבדף: הכותרת החדשה עלתה למעלה, השנייה נשמטה, והשומר מצא "קטע שלם נעלם". */
    var LK_RE=/^\[(דף|משנה|גמרא|קבוע|מקור|כותרת-נושא|כותרת-דה)(?::(.*))?\]$/;
    function fixLocksA(orig,text){
      if(locksC(parse(orig)).join('|')===locksC(parse(text)).join('|'))return text;
      var key=function(s){var m=LK_RE.exec(String(s).trim());return m?(/^כותרת/.test(m[1])?m[1]:m[1]+':'+(m[2]||'').trim()):null};
      var kind=function(k){return k.split(':')[0]};
      /* [מקור] שצמוד מלמעלה לכותרת נושא או ד"ה - נכתב אחריה, בשני הצדדים, לפני היישור (כמו locksC) */
      var canon=function(L){L=L.slice();var ch=true;while(ch){ch=false;
        for(var i=0;i+1<L.length;i++){var k1=key(L[i]),k2=key(L[i+1]);
          if(k1&&k2&&kind(k1)==='מקור'&&/^כותרת/.test(k2)){var t=L[i];L[i]=L[i+1];L[i+1]=t;ch=true}}}
        return L};
      /* כל שורה מקבלת את מספר הפסקה שהיא לפניה; כותרות צד נצמדות לשורה שאחריהן */
      var scan=function(L){var lk=[],body=[],c=0,grp=[];
        L.forEach(function(s){var k=key(s);if(k){lk.push({k:k,s:s,c:c});return}
          if(!String(s).trim())return;grp.push(s);if(!/^\[צד:.*\]$/.test(String(s).trim())){body.push(grp);grp=[];c++}});
        if(grp.length)body.push(grp);return {lk:lk,body:body,n:c}};
      var O=scan(canon(String(orig||'').split('\n'))),T=scan(canon(String(text||'').split('\n')));
      var a=O.lk,b=T.lk,n=a.length,m=b.length,L=[],i,j;
      for(i=0;i<=n;i++){L.push([]);for(j=0;j<=m;j++)L[i].push(0)}
      for(i=n-1;i>=0;i--)for(j=m-1;j>=0;j--)L[i][j]=a[i].k===b[j].k?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
      var P=[];for(i=0,j=0;i<n&&j<m;){if(a[i].k===b[j].k){P.push([i,j]);i++;j++}else if(L[i+1][j]>=L[i][j+1])i++;else j++}
      /* בין הזוגות: נעול מאותו סוג שערכו השתנה (מקור אחר, דף אחר) - מוחלף במקומו */
      var Q=[],pi=-1,pj=-1;
      P.concat([[n,m]]).forEach(function(pr){var I=pr[0],J=pr[1],jj=pj+1;
        for(var ii=pi+1;ii<I;ii++)for(var t=jj;t<J;t++)if(kind(a[ii].k)===kind(b[t].k)){Q.push([ii,t]);jj=t+1;break}
        if(I<n)Q.push([I,J]);pi=I;pj=J});
      Q.sort(function(x,y){return x[0]-y[0]});
      var at=new Array(n);Q.forEach(function(q){at[q[0]]=b[q[1]].c});
      /* נעול שאין לו זוג - במקום היחסי שלו בין שני הזוגות הסמוכים */
      for(i=0;i<n;i++)if(at[i]===undefined){
        var p=i-1;while(p>=0&&at[p]===undefined)p--;var q=i+1;while(q<n&&at[q]===undefined)q++;
        var oa=p>=0?a[p].c:0,ob=q<n?a[q].c:O.n,ta=p>=0?at[p]:0,tb=q<n?at[q]:T.n;
        at[i]=Math.min(tb,Math.max(ta,ta+Math.round((a[i].c-oa)*(tb-ta)/Math.max(1,ob-oa))))}
      for(i=1;i<n;i++)if(at[i]<at[i-1])at[i]=at[i-1];
      var line=function(i){var pr=null;Q.forEach(function(x){if(x[0]===i)pr=x});return pr&&/^כותרת/.test(a[i].k)?b[pr[1]].s:a[i].s};
      var out=[];i=0;
      T.body.forEach(function(g,k){while(i<n&&at[i]<=k)out.push(line(i++));out.push.apply(out,g)});
      while(i<n)out.push(line(i++));
      return out.join('\n')}
    /* היישור השני: [מקור] אינו משתתף בו כלל, וכל [מקור] של הדף נשתל במקומו היחסי. משמש כשהראשון אינו עובר
       (כותב שהעביר [מקור] מעל שורות - שבת ב, ג) */
    function fixLocksB(orig,text){
      var key=function(s){var m=LK_RE.exec(String(s).trim());return m?(/^כותרת/.test(m[1])?m[1]:m[1]+':'+(m[2]||'').trim()):null};
      var kind=function(k){return k.split(':')[0]};
      var isSrc=function(k){return kind(k)==='מקור'};
      var scan=function(L){var lk=[],body=[],c=0,grp=[];
        L.forEach(function(s){var k=key(s);if(k){lk.push({k:k,s:s,c:c});return}
          if(!String(s).trim())return;grp.push(s);if(!/^\[צד:.*\]$/.test(String(s).trim())){body.push(grp);grp=[];c++}});
        if(grp.length)body.push(grp);return {lk:lk,body:body,n:c}};
      var O=scan(String(orig||'').split('\n')),T=scan(String(text||'').split('\n'));
      var n=O.lk.length;
      var ai=[],bi=[];O.lk.forEach(function(x,i){if(!isSrc(x.k))ai.push(i)});T.lk.forEach(function(x,j){if(!isSrc(x.k))bi.push(j)});
      var a=ai.map(function(i){return O.lk[i]}),b=bi.map(function(j){return T.lk[j]}),na=a.length,nb=b.length,L=[],i,j;
      for(i=0;i<=na;i++){L.push([]);for(j=0;j<=nb;j++)L[i].push(0)}
      for(i=na-1;i>=0;i--)for(j=nb-1;j>=0;j--)L[i][j]=a[i].k===b[j].k?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
      var P=[];for(i=0,j=0;i<na&&j<nb;){if(a[i].k===b[j].k){P.push([i,j]);i++;j++}else if(L[i+1][j]>=L[i][j+1])i++;else j++}
      var Q=[],pi=-1,pj=-1;
      P.concat([[na,nb]]).forEach(function(pr){var I=pr[0],J=pr[1],jj=pj+1;
        for(var ii=pi+1;ii<I;ii++)for(var t=jj;t<J;t++)if(kind(a[ii].k)===kind(b[t].k)){Q.push([ii,t]);jj=t+1;break}
        if(I<na)Q.push([I,J]);pi=I;pj=J});
      Q=Q.map(function(q){return [ai[q[0]],bi[q[1]]]}).sort(function(x,y){return x[0]-y[0]});
      var at=new Array(n);Q.forEach(function(q){at[q[0]]=T.lk[q[1]].c});
      for(i=0;i<n;i++)if(at[i]===undefined){
        var p=i-1;while(p>=0&&(at[p]===undefined||isSrc(O.lk[p].k)))p--;var q=i+1;while(q<n&&(at[q]===undefined||isSrc(O.lk[q].k)))q++;
        var oa=p>=0?O.lk[p].c:0,ob=q<n?O.lk[q].c:O.n,ta=p>=0?at[p]:0,tb=q<n?at[q]:T.n;
        at[i]=Math.min(tb,Math.max(ta,ta+Math.round((O.lk[i].c-oa)*(tb-ta)/Math.max(1,ob-oa))))}
      for(i=1;i<n;i++)if(at[i]<at[i-1])at[i]=at[i-1];
      var line=function(i){var pr=null;Q.forEach(function(x){if(x[0]===i)pr=x});return pr&&/^כותרת/.test(O.lk[i].k)?T.lk[pr[1]].s:O.lk[i].s};
      var out=[];i=0;
      T.body.forEach(function(g,k){while(i<n&&at[i]<=k)out.push(line(i++));out.push.apply(out,g)});
      while(i<n)out.push(line(i++));
      return out.join('\n')}
    function fixLocks(orig,text){
      var A=fixLocksA(orig,text);if(A===text)return text;
      var ok=function(t){try{return !acceptErrs(orig,fixInline(orig,t).text).length}catch(e){return !acceptErrs(orig,t).length}};
      if(ok(A))return A;
      var B=fixLocksB(orig,text);return ok(B)?B:A}
    /* הכשלים שחוסמים "קבל" בדף: מבנה בלבד (נעולים, קטע שנעלם, שורות במקום ריק, תג לא מוכר). נקרא גם ב-put,
       על ההצעה כפי שהיא, כדי שהכותב לא ימסור הצעה שהדף ידחה */
    var ACCEPT_RE=/נעולים|קטע שלם|נוספו שורות|תג לא מוכר/;
    function acceptPrep(orig,text){var t=fixLocks(orig,text),mv=[];try{var r=fixInline(orig,t);t=r.text;mv=r.moved}catch(e){}return {text:t,moved:mv}}
    function acceptErrs(orig,text){return guard(orig,text,{edited:true,srcFree:true}).filter(function(x){return ACCEPT_RE.test(x)})}
    /* acceptSafe: "החל בכל זאת בלי השינוי הבעייתי". הנוסח נחתך לקטעים לפי הנעולים של הדף; קטע שבהצעה נעלם (או
       שנוספו בו שורות במקום ריק) - נשאר כפי שהוא בדף, ושאר הקטעים מוחלים מן ההצעה. מחזיר {text, kept:[...]} או null
       כשאין דרך בטוחה (מספר הקטעים שונה). התוצאה עוברת שוב את acceptErrs */
    function acceptSafe(orig,text){
      var key=function(s){var m=LK_RE.exec(String(s).trim());return m?m[1]:null};
      var chunks=function(t){var C=[{sep:null,src:[],body:[]}];
        String(t||'').replace(/\r/g,'').split('\n').forEach(function(s){if(!s.trim())return;var k=key(s);
          if(k==='מקור'){C[C.length-1].src.push(s);return}
          if(k){C.push({sep:s,k:k,src:[],body:[]});return}
          C[C.length-1].body.push(s)});
        return C};
      var hasLine=function(c){return c.body.some(function(s){return !/^\[צד:.*\]$/.test(s.trim())})};
      var A=chunks(orig),B=chunks(acceptPrep(orig,text).text);
      if(A.length!==B.length)return null;
      var out=[],kept=[];
      A.forEach(function(a,i){var b=B[i];
        if(a.sep)out.push(b.sep&&b.k===a.k?b.sep:a.sep);
        out.push.apply(out,a.src);
        if(hasLine(a)!==hasLine(b)){out.push.apply(out,a.body);
          var mm=a.sep?/^\[([^:\]]*):?([^\]]*)\]/.exec(a.sep.trim()):null;
          kept.push(mm?'הקטע שאחרי '+lockName(mm[1],mm[2]):'הקטע שבראש ההצעה')}
        else out.push.apply(out,b.body)});
      var t=out.join('\n');
      return acceptErrs(orig,t).length?null:{text:t,kept:kept}}
    /* הכשל במילים פשוטות, למנהל */
    function lockName(kind,val){val=plainI(val||'');return kind==='משנה'?'המשנה'+(val?' '+val:''):kind==='דף'?'דף '+val:kind==='גמרא'?'"גמרא"':kind==='קבוע'?'העיטור':'הכותרת "'+val+'"'}
    function acceptWhy(e){e=String(e||'');var m=/קטע שלם נעלם \(לפני \[([^:\]]*):?([^\]]*)\]\)/.exec(e);
      if(m)return 'בהצעה חסר כל התוכן שלפני '+lockName(m[1],m[2])+'. כדי שלא יימחק תוכן מן הדף, היא לא הוחלה.';
      if(/קטע שלם נעלם/.test(e))return 'בהצעה חסר כל התוכן שבסוף הקטע. כדי שלא יימחק תוכן מן הדף, היא לא הוחלה.';
      if(/נעולים/.test(e))return 'הכותרות, הדפים או המשניות שבהצעה אינם תואמים את מה שבדף עכשיו.';
      if(/נוספו שורות/.test(e))return 'בהצעה נוספו שורות במקום שאין בו תוכן בדף (למשל בין שתי כותרות).';
      if(/תג לא מוכר/.test(e))return 'יש בהצעה סימון שהאתר אינו מכיר.';
      return e}
    function fixInline(orig,text){
      var O=inlScan(orig),T=inlScan(text),moved=[];
      var ok=O.a.map(function(x){return x.k}),tk=T.a.map(function(x){return x.k});
      /* 26.11.2026: הקטע (בין הנעולים) של כל עוגן. כשמספר הקטעים שווה - עוגן שבנוסח יושב בקטע אחר מבדף אינו "במקומו" */
      var segOf=function(S,pl){var g=0;while(g<S.b.length&&S.b[g]<=pl)g++;return g};
      var segOK=O.b.length===T.b.length;
      /* 30.11.2026 (בבא מציעא לז.): לפי מופע ולא לפי מפתח - עוגן שחוזר כמה פעמים ([תוס':3032] שלוש פעמים, במשנה
         ובגמרא) נבדק כל מופע מול הקטע של אותו מופע בדף. קודם נשמר רק הקטע של המופע האחרון, ו-orig מול orig נכשל */
      var oSeg={};O.a.forEach(function(x){(oSeg[x.k]=oSeg[x.k]||[]).push(segOf(O,x.pl))});
      var inSeg=function(x,i,arr){if(!segOK)return true;var list=arr||T.a,n=0;
        for(var z=0;z<list.length&&list[z]!==x;z++)if(list[z].k===x.k)n++;
        var L=oSeg[x.k]||[];return L.length?(n<L.length?L[n]:L[L.length-1])===segOf(T,x.pl):false};
      if(ok.join('|')===tk.join('|')&&T.a.every(inSeg))return {text:text,moved:moved};
      /* האם העוגנים שבנוסח הם תת-סדרה של המקור, באותו סדר (רק חסרים)? */
      var keep=[],j=0;
      for(var q=0;q<ok.length&&j<tk.length;q++)if(ok[q]===tk[j]){keep[q]=T.a[j];j++}
      var sub=j===tk.length&&tk.every(function(k){return ok.indexOf(k)>-1})&&T.a.every(inSeg);
      if(!sub){
        /* סדר אחר, עוגן זר או עוגן בקטע אחר. 26.11.2026 (בבא בתרא לז.): קודם הוסרו כל העוגנים והוחזרו בניחוש, וגם
           עוגנים שישבו נכון זזו. עכשיו נשארים במקומם העוגנים הארוכים ביותר שתואמים בסדר ובקטע (LCS), והשאר מוחזרים */
        var C=T.a.filter(function(x){return ok.indexOf(x.k)>-1&&inSeg(x)});
        var L=[];for(var i1=0;i1<=ok.length;i1++){L.push([]);for(var j1=0;j1<=C.length;j1++)L[i1].push(0)}
        for(var i2=ok.length-1;i2>=0;i2--)for(var j2=C.length-1;j2>=0;j2--)
          L[i2][j2]=ok[i2]===C[j2].k?L[i2+1][j2+1]+1:Math.max(L[i2+1][j2],L[i2][j2+1]);
        var keepAt={},i3=0,j3=0;
        while(i3<ok.length&&j3<C.length){if(ok[i3]===C[j3].k){keepAt[C[j3].at]=1;i3++;j3++}
          else if(L[i3+1][j3]>=L[i3][j3+1])i3++;else j3++}
        T.a.slice().sort(function(x,y){return y.at-x.at}).forEach(function(x){
          if(!keepAt[x.at])text=text.slice(0,x.at)+text.slice(x.at+x.s.length)});
        T=inlScan(text);keep=[];j=0;
        var tk2=T.a.map(function(x){return x.k});
        for(var q3=0;q3<ok.length&&j<tk2.length;q3++)if(ok[q3]===tk2[j]){keep[q3]=T.a[j];j++}}
      var ins=[];  /* {pos (מקום בטקסט), s} */
      var Tp=T.p,n=O.a.length;
      function plOf(q){return keep[q]?keep[q].pl:null}
      for(var q2=0;q2<n;q2++){
        if(keep[q2])continue;
        var a=O.a[q2];
        /* הגבולות: אחרי העוגן הקודם ולפני הבא (בתווים הנקיים של הנוסח) */
        var lo=0,hi=Tp.length;
        for(var b=q2-1;b>=0;b--){var x=plOf(b);if(x!==null){lo=x;break}
          var y=ins.filter(function(z){return z.q===b})[0];if(y){lo=y.pl;break}}
        for(var c2=q2+1;c2<n;c2++){var x2=plOf(c2);if(x2!==null){hi=x2;break}}
        /* 26.11.2026: אותו קטע שבין הנעולים כמו בדף. עוגן "לימא ליה" שהנוסח החדש ניסח "יאמר לו" נשתל בניחוש
           אחרי [דף:לז:], והשומר חסם את כל ההצעה ("הכותרות, הדפים או המשניות אינם תואמים") */
        if(O.b.length===T.b.length){var sg=0;while(sg<O.b.length&&O.b[sg]<=a.pl)sg++;
          var sLo=sg>0?T.b[sg-1]:0,sHi=sg<T.b.length?Math.max(sLo,T.b[sg]-1):Tp.length;
          if(sLo>lo)lo=sLo;if(sHi<hi)hi=sHi;if(hi<lo)hi=lo}
        var ctx=O.p.slice(Math.max(0,a.pl-14),a.pl).replace(/^\S*\s/,'').replace(/\s+$/,'');
        var pl=-1;
        [ctx,ctx.slice(-7)].some(function(cx){
          if(cx.replace(/\s/g,'').length<3)return false;
          var f=Tp.indexOf(cx,lo);
          if(f>-1&&f+cx.length<=hi){pl=f+cx.length;return true}return false});
        var guess=pl<0;
        if(guess){
          var ratio=O.p.length?a.pl/O.p.length:0;
          pl=Math.max(lo,Math.min(hi,Math.round(ratio*Tp.length)));
          /* סוף מילה */
          while(pl<hi&&pl<Tp.length&&Tp[pl]!==' ')pl++;
          moved.push(a.k.replace(':',' '))}
        /* מקום בטקסט: אחרי התו הנקי האחרון שלפני pl, ואחרי סוגרי סימנים שצמודים לו */
        var pos;
        if(pl<=0)pos=T.i.length?T.i[0]:0;
        else{pos=T.i[pl-1]+1;while(pos<text.length&&text[pos]==='}')pos++;
          /* עוגן שעמד בפתח שורה (מספר משנה) - בפתח השורה הבאה, אחרי סימן הסגנון */
          if(a.ls){var nl=text.indexOf('\n',pos-1);if(nl>-1){pos=nl+1;
            var pf=/^(\((?:תשובה|רווח|מעוין|נושא|דה|רקע|נקודה)\)\s*)/.exec(text.slice(pos,pos+12));if(pf)pos+=pf[0].length}}}
        ins.push({q:q2,pl:pl,pos:pos,s:a.s})}
      ins.sort(function(x,y){return y.pos-x.pos||y.q-x.q});
      ins.forEach(function(z){text=text.slice(0,z.pos)+z.s+text.slice(z.pos)});
      return {text:text,moved:moved}}
    /* =========== מחיקת עיטור ליד כותרת (פרומפט 27, 8.11.2026) ===========
       הכרעת בעל הפרויקט: הכותרת עצמה היא החציצה, ולכן עיטור שצמוד לכותרת נושא או לכותרת ד"ה נמחק.
       [קבוע] נשאר נעול לכל דבר אחר. ההצעה כותבת במקום השורה [קבוע:<מזהה>] את השורה [מחק-עיטור:<מזהה>].
       hatzDel מוציא את שתיהן (מן המקור ומן ההצעה), וכל השאר (השומר, השחזור, ההחלה) עובד כרגיל.
       מי שמחיל מוחק את העיטור עצמו (hdel: אותו מנגנון כמו "מחק עיטור" בעורך - עד הוורד). */
    var HDEL_RE=/^\s*\[מחק-עיטור:(\d+)\]\s*$/;
    function hatzDel(orig,text){
      var ids=[],bad=[],seen={};
      var T=String(text||'').split('\n').filter(function(s){var m=HDEL_RE.exec(s);if(m){ids.push(+m[1]);return false}return true});
      if(!ids.length)return {orig:orig,text:text,ids:[],bad:[]};
      var O=String(orig||'').split('\n').filter(function(s){var m=/^\s*\[קבוע:(\d+)\]\s*$/.exec(s);if(m&&ids.indexOf(+m[1])>-1){seen[m[1]]=1;return false}return true});
      ids.forEach(function(id){if(!seen[id])bad.push(id)});
      return {orig:O.join('\n'),text:T.join('\n'),ids:ids,bad:bad}}
    /* האם השורה היא כותרת (נושא / ד"ה) */
    function isHeadLine(s){s=String(s||'').trim();return /^\((נושא|דה)\)/.test(s)||/^\[כותרת-(נושא|דה)/.test(s)||/^\{(נושא|דה):/.test(s)}
    /* העיטור צמוד לכותרת: השורה שמעליו או שמתחתיו (בדילוג על [מקור], [דף] וכותרות צד) היא כותרת.
       פרומפט 29 (9.11.2026, הכלל המקורי של בעל הפרויקט: "*** נמחק ליד כותרת משנה / ד"ה משנה / כותרת נושא"):
       כותרת לעניין זה = כותרת נושא, ד"ה, ד"ה משנה ({דה:} בפתח שורה), [משנה:..], שורת (משנה), תיבת משנה
       (השורה שמעל העיטור היא שורה בתוך תיבת המשנה), ופתיחת פרק (o.heads: מזהי [קבוע] של פתיחת פרק).
       העיטור בלבד נמחק - פתיחת פרק והדרן עצמם לעולם לא (נבדק אצל הקורא, לפי סוג היחידה). */
    function hatzNearHead(text,id,o){
      o=o||{};var L=String(text||'').split('\n'),i=-1,k,m,heads={};(o.heads||[]).forEach(function(h){heads[+h]=1});
      for(k=0;k<L.length;k++){m=HDEL_RE.exec(L[k])||/^\s*\[קבוע:(\d+)\]\s*$/.exec(L[k]);if(m&&+m[1]===+id){i=k;break}}
      if(i<0)return false;
      /* שורות שבתוך תיבת משנה: מ-[משנה] ועד האלמנט הנעול הבא (מלבד [מקור] ו-[דף]) */
      var inM=[],cur=false;L.forEach(function(s,j){var t=String(s).trim(),lk=LOCK_RE.exec(t);
        if(lk){if(lk[1]!=='מקור'&&lk[1]!=='דף')cur=lk[1]==='משנה';inM[j]=false;return}
        if(HDEL_RE.test(t)){cur=false;inM[j]=false;return}
        inM[j]=cur&&!!t&&!/^\[צד:/.test(t)});
      /* עיטור שכבר מוצע למחיקה, או עיטור סמוך (o.hatz), אינו חוצץ */
      var hz={};(o.hatz||[]).forEach(function(h){hz[+h]=1});
      var skip=function(s){if(!String(s).trim()||/^\s*\[(מקור|דף|צד)[:\]]/.test(s)||HDEL_RE.test(s))return true;var q=/^\s*\[קבוע:(\d+)\]\s*$/.exec(s);return !!(q&&hz[+q[1]])};
      /* כותרת נושא שבדף שמורה לעתים ככותרת צד ארוכה ([צד:המוכר שטר לחבירו]) - גם היא כותרת לעניין זה */
      var topic=function(s){var m=/^\s*\[צד:(.+)\]\s*$/.exec(s);if(!m)return false;var v=m[1].trim();return !/:$/.test(v)&&!/-$/.test(v)&&!/^[א-ת]{1,2}\.$/.test(v)&&v.split(/\s+/).length>=3};/* פרומפט 33: כותרת צד היא עד שתי מילים (8.11.2026), ולכן רק שלוש ומעלה היא כותרת נושא ששמורה בצד. קודם נחשבו "ואין להוכיח", "רבי לר"ש" לכותרות, והבודק דרש למחוק עיטור לידן (שבת מה.) */
      var head=function(s,j){s=String(s||'').trim();
        if(isHeadLine(s)||topic(s))return true;
        if(/^\[משנה[:\]]/.test(s)||/^\(משנה\)/.test(s))return true;
        if(/^(\((?:רווח|תשובה)\)\s*)?\{דה:/.test(s))return true;
        var q=/^\[קבוע:(\d+)\]$/.exec(s);if(q&&heads[+q[1]])return true;
        return j!==undefined&&!!inM[j]};
      for(k=i-1;k>=0;k--){if(head(L[k],k))return true;if(skip(L[k]))continue;break}
      for(k=i+1;k<L.length;k++){if(head(L[k]))return true;if(skip(L[k]))continue;return false}
      return false}
    /* =========== פרומפט 28 (9.11.2026): מקף התירוץ, דובר לכותרת צד, רווח לפני, ובודק הציות ===========
       כללי בעל הפרויקט, נאכפים בקוד ולא רק כתובים בהנחיה:
       א. מקף התירוץ: כותרת צד שפותחת במקף - [צד:-], [צד:- היינו], [צד:- א"ל:] - מסמנת לעין "כאן התירוץ".
          אינו נמחק ואינו משתנה (השומר חוסם), autofixTitles אינו נוגע בו, והמקף אינו נספר במגבלת שתי המילים.
       ב. שם אמורא שפותח שורה ({אם:X:}) - לכותרת צד, כשאין לשורה כותרת צד ואינה תיבת משנה או צלע במחלוקת
          בשורה אחת. ומילה או אות שנסמכות לשם (ו, ד, ל, "אומר", "אמר") - בתוך סגנון האמורא.
       ג. רווח לפני גופא / ת"ר / אמר מר (Ctrl+0), בכל המסכתות. */
    function isDashTitle(v){return /^\s*-(\s|$|[^\s-])/.test(plainI(v))}
    function dashKey(v){return plainI(v).replace(NIK,'').replace(/''/g,'"').replace(/\s+/g,' ').trim()}
    function dashTitles(text){return parse(text).filter(function(k){return k.t==='title'&&isDashTitle(k.v)}).map(function(k){return dashKey(k.v)})}
    function dashLost(orig,text){var b=dashTitles(text),out=[];
      dashTitles(orig).forEach(function(x){var i=b.indexOf(x);if(i<0)out.push(x);else b.splice(i,1)});
      /* כלל 30 (פרומפט 76, 22.11.2026): מקף בלי מילה שקיבל מילת סוג ("- אלא" / "- שאני" / "- מדובר" / "- כאן" / "- דחי" / "- חסורי")
         אינו מקף שאבד: המקף נשאר, ורק נוספה לו מילת הפעולה */
      return out.filter(function(x){if(plainI(x).trim()!=='-')return true;
        var j=b.findIndex(function(y){return R76_DASH.test(plainI(y).trim())&&dashTitles(orig).indexOf(y)<0});
        if(j<0)return true;b.splice(j,1);return false})}
    var R76_DASH=/^-\s*(?:אלא|שאני|מדובר|כאן|דחי|חסורי)$/;
    /* מילת קושיה בכותרת צד: אחריה, שורת תירוץ בלי כותרת - מקף תירוץ */
    var KUSH_RE=/^(ו?יקשה|ו?קשה|ו?קשיא|ו?הא|והרי|מיתיבי|איתיביה|איתיבי|ורמינהי|רמינהי|ו?אם תאמר|ו?אם תימא|ו?א"ת|ו?אין לומר|ו?דילמא|ו?ממאי|ו?מנא ליה|ו?מנלן|ותיקשי|ותקשי|ולימא|ולמה)(?=[\s:?!]|$)/;
    function isKushTitle(v){var p=plainI(v).replace(NIK,'').replace(/^\s*[א-י]\.\s*/,'').trim();return KUSH_RE.test(p)}
    /* ---- ב1: אות ומילה נסמכות לשם - בתוך הסגנון ---- */
    var SAY_RE=/^(\s*)(אומר|אומרים|אמר|אמרו|אמרי|א"ל|אמר לו|אומרת)(\s*:)?/;
    function amAttach(v){
      var s=String(v),ch=0;
      /* ו{אם:ר"מ} -> {אם:ור"מ} : אות חיבור (ו, ד, ל, כ, ש, מ, ב, וד, ול) צמודה לפני הסגנון */
      s=s.replace(/(^|[\s(\[])((?:ו|ד|ל|כ|ש|מ|ב|וד|ול|וכ|דל)){אם:/g,function(x,a,b){ch++;return a+'{אם:'+b});
      /* {אם:ר"מ} אומר: -> {אם:ר"מ אומר:} */
      s=s.replace(/\{אם:([^{}]*?)\}([ \t]*)(אומר|אומרים|אמר|אמרו|אמרי|אומרת)(\s*:)/g,function(x,n,sp,w,c){ch++;return '{אם:'+n.replace(/:\s*$/,'')+' '+w+':}'});
      return {v:s,ch:ch}}
    /* ---- ב2: {אם:X:} בפתח שורה -> [צד:X:] ---- */
    /* פרומפט 97: צירוף דובר לכותרת צד קיימת. מחזיר את שורת הכותרת החדשה או null. מקף ואות מספור אינם נספרים;
       עד שתי מילים, שלוש רק כשהראשונה מילת קישור. (אותו כלל בצד המכני: tools/speaker_to_side.py) */
    var SIDE_LINK=/^(והא|ת"ש|והך|והרי|שהרי|מיתיבי|איתיביה|ורמינהו|והתניא|והתנן|ותניא|ותנן|וקשה|ויקשה|קשה|והקשה|ותירץ|ועוד|וכן|אלא|שאני)$/;
    function sideMerge(prevLine,nm){
      var m=/^\[צד:([^\]]*)\]\s*$/.exec(prevLine);if(!m)return null;
      var t=m[1].trim(),dash='',num='';
      if(/^[-־–]/.test(t)){dash='-';t=t.replace(/^[-־–]\s*/,'')}
      var nu=/^([א-י]\.)\s*/.exec(t);if(nu){num=nu[1];t=t.slice(nu[0].length)}
      t=t.replace(/:\s*$/,'').trim();
      var aw=t?t.split(/\s+/):[];if(aw.length>1)return null;
      var x=nm.replace(/:\s*$/,'').trim(),xw=x.split(/\s+/).filter(Boolean);
      if(!/:\s*$/.test(nm)||!xw.length||xw.length>2||/^[א-י]\./.test(x))return null;
      var tot=aw.length+xw.length;if(tot>3||(tot===3&&!SIDE_LINK.test(aw[0]||'')))return null;
      return '[צד:'+[dash,num,aw.concat(xw).join(' ')].filter(Boolean).join(' ')+':]'}
    function speakerOut(text){
      var P=String(text||'').replace(/\r/g,'').split('\n'),out=[],notes=[],inM=false;
      for(var i=0;i<P.length;i++){
        var raw=P[i],s=raw.trim(),lk=LOCK_RE.exec(s);
        if(lk){if(lk[1]!=='מקור'&&lk[1]!=='דף')inM=lk[1]==='משנה';out.push(raw);continue}
        if(/^\[צד:/.test(s)||inM){out.push(raw);continue}
        var sty=/^\((תשובה|רווח|מעוין|נושא|דה|רקע|נקודה|משנה)\)\s*/.exec(s);
        if(sty&&sty[1]!=='רווח'&&sty[1]!=='תשובה'){out.push(raw);continue}
        var body=sty?s.slice(sty[0].length):s,num=(/^[א-י]\.\s+/.exec(body)||[''])[0];body=body.slice(num.length);
        var m=/^\{אם:([^{}]+)\}\s*/.exec(body);
        /* 9.11: שורה ממוספרת (א. ב.) - המספר נשאר בגוף, ולכן גם הדובר נשאר (אחרת "ב." עובר לצד ו"א." נשאר בגוף) */
        if(!m||num){out.push(raw);continue}
        var nm=m[1].trim(),rest=body.slice(m[0].length);
        /* פרומפט 97: כותרת צד קצרה מעל - הדובר (גם נוסחת ייחוס: דתנן, דתניא, נאמר) מצטרף אליה */
        var prev0=out.length?out[out.length-1].trim():'',mg0=/^\[צד:/.test(prev0)&&!/\{אם:[^{}]*:\}/.test(rest)&&plainI(rest).replace(NIK,'').trim().length>=20?sideMerge(prev0,nm):null;
        if(mg0){out[out.length-1]=mg0;out.push((sty?sty[0]:'')+rest);notes.push('דובר הצטרף לכותרת הצד: '+plainI(nm));continue}
        /* רק דובר שאומר (נקודתיים), עד שלוש מילים, ושאחריו יש תוכן */
        /* (שורה קצרה מאוד - צלע של מחלוקת או תשובה בת מילים ספורות - נשארת בשורה, כדי שלא תיוותר שורה בת מילה) */
        /* רק שם חכם (לא "ושמא תאמר", לא "א"ל" לבדו), ולא סימון שכבר נושא מקף או מספור בתוך הסגנון */
        if(/^[-\s]|^[א-י]\./.test(nm)||!isNameW(twWords(nm)[0]||'')){out.push(raw);continue}
        if(!/:$/.test(nm)||twWords(nm).length>2||plainI(rest).replace(NIK,'').trim().length<20){out.push(raw);continue}
        /* צלע במחלוקת שכולה בשורה אחת ("לב"ש: ... וב"ה: ...") - נשארת בשורה (כלל 8 וכלל 17ג) */
        if(/\{אם:[^{}]*:\}/.test(rest)){out.push(raw);continue}
        var prev=out.length?out[out.length-1].trim():'';
        /* פרומפט 97 (25.11.2026): כשכבר יש כותרת צד קצרה (מקף, מילת קישור אחת, אות מספור) - הדובר מצטרף אליה
           ("[צד:והא]" + "{אם:דתנן:} ..." = "[צד:והא דתנן:]"). עד כאן הדילוג כאן היה הכשל: הכלל לא חל על שורה שיש לה כותרת. */
        if(/^\[צד:/.test(prev)){var mg=sideMerge(prev,nm);if(mg){out[out.length-1]=mg;out.push((sty?sty[0]:'')+rest);notes.push('דובר הצטרף לכותרת הצד: '+plainI(nm))}else out.push(raw);continue}
        /* "ר"מ אומר:" -> [צד:ר"מ:] (מה שבכותרת אינו חוזר, ו"אומר" מיותר כשהשם בכותרת) */
        var nm2=nm.replace(/\s+(אומר|אומרים|אמר|אמרו|אמרי|אומרת)\s*:$/,':');
        out.push('[צד:'+(num?num.trim()+' ':'')+nm2+']');
        out.push((sty?sty[0]:'')+rest);
        notes.push('דובר לכותרת צד: '+plainI(nm))}
      return {text:out.join('\n'),notes:notes}}
    /* ---- ג: רווח לפני גופא / ת"ר / אמר מר ---- */
    var SPACE_RE=/^(ו?גופא|ת"ר|תנו רבנן|ו?אמר מר|א"מ)(?=[\s:.,]|$)/;
    function spaceFix(text){
      var P=String(text||'').replace(/\r/g,'').split('\n'),notes=[];
      for(var i=0;i<P.length;i++){
        var s=P[i].trim();if(!s||/^[\[(]/.test(s)&&!/^\[צד:/.test(s))continue;
        var trig=false,j=i;
        if(/^\[צד:/.test(s)){var tv=plainI(/^\[צד:(.*)\]$/.exec(s)[1]).replace(NIK,'').replace(/''/g,'"').trim();if(!SPACE_RE.test(tv))continue;
          j=i+1;while(j<P.length&&/^\[צד:/.test(P[j].trim()))j++;if(j>=P.length)continue;trig=true}
        else{var lv=plainI(s).replace(NIK,'').replace(/''/g,'"').trim();if(!SPACE_RE.test(lv))continue;
          /* שורה שקודמת לה כותרת צד: הכותרת היא העוגן, ושורה זו ממשיכה */
          if(i>0&&/^\[צד:/.test(P[i-1].trim()))continue;trig=true}
        if(!trig)continue;
        var L=P[j].trim();if(!L||/^\[/.test(L)||/^\(/.test(L))continue;
        /* מיד אחרי כותרת נושא / ד"ה / משנה / דף - הכותרת כבר מבדילה */
        var k=(j===i?i:i)-1;while(k>=0&&/^\[(צד|מקור)[:\]]/.test(P[k].trim()))k--;
        if(k<0)continue;
        var pk=P[k].trim();if(isHeadLine(pk)||/^\[(משנה|גמרא|דף|כותרת-|קבוע)/.test(pk))continue;
        P[j]='(רווח) '+P[j].replace(/^\s+/,'');notes.push('רווח לפני: '+plainI(L).slice(0,30))}
      return {text:P.join('\n'),notes:notes}}
    /* ---- פרומפט 53 (17.11.2026): שורה שאוחדה - נושאת שתי שורות או יותר של המקור (כל אחת לפחות 60% ממילותיה בה),
       ואורכה עובר את LINE_BIG. מחזיר [{p,n}] */
    function mergedLong(origText,newText){
      var O=rows(origText).filter(function(r){return r.k==='line'}).map(function(r){return qnorm(r.p).split(' ').filter(function(w){return w.length>1})}).filter(function(a){return a.length>=2}),out=[];
      rows(newText).forEach(function(r){if(r.k!=='line')return;var n=lineLen(r.v);if(n<=LINE_BIG)return;
        var bag={};qnorm(r.p).split(' ').forEach(function(w){bag[w]=(bag[w]||0)+1});
        var hit=O.filter(function(a){var b={},k=0;a.forEach(function(w){if((bag[w]||0)>(b[w]||0)){b[w]=(b[w]||0)+1;k++}});return k>=0.6*a.length}).length;
        if(hit>=2)out.push({p:r.p,n:n})});
      return out}
    /* ---- פרומפט 53 (17.11.2026), כלל 24: סימן המעוין. רצף של שלוש פסקאות קצרות או יותר (כל אחת עד שורה וחצי
       מודפסת, MU_MAX), שכל אחת פותחת ב-(רווח) - הראשונה נשארת (רווח), והשאר (מעוין): בלי רווח בתוך הרצף, וסמליל
       מעוין במסילה. פסקה ברצף שיש לה כותרת צד - הכותרת במקומה ובלי מעוין (ה-(רווח) שלה בלבד יורד). orig: הנוסח
       שלפני ההרצה - רצף שכולו כבר היה בו כמות שהוא (עריכה של המחבר) אינו נוגעים בו. רק בהרצות חדשות. */
    function meuyanFix(text,orig){
      var P=String(text||'').replace(/\r/g,'').split('\n'),notes=[],had={};
      if(orig!==undefined)String(orig||'').split('\n').forEach(function(l){had[l.trim()]=1});
      var inM=false,run=[];
      function flush(){
        if(run.length>=3&&(orig===undefined||run.some(function(x){return !had[P[x.i].trim()]}))){
          run.slice(1).forEach(function(x){
            P[x.i]=P[x.i].replace(/^(\s*)\(רווח\)\s*/,x.t?'$1':'$1(מעוין) ')});
          notes.push('מעוין: '+(run.length-1)+' פסקאות קצרות ברצף בלי רווח ביניהן ('+plainI(P[run[0].i].replace(/^\s*\(רווח\)\s*/,'')).slice(0,24)+'...)')}
        run=[]}
      for(var i=0;i<P.length;i++){
        var s=P[i].trim();if(!s)continue;
        var lk=LOCK_RE.exec(s);
        if(lk){if(lk[1]==='מקור')continue;flush();inM=lk[1]==='משנה';continue}
        if(/^\[צד:/.test(s)){continue}
        var m=/^\(רווח\)\s*/.exec(s);
        /* שורת המשך (בלי סימן, בלי כותרת צד) צמודה לחבר האחרון ברצף: חלק מאותה פסקה. האורך מצטבר, ופסקה
           שעברה שורה וחצי יוצאת מן הרצף */
        if(!m&&!inM&&run.length&&run[run.length-1].e===i-1&&!/^\(/.test(s)){var lr=run[run.length-1];lr.n+=lineLen(s)+1;lr.e=i;
          if(lr.n>MU_MAX){run.pop();flush()}continue}
        if(!m||inM){flush();continue}
        var t=i>0&&/^\[צד:/.test(P[i-1].trim());
        var n0=lineLen(s.slice(m[0].length));
        if(n0>MU_MAX){flush();continue}
        /* הפסקה הקודמת ברצף חייבת להיות צמודה: רק כותרות צד (של הפסקה הזו) ביניהן */
        if(run.length){var j=i-1;while(j>run[run.length-1].e&&/^\[צד:/.test(P[j].trim()))j--;if(j!==run[run.length-1].e)flush()}
        run.push({i:i,t:t,e:i,n:n0})}
      flush();
      /* (מעוין) בשורה שיש לה כותרת צד: הכותרת במקום המעוין */
      for(var q=1;q<P.length;q++)if(/^\s*\(מעוין\)/.test(P[q])&&/^\[צד:/.test(P[q-1].trim())&&(orig===undefined||!had[P[q].trim()])){P[q]=P[q].replace(/^(\s*)\(מעוין\)\s*/,'$1');notes.push('מעוין: פסקה עם כותרת צד - בלי מעוין')}
      return {text:P.join('\n'),notes:notes}}
    /* כל התיקונים הצורניים יחד (put של המשימה, ובשרת אחרי המודל) - אינם משנים מילה בנוסח */
    function autofixForm(text,o){
      var notes=[],P=String(text||'').split('\n').map(function(l){
        var s=l,sty=/^(\((?:תשובה|רווח|מעוין|נושא|דה|רקע|נקודה|משנה)\)\s*)/.exec(s),pre=sty?sty[1]:'';
        var tm=/^(\[צד:)(.*)(\])$/.exec(s.trim());
        if(tm){var a0=amAttach(tm[2]);if(a0.ch){notes.push('אות או מילה נסמכת לשם - בסגנון האמורא');return tm[1]+a0.v+tm[3]}return l}
        if(/^\[/.test(s.trim()))return l;
        var a=amAttach(s.slice(pre.length));if(a.ch){notes.push('אות או מילה נסמכת לשם - בסגנון האמורא');return pre+a.v}return l});
      var t=P.join('\n'),so=speakerOut(t);t=so.text;notes=notes.concat(so.notes);
      var sf=spaceFix(t);t=sf.text;notes=notes.concat(sf.notes);
      /* פרומפט 53: המעוין - רק כשהקורא מוסר את הנוסח שלפני ההרצה (הרצת סכם חדשה), לא בסבב צורה על נוסח חי */
      if(o&&o.orig!==undefined){var mf=meuyanFix(t,o.orig);t=mf.text;notes=notes.concat(mf.notes)}
      var seen={};notes=notes.filter(function(x){if(seen[x])return false;seen[x]=1;return true});
      return {text:t,notes:notes,changed:t!==String(text||'')}}
    /* ---- בודק הציות (בלי מודל). o: {hatz:[מזהי עיטור בקטע], dropDash:[], final:true} ----
       errs - put נעצר; warns - נרשמות לפריט; stat - לשורת הסיכום של הפרק */
    function boldBag(text){var b=[];rows(text).forEach(function(r){spans(r.v,'ב').forEach(function(x){b.push(qnorm(plainI(x.v)))})});return b.filter(Boolean)}
    function mishnaBlocks(text){
      var B=[],cur=null;parse(text).forEach(function(k){
        if(k.t==='lock'){if(k.kind==='מקור'||k.kind==='דף')return;
          if(k.kind==='משנה'){if(cur)cur.closed=true;cur={lines:[],closed:false};B.push(cur);return}
          if(cur){cur.closed=true;cur=null}return}
        if(cur&&k.t==='line')cur.lines.push(k.v)});
      return B.filter(function(b){return b.lines.length})}
    function comply(origText,newText,o){
      o=o||{};var E=[],W=[],st={bold:0,space:0,dash:0,side:0,hatz:(o.hatzDel||0)};
      /* 1. כל משנה (שנסגרה בקטע) - יש בה הדגשת עיקר */
      mishnaBlocks(newText).forEach(function(b){var has=b.lines.some(function(v){return v.indexOf('{ב:')>-1||v.indexOf('{נש:')>-1});/* 9.11: בסוכה עיקר המשנה מסומן כנושא משנה {נש:} - גם הוא הדגשה */
        if(has)st.bold+=b.lines.reduce(function(n,v){return n+spans(v,'ב').length},0);
        else if(b.closed)E.push('משנה בלי הדגשת עיקר: '+plainI(b.lines[0]).slice(0,40)+' - להדגיש {ב:...} 2-5 מילים מלשון המשנה, לכל דין העיקר שלו');
        else W.push('משנה בלי הדגשת עיקר (נמשכת לקטע הבא): '+plainI(b.lines[0]).slice(0,40))});
      /* 2. הדגשה שהייתה במקור לא נעלמה - שורה מול שורה: השורה המקורית עדיין בנוסח (רוב מילותיה), המילים המודגשות בה,
         אבל בלי ההדגשה - אובדן צורה ודאי וחוסם. מילים שנוסחו מחדש - אזהרה בלבד (מערך הזהב, בבא בתרא ה) */
      var ch=(o.changes||[]).join(' '),NR=rows(newText).map(function(r){return {w:qnorm(r.p).split(' '),b:spans(r.v,'ב').map(function(x){return qnorm(plainI(x.v))})}});
      var gone=[],soft=[];
      rows(origText).forEach(function(r){var bs=spans(r.v,'ב').map(function(x){return qnorm(plainI(x.v))}).filter(function(x){return x.length>=3});if(!bs.length)return;
        var ow=qnorm(r.p).split(' '),best=null,bs2=0;
        /* פרומפט 29: בשוויון - השורה הקרובה באורכה (שורת משנה ארוכה שמכילה את כל המילים אינה "אותה שורה") */
        NR.forEach(function(n){var hit=ow.filter(function(w){return n.w.indexOf(w)>-1}).length/ow.length;
          if(hit>bs2||hit===bs2&&best&&Math.abs(n.w.length-ow.length)<Math.abs(best.w.length-ow.length)){bs2=hit;best=n}});
        bs.forEach(function(x){if(ch.indexOf('הדגשה')>-1&&qnorm(ch).indexOf(x)>-1)return;
          if(best&&bs2>=0.75){if(best.b.some(function(y){return y.indexOf(x)>-1||x.indexOf(y)>-1&&y.length>=3}))return;
            if((' '+best.w.join(' ')+' ').indexOf(' '+x+' ')>-1){gone.push(x);return}}
          soft.push(x)})});
      if(soft.length)W.push('הדגשה מן המקור שנוסחה מחדש בלי הדגשה: '+soft.slice(0,4).join(', '));
      if(gone.length)E.push('הדגשה שהייתה במקור נעלמה: '+gone.slice(0,4).join(', ')+' - להחזיר {ב:...}, או לרשום ב-changes "הוסרה הדגשה: ..." אם השורה נמחקה ביודעין');
      /* פרומפט 29 (9.11.2026): במשימה (o.strict) - עיטור, רווח, מקף תירוץ, שורה אלמנה, כותרת צד ארוכה וראשי תיבות
         שנפתחו בלי מקום - חוסמים: put נעצר עד שמתוקן. בשרת ובסבבים ישנים - כמו קודם (אזהרה) */
      var X=o.strict?E:W;
      /* 3. עיטור צמוד לכותרת (כולל משנה ופתיחת פרק) שלא הוצע למחיקה */
      (o.hatz||[]).forEach(function(id){
        if(String(newText).indexOf('[קבוע:'+id+']')>-1&&hatzNearHead([o.before||'',newText,o.after||''].join('\n'),id,{heads:o.heads,hatz:o.hatz}))X.push('עיטור '+id+' צמוד לכותרת / משנה - להציע [מחק-עיטור:'+id+'] במקום [קבוע:'+id+']')});
      /* 4. רווחים - לכל קטע: לפני גופא / ת"ר / אמר מר, ובפתיחת יחידה בלי כותרת (o.unitOpen: כמה כאלה בקטע) */
      var R=parse(newText);st.space=R.filter(function(k){return k.t==='line'&&k.sty==='sp'}).length;
      var sf=spaceFix(newText);sf.notes.forEach(function(x){X.push('חסר '+x)});
      if(o.strict&&(o.unitOpen||0)>0&&!st.space)E.push('בקטע אין אף (רווח), ויש בו '+o.unitOpen+' פתיחות יחידה בלי כותרת - (רווח) בראש כל יחידה חדשה בלי כותרת');
      /* 5. מקף תירוץ: שורת קושיה בכותרת צד, והשורה שאחריה בלי כותרת. פטור רק בנימוק ב-keep */
      st.dash=dashTitles(newText).length;
      for(var i=0;i<R.length;i++){if(R[i].t!=='title'||!isKushTitle(R[i].v))continue;
        var j=i;while(j+1<R.length&&R[j+1].t==='title')j++;
        var a=R[j+1],b=R[j+2];if(!a||a.t!=='line'||!b||b.t!=='line'||b.sty==='nose')continue;
        /* פרומפט 29: המשך הקושיה אינו התירוץ - שורה אחרי שורה שנגמרת בנקודתיים או בפסיק, או שפותחת בציטוט.
           התירוץ = השורה הראשונה שאינה המשך; אם היא בסגנון (תשובה) או (רווח), או שיש לפניה כותרת - כבר מסומן */
        var q=j+2,cont=function(p,c){var pp=plainI(p.v).trim(),cc=plainI(c.v).trim();return /[:,]$/.test(pp)||/^['"]/.test(cc)};
        while(q<R.length&&R[q].t==='line'&&R[q].sty!=='in'&&R[q].sty!=='nose'&&cont(R[q-1],R[q]))q++;
        b=R[q];if(!b||b.t!=='line'||b.sty==='in'||b.sty==='nose'||b.sty==='sp')continue;
        if(o.strict&&keepOk(o.keep,b.v))continue;
        X.push('מקף תירוץ חסר? אחרי "'+plainI(R[i].v).slice(0,20)+'" השורה "'+plainI(b.v).slice(0,30)+'" בלי כותרת - [צד:-] לפניה אם היא התירוץ'+(o.strict?', ואם אינה תשובה - נימוק בשורה אחת ב-keep שפותח במילים "'+keyW(b.v)+'"':''))}
      /* 6. שורה אלמנה - בגוף בלבד (תיבת משנה וכותרות בגודל אחר) */
      /* חוסם רק בשורה שהכותב כתב או שינה, ורק כשהאלמנה ודאית (גם ברוחב שורה של 3 תווים פחות או יותר - השורה
         המודפסת היא אומדן). שורה שלא נגעו בה - אזהרה בלבד מן השומר (check): היא אושרה בעבר כפי שהיא */
      if(o.strict){var oL={};rows(origText).forEach(function(r){if(r.k==='line')oL[qnorm(r.p)]=1});
        widows(newText,true).forEach(function(x){if(!oL[qnorm(x.p)])E.push('שורה אלמנה ('+x.last+') בשורה "'+x.p.slice(0,30)+'" - להדק או לשבור מוקדם')})}
      /* 7. כותרת צד של יותר משתי מילים (מקף התירוץ והמספור אינם נספרים) - כותרת חדשה או ששונתה. כותרת שלא נגעו בה
         (כותרת נושא ששמורה ככותרת צד, שם שאושר) - אזהרה מ-titleIssues */
      var oT={};parse(origText).forEach(function(k){if(k.t==='title'){var x=dashKey(k.v);oT[x]=(oT[x]||0)+1}});
      if(o.strict)R.forEach(function(k){if(k.t!=='title'||isDashTitle(k.v))return;var p=plainI(k.v).replace(/\s+/g,' ').trim(),x=dashKey(k.v);
        if(oT[x]){oT[x]--;return}
        if(twWords(p).length>2)E.push('כותרת צד של '+twWords(p).length+' מילים (עד שתיים): "'+p.slice(0,40)+'" - שם בראשי תיבות, בלי "אמר", או נושא לשורת (נושא) מעל');});
      /* 8. ראשי תיבות של שמות שנפתחו (הכרעת בעל הפרויקט 9.11.2026) */
      abbrOpen(origText,newText).forEach(function(x){
        if(x.bad)X.push('ראשי תיבות נפתחו ('+x.abbr+' - '+x.full+'): '+x.bad+' - להחזיר את ראשי התיבות');
        else if(!(o.changes||[]).some(function(c){return String(c).indexOf(x.abbr)>-1}))W.push('ראשי תיבות נפתחו בלי סיבה רשומה ('+x.abbr+' - '+x.full+') - רק כשהקיצור מתחלף באותו דף, ולרשום זאת ב-changes');
        st.abbr=(st.abbr||0)+1});
      /* 9. מלל מיותר - אזהרה בלבד (פרומפט 26: מובנות לפני הידוק) */
      wordy(newText).forEach(function(x){W.push('מלל מיותר? '+x)});
      /* כותרות צד חדשות, וכותרות נושא חדשות */
      var ot={};parse(origText).forEach(function(k){if(k.t==='title'){var x=dashKey(k.v);ot[x]=(ot[x]||0)+1}});
      parse(newText).forEach(function(k){if(k.t!=='title')return;var x=dashKey(k.v);if(ot[x])ot[x]--;else st.side++});
      var on={};parse(origText).forEach(function(k){if(k.t==='line'&&k.sty==='nose'){var x=dashKey(k.v);on[x]=(on[x]||0)+1}});
      st.nose=0;R.forEach(function(k){if(k.t!=='line'||k.sty!=='nose')return;var x=dashKey(k.v);if(on[x])on[x]--;else st.nose++});
      /* אורך הגוף לפני ואחרי (לכרטיס הציון) */
      var bl=function(t){return plainI(parse(t).filter(function(k){return k.t!=='lock'}).map(function(k){return k.v}).join(' ')).replace(NIK,'').replace(/\s+/g,'').length};
      st.lenA=bl(origText);st.lenB=bl(newText);
      /* דובר בפתח שורה שנשאר בשורה */
      var so=speakerOut(newText);so.notes.forEach(function(x){W.push(x.replace('דובר לכותרת צד','דובר בפתח שורה - לכותרת צד'))});
      /* 10-13. פרומפט 33 (12.11.2026): כללים שהמנהל תיקן ביד יותר מפעם אחת - במשימה (strict) חוסמים */
      obey(newText,o).forEach(function(x){if(x[0]==='~')W.push(x.slice(1));else (o.strict?E:W).push(x)});
      return {errs:E,warns:W,stat:st}}
    /* =========== פרומפט 33 (12.11.2026): "סכם חייב לציית" ===========
       הכרעת בעל הפרויקט: "הרבה דברים הוא לא ביצע. לא מחיקת עיטורים. לא סוגרים הסבר וכו'". כל כלל שהמנהל תיקן ביד
       יותר מפעם אחת ושאפשר לבדוק בקוד - בדיקה שעוצרת את put (לא אזהרה). פטור: נימוק בשורה אחת ב-keep שפותח
       בשלוש המילים הראשונות של השורה (כמו מקף התירוץ). נבדק על כל שורות הקטע, גם שלא נגעו בהן: זה מה שהמנהל מתקן.
       לא בתיבת המשנה (לשון המשנה), לא ב-{כב:} (לשון הגמרא) ולא ב-{פס:}. */
    /* מילים ארמיות שהמנהל החליף ביד שוב ושוב (docs/sakem-lessons.md, 10.11-12.11.2026). המפתח - בלי גרשיים */
    /* פרומפט 109 (1.12.2026, איחוד ספר הכללים): דא"כ -> א"כ (מיכאל 20.11; "שא"כ" רק כשנסמך), והך - רק בצורת הגדרה 37,
       ת"כ -> "תניא כפלוני:" (כלל 29; "וכפלוני שנינו" בוטל). ראו docs/sakem-סתירות.md ס3, ס4, ס17 */
    var OBEY_ARAM={'אפי':"אף",'ואפי':"ואף",'ואל"ה':'אבל בלא זה','דאל"ה':'שאל"כ','דא"כ':'א"כ (שא"כ כשנסמך)','ל"ל':'למה לי','שרי':'מותר',
      'דשרי':'שמותר','דשרו':'שמתירים','ה"מ':'ודווקא','פליג':'חלק','פליגי':'חלקו','פלוגתא':'מחלוקת',
'הך':'זו / "הך שאמר..."','והך':'[צד:והך:] רק בשורת קושיה ותירוץ (הגדרה 37); אחרת וקשה / ויקשה / ת"ש / תנן-תניא (כ6)','דיקא':'מדויק','ואזדא':'ו-<שם> לשיטתו',
      'ס"ל':'סבר','דקפיד':'שמקפיד','קפיד':'מקפיד','לאיתויי':'לרבות','איפכא':'להיפך',
      'כוותיה':'כמותו','תלינן':'תולים','חדא':'אחת','ת"כ':'תניא כפלוני:',
      'וסכינא':'וסכין','דמותר':'שמותר','דאסור':'שאסור','ואע"ג':'ואף ש','דאע"ג':'שאף ש','אע"פ':'אף ש','ואע"פ':'ואף ש'};
    var OBEY_DIN=/^(?:מותר|מותרת|מותרים|מותרות|אסור|אסורה|אסורים|אסורות|חייב|חייבת|חייבים|פטור|פטורה|פטורים|כשר|כשרה|כשרים|פסול|פסולה|פסולים|טמא|טמאה|טמאים|טהור|טהורה|טהורים)$/;
    var OBEY_NODASH=/^(?:לא|אינו|אינה|אינם|אין|הרי|היה|היתה|יהא|יהיה|יהיו|זה|זו|הוא|היא|הם|כן|גם|נמי|אף|ואף|נעשה|נעשית|ונעשה|יהו|להיות|יש|ויש|שיהא|שיהיה|עדיין|עוד|כבר|עצמו|ודאי|בודאי|מדאורייתא|מדרבנן|דאורייתא|מה|ומה|הכל|דבר|לכו"ע|לכתחלה|לכתחילה|בדיעבד|רק|אלא|שוב|כולו|כולן|כולם|נמצא|ונמצא)$/;
    function obeyBody(v){var x=cutSp(v,spans(v,'כב'));x=cutSp(x,spans(x,'פס'));return x}
    /* =========== פרומפט 69 (19.11.2026): שם תנא בתוך תיבת המשנה - בסגנון אמורא {אם:...} ===========
       docs/sakem-lessons.md ("בתוך משנה: ... שם התנא ו'אומר:' - בסגנון אמורא גם בתוך ההדגשה"), כלל 4 ב-sakem_prompt.js.
       בתענית נשארו 16 שמות כאלה ("רבי יוסי: לפניו ואחריו אסור", "רשב"ג: ישנה", "ולא הודו לו חכמים"), כי הבודק לא ראה אותם.
       tannaScan(v) - שמות התנאים בשורה שאינם בתוך {אם:} / {פס:} / {הס:} / {כב:} / {דה:} / {מפ:}. שם בתוך {ב:} / {נש:} נמנה
       (בסגנון אמורא גם בתוך ההדגשה). {מש:X} (סגנון "משנה" של הוורד) שכולו שם, או תיאור דובר שנגמר בנקודתיים - הסגנון מוחלף.
       מחזיר [{kind:'ms'|'plain', a, b, name, sure, why}]: a-b - המקום בשורה (ב-ms: הסוגריים {מש:...} כולם; ב-plain:
       אותיות החיבור, השם, "אומר" והנקודתיים). sure=false - ספק (ר"ח כסליו הוא ראש חודש, ב"ה בלי נקודתיים, שם באמצע
       {מש:} ארוך): אינו נעטף ואינו חוסם, רק מדווח. */
    var TQ='["״]';
    var TANNA_ABBR='ר'+TQ+'[אעימשגטחנזה]|רי'+TQ+'[הבחטו]|רש'+TQ+'[אגי]|רשב'+TQ+'[גאי]|ראב'+TQ+'[עיצד]|ריב'+TQ+'[זבנקלא]|ב'+TQ+'[שה]|ת'+TQ+'ק|חכ'+TQ+'א';
    var TANNA_FULL="(?:רבי|רבן|ר')\\s[א-ת]{2,}(?:\\s(?:בן|ברבי|בר)\\s[א-ת]{2,})*(?:\\s(?:הגלילי|הכהן|הזקן|הקטן|הבבלי|המדי|התימני|הסגן))?";
    var TANNA_LIST='שמעון התימני|שמעון בן שטח|חוני המעגל|נחום המדי|בן עזאי|בן זומא|בן בג בג|חכמים';
    var TANNA_RE=new RegExp('(^|[^א-ת"״\'])((?:ו|ול|ל|וכ|כ|ד|וד|ש|וש|מ|ומ)?)('+TANNA_FULL+'|'+TANNA_LIST+'|'+TANNA_ABBR+')(?![א-ת"״\'])','g');
    /* קיצור שיש לו פירוש אחר (ראש חודש, ראש השנה, בית הלל / ברוך הוא): שם רק כשאחריו נקודתיים או "אומר" */
    var TANNA_AMB=/^(?:ר["״][חה]|ב["״][שה])$/;
    var TANNA_MONTH=/^\s*(?:ניסן|אייר|סיון|סיוון|תמוז|אב|אלול|תשרי|מרחשון|מרחשוון|חשון|חשוון|כסליו|כסלו|טבת|שבט|אדר|השנה)(?![א-ת])/;
    var TANNA_OK_IN={'ב':1,'נש':1,'+':1,'!':1};
    function tagRuns(v){var s=String(v||''),runs=[],st=[],i=0,a=0,flush=function(e){if(e>a)runs.push({a:a,b:e,st:st.slice()})};
      while(i<s.length){var c=s[i];
        if(c==='{'){if(s.substr(i,5)==='{טאב}'||s.substr(i,5)==='{ריק}'){flush(i);i+=5;a=i;continue}
          var m=/^\{([^{}:\s]{1,4}):/.exec(s.slice(i,i+8));if(m){flush(i);st.push(m[1]);i+=m[0].length;a=i;continue}}
        if(c==='}'&&st.length){flush(i);st.pop();i++;a=i;continue}
        i++}
      flush(i);return runs}
    function stackAt(s,pos){var st=[],i=0;while(i<pos&&i<s.length){var c=s[i];
        if(c==='{'){if(s.substr(i,5)==='{טאב}'||s.substr(i,5)==='{ריק}'){i+=5;continue}var m=/^\{([^{}:\s]{1,4}):/.exec(s.slice(i,i+8));if(m){st.push(m[1]);i+=m[0].length;continue}}
        if(c==='}'&&st.length)st.pop();i++}
      return st}
    function tannaScan(v){
      var s=String(v||''),out=[],R=tagRuns(s);
      /* א. {מש:X} בראש הקינון */
      var msTop=spans(s,'מש').filter(function(x){return !stackAt(s,x.a).length});
      msTop.forEach(function(x){var px=plainI(x.v),t=px.replace(/\s+/g,' ').trim(),hits=[],m;TANNA_RE.lastIndex=0;
        while((m=TANNA_RE.exec(t)))hits.push(m[3]);
        if(!hits.length)return;
        var only=new RegExp('^((?:ו|ול|ל|וכ|כ|ד|וד|ש|וש|מ|ומ)?)('+TANNA_FULL+'|'+TANNA_LIST+'|'+TANNA_ABBR+')(?:\\s(?:אומר|אומרים|אומרת))?\\s*(:)?\\s*([.,])?$').exec(t);
        var amb=hits.every(function(h){return TANNA_AMB.test(h)});
        if(only&&(!amb||only[3]))out.push({kind:'ms',a:x.a,b:x.b,name:hits[0],sure:true,why:'{מש:} שכולו שם'+(only[4]?' (והפיסוק אחריו)':''),punct:only[4]||''});
        /* "מעשה ש..." - פתיחת סיפור ולא תיאור דובר: ספק */
        else if(/:\s*$/.test(t)&&!amb&&!/^ו?מעשה(?![א-ת])/.test(t))out.push({kind:'ms',a:x.a,b:x.b,name:hits.join(', '),sure:true,why:'{מש:} של תיאור דובר שנגמר בנקודתיים'});
        else out.push({kind:'ms',a:x.a,b:x.b,name:hits.join(', '),sure:false,why:'שם בתוך {מש:} ארוך: "'+t.slice(0,40)+'"'})});
      /* ב. שם בטקסט (מחוץ לסגנונות, או בתוך {ב:} / {נש:}) */
      R.forEach(function(r){if(r.st.some(function(t){return !TANNA_OK_IN[t]}))return;
        var t=s.slice(r.a,r.b),m;TANNA_RE.lastIndex=0;
        while((m=TANNA_RE.exec(t))){var a=r.a+m.index+m[1].length,b=a+m[2].length+m[3].length,nm=m[3];
          var rest=s.slice(b),say=/^\s(?:אומר|אומרים|אומרת)(?![א-ת])/.exec(rest);if(say){b+=say[0].length;rest=s.slice(b)}
          var col=/^:/.test(rest);if(col)b+=1;
          /* "רבי" / "ר'" ואחריו מילה שאינה שם ("ר' ימים") - נשאר רק כשהמילה מוכרת כשם */
          var full=/^(?:רבי|רבן|ר')\s/.test(nm);
          if(full&&!NAME_W[nm.replace(/^(?:רבי|רבן|ר')\s/,'').split(' ')[0]]&&!col&&!say){out.push({kind:'plain',a:a,b:b,name:nm,sure:false,why:'"'+nm+'" - שם שאינו ברשימה'});continue}
          if(TANNA_AMB.test(nm)&&!col&&!say){out.push({kind:'plain',a:a,b:b,name:nm,sure:false,rosh:TANNA_MONTH.test(rest),why:TANNA_MONTH.test(rest)?'"'+nm+'" לפני שם חודש / השנה - ראש חודש או ראש השנה, לא שם':'"'+nm+'" בלי נקודתיים - אולי אינו שם'});continue}
          out.push({kind:'plain',a:a,b:b,name:nm,sure:true,why:''})}});
      return out.sort(function(x,y){return x.a-y.a})}
    /* פרומפט 69: שורת משנה שיש בה דין (מקף, או פועל דין) - לכל דין העיקר שלו מודגש (lessons: "2-5 מילים מלשון המשנה לכל דין").
       זיהוי "דין" אינו בטוח (שורת סיפור, פסוק, המשך משפט) - לכן אזהרה בלבד, לא חסימה */
    var MISH_DIN=/(?:\s-\s|(?:^|[\s,])ו?(?:חייב|חייבין|חייבים|חייבת|פטור|פטורין|פטורים|פטורה|אסור|אסורין|אסורים|אסורה|אסורות|מותר|מותרין|מותרים|מותרת|מותרות|כשר|כשרה|כשרין|פסול|פסולה|פסולין|טמא|טמאה|טמאין|טהור|טהורה|טהורין|מתענין|מתענה|מתענות|מתריעין|מתרעת|מתריעות|גוזרין|משלימין|ישלימו|אין מפסיקין)(?=$|[\s,.:;!?]))/;
    function mishDinNoBold(v){if(/\{(?:ב|נש):/.test(v))return false;var x=cutSp(v,spans(v,'הס'));x=cutSp(x,spans(x,'פס'));x=cutSp(x,spans(x,'אם'));
      return MISH_DIN.test(' '+plainI(x).replace(NIK,'').replace(/\s+/g,' ').trim()+' ')}
    function obey(text,o){
      o=o||{};var out=[],inM=false;
      var ok=function(v){return keepOk(o.keep,v)},key=function(v){return keyW(v)};
      var TK=parse(text);
      TK.forEach(function(k,ix){
        var prevTitle=false;for(var q=ix-1;q>=0;q--){if(TK[q].t==='lock'&&(TK[q].kind==='מקור'||TK[q].kind==='דף'))continue;prevTitle=TK[q].t==='title';break}
        if(k.t==='lock'){if(k.kind!=='מקור'&&k.kind!=='דף')inM=k.kind==='משנה';
          /* כותרת נושא שבמקומה הנעול - גם בה אין תבליט */
          if(/^כותרת-/.test(k.kind)&&/[•·▪●]/.test(k.val||''))out.push('תבליט בכותרת "'+plainI(k.val).slice(0,30)+'" - למחוק');return}
        if(k.t!=='line'&&k.t!=='title')return;
        if(HDEL_RE.test(k.v))return;
        var v=k.v,p=plainI(v).replace(/\s+/g,' ').trim(),pk=p.slice(0,40);
        /* 11. תבליט (•, ·) ו-{ב:} יתום - בכל שורה, גם בכותרת צד ובמשנה (נמחקו ביד שלוש פעמים ומעלה) */
        if(/[•·▪●]/.test(p))out.push('תבליט ("•" / "·") בשורה "'+pk+'" - למחוק (סימן עבודה, אינו חלק מהנוסח)');
        spans(v,'ב').forEach(function(s){if(!plainI(s.v).replace(NIK,'').replace(/[\s.,:;!?'"\-]/g,''))out.push('הדגשה יתומה {ב:'+s.v+'} בשורה "'+pk+'" - למחוק')});
        var b=obeyBody(v);
        /* 10. סוגריים מרובעים של ביאור בגוף השורה - בסגנון הסבר (כלל 6א; המנהל העבירם ביד בכל פרק).
           פרומפט 69 (19.11.2026): גם בתיבת המשנה - בתענית ג נשארו שם "[מכה מהלכת]" ו"[עננו]" בסגנון רגיל */
        if(k.t==='line'){var bb=cutSp(b,spans(b,'הס')).replace(/\[(?:תוס'|מס|מקור|דף|צד):[^\]]*\]/g,' ');
          var m=/\[[^\]\n]{1,80}\]/.exec(plainI(bb).replace(/\[(?:תוס'|מס|מקור|דף):[^\]]*\]/g,' '));
          if(m&&!ok(v))out.push('סוגריים מרובעים בסגנון רגיל: "'+m[0].slice(0,40)+'" בשורה "'+pk+'" - {הס:'+m[0].slice(0,30)+'} (כלל 6א). אם זה ציון מקור או לשון הגמרא: נימוק בשורה אחת ב-keep שפותח במילים "'+key(v)+'"')}
        if(inM){
          /* 20. פרומפט 69 (19.11.2026): שם תנא בתוך תיבת המשנה בלי {אם:} - חוסם (lessons: "שם התנא ו'אומר:' - בסגנון אמורא גם בתוך
             ההדגשה"; כלל 4). ספק (ר"ח כסליו, ב"ה בלי נקודתיים, שם באמצע {מש:} ארוך) - אזהרה בלבד. פטור: נימוק ב-keep */
          if(!ok(v))tannaScan(v).forEach(function(x){if(x.rosh)return;
            out.push((x.sure?'':'~')+'שם תנא בתיבת המשנה בלי סגנון אמורא: "'+x.name+'" בשורה "'+pk+'" - {אם:'+x.name+'} (כולל אות החיבור, "אומר" והנקודתיים)'+(x.sure?'':' - ספק: '+x.why)+'. אם אין כאן שם: נימוק ב-keep שפותח במילים "'+key(v)+'"')});
          /* 21. פרומפט 69: שורת משנה שיש בה דין בלי הדגשה - אזהרה בלבד (הזיהוי אינו בטוח) */
          if(k.t==='line'&&mishDinNoBold(v)&&!ok(v))out.push('~שורת משנה שיש בה דין בלי הדגשה: "'+pk+'" - {ב:...} 2-5 מילים מלשון המשנה לכל דין, מילות המקרה בלבד');
          return}
        /* 12. ארמית שהמנהל כבר החליף ביד (רשימת ההחלפות שנלמדו) - לשון הקודש */
        var words=plainI(b).replace(NIK,'').replace(/'[^'\n]{2,}'/g,' ').replace(/״/g,'"').replace(/''/g,'"').split(/[\s,.:!?;()\[\]{}]+/);
        var hit=[];words.forEach(function(w){w=w.replace(/^[-–]+|[-–]+$/g,'').replace(/'$/,'');if(!w)return;var q=w.replace(/'+$/,'');
          if(OBEY_ARAM[q]&&hit.indexOf(q)<0)hit.push(q)});
        /* פרומפט 65 (19.11.2026): "והך" ו"והך דתניא" בכותרת צד - מותרים (כללים 21-29 והגדרות 30-47 דורשים אותם בכותרת צד של
           קושיה; הכרעת מיכאל: ההנחיה גוברת). רק בכותרת צד, ורק בצורות האלה. בגוף השורה השומר כמו שהיה */
        /* גם "והך ד<מקור>" (דתנן, דר"י, דאביי) - אותה צורה בדיוק, שהצעות פרומפט 59 כתבו לפי כלל 21 */
        if(k.t==='title'&&/^והך(?:\s+ד[^\s:]+(?:\s+[^\s:]+)?)?:?$/.test(p.replace(NIK,'').replace(/\s+/g,' ').trim()))hit=hit.filter(function(w){return w!=='והך'});
        /* פרומפט 109 (כ6): בגוף השורה "והך ד..." כפתיחת קושיה מפורשת - כשהשורה נושאת "!" - מותר */
        if(k.t==='line'&&/(?:^|\s)והך\s+ד\S/.test(plainI(b).replace(NIK,''))&&/!/.test(plainI(b)))hit=hit.filter(function(w){return w!=='והך'});
        if(hit.length&&!ok(v))out.push('ארמית שהמנהל כבר החליף: '+hit.map(function(w){return w+' - '+OBEY_ARAM[w]}).join(', ')+' בשורה "'+pk+'". אם זו לשון הגמרא המובאת - {כב:...}, או נימוק ב-keep שפותח במילים "'+key(v)+'"');
        /* 14. מילת מהלך שפותחת שורה בלי כותרת צד מעליה (שבת ד: 9 תיקונים של המנהל אחרי סכם, 12.11.2026) */
        if(k.t==='line'&&!prevTitle&&k.sty!=='nose'&&k.sty!=='dh'){var fw=plainI(v).replace(NIK,'').trim().replace(/^\(?(?:רווח|תשובה)\)\s*/,'');
          var mv=/^(וכתנאי|כמו ששנינו|ועוד שנינו|ומשמע|ויקשה|ונסתפקו|ומאידך|ותנ"ה|ות"ש|ת"ש|מיתיבי|איתיביה)(?=[\s:,]|$)/.exec(fw);
          if(mv&&!ok(v))out.push('מילת מהלך "'+mv[1]+'" פותחת שורה בלי כותרת צד - [צד:'+mv[1]+':] מעל השורה והשורה מתחילה בתוכן (המנהל העביר ביד 9 פעמים בשבת ד). אם המילה חלק מן המשפט: נימוק ב-keep שפותח במילים "'+key(v)+'"');
          /* 15. שם ארוך עם בן / ברבי / בר בפתח שורה או בכותרת - ראשי תיבות (ר' יונתן בן אלעזר - ריב"א; שבת ד, חמש עריכות) */
          var am=/^\{אם:([^}]*)\}/.exec(String(v).replace(/^\s+/,''));
          if(am){var nm=plainI(am[1]).replace(/[:,]/g,' ').trim().split(/\s+/);if(nm.length>=3&&nm.some(function(w){return /^(בן|ברבי|בר)$/.test(w)})&&!ok(v))out.push('שם ארוך בפתח שורה: "'+plainI(am[1]).trim()+'" - בראשי תיבות (ר\' יונתן בן אלעזר - ריב"א) ולכותרת צד')}}
        /* 16. דובר או שיטה בפתח שורה בלי כותרת צד מעליה - לכותרת צד, גם בלי נקודתיים ("ר"נ הורה לעבדו" - [צד:ר"נ] לעבדו; שבת ד, 7 תיקונים).
           לא כשהשורה היא צלע במחלוקת בשורה אחת ("לב"ש: ..., וב"ה: ...") */
        if(k.t==='line'&&!prevTitle&&k.sty!=='nose'&&k.sty!=='dh'){var am2=/^\{אם:([^}]*)\}/.exec(String(v).replace(/^\s+/,'').replace(/^\((?:רווח|תשובה)\)\s*/,''));
          if(am2){var nm2=plainI(am2[1]).replace(/[:,]/g,' ').trim().split(/\s+/).filter(Boolean);
            var two=(String(v).match(/\{אם:/g)||[]).length>=2&&/[,]\s*\{אם:ו/.test(String(v));
            if(nm2.length&&nm2.length<=2&&!/^(?:[א-י]\.|ש?שנינו|ק"ו|יש|והאומר|ששנינו|וכתנאי|ת"ש)$/.test(nm2[0])&&!two&&!ok(v))out.push('~דובר בפתח שורה בלי כותרת צד: "'+plainI(am2[1]).trim()+'" - [צד:'+plainI(am2[1]).replace(/[:,]\s*$/,'').trim()+':] והשורה מתחילה בתוכן (גם בלי נקודתיים; המנהל העביר ביד 7 פעמים בשבת ד). צלע במחלוקת בשורה אחת, או מימרא קצרה מאוד - נימוק ב-keep שפותח במילים "'+key(v)+'"')}}
        /* 18. פרומפט 62 (ערכין, 18.11.2026): "ת"ל" / "מנין? ת"ל" / "הרי הוא אומר" / "שנאמר" לפני פסוק לראיה - נמחקים, והפסוק אחרי הדין
           בד צמודה (המנהל תיקן ביד ארבע פעמים בדף אחד: "- ת"ל: 'כל חרם'" - "ד'כל חרם'"). דרשה שהפסוק נושאה - הפסוק בראש, וגם אז בלי ת"ל */
        if(k.t==='line'){var tl=/(?:^|[\s,.?!:\-])(מנין\?\s*ת"ל|ת"ל|תלמוד לומר|הרי הוא אומר|שנאמר)\s*:?\s*['"]?\{פס:/.exec(cutSp(v,spans(v,'כב')).replace(/״/g,'"'));
          if(tl&&!ok(v))out.push('"'+tl[1]+'" לפני פסוק בשורה "'+pk+'" - למחוק: הדין, ואחריו ד{פס:...} (או הפסוק בראש כשהוא נושא הדרשה). אם זו לשון הגמרא המובאת: נימוק ב-keep שפותח במילים "'+key(v)+'"')}
        /* 19. פרומפט 62: שורה ארוכה שבאמצעה מילת מהלך שפותחת חצי שני ("..., וחלקו כשהזיק", "..., ומשנתנו - כמשנה אחרונה") - לפצל,
           ומילת המהלך לכותרת צד מעל החצי השני (המנהל פיצל כך ביד חמש פעמים בערכין ב:-יא:). אזהרה בלבד */
        if(k.t==='line'&&plainI(v).replace(NIK,'').length>LINE){var mid=/[,.]\s*(וחלקו|ומשנתנו|ומיירי|אבל למ"ד|וחזרו)(?=[\s:,]|$)/.exec(plainI(b).replace(NIK,''));
          if(mid&&!ok(v))out.push('~שורה ארוכה ובאמצעה "'+mid[1]+'" בשורה "'+pk+'" - לפצל לפני "'+mid[1]+'", והמילה לכותרת צד [צד:'+mid[1]+'] מעל החצי השני (כלל 17ו)')}
        /* 18ב. פרומפט 62 המשך: אותו כלל כשה"ת"ל" יושב בכותרת צד מעל הפסוק ("[צד:- ת"ל:]" ואחריה "'{פס:לאיש אשר מכר לו}'") -
           הכותרת יוצאת והפסוק נצמד לדין בד (ערכין ט: כשמונה מקומות כאלה אחרי סכם מלא). אזהרה בלבד */
        if(k.t==='title'&&/^[\s\-–]*(?:מנין\?\s*)?(?:ת"ל|תלמוד לומר|הרי הוא אומר|שנאמר)\s*:?\s*$/.test(plainI(v).replace(/״/g,'"'))&&!ok(v))out.push('~כותרת צד "'+plainI(v).trim()+'" מעל פסוק לראיה - הכותרת יוצאת והפסוק נצמד לדין בד{פס:...} (כלל 11א). אם זו לשון ברייתא שחייבת להישאר: נימוק ב-keep שפותח במילים "'+key(v)+'"');
        /* 17. מספור א. ב. בהדגשה - בסגנון אמורא ({ב:א.} - {אם:א. }; שבת ד, פעמיים) */
        spans(v,'ב').forEach(function(s2){if(/^\s*[א-י]\.\s*$/.test(plainI(s2.v)))out.push('מספור בהדגשה {ב:'+plainI(s2.v).trim()+'} בשורה "'+pk+'" - בסגנון אמורא {אם:'+plainI(s2.v).trim()+' }')});
        if(k.t==='title'){var tw=plainI(v).replace(/[:,]/g,' ').trim().split(/\s+/);if(tw.length>=3&&tw.some(function(w){return /^(בן|ברבי|בר)$/.test(w)})&&!ok(v))out.push('שם ארוך בכותרת צד: "'+plainI(v).trim()+'" - בראשי תיבות (ר\' ישמעאל ברבי יוסי - ריב"י)')}
        /* 13. "מקרה - דין": תנאי מפורש (אם / ואם / הא / כש...) ואחריו הדין בלי מקף ("הא קרמו פניה מותר" - "הא קרמו פניה - מותר",
           "ואם פתח חייב" - "ואם פתח - חייב"). רק המבנה המפורש: "ושל אומן אסור, שמקפיד" כלשון המנהל אינו נתפס */
        if(k.t==='line'){var miss=null;
          plainI(b).replace(NIK,'').split(/[,.;:!?]/).forEach(function(c){if(miss)return;var t=c.replace(/[{}]/g,' ').replace(/\s+/g,' ').trim();
            var w=t.split(' '),i;
            for(i=0;i<w.length-2;i++){if(!/^(?:ו?אם|ואם|ו?הא|ו?כש[א-ת]{2,}|ו?אבל\s?אם)$/.test(w[i]))continue;
              for(var j=i+2;j<=Math.min(w.length-1,i+7);j++){if(w[j]==='-')break;
                if(OBEY_DIN.test(w[j].replace(/['"]/g,''))){var pv=w[j-1].replace(/['"]/g,'');
                  if(!OBEY_NODASH.test(pv)&&!/^[ושדכל]?(?:אינו|אין|לא)$/.test(pv)){miss=w.slice(i,j+1).join(' ');}break}}
              if(miss)break}});
          if(miss&&!ok(v))out.push('מקף בין המקרה לדין חסר: "'+miss.slice(0,40)+'" - "<המקרה> - <הדין>" (המנהל הוסיף ביד 10 פעמים ומעלה: "הא קרמו פניה - מותר", "ואם פתח - חייב"). אם אין כאן מבנה מקרה-דין: נימוק ב-keep שפותח במילים "'+key(v)+'"')}
      });
      return out}
    /* רשימת הבדיקה העצמית (פרומפט 33): מה שאי אפשר לבדוק בקוד. הכותב עובר עליה בכל קטע לפני put, ומאשר כל סעיף
       בשדה check של seg.json: {"<מפתח>": true}. put נעצר כשחסר סעיף. הנוסח - מן הלקחים (docs/sakem-lessons.md) */
    var SELF_CHECK=[
      ['nose','כל כותרת נושא: הנושא בלבד, בסמיכות טבעית - בלי שם אמורא, בלי הדין שבמסקנה ובלי התשובה; שאלה - "X - האם/כנגד מה"; ובכל סוגיה חדשה בלי כותרת - נוספה'],
      ['side','כל מילת מהלך (וכן, ומאידך, ומשמע, ויקשה, ונסתפקו, וכתנאי, וכן תנן, ותניא אידך, ת"ש) וכל דובר או שיטה (כר"מ, ר"נ, לת"ק) שפותחים שורה - בכותרת צד, גם באמצע יחידה; הכותרת - השם לבדו, ומה שבה נמחק מפתח השורה'],
      ['case','כל שורת דין: המקרה, מקף, הדין ("הצריכים להם - אסורה"), והנימוק אחרי פסיק ו"ש" ("ושל אומן אסור, שמקפיד"); התנאי המבחין בראש השורה ומודגש'],
      ['whole','אין שורה שנקטעה באמצע או שנשארה בלי עיקרה, אין שורה שמסתיימת במילת קישור, משל ק"ו וסיפור - עד סופם; ומשפט אינו נשבר בין שתי שורות'],
      ['kushya','כל קושיה - מילות הקושיה עצמן נאמרות (לא רק הפסוק והדובר), וסייג "דווקא... אבל..." של אמורא נכתב כלשונו ולא כהסקה שלנו'],
      ['quote','ציטוט משנה או ברייתא בתוך ההסבר - {אם:דתנן:} / {אם:דתניא:} (כלל 29) והלשון בגרשיים; פסוק - בסגנון פסוק {פס:} גם בגוף ההסבר; שם פלוני אומר: - כולו בסגנון אמורא'],
      ['names','כל שם אמורא ותנא נבדק מול לשון הגמרא בקטע (ר"א / ר"ש / ר"ח וכו\' שמתחלפים - כלשון הגמרא); שם בן שלוש מילים ומעלה - בראשי תיבות'],
      ['hebrew','מילות הקישור וההסבר שלנו - בלשון הקודש (ש\' ולא ד\', "אף" ולא "אפי\'", "סבר" ולא "ס"ל"); צריכותא - "אם השמיענו X - הייתי אומר..., אבל כאן לא"'],
      ['reread','קראתי כל שורה ששונתה עוד פעם עד סופה: אין מילים דבוקות, אין כתיב שגוי, אין תו זר']];
    function selfCheckMissing(check){var c=check&&typeof check==='object'?check:{};return SELF_CHECK.filter(function(x){return c[x[0]]!==true})}
    /* ---- פרומפט 29: עזרים לבודק ---- */
    /* מדדי צורה מוחלטים של נוסח (לכרטיס הציון ולהשוואה לדגם): הדגשות בתיבות המשנה, רווחים, מקפי תירוץ,
       כותרות צד, כותרות נושא, אזהרות אלמנה ודאיות */
    function absStat(text){var st={bold:0,space:0,dash:0,side:0,nose:0,widow:0},inM=false;
      parse(text).forEach(function(k){
        if(k.t==='lock'){if(k.kind==='כותרת-נושא')st.nose++;if(k.kind!=='מקור'&&k.kind!=='דף')inM=k.kind==='משנה';return}
        if(k.t==='title'){st.side++;if(isDashTitle(k.v))st.dash++;return}
        if(k.sty==='sp')st.space++;if(k.sty==='nose')st.nose++;
        if(inM)st.bold+=spans(k.v,'ב').length+spans(k.v,'נש').length});
      st.widow=widows(text,true).length;return st}
    function absAvg(list){var o={bold:0,space:0,dash:0,side:0,nose:0,widow:0},n=list.length||1;
      list.forEach(function(s){for(var k in o)o[k]+=+s[k]||0});for(var k in o)o[k]=Math.round(o[k]/n*100)/100;return o}
    /* שלוש המילים הראשונות של שורה, לעיגון נימוק ב-keep */
    function keyW(v){return qnorm(plainI(v)).split(' ').slice(0,3).join(' ')}
    function keepOk(keep,v){var k=keyW(v);if(!k)return false;var a=Array.isArray(keep)?keep:keep?[keep]:[];
      return a.some(function(x){var s=qnorm(typeof x==='string'?x:((x&&x.line)||'')+' '+((x&&x.why)||''));return s.indexOf(k)>-1&&s.length>k.length+6})}
    /* שבירת שורה לשורות מודפסות (LINE תווים), על הטקסט הנקי */
    function wrapW(p,W){W=W||LINE;var w=String(p).replace(NIK,'').replace(/\s+/g,' ').trim().split(' ').filter(Boolean),n=w.length?1:0,cur=0,last=[];
      w.forEach(function(x){if(cur&&cur+1+x.length>W){n++;cur=x.length;last=[x]}else{cur+=(cur?1:0)+x.length;last.push(x)}});
      return {n:n,last:last}}
    /* שורות אלמנות בגוף: שורה של יותר משורה מודפסת אחת, שהשורה המודפסת האחרונה שלה מילה או שתיים.
       לא בתיבת משנה, לא בכותרות ולא בשורת (נושא)/(דה) - גודל אחר */
    function widows(text,sure){var out=[],inM=false;
      var TK=parse(text);
      TK.forEach(function(k,ix){
        var prevTitle=false;for(var q=ix-1;q>=0;q--){if(TK[q].t==='lock'&&(TK[q].kind==='מקור'||TK[q].kind==='דף'))continue;prevTitle=TK[q].t==='title';break}
        if(k.t==='lock'){if(k.kind!=='מקור'&&k.kind!=='דף')inM=k.kind==='משנה';return}
        if(k.t!=='line'||inM||k.sty==='nose'||k.sty==='dh'||k.sty==='mi')return;
        var p=plainI(k.v),wd=function(W){var r=wrapW(p,W);return r.n>1&&r.last.length<=2?r:null},r=wd(LINE);
        if(r&&(!sure||wd(LINE-3)&&wd(LINE+3)))out.push({p:p.replace(/\s+/g,' ').trim(),last:r.last.join(' ')})});
      return out}
    /* ראשי תיבות של שם שנפתחו: קיצור (ר"ש, רשב"ג, ר' יוחנן אינו קיצור) שמספר מופעיו ירד, ובמקומו רצף מילים שאותיותיהן
       הראשונות הן אותיות הקיצור ושמספר מופעיו עלה. מותר רק אם (1) בכותרת צד - לא יותר משתי מילים, ו-(2) בשורה -
       השורה אינה גולשת לשורה מודפסת נוספת. מחזיר [{abbr,full,where,bad}] */
    /* רק קיצור של שם: הרצף פותח בתואר (ר', רבי, רב, רבן, ריש, מר) או בבית / בן (ב"ש, ב"ה) */
    var NAME_HEAD={"ר'":1,'רבי':1,'רב':1,'רבן':1,'ריש':1,'מר':1,'בית':1,'בן':1};
    function abbrOpen(origText,newText){
      var toks=function(t){var o={};rows(t).forEach(function(r){r.p.replace(NIK,'').replace(/''/g,'"').replace(/״/g,'"').split(/[\s,.:;!?()\[\]]+/).forEach(function(w){
          w=w.replace(/^[ודלשכמב]{1,2}(?=[א-ת]"?[א-ת]*"[א-ת])/,'');var m=/^([א-ת]{1,4})"([א-ת]{1,2})$/.exec(w);if(m&&(m[1]+m[2]).length>=2){var k=m[1]+'"'+m[2];o[k]=(o[k]||0)+1}})});return o};
      var A=toks(origText),B=toks(newText),out=[];
      Object.keys(A).forEach(function(ab){if((B[ab]||0)>=A[ab])return;
        var L=ab.replace(/"/g,'').split(''),n=L.length;if(n<2||n>5)return;
        /* רצפי n מילים שאותיותיהן הראשונות = אותיות הקיצור (המילה הראשונה עשויה לשאת אות שימוש) */
        var seqs=function(t,cb){rows(t).forEach(function(r){var w=r.p.replace(NIK,'').replace(/[,.:;!?()]/g,' ').split(/\s+/).filter(Boolean);
          for(var i=0;i+n<=w.length;i++){var ok=true;for(var q=0;q<n;q++){var x=w[i+q];if(q===0)x=x.replace(/^[ודלשכמב](?=..)/,function(c){return x[0]===L[0]?c:''});if(x[0]!==L[q]||/"/.test(x)){ok=false;break}}
            if(ok&&NAME_HEAD[w[i].replace(/^[ודלשכמב](?=..)/,function(c){return w[i][0]===L[0]?c:''}).replace(/'/g,"'")])cb(r,w.slice(i,i+n).join(' '),i,w)}})};
        var ca={};seqs(origText,function(r,f){ca[f]=(ca[f]||0)+1});
        var cb={},hits=[];seqs(newText,function(r,f,i,w){cb[f]=(cb[f]||0)+1;hits.push({r:r,f:f,i:i,w:w})});
        hits.forEach(function(h){if((cb[h.f]||0)<=(ca[h.f]||0))return;
          var bad='';
          if(h.r.k==='title'){var tw=twWords(h.r.p).length;if(tw>2)bad='בכותרת צד יוצאות '+tw+' מילים'}
          else{var short=h.w.slice(0,h.i).concat([ab]).concat(h.w.slice(h.i+n)).join(' ');
            if(wrapW(h.r.p).n>wrapW(short).n)bad='השורה גולשת לשורה מודפסת נוספת'}
          out.push({abbr:ab,full:h.f,where:h.r.k,bad:bad})})});
      var seen={};return out.filter(function(x){var k=x.abbr+'|'+x.full+'|'+x.bad;if(seen[k])return false;seen[k]=1;return true})}
    /* מלל מיותר: ארמית שיש לה מילה עברית קצרה, וצירוף של ארבע מילים שחוזר באותו קטע (מחוץ למשנה ולפסוקים) */
    var ARAM_HE={'איכא':'יש','ליכא':'אין','הכי':'כך','היכי':'איך','מאי':'מה','אמאי':'למה','השתא':'עכשיו','נמי':'גם','מיהו':'אבל','קתני':'שנינו','אית':'יש'};
    function wordy(text){var out=[],aw=aramWords(text),ar=Object.keys(aw).filter(function(k){return ARAM_HE[k]});
      if(ar.length)out.push('ארמית שאפשר לומר בעברית: '+ar.slice(0,5).map(function(k){return k+' - '+ARAM_HE[k]}).join(', '));
      var inM=false,seen={},rep={};parse(text).forEach(function(k){
        if(k.t==='lock'){if(k.kind!=='מקור'&&k.kind!=='דף')inM=k.kind==='משנה';return}
        if(k.t!=='line'||inM)return;var v=cutSp(k.v,spans(k.v,'פס'));v=cutSp(v,spans(v,'כב'));
        var w=qnorm(plainI(v)).split(' ').filter(function(x){return x.length>1});
        for(var i=0;i+4<=w.length;i++){var g=w.slice(i,i+4).join(' ');if(seen[g]&&seen[g]!==k)rep[g]=1;seen[g]=seen[g]||k}});
      var rk=Object.keys(rep);if(rk.length)out.push('צירוף שחוזר בקטע: "'+rk.slice(0,2).join('", "')+'"');
      return out}
    /* =========== פרומפט 113 (6.12.2026): השכבה המכנית - מנוע יחיד, דטרמיניסטי, בלי מודל ===========
       מיכאל: "פתור מהשורש. אין דבר יותר קל ופשוט מאשר להריץ פקודה של הקטנת סוגריים מרובעים עם בקרה מינימלית".
       רץ על נוסח הביניים: ב-put לפני השומר (הצעה חדשה יוצאת מתוקנת), ובכלי tools/mech_rules.py על הצעות שבתור הסקירה.
       הספר החי (HTML של היחידות) - אותם כללים בדיוק ב-tools/mech_rules.py, דרך שכבת העריכות והקיפול.
       א. סוגריים מרובעים: כל טווח "[...]" בגוף שורה (כולל הסוגריים) - {הס:}. סימני מערכת ([תוס':], [מס:], [מקור:] וכו')
          אינם סוגריים. בתוך {פס:} (פסוק) ו-{כב:} (לשון הגמרא) - לא נוגעים. הדגשה {ב:} או סגנון שעוטף את הסוגר כולו
          (אמורא, תנא, ד"ה) נבלע בטווח. סגנון שנפתח בתוך הסוגר (שם אמורא) נשאר, והטקסט שסביבו בהסבר (פיצול לריצות).
          סוגר שלא נסגר באותה שורה - לא נוגעים, ומדווח.
       ב. עיטור צמוד לכותרת (hatzNearHead, כלל ב27/ב12): [קבוע:N] של עיטור -> [מחק-עיטור:N].
       ג. ד"ה וכותרת בסדר הפוך: שורת (נושא) ומיד אחריה שורת (דה) - מתחלפות, כדי שהתצוגה תאחד אותן לשורה אחת (כלל ב28).
          כותרות במקום נעול ([כותרת-נושא:] ואז [כותרת-דה:]) - הסדר נעול בהצעה, ונרשמות בלבד.
       הטקסט הנקי (plainI) אינו משתנה באות אחת - נבדק בסוף, ואם השתנה - המנוע מחזיר את המקור ומדווח. */
    var MECH_KEEP={'אם':1,'פס':1,'מש':1,'דה':1,'נש':1,'מפ':1,'כב':1,'אות':1};
    var MECH_SKIP={'פס':1,'כב':1};
    function mechToks(s){var out=[],st=[],i=0;s=String(s||'');
      while(i<s.length){var c=s[i];
        if(c==='{'){if(s.substr(i,5)==='{טאב}'||s.substr(i,5)==='{ריק}'){out.push({c:s.substr(i,5),st:st.slice(),atom:1});i+=5;continue}
          var m=/^\{([^{}:\s]{1,4}):/.exec(s.slice(i,i+8));if(m){st.push(m[1]);i+=m[0].length;continue}}
        if(c==='}'&&st.length){st.pop();i++;continue}
        if(c==='['){var mm=/^\[(?:תוס'|מס):[^\]]{1,12}\]/.exec(s.slice(i,i+20));if(mm){out.push({c:mm[0],st:st.slice(),atom:1});i+=mm[0].length;continue}}
        out.push({c:c,st:st.slice()});i++}
      return out}
    function mechSer(T){var out='',cur=[];
      T.forEach(function(t){var k=0;while(k<cur.length&&k<t.st.length&&cur[k]===t.st[k])k++;
        while(cur.length>k){out+='}';cur.pop()}
        while(cur.length<t.st.length){var x=t.st[cur.length];out+='{'+x+':';cur.push(x)}
        out+=t.c});
      while(cur.length){out+='}';cur.pop()}
      return out}
    /* שורה אחת (בלי סגנון הפסקה שבראשה). מחזיר {v, n: טווחים שהוקטנו, open: סוגר שלא נסגר בשורה, list} */
    function mechBrkLine(body){
      var T=mechToks(body),n=0,open=0,list=[],i,j,q;
      for(i=0;i<T.length;i++){if(T[i].atom||T[i].c!=='[')continue;
        var outer=T[i].st;
        var d=0;for(j=i+1;j<T.length;j++){if(T[j].atom)continue;if(T[j].c==='[')d++;else if(T[j].c===']'){if(!d)break;d--}}
        if(j>=T.length){if(outer.indexOf('הס')<0)open++;continue}
        if(outer.some(function(x){return MECH_SKIP[x]})){i=j;continue}
        var ok=function(st){return st.filter(function(x){return x!=='ב'&&!(MECH_KEEP[x]&&outer.indexOf(x)>-1)})};
        var need=false;for(q=i;q<=j;q++){var s0=ok(T[q].st);if(!T[q].atom&&/\S/.test(T[q].c)&&s0.indexOf('הס')<0&&!s0.some(function(x){return MECH_KEEP[x]}))need=true}
        if(!need){i=j;continue}
        for(q=i;q<=j;q++){var s1=ok(T[q].st);
          T[q].st=(s1.indexOf('הס')>-1||s1.some(function(x){return MECH_KEEP[x]}))?s1:s1.concat(['הס'])}
        list.push(T.slice(i,j+1).map(function(t){return t.atom?'':t.c}).join(''));
        n++;i=j}
      return {v:n?mechSer(T):body,n:n,open:open,list:list}}
    var MECH_PRE=/^(\((?:תשובה|רווח|מעוין|נושא|דה|רקע|נקודה|משנה)\)\s*)/;
    function mechBrk(text){var n=0,open=[],list=[];
      var L=String(text||'').split('\n').map(function(raw){var s=raw.trim();
        if(!s||/^\[/.test(s))return raw;   /* נעול, כותרת צד, מחק-עיטור */
        var pm=MECH_PRE.exec(s),pre=pm?pm[1]:'',body=s.slice(pre.length);
        if(/^\{נושא:.*\}$/.test(body))return raw;
        var r=mechBrkLine(body);if(r.open)open.push(plainI(body).slice(0,60));
        if(!r.n)return raw;
        if(plainI(r.v)!==plainI(body)){open.push('(לא שונה - הטקסט היה משתנה) '+plainI(body).slice(0,50));return raw}
        n+=r.n;list=list.concat(r.list);return pre+r.v});
      return {text:L.join('\n'),n:n,open:open,list:list}}
    /* ב. עיטור צמוד לכותרת. o: {hatz:[מזהי עיטור בקטע], heads:[פתיחת פרק], before, after} */
    function mechHatz(text,o){o=o||{};var L=String(text||'').split('\n'),ids=[];
      var hz=(o.hatz||[]).map(Number);
      L.forEach(function(s,k){var m=/^\s*\[קבוע:(\d+)\]\s*$/.exec(s);if(!m||hz.indexOf(+m[1])<0)return;
        var cur=L.join('\n');
        if(hatzNearHead([o.before||'',cur,o.after||''].join('\n'),+m[1],{heads:o.heads,hatz:hz})){L[k]='[מחק-עיטור:'+m[1]+']';ids.push(+m[1])}});
      return {text:L.join('\n'),ids:ids}}
    /* ג. (נושא) ואחריו מיד (דה) - החלפה. ונעולים בסדר הפוך - רשימה בלבד */
    function mechDh(text){var L=String(text||'').split('\n'),n=0,locked=[],pairs=[];
      for(var k=0;k+1<L.length;k++){var a=L[k].trim(),b=L[k+1].trim();
        if(/^\(נושא\)/.test(a)&&/^\(דה\)/.test(b)){var t=L[k];L[k]=L[k+1];L[k+1]=t;n++;pairs.push(plainI(b.replace(MECH_PRE,'')).slice(0,40));k++;continue}
        if(/^\[כותרת-נושא:/.test(a)){var j=k+1;while(j<L.length&&/^\s*\[(?:מקור|דף):/.test(L[j]))j++;
          if(j<L.length&&/^\[כותרת-דה:/.test(L[j].trim()))locked.push(plainI(a.replace(/^\[כותרת-נושא:|\]$/g,'')).slice(0,40))}}
      return {text:L.join('\n'),n:n,locked:locked,pairs:pairs}}
    /* זוגות ד"ה וכותרת (בכל צורה) שהכותרת אינה נכנסת בשורת הד"ה (LINE תווים, מקף ביניהן) - לדיווח */
    function mechDhLong(text){var R=String(text||'').split('\n').map(function(s){return s.trim()}).filter(function(s){return s&&!/^\[(?:מקור|דף):/.test(s)}),out=[];
      var hv=function(s){var m=/^\(דה\)\s*(.*)$/.exec(s)||/^\[כותרת-דה:(.*)\]$/.exec(s);return m?m[1]:null},
          nv=function(s){var m=/^\(נושא\)\s*(.*)$/.exec(s)||/^\[כותרת-נושא:(.*)\]$/.exec(s);return m?m[1]:null};
      for(var k=0;k+1<R.length;k++){var d=hv(R[k]),t=nv(R[k+1]);if(d===null||t===null)continue;
        var n=lineLen(d)+3+lineLen(t);if(n>LINE)out.push({n:n,dh:plainI(d).slice(0,40),nose:plainI(t).slice(0,60)})}
      return out}
    /* המנוע: א + ב + ג. מחזיר {text, changed, notes (לשדה changes, "מכני: ..."), n, open} */
    function mechFix(text,o){o=o||{};var t0=String(text||''),notes=[],open={};
      var b=mechBrk(t0);if(b.n)notes.push('מכני: הקטנת סוגריים מרובעים ('+b.n+') - '+b.list.slice(0,4).join(' ').slice(0,120));
      if(b.open.length)open.brk=b.open;
      var h=mechHatz(b.text,o);if(h.ids.length)notes.push('מכני: מחיקת עיטור צמוד לכותרת ('+h.ids.join(', ')+')');
      var d=mechDh(h.text);if(d.n)notes.push('מכני: ד"ה לפני הכותרת, לאיחוד בשורה אחת ('+d.pairs.join(' / ')+')');
      if(d.locked.length)open.dhLocked=d.locked;
      var lg=mechDhLong(d.text);if(lg.length)open.dhLong=lg;
      return {text:d.text,changed:d.text!==t0,notes:notes,n:{brk:b.n,hatz:h.ids.length,dh:d.n},open:open}}
    /* לשומר: מה שהמנוע היה מתקן ולא תוקן - שגיאה קשה (פרומפט 113 ג2) */
    function mechIssues(text,o){var r=mechFix(text,o),E=[];
      if(r.n.brk)E.push('מכני: '+r.n.brk+' סוגריים מרובעים בלי {הס:} - המנוע המכני מתקן אותם (mechFix)');
      if(r.n.hatz)E.push('מכני: עיטור צמוד לכותרת שלא נמחק - [מחק-עיטור:N]');
      if(r.n.dh)E.push('מכני: (נושא) ומיד אחריה (דה) - הד"ה לפני הכותרת');
      return E}
    return {mechFix:mechFix,mechIssues:mechIssues,mechBrkLine:mechBrkLine,mechBrk:mechBrk,mechHatz:mechHatz,mechDh:mechDh,mechDhLong:mechDhLong,dupFlags:dupFlags,acceptSafe:acceptSafe,acceptWhy:acceptWhy,fixLocks:fixLocks,acceptPrep:acceptPrep,acceptErrs:acceptErrs,obey:obey,tannaScan:tannaScan,mishDinNoBold:mishDinNoBold,tagRuns:tagRuns,stackAt:stackAt,SELF_CHECK:SELF_CHECK,selfCheckMissing:selfCheckMissing,OBEY_ARAM:OBEY_ARAM,absStat:absStat,absAvg:absAvg,widows:widows,abbrOpen:abbrOpen,wordy:wordy,keepOk:keepOk,wrapW:wrapW,isDashTitle:isDashTitle,dashTitles:dashTitles,dashLost:dashLost,isKushTitle:isKushTitle,amAttach:amAttach,speakerOut:speakerOut,isNameW:isNameW,isTransW:isTransW,spaceFix:spaceFix,autofixForm:autofixForm,comply:comply,mishnaBlocks:mishnaBlocks,boldBag:boldBag,hatzDel:hatzDel,hatzNearHead:hatzNearHead,isHeadLine:isHeadLine,h2i:h2i,i2h:i2h,bare:bare,plainI:plainI,toInter:toInter,parse:parse,locks:locks,segments:segments,guard:guard,check:check,autofixTitles:autofixTitles,titleIssues:titleIssues,titleLen:titleLen,splitTitle:splitTitle,shortSide:shortSide,speakerTitle:speakerTitle,overlapN:overlapN,fixInline:fixInline,T2C_OK:function(t){return !!T2C[t]||t==='+'||t==='!'},
            quality:quality,qnorm:qnorm,aramNew:aramNew,aramWords:aramWords,squeeze:squeeze,SQ:{SEG:SQ_SEG,LINE:SQ_LINE,MIN:SQ_MIN},C2T:C2T,P2T:P2T,T2P:T2P,LINE:LINE,LINE_BIG:LINE_BIG,MU_MAX:MU_MAX,meuyanFix:meuyanFix,mergedLong:mergedLong,spans:spans,rows:rows,numOf:numOf,nums:nums,newHs:newHs,movedNames:movedNames,diffKinds:diffKinds,nbase:nbase,pnorm:pnorm}
  })();
  if(typeof module!=='undefined'&&module.exports)module.exports=SKC;
