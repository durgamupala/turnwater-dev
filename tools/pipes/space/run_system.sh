#!/bin/bash
# Veyra's star system: derive orbits/light/temperatures from physics, gate them, draw the map (CPU, seconds).
#   bash run_system.sh OUT
set -e
P=$(cd "$(dirname "$0")" && pwd); OUT=${1:-/tmp/system}; PY=${PY:-python3}
mkdir -p $OUT
$PY $P/system.py $OUT
$PY $P/system_gates.py $OUT/system_gates.json
