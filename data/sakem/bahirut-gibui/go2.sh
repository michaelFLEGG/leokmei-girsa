# go2.sh <slug> <sync run id>
S=/tmp/claude-0/s/892961304054/scratchpad; G=repos/michaelFLEGG/leokmei-girsa/actions; cd /home/user/leokmei-girsa; L=$1; R=$2
w(){ for i in $(seq 1 240); do s=$(gh api $G/runs/$1 -q '[.status,.conclusion]|@tsv'); case "$s" in completed*) break;; esac; sleep 10; done; echo "$1 $s"; }
w $R; J=$(gh api $G/runs/$R/jobs -q '.jobs[0].id'); gh api $G/jobs/$J/logs | grep '^[^ ]* \({"jid\|לשחזור\|דילוג\|עצירה\|הסבב\)' | cut -c30-260
gh api -X POST $G/workflows/dump-pages.yml/dispatches -f ref=main -f "inputs[only]=$L" -f 'inputs[rules]=PACKETS'; sleep 6
D=$(gh api "$G/workflows/dump-pages.yml/runs?per_page=1" -q '.workflow_runs[0].id'); w $D; cp _work/bahirut/$L.json $S/$L-pre.json; $S/dump.sh $D $L
node tools/sakem/bahirut.mjs verify $L > $S/verify.txt; tail -5 $S/verify.txt | cut -c1-300
