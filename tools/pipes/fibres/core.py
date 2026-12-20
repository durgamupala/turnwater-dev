# Shared fibre core (owner 18 Dec: "crack fur ... even for hair" = one method for people's hair and animals' fur).
# Callers build the INPUTS (roots, growth directions, skin normals, lengths, root colours: humans/hair for scalps,
# fibres/fur.py for animal skins) and this module grows the strands, shapes them (gravity, stiffness, clumps, curl,
# frizz, taper), keeps them out of the skin, and turns them into Blender hair curves for photo shots. Game forms
# (cards/strips + alpha atlas, spring chains) build on the same Strands.
#   import sys; sys.path.insert(0, '<repo>/tools/pipes/fibres'); from core import grow, to_curves
import numpy as np

class Strands:
  def __init__(s, P, colour, tip, radius): s.P, s.colour, s.tip, s.radius = P, colour, tip, radius
  def __len__(s): return len(s.P)

def _unit(v):
  return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def _perp(d):   # two unit vectors perpendicular to each d (rows)
  a = np.where(np.abs(d[:, 2:3]) < 0.9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
  u = _unit(np.cross(d, a)); return u, np.cross(d, u)

def grow(roots, dirs, normals, lengths, colours, opts=None):
  o = {'seed': 1, 'K': 12, 'stiff': 0.7, 'gravity': 0.3, 'lift': 0.001, 'clumps': 0, 'clump_pull': 0.6, 'curl_r': 0.0,
       'curl_period': 0.02, 'curl_ramp': 0.15, 'frizz': 0.0, 'taper': 0.2, 'root_r': 4e-5, 'collide': None, 'tip_tone': 1.15,
       'clear': 0.0015}
  o.update(opts or {}); rng = np.random.default_rng(o['seed']); K = int(o['K'])
  R = np.asarray(roots, float); N = len(R); D = _unit(np.asarray(dirs, float)); Nn = _unit(np.asarray(normals, float))
  L = np.asarray(lengths, float); C = np.asarray(colours, float)
  g = np.array([0, 0, -1.0]); P = np.zeros((N, K, 3)); P[:, 0] = R + Nn * o['lift']; d = D.copy(); step = L / (K - 1)
  for k in range(1, K):   # spine: root direction held by stiffness, bends under gravity, pushed out of the skin
    t = k / (K - 1); w = o['stiff'] ** (k * 0.8)
    d = _unit(w * D + (1 - w) * d + o['gravity'] * t * g * (1 - w * 0.5)); p = P[:, k - 1] + d * step[:, None]
    if o['collide'] is not None:
      for i in range(N):
        q, n = o['collide'](p[i])
        if q is not None and (p[i] - q) @ n < o['clear']: p[i] = q + n * o['clear']; d[i] = _unit(d[i] + n * 0.5)
    P[:, k] = p
  if o['clumps'] and o['clumps'] < N:   # clumps: strands drawn toward their clump's mean strand, more toward the tip
    cen = rng.choice(N, int(o['clumps']), replace=False); cd = ((R[:, None, :] - R[cen][None]) ** 2).sum(-1); lab = cd.argmin(1)
    for c in range(len(cen)):
      m = lab == c
      if m.sum() < 2: continue
      mean = P[m].mean(0); t = (np.arange(K) / (K - 1)) ** 1.5 * o['clump_pull'] * rng.uniform(0.7, 1.0, (m.sum(), 1))
      P[m] = P[m] + t[..., None] * (mean[None] - P[m])
  if o['curl_r'] > 0:   # curl: helix about the spine, opening from curl_ramp of the length
    tng = _unit(np.gradient(P, axis=1)); u, v = _perp(tng.reshape(-1, 3)); u = u.reshape(N, K, 3); v = v.reshape(N, K, 3)
    s = np.cumsum(np.r_[np.zeros((1, N)), np.linalg.norm(np.diff(P, axis=1), axis=2).T], 0).T
    ph = rng.uniform(0, 2 * np.pi, (N, 1)); per = o['curl_period'] * rng.uniform(0.8, 1.25, (N, 1))
    ramp = np.clip((s / np.maximum(L[:, None], 1e-6) - o['curl_ramp']) / 0.2, 0, 1)
    r = o['curl_r'] * rng.uniform(0.7, 1.3, (N, 1)) * ramp; a = 2 * np.pi * s / per + ph
    P = P + (r * np.cos(a))[..., None] * u + (r * np.sin(a))[..., None] * v
  if o['frizz'] > 0:
    t = (np.arange(K) / (K - 1))[None, :, None]; P = P + rng.normal(0, o['frizz'], P.shape) * t
    P[:, 0] = R + Nn * o['lift']
  rad = o['root_r'] * (1 - (1 - o['taper']) * (np.arange(K) / (K - 1)))[None].repeat(N, 0)
  return Strands(P, C, np.clip(C * o['tip_tone'], 0, 1), rad)

def hair_material(name='fibre_hair', melanin=0.93, redness=0.3, rough=0.32, use_colour=False, grey=0.0):
  """Principled Hair. Default: melanin (physically based; the colour attribute route rendered grey-white strands in
  Blender 5 tests). use_colour=True reads the strands' 'colour' attribute (direct colouring) instead."""
  import bpy
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
  out = nt.nodes.new('ShaderNodeOutputMaterial'); h = nt.nodes.new('ShaderNodeBsdfHairPrincipled')
  if use_colour:
    h.parametrization = 'COLOR'; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'colour'
    nt.links.new(at.outputs['Color'], h.inputs['Color'])
  else:
    h.parametrization = 'MELANIN'; h.inputs['Melanin'].default_value = melanin; h.inputs['Melanin Redness'].default_value = redness
    h.inputs['Random Color'].default_value = 0.08
    if grey > 0:   # greying / grey / white hair = a MIX of unpigmented (white) and pigmented strands, not one low melanin
      # (melanin 0.2 alone renders blond). Per strand: Hair Info Random < grey -> melanin 0.02, else the base melanin.
      hi = nt.nodes.new('ShaderNodeHairInfo'); lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = grey
      mx = nt.nodes.new('ShaderNodeMapRange'); mx.inputs['To Min'].default_value = melanin; mx.inputs['To Max'].default_value = 0.02
      nt.links.new(hi.outputs['Random'], lt.inputs[0]); nt.links.new(lt.outputs[0], mx.inputs['Value']); nt.links.new(mx.outputs['Result'], h.inputs['Melanin'])
      h.inputs['Melanin Redness'].default_value = min(redness, 0.1)
  h.inputs['Roughness'].default_value = rough; h.inputs['Random Roughness'].default_value = 0.15
  nt.links.new(h.outputs[0], out.inputs['Surface']); return m

def to_curves(st, name='fibres', material=None, parent=None):
  import bpy
  N, K = st.P.shape[:2]; hc = bpy.data.hair_curves.new(name); hc.add_curves([K] * N)
  hc.position_data.foreach_set('vector', st.P.reshape(-1).astype(np.float32))
  ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', st.radius.reshape(-1).astype(np.float32))
  t = (np.arange(K) / (K - 1))[None, :, None]; col = st.colour[:, None] * (1 - t) + st.tip[:, None] * t
  ca = hc.attributes.new('colour', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.c_[col.reshape(-1, 3), np.ones(N * K)].reshape(-1).astype(np.float32))
  ob = bpy.data.objects.new(name, hc); bpy.context.scene.collection.objects.link(ob)
  hc.materials.append(material or hair_material(name + '_mat'))
  if parent is not None: ob.parent = parent
  return ob

def ringlets(roots, dirs, normals, lengths, colours, opts=None):
  """Coily / curly hair as RINGLETS (20 Dec): real type-3/4 hair forms clumps whose strands wind round one shared helix,
  so the curl reads as defined spirals, not fuzz. Per-strand random curl phases (grow with curl_r) average out to frizz.
  roots/dirs/normals/lengths/colours are per RINGLET; each ringlet holds `per` strands spread in a disc about its
  helical centreline, each with a fine kink, plus a few loose strays for the halo seen round real curly heads.
  Returns Strands (N = ringlets * per) and the centrelines (for game cards / spring chains)."""
  o = {'seed': 1, 'K': 64, 'stiff': 0.6, 'gravity': 0.35, 'lift': 0.001, 'per': 36, 'coil_r': 0.005, 'coil_period': 0.014,
       'coil_ramp': 0.12, 'spread': 0.0016, 'spread_tip': 0.6, 'kink_r': 0.0005, 'kink_period': 0.0035, 'stray': 0.03,
       'stray_frizz': 0.004, 'root_r': 5e-5, 'taper': 0.35, 'tip_tone': 1.15, 'collide': None, 'clear': 0.0015, 'braid': 0}
  o.update(opts or {}); rng = np.random.default_rng(o['seed']); K = int(o['K']); S = int(o['per'])
  R = np.asarray(roots, float); M = len(R); D = _unit(np.asarray(dirs, float)); Nn = _unit(np.asarray(normals, float))
  L = np.asarray(lengths, float); C = np.asarray(colours, float); g = np.array([0, 0, -1.0])
  P = np.zeros((M, K, 3)); P[:, 0] = R + Nn * o['lift']; d = D.copy(); step = L / (K - 1)
  for k in range(1, K):   # centreline spine: held by stiffness, bends under gravity, pushed off the collider
    t = k / (K - 1); w = o['stiff'] ** (k * 12.0 / K)
    d = _unit(w * D + (1 - w) * d + o['gravity'] * t * g * (1 - w * 0.5)); p = P[:, k - 1] + d * step[:, None]
    if o['collide'] is not None:
      for i in range(M):
        q, n = o['collide'](p[i])
        if q is not None and (p[i] - q) @ n < o['clear']: p[i] = q + n * o['clear']; d[i] = _unit(d[i] + n * 0.5)
    P[:, k] = p
  tng = _unit(np.gradient(P, axis=1)); u, v = _perp(tng.reshape(-1, 3)); u = u.reshape(M, K, 3); v = v.reshape(M, K, 3)
  s = np.cumsum(np.c_[np.zeros(M), np.linalg.norm(np.diff(P, axis=1), axis=2)], 1); sn = s / np.maximum(L[:, None], 1e-6)
  ramp = np.clip((sn - o['coil_ramp']) / (0.03 if o.get('braid') else 0.25), 0, 1)   # a braid is plaited right from the root
  per = o['coil_period'] * rng.uniform(0.75, 1.3, (M, 1)); cr = o['coil_r'] * rng.uniform(0.7, 1.35, (M, 1))
  hand = rng.choice([-1.0, 1.0], (M, 1)); a = hand * 2 * np.pi * s / per + rng.uniform(0, 2 * np.pi, (M, 1))
  Hc = P + ((cr * ramp) * np.cos(a))[..., None] * u + ((cr * ramp) * np.sin(a))[..., None] * v   # ringlet helix
  # strands: disc offset about the helix (fixed in the ringlet's rotating frame so strands twist WITH the coil),
  # widening a little toward the tip, plus a fine per-strand kink
  N = M * S; lab = np.repeat(np.arange(M), S); rr = np.sqrt(rng.random(N)) * o['spread']; th = rng.uniform(0, 2 * np.pi, N)
  sp = (1 + o['spread_tip'] * sn[lab])   # (N,K)
  if o['braid']:   # braids / plaits / twists: strands split into n plies, each ply its own helix (phase 2*pi*g/n) about the
    # shared centreline, tight inside the ply -> a 3-ply rope that reads as a braid at game distance
    nb = int(o['braid']); g = rng.integers(0, nb, N); aa = a[lab] + 2 * np.pi * g[:, None] / nb; rb = (cr[lab] * ramp[lab])
    Hs = P[lab] + (rb * np.cos(aa))[..., None] * u[lab] + (rb * np.sin(aa))[..., None] * v[lab]
    Hc_lab = Hs
  else: Hc_lab = Hc[lab]
  ca, sa = np.cos(a[lab]), np.sin(a[lab])   # rotate the offset with the coil phase
  ox = rr[:, None] * sp * (np.cos(th)[:, None] * ca - np.sin(th)[:, None] * sa); oy = rr[:, None] * sp * (np.cos(th)[:, None] * sa + np.sin(th)[:, None] * ca)
  X = Hc_lab + ox[..., None] * u[lab] + oy[..., None] * v[lab]
  kp = o['kink_period'] * rng.uniform(0.7, 1.4, (N, 1)); kr = o['kink_r'] * rng.uniform(0.5, 1.5, (N, 1)); ka = 2 * np.pi * s[lab] / kp + rng.uniform(0, 6.3, (N, 1))
  X = X + (kr * np.cos(ka))[..., None] * u[lab] + (kr * np.sin(ka))[..., None] * v[lab]
  st = rng.random(N) < o['stray']   # strays: escape the ringlet toward the tip and frizz (the halo)
  if st.any():
    t3 = (sn[lab[st]] ** 1.5)[..., None]; X[st] = X[st] + rng.normal(0, o['stray_frizz'], X[st].shape) * t3 + rng.normal(0, o['stray_frizz'] * 1.5, (st.sum(), 1, 3)) * t3
  X[:, 0] = R[lab] + Nn[lab] * o['lift'] + (X[:, 0] - Hc_lab[:, 0])   # roots stay on the surface
  rad = o['root_r'] * (1 - (1 - o['taper']) * (np.arange(K) / (K - 1)))[None].repeat(N, 0)
  col = np.clip(C[lab] * rng.uniform(0.85, 1.15, (N, 1)), 0, 1)
  return Strands(X, col, np.clip(col * o['tip_tone'], 0, 1), rad), Hc
