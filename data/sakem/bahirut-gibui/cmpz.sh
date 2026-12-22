# cmpz.sh slug X p... : בדיקה+הרכבה+הבדלים לכל פרק מוכן
S=/tmp/claude-0/s/892961304054/scratchpad; cd /home/user/leokmei-girsa; s=$1 x=$2; shift 2
for p in "$@"; do [ -f $S/$x$p-names.json ] && [ -f $S/$x$p-titles.json ] || { echo "$x$p חסר"; continue; }
echo "$x$p $(python3 $S/chk-names.py prep-$s-$p $S/$x$p-names.json $S/$x$p-titles.json | tail -3) | $(python3 $S/compose.py $p prep-$s-$p $x 2>&1 | tail -2)"; done
