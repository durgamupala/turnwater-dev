#!/usr/bin/env python3
"""Planted-fault tests for the shell and .mjs rules of lint_pipes.py (lint_more.py). Stdlib only.
Each fault must be reported with its code; each clean twin must not be. .mjs cases are SKIP when node/eslint are absent.
  python3 tools/pipes/qa/tests/lint_faults.py      exit 1 if any planted fault is missed or a clean case is flagged"""
import os, shutil, subprocess, sys, tempfile
Q = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = os.path.join(Q, 'lint_pipes.py')
T = tempfile.mkdtemp(prefix='lintf_')
HEAD = '#!/bin/bash\n'
cases = [  # (name, filename, source, code expected (or None), level ERROR/WARN, extra files)
  ('S0 bash -n: shell syntax error', 'a.sh', HEAD + 'if [ -s "$1" ]; then\n  echo ok\n', 'S0', 'ERROR', {}),
  ('S0 clean script', 'a.sh', HEAD + 'if [ -s "$1" ]; then\n  echo ok\nfi\n', 'S0', None, {}),
  ('E1 call glued onto a comment (space stars.py)', 'a.py', "from PIL import Image\nimport numpy as np\nImage.fromarray(np.zeros((2, 2), np.uint8))   # the stretch puffs its bulge.save('stars.png')\n", 'E1', 'ERROR', {}),
  ('E1 clean: prose naming a method after an assignment', 'a.py', "im = load()   # later bulge.save(p) writes it\nprint(1)   # the stretch puffs its bulge\n", 'E1', None, {}),
  ('E5 metre heights at Distance 0.002 (bakedetail 16 Dec)', 'a.py', "bp = n.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 0.002\nL.new(h, bp.inputs['Height'])\n", 'E5', 'ERROR', {}),
  ('E5 Distance set on the next line', 'a.py', "bp = n.new('ShaderNodeBump')\nbp.inputs['Distance'].default_value = 0.004\n", 'E5', 'ERROR', {}),
  ('E5 clean: heights in metres at Distance 1.0', 'a.py', "bp = n.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 1.0\n", 'E5', None, {}),
  ('E5 clean: a 0..1 Fac with Distance as amplitude, marked', 'a.py', "bp = n.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 0.01   # bump-units: fac\n", 'E5', None, {}),
  ('S1 $PY heredoc with "})" inside a comment (space run.sh)', 'a.sh', HEAD + "PY=${PY:-python3}\n$PY - $1 > items.json <<'PY'\nimport json, sys\nit = [{'id': 'a', 'n': 30,\n       'renders': [sys.argv[1]]   # flybys never at zero phase})\nprint(json.dumps(it))\nPY\n", 'S1', 'ERROR', {}),
  ('S1 clean $PY heredoc', 'a.sh', HEAD + "PY=${PY:-python3}\n$PY - $1 > items.json <<'PY'\nimport json, sys\nit = [{'id': 'a', 'n': 30,\n       'renders': [sys.argv[1]]}]   # flybys never at zero phase\nprint(json.dumps(it))\nPY\n", 'S1', None, {}),
  ('S1 heredoc python syntax', 'a.sh', HEAD + "python3 - $1 <<'PY'\nimport sys\nprint(sys.argv[1]\nPY\n", 'S1', 'ERROR', {}),
  ('E1 swallowed code in heredoc', 'a.sh', HEAD + "python3 - <<'PY'\nx = 1   # note; y = 2\nPY\n", 'E1', 'ERROR', {}),
  ('S2 heredoc reads more argv than passed', 'a.sh', HEAD + "python3 - \"$R\" > o.json <<'PY'\nimport sys\nR, Q = sys.argv[1], sys.argv[2]\nPY\n", 'S2', 'ERROR', {}),
  ('S2 argument never read', 'a.sh', HEAD + "python3 - \"$R\" \"$Q\" <<'PY'\nimport sys\nprint(sys.argv[1])\nPY\n", 'S2', 'WARN', {}),
  ('S2 clean: redirections are not arguments', 'a.sh', HEAD + "python3 - \"$R\" > $R/o.log 2>&1 <<'PY' || true\nimport sys\nprint(sys.argv[1])\nPY\n", 'S2', None, {}),
  ('S2 clean: a list variable may hold several', 'a.sh', HEAD + "python3 - $O $IDS <<'PY'\nimport sys\nprint(sys.argv[1], sys.argv[2], sys.argv[3])\nPY\n", 'S2', None, {}),
  ('S2 clean: open slice', 'a.sh', HEAD + "python3 - a b c <<'PY'\nimport sys\nprint(sys.argv[1:])\nPY\n", 'S2', None, {}),
  ('S3 env set for heredoc, never read', 'a.sh', HEAD + "SRC_QA=$Q python3 - \"$R\" <<'PY'\nimport sys\nprint(sys.argv[1])\nPY\n", 'S3', 'WARN', {}),
  ('S3 clean: env read', 'a.sh', HEAD + "SRC_QA=$Q python3 - \"$R\" <<'PY'\nimport sys, os\nprint(sys.argv[1], os.environ['SRC_QA'])\nPY\n", 'S3', None, {}),
  ('S3 env set for a script that never reads it', 'a.sh', HEAD + 'MODE=fast python3 $P/tool_x.py in out\n', 'S3', 'WARN', {'tool_x.py': 'import sys\nprint(sys.argv)\n'}),
  ('S3 clean: script reads the env', 'a.sh', HEAD + 'MODE=fast python3 $P/tool_y.py in out\n', 'S3', None, {'tool_y.py': 'import os\nprint(os.environ.get("MODE"))\n'}),
  ('S4 backslash then space', 'a.sh', HEAD + 'python3 x.py --in a \\ \n  --out b\n', 'S4', 'ERROR', {}),
  ('S4 backslash into a comment line', 'a.sh', HEAD + 'python3 x.py --in a \\\n# the output\n  --out b\n', 'S4', 'ERROR', {}),
  ('S4 clean continuation', 'a.sh', HEAD + 'python3 x.py --in a \\\n  --out b\n', 'S4', None, {}),
  ('S5 blender args without --', 'a.sh', HEAD + '$BL -b -P $Q/shot.py $g out.png > s.log 2>&1\n', 'S5', 'WARN', {}),
  ('S5 clean with --', 'a.sh', HEAD + '$BL -b -P $(dirname $P)/qa/shot.py -- $g out.png 2>&1 | grep OK\n', 'S5', None, {}),
  ('S6 rm -rf on a positional that may be empty', 'a.sh', HEAD + 'R=$1; mkdir -p $R\nrm -rf $R/*\n', 'S6', 'ERROR', {}),
  ('S6 clean: set -u', 'a.sh', HEAD + 'set -eu; R=$1\nrm -rf $R/*\n', 'S6', None, {}),
  ('S6 clean: ${R:?} guard', 'a.sh', HEAD + 'R=$1; : ${R:?usage}\nrm -rf $R/*\n', 'S6', None, {}),
  ('S6 clean: default value', 'a.sh', HEAD + 'R=${1:-/tmp/out}\nrm -rf $R/*\n', 'S6', None, {}),
  ('S7 DONE marker without set -e', 'a.sh', HEAD + 'R=$1\npython3 make.py $R\npython3 check.py $R || true\necho DECALS_DONE\n', 'S7', 'WARN', {}),
  ('S7 clean with set -e', 'a.sh', HEAD + 'set -e; R=$1\npython3 make.py $R\necho DECALS_DONE\n', 'S7', None, {}),
  ('agole scripts are skipped', 'a.sh', HEAD + '# pushes to the agole output branch\nR=$1\nrm -rf $R/*\n', 'S6', None, {}),
  ('M1 .mjs syntax', 'a.mjs', "import { x } from 'y';\nconst a = ;\n", 'M1', 'ERROR', {}),
  ('M2 .mjs undefined name', 'a.mjs', "const out = proces.argv[2];\nconsole.log(out);\n", 'M2', 'ERROR', {}),
  ('M2 .mjs unreachable code', 'a.mjs', "function f() { return 1; console.log('never'); }\nconsole.log(f());\n", 'M2', 'ERROR', {}),
  ('M2 clean .mjs', 'a.mjs', "import { readFileSync } from 'node:fs';\nconsole.log(readFileSync(process.argv[2], 'utf8').length);\n", 'M', None, {}),
]
bad = 0
for k, (name, fn, src, code, level, extra) in enumerate(cases):
  d = os.path.join(T, 'c%02d' % k); os.makedirs(d)
  for n, s in extra.items(): open(os.path.join(d, n), 'w').write(s)
  p = os.path.join(d, fn); open(p, 'w').write(src)
  if fn.endswith('.mjs') and not (shutil.which('node') and shutil.which('eslint')):
    print('SKIP', name, '(node/eslint not on PATH)'); continue
  out = subprocess.run([sys.executable, L, p], capture_output=True, text=True).stdout
  hit = [l for l in out.splitlines() if l.startswith(('ERROR', 'WARN')) and (' %s ' % code in l or ': %s' % code in l)]
  if code == 'M': hit = [l for l in out.splitlines() if ' M1 ' in l or ' M2 ' in l]
  ok = (not hit) if level is None else any(l.startswith(level) for l in hit)
  bad += not ok
  print('ok  ' if ok else 'MISS', name, '|', (hit[0][:110] if hit else 'clean'))
shutil.rmtree(T, ignore_errors=True)
print('lint_faults:', 'PASS' if not bad else '%d MISSED' % bad); sys.exit(1 if bad else 0)
