# Props from REAL scans, assembled (10 Dec: image-to-3D firewood read as paper wraps and the hearth as faceted
# low-poly stones next to real photos). Natural things made of many natural pieces are built from photo-scanned
# pieces (Poly Haven CC0 models), placed by simple physical rules, then LODs like lod.py (ID_LOD0/1/2 top-level).
#   blender -b -P assemble.py -- RECIPE ID OUT_DIR SEED [CACHE]
# recipes:
#   stone_ring  - hearth: 9-14 field stones (scans, 18-32 cm) in a ring ~1.1 m across, bedded into the ground,
#                 charred branch ends and an ash bed in the middle
#   branch_pile - era I firewood: gathered dead branches (scans) laid in a loose pile, ~1.2 m long
#   woven_basket - willow rods woven on stakes; hand_axe - knapped biface (sphere-strike flake scars, rock-scan colour)
#   quern - worn saddle slab + loaf rubbing stone (rock_boulder_dry scan); sledge - bark poles, crossbars, rawhide lashings
#   wood_stack - era I wood store: branch-wood billets stacked crosswise between two pairs of stakes on two sleeper poles
import bpy, bmesh, sys, os, json, math, random, urllib.request
import numpy as np
from mathutils import Vector, Matrix, Euler
A = sys.argv[sys.argv.index('--') + 1:]; RECIPE, ID, OUT = A[0], A[1], A[2]; SEED = int(A[3]) if len(A) > 3 else 1
CACHE = A[4] if len(A) > 4 else '/tmp/scan_cache'; rnd = random.Random(SEED); os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'tidewright-pipeline'}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def get(u, p):
  if not os.path.exists(p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
def offline_scan(asset, d):
  """ASSEMBLE_OFFLINE stand-in for a Poly Haven model set (never shipped): 8 lumpy field stones seeded by the asset
  name, written once as a glb so the build goes through the same import path as a real scan"""
  import zlib; src = os.path.join(d, 'offline_standin.glb')
  if os.path.exists(src): return src
  os.makedirs(d, exist_ok=True); r_ = random.Random(zlib.crc32(asset.encode())); from mathutils import noise as _n
  m = pbr(asset + '_offline', 'rock_' + asset); made = []
  for k in range(8):
    bm_ = bmesh.new(); uv_ = bm_.loops.layers.uv.new('UVMap'); bmesh.ops.create_icosphere(bm_, subdivisions=3, radius=0.1)
    sx, sy, sz, ph = r_.uniform(0.9, 1.1), r_.uniform(0.65, 0.9), r_.uniform(0.4, 0.62), r_.uniform(0, 100)
    for v in bm_.verts:
      c = v.co.copy(); v.co = Vector((c.x * sx, c.y * sy, c.z * sz)) * (1 + 0.12 * _n.noise(c * 9 + Vector((ph, 0, 0))) + 0.04 * _n.noise(c * 30 + Vector((0, ph, 0))))
    for f in bm_.faces:
      for l in f.loops: l[uv_].uv = (l.vert.co.x * 4 + 0.5, l.vert.co.y * 4 + l.vert.co.z * 2 + 0.5)
    me = bpy.data.meshes.new('%s_%d' % (asset, k)); bm_.to_mesh(me); bm_.free(); me.materials.append(m)
    o = bpy.data.objects.new('%s_%d' % (asset, k), me); sc.collection.objects.link(o); o.location.x = k * 0.5; made.append(o)
  bpy.ops.object.select_all(action='DESELECT')
  for o in made: o.select_set(True)
  bpy.ops.export_scene.gltf(filepath=src, use_selection=True, export_format='GLB')
  for o in made: bpy.data.objects.remove(o)
  info.setdefault('offline_stand_ins', []).append(asset); return src
def scan(asset, res='1k'):
  """import a Poly Haven model; return its mesh objects (unparented, transforms applied, origin at bottom centre)"""
  if os.environ.get('ASSEMBLE_OFFLINE') == '1':   # CPU checks (15 Dec): the game's own decimated copy in public/models, no download; never shipped
    loc_ = [p_ for p_ in (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'models', d_, asset + '.glb') for d_ in ('scatter', 'scan')) if os.path.exists(p_)]
    src = loc_[0] if loc_ else offline_scan(asset, os.path.join(CACHE, asset))   # no game copy: seeded stand-in stones (b3 settle)
    if loc_ and b'EXT_meshopt_compression' in open(src, 'rb').read(1 << 20):   # game copies are meshopt-packed: unpack like qa/world_rules.py plain()
      import subprocess, shutil, tempfile; o_ = os.path.join(tempfile.mkdtemp(), asset + '.glb'); nd_ = shutil.which('node') or '/opt/node22/bin/node'
      subprocess.run(os.environ.get('UNPACK', nd_ + ' unpack.mjs').split() + [os.path.abspath(src), o_], check=True, cwd=os.environ.get('UNPACK_CWD', '/tmp/gt'), capture_output=True); src = o_
  else:
    f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + asset, headers=UA), timeout=60).read())
    g = f['gltf'][res]['gltf']; d = os.path.join(CACHE, asset); src = os.path.join(d, os.path.basename(g['url'])); get(g['url'], src)
    for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
  b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=src); new = sorted(set(bpy.data.objects) - b, key=lambda o: o.name)   # by name: a set of bpy objects iterates by memory address, so the pool (and every rnd.choice from it) changed per run
  ms = []
  def lod_(o):   # the object's own LOD tag, or its parent's (game copies hang plain-named meshes under <id>_LODn empties)
    while o:
      if '_LOD' in o.name: return o.name.rsplit('_LOD', 1)[1][:1]
      o = o.parent
    return '0'
  keep_ = {o.name for o in new if o.type == 'MESH' and lod_(o) == '0'}; names_ = [o.name for o in new]
  for o in new:
    if o.type != 'MESH' or o.name not in keep_: continue
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; ms.append(o)
  for n_ in names_:
    if n_ in bpy.data.objects and n_ not in keep_: bpy.data.objects.remove(bpy.data.objects[n_])
  for o in ms:
    o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    vs = [v.co for v in o.data.vertices]; lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    o.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    o['src'] = asset; o.hide_render = True; o.location.z = -100
  return ms
def dims(o):
  vs = [v.co for v in o.data.vertices]; return Vector([max(v[i] for v in vs) - min(v[i] for v in vs) for i in range(3)])
def place(src, loc, rot, s):
  o = src.copy(); o.data = src.data.copy(); sc.collection.objects.link(o); o.hide_render = False
  o.location = loc; o.rotation_euler = rot; o.scale = (s, s, s); return o
def charred(src_mat, k=0.18):
  """copy of a material whose base-colour image is darkened toward char (pixels, so it survives glTF export)"""
  m = src_mat.copy(); m.name = src_mat.name + '_char'
  for n in m.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB':
      im = n.image.copy(); im.name = n.image.name + '_char'; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
      g_ = px[:, :3].mean(1, keepdims=True); px[:, :3] = np.clip(g_ * k + px[:, :3] * k * 0.4, 0, 1); im.pixels[:] = px.ravel(); im.pack(); n.image = im
  return m
OFFLINE = os.environ.get('ASSEMBLE_OFFLINE') == '1'   # CPU checks without Poly Haven (proxy-blocked sandboxes): stand-in textures, never shipped
OFFLINE_RGB = {'rock': (0.52, 0.5, 0.48), 'moss': (0.5, 0.52, 0.44), 'clay': (0.72, 0.6, 0.5), 'plaster': (0.72, 0.6, 0.5), 'leather': (0.6, 0.46, 0.36),
               'wood': (0.58, 0.46, 0.34), 'bark': (0.33, 0.28, 0.22), 'stone': (0.55, 0.53, 0.5)}
def offline_tex(name, asset, res=512):
  """stand-in albedo for a scan texture set: two-octave value noise about the material's typical colour (keeps the
  speckle contrast grade() and charred() work on); listed in info['offline_stand_ins'] so a run can tell"""
  r_ = np.random.default_rng(__import__("zlib").crc32(asset.encode())); base = next((c for k, c in OFFLINE_RGB.items() if k in asset), (0.55, 0.5, 0.45))
  n_ = np.zeros((res, res), np.float32)
  for oc, amp in ((8, 0.5), (32, 0.3), (128, 0.2)):
    g_ = r_.random((oc + 1, oc + 1)).astype(np.float32); ix = np.linspace(0, oc, res, endpoint=False); i0 = ix.astype(int); fx = ix - i0
    a_ = g_[i0][:, i0] * (1 - fx)[None, :] + g_[i0][:, i0 + 1] * fx[None, :]; b_ = g_[i0 + 1][:, i0] * (1 - fx)[None, :] + g_[i0 + 1][:, i0 + 1] * fx[None, :]
    n_ += amp * (a_ * (1 - fx)[:, None] + b_ * fx[:, None])
  px = np.ones((res, res, 4), np.float32); px[..., :3] = np.clip(np.array(base, np.float32)[None, None, :] * (0.7 + 0.6 * (n_[..., None] - 0.5) + 0.3), 0, 1)
  im = bpy.data.images.new('%s_offline' % asset, res, res); im.pixels[:] = px.ravel(); im.pack(); return im
def pbr(name, asset, res='2k'):
  """material from a Poly Haven texture set (diffuse, roughness, normal)"""
  LD_ = os.environ.get('ASSEMBLE_PBR_DIR')   # CPU builds (Duet b3): a set already in the repo (public/tex/pbr NAME_d/_arm/_n.webp) instead of a download or a stand-in
  if LD_ and os.path.exists(os.path.join(LD_, asset + '_d.webp')):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    for suf, sock in (('_d', 'Base Color'), ('_arm', 'Roughness'), ('_n', 'Normal')):
      f_ = os.path.join(LD_, asset + suf + '.webp')
      if not os.path.exists(f_): continue
      t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f_)
      if suf != '_d': t.image.colorspace_settings.name = 'Non-Color'
      if suf == '_arm': sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[1], bs.inputs['Roughness'])   # glTF ARM: green = roughness
      elif suf == '_n': nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
      else: nt.links.new(t.outputs[0], bs.inputs['Base Color'])
    info.setdefault('repo_textures', []).append(asset); info['sources'].append(asset); return m
  if OFFLINE:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    # ASSEMBLE_TEX=<repo>/public/tex/pbr: use the repo's own copy of the scan when it has one (real colour for CPU checks)
    lp_ = os.path.join(os.environ.get('ASSEMBLE_TEX', ''), asset + '_d.webp')
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(lp_) if os.environ.get('ASSEMBLE_TEX') and os.path.exists(lp_) else offline_tex(name, asset); nt.links.new(t.outputs[0], bs.inputs['Base Color'])
    if t.image.filepath: t.image.pack(); info.setdefault('repo_tex', []).append(asset)
    bs.inputs['Roughness'].default_value = 0.8; info.setdefault('offline_stand_ins', []).append(asset); info['sources'].append(asset); return m
  f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + asset, headers=UA), timeout=60).read())
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  for key, sock in (('Diffuse', 'Base Color'), ('Rough', 'Roughness'), ('nor_gl', 'Normal')):
    if key not in f: continue
    p_ = os.path.join(CACHE, asset, '%s_%s.jpg' % (key, res)); get(f[key][res]['jpg']['url'], p_)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p_)
    if key != 'Diffuse': t.image.colorspace_settings.name = 'Non-Color'
    if key == 'nor_gl':
      nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    else: nt.links.new(t.outputs[0], bs.inputs[sock])
  info['sources'].append(asset); return m
def weathered(src_mat, grey=0.45, dark=0.85):
  m = src_mat.copy(); m.name = src_mat.name + '_dead'
  for n in m.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB':
      im = n.image.copy(); im.name = n.image.name + '_dead'; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
      g_ = (px[:, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32))[:, None]
      px[:, :3] = np.clip((px[:, :3] * (1 - grey) + g_ * grey) * dark, 0, 1); im.pixels[:] = px.ravel(); im.pack(); n.image = im
  return m
def soften(src_mat, k=0.4, tint=(1, 1, 1)):
  """copy of a material with its colour texture pulled toward its mean (flint/chert: waxy, low-contrast mottling)"""
  m = src_mat.copy(); m.name = src_mat.name + '_soft'
  for n in m.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB':
      im = n.image.copy(); im.name = n.image.name + '_soft'; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
      mu = px[:, :3].mean(0); px[:, :3] = np.clip((mu + (px[:, :3] - mu) * k) * np.array(tint, np.float32), 0, 1); im.pixels[:] = px.ravel(); im.pack(); n.image = im
  return m
def grade(src_mat, sat=1.0, tint=(1, 1, 1)):
  """copy of a material with its colour texture desaturated about its own luma and tinted (keeps the speckle contrast)"""
  m = src_mat.copy(); m.name = src_mat.name + '_g'
  for n in m.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB':
      im = n.image.copy(); im.name = n.image.name + '_g'; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
      l_ = px[:, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32); px[:, :3] = np.clip((l_[:, None] + (px[:, :3] - l_[:, None]) * sat) * np.array(tint, np.float32), 0, 1); im.pixels[:] = px.ravel(); im.pack(); n.image = im
  return m
def stick(L, r0, bark, grain, bend=0.06, seg=10, rings=None, taper=0.45):
  """a gathered dead branch: tapered, gently bent tube with bark-scan sides and pale cut/broken ends"""
  rings = rings or max(6, int(L / 0.05)); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
  ph = [rnd.uniform(0, 6.28) for _ in range(4)]; rows = []
  for j in range(rings + 1):
    t = j / rings; r = r0 * (1 - taper * t) * (1 + 0.08 * math.sin(t * 17 + ph[0]))
    c = Vector((L * t, bend * L * (0.5 * math.sin(math.pi * t + ph[1]) + 0.12 * math.sin(3.1 * math.pi * t + ph[0])), bend * L * 0.4 * math.sin(math.pi * t * 1.3 + ph[2])))
    rows.append([bm.verts.new(c + Vector((0, math.cos(2 * math.pi * k / seg) * r, math.sin(2 * math.pi * k / seg) * r * rnd.uniform(0.9, 1.0)))) for k in range(seg)])
  for j in range(rings):
    for k in range(seg):
      f = bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k])); f.material_index = 0
      for l, (a, b) in zip(f.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))): l[uv].uv = (a / seg * 2 * math.pi * r0 / 0.25 + ph[3], b / rings * L / 0.25)   # bark scan at ~1/8 scale: fine twig bark, not trunk furrows
  for row, flip in ((rows[0], True), (rows[-1], False)):
    f = bm.faces.new(row[::-1] if flip else row); f.material_index = 1; cx = sum((v.co for v in row), Vector()) / len(row)
    for l in f.loops: l[uv].uv = (0.5 + (l.vert.co - cx).y / 0.3 + ph[3], 0.5 + (l.vert.co - cx).z / 0.3)
  me = bpy.data.meshes.new('stick'); bm.to_mesh(me); o = bpy.data.objects.new('stick', me); sc.collection.objects.link(o)
  me.materials.append(bark); me.materials.append(grain); return o
def physics_settle(movers, statics=(), frames=160, substeps=20, iters=30):
  # stacked pieces (owner 12 Dec: wood/rock stacks showed gaps): lay them one by one with rigid-body physics on the
  # ground and on what is already laid, so each rests on real contacts instead of a height-map guess (qa/stack.py
  # checks it). Each piece starts 1 cm above the highest skin under it (fine 3 cm grid): all-at-once drops from
  # overlapping starts made the solver throw sticks upright (12 Dec test).
  # Repeatable (batch 3, 15 Dec: one SEED gave builds ~1.5 z apart): pieces sorted by name, fixed fps / frames /
  # substeps / iterations, a fresh rigid-body world and point cache per piece stepped frame by frame from its start.
  sc_ = bpy.context.scene; sc_.render.fps = 24; sc_.render.fps_base = 1.0
  movers = sorted(movers, key=lambda o: o.name); statics = sorted(statics, key=lambda o: o.name)
  def rb(o, kind, shape):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    if kind == 'ACTIVE': bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='MEDIAN')   # Bullet spins a body about its origin: a stick built from its end stood up on it
    bpy.ops.rigidbody.object_add(); r_ = o.rigid_body; r_.type = kind; r_.collision_shape = shape; r_.friction = 0.95
    r_.collision_margin = 0.0005; r_.use_margin = True
    if kind == 'ACTIVE':
      d_ = o.dimensions; r_.mass = max(0.05, d_.x * d_.y * d_.z * 400); r_.linear_damping = 0.6; r_.angular_damping = 0.8
  def unrb(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_remove()
  laid = list(statics); moved = 0
  for o in movers:
    bpy.context.view_layer.update()
    P_ = [o.matrix_world @ v.co for v in o.data.vertices]; cells = {(round(p.x / 0.03), round(p.y / 0.03)) for p in P_}
    top = 0.0
    for q in laid:
      for v in q.data.vertices:
        w = q.matrix_world @ v.co
        if (round(w.x / 0.03), round(w.y / 0.03)) in cells: top = max(top, w.z)
    o.location.z += top + 0.01 - min(p.z for p in P_); bpy.context.view_layer.update()
    if sc_.rigidbody_world is None: bpy.ops.rigidbody.world_add()
    rw = sc_.rigidbody_world; rw.point_cache.frame_start = 1; rw.point_cache.frame_end = frames
    for a_, v_ in (('substeps_per_frame', substeps), ('solver_iterations', iters), ('time_scale', 1.0), ('use_split_impulse', False)):
      if hasattr(rw, a_): setattr(rw, a_, v_)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); gp_ = bpy.context.object; rb(gp_, 'PASSIVE', 'BOX')
    for q in laid: rb(q, 'PASSIVE', 'MESH' if len(q.data.vertices) <= 3000 else 'CONVEX_HULL')   # true shape for sticks and the ash bed; hulls for dense scans (MESH or decimated MESH proxies took 6-10+ min per ring)
    rb(o, 'ACTIVE', 'CONVEX_HULL')
    sc_.frame_set(1)
    for f in range(1, frames + 1): sc_.frame_set(f)
    m_ = o.matrix_world.copy()
    for q in laid + [o, gp_]: unrb(q)
    bpy.data.objects.remove(gp_); bpy.ops.rigidbody.world_remove(); sc_.frame_set(1)
    o.matrix_world = m_; bpy.context.view_layer.update()
    # solver margins leave a few mm of air under a resting piece: close it by the smallest vertical gap (rays down to
    # the ground and to what is laid), so bark meets bark (qa/stack.py STACK_GAP 4 mm)
    from mathutils.bvhtree import BVHTree as _BVH
    vs_, fs_ = [], []
    for q in laid:
      for pl in q.data.polygons:
        b_ = len(vs_); vs_ += [q.matrix_world @ q.data.vertices[i].co for i in pl.vertices]; fs_.append(list(range(b_, b_ + len(pl.vertices))))
    bv_ = _BVH.FromPolygons(vs_, fs_) if fs_ else None; gap_ = 1e9
    for v in o.data.vertices:
      w = o.matrix_world @ v.co; g_ = w.z
      if bv_:
        h_ = bv_.ray_cast(w, Vector((0, 0, -1)), 0.2)
        if h_[0] is not None: g_ = min(g_, h_[3])
      gap_ = min(gap_, g_)
    if 0.0005 < gap_ < 0.03: o.location.z -= gap_ - 0.0005
    laid.append(o); moved += 1
  bpy.ops.object.select_all(action='DESELECT')
  print('PHYSICS_SETTLE', moved, 'laid one by one on', len(statics), 'statics')

# WHAT BELONGS WITH IT, modelled (owner 11 Dec: every item stocked with what naturally belongs with it; Duet contents
# job 12 Dec: labels alone fail). Each content = its own node  <ID>_c_<id>  under LOD0 with tw {content, id, name,
# kind, uses, ...} (household contents.py pattern) and its meshes as children; root tw 'contents' lists them for
# qa/use_gate.py. Moving parts of the item itself (plugs, lids) = nodes in MOVERS with their own tw. Neither is joined
# into the item mesh, decimated, or counted by use_props' water test.
CONTENTS = []; MOVERS = []
def content(cid, name, kind, uses, objs, **kw):
  CONTENTS.append((cid, dict(content=True, id=cid, name=name, kind=kind, uses=uses, **kw), objs))
def flat(name, rgb, rough=0.6, spec=0.5, trans=0.0, sss=0.0):
  m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (*[c ** 2.2 for c in rgb], 1); b.inputs['Roughness'].default_value = rough   # rgb given as sRGB (photo values); the factor is linear (12 Dec: 0.42 tan nuts rendered near-white)
  if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
  if trans and 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value = trans
  return m
def outward(bm):
  """18 Dec (devices finding, qa/inverted.py): recalc_face_normals after verts moved reads stale normals unless
  normal_update() runs first, so closed parts came out inside-out (water_skin water). Flip every CLOSED connected
  shell whose signed volume is negative; open shells (cards, sheets) are left alone."""
  bm.normal_update(); bm.faces.ensure_lookup_table(); seen = set()
  for f0 in bm.faces:
    if f0.index in seen: continue
    st = [f0]; comp = []; seen.add(f0.index)
    while st:
      f = st.pop(); comp.append(f)
      for e in f.edges:
        for g in e.link_faces:
          if g.index not in seen: seen.add(g.index); st.append(g)
    if any(len(e.link_faces) != 2 for f in comp for e in f.edges): continue
    c = sum((v.co for f in comp for v in f.verts), Vector()) / max(1, sum(len(f.verts) for f in comp)); vol = 0.0
    for f in comp:
      vs = [v.co - c for v in f.verts]
      for i in range(1, len(vs) - 1): vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=comp)
  bm.normal_update()
def bm_obj(name, bm, mats, smooth=True):
  outward(bm)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
  for m_ in mats: me.materials.append(m_)
  for f in me.polygons: f.use_smooth = smooth
  if not me.uv_layers: me.uv_layers.new()
  return o
def kernels(name, pts, size, mats, jitter=0.25, sub=1, seed=0):
  """many small seeds/nuts/berries as ONE mesh: icosphere per kernel at pts [(pos, up)], scaled to size (x,y,z),
  random yaw, per-kernel size jitter and material index (colour variation between kernels)"""
  r_ = random.Random(SEED * 97 + seed); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
  for pos, up in pts:
    t = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=0.5); vs = t['verts']; k = 1 + jitter * r_.uniform(-1, 1)
    yaw = r_.uniform(0, 6.283); tilt = r_.uniform(-0.5, 0.5); mi = r_.randrange(len(mats))
    R_ = Euler((tilt, r_.uniform(-0.3, 0.3), yaw)).to_matrix()
    for v in vs: v.co = R_ @ Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2] * k)) + Vector(pos)
    for f in {f for v in vs for f in v.link_faces}:
      f.material_index = mi
      for l in f.loops: l[uvl].uv = (l.vert.co.x * 20, l.vert.co.y * 20)
  return bm_obj(name, bm, mats)
def surface_pts(bv, xy_list, z_top, lift):
  """drop points onto a surface (BVH) from above: [(pos, up)] resting 'lift' above the hit"""
  out = []
  for x, y in xy_list:
    h = bv.ray_cast(Vector((x, y, z_top)), Vector((0, 0, -1)), 5.0)
    if h[0] is not None: out.append(((h[0] + h[1].normalized() * lift)[:], h[1][:]))
  return out
