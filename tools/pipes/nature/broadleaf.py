# Temperate broadleaf tree generator (oak, birch, alder) for the game's scatter woods: CPU, Blender as a module.
#   python3 broadleaf.py -- SPEC.json ID ATLAS.png TEX_DIR OUT.glb SEED[,SEED,...]
# Form: recursive growth (Weber & Penn 1995 style: trunk -> limbs -> branches -> twigs, phyllotaxis, curvature
# noise, tropism/droop per order) inside a lumpy crown envelope (a growing tip that leaves the envelope stops, so the
# silhouette is the species' crown shape with bays and lobes instead of a lollipop). Radii from the pipe model
# (r^a = sum of children's r^a + leaf load along the branch), scaled to the species' trunk diameter at breast height,
# so limbs thin where they fork, as real wood does. Trunk foot flares into root buttresses and sinks 25 cm into the ground.
# Bark: Poly Haven scan, UVs isotropic in metres (thin branches get the scan scaled down, never stretched).
# Leaves: spray cards from broadleaf_leaves.py on the last two orders, facing out/up (oak, alder) or hanging (birch);
# vertex colour = per-twig tint (hue/value scatter, so the crown is not one flat green) x crown-depth shade (cards
# deep inside and low in the crown get less sky); per-loop normals = face normal bent 40% toward crown-outward, always
# on the face's own side (LESSONS: normals against the face render black).
# Output: ID_v<N>_LOD0 / ID_v<N>_LOD1 nodes side by side (40 m apart), +Y up after glTF export, trunk base at 0.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
A = sys.argv[sys.argv.index('--') + 1:]; SPEC, ID, ATLAS, TEX, OUT = A[:5]; SEEDS = [int(s) for s in A[5].split(',')] if len(A) > 5 else [1, 2, 3]
SP = json.load(open(SPEC))[ID]; T = SP['tree']
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
UP = Vector((0, 0, 1))

class Br:
  def __init__(s, pts, lvl, parent=None, at=0):
    s.pts = pts; s.lvl = lvl; s.parent = parent; s.at = at; s.kids = []; s.r = None; s.tint = None

