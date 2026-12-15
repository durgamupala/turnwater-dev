# Sandals for the W figure (Duet, 15 Dec, CPU, flag FEET_SANDAL). Ama's W render stands bare and flat-footed while her
# real scan wears sandals: bare MakeHuman feet with a rounded underside touch the ground at a few points and read as a
# mannequin placed on the grass. Footwear also gives the eye the scale and weight cues a photo has.
# Design (ours, for an early-era Veyra village): a plaited-fibre sole 10 mm thick with a rounded edge, a broad hide band
# across the forefoot, a narrower one over the instep, a hide collar round the ankle and a heel strap joining the
# collar to the back of the sole. Every part is laid on THIS body's foot: the sole outline is the foot's own ground
# print grown 5 mm, each band follows the foot's own section at its place along the foot (2 mm off the skin, ends
# tucked down to the sole), so it fits any body in the cast. The foot's underside is pressed flat onto the sole top so
# the weight reads as resting on it. Parts are skinned with the weights of the nearest skin (they move with the foot).
#   blender -b -P sandal.py -- IN_W.glb OUT.glb [--sole-mm 10]
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, kdtree
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
SOLE = float(opt('--sole-mm', os.environ.get('SANDAL_SOLE_MM', '10'))) / 1000; IN, OUT = A[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
body = max((o for o in ms if any(m and m.name.lower().startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices))
arm = body.find_armature() or next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me = body.data; Bw = body.matrix_world; Bi = Bw.inverted()
names = [g.name for g in body.vertex_groups]; gi = {n: i for i, n in enumerate(names)}
skin_mi = {i for i, m in enumerate(me.materials) if m and m.name.lower().startswith('skin')}
skin = np.zeros(len(me.vertices), bool)
for p in me.polygons:
  if p.material_index in skin_mi: skin[list(p.vertices)] = True
P = np.array([(Bw @ v.co)[:] for v in me.vertices])
NW = np.array([(Bw.to_3x3() @ v.normal).normalized()[:] for v in me.vertices])
def wv(v, nm): return next((g.weight for g in v.groups if g.group == gi.get(nm, -1)), 0.0)
Bn = arm.data.bones; Mw = arm.matrix_world; J = lambda n: np.array((Mw @ Bn[n].head_local)[:])
def skin_n(pts, msk, r=0.006):   # mean skin normal near each point (the foot's own surface), for laying a strap flat on it
  Q = P[msk]; Nq = NW[msk]; out = []
  for q in pts:
    d = np.linalg.norm(Q - q, axis=1); w = np.exp(-(d / r) ** 2); w[d > 3 * r] = 0
    n = (Nq * w[:, None]).sum(0) if w.sum() > 1e-6 else Nq[np.argmin(d)]; out.append(n / max(1e-9, np.linalg.norm(n)))
  return np.array(out)
def hull2(Q):
  Q = np.unique(np.round(Q, 6), axis=0); Q = Q[np.lexsort((Q[:, 1], Q[:, 0]))]
  cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo, up = [], []
  for p in Q:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in Q[::-1]:
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return np.array(lo[:-1] + up[:-1])
def ring(H, n, grow):   # hull -> n points by angle round its centre, grown outward, radii smoothed
  c = H.mean(0); ang = np.linspace(-np.pi, np.pi, n, endpoint=False); r = np.zeros(n)
  for k, t in enumerate(ang):
    d = np.array((math.cos(t), math.sin(t))); best = 0
    for i in range(len(H)):   # ray-segment
      a, b = H[i] - c, H[(i + 1) % len(H)] - c; M = np.array([d, a - b]).T
      if abs(np.linalg.det(M)) < 1e-12: continue
      s, w = np.linalg.solve(M, a)
      if s > 0 and -1e-6 <= w <= 1 + 1e-6: best = max(best, s)
    r[k] = best
  for _ in range(3): r = 0.25 * np.roll(r, 1) + 0.5 * r + 0.25 * np.roll(r, -1)
  return c + (r + grow)[:, None] * np.stack([np.cos(ang), np.sin(ang)], 1)
bm = bmesh.new(); rep = {}
def quad_strip(rows, closed):   # rows: list of lists of Vector (same length): bridge consecutive rows
  vs = [[bm.verts.new(p) for p in r] for r in rows]
  n = len(rows[0])
  for a, b in zip(vs, vs[1:]):
    for i in range(n if closed else n - 1):
      j = (i + 1) % n
      try: bm.faces.new((a[i], a[j], b[j], b[i]))
      except ValueError: pass
  return vs
def ribbon(path, side, width, thick, closed, mat, out_=None, smooth=3):   # path: (m,3) centre line on the skin; side: (m,3) unit across; out = normal
  path = np.asarray(path, float); side = np.asarray(side, float); m = len(path)
  for _ in range(smooth):   # smooth the line (hull sections are polygons): keep the ends of an open strap where they are
    sm_ = 0.25 * np.roll(path, 1, 0) + 0.5 * path + 0.25 * np.roll(path, -1, 0)
    if not closed: sm_[0], sm_[-1] = path[0], path[-1]
    path = sm_
  tan = np.gradient(path, axis=0) if not closed else (np.roll(path, -1, 0) - np.roll(path, 1, 0))
  out = np.cross(tan, side); out /= np.maximum(1e-9, np.linalg.norm(out, axis=1, keepdims=True))
  # outward = away from the centre of the path's own body section
  ctr = path.mean(0); flip = ((path - ctr) * out).sum(1) < 0; out[flip] *= -1
  if out_ is not None:   # a frame given by the skin (bands laid on the foot, the toe cord): side follows the surface
    out = np.asarray(out_, float); side = side - (side * out).sum(1, keepdims=True) * out; side /= np.maximum(1e-9, np.linalg.norm(side, axis=1, keepdims=True))
  # rounded cross-section (a flat oval: leather or cord edges are never sharp; the square one read blocky, 15 Dec)
  NS = 8; vs = []
  for k in range(NS):
    th = 2 * math.pi * k / NS; cs, sn = math.cos(th), math.sin(th)
    vs.append([bm.verts.new(Vector(path[i] + side[i] * width * 0.5 * cs + out[i] * thick * 0.5 * (1 + sn))) for i in range(m)])
  for k in range(NS):
    a, b = vs[k], vs[(k + 1) % NS]
    for i in range(m if closed else m - 1):
      j = (i + 1) % m
      try: f = bm.faces.new((a[i], b[i], b[j], a[j])); f.material_index = mat
      except ValueError: pass
  if not closed:
    for i in (0, m - 1):
      try: f = bm.faces.new([vs[k][i] for k in range(NS)]); f.material_index = mat
      except ValueError: pass
AXES = {}
for sd, s in (('l', 1), ('r', -1)):
  if 'foot_' + sd not in Bn or 'ball_' + sd not in Bn: continue
  fw = np.array([wv(v, 'foot_' + sd) + wv(v, 'ball_' + sd) for v in me.vertices]); foot = skin & (fw > 0.4)
  if foot.sum() < 50: continue
  F = P[foot]; z0 = float(F[:, 2].min())
  ax = J('ball_' + sd) - J('foot_' + sd); ax[2] = 0; ax /= np.linalg.norm(ax); lat = np.cross(ax, (0, 0, 1)) * -1
  AXES[sd] = (ax.copy(), J('foot_' + sd), J('ball_' + sd))
  if lat[0] * s < 0: lat = -lat
  o = F.mean(0); o[2] = z0
  uv = lambda Q: np.stack([(Q - o) @ ax, (Q - o) @ lat], 1)
  U = uv(F); heel, toe = float(U[:, 0].min()), float(U[:, 0].max()); L = toe - heel
  # 1) sole: the foot's ground print (skin within 25 mm of the floor) grown 5 mm, rounded edge
  low = F[:, 2] < z0 + 0.025; R2 = ring(hull2(uv(F[low])), 72, 0.005)
  w3 = lambda q, z: Vector(o + ax * q[0] + lat * q[1] + np.array((0, 0, z - o[2])))
  c2 = R2.mean(0); rows = []
  for (g, z) in ((-0.0015, z0 + 0.0005), (0.0, z0 - SOLE * 0.25), (0.0, z0 - SOLE * 0.75), (-0.0015, z0 - SOLE)):
    rows.append([w3(c2 + (q - c2) * (1 + g / max(1e-6, np.linalg.norm(q - c2))), z) for q in R2])
  vs = quad_strip(rows, True)
  for f in bm.faces: f.material_index = f.material_index
  ct = bm.verts.new(w3(c2, z0 + 0.0005)); cb = bm.verts.new(w3(c2, z0 - SOLE))
  n = len(R2)
  for i in range(n):
    j = (i + 1) % n; bm.faces.new((ct, vs[0][j], vs[0][i])); bm.faces.new((cb, vs[3][i], vs[3][j]))
  for f in bm.faces:
    if not hasattr(f, '_tag'): pass
  sole_faces = len(bm.faces)
  # 2) bands across the foot: the foot's own section at u, 2 mm off the skin, down to the sole top at both ends
  def band(frac, width, thick=0.0025):
    u0 = heel + frac * L; sel = foot & (np.abs(((P - o) @ ax) - u0) < 0.006)
    if sel.sum() < 6: return 0
    Q = np.stack([(P[sel] - o) @ lat, P[sel, 2] - z0], 1); H = hull2(Q); Rr = ring(H, 64, 0.0012)
    up_ = Rr[:, 1] > Rr[:, 1].min() + 0.006; idx = np.where(up_)[0]   # the arc over the top; the bottom run stays under the sole
    if len(idx) < 4: return 0
    # the arc above the floor, in order: rotate so it starts after the lowest gap
    k0 = next(i for i in range(len(Rr)) if up_[i] and not up_[i - 1]); order = [(k0 + i) % len(Rr) for i in range(len(Rr))]; arc = [i for i in order if up_[i]]
    arc = [i for i in arc]
    pts = [Rr[arc[0]] * (1, 0) + (0, 0.0005)] + [Rr[i] for i in arc] + [Rr[arc[-1]] * (1, 0) + (0, 0.0005)]
    path = np.array([o + ax * u0 + lat * q[0] + np.array((0, 0, q[1])) for q in pts]); side = np.tile(ax, (len(path), 1))
    # lay the band on the skin: its face follows the foot's own normal (the instep slopes up to the ankle; a band held
    # square to the foot's axis stood off it like a plank, 15 Dec); the tucked ends keep the outward sideways normal
    nn = skin_n(path, foot); outw = np.array([lat * np.sign((p_ - o) @ lat) for p_ in path]); low_ = path[:, 2] < z0 + 0.004
    nn[low_] = outw[low_]; ribbon(path, side, width, thick, False, 1, out_=nn); return len(path)
  rep['band_fore_' + sd] = band(0.70, 0.022, 0.003); rep['band_instep_' + sd] = band(0.47, 0.014, 0.003)
  # toe thong: a round cord from the sole up through the gap between the big toe and the second toe (the gap is the
  # lowest run of the toe tops on the inner half), then over the top of the foot to the forefoot band, on the skin
  # the toes carry toe-bone weights, not foot/ball: take all skin of this foot below the ankle, ahead of the heel
  Jf = J('foot_' + sd); feet = skin & (np.linalg.norm(P[:, :2] - Jf[:2], axis=1) < 0.26) & (P[:, 2] < Jf[2]) & (((P - o) @ ax) > heel - 0.01) & (((P - o) @ lat) * 1 > -0.08) & (np.abs((P - o) @ lat) < 0.08)
  tz = feet & (np.abs(((P - o) @ ax) - (heel + 0.86 * L)) < 0.010)
  if tz.sum() >= 6:
    vv = (P[tz] - o) @ lat; zz = P[tz, 2]; lo_, hi_ = float(vv.min()), float(vv.max()); W_ = hi_ - lo_
    bins = np.linspace(lo_ + 0.18 * W_, lo_ + 0.5 * W_, 12); tops = [zz[np.abs(vv - c_) < 0.002].max() if (np.abs(vv - c_) < 0.002).any() else 9 for c_ in bins]
    vg = float(bins[int(np.argmin(tops))]); zg = float(min(tops)) if min(tops) < 9 else z0 + 0.015
    fb = foot & (np.abs(((P - o) @ ax) - (heel + 0.70 * L)) < 0.006); vb = float(np.median((P[fb] - o) @ lat)) if fb.any() else vg
    def top(f_, v_):
      q = o + ax * (heel + f_ * L) + lat * v_; d = np.linalg.norm((P[feet] - q)[:, :2], axis=1); m_ = d < 0.004
      return float(P[feet][m_, 2].max()) if m_.any() else zg
    pts = [o + ax * (heel + 0.865 * L) + lat * vg + np.array((0, 0, z_)) for z_ in np.linspace(0.001, max(0.004, zg - z0 - 0.002), 4)]
    for f_ in np.linspace(0.85, 0.70, 12):
      t_ = (0.85 - f_) / 0.15; v_ = vg + (vb - vg) * (t_ ** 1.5); pts.append(o + ax * (heel + f_ * L) + lat * v_ + np.array((0, 0, top(f_, v_) - z0 + 0.0015)))
    path = np.array(pts); nn = skin_n(path, feet); nn[:4] = np.tile(ax, (4, 1))
    ribbon(path, np.tile(lat, (len(path), 1)), 0.0045, 0.0042, False, 1, out_=nn, smooth=2); rep['toe_thong_' + sd] = len(path); rep['toe_gap_mm_' + sd] = round((zg - z0) * 1000, 1)
  # 3) ankle collar: the leg's section just above the ankle bones, closed
  Ja = J('foot_' + sd); zc = Ja[2] + 0.035
  leg = skin & (np.abs(P[:, 2] - zc) < 0.005) & (np.linalg.norm(P[:, :2] - Ja[:2], axis=1) < 0.09)
  if leg.sum() >= 8:
    Rr = ring(hull2(P[leg][:, :2]), 64, 0.002); path = np.array([(q[0], q[1], zc) for q in Rr]); side = np.tile((0, 0, 1.0), (len(path), 1))
    ribbon(path, side, 0.014, 0.0025, True, 1); rep['collar_' + sd] = len(path)
    # 4) heel strap: back of the heel from the sole up to the collar, 2 mm off the skin
    pts = []
    for z in np.linspace(z0 + 0.001, zc, 14):
      sl = skin & (np.abs(P[:, 2] - z) < 0.004) & (np.abs((P - o) @ lat) < 0.008) & (np.linalg.norm(P[:, :2] - Ja[:2], axis=1) < 0.12)
      if sl.any(): q = P[sl][np.argmin((P[sl] - o) @ ax)]; pts.append(q - ax * 0.002)
    if len(pts) >= 4:
      path = np.array(pts); ribbon(path, np.tile(lat, (len(path), 1)), 0.014, 0.0025, False, 1); rep['heel_strap_' + sd] = len(path)
  # 5) press the foot's underside flat onto the sole top (the rounded MakeHuman sole touched at a few points)
  # underside within 4 mm goes onto the sole top; 4 to 10 mm eases down to meet it (a rounded heel left a 4 mm sliver
  # of light under the heel's edge, 15 Dec)
  flat = foot & (P[:, 2] < z0 + 0.010); rep['flattened_' + sd] = int(flat.sum())
  sl_ = me.shape_keys.key_blocks if me.shape_keys else []
  for i in np.where(flat)[0]:
    v = me.vertices[i]; w = Bw @ v.co; h = w.z - z0; h2 = 0.0008 if h < 0.004 else 0.0008 + (h - 0.004) * (0.0092 / 0.006)
    dz = (z0 + h2) - w.z; v.co = Bi @ Vector((w.x, w.y, z0 + h2))
    for kb in sl_: kb.data[i].co.z += dz / max(1e-9, Bw.to_scale()[2])
  rep['sole_mm'] = SOLE * 1000; rep['foot_len_mm_' + sd] = round(L * 1000)
# mesh + materials + weights from the nearest skin
sm = bpy.data.meshes.new('sandals'); bm.normal_update(); bm.to_mesh(sm); bm.free()
ob = bpy.data.objects.new('sandals', sm); bpy.context.scene.collection.objects.link(ob)
def mat(nm, col, rough, grain):
  m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Roughness'].default_value = rough
  if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.3
  S = 256; rng = np.random.default_rng(len(nm)); n = rng.standard_normal((S, S))
  for _ in range(2): n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1) + np.roll(n, -1, 0) + np.roll(n, -1, 1)) / 5
  if grain == 'plait':   # plaited fibre: diagonal over-under cords
    y, x = np.mgrid[0:S, 0:S] / S * 16 * np.pi; n = 0.6 * np.sin(x + y) * np.sign(np.sin((x - y) / 2)) + 0.4 * n / n.std()
  im = bpy.data.images.new(nm + '_alb', S, S); c = np.array(col)
  px = np.ones((S, S, 4), np.float32); px[..., :3] = np.clip(c * (1 + 0.18 * n[..., None] / (np.abs(n).max() + 1e-6)), 0, 1); im.pixels.foreach_set(px.ravel()); im.pack()
  t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); return m
