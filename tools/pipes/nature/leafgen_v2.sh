#!/bin/bash
# GPU pod job (plants20): photo-real leaf-spray atlases for the valley trees, hazel, reed and meadow grass heads.
#   bash leafgen_v2.sh OUT_DIR [ids...]   (needs ComfyUI up on :8188 with Z-Image-Turbo; run after setup + comfy)
# Each id -> OUT_DIR/<id>/<id>_atlas.png, leafgen.json and cands/*.png (raw candidates, re-cut on CPU with leafcut.py).
set -u
P=$(cd "$(dirname "$0")" && pwd); OUT=$1; shift
IDS=${*:-oak_v2 birch_v2 alder_v2 hazel_v2 reed_v2 grass_v2}
mkdir -p "$OUT"; python3 -c "import open_clip, torch; assert torch.cuda.is_available()" || { echo "LEAFGEN_V2 FAIL no CUDA/open_clip"; exit 1; }
fail=0
for id in $IDS; do
  [ -s "$OUT/$id/${id}_atlas.png" ] && continue
  LEAF_CANDS=${LEAF_CANDS:-16} python3 "$P/leafgen.py" "$P/leafspec_v2.json" "$id" "$OUT/$id" /workspace/ComfyUI > "$OUT/$id.log" 2>&1 || { echo "LEAFGEN FAIL $id"; fail=1; }
  grep -h "^LEAFGEN" "$OUT/$id.log" || tail -5 "$OUT/$id.log"
done
[ $fail = 0 ] && echo LEAFGEN_V2_DONE
exit $fail
