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

def hair_material(name='fibre_hair', melanin=0.93, redness=0.3, rough=0.32, use_colour=False):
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
