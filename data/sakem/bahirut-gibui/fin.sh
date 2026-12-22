# fin.sh <קידומת> <פרק> <jid>: הכנסה, סגירה ושער
cd /home/user/leokmei-girsa; export SAKEM_STATION="חשבון שני - בהירות" SAKEM_MARK=_work/sakem/.run-$3.json; S=/tmp/claude-0/s/892961304054/scratchpad
node tools/sakem/runner.mjs next $3 --new-run --allow-missing >$S/next-$3.txt 2>&1; [ -f _work/sakem/$3/leokmei.md ] || { tail -3 $S/next-$3.txt; exit 1; }
bash $S/run1.sh $2 $3 $1 | tail -8 | cut -c1-330; grep -q נדחו $S/put$2.txt && { cp $S/put$2.txt $S/$1-put$2.txt; exit 1; }
node tools/sakem/runner.mjs next $3 --new-run --allow-missing >/dev/null 2>&1; node tools/sakem/runner.mjs finish $3 2>&1 | grep -c "מוכן לסקירה"; node tools/sakem/bahirut.mjs gate $3 | tail -1; python3 $S/mkdiff.py $1 $2 $3
