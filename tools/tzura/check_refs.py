# שער: כל מזהה בנתוני צורת הדף קיים במקור של האתר. עוצר ברעש אם לא. שימוש: check_refs.py <slug>...
import json,glob,os,sys
bad=0
for slug in sys.argv[1:]:
    src=json.load(open(f'data/sources/{slug}.json',encoding='utf8'))
    allr={r for v in src['pages'].values() for r in v.get('refs',[])}
    fs=glob.glob(f'data/tzura/{slug}/*.json'); n=miss=0
    for f in fs:
        for k in json.load(open(f,encoding='utf8'))['segs']:
            n+=1; miss+=k not in allr
    print(f'{slug}: {len(fs)} צדדים, {n} קטעים, {miss} שאינם באתר'); bad+=miss or not n
sys.exit(1 if bad else 0)
