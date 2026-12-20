# Fur collar as crossed alpha cards (hair-thread lessons: +-50 deg crossed cards, alpha MASK .35, normals 0.8 outward,
# colour bled under alpha, weights copied from the nearest collar vertex). Shells read as a felt mat up close.
#   blender -b -P fur_cards.py -- IN.glb ATLAS.png OUT.glb   env FUR_BASE fur_collar_ama, FUR_N 1300, FUR_LEN "0.025,0.04",
#       FUR_LIFT .28 (edge tufts .6 + crossed; inner tufts lie combed down, one card), FUR_UNDER '58,40,28' base colour,
#       FUR_BASE_RATIO (decimate the collar base under the cards, e.g. .12),
#       FUR_COLS atlas columns (match fur_atlas), FUR_SEG1 1 = inner cards one segment (2 tris),
#       FUR_UNDER_TEX 1 = base colour from the shell fur image (else flat FUR_UNDER),
#       FUR_W 0.016, FUR_KEEP_SHELLS "0" (shell indices kept, '' = none), FUR_EDGE 3 (boundary face weight)
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector, kdtree
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
BN = E('FUR_BASE', 'fur_collar_ama'); base = bpy.data.objects[BN]; arm = base.find_armature() or next(o for o in bpy.data.objects if o.type == 'ARMATURE')
keep = [k for k in E('FUR_KEEP_SHELLS', '0').split(',') if k != '']
shimg = None  # the shells' fur image doubles as the under-coat colour (shells share the base UVs)
for o in bpy.data.objects:
  if o.type == 'MESH' and o.name.startswith(BN + '_fur') and o.data.materials:
    shimg = next((nd.image for nd in o.data.materials[0].node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image), None)
    if shimg: break
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(BN + '_fur')]:
  if o.name[len(BN) + 4:] not in keep: bpy.data.objects.remove(o)
M = np.array(base.matrix_world); me = base.data; nv = len(me.vertices)
V = np.array([v.co[:] for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
bnd = {v.index for v in bm.verts if v.is_boundary}
fi = np.array([[v.index for v in f.verts][:3] for f in bm.faces]); fc = V[fi].mean(1)
fn = np.cross(V[fi[:, 1]] - V[fi[:, 0]], V[fi[:, 2]] - V[fi[:, 0]]); ar = np.linalg.norm(fn, axis=1) * 0.5; fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-9)[:, None]
# outward = away from the body axis (spine line through the collar centre), with an upward share on the shoulders
ctr = V.mean(0); rad = fc - np.array([ctr[0], ctr[1], fc[:, 2].mean() - 0.3]); rad /= np.linalg.norm(rad, axis=1)[:, None]
flip = (fn * rad).sum(1) < 0; fn[flip] *= -1
w = ar * np.where([any(v.index in bnd for v in f.verts) for f in bm.faces], float(E('FUR_EDGE', '2')), 1.0); w /= w.sum()
rng = np.random.default_rng(11); N = int(E('FUR_N', '1300')); Lr = [float(x) for x in E('FUR_LEN', '0.03,0.05').split(',')]; W0 = float(E('FUR_W', '0.022'))
pick = rng.choice(len(fi), N, p=w); kd = kdtree.KDTree(nv)
for i, p in enumerate(V): kd.insert(p, i)
kd.balance()
verts, faces, uvs, nrm, root_of = [], [], [], [], []
down = np.array([0, 0, -1.0]); c50, s50 = math.cos(math.radians(50)), math.sin(math.radians(50))
isedge = np.array([any(v.index in bnd for v in f.verts) for f in bm.faces]); LIFT = float(E('FUR_LIFT', '0.28'))
for j, f in enumerate(pick):
  b = rng.dirichlet([1, 1, 1]); p = (V[fi[f]] * b[:, None]).sum(0); n = fn[f]; edge = isedge[f]
  comb = down - n * (down @ n); comb = comb / np.linalg.norm(comb) if np.linalg.norm(comb) > 0.2 else rng.normal(0, 1, 3)
  lift = 0.6 if edge else LIFT; d = comb * (1 - lift) + n * lift + rng.normal(0, 0.18, 3); d /= np.linalg.norm(d); L = rng.uniform(*Lr) * (1.15 if edge else 1)
  mid = p + n * 0.003 + d * L * 0.5; d2 = d + down * 0.35; d2 /= np.linalg.norm(d2); tip = mid + d2 * L * 0.5; root = p + n * float(E('FUR_ROOT_OFS', '0.0015'))  # negative buries the dense root band under the under-coat
  t = np.cross(n, d); t /= max(np.linalg.norm(t), 1e-9); bb = np.cross(d, t); NC = int(E('FUR_COLS', '4')); col = rng.integers(0, NC); u0, u1 = col / NC + 0.002, (col + 1) / NC - 0.002
  for sgn in ((1, -1) if edge else (0,)):
    ax = (t * c50 + bb * s50 * sgn) if sgn else t; cn = np.cross(ax, d); cn /= max(np.linalg.norm(cn), 1e-9); vn = 0.2 * cn * np.sign(cn @ n or 1) + 0.8 * n; vn /= np.linalg.norm(vn)
    k = len(verts)
    pts = ((root, 0.0, W0), (mid, 0.5, W0 * 0.95), (tip, 1.0, W0 * 0.8)) if (edge or E('FUR_SEG1', '0') != '1') else ((root, 0.0, W0), (p + n * 0.002 + d * L * 0.95 + down * L * 0.12, 1.0, W0 * 0.85))
    for q, vv, ww in pts:
      verts += [tuple(q - ax * ww / 2), tuple(q + ax * ww / 2)]; uvs += [(u0, vv), (u1, vv)]; nrm += [tuple(vn)] * 2; root_of += [p, p]
    faces += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(len(pts) - 1)]
