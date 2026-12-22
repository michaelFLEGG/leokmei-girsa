import os,sys,json,subprocess
from playwright.sync_api import sync_playwright
SITE,PORT,SLUG,*J=sys.argv[1:]; S='/tmp/claude-0/s/892961304054/scratchpad/';B='http://localhost:'+PORT
srv=subprocess.Popen(['node','--import',S+'hook.mjs',S+'gen/server.mjs',SITE,PORT],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=dict(os.environ,SLUG=SLUG,JIDS=','.join(J)));srv.stdout.readline()
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/opt/pw-browsers/chromium');c=b.new_context();c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(B) else r.abort())
    c.add_init_script("localStorage.setItem('lg-admin','1');localStorage.setItem('lg-adm','local-test-key-local-test-key-local-test');localStorage.setItem('lg-api','%s/api')"%B)
    pg=c.new_page();pg.goto(B+'/'+SLUG+'.html');pg.wait_for_function("()=>!!window.skpAuto&&!!skpAuto.closeAll",timeout=60000);pg.wait_for_timeout(5000)
    n=0
    for j in J:
      for it in json.load(open(f'data/sakem/out/{j}.json'))['items']:
        if it.get('nochange') or 'orig' not in it: continue
        t=pg.evaluate("ids=>{try{return skmInter(skmUnits(ids))}catch(e){return 'ERR '+e}}",it['ids'])
        if t!=it['orig']:
          n+=1;A,C=it['orig'].split('\n'),t.split('\n')
          print(j[-4:],it['iid'],[(a[:200],c[:200]) for a,c in zip(A,C) if a!=c][:2],len(A),len(C))
    print('שונים',n)
finally: srv.kill()
