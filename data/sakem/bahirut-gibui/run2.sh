p=$1; j=$2; X=${3:-m}; S=/tmp/claude-0/s/892961304054/scratchpad; cd /home/user/leokmei-girsa; echo "=== $p $j"
python3 $S/compose.py $p $j $X || exit 1
node tools/sakem/runner.mjs next $j --new-run --allow-missing >/dev/null 2>&1
node tools/sakem/bahirut.mjs build $j $S/$X$p-edits.json 2>&1 | tail -4 | cut -c1-300
node tools/sakem/runner.mjs plan $j _work/bahirut/$j/plan.json 2>&1 | tail -1 | cut -c1-200
[ -f $S/$X$p-keep.json ] && python3 -c "
import json,sys
b=json.load(open(sys.argv[1]))
for g,t in json.load(open(sys.argv[2])):
  for s in b:
    if s['seg']==g: s['keep']=[t]
json.dump(b,open(sys.argv[1],'w'),ensure_ascii=False)" _work/bahirut/$j/batch.json $S/$X$p-keep.json
node tools/sakem/runner.mjs put $j _work/bahirut/$j/batch.json > $S/put-$X$p.txt 2>&1; grep -v "^---\|נשמר ·" $S/put-$X$p.txt | cut -c1-500 | tail -14
