#!/bin/bash
# Tribe people pod runner (one boot.sh job that lives for the whole pod, because ONLY pods take one job name).
#   bash pod.sh A|B      (A/B = which half of tribe.json; B also makes the swaddled baby)
# 1) starts ComfyUI (ONLY pods skip the shared 'comfy' line), 2) concept -> TRELLIS.2 -> rig for its people,
# 3) then follows tools/pipes/tribe/more_$POD.txt on the branch ("name: cmd" lines, run once each; a line 'end' stops).
S=/workspace/src; P=$S/tools/pipes; R=/workspace/results; L=$1
A=t_elder,t_man1,t_man2,t_man3,t_man4,t_man5,t_man6,t_woman1,t_woman2
B=t_woman3,t_woman4,t_woman5,t_woman6,t_teen1,t_teen2,t_child1,t_child2,t_child3
IDS=$([ "$L" = A ] && echo $A || echo $B)
if ! python3 -c "import sys; sys.path.insert(0,'$P/props'); import comfy; comfy.get('/system_stats')" 2>/dev/null; then
  cd /workspace/ComfyUI && (nohup python3 main.py --listen 127.0.0.1 --port 8188 > /workspace/comfy.log 2>&1 &) && sleep 5
  python3 -c "import sys; sys.path.insert(0,'$P/props'); import comfy; comfy.wait_up(); print('COMFY_UP')"; fi
cd /workspace
if [ "$L" != H ]; then   # H = heads-only pod: straight to the more_ list
if [ "$L" = B ]; then python3 $P/props/generate.py $P/people/tribe_baby.json /workspace/ComfyUI $R/tribebaby --cands 2 --model pixal3d 2>&1 | grep -E "^(OK|FAIL|CONCEPTS|GENERATE)" ; fi
SKIP_PHOTO=1 RIG_VARIANTS='1.0:0 0.3:0' PEOPLE_JSON=$P/people/tribe.json bash $P/people/run.sh $R/tribe$L --only $IDS --cands 2 --model pixal3d 2>&1 | grep -vE "^\s*$" | tail -400
echo "TRIBE_MAIN_DONE $(date -u +%T)"
fi
touch /workspace/.tribe_done_list
for i in $(seq 1 400); do
  ( cd $S && git fetch -q --depth 1 origin claude/project-thread-a7y1xc && git reset -q --hard FETCH_HEAD ) 2>/dev/null
  F=$P/tribe/more_$POD.txt; [ -f $F ] || { sleep 60; continue; }
  ran=0
  while IFS= read -r line; do n=${line%%:*}; c=${line#*: }
    [ "$line" = end ] && { echo TRIBE_END; sleep 400; runpodctl remove pod $RUNPOD_POD_ID; exit 0; }   # wait for the 5-min result push, then stop paying   # 20 Dec: 'end' only after every line above it ran (tr5 ended before heads)
    [ -z "$n" ] || [ "${n:0:1}" = "#" ] || [ "$line" = "$n" ] && continue
    grep -qx "$n" /workspace/.tribe_done_list && continue
    echo "== tribe $n $(date -u +%T)"; cp -r $P/tribe /tmp/tribe_run_$n
    ( cd /workspace && timeout 5400 bash -c "$c" ) > $R/tribe_$n.log 2>&1; echo "== tribe $n rc=$? $(date -u +%T)"
    echo $n >> /workspace/.tribe_done_list; ran=1; break
  done < $F
  [ $ran = 0 ] && sleep 60
done
