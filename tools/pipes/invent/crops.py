# Invention pipeline, material crops (Blender): when an invention's form is new (no real equivalent to compare the whole
# object with), every surface must still read as real. Close-up crops of the surface are rendered under the same studio
# light as prop_shot (qa/light.py sun + sky, exposure from the measured light) and judged by qa/photo_ref.py against
# real close-up photos of that material in use (rank >= 0.3, image stats within 1.5 z: verdict in run.sh).
#   blender -b -P crops.py -- MODEL_BL.glb OUT_PREFIX [n=3] [res=512]
# Writes OUT_PREFIX_0.png ... : aimed at surface points found by rays from outside toward the centre, camera along the
# surface normal at a distance that frames ~ a quarter of the object (a hand's width on a wheel, a few logs on a tower).
import bpy, sys, os, math, mathutils, random, json
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; N = int(a[2]) if len(a) > 2 else 3; RES = int(a[3]) if len(a) > 3 else 512
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 64
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
bpy.ops.import_scene.gltf(filepath=SRC)
obs = [o for o in sc.objects if o.type == 'MESH']
lod0 = [o for o in obs if o.name.endswith('LOD0')] or obs
for o in obs:
  if o not in lod0: o.hide_render = True
dg = bpy.context.evaluated_depsgraph_get()
import bmesh
bm = bmesh.new(); _obl = bm.faces.layers.int.new('tw_ob'); OBN = []   # which object each face came from (target 'parts')
for o in lod0:
  m = o.evaluated_get(dg).to_mesh(); m.transform(o.matrix_world); n0 = len(bm.faces); bm.from_mesh(m); o.evaluated_get(dg).to_mesh_clear()
  bm.faces.ensure_lookup_table(); OBN.append(o.name)
  for f in bm.faces[n0:]: f[_obl] = len(OBN) - 1
bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.faces.ensure_lookup_table()
tree = BVHTree.FromBMesh(bm); vs = [v.co.copy() for v in bm.verts]
def sub_tree(prefixes):
  # rays that see only the named parts (the other parts are hidden from the crop render too): a material crop of a
  # board is the board's own surface, as the raw-scan slab control is, not the coils and their shadows standing on it
  bm.verts.ensure_lookup_table(); fs = [f for f in bm.faces if OBN[f[_obl]].split('.')[0].startswith(prefixes)]
  t = BVHTree.FromPolygons([v.co for v in bm.verts], [[v.index for v in f.verts] for f in fs]); mp = [f.index for f in fs]
  class _T:
    def ray_cast(self, o, d):
      h = t.ray_cast(o, d); return (h[0], h[1], mp[h[2]], h[3]) if h[0] is not None else h
  return _T()
# material-ID map (craft raw_N.matid.png, same UV as the baked textures): which material a hit point is
MID = None; _uvl = bm.loops.layers.uv.active
if os.environ.get('CROP_MATID') and os.path.exists(os.environ['CROP_MATID']) and _uvl is not None:
  _im = bpy.data.images.load(os.environ['CROP_MATID']); _im.colorspace_settings.name = 'Non-Color'; _W, _H = _im.size; _px = list(_im.pixels)
  def MID(fi, q):
    f = bm.faces[fi]; a_, b_, c_ = [l_.vert.co for l_ in f.loops]; w = mathutils.geometry.barycentric_transform  # noqa
    uvs = [l_[_uvl].uv for l_ in f.loops]; v0, v1, v2 = b_ - a_, c_ - a_, q - a_
    d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1); den = d00 * d11 - d01 * d01 or 1e-12
    bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den; aa = 1 - bb - cc
    u = aa * uvs[0].x + bb * uvs[1].x + cc * uvs[2].x; v = aa * uvs[0].y + bb * uvs[1].y + cc * uvs[2].y
    x = min(_W - 1, max(0, int(u % 1.0 * _W))); y = min(_H - 1, max(0, int(v % 1.0 * _H))); i = (y * _W + x) * 4
    return _px[i:i + 3]
