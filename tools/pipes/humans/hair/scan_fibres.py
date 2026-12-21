# Real fibres over a scan's own hair (owner 18 Dec "crack fur ... even for hair"): the scanned hair is a lumpy shell
# with the right outline and colour. Fibres (fibres/core.py) are rooted on the shell's hair faces (dark, low-chroma
# texels on Head-weighted faces), grow down along the shell (gravity in the surface plane), curl, clump and frizz;
# the shell stays underneath, darkened and pulled in, so gaps between fibres read as depth, not as a hard surface.
#   blender -b -P scan_fibres.py -- SCAN_bl.glb OUT.blend [--n 60000] [--len 0.07] [--curl 0.004] [--shot OUT.png]
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'fibres'))
from core import grow, to_curves, hair_material
N = int(opt('--n', '60000')); rng = np.random.default_rng(int(opt('--seed', '3'))); rep = {}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(('_scan', '_scan_posed')))
RIG = opt('--rig', '')   # a posed glb (param/pose_idle.py bakes the pose, no skin): Head weights come from the rig by UV
dg = bpy.context.evaluated_depsgraph_get(); ev = so.evaluated_get(dg); me = ev.to_mesh()   # posed if the glb is posed
M = np.array(so.matrix_world); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
me.calc_loop_triangles(); T = np.array([tuple(t.vertices) for t in me.loop_triangles]); TL = np.array([tuple(t.loops) for t in me.loop_triangles])
uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
img = next(n.image for m in so.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
sm = img.copy(); sm.scale(1024, 1024); px = np.empty(1024 * 1024 * 4, np.float32); sm.pixels.foreach_get(px); px = px.reshape(1024, 1024, 4)[..., :3]
fuv = uv[TL].mean(1); fc = px[np.clip((fuv[:, 1] % 1) * 1023, 0, 1023).astype(int), np.clip((fuv[:, 0] % 1) * 1023, 0, 1023).astype(int)]
wH = np.zeros(len(so.data.vertices))
if 'Head' in so.vertex_groups:
  gi = so.vertex_groups['Head'].index
  for v in so.data.vertices:
    for g in v.groups:
      if g.group == gi: wH[v.index] = g.weight
else:
  assert RIG, 'posed glb without weights: pass --rig RIG_bl.glb'
  from mathutils.kdtree import KDTree
  keep = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=RIG)
  ro = next(o for o in bpy.data.objects if o not in keep and o.type == 'MESH' and o.name.endswith('_scan')); rm = ro.data; rgi = ro.vertex_groups['Head'].index
  rw = np.zeros(len(rm.vertices)); RM = np.array(ro.matrix_world)
  rco = np.empty(len(rm.vertices) * 3); rm.vertices.foreach_get('co', rco); rco = rco.reshape(-1, 3) @ RM[:3, :3].T + RM[:3, 3]; rest = np.zeros((len(so.data.vertices), 3))
  for v in rm.vertices:
    for g in v.groups:
      if g.group == rgi: rw[v.index] = g.weight
  ruv = np.empty(len(rm.loops) * 2); rm.uv_layers.active.data.foreach_get('uv', ruv); ruv = ruv.reshape(-1, 2)
  rlv = np.empty(len(rm.loops), int); rm.loops.foreach_get('vertex_index', rlv)
  kd = KDTree(len(ruv))
  for i, q in enumerate(ruv): kd.insert((q[0], q[1], 0), i)
  kd.balance(); plv = np.empty(len(so.data.loops), int); so.data.loops.foreach_get('vertex_index', plv)
  puv = np.empty(len(so.data.loops) * 2); so.data.uv_layers.active.data.foreach_get('uv', puv); puv = puv.reshape(-1, 2)
  for li in range(len(plv)):
    j = rlv[kd.find((puv[li, 0], puv[li, 1], 0))[1]]; wH[plv[li]] = rw[j]; rest[plv[li]] = rco[j]
  for o in [o for o in bpy.data.objects if o not in keep]: bpy.data.objects.remove(o, do_unlink=True)
  rep['head_w_from_rig'] = int((wH > 0.6).sum())
mx, mn = fc.max(1), fc.min(1); sat = (mx - mn) / np.maximum(mx, 1e-6); lum = fc @ np.array([0.2126, 0.7152, 0.0722])   # sRGB values
# face tests run in the head's REST frame: a posed (turned) head made the front-of-face box miss the face, so dark eye
# sockets counted as hair (darkened, pulled in: a mask look)
HR, Ht = np.eye(3), np.zeros(3)
if RIG and 'Head' not in so.vertex_groups:
  k_ = wH > 0.9; a_, b_ = V[k_], rest[k_]; ma, mb = a_.mean(0), b_.mean(0); U_, _, Vt_ = np.linalg.svd((a_ - ma).T @ (b_ - mb))
  D_ = np.diag([1, 1, np.sign(np.linalg.det(Vt_.T @ U_.T))]); HR = Vt_.T @ D_ @ U_.T; Ht = mb - HR @ ma
  rep['head_frame_deg'] = round(float(np.degrees(np.arccos(np.clip((np.trace(HR) - 1) / 2, -1, 1)))), 1)
