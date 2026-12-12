# Works machines, rigged: every moving part of every machine is driven the way the real machine drives it, and the
# motion is checked on CPU.
# Each machine is built from its spec (invent/craft.py with works/forms.py, small bake, no downloads), cut into parts
# (works/fit_works.py) and rigged (works/rig.py). Then:
#   - rig.py's own verdict is OK: no part passes through the frame or another part at any step, pivots sit on axles,
#     gears mesh at the right ratio, rods keep their length, parts stay in range, loops close, rpm is in its working band
#   - the clips written into the glb are read back here, in plain Python, and checked against the coupling laws
#     independently of rig.py: lantern turns ratio x the wheel, crosshead follows the exact slider-crank law, pump rod
#     follows the handle's eye, rope payout = drum radius x turn, rod and rope ends stay on their pins, loops close
#     bow drill spindle rim moves with the bow, pump drill cords keep their wound length and the bar hangs on them,
#     the flywheel carries the energy to wind the bar back up, the fire plough's tip stays in its groove
#   - rig.py is broken on purpose (gear turned the wrong way, crank half a turn out, ranges tripled, the bow's thong
#     slipping on the spindle, the pump drill's flywheel loose and still, the plough driven 10 deg off its groove) and
#     must say FIX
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
ALL = ['era2_kick_wheel', 'era2_wattle_fence', 'era2_well_windlass', 'era3_forge_bellows', 'era4_post_mill',
       'era4_treadwheel_crane', 'era4_water_mill', 'era5_lift_pump', 'era4_steam_engine',
       'era1_bow_drill', 'era1_pump_drill', 'era1_fire_plough', 'era1_hand_drill', 'era4_canal_lock', 'era4_brick_kiln', 'era5_street_lamp', 'era4_hand_press', 'era3_bloomery', 'era2_palisade', 'era5_dynamo', 'era2_animal_mill', 'era5_oil_derrick', 'era4_town_gate', 'era6_tower_crane', 'era6_oil_pipeline', 'era7_dish_antenna', 'era5_line_shaft', 'era6_robot_cell', 'era7_launch_tower', 'era6_sts_crane']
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
    C = rigged('era4_steam_engine'); fly, xh = C.MV['flywheel'], C.MV['crosshead']; cp = xh['couple']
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

  # ---- era I hand machines
  def test_bow_drill_spindle_rim_moves_with_the_bow(self):
    C = rigged('era1_bow_drill'); sp, bw = C.MV['spindle'], C.MV['bow']; r = sp['couple']['r']; ts = C.times('drill')
    P = [C.pose('drill', t) for t in ts]; th = unwrap([turned(C, p[C.mnode['spindle']], 'spindle') for p in P])
    s = [slid(C, p[C.mnode['bow']], 'bow') for p in P]
    for a, b in zip(th, s): self.assertAlmostEqual(abs(a) * r, abs(b), delta=0.0015)   # the thong does not slip
    self.assertGreater(max(abs(x) for x in th) / (2 * math.pi), 2.0)   # turns a stroke: a long bow on a thin spindle
    a, z = th[0], th[-1]; self.assertLess(abs(z - a), 1e-2)   # back the other way on the return: ends where it began
    lk = C.LK['thong_near']   # the thong's end stays tied to the bow tip
    for p in P[::max(1, len(P) // 12)]:
      self.assertLess(np.linalg.norm(np.subtract(apply(p[C.lnode['thong_near']], lk['a']['pos_gltf']), apply(p[C.mnode['bow']], lk['a']['pos_gltf']))), 0.002)
  def test_pump_drill_cords_and_flywheel(self):
    C = rigged('era1_pump_drill'); cp = C.MV['bar']['couple']; T, r = cp['wound_rad'], cp['r']; ts = C.times('drill')
    P = [C.pose('drill', t) for t in ts]; th = unwrap([turned(C, p[C.mnode['spindle']], 'spindle') for p in P])
    drop = [slid(C, p[C.mnode['bar']], 'bar') for p in P]
    for l in cp['links']:   # each cord: free length = rest + r x the turns unwound, its ends on the bar and the spindle
      lk = C.LK[l]; L0 = float(np.linalg.norm(np.subtract(lk['b']['pos_gltf'], lk['a']['pos_gltf'])))
      for p, a in zip(P, th):
        A = apply(p[C.mnode['bar']], lk['a']['pos_gltf']); B = apply(p[C.mnode['spindle']], lk['b']['pos_gltf'])
        self.assertAlmostEqual(float(np.linalg.norm(np.subtract(B, A))), L0 + r * (T - abs(T - abs(a))), delta=0.002)
    k = max(range(len(drop)), key=lambda i: drop[i])
    self.assertAlmostEqual(abs(th[k]), T, delta=0.3)   # the bar is lowest when the cords hang straight (within ~15 deg: their ends turn with the spindle)
    self.assertGreater(drop[k], 0.08); self.assertLess(abs(drop[-1]), 1e-3)   # a real stroke, and back up
    self.assertAlmostEqual(abs(th[len(th) // 2]), 2 * T, delta=0.1)   # the flywheel winds them the other way, as far
    mesh = C.j['meshes'][C.j['nodes'][C.mnode['wound']]['mesh']]   # the wound cord: a morph to unwound
    self.assertEqual(mesh['extras']['targetNames'], ['unwound'])
    w = lambda t: RM.sample_animation(C.j, C.b, C.anim['drill'], t)[(C.mnode['wound'], 'weights')][0]
    self.assertLess(w(0.0), 0.01); self.assertGreater(w(ts[k]), 0.95); self.assertLess(w(ts[len(ts) // 2]), 0.05)
    rep, _ = rig('era1_pump_drill'); mo = rep['clips'][0]['momentum']
    self.assertGreaterEqual(mo['energy_j'], 1.5 * mo['to_rewind_j']); self.assertGreater(mo['by_part_j']['flywheel'], 0.9 * mo['energy_j'])
  def test_fire_plough_tip_stays_in_its_groove(self):
    C = rigged('era1_fire_plough'); sh = C.MV['shaft']; g = sh['groove']; a, b = np.array(g['a']), np.array(g['b'])
    u = (b - a) / np.linalg.norm(b - a); up = np.array([0, 1.0, 0]); ss = []
    for t in C.times('plough'):
      d = np.array(apply(C.pose('plough', t)[C.mnode['shaft']], sh['tip'])) - a; s_ = d @ u; h = d @ up
      self.assertLessEqual(np.linalg.norm(d - s_ * u - h * up), g['w'] / 2 - sh['tip_r'] + 1e-3)   # sideways
      self.assertAlmostEqual(h, sh['tip_r'], delta=0.002); ss.append(s_)   # on the floor
      self.assertGreaterEqual(s_, sh['tip_r'] - 1e-3); self.assertLessEqual(s_, np.linalg.norm(b - a) - sh['tip_r'] + 1e-3)
    self.assertGreater(max(ss) - min(ss), 0.9 * sh['travel_m'])   # the whole stroke

  def test_hand_drill_palms_roll_the_spindle_both_ways(self):
    C = rigged('era1_hand_drill'); sp = C.MV['spindle']; pa = sp['palms']; r = pa['r']; ts = C.times('drill')
    P = [C.pose('drill', t) for t in ts]; th = unwrap([turned(C, p[C.mnode['spindle']], 'spindle') for p in P])
    pn = {}
    for i, n in enumerate(C.j['nodes']):
      tw = n.get('extras', {}).get('tw'); tw = json.loads(tw) if isinstance(tw, str) else tw
      if isinstance(tw, dict) and 'palm' in tw: pn[tw['palm']] = i
    self.assertEqual(set(pn), {'left', 'right'})
    u = np.array(RM.unit(sp['axis_gltf'])); top, low = np.array(pa['top']), np.array(pa['low'])
    at = lambda p, k: np.array(apply(p[pn[k]], C.rest[pn[k]][:3, 3]))   # a palm's centre, posed
    e = at(P[0], 'left') - top; e = e - (e @ u) * u; e /= np.linalg.norm(e); tg = np.cross(u, e)   # the left palm's side, and the rim's way there
    hs = []
    for p, a in zip(P, th):
      L, R = at(p, 'left'), at(p, 'right'); h = float((L - top) @ u); hs.append(h)
      self.assertAlmostEqual(float((R - top) @ u), h, delta=1e-4)   # both palms at one height
      sL = float((L - top) @ tg); sR = -float((R - top) @ tg)
      self.assertAlmostEqual(sL, sR, delta=1e-4)   # they slide opposite ways, as far as each other
      self.assertAlmostEqual(a * r, sL, delta=0.0015)   # and the rim moves with them: no slip, both ways
      self.assertAlmostEqual(float((L - top) @ e), r, delta=1e-4); self.assertAlmostEqual(-float((R - top) @ e), r, delta=1e-4)   # on the stalk's surface
      self.assertLessEqual(h, 1e-4); self.assertGreaterEqual(h, float((low - top) @ u) - 1e-4)   # within the run
    self.assertGreater(max(th) / (2 * math.pi), 2.0); self.assertLess(min(th), 0.05)   # more than 2 turns a pass, and back again
    k = min(range(len(hs)), key=lambda i: hs[i]); self.assertGreater(-hs[k], 0.9 * float(np.linalg.norm(top - low)))   # the palms work the whole way down
    self.assertTrue(all(b_ <= a_ + 1e-4 for a_, b_ in zip(hs[:k], hs[1:k + 1])))   # never back up while they rub
    self.assertLess(abs(th[-1] - th[0]), 1e-2); self.assertLess(abs(hs[-1] - hs[0]), 1e-3)   # then back to the top, the spindle where it began
    tip, sk = np.array(sp['tip']), sp['socket']   # the foot stays in its socket, on its floor
    for p in P:
      d = np.array(apply(p[C.mnode['spindle']], tip)) - np.array(sk['c']); al = float(d @ u)
      self.assertLessEqual(float(np.linalg.norm(d - al * u)), sk['r'] - sp['tip_r'] + 1e-3); self.assertLess(abs(al), 0.002)
  def test_hand_drill_fit_passes(self):
    if 'era1_hand_drill' not in MACHINES: self.skipTest('hand drill not built')
    rig('era1_hand_drill'); f = load(os.path.join(OUT, 'era1_hand_drill', 'fit.json'))['fit']
    self.assertEqual(f['verdict'], 'PASS', f['issues']); fn = f['function']
    self.assertGreaterEqual(fn['socket_flux_kw_m2'], fn['flux_min_kw_m2']); self.assertGreaterEqual(fn['palm_run_m'], 0.25)

class BrokenOnPurpose(unittest.TestCase):
  """rig.py must catch a real fault, not just pass"""
  def test_gear_turned_the_wrong_way_jams(self):
    if 'era4_water_mill' not in MACHINES: self.skipTest('water mill not built')
    rep, _ = rig('era4_water_mill', 'gear_sense'); self.assertEqual(rep['verdict'], 'FIX')
    self.assertTrue(any(i.startswith('jam') for i in rep['issues']), rep['issues'])
  def test_crank_half_a_turn_out_breaks_the_rod(self):
    if 'era4_steam_engine' not in MACHINES: self.skipTest('steam engine not built')
    rep, _ = rig('era4_steam_engine', 'crank_phase'); self.assertEqual(rep['verdict'], 'FIX')
    self.assertTrue(any(i.startswith(('rod', 'jam')) for i in rep['issues']), rep['issues'])
  def test_overdriven_parts_leave_their_range(self):
    for mid in ('era5_lift_pump', 'era3_forge_bellows', 'era4_canal_lock', 'era4_brick_kiln'):   # the lock: leaves driven past open swing into their recess walls
      if mid not in MACHINES: continue
      with self.subTest(machine=mid):
        rep, _ = rig(mid, 'range'); self.assertEqual(rep['verdict'], 'FIX')
        self.assertTrue(any(i.startswith(('range', 'jam')) for i in rep['issues']), rep['issues'])

  def test_bow_thong_slipping_on_the_spindle(self):
    if 'era1_bow_drill' not in MACHINES: self.skipTest('bow drill not built')
    rep, _ = rig('era1_bow_drill', 'cord_slip'); self.assertEqual(rep['verdict'], 'FIX')
    self.assertTrue(any(i.startswith('cord') for i in rep['issues']), rep['issues'])
  def test_pump_drill_flywheel_not_turning(self):
    if 'era1_pump_drill' not in MACHINES: self.skipTest('pump drill not built')
    rep, _ = rig('era1_pump_drill', 'flywheel_still'); self.assertEqual(rep['verdict'], 'FIX')
    self.assertTrue(any(i.startswith('momentum') for i in rep['issues']), rep['issues'])
  def test_plough_driven_off_its_groove(self):
    if 'era1_fire_plough' not in MACHINES: self.skipTest('fire plough not built')
    rep, _ = rig('era1_fire_plough', 'off_groove'); self.assertEqual(rep['verdict'], 'FIX')
    self.assertTrue(any(i.startswith(('track', 'jam')) for i in rep['issues']), rep['issues'])

  def test_hand_drill_foot_skating_out_of_its_socket(self):
    if 'era1_hand_drill' not in MACHINES: self.skipTest('hand drill not built')
    rep, _ = rig('era1_hand_drill', 'tip_wander'); self.assertEqual(rep['verdict'], 'FIX')
    self.assertTrue(any(i.startswith('socket') for i in rep['issues']), rep['issues'])
  # canal lock: the works check on planted faults (plain Python, no Blender); m = the built lock as fit_works measured it
  LOCK = {'chamber_w': 2.6, 'chamber_l': 12.0, 'rise': 1.8, 'depth': 0.9, 'leaf_l': 1.57, 'top_l': 3.03, 'mitre_deg': 18, 'rail_t': 0.19, 'rail_h': 0.18,
          'rails': 6, 'rails_top': 3, 'leaf_kg': 820.0, 'top_kg': 873.0, 'heel_r': 0.13, 'beam_arm': 2.45, 'beam_z_above_path': 0.88, 'paddle_a': 0.096,
          'n_top': 2, 'n_low': 2, 'paddle_kg': 19.8, 'paddle_head_top': 0.438, 'paddle_head_low': 1.8, 'pinion_r': 0.03, 'gear_ratio': 2.0, 'key_r': 0.28, 'freeboard': 0.4}
  def lock(self, **kw):
    import function as FN
    sp = load(os.path.join(WORKS, 'specs', 'era4_canal_lock.json'))['fit']; return FN.canal_lock(dict(self.LOCK, **kw), sp)[1]
  def test_canal_lock_as_built_passes(self):
    self.assertEqual(self.lock(), [])
  def test_canal_lock_planted_faults(self):
    for kw, says in (({'rail_t': 0.07}, 'rail bent'), ({'beam_arm': 0.5}, 'on its beam'), ({'mitre_deg': 40}, 'mitre'),
                     ({'paddle_a': 0.01}, 'chamber fills in'), ({'beam_z_above_path': 1.6}, 'balance beam'), ({'freeboard': 0.1}, 'to the coping'),
                     ({'gear_ratio': 0.2, 'key_r': 0.1}, 'paddle key')):
      with self.subTest(fault=kw): self.assertTrue(any(says in i for i in self.lock(**kw)), (kw, self.lock(**kw)))
  # brick kiln: the works check on planted faults (plain Python); m = the built kiln as fit_works measured it
  KILN = {'inner_l': 4.2, 'inner_w': 3.0, 'wall_h': 3.0, 'wall_t': 0.7, 'set_h': 2.56, 'set_share': 0.5, 'n_fire': 8, 'fire_w': 0.36, 'wicket_w': 0.8,
          'brick': [0.215, 0.1025, 0.065], 'outer_area_m2': 76.8, 'wall_kg': 63900.0}
  def kiln(self, **kw):
    import function as FN
    sp = load(os.path.join(WORKS, 'specs', 'era4_brick_kiln.json'))['fit']; return FN.brick_kiln(dict(self.KILN, **kw), sp)[1]
  def test_brick_kiln_as_built_passes(self):
    self.assertEqual(self.kiln(), [])
  def test_brick_kiln_planted_faults(self):
    for kw, says in (({'wall_t': 0.06}, 'outer wall'), ({'n_fire': 2}, 'more than a stoker'), ({'set_h': 30.0}, 'crushes its bottom course'),
                     ({'set_h': 0.2}, 'draught'), ({'wall_h': 6.0, 'wall_t': 0.5}, 'bow in the fire'), ({'fire_w': 0.12}, 'fire holes'),
                     ({'wicket_w': 0.4}, 'wicket'), ({'set_share': 0.05}, 'per 1000 bricks')):
      with self.subTest(fault=kw): self.assertTrue(any(says in i for i in self.kiln(**kw)), (kw, self.kiln(**kw)))
  # stone arch bridge: thrust line and the rest on planted faults (plain Python); m = the built bridge as fit_works measured it
  BRIDGE = {'span': 8.0, 'rise': 2.4, 'ring_d': 0.55, 'spring_z': 1.2, 'abut_t': 1.6, 'bank_z': 4.05, 'hump': 0.4, 'barrel_w': 4.2, 'parapet_t': 0.4,
            'parapet_h': 0.95, 'road_w': 3.4}
  def bridge(self, **kw):
    import function as FN
    sp = load(os.path.join(WORKS, 'specs', 'era3_stone_bridge.json'))['fit']; return FN.stone_bridge(dict(self.BRIDGE, **kw), sp)[1]
  def test_stone_bridge_as_built_passes(self):
    self.assertEqual(self.bridge(), [])
  def test_stone_bridge_planted_faults(self):
    for kw, says in (({'ring_d': 0.12}, 'thrust line'), ({'hump': 1.2, 'bank_z': 3.65}, 'climbs'), ({'hump': 0.1}, 'fill over the crown'),
                     ({'abut_t': 0.4}, 'abutments'), ({'parapet_t': 0.15}, 'parapet'), ({'road_w': 2.0}, 'road'), ({'span': 16.0, 'rise': 1.2, 'bank_z': 3.0}, 'slide')):
      with self.subTest(fault=kw): self.assertTrue(any(says in i for i in self.bridge(**kw)), (kw, self.bridge(**kw)))
  # gas street lamp: planted faults (plain Python)
  LAMP = {'post_h': 3.2, 'shaft_r': 0.055, 'wall_t': 0.01, 'crit_z': 0.803, 'lant_w': 0.297, 'lant_h': 0.55, 'arm_z': 2.9, 'cock_z': 3.05, 'lumens': 750, 'spacing': 25.0}
  def lamp(self, **kw):
    import function as FN
    sp = load(os.path.join(WORKS, 'specs', 'era5_street_lamp.json'))['fit']; return FN.street_lamp(dict(self.LAMP, **kw), sp)[1]
  def test_street_lamp_as_built_passes(self):
    self.assertEqual(self.lamp(), [])
  def test_street_lamp_planted_faults(self):
    for kw, says in (({'wall_t': 0.0015}, 'snap'), ({'lumens': 5000}, 'lm per watt'), ({'lumens': 40}, 'under the lamp'), ({'spacing': 60.0}, 'dark between'),
                     ({'cock_z': 5.0}, 'pole reaches')):
      with self.subTest(fault=kw): self.assertTrue(any(says in i for i in self.lamp(**kw)), (kw, self.lamp(**kw)))
  # iron hand press: planted faults (plain Python)
  PRESS = {'crank_r': 0.06, 'toggle_a': 0.07, 'toggle_l': 0.12, 'pull_deg': 70, 'bar_l': 0.75, 'forme_m2': 0.1656, 'head_span': 0.66, 'head_b': 0.24,
           'head_h': 0.2, 'bed_kg': 151.76, 'drum_r': 0.04}
  def press(self, **kw):
    import function as FN
    sp = load(os.path.join(WORKS, 'specs', 'era4_hand_press.json'))['fit']; return FN.hand_press(dict(self.PRESS, **kw), sp)[1]
  def test_hand_press_as_built_passes(self):
    self.assertEqual(self.press(), [])
  def test_hand_press_planted_faults(self):
    for kw, says in (({'forme_m2': 0.5}, 'the pull gives'), ({'bar_l': 0.3}, 'the pull gives'), ({'head_h': 0.06}, 'crack'), ({'pull_deg': 20}, 'platen travels'),
                     ({'bed_kg': 2000}, 'rounce needs')):
      with self.subTest(fault=kw): self.assertTrue(any(says in i for i in self.press(**kw)), (kw, self.press(**kw)))
  # clay shaft bloomery: planted faults (plain Python)
  BLOOM = {'inner_r': 0.16, 'shaft_h': 1.22, 'wall_t': 0.145, 'tuyere_z': 0.22, 'tuyere_deg': 20, 'tap_top': 0.2, 'board_l': 0.6, 'board_w': 0.32, 'open_deg': 14, 'n_bellows': 2}
  def bloom(self, **kw):
    import function as FN
    sp = load(os.path.join(WORKS, 'specs', 'era3_bloomery.json'))['fit']; return FN.bloomery(dict(self.BLOOM, **kw), sp)[1]
  def test_bloomery_as_built_passes(self):
    self.assertEqual(self.bloom(), [])
  def test_bloomery_planted_faults(self):
    for kw, says in (({'n_bellows': 1, 'open_deg': 6}, 'runs cold'), ({'inner_r': 0.08}, 'burns back'), ({'wall_t': 0.03}, 'smelting heat'), ({'shaft_h': 0.5}, 'unreduced'),
                     ({'tuyere_z': 0.05, 'tap_top': 0.04}, 'no room'), ({'tuyere_deg': 60}, 'misses'), ({'tap_top': 0.3}, 'blows out'), ({'board_l': 0.9, 'board_w': 0.45}, 'too hard')):
      with self.subTest(fault=kw): self.assertTrue(any(says in i for i in self.bloom(**kw)), (kw, self.bloom(**kw)))
  # palisade + barred gate: planted faults (plain Python)
  PAL = {'height_m': 2.6, 'log_r': 0.11, 'gap_m': 0.012, 'embed_m': 0.9, 'gate_w': 1.9, 'leaf_kg': 104.0, 'bar_b': 0.14, 'bar_h': 0.18, 'bar_span': 3.04, 'walk_z': 1.288}
  def pal(self, **kw):
    import function as FN
    sp = load(os.path.join(WORKS, 'specs', 'era2_palisade.json'))['fit']; return FN.palisade(dict(self.PAL, **kw), sp)[1]
  def test_palisade_as_built_passes(self):
    self.assertEqual(self.pal(), [])
  def test_palisade_planted_faults(self):
    for kw, says in (({'height_m': 1.9, 'walk_z': 0.6}, 'climbs over'), ({'gap_m': 0.08}, 'gets through'), ({'embed_m': 0.4}, 'leans over'), ({'log_r': 0.025}, 'axe'),
                     ({'log_r': 0.012}, 'crowd'), ({'bar_b': 0.08, 'bar_h': 0.1}, 'snaps the drawbar'), ({'gate_w': 1.2}, 'cart'), ({'leaf_kg': 450}, 'too heavy'),
                     ({'walk_z': 0.8}, 'cannot see'), ({'walk_z': 1.6}, 'exposed')):
      with self.subTest(fault=kw): self.assertTrue(any(says in i for i in self.pal(**kw)), (kw, self.pal(**kw)))
  # belt-driven dynamo: planted faults (plain Python)
  def dyn(self, sp_kw=None, **kw):
    import function as FN
    sp = dict(load(os.path.join(WORKS, 'specs', 'era5_dynamo.json'))['fit'], **(sp_kw or {}))
    m = dict({'arm_r': 0.14, 'arm_l': 0.3, 'gap': 0.006, 'pulley_r': 0.12, 'shaft_r': 0.025, 'rotor_kg': 150.0}, **kw); return FN.dynamo(m, sp)[1]
  def test_dynamo_as_built_passes(self):
    self.assertEqual(self.dyn(), [])
  def test_dynamo_planted_faults(self):
    for sk, kw, says in (({'field_a': 0.8}, {}, 'too weak'), ({'rpm': 800}, {}, 'short of'), ({'conductor_mm2': 3.0}, {}, 'overheats'), ({'rpm': 2400}, {'arm_r': 0.2}, 'burst'),
                         ({}, {'pulley_r': 0.3}, 'flaps'), ({'belt_w_mm': 40}, {}, 'leather allows'), ({}, {'shaft_r': 0.006}, 'twists'), ({}, {'gap': 0.03}, 'too weak')):
      with self.subTest(fault=(sk, kw)): self.assertTrue(any(says in i for i in self.dyn(sk, **kw)), (sk, kw, self.dyn(sk, **kw)))
  # every older machine: its works check on the values measured off the built model (tests/measured/<id>.json, from a
  # CPU fit) must pass, and each planted fault in tests/planted_faults.json (one measured value scaled x0.3 or x3) must
  # be caught with its own message (12 Dec: coordinator asked for planted-fault tests on every item)
  def test_measured_items_pass_and_planted_faults_caught(self):
    import function as FN, copy
    for id_, key, fac, says in load(os.path.join(WORKS, 'tests', 'planted_faults.json')):
      sp = load(os.path.join(WORKS, 'specs', id_ + '.json'))['fit']; m = load(os.path.join(WORKS, 'tests', 'measured', id_ + '.json'))
      with self.subTest(item=id_, ok=True): self.assertEqual(FN.FORMS[sp['form']](copy.deepcopy(m), sp)[1], [])
      mm = copy.deepcopy(m); mm[key] = mm[key] * fac; iss = FN.FORMS[sp['form']](mm, sp)[1]
      with self.subTest(item=id_, fault=(key, fac)): self.assertTrue(any(says in i for i in iss), (id_, key, fac, iss))
  # stepping stones: planted faults (plain Python) on the measured ford
  def ford(self, sp_kw=None, **kw):
    import function as FN
    sp = dict(load(os.path.join(WORKS, 'specs', 'era1_stepping_stones.json'))['fit'], **(sp_kw or {}))
    m = dict(load(os.path.join(WORKS, 'tests', 'measured', 'era1_stepping_stones.json')), **kw); return FN.stepping_stones(m, sp)[1]
  def test_stepping_stones_as_built_passes(self):
    self.assertEqual(self.ford(), [])
  def test_stepping_stones_planted_faults(self):
    M = load(os.path.join(WORKS, 'tests', 'measured', 'era1_stepping_stones.json'))
    for sk, kw, says in (({}, {'bank_edges': [-2.2, 2.2]}, 'too far to step'), ({}, {'water_z': M['water_z'] + 0.05}, 'slippery'),
                         ({}, {'tops': [t + (0.2 if k == 2 else 0) for k, t in enumerate(M['tops'])]}, 'a trip'), ({}, {'stone_w': 0.2}, 'foot does not fit'),
                         ({'flow_ms': 3.5}, {}, 'walks downstream'), ({}, {'stone_kg': 40.0}, 'rocks underfoot')):
      with self.subTest(fault=(sk, list(kw))): self.assertTrue(any(says in i for i in self.ford(sk, **kw)), (sk, kw, self.ford(sk, **kw)))
  def test_hand_drill_spindle_too_short_for_two_hands(self):   # the works check, no Blender: a 28 cm stalk
    import function as FN
    sp = load(os.path.join(WORKS, 'specs', 'era1_hand_drill.json'))['fit']; hw = sp['hand_w']
    m = {'spindle_r': sp['spindle_r'], 'tip_r': sp['fore_r'], 'spindle_l': 0.28, 'socket_r': sp['fore_r'] + 0.0008, 'socket_edge_m': sp['socket_edge_m'],
         'run_m': 0.28 - hw - sp['bottom_clear_m'] - (sp['board_t'] - sp['socket_depth']), 'hand_w': hw, 'notch_deg': sp['notch_deg'], 'spindle_kg': 0.01}
    _, iss = FN.hand_drill(m, sp); self.assertTrue(any('too short for two hands' in i for i in iss), iss)
    m.update(spindle_l=sp['spindle_l'], run_m=0.46); self.assertEqual(FN.hand_drill(m, sp)[1], [])   # the built length is fine

if __name__ == '__main__': unittest.main()