lo = mathutils.Vector([min(v[k] for v in vs) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in vs) for k in range(3)])
c = (lo + hi) / 2; size = max(hi - lo)
# studio: neutral grey world, soft sun from over the camera's shoulder, AgX, exposure from the light (as prop_shot studio)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
# outdoor daylight, as real close-ups of a wall or a log are taken: hard sun (0.5 deg disc, ~5x the sky) raking across
# the surface, blue-grey sky fill. The soft studio light read 2-3 z low on contrast against every material's photos.
bg.inputs[0].default_value = (0.42, 0.5, 0.62, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = math.radians(0.53)
sun.data.color = (1.0, 0.95, 0.88)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = math.log2(math.pi / (sun.data.energy * 0.6 + math.pi * 0.5)) + float(os.environ.get('CROP_EV', '0.7'))   # invent29: raking-sun crops read luma z -2.3
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
sc.render.resolution_x = sc.render.resolution_y = RES
# CROP_TARGETS (json file: [{tag, lo, hi}], boxes relative to the build's min corner, from assembly.json bbox_rel):
# aim N crops at each material's own part, written OUT_<tag>_<k>.png, so each is judged against photos of THAT material
TG = json.load(open(os.environ['CROP_TARGETS'])) if os.environ.get('CROP_TARGETS') else [None]
for tg in TG:
  BX = (tg.get('boxes') or [tg]) if tg else [None]
  def setbox(b_):
    global tlo, thi, tc, tsz, tfr, tsm, tel, tpa
    tlo = lo + mathutils.Vector(b_['lo']) - mathutils.Vector((0.01,) * 3); thi = lo + mathutils.Vector(b_['hi']) + mathutils.Vector((0.01,) * 3); tc = (tlo + thi) / 2; tsz = max(thi - tlo); tfr = b_.get('frame'); tsm = [lo + mathutils.Vector(q) for q in (b_.get('samples') or [])]; tel = b_.get('el'); tpa = tuple(b_.get('parts') or ())
    global TREE; TREE = sub_tree(tpa) if tpa else tree   # [min, max] deg: flat boards are seen from above (minds count wheels: 5-45 deg showed only edges + sky)
  if tg: setbox(BX[0])
  inbox_ = (lambda q: all(tlo[k] <= q[k] <= thi[k] for k in range(3))) if tg else (lambda q: True)
  ids_ = (tg or {}).get('ids') if MID else None
  def is_mat(fi, q):
    # a box may name its parts (object-name prefixes): the frame must show only those (minds 13 Dec: crops of a relay
    # board from above were full of coils, wires and their hard shadows, contrast z +5, read as the board's wood)
    if tg and tpa and not OBN[bm.faces[fi][_obl]].split('.')[0].startswith(tpa): return False
    return ids_ is None or any(sum(abs(a - b) for a, b in zip(MID(fi, q), col)) < 0.1 for col in ids_)
  rnd = random.Random(7); done = 0; tries = 0
  while done < N and tries < 400:
    tries += 1
    if tg and len(BX) > 1: setbox(BX[min(len(BX) - 1, (tries - 1) // 60)])   # 60 tries a part, biggest first
    az = rnd.uniform(0, 2 * math.pi); el = rnd.uniform(math.radians(tel[0]), math.radians(tel[1])) if tg and tel else rnd.uniform(math.radians(-10 if not tg else 5), math.radians(45))   # a part's crop is seen from above the ground, as a person sees it
    d = mathutils.Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    if tg:
      if tsm: aim = rnd.choice(tsm); start = aim + d * max(tsz, 0.2) * 3   # aim at the part's own surface points
      else: start = tc + d * max(tsz, 0.2) * 3; aim = tc + mathutils.Vector([rnd.uniform(-.3, .3) * (thi[k] - tlo[k]) for k in range(3)])
      hit, nrm, idx, dist = TREE.ray_cast(start, (aim - start).normalized())
      if hit is None or not inbox_(hit) or not is_mat(idx, hit) or nrm.dot(-(aim - start).normalized()) < 0.4 or nrm.z < -0.3: continue   # never the face it stands on
      # the frame shows the part only: a hand's width on a rod, up to the usual close-up on a big part
      ext_ = sorted(thi - tlo); frame = max(0.03, min(tfr or 9, min(min(size * 0.4, 1.0) if size < 4 else min(size * 0.22, 3.2), ext_[1] * 0.6)))
    else:
      start = c + d * size * 2 + mathutils.Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), rnd.uniform(-.35, .35))) * size
      hit, nrm, idx, dist = tree.ray_cast(start, (c - start).normalized())
      if hit is None or nrm.dot(-(c - start).normalized()) < 0.4: continue
      # a material close-up is about a metre across at most (a few stones, a few logs), smaller on small things
      frame = min(size * 0.4, 1.0) if size < 4 else min(size * 0.22, float(os.environ.get('CROP_FRAME', str(max(3.2, size * 0.04)))))   # CROP_FRAME (highward 19 Dec): the widest close-up in m; a 375 m island's cladding is photographed by the storey, not the metre   # big builds: a stretch of wall, as real wall photos show it, not a 1 m patch
    back = frame / (2 * math.tan(math.radians(39.6) / 2)); cam.data.clip_start = min(0.1, back * 0.05)   # small parts: the 0.1 m default clip cut into the part (black insides)
    look = (nrm * 0.7 + d * 0.3).normalized()
    cam.location = hit + look * back
    cam.rotation_euler = (hit - cam.location).to_track_quat('-Z', 'Y').to_euler()
    # raking: sun ~55-65 deg off the surface normal, from the side of the camera, so relief throws shadows
    side = nrm.cross(mathutils.Vector((0, 0, 1))); side = side.normalized() if side.length > 1e-3 else mathutils.Vector((1, 0, 0))
    sun.rotation_euler = (nrm * 0.5 + side * 0.6 + mathutils.Vector((0, 0, 0.6))).normalized().to_track_quat('Z', 'Y').to_euler()
    # nothing between camera and surface
    h2 = (TREE if tg else tree).ray_cast(cam.location, (hit - cam.location).normalized())
    if h2[0] is None or (h2[0] - hit).length > frame * 0.1: continue
    # the surface must fill the frame: rays through the corners and edge middles all land on the object (on the part) near the aim point
    q_ = cam.rotation_euler.to_quaternion(); rx = q_ @ mathutils.Vector((1, 0, 0)); ry = q_ @ mathutils.Vector((0, 1, 0)); fw = q_ @ mathutils.Vector((0, 0, -1))
    miss = 0
    for u_, v_ in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)):
      r_ = (fw * back + rx * u_ * frame * 0.46 + ry * v_ * frame * 0.46).normalized()
      h3 = (TREE if tg else tree).ray_cast(cam.location, r_)
      if h3[0] is None or (h3[0] - cam.location).length > back * 2.5 or not inbox_(h3[0]) or not is_mat(h3[2], h3[0]): miss += 1
    if (miss > (0 if tg and tpa and tries < 240 else 1)) and tries < 360: continue
    _hid = [o for o in lod0 if tg and tpa and not o.name.split('.')[0].startswith(tpa)]
    for o in _hid: o.hide_render = True
    sc.render.filepath = ('%s_%s_%d.png' % (OUT, tg['tag'], done)) if tg else ('%s_%d.png' % (OUT, done)); bpy.ops.render.render(write_still=True); done += 1
    for o in _hid: o.hide_render = False
  print('CROPS_DONE', tg['tag'] if tg else '', done)
