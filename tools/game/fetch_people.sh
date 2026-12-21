#!/bin/bash
# Scan-derived people glbs live only in PRIVATE agole (kept out of this public repo); builds fetch them here.
# Usage: bash tools/game/fetch_people.sh   (needs gh with agole access)
set -e; cd "$(dirname "$0")/../../game/public/people/tribe"
# v8 (ku2jai 420c0ac polish of b29f5db, launch lead passed at 6 m+; v7b = 3c9a3cd AMA_SRC=ama_era1_v7b_) is saved under the game's fixed names ama_era1_lod0/1.glb.
# Fallback v4: AMA_REF=225e515 AMA_SRC=ama_era1_
AMA_REF=${AMA_REF:-420c0ac}; AMA_SRC=${AMA_SRC:-ama_era1_v8_}
for l in lod0 lod1; do f=ama_era1_$l.glb
  gh api -H "Accept: application/vnd.github.raw" "repos/durgamupala/agole/contents/ama_game/${AMA_SRC}$l.glb?ref=$AMA_REF" > "$f.tmp" && head -c 4 "$f.tmp" | grep -q glTF && mv "$f.tmp" "$f" && echo "$f $(stat -c %s "$f")"
done
