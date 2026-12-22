# chain4.sh: כמו chain2, לפי תנאי העצירה שבנוהל: עד עשר שורות כותרת חסרות אינן עצירה (נרשמות); מילה שהשתנתה, סימן שזז או יותר מעשר - עצירה
S=/tmp/claude-0/s/892961304054/scratchpad
for x in "$@"; do IFS=: read s n a <<< "$x"; echo "##### $s $(date -u +%T)"; : > $S/verify.txt
 bash $S/pub.sh $s "$n" $S/$a > $S/pub-$s.txt 2>&1; tail -c 2500 $S/pub-$s.txt; cp $S/verify.txt $S/verify-$s.txt
 python3 - $s <<'P' || { echo "נעצר: $s"; exit 1; }
import re,sys
t=open(f'/tmp/claude-0/s/892961304054/scratchpad/verify-{sys.argv[1]}.txt').read();p=open(f'/tmp/claude-0/s/892961304054/scratchpad/pub-{sys.argv[1]}.txt').read()
m=re.search(r'(\d+) שורות חדשות, (\d+) אינן',t); w=re.findall(r'(\d+) מילים לפני, (\d+) אחרי',t)
miss=[l for l in t.split('\n') if l.startswith('חסר')]
ok=bool(m) and int(m[2])<=10 and w and all(a==b for a,b in w) and 'נעלמו' not in t and 'נוספו' not in t and ' 0 זזו' in p and all('נושא' in l for l in miss)
print('תקין' if ok else 'לא תקין',m and m[0]); sys.exit(0 if ok else 1)
P
 python3 $S/rec.py $s $(grep -oE '[0-9]+ שורות חדשות' $S/verify-$s.txt | head -1 | cut -d' ' -f1) $(ls -t /home/user/leokmei-girsa/data/sakem/bahirut-backup | grep "^$s-" | head -1 | sed 's/.json//') "$(date -u +%Y-%m-%dT%H:%MZ)" $(grep '^חסר' $S/verify-$s.txt | cut -c1-160 | tr ' ' '_')
done
