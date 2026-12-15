#!/bin/bash
# Photo-fetch-only pod job (no Blender): fetch the real reference photos for works items and render qa/ref_audit.py
# eye-check sheets. Refs land in /workspace/results/refcache (pushed), so CPU pre-checks can use them afterwards.
# Usage: works/refs.sh OUT id [id...]
set -u
O=$1; shift; P=$(cd "$(dirname "$0")/.." && pwd); mkdir -p $O
python3 - "$P/works/specs" "$@" > $O/subjects.json <<'PY'
import json, sys
out = []
for i in sys.argv[2:]:
  ph = json.load(open('%s/%s.json' % (sys.argv[1], i)))['photo']
  out.append({'id': i, 'query': ph['query'], 'n': 24, 'renders': [], **{k: ph[k] for k in ('not', 'not_title', 'subject') if k in ph}})
print(json.dumps(out))
PY
python3 $P/qa/ref_audit.py $O/subjects.json $O > $O/ref_audit.log 2>&1 || echo "REF_AUDIT failed: $(tail -1 $O/ref_audit.log)"
grep -h "^REF_AUDIT\|^REFS_MISSING" $O/ref_audit.log