cm = bpy.data.meshes.new('fur_cards'); cm.from_pydata(verts, [], faces); cm.update()
uv = cm.uv_layers.new(name='UVMap')
for poly in cm.polygons:
  for li in poly.loop_indices: uv.data[li].uv = uvs[cm.loops[li].vertex_index]
cm.normals_split_custom_set_from_vertices(nrm)
co = bpy.data.objects.new('fur_cards', cm); bpy.context.scene.collection.objects.link(co)
# weights: copy from the collar vertex nearest each tuft root (whole tuft moves with its root)
names = [g.name for g in base.vertex_groups]; gs = {g.index: co.vertex_groups.new(name=g.name) for g in base.vertex_groups}
for vi, rp in enumerate(root_of):
  _, bi, _ = kd.find(Vector(rp))
  for ge in me.vertices[bi].groups:
    if ge.weight > 1e-4: gs[ge.group].add([vi], ge.weight, 'REPLACE')
co.parent = arm; co.matrix_parent_inverse = arm.matrix_world.inverted(); mod = co.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
uc = [float(x) / 255 for x in E('FUR_UNDER', '58,40,28').split(',')]
for m in base.data.materials:
  bsd = next((nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
  if bsd:
    for l in list(bsd.inputs['Base Color'].links): m.node_tree.links.remove(l)
    bsd.inputs['Base Color'].default_value = (uc[0] ** 2.2, uc[1] ** 2.2, uc[2] ** 2.2, 1); bsd.inputs['Roughness'].default_value = 0.9
    if shimg is not None and E('FUR_UNDER_TEX', '1') == '1':
      ti = m.node_tree.nodes.new('ShaderNodeTexImage'); ti.image = shimg; m.node_tree.links.new(ti.outputs['Color'], bsd.inputs['Base Color'])
mat = bpy.data.materials.new('fur_cards'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(A[1]); tx.image.name = 'fur_cards_atlas'
nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.35
nt.links.new(tx.outputs['Alpha'], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs['Alpha'])
bs.inputs['Roughness'].default_value = 0.62; mat.use_backface_culling = False
try: mat.surface_render_method = 'DITHERED'
except Exception: mat.blend_method = 'CLIP'
cm.materials.append(mat)
br = float(E('FUR_BASE_RATIO', '1'))
if br < 1:  # under-coat only shows between tufts: thin it here (weld first) and floor it in thin_rest (THIN_MIN fur_collar_ama:1)
  bm2 = bmesh.new(); bm2.from_mesh(base.data); bmesh.ops.remove_doubles(bm2, verts=bm2.verts, dist=0.0002); bm2.to_mesh(base.data); bm2.free()
  dm = base.modifiers.new('dec', 'DECIMATE'); dm.ratio = br; am = [x for x in base.modifiers if x.type == 'ARMATURE']
  for x in am: x.show_viewport = False
  bpy.context.view_layer.objects.active = base; bpy.ops.object.modifier_apply(modifier='dec')
  for x in am: x.show_viewport = True
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_skins=True, export_animations=False, export_image_format='AUTO')
print('FUR_CARDS', N, 'tufts', sum(2 for f in faces), 'tris kept shells', keep)