def build(seed):
  rng = np.random.default_rng(seed); U = lambda a: float(rng.uniform(a[0], a[1])) if isinstance(a, (list, tuple)) else float(a)
  H = U(SP['height_m']); LV = T['levels']
  # ---- crown envelope: ellipsoid with lobes (one bulge per scaffold limb direction) and bays
  cz = T['crown_center_frac'] * H; rz = T['crown_rz_frac'] * H; rx = U(T['crown_w_frac']) * H / 2
  lob = [(Vector(rng.normal(0, 1, 3)).normalized(), U([-1, 1]) * T['lumps']) for _ in range(int(T.get('n_lumps', 9)))]
  sq = T.get('ry_scale', 1.0)
  def env(q, slack=1.0):
    v = Vector(((q.x) / rx, (q.y) / (rx * sq), (q.z - cz) / rz)); d = v.length
    if d < 1e-6: return 0.0
    u = v / d; R = 1 + sum(a * max(0.0, u.dot(w)) ** 3 for w, a in lob)
    if q.z < cz: R *= 1 + T.get('bottom_flat', 0.0) * (cz - q.z) / rz   # flatter underside
    return d / (R * slack)
  brs = []
  def grow(p0, d0, length, lvl, parent=None, at=0):
    P = LV[lvl]; n = max(2, int(math.ceil(length / P['seg']))); st = length / n; pts = [p0.copy()]; d = d0.normalized()
    for i in range(n):
      t = (i + 1) / n
      d = d + Vector(rng.normal(0, P['wobble'], 3))
      if rng.random() < P.get('kink', 0): d = d + Vector(rng.normal(0, 0.45, 3))   # oak elbows
      d.z += P.get('trop', 0) + P.get('droop', 0) * t
      if P.get('light'):   # shoots turn toward the open sky at the crown's edge (away from the crown axis)
        ho = Vector((pts[-1].x, pts[-1].y, 0)); d += ho.normalized() * P['light'] if ho.length > 0.3 else Vector()
      d.normalize()
      q = pts[-1] + d * st
      if lvl > 0 and i > 0 and env(q, P.get('slack', 1.0)) > 1: break
      if q.z < 0.4 and lvl > 0: break
      pts.append(q)
    b = Br(pts, lvl, parent, at); brs.append(b)
    if parent: parent.kids.append(b)
    if lvl + 1 < len(LV) and len(pts) > 1: spawn(b, rng)
    return b
  def spawn(b, rng):
    C = LV[b.lvl + 1]; seg = [(b.pts[i + 1] - b.pts[i]).length for i in range(len(b.pts) - 1)]; L = sum(seg)
    if L < 0.2: return
    if 'n' in C: m = int(rng.integers(C['n'][0], C['n'][1] + 1)); ts = np.sort(rng.uniform(C['start'], C.get('end', 1.0), m))
    else:
      ts = np.arange(C['start'] + rng.uniform(0, C['spacing'] / L), C.get('end', 1.0), C['spacing'] / L)
    az = rng.uniform(0, 2 * math.pi)
    for t in ts:
      s = t * L; i = 0
      while i < len(seg) - 1 and s > seg[i]: s -= seg[i]; i += 1
      p = b.pts[i].lerp(b.pts[i + 1], min(1, s / max(seg[i], 1e-6))); pd = (b.pts[i + 1] - b.pts[i]).normalized()
      az += math.radians(C.get('rot', 137.5)) + rng.normal(0, 0.35)
      side = pd.orthogonal().normalized(); side.rotate(Quaternion(pd, az))
      ang = math.radians(U(C['angle']) + C.get('angle_low', 0) * (1 - t)); d = (pd * math.cos(ang) + side * math.sin(ang)).normalized()
      if C.get('flat', 0):   # branches of horizontal limbs lie in a layer: pull the side direction toward horizontal
        d.z *= 1 - C['flat']; d.normalize()
      ln = U(C['len']) * (H if C.get('len_h') else 1.0) * (1 - C.get('len_fall', 0.0) * t)
      if ln < 0.15: continue
      grow(p, d, ln, b.lvl + 1, b, i)
  # trunk: starts 25 cm under the ground (slopes), slight lean
  trunk = grow(Vector((0, 0, -0.25)), Vector((rng.normal(0, 0.02), rng.normal(0, 0.02), 1)), T['levels'][0]['len_frac'] * H, 0)
  if T.get('stems'):   # multi-stem shrubs (hazel coppice): more stems from one stool, leaning out, a little shorter
    ns = int(rng.integers(T['stems'][0], T['stems'][1] + 1)); a0 = rng.uniform(0, 2 * math.pi); lean = T.get('stem_lean', 0.3)
    for j in range(1, ns):
      az = a0 + 2 * math.pi * j / ns + rng.normal(0, 0.4); r0 = rng.uniform(0.05, T.get('stool_r', 0.25))
      p0 = Vector((r0 * math.cos(az), r0 * math.sin(az), -0.2)); d0 = Vector((lean * math.cos(az) * rng.uniform(0.5, 1.2), lean * math.sin(az) * rng.uniform(0.5, 1.2), 1))
      grow(p0, d0, T['levels'][0]['len_frac'] * H * rng.uniform(0.6, 0.95), 0)
  # ---- pipe-model radii (children first: they were created after their parents)
  a = T['pipe_a']; tip = T['tip_r']; lam = T.get('leaf_load', 0.0)
  for b in reversed(brs):
    n = len(b.pts); acc = tip ** a; r = [0.0] * n; kids_at = {}
    for k in b.kids: kids_at.setdefault(k.at, []).append(k.r[0] ** a)
    for i in range(n - 1, -1, -1):
      if i < n - 1: acc += lam * (b.pts[i + 1] - b.pts[i]).length * tip ** a / 0.1
      acc += sum(kids_at.get(i, [])); r[i] = acc ** (1 / a)
    b.r = r
  zb = 1.3 + 0.25; ib = min(range(len(trunk.pts)), key=lambda i: abs(trunk.pts[i].z - 1.3))
  k = U(T['trunk_d_m']) / 2 / trunk.r[ib]
  ts = tip * k; c = max(0.0, ts - T.get('twig_end_r', 0.004))
  for b in brs: b.r = [x * k - c * math.exp(-(x * k - ts) / 0.05) for x in b.r]   # pipe tips come out too thick on big trees: thin the small wood to real twig ends
  print('RADII', round(k, 2), [round(float(np.median([b.r[0] for b in brs if b.lvl == l] or [0])), 4) for l in range(len(LV))], [round(float(np.median([b.r[-1] for b in brs if b.lvl == l] or [0])), 4) for l in range(len(LV))], flush=True)
  return H, brs, (cz, rz, rx, sq), env, rng

