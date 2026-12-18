# Front orthographic face shots of a rigged figure in its rest pose, for landmark-based face work (scan_face_tex.py):
#   blender -b -P face_shot.py -- IN.glb OUT_DIR [--tris]
# OUT_DIR/lit.png   lit render (MediaPipe landmarks need shading)
# OUT_DIR/alb.png   albedo only (emission of the base colour, Standard view): the colours the texture holds
# OUT_DIR/cam.json  ortho camera: pixel = ((x - cx) / size + 0.5) * W, ((cz - z) / size + 0.5) * H (camera at -Y looking +Y)
# --tris: OUT_DIR/tris.npz = the '<id>_scan' mesh's front head triangles (uv[T,3,2], p[T,3,3] rest world, n[T,3] face
#   normal, vn[T,3,3] vertex normals, w[T] Head weight) + tex.png (its base-colour image), so the change can be written back into the scan texture.
# The framing box comes from the skeleton's Head bone, so every figure on the game skeleton is shot the same way.
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]; TRIS = '--tris' in A
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
  if o.name.endswith('_back'): o.hide_render = True   # scan rig backing body: under the scan, never seen in front
hb = arm.data.bones['Head']; H = arm.matrix_world @ hb.head_local
SIZE = float(os.environ.get('SHOT_SIZE', '0.30')); RES = int(os.environ.get('SHOT_RES', '1024'))
cx, cz = H.x, H.z + 0.07
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.film_transparent = False
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = SIZE; cam.location = (cx, H.y - 1.5, cz); cam.rotation_euler = (np.pi / 2, 0, 0)
cam.data.clip_end = 5
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
json.dump({'cx': cx, 'cz': cz, 'size': SIZE, 'W': RES, 'H': RES, 'head': list(H)}, open(os.path.join(OUT, 'cam.json'), 'w'))
# lit
bg.inputs[0].default_value = (0.6, 0.62, 0.65, 1); bg.inputs[1].default_value = 0.5
for loc, e in (((-0.6, -1.5, 2.0), 150), ((0.8, -1.2, 1.7), 70)):
  l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = 1.5; l.location = loc; sc.collection.objects.link(l)
  l.rotation_euler = (Vector(H) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
sc.cycles.samples = 32; sc.view_settings.view_transform = 'AgX'
sc.render.filepath = os.path.join(OUT, 'lit.png'); bpy.ops.render.render(write_still=True)
# albedo: every material -> emission of its base colour input
for o in list(sc.objects):
  if o.type == 'LIGHT': bpy.data.objects.remove(o)
bg.inputs[1].default_value = 0.0
for m in bpy.data.materials:
  if not m.use_nodes: continue
  nt = m.node_tree; bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); outn = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
  if not bsdf or not outn: continue
  em = nt.nodes.new('ShaderNodeEmission'); bc = bsdf.inputs['Base Color']
  if bc.links: nt.links.new(bc.links[0].from_socket, em.inputs[0])
  else: em.inputs[0].default_value = bc.default_value
  nt.links.new(em.outputs[0], outn.inputs[0])
sc.cycles.samples = 8; sc.view_settings.view_transform = 'Standard'; sc.cycles.filter_width = 0.5
sc.render.filepath = os.path.join(OUT, 'alb.png'); bpy.ops.render.render(write_still=True)
if TRIS:
  so = next(o for o in meshes if o.name.endswith('_scan')); me = so.data; me.calc_loop_triangles()
  gi = so.vertex_groups['Head'].index; wh = np.zeros(len(me.vertices))
  for v in me.vertices:
    for g in v.groups:
      if g.group == gi: wh[v.index] = g.weight
  Mw = np.array(so.matrix_world); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
  co = co.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]
  uvl = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uvl); uvl = uvl.reshape(-1, 2)
  lt = me.loop_triangles; TV = np.array([tuple(t.vertices) for t in lt]); TL = np.array([tuple(t.loops) for t in lt])
  P = co[TV]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
  wt = wh[TV].mean(1); c = P.mean(1)
  k = (wt > 0.5) & (n[:, 1] < -0.05) & (np.abs(c[:, 0] - cx) < SIZE / 2) & (np.abs(c[:, 2] - cz) < SIZE / 2)
  _, wid = np.unique(np.round(co / 3e-4).astype(np.int64), axis=0, return_inverse=True); wid = wid.ravel()   # weld UV-split copies
  vn = np.zeros((wid.max() + 1, 3)); np.add.at(vn, wid[TV].ravel(), np.repeat(n * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)[:, None], 3, 0))
  vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); vn = vn[wid]   # area-weighted, welded: no texel seams
  np.savez(os.path.join(OUT, 'tris.npz'), uv=uvl[TL][k], p=P[k], n=n[k], vn=vn[TV][k], w=wt[k])
  mat = so.material_slots[0].material; img = next(nd.image for nd in mat.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image)
  img.filepath_raw = os.path.join(OUT, 'tex.png'); img.file_format = 'PNG'; img.save()
  print('FACE_SHOT tris', int(k.sum()), 'tex', tuple(img.size))
print('FACE_SHOT_DONE', OUT)
