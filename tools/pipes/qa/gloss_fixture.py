# Test animal for the per-region roughness check (qa/gloss_regions_test.sh), Blender CPU:
#   blender -b -P gloss_fixture.py -- OUT.glb SAMPLES.json
# A small quadruped from primitives (body, four legs, neck, head with snout, tail) joined into ONE mesh with ONE
# material, like an image-to-3D animal: albedo and roughness are textures baked (Cycles, emission) from procedural
# features placed in 3D -- dark eyes, dark nose leather and mouth line, plus dark coat markings on the back and
# shoulder that must stay matte; the source roughness carries a broad baked 'wet sheen' patch on the flank (the
# reason for the floor) and glossy eyes. SAMPLES.json: the UV under each feature, for gloss_check.py.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; OUT, SAMP = A[0], A[1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def ell(loc, sc_, seg=48):
  bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc); o = bpy.context.object; o.scale = sc_; return o
def cyl(loc, r, d, rot=(0, 0, 0)):
  bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=d, location=loc, rotation=rot); return bpy.context.object
parts = [ell((0, 0, 0.78), (0.24, 0.62, 0.26)), ell((0, -0.6, 0.95), (0.1, 0.16, 0.13)), ell((0, -0.8, 1.05), (0.11, 0.2, 0.11), 64),
         cyl((0, 0.66, 0.82), 0.025, 0.3, (1.2, 0, 0))]
for x in (-0.14, 0.14):
  for y in (-0.38, 0.4): parts.append(cyl((x, y, 0.3), 0.05, 0.6))
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join()
ob = bpy.context.object; ob.name = 'test_animal'
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris()
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
# features (centre, radius, albedo sRGB, roughness)
COAT = (0.42, 0.28, 0.15); COAT_R = 0.55
F = {'eye_L': ((0.0955, -0.76, 1.10), 0.022, (0.02, 0.015, 0.01), 0.15), 'eye_R': ((-0.0955, -0.76, 1.10), 0.022, (0.02, 0.015, 0.01), 0.15),
     'nose': ((0.0, -0.995, 1.07), 0.03, (0.04, 0.035, 0.03), 0.35),
     'back_marking': ((0.0, 0.05, 1.04), 0.07, (0.05, 0.04, 0.03), 0.55), 'shoulder_marking': ((0.22, -0.3, 0.85), 0.06, (0.05, 0.04, 0.03), 0.55),
     'flank_sheen': ((-0.24, 0.1, 0.78), 0.12, COAT, 0.2)}
def bake(name, value_of):
  im = bpy.data.images.new(name, 1024, 1024); im.colorspace_settings.name = 'sRGB' if name == 'albedo' else 'Non-Color'
  m = bpy.data.materials.new('bake_' + name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
  out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); geo = nt.nodes.new('ShaderNodeNewGeometry')
  col = nt.nodes.new('ShaderNodeRGB'); col.outputs[0].default_value = tuple(value_of(None)) + (1,); cur = col.outputs[0]
  for k, (c, r, alb, rough) in F.items():
    if k == 'flank_sheen' and name == 'albedo': continue
    d = nt.nodes.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; d.inputs[1].default_value = c; nt.links.new(geo.outputs['Position'], d.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = r; mr.inputs['From Max'].default_value = r * 1.08
    mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0; nt.links.new(d.outputs['Value'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(mr.outputs['Result'], mx.inputs['Factor'])
    nt.links.new(cur, mx.inputs[6]); mx.inputs[7].default_value = tuple(value_of(k)) + (1,); cur = mx.outputs[2]
  nt.links.new(cur, em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
  tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = im; nt.nodes.active = tn
  ob.data.materials.clear(); ob.data.materials.append(m)
  sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'; sc.render.bake.margin = 4
  bpy.ops.object.bake(type='EMIT'); return im
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
alb = bake('albedo', lambda k: lin(COAT if k is None else F[k][2]))   # emission is linear; the image is stored sRGB
rgh = bake('rough', lambda k: [COAT_R if k is None else F[k][3]] * 3)
for im in (alb, rgh): im.pack()
m = bpy.data.materials.new('animal'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = alb; nt.links.new(ta.outputs['Color'], bs.inputs['Base Color'])
if os.environ.get('GLOSS_FIXTURE_SCALAR') == '1': bs.inputs['Roughness'].default_value = 0.4   # a material with one roughness value
else:
  tr = nt.nodes.new('ShaderNodeTexImage'); tr.image = rgh; sp = nt.nodes.new('ShaderNodeSeparateColor')
  nt.links.new(tr.outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], bs.inputs['Roughness'])
ob.data.materials.clear(); ob.data.materials.append(m)
for o in list(bpy.data.materials):
  if o.name.startswith('bake_'): bpy.data.materials.remove(o)
# UV under each feature centre: nearest surface point, barycentric over its triangle
bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv.active; bvh = BVHTree.FromBMesh(bm)
samples = {}
for k, (c, r, _, _) in F.items():
  pts = [Vector(c)] if k.startswith(('eye', 'nose')) else [Vector(c) + Vector(d) * 0.3 * r for d in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0))]
  for i, p in enumerate(pts):
    loc, nrm, fi, dist = bvh.find_nearest(p); f = bm.faces[fi]; vs = [l.vert.co for l in f.loops]
    from mathutils.geometry import barycentric_transform
    uv = barycentric_transform(loc, vs[0], vs[1], vs[2], *[Vector((l[uvl].uv[0], l[uvl].uv[1], 0)) for l in f.loops])
    samples['%s_%d' % (k, i)] = {'uv': [uv[0], uv[1]], 'dist_m': round(dist, 4)}
json.dump({'samples': samples, 'features': {k: {'centre': v[0], 'radius': v[1], 'rough_src': v[3]} for k, v in F.items()}}, open(SAMP, 'w'), indent=1)
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True)
print('FIXTURE', OUT, len(samples), 'samples')
