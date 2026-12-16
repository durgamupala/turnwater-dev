# Natural curly hair as real fibres in clumps, plus a cloth headband (owner 16 Dec: "hair ... all looks how natural
# people look"). Before: the scanned hair is one stiff shell with a clump on the forehead; Duet's ringlets (helix tubes)
# read as flat black paper ribbons close up. Real 3B/3C curls are thousands of thin fibres that gather into coils a
# finger thick; the coils stack in layers, light passes between fibres and the silhouette is soft and broken.
# Here:
#   volume   the scan hair shell is the guide for her real outline. It stays underneath, pulled in 10 mm, near-black
#            matte, and its faces in front of the headband are deleted (no forehead clump).
#   clumps   N clumps seeded over the shell (area weighted, outward faces, none on the face side below the band). Each
#            clump's spine walks down the shell surface (gravity in the surface plane plus a little "away from the crown"),
#            at its own depth (-22..+5 mm vs the shell), so clumps shingle in layers. The spine is coiled: a helix of radius
#            5-11 mm, a turn every 16-28 mm, straighter for the first 2-3 cm from the root (weight of the hair), the coil
#            opening toward the tip. Where a spine crosses the headband it is pressed under the band.
#   fibres   F fibres per clump inside a 2-5 mm cross-section (Gaussian), each following the coil with its own small
#            phase/jitter (frizz), 3% stray fibres leave the clump (flyaways), tips taper. Blender hair curves, rendered
#            with the Principled Hair BSDF (melanin 0.93, a little redness), so light goes through the fibres.
#   band     a woven cotton strip (original print: ochre ground, indigo diamond rows), 45 mm wide, round the head from the
#            front hairline to under the occiput, soft creases, a knot with two short tails high on her left.
# Original design, no copied look. Geometry is the scan hair's outline (HSRD-100, CC-BY-4.0, Digital Reality Lab).
#   python (bpy) curl_fibers.py -- IN.glb OUT.blend [--clumps 1600] [--fibres 26] [--seed 5]
# IN: posed figure with a mesh named *hair* (scan shell) and body*. Drops HAIR_BREAK cards (hair_strands*).
# Prints CURL_FIBERS {json}. OUT.blend holds the figure + hair curves + band, for renders (hair/curl_shots.py).
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
NC = int(opt('--clumps', '1600')); NF = int(opt('--fibres', '26')); SEED = int(opt('--seed', '5'))
IN, OUT = A[:2]
rng = np.random.default_rng(SEED)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
for o in [o for o in bpy.data.objects if o.type == 'MESH' and 'hair_strands' in o.name]: bpy.data.objects.remove(o, do_unlink=True)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
shell = max((o for o in ms if 'hair' in o.name.lower()), key=lambda o: len(o.data.vertices))
body = max((o for o in ms if o.name.lower().startswith('body')), key=lambda o: len(o.data.vertices))
rep = {}
# ---------- head frame
bv = np.array([body.matrix_world @ v.co for v in body.data.vertices])
top = bv[:, 2].max(); hv = bv[bv[:, 2] > top - 0.24]
C = hv.mean(0); C[2] = top - 0.105                       # skull centre (about ear height + a bit)
band_z = top - 0.085                                     # rough
fwd = hv[np.argmin(hv[:, 1])] - C; fwd[2] = 0; fwd /= np.linalg.norm(fwd)     # nose side (-Y)
side = np.cross(fwd, (0, 0, 1)); side /= np.linalg.norm(side)
rep['head_centre'] = C.round(3).tolist(); rep['fwd'] = fwd.round(3).tolist()
dg = bpy.context.evaluated_depsgraph_get()
btree = BVHTree.FromObject(body, dg)
Bi = body.matrix_world.inverted(); Bw = body.matrix_world
# headband plane from the shell itself (the head is pitched, so world-up is wrong): front = the shell's front hairline
# (lowest shell point over the forehead, mid-face) raised 2.5 cm; back = the back of the shell at skull-centre height
SV = np.array([shell.matrix_world @ v.co for v in shell.data.vertices])
rel = SV - C; fr = SV[(rel @ fwd > 0.05) & (np.abs(rel @ side) < 0.03)]
hl = fr[np.argmin(fr[:, 2])] if len(fr) else C + fwd * 0.09 + np.array((0, 0, 0.06))
p_front = hl + np.array((0, 0, 0.022)) - fwd * 0.004
bk = SV[(rel @ fwd < -0.05) & (np.abs(rel @ side) < 0.03) & (np.abs(rel[:, 2] - 0.0) < 0.02)]
p_back = bk.mean(0) if len(bk) else C - fwd * 0.1
ax_fb = p_front - p_back; bn = np.cross(ax_fb, side); bn /= np.linalg.norm(bn)
if bn[2] < 0: bn = -bn
bplane_d = float(bn @ ((p_front + p_back) / 2))
rep['hairline_front'] = hl.round(3).tolist()
BAND_W = 0.038
def band_s(p): return p @ bn - bplane_d            # signed distance to band mid-plane (+ = above / crown side)
# ---------- shell: world bmesh, drop the forehead clump (faces in front of / below the band on the face side)
bm = bmesh.new(); bm.from_mesh(shell.data); bm.transform(shell.matrix_world); bm.normal_update()
dead = []
for f in bm.faces:
  c = np.array(f.calc_center_median()); r = c - C
  if r @ fwd > 0.02 and band_s(c) < -BAND_W * 0.45 and c[2] > C[2] - 0.09: dead.append(f)
  elif r @ fwd > -0.01 and band_s(c) < BAND_W * 0.5 + 0.035 and c[2] > C[2] - 0.02: dead.append(f)   # shell flakes in the strip above the band
