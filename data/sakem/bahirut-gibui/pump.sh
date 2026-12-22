# מריץ סנכרון אחר סנכרון עד שכל ההזמנות נקלטו
G=repos/michaelFLEGG/leokmei-girsa; cd /home/user/leokmei-girsa
for n in $(seq 1 14); do
 while [ "$(gh api "$G/actions/workflows/sakem-sync.yml/runs?per_page=6" -q '[.workflow_runs[]|select(.status!="completed")]|length')" != 0 ]; do sleep 12; done
 L=$(gh api "$G/contents/data/sakem/jobs-put" -q '[.[]|select(.type=="file")]|length'); echo "$(date -u +%T) נותרו $L"; [ "$L" = 0 ] && break
 gh api -X POST $G/actions/workflows/sakem-sync.yml/dispatches -f ref=main; sleep 25
done
