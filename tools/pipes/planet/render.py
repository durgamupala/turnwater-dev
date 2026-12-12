# Planet quality render (Blender Cycles): the planet from orbit with its surface, relief, glossy seas, a separate
# cloud shell, a scattering atmosphere and night lights on the dark side. Rendering real Earth through the exact same
# set-up gives the like-for-like reference for the automatic check.
#   blender -b -P render.py -- MAPS_DIR OUT_PREFIX [earth EARTH_DIR] [W]
import bpy, sys, os, math, mathutils
a = sys.argv[sys.argv.index('--') + 1:]
MAPS, OUT = a[0], a[1]; EARTH = len(a) > 2 and a[2] == 'earth'; ED = a[3] if EARTH else None
RES = int(a[4] if EARTH and len(a) > 4 else (a[2] if (not EARTH and len(a) > 2) else 1400))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.cycles.volume_step_rate = 4
sc.render.resolution_x = sc.render.resolution_y = RES
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
# v5 calibration (photo bar: our own render of real Earth must pass against real full-disk photos first):
# whole-disk photos are taken with the sun nearly behind the camera, the disk fills ~90% of the frame,
# sunglint is a small spot, not a grey sheen over the whole sea
SUN = mathutils.Vector((1.0, -0.55, 0.25)).normalized()
FULL_CAM = mathutils.Vector((3.2, -2.4, 1.0))
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 5.0; sun.data.angle = math.radians(0.53); sun.rotation_euler = (-SUN).to_track_quat('-Z', 'Y').to_euler()
def img(p, data=False):
  i = bpy.data.images.load(p)
  if data: i.colorspace_settings.name = 'Non-Color'
  return i
def sphere(name, r, seg=256):
  bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r); o = bpy.context.object; o.name = name
  bpy.ops.object.shade_smooth(); return o
if EARTH:
  alb = img(os.path.join(ED, 'bm.jpg')); nrm = None; msk = None; cl = img(os.path.join(ED, 'clouds.jpg'))
else:
  alb = img(os.path.join(MAPS, 'veyra_albedo_8192.jpg')); nrm = img(os.path.join(MAPS, 'veyra_normal_4096.webp'), True)
  msk = img(os.path.join(MAPS, 'veyra_mask_4096.webp'), True); cl = img(os.path.join(MAPS, 'veyra_clouds_4096.webp'))