bmesh.ops.delete(bm, geom=dead, context='FACES'); rep['shell_faces_dropped'] = len(dead)
bm.faces.ensure_lookup_table(); bm.normal_update()
stree = BVHTree.FromBMesh(bm)
def outward(p, n):
  ax = C.copy(); ax[2] = min(p[2], C[2]); r = p - ax
  return n if np.dot(n, r) >= 0 else -n
def body_clear(p, clr=0.003):
  q = Bi @ Vector(p); hit = btree.find_nearest(q)
  if hit[0] is None: return p
  loc, nor = Bw @ hit[0], (Bw.to_3x3() @ hit[1]).normalized(); d = (Vector(p) - loc)
  if d.dot(nor) < clr: return np.array(loc + nor * clr)
  return p
# ---------- seeds
faces = [f for f in bm.faces if f.calc_area() > 0]
cen = np.array([f.calc_center_median() for f in faces]); nor = np.array([f.normal for f in faces]); ar = np.array([f.calc_area() for f in faces])
nor = np.array([outward(c, n) for c, n in zip(cen, nor)])
ok = (nor[:, 2] > -0.35) & (cen[:, 2] > C[2] - 0.16)
ok &= ~(((cen - C) @ fwd > 0.03) & (np.array([band_s(c) for c in cen]) < -BAND_W * 0.4))   # not on the face side below the band
pr = ar * ok; pr /= pr.sum()
idx = rng.choice(len(faces), NC, p=pr)
# extra roots on the scalp just above the band (front half): the scan shell is far off the scalp there, so they grow on
# the skin itself and lie back over the crown (scalp_walk), puffing a little above the band
BVv = np.array([Bw @ v.co for v in body.data.vertices]); BVn = np.array([(Bw.to_3x3() @ v.normal).normalized() for v in body.data.vertices])
bsv = BVv @ bn - bplane_d
strip = (bsv > -BAND_W * 0.2) & (bsv < BAND_W * 0.5 + 0.05) & ((BVv - C) @ fwd > -0.03) & (BVn @ bn > -0.2)
SCALP = np.where(strip)[0]; rep['scalp_roots_pool'] = int(len(SCALP))
# ---------- clump spines (walk down the shell)
STEP = 0.004; G = np.array((0, 0, -1.0))
def walk(p0, depth, maxlen):
  pts = []; p = p0.copy(); L = 0.0; prev = None; down_seen = 0
  for _ in range(int(maxlen / STEP)):
    loc, n, fi, dist = stree.find_nearest(Vector(p))
    if loc is None or dist > 0.04: break
    loc = np.array(loc); n = outward(loc, np.array(n))
    q = loc + n * depth
    # under the band: pressed flat under it
    s = band_s(q)
    if abs(s) < BAND_W * 0.55 and (q - C) @ fwd > -0.14: q = loc - n * 0.006
    q = body_clear(q, 0.004)
    pts.append(q)
    r = loc - C; r[2] = 0; rn = np.linalg.norm(r); r = r / rn if rn > 1e-6 else r
    front_top = (loc - C) @ fwd > -0.02 and band_s(loc) > 0
    g = G + 0.35 * r + (-0.9 * fwd if front_top else 0)          # above the band: combed back, never over the band
    if (loc - C) @ fwd > 0.0 and abs(band_s(loc)) < BAND_W * 0.7 and len(pts) > 3: break   # front half: stop at the band
    d = g - (g @ n) * n; dn = np.linalg.norm(d)
    if dn < 0.15:
      if len(pts) < 3: d = -fwd - (-fwd @ n) * n; dn = np.linalg.norm(d)
      if dn < 0.15: break
    d /= dn
    if prev is not None: d = 0.6 * d + 0.4 * prev; d /= np.linalg.norm(d)
    if d[2] < -0.3: down_seen += 1
    if down_seen > 4 and d[2] > -0.05: break             # rounding the bottom rim: stop
    prev = d; p = loc + d * STEP; L += STEP
  return np.array(pts)
