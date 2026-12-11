#!/bin/bash
# Refresh the vendored engine data from an agole checkout: sync_engines.sh AGOLE_DIR
#   matter.json + information.py from branch veyra-engines-1128 (tools/veyra), open_invention.json from the World Clock branch.
set -e; A=$1; D=$(cd "$(dirname "$0")" && pwd)/engine_data
git -C $A fetch -q origin veyra-engines-1128 claude/project-thread-vcvk3p
git -C $A show origin/veyra-engines-1128:tools/veyra/data/matter.json > $D/matter.json
git -C $A show origin/veyra-engines-1128:tools/veyra/engines/information.py > $D/information.py
mkdir -p $D/engines; touch $D/engines/__init__.py
git -C $A show origin/veyra-engines-1128:tools/veyra/engines/circuits.py > $D/engines/circuits.py
git -C $A show origin/veyra-engines-1128:tools/veyra/engines/physics.py | sed "s|DATA = os.path.join(os.path.dirname(HERE), 'data', 'matter.json')|DATA = os.path.join(os.path.dirname(HERE), 'matter.json')   # vendored: engine_data/matter.json|" > $D/engines/physics.py
git -C $A show origin/claude/project-thread-vcvk3p:tools/turnwater/clock/open_invention.json > $D/open_invention.json
echo "matter.json, information.py, engines/circuits.py + physics.py: agole veyra-engines-1128 $(git -C $A rev-parse --short origin/veyra-engines-1128)
open_invention.json: agole claude/project-thread-vcvk3p $(git -C $A rev-parse --short origin/claude/project-thread-vcvk3p)
Refresh with minds/sync_engines.sh AGOLE_DIR." > $D/SOURCE.txt; cat $D/SOURCE.txt
