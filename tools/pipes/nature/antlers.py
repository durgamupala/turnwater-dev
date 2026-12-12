# Antlers grown from anatomy instead of image-to-3D (owner gap sheet 12 Dec: red deer antlers "chunky").
# Image-to-3D fills the air between tines (palmate webbing, thick smooth beams), the same way it fills lattice gaps in
# inventions. Here the generated antlers are cut off (thin, high parts of the head, connected pieces rising well
# above the skull: ears stay) and new ones are grown on the same pedicles at the same height: a round beam sweeping
# up, back and out, brow / bez / trez tines forward and a crown of separate tines (red deer, Cervus elaphus), beam
# 5.5 -> 3 cm, tines tapering to 1 cm, ridged and pearled, brown with pale polished tips. Own material + texture.
# STATUS 12 Dec: OFF (no species sets body.antlers). First CPU try on the p39 deer: the thin-part cut found only part of
# the webbed antlers (webbing is thicker than 9 cm), the join scrambled the body UVs and the new antlers rendered black.
# Next: generate antlered species WITHOUT antlers (stag just after casting them, bare pedicles), then grow() on the
# two highest skull points; that needs a pod regen.
# species.json body.antlers: {"tines": [[t, len_frac, fwd, up, out], ...], "crown": n, "beam_d_m": [base, top],
# "sweep": [out, back, up]} (defaults = red deer).
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DEF = {'tines': [[0.06, 0.30, 1.0, 0.35, 0.10], [0.13, 0.24, 1.0, 0.45, 0.05], [0.42, 0.24, 0.85, 0.6, 0.15]],
       'crown': 4, 'crown_len': 0.16, 'beam_d_m': [0.055, 0.03], 'tine_d_m': 0.028, 'sweep': [0.42, 0.42, 0.80], 'height_keep': 0.95}