def scalp_walk(p0, n0, lift, maxlen):
  pts = []; p = p0 + n0 * lift
  for _ in range(int(maxlen / STEP)):
    hit = btree.find_nearest(Bi @ Vector(p))
    if hit[0] is None: break
    loc = np.array(Bw @ hit[0]); n = np.array((Bw.to_3x3() @ hit[1]).normalized()); q = loc + n * lift; pts.append(q)
    g = -fwd + 0.15 * bn; d = g - (g @ n) * n; dn = np.linalg.norm(d)
    if dn < 0.1: break
    p = loc + d / dn * STEP
  return np.array(pts)
def resample(P, step):
  if len(P) < 2: return P
  seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]
  t = np.arange(0, s[-1], step); return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)
def frames(P):
  T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
  N = np.zeros_like(P); ref = np.array((0, 0, 1.0)) if abs(T[0][2]) < 0.9 else fwd
  n = np.cross(T[0], ref); n /= np.linalg.norm(n); N[0] = n
  for i in range(1, len(P)):   # parallel transport
    n = n - (n @ T[i]) * T[i]; nn = np.linalg.norm(n); n = n / nn if nn > 1e-9 else N[i - 1]; N[i] = n
  B = np.cross(T, N); return T, N, B
curves = []; radii = []; cl_len = []; ncl = 0
NS = int(NC * 0.4) if len(SCALP) else 0; rep['scalp_clumps'] = NS
jobs = [('s', int(v)) for v in rng.choice(SCALP, NS)] if NS else []
for k, (kind, fi) in enumerate([('f', int(i)) for i in idx] + jobs):
  if kind == 's':
    S = scalp_walk(BVv[fi] + rng.normal(0, 0.002, 3), BVn[fi], float(rng.uniform(0.004, 0.016)), float(rng.uniform(0.05, 0.11)))
  else:
    f = faces[fi]
    vs = [np.array(v.co) for v in f.verts]; w = rng.dirichlet(np.ones(len(vs))); p0 = sum(wi * v for wi, v in zip(w, vs))
    depth = float(rng.uniform(-0.022, 0.005))
    maxlen = float(rng.uniform(0.10, 0.36))
    S = walk(p0, depth, maxlen)
    if len(S) >= 6 and rng.random() < 0.7:   # ends hang past the shell rim (the scan outline ends in a flat cut)
      d0 = S[-1] - S[-4]; d0 /= np.linalg.norm(d0) + 1e-9; ext = float(rng.uniform(0.01, 0.07)); q = S[-1].copy(); E = []
      for _ in range(int(ext / STEP)):
        d0 = d0 * 0.8 + G * 0.2; d0 /= np.linalg.norm(d0); q = body_clear(q + d0 * STEP, 0.004); E.append(q)
      if E: S = np.vstack([S, E])
  if len(S) < 6: continue
  S = resample(S, 0.0025)
  if len(S) < 8: continue
  # smooth spine
  for _ in range(3): S[1:-1] = 0.25 * S[:-2] + 0.5 * S[1:-1] + 0.25 * S[2:]
  T, N, B = frames(S); n = len(S); s = np.arange(n) * 0.0025; L = s[-1]
  R = rng.uniform(0.005, 0.011); pitch = rng.uniform(0.016, 0.028); ph = rng.uniform(0, 2 * np.pi)
  ramp = np.clip((s - 0.012) / 0.03, 0, 1)                                 # straighter at the root
  rad = R * ramp * (0.8 + 0.45 * s / max(L, 1e-3))                         # coil opens toward the tip
  ang = ph + 2 * np.pi * s / pitch * (1 + 0.08 * np.sin(s * 37 + ph))
  spine = S + (np.cos(ang)[:, None] * N + np.sin(ang)[:, None] * B) * rad[:, None]
  for _ in range(2): spine[1:-1] = 0.2 * spine[:-2] + 0.6 * spine[1:-1] + 0.2 * spine[2:]
  T2, N2, B2 = frames(spine); ncl += 1
  cw = rng.uniform(0.002, 0.0048)                                          # clump cross-section
  nf = int(NF * rng.uniform(0.7, 1.3))
  for j in range(nf):
    o = rng.normal(0, cw * 0.5, 2); fph = rng.uniform(0, 2 * np.pi)
    stray = rng.random() < 0.012
    jit = rng.normal(0, 1, (n, 2)) * 0.0009
    for _ in range(4): jit[1:-1] = 0.25 * jit[:-2] + 0.5 * jit[1:-1] + 0.25 * jit[2:]
    fr = 0.0012 * np.sin(s * 2 * np.pi / rng.uniform(0.004, 0.007) + fph)  # small kinks (frizz) on every fibre
    spread = 1 + 0.9 * (s / max(L, 1e-3)) ** 2                              # tips fan out
    if stray: spread = spread + 4 * np.clip((s - L * 0.3) / (L * 0.7 + 1e-3), 0, 1) * rng.uniform(0.6, 1.5)
    a = o[0] * spread + jit[:, 0] + fr; b = o[1] * spread + jit[:, 1] + fr * 0.6
    P = spine + a[:, None] * N2 + b[:, None] * B2
    cut = n - int(rng.uniform(0, 0.25) * n)                                # uneven fibre ends
    P = P[:max(cut, 4)][::2]                                               # 5 mm point spacing for the render curves
    curves.append(P); cl_len.append(L)