to_rest = lambda X: X @ HR.T + Ht
Vr = to_rest(V)
fh = Vr[wH > 0.6]; frontY = np.percentile(fh[:, 1], 3); earY = np.median(fh[:, 1]); zc = np.percentile(fh[:, 2], 2); zb = np.percentile(fh[:, 2], 72)
xw = float(opt('--facew', '0.5')) * (np.percentile(fh[:, 0], 97) - np.percentile(fh[:, 0], 3)) / 2; xc = np.median(fh[:, 0])
def in_face(X):
  X = to_rest(X)
  return (X[..., 1] < earY - 0.02) & (np.abs(X[..., 0] - xc) < xw) & (X[..., 2] > zc) & (X[..., 2] < zb)
hairf = (lum < float(opt('--luma', '0.3'))) & (sat < 0.35) & (wH[T].min(1) > float(opt('--headw', '0.3'))) & ~in_face(V[T].mean(1))   # dark skin is dark too: never the face
# hair lying on the shoulders/back is weighted to the chest, not the head: without fibres it stayed a lumpy dark shell
# ('sticker'). Dark, grey-ish faces within --shoulder-r of the head axis and above the chest also get fibres.
Fr = to_rest(V[T].mean(1)); hcx = np.median(fh[:, :2], 0); SR = float(opt('--shoulder-r', '0.2'))
sh_hair = (lum < float(opt('--sh-luma', '0.26'))) & (sat < 0.3) & ~hairf & (np.linalg.norm(Fr[:, :2] - hcx, axis=1) < SR) & (Fr[:, 2] > zc - 0.3) & ~in_face(V[T].mean(1))
hairf |= sh_hair; rep['shoulder_hair_faces'] = int(sh_hair.sum())
# --crown-z D: every Head-led face above the 72nd-pct head height + D (m), not face, is hair whatever its luma: the scan's
# captured highlights on a dark crown failed the luma test and stayed as grey-white flakes between the fibres (band man, 21 Dec)
CZ = opt('--crown-z', '')
if CZ:
  cr = (wH[T].min(1) > 0.5) & (Fr[:, 2] > zb + float(CZ)) & ~in_face(V[T].mean(1)) & (sat < 0.5) & ~hairf
  hairf |= cr; rep['crown_faces'] = int(cr.sum())
P0, P1, P2 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; fn = np.cross(P1 - P0, P2 - P0); area = np.linalg.norm(fn, axis=1) / 2; fn = fn / np.maximum(2 * area[:, None], 1e-12)
hc = V[T[hairf]].mean(1).mean(0); fn = np.where(((V[T].mean(1) - hc) * fn).sum(1)[:, None] < 0, -fn, fn)   # face out of the head
idx = np.nonzero(hairf)[0]; rep['hair_faces'] = int(len(idx)); rep['hair_area_m2'] = round(float(area[idx].sum()), 4)
pick = rng.choice(idx, N, p=area[idx] / area[idx].sum()); a, b = rng.random(N), rng.random(N); fl = a + b > 1; a[fl], b[fl] = 1 - a[fl], 1 - b[fl]
R = P0[pick] + a[:, None] * (P1[pick] - P0[pick]) + b[:, None] * (P2[pick] - P0[pick]); n = fn[pick]
g = np.array([0, 0, -1.0]); tg = g - (n @ g)[:, None] * n; tg = tg / np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-6)
d = tg * 0.9 + n * float(opt('--out', '0.1')) + rng.normal(0, 0.2, (N, 3))
col = np.clip(fc[pick] ** 2.2 * rng.uniform(0.75, 1.3, (N, 1)), 0, 1)   # linear root colour from the scan
L = float(opt('--len', '0.07')) * rng.uniform(0.6, 1.3, N)
shell = BVHTree.FromPolygons([Vector(p) for p in V], T[hairf | (wH[T].min(1) > 0.5)].tolist())
def collide(p):
  q, nn, i, dd = shell.find_nearest(Vector(p))
  return (np.array(q[:]), np.array(nn[:])) if q is not None and dd < 0.01 else (None, None)
# no strand may hang over the face: roots on front-facing faces below the hairline grow up/back, and strands whose
# points enter the face box (in front of the ears, chin to brow) are dropped
st = grow(R, d, n, L, col, {'seed': 3, 'K': 14, 'stiff': 0.55, 'gravity': 0.25, 'lift': 0.0015, 'clumps': N // int(opt('--per', '40')), 'clump_pull': float(opt('--pull', '0.85')),
          'curl_r': float(opt('--curl', '0.004')), 'curl_period': 0.013, 'curl_ramp': 0.08, 'frizz': float(opt('--frizz', '0.0003')), 'taper': 0.35, 'root_r': float(opt('--r', '6e-5')),
          'collide': collide if opt('--collide', '0') == '1' else None, 'tip_tone': 1.2})
