# Planted-fault tests for highward/walk.py: every Highward door, gate, hatch and lid passes on the clean build, and each
# fault put into it (mutate.py) fails the test it should.
#   python3 test_walk.py                 crafts the five builds into HW_BUILT (default ~/.cache/hw_walk), then tests
#   HW_BUILT=DIR python3 test_walk.py    uses DIR/<id>_raw_1.glb (+ .movers/.use/.features.json) already crafted
# Blender: BPY (a python with bpy 4.5, default python3.11 from a bpy venv) or BLENDER (blender binary, run with -b -P).
import os, sys, json, subprocess, unittest, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(HERE); PIPES = os.path.dirname(HW)
REPO = os.path.dirname(os.path.dirname(PIPES))
BUILT = os.environ.get('HW_BUILT', os.path.expanduser('~/.cache/hw_walk'))
def _bl(script, *args):
  if os.environ.get('BLENDER'): cmd = [os.environ['BLENDER'], '-b', '-P', script, '--'] + list(args)
  else: cmd = [os.environ.get('BPY', 'python3'), script, '--'] + list(args)
  return subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, env=dict(os.environ, SCAN_OFFLINE=os.environ.get('SCAN_OFFLINE', '1')))
def build(i):
  g = os.path.join(BUILT, i + '_raw_1.glb')
  if not os.path.exists(g):
    os.makedirs(BUILT, exist_ok=True)
    r = _bl(os.path.join(PIPES, 'invent', 'craft.py'), os.path.join(HW, 'specs', i + '.json'), 'public/tex/pbr', g, '1', '64')
    if not os.path.exists(g): raise RuntimeError('craft %s failed: %s' % (i, (r.stdout + r.stderr)[-800:]))
  return g
TMP = tempfile.mkdtemp(prefix='hw_walk_')
def walk(i, glb):
  out = os.path.join(TMP, os.path.basename(glb)[:-4] + '.walk.json')
  r = _bl(os.path.join(HW, 'walk.py'), glb, os.path.join(HW, 'specs', i + '.json'), out)
  if not os.path.exists(out): raise RuntimeError('walk %s failed: %s' % (i, (r.stdout + r.stderr)[-800:]))
  with open(out) as f: return json.load(f)
def mutant(i, tag, *margs):
  src = build(i); dst = os.path.join(TMP, '%s_%s_raw_1.glb' % (i, tag))
  r = _bl(os.path.join(HERE, 'mutate.py'), src, dst, *margs)
  if not os.path.exists(dst): raise RuntimeError('mutate %s %s failed: %s' % (i, tag, (r.stdout + r.stderr)[-800:]))
  return walk(i, dst)
def failed(rep): return sorted(k for k, v in rep['gates'].items() if not v)

class Clean(unittest.TestCase):
  def test_all_pass(self):
    for i in ('hw_skytram_cabin', 'hw_sky_dock', 'hw_sky_plaza', 'hw_mooring_mast', 'hw_sky_skiff'):
      with self.subTest(i=i):
        rep = walk(i, build(i)); self.assertEqual(rep['verdict'], 'PASS', failed(rep))

class SkyTram(unittest.TestCase):
  I = 'hw_skytram_cabin'
  def test_leaf_missing_leaves_the_doorway_open(self):
    f = failed(mutant(self.I, 'nodoor', 'nodoor', 'door_port_fwd'))   # the other leaf alone is a whole opening of its own size
    self.assertIn('enclosed_shut', f); self.assertIn('openables_move', f)
  def test_hole_in_the_side_wall_lets_a_walker_in(self):   # 13 Dec: the nose is now a rounded fan and a full-width bench stands across each end, so an end-wall hole sits behind the bench back (no way in, rightly); the person-sized hole goes in a side window bay
    self.assertIn('enclosed_shut', failed(mutant(self.I, 'hole', 'hole', '0.62', '0.0', '0.0', '0.78', '0.08', '0.45')))
  def test_overslide_runs_into_the_end_stops(self):
    rep = mutant(self.I, 'over', 'travel', 'door_port_fwd', '1.5'); o = next(x for x in rep['openings'] if 'door_port_fwd' in x['panels'])
    self.assertGreater(o['swing']['clashes'], 0)
  def test_jammed_leaves_leave_no_way_in(self):
    mutant_path(self.I, 'jam1', 'travel', 'door_starboard_fwd', '0.1')   # both leaves move 9 cm (one open leaf alone clears 0.88 m)
    rep = walk(self.I, mutant_path(self.I, 'jam2', 'travel', 'door_starboard_aft', '0.1', src_tag='jam1'))
    o = next(x for x in rep['openings'] if 'door_starboard_fwd' in x['panels']); self.assertFalse(o['open']['fits'])

