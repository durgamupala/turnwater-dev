# Put a hi-res head (heads.py: TRELLIS.2 on an img2img portrait of the same concept) on a rigged image-to-3D person.
#   blender -b -P graft.py -- BODY_bl.glb HEAD.glb OUT_bl.glb [report.json]
# Similarity ICP (scale+rotation+shift) of the head mesh's upper part onto the body's Head-weighted surface (4 yaw starts),
# cut both at a plane under the jaw with an overlap, body hair/head that the new head covers removed, head skinned by
# Data Transfer from the original body (nearest face, interpolated), head colour matched to the body neck, one mesh out.
import bpy, sys, os, json, math, bmesh
import numpy as np
from mathutils import Vector, Matrix
from scipy.spatial import cKDTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, HEAD, OUT = A[:3]; REP = A[3] if len(A) > 3 else OUT + '.json'
OVL = float(os.environ.get('GRAFT_OVERLAP', '0.035')); CUT = float(os.environ.get('GRAFT_CUT', '0.035'))
bpy.ops.wm.read_factory_settings(use_empty=True)
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=BODY)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
ms = [o for o in bpy.data.objects if o.type == 'MESH']
for o in ms:
  if len(o.data.vertices) < 200: bpy.data.objects.remove(o, do_unlink=True)
body = max([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
def wco(o): 
  M = o.matrix_world; return np.array([M @ v.co for v in o.data.vertices])
BV = wco(body)
gi = {g.name: g.index for g in body.vertex_groups}
def wgt(name):
  w = np.zeros(len(BV)); k = gi.get(name)
  if k is None: return w
  for v in body.data.vertices:
    for g in v.groups:
      if g.group == k: w[v.index] = g.weight
  return w
wH = wgt('Head'); wN = wgt('neck_01')
hb = arm.data.bones['Head']; neck_z = (arm.matrix_world @ hb.head_local).z
HP = BV[wH > 0.25]; top = HP[:, 2].max(); hspan = top - neck_z
hc = np.array([np.median(HP[:, 0]), np.median(HP[:, 1]), 0])
# head mesh
b1 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=HEAD)
hm = [o for o in bpy.data.objects if o not in b1 and o.type == 'MESH' and len(o.data.vertices) >= 200]
harm = [o for o in bpy.data.objects if o not in b1 and o.type == 'ARMATURE']
for o in [o for o in bpy.data.objects if o not in b1 and o.type == 'MESH' and len(o.data.vertices) < 200]: bpy.data.objects.remove(o, do_unlink=True)
if harm:   # head from a RIGGED figure (e.g. a scan-first person): rest pose, keep only its Head + neck_01 weighted part
  for pb in harm[0].pose.bones: pb.matrix_basis.identity()
  bpy.context.view_layer.update()
  HW = float(os.environ.get('GRAFT_RIG_HEADW', '0.5'))
  for o in list(hm):
    ks = [o.vertex_groups[n].index for n in ('Head', 'neck_01') if n in o.vertex_groups]
    keep = set(v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in ks) > HW)
    if not keep: hm.remove(o); bpy.data.objects.remove(o, do_unlink=True); continue
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev)
    me.transform(o.matrix_world); o.modifiers.clear(); o.parent = None; o.matrix_world = Matrix.Identity(4); o.data = me
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context='VERTS'); bm.to_mesh(o.data); bm.free()
  HB_RIG = np.array(harm[0].matrix_world @ harm[0].data.bones['Head'].head_local)
  for a_ in harm: bpy.data.objects.remove(a_, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in hm: o.select_set(True)
bpy.context.view_layer.objects.active = hm[0]
if len(hm) > 1: bpy.ops.object.join()
head = bpy.context.view_layer.objects.active; head.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
HV = wco(head)
# neck of the head mesh: narrowest horizontal slice in its upper 75%
z0, z1 = HV[:, 2].min(), HV[:, 2].max(); zs = np.linspace(z1 - 0.2 * (z1 - z0), z1 - 0.75 * (z1 - z0), 40)
wid = [np.ptp(HV[np.abs(HV[:, 2] - z) < (z1 - z0) / 80][:, 0]) if (np.abs(HV[:, 2] - z) < (z1 - z0) / 80).sum() > 10 else 9 for z in zs]
hz_neck = zs[int(np.argmin(wid))]
# the head bone's head sits at the skull base, a bit above the narrowest neck: scale on top->skull base ~ top->narrow*0.9
def crad(V, topz, unit):   # mean radius of horizontal slices 4/6/8 cm (in body units) under the crown
  r = []
  for dz in (0.04, 0.06, 0.08):
    sl = V[np.abs(V[:, 2] - (topz - dz * unit)) < 0.006 * unit]
    if len(sl) > 8: r.append(np.mean(np.linalg.norm(sl[:, :2] - sl[:, :2].mean(0), axis=1)))
  return np.mean(r) if r else None
rb = crad(HP, top, 1.0); s0 = hspan / max(1e-6, (z1 - hz_neck) * 0.92)
if harm: s0 = 1.0   # rigged figure: already metres on the same skeleton; ICP refines within +-15%
else:
  for _ in range(8):
    rh = crad(HV, z1, 1.0 / s0)
    if rb and rh: s0 = rb / rh
def sim(P, Q):   # Umeyama similarity P->Q
  mp, mq = P.mean(0), Q.mean(0); X, Y = P - mp, Q - mq
  U, S, Vt = np.linalg.svd(Y.T @ X / len(P)); D = np.eye(3)
  if np.linalg.det(U @ Vt) < 0: D[2, 2] = -1
  R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / (X ** 2).sum(1).mean(); t = mq - s * R @ mp
  return s, R, t
tgt = BV[(wH > 0.25)]; T = cKDTree(tgt)
src_all = HV[HV[:, 2] > hz_neck]; src = src_all[np.random.default_rng(0).choice(len(src_all), min(6000, len(src_all)), replace=False)]
if os.environ.get('GRAFT_DUMP'): np.savez(os.environ['GRAFT_DUMP'], src=src, tgt=tgt, s0=s0, hc=hc, top=top, z1=z1)
best = None
for yaw in (0, 90, 180, 270):
  c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); R = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]]) * s0
  hcen = np.array([np.median(src[:, 0]), np.median(src[:, 1]), z1])
  t = np.array([hc[0], hc[1], top]) - R @ hcen
  s, Rr = s0, R / s0
  for it in range(50):
    P = (s * (Rr @ src.T)).T + t
    d2, j2 = cKDTree(P).query(tgt); keep = d2 < max(0.004, np.quantile(d2, 0.9))
    Ps, Qs = src[j2[keep]], tgt[keep]
    s1, Rr, t = sim(Ps, Qs)
    s = float(np.clip(s1, s0 * 0.85, s0 * 1.15)); t = Qs.mean(0) - s * Rr @ Ps.mean(0)
  P = (s * (Rr @ src.T)).T + t; err = float(np.mean(cKDTree(P).query(tgt)[0]))
  if best is None or err < best[0]: best = (err, yaw, s, Rr, t)
