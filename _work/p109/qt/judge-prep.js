const fs=require('fs');
const lines=f=>fs.readFileSync(f,'utf8').split(/\r?\n/).filter(l=>/^\d+\.\s/.test(l)).slice(0,10).map(l=>l.replace(/^\d+\.\s*/,''));
const lev=(a,b)=>{const m=a.length,n=b.length;let p=Array.from({length:n+1},(_,j)=>j);for(let i=1;i<=m;i++){const c=[i];for(let j=1;j<=n;j++)c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));p=c;}return p[n];};
// מיפוי עיוור קבוע מראש (לא לפי סדר): קטע 1 A=Y, קטע 2 A=X, קטע 3 A=Y
const flip={1:true,2:false,3:true};
const key=[];const stats=[];
for(const s of [1,2,3]){
  const inp=lines(`seg${s}-input.md`),ref=lines(`seg${s}-ref.md`),X=lines(`out-seg${s}-X.md`),Y=lines(`out-seg${s}-Y.md`);
  const [A,B]=flip[s]?[Y,X]:[X,Y];
  key.push(`קטע ${s}: A=${flip[s]?'Y':'X'} B=${flip[s]?'X':'Y'}`);
  let t=`# קטע ${s}\n\n`;
  for(let i=0;i<10;i++) t+=`## שורה ${i+1}\nלפני העריכה: ${inp[i]}\nהכרעת העורך: ${ref[i]}\nמועמד A: ${A[i]}\nמועמד B: ${B[i]}\n\n`;
  fs.writeFileSync(`judge-seg${s}.md`,t);
  let dx=0,dy=0,d0=0;for(let i=0;i<10;i++){dx+=lev(X[i]||'',ref[i]);dy+=lev(Y[i]||'',ref[i]);d0+=lev(inp[i],ref[i]);}
  stats.push(`קטע ${s}: מרחק עריכה מהכרעת העורך - קלט ${d0}, חדש(X) ${dx}, ישן(Y) ${dy}; שורות: X ${X.length} Y ${Y.length}`);
}
fs.writeFileSync('judge-key.txt',key.join('\n')+'\n');
fs.writeFileSync('lev-stats.txt',stats.join('\n')+'\n');
console.log(stats.join('\n'));
