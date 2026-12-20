#!/bin/bash
# Scan-derived people glbs live only in PRIVATE agole (kept out of this public repo); builds fetch them here.
# Usage: bash tools/game/fetch_people.sh   (needs gh with agole access)
set -e; cd "$(dirname "$0")/../../game/public/people/tribe"
AMA_REF=${AMA_REF:-225e515}
for f in ama_era1_lod0.glb ama_era1_lod1.glb; do
  gh api -H "Accept: application/vnd.github.raw" "repos/durgamupala/agole/contents/ama_game/$f?ref=$AMA_REF" > "$f.tmp" && head -c 4 "$f.tmp" | grep -q glTF && mv "$f.tmp" "$f" && echo "$f $(stat -c %s "$f")"
done
