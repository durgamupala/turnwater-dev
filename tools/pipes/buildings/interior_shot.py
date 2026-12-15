# Interior photo of a building's room, the way estate agents and interior photographers shoot: standing in a doorway or
# corner at ~1.5 m, wide lens (18-24 mm full-frame), daylight through the room's own windows from a real sky (Poly Haven
# CC0 HDRI), interior exposed for the room (windows may blow out, as in real photos), AgX. The building's own geometry
# makes the light: walls, ceilings, glass and the open doors bounce and occlude physically.
#   blender -b -P interior_shot.py -- BUILDING.glb OUT_PREFIX [RES]       -> OUT_PREFIX_<room>.png per chosen room
# env: ROOMS=n (most-glazed habitable rooms first, default 2), HDRI (Poly Haven id), SUN_ELEV, SAMPLES, METER (target
#      mean luma of the room pixels, default 0.40), LENS (mm, default 20), FURNISH=dir (household glbs placed by slots)
import bpy, sys, os, math, json, urllib.request
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUTP = A[0], A[1]; RES = int(A[2]) if len(A) > 2 else 960
UA = {'User-Agent': 'tidewright-pipeline'}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import cycles_gpu; cycles_gpu.use_gpu(sc)
sc.cycles.samples = int(os.environ.get('SAMPLES', '256')); sc.cycles.use_denoising = os.environ.get('DENOISE', '1') == '1'
sc.cycles.max_bounces = 10; sc.cycles.diffuse_bounces = 6; sc.cycles.transmission_bounces = 8; sc.cycles.transparent_max_bounces = 8
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 2 / 3)
HDRI = os.environ.get('HDRI', 'kloofendal_48d_partly_cloudy_puresky'); cache = os.environ.get('HDRI_CACHE', '/tmp/hdri'); os.makedirs(cache, exist_ok=True)
hp = os.path.join(cache, HDRI + '_2k.hdr')
if not os.path.exists(hp):
  f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + HDRI, headers=UA), timeout=60).read())
  open(hp, 'wb').write(urllib.request.urlopen(urllib.request.Request(f['hdri']['2k']['hdr']['url'], headers=UA), timeout=300).read())
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hp); nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color'])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = float(os.environ.get('SUN', '3.0')); sun.data.angle = math.radians(0.53)
# b3 room shell light (15 Dec, each its own flag, default on; =0 gives the old light):
#  LIGHT_SPLIT  sunlight is warm and skylight is cool: the sun gets a ~4500 K tint and the sky dome a faint blue lift,
#               so sunlit patches read warm against cool-shadowed walls the way a real room does (the old sun was pure
#               white on a near-neutral sky: one flat colour everywhere, then AWB made it grey)
#  BOUNCE       more diffuse bounces (6 -> 10) and no light clamping: floor and wall bounce carries light deep into
#               a room lit by one small window instead of a black fall-off
#  PORTALS      a light portal on every window of the shot room: Cycles samples the sky through the openings, so the
#               soft fall-off from each window is clean at low samples (it was noise the denoiser smeared into blotches)
#  PHOTO_EXPOSE meter like a photographer: the brighter walls (75th percentile of the room) near 0.78, never the mean
#               of a dark floor; windows and sun patches may clip, as in real interiors
LIGHT_SPLIT = os.environ.get('LIGHT_SPLIT', '1') == '1'; BOUNCE = os.environ.get('BOUNCE', '1') == '1'; PORTALS = os.environ.get('PORTALS', '1') == '1'; PHOTO_EXPOSE = os.environ.get('PHOTO_EXPOSE', '1') == '1'
if LIGHT_SPLIT:
  sun.data.color = tuple(float(v) for v in os.environ.get('SUN_RGB', '1.0,0.88,0.74').split(','))
  sky_tint = nt.nodes.new('ShaderNodeMixRGB'); sky_tint.blend_type = 'MULTIPLY'; sky_tint.inputs['Fac'].default_value = 1.0
  sky_tint.inputs['Color2'].default_value = (*[float(v) for v in os.environ.get('SKY_RGB', '0.94,0.98,1.06').split(',')], 1.0)
  nt.links.new(env.outputs['Color'], sky_tint.inputs['Color1']); nt.links.new(sky_tint.outputs['Color'], nt.nodes['Background'].inputs['Color'])
