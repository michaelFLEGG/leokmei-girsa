S=/tmp/claude-0/s/892961304054/scratchpad; G=repos/michaelFLEGG/leokmei-girsa/actions; cd /home/user/leokmei-girsa
w(){ for i in $(seq 1 100); do s=$(gh api $G/runs/$1 -q '[.status,.conclusion]|@tsv'); case "$s" in completed*) break;; esac; sleep 10; done; echo "$1 $s"; }
n=$(( $(date -u -d '14:11:00' +%s) - $(date +%s) )); [ $n -gt 0 ] && sleep $n
gh api -X POST $G/workflows/sakem-sync.yml/dispatches -f ref=main; sleep 6
R=$(gh api "$G/workflows/sakem-sync.yml/runs?per_page=1&event=workflow_dispatch" -q '.workflow_runs[0].id'); w $R
J=$(gh api $G/runs/$R/jobs -q '.jobs[0].id'); gh api $G/jobs/$J/logs | grep '^[^ ]* \({"jid\|לשחזור\|דילוג\|עצירה\|הסבב\)' | cut -c30-260
gh api -X POST $G/workflows/dump-pages.yml/dispatches -f ref=main -f 'inputs[only]=horayot' -f 'inputs[rules]=PACKETS'; sleep 6
D=$(gh api "$G/workflows/dump-pages.yml/runs?per_page=1" -q '.workflow_runs[0].id'); w $D; $S/dump.sh $D horayot
node tools/sakem/bahirut.mjs verify horayot > $S/verify.txt; tail -5 $S/verify.txt | cut -c1-300
