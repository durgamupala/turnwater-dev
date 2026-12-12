# Works machines, rigged: every moving part of every machine is driven the way the real machine drives it, and the
# motion is checked on CPU.
# Each machine is built from its spec (invent/craft.py with works/forms.py, small bake, no downloads), cut into parts
# (works/fit_works.py) and rigged (works/rig.py). Then:
#   - rig.py's own verdict is OK: no part passes through the frame or another part at any step, pivots sit on axles,
#     gears mesh at the right ratio, rods keep their length, parts stay in range, loops close, rpm is in its working band
#   - the clips written into the glb are read back here, in plain Python, and checked against the coupling laws
#     independently of rig.py: lantern turns ratio x the wheel, crosshead follows the exact slider-crank law, pump rod
#     follows the handle's eye, rope payout = drum radius x turn, rod and rope ends stay on their pins, loops close
#   - rig.py is broken on purpose (gear turned the wrong way, crank half a turn out, ranges tripled) and must say FIX
#   python3 -m unittest discover -s tools/pipes/works/tests -v
# Needs Blender: the bpy module importable by BPY_PYTHON (default: this python), or BLENDER=/path/to/blender.
# TEST_OUT=dir keeps the built glbs and reports (default: a temp dir). TEST_MACHINES=a,b picks machines (spec ids).
# TEST_RES=256 texture bake size. TEST_JOBS=2 machines built at once.
import os, sys, json, math, shutil, subprocess, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WORKS = os.path.dirname(HERE); PIPES = os.path.dirname(WORKS)
REPO = os.path.dirname(os.path.dirname(PIPES)); sys.path.insert(0, WORKS)
import rig_math as RM
ALL = ['era2_kick_wheel', 'era2_warp_loom', 'era2_wattle_fence', 'era2_well_windlass', 'era3_forge_bellows', 'era4_post_mill',
       'era4_treadwheel_crane', 'era4_water_mill', 'era5_lift_pump', 'era6_steam_engine']
MACHINES = [m for m in os.environ.get('TEST_MACHINES', ','.join(ALL)).split(',') if m]
RES = os.environ.get('TEST_RES', '256'); JOBS = int(os.environ.get('TEST_JOBS', '2'))
OUT = os.environ.get('TEST_OUT') or tempfile.mkdtemp(prefix='works_rig_'); os.makedirs(OUT, exist_ok=True)

def blender(script, args, env=None, timeout=3600):
  B = os.environ.get('BLENDER')
  cmd = ([B, '-b', '--factory-startup', '-P', script, '--'] if B else [os.environ.get('BPY_PYTHON', sys.executable), script, '--']) + args
  r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=OUT, env=dict(os.environ, **(env or {})))
  return r.returncode, r.stdout[-4000:] + r.stderr[-4000:]
def load(p):
  with open(p) as f: return json.load(f)
_cache = {}
def once(key, fn):
  if key not in _cache: _cache[key] = fn()
  return _cache[key]

def fit(mid):
  """craft + fit_works: the machine cut into its moving parts (<id>_bl.glb)"""
  def go():
    d = os.path.join(OUT, mid); os.makedirs(d, exist_ok=True); item = os.path.join(d, mid + '.json')
    shutil.copy(os.path.join(WORKS, 'specs', mid + '.json'), item); raw = os.path.join(d, 'raw.glb')
    rc, log = blender(os.path.join(PIPES, 'invent', 'craft.py'), [item, os.path.join(REPO, 'public', 'tex', 'pbr'), raw, '1', RES, os.path.join(d, 'concept.png')])
    if not os.path.exists(raw): raise AssertionError('craft %s failed:\n%s' % (mid, log))
    rc, log = blender(os.path.join(WORKS, 'fit_works.py'), [raw, item, d], env={'USE_JSON': os.path.join(d, 'raw.use.json')})
    g = os.path.join(d, mid + '_bl.glb')
    if not os.path.exists(g): raise AssertionError('fit_works %s failed:\n%s' % (mid, log))
    return g
  return once(('fit', mid), go)
def rig(mid, mutate='', clips=''):
  """rig.py on the fitted machine: (report, rigged glb)"""
  def go():
    src = fit(mid); tag = '_' + mutate if mutate else ''
    out = os.path.join(OUT, mid, mid + '_rig%s.glb' % tag); rep = os.path.join(OUT, mid, 'rig%s.json' % tag)
    rc, log = blender(os.path.join(WORKS, 'rig.py'), [src, out, rep], env={'RIG_MUTATE': mutate, 'RIG_CLIPS': clips})
    if not os.path.exists(rep): raise AssertionError('rig.py crashed on %s:\n%s' % (mid, log))
    return load(rep), out
  return once(('rig', mid, mutate, clips), go)
