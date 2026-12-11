#!/bin/bash
# CPU stand-in for `blender -b -P script -- args` using the bpy module venv
a=(); while [ $# -gt 0 ]; do case "$1" in -b) shift;; -P) a+=("$2"); shift 2;; *) a+=("$1"); shift;; esac; done
exec ${BL:-/tmp/bpyenv/bin/python} "${a[@]}"
