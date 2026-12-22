# R.sh <slug> <שם> <X> <פורט>: בנייה, חזרה וכל הבדיקות
cd /home/user/leokmei-girsa; S=/tmp/claude-0/s/892961304054/scratchpad
J=$(awk -v a=$3 '$2==a{print $4}' $S/jids2.txt | sort -u | paste -sd,)
bash $S/bld.sh $1 "$2" $3-site >/dev/null 2>&1; bash $S/reh.sh $1 $3-site $3 $4 $J > $S/reh-$3.txt 2>&1; python3 $S/bodycmp.py $S/$3r-before.json $S/$3r-after.json >> $S/reh-$3.txt 2>&1
echo "=== $1"; grep Traceback $S/reh-$3.txt; grep -o '"keep": [1-9][0-9]*\|"stale": [1-9][0-9]*' $S/reh-$3.txt; grep "נעלמו {\|סימנים\|^אחרי\|עוגן" $S/reh-$3.txt | grep -v "נעלמו {}" | cut -c1-300; python3 tools/sakem/dup_lines.py $1 _work/bahirut/$1.json $(echo $J | tr , ' ') | tail -3 | cut -c1-300; python3 $S/missing.py $S/$3r-after.json $(echo $J | tr , ' ') | tail -3 | cut -c1-160
