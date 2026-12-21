#!/bin/bash
# Scan-derived people glbs live only in PRIVATE agole (kept out of this public repo); builds fetch them here.
# Usage: bash tools/game/fetch_people.sh   (needs gh with agole access)
set -e; cd "$(dirname "$0")/../../game/public/people/tribe"
# v9 (ku2jai d9b58a6, people supervisor passed LOD0 at 6 m+; its LOD1 failed, so the manifest has no Ama lod1 = LOD0 at every distance; v8 = 420c0ac AMA_SRC=ama_era1_v8_) is saved under the game's fixed names.
# Fallback v4: AMA_REF=225e515 AMA_SRC=ama_era1_
AMA_REF=${AMA_REF:-d9b58a6}; AMA_SRC=${AMA_SRC:-ama_era1_v9_}
for l in lod0 lod1; do f=ama_era1_$l.glb
  gh api -H "Accept: application/vnd.github.raw" "repos/durgamupala/agole/contents/ama_game/${AMA_SRC}$l.glb?ref=$AMA_REF" > "$f.tmp" && head -c 4 "$f.tmp" | grep -q glTF && mv "$f.tmp" "$f" && echo "$f $(stat -c %s "$f")"
done
