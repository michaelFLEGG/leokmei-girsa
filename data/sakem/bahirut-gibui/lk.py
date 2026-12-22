import re,sys
from playwright.sync_api import sync_playwright
js=re.search(r'evaluate\("(async\(\)=>\{for\(const s of document.*?)"\):',open('/home/user/leokmei-girsa/tools/sakem/close_slug.py',encoding='utf-8').read()).group(1).replace('\\\\','\\')
import subprocess
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for d,port in (('site-old','8861'),('site-new','8862')):
        h=subprocess.Popen(['python3','-m','http.server',port,'-d','/tmp/claude-0/s/892961304054/scratchpad/'+d],stderr=subprocess.DEVNULL); import time; time.sleep(1)
        pg=b.new_page(); pg.goto(f'http://localhost:{port}/horayot.html',wait_until='domcontentloaded'); print(d,pg.evaluate(js)); h.kill()
