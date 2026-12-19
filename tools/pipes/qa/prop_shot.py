# Photo-bar shot of one prop: on scanned ground, lit by a captured sky (same light as the camp and the game),
# framed the way a person photographs an object (eye a little above, object filling ~60% of the frame).
#   blender -b -P prop_shot.py -- PROP_BL.glb TEX SKY OUT.png [time] [res]
import bpy, sys, os, math, json, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; G, TEX, SKY, OUT = a[:4]; T = a[4] if len(a) > 4 else 'late_afternoon'; RES = int(a[5]) if len(a) > 5 else 640; STUDIO = len(a) > 6 and a[6] == 'studio'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.render.resolution_x = sc.render.resolution_y = RES
# render realism (Duet b3, 15 Dec): RR_* flags, each on by default, =0 gives the old setup. RR_SAMPLES: 64 samples + the
# denoiser smoothed fine texture into plastic and left sun-glint blotches on glossy panels (car bonnets); a photo keeps grain
RR_SAMPLES = int(os.environ.get('RR_SAMPLES', '0'))   # opt-in (hukg42 16 Dec: neutral on checked refs, controls unchanged; see LESSONS)
if RR_SAMPLES > 0: sc.cycles.samples = RR_SAMPLES; sc.cycles.sample_clamp_indirect = 10.0; sc.cycles.denoising_prefilter = 'ACCURATE'
def _rr(flag): return os.environ.get(flag, '0') not in ('0', '')   # opt-in: RR_EDGE=1 RR_EYE=1 RR_STUDIO_ENV=1
sc.cycles.transparent_max_bounces = 64   # dense alpha cut-outs (grass clumps, crowns, wheat) went black past the default 8 layers (animals/plants thread 11 Dec)
VIEW = os.environ.get('VIEW', 'AgX'); sc.view_settings.view_transform = VIEW; sc.view_settings.look = 'AgX - Medium High Contrast' if VIEW == 'AgX' else 'None'   # VIEW lab: AgX bleaches bright tops (top_check)
sky = json.load(open(os.path.join(SKY, 'sky.json')))['times'][T]; YAW = math.radians(sky.get('yaw_deg', 0))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(SKY, 'env_%s.hdr' % T))
rot = nt.nodes.new('ShaderNodeMapping'); rot.inputs['Rotation'].default_value = (0, 0, YAW); nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], rot.inputs[0])
nt.links.new(rot.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.angle = math.radians(0.8)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import light as LGT; print('LIGHT', LGT.setup(bpy, sc, sky, sun))
phi = math.radians(sky['sun_azimuth_deg']) + YAW; el = math.radians(max(4, sky['sun_elevation_deg']))
# BACKPLATE=<Poly Haven HDRI id or .hdr path>: a real photographed place lights the shot AND is seen behind it (the sky-only
# probe gives an empty synthetic horizon). Its own sun (unclipped HDR) does the direct light: the lamp is switched off and
# the sun direction is read from the brightest texel so the camera keeps the sun over its shoulder.
BP = os.environ.get('BACKPLATE', 'forest_grove')   # woodlab1/2 (11 Dec): forest_grove lifts every real-scan control's realness (trunk -5.5 -> -1.7, ladder -6.4 -> -1.0, boulder -4.8 -> -1.5) over meadow_2
if BP == 'none': BP = ''
os.environ['BACKPLATE'] = BP
if BP and not STUDIO:
  import numpy as _np, urllib.request as _u
  if not BP.endswith('.hdr'):
    cache = os.environ.get('HDRI_CACHE', '/tmp/hdri'); os.makedirs(cache, exist_ok=True); pth = os.path.join(cache, BP + '_2k.hdr')
    if not os.path.exists(pth):
      fj = json.loads(_u.urlopen(_u.Request('https://api.polyhaven.com/files/' + BP, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
      open(pth, 'wb').write(_u.urlopen(_u.Request(fj['hdri']['2k']['hdr']['url'], headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
    BP = pth
  env.image = bpy.data.images.load(BP); rot.inputs['Rotation'].default_value = (0, 0, 0); sun.data.energy = 0.0
  # BP_SUN (machines 14 Dec: field shots held only by contrast z -1.7..-1.9 on soft forest_grove): a hard sun lamp along the
  # plate's own brightest direction, in units of the plate's horizontal irradiance (0 = off, the default)
  BP_SUN_K = float(os.environ.get('BP_SUN', '0'))
  W_, H_ = env.image.size; px_ = _np.array(env.image.pixels[:], _np.float32).reshape(H_, W_, 4)[..., :3].sum(-1)
  vy, ux = _np.unravel_index(int(px_.argmax()), px_.shape)
  phi = (ux / W_) * 2 * math.pi; el = max(math.radians(4), (vy / H_ - 0.5) * math.pi)
  sc.view_settings.exposure = 0.0; print('BACKPLATE', os.path.basename(BP), 'sun az', round(math.degrees(phi)), 'el', round(math.degrees(el)))
  # ground albedo the photographed place implies (for the in-focus ground patch, GROUND_PATCH): albedo = pi L_ground / E,
  # L_ground = mean radiance 8-40 deg below the horizon, E = horizontal irradiance from the upper hemisphere (sun included)
  _rgb = _np.array(env.image.pixels[:], _np.float32).reshape(H_, W_, 4)[::4, ::4, :3]; _h = _rgb.shape[0]
  _el = ((_np.arange(_h) + 0.5) / _h - 0.5) * math.pi; _up = _el > 0
  _E = (_rgb[_up] * (_np.sin(_el[_up]) * _np.cos(_el[_up]) * (math.pi / _h) * (2 * math.pi / _rgb.shape[1]))[:, None, None]).sum((0, 1))
  _gr = (_el < math.radians(-8)) & (_el > math.radians(-40)); _Lg = _rgb[_gr].reshape(-1, 3).mean(0)
  BP_ALBEDO = _np.clip(math.pi * _Lg / _np.maximum(_E, 1e-4), 0.02, 0.6); print('BP_ALBEDO', [round(float(x), 3) for x in BP_ALBEDO])
  _bpm = float(BP_ALBEDO.mean()); _bfl = float(os.environ.get('BP_ALBEDO_MIN', '0.07'))
  if _bpm < _bfl:   # buildings 12 Dec: very strong-sun plates (suburban_garden 0.04, pretville_street 0.03) imply near-black ground and graded the lawn black; real grass/asphalt ~0.1-0.25
    print('PLATE_DARK', round(_bpm, 3), '< %.2f: ground albedo lifted to the floor, prefer another plate' % _bfl, flush=True); BP_ALBEDO = BP_ALBEDO * (_bfl / max(_bpm, 1e-4))
  BP_RGB_SMALL, BP_E, BP_EL = _rgb, _E, _el
  if BP_SUN_K > 0:
    sun.data.energy = BP_SUN_K * float(_np.mean(_E)) / max(math.sin(el), 0.2); sun.data.angle = math.radians(float(os.environ.get('BP_SUN_ANGLE', '1.0')))
    print('BP_SUN', BP_SUN_K, 'energy', round(sun.data.energy, 3), flush=True)
  _fd = float(os.environ.get('SKY_FILL_SAT', '0.35'))   # dry_hay_field sledge: cast +0.090 at 1.0, +0.035 at 0.45
  if _fd < 1.0:
    # the plate's shade is warmed by sunlit ground and haze; our subject's shade saw the raw blue dome (paste_gate
    # shade cast +0.09..0.13 on open plates). Light the scene with a less saturated dome; the camera still sees the
    # photo itself (Light Path: camera rays get the original).
    lp_ = nt.nodes.new('ShaderNodeLightPath'); hs_w = nt.nodes.new('ShaderNodeHueSaturation'); hs_w.inputs['Saturation'].default_value = _fd
    mx_w = nt.nodes.new('ShaderNodeMix'); mx_w.data_type = 'RGBA'; nt.links.new(env.outputs[0], hs_w.inputs['Color'])
    nt.links.new(lp_.outputs['Is Camera Ray'], mx_w.inputs[0]); nt.links.new(hs_w.outputs['Color'], mx_w.inputs[6]); nt.links.new(env.outputs[0], mx_w.inputs[7])
    nt.links.new(mx_w.outputs[2], nt.nodes['Background'].inputs[0])
d = mathutils.Vector((-math.cos(phi) * math.cos(el), math.sin(phi) * math.cos(el), math.sin(el))); sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
def drop_bake_colours(objs):   # Poly Haven COLOR_0 is often a bake mask (CoffeeTable_01, Television_01): the importer multiplies
  # it into base colour and the scan renders near black. Cut every vertex-colour link (white) - for Poly Haven controls only.
  for o in objs:
    if o.type != 'MESH': continue
    for sl in o.material_slots:
      m = sl.material
      if not (m and m.use_nodes): continue
      for nd in [n for n in m.node_tree.nodes if n.type in ('VERTEX_COLOR', 'ATTRIBUTE')]:
        for l in list(nd.outputs[0].links):
          to = l.to_socket; m.node_tree.links.remove(l)
          try: to.default_value = (1, 1, 1, 1) if len(to.default_value) == 4 else (1, 1, 1)
          except Exception:
            try: to.default_value = 1.0
            except Exception: pass
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=G)
obs = [o for o in set(bpy.data.objects) - before]
if os.environ.get('PS_DROP_VCOL') == '1': drop_bake_colours(obs)   # controls only: OUR glbs DO carry COLOR_0 on purpose (buildings' daub weathering, hut.py), so never by default
if os.environ.get('PS_HOOK'):   # opt-in: a script run with obs in scope after import (fibres/fur.py grows real fibre fur for the photo bar; nature flb540, 18 Dec)
  exec(compile(open(os.environ['PS_HOOK']).read(), os.environ['PS_HOOK'], 'exec'), globals())
HASLOD = any(o.type == 'MESH' and '_LOD' in o.name for o in obs)      # buildings are parts without LOD names
def _lod_of(o):
  while o:
    if '_LOD' in o.name: return o.name.rsplit('_LOD', 1)[1][:1]
    o = o.parent
  return None
for o in obs:   # keep the wanted LOD and what hangs under it (modelled contents, plugs, lids: 12 Dec, grain in the pot vanished)
  if HASLOD and o.type == 'MESH' and _lod_of(o) != os.environ.get('LOD', '0'): bpy.data.objects.remove(o)
_shapes = {pb.custom_shape for a in bpy.data.objects if a.type == 'ARMATURE' and a.pose for pb in a.pose.bones if pb.custom_shape}   # 19 Dec (game thread): glTF import adds a 2 m Icosphere bone shape for rigged glbs; framed, it put the ground 1 m under the animal
ms = [o for o in bpy.data.objects if o.type == 'MESH' and not o.get('tw_ground') and o not in _shapes and o.name in bpy.context.scene.objects]   # tw_ground: ground dressing shipped with a building (trodden path): rendered, never framed
def _posed_pts(ms):   # 19 Dec (game thread): a rigged glb renders POSED (armature/shape keys); rest-pose verts put the ground plane under the rest feet and the animal floated
  bpy.context.scene.frame_set(bpy.context.scene.frame_current); dg_ = bpy.context.evaluated_depsgraph_get(); out_ = []
  for o in ms:
    oe_ = o.evaluated_get(dg_); me_ = oe_.to_mesh()
    out_ += [oe_.matrix_world @ v.co for v in me_.vertices]; oe_.to_mesh_clear()
  return out_
pts = _posed_pts(ms) if os.environ.get('POSED_PTS', '1') == '1' else [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)]); dims = hi - lo
size = max(dims)
bpy.ops.mesh.primitive_plane_add(size=size * 40, calc_uvs=True); g = bpy.context.object; g.location.z = lo.z - 0.002
m = bpy.data.materials.new('g'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
uv = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); r = size * 40 / 3.0; mp.inputs['Scale'].default_value = (r, r, 1); L.new(uv.outputs['UV'], mp.inputs[0])
for k, inp, data in (('d', 'Base Color', False), ('arm', None, True), ('n', None, True)):
  t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, '%s_%s.webp' % (os.environ.get('GROUND', 'forest_ground_04' if STUDIO else 'leafy_grass'), k))); L.new(mp.outputs[0], t.inputs[0])
  if data: t.image.colorspace_settings.name = 'Non-Color'
  if k == 'd': L.new(t.outputs[0], b.inputs['Base Color'])
  elif k == 'arm': s_ = n.new('ShaderNodeSeparateColor'); L.new(t.outputs[0], s_.inputs[0]); L.new(s_.outputs[1], b.inputs['Roughness'])
  else: nm = n.new('ShaderNodeNormalMap'); L.new(t.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
g.data.materials.append(m)
GROUNDED = bool(os.environ.get('BACKPLATE')) and not STUDIO and not os.environ.get('WATERLINE')   # owner 11 Dec: things looked placed/pasted onto the photo
SINK = float(os.environ.get('SINK', '0.01' if GROUNDED else '0'))   # real things settle a centimetre into soil/litter; a base resting exactly on the plane reads as floating
if GROUNDED and 'SINK' not in os.environ and os.environ.get('SETTLE', '1') == '1':   # owner 12 Dec: settle like people do
  try:   # embed by how far THIS shape settles before it bears on its underside (qa/settle.py), never less than 1 cm
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from settle import settle as _settle; import numpy as _np_s
    _st = _settle(_np_s.array([tuple(p) for p in pts]))
    if _st.get('settle_m') is not None: SINK = max(SINK, _st['settle_m'] + 0.003)
    print('SETTLE', _st.get('settle_m'), _st.get('seated_share', _st.get('seated_share_at_cap')), 'sink', round(SINK, 4))
    _SETTLE_M = _st.get('settle_m')
  except Exception as e: print('SETTLE_SKIP', repr(e)[:80])
if SINK: g.location.z += SINK
if os.environ.get('BACKPLATE') and not STUDIO:   # the photographed place shows through; the ground only catches shadows
  g.is_shadow_catcher = True
WL = os.environ.get('WATERLINE')
if WL and not STUDIO:   # boats are photographed afloat: the ground becomes open water at the draft (opt-in, build thread 10 Dec)
  # opaque dark body colour, not glass + absorption volume: Cycles' sun doesn't reach through a glass surface into a
  # volume, so open water from above came out black (asset thread, water.py water_mat). Below the waterline is hidden,
  # as in murky river water.
  g.location.z = lo.z + float(WL); g.is_shadow_catcher = False
  mw = bpy.data.materials.new('water'); mw.use_nodes = True; nw = mw.node_tree.nodes; Lw = mw.node_tree.links; bw = nw['Principled BSDF']
  bw.inputs['Base Color'].default_value = (0.012, 0.016, 0.01, 1); bw.inputs['Roughness'].default_value = 0.07; bw.inputs['IOR'].default_value = 1.333
  # ripples in METRES (object coords; the old Generated-coord noise was ~375 m across on a 15 m ship's 600 m sheet, so the
  # water read as a flat saturated mirror of the sky; build thread vehicles28): wind chop ~0.5-1.5 m + capillaries ~5 cm,
  # stretched across the wind; the hull's dark reflection comes for free once the surface is broken up
  tcw = nw.new('ShaderNodeTexCoord'); mpw = nw.new('ShaderNodeMapping'); mpw.inputs['Scale'].default_value = (1.0, 2.2, 1.0); Lw.new(tcw.outputs['Object'], mpw.inputs[0])
  nz = nw.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = float(os.environ.get('RIPPLE_SCALE', '1.2')); nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.62; Lw.new(mpw.outputs[0], nz.inputs['Vector'])
  nz2 = nw.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 18.0; nz2.inputs['Detail'].default_value = 4; Lw.new(mpw.outputs[0], nz2.inputs['Vector'])
  bm_ = nw.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = float(os.environ.get('RIPPLE', '0.35')); bm_.inputs['Distance'].default_value = 0.05; Lw.new(nz.outputs['Fac'], bm_.inputs['Height'])
  bm2_ = nw.new('ShaderNodeBump'); bm2_.inputs['Strength'].default_value = 0.15; bm2_.inputs['Distance'].default_value = 0.01; Lw.new(nz2.outputs['Fac'], bm2_.inputs['Height']); Lw.new(bm_.outputs['Normal'], bm2_.inputs['Normal'])   # bump-units: fac (noise Fac x 1 cm ripple amplitude)
  Lw.new(bm2_.outputs['Normal'], bw.inputs['Normal'])
  if 'BP_RGB_SMALL' in globals():
    # body colour from the photographed place's own water/ground near the horizon in the view direction (green-grey
    # harbour water vs our saturated blue); scattered light only, the mirror part is Fresnel on top
    _azv = (phi + math.radians(float(os.environ.get('SUN_OFF_DEG', '35'))) + math.pi) % (2 * math.pi); _w = BP_RGB_SMALL.shape[1]
    _cols = (_np.arange(_w) + 0.5) / _w * 2 * math.pi; _cm = _np.abs((_cols - _azv + math.pi) % (2 * math.pi) - math.pi) < math.radians(45)
    _rm = (BP_EL < math.radians(-3)) & (BP_EL > math.radians(-30)); _Lw = _np.median(BP_RGB_SMALL[_rm][:, _cm].reshape(-1, 3), 0)
    _aw = _np.clip(math.pi * _Lw / _np.maximum(BP_E, 1e-4) * 0.35, 0.004, 0.12)   # most of what is seen on water is reflection: the body is darker
    bw.inputs['Base Color'].default_value = (float(_aw[0]), float(_aw[1]), float(_aw[2]), 1); bw.inputs['Roughness'].default_value = 0.1
    print('WATER_BODY', [round(float(x), 3) for x in _aw])
  g.data.materials[0] = mw
  # no water inside the hull: cut the boat's waterline outline (2D convex hull of the hull points at the waterline) out of
  # the water sheet (vehicles4: the dugout's floor sat below the waterline and the boat read as flooded and black inside)
  wl_ = lo.z + float(WL); band_ = [(p.x, p.y) for p in pts if abs(p.z - wl_) < max(0.02, min(dims.z * 0.04, 0.1))]   # capped: on a 13 m-tall tug 4 % was a 0.5 m band that took in the propeller and the counter's aperture (vehicles93)
  if len(band_) >= 3 and os.environ.get('WATER_CUT', '1') == '1':   # only hulls that hold water (a raft's logs must sit IN the water: vehicles6)
    band_ = sorted(set((round(x, 4), round(y, 4)) for x, y in band_))
    def cross_(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo_h, up_h = [], []
    for p_ in band_:
      while len(lo_h) >= 2 and cross_(lo_h[-2], lo_h[-1], p_) <= 0: lo_h.pop()
      lo_h.append(p_)
    for p_ in reversed(band_):
      while len(up_h) >= 2 and cross_(up_h[-2], up_h[-1], p_) <= 0: up_h.pop()
      up_h.append(p_)
    hull_ = lo_h[:-1] + up_h[:-1]; n_ = len(hull_)
    vs_ = [(x, y, wl_ - 1.0) for x, y in hull_] + [(x, y, wl_ + 1.0) for x, y in hull_]
    fs_ = [tuple(range(n_ - 1, -1, -1)), tuple(range(n_, 2 * n_))] + [(k, (k + 1) % n_, n_ + (k + 1) % n_, n_ + k) for k in range(n_)]
    cm_ = bpy.data.meshes.new('cut'); cm_.from_pydata(vs_, [], fs_); cm_.update(); co_ = bpy.data.objects.new('cut', cm_); sc.collection.objects.link(co_)
    # cut a fine grid, not the single 600 m quad: the exact boolean left one huge n-gon around the hole whose
    # triangulation dropped wedges, rendered as black triangles beside the hull (build thread vehicles38 plank boat)
    import bmesh as _bm
    _b = _bm.new(); _b.from_mesh(g.data); _bm.ops.subdivide_edges(_b, edges=_b.edges[:], cuts=96, use_grid_fill=True); _b.to_mesh(g.data); _b.free()
    bo_ = g.modifiers.new('cut', 'BOOLEAN'); bo_.operation = 'DIFFERENCE'; bo_.object = co_; bo_.solver = 'EXACT'
    bpy.context.view_layer.objects.active = g; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(co_)
if STUDIO:   # neutral seamless backdrop, as museum/reference photos are shot: mid-grey matte, soft light
  m2 = bpy.data.materials.new('studio'); m2.use_nodes = True; bb = m2.node_tree.nodes['Principled BSDF']
  _bg = float(os.environ.get('STUDIO_BG', '0.42')); bb.inputs['Base Color'].default_value = (_bg, _bg, _bg * 0.98, 1); bb.inputs['Roughness'].default_value = 1.0   # STUDIO_BG: museum photos use black velvet or white sweeps too
  g.data.materials[0] = m2; sun.data.angle = math.radians(12)
  sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.8, 0.8, 1)
  for l_ in list(sc.world.node_tree.links):
    if l_.to_node.name == 'Background': sc.world.node_tree.links.remove(l_)
  sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.0; sc.view_settings.exposure = math.log2(math.pi / (sun.data.energy * 0.5 + math.pi * 0.8))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
# light comes from over the photographer's shoulder, a bit to the side. (Was phi + 150 deg, which put the camera nearly
# INTO the sun: every field shot was backlit, shadows toward the lens, dark and flat - the field controls' luma/contrast
# misses, 10 Dec.) Camera direction from the subject = (-cos az, sin az), same convention as the sun vector d.
_hx, _hy = hi.x - lo.x, hi.y - lo.y
# thin flat subjects (fence, gate, hurdle) in the studio rim key showed only their shaded face: the colour gate read a
# wattle fence 0.15 vs real 0.18 whatever the albedo (machines 14 Dec). Studio only: key at 60 deg and the broad face
# turned to the bisector of key and lens (lit and seen at ~cos 30). STUDIO_THIN=0 off, =1 force; auto at depth < 0.15 width
STUDIO_THIN = STUDIO and not os.environ.get('SIDE_ON') and (os.environ.get('STUDIO_THIN') == '1' or (os.environ.get('STUDIO_THIN', 'auto') == 'auto' and min(_hx, _hy) < 0.15 * max(_hx, _hy)))
c = (lo + hi) / 2; az = phi + math.radians(float(os.environ.get('SUN_OFF_DEG', ('60' if STUDIO_THIN else '150') if STUDIO else '35')))   # studio keeps its soft rim key (controls pass)
if STUDIO_THIN:
  _bis = math.atan2(math.sin(phi) + math.sin(az), -math.cos(phi) - math.cos(az))   # heading (atan2(y, -x) convention) of the key/lens bisector
  _cur = math.atan2(-1.0, 0.0) if _hx >= _hy else math.atan2(0.0, 1.0)   # normal -y -> (x=0,y=-1); -x -> (x=-1,y=0) in the same (y, -x) convention
  _rot = _bis - _cur; _roots_t = set()
  for o in ms:
    _r = o
    while _r.parent is not None: _r = _r.parent
    _roots_t.add(_r)
  for o in _roots_t: o.matrix_world = mathutils.Matrix.Translation(c) @ mathutils.Matrix.Rotation(_rot, 4, 'Z') @ mathutils.Matrix.Translation(-c) @ o.matrix_world
  bpy.context.view_layer.update()
  pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]; lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)]); dims = hi - lo
  print('STUDIO_THIN turn', round(math.degrees(_rot)), 'key off 60', flush=True)
