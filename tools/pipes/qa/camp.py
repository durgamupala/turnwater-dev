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
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 160 if FR == 1 else 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sky = json.load(open(os.path.join(SKY, 'sky.json')))['times'][T]
# world: camera rays see the 4k captured sky (upper hemisphere, horizon colour below), light comes from the HDR probe
import numpy as np
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links
probe = nt.nodes.new('ShaderNodeTexEnvironment'); probe.image = bpy.data.images.load(os.path.join(SKY, 'env_%s.hdr' % T))
YAW = math.radians(sky.get('yaw_deg', 0.0))     # sky.py turns each captured sky so the sun follows a real day arc
rot = nt.nodes.new('ShaderNodeMapping'); rot.vector_type = 'POINT'; rot.inputs['Rotation'].default_value = (0, 0, YAW)
L.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], rot.inputs[0]); L.new(rot.outputs[0], probe.inputs[0])
top = bpy.data.images.load(os.path.join(SKY, 'sky_%s.webp' % T)); tw, th = top.size
px = np.array(top.pixels[:], np.float32).reshape(th, tw, 4)          # rows bottom->top: row 0 = horizon
full = np.zeros((tw // 2, tw, 4), np.float32); full[..., 3] = 1
full[: tw // 4] = px[0:1].mean(1, keepdims=True) * 0.8              # below the horizon: horizon colour
rows = np.linspace(0, th - 1, tw // 4).astype(int); full[tw // 4:] = px[rows]
eq = bpy.data.images.new('sky_eq', tw, tw // 2, float_buffer=True); eq.pixels.foreach_set(full.ravel())
back = nt.nodes.new('ShaderNodeTexEnvironment'); back.image = eq; L.new(rot.outputs[0], back.inputs[0])
lp = nt.nodes.new('ShaderNodeLightPath'); bc = nt.nodes.new('ShaderNodeBackground'); bc.inputs[1].default_value = 1.0
mixs = nt.nodes.new('ShaderNodeMixShader'); bg = nt.nodes['Background']; bg.inputs[1].default_value = 1.0
L.new(probe.outputs[0], bg.inputs[0]); L.new(back.outputs[0], bc.inputs[0])
L.new(lp.outputs['Is Camera Ray'], mixs.inputs[0]); L.new(bg.outputs[0], mixs.inputs[1]); L.new(bc.outputs[0], mixs.inputs[2])
L.new(mixs.outputs[0], nt.nodes['World Output'].inputs[0])
import mathutils
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.angle = math.radians(0.8)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import light as LGT
DISC = sum(sky.get('sun_irradiance_rgb', [0, 0, 0])) > 0; DARK = T.startswith('night')
LIGHT = LGT.setup(bpy, sc, sky, sun, dark_boost=-2.2 if DARK else 0.0); print('LIGHT', LIGHT)   # night reads as night
if DARK or not DISC and T in ('dusk', 'dawn'):
  fire = bpy.data.objects.new('fire', bpy.data.lights.new('fire', 'POINT')); sc.collection.objects.link(fire)
  fire.data.energy = 220; fire.data.color = (1.0, 0.55, 0.22); fire.data.shadow_soft_size = 0.25; fire.location = (0, 0, 0.45)
phi = math.radians(sky['sun_azimuth_deg']) + YAW; el = math.radians(max(4, sky['sun_elevation_deg']))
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
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=60, calc_uvs=True); g = bpy.context.object
random.seed(4)
for v in g.data.vertices:
  x, y = v.co.x, v.co.y; r = math.hypot(x, y)
  v.co.z = 0.35 * math.sin(x * 0.21) * math.cos(y * 0.17) + max(0, r - 9) ** 1.4 * 0.035
bpy.ops.object.shade_smooth()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scatter'))
import splat as SPL
BIOME = json.load(open(os.path.join(os.path.dirname(SPL.__file__), 'biomes.json')))['era1_camp']
PROPS_AT = json.load(open(os.path.join(os.path.dirname(SPL.__file__), 'camp_props.json')))
SP = SPL.splat(BIOME, PROPS_AT, 60, 512)
def ground_mat(layers, rep, breakup=True):
  # terrain shader the game mirrors: splat-weighted layers; each layer sampled twice (base UV, and a 0.37x scaled
  # 37-degree rotated UV) and blended by world-space noise, so no tile period survives (materials tiling fix)
  m = bpy.data.materials.new('ground'); m.use_nodes = True; n = m.node_tree.nodes; Lk = m.node_tree.links; b = n['Principled BSDF']
  uv = n.new('ShaderNodeTexCoord')
  S3 = SP.copy(); S3[..., 3] = 1
  spi = bpy.data.images.new('splat', SP.shape[1], SP.shape[0], alpha=False, float_buffer=True); spi.pixels.foreach_set(S3.ravel()); spi.colorspace_settings.name = 'Non-Color'
  spt = n.new('ShaderNodeTexImage'); spt.image = spi; spt.extension = 'EXTEND'; Lk.new(uv.outputs['UV'], spt.inputs[0])
  sep = n.new('ShaderNodeSeparateColor'); Lk.new(spt.outputs['Color'], sep.inputs[0])
  # 4th weight (ash) in its own image: Blender's image Alpha output is not a plain data channel (it read 1
  # everywhere, so the whole camp floor rendered as hearth ash). The game must read the splat channel-packed too.
  A4 = np.zeros_like(SP); A4[..., 0] = SP[..., 3]; A4[..., 3] = 1
  api = bpy.data.images.new('splat_ash', SP.shape[1], SP.shape[0], alpha=False, float_buffer=True); api.pixels.foreach_set(A4.ravel()); api.colorspace_settings.name = 'Non-Color'
  apt = n.new('ShaderNodeTexImage'); apt.image = api; apt.extension = 'EXTEND'; Lk.new(uv.outputs['UV'], apt.inputs[0])
  sa = n.new('ShaderNodeSeparateColor'); Lk.new(apt.outputs['Color'], sa.inputs[0])
  wts = [sep.outputs[0], sep.outputs[1], sep.outputs[2], sa.outputs[0]]
  def blend(scale, lo, hi, off):
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4
    mpn = n.new('ShaderNodeMapping'); mpn.inputs['Location'].default_value = (off, off * 0.7, 0); Lk.new(uv.outputs['UV'], mpn.inputs[0]); Lk.new(mpn.outputs[0], nz.inputs['Vector'])
    r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; Lk.new(nz.outputs['Fac'], r.inputs[0]); return r.outputs[0]
  f1 = blend(9.0, 0.38, 0.62, 0.0); f2 = blend(14.0, 0.3, 0.7, 3.3)
  macro = blend(2.5, 0.0, 1.0, 7.1)       # slow brightness/hue drift: soil is never one flat colour across 60 m
  SAMPLES = ((1.0, 0.0, 0.0), (0.53, 0.0, 0.0))
  # texture bombing for the main sample: ~2.4 m Voronoi cells, each with its own random offset + rotation,
  # seams hidden by fading to the second sample near cell edges
  def cells(scale, shift):
    mp = n.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (shift, shift * 0.61, 0); Lk.new(uv.outputs['UV'], mp.inputs[0])
    vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = scale; Lk.new(mp.outputs[0], vo.inputs['Vector'])
    ve = n.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = scale; Lk.new(mp.outputs[0], ve.inputs['Vector'])
    edge = n.new('ShaderNodeMapRange'); edge.inputs[1].default_value = 0.02; edge.inputs[2].default_value = 0.14; Lk.new(ve.outputs['Distance'], edge.inputs[0])
    vsep = n.new('ShaderNodeSeparateColor'); Lk.new(vo.outputs['Color'], vsep.inputs[0])
    ang = n.new('ShaderNodeMath'); ang.operation = 'MULTIPLY'; ang.inputs[1].default_value = 6.2832; Lk.new(vsep.outputs[0], ang.inputs[0])
    offs = n.new('ShaderNodeVectorMath'); offs.operation = 'SCALE'; offs.inputs['Scale'].default_value = 7.3; Lk.new(vo.outputs['Color'], offs.inputs[0])
    return edge.outputs[0], ang.outputs[0], offs.outputs[0]
  CA = cells(25, 0.0); CB = cells(11, 4.7)     # ~2.4 m and ~5.5 m cells
  edge = CA[0]
  def bombed(rep_, C):
    sc0 = n.new('ShaderNodeVectorMath'); sc0.operation = 'SCALE'; sc0.inputs['Scale'].default_value = rep_; Lk.new(uv.outputs['UV'], sc0.inputs[0])
    ad = n.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; Lk.new(sc0.outputs[0], ad.inputs[0]); Lk.new(C[2], ad.inputs[1])
    vr = n.new('ShaderNodeVectorRotate'); vr.rotation_type = 'Z_AXIS'; Lk.new(ad.outputs[0], vr.inputs['Vector']); Lk.new(C[1], vr.inputs['Angle'])
    return vr.outputs[0]
  def layer(i):
    outs = []
    for k, (sc_, rot, off) in enumerate(SAMPLES):
      if k >= 1 and not breakup: break
      if breakup: src = bombed(rep * sc_, CA if k == 0 else CB)
      else:
        mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (rep * sc_, rep * sc_, 1); mp.inputs['Rotation'].default_value = (0, 0, rot)
        mp.inputs['Location'].default_value = (off, off * 0.55, 0); Lk.new(uv.outputs['UV'], mp.inputs[0]); src = mp.outputs[0]
      t3 = []
      for kk, data in (('d', False), ('n', True), ('arm', True)):
        t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, '%s_%s.webp' % (i, kk)), check_existing=True)
        if data: t.image.colorspace_settings.name = 'Non-Color'
        Lk.new(src, t.inputs[0]); t3.append(t.outputs['Color'])
      outs.append(t3)
    if len(outs) == 1: return outs[0]
    res = []
    for a_, b_ in zip(*outs):
      m1 = n.new('ShaderNodeMix'); m1.data_type = 'RGBA'; Lk.new(edge, m1.inputs['Factor']); Lk.new(b_, m1.inputs[6]); Lk.new(a_, m1.inputs[7]); res.append(m1.outputs[2])
    return res
  cur = layer(layers[0])
  for w, i in zip(wts, layers[1:]):
    lay = layer(i); nxt = []
    for a_, b_ in zip(cur, lay):
      mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(w, mx.inputs['Factor']); Lk.new(a_, mx.inputs[6]); Lk.new(b_, mx.inputs[7]); nxt.append(mx.outputs[2])
    cur = nxt
  if breakup:
    mv = n.new('ShaderNodeMapRange'); mv.inputs[3].default_value = 0.82; mv.inputs[4].default_value = 1.15; Lk.new(macro, mv.inputs[0])
    mm = n.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1.0
    Lk.new(cur[0], mm.inputs[6]); Lk.new(mv.outputs[0], mm.inputs[7]); Lk.new(mm.outputs[2], b.inputs['Base Color'])
  else: Lk.new(cur[0], b.inputs['Base Color'])
  sp = n.new('ShaderNodeSeparateColor'); Lk.new(cur[2], sp.inputs[0]); Lk.new(sp.outputs[1], b.inputs['Roughness'])
  nm = n.new('ShaderNodeNormalMap'); Lk.new(cur[1], nm.inputs['Color']); Lk.new(nm.outputs[0], b.inputs['Normal'])
  return m
g.data.materials.append(ground_mat(['forest_ground_04', 'leafy_grass', 'sparse_grass', 'brown_mud_02', 'burned_ground_01'], 20, os.environ.get('NO_BREAKUP') != '1'))
def place(i, x, y, rot=0, scale=1.0):
  p = os.path.join(PROPS, i + '_bl.glb')   # the copy without meshopt (Blender 4.5 cannot read EXT_meshopt_compression)
  if not os.path.exists(p): p = os.path.join(PROPS, i + '.glb')
  if not os.path.exists(p): print('missing', i); return
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p)
  for o in set(bpy.data.objects) - before:
    if o.type == 'MESH' and not o.name.endswith('LOD0'): bpy.data.objects.remove(o); continue
    if o.parent is None: o.location = (x, y, 0.35 * math.sin(x * 0.21) * math.cos(y * 0.17) - 0.02); o.rotation_euler[2] = math.radians(rot); o.scale = (scale,) * 3
# ground cover from the scatter pipeline: same rules + gate the game uses (tools/pipes/scatter)
SCAT = os.environ.get('SCATTER_DIR', os.path.join(os.path.dirname(PROPS.rstrip('/')), 'scatter_bl'))
if not os.path.isdir(SCAT): SCAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'assets', 'scatter_bl')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scatter'))
def H(x, y):
  r = np.hypot(x, y); return 0.35 * np.sin(x * 0.21) * np.cos(y * 0.17) + np.maximum(0, r - 9) ** 1.4 * 0.035
