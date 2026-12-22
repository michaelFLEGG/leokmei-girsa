# ord.sh <slug> <פרק> [until]: הזמנה + הכנת חומר מיידית בתיקייה _work/sakem/prep-<slug>-<פרק>, בלי להמתין לסנכרון
cd /home/user/leokmei-girsa; export SAKEM_STATION="חשבון שני - בהירות"; j=prep-$1-$2
node tools/sakem/bahirut.mjs order $1 $2-$2 ${3:+--until=$3} | tail -2 | cut -c1-160
f=$(ls -t data/sakem/jobs-put/$1-p$2-bshas-*.json | head -1)
python3 - "$f" "$j" <<'P'
import json,sys
r=json.load(open(sys.argv[1])); pk=dict(r['packet'],perek=r.get('perek') or 0,title=r.get('title') or '',slug=r['slug'],jid=sys.argv[2]); pk['job']={'jid':sys.argv[2],'slug':r['slug'],'perek':pk['perek'],'title':pk['title'],'st':'wait'}
json.dump(pk,open(f'data/sakem/queue/{sys.argv[2]}.json','w'),ensure_ascii=False); u=pk['units']; print(len(u),'יחידות',u[0]['id'],u[-1]['id'],u[-1]['daf'])
P
SAKEM_MARK=_work/sakem/.run-$j.json node tools/sakem/runner.mjs next $j --new-run --allow-missing --no-lock 2>&1 | grep חסר | cut -c1-170
rm -f data/sakem/queue/$j.json; wc -c _work/sakem/$j/{leokmei,gemara}.md | head -2