if BOUNCE:
  sc.cycles.diffuse_bounces = 10; sc.cycles.max_bounces = 14; sc.cycles.sample_clamp_indirect = 0.0
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else None
for o in list(sc.objects):
  t = tw(o)
  if t and t.get('use') == 'door':
    o.rotation_mode = 'XYZ'; o.rotation_euler.z += math.radians(t.get('open_deg', 90))
# outside ground (seen through windows) and a far tree line feel come from the HDRI horizon; add a grass plane
gp = bpy.data.meshes.new('ground'); gp.from_pydata([(-300, -300, -0.3), (300, -300, -0.3), (300, 300, -0.3), (-300, 300, -0.3)], [], [(0, 1, 2, 3)])
go = bpy.data.objects.new('ground', gp); sc.collection.objects.link(go); gm = bpy.data.materials.new('ground_grass'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.12, 0.05, 1); gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95; gp.materials.append(gm)
bpy.context.view_layer.update()
PRI = os.environ.get('ROOM_TYPES', 'living,kitchen,main,temple_hall,shop,office,workshop,bed,study,shrine,forge_room,granary,store,press_room,ward,waiting_hall,works_floor,keep_hall,control_room,departure_lounge,check_in_hall').split(',')   # rooms people photograph first
rooms = [tw(o) for o in sc.objects if tw(o) and tw(o).get('use') == 'room' and (tw(o).get('habitable') or tw(o).get('type') in PRI)]   # a shrine or granary is photographed too
seen = set(); rooms.sort(key=lambda r: (PRI.index(r['type']) if r['type'] in PRI else 99, -r.get('glazing_m2', 0) / max(1, r['area_m2'])))
rooms = [r for r in rooms if not (r['type'] in seen or seen.add(r['type']))] + [r for r in rooms if r['type'] in seen and False]
N = int(os.environ.get('ROOMS', '2')); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.05   # rooms: walls and items can sit close to the lens
cam.data.lens = float(os.environ.get('LENS', '20')); cam.data.sensor_width = 36
# sun from the side the windows face, low enough to come in
glass = [o for o in sc.objects if o.type == 'MESH' and any(m and 'glass' in m.name for m in o.data.materials)]
done = []
CF = {d['room']: d for d in json.load(open(os.environ['CAM_FROM']))} if os.environ.get('CAM_FROM') else None   # same camera as an earlier render (real-scan control room)
if CF: rooms = [r for r in rooms if r['room'] in CF] + [r for r in rooms if r['room'] not in CF]
for r in rooms[:N]:
  x0, y0, x1, y1 = r['clear']; z = r['z']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
  # stand in the corner farthest from the room's main window, look across toward it (window in frame, light toward camera side)
  gs = []
  for o in glass:
    for p in o.data.polygons:
      c = o.matrix_world @ p.center
      if z < c.z < z + 3.5 and x0 - 0.6 < c.x < x1 + 0.6 and y0 - 0.6 < c.y < y1 + 0.6: gs.append(c)
  wc = Vector((sum(g.x for g in gs) / len(gs), sum(g.y for g in gs) / len(gs), z + 1.4)) if gs else Vector((cx, y0, z + 1.4))
  for o_ in [o for o in sc.objects if o.name.startswith('portal')]: bpy.data.objects.remove(o_)
  if PORTALS:   # one portal per window pane cluster of this room, on the glass plane, facing in
    seen_ = []
    for o in glass:
      for p in o.data.polygons:
        c = o.matrix_world @ p.center; n_ = (o.matrix_world.to_3x3() @ p.normal).normalized()
        if not (z < c.z < z + 3.5 and x0 - 0.6 < c.x < x1 + 0.6 and y0 - 0.6 < c.y < y1 + 0.6) or abs(n_.z) > 0.3 or p.area < 0.02: continue
        if any((c - q).length < 0.25 for q in seen_): continue
        seen_.append(c); vs_ = [o.matrix_world @ o.data.vertices[i].co for i in p.vertices]
        inw = Vector((cx - c.x, cy - c.y, 0)); nn = n_ if n_.dot(inw) > 0 else -n_
        ax_ = Vector((-nn.y, nn.x, 0)).normalized(); w_ = max(0.1, max(v.dot(ax_) for v in vs_) - min(v.dot(ax_) for v in vs_)); h_ = max(0.1, max(v.z for v in vs_) - min(v.z for v in vs_))
        pl = bpy.data.objects.new('portal', bpy.data.lights.new('portal', 'AREA')); pl.data.shape = 'RECTANGLE'; pl.data.size = w_ * 1.05; pl.data.size_y = h_ * 1.05
        pl.data.cycles.is_portal = True; sc.collection.objects.link(pl); pl.location = c + nn * 0.02
        pl.rotation_euler = (-nn).to_track_quat('Z', 'Y').to_euler()   # an area light emits along its -Z: point it into the room
  sl_ = [(o.matrix_world.translation, tw(o)['size']) for o in sc.objects if tw(o) and tw(o).get('use') == 'slot' and tw(o).get('room') == r['room'] and not tw(o).get('on')]
  def clear_(p): return all(abs(p.x - c.x) > s_[0] / 2 + 0.45 or abs(p.y - c.y) > s_[1] / 2 + 0.45 for c, s_ in sl_)   # never stand inside furniture
  leaves = [o for o in sc.objects if tw(o) and tw(o).get('use') == 'door' and z - 0.2 < o.matrix_world.translation.z < z + 2.5]
  def leaf_pts(o): return [o.matrix_world @ Vector(c) for c in o.bound_box] if o.type == 'MESH' else [o.matrix_world @ Vector(c) for ch in o.children_recursive if ch.type == 'MESH' for c in ch.bound_box] or [o.matrix_world.translation]
  LP = [leaf_pts(o) for o in leaves]
  hfov = 2 * math.atan(18.0 / cam.data.lens) * 0.92
  # stand where a photographer would: back to a wall, furniture AND the window in frame, no open door leaf in the
  # foreground (a leaf a metre from the lens fills a third of the frame), as far back as the room allows
  cand = [Vector((x0 + 0.35 + i * 0.25, yy, 0)) for i in range(int((x1 - x0 - 0.7) / 0.25) + 1) for yy in (y0 + 0.35, y1 - 0.35)] + [Vector((xx, y0 + 0.35 + j * 0.25, 0)) for j in range(int((y1 - y0 - 0.7) / 0.25) + 1) for xx in (x0 + 0.35, x1 - 0.35)]
  cand = [p for p in cand if clear_(p)] or [Vector((cx, cy, 0))]
  def depth_(p, f):   # free run from p along f to the room's clear box
    t = [((x1 if f.x > 0 else x0) - p.x) / f.x if abs(f.x) > 1e-6 else 99, ((y1 if f.y > 0 else y0) - p.y) / f.y if abs(f.y) > 1e-6 else 99]
    return min(t)
  def score(p, look=None):
    look = look or Vector((cx * 0.55 + wc.x * 0.45, cy * 0.55 + wc.y * 0.45, 0)); f = (look - p); f.z = 0
    if f.length < 0.5: return -99, look
    f.normalize(); sc_ = 0.0
    def inview(q, near=0.9):
      d = Vector((q.x - p.x, q.y - p.y, 0)); L = d.length
      return L > near and math.acos(max(-1, min(1, d.dot(f) / L))) < hfov / 2, L
    for c, s_ in sl_:
      v, L = inview(c); sc_ += (1.0 + 0.15 * min(s_[0] * s_[1], 4)) if v else 0
    if gs: sc_ += 1.5 * sum(1 for g in gs if inview(g)[0]) / len(gs)
    for c, s_ in sl_:   # tall furniture beside the lens fills a side of the frame (fridge in the e7 kitchen, 13 Dec)
      if len(s_) > 2 and s_[2] < 0.9: continue
      cs_ = [Vector((c.x + sx * s_[0] / 2, c.y + sy * s_[1] / 2, 0)) for sx in (-1, 0, 1) for sy in (-1, 0, 1)]
      if any(inview(q, 0.0)[0] and Vector((q.x - p.x, q.y - p.y, 0)).length < 1.8 for q in cs_): sc_ -= 2.5
    for P in LP:   # open leaf in the foreground
      if any(inview(q, 0.0)[0] and (Vector((q.x - p.x, q.y - p.y, 0))).length < 2.5 for q in P): sc_ -= 3.0   # 15 Dec: a dark leaf 2 m off filled the terrace kitchen frame edge
    return sc_ + 0.25 * (p - look).length, look
  # 13 Dec bld30: the look was fixed (room centre toward the window), so a corner camera framed one wall and missed half
  # the furniture (e7 living: 6 of 15 items in frame, a bare floor). Also try headings every 15 deg; a heading must
  # look across at least 2.5 m of room; the window-centred look keeps a small bonus (light toward the camera side)
  opts = [(score(p)[0] + 0.5, p, None) for p in cand]
  for p in cand:
    for k in range(24):
      a = math.radians(k * 15); f = Vector((math.cos(a), math.sin(a), 0))
      if depth_(p, f) < 2.5: continue
      lk = Vector((p.x + f.x * 2.5, p.y + f.y * 2.5, 0)); opts.append((score(p, lk)[0], p, lk))
  # VIEWS=n (14 Dec, shared median-of-3 rule hukg42 6abfb3a5): the n best DISTINCT views (camera >= 1 m apart or
  # heading >= 45 deg from every view already taken), saved as ROOM.v1..vn.png; photo_ref scores the median view
  NV = int(os.environ.get('VIEWS', '1')); opts.sort(key=lambda o: -o[0]); views = []
  dg_ = bpy.context.evaluated_depsgraph_get()
  def blocked_(p_, lk2):   # 15 Dec: terrace kitchen v3 framed only wood grain (something solid right at the lens);
    # cast a 7x5 ray grid through the frame from lens height: reject if over a fifth of the frame is nearer than 0.9 m
    o_ = Vector((p_.x, p_.y, z + float(os.environ.get('CAM_H', '1.45')))); t_ = Vector((lk2.x, lk2.y, z + 1.15))
    q_ = (t_ - o_).to_track_quat('-Z', 'Y'); vf = math.tan(hfov / 2 / 0.92); near = 0
    for i in range(7):
      for j in range(5):
        d_ = q_ @ Vector(((i / 3 - 1) * vf, (j / 2 - 1) * vf * 0.66, -1)); d_.normalize()
        hit, loc, *_ = sc.ray_cast(dg_, o_ + d_ * 0.06, d_, distance=0.9)
        near += 1 if hit else 0
    return near > 7
  for sc0, p_, lk_ in opts:
    lk2 = score(p_, lk_)[1]; h_ = math.atan2(lk2.y - p_.y, lk2.x - p_.x)
    if not CF and blocked_(p_, lk2): continue
    if all((p_ - q_).length >= 1.0 or abs((h_ - hq_ + math.pi) % (2 * math.pi) - math.pi) >= math.radians(45) for q_, hq_, _ in views): views.append((p_, h_, lk2))
    if len(views) >= NV: break
  if not views: p_, lk_ = opts[0][1], score(opts[0][1], opts[0][2])[1]; views = [(p_, 0.0, lk_)]
  VL = []
  for p_, h_, lk2 in views:
    cl_ = (p_.x, p_.y, z + float(os.environ.get('CAM_H', '1.45'))); lk3 = lk2.copy(); lk3.z = z + 1.15; VL.append((cl_, lk3))
  if os.environ.get('CAM_XYZ'): VL = [(tuple(map(float, os.environ['CAM_XYZ'].split(','))), Vector(tuple(map(float, os.environ['LOOK_XYZ'].split(',')))))]   # close-up checks
  if CF and r['room'] in CF and 'cam' in CF[r['room']]:
    VL = [(tuple(v['cam']), Vector(v['look'])) for v in CF[r['room']].get('views', [])] or [(tuple(CF[r['room']]['cam']), Vector(CF[r['room']]['look']))]
  cam.location = VL[0][0]; look = VL[0][1]
  cam.rotation_euler = (look - cam.location).to_track_quat('-Z', 'Y').to_euler()
  # sun: into the windows (azimuth from the window toward the room centre), elevation SUN_ELEV
  wdir = Vector((cx - wc.x, cy - wc.y, 0)).normalized() if gs else Vector((0, 1, 0)); el = math.radians(float(os.environ.get('SUN_ELEV', '32')))
  d = Vector((wdir.x * math.cos(el), wdir.y * math.cos(el), -math.sin(el)))
  sun.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
  env_rot = nt.nodes.new('ShaderNodeMapping') if 'Mapping' not in nt.nodes else nt.nodes['Mapping']
  VD = []
  # 15 Dec: a windowless room (era II farmhouse store) rendered all black (mean luma 0.007) and still 'passed' on the
  # old mixed refs. A photographer lights a dark room: a soft lamp just behind the lens when no window lights the room.
  fl_ = None
  for o_ in [o for o in sc.objects if o.name.startswith('fill')]: bpy.data.objects.remove(o_)   # one room's fill never lights the next
  if os.environ.get('DARK_FILL', '1') == '1':   # off until the meter finds the room too dark to expose (shuttered era II store)
    fl_ = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA')); fl_.data.size = 0.8; fl_.data.energy = 0.0; sc.collection.objects.link(fl_)
  for vi_, (cl_, lk_) in enumerate(VL):
    cam.location = cl_; look = lk_; cam.rotation_euler = (look - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if fl_:
      bk_ = (Vector(cl_) - look); bk_.z = 0; bk_.normalize(); fl_.location = Vector(cl_) + bk_ * 0.3 + Vector((0, 0, 0.35)); fl_.rotation_euler = (look - fl_.location).to_track_quat('-Z', 'Y').to_euler()
    # meter on a small render: interior photographers expose for the room
    sc.view_settings.exposure = 0.0; sc.render.resolution_percentage = 25; sc.cycles.samples, S0 = 24, sc.cycles.samples
    tmp = OUTP + '_meter.png'
    if fl_: fl_.data.energy = 0.0
    for it in range(5):
      sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
      im = bpy.data.images.load(tmp); px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im)
      lum = (0.2126 * px[:, 0] + 0.7152 * px[:, 1] + 0.0722 * px[:, 2]); lum = lum[lum < 0.97]
      if PHOTO_EXPOSE: m = float(np.percentile(lum, 75)) if len(lum) else 0.4; tgt = float(os.environ.get('METER_P75', '0.78'))
      else: m = float(np.mean(lum)) if len(lum) else 0.4; tgt = float(os.environ.get('METER', '0.60'))   # 13 Dec CPU precheck: 0.40 left rooms dark (luma z -2.0); 0.60 = e7 living -6.37 -> -5.32, e4 living -3.07 -> -2.40, kitchen -3.08 -> -2.52
      if abs(m - tgt) < 0.03: break
      if fl_ and fl_.data.energy == 0 and sc.view_settings.exposure >= 5.5 and m < tgt / 4:   # still near black at +5.5 EV: light it
        fl_.data.energy = float(os.environ.get('DARK_FILL_W', '120')); sc.view_settings.exposure = 0.0; print('DARK_FILL', r['room']); continue
      sc.view_settings.exposure += max(-3, min(3, math.log2(max(1e-3, tgt) / max(1e-3, m)) * 1.6))
    sc.render.resolution_percentage = 100; sc.cycles.samples = S0
    out = '%s_%s.png' % (OUTP, r['room']) if len(VL) == 1 else '%s_%s.v%d.png' % (OUTP, r['room'], vi_ + 1); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    if float(os.environ.get('CAMERA_POST', '1')) > 0:   # 12 Dec: interiors never got what a real camera adds (prop_shot: +0.2..0.5 realness on controls);
      # phones white-balance every indoor photo: skylight through windows turned walls cold (household room lab), so AWB 0.6 by default here
      sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import camera_post
      os.environ.setdefault('AWB', os.environ.get('INT_AWB', '0.6'))
      im_ = bpy.data.images.load(out); W_, H_ = im_.size; a_ = np.array(im_.pixels[:], np.float32).reshape(H_, W_, 4)
      a_[..., :3] = camera_post.apply(a_[::-1, :, :3], float(os.environ.get('CAMERA_POST', '1')))[::-1]
      im_.pixels.foreach_set(a_.ravel()); im_.filepath_raw = out; im_.file_format = 'PNG'; im_.save(); bpy.data.images.remove(im_)
    VD.append({'render': out, 'cam': [round(v, 3) for v in cam.location], 'look': [round(v, 3) for v in look], 'exposure': round(sc.view_settings.exposure, 2)})
  done.append({'room': r['room'], 'type': r['type'], 'render': VD[0]['render'], 'exposure': VD[0]['exposure'], 'cam': VD[0]['cam'], 'look': VD[0]['look'], 'views': VD})
  try: os.remove(tmp)
  except Exception: pass
json.dump(done, open(OUTP + '_interiors.json', 'w'), indent=1)
print('INTERIOR_SHOT', json.dumps(done))
