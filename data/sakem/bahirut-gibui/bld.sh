# bld.sh <slug> <שם> <תיקייה>
cd /home/user/leokmei-girsa; S=/tmp/claude-0/s/892961304054/scratchpad; timeout 110 python3 tools/build_all.py --only $1 2>&1 | tail -1 | cut -c1-120; timeout 100 python3 $S/gen/mkcopy.py $PWD $S/$3 $1 $2 2>&1 | tail -1; git checkout -- data/dhmiss data/mbox data/sections; ls $S/$3 | wc -l
