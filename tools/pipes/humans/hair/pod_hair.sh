#!/bin/bash
# Own-pod job for Ama's coiled hair (owner tapped 20 Dec 11:44 UTC: 1 A6000 up to 2 h). Runs ALONE on its pod (not the
# shared queue, whose untagged lines would also run here). Deliverables pushed to agole $OUT_BRANCH pipes/$POD/results:
#   8 close-up sides at 1080x1260 (~240k strands, 384 spp, no denoiser) + a 3 s wind clip (mp4) + rings.npy for cards.
# Env: GH1/GH2 tokens, SRC_BRANCH (this repo), OUT_BRANCH (agole), POD, KILL (s). Renders hold the scanned person's face:
# they go to the PRIVATE agole repo only, never to this public repo.
export DEBIAN_FRONTEND=noninteractive TZ=Etc/UTC; W=/workspace; mkdir -p $W/results; cd $W; exec > $W/boot.log 2>&1
export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never
# results go up through the GitHub contents API one file at a time (20 Dec: hairama1 cloned the whole agole tree first,
# 25+ min with no sign of life; the hukg42 boot learned the same on 15-16 Dec). No agole clone at all.
RAWT=""; for t in "$GH1" "$GH2"; do [ -n "$t" ] || continue
  [ "$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: token $t" https://api.github.com/repos/durgamupala/agole)" = 200 ] && { RAWT=$t; break; }; done
echo "token ok: $([ -n "$RAWT" ] && echo yes || echo no)"
put() {   # put LOCAL_FILE NAME : create/replace pipes/$POD/NAME on $OUT_BRANCH
  local u=https://api.github.com/repos/durgamupala/agole/contents/pipes/$POD/$2 sha
  sha=$(curl -s -H "Authorization: token $RAWT" "$u?ref=$OUT_BRANCH" | python3 -c "import sys,json;print(json.load(sys.stdin).get('sha',''))" 2>/dev/null)
  python3 -c "import sys,json,base64;d={'message':'hair pod $POD: $2','branch':'$OUT_BRANCH','content':base64.b64encode(open(sys.argv[1],'rb').read()).decode()};s=sys.argv[2]
if s: d['sha']=s
json.dump(d,open('/tmp/put.json','w'))" "$1" "$sha"
  curl -s -o /dev/null -w "put $2 %{http_code}\n" -X PUT -H "Authorization: token $RAWT" -H "Content-Type: application/json" "$u" --data-binary @/tmp/put.json; }
report() { { date -u; echo "$1"; nvidia-smi --query-gpu=name,utilization.gpu,memory.used --format=csv,noheader; } > $W/status.txt; put $W/status.txt status.txt
  grep -iv -e token -e authoriz $W/boot.log | tail -c 30000 > $W/boot_pub.log; put $W/boot_pub.log boot.log; }
git clone -q --depth 1 -b $SRC_BRANCH https://github.com/durgamupala/turnwater-dev $W/src; echo "src clone $?"
report started; ( while sleep 300; do report running; done ) &
( sleep ${KILL:-7200}; report timeout; runpodctl remove pod $RUNPOD_POD_ID ) &
set -x
apt-get update -qq && apt-get install -y -qq libxi6 libxkbcommon0 libsm6 libxrender1 libgl1 libegl1 ffmpeg fonts-dejavu-core > /dev/null
pip install -q uv && uv venv -q -p 3.13 $W/bv && VIRTUAL_ENV=$W/bv uv pip install -q bpy==5.3.1 numpy scipy pillow
B=$W/bv/bin/python; H=$W/src/tools/pipes/humans/hair; echo '{"scans":[{"id":"HSR0102-Body-042"}]}' > $W/s.json
python3 $W/src/tools/pipes/humans/scan/fetch.py $W/s.json $W/hs lod1
S=$W/hs/HSR0102-Body-042; OBJ=$(ls $S/*.obj | head -1); TEX=$(ls $S/*diffuse*.png | head -1); echo "scan $OBJ $TEX"
report "renders"
REQUIRE_GPU=1 $B $H/coil_fibres.py -- $OBJ $TEX $W/r.blend --rings ${RINGS:-6000} --per ${PER:-40} --K 64 --shot $W/results/side --spp ${SPP:-384} \
  --w 1080 --h 1260 --dist 1.15 --views 0,45,90,135,180,-135,-90,-45 --wind 72 --wspp 128 > $W/results/coil.log 2>&1; echo "coil rc=$?"
grep -e COIL_FIBRES -e CYCLES_DEVICE $W/results/coil.log | tee $W/results/report.json
cp $W/r_rings.npy $W/results/ 2>/dev/null; report rendered
cd $W/results && ffmpeg -y -loglevel error -framerate 24 -i side_wind_%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 ama_hair_wind.mp4
$B - <<'PY'
from PIL import Image; import glob
for f in glob.glob('/workspace/results/side_*.png'):
  if '_wind_' not in f: Image.open(f).convert('RGB').save(f[:-4] + '.jpg', quality=92)
fs = sorted(glob.glob('/workspace/results/side_*.jpg')); ims = [Image.open(f).resize((540, 630)) for f in fs]
o = Image.new('RGB', (540 * 4, 630 * 2)); [o.paste(im, (540 * (i % 4), 630 * (i // 4))) for i, im in enumerate(ims)]; o.save('/workspace/results/ama_hair_8_sides.jpg', quality=90)
PY
for f in $W/results/*.jpg $W/results/*.mp4 $W/results/report.json $W/results/r_rings.npy; do [ -f "$f" ] && put "$f" "results/$(basename $f)"; done
tail -c 20000 $W/results/coil.log > $W/coil_tail.log; put $W/coil_tail.log results/coil_tail.log
report "done"; runpodctl remove pod $RUNPOD_POD_ID