def seed_tex(name, res, n, size_px, cols, bg, aspect=0.5, seed=0):
  """albedo of a heap of small things seen from above (grain, nuts): n domed ellipses, random colour from cols,
  each shaded light at its crown and dark at its rim and in the gaps (real heaps read by those dark gaps)"""
  r_ = np.random.default_rng(SEED * 31 + seed); img = np.empty((res, res, 3), np.float32); img[:] = bg
  for _ in range(n):
    cx, cy = r_.uniform(0, res, 2); L = size_px * r_.uniform(0.8, 1.2); Wd = L * aspect * r_.uniform(0.85, 1.15); ang = r_.uniform(0, math.pi)
    R = int(L) + 2; x0, y0 = int(cx) - R, int(cy) - R; ys, xs = np.mgrid[y0:y0 + 2 * R, x0:x0 + 2 * R]
    dx, dy = xs - cx, ys - cy; u = (dx * math.cos(ang) + dy * math.sin(ang)) / (L / 2); v = (-dx * math.sin(ang) + dy * math.cos(ang)) / (Wd / 2)
    d2 = u * u + v * v; m = d2 < 1.0
    if not m.any(): continue
    col = np.array(cols[r_.integers(len(cols))], np.float32) * r_.uniform(0.85, 1.12); sh = (0.62 + 0.45 * np.sqrt(np.clip(1 - d2, 0, 1)) + 0.08 * (-u * 0.5 - v * 0.5))[m]
    img[ys[m] % res, xs[m] % res] = np.clip(col[None, :] * sh[:, None], 0, 1)
  im = bpy.data.images.new(name, res, res); px = np.ones((res, res, 4), np.float32); px[..., :3] = img   # byte image: stored as sRGB, no conversion
  im.pixels[:] = px[::-1].ravel(); im.pack()
  m_ = bpy.data.materials.new(name); m_.use_nodes = True; nt = m_.node_tree; bs = nt.nodes['Principled BSDF']
  t_ = nt.nodes.new('ShaderNodeTexImage'); t_.image = im; nt.links.new(t_.outputs[0], bs.inputs['Base Color'])
  bs.inputs['Roughness'].default_value = 0.7
  if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.3
  return m_
def lathe_fill(name, r_of, z0, z1, mats, ns=96, rows=10, dome=0.0):
  """solid filling of a vessel: rings r_of(angle, z) from z0 to z1, flat floor, top domed by 'dome' metres at the
  centre; top UV planar over the top's diameter (one seed_tex image), sides share it"""
  bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); R_top = max(r_of(2 * math.pi * k / ns, z1) for k in range(ns))
  def uv_(co): return (co.x / (2 * R_top) + 0.5, co.y / (2 * R_top) + 0.5)
  zs = [z0 + (z1 - z0) * i / rows for i in range(rows + 1)]
  ring = [[bm.verts.new((math.cos(a) * r_of(a, z), math.sin(a) * r_of(a, z), z)) for a in [2 * math.pi * k / ns for k in range(ns)]] for z in zs]
  for f_ in (0.75, 0.5, 0.25):   # dome rings inward
    ring.append([bm.verts.new((v.co.x * f_, v.co.y * f_, z1 + dome * (1 - f_ * f_))) for v in ring[rows]])
  for i in range(len(ring) - 1):
    for k in range(ns):
      f = bm.faces.new((ring[i][k], ring[i][(k + 1) % ns], ring[i + 1][(k + 1) % ns], ring[i + 1][k]))
      for l in f.loops: l[uvl].uv = uv_(l.vert.co)
  top = bm.verts.new((0, 0, z1 + dome)); bot = bm.verts.new((0, 0, z0))
  for k in range(ns):
    for f in (bm.faces.new((ring[-1][k], ring[-1][(k + 1) % ns], top)), bm.faces.new((ring[0][(k + 1) % ns], ring[0][k], bot))):
      for l in f.loops: l[uvl].uv = uv_(l.vert.co)
  bm.normal_update(); return bm_obj(name, bm, mats)
def decimate(o, tris):
  n = sum(len(p.vertices) - 2 for p in o.data.polygons)
  if n > tris:
    d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = tris / n; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
  return o
def volume_l(o):
  b = bmesh.new(); b.from_mesh(o.data); v = abs(b.calc_volume()); b.free(); return round(v * 1000, 2)
parts = []; info = {'recipe': RECIPE, 'seed': SEED, 'sources': []}
if RECIPE == 'stone_ring':
  pool = []
  for a in os.environ.get('HEARTH_SCANS', 'namaqualand_stones_01,stone_01').split(','):   # 13 Dec CPU pre-check (z -7.2 vs real fire pit -2.5): tried rock_moss_set_01/02 + grey/close-set (HEARTH_GREY=1): -7.8 / -8.1, worse; kept the old pool
    try: pool += scan(a); info['sources'].append(a)
    except Exception as e: print('SCAN_SKIP', a, repr(e)[:80])
  R = rnd.uniform(0.42, 0.5); n = rnd.choice((12, 14, 15, 16)); ang0 = rnd.uniform(0, 6.28)
  if os.environ.get('HEARTH_GREY', '0') == '1':
    # g1 (13 Dec): the moss-set scans read as yellow sandstone blocks with gaps; real rings are close-set grey stones,
    # smoke-dulled: one greyed copy of each scan material, and more, slightly smaller stones touching
    gm_ = {}
    for s_ in pool:
      m0 = s_.data.materials[0] if s_.data.materials else None
      if m0 is not None:
        gm_.setdefault(m0.name, weathered(m0, float(os.environ.get('HEARTH_GREY_K', 0.6)), float(os.environ.get('HEARTH_DARK', 0.8)))); s_.data.materials[0] = gm_[m0.name]
    n = int(n * float(os.environ.get('HEARTH_N', 1.4)))
  for k in range(n):
    s_ = rnd.choice(pool); want = rnd.uniform(0.16, 0.25) * (0.8 if os.environ.get('HEARTH_GREY', '0') == '1' else 1.0); sz = max(dims(s_)); a = ang0 + 2 * math.pi * (k + rnd.uniform(-0.18, 0.18)) / n
    o = place(s_, Vector((math.cos(a) * R, math.sin(a) * R, 0)), Euler((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), a + rnd.uniform(-0.6, 0.6))), want / sz)
    bpy.context.view_layer.update(); zmin = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    o.location.z -= zmin + want * rnd.uniform(0.08, 0.18)        # bedded into the ground, as laid stones are
    parts.append(o)
  # ash bed: a low disc with the burned-ground scan texture
  from mathutils import noise as _nz
  bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); RR = R - 0.04; NR, NS = 12, 48; rows_ = []
  cen = bm.verts.new((0, 0, 0.028))
  for j in range(1, NR + 1):
    rr = RR * j / NR; row = []
    for k in range(NS):
      a_ = 2 * math.pi * k / NS; x, y = math.cos(a_) * rr, math.sin(a_) * rr
      z = (0.025 * (1 - (rr / RR) ** 2) + 0.012 * _nz.noise(Vector((x * 14, y * 14, SEED))) * (1 - rr / RR)) * float(os.environ.get('HEARTH_ASH_H', 0.5)) + 0.003   # low lumpy ash heap, rim at the turf
      row.append(bm.verts.new((x, y, z)))
    rows_.append(row)
  for k in range(NS): bm.faces.new((cen, rows_[0][k], rows_[0][(k + 1) % NS]))
  for j in range(NR - 1):
    for k in range(NS): bm.faces.new((rows_[j][k], rows_[j + 1][k], rows_[j + 1][(k + 1) % NS], rows_[j][(k + 1) % NS]))
  for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x / 2.0 + 0.5, l.vert.co.y / 2.0 + 0.5)   # scan at its real scale
  me = bpy.data.meshes.new('ash'); bm.to_mesh(me); ash = bpy.data.objects.new('ash', me); sc.collection.objects.link(ash)
  AS_ = os.environ.get('HEARTH_ASH', 'raw').split(':')   # lab 13 Dec: stones alone -3.8, + charred (0.45) ash bed -7.2, + the raw burned-ground scan at half height -5.15
  ma = charred(pbr('ash', 'burned_ground_01', '1k'), float(AS_[1])) if AS_[0] == 'char' else weathered(pbr('ash', 'burned_ground_01', '1k'), float(AS_[1]), float(AS_[2])) if AS_[0] == 'grey' else pbr('ash', 'burned_ground_01', '1k')
  bs_ = ma.node_tree.nodes['Principled BSDF']
  for l_ in list(bs_.inputs['Roughness'].links): ma.node_tree.links.remove(l_)
  bs_.inputs['Roughness'].default_value = 0.97                 # ash is dead matte (the scan's roughness read wet)
  HP_ = os.environ.get('HEARTH_PARTS', 'stones,ash,charcoal').split(',')   # 13 Dec CPU field z at 55 deg: stones -2.1, +ash -3.45, +ash+charcoal(shared) -1.0, +sticks -4.4 (half-burnt sticks off; firewood is its own item). Real fire pit -2.7
  SHARED_ = AS_[0] == 'shared'   # common/ash.py: one ash bed + charcoal look for hearth, fire scar and campfire (effects thread)
  if SHARED_:
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ash.py')).read(), globals())
    bpy.data.objects.remove(ash); ash = ash_bed('ash', RR, seed=SEED, scan_dir=os.path.join(CACHE, 'burned_ground_01'), depth=0.012)
    if 'ash' in HP_: parts.append(ash)
    else: bpy.data.objects.remove(ash)
    if 'charcoal' in HP_:
      for o in charcoal(rnd.randint(9, 14), spread=0.12, seed=SEED, z0=0.02): parts.append(o)
  elif 'ash' in HP_: me.materials.append(ma); parts.append(ash)
  else: bpy.data.objects.remove(ash)
  # charcoal lumps on the ash
  cm = None; CHS_ = os.environ.get('HEARTH_CHAR', 'shared') == 'shared' and not SHARED_ and 'charcoal' in HP_
  if CHS_:   # 13 Dec lab: the matte charred-rock lumps render as black squares (holes) from 55 deg; common/ash.py cracked chunks
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ash.py')).read(), globals())
    for o in charcoal(rnd.randint(9, 14), spread=0.12, seed=SEED, z0=0.02): parts.append(o)
  for k in range(rnd.randint(9, 14) if ('charcoal' in HP_ and not SHARED_ and not CHS_) else 0):
    s_ = rnd.choice(pool); o = place(s_, Vector((rnd.gauss(0, 0.12), rnd.gauss(0, 0.12), 0.02)), Euler((rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 6))), rnd.uniform(0.03, 0.06) / max(dims(s_)))
    if cm is None:
      cm = charred(pbr('charbark', 'bark_brown_01') if os.environ.get('HEARTH_CHAR_MATTE', '1') == '1' else o.data.materials[0], 0.09)   # 13 Dec lab: charred rock scans read as glossy black pebbles; charcoal is charred wood, dead matte
      if os.environ.get('HEARTH_CHAR_MATTE', '1') == '1':
        b_ = cm.node_tree.nodes['Principled BSDF']
        for l_ in list(b_.inputs['Roughness'].links): cm.node_tree.links.remove(l_)
        b_.inputs['Roughness'].default_value = 0.95
    o.data.materials[0] = cm; parts.append(o)
  # half-burnt sticks laid in toward the middle, tips charred
  bark = weathered(pbr('bark', 'bark_brown_01')); grain = weathered(pbr('grain', 'rough_wood'), 0.5, 0.8); cb = charred(bark, 0.22); cg = charred(grain, 0.15)
  for k in range(rnd.randint(4, 6) if 'sticks' in HP_ else 0):
    a = rnd.uniform(0, 6.28); L = rnd.uniform(0.4, 0.6); o = stick(L, rnd.uniform(0.015, 0.03), cb if rnd.random() < 0.6 else bark, cg)
    o.rotation_euler = Euler((0, math.radians(rnd.uniform(-14, -6)), a + math.pi)); o.location = Vector((math.cos(a) * (R - 0.08), math.sin(a) * (R - 0.08), 0.04 + 0.1))
    parts.append(o)
  # 15 Dec (charcoal chunks): the joined hearth is decimated to TRIS as ONE mesh, which melts 1-4 mm checks on 3-8 cm
  # chunks back into lumps; budget the dense stone scans first (before they settle anything), so LOD0 keeps small pieces whole
  ntri_ = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
  scn_ = [o for o in parts if o.get('src')]; left_ = int(os.environ.get('TRIS', '12000')) - sum(ntri_(o) for o in parts if o not in scn_); tot_ = sum(ntri_(o) for o in scn_)
  if scn_ and tot_ > left_:
    for o in scn_: decimate(o, max(150, int(ntri_(o) * max(left_, 150 * len(scn_)) / tot_)))
  info['char_tris'] = sum(ntri_(o) for o in parts if o.name.startswith('charcoal'))
  # owner 12 Dec (stacks showed gaps): stones and ash bed stay as laid; charcoal and sticks drop onto them with physics
  stat_ = [o for o in parts if o.name.startswith('ash') or o.location.z < 0.01]; mov_ = [o for o in parts if o not in stat_]
  physics_settle(mov_, stat_)
elif RECIPE == 'branch_pile':
  bark = weathered(pbr('bark', 'bark_brown_01')); grain = weathered(pbr('grain', 'rough_wood'), 0.5, 0.8); bark2 = weathered(pbr('bark2', 'pine_bark'), 0.35, 0.8)
  axis = rnd.uniform(0, 3.14); n = rnd.randint(22, 30); hmap = {}
  for k in range(n):
    L = rnd.uniform(0.7, 1.2); r0 = rnd.uniform(0.018, 0.045); o = stick(L, r0, bark if rnd.random() < 0.6 else bark2, grain)
    a = axis + math.radians(rnd.uniform(-12, 12)); off = Vector((rnd.gauss(0, 0.12), rnd.gauss(0, 0.06), 0)); off.rotate(Euler((0, 0, axis)))
    o.rotation_euler = Euler((rnd.uniform(0, 6.28), 0, a)); o.location = off - Vector((math.cos(a), math.sin(a), 0)) * L / 2
    bpy.context.view_layer.update()
    # rest on what is already there: height map on a 10 cm grid along the stick
    pts = [o.matrix_world @ v.co for v in o.data.vertices]; cells = {(round(p.x / 0.1), round(p.y / 0.1)) for p in pts}
    zmin = min(p.z for p in pts); rest = max([hmap.get(c_, 0.0) for c_ in cells] + [0.0]) * rnd.uniform(0.85, 1.0) ** 0   # start clear of the others (overlapping starts make physics explode)
    o.location.z += rest - zmin; bpy.context.view_layer.update()   # physics_settle below lays it for real
    for p in (o.matrix_world @ v.co for v in o.data.vertices):
      c_ = (round(p.x / 0.1), round(p.y / 0.1)); hmap[c_] = max(hmap.get(c_, 0.0), p.z)
    parts.append(o)
  physics_settle(parts)
elif RECIPE == 'wood_stack':
  # 19 Dec (game ch4): a wood store, not a loose pile. Billets = cut lengths of dead branch-wood (bark scan sides, pale
  # cut ends, little taper), laid parallel across two sleeper poles and held at the open ends by pairs of stakes;
  # each billet is dropped with physics onto what is already there, so the stack has the real interlocking sag.
  bark = weathered(pbr('bark', 'bark_brown_01')); grain = grade(pbr('grain', 'rough_wood'), 0.8, (1.5, 1.38, 1.18)); bark2 = weathered(pbr('bark2', 'pine_bark'), 0.35, 0.8)   # cut ends: fresh pale wood
  WX = float(os.environ.get('WS_W', 1.3)); DY = float(os.environ.get('WS_D', 0.62)); HZ = float(os.environ.get('WS_H', 0.75))
  statics = []
  for x_ in (-WX / 2 + 0.12, WX / 2 - 0.12):          # sleepers: two poles along the depth, keep the wood off the wet ground
    o = stick(DY + 0.25, 0.045, bark2, grain, bend=0.02, taper=0.15); o.rotation_euler = Euler((rnd.uniform(0, 6.28), 0, math.pi / 2)); o.location = Vector((x_, -(DY + 0.25) / 2, 0.04)); statics.append(o)
  for x_ in (-WX / 2 - 0.05, WX / 2 + 0.05):          # stakes: a pair at each open end, driven in, leaning a little out
    for y_ in (-DY / 2 + 0.08, DY / 2 - 0.08):
      Ls = HZ + 0.25 + rnd.uniform(-0.04, 0.08); o = stick(Ls, 0.035, bark, grain, bend=0.015, taper=0.25)
      o.rotation_euler = Euler((0, -math.pi / 2 + math.copysign(math.radians(rnd.uniform(2, 6)), x_), rnd.uniform(-0.2, 0.2))); o.location = Vector((x_, y_, -0.12)); statics.append(o)
  bpy.context.view_layer.update(); parts += statics
  movers = []; z_ = 0.09; k = 0
  while z_ < HZ:
    x_ = -WX / 2 + 0.02
    while x_ < WX / 2 - 0.02:
      r0 = rnd.uniform(0.028, 0.06); L = DY * rnd.uniform(0.92, 1.06)
      o = stick(L, r0, bark if rnd.random() < 0.6 else bark2, grain, bend=0.025, taper=rnd.uniform(0.05, 0.18))
      flip = rnd.random() < 0.5
      o.rotation_euler = Euler((rnd.uniform(0, 6.28), 0, math.pi / 2 + (math.pi if flip else 0) + math.radians(rnd.uniform(-4, 4))))
      o.location = Vector((x_ + r0, (-L / 2 if not flip else L / 2) + rnd.uniform(-0.03, 0.03), z_ + r0))
      o.name = 'billet%03d' % k; k += 1; movers.append(o); x_ += 2 * r0 + rnd.uniform(0.0, 0.012)
    z_ += 0.085
  bpy.context.view_layer.update()
  physics_settle(movers, statics, frames=int(os.environ.get('WS_FRAMES', 90)))
  parts += movers
  info['note'] = 'era I wood store: %d branch-wood billets stacked between stakes on sleeper poles; bark + wood scans' % len(movers)
elif RECIPE == 'clay_pit':
  # 19 Dec (game ch4): where the people dig their clay. The game cannot cut its terrain, so the pit is a hollow
  # inside a heaped bank of dug spoil (all above ground, its outer edge feathered to the terrain); the floor is wet
  # grey clay with a damp sheen, a heap of dug lumps on one side, a digging stick across the bank, and freshly made
  # raw bowls drying on a bark slab (CLAYPIT_BOWL = a raw-bowl glb from coil_pot POT_FORM=bowl POT_RAW=1).
  from mathutils import noise as _nz
  RX, RY = rnd.uniform(0.95, 1.1), rnd.uniform(0.7, 0.8)   # outer half-axes (m); the bank crest sits at ~0.62 of them
  earth = grade(pbr('pit_earth', 'brown_mud_02'), 0.9, (0.62, 0.56, 0.5))   # fresh-dug damp earth: darker than the dry scan
  wet = grade(pbr('pit_clay', 'brown_mud_02'), 0.3, (0.56, 0.54, 0.5))   # wet grey clay, darker than dry
  for n_ in list(wet.node_tree.nodes):   # wet clay: a damp sheen instead of the scan's matte roughness
    if n_.type == 'SEPARATE_COLOR' or (n_.type == 'TEX_IMAGE' and n_.image and n_.image.colorspace_settings.name == 'Non-Color' and any(l.to_socket.name == 'Roughness' for l in n_.outputs[0].links)):
      for l in list(n_.outputs[0].links):
        if l.to_socket.name == 'Roughness': wet.node_tree.links.remove(l)
  wet.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.32
  N_ = 180; bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); grid = {}
  def hgt(u, v):   # u, v in -1..1 of the outer ellipse
    r = math.hypot(u, v)
    if r >= 1: return None
    a = math.atan2(v, u); n1 = _nz.noise(Vector((u * 3 + SEED, v * 3, 0.3))); n2 = _nz.noise(Vector((u * 11, v * 11 + SEED, 1.7))); n3 = _nz.noise(Vector((u * 34, v * 34, SEED + 3.1)))   # clods
    crest = 0.62 + 0.05 * _nz.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, SEED)))
    if r > crest: hb = 0.13 * (1 - ((r - crest) / (1 - crest))) ** 2.2   # outside slope of the spoil bank, feathered to 0
    else: hb = 0.13 * (r / crest) ** 4 + 0.035   # floor 3.5 cm up: clear of the terrain it is set on                        # inside wall down to the floor
    heap = 0.14 * max(0.0, 1 - math.hypot(u - 0.55, v + 0.5) / 0.32) ** 1.3   # heap of dug lumps on the bank
    edge = min(1.0, (1 - r) / 0.12)
    return max(0.0, (hb * (1 + 0.25 * n1) + (0.012 * n2 + 0.018 * max(0.0, n3)) * (0.3 if r < crest * 0.7 else 1.0) + heap) * edge)
  for i in range(N_ + 1):
    for j in range(N_ + 1):
      u, v = -1 + 2 * i / N_, -1 + 2 * j / N_; h = hgt(u, v)
      if h is not None: grid[(i, j)] = bm.verts.new((u * RX, v * RY, h))
  for i in range(N_):
    for j in range(N_):
      q = [grid.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
      if any(x is None for x in q): continue
      f = bm.faces.new(q); c_ = f.calc_center_median()
      f.material_index = 1 if math.hypot(c_.x / RX, c_.y / RY) < 0.5 and c_.z < 0.06 else 0
      for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.4, l.vert.co.y / 0.4)
  bm.normal_update(); pit = bm_obj('pit', bm, [earth, wet]); parts.append(pit)
  for p_ in pit.data.polygons: p_.use_smooth = True
  stk = stick(1.15, 0.022, weathered(pbr('dig_bark', 'bark_brown_01')), grade(pbr('dig_end', 'rough_wood'), 0.8, (1.4, 1.3, 1.15)), bend=0.03, taper=0.3)
  stk.rotation_euler = Euler((0, math.radians(-4), math.radians(rnd.uniform(70, 110)))); stk.location = Vector((-0.62 * RX, -0.55, 0.17)); parts.append(stk)
  BOWL = os.environ.get('CLAYPIT_BOWL', '')
  if BOWL and os.path.exists(BOWL):
    slab = stick(0.55, 0.12, weathered(pbr('slab_bark', 'bark_brown_01')), grade(pbr('slab_end', 'rough_wood'), 0.8, (1.4, 1.3, 1.15)), bend=0.01, taper=0.05, seg=12)
    slab.scale = (1, 1, 0.22); slab.rotation_euler = Euler((0, 0, math.radians(15))); slab.location = Vector((-0.2, RY * 0.98 + 0.12, 0.02)); parts.append(slab)
    bpy.context.view_layer.update(); top_ = max((slab.matrix_world @ v.co).z for v in slab.data.vertices)
    for k, dx in enumerate((-0.05, 0.2, 0.42)[:int(os.environ.get('CLAYPIT_NBOWLS', 3))]):
      before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=BOWL); new_ = [o for o in bpy.data.objects if o not in before]
      ms_ = [o for o in new_ if o.type == 'MESH' and o.name.endswith('LOD0')] or [o for o in new_ if o.type == 'MESH']
      keep = ms_[0]
      for o in new_:
        if o is not keep: bpy.data.objects.remove(o)
      keep.parent = None; keep.rotation_euler = Euler((0, 0, rnd.uniform(0, 6.28))); keep.scale = (1 + 0.08 * (k - 1),) * 3
      keep.location = Vector((dx - 0.2, RY * 0.98 + 0.12 + rnd.uniform(-0.04, 0.04), top_ - 0.004)); parts.append(keep)
  info['note'] = 'clay pit: dug hollow with wet clay floor inside a spoil bank, lumps heap, digging stick, raw bowls drying on a bark slab'