class SkyDock(unittest.TestCase):
  I = 'hw_sky_dock'
  def test_pane_left_out_of_the_screen_line(self):
    self.assertIn('barrier_shut', failed(mutant(self.I, 'hole', 'hole', '0.353', '0.07', '0.1', '0.395', '0.1', '0.65')))   # 13 Dec: 36 m platform, one whole fixed pane (x -5.27..-3.83 m) with its base band (from z 0.4 m)
  def test_leaf_missing(self):
    f = failed(mutant(self.I, 'nodoor', 'nodoor', 'screen_door_0_r')); self.assertIn('barrier_shut', f); self.assertIn('openables_move', f)
  def test_overslide(self):
    rep = mutant(self.I, 'over', 'travel', 'screen_door_0_l', '1.3'); o = next(x for x in rep['openings'] if 'screen_door_0_l' in x['panels'])
    self.assertGreater(o['swing']['clashes'], 0)

class SkyPlaza(unittest.TestCase):
  I = 'hw_sky_plaza'
  def test_gate_never_hung(self):
    mutant_path(self.I, 'nogate', 'nodoor', 'dock_gate_a')
    rep2 = walk(self.I, mutant_path(self.I, 'nogate2', 'nodoor', 'dock_gate_b', src_tag='nogate'))
    f = failed(rep2); self.assertIn('openings', f); self.assertIn('openables_move', f); self.assertIn('barrier_shut', f)
  def test_pane_left_out_of_the_balustrade(self):
    self.assertIn('barrier_shut', failed(mutant(self.I, 'hole', 'hole', '0.2495', '0.442', '0.957', '0.272', '0.4876', '0.970')))   # 13 Dec: bbox now the 48 m keel, 79 m tall
  def test_overswing_hits_the_balustrade(self):
    rep = mutant(self.I, 'over', 'travel', 'dock_gate_a', '2.0'); self.assertGreater(rep['openings'][0]['swing']['clashes'], 0)
  def test_jammed_gate(self):
    mutant_path(self.I, 'jam1', 'travel', 'dock_gate_b', '0.15')
    rep = walk(self.I, mutant_path(self.I, 'jam2', 'travel', 'dock_gate_a', '0.15', src_tag='jam1')); self.assertFalse(rep['openings'][0]['open']['fits'])

class MooringMast(unittest.TestCase):
  I = 'hw_mooring_mast'
  def test_no_hatch_leaves_the_ladderway_open(self):
    f = failed(mutant(self.I, 'nodoor', 'nodoor', 'head_hatch')); self.assertIn('openings', f); self.assertIn('barrier_shut', f); self.assertIn('openables_move', f)
  def test_hatch_overswing_hits_the_deck(self):
    rep = mutant(self.I, 'over', 'travel', 'head_hatch', '2.0'); self.assertGreater(rep['openings'][0]['swing']['clashes'], 0)
  def test_hatch_barely_lifts(self):
    rep = mutant(self.I, 'jam', 'travel', 'head_hatch', '0.2'); self.assertFalse(rep['openings'][0]['open']['fits'])

class SkySkiff(unittest.TestCase):
  I = 'hw_sky_skiff'
  def test_no_lid(self):
    f = failed(mutant(self.I, 'nodoor', 'nodoor', 'locker_lid')); self.assertIn('openings', f); self.assertIn('openables_move', f)
  def test_lid_hinged_the_wrong_way(self):   # swings down into its own locker
    rep = mutant(self.I, 'wrong', 'travel', 'locker_lid', '-0.5'); self.assertGreater(rep['openings'][0]['swing']['clashes'], 0)
  def test_lid_barely_lifts(self):
    rep = mutant(self.I, 'jam', 'travel', 'locker_lid', '0.05'); self.assertFalse(rep['openings'][0]['open']['fits'])

def mutant_path(i, tag, *margs, src_tag=None):
  src = os.path.join(TMP, '%s_%s_raw_1.glb' % (i, src_tag)) if src_tag else build(i); dst = os.path.join(TMP, '%s_%s_raw_1.glb' % (i, tag))
  _bl(os.path.join(HERE, 'mutate.py'), src, dst, *margs); return dst

if __name__ == '__main__': unittest.main(verbosity=2)