def setUpModule():
  with ThreadPoolExecutor(JOBS) as ex: list(ex.map(lambda m: rig(m), MACHINES))

# ---------------------------------------------------------------- reading the written clips back (plain Python)
class Clip:
  """a rigged glb's nodes, posed at any time of one of its clips"""
  def __init__(s, path):
    s.j, s.b = RM.glb_read(path); j = s.j
    root = j['nodes'][j['scenes'][j.get('scene', 0)]['nodes'][0]]; s.tw = json.loads(root['extras']['tw'])
    s.MV = {m['name']: m for m in s.tw['movers']}; s.LK = {l['name']: l for l in s.tw.get('links', [])}
    s.parent = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}
    tags = {i: json.loads(n['extras']['tw']) if isinstance(n.get('extras', {}).get('tw'), str) else n.get('extras', {}).get('tw')
            for i, n in enumerate(j['nodes'])}
    def first(key, name):
      ix = sorted((i for i, t in tags.items() if isinstance(t, dict) and t.get(key) == name), key=lambda i: j['nodes'][i]['name'])
      return next((i for i in ix if 'LOD0' in j['nodes'][i]['name']), ix[0] if ix else None)
    s.mnode = {m: first('mover', m) for m in s.MV}; s.lnode = {l: first('link', l) for l in s.LK}
    s.anim = {a['name']: k for k, a in enumerate(j.get('animations', []))}
    s.rest = s.worlds({})
  def local(s, i, ov):
    n = s.j['nodes'][i]
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    t = ov.get('translation', n.get('translation', [0, 0, 0])); r = ov.get('rotation', n.get('rotation', [0, 0, 0, 1]))
    sc = ov.get('scale', n.get('scale', [1, 1, 1])); x, y, z, w = r; nn = math.sqrt(x * x + y * y + z * z + w * w); x, y, z, w = x / nn, y / nn, z / nn, w / nn
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4); M[:3, :3] = R * np.array(sc, float); M[:3, 3] = t; return M
  def worlds(s, ov):
    W = {}
    def w(i):
      if i not in W: W[i] = (w(s.parent[i]) if i in s.parent else np.eye(4)) @ s.local(i, ov.get(i, {}))
      return W[i]
    for i in range(len(s.j['nodes'])): w(i)
    return W
  def times(s, clip):
    a = s.j['animations'][s.anim[clip]]; return [r[0] for r in RM.accessor_floats(s.j, s.b, a['samplers'][0]['input'])]
  def pose(s, clip, t):
    """{node: world-space motion since rest} at time t of the clip"""
    ov = {}
    for (n, path), v in RM.sample_animation(s.j, s.b, s.anim[clip], t).items(): ov.setdefault(n, {})[path] = list(v)
    W = s.worlds(ov); return {i: W[i] @ np.linalg.inv(s.rest[i]) for i in W}
def apply(D, p): return tuple((D @ np.array(list(p) + [1.0]))[:3])
def turned(C, D, m):
  """signed angle (rad) a rotate mover has turned about its own axis, from its motion matrix D"""
  mv = C.MV[m]; a = np.array(RM.unit(mv['axis_gltf'])); c = np.array(mv['pivot_gltf'])
  e = np.cross(a, [1.0, 0, 0]); e = e if np.linalg.norm(e) > 0.1 else np.cross(a, [0, 1.0, 0]); e /= np.linalg.norm(e)
  d = np.array(apply(D, c + e)) - np.array(apply(D, c)); return math.atan2(float(np.cross(e, d) @ a), float(e @ d))
def slid(C, D, m):
  mv = C.MV[m]; c = mv['pivot_gltf']; return float(np.dot(np.subtract(apply(D, c), c), RM.unit(mv['axis_gltf'])))
def unwrap(xs):
  out = [xs[0]]
  for x in xs[1:]: out.append(out[-1] + (x - out[-1] + math.pi) % (2 * math.pi) - math.pi)
  return out
def C_turning(mid):
  return {m for m, v in Clip(rig(mid)[1]).MV.items() if v['motion'] == 'rotate'}
def rigged(mid):
  if mid not in MACHINES: raise unittest.SkipTest('%s not in TEST_MACHINES' % mid)
  return Clip(rig(mid)[1])

