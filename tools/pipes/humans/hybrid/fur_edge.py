# Fur collar edge (20 Dec, dressed Ama v6): shell fur alone reads as a flat felt mat up close (no loose hairs at the
# edge, one tone). Adds (1) strand CARDS along every open edge of the collar base mesh, leaning out from the edge and
# down, alpha strand texture with lighter tips; (2) FUR_TIPS extra outer shells with a lighter tint and sparser cut.
# Round trip on a glTF-safe dressed glb (scan_dress.py output): everything else passes through untouched.
#   blender -b -P fur_edge.py -- IN.glb OUT.glb      env FUR_PREFIX fur_collar, FUR_STEP_MM 5, FUR_LEN_MM 22,
#   FUR_W_MM 7, FUR_TIPS 2, FUR_TIP_MM 3, FUR_TIP_LIGHT 1.35, FUR_RGB "92,66,44" (sRGB root colour)
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]
E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
PRE = E('FUR_PREFIX', 'fur_collar')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
base = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(PRE) and '_fur' not in o.name[len(PRE):])
shells = sorted([o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(PRE) and '_fur' in o.name[len(PRE):]], key=lambda o: o.name)
rng = np.random.default_rng(11)
# strand atlas: 16 tapered, slightly wavy strands per card, root colour -> lighter tips
def strand_tex(name, light):
  W_, H_ = 256, 1024; img = np.zeros((H_, W_, 4), np.float32)
  root = np.array([(float(x) / 255) for x in E('FUR_RGB', '92,66,44').split(',')], np.float32)
  for s in range(16):
    x0 = rng.uniform(8, W_ - 8); ln = rng.uniform(0.55, 1.0); wv = rng.uniform(-10, 10); wd = rng.uniform(2.5, 5)
    tint = root * rng.uniform(0.75, 1.25)
    for y in range(int(H_ * ln)):
      t = y / H_; x = x0 + wv * t * t + 3 * math.sin(t * 9 + s); w = wd * (1 - t / ln) + 0.6
      xs = np.arange(max(0, int(x - w - 1)), min(W_, int(x + w + 2)))
      a = np.clip(1 - np.abs(xs - x) / w, 0, 1)
      col = np.clip(tint * (1 + (light - 1) * (t / ln)), 0, 1)   # tips lighter
      m = a > img[y, xs, 3]; img[y, xs[m], :3] = col; img[y, xs[m], 3] = a[m]
  im = bpy.data.images.new(name, W_, H_, alpha=True); im.pixels.foreach_set(img[::-1].ravel()); im.pack(); return im
def mask_mat(name, im, cutoff=0.4):
  mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; b = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
  lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = cutoff
  sb = nt.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1.0
  nt.links.new(t.outputs['Alpha'], lt.inputs[0]); nt.links.new(lt.outputs[0], sb.inputs[1]); nt.links.new(sb.outputs[0], b.inputs['Alpha'])
  b.inputs['Roughness'].default_value = 0.75
  try: b.inputs['Specular IOR Level'].default_value = 0.15
  except KeyError: pass
  try: mat.surface_render_method = 'DITHERED'
  except Exception: pass
  mat.use_backface_culling = False
  return mat
