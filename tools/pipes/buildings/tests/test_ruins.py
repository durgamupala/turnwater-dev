# Ruins (buildings/ruin.py over every ruins.json entry, offline stand-in textures) on the CPU gates run_ruins.sh uses:
#   - qa/world_rules.py PASS as an item (solids, rest, stable, settle, surfaces)
#   - qa/coincident.py: 0 coincident face pairs (cut walls must not stack storeys onto each other: 1800 pairs before)
#   - mode 'ruin' really is a ruin: no roof skin or glass left, under 80% of the outer wall surface standing, rubble
#   - mode 'abandoned' keeps its walls and loses glass and part of the roof skin
#   python3 -m unittest tools/pipes/buildings/tests/test_ruins.py -v     (pip bpy, or BLENDER=/path)
# TEST_OUT=dir keeps the glbs; RUIN_IDS="r3_farmhouse_ruin" picks entries.
import os, sys, json, tempfile, unittest, subprocess
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE); QA = os.path.join(os.path.dirname(BLD), 'qa')
RU = json.load(open(os.path.join(BLD, 'ruins.json')))['ruins']
IDS = os.environ.get('RUIN_IDS', '').split() or [r['id'] for r in RU]; BY = {r['id']: r for r in RU}
OUT = os.path.join(os.environ.get('TEST_OUT') or tempfile.mkdtemp(prefix='ruins_'), 'ruins'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE); import test_era2 as T   # same blender shim / runner
def run(script, args): return T.run(script, args)
STATS = os.path.join(OUT, 'stats.py')
open(STATS, 'w').write('''import bpy, sys, json
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
def top(pred):
  z = [(o.matrix_world @ v.co).z for o in sc.objects if o.type == 'MESH' and pred(o.name.lower()) for v in o.data.vertices]
  return max(z) if z else None
roofs = [o.name for o in sc.objects if o.type == 'MESH' and o.name.lower().startswith('roof') and 'gable' not in o.name.lower() and 'chimney' not in o.name.lower()]
glass = [o.name for o in sc.objects if o.type == 'MESH' and o.data.materials and all(m and 'glass' in m.name.lower() for m in o.data.materials)]
wall_area = sum(p.area * sc.objects[n].matrix_world.median_scale ** 2 for n in [o.name for o in sc.objects if o.type == 'MESH' and 'walls_ext' in o.name.lower()] for p in sc.objects[n].data.polygons)
roof_faces = sum(len(sc.objects[n].data.polygons) for n in roofs)
json.dump({'wall_area': wall_area, 'roofs': roofs, 'roof_faces': roof_faces, 'glass': glass, 'wall_top': top(lambda n: 'walls_ext' in n),
           'rubble': sum(1 for o in sc.objects if o.name.startswith('rubble'))}, open(A[1], 'w'))
''')
def stats(g):
  j = g[:-4] + '.stats.json'; rc, log = run(STATS, [g, j])
  if not os.path.exists(j): raise AssertionError('stats crashed on %s:\n%s' % (g, log))
  return T.load(j)
R = {}
def make(rid):
  r = BY[rid]; base = os.path.join(OUT, rid + '_base.glb'); g = os.path.join(OUT, rid + '.glb')
  # ruin bases: no era II yard dressing or footing course (run_ruins.sh does the same); a footing sliver left coplanar wall faces in r3_farmhouse_ruin
  p_ = subprocess.run([T.BL, '-b', '-P', os.path.join(HERE, 'offline_house.py'), '--', base, r['base'], str(r['seed'])], capture_output=True, text=True, timeout=1800, cwd=T.OUT, env=dict(os.environ, BLENDER_CMD=T.BL, FORM_E2='0'))
  log = p_.stdout[-3000:] + p_.stderr[-3000:]
  if not os.path.exists(base): raise AssertionError('base %s failed:\n%s' % (rid, log))
  rc, log = run(os.path.join(BLD, 'ruin.py'), [base, g, str(r['seed']), r['mode']])
  if 'RUIN_DONE' not in log or not os.path.exists(g): raise AssertionError('ruin %s failed:\n%s' % (rid, log))
  wj = g[:-4] + '.world.json'; cj = g[:-4] + '.coinc.json'
  run(os.path.join(QA, 'world_rules.py'), [wj, g, 'item']); run(os.path.join(QA, 'coincident.py'), [g, cj])
  R[rid] = dict(base=stats(base), ruin=stats(g), world=T.load(wj), coinc=T.load(cj))
def setUpModule():
  with ThreadPoolExecutor(int(os.environ.get('TEST_JOBS', os.cpu_count() or 2))) as ex: list(ex.map(make, IDS))
  print('\nruins tests: files in', OUT, file=sys.stderr)

class Ruins(unittest.TestCase):
  def test_world_rules(self):
    for i in IDS:
      with self.subTest(i): self.assertEqual(R[i]['world']['verdict'], 'PASS', {k: v for k, v in R[i]['world']['rules'].items() if v.get('verdict') != 'PASS'})
  def test_no_coincident_faces(self):
    for i in IDS:
      with self.subTest(i): self.assertEqual(R[i]['coinc']['pairs'], 0, R[i]['coinc'].get('sample'))
  def test_ruin_is_a_ruin(self):
    for i in [i for i in IDS if BY[i]['mode'] == 'ruin']:
      with self.subTest(i):
        b, r = R[i]['base'], R[i]['ruin']
        self.assertEqual(r['roofs'], [], 'roof skin still there'); self.assertEqual(r['glass'], [], 'glass still there')
        self.assertLess(r['wall_area'], 0.8 * b['wall_area'], 'walls not broken down (most of the wall is still standing)'); self.assertGreaterEqual(r['rubble'], 30)
  def test_abandoned_keeps_walls(self):
    for i in [i for i in IDS if BY[i]['mode'] == 'abandoned']:
      with self.subTest(i):
        b, r = R[i]['base'], R[i]['ruin']
        self.assertAlmostEqual(r['wall_top'], b['wall_top'], places=2); self.assertEqual(r['glass'], [])
        self.assertLess(r['roof_faces'], b['roof_faces'], 'roof not holed')

if __name__ == '__main__': unittest.main()
