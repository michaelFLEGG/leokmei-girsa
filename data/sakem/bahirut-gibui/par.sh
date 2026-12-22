S=/tmp/claude-0/s/892961304054/scratchpad
xargs -P4 -L1 bash -c 'bash '$S'/fin2.sh $1 $2 $3 >'$S'/fin-$1$2.log 2>&1 && echo "$1$2 ok $(tail -1 '$S'/fin-$1$2.log|cut -c1-90)" || echo "$1$2 כשל $(grep -h "דחה" '$S'/put-$1$2.txt|cut -c1-200)"' _