# (1) edge cards
import bmesh
bm = bmesh.new(); bm.from_mesh(base.data); bm.normal_update(); bm.verts.ensure_lookup_table()
mw = base.matrix_world; nm3 = mw.to_3x3().inverted().transposed()
dl = bm.verts.layers.deform.active; gnames = {g.index: g.name for g in base.vertex_groups}
bedges = [e for e in bm.edges if e.is_boundary]
step = float(E('FUR_STEP_MM', '5')) / 1000; L0 = float(E('FUR_LEN_MM', '22')) / 1000; Wc = float(E('FUR_W_MM', '7')) / 1000
V, F, UV, WT = [], [], [], []
for e in bedges:
  a, b = e.verts; pa, pb = mw @ a.co, mw @ b.co; el = (pb - pa).length
  f = e.link_faces[0]; fc = mw @ f.calc_center_median(); n = (nm3 @ f.normal).normalized()
  mid = (pa + pb) / 2; tdir = (pb - pa).normalized(); out = (mid - fc); out = (out - tdir * out.dot(tdir)).normalized()   # away from the cloth, in its surface
  k = max(1, int(round(el / step)))
  for j in range(k):
    t = (j + rng.uniform(0, 1)) / k; p = pa.lerp(pb, t)
    ln = L0 * rng.uniform(0.6, 1.25)
    d = (out * 0.8 + Vector((0, 0, -0.55)) + n * 0.35 + Vector(rng.normal(0, 0.15, 3))).normalized()
    side = d.cross(n).normalized() * Wc / 2
    r0 = p - d * 0.004   # root tucked under the edge
    i0 = len(V); V += [r0 - side, r0 + side, r0 + d * ln + side, r0 + d * ln - side]
    F.append((i0, i0 + 1, i0 + 2, i0 + 3)); u0 = rng.uniform(0, 0.75)
    UV += [(u0, 0), (u0 + 0.25, 0), (u0 + 0.25, 1), (u0, 1)]
    src = a if t < 0.5 else b; WT += [dict((gnames[g], w) for g, w in src[dl].items())] * 4 if dl else [{}] * 4
bm.free()
me = bpy.data.meshes.new(PRE + '_edge'); me.from_pydata([tuple(v) for v in V], [], F); me.update()
ul = me.uv_layers.new(name='UVMap')
for p in me.polygons:
  for li, vi in zip(p.loop_indices, p.vertices): ul.data[li].uv = UV[vi]
eo = bpy.data.objects.new(PRE + '_edge', me); bpy.context.scene.collection.objects.link(eo)
for g in base.vertex_groups: eo.vertex_groups.new(name=g.name)
for vi, d in enumerate(WT):
  for nmn, w in d.items(): eo.vertex_groups[nmn].add([vi], w, 'REPLACE')
me.materials.append(mask_mat('fur_edge_strands', strand_tex('fur_edge_strands', float(E('FUR_TIP_LIGHT', '1.35')))))
eo.parent = arm; am = eo.modifiers.new('arm', 'ARMATURE'); am.object = arm
for p in me.polygons: p.use_smooth = True
print('FUR_EDGE cards', len(F), 'on', len(bedges), 'open edges')
# (2) lighter, sparser tip shells beyond the outermost shell
if shells:
  so = shells[-1]; prev = shells[-2] if len(shells) > 1 else base
  for k in range(int(E('FUR_TIPS', '2'))):
    c = so.copy(); c.data = so.data.copy(); bpy.context.scene.collection.objects.link(c); c.name = '%s_furtip%d' % (PRE, k)
    off = float(E('FUR_TIP_MM', '3')) / 1000 * (k + 1)
    for v in c.data.vertices: v.co = v.co + v.normal * off
    m0 = so.data.materials[0]; im0 = next((n.image for n in m0.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None)
    if im0 is not None:
      w_, h_ = im0.size; px = np.empty(w_ * h_ * 4, np.float32); im0.pixels.foreach_get(px); px = px.reshape(-1, 4)
      px[:, :3] = np.clip(px[:, :3] * float(E('FUR_TIP_LIGHT', '1.35')), 0, 1)
      ni = bpy.data.images.new('%s_tip%d' % (PRE, k), w_, h_, alpha=True); ni.pixels.foreach_set(px.ravel()); ni.pack()
      c.data.materials.clear(); c.data.materials.append(mask_mat('fur_tip_%d' % k, ni, cutoff=0.75 + 0.1 * k))
  print('FUR_EDGE tip shells', int(E('FUR_TIPS', '2')))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='AUTO')
print('FUR_EDGE_DONE', OUT); os._exit(0)
