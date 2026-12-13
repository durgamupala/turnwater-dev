#!/bin/bash
# CPU pre-check of a sound round (13 Dec: pods are scarce): the pod round's routes and gates against real-recording refs
# that pods already built and pushed (cpu_refs.py), without CLAP (pod only). A cue marked PRECHECK_PASS here still needs
# the pod round for CLAP; a cue that fails here is fixed on CPU first and not sent to a pod.
# usage: bash precheck.sh PUSHED OUT [cue ...]   (PUSHED = checkout of the agole results branch)
set -e; S=$(cd "$(dirname "$0")" && pwd); P=$1; O=$2; shift 2; mkdir -p $O
export SHIP=$O/ship NO_CLAP=1
python3 $S/cpu_refs.py $S/cues.json $P $O $SHIP
C=${*:-$(python3 -c "import json;print(' '.join(json.load(open('$O/refs/ref_feats.json'))))")}
python3 $S/synth.py $S/cues.json $O/synth $C > /dev/null
python3 $S/real_build.py $S/cues.json $O/refs $O/real $C > /dev/null
LP=$(python3 -c "import json;L={c['id'] for c in json.load(open('$S/cues.json'))['cues'] if c['kind']=='loop'};print(' '.join(x for x in '$C'.split() if x in L))")
[ -n "$LP" ] && LOOP_MODE=single python3 $S/real_build.py $S/cues.json $O/refs $O/real1 $LP > /dev/null   # no cue list = every cue
for v in synth real real1; do [ -d $O/$v ] && python3 $S/gates.py $S/cues.json $O/$v $O/refs/ref_feats.json > $O/gates_$v.log; done
python3 $S/pick.py $S/cues.json $O/final $(for v in real real1 synth; do [ -d $O/$v ] && echo $O/$v; done)   # ties without CLAP go to the real route (CLAP on the pods never heard our synth as real)
python3 $S/sheet.py $S/cues.json $O/final $O/refs $O/sheet.jpg > /dev/null 2>&1 || echo "sheet failed"
