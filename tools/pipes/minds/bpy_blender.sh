#!/bin/bash
# A blender-like command line on top of a python that has the bpy module (CPU tests without a Blender install):
#   BPY_PYTHON=/tmp/bpyenv/bin/python bpy_blender.sh -b -P script.py -- args
a=(); s=""; while [ $# -gt 0 ]; do case "$1" in -b) shift;; -P) s="$2"; shift 2;; *) a+=("$1"); shift;; esac; done
exec ${BPY_PYTHON:-python3} "$s" "${a[@]}"
