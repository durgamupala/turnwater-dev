# Era I standing stones (stones.py): a single stone ('the Watcher') and an 11-stone ring ('the Turning Ring').
# Each is built from source for seeds 1 to 3 (offline: no texture downloads), then:
#   - the world rules pass (qa/world_rules.py, KIND item), the new 'planted' rule included (qa/planted.py)
#   - every stone: in the ground at least a third of its height, packed on 3+ sides, near upright, light enough for
#     era I people to haul and raise (<= 12 t), strong enough not to snap when tipped into its pit
#   - the ring: a person passes between any two stones, the passage is as wide as the ring says
#   - the places people use it are marked (enter, walk, gather, watch, touch, lean, sit) and the worn ground is there
# Then the stones are broken on purpose (mutate_stones.py) and the rules must fail each one. 'lifted' is the case the
# old rules let through: a stone stood on the turf that still says planted_m passed solids, rest and stable.
#   python3 -m unittest tools/pipes/buildings/tests/test_stones.py -v
# Needs Blender as test_walkthrough.py does (BPY_PYTHON or BLENDER). TEST_OUT keeps files, TEST_SEEDS picks seeds.
import os, sys, json, stat, subprocess, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE); QA = os.path.join(os.path.dirname(BLD), 'qa')
SEEDS = [int(s) for s in os.environ.get('TEST_SEEDS', '1,2,3').split(',')]
MODES = ('stone', 'circle')
OUT = os.environ.get('TEST_OUT') or tempfile.mkdtemp(prefix='era1_stones_'); os.makedirs(OUT, exist_ok=True)
B = os.environ.get('BLENDER')
if not B:   # world_rules.py starts Blender for its sub-checks: give it one that runs the bpy module
  B = os.path.join(OUT, 'blender'); py = os.environ.get('BPY_PYTHON', sys.executable)
  with open(B, 'w') as f:
    f.write('#!/bin/sh\nS=""\nwhile [ $# -gt 0 ]; do case "$1" in -P) S="$2"; shift 2;; --) break;; *) shift;; esac; done\nexec "%s" "$S" "$@"\n' % py)
  os.chmod(B, os.stat(B).st_mode | stat.S_IEXEC)
ENV = dict(os.environ, BLENDER_CMD=B)
INFO = '''import bpy, sys, json
A = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
r = {'objs': {}, 'mats': sorted(m.name for m in bpy.data.materials)}
for o in bpy.context.scene.objects:
  t = o.get('tw'); r['objs'][o.name] = {'type': o.type, 'tw': json.loads(t) if isinstance(t, str) else None}
json.dump(r, open(A[1], 'w'))
'''
def blender(script, args, timeout=1800):
  r = subprocess.run([B, '-b', '--factory-startup', '-P', script, '--'] + args, capture_output=True, text=True, timeout=timeout, cwd=OUT, env=ENV)
  return r.returncode, r.stdout[-3000:] + r.stderr[-3000:]
def load(p):
  with open(p) as f: return json.load(f)
_cache = {}
def once(key, fn):
  if key not in _cache: _cache[key] = fn()
  return _cache[key]
def build(mode, seed):
  def go():
    g = os.path.join(OUT, '%s_%d.glb' % (mode, seed))
    rc, log = blender(os.path.join(HERE, 'offline_build.py'), ['stones.py', g, str(seed), mode])
    if rc or not os.path.exists(g) or 'STONES_DONE' not in log: raise AssertionError('build %s seed %d failed:\n%s' % (mode, seed, log))
    return g
  return once(('build', mode, seed), go)
def rules(g):
  def go():
    j = g[:-4] + '.rules.json'; rc, log = blender(os.path.join(QA, 'world_rules.py'), [j, g, 'item'])
    if not os.path.exists(j): raise AssertionError('world_rules crashed on %s:\n%s' % (g, log))
    return load(j)
  return once(('rules', g), go)
def info(g):
  def go():
    s = os.path.join(OUT, 'info.py')
    if not os.path.exists(s):
      with open(s, 'w') as f: f.write(INFO)
    j = g[:-4] + '.info.json'; rc, log = blender(s, [g, j])
    if not os.path.exists(j): raise AssertionError('reading %s failed:\n%s' % (g, log))
    return load(j)
  return once(('info', g), go)
def planted(g):
  def go():
    j = g[:-4] + '.planted.json'; rc, log = blender(os.path.join(QA, 'planted.py'), [j, g])
    if not os.path.exists(j): raise AssertionError('planted.py crashed on %s:\n%s' % (g, log))
    return load(j)
  return once(('planted', g), go)
# fault -> (which build, what the planted rule must say)
FAULTS = {'shallow': ('stone', 'deep for a'), 'lifted': ('stone', 'claims to be planted'), 'nopack': ('stone', 'socket not packed'),
          'lean': ('stone', 'leans'), 'heavy': ('stone', 'more than era I people could haul'), 'thin': ('stone', 'would snap'),
          'packin': ('stone', 'sit inside the stone'), 'gap': ('circle', 'a person cannot pass')}