SCATTER_GATE = None
def blade_grass(obj, count):
  # stand-in for the game's GPU blade grass (shader grass driven by the same splat: density = meadow + 0.6 dry,
  # killed by mud/ash). Hair strands with root-to-tip colour; heights from the layer (meadow taller, dry shorter).
  vg = obj.vertex_groups.new(name='grass'); vl = obj.vertex_groups.new(name='len')
  import splat as SPL2
  for v in obj.data.vertices:
    w = SPL2.sample(SP, 60, v.co.x, v.co.y); d = float(np.clip((w[0] + 0.6 * w[1]) * (1 - w[2]) * (1 - w[3]), 0, 1))
    vg.add([v.index], d, 'REPLACE'); vl.add([v.index], float(np.clip(0.45 + 0.55 * w[0] - 0.2 * w[1], 0.2, 1)), 'REPLACE')
  ps = obj.modifiers.new('grass', 'PARTICLE_SYSTEM').particle_system; st = ps.settings
  st.type = 'HAIR'; st.count = count; st.use_advanced_hair = True; st.emit_from = 'FACE'; st.distribution = 'RAND'
  st.child_type = 'INTERPOLATED'; st.child_percent = 12; st.rendered_child_count = 12; st.child_radius = 0.12; st.clump_factor = 0.35
  st.roughness_1 = 0.03; st.roughness_endpoint = 0.06; st.length_random = 0.6; st.root_radius = 0.0018; st.tip_radius = 0.0002; st.radius_scale = 1.0
  st.use_close_tip = True; st.factor_random = 0.25; st.normal_factor = 1.0; st.brownian_factor = 0.0; st.kink = 'NO'
  st.roughness_2 = 0.04; st.roughness_2_size = 0.3; st.root_radius = 0.004; st.tip_radius = 0.0
  st.hair_length = 0.34          # last: setting it rewrites normal_factor (Blender particle gotcha)
  ps.vertex_group_density = 'grass'; ps.vertex_group_length = 'len'
  gm = bpy.data.materials.new('blades'); gm.use_nodes = True; nn = gm.node_tree.nodes; LL = gm.node_tree.links; bb = nn['Principled BSDF']
  hi = nn.new('ShaderNodeHairInfo'); cr = nn.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
  e[0].color = (0.035, 0.05, 0.012, 1); e[1].color = (0.30, 0.31, 0.10, 1); e.new(0.55).color = (0.11, 0.16, 0.035, 1)
  rv = nn.new('ShaderNodeMix'); rv.data_type = 'RGBA'; LL.new(hi.outputs['Random'], rv.inputs['Factor']); LL.new(cr.outputs[0], rv.inputs[6]); rv.inputs[7].default_value = (0.28, 0.24, 0.1, 1)
  mr = nn.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; LL.new(hi.outputs['Random'], mr.inputs[0]); mr.inputs[1].default_value = 0.35; LL.new(mr.outputs[0], rv.inputs['Factor'])
  LL.new(hi.outputs['Intercept'], cr.inputs[0]); LL.new(rv.outputs[2], bb.inputs['Base Color']); bb.inputs['Roughness'].default_value = 0.6
  bb.inputs['Transmission Weight'].default_value = 0.0
  bb.inputs['Subsurface Weight'].default_value = 0.15
  obj.data.materials.append(gm); st.material = len(obj.data.materials)
