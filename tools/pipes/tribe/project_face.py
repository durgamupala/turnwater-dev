# Project a sharp portrait onto a rigged person's own head texture (20 Dec: TRELLIS head grafts sat too low/high and cut
# the face open; the portrait is headshot.py's front ortho frame of THIS body passed through Z-Image img2img, so it lines
# up with the body pixel for pixel). Front-facing head texels take the portrait, faded by facing angle and at the neck.
#   blender -b -P project_face.py -- BODY_bl.glb PORTRAIT.png OUT_bl.glb [report.json]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SRC, IMG, OUT = A[:3]; REP = A[3] if len(A) > 3 else ''
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
# same frame as headshot.py (rest pose: skinned meshes sit at their data coords)
allz = np.concatenate([np.array([(o.matrix_world @ v.co).z for v in o.data.vertices]) for o in meshes])
top = float(allz.max())
hb = arm.matrix_world @ arm.pose.bones['Head'].head
fw = Vector((0, 0, 0))
for sd in ('_l', '_r'): fw += (arm.matrix_world @ arm.pose.bones['ball' + sd].head) - (arm.matrix_world @ arm.pose.bones['foot' + sd].head)
fw.z = 0; fw.normalize()
side = (top - hb.z) * 2.6 + 0.06
tgt = np.array([hb.x, hb.y, top - side * 0.47])
right = np.array((-fw).cross(Vector((0, 0, 1))))
F = np.array(fw); bot = top - 0.97 * side
from PIL import Image
P = np.asarray(Image.open(IMG).convert('RGB')).astype(np.float32) / 255.0; PH, PW = P.shape[:2]
SRGB = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)   # Blender float pixels are linear
P = SRGB(P)
rep = {'side': round(side, 3), 'objects': []}
for o in meshes:
  me = o.data; img = None
  for m in me.materials:
    if m and m.use_nodes:
      for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and n.outputs['Color'].is_linked:
          for l in n.outputs['Color'].links:
            if l.to_socket.name == 'Base Color': img = n.image
  if img is None or not me.uv_layers: continue
  W, H = img.size; T = np.empty(W * H * img.channels, np.float32); img.pixels.foreach_get(T); T = T.reshape(H, W, -1)
  if os.environ.get('CRACKS', '1') == '1':
    from scipy.ndimage import median_filter
    L_ = T[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    med = median_filter(L_, size=9)
    crack = (L_ < 0.5 * med) & (med > 0.03)
    if crack.any():
      for ch in range(3): T[..., ch] = np.where(crack, median_filter(T[..., ch], size=9), T[..., ch])
      img.pixels.foreach_set(T.ravel()); img.update(); img.pack()
    rep.setdefault('cracks', {})[o.name] = int(crack.sum())
  mw = o.matrix_world; V = np.array([tuple(mw @ v.co) for v in me.vertices])
  me.calc_loop_triangles(); uvl = me.uv_layers.active.data
  acc = np.zeros((H, W), np.float32); col = np.zeros((H, W, 3), np.float32)
  rel = V - tgt; ix = (rel @ right / side + 0.5) * PW; iy = (0.5 - rel[:, 2] / side) * PH
  nrm = np.array([tuple((mw.to_3x3() @ p.normal).normalized()) for p in me.polygons])
  n_tri = 0; painted_polys = []
  for lt in me.loop_triangles:
    vi = lt.vertices; z = V[list(vi), 2]
    if z.max() < bot + 0.02 * side: continue
    face = float(nrm[lt.polygon_index] @ F)
    if face < 0.12: continue
    uv = np.array([tuple(uvl[li].uv) for li in lt.loops]) * [W, H]
    x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H - 1)
    if x1 < x0 or y1 < y0 or (x1 - x0) * (y1 - y0) > 40000: continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    a, b, c = uv; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(d) < 1e-9: continue
    l1 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / d
    l2 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / d; l3 = 1 - l1 - l2
    ins = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
    if not ins.any(): continue
    k = [vi[0], vi[1], vi[2]]
    px = l1 * ix[k[0]] + l2 * ix[k[1]] + l3 * ix[k[2]]; py = l1 * iy[k[0]] + l2 * iy[k[1]] + l3 * iy[k[2]]
    pz = l1 * V[k[0], 2] + l2 * V[k[1], 2] + l3 * V[k[2], 2]
    ok = ins & (px >= 0) & (px < PW - 1) & (py >= 0) & (py < PH - 1)
    if not ok.any(): continue
    w = np.clip((face - 0.12) / 0.33, 0, 1) * np.clip((pz - bot - 0.02 * side) / (0.12 * side), 0, 1)
    # fade at the frame's left/right edges too
    w = w * np.clip(np.minimum(px, PW - 1 - px) / (0.06 * PW), 0, 1)
    smp = P[np.clip(py.astype(int), 0, PH - 1), np.clip(px.astype(int), 0, PW - 1)]
    ys, xs = np.nonzero(ok); gyi, gxi = ys + y0, xs + x0
    ww = w[ok]; keep = ww > acc[gyi, gxi]
    acc[gyi[keep], gxi[keep]] = ww[keep]; col[gyi[keep], gxi[keep]] = smp[ok][keep]
    n_tri += 1; painted_polys.append(lt.polygon_index)
  m_ = acc > 0
  if not m_.any(): continue
  # brightness match portrait -> body on the strongly projected texels (img2img lifts or drops exposure)
  lum = lambda c: c @ np.array([0.2126, 0.7152, 0.0722])
  strong = acc > 0.6
  # per-channel match to the body's own face texels (the concept's skin tone; Z-Image portraits come out warm/orange)
  # brightness match to the body's own face texels, and 15% less saturation (Z-Image portraits come out warm/orange;
  # a per-channel match to the clay face made it worse)
  gl = float(np.clip(np.median(lum(T[..., :3][strong])) / max(1e-4, np.median(lum(col[strong]))), 0.8, 1.25)) if strong.sum() > 50 else 1.0
  gray = lum(col)[..., None]; col = gray + (col - gray) * 0.85; g = np.full(3, gl)
  a_ = acc[..., None]
  T[..., :3] = T[..., :3] * (1 - a_) + np.clip(col * g, 0, 1) * a_
  # image-to-3D atlases share texels between the face and far parts (back of head, legs showed portrait stripes), so
  # the painted polygons get their own material + texture copy; everything else keeps the untouched original
  imgB = img.copy(); imgB.name = img.name + '_face'; imgB.pixels.foreach_set(T.ravel()); imgB.update(); imgB.pack()
  painted = set(painted_polys)
  for mi, mat in enumerate(list(me.materials)):
    if not mat: continue
    matB = mat.copy(); matB.name = mat.name + '_face'
    for n in matB.node_tree.nodes:
      if n.type == 'TEX_IMAGE' and n.image == img: n.image = imgB
    me.materials.append(matB); nb = len(me.materials) - 1
    for pi in painted:
      if me.polygons[pi].material_index == mi: me.polygons[pi].material_index = nb
  rep['objects'].append({'name': o.name, 'tris': n_tri, 'texels': int(m_.sum()), 'gain': [round(float(x), 3) for x in g]})
print('PROJECT', json.dumps(rep))
if REP: json.dump(rep, open(REP, 'w'), indent=1)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB')
