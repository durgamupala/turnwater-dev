# Render an airless body (our moons, or the real Moon as the like-for-like control) the way telescopes and
# astronauts photograph it.
#   blender -b -P render_body.py -- ALBEDO HEIGHT RADIUS_KM OUT_PREFIX [RES] [VIEWS]
#     ALBEDO  equirect sRGB albedo (png/jpg/tif), lon 0 at the centre column, east to the right
#     HEIGHT  equirect heights: .npy in metres, or a float .tif in km (NASA LOLA ldem), or 'none'
#     VIEWS   comma list of full,gibbous,half,crescent,terminator (default all)
# Light law: airless regolith does not darken towards the limb like a matte ball (Lambert); it follows the
# Lommel-Seeliger / lunar-Lambert law (McEwen 1991), radiance ~ A cos i / (cos i + cos e). We keep Cycles' own
# shadows and local shading on the true relief, and multiply the albedo by 2 / (cos i0 + cos e0) taken on the
# smooth sphere normal, which turns Lambert's cos i into the regolith law at the scale of the disk.
# The camera always looks at the side that faces Veyra (+X: tidally locked moons show one face, as our Moon does).
import bpy, sys, os, math, mathutils
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
ALB, HGT, RKM, OUT = a[0], a[1], float(a[2]), a[3]
RES = int(a[4]) if len(a) > 4 else 1024
VIEWS = (a[5] if len(a) > 5 else 'full,gibbous,half,crescent,terminator').split(',')
SAMPLES = int(os.environ.get('SAMPLES', '64')); SUBDIV = int(os.environ.get('SUBDIV', '8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = RES
sc.view_settings.view_transform = 'Standard'   # photos of the Moon: plain sRGB, exposure metered on the bright side
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.0

# ---- heights -> true relief on the mesh (scale: radius 1 = RADIUS_KM)
def load_height(p):
  if p == 'none': return None
  if p.endswith('.npy'): return np.load(p).astype(np.float32) / 1000.0 / RKM
  from PIL import Image; Image.MAX_IMAGE_PIXELS = None
  im = Image.open(p); h = np.asarray(im, np.float32)
  if h.ndim == 3: h = h[..., 0]
  return h / RKM   # km
Hm = load_height(HGT)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=SUBDIV, radius=1.0); ob = bpy.context.object
me = ob.data; n = len(me.vertices); co = np.zeros(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
d = co / np.linalg.norm(co, axis=1, keepdims=True)
if Hm is not None:
  Hh, Hw = Hm.shape
  lon = np.arctan2(d[:, 1], d[:, 0]); lat = np.arcsin(np.clip(d[:, 2], -1, 1))
  x = (lon + math.pi) / (2 * math.pi) * Hw - 0.5; y = (0.5 - lat / math.pi) * Hh - 0.5
  x0 = np.floor(x).astype(int); y0 = np.clip(np.floor(y).astype(int), 0, Hh - 2); fx = x - x0; fy = np.clip(y - y0, 0, 1)
  g = lambda yy, xx: Hm[yy, xx % Hw]
  hv = (g(y0, x0) * (1 - fx) * (1 - fy) + g(y0, x0 + 1) * fx * (1 - fy) + g(y0 + 1, x0) * (1 - fx) * fy + g(y0 + 1, x0 + 1) * fx * fy)
  co = d * (1.0 + hv[:, None])
me.vertices.foreach_set('co', co.ravel()); me.update()
RMAX = float(np.linalg.norm(co, axis=1).max())   # lumpy small bodies reach past radius 1: frame the whole body
for p_ in me.polygons: p_.use_smooth = True

# ---- material
m = bpy.data.materials.new('regolith'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
for x_ in list(N): N.remove(x_)
out = N.new('ShaderNodeOutputMaterial'); dif = N.new('ShaderNodeBsdfDiffuse'); L.new(dif.outputs[0], out.inputs[0])
tc = N.new('ShaderNodeTexCoord')
flip = N.new('ShaderNodeVectorMath'); flip.operation = 'MULTIPLY'; flip.inputs[1].default_value = (1, -1, 1)   # east to the right, as seen from Veyra
L.new(tc.outputs['Object'], flip.inputs[0])
alb_img = bpy.data.images.load(ALB)
ta = N.new('ShaderNodeTexEnvironment'); ta.image = alb_img; ta.interpolation = 'Cubic'; L.new(flip.outputs[0], ta.inputs[0])
if Hm is not None:   # fine relief below the mesh's own resolution: a bump from the same heights
  arr = (Hm - Hm.min()) / max(float(Hm.max() - Hm.min()), 1e-9)
  hi = bpy.data.images.new('h', arr.shape[1], arr.shape[0], float_buffer=True, is_data=True)
  rgba = np.ones((arr.shape[0], arr.shape[1], 4), np.float32); rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = arr[::-1]
  hi.pixels.foreach_set(rgba.ravel()); hi.colorspace_settings.name = 'Non-Color'
  th = N.new('ShaderNodeTexEnvironment'); th.image = hi; th.interpolation = 'Cubic'; L.new(flip.outputs[0], th.inputs[0])
  bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = float(Hm.max() - Hm.min())
  bp.invert = False; L.new(th.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], dif.inputs['Normal'])
# lunar-Lambert factor on the smooth sphere normal
geo = N.new('ShaderNodeNewGeometry')
nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L.new(tc.outputs['Object'], nrm.inputs[0])
ci = N.new('ShaderNodeVectorMath'); ci.operation = 'DOT_PRODUCT'; L.new(nrm.outputs[0], ci.inputs[0]); SUNV = ci.inputs[1]
ce = N.new('ShaderNodeVectorMath'); ce.operation = 'DOT_PRODUCT'; L.new(nrm.outputs[0], ce.inputs[0]); L.new(geo.outputs['Incoming'], ce.inputs[1])
def math_(op, a_, b_=None, v=None):
  mm = N.new('ShaderNodeMath'); mm.operation = op
  for k_, s_ in enumerate((a_, b_)):
    if s_ is not None: L.new(s_, mm.inputs[k_])
  if v is not None: mm.inputs[1].default_value = v
  return mm.outputs[0]
cmax = lambda s_: math_('MAXIMUM', s_, v=0.02)
den = math_('ADD', cmax(ci.outputs['Value']), cmax(ce.outputs['Value']))
two = N.new('ShaderNodeValue'); two.outputs[0].default_value = 2.0
fac = math_('MINIMUM', math_('DIVIDE', two.outputs[0], den), v=6.0)
mul = N.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; L.new(ta.outputs[0], mul.inputs[0]); L.new(fac, mul.inputs['Scale'])
if os.environ.get('LAW', 'lunar') == 'lambert':   # dusty worlds with air: the dust layer scatters more like a matte surface
  L.new(ta.outputs[0], dif.inputs['Color'])
else: L.new(mul.outputs[0], dif.inputs['Color'])
ob.data.materials.append(m)
ob.rotation_euler[2] = math.radians(float(os.environ.get('YAW_DEG', '0')))   # turn the globe to show another face
# tip the north pole towards the camera (+X): planets are rarely seen exactly equator-on (Mars from Earth: up to ~25 deg),
# and a pole cap on the limb reads as a sliver
if float(os.environ.get('TILT_DEG', '0')):
  ob.rotation_mode = 'QUATERNION'
  ob.rotation_quaternion = mathutils.Quaternion((0, 1, 0), math.radians(float(os.environ['TILT_DEG']))) @ mathutils.Quaternion((0, 0, 1), math.radians(float(os.environ.get('YAW_DEG', '0'))))
# thin air with dust: an exponential shell (scale height H, vertical dust optical depth tau) that scatters forward
# (dust grains ~1.5 um, g ~ 0.6) and reddens; it lifts the shadows, softens the terminator and shows as a limb haze
if os.environ.get('ATMO'):
  Hk, tau, hr, hg, hb = [float(x) for x in os.environ['ATMO'].split(',')]
  h1 = Hk / RKM; top = 1.0 + 8 * h1
  bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=top); sh = bpy.context.object
  ma = bpy.data.materials.new('air'); ma.use_nodes = True; an = ma.node_tree; AN = an.nodes; AL = an.links
  for x_ in list(AN): AN.remove(x_)
  ao = AN.new('ShaderNodeOutputMaterial'); vs = AN.new('ShaderNodeVolumePrincipled'); AL.new(vs.outputs[0], ao.inputs['Volume'])
  atc = AN.new('ShaderNodeTexCoord'); ln = AN.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; AL.new(atc.outputs['Object'], ln.inputs[0])
  def am(op, a_, v=None, v0=None):
    mm = AN.new('ShaderNodeMath'); mm.operation = op
    if a_ is not None: AL.new(a_, mm.inputs[0])
    if v0 is not None: mm.inputs[0].default_value = v0
    if v is not None: mm.inputs[1].default_value = v
    return mm.outputs[0]
  alt = am('SUBTRACT', ln.outputs['Value'], 1.0)                                  # height above the datum (radius units)
  dens = am('MULTIPLY', am('EXPONENT', am('MULTIPLY', alt, -1.0 / h1)), tau / h1)  # vertical integral = tau
  AL.new(dens, vs.inputs['Density']); vs.inputs['Color'].default_value = (hr, hg, hb, 1)
  vs.inputs['Anisotropy'].default_value = 0.6; vs.inputs['Absorption Color'].default_value = (0.75, 0.55, 0.4, 1)
  sh.data.materials.append(ma); sc.cycles.volume_step_rate = 0.25
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.angle = math.radians(0.53); sun.data.energy = 3.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 400.0; cam.data.clip_start = 1.0; cam.data.clip_end = 1000.0
DIST = 400.0 / 36.0 * 2.0 / float(os.environ.get('FILL', 0.88))     # disk fills 88% of the frame (sensor 36 mm); telescope shots of planets ~0.6
DIST *= max(1.0, RMAX)
# phase angle (sun-body-camera) per view; the sun swings round the body's north-south axis
PHASE = {'full': 8, 'gibbous': 55, 'half': 90, 'crescent': 140, 'terminator': 90}
def lum_mean_top(path):
  im = bpy.data.images.load(path); px = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3]
  y = px @ np.array([0.2126, 0.7152, 0.0722]); bpy.data.images.remove(im); y = y[y > 0.01]
  return float(np.percentile(y, 99.5)) if y.size else 1.0
