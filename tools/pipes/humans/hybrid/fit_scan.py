# Approach D (hybrid): clean parametric body (approach B, rigged by people/rig.py) posed onto a REAL scan (approach C),
# real shape detail shrinkwrapped on, real colour baked into the body's own UVs, then returned to rest pose.
#   blender -b -P fit_scan.py -- BODY_bl.glb SCAN.glb OUT_DIR ID [TEX_PX]
# Out: OUT/ID_rest.glb (rest/bind pose mesh with the scan's shape + baked albedo; re-rig with people/rig.py),
#      OUT/ID_albedo.png, OUT/fit.json (residuals per bone), OUT/fit_sheet.png (scan | fitted body | baked body).
# Env: OFFSET_MAX (m, 0.025) largest shape change taken from the scan; NO_OFFSET='hand,foot' regions kept parametric
#      (scan hands/feet are the weakest parts of a photogrammetry scan; shoes are clothing); ITERS (40).
# How: articulated ICP. Each pass, per bone from the root out: pair the bone's vertices (with its children's) with the
# nearest scan points (normals must agree, distance gate tightens over passes) AND scan points with their nearest body
# vertex (pulls limbs into empty scan regions), then the best rotation about the bone's head (Kabsch) is applied.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector, kdtree
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, SCAN, OUT, ID = A[:4]; TEXPX = int(A[4]) if len(A) > 4 else 2048
OMAX = float(os.environ.get('OFFSET_MAX', '0.025')); ITERS = int(os.environ.get('ITERS', '40'))
NOOFF = [x for x in os.environ.get('NO_OFFSET', 'hand,foot,ball,index,middle,ring,pinky,thumb').split(',') if x]
os.makedirs(OUT, exist_ok=True); rep = {'id': ID}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(p):
  b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b]
