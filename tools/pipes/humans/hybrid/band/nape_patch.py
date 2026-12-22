# nape_patch.py IN OUT SKIN_PNG : smooth skin sheet over the back of the neck (covers torn scan nape shards + the
# slit behind the ears), sitting NP_OUT outside the outermost scan surface, tucked NP_TUCK under the hair above the
# hairline; weights copied from the nearest scan vertex so it follows head/neck like the scan does.
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o, do_unlink=True)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mw = arm.matrix_world
P0 = mw @ arm.data.bones['neck_01'].head_local; P1 = mw @ arm.data.bones['Head'].head_local
def axis(z):
  t = max(0.0, min(1.0, (z - P0.z) / (P1.z - P0.z))); return P0.lerp(P1, t)
scan = bpy.data.objects[E('NP_SCAN', 'walker_scan')]
bm = bmesh.new(); bm.from_mesh(scan.data); bm.transform(scan.matrix_world); bvh = BVHTree.FromBMesh(bm); bm.free()
ZC, ZT, ZH = P0.z + float(E('NP_ZC', '-.03')), P1.z + float(E('NP_ZT', '.03')), P1.z + float(E('NP_ZH', '-.005'))
TH = math.radians(float(E('NP_TH', '105'))); NU, NV = int(E('NP_NU', '56')), int(E('NP_NV', '30'))
OUT, TUCK = float(E('NP_OUT', '.0025')), float(E('NP_TUCK', '.010'))
R = np.full((NV, NU), np.nan); hairmask = np.zeros((NV, NU))
for j in range(NV):
  z = ZC + (ZT - ZC) * j / (NV - 1); a = axis(z)
  for i in range(NU):
    th = -TH + 2 * TH * i / (NU - 1); d = Vector((math.sin(th), math.cos(th), 0))  # th 0 = straight back (+y)
    h = bvh.ray_cast(a + d * .2, -d, .2)
    if h[0] is not None: R[j, i] = (Vector((h[0].x - a.x, h[0].y - a.y, 0))).length
# fill holes + smooth (median then box) so shards do not dent the sheet
for _ in range(6):
  m = np.isnan(R)
  if not m.any(): break
  P = np.pad(R, 1, mode='edge'); nb = np.stack([P[:-2, 1:-1], P[2:, 1:-1], P[1:-1, :-2], P[1:-1, 2:]]); R[m] = np.nanmean(nb, 0)[m]
R = np.nan_to_num(R, nan=np.nanmedian(R))
def box(X, k):
  P = np.pad(X, k, mode='edge'); out = np.zeros_like(X)
  for dj in range(-k, k + 1):
    for di in range(-k, k + 1): out += P[k + dj:k + dj + X.shape[0], k + di:k + di + X.shape[1]]
  return out / (2 * k + 1) ** 2
from scipy.ndimage import median_filter, maximum_filter
R = np.minimum(R, np.median(R, 1, keepdims=True) + float(E('NP_FLARE', '.012'))); R = median_filter(R, size=5, mode='nearest'); R = maximum_filter(R, size=3, mode='nearest'); R = box(R, 2)
cbvh = None
co = bpy.data.objects.get(E('NP_COAT', 'hide_coat_ama_long'))
if co:
  cb = bmesh.new(); cb.from_mesh(co.data); cb.transform(co.matrix_world); cbvh = BVHTree.FromBMesh(cb); cb.free()
