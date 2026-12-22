# reh.sh <slug> <אתר> <פלט> <פורט> <jids>
S=/tmp/claude-0/s/892961304054/scratchpad; cd /home/user/leokmei-girsa; export SLUG=$1 JIDS=$5
(timeout 170 python3 $S/gen/accept_local.py $S/$2 $4 $S/${3}r 2>&1 | grep -v "נותר לשליחה" | cut -c1-230) & (timeout 170 python3 $S/gen/accept_frozen.py $S/$2 $(($4+1)) $S/${3}f 2>&1 | tail -1) & wait
(cd $S; python3 chk.py ${3}r | tail -9); python3 -c "
import json;d=json.load(open('$S/${3}r-after.json'));json.dump(d if isinstance(d,dict) else {'packets':d},open('$S/${3}r-p.json','w'),ensure_ascii=False)"; python3 tools/sakem/tos_shift.py $1 $S/${3}r-p.json
