#!/bin/bash
# GPU pod job (NOT RUN YET): text -> SOMA motion clips with NVIDIA Kimodo.
# Code Apache-2.0; weights NVIDIA Open Model Licence (commercial use allowed).
# Needs ~17 GB VRAM, or <3 GB with TEXT_ENCODER_DEVICE=cpu.
# usage: kimodo_gen.sh OUTDIR [clips.tsv]   (tsv: name<TAB>seconds<TAB>prompt)
set -e
O=$1; LIST=${2:-$(dirname "$0")/clips.tsv}; mkdir -p "$O"
[ -d /workspace/kimodo ] || git clone --depth 1 https://github.com/nv-tlabs/kimodo /workspace/kimodo
pip -q install -e /workspace/kimodo
MODEL=${KIMODO_MODEL:-Kimodo-SOMA-RP-v1.2}
while IFS=$'\t' read -r name secs prompt; do
  [ -z "$name" ] || [ "${name:0:1}" = "#" ] && continue
  kimodo_gen "$prompt" --model "$MODEL" --duration "$secs" --output "$O/$name" --bvh || echo "FAIL $name" >> "$O/fails.txt"
done < "$LIST"
ls "$O"
