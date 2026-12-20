# Give the D body (shown in the low neckline / anywhere the scan had clothes) real skin: colour from the nearest scan
# skin texels, smoothed over the D mesh, times fine pore noise; baked to a texture + normal map on D's own UVs.
#   blender -b -P dbody_skin.py -- IN.glb TEX OUT.glb   env DS_RES 2048, DS_SMOOTH 12, DS_NOISE .10, DS_BUMP .25
import bpy, bmesh, sys, os, numpy as np
from mathutils.kdtree import KDTree
from PIL import Image
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
db = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('dress_body'))
Image.MAX_IMAGE_PIXELS = None; T = np.asarray(Image.open(A[1]).convert('RGB').resize((2048, 2048))).astype(np.float32) / 255
hair = {i for i, m in enumerate(so.data.materials) if m and ('hair' in m.name or 'band' in m.name)}
uv = so.data.uv_layers.active.data; Ms = so.matrix_world; pts = []; cols = []
for p in so.data.polygons:
  if p.material_index in hair: continue
  u = np.mean([uv[li].uv[0] for li in p.loop_indices]); v = np.mean([uv[li].uv[1] for li in p.loop_indices])
  c = T[min(2047, max(0, int((1 - v) * 2048))), min(2047, max(0, int(u * 2048)))]
  if c[0] > c[2] + .03 and c.sum() > .25:  # skin-like only
    pts.append(Ms @ p.center); cols.append(c)
cols = np.array(cols); kd = KDTree(len(pts))
for i, p in enumerate(pts): kd.insert(p, i)
kd.balance()
me = db.data; Md = db.matrix_world; nv = len(me.vertices); vc = np.zeros((nv, 3), np.float32)
for v in me.vertices:
  near = kd.find_n(Md @ v.co, 24); w = np.array([1 / (d + .01) for _, _, d in near]); vc[v.index] = (cols[[i for _, i, _ in near]] * w[:, None]).sum(0) / w.sum()
ed = np.array([e.vertices[:] for e in me.edges])
for _ in range(int(E('DS_SMOOTH', '12'))):
  s = vc.copy(); c = np.ones(nv); np.add.at(s, ed[:, 0], vc[ed[:, 1]]); np.add.at(s, ed[:, 1], vc[ed[:, 0]]); np.add.at(c, ed[:, 0], 1); np.add.at(c, ed[:, 1], 1); vc = s / c[:, None]
ca = me.color_attributes.new('skinvc', 'FLOAT_COLOR', 'POINT'); a = np.ones((nv, 4), np.float32); a[:, :3] = vc ** 2.2
ca.data.foreach_set('color', a.ravel())
# material: vc x pore noise, bump
R = int(E('DS_RES', '2048')); m = bpy.data.materials.new('dbody_skin'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
b = N['Principled BSDF']; att = N.new('ShaderNodeVertexColor'); att.layer_name = 'skinvc'
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 6
nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 60; nz2.inputs['Detail'].default_value = 3
mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1 - float(E('DS_NOISE', '.10')); mr.inputs['To Max'].default_value = 1 + float(E('DS_NOISE', '.10'))
L.new(nz2.outputs['Fac'], mr.inputs['Value'])
mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
L.new(att.outputs['Color'], mul.inputs[6]); L.new(mr.outputs['Result'], mul.inputs[7])
L.new(mul.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55
bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = float(E('DS_BUMP', '.25')); bp.inputs['Distance'].default_value = .0005
L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
db.data.materials.clear(); db.data.materials.append(m)
# bake diffuse colour + normal to images on D's UVs
sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
for o in bpy.data.objects: o.select_set(False)
db.select_set(True); bpy.context.view_layer.objects.active = db
imgs = {}
for kind in ('DIFFUSE', 'NORMAL'):
  im = bpy.data.images.new('db_' + kind.lower(), R, R); imgs[kind] = im
  tn = N.new('ShaderNodeTexImage'); tn.image = im; N.active = tn
  if kind == 'DIFFUSE': sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
  else: im.colorspace_settings.name = 'Non-Color'
  sc.render.bake.margin = 16
  bpy.ops.object.bake(type=kind); im.pack(); N.remove(tn)
# swap to the baked images (glTF-exportable)
for n in [n for n in N if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL')]: N.remove(n)
td = N.new('ShaderNodeTexImage'); td.image = imgs['DIFFUSE']; L.new(td.outputs['Color'], b.inputs['Base Color'])
tnm = N.new('ShaderNodeTexImage'); tnm.image = imgs['NORMAL']; nm = N.new('ShaderNodeNormalMap'); L.new(tnm.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
me.color_attributes.remove(me.color_attributes['skinvc'])
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_yup=True)
print('DBODY_SKIN', len(pts), 'scan samples; baked', R)
