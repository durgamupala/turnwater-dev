#!/bin/bash
# Wait until the other pods have pushed their final props, then copy every final glb into one folder.
#   bash gather.sh DEST POD/BATCH [POD/BATCH ...]     (paths under pipes/ on the agole output branch)
W=/workspace; D=$1; shift; mkdir -p $D
h=$(printf 'x-access-token:%s' "$GH1" | base64 -w0)
for i in $(seq 1 90); do
  ok=1; ( cd $W/out && GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $h" git pull -q --rebase origin $OUT_BRANCH ) > /dev/null 2>&1
  for pb in "$@"; do [ -f $W/out/pipes/$pb/final/best.json ] || ok=0; done
  [ $ok = 1 ] && break; sleep 60
done
for pb in "$@"; do cp $W/out/pipes/$pb/final/*.glb $D/ 2>/dev/null; done
ls $D
