# Water pipeline (step 1): open sea, shoreline and river, rendered as a camera would see them and checked against real
# photos (qa/photo_ref.py) like every other asset. Water in the game is a shader, not a mesh, so the pipeline's output is
#   1) reference renders (the bar the game shader must match), 2) tiling wave maps baked from the same spectrum
#   (displacement/normal/foam, see bake.py), 3) water.json: the physical parameters both use.
# Physics, not paint: waves = Blender Ocean modifier (Tessendorf FFT, JONSWAP spectrum, wind-driven, choppy crests and
# Jacobian foam); colour with depth = real light absorption in a water volume over a scanned sand/rock bed (shallow reads
# turquoise over sand, deep reads blue-black) - no hand-picked depth gradient; shore foam where the bed comes within
# a wave height of the surface; wet sand darkened above the waterline by the swash band.
#   python water.py -- SCENE OUT.png [SEED] [RES]      SCENE = sea | shore | river
#   env: SKY (Poly Haven HDRI id, default kloofendal_48d_partly_cloudy_puresky), WIND (m/s), HDRI_CACHE, SAMPLES
import bpy, sys, os, math, json, random, urllib.request
import numpy as np
from mathutils import Vector, Euler
A = sys.argv[sys.argv.index('--') + 1:]; SCENE, OUT = A[0], A[1]
SEED = int(A[2]) if len(A) > 2 else 1; RES = int(A[3]) if len(A) > 3 else 960
rnd = random.Random(SEED); UA = {'User-Agent': 'tidewright-pipeline'}
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'qa'))
CACHE = os.environ.get('HDRI_CACHE', '/tmp/hdri'); TEXC = os.environ.get('TEX_CACHE', '/tmp/water_tex'); os.makedirs(CACHE, exist_ok=True); os.makedirs(TEXC, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'CYCLES'
if os.environ.get('GPU'):
  try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
  except Exception as e: print('GPU_FALLBACK', repr(e)[:80])
sc.cycles.samples = int(os.environ.get('SAMPLES', '96')); sc.cycles.use_denoising = True
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 9 / 16); sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'; sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12; sc.cycles.volume_bounces = 2
def get(u, p):
  if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
  return p
def files(asset): return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + asset, headers=UA), timeout=60).read())