rep['clumps'] = ncl; rep['fibres'] = len(curves)
rep['len_p50_cm'] = round(float(np.median(cl_len)) * 100, 1)
# ---------- hair curves object
hc = bpy.data.hair_curves.new('ama_curls'); hc.add_curves([len(c) for c in curves])
allp = np.concatenate(curves).astype(np.float32); hc.position_data.foreach_set('vector', allp.ravel())
rad = np.concatenate([np.linspace(0.000045, 0.00002, len(c)) for c in curves]).astype(np.float32)
ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', rad)
ho = bpy.data.objects.new('ama_curls', hc); sc.collection.objects.link(ho)
rep['points'] = int(len(allp))
mh = bpy.data.materials.new('hair_fibre'); mh.use_nodes = True; nt = mh.node_tree; nt.nodes.clear()
hb = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); out = nt.nodes.new('ShaderNodeOutputMaterial')
hb.parametrization = 'MELANIN'
hb.inputs['Melanin'].default_value = 0.97; hb.inputs['Melanin Redness'].default_value = 0.35
hb.inputs['Roughness'].default_value = 0.42; hb.inputs['Radial Roughness'].default_value = 0.55; hb.inputs['Coat'].default_value = 0.08
rnd = nt.nodes.new('ShaderNodeHairInfo'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 0.94; mr.inputs[4].default_value = 0.995
nt.links.new(rnd.outputs['Random'], mr.inputs[0]); nt.links.new(mr.outputs[0], hb.inputs['Melanin'])
nt.links.new(hb.outputs[0], out.inputs[0]); hc.materials.append(mh)
# ---------- shell: inner volume, pulled in, dark matte
for _ in range(12): bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm.normal_update()
for v in bm.verts:
  v.co = Vector(body_clear(np.array(v.co) - np.array(outward(np.array(v.co), np.array(v.normal))) * 0.014, 0.002))
sh = bpy.data.meshes.new('ama_hair_under'); bm.to_mesh(sh); bm.free()
so = bpy.data.objects.new('ama_hair_under', sh); sc.collection.objects.link(so); bpy.data.objects.remove(shell, do_unlink=True)
ms_ = bpy.data.materials.new('hair_under'); ms_.use_nodes = True; pb = ms_.node_tree.nodes['Principled BSDF']
pb.inputs['Base Color'].default_value = (0.010, 0.008, 0.006, 1); pb.inputs['Roughness'].default_value = 1.0; pb.inputs['Specular IOR Level'].default_value = 0.0   # no glints off the under-layer
sh.materials.append(ms_)
# ---------- headband: ring on the shell, under the outer curls
ring = []; NA = 160
u_ax = fwd; v_ax = np.cross(bn, fwd); v_ax /= np.linalg.norm(v_ax)
cpl = C + bn * (bplane_d - bn @ C)
for i in range(NA):
  th = 2 * np.pi * i / NA; d = np.cos(th) * u_ax + np.sin(th) * v_ax
  row = []
  for h in np.linspace(-BAND_W / 2, BAND_W / 2, 7):
    o = cpl + bn * h; best = None
    hit = stree.ray_cast(Vector(o + d * 0.3), Vector(-d))           # outer shell surface from outside
    hb_ = btree.ray_cast(Bi @ Vector(o + d * 0.3), Bi.to_3x3() @ Vector(-d))
    rs = 0.0
    if hb_[0] is not None: rs = (np.array(Bw @ hb_[0]) - o) @ d
    r = rs + 0.008
    if hit[0] is not None:
      rh = (np.array(hit[0]) - o) @ d; r = max(rs + 0.006, min(rh - 0.002, rs + 0.03))
    row.append(o + d * r)
  ring.append(row)
ring = np.array(ring)
for _ in range(6): ring = 0.25 * np.roll(ring, 1, 0) + 0.5 * ring + 0.25 * np.roll(ring, -1, 0)   # smooth around
# creases: small waves across the width
for i in range(NA):
  for j in range(ring.shape[1]):
    th = 2 * np.pi * i / NA; d = np.cos(th) * u_ax + np.sin(th) * v_ax
    ring[i, j] += d * (0.0016 * np.sin(th * 17 + j * 0.7 + 0.8 * np.sin(th * 5)) * (1 - abs(j - 3) / 4) + 0.0007 * np.sin(th * 41 + j))   # gathered folds
for j in (0, ring.shape[1] - 1):   # edges tucked 1.5 mm in: a soft cloth edge, not a hoop
  cv_ = ring[:, j] - cpl; cv_ -= np.outer(cv_ @ bn, bn); ring[:, j] -= cv_ / np.linalg.norm(cv_, axis=1, keepdims=True) * 0.0015
bmb = bmesh.new(); uv = bmb.loops.layers.uv.new()
V = [[bmb.verts.new(ring[i, j]) for j in range(ring.shape[1])] for i in range(NA)]
for i in range(NA):
  for j in range(ring.shape[1] - 1):
    f = bmb.faces.new((V[i][j], V[(i + 1) % NA][j], V[(i + 1) % NA][j + 1], V[i][j + 1]))
    for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / NA * 14, b / (ring.shape[1] - 1))