P = sphere('planet', 1.0)
m = bpy.data.materials.new('surf'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
tc = n.new('ShaderNodeTexCoord')
def tex(i):
  t = n.new('ShaderNodeTexImage'); t.image = i; L.new(tc.outputs['UV'], t.inputs[0]); return t
ta = tex(alb); L.new(ta.outputs[0], b.inputs['Base Color'])
geo = n.new('ShaderNodeNewGeometry'); dl = n.new('ShaderNodeVectorMath'); dl.operation = 'DOT_PRODUCT'
L.new(geo.outputs['Normal'], dl.inputs[0]); dl.inputs[1].default_value = SUN
if msk:
  tm = tex(msk); sp = n.new('ShaderNodeSeparateColor'); L.new(tm.outputs[0], sp.inputs[0])
  rough = n.new('ShaderNodeMapRange'); L.new(sp.outputs[0], rough.inputs[0]); rough.inputs[3].default_value = 0.85; rough.inputs[4].default_value = 0.45
  L.new(rough.outputs[0], b.inputs['Roughness'])
  night = n.new('ShaderNodeMapRange'); L.new(dl.outputs['Value'], night.inputs[0]); night.inputs[1].default_value = 0.05; night.inputs[2].default_value = -0.15
  em = n.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; L.new(sp.outputs[2], em.inputs[0]); L.new(night.outputs[0], em.inputs[1])
  L.new(em.outputs[0], b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = (1.0, 0.62, 0.3, 1)
else:
  b.inputs['Roughness'].default_value = 0.75
b.inputs['Specular IOR Level'].default_value = 0.25
if nrm:
  tn = tex(nrm); nm = n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0; L.new(tn.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
P.data.materials.append(m)
C = sphere('clouds', 1.006, 192)
cm = bpy.data.materials.new('clouds'); cm.use_nodes = True; n2 = cm.node_tree.nodes; L2 = cm.node_tree.links
tc2 = n2.new('ShaderNodeTexCoord'); t2 = n2.new('ShaderNodeTexImage'); t2.image = cl; L2.new(tc2.outputs['UV'], t2.inputs[0])
b2 = n2['Principled BSDF']; b2.inputs['Base Color'].default_value = (0.95, 0.95, 0.95, 1); b2.inputs['Roughness'].default_value = 0.9
mix = n2.new('ShaderNodeMixShader'); tr = n2.new('ShaderNodeBsdfTransparent'); cg = n2.new('ShaderNodeMath'); cg.operation = 'POWER'; cg.inputs[1].default_value = 0.7; L2.new(t2.outputs[0], cg.inputs[0]); L2.new(cg.outputs[0], mix.inputs[0])   # real clouds are more opaque than the mosaic's grey
L2.new(tr.outputs[0], mix.inputs[1]); L2.new(b2.outputs[0], mix.inputs[2]); L2.new(mix.outputs[0], n2['Material Output'].inputs[0]); C.data.materials.append(cm)
A = sphere('atmo', 1.035, 128)
am = bpy.data.materials.new('atmo'); am.use_nodes = True; n3 = am.node_tree.nodes; L3 = am.node_tree.links
n3.remove(n3['Principled BSDF'])
vs = n3.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (0.18, 0.42, 1.0, 1); vs.inputs['Anisotropy'].default_value = 0.0
g3 = n3.new('ShaderNodeNewGeometry'); ln = n3.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L3.new(g3.outputs['Position'], ln.inputs[0])
fall = n3.new('ShaderNodeMapRange'); L3.new(ln.outputs['Value'], fall.inputs[0]); fall.inputs[1].default_value = 1.0; fall.inputs[2].default_value = 1.035
fall.inputs[3].default_value = 1.0; fall.inputs[4].default_value = 0.0
pw = n3.new('ShaderNodeMath'); pw.operation = 'POWER'; L3.new(fall.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 3.0
dn = n3.new('ShaderNodeMath'); dn.operation = 'MULTIPLY'; L3.new(pw.outputs[0], dn.inputs[0]); dn.inputs[1].default_value = 22.0
L3.new(dn.outputs[0], vs.inputs['Density']); L3.new(vs.outputs[0], n3['Material Output'].inputs['Volume'])
A.data.materials.append(am)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def shot(name, pos, look=(0, 0, 0), lens=50, spin=0, sun_dir=None):
  P.rotation_euler[2] = C.rotation_euler[2] = math.radians(spin)
  d = (sun_dir or SUN).normalized(); sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
  cam.data.lens = lens; cam.location = pos
  cam.rotation_euler = (mathutils.Vector(look) - cam.location).to_track_quat('-Z', 'Y').to_euler()
  sc.render.filepath = OUT + '_' + name + '.png'; bpy.ops.render.render(write_still=True)
# full disk: sun ~15 degrees off the camera axis (like DSCOVR / Apollo 17), disk fills ~90% of frame
fs = (FULL_CAM.normalized() + mathutils.Vector((0.0, 0.0, 0.0)) + FULL_CAM.normalized().cross(mathutils.Vector((0, 0, 1))).normalized() * 0.27)
shot('full', tuple(FULL_CAM), lens=64, spin=150, sun_dir=fs)   # same view for Earth and Veyra: the control must differ only in the planet, not in what part of it faces us
shot('crescent', (-1.2, -3.8, 0.6), lens=50, spin=40)
shot('limb', (1.55, -0.65, 0.45), look=(0.3, 0.4, 0.55), lens=35, spin=100)
print('PLANET_RENDER_DONE')