me = bpy.data.meshes.new('nape_skin'); bmn = bmesh.new(); vs = []; uvs = []
for j in range(NV):
  z = ZC + (ZT - ZC) * j / (NV - 1); a = axis(z)
  t = min(1.0, max(0.0, (z - ZH) / .012))
  for i in range(NU):
    th = -TH + 2 * TH * i / (NU - 1); d = Vector((math.sin(th), math.cos(th), 0))
    ts = min(1.0, max(0.0, (abs(th) - (TH - math.radians(float(E('NP_SIDE_DEG', '14'))))) / math.radians(float(E('NP_SIDE_DEG', '14')))))
    te = 1.0 if (abs(th) > math.radians(float(E('NP_EAR_DEG', '78'))) and z > P1.z + float(E('NP_EAR_Z', '-.035'))) else 0.0
    tt = max(t, ts, te); off = OUT * (1 - tt) - TUCK * tt
    p = Vector((a.x, a.y, z)) + d * (R[j, i] + off)
    if cbvh is not None:  # stay inside the tunic collar
      hc = cbvh.ray_cast(Vector((a.x, a.y, z)), d, R[j, i] + off + .005)
      if hc[0] is not None and (Vector((hc[0].x - a.x, hc[0].y - a.y, 0))).length < R[j, i] + off + .003:
        p = Vector((a.x, a.y, z)) + d * ((Vector((hc[0].x - a.x, hc[0].y - a.y, 0))).length - .004)
    vs.append(bmn.verts.new(p)); uvs.append((i / (NU - 1), j / (NV - 1)))
uvl = bmn.loops.layers.uv.new('UVMap')
for j in range(NV - 1):
  for i in range(NU - 1):
    q = [vs[j * NU + i], vs[j * NU + i + 1], vs[(j + 1) * NU + i + 1], vs[(j + 1) * NU + i]]
    f = bmn.faces.new(q)
    for l, k in zip(f.loops, [j * NU + i, j * NU + i + 1, (j + 1) * NU + i + 1, (j + 1) * NU + i]): l[uvl].uv = uvs[k]
bmesh.ops.recalc_face_normals(bmn, faces=bmn.faces)
# outward normals
c0 = sum((v.co for v in vs), Vector()) / len(vs); f0 = bmn.faces[len(bmn.faces) // 2]
if f0.normal.dot(f0.calc_center_median() - axis(f0.calc_center_median().z)) < 0: bmesh.ops.reverse_faces(bmn, faces=bmn.faces)
bmn.to_mesh(me); bmn.free()
ob = bpy.data.objects.new('nape_skin', me); sc.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = True
SM = scan.matrix_world; sv = scan.data.vertices; kd = KDTree(len(sv)); [kd.insert(SM @ v.co, v.index) for v in sv]; kd.balance()
sg = {g.index: g.name for g in scan.vertex_groups}; G = {}
def ss(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
if E('NP_WMODE', 'smooth') == 'smooth':  # smooth bone ramps (nearest-scan weights are noisy on the torn nape -> lumps)
  for n in ('spine_03', 'neck_01', 'Head'): G[n] = ob.vertex_groups.new(name=n)
  for v in me.vertices:
    z = v.co.z; h = ss((z - (P1.z - .045)) / .06); s3 = (1 - ss((z - (P0.z - .04)) / .04)) * (1 - h)
    nk = 1 - h - s3
    for n, w in (('spine_03', s3), ('neck_01', nk), ('Head', h)):
      if w > 1e-4: G[n].add([v.index], w, 'REPLACE')
else:
 for v in me.vertices:
  _, si, _ = kd.find(v.co)
  for ge in sv[si].groups:
    n = sg[ge.group]
    if n not in G: G[n] = ob.vertex_groups.new(name=n)
    G[n].add([v.index], ge.weight, 'REPLACE')
ob.parent = arm; md = ob.modifiers.new('arm', 'ARMATURE'); md.object = arm
img = bpy.data.images.load(A[2]); img.pack()
mat = bpy.data.materials.new('nape_skin'); mat.use_nodes = True; nt = mat.node_tree; pr = nt.nodes['Principled BSDF']
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nt.links.new(tx.outputs[0], pr.inputs['Base Color']); pr.inputs['Roughness'].default_value = float(E('NP_ROUGH', '.62'))
me.materials.append(mat)
print('NAPE sheet', len(me.vertices), 'R median', round(float(np.median(R)), 3), 'groups', len(G))
for x in bpy.data.objects: x.select_set(True)
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_apply=False, export_animations=False)
print('NP wrote', A[1])
