# pub.sh <slug> <שם> <אחרי-החזרה.json>: דחיפה אחת, המתנה לקבלה, אימות חי והשוואה
S=/tmp/claude-0/s/892961304054/scratchpad; G=repos/michaelFLEGG/leokmei-girsa/actions; cd /home/user/leokmei-girsa
[ $(date -u +%H%M) -lt 1900 ] || { echo "אחרי תשע - לא דוחפים"; exit 1; }
[ -f data/sakem/bahirut-stop ] && exit 1
bash $S/push.sh "סכם: בהירות הסוגיה - $2" data/sakem/out/$1-s*-mxy[x-z]*.json data/sakem/runs.jsonl data/sakem/learn/rules.json data/sakem/bahirut-shas.json data/sakem/bahirut-suspects.json || { echo "לא נקי: הדחיפה לא עברה"; exit 1; }; git show --stat --format=%h HEAD | grep out/
sleep 15; while [ "$(gh api "$G/workflows/sakem-sync.yml/runs?per_page=6" -q '[.workflow_runs[]|select(.status!="completed")]|length')" != 0 ]; do sleep 8; done
echo "סנכרון הסתיים $(date -u +%T)"; git pull -q --rebase --autostash
ls -t data/sakem/accept/bahirut-shas-* | head -1 | xargs cat | head -c 1500; echo
bash $S/dv.sh $1; python3 $S/cmp.py $1 $3