dist = size / (2 * math.tan(math.radians(39.6) / 2)) / 0.62 + size * 0.3
# things with a front (a building's door) turn it to the camera, as a photographer would
import json as _j
for o in [x for x in bpy.data.objects if x.get('tw') is not None]:     # live objects only (some of obs were removed)
  tw_ = o.get('tw')
  if isinstance(tw_, str) and 'front_az' in tw_ and o.parent is None:
    want = math.atan2(math.sin(az), -math.cos(az))   # importer roots use quaternions: rotate the world matrix
    if '"building"' in tw_: want += math.radians(float(os.environ.get('FRONT_TURN', '15')))   # three-quarter view, as photographed
    o.matrix_world = mathutils.Matrix.Translation(c) @ mathutils.Matrix.Rotation(want - _j.loads(tw_)['front_az'], 4, 'Z') @ mathutils.Matrix.Translation(-c) @ o.matrix_world
    bpy.context.view_layer.update()
if os.environ.get('SIDE_ON'):   # build thread 11 Dec: bicycles/cars are photographed in profile; turn the subject (not the camera, so light stays) so its -Y side faces the lens, then SIDE_ON degrees toward three-quarter
  want = math.atan2(math.sin(az), -math.cos(az)) + math.pi / 2 + math.radians(float(os.environ['SIDE_ON']))
  _roots = set()
  for o in ms:
    try: _r = o
    except ReferenceError: continue
    while _r.parent is not None: _r = _r.parent
    _roots.add(_r)
  for o in _roots:
    o.matrix_world = mathutils.Matrix.Translation(c) @ mathutils.Matrix.Rotation(want, 4, 'Z') @ mathutils.Matrix.Translation(-c) @ o.matrix_world
  bpy.context.view_layer.update()
  pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]; lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)]); dims = hi - lo
BUILDING = any(isinstance(o.get('tw'), str) and '"building"' in o.get('tw') for o in bpy.data.objects)
SPEC_MAX = float(os.environ.get('SPEC_MAX', '0.2' if not STUDIO else '9'))
import re as _re; _GLOSSY = _re.compile(os.environ.get('GLOSSY_OK', r'flint|chert|obsidian|wax|glaz|glass|wet|water|lacquer|polish|ice|metal|varnish|oil|enamel|gem|leaf|skin|eye|hair' + (r'|paint|clearcoat|chrome|lens|mirror|visor' if _rr('RR_GLOSS_NAMES') else '')), _re.I)   # same list as qa/low_spec.py
for m_ in {sl.material for o in bpy.data.objects if o.type == 'MESH' and o != g for sl in o.material_slots if sl.material and sl.material.use_nodes and not _GLOSSY.search(sl.material.name)}:
  # field: rough wood/stone/hide tops mirrored the bright sky at the grazing view and read grey-white, then the meter
  # darkened the rest (build thread 11 Dec: ladder control rung tops luma 0.66 sat 0.06 vs brown sides). Cap dielectric
  # specular on the subject; metals keep theirs.
  for nd_ in m_.node_tree.nodes:
    if nd_.type == 'BSDF_PRINCIPLED' and not nd_.inputs['Metallic'].is_linked and nd_.inputs['Metallic'].default_value < 0.5:
      si_ = nd_.inputs['Specular IOR Level']
      if not si_.is_linked: si_.default_value = min(si_.default_value, SPEC_MAX)
# RR_EDGE: no made thing has a mathematically sharp edge; real edges are rounded a few mm and catch a line of light, which
# is much of how a photo reads hard, solid form (CG tell: flat faces meeting at razor edges, panels with no highlight).
# A Cycles bevel normal on every subject surface (geometry unchanged); radius RR_EDGE_R m, auto by subject size.
if _rr('RR_EDGE'):
  _er = float(os.environ.get('RR_EDGE_R', '0') or 0) or min(0.012, max(0.0008, 0.0012 * size)); _ne = 0
  for m_ in {sl.material for o in bpy.data.objects if o.type == 'MESH' and o != g and not o.get('tw_aux') for sl in o.material_slots if sl.material and sl.material.use_nodes}:
    nt_ = m_.node_tree
    for nd_ in [x for x in nt_.nodes if x.type == 'BSDF_PRINCIPLED']:
      bv_ = nt_.nodes.new('ShaderNodeBevel'); bv_.samples = 8; bv_.inputs['Radius'].default_value = _er; ni_ = nd_.inputs['Normal']
      if ni_.is_linked: nt_.links.new(ni_.links[0].from_socket, bv_.inputs['Normal'])
      nt_.links.new(bv_.outputs['Normal'], ni_); _ne += 1
  print('RR_EDGE r', round(_er, 4), 'bsdfs', _ne)
