p=$1; j=$2; X=${3:-m}; S=/tmp/claude-0/s/892961304054/scratchpad; cd /home/user/leokmei-girsa; echo "=== $p $j"
python3 $S/compose.py $p $j $X || exit 1
node tools/sakem/runner.mjs next $j --new-run --allow-missing >/dev/null 2>&1
node tools/sakem/bahirut.mjs build $j $S/$X$p-edits.json 2>&1 | tail -4 | cut -c1-300
node tools/sakem/runner.mjs plan $j _work/bahirut/$j/plan.json 2>&1 | tail -1 | cut -c1-200
node tools/sakem/runner.mjs put $j _work/bahirut/$j/batch.json > $S/put$p.txt 2>&1; grep -v "^---\|נשמר ·" $S/put$p.txt | cut -c1-500 | tail -14