def _find(body, yN, H, notes):
  """Antler vertices: head end, thin (ray thickness < 9 cm), in connected pieces whose top is > 25 cm above their base."""
  me = body.data; P = np.array([v.co[:] for v in me.vertices]); Nn = np.array([v.normal[:] for v in me.vertices])
  head = P[:, 1] < yN + 0.02 * H
  if head.sum() < 50: return None
  zs = P[head, 2]; z_lo = float(np.percentile(zs, 50))   # antlers rise above the middle of the head's own heights
  cand = np.where(head & (P[:, 2] > z_lo))[0]
  bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
  thin = np.zeros(len(P), bool)
  for i in cand:
    p = Vector(P[i]); n = Vector(Nn[i]); h = bvh.ray_cast(p - n * 1e-4, -n, 0.5)
    thin[i] = h[0] is None or (h[0] - p).length < 0.09
  # connected thin pieces
  ed = np.array([e.vertices[:] for e in me.edges]); m = thin[ed[:, 0]] & thin[ed[:, 1]]; ed = ed[m]
  par = np.arange(len(P))
  def f(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
  for a, b in ed:
    ra, rb = f(a), f(b)
    if ra != rb: par[ra] = rb
  roots = np.array([f(i) for i in range(len(P))]); comps = {}
  for i in np.where(thin)[0]: comps.setdefault(roots[i], []).append(i)
  ant = []
  for k, ids in comps.items():
    q = P[ids]
    if len(ids) > 200 and np.ptp(q[:, 2]) > 0.25: ant.append(np.array(ids))
  notes['antler_pieces'] = [int(len(a)) for a in ant]
  return (P, ant) if ant else None

def _frames(pts):
  T = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
  n0 = T[0].orthogonal().normalized(); N = [n0]
  for i in range(1, len(pts)):
    b = T[i - 1].cross(T[i])
    if b.length < 1e-8: N.append(N[-1].copy()); continue
    ang = math.acos(max(-1, min(1, T[i - 1].dot(T[i])))); q = b.normalized(); N.append(N[-1].copy()); N[-1].rotate(__import__('mathutils').Quaternion(q, ang))
  return T, N

def _tube(bm, uvl, pts, rad, v0, v1, ring=10):
  T, N = _frames(pts); rows = []
  for i, p in enumerate(pts):
    B = T[i].cross(N[i]); row = []
    for j in range(ring):
      a = 2 * math.pi * j / ring; row.append(bm.verts.new(p + rad[i] * (math.cos(a) * N[i] + math.sin(a) * B)))
    rows.append(row)
  tip = bm.verts.new(pts[-1] + T[-1] * rad[-1])
  for i in range(len(rows) - 1):
    for j in range(ring):
      f = bm.faces.new((rows[i][j], rows[i][(j + 1) % ring], rows[i + 1][(j + 1) % ring], rows[i + 1][j]))
      for k, l in enumerate(f.loops):
        jj = j + (1 if k in (1, 2) else 0); ii = i + (1 if k in (2, 3) else 0)
        l[uvl].uv = (jj / ring, v0 + (v1 - v0) * ii / (len(pts) - 1))
  for j in range(ring):
    f = bm.faces.new((rows[-1][j], rows[-1][(j + 1) % ring], tip))
    for k, l in enumerate(f.loops): l[uvl].uv = ((j + (1 if k == 1 else 0.5 if k == 2 else 0)) / ring, v1)
  return rows[0]

def _texture(name, n=512, seed=3):
  rng = np.random.default_rng(seed); u = np.linspace(0, 1, n)[None, :]; v = np.linspace(0, 1, n)[:, None]
  ridges = 0.5 + 0.5 * np.sin(2 * math.pi * (u * 9 + 0.15 * np.sin(v * 23)))           # lengthwise grooves
  pearl = rng.random((n, n)); pearl = (pearl > 0.985).astype(np.float32)
  try:
    from scipy.ndimage import gaussian_filter; pearl = gaussian_filter(pearl, 2.0) * 12; ridges = gaussian_filter(ridges, 1.0)
  except Exception: pass
  base = np.array([0.20, 0.14, 0.09]); dark = np.array([0.10, 0.07, 0.045]); tip = np.array([0.62, 0.56, 0.46])   # linear albedo
  wt = np.clip((v - 0.80) / 0.2, 0, 1) ** 1.5                                                                  # polished pale tips
  col = base[None, None] * (0.75 + 0.5 * ridges[..., None]) * (1 - 0.35 * np.clip(pearl[..., None], 0, 1)) + (dark - base)[None, None] * 0.3 * (1 - v[..., None])
  col = col * (1 - wt[..., None]) + tip[None, None] * wt[..., None]
  img = bpy.data.images.new(name, n, n); px = np.ones((n, n, 4), np.float32); px[..., :3] = np.clip(col, 0, 1)
  img.pixels[:] = px.ravel(); img.pack(); return img, ridges - 0.6 * np.clip(pearl, 0, 1)

def _material(name):
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  img, hgt = _texture(name + '_d'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
  # normal map from the ridge / pearl height
  gy, gx = np.gradient(hgt.astype(np.float32)); nn = np.stack([-gx * 3, -gy * 3, np.ones_like(gx)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
  ni = bpy.data.images.new(name + '_n', hgt.shape[1], hgt.shape[0]); q = np.ones(hgt.shape + (4,), np.float32); q[..., :3] = nn * 0.5 + 0.5
  ni.pixels[:] = q.ravel(); ni.colorspace_settings.name = 'Non-Color'; ni.pack()
  tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = ni; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
  bs.inputs['Roughness'].default_value = 0.6; bs.inputs['Specular IOR Level'].default_value = 0.35   # dry bone-like keratin-free antler, a little polished
  return m

def cut(body, yN, H, notes):
  """Remove the generated antlers (before weighting). Returns {side: (base point, height span)}."""
  fnd = _find(body, yN, H, notes)
  if not fnd: notes['antlers'] = 'none found'; return None
  P, ant = fnd; ids = np.concatenate(ant); xc = float(np.median(P[P[:, 1] < yN][:, 0]))
  side = {}
  for sgn in (-1.0, 1.0):   # the two antlers often touch at the crown: split by side of the head, not by piece
    q = P[ids[(P[ids, 0] - xc) * sgn > 0]]
    if len(q) < 100: continue
    lo = q[np.argsort(q[:, 2])[:max(5, len(q) // 50)]].mean(0); side[sgn] = (lo, float(q[:, 2].max() - lo[2]))
  if len(side) == 2:   # a pair is symmetric: both grow to the taller one's height (the cut often catches one antler only in part)
    sp_ = max(v[1] for v in side.values()); side = {k: (v[0], sp_) for k, v in side.items()}
  bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
  nb0 = sum(1 for e in bm.edges if e.is_boundary)
  bmesh.ops.delete(bm, geom=[bm.verts[int(i)] for i in set(ids.tolist())], context='VERTS')
  # close the cut (open holes let the voxel proxy's inside/outside fill leak: heat weights went 24% to the wrong side)
  bnd = [e for e in bm.edges if e.is_boundary]; bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
  notes['antler_holes'] = {'boundary_edges_before': nb0, 'after_cut': len(bnd), 'after_fill': sum(1 for e in bm.edges if e.is_boundary)}
  bm.to_mesh(body.data); bm.free(); body.data.update()
  notes['antlers'] = {'cut_verts': int(len(set(ids.tolist()))), 'sides': len(side), 'span_m': [round(v[1], 3) for v in side.values()]}
  return side

def grow(side, cfg, name, notes):
  """New antlers as their own mesh object (world coordinates of the rest pose); caller parents it to the head bone."""
  c = dict(DEF); c.update(cfg or {})
  me = bpy.data.meshes.new(name); bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
  for sgn, (lo, span) in side.items():
    L = c['height_keep'] * span / c['sweep'][2] / 1.05
    so, sb, su = c['sweep']; d0 = Vector((sgn * so, sb, su)).normalized()
    curve = lambda t: Vector(lo) + L * (t * d0 + t * t * Vector((sgn * 0.12, 0.10, -0.08)) + (t ** 3) * Vector((0, -0.28, 0.06)))   # up, back, then the top swings forward
    n = 22; pts = [curve(i / (n - 1)) for i in range(n)]
    rad = [0.5 * (c['beam_d_m'][0] + (c['beam_d_m'][1] - c['beam_d_m'][0]) * i / (n - 1)) * (1.0 if i < n - 2 else 0.6) for i in range(n)]
    _tube(bm, uvl, pts, rad, 0.0, 0.85)
    T, _ = _frames(pts)
    for (t, lf, fw, up, out) in c['tines']:
      i = int(round(t * (n - 1))); base = pts[i]; dr = Vector((sgn * out, -fw, up)).normalized(); ln = lf * L; m_ = 9
      tp = [base + dr * ln * (k / (m_ - 1)) + Vector((0, 0, 0.12 * ln * (k / (m_ - 1)) ** 2)) for k in range(m_)]
      tr = [0.5 * c['tine_d_m'] * (1 - 0.7 * k / (m_ - 1)) for k in range(m_)]; _tube(bm, uvl, tp, tr, 0.55, 1.0, 8)
    for k in range(int(c['crown'])):   # crown: separate tines splaying from the top of the beam (a cup, not a palm)
      a = 2 * math.pi * k / c['crown'] + 0.4; dr = (T[-1] * 0.6 + Vector((sgn * 0.5 * math.cos(a), -0.6 * math.sin(a) - 0.2, 0.5))).normalized()
      base = pts[-4]; ln = c['crown_len'] * L * (1 - 0.15 * k); m_ = 8
      tp = [base + dr * ln * (q / (m_ - 1)) for q in range(m_)]; tr = [0.5 * c['tine_d_m'] * 0.9 * (1 - 0.72 * q / (m_ - 1)) for q in range(m_)]; _tube(bm, uvl, tp, tr, 0.6, 1.0, 8)
  for f in bm.faces: f.smooth = True
  bm.to_mesh(me); bm.free(); me.materials.append(_material(name))
  ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
  notes['antlers']['tris'] = sum(len(p.vertices) - 2 for p in me.polygons); return ob