elif RECIPE == 'fish_trap':
  # 19 Dec (game ch3): a basket fish trap: long tapering cylinder of willow rods held by bound hoops (open work so water
  # runs through), a funnel throat set into the mouth (fish swim in, can't find the way out), the far end gathered
  # and tied. Lies on its side as if just lifted from the stream.
  rod = weathered(pbr('rod', 'bark_willow'), 0.3, 0.95)   # stream-worn rods go grey-brown, not orange
  for n_ in rod.node_tree.nodes:
    if n_.type == 'TEX_IMAGE' and n_.image and n_.image.colorspace_settings.name == 'sRGB':
      px_ = np.array(n_.image.pixels[:], np.float32).reshape(-1, 4); px_[:, :3] = np.clip(px_[:, :3] * np.array([1.3, 1.22, 1.08], np.float32), 0, 1); n_.image.pixels[:] = px_.ravel(); n_.image.pack()
  bind = weathered(pbr('bind', 'bark_brown_01'), 0.2, 0.7)
  LT = rnd.uniform(0.85, 1.0); RM = rnd.uniform(0.17, 0.2); RE = 0.035
  def prof(x): t = min(1.0, max(0.0, x / LT)); return RE + (RM - RE) * (1 - t) ** 0.8 + 0.01 * math.sin(math.pi * t)
  bmt = bmesh.new(); uvt = bmt.loops.layers.uv.new('UVMap'); mats_ = [rod, bind]
  def tube(pts, r, seg=5, mat=0):
    rows_ = []
    for i, p in enumerate(pts):
      t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a_ = t.orthogonal().normalized(); b_ = t.cross(a_)
      rows_.append([bmt.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    L_ = 0.0
    for i in range(len(rows_) - 1):
      d_ = (pts[i + 1] - pts[i]).length
      for k in range(seg):
        f = bmt.faces.new((rows_[i][k], rows_[i][(k + 1) % seg], rows_[i + 1][(k + 1) % seg], rows_[i + 1][k])); f.material_index = mat
        for l, (u_, v_) in zip(f.loops, ((k, L_), (k + 1, L_), (k + 1, L_ + d_), (k, L_ + d_))): l[uvt].uv = (u_ / seg * 2 * math.pi * r / 0.2, v_ / 0.2)
      L_ += d_
    for row, flip in ((rows_[0], True), (rows_[-1], False)):   # closed rod ends
      f = bmt.faces.new(row[::-1] if flip else row); f.material_index = mat
  NR = 2 * rnd.randint(11, 13)
  for k in range(NR):   # long rods, mouth to tail, gathered at the tail
    a = 2 * math.pi * k / NR + rnd.uniform(-0.03, 0.03)
    pts = [Vector((x, math.cos(a) * prof(x), math.sin(a) * prof(x))) for x in [LT * i / 24 for i in range(25)]]
    pts.append(Vector((LT + 0.06 + rnd.uniform(0, 0.03), math.cos(a) * 0.012, math.sin(a) * 0.012)))
    tube(pts, rnd.uniform(0.0045, 0.006))
  nh = rnd.randint(5, 6)
  for j in range(nh + 1):   # bound hoops: a thicker rod ring, wrapped with bark binding where it meets the rods
    x = 0.015 + (LT - 0.12) * j / nh; r_ = prof(x) + 0.006
    tube([Vector((x, math.cos(a) * r_, math.sin(a) * r_)) for a in [2 * math.pi * i / 72 for i in range(73)]], 0.0065 if j else 0.009)
    pts = []; turns = NR * 2
    for i in range(turns * 8 + 1):
      a = 2 * math.pi * i / (turns * 8); w = math.sin(a * turns) * 0.008
      pts.append(Vector((x + w, math.cos(a) * (r_ + 0.004), math.sin(a) * (r_ + 0.004))))
    tube(pts, 0.0022, 4, 1)
  # tail tie
  for d_ in range(6):
    x = LT + 0.015 + d_ * 0.006; tube([Vector((x, math.cos(a) * 0.024, math.sin(a) * 0.024)) for a in [2 * math.pi * i / 24 for i in range(25)]], 0.003, 4, 1)
  # funnel throat: rods from the mouth rim converging inward to a narrow opening ~35% down the trap
  NF = NR; XF = LT * 0.35; RF = 0.045
  for k in range(NF):
    a = 2 * math.pi * (k + 0.5) / NF
    pts = [Vector((XF * t, math.cos(a) * (prof(0) * (1 - t) + RF * t), math.sin(a) * (prof(0) * (1 - t) + RF * t))) for t in [i / 12 for i in range(13)]]
    tube(pts, 0.0042)
  for t in (0.45, 1.0):
    r_ = prof(0) * (1 - t) + RF * t; x = XF * t
    tube([Vector((x, math.cos(a) * r_, math.sin(a) * r_)) for a in [2 * math.pi * i / 60 for i in range(61)]], 0.004, 4, 1)
  me = bpy.data.meshes.new('trap'); bmt.to_mesh(me); bmt.free(); o = bpy.data.objects.new('trap', me); sc.collection.objects.link(o)
  for m_ in mats_: me.materials.append(m_)
  o.location.z = RM + 0.014; o.rotation_euler = Euler((rnd.uniform(0, 6.28), 0, 0)); parts.append(o)
  bpy.context.view_layer.update()
  zmin = min((o.matrix_world @ v.co).z for v in me.vertices); o.location.z -= zmin; o.location.x = -LT / 2
  info['note'] = 'willow-rod basket fish trap with bound hoops, funnel throat and tied tail; willow + bark scans'
elif RECIPE == 'woven_basket':
  # stake-and-strand wicker (willow rods): stakes follow the profile, weavers pass in front of / behind alternate stakes,
  # each row offset by one stake; coiled base; rolled rim; one bent-rod handle
  rod = weathered(pbr('rod', 'bark_willow'), 0.1, 1.0)
  for n_ in rod.node_tree.nodes:        # peeled / buff willow is pale tan, not dark bark
    if n_.type == 'TEX_IMAGE' and n_.image and n_.image.colorspace_settings.name == 'sRGB':
      px_ = np.array(n_.image.pixels[:], np.float32).reshape(-1, 4); px_[:, :3] = np.clip(px_[:, :3] * np.array([1.75, 1.55, 1.15], np.float32), 0, 1); n_.image.pixels[:] = px_.ravel(); n_.image.pack()
  H = rnd.uniform(0.3, 0.36); r0 = rnd.uniform(0.15, 0.18); r1 = r0 * rnd.uniform(1.15, 1.3); NS_ = 2 * rnd.randint(11, 13)
  def prof(z): t = z / H; return r0 + (r1 - r0) * t + 0.012 * math.sin(math.pi * t)
  bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new('UVMap')
  def tube(pts, r, seg=5):
    rows_ = []
    for i, p in enumerate(pts):
      t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a_ = t.orthogonal().normalized(); b_ = t.cross(a_)
      rows_.append([bmw.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    L_ = 0.0
    for i in range(len(rows_) - 1):
      d_ = (pts[i + 1] - pts[i]).length
      for k in range(seg):
        f = bmw.faces.new((rows_[i][k], rows_[i][(k + 1) % seg], rows_[i + 1][(k + 1) % seg], rows_[i + 1][k]))
        for l, (u_, v_) in zip(f.loops, ((k, L_), (k + 1, L_), (k + 1, L_ + d_), (k, L_ + d_))): l[uvw].uv = (u_ / seg * 2 * math.pi * r / 0.2, v_ / 0.2)
      L_ += d_
  for k in range(NS_):          # stakes
    a = 2 * math.pi * k / NS_; tube([Vector((math.cos(a) * prof(z), math.sin(a) * prof(z), z)) for z in [H * i / 8 for i in range(9)]], 0.0045)
  z = 0.012; lv = 0; RW_ = 0.0055
  while z < H - 0.01:             # weavers
    pts = []; off = rnd.uniform(0, 6.28)
    for i in range(NS_ * 6 + 1):
      a = off + 2 * math.pi * i / (NS_ * 6); ph_ = a * NS_ / 2 + lv * math.pi
      rr = prof(z) + 0.0065 * math.sin(ph_) + 0.0015 * rnd.uniform(-1, 1); pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, z + 0.0015 * math.sin(a * 3 + lv))))
    tube(pts, RW_ * rnd.uniform(0.9, 1.1)); z += 1.8 * RW_ * rnd.uniform(0.97, 1.03); lv += 1   # rows packed tight
  pts = []                        # coiled base
  for i in range(900):
    t = i / 900; rr = r0 * t; a = t * 2 * math.pi * r0 / 0.011; pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, 0.006)))
  tube(pts, 0.0055)
  for dz in (0.0, 0.011):         # rolled rim
    pts = [Vector((math.cos(a) * (prof(H) + 0.004), math.sin(a) * (prof(H) + 0.004), H + dz)) for a in [2 * math.pi * i / 120 for i in range(121)]]; tube(pts, 0.008)
  if rnd.random() < 0.7:          # bent-rod handle
    for d_ in (-0.006, 0.006):
      pts = [Vector((math.cos(math.pi * t) * prof(H) * 0.98, d_, H + math.sin(math.pi * t) * r1 * 0.9)) for t in [i / 40 for i in range(41)]]; tube(pts, 0.007)
  me = bpy.data.meshes.new('basket'); bmw.to_mesh(me); o = bpy.data.objects.new('basket', me); sc.collection.objects.link(o); me.materials.append(rod)
  for f in me.polygons: f.use_smooth = True
  parts.append(o)
  # gathered food in it (props.json type basket): hazelnuts, berries and a few dug roots on a heap of the same,
  # 1.6 cm inside the weave (stakes + weavers reach ~1.2 cm in), filled to ~78 % of the height
  from mathutils.bvhtree import BVHTree as _BV
  def r_in(a, z): return prof(min(max(z, 0.0), H)) - 0.016
  zf = H * float(os.environ.get('BASKET_FILL', 0.78))
  ncols = [(0.42, 0.27, 0.14), (0.48, 0.32, 0.17), (0.36, 0.22, 0.12)]; bcols = [(0.25, 0.03, 0.06), (0.16, 0.04, 0.1), (0.32, 0.05, 0.05)]
  hm = seed_tex('basket_heap', 1024, 2400, 34, ncols * 3 + bcols, (0.12, 0.08, 0.05), 0.85, 2)
  fill = lathe_fill('basket_heap_fill', r_in, 0.015, zf, [hm], dome=0.03)
  bvf = _BV.FromObject(fill, bpy.context.evaluated_depsgraph_get()); rr_ = r_in(0, zf) * 0.9
  def disc(n_): return [(math.cos(a_) * rr_ * math.sqrt(q_), math.sin(a_) * rr_ * math.sqrt(q_)) for a_, q_ in [(rnd.uniform(0, 6.283), rnd.random()) for _ in range(n_)]]
  # Duet job 32: nuts and berries scattered evenly over the whole heap read as one brown mass of pellets. Gatherers
  # tip each find in where they stand, so the foods lie in drifts: hazelnuts over most of the heap, the berries heaped
  # in one side (two layers, glossy dark skins) where they catch the eye, roots laid across the middle
  bsec = rnd.uniform(0, 6.283); bw_ = 1.1                                     # berry drift: a 1.1 rad wedge, from 30 % out
  def in_berry(x, y): return abs((math.atan2(y, x) - bsec + math.pi) % (2 * math.pi) - math.pi) < bw_ / 2 and math.hypot(x, y) > rr_ * 0.3
  nut_xy = [q for q in disc(420) if not in_berry(*q)][:240]
  nut_m = [flat('hazel%d' % i, c, 0.45, 0.45) for i, c in enumerate(ncols)]
  nuts = kernels('basket_nuts', surface_pts(bvf, nut_xy, H * 3, 0.006), (0.017, 0.015, 0.015), nut_m, jitter=0.12, sub=2, seed=2)
  ber_xy = []
  while len(ber_xy) < 190:
    a_ = bsec + rnd.uniform(-bw_ / 2, bw_ / 2); q_ = math.sqrt(rnd.uniform(0.09, 1.0)) * rr_; ber_xy.append((math.cos(a_) * q_, math.sin(a_) * q_))
  ber_m = [flat('berry%d' % i, c, 0.3, 0.5) for i, c in enumerate(bcols)]   # sloe/elder-dark: glossy skins
  b1 = surface_pts(bvf, ber_xy, H * 3, 0.0035)
  b2 = [((p_[0] + rnd.uniform(-0.004, 0.004), p_[1] + rnd.uniform(-0.004, 0.004), p_[2] + 0.0075), u_) for p_, u_ in b1[::2]   # second layer on the first: a little heap
        if abs((math.atan2(p_[1], p_[0]) - bsec + math.pi) % (2 * math.pi) - math.pi) < bw_ * 0.35]
  berries = kernels('basket_berries', b1 + b2, (0.0095, 0.0095, 0.009), ber_m, jitter=0.15, sub=1, seed=3)
  root_m = grade(pbr('root_skin', 'bark_willow', '1k'), 0.6, (0.85, 0.68, 0.5))                          # burdock: dark brown skin
  pars_m = grade(pbr('root_parsnip', 'bark_willow', '1k'), 0.35, (1.3, 1.15, 0.9))                        # wild parsnip: pale cream-tan (dark roots on dark nuts vanished)
  bmr_ = bmesh.new(); uvr_ = bmr_.loops.layers.uv.new('UVMap')
  nr_ = rnd.randint(3, 4); aa_ = rnd.uniform(0, 6.283)
  for k_ in range(nr_):   # dug roots (burdock / wild parsnip): tapering, a little bent, lying side by side on the heap (crossing roots passed through each other)
    a0 = aa_ + rnd.uniform(-0.15, 0.15) + (math.pi if k_ % 2 else 0); Lr = rnd.uniform(0.15, 0.2); pale_ = k_ % 2 == 0
    c0 = Vector((-math.sin(aa_), math.cos(aa_), 0)) * (k_ - (nr_ - 1) / 2) * 0.05 + Vector((math.cos(aa_), math.sin(aa_), 0)) * rnd.uniform(-0.02, 0.02)
    d0 = Vector((math.cos(a0), math.sin(a0), 0)); bend = rnd.uniform(-0.25, 0.25); r0_ = rnd.uniform(0.012, 0.016) if pale_ else rnd.uniform(0.008, 0.012)
    xs_ = [c0 + d0 * (Lr * (i / 11 - 0.5)) + Vector((-d0.y, d0.x, 0)) * bend * Lr * (i / 11 - 0.5) ** 2 for i in range(12)]
    pts_ = []
    for i, q in enumerate(xs_):
      rr_i = r0_ * (1 - 0.85 * i / 11); h_ = bvf.ray_cast(Vector((q.x, q.y, H * 3)), Vector((0, 0, -1)), 5.0)
      if h_[0] is None: break
      pts_.append((Vector((q.x, q.y, h_[0].z + rr_i * 0.9)), rr_i))
    if len(pts_) < 6: continue
    rows_ = []
    for i, (p_, rr_i) in enumerate(pts_):
      t = (pts_[min(i + 1, len(pts_) - 1)][0] - pts_[max(i - 1, 0)][0]).normalized(); a_ = t.orthogonal().normalized(); b_ = t.cross(a_)
      rows_.append([bmr_.verts.new(p_ + (a_ * math.cos(2 * math.pi * j / 8) + b_ * math.sin(2 * math.pi * j / 8)) * rr_i * (1 + 0.1 * rnd.uniform(-1, 1))) for j in range(8)])
    for i in range(len(rows_) - 1):
      for j in range(8):
        f = bmr_.faces.new((rows_[i][j], rows_[i][(j + 1) % 8], rows_[i + 1][(j + 1) % 8], rows_[i + 1][j])); f.material_index = 1 if pale_ else 0
        for l, (u_, v_) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))): l[uvr_].uv = (u_ / 8 * 0.3, v_ * 0.05)
    for f in (bmr_.faces.new(rows_[0][::-1]), bmr_.faces.new(rows_[-1])): f.material_index = 1 if pale_ else 0
  roots = bm_obj('basket_roots', bmr_, [root_m, pars_m])
  content('hazelnuts', 'hazel nuts', 'food', ['eat', 'crack'], [fill, nuts], volume_l=volume_l(fill))
  content('berries', 'sloe and elder berries', 'food', ['eat', 'cook'], [berries])
  content('roots', 'dug roots (burdock, wild parsnip)', 'food', ['eat', 'peel', 'cook'], [roots])
  info['sources'] += ['bark_willow']
