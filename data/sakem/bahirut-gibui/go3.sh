S=/tmp/claude-0/s/892961304054/scratchpad; G=repos/michaelFLEGG/leokmei-girsa/actions; cd /home/user/leokmei-girsa
n=$(( $(date -u -d "$2" +%s) - $(date +%s) )); [ $n -gt 0 ] && sleep $n
gh api -X POST $G/workflows/sakem-sync.yml/dispatches -f ref=main; sleep 8
R=$(gh api "$G/workflows/sakem-sync.yml/runs?per_page=1&event=workflow_dispatch" -q '.workflow_runs[0].id'); bash $S/go2.sh $1 $R
python3 tools/sakem/tos_shift.py $1 _work/bahirut/$1.json
