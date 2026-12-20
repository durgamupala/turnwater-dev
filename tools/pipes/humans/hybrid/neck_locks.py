# Clear the hair locks that hung in front of Ama's neck in the scan (face/skin thread, 20 Dec). With her head turned
# in the scan, curls lay against the front/sides of the neck under the jaw; once the head is straight they stay as
# dark hair-textured patches on the throat (under real strands they read as black shards). Here: scan faces under the
# jaw and in front of the neck whose texels are hair (dark, low saturation, not skin-hued) are removed, and the fitted
# backing body under them is raised to the scan skin level and given her neck tone, so the throat reads as skin.
#   blender -b -P neck_locks.py -- RIG_bl.glb LM3D.json OUT_bl.glb
import bpy, sys, os, json
import numpy as np, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, LMJ, OUT = A[:3]; E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
bo = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_back')), None)
L = json.load(open(LMJ)); chin = np.array(L[152])
img = max((n.image for n in so.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), key=lambda i: i.size[0])
W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
Ms = np.array(so.matrix_world); me = so.data
uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
def region(p): return (p[:, 2] < chin[2] + float(E('LOCK_UP_CM', '2.5')) / 100) & (p[:, 2] > chin[2] - 0.12) & (np.abs(p[:, 0] - chin[0]) < 0.11) & (p[:, 1] < chin[1] + 0.10)
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv.active
kill = []
for f in bm.faces:
  c = Ms[:3, :3] @ np.array(f.calc_center_median()) + Ms[:3, 3]
  if not region(c[None])[0]: continue
  u = np.mean([l[uvl].uv for l in f.loops], 0); x = min(W - 1, max(0, int(u[0] * W))); y = min(H - 1, max(0, int(u[1] * H)))
  r, g, b = px[y, x, :3]; mx, mn = max(r, g, b), min(r, g, b); sat = (mx - mn) / max(mx, 1e-6); lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
  skin = (r > g * 1.04) and (g >= b * 0.85) and sat > 0.12
  if lum < float(E('LOCK_LUMA', '0.035')) and sat < 0.35 and not skin: kill.append(f)
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
rep = {'lock_faces_removed': len(kill)}
if bo is not None:
  me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ Ms[:3, :3].T + Ms[:3, 3]
  T = [tuple(t.vertices) for t in me.loop_triangles]; bvh = BVHTree.FromPolygons([Vector(v) for v in V], T)
  Mb = np.array(bo.matrix_world); Mbi = np.linalg.inv(Mb); bm2 = bo.data
  B = np.empty(len(bm2.vertices) * 3); bm2.vertices.foreach_get('co', B); B = B.reshape(-1, 3) @ Mb[:3, :3].T + Mb[:3, 3]
  bm2.update(); N = np.empty(len(bm2.vertices) * 3); bm2.vertices.foreach_get('normal', N); N = N.reshape(-1, 3) @ Mb[:3, :3].T
  rg = region(B); moved = 0; NT = [float(x) for x in E('NECK_RGB_LIN', '0.054,0.031,0.021').split(',')]
  for i in np.where(rg)[0]:
    n = N[i] / (np.linalg.norm(N[i]) + 1e-9); h = bvh.ray_cast(Vector(B[i]), Vector(n), 0.02)
    if h[0] is None:   # nothing above it within 2 cm: a hole -> raise to the level of the nearest scan skin
      q = bvh.find_nearest(Vector(B[i]), 0.03)
      if q[0] is not None: B[i] = B[i] + n * max(0.0, (np.array(q[0]) - B[i]) @ n - 0.0005); moved += 1
  Bl = np.c_[B, np.ones(len(B))] @ Mbi.T; bm2.vertices.foreach_set('co', Bl[:, :3].ravel()); bm2.update()
  if 'Color' in bm2.color_attributes:
    ca = bm2.color_attributes['Color']
    if ca.domain == 'POINT':
      for i in np.where(rg)[0]: ca.data[i].color = (*NT, 1)
    else:
      for li, l in enumerate(bm2.loops):
        if rg[l.vertex_index]: ca.data[li].color = (*NT, 1)
  rep.update({'backing_raised': moved, 'backing_toned': int(rg.sum())})
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_image_format='AUTO')
print('NECK_LOCKS', OUT, json.dumps(rep))
