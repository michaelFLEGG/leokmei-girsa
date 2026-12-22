S=/tmp/claude-0/s/892961304054/scratchpad
while pgrep -f "pub.sh rosh" >/dev/null; do sleep 5; done
tail -c 2500 $S/pub-rosh-hashanah.txt
grep -q "לא נקי" $S/pub-rosh-hashanah.txt && exit 1; grep -q "0 זזו" $S/pub-rosh-hashanah.txt || exit 1
bash $S/chain2.sh "$@"
