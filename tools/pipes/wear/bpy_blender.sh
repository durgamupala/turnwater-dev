#!/bin/bash
# "blender -b -P script.py -- args" shim over bpy_run.sh (for shared qa runners that call Blender themselves,
# e.g. qa/world_rules.py with BLENDER_CMD=.../bpy_blender.sh)
D=$(cd "$(dirname "$0")" && pwd); while [ $# -gt 0 ]; do case $1 in -b) shift;; -P) S=$2; shift 2; break;; *) shift;; esac; done
exec bash $D/bpy_run.sh "$S" "$@"
