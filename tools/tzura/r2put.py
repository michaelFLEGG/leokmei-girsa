# העלאה ישירה לדלי leokmei-tzura בממשק של Cloudflare, בחיבור של wrangler (בלי מפתח במאגר), 24 במקביל. שימוש: r2put.py _work/tzura/assets <slug>...
import sys,os,re,json,time,glob,subprocess,urllib.request,concurrent.futures as cf
CFG=os.path.expanduser('~/.wrangler/config/default.toml')
WD='C:/Users/Owner/leokmei-girsa/worker/leokmei-suggest'
def token():
    t=open(CFG,encoding='utf8').read()
    exp=re.search(r'expiration_time = "([^"]+)"',t).group(1)
    left=time.mktime(time.strptime(exp[:19],'%Y-%m-%dT%H:%M:%S'))-time.mktime(time.gmtime())
    if left<600:
        subprocess.run('npx --yes wrangler r2 bucket list',shell=True,cwd=WD,capture_output=True); t=open(CFG,encoding='utf8').read()
    return re.search(r'oauth_token = "([^"]+)"',t).group(1)
def api(url,tok,data=None,method='GET'):
    r=urllib.request.Request(url,data=data,method=method,headers=dict({'Authorization':'Bearer '+tok},**({'Content-Type':'image/webp'} if data else {})))
    with urllib.request.urlopen(r,timeout=60) as x: return x.read()
tok=token()
acc=json.loads(api('https://api.cloudflare.com/client/v4/accounts',tok))['result'][0]['id']
root=sys.argv[1]
for slug in sys.argv[2:]:
    tok=token(); fs=sorted(glob.glob(f'{root}/{slug}/*.webp')); bad=[]
    def put(f):
        k=f'{slug}/{os.path.basename(f)}'; b=open(f,'rb').read()
        for i in range(4):
            try: api(f'https://api.cloudflare.com/client/v4/accounts/{acc}/r2/buckets/leokmei-tzura/objects/{k}',tok,b,'PUT'); return None
            except Exception as e: err=str(e); time.sleep(2+i*3)
        return k+' '+err
    with cf.ThreadPoolExecutor(24) as ex:
        for r in ex.map(put,fs):
            if r: bad.append(r)
    print(f'{slug} {len(fs)-len(bad)}/{len(fs)}'+(' FAIL '+bad[0] if bad else ''),flush=True)
