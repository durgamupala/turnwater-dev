#!/bin/bash
# CPU runner without a Blender install: Blender as a Python module (pip bpy==4.2.0 on python3.11, e.g. /tmp/bpyenv).
#   BLENDER="bash tools/pipes/wear/bpy_run.sh" bash run.sh ...   (accepts "script.py -- args" like blender -b -P)
PY=${BPY_PYTHON:-/tmp/bpyenv/bin/python}; S=$1; shift; [ "$1" = "--" ] && shift
$PY - "$S" "$@" <<'PYEOF'
import sys; s = sys.argv[1]; sys.argv = ['blender', '-b', '-P', s, '--'] + sys.argv[2:]
exec(compile(open(s).read(), s, 'exec'), {'__name__': '__main__', '__file__': s})
PYEOF