if os.environ.get('NO_BLADES') != '1': blade_grass(g, int(os.environ.get('BLADES', '120000')))
if os.path.isdir(SCAT) and os.environ.get('NO_SCATTER') != '1':
  import scatter as S
  B, VI = S.load('era1_camp', SCAT); PR = json.load(open(os.path.join(os.path.dirname(S.__file__), 'camp_props.json')))
  INST = S.generate(B, VI, PR, 60, height=H, sp=SP); SCATTER_GATE = S.gate(B, INST, PR, 60, sp=SP); print('SCATTER', json.dumps(SCATTER_GATE))
  INST = S.keep(B, INST, *((-1.5, -6.2) if FR == 1 else (0, 0)))   # what the game draws from the camera spot
  tmpl = {}
  for aid in VI:
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(SCAT, aid + '_bl.glb'))
    for o in set(bpy.data.objects) - before:
      if o.type == 'MESH' and o.name.endswith('LOD0'): tmpl[o.name] = o.data
      bpy.data.objects.remove(o)
  col = bpy.data.collections.new('scatter'); sc.collection.children.link(col)
  import mathutils as MU
  for it in INST:
    me = tmpl.get(it['v'])
    if me is None: continue
    o = bpy.data.objects.new('s', me); col.objects.link(o)
    o.location = (it['x'], it['y'], float(H(it['x'], it['y'])) - 0.01); o.rotation_euler = (it['rx'], it['ry'], it['rz']); o.scale = (it['s'],) * 3