elif RECIPE in ('hand_axe', 'quern', 'fire_stones'):
  from mathutils import noise as _nz
  def blob(name, size, sub=6, rough=0.04, flat_bottom=0.0, taper=0.0):
    """dense rounded stone body (icosphere scaled to size, low-frequency lumps), UV by smart project"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=0.5)
    for v in bm.verts:
      c = v.co.copy(); n_ = _nz.noise(c * 2.3 + Vector((SEED, 0, 0))) * rough + _nz.noise(c * 7 + Vector((0, SEED, 0))) * rough * 0.3
      c *= (1 + n_)
      if taper: c.y *= 1 - taper * (c.x + 0.5) ** 1.5 * 0.9; c.z *= 1 - taper * 0.6 * (c.x + 0.5)   # narrows toward +x (tip)
      v.co = Vector((c.x * size[0], c.y * size[1], c.z * size[2]))
      if flat_bottom and v.co.z < -size[2] * (0.5 - flat_bottom): v.co.z = -size[2] * (0.5 - flat_bottom) + (v.co.z + size[2] * (0.5 - flat_bottom)) * 0.15
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.01)
    bpy.ops.object.mode_set(mode='OBJECT')
    for f in me.polygons: f.use_smooth = True
    return o
  def drop(o, z0=0.0):
    bpy.context.view_layer.update(); zmin = min((o.matrix_world @ v.co).z for v in o.data.vertices); o.location.z += z0 - zmin
  def uv_scale(o, k):
    for l in o.data.uv_layers.active.data: l.uv = (l.uv[0] * k, l.uv[1] * k)
  if RECIPE == 'hand_axe':
    # knapped flint biface: a teardrop body, then each flake removal = a big sphere struck from the edge; every vertex
    # inside a sphere is pushed onto its surface, so neighbouring scars meet in sharp ridges like conchoidal fracture
    L = rnd.uniform(0.14, 0.19); Wd = L * rnd.uniform(0.6, 0.68); Th = L * rnd.uniform(0.4, 0.46)
    o = blob('axe', (L, Wd, Th), 6, 0.03, 0.0, taper=0.8)   # real bifaces are pointed teardrops, not eggs
    me = o.data; vs = me.vertices; scar_ = {}; AXE_RIP = float(os.environ.get('AXE_RIP', 0.0016))
    for sgn in (1, -1):
      for k in range(rnd.randint(int(os.environ.get('AXE_N', 110)), int(os.environ.get('AXE_N', 110)) + 12)):
        a_ = rnd.uniform(0, 2 * math.pi); ex = Vector((math.cos(a_) * L * 0.5, math.sin(a_) * Wd * 0.5 * (1 - 0.5 * max(0, math.cos(a_))), 0))
        Rs = L * rnd.uniform(float(os.environ.get('AXE_R0', 0.07)), float(os.environ.get('AXE_R1', 0.2))); d_in = Rs * rnd.uniform(0.55, 0.8)   # broad shallow scars that reach the midline: the whole face is facets
        inward = Vector((-ex.x, -ex.y, 0)).normalized()
        # sphere passes just above the edge and scoops inward: the scar starts at the edge, as a struck flake does
        cen = ex + inward * Rs * rnd.uniform(0.3, 0.6) + Vector((0, 0, sgn * (Rs + Th * rnd.uniform(float(os.environ.get('AXE_Z0', 0.03)), float(os.environ.get('AXE_Z1', 0.12))))))   # scar floor stays above the midplane
        for v in vs:
          d = v.co - cen
          if d.length < Rs and d.z * sgn < 0: v.co = cen + d.normalized() * Rs; scar_[v.index] = (cen, Rs, ex)
    # conchoidal ripples (rework 13 Dec, 'needs real flake scars'): each scar floor carries faint concentric waves
    # spreading from its strike point on the edge, as fractured flint does
    for vi_, (cen, Rs, ex) in scar_.items():
      v = vs[vi_]; d = v.co - cen; r_ = (v.co - ex).length
      v.co = cen + d.normalized() * (Rs + L * AXE_RIP * math.sin(r_ / Rs * 2 * math.pi * 2.6) * min(1.0, r_ / (Rs * 0.3)))
    # edge retouch: many small, steep removals right on the rim make the sinuous, nibbled edge of real bifaces
    # (sheet 10 Dec: our edge was one smooth curve, the photos' edges zigzag)
    for k in range(rnd.randint(70, 90)):
      sgn = rnd.choice((1, -1)); a_ = rnd.uniform(0, 2 * math.pi)
      ex = Vector((math.cos(a_) * L * 0.5, math.sin(a_) * Wd * 0.5 * (1 - 0.5 * max(0, math.cos(a_))), 0))
      Rs = L * rnd.uniform(0.025, 0.06); inward = Vector((-ex.x, -ex.y, 0)).normalized()
      cen = ex + inward * Rs * 0.2 + Vector((0, 0, sgn * Rs * rnd.uniform(0.75, 0.95)))
      for v in vs:
        d = v.co - cen
        if d.length < Rs and d.z * sgn < 0: v.co = cen + d.normalized() * Rs
    me.update()
    if float(os.environ.get('AXE_VOXEL', 0.0005)) > 0:
      # 13 Dec CPU pre-check: pushing every vertex inside a strike sphere onto its surface bunches them, so the ridge
      # between two scars was bridged by long slivers: saw-tooth 'teeth' ~8 mm along every ridge (not decimation: the
      # same at 60k tris). A voxel remesh gives even triangles that follow the ridges; UVs are redone after it.
      rm_ = o.modifiers.new('vox', 'REMESH'); rm_.mode = 'VOXEL'; rm_.voxel_size = float(os.environ.get('AXE_VOXEL', 0.0005)); rm_.adaptivity = 0.0
      bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='vox')
      me = o.data; vs = me.vertices
      bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.01); bpy.ops.object.mode_set(mode='OBJECT')
      for f in me.polygons: f.use_smooth = True
    fl = soften(pbr('flint', 'rock_boulder_dry', '1k'), 0.6, (0.6, 0.5, 0.38)); fl.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.4   # patinated flint: cream-tan, waxy
    cortex = soften(pbr('cortex', 'rock_boulder_dry', '1k'), 0.6, (0.82, 0.76, 0.64))   # weathered cortex: buff, not white (a white cap read as a white patch)
    me.materials.append(fl); me.materials.append(cortex)
    # flint banding + patina (axe1: studio realness -7.25, one flat tan read as cast resin): nodule flint shows soft
    # concentric bands (grey-brown core to honey rim) and darker patina in scar hollows; 4 extra graded flint levels
    BANDS = [(0.56, 0.48, 0.38), (0.64, 0.54, 0.41), (0.52, 0.46, 0.38), (0.67, 0.56, 0.42)]   # subtle: strong bands read as tiger stripes
    for b_ in BANDS:
      m_ = soften(pbr('flintb', 'rock_boulder_dry', '1k'), 0.6, b_); m_.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.32; me.materials.append(m_)   # knapped flint is glassy-waxy
    bo = Vector((rnd.uniform(-0.3, 0.3) * L, rnd.uniform(-0.2, 0.2) * Wd, 0))
    if os.environ.get('AXE_SHADER_BANDS', '1') == '1':
      # 13 Dec CPU pre-check (realness z -7.4): bands and cortex set per FACE baked as saw-tooth edges along the
      # stretched scar triangles. Now ONE flint material whose colour bands + cortex come from a shader on the
      # vertex's original position (attribute, survives the join), so the bake gives soft band edges.
      at_ = me.attributes.new('axe_p', 'FLOAT_VECTOR', 'POINT')
      for v in vs: at_.data[v.index].vector = v.co
      flb = soften(pbr('flintsb', 'rock_boulder_dry', '1k'), float(os.environ.get('AXE_SOFT', 0.3)), (1.25, 1.25, 1.25)); nt = flb.node_tree; N_ = nt.nodes; Lk = nt.links   # the scan's lichen blotches read as mould: low contrast
      bsdf = N_['Principled BSDF']; bsdf.inputs['Roughness'].default_value = float(os.environ.get('AXE_ROUGH', 0.26))   # knapped flint is waxy-glossy: facets catch highlights
      for n_ in N_:
        if n_.type == 'TEX_IMAGE' and n_.image and n_.image.colorspace_settings.name != 'sRGB' and any(l.to_socket.name == 'Roughness' for l in n_.outputs[0].links): nt.links.remove(n_.outputs[0].links[0])   # scan roughness map is rock-dry
      base = bsdf.inputs['Base Color'].links[0].from_socket if bsdf.inputs['Base Color'].links else None
      atn = N_.new('ShaderNodeAttribute'); atn.attribute_name = 'axe_p'
      sub = N_.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = bo
      mul = N_.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = (1 / L, 1 / Wd, 1 / Th)
      ln = N_.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
      Lk.new(atn.outputs['Vector'], sub.inputs[0]); Lk.new(sub.outputs[0], mul.inputs[0]); Lk.new(mul.outputs[0], ln.inputs[0])
      nz = N_.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 12.0; nz.inputs['Detail'].default_value = 3
      Lk.new(atn.outputs['Vector'], nz.inputs['Vector'])
      ph = N_.new('ShaderNodeMath'); ph.operation = 'MULTIPLY_ADD'; ph.inputs[1].default_value = 9.0
      Lk.new(ln.outputs['Value'], ph.inputs[0]); nzc = N_.new('ShaderNodeMath'); nzc.operation = 'MULTIPLY_ADD'; nzc.inputs[1].default_value = 4.0; nzc.inputs[2].default_value = -2.0
      Lk.new(nz.outputs['Fac'], nzc.inputs[0]); Lk.new(nzc.outputs[0], ph.inputs[2])
      sn = N_.new('ShaderNodeMath'); sn.operation = 'SINE'; Lk.new(ph.outputs[0], sn.inputs[0])
      m01 = N_.new('ShaderNodeMath'); m01.operation = 'MULTIPLY_ADD'; m01.inputs[1].default_value = 0.5; m01.inputs[2].default_value = 0.5; Lk.new(sn.outputs[0], m01.inputs[0])
      cr = N_.new('ShaderNodeValToRGB'); E_ = cr.color_ramp; E_.interpolation = 'EASE'
      AB_ = [tuple(float(x) for x in c.split(',')) for c in os.environ.get('AXE_BANDS', '0.42,0.27,0.13;0.56,0.38,0.2;0.47,0.33,0.2;0.62,0.45,0.26').split(';')]   # honey-brown patinated flint (nearest refs), not cream
      E_.elements.new(0.5); E_.elements.new(0.75)   # new() re-sorts the list: set every stop by index afterwards (v8: a default white stop made a bullseye)
      for k_, (pos_, c_) in enumerate([(0.1, AB_[0]), (0.4, AB_[1]), (0.65, AB_[2]), (0.9, AB_[3])]):
        E_.elements[k_].position = pos_
      for k_, (pos_, c_) in enumerate(sorted([(0.1, AB_[0]), (0.4, AB_[1]), (0.65, AB_[2]), (0.9, AB_[3])])):
        E_.elements[k_].color = (c_[0], c_[1], c_[2], 1)
      Lk.new(m01.outputs[0], cr.inputs['Fac'])
      # cortex on the butt: soft-edged by noise, buff
      sx = N_.new('ShaderNodeSeparateXYZ'); Lk.new(atn.outputs['Vector'], sx.inputs[0])
      nz2 = N_.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 60.0; Lk.new(atn.outputs['Vector'], nz2.inputs['Vector'])
      cx = N_.new('ShaderNodeMath'); cx.operation = 'MULTIPLY_ADD'; cx.inputs[1].default_value = 0.04; Lk.new(nz2.outputs['Fac'], cx.inputs[0]); Lk.new(sx.outputs['X'], cx.inputs[2])
      mr = N_.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -L * 0.36; mr.inputs['From Max'].default_value = -L * 0.44
      Lk.new(cx.outputs[0], mr.inputs['Value'])
      def _ms(n_, nm, out=False):   # Mix node: several sockets share a name (float/vector/colour); pick the colour one
        return [x for x in (n_.outputs if out else n_.inputs) if x.name == nm and x.type == 'RGBA'][0]
      mixc = N_.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; _ms(mixc, 'B').default_value = (0.82, 0.76, 0.64, 1)
      Lk.new(mr.outputs['Result'], mixc.inputs['Factor']); Lk.new(cr.outputs['Color'], _ms(mixc, 'A'))
      mm = N_.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1.0
      if base: Lk.new(base, _ms(mm, 'A'))
      else: _ms(mm, 'A').default_value = (1, 1, 1, 1)
      Lk.new(_ms(mixc, 'Result', True), _ms(mm, 'B')); Lk.new(_ms(mm, 'Result', True), bsdf.inputs['Base Color'])
      me.materials.clear(); me.materials.append(flb)
      for f in me.polygons: f.material_index = 0
    for f in (me.polygons if os.environ.get('AXE_SHADER_BANDS', '1') != '1' else []):
      c = f.center; rr = ((c - bo) * Vector((1 / L, 1 / Wd, 1 / Th))).length
      bv = math.sin(rr * 9 + _nz.noise(c * 12 + Vector((SEED, 7, 7))) * 2.0)   # wavy concentric bands (lower-frequency wobble: no speckle)
      f.material_index = 2 + (0 if bv > 0.55 else 1 if bv > 0.0 else 2 if bv > -0.6 else 3)   # 13 Dec: the 8 % random per-face flecks read as blotches
    for f in (me.polygons if os.environ.get('AXE_SHADER_BANDS', '1') != '1' else []):
      c = f.center
      if c.x < -L * 0.38 and _nz.noise(c * 60 + Vector((SEED, 1, 2))) > 0.1: f.material_index = 1   # chalky cortex left on the butt
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(8))   # flake ridges stay crisp, scar floors stay smooth
    except Exception as e: print('SMOOTH_ANGLE_SKIP', repr(e)[:60])
    if os.environ.get('AXE_SHADER_BANDS', '1') != '1': uv_scale(o, 0.35)
    if os.environ.get('AXE_SHADER_BANDS', '1') == '1':
      # shader colour is lost at glTF export (v6: the glb carried only the pale scan): bake it into the albedo on the
      # unscaled smart-project UVs (islands inside 0-1); the scan's 0.35 tiling moves into a Mapping node (glTF
      # KHR_texture_transform for the normal map that stays)
      for n_ in N_:
        if n_.type == 'TEX_IMAGE':
          mp_ = N_.new('ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (0.35, 0.35, 1); uvm_ = N_.new('ShaderNodeUVMap'); uvm_.uv_map = me.uv_layers[0].name
          Lk.new(uvm_.outputs['UV'], mp_.inputs['Vector']); Lk.new(mp_.outputs['Vector'], n_.inputs['Vector'])
      sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
      bim = bpy.data.images.new('axe_albedo', 2048, 2048); bim.colorspace_settings.name = 'sRGB'
      bn = N_.new('ShaderNodeTexImage'); bn.image = bim
      for n_ in N_: n_.select = False
      bn.select = True; N_.active = bn
      sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
      bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
      bpy.ops.object.bake(type='DIFFUSE', margin=8)
      bim.pack()
      Lk.new(bn.outputs['Color'], bsdf.inputs['Base Color'])   # baked colour replaces the procedural chain
      for n_ in [mm, mixc, cr, m01, sn, ph, nzc, nz, ln, mul, sub, nz2, cx, mr, sx, atn]: N_.remove(n_)
      for n_ in list(N_):   # the scan colour image now feeds nothing
        if n_.type == 'TEX_IMAGE' and n_ is not bn and n_.image and n_.image.colorspace_settings.name == 'sRGB' and not n_.outputs['Color'].links: N_.remove(n_)
      info['bake'] = 'albedo 2k (flint bands + cortex)'
    o.rotation_euler = Euler((math.radians(rnd.uniform(-5, 5)), 0, 0)); drop(o, -0.001)
    parts.append(o); info['note'] = 'flake scars procedural (sphere strikes); flint/cortex colour from rock scans'
    info['sources'] += ['dark_rock', 'rock_surface']
  elif RECIPE == 'quern':
    # saddle quern: a slab of rough granite-like stone whose top is worn into a long shallow saddle, the rubbing stone
    # lying in the dip and a little meal around it
    Lq = rnd.uniform(0.55, 0.65); Wq = Lq * rnd.uniform(0.58, 0.68); Hq = rnd.uniform(0.17, 0.22)
    Hq = Hq * float(os.environ.get('QUERN_H', 1.3))                                    # real saddle querns are thick blocks, not discs
    slab = blob('slab', (Lq, Wq, Hq * 0.95), 6, 0.09, flat_bottom=0.15)
    # dressed by splitting: 5-8 flat break faces around the sides (each a plane; vertices beyond it moved onto it)
    for k_ in range(rnd.randint(5, 8)):   # qlab4 11 Dec: 8-12 deep cuts read as a cut box; props24 still read blobby: more, deeper break faces
      a_ = rnd.uniform(0, 2 * math.pi); nrm_ = Vector((math.cos(a_), math.sin(a_), rnd.uniform(-0.3, 0.25))).normalized()
      ext = max(v.co.dot(nrm_) for v in slab.data.vertices); d_ = ext * rnd.uniform(0.8, 0.92)
      for v in slab.data.vertices:
        e_ = v.co.dot(nrm_) - d_
        if e_ > 0: v.co -= nrm_ * e_ * rnd.uniform(0.97, 1.0)
    import bmesh as _bmq
    def _split(o_, n0, n1, k0, k1, rounds):   # dressed/broken stone: flat break faces, then weathered arrises
      for k_ in range(rnd.randint(n0, n1)):
        a_ = rnd.uniform(0, 2 * math.pi); nrm_ = Vector((math.cos(a_), math.sin(a_), rnd.uniform(-0.3, 0.25))).normalized()
        ext = max(v.co.dot(nrm_) for v in o_.data.vertices); d_ = ext * rnd.uniform(k0, k1)
        for v in o_.data.vertices:
          e_ = v.co.dot(nrm_) - d_
          if e_ > 0: v.co -= nrm_ * e_ * rnd.uniform(0.97, 1.0)
      b_ = _bmq.new(); b_.from_mesh(o_.data)
      for _ in range(rounds): _bmq.ops.smooth_vert(b_, verts=b_.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
      b_.to_mesh(o_.data); b_.free()
      for v in o_.data.vertices: v.co += v.normal * (_nz.noise(v.co * 90 + Vector((SEED, 5, 1))) * 0.0022 + _nz.noise(v.co * 25 + Vector((2, SEED, 5))) * 0.003)
    _b = _bmq.new(); _b.from_mesh(slab.data)
    for _ in range(int(os.environ.get('QUERN_ROUND', 4))): _bmq.ops.smooth_vert(_b, verts=_b.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)   # weathered, rounded arrises (qlab4: knife-sharp splits read as cut)
    _b.to_mesh(slab.data); _b.free()
    top = max(v.co.z for v in slab.data.vertices)
    for v in slab.data.vertices:            # worn saddle: deepest in the middle, along the long axis
      u = v.co.x / (Lq / 2); w = v.co.y / (Wq / 2)
      if v.co.z > 0: v.co.z -= Hq * float(os.environ.get('QUERN_DIP', 0.45)) * max(0.0, 1 - u * u * 0.8 - (w / 0.85) ** 2) ** 0.8 * (v.co.z / top)   # era1v23: the 0.38 dip hardly showed from above; real saddles are a clear dish
    # owner 11 Dec: the rock_boulder_dry quern read pale, smooth and blobby beside speckled, lichened real querns.
    # rock_04 = speckled granite-like scan; pitted surface (fine displacement); lichen (mossy_rock scan) on the weathered
    # sides and rim, never on the worn grinding surface; detail is gated now (photo_ref centre_detail)
    for v in slab.data.vertices:
      v.co += v.normal * (_nz.noise(v.co * 90 + Vector((SEED, 3, 1))) * 0.0025 + _nz.noise(v.co * 25 + Vector((1, SEED, 5))) * 0.004)
    stone = grade(pbr('quernstone', os.environ.get('QUERN_STONE', 'rock_04'), '2k'), 0.5, (0.7, 0.67, 0.64))   # qlab7 (0.84) still centre luma z +2.1, contrast +2.8; qlab6: realness matched the boulder control (-3.39 vs -3.42) but centre luma z +1.6: a touch darker
    lich = grade(pbr('quernlichen', 'mossy_rock', '2k'), 0.3, (0.95, 0.97, 0.9))   # props24: rock_04 read yellow, lichen painted-green; real querns are grey-pink granite with pale crusts
    slab.data.materials.append(stone); slab.data.materials.append(lich)
    for f in slab.data.polygons:
      c_ = f.center; u = c_.x / (Lq / 2); w = c_.y / (Wq / 2); worn = c_.z > 0 and (1 - u * u * 0.8 - (w / 0.85) ** 2) > 0.05
      if not worn and _nz.noise(c_ * 9 + Vector((SEED, 7, 2))) + 0.5 * _nz.noise(c_ * 30 + Vector((2, SEED, 9))) > float(os.environ.get('QUERN_LICHEN', 0.7)): f.material_index = 1   # 9 = no lichen (lab)
    uv_scale(slab, 2.2); drop(slab, -0.015)   # granite grain at real size, not a smeared wash
    parts.append(slab); bpy.context.view_layer.update()
    zc = max((v.co.z + slab.location.z for v in slab.data.vertices if abs(v.co.x) < 0.03 and abs(v.co.y) < 0.03 and v.co.z > 0), default=Hq * 0.7)
    if os.environ.get('QUERN_RUBBER', '0') == '1':   # props25: the smooth loaf on top read as a blob; most real quern photos show the base stone alone
      RK_ = float(os.environ.get('QUERN_RUB_K', 1.0))
      rub = blob('rubber', (Wq * 0.92 * RK_, Lq * 0.26 * RK_, 0.075 * RK_), 5, 0.07, flat_bottom=0.2)
      rub.data.materials.append(stone); uv_scale(rub, 1.4); rub.rotation_euler = Euler((0, 0, math.pi / 2 + rnd.uniform(-0.3, 0.3) + float(os.environ.get('QUERN_RUB_TURN', 0.0))))
      rub.location = Vector((float(os.environ.get('QUERN_RUB_X', 0.0)) * Lq + rnd.uniform(-0.03, 0.05), 0, 0)); drop(rub, zc - 0.006); parts.append(rub)
    info['sources'] += [os.environ.get('QUERN_STONE', 'rock_04'), 'mossy_rock']
    def handstone():
      # QUERN_RUB_SCAN=0 (Duet b3, 15 Dec): a loaf handstone made the way real ones were. Earlier loaves (QUERN_RUB_SCAN=
      # empty) were a smooth blob, all sides alike, and its flat-ish bottom never met the dished saddle it ground on.
      #   body : blunt loaf (superellipsoid, rounded ends), one end a little fuller, a slight twist of low lumps
      #   face : the grinding face is cut by the saddle itself: the saddle top is ray-sampled under the stone along its
      #          stroke, fitted with a quadratic, and everything below that surface is worn away -> a smooth face that
      #          fits the saddle curve (convex where the saddle is concave), with a softened arris
      #   peck : the rest is pecked (hammerstone dressing): ~1-2k overlapping 3-6 mm dents, 0.6-1.8 mm deep
      #   fit  : measured, not assumed: face laid in the saddle, gaps ray-cast (HANDSTONE_FIT p50/p90/contact); the same
      #          test on a flat-faced stone of the same size must FAIL (control, printed beside it)
      from mathutils.kdtree import KDTree as _KD
      hr = random.Random(SEED * 131 + 7)   # own stream: the slab, grain and meal stay as in the loaf builds
      Lh = Wq * float(os.environ.get('QUERN_HS_L', 0.62)); Wh = Lh * hr.uniform(0.44, 0.5); Hh = Lh * hr.uniform(0.3, 0.34)
      bv_s = _BV.FromObject(slab, bpy.context.evaluated_depsgraph_get()); Ms_ = slab.matrix_world; Mi_ = Ms_.inverted()
      def sz(x, y):   # saddle top (world z) at world x, y; None off the stone
        h_ = bv_s.ray_cast(Mi_ @ Vector((x, y, 2.0)), Vector((0, 0, -1)), 5.0)
        return None if h_[0] is None else (Ms_ @ h_[0]).z
      # handstone local: x along its length = across the saddle (slab y); y = along the stroke (slab -x): a +90 deg turn
      # the face it wore: the saddle surface under its footprint, relative to the footprint centre, averaged over the
      # stroke (9 positions) on a 25 x 11 grid, one 3x3 smoothing pass (the slab's 1 cm pitting is not in the wear)
      STR_ = [Lq * (k_ / 8 - 0.5) * 0.36 for k_ in range(9)]; NX_, NY_ = 25, 11; EX_ = 1.15
      Gs = np.zeros((NX_, NY_)); Gc = np.zeros((NX_, NY_)); A_, b_ = [], []
      for xs_ in STR_:
        z0_ = sz(xs_, 0.0)
        if z0_ is None: continue
        for i_ in range(NX_):
          for j_ in range(NY_):
            lx = (i_ / (NX_ - 1) - 0.5) * Lh * EX_; ly = (j_ / (NY_ - 1) - 0.5) * Wh * EX_; z_ = sz(xs_ - ly, lx)
            if z_ is not None: Gs[i_, j_] += z_ - z0_; Gc[i_, j_] += 1; A_.append([1, lx, ly, lx * lx, ly * ly, lx * ly]); b_.append(z_ - z0_)
      cf = np.linalg.lstsq(np.array(A_), np.array(b_), rcond=None)[0]; cf[0] = 0.0   # quadratic: reported only, and fills any cell no ray hit
      fq_ = lambda lx, ly: float(cf[1] * lx + cf[2] * ly + cf[3] * lx * lx + cf[4] * ly * ly + cf[5] * lx * ly)
      for i_ in range(NX_):
        for j_ in range(NY_):
          Gs[i_, j_] = Gs[i_, j_] / Gc[i_, j_] if Gc[i_, j_] else fq_((i_ / (NX_ - 1) - 0.5) * Lh * EX_, (j_ / (NY_ - 1) - 0.5) * Wh * EX_)
      Gp = np.pad(Gs, 1, mode='edge'); Gs = sum(Gp[1 + a:NX_ + 1 + a, 1 + b:NY_ + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9.0
      Gs -= Gs[NX_ // 2, NY_ // 2]
      def f_(lx, ly):   # bilinear in the grid, clamped at its edge
        u = min(max((lx / (Lh * EX_) + 0.5) * (NX_ - 1), 0), NX_ - 1.0001); w = min(max((ly / (Wh * EX_) + 0.5) * (NY_ - 1), 0), NY_ - 1.0001)
        i0, j0 = int(u), int(w); a, b = u - i0, w - j0
        return float(Gs[i0, j0] * (1 - a) * (1 - b) + Gs[i0 + 1, j0] * a * (1 - b) + Gs[i0, j0 + 1] * (1 - a) * b + Gs[i0 + 1, j0 + 1] * a * b)
      info['handstone_face'] = {'curv_along_1pm': round(2 * cf[3], 3), 'curv_stroke_1pm': round(2 * cf[4], 3), 'rise_at_ends_mm': round(f_(Lh / 2, 0) * 1000, 1)}
      bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=0.5)
      ph_ = Vector((hr.uniform(0, 50), hr.uniform(0, 50), hr.uniform(0, 50)))
      sp_ = lambda t, e: math.copysign(abs(t) ** e, t)
      for v in bm.verts:
        n = v.co * 2; x, y, z = sp_(n.x, 0.62), sp_(n.y, 0.78), sp_(n.z, 0.85 if n.z > 0 else 0.7)   # blunt rounded ends, domed back
        y *= 1 + 0.07 * x; z *= 1 + 0.1 * x                                                      # one end a little fuller
        c = Vector((x, y, z)); k = 1 + 0.05 * _nz.noise(c * 1.6 + ph_) + 0.015 * _nz.noise(c * 5 + ph_)
        v.co = Vector((x * k * Lh / 2, y * k * Wh / 2, z * k * Hh / 2))
        v.co.z += f_(v.co.x, v.co.y) * float(os.environ.get('QUERN_HS_BOW', 1.0)) * min(1.0, max(0.0, 0.5 - v.co.z / Hh))   # long use bows the underside to the dish; the back stays domed
      zf_ = -Hh / 2 + Hh * float(os.environ.get('QUERN_HS_WEAR', 0.2))   # face level at the centre: the bottom fifth worn off
      # wear = the saddle surface cut through the stone (EXACT boolean with a solid whose top is the face). Clamping each
      # low vertex up onto the face instead folded the curled-under end into a lip (26 flipped faces, read by qa/stack.py
      # as the slab rim sinking 19 mm into the stone)
      cb_ = bmesh.new(); NC_, MC_ = 64, 28; ex_ = (Lh * 0.62, Wh * 0.7)
      top_ = [[cb_.verts.new((ex_[0] * (2 * i / NC_ - 1), ex_[1] * (2 * j / MC_ - 1), zf_ + f_(ex_[0] * (2 * i / NC_ - 1), ex_[1] * (2 * j / MC_ - 1)))) for j in range(MC_ + 1)] for i in range(NC_ + 1)]
      bot_ = [[cb_.verts.new((v.co.x, v.co.y, -Hh * 1.5)) for v in row] for row in top_]
      for i in range(NC_):
        for j in range(MC_):
          cb_.faces.new((top_[i][j], top_[i][j + 1], top_[i + 1][j + 1], top_[i + 1][j])); cb_.faces.new((bot_[i][j], bot_[i + 1][j], bot_[i + 1][j + 1], bot_[i][j + 1]))
      rim_ = [(i, 0) for i in range(NC_)] + [(NC_, j) for j in range(MC_)] + [(i, MC_) for i in range(NC_, 0, -1)] + [(0, j) for j in range(MC_, 0, -1)]
      for k in range(len(rim_)):
        (i0, j0), (i1, j1) = rim_[k], rim_[(k + 1) % len(rim_)]; cb_.faces.new((top_[i1][j1], top_[i0][j0], bot_[i0][j0], bot_[i1][j1]))
      bmesh.ops.recalc_face_normals(cb_, faces=cb_.faces)
      cut_ = bm_obj('hs_cutter', cb_, []); body_ = bm_obj('hs_body', bm, [])
      # even 2.2 mm voxel remesh first: the superellipse map leaves 10+ mm triangles on the long sides, too coarse to carry
      # 3-6 mm dents (they creased into folds there); an even mesh carries them and decimates cleanly
      rm_ = body_.modifiers.new('even', 'REMESH'); rm_.mode = 'VOXEL'; rm_.voxel_size = float(os.environ.get('QUERN_HS_VOX', 0.0022)); rm_.use_smooth_shade = True
      bpy.context.view_layer.objects.active = body_; bpy.ops.object.modifier_apply(modifier='even')
      md_ = body_.modifiers.new('wear', 'BOOLEAN'); md_.operation = 'DIFFERENCE'; md_.object = cut_; md_.solver = 'EXACT'
      bpy.context.view_layer.objects.active = body_; bpy.ops.object.modifier_apply(modifier='wear'); bpy.data.objects.remove(cut_)
      bm = bmesh.new(); bm.from_mesh(body_.data); bpy.data.objects.remove(body_)
      bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.verts.ensure_lookup_table(); bm.normal_update()
      face_ = {v for v in bm.verts if abs(v.co.z - zf_ - f_(v.co.x, v.co.y)) < 0.0003}
      edge_ = {v for v in bm.verts if v not in face_ and v.co.z < zf_ + f_(v.co.x, v.co.y) + 0.006}   # the sides just above the face (boolean rim verts stay: smoothing its slivers folded them)
      for _ in range(int(os.environ.get('QUERN_HS_ARRIS', 2))): bmesh.ops.smooth_vert(bm, verts=list(edge_), factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)   # worn arris, not a saw cut
      bm.normal_update()
      # pecking: dents spread over the back and sides by area, kept 4 mm clear of the face
      fs_ = [f for f in bm.faces if not any(v in face_ for v in f.verts)]; ar_ = np.array([f.calc_area() for f in fs_]); area_ = float(ar_.sum())
      npk = int(area_ / (math.pi * 0.0042 ** 2) * float(os.environ.get('QUERN_HS_PECK', 0.9)))
      kd = _KD(npk); pits = []; cum = np.cumsum(ar_) / area_
      for i_ in range(npk):
        f = fs_[int(np.searchsorted(cum, hr.random()))]; c_ = f.calc_center_median()
        pits.append((hr.uniform(0.003, 0.006), hr.uniform(0.0006, 0.0018))); kd.insert(c_, i_)
      kd.balance()
      for v in bm.verts:
        hgt_ = v.co.z - zf_ - f_(v.co.x, v.co.y)
        if v in face_ or hgt_ < 0.003: continue
        fade_ = min(1.0, (hgt_ - 0.003) / 0.007) ** 2   # pits fade out toward the worn arris (a full dent beside an untouched row folded the rim)
        d_ = 0.0
        for co_, i_, r_ in kd.find_range(v.co, 0.006):
          R_, D_ = pits[i_]
          if r_ < R_: d_ = max(d_, D_ * (1 - (r_ / R_) ** 2) ** 2)
        v.co -= v.normal * d_ * fade_
      worn_ = grade(stone, 0.85, (1.06, 1.05, 1.03)); worn_.name = 'quernstone_worn'   # the worn face: same stone, a shade paler
      for n_ in [n_ for n_ in worn_.node_tree.nodes if n_.type == 'NORMAL_MAP']: worn_.node_tree.nodes.remove(n_)   # and ground smooth: no scan relief
      rub = bm_obj('rubber', bm, [stone, worn_])
      for pl in rub.data.polygons: pl.material_index = 1 if all(rub.data.vertices[i].co.z <= zf_ + f_(*rub.data.vertices[i].co.xy) + 0.0004 for i in pl.vertices) else 0
      exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'cut_uv.py')).read(), globals())
      box_uv(rub, [u.name for u in rub.data.uv_layers] or ['UVMap'], 0.35)   # grain at real size (smart-project islands smeared it along the sides)
      decimate(rub, int(os.environ.get('QUERN_HS_TRIS', 24000)))
      for pl in rub.data.polygons: pl.use_smooth = True
      fb_ = bmesh.new(); fb_.from_mesh(rub.data); bmesh.ops.remove_doubles(fb_, verts=fb_.verts, dist=1e-5); fb_.normal_update()
      folds_ = sum(1 for f in fb_.faces if any(f.normal.dot(g.normal) < -0.3 for e in f.edges for g in e.link_faces if g is not f)); fb_.free()   # flipped neighbours = a folded lip
      # fit check: lay the face in the saddle at mid-stroke, close the gap to first contact, ray-cast the rest
      def fit(pts, xs_=0.0):   # pts: face points in handstone local coords; xs_: where along the stroke it lies
        w_ = [(Vector((xs_ - p_.y, p_.x, 0)), p_.z) for p_ in pts]; s_ = [sz(q_.x, q_.y) for q_, _ in w_]
        g_ = np.array([pz_ - s0 for (q_, pz_), s0 in zip(w_, s_) if s0 is not None]); g_ = g_ - g_.min()   # resting on its first contact
        return {'p50_mm': round(float(np.median(g_)) * 1000, 1), 'p90_mm': round(float(np.percentile(g_, 90)) * 1000, 1), 'within_5mm': round(float((g_ < 0.005).mean()), 2)}
      fp_ = [v.co.copy() for v in rub.data.vertices if v.co.z <= zf_ + f_(v.co.x, v.co.y) + 0.0004]
      fit_ = fit(fp_); ctl_ = fit([Vector((p_.x, p_.y, zf_)) for p_ in fp_])
      fit_['stroke_p90_mm'] = round(float(np.mean([fit(fp_, xs_)['p90_mm'] for xs_ in STR_])), 1); ctl_['stroke_p90_mm'] = round(float(np.mean([fit([Vector((p_.x, p_.y, zf_)) for p_ in fp_], xs_)['p90_mm'] for xs_ in STR_])), 1)
      # tolerance = the saddle's own pitting: a stone rests on the slab's high grains, so no face sits closer than the
      # slab's relief (raw saddle minus its smoothed curve, p95 - p5, under the footprint at mid-stroke) + QUERN_FIT_TOL 3 mm
      rr_ = []
      for i_ in range(NX_):
        for j_ in range(NY_):
          lx = (i_ / (NX_ - 1) - 0.5) * Lh * 0.9; ly = (j_ / (NY_ - 1) - 0.5) * Wh * 0.9; z_ = sz(-ly, lx)
          if z_ is not None: rr_.append(z_ - sz(0.0, 0.0) - f_(lx, ly))
      relief_ = float(np.percentile(rr_, 95) - np.percentile(rr_, 5)); tol_ = relief_ * 1000 + float(os.environ.get('QUERN_FIT_TOL', 3.0))
      for r_ in (fit_, ctl_): r_['verdict'] = 'PASS' if r_['p90_mm'] <= tol_ else 'FAIL'
      fit_['tolerance_mm'] = round(tol_, 1); fit_['saddle_relief_mm'] = round(relief_ * 1000, 1)
      fit_['folded_faces'] = folds_
      if folds_: fit_['verdict'] = 'FAIL'
      info['handstone_fit'] = dict(fit_, flat_control=ctl_, face_pts=len(fp_), size_m=[round(Lh, 3), round(Wh, 3), round(Hh, 3)])
      print('HANDSTONE_FIT', fit_['verdict'], json.dumps(fit_), '| flat-faced control', ctl_['verdict'], json.dumps(ctl_))
      ry_ = rnd.uniform(-0.25, 0.25); ox_ = rnd.uniform(-0.05, 0.05)   # the same two draws as the loaf, so grain and meal land alike
      if os.environ.get('QUERN_RUB_IN', '0') == '1':   # at rest in the saddle, at the far end from the grain, face down in its fit
        xi_ = Lq * 0.2; rub.rotation_euler = Euler((0, 0, math.pi / 2)); rub.location = Vector((xi_, 0, 0)); bpy.context.view_layer.update()
        gap_ = min(((rub.matrix_world @ v.co).z - (sz(*(rub.matrix_world @ v.co).xy) or -9)) for v in rub.data.vertices)
        rub.location.z -= gap_ - 0.0005; bpy.context.view_layer.update()
        # and the other way: slab grains/rim vertices that poke up into the stone between its vertices (stack 'merged')
        bv_r = _BV.FromObject(rub, bpy.context.evaluated_depsgraph_get()); Mr_ = rub.matrix_world; Mri_ = Mr_.inverted(); up_ = 0.0
        for v in slab.data.vertices:
          w = Ms_ @ v.co; h_ = bv_r.ray_cast(Mri_ @ Vector((w.x, w.y, w.z - 0.2)), Mri_.to_3x3() @ Vector((0, 0, 1)), 1.0)
          if h_[0] is not None and (Mr_ @ h_[0]).z < w.z: up_ = max(up_, w.z - (Mr_ @ h_[0]).z)
        rub.location.z += up_ + (0.0005 if up_ else 0.0); info['handstone_in_lift_mm'] = round(up_ * 1000, 1)
      else:   # beside the slab, along its long side, face down, settled by rigid-body physics on its own curved face
        rub.rotation_euler = Euler((0, 0, ry_)); rub.location = Vector((ox_, float(os.environ.get('QUERN_RUB_SIDE', 1)) * (Wq / 2 + Wh / 2 + 0.05), 0))
        bpy.context.view_layer.update(); physics_settle([rub])
        zl_ = min((rub.matrix_world @ v.co).z for v in rub.data.vertices); rub.location.z -= zl_ + 0.003   # 3 mm into the soil
      bpy.context.view_layer.update(); info['sources'].append('handstone (pecked loaf, saddle-fit face)')
      content('rubbing_stone', 'rubbing stone (handstone)', 'tool', ['hold', 'grind'], [rub])
    # what belongs with it (props.json type quern): the rubbing stone lying beside it (props25: a loaf ON the saddle
    # read as a blob; real finds show it beside), a dusting of meal in the worn dip and a little heap of grain on it
    from mathutils.bvhtree import BVHTree as _BV
    if os.environ.get('QUERN_RUBBER', '0') != '1':
      rs_ = os.environ.get('QUERN_RUB_SCAN', 'stone_01')
      if rs_ == '0': handstone()   # Duet b3: the pecked loaf with a saddle-fitted grinding face (below)
      elif rs_:   # 13 Dec CPU field z: loaf in front -8.1, scanned cobble (stone_01, quern stone, lying flat) BEHIND the slab -7.1 (loaf behind -7.3); base alone -4.2. QUERN_RUB_SCAN= (empty) for the loaf
        pool_ = scan(rs_); d_ = lambda o: sorted(dims(o)); s_ = max(pool_, key=lambda o: d_(o)[2] / max(d_(o)[0], 1e-6))
        rub = place(s_, Vector((0, 0, 0)), Euler((0, 0, 0)), Wq * 0.85 / max(dims(s_))); rub.name = 'rubber'
        dd_ = dims(s_); ax_ = min(range(3), key=lambda k: dd_[k])   # lie it flat: smallest extent up, longest along x
        if ax_ != 2: rub.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y' if ax_ == 0 else 'X'))
        if dims(rub)[1] > dims(rub)[0]: rub.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Z'))
        if os.environ.get('QUERN_RUB_SCAN_MAT', '1') == '1':   # the quern's own stone (a handstone is the same hard stone)
          rub.data.materials.clear(); rub.data.materials.append(stone)
          exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'cut_uv.py')).read(), globals()); bpy.context.view_layer.update(); box_uv(rub, [u.name for u in rub.data.uv_layers] or ['UVMap'], 0.35)
        bpy.context.view_layer.update(); rub.rotation_euler = Euler((0, 0, rnd.uniform(-0.25, 0.25)))
        rub.location = Vector((rnd.uniform(-0.05, 0.05), float(os.environ.get('QUERN_RUB_SIDE', 1)) * (Wq / 2 + Lq * 0.12 + 0.05), 0)); drop(rub, -0.004); info['sources'].append(rs_)
        content('rubbing_stone', 'rubbing stone (handstone)', 'tool', ['hold', 'grind'], [rub])
    if os.environ.get('QUERN_RUBBER', '0') != '1' and not os.environ.get('QUERN_RUB_SCAN', 'stone_01'):
      rub = blob('rubber', (Wq * 0.85, Lq * 0.24, 0.07), 5, 0.07, flat_bottom=0.25)
      if os.environ.get('QUERN_RUB_SPLIT', '0') == '1': _split(rub, 4, 6, 0.82, 0.93, 2)   # 13 Dec CPU pre-check: a smooth loaf beside the slab cost the field shot 4 z points (-8.1 vs base alone -4.2); broken-faced handstone -8.3, handstone in the saddle -7.7: no gain, off
      rub.data.materials.append(stone); uv_scale(rub, 1.4); rub.rotation_euler = Euler((0, 0, rnd.uniform(-0.25, 0.25)))
      rub.location = Vector((rnd.uniform(-0.05, 0.05), float(os.environ.get('QUERN_RUB_SIDE', 1)) * (Wq / 2 + Lq * 0.12 + 0.05), 0)); drop(rub, -0.004)
      content('rubbing_stone', 'rubbing stone (handstone)', 'tool', ['hold', 'grind'], [rub])
    bpy.context.view_layer.update(); Ms = slab.matrix_world
    gx = rnd.uniform(-0.3, -0.15) * Lq
    bf_ = bmesh.new(); bf_.from_mesh(slab.data); bf_.transform(Ms); bf_.normal_update(); keep = set()
    for f in bf_.faces:   # meal lies around the grain at the working end, ragged edge (qtest: a dip-wide sheet read as paper)
      c_ = f.calc_center_median(); r_ = math.hypot((c_.x - gx) / 1.6, c_.y)
      if f.normal.z > 0.6 and r_ < 0.06 + 0.03 * _nz.noise(c_ * 40 + Vector((SEED, 1, 7))): keep.add(f)
    bmesh.ops.delete(bf_, geom=[f for f in bf_.faces if f not in keep], context='FACES')
    # Duet job 32: a 1.2 mm sheet of flat cream read as a paper cut-out (hard white edge). Meal is a low drift: ~4 mm
    # deep at the grain, thinning to a film at its ragged edge, wholemeal beige with bran flecks; dust specks beyond it
    rmax_ = 0.09
    bmesh.ops.subdivide_edges(bf_, edges=bf_.edges[:], cuts=3, use_grid_fill=True)   # fine ragged edge, not slab-face steps
    bf_.normal_update(); drop_ = []
    for f in bf_.faces:
      c_ = f.calc_center_median(); r_ = math.hypot((c_.x - gx) / 1.6, c_.y)
      if r_ > 0.042 + 0.02 * _nz.noise(c_ * 45 + Vector((SEED, 2, 2))) + 0.012 * _nz.noise(c_ * 160 + Vector((3, SEED, 3))): drop_.append(f)
    bmesh.ops.delete(bf_, geom=drop_, context='FACES'); bf_.normal_update()
    for v in bf_.verts:
      r_ = math.hypot((v.co.x - gx) / 1.6, v.co.y) / rmax_; v.co += v.normal * (0.0003 + 0.0042 * max(0.0, 1 - r_) ** 1.6)
    uvm_ = bf_.loops.layers.uv.verify()
    for f in bf_.faces:
      for l in f.loops: l[uvm_].uv = ((l.vert.co.x - gx) / 0.25 + 0.5, l.vert.co.y / 0.25 + 0.5)
    mcols_ = [(0.66, 0.59, 0.47), (0.62, 0.55, 0.43), (0.7, 0.63, 0.5), (0.46, 0.34, 0.22)]   # wholemeal + bran
    meal = bm_obj('quern_meal', bf_, [seed_tex('quern_meal', 512, 7000, 4, mcols_, (0.6, 0.53, 0.42), 0.8, 5)])
    meal.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1.0
    bvq = _BV.FromObject(slab, bpy.context.evaluated_depsgraph_get())
    xy = [(gx + rnd.gauss(0, 0.022), rnd.gauss(0, 0.02)) for _ in range(380)]
    gpts = []
    for x_, y_ in xy:   # local ray onto the slab, then a heap: grains stack higher near the heap centre
      h_ = bvq.ray_cast(Ms.inverted() @ Vector((x_, y_, 1.0)), Vector((0, 0, -1)), 5.0)
      if h_[0] is None: continue
      d_ = math.hypot(x_ - gx, y_) / 0.05; gpts.append(((Ms @ h_[0]) + Vector((0, 0, 0.0028 + 0.012 * max(0.0, 1 - d_) ** 1.5)), (0, 0, 1)))
    gcols_ = [(0.55, 0.4, 0.21), (0.5, 0.36, 0.19), (0.6, 0.46, 0.26)]
    grain_ = kernels('quern_grain', gpts, (0.0062, 0.0031, 0.0028), [flat('qgrain%d' % i, c, 0.6, 0.3) for i, c in enumerate(gcols_)], seed=4)
    content('grain', 'wild grain (emmer)', 'food', ['eat', 'cook', 'grind'], [grain_])
    dxy = []   # dust: specks thrown beyond the drift by the rubbing stroke (along the long axis), thinning outward
    while len(dxy) < 900:   # dense at the drift's edge, thinning out: the edge fades instead of ending in a line
      u_ = rnd.uniform(-1, 1); w_ = rnd.uniform(-1, 1); rr2 = math.hypot(u_, w_)
      if rr2 < 1 and rnd.random() < (1 - rr2) ** 2.2: dxy.append((gx + u_ * 0.11 * 1.6, w_ * 0.11))
    dpts = []
    for x_, y_ in dxy:
      h_ = bvq.ray_cast(Ms.inverted() @ Vector((x_, y_, 1.0)), Vector((0, 0, -1)), 5.0)
      if h_[0] is not None and h_[1].z > 0.5: dpts.append(((Ms @ h_[0]) + Vector((0, 0, 0.0004)), (0, 0, 1)))
    dust = kernels('quern_meal_dust', dpts, (0.0024, 0.0019, 0.0007), [flat('meal dust', (0.64, 0.57, 0.45), 1.0, 0.1)], jitter=0.4, seed=6)
    content('meal', 'ground meal', 'food', ['eat', 'cook'], [meal, dust])
  elif RECIPE == 'fire_stones':
    # strike-a-light pair: a flint nodule (chalky cream cortex over most of it, 2-4 conchoidal break faces showing the
    # dark grey-black flint inside) and a smaller weathered pyrite nodule (brassy brown, knobbly cubic crust).
    # tlab1: image-to-3D gave two pale faceted blobs (realness -8.1)
    Lf = rnd.uniform(0.085, 0.11)
    fn = blob('flint', (Lf, Lf * rnd.uniform(0.62, 0.75), Lf * rnd.uniform(0.5, 0.6)), 6, 0.16, flat_bottom=0.1)
    for v in fn.data.vertices:   # fire3: a smooth pillow; real nodules are knobbly, lobed concretions
      c_ = v.co / Lf; v.co *= 1 + 0.32 * max(0.0, _nz.noise(c_ * 4.5 + Vector((SEED, 9, 1)))) + 0.08 * _nz.noise(c_ * 11 + Vector((3, SEED, 4)))
    cuts = []
    for k_ in range(rnd.randint(2, 4)):      # broken faces: plane cut, then a shallow conchoidal scoop (sphere) in it
      a_ = rnd.uniform(0, 2 * math.pi); nrm_ = Vector((math.cos(a_), math.sin(a_), rnd.uniform(-0.1, 0.6))).normalized()
      ext = max(v.co.dot(nrm_) for v in fn.data.vertices); d_ = ext * rnd.uniform(0.6, 0.78); cuts.append((nrm_, d_))
      Rs = Lf * rnd.uniform(0.5, 0.9); cen = nrm_ * (d_ + Rs * 0.93)
      for v in fn.data.vertices:
        e_ = v.co.dot(nrm_) - d_
        if e_ > 0: v.co -= nrm_ * e_
        dd = v.co - cen
        if dd.length < Rs: v.co = cen + dd.normalized() * Rs
    fn.data.update()
    import bmesh as _bm   # fire4: per-face material on the coarse blob gave star-shaped grey patches; cut a clean edge loop
    bm_ = _bm.new(); bm_.from_mesh(fn.data)   # just inside each break plane so the face/cortex border is one smooth line
    for n_, d_ in cuts:
      _bm.ops.bisect_plane(bm_, geom=bm_.verts[:] + bm_.edges[:] + bm_.faces[:], plane_co=n_ * (d_ - 0.0008), plane_no=n_)
    bm_.to_mesh(fn.data); bm_.free(); fn.data.update()
    # broken flint is dark grey-black and glassy (fire3: mid-grey read as paint; fire4: grey 0.5 still read as paint)
    flint_in = soften(pbr('flintcore', 'dark_rock', '1k'), 1.0, (0.2, 0.2, 0.22))
    flint_in.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.38
    cortex = soften(pbr('nodulecrust', 'rock_boulder_dry', '1k'), 0.8, (0.5, 0.47, 0.4))   # fire4: cream cortex read near-white
    fn.data.materials.append(cortex); fn.data.materials.append(flint_in)
    for f in fn.data.polygons:
      if any(f.center.dot(n_) > d_ - 0.0008 for n_, d_ in cuts): f.material_index = 1
    for v in fn.data.vertices:             # pitted cortex (fine), break faces stay glassy-smooth
      if not any(v.co.dot(n_) > d_ - 0.002 for n_, d_ in cuts): v.co += v.normal * _nz.noise(v.co * 260 + Vector((SEED, 2, 3))) * 0.0012
    bpy.context.view_layer.objects.active = fn; bpy.ops.object.select_all(action='DESELECT'); fn.select_set(True)
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(25))   # crisp break edges
    except Exception as e: print('SMOOTH_ANGLE_SKIP', repr(e)[:60])
    uv_scale(fn, 0.3); fn.rotation_euler = Euler((0, 0, rnd.uniform(0, 3.14))); fn.location.x = -Lf * 0.35; drop(fn, -0.002); parts.append(fn)
    Lp = rnd.uniform(0.045, 0.06)
    py = blob('pyrite', (Lp, Lp * 0.85, Lp * 0.72), 5, 0.1, flat_bottom=0.15)
    for v in py.data.vertices:              # knobbly crust of small cubic crystals: quantised bumps
      q = _nz.noise(v.co * 180 + Vector((SEED, 5, 1))); v.co += v.normal * (round(q * 3) / 3) * 0.0028
    pym = grade(soften(pbr('pyrite', 'rusty_metal_02', '1k'), 0.9, (0.42, 0.37, 0.27)), 0.6); b_ = pym.node_tree.nodes['Principled BSDF']
    b_.inputs['Roughness'].default_value = 0.55
    if 'Metallic' in b_.inputs:   # weathered nodules are dull brown-brass, not mirror gold (glb_audit 12 Dec: the rusty_metal scan's
      for l_ in list(b_.inputs['Metallic'].links): pym.node_tree.links.remove(l_)   # metal map was still wired in: metallic 0.97)
      b_.inputs['Metallic'].default_value = 0.0
    py.data.materials.append(pym); uv_scale(py, 0.25)
    py.location = Vector((Lf * 0.2 + Lp * 0.5, rnd.uniform(-0.01, 0.015), 0)); drop(py, -0.002); parts.append(py)
    info['note'] = 'flint nodule with break faces + pyrite nodule, procedural; colour from rock/metal scans'
    info['sources'] += ['rock_boulder_dry', 'dark_rock', 'rusty_metal_02']
elif RECIPE == 'coil_pot':
  # hand-built coil pot (era1v29: the image-to-3D pot read as a smooth pink flower pot): lathe profile with a round
  # base, swelling belly, short neck and slightly everted wavy rim; coil ridges and finger dents in the wall; real wall
  # thickness (inner surface) so it holds water; grit clay scan graded to brown earthenware, fire clouding near the base
  from mathutils import noise as _nz
  if os.environ.get('POT_RAW') == '1':   # 19 Dec: unfired (green) clay: grey-brown, damp sheen, no fire clouds
    for k_, v_ in (('POT_TINT', '0.66,0.62,0.57'), ('POT_SAT', '0.15'), ('POT_CLOUD', '0'), ('POT_MOTTLE', '0.35'), ('POT_ROUGH', '0.5')): os.environ.setdefault(k_, v_)
  Hp = rnd.uniform(0.26, 0.32); Rb = Hp * rnd.uniform(0.5, 0.58); Rn = Rb * rnd.uniform(0.72, 0.8); T = 0.009
  def prof(t):       # radius at height fraction t (0 base .. 1 rim)
    belly = lambda u: Rb * (1 - 0.06 * ((u - 0.45) / 0.2) ** 2)
    if t < 0.12: return belly(0.12) * (0.35 + 0.65 * math.sin(t / 0.12 * math.pi / 2))
    if t < 0.62: return belly(t)
    if t < 0.9: return Rb + (Rn - Rb) * (0.5 - 0.5 * math.cos((t - 0.62) / 0.28 * math.pi))
    return Rn * (1 + 0.35 * ((t - 0.9) / 0.1) ** 1.5 * 0.25)
  if os.environ.get('POT_SHAPE', '2' if os.environ.get('POT_HAND') == '1' else '1') == '2':   # (POT_HAND defaults to it: with the coil relief in the normal map the ledge read sharper still) 14 Dec lab: prof() steps out at t 0.62 (belly 0.957 Rb -> Rb): a moulded ledge; one smooth Catmull-Rom profile
    _K = [(0.0, 0.38), (0.07, 0.72), (0.22, 0.93), (0.45, 1.0), (0.66, 0.94), (0.84, Rn / Rb), (0.93, Rn / Rb * 0.99), (1.0, Rn / Rb * 1.07)]
    def prof(t):
      t = min(max(t, 0.0), 1.0); i = max(k for k in range(len(_K) - 1) if _K[k][0] <= t) if t < 1 else len(_K) - 2
      p0, p1, p2, p3 = _K[max(i - 1, 0)][1], _K[i][1], _K[i + 1][1], _K[min(i + 2, len(_K) - 1)][1]
      u = (t - _K[i][0]) / (_K[i + 1][0] - _K[i][0])
      return Rb * 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
  if os.environ.get('POT_FORM') == 'bowl':   # 19 Dec (game ch4 clay pit): open hand-built bowl, wide and shallow
    Hp = rnd.uniform(0.075, 0.095); Rb = rnd.uniform(0.1, 0.12); Rn = Rb
    _KB = [(0.0, 0.42), (0.12, 0.66), (0.35, 0.86), (0.65, 0.96), (0.9, 1.0), (1.0, 1.01)]
    def prof(t):
      t = min(max(t, 0.0), 1.0); i = max(k for k in range(len(_KB) - 1) if _KB[k][0] <= t) if t < 1 else len(_KB) - 2
      p0, p1, p2, p3 = _KB[max(i - 1, 0)][1], _KB[i][1], _KB[i + 1][1], _KB[min(i + 2, len(_KB) - 1)][1]
      u = (t - _KB[i][0]) / (_KB[i + 1][0] - _KB[i][0])
      return Rb * 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
  NR, NS = 64, 96; LOBES = rnd.choice((3, 4, 5))
  HAND = os.environ.get('POT_HAND', '0') == '1'; BAKE_ = os.environ.get('POT_BAKE', '1') == '1'; pot_hi_bm = None
  if HAND:
    # POT_HAND=1 (b3 15 Dec): the lathe pot reads as thrown on a wheel: dead round, plumb, a knife-edge rim, a round
    # bottom. Hand-built pots are none of those: a 1-2 % squeeze (two- and three-lobed, drifting up the coils, as each
    # coil was pinched on at a different turn), ~1 deg lean, a thicker rounded rim pressed with fingertips, a base
    # flattened on the ground it was built on, and slight steps where the coils were smoothed together.
    # Macro shape is geometry (it survives the LOD decimation); coil steps and finger dents are a high-poly copy baked
    # into a tangent normal map on the 'bake' UV (at TRIS 6000 the decimated wall cannot hold 0.5-1 mm steps).
    hr = random.Random(SEED * 131 + 7)   # own stream: the shared rnd draws (size, lobes, soot dither) stay as without POT_HAND
    E2, E3 = hr.uniform(0.0045, 0.0062), hr.uniform(0.0012, 0.002); P2, P3 = hr.uniform(0, math.pi), hr.uniform(0, 2.1)
    LEAN = math.radians(float(os.environ.get('POT_LEAN', hr.uniform(0.8, 1.2)))); LDIR = hr.uniform(0, 2 * math.pi)
    SX, SY = math.tan(LEAN) * math.cos(LDIR), math.tan(LEAN) * math.sin(LDIR)   # lean = shear about the base (the base stays flat on the ground)
    def oor(a, t): return 1 + E2 * math.cos(2 * (a - P2 - 0.5 * t)) + E3 * math.cos(3 * (a - P3 + 0.3 * t))
    def sstep(e0, e1, x): x = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return x * x * (3 - 2 * x)
    TBF = 0.14; prof_w = prof
    def prof(t):   # base pressed flat: footprint ~62 % of the lower body, a soft heel up into the old profile
      if t >= TBF: return prof_w(t)
      r1 = prof_w(TBF); rf = 0.62 * r1; return rf + (r1 - rf) * math.sin(max(0.0, t) / TBF * math.pi / 2)
    RIMK = float(os.environ.get('POT_RIM', 0.4)); BEAD = 0.0015
    def wall(t): return T * (1 + RIMK * sstep(0.84, 1.0, t))   # 9 mm wall thickening to ~12.6 mm (+1.5 mm outer bead) at the rim
    TBASE = T * 1.25   # base slab
    zc = [0.018]
    while zc[-1] < Hp: zc.append(zc[-1] + hr.uniform(0.011, 0.016))   # coil tops, 11-16 mm coils
    dk = [hr.uniform(-1, 1) * 0.00055 for _ in zc]                    # each coil a touch fatter or thinner: the steps
    _wob = {}
    def wob(ns):
      if ns not in _wob: _wob[ns] = [[zc[c] + 0.0025 * _nz.noise(Vector((math.cos(2 * math.pi * k / ns) * 1.5, math.sin(2 * math.pi * k / ns) * 1.5, c * 1.7 + SEED))) for c in range(len(zc))] for k in range(ns)]
      return _wob[ns]
    def coilr(k, ns, z):   # radial offset of the wall from the coils at column k (coil joins wander +-2.5 mm round the pot)
      w = wob(ns)[k]; c = 0
      while c + 1 < len(w) and w[c + 1] <= z: c += 1
      if z < w[0]: return 0.0
      z1 = w[c + 1] if c + 1 < len(w) else w[c] + 0.014; u = (z - w[c]) / max(1e-6, z1 - w[c])
      d = dk[c - 1] + (dk[c] - dk[c - 1]) * sstep(0, 0.2, u) if c > 0 else dk[c]
      return d + 0.0003 * math.sin(math.pi * u) - 0.0003 * (math.exp(-(u / 0.07) ** 2) + math.exp(-((1 - u) / 0.07) ** 2))
    RR_ = prof(1.0); presses = []; arc_ = hr.uniform(0, 0.02)
    while arc_ < 2 * math.pi * RR_ - 0.018: presses.append((arc_ / RR_, hr.uniform(0.0016, 0.0026), hr.uniform(0.0048, 0.0065))); arc_ += hr.uniform(0.019, 0.027)
    def press(a):   # fingertip presses along the rim, 19-27 mm apart, 1.6-2.6 mm deep (first try 1.1-2 mm read as a soft wobble)
      s = 0.0
      for ac, dp, wd in presses:
        d = (a - ac + math.pi) % (2 * math.pi) - math.pi; s += dp * math.exp(-(d * RR_ / wd) ** 2)
      return s
    RL_ = float(os.environ.get('POT_RELIEF', 1.0)); WAV_ = float(os.environ.get('POT_WAV', 0.004))
    def place_(a, r, z, t): q = oor(a, t); return (math.cos(a) * r * q + SX * z, math.sin(a) * r * q + SY * z, z)
    def hand_mesh(nr, ns, fine):
      b_ = bmesh.new(); ul_ = b_.loops.layers.uv.new('UVMap'); prs = [press(2 * math.pi * k / ns) for k in range(ns)]
      def ring(t, inner):
        z = t * Hp; out = []
        for k in range(ns):
          a = 2 * math.pi * k / ns; c = Vector((math.cos(a), math.sin(a), 0))
          lump = 0.004 * _nz.noise(Vector((math.cos(a) * 2.5, math.sin(a) * 2.5, t * 3 + SEED)))
          wav = WAV_ * math.sin(a * LOBES + SEED) * max(0.0, (t - 0.9) / 0.1); fade = 1 - sstep(0.86, 0.95, t)
          if fine: fade *= 0.3 + 0.7 * sstep(-0.35, 0.35, _nz.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, t * 2.5 + SEED + 11))))   # smoothed harder in patches: even rings all round read as a stack of hoops
          if inner: r = prof(t) - wall(t) + RL_ * (lump + (0.4 * coilr(k, ns, z) * fade if fine else 0.0))
          else:
            dent = -0.003 * max(0.0, _nz.noise(Vector((a * 4, t * 14, SEED))) - 0.15) * (1 - sstep(0.9, 0.98, t))
            r = prof(t) + BEAD * sstep(0.88, 1.0, t) - 0.6 * prs[k] * math.exp(-((t - 0.965) / 0.02) ** 2) + RL_ * (lump + ((coilr(k, ns, z) * fade + dent) if fine else 0.0))
          out.append(b_.verts.new(place_(a, r, z + wav, t)))
        return out
      def lip(phi):   # rounded rim top across the wall; fingertip presses sink the crest and squeeze clay outward
        out = []
        for k in range(ns):
          a = 2 * math.pi * k / ns; lump = RL_ * 0.004 * _nz.noise(Vector((math.cos(a) * 2.5, math.sin(a) * 2.5, 3 + SEED)))
          ro = prof(1.0) + BEAD + lump - 0.6 * prs[k] * math.exp(-(0.035 / 0.02) ** 2); ri = prof(1.0) - wall(1.0) + lump
          cm, w = (ro + ri) / 2, (ro - ri) / 2; s_, c_ = math.sin(phi), math.cos(phi)
          r = cm + w * c_ + 0.35 * prs[k] * max(0.0, c_); z = Hp + WAV_ * math.sin(a * LOBES + SEED) + 0.6 * w * s_ - prs[k] * s_ * s_
          out.append(b_.verts.new(place_(a, r, z, 1.0)))
        return out
      to = [i / nr for i in range(nr + 1)]; ti = [TBASE / Hp + (1 - TBASE / Hp) * i / nr for i in range(nr + 1)]
      rows = [ring(t, False) for t in to] + [lip(math.radians(p_)) for p_ in (25, 55, 90, 125, 155)] + [ring(t, True) for t in ti[::-1]]
      # one strip outside -> over the lip -> down the inside; v = arc length along the wall (no squeeze on the lip)
      vv = [[0.0] * ns]
      for i in range(1, len(rows)): vv.append([vv[-1][k] + (rows[i][k].co - rows[i - 1][k].co).length for k in range(ns)])
      for i in range(len(rows) - 1):
        for k in range(ns):
          k1 = (k + 1) % ns; f = b_.faces.new((rows[i][k], rows[i][k1], rows[i + 1][k1], rows[i + 1][k]))
          a0_ = 2 * math.pi * k / ns
          for l, (ii, kk) in zip(f.loops, ((i, k), (i, k1), (i + 1, k1), (i + 1, k))):
            a_ = 2 * math.pi * kk / ns
            if a_ < a0_ - math.pi: a_ += 2 * math.pi   # the face that crosses 0 keeps one continuous span (uvstretch)
            l[ul_].uv = (a_ * Rb / 0.35, vv[ii][kk] / 0.35)
      c0 = b_.verts.new((0, 0, 0.0008)); c1 = b_.verts.new((SX * TBASE, SY * TBASE, TBASE))   # base dished 0.8 mm: it sits on its rim of the footprint, as a base pressed on uneven ground does
      for k in range(ns):
        k1 = (k + 1) % ns
        for f in (b_.faces.new((c0, rows[0][k1], rows[0][k])), b_.faces.new((c1, rows[-1][k], rows[-1][k1]))):
          for l in f.loops: l[ul_].uv = (l.vert.co.x / 0.35, l.vert.co.y / 0.35)
      b_.normal_update(); return b_, ul_, rows   # no remove_doubles: rows stay valid for the measures (the strip shares no duplicate verts)
    NRL, NSL = int(os.environ.get('POT_NR', 72)), int(os.environ.get('POT_NS', 128))
    bm, uvl, HROWS_ = hand_mesh(NRL, NSL, not BAKE_)   # baked: fine relief goes in the normal map, not the low mesh
    if BAKE_: pot_hi_bm = hand_mesh(int(os.environ.get('POT_NR_HI', 170)), int(os.environ.get('POT_NS_HI', 320)), True)[0]
    # measured: squeeze (max/min diameter of the belly ring, lumps included), lean (shear), rim, footprint
    pb_ = [v.co - Vector((SX * v.co.z, SY * v.co.z, 0)) for v in HROWS_[round(0.45 * NRL)]]; h_ = len(pb_) // 2
    dia_ = [(pb_[k].xy - pb_[k + h_].xy).length for k in range(h_)]
    info['hand'] = {'out_of_round_pct': round(100 * (max(dia_) / min(dia_) - 1), 2) if dia_ else None, 'squeeze_pct': round(200 * (E2 + E3), 2),
                    'lean_deg': round(math.degrees(LEAN), 2), 'rim_mm': round(1000 * (wall(1.0) + BEAD), 1), 'footprint_mm': round(2000 * 0.62 * prof_w(TBF), 0),
                    'coils': len(zc), 'coil_step_mm': round(1000 * max(abs(dk[i + 1] - dk[i]) for i in range(len(dk) - 1)), 2), 'rim_presses': len(presses), 'normal_map': BAKE_}
  else:
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    def ring(t, inner):
      z = t * Hp; r0 = prof(t) - (T if inner else 0)
      out = []
      for k in range(NS):
        a = 2 * math.pi * k / NS; c = Vector((math.cos(a), math.sin(a), 0))
        coil = 0.0011 * math.sin(t * Hp / 0.011 * 2 * math.pi + _nz.noise(c * 3 + Vector((SEED, 0, 0))) * 2)   # ~11 mm coils smoothed over
        dent = -0.003 * max(0.0, _nz.noise(Vector((a * 4, t * 14, SEED))) - 0.15)                                 # finger pinches
        lump = 0.004 * _nz.noise(Vector((math.cos(a) * 2.5, math.sin(a) * 2.5, t * 3 + SEED)))
        wav = float(os.environ.get('POT_WAV', 0.004)) * math.sin(a * LOBES + SEED) * max(0.0, (t - 0.9) / 0.1)                       # wavy rim
        RL_ = float(os.environ.get('POT_RELIEF', 1.0)); r = r0 + ((0 if inner else coil + dent) + lump) * RL_   # 14 Dec lab: lumps/dents read as plasticine?
        out.append(bm.verts.new((c.x * r, c.y * r, z + wav + (0.0 if t > 0 else 0))))
      return out
    ts = [i / NR for i in range(NR + 1)]
    outer = [ring(t, False) for t in ts]; inner = [ring(t, True) for t in ts[1:]]
    if os.environ.get('POT_FORM') == 'bowl':   # shallow bowl: the inner wall starts AT the floor height (a cone floor from the first ring read as a hole)
      t0_ = T * 1.2 / Hp; inner = [ring(t0_ + (1 - t0_) * i / NR, True) for i in range(NR + 1)]
    def strip(rows, flip, mi, u0):
      for i in range(len(rows) - 1):
        for k in range(NS):
          q = (rows[i][k], rows[i][(k + 1) % NS], rows[i + 1][(k + 1) % NS], rows[i + 1][k])
          f = bm.faces.new(q[::-1] if flip else q); f.material_index = mi
          a0_ = math.atan2(q[0].co.y, q[0].co.x)   # unwrap: the face that crosses +-pi took a full-turn UV span (uvstretch 4.5%, x60)
          for l in f.loops:
            v = l.vert.co; a_ = math.atan2(v.y, v.x)
            if a_ < a0_ - math.pi: a_ += 2 * math.pi
            elif a_ > a0_ + math.pi: a_ -= 2 * math.pi
            l[uvl].uv = (a_ * Rb / 0.35 + u0, v.z / 0.35)
    strip(outer, False, 0, 0); strip(inner, True, 0, 0.5)
    rim = bm.faces.new; 
    for k in range(NS):   # rim top joins outer and inner last rows
      f = bm.faces.new((outer[-1][k], outer[-1][(k + 1) % NS], inner[-1][(k + 1) % NS], inner[-1][k])[::-1])
      for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.35, l.vert.co.y / 0.35)
    c0 = bm.verts.new((0, 0, 0)); c1 = bm.verts.new((0, 0, T * 1.2))   # closed base outside and inside
    for k in range(NS):
      f = bm.faces.new((c0, outer[0][(k + 1) % NS], outer[0][k]))
      for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.35, l.vert.co.y / 0.35)
      f = bm.faces.new((c1, inner[0][k], inner[0][(k + 1) % NS]))
      for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.35, l.vert.co.y / 0.35)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.normal_update()
  PS_ = float(os.environ.get('POT_SAT', 0.45 if os.environ.get('POT_BAKE', '1') != '1' else 0.3)); PT_ = tuple(float(x) for x in os.environ.get('POT_TINT', '0.66,0.53,0.42' if os.environ.get('POT_BAKE', '1') != '1' else '0.95,0.82,0.72').split(','))   # baked: clouds + mottle darken it, start lighter (bk1 studio near black)
  clay = grade(pbr('pot_clay', os.environ.get('POT_CLAY', 'clay_plaster'), '2k'), PS_, PT_)   # coarse brown earthenware
  c0_, c1_ = PT_, tuple(float(x) for x in os.environ.get('POT_SOOT', '0.36,0.31,0.27').split(','))   # clay -> fire-cloud soot, 6 steps (3 hard bands read as painted blocks, pot1)
  NSOOT = 6; pmats = [clay] + [grade(pbr('pot_cloud%d' % i, os.environ.get('POT_CLAY', 'clay_plaster'), '2k'), PS_ - 0.1 * i / NSOOT, tuple(a + (b - a) * i / NSOOT for a, b in zip(c0_, c1_))) for i in range(1, NSOOT + 1)]
  for m_ in pmats: m_.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = float(os.environ.get('POT_ROUGH', 0.85))
  for f in bm.faces:
    c_ = f.calc_center_median(); t = c_.z / Hp
    if HAND: c_ = c_ - Vector((SX * c_.z, SY * c_.z, 0))   # judge outside/inside about the leaning axis
    rr = c_.xy.length
    if rr > prof(min(1, max(0, t))) - T * 0.5 and True:
      sv = _nz.noise(c_ * 6 + Vector((SEED, 4, 4))) + 0.15 * _nz.noise(c_ * 40 + Vector((4, SEED, 1))) + 0.9 * (0.45 - t)
      f.material_index = max(0, min(NSOOT, int((sv - 0.05) / 0.5 * NSOOT + rnd.random() * 0.9)))   # dithered soft edge
  me = bpy.data.meshes.new('pot'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('pot', me); sc.collection.objects.link(o)
  for m_ in pmats: me.materials.append(m_)
  for f in me.polygons: f.use_smooth = True
  if os.environ.get('POT_BAKE', '1') == '1':
    # 13 Dec CPU pre-check: the pot read as smooth plasticine (field z -9.0; the real planter scan's clay on OUR shape
    # -3.9, a busy tile texture -5.2, three other plain clays -9). Bonfired pots are mottled: buff-orange to brown
    # patches, dark-grey fire clouds with soft edges, pale grit specks. Per-face soot steps made faceted blotches.
    # One material: clay scan x mottle x fire clouds + grit (object space), baked into a 2k albedo on a packed UV.
    for f in me.polygons: f.material_index = 0
    me.materials.clear(); me.materials.append(clay); clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = float(os.environ.get('POT_ROUGH', 0.85))
    nt = clay.node_tree; N_ = nt.nodes; Lk = nt.links; bsdf = N_['Principled BSDF']
    PA_ = os.environ.get('POT_ALB', '')   # lab 13 Dec: planter scan albedo as the bake base -8.8 (bk8 -6.4): off. Smaller in frame (FILL 0.6/0.45) also worse (-9.9/-8.7)
    if PA_:
      im_ = bpy.data.images.load(PA_)
      for n_ in N_:
        if n_.type == 'TEX_IMAGE' and n_.image and n_.image.colorspace_settings.name == 'sRGB': n_.image = im_
    base = bsdf.inputs['Base Color'].links[0].from_socket if bsdf.inputs['Base Color'].links else None
    tc = N_.new('ShaderNodeTexCoord')
    def _ms(n_, nm, out=False): return [x for x in (n_.outputs if out else n_.inputs) if x.name == nm and x.type == 'RGBA'][0]
    def ramp(fac, stops):
      cr = N_.new('ShaderNodeValToRGB'); E_ = cr.color_ramp; E_.interpolation = 'EASE'
      while len(E_.elements) < len(stops): E_.elements.new(0.5)
      for k_, (p_, c_) in enumerate(stops): E_.elements[k_].position = p_
      for k_, (p_, c_) in enumerate(stops): E_.elements[k_].color = (c_[0], c_[1], c_[2], 1)
      Lk.new(fac, cr.inputs['Fac']); return cr.outputs['Color']
    def noise(scale, det, rough=0.5, off=0.0):
      n_ = N_.new('ShaderNodeTexNoise'); n_.inputs['Scale'].default_value = scale; n_.inputs['Detail'].default_value = det; n_.inputs['Roughness'].default_value = rough
      if 'W' in n_.inputs: n_.noise_dimensions = '4D'; n_.inputs['W'].default_value = SEED * 1.7 + off
      Lk.new(tc.outputs['Object'], n_.inputs['Vector']); return n_.outputs['Fac']
    def mul(a, b):
      m_ = N_.new('ShaderNodeMix'); m_.data_type = 'RGBA'; m_.blend_type = 'MULTIPLY'; m_.inputs['Factor'].default_value = 1.0
      Lk.new(a, _ms(m_, 'A')) if not isinstance(a, tuple) else setattr(_ms(m_, 'A'), 'default_value', a); Lk.new(b, _ms(m_, 'B')); return _ms(m_, 'Result', True)
    MOT = float(os.environ.get("POT_MOTTLE", 1.5)); CL = float(os.environ.get("POT_CLOUD", 1.0))   # bk6 -5.7 (bk3 1.0: -6.3; orange clay colourfulness z +4)
    # noise Fac sits in ~0.35-0.65: stops are tight around 0.5 or the patches vanish (bk1: mottle invisible)
    mot = ramp(noise(5.0, 4, 0.55), [(0.4, (1.12, 0.98 - 0.1 * MOT, 0.82 - 0.1 * MOT)), (0.5, (1.0, 1.0, 1.0)), (0.6, (1 - 0.35 * MOT, 1 - 0.37 * MOT, 1 - 0.35 * MOT))])
    cld = ramp(noise(3.2, 3, 0.6, 5.0), [(0.53, (1, 1, 1)), (0.57, (1 - 0.5 * CL, 1 - 0.52 * CL, 1 - 0.53 * CL)), (0.63, (1 - 0.8 * CL, 1 - 0.8 * CL, 1 - 0.8 * CL))])
    vo = N_.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = float(os.environ.get('POT_GRIT_SCALE', 260)); Lk.new(tc.outputs['Object'], vo.inputs['Vector'])
    grit = ramp(vo.outputs['Distance'], [(0.0, (1.5, 1.42, 1.3)), (0.12, (1, 1, 1))])
    col = mul(base if base else (0.6, 0.45, 0.33, 1), mot); col = mul(col, cld); col = mul(col, grit)
    BAND = float(os.environ.get('POT_BAND', 1.0)); FINE = float(os.environ.get('POT_FINE', 0.0))
    if BAND > 0:   # 13 Dec CPU field z: bk6 -5.7 -> bands -5.5 (+ fine grain POT_FINE=1: -7.1, off); the real planter scan reads by horizontal smoothing/coil bands; ours was blank between relief rings
      wv = N_.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = float(os.environ.get('POT_BAND_SCALE', 9.0))
      wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 4.0; Lk.new(tc.outputs['Object'], wv.inputs['Vector'])
      col = mul(col, ramp(wv.outputs['Fac'], [(0.3, (1 - 0.12 * BAND, 1 - 0.13 * BAND, 1 - 0.14 * BAND)), (0.7, (1 + 0.06 * BAND, 1 + 0.05 * BAND, 1 + 0.04 * BAND))]))
    if FINE > 0:   # fine multi-scale clay grain (bk6 looked blurred next to the scan)
      col = mul(col, ramp(noise(70.0, 8, 0.7, 9.0), [(0.4, (1 - 0.15 * FINE,) * 3), (0.6, (1 + 0.08 * FINE,) * 3)]))
    Lk.new(col, bsdf.inputs['Base Color'])
    # bake onto a packed copy of the UVs (the lathe UVs tile the scan past 0-1; the scan keeps the old layer)
    uv0 = me.uv_layers[0].name; ub = me.uv_layers.new(name='bake'); me.uv_layers.active = ub
    for n_ in N_:
      if n_.type == 'TEX_IMAGE':
        uvm_ = N_.new('ShaderNodeUVMap'); uvm_.uv_map = uv0; Lk.new(uvm_.outputs['UV'], n_.inputs['Vector'])
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.004)
    bpy.ops.uv.pack_islands(margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
    bim = bpy.data.images.new('pot_albedo', 2048, 2048); bim.colorspace_settings.name = 'sRGB'
    bn = N_.new('ShaderNodeTexImage'); bn.image = bim; ubn = N_.new('ShaderNodeUVMap'); ubn.uv_map = 'bake'; Lk.new(ubn.outputs['UV'], bn.inputs['Vector'])
    for n_ in N_: n_.select = False
    bn.select = True; N_.active = bn
    sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE', margin=8); bim.pack()
    Lk.new(bn.outputs['Color'], bsdf.inputs['Base Color'])
    for n_ in list(N_):
      if n_.type in ('TEX_NOISE', 'TEX_VORONOI', 'VALTORGB', 'MIX', 'TEX_COORD'): N_.remove(n_)
    for n_ in list(N_):
      if n_.type == 'TEX_IMAGE' and n_ is not bn and n_.image and n_.image.colorspace_settings.name == 'sRGB' and not n_.outputs['Color'].links: N_.remove(n_)
    info['bake'] = 'albedo 2k (fired clay mottle + fire clouds + grit)'
    if pot_hi_bm is not None:   # POT_HAND: coil steps + finger dents from the high-poly copy -> tangent normal map on 'bake'
      mh_ = bpy.data.meshes.new('pot_hi'); pot_hi_bm.to_mesh(mh_); pot_hi_bm.free(); hi_ = bpy.data.objects.new('pot_hi', mh_); sc.collection.objects.link(hi_)
      for f in mh_.polygons: f.use_smooth = True
      nim = bpy.data.images.new('pot_normal', 2048, 2048); nim.colorspace_settings.name = 'Non-Color'
      nb = N_.new('ShaderNodeTexImage'); nb.image = nim; ubn2 = N_.new('ShaderNodeUVMap'); ubn2.uv_map = 'bake'; Lk.new(ubn2.outputs['UV'], nb.inputs['Vector'])
      for n_ in N_: n_.select = False
      nb.select = True; N_.active = nb
      bpy.ops.object.select_all(action='DESELECT'); hi_.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
      bk_ = sc.render.bake; bk_.use_selected_to_active = True; bk_.cage_extrusion = 0.003; bk_.max_ray_distance = 0.008; bk_.normal_space = 'TANGENT'
      bpy.ops.object.bake(type='NORMAL', margin=8); nim.pack(); bk_.use_selected_to_active = False
      nmap = N_.new('ShaderNodeNormalMap'); nmap.uv_map = 'bake'; Lk.new(nb.outputs['Color'], nmap.inputs['Color']); Lk.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
      nf_ = len(mh_.polygons); bpy.data.objects.remove(hi_); bpy.data.meshes.remove(mh_); info['bake'] += ' + normal 2k (coil steps, finger dents, from a %d-face copy)' % nf_
  parts.append(o); info['note'] = 'coil pot lathe + coil/finger relief, inner wall, fire clouding; colour from clay scan'
  # stored wild grain (props.json type pot): a grain fill to ~75 % of the height (55 % hid under the shoulder in shots), 1.5 mm clear of the bumpy inner
  # wall (same lump field as the wall), its top a low heap with a grain image, loose 3D kernels on the heap
  def r_in(a, z):
    t = z / Hp; r_ = prof(t) - (wall(t) if HAND else T) + 0.004 * _nz.noise(Vector((math.cos(a) * 2.5, math.sin(a) * 2.5, t * 3 + SEED))) - 0.0015
    return r_ * oor(a, t) - 0.0006 if HAND else r_   # POT_HAND: same squeeze as the wall, 0.6 mm more clear of the coil steps (the fill is sheared with the pot below)
  if float(os.environ.get('POT_FILL', 0.75)) > 0:   # POT_FILL=0: an empty bowl (clay pit)
    zf = Hp * float(os.environ.get('POT_FILL', 0.75))
    gcols = [(0.55, 0.4, 0.21), (0.5, 0.36, 0.19), (0.6, 0.46, 0.26), (0.46, 0.33, 0.2)]   # emmer/einkorn: golden-tan, some darker
    gm = seed_tex('pot_grain', 1024, 9000, 22, gcols, (0.3, 0.22, 0.13), 0.45, 1)
    fill = lathe_fill('pot_grain_fill', r_in, (TBASE if HAND else T * 1.2) + 0.0015, zf, [gm], dome=0.012)
    if HAND: fill.data.transform(Matrix(((1, 0, SX, 0), (0, 1, SY, 0), (0, 0, 1, 0), (0, 0, 0, 1)))); fill.data.update()   # lean with the pot
    from mathutils.bvhtree import BVHTree as _BV
    bvf = _BV.FromObject(fill, bpy.context.evaluated_depsgraph_get()); rr_ = r_in(0, zf) * 0.85
    xy = [(math.cos(a_) * rr_ * math.sqrt(q_), math.sin(a_) * rr_ * math.sqrt(q_)) for a_, q_ in [(rnd.uniform(0, 6.283), rnd.random()) for _ in range(220)]]
    kern = kernels('pot_grain_kernels', surface_pts(bvf, xy, Hp * 2, 0.0016), (0.0062, 0.0031, 0.0028), [flat('grain%d' % i, c, 0.6, 0.35) for i, c in enumerate(gcols)], seed=1)
    content('grain', 'wild grain (emmer)', 'food', ['eat', 'cook', 'grind'], [fill, kern], volume_l=volume_l(fill), fill=round(zf / Hp, 2))
  info['sources'] += [os.environ.get('POT_CLAY', 'clay_plaster')]
elif RECIPE == 'water_skin':
  # goatskin water bag (era1v29 image-to-3D: a round orange-blue blob): bulging hide body lying on its side, two
  # tied-off leg stumps, a neck gathered and bound with cord, seams; brown_leather scan graded to old oiled hide
  from mathutils import noise as _nz
  SKIN_FOLD = float(os.environ.get('SKIN_FOLD', 0.5)); SKIN_UV = float(os.environ.get('SKIN_UV', 3.2))   # 1.0 crumpled it into bark/rock on CPU
  L_ = rnd.uniform(0.42, 0.5); W_ = L_ * 0.66; H_ = L_ * 0.34   # pot2: a round smooth hippo; real skins are pear-shaped, slumped, creased
  bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=80, radius=0.5)
  for v in bm.verts:
    c = v.co.copy(); x = c.x
    sag = 1 + 0.12 * max(0.0, -c.z * 2) ** 2 - 0.1 * max(0.0, c.z * 2)       # full of water: spreads where it lies, slumps on top                       # full of water: flattens where it lies
    neck = 1 - 0.55 * max(0.0, (x - 0.32) / 0.18) ** 1.5           # gathers to the neck at +x
    c.y *= sag * neck; c.z *= neck
    c *= 1 + 0.07 * _nz.noise(c * 4 + Vector((SEED, 0, 0))) + 0.03 * _nz.noise(c * 14 + Vector((0, SEED, 0))) + 0.012 * _nz.noise(c * 45 + Vector((SEED, SEED, 0))) + 0.03 * max(0.0, x - 0.15) * math.sin(math.atan2(c.z, c.y) * 9 + _nz.noise(c * 6) * 3)   # creases; radial folds where the neck gathers   # creases and stretch
    c.y *= 1 + 0.35 * max(0.0, -x - 0.05)                           # pear: the full end spreads wide, the neck end narrows
    rid = 1 - abs(_nz.noise(Vector((c.x * 3.5, c.y * 9, c.z * 9)) + Vector((SEED, 5, 5))))   # ridged noise = soft folds across the bag
    rid2 = 1 - abs(_nz.noise(Vector((c.x * 8, c.y * 20, c.z * 20)) + Vector((5, SEED, 5))))
    # owner 13 Dec (rework): 'smooth bloated blob'. Real goatskins show deep slack folds, wrinkle networks near the
    # neck and legs, and a sewn belly seam; fold depth up ~2x, fine wrinkles up, plus a pinched welt along the seam (y~0, top)
    nk_ = 1 + 1.6 * max(0.0, x - 0.1) + 1.2 * max(0.0, -x - 0.25)
    c *= 1 + SKIN_FOLD * (0.07 * rid ** 3 + 0.03 * rid2 ** 4 * nk_ * (1 if c.z > -0.2 else 0.3))
    if c.z > 0: c.z *= 1 + 0.035 * math.exp(-(c.y / 0.035) ** 2) * (1 - min(1.0, abs(x) / 0.42))   # seam welt ridge
    v.co = Vector((c.x * L_, c.y * W_, c.z * H_))
    if v.co.z < -H_ * 0.4: v.co.z = -H_ * 0.4 + (v.co.z + H_ * 0.4) * 0.2
  me = bpy.data.meshes.new('skin'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('skin', me); sc.collection.objects.link(o)
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.01); bpy.ops.object.mode_set(mode='OBJECT')
  for f in me.polygons: f.use_smooth = True
  hide = grade(pbr('skin_hide', os.environ.get('SKIN_HIDE', 'brown_leather'), '2k'), 0.7, tuple(float(x) for x in os.environ.get('SKIN_TINT', '0.6,0.48,0.4').split(',')))   # old oiled goat hide is dark brown (pot1: tan read as plastic); 0.4,0.28,0.19 made it near-black (glb_audit 12 Dec: mean 0.006)
  hide.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.45   # oiled hide keeps a soft sheen
  for n_ in hide.node_tree.nodes:   # the scan's pebbled grain at bag scale read as pitted bark (rework 13 Dec): soften the normal map
    if n_.type == 'NORMAL_MAP': n_.inputs['Strength'].default_value = 0.35
  cordm = grade(pbr('skin_cord', 'rough_wood', '1k'), 0.5, (0.5, 0.42, 0.33))
  me.materials.append(hide)
  for l in me.uv_layers.active.data: l.uv = (l.uv[0] * SKIN_UV, l.uv[1] * SKIN_UV)   # 1.6 made the scan's pores coarse pits at bag scale
  zmin = min(v.co.z for v in me.vertices); o.location.z = -zmin - 0.004
  def tube(pts, r, mat, seg=10):
    bt = bmesh.new()
    rows = []
    for i, p in enumerate(pts):
      t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a_ = t.orthogonal().normalized(); b_ = t.cross(a_)
      rows.append([bt.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    for i in range(len(rows) - 1):
      for k in range(seg): bt.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k]))
    bt.faces.new(rows[0][::-1]); bt.faces.new(rows[-1])
    m2 = bpy.data.meshes.new('t'); bt.to_mesh(m2); bt.free(); ob = bpy.data.objects.new('t', m2); sc.collection.objects.link(ob); m2.materials.append(mat)
    m2.uv_layers.new(); [setattr(f, 'use_smooth', True) for f in m2.polygons]; return ob
  zc = o.location.z
  nx = L_ * 0.5; rn = W_ * 0.12
  parts.append(o)
  parts.append(tube([Vector((nx - 0.02 + 0.05 * i / 8, 0, zc + 0.01 * i / 8)) for i in range(9)], rn, hide, 16))          # neck
  for dz in (0.0, 0.008, 0.016):                                                                                          # cord binding
    parts.append(tube([Vector((nx + 0.012 + dz, math.cos(a) * rn * 1.05, zc + math.sin(a) * rn * 1.05)) for a in [2 * math.pi * k / 24 for k in range(25)]], 0.0035, cordm, 6))
  # Duet job 32: the stumps stood out as straight capped pegs (read as horns) and the thong stood up as a stiff wire
  # arch in mid-air. Now: hind-leg stumps taper and droop from the body, each gathered and bound with cord at its tip;
  # the rawhide thong runs from the neck binding to one stump lying ON the hide (rays onto the bag), slack between
  from mathutils.bvhtree import BVHTree as _BV
  bpy.context.view_layer.update(); bvs_ = _BV.FromObject(o, bpy.context.evaluated_depsgraph_get())
  def on_hide(x, y, lift):
    h_ = bvs_.ray_cast(Vector((x, y, zc + H_ * 3)) - o.location, Vector((0, 0, -1)), 5.0)
    return None if h_[0] is None else h_[0] + o.location + Vector((0, 0, lift))
  def stump_rad(i, n): return 0.021 * (1 - 0.45 * i / (n - 1))
  tips = []
  for sy in (-1, 1):                                                                                                      # tied hind-leg stumps
    root = Vector((-L_ * 0.34, sy * W_ * 0.3, zc + H_ * 0.12)); d_ = Vector((-0.35, sy * 1.0, -0.25)).normalized(); n_ = 7
    pts_ = [root + d_ * (0.075 * i / (n_ - 1)) + Vector((0, 0, -0.012 * (i / (n_ - 1)) ** 2)) for i in range(n_)]
    bt_ = bmesh.new(); rows_ = []
    for i, p_ in enumerate(pts_):
      t_ = (pts_[min(i + 1, n_ - 1)] - pts_[max(i - 1, 0)]).normalized(); a_ = t_.orthogonal().normalized(); b_ = t_.cross(a_)
      rows_.append([bt_.verts.new(p_ + (a_ * math.cos(2 * math.pi * k / 10) + b_ * math.sin(2 * math.pi * k / 10)) * stump_rad(i, n_) * (1 + 0.12 * _nz.noise(p_ * 60 + Vector((k, sy, SEED))))) for k in range(10)])
    for i in range(n_ - 1):
      for k in range(10): bt_.faces.new((rows_[i][k], rows_[i][(k + 1) % 10], rows_[i + 1][(k + 1) % 10], rows_[i + 1][k]))
    tipc_ = bt_.verts.new(pts_[-1] + d_ * 0.006)   # gathered, puckered end (not a flat cap)
    for k in range(10): bt_.faces.new((rows_[-1][k], rows_[-1][(k + 1) % 10], tipc_))
    bt_.faces.new(rows_[0][::-1]); bmesh.ops.recalc_face_normals(bt_, faces=bt_.faces)
    st_ = bm_obj('stump', bt_, [hide]); parts.append(st_)
    for j_ in range(3):                                                                                                   # cord binding near the tip
      c_ = pts_[-2] + d_ * (0.006 * j_); t_ = d_; a_ = t_.orthogonal().normalized(); b_ = t_.cross(a_); rb_ = stump_rad(n_ - 2, n_) * 1.08
      parts.append(tube([c_ + (a_ * math.cos(2 * math.pi * k / 18) + b_ * math.sin(2 * math.pi * k / 18)) * rb_ for k in range(19)], 0.0028, cordm, 6))
    tips.append(pts_[-2])
  th_ = []                                                                                                                # carrying thong, lying on the hide
  a0_ = Vector((nx + 0.004, rn * 0.9, zc + rn * 0.6)); a1_ = tips[1] + Vector((0, 0, stump_rad(5, 7) * 1.1))
  for i in range(25):
    t_ = i / 24; x_ = a0_.x + (a1_.x - a0_.x) * t_; y_ = a0_.y + (a1_.y - a0_.y) * t_ + W_ * 0.22 * math.sin(math.pi * t_)
    q_ = on_hide(x_, y_, 0.0042) if 0.06 < t_ < 0.94 else None
    th_.append(q_ if q_ is not None else a0_.lerp(a1_, t_))
  parts.append(tube(th_, 0.004, cordm, 6))
  # sewn seam: sinew stitches every ~11 mm across the welt, from behind the neck to the tail end (owner rework 13 Dec)
  for i_ in range(int(L_ * 0.78 / 0.011)):
    xs_ = -L_ * 0.4 + i_ * 0.011; q0_ = on_hide(xs_, -0.006, 0.0008); q1_ = on_hide(xs_ + 0.004, 0.006, 0.0008)
    if q0_ is not None and q1_ is not None: parts.append(tube([q0_, q0_.lerp(q1_, 0.5) + Vector((0, 0, 0.0012)), q1_], 0.0011, cordm, 5))
  # what it holds (props.json type water_skin): drinking water filling ~85 % of the bag, 4 mm inside the hide, free
  # surface level; and a carved wooden stopper in the bound neck (lifts out to pour / drink)
  bw_ = bmesh.new(); bw_.from_mesh(me); bw_.normal_update()
  for v in bw_.verts: v.co -= v.normal * 0.004
  zt_ = max(v.co.z for v in bw_.verts); zb_ = min(v.co.z for v in bw_.verts); zl_ = zb_ + (zt_ - zb_) * float(os.environ.get('SKIN_FILL', 0.85))
  cut_ = bmesh.ops.bisect_plane(bw_, geom=bw_.verts[:] + bw_.edges[:] + bw_.faces[:], plane_co=(0, 0, zl_), plane_no=(0, 0, 1), clear_outer=True)
  bmesh.ops.holes_fill(bw_, edges=[e for e in bw_.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bw_, faces=bw_.faces)
  water_ = bm_obj('skin_water', bw_, [flat('drinking water', (0.93, 0.96, 0.98), 0.02, 0.5, trans=1.0)]); water_.location = o.location.copy(); decimate(water_, 2400)   # unseen inside the hide
  wood_ = grade(pbr('stopper_wood', 'rough_wood', '1k'), 0.7, (0.62, 0.5, 0.38))
  bs_ = bmesh.new(); x0_ = nx + 0.0305
  ring_ = lambda x, r: [bs_.verts.new((x, math.cos(2 * math.pi * k / 16) * r, zc + math.sin(2 * math.pi * k / 16) * r)) for k in range(16)]
  rs_ = [ring_(x0_, rn * 0.62), ring_(x0_ + 0.012, rn * 0.72), ring_(x0_ + 0.03, rn * 0.78), ring_(x0_ + 0.036, rn * 0.6)]   # tapered plug, knob end
  for i in range(3):
    for k in range(16): bs_.faces.new((rs_[i][k], rs_[i][(k + 1) % 16], rs_[i + 1][(k + 1) % 16], rs_[i + 1][k]))
  bs_.faces.new(rs_[0][::-1]); bs_.faces.new(rs_[-1]); bmesh.ops.recalc_face_normals(bs_, faces=bs_.faces)
  plug_ = bm_obj('skin_stopper', bs_, [wood_])
  bpy.context.view_layer.update()
  content('water', 'drinking water', 'drink', ['open', 'pour', 'drink'], [water_], liquid='water', volume_l=volume_l(water_), close='wooden stopper')
  MOVERS.append(('stopper', {'use': 'open', 'joint': 'lift', 'axis': [1, 0, 0], 'travel_m': 0.05, 'detach': True}, [plug_]))
  info['note'] = 'goatskin bag body + neck, cord binding, leg stumps, thong; colour from leather scan'; info['sources'] += [os.environ.get('SKIN_HIDE', 'brown_leather'), 'rough_wood']
elif RECIPE == 'sledge':
  # drag sledge: two long poles (bark scans) curving up at the front, 4-6 split crossbars, rawhide lashings at every joint
  bark = weathered(pbr('bark', 'bark_brown_01'), 0.2, 0.8); grain = weathered(pbr('grain', 'rough_wood'), 0.4, 0.8)
  hide = weathered(pbr('hide', 'brown_leather', '1k'), 0.3, 0.8)
  for m_ in (hide,): m_.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8
  bmr = bmesh.new(); uvr = bmr.loops.layers.uv.new('UVMap')
  def rod(bm_, uvl, pts, r0, taper=0.3, seg=10, mi=0, scale_uv=0.25):
    rows_ = []; n_ = len(pts)
    for i, p in enumerate(pts):
      t = (pts[min(i + 1, n_ - 1)] - pts[max(i - 1, 0)]).normalized(); a_ = t.orthogonal().normalized(); b_ = t.cross(a_)
      r = r0 * (1 - taper * i / (n_ - 1)) * (1 + 0.06 * math.sin(i * 1.7))
      rows_.append([bm_.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    L_ = 0.0
    for i in range(n_ - 1):
      d_ = (pts[i + 1] - pts[i]).length
      for k in range(seg):
        f = bm_.faces.new((rows_[i][k], rows_[i][(k + 1) % seg], rows_[i + 1][(k + 1) % seg], rows_[i + 1][k])); f.material_index = mi
        for l, (u_, v_) in zip(f.loops, ((k, L_), (k + 1, L_), (k + 1, L_ + d_), (k, L_ + d_))): l[uvl].uv = (u_ / seg * 2 * math.pi * r0 / scale_uv, v_ / scale_uv)
      L_ += d_
    for row, flip in ((rows_[0], True), (rows_[-1], False)):
      f = bm_.faces.new(row[::-1] if flip else row); f.material_index = 1
      for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.2, l.vert.co.y / 0.2)
  Ls = rnd.uniform(2.1, 2.5); Wb = rnd.uniform(0.55, 0.7); rR = rnd.uniform(0.055, 0.07)
  for sgn in (-1, 1):
    pts = []
    for i in range(41):
      t = i / 40; x = -Ls / 2 + Ls * t
      z = rR + (0.32 * ((t - 0.78) / 0.22) ** 2 if t > 0.78 else 0.0)        # front quarter sweeps up
      y = sgn * Wb / 2 * (1 - 0.25 * max(0.0, t - 0.75) / 0.25) + 0.01 * math.sin(t * 9 + sgn)
      pts.append(Vector((x, y, z + 0.006 * math.sin(t * 23 + sgn * 2))))
    rod(bmr, uvr, pts, rR, taper=0.35)
  nb = rnd.randint(4, 6); xs = [-Ls / 2 + 0.15 + (Ls * 0.72 - 0.15) * k / (nb - 1) for k in range(nb)]
  bars = []
  for x in xs:
    zb = 2 * rR + 0.02; rb = rnd.uniform(0.03, 0.042); ov = rnd.uniform(0.06, 0.12)
    pts = [Vector((x + rnd.uniform(-0.02, 0.02) * (k / 8 - 0.5), -Wb / 2 - ov + (Wb + 2 * ov) * k / 8, zb + 0.004 * math.sin(k + x * 5))) for k in range(9)]
    rod(bmr, uvr, pts, rb, taper=0.2, seg=8); bars.append((x, zb, rb))
  # rawhide lashings: a few figure-of-eight turns where each bar crosses a runner
  bml = bmesh.new(); uvl_ = bml.loops.layers.uv.new('UVMap')
  for (x, zb, rb) in bars:
    for sgn in (-1, 1):
      y0 = sgn * Wb / 2
      for turn in range(rnd.randint(3, 5)):
        ph_ = turn * 0.9; pts = []
        for k in range(25):
          a_ = 2 * math.pi * k / 24; d = 1 if turn % 2 else -1
          pts.append(Vector((x + d * 0.03 * math.cos(a_) * 0.9 + (turn - 2) * 0.006, y0 + 0.045 * math.sin(a_) * d, (rR + zb) / 2 + (zb - rR + rb + rR) / 2 * math.cos(a_) * 1.05)))
        rod(bml, uvl_, pts, 0.004, taper=0.0, seg=5, scale_uv=0.05)
  me = bpy.data.meshes.new('sledge'); bmr.to_mesh(me); o = bpy.data.objects.new('sledge', me); sc.collection.objects.link(o)
  me.materials.append(bark); me.materials.append(grain)
  for f in me.polygons: f.use_smooth = True
  ml = bpy.data.meshes.new('lash'); bml.to_mesh(ml); o2 = bpy.data.objects.new('lash', ml); sc.collection.objects.link(o2); ml.materials.append(hide); ml.materials.append(hide)
  parts += [o, o2]
elif RECIPE == 'offering_stone':
  # era I offering stone (Duet job 52, taken over 12 Dec): a low flat-topped field boulder with 3-5 pecked cup-marks
  # (round hollows 4-7 cm across, 2-3 cm deep, rough-pecked walls), gifts laid in two of them (berries, hazelnuts),
  # lichen on the weathered sides, never in the pecked cups; granite-like scan graded grey-pink
  from mathutils import noise as _nz
  from mathutils.bvhtree import BVHTree as _BV
  Lo = rnd.uniform(0.7, 0.85); Wo = Lo * rnd.uniform(0.6, 0.72); Ho = rnd.uniform(0.32, 0.4)
  bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=0.5)
  for v in bm.verts:
    c = v.co.copy(); c *= 1 + 0.08 * _nz.noise(c * 2.2 + Vector((SEED, 0, 0))) + 0.025 * _nz.noise(c * 7 + Vector((0, SEED, 0)))
    v.co = Vector((c.x * Lo, c.y * Wo, c.z * Ho))
    if v.co.z > Ho * 0.2: v.co.z = Ho * 0.2 + (v.co.z - Ho * 0.2) * 0.12      # weathered flat top (otest1: a round boulder)
    if v.co.z < -Ho * 0.3: v.co.z = -Ho * 0.3 + (v.co.z + Ho * 0.3) * 0.15    # sits on its broad base
  for _ in range(3): bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
  top = max(v.co.z for v in bm.verts); cups = []
  # 15 Dec ref audit: real cup-marked stones (17 eye-checked refs) carry 5-30 cups of mixed size; OFFER_CUPS='lo,hi' tries more
  nc_ = [int(x) for x in os.environ.get('OFFER_CUPS', '3,5').split(',')]; many_ = nc_[1] > 6
  for k_ in range(rnd.randint(nc_[0], nc_[1])):
    for _ in range(60 if many_ else 40):
      ex_, ey_ = (0.3, 0.24) if many_ else (0.28, 0.22)
      cx, cy = rnd.uniform(-ex_, ex_) * Lo, rnd.uniform(-ey_, ey_) * Wo; r_ = rnd.uniform(0.035, 0.05) if k_ < 2 or not many_ else rnd.uniform(0.018, 0.038)
      if all(math.hypot(cx - a_, cy - b_) > r_ + rb_ + (0.012 if many_ else 0.03) for a_, b_, rb_, _ in cups): break
    else:
      if many_: continue
    cups.append((cx, cy, r_, rnd.uniform(0.6, 0.85)))
  for v in bm.verts:   # pecked hollows: a rounded bowl, pocked walls
    for cx, cy, r_, dp in cups:
      d_ = math.hypot(v.co.x - cx, v.co.y - cy)
      if d_ < r_ * 1.25 and v.co.z > top - 0.04:
        t = min(1.0, d_ / r_); v.co.z -= r_ * dp * (1 - t * t) ** 0.8 * (1 + 0.15 * _nz.noise(v.co * 400)) if t < 1 else 0.0
  for v in bm.verts: v.co += v.normal * (_nz.noise(v.co * 90 + Vector((SEED, 3, 1))) * 0.002 + _nz.noise(v.co * 25 + Vector((1, SEED, 5))) * 0.003)
  me = bpy.data.meshes.new('offering'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('offering', me); sc.collection.objects.link(o)
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.01); bpy.ops.object.mode_set(mode='OBJECT')
  for l in me.uv_layers.active.data: l.uv = (l.uv[0] * 2.2, l.uv[1] * 2.2)
  for f in me.polygons: f.use_smooth = True
  stone = grade(pbr('offer_stone', 'rock_04', '2k'), 0.5, (0.7, 0.67, 0.64)); lich = grade(pbr('offer_lichen', 'mossy_rock', '2k'), 0.3, (0.95, 0.97, 0.9))
  me.materials.append(stone); me.materials.append(lich)
  for f in me.polygons:
    c_ = f.center; in_cup = any(math.hypot(c_.x - cx, c_.y - cy) < r_ * 1.3 for cx, cy, r_, _ in cups)
    if not in_cup and f.normal.z < 0.8 and _nz.noise(c_ * 9 + Vector((SEED, 7, 2))) + 0.5 * _nz.noise(c_ * 30 + Vector((2, SEED, 9))) > 0.55: f.material_index = 1
  zmin = min(v.co.z for v in me.vertices); o.location.z = -zmin - 0.02; parts.append(o); bpy.context.view_layer.update()
  bvo = _BV.FromObject(o, bpy.context.evaluated_depsgraph_get()); Mo = o.matrix_world
  def cup_pts(cx, cy, r_, n_, lift, seed_):
    r2 = random.Random(SEED * 7 + seed_); out = []
    for _ in range(n_):
      a_ = r2.uniform(0, 6.283); q_ = r2.random() ** 0.5 * r_ * 0.7; x_, y_ = cx + math.cos(a_) * q_, cy + math.sin(a_) * q_
      h_ = bvo.ray_cast(Mo.inverted() @ Vector((x_, y_, 2.0)), Vector((0, 0, -1)), 5.0)
      if h_[0] is not None: out.append(((Mo @ h_[0]) + Vector((0, 0, lift + 0.006 * r2.random())), (0, 0, 1)))
    return out
  bcols = [(0.25, 0.03, 0.06), (0.16, 0.04, 0.1), (0.32, 0.05, 0.05)]; ncols = [(0.42, 0.27, 0.14), (0.48, 0.32, 0.17)]
  cs_ = sorted(cups, key=lambda c: -c[2])
  ber = kernels('offering_berries', cup_pts(cs_[0][0], cs_[0][1], cs_[0][2], 14, 0.0045, 1), (0.0095, 0.0095, 0.009), [flat('obr%d' % i, c, 0.3, 0.5) for i, c in enumerate(bcols)], jitter=0.15, sub=1, seed=5)
  nut = kernels('offering_nuts', cup_pts(cs_[1][0], cs_[1][1], cs_[1][2], 5, 0.0075, 2), (0.017, 0.015, 0.015), [flat('onut%d' % i, c, 0.45, 0.45) for i, c in enumerate(ncols)], jitter=0.12, sub=2, seed=6)
  content('berries', 'offered berries', 'food', ['eat', 'cook'], [ber]); content('hazelnuts', 'offered hazel nuts', 'food', ['eat', 'crack'], [nut])
  info['cups'] = len(cups); info['note'] = 'cup-marked offering boulder, pecked hollows with berries and nuts laid in them; rock + lichen scans'
elif RECIPE == 'grain_bin':
  # era I grain store (Duet job 52, taken over 12 Dec): a wattle bin (hazel stakes woven with withies) daubed inside
  # and out with clay so mice and damp stay out, the daub cracked and finger-smoothed, stake tips showing at the rim;
  # a woven lid that lifts off; filled with stored grain
  from mathutils import noise as _nz
  Hb = rnd.uniform(0.62, 0.72); Rb0 = rnd.uniform(0.22, 0.26); Rb1 = Rb0 * rnd.uniform(1.08, 1.18); Tb = 0.025; NSb = 96; NRb = 40
  def rb(t): return Rb0 + (Rb1 - Rb0) * t + 0.015 * math.sin(math.pi * t)
  bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
  def wring(t, inner):
    out = []
    for k in range(NSb):
      a = 2 * math.pi * k / NSb; c = Vector((math.cos(a), math.sin(a), 0))
      lump = 0.014 * _nz.noise(Vector((c.x * 3, c.y * 3, t * 4 + SEED))) + 0.004 * _nz.noise(Vector((c.x * 20, c.y * 20, t * 30))) + (0.0 if inner else 0.0025 * math.sin(t * Hb / 0.032 * 2 * math.pi + 0.8 * _nz.noise(c * 4)))   # btest1: a smooth bucket; withy courses show through the daub
      stake = 0.003 * max(0.0, math.cos(a * 22)) if not inner else 0.0    # the stakes push the daub out a little
      r = rb(t) - (Tb if inner else 0) + lump + stake
      out.append(bm.verts.new((c.x * r, c.y * r, t * Hb)))
    return out
  ts = [i / NRb for i in range(NRb + 1)]; outer = [wring(t, False) for t in ts]; inner = [wring(t, True) for t in ts[1:]]
  def strip(rows, flip):
    for i in range(len(rows) - 1):
      for k in range(NSb):
        q = (rows[i][k], rows[i][(k + 1) % NSb], rows[i + 1][(k + 1) % NSb], rows[i + 1][k]); f = bm.faces.new(q[::-1] if flip else q)
        us = [(math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi)) % 1.0 for l in f.loops]
        if max(us) - min(us) > 0.5: us = [u + 1 if u < 0.5 else u for u in us]   # seam-safe (btest: x125 stretch across the seam)
        for l, u in zip(f.loops, us): l[uvl].uv = (u * 2 * math.pi * Rb0 / 0.4, l.vert.co.z / 0.4)
  strip(outer, False); strip(inner, True)
  for k in range(NSb):
    f = bm.faces.new((outer[-1][k], outer[-1][(k + 1) % NSb], inner[-1][(k + 1) % NSb], inner[-1][k])[::-1])
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.4, l.vert.co.y / 0.4)
  c0 = bm.verts.new((0, 0, 0)); c1 = bm.verts.new((0, 0, Tb))
  for k in range(NSb):
    for f in (bm.faces.new((c0, outer[0][(k + 1) % NSb], outer[0][k])), bm.faces.new((c1, inner[0][k], inner[0][(k + 1) % NSb]))):
      for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.4, l.vert.co.y / 0.4)
  bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.normal_update()
  daub = grade(pbr('bin_daub', os.environ.get('BIN_CLAY', 'clay_plaster'), '2k'), 0.35, (0.6, 0.53, 0.45))
  daub.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
  me = bpy.data.meshes.new('bin'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('bin', me); sc.collection.objects.link(o); me.materials.append(daub)
  for f in me.polygons: f.use_smooth = True
  parts.append(o)
  bark = weathered(pbr('bin_stake', 'bark_brown_01', '1k'), 0.35, 0.55)
  for k in range(18):   # stake tips standing 1-7 cm proud of the rim, inside the wall, unevenly cut
    a = 2 * math.pi * (k + 0.5 + rnd.uniform(-0.25, 0.25)) / 18; rr_ = rb(1) - Tb / 2; hz = rnd.uniform(0.01, 0.07)
    bs_ = bmesh.new(); bmesh.ops.create_cone(bs_, cap_ends=True, segments=6, radius1=0.008, radius2=0.006, depth=hz + 0.03)
    for v in bs_.verts: v.co += Vector((math.cos(a) * rr_, math.sin(a) * rr_, Hb + hz / 2 - 0.015))
    so_ = bm_obj('stake%d' % k, bs_, [bark]); parts.append(so_)
  zf = Hb * float(os.environ.get('BIN_FILL', 0.82))
  gcols = [(0.55, 0.4, 0.21), (0.5, 0.36, 0.19), (0.6, 0.46, 0.26), (0.44, 0.31, 0.17)]
  gm = seed_tex('bin_grain', 1024, 11000, 18, gcols, (0.3, 0.22, 0.13), 0.45, 7)
  def r_in(a, z): t = z / Hb; return rb(t) - Tb + 0.006 * _nz.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, t * 4 + SEED))) - 0.0035
  fill = lathe_fill('bin_grain_fill', r_in, Tb + 0.002, zf, [gm], dome=0.04)
  from mathutils.bvhtree import BVHTree as _BV
  bvf = _BV.FromObject(fill, bpy.context.evaluated_depsgraph_get()); rr_ = r_in(0, zf) * 0.85
  xy = [(math.cos(a_) * rr_ * math.sqrt(q_), math.sin(a_) * rr_ * math.sqrt(q_)) for a_, q_ in [(rnd.uniform(0, 6.283), rnd.random()) for _ in range(300)]]
  kern = kernels('bin_grain_kernels', surface_pts(bvf, xy, Hb * 3, 0.0016), (0.0062, 0.0031, 0.0028), [flat('bgrain%d' % i, c, 0.6, 0.35) for i, c in enumerate(gcols)], seed=7)
  content('grain', 'stored wild grain (emmer)', 'food', ['eat', 'cook', 'grind'], [fill, kern], volume_l=volume_l(fill), fill=round(zf / Hb, 2))
  # woven lid leaning against the bin (lifted off to take grain): a coiled grass disc, 2 cm thick, with a loop handle
  rod = weathered(pbr('lid_rod', 'bark_willow'), 0.1, 1.0)
  bl_ = bmesh.new(); Rl = rb(1) + 0.02; uvc = bl_.loops.layers.uv.new('UVMap')
  bmesh.ops.create_cone(bl_, cap_ends=True, segments=48, radius1=Rl, radius2=Rl * 0.97, depth=0.022)
  for v in bl_.verts: v.co.z += 0.011 + 0.002 * math.sin(math.hypot(v.co.x, v.co.y) / 0.011 * 2 * math.pi)
  for f in bl_.faces:
    for l in f.loops: l[uvc].uv = (l.vert.co.x / 0.2, l.vert.co.y / 0.2)
  lid = bm_obj('bin_lid', bl_, [rod])
  ang = rnd.uniform(0, 6.283); tilt = math.radians(rnd.uniform(68, 75))
  lid.rotation_euler = Euler((tilt, 0, ang)); bpy.context.view_layer.update()
  d_ = Vector((math.cos(ang - math.pi / 2), math.sin(ang - math.pi / 2), 0))
  lid.location = d_ * (rb(0.5) + 0.03) * -1 + Vector((0, 0, 0)); bpy.context.view_layer.update()
  zl = min((lid.matrix_world @ v.co).z for v in lid.data.vertices); lid.location.z -= zl - 0.001
  MOVERS.append(('lid', {'use': 'open', 'joint': 'lift', 'detach': True, 'rest': 'off', 'note': 'woven lid, leaning on the bin; sits on the rim to close'}, [lid]))
  info['note'] = 'wattle-and-daub grain bin, stake tips at the rim, stored grain, woven lid; clay + bark scans'
else:
  raise SystemExit('unknown recipe ' + RECIPE)
# clear the source pieces, join into one mesh, origin at bottom centre
for o in list(bpy.data.objects):
  if o.hide_render: bpy.data.objects.remove(o)
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.object.join(); ob = bpy.context.object; ob.name = ID
mw = ob.matrix_world.copy(); ob.data.transform(mw); ob.matrix_world = Matrix()
# ground is z = 0: cut away what is bedded below it (so the shot and the game put the ground where the pieces were laid)
bm = bmesh.new(); bm.from_mesh(ob.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0.0), plane_no=(0, 0, 1), clear_inner=True)
bm.to_mesh(ob.data); bm.free()
vs = [v.co for v in ob.data.vertices]; lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
ob.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0.0))))
for _, _, objs_ in CONTENTS + MOVERS:   # contents and moving parts follow the same re-centring (they were not joined)
  for o_ in objs_:
    o_.data.transform(o_.matrix_world); o_.matrix_world = Matrix(); o_.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0.0))))
TRIS = int(os.environ.get('TRIS', '12000')); lods = []
for i, frac in enumerate((1.0, 0.35, 0.1)):
  o = ob.copy(); o.data = ob.data.copy(); sc.collection.objects.link(o); o.name = '%s_LOD%d' % (ID, i)
  n = sum(len(p.vertices) - 2 for p in o.data.polygons); want = max(80, int(TRIS * frac))
  if n > want:
    d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = want / n; d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
    b_ = bmesh.new(); b_.from_mesh(o.data); outward(b_); b_.to_mesh(o.data); b_.free()   # 18 Dec: heavy decimation turned small closed lashings inside-out (sledge LOD2, qa/inverted.py)
  lods.append((o, sum(len(p.vertices) - 2 for p in o.data.polygons)))
bpy.data.objects.remove(ob)
for im in bpy.data.images:
  if im.size[0] > 1024: im.scale(1024, max(1, int(im.size[1] * 1024 / im.size[0])))
bpy.ops.object.select_all(action='DESELECT')
for o, _ in lods: o.select_set(True)
info['size_m'] = [round(hi[i] - lo[i], 3) for i in range(3)]; info['tris'] = [n for _, n in lods]
L0_ = lods[0][0]; clist = []
for nm_, tw_, objs_ in [('c_' + c_, t_, o_) for c_, t_, o_ in CONTENTS] + MOVERS:
  e_ = bpy.data.objects.new(ID + '_' + nm_, None); sc.collection.objects.link(e_); e_.parent = L0_; e_['tw'] = json.dumps(tw_); e_.select_set(True)
  for i_, o_ in enumerate(objs_): o_.name = '%s_%s_m%d' % (ID, nm_, i_); o_.parent = e_; o_.select_set(True)
  if tw_.get('content'): clist.append(dict({k: v for k, v in tw_.items() if k != 'content'}, node=e_.name))
for li_, fr_ in ((1, 0.35), (2, 0.1)):   # lower LODs carry their own lighter copies (coordinator 12 Dec: LOD1/2 showed empty pots)
  for nm_, tw_, objs_ in [('c_' + c_, t_, o_) for c_, t_, o_ in CONTENTS] + MOVERS:
    e_ = bpy.data.objects.new('%s_%s_LOD%d' % (ID, nm_, li_), None); sc.collection.objects.link(e_); e_.parent = lods[li_][0]; e_['tw'] = json.dumps(tw_); e_.select_set(True)
    for i_, o_ in enumerate(objs_):
      c_ = o_.copy(); c_.data = o_.data.copy(); sc.collection.objects.link(c_); c_.name = '%s_%s_m%d_LOD%d' % (ID, nm_, i_, li_); c_.parent = e_
      decimate(c_, max(40, int(sum(len(p.vertices) - 2 for p in c_.data.polygons) * fr_))); c_.select_set(True)
info['contents'] = [c['id'] for c in clist]; info['movers'] = [m_[0] for m_ in MOVERS]
def vertex_hash(objs):
  """same SEED -> same build (batch 3, 15 Dec): sha1 of every exported mesh's world vertices at 0.01 mm, by name"""
  import hashlib; h_ = hashlib.sha1()
  for o in sorted((o for o in objs if o.type == 'MESH'), key=lambda o: o.name):
    co = np.empty(len(o.data.vertices) * 3, np.float64); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M_ = np.array(o.matrix_world, np.float64); w_ = co @ M_[:3, :3].T + M_[:3, 3]
    h_.update(o.name.encode()); h_.update(np.round(w_ * 1e5).astype(np.int64).tobytes())
  return h_.hexdigest()[:16]
bpy.context.view_layer.update(); info['vertex_hash'] = vertex_hash([o for o in sc.objects if o.select_get()]); print('ASSEMBLE_HASH', ID, SEED, info['vertex_hash'])
L0_['tw'] = json.dumps(dict({'made_by': 'assemble.py', 'recipe': RECIPE, 'sources': info['sources']}, **({'contents': clist} if clist else {})))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_bl.glb'), use_selection=True, export_format='GLB', export_extras=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(os.path.join(OUT, ID + '_bl.glb')))   # dry natural materials carry low sheen in the glb itself (owner 11 Dec)
json.dump(info, open(os.path.join(OUT, ID + '_assemble.json'), 'w'), indent=1)
print('ASSEMBLE_DONE', ID, json.dumps(info))