CAO = float(os.environ.get('CONTACT_AO', '0.3'))   # paste_gate 11 Dec: 0.55 read as a painted-on blot (contact 0.77)
if CAO > 0 and os.environ.get('BACKPLATE') and not STUDIO and not os.environ.get('WATERLINE'):
  # contact darkening: a shadow catcher only gets the sun shadow, so where a thing touches the soil there is no occlusion
  # and it reads as floating (build thread 11 Dec, qa_floating_travois_rest). Rasterise distance to the touching vertices
  # into an alpha decal laid just over the catcher; blob radius grows with the local height of the thing above it.
  import numpy as _np
  P_ = _np.array([tuple(o.matrix_world @ v.co) for o in bpy.data.objects if o.type == 'MESH' and o != g and not o.get('tw_aux') for v in o.data.vertices], _np.float32)   # NOT the catcher: its corners are the lowest points (11 Dec: decal spanned the whole ground, framing pulled out, sledge vanished)
  z0 = float(P_[:, 2].min()); H_ = float(P_[:, 2].max() - z0); low = P_[P_[:, 2] < z0 + max(0.02, 0.05 * H_)]
  rr = min(0.3, max(0.03, 0.12 * H_))
  # a flat-bottomed box (plinth, crate, platform) has only its 4 corner vertices down there: the blobs sat at the
  # corners and the long edges got no occlusion (highward dock, paste contact -8%). Fill every low edge every rr/2.
  _ex = []
  for o in bpy.data.objects:
    if o.type != 'MESH' or o == g or o.get('tw_aux'): continue
    _W = [o.matrix_world @ v.co for v in o.data.vertices]
    for e in o.data.edges:
      p0, p1 = _W[e.vertices[0]], _W[e.vertices[1]]
      if p0.z < z0 + max(0.02, 0.05 * H_) and p1.z < z0 + max(0.02, 0.05 * H_):
        n_ = int((p1 - p0).length / (rr * 0.5))
        _ex += [tuple(p0.lerp(p1, (k + 1) / (n_ + 1))) for k in range(n_)]
  if _ex: low = _np.concatenate([low, _np.array(_ex, _np.float32)])
  if len(low) > 4000: low = low[_np.random.default_rng(3).choice(len(low), 4000, replace=False)]
  m0 = low[:, :2].min(0) - 3 * rr; m1 = low[:, :2].max(0) + 3 * rr; N_ = 192
  gx, gy = _np.meshgrid(_np.linspace(m0[0], m1[0], N_), _np.linspace(m0[1], m1[1], N_)); a_ = _np.zeros((N_, N_), _np.float32)
  for k in range(0, len(low), 256):
    q = low[k:k + 256]; d2 = (gx[..., None] - q[:, 0]) ** 2 + (gy[..., None] - q[:, 1]) ** 2
    a_ = _np.maximum(a_, _np.exp(-d2 / (rr * rr)).max(-1))
  im = bpy.data.images.new('contact_ao', N_, N_, alpha=True); px = _np.zeros((N_, N_, 4), _np.float32); px[..., 3] = a_; im.pixels.foreach_set(px.ravel()); im.pack()
  bpy.ops.mesh.primitive_plane_add(size=1, calc_uvs=True); dp = bpy.context.object; dp.name = 'contact_ao'; dp['tw_aux'] = 1
  dp.scale = (float(m1[0] - m0[0]), float(m1[1] - m0[1]), 1); dp.location = (float(m0[0] + m1[0]) / 2, float(m0[1] + m1[1]) / 2, z0 + 0.0015 + SINK)
  md = bpy.data.materials.new('contact_ao'); md.use_nodes = True; nd = md.node_tree.nodes; Ld = md.node_tree.links; nd.clear()
  ti = nd.new('ShaderNodeTexImage'); ti.image = im; ti.extension = 'EXTEND'; tr = nd.new('ShaderNodeBsdfTransparent'); df = nd.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1)
  mu = nd.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = CAO; Ld.new(ti.outputs['Alpha'], mu.inputs[0])
  mx = nd.new('ShaderNodeMixShader'); Ld.new(mu.outputs[0], mx.inputs[0]); Ld.new(tr.outputs[0], mx.inputs[1]); Ld.new(df.outputs[0], mx.inputs[2])
  oo = nd.new('ShaderNodeOutputMaterial'); Ld.new(mx.outputs[0], oo.inputs['Surface'])
  dp.data.materials.append(md); dp.visible_shadow = False
  print('CONTACT_AO', len(low), 'pts r', round(rr, 3)); CONTACT_PTS = low; CONTACT_H = H_
  # 14 Dec (nature thread flb540 87f591e6): a goat posed mid-gallop hung ~1 m over its shadow (SETTLE None, CONTACT_AO 1
  # pt) and scored realness -2.5, its best ever. A grounded subject that never bears on the ground is not a valid shot:
  # write OUT.grounding.json so qa/precheck.sh (and any verdict) marks it INVALID instead of PASS.
  _sm = globals().get('_SETTLE_M', 'skip'); _cmin = int(os.environ.get('CONTACT_MIN', '10'))
  _float = ((_sm is None) and os.environ.get('ROOTED') != '1') or len(low) < _cmin   # ROOTED=1 (plants, flb540): stems under a wide crown fail settle's seated-share rule; contact points still decide
  # held aloft by a checked physical cause (tw.held_by buoyancy/water/swim + held_by_checked, same rule as world_rules): not floating (highward 15 Dec)
  for _o in bpy.data.objects:
    try: _tw = json.loads(_o.get('tw')) if isinstance(_o.get('tw'), str) else {}
    except Exception: _tw = {}
    if _tw.get('held_by') in ('buoyancy', 'water', 'swim') and _tw.get('held_by_checked'): _float = False; print('SHOT_HELD_BY', _tw['held_by'])
  json.dump({'settle_m': None if _sm in (None, 'skip') else float(_sm), 'settle_ran': _sm != 'skip', 'contact_pts': int(len(low)),
             'contact_min': _cmin, 'floating': bool(_float)}, open(OUT + '.grounding.json', 'w'))
  if _float: print('SHOT_FLOATING settle', _sm, 'contact_pts', len(low), '(< %d or no settle): shot INVALID for verdicts' % _cmin)
if GROUNDED and float(os.environ.get('GROUND_BOUNCE', '1')) > 0 and 'BP_ALBEDO' in globals():
  # sunlit ground bounce in the photo's own ground colour (build thread 11 Dec: paste_gate 'subject shade bluer than
  # the scene shade' +0.12 on farm_road/dry_hay_field). The shadow catcher does not bounce light, so the subject's shaded
  # side saw only the blue dome. An unseen disc (camera rays off) of the backplate ground albedo lights it from below.
  bpy.ops.mesh.primitive_circle_add(vertices=64, radius=max(6.0, 5 * size), fill_type='NGON', location=(c.x, c.y, g.location.z - 0.01)); gb_ = bpy.context.object; gb_.name = 'ground_bounce'; gb_['tw_aux'] = 1
  gb_.visible_camera = False; gb_.visible_shadow = False
  # 12 Dec (nature): laid ABOVE the catcher, the unseen disc still occluded the catcher's sky, so every backplate shot
  # had a darker ground disc with a hard edge 6 m out (the 'horizon seam' behind animals and plants). Now it lies just
  # BELOW the catcher, and the catcher lets bounce rays through (it only has to take shadows for the camera).
  if g.is_shadow_catcher: g.visible_diffuse = False; g.visible_glossy = False
  mb_ = bpy.data.materials.new('ground_bounce'); mb_.use_nodes = True; pb_ = mb_.node_tree.nodes['Principled BSDF']
  pb_.inputs['Base Color'].default_value = (float(BP_ALBEDO[0]), float(BP_ALBEDO[1]), float(BP_ALBEDO[2]), 1); pb_.inputs['Roughness'].default_value = 1.0; pb_.inputs['Specular IOR Level'].default_value = 0.0
  gb_.data.materials.append(mb_)
