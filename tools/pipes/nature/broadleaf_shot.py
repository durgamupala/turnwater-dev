# By-eye check renders for broadleaf.py trees: Cycles CPU, Poly Haven daylight sky, grass ground.
#   python3 broadleaf_shot.py -- TREE.glb HDRI.hdr GRASS.jpg OUT_PREFIX [eye|far|both] [res_pct] [samples]
# eye: one portrait per variant from a walker's eye (1.65 m) at ~1.5x tree height away (LOD0 as the game shows it near)
# far: a wooded hillside ~150 m away, 45 trees of all variants (LOD0; the game uses impostors baked from LOD0 there)
import bpy, sys, math, os, random
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; GLB, HDRI, GRASS, OUTP = A[:4]; MODE = A[4] if len(A) > 4 else 'both'
PCT = int(A[5]) if len(A) > 5 else 100; SAMP = int(A[6]) if len(A) > 6 else 48
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 24; sc.render.resolution_percentage = PCT
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast' if 'AgX - Base Contrast' in [l for l in ('AgX - Base Contrast',)] else 'None'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(HDRI)
mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
mp.inputs['Rotation'].default_value[2] = math.radians(float(os.environ.get('SUN_ROT', '200')))
nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = 1.0
var = {}
for gi, GL in enumerate(GLB.split(',')):
 bpy.ops.import_scene.gltf(filepath=GL)
 for o in list(sc.objects):
  if o.type != 'MESH' or o.get('seen'): continue
  o['seen'] = 1
  n = o.parent.name if o.parent else o.name
  if '_LOD1' in n: o.hide_render = True; o.hide_viewport = True; continue
  vi = int(n.split('_v')[-1].split('_')[0]); var[(gi, vi)] = o
  par = o.parent; mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
  if par: o.data = o.data.copy(); loc = par.matrix_world.translation.copy(); o.data.transform(mw); o.matrix_world.identity(); o.data.transform(__import__('mathutils').Matrix.Translation(-loc)); o.location = loc

VS = [var[k] for k in sorted(var)]
# ground: big plane with grass scan
bpy.ops.mesh.primitive_plane_add(size=2000); g = bpy.context.object
gm = bpy.data.materials.new('grass'); gm.use_nodes = True; gn = gm.node_tree; gb = gn.nodes['Principled BSDF']
gt = gn.nodes.new('ShaderNodeTexImage'); gt.image = bpy.data.images.load(GRASS); tc2 = gn.nodes.new('ShaderNodeTexCoord'); m2 = gn.nodes.new('ShaderNodeMapping'); m2.inputs['Scale'].default_value = (500, 500, 1)
gn.links.new(tc2.outputs['UV'], m2.inputs['Vector']); gn.links.new(m2.outputs['Vector'], gt.inputs['Vector'])
hs = gn.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value = 0.56; hs.inputs['Saturation'].default_value = 1.25; hs.inputs['Value'].default_value = 0.8
gn.links.new(gt.outputs['Color'], hs.inputs['Color']); gn.links.new(hs.outputs['Color'], gb.inputs['Base Color']); gb.inputs['Roughness'].default_value = 0.95
g.data.materials.append(gm)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def look(c, at):
  d = at - c.location; c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
def height(o): return max((o.matrix_world @ Vector(b)).z for b in o.bound_box)
if MODE in ('eye', 'both'):
  sc.render.resolution_x, sc.render.resolution_y = 900, 1200; cam.data.lens = 26
  for i, o in enumerate(VS):
    for p in VS: p.hide_render = p is not o
    H = height(o); base = o.matrix_world.translation.copy(); D = float(os.environ.get('EYE_D', '1.5')) * H
    cam.location = base + Vector((0, -D, 1.65)); look(cam, base + Vector((0, 0, H * 0.45)))
    sc.render.filepath = '%s_eye_v%d.png' % (OUTP, i); bpy.ops.render.render(write_still=True); print('SHOT', sc.render.filepath, flush=True)
if MODE in ('far', 'both'):
  for p in VS: p.hide_render = True
  # hillside: plane tilted 14 deg rising away from the camera, 45 trees on it
  bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 260, 110 * math.tan(math.radians(14)))); hill = bpy.context.object; hill.rotation_euler = (math.radians(14), 0, 0); hill.data.materials.append(gm)
  random.seed(4); ts = []
  for k in range(int(os.environ.get('N_FAR', '45'))):
    o = VS[k % len(VS)]; c = o.copy(); sc.collection.objects.link(c); c.hide_render = False
    x = random.uniform(-70, 70); y = random.uniform(155, 240); z = (y - 150) * math.tan(math.radians(14)); c.location = (x, y, z - 0.1); c.rotation_euler = (0, 0, random.uniform(0, 6.28)); s = random.uniform(0.85, 1.1); c.scale = (s, s, s)
  sc.render.resolution_x, sc.render.resolution_y = 1600, 900; cam.data.lens = 50
  cam.location = Vector((0, 20, 1.65)); look(cam, Vector((0, 190, 18)))
  sc.render.filepath = '%s_far.png' % OUTP; bpy.ops.render.render(write_still=True); print('SHOT', sc.render.filepath, flush=True)
