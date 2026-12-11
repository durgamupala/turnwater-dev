#!/bin/bash
# Invention assemblies (owner 11 Dec 12:55): each engine invention built as a full physical design (parts, joints,
# bolts/nuts/pins/pegs/lashings/bearings) from asm/specs/*.json, through the same craft -> fit -> shots path, judged on
# function (fit + build checks + moving joints), real-looking MATERIALS (crops vs close-up material photos, colour,
# sheen, patches, pasted) and the item checklist; never on likeness to known objects. Writes a theory page per item.
#   bash run.sh RESULTS_DIR [id ...]
SPECS=$(cd "$(dirname "$0")" && pwd)/specs IMG=0 CRAFTS=${CRAFTS:-1} exec bash "$(cd "$(dirname "$0")" && pwd)/../run.sh" "$@"
