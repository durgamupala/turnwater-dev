#!/bin/bash
# Own-pod job for Ama's coiled hair (owner tapped 20 Dec 11:44 UTC: 1 A6000 up to 2 h). Runs ALONE on its pod (not the
# shared queue, whose untagged lines would also run here). Deliverables pushed to agole $OUT_BRANCH pipes/$POD/results:
#   8 close-up sides at 1080x1260 (~240k strands, 384 spp, no denoiser) + a 3 s wind clip (mp4) + rings.npy for cards.
# Env: GH1/GH2 tokens, SRC_BRANCH (this repo), OUT_BRANCH (agole), POD, KILL (s). Renders hold the scanned person's face:
# they go to the PRIVATE agole repo only, never to this public repo.
export DEBIAN_FRONTEND=noninteractive TZ=Etc/UTC; W=/workspace; mkdir -p $W/results; cd $W; exec > $W/boot.log 2>&1
TOK=""; for t in "$GH1" "$GH2"; do [ -n "$t" ] || continue; h=$(printf 'x-access-token:%s' "$t" | base64 -w0)
  GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $h" git ls-remote https://github.com/durgamupala/agole HEAD > /dev/null 2>&1 && { TOK=$h; break; }; done
echo "token ok: $([ -n "$TOK" ] && echo yes || echo no)"
GG() { GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $TOK" git "$@"; }
git config --global user.name Claude; git config --global user.email noreply@anthropic.com
GG clone -q --depth 1 -b $OUT_BRANCH https://github.com/durgamupala/agole $W/out; git clone -q --depth 1 -b $SRC_BRANCH https://github.com/durgamupala/turnwater-dev $W/src
report() { for i in 1 2 3 4 5; do
    ( cd $W/out && GG fetch -q --depth 1 origin $OUT_BRANCH && git reset -q --hard FETCH_HEAD ) > /dev/null 2>&1
    D=$W/out/pipes/$POD; rm -rf $D; mkdir -p $D/results; { date -u; echo "$1"; nvidia-smi --query-gpu=name,utilization.gpu,memory.used --format=csv,noheader; } > $D/status.txt
    tail -c 30000 $W/boot.log | grep -iv -e token -e authoriz > $D/boot.log; cp $W/results/*.jpg $W/results/*.mp4 $W/results/*.json $D/results/ 2>/dev/null
    ( cd $W/out && git add -A pipes/$POD && git commit -qm "hair pod $POD: $1" ) > /dev/null 2>&1
    ( cd $W/out && GG push -q origin HEAD:$OUT_BRANCH ) > /dev/null 2>&1 && return 0; sleep $((RANDOM % 20 + 5)); done; }
report started; ( while sleep 300; do report running; done ) &
( sleep ${KILL:-7200}; report timeout; runpodctl remove pod $RUNPOD_POD_ID ) &
set -x
apt-get update -qq && apt-get install -y -qq libxi6 libxkbcommon0 libsm6 libxrender1 libgl1 libegl1 ffmpeg fonts-dejavu-core > /dev/null
pip install -q uv && uv venv -q -p 3.13 $W/bv && VIRTUAL_ENV=$W/bv uv pip install -q bpy==5.3.1 numpy scipy pillow
B=$W/bv/bin/python; H=$W/src/tools/pipes/humans/hair; echo '{"scans":[{"id":"HSR0102-Body-042"}]}' > $W/s.json
python3 $W/src/tools/pipes/humans/scan/fetch.py $W/s.json $W/hs lod0 || python3 $W/src/tools/pipes/humans/scan/fetch.py $W/s.json $W/hs lod1
S=$W/hs/HSR0102-Body-042; OBJ=$(ls $S/*.obj | head -1); TEX=$(ls $S/*diffuse*.png | head -1); echo "scan $OBJ $TEX"
report "renders"
REQUIRE_GPU=1 $B $H/coil_fibres.py -- $OBJ $TEX $W/r.blend --rings ${RINGS:-6000} --per ${PER:-40} --K 64 --shot $W/results/side --spp ${SPP:-384} \
  --w 1080 --h 1260 --dist 1.15 --views 0,45,90,135,180,-135,-90,-45 --wind 72 --wspp 128 > $W/results/coil.log 2>&1; echo "coil rc=$?"
grep -e COIL_FIBRES -e CYCLES_DEVICE $W/results/coil.log | tee $W/results/report.json
cp $W/r_rings.npy $W/results/ 2>/dev/null
cd $W/results && ffmpeg -y -loglevel error -framerate 24 -i side_wind_%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 ama_hair_wind.mp4
$B - <<'PY'
from PIL import Image; import glob
for f in glob.glob('/workspace/results/side_*.png'):
  if '_wind_' not in f: Image.open(f).convert('RGB').save(f[:-4] + '.jpg', quality=92)
fs = sorted(glob.glob('/workspace/results/side_*.jpg')); ims = [Image.open(f).resize((540, 630)) for f in fs]
o = Image.new('RGB', (540 * 4, 630 * 2)); [o.paste(im, (540 * (i % 4), 630 * (i // 4))) for i, im in enumerate(ims)]; o.save('/workspace/results/ama_hair_8_sides.jpg', quality=90)
PY
report "done"; runpodctl remove pod $RUNPOD_POD_ID
