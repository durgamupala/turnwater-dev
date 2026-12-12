# Render a giant planet (giants.py maps) the way spacecraft photograph them: oblate body, cloud-top light law,
# a thin haze shell that brightens the limb a little, and rings made of particles (optical depth -> transmission,
# lit side vs unlit side, the planet's shadow across the rings and the rings' shadow on the clouds).
#   blender -b -P render_giant.py -- MAPS_DIR BODY OUT_PREFIX [RES] [VIEWS]   (views: full,crescent,rings)
import bpy, sys, os, math, json, mathutils
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
MAPS, BODY, OUT = a[0], a[1], a[2]; RES = int(a[3]) if len(a) > 3 else 1024
VIEWS = (a[4] if len(a) > 4 else 'full,crescent,rings').split(',')
st = json.load(open(os.path.join(MAPS, BODY + '_stats.json'))); f = st['flattening']
rings = json.load(open(os.path.join(MAPS, BODY + '_rings.json'))) if st.get('rings') else None
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = int(os.environ.get('SAMPLES', '64')); sc.cycles.use_denoising = True
sc.render.resolution_x = RES; sc.render.resolution_y = RES
sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=1.0); P = bpy.context.object
P.scale = (1, 1, 1 - f); bpy.ops.object.shade_smooth()
m = bpy.data.materials.new('clouds'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
b = N['Principled BSDF']; b.inputs['Roughness'].default_value = 1.0; b.inputs['Specular IOR Level'].default_value = 0.0
tc = N.new('ShaderNodeTexCoord'); fl = N.new('ShaderNodeVectorMath'); fl.operation = 'MULTIPLY'; fl.inputs[1].default_value = (1, -1, 1)
L.new(tc.outputs['Object'], fl.inputs[0])
te = N.new('ShaderNodeTexEnvironment'); te.image = bpy.data.images.load(os.path.join(MAPS, BODY + '_albedo.png')); te.interpolation = 'Cubic'
L.new(fl.outputs[0], te.inputs[0])
# cloud-top light law: Minnaert I ~ mu0^k mu^(k-1) (Lambert is k = 1). Giants are darker toward the limb than Lambert
# (haze above the clouds; k ~ 1.1 for Jupiter/Saturn in visible light, ~1.3 for the methane-hazed ice giants: Neptune
# disk profiles, Sromovsky 1993). The haze shell alone is far too thin to do it (optical depth ~0.04 at disk centre)
KM = {'ammonia_warm': 1.15, 'ammonia_hazy': 1.1, 'methane_ice': 1.35}.get(st.get('palette'), 1.1)
geo = N.new('ShaderNodeNewGeometry'); dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'
L.new(geo.outputs['Normal'], dt.inputs[0]); L.new(geo.outputs['Incoming'], dt.inputs[1])
mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0.02; L.new(dt.outputs['Value'], mx.inputs[0])
pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = KM - 1.0; L.new(mx.outputs[0], pw.inputs[0])
mu_ = N.new('ShaderNodeMix'); mu_.data_type = 'RGBA'; mu_.blend_type = 'MULTIPLY'; mu_.inputs['Factor'].default_value = 1.0
L.new(te.outputs[0], mu_.inputs['A']); L.new(pw.outputs[0], mu_.inputs['B']); L.new(mu_.outputs['Result'], b.inputs['Base Color'])
P.data.materials.append(m)
# haze shell: thin scattering layer above the clouds (limb brightening + softened terminator)
bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=1.012); Hz = bpy.context.object; Hz.scale = (1, 1, 1 - f); bpy.ops.object.shade_smooth()
hm = bpy.data.materials.new('haze'); hm.use_nodes = True; hn = hm.node_tree.nodes; hl = hm.node_tree.links; hn.remove(hn['Principled BSDF'])
# p40 space7: density 3 of pure scatter lit a bright rim on the banded and ice giants (real disks darken toward the limb:
# the haze above the clouds absorbs as well as scatters, Tomasko 1978 single-scatter albedo ~0.6-0.9). Thinner haze that
# also absorbs: the limb now dims like the spacecraft photos, with only a faint glow at the very edge
vs = hn.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = float(st.get('haze_density', 1.0)); vs.inputs['Anisotropy'].default_value = 0.3
# deeper, methane-rich haze on ice giants absorbs more (and mostly red): their disks dim most toward the limb
HZ_ABS = {'ammonia_warm': (1.2, (0.75, 0.7, 0.65)), 'ammonia_hazy': (1.6, (0.75, 0.7, 0.62)), 'methane_ice': (3.0, (0.55, 0.72, 0.9))}.get(st.get('palette'), (1.2, (0.75, 0.7, 0.65)))
va = hn.new('ShaderNodeVolumeAbsorption'); va.inputs['Density'].default_value = float(st.get('haze_absorb', HZ_ABS[0])); va.inputs['Color'].default_value = tuple(HZ_ABS[1]) + (1,)
ad = hn.new('ShaderNodeAddShader'); hl.new(vs.outputs[0], ad.inputs[0]); hl.new(va.outputs[0], ad.inputs[1])
vs.inputs['Color'].default_value = tuple(st.get('haze_colour', (0.85, 0.85, 0.9))) + (1,)
hl.new(ad.outputs[0], hn['Material Output'].inputs['Volume']); Hz.data.materials.append(hm)
if rings:   # ring disk: transmission exp(-tau / mu) through the plane, colour from icy particles
  r = np.array(rings['r']); tau = np.array(rings['tau']); r0, r1 = r[0], r[-1]
  bpy.ops.mesh.primitive_circle_add(vertices=512, radius=r1, fill_type='NGON'); D = bpy.context.object
  n_ = 1024; img = bpy.data.images.new('ringtau', n_, 1, float_buffer=True, is_data=True)
  rr = np.linspace(0, r1, n_); tt = np.interp(rr, r, tau, left=0, right=0)
  bb = np.interp(rr, r, np.array(rings.get('bright', [1.0] * len(r))), left=1, right=1)   # particle brightness by radius
  px = np.zeros((1, n_, 4), np.float32); px[..., 0] = tt[None]; px[..., 1] = bb[None]; px[..., 2] = tt[None]; px[..., 3] = 1; img.pixels.foreach_set(px.ravel())
  rm = bpy.data.materials.new('rings'); rm.use_nodes = True; rn = rm.node_tree.nodes; rl = rm.node_tree.links
  rn.remove(rn['Principled BSDF']); tco = rn.new('ShaderNodeTexCoord'); ln_ = rn.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'
  rl.new(tco.outputs['Object'], ln_.inputs[0]); sc_ = rn.new('ShaderNodeMath'); sc_.operation = 'DIVIDE'; rl.new(ln_.outputs['Value'], sc_.inputs[0]); sc_.inputs[1].default_value = r1
  cmb = rn.new('ShaderNodeCombineXYZ'); rl.new(sc_.outputs[0], cmb.inputs[0]); cmb.inputs[1].default_value = 0.5
  ti = rn.new('ShaderNodeTexImage'); ti.image = img; ti.extension = 'EXTEND'; rl.new(cmb.outputs[0], ti.inputs[0])
  # opacity 1 - exp(-tau / mu); mu ~ 0.3 at the photo angles used here
  spl = rn.new('ShaderNodeSeparateColor'); rl.new(ti.outputs[0], spl.inputs[0])
  ex = rn.new('ShaderNodeMath'); ex.operation = 'MULTIPLY'; ex.inputs[1].default_value = -1 / 0.3; rl.new(spl.outputs[0], ex.inputs[0])
  e2 = rn.new('ShaderNodeMath'); e2.operation = 'EXPONENT'; rl.new(ex.outputs[0], e2.inputs[0])
  op = rn.new('ShaderNodeMath'); op.operation = 'SUBTRACT'; op.inputs[0].default_value = 1.0; rl.new(e2.outputs[0], op.inputs[1])
  dif = rn.new('ShaderNodeBsdfDiffuse'); cm_ = rn.new('ShaderNodeVectorMath'); cm_.operation = 'SCALE'; cm_.inputs[0].default_value = tuple(rings['colour'])
  rl.new(spl.outputs[1], cm_.inputs['Scale']); rl.new(cm_.outputs[0], dif.inputs['Color'])
  tr_ = rn.new('ShaderNodeBsdfTranslucent'); tr_.inputs['Color'].default_value = tuple(c * 0.25 for c in rings['colour']) + (1,)
  ad = rn.new('ShaderNodeAddShader'); rl.new(dif.outputs[0], ad.inputs[0]); rl.new(tr_.outputs[0], ad.inputs[1])
  tp = rn.new('ShaderNodeBsdfTransparent'); mx = rn.new('ShaderNodeMixShader'); rl.new(op.outputs[0], mx.inputs[0])
  rl.new(tp.outputs[0], mx.inputs[1]); rl.new(ad.outputs[0], mx.inputs[2]); rl.new(mx.outputs[0], rn['Material Output'].inputs[0])
  D.data.materials.append(rm)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.data.angle = math.radians(0.1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 200; cam.data.clip_start = 0.1   # globe radius 1, camera tens of radii out
ext = (rings and max(rings['r'])) or 1.0
# exposure: the brightest 0.5% of pixels land here. Ice-giant photos are exposed lower (Voyager/Hubble disks peak ~0.7; p40
# space7 ice full: luma z +2.1, centre_luma +1.9 at 0.83, the bright methane clouds set the top)
METER = float(os.environ.get('METER', 0.68 if st.get('palette') == 'methane_ice' else 0.83))
def lum_top(p):
  im = bpy.data.images.load(p); px = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im)
  y = px @ np.array([0.2126, 0.7152, 0.0722]); y = y[y > 0.005]; return float(np.percentile(y, 99.5)) if y.size else 1.0
