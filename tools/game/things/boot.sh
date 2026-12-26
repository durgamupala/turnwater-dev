#!/bin/bash
# One rented machine turns nine chosen pictures into 3D models, then removes itself. Started by rent.py.
export DEBIAN_FRONTEND=noninteractive TZ=Etc/UTC HF_HUB_ENABLE_HF_TRANSFER=1; W=/workspace; mkdir -p $W/r; cd $W; exec > $W/boot.log 2>&1
gone() { for i in 1 2 3 4 5; do runpodctl remove pod $RUNPOD_POD_ID && break; sleep 10; done; }
( sleep ${KILL:-6000}; gone ) &
TOK=""; for t in "$GH1" "$GH2"; do [ -n "$t" ] && [ "$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: token $t" https://api.github.com/repos/durgamupala/agole)" = 200 ] && { TOK=$t; break; }; done
put() { # file, name
  python3 - "$1" "$2" "$TOK" <<'P'
import sys, json, base64, urllib.request
f, n, t = sys.argv[1:]; u = f'https://api.github.com/repos/durgamupala/agole/contents/pipes/things/{n}'; H = {'Authorization': 'token ' + t, 'Content-Type': 'application/json'}; B = 'claude/project-thread-jgerbs'
try: sha = json.load(urllib.request.urlopen(urllib.request.Request(u + '?ref=' + B, headers=H)))['sha']
except Exception: sha = None
d = {'message': 'things: ' + n, 'branch': B, 'content': base64.b64encode(open(f, 'rb').read()).decode()}
if sha: d['sha'] = sha
urllib.request.urlopen(urllib.request.Request(u, json.dumps(d).encode(), H, method='PUT'), timeout=300)
P
}
send() { grep -iv -e token -e authoriz $W/boot.log | tail -c 15000 > $W/log.txt; put $W/log.txt log.txt; for f in $W/r/*/raw_*.glb $W/r/*/concept_*.png $W/r/generate.log; do [ -f "$f" ] && ! grep -qxF "$f $(stat -c %s $f)" $W/.sent 2>/dev/null && { put "$f" "$(basename $(dirname $f))_$(basename $f)" && echo "$f $(stat -c %s $f)" >> $W/.sent; }; done; }
echo "started $(date -u)"; send; ( while sleep 120; do send; done ) &
git clone -q --depth 1 -b claude/project-thread-hukg42 https://github.com/durgamupala/turnwater-dev $W/src
sed -i 's/^step blender_ &$//; s/^step node_ &$//' $W/src/tools/pipes/pod/setup.sh; bash $W/src/tools/pipes/pod/setup.sh; echo "setup $? $(date -u)"
mkdir -p $W/pictures; for n in things.json round_loaf.jpg long_loaf.jpg tin_loaf.jpg plait.jpg bun.jpg coats_b.jpg coats_c.jpg bread_basket.jpg cushion.jpg; do curl -sfL https://raw.githubusercontent.com/durgamupala/turnwater-dev/claude/project-thread-jgerbs/tools/game/things/pictures/$n -o $W/pictures/$n || echo "missing $n"; done
# the pictures are made and chosen already: no new ones here
sed -i "s#^ui = json.load#zimage = lambda text, seed, prefix: '$W/pictures/' + prefix[3:].rsplit('_k', 1)[0] + '.jpg'\nui = json.load#; s#range(a.cands \* 3)#range(1)#" $W/src/tools/pipes/props/generate.py
( cd $W/ComfyUI && python3 main.py --listen 127.0.0.1 --port 8188 > $W/comfy.log 2>&1 ) &
python3 $W/src/tools/pipes/props/generate.py $W/pictures/things.json $W/ComfyUI $W/r --cands 1 --faces 60000 --tex 2048; echo "made $? $(date -u)"; tail -20 $W/comfy.log
sleep 5; send; send; gone
