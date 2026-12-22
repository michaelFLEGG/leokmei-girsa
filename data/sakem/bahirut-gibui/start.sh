# start.sh <slug> <פרקים> <dump run>
S=/tmp/claude-0/s/892961304054/scratchpad; G=repos/michaelFLEGG/leokmei-girsa/actions; cd /home/user/leokmei-girsa; export SAKEM_STATION="חשבון שני - בהירות"; L=$1
w(){ for i in $(seq 1 240); do s=$(gh api $G/runs/$1 -q '[.status,.conclusion]|@tsv'); case "$s" in completed*) break;; esac; sleep 8; done; echo "$1 $s"; }
w $3; case "$s" in *success) ;; *) echo "הצילום נכשל"; exit 1;; esac
$S/dump.sh $3 $L; T=$(TZ=Asia/Jerusalem date +%Y%m%d%H); node tools/sakem/bahirut.mjs order $L $2 || exit 1
$S/push.sh "בהירות הש\"ס: הזמנת $L" $(git ls-files -o --exclude-standard data/sakem/jobs-put) | tail -1
gh api -X POST $G/workflows/sakem-sync.yml/dispatches -f ref=main; sleep 8; w $(gh api "$G/workflows/sakem-sync.yml/runs?per_page=1&event=workflow_dispatch" -q '.workflow_runs[0].id'); git pull -q --rebase origin main
python3 -c "
import json
[print(v,k) for k,v in json.load(open('data/sakem/sync-state.json'))['jobsPut'].items() if k.startswith('$L-p') and '-bshas-$T'[:-2] in k]" | tee $S/$L-jids.txt
while read j k; do node tools/sakem/runner.mjs next $j --new-run 2>&1 | grep "חסר" | cut -c1-200; ls _work/sakem/$j 2>/dev/null | tr '\n' ' '; echo $j; done < $S/$L-jids.txt
