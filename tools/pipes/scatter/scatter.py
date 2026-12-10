# Ground cover pipeline, placement step: biome rules -> instance list (game + Blender) + a coverage gate.
#   python scatter.py BIOME ASSET_DIR PROPS.json OUT.json [size_m]
# PROPS.json = [{"id","x","y","r"}] (props already placed, footprint radius r in m; Blender x,y = game x,-z).
# Output instances use Blender ground axes (x, y); the game maps them to three.js as (x, -y) on its heightfield.
# Importable: generate(biome, sizes, props, size, height=None) is used by qa/camp.py so the check render
# shows exactly what the game gets.
import json, math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))

def variants(asset_dir, aid):
  """variant names + footprint (x,y extent) and height per variant, read from the glb accessors."""
  p = os.path.join(asset_dir, aid + '_bl.glb')
  if not os.path.exists(p): p = os.path.join(asset_dir, aid + '.glb')
  b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); out = []
  for nd in j['nodes']:
    nm = nd.get('name', '')
    if not nm.endswith('LOD0') or 'mesh' not in nd: continue
    lo, hi = np.full(3, 1e9), np.full(3, -1e9); tris = 0
    for pr in j['meshes'][nd['mesh']]['primitives']:
      acc = j['accessors'][pr['attributes']['POSITION']]
      lo = np.minimum(lo, acc['min']); hi = np.maximum(hi, acc['max'])
      tris += j['accessors'][pr['indices']]['count'] // 3 if 'indices' in pr else acc['count'] // 3
    ext = hi - lo   # glTF is y-up: x,z are the ground footprint, y the height
    out.append({'name': nm, 'w': float(max(ext[0], ext[2])), 'h': float(ext[1]), 'tris': int(tris)})
  return out

def _noise(seed, freq):
  rng = np.random.default_rng(seed); g = rng.random((64, 64))
  def f(x, y):
    v = 0; amp = 0.5; fr = freq; tot = 0
    for o in range(4):
      u = (x * fr) % 64; w = (y * fr) % 64; i = np.floor(u).astype(int); k = np.floor(w).astype(int); a = u - i; c = w - k
      a = a * a * (3 - 2 * a); c = c * c * (3 - 2 * c)
      s = g[i % 64, k % 64] * (1 - a) * (1 - c) + g[(i + 1) % 64, k % 64] * a * (1 - c) + g[i % 64, (k + 1) % 64] * (1 - a) * c + g[(i + 1) % 64, (k + 1) % 64] * a * c
      v = v + s * amp; tot += amp; amp *= 0.5; fr *= 2.03
    return v / tot
  return f

def generate(biome, vinfo, props, size, height=None, sp=None):
  rng = np.random.default_rng(biome['seed']); half = size / 2; inst = []
  tr = biome.get('trample', {'r': 0, 'edge': 1, 'keep': []})
  kinds = biome.get('_kinds', {})
  for li, L in enumerate(biome['layers']):
    vs = vinfo.get(L['a'])
    if not vs: continue
    n = rng.poisson(L['density'] * size * size)
    x = rng.uniform(-half, half, n); y = rng.uniform(-half, half, n)
    m = _noise(biome['seed'] + li * 7919, L['freq'])(x + 500, y + 500)
    keep = rng.random(n) < np.clip((m - L['thresh']) / max(1e-3, 1 - L['thresh']) * 2.2, 0, 1)
    r = np.hypot(x, y)
    if sp is None and kinds.get(L['a']) not in tr['keep'] and tr['r'] > 0:   # trampled ground round the hearth: thins out, not a hard ring
      keep &= rng.random(n) < np.clip((r - tr['r']) / tr['edge'], 0, 1) ** 1.5
    if sp is not None:   # follow the ground layers (splat.py): grass where the ground is grassy, nothing on mud/ash
      w = __import__('splat').sample(sp, size, x, y); base = np.clip(1 - w.sum(-1), 0, 1)
      ch = {'meadow': w[:, 0], 'dry': w[:, 1], 'mud': w[:, 2], 'ash': w[:, 3], 'soil': base}
      f = sum(ch[c] * wt for c, wt in L.get('on', {'meadow': 1, 'dry': 1, 'soil': 1}).items())
      keep &= rng.random(n) < np.clip(f, 0, 1) * (1 - w[:, 3]) * (1 - w[:, 2] * L.get('mud_kill', 0.9))
    if height is not None and L.get('slope'):
      e = 0.25; sl = np.degrees(np.arctan(np.hypot(height(x + e, y) - height(x - e, y), height(x, y + e) - height(x, y - e)) / (2 * e)))
      keep &= sl <= L['slope']
    x, y = x[keep], y[keep]; vi = rng.integers(0, len(vs), len(x)); sc = rng.uniform(*L['scale'], len(x))
    rad = np.array([vs[v]['w'] for v in vi]) * sc / 2
    ok = np.ones(len(x), bool)
    for p in props:
      ok &= np.hypot(x - p['x'], y - p['y']) > p['r'] + L['clear'] + rad * 0.5
    for xi, yi, v, s, rr in zip(x[ok], y[ok], vi[ok], sc[ok], rad[ok]):
      t = math.radians(L['tilt']); inst.append({'a': L['a'], 'v': vs[v]['name'], 'x': round(float(xi), 3), 'y': round(float(yi), 3),
        'rz': round(float(rng.uniform(0, 2 * math.pi)), 3), 'rx': round(float(rng.uniform(-t, t)), 3), 'ry': round(float(rng.uniform(-t, t)), 3),
        's': round(float(s), 3), 'r': round(float(rr), 3), 'tris': vs[v]['tris'], 'h': round(vs[v]['h'] * float(s), 2), 'k': round(float(rng.random()), 3)})
  return inst