def mutant(fault):
  def go():
    g = build(FAULTS[fault][0], 1); m = os.path.join(OUT, '%s_1_%s.glb' % (FAULTS[fault][0], fault))
    rc, log = blender(os.path.join(HERE, 'mutate_stones.py'), [g, m, fault])
    if rc or not os.path.exists(m): raise AssertionError('mutate %s failed:\n%s' % (fault, log))
    return m
  return once(('mutant', fault), go)
def setUpModule():
  jobs = [(m, s) for m in MODES for s in SEEDS]
  with ThreadPoolExecutor(int(os.environ.get('TEST_JOBS', os.cpu_count() or 2))) as ex:
    gs = list(ex.map(lambda a: build(*a), jobs))
    ms = list(ex.map(mutant, FAULTS))
    list(ex.map(rules, gs + ms)); list(ex.map(info, gs)); list(ex.map(planted, gs))
  print('\nera I standing stone tests: files in', OUT, file=sys.stderr)

class EveryStoneStands(unittest.TestCase):
  def each(self):
    for m in MODES:
      for s in SEEDS: yield m, s, build(m, s)
  def test_world_rules_pass(self):
    for m, s, g in self.each():
      with self.subTest(build=m, seed=s):
        r = rules(g); self.assertEqual(r['verdict'], 'PASS', json.dumps(r['rules'])[:1500])
        self.assertIn('planted', r['rules'], 'the planted rule must run on standing stones'); self.assertEqual(r['rules']['planted']['verdict'], 'PASS')
  def test_each_stone_socketed_packed_upright_and_raisable(self):
    for m, s, g in self.each():
      p = planted(g); self.assertEqual(len(p['stones']), 1 if m == 'stone' else 11)
      for st in p['stones']:
        with self.subTest(build=m, seed=s, stone=st['name']):
          self.assertGreaterEqual(st['depth_m'], st['height_m'] / 3 - 1e-3, 'a third of its height in the ground')
          self.assertGreaterEqual(st['packing_wedged'], 4); self.assertGreaterEqual(st['packing_sides'], 3)
          self.assertLessEqual(st['lean_deg'], 10); self.assertGreater(st['com_margin_m'], 0)
          self.assertLessEqual(st['mass_kg'], 12000, 'era I people move up to ~12 t'); self.assertLessEqual(st['raise_mpa'], 1.5)
  def test_era_one_monument_with_its_uses_and_worn_ground(self):
    for m, s, g in self.each():
      with self.subTest(build=m, seed=s):
        i = info(g); roots = [o['tw'] for o in i['objs'].values() if o['tw'] and o['tw'].get('kind') == 'monument']
        self.assertEqual(len(roots), 1); r = roots[0]; self.assertEqual(r['era'], 'I')
        self.assertEqual(r['type'], 'standing_stone' if m == 'stone' else 'stone_circle')
        uses = {o['tw'].get('use') for o in i['objs'].values() if o['tw'] and o['tw'].get('use')}
        want = {'touch', 'lean', 'watch'} | ({'enter', 'walk', 'gather', 'sit'} if m == 'circle' else set())
        self.assertTrue(want <= uses, 'uses marked: %s, want %s' % (sorted(uses), sorted(want)))
        self.assertIn('worn_ground', i['objs'], 'a worn ground where people walk')
        self.assertTrue(any('lichen' in n.lower() for n in i['mats']), 'lichen on the stones: %s' % i['mats'])
  def test_ring_can_be_walked_between_and_entered(self):
    for s in SEEDS:
      with self.subTest(seed=s):
        p = planted(build('circle', s)); gaps = p['gaps_m']
        self.assertEqual(len(gaps), 11); self.assertGreaterEqual(min(gaps), 0.6); self.assertGreaterEqual(max(gaps), 1.5)
  def test_seeds_differ(self):
    hs = [tuple(round(x['height_m'], 2) for x in planted(build('circle', s))['stones']) for s in SEEDS]
    self.assertEqual(len(set(hs)), len(hs), 'each seed raises its own ring')

class BrokenStonesFail(unittest.TestCase):
  """planted faults: each must fail the planted rule with its own reason"""
  def test_every_fault_fails(self):
    for f, (_, why) in FAULTS.items():
      with self.subTest(fault=f):
        r = rules(mutant(f)); self.assertEqual(r['verdict'], 'FAIL'); p = r['rules'].get('planted', {})
        self.assertEqual(p.get('verdict'), 'FAIL', json.dumps(r['rules'])[:800])
        self.assertTrue(any(why in x for x in p.get('issues', [])), 'expected "%s" in %s' % (why, p.get('issues')))
  def test_lifted_stone_passes_the_old_rules(self):
    # the gap this rule closes: on the turf with a stale planted_m, every other rule still passes
    r = rules(mutant('lifted'))
    for k, v in r['rules'].items():
      if k != 'planted':
        with self.subTest(rule=k): self.assertNotEqual(v['verdict'], 'FAIL', '%s: %s' % (k, v))

if __name__ == '__main__': unittest.main()