bo = imp(BODY); arm = [o for o in bo if o.type == 'ARMATURE'][0]
body = max([o for o in bo if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for o in bo:
  if o.type == 'MESH' and o != body: bpy.data.objects.remove(o, do_unlink=True)
so = [o for o in imp(SCAN) if o.type == 'MESH']
for o in bpy.data.objects: o.select_set(o in so)
bpy.context.view_layer.objects.active = so[0]
if len(so) > 1: bpy.ops.object.join()
scan = bpy.context.view_layer.objects.active; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
dg = bpy.context.evaluated_depsgraph_get()
sv = np.array([v.co[:] for v in scan.data.vertices]); sn = np.array([v.normal[:] for v in scan.data.vertices])
step = max(1, len(sv) // 40000); ss, ssn = sv[::step], sn[::step]   # scan samples for the pull term
skd = kdtree.KDTree(len(sv))
for i, p in enumerate(sv): skd.insert(p, i)
skd.balance()
# ---- body: skin weights -> dominant bone per vertex; bone chains (bone + descendants)
names = [g.name for g in body.vertex_groups]; nv = len(body.data.vertices)
W = np.zeros((nv, len(names)))
for v in body.data.vertices:
  for g in v.groups: W[v.index, g.group] = g.weight
dom = np.array(names)[W.argmax(1)]
bones = arm.data.bones
def desc(b): return [b.name] + [n for c in b.children for n in desc(c)]
order = []
def walk(b):
  order.append(b.name); [walk(c) for c in b.children]
[walk(b) for b in bones if b.parent is None]
FIT = [n for n in order if not any(k in n for k in ('leaf', 'index', 'middle', 'ring', 'pinky', 'thumb', 'ball'))]
chain = {n: np.isin(dom, desc(bones[n])) for n in FIT}
own = {n: dom == n for n in FIT}
def posed():
  dg.update(); e = body.evaluated_get(dg); m = e.to_mesh()
  P = np.array([v.co[:] for v in m.vertices]); N = np.array([v.normal[:] for v in m.vertices]); e.to_mesh_clear()
  return (np.array(body.matrix_world) @ np.c_[P, np.ones(len(P))].T).T[:, :3], N
def kabsch(X, Y, piv, w=None):
  X = X - piv; Y = Y - piv; w = np.ones(len(X)) if w is None else w
  H = (X * w[:, None]).T @ Y; U, S, Vt = np.linalg.svd(H); d = np.sign(np.linalg.det(Vt.T @ U.T))
  return Vt.T @ np.diag([1, 1, d]) @ U.T
def rotate_bone(n, R, piv):
  pb = arm.pose.bones[n]
  M = Matrix.Translation(Vector(piv)) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation(Vector(-piv))
  pb.matrix = M @ pb.matrix; bpy.context.view_layer.update()
# ---- start: arms down like a relaxed standing scan (A-pose -> ~10 deg from the body), unless the scan's arms are out
h = sv[:, 2].max(); band = sv[(sv[:, 2] > 0.55 * h) & (sv[:, 2] < 0.62 * h)]
span = band[:, 0].max() - band[:, 0].min() if len(band) else 0
rep['scan_hip_band_width'] = float(span)
if span < 0.32 * h * 1.3:
  for n, s in (('upperarm_l', 1), ('upperarm_r', -1)):
    if n not in arm.pose.bones: continue
    pb = arm.pose.bones[n]; head = np.array(pb.head); tail = np.array(pb.tail); d = (tail - head) / np.linalg.norm(tail - head)
    target = np.array([0.18 * np.sign(d[0]), 0, -1.0]); target /= np.linalg.norm(target)
    ax = np.cross(d, target); ang = math.asin(min(1, np.linalg.norm(ax)))
    if np.dot(d, target) < 0: ang = math.pi - ang
    if np.linalg.norm(ax) > 1e-6: rotate_bone(n, np.array(Matrix.Rotation(ang, 3, Vector(ax / np.linalg.norm(ax)))), head)
# root: centre and height match
P, N = posed(); t = sv.mean(0) - P.mean(0); t[2] = sv[:, 2].min() - P[:, 2].min()
arm.location = Vector(t) + arm.location; bpy.context.view_layer.update()
hist = []
for it in range(ITERS):
  gate = max(0.03, 0.25 * (1 - it / (ITERS * 0.6)))
  P, N = posed()
  bkd = kdtree.KDTree(nv)
  for i, p in enumerate(P): bkd.insert(p, i)
  bkd.balance()
  # body -> scan pairs
  nb = np.array([skd.find(p)[1] for p in P]); Yb = sv[nb]; ok_b = (np.linalg.norm(Yb - P, axis=1) < gate) & ((N * sn[nb]).sum(1) > 0.3)
  # scan -> body pairs (pull)
  ns = np.array([bkd.find(p)[1] for p in ss]); ok_s = (np.linalg.norm(ss - P[ns], axis=1) < gate) & ((ssn * N[ns]).sum(1) > 0.3)
  err = float(np.median(np.linalg.norm(Yb - P, axis=1)[ok_b])) if ok_b.any() else 1
  hist.append(err)
  for n in FIT:
    pb = arm.pose.bones[n]
    if n == 'root' or pb.parent is None and n != 'pelvis':
      continue
    P, _ = posed()
    m_b = chain[n] & ok_b; idx_s = np.where(ok_s & chain[n][ns])[0]
    X = np.r_[P[m_b], P[ns[idx_s]]]; Y = np.r_[Yb[m_b], ss[idx_s]]
    if len(X) < 30: continue
    piv = np.array(arm.matrix_world @ pb.head)
    if n == 'pelvis':   # whole body: rotation about the hips + translation
      c = Y.mean(0) - X.mean(0); arm.location = arm.location + Vector(c * 0.5); bpy.context.view_layer.update(); P, _ = posed()
      X = np.r_[P[m_b], P[ns[idx_s]]]
    R = kabsch(X, Y, piv)
    ang = math.degrees(math.acos(max(-1, min(1, (np.trace(R) - 1) / 2))))
    if ang > 25: R = np.array(Matrix(R.tolist()).to_quaternion().slerp(Matrix.Identity(3).to_quaternion(), 1 - 25 / ang).to_matrix())
    rotate_bone(n, R, piv)
  print('FIT it', it, 'median %.4f' % err, 'pairs', int(ok_b.sum()), int(ok_s.sum()), flush=True)
P, N = posed()
d_all = np.array([(Vector(skd.find(p)[0]) - Vector(p)).length for p in P])
rep['iters'] = hist; rep['median_m'] = float(np.median(d_all)); rep['p90_m'] = float(np.percentile(d_all, 90))
rep['per_bone_median_m'] = {n: float(np.median(d_all[own[n]])) for n in FIT if own[n].any()}
# ---- shape: nearest point on the scan SURFACE along the body, capped + smoothed; hands/feet stay parametric
bvh = BVHTree.FromObject(scan, dg)
# hair: the scalp may move further out (HAIR_MAX) so the scan's hair volume comes with it; scalp = head vertices above
# the head bone's midpoint, cap blends from OMAX at the ears to HAIR_MAX at the crown
HMAX = float(os.environ.get('HAIR_MAX', '0.07')); cap = np.full(nv, OMAX)
if 'Head' in arm.pose.bones:
  hb_ = arm.pose.bones['Head']; z0 = (arm.matrix_world @ hb_.head).z; z1 = (arm.matrix_world @ hb_.tail).z
  zm = z0 + 0.45 * (z1 - z0); hv = (dom == 'Head') & (P[:, 2] > zm)
  cap[hv] = OMAX + (HMAX - OMAX) * np.clip((P[hv, 2] - zm) / max(1e-3, (z1 - zm)), 0, 1)
rep['scalp_verts'] = int((cap > OMAX).sum())
off = np.zeros_like(P)
for i, p in enumerate(P):
  loc, nrm, fi, dist = bvh.find_nearest(Vector(p), cap[i] * 2)
  if loc is not None and Vector(nrm).dot(Vector(N[i])) > 0.3: off[i] = np.array(loc) - p
mag = np.linalg.norm(off, axis=1) + 1e-9; over = mag > cap; off[over] *= (cap[over] / mag[over])[:, None]
keep = np.ones(nv)
for k in NOOFF: keep[np.char.find(dom.astype(str), k) >= 0] = 0
adj = [[] for _ in range(nv)]
for e in body.data.edges: a, b = e.vertices; adj[a].append(b); adj[b].append(a)
for _ in range(4):   # soften the parametric/scan border and the scan's noise
  keep = np.array([0.5 * keep[i] + 0.5 * np.mean(keep[adj[i]]) if adj[i] else keep[i] for i in range(nv)])
  off = np.array([0.5 * off[i] + 0.5 * off[adj[i]].mean(0) if adj[i] else off[i] for i in range(nv)])
off *= keep[:, None]; rep['offset_p95_m'] = float(np.percentile(np.linalg.norm(off, axis=1), 95))
# ---- bake the scan colour into the body's UVs on the posed + shrinkwrapped shape
Pw = P + off
bake = bpy.data.meshes.new('bake'); bm = body.data.copy(); bm.vertices.foreach_set('co', Pw.ravel()); bm.update()
bo_ = bpy.data.objects.new('bake_body', bm); sc.collection.objects.link(bo_)
img = bpy.data.images.new(ID + '_albedo', TEXPX, TEXPX, alpha=False); img.colorspace_settings.name = 'sRGB'
for m in list(bm.materials):
  pass
bm.materials.clear(); mt = bpy.data.materials.new('bake_target'); mt.use_nodes = True; bm.materials.append(mt)
tn = mt.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = img; mt.node_tree.nodes.active = tn
for s in scan.material_slots:   # scan colour as emission: the bake copies colour, not lighting
  m = s.material
  if not m or not m.use_nodes: continue
  b = m.node_tree.nodes.get('Principled BSDF'); out = [n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'][0]
  em = m.node_tree.nodes.new('ShaderNodeEmission')
  if b and b.inputs['Base Color'].is_linked: m.node_tree.links.new(b.inputs['Base Color'].links[0].from_socket, em.inputs['Color'])
  elif b: em.inputs['Color'].default_value = b.inputs['Base Color'].default_value
  m.node_tree.links.new(em.outputs[0], out.inputs['Surface'])
sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU' if os.environ.get('GPU') else 'CPU'; sc.cycles.samples = 4
for o in bpy.data.objects: o.select_set(False)
body.hide_render = True; arm.hide_render = True
scan.select_set(True); bo_.select_set(True); bpy.context.view_layer.objects.active = bo_
# humans1: 0.03/0.06 left half the torso unbaked where the arm fit was off; misses are filled from own skin later
bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=float(os.environ.get('CAGE', '0.06')), max_ray_distance=float(os.environ.get('RAY', '0.2')), margin=8)
img.filepath_raw = os.path.join(OUT, ID + '_albedo.png'); img.file_format = 'PNG'; img.save()
px = np.array(img.pixels[:]).reshape(-1, 4); rep['baked_cover'] = float((px[:, :3].sum(1) > 0.01).mean())
# UV part map input for skin_fill.py: per-triangle UVs + the dominant bone of each corner
uv = body.data.uv_layers.active.data; tri = []; lab = []
for poly in body.data.polygons:
  li = list(poly.loop_indices)
  for k in range(1, len(li) - 1):
    tri.append([uv[li[0]].uv[:], uv[li[k]].uv[:], uv[li[k + 1]].uv[:]])
    lab.append([dom[body.data.loops[j].vertex_index] for j in (li[0], li[k], li[k + 1])])
np.savez_compressed(os.path.join(OUT, 'uvparts.npz'), tri=np.array(tri, dtype=np.float32), lab=np.array(lab))
# ---- back to rest: the offset is turned by the inverse of each vertex's blended bone transform
Ms = {}
for pb in arm.pose.bones: Ms[pb.name] = np.array(pb.matrix @ pb.bone.matrix_local.inverted())[:3, :3]
Wn = W / np.maximum(W.sum(1, keepdims=True), 1e-9); rest_off = np.zeros_like(off)
for i in range(nv):
  M = sum(Wn[i, j] * Ms[names[j]] for j in np.nonzero(Wn[i])[0] if names[j] in Ms)
  rest_off[i] = np.linalg.solve(M, off[i]) if isinstance(M, np.ndarray) and abs(np.linalg.det(M)) > 1e-6 else off[i]
R0 = np.array([v.co[:] for v in body.data.vertices]); body.data.vertices.foreach_set('co', (R0 + rest_off).ravel()); body.data.update()
# rest export: mesh only (rig.py re-fits skeleton + weights), skin material with the baked albedo
for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
body.modifiers.clear(); body.parent = None; body.vertex_groups.clear()
body.data.materials.clear(); sk = bpy.data.materials.new('skin'); sk.use_nodes = True; b = sk.node_tree.nodes['Principled BSDF']
t = sk.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; sk.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.5; b.inputs['Specular IOR Level'].default_value = 0.35; body.data.materials.append(sk)
for o in bpy.data.objects: o.select_set(o == body)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_rest.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=92)
json.dump(rep, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
print('FIT_DONE', ID, 'median %.4f p90 %.4f offset_p95 %.4f baked %.2f' % (rep['median_m'], rep['p90_m'], rep['offset_p95_m'], rep['baked_cover']))
