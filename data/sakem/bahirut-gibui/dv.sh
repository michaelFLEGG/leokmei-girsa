# dv.sh <slug>: צילום חי, ואימות רק אם הצליח
S=/tmp/claude-0/s/892961304054/scratchpad; G=repos/michaelFLEGG/leokmei-girsa/actions; cd /home/user/leokmei-girsa; L=$1
for t in 1 2 3; do
gh api -X POST $G/workflows/dump-pages.yml/dispatches -f ref=main -f "inputs[only]=$L" -f 'inputs[rules]=PACKETS'; sleep 8
D=$(gh api "$G/workflows/dump-pages.yml/runs?per_page=1" -q '.workflow_runs[0].id')
for i in $(seq 1 200); do s=$(gh api $G/runs/$D -q '[.status,.conclusion]|@tsv'); case "$s" in completed*) break;; esac; sleep 8; done; echo "$D $s"
case "$s" in *success) break;; esac; done
case "$s" in *success) ;; *) echo "אין צילום חי - לא מאמתים"; exit 1;; esac
$S/dump.sh $D $L; node tools/sakem/bahirut.mjs verify $L > $S/verify.txt; cut -c1-220 $S/verify.txt; python3 tools/sakem/tos_shift.py $L _work/bahirut/$L.json