# ---------------------------------------------------------------- the tests
class EveryMachine(unittest.TestCase):
  def test_rig_verdict_ok(self):
    for mid in MACHINES:
      with self.subTest(machine=mid):
        rep, _ = rig(mid); self.assertEqual(rep['verdict'], 'OK', rep['issues'])
        for c in rep['clips']:
          self.assertGreater(c.get('checked_steps', 0), 0, c['name'])
          if 'note' in c:   # only a looping clip may be checked over its first part, and every turning part turned whole
            self.assertTrue(c['loop'], c['note'])
            for m, (lo, hi) in c['range'].items():
              if m in C_turning(mid) and hi - lo > 1e-3: self.assertGreaterEqual(hi - lo, 359.9, (c['name'], m))
  def test_clips_written_and_loops_close(self):
    for mid in MACHINES:
      with self.subTest(machine=mid):
        rep, g = rig(mid); C = Clip(g)
        self.assertEqual(set(C.anim), {c['name'] for c in rep['clips']}); self.assertEqual(C.tw['rig']['verdict'], 'OK')
        for c in rep['clips']:
          ts = C.times(c['name']); self.assertAlmostEqual(ts[-1], c['duration_s'], places=2)
          a, z = C.pose(c['name'], 0.0), C.pose(c['name'], ts[-1])
          home = z if c.get('reverse_of') else a   # a clip starts at rest (the model as built); its reverse ends there
          for i in home:
            self.assertLess(np.abs(home[i] - np.eye(4)).max(), 1e-3, '%s: %s is off its rest pose at the %s' % (c['name'], C.j['nodes'][i]['name'], 'end' if c.get('reverse_of') else 'start'))
          if c.get('reverse_of'):   # and it is its pair run backwards
            src = next(x for x in rep['clips'] if x['name'] == c['reverse_of']); fwd = C.pose(src['name'], src['duration_s'])
            for i in a: self.assertLess(np.abs(a[i] - fwd[i]).max(), 2e-3, '%s does not start where %s ends' % (c['name'], src['name']))
          if c['loop']:
            for i in a: self.assertLess(np.abs(z[i] - a[i]).max(), 2e-3, '%s: %s does not come back' % (c['name'], C.j['nodes'][i]['name']))
  def test_every_part_moves(self):
    for mid in MACHINES:
      with self.subTest(machine=mid):
        C = Clip(rig(mid)[1]); moved = set()
        for clip in C.anim:
          ts = C.times(clip)
          for t in ts[::max(1, len(ts) // 40)]:
            P = C.pose(clip, t); moved |= {m for m, i in C.mnode.items() if np.abs(P[i] - np.eye(4)).max() > 1e-3}
        self.assertEqual(moved, set(C.MV), 'parts that never move in any clip: %s' % (set(C.MV) - moved))

class Couplings(unittest.TestCase):
  """the written clips against the coupling laws, independently of rig.py"""
  def test_water_mill_lantern_turns_ratio_times_the_wheel(self):
    C = rigged('era4_water_mill'); ts = C.times('work')[:60]; k = C.MV['stones']['couple']['ratio']
    P = [C.pose('work', t) for t in ts]
    w = unwrap([turned(C, p[C.mnode['wheel']], 'wheel') for p in P]); st = unwrap([turned(C, p[C.mnode['stones']], 'stones') for p in P])
    self.assertGreater(abs(w[-1]), 0.1)
    for a, b in zip(w, st): self.assertAlmostEqual(abs(b), k * abs(a), delta=math.radians(0.5) + 0.002 * k * abs(a))
  def test_post_mill_stones_and_sails_ride_the_body_round(self):
    C = rigged('era4_post_mill'); ts = C.times('wind_round')
    for t in ts[::max(1, len(ts) // 10)]:
      P = C.pose('wind_round', t); B = P[C.mnode['body']]
      for m in ('sails', 'stones'): self.assertLess(np.abs(P[C.mnode[m]] - B).max(), 1e-3, m)   # nothing turns inside
  def test_steam_engine_crosshead_follows_the_crank_exactly(self):
    C = rigged('era6_steam_engine'); fly, xh = C.MV['flywheel'], C.MV['crosshead']; cp = xh['couple']
    rod = C.LK['conrod']; err = 0.0
    for t in C.times('run'):
      P = C.pose('run', t); th = turned(C, P[C.mnode['flywheel']], 'flywheel')
      s = RM.slider_crank(tuple(fly['axis_gltf']), tuple(fly['pivot_gltf']), tuple(cp['pin_at']), tuple(xh['pivot_gltf']), tuple(xh['axis_gltf']), th)
      err = max(err, abs(slid(C, P[C.mnode['crosshead']], 'crosshead') - s))
      R = P[C.lnode['conrod']]   # the rod's two eyes stay on the crosshead pin and the crank pin
      for end in ('a', 'b'):
        on = P[C.mnode[rod[end]['mover']]]
        self.assertLess(np.linalg.norm(np.subtract(apply(R, rod[end]['pos_gltf']), apply(on, rod[end]['pos_gltf']))), 0.002, (t, end))
    self.assertLess(err, 0.001)
  def test_lift_pump_rod_follows_the_handle_eye(self):
    C = rigged('era5_lift_pump'); h, rd = C.MV['handle'], C.MV['rod']; lo = hi = 0.0
    for t in C.times('pump'):
      P = C.pose('pump', t); th = turned(C, P[C.mnode['handle']], 'handle')
      s = RM.lever(tuple(h['axis_gltf']), tuple(h['pivot_gltf']), tuple(rd['couple']['at']), tuple(rd['axis_gltf']), th)[0]
      sr = slid(C, P[C.mnode['rod']], 'rod'); self.assertAlmostEqual(sr, s, delta=0.001); lo, hi = min(lo, sr), max(hi, sr)
      self.assertLessEqual(abs(math.degrees(th)), max(abs(x) for x in h['range_deg']) + 0.5)
    self.assertGreater(hi - lo, 0.05)   # a real stroke, both ways
  def test_crane_load_rises_rope_payout_times_wheel_turn(self):
    C = rigged('era4_treadwheel_crane'); r = C.MV['wheel']['rope']['r']; fall = C.LK['fall']; ts = C.times('lift')
    P0 = C.pose('lift', 0.0); y0 = apply(P0[C.mnode['load']], C.MV['load']['pivot_gltf'])[1]
    sub = ts[::max(1, len(ts) // 200)] + [ts[-1]]; ths = unwrap([turned(C, C.pose('lift', t)[C.mnode['wheel']], 'wheel') for t in sub])
    for t, th in zip(sub, ths):   # the hook only rises, by the rope the wheel winds in
      lift = apply(C.pose('lift', t)[C.mnode['load']], C.MV['load']['pivot_gltf'])[1] - y0
      self.assertGreaterEqual(lift, -1e-4); self.assertAlmostEqual(lift, r * abs(th), delta=0.01)
    P = C.pose('lift', ts[-1]); lift = apply(P[C.mnode['load']], C.MV['load']['pivot_gltf'])[1] - y0
    self.assertGreater(lift, 2.0)   # the hook comes up its 3 m
    R = P[C.lnode['fall']]   # the fall rope: top end stays under the jib sheave, bottom end on the load
    self.assertLess(np.linalg.norm(np.subtract(apply(R, fall['a']['pos_gltf']), fall['a']['pos_gltf'])), 0.002)
    self.assertLess(np.linalg.norm(np.subtract(apply(R, fall['b']['pos_gltf']), apply(P[C.mnode['load']], fall['b']['pos_gltf']))), 0.002)
  def test_well_bucket_goes_down_the_shaft_on_its_rope(self):
    C = rigged('era2_well_windlass'); hang = C.LK['hang']; ts = C.times('lower'); P = C.pose('lower', ts[-1])
    drop = apply(P[C.mnode['bucket']], C.MV['bucket']['pivot_gltf'])[1] - C.MV['bucket']['pivot_gltf'][1]
    self.assertLess(drop, -3.0)   # well down the shaft
    R = P[C.lnode['hang']]
    self.assertLess(np.linalg.norm(np.subtract(apply(R, hang['b']['pos_gltf']), apply(P[C.mnode['bucket']], hang['b']['pos_gltf']))), 0.002)

class BrokenOnPurpose(unittest.TestCase):
  """rig.py must catch a real fault, not just pass"""
  def test_gear_turned_the_wrong_way_jams(self):
    if 'era4_water_mill' not in MACHINES: self.skipTest('water mill not built')
    rep, _ = rig('era4_water_mill', 'gear_sense'); self.assertEqual(rep['verdict'], 'FIX')
    self.assertTrue(any(i.startswith('jam') for i in rep['issues']), rep['issues'])
  def test_crank_half_a_turn_out_breaks_the_rod(self):
    if 'era6_steam_engine' not in MACHINES: self.skipTest('steam engine not built')
    rep, _ = rig('era6_steam_engine', 'crank_phase'); self.assertEqual(rep['verdict'], 'FIX')
    self.assertTrue(any(i.startswith(('rod', 'jam')) for i in rep['issues']), rep['issues'])
  def test_overdriven_parts_leave_their_range(self):
    for mid in ('era5_lift_pump', 'era3_forge_bellows'):
      if mid not in MACHINES: continue
      with self.subTest(machine=mid):
        rep, _ = rig(mid, 'range'); self.assertEqual(rep['verdict'], 'FIX')
        self.assertTrue(any(i.startswith(('range', 'jam')) for i in rep['issues']), rep['issues'])

if __name__ == '__main__': unittest.main()
