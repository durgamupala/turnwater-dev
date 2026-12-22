#!/bin/bash
# run2.sh TAG "STOOP" VIEWS : any clip (CLIP, FRAC, MOT env)
cd /tmp/fac/tools/pipes/humans/factory
FAR_DIST=${FD:-3.6} FAR_LENS=${FL:-32} FAR_CZ=${CZ:-1.75} FAR_TZ=${TZ:-1.0} MOTION=${MOT:-/tmp/dv/combat_v6r.glb} NOFINGERS=1 ROTONLY=1 SPP=${SPP:-12} VIEWS="${3:-0 90}" STOOP="$2" BPY_PYTHON=/tmp/bpy42/bin/python timeout 900 bash /tmp/w8/tools/pipes/wear/bpy_run.sh far_local.py -- ${GLB} /tmp/jd/st/$1.jpg ${CLIP:-Dodge_L} ${FRAC:-0.3} 2>&1 | grep -i "^FAR\|error" | head -2
