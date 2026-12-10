# Open and hollow a container that image-to-3D returned solid or capped (10 Dec: the clay pot held 0.05 L of its
# 15 L, a filled lump). Measures the outer wall profile of LOD0 (inscribed radius per height over 24 sectors), builds a
# lathe cutter = profile minus wall thickness from the floor up through the mouth, and subtracts it from every LOD
# (exact boolean). The cut faces keep the pot's material; their UVs follow the cutter's lathe (u around, v up).
#   blender -b -P hollow.py -- IN_bl.glb OUT_bl.glb [WALL_M]
import bpy, bmesh, sys, math, json
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene
ms = [o for o in sc.objects if o.type == 'MESH']
l0 = next((o for o in ms if o.name.endswith('LOD0')), ms[0])
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
def measure():
  V = np.array([(l0.matrix_world @ v.co)[:] for v in l0.data.vertices]); lo, hi = V.min(0), V.max(0)
  return V, lo, hi, hi - lo, (lo + hi) / 2, (hi - lo)[2]
V, lo, hi, dims, c, H = measure()
# which end is open? vertical rays through the middle: from below, the first surface should be the floor (low); from
# above, the first surface should be far down inside (open mouth). 10 Dec: the clay pot was a shell with a lid on top
# and NO bottom, i.e. upside down (its rim read as a foot): flip it, don't cut it.
dg = bpy.context.evaluated_depsgraph_get(); bv = BVHTree.FromObject(l0, dg)
def first(p, d):
  h = bv.ray_cast(l0.matrix_world.inverted() @ Vector(p), Vector(d), 10.0)
  return None if h[0] is None else (l0.matrix_world @ h[0]).z
rr = 0.25 * min(dims[0], dims[1]); pts = [(c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)] + [(c[0], c[1])]
up = [first((x, y, lo[2] - 0.05), (0, 0, 1)) for x, y in pts]; dn = [first((x, y, hi[2] + 0.05), (0, 0, -1)) for x, y in pts]
bottom_closed = np.mean([u is not None and u < lo[2] + 0.3 * H for u in up]) > 0.5
top_closed = np.mean([d is not None and d > hi[2] - 0.3 * H for d in dn]) > 0.5
ACT = {'bottom_closed': bool(bottom_closed), 'top_closed': bool(top_closed)}
if top_closed and not bottom_closed:
  F = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Translation(-Vector(c))
  for o in ms: o.matrix_world = F @ o.matrix_world
  bpy.context.view_layer.update(); V, lo, hi, dims, c, H = measure()
  for o in ms: o.matrix_world = Matrix.Translation(Vector((0, 0, -lo[2]))) @ o.matrix_world
  bpy.context.view_layer.update(); V, lo, hi, dims, c, H = measure(); ACT['flipped'] = True
  for o in sc.objects: o.select_set(o.type == 'MESH')
  bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True)
  print('HOLLOW_DONE', json.dumps(ACT)); sys.exit(0)
if not top_closed:
  import shutil; shutil.copy(IN, OUT); ACT['already_open'] = True; print('HOLLOW_DONE', json.dumps(ACT)); sys.exit(0)
W = float(A[2]) if len(A) > 2 else float(np.clip(0.035 * max(dims[0], dims[1]), 0.006, 0.02))
# outer profile: radius of the surface per height band and sector -> inscribed (min over sectors), smoothed
NZ, NS = 32, 24
ang = np.arctan2(V[:, 1] - c[1], V[:, 0] - c[0]); rad = np.hypot(V[:, 0] - c[0], V[:, 1] - c[1])
zb = np.clip(((V[:, 2] - lo[2]) / H * NZ).astype(int), 0, NZ - 1); sb = np.clip(((ang + math.pi) / (2 * math.pi) * NS).astype(int), 0, NS - 1)
R = np.full((NZ, NS), np.nan)
for z_ in range(NZ):
  for s_ in range(NS):
    m = (zb == z_) & (sb == s_)
    if m.any(): R[z_, s_] = rad[m].max()
ro = np.nanmin(np.where(np.isnan(R), np.inf, R), axis=1); ro[~np.isfinite(ro)] = 0
ro = np.convolve(np.pad(ro, 1, mode='edge'), np.ones(3) / 3, mode='valid')
zs = lo[2] + (np.arange(NZ) + 0.5) / NZ * H
floor = lo[2] + max(1.5 * W, 0.04 * H)
rc = ro - W
ok = (zs > floor) & (rc > 0.02)
if ok.sum() < 3: print('HOLLOW_SKIP', json.dumps({'reason': 'no room for a cavity', 'wall': W})); sys.exit(0)
rows = [(floor, rc[ok][0])] + [(z, r) for z, r in zip(zs[ok], rc[ok])] + [(hi[2] + 0.05, rc[ok][-1])]
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); S = 48; ring = []
for z, r in rows: ring.append([bm.verts.new(Vector((c[0] + math.cos(2 * math.pi * i / S) * r, c[1] + math.sin(2 * math.pi * i / S) * r, z))) for i in range(S)])
for j in range(len(ring) - 1):
  for i in range(S):
    f = bm.faces.new((ring[j][i], ring[j][(i + 1) % S], ring[j + 1][(i + 1) % S], ring[j + 1][i]))
    for l, (di, dj) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = ((i + di) / S * 3, (rows[j + dj][0] - lo[2]) / max(H, 1e-3))
bm.faces.new(ring[0][::-1]); bm.faces.new(ring[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('cutter'); bm.to_mesh(me); cut = bpy.data.objects.new('cutter', me); sc.collection.objects.link(cut)
for o in ms:
  # weld UV-seam splits first (image-to-3D exports are cut along every seam; exact booleans need closed surfaces)
  bm_ = bmesh.new(); bm_.from_mesh(o.data); bmesh.ops.remove_doubles(bm_, verts=bm_.verts, dist=1e-5); bm_.to_mesh(o.data); bm_.free()
  cut.data.materials.clear(); cut.data.materials.append(o.active_material)
  b = o.modifiers.new('hollow', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = cut; b.solver = 'EXACT'
  try: b.use_hole_tolerant = True
  except Exception: pass
  bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='hollow')
bpy.data.objects.remove(cut, do_unlink=True)
for o in sc.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True)
print('HOLLOW_DONE', json.dumps({**ACT, 'cut': True, 'wall_m': round(W, 4), 'floor_m': round(float(floor - lo[2]), 3), 'mouth_r': round(float(rc[ok][-1]), 3), 'max_r': round(float(rc[ok].max()), 3)}))
