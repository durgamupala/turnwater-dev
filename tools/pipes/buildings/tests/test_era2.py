# Era II buildings (plan-built by house.py: every 'II' entry in buildings.json) on the CPU gates run_houses.sh uses:
#   - qa/building_gate.py PASS: slim-walker enclosure, every leaf swings clear, every room reached, stairs, headroom,
#     daylight, every item slot placed and usable
#   - qa/world_rules.py PASS as a building (solids, rest, stable, surfaces, enclose)
#   - qa/coincident.py: no coincident face pairs (black squares in Cycles)
# Then each type is broken on purpose (tests/mutate.py, seed 1): a 0.6 m and a 0.35 m gap cut through the wall, the
# outside door leaf taken away, the outside door swung 200 degrees. building_gate must fail every one.
#   python3 -m unittest tools/pipes/buildings/tests/test_era2.py -v     (pip install bpy==5.3.1, or BLENDER=/path)
# TEST_OUT=dir keeps the glbs and reports; TEST_SEEDS=1,2,3; ERA2_IDS="e2_farmhouse e2_granary" picks types.
import os, sys, json, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE); QA = os.path.join(os.path.dirname(BLD), 'qa')
SEEDS = [int(s) for s in os.environ.get('TEST_SEEDS', '1,2,3').split(',')]
SPEC = json.load(open(os.path.join(BLD, 'buildings.json')))
IDS = os.environ.get('ERA2_IDS', '').split() or [b['id'] for b in SPEC['buildings'] if b.get('era') == 'II']
OUT = os.environ.get('TEST_OUT') or tempfile.mkdtemp(prefix='era2_'); OUT = os.path.join(OUT, 'era2'); os.makedirs(OUT, exist_ok=True)
SHIM = os.path.join(OUT, 'blender_shim.sh')   # world_rules.py calls `BLENDER -b -P script -- ...`: map that onto the bpy python
def blender_cmd():
  B = os.environ.get('BLENDER')
  if B: return B
  with open(SHIM, 'w') as f:
    f.write('#!/bin/bash\nS=""; R=()\nwhile [ $# -gt 0 ]; do case "$1" in -b|--factory-startup) shift;; -P) S="$2"; shift 2;; *) R+=("$1"); shift;; esac; done\n'
            'exec "%s" "$S" "${R[@]}"\n' % os.environ.get('BPY_PYTHON', sys.executable))
  os.chmod(SHIM, 0o755); return SHIM
BL = blender_cmd()
def run(script, args, timeout=1800):
  import subprocess
  r = subprocess.run([BL, '-b', '-P', script, '--'] + args, capture_output=True, text=True, timeout=timeout, cwd=OUT,
                     env=dict(os.environ, BLENDER_CMD=BL))
  return r.returncode, r.stdout[-3000:] + r.stderr[-3000:]
def load(p):
  with open(p) as f: return json.load(f)
_cache = {}
def once(key, fn):
  if key not in _cache: _cache[key] = fn()
  return _cache[key]
def build(bid, seed):
  def go():
    g = os.path.join(OUT, '%s_%d.glb' % (bid, seed)); rc, log = run(os.path.join(HERE, 'offline_house.py'), [g, bid, str(seed)])
    if rc or not os.path.exists(g): raise AssertionError('build %s seed %d failed:\n%s' % (bid, seed, log))
    return g
  return once(('build', bid, seed), go)
def report(script, tag, g, args_fn):
  def go():
    j = g[:-4] + '.%s.json' % tag; rc, log = run(os.path.join(QA, script), args_fn(g, j))
    if not os.path.exists(j): raise AssertionError('%s crashed on %s:\n%s' % (script, g, log))
    return load(j)
  return once((tag, g), go)
gate = lambda g: report('building_gate.py', 'gate', g, lambda g, j: [g, j])
world = lambda g: report('world_rules.py', 'world', g, lambda g, j: [j, g, 'building'])
coinc = lambda g: report('coincident.py', 'coinc', g, lambda g, j: [g, j])
MUTS = (('hole', 0.6), ('hole', 0.35), ('nodoor', None), ('overswing', None))
def mutant(bid, mode, width=None):
  def go():
    g = build(bid, 1); m = os.path.join(OUT, '%s_1_%s%s.glb' % (bid, mode, '' if width is None else '_%g' % width))
    rc, log = run(os.path.join(HERE, 'mutate.py'), [g, m, mode] + ([str(width)] if width is not None else []))
    if rc or not os.path.exists(m): raise AssertionError('mutate %s %s failed:\n%s' % (bid, mode, log))
    return m
  return once(('mutant', bid, mode, width), go)
def setUpModule():
  jobs = [(b, s) for b in IDS for s in sorted(set(SEEDS) | {1})]
  with ThreadPoolExecutor(int(os.environ.get('TEST_JOBS', os.cpu_count() or 2))) as ex:
    gs = list(ex.map(lambda a: build(*a), jobs))
    list(ex.map(gate, gs)); list(ex.map(world, gs)); list(ex.map(coinc, gs))
    ms = list(ex.map(lambda a: mutant(*a), [(b, m, w) for b in IDS for m, w in MUTS])); list(ex.map(gate, ms))
  print('\nera II building tests: files in', OUT, file=sys.stderr)

class EraTwoBuildingsPass(unittest.TestCase):
  """every era II plan-built building, every seed, passes the CPU gates run_houses.sh runs"""
  def each(self):
    for b in IDS:
      for s in SEEDS: yield b, s, build(b, s)
  def test_is_era_two(self):
    for b, s, g in self.each():
      with self.subTest(building=b, seed=s): self.assertEqual(gate(g)['era'], 'II')
  def test_building_gate(self):
    for b, s, g in self.each():
      with self.subTest(building=b, seed=s):
        r = gate(g); self.assertEqual(r['verdict'], 'PASS', 'failing gates: %s' % {k: v for k, v in r['gates'].items() if not v})
  def test_world_rules(self):
    for b, s, g in self.each():
      with self.subTest(building=b, seed=s):
        r = world(g); self.assertEqual(r['verdict'], 'PASS', {k: v.get('verdict') for k, v in r['rules'].items()})
  def test_no_coincident_faces(self):
    for b, s, g in self.each():
      with self.subTest(building=b, seed=s): self.assertEqual(coinc(g).get('pairs'), 0)

class EraTwoChecksCatchFaults(unittest.TestCase):
  """the same gate on buildings broken on purpose must fail, or the green above means nothing"""
  def test_a_gap_in_the_wall_is_found(self):
    for b in IDS:
      for w in (0.6, 0.35):
        with self.subTest(building=b, gap_m=w):
          self.assertFalse(gate(mutant(b, 'hole', w))['gates']['enclosure'], '%.2f m gap cut in the %s wall was not found' % (w, b))
  def test_no_outside_door_is_found(self):
    for b in IDS:
      with self.subTest(building=b): self.assertFalse(gate(mutant(b, 'nodoor'))['gates']['enclosure'])
  def test_a_door_swung_into_the_wall_is_found(self):
    for b in IDS:
      with self.subTest(building=b): self.assertFalse(gate(mutant(b, 'overswing'))['gates']['doors_swing_clear'])

if __name__ == '__main__':
  unittest.main()