if GROUNDED and float(os.environ.get('GROUND_PATCH', '1')) > 0 and 'BP_ALBEDO' in globals():
  # owner 11 Dec "objects look placed/pasted": the shadow catcher shows the HDRI dome's ground, projected from infinity,
  # soft and with the wrong perspective, so the subject sat sharp on a blur (build thread paste_gate focus_ratio 1.5-1.7).
  # A real ground patch under and around it: the Poly Haven ground scan whose colour is closest to the backplate's own
  # ground (2k, real size from the API), graded to its albedo, in focus at the subject, fading out into the photo.
  import urllib.request as _u2
  _cand = os.environ.get('GROUND_PATCH_SET', 'forest_ground_04,sparse_grass,brown_mud_02,leafy_grass').split(',')   # by backplate name first, else nearest colour
  _bc = BP_ALBEDO / BP_ALBEDO.sum(); _best = None
  for nm_ in _cand:
    f_ = os.path.join(TEX, nm_ + '_d.webp')
    if not os.path.exists(f_): continue
    im0 = bpy.data.images.load(f_); m0_ = (_np.array(im0.pixels[:], _np.float32).reshape(-1, 4)[::11, :3] ** 2.2).mean(0); bpy.data.images.remove(im0)
    dd_ = float(_np.abs(m0_ / m0_.sum() - _bc).sum())
    if _best is None or dd_ < _best[0]: _best = (dd_, nm_, m0_)
  _bpn = os.path.basename(BP).lower()
  _byname = 'forest_floor' if 'epping' in _bpn else 'forest_leaves_02' if any(w in _bpn for w in ('forest', 'grove', 'wood')) else 'sparse_grass' if any(w in _bpn for w in ('meadow', 'field', 'grass')) else 'coast_sand_01' if any(w in _bpn for w in ('beach', 'coast', 'sand')) else 'coast_land_rocks_01' if any(w in _bpn for w in ('wreck', 'rocks', 'cliff', 'rock')) else os.environ.get('GROUND_PATCH_SCAN') or None
  GP = os.environ.get('GROUND_PATCH_TEX', _byname or (_best[1] if _best else 'forest_ground_04')); _tm = _best[2] if _best and _best[1] == GP else None
  cache_ = os.path.join(os.environ.get('HDRI_CACHE', '/tmp/hdri'), 'ground'); os.makedirs(cache_, exist_ok=True); maps_ = {}; tile_ = 3.0
  try:
    fj_ = json.loads(_u2.urlopen(_u2.Request('https://api.polyhaven.com/files/' + GP, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
    res_ = '4k' if max(dims.x, dims.y) < 1.2 else '2k'   # close-ups: the ground beside a small thing must be as sharp as it (paste_gate focus)
    for k_, key_ in (('d', 'Diffuse'), ('n', 'nor_gl'), ('arm', 'arm')):
      pth_ = os.path.join(cache_, '%s_%s_%s.jpg' % (GP, k_, res_))
      if not os.path.exists(pth_): open(pth_, 'wb').write(_u2.urlopen(_u2.Request(fj_[key_][res_]['jpg']['url'], headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
      maps_[k_] = pth_
    dm_ = json.loads(_u2.urlopen(_u2.Request('https://api.polyhaven.com/info/' + GP, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read()).get('dimensions')
    if dm_: tile_ = min(4.0, max(1.0, float(dm_[0]) / 1000.0))   # coast_sand_01 claims 15 m
  except Exception as e:
    print('GROUND_PATCH_FETCH_FAIL', GP, repr(e)[:60]); maps_ = {k_: os.path.join(TEX, '%s_%s.webp' % (GP, k_)) for k_ in ('d', 'n', 'arm')}
  _fp = max(dims.x, dims.y) / 2; Rp = float(os.environ.get('GROUND_PATCH_R', '0')) or max(0.4, 1.6 * _fp + 0.3)
  bpy.ops.mesh.primitive_circle_add(vertices=96, radius=Rp, fill_type='TRIFAN', location=(c.x, c.y, g.location.z + 0.0004)); gp = bpy.context.object; gp.name = 'ground_patch'; gp['tw_aux'] = 1
  gp.rotation_euler.z = random.Random(5).uniform(0, 6.28) if 'random' in globals() else 1.1
  mg = bpy.data.materials.new('ground_patch'); mg.use_nodes = True; ntg = mg.node_tree; Lg_ = ntg.links; bg_ = ntg.nodes['Principled BSDF']; out_ = ntg.nodes['Material Output']
  tc_ = ntg.nodes.new('ShaderNodeTexCoord'); mp_ = ntg.nodes.new('ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (1 / tile_, 1 / tile_, 1); Lg_.new(tc_.outputs['Object'], mp_.inputs[0])
  for k_ in ('d', 'arm', 'n'):
    t_ = ntg.nodes.new('ShaderNodeTexImage'); t_.image = bpy.data.images.load(maps_[k_]); Lg_.new(mp_.outputs[0], t_.inputs[0])
    if k_ != 'd': t_.image.colorspace_settings.name = 'Non-Color'
    if k_ == 'd':
      if _tm is None or os.path.exists(maps_['d']) and maps_['d'].endswith('.jpg'): _tm = (_np.array(t_.image.pixels[:], _np.float32).reshape(-1, 4)[::13, :3] ** 2.2).mean(0)
      # hue-preserving grade: mostly a brightness match, 35% of the per-channel colour match
      # target = the photographed ground seen BEHIND the subject (camera view azimuth, 8-40 deg down), median per channel,
      # as albedo (build thread 11 Dec: grading to the all-round mean made a pale grey disc on brown-green litter)
      _w = BP_RGB_SMALL.shape[1]; _phv = (az + math.pi) % (2 * math.pi); _cols = (_np.arange(_w) + 0.5) / _w * 2 * math.pi
      _cm = _np.abs((_cols - _phv + math.pi) % (2 * math.pi) - math.pi) < math.radians(45); _rm = (BP_EL < math.radians(-8)) & (BP_EL > math.radians(-40))
      _Lv = _np.median(BP_RGB_SMALL[_rm][:, _cm].reshape(-1, 3), 0); _alb = _np.clip(math.pi * _Lv / _np.maximum(BP_E, 1e-4), 0.02, 0.6)
      k_rgb = _np.clip(_alb / _np.maximum(_tm, 1e-4), 0.3, 3.0)
      mu_ = ntg.nodes.new('ShaderNodeMix'); mu_.data_type = 'RGBA'; mu_.blend_type = 'MULTIPLY'; mu_.inputs[0].default_value = 1.0
      Lg_.new(t_.outputs[0], mu_.inputs[6]); mu_.inputs[7].default_value = (float(k_rgb[0]), float(k_rgb[1]), float(k_rgb[2]), 1)
      # and its colourfulness: per-pixel saturation of the scan vs the photographed ground behind (paste_gate ground_sat_ratio 1.8)
      _sp = _np.array(t_.image.pixels[:], _np.float32).reshape(-1, 4)[::13, :3]; _ss = float(_np.median((_sp.max(1) - _sp.min(1)) / _np.maximum(_sp.max(1), 1e-3)))
      _bv = BP_RGB_SMALL[_rm][:, _cm].reshape(-1, 3) ** (1 / 2.2); _sb = float(_np.median((_bv.max(1) - _bv.min(1)) / _np.maximum(_bv.max(1), 1e-3)))
      hs_ = ntg.nodes.new('ShaderNodeHueSaturation'); hs_.inputs['Saturation'].default_value = 1.0; GP_MIX = mu_; GP_HS = hs_   # set by the closed loop after metering
      Lg_.new(mu_.outputs[2], hs_.inputs['Color']); Lg_.new(hs_.outputs['Color'], bg_.inputs['Base Color']); print('GROUND_PATCH_SAT', round(_ss, 3), '->', round(_sb, 3))
    elif k_ == 'arm': sp_ = ntg.nodes.new('ShaderNodeSeparateColor'); Lg_.new(t_.outputs[0], sp_.inputs[0]); Lg_.new(sp_.outputs[1], bg_.inputs['Roughness'])
    else: nm2_ = ntg.nodes.new('ShaderNodeNormalMap'); Lg_.new(t_.outputs[0], nm2_.inputs['Color']); Lg_.new(nm2_.outputs[0], bg_.inputs['Normal'])
  bg_.inputs['Specular IOR Level'].default_value = 0.2
  ln_ = ntg.nodes.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'; Lg_.new(tc_.outputs['Object'], ln_.inputs[0])
  mr_ = ntg.nodes.new('ShaderNodeMapRange'); mr_.interpolation_type = 'SMOOTHSTEP'; mr_.inputs['From Min'].default_value = _fp + 0.1 * (Rp - _fp); mr_.inputs['From Max'].default_value = Rp
  mr_.inputs['To Min'].default_value = 1.3; mr_.inputs['To Max'].default_value = 0.0; Lg_.new(ln_.outputs['Value'], mr_.inputs['Value'])
  nz_ = ntg.nodes.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 2.5 / max(0.2, _fp); Lg_.new(tc_.outputs['Object'], nz_.inputs['Vector'])
  ad_ = ntg.nodes.new('ShaderNodeMath'); ad_.operation = 'MULTIPLY_ADD'; Lg_.new(nz_.outputs['Fac'], ad_.inputs[0]); ad_.inputs[1].default_value = 0.8; Lg_.new(mr_.outputs['Result'], ad_.inputs[2])
  cl_ = ntg.nodes.new('ShaderNodeMath'); cl_.operation = 'SUBTRACT'; cl_.use_clamp = True; Lg_.new(ad_.outputs[0], cl_.inputs[0]); cl_.inputs[1].default_value = 0.4   # ragged edge, not a ring
  tr_ = ntg.nodes.new('ShaderNodeBsdfTransparent'); mxs_ = ntg.nodes.new('ShaderNodeMixShader')
  Lg_.new(cl_.outputs[0], mxs_.inputs[0]); Lg_.new(tr_.outputs[0], mxs_.inputs[1]); Lg_.new(bg_.outputs[0], mxs_.inputs[2]); Lg_.new(mxs_.outputs[0], out_.inputs['Surface'])
  gp.data.materials.append(mg)
  print('GROUND_PATCH', GP, 'r', round(Rp, 2), 'tile', round(tile_, 2), 'grade', [round(float(x), 2) for x in k_rgb])
ELEV = float(os.environ.get('CAM_ELEV', '22' if STUDIO else ('20' if os.environ.get('BACKPLATE') else '12'))) + float(os.environ.get('CAM_ELEV_ADD', '0'))   # backplate: the HDRI was shot from ~1.6 m, so a crouched 12 deg view puts its horizon too high and the thing floats (build thread, travois 11 Dec)
if STUDIO and ELEV < 5: ELEV = 22.0   # a below-the-subject field angle (HANG cam_elev -18) looks into the studio floor: empty grey shot, colour NO_OBJECT (highward hw9a)
if 'CAM_ELEV' not in os.environ and os.environ.get('WATERLINE') and not STUDIO: ELEV = 32.0   # boats afloat are photographed from the bank, looking down into the hull (vehicles4: low shots read as renders)
if 'CAM_ELEV' not in os.environ and os.environ.get('HANG') and not STUDIO: ELEV = float(os.environ.get('HANG_ELEV', '-7'))   # hanging cabins are photographed from below, against sky and hills (real aerial-tram photos)
if 'CAM_ELEV' not in os.environ and size < 0.5 and dims.z < 0.4 * max(dims.x, dims.y): ELEV = 55.0   # small flat things (tools, blades) are photographed from above   # field: a person crouches to photograph a thing outdoors
cam.location = c + mathutils.Vector((-math.cos(az), math.sin(az), 0)) * dist * math.cos(math.radians(ELEV)) + mathutils.Vector((0, 0, dist * math.sin(math.radians(ELEV))))
# RR_EYE: a car, a cart or a boat on its trailer is photographed by a person standing beside it, lens at eye height
# (RR_EYE_H, 1.5 m), nearly level. A fixed 20-22 deg down-angle from several metres put the lens 3-4 m up: the
# looking-down 'scale model on a table' view that reads as a render, and above the backplate's own 1.6 m horizon.
# Subjects RR_EYE_MIN (1.2 m) and larger, not buildings (own rule), and not when the caller set the angle or the setup.
EYE_ON = (_rr('RR_EYE') and not BUILDING and size >= float(os.environ.get('RR_EYE_MIN', '1.2')) and 'CAM_ELEV' not in os.environ
          and not os.environ.get('WATERLINE') and not os.environ.get('HANG') and not float(os.environ.get('FIELD_INSIDE', '0') or 0))
EYE_Z = lo.z + float(os.environ.get('RR_EYE_H', '1.5'))
if EYE_ON: cam.location.z = EYE_Z; print('RR_EYE z', round(EYE_Z - lo.z, 2))
if BUILDING:   # a person close in with a wide lens, as the reference photos are (house fills the frame, eave looming)
  cam.data.lens = float(os.environ.get('BUILDING_LENS', '35'))
  if os.environ.get('OPEN_DOORS', '1') == '1':   # doors stand open in daytime photos: the dark doorway is the house's face
    for o in bpy.data.objects:
      tw_ = o.get('tw')
      if isinstance(tw_, str) and '"door"' in tw_:
        try: o.rotation_mode = 'XYZ'; o.rotation_euler.z += math.radians(_j.loads(tw_).get('open_deg', -100))
        except Exception as e: print('DOOR_OPEN_SKIP', repr(e)[:60])
    bpy.context.view_layer.update()
if BUILDING:   # buildings are photographed by a person standing on the ground: eye height, a little to the side
  cam.location = c + mathutils.Vector((-math.cos(az), math.sin(az), 0)) * dist; cam.location.z = lo.z + 1.65
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
# Fill the frame the way the reference photos do (10 Dec: real-scan controls failed the photo bar because the object
# sat small in a big flat backdrop: contrast z -3.7). Project the mesh, aim at its projected centre, pull in until the
# object spans FILL of the frame, and give the frame the object's own aspect (clamped to 3:4 .. 4:3).
from bpy_extras.object_utils import world_to_camera_view as w2c
FILL = float(os.environ.get('FILL', '0.86')); bpy.context.view_layer.update()
if BUILDING and 'FILL' not in os.environ: FILL = 0.62 if not os.environ.get('BACKPLATE') else 0.85   # real photos of houses fill the frame     # buildings are photographed with their setting around them
ms = [o for o in bpy.data.objects if o.type == 'MESH' and o != g and not o.get('tw_aux') and not o.get('tw_ground')]   # helpers (contact decal) never count as the subject
if os.environ.get('FRAME_EXCLUDE'):   # frame only part of the scene (wear thread 13 Dec: a worn shoe shot showed the whole bare
  # body and the photo bar judged the body against footwear photos). Regex on object names, e.g. '^body' for worn garments.
  import re as _re_f
  msf_ = [o for o in ms if not _re_f.search(os.environ['FRAME_EXCLUDE'], o.name)]
  if msf_:
    ms = msf_; pf_ = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
    lof_ = mathutils.Vector([min(p[i] for p in pf_) for i in range(3)]); hif_ = mathutils.Vector([max(p[i] for p in pf_) for i in range(3)])
    dv_ = (cam.location - c).normalized(); c = (lof_ + hif_) / 2; size = max(hif_ - lof_)
    cam.location = c + dv_ * (size / (2 * math.tan(math.radians(39.6) / 2)) / 0.62 + size * 0.3)
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.shift_x = cam.data.shift_y = 0
    print('FRAME_EXCLUDE', os.environ['FRAME_EXCLUDE'], 'framing', [o.name for o in ms], 'size', round(size, 3), flush=True)
P3 = [o.matrix_world @ v.co for o in ms for v in list(o.data.vertices)[::max(1, len(o.data.vertices) // 4000)]]
for it in range(7):
  bpy.context.view_layer.update(); q = [w2c(sc, cam, p_) for p_ in P3]
  u0, u1 = min(x.x for x in q), max(x.x for x in q); v0, v1 = min(x.y for x in q), max(x.y for x in q)
  aspect = sc.render.resolution_x / sc.render.resolution_y
  wpx, hpx = (u1 - u0) * aspect, (v1 - v0)       # extents in units of frame height
  if it == 0:
    a_ = min(4 / 3, max(3 / 4, wpx / max(hpx, 1e-6)))
    sc.render.resolution_x, sc.render.resolution_y = (RES, int(RES / a_)) if a_ >= 1 else (int(RES * a_), RES)
    continue
  # aim at the projected centre, then scale distance so the larger relative extent hits FILL
  k = max((u1 - u0), (v1 - v0)) / FILL
  tgt = c; off = cam.location - tgt; k = max(k, (0.55 if BUILDING else 0.8) * size / max(off.length, 1e-6)); cam.location = tgt + off * k   # never inside the object
  if BUILDING: cam.location.z = lo.z + 1.65
  elif EYE_ON: cam.location.z = EYE_Z
  cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
  # shift the lens so the object's projected centre sits mid-frame
  cam.data.shift_x += (u0 + u1 - 1) * 0.5 * min(1, aspect) ; cam.data.shift_y += (v0 + v1 - 1) * 0.5 * min(1, 1 / aspect)
print('FRAME', sc.render.resolution_x, sc.render.resolution_y, round(u1 - u0, 2), round(v1 - v0, 2))
# FIELD_INSIDE=<m> (nature crops, 13 Dec): a crop is photographed from INSIDE its field, not as a block from outside
# (p62 emmer/flax read as a carpet tile on a lawn: realness -10). The camera stands FIELD_INSIDE m in from the near
# edge at eye height above the stand (FIELD_EYE m over its top, default 0.45), looking down CAM_ELEV into the field.
FI_ = float(os.environ.get('FIELD_INSIDE', '0') or 0)
if FI_ > 0:
  pf_ = [o.matrix_world @ v.co for o in ms for v in list(o.data.vertices)[::max(1, len(o.data.vertices) // 20000)]]
  lo_ = mathutils.Vector([min(p[i] for p in pf_) for i in range(3)]); hi_ = mathutils.Vector([max(p[i] for p in pf_) for i in range(3)])
  zt_ = sorted(p.z for p in pf_)[int(0.97 * (len(pf_) - 1))]   # stand top (97th percentile: no stray awn sets the eye)
  cam.location = mathutils.Vector(((lo_.x + hi_.x) / 2, lo_.y + FI_, zt_ + float(os.environ.get('FIELD_EYE', '0.45'))))
  cam.rotation_euler = (math.radians(90 - ELEV), 0, 0); cam.data.shift_x = cam.data.shift_y = 0; cam.data.lens = float(os.environ.get('FIELD_LENS', '35'))
  # FIELD_AXIS=x (13 Dec, Highward dock): stand FIELD_INSIDE m in from the -x end looking along +x (platforms are
  # photographed down their length); FIELD_EYE_Z=<m> puts the eye at that height (deck + 1.6 m) instead of over the top;
  # FIELD_Y=<m> offsets the eye sideways from the centre line
  if os.environ.get('FIELD_AXIS', 'y') == 'x':   # in the subject's own frame: the shot may have turned it (SIDE_ON / front_az)
    _rt = next((o for o in bpy.data.objects if o.parent is None and o.get('tw') is not None), None); yw_ = _rt.matrix_world.to_euler().z if _rt else 0.0
    R_ = mathutils.Matrix.Rotation(yw_, 3, 'Z'); Ri_ = R_.transposed(); pl_ = [Ri_ @ p for p in pf_]
    lo2_ = mathutils.Vector([min(p[i] for p in pl_) for i in range(3)]); hi2_ = mathutils.Vector([max(p[i] for p in pl_) for i in range(3)])
    cam.location = R_ @ mathutils.Vector((lo2_.x + FI_, (lo2_.y + hi2_.y) / 2 + float(os.environ.get('FIELD_Y', '0')), 0)); cam.location.z = zt_ + float(os.environ.get('FIELD_EYE', '0.45'))
    cam.rotation_euler = (math.radians(90 - ELEV), 0, yw_ + math.radians(-90 + float(os.environ.get('FIELD_YAW', '0')))); lo_, hi_ = lo2_, hi2_
  if os.environ.get('FIELD_EYE_Z'): cam.location.z = float(os.environ['FIELD_EYE_Z']); zt_ = cam.location.z
  sc.render.resolution_x, sc.render.resolution_y = RES, int(RES * 3 / 4)
  c = cam.location + (mathutils.Vector((math.cos(cam.rotation_euler.z + math.pi / 2), math.sin(cam.rotation_euler.z + math.pi / 2), 0)) * max(1.0, (hi_.x - lo_.x) * 0.4) if os.environ.get('FIELD_AXIS', 'y') == 'x' else mathutils.Vector((0, 1, -math.tan(math.radians(ELEV)))).normalized() * ((zt_ - lo_.z) * 0.5 + 0.45) / math.sin(math.radians(max(ELEV, 5))))
  print('FIELD_INSIDE cam', [round(x, 2) for x in cam.location], 'stand top', round(zt_, 2), 'box', [round(x, 2) for x in lo_], [round(x, 2) for x in hi_], flush=True)
# the subject must be in the picture (build thread 11 Dec: an empty forest frame got only 'less typical' from the photo bar)
if FI_ > 0: pass
else:
 bpy.context.view_layer.update(); q = [w2c(sc, cam, p_) for p_ in P3]; inn = sum(1 for x in q if 0 <= x.x <= 1 and 0 <= x.y <= 1 and x.z > 0) / max(1, len(q))
 ar_ = (min(1, max(x.x for x in q)) - max(0, min(x.x for x in q))) * (min(1, max(x.y for x in q)) - max(0, min(x.y for x in q)))
 if inn < 0.6 or ar_ < 0.03:
   print('PROP_SHOT_EMPTY in_frame %.2f area %.3f' % (inn, ar_))
   if os.path.exists(OUT): os.remove(OUT)
   sys.exit(3)
# near clip scales with the subject: at the default 0.1 m a 15 cm rat's camera (~0.3 m away, looking down) clipped
# the ground under the lens, so the backplate showed as a band below a floating ground 'slab' (nature control, 11 Dec)
cam.data.clip_start = min(0.1, 0.02 * max((c - cam.location).length, 0.05))
cam.data.clip_end = max(cam.data.clip_end, 3 * (c - cam.location).length + 4 * size)   # a 1 km floating island was clipped out of its own shot (default 100 m)
cam.data.dof.use_dof = os.environ.get('DOF', '1') == '1'; cam.data.dof.focus_distance = (c - cam.location).length; cam.data.dof.aperture_fstop = min(22.0, 4.0 * max(1.0, 0.8 / max(size, 0.05)))   # small things are shot stopped down (f/8-f/22), or the subject itself blurs
# setting: photos of buildings and big outdoor things show them among trees, not on an empty plane (10 Dec photo bar:
# roundhouses read low-saturation and atypical). FIELD_TREES = folder of our own pipeline trees (scatter *_bl.glb);
# they stand behind the subject, after framing, so they never change the framing.
FT = os.environ.get('FIELD_TREES', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'assets', 'scatter_bl'))
if FT != 'none' and not STUDIO and os.path.isdir(FT) and not os.environ.get('BACKPLATE'):
  import random, glob
  rng = random.Random(7); fs = sorted(f for pat in os.environ.get('FIELD_TREES_GLOB', 'island_tree_*_bl.glb,tree_small_*_bl.glb').split(',') for f in glob.glob(os.path.join(FT, pat)))
  fwd = (c - cam.location); fwd.z = 0; fwd.normalize(); sd_ = mathutils.Vector((-fwd.y, fwd.x, 0))
  for k_ in range(int(os.environ.get('FIELD_TREE_N', '7'))):
    if not fs: break
    b_ = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=rng.choice(fs)); new_ = [o for o in set(bpy.data.objects) - b_]
    for o in new_:                                   # LOD0 only
      if o.type == 'MESH' and '_LOD' in o.name and not o.name.endswith('LOD0'): bpy.data.objects.remove(o)
    roots = [o for o in set(bpy.data.objects) - b_ if o.parent is None]
    pos = c + fwd * (size * rng.uniform(0.8, 2.2) + 3) + sd_ * rng.uniform(-0.75, 0.75) * (size + 4); pos.z = lo.z
    sc_ = rng.uniform(1.6, 2.6) * max(1.0, size / 8)      # grown trees stand well above a house
    for o in roots: o.location = o.location + pos; o.rotation_mode = 'XYZ'; o.rotation_euler.z += rng.uniform(0, 6.28); o.scale = o.scale * sc_
# ground cover: real outdoor photos show things in grass and litter, not on a bare plain (field controls read grey and
# flat). Our own scanned scatter (assets/scatter_bl) as linked duplicates around the subject, never on its footprint.
# under a backplate the litter was only in the HDRI dome, so things looked pasted on, floating (build thread 11 Dec,
# sledge): FIELD_GRASS=moss_01,grass_medium_01 FIELD_CONTACT=60 SINK=0.012 add local cover. OPT-IN: on the pods the
# scatter came out giant (dry_branches metres long, knee-high grass; vehicles11/12) - verify scale before defaulting
FG = os.environ.get('FIELD_GRASS', os.environ.get('FIELD_CONTACT_SET', 'moss_01,grass_bermuda_01,grass_medium_01') if GROUNDED else 'none' if os.environ.get('BACKPLATE') else 'grass_medium_01,grass_bermuda_01,grass_medium_02,celandine_01,dandelion_01')
if FG != 'none' and not STUDIO and FT != 'none' and os.path.isdir(FT):
  import random
  rng2 = random.Random(11); srcs = []
  for nm in FG.split(','):
    f_ = os.path.join(FT, nm + '_bl.glb')
    if not os.path.exists(f_): continue
    b_ = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f_); new_ = list(set(bpy.data.objects) - b_)
    for o in new_:
      if o.type == 'MESH' and '_LOD' in o.name and not o.name.endswith('LOD0'): bpy.data.objects.remove(o)
    mesh_ = [o for o in set(bpy.data.objects) - b_ if o.type == 'MESH']
    for o in mesh_: o.parent = None
    if mesh_: srcs.append(mesh_)
    for o in mesh_: o.location.z = -1000                     # the original stays out of sight
  pad = 0.15; R_ = size * 1.6 + 3 if not os.environ.get('BACKPLATE') else size * 1.1 + 1.2
  fwd2 = (c - cam.location); fwd2.z = 0; fwd2.normalize()
  NG = int(os.environ.get('FIELD_GRASS_N', '0')) or (int(min(9000, max(1200, math.pi * R_ * R_ * 14))) if not os.environ.get('BACKPLATE') else 0 if 'FIELD_GRASS' not in os.environ else int(min(3000, max(150, math.pi * R_ * R_ * 5))))   # backplate: the photo already has its ground; only contact cover by default   # density per m2, not per shot
  # buildings: the wall foot is where uncut grass and weeds stand tallest (real roundhouse photos); FIELD_EDGE clumps
  # in a band just outside the wall, bigger, on top of the open-ground density
  FOOT_R, DOOR_P, DOOR_D = 0.0, None, None
  for o in bpy.data.objects:
    tw_ = o.get('tw')
    if isinstance(tw_, str) and '"diameter_m"' in tw_ and o.parent is None: FOOT_R = _j.loads(tw_)['diameter_m'] / 2 + 0.25
    if o.name.startswith('door') and o.type == 'EMPTY' and isinstance(tw_, str) and '"door"' in tw_: DOOR_P = o.matrix_world.translation.copy()
  if DOOR_P is not None and FOOT_R > 0: DOOR_D = mathutils.Vector((DOOR_P.x - c.x, DOOR_P.y - c.y, 0)).normalized()
  NE = int(os.environ.get('FIELD_EDGE', '0')) if FOOT_R > 0 else 0
  # contact cover: small clumps hugging the footprint of non-round things (runners, rims, bases sit IN the litter)
  CP_ = globals().get('CONTACT_PTS'); CH_ = globals().get('CONTACT_H', dims.z)
  NC = int(os.environ.get('FIELD_CONTACT', str(int(min(70, max(16, 25 * (dims.x + dims.y)))) if GROUNDED and CP_ is not None and FOOT_R == 0 and dims.z >= 0.12 else 0)))   # objects under 12 cm: clumps shrink to dark specks that read as insects (fire stones 11 Dec)   # default on under BACKPLATE: clumps at the touching points (11 Dec: the giant pale cover in vehicles11/12 was the dry_branches pile asset, now never in the default set)
  # FIELD_DRY: share of clumps that are summer-dry (straw-tan), as uncut grass round real houses is in the reference
  # photos. Base colour x Object Info colour, so each linked copy can carry its own tint (white = unchanged).
  DRY = float(os.environ.get('FIELD_DRY', '0'))
  if DRY > 0:
    for m_ in {sl.material for grp in srcs for o in grp for sl in o.material_slots if sl.material and sl.material.use_nodes}:
      nt_ = m_.node_tree
      for bs_ in [x for x in nt_.nodes if x.type == 'BSDF_PRINCIPLED']:
        inp_ = bs_.inputs['Base Color']; oi_ = nt_.nodes.new('ShaderNodeObjectInfo'); mx_ = nt_.nodes.new('ShaderNodeMix')
        mx_.data_type = 'RGBA'; mx_.blend_type = 'MULTIPLY'; mx_.inputs[0].default_value = 1.0   # Mix node: inputs 6/7 and output 2 are the colour sockets
        if inp_.links: nt_.links.new(inp_.links[0].from_socket, mx_.inputs[6])
        else: mx_.inputs[6].default_value = inp_.default_value
        nt_.links.new(oi_.outputs['Color'], mx_.inputs[7]); nt_.links.new(mx_.outputs[2], inp_)
  print('COVER', 'grass', NG, 'edge', NE, 'contact', NC, 'sources', len(srcs))
  for k_ in range(NG + NE + NC):
    if not srcs: break
    r_ = R_ * math.sqrt(rng2.random()); a_ = rng2.uniform(0, 6.283)
    if NG <= k_ < NG + NE: r_ = FOOT_R + abs(rng2.gauss(0, 0.25))
    x_, y_ = c.x + r_ * math.cos(a_), c.y + r_ * math.sin(a_)
    if k_ >= NG + NE and CP_ is not None and len(CP_):   # at a real touching point, pushed a few cm outward from the subject's centre
      # flat bases touch everywhere underneath: go to the outermost touching point in that direction (the visible rim)
      if '_ang' not in globals():
        _ang = _np.arctan2(CP_[:, 1] - c.y, CP_[:, 0] - c.x); _rad = _np.hypot(CP_[:, 0] - c.x, CP_[:, 1] - c.y)
      p_ = CP_[rng2.randrange(len(CP_))]; an_ = math.atan2(float(p_[1]) - c.y, float(p_[0]) - c.x)
      sec_ = _np.abs((_ang - an_ + math.pi) % (2 * math.pi) - math.pi) < 0.12; rmax_ = float(_rad[sec_].max()) if sec_.any() else float(_rad.max())
      d0_ = abs(rng2.gauss(0, 0.02 + 0.03 * min(1.0, size)))
      x_, y_ = c.x + math.cos(an_) * (rmax_ + d0_), c.y + math.sin(an_) * (rmax_ + d0_)
    elif k_ >= NG + NE:   # on the footprint's bounding rectangle edge, a few cm in or out
      e_ = rng2.random() * 2 * ((hi.x - lo.x) + (hi.y - lo.y)); w_, h_ = hi.x - lo.x, hi.y - lo.y; j_ = rng2.gauss(0, 0.04)
      if e_ < w_: x_, y_ = lo.x + e_, lo.y - j_
      elif e_ < w_ + h_: x_, y_ = hi.x + j_, lo.y + e_ - w_
      elif e_ < 2 * w_ + h_: x_, y_ = hi.x - (e_ - w_ - h_), hi.y + j_
      else: x_, y_ = lo.x - j_, hi.y - (e_ - 2 * w_ - h_)
    if FOOT_R > 0:                     # round building: grass grows right up to the wall under the eaves
      if (x_ - c.x) ** 2 + (y_ - c.y) ** 2 < FOOT_R ** 2: continue
      if DOOR_P is not None:             # the trodden path out of the doorway stays bare
        dv_ = mathutils.Vector((x_ - c.x, y_ - c.y, 0)); along_ = dv_.dot(DOOR_D)
        if along_ > 0 and abs(dv_.dot(mathutils.Vector((-DOOR_D.y, DOOR_D.x, 0)))) < 0.95 + 0.15 * (along_ - FOOT_R): continue
    elif k_ < NG + NE and lo.x - pad < x_ < hi.x + pad and lo.y - pad < y_ < hi.y + pad: continue
    q_ = w2c(sc, cam, mathutils.Vector((x_, y_, lo.z)))          # nothing in front of the subject in the photo
    if k_ < NG + NE and (mathutils.Vector((x_, y_, cam.location.z)) - cam.location).length < max(1.0, 0.45 * (c - cam.location).length): continue   # never a clump in the lens (contact clumps sit at the subject, so they are exempt: the 1 m floor dropped all of them for small things)
    if k_ < NG + NE and size < 1.5 and q_.z < (c - cam.location).length and u0 - 0.06 < q_.x < u1 + 0.06 and q_.y < v1: continue   # small things only: grass hides them
    grp = rng2.choice(srcs if rng2.random() < 0.85 else srcs[-2:]); s_ = rng2.uniform(0.7, 1.4) * (rng2.uniform(0.9, 1.3) if NG <= k_ < NG + NE else rng2.uniform(0.25, 0.45) * min(1.0, max(0.15, CH_ / 0.4)) if k_ >= NG + NE else 1.0); rz = rng2.uniform(0, 6.283)
    tint_ = (1, 1, 1, 1)
    if DRY > 0 and rng2.random() < DRY: t_ = rng2.uniform(0, 1); tint_ = (1.35 + 0.3 * t_, 1.05 + 0.2 * t_, 0.42 + 0.2 * t_, 1)   # green -> straw
    for o in grp:
      d_ = o.copy(); sc.collection.objects.link(d_); d_.location = (x_, y_, lo.z + SINK); d_.rotation_euler.z += rz; d_.scale = o.scale * s_
      if DRY > 0: d_.color = tint_
      if os.environ.get('COVER_DEBUG') and k_ % 10 == 0: bpy.context.view_layer.update(); _bb = [d_.matrix_world @ mathutils.Vector(v) for v in d_.bound_box]; print('COVER_OBJ', d_.name, [round(min(p[i] for p in _bb), 3) for i in range(3)], [round(max(p[i] for p in _bb), 3) for i in range(3)], 'subj', [round(x, 2) for x in lo], [round(x, 2) for x in hi])
# GAP (highward thread 11 Dec): things that span a drop (footbridges, skywalks, gantries) were shot standing on a flat
# patch, so a bridge read as a trough on the ground. GAP=f0:f1 (fractions along the subject's own long horizontal axis,
# as it stands after SIDE_ON) cuts the ground away between them: catcher hidden, ground patch and cover dropped, and the
# two edges become real scanned cliffs (Poly Haven GAP_CLIFF, default namaqualand_cliff_02) with their faces to the gap,
# flat ground in the place's own colour behind. Below the span the photographed place itself shows.
# Tried first: displaced boxes with a rock texture: read as orange clay blocks. Cutting the catcher left pale bands.
if os.environ.get('GAP') and not STUDIO:
  import urllib.request as _u3
  f0_, f1_ = [float(x) for x in os.environ['GAP'].split(':')]; subj_ = set(o.name for o in ms)
  Pg_ = _np.array([tuple(o.matrix_world @ v.co) for o in ms for v in list(o.data.vertices)[::max(1, len(o.data.vertices) // 6000)]], _np.float32)
  xyg_ = Pg_[:, :2] - Pg_[:, :2].mean(0); evg_ = _np.linalg.eigh(xyg_.T @ xyg_)[1][:, -1]
  A_ = mathutils.Vector((float(evg_[0]), float(evg_[1]), 0)).normalized(); B_ = mathutils.Vector((-A_.y, A_.x, 0)); o2_ = mathutils.Vector((float(Pg_[:, 0].mean()), float(Pg_[:, 1].mean()), 0))
  ta_ = xyg_ @ evg_; t0_, t1_ = float(ta_.min()), float(ta_.max()); tb_ = xyg_ @ _np.array([B_.x, B_.y]); wb_ = float(tb_.max() - tb_.min()); zg0_ = float(Pg_[:, 2].min())
  g0_, g1_ = t0_ + f0_ * (t1_ - t0_), t0_ + f1_ * (t1_ - t0_)
  g.hide_render = True                                                    # a drop: the shadow falls far below, out of sight
  for o in list(bpy.data.objects):                                       # ground patch, decal, cover in the gap: gone
    if o.type != 'MESH' or o.name in subj_ or o == g: continue
    if o.name.startswith('ground_patch') or o.name.startswith('contact_ao'): bpy.data.objects.remove(o); continue
    if o.get('tw_aux'): continue
    t_ = (o.matrix_world.translation - o2_).dot(A_)
    if g0_ - 2 < t_ < g1_ + 2: bpy.data.objects.remove(o)
  if 'GP_MIX' in globals(): del GP_MIX
  if os.environ.get('GAP_CLIFF', 'namaqualand_cliff_02') != 'none':
    cn_ = os.environ.get('GAP_CLIFF', 'namaqualand_cliff_02'); cd_ = os.path.join(os.environ.get('HDRI_CACHE', '/tmp/hdri'), 'models', cn_)
    fj_ = json.loads(_u3.urlopen(_u3.Request('https://api.polyhaven.com/files/' + cn_, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())['gltf']; fj_ = (fj_.get(os.environ.get('GAP_RES', '4k')) or fj_['2k'])['gltf']   # scans are scaled up 3-5x: 2k read soft next to a crisp subject (paste focus x3)
    for rel_, url_ in [(os.path.basename(fj_['url']), fj_['url'])] + [(k, v['url']) for k, v in fj_['include'].items()]:
      p_ = os.path.join(cd_, rel_); os.makedirs(os.path.dirname(p_), exist_ok=True)
      if not os.path.exists(p_): open(p_, 'wb').write(_u3.urlopen(_u3.Request(url_, headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
    # ground behind each cliff top: the patch scan if one was chosen, graded to the plate's ground albedo
    rk_ = os.environ.get('GAP_GROUND', GP if 'GP' in globals() else 'rocky_terrain_02'); mr_ = bpy.data.materials.new('gap_ground'); mr_.use_nodes = True; nr_ = mr_.node_tree.nodes; lr_ = mr_.node_tree.links; br_ = nr_['Principled BSDF']
    tc_ = nr_.new('ShaderNodeTexCoord'); mpr_ = nr_.new('ShaderNodeMapping'); mpr_.inputs['Scale'].default_value = (1 / 2.5, 1 / 2.5, 1); lr_.new(tc_.outputs['Object'], mpr_.inputs[0])
    for k_, dat_ in (('d', False), ('arm', True), ('n', True)):
      f_ = os.path.join(TEX, '%s_%s.webp' % (rk_, k_))
      if not os.path.exists(f_): continue
      t_ = nr_.new('ShaderNodeTexImage'); t_.image = bpy.data.images.load(f_); lr_.new(mpr_.outputs[0], t_.inputs[0])
      if dat_: t_.image.colorspace_settings.name = 'Non-Color'
      if k_ == 'd':
        m_ = (_np.array(t_.image.pixels[:], _np.float32).reshape(-1, 4)[::17, :3] ** 2.2).mean(0); g3_ = _np.clip(BP_ALBEDO / _np.maximum(m_, 1e-3), 0.5, 2.0) ** 0.5 if 'BP_ALBEDO' in globals() else _np.ones(3)
        mu_ = nr_.new('ShaderNodeMix'); mu_.data_type = 'RGBA'; mu_.blend_type = 'MULTIPLY'; mu_.inputs[0].default_value = 1.0
        lr_.new(t_.outputs[0], mu_.inputs[6]); mu_.inputs[7].default_value = (float(g3_[0]), float(g3_[1]), float(g3_[2]), 1); lr_.new(mu_.outputs[2], br_.inputs['Base Color'])
      elif k_ == 'arm': s2_ = nr_.new('ShaderNodeSeparateColor'); lr_.new(t_.outputs[0], s2_.inputs[0]); lr_.new(s2_.outputs[1], br_.inputs['Roughness'])
      else: nm2_ = nr_.new('ShaderNodeNormalMap'); lr_.new(t_.outputs[0], nm2_.inputs['Color']); lr_.new(nm2_.outputs[0], br_.inputs['Normal'])
    br_.inputs['Specular IOR Level'].default_value = 0.2
    across_ = max(min(24.0, 2.0 * (t1_ - t0_)), 4.0 * wb_); back_ = max(40.0, 1.5 * size)
    for sgn_, edge_ in ((-1, g0_), (1, g1_)):
      b0_ = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(cd_, os.path.basename(fj_['url'])))
      cms_ = [o for o in set(bpy.data.objects) - b0_ if o.type == 'MESH']; bpy.ops.object.select_all(action='DESELECT')
      for o in cms_: o.select_set(True)
      bpy.context.view_layer.objects.active = cms_[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')   # Poly Haven scans hang under a scaled root
      if len(cms_) > 1: bpy.ops.object.join()
      cl_ = bpy.context.view_layer.objects.active; cl_.name = 'gap_cliff'; cl_['tw_aux'] = 1; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
      vs_ = _np.array([tuple(v.co) for v in cl_.data.vertices], _np.float32); xy_ = vs_[:, :2] - vs_[:, :2].mean(0)
      ev_ = _np.linalg.eigh(xy_.T @ xy_)[1][:, -1]; Px_ = mathutils.Vector((-float(ev_[1]), float(ev_[0]), 0))   # across the scan's long axis
      ln_ = float((xy_ @ ev_).max() - (xy_ @ ev_).min()); ht_ = float(vs_[:, 2].max() - vs_[:, 2].min()); sc0_ = max(across_ / max(ln_, 1e-3), float(os.environ.get('GAP_CLIFF_H', str(max(4.0, 0.45 * (t1_ - t0_))))) / max(ht_, 1e-3))   # cliff height scales with the span (a 3 m log under a 14 m cliff read as a stick against a wall)
      sd_ = sum(p_.area * (p_.normal.x * Px_.x + p_.normal.y * Px_.y) for p_ in cl_.data.polygons if abs(p_.normal.z) < 0.5); fn_ = Px_ * (1 if sd_ >= 0 else -1)   # the steep side is its face
      cv_ = cam.location - o2_; cv_.z = 0; cv_.normalize()   # an open scan shell is invisible from behind: turn each face partly to the lens
      want_ = (A_ * (-sgn_) + cv_ * float(os.environ.get('GAP_FACE_LENS', '0'))).normalized(); yaw_ = math.atan2(want_.y, want_.x) - math.atan2(fn_.y, fn_.x)
      cl_.location = (-float(vs_[:, 0].mean()), -float(vs_[:, 1].mean()), 0); bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
      cl_.rotation_mode = 'XYZ'; cl_.rotation_euler = (0, 0, yaw_); cl_.scale = (sc0_, sc0_, sc0_); bpy.context.view_layer.update(); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)   # glTF imports come in QUATERNION mode: euler alone did nothing (this apply had been swallowed by the comment: lint_pipes E1)
      vs_ = _np.array([tuple(v.co) for v in cl_.data.vertices], _np.float32); ta2_ = vs_[:, 0] * A_.x + vs_[:, 1] * A_.y
      up_ = vs_[:, 2] > float(_np.percentile(vs_[:, 2], 75))   # the face edge at the TOP (an undercut foot used to set it, so the landing hung past the rock)
      face_ = float(ta2_[up_].min()) if sgn_ > 0 else float(ta2_[up_].max()); dd_ = float(ta2_.max() - ta2_.min())
      tw_ = ta2_ + (edge_ + sgn_ * 0.3 - face_); tb2_ = vs_[:, 0] * B_.x + vs_[:, 1] * B_.y; ld0_, ld1_ = sorted((edge_, t1_ if sgn_ > 0 else t0_))
      cb_ = 1.0 if (cv_.x * B_.x + cv_.y * B_.y) >= 0 else -1.0; inl_ = (tw_ > ld0_) & (tw_ < ld1_); sh_ = 0.0
      if inl_.sum() > 50:   # the rock must reach out in front of the landing (lens side), or the landing floats over the plate's valley
        fz_ = inl_ & (_np.abs(tb2_) < wb_ / 2); zt_ = float(_np.percentile(vs_[fz_ if fz_.sum() > 50 else inl_, 2], 95)); nt_ = inl_ & (vs_[:, 2] > zt_ - float(os.environ.get('GAP_FRONT_DZ', '0.4')))   # rock at the landing's level, not the cliff foot far below
        ex_ = float((cb_ * tb2_[nt_ if nt_.sum() > 20 else inl_]).max()); sh_ = max(0.0, wb_ / 2 + float(os.environ.get('GAP_FRONT', str(min(3.0, max(0.3, 0.1 * (t1_ - t0_)))))) - ex_) * cb_; tb2_ = tb2_ + sh_
      print('GAP_FRONT', sgn_, 'inl', int(inl_.sum()), 'shift', round(sh_, 2), 'wb', round(wb_, 2)); fp_ = inl_ & (_np.abs(tb2_) < wb_ / 2)   # rock under the landing's footprint carries it
      top_ = float(_np.percentile(vs_[fp_, 2], float(os.environ.get('GAP_SEAT_PCT', '95')))) if fp_.sum() > 50 else float(vs_[:, 2].max())
      top_ += float(os.environ.get('GAP_SEAT', '0.7'))   # footing 0.7 m into the rock (12 Dec: at 0.3 a crevice under the landing read as a black blot)   # the landing is set into the rock, not perched on its highest bump
      cl_.location = o2_ + A_ * (edge_ + sgn_ * 0.3 - face_) + B_ * sh_ + mathutils.Vector((0, 0, zg0_ + SINK - top_))
      if os.environ.get('GAP_BACK_GROUND') == '1':   # flat ground behind each cliff top: off by default since the scans are seated at true scale (12 Dec: it showed as a pale floating sheet)
        bpy.ops.mesh.primitive_plane_add(size=1); gr_ = bpy.context.object; gr_.name = 'gap_ground'; gr_['tw_aux'] = 1; gr_.scale = (back_, across_ * 0.9, 1)
        gr_.rotation_euler.z = math.atan2(A_.y, A_.x); gr_.location = o2_ + A_ * (edge_ + sgn_ * (0.3 + dd_ * 0.55 + back_ / 2)) + mathutils.Vector((0, 0, zg0_ + SINK - 0.2)); gr_.data.materials.append(mr_)
      print('GAP_CLIFF', sgn_, 'scale', round(sc0_, 2), 'depth', round(dd_, 1), 'height', round(ht_ * sc0_, 1), 'at', [round(x, 1) for x in cl_.location])
      # rubble (11 Dec): a landing cast into rock sits among loose stones and chippings, not on a clean line (paste base
      # edge 16% broken). Real scanned stones (GAP_RUBBLE_SET, default namaqualand_stones_01 = same geology as the cliff)
      # dropped onto the rock along the lens-side and gap-side foot of each landing; GAP_RUBBLE=0 turns it off.
      NR_ = int(os.environ.get('GAP_RUBBLE', '14'))
      if NR_ > 0:
        if 'RUB_' not in globals():
          rn_ = os.environ.get('GAP_RUBBLE_SET', 'namaqualand_stones_01'); rd_ = os.path.join(os.environ.get('HDRI_CACHE', '/tmp/hdri'), 'models', rn_)
          rj_ = json.loads(_u3.urlopen(_u3.Request('https://api.polyhaven.com/files/' + rn_, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())['gltf']['2k']['gltf']
          for rel_, url_ in [(os.path.basename(rj_['url']), rj_['url'])] + [(k, v['url']) for k, v in rj_['include'].items()]:
            p_ = os.path.join(rd_, rel_); os.makedirs(os.path.dirname(p_), exist_ok=True)
            if not os.path.exists(p_): open(p_, 'wb').write(_u3.urlopen(_u3.Request(url_, headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
          b0_ = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(rd_, os.path.basename(rj_['url'])))
          new_ = set(bpy.data.objects) - b0_; RUB_ = []
          for o in new_:
            if o.type != 'MESH': continue
            mw_ = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw_
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=True); bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
            o.hide_render = True; o['tw_aux'] = 1; RUB_.append(o)
          for o in new_:
            if o.type != 'MESH': bpy.data.objects.remove(o)
          RUB_ = [o for o in RUB_ if o.data.polygons] or None
        if RUB_:
          import random as _rnd; bpy.context.view_layer.update(); rng_ = _rnd.Random(77 + sgn_); cb2_ = 1.0 if (cv_.x * B_.x + cv_.y * B_.y) >= 0 else -1.0
          la_, lb_ = sorted((edge_, t1_ if sgn_ > 0 else t0_)); dg_ = bpy.context.evaluated_depsgraph_get(); hid_ = [o for o in bpy.data.objects if o.name in subj_ and not o.hide_render]
          for o in hid_: o.hide_set(True)
          for k_ in range(NR_):
            if k_ < NR_ * 0.7: ta3_ = rng_.uniform(la_, lb_); tb3_ = cb2_ * (wb_ / 2 + rng_.uniform(-0.05, 0.35))   # lens-side foot
            else: ta3_ = edge_ - sgn_ * rng_.uniform(-0.05, 0.3); tb3_ = rng_.uniform(-wb_ / 2, wb_ / 2)          # gap-side foot
            xy3_ = o2_ + A_ * ta3_ + B_ * tb3_
            mi_ = cl_.matrix_world.inverted(); o3_ = mi_ @ mathutils.Vector((xy3_.x, xy3_.y, zg0_ + 3.0)); d3v_ = (mi_.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()
            hit_, loc_, nor_, _i = cl_.ray_cast(o3_, d3v_)   # the cliff only (the bounce plane and the gap ground sit in the way)
            if not hit_: continue
            loc_ = cl_.matrix_world @ loc_
            if loc_.z < zg0_ - 2.5: continue
            src_ = rng_.choice(RUB_); st_ = src_.copy(); st_.hide_render = False; bpy.context.collection.objects.link(st_)
            d3_ = max(src_.dimensions); sz_ = rng_.uniform(0.25, 0.7) * (1.0 if k_ % 4 else 1.5) * min(1.0, (t1_ - t0_) / 25.0); st_.scale = (sz_ / max(d3_, 1e-3),) * 3
            st_.rotation_euler = (rng_.uniform(-0.3, 0.3), rng_.uniform(-0.3, 0.3), rng_.uniform(0, 6.28)); st_.location = loc_ + mathutils.Vector((0, 0, sz_ * 0.15))
          for o in hid_: o.hide_set(False)
  print('GAP', round(g0_, 2), round(g1_, 2), 'axis', [round(A_.x, 2), round(A_.y, 2)])
# HANG (highward 11 Dec): things that hang from a rope (aerial-tram cabins, gondolas, chair carriers) were shot standing on
# a ground patch, which no real photo of them shows. HANG=1: the ground, its patch, contact shadow and cover go; a
# galvanised track rope (HANG_ROPE_R, default 26 mm) runs through the top of the grip along the subject's long axis at
# HANG_SLOPE degrees and out of frame both ways; the camera looks up from below (HANG_ELEV) so the backplate's sky and
# hills sit behind it.
if os.environ.get('HANG') and not STUDIO:
  subj_ = set(o.name for o in ms); g.hide_render = True
  for o in list(bpy.data.objects):
    if o.type != 'MESH' or o.name in subj_ or o == g: continue
    if o.get('tw_aux') and not (o.name.startswith('ground_patch') or o.name.startswith('contact_ao')): continue
    bpy.data.objects.remove(o)
  if 'GP_MIX' in globals(): del GP_MIX
  Ph_ = _np.array([tuple(o.matrix_world @ v.co) for o in ms for v in list(o.data.vertices)[::max(1, len(o.data.vertices) // 8000)]], _np.float32)
  xyh_ = Ph_[:, :2] - Ph_[:, :2].mean(0); evh_ = _np.linalg.eigh(xyh_.T @ xyh_)[1][:, -1]; Ah_ = mathutils.Vector((float(evh_[0]), float(evh_[1]), 0)).normalized()
  zt_ = float(Ph_[:, 2].max()); tp_ = Ph_[Ph_[:, 2] > zt_ - 0.06]; ctr_ = mathutils.Vector((float(tp_[:, 0].mean()), float(tp_[:, 1].mean()), zt_))
  rr_ = float(os.environ.get('HANG_ROPE_R', '0.026')); sl_ = math.radians(float(os.environ.get('HANG_SLOPE', '7')))   # HANG_ROPE_R=0: nothing to hang from (floating islands, highward): sky all round, no rope
  if rr_ > 0:
    dirn_ = (Ah_ * math.cos(sl_) + mathutils.Vector((0, 0, math.sin(sl_)))).normalized(); Lr_ = 400.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rr_, depth=Lr_, location=ctr_ + mathutils.Vector((0, 0, -float(os.environ['HANG_DROP']) if os.environ.get('HANG_DROP') else rr_ * 0.6)))   # HANG_DROP: rope centre this far below the top (sheaves riding on the rope)
    rp_ = bpy.context.object; rp_.name = 'hang_rope'; rp_['tw_aux'] = 1
    rp_.rotation_mode = 'QUATERNION'; rp_.rotation_quaternion = mathutils.Vector((0, 0, 1)).rotation_difference(dirn_)
    bpy.ops.object.shade_smooth()
    mr_ = bpy.data.materials.new('hang_rope'); mr_.use_nodes = True; nr_ = mr_.node_tree.nodes; lr_ = mr_.node_tree.links; br_ = nr_['Principled BSDF']
    br_.inputs['Base Color'].default_value = (0.32, 0.33, 0.34, 1); br_.inputs['Metallic'].default_value = 1.0; br_.inputs['Roughness'].default_value = 0.42
    tc_ = nr_.new('ShaderNodeTexCoord'); wv_ = nr_.new('ShaderNodeTexWave'); wv_.wave_type = 'BANDS'; wv_.bands_direction = 'DIAGONAL'; wv_.inputs['Scale'].default_value = 1.0 / max(rr_ * 3.0, 1e-3)   # lay of the strands
    lr_.new(tc_.outputs['Object'], wv_.inputs['Vector']); bm_ = nr_.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.6; lr_.new(wv_.outputs['Fac'], bm_.inputs['Height']); lr_.new(bm_.outputs['Normal'], br_.inputs['Normal'])
    gr_ = nr_.new('ShaderNodeTexNoise'); gr_.inputs['Scale'].default_value = 3.0; mx_ = nr_.new('ShaderNodeMix'); mx_.data_type = 'RGBA'; mx_.inputs[6].default_value = (0.32, 0.33, 0.34, 1); mx_.inputs[7].default_value = (0.16, 0.15, 0.13, 1)   # grease and grime
    lr_.new(tc_.outputs['Object'], gr_.inputs['Vector']); lr_.new(gr_.outputs['Fac'], mx_.inputs[0]); lr_.new(mx_.outputs[2], br_.inputs['Base Color'])
    rp_.data.materials.append(mr_)
  print('HANG rope at', [round(x, 2) for x in ctr_], 'axis', [round(Ah_.x, 2), round(Ah_.y, 2)], 'elev', ELEV)
# Camera metering (10 Dec: field controls - real scans through this shot - read dark and flat vs real outdoor photos,
# luma z -1.4..-2.9, contrast z -1.8..-3.3, because a fixed exposure from measured irradiance is not how a photo is
# taken). A camera meters the frame: exposure is set so the frame's mean output luma reaches METER (0.44, the median
# of real outdoor reference photos), checked on a small preview render. Field look stays AgX Medium High Contrast (High
# overshot contrast by z +1.6 once front-lit, props12). Only the controls tell whether this is right: they must pass first.
# RR_STUDIO_ENV: the studio sky was one flat 0.8 grey, so glossy things (paint, glass, metal, glaze) mirrored nothing and
# read as clay; real studio photos show a big overhead softbox and a long low fill strip as clean shapes in every gloss,
# walls falling off toward the horizon, and the floor sweeping up into the wall with no horizon line (a cove). Scaled so
# a horizontal surface gets the same irradiance as the old flat grey and a side facing the lens about the same share
# (logged as side/top; flat grey 0.5), so the studio exposure, top/side and colour numbers hold.
if STUDIO and _rr('RR_STUDIO_ENV'):
  import numpy as _np
  hv_ = cam.location - c; hv_.z = 0; hv_ = hv_.normalized() if hv_.length > 1e-6 else mathutils.Vector((1, 0, 0))
  SB_, ST_ = float(os.environ.get('RR_SOFTBOX', '2.0')), float(os.environ.get('RR_STRIP', '8.0'))
  def _ss(a, b, x): t = _np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
  def _L(x, y, z): return 0.45 + 0.35 * _ss(-0.02, 0.9, z) + SB_ * _ss(0.75, 0.79, z) + ST_ * _ss(0.3, 0.35, x * hv_.x + y * hv_.y) * _ss(0.18, 0.2, z) * (1 - _ss(0.3, 0.32, z))
  _th, _ph = _np.meshgrid((_np.arange(540) + 0.5) / 540 * math.pi / 2, (_np.arange(1080) + 0.5) / 1080 * 2 * math.pi, indexing='ij')
  _x, _y, _z = _np.sin(_th) * _np.cos(_ph), _np.sin(_th) * _np.sin(_ph), _np.cos(_th)
  _dw = _np.sin(_th) * (math.pi / 2 / 540) * (2 * math.pi / 1080); _Lg = _L(_x, _y, _z); _E = float((_Lg * _z * _dw).sum()); _k = math.pi * 0.8 / _E
  _Ev = float((_Lg * _np.clip(_x * hv_.x + _y * hv_.y, 0, None) * _dw).sum())   # a vertical face turned to the lens
  wn_ = sc.world.node_tree; N_ = wn_.nodes; Lw_ = wn_.links; bgn_ = N_['Background']
  for l_ in list(bgn_.inputs[0].links): Lw_.remove(l_)
  tc_ = N_.new('ShaderNodeTexCoord'); nv_ = N_.new('ShaderNodeVectorMath'); nv_.operation = 'NORMALIZE'; Lw_.new(tc_.outputs['Generated'], nv_.inputs[0])
  sp_ = N_.new('ShaderNodeSeparateXYZ'); Lw_.new(nv_.outputs[0], sp_.inputs[0])
  def _mr(sock, a, b):
    m_ = N_.new('ShaderNodeMapRange'); m_.interpolation_type = 'SMOOTHSTEP'; m_.inputs['From Min'].default_value = a; m_.inputs['From Max'].default_value = b; Lw_.new(sock, m_.inputs['Value']); return m_.outputs['Result']
  def _op(op, a, b):
    m_ = N_.new('ShaderNodeMath'); m_.operation = op
    for i_, v_ in enumerate((a, b)):
      if isinstance(v_, float): m_.inputs[i_].default_value = v_
      else: Lw_.new(v_, m_.inputs[i_])
    return m_.outputs[0]
  dh_ = N_.new('ShaderNodeVectorMath'); dh_.operation = 'DOT_PRODUCT'; dh_.inputs[1].default_value = (hv_.x, hv_.y, 0); Lw_.new(nv_.outputs[0], dh_.inputs[0])
  base_ = _op('MULTIPLY_ADD', _mr(sp_.outputs['Z'], -0.02, 0.9), 0.35); base_.node.inputs[2].default_value = 0.45
  box_ = _op('MULTIPLY', _mr(sp_.outputs['Z'], 0.75, 0.79), SB_)
  band_ = _op('MULTIPLY', _mr(sp_.outputs['Z'], 0.18, 0.2), _op('SUBTRACT', 1.0, _mr(sp_.outputs['Z'], 0.3, 0.32)))
  strip_ = _op('MULTIPLY', _op('MULTIPLY', _mr(dh_.outputs['Value'], 0.3, 0.35), band_), ST_)
  tot_ = _op('MULTIPLY', _op('ADD', _op('ADD', base_, box_), strip_), _k)
  cg_ = N_.new('ShaderNodeCombineColor'); [Lw_.new(tot_, cg_.inputs[i_]) for i_ in range(3)]; Lw_.new(cg_.outputs[0], bgn_.inputs[0])
  # the cove: the floor curves up into a wall behind the subject (radius R), so a low camera sees no floor edge
  R_ = max(1.0, 1.2 * size); D_ = 0.75 * size + 0.5; W_ = 30 * size; H_ = 12 * size; z0_ = g.location.z
  vs_, fs_ = [], []; prof_ = [(D_ + R_ * math.sin(t_ * math.pi / 32), R_ * (1 - math.cos(t_ * math.pi / 32))) for t_ in range(17)] + [(D_ + R_, H_)]
  sd_ = mathutils.Vector((-hv_.y, hv_.x, 0))
  for u_, zz_ in prof_:
    for e_ in (-1, 1): p_ = c - hv_ * u_ + sd_ * (e_ * W_ / 2); vs_.append((p_.x, p_.y, z0_ + zz_ + 0.0005))
  for i_ in range(len(prof_) - 1): fs_.append((2 * i_, 2 * i_ + 1, 2 * i_ + 3, 2 * i_ + 2))
  cm_ = bpy.data.meshes.new('studio_cove'); cm_.from_pydata(vs_, [], fs_); cm_.update(); [setattr(pl_, 'use_smooth', True) for pl_ in cm_.polygons]
  cv_ = bpy.data.objects.new('studio_cove', cm_); sc.collection.objects.link(cv_); cv_['tw_aux'] = 1; cm_.materials.append(g.data.materials[0])
  cv_.visible_shadow = False; cv_.visible_diffuse = False   # seen by the lens and in gloss only: the studio key is a rim light from behind, and a solid wall there put the subject in shade
  print('RR_STUDIO_ENV k', round(_k, 3), 'side/top', round(_Ev / _E, 3), '(flat grey 0.5)', 'softbox', SB_, 'strip', ST_, 'cove r', round(R_, 2))
METER = float(os.environ.get('METER', '0' if STUDIO else '0.44'))
if METER > 0:
  if not STUDIO and VIEW == 'AgX': sc.view_settings.look = os.environ.get('FIELD_LOOK', 'AgX - Medium High Contrast').replace('_', ' ')
  import numpy as _np
  rx, ry, smp = sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples
  sc.render.resolution_percentage = 25; sc.cycles.samples = 16; tmp_ = OUT + '.meter.png'
  for _ in range(3):
    sc.render.filepath = tmp_; bpy.ops.render.render(write_still=True)
    im_ = bpy.data.images.load(tmp_); px_ = _np.array(im_.pixels[:], _np.float32).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im_)
    lum = float((px_ @ _np.array([0.2126, 0.7152, 0.0722])).mean())
    step = max(-2.0, min(2.0, 1.6 * math.log2(METER / max(lum, 1e-3))))
    if abs(step) < 0.08: break
    sc.view_settings.exposure += step
  print('METER', round(lum, 3), 'exposure', round(sc.view_settings.exposure, 2))
  sc.render.resolution_percentage = 100; sc.cycles.samples = smp
  try: os.remove(tmp_)
  except OSError: pass
if 'GP_MIX' in globals() and os.environ.get('GROUND_PATCH_LOOP', '1') == '1':
  # closed loop (build thread 11 Dec: the patch read as a pale/dark disc): small preview renders, the patch's inner ground
  # vs the photographed ground in a ring just outside it, both as seen through this camera; per-channel gain on the
  # patch colour and a saturation match until they agree. Sample points are ground positions projected to the frame.
  import numpy as _np
  rx, ry, smp = sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples
  sc.render.resolution_percentage = 25; sc.cycles.samples = 16; tmp_ = OUT + '.gp.png'; rr_ = random.Random(3) if 'random' in globals() else None
  import random as _rnd; rr_ = _rnd.Random(3); zg_ = gp.location.z
  def _samples(r0, r1, n):
    out = []
    for _ in range(n):
      a_ = rr_.uniform(0, 2 * math.pi); r_ = math.sqrt(rr_.uniform(r0 * r0, r1 * r1)); q = w2c(sc, cam, mathutils.Vector((c.x + r_ * math.cos(a_), c.y + r_ * math.sin(a_), zg_)))
      if not (0.02 < q.x < 0.98 and 0.02 < q.y < 0.98 and q.z > 0): continue
      p3_ = mathutils.Vector((c.x + r_ * math.cos(a_), c.y + r_ * math.sin(a_), zg_ + 0.003)); dv_ = p3_ - cam.location
      hit_ = sc.ray_cast(bpy.context.view_layer.depsgraph, cam.location, dv_.normalized(), distance=dv_.length - 0.01)
      if hit_[0] and not hit_[4].get('tw_aux'): continue      # the subject (or cover) hides this bit of ground
      out.append((q.x, q.y))
    return out
  _in = _samples(_fp * 1.05, _fp + 0.5 * (Rp - _fp), 900); _out = _samples(Rp * 1.15, Rp * 1.8, 900)
  for it_ in range(4):
    sc.render.filepath = tmp_; bpy.ops.render.render(write_still=True)
    im_ = bpy.data.images.load(tmp_); W2, H2 = im_.size; px_ = _np.array(im_.pixels[:], _np.float32).reshape(H2, W2, 4)[..., :3]; bpy.data.images.remove(im_)
    sub_ = None
    if 'UPM' in globals(): pass
    def _rd(pts): return _np.array([px_[min(H2 - 1, int(y * H2)), min(W2 - 1, int(x * W2))] for x, y in pts]) if pts else _np.zeros((0, 3))
    A_, B_ = _rd(_in), _rd(_out)
    if len(A_) < 40 or len(B_) < 40: print('GROUND_PATCH_LOOP skip', len(A_), len(B_)); break
    ma_, mb_ = _np.median(A_, 0), _np.median(B_, 0)
    sa_ = float(_np.median((A_.max(1) - A_.min(1)) / _np.maximum(A_.max(1), 1e-3))); sb_ = float(_np.median((B_.max(1) - B_.min(1)) / _np.maximum(B_.max(1), 1e-3)))
    g_ = _np.clip((mb_ / _np.maximum(ma_, 1e-3)) ** 1.3, 0.5, 2.0)   # display -> roughly linear, damped
    col_ = _np.array(GP_MIX.inputs[7].default_value[:3]) * g_; GP_MIX.inputs[7].default_value = (float(col_[0]), float(col_[1]), float(col_[2]), 1)
    print('GROUND_PATCH_LOOP', it_, 'patch', [round(float(x), 3) for x in ma_], 'photo', [round(float(x), 3) for x in mb_], 'sat', round(sa_, 3), round(sb_, 3))
    if float(_np.abs(ma_ / _np.maximum(mb_, 1e-3) - 1).max()) < 0.05: break
  sc.render.resolution_percentage = 100; sc.cycles.samples = smp
  try: os.remove(tmp_)
  except OSError: pass
# 15 Dec (works thread): a camera env carried over from another item (FIELD_INSIDE) framed an empty forest and photo_ref
# still scored it (realness -1.3). Write how much of the subject the final camera sees: precheck marks a frame that
# shows under FRAME_MIN_IN (0.3) of the subject's points, or a subject under FRAME_MIN_COVER (0.01) of the frame, INVALID.
try:
  bpy.context.view_layer.update(); _q = [w2c(sc, cam, p_) for p_ in P3]
  _in = [x for x in _q if x.z > 0 and 0 <= x.x <= 1 and 0 <= x.y <= 1]
  _cov = ((max(x.x for x in _in) - min(x.x for x in _in)) * (max(x.y for x in _in) - min(x.y for x in _in))) if len(_in) > 2 else 0.0
  json.dump({'in_frame': round(len(_in) / max(1, len(_q)), 4), 'frame_cover': round(_cov, 4), 'points': len(_q)}, open(OUT + '.frame.json', 'w'))
  print('FRAME_CHECK in_frame %.3f cover %.3f' % (len(_in) / max(1, len(_q)), _cov))
except Exception as e: print('FRAME_CHECK_SKIP', repr(e)[:80])
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
if float(os.environ.get('CAMERA_POST', '1')) > 0:     # what a real camera adds (qa/camera_post.py); studio too since studiolab1 (11 Dec): +0.2..0.5 realness on every real-scan control
  import numpy as _np, camera_post
  im_ = bpy.data.images.load(OUT); w_, h_ = im_.size; a_ = _np.array(im_.pixels[:], _np.float32).reshape(h_, w_, 4)
  a_[..., :3] = camera_post.apply(a_[::-1, :, :3], float(os.environ.get('CAMERA_POST', '1')))[::-1]
  im_.pixels[:] = a_.ravel(); im_.filepath_raw = OUT; im_.file_format = 'PNG'; im_.save()
if os.environ.get('UPMASK') == '1':   # build thread, 11 Dec (owner: sledge deck top "still white"): which pixels are the
  # subject's up-facing surfaces (normal z > 0.6, red) vs its other surfaces (green); background black. Same camera, flat
  # emission, Standard view, so invent/colour_gate.py can score sunlit tops separately from sides.
  def _alive(o):
    try: return o.name is not None
    except ReferenceError: return False   # LOD1/LOD2 nodes removed after import (pod run vehicles20)
  subj = [o for o in obs if _alive(o) and o.type == 'MESH']
  for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    if o not in subj: o.hide_render = True
  mm = bpy.data.materials.new('tw_upmask'); mm.use_nodes = True; nt = mm.node_tree; nt.nodes.clear()
  geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['True Normal'], sep.inputs[0])
  gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.6; nt.links.new(sep.outputs['Z'], gt.inputs[0])
  inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(gt.outputs[0], inv.inputs[1])
  cc = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(gt.outputs[0], cc.inputs[0]); nt.links.new(inv.outputs[0], cc.inputs[1])
  em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(cc.outputs[0], em.inputs[0]); out_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out_.inputs[0])
  # self-lit materials (screens, lamps, dials) are neither tops nor sides: their colour is the picture they show, not
  # skylight on a surface (devices 19 Dec: laptop photo-viewer screen raised side saturation, top ratio 0.37 -> 0.23)
  mb = bpy.data.materials.new('tw_upmask_lit'); mb.use_nodes = True; mb.node_tree.nodes.clear()
  eb = mb.node_tree.nodes.new('ShaderNodeEmission'); eb.inputs[0].default_value = (0, 0, 0, 1); ob_ = mb.node_tree.nodes.new('ShaderNodeOutputMaterial'); mb.node_tree.links.new(eb.outputs[0], ob_.inputs[0])
  def _lit(m_):
    if m_ is None or not m_.use_nodes: return False
    for nd in m_.node_tree.nodes:
      if nd.type == 'EMISSION' and nd.inputs[1].default_value > 0 and (nd.inputs[0].is_linked or max(nd.inputs[0].default_value[:3]) > 0.01): return True
      if nd.type == 'BSDF_PRINCIPLED':
        es = nd.inputs.get('Emission Strength'); ec = nd.inputs.get('Emission Color') or nd.inputs.get('Emission')
        if es is not None and ec is not None and es.default_value > 0 and (ec.is_linked or max(ec.default_value[:3]) > 0.01): return True
    return False
  orig_ = {(o.name, k): o.material_slots[k].material for o in subj for k in range(len(o.material_slots))}
  _orig = {kk: (vv.name if vv else '') for kk, vv in orig_.items()}   # (object, slot) -> material name, for UPMASK_SKIP below
  for o in subj:
    if True:
      for k in range(len(o.material_slots)): o.material_slots[k].material = mb if (os.environ.get('UPMASK_LIT', '1') != '0' and _lit(o.material_slots[k].material)) else mm
      if not o.material_slots: o.data.materials.append(mm)
  w0 = bpy.data.worlds.new('tw_black'); w0.use_nodes = True; w0.node_tree.nodes['Background'].inputs[1].default_value = 0; sc.world = w0
  for o in bpy.data.objects:
    if o.type == 'LIGHT': o.hide_render = True
  sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.cycles.samples = 4
  try: sc.render.film_transparent = False
  except Exception: pass
  sc.render.filepath = OUT + '.up.png'; bpy.ops.render.render(write_still=True); print('UPMASK', OUT + '.up.png')
  if os.environ.get('UPMASK_SKIP'):   # minds, 13 Dec: a second mask without the materials named by this regex (black, so
    # neither top nor side): colour_gate top_check on a mixed object (bird loft: grey granite footing under a brown
    # wooden loft) read the footing's honestly grey top as 'tops lose colour'. The caller passes the stuffs that have no
    # colour to lose (achromatic stone, iron); OUT.upc.png then judges the coloured stuffs' tops against their sides.
    import re as _re
    _rx = _re.compile(os.environ['UPMASK_SKIP']); mk = bpy.data.materials.new('tw_upmask_skip'); mk.use_nodes = True
    mk.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
    try: mk.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
    except Exception: pass
    _n = 0
    for o in subj:
      for k in range(len(o.material_slots)):
        if _rx.search(_orig.get((o.name, k), '')): o.material_slots[k].material = mk; _n += 1
    sc.render.filepath = OUT + '.upc.png'; bpy.ops.render.render(write_still=True); print('UPMASK_SKIP', _n, 'slots', OUT + '.upc.png')
  if os.environ.get('UPMASK_MAT', '1') != '0':   # devices 19 Dec: one flat colour per source material (lit ones black), so
    # colour_gate can compare tops with sides OF THE SAME FINISH (a silver deck over a black glass bezel is design, not sky)
    import colorsys; cache_ = {}
    def _mid(m_):
      if m_ is None or _lit(m_): return mb
      if m_.name not in cache_:
        k_ = len(cache_); h_ = (k_ * 0.618034) % 1.0; r_, g_, b_ = colorsys.hsv_to_rgb(h_, 1.0 if k_ % 2 == 0 else 0.6, 1.0 if (k_ // 2) % 2 == 0 else 0.55)
        mi = bpy.data.materials.new('tw_matid_%d' % k_); mi.use_nodes = True; mi.node_tree.nodes.clear()
        e_ = mi.node_tree.nodes.new('ShaderNodeEmission'); e_.inputs[0].default_value = (r_, g_, b_, 1); o_ = mi.node_tree.nodes.new('ShaderNodeOutputMaterial'); mi.node_tree.links.new(e_.outputs[0], o_.inputs[0])
        cache_[m_.name] = mi
      return cache_[m_.name]
    for o in subj:
      for k in range(len(o.material_slots)): o.material_slots[k].material = _mid(orig_[(o.name, k)])
    try: sc.render.filter_size = 0.01
    except Exception: pass
    sc.render.filepath = OUT + '.mat.png'; bpy.ops.render.render(write_still=True); print('UPMASK_MAT', OUT + '.mat.png', len(cache_))
  if os.environ.get('UPMASK_ALB', '1') != '0':   # highward 19 Dec: base colour (albedo) as flat emission, so colour_gate can
    # tell a finish that IS white/silver (a real cabin's white roof over a red skirt, all baked into ONE material, so the
    # .mat.png split sees one finish) from a coloured finish that sunlight washes out. Lit materials black.
    acache_ = {}
    def _alb(m_):
      if m_ is None or _lit(m_) or not m_.use_nodes: return mb
      if m_.name not in acache_:
        ma = m_.copy(); nt = ma.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        e_ = nt.nodes.new('ShaderNodeEmission'); o_ = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new('ShaderNodeOutputMaterial')
        if bs is not None and bs.inputs['Base Color'].is_linked: nt.links.new(bs.inputs['Base Color'].links[0].from_socket, e_.inputs[0])
        elif bs is not None: e_.inputs[0].default_value = bs.inputs['Base Color'].default_value
        nt.links.new(e_.outputs[0], o_.inputs['Surface']); acache_[m_.name] = ma
      return acache_[m_.name]
    for o in subj:
      for k in range(len(o.material_slots)): o.material_slots[k].material = _alb(orig_[(o.name, k)])
    sc.render.filepath = OUT + '.alb.png'; bpy.ops.render.render(write_still=True); print('UPMASK_ALB', OUT + '.alb.png', len(acache_))
print('PROP_SHOT_DONE')