place('hearth_ring', 0, 0); place('hide_tent', -4.2, 3.4, 20); place('longhouse', 6, 12, -15)
place('firewood', 2.4, 1.6, 70); place('clay_pot', 1.1, -0.6, 0); place('reed_basket', -1.4, -1.2, 30)
place('quern', -2.6, 0.4, 10); place('sledge', 3.6, -2.6, 120); place('drying_rack', -6, -1, 80)
place('water_skin', 1.5, -1.1, 0); place('hand_axe', -2.3, 0.55, 40); place('fire_stones', 0.9, 0.7, 0)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 32; cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 5.5; cam.data.dof.aperture_fstop = 5.6
def aim(px, py, pz, tx, ty, tz):
  import mathutils
  cam.location = (px, py, pz); cam.rotation_euler = (mathutils.Vector((tx, ty, tz)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
def visible_cover():
  # gate on what the camera sees, not on footprints: 1-sample Cycles pass where every non-scatter object is a
  # holdout and the film is transparent, so alpha = scatter coverage. Works headless (no EGL needed).
  smp, dn, ft, pct = sc.cycles.samples, sc.cycles.use_denoising, sc.render.film_transparent, sc.render.resolution_percentage
  sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.render.film_transparent = True; sc.render.resolution_percentage = 50
  ho = [o for o in sc.objects if o.type == 'MESH' and o != g and not (o.users_collection and o.users_collection[0].name == 'scatter')]
  for o in ho: o.is_holdout = True
  hm = bpy.data.materials.new('hold'); hm.use_nodes = True; hn = hm.node_tree.nodes; hn.remove(hn['Principled BSDF'])
  hm.node_tree.links.new(hn.new('ShaderNodeHoldout').outputs[0], hn['Material Output'].inputs[0])
  keep_m = g.data.materials[0]; g.data.materials[0] = hm          # soil is holdout, its blade grass (slot 2) still renders
  sc.render.filepath = '/tmp/_mask.png'; bpy.ops.render.render(write_still=True)
  for o in ho: o.is_holdout = False
  g.data.materials[0] = keep_m
  sc.cycles.samples, sc.cycles.use_denoising, sc.render.film_transparent, sc.render.resolution_percentage = smp, dn, ft, pct
  im = bpy.data.images.load('/tmp/_mask.png'); w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[..., 3]
  band = px[: int(h * 0.6)]           # rows bottom->top: the ground in front of the camera up to the horizon
  return float((band > 0.5).mean())
def tiling_check():
  # top-down 24 m view of the bare terrain shader (no cover): a tile period shows as an autocorrelation peak
  import tiling as TL
  hide = [o for o in sc.objects if o.type == 'MESH' and o != g]
  for o in hide: o.hide_render = True
  md = g.modifiers.get('grass'); mshow = md.show_render if md else None
  if md: md.show_render = False
  cd = bpy.data.cameras.new('top'); cd.type = 'ORTHO'; cd.ortho_scale = 24; top = bpy.data.objects.new('top', cd); sc.collection.objects.link(top)
  top.location = (9, -9, 30); top.rotation_euler = (0, 0, 0); oc = sc.camera; sc.camera = top
  rx, ry, smp = sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples
  sc.render.resolution_x = sc.render.resolution_y = 512; sc.cycles.samples = 16; sc.render.filepath = '/tmp/_tile.png'
  bpy.ops.render.render(write_still=True)
  sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = rx, ry, smp; sc.camera = oc
  for o in hide: o.hide_render = False
  if md: md.show_render = mshow
  im = bpy.data.images.load('/tmp/_tile.png'); w_, h_ = im.size; px = np.array(im.pixels[:], np.float32).reshape(h_, w_, 4)
  lum = px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722; v, lag = TL.score(lum)
  import shutil; shutil.copy('/tmp/_tile.png', os.path.splitext(OUT)[0] + '_tile.png')
  return v, lag * 24 / 512
TILE_GATE = None
if os.environ.get('NO_TILE_CHECK') != '1':
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
  tv, tl = tiling_check(); lim = BIOME['gate'].get('tiling_max', 0.3)
  TILE_GATE = {'tiling_peak': round(tv, 3), 'period_m': round(tl, 2), 'limit': lim, 'verdict': 'PASS' if tv <= lim else 'FIX'}
  print('TILING', json.dumps(TILE_GATE))
if FR == 1:
  aim(-1.5, -6.2, 1.65, 0.6, 2.5, 0.6)
  if SCATTER_GATE is not None:
    vc = visible_cover(); SCATTER_GATE['visible_cover'] = round(vc, 3)
    lim = B['gate'].get('visible_cover_min', 0.2)
    if vc < lim: SCATTER_GATE['issues'].append('camera sees bare ground (visible cover %.2f < %.2f)' % (vc, lim)); SCATTER_GATE['verdict'] = 'FIX'
    print('SCATTER_VISIBLE', vc)
  sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
else:
  base, ext = os.path.splitext(OUT)
  for f in range(FR):
    t = f / FR; ang = math.radians(-110 + 70 * t)
    aim(7.5 * math.cos(ang), 7.5 * math.sin(ang), 1.7, 0, 1.5, 0.6)
    sc.render.filepath = '%s_%03d%s' % (base, f, ext); bpy.ops.render.render(write_still=True)
if SCATTER_GATE: json.dump(SCATTER_GATE, open(os.path.splitext(OUT)[0] + '_scatter.json', 'w'), indent=1)
if TILE_GATE: json.dump(TILE_GATE, open(os.path.splitext(OUT)[0] + '_tiling.json', 'w'), indent=1)
print('CAMP_DONE')
