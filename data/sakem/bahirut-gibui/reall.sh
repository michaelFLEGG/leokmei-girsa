S=/tmp/claude-0/s/892961304054/scratchpad
( bash $S/R.sh shabbat שבת sb 8811; bash $S/R.sh sotah סוטה st 8812 ) > $S/ra1.txt 2>&1 &
( bash $S/R.sh kiddushin קידושין kd 8821; bash $S/R.sh nedarim נדרים nd 8822; bash $S/R.sh gittin גיטין gt 8823 ) > $S/ra2.txt 2>&1 &
( bash $S/R.sh nazir נזיר nz 8831; bash $S/R.sh ketubot כתובות kt 8832; bash $S/R.sh yevamot יבמות yv 8833 ) > $S/ra3.txt 2>&1 &
wait; cat $S/ra1.txt $S/ra2.txt $S/ra3.txt