def tube_mesh(brs, H, rng, lod, minr=None):
  bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); cl = bm.loops.layers.float_color.new('Color'); TILE = T['tile_m']; tri = 0
  minr = minr or (T.get('lod1_min_r', 0.03) if lod else T['tube_min_r'])
  for b in brs:
    pts = b.pts; r = b.r
    keep = [i for i in range(len(pts)) if r[i] >= minr]
    if len(keep) < 2: continue
    pts = [pts[i] for i in keep]; rr = [r[i] for i in keep]
    if b.parent is not None:   # start inside the parent so the joint never shows a gap
      pass
    r0 = rr[0]; K = 12 if r0 > 0.25 else 9 if r0 > 0.1 else 6 if r0 > 0.04 else 4 if r0 > 0.02 else 3
    if lod: K = max(3, K // 2 + 1) if r0 > 0.04 else 3
    FT = T.get('foot') if b.lvl == 0 and b.parent is None else None
    if FT:   # old birch foot: rings every ~12 cm up the dark zone (its ragged upper edge and fissures need them), more sides
      K = FT['K'][lod]; dz = FT['ring_m'][lod]; np_, nr_ = [pts[0]], [rr[0]]
      for i in range(1, len(pts)):
        if pts[i - 1].z < FT['h'][1] + 0.5:
          k = max(1, int(math.ceil((pts[i] - pts[i - 1]).length / dz)))
          for j in range(1, k): np_.append(pts[i - 1].lerp(pts[i], j / k)); nr_.append(rr[i - 1] + (rr[i] - rr[i - 1]) * j / k)
        np_.append(pts[i]); nr_.append(rr[i])
      pts, rr = np_, nr_
      fz = [rng.uniform(0, 2 * math.pi) for _ in range(4)]; fh = rng.uniform(*FT['h'])
      edge = lambda th: fh * (1 + 0.22 * math.sin(2 * th + fz[0]) + 0.16 * math.sin(3 * th + fz[1]) + 0.12 * math.sin(7 * th + fz[2]))   # ragged, tongues up
      nf = FT.get('fissures', 9); fph = [rng.uniform(-0.25, 0.25) for _ in range(nf)]
    vcol = {}
    if lod and len(pts) > 3 and not FT: pts = pts[::2] + ([pts[-1]] if (len(pts) - 1) % 2 else []); rr = rr[::2] + ([rr[-1]] if (len(rr) - 1) % 2 else [])
    circ = 2 * math.pi * r0; nt = max(1, round(circ / TILE)); s_m = circ / nt   # metres per texture tile (isotropic)
    up = pts[-1] - pts[0]; up = up.orthogonal().normalized() if up.length > 1e-6 else Vector((1, 0, 0))
    prev = None; vacc = 0.0; tw = b.tint
    for m, p in enumerate(pts):
      t = (pts[min(m + 1, len(pts) - 1)] - pts[max(m - 1, 0)]).normalized()
      x = up - t * up.dot(t)
      if x.length < 1e-4: x = t.orthogonal()
      x.normalize(); y = t.cross(x); up = x
      if m: vacc += (p - pts[m - 1]).length
      ring = []
      for q in range(K):
        th = 2 * math.pi * q / K; rad = rr[m]
        if b.lvl == 0 and p.z < 1.2:   # root flare + buttresses
          rad *= 1 + 0.45 * math.exp(-max(p.z, 0) / 0.35) + T.get('buttress', 0.12) * math.cos(5 * th + 0.7) * math.exp(-max(p.z, 0) / 0.5)
        if FT:   # black fissured foot: plates (ridges) and deep vertical fissures, ragged upper edge
          ez = edge(th); f = min(1.0, max(0.0, (ez - p.z) / 0.18 + 0.5))
          ph = nf * th / 2 + fph[int(nf * th / (2 * math.pi)) % nf] * 6 + 0.6 * math.sin(p.z * 3.1 + q)
          ridge = abs(math.sin(ph)) ** 0.6   # 1 on a plate, 0 in a fissure
          rad *= 1 + f * FT['relief'] * (ridge - 0.6)
          v = bm.verts.new(p + rad * (math.cos(th) * x + math.sin(th) * y))
          c0 = np.array(bark_col(v.co, rr[m], b, rng)[:3]); blk = np.array(FT['plate_rgb']) * (0.75 + 0.5 * ridge) * rng.normal(1, 0.08)
          blk = blk * ridge + np.array(FT['fissure_rgb']) * (1 - ridge)
          if p.z > ez and p.z < ez + FT.get('scurf_m', 0.9) and rng.random() < 0.25: blk = np.array(FT['plate_rgb']) * 1.6; f = max(f, rng.uniform(0.4, 0.8))   # grey-black scurf flecks above the edge
          vcol[v] = tuple(float(z) for z in np.clip(c0 * (1 - f) + blk * f, 0, 1.5)) + (1.0,)
          ring.append(v); continue
        ring.append(bm.verts.new(p + rad * (math.cos(th) * x + math.sin(th) * y)))
      if prev:
        for q in range(K):
          f = bm.faces.new((prev[0][q], prev[0][(q + 1) % K], ring[(q + 1) % K], ring[q])); tri += 2
          for lo, (uu, vv) in zip(f.loops, ((q / K, prev[1]), ((q + 1) / K, prev[1]), ((q + 1) / K, vacc), (q / K, vacc))):
            lo[uvl].uv = (uu * nt, vv / s_m)
            lo[cl] = vcol[lo.vert] if lo.vert in vcol else bark_col(lo.vert.co, rr[m], b, rng)
      prev = (ring, vacc)
  bm.normal_update(); me = bpy.data.meshes.new('bark'); bm.to_mesh(me); bm.free()
  for p in me.polygons: p.use_smooth = True
  return me, tri

def bark_col(co, r, b, rng):
  C = T.get('bark_col', {}); c = np.array(C.get('tint_rgb', [1.0, 1.0, 1.0]))
  if C.get('thin_rgb'):   # thin wood has its own colour (birch: purple-brown twigs over white trunk)
    f = min(1, max(0, (r - C['thin_r'][0]) / (C['thin_r'][1] - C['thin_r'][0]))); c = np.array(C['thin_rgb']) * (1 - f) + c * f
  if C.get('base_rgb') and co.z < C['base_h']:   # dark fissured foot (birch)
    f = min(1, (C['base_h'] - co.z) / C['base_h'] * 1.6 + rng.normal(0, 0.15)); f = max(0, f); c = c * (1 - f) + np.array(C['base_rgb']) * f
  if C.get('algae_rgb'):   # green algae on the wet, sky-facing and north side (Scottish oak)
    nz = max(0, (co - Vector((0, 0, co.z))).normalized().y * -0.5 if co.length > 0 else 0)
    f = C['algae'] * min(1, 0.5 + rng.normal(0, 0.25)); c = c * (1 - f) + np.array(C['algae_rgb']) * f
  return tuple(float(x) for x in np.clip(c, 0, 1.5)) + (1.0,)

def cards_mesh(brs, H, envp, env, rng, lod, cards_all=None, cap=None):
  cz, rz, rx, sq = envp; C = T['cards']; ctr = Vector((0, 0, cz))
  if cards_all is None:
    cards_all = []
    for b in brs:
      if b.lvl < C['min_level']: continue
      if b.lvl < len(T['levels']) - 1 and b.kids and C.get('end_only_on_parents', True):
        tlo = C.get('parent_from', 0.6)
      else: tlo = C.get('from', 0.1)
      seg = [(b.pts[i + 1] - b.pts[i]).length for i in range(len(b.pts) - 1)]; L = sum(seg)
      if L < 0.1: continue
      tint = (rng.normal(1, C['val_sd']), rng.normal(0, C['hue_sd']))   # one tint per twig: crowns are patchy
      if C.get('size_sd'): tint = tint + (float(np.exp(rng.normal(0, C['size_sd']))),)   # sprays differ in size per twig (birch v3)
      s = tlo * L + rng.uniform(0, C['spacing'])
      while s <= L + 1e-6:
        q = s; i = 0
        while i < len(seg) - 1 and q > seg[i]: q -= seg[i]; i += 1
        p = b.pts[i].lerp(b.pts[i + 1], min(1, q / max(seg[i], 1e-6))); d = (b.pts[i + 1] - b.pts[i]).normalized()
        if p.z > C.get('min_z', 0): cards_all.append((p, d, tint))
        s += C['spacing'] * rng.uniform(0.7, 1.3)
      for _ in range(C.get('tip_extra', 1) if b.pts[-1].z > C.get('min_z', 0) else 0): cards_all.append((b.pts[-1], (b.pts[-1] - b.pts[-2]).normalized(), tint))
    rng.shuffle(cards_all)
  cap = cap if cap is not None else 10 ** 9
  cards = cards_all[:min(C['budget'], cap)] if not lod else cards_all[:min(C['lod1_cards'], cap, int(0.3 * min(len(cards_all), C['budget'])))]
  scale = C['size_m'] * (math.sqrt(min(len(cards_all), C['budget']) / len(cards)) * 0.95 if lod else 1.0)
  bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); cl = bm.loops.layers.float_color.new('Color'); nrm_out = []
  cells = 2; hang = C.get('hang', 0)
  for p, d, tn in cards:
    vv, hh = tn[:2]; ksz = tn[2] if len(tn) > 2 else 1.0
    o = Vector((p.x / rx, p.y / (rx * sq), (p.z - cz) / rz)); out = Vector((o.x, o.y, o.z * 0.6)).normalized() if o.length > 1e-6 else UP
    nz = Vector(rng.normal(0, 1, 3)) * C.get('jitter', 0.35)
    if hang:   # birch: sprays hang from the twig (card axis down and a little out), face out
      ax = (Vector((0, 0, -1)) * hang + out * C.get('hang_out', 0.35) + d * C.get('hang_d', 0.2) + nz * C.get('hang_nz', 0.4)).normalized()
      nrm = (out + nz * 0.6); nrm.z *= 0.3
    else:
      ax = (d * 0.6 + out * 0.5 + UP * 0.35 + nz * 0.6).normalized()
      nrm = out * 0.6 + UP * 0.5 + nz
    nrm = (nrm - ax * nrm.dot(ax)); nrm = nrm.normalized() if nrm.length > 1e-4 else ax.orthogonal().normalized()
    side = ax.cross(nrm).normalized(); sz = scale * ksz * float(rng.uniform(0.8, 1.2)); w = sz * C.get('aspect', 1.0)
    base = p - ax * sz * 0.08
    vs = [bm.verts.new(base - side * w / 2), bm.verts.new(base + side * w / 2), bm.verts.new(base + side * w / 2 + ax * sz), bm.verts.new(base - side * w / 2 + ax * sz)]
    f = bm.faces.new(vs); f.normal_update()
    flip = False
    if f.normal.dot(out) < 0: f.normal_flip(); flip = True
    c = int(rng.integers(4)); cu, cv = (c % cells) / cells, (c // cells) / cells
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    # crown-depth shade: deep inside and low = less sky
    depth = max(0.0, 1 - env(p)); low = max(0.0, (cz - p.z) / rz)
    sh = (1 - C['depth_shade'] * depth ** 1.2) * (1 - C.get('low_shade', 0.15) * min(1, low))
    col = np.array([vv * (1 + hh), vv, vv * (1 - 1.4 * hh)]) * sh * rng.normal(1, 0.04)
    for lo in f.loops:
      k = vs.index(lo.vert); u, v = uvs[k]; lo[uvl].uv = (cu + (0.002 + u * 0.996) / cells, cv + (0.002 + v * 0.996) / cells)
      lo[cl] = tuple(float(x) for x in np.clip(col, 0, 1.2)) + (1.0,)
    nrm_out.append(((f.normal * 0.6 + out * 0.4 + UP * C.get('nrm_up', 0.0)).normalized()))   # nrm_up: sky-lit look on hanging sprays
  me = bpy.data.meshes.new('leaves'); bm.to_mesh(me); bm.free()
  ln = []
  for pi, poly in enumerate(me.polygons):
    for _ in poly.loop_indices: ln.append(nrm_out[pi])
  me.normals_split_custom_set(ln)
  return me, cards_all, len(cards) * 2

def img(path, cs='sRGB', size=None):
  im = bpy.data.images.load(path); im.colorspace_settings.name = cs
  if size and im.size[0] > size: im.scale(size, size)
  return im

def mat_bark():
  m = bpy.data.materials.new(ID + '_bark'); m.use_nodes = True; m.use_backface_culling = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; bk = T['bark']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = BARK_D
  vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  nt.links.new(t.outputs['Color'], mx.inputs[6]); nt.links.new(vc.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
  tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = BARK_N; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
  ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = BARK_ARM; spn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ta.outputs['Color'], spn.inputs['Color'])
  nt.links.new(spn.outputs['Green'], b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = 0.15   # exports specularFactor 0.3 (glb_audit: dry natural surfaces <= 0.4)
  return m

def mat_leaf():
  m = bpy.data.materials.new(ID + '_leaves'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; m.use_backface_culling = False
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = LEAF
  vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  nt.links.new(t.outputs['Color'], mx.inputs[6]); nt.links.new(vc.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
  rd = nt.nodes.new('ShaderNodeMath'); rd.operation = 'ROUND'; nt.links.new(t.outputs['Alpha'], rd.inputs[0]); nt.links.new(rd.outputs[0], b.inputs['Alpha'])
  b.inputs['Roughness'].default_value = SP['leaf'].get('rough', 0.6); b.inputs['Specular IOR Level'].default_value = 0.2   # specularFactor 0.4 (waxy leaf cuticle); alder: glossy (rough 0.45)
  return m

bk = T['bark']; ext = '.jpg'
BARK_D = img(os.path.join(TEX, bk + '_diff_2k.jpg'), size=1024); BARK_N = img(os.path.join(TEX, bk + '_nor_gl_2k.jpg'), 'Non-Color', 1024); BARK_ARM = img(os.path.join(TEX, bk + '_arm_2k.jpg'), 'Non-Color', 1024)
if T.get('bark_tint'):   # recolour a scan to a bark no scan has (birch white): keep relief, move the mean, paint lenticels
  TT = T['bark_tint']; w, h = BARK_D.size; px = np.array(BARK_D.pixels[:], np.float32).reshape(h, w, 4)
  lum = px[..., :3] @ np.array([0.2126, 0.7152, 0.0722]); rel = 1 + (lum / max(1e-6, float(lum.mean())) - 1) * TT['relief']
  tgt = (np.array(TT['srgb']) / 255.0) ** 2.2; out = rel[..., None] * tgt[None, None, :]
  rg = np.random.default_rng(5)
  for _ in range(int(TT['lenticels'])):
    cx, cy = rg.integers(0, w), rg.integers(0, h); hw = int(rg.uniform(0.02, 0.1) * w / 2); hh = max(1, int(rg.uniform(0.002, 0.007) * h))
    xs = np.arange(cx - hw, cx + hw) % w; ys = np.arange(cy - hh, cy + hh) % h; fx = 1 - np.abs(np.linspace(-1, 1, len(xs))) ** 2
    out[np.ix_(ys, xs)] *= (1 - (1 - rg.uniform(0.1, 0.3)) * fx)[None, :, None]
  for _ in range(int(TT.get('patches', 0))):   # dark rough patches (old birch: black diamonds, grey scurf)
    cx, cy = rg.integers(0, w), rg.integers(0, h); rw, rh = rg.uniform(0.03, 0.09) * w, rg.uniform(0.015, 0.05) * h
    yy, xx = np.mgrid[-int(rh):int(rh) + 1, -int(rw):int(rw) + 1]; dd = np.abs(xx) / rw + np.abs(yy) / rh
    m_ = np.clip((1 - dd) * 3, 0, 1); ys = (cy + yy[:, 0]) % h; xs = (cx + xx[0]) % w
    out[np.ix_(ys, xs)] *= (1 - 0.8 * m_)[..., None]
  out = np.clip(out, 0, 1) ** (1 / 2.2); px[..., :3] = out; BARK_D.pixels.foreach_set(px.ravel()); BARK_D.update()
  BARK_D.filepath_raw = '/tmp/%s_bark_tint.png' % ID; BARK_D.file_format = 'PNG'; BARK_D.save()
LEAF = img(ATLAS)
MB, ML = mat_bark(), mat_leaf()
stats = []
for vi, seed in enumerate(SEEDS):
  H, brs, envp, env, rng = build(seed)
  print("LEVELS", [sum(1 for b in brs if b.lvl == l) for l in range(4)], [round(sum((b.pts[i+1]-b.pts[i]).length for b in brs if b.lvl == l for i in range(len(b.pts)-1)),1) for l in range(4)], flush=True)
  objs = []
  cards_all = None
  for lod in (0, 1):
    bme, tb = tube_mesh(brs, H, rng, lod); mr = T.get('lod1_min_r', 0.03) if lod else T['tube_min_r']
    while tb > T.get('bark_budget', [11000, 1800])[lod]:   # over budget: drop the thinnest wood first (the leaf sprays carry twigs)
      bpy.data.meshes.remove(bme); mr *= 1.12; bme, tb = tube_mesh(brs, H, rng, lod, mr)
    cap = (T['tri_max'][lod] - tb) // 2 if T.get('tri_max') else None   # whole-tree triangle cap (bark first, sprays fill the rest)
    lme, cards_all, tl = cards_mesh(brs, H, envp, env, rng, lod, cards_all, cap)
    ob = bpy.data.objects.new('b', bme); ol = bpy.data.objects.new('l', lme)
    for o in (ob, ol): bpy.context.scene.collection.objects.link(o)
    bme.materials.append(MB); lme.materials.append(ML)
    with bpy.context.temp_override(active_object=ob, selected_objects=[ob, ol], selected_editable_objects=[ob, ol]): bpy.ops.object.join()
    # an empty carries the game's node name and the variant's place; the mesh hangs under it at zero, so a meshopt
    # quantize (which writes its dequantize offset/scale onto the MESH node) never moves the variant's origin
    em = bpy.data.objects.new('%s_v%d_LOD%d' % (ID, vi, lod), None); bpy.context.scene.collection.objects.link(em); em.location = (vi * 40.0, 0, 0)
    ob.name = '%s_v%d_LOD%d_mesh' % (ID, vi, lod); ob.data.name = '%s_geo%d_%d' % (ID, vi, lod); ob.parent = em
    objs.append(ob); ntri = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    stats.append({'v': vi, 'lod': lod, 'tris': ntri, 'bark': tb, 'leaf': tl, 'H': round(max(v.co.z for v in ob.data.vertices), 2)})
    print('BROADLEAF', json.dumps(stats[-1]), flush=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='WEBP', export_image_quality=88, export_vertex_color='MATERIAL', export_normals=True, export_extras=False)
print('BROADLEAF_DONE', OUT, json.dumps(stats))
