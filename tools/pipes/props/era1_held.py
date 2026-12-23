# Era I held items (factory round 2, 22 Dec, Rift 1 "The Hollow Night"): reusable CPU recipe for things a hand carries,
# same method as props/era1_stone.py (procedural high-res form + Poly Haven CC0 scans -> decimated LODs -> Cycles CPU
# bake of colour x AO, roughness, tangent normals -> webp + meshopt glb), plus the held-item contract:
#   use_grip node (era1_stone.GRIP_DOC: +Y toward the working end, +Z out of the palm, origin = fist centre) and, for
#   fire, a fire_socket node where the game spawns its flame; the glb is posed the way it rests when dropped.
#   PH_DIR=/tmp/ph_torch python3 era1_held.py OUT_DIR era1_torch          (system python, bpy 5.x)
# Scans (Poly Haven CC0 2k jpg, <asset>_Diffuse/_Displacement.jpg in PH_DIR): bark_willow (handle bark),
#   sakura_bark (lenticel pattern of the birch-bark head, re-toned pale), burned_ground_01 (char crackle);
#   brown_leather (hide wrap) from /tmp/ph1 (PH_DIR2).
# era1_torch: a split-branch hand torch, 64 cm: a bent willow/hazel branch handle with its bark on (worn smooth where
#   the hand goes), its top split four ways round a head of rolled birch-bark strips packed with resin-soaked moss, a
#   rawhide wrap round the base of the head, three rawhide lashings (over the split, the wrap, and the strips), the
#   top charred black and crazed, soot fading down the strips. No metal.
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import era1_stone as S
PH = os.environ.get('PH_DIR', '/tmp/ph_torch'); PH2 = os.environ.get('PH_DIR2', '/tmp/ph1')

def tex(name, kind, lin=True, d=None):
  from PIL import Image
  im = np.asarray(Image.open(os.path.join(d or PH, '%s_%s.jpg' % (name, kind))).convert('RGB'), np.float32) / 255
  return im ** 2.2 if lin else im
def samp(T, u, v):
  """bilinear-free nearest sample of tex T (H,W,C) at tiled coords u, v (any real)"""
  H, W = T.shape[:2]; return T[((v % 1.0) * H).astype(np.int64) % H, ((u % 1.0) * W).astype(np.int64) % W]
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ swept solids with UVs
def frames(path):
  """rotation-minimising frames along a polyline: tangent T, normal N, binormal B"""
  T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
  ref = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
  N = [np.cross(np.cross(T[0], ref), T[0])]; N[0] /= np.linalg.norm(N[0])
  for i in range(1, len(T)):
    n = N[-1] - T[i] * (N[-1] @ T[i]); N.append(n / np.linalg.norm(n))
  N = np.array(N); return T, N, np.cross(T, N)

def sweep(name, path, rad_fn, na=96, cap0=True, cap1=True, uv_tile=(0.1, 0.1)):
  """closed tube along path; rad_fn(t (nt,), phi (na,)) -> (nt, na) radius. Welded ring (no seam split), per-loop UVs
  u = arc length round / tile, v = length / tile. Returns object + per-vertex (t, phi, arclen) arrays."""
  nt = len(path); T, N, B = frames(path); t = np.linspace(0, 1, nt); phi = np.linspace(0, 2 * math.pi, na, endpoint=False)
  R = rad_fn(t, phi); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
  V = path[:, None, :] + R[..., None] * (np.cos(phi)[None, :, None] * N[:, None, :] + np.sin(phi)[None, :, None] * B[:, None, :])
  V = V.reshape(-1, 3); F = []; UV = []
  rm = R.mean(1)
  for i in range(nt - 1):
    for j in range(na):
      j2 = (j + 1) % na; F.append((i * na + j, i * na + j2, (i + 1) * na + j2, (i + 1) * na + j))
      u0 = j / na; u1 = (j + 1) / na; c0 = 2 * math.pi * rm[i] / uv_tile[0]; c1 = 2 * math.pi * rm[i + 1] / uv_tile[0]
      UV.append(((u0 * c0, s[i] / uv_tile[1]), (u1 * c0, s[i] / uv_tile[1]), (u1 * c1, s[i + 1] / uv_tile[1]), (u0 * c1, s[i + 1] / uv_tile[1])))
  extra = []; tt = list(np.repeat(t, na)); pp = list(np.tile(phi, nt)); ss = list(np.repeat(s, na))
  for end, on in ((0, cap0), (nt - 1, cap1)):
    if not on: continue
    c = len(V) + len(extra); extra.append(path[end] + (T[end] * (-1 if end == 0 else 1)) * 0.0005); tt.append(t[end]); pp.append(0); ss.append(s[end])
    for j in range(na):
      j2 = (j + 1) % na; a, b = end * na + j, end * na + j2
      F.append((c, b, a) if end == 0 else (c, a, b)); r0 = 0.5
      UV.append(((0.5, 0.5), (0.5 + 0.5 * math.cos(phi[j2 if end == 0 else j]), 0.5 + 0.5 * math.sin(phi[j2 if end == 0 else j])),
                 (0.5 + 0.5 * math.cos(phi[j if end == 0 else j2]), 0.5 + 0.5 * math.sin(phi[j if end == 0 else j2]))))
  if extra: V = np.concatenate([V, np.array(extra)])
  me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
  ls = np.cumsum([0] + [len(f) for f in F[:-1]]); flat = np.concatenate([np.array(f) for f in F])
  me.loops.add(len(flat)); me.loops.foreach_set('vertex_index', flat.astype(np.int32))
  me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', ls.astype(np.int32))
  me.update(calc_edges=True); me.validate()
  uvl = me.uv_layers.new(name='UVMap'); uvf = np.concatenate([np.array(u, np.float32) for u in UV]); uvl.data.foreach_set('uv', uvf.ravel())
  ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
  for p in me.polygons: p.use_smooth = True
  return ob, dict(t=np.array(tt), phi=np.array(pp), s=np.array(ss))