err, yaw, s, Rr, t = best
if os.environ.get('GRAFT_FRAME') == '1' and not harm:
  # 20 Dec (heads.py --crops): the head photo is headshot.py's front ortho frame of THIS body, so the head mesh spans the
  # same box: crown ~ body top, bottom edge = top - 0.97 * side (side = (top - Head joint z) * 2.6 + 0.06). Scale and
  # place from that frame (ICP on big hair vs clay hair put the face low and cut the chin open); keep ICP's best yaw.
  hbz = (arm.matrix_world @ hb.head_local)
  side = (top - hbz.z) * 2.6 + 0.06; bot = top - 0.97 * side
  zmin, zmax = HV[:, 2].min(), HV[:, 2].max(); s = (top - bot) / max(1e-6, zmax - zmin)
  c_, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); Rr = np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]])
  up = HV[HV[:, 2] > zmax - 0.35 * (zmax - zmin)]; hcen = np.array([np.median(up[:, 0]), np.median(up[:, 1]), zmin])
  t = np.array([hc[0], hc[1], bot]) - s * Rr @ hcen
  err = float(np.mean(cKDTree((s * (Rr @ src.T)).T + t).query(tgt)[0]))
if harm:   # same skeleton, same facing: put its Head joint on ours, no turn, no scale (ICP on unlike hair picks wrong yaws)
  s, Rr, yaw = 1.0, np.eye(3), 0; t = np.array(arm.matrix_world @ hb.head_local) - HB_RIG
  err = float(np.mean(cKDTree((s * (Rr @ src.T)).T + t).query(tgt)[0]))
M = Matrix.Translation(Vector(t)) @ Matrix(np.vstack([np.hstack([s * Rr, np.zeros((3, 1))]), [0, 0, 0, 1]]).tolist())
head.matrix_world = M; bpy.context.view_layer.objects.active = head; head.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
HV = wco(head)
# cut plane under the jaw: the body's chin level ~ neck joint - CUT
zc = neck_z - CUT
# keep a copy of the body for weight transfer
src_body = body.copy(); src_body.data = body.data.copy(); bpy.context.collection.objects.link(src_body)
# body: drop everything above zc, and body points the new head covers (long hair behind the neck: within 1.5 cm of the head
# surface and above zc - 0.25)
HT = cKDTree(HV); dh, _ = HT.query(BV)
kill_b = (BV[:, 2] > zc) | ((dh < 0.015) & (BV[:, 2] > zc - 0.25) & (wH + wN > 0.3))
bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[v for v in bm.verts if kill_b[v.index]], context='VERTS'); bm.to_mesh(body.data); bm.free()
# head: drop below zc - OVL (keep an overlap that tucks into the body's neck)
bm = bmesh.new(); bm.from_mesh(head.data); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[v for v in bm.verts if HV[v.index, 2] < zc - OVL], context='VERTS'); bm.to_mesh(head.data); bm.free()
# overlap ring: pull the head's lowest band 4 mm inside the body neck so the body skin shows over the join, not a lip
BT = cKDTree(wco(src_body)); HV = wco(head)
low = HV[:, 2] < zc; 
if low.any():
  # move along the horizontal direction to the neck axis
  ax = np.array([np.median(BV[(np.abs(BV[:, 2] - zc) < 0.02)][:, 0]), np.median(BV[(np.abs(BV[:, 2] - zc) < 0.02)][:, 1])])
  for v in head.data.vertices:
    if low[v.index]:
      p = HV[v.index]; d = p[:2] - ax; n = np.linalg.norm(d)
      if n > 1e-4: f = (zc - p[2]) / OVL; v.co.x -= d[0] / n * 0.006 * f; v.co.y -= d[1] / n * 0.006 * f
