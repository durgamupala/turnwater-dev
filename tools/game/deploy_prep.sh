#!/bin/bash
# Prune game/dist for publishing: keep only freeze glbs whose id the shipped JS names; drop the render-match plates.
set -e; D=${1:-game/dist}
rm -rf "$D/match"  # keep dist/audio (loaded per scene)
for f in "$D"/freeze/*.glb; do id=$(basename "$f" .glb); grep -qF "\"$id\"" "$D"/assets/*.js || grep -qF "'$id'" "$D"/assets/*.js || grep -qF "$id" "$D"/assets/*.js || { rm "$f"; echo "pruned $id"; }; done | wc -l | sed 's/^/pruned glbs: /'
du -sh "$D"
