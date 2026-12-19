#!/bin/bash
# CPU photo pre-check for devices items (13 Dec: queue only PASS / NO_REFS to the pods). Same make + wear + room shot
# (fewer samples) + real control through the same room shot as devices/run.sh, then the shared qa/precheck.sh
# (photo_ref.py on CPU with every pod's pushed refcache).
#   BL=/tmp/bpyenv/bin/python bash tools/pipes/devices/precheck.sh id[,id...] [OUT=/tmp/devpre]
# The Blender here is the bpy module (python), so scripts run as `$BL script.py -- args` (segfault at exit is harmless).
P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; BL=${BL:-/tmp/bpyenv/bin/python}; R=${2:-/tmp/devpre}; S=${PRE_SAMPLES:-64}
export TABLE_SAT=${TABLE_SAT:-0.75}   # same as devices/run.sh (oak table saturation)
mkdir -p $R/final/shots $R/controls
# PRE_VIEWS=3 (14 Dec, shared median-of-views verdict, hukg42 6abfb3a5): besides NAME_room.png also NAME_room.v1/.v2/.v3.png
# = as set, frame x0.85, camera 8 deg higher (else turned 15 deg); item and control alike. photo_ref judges each on its median.
views(){ local shotenv="$1" out="$2" glb="$3" place="$4"; shift 4; [ "${PRE_VIEWS:-1}" = 3 ] || return 0
  local f0=$(echo "$shotenv" | grep -o 'FILL=[0-9.]*' | cut -d= -f2); [ -n "$f0" ] || f0=$(case $place in table) echo 0.42;; wall) echo 0.72;; *) echo 0.55;; esac)
  local e0=$(echo "$shotenv" | grep -o 'ELEV=[0-9.]*' | cut -d= -f2); local o=${out%.png}
  cp $out $o.v1.png
  env $shotenv "$@" FILL=$(python3 -c "print(round($f0*0.85,3))") SAMPLES=$S $BL $(dirname $P)/household/room_shot.py -- $glb $o.v2.png 720 > /dev/null 2>&1
  if [ -n "$e0" ]; then env $shotenv "$@" ELEV=$(python3 -c "print($e0+8)") SAMPLES=$S $BL $(dirname $P)/household/room_shot.py -- $glb $o.v3.png 720 > /dev/null 2>&1
  else env $shotenv "$@" VIEW_AZ=47 SAMPLES=$S $BL $(dirname $P)/household/room_shot.py -- $glb $o.v3.png 720 > /dev/null 2>&1; fi; }
python3 - "$P/devices.json" "$1" > $R/items.txt <<'PY'
import json, sys
only = sys.argv[2].split(',')
for it in json.load(open(sys.argv[1]))['items']:
  if it['id'] in only: print(it['id'], it['recipe'], it.get('room', 'modern'), it.get('place', 'table'), it.get('control', '-'), it.get('weather', '-').replace(' ', '+'), ' '.join('%s=%s' % kv for kv in it.get('shot', {}).items()) or 'NOSHOT=1')
PY
while read id rec room place ctl wx shotenv; do
  $BL $P/make.py -- $rec $id $R/final 1 > $R/final/${id}_make.log 2>&1; [ -f $R/final/${id}_bl.glb ] || { echo "MAKE FAIL $id"; continue; }
  if [ "$wx" != "-" ] && [ "${WEATHER:-1}" != 0 ]; then
    $BL $(dirname $P)/common/weathering.py -- $R/final/${id}_bl.glb $R/final/${id}_wx.glb ${wx//+/ } samples=${WEATHER_SAMPLES:-6} > $R/final/${id}_weather.log 2>&1
    [ -s $R/final/${id}_wx.glb ] && mv $R/final/${id}_wx.glb $R/final/${id}_bl.glb
  fi
  env $shotenv ROOM=$room PLACE=$place SAMPLES=$S $BL $(dirname $P)/household/room_shot.py -- $R/final/${id}_bl.glb $R/final/shots/${id}_room.png 720 > $R/final/shots/${id}_room.log 2>&1
  views "$shotenv" $R/final/shots/${id}_room.png $R/final/${id}_bl.glb $place ROOM=$room PLACE=$place
  if [ "$ctl" != "-" ]; then
    d=$R/controls/$ctl
    if [ ! -f $d/$ctl.gltf ]; then python3 - "$ctl" "$d" <<'PY'
import json, sys, os, urllib.request
m, d = sys.argv[1], sys.argv[2]; UA = {'User-Agent': 'tidewright-pipeline'}
f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + m, headers=UA), timeout=60).read()); g = f['gltf']['1k']['gltf']
def get(u, p):
  os.makedirs(os.path.dirname(p), exist_ok=True)
  if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
get(g['url'], os.path.join(d, m + '.gltf'))
for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
PY
    fi
    # 19 Dec: devices.json control_rot = "rx ry rz" poses the scan the way our item lies (pliers scan stands upright)
    cg=$d/$ctl.gltf; crot=$(python3 -c "import json;print(next((i.get('control_rot','') for i in json.load(open('$P/devices.json'))['items'] if i['id']=='$id'),''))")
    if [ -n "$crot" ]; then pg=$d/$ctl.posed_${crot// /_}.glb; [ -f $pg ] || $BL $P/ctl_pose.py -- $cg $pg "$crot" > /dev/null 2>&1; [ -f $pg ] && cg=$pg; fi
    cm=; [ "$place" = wall ] && cm="MOUNT=wall"; env $shotenv $cm ROOM=$room PLACE=$place SAMPLES=$S $BL $(dirname $P)/household/room_shot.py -- $cg $R/final/shots/control_${ctl}_${id}_room.png 720 > /dev/null 2>&1
    views "$shotenv" $R/final/shots/control_${ctl}_${id}_room.png $cg $place $cm ROOM=$room PLACE=$place
  fi
done < $R/items.txt
python3 - "$P/devices.json" "$R" "$1" > $R/subjects.json <<'PY'
import json, sys, os
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]; only = sys.argv[3].split(','); out = []
for p in cfg['items']:
  if p['id'] not in only: continue
  r = '%s/final/shots/%s_room.png' % (R, p['id'])
  if not os.path.exists(r): continue
  it = {'id': p['id'], 'query': p.get('photo_query', p['name']), 'n': 30, 'renders': [r], 'not': p.get('not', []), 'not_title': p.get('not_title', []), 'subject': p.get('subject') or p['name']}
  c = '%s/final/shots/control_%s_%s_room.png' % (R, p.get('control', '-'), p['id'])
  if os.path.exists(c): it['renders'] = [c, r]; it['control'] = c
  vv = lambda f: [f[:-4] + '.v%d.png' % k for k in (1, 2, 3)]
  if all(os.path.exists(v) for v in vv(r)):   # PRE_VIEWS=3: judge on the median view of each
    it['renders'] = vv(r)
    if os.path.exists(c) and all(os.path.exists(v) for v in vv(c)): it['renders'] = vv(c) + vv(r); it['control'] = vv(c)[0]
  out.append(it)
print(json.dumps(out))
PY
bash $Q/precheck.sh $R/subjects.json $R/photo