ob.data.materials.append(mat('sandal_sole_fibre', (0.47, 0.37, 0.24), 0.9, 'plait'))   # sRGB colours
ob.data.materials.append(mat('sandal_hide', (0.36, 0.22, 0.13), 0.7, 'grain'))
uvl = sm.uv_layers.new(name='UVMap')
for p in sm.polygons:
  for li in p.loop_indices:
    co = sm.vertices[sm.loops[li].vertex_index].co; uvl.data[li].uv = (co.x * 12 + co.z * 6, co.y * 12 + co.z * 6)
kd = kdtree.KDTree(int(skin.sum())); ids = np.where(skin)[0]
for k, i in enumerate(ids): kd.insert(Vector(P[i]), k)
kd.balance()
for n_ in names: ob.vertex_groups.new(name=n_)
sole_v = {vi for p_ in sm.polygons if p_.material_index == 0 for vi in p_.vertices}
BLEND = 0.012   # the sole hinges at the ball: foot bone behind it, ball (toe) bone ahead, a 24 mm blend across it
for v in sm.vertices:
  if v.index in sole_v and AXES:
    # the sole is stiff: weighting it from the nearest skin vertex (heel skin carries some calf weight, the toes their
    # own toe bones) left it on the ground when the heel lifted, a gap under the free foot's heel (15 Dec)
    sd = min(AXES, key=lambda k_: np.linalg.norm(np.array(v.co[:2]) - AXES[k_][1][:2]))
    ax, jf, jb = AXES[sd]; t = float(np.clip(((np.array(v.co) - jb) @ ax + BLEND) / (2 * BLEND), 0, 1))
    if 'foot_' + sd in gi and 1 - t > 1e-3: ob.vertex_groups['foot_' + sd].add([v.index], 1 - t, 'REPLACE')
    if 'ball_' + sd in gi and t > 1e-3: ob.vertex_groups['ball_' + sd].add([v.index], t, 'REPLACE')
    rep['sole_rigid_verts'] = rep.get('sole_rigid_verts', 0) + 1; continue
  _, k, _ = kd.find(v.co); src = me.vertices[int(ids[k])]
  for g in src.groups: ob.vertex_groups[g.group].add([v.index], g.weight, 'REPLACE')
ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted(); md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
rep['sandal_verts'] = len(sm.vertices); rep['sandal_faces'] = len(sm.polygons)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_image_format='AUTO')
print('SANDAL', OUT, json.dumps(rep))
