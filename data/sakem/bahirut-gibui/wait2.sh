cd /home/user/leokmei-girsa; export SAKEM_STATION="חשבון שני - בהירות"; G=repos/michaelFLEGG/leokmei-girsa/actions
for i in $(seq 1 180); do s=$(gh api $G/runs/$1 -q .status); [ "$s" = completed ] && break; sleep 10; done; git pull -q --rebase origin main
for j in $(python3 -c "
import json
[print(v) for k,v in json.load(open('data/sakem/sync-state.json'))['jobsPut'].items() if 'meilah' in k and '1451' in k]"); do node tools/sakem/runner.mjs next $j --new-run --allow-missing >/dev/null 2>&1; ls _work/sakem/$j | tr '\n' ' '; echo $j; done
python3 /tmp/claude-0/s/892961304054/scratchpad/fix2.py
