"""מסיר נעילות מתות (תאריך בקובץ ישן מ-3 שעות; נעילת סבב p69 ישנה מ-36 שעות).
שימוש: python tools/chokker/clean_locks.py [--apply] [תיקיית-מאגר ...]   (בלי תיקייה: המאגר הנוכחי; 25.12.2026: גם מאגרים אחרים, מול R53)
בלי דחיפה: הכלי עושה git rm בלבד; הקומיט והדחיפה (pull --rebase) בידי הקורא."""
import glob, os, re, sys, datetime, subprocess
now = datetime.datetime.utcnow()
repos = [a for a in sys.argv[1:] if not a.startswith('--')] or ['.']
total = 0
for repo in repos:
    dead = []
    for f in glob.glob(os.path.join(repo, '.locks', '*.lock')):
        m = re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d)', open(f, encoding='utf8', errors='replace').read())
        if not m:
            continue
        age = (now - datetime.datetime.fromisoformat(m.group(1))).total_seconds() / 3600
        if age > (36 if os.path.basename(f).startswith('p69-') else 3):
            dead.append(f)
    print(repo, len(dead), 'מתות')
    total += len(dead)
    if '--apply' in sys.argv and dead:
        subprocess.run(['git', '-C', repo, 'rm', '-q'] + [os.path.relpath(d, repo) for d in dead], check=True)
