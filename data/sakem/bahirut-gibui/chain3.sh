# ביצה כבר נדחפה: המתנה לקבלה ואימות, ואחר כך השרשרת
S=/tmp/claude-0/s/892961304054/scratchpad; G=repos/michaelFLEGG/leokmei-girsa/actions; cd /home/user/leokmei-girsa
while [ "$(gh api "$G/workflows/sakem-sync.yml/runs?per_page=6" -q '[.workflow_runs[]|select(.status!="completed")]|length')" != 0 ]; do sleep 8; done
git pull -q --rebase --autostash
ls -t data/sakem/accept/bahirut-shas-* | head -1 | xargs cat | head -c 1500
(bash $S/dv.sh beitzah; python3 $S/cmp.py beitzah $S/bzr-after.json) > $S/pub-beitzah.txt 2>&1; tail -c 2500 $S/pub-beitzah.txt
grep -q "לא נקי" $S/pub-beitzah.txt && { echo נעצר ביצה; exit 1; }; grep -q "0 זזו" $S/pub-beitzah.txt || { echo נעצר ביצה; exit 1; }
bash $S/chain2.sh "$@"