# knot: a few lumps high on her left (+side) and two tails
kc = cpl + v_ax * (np.sign(v_ax @ side) * 0.0) + bn * 0.0
ki = int(np.argmax(ring[:, 3] @ (side * -1 + fwd * 0.2 + np.array((0, 0, 0.6)))))
kp = ring[ki, 3]; kdir = kp - C; kdir /= np.linalg.norm(kdir)
from mathutils import Matrix
_kq = Vector(tuple(kdir)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
_kn = bmesh.ops.create_icosphere(bmb, subdivisions=3, radius=1.0, matrix=Matrix.Translation(Vector(kp + kdir * 0.004)) @ _kq @ Matrix.Diagonal((0.016, 0.012, 0.008, 1)))
for v in _kn['verts']: v.co += Vector(tuple(rng.normal(0, 0.0012, 3)))   # crumpled cloth, not a ball
for sgn in (-1, 1):
  t0 = kp + kdir * 0.01; td = (kdir * 0.4 + np.array((0, 0, -1.0)) + sgn * fwd * 0.5); td /= np.linalg.norm(td)
  wv = np.cross(td, kdir); wv /= np.linalg.norm(wv); prevv = None
  for k in range(8):
    c = t0 + td * 0.006 * k + kdir * 0.003 * math.sin(k * 1.3 + sgn)
    tw = 0.35 * k * sgn; wk = wv * math.cos(tw) + kdir * math.sin(tw) * 0.5
    w_ = 0.009 * (1 + 0.25 * math.sin(k * 1.1)) * (1 - k / 12)
    a, b = bmb.verts.new(c - wk * w_), bmb.verts.new(c + wk * w_)
    if prevv:
      f = bmb.faces.new((prevv[0], a, b, prevv[1]))
      for l, uvv in zip(f.loops, ((0.1 * (k - 1), 0), (0.1 * k, 0), (0.1 * k, 1), (0.1 * (k - 1), 1))): l[uv].uv = uvv
    prevv = (a, b)
bm_me = bpy.data.meshes.new('headband'); bmb.to_mesh(bm_me); bmb.free()
bo = bpy.data.objects.new('headband', bm_me); sc.collection.objects.link(bo)
sm = bo.modifiers.new('t', 'SOLIDIFY'); sm.thickness = 0.0016; sm.offset = 1
ss = bo.modifiers.new('s', 'SUBSURF'); ss.levels = 1; ss.render_levels = 2
for p in bm_me.polygons: p.use_smooth = True
mb = bpy.data.materials.new('band_cotton'); mb.use_nodes = True; nt = mb.node_tree; P = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
nt.links.new(tc.outputs['UV'], mp.inputs[0])
# indigo diamond rows on ochre (original print): |frac(u*a)-.5|+|frac(v*b)-.5| < r
sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(mp.outputs[0], sep.inputs[0])
def mathn(op, a, b=None):
  m = nt.nodes.new('ShaderNodeMath'); m.operation = op
  for k, x in enumerate((a, b)):
    if x is None: continue
    if isinstance(x, (int, float)): m.inputs[k].default_value = x
    else: nt.links.new(x, m.inputs[k])
  return m.outputs[0]
du = mathn('ABSOLUTE', mathn('SUBTRACT', mathn('FRACT', mathn('MULTIPLY', sep.outputs[0], 3.0)), 0.5))
dv = mathn('ABSOLUTE', mathn('SUBTRACT', mathn('FRACT', mathn('MULTIPLY', sep.outputs[1], 2.0)), 0.5))
dia = mathn('LESS_THAN', mathn('ADD', du, dv), 0.28)
ring2 = mathn('LESS_THAN', mathn('ADD', du, dv), 0.14)
mixm = mathn('SUBTRACT', dia, ring2)
mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['A'].default_value = (0.42, 0.22, 0.06, 1); mix.inputs['B'].default_value = (0.04, 0.05, 0.13, 1)
nt.links.new(mixm, mix.inputs['Factor'])
# weave: fine noise darkening + thread bump
wn = nt.nodes.new('ShaderNodeTexWave'); wn.inputs['Scale'].default_value = 900; wn.wave_type = 'BANDS'
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60
m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 0.35
nt.links.new(mix.outputs['Result'], m2.inputs['A']); nt.links.new(nz.outputs['Color'], m2.inputs['B'])
nt.links.new(m2.outputs['Result'], P.inputs['Base Color'])
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.0003
nt.links.new(wn.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], P.inputs['Normal'])
P.inputs['Roughness'].default_value = 0.9; P.inputs['Sheen Weight'].default_value = 0.4
bm_me.materials.append(mb)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
print('CURL_FIBERS', OUT, json.dumps(rep))
