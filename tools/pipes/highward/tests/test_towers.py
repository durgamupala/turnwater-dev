"""Planted faults for towers/tower_physics.py: change what the tower is or must survive, and the check must fail.
  HW_TOWER_GLB=/path/e8_highward_tower_1.glb BPY=/tmp/bpy45/bin/python python3 tools/pipes/highward/tests/test_towers.py
(build the glb with the buildings pipeline's house.py from towers/merge.py output first; skipped without it)."""
import json, os, subprocess, sys, tempfile, unittest
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'towers')
GLB = os.environ.get('HW_TOWER_GLB'); BPY = os.environ.get('BPY', 'python3'); ID = 'e8_highward_tower'

def run(edit):
  d = json.load(open(os.path.join(H, 'towers.json'))); b = next(x for x in d['buildings'] if x['id'] == ID); edit(b)
  with tempfile.TemporaryDirectory() as t:
    sp, out = os.path.join(t, 's.json'), os.path.join(t, 'o.json'); json.dump(d, open(sp, 'w'))
    subprocess.run([BPY, os.path.join(H, 'tower_physics.py'), '--', GLB, sp, ID, out], capture_output=True)
    return json.load(open(out))

@unittest.skipUnless(GLB and os.path.exists(GLB), 'needs HW_TOWER_GLB')
class Tower(unittest.TestCase):
  def test_as_built_passes(self):
    r = run(lambda b: None); self.assertEqual(r['verdict'], 'PASS', r['issues'])
  def test_storm_tips_it(self):
    r = run(lambda b: b.setdefault('structure', {}).update(gust_ms=160)); self.assertTrue(any('overturning' in i for i in r['issues']), r['issues'])
  def test_concrete_tower_overloads_light_deck(self):
    def e(b): b.setdefault('structure', {}).update(slab='concrete', walls_ext='concrete', walls_int='concrete', roof='concrete', core='concrete'); b['island_deck_kpa'] = 40
    r = run(e); self.assertTrue(any('bearing' in i for i in r['issues']), r['issues'])
  def test_heavier_needs_more_cells(self):
    a = run(lambda b: None); c = run(lambda b: b.setdefault('structure', {}).update(slab='concrete'))
    self.assertGreater(c['island_cell_m3_needed'], a['island_cell_m3_needed'] * 1.5)
  def test_never_13(self):
    r = run(lambda b: b.update(storeys=13)); self.assertTrue(any('13' in i for i in r['issues']), r['issues'])

if __name__ == '__main__': unittest.main()
