# chain.sh slug:שם:after ...  זו אחר זו; נעצר אם האימות אינו נקי
S=/tmp/claude-0/s/892961304054/scratchpad
for x in "$@"; do IFS=: read s n a <<< "$x"; echo "##### $s $(date -u +%T)"
 bash $S/pub.sh $s "$n" $S/$a > $S/pub-$s.txt 2>&1; tail -c 2500 $S/pub-$s.txt
 grep -q "לא נקי" $S/pub-$s.txt && { echo "נעצר: $s לא נקי"; exit 1; }
 grep -q "0 אינן בנוסח החי" $S/verify.txt && grep -q "0 זזו" $S/pub-$s.txt || { echo "נעצר: $s"; exit 1; }
done
