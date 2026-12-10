# Integration check: one era I camp built ONLY from pipeline output (scanned ground, captured sky + its sun,
# generated props at real size) and rendered in Cycles. This is the target look the game is compared against,
# and the honest picture of what the pipelines give today.
#   blender -b -P camp.py -- PROPS_DIR TEX_DIR SKY_DIR OUT.png [time] [W H] [frames]
import bpy, sys, os, math, json, random
a = sys.argv[sys.argv.index('--') + 1:]
PROPS, TEX, SKY, OUT = a[:4]; T = a[4] if len(a) > 4 else 'late_afternoon'
W, H = (int(a[5]), int(a[6])) if len(a) > 6 else (1920, 1080); FR = int(a[7]) if len(a) > 7 else 1
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
  pr = bpy.context.preferences.addons['cycles'].preferences
  for t in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = t; pr.get_devices(); break
    except Exception: pass
  for dv in pr.devices: dv.use = True
  sc.cycles.device = 'GPU'
except Exception: pass
sc.cycles.samples = 160 if FR == 1 else 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sky = json.load(open(os.path.join(SKY, 'sky.json')))['times'][T]
# world: camera rays see the 4k captured sky (upper hemisphere, horizon colour below), light comes from the HDR probe
import numpy as np
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links
probe = nt.nodes.new('ShaderNodeTexEnvironment'); probe.image = bpy.data.images.load(os.path.join(SKY, 'env_%s.hdr' % T))
top = bpy.data.images.load(os.path.join(SKY, 'sky_%s.webp' % T)); tw, th = top.size
px = np.array(top.pixels[:], np.float32).reshape(th, tw, 4)          # rows bottom->top: row 0 = horizon
full = np.zeros((tw // 2, tw, 4), np.float32); full[..., 3] = 1
full[: tw // 4] = px[0:1].mean(1, keepdims=True) * 0.8              # below the horizon: horizon colour
rows = np.linspace(0, th - 1, tw // 4).astype(int); full[tw // 4:] = px[rows]
eq = bpy.data.images.new('sky_eq', tw, tw // 2, float_buffer=True); eq.pixels.foreach_set(full.ravel())
back = nt.nodes.new('ShaderNodeTexEnvironment'); back.image = eq
lp = nt.nodes.new('ShaderNodeLightPath'); bc = nt.nodes.new('ShaderNodeBackground'); bc.inputs[1].default_value = 1.0
mixs = nt.nodes.new('ShaderNodeMixShader'); bg = nt.nodes['Background']; bg.inputs[1].default_value = 1.0
L.new(probe.outputs[0], bg.inputs[0]); L.new(back.outputs[0], bc.inputs[0])
L.new(lp.outputs['Is Camera Ray'], mixs.inputs[0]); L.new(bg.outputs[0], mixs.inputs[1]); L.new(bc.outputs[0], mixs.inputs[2])
L.new(mixs.outputs[0], nt.nodes['World Output'].inputs[0])
import mathutils
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.color = sky['sun_rgb']; sun.data.energy = 4.0; sun.data.angle = math.radians(0.8)
phi = math.radians(sky['sun_azimuth_deg']); el = math.radians(max(4, sky['sun_elevation_deg']))
d = mathutils.Vector((-math.cos(phi) * math.cos(el), math.sin(phi) * math.cos(el), math.sin(el)))   # Blender equirect convention
sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
SUN_DIR = d
def mat(i, rep):
  m = bpy.data.materials.new(i); m.use_nodes = True; n = m.node_tree.nodes; Lk = m.node_tree.links; b = n['Principled BSDF']
  uv = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (rep, rep, 1); Lk.new(uv.outputs['UV'], mp.inputs[0])
  def tex(k, data):
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, '%s_%s.webp' % (i, k)))
    if data: t.image.colorspace_settings.name = 'Non-Color'
    Lk.new(mp.outputs[0], t.inputs[0]); return t
  Lk.new(tex('d', False).outputs[0], b.inputs['Base Color'])
  sp = n.new('ShaderNodeSeparateColor'); Lk.new(tex('arm', True).outputs[0], sp.inputs[0]); Lk.new(sp.outputs[1], b.inputs['Roughness'])
  nm = n.new('ShaderNodeNormalMap'); Lk.new(tex('n', True).outputs[0], nm.inputs['Color']); Lk.new(nm.outputs[0], b.inputs['Normal'])
  return m
# ground: 60 m, gently rolling, scanned forest ground
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=60); g = bpy.context.object
random.seed(4)
for v in g.data.vertices:
  x, y = v.co.x, v.co.y; r = math.hypot(x, y)
  v.co.z = 0.35 * math.sin(x * 0.21) * math.cos(y * 0.17) + max(0, r - 9) ** 1.4 * 0.035
g.data.materials.append(mat('forest_ground_04', 20)); bpy.ops.object.shade_smooth()
def place(i, x, y, rot=0, scale=1.0):
  p = os.path.join(PROPS, i + '_bl.glb')   # the copy without meshopt (Blender 4.5 cannot read EXT_meshopt_compression)
  if not os.path.exists(p): p = os.path.join(PROPS, i + '.glb')
  if not os.path.exists(p): print('missing', i); return
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p)
  for o in set(bpy.data.objects) - before:
    if o.type == 'MESH' and not o.name.endswith('LOD0'): bpy.data.objects.remove(o); continue
    if o.parent is None: o.location = (x, y, 0.35 * math.sin(x * 0.21) * math.cos(y * 0.17) - 0.02); o.rotation_euler[2] = math.radians(rot); o.scale = (scale,) * 3
place('hearth_ring', 0, 0); place('hide_tent', -4.2, 3.4, 20); place('longhouse', 6, 12, -15)
place('firewood', 2.4, 1.6, 70); place('clay_pot', 1.1, -0.6, 0); place('reed_basket', -1.4, -1.2, 30)
place('quern', -2.6, 0.4, 10); place('sledge', 3.6, -2.6, 120); place('drying_rack', -6, -1, 80)
place('water_skin', 1.5, -1.1, 0); place('hand_axe', -2.3, 0.55, 40); place('fire_stones', 0.9, 0.7, 0)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 32; cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 5.5; cam.data.dof.aperture_fstop = 5.6
def aim(px, py, pz, tx, ty, tz):
  import mathutils
  cam.location = (px, py, pz); cam.rotation_euler = (mathutils.Vector((tx, ty, tz)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
if FR == 1:
  aim(-1.5, -6.2, 1.65, 0.6, 2.5, 0.6); sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
else:
  base, ext = os.path.splitext(OUT)
  for f in range(FR):
    t = f / FR; ang = math.radians(-110 + 70 * t)
    aim(7.5 * math.cos(ang), 7.5 * math.sin(ang), 1.7, 0, 1.5, 0.6)
    sc.render.filepath = '%s_%03d%s' % (base, f, ext); bpy.ops.render.render(write_still=True)
print('CAMP_DONE')