def lum_median(path):
  im = bpy.data.images.load(path); px = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3]
  y = px @ np.array([0.2126, 0.7152, 0.0722]); bpy.data.images.remove(im); y = y[y > 0.01]
  return float(np.median(y)) if y.size else 1.0
ob_ = bpy.context.scene.objects[ob.name]
for v in VIEWS:
  ph = math.radians(PHASE[v]); camdir = mathutils.Vector((1, 0, 0))
  sund = mathutils.Vector((math.cos(ph), math.sin(ph), 0.0)).normalized()   # sun on the camera's right (waxing)
  if v == 'full': sund = mathutils.Vector((math.cos(ph), math.sin(ph) * 0.7, math.sin(ph) * 0.7)).normalized()
  sun.rotation_euler = (-sund).to_track_quat('-Z', 'Y').to_euler(); SUNV.default_value = tuple(sund)
  cam.location = camdir * DIST; cam.rotation_euler = (-camdir).to_track_quat('-Z', 'Y').to_euler()
  if v == 'terminator':   # close look along the terminator: crater shadows (lens 3x)
    cam.data.lens = 1200.0; cam.data.shift_x = 0.0
    tgt = mathutils.Vector((0.0, 0.25, 0.35)); cam.location = tgt + camdir * DIST
    cam.rotation_euler = (-camdir).to_track_quat('-Z', 'Y').to_euler()
  else: cam.data.lens = 400.0
  # meter: a quick small render, then set exposure so the brightest 0.5% sits at 0.92 (sRGB), as photos of the Moon are exposed
  sc.render.resolution_x = sc.render.resolution_y = 160; sc.cycles.samples = 8; sc.view_settings.exposure = 0.0
  sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = OUT + '_meter.exr'; bpy.ops.render.render(write_still=True)
  top = lum_mean_top(OUT + '_meter.exr'); med = lum_median(OUT + '_meter.exr'); os.remove(OUT + '_meter.exr')
  sc.view_settings.exposure = math.log2(0.83 / max(top, 1e-6))   # 0.83 linear = 0.92 sRGB
  # a full disk is nearly evenly lit, so metering its brightest pixels put the whole disk near white (p40: every full
  # view centre_luma z +1.4..+2.3, contrast z +1.5..+2.5, the real Moon control included); photographers expose full
  # disks lower: the disk's median at ~0.25 linear (0.54 sRGB), never brighter than the top-metered exposure
  if PHASE[v] < 20: sc.view_settings.exposure = min(sc.view_settings.exposure, math.log2(float(os.environ.get('FULL_MEDIAN', 0.25)) / max(med, 1e-6)))
  sc.render.resolution_x = sc.render.resolution_y = RES; sc.cycles.samples = SAMPLES
  sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT + '_' + v + '.png'
  bpy.ops.render.render(write_still=True); print('BODY_RENDER', v, 'exposure %.2f' % sc.view_settings.exposure, flush=True)
print('BODY_RENDER_DONE')
