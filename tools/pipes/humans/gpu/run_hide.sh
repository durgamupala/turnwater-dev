#!/bin/bash
# Pod job: Ama's scanned tee/jeans/sneakers -> stitched hide clothes by GPU image repaint, keeping the scan's folds.
# Pass A: 8 full-figure views repainted (Z-Image Turbo, denoise DA) and baked back at grid res into the CPU hide
# texture (scan_reclothe.py). Pass B: 24 close crops (top/legs/feet x 8 yaws) of the pass-A figure at low denoise DB
# for detail. Delivers texA.jpg, texB.jpg, ama_hideA/B.glb (rig with new texture + backing recoloured), sheets.
#   bash run_hide.sh OUTDIR
set -u; G=$(cd $(dirname $0); pwd); B=${BLENDER:-/workspace/blender/blender}; IN=${AMA_IN:-/workspace/ama_in}; R=${1:-/workspace/results/amahide}
mkdir -p $R; bash $G/fetch_in.sh $IN || { echo "FAIL fetch inputs"; exit 1; }
nvidia-smi --query-gpu=name,memory.used --format=csv,noheader
st() { echo "== $1 $(date -u +%T)"; }
st viewsA; $B -b -P $G/views.py -- $IN/scan42f.glb $IN/tex_hide.jpg $IN/clsmap.png $R/a ${SETA:-quad} 2>&1 | grep -E 'VIEWS|UVFIX|Error'
st zgenA; ZCLS=${ZCLSA:-4,5} python3 $G/zgen.py $R/a ${DA:-0.5} || { echo "FAIL zgen A"; exit 1; }
st bakeA; BAKE_CLS=${ZCLSA:-4,5} BAKE_GROW=${GROW:-10} $B -b -P $G/bake.py -- $IN/tex_hide.jpg $IN/clsmap.png $R/texA.jpg $R/a 2>&1 | grep -E 'BAKE|Error'
st swapA; $B -b -P $G/swap_tex.py -- $IN/ama_rig.glb $R/texA.jpg $IN/clsmap.png $R/ama_hideA.glb 2>&1 | grep -E 'BACKING|SWAP_DONE|Error'
st viewsB; $B -b -P $G/views.py -- $IN/scan42f.glb $R/texA.jpg $IN/clsmap.png $R/b ${SETB:-bands4} 2>&1 | grep -E 'VIEWS|Error'
st zgenB; python3 $G/zgen.py $R/b ${DB:-0.3} || echo "FAIL zgen B (pass A stands)"
st bakeB; [ -f $R/b/top_0_g.png ] && BAKE_GRID=8192 BAKE_GROW=${GROW:-10} $B -b -P $G/bake.py -- $R/texA.jpg $IN/clsmap.png $R/texB.jpg $R/b 2>&1 | grep -E 'BAKE|Error'
[ -f $R/texB.jpg ] && { st swapB; $B -b -P $G/swap_tex.py -- $IN/ama_rig.glb $R/texB.jpg $IN/clsmap.png $R/ama_hideB.glb 2>&1 | grep -E 'BACKING|SWAP_DONE|Error'; }
# keep the push small: drop the exr/class renders and the coverage arrays (base/repaint pngs + sheets stay)
rm -f $R/*/*_u.exr $R/*/*_m.png $R/*.npy; rm -f /workspace/ComfyUI/input/a_* /workspace/ComfyUI/input/b_*
ls -la $R; [ -f $R/ama_hideA.glb ] && echo HIDE_OK
