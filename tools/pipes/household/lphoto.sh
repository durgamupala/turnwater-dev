#!/bin/bash
# local photo check: lphoto.sh ID ROOM PLACE [glb]  -> realness/rank from qa/photo_ref.py vs Commons refs
id=$1; room=$2; place=$3; H=/home/user/turnwater-dev/tools/pipes/household; O=/tmp/lp/$id; mkdir -p $O/shots $O/photo
g=${4:-$O/out/${id}_bl.glb}
if [ -z "$4" ]; then (cd $H && WEATHER_SAMPLES=6 WEATHER_MAX=1024 timeout 900 /tmp/bpyenv/bin/python make.py -- $id $id $O/out 1 /tmp/scan_cache 2>&1 | grep MAKE_DONE); fi
(cd $H && ROOM=$room PLACE=$place SAMPLES=${SAMPLES:-48} timeout 1500 /tmp/bpyenv/bin/python room_shot.py -- $g $O/shots/${id}_room.png ${RES:-600} > $O/rs.log 2>&1) 2>/dev/null
python3 - $H/household.json $id $O > $O/items.json <<'PY'
import json,sys; cfg=json.load(open(sys.argv[1])); L=cfg['items'] if isinstance(cfg,dict) else cfg; p=[i for i in L if i['id']==sys.argv[2]][0]
print(json.dumps([{'id':p['id'],'query':p.get('photo_query',p['name']),'n':30,'renders':[sys.argv[3]+'/shots/'+p['id']+'_room.png'],'not':p.get('not',[]),'not_title':p.get('not_title',[])}]))
PY
bash /home/user/turnwater-dev/tools/pipes/qa/precheck.sh $O/items.json $O/photo 2>&1 | grep -E "^PHOTO_REF|REFS_MISSING|NO_REFS|PRECHECK" | cut -c1-400