for v in VIEWS:
  if v == 'full': cd = mathutils.Vector((1, 0, 0.12)); sd = mathutils.Vector((1, 0.15, 0.12)); span = ext if rings else 1.0
  elif v == 'crescent': cd = mathutils.Vector((1, 0, 0.1)); sd = mathutils.Vector((-0.6, 1, 0.05)); span = 1.0
  else: cd = mathutils.Vector((1, 0, 0.45)); sd = mathutils.Vector((1, 0.5, 0.35)); span = ext
  cd.normalize(); sd.normalize()
  dist = 200 / 36 * span * 2 / (0.9 if span > 1.0 else 0.8)   # bare disks: real spacecraft/telescope frames leave ~10% black round the limb (space7 ice full luma z +2.1)
  cam.location = cd * dist; cam.rotation_euler = (-cd).to_track_quat('-Z', 'Y').to_euler()
  sun.rotation_euler = (-sd).to_track_quat('-Z', 'Y').to_euler()
  sc.render.resolution_x = sc.render.resolution_y = 160; s0 = sc.cycles.samples; sc.cycles.samples = 8; sc.view_settings.exposure = 0
  sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = OUT + '_meter.exr'; bpy.ops.render.render(write_still=True)
  sc.view_settings.exposure = math.log2(METER / max(lum_top(OUT + '_meter.exr'), 1e-6)); os.remove(OUT + '_meter.exr')
  sc.render.resolution_x = sc.render.resolution_y = RES; sc.cycles.samples = s0
  sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT + '_' + v + '.png'; bpy.ops.render.render(write_still=True)
  print('GIANT_RENDER', v, flush=True)
print('GIANT_RENDER_DONE')
