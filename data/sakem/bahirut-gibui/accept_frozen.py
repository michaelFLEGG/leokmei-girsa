import sys,json,time,subprocess,collections,urllib.request
from playwright.sync_api import sync_playwright
SITE,PORT,OUT=sys.argv[1:4]; S='/tmp/claude-0/s/892961304054/scratchpad/'
KEY='local-test-key-local-test-key-local-test'; B='http://localhost:'+PORT
srv=subprocess.Popen(['node','--import',S+'hook.mjs',S+'server.mjs',SITE,PORT],stdout=subprocess.PIPE,stderr=open(S+'srv.err','w')); srv.stdout.readline()
def block(r):
    u=r.request.url
    if u.startswith(B): return r.continue_()
    return r.abort()
def units(b):
    caps=[]
    c=b.new_context(viewport={'width':1400,'height':900}); c.route('**/*',block)
    c.add_init_script("localStorage.setItem('lg-api','%s/api')"%B)
    pg=c.new_page()
    def cap(r):
        if r.request.method=='POST':
            if '/sakem/job' in r.request.url: caps.append(json.loads(r.request.post_data))
            return r.fulfill(status=200,content_type='application/json',body='{"ok":true}')
        return r.fallback()
    pg.route('**/api/**',cap)
    pg.goto(B+'/horayot.html',wait_until='load'); pg.wait_for_function("()=>!!window.skpAuto&&!!skpAuto.enqueue",timeout=60000); pg.wait_for_timeout(4000)
    for x in pg.evaluate("()=>skpAuto.sections()"): pg.evaluate("si=>skpAuto.enqueue(si,skpAuto.title(si),'seg')",x['si'])
    pg.wait_for_timeout(800); c.close(); return caps
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    before=units(b); json.dump(before,open(OUT+'-before.json','w'),ensure_ascii=False); print('לפני:',[len(x['packet']['units']) for x in before])
    c=b.new_context(viewport={'width':1400,'height':900}); c.route('**/*',block)
    c.add_init_script('const __f=Date.now();Date.now=()=>__f;');c.add_init_script("localStorage.setItem('lg-admin','1');localStorage.setItem('lg-adm','%s');localStorage.setItem('lg-api','%s/api')"%(KEY,B))
    pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)[:200])); pg.on('dialog',lambda d:d.accept())
    pg.goto(B+'/horayot.html',wait_until='load'); pg.wait_for_function("()=>!!window.skpAuto&&!!skpAuto.closeAll",timeout=60000); pg.wait_for_timeout(5000)
    for j in ('horayot-s1-mxypz6mx','horayot-s422-mxyq5sp7'):
        print(json.dumps(pg.evaluate("j=>skpAuto.closeAll(j,{noApply:false})",j),ensure_ascii=False)[:400])
        print('נותר לשליחה',pg.evaluate("async()=>{for(let k=0;k<20&&pubPending();k++){try{await pubNow(1)}catch(e){}if(pubPending())await new Promise(r=>setTimeout(r,1000))}return pubPending()}"))
    c.close()
    lay=json.load(urllib.request.urlopen(B+'/__layer'))['edits']
    json.dump(lay,open(OUT+'-layer.json','w'),ensure_ascii=False)
    print('בשכבה',len(lay),'מבנה',sum(e.get('op')=='struct' and not e.get('del') for e in lay),errs[:3])
    after=units(b); json.dump(after,open(OUT+'-after.json','w'),ensure_ascii=False); print('אחרי:',[len(x['packet']['units']) for x in after])
finally: srv.kill()
