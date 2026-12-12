# OBJ from mh_body.py -> glb (Z up, faces -Y like the game's skeleton), skin + eye materials, smooth shading, optional
# preview render.  blender -b -P to_glb.py -- IN.obj OUT.glb [PREVIEW.png] [SKIN_ALBEDO.png]
import bpy, sys, os, math
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]; PREV = A[2] if len(A) > 2 and A[2] != '-' else None
TEX = A[3] if len(A) > 3 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=IN)   # MakeHuman: Y up, faces +Z -> Blender Z up, faces -Y
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # importer puts the Y-up turn on the object
for p in o.data.polygons: p.use_smooth = True
def mat(name, col, rough, tex=None):
  m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
  b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
  b.inputs['Specular IOR Level'].default_value = 0.2   # glTF specularFactor = 2x this: 0.4, real skin 0.35-0.5 (0.7 read as a wet film, glb_audit 12 Dec)
  if name == 'skin':
    b.inputs['Subsurface Weight'].default_value = 0.15; b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
    b.inputs['Subsurface Scale'].default_value = 0.01
  if tex:
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex)
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
  return m
for s in o.material_slots:
  if s.material and s.material.name.startswith('eye'): s.material = mat('eye', (0.6, 0.6, 0.6), 0.2)
  else: s.material = mat('skin', (0.42, 0.27, 0.19), 0.5, TEX)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import eyes; eyes.apply(o)   # real eyes, not grey balls
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_apply=True)
print('TO_GLB', OUT, len(o.data.vertices))
if PREV:
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.device = 'CPU'
  sc.render.resolution_x, sc.render.resolution_y = 900, 900
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
  w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
  h = max(v.co.z for v in o.data.vertices)
  for i, ang in enumerate([0, 90]):
    pass
  L = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(L); L.data.energy = 3
  L.rotation_euler = (math.radians(50), 0, math.radians(-30))
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
  cam.data.type = 'ORTHO'; cam.data.ortho_scale = h * 1.15
  # three views side by side: front, side, back (duplicate the body)
  import mathutils
  for k, rz in enumerate([math.pi / 2, 0, -math.pi / 2]):
    if k == 0: c = o
    else: c = o.copy(); c.data = o.data; sc.collection.objects.link(c)
    c.rotation_euler = (0, 0, rz - math.pi / 2); c.location = ((k - 1) * h * 0.45, 0, 0)
  cam.data.ortho_scale = h * 1.45; cam.location = (0, -10, h / 2); cam.rotation_euler = (math.pi / 2, 0, 0)
  sc.render.resolution_x = 1350
  sc.render.filepath = PREV; bpy.ops.render.render(write_still=True)