# ---- sky: a real photographed sky lights the water and is what the water reflects
SEA_BP = os.environ.get('SEA_BP', '') if SCENE == 'sea' else ''   # real photographed sea as backplate (waterctl1: real seas through our camera read -0..-1, ours -6..-8)
SKY = SEA_BP or os.environ.get('SKY', 'meadow_2' if SCENE == 'river' else 'qwantani_late_afternoon_puresky' if SCENE == 'sea' else 'kloofendal_48d_partly_cloudy_puresky')   # sea: water17 late-afternoon sun gave the first pass
hdr = get(files(SKY)['hdri']['2k']['hdr']['url'], os.path.join(CACHE, SKY + '_2k.hdr'))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
W_, H_ = env.image.size; px = np.array(env.image.pixels[:], np.float32).reshape(H_, W_, 4)[..., :3].sum(-1)
vy, ux = np.unravel_index(int(px.argmax()), px.shape); SUN_AZ = (ux / W_) * 2 * math.pi; SUN_EL = (vy / H_ - 0.5) * math.pi
print('SKY', SKY, 'sun az', round(math.degrees(SUN_AZ)), 'el', round(math.degrees(SUN_EL)))
sun_dir = Vector((-math.cos(SUN_AZ), math.sin(SUN_AZ), 0)).normalized() * -1    # world direction TOWARD the sun (horizontal)
# a sharp sun for the glitter: a 2k HDRI smears the sun disc over several texels, so its reflection on rippled water
# is a soft haze, never the point glints of real sea photos (owner 11 Dec). Small-disc lamp on the HDRI's sun direction.
SUN_LAMP = float(os.environ.get('SUN_LAMP', '3.0' if SCENE in ('sea', 'shore') else '0'))
if SUN_LAMP > 0:
  sl_ = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sl_); sl_.data.energy = SUN_LAMP; sl_.data.angle = math.radians(0.53)
  d_ = Vector((math.cos(SUN_AZ) * math.cos(SUN_EL), -math.sin(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
  sl_.rotation_euler = (-d_).to_track_quat('-Z', 'Y').to_euler()

def scan_mat(name, asset, scale, res='2k', tint=None, wet=None):
  f = files(asset); m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; bs = t.nodes['Principled BSDF']
  tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1)
  t.links.new(tc.outputs['Object'], mp.inputs['Vector']); outs = {}
  for key in ('Diffuse', 'Rough', 'nor_gl'):
    if key not in f: continue
    tx = t.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(get(f[key][res]['jpg']['url'], os.path.join(TEXC, '%s_%s_%s.jpg' % (asset, key, res))))
    if key != 'Diffuse': tx.image.colorspace_settings.name = 'Non-Color'
    t.links.new(mp.outputs[0], tx.inputs[0]); outs[key] = tx.outputs[0]
  col = outs['Diffuse']
  if tint:
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    t.links.new(col, mx.inputs['A']); mx.inputs['B'].default_value = (*tint, 1); col = mx.outputs['Result']
  rough = outs.get('Rough')
  if wet:   # wet band: darker, glossier below z = wet (sand/rock soaked by the swash)
    z0, z1 = wet; gp = t.nodes.new('ShaderNodeNewGeometry'); sx = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(gp.outputs['Position'], sx.inputs[0])
    mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1; t.links.new(sx.outputs['Z'], mr.inputs['Value'])
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ad = t.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; t.links.new(mr.outputs[0], ad.inputs[0]); sub = t.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'
    t.links.new(nz.outputs['Fac'], sub.inputs[0]); sub.inputs[1].default_value = 0.5; t.links.new(sub.outputs[0], ad.inputs[1]); cl = t.nodes.new('ShaderNodeClamp'); t.links.new(ad.outputs[0], cl.inputs[0])
    dk = t.nodes.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; t.links.new(cl.outputs[0], dk.inputs['Factor'])
    inv = t.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; t.links.new(cl.outputs[0], inv.inputs[1]); t.links.new(inv.outputs[0], dk.inputs['Factor'])
    t.links.new(col, dk.inputs['A']); dk.inputs['B'].default_value = (0.55, 0.52, 0.5, 1); col = dk.outputs['Result']
    if rough is not None:
      rm = t.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; t.links.new(rough, rm.inputs[0]); rl = t.nodes.new('ShaderNodeMapRange')
      t.links.new(cl.outputs[0], rl.inputs['Value']); rl.inputs['To Min'].default_value = 0.35; rl.inputs['To Max'].default_value = 1.0; t.links.new(rl.outputs[0], rm.inputs[1]); rough = rm.outputs[0]
  t.links.new(col, bs.inputs['Base Color'])
  if rough is not None: t.links.new(rough, bs.inputs['Roughness'])
  if 'nor_gl' in outs:
    nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(outs['nor_gl'], nm.inputs['Color']); t.links.new(nm.outputs[0], bs.inputs['Normal'])
  return m

def chop_map(size_m=16.0, wind=8.0, n=512, seed=1):
  """tileable short-wave height field (Phillips spectrum, numpy FFT): the wind chop finer than the solver grid,
  used as a bump on the surface. Also the game's tiling wave-detail map (water.json names it)."""
  rng = np.random.default_rng(seed); k1 = np.fft.fftfreq(n, d=size_m / n) * 2 * np.pi; kx, ky = np.meshgrid(k1, k1)
  k = np.hypot(kx, ky); k[0, 0] = 1e-6; L = wind * wind / 9.81; wd = np.array([math.cos(SUN_AZ), math.sin(SUN_AZ)])
  ph = np.exp(-1 / (k * L) ** 2) / k ** 4 * (np.abs((kx * wd[0] + ky * wd[1]) / k) ** 1.5 + 0.15) * np.exp(-(k * 0.01) ** 2)
  ph[0, 0] = 0; h = np.real(np.fft.ifft2((rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) * np.sqrt(ph)))
  h = (h - h.min()) / (h.max() - h.min() + 1e-9)
  path = os.path.join(TEXC, 'chop_%d_%d.png' % (seed, int(wind * 10)))
  im = bpy.data.images.new('chop', n, n, float_buffer=True); px = np.ones((n, n, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = h
  im.pixels[:] = px.ravel(); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); return path

def water_mat(absorb, scatter, foam_extra=None, scat_density=0.06, body=None, depth_body=None):
  """water: smooth dielectric surface (IOR 1.333) over an absorbing/scattering volume. absorb = per-metre absorption
  RGB (pure water absorbs red first: deep water goes blue); scatter = suspended particles (coastal water greens)"""
  m = bpy.data.materials.new('water'); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); out = t.nodes['Material Output']
  gl = t.nodes.new('ShaderNodeBsdfPrincipled'); gl.inputs['Base Color'].default_value = (1, 1, 1, 1); gl.inputs['Roughness'].default_value = float(os.environ.get('SEA_ROUGH', 0.1 if SEA_BP else 0.03))
  gl.inputs['IOR'].default_value = 1.333; gl.inputs['Transmission Weight'].default_value = 1.0
  if body is not None:
    # deep water: path tracing can't carry sunlight in through the surface and back out (refractive caustics), so the
    # light scattered up out of the water body is given as its measured result: water-leaving reflectance of the
    # body (deep clear ocean ~2-3% blue, far less red) plus forward-scattered glow through thin crests
    gl.inputs['Transmission Weight'].default_value = 0.0; gl.inputs['Base Color'].default_value = (*body, 1)
    gl.inputs['Subsurface Weight'].default_value = float(os.environ.get('SSS', 0.0)); gl.inputs['Subsurface Radius'].default_value = (0.15, 0.6, 0.8); gl.inputs['Subsurface Scale'].default_value = 0.4
  # foam: Jacobian foam from the ocean solver (attribute 'foam') + shore foam, broken by noise like real torn foam
  at = t.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'foam'; at.attribute_type = 'GEOMETRY'
  tc = t.nodes.new('ShaderNodeTexCoord'); nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.65
  t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
  f0 = at.outputs['Fac']
  if foam_extra is not None: f0 = foam_extra(t, tc, f0)
  mul = t.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; t.links.new(f0, mul.inputs[0]); t.links.new(nz.outputs['Fac'], mul.inputs[1])
  ramp = t.nodes.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = float(os.environ.get('FOAM_LO', 0.1)); ramp.inputs['From Max'].default_value = float(os.environ.get('FOAM_HI', 0.3)); t.links.new(mul.outputs[0], ramp.inputs['Value'])
  fm = t.nodes.new('ShaderNodeBsdfPrincipled'); fm.inputs['Base Color'].default_value = (0.82, 0.84, 0.84, 1); fm.inputs['Roughness'].default_value = 0.6
  fm.inputs['Subsurface Weight'].default_value = 0.3
  # capillary + short gravity ripples below the solver's grid (real sea surfaces are never smooth between crests)
  if CHOP:
    rp = t.nodes.new('ShaderNodeTexImage'); rp.image = bpy.data.images.load(CHOP); rp.image.colorspace_settings.name = 'Non-Color'; rp.interpolation = 'Cubic'
    mpr = t.nodes.new('ShaderNodeMapping'); mpr.inputs['Scale'].default_value = (1 / CHOP_M, 1 / CHOP_M, 1.0); t.links.new(tc.outputs['Object'], mpr.inputs['Vector']); t.links.new(mpr.outputs[0], rp.inputs['Vector'])
    rp_out = rp.outputs['Color']
  else:
    rp = t.nodes.new('ShaderNodeTexNoise'); rp.inputs['Scale'].default_value = 2.5; rp.inputs['Detail'].default_value = 12; rp.inputs['Roughness'].default_value = 0.62
    mpr = t.nodes.new('ShaderNodeMapping'); mpr.inputs['Scale'].default_value = (1.0, 2.2, 1.0); t.links.new(tc.outputs['Object'], mpr.inputs['Vector']); t.links.new(mpr.outputs[0], rp.inputs['Vector'])
    rp_out = rp.outputs['Fac']
  bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = float(os.environ.get('RIPPLE', '0.05' if SEA_BP else '1.0' if CHOP else '0.35')); bp.inputs['Distance'].default_value = float(os.environ.get('CHOP_H', 0.25)) if CHOP else 0.05
  t.links.new(rp_out, bp.inputs['Height'])
  if CHOP2:   # capillary/short gravity ripples (5-50 cm): what real close sea photos are made of (owner 11 Dec: our sea was flat, no ripples or glints)
    r2 = t.nodes.new('ShaderNodeTexImage'); r2.image = bpy.data.images.load(CHOP2); r2.image.colorspace_settings.name = 'Non-Color'; r2.interpolation = 'Cubic'
    m2 = t.nodes.new('ShaderNodeMapping'); m2.inputs['Scale'].default_value = (1 / CHOP2_M, 1 / CHOP2_M, 1.0); t.links.new(tc.outputs['Object'], m2.inputs['Vector']); t.links.new(m2.outputs[0], r2.inputs['Vector'])
    # a second, rotated sample at a non-integer scale ratio hides the tile; gust patches (cat's paws) modulate strength
    r3 = t.nodes.new('ShaderNodeTexImage'); r3.image = r2.image; r3.interpolation = 'Cubic'
    m3 = t.nodes.new('ShaderNodeMapping'); m3.inputs['Scale'].default_value = (1 / (CHOP2_M * 2.37), 1 / (CHOP2_M * 2.37), 1.0); m3.inputs['Rotation'].default_value = (0, 0, 1.1)
    t.links.new(tc.outputs['Object'], m3.inputs['Vector']); t.links.new(m3.outputs[0], r3.inputs['Vector'])
    hs = t.nodes.new('ShaderNodeMix'); hs.data_type = 'RGBA'; hs.inputs[0].default_value = 0.5; t.links.new(r2.outputs['Color'], hs.inputs[6]); t.links.new(r3.outputs['Color'], hs.inputs[7])
    gn = t.nodes.new('ShaderNodeTexNoise'); gn.inputs['Scale'].default_value = 0.08; gn.inputs['Detail'].default_value = 3; t.links.new(tc.outputs['Object'], gn.inputs['Vector'])
    gm = t.nodes.new('ShaderNodeMapRange'); gm.inputs['From Min'].default_value = 0.35; gm.inputs['From Max'].default_value = 0.65; gm.inputs['To Min'].default_value = 0.25; gm.inputs['To Max'].default_value = float(os.environ.get('RIPPLE2', 0.1 if SEA_BP else 1.0)); t.links.new(gn.outputs['Fac'], gm.inputs['Value'])
    b2 = t.nodes.new('ShaderNodeBump'); t.links.new(gm.outputs[0], b2.inputs['Strength']); b2.inputs['Distance'].default_value = float(os.environ.get('CHOP2_H', 0.1))
    t.links.new(hs.outputs[2], b2.inputs['Height']); t.links.new(bp.outputs['Normal'], b2.inputs['Normal']); bp = b2
  t.links.new(bp.outputs['Normal'], gl.inputs['Normal'])
  wsh = gl.outputs[0]
  if depth_body is not None:
    # beach water: past ~1 m depth the colour is the water-leaving light of the body (turquoise over sand, darker
    # teal offshore), which path tracing can't deliver through the glass surface (see body above); shallower, the
    # refractive surface shows the sand through it. depth_body(t) -> (factor 0 shallow .. 1 deep, shallow rgb, deep rgb)
    fac_, c0_, c1_ = depth_body(t)
    bd = t.nodes.new('ShaderNodeBsdfPrincipled'); bd.inputs['Roughness'].default_value = 0.03; bd.inputs['IOR'].default_value = 1.333
    cr = t.nodes.new('ShaderNodeMix'); cr.data_type = 'RGBA'; t.links.new(fac_, cr.inputs[0]); cr.inputs[6].default_value = (*c0_, 1); cr.inputs[7].default_value = (*c1_, 1)
    t.links.new(cr.outputs[2], bd.inputs['Base Color']); t.links.new(bp.outputs['Normal'], bd.inputs['Normal'])
    cl = t.nodes.new('ShaderNodeMath'); cl.operation = 'MINIMUM'; cl.inputs[1].default_value = 1.0
    sm = t.nodes.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'; sm.inputs[1].default_value = 3.0; t.links.new(fac_, sm.inputs[0]); t.links.new(sm.outputs[0], cl.inputs[0])
    dm = t.nodes.new('ShaderNodeMixShader'); t.links.new(cl.outputs[0], dm.inputs[0]); t.links.new(gl.outputs[0], dm.inputs[1]); t.links.new(bd.outputs[0], dm.inputs[2]); wsh = dm.outputs[0]
  mix = t.nodes.new('ShaderNodeMixShader'); t.links.new(ramp.outputs[0], mix.inputs[0]); t.links.new(wsh, mix.inputs[1]); t.links.new(fm.outputs[0], mix.inputs[2])
  t.links.new(mix.outputs[0], out.inputs['Surface'])
  va = t.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (*[1 - a for a in absorb], 1); va.inputs['Density'].default_value = 1.0   # node colour = 1 - per-metre absorption
  vs = t.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (*scatter, 1); vs.inputs['Density'].default_value = scat_density; vs.inputs['Anisotropy'].default_value = 0.6
  ad = t.nodes.new('ShaderNodeAddShader'); t.links.new(va.outputs[0], ad.inputs[0]); t.links.new(vs.outputs[0], ad.inputs[1]); t.links.new(ad.outputs[0], out.inputs['Volume'])
  return m

def ocean(name, size, res, wind, scale, chop, foam_cov, repeat, depth_m=200.0, z=0.0, align=0.35, wdir=None):
  bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name; o.location.z = z
  md = o.modifiers.new('ocean', 'OCEAN'); md.geometry_mode = 'GENERATE'; md.spatial_size = int(size); md.resolution = res
  md.spectrum = os.environ.get('SEA_SPEC', 'PIERSON_MOSKOWITZ' if name == 'sea' else 'JONSWAP'); md.wind_velocity = wind; md.wave_scale = scale; md.choppiness = chop; md.wave_alignment = align
  md.wave_direction = SUN_AZ + rnd.uniform(-0.6, 0.6) if wdir is None else wdir; md.damping = float(os.environ.get('SEA_DAMP', 0.3)); md.depth = depth_m; md.random_seed = SEED; md.time = rnd.uniform(0, 40)
  md.use_foam = True; md.foam_coverage = foam_cov; md.foam_layer_name = 'foam'; md.repeat_x = repeat; md.repeat_y = repeat; md.use_normals = True
  # bake the solver output into the mesh at render resolution (render-time evaluation differed from the viewport one:
  # the solidified water slab came out above the surface and the camera ended up underwater), then close it downward
  md.viewport_resolution = res; bpy.context.view_layer.objects.active = o
  bpy.ops.object.modifier_apply(modifier='ocean')
  import bmesh as _bm
  b = _bm.new(); b.from_mesh(o.data); b.normal_update()     # tiles are separate islands: orient every face up, one by one
  _bm.ops.reverse_faces(b, faces=[f for f in b.faces if f.normal.z < 0])
  b.to_mesh(o.data); b.free()
  sd = o.modifiers.new('solid', 'SOLIDIFY'); sd.thickness = 30; sd.offset = -1                       # closed volume below the surface
  for p in o.data.polygons: p.use_smooth = True
  zs = [v.co.z for v in o.data.vertices]; print('OCEAN', name, len(zs), 'verts, z', round(min(zs), 2), round(max(zs), 2))
  return o, md

# (water15: a 40 m fine grid + 5 m chop on down-views made them worse, -4.9..-5.4 with low contrast: reverted)
CHOP_M = float(os.environ.get('CHOP_M', 16.0)); CHOP = chop_map(CHOP_M, float(os.environ.get('WIND', 3.5 if SEA_BP else 9)), 512, SEED) if SCENE in ('sea', 'shore') else None
CHOP2_M = float(os.environ.get('CHOP2_M', 0.6)); CHOP2 = chop_map(CHOP2_M, float(os.environ.get('WIND2', 1.5)), 512, SEED + 100) if SCENE in ('sea', 'shore') and CHOP2_M > 0 else None
params = {'scene': SCENE, 'seed': SEED, 'sky': SKY, 'sun_az_deg': round(math.degrees(SUN_AZ), 1), 'sun_el_deg': round(math.degrees(SUN_EL), 1)}
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
look = sun_dir.copy()      # the photographer looks roughly across-light: sun to one side, glitter path in frame edge
side_ = Vector((-look.y, look.x, 0))
if SCENE == 'sea':
  # open sea from a low headland / boat rail: ~3 m above the water, horizon at upper third
  WIND = float(os.environ.get('WIND', 3.5 if SEA_BP else rnd.uniform(7, 12))); params['wind_ms'] = WIND   # backplate seas are calm photos: a 7-12 m/s near field read as a different sea
  _b = (0.003, 0.013, 0.024); _l = 0.2126 * _b[0] + 0.7152 * _b[1] + 0.0722 * _b[2]; _k = float(os.environ.get('SEA_DESAT', 0.6 if SEA_BP or SEED % 2 == 0 or float(os.environ.get('SEA_PITCH', 0)) >= 30 else 0.0))
  SEA_BODY = tuple(c * (1 - _k) + _l * _k for c in _b)   # looking down, the body colour fills the frame: real sea photos sit at saturation ~0.22 (water10 down-views z +2.2..2.6)
  o, md = ocean('sea', int(os.environ.get('SEA_SIZE', 150)), 12, WIND, float(os.environ.get('SEA_SCALE', 0.06 if SEA_BP else 1.0)), float(os.environ.get('SEA_CHOP', 0.8)), 0.4, 12, align=float(os.environ.get('SEA_ALIGN', 0.1)))   # render res >= 12 renders black here (CPU), 11 works
  o.location = (-120, -120, 0)    # ocean tiles repeat toward +x/+y from the object origin
  o.data.materials.append(water_mat((0.45, 0.07, 0.025), (0.35, 0.75, 0.95), scat_density=0.3, body=SEA_BODY))   # clear ocean water absorption per metre (red goes first)
  far = bpy.data.objects.new('far', bpy.data.meshes.new('far')); sc.collection.objects.link(far)
  far.data.from_pydata([(-5000, -5000, -4.0), (5000, -5000, -4.0), (5000, 5000, -4.0), (-5000, 5000, -4.0)], [], [(0, 1, 2, 3)]); far.data.materials.append(o.data.materials[0])
  bed = bpy.data.objects.new('bed', bpy.data.meshes.new('bed')); sc.collection.objects.link(bed)   # deep: dark floor far below
  bed.data.from_pydata([(-5000, -5000, -60), (5000, -5000, -60), (5000, 5000, -60), (-5000, 5000, -60)], [], [(0, 1, 2, 3)])
  VA = float(os.environ.get('SEA_VIEW', 1.2 if SEED <= 2 else 0.1)); params['view_from_sun_rad'] = VA   # seeds 3+: toward the sun, glitter path in frame (common in real sea photos)
  view = (look * math.cos(VA) + side_ * math.sin(VA)).normalized()
  cam.location = Vector((0, 0, 3.2))
  cam_d.lens = 35
  PITCH = float(os.environ.get('SEA_PITCH', 6 if SEED % 2 else 24)); params['pitch_deg'] = PITCH   # even seeds look down at the surface (like most real sea-surface photos)
  tgt = cam.location + view * 100 + Vector((0, 0, -100 * math.tan(math.radians(PITCH))))
  cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
  if SEA_BP:
    # our sea only in the near field, at the photo's own eye height and facing its sea (SEA_YAW = hdri_view yaw that read
    # most real), fading into the photographed water by 30-80 m; the far sea and sky are the real photo
    far.hide_render = True; bed.hide_render = True
    if 'solid' in o.modifiers: o.modifiers.remove(o.modifiers['solid'])   # the tiles' 30 m slab walls stacked transparent hits past the fade: a black band under the horizon
    sc.cycles.transparent_max_bounces = 64
    yw = math.radians(float(os.environ.get('SEA_YAW', 0))); PITCH = float(os.environ.get('SEA_PITCH', 8)); params['pitch_deg'] = PITCH
    cam.location = Vector((0, 0, float(os.environ.get('SEA_EYE', 1.6)))); cam.rotation_euler = (math.radians(90 - PITCH), 0, yw)
    o.location = (-900, -900, 0)   # tiles repeat toward +x/+y: centre the 1.8 km sheet on the camera
    m_ = o.data.materials[0]; t_ = m_.node_tree; out_ = [n for n in t_.nodes if n.type == 'OUTPUT_MATERIAL'][0]; srf_ = out_.inputs['Surface'].links[0].from_socket
    cd_ = t_.nodes.new('ShaderNodeCameraData'); mr_ = t_.nodes.new('ShaderNodeMapRange'); mr_.interpolation_type = 'SMOOTHSTEP'
    mr_.inputs['From Min'].default_value = float(os.environ.get('SEA_FADE0', 30)); mr_.inputs['From Max'].default_value = float(os.environ.get('SEA_FADE1', 80))
    t_.links.new(cd_.outputs['View Distance'], mr_.inputs['Value']); tr_ = t_.nodes.new('ShaderNodeBsdfTransparent'); mx_ = t_.nodes.new('ShaderNodeMixShader')
    t_.links.new(mr_.outputs['Result'], mx_.inputs[0]); t_.links.new(srf_, mx_.inputs[1]); t_.links.new(tr_.outputs[0], mx_.inputs[2]); t_.links.new(mx_.outputs[0], out_.inputs['Surface'])
    if out_.inputs['Volume'].links: t_.links.remove(out_.inputs['Volume'].links[0])   # no absorbing slab under a see-through far field
    # wavelets: the FFT chop tiles (16 m / 0.6 m) read as a regular scallop grid at grazing angles (water33 -6.7 vs real
    # lake -1.0); calm water in photos is a dense irregular field of ~0.2-0.5 m wavelets stretched across the wind
    NR_ = float(os.environ.get('SEA_NOISE', 0.6))
    if NR_ > 0:
      for bs_ in [n for n in t_.nodes if n.type == 'BSDF_PRINCIPLED']:
        tc_ = t_.nodes.new('ShaderNodeTexCoord'); mp_ = t_.nodes.new('ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (1.0, float(os.environ.get('SEA_NOISE_STRETCH', 2.5)), 1.0)
        mp_.inputs['Rotation'].default_value = (0, 0, yw + 0.4)
        nz_ = t_.nodes.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = float(os.environ.get('SEA_NOISE_SCALE', 2.0)); nz_.inputs['Detail'].default_value = 8; nz_.inputs['Roughness'].default_value = 0.6; nz_.inputs['Distortion'].default_value = 0.4
        t_.links.new(tc_.outputs['Object'], mp_.inputs['Vector']); t_.links.new(mp_.outputs[0], nz_.inputs['Vector'])
        bn_ = t_.nodes.new('ShaderNodeBump'); bn_.inputs['Strength'].default_value = NR_; bn_.inputs['Distance'].default_value = 0.05
        t_.links.new(nz_.outputs['Fac'], bn_.inputs['Height'])
        if bs_.inputs['Normal'].links: t_.links.new(bs_.inputs['Normal'].links[0].from_socket, bn_.inputs['Normal'])
        t_.links.new(bn_.outputs['Normal'], bs_.inputs['Normal'])
    params['backplate'] = SEA_BP
  photo_query = 'ocean waves'
elif SCENE == 'shore':
  # sandy beach: bed rises from ~6 m deep to dry sand; waves shoal (the solver's depth term slows/steepens them), foam
  # where the bed is within ~0.4 m of the surface, wet-sand band above the waterline
  WIND = float(os.environ.get('WIND', rnd.uniform(6, 10))); params['wind_ms'] = WIND
  SL = 0.035 + rnd.uniform(-0.008, 0.01); params['beach_slope'] = round(SL, 3); SURF_L = rnd.uniform(7, 11); SWELL_H = rnd.uniform(0.3, 0.55); params['swell_h_m'] = round(SWELL_H, 2)
  # shore runs along X; land is +Y. Bed: z = SL*y (+ dunes up the beach), plus noise
  bm_ = bpy.data.meshes.new('bed'); N = 220; L = 220.0; vs = []; fs = []
  from mathutils import noise as nz
  for j in range(N + 1):
    for i in range(N + 1):
      x = -L / 2 + L * i / N; y = -L * 0.75 + L * j / N
      zz = SL * y if y < 25 else SL * 25 + (y - 25) * 0.12
      zz += 0.25 * nz.noise(Vector((x * 0.04, y * 0.04, SEED))) + 0.05 * nz.noise(Vector((x * 0.3, y * 0.3, SEED + 1)))
      if y < -60: zz -= (-60 - y) * 0.05
      vs.append((x, y, zz))
  for j in range(N):
    for i in range(N): a = j * (N + 1) + i; fs.append((a, a + 1, a + N + 2, a + N + 1))
  bm_.from_pydata(vs, [], fs); bed = bpy.data.objects.new('bed', bm_); sc.collection.objects.link(bed)
  for p in bm_.polygons: p.use_smooth = True
  bed.data.materials.append(scan_mat('sand', os.environ.get('SAND', 'dense_sand'), 2.0, tint=(1.3, 1.28, 1.2), wet=(0.03, 0.2)))
  o, md = ocean('sea', 100, 12, WIND, 0.5, 0.8, 0.45, 4, depth_m=6.0)
  o.location = (-120, -200, 0)
  # shoaling: the solver is deep-water; near the beach wave height falls with depth and the surface never rises
  # through the swash as a sheet (v0 left flat white slabs on the sand)
  from mathutils import noise as _nz
  for v in o.data.vertices:
    wy = v.co.y + o.location.y; wx = v.co.x + o.location.x; dep = -SL * wy
    if dep < 2.0: v.co.z *= max(0.12, dep / 2.0)
    # incoming swell, long-crested parallel to the shore: grows as it shoals (Green's law ~ d^-1/4), peaks (trochoid),
    # breaks where height ~ 0.8 x depth; past that it is a low bore of whitewater
    if 0.05 < dep < 8.0:
      Hb = SWELL_H * (1 + 0.25 * _nz.noise(Vector((wx * 0.03, SEED, 9))))
      H = min(Hb * (8.0 / max(dep, 0.3)) ** 0.25 * 0.7, 0.8 * dep) if dep > Hb / 0.8 else 0.35 * dep
      ph = 2 * math.pi * wy / SURF_L
      Q = min(0.9, 0.35 + 0.6 * max(0.0, 1 - dep / 3.0))       # steeper near the break
      v.co.z += H / 2 * (math.cos(ph) * (1 - 0.5 * Q) + 0.5 * Q * math.cos(ph) ** 3)
      v.co.y -= Q * H / 2 * math.sin(ph)
  def shore_foam(t, tc, f0):     # foam where depth (surface - bed) < 0.4 m: same bed formula as the mesh
    sx = t.nodes.new('ShaderNodeSeparateXYZ'); gp = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(gp.outputs['Position'], sx.inputs[0])
    bz = t.nodes.new('ShaderNodeMath'); bz.operation = 'MULTIPLY'; t.links.new(sx.outputs['Y'], bz.inputs[0]); bz.inputs[1].default_value = SL
    dz = t.nodes.new('ShaderNodeMath'); dz.operation = 'SUBTRACT'; t.links.new(sx.outputs['Z'], dz.inputs[0]); t.links.new(bz.outputs[0], dz.inputs[1])
    mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.1; mr.inputs['From Max'].default_value = 0.01; mr.inputs['To Max'].default_value = 0.7   # noise tears it into lace
    t.links.new(dz.outputs[0], mr.inputs['Value'])   # (was swallowed by the comment above: swash foam never showed, water1-9)
    # breaking surf: white lines of broken crests parallel to the shore where depth ~ 0.35-1.2 m (H/d ~ 0.8),
    # spaced by the incoming wave period, ragged along their length
    def M(op, a_, b_):
      n_ = t.nodes.new('ShaderNodeMath'); n_.operation = op
      for i_, v_ in enumerate((a_, b_)):
        if isinstance(v_, (int, float)): n_.inputs[i_].default_value = v_
        else: t.links.new(v_, n_.inputs[i_])
      return n_.outputs[0]
    def R(v_, a_, b_, c_=0.0, d_=1.0):
      n_ = t.nodes.new('ShaderNodeMapRange'); t.links.new(v_, n_.inputs['Value'])
      n_.inputs['From Min'].default_value, n_.inputs['From Max'].default_value, n_.inputs['To Min'].default_value, n_.inputs['To Max'].default_value = a_, b_, c_, d_
      return n_.outputs[0]
    nz2 = t.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 0.12; nz2.inputs['Detail'].default_value = 4; t.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
    ph_ = M('ADD', M('MULTIPLY', sx.outputs['Y'], 2 * math.pi / SURF_L), 0.6)   # just landward of each crest (the falling face)
    nz3 = t.nodes.new('ShaderNodeTexNoise'); nz3.inputs['Scale'].default_value = 1.6; nz3.inputs['Detail'].default_value = 10; nz3.inputs['Roughness'].default_value = 0.7; t.links.new(tc.outputs['Object'], nz3.inputs['Vector'])
    line = M('MULTIPLY', R(M('SINE', ph_, 0.0), 0.2, 0.85), R(nz3.outputs['Fac'], 0.3, 0.6))   # thick whitewater, torn by fine noise
    band = M('MULTIPLY', R(dz.outputs[0], 1.3, 0.8), R(dz.outputs[0], 0.2, 0.4))
    surf = M('MULTIPLY', line, band)
    swash = M('MULTIPLY', mr.outputs[0], R(nz3.outputs['Fac'], 0.46, 0.6))   # swash foam is lace with holes, not a sheet
    mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; t.links.new(f0, mx.inputs[0]); t.links.new(swash, mx.inputs[1])
    return M('MAXIMUM', mx.outputs[0], surf)
  def shore_body(t):            # 0 at 0.3 m deep .. 1 at 4 m (same bed formula); opaque from ~1.5 m
    sx = t.nodes.new('ShaderNodeSeparateXYZ'); gp = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(gp.outputs['Position'], sx.inputs[0])
    bz = t.nodes.new('ShaderNodeMath'); bz.operation = 'MULTIPLY'; t.links.new(sx.outputs['Y'], bz.inputs[0]); bz.inputs[1].default_value = SL
    dz = t.nodes.new('ShaderNodeMath'); dz.operation = 'SUBTRACT'; t.links.new(sx.outputs['Z'], dz.inputs[0]); t.links.new(bz.outputs[0], dz.inputs[1])
    mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 4.0; t.links.new(dz.outputs[0], mr.inputs['Value'])
    return mr.outputs[0], SHALLOW, DEEP
  SHALLOW = tuple(float(x) for x in os.environ.get('SHORE_SHALLOW', '0.07,0.26,0.2').split(',')); DEEP = tuple(float(x) for x in os.environ.get('SHORE_DEEP', '0.015,0.1,0.1').split(','))
  params.update({'shallow_rgb': SHALLOW, 'deep_rgb': DEEP})
  o.data.materials.append(water_mat((0.5, 0.08, 0.1), (0.45, 0.95, 0.85), shore_foam, scat_density=0.6, depth_body=shore_body))   # coastal: a little more particle absorption
  # camera: standing on the beach above the swash, looking out along the shore toward the sea
  cam.location = Vector((rnd.uniform(-6, 6), 9.0, SL * 9 + 1.65)); cam_d.lens = 28
  tgt = Vector((cam.location.x + rnd.choice((-1, 1)) * 22, -28, float(os.environ.get('SHORE_TGT_Z', -3.5))))   # horizon in the upper third, as beach photos frame it (ours was half sky)
  cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
  photo_query = 'beach waves shore'
elif SCENE == 'river':
  # lowland river: a meandering channel in a grassy floodplain. Slow water is nearly a mirror (wind ripples only, no
  # swell); banks are soft and overgrown; the real place in the backplate HDRI gives the far tree line
  from mathutils import noise as nz
  Wr = rnd.uniform(9, 14); Dr = rnd.uniform(1.0, 1.6); params.update({'width_m': round(Wr, 1), 'depth_m': round(Dr, 2)})
  def cl(y): return 6 * math.sin(y / 23 + SEED) + 3 * math.sin(y / 9 + SEED * 2)
  N = 280; L = 140.0; vs = []; fs = []
  for j in range(N + 1):
    for i in range(N + 1):
      x = -L / 2 + L * i / N; y = -L / 2 + L * j / N; dx = abs(x - cl(y)) / (Wr / 2)
      zz = 0.7 + 0.12 * nz.noise(Vector((x * 0.05, y * 0.05, SEED)))
      bank = 1.0 / (1.0 + math.exp(-(dx - 1.05) * 7))                      # smooth sigmoid bank, no cliff
      zz = zz * bank + (-Dr) * (1 - bank) * (1 - 0.3 * dx * dx if dx < 1 else 0.7)
      zz += 0.03 * nz.noise(Vector((x * 0.6, y * 0.6, SEED + 3)))
      vs.append((x, y, zz))
  for j in range(N):
    for i in range(N): a_ = j * (N + 1) + i; fs.append((a_, a_ + 1, a_ + N + 2, a_ + N + 1))
  me = bpy.data.meshes.new('land'); me.from_pydata(vs, [], fs); land = bpy.data.objects.new('land', me); sc.collection.objects.link(land)
  for p_ in me.polygons: p_.use_smooth = True
  # gravel/mud below, grass above: blended in the shader by height with a noisy edge (face materials made sawteeth)
  g = scan_mat('gravel', 'brown_mud_leaves_01' if False else 'river_small_rocks', 1.5, wet=(0.0, 0.25)); gr = scan_mat('grass', os.environ.get('BANK_GRASS', 'grass_ground'), 2.0, tint=(0.85, 1.12, 0.7))   # leafy_grass is mostly brown leaf litter
  land.data.materials.append(g); land.data.materials.append(gr)
  for p_ in me.polygons:      # grass above a ragged line just over the waterline; 0.5 m cells, edge hidden by bank plants
    c_ = p_.center; p_.material_index = 1 if c_.z > 0.2 + 0.25 * nz.noise(Vector((c_.x * 0.35, c_.y * 0.35, SEED + 7))) else 0
  # overgrown banks: our scanned scatter (tall grass, nettle, shrubs) along both banks, never in the water
  SC = os.environ.get('SCATTER_DIR', os.path.join(HERE, '..', '..', '..', 'assets', 'scatter_bl')); srcs = {}
  for nm_ in ('grass_medium_01', 'grass_medium_02', 'nettle_plant', 'weed_plant_02', 'shrub_02', 'shrub_03'):
    f_ = os.path.join(SC, nm_ + '_bl.glb')
    if not os.path.exists(f_): continue
    b_ = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f_); new_ = list(set(bpy.data.objects) - b_)
    for o_ in new_:
      if o_.type == 'MESH' and '_LOD' in o_.name and not o_.name.endswith('LOD0'): bpy.data.objects.remove(o_)
    ms_ = [o_ for o_ in set(bpy.data.objects) - b_ if o_.type == 'MESH']
    for o_ in ms_: o_.parent = None; o_.location.z = -1000
    if ms_: srcs[nm_] = ms_
  BT = tuple(float(x) for x in os.environ.get('BANK_TINT', '1.3,1.4,1.05').split(','))   # river6: bank clumps read dark and dead vs the real photos' fresh green
  for m_ in {sl.material for ms_ in srcs.values() for o_ in ms_ for sl in o_.material_slots if sl.material and sl.material.use_nodes}:
    for bs_ in [x for x in m_.node_tree.nodes if x.type == 'BSDF_PRINCIPLED']:
      inp_ = bs_.inputs['Base Color']; nt_ = m_.node_tree; mx_ = nt_.nodes.new('ShaderNodeMix'); mx_.data_type = 'RGBA'; mx_.blend_type = 'MULTIPLY'; mx_.inputs[0].default_value = 1.0
      if inp_.links: nt_.links.new(inp_.links[0].from_socket, mx_.inputs[6])
      else: mx_.inputs[6].default_value = inp_.default_value
      mx_.inputs[7].default_value = (*BT, 1); nt_.links.new(mx_.outputs[2], inp_)
  def hz(x, y):
    dx = abs(x - cl(y)) / (Wr / 2); bank = 1.0 / (1.0 + math.exp(-(dx - 1.05) * 7)); return (0.7) * bank + (-Dr) * (1 - bank) * (0.7 if dx >= 1 else 1 - 0.3 * dx * dx)
  for k in range(int(os.environ.get('BANK_N', 14000)) if srcs else 0):
    y = rnd.uniform(-35, 45); sgn = rnd.choice((-1, 1)); off = Wr / 2 * rnd.uniform(1.0, 1.9) if rnd.random() < 0.55 else Wr / 2 * rnd.uniform(1.9, 9)
    x = cl(y) + sgn * off; z = hz(x, y)
    if z < 0.05: continue
    key = rnd.choice(list(srcs)) if rnd.random() < 0.12 else rnd.choice([k_ for k_ in srcs if 'grass' in k_] or list(srcs))
    sc_ = rnd.uniform(0.9, 1.6) * (0.6 if 'shrub' in key else 1.0)
    for o_ in srcs[key]:
      d_ = o_.copy(); sc.collection.objects.link(d_); d_.location = (x, y, z - 0.03); d_.rotation_euler.z += rnd.uniform(0, 6.28); d_.scale = o_.scale * sc_
  o, md = ocean('river', 20, 11, 1.2, float(os.environ.get('RIVER_WAVE', 0.015)), 0.3, 0.02, 8, depth_m=Dr, align=0.9, wdir=1.5708); o.location = (-80, -80, 0)
  os.environ.setdefault('RIPPLE', '0.12')   # slow lowland water is a near mirror (river6 read pale and frosted)
  o.data.materials.append(water_mat((0.8, 0.55, 0.7), (0.6, 0.7, 0.45), body=(0.012, 0.016, 0.01)))   # silty river: dark olive body, mirror surface
  cam.location = Vector((cl(-30) + Wr * 0.8, -30, 2.0)); cam_d.lens = 30
  tgt = Vector((cl(10), 10, -0.5)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
  photo_query = 'river'
else: raise SystemExit('scene: sea | shore | river')
params['photo_query'] = photo_query

# ---- meter like a camera (mean output luma to the median of real outdoor photos), render, add camera response
METER = float(os.environ.get('METER', '0.52' if SCENE == 'shore' else '0.42'))   # beach photos run bright (shore luma z -1.8 at 0.42)
rx, smp = sc.render.resolution_x, sc.cycles.samples; sc.render.resolution_percentage = 25; sc.cycles.samples = 12; tmp = OUT + '.meter.png'
for _ in range(3):
  sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
  im = bpy.data.images.load(tmp); p_ = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im)
  lum = float((p_ @ np.array([0.2126, 0.7152, 0.0722])).mean()); step = max(-2.0, min(2.0, 1.6 * math.log2(METER / max(lum, 1e-3))))
  if abs(step) < 0.08: break
  sc.view_settings.exposure += step
sc.render.resolution_percentage = 100; sc.cycles.samples = smp
try: os.remove(tmp)
except OSError: pass
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
import camera_post
im = bpy.data.images.load(OUT); w_, h_ = im.size; a_ = np.array(im.pixels[:], np.float32).reshape(h_, w_, 4)
a_[..., :3] = camera_post.apply(a_[::-1, :, :3], 1.0)[::-1]; im.pixels[:] = a_.ravel(); im.filepath_raw = OUT; im.file_format = 'PNG'; im.save()
params['exposure'] = round(sc.view_settings.exposure, 2)
json.dump(params, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
print('WATER_DONE', json.dumps(params))