def uv_mat(name, img, disp=None, bump=0.001, tint_attr='col'):
  """hi-res material: scan colour by the mesh's own UVs x vertex tint 'col'; roughness 'rgh'; scan height as bump"""
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
  a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = tint_attr
  if img:
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img, check_existing=True); nt.links.new(uv.outputs['UV'], t.inputs['Vector'])
    mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
    nt.links.new(t.outputs['Color'], mu.inputs['A']); nt.links.new(a.outputs['Color'], mu.inputs['B']); nt.links.new(mu.outputs['Result'], bs.inputs['Base Color'])
  else: nt.links.new(a.outputs['Color'], bs.inputs['Base Color'])
  if disp:
    t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = bpy.data.images.load(disp, check_existing=True); t2.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(uv.outputs['UV'], t2.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = bump
    nt.links.new(t2.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
  r = nt.nodes.new('ShaderNodeAttribute'); r.attribute_name = 'rgh'; sp = nt.nodes.new('ShaderNodeSeparateColor')
  nt.links.new(r.outputs['Color'], sp.inputs[0]); nt.links.new(sp.outputs[0], bs.inputs['Roughness'])
  return m

# ------------------------------------------------------------------ rest pose (dropped on the ground)
def rest_pose(P, W, com_w=None, contact=0.0015, steps=72):
  """pose for a long item dropped on flat ground: try rolls about its long axis (y); for each, tilt about x so the
  lowest butt and head points both touch, then score the COM margin inside the contact footprint (as world_rules'
  stable rule). Returns the pose with the lowest centre of mass among those with a tip angle >= 6 deg (max-tip alone
  stood the bent handle up in an arch)."""
  com = (P * W[:, None]).sum(0) / W.sum() if com_w is None else com_w; best = None
  for k in range(steps):
    a = 2 * math.pi * k / steps; Rr = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Q = (P - com) @ Rr.T
    # lowest supporting line in the (y, z) side view: try tilts, keep the one where both ends touch (2D lower hull)
    for tilt in np.radians(np.linspace(-12, 12, 49)):
      Rt = np.array([[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]]); Z = Q @ Rt.T
      zmin = Z[:, 2].min(); low = Z[:, 2] < zmin + contact; ys = Z[low, 1]
      if ys.max() - ys.min() < 0.5 * np.ptp(Z[:, 1]): continue
      c2 = np.zeros(2); H = hull2(Z[low, :2])
      if len(H) < 3: continue
      dmin = min(edge_d(c2, H, i) for i in range(len(H))); tip = math.degrees(math.atan2(max(dmin, 0), -zmin))
      key = (tip >= 6.0, zmin)   # stable poses first, then the LOWEST centre of mass (a bent stick rolls till its bow lies flat)
      if best is None or key > best[3]: best = (tip, Rt @ Rr, zmin, key)
  tip, R, zmin, _ = best; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = -R @ com; M[2, 3] -= zmin
  print('REST tip %.1f deg' % tip); return M
def hull2(P):
  P = sorted(set(map(tuple, np.round(P, 4))))
  if len(P) < 3: return P
  cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
  for p in P:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(P):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]
def edge_d(c2, H, i):
  p, q = np.array(H[i]), np.array(H[(i + 1) % len(H)]); e_ = q - p; n_ = np.array([e_[1], -e_[0]]) / (np.linalg.norm(e_) + 1e-12); return float((c2 - p) @ -n_)

def pack_uvs(lo, margin_px=4, size=2048):
  """one atlas from the parts' own UVs: swept tubes keep their unrolled (u round, v along) charts, so bark and strips run
  the right way and each tube is one long island. Islands (faces joined across edges whose UVs agree) are scaled to the
  same texel density (3D area / UV area), turned upright and shelf-packed. (Smart-projecting the joined tubes cut them
  into hundreds of tiny islands; bpy.ops.uv.pack_islands left them overflowing 0-1 when run headless.)"""
  import bmesh
  bm = bmesh.new(); bm.from_mesh(lo.data); uvl = bm.loops.layers.uv.active; bm.faces.ensure_lookup_table()
  isl = -np.ones(len(bm.faces), np.int64); k = 0
  def same(e, f, g):
    a = {l.vert.index: l[uvl].uv.copy() for l in f.loops if l.vert in e.verts}; b = {l.vert.index: l[uvl].uv.copy() for l in g.loops if l.vert in e.verts}
    return all((a[i] - b[i]).length < 1e-5 for i in a)
  for f0 in bm.faces:
    if isl[f0.index] >= 0: continue
    st = [f0]; isl[f0.index] = k
    while st:
      f = st.pop()
      for e in f.edges:
        for g in e.link_faces:
          if isl[g.index] < 0 and same(e, f, g): isl[g.index] = k; st.append(g)
    k += 1
  boxes = []
  for i in range(k):
    fs = [bm.faces[j] for j in np.nonzero(isl == i)[0]]
    A3 = sum(f.calc_area() for f in fs); A2 = 0
    for f in fs:
      uv = [l[uvl].uv for l in f.loops]
      for j in range(1, len(uv) - 1): A2 += abs((uv[j] - uv[0]).cross(uv[j + 1] - uv[0])) / 2
    sc = math.sqrt(A3 / max(A2, 1e-12)); U = np.array([[l[uvl].uv.x, l[uvl].uv.y] for f in fs for l in f.loops]) * sc
    lo_, hi_ = U.min(0), U.max(0); w, h = hi_ - lo_
    if max(w, h) > 12 * min(w, h): sc *= 0.35; U *= 0.35; lo_, hi_ = U.min(0), U.max(0); w, h = hi_ - lo_   # cords: long thin, small on screen: lower density
    rot = h > w                                                                                              # lay every island flat: shelf rows stay thin
    boxes.append([i, fs, sc, lo_, (h, w) if rot else (w, h), rot])
  tot = sum(b[4][0] * b[4][1] for b in boxes); side = math.sqrt(tot) * 1.25; m = side * margin_px / size
  boxes.sort(key=lambda b: -b[4][1]); x = y = rowh = 0; W = max(side, max(b[4][0] for b in boxes) + 2 * m)
  while True:   # widen the shelf until the packing comes out about square
    x = y = rowh = 0
    for b in boxes:
      w, h = b[4]
      if x + w + 2 * m > W: x = 0; y += rowh; rowh = 0
      x += w + 2 * m; rowh = max(rowh, h + 2 * m)
    if y + rowh <= W * 1.02: break
    W *= 1.03
  x = y = rowh = 0
  for b in boxes:
    w, h = b[4]
    if x + w + 2 * m > W: x = 0; y += rowh; rowh = 0
    b.append((x + m, y + m)); x += w + 2 * m; rowh = max(rowh, h + 2 * m)
  H = y + rowh; S_ = max(W, H)
  for i, fs, sc, lo_, (w, h), rot, (ox, oy) in boxes:
    for f in fs:
      for l in f.loops:
        u, v = (l[uvl].uv.x * sc - lo_[0], l[uvl].uv.y * sc - lo_[1])
        if rot: u, v = v, u   # lay flat: swap axes
        l[uvl].uv = ((u + ox) / S_, (v + oy) / S_)
  bm.to_mesh(lo.data); bm.free(); print('UV islands', k, 'fill %.0f%%' % (100 * tot / S_ ** 2))
  for p in lo.data.polygons: p.use_smooth = True

# ================================================================== era1_torch
def build_torch(out_dir, L=0.64, head='birch', seed=5):
  S.reset(); rnd = np.random.default_rng(seed); his = []; lows = []
  BW = os.path.join(PH, 'bark_willow_Diffuse.jpg'); BWD = os.path.join(PH, 'bark_willow_Displacement.jpg')
  SK = os.path.join(PH, 'sakura_bark_Diffuse.jpg'); SKD = os.path.join(PH, 'sakura_bark_Displacement.jpg')
  bark_d = tex('bark_willow', 'Displacement', False)[..., 0]; sak = tex('sakura_bark', 'Diffuse'); sak_d = tex('sakura_bark', 'Displacement', False)[..., 0]
  burn = tex('burned_ground_01', 'Diffuse'); leath = tex('brown_leather', 'Diffuse', d=PH2)
  Y_SPLIT, Y_HEAD0, Y_TOP = 0.40, 0.43, L                   # split starts, head bottom, charred top
  # ---------------- the branch: a gentle natural bend (mostly in one plane) + a small kink, along +y
  nt = 260; tt = np.linspace(0, 1, nt); yb = tt * (Y_SPLIT + 0.005)
  bend = 0.022 * np.sin(math.pi * tt * 0.95) + 0.004 * np.sin(5.1 * tt + 1.0); wob = 0.006 * np.sin(2.4 * tt * math.pi + 0.7)
  path = np.stack([bend, yb, wob], 1)
  def rad_handle(t, phi):
    r = 0.0162 - 0.0018 * t + 0.0009 * np.exp(-((t - 0.02) / 0.03) ** 2)                 # thicker butt, a burl at the cut
    r = r[:, None] * (1 + 0.035 * np.cos(2 * phi[None] + 0.6) + 0.015 * np.cos(3 * phi[None] + 2))   # not a perfect round
    knot = 0.0035 * np.exp(-(((t[:, None] - 0.63) / 0.025) ** 2 + ((np.angle(np.exp(1j * (phi[None] - 2.2)))) / 0.35) ** 2))   # a twig stub knot
    return r + knot
  hdl, hm = sweep('handle_hi', path, rad_handle, na=112, uv_tile=(0.16, 0.16))
  P = S.verts_np(hdl); Nn = S.normals_np(hdl)
  # bark relief from the willow scan in the tube's own (u, v), cut end bevelled
  circ = 2 * math.pi * 0.0155; u = hm['phi'] / (2 * math.pi) * circ / 0.16; v = hm['s'] / 0.16
  db = samp(bark_d[..., None], u, v)[:, 0]; grip = np.exp(-((hm['s'] - 0.19) / 0.07) ** 2)    # hand-worn grip: bark smoothed
  P = P + Nn * ((db - 0.5) * 0.0014 * (1 - 0.7 * grip))[:, None]; S.set_verts(hdl, P)
  endc = hm['t'] <= 0.0                                                                       # butt cap verts: chopped wood
  colh = np.array((1.05, 1.3, 1.7))[None] * np.ones((len(P), 1)) * (1 - 0.25 * grip[:, None])   # the willow scan alone (linear mean 0.053, 0.034, 0.021) reads rusty: tint it grey-brown + np.array((0.12, 0.09, 0.05))[None] * 0.25 * grip[:, None] * 4
  colh = np.where((hm['s'] < 0.002)[:, None], np.array((2.2, 1.9, 1.4))[None], colh)          # pale cut wood at the butt (tint over the dark bark)
  S.vattr(hdl, 'col', colh); S.vattr(hdl, 'rgh', 0.86 - 0.18 * grip)
  hdl.data.materials.append(uv_mat('bark_hi', BW, BWD, 0.0012)); his.append(hdl)
  # ---------------- the head: birch-bark strips wound spirally round a core of resin-soaked moss (round 2 of the torch:
  # the first try read as a white tin can with brass bands: smooth cylinder, clean white, neat helix cords, glossy)
  T_end = path[-1] - path[-3]; T_end /= np.linalg.norm(T_end)
  nh = 260; th = np.linspace(0, 1, nh); hpath = path[-1][None] + (Y_HEAD0 - path[-1, 1] + th * (Y_TOP - Y_HEAD0))[:, None] * T_end[None]
  HL = Y_TOP - Y_HEAD0; NTURN = 5.2
  def rbulb(t):   # ovoid: narrow neck round the split prongs, fullest at 45 %, burnt-back blunt top
    t = np.asarray(t, float); r = 0.0165 + 0.0185 * np.sin(math.pi * np.clip(t / 0.97, 0, 1)) ** 0.75
    return r * np.sqrt(np.clip(1 - ((t - 0.84) / 0.17) ** 2, 0, 1) * (t > 0.84) + (t <= 0.84)) + 0.0008
  def spiral(t, phi):   # sawtooth across each wound strip: thickens under the next turn, drops at the strip's edge
    q = t * NTURN + phi / (2 * math.pi) + 0.05 * np.sin(3 * phi + 7 * t); return q - np.floor(q)
  def lump(t, phi): return S.fbm(np.stack([np.cos(phi).ravel() * 1.2, np.sin(phi).ravel() * 1.2, (t * 3.5).ravel()], 1), 1.0, 3, seed + 3).reshape(np.shape(t))
  def rad_head(t, phi):
    tc = t[:, None] * np.ones_like(phi)[None]; pc = np.ones_like(t)[:, None] * phi[None]
    r = rbulb(tc); fr = spiral(tc, pc)
    r = r + 0.0019 * fr ** 0.6 * (1 - smooth(tc, 0.82, 0.9)) + 0.0028 * lump(tc, pc)
    fringe = 0.0035 * np.clip(np.sin(pc * 17 + 5 * np.sin(pc * 3)) * np.sin(pc * 6 + 1.3) + 0.2, 0, 1) * smooth(tc, 0.74, 0.86) * (1 - smooth(tc, 0.9, 0.97))   # torn strip ends flare
    char = -0.0032 * smooth(tc, 0.84, 0.98) * (0.55 + 0.45 * np.sin(pc * 11 + 2 * np.sin(pc * 3)))   # burnt back, ragged
    return r + fringe + char
  hd, hh = sweep('head_hi', hpath, rad_head, na=180, uv_tile=(0.09, 0.09))
  P = S.verts_np(hd); Nn = S.normals_np(hd); t_ = hh['t']; ph_ = hh['phi']
  uh = (ph_ / (2 * math.pi) + t_ * NTURN) * 0.25; vh = hh['s'] / 0.06 + ph_ * 0.02    # scan runs along the wound strip
  P = P + Nn * ((samp(sak_d[..., None], uh, vh)[:, 0] - 0.5) * 0.0007 * (1 - smooth(t_, 0.8, 0.86)))[:, None]
  crk = samp(burn, ph_ / (2 * math.pi) * 1.3, hh['s'] / 0.05).mean(1)                   # char crackle from the burnt-ground scan
  P = P + Nn * ((crk - crk.mean()) * 0.005 * smooth(t_, 0.84, 0.92))[:, None]; S.set_verts(hd, P)
  fr = spiral(t_, ph_); lum = samp(sak, uh, vh).mean(1); lum = np.clip(lum / (np.median(lum) + 1e-6), 0.2, 1.6)
  dirt = 0.72 + 0.35 * S.fbm(P, 45, 4, seed + 4)
  birch = np.array((0.36, 0.345, 0.31))[None] * (np.clip(lum, 0.25, 1.15) ** 2.0 * dirt)[:, None]   # grey-white, dark lenticel dashes
  edge = 0.7 * smooth(fr, 0.93, 0.985); under = 1 - smooth(fr, 0.0, 0.07)                          # strip edge: curled inner bark; just under it: shadowed gap
  col = birch * (1 - edge[:, None]) + np.array((0.2, 0.12, 0.065))[None] * edge[:, None]
  mossy = under * np.clip(S.fbm(P, 90, 3, seed + 5) * 2 + 0.2, 0, 1)                         # resin-dark moss squeezing out between turns
  col = col * (1 - mossy[:, None]) + np.array((0.045, 0.04, 0.022))[None] * mossy[:, None]
  neck = 1 - smooth(t_, 0.04, 0.12); col = col * (1 - neck[:, None]) + np.array((0.05, 0.04, 0.025))[None] * neck[:, None]   # moss packed in the split
  streak = np.clip(0.55 + 0.7 * S.fbm(P * np.array([1, 0.15, 1]) if False else P, 70, 3, seed + 6), 0, 1)
  soot = np.clip(smooth(t_, 0.22, 0.8) * (0.45 + 0.75 * streak), 0, 1)
  col = col * (1 - 0.85 * soot[:, None]) + np.array((0.028, 0.024, 0.02))[None] * 0.85 * soot[:, None]
  ch = smooth(t_, 0.82, 0.9); charc = np.array((0.02, 0.018, 0.016))[None] * np.clip(0.5 + 1.0 * crk / (crk.mean() + 1e-6), 0.3, 2.2)[:, None]
  ash = np.clip(S.fbm(P, 160, 3, seed + 7) * 2.5 - 0.9, 0, 1) * ch                          # grey ash flecks on the char
  col = col * (1 - ch[:, None]) + charc * ch[:, None]; col = col * (1 - 0.6 * ash[:, None]) + np.array((0.19, 0.18, 0.17))[None] * 0.6 * ash[:, None]
  rough = 0.84 - 0.2 * mossy * (1 - ch) + 0.12 * ch
  S.vattr(hd, 'col', col); S.vattr(hd, 'rgh', np.clip(rough, 0.5, 0.97)); hd.data.materials.append(uv_mat('head_hi', None, SKD, 0.0004)); his.append(hd)
  # ---------------- the split: four prongs of the branch top spread round the neck of the head
  Tn, Nn_, Bn = frames(hpath)
  for k in range(4):
    a0 = k * math.pi / 2 + 0.35 + rnd.uniform(-0.12, 0.12); span = math.radians(rnd.uniform(40, 52)); ln = rnd.uniform(0.62, 0.8) * 0.13
    npz = 50; tz = np.linspace(0, 1, npz)
    sec = []
    for i, tv in enumerate(tz):
      y = Y_SPLIT - 0.012 + tv * ln; th_ = np.clip((y - (Y_HEAD0 - 0.0)) / HL, 0, 1)
      rin = (rbulb(np.array([th_]))[0] + 0.0036) * smooth(np.array([tv]), 0.0, 0.32)[0]
      thick = 0.0145 * (1 - smooth(np.array([tv]), 0.0, 0.35)[0]) + (0.0055 - 0.002 * tv) * smooth(np.array([tv]), 0.0, 0.35)[0]
      if rin < 0.0012: rin = 0.0
      ro = max(rin + thick, 0.0142 if tv < 0.25 else 0)
      c = path[-1] + (y - path[-1, 1]) * T_end; j0 = min(int(th_ * (nh - 1)), nh - 1)
      ang = np.linspace(a0 - span / 2, a0 + span / 2, 14)
      out = [c + ro * (math.cos(g) * Nn_[j0] + math.sin(g) * Bn[j0]) for g in ang]
      inn = [c + rin * (math.cos(g) * Nn_[j0] + math.sin(g) * Bn[j0]) for g in ang[::-1]]
      sec.append(out + inn)
    sec = np.array(sec); ns = sec.shape[1]; V = sec.reshape(-1, 3); F = []
    for i in range(npz - 1):
      for j in range(ns): j2 = (j + 1) % ns; F.append((i * ns + j, i * ns + j2, (i + 1) * ns + j2, (i + 1) * ns + j))
    c0 = len(V); V = np.concatenate([V, sec[0].mean(0)[None], sec[-1].mean(0)[None]])
    for j in range(ns): j2 = (j + 1) % ns; F.append((c0, j2, j)); F.append((c0 + 1, (npz - 1) * ns + j, (npz - 1) * ns + j2))
    tri = []
    for f in F: tri += [f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
    pr = S.mk_obj('prong_hi_%d' % k, V, np.array(tri)); S.remesh(pr, 0.0007)
    Pp = S.verts_np(pr); Np = S.normals_np(pr)
    # outside = bark (radially outward normal on the outer arc), split faces = pale torn wood, charred near the top
    cpt = path[-1][None] + ((Pp[:, 1] - path[-1, 1]))[:, None] * T_end[None]; radial = Pp - cpt; radial /= np.linalg.norm(radial, axis=1, keepdims=True) + 1e-9
    outer = np.clip(((Np * radial).sum(1) - 0.5) / 0.3, 0, 1)
    gr = S.fbm(Pp * np.array([1, 0.15, 1]), 900, 2, seed + 10 + k)                           # split wood: long fibres
    wood = np.array((0.24, 0.18, 0.11))[None] * (0.85 + 0.25 * gr[:, None]) / np.array((0.053, 0.034, 0.021))[None]   # split wood (tint over the dark scan)
    barkc = np.array((1.05, 1.3, 1.7))[None] * (0.85 + 0.3 * S.fbm(Pp, 300, 3, seed + 20 + k)[:, None])   # tint over the willow scan
    colp = barkc * outer[:, None] + wood * (1 - outer[:, None])
    yy = Pp[:, 1]; sootp = np.clip(0.35 + smooth(yy, Y_HEAD0 - 0.01, Y_HEAD0 + 0.08), 0, 1) * np.clip(0.7 + 0.5 * S.fbm(Pp, 120, 2, seed + 40 + k), 0, 1); colp = colp * (1 - 0.65 * sootp[:, None])   # smoke-darkened
    S.vattr(pr, 'col', colp); S.vattr(pr, 'rgh', 0.85 - 0.1 * (1 - outer)); pr.data.materials.append(S.hi_mat('prong_hi_%d' % k, BW, 0.16, BWD, 0.0008))
    for p_ in pr.data.polygons: p_.use_smooth = True
    his.append(pr)
  # ---------------- rawhide lashings: thin dark cord, wound unevenly (turns wander and cross), tied off with a tail
  def lashing(t0, turns, nm, phase, wander=0.004, over=0.0, cr=0.0016):
    n = int(turns * 150); a = np.linspace(0, turns * 2 * math.pi, n) + phase; u_ = (a - a[0]) / (2 * math.pi)
    tt_ = t0 + (u_ * 0.0042 + wander * np.sin(a * 0.5 + phase) + 0.0015 * np.sin(a * 1.7)) / HL   # axial position along the head
    p = []
    for k_ in range(n):
      tk = tt_[k_]
      if tk < 0:   # below the head: over the split (the branch top)
        y = Y_HEAD0 + tk * HL; c = path[-1] + (y - path[-1, 1]) * T_end; j0 = 0; rr = 0.0142 + 0.0010 + over
      else:
        j0 = min(int(tk * (nh - 1)), nh - 1); c = hpath[j0] + (tk * (nh - 1) - j0) / (nh - 1) * (hpath[-1] - hpath[0]); rr = float(rad_head(np.array([tk]), np.array([a[k_] % (2 * math.pi)]))[0, 0]) + over
      p.append(c + (rr + cr * 0.85) * (math.cos(a[k_]) * Nn_[j0] + math.sin(a[k_]) * Bn[j0]))
    p = np.array(p)
    tail = p[-1] + np.cumsum(np.tile((p[-1] - p[-8]) / np.linalg.norm(p[-1] - p[-8]) * 0.0012, (30, 1)) + np.outer(np.linspace(0, 1, 30), T_end) * 0.0006, 0)   # loose end
    p = np.concatenate([p, tail])
    def rc(t, phi): return cr * (1 + 0.2 * np.cos(2 * phi[None] + t[:, None] * len(p) * 0.9)) * np.ones((len(t), 1))   # 2-ply twist
    ob, mm = sweep(nm, p, rc, na=14, uv_tile=(0.02, 0.02))
    Pc = S.verts_np(ob); colc = np.array((0.17, 0.11, 0.06))[None] * (0.75 + 0.45 * S.fbm(Pc, 500, 2, seed + 30)[:, None]) * np.ones((len(Pc), 1))
    yrel = np.clip(((Pc - hpath[0]) @ T_end) / HL, 0, 1); soot_ = smooth(yrel, 0.4, 0.8); colc = colc * (1 - 0.6 * soot_[:, None])
    S.vattr(ob, 'col', colc); S.vattr(ob, 'rgh', np.full(len(Pc), 0.82)); ob.data.materials.append(S.hi_mat(nm, None, 0.003, 'noise', 0.00015)); his.append(ob)
  lashing((0.371 - Y_HEAD0) / HL, 4.0, 'lash_split_hi', 0.3, wander=0.0015, over=0.0004)        # just below the split: stops it running down
  lashing(0.16, 3.6, 'lash_head_lo_hi', rnd.uniform(0, 6), wander=0.006)                         # round the wound strips
  lashing(0.56, 3.0, 'lash_head_hi_hi', rnd.uniform(0, 6), wander=0.007)
  # ---------------- low meshes, one atlas, bake
  budget = {'handle_hi': 5200, 'head_hi': 12000, 'lash_split_hi': 1400, 'lash_head_lo_hi': 1400, 'lash_head_hi_hi': 1200}
  for h in his:
    lo_ = S.make_low(h, budget.get(h.name, 900), h.name.replace('_hi', '_low'))
    if not lo_.data.uv_layers:   # remeshed parts (prongs) have no UVs: unwrap them alone; swept tubes keep their own
      S.uv_unwrap(lo_, 0.004); lo_.data.uv_layers[0].name = 'UVMap'
    lows.append(lo_)
  S.activate(lows[0])
  for o in lows[1:]: o.select_set(True)
  bpy.ops.object.join(); lo = bpy.context.view_layer.objects.active
  pack_uvs(lo); print('TORCH low tris', len(lo.data.polygons), flush=True)
  col, rough, nrm = S.bake(his, lo, int(os.environ.get('TORCH_TEX', 2048)), 0.002, 'era1_torch', ao_mix=0.45)
  m = S.game_mat('era1_torch bark birchbark rawhide char', out_dir, col, rough, nrm); lo.data.materials.clear(); lo.data.materials.append(m)
  # rest pose: lying where it was dropped (mass ~ volume; the head is lighter per volume than wood: moss + bark ~0.35)
  Pl = S.verts_np(lo); Wv = np.where(Pl[:, 1] > Y_HEAD0 + 0.01, 0.35, 1.0)
  M = rest_pose(Pl, Wv)
  grip_y = 0.19; gi = int(grip_y / (Y_SPLIT + 0.005) * (nt - 1)); gpos = path[gi]; gT = (path[min(gi + 3, nt - 1)] - path[max(gi - 3, 0)]); gT /= np.linalg.norm(gT)
  bend_dir = np.array([1.0, 0, 0]) - gT * gT[0]; bend_dir /= np.linalg.norm(bend_dir)   # palm on the outside of the bow
  fire = hpath[int(0.86 * (nh - 1))]
  for h in his: bpy.data.objects.remove(h)
  lods = S.lod_chain(lo, 'era1_torch', (0.4, 0.14))
  root = bpy.data.objects.new('era1_torch', None); bpy.context.scene.collection.objects.link(root)
  for o in lods: o.parent = root
  S.grip_node(root, tuple(gpos), S.grip_rot_bl(gT, -bend_dir), {"light": "fire", "heat_w": 1800, "handle_d_m": 0.031})
  fs = bpy.data.objects.new('fire_socket', None); bpy.context.scene.collection.objects.link(fs); fs.location = Vector(fire); fs.parent = root
  fs['tw'] = json.dumps({"use": "fire_socket", "light": "fire", "heat_w": 1800, "flame_h_m": 0.28, "axis": "flame rises world-up; node +Y (local) = along the torch toward its tip",
                         "doc": "origin inside the charred top of the head (86 % up the head); spawn the flame + PointLight here"})
  fs.rotation_mode = 'QUATERNION'; fs.rotation_quaternion = Matrix(S.grip_rot_bl(T_end, -bend_dir)).to_quaternion()
  bpy.context.view_layer.update(); Mm = Matrix(M.tolist())   # bake the rest pose into the children: the root stays identity
  for o in list(root.children):
    mw_ = o.matrix_world.copy(); o.parent = None; o.matrix_world = Mm @ mw_; bpy.context.view_layer.update(); o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = Mm @ mw_
  bpy.context.view_layer.update()
  tw = {"kind": "item", "era": "I", "type": "torch", "id": "era1_torch",
        "form": "split-branch hand torch: bent bark-on branch handle split four ways round a head of rolled birch-bark strips packed with resin-soaked moss, rawhide wrap + three rawhide lashings, charred top; no metal",
        "length_m": L, "held": {"node": "use_grip", "hand": "r", "grip": "fist round the handle middle, head up"}, "light": "fire", "heat_w": 1800,
        "state": "used: top charred and crazed, soot down the strips (unlit; the game adds the flame at fire_socket)",
        "sources": "Poly Haven CC0 bark_willow, sakura_bark (re-toned birch), burned_ground_01, brown_leather scans + procedural form (props/era1_held.py)",
        "materials": ["bark_willow (scan)", "birch bark (sakura_bark scan re-toned)", "rawhide (brown_leather scan)", "char (burned_ground_01 scan)"]}
  S.export([root], 'era1_torch', None, os.path.join(out_dir, 'era1_torch.glb'), root_obj=(root, tw))

if __name__ == '__main__':
  a = sys.argv[1:]; OUT = a[0]; os.makedirs(OUT, exist_ok=True)
  for it in a[1:]:
    {'era1_torch': build_torch}.get(it, lambda d: (_ for _ in ()).throw(SystemExit('unknown ' + it)))(OUT)
