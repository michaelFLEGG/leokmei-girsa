"""מסיר נעילות מתות (תאריך בקובץ ישן מ-3 שעות; נעילת סבב p69 ישנה מ-36 שעות). שימוש: python tools/chokker/clean_locks.py [--apply]"""
import glob, re, sys, datetime, subprocess
now = datetime.datetime.utcnow()
dead = []
for f in glob.glob('.locks/*.lock'):
    m = re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d)', open(f, encoding='utf8', errors='replace').read())
    if not m:
        continue
    age = (now - datetime.datetime.fromisoformat(m.group(1))).total_seconds() / 3600
    if age > (36 if f.split('/')[-1].startswith('p69-') else 3):
        dead.append(f)
print(len(dead), 'מתות')
if '--apply' in sys.argv and dead:
    subprocess.run(['git', 'rm', '-q'] + dead, check=True)
