#!/bin/bash
# Real scan -> shared SOMA skeleton -> walking. ~10 min CPU.
# usage: chain.sh SCAN_LOD2.obj SCAN_LOD1.obj SCAN_LOD1_diffuse.png OUTDIR
# Scans: HSRD-100 (CC-BY-4.0, credit Digital Reality Lab). Never commit scan meshes, textures or renders (repo is public).
set -e
H=$(cd "$(dirname "$0")" && pwd); PY=${KIN_PY:-/tmp/kin/bin/python}; O=$4; mkdir -p "$O"
$PY "$H/fit_scan_soma.py" "$1" "$O/fit.npz" ${FIT_ITERS:-700}
$PY "$H/refine_hands.py" "$1" "$O/fit.npz" "$O/fit_hands.npz" ${HAND_ITERS:-300}
$PY "$H/fit_look.py" "$O/fit_hands.npz" "$1" "$O/fit_vs_scan.png"
$PY "$H/walk_demo.py" "$O/fit_hands.npz" "$2" "$3" "$O/walk.png"
