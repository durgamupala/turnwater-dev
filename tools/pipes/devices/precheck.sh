#!/bin/bash
# CPU photo pre-check for devices items (13 Dec: queue only PASS / NO_REFS to the pods). Same make + wear + room shot
# (fewer samples) + real control through the same room shot as devices/run.sh, then the shared qa/precheck.sh
# (photo_ref.py on CPU with every pod's pushed refcache).
#   BL=/tmp/bpyenv/bin/python bash tools/pipes/devices/precheck.sh id[,id...] [OUT=/tmp/devpre]
# The Blender here is the bpy module (python), so scripts run as `$BL script.py -- args` (segfault at exit is harmless).
P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; BL=${BL:-/tmp/bpyenv/bin/python}; R=${2:-/tmp/devpre}; S=${PRE_SAMPLES:-64}
export TABLE_SAT=${TABLE_SAT:-0.75}   # same as devices/run.sh (oak table saturation)
mkdir -p $R/final/shots $R/controls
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
    cm=; [ "$place" = wall ] && cm="MOUNT=wall"; env $shotenv $cm ROOM=$room PLACE=$place SAMPLES=$S $BL $(dirname $P)/household/room_shot.py -- $d/$ctl.gltf $R/final/shots/control_${ctl}_${id}_room.png 720 > /dev/null 2>&1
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
  out.append(it)
print(json.dumps(out))
PY
bash $Q/precheck.sh $R/subjects.json $R/photo
