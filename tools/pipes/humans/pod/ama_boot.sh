#!/bin/bash
# Single-purpose pod for the Ama face renders (face/skin thread, 20 Dec; owner OK'd 1 A6000 ~3 h on the thread card).
# Inputs are PRIVATE (real scan): prepped blends on the private agole branch claude/project-thread-ku2jai/ama_face_pod.
# Renders: close (5 portraits, 512 spp), sides (8 sides of the game build in idle), turn (120-frame turntable -> mp4).
# Pushes jpg/mp4 results to agole pipes/$POD on the same branch after every stage, then removes itself.
# Env: GH1/GH2 tokens, POD, KILL (s), MODES (default "close sides turn").
W=/workspace; mkdir -p $W/res; cd $W; exec > $W/ama.log 2>&1
BR=claude/project-thread-ku2jai; MODES=${MODES:-close sides turn}
export GIT_TERMINAL_PROMPT=0 DEBIAN_FRONTEND=noninteractive TZ=Etc/UTC
TOK=""; for t in "$GH1" "$GH2"; do [ -n "$t" ] || continue; h=$(printf 'x-access-token:%s' "$t" | base64 -w0)
  git -c http.https://github.com/.extraHeader="Authorization: Basic $h" ls-remote https://github.com/durgamupala/agole HEAD > /dev/null 2>&1 && { TOK=$h; RAWT=$t; break; }; done
echo "token ok: $([ -n "$TOK" ] && echo yes || echo no)"
bye() { echo "$(date -u +%T) bye"; runpodctl remove pod $RUNPOD_POD_ID || runpodctl stop pod $RUNPOD_POD_ID; }
( sleep ${KILL:-10800}; echo KILL; report; bye ) &
marker() { curl -s -o /dev/null -X PUT -H "Authorization: token $RAWT" -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/durgamupala/agole/contents/pipes/$POD/marker_$1.txt \
  -d "{\"message\":\"$POD $1\",\"branch\":\"$BR\",\"content\":\"$(printf '%s %s\n' "$1" "$(date -u)" | base64 -w0)\"}"; }
marker booting
git -c http.https://github.com/.extraHeader="Authorization: Basic $TOK" clone -q --depth 1 -b $BR https://github.com/durgamupala/agole $W/in; echo "clone $?"
git -C $W/in config http.https://github.com/.extraHeader "Authorization: Basic $TOK"; git -C $W/in config user.name Claude; git -C $W/in config user.email noreply@anthropic.com
report() { mkdir -p $W/in/pipes/$POD; cp $W/ama.log $W/in/pipes/$POD/ 2>/dev/null; cp -r $W/res/. $W/in/pipes/$POD/ 2>/dev/null
  ( cd $W/in && git add pipes/$POD && git commit -q -m "pod $POD: Ama face renders $(date -u +%T)" && for i in 1 2 3; do git pull -q --rebase origin $BR; git push -q origin HEAD:$BR && break; sleep 10; done ); echo "$(date -u +%T) report $?"; }
apt-get update -q > /dev/null; apt-get install -y -q libxi6 libxrender1 libxkbcommon0 libsm6 libgl1 libxxf86vm1 libxfixes3 libegl1 ffmpeg > /dev/null; echo "apt $?"
for v in 5.3.1 5.3.0 5.2.2 5.2.1 5.2.0 5.1.1 5.0.1; do m=${v%.*}
  curl -sfL https://download.blender.org/release/Blender$m/blender-$v-linux-x64.tar.xz -o b.tar.xz && tar xf b.tar.xz && mv blender-$v-linux-x64 blender && { echo "blender $v"; break; }; done
rm -f b.tar.xz; BL=$W/blender/blender; [ -x $BL ] || { echo "NO BLENDER"; report; bye; exit 1; }
P=$W/in/ama_face_pod; cat $P/ama_close.blend.part* > $W/close.blend; cat $P/ama_game_idle.blend.part* > $W/game.blend
SKY=$W/sky.hdr; curl -sL https://raw.githubusercontent.com/durgamupala/turnwater-dev/claude/project-thread-ku2jai/public/sky/env_late_afternoon.hdr -o $SKY; ls -la $W/*.blend $SKY
marker rendering; nvidia-smi --query-gpu=name,memory.total --format=csv
for m in $MODES; do
  echo "$(date -u +%T) stage $m"
  case $m in
    close) SPP=${CLOSE_SPP:-512} RX=1600 RY=2000 $BL -b -P $P/render_ama.py -- $W/close.blend $SKY $W/r_close close ;;
    sides) SPP=${SIDE_SPP:-256} RX=1000 RY=2000 $BL -b -P $P/render_ama.py -- $W/game.blend $SKY $W/r_sides sides ;;
    turn) FRAMES=${FRAMES:-120} TURN_SPP=${TURN_SPP:-160} $BL -b -P $P/render_ama.py -- $W/close.blend $SKY $W/r_turn turn
      ffmpeg -y -loglevel error -framerate 24 -i $W/r_turn/turn_%03d.png -c:v libx264 -crf 18 -pix_fmt yuv420p $W/res/ama_turntable.mp4 ;;
  esac 2>&1 | grep -E "SHOT|DEVICES|rror|DONE|Traceback" 
  for f in $W/r_$m/*.png; do [ -f "$f" ] || continue; b=$(basename $f .png); [ $m = turn ] && [ $((10#${b#turn_} % 20)) -ne 0 ] && continue
    python3 -c "from PIL import Image; Image.open('$f').convert('RGB').save('$W/res/${m}_$b.jpg', quality=94)" 2>/dev/null || ffmpeg -y -loglevel error -i $f -q:v 2 $W/res/${m}_$b.jpg; done
  report
done
marker done; report; bye