# colour match: head texture tone toward the body's neck skin (mean of the band just under the cut)
def tex_of(o):
  for m in o.data.materials:
    if m and m.use_nodes:
      for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and 'nor' not in n.image.name.lower() and n.image.colorspace_settings.name.lower().startswith('s'): return n.image
def pix(img):   # foreach_get: img.pixels[:] of an 8k scan texture is a 268M-item Python list (OOM)
  a = np.empty(img.size[0] * img.size[1] * img.channels, np.float32); img.pixels.foreach_get(a); return a.reshape(img.size[1], img.size[0], -1)
def sample(o, img, sel):
  uv = o.data.uv_layers.active.data; W_, H_ = img.size; px = pix(img)
  out = []
  for p in o.data.polygons:
    if sel(p):
      for li in p.loop_indices:
        u, v = uv[li].uv; out.append(px[int(np.clip(v, 0, 0.999) * H_), int(np.clip(u, 0, 0.999) * W_), :3])
  return np.array(out) if out else None
toneinfo = {}
try:
  if harm and os.environ.get('GRAFT_TONE', '0') != '1': raise RuntimeError('rigged scan head keeps its own skin tone')
  bi, hi_ = tex_of(src_body), tex_of(head)
  BVs = wco(src_body); HVn = wco(head)
  bs = sample(src_body, bi, lambda p: zc - 0.06 < BVs[p.vertices[0], 2] < zc - 0.01 and wN[p.vertices[0]] + wH[p.vertices[0]] > 0.3)
  hs = sample(head, hi_, lambda p: zc - OVL < HVn[p.vertices[0], 2] < zc + 0.02)
  if bs is not None and hs is not None and len(bs) > 20 and len(hs) > 20:
    # 20 Dec: brightness only (per-channel gains turned faces orange: the neck band picks up hide collars)
    lum = lambda c: float(c @ np.array([0.2126, 0.7152, 0.0722]))
    g = np.full(3, np.clip(lum(np.median(bs, 0)) / max(1e-3, lum(np.median(hs, 0))), 0.85, 1.2))
    px = pix(hi_); px[..., :3] = np.clip(px[..., :3] * g, 0, 1)
    hi_.pixels.foreach_set(px.ravel()); hi_.update(); toneinfo = {'gain': g.round(3).tolist()}
    hi_.pack()
except Exception as e: toneinfo = {'err': repr(e)[:200]}
# skin the head from the original body
bpy.ops.object.select_all(action='DESELECT'); head.select_set(True); bpy.context.view_layer.objects.active = head
for g in src_body.vertex_groups: head.vertex_groups.new(name=g.name)
dt = head.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = src_body; dt.use_vert_data = True
dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
bpy.ops.object.modifier_apply(modifier='dt')
# head above the neck joint rides Head only (no smear from the body's chin/neck mix)
HVn = wco(head); kH = head.vertex_groups['Head'].index
for v in head.data.vertices:
  if HVn[v.index, 2] > neck_z + 0.01:
    for g in list(v.groups):
      if g.group != kH: head.vertex_groups[g.group].remove([v.index])
    head.vertex_groups['Head'].add([v.index], 1.0, 'REPLACE')
mod = head.modifiers.new('arm', 'ARMATURE'); mod.object = arm; head.parent = arm
bpy.data.objects.remove(src_body, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT'); head.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = body
nhv = len(head.data.vertices)
bpy.ops.object.join()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_skins=True, export_animations=False, export_yup=True)
rep = {'s0': round(float(s0), 4), 'hz_neck': round(float(hz_neck), 3), 'icp_err_mm': round(err * 1000, 1), 'yaw': yaw, 'scale': round(float(s), 4), 'cut_z': round(zc, 3), 'tone': toneinfo,
       'body_verts_removed': int(kill_b.sum()), 'head_verts': nhv}
json.dump(rep, open(REP, 'w'), indent=1); print('GRAFT', json.dumps(rep))
