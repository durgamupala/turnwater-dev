# Planted-fault tests for the tree and crop checks (nature/plant_checks.py), numpy only, no Blender:
#   python3 tools/pipes/nature/plant_checks_test.py        (exit 1 if any check misjudges a case)
# Each case breaks ONE thing in a good tree or crop (shaped like grow.py / crop.py output, split per face the way a
# glTF round trip splits flat-shaded geometry) and the check must go red; the untouched build must pass every check.
# The real builds (grow.py, crop.py, plant.py in Blender) get the same treatment in plant_faults_test.sh.
import copy, json, math, os, sys, unittest
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import plant_checks as pc
SPEC = json.load(open(os.path.join(HERE, 'species.json')))
SP = {p['id']: p for p in SPEC['plants']}

# ------------------------------------------------------------------ fixtures
def quad_strip(pts, side):
  # flat-shaded strip as glTF delivers it: every quad has its own 4 verts
  V, F = [], []
  for a, b in zip(pts[:-1], pts[1:]):
    k = len(V); V += [a - side, a + side, b + side, b - side]; F.append((k, k + 1, k + 2, k + 3))
  return V, F

def tube(p0, p1, r, K=8, seg=0.14):
  n = max(1, int(np.linalg.norm(p1 - p0) / seg)); t = (p1 - p0) / np.linalg.norm(p1 - p0)
  x = np.cross(t, [0, 0, 1.0]); x = x / np.linalg.norm(x) if np.linalg.norm(x) > 1e-6 else np.array([1.0, 0, 0]); y = np.cross(t, x)
  rings = [[p0 + (p1 - p0) * i / n + r * (math.cos(2 * math.pi * q / K) * x + math.sin(2 * math.pi * q / K) * y) for q in range(K)] for i in range(n + 1)]
  V, F = [], []
  for ra, rb in zip(rings[:-1], rings[1:]):
    for q in range(K):
      k = len(V); V += [ra[q], ra[(q + 1) % K], rb[(q + 1) % K], rb[q]]; F.append((k, k + 1, k + 2, k + 3))
  return V, F