def keep(biome, inst, cx=0.0, cy=0.0):
  """distance thinning the game applies every frame: small cover (grass, flowers, moss) is kept when k < keep(d);
  big things (shrubs, rocks, stumps) always stay. Returns the visible subset for a camera at (cx, cy)."""
  T = biome.get('thin'); kinds = biome.get('_kinds', {})
  if not T: return inst
  out = []
  for it in inst:
    if kinds.get(it['a']) in T['kinds'] or it.get('h', 9) < T.get('below_h', 0):
      d = math.hypot(it['x'] - cx, it['y'] - cy)
      f = 1.0 if d <= T['full'] else max(T['min'], 1 - (d - T['full']) / (T['far'] - T['full']) * (1 - T['min'])) if d <= T['far'] else 0.0
      if it['k'] >= f: continue
    out.append(it)
  return out

def gate(biome, inst, props, size, cell=0.5, sp=None):
  G = biome['gate']; n = int(size / cell); cov = np.zeros((n, n), bool); half = size / 2
  gx = (np.arange(n) + 0.5) * cell - half; X, Y = np.meshgrid(gx, gx, indexing='ij')
  ground_kinds = {'grass', 'moss', 'plant', 'flower', 'shrub'}; kinds = biome.get('_kinds', {})
  for it in inst:
    if kinds.get(it['a']) not in ground_kinds: continue
    i0 = int((it['x'] + half) / cell); j0 = int((it['y'] + half) / cell); k = int(it['r'] / cell) + 1
    sl = (slice(max(0, i0 - k), i0 + k + 1), slice(max(0, j0 - k), j0 + k + 1))
    cov[sl] |= np.hypot(X[sl] - it['x'], Y[sl] - it['y']) <= it['r']
  if sp is not None and biome.get('blades'):   # blade grass covers wherever its density is meaningful
    w = __import__('splat').sample(sp, size, X.ravel(), Y.ravel()).reshape(n, n, 4)
    cov |= np.clip((w[..., 0] + 0.6 * w[..., 1]) * (1 - w[..., 2]) * (1 - w[..., 3]), 0, 1) > 0.3
  free = np.ones_like(cov); R = np.hypot(X, Y)
  for p in props: free &= np.hypot(X - p['x'], Y - p['y']) > p['r'] + 0.3
  tr = biome.get('trample', {'r': 0})
  open_ = free & (R > tr['r'] + tr.get('edge', 0)); ring = free & (R <= tr['r'])
  cover = float(cov[open_].mean()) if open_.any() else 0; ring_cover = float(cov[ring].mean()) if ring.any() else 0
  # repetition: share of the single biggest asset, and same-variant neighbours closer than their size
  from collections import Counter
  cnt = Counter(it['a'] for it in inst); share = max(cnt.values()) / max(1, len(inst))
  over = sum(1 for it in inst for p in props if math.hypot(it['x'] - p['x'], it['y'] - p['y']) < p['r'])
  # what a player camera at the camp sees: LOD0 inside 8 m, LOD1 (30%) to 25 m, beyond that billboards/none
  vis = keep(biome, inst)
  tris = int(sum(it['tris'] * (1 if di < 8 else 0.3) for it in vis for di in [math.hypot(it['x'], it['y'])] if di < 40))
  issues = []
  if cover < G['cover_min']: issues.append('ground too bare (cover %.2f < %.2f)' % (cover, G['cover_min']))
  if cover > G['cover_max']: issues.append('ground carpeted, no soil showing (cover %.2f)' % cover)
  if ring_cover > G['bare_ring_cover_max']: issues.append('camp centre not trampled (%.2f)' % ring_cover)
  if share > G['max_share']: issues.append('one asset is %.0f%% of cover (repetitive)' % (share * 100))
  if len(inst) > G['max_instances']: issues.append('too many instances %d' % len(inst))
  if tris > G['max_tris_view']: issues.append('triangles drawn at the camp (thinned, LOD0<8 m, LOD1 beyond) %d over budget' % tris)
  if over > G['max_overlap_props']: issues.append('%d instances inside props' % over)
  return {'cover': round(cover, 3), 'ring_cover': round(ring_cover, 3), 'max_share': round(share, 3), 'instances': len(inst),
          'tris_view': tris, 'inside_props': over, 'per_asset': dict(cnt), 'issues': issues, 'verdict': 'PASS' if not issues else 'FIX'}

def load(biome_name, asset_dir):
  B = json.load(open(os.path.join(HERE, 'biomes.json')))[biome_name]
  A = json.load(open(os.path.join(HERE, 'assets.json')))['assets']; B['_kinds'] = {a['id']: a['kind'] for a in A}
  vinfo = {L['a']: variants(asset_dir, L['a']) for L in B['layers'] if os.path.exists(os.path.join(asset_dir, L['a'] + '_bl.glb')) or os.path.exists(os.path.join(asset_dir, L['a'] + '.glb'))}
  return B, vinfo

if __name__ == '__main__':
  BN, AD, PJ, OUT = sys.argv[1:5]; size = float(sys.argv[5]) if len(sys.argv) > 5 else 60
  B, vi = load(BN, AD); props = json.load(open(PJ)) if PJ != '-' else []
  import splat as SP; sp = SP.splat(B, props, size)
  inst = generate(B, vi, props, size, sp=sp); g = gate(B, inst, props, size, sp=sp)
  json.dump({'biome': BN, 'size': size, 'axes': 'blender x,y (game x, -z); snap to ground height', 'gate': g,
             'instances': [{k: v for k, v in it.items() if k not in ('r', 'tris', 'h')} for it in inst]}, open(OUT, 'w'), separators=(',', ':'))
  print(json.dumps(g, indent=1))
