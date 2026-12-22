import sys,os,json,shutil
R=sys.argv[1]; OUT=sys.argv[2]
sys.path.insert(0,R+'/tools'); os.chdir(R)
from build_site import build
os.makedirs(OUT,exist_ok=True)
shutil.copy(R+'/site/horayot.json',OUT)
src=json.load(open(R+'/data/sources/horayot.json'))
r=build(OUT+'/horayot.json',OUT+'/horayot.html','הוריות',hagaha=False,sources=src,spacing={})
print(r['pages'])