# the headband (bright, saturated cloth on the head) stays on top: strands that pass within 4 mm of it are dropped
bandf = (sat > 0.35) & (lum > 0.25) & (wH[T].min(1) > 0.5); rep['band_faces'] = int(bandf.sum())
if bandf.any():
  bb = BVHTree.FromPolygons([Vector(p) for p in V], T[bandf].tolist()); Pf = st.P[:, 2:].reshape(-1, 3)
  hitb = np.array([(lambda r: r[0] is not None and r[3] < 0.004)(bb.find_nearest(Vector(q))) for q in Pf]).reshape(len(st.P), -1).any(1)
else: hitb = np.zeros(len(st.P), bool)
rep['dropped_band'] = int(hitb.sum())
Pm = st.P; inface = in_face(Pm) | hitb[:, None]
keep = ~inface.any(1); rep['dropped_face'] = int((~keep).sum())
from core import Strands
st = Strands(st.P[keep], st.colour[keep], st.tip[keep], st.radius[keep])
ob = to_curves(st, 'scan_fibres', hair_material('scan_fibres_mat', melanin=float(opt('--mel', '0.97')), redness=0.12, rough=0.3))
# the shell under the fibres: darker and slightly in, so it reads as depth between fibres
# (vertices of hair faces pulled in SHELL_IN m along the head-outward normal; faces get a matte dark copy of the material)
SIN = float(opt('--shell-in', '0.008'))
if SIN > 0 and not ev.modifiers:
  pass
hv_ = np.unique(T[hairf]); vn = np.zeros_like(V); np.add.at(vn, T[hairf].ravel(), np.repeat(fn[hairf], 3, 0)); vn = vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
co = np.empty(len(so.data.vertices) * 3); so.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
fd = np.clip((np.abs(Vr[hv_, 0] - xc) - xw) / 0.03 + (Vr[hv_, 1] - (earY - 0.02)) / 0.03, 0, 1)   # 0 at the face edge -> no pull at the hairline
Mi = np.linalg.inv(M[:3, :3])
SSM = int(opt('--shell-smooth', '0'))   # the scan's hair shell is jagged thin shards (band man): Laplacian-smooth hair verts (local coords) before the pull
if SSM > 0:
  E_ = np.concatenate([T[hairf][:, [0, 1]], T[hairf][:, [1, 2]], T[hairf][:, [2, 0]]]); E_ = np.concatenate([E_, E_[:, ::-1]])
  mov = np.zeros(len(co), bool); mov[hv_] = True; mov[hv_[fd < 0.99]] = False   # hairline stays
  for _ in range(SSM):
    acc = np.zeros_like(co); cnt = np.zeros(len(co)); np.add.at(acc, E_[:, 0], co[E_[:, 1]]); np.add.at(cnt, E_[:, 0], 1)
    av = acc / np.maximum(cnt, 1)[:, None]; co[mov] = co[mov] * 0.5 + av[mov] * 0.5
  rep['shell_smooth'] = SSM
co[hv_] -= (vn[hv_] * SIN * fd[:, None]) @ Mi.T; so.data.vertices.foreach_set('co', co.ravel()); so.data.update()
src = so.data.materials[0]; sh = src.copy(); sh.name = 'hair_shell'; so.data.materials.append(sh); si = len(so.data.materials) - 1
bs = next(n for n in sh.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); tex = next(n for n in sh.node_tree.nodes if n.type == 'TEX_IMAGE')
mul = sh.node_tree.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
mul.inputs[7].default_value = (0.45, 0.42, 0.4, 1); sh.node_tree.links.new(tex.outputs['Color'], mul.inputs[6]); sh.node_tree.links.new(mul.outputs[2], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.95
if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.05
mi = np.zeros(len(so.data.polygons), int); so.data.polygons.foreach_get('material_index', mi)
fpoly = np.array([t.polygon_index for t in me.loop_triangles]); mi[fpoly[hairf]] = si; so.data.polygons.foreach_set('material_index', mi); so.data.update()
rep['shell_in_mm'] = SIN * 1000
rep['strands'] = len(st)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
SHOT = opt('--shot', '')
if SHOT:
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(opt('--spp', '128')); sc.cycles.use_denoising = False;   # fur thread: OIDN smears fibres into felt
  sc.render.resolution_x = 700; sc.render.resolution_y = 800
  hv = V[wH > 0.6]; f = hv[hv[:, 1] < np.percentile(hv[:, 1], 25)].mean(0) - np.array([0, 0, float(opt('--dz', '0.07'))]); yaw = float(opt('--yaw', '0')); DI = float(opt('--dist', '0.9'))
  cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = float(opt('--lens', '85'))
  c = Vector(f) + Vector((DI * np.sin(np.radians(yaw)), -DI * np.cos(np.radians(yaw)), 0)); cam.location = c
  cam.rotation_euler = (Vector(f) - c).to_track_quat('-Z', 'Y').to_euler()
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.62, 0.65, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
  for loc, e in (((-1.0, -1.5, 2.2), 150), ((1.2, -1.0, 1.8), 60), ((0.3, 1.5, 2.0), 80)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = 1.5; l.location = loc; sc.collection.objects.link(l)
    l.rotation_euler = (Vector(f) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
  sc.view_settings.view_transform = 'AgX'; sc.render.filepath = SHOT; bpy.ops.render.render(write_still=True)
print('SCAN_FIBRES', OUT, json.dumps(rep))