class Tree:
  # an apple-shaped grown tree: trunk to the crown base, scaffold limbs, leaf cards on the limb tips (as grow.py makes)
  def __init__(s, H=5.0, trunk_d=0.26, cb=1.4, rx=2.6, seed=0):
    rng = np.random.default_rng(seed); s.H = H; bark_V, bark_F = tube(np.zeros(3), np.array([0, 0, cb + 0.6]), trunk_d / 2)
    tips = []
    for k in range(7):
      a = 2 * math.pi * k / 7 + rng.uniform(-0.2, 0.2); end = np.array([math.cos(a) * rx * 0.75, math.sin(a) * rx * 0.75, cb + rng.uniform(1.4, 2.9)])
      v, f = tube(np.array([0, 0, cb + 0.5]), end, 0.05, K=6); off = len(bark_V); bark_V += v; bark_F += [tuple(i + off for i in q) for q in f]
      for t in np.linspace(0.35, 1, 12): tips.append(np.array([0, 0, cb + 0.5]) + (end - np.array([0, 0, cb + 0.5])) * t)
    leaf_V, leaf_F = [], []
    for p in tips:
      for _ in range(14):
        c = p + rng.normal(0, 0.22, 3); c[2] = min(c[2], H - 0.05); c[2] = max(c[2], cb)
        nrm = rng.normal(0, 1, 3); nrm /= np.linalg.norm(nrm); ax = np.cross(nrm, [1, 0, 0]); ax /= np.linalg.norm(ax); sd = np.cross(nrm, ax) * 0.15
        k = len(leaf_V); leaf_V += [c - sd, c + sd, c + sd + ax * 0.3, c - sd + ax * 0.3]; leaf_F.append((k, k + 1, k + 2, k + 3))
    s.V = np.array(bark_V + leaf_V); s.nb = len(bark_V)
    s.F = bark_F + [tuple(i + s.nb for i in q) for q in leaf_F]
    s.wood = np.arange(len(s.V)) < s.nb
  @property
  def B(s): return s.V[:s.nb]
  @property
  def LC(s): return np.array([s.V[list(f)].mean(0) for f in s.F[len(s.F) - (len(s.V) - s.nb) // 4:]])
  def sway(s):
    T = pc.trunk_of(s.B, s.H); crownR = float(np.percentile(np.linalg.norm(s.V[:, :2] - [T['x'], T['y']], axis=1), 95))
    part = pc.parts(s.V, s.F); return pc.sway_values(s.V, s.H, T['x'], T['y'], crownR, 'tree', part, s.wood), part

def stand(C, seed=3, W=1.6, L=1.6):
  # a crop patch as crop.py sows it: rows at row_m, plants_m2 density, crossed cards of 3 segments per tiller
  rng = np.random.default_rng(seed); V, F = [], []
  rows = np.arange(-L / 2 + C['row_m'] / 2, L / 2, C['row_m']); per_row = max(1, int(round(C['plants_m2'] * C['row_m'] * W)))
  for y in rows:
    for x in np.linspace(-W / 2, W / 2, per_row) + rng.normal(0, C['row_m'] * 0.12, per_row):
      p = np.array([x, y + rng.normal(0, C['row_m'] * 0.1), 0.0])
      for _ in range(int(rng.integers(C['tillers'][0], C['tillers'][1] + 1))):
        h = C['height_m'] * rng.uniform(0.85, 1.08); w = h * 0.22; yaw = rng.uniform(0, math.pi); b0 = p + [rng.normal(0, 0.015), rng.normal(0, 0.015), 0]
        for yy in (yaw, yaw + math.pi / 2):
          sd = np.array([math.cos(yy), math.sin(yy), 0]) * w / 2; pts = [b0 + [0, 0, h * k / 3] for k in range(4)]
          v, f = quad_strip(pts, sd); off = len(V); V += v; F += [tuple(i + off for i in q) for q in f]
  V = np.array(V); return V, F, pc.parts(V, F)

def crop_sway(V, part):
  H = float(V[:, 2].max()); return pc.sway_values(V, H, 0, 0, 1.0, 'crop', part), H

APPLE = SP['wild_apple_tree']; WHEAT = SP['emmer_wheat']

# ------------------------------------------------------------------ tests
class Good(unittest.TestCase):
  # the pipeline's own good shapes pass every check
  def test_tree_passes_everything(s):
    t = Tree(); T = pc.trunk_of(t.B, t.H); S, part = t.sway(); crownR = float(np.percentile(np.linalg.norm(t.V[:, :2], axis=1), 95))
    iss = pc.trunk(T, 'tree', t.H, APPLE['grow']) + pc.lean(t.V, t.H, crownR, T) + pc.height(t.H, APPLE) + pc.crown(t.LC, t.H, APPLE['grow']) \
        + pc.leaves_on_wood(t.LC, t.B, APPLE['grow']['sprig_m'] + 0.1) + pc.sway(t.V, t.H, S, 'tree', part) + pc.stages(APPLE['stages'], 'tree')
    s.assertEqual(iss, [])
  def test_crop_passes_everything(s):
    V, F, part = stand(WHEAT['crop']); S, H = crop_sway(V, part)
    s.assertEqual(pc.crop_stand(V, part, WHEAT['crop']) + pc.sway(V, H, S, 'crop', part) + pc.height(H, WHEAT), [])
  def test_every_crop_in_species_sows_right(s):
    for p in SPEC['plants']:
      if p.get('crop'):
        V, F, part = stand(p['crop']); s.assertEqual(pc.crop_stand(V, part, p['crop']), [], p['id'])
  def test_every_species_has_sane_stages(s):
    for p in SPEC['plants']: s.assertEqual(pc.stages(p.get('stages'), p['kind']), [], p['id'])
  def test_fruit_hanging_in_leaves(s):
    P = np.array([[1.5, 0, 1.8], [0, 1.5, 2.4], [-1, 1, 3.0]] * 30); s.assertEqual(pc.fruit(dict(APPLE['fruit'], count=90), P, [0.04] * 90, [0.5] * 90), [])
  def test_parts_weld_split_quads(s):
    # a 3-segment card split per face is ONE part once corners are welded
    v, f = quad_strip([np.array([0, 0, z]) for z in (0, .3, .6, .9)], np.array([.1, 0, 0])); part = pc.parts(np.array(v), f)
    s.assertEqual(len(np.unique(part)), 1)
  def test_budget_and_cutout(s):
    s.assertEqual(pc.budget({'a_LOD0': 12000, 'a_LOD1': 4000}, 16000, 'a_LOD0', 'a_LOD1'), [])
    a = np.zeros(1000); a[:330] = 1; s.assertEqual(pc.cutout(a), [])

class Faults(unittest.TestCase):
  def red(s, iss, needle):
    s.assertTrue(any(needle in x for x in iss), 'expected "%s" in %s' % (needle, iss))
  # -- leaves
  def test_opaque_leaf_cards(s): s.red(pc.cutout(np.ones(1000)), 'no cut-out')
  def test_bare_tree(s): s.red(pc.foliage(0, 'tree'), 'no foliage')
  def test_bare_crop(s): s.red(pc.foliage(0, 'crop'), 'no foliage')
  # -- trunk
  def test_tree_with_no_trunk(s):
    # FIX 12 Dec: a tree whose trunk section was not found passed silently (no fell/climb, no collider, no issue)
    t = Tree(); B = t.B[t.B[:, 2] > 0.2 * t.H]; s.red(pc.trunk(pc.trunk_of(B, t.H), 'tree', t.H, APPLE['grow']), 'has no trunk')
  def test_twig_trunk(s):
    t = Tree(trunk_d=0.04); s.red(pc.trunk(pc.trunk_of(t.B, t.H), 'tree', t.H, APPLE['grow']), 'trunk section not found')
  def test_floating_trunk(s):
    # 15 cm up (a bigger lift empties the 5-12% band and reads as no trunk at all, also red)
    t = Tree(); T = pc.trunk_of(t.B + [0, 0, 0.15], t.H); s.red(pc.trunk(T, 'tree', t.H, APPLE['grow']), 'trunk floats')
  def test_trunk_too_fat_for_species(s):
    t = Tree(trunk_d=0.8); s.red(pc.trunk(pc.trunk_of(t.B, t.H), 'tree', t.H, APPLE['grow']), 'species 0.26')
  def test_broomstick_tree(s):
    t = Tree(H=16, trunk_d=0.1); s.red(pc.trunk(pc.trunk_of(t.B, t.H), 'tree', t.H, None), 'trunk proportions')
  def test_leaning_tree(s):
    t = Tree(); V = t.V.copy(); V[:, 0] += 1.2 * V[:, 2]; T = pc.trunk_of(V[:t.nb], t.H)
    crownR = float(np.percentile(np.linalg.norm(V[:, :2] - [T['x'], T['y']], axis=1), 95)); s.red(pc.lean(V, t.H, crownR, T), 'leans')
  # -- height and crown
  def test_tree_three_times_too_tall(s): s.red(pc.height(15.0, APPLE), 'species 5.00')
  def test_crop_half_height(s): s.red(pc.height(0.5, WHEAT), 'species 1.10')
  def test_leaves_down_the_trunk(s):
    t = Tree(); LC = t.LC.copy(); LC[:60, :2] *= 0.05; LC[:60, 2] = np.linspace(0.1, 0.6, 60); s.red(pc.crown(LC, t.H, APPLE['grow']), 'leaves down the trunk')
  def test_crown_three_times_too_wide(s):
    t = Tree(); LC = t.LC.copy(); LC[:, :2] *= 3; s.red(pc.crown(LC, t.H, APPLE['grow']), 'crown')
  def test_crown_drifted_off_the_wood(s):
    t = Tree(); s.red(pc.leaves_on_wood(t.LC + [0, 0, 1.5], t.B, 0.42), 'float off the branches')
  def test_tenth_of_cards_flung_out(s):
    t = Tree(); LC = t.LC.copy(); i = np.random.default_rng(2).choice(len(LC), len(LC) // 10, replace=False)
    out = LC[i, :2] / np.linalg.norm(LC[i, :2], axis=1)[:, None]; LC[i, :2] += 2.0 * out; s.red(pc.leaves_on_wood(LC, t.B, 0.42), 'float off the branches')
  def test_cards_dropped_at_the_origin(s):
    # near the trunk foot, so 'on the wood' can't see it; the crown check does
    t = Tree(); LC = t.LC.copy(); LC[:80] = [0.05, 0, 0.1]; s.red(pc.crown(LC, t.H, APPLE['grow']), 'leaves down the trunk')
  # -- fruit
  F = dict(APPLE['fruit'], count=60)
  def test_too_few_fruit(s): s.red(pc.fruit(s.F, np.array([[1, 0, 1.8]] * 20), [0.03] * 20, [1] * 20), 'only 20 of 60')
  def test_no_fruit_in_reach(s): s.red(pc.fruit(s.F, np.array([[1, 0, 3.5]] * 60), [0.03] * 60, [1] * 60), 'no fruit reachable')
  def test_fruit_floating_in_air(s):
    d = [0.03] * 60; d[:5] = [0.6] * 5; s.red(pc.fruit(s.F, np.array([[1, 0, 1.8]] * 60), d, [1] * 60), '5 fruit float away')
  def test_fruit_stuck_on_the_bark(s):
    # FIX 12 Dec: the old check measured to ANY surface, so fruit glued to the trunk (bark 3 cm away, leaves 0.5 m)
    # counted as attached
    d = [0.03] * 60; d[:4] = [0.5] * 4; db = [1.0] * 60; db[:4] = [0.031] * 4
    s.red(pc.fruit(s.F, np.array([[0.2, 0, 1.2]] * 60), d, db), '4 fruit float away')
  def test_fruit_sunk_in_wood(s):
    db = [1.0] * 60; db[:3] = [0.0] * 3; s.red(pc.fruit(s.F, np.array([[1, 0, 1.8]] * 60), [0.03] * 60, db), '3 fruit sunk in the wood')
  def test_fruit_at_the_origin(s):
    P = np.array([[1, 0, 1.8]] * 60); P[:10] = 0; s.red(pc.fruit(s.F, P, [0.03] * 60, [1] * 60), 'under the ground')
  # -- wind
  def test_no_wind(s): t = Tree(); s.red(pc.sway(t.V, t.H, None, 'tree', []), 'no wind attribute')
  def test_wind_wrong_length(s): t = Tree(); S, part = t.sway(); s.red(pc.sway(t.V, t.H, S[:-5], 'tree', part), 'broken')
  def test_wind_all_zero(s):
    t = Tree(); S, part = t.sway(); iss = pc.sway(t.V, t.H, np.zeros_like(S), 'tree', part)
    s.red(iss, 'height share'); s.red(iss, 'cannot move the crown')
  def test_wind_bends_trunk_foot(s):
    t = Tree(); S, part = t.sway(); S[:, 1] = 1.0; iss = pc.sway(t.V, t.H, S, 'tree', part); s.red(iss, 'bends the foot'); s.red(iss, 'like a stem')
  def test_crop_feet_slide_old_rule(s):
    # FIX 12 Dec: crops used the herb rule max(flex, height): every stalk foot at the patch edge got full flex
    V, F, part = stand(WHEAT['crop']); H = float(V[:, 2].max()); hs = np.clip(V[:, 2] / H, 0, 1)
    fl = np.maximum(np.clip(np.linalg.norm(V[:, :2], axis=1) / 0.8, 0, 1), hs); S = np.stack([hs, fl, np.zeros(len(V))], 1)
    s.red(pc.sway(V, H, S, 'crop', part), 'bends the foot')
  def test_wind_tears_split_mesh(s):
    # FIX 12 Dec: plant.py flooded the glTF-split mesh, so each quad had its own phase and every seam opened
    t = Tree(); T = pc.trunk_of(t.B, t.H); per_face = np.repeat(np.arange(len(t.F)), 4)
    S = pc.sway_values(t.V, t.H, T['x'], T['y'], 2.6, 'tree', per_face); s.red(pc.sway(t.V, t.H, S, 'tree', per_face), 'tears')
  def test_wind_lockstep(s):
    t = Tree(); S, part = t.sway(); S[:, 2] = 0.3; s.red(pc.sway(t.V, t.H, S, 'tree', part), 'same on every leaf cluster')
  # -- growth stages
  def st(s, **kw): x = copy.deepcopy(APPLE['stages']); return x
  def test_tree_shrinks(s): x = s.st(); x[3][2] = 0.2; s.red(pc.stages(x, 'tree'), 'shrinks')
  def test_stages_out_of_order(s): x = s.st(); x[2][1] = 20; s.red(pc.stages(x, 'tree'), 'does not come after')
  def test_never_full_size(s): x = s.st(); x[-1][2] = 0.8; s.red(pc.stages(x, 'tree'), 'not the full plant')
  def test_bigger_than_full(s): x = s.st(); x[-2][2] = 1.4; s.red(pc.stages(x, 'tree'), 'outside 0..1')
  def test_stage_names_repeat(s): x = s.st(); x[2][0] = x[1][0]; s.red(pc.stages(x, 'tree'), 'repeat')
  def test_two_stages(s): s.red(pc.stages([['seed', 0, 0], ['mature', 300, 1]], 'tree'), 'only 2')
  def test_no_stages(s): s.red(pc.stages(None, 'tree'), 'no growth stages')
  def test_negative_day(s): x = s.st(); x[0][1] = -5; s.red(pc.stages(x, 'tree'), 'before day 0')
  def test_oak_grows_up_in_a_week(s): x = copy.deepcopy(SP['pedunculate_oak']['stages']); x[3][1] = x[2][1] + 7; s.red(pc.stages(x, 'tree'), 'grows')
  def test_malformed_stages(s): s.red(pc.stages([['seed'], ['x', 1]], 'crop'), 'malformed')
  # -- crop stand
  def test_stalks_float(s): V, F, part = stand(WHEAT['crop']); V[:, 2] += 0.05; s.red(pc.crop_stand(V, part, WHEAT['crop']), 'float above the ground')
  def test_stalks_sunk(s): V, F, part = stand(WHEAT['crop']); V[:, 2] -= 0.2; s.red(pc.crop_stand(V, part, WHEAT['crop']), 'under the ground')
  def test_stunted_crop(s): V, F, part = stand(dict(WHEAT['crop'], height_m=0.3)); s.red(pc.crop_stand(V, part, WHEAT['crop']), 'stalks 0.')
  def test_some_stalks_stunted(s):
    V, F, part = stand(WHEAT['crop']); cut = part % 8 == 0; V[cut, 2] *= 0.2; s.red(pc.crop_stand(V, part, WHEAT['crop']), 'stunted')
  def test_sown_twice_too_thick(s): V, F, part = stand(dict(WHEAT['crop'], plants_m2=420)); s.red(pc.crop_stand(V, part, WHEAT['crop']), 'sown at')
  def test_sown_too_thin(s): V, F, part = stand(dict(WHEAT['crop'], plants_m2=50)); s.red(pc.crop_stand(V, part, WHEAT['crop']), 'sown at')
  def test_scattered_not_rows(s):
    V, F, part = stand(WHEAT['crop']); rng = np.random.default_rng(1); shift = rng.uniform(0, 1, part.max() + 1)[part] * WHEAT['crop']['row_m']
    V[:, 1] += shift; s.red(pc.crop_stand(V, part, WHEAT['crop']), 'not in rows')
  def test_empty_crop(s): s.red(pc.crop_stand(np.zeros((0, 3)), [], WHEAT['crop']), 'empty')
  # -- budget and LODs
  def test_over_budget(s): s.red(pc.budget({'a_LOD0': 40000}, 16000, 'a_LOD0'), 'over budget')
  def test_lod1_heavier(s): s.red(pc.budget({'a_LOD0': 9000, 'a_LOD1': 9500}, 16000, 'a_LOD0', 'a_LOD1'), 'not lighter')
  def test_no_lod1(s): s.red(pc.budget({'a_LOD0': 9000}, 16000, 'a_LOD0', 'a_LOD1'), 'no LOD1')

if __name__ == '__main__':
  r = unittest.main(exit=False, verbosity=1).result
  print('PLANT_CHECKS_TEST', 'PASS' if r.wasSuccessful() else 'FAIL', '%d run, %d failed' % (r.testsRun, len(r.failures) + len(r.errors)))
  sys.exit(0 if r.wasSuccessful() else 1)
