# Household items, every era, built from parts with REAL scanned materials (Poly Haven CC0 textures, real size from
# the API) and measured proportions. Not image-to-3D: image-to-3D props read as renders (LESSONS.md). Each item is
# USABLE: moving parts sit on their own hinge/slide nodes and use points are empties, all with glTF extras 'tw'.
#   blender -b -P make.py -- RECIPE ID OUT_DIR [SEED] [CACHE]
# Output: OUT/ID_bl.glb (Blender-readable, uncompressed), OUT/ID_make.json
# Node layout (game + qa read it):
#   root empty  ID                     tw {"kind":"household","era":..,"type":..,"uses":[..],"size_m":..}
#   static mesh ID_<part>_LOD0/1/2     (children of root)
#   moving node ID_<part>              tw {"use":"open","joint":"hinge"|"slide","axis":[..],"closed":0,"open":..}
#                                      children ID_<part>_LOD0/1/2 (origin of the node = hinge line / slide start)
#   use point   use_<name>             tw {"use":"sit"|"lie"|"pour"|"switch"|"open"|"cook"|"wash"|"hold",...}
#   light       ID_light_*             tw {"use":"light","on_by":"<switch use point>","lumen":..,"kelvin":..}
# Recipes (see household.json): log_stool, carved_bowl, hide_bed, dining_chair, fridge, table_lamp
import bpy, bmesh, sys, os, json, math, random, urllib.request
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
A = sys.argv[sys.argv.index('--') + 1:]; RECIPE, ID, OUT = A[0], A[1], A[2]; SEED = int(A[3]) if len(A) > 3 else 1
CACHE = A[4] if len(A) > 4 else '/tmp/scan_cache'; rnd = random.Random(SEED); os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'tidewright-pipeline'}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
info = {'recipe': RECIPE, 'seed': SEED, 'sources': [], 'parts': []}

def api(path):
  return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/' + path, headers=UA), timeout=60).read())
def get(u, p):
  if not os.path.exists(p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = '%s.part%d' % (p, os.getpid())   # parallel builds share the cache: never let another read a half-written file
    open(tmp, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read()); os.replace(tmp, p)
  return p

# ---------------------------------------------------------------- materials
def _img_mat(name):
  m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes['Principled BSDF']
def scan_mat(name, asset, res='2k', rough_min=0.45, tint=None, sat=None, rough_mul=1.0, spec=0.3, mottle=0.0, gain=1.0, target=None):
  """material from a Poly Haven scanned texture set. m['tile'] = real width of one texture tile in metres (from the API),
  so UVs made in metres / tile show the material at its photographed scale."""
  if os.environ.get('SCAN_OFFLINE') == '1':   # CPU smoke/preview only (no Poly Haven): stand-in, marked so it never ships
    return offline_mat(name, asset, spec=spec, tint=tint, target=target)
  f = api('files/' + asset); dims = api('info/' + asset).get('dimensions') or [2000, 2000]
  m, nt, bs = _img_mat(name); m['tile'] = float(dims[0]) / 1000.0; info['sources'].append(asset)
  for key, sock in (('Diffuse', 'Base Color'), ('Rough', 'Roughness'), ('nor_gl', 'Normal')):
    if key not in f: continue
    r_ = res if res in f[key] else sorted(f[key])[0]
    p = get(f[key][r_]['jpg']['url'] if 'jpg' in f[key][r_] else f[key][r_]['png']['url'], os.path.join(CACHE, asset, '%s_%s.jpg' % (key, r_)))
    t = nt.nodes.new('ShaderNodeTexImage'); im = bpy.data.images.load(p); t.image = im
    if not (im.size[0] and im.size[1]): raise RuntimeError('scan image did not load (broken cache file?): ' + p)   # 12 Dec: a half-downloaded scan shipped a magenta couch
    if key == 'Diffuse':
      if tint is not None or sat is not None or mottle or gain != 1.0 or target is not None:   # graded in pixels (survives glTF export)
        im = im.copy(); im.name = name + '_d'; W_, H_ = im.size; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
        l_ = (px[:, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32))[:, None]
        if sat is not None: px[:, :3] = l_ + (px[:, :3] - l_) * sat
        if tint is not None: px[:, :3] *= np.array(tint, np.float32)
        px[:, :3] *= gain   # gain > 1 only for materials whose scan is a darker finish than the real thing (tanned hide vs dyed leather)
        if mottle:   # low-frequency blotches (hides, worn surfaces), tileable: random grid upsampled with wrap
          g_ = np.random.default_rng(SEED + len(name)).uniform(-1, 1, (8, 8)).astype(np.float32)
          yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); fy, fx = yy / H_ * 8, xx / W_ * 8; y0, x0 = fy.astype(int) % 8, fx.astype(int) % 8
          ty, tx = fy - np.floor(fy), fx - np.floor(fx); ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
          n_ = (g_[y0, x0] * (1 - tx) + g_[y0, (x0 + 1) % 8] * tx) * (1 - ty) + (g_[(y0 + 1) % 8, x0] * (1 - tx) + g_[(y0 + 1) % 8, (x0 + 1) % 8] * tx) * ty
          px[:, :3] *= (1 + mottle * n_.reshape(-1, 1))
        if target is not None:   # mean colour of the real thing (display values), texture variation kept
          px[:, :3] *= np.array(target, np.float32) / np.maximum(px[:, :3].mean(0), 1e-3)
        px[:, :3] = np.clip(px[:, :3], 0, 1); im.pixels[:] = px.ravel(); im.pack(); t.image = im
      nt.links.new(t.outputs[0], bs.inputs['Base Color'])
    elif key == 'Rough':
      im.colorspace_settings.name = 'Non-Color'
      im2 = im.copy(); im2.name = name + '_r'; px = np.array(im2.pixels[:], np.float32).reshape(-1, 4)
      px[:, :3] = np.clip(px[:, :3] * rough_mul, rough_min, 1); im2.pixels[:] = px.ravel(); im2.pack(); t.image = im2
      t.image.colorspace_settings.name = 'Non-Color'; nt.links.new(t.outputs[0], bs.inputs['Roughness'])
    else:
      im.colorspace_settings.name = 'Non-Color'; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
  bs.inputs['Specular IOR Level'].default_value = spec
  return m
def micro_images(rgb, rough, n=256, seed=0, amp=0.03, ramp=0.12, bump=1.0):
  """real finishes are never one flat value: low-frequency tone drift, fine speckle, roughness variation (handled
  areas glossier), and an orange-peel / grain normal. Tileable (wrap). Returns rgba, rough image, normal."""
  g = np.random.default_rng(seed)
  def wrapnoise(k):   # tileable smooth noise: random k x k grid, cubic-ish upsample with wrap
    c = g.normal(0, 1, (k, k)).astype(np.float32); y, x = np.mgrid[0:n, 0:n].astype(np.float32) * k / n; y0, x0 = y.astype(int), x.astype(int)
    ty, tx = y - y0, x - x0; ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    return (c[y0 % k, x0 % k] * (1 - tx) + c[y0 % k, (x0 + 1) % k] * tx) * (1 - ty) + (c[(y0 + 1) % k, x0 % k] * (1 - tx) + c[(y0 + 1) % k, (x0 + 1) % k] * tx) * ty
  lo_, mid, fine = wrapnoise(4), wrapnoise(24), g.normal(0, 1, (n, n)).astype(np.float32)
  col = np.array(rgb, np.float32)[None, None, :] * (1 + amp * lo_[..., None] + amp * 0.4 * mid[..., None] + amp * 0.25 * fine[..., None])
  col = np.clip(col, 0, 1); col = np.where(col <= 0.0031308, 12.92 * col, 1.055 * col ** (1 / 2.4) - 0.055)   # flat_mat colours are LINEAR; the image is read as sRGB
  rgba = np.dstack([col.astype(np.float32), np.ones((n, n), np.float32)])
  r = np.clip(rough * (1 + ramp * lo_ + ramp * 0.5 * mid), 0.02, 1).astype(np.float32)
  return rgba, r, height_to_normal(mid * 0.15 + fine * 0.05, bump).astype(np.float32)
def flat_mat(name, rgb, rough=0.5, metal=0.0, spec=0.5, emit=None, alpha=None, transmission=0.0, micro=None, bump=1.0):
  # micro (default on for opaque, non-emissive finishes): baked variation, see micro_images (hh3: flat-value
  # appliances read as renders, realness z -5.8)
  if micro is None: micro = os.environ.get('MICRO', '1') == '1' and not emit and not transmission and alpha is None
  if micro:
    rgba, r_, n_ = micro_images(rgb, rough, seed=SEED + sum(map(ord, name)), amp=0.035 if metal else 0.03, ramp=0.15, bump=bump)
    m = image_mat(name, rgba, r_, metal=metal, spec=spec, nrm=n_); m['tile'] = 0.3; return m
  m, nt, bs = _img_mat(name); m['tile'] = 1.0
  bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
  bs.inputs['Specular IOR Level'].default_value = spec
  if emit: bs.inputs['Emission Color'].default_value = (*emit[0], 1); bs.inputs['Emission Strength'].default_value = emit[1]
  if transmission: bs.inputs['Transmission Weight'].default_value = transmission
  if alpha is not None: bs.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
  return m
def image_mat(name, rgba, rough=0.5, metal=0.0, spec=0.5, nrm=None):
  """material from numpy images made here (H,W,4 floats): baked so the look survives glTF export"""
  m, nt, bs = _img_mat(name); m['tile'] = 1.0
  def img(a, nm_, data):
    h, w = a.shape[:2]; im = bpy.data.images.new(nm_, w, h, alpha=True); im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel().astype(np.float32)); im.pack()
    if data: im.colorspace_settings.name = 'Non-Color'
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; return t
  nt.links.new(img(rgba, name + '_d', False).outputs[0], bs.inputs['Base Color'])
  if isinstance(rough, np.ndarray):
    r = np.dstack([rough] * 3 + [np.ones_like(rough)]); nt.links.new(img(r, name + '_r', True).outputs[0], bs.inputs['Roughness'])
  else: bs.inputs['Roughness'].default_value = rough
  if nrm is not None:
    t = img(nrm, name + '_n', True); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
  bs.inputs['Metallic'].default_value = metal; bs.inputs['Specular IOR Level'].default_value = spec
  return m
def brushed_mat(name, base=(0.72, 0.72, 0.71), n=1024):
  """brushed stainless: fine streaks along U in colour and roughness (baked, survives export), metallic"""
  g = np.random.default_rng(SEED + len(name)).normal(0, 1, (n, n)).astype(np.float32)
  k = 48; c = np.cumsum(np.pad(g, ((0, 0), (k, 0)), mode='wrap'), 1); st = (c[:, k:] - c[:, :-k]) / math.sqrt(k)   # streaks along U
  st = (st - st.mean()) / (st.std() + 1e-6)
  rgba = np.dstack([np.clip(np.array(base, np.float32)[None, None, :] * (1 + 0.04 * st[..., None]), 0, 1), np.ones((n, n), np.float32)])
  r = np.clip(0.38 + 0.06 * st, 0.25, 0.55).astype(np.float32)
  m = image_mat(name, rgba, r, metal=1.0, spec=0.5); m['tile'] = 0.25; return m
def offline_mat(name, asset, spec=0.3, tint=None, target=None):
  """SCAN_OFFLINE=1 stand-in for a Poly Haven scan (machines that can't reach it): a procedural look-alike by kind
  (wood grain, leather, cloth, stone, bark). Geometry/use/world checks are unaffected; renders are previews only and
  info['offline'] lists every stand-in so a results reader knows the materials are not the real scans."""
  info.setdefault('offline', []).append(asset); a = asset.lower(); n = 512; g = np.random.default_rng(SEED + sum(map(ord, asset)))
  yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
  def smooth(k, amp):
    c = g.normal(0, 1, (k, k)).astype(np.float32); y0, x0 = (yy * k).astype(int), (xx * k).astype(int); ty, tx = yy * k - y0, xx * k - x0
    return amp * ((c[y0 % k, x0 % k] * (1 - tx) + c[y0 % k, (x0 + 1) % k] * tx) * (1 - ty) + (c[(y0 + 1) % k, x0 % k] * (1 - tx) + c[(y0 + 1) % k, (x0 + 1) % k] * tx) * ty)
  if any(w in a for w in ('wood', 'oak', 'veneer', 'beech', 'walnut', 'pine', 'plank')):
    base = (0.26, 0.15, 0.08) if 'walnut' in a else ((0.45, 0.30, 0.17) if 'oak' in a else (0.52, 0.38, 0.24))
    ph = 2 * math.pi * (xx * 38 + smooth(6, 1.2) + smooth(24, 0.15)); late = np.clip(np.sin(ph), 0, 1) ** 3
    col = np.array(base, np.float32) * (1 - 0.28 * late[..., None]) * (1 + smooth(4, 0.08)[..., None] + 0.03 * g.normal(0, 1, (n, n))[..., None]); rough, h = 0.55, -late
  elif any(w in a for w in ('leather', 'hide')):
    col = np.array((0.30, 0.18, 0.10), np.float32) * (1 + smooth(8, 0.12)[..., None] + smooth(64, 0.05)[..., None]); rough, h = 0.6, smooth(96, 1.0)
  elif 'bark' in a:
    col = np.array((0.16, 0.12, 0.09), np.float32) * (1 + smooth(5, 0.15)[..., None]); rough = 0.85; h = np.abs(np.sin(2 * math.pi * (xx * 14 + smooth(4, 0.6))))
  elif any(w in a for w in ('linen', 'cloth', 'wool', 'fabric', 'terry', 'cotton', 'knit', 'teddy', 'boucle', 'pique')):
    wv = 0.5 + 0.25 * (np.sin(2 * math.pi * xx * 160) + np.sin(2 * math.pi * yy * 160)); col = np.array((0.62, 0.58, 0.52), np.float32) * (0.9 + 0.1 * wv[..., None]) * (1 + smooth(6, 0.05)[..., None]); rough, h = 0.85, wv
  else:   # stone, plaster, clay and anything unknown
    col = np.array((0.55, 0.52, 0.48), np.float32) * (1 + smooth(6, 0.08)[..., None] + 0.04 * g.normal(0, 1, (n, n))[..., None]); rough, h = 0.8, smooth(48, 1.0)
  if tint is not None: col = col * np.array(tint, np.float32)
  col = np.clip(col, 0, 1); col = np.where(col <= 0.0031308, 12.92 * col, 1.055 * col ** (1 / 2.4) - 0.055)
  if target is not None: col = np.clip(col * np.array(target, np.float32) / np.maximum(col.reshape(-1, 3).mean(0), 1e-3), 0, 1)   # 15 Dec: target is a DISPLAY mean (as scan_mat grades the sRGB pixels); applied before the sRGB step it lifted a 0.42 grey to 0.68 and offline fabric failed glb_audit albedo
  m = image_mat(name, np.dstack([col, np.ones((n, n), np.float32)]).astype(np.float32), np.full((n, n), rough, np.float32), spec=spec, nrm=height_to_normal(h, 1.5).astype(np.float32))
  m['tile'] = 0.5; info['sources'].append('offline:' + asset); return m
def height_to_normal(h, strength):
  gy, gx = np.gradient(h); n = np.dstack([-gx * strength, gy * strength, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
  return np.dstack([n * 0.5 + 0.5, np.ones_like(h)])

# ---------------------------------------------------------------- geometry
def uv_project(bm, tile, grain=None, off=None, rot=0.0):
  """box projection in metres / tile. grain = index of the axis the texture's V follows (wood grain), else dominant-normal box."""
  uvl = bm.loops.layers.uv.verify(); off = off or (rnd.random(), rnd.random()); c_, s_ = math.cos(rot), math.sin(rot)
  keep = bm.faces.layers.int.get('uvkeep')   # 15 Dec: faces that carry their own unwrap (swept armchair arms) keep it
  for f in bm.faces:
    if keep is not None and f[keep]: continue
    n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
    if grain is None or a == grain: ax = [i for i in range(3) if i != a]   # 13 Dec (devices 8033d957): end faces across the grain got V = grain (constant): UVs collapsed to a line (glb_audit uvstretch)
    else:
      others = [i for i in range(3) if i != grain]; ax = [max(others, key=lambda i: 1 - abs(n[i])), grain]
    for l in f.loops:
      u, v = l.vert.co[ax[0]] / tile, l.vert.co[ax[1]] / tile
      l[uvl].uv = (u * c_ - v * s_ + off[0], u * s_ + v * c_ + off[1])
def mesh_obj(name, bm, mat, parent=None, smooth=True, uv=True, grain=None, mats=None):
  bm.normal_update()
  if uv: uv_project(bm, mat.get('tile', 1.0) if mat else 1.0, grain)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
  for m_ in (mats or [mat]): me.materials.append(m_)
  for p in me.polygons: p.use_smooth = smooth
  if parent: o.parent = parent
  return o
def bm_box(sx, sy, sz, c=(0, 0, 0), bevel=0.0, seg=2):
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
  for v in bm.verts: v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) + Vector(c)
  if bevel > 0: bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
  return bm
def bm_round_box(sx, sy, sz, c=(0, 0, 0), r=0.03, n=8):
  """rounded box with an even grid over every face (bm_box keeps big flat quads, so cushion crowns and sags had no
  vertices to move: 13 Dec, armchair/sofa cushions read as hard slabs)"""
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=n, use_grid_fill=True)
  h = Vector((sx / 2, sy / 2, sz / 2)); r = min(r, *(h * 0.95)); inner = h - Vector((r, r, r))
  for v in bm.verts:
    p_ = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)); q_ = Vector([max(-inner[i], min(inner[i], p_[i])) for i in range(3)]); d_ = p_ - q_
    v.co = (q_ + d_.normalized() * r if d_.length > 1e-9 else p_) + Vector(c)
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bm.normal_update(); return bm
def bm_merge(dst, src):
  me = bpy.data.meshes.new('tmp'); src.to_mesh(me); src.free(); dst.from_mesh(me); bpy.data.meshes.remove(me); return dst
def bm_taper_leg(p0, p1, w0, w1, bevel=0.003, round_=False, seg=12):
  """square (or round) leg from p0 (w0 wide) to p1 (w1 wide)"""
  bm = bmesh.new(); d = Vector(p1) - Vector(p0); L = d.length; q = d.to_track_quat('Z', 'Y')
  if round_:
    rows = [[bm.verts.new(Vector(p0) + q @ Vector((math.cos(2 * math.pi * k / seg) * w / 2, math.sin(2 * math.pi * k / seg) * w / 2, z))) for k in range(seg)] for z, w in ((0, w0), (L, w1))]
    for k in range(seg): bm.faces.new((rows[0][k], rows[0][(k + 1) % seg], rows[1][(k + 1) % seg], rows[1][k]))
    bm.faces.new(rows[1]); bm.faces.new(rows[0][::-1])
  else:
    rows = [[bm.verts.new(Vector(p0) + q @ Vector((sx * w / 2, sy * w / 2, z))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((0, w0), (L, w1))]
    for k in range(4): bm.faces.new((rows[0][k], rows[0][(k + 1) % 4], rows[1][(k + 1) % 4], rows[1][k]))
    bm.faces.new(rows[1]); bm.faces.new(rows[0][::-1])
    if bevel > 0: bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
  return bm
def bm_turned(p0, p1, prof, seg=16, rfun=None):
  """lathe-turned part from p0 to p1: prof [(t 0..1 along the axis, diameter), ...] (15 Dec: plain cylinder spokes,
  legs and maidens read as dowels; turned beads and bellies are what old wheels and chairs show). Ends capped."""
  bm = bmesh.new(); d = Vector(p1) - Vector(p0); L = d.length; q = d.to_track_quat('Z', 'Y'); rows = []
  for t, w in prof:
    rr = [w / 2 * (rfun(2 * math.pi * k / seg, t) if rfun else 1.0) for k in range(seg)]
    rows.append([bm.verts.new(Vector(p0) + q @ Vector((math.cos(2 * math.pi * k / seg) * rr[k], math.sin(2 * math.pi * k / seg) * rr[k], t * L))) for k in range(seg)])
  for j in range(len(rows) - 1):
    for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  bm.faces.new(rows[-1]); bm.faces.new(rows[0][::-1])
  return bm
def bm_tube(pts, r, seg=16, caps=True):
  """one continuous tube swept along a polyline (frames carried along the path): no gaps or beads at the joints"""
  bm = bmesh.new(); rows = []; prev_n = None
  for i, p in enumerate(pts):
    t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
    if prev_n is None: prev_n = t.orthogonal().normalized()
    n = (prev_n - t * prev_n.dot(t)).normalized(); b = t.cross(n); prev_n = n
    rows.append([bm.verts.new(p + (n * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
  for j in range(len(rows) - 1):
    for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  if caps: bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
  return bm
def bm_lathe(prof, seg=64, rfun=None, closed_top=False):
  """surface of revolution through profile [(r, z), ...] (outer surface bottom->top, then inner back down if given).
  rfun(theta, z, r) -> r' lets hand-made things be uneven."""
  bm = bmesh.new(); rows = []
  for r, z in prof:
    row = []
    for k in range(seg):
      t = 2 * math.pi * k / seg; rr = rfun(t, z, r) if rfun else r
      row.append(bm.verts.new((math.cos(t) * rr, math.sin(t) * rr, z)))
    rows.append(row)
  for j in range(len(rows) - 1):
    for k in range(seg):
      a, b = rows[j], rows[j + 1]
      if prof[j][0] < 1e-5 and prof[j + 1][0] < 1e-5: continue
      bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
  return bm

def cr_profile(P, n):   # 13 Dec: Catmull-Rom through lathe profile points, n rows per span (straight rows read as a faceted pot in the precheck shots)
  out = []
  for i in range(len(P) - 1):
    p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
    for k in range(n):
      t = k / n; out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
  return out + [P[-1]]
def empty(name, loc=(0, 0, 0), parent=None, tw=None):
  e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc
  if parent: e.parent = parent
  if tw is not None: e['tw'] = json.dumps(tw)
  return e

ROOT = empty(ID); USES = []; META = {}
def use_point(name, loc, use, **kw):
  d = {'use': use}; d.update(kw); USES.append(dict(name='use_' + name, **d)); return empty('use_' + name, loc, ROOT, d)

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'contents.py')).read())   # CONTENTS + c_* builders

# ---------------------------------------------------------------- procedural textures that have no scan
def end_grain(n=1024, rings=38, heart=(0.50, 0.36, 0.24), sap=(0.66, 0.55, 0.40), bark=(0.20, 0.15, 0.11), bark_w=0.05, checks=5, grey=0.42):   # owner preview 11 Dec: a dark sharp heartwood read as a HOLE in the stool top; sat-on tops weather grey-tan
  """sawn/chopped end of a log: growth rings (eccentric, wobbly), heartwood/sapwood, radial drying checks, bark rim,
  weathered grey. Returns rgba, roughness, normal."""
  y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; cx, cy = rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12)
  ang = np.arctan2(y - cy, x - cx); r = np.hypot(x - cx, y - cy)
  wob = sum(rnd.uniform(0.01, 0.03) * np.sin(k * ang + rnd.uniform(0, 6.28)) for k in (2, 3, 5, 7))
  rr = r * (1 + wob); edge = np.hypot(x, y) * (1 + 0.02 * np.sin(5 * np.arctan2(y, x) + 1))
  g = np.cumsum(np.array([rnd.uniform(0.6, 1.4) for _ in range(rings)])); g = g / g[-1] * (1 - bark_w)
  ph = np.interp(rr, np.concatenate([[0], g]), np.arange(rings + 1))
  late = np.clip((np.mod(ph, 1.0) - 0.72) / 0.28, 0, 1) ** 1.5      # dark latewood at the end of each year
  hw = np.clip((0.5 - rr) / 0.3, 0, 1) ** 1.5   # heartwood fades out over many rings, no sharp edge
  base = np.array(sap) * (1 - hw[..., None]) + np.array(heart) * hw[..., None]
  col = base * (1 - 0.32 * late[..., None])
  fine = np.random.default_rng(SEED).normal(0, 1, (n, n)); fine = (fine + np.roll(fine, 1, 0) + np.roll(fine, 1, 1)) / 3
  col *= (1 + 0.05 * fine[..., None])
  # radial checks: thin dark wedges from the rim inward
  ck = np.zeros_like(r)
  for _ in range(checks):
    a0 = rnd.uniform(-math.pi, math.pi); depth = rnd.uniform(0.25, 0.7); w = rnd.uniform(0.004, 0.012)
    da = np.angle(np.exp(1j * (ang - a0))); wedge = np.abs(da) * r < w * (rr - (1 - depth)) / depth
    ck = np.maximum(ck, (wedge & (rr > 1 - depth)).astype(np.float32))
  col *= (1 - 0.75 * ck[..., None])
  # weathering: grey toward the rim (end grain greys fastest at the sapwood)
  l_ = col @ np.array([0.2126, 0.7152, 0.0722]); gw = grey * np.clip(rr / (1 - bark_w), 0, 1)[..., None]
  col = col * (1 - gw) + (l_[..., None] * np.array([1.0, 0.97, 0.92]) * 0.9) * gw
  barkm = edge > (1 - bark_w); col[barkm] = np.array(bark) * (1 + 0.15 * fine[barkm][:, None])
  h = -0.6 * late - 3.0 * ck + 0.4 * fine * 0.3
  rough = np.clip(0.75 + 0.1 * late + 0.1 * ck, 0.45, 1).astype(np.float32)
  rgba = np.dstack([np.clip(col, 0, 1), np.ones_like(r)]).astype(np.float32)
  return rgba, rough, height_to_normal(h, 2.0).astype(np.float32)

# ---------------------------------------------------------------- recipes
def finish_static(objs):
  for o in objs:
    if o.parent is None: o.parent = ROOT
  return objs

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modern.py')).read())   # MODERN_RECIPES: the later-era appliance family

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'camp.py')).read())   # CAMP_RECIPES: the era I camp family (hearth, food, flint, beads)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rooms.py')).read())   # ROOM_RECIPES: items the buildings' room kits ask for (workbench, ward bed, waiting seats)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'decor.py')).read())   # decor (13 Dec, buildings: rooms read empty): plants, vases, books, fruit bowl, cushions, clocks

if RECIPE in MODERN_RECIPES:
  MODERN_RECIPES[RECIPE]()
elif RECIPE in CAMP_RECIPES:
  CAMP_RECIPES[RECIPE]()
elif RECIPE in ROOM_RECIPES:
  ROOM_RECIPES[RECIPE]()

elif RECIPE == 'log_stool':
  # era I seat (13 Dec owner "Rethink fully": the old chopped-top round read as a tree stump in the ground). A log
  # section cut to seat height: flat-dressed top with a shallow sitting dish, the bark edge trimmed to a chamfer so the
  # pale sapwood ring shows, a carved hand-hold on one side to lift and carry it, flat underside. Bark on, drying checks
  # in the end grain. Seat 0.42-0.45 m, 0.34-0.40 m across.
  R = rnd.uniform(0.18, 0.205); H = rnd.uniform(0.42, 0.45); seg = 128; nz = 64; CH = 0.02   # CH: chamfer height at the rim
  bark = scan_mat('bark', os.environ.get('BARK', 'jolcham_oak_bark_01')   # 13 Dec CPU precheck: -8.1 vs bark_brown_01 -8.6, pine -9.4
                   , '2k', rough_min=0.6, sat=0.55, tint=(0.94, 0.94, 0.96))   # hh1: bark centre saturation z +4.3 vs real stump seats (grey-brown)
  eg_rgba, eg_r, eg_n = end_grain(heart=(0.40, 0.31, 0.22), sap=(0.47, 0.41, 0.32), grey=0.65, checks=8);   # 13 Dec CPU precheck -8.6: the pale fresh-sawn top read as CG; a seat in use is grey and checked
  top = image_mat('end_grain', eg_rgba, eg_r, spec=0.25, nrm=eg_n); top['tile'] = 2 * R * 1.04
  carve = scan_mat('carved log wood', 'rough_wood', '1k', rough_min=0.6, sat=0.7, target=(0.34, 0.25, 0.16))   # handled, darkened by hands and smoke
  ov = rnd.uniform(0.94, 1.0); ph = [rnd.uniform(0, 6.28) for _ in range(6)]; t0 = -math.pi / 2 + 0.55   # t0: hand-hold side, front right (seen in the shots)
  def dang(t): return math.atan2(math.sin(t - t0), math.cos(t - t0))
  def grip(t, z):   # carved hand-hold: a rounded pocket 0.16 m wide, 0.07 m tall, 0.035 m deep, 0.06-0.13 m below the seat
    u = dang(t) / 0.42; w = (z - (H - 0.095)) / 0.045
    if os.environ.get('LOG_GRIP', '0') != '1' or abs(u) >= 1 or abs(w) >= 1: return 0.0   # 13 Dec: the carved pocket read as a pasted square hole; off by default
    lip = (1 - w * w) ** 0.7 * (1 + 0.6 * max(0, w))   # deepest just under the top lip, where fingers hook in
    return 0.04 * max(0, 1 - u * u) ** 1.2 * min(1, lip) + 0.0015 * noise.noise(Vector((t * 9, z * 60, 0)))
  def rad(t, z):   # oval, slightly lumpy trunk, nearly straight (a cut section, no root flare)
    return R * (1 + 0.03 * math.sin(3 * t + ph[0]) + 0.018 * math.sin(5 * t + ph[1]) + 0.012 * math.sin(2 * t + ph[2]) * z / H) * (ov if abs(math.sin(t)) > 0.5 else 1)
  bm = bmesh.new(); rows = []
  for j in range(nz + 1):
    row = []
    for k in range(seg):
      t = 2 * math.pi * k / seg; z = j / nz * (H - CH); rr_ = rad(t, z) - grip(t, z); row.append(bm.verts.new((math.cos(t) * rr_, math.sin(t) * rr_, z)))
    rows.append(row)
  for j in range(nz):
    for k in range(seg):
      f = bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
      tc = 2 * math.pi * (k + 0.5) / seg; zc = (j + 0.5) / nz * (H - CH); f.material_index = 1 if grip(tc, zc) > 0.012 else 0   # carved pocket shows wood, not bark (bark rim left round it)
  bm.faces.new(rows[0][::-1])   # sawn underside: closed, so volume/mass/stability can be measured
  uvl = bm.loops.layers.uv.verify(); tile = bark['tile']; C = 2 * math.pi * R
  for f in bm.faces:
    ks = [int(round(math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi) * seg)) % seg for l in f.loops]
    wrap = max(ks) - min(ks) > seg / 2
    for l, k in zip(f.loops, ks):
      kk = k + seg if wrap and k < seg / 2 else k
      l[uvl].uv = (kk / seg * C / tile, l.vert.co.z / tile)
  me = bpy.data.meshes.new('stool_bark'); bm.to_mesh(me); bm.free(); side = bpy.data.objects.new(ID + '_bark', me); sc.collection.objects.link(side); me.materials.append(bark); me.materials.append(carve)
  for p in me.polygons: p.use_smooth = True
  # top: flat-dressed, a 7 mm sitting dish, and the chamfer down to the bark (sapwood ring) at the rim
  bm = bmesh.new(); NR = 30; rws = []
  def ztop(fr, rr, rim):   # fr = r / rim radius
    z = H - 0.007 * max(0, 1 - (fr / 0.7) ** 2) ** 2 + 0.0008 * noise.noise(Vector((rr * 9, fr * 9, 0)))
    d = rim - rr
    return z - (CH - d / 0.018 * CH) if d < 0.018 else z
  cen = bm.verts.new((0, 0, ztop(0, 0, R)))
  for j in range(1, NR + 1):
    row = []
    for k in range(seg):
      t = 2 * math.pi * k / seg; rim = rad(t, H - CH); fr = j / NR; rr_ = rim * fr; row.append(bm.verts.new((math.cos(t) * rr_, math.sin(t) * rr_, ztop(fr, rr_, rim))))
    rws.append(row)
  for k in range(seg): bm.faces.new((cen, rws[0][k], rws[0][(k + 1) % seg]))
  for j in range(NR - 1):
    for k in range(seg): bm.faces.new((rws[j][k], rws[j + 1][k], rws[j + 1][(k + 1) % seg], rws[j][(k + 1) % seg]))
  uvl = bm.loops.layers.uv.verify(); s_ = top['tile']
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = (0.5 + l.vert.co.x / s_, 0.5 + l.vert.co.y / s_)
  me = bpy.data.meshes.new('stool_top'); bm.to_mesh(me); bm.free(); to = bpy.data.objects.new(ID + '_top', me); sc.collection.objects.link(to); me.materials.append(top)
  for p in me.polygons: p.use_smooth = True
  finish_static([side, to]); info['parts'] += ['bark', 'top']
  use_point('sit', (0, 0, H - 0.004), 'sit', seat_h=round(H - 0.004, 3), facing=None, radius=0.3)
  use_point('carry', (math.cos(t0) * (R + 0.25), math.sin(t0) * (R + 0.25), 0.0), 'carry', grip=[round(math.cos(t0) * (R - 0.01), 3), round(math.sin(t0) * (R - 0.01), 3), round(H - 0.01, 3)])
  META.update(era='I', type='stool', mass_kg=round(math.pi * R * R * H * 650, 1))

elif RECIPE == 'carved_bowl':
  # era I/II bowl adzed and scraped from a half log: thick, slightly oval, grain across, gouge facets inside, flat foot.
  Dm = rnd.uniform(0.24, 0.30); Hh = Dm * rnd.uniform(0.40, 0.45); wall = 0.009; foot = Dm * 0.36; ov = rnd.uniform(0.9, 0.97)   # hh1: held share 0.28 < 0.3 (too shallow for a food bowl), so deeper
  wood = scan_mat('wood', os.environ.get('WOOD', 'fine_grained_wood'), '2k', rough_min=0.5, sat=0.9, tint=(0.82, 0.78, 0.74))
  ph = [rnd.uniform(0, 6.28) for _ in range(4)]
  def rf(t, z, r):
    return r * (1 + 0.025 * math.sin(2 * t + ph[0]) + 0.012 * math.sin(3 * t + ph[1])) * (ov if True else 1) ** abs(math.sin(t))
  N = 18; R = Dm / 2
  outer = [(foot / 2 * 0.98, 0.0)] + [(foot / 2 + (R - foot / 2) * math.sin(math.pi / 2 * (i / N)) ** 0.8, 0.006 + (Hh - 0.006) * (1 - math.cos(math.pi / 2 * i / N)) ** 0.9) for i in range(1, N + 1)]
  outer = [(0.0, 0.0)] + outer
  rimz = Hh; inner = [(R - wall * 0.9, rimz - 0.002)] + [((R - wall) * math.sin(math.pi / 2 * (1 - i / N)) ** 0.85, rimz - (Hh - 0.022) * (1 - math.cos(math.pi / 2 * i / N * 0.999)) ** 0.75 - 0.002) for i in range(1, N + 1)] + [(0.0, 0.022)]
  bm = bm_lathe(outer + inner, 72, rf)
  # gouge facets inside (scalloped tool marks) + faint ones outside
  for v in bm.verts:
    rr = math.hypot(v.co.x, v.co.y); inside = v.co.z > 0.02 and rr < R - wall * 0.5 and v.co.z < rimz - 0.003 and v.normal.z >= -2
    vor = noise.voronoi(Vector((v.co.x * 38, v.co.y * 38, v.co.z * 38 + SEED)))[0][0]
    dep = 0.0012 * min(1.0, vor ** 2 * 3)
    nrm = Vector((-v.co.x, -v.co.y, 0.6)).normalized() if inside else Vector((v.co.x, v.co.y, -0.3)).normalized()
    v.co += nrm * (dep if inside else dep * 0.4)
  bm.normal_update(); o = mesh_obj(ID + '_body', bm, wood, grain=0)
  # mark inner faces (z inside cavity) as a separate seam? keep one material; the inner is darker from use: vertex-free.
  finish_static([o]); info['parts'] += ['body']
  use_point('hold', (0, 0, Hh * 0.5), 'hold', grip='two_hands'); use_point('pour', (R, 0, Hh), 'pour', holds_l=None)
  Ri = R - wall; ir_ = sorted(inner, key=lambda p: p[0]); c_berries('berries', ROOT, (0, 0, 0), R=Ri * 0.62, zfun=lambda rr: float(np.interp(rr, [p[0] for p in ir_], [p[1] for p in ir_])) - 0.001)   # heap rests on the inner wall
  META.update(era='I', type='bowl')

elif RECIPE == 'hide_bed':
  # era I bed: a low frame of four bark-on logs on the floor, packed with dried bracken/grass, two tanned hides and a
  # fleece on top (excavated/reconstructed neolithic & iron age box beds). Lie point + sit-on-edge point.
  L, W = rnd.uniform(1.95, 2.1), rnd.uniform(0.95, 1.1); r_log = rnd.uniform(0.07, 0.085)
  bark = scan_mat('bark', 'bark_brown_01', '2k', rough_min=0.6, sat=0.55, tint=(0.80, 0.78, 0.78)); fill = scan_mat('fill', 'reed_roof_03', '2k', rough_min=0.6, sat=0.8, tint=(0.8, 0.72, 0.6))
  hide = scan_mat('hide tanned', 'brown_leather', '2k', rough_min=0.6, sat=0.55, mottle=0.18, target=(0.47, 0.35, 0.24))
  hide2 = scan_mat('hide smoked', 'brown_leather', '2k', rough_min=0.6, sat=0.55, mottle=0.25, target=(0.34, 0.25, 0.16)); fleece = scan_mat('fleece', 'curly_teddy_natural', '2k', rough_min=0.7)
  parts = []
  # REDO 13 Dec (owner: odd log frame): the end logs no longer ride on top of the side logs like a raft. All four lie
  # on the floor at one height, end logs butted between the side logs (side logs run 10 cm past them, as at a log
  # wall corner), axe-cut pale ends instead of bark caps, and split stakes driven in beside them keep the frame square.
  cutw = scan_mat('cut log end wood', 'rough_wood', '1k', rough_min=0.6, sat=0.6, target=(0.40, 0.30, 0.19))
  r_e = r_log * 0.9; ye = W / 2 - r_log - 0.003
  for (x0, y0, x1, y1, r_, ext) in ((-L / 2, -W / 2, L / 2, -W / 2, r_log, 0.06), (-L / 2, W / 2, L / 2, W / 2, r_log, 0.06),
                                    (-L / 2 + 0.05 + r_e, -ye, -L / 2 + 0.05 + r_e, ye, r_e, 0.0), (L / 2 - 0.05 - r_e, -ye, L / 2 - 0.05 - r_e, ye, r_e, 0.0)):
    zc = r_ * 0.92
    p0 = Vector((x0, y0, zc)); p1 = Vector((x1, y1, zc)); d = p1 - p0; Lg = d.length + 2 * ext; q = d.to_track_quat('Z', 'Y'); c0 = p0 - d.normalized() * ext
    bm = bmesh.new(); seg = 14; nl = 16; rows = []; ph_ = rnd.uniform(0, 6)
    for j in range(nl + 1):
      zz = Lg * j / nl; row = []
      for k in range(seg):
        a = 2 * math.pi * k / seg; rr = r_ * (1 - 0.12 * j / nl) * (1 + 0.04 * math.sin(3 * a + ph_ + j * 0.3))
        row.append(bm.verts.new(c0 + q @ Vector((math.cos(a) * rr, math.sin(a) * rr, zz + (0.02 * math.sin(j + ph_) if 0 < j < nl else 0.004 * math.sin(2 * a + ph_))))))   # ends: flat axe cut, slightly uneven
      rows.append(row)
    for j in range(nl):
      for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
    e0 = bm.faces.new(rows[0][::-1]); e1 = bm.faces.new(rows[-1]); e0.material_index = e1.material_index = 1
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
      for l in f.loops:
        loc = q.inverted() @ (l.vert.co - c0); a = math.atan2(loc.y, loc.x)
        l[uvl].uv = (((a + math.pi) * r_ / bark['tile'], loc.z / bark['tile']) if f.material_index == 0 else (loc.x / 0.3 + 0.5, loc.y / 0.3 + 0.5))
    for f in bm.faces:   # 13 Dec glb_audit uvstretch: the atan2 seam face ran u from the far end back to 0: unwrap it by one turn
      if f.material_index == 0:
        us_ = [l[uvl].uv[0] for l in f.loops]; per = 2 * math.pi * r_ / bark['tile']
        if max(us_) - min(us_) > per / 2:
          for l in f.loops:
            if l[uvl].uv[0] < per / 2: l[uvl].uv = (l[uvl].uv[0] + per, l[uvl].uv[1])
    me = bpy.data.meshes.new('log'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(ID + '_log%d' % len(parts), me); sc.collection.objects.link(o); me.materials.append(bark); me.materials.append(cutw)
    for p in me.polygons: p.use_smooth = True
    parts.append(o)
  stake_m = scan_mat('split stake wood', 'rough_wood', '1k', rough_min=0.6, sat=0.6, target=(0.30, 0.22, 0.14))
  for (sx_, sy_) in [(sx * (L / 2 - 0.25), sy * (W / 2 + r_log + 0.022)) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * (L / 2 - 0.05 + 0.022 + 0.0), sy * (W / 2 - r_log - 0.18)) for sx in (-1, 1) for sy in (-1, 1)]:
    # split stake: half-round section, axe-pointed top, slight lean; stands on the floor touching the log
    hgt = rnd.uniform(0.17, 0.21); st = bmesh.new(); ring_ = []
    for j, (zz, sc_) in enumerate(((0, 1.0), (hgt * 0.8, 0.97), (hgt, 0.25))):
      ring_.append([st.verts.new((sx_ + 0.022 * sc_ * math.cos(math.pi * k / 7) * (1 if abs(sx_) > L / 2 - 0.1 else 1), sy_ + 0.022 * sc_ * math.sin(math.pi * k / 7) * 0.6, zz)) for k in range(15)])
    for j in range(2):
      for k in range(14): st.faces.new((ring_[j][k], ring_[j][k + 1], ring_[j + 1][k + 1], ring_[j + 1][k]))
      st.faces.new((ring_[j][14], ring_[j][0], ring_[j + 1][0], ring_[j + 1][14]))
    st.faces.new(ring_[0][::-1]); st.faces.new(ring_[-1])
    parts.append(mesh_obj(ID + '_stake%d' % len(parts), st, stake_m, grain=2))
  # bracken/grass filling: lumpy slab inside the frame, a little higher in the middle
  ztop_fill = 2 * r_log * 0.95 + 0.03; FX = L / 2 - 0.05 - 1.6 * r_e   # fill packs up to the end logs
  bm = bmesh.new(); nx, ny = 40, 22; vs = {}
  for i in range(nx + 1):
    for j in range(ny + 1):
      x = -FX + 2 * FX * i / nx; y = -W / 2 + 0.05 + (W - 0.1) * j / ny
      e = min(i, nx - i, j, ny - j) / 3.0; z = 0.02 + (ztop_fill - 0.02) * min(1, e) + 0.015 * noise.noise(Vector((x * 6, y * 6, SEED)))
      vs[i, j] = bm.verts.new((x, y, z))
  for i in range(nx):
    for j in range(ny): bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
  parts.append(mesh_obj(ID + '_fill', bm, fill))
  # hides: support heightfield (fill + logs) on a 1.5 cm grid; each hide relaxes over it like heavy cloth
  # (z = max(support, blur(z) - sag)), so it bridges the logs and droops to the floor beyond them; folds from noise.
  gs = 0.015; GX = np.arange(-L / 2 - 0.35, L / 2 + 0.35, gs); GY = np.arange(-W / 2 - 0.35, W / 2 + 0.35, gs)
  XX, YY = np.meshgrid(GX, GY, indexing='ij'); SUP = np.zeros_like(XX)
  inside = (np.abs(XX) < FX) & (np.abs(YY) < W / 2 - 0.05)
  ex = np.minimum((FX - np.abs(XX)) / (2 * FX) * nx, (W / 2 - 0.05 - np.abs(YY)) / (W - 0.1) * ny) / 3.0
  fnz = np.array([[noise.noise(Vector((x * 6, y * 6, SEED))) for y in GY] for x in GX], np.float32)   # same lumps as the fill mesh
  SUP[inside] = (0.02 + (ztop_fill - 0.02) * np.minimum(1, ex) + 0.015 * fnz + 0.006)[inside]
  for (yy_, r_) in ((-W / 2, r_log), (W / 2, r_log)):
    d_ = np.abs(YY - yy_); m_ = (d_ < r_) & (np.abs(XX) < L / 2 + 0.06); SUP[m_] = np.maximum(SUP[m_], (r_ * 0.92 + np.sqrt(np.maximum(0, r_ * r_ - d_ * d_)))[m_])
  for xx_ in (-L / 2 + 0.05 + r_e, L / 2 - 0.05 - r_e):
    d_ = np.abs(XX - xx_); m_ = (d_ < r_e) & (np.abs(YY) < ye); SUP[m_] = np.maximum(SUP[m_], (r_e * 0.92 + np.sqrt(np.maximum(0, r_e * r_e - d_ * d_)))[m_])
  def blur(z):
    return (z + np.roll(z, 1, 0) + np.roll(z, -1, 0) + np.roll(z, 1, 1) + np.roll(z, -1, 1)) / 5
  def skin(cx, cy, lx, ly, under, mat, name, thick=0.004, sag=0.0012, folds=0.012, ang=0.0):
    ph_ = [rnd.uniform(0, 6.28) for _ in range(6)]; ca, sa = math.cos(ang), math.sin(ang)
    U = ((XX - cx) * ca + (YY - cy) * sa) / (lx / 2); V = (-(XX - cx) * sa + (YY - cy) * ca) / (ly / 2)
    th = np.arctan2(V, U); rr = np.hypot(U, V * 1.05)
    # outline of a flayed hide: rounded body, four leg lobes at the diagonals, neck and tail stubs, ragged edge
    lim = 0.86 + 0.06 * np.sin(3 * th + ph_[0]) + 0.03 * np.sin(7 * th + ph_[1]) + 0.006 * np.sin(17 * th + ph_[2])
    LOBES = [a0 + rnd.uniform(-0.1, 0.1) for a0 in (0.7, 2.44, -0.7, -2.44)]
    for a0 in LOBES: lim += 0.22 * np.exp(-((np.angle(np.exp(1j * (th - a0)))) / 0.2) ** 2)
    for a0 in (0.0, math.pi): lim += 0.12 * np.exp(-((np.angle(np.exp(1j * (th - a0)))) / 0.16) ** 2)
    keep = rr < lim
    z = np.maximum(SUP, under) + 0.006
    base = z.copy()
    for _ in range(140): z = np.maximum(base, blur(z) - sag)
    fo = np.array([[noise.noise(Vector((x * 7, y * 7, ph_[3]))) for y in GY] for x in GX], np.float32)
    drop = np.clip((z - base) * 0 + (np.maximum(SUP, under) < 0.03) * 1.0, 0, 1)
    z = z + folds * fo * (0.35 + 0.65 * drop)
    z = np.maximum(z, base)   # folds never dip into the layer below (hide-through-hide patches, 11 Dec)
    # mesh on a polar grid whose outer ring IS the outline (a grid cut by a mask gave staircase edges, owner preview
    # 11 Dec); heights sampled bilinearly from the relaxed field
    def lim_f(t):
      v = 0.86 + 0.06 * math.sin(3 * t + ph_[0]) + 0.03 * math.sin(7 * t + ph_[1]) + 0.006 * math.sin(17 * t + ph_[2])
      for a0 in LOBES: v += 0.22 * math.exp(-((math.remainder(t - a0, 2 * math.pi)) / 0.2) ** 2)
      for a0 in (0.0, math.pi): v += 0.12 * math.exp(-((math.remainder(t - a0, 2 * math.pi)) / 0.16) ** 2)
      return v
    def zs(x, y):
      fi = (x - GX[0]) / gs; fj = (y - GY[0]) / gs; i0 = int(min(max(math.floor(fi), 0), len(GX) - 2)); j0 = int(min(max(math.floor(fj), 0), len(GY) - 2))
      tx, ty = min(max(fi - i0, 0), 1), min(max(fj - j0, 0), 1)
      return float(z[i0, j0] * (1 - tx) * (1 - ty) + z[i0 + 1, j0] * tx * (1 - ty) + z[i0, j0 + 1] * (1 - tx) * ty + z[i0 + 1, j0 + 1] * tx * ty)
    NA, NR = 144, 30; bm = bmesh.new(); cen_ = bm.verts.new((cx, cy, zs(cx, cy))); rings = []
    for k in range(1, NR + 1):
      rf = k / NR; row = []
      for m in range(NA):
        t = 2 * math.pi * m / NA; lm = lim_f(t) * (1 + (0.012 * math.sin(41 * t + ph_[4]) if k == NR else 0))   # slightly ragged cut edge
        U_, V_ = rf * lm * math.cos(t), rf * lm * math.sin(t) / 1.05
        x = cx + (U_ * lx / 2) * ca - (V_ * ly / 2) * sa; y = cy + (U_ * lx / 2) * sa + (V_ * ly / 2) * ca
        row.append(bm.verts.new((x, y, zs(x, y))))
      rings.append(row)
    for m in range(NA): bm.faces.new((cen_, rings[0][m], rings[0][(m + 1) % NA]))
    for k in range(NR - 1):
      for m in range(NA): bm.faces.new((rings[k][m], rings[k + 1][m], rings[k + 1][(m + 1) % NA], rings[k][(m + 1) % NA]))
    bm.normal_update(); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)   # 11 Dec: without normals solidify gave 0 thickness (two coincident layers, world_rules solids FAIL)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, thick))   # grows down along -normal: lift so the slab sits ON the layer below
    return mesh_obj(name, bm, mat), z, keep
  zf = ztop_fill + 0.004
  h1, Z1, K1 = skin(0.05, 0.0, L * 1.08, W * 1.35, 0.0, hide, ID + '_hide1', ang=0.04)
  parts.append(h1); top1 = np.where(K1, Z1 + 0.004, 0)
  h2, Z2, K2 = skin(-0.25, 0.06, L * 0.78, W * 1.1, top1, hide2, ID + '_hide2', ang=-0.1)
  parts.append(h2); top2 = np.maximum(top1, np.where(K2, Z2 + 0.004, 0))
  h3, Z3, K3 = skin(-0.62, -0.04, 0.7, 0.58, top2, fleece, ID + '_fleece', thick=0.03, sag=0.002, folds=0.006, ang=0.3)
  parts.append(h3)
  finish_static(parts); info['parts'] += ['logs', 'fill', 'hides', 'fleece']
  use_point('lie', (0, 0, zf + 0.04), 'lie', head=[-L / 2 + 0.3, 0], length=round(L, 2))
  use_point('sit_edge', (0, -W / 2, 2 * r_log), 'sit', seat_h=round(2 * r_log + 0.02, 3), facing=[0, -1], low=True)
  CONTENTS.append(dict(id='fleece', name='sheepskin fleece to lie on and pull over', kind='tool', uses=['lie', 'cover'], node=ID + '_fleece'))
  META.update(era='I', type='bed')

elif RECIPE == 'dining_chair':
  # modern (era V+) solid-wood dining chair, original design: splayed tapered legs, saddle seat, curved top rail,
  # three back spindles. Seat 0.45 m (EN 1335 / common dining 0.44-0.47), seat 0.44 x 0.42 m, back 0.84 m.
  oak = scan_mat('oak', os.environ.get('WOOD', 'oak_veneer_01'), '2k', rough_min=0.45, spec=0.35)
  oak.name = 'oak oiled'
  SH, SW, SD, BH = 0.45, 0.44, 0.42, 0.84; parts = []
  T = 0.032   # seat thickness
  bm = bm_box(SW, SD, T, (0, 0, SH - T / 2), bevel=0.008, seg=3)
  for v in bm.verts:   # saddle: shallow dish, front edge rolled
    if v.co.z > SH - 0.01: v.co.z -= 0.008 * (1 - (2 * v.co.x / SW) ** 2) * (1 - (2 * (v.co.y + 0.05) / SD) ** 2 if abs(v.co.y) < SD / 2 else 0)
  parts.append(mesh_obj(ID + '_seat', bm, oak, grain=1))
  lx, ly = SW / 2 - 0.035, SD / 2 - 0.035
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_legf%d' % sx, bm_taper_leg((sx * (lx + 0.02), -ly - 0.02, 0), (sx * lx, -ly, SH - T), 0.026, 0.036, round_=True, seg=16), oak, grain=2))
    # back legs rise to the top rail, raked back
    pb = [Vector((sx * (lx + 0.015), ly + 0.06, 0)), Vector((sx * lx, ly, SH - T)), Vector((sx * (lx - 0.01), ly + 0.06, BH - 0.03))]
    parts.append(mesh_obj(ID + '_legb%d' % sx, bm_taper_leg(pb[0], pb[1], 0.028, 0.036, round_=True, seg=16), oak, grain=2))
    parts.append(mesh_obj(ID + '_post%d' % sx, bm_taper_leg(pb[1] - Vector((0, 0, 0.01)), pb[2], 0.036, 0.03, round_=True, seg=16), oak, grain=2))
  # stretchers
  for y_, z_ in ((-ly, 0.16), (ly + 0.02, 0.16)):
    parts.append(mesh_obj(ID + '_str%d' % len(parts), bm_taper_leg((-lx - 0.01, y_, z_), (lx + 0.01, y_, z_), 0.018, 0.018, round_=True), oak, grain=0))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_sstr%d' % sx, bm_taper_leg((sx * (lx + 0.01), -ly, 0.2), (sx * (lx + 0.005), ly + 0.03, 0.2), 0.018, 0.018, round_=True), oak, grain=1))
  # curved top rail
  bm = bmesh.new(); n_ = 20; rows = []
  for i in range(n_ + 1):
    t = i / n_ * 2 - 1; x = t * (lx + 0.02); y = ly + 0.06 + 0.035 * (1 - t * t) + 0.012; z0 = BH - 0.085; z1 = BH
    rows.append([bm.verts.new((x, y + dy, z)) for dy, z in ((-0.011, z0), (0.011, z0), (0.011, z1), (-0.011, z1 - 0.002))])
  for i in range(n_):
    for k in range(4): bm.faces.new((rows[i][k], rows[i][(k + 1) % 4], rows[i + 1][(k + 1) % 4], rows[i + 1][k]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
  bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.004, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
  parts.append(mesh_obj(ID + '_rail', bm, oak, grain=0))
  for k in (-1, 0, 1):
    x = k * 0.085; yb = ly + 0.06 + 0.035 * (1 - (x / (lx + 0.02)) ** 2) + 0.01
    parts.append(mesh_obj(ID + '_spindle%d' % k, bm_taper_leg((x, ly + 0.01, SH - 0.005), (x, yb, BH - 0.08), 0.016, 0.014, round_=True, seg=12), oak, grain=2))
  finish_static(parts); info['parts'] += ['seat', 'legs', 'stretchers', 'rail', 'spindles']
  use_point('sit', (0, -0.02, SH), 'sit', seat_h=SH, facing=[0, -1], back=True)
  META.update(era='V', type='chair', mass_kg=5.5)

elif RECIPE == 'fridge':
  # modern (era VI) upright fridge-freezer, original design: fridge door over a freezer door, recessed full-height
  # pull edge (no bolted handle, no badge), rounded enamel body, dark gasket line, toe grille, lit white interior
  # with glass shelves and door bins. 0.60 x 0.66 x 1.85 m (common upright size).
  # REDO 13 Dec (owner: plain): brushed stainless doors over silver-painted sides, black glass temperature display
  # on the fridge door, hinge cover cap. Stock unchanged (drinks in bins, food on shelves).
  Wd, Dp, Ht = 0.60, 0.66, 1.85; gap = 0.004; Dd = 0.06; zsplit = 0.72; body_d = Dp - Dd
  enamel = flat_mat('body side silver grey enamel', (0.40, 0.41, 0.42), rough=0.32, spec=0.5)
  doorf = brushed_mat('door brushed stainless steel', base=(0.60, 0.60, 0.59))
  capm = flat_mat('hinge cap grey plastic', (0.10, 0.10, 0.11), rough=0.45, spec=0.4)
  liner = flat_mat('liner glossy white plastic', (0.86, 0.87, 0.87), rough=0.22, spec=0.5)
  rubber = flat_mat('gasket rubber', (0.025, 0.025, 0.027), rough=0.65, spec=0.3)
  grille = flat_mat('toe grille plastic', (0.04, 0.04, 0.045), rough=0.5, spec=0.4)
  steel = scan_mat('edge brushed metal', 'metal_plate', '1k', rough_min=0.2, rough_mul=0.7, spec=0.5)
  steel.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1.0
  glass = flat_mat('shelf glass', (0.9, 0.95, 0.93), rough=0.03, spec=0.5, transmission=1.0)
  lamp = flat_mat('lamp diffuser emissive', (0.95, 0.95, 0.95), rough=0.4, emit=((1.0, 0.97, 0.92), 0.0))
  parts = []
  # cabinet: outer shell open at the front, walls 4 cm
  t_ = 0.04; y0 = -Dp / 2 + Dd   # front face of the cabinet
  bm = bm_box(Wd, body_d, Ht - 0.02, (0, y0 + body_d / 2, 0.01 + (Ht - 0.02) / 2), bevel=0.012, seg=4)
  cav = []
  for z_a, z_b in ((0.06, zsplit - 0.03), (zsplit + 0.03, Ht - 0.05)):
    cav.append((z_a, z_b))
  body = mesh_obj(ID + '_cabinet', bm, enamel); parts.append(body)
  # interiors as boolean-free liner boxes: back + sides + top + bottom panels (inward facing), drawn inside the shell
  for z_a, z_b in cav:
    iw, idp, ih = Wd - 2 * t_, body_d - 0.021, z_b - z_a; cx_, cy_ = 0, y0 + 0.001 + idp / 2   # liner reaches the front frame (a 2.4 cm gap there read as solid, world_rules 11 Dec)
    bm = bm_box(iw, idp, ih, (cx_, cy_, z_a + ih / 2), bevel=0.01, seg=3)
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()
    for f in [f for f in bm.faces if f.calc_center_median().y < y0 + t_ and abs(f.normal.y) > 0.9]: bm.faces.remove(f)   # open front (11 Dec: the liner's own front face sealed the compartment)
    parts.append(mesh_obj(ID + '_liner%d' % len(parts), bm, liner))
    # front frame of the cabinet around the opening is the shell front: cut it by drawing the shell front as a frame
  # rebuild the shell front as a frame (outer shell box front face is solid): replace with a frame ring
  me = body.data; bm = bmesh.new(); bm.from_mesh(me)
  front = [f for f in bm.faces if f.normal.y < -0.99 and f.calc_center_median().y < y0 + 0.002]
  bmesh.ops.delete(bm, geom=front, context='FACES')
  for z_a, z_b in ((0.01, cav[0][0]), (cav[0][1], cav[1][0]), (cav[1][1], Ht - 0.01)):
    fb = bm_box(Wd - 0.02, 0.002, z_b - z_a, (0, y0 + 0.001, (z_a + z_b) / 2)); bm_merge(bm, fb)
  for sx in (-1, 1):
    fb = bm_box(t_ - 0.01, 0.002, Ht - 0.02, (sx * (Wd / 2 - t_ / 2), y0 + 0.001, Ht / 2)); bm_merge(bm, fb)
  # liners join the shell: one hollow solid (as separate objects the shell alone read as a closed box and everything
  # on the shelves counted as INSIDE the cabinet, world_rules solids 11 Dec)
  for lo in [o for o in parts if o.name.startswith(ID + '_liner')]:
    bm.faces.ensure_lookup_table(); nf = len(bm.faces); bm.from_mesh(lo.data); bm.faces.ensure_lookup_table()
    for f in bm.faces[nf:]: f.material_index = 1
    parts.remove(lo); bpy.data.objects.remove(lo)
  me.materials.append(liner)
  bm.to_mesh(me); bm.free()
  for p in me.polygons: p.use_smooth = True
  # shelves (glass on a thin rim), crisper drawer, lamp
  zc0, zc1 = cav[1]
  FC = 0.125; sd_ = body_d - t_ - FC - 0.01   # fittings start behind the door bins' swing (use_check 11 Dec: bins hit shelf rims)
  for k, zz in enumerate((zc0 + 0.25, zc0 + 0.50, zc0 + 0.76)):
    parts.append(mesh_obj(ID + '_shelf%d' % k, bm_box(Wd - 2 * t_ - 0.006, sd_, 0.005, (0, y0 + FC + sd_ / 2, zz), bevel=0.0015), glass))
    parts.append(mesh_obj(ID + '_shelfrim%d' % k, bm_box(Wd - 2 * t_ - 0.006, 0.012, 0.012, (0, y0 + FC + 0.006, zz), bevel=0.003), liner))
  parts.append(mesh_obj(ID + '_crisper', bm_box(Wd - 2 * t_ - 0.01, sd_, 0.2, (0, y0 + FC + sd_ / 2, zc0 + 0.11), bevel=0.01), liner))
  parts.append(mesh_obj(ID + '_lamp', bm_box(0.12, 0.05, 0.012, (0, y0 + FC + 0.05, zc1 - 0.007), bevel=0.004), lamp))
  for k, zz in enumerate((cav[0][0] + 0.2, cav[0][0] + 0.42)):
    parts.append(mesh_obj(ID + '_fzshelf%d' % k, bm_box(Wd - 2 * t_ - 0.006, sd_, 0.004, (0, y0 + FC + sd_ / 2, zz), bevel=0.0015), glass))
  parts.append(mesh_obj(ID + '_grille', bm_box(Wd - 0.06, 0.01, 0.05, (0, y0 - 0.002, 0.035), bevel=0.004), grille))
  parts.append(mesh_obj(ID + '_hingecap', bm_box(0.06, Dd + 0.03, 0.014, (Wd / 2 - 0.03, y0 - Dd / 2 + 0.015, Ht + 0.0072), bevel=0.004), capm))   # top hinge cover (above the door top: swings clear)
  finish_static(parts)
  # doors: hinge on the right edge (seen from the front), opening to 110 deg. Door = enamel slab with a recessed pull
  # channel on the left edge (brushed metal strip), gasket ring on its back, liner panel and bins inside.
  def door(name, z_a, z_b, bins):
    hx, hy = Wd / 2 - 0.004, y0 - 0.002     # parts below are laid out relative to this point...
    px_, py_ = Wd / 2, y0 - Dd + 0.004      # ...but the hinge pin sits at the door's FRONT outer corner, as on real fridges:
    # with the pin on the door-face plane, everything inside the door's thickness swings clear of the cabinet side
    # (use_check 11 Dec: a pin on the cabinet face drove the bins and gasket through the side wall at 10-50 deg)
    hinge = empty(ID + '_' + name, (px_, py_, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 110,
                                                        'mass_kg': 9 if name == 'door_fridge' else 6, 'seal': 'magnetic gasket'})
    dps = []; dw = Wd - gap; dh = z_b - z_a - gap
    bm = bm_box(dw, Dd - 0.008, dh, (-dw / 2 - 0.002, -(Dd - 0.008) / 2 - 0.006, z_a + gap / 2 + dh / 2), bevel=0.014, seg=5)
    dps.append(mesh_obj(ID + '_%s_slab' % name, bm, doorf, parent=hinge))
    yfr = -Dd + 0.002   # door front face (local)
    if name == 'door_fridge':   # temperature display: black glass with lit digits and two touch marks
      zd = z_b - 0.22; xd = -dw / 2 - 0.002
      dps.append(mesh_obj(ID + '_%s_display' % name, bm_box(0.11, 0.004, 0.05, (xd, yfr - 0.002, zd), bevel=0.0015), mat_once('dispglass', lambda: flat_mat('display black glass', (0.012, 0.012, 0.014), rough=0.06, spec=0.5)), parent=hinge))
      lit = mat_once('displit', lambda: flat_mat('display digits emissive', (0.85, 0.92, 1.0), rough=0.4, emit=((0.75, 0.88, 1.0), 2.0)))
      for (sx_, sz_, dx_, dz_) in ((0.003, 0.018, -0.022, 0.004), (0.012, 0.003, -0.016, 0.0), (0.003, 0.024, -0.010, 0.002), (0.004, 0.004, 0.0, 0.011), (0.010, 0.003, 0.03, -0.012), (0.010, 0.003, 0.03, 0.012)):
        dps.append(mesh_obj(ID + '_%s_digit%d' % (name, len(dps)), bm_box(sx_, 0.001, sz_, (xd + dx_, yfr - 0.0045, zd + dz_)), lit, parent=hinge))
    hl = min(0.42, dh * 0.55); hz = (z_a + gap / 2 + dh * 0.12 + hl / 2) if name == 'door_fridge' else (z_b - gap / 2 - dh * 0.12 - hl / 2)
    hxp = -dw + 0.045; hy_ = -Dd + 0.006 - 0.045
    dps.append(mesh_obj(ID + '_%s_handle' % name, bm_taper_leg((hxp, hy_, hz - hl / 2), (hxp, hy_, hz + hl / 2), 0.022, 0.022, bevel=0.0, round_=True, seg=20), steel, parent=hinge))
    for zz_ in (hz - hl / 2 + 0.03, hz + hl / 2 - 0.03):
      dps.append(mesh_obj(ID + '_%s_standoff%d' % (name, len(dps)), bm_taper_leg((hxp, hy_, zz_), (hxp, -Dd + 0.008, zz_), 0.016, 0.018, round_=True, seg=16), steel, parent=hinge))
    # gasket: a ring on the back face
    gw, gh = dw - 0.02, dh - 0.02; zc = z_a + gap / 2 + dh / 2; xc = -dw / 2 - 0.002
    for (sx_, sz_, cx__, cz__) in ((gw, 0.018, xc, zc - gh / 2 + 0.009), (gw, 0.018, xc, zc + gh / 2 - 0.009), (0.018, gh, xc - gw / 2 + 0.009, zc), (0.018, gh, xc + gw / 2 - 0.009, zc)):
      dps.append(mesh_obj(ID + '_%s_gasket%d' % (name, len(dps)), bm_box(sx_, 0.007, sz_, (cx__, -0.0025, cz__), bevel=0.0025), rubber, parent=hinge))
    dps.append(mesh_obj(ID + '_%s_liner' % name, bm_box(gw - 0.1, 0.02, gh - 0.12, (xc, 0.004, zc), bevel=0.012), liner, parent=hinge))   # 2 cm clear of the cavity's bevelled front edge (fine-step sweep 11 Dec)
    for k in range(bins):
      zb = z_a + 0.12 + k * (dh - 0.3) / max(1, bins - 1) if bins > 1 else z_a + 0.2   # top bin clears the compartment ceiling
      bw_ = gw - 0.17; bx_ = xc - 0.025   # narrower than the opening on both sides: the free edge swings outward as the door opens
      bmb = bmesh.new()   # open-top tray: floor, inner lip (into the cabinet), two ends; things stand IN it
      for (sx_, sy_, sz_, c_) in ((bw_, 0.09, 0.005, (bx_, 0.06, zb - 0.0325)), (bw_, 0.005, 0.07, (bx_, 0.1025, zb)), (0.005, 0.09, 0.07, (bx_ - bw_ / 2 + 0.0025, 0.06, zb)), (0.005, 0.09, 0.07, (bx_ + bw_ / 2 - 0.0025, 0.06, zb))):
        bm_merge(bmb, bm_box(sx_, sy_, sz_, c_, bevel=0.002))
      dps.append(mesh_obj(ID + '_%s_bin%d' % (name, k), bmb, liner, parent=hinge))
      BINS.append((name, k, hinge, Vector((bx_, 0.058, zb - 0.03)) + Vector((hx - px_, hy - py_, 0)), bw_))
    for o in dps: o.location = Vector((hx - px_, hy - py_, 0))
    return hinge
  BINS = []; door('door_fridge', zsplit, Ht, 3); door('door_freezer', 0.01 + 0.06, zsplit, 0)
  # stocked (owner 11 Dec): drinks stand in the door bins, food on the shelves, all of it usable
  b0, b1, b2 = [b for b in BINS if b[0] == 'door_fridge']
  c_bottle('water', b0[2], b0[3] + Vector((-b0[4] / 2 + 0.05, 0, 0)), 1.0)
  c_carton('milk', 'milk_carton', 'milk', 'carton of whole milk', b0[2], b0[3] + Vector((0.0, 0, 0)), (0, 0, math.pi), cap_rgb=(0.15, 0.35, 0.7))
  c_carton('juice', 'juice_carton', 'orange juice', 'carton of orange juice', b0[2], b0[3] + Vector((b0[4] / 2 - 0.05, 0, 0)), (0, 0, math.pi), cap_rgb=(0.95, 0.55, 0.1))
  c_yoghurt('yoghurt', b1[2], b1[3] + Vector((-0.06, 0, 0))); c_butter('butter', b2[2], b2[3] + Vector((-0.04, 0, 0)), (0, 0, 0))
  sh = [zc0 + 0.25 + 0.0025, zc0 + 0.50 + 0.0025, zc0 + 0.76 + 0.0025]; yf = y0 + FC + 0.09
  c_eggs('eggs', ROOT, (-0.12, yf + 0.02, sh[1])); c_cheese('cheese', ROOT, (0.1, yf + 0.03, sh[1]), (0, 0, math.radians(-110)))
  for k, (kd, x_) in enumerate((('apple', -0.16), ('apple', -0.08), ('orange', 0.0), ('orange', 0.08))):
    c_fruit('%s%d' % (kd, k), kd, ROOT, (x_ + rnd.uniform(-0.01, 0.01), yf + rnd.uniform(-0.01, 0.03), sh[0]))
  c_yoghurt('yoghurt2', ROOT, (0.15, yf + 0.04, sh[0]))
  c_bottle('water2', ROOT, (-0.15, yf + 0.12, sh[2]), 1.0)
  empty(ID + '_light_fridge', (0, y0 + 0.12, zc1 - 0.02), ROOT, {'use': 'light', 'on_by': 'door_fridge', 'lumen': 120, 'kelvin': 4000, 'emitter': ID + '_lamp'})
  use_point('open_fridge', (-Wd / 2 + 0.03, y0 - Dd - 0.35, 1.1), 'open', target='door_fridge', reach=0.6)
  use_point('open_freezer', (-Wd / 2 + 0.03, y0 - Dd - 0.35, 0.5), 'open', target='door_freezer', reach=0.6)
  use_point('store', (0, y0 + 0.25, zc0 + 0.3), 'store', volume_l=round((Wd - 2 * t_) * (body_d - t_) * (zc1 - zc0) * 1000), temp_c=4)
  META.update(era='VI', type='fridge', mass_kg=62, power_w=90, front=[0, -1])
  info['parts'] += ['cabinet', 'liners', 'shelves', 'crisper', 'lamp', 'doors']

elif RECIPE == 'table_lamp':
  # modern table lamp, original design: hand-thrown glazed stoneware base (gourd profile), brass stem + harp, linen
  # drum shade, warm LED bulb. Switch: a small push button on the base's shoulder. 0.52 m tall, shade 0.34 m.
  glaze = flat_mat('stoneware glaze', (0.11, 0.17, 0.15), rough=0.18, spec=0.5)
  brass = flat_mat('brass metal', (0.78, 0.6, 0.32), rough=0.3, metal=1.0)
  linen = scan_mat('linen shade', 'rough_linen', '1k', rough_min=0.8, sat=0.0, gain=1.25, tint=(1.0, 0.95, 0.86))
  linen.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.0
  bulb = flat_mat('bulb glass emissive', (0.95, 0.93, 0.88), rough=0.3, emit=((1.0, 0.82, 0.6), 0.0))
  ph = [rnd.uniform(0, 6.28) for _ in range(3)]
  def rf(t, z, r): return r * (1 + 0.006 * math.sin(3 * t + ph[0] + z * 20))   # thrown by hand: slightly out of round
  prof = [(0.0, 0.0), (0.055, 0.0), (0.06, 0.006)]
  for i in range(1, 25):
    s = i / 24; z = 0.006 + 0.24 * s; r = 0.06 + 0.055 * math.sin(math.pi * min(1, s * 1.15)) ** 1.3 - 0.035 * s ** 3
    prof.append((max(0.016, r), z))
  prof += [(0.012, 0.248), (0.0, 0.25)]
  parts = [mesh_obj(ID + '_base', bm_lathe(prof, 64, rf), glaze)]
  parts.append(mesh_obj(ID + '_stem', bm_lathe([(0, 0.248), (0.007, 0.248), (0.007, 0.36), (0.0, 0.36)], 24), brass, uv=True))
  parts.append(mesh_obj(ID + '_socket', bm_lathe([(0, 0.355), (0.018, 0.355), (0.018, 0.395), (0.0, 0.395)], 24), brass))
  parts.append(mesh_obj(ID + '_bulb', bm_lathe([(0, 0.39)] + [(0.03 * math.sin(math.pi * k / 12) ** 0.7 * (1 if k > 5 else 0.6 + 0.4 * k / 6), 0.39 + 0.065 * (1 - math.cos(math.pi * k / 12)) / 2) for k in range(1, 12)] + [(0, 0.455)], 24), bulb))
  # harp: two thin brass rods up to a finial cap
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_harp%d' % sx, bm_taper_leg((sx * 0.02, 0, 0.36), (sx * 0.004, 0, 0.5), 0.004, 0.004, round_=True, seg=8), brass))
  parts.append(mesh_obj(ID + '_finial', bm_lathe([(0, 0.5), (0.008, 0.5), (0.008, 0.512), (0.0, 0.516)], 16), brass))
  # drum shade: open cylinder, 2 mm wall, light inside face
  Rs, zs0, zs1 = 0.17, 0.33, 0.52
  bm = bm_lathe([(Rs - 0.004, zs0), (Rs, zs0), (Rs * 0.97, zs1), (Rs * 0.97 - 0.004, zs1)], 96)
  bm2 = bm_lathe([(Rs * 0.97 - 0.004, zs1 - 0.0001), (Rs - 0.004, zs0 + 0.0001)], 96); bm_merge(bm, bm2)
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = ((math.atan2(l.vert.co.y, l.vert.co.x) + math.pi) * Rs / linen['tile'], l.vert.co.z / linen['tile'])
    us_ = [l[uvl].uv[0] for l in f.loops]; per_ = 2 * math.pi * Rs / linen['tile']   # 13 Dec glb_audit uvstretch: unwrap the atan2 seam face by one turn
    if max(us_) - min(us_) > per_ / 2:
      for l in f.loops:
        if l[uvl].uv[0] < per_ / 2: l[uvl].uv = (l[uvl].uv[0] + per_, l[uvl].uv[1])
  parts.append(mesh_obj(ID + '_shade', bm, linen, uv=False))
  # bound edges: a folded linen band top and bottom, slightly proud (how drum shades are finished), and the back seam
  for zb, rb in ((zs0 + 0.006, Rs + 0.0015), (zs1 - 0.006, Rs * 0.97 + 0.0015)):
    bb = bm_lathe([(rb - 0.001, zb - 0.007), (rb + 0.0012, zb - 0.0065), (rb + 0.0012, zb + 0.0065), (rb - 0.001, zb + 0.007)], 96)
    uvl = bb.loops.layers.uv.verify()
    for f in bb.faces:
      for l in f.loops: l[uvl].uv = ((math.atan2(l.vert.co.y, l.vert.co.x) + math.pi) * Rs / linen['tile'] * 1.3, l.vert.co.z / linen['tile'] * 1.3 + 0.37)
    parts.append(mesh_obj(ID + '_band%d' % len(parts), bb, linen, uv=False))
  sm = bm_taper_leg((-Rs - 0.0008, 0.0, zs0 + 0.01), (-Rs * 0.97 - 0.0008, 0.0, zs1 - 0.01), 0.006, 0.006, bevel=0.001)
  parts.append(mesh_obj(ID + '_seam', sm, linen))
  finish_static(parts); info['parts'] += ['base', 'stem', 'bulb', 'harp', 'shade']
  use_point('switch', (0.09, -0.05, 0.16), 'switch', target=ID + '_light_bulb', states=['off', 'on'], press='button')
  empty(ID + '_light_bulb', (0, 0, 0.42), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 806, 'kelvin': 2700, 'emitter': ID + '_bulb', 'glow': [ID + '_shade', ID + '_band', ID + '_seam'], 'glow_transmit': 0.3})   # linen passes ~30 % of the light: the shade glows when on (owner preview: it stayed dark)
  META.update(era='VI', type='lamp', power_w=8.5)

elif RECIPE == 'dining_table':
  # modern solid-oak dining table, original design: 1.6 x 0.9 m top 32 mm thick with eased edges, aprons, tapered
  # square legs set in 60 mm from the corners. Height 0.75 m (dining standard 0.73-0.76).
  oak = scan_mat('oak oiled', os.environ.get('WOOD', 'oak_veneer_01'), '2k', rough_min=0.45, spec=0.35)
  TL, TWd, TH, T = 1.6, 0.9, 0.75, 0.032; parts = []
  parts.append(mesh_obj(ID + '_top', bm_box(TL, TWd, T, (0, 0, TH - T / 2), bevel=0.006, seg=3), oak, grain=0))
  for sx in (-1, 1):
    for sy in (-1, 1):
      parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_taper_leg((sx * (TL / 2 - 0.085), sy * (TWd / 2 - 0.085), 0), (sx * (TL / 2 - 0.09), sy * (TWd / 2 - 0.09), TH - T), 0.042, 0.062, bevel=0.003), oak, grain=2))
  for sy in (-1, 1): parts.append(mesh_obj(ID + '_apron_l%d' % sy, bm_box(TL - 0.24, 0.022, 0.09, (0, sy * (TWd / 2 - 0.09), TH - T - 0.045), bevel=0.002), oak, grain=0))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_apron_s%d' % sx, bm_box(0.022, TWd - 0.24, 0.09, (sx * (TL / 2 - 0.09), 0, TH - T - 0.045), bevel=0.002), oak, grain=1))
  finish_static(parts); info['parts'] += ['top', 'legs', 'aprons']
  use_point('place', (0, 0, TH), 'place', surface=[TL - 0.06, TWd - 0.06], height=TH)
  for k, (x, y, f) in enumerate(((-0.45, -TWd / 2 - 0.25, [0, 1]), (0.45, -TWd / 2 - 0.25, [0, 1]), (-0.45, TWd / 2 + 0.25, [0, -1]), (0.45, TWd / 2 + 0.25, [0, -1]))):
    use_point('eat%d' % k, (x, y, 0), 'eat', facing=f, chair_slot=True)
  for k, sx in enumerate((-0.45, 0.45)):   # two places laid on the near side
    c_plate('plate%d' % k, ROOT, (sx, -TWd / 2 + 0.2, TH)); c_cutlery('cutlery%d' % k, ROOT, (sx, -TWd / 2 + 0.2, TH))
    c_glass('glass%d' % k, ROOT, (sx + 0.16, -TWd / 2 + 0.36, TH))
  c_cup('mug', ROOT, (0.0, 0.1, TH), (0, 0, 2.2), liquid='black coffee', level=0.78)
  META.update(era='V', type='table', mass_kg=38)

elif RECIPE == 'sink_unit':
  # modern kitchen sink unit, original design: 0.80 x 0.60 m base cabinet (0.87 m, plinth 0.1) with two painted
  # shaker doors, 38 mm oak worktop, inset brushed steel bowl 0.50 x 0.40 x 0.18 m with drain, chrome swan-neck tap
  # with a side lever (turns the water on: stream node the game shows).
  Wd, Dp, Hc, T = 0.80, 0.60, 0.87, 0.038; parts = []
  paint = flat_mat('door paint', (0.20, 0.26, 0.23), rough=0.45, spec=0.4)   # sage satin paint (a plaster scan read as marble)
  oak = scan_mat('worktop oak oiled', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35); carc = flat_mat('carcass board', (0.78, 0.77, 0.74), rough=0.5)
  steel = brushed_mat('bowl brushed steel metal'); chrome = flat_mat('tap chrome metal', (0.86, 0.86, 0.87), rough=0.06, metal=1.0); blk = flat_mat('plinth', (0.05, 0.05, 0.05), rough=0.6)
  water = flat_mat('water stream glass', (0.9, 0.95, 1.0), rough=0.02, transmission=1.0)
  # carcass: sides, back, bottom (open front)
  for (sx_, sy_, sz_, c_) in ((0.018, Dp - 0.02, Hc - T, (-Wd / 2 + 0.009, 0.01, (Hc - T) / 2)), (0.018, Dp - 0.02, Hc - T, (Wd / 2 - 0.009, 0.01, (Hc - T) / 2)),   # sides stand on the floor (use_check: on the plinth alone it tipped)
                               (Wd, 0.01, Hc - T - 0.1, (0, Dp / 2 - 0.005, 0.1 + (Hc - T - 0.1) / 2)), (Wd, Dp - 0.02, 0.018, (0, 0.01, 0.109))):
    parts.append(mesh_obj(ID + '_carc%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.001), carc))
  parts.append(mesh_obj(ID + '_plinth', bm_box(Wd - 0.01, 0.018, 0.1, (0, -Dp / 2 + 0.06, 0.05), bevel=0.002), blk))
  # worktop with the bowl cut-out (frame of four boards so the hole is real)
  bx, by = 0.50, 0.40; yb = -0.01
  for (x0, x1, y0_, y1_) in ((-Wd / 2, Wd / 2, -Dp / 2 - 0.02, yb - by / 2), (-Wd / 2, Wd / 2, yb + by / 2, Dp / 2), (-Wd / 2, -bx / 2, yb - by / 2, yb + by / 2), (bx / 2, Wd / 2, yb - by / 2, yb + by / 2)):
    parts.append(mesh_obj(ID + '_top%d' % len(parts), bm_box(x1 - x0, y1_ - y0_, T, ((x0 + x1) / 2, (y0_ + y1_) / 2, Hc - T / 2), bevel=0.0015), oak, grain=0))
  # bowl: rounded-corner box shell, 0.18 deep, flange on the worktop
  bd = 0.18; bb = bm_box(bx - 0.004, by - 0.004, bd, (0, yb, Hc - bd / 2 + 0.001), bevel=0.03, seg=5); bb.normal_update()
  bmesh.ops.delete(bb, geom=[f for f in bb.faces if f.normal.z > 0.99], context='FACES'); bmesh.ops.reverse_faces(bb, faces=bb.faces[:])
  bb.normal_update(); bmesh.ops.solidify(bb, geom=bb.faces[:], thickness=0.0012); parts.append(mesh_obj(ID + '_bowl', bb, steel))
  fl = bmesh.new()
  for (x0, x1, y0_, y1_) in ((-bx / 2 - 0.015, bx / 2 + 0.015, yb - by / 2 - 0.015, yb - by / 2 + 0.002), (-bx / 2 - 0.015, bx / 2 + 0.015, yb + by / 2 - 0.002, yb + by / 2 + 0.015),
                             (-bx / 2 - 0.015, -bx / 2 + 0.002, yb - by / 2, yb + by / 2), (bx / 2 - 0.002, bx / 2 + 0.015, yb - by / 2, yb + by / 2)):
    bm_merge(fl, bm_box(x1 - x0, y1_ - y0_, 0.002, ((x0 + x1) / 2, (y0_ + y1_) / 2, Hc + 0.001), bevel=0.0008))
  parts.append(mesh_obj(ID + '_flange', fl, steel))
  parts.append(mesh_obj(ID + '_drain', bm_lathe([(0, Hc - bd + 0.003), (0.042, Hc - bd + 0.003), (0.045, Hc - bd + 0.006), (0, Hc - bd + 0.006)], 32), chrome)); parts[-1].location = (0, yb, 0)
  # tap: base, swan neck (arc), lever on its own node
  tx, ty = 0.0, yb + by / 2 + 0.06; parts.append(mesh_obj(ID + '_tapbase', bm_lathe([(0, Hc), (0.026, Hc), (0.024, Hc + 0.02), (0.016, Hc + 0.03), (0, Hc + 0.03)], 32), chrome)); parts[-1].location = (tx, ty, 0)
  neck = bmesh.new(); seg = 14; rows = []; R_, rr = 0.11, 0.011
  for k in range(25):
    a = math.pi * k / 24; c_ = Vector((tx, ty - R_ + R_ * math.cos(a), Hc + 0.03 + 0.16 * min(1, k / 3) + R_ * math.sin(a) * (k > 0)))
    c_ = Vector((tx, ty - R_ + R_ * math.cos(a), Hc + 0.18 + R_ * math.sin(a))) if k > 0 else Vector((tx, ty, Hc + 0.03))
    rows.append(c_)
  pts = [Vector((tx, ty, Hc + 0.03)), Vector((tx, ty, Hc + 0.18))] + [Vector((tx, ty - R_ + R_ * math.cos(math.pi * k / 16), Hc + 0.18 + R_ * math.sin(math.pi * k / 16))) for k in range(1, 17)] + [Vector((tx, ty - 2 * R_, Hc + 0.15))]
  dense = [pts[0] + (pts[1] - pts[0]) * (k / 6) for k in range(6)] + pts[1:]
  parts.append(mesh_obj(ID + '_neck', bm_tube(dense, rr, seg=20), chrome))
  finish_static(parts)
  lv = empty(ID + '_lever', (tx + 0.024, ty, Hc + 0.1), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 70], 'target': ID + '_water'})
  mesh_obj(ID + '_lever_hub', bm_lathe([(0, 0), (0.012, 0), (0.012, 0.02), (0, 0.02)], 20), chrome, parent=lv)
  for v in lv.children[0].data.vertices: v.co = Vector((v.co.z, v.co.x, v.co.y))
  mesh_obj(ID + '_lever_arm', bm_taper_leg((0.02, 0, 0), (0.025, 0.0, 0.09), 0.01, 0.007, round_=True, seg=10), chrome, parent=lv)
  ws = empty(ID + '_water', (tx, ty - 2 * R_, Hc + 0.15), ROOT, {'use': 'water', 'flow_l_min': 6, 'on_by': 'use_lever', 'visible_when_on': True})
  wm = mesh_obj(ID + '_water_stream', bm_taper_leg((0, 0, 0), (0, 0, -0.15 - bd + 0.02), 0.01, 0.008, round_=True, seg=12), water, parent=ws); wm.hide_render = True; wm['tw_hidden_until_on'] = 1
  # doors: two, hinged on the outer edges, opening 110 deg outward
  dh = Hc - T - 0.1 - 0.006; dw = Wd / 2 - 0.004
  for sx in (-1, 1):
    hg = empty(ID + '_door_%s' % ('left' if sx < 0 else 'right'), (sx * Wd / 2, -Dp / 2 + 0.0, 0.1 + 0.003), ROOT,
               {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 110 * sx, 'mass_kg': 3})
    xc = -sx * dw / 2
    mesh_obj(ID + '_door%d_panel' % sx, bm_box(dw - 0.004, 0.019, dh, (xc, -0.0095, dh / 2), bevel=0.002), paint, parent=hg)
    for (w_, h_, cx_, cz_) in ((dw - 0.004, 0.07, xc, 0.035), (dw - 0.004, 0.07, xc, dh - 0.035), (0.07, dh - 0.14, xc - (dw - 0.074) / 2, dh / 2), (0.07, dh - 0.14, xc + (dw - 0.074) / 2, dh / 2)):
      mesh_obj(ID + '_door%d_rail%d' % (sx, int(cx_ * 1000 + cz_ * 100)), bm_box(w_, 0.006, h_, (cx_, -0.0215, cz_), bevel=0.002), paint, parent=hg)   # shaker frame, proud of the panel
    kx = xc + sx * (dw / 2 - 0.05)
    mesh_obj(ID + '_door%d_knob' % sx, bm_taper_leg((kx, -0.024, dh - 0.12), (kx, -0.05, dh - 0.12), 0.012, 0.026, round_=True, seg=16), chrome, parent=hg)
  use_point('wash', (0, yb, Hc - 0.08), 'wash', basin_l=round(bx * by * bd * 1000 * 0.85))
  use_point('lever', (tx + 0.05, ty, Hc + 0.12), 'switch', target=ID + '_lever', press='lift')
  use_point('open_doors', (0, -Dp / 2 - 0.5, 0.5), 'open', target='door_left', reach=0.6)
  c_soap('soap', ROOT, (-Wd / 2 + 0.075, -0.12, Hc), (0, 0, math.pi / 2)); c_sponge('sponge', ROOT, (Wd / 2 - 0.075, -0.1, Hc), (0, 0, math.pi / 2))
  META.update(era='VI', type='sink', mass_kg=42, front=[0, -1])

elif RECIPE == 'carved_ladle':
  # era I ladle/spoon carved from one piece of green wood (knife and scraper marks), oval bowl, handle with a slight
  # crook and a hanging hole. ~0.32 m long, bowl 7 x 5.5 cm, 2.5 cm deep.
  wood = scan_mat('wood', os.environ.get('WOOD', 'fine_grained_wood'), '1k', rough_min=0.5, sat=0.85, target=(0.55, 0.42, 0.29))
  Lb, Wb, Db, th = 0.075, 0.056, 0.026, 0.005; Lh = 0.25
  # bowl: half-ellipsoid shell (outer + inner), rim at z = Db
  bm = bmesh.new(); NA, NR = 40, 12; outer, inner = [], []
  for j in range(NR + 1):
    ph_ = (math.pi / 2) * j / NR; ro, ri = [], []
    for k in range(NA):
      a = 2 * math.pi * k / NA; x, y = math.cos(a) * math.sin(ph_), math.sin(a) * math.sin(ph_); z = 1 - math.cos(ph_)
      ro.append(bm.verts.new((x * Lb / 2, y * Wb / 2, z * Db)))
      ri.append(bm.verts.new((x * (Lb / 2 - th), y * (Wb / 2 - th), th + z * (Db - th) + 0.0001)))
    outer.append(ro); inner.append(ri)
  for j in range(NR):
    for k in range(NA):
      bm.faces.new((outer[j][k], outer[j + 1][k], outer[j + 1][(k + 1) % NA], outer[j][(k + 1) % NA]))
      bm.faces.new((inner[j][k], inner[j][(k + 1) % NA], inner[j + 1][(k + 1) % NA], inner[j + 1][k]))
  for k in range(NA): bm.faces.new((outer[NR][k], inner[NR][k], inner[NR][(k + 1) % NA], outer[NR][(k + 1) % NA]))
  bm.faces.new([outer[0][0]] + []) if False else None
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
  for v in bm.verts:   # knife facets on the outside, gouge facets inside (crisp small planes)
    vo = noise.voronoi(Vector((v.co.x * 90, v.co.y * 90, v.co.z * 90 + SEED)))[0][0]; v.co.z -= 0.0006 * min(1, vo * vo * 3) * (1 if v.co.z > th else -0.5)
  # the bowl is flipped (rim up, base down): z grows from 0 at the bottom; handle leaves the rim at +x end
  pts = [Vector((Lb / 2 - 0.001, 0, Db - 0.003))] + [Vector((Lb / 2 + Lh * t, 0.004 * math.sin(t * 3), Db + 0.012 + 0.05 * t ** 1.4 - 0.02 * math.sin(math.pi * t))) for t in [k / 20 for k in range(1, 21)]]
  hb = bmesh.new(); rows = []; seg = 10
  for i, p in enumerate(pts):
    t = i / (len(pts) - 1); w = 0.016 - 0.004 * math.sin(math.pi * t * 0.8) + 0.004 * t ** 3; h = 0.009 + 0.003 * t
    d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); side = Vector((0, 0, 1)).cross(d).normalized(); up = d.cross(side)
    rows.append([hb.verts.new(p + side * math.cos(2 * math.pi * k / seg) * w / 2 + up * math.sin(2 * math.pi * k / seg) * h / 2 * (1 + 0.15 * abs(math.cos(2 * math.pi * k / seg)))) for k in range(seg)])
  for j in range(len(rows) - 1):
    for k in range(seg): hb.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  hb.faces.new(rows[0][::-1]); hb.faces.new(rows[-1])
  bm_merge(bm, hb)
  o = mesh_obj(ID + '_body', bm, wood, grain=0); finish_static([o]); info['parts'] += ['bowl', 'handle']
  # rest pose: a ladle put down lies on its bowl's underside AND its handle end (hh4: stood on the bowl's pole and
  # tipped, stable margin -0.07 m). Tilt about y until both touch, then sit it on z = 0.
  V_ = np.array([v.co[:] for v in o.data.vertices]); best = (1e9, 0.0)
  for a_ in np.linspace(0, 0.6, 121):
    xz = V_[:, 0] * math.cos(a_) + V_[:, 2] * math.sin(a_), -V_[:, 0] * math.sin(a_) + V_[:, 2] * math.cos(a_)
    zb_, zh_ = xz[1][V_[:, 0] < Lb / 2].min(), xz[1][V_[:, 0] > Lb / 2 + Lh * 0.85].min()
    if abs(zb_ - zh_) < best[0]: best = (abs(zb_ - zh_), a_)
  a_ = best[1]; R_ = Matrix.Rotation(a_, 4, 'Y'); o.data.transform(R_); zmin_ = min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0, 0, -zmin_)))
  def rp(p_): q_ = R_ @ Vector(p_); return (q_.x, q_.y, q_.z - zmin_)
  use_point('hold', rp(pts[14]), 'hold', grip='one_hand'); use_point('pour', rp((-Lb / 2, 0, Db)), 'pour', holds_l=0.04)
  META['rest_tilt_deg'] = round(math.degrees(a_), 1); META['stable_margin_m'] = 0.005   # a spoon on a table rests on a line of two contacts
  META.update(era='I', type='ladle', mass_kg=0.09)

elif RECIPE == 'sofa':   # owner marked the sofa FINAL 13 Dec: this build is frozen (armchair below has the softer cushions)
  # modern three-seat sofa, original design: 2.10 x 0.95 m, seat 0.44 m, arms 0.60, back 0.82. Upholstered frame,
  # loose seat + back cushions (soft sag where people sit, piped seams), tapered oak feet. Woven wool-mix scan.
  NS = 3 if RECIPE == 'sofa' else 1; W_, D_, SH, AH, BH = (2.10 if NS == 3 else 0.92), 0.95, 0.44, 0.60, 0.82; aw = 0.17; parts = []
  fab = scan_mat('sofa woven fabric', os.environ.get('FABRIC', 'poly_wool_herringbone'), '2k', rough_min=0.75, sat=0.6, target=(0.42, 0.44, 0.44))
  oak = scan_mat('feet oak oiled', 'oak_veneer_01', '1k', rough_min=0.45, spec=0.35)
  base_z = 0.14; parts.append(mesh_obj(ID + '_base', bm_box(W_ - 2 * aw + 0.04, D_ - 0.01, 0.24, (0, 0.005, base_z + 0.12), bevel=0.02, seg=3), fab))   # between the arms: coplanar overlap rendered as black patches
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_arm%d' % sx, bm_box(aw, D_, AH - base_z, (sx * (W_ / 2 - aw / 2), 0, base_z + (AH - base_z) / 2), bevel=0.05, seg=5), fab))
  parts.append(mesh_obj(ID + '_backframe', bm_box(W_ - 2 * aw + 0.02, 0.16, BH - base_z - 0.1, (0, D_ / 2 - 0.08, base_z + (BH - base_z - 0.1) / 2), bevel=0.04, seg=4), fab))
  cw = (W_ - 2 * aw) / NS; seat_d = D_ - 0.16 - 0.17; cz0 = base_z + 0.24
  for k in range(NS):   # seat cushions: thick, soft, a shallow dip where people sit
    x = -cw * (NS - 1) / 2 + k * cw; b = bm_box(cw - 0.008, seat_d, SH - cz0, (x, -D_ / 2 + seat_d / 2 + 0.005, cz0 + (SH - cz0) / 2), bevel=0.035, seg=5)
    for v in b.verts:
      if v.co.z > SH - 0.03:
        u = (v.co.x - x) / (cw / 2); w_ = (v.co.y + D_ / 2 - seat_d / 2) / (seat_d / 2); v.co.z -= 0.012 * max(0, 1 - u * u) * max(0, 1 - w_ * w_) + 0.002 * noise.noise(v.co * 30)
    parts.append(mesh_obj(ID + '_seat%d' % k, b, fab))
    bb = bm_box(cw - 0.01, 0.17, BH - SH + 0.02, (x, D_ / 2 - 0.16 - 0.085, SH + (BH - SH) / 2), bevel=0.05, seg=5)
    yb_ = D_ / 2 - 0.16 - 0.085
    for v in bb.verts: v.co.y += (v.co.z - SH) * 0.18 * min(1, max(0, (yb_ - v.co.y) / 0.17 + 0.5)); v.co += Vector((0, 0, 0.003 * noise.noise(v.co * 25)))   # front leans back, the back face stays on the frame (it went 2.4 cm into it)
    parts.append(mesh_obj(ID + '_back%d' % k, bb, fab))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx, sy), bm_taper_leg((sx * (W_ / 2 - 0.07), sy * (D_ / 2 - 0.07), base_z), (sx * (W_ / 2 - 0.06), sy * (D_ / 2 - 0.06), 0), 0.045, 0.03, bevel=0.003), oak, grain=2))
  finish_static(parts); info['parts'] += ['base', 'arms', 'cushions', 'feet']
  for k in range(NS): use_point('sit%d' % k, (-cw * (NS - 1) / 2 + k * cw, -D_ / 2 + seat_d * 0.45, SH), 'sit', seat_h=SH, facing=[0, -1], back=True)
  if NS > 1: use_point('lie', (0, -D_ / 2 + seat_d / 2, SH), 'lie', head=[-W_ / 2 + aw + 0.2, 0], length=round(W_ - 2 * aw, 2))
  lin = scan_mat('cushion linen', 'rough_linen', '1k', rough_min=0.8, sat=0.7, target=(0.62, 0.52, 0.38))
  for k, x in enumerate((-(W_ / 2 - aw - 0.25), W_ / 2 - aw - 0.25) if NS == 3 else (0.04,)):   # scatter cushions leaning in the corners
    n = content('cushion%d' % k, 'scatter cushion', 'tool', ['hold', 'rest'], ROOT, (x, D_ / 2 - 0.40, SH + 0.213), (math.radians(-20), 0, math.radians(8 * (1 if k else -1))))
    c = bm_box(0.45, 0.14, 0.45, (0, 0, 0), bevel=0.06, seg=5)
    for v in c.verts: v.co.y *= 1 - 0.55 * (abs(v.co.x) / 0.225) ** 2 * (abs(v.co.z) / 0.225) ** 2   # pinched corners
    mesh_obj(n.name + '_pad', c, lin, parent=n)
  kn = scan_mat('throw knit', 'knitted_fleece', '1k', rough_min=0.8, sat=0.7, target=(0.70, 0.66, 0.58))
  if NS == 3:   # the throw drape fits the sofa arm only
    n = content('throw', 'knitted throw blanket', 'tool', ['cover', 'hold'], ROOT, (W_ / 2 - aw / 2, 0.05, AH), hangs=True)
    t = bmesh.new(); rows = []
    for j, (xx, zz) in enumerate([(-0.105, -0.15), (-0.1, -0.06), (-0.085, -0.012), (-0.05, 0.0), (0.0, 0.0), (0.05, 0.0), (0.085, -0.012), (0.1, -0.12), (0.105, -0.3)]):   # draped across the arm: short fall to the seat side, long fall outside
      rows.append([t.verts.new((xx + 0.003 * math.sin(i * 1.3 + j), -0.25 + 0.5 * i / 8, zz + 0.0005 + 0.003 * math.sin(i * 1.7 + j) * (abs(zz) > 0.01))) for i in range(9)])
    for j in range(len(rows) - 1):
      for i in range(8): t.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    t.normal_update(); bmesh.ops.solidify(t, geom=t.faces[:], thickness=-0.012); bmesh.ops.recalc_face_normals(t, faces=t.faces[:]); mesh_obj(n.name + '_cloth', t, kn, parent=n)
  META.update(era='VI', type=RECIPE, mass_kg=55 if NS == 3 else 28, front=[0, -1])

elif RECIPE == 'armchair':
  # REDO 15 Dec (Wavecairn batch 3): original roll-arm club chair, 0.88 x 0.86 m, seat 0.45, arms 0.65, back 0.93
  # (a low arched crown, +3 cm at the middle). Sofa build above stays frozen; this one no longer shares it.
  #   arms  : one swept profile per side (inside arm leans out, rolls over a 6.5 cm scroll that overhangs the outside
  #           arm 4.5 cm with a tight crease under it), bullnosed front with a piped scroll panel, flat underside
  #   seat  : one boxed cushion, crowned top, sides bulge at mid height, a soft dip where people sit, piped welts on its
  #           top and bottom seams (projected onto the cushion's own deformed surface so they never float)
  #   back  : tight back (no loose cushion), leaning 13 deg, lumbar fullness, two sewn channel seams in thirds, a welt
  #           along its front top edge following the arch
  #   legs  : turned front legs (bead, belly, neck, collar, square top block) on brass cups; plain raked back legs
  W_, D_, SH, AH, BH = 0.88, 0.86, 0.45, 0.65, 0.93; base_z = 0.16; parts = []
  fab = scan_mat('sofa woven fabric', os.environ.get('FABRIC', 'wool_boucle')   # 15 Dec: woven check wool, 3-view median -7.1 -> -5.5 (with no scatter cushion), level with 2 of 3 real armchair scans
                 , '2k', rough_min=0.75, sat=0.6, target=(0.42, 0.44, 0.44))
  oak = scan_mat('legs oak oiled', 'oak_veneer_01', '1k', rough_min=0.45, spec=0.35, target=(0.36, 0.24, 0.15))   # stained oak: pale ash-blond feet read Scandinavian, not a roll-arm chair
  brass = flat_mat('castor cup brass metal', (0.62, 0.47, 0.26), rough=0.32, metal=1.0)
  from mathutils.bvhtree import BVHTree
  def ac_axis(hh, r, cell, ne=3):   # grid coordinates along one axis: even inside, angle-spaced in the rounded edge zones
    n_in = max(1, int(round(2 * (hh - r) / cell))); mid = [-(hh - r) + 2 * (hh - r) * i / n_in for i in range(n_in + 1)]
    edge = [hh - r + r * math.tan(math.radians(45 * k / ne)) for k in range(1, ne + 1)]
    return [-e for e in edge[::-1]] + mid + edge
  def ac_rbox(sx, sy, sz, c, r, cell=0.04, ne=3):
    """rounded box whose grid follows the rounding (bm_round_box's even grid put one chord across a whole 3 cm round
    edge: an 8 mm flat, and any seam laid on the true curve floated off it)"""
    h = Vector((sx / 2, sy / 2, sz / 2)); r = min(r, *(h * 0.95)); inner = h - Vector((r, r, r))
    X, Y, Z = ac_axis(h.x, r, cell, ne), ac_axis(h.y, r, cell, ne), ac_axis(h.z, r, cell, ne); bm = bmesh.new()
    def grid(A_, B_, mk):
      rows = [[bm.verts.new(mk(a, b)) for a in A_] for b in B_]
      for j in range(len(B_) - 1):
        for i in range(len(A_) - 1): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    for s in (-1, 1):
      grid(X, Y, lambda a, b, s=s: Vector((a, b * s, s * h.z))); grid(X, Z, lambda a, b, s=s: Vector((a * s, s * h.y, b)))
      grid(Y, Z, lambda a, b, s=s: Vector((s * h.x, a * s, b)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    for v in bm.verts:
      p_ = v.co.copy(); q_ = Vector([max(-inner[i], min(inner[i], p_[i])) for i in range(3)]); d_ = p_ - q_
      v.co = (q_ + d_.normalized() * r if d_.length > 1e-9 else p_) + Vector(c)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
  def ac_loop(pts, r, seg=8, N=Vector((0, 0, 1)), closed=True):   # welt cord along a loop lying roughly in the plane with normal N (fixed frame: no twist where the loop closes)
    bm = bmesh.new(); rows = []; n_ = len(pts)
    for i, p in enumerate(pts):
      t = (pts[(i + 1) % n_] - pts[(i - 1) % n_]) if closed else (pts[min(i + 1, n_ - 1)] - pts[max(i - 1, 0)])
      t.normalize(); sd = t.cross(N).normalized(); up = sd.cross(t).normalized()
      rows.append([bm.verts.new(p + (sd * math.cos(2 * math.pi * k / seg) + up * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    for j in range(n_ if closed else n_ - 1):
      a_, b_ = rows[j], rows[(j + 1) % n_]
      for k in range(seg): bm.faces.new((a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k]))
    if not closed: bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
  def ac_onto(bm, pts, lift):   # lay a cord path onto a deformed surface: nearest surface point + its normal * lift
    bm.normal_update(); tr = BVHTree.FromBMesh(bm); out = []
    for p in pts:
      loc, nrm, _, _ = tr.find_nearest(p); out.append(loc + nrm * lift)
    return out
  def ac_seam_pts(ix, iy, iz, r, cz, zs, step=0.02):   # 45 deg seam line round a rounded box's top (zs=+1) or bottom (zs=-1) edge
    pts = []; c45 = math.cos(math.radians(45))
    for (x0, y0, x1, y1, dx, dy) in ((-ix, -iy, ix, -iy, 0, -1), (ix, -iy, ix, iy, 1, 0), (ix, iy, -ix, iy, 0, 1), (-ix, iy, -ix, -iy, -1, 0)):
      L_ = math.hypot(x1 - x0, y1 - y0); n_ = max(2, int(L_ / step))
      for i in range(n_):
        q = Vector((x0 + (x1 - x0) * i / n_, y0 + (y1 - y0) * i / n_, iz)); pts.append(q + Vector((dx * c45, dy * c45, zs * c45)) * r + Vector((0, 0, cz)))
      a0 = math.atan2(dy, dx)   # corner arc to the next side, about the inner corner (x1, y1)
      for k in range(1, 4):
        a = a0 + math.pi / 2 * k / 4; pts.append(Vector((x1, y1, iz)) + Vector((math.cos(a) * c45, math.sin(a) * c45, zs * c45)) * r + Vector((0, 0, cz)))
    return pts
  def fnoise(p, a, f=22):
    return a * Vector((noise.noise(p * f), noise.noise(p * f + Vector((3, 0, 0))), noise.noise(p * f + Vector((0, 7, 0)))))

  # ---- arms: swept profile, right arm built in (x, z) and mirrored
  rr = 0.065; xc = W_ / 2 - rr; cz = AH - rr; x_out = xc + 0.02; x_in0 = xc - rr - 0.025; rc = 0.03
  def arm_profile():
    P = []
    for i in range(5): P.append((x_in0 + rc + (x_out - x_in0 - 2 * rc) * i / 4, base_z))                         # underside, inside -> outside
    for k in range(1, 4): a = -math.pi / 2 + math.pi / 2 * k / 4; P.append((x_out - rc + rc * math.cos(a), base_z + rc + rc * math.sin(a)))
    z_top_out = cz - 0.075
    for i in range(7): P.append((x_out, base_z + rc + (z_top_out - base_z - rc) * i / 6))                          # outside arm up
    # the scroll's underside meets the outside arm in one sharp concave crease (15 Dec: a two-point zigzag tuck there folded
    # the bullnose offset rings through each other: a dark slit and a welt kinking off the arm front)
    for k in range(0, 23): a = math.radians(-72 + 252 * k / 22); P.append((xc + rr * math.cos(a), cz + rr * math.sin(a)))   # scroll over the top to the inside
    zi = cz - 0.02
    for i in range(1, 8): t = i / 7; P.append((xc - rr + (x_in0 - (xc - rr)) * t, zi + (base_z + rc - zi) * t))   # inside arm, leaning out as it rises
    for k in range(1, 4): a = math.pi + math.pi / 2 * k / 4; P.append((x_in0 + rc + rc * math.cos(a), base_z + rc + rc * math.sin(a)))
    # keep counter-clockwise (outward normal = tangent turned -90 deg)
    A2 = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    return P if A2 > 0 else P[::-1]
  def offset2(P, d):
    n_ = len(P); out = []
    for i in range(n_):
      a, b, c_ = Vector(P[i - 1]), Vector(P[i]), Vector(P[(i + 1) % n_])
      t1, t2 = (b - a).normalized(), (c_ - b).normalized(); n1, n2 = Vector((t1.y, -t1.x)), Vector((t2.y, -t2.x)); m = (n1 + n2).normalized()
      out.append(tuple(b - m * d / max(0.5, m.dot(n1))))
    return out
  def arm(sx):
    P = arm_profile(); P2 = P if sx > 0 else [(-x, z) for x, z in P[::-1]]
    y_f, y_b = -D_ / 2 + 0.005, D_ / 2 - 0.012;   # rear cap 8 mm inside the back's rear face (coplanar faces flicker)
    bn = 0.026; y_m = y_f + bn
    st = []   # (y, inset)
    st.append((y_b + 0.004, 0.006)); n_ = int((y_b - y_m) / 0.04)
    for i in range(n_ + 1): st.append((y_b - (y_b - y_m) * i / n_, 0.0))
    for k in range(1, 6): a = math.pi / 2 * k / 5; st.append((y_m - bn * math.sin(a), 0.012 * (1 - math.cos(a))))   # bullnose
    st.append((y_f, 0.024))
    bm = bmesh.new(); rows = []
    for y, d in st:
      Q = offset2(P2, d) if d > 0 else P2; row = []
      for x, z in Q:
        sag = 0.004 * math.sin(math.pi * min(1, max(0, (y - y_f) / (y_b - y_f)))) * max(0, (z - (cz - 0.01)) / (rr + 0.01))   # roll top pressed down where forearms rest
        v = Vector((x, y, z - sag)); row.append(bm.verts.new(v + fnoise(v, 0.0012) * (z > base_z + 0.005 and d == 0)))   # no ripple on the bullnose and front panel: noisy cap rings under long fill triangles shaded as dark streaks
      rows.append(row)
    # 15 Dec: own unwrap, U = arc length round the profile, V = length along the arm (box projection smeared the check
    # pattern over the 45 deg faces of the roll, by eye the arm tops read as a blurred print)
    uvl = bm.loops.layers.uv.verify(); keep = bm.faces.layers.int.get('uvkeep') or bm.faces.layers.int.new('uvkeep')
    tile = fab.get('tile', 1.0); np_ = len(P2); uo, vo = rnd.random(), rnd.random()
    for j in range(len(rows) - 1):
      cum = [0.0]
      for k in range(np_): a_, b_ = rows[j][k].co, rows[j][(k + 1) % np_].co; cum.append(cum[-1] + math.hypot(b_.x - a_.x, b_.z - a_.z))
      for k in range(np_):
        f = bm.faces.new((rows[j][k], rows[j][(k + 1) % np_], rows[j + 1][(k + 1) % np_], rows[j + 1][k])); f[keep] = 1
        for l, uu in zip(f.loops, (cum[k], cum[k + 1], cum[k + 1], cum[k])): l[uvl].uv = (uu / tile + uo, l.vert.co.y / tile + vo)
    from mathutils.geometry import tessellate_polygon
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); caps = []
    for row, ny in ((rows[-1], -1), (rows[0], 1)):   # caps filled by polygon tessellation, each triangle turned to face out
      for tri in tessellate_polygon([[v.co.copy() for v in row]]):   # 15 Dec: bmesh triangulate on the concave scroll outline left 6 back-facing slivers: black specks on the arm fronts
        vs = [row[i] for i in tri]
        if ((vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co)).length < 1e-9: continue
        f = bm.faces.new(vs); f.normal_update()
        if f.normal.y * ny < 0: f.normal_flip()
        caps.append(f)
    # piped scroll panel: a welt round the arm front where the bullnose meets the flat panel
    a = math.radians(66); yw = y_m - bn * math.sin(a); Qw = offset2(P2, 0.012 * (1 - math.cos(a)) - 0.0035)
    wl = [Vector((x, yw - 0.0025, z)) for x, z in Qw]; wl = [w + fnoise(w, 0.0008) for w in wl]
    bm_merge(bm, ac_loop(wl, 0.0048, 8, N=Vector((0, 1, 0))))
    return bm
  frame = arm(1); bm_merge(frame, arm(-1))
  # ---- deck under the cushion, recessed 1 cm behind the arm fronts
  bm_merge(frame, bm_box(2 * (x_in0 + 0.006), D_ / 2 + 0.18 - 0.015, 0.155, (0, (-D_ / 2 + 0.015 + 0.18) / 2, base_z + 0.005 + 0.155 / 2), bevel=0.012, seg=3))
  # ---- tight back
  bx, by0, by1, bz0 = x_out - 0.004, D_ / 2 - 0.27, D_ / 2, base_z + 0.003; rb = 0.045; lean = math.tan(math.radians(13)); seam_x = 0.103   # back as wide as the outside arms (15 Dec: wider, its lower corners stood out behind the arms as a separate box)
  bk = ac_rbox(2 * bx, by1 - by0, BH - bz0, (0, (by0 + by1) / 2, (bz0 + BH) / 2), rb, cell=0.035)
  for xs in (-seam_x - 0.007, -seam_x, -seam_x + 0.007, seam_x - 0.007, seam_x, seam_x + 0.007):   # vertex lines for the channel seams
    g_ = bmesh.ops.bisect_plane(bk, geom=bk.verts[:] + bk.edges[:] + bk.faces[:], plane_co=(xs, 0, 0), plane_no=(1, 0, 0))
  def back_def(p, seam=True):
    x, y, z = p; fr = min(1, max(0, (by1 - y) / (by1 - by0))); u = min(1, abs(x) / (x_in0 + 0.02)); q = Vector(p)
    q.y += fr * lean * max(0, z - (SH - 0.02))                                                                     # front leans back, rear stays upright
    q.y -= fr ** 2 * (0.028 * math.exp(-((z - (SH + 0.13)) / 0.10) ** 2) + 0.012 * (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (z - SH) / 0.16)))) * max(0, 1 - u ** 4)   # lumbar fullness, a filled inside back
    q.z += 0.03 * max(0, 1 - (x / bx) ** 2) * max(0, (z - bz0) / (BH - bz0)) ** 4                                  # low arched crown
    if seam:
      for xs in (-seam_x, seam_x):   # sewn channels: the seam line pulled 7 mm into the filling, fading out at the cushion and the top edge
        if abs(x - xs) < 0.0015: q.y += 0.007 * min(1, max(0, (fr - 0.82) / 0.12)) * min(1, max(0, (z - (SH + 0.02)) / 0.05)) * min(1, max(0, (BH - rb * 0.5 - z) / 0.05))
    return q + fnoise(Vector(p), 0.0014)
  for v in bk.verts: v.co = back_def(v.co[:])
  bmesh.ops.recalc_face_normals(bk, faces=bk.faces[:])
  # welt along the inside back's front top edge, down both sides to below the arm rolls
  c45 = math.cos(math.radians(45)); ix_, iy0_, izt = bx - rb, by0 + rb, BH - rb; wp = []
  for i in range(14): z_ = AH - 0.03 + (izt - (AH - 0.03)) * i / 14; wp.append(Vector((-ix_, iy0_, z_)) + Vector((-c45, -c45, 0)) * rb)
  for k in range(6): f_ = math.radians(90 - 90 * k / 6); d_ = Vector((-math.sin(f_), -1, math.cos(f_))).normalized(); wp.append(Vector((-ix_, iy0_, izt)) + d_ * rb)
  n_ = int(2 * ix_ / 0.02)
  for i in range(n_ + 1): wp.append(Vector((-ix_ + 2 * ix_ * i / n_, iy0_, izt)) + Vector((0, -c45, c45)) * rb)
  for k in range(1, 7): f_ = math.radians(90 * k / 6); d_ = Vector((math.sin(f_), -1, math.cos(f_))).normalized(); wp.append(Vector((ix_, iy0_, izt)) + d_ * rb)
  for i in range(1, 15): z_ = izt - (izt - (AH - 0.03)) * i / 14; wp.append(Vector((ix_, iy0_, z_)) + Vector((c45, -c45, 0)) * rb)
  wp = ac_onto(bk, [back_def(p[:], seam=False) for p in wp], 0.0022)
  bm_merge(bk, bm_tube(wp, 0.0048, 8)); bm_merge(frame, bk)
  bmesh.ops.recalc_face_normals(frame, faces=frame.faces[:])
  parts.append(mesh_obj(ID + '_frame', frame, fab))
  # ---- seat cushion: boxed, crowned, piped top and bottom
  cx_, cy0, cy1, cz0 = x_in0 + 0.007, -D_ / 2 - 0.005, by0 - 0.005, base_z + 0.16; ch_ = SH - cz0 - 0.012; cw_, seat_d = 2 * cx_, by0 - 0.005 - (-D_ / 2 - 0.005)
  yc_ = (cy0 + cy1) / 2; rcu = 0.03
  def cush_def(p):
    x, y, z = p; u = x / cx_; w_ = (y - yc_) / (seat_d / 2); t_ = (z - cz0) / ch_; q = Vector(p)
    if t_ > 0.5: q.z += (0.018 * max(0, 1 - u ** 4) * max(0, 1 - w_ ** 4) - 0.010 * max(0, 1 - u * u) * max(0, 1 - (w_ + 0.15) ** 2)) * min(1, (t_ - 0.5) * 2.5)
    bul = 0.008 * math.sin(math.pi * min(1, max(0, t_)))
    if abs(u) > 0.9: q.x += math.copysign(bul, u) * max(0, 1 - w_ ** 6)
    if abs(w_) > 0.9: q.y += math.copysign(bul, w_) * max(0, 1 - u ** 6)
    return q + fnoise(Vector(p), 0.0016)
  cu = ac_rbox(cw_, seat_d, ch_, (0, yc_, cz0 + ch_ / 2), rcu, cell=0.035)
  for v in cu.verts: v.co = cush_def(v.co[:])
  bmesh.ops.recalc_face_normals(cu, faces=cu.faces[:])
  for zs in (1, -1):   # welts on the top and bottom boxing seams
    sp = ac_seam_pts(cx_ - rcu, seat_d / 2 - rcu, zs * (ch_ / 2 - rcu), rcu, cz0 + ch_ / 2, zs)
    sp = [s + Vector((0, yc_, 0)) for s in sp]; sp = ac_onto(cu, [cush_def(s[:]) for s in sp], 0.0022)
    bm_merge(cu, ac_loop(sp, 0.0048, 8, N=Vector((0, 0, 1))))
  parts.append(mesh_obj(ID + '_seat0', cu, fab))
  # ---- legs: turned fronts on brass cups, raked square backs
  lx = (x_in0 + x_out) / 2; ly = -D_ / 2 + 0.065; zc_, zb_ = 0.012, 0.132
  prof = [(0.0, 0.028), (0.05, 0.030), (0.10, 0.035), (0.14, 0.031), (0.19, 0.029), (0.30, 0.036), (0.44, 0.044), (0.56, 0.046), (0.66, 0.042), (0.75, 0.034),
          (0.79, 0.035), (0.82, 0.045), (0.86, 0.048), (0.90, 0.045), (0.93, 0.040), (0.965, 0.043), (1.0, 0.045)]
  for sx in (-1, 1):
    lg = bm_turned((sx * lx, ly, zc_), (sx * lx, ly, zb_), prof, seg=24); bm_merge(lg, bm_box(0.054, 0.054, base_z - zb_, (sx * lx, ly, (zb_ + base_z) / 2), bevel=0.004, seg=2))
    parts.append(mesh_obj(ID + '_foot%d1' % sx, lg, oak, grain=2))
    parts.append(mesh_obj(ID + '_cup%d' % sx, bm_turned((sx * lx, ly, 0.0), (sx * lx, ly, zc_), [(0.0, 0.034), (0.3, 0.037), (0.75, 0.036), (1.0, 0.031)], seg=24), brass))
    parts.append(mesh_obj(ID + '_foot%d2' % sx, bm_taper_leg((sx * lx, D_ / 2 - 0.075, base_z), (sx * lx, D_ / 2 - 0.045, 0), 0.042, 0.030, bevel=0.003), oak, grain=2))
  finish_static(parts); info['parts'] += ['rolled arms', 'deck', 'tight back', 'seat cushion', 'piping', 'turned legs', 'brass cups']
  use_point('sit0', (0, cy0 + seat_d * 0.45, SH), 'sit', seat_h=SH, facing=[0, -1], back=True)
  if os.environ.get('ARM_CUSH', '0') == '1':   # optional scatter cushion leaning in the back corner
    lin = scan_mat('cushion linen', 'rough_linen', '1k', rough_min=0.8, sat=0.7, target=(0.58, 0.52, 0.42))
    n = content('cushion0', 'scatter cushion', 'tool', ['hold', 'rest'], ROOT, (0.04, by0 - 0.10, SH + 0.2195), (math.radians(-20), 0, math.radians(-8)))
    c = bm_round_box(0.45, 0.14, 0.45, (0, 0, 0), r=0.05, n=10)
    for v in c.verts:
      ax_, az_ = min(1, abs(v.co.x) / 0.225), min(1, abs(v.co.z) / 0.225)
      v.co.y *= (1 - 0.55 * ax_ ** 2 * az_ ** 2) * (1 + 0.12 * (1 - ax_ ** 2) * (1 - az_ ** 2) * (v.co.y < 0))
      v.co += fnoise(v.co, 0.002, 18)
    mesh_obj(n.name + '_pad', c, lin, parent=n)
  META.update(era='VI', type=RECIPE, mass_kg=30, front=[0, -1])

elif RECIPE == 'wardrobe':
  # REDO 13 Dec (owner: plain box, no panels or hardware): two-door oak wardrobe 1.00 x 0.60 x 2.00 m, original design.
  # Frame-and-panel doors (stiles, rails, raised fields), stepped cornice, moulded plinth, base drawer, brass butt
  # hinges, brass pulls + keyhole escutcheon. Stocked: shirts and a coat on hangers, folded jumpers, shoes, a lidded
  # box on the top shelf, spare bedding in the drawer.
  Wd, Dp, Ht, T = 1.00, 0.60, 2.00, 0.019; parts = []
  oak = scan_mat('wardrobe oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35); back = flat_mat('back board', (0.55, 0.45, 0.33), rough=0.6)
  chrome = flat_mat('rail chrome metal', (0.8, 0.8, 0.8), rough=0.2, metal=1.0)
  brass = flat_mat('hinge brass metal', (0.62, 0.47, 0.26), rough=0.32, metal=1.0)
  carc = flat_mat('drawer box birch', (0.33, 0.24, 0.15), rough=0.5, bump=0.25)
  CB = Ht - 0.09            # cornice bottom = carcass top
  Z_DR0, Z_DR1 = 0.10, 0.30 # drawer opening
  Z_D0, Z_D1 = 0.325, CB - 0.012   # door bottom / top
  y0 = -Dp / 2
  for (sx_, sy_, sz_, c_, g_) in ((T, Dp - 0.006, CB, (-Wd / 2 + T / 2, 0.003, CB / 2), 2), (T, Dp - 0.006, CB, (Wd / 2 - T / 2, 0.003, CB / 2), 2),   # sides stop 6 mm short: hinge knuckles turn there
                                  (Wd - 2 * T, Dp - 0.01, T, (0, 0.005, 0.09 - T / 2), 0),            # base board
                                  (Wd - 2 * T, Dp - 0.01, T, (0, 0.005, Z_D0 - 0.006 - T / 2), 0),    # floor over the drawer
                                  (Wd - 2 * T, Dp - 0.03, T, (0, 0.015, 1.78), 0),                     # top shelf
                                  (Wd, Dp, T, (0, 0, CB - T / 2), 0)):                                 # top board
    parts.append(mesh_obj(ID + '_panel%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.0015), oak, grain=g_))
  # moulded plinth: recessed kick board + projecting ogee-ish band (two stepped boxes) on front and sides
  for (sx_, sy_, sz_, c_) in ((Wd + 0.024, 0.02, 0.07, (0, y0 - 0.002, 0.035)), (Wd + 0.036, 0.018, 0.022, (0, y0 - 0.008, 0.081))):
    parts.append(mesh_obj(ID + '_plinth%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.004, seg=3), oak, grain=0))
  for sd in (-1, 1):
    for (sx_, sz_, zc, out) in ((0.02, 0.07, 0.035, 0.012), (0.018, 0.022, 0.081, 0.018)):
      parts.append(mesh_obj(ID + '_plinths%d' % len(parts), bm_box(sx_, Dp - 0.02, sz_, (sd * (Wd / 2 + out - sx_ / 2), 0.005, zc), bevel=0.004, seg=3), oak, grain=1))
  # stepped cornice: three layers stepping out, crowned top
  for k, (ox, oy, h_) in enumerate(((0.012, 0.012, 0.032), (0.028, 0.026, 0.026), (0.042, 0.038, 0.032))):
    z_ = CB + [0, 0.032, 0.058][k] + h_ / 2
    parts.append(mesh_obj(ID + '_cornice%d' % k, bm_box(Wd + 2 * ox, Dp + oy, h_, (0, -oy / 2, z_), bevel=0.006 if k == 1 else 0.003, seg=4 if k == 1 else 2), oak, grain=0))
  parts.append(mesh_obj(ID + '_back', bm_box(Wd - 0.01, 0.006, CB - 0.01, (0, Dp / 2 - 0.003, CB / 2)), back))
  parts.append(mesh_obj(ID + '_rail', bm_taper_leg((-Wd / 2 + T, 0.02, 1.70), (Wd / 2 - T, 0.02, 1.70), 0.025, 0.025, round_=True, seg=16), chrome))
  # front rail between drawer and doors
  parts.append(mesh_obj(ID + '_midrail', bm_box(Wd - 2 * T, T, Z_D0 - 0.004 - Z_DR1, (0, y0 + T / 2, (Z_D0 - 0.004 + Z_DR1) / 2 + 0.002), bevel=0.0015), oak, grain=0))
  Dh = Z_D1 - Z_D0
  finish_static(parts)
  hm_ = lambda: flat_mat('handle brass metal', (0.62, 0.47, 0.26), rough=0.3, metal=1.0)
  def pull(parent, x, z, vertical=True, L=0.15, yf=-T):
    hb = mat_once('hbrass', hm_)
    a = Vector((x, yf, z - L / 2)) if vertical else Vector((x - L / 2, yf, z)); b = Vector((x, yf, z + L / 2)) if vertical else Vector((x + L / 2, yf, z))
    d = (b - a); mid1 = a + d * 0.08 + Vector((0, -0.03, 0)); mid2 = a + d * 0.92 + Vector((0, -0.03, 0))
    mesh_obj(parent.name + '_pull%d' % len(parent.children), bm_tube([a + Vector((0, 0.002, 0)), mid1, mid2, b + Vector((0, 0.002, 0))], 0.0065, 12), hb, parent=parent)
    for p_ in (a, b):
      r_ = mesh_obj(parent.name + '_rose%d' % len(parent.children), bm_lathe([(0, 0), (0.011, 0), (0.009, 0.004), (0, 0.005)], 16), hb, parent=parent)
      r_.rotation_euler = (math.radians(90), 0, 0); r_.location = (p_.x, p_.y + 0.0005, p_.z)
  SW, RB, RM, RT = 0.072, 0.11, 0.075, 0.082   # stile width, bottom/mid/top rail heights
  for side in (-1, 1):   # doors hinge on the outer edges, open outward 110 deg
    hx = side * Wd / 2; dw = Wd / 2 - 0.002
    h = empty(ID + '_door_%s' % ('l' if side < 0 else 'r'), (hx, y0, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 110 * side, 'mass_kg': 12})
    xi, xo = -side * 0.0, -side * dw        # hinge edge / meeting edge (local x)
    cx = -side * dw / 2
    for k, xc in enumerate((-side * SW / 2, -side * (dw - SW / 2))):
      mesh_obj(h.name + '_stile%d' % k, bm_box(SW, T, Dh, (xc, -T / 2, Z_D0 + Dh / 2), bevel=0.003, seg=2), oak, parent=h, grain=2)
    zm = Z_D0 + RB + (Dh - RB - RT - RM) * 0.36
    rails = ((Z_D0, RB), (zm, RM), (Z_D1 - RT, RT))
    for k, (zb, rh) in enumerate(rails):
      mesh_obj(h.name + '_rail%d' % k, bm_box(dw - 2 * SW, T, rh, (cx, -T / 2, zb + rh / 2), bevel=0.003, seg=2), oak, parent=h, grain=0)
    pw = dw - 2 * SW
    for k, (z_a, z_b) in enumerate(((Z_D0 + RB, zm), (zm + RM, Z_D1 - RT))):
      ph = z_b - z_a
      mesh_obj(h.name + '_pboard%d' % k, bm_box(pw + 0.01, 0.008, ph + 0.01, (cx, -T * 0.55, z_a + ph / 2)), oak, parent=h, grain=2)
      mesh_obj(h.name + '_field%d' % k, bm_box(pw - 0.05, 0.01, ph - 0.05, (cx, -T * 0.55 - 0.005, z_a + ph / 2), bevel=0.0045, seg=3), oak, parent=h, grain=2)
      for (bx, bz, bsx, bsz) in ((cx, z_a + 0.004, pw, 0.008), (cx, z_b - 0.004, pw, 0.008), (cx - pw / 2 + 0.004, z_a + ph / 2, 0.008, ph - 0.016), (cx + pw / 2 - 0.004, z_a + ph / 2, 0.008, ph - 0.016)):
        mesh_obj(h.name + '_bead%d' % len(h.children), bm_box(bsx, 0.006, bsz, (bx, -T + 0.003 - 0.002, bz), bevel=0.0028, seg=3), oak, parent=h, grain=2 if bsz > bsx else 0)
    pull(h, -side * (dw - 0.036), Z_D0 + Dh * 0.52)
    for zf in (0.1, 0.5, 0.9):   # brass butt hinge knuckle on the door's turning axis, with turned end caps
      z_ = Z_D0 + Dh * zf
      mesh_obj(h.name + '_hinge%d' % len(h.children), bm_taper_leg((0, 0, z_ - 0.035), (0, 0, z_ + 0.035), 0.009, 0.009, round_=True, seg=12), brass, parent=h)
      for e in (-1, 1):
        f_ = mesh_obj(h.name + '_hfin%d' % len(h.children), bm_lathe([(0, 0), (0.0045, 0), (0.0045, 0.002), (0, 0.004)], 12), brass, parent=h)
        f_.location = (0, 0, z_ + e * 0.035); f_.rotation_euler = (0 if e > 0 else math.pi, 0, 0)
    if side > 0:   # keyhole escutcheon on the right door's meeting stile
      e = mesh_obj(h.name + '_esc', bm_lathe([(0, 0), (0.014, 0), (0.012, 0.0025), (0, 0.003)], 20), mat_once('hbrass', hm_), parent=h)
      e.rotation_euler = (math.radians(90), 0, 0); e.location = (-side * (dw - 0.036), -T, Z_D0 + Dh * 0.43)
      e.scale = (0.7, 1.0, 1.0)
      kh = mesh_obj(h.name + '_keyhole', bm_box(0.004, 0.002, 0.012, (-side * (dw - 0.036), -T - 0.003, Z_D0 + Dh * 0.43 - 0.002)), mat_once('keyhole', lambda: flat_mat('keyhole dark metal', (0.03, 0.025, 0.02), rough=0.6, metal=1.0)), parent=h)
  # base drawer: spare bedding
  bw, bd, dh = Wd - 2 * T - 0.006, Dp - 0.06, Z_DR1 - Z_DR0
  dr = empty(ID + '_drawer0', (0, y0, Z_DR0), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.4})
  mesh_obj(dr.name + '_front', bm_box(Wd - 2 * T - 0.004, 0.02, dh - 0.004, (0, -0.01, dh / 2), bevel=0.003), oak, parent=dr, grain=0)
  mesh_obj(dr.name + '_fbead', bm_box(Wd - 2 * T - 0.06, 0.004, dh - 0.06, (0, -0.021, dh / 2), bevel=0.0018, seg=3), oak, parent=dr, grain=0)
  bh = dh - 0.04; db = bmesh.new()
  for (sx_, sy_, sz_, c_) in ((0.01, bd, bh, (-bw / 2 + 0.005, bd / 2 + 0.002, 0.012 + bh / 2)), (0.01, bd, bh, (bw / 2 - 0.005, bd / 2 + 0.002, 0.012 + bh / 2)), (bw, 0.01, bh, (0, bd - 0.003, 0.012 + bh / 2)), (bw, bd, 0.006, (0, bd / 2 + 0.002, 0.015))):
    bm_merge(db, bm_box(sx_, sy_, sz_, c_))
  mesh_obj(dr.name + '_box', db, carc, parent=dr)
  for sx in (-1, 1): pull(dr, sx * bw / 4, dh / 2, vertical=False, L=0.12, yf=-0.023)
  bl = scan_mat('wool blanket', 'knitted_fleece', '1k', rough_min=0.85, sat=0.7, target=(0.55, 0.50, 0.42))
  n = content('bedding', 'folded spare blanket and sheets', 'tool', ['hold', 'use'], dr, (0, bd / 2, 0.018))
  for j in range(2):
    for q in range(2): mesh_obj(n.name + '_f%d%d' % (j, q), bm_box(0.4, 0.42, 0.06, (-0.21 + j * 0.42, 0, 0.03 + q * 0.062), bevel=0.02, seg=3), bl, parent=n)
  use_point('open_doors', (0, y0 - 0.5, 1.2), 'open', target='door_l', reach=0.6); use_point('open_door_r', (0.2, y0 - 0.5, 1.2), 'open', target='door_r', reach=0.6)
  use_point('open_drawer0', (0, y0 - 0.7, 1.2), 'open', target='drawer0', reach=0.5, look_at=[0, y0 - 0.2, Z_DR0 + 0.1])
  use_point('store', (0, 0, 1.2), 'store', volume_l=round((Wd - 2 * T) * Dp * 1.5 * 1000))
  fabs = [('cotton shirt', 'stretch_poplin', (0.80, 0.84, 0.90)), ('denim shirt', 'denim_fabric', (0.30, 0.38, 0.52)), ('jersey top', 'jersey_melange', (0.55, 0.55, 0.56)), ('wool coat', 'caban', (0.22, 0.20, 0.19))]
  hm = scan_mat('hanger wood', 'oak_veneer_01', '1k', rough_min=0.45)
  for k, (nm_, asset, col) in enumerate(fabs):
    fm = scan_mat(nm_, asset, '1k', rough_min=0.7, sat=0.8, target=col); x = -0.36 + k * 0.13 + (0.06 if k == 3 else 0)
    L_ = 0.95 if 'coat' in nm_ else 0.72
    n = content('garment%d' % k, nm_ + ' on a hanger', 'tool', ['hold', 'wear'], ROOT, (x, 0.02, 1.70), hangs=True)
    mesh_obj(n.name + '_hanger', bm_tube([Vector((0, -0.2, -0.06)), Vector((0, 0, -0.03)), Vector((0, 0.2, -0.06))], 0.006, 10), hm, parent=n)
    mesh_obj(n.name + '_hook', bm_tube([Vector((0, 0, -0.03)), Vector((0, 0, 0.01)), Vector((0, -0.015, 0.018))], 0.002, 8), chrome, parent=n)
    g = bmesh.new(); rows = []; NZ = 10
    for j in range(NZ + 1):
      t_ = j / NZ; z = -0.055 - L_ * t_; hw = 0.08 + 0.15 * min(1, t_ * 6) + 0.01 * math.sin(t_ * 9); th = 0.012 + 0.02 * min(1, t_ * 4)
      rows.append([g.verts.new((th * math.cos(a_) + 0.003 * math.sin(j + a_ * 3), hw * math.sin(a_), z)) for a_ in [2 * math.pi * i / 16 for i in range(16)]])
    for j in range(NZ):
      for i in range(16): g.faces.new((rows[j][i], rows[j][(i + 1) % 16], rows[j + 1][(i + 1) % 16], rows[j + 1][i]))
    g.faces.new(rows[-1][::-1]); g.faces.new(rows[0])
    mesh_obj(n.name + '_cloth', g, fm, parent=n)
  zf = Z_D0 - 0.006
  kn = scan_mat('jumper knit', 'knitted_fleece', '1k', rough_min=0.8, sat=0.8, target=(0.45, 0.20, 0.16))
  n = content('jumpers', 'folded jumpers', 'tool', ['hold', 'wear'], ROOT, (-0.22, -0.02, zf))
  for k in range(3): mesh_obj(n.name + '_f%d' % k, bm_box(0.32, 0.26, 0.06, (rnd.uniform(-0.01, 0.01), 0, 0.03 + k * 0.062), bevel=0.02, seg=3), kn, parent=n)
  lea = scan_mat('shoe leather', 'brown_leather', '1k', rough_min=0.5, target=(0.25, 0.15, 0.09))
  n = content('shoes', 'pair of leather shoes', 'tool', ['wear', 'hold'], ROOT, (0.22, -0.05, zf))
  for sx in (-0.055, 0.055):
    s = bm_box(0.095, 0.27, 0.07, (sx, 0, 0.035), bevel=0.03, seg=4)
    for v in s.verts:
      if v.co.y > 0.05: v.co.z *= 0.75
    mesh_obj(n.name + '_s%d' % (sx > 0), s, lea, parent=n)
  bx = flat_mat('storage box linen board', (0.42, 0.38, 0.30), rough=0.75, bump=0.4)
  n = content('hatbox', 'lidded storage box', 'tool', ['hold', 'store', 'open'], ROOT, (0.1, 0.03, 1.78 + T / 2))
  mesh_obj(n.name + '_body', bm_box(0.36, 0.30, 0.085, (0, 0, 0.0425), bevel=0.003), bx, parent=n)
  mesh_obj(n.name + '_lid', bm_box(0.368, 0.308, 0.02, (0, 0, 0.085 + 0.006), bevel=0.003), bx, parent=n)
  META.update(era='VI', type='wardrobe', mass_kg=80, front=[0, -1])

elif RECIPE == 'plank_chest':
  # era II-III storage chest of split/adzed planks with forged iron straps and a hinged lid; wool blankets inside.
  L, Wc, Hc, T = 0.90, 0.50, 0.48, 0.03; parts = []
  wood = scan_mat('chest planks', os.environ.get('WOOD', 'rough_wood'), '2k', rough_min=0.55, sat=0.7, target=(0.42, 0.32, 0.22))
  iron = flat_mat('strap iron black oxide', (0.07, 0.065, 0.06), rough=0.7, metal=0.0)   # forged, blackened with oil and soot: not bright metal
  for (sx_, sy_, sz_, c_, g_) in ((L, T, Hc, (0, -Wc / 2 + T / 2, Hc / 2), 0), (L, T, Hc, (0, Wc / 2 - T / 2, Hc / 2), 0), (T, Wc - 2 * T, Hc, (-L / 2 + T / 2, 0, Hc / 2), 1), (T, Wc - 2 * T, Hc, (L / 2 - T / 2, 0, Hc / 2), 1), (L - 2 * T, Wc - 2 * T, T, (0, 0, 0.05 + T / 2), 0)):
    b = bm_box(sx_, sy_, sz_, c_, bevel=0.004, seg=2)
    for v in b.verts: v.co += Vector((0, 0, 0)) + 0.0025 * Vector((noise.noise(v.co * 7), noise.noise(v.co * 7 + Vector((5, 0, 0))), 0))   # hand-worked, not machine-true
    parts.append(mesh_obj(ID + '_plank%d' % len(parts), b, wood, grain=g_))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_skid%d' % sx, bm_box(0.06, Wc + 0.02, 0.05, (sx * (L / 2 - 0.1), 0, 0.025), bevel=0.006), wood, grain=1))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_strap%d%d' % (sx, sy), bm_box(0.04, 0.004, Hc - 0.04, (sx * (L / 2 - 0.12), sy * (Wc / 2 + 0.002), Hc / 2), bevel=0.0015), iron))
  finish_static(parts)
  lid = empty(ID + '_lid', (0, Wc / 2, Hc), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': -85, 'mass_kg': 8, 'stay': 'chain'})
  lb = bm_box(L + 0.02, Wc + 0.02, T, (0, -Wc / 2, T / 2), bevel=0.005, seg=2)
  for v in lb.verts: v.co += 0.002 * Vector((noise.noise(v.co * 7), 0, noise.noise(v.co * 7 + Vector((0, 3, 0)))))
  mesh_obj(ID + '_lid_top', lb, wood, parent=lid, grain=0)
  for sx in (-1, 1): mesh_obj(ID + '_lid_strap%d' % sx, bm_box(0.04, Wc + 0.03, 0.004, (sx * (L / 2 - 0.12), -Wc / 2, T + 0.002), bevel=0.0015), iron, parent=lid)
  mesh_obj(ID + '_lid_hasp', bm_box(0.05, 0.004, 0.08, (0, -Wc - 0.012, -0.02), bevel=0.002), iron, parent=lid)
  use_point('open_lid', (0, -Wc / 2 - 0.45, 1.5), 'open', target='lid', reach=0.6, look='down'); use_point('store', (0, 0, Hc / 2), 'store', volume_l=round((L - 2 * T) * (Wc - 2 * T) * (Hc - 0.08) * 1000))
  use_point('sit', (0.25, -Wc / 2 + 0.1, Hc + T), 'sit', seat_h=round(Hc + T, 3), facing=[0, -1])
  wl = scan_mat('wool blanket', 'poly_wool_herringbone', '1k', rough_min=0.8, sat=0.8, target=(0.48, 0.40, 0.30))
  n = content('blankets', 'folded wool blankets', 'tool', ['hold', 'cover', 'wear'], ROOT, (0, 0, 0.05 + T))
  for k in range(3): mesh_obj(n.name + '_b%d' % k, bm_box(L - 2 * T - 0.08, Wc - 2 * T - 0.06, 0.07, (rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01), 0.035 + k * 0.072), bevel=0.025, seg=3), wl, parent=n)
  META.update(era='II', type='chest', mass_kg=28)

elif RECIPE == 'washbasin':
  # bathroom pedestal washbasin, original design: oval vitreous-china basin 0.56 x 0.45, rim at 0.85 m, back deck with a
  # mono-block lever tap (water node like the kitchen sink), overflow slot, plug, pedestal. Soap + folded hand towel.
  china = flat_mat('vitreous china glaze', (0.88, 0.88, 0.86), rough=0.12, spec=0.5); chrome = flat_mat('tap chrome metal', (0.86, 0.86, 0.87), rough=0.06, metal=1.0)
  water = flat_mat('water stream glass', (0.9, 0.95, 1.0), rough=0.02, transmission=1.0); parts = []
  RT, BY = 0.85, 0.8   # rim height, oval y/x ratio
  def ov(t, z, r): return r * BY / math.sqrt((BY * math.cos(t)) ** 2 + math.sin(t) ** 2)
  prof = [(0.0, 0.69), (0.12, 0.69), (0.2, 0.71), (0.255, 0.76), (0.278, 0.82), (0.28, RT - 0.006), (0.274, RT), (0.25, RT), (0.243, RT - 0.01), (0.215, RT - 0.06), (0.15, RT - 0.12), (0.06, RT - 0.145), (0.0, RT - 0.148)]
  parts.append(mesh_obj(ID + '_basin', bm_lathe(prof, 72, ov), china))
  parts.append(mesh_obj(ID + '_deck', bm_box(0.3, 0.07, 0.03, (0, 0.17, RT - 0.015), bevel=0.012, seg=3), china))
  parts.append(mesh_obj(ID + '_pedestal', bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.125, 0.012), (0.085, 0.06), (0.075, 0.35), (0.09, 0.62), (0.12, 0.7), (0.0, 0.7)], 48, lambda t, z, r: r * (0.85 if abs(math.sin(t)) > 0.7 else 1)), china))
  parts[-1].location = (0, 0.06, 0)
  parts.append(mesh_obj(ID + '_plug', bm_lathe([(0, RT - 0.149), (0.02, RT - 0.149), (0.02, RT - 0.146), (0, RT - 0.145)], 24), chrome))
  tx, ty = 0.0, 0.175; parts.append(mesh_obj(ID + '_tapbody', bm_lathe([(0, RT), (0.022, RT), (0.02, RT + 0.012), (0.017, RT + 0.11), (0, RT + 0.11)], 32), chrome)); parts[-1].location = (tx, ty, 0)
  parts.append(mesh_obj(ID + '_spout', bm_tube([Vector((tx, ty, RT + 0.095)), Vector((tx, ty - 0.06, RT + 0.1)), Vector((tx, ty - 0.11, RT + 0.085))], 0.011, 16), chrome))
  finish_static(parts)
  lv = empty(ID + '_lever', (tx, ty, RT + 0.11), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 30], 'target': ID + '_water'})
  mesh_obj(ID + '_lever_arm', bm_taper_leg((0, 0.0, 0.0), (0, 0.07, 0.02), 0.012, 0.008, round_=True, seg=10), chrome, parent=lv)
  ws = empty(ID + '_water', (tx, ty - 0.11, RT + 0.08), ROOT, {'use': 'water', 'flow_l_min': 5, 'on_by': 'use_lever', 'visible_when_on': True})
  mesh_obj(ID + '_water_stream', bm_taper_leg((0, 0, 0), (0, 0, -0.2), 0.008, 0.006, round_=True, seg=12), water, parent=ws)
  use_point('wash', (0, -0.05, RT - 0.08), 'wash', basin_l=8); use_point('lever', (tx, ty + 0.07, RT + 0.13), 'switch', target=ID + '_lever', press='lift')
  c_soap('soap', ROOT, (0.1, 0.17, RT), (0, 0, 0.2))
  tw_ = scan_mat('towel terry', 'terry_cloth', '1k', rough_min=0.85, sat=0.8, target=(0.62, 0.70, 0.72))
  n = content('towel', 'folded hand towel', 'tool', ['hold', 'dry', 'wash'], ROOT, (-0.1, 0.17, RT))
  mesh_obj(n.name + '_fold', bm_box(0.13, 0.065, 0.03, (0, 0, 0.015), bevel=0.012, seg=3), tw_, parent=n)
  META.update(era='VI', type='washbasin', mass_kg=24, front=[0, -1])

elif RECIPE == 'toilet':
  # close-coupled toilet, original design: vitreous china pan on a foot, cistern with a top push button (flushes:
  # water node in the bowl), hinged seat and lid. Seat 0.41 m. A roll of toilet paper on the cistern.
  china = flat_mat('vitreous china glaze', (0.88, 0.88, 0.86), rough=0.12, spec=0.5); seatm = flat_mat('seat white plastic', (0.86, 0.86, 0.84), rough=0.3, spec=0.5)
  chrome = flat_mat('button chrome metal', (0.86, 0.86, 0.87), rough=0.08, metal=1.0); water = flat_mat('bowl water glass', (0.85, 0.92, 0.95), rough=0.02, transmission=1.0); parts = []
  SH = 0.395; BY = 0.78
  def ov(t, z, r):   # longer to the front (-y): an egg plan
    e = r * BY / math.sqrt((BY * math.cos(t)) ** 2 + math.sin(t) ** 2); return e * (1.0 + 0.12 * max(0.0, -math.sin(t)) ** 0.6)   # 15 Dec: was a 12 % STEP at the sides (sin t = 0): it showed as a notch in the rim
  # 15 Dec (Duet, step 1 three-view check): the cistern read as floating over a narrow neck, the cistern was a hard slab
  # and nothing said "plumbed in". Now: a waisted foot (trapway) that sweeps out to a rolled rim, a rear deck that the
  # cistern sits ON, a softened cistern and lid, a dual-flush plate in a chrome ring, chrome seat-hinge posts, domed
  # floor-bolt caps, and a braided supply hose down to an angle valve and wall rose (left, as most are fitted).
  outer = cr_profile([(0.125, 0.0), (0.118, 0.05), (0.115, 0.11), (0.135, 0.19), (0.165, 0.265), (0.19, 0.335), (0.199, SH - 0.015)], 3)
  prof = [(0.0, 0.0)] + outer + [(0.2, SH - 0.004), (0.193, SH), (0.172, SH), (0.162, SH - 0.02), (0.14, SH - 0.08), (0.1, SH - 0.16), (0.06, SH - 0.21), (0.0, SH - 0.225)]
  bowl = bm_lathe(prof, 72, ov); bmesh.ops.translate(bowl, verts=bowl.verts, vec=(0, -0.06, 0)); parts.append(mesh_obj(ID + '_pan', bowl, china))
  parts.append(mesh_obj(ID + '_water', bm_lathe([(0, SH - 0.2), (0.07, SH - 0.2), (0.0, SH - 0.2 + 0.0005)], 48, ov), water)); parts[-1].location = (0, -0.06, 0)
  DZ = SH - 0.004   # rear deck top: the pan's back runs up to carry the cistern (close-coupled)
  dk = bm_round_box(0.32, 0.29, DZ, (0, 0.185, DZ / 2), r=0.045, n=8)
  for v in dk.verts:   # the trap housing narrows toward the floor and its back leans in, so pan and deck read as one casting
    f_ = max(0.0, v.co.z) / DZ; v.co.x *= 0.74 + 0.26 * f_ ** 1.6; v.co.y = 0.04 + (v.co.y - 0.04) * (0.84 + 0.16 * f_)
  parts.append(mesh_obj(ID + '_deck', dk, china))
  CB = SH + 0.004; CH_ = 0.37; LT = CB + CH_ + 0.024   # cistern bottom, height, lid top
  parts.append(mesh_obj(ID + '_cistern', bm_round_box(0.38, 0.17, CH_, (0, 0.24, CB + CH_ / 2), r=0.025, n=6), china))
  parts.append(mesh_obj(ID + '_cistern_lid', bm_round_box(0.392, 0.182, 0.024, (0, 0.24, LT - 0.012), r=0.01, n=4), china))
  parts.append(mesh_obj(ID + '_flush_ring', bm_lathe([(0.0245, 0.0), (0.03, 0.0), (0.03, 0.002), (0.028, 0.0035), (0.0245, 0.0035)], 48), chrome)); parts[-1].location = (0, 0.24, LT)
  for sx in (-1, 1):   # seat hinge posts on the deck, behind the seat
    parts.append(mesh_obj(ID + '_hinge%d' % sx, bm_lathe([(0.0, 0.0), (0.009, 0.0), (0.009, 0.013), (0.007, 0.016), (0.0, 0.017)], 24), chrome)); parts[-1].location = (sx * 0.09, 0.125, DZ - 0.005)
    parts.append(mesh_obj(ID + '_boltcap%d' % sx, bm_lathe([(0.0, 0.0), (0.016, 0.0), (0.016, 0.007), (0.012, 0.014), (0.006, 0.0175), (0.0, 0.018)], 24), china)); parts[-1].location = (sx * 0.14, 0.0, 0.0)
  braid = brushed_mat('braided hose steel', base=(0.62, 0.62, 0.61), n=512)
  HX = -0.175
  parts.append(mesh_obj(ID + '_inlet_nut', bm_lathe([(0.0, 0.0), (0.01, 0.0), (0.01, 0.0125), (0.0, 0.0125)], 6), chrome)); parts[-1].location = (HX, 0.29, CB - 0.012 + 0.0005)
  hp = [Vector((HX, 0.29, CB - 0.012)), Vector((HX - 0.002, 0.293, CB - 0.06)), Vector((HX - 0.008, 0.303, 0.30)), Vector((HX - 0.013, 0.318, 0.245)), Vector((HX - 0.015, 0.325, 0.205))]
  parts.append(mesh_obj(ID + '_supply_hose', bm_tube(hp, 0.0045, 10), braid))
  VX, VY, VZ = HX - 0.015, 0.325, 0.18
  parts.append(mesh_obj(ID + '_valve_body', bm_turned((VX, VY, VZ - 0.012), (VX, VY, VZ + 0.026), [(0, 0.022), (0.3, 0.024), (0.5, 0.02), (0.75, 0.016), (1.0, 0.014)], 20), chrome))
  parts.append(mesh_obj(ID + '_valve_stub', bm_turned((VX, VY, VZ), (VX, 0.36, VZ), [(0, 0.016), (0.85, 0.016), (0.86, 0.05), (1.0, 0.05)], 24), chrome))   # pipe to the wall + its rose
  parts.append(mesh_obj(ID + '_valve_lever', bm_box(0.034, 0.01, 0.008, (VX - 0.028, VY, VZ + 0.004), bevel=0.002), chrome))
  finish_static(parts)
  bt = empty(ID + '_button', (0, 0.24, LT), ROOT, {'use': 'switch', 'joint': 'press', 'axis': [0, 0, -1], 'travel_m': 0.006, 'target': ID + '_flush'})
  for sx in (-1, 1):   # dual flush: two half plates with a 1.5 mm split (one press empty: both flush in the game)
    hb = bm_lathe([(0.0, 0.0), (0.0225, 0.0), (0.0225, 0.0035), (0.0205, 0.005), (0.0, 0.0055)], 48, closed_top=True)
    bmesh.ops.bisect_plane(hb, geom=hb.verts[:] + hb.edges[:] + hb.faces[:], plane_co=(0, 0, 0), plane_no=(-sx, 0, 0), clear_inner=True)
    bmesh.ops.holes_fill(hb, edges=[e for e in hb.edges if e.is_boundary], sides=0)
    bmesh.ops.translate(hb, verts=hb.verts, vec=(sx * 0.00075, 0, 0)); mesh_obj(ID + '_button_cap%d' % sx, hb, chrome, parent=bt)
  fl = empty(ID + '_flush', (0, -0.06, SH - 0.19), ROOT, {'use': 'water', 'litres': 4.5, 'on_by': 'use_flush', 'visible_when_on': True})
  mesh_obj(ID + '_flush_stream', bm_lathe([(0.0, 0.0), (0.1, 0.0), (0.0, 0.002)], 32, ov), water, parent=fl)
  for nm_, z0, od in (('seat', SH, -88), ('lid', SH + 0.02, -93)):
    h = empty(ID + '_' + nm_, (0, 0.1, z0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': od})
    if nm_ == 'seat':
      ring = bm_lathe([(0.115, 0), (0.195, 0), (0.198, 0.012), (0.19, 0.02), (0.12, 0.02), (0.112, 0.01)], 64, ov); bmesh.ops.translate(ring, verts=ring.verts, vec=(0, -0.16, 0))
      bmesh.ops.reverse_faces(ring, faces=ring.faces[:]) if False else None
    else:
      ring = bm_lathe([(0.0, 0.0), (0.198, 0.0), (0.2, 0.012), (0.19, 0.022), (0.0, 0.024)], 64, ov); bmesh.ops.translate(ring, verts=ring.verts, vec=(0, -0.16, 0))
    mesh_obj(h.name + '_' + nm_, ring, seatm, parent=h)
  # shown with the lid up (the game closes it)
  use_point('sit', (0, -0.12, SH + 0.02), 'sit', seat_h=SH + 0.02, facing=[0, -1], ring=True)
  use_point('flush', (0, 0.24, LT + 0.03), 'switch', target=ID + '_button', press='push')
  use_point('open_lid', (0, -0.6, 1.5), 'open', target='lid', reach=0.5, look='down', look_at=[0, -0.08, SH - 0.12])   # lid rests against the cistern
  pr = flat_mat('toilet paper', (0.93, 0.92, 0.89), rough=0.9, spec=0.3)
  n = content('paper', 'roll of toilet paper', 'tool', ['hold', 'tear', 'wipe'], ROOT, (0.115, 0.24, LT))
  mesh_obj(n.name + '_roll', bm_lathe([(0.022, 0.0), (0.055, 0.0), (0.056, 0.05), (0.055, 0.1), (0.022, 0.1), (0.022, 0.0)], 40, lambda t, z, r: r + (0.0004 * math.sin(t * 60) if r > 0.05 else 0)), pr, parent=n)
  META.update(era='VI', type='toilet', mass_kg=30, front=[0, -1])

elif RECIPE == 'washing_machine':
  # front-loading washing machine, original design: 0.60 x 0.58 x 0.85 m enamel cabinet, round door (chrome ring,
  # glass bowl) hinged on the left, detergent drawer top-left, program dial + buttons, drum visible through the glass.
  Wd, Dp, Ht = 0.60, 0.58, 0.85; parts = []
  enamel = flat_mat('body enamel', (0.82, 0.82, 0.80), rough=0.3, spec=0.5); panel = flat_mat('control panel white plastic', (0.86, 0.86, 0.85), rough=0.35)
  steel = brushed_mat('drum brushed steel metal'); chrome = flat_mat('door ring chrome metal', (0.8, 0.8, 0.82), rough=0.12, metal=1.0)
  glass = flat_mat('door bowl glass', (0.85, 0.9, 0.9), rough=0.05, transmission=1.0); dark = flat_mat('gasket rubber', (0.05, 0.05, 0.055), rough=0.6)
  lamp = flat_mat('display emissive', (0.05, 0.08, 0.06), rough=0.3, emit=((0.3, 1.0, 0.5), 0.0))
  y0 = -Dp / 2
  sh = bm_box(Wd, Dp, Ht - 0.02, (0, 0, 0.01 + (Ht - 0.02) / 2), bevel=0.012, seg=3)
  bmesh.ops.delete(sh, geom=[f for f in sh.faces if f.normal.y < -0.99], context='FACES')   # front opened: drum shows through the porthole
  parts.append(mesh_obj(ID + '_shell', sh, enamel))
  for sx in (-1, 1):   # screw-adjustable feet carry the cabinet 1 cm off the floor (it floated, world_rules 11 Dec)
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx, sy), bm_lathe([(0, 0), (0.02, 0), (0.02, 0.004), (0.008, 0.006), (0.008, 0.0115), (0, 0.0115)], 16), dark)); parts[-1].location = (sx * (Wd / 2 - 0.05), sy * (Dp / 2 - 0.05), 0)
  fr = bmesh.new(); cz = 0.42; R0 = 0.17
  for k in range(48):   # front panel with a round hole: ring of quads from the hole out to a square
    a0, a1 = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
    def sq(a): c, s = math.cos(a), math.sin(a); m = max(abs(c), abs(s)); return (c / m * 0.29, s / m * 0.29)
    p = [fr.verts.new((R0 * math.cos(a0), y0, cz + R0 * math.sin(a0))), fr.verts.new((R0 * math.cos(a1), y0, cz + R0 * math.sin(a1)))]
    q1, q0 = sq(a1), sq(a0); p += [fr.verts.new((q1[0], y0, cz + q1[1])), fr.verts.new((q0[0], y0, cz + q0[1]))]
    fr.faces.new(p[::-1])
  bm_merge(fr, bm_box(Wd - 0.004, 0.004, cz - 0.29 - 0.01, (0, y0, 0.01 + (cz - 0.29 - 0.01) / 2)))
  bm_merge(fr, bm_box(Wd - 0.004, 0.004, Ht - 0.13 - (cz + 0.29), (0, y0, (cz + 0.29 + Ht - 0.13) / 2)))
  bmesh.ops.remove_doubles(fr, verts=fr.verts[:], dist=1e-5); parts.append(mesh_obj(ID + '_front', fr, enamel))
  parts.append(mesh_obj(ID + '_panel', bm_box(Wd - 0.004, 0.02, 0.11, (0, y0 - 0.006, Ht - 0.075), bevel=0.006), panel))
  drum = bm_lathe([(R0 + 0.01, 0.0), (0.2, 0.06), (0.21, 0.4), (0.0, 0.42)], 48)
  for v in drum.verts: v.co = Vector((v.co.x, v.co.z, v.co.y))
  bmesh.ops.reverse_faces(drum, faces=drum.faces[:]); bmesh.ops.translate(drum, verts=drum.verts, vec=(0, y0 + 0.005, cz))
  parts.append(mesh_obj(ID + '_drum', drum, steel))
  gk = bm_lathe([(R0 + 0.005, 0.0), (R0 - 0.01, 0.02), (R0 + 0.01, 0.045)], 48)
  for v in gk.verts: v.co = Vector((v.co.x, v.co.z + y0, v.co.y + cz))
  parts.append(mesh_obj(ID + '_gasket', gk, dark))
  parts.append(mesh_obj(ID + '_display', bm_box(0.09, 0.004, 0.03, (0.08, y0 - 0.017, Ht - 0.07)), lamp))
  finish_static(parts)
  dial = empty(ID + '_dial', (-0.05, y0 - 0.016, Ht - 0.075), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 330], 'target': ID + '_light_display', 'programs': ['cotton 40', 'cotton 60', 'synthetics', 'wool', 'quick 30', 'rinse', 'spin']})
  dm = bm_lathe([(0, 0), (0.03, 0), (0.03, 0.022), (0.026, 0.028), (0, 0.028)], 32)
  for v in dm.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
  mesh_obj(ID + '_dial_knob', dm, chrome, parent=dial)
  empty(ID + '_light_display', (0.08, y0 - 0.02, Ht - 0.07), ROOT, {'use': 'light', 'on_by': 'use_dial', 'lumen': 2, 'kelvin': 6500, 'emitter': ID + '_display'})
  dr = empty(ID + '_drawer', (-Wd / 2 + 0.11, y0 - 0.016, Ht - 0.075), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.3, 'holds': 'detergent'})
  mesh_obj(ID + '_drawer_front', bm_box(0.18, 0.012, 0.08, (0, 0, 0), bevel=0.004), panel, parent=dr)
  hx = -R0 - 0.06
  door = empty(ID + '_door', (hx, y0 - 0.005, cz), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -100, 'mass_kg': 3})
  ring = bm_lathe([(R0 + 0.04, 0.0), (R0 + 0.045, 0.02), (R0 + 0.02, 0.04), (R0 - 0.01, 0.035), (R0 - 0.012, 0.01)], 48)
  for v in ring.verts: v.co = Vector((v.co.x - hx, -v.co.z, v.co.y))
  mesh_obj(ID + '_door_ring', ring, chrome, parent=door)
  bowl = bm_lathe([(R0 - 0.01, 0.03), (R0 - 0.03, 0.0), (0.09, -0.06), (0.0, -0.07)], 40)
  for v in bowl.verts: v.co = Vector((v.co.x - hx, -v.co.z, v.co.y))
  mesh_obj(ID + '_door_glass', bowl, glass, parent=door)
  door.rotation_euler = (0, 0, 0)
  use_point('switch', (-0.05, y0 - 0.06, Ht - 0.075), 'switch', target=ID + '_dial', press='turn')
  use_point('open_door', (0, y0 - 0.55, 0.6), 'open', target='door', reach=0.6, look_at=[0, y0 + 0.2, cz])
  use_point('load', (0, y0 + 0.1, cz), 'store', volume_l=55, holds='laundry 8 kg')
  use_point('wash', (0, y0 - 0.4, 0.6), 'wash', program_by='use_switch')
  lbl = label_mat('detergent box print', 'detergent_box') if os.path.exists(_label_file('detergent_box')) else flat_mat('detergent box', (0.2, 0.45, 0.7), rough=0.5)
  n = content('detergent', 'box of washing powder', 'tool', ['open', 'pour', 'wash'], ROOT, (Wd / 2 - 0.12, 0.0, Ht - 0.01))
  b = bm_box(0.16, 0.08, 0.2, (0, 0, 0.1), bevel=0.002); planar_uv(b, 0.16, 0.2, 0.5, 0.0)
  uvl = b.loops.layers.uv.verify()
  for f in b.faces:
    for l in f.loops: l[uvl].uv = ((l.vert.co.x + 0.08) / 0.16 if abs(f.normal.y) > 0.5 else (l.vert.co.y + 0.04) / 0.16, l.vert.co.z / 0.2)
  mesh_obj(n.name + '_box', b, lbl, parent=n, uv=False)
  bk = scan_mat('laundry basket wicker', os.environ.get('WICKER', 'rough_linen'), '1k', rough_min=0.8, sat=0.6, target=(0.72, 0.66, 0.56))
  n = content('laundry', 'folded laundry on top', 'tool', ['hold', 'wash', 'wear'], ROOT, (-0.08, 0.02, Ht - 0.01))
  for k in range(3): mesh_obj(n.name + '_t%d' % k, bm_box(0.28, 0.22, 0.035, (rnd.uniform(-0.01, 0.01), 0, 0.0175 + k * 0.036), bevel=0.012, seg=3), scan_mat('laundry %d' % k, ('cotton_jersey', 'terry_cloth', 'denim_fabric')[k], '1k', rough_min=0.8, sat=0.7, target=((0.85, 0.85, 0.83), (0.55, 0.62, 0.68), (0.28, 0.35, 0.48))[k]), parent=n)
  META.update(era='VI', type='washing_machine', mass_kg=68, power_w=2100, front=[0, -1])

elif RECIPE in ('bed_double', 'bed_single'):
  # modern bed, original design: oak frame on legs, channel-tufted upholstered headboard, sprung mattress under a
  # fitted sheet, lofty linen duvet that rounds the mattress edges and hangs in folds (sides + foot), white top sheet
  # turned down over it, pillows stacked two deep, a knitted throw across the foot. REDO 13 Dec (owner: bedding flat
  # and plain). Double 1.60 x 2.10, single 0.95 x 2.05; mattress top 0.50 m. Head at +y (against the wall), foot -y.
  W_ = 1.6 if RECIPE == 'bed_double' else 0.95; L_ = 2.1 if RECIPE == 'bed_double' else 2.05; parts = []
  oak = scan_mat('bed oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35)
  fab = scan_mat('headboard fabric', 'poly_wool_herringbone', '1k', rough_min=0.75, sat=0.5, target=(0.42, 0.42, 0.40))
  sheet = scan_mat('fitted sheet cotton', 'stretch_poplin', '1k', rough_min=0.75, sat=0.2, target=(0.86, 0.86, 0.84))
  duv = scan_mat('duvet cover linen', 'rough_linen', '1k', rough_min=0.8, sat=0.6, target=(0.62, 0.57, 0.49))
  thr = scan_mat('knitted throw wool', 'knitted_fleece', '1k', rough_min=0.85, sat=0.75, target=(0.46, 0.24, 0.15))
  fz = 0.28   # frame rail top
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_rail%d' % sx, bm_box(0.04, L_ - 0.06, 0.16, (sx * (W_ / 2 - 0.02), -0.01, fz - 0.08), bevel=0.004), oak, grain=1))
  parts.append(mesh_obj(ID + '_footrail', bm_box(W_, 0.04, 0.16, (0, -L_ / 2 + 0.02, fz - 0.08), bevel=0.004), oak, grain=0))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_taper_leg((sx * (W_ / 2 - 0.04), sy * (L_ / 2 - 0.05), fz - 0.12), (sx * (W_ / 2 - 0.045), sy * (L_ / 2 - 0.055), 0), 0.05, 0.035, bevel=0.003), oak, grain=2))
  parts.append(mesh_obj(ID + '_slats', bm_box(W_ - 0.08, L_ - 0.1, 0.02, (0, -0.01, fz - 0.03)), oak, grain=1))
  # headboard: oak back board + base, vertical upholstered channels
  hy = L_ / 2 - 0.02; HT = 1.12
  parts.append(mesh_obj(ID + '_headback', bm_box(W_ + 0.04, 0.03, HT - 0.02, (0, hy + 0.025, (HT - 0.02) / 2), bevel=0.004), oak, grain=0))
  NC = 9 if W_ > 1 else 5; cw = (W_ + 0.04) / NC
  for k in range(NC):
    cxk = -(W_ + 0.04) / 2 + cw * (k + 0.5)
    parts.append(mesh_obj(ID + '_chan%d' % k, bm_round_box(cw - 0.003, 0.06, HT - 0.3, (cxk, hy - 0.02, 0.3 + (HT - 0.3) / 2), r=0.024, n=6), fab))
  mt = 0.22; mz = fz - 0.01
  m = bm_box(W_ - 0.06, L_ - 0.12, mt, (0, -0.03, mz + mt / 2), bevel=0.04, seg=4)
  for v in m.verts:
    if v.co.z > mz + mt - 0.01: v.co.z -= 0.006 * (1 - (2 * v.co.x / W_) ** 2) * (1 - (2 * (v.co.y + 0.03) / L_) ** 2)
  parts.append(mesh_obj(ID + '_mattress', m, sheet)); top = mz + mt - 0.006
  finish_static(parts)
  mtop = mz + mt; my0 = -0.03 - (L_ - 0.12) / 2; mxh = W_ / 2 - 0.03
  CX = mxh - 0.04; CY = my0 + 0.04   # edge of the flat mattress top (bevel 0.04 rounds from there)
  def crown(xx, yy, loft, rum, y1, seed):   # loft + rumple over the flat top; fades to 0 at the edges so the wrap stays round
    cr = max(0.0, 1 - (xx / CX) ** 2) ** 0.6 * min(1.0, max(0.0, (yy - CY) / 0.25)) * min(1.0, max(0.0, (y1 - yy) / 0.12))
    wr = 0.5 + 0.5 * noise.noise(Vector((xx * 7.0 + seed, yy * 4.0, 1.7)))   # finer creases on top of the broad rumple
    return loft * cr + rum * cr * (0.5 + 0.5 * noise.noise(Vector((xx * 2.2 + seed, yy * 1.6, 0.3)))) + cr * (0.003 * (0.5 + 0.5 * math.sin(xx * 9 + yy * 5 + seed)) + 0.007 * wr * wr)
  def drape(name, y0, y1, lift, NX, NY, mat, th=0.03, loft=0.0, rum=0.0, drop=0.2, foot=True, fold=0.014, seed=0.0, under=()):
    # under: crowns of the cloth layers beneath (loft, rum, y1, seed): this layer follows their surface
    # cloth outer surface as a grid over the mattress plan, wrapped over the rounded edges: a grid point beyond the
    # flat top (side or foot) is carried round an arc of radius R about the mattress edge and then hangs straight
    # down, with outward-only folds that grow as it falls. solidify pushes th inward, so the underside lands on the host.
    R = 0.04 + lift + th; arc = math.pi / 2 * R; ext = arc + drop
    xs = [-(CX + ext) + 2 * (CX + ext) * i / NX for i in range(NX + 1)]
    yA = (CY - ext) if foot else y0
    ys = [yA + (y1 - yA) * j / NY for j in range(NY + 1)]
    bm_ = bmesh.new(); rows = []
    for yy in ys:
      row = []
      for xx in xs:
        dx = max(0.0, abs(xx) - CX); dy = max(0.0, CY - yy) if foot else 0.0
        s = math.hypot(dx, dy)
        if s < 1e-6:
          hb = sum(crown(xx, yy, *u_) for u_ in under)
          row.append(bm_.verts.new((xx, yy, mtop + lift + th + hb + crown(xx, yy, loft, rum, y1, seed) - top))); continue
        ux, uy = (math.copysign(dx, xx) / s, -dy / s) if True else (0, 0)
        ex = math.copysign(CX, xx) if dx > 0 else xx; ey = CY if dy > 0 else yy   # nearest point on the flat-top edge
        if s <= arc:
          ph = s / R; out = R * math.sin(ph); z = mtop - 0.04 + R * math.cos(ph)
        else:
          t_ = (s - arc) / drop; along = (yy if dx >= dy else xx)
          out = R + fold * min(1.0, t_ * 1.6) * (0.5 + 0.5 * math.sin(along * 2 * math.pi / 0.21 + seed)) + 0.006 * t_
          if under: out += 0.032 * min(1.0, (s - arc) / 0.05)   # clear the folds of the layer hanging beneath (same arc centre, so same depth)
          z = mtop - 0.04 - (s - arc)
        row.append(bm_.verts.new((ex + ux * out, ey + uy * out, z - top)))
      rows.append(row)
    for j in range(NY):
      for i in range(NX): bm_.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    bm_.normal_update(); bmesh.ops.solidify(bm_, geom=bm_.faces[:], thickness=th); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces[:])
    return mesh_obj(name, bm_, mat, parent=n)
  yt = CY + (L_ - 0.12) * 0.64; PILLOW_LEAN = -0.0075
  NXd = 60 if W_ > 1 else 44
  n = content('duvet', 'duvet folded back', 'tool', ['cover', 'sleep'], ROOT, (0, 0, top), drapes=True)
  LOFT, RUM = 0.035, 0.014
  drape(n.name + '_cover', None, yt, 0.002, NXd + 30, 80, duv, th=0.03, loft=LOFT, rum=RUM, drop=0.15, fold=0.02)   # ends 2 cm above the frame rails
  n = content('topsheet', 'top sheet turned down over the duvet', 'tool', ['cover', 'sleep'], ROOT, (0, 0, top), drapes=True)
  DUV = ((LOFT, RUM, yt, 0.0),)
  drape(n.name + '_turn', yt - 0.32, yt - 0.005, 0.002 + 0.03 + 0.002, NXd, 10, sheet, th=0.012, loft=0.004, rum=0.0, drop=0.2, foot=False, fold=0.008, seed=1.3, under=DUV)
  n = content('throw', 'knitted throw across the foot', 'tool', ['cover', 'hold'], ROOT, (0, 0, top), drapes=True)
  drape(n.name + '_knit', None, CY + 0.42, 0.002 + 0.03 + 0.002, NXd, 24, thr, th=0.012, loft=0.004, rum=0.004, drop=0.16, fold=0.01, seed=2.1, under=DUV)
  # sleeping pillows flat; a second pair stands leaning on the headboard behind them (70 deg)
  PA = math.radians(70); PD = 0.44
  for k, x in enumerate((-W_ / 4, W_ / 4) if RECIPE == 'bed_double' else (0,)):
    c_pillow('pillow%d' % k, ROOT, (x, hy - 0.215 - PD / 2 - 0.012, mtop + 0.001))
    c_pillow('pillowback%d' % k, ROOT, (x, hy - 0.05 - PD / 2 * math.cos(PA) - 0.004, mtop + 0.001 + PD / 2 * math.sin(PA) + PILLOW_LEAN), rot=(PA, 0, 0.02 * (1 if k else -1)))
  use_point('lie', (0, -0.05, mtop + 0.03), 'lie', head=[0, L_ / 2 - 0.3], length=round(L_ - 0.12, 2))
  use_point('sit_edge', (0, -L_ / 2 + 0.08, top), 'sit', seat_h=round(top, 3), facing=[0, -1], low=False)
  META.update(era='VI', type='bed', mass_kg=70 if W_ > 1 else 42, front=[0, -1], sleeps=2 if W_ > 1 else 1)

elif RECIPE == 'bath_tub':
  # 13 Dec owner "Rethink fully" (the panel bath read as a concrete box): freestanding double-ended roll-top bath in
  # enamelled cast iron, 1.70 x 0.76 m, rim 0.62 m. One shell: outer wall flares out toward a rolled rim, glossy white
  # enamel inside sloping to both ends, painted outside, four bun feet. Floor-standing bath filler at the head end,
  # wooden bath caddy across the rim holding a folded towel and a soap bottle.
  H_ = 0.62; Z0 = 0.11; WALL = 0.032; RR = 0.022; NS_ = 96; parts = []
  ena = flat_mat('bath enamel glaze', (0.86, 0.86, 0.84), rough=0.07, spec=0.5)
  paint = flat_mat('bath outside painted enamel', (0.075, 0.10, 0.095), rough=0.3, spec=0.5)   # deep green-grey, so the white enamel rim reads
  chrome = flat_mat('filler chrome metal', (0.86, 0.86, 0.87), rough=0.06, metal=1.0)
  water = flat_mat('water stream glass', (0.9, 0.95, 1.0), rough=0.02, transmission=1.0)
  def ao(z): return 0.335 + 0.045 * ((z - Z0) / (H_ - Z0)) ** 1.4   # outer half width: flares toward the rim
  def bo(z): return 0.80 + 0.05 * ((z - Z0) / (H_ - Z0)) ** 1.4      # outer half length
  def ring(a_, b_, z, n_=2.8):   # oval tub plan (n 5 read as a box)
    out = []
    for k in range(NS_):
      t = 2 * math.pi * k / NS_; c, s_ = math.cos(t), math.sin(t)
      out.append((a_ * math.copysign(abs(c) ** (2 / n_), c), b_ * math.copysign(abs(s_) ** (2 / n_), s_), z))
    return out
  R_ = []   # (ring, material): 1 painted outside, 0 enamel (rim + inside)
  for k in range(4):   # underside rounding into the outer wall
    th = (k + 1) / 4 * math.pi / 2; d_ = 0.05 * (1 - math.sin(th)); R_.append((ring(ao(Z0) - d_, bo(Z0) - d_, Z0 - 0.05 * math.cos(th) + 0.05 - 0.05), 1))
  for k in range(1, 13): z = Z0 + (H_ - RR - Z0) * k / 12; R_.append((ring(ao(z), bo(z), z), 1))
  zt = H_ - RR; at, bt = ao(zt), bo(zt)
  for k in range(1, 13):   # rolled rim: a round bead, outside over the top to the inside face
    th = math.pi * k / 12; ov_ = 0.012 * math.sin(th) ** 0.5; R_.append((ring(at + RR * math.cos(th) - RR + ov_, bt + RR * math.cos(th) - RR + ov_, zt + RR * math.sin(th)), 0))   # bead rolls out over the wall
  ai0, bi0 = at - 2 * RR, bt - 2 * RR; zf = Z0 + 0.06   # inner floor height
  for k in range(1, 19):   # inside: wall down, both ends slope (lie at either end), rounded into the floor
    f = k / 18; z = zt - (zt - zf) * f
    rb = 0.10; sh = rb - math.sqrt(max(0, rb * rb - max(0, (zf + rb) - z) ** 2)) if z < zf + rb else 0.0
    R_.append((ring(ai0 - 0.03 * f - sh, bi0 - 0.20 * f ** 1.3 - sh, z), 0))
  bm = bmesh.new(); vr = [[bm.verts.new(p_) for p_ in r] for r, _ in R_]
  for j in range(len(vr) - 1):
    for k in range(NS_):
      fc = bm.faces.new((vr[j][k], vr[j][(k + 1) % NS_], vr[j + 1][(k + 1) % NS_], vr[j + 1][k])); fc.material_index = R_[j + 1][1] if R_[j][1] == R_[j + 1][1] else 0
  cb = bm.verts.new((0, 0, R_[0][0][0][2])); ct = bm.verts.new((0, 0, zf))
  for k in range(NS_):
    fc = bm.faces.new((cb, vr[0][(k + 1) % NS_], vr[0][k])); fc.material_index = 1
    fc = bm.faces.new((ct, vr[-1][k], vr[-1][(k + 1) % NS_])); fc.material_index = 0
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
  parts.append(mesh_obj(ID + '_shell', bm, ena, mats=[ena, paint]))
  for sx in (-1, 1):   # bun feet under the corners, painted like the outside
    for sy in (-1, 1):
      ft = bm_lathe([(0, 0), (0.035, 0), (0.05, 0.03), (0.042, 0.07), (0.03, Z0 - 0.045), (0.034, Z0 - 0.04), (0, Z0 - 0.04)], 24)
      parts.append(mesh_obj(ID + '_foot%d%d' % (sx, sy), ft, paint)); parts[-1].location = (sx * (ao(Z0) - 0.09), sy * (bo(Z0) - 0.17), 0)
  parts.append(mesh_obj(ID + '_plug', bm_lathe([(0, zf + 0.0005), (0.024, zf + 0.0005), (0.024, zf + 0.004), (0, zf + 0.005)], 24), chrome)); parts[-1].location = (0, 0.28, 0)
  # floor-standing filler at the head end: riser from a floor plate, gooseneck over the rim
  fy = bt + 0.13
  parts.append(mesh_obj(ID + '_filler_base', bm_lathe([(0, 0), (0.05, 0), (0.05, 0.012), (0.02, 0.02), (0, 0.02)], 24), chrome)); parts[-1].location = (0, fy, 0)
  parts.append(mesh_obj(ID + '_filler', bm_tube([Vector((0, fy, 0.015)), Vector((0, fy, H_ + 0.16)), Vector((0, fy - 0.06, H_ + 0.23)), Vector((0, fy - 0.15, H_ + 0.22)), Vector((0, fy - 0.19, H_ + 0.15))], 0.0135, 16), chrome))
  finish_static(parts)
  kn = empty(ID + '_mixer', (0.03, fy, H_ + 0.06), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 90], 'target': ID + '_water'})
  km = bm_lathe([(0, 0), (0.022, 0), (0.022, 0.035), (0, 0.04)], 24)
  for v in km.verts: v.co = Vector((v.co.z, v.co.y, v.co.x))
  mesh_obj(ID + '_mixer_knob', km, chrome, parent=kn)
  ws = empty(ID + '_water', (0, fy - 0.19, H_ + 0.135), ROOT, {'use': 'water', 'flow_l_min': 14, 'on_by': 'use_mixer', 'visible_when_on': True, 'fills_l': 180})
  mesh_obj(ID + '_water_stream', bm_taper_leg((0, 0, 0), (0, 0, -(H_ + 0.135 - zf - 0.05)), 0.011, 0.009, round_=True, seg=12), water, parent=ws)
  use_point('wash', (0, 0, 0.3), 'wash', basin_l=180); use_point('mixer', (0.05, fy, H_ + 0.06), 'switch', target=ID + '_mixer', press='turn')
  use_point('bathe', (0, -0.1, zf + 0.05), 'bathe', recline=[0, -1])
  # caddy across the rim (oiled teak slats), towel and soap on it
  teak = scan_mat('caddy teak', 'oak_veneer_01', '1k', rough_min=0.5, spec=0.3, sat=0.8, target=(0.30, 0.19, 0.10))
  cw_ = 2 * (at + RR) + 0.10; cad = bmesh.new()
  for q in range(3): bm_merge(cad, bm_box(cw_, 0.05, 0.018, (0, -0.2 + (q - 1) * 0.062, H_ + 0.009), bevel=0.003))
  for sx in (-1, 1): bm_merge(cad, bm_box(0.018, 0.17, 0.03, (sx * (at + RR + 0.02), -0.2, H_ - 0.006), bevel=0.003))   # end lips keep it from sliding
  parts2 = [mesh_obj(ID + '_caddy', cad, teak, grain=0)]; finish_static(parts2)
  tw_ = scan_mat('towel terry', 'terry_cloth', '1k', rough_min=0.85, sat=0.8, target=(0.78, 0.74, 0.66))
  n = content('towel', 'folded bath towel', 'tool', ['hold', 'dry'], ROOT, (-0.15, -0.2, H_ + 0.018))
  mesh_obj(n.name + '_fold', bm_round_box(0.26, 0.17, 0.06, (0, 0, 0.03), r=0.018, n=6), tw_, parent=n)
  c_bottle_wash('soapbottle', 'bottle of bath soap', ROOT, (0.15, -0.2, H_ + 0.018), (0.55, 0.70, 0.62))
  META.update(era='VI', type='bath_tub', mass_kg=110, front=[-1, 0], holds_l=180)

elif RECIPE == 'shower':
  # corner shower 0.90 x 0.90: stone-resin tray with a drain, two clear glass screens with a pivot door, riser rail
  # with a hand shower and a fixed overhead head, thermostatic mixer. Water node from the head.
  S = 0.9; Hs = 2.0; parts = []
  tray = flat_mat('tray white cast resin', (0.80, 0.80, 0.78), rough=0.4, spec=0.45); chrome = flat_mat('shower chrome metal', (0.86, 0.86, 0.87), rough=0.06, metal=1.0)
  glass = flat_mat('screen glass', (0.9, 0.95, 0.94), rough=0.03, transmission=1.0); water = flat_mat('water stream glass', (0.9, 0.95, 1.0), rough=0.02, transmission=1.0)
  parts.append(mesh_obj(ID + '_tray', bm_box(S, S, 0.04, (0, 0, 0.02), bevel=0.008, seg=2), tray))
  parts.append(mesh_obj(ID + '_drain', bm_lathe([(0, 0.0405), (0.05, 0.0405), (0.05, 0.042), (0, 0.042)], 24), chrome))
  parts.append(mesh_obj(ID + '_screen_side', bm_box(0.008, S - 0.02, Hs - 0.06, (-S / 2 + 0.01, 0, 0.04 + (Hs - 0.06) / 2), bevel=0.002), glass))
  parts.append(mesh_obj(ID + '_screen_front', bm_box(0.3, 0.008, Hs - 0.06, (S / 2 - 0.16, -S / 2 + 0.01, 0.04 + (Hs - 0.06) / 2), bevel=0.002), glass))
  for (a, b) in (((-S / 2 + 0.01, -S / 2 + 0.01, 0.04), (-S / 2 + 0.01, -S / 2 + 0.01, Hs - 0.02)), ((S / 2 - 0.01, -S / 2 + 0.01, 0.04), (S / 2 - 0.01, -S / 2 + 0.01, Hs - 0.02)), ((-S / 2 + 0.01, -S / 2 + 0.01, Hs - 0.02), (S / 2 - 0.01, -S / 2 + 0.01, Hs - 0.02))):
    parts.append(mesh_obj(ID + '_profile%d' % len(parts), bm_taper_leg(a, b, 0.018, 0.018, bevel=0.002), chrome))
  parts.append(mesh_obj(ID + '_riser', bm_taper_leg((0.15, S / 2 - 0.03, 0.9), (0.15, S / 2 - 0.03, 2.0), 0.022, 0.022, round_=True, seg=16), chrome))
  parts.append(mesh_obj(ID + '_arm', bm_tube([Vector((0.15, S / 2 - 0.03, 2.0)), Vector((0.15, S / 2 - 0.2, 2.02)), Vector((0.15, S / 2 - 0.3, 2.0))], 0.011, 16), chrome))
  hd = bm_lathe([(0, 0), (0.12, 0), (0.12, 0.012), (0.03, 0.03), (0, 0.032)], 48); bmesh.ops.translate(hd, verts=hd.verts, vec=(0.15, S / 2 - 0.3, 1.968)); parts.append(mesh_obj(ID + '_head', hd, chrome))
  finish_static(parts)
  door = empty(ID + '_door', (S / 2 - 0.31 - 0.004, -S / 2 + 0.01, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 90})
  mesh_obj(ID + '_door_glass', bm_box(0.56, 0.008, Hs - 0.08, (-0.285, 0, 0.05 + (Hs - 0.08) / 2), bevel=0.002), glass, parent=door)
  mesh_obj(ID + '_door_knob', bm_taper_leg((-0.52, -0.01, 0.95), (-0.52, -0.01, 1.25), 0.02, 0.02, round_=True, seg=12), chrome, parent=door)
  mx = empty(ID + '_mixer', (-0.1, S / 2 - 0.03, 1.1), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 90], 'target': ID + '_water', 'thermostat_c': [20, 40]})
  mm = bm_lathe([(0, 0), (0.03, 0), (0.03, 0.05), (0, 0.055)], 24)
  for v in mm.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
  mesh_obj(ID + '_mixer_knob', mm, chrome, parent=mx)
  ws = empty(ID + '_water', (0.15, S / 2 - 0.3, 1.965), ROOT, {'use': 'water', 'flow_l_min': 9, 'on_by': 'use_mixer', 'visible_when_on': True})
  mesh_obj(ID + '_water_stream', bm_taper_leg((0, 0, 0), (0, 0, -1.9), 0.1, 0.16, round_=True, seg=16), water, parent=ws)
  use_point('wash', (0.1, 0.05, 1.0), 'wash', stand=True); use_point('mixer', (-0.1, S / 2 - 0.09, 1.1), 'switch', target=ID + '_mixer', press='turn')
  use_point('open_door', (0, -S / 2 - 0.5, 1.2), 'open', target='door', reach=0.6, open_back=True)
  c_bottle_wash('shampoo', 'bottle of shampoo', ROOT, (-S / 2 + 0.06, S / 2 - 0.08, 0.04), (0.25, 0.42, 0.62))
  c_bottle_wash('showergel', 'bottle of shower gel', ROOT, (-S / 2 + 0.13, S / 2 - 0.08, 0.04), (0.85, 0.55, 0.25))
  META.update(era='VI', type='shower', mass_kg=55, front=[0, -1])

elif RECIPE in ('counter', 'side_table', 'desk', 'shelves'):
  oak = scan_mat('oak oiled', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35); steel = flat_mat('frame black powder coat steel', (0.04, 0.04, 0.045), rough=0.45, metal=0.0)
  paint = flat_mat('door paint', (0.20, 0.26, 0.23), rough=0.45, spec=0.4, bump=0.25); carc = flat_mat('carcass board', (0.78, 0.77, 0.74), rough=0.5, bump=0.25); parts = []   # sprayed/laminated boards are smooth: full bump read as hammered metal
  if RECIPE == 'counter':
    Wd, Dp, Hc, T = 1.2, 0.6, 0.87, 0.038   # 15 Dec: same worktop height and front line as sink_unit (fitted run; buildings e5 kitchen)
    for (sx_, sy_, sz_, c_) in ((0.018, Dp - 0.02, Hc - T, (-Wd / 2 + 0.009, 0.01, (Hc - T) / 2)), (0.018, Dp - 0.02, Hc - T, (Wd / 2 - 0.009, 0.01, (Hc - T) / 2)),
                                (Wd, 0.01, Hc - T - 0.1, (0, Dp / 2 - 0.005, 0.1 + (Hc - T - 0.1) / 2)), (Wd - 0.036, Dp - 0.02, 0.018, (0, 0.01, 0.109)), (Wd - 0.036, Dp - 0.04, 0.018, (0, 0.02, 0.48))):
      parts.append(mesh_obj(ID + '_carc%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.001), carc))
    parts.append(mesh_obj(ID + '_plinth', bm_box(Wd - 0.04, 0.018, 0.1, (0, -Dp / 2 + 0.06, 0.05), bevel=0.002), flat_mat('plinth', (0.05, 0.05, 0.05), rough=0.6)))
    parts.append(mesh_obj(ID + '_top', bm_box(Wd, Dp + 0.02, T, (0, -0.01, Hc - T / 2), bevel=0.002), oak, grain=0))
    finish_static(parts)
    # 14 Dec: shaker doors (frame + recessed centre) under a full-width cutlery drawer, bar pulls: the base unit every
    # kitchen photo shows (slab doors + knobs read as a plain box, realness -7.6)
    ztop = Hc - T - 0.165; dh = ztop - 0.1; pull = mat_once('cpull', lambda: flat_mat('pull brushed steel metal', (0.62, 0.62, 0.6), rough=0.35, metal=1.0))
    def shaker(nm, par, w, hgt, cx, cz):
      fr = 0.06; b_ = bmesh.new()
      for (sx_, sz_, x_, z_) in ((fr, hgt, cx - w / 2 + fr / 2, cz), (fr, hgt, cx + w / 2 - fr / 2, cz), (w - 2 * fr, fr, cx, cz - hgt / 2 + fr / 2), (w - 2 * fr, fr, cx, cz + hgt / 2 - fr / 2)):
        bm_merge(b_, bm_box(sx_, 0.02, sz_, (x_, -0.01, z_), bevel=0.002))
      bm_merge(b_, bm_box(w - 2 * fr + 0.004, 0.012, hgt - 2 * fr + 0.004, (cx, -0.006, cz), bevel=0.001))
      return mesh_obj(nm, b_, paint, parent=par)
    def bar(nm, par, x, z, horiz):
      b_ = bmesh.new(); L_ = 0.16 if horiz else 0.13
      for o in (-1, 1): bm_merge(b_, bm_box(0.01, 0.025, 0.01, (x + (o * (L_ / 2 - 0.01) if horiz else 0), -0.0325, z + (0 if horiz else o * (L_ / 2 - 0.01)))))
      bm_merge(b_, bm_taper_leg((x - (L_ / 2 if horiz else 0), -0.045, z - (0 if horiz else L_ / 2)), (x + (L_ / 2 if horiz else 0), -0.045, z + (0 if horiz else L_ / 2)), 0.012, 0.012, round_=True, seg=10))
      return mesh_obj(nm, b_, pull, parent=par)
    for side in (-1, 1):
      dw = Wd / 2 - 0.004; h = empty(ID + '_door_%s' % ('l' if side < 0 else 'r'), (side * (Wd / 2 - 0.002), -Dp / 2 + 0.01, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 105 * side})
      shaker(h.name + '_slab', h, dw, dh, -side * dw / 2, 0.1 + dh / 2)
      bar(h.name + '_pull', h, -side * (dw - 0.045), ztop - 0.1, False)
    dr = empty(ID + '_drawer', (0, -Dp / 2 + 0.01, Hc - T - 0.085), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.4})
    shaker(ID + '_drawer_front', dr, Wd - 0.008, 0.15, 0, 0)
    bar(ID + '_drawer_pull', dr, 0, 0.0, True)
    ib_, id_ = Wd - 0.036 - 0.03, Dp - 0.08; db = bmesh.new()
    for (sx_, sy_, sz_, c_) in ((0.012, id_, 0.1, (-ib_ / 2 + 0.006, id_ / 2 + 0.001, -0.01)), (0.012, id_, 0.1, (ib_ / 2 - 0.006, id_ / 2 + 0.001, -0.01)),
                                (ib_, 0.012, 0.1, (0, id_ - 0.005, -0.01)), (ib_, id_, 0.008, (0, id_ / 2 + 0.001, -0.056))):
      bm_merge(db, bm_box(sx_, sy_, sz_, c_, bevel=0.0008))
    mesh_obj(ID + '_drawer_box', db, carc, parent=dr)
    n = content('cutlery', 'cutlery tray of forks, knives and spoons', 'tool', ['hold', 'eat', 'lay'], dr, (0, 0.18, -0.052))
    mesh_obj(n.name + '_tray', bm_box(0.3, 0.32, 0.045, (0, 0, 0.0225), bevel=0.003), mat_once('ctray', lambda: flat_mat('tray white plastic', (0.7, 0.7, 0.68), rough=0.4)), parent=n)
    for k in range(6): mesh_obj(n.name + '_piece%d' % k, bm_box(0.022 if k % 3 == 2 else 0.016, 0.2, 0.003, (-0.1 + 0.04 * k, 0, 0.0065), bevel=0.001), mat_once('cutl', lambda: flat_mat('cutlery steel metal', (0.8, 0.8, 0.8), rough=0.25, metal=1.0)), parent=n)
    use_point('place', (0, 0, Hc), 'place', surface=[Wd - 0.04, Dp - 0.04], height=Hc); use_point('prepare', (0, -Dp / 2 - 0.3, 0), 'prepare', facing=[0, 1])
    use_point('open_doors', (0, -Dp / 2 - 0.5, 0.5), 'open', target='door_l', reach=0.6); use_point('open_drawer', (0, -Dp / 2 - 0.75, 1.5), 'open', target='drawer', reach=0.6, look_at=[0, -Dp / 2 + 0.01 - 0.4 + 0.2, Hc - T - 0.14]); use_point('store', (0, 0, 0.3), 'store', volume_l=round((Wd - 0.04) * (Dp - 0.04) * 0.7 * 1000))
    n = content('board', 'chopping board and knife', 'tool', ['hold', 'cut', 'prepare'], ROOT, (-0.25, 0.0, Hc), (0, 0, 0.15))
    mesh_obj(n.name + '_board', bm_box(0.4, 0.27, 0.02, (0, 0, 0.01), bevel=0.004), mat_once('board', lambda: scan_mat('board beech', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8)), parent=n)
    mesh_obj(n.name + '_blade', bm_box(0.2, 0.035, 0.002, (0.02, -0.06, 0.021)), flat_mat('knife steel metal', (0.8, 0.8, 0.8), rough=0.25, metal=1.0), parent=n)
    mesh_obj(n.name + '_handle', bm_box(0.11, 0.022, 0.018, (-0.135, -0.06, 0.029), bevel=0.006), flat_mat('knife handle', (0.05, 0.05, 0.05), rough=0.5), parent=n)
    n = content('fruitbowl', 'bowl of fruit', 'tool', ['hold', 'place'], ROOT, (0.3, 0.05, Hc))
    mesh_obj(n.name + '_bowl', bm_lathe([(0, 0), (0.06, 0), (0.12, 0.06), (0.125, 0.07), (0.118, 0.07), (0.055, 0.008), (0, 0.008)], 48), mat_once('ceramic', m_ceramic), parent=n)
    for k, (kd, a_) in enumerate((('apple', 0.0), ('orange', 2.1), ('apple', 4.2))): c_fruit('%s%d' % (kd, k), kd, ROOT, (0.3 + 0.045 * math.cos(a_), 0.05 + 0.045 * math.sin(a_), Hc + (0.004 if kd == 'apple' else 0.012)))
    META.update(era='VI', type='counter', mass_kg=45, front=[0, -1])
  elif RECIPE == 'side_table':
    Wd, Dp, Ht = 0.5, 0.42, 0.55
    parts.append(mesh_obj(ID + '_top', bm_box(Wd, Dp, 0.025, (0, 0, Ht - 0.0125), bevel=0.003), oak, grain=0))
    parts.append(mesh_obj(ID + '_shelf', bm_box(Wd - 0.06, Dp - 0.06, 0.018, (0, 0, 0.16), bevel=0.002), oak, grain=0))
    for sx in (-1, 1):
      for sy in (-1, 1): parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_taper_leg((sx * (Wd / 2 - 0.03), sy * (Dp / 2 - 0.03), Ht - 0.025), (sx * (Wd / 2 - 0.035), sy * (Dp / 2 - 0.035), 0), 0.032, 0.024, bevel=0.002), oak, grain=2))
    cw, cd_ = Wd - 0.092, Dp - 0.06   # carcass between the legs: two sides, bottom, back; the drawer runs inside it
    for (sx_, sy_, sz_, c_) in ((0.012, cd_, 0.1, (-cw / 2 + 0.006, 0.0, Ht - 0.075)), (0.012, cd_, 0.1, (cw / 2 - 0.006, 0.0, Ht - 0.075)),
                                (cw, cd_, 0.01, (0, 0.0, Ht - 0.12)), (cw, 0.01, 0.1, (0, cd_ / 2 - 0.005, Ht - 0.075))):
      parts.append(mesh_obj(ID + '_carc%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.001), oak, grain=0))
    finish_static(parts)
    dr = empty(ID + '_drawer', (0, -Dp / 2 + 0.03, Ht - 0.075), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.25})
    mesh_obj(ID + '_drawer_front', bm_box(cw - 0.004, 0.018, 0.085, (0, -0.009, 0), bevel=0.002), oak, parent=dr, grain=0)
    ib_, id_ = cw - 0.03, cd_ - 0.03; db = bmesh.new()
    for (sx_, sy_, sz_, c_) in ((0.01, id_, 0.07, (-ib_ / 2 + 0.005, id_ / 2 + 0.001, -0.003)), (0.01, id_, 0.07, (ib_ / 2 - 0.005, id_ / 2 + 0.001, -0.003)),
                                (ib_, 0.01, 0.07, (0, id_ - 0.004, -0.003)), (ib_, id_, 0.006, (0, id_ / 2 + 0.001, -0.035))):
      bm_merge(db, bm_box(sx_, sy_, sz_, c_, bevel=0.0008))
    mesh_obj(ID + '_drawer_box', db, carc, parent=dr)
    kb = mesh_obj(ID + '_drawer_knob', bm_lathe([(0, 0), (0.008, 0), (0.01, 0.018), (0, 0.02)], 16), flat_mat('knob brass metal', (0.75, 0.6, 0.35), rough=0.3, metal=1.0), parent=dr)
    kb.rotation_euler = (math.radians(90), 0, 0); kb.location = (0, -0.018, 0)
    n = content('glasses', 'reading glasses in a case', 'tool', ['open', 'wear', 'read'], dr, (0.06, 0.12, -0.032))
    mesh_obj(n.name + '_case', bm_box(0.16, 0.06, 0.035, (0, 0, 0.0175), bevel=0.012, seg=3), mat_once('gcase', lambda: flat_mat('glasses case', (0.18, 0.1, 0.06), rough=0.5)), parent=n)
    use_point('place', (0, 0, Ht), 'place', surface=[Wd - 0.04, Dp - 0.04], height=Ht); use_point('open_drawer', (0, -Dp / 2 - 0.45, 0.95), 'open', target='drawer', reach=0.5, look_at=[0, -Dp / 2 + 0.03 - 0.25 + 0.165, Ht - 0.11])
    c_books('books', ROOT, (0, 0.0, 0.169), Wd - 0.1, (math.pi / 2, 0, 0) if False else (0, 0, 0))
    META.update(era='VI', type='side_table', mass_kg=9, front=[0, -1])
  elif RECIPE == 'desk':
    Wd, Dp, Ht = 1.4, 0.7, 0.75
    parts.append(mesh_obj(ID + '_top', bm_box(Wd, Dp, 0.03, (0, 0, Ht - 0.015), bevel=0.003), oak, grain=0))
    for sx in (-1, 1):
      fr = bmesh.new()
      for (a, b) in (((0, -Dp / 2 + 0.05, 0), (0, -Dp / 2 + 0.05, Ht - 0.03)), ((0, Dp / 2 - 0.05, 0), (0, Dp / 2 - 0.05, Ht - 0.03)), ((0, -Dp / 2 + 0.05, Ht - 0.05), (0, Dp / 2 - 0.05, Ht - 0.05)), ((0, -Dp / 2 + 0.05, 0.012), (0, Dp / 2 - 0.05, 0.012))):
        bm_merge(fr, bm_taper_leg(a, b, 0.03, 0.03, bevel=0.002))
      bmesh.ops.translate(fr, verts=fr.verts, vec=(sx * (Wd / 2 - 0.06), 0, 0)); parts.append(mesh_obj(ID + '_frame%d' % sx, fr, steel))
    parts.append(mesh_obj(ID + '_modesty', bm_box(Wd - 0.15, 0.012, 0.3, (0, Dp / 2 - 0.06, Ht - 0.2), bevel=0.001), steel))
    finish_static(parts)
    use_point('place', (0, 0, Ht), 'place', surface=[Wd - 0.04, Dp - 0.04], height=Ht); use_point('work', (0, -Dp / 2 - 0.25, 0), 'work', facing=[0, 1], chair_slot=True)
    n = content('notebook', 'notebook and pen', 'tool', ['open', 'write', 'read'], ROOT, (-0.25, -0.1, Ht), (0, 0, 0.1))
    mesh_obj(n.name + '_cover', bm_box(0.21, 0.297, 0.012, (0, 0, 0.006), bevel=0.002), mat_once('nbk', lambda: flat_mat('notebook cover', (0.12, 0.14, 0.2), rough=0.55)), parent=n)
    mesh_obj(n.name + '_pen', bm_taper_leg((0.13, -0.1, 0.005), (0.13, 0.04, 0.005), 0.009, 0.007, round_=True, seg=10), mat_once('pen', lambda: flat_mat('pen plastic', (0.05, 0.05, 0.06), rough=0.3)), parent=n)
    c_cup('mug', ROOT, (0.3, 0.05, Ht), (0, 0, 2.4), liquid='white coffee', level=0.62)
    c_books('books', ROOT, (0.45, 0.2, Ht), 0.2)
    META.update(era='VI', type='desk', mass_kg=30, front=[0, -1])
  else:
    Wd, Dp, Ht, T = 1.0, 0.33, 1.9, 0.019
    oak = scan_mat('bookcase oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35, sat=0.75, target=(0.30, 0.21, 0.13))   # 14 Dec: mid oak (bright orange read as flat-pack)
    for (sx_, sy_, sz_, c_) in ((T, Dp, Ht, (-Wd / 2 + T / 2, 0, Ht / 2)), (T, Dp, Ht, (Wd / 2 - T / 2, 0, Ht / 2)), (Wd, Dp, T, (0, 0, Ht - T / 2)), (Wd - 2 * T, 0.006, Ht - 0.02, (0, Dp / 2 - 0.003, Ht / 2))):
      parts.append(mesh_obj(ID + '_panel%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.0015), oak, grain=2 if sz_ > 1 else 0))
    zs = [0.06, 0.42, 0.78, 1.14, 1.5]
    for z in zs: parts.append(mesh_obj(ID + '_shelf%d' % len(parts), bm_box(Wd - 2 * T, Dp - 0.01, T, (0, -0.005, z), bevel=0.0015), oak, grain=0))
    finish_static(parts)
    use_point('place', (0, 0, zs[2] + T / 2), 'place', surface=[Wd - 0.04, Dp - 0.04], height=zs[2]); use_point('store', (0, -Dp / 2 - 0.4, 1.0), 'store', shelves=len(zs))
    for k, z in enumerate(zs[:4]): c_books('books%d' % k, ROOT, (rnd.uniform(-0.03, 0.0), 0.0, z + T / 2), Wd - 2 * T - 0.04 - rnd.uniform(0.0, 0.12))   # 14 Dec: full rows, as real bookcase photos
    # pantry jars of dry food, filled the way a used kitchen is: one nearly full, one half, one low (job 25)
    for k, (kd, fl, hj) in enumerate((('rice', 0.82, 0.18), ('lentils', 0.52, 0.16), ('almonds', 0.3, 0.14))): c_store_jar('jar_' + kd, kd, ROOT, (0.19 + k * 0.112, -0.02 + 0.01 * (k % 2), zs[4] + T / 2), (0, 0, rnd.uniform(0, 6.28)), fill=fl, h=hj)
    c_bean_jar('beans', ROOT, (0.05, -0.02, zs[4] + T / 2))
    META.update(era='VI', type='shelves', mass_kg=40, front=[0, -1])

elif RECIPE == 'office_chair':
  # swivel office chair: five-star base on castors, gas lift column, moulded seat and mesh back, armrests.
  parts = []; blk = flat_mat('base black plastic', (0.04, 0.04, 0.045), rough=0.45); chrome = flat_mat('column chrome metal', (0.7, 0.7, 0.72), rough=0.15, metal=1.0)
  mesh_ = scan_mat('back mesh fabric', 'jersey_melange', '1k', rough_min=0.75, sat=0.3, target=(0.18, 0.18, 0.2)); seatf = scan_mat('seat fabric', 'poly_wool_herringbone', '1k', rough_min=0.8, sat=0.4, target=(0.2, 0.2, 0.22))
  base = bmesh.new()
  for k in range(5):
    a = 2 * math.pi * k / 5; bm_merge(base, bm_taper_leg((0, 0, 0.1), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.075), 0.05, 0.03, bevel=0.006))
    cs = bm_lathe([(0, 0), (0.025, 0.0), (0.03, 0.025), (0.025, 0.05), (0, 0.05)], 16)
    for v in cs.verts: v.co = Vector((v.co.x, v.co.z - 0.025, v.co.y)) + Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 0.03))   # castor rolls ON the floor (was half sunk, world_rules 11 Dec)
    bm_merge(base, cs)
  parts.append(mesh_obj(ID + '_base', base, blk)); finish_static(parts)
  sw = empty(ID + '_swivel', (0, 0, 0.1), ROOT, {'use': 'adjust', 'joint': 'rotate', 'axis': [0, 0, 1], 'range_deg': [-180, 180], 'lift_m': [0.0, 0.1]})
  mesh_obj(ID + '_column', bm_taper_leg((0, 0, 0), (0, 0, 0.3), 0.028, 0.028, round_=True, seg=20), chrome, parent=sw)
  s = bm_box(0.5, 0.48, 0.08, (0, -0.02, 0.36), bevel=0.035, seg=4)
  for v in s.verts:
    if v.co.z > 0.38: v.co.z -= 0.012 * (1 - (2 * v.co.x / 0.5) ** 2) * (1 - (2 * (v.co.y + 0.02) / 0.48) ** 2)
  mesh_obj(ID + '_seat', s, seatf, parent=sw)
  b = bm_box(0.46, 0.04, 0.55, (0, 0.24, 0.73), bevel=0.02, seg=3)
  for v in b.verts: v.co.y += 0.08 * ((v.co.z - 0.45) / 0.55) ** 2 - 0.03 * math.sin(math.pi * (v.co.z - 0.45) / 0.55); v.co.y += 0.03 * (2 * v.co.x / 0.46) ** 2
  mesh_obj(ID + '_back', b, mesh_, parent=sw)
  for sx in (-1, 1):
    mesh_obj(ID + '_arm%d' % sx, bm_taper_leg((sx * 0.26, 0.05, 0.36), (sx * 0.26, 0.02, 0.58), 0.03, 0.03, bevel=0.005), blk, parent=sw)
    mesh_obj(ID + '_armpad%d' % sx, bm_box(0.06, 0.24, 0.025, (sx * 0.26, -0.02, 0.59), bevel=0.01, seg=3), blk, parent=sw)
  use_point('sit', (0, -0.12, 0.48), 'sit', seat_h=0.48, facing=[0, -1], back=True)
  META.update(era='VI', type='office_chair', mass_kg=14)

elif RECIPE in ('trestle_table', 'bench'):
  # era II-III hall furniture of hewn/split planks. trestle_table 1.8 x 0.8 x 0.75: three loose planks on two A-trestles,
  # a through-stretcher with wedges (knocks down flat); laid for a meal. bench 1.6 x 0.35 x 0.45: split-plank seat on
  # four splayed round staked legs whose tenons show through the top.
  wood = scan_mat('hall planks', os.environ.get('WOOD', 'rough_wood'), '2k', rough_min=0.55, sat=0.7, target=(0.44, 0.34, 0.24)); parts = []
  def hewn(b, amt=0.0025):
    for v in b.verts: v.co += amt * Vector((noise.noise(v.co * 7), noise.noise(v.co * 7 + Vector((5, 0, 0))), 0))   # hand-worked, not machine-true; tops stay level
    return b
  if RECIPE == 'trestle_table':
    Lt, Wt, Ht, Tt = 1.8, 0.8, 0.75, 0.045; pw = (Wt - 0.006) / 3
    for k in range(3): parts.append(mesh_obj(ID + '_plank%d' % k, hewn(bm_box(Lt - 0.01 * k, pw, Tt, (0.005 * k, -Wt / 2 + pw / 2 + k * (pw + 0.003), Ht - Tt / 2), bevel=0.005, seg=2)), wood, grain=0))
    for sx in (-1, 1):
      x = sx * 0.62; zb = Ht - Tt
      parts.append(mesh_obj(ID + '_bearer%d' % sx, hewn(bm_box(0.07, Wt - 0.08, 0.06, (x, 0, zb - 0.03), bevel=0.006, seg=2)), wood, grain=1))
      for sy in (-1, 1): parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_taper_leg((x, sy * 0.14, zb - 0.06), (x, sy * 0.33, 0), 0.06, 0.055, bevel=0.006), wood, grain=2))
      parts.append(mesh_obj(ID + '_brace%d' % sx, hewn(bm_box(0.05, 0.52, 0.07, (x, 0, 0.3), bevel=0.005, seg=2)), wood, grain=1))
      parts.append(mesh_obj(ID + '_wedge%d' % sx, bm_box(0.018, 0.05, 0.11, (sx * 0.69, 0, 0.3), bevel=0.003), wood, grain=2))
    parts.append(mesh_obj(ID + '_stretcher', hewn(bm_box(1.46, 0.05, 0.08, (0, 0, 0.3), bevel=0.006, seg=2)), wood, grain=0))
    finish_static(parts)
    use_point('place', (0, 0, Ht), 'place', surface=[Lt - 0.04, Wt - 0.04], height=Ht)
    for sy in (-1, 1): use_point('eat_%s' % ('front' if sy < 0 else 'back'), (0, sy * (Wt / 2 + 0.3), 0), 'eat', facing=[0, -sy], seats=3, chair_slot=True)
    turned = mat_once('board', lambda: scan_mat('board beech', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8))
    n = content('loaf', 'round loaf of bread', 'food', ['cut', 'tear', 'eat'], ROOT, (-0.3, -0.12, Ht), (0, 0, 0.4))
    mesh_obj(n.name + '_crust', bm_lathe([(0, 0), (0.07, 0), (0.085, 0.015), (0.08, 0.045), (0.055, 0.07), (0.02, 0.08), (0, 0.081)], 40, lambda t, z, r: r * (1 + 0.35 * abs(math.cos(t)) ** 1.5) * (1 + 0.03 * math.sin(5 * t + 9 * z))),
             mat_once('crust', lambda: flat_mat('bread crust', (0.30, 0.15, 0.05), rough=0.75)), parent=n)
    n = content('jug', 'clay jug of water', 'drink', ['hold', 'open', 'pour', 'drink'], ROOT, (0.15, 0.1, Ht), (0, 0, 2.2), volume_l=1.2, holds='water')
    clay = mat_once('jugclay', lambda: flat_mat('fired clay jug', (0.32, 0.17, 0.10), rough=0.8))
    mesh_obj(n.name + '_body', bm_lathe([(0, 0), (0.055, 0), (0.072, 0.04), (0.076, 0.1), (0.058, 0.17), (0.042, 0.2), (0.048, 0.225), (0.042, 0.225), (0.037, 0.2), (0.052, 0.17), (0.07, 0.1), (0.066, 0.04), (0.05, 0.008), (0, 0.008)], 40), clay, parent=n)
    mesh_obj(n.name + '_handle', bm_tube([Vector((0.05, 0, 0.19)), Vector((0.1, 0, 0.18)), Vector((0.1, 0, 0.1)), Vector((0.072, 0, 0.07))], 0.009, 12), clay, parent=n)
    mesh_obj(n.name + '_water', bm_lathe([(0, 0.128), (0.064, 0.128), (0.064, 0.13), (0, 0.13)], 40), mat_once('water', lambda: flat_mat('water still glass', (0.9, 0.95, 1.0), rough=0.02, transmission=1.0)), parent=n)
    sp = empty(n.name + '_stopper', (0, 0, 0.2), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.06})   # whittled wooden bung keeps dust and flies out
    mesh_obj(sp.name + '_bung', bm_lathe([(0, -0.012), (0.034, -0.012), (0.04, 0.025), (0.046, 0.03), (0.046, 0.04), (0.03, 0.046), (0, 0.047)], 24), turned, parent=sp)
    for k, (x, y) in enumerate(((0.4, -0.2), (-0.55, 0.22), (0.5, 0.25))):
      n = content('cup%d' % k, 'turned wooden cup', 'tool', ['hold', 'fill', 'drink'], ROOT, (x, y, Ht), (0, 0, k * 1.3))
      mesh_obj(n.name + '_cup', bm_lathe([(0, 0), (0.033, 0), (0.035, 0.006), (0.04, 0.095), (0.035, 0.095), (0.03, 0.012), (0, 0.012)], 32), turned, parent=n)
    n = content('trencher', 'wooden trencher board', 'tool', ['hold', 'place', 'eat'], ROOT, (-0.35, 0.2, Ht), (0, 0, -0.2))
    mesh_obj(n.name + '_board', hewn(bm_box(0.3, 0.22, 0.02, (0, 0, 0.01), bevel=0.005, seg=2), 0.002), turned, parent=n)
    META.update(era='II', type='trestle_table', mass_kg=55, front=[0, -1], knock_down=True)
  else:
    Lb, Wb, Hb, Tb = 1.6, 0.3, 0.45, 0.055
    parts.append(mesh_obj(ID + '_seat', hewn(bm_box(Lb, Wb, Tb, (0, 0, Hb - Tb / 2), bevel=0.008, seg=2)), wood, grain=0))
    for sx in (-1, 1):
      for sy in (-1, 1):
        parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_taper_leg((sx * 0.62, sy * 0.07, Hb - 0.003), (sx * 0.7, sy * 0.155, 0), 0.045, 0.04, round_=True, seg=12), wood, grain=2))
    finish_static(parts)
    for k, x in enumerate((-0.5, 0.0, 0.5)): use_point('sit%d' % k, (x, -0.05, Hb), 'sit', seat_h=Hb, facing=[0, -1])
    use_point('lie', (0, 0, Hb + 0.03), 'rest', note='a narrow bench takes a nap, not a night')
    META.update(era='II', type='bench', mass_kg=14, front=[0, -1], seats=3)

elif RECIPE == 'cupboard' and os.environ.get('CUPBOARD_DRESSER', '1') != '0':
  # 15 Dec rebuild (Wavecairn: the painted cupboard scored -12.5..-13 and even a real scanned cabinet -10.9, because the
  # checked real photos are mostly DRESSERS full of crockery). Era V waxed oak kitchen dresser 1.32 x 0.48 x 2.08, an
  # original design: base on a moulded plinth with frame-and-panel sides, a bank of three graduated drawers (half-blind
  # dovetails: pale pine tails, dark oak end-grain pins) between two fielded-panel doors on iron butt hinges, thumbnail-
  # edged top over a small cove; open rack above with cyma-shaped sides, a boarded back, two shelves with plate rails,
  # brass cup hooks, a scalloped frieze with pendant drops and a swept ogee cornice. Hand-worn wax: the fronts darken
  # round each knob (where hands go, baked by the weather pass), edges wear, a little grime in the corners. Stocked
  # with glazed ware (contents.py c_ware_*): plates on the rails, cups on hooks, jugs and bowls, two pieces chipped.
  # CUPBOARD_DRESSER=0 builds the old painted cupboard below.
  W, Dp, Hb, Ht, T = 1.32, 0.48, 0.90, 2.08, 0.022; yF, yB = -Dp / 2, Dp / 2; parts = []
  def wood(nm, target, rmin=0.5): return scan_mat(nm, 'oak_veneer_01', '2k', rough_min=rmin, spec=0.35, sat=0.85, target=target)
  oak = wood('dresser oak waxed', (0.30, 0.18, 0.09)); fronts = wood('dresser oak waxed fronts', (0.30, 0.18, 0.09))
  endg = wood('dresser oak end grain', (0.25, 0.16, 0.085), 0.55); knobw = wood('dresser knob oak handled', (0.25, 0.15, 0.075), 0.4)   # display means: weathering darkens ~25 %, keep above the audit's black-bake floor
  pine = flat_mat('dresser drawer pine wood', (0.36, 0.25, 0.135), rough=0.62, bump=0.35); inner = flat_mat('dresser inside pine wood', (0.30, 0.21, 0.115), rough=0.68, bump=0.3)
  iron = flat_mat('dresser hinge iron metal', (0.09, 0.085, 0.08), rough=0.55, metal=1.0); brass = flat_mat('dresser escutcheon brass metal', (0.60, 0.44, 0.20), rough=0.35, metal=1.0)
  hookm = flat_mat('cup hook brass metal', (0.62, 0.47, 0.24), rough=0.3, metal=1.0); keyh = flat_mat('keyhole dark iron metal', (0.02, 0.018, 0.016), rough=0.8, metal=1.0, micro=False)
  def hand_rub(m, tint=(0.58, 0.46, 0.36), amt=0.55):
    # where hands go: a soft patch round each knob, darker and warmer (hand grease in the wax). Object space: the part's
    # origin sits on the knob line, custom prop knob_dx = the knobs' |x| (0 = one knob). Baked into the colour by the
    # weather pass (glTF keeps no shader maths), so with WEATHER=0 it is left out and the plain wood exports.
    if os.environ.get('WEATHER', '1') == '0': return m
    nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); src = bs.inputs['Base Color'].links[0].from_socket
    N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    at = N('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'knob_dx'
    ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(sp.outputs['X'], ab.inputs[0])
    dx = N('ShaderNodeMath'); dx.operation = 'SUBTRACT'; L(ab.outputs[0], dx.inputs[0]); L(at.outputs['Fac'], dx.inputs[1])
    cb = N('ShaderNodeCombineXYZ'); L(dx.outputs[0], cb.inputs['X']); L(sp.outputs['Z'], cb.inputs['Z'])
    ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(cb.outputs[0], ln.inputs[0])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 45.0; nz.inputs['Detail'].default_value = 4.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    jit = N('ShaderNodeMath'); jit.operation = 'MULTIPLY_ADD'; L(nz.outputs['Fac'], jit.inputs[0]); jit.inputs[1].default_value = 0.03; L(ln.outputs['Value'], jit.inputs[2])
    mr = N('ShaderNodeMapRange'); mr.clamp = True; L(jit.outputs[0], mr.inputs['Value']); mr.inputs['From Min'].default_value = 0.025; mr.inputs['From Max'].default_value = 0.095
    mr.inputs['To Min'].default_value = amt; mr.inputs['To Max'].default_value = 0.0
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.clamp_result = True
    L(mr.outputs['Result'], mx.inputs['Factor']); L(src, [i for i in mx.inputs if i.name == 'A' and i.type == 'RGBA'][0])
    [i for i in mx.inputs if i.name == 'B' and i.type == 'RGBA'][0].default_value = (*tint, 1.0)
    L([o for o in mx.outputs if o.type == 'RGBA'][0], bs.inputs['Base Color']); return m
  hand_rub(fronts)
  def sharpen(bm, deg=50):   # flat-cut boards: split the hard edges so smooth shading stays on the curves only
    bm.normal_update(); es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(deg)]
    if es: bmesh.ops.split_edges(bm, edges=es)
    return bm
  def prism(poly, a0, a1, axis):   # a board cut to an outline: poly in (y,z) for axis 'x', (x,z) for 'y'; a0..a1 its thickness
    bm = bmesh.new(); P_ = (lambda p, a: (a, p[0], p[1])) if axis == 'x' else (lambda p, a: (p[0], a, p[1]))
    v0 = [bm.verts.new(P_(p, a0)) for p in poly]; v1 = [bm.verts.new(P_(p, a1)) for p in poly]; n_ = len(poly)
    bm.faces.new(v0); bm.faces.new(v1[::-1])
    for i in range(n_): bm.faces.new((v0[i], v0[(i + 1) % n_], v1[(i + 1) % n_], v1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return sharpen(bm)
  def sweep_u(prof, xL, xR, yf, yb, z0):   # a moulding run round the front and both ends (mitred corners); prof closed [(out, z)]
    bm = bmesh.new(); cols = []
    for d, z in prof: cols.append([bm.verts.new((xL - d, yb, z0 + z)), bm.verts.new((xL - d, yf - d, z0 + z)), bm.verts.new((xR + d, yf - d, z0 + z)), bm.verts.new((xR + d, yb, z0 + z))])
    for i in range(len(cols)):
      a, b = cols[i], cols[(i + 1) % len(cols)]
      for j in range(3): bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    bm.faces.new([c[0] for c in cols]); bm.faces.new([c[3] for c in cols][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return sharpen(bm, 40)
  def box(nm, sx, sy, sz, c, mat, grain=None, bev=0.002, seg=2, parent=None):
    o = mesh_obj(ID + '_' + nm, bm_box(sx, sy, sz, c, bevel=bev, seg=seg), mat, parent=parent, grain=grain)
    if parent is None: parts.append(o)
    return o
  # ---- base carcass
  zT = Hb - 0.03; zt, zb = zT - 0.045, 0.13   # under the top; face-frame opening top and bottom
  for sx in (-1, 1):   # frame-and-panel ends (behind the face frame's end stiles)
    xo = sx * (W / 2 - T / 2)
    box('side_stile_f%d' % sx, T, 0.06, zT, (xo, yF + T + 0.03, zT / 2), oak, 2)
    box('side_stile_b%d' % sx, T, 0.06, zT, (xo, yB - 0.03, zT / 2), oak, 2)
    for k, (z0_, z1_) in enumerate(((0.0, 0.14), (zT - 0.075, zT))): box('side_rail%d%d' % (sx, k), T, yB - 0.06 - (yF + T + 0.06), z1_ - z0_, (xo, (yF + T + 0.06 + yB - 0.06) / 2, (z0_ + z1_) / 2), oak, 1)
    box('side_panel%d' % sx, 0.01, yB - 0.06 - (yF + T + 0.06) + 0.01, zT - 0.075 - 0.14 + 0.01, (sx * (W / 2 - 0.011), (yF + T + 0.06 + yB - 0.06) / 2, (0.14 + zT - 0.075) / 2), oak, 2, 0.0015)
  xs, xm = W / 2 - 0.05, 0.19   # face frame: end stiles to +-xs, drawer bank +-xm, muntins xm..xm+0.04
  for sx in (-1, 1):
    box('ff_stile%d' % sx, 0.05, T, zT, (sx * (xs + 0.025), yF + T / 2, zT / 2), oak, 2)
    box('ff_muntin%d' % sx, 0.04, T, zt - zb, (sx * (xm + 0.02), yF + T / 2, (zt + zb) / 2), oak, 2)
  box('ff_rail_bot', 2 * xs, T, zb, (0, yF + T / 2, zb / 2), oak, 0); box('ff_rail_top', 2 * xs, T, zT - zt, (0, yF + T / 2, (zt + zT) / 2), oak, 0)
  hd_ = [0.265, 0.21, 0.17]; zz = [zb]
  for h_ in hd_: zz.append(zz[-1] + h_ + 0.025)
  zz[-1] = zt; z_dr = [zb, zb + hd_[0] + 0.025, zb + hd_[0] + hd_[1] + 0.05]   # drawer opening bottoms, bottom drawer first
  for k in (1, 2): box('ff_drail%d' % k, 2 * xm, T, 0.025, (0, yF + T / 2, z_dr[k] - 0.0125), oak, 0)
  xi = W / 2 - T; yi0, yi1 = yF + T, yB - 0.012
  box('back', 2 * xi + 0.004, 0.012, zT, (0, yB - 0.007, zT / 2), inner, 2, 0.001)
  box('bottom', 2 * xi + 0.004, yi1 - yi0, 0.02, (0, (yi0 + yi1) / 2, zb - 0.01), inner, 0, 0.001)
  for sx in (-1, 1):
    box('divider%d' % sx, 0.016, yi1 - yi0, zt - zb, (sx * (xm + 0.02), (yi0 + yi1) / 2, (zt + zb) / 2), inner, 2, 0.001)
    box('cshelf%d' % sx, xi - xm - 0.028 + 0.004, yi1 - yi0 - 0.01, 0.02, (sx * (xm + 0.026 + xi + 0.002) / 2, (yi0 + 0.01 + yi1) / 2, 0.48), inner, 0, 0.0015)
  for k in (1, 2): box('dustboard%d' % k, 2 * (xm + 0.012) + 0.004, yi1 - yi0, 0.02, (0, (yi0 + yi1) / 2, z_dr[k] - 0.01), inner, 0, 0.001)
  box('top', W + 0.044, Dp + 0.022, 0.03, (0, -0.011, Hb - 0.015), oak, 0, 0.009, 3)
  plinth = [(-0.003, 0.0), (0.012, 0.0), (0.012, 0.074), (0.009, 0.08), (0.004, 0.086), (0.002, 0.09), (-0.003, 0.09)]
  cove = [(-0.003, 0.0)] + [(0.016 - 0.016 * math.cos(math.radians(a)), 0.016 * math.sin(math.radians(a))) for a in range(0, 91, 10)] + [(-0.003, 0.016)]
  parts.append(mesh_obj(ID + '_plinth', sweep_u(plinth, -W / 2, W / 2, yF, yB - 0.001, 0.0), oak, grain=0))
  parts.append(mesh_obj(ID + '_topcove', sweep_u(cove, -W / 2, W / 2, yF, yB - 0.001, zT - 0.016), oak, grain=0))
  # ---- rack
  Dr = 0.235; yRf = yB - Dr; xo = 0.63; xn = xo - T; zc = Ht - 0.10
  def side_poly():
    P_ = [(yB - 0.001, Hb - 0.001)]
    for i in range(13):
      t = i / 12; s_ = t - math.sin(2 * math.pi * t) / (2 * math.pi)   # cyma: leaves the worktop steep, swells, runs up straight
      P_.append((yRf + 0.07 * (1 - s_), Hb - 0.001 + 0.17 * t))
    return P_ + [(yRf, Ht - 0.012), (yB - 0.001, Ht - 0.012)]
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_rside%d' % sx, prism(side_poly()[::sx], sx * xn, sx * xo, 'x'), oak, grain=2))
  xb = -xn - 0.002; i = 0
  while xb < xn + 0.002 - 1e-6:   # boarded back: tongued boards of a few widths, hairline gaps, chamfered
    w_ = min(rnd.uniform(0.115, 0.15), xn + 0.002 - xb); w_ = (xn + 0.002 - xb) if xn + 0.002 - xb - w_ < 0.06 else w_
    box('rback%d' % i, w_ - 0.0015, 0.014, Ht - 0.012 - Hb, (xb + w_ / 2, yB - 0.008, (Ht - 0.012 + Hb - 0.001) / 2), oak, 2, 0.0025, 1); xb += w_; i += 1
  ys0, ys1 = yRf + 0.006, yB - 0.015 + 0.002; shelves = [Hb + 0.36, Hb + 0.68]
  for k, s_ in enumerate(shelves): box('rshelf%d' % k, 2 * xn + 0.004, ys1 - ys0, T, (0, (ys0 + ys1) / 2, s_ - T / 2), oak, 0, 0.005, 2)
  box('rtop', 2 * xo - 0.01, Dr, 0.01, (0, yRf + Dr / 2, Ht - 0.009), inner, 0, 0.001)
  fr = []
  for i in range(61):
    x_ = -xn + 2 * xn * i / 60; u_ = abs(x_) / xn
    fr.append((x_, zc - (0.05 + 0.05 * u_ ** 3 + 0.014 * math.exp(-((u_ - 0.80) / 0.035) ** 2) - 0.006 * math.exp(-((u_ - 0.70) / 0.03) ** 2))))
  parts.append(mesh_obj(ID + '_frieze', prism([(-xn, Ht - 0.014)] + fr + [(xn, Ht - 0.014)], yRf, yRf + 0.018, 'y'), oak, grain=0))
  corn = [(-0.003, 0.0), (0.004, 0.0), (0.004, 0.006), (0.008, 0.01)]
  for i in range(1, 15):
    t = i / 14; corn.append((0.010 + 0.032 * (t - math.sin(2 * math.pi * t) / (2 * math.pi)), 0.012 + 0.05 * t))
  corn += [(0.046, 0.064), (0.05, 0.067), (0.054, 0.07), (0.054, 0.092), (0.052, 0.097), (0.046, 0.1), (-0.003, 0.1)]
  parts.append(mesh_obj(ID + '_cornice', sweep_u(corn, -xo, xo, yRf, yB - 0.001, zc), oak, grain=0))
  finish_static(parts)
  # ---- drawers: inset, graduated; half-blind dovetails; two turned knobs each; brass escutcheon on the top one
  def knob(nm, parent, loc):
    kb = mesh_obj(nm, bm_lathe([(0, 0), (0.011, 0), (0.0115, 0.003), (0.008, 0.008), (0.0072, 0.012), (0.012, 0.018), (0.0158, 0.024), (0.0152, 0.03), (0.011, 0.0345), (0, 0.0355)], 24), knobw, parent=parent)
    kb.rotation_euler = (math.radians(90), 0, 0); kb.location = loc; return kb
  fw = 2 * xm - 0.004
  for k in range(3):
    hd = hd_[k] - 0.004; dr = empty(ID + '_drawer%d' % k, (0, yF, z_dr[k] + 0.002), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.3, 'mass_kg': 3 + k})
    fb = bm_box(fw, 0.006, hd, (0, 0.003, 0), bevel=0.0015); bm_merge(fb, bm_box(fw - 0.024, 0.018, hd - 0.002, (0, 0.013, 0)))
    fo = mesh_obj(dr.name + '_front', fb, fronts, parent=dr, grain=0); fo.location = (0, 0, hd / 2); fo['knob_dx'] = 0.1
    z0s, z1s = 0.004, hd - 0.02; nt_ = 2 if hd < 0.2 else 3; hpw, hpn, pw, pn = 0.008, 0.003, 0.012, 0.004
    zs_ = [z0s + (z1s - z0s) * (j + 1) / (nt_) for j in range(nt_ - 1)]   # sockets between the tails
    for sx in (-1, 1):
      out = [(0.022, z1s), (0.022, z1s - hpw), (0.006, z1s - hpn)]
      for zc_ in sorted(zs_, reverse=True): out += [(0.006, zc_ + pn / 2), (0.022, zc_ + pw / 2), (0.022, zc_ - pw / 2), (0.006, zc_ - pn / 2)]
      out += [(0.006, z0s + hpn), (0.022, z0s + hpw), (0.022, z0s), (0.4, z0s), (0.4, z1s)]
      mesh_obj(dr.name + '_side%d' % sx, prism(out, sx * (fw / 2 - 0.012), sx * fw / 2, 'x'), pine, parent=dr, grain=1)
      g_ = 0.0004; pins = [[(0.004, z1s - hpn + g_), (0.022, z1s - hpw + g_), (0.022, z1s), (0.004, z1s)], [(0.004, z0s), (0.022, z0s), (0.022, z0s + hpw - g_), (0.004, z0s + hpn - g_)]]
      pins += [[(0.004, zc_ - pn / 2 + g_), (0.022, zc_ - pw / 2 + g_), (0.022, zc_ + pw / 2 - g_), (0.004, zc_ + pn / 2 - g_)] for zc_ in zs_]
      pb = bmesh.new()
      for p_ in pins: bm_merge(pb, prism(p_, sx * (fw / 2 - 0.012), sx * fw / 2, 'x'))
      mesh_obj(dr.name + '_pins%d' % sx, pb, endg, parent=dr)
    mesh_obj(dr.name + '_back', bm_box(fw - 0.024, 0.012, z1s - 0.01 - z0s, (0, 0.394, (z0s + z1s - 0.01) / 2), bevel=0.001), pine, parent=dr, grain=0)
    mesh_obj(dr.name + '_bottom', bm_box(fw - 0.024 + 0.004, 0.366, 0.008, (0, 0.205, 0.012), bevel=0.0008), pine, parent=dr, grain=1)
    for sx in (-1, 1): knob(dr.name + '_knob%d' % sx, dr, (sx * 0.1, 0.001, hd / 2))
    if k == 2:
      sh = [(0.014 * math.sin(a) * (1 - 0.25 * math.cos(a) ** 2), 0.02 * math.cos(a) * (1 + 0.1 * math.cos(a))) for a in [2 * math.pi * j / 28 for j in range(28)]]
      es = mesh_obj(dr.name + '_escutcheon', prism([(x_, z_ + hd / 2) for x_, z_ in sh][::-1], -0.0012, 0.0005, 'y'), brass, parent=dr)
      kh = [(0.0035 * math.cos(a), 0.004 + 0.0035 * math.sin(a)) for a in [math.radians(-62 + 304 * j / 14) for j in range(15)]] + [(-0.0018, -0.008), (0.0018, -0.008)]
      mesh_obj(dr.name + '_keyhole', prism([(x_, z_ + hd / 2) for x_, z_ in kh], -0.0015, 0.002, 'y'), keyh, parent=dr)
  # ---- doors: inset, fielded panel, two iron butt hinges (knuckles proud of the face, on the hinge axis)
  dw, dh = (xs - xm - 0.04) - 0.004, zt - zb - 0.004; kr = 0.0042
  for side in (-1, 1):
    h = empty(ID + '_door_%s' % ('l' if side < 0 else 'r'), (side * xs, yF - kr, zb), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 100 * side, 'mass_kg': 5})
    X = lambda a: -side * a; y0_ = kr; SW, RT, RB = 0.055, 0.065, 0.085; z0_ = 0.002
    box_ = lambda nm, sx_, sz_, cx, cz, mat=oak, g=2: mesh_obj(h.name + '_' + nm, bm_box(sx_, T, sz_, (cx, y0_ + T / 2, cz), bevel=0.0025, seg=2), mat, parent=h, grain=g)
    box_('stile_h', SW, dh, X(0.002 + SW / 2), z0_ + dh / 2)
    kx, kz = X(0.002 + dw - 0.028), z0_ + dh * 0.56
    st = mesh_obj(h.name + '_stile_m', bm_box(SW, T, dh, (X(0.002 + dw - SW / 2) - kx, y0_ + T / 2, z0_ + dh / 2 - kz), bevel=0.0025, seg=2), fronts, parent=h, grain=2)
    st.location = (kx, 0, kz); st['knob_dx'] = 0.0
    pw_ = dw - 2 * SW; cx = X(0.002 + dw / 2)
    box_('rail_t', pw_, RT, cx, z0_ + dh - RT / 2, g=0); box_('rail_b', pw_, RB, cx, z0_ + RB / 2, g=0)
    ph = dh - RT - RB; pz = z0_ + RB + ph / 2
    mesh_obj(h.name + '_pboard', bm_box(pw_ + 0.01, 0.009, ph + 0.01, (cx, y0_ + T * 0.62, pz), bevel=0.001), oak, parent=h, grain=2)
    mesh_obj(h.name + '_field', bm_box(pw_ - 0.05, 0.012, ph - 0.05, (cx, y0_ + T * 0.62 - 0.0075, pz), bevel=0.011, seg=2), oak, parent=h, grain=2)
    knob(h.name + '_knob', h, (kx, y0_ + 0.001, kz))
    for zk in (z0_ + 0.09, z0_ + dh - 0.09):   # knuckles: one barrel per hinge, ball finials top and bottom
      mesh_obj(h.name + '_knuckle%d' % int(zk * 100), bm_lathe([(0, -0.036), (0.0026, -0.0358), (0.0035, -0.033), (kr, -0.03), (kr, 0.03), (0.0035, 0.033), (0.0026, 0.0358), (0, 0.036)], 16), iron, parent=h).location = (0, 0, zk)
  # ---- crockery (contents.py c_ware_*): plates on the rails, cups on brass hooks, jugs and bowls
  def stand_plate(nm, x, zs_, style, chip=None):
    n = c_ware_plate(nm, ROOT, (0, 0, 0), style, chip=chip); n.rotation_euler = (math.radians(77), 0, 0)
    R_ = n.rotation_euler.to_matrix(); ch = [o for o in bpy.data.objects if o.parent == n and o.type == 'MESH'][0]
    P = [R_ @ v.co for v in ch.data.vertices]; ymax = max(p.y for p in P); zmin = min(p.z for p in P)
    n.location = (x, yB - 0.015 - 0.0012 - ymax, zs_ - zmin + 0.0003)
    return min(p.y for p in P if p.z < zmin + 0.016) + n.location.y
  def hang_cup(nm, x, z_under, style, chip=None):
    y_h = yRf + 0.044; z_wb = z_under - 0.03; wr, Rj = 0.0025, 0.0105
    Rm = Matrix(((0, -1, 0), (0, 0, -1), (1, 0, 0)))   # handle up, mouth to the room
    n, hdl = c_ware_cup(nm, ROOT, (0, 0, 0), (0, 0, 0), style, chip=chip, hangs=True); zm = (hdl['z0'] + hdl['z1']) / 2
    n.rotation_euler = Rm.to_euler(); n.location = (x, y_h + zm, z_wb + wr + 0.0003 - hdl['x'] + hdl['r'])
    zcc = z_wb + Rj; pts = [Vector((x - Rj, y_h, z_under + 0.005)), Vector((x - Rj, y_h, zcc + 0.012))]
    pts += [Vector((x - Rj * math.cos(math.pi * j / 10), y_h, zcc - Rj * math.sin(math.pi * j / 10))) for j in range(11)] + [Vector((x + Rj, y_h, zcc + 0.007))]
    mesh_obj(ID + '_cuphook_' + nm, bm_tube(pts, wr, 10), hookm, parent=ROOT)
  feet = [stand_plate('plate%d' % k, x_, shelves[0], ('sponged_blue', 'sponged_blue', 'banded_blue', 'sponged_blue')[k], chip=(2.1, 0.09, 0.004) if k == 2 else None) for k, x_ in enumerate((-0.42, -0.14, 0.14, 0.42))]
  feet += [stand_plate('plate%d' % (k + 4), x_, shelves[1], 'sponged_blue') for k, x_ in enumerate((-0.42, -0.14))]
  for k, s_ in enumerate(shelves):   # plate rails just in front of the plates' feet
    yr = min(feet[:4] if k == 0 else feet[4:]) - 0.0015 - 0.006
    finish_static([mesh_obj(ID + '_platerail%d' % k, bm_box(2 * xn + 0.004, 0.012, 0.014, (0, yr, s_ + 0.0065), bevel=0.003), oak, grain=0)])
  for k, x_ in enumerate((-0.44, -0.15, 0.15, 0.44)): hang_cup('cup%d' % k, x_, shelves[0] - T, ('banded_blue', 'sprig_green', 'banded_blue', 'banded_blue')[k], chip=(1.0, 0.12, 0.003) if k == 1 else None)
  for k, x_ in enumerate((-0.47, -0.28, -0.09)): hang_cup('cup%d' % (k + 4), x_, shelves[1] - T, ('banded_blue', 'banded_blue', 'sprig_green')[k])
  c_ware_jug('jug_big', ROOT, (0.36, yF + 0.13, Hb), (0, 0, math.radians(200)), 'treacle', H=0.2, name='large jug')
  c_ware_bowl('mixbowl', ROOT, (-0.3, yF + 0.14, Hb), 'yellow_slip', R=0.15, H=0.105, name='mixing bowl')
  c_ware_jug('jug_mid', ROOT, (0.10, yRf + 0.08, shelves[1]), (0, 0, math.radians(160)), 'treacle', H=0.15, name='jug')
  c_ware_jug('jug_cream', ROOT, (0.50, yRf + 0.09, shelves[1]), (0, 0, math.radians(210)), 'banded_blue', H=0.11, name='cream jug')
  c_ware_bowl('bowls_rack', ROOT, (0.31, yB - 0.1, shelves[1]), 'sprig_green', R=0.075, H=0.055, name='bowl', count=2)
  c_ware_bowl('bowls_in', ROOT, (-(xm + 0.04 + xi) / 2, 0.0, 0.49), 'yellow_slip', R=0.1, H=0.075, name='pudding bowl', count=3)
  c_ware_jug('jug_in', ROOT, ((xm + 0.04 + xi) / 2, 0.0, 0.49), (0, 0, math.radians(180)), 'treacle', H=0.2, name='large jug')
  use_point('open_doors', (0, yF - 0.5, 1.0), 'open', target='door_l', reach=0.6); use_point('open_door_r', (0.3, yF - 0.5, 1.0), 'open', target='door_r', reach=0.6)
  use_point('open_drawer', (0, yF - 0.6, 1.45), 'open', target='drawer2', reach=0.5, look_at=[0, yF - 0.3, z_dr[2] + 0.08])
  use_point('store', (0, 0, 0.5), 'store', shelves=4, drawers=3, volume_l=round(2 * (xi - xm - 0.04) * (yi1 - yi0) * (zt - zb) * 1000 + Dr * 2 * xn * (zc - Hb) * 1000))
  use_point('place', (0, (yF + yRf) / 2, Hb), 'place', surface=[W - 0.1, yRf - yF - 0.04], height=Hb)
  META.update(era='V', type='cupboard', build='dresser', mass_kg=110, front=[0, -1])

elif RECIPE == 'cupboard':
  # painted kitchen cupboard 1.00 x 0.45 x 1.90: four shelves behind two doors; stocked with plates, glasses of
  # water, mugs, a jar of coffee beans and a jar of rice.
  Wd, Dp, Ht, T = 1.0, 0.45, 1.9, 0.019; parts = []
  paint = flat_mat('cupboard paint', (0.22, 0.30, 0.25), rough=0.42, spec=0.4, bump=0.25); inner = flat_mat('cupboard inside', (0.84, 0.83, 0.80), rough=0.5, bump=0.25)
  oak = scan_mat('cupboard oak top', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35)
  for (sx_, sy_, sz_, c_) in ((T, Dp, Ht - 0.03, (-Wd / 2 + T / 2, 0, (Ht - 0.03) / 2)), (T, Dp, Ht - 0.03, (Wd / 2 - T / 2, 0, (Ht - 0.03) / 2)), (Wd - 2 * T, 0.02, 0.08, (0, -Dp / 2 + 0.04, 0.04))):
    parts.append(mesh_obj(ID + '_side%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.0015), paint))
  parts.append(mesh_obj(ID + '_cornice', bm_box(Wd + 0.008, 0.035, 0.05, (0, -Dp / 2 - 0.004, Ht - 0.055), bevel=0.012, seg=3), paint))   # moulded cornice band under the oak top
  parts.append(mesh_obj(ID + '_top', bm_box(Wd + 0.02, Dp + 0.02, 0.03, (0, -0.01, Ht - 0.015), bevel=0.003), oak, grain=0))
  parts.append(mesh_obj(ID + '_back', bm_box(Wd - 0.01, 0.006, Ht - 0.04, (0, Dp / 2 - 0.003, (Ht - 0.03) / 2)), inner))
  zs = [0.08, 0.52, 0.96, 1.40]
  for z in zs: parts.append(mesh_obj(ID + '_shelf%d' % len(parts), bm_box(Wd - 2 * T, Dp - 0.03, T, (0, 0.012, z), bevel=0.0015), inner))
  finish_static(parts)
  for side in (-1, 1):
    dw = Wd / 2 - 0.002; h = empty(ID + '_door_%s' % ('l' if side < 0 else 'r'), (side * Wd / 2, -Dp / 2, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 105 * side, 'mass_kg': 6})
    # 14 Dec rebuild (CPU precheck -8.4: flat slab doors read as a box): frame-and-panel doors, two raised fields each
    Dh, Z0 = Ht - 0.095 - 0.09, 0.09; SW, RB, RM, RT = 0.07, 0.10, 0.07, 0.08; cx = -side * dw / 2; pw = dw - 2 * SW
    for k, xc in enumerate((-side * SW / 2, -side * (dw - SW / 2))):
      mesh_obj(h.name + '_stile%d' % k, bm_box(SW, T, Dh, (xc, -T / 2, Z0 + Dh / 2), bevel=0.003, seg=2), paint, parent=h)
    zm = Z0 + RB + (Dh - RB - RT - RM) * 0.62
    for k, (zb, rh) in enumerate(((Z0, RB), (zm, RM), (Z0 + Dh - RT, RT))):
      mesh_obj(h.name + '_rail%d' % k, bm_box(pw, T, rh, (cx, -T / 2, zb + rh / 2), bevel=0.003, seg=2), paint, parent=h)
    for k, (z_a, z_b) in enumerate(((Z0 + RB, zm), (zm + RM, Z0 + Dh - RT))):
      ph = z_b - z_a
      if k == 1:   # 14 Dec: glazed upper panel (real cupboard photos show the crockery): a pane in the frame + putty bead
        mesh_obj(h.name + '_pane', bm_box(pw + 0.01, 0.004, ph + 0.01, (cx, -T * 0.5, z_a + ph / 2), bevel=0.0008), mat_once('cbglass', lambda: flat_mat('door pane glass', (0.92, 0.95, 0.94), rough=0.03, spec=0.5, transmission=1.0)), parent=h)
        continue
      mesh_obj(h.name + '_pboard%d' % k, bm_box(pw + 0.01, 0.008, ph + 0.01, (cx, -T * 0.55, z_a + ph / 2)), paint, parent=h)
      mesh_obj(h.name + '_field%d' % k, bm_box(pw - 0.05, 0.01, ph - 0.05, (cx, -T * 0.55 - 0.005, z_a + ph / 2), bevel=0.0045, seg=3), paint, parent=h)
    kb = mesh_obj(h.name + '_knob', bm_lathe([(0, 0), (0.01, 0), (0.012, 0.022), (0, 0.025)], 16), flat_mat('knob brass metal', (0.75, 0.6, 0.35), rough=0.3, metal=1.0), parent=h)
    kb.rotation_euler = (math.radians(90), 0, 0); kb.location = (-side * (dw - 0.035), -T - 0.002, zm + RM / 2)
  use_point('open_doors', (0, -Dp / 2 - 0.5, 1.2), 'open', target='door_l', reach=0.6); use_point('open_door_r', (0.2, -Dp / 2 - 0.5, 1.2), 'open', target='door_r', reach=0.6)
  use_point('store', (0, 0, 1.0), 'store', shelves=len(zs), volume_l=round((Wd - 2 * T) * (Dp - 0.03) * 1.7 * 1000))
  # behind the glazed upper doors: plates stood up against the back in a groove rail (as dressers show them), glasses in front
  ybk, a78 = Dp / 2 - 0.006, math.radians(78); zt = zs[3] + T / 2; yf = ybk - 0.135 * math.cos(a78) * 2
  finish_static([mesh_obj(ID + '_plate_rail', bm_box(Wd - 2 * T - 0.004, 0.012, 0.012, (0, yf - 0.012, zt + 0.006), bevel=0.002), inner)])
  for k in range(3):
    x = (k - 1) * 0.29; p_ = c_plate('plate%d' % k, ROOT, (x, ybk - 0.035, zt))
    p_.rotation_euler = (a78, 0, 0); p_.location = (x, ybk - 0.135 * math.cos(a78) - 0.001, zt + 0.135 * math.sin(a78) - 0.0055)
  for k in range(3): c_glass('glass%d' % k, ROOT, (-0.18 + k * 0.18, -0.12, zt))
  for k in range(2): c_plate('plate%d' % (k + 3), ROOT, (-0.29 + k * 0.28, -0.02, zs[1] + T / 2))
  for k in range(2): c_cup('mug%d' % k, ROOT, (-0.3 + k * 0.13, 0.0, zs[2] + T / 2), (0, 0, 2.6 + k))
  c_bean_jar('beans', ROOT, (0.1, 0.02, zs[2] + T / 2))
  n = content('rice', 'jar of rice', 'ingredient', ['open', 'pour', 'cook'], ROOT, (0.28, 0.02, zs[2] + T / 2), mass_kg=0.8)
  mesh_obj(n.name + '_jar', bm_lathe([(0, 0), (0.055, 0), (0.057, 0.006), (0.057, 0.17), (0.05, 0.18), (0.05, 0.19), (0.047, 0.19), (0.047, 0.18), (0.054, 0.17), (0.054, 0.006), (0, 0.006)], 40), mat_once('jar', lambda: flat_mat('jar glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0)), parent=n)
  mesh_obj(n.name + '_grain', bm_lathe([(0, 0.007), (0.052, 0.007), (0.052, 0.12), (0.03, 0.125), (0, 0.126)], 40), mat_once('rice', lambda: flat_mat('rice grains', (0.86, 0.84, 0.78), rough=0.6)), parent=n)
  ld = empty(n.name + '_lid', (0, 0, 0.178), n, {'use': 'open', 'joint': 'twist', 'axis': [0, 0, 1], 'open_deg': 360, 'detach': True})
  mesh_obj(ld.name + '_cap', bm_lathe([(0, 0.018), (0.053, 0.018), (0.053, 0.0), (0.054, 0.0)], 40), mat_once('capr', lambda: flat_mat('lid wood', (0.28, 0.18, 0.10), rough=0.5)), parent=ld)
  META.update(era='V', type='cupboard', mass_kg=48, front=[0, -1])

elif RECIPE == 'filing_cabinet':
  # four-drawer steel filing cabinet 0.45 x 0.60 x 1.30; full-extension drawers with hanging file folders.
  Wd, Dp, Ht, T = 0.45, 0.6, 1.3, 0.012; parts = []
  sp = flat_mat('cabinet steel enamel', (0.50, 0.52, 0.53), rough=0.4, spec=0.45, bump=0.25); ch = flat_mat('pull chrome metal', (0.8, 0.8, 0.82), rough=0.15, metal=1.0)
  for (sx_, sy_, sz_, c_) in ((T, Dp, Ht, (-Wd / 2 + T / 2, 0, Ht / 2)), (T, Dp, Ht, (Wd / 2 - T / 2, 0, Ht / 2)), (Wd, Dp, T, (0, 0, Ht - T / 2)), (Wd - 2 * T, Dp, 0.05, (0, 0, 0.025)), (Wd - 2 * T, T, Ht - 0.05, (0, Dp / 2 - T / 2, 0.05 + (Ht - 0.05) / 2))):
    parts.append(mesh_obj(ID + '_shell%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.002), sp))
  finish_static(parts)
  dh = (Ht - 0.05 - T) / 4; bw, bd, bh = Wd - 2 * T - 0.008, Dp - 0.06, dh - 0.05
  fol = [mat_once('fol%d' % k, (lambda c=c: lambda: flat_mat('folder card %d' % c[0], c[1], rough=0.6))()) for k, c in enumerate(((0, (0.72, 0.62, 0.38)), (1, (0.35, 0.5, 0.62)), (2, (0.6, 0.35, 0.3))))]
  for k in range(4):
    z0 = 0.05 + k * dh; dr = empty(ID + '_drawer%d' % k, (0, -Dp / 2, z0), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.48})
    mesh_obj(dr.name + '_front', bm_box(Wd - 0.006, 0.02, dh - 0.006, (0, -0.01, dh / 2), bevel=0.003), sp, parent=dr)
    db = bmesh.new()
    for (sx_, sy_, sz_, c_) in ((0.006, bd, bh, (-bw / 2 + 0.003, bd / 2 + 0.004, 0.012 + bh / 2)), (0.006, bd, bh, (bw / 2 - 0.003, bd / 2 + 0.004, 0.012 + bh / 2)), (bw, 0.006, bh, (0, bd + 0.001, 0.012 + bh / 2)), (bw, bd, 0.004, (0, bd / 2 + 0.004, 0.014))):
      bm_merge(db, bm_box(sx_, sy_, sz_, c_))
    mesh_obj(dr.name + '_box', db, sp, parent=dr)
    mesh_obj(dr.name + '_pull', bm_box(0.16, 0.025, 0.02, (0, -0.032, dh * 0.62), bevel=0.006, seg=2), ch, parent=dr)
    n = content('files%d' % k, 'hanging file folders', 'tool', ['open', 'read', 'store', 'write'], dr, (0, 0.06, 0.016))
    for j in range(7): mesh_obj(n.name + '_f%d' % j, bm_box(bw - 0.03, 0.004, bh - 0.03, (0, j * 0.06, (bh - 0.03) / 2), bevel=0.0015), fol[j % 3], parent=n)
  for k in (0, 3):
    zf = 0.05 + k * dh; use_point('open_drawer%d' % k, (0, -Dp / 2 - 0.6, min(zf + 1.0, 1.65)), 'open', target='drawer%d' % k, reach=0.5, look_at=[0, -Dp / 2 - 0.48 + 0.3, zf + 0.02])
  use_point('place', (0, 0, Ht), 'place', surface=[Wd - 0.02, Dp - 0.02], height=Ht); use_point('store', (0, 0, 0.6), 'store', drawers=4, volume_l=round(4 * bw * bd * bh * 1000))
  META.update(era='VI', type='filing_cabinet', mass_kg=38, front=[0, -1], interlock='one drawer open at a time')

elif RECIPE == 'meeting_table':
  # 2.40 x 1.10 boardroom table: oak top with rounded ends on two slab pedestals; water carafe, glasses, notepads.
  Wd, Dp, Ht = 2.4, 1.1, 0.75; parts = []
  # 14 Dec rebuild (CPU precheck -8.6: orange flat top on black slabs read as CG): mid oak veneer, 45 mm top with a soft
  # eased edge and a racetrack outline, two oak panel ends with a recessed dark plinth, a modesty panel between them.
  oak = scan_mat('meeting oak', 'oak_veneer_01', '2k', rough_min=0.4, spec=0.35, sat=0.75, target=(0.38, 0.27, 0.17))
  dk = flat_mat('plinth dark oxide steel', (0.05, 0.048, 0.045), rough=0.5, bump=0.2)
  T_, ER, seg = 0.045, 0.012, 160
  def outline(k, inset):
    # racetrack: straight sides, half-circle ends of radius Dp/2, inset inward by `inset`
    per = 2 * (Wd - Dp) + math.pi * Dp; s_ = per * k / seg; R_ = Dp / 2 - inset; hx = (Wd - Dp) / 2
    if s_ < Wd - Dp: return (-hx + s_, -R_)
    s_ -= Wd - Dp
    if s_ < math.pi * Dp / 2: a_ = -math.pi / 2 + s_ / (Dp / 2); return (hx + R_ * math.cos(a_), R_ * math.sin(a_))
    s_ -= math.pi * Dp / 2
    if s_ < Wd - Dp: return (hx - s_, R_)
    s_ -= Wd - Dp; a_ = math.pi / 2 + s_ / (Dp / 2); return (-hx + R_ * math.cos(a_), R_ * math.sin(a_))
  tp = bmesh.new(); rows = []
  prof = [(0.003, 0.0), (0.0, 0.004), (0.0, T_ - ER)] + [(ER - ER * math.cos(math.pi / 2 * j / 5), T_ - ER + ER * math.sin(math.pi / 2 * j / 5)) for j in range(1, 6)] + [(0.03, T_)]
  for ins, zz in prof: rows.append([tp.verts.new((*outline(k, ins), Ht - T_ + zz)) for k in range(seg)])
  for j in range(len(rows) - 1):
    for k in range(seg): tp.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  tp.faces.new(rows[-1]); tp.faces.new(rows[0][::-1]); bmesh.ops.recalc_face_normals(tp, faces=tp.faces[:])
  parts.append(mesh_obj(ID + '_top', tp, oak, grain=0))
  for sx in (-1, 1):   # oak panel ends set 0.6 m in from the ends, on a recessed dark plinth
    parts.append(mesh_obj(ID + '_end%d' % sx, bm_box(0.05, Dp - 0.36, Ht - T_ - 0.04, (sx * 0.62, 0, 0.04 + (Ht - T_ - 0.04) / 2), bevel=0.004), oak, grain=2))
    parts.append(mesh_obj(ID + '_plinth%d' % sx, bm_box(0.04, Dp - 0.42, 0.04, (sx * 0.62, 0, 0.02), bevel=0.002), dk))
    parts.append(mesh_obj(ID + '_bearer%d' % sx, bm_box(0.08, Dp - 0.3, 0.03, (sx * 0.62, 0, Ht - T_ - 0.015), bevel=0.003), oak, grain=1))
  parts.append(mesh_obj(ID + '_modesty', bm_box(1.19, 0.018, 0.30, (0, 0, Ht - T_ - 0.17), bevel=0.002), oak, grain=0))
  finish_static(parts)
  use_point('place', (0, 0, Ht), 'place', surface=[Wd - 0.1, Dp - 0.04], height=Ht)
  for k, (x, sy) in enumerate([(x, sy) for sy in (-1, 1) for x in (-0.75, 0.0, 0.75)]): use_point('meet%d' % k, (x, sy * (Dp / 2 + 0.3), 0), 'meet', facing=[0, -sy], chair_slot=True)
  n = content('carafe', 'glass carafe of water', 'drink', ['hold', 'open', 'pour', 'drink'], ROOT, (0, 0, Ht), volume_l=1.0, holds='water')
  gl = mat_once('jar', lambda: flat_mat('jar glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0))
  mesh_obj(n.name + '_body', bm_lathe([(0, 0.003), (0.06, 0.0), (0.062, 0.004), (0.07, 0.08), (0.06, 0.16), (0.03, 0.2), (0.028, 0.24), (0.033, 0.25), (0.0305, 0.25), (0.0255, 0.24), (0.0275, 0.2), (0.0575, 0.16), (0.0675, 0.08), (0.0595, 0.006), (0, 0.007)], 48), gl, parent=n)   # hollow glass, 2.5 mm wall
  mesh_obj(n.name + '_water', bm_lathe([(0, 0.008), (0.058, 0.008), (0.0665, 0.08), (0.0585, 0.14), (0, 0.14)], 48), mat_once('water', m_water), parent=n)
  st = empty(n.name + '_stopper', (0, 0, 0.24), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.06})
  mesh_obj(st.name + '_glass', bm_lathe([(0, -0.025), (0.022, -0.025), (0.025, 0.01), (0.03, 0.012), (0.018, 0.04), (0, 0.045)], 32), gl, parent=st)
  for k, (x, sy) in enumerate([(x, sy) for sy in (-1, 1) for x in (-0.75, 0.75)]):
    c_glass('glass%d' % k, ROOT, (x + 0.2, sy * 0.3, Ht))
    n = content('pad%d' % k, 'notepad and pen', 'tool', ['open', 'write', 'read'], ROOT, (x, sy * 0.33, Ht), (0, 0, rnd.uniform(-0.15, 0.15) + (math.pi if sy > 0 else 0)))
    mesh_obj(n.name + '_pad', bm_box(0.15, 0.21, 0.008, (0, 0, 0.004), bevel=0.0015), mat_once('padp', lambda: flat_mat('notepad paper', (0.92, 0.92, 0.88), rough=0.7)), parent=n)
    mesh_obj(n.name + '_pen', bm_taper_leg((0.1, -0.08, 0.005), (0.1, 0.06, 0.005), 0.009, 0.007, round_=True, seg=10), mat_once('pen', lambda: flat_mat('pen plastic', (0.05, 0.05, 0.06), rough=0.3)), parent=n)
  META.update(era='VI', type='meeting_table', mass_kg=90, front=[0, -1], seats=6)

elif RECIPE == 'straw_bed':
  # era II box bed 1.40 x 2.00: pegged plank frame on the floor, a linen sack stuffed with straw, wool blanket
  # and a straw pillow. Head at +y.
  W_, L_, Hf = 1.4, 2.0, 0.24; parts = []
  wood = scan_mat('bed planks', os.environ.get('WOOD', 'rough_wood'), '2k', rough_min=0.55, sat=0.7, target=(0.42, 0.32, 0.22))
  sack = scan_mat('straw sack linen', 'rough_linen', '1k', rough_min=0.85, sat=0.6, target=(0.58, 0.52, 0.40))   # coarse homespun (waffle pique read as a modern mattress)
  wool = scan_mat('blanket wool', 'knitted_fleece', '1k', rough_min=0.85, sat=0.6, target=(0.30, 0.23, 0.17))   # undyed brown wool
  for (sx_, sy_, sz_, c_, g_) in ((0.05, L_, Hf, (-W_ / 2 + 0.025, 0, Hf / 2), 1), (0.05, L_, Hf, (W_ / 2 - 0.025, 0, Hf / 2), 1), (W_ - 0.1, 0.05, Hf, (0, -L_ / 2 + 0.025, Hf / 2), 0), (W_ - 0.1, 0.05, Hf + 0.1, (0, L_ / 2 - 0.025, (Hf + 0.1) / 2), 0), (W_ - 0.1, L_ - 0.1, 0.025, (0, 0, 0.06), 0)):
    b = bm_box(sx_, sy_, sz_, c_, bevel=0.005, seg=2)
    for v in b.verts: v.co += 0.003 * Vector((noise.noise(v.co * 6), noise.noise(v.co * 6 + Vector((5, 0, 0))), 0))
    parts.append(mesh_obj(ID + '_plank%d' % len(parts), b, wood, grain=g_))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_peg%d%d' % (sx, sy), bm_taper_leg((sx * (W_ / 2 - 0.025), sy * (L_ / 2 - 0.025), Hf + 0.02), (sx * (W_ / 2 - 0.025), sy * (L_ / 2 - 0.025), Hf - 0.08), 0.03, 0.025, round_=True, seg=10), wood, grain=2))
  st = 0.0725; sh_ = 0.22; m = bm_box(W_ - 0.11, L_ - 0.11, sh_, (0, 0, st + sh_ / 2), bevel=0.07, seg=5)
  bmesh.ops.subdivide_edges(m, edges=[e for e in m.edges if all(v.co.z > st + sh_ - 0.002 for v in e.verts)], cuts=12, use_grid_fill=True)
  bmesh.ops.subdivide_edges(m, edges=m.edges[:], cuts=1, use_grid_fill=True); m.normal_update()
  for v in m.verts:   # the whole sack bulges and sags unevenly (sides too), seams pull in at the edges
    if v.co.z > st + 0.01: v.co += v.normal * (0.012 * noise.noise(v.co * 4 + Vector((3, 1, 2))) + 0.004 * noise.noise(v.co * 15))
  for v in m.verts:
    if v.co.z > st + 0.05: v.co.z += 0.02 * (1 - (2 * v.co.x / W_) ** 2) * (1 - (2 * v.co.y / L_) ** 2) + 0.03 * noise.noise(v.co * 3.5) + 0.01 * noise.noise(v.co * 12)   # straw packs in lumps
  def top_at(x0, y0, hw, hd):   # lumpy straw gives under weight: press the lumps under a pillow/blanket flat at their median height
    vs_ = [v for v in m.verts if abs(v.co.x - x0) < hw and abs(v.co.y - y0) < hd and v.co.z > st + sh_ - 0.03]; z_ = sorted(v.co.z for v in vs_)[len(vs_) // 2]
    for v in vs_: v.co.z = z_ - 0.001   # straw packs level under the weight
    return z_
  top = st + sh_
  pz = top_at(0, L_ / 2 - 0.3, 0.33, 0.23); bz = top_at(0, -L_ / 2 + 0.4, (W_ - 0.3) / 2 + 0.04, 0.27)
  parts.append(mesh_obj(ID + '_sack', m, sack)); finish_static(parts)
  n = content('blanket', 'folded wool blanket', 'tool', ['unfold', 'cover', 'sleep'], ROOT, (0, -L_ / 2 + 0.4, bz))
  mesh_obj(n.name + '_fold', bm_box(W_ - 0.3, 0.45, 0.05, (0, 0, 0.025), bevel=0.018, seg=3), wool, parent=n)
  c_pillow('pillow', ROOT, (0, L_ / 2 - 0.3, pz), w=0.6, d=0.4)
  use_point('lie', (0, -0.05, top + 0.02), 'lie', head=[0, L_ / 2 - 0.3], length=round(L_ - 0.12, 2))
  use_point('sit_edge', (0, -L_ / 2 + 0.06, top), 'sit', seat_h=round(top, 3), facing=[0, -1], low=True)
  META.update(era='II', type='straw_bed', mass_kg=45, front=[0, -1], sleeps=2)

elif RECIPE == 'water_jar':
  # era II-IV fired clay storage jar 0.45 dia x 0.60, wooden lid lifts off, two thirds full of drinking water,
  # carved dipper resting on the lid.
  parts = []; clay = scan_mat('fired clay jar', os.environ.get('CLAY', 'clay_plaster'), '1k', rough_min=0.75, sat=0.6, target=(0.42, 0.25, 0.16))   # unglazed terracotta: a real clay scan graded to fired red (flat 0.55 read as plaster)
  pr = [(0, 0), (0.12, 0)] + cr_profile([(0.12, 0), (0.17, 0.05), (0.205, 0.15), (0.215, 0.27), (0.2, 0.40), (0.165, 0.49), (0.135, 0.545), (0.13, 0.56)], 6)[1:] + [(0.145, 0.575), (0.148, 0.59), (0.14, 0.6), (0.125, 0.6), (0.112, 0.56)] + cr_profile([(0.112, 0.56), (0.12, 0.53), (0.15, 0.49), (0.186, 0.40), (0.2, 0.27), (0.19, 0.15), (0.155, 0.06), (0.11, 0.02)], 4)[1:] + [(0, 0.02)]
  parts.append(mesh_obj(ID + '_jar', bm_lathe(pr, 64, lambda t, z, r: r * (1 + 0.008 * math.sin(3 * t + 11 * z))), clay)); finish_static(parts)
  n = content('water', 'drinking water', 'drink', ['open', 'pour', 'drink', 'scoop'], ROOT, (0, 0, 0), volume_l=40)
  mesh_obj(n.name + '_body', bm_lathe([(0, 0.021), (0.107, 0.021), (0.16, 0.085), (0.19, 0.25), (0.182, 0.4), (0, 0.4)], 64), mat_once('water', m_water), parent=n)
  ld = empty(ID + '_lid', (0, 0, 0.6), ROOT, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.25, 'detach': True})
  wd = mat_once('board', lambda: scan_mat('board beech', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8))
  mesh_obj(ld.name + '_disc', bm_lathe([(0, 0), (0.165, 0), (0.165, 0.025), (0, 0.025)], 48), wd, parent=ld)
  mesh_obj(ld.name + '_knob', bm_lathe([(0, 0.025), (0.03, 0.025), (0.025, 0.06), (0, 0.062)], 24), wd, parent=ld)
  n = content('dipper', 'carved wooden dipper', 'tool', ['hold', 'scoop', 'pour', 'drink'], ld, (-0.06, 0.06, 0.025), (0, 0, 0.6))   # rides on the lid: lifting the lid lifts the dipper
  mesh_obj(n.name + '_cup', bm_lathe([(0, 0), (0.035, 0), (0.045, 0.04), (0.04, 0.04), (0.03, 0.006), (0, 0.006)], 24), wd, parent=n)
  mesh_obj(n.name + '_handle', bm_taper_leg((0.045, 0, 0.032), (0.2, 0, 0.012), 0.016, 0.012, round_=True, seg=8), wd, parent=n)
  use_point('open', (0, -0.6, 1.3), 'open', target='lid', reach=0.5, look_at=[0, 0, 0.4])
  use_point('scoop', (0, -0.35, 0.9), 'scoop', target='water')
  META.update(era='II', type='water_jar', mass_kg=58, holds_l=40, front=[0, -1])

elif RECIPE in ('fireplace', 'range_hearth'):
  iron = flat_mat('cast iron stove-black coat', (0.05, 0.048, 0.045), rough=0.7, bump=0.6); fireb = flat_mat('firebrick sooted', (0.1, 0.07, 0.055), rough=0.9)
  brick = scan_mat('hearth brick', os.environ.get('BRICK', 'brick_wall_02'), '2k', rough_min=0.7, sat=0.8)
  flame = flat_mat('fire flame', (1.0, 0.45, 0.12), emit=((1.0, 0.45, 0.12), 6.0)); bark = scan_mat('log bark', 'bark_brown_01', '1k', rough_min=0.7, sat=0.8)
  def fire(cx, cy, z0, w, ID_=ID):   # logs on the grate + flame tongues: the flame mesh is '_stream' (shown only when lit, like a tap's water)
    for k in range(3):
      a_ = (k - 1) * 0.35; L_ = w * 0.9
      mesh_obj(ID_ + '_log%d' % k, bm_taper_leg((cx - L_ / 2 * math.cos(a_), cy + 0.03 * (k - 1) - L_ / 2 * math.sin(a_) * 0.2, z0 + 0.045 + (0.05 if k == 1 else 0)), (cx + L_ / 2 * math.cos(a_), cy + 0.03 * (k - 1) + L_ / 2 * math.sin(a_) * 0.2, z0 + 0.045 + (0.05 if k == 1 else 0)), 0.09, 0.08, round_=True, seg=12), bark, parent=ROOT)
    fb = bmesh.new()
    for k in range(7):
      x_ = cx + (k - 3) * w / 8; h_ = 0.14 + 0.1 * math.sin(k * 1.7) ** 2
      t = bm_lathe([(0, 0), (0.035, 0.0), (0.028, h_ * 0.4), (0.012, h_ * 0.8), (0, h_)], 10, lambda t_, z, r: r * (1 + 0.3 * math.sin(3 * t_ + 20 * z)))
      bmesh.ops.translate(t, verts=t.verts, vec=(x_, cy + 0.02 * math.sin(k * 2.3), z0 + 0.1)); bm_merge(fb, t)
    mesh_obj(ID_ + '_fire_stream', fb, flame, parent=ROOT)
  if RECIPE == 'fireplace':
    # era V-VI brick fireplace 1.30 x 0.45 x 1.10: stone hearth slab, brick jambs and arch course, sooted firebrick
    # box, iron grate with logs, oak mantel shelf with candlesticks; firewood basket and fire irons beside it.
    Wf, Df, Hf = 1.3, 0.45, 1.1; ow, oh = 0.66, 0.62; parts = []
    slate = flat_mat('hearth slate', (0.17, 0.17, 0.18), rough=0.6, bump=0.5); oak = scan_mat('mantel oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35)
    parts.append(mesh_obj(ID + '_hearth', bm_box(Wf, Df, 0.05, (0, 0, 0.025), bevel=0.004), slate))
    jw = (Wf - 0.1 - ow) / 2
    for sx in (-1, 1): parts.append(mesh_obj(ID + '_jamb%d' % sx, bm_box(jw, Df - 0.08, 0.92, (sx * (ow / 2 + jw / 2), 0.04, 0.05 + 0.46), bevel=0.004), brick))   # bricks: plain box projection (grain= stretched the courses)
    parts.append(mesh_obj(ID + '_lintel', bm_box(ow + 0.02, Df - 0.08, 0.97 - 0.05 - oh, (0, 0.04, 0.05 + oh + (0.92 - oh) / 2), bevel=0.004), brick))
    parts.append(mesh_obj(ID + '_back', bm_box(ow, 0.05, oh, (0, Df / 2 - 0.025, 0.05 + oh / 2)), fireb))
    for sx in (-1, 1): parts.append(mesh_obj(ID + '_cheek%d' % sx, bm_box(0.02, Df - 0.13, oh, (sx * (ow / 2 - 0.01), 0.04 + 0.025 - 0.0, 0.05 + oh / 2)), fireb))
    parts.append(mesh_obj(ID + '_mantel', bm_box(Wf, 0.24, 0.05, (0, -Df / 2 + 0.12, 0.97 + 0.025), bevel=0.005, seg=2), oak, grain=0))
    gr = bmesh.new()
    for k in range(6): bm_merge(gr, bm_taper_leg((-0.22 + k * 0.088, -0.08, 0.17), (-0.22 + k * 0.088, 0.12, 0.17), 0.014, 0.014, bevel=0.002))
    for (x0, y0) in ((-0.24, -0.1), (0.24, -0.1), (-0.24, 0.14), (0.24, 0.14)): bm_merge(gr, bm_taper_leg((x0, y0, 0.05), (x0, y0, 0.24), 0.02, 0.02, bevel=0.002))
    bm_merge(gr, bm_taper_leg((-0.25, -0.1, 0.17), (0.25, -0.1, 0.17), 0.018, 0.018, bevel=0.002)); bm_merge(gr, bm_taper_leg((-0.25, 0.14, 0.17), (0.25, 0.14, 0.17), 0.018, 0.018, bevel=0.002))
    parts.append(mesh_obj(ID + '_grate', gr, iron)); finish_static(parts)
    fire(0, 0.02, 0.1, 0.46)
    empty(ID + '_light_fire', (0, 0.02, 0.4), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 2500, 'kelvin': 1900, 'emitter': ID + '_fire_stream', 'fire': True, 'fuel': ID + '_c_firewood', 'fuel_kg_h': 2.0, 'heat_w': 6000})
    use_point('light', (0, -0.04, 0.15), 'switch', target=ID + '_light_fire', press='strike')
    use_point('warm', (0, -1.2, 0.0), 'warm', radius_m=2.5, heat_w=6000, facing=[0, 1])
    n = content('firewood', 'basket of split firewood', 'tool', ['hold', 'carry', 'burn'], ROOT, (Wf / 2 - 0.15, -Df / 2 - 0.16, 0.0))
    wk = mat_once('wick', lambda: scan_mat('basket hessian', 'hessian_230', '1k', rough_min=0.8, sat=0.7, target=(0.42, 0.33, 0.2)))
    mesh_obj(n.name + '_basket', bm_lathe([(0, 0), (0.13, 0), (0.15, 0.22), (0.142, 0.22), (0.122, 0.012), (0, 0.012)], 24), wk, parent=n)
    for k in range(5):
      a_ = k * 1.25; mesh_obj(n.name + '_split%d' % k, bm_taper_leg((0.05 * math.cos(a_), 0.05 * math.sin(a_), 0.014), (0.07 * math.cos(a_) + 0.01, 0.07 * math.sin(a_), 0.3), 0.06, 0.055, bevel=0.004), bark, parent=n)
    n = content('irons', 'fire irons on a stand (poker, tongs, shovel)', 'tool', ['hold', 'stir', 'lift'], ROOT, (-Wf / 2 + 0.12, -Df / 2 - 0.12, 0.0))
    mesh_obj(n.name + '_base', bm_lathe([(0, 0), (0.09, 0), (0.09, 0.012), (0.02, 0.02), (0, 0.02)], 24), iron, parent=n)
    for k, a_ in enumerate((0.3, 2.4, 4.5)): mesh_obj(n.name + '_tool%d' % k, bm_taper_leg((0.02 * math.cos(a_), 0.02 * math.sin(a_), 0.02), (0.05 * math.cos(a_), 0.05 * math.sin(a_), 0.68), 0.012, 0.01, round_=True, seg=8), iron, parent=n)
    mesh_obj(n.name + '_post', bm_taper_leg((0, 0, 0.02), (0, 0, 0.72), 0.016, 0.014, round_=True, seg=10), iron, parent=n)
    for k, x in enumerate((-0.45, 0.45)):
      n = content('candle%d' % k, 'brass candlestick with candle', 'tool', ['hold', 'light', 'carry'], ROOT, (x, -Df / 2 + 0.1, 1.02))
      mesh_obj(n.name + '_stick', bm_lathe([(0, 0), (0.05, 0), (0.05, 0.01), (0.012, 0.03), (0.01, 0.15), (0.025, 0.16), (0.025, 0.17), (0, 0.17)], 24), mat_once('brass', lambda: flat_mat('candlestick brass metal', (0.7, 0.55, 0.3), rough=0.35, metal=1.0)), parent=n)
      mesh_obj(n.name + '_wax', bm_lathe([(0, 0.165), (0.011, 0.165), (0.011, 0.31), (0, 0.315)], 16), mat_once('wax', lambda: flat_mat('candle wax', (0.9, 0.88, 0.8), rough=0.5)), parent=n)
    use_point('place', (0, -Df / 2 + 0.12, 1.02), 'place', surface=[Wf - 0.04, 0.2], height=1.02)
    META.update(era='V', type='fireplace', mass_kg=900, front=[0, -1], built_in=True)
  else:
    # era IV-V kitchen range in a brick recess 1.40 x 0.60 x 1.00: cast-iron range on a plinth with an oven (left door),
    # firebox (small door, fire inside), hot-water boiler with a brass tap (right), a lifting hotplate lid over the fire,
    # brass towel rail with a cloth; iron kettle and stew pot on top.
    Wr, Dr = 1.0, 0.5; parts = []; brass = flat_mat('rail brass metal', (0.7, 0.55, 0.3), rough=0.35, metal=1.0)
    for sx in (-1, 1): parts.append(mesh_obj(ID + '_pier%d' % sx, bm_box(0.2, 0.6, 1.0, (sx * 0.6, 0, 0.5), bevel=0.004), brick))
    parts.append(mesh_obj(ID + '_wall', bm_box(1.0, 0.05, 1.0, (0, 0.275, 0.5)), brick))
    y0, y1 = -0.25, 0.25; z0, z1 = 0.08, 0.8
    for (sx_, sy_, sz_, c_) in ((Wr, Dr, z0, (0, 0, z0 / 2)), (Wr, Dr, 0.02, (0, 0, z1 + 0.01)), (0.02, Dr, z1 - z0, (-0.49, 0, (z0 + z1) / 2)), (0.02, Dr, z1 - z0, (0.49, 0, (z0 + z1) / 2)),
                                (0.02, Dr, z1 - z0, (-0.09, 0, (z0 + z1) / 2)), (0.02, Dr, z1 - z0, (0.17, 0, (z0 + z1) / 2)), (Wr, 0.02, z1 - z0, (0, y1 - 0.01, (z0 + z1) / 2)),
                                (Wr, 0.02, 0.1, (0, y0 + 0.01, z0 + 0.05)), (Wr, 0.02, 0.08, (0, y0 + 0.01, z1 - 0.04)), (0.29, 0.02, 0.52, (0.33, y0 + 0.01, 0.44)), (0.22, Dr - 0.04, 0.02, (0.04, 0, 0.3)), (0.36, Dr - 0.04, 0.02, (-0.29, 0, 0.3))):
      parts.append(mesh_obj(ID + '_iron%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.002), iron))
    hp = bm_box(Wr + 0.04, Dr + 0.04, 0.02, (0, 0, z1 + 0.03), bevel=0.004); parts.append(mesh_obj(ID + '_hotplate', hp, iron))
    parts.append(mesh_obj(ID + '_rail', bm_taper_leg((-0.46, y0 - 0.05, 0.74), (0.46, y0 - 0.05, 0.74), 0.016, 0.016, round_=True, seg=12), brass))
    for sx in (-1, 1): parts.append(mesh_obj(ID + '_bracket%d' % sx, bm_taper_leg((sx * 0.45, y0 - 0.05, 0.74), (sx * 0.45, y0, 0.74), 0.012, 0.012, round_=True, seg=8), brass))
    finish_static(parts)
    fire(0.04, 0.0, 0.31, 0.2)
    dw = 0.37; h = empty(ID + '_door_oven', (-0.48, y0, 0.18), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -85, 'hot': True})
    mesh_obj(h.name + '_slab', bm_box(dw, 0.02, 0.52, (dw / 2, -0.01, 0.26), bevel=0.003), iron, parent=h)
    kb = mesh_obj(h.name + '_latch', bm_taper_leg((dw - 0.05, -0.03, 0.22), (dw - 0.05, -0.03, 0.32), 0.018, 0.018, round_=True, seg=8), brass, parent=h)
    h2 = empty(ID + '_door_fire', (-0.08, y0, 0.32), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -100, 'hot': True})
    mesh_obj(h2.name + '_slab', bm_box(0.24, 0.02, 0.24, (0.12, -0.01, 0.12), bevel=0.003), iron, parent=h2)
    mesh_obj(h2.name + '_latch', bm_taper_leg((0.2, -0.03, 0.08), (0.2, -0.03, 0.16), 0.016, 0.016, round_=True, seg=8), brass, parent=h2)
    ld = empty(ID + '_lid_hotplate', (0.04, 0.0, z1 + 0.04), ROOT, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.1, 'detach': True, 'tool': 'lid lifter'})
    mesh_obj(ld.name + '_disc', bm_lathe([(0, 0), (0.09, 0), (0.09, 0.006), (0, 0.006)], 32), iron, parent=ld)
    tap = empty(ID + '_tap', (0.33, y0 - 0.02, 0.34), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 90], 'target': ID + '_water'})
    mesh_obj(ID + '_tap_body', bm_tube([Vector((0, 0.02, 0)), Vector((0, -0.04, 0)), Vector((0, -0.06, -0.03))], 0.012, 12), brass, parent=tap)
    ws = empty(ID + '_water', (0.33, y0 - 0.08, 0.3), ROOT, {'use': 'water', 'flow_l_min': 3, 'on_by': 'use_tap', 'hot_c': 70, 'visible_when_on': True, 'boiler_l': 18})
    mesh_obj(ID + '_water_stream', bm_taper_leg((0, 0, 0), (0, 0, -0.2), 0.006, 0.005, round_=True, seg=10), mat_once('water', m_water), parent=ws)
    empty(ID + '_light_fire', (0.04, 0.0, 0.4), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 600, 'kelvin': 1900, 'emitter': ID + '_fire_stream', 'fire': True, 'fuel_kg_h': 1.5, 'heat_w': 5000})
    use_point('light', (0.04, y0 - 0.035, 0.4), 'switch', target=ID + '_light_fire', press='strike')
    use_point('open_oven', (-0.3, y0 - 0.6, 1.0), 'open', target='door_oven', reach=0.6, look_at=[-0.29, 0.0, 0.4])
    use_point('tap', (0.33, y0 - 0.04, 0.36), 'switch', target=ID + '_tap', press='turn')
    for k, x in enumerate((-0.3, 0.04, 0.33)): use_point('cook%d' % k, (x, 0.0, z1 + 0.04), 'cook', heat=['hot', 'hottest', 'warm'][k])
    use_point('warm', (0, -1.0, 0.0), 'warm', radius_m=2.0, heat_w=5000, facing=[0, 1])
    n = content('kettle', 'iron kettle', 'tool', ['hold', 'fill', 'boil', 'pour'], ROOT, (0.33, 0.02, z1 + 0.04), (0, 0, math.pi), volume_l=2.0)
    mesh_obj(n.name + '_body', bm_lathe([(0, 0), (0.09, 0), (0.105, 0.03), (0.1, 0.1), (0.07, 0.14), (0.04, 0.15), (0, 0.15)], 40), iron, parent=n)
    mesh_obj(n.name + '_spout', bm_tube([Vector((0.09, 0, 0.04)), Vector((0.13, 0, 0.09)), Vector((0.16, 0, 0.13))], 0.012, 12), iron, parent=n)
    mesh_obj(n.name + '_bail', bm_tube([Vector((-0.06, 0, 0.13)), Vector((-0.04, 0, 0.22)), Vector((0.04, 0, 0.22)), Vector((0.06, 0, 0.13))], 0.007, 10), iron, parent=n)
    n = content('pot', 'iron stew pot', 'tool', ['hold', 'open', 'cook', 'stir'], ROOT, (-0.3, 0.0, z1 + 0.04), volume_l=4.0)
    mesh_obj(n.name + '_body', bm_lathe([(0, 0), (0.11, 0), (0.125, 0.03), (0.125, 0.14), (0.118, 0.14), (0.118, 0.035), (0.105, 0.008), (0, 0.008)], 40), iron, parent=n)
    pl = empty(n.name + '_lid', (0, 0, 0.14), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.1, 'detach': True})
    mesh_obj(pl.name + '_disc', bm_lathe([(0, 0), (0.128, 0), (0.12, 0.02), (0.02, 0.03), (0.02, 0.045), (0, 0.046)], 32), iron, parent=pl)
    n = content('cloth', 'linen tea towel on the rail', 'tool', ['hold', 'dry', 'wipe'], ROOT, (0.3, y0 - 0.05, 0.74), hangs=True)
    cl = bmesh.new(); rows = []
    for j in range(9):   # drapes over the rail: up the front, over the top, down the back
      a_ = math.pi * j / 8; rows.append([cl.verts.new((x_, -0.0115 * math.cos(a_), 0.0115 * math.sin(a_))) for x_ in (-0.12, 0.0, 0.12)])
    rows = [[cl.verts.new((v.co.x, v.co.y, v.co.z - 0.2)) for v in rows[0]]] + rows + [[cl.verts.new((v.co.x, v.co.y, v.co.z - 0.14)) for v in rows[-1]]]
    for j in range(len(rows) - 1):
      for i in range(2): cl.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    cl.normal_update(); bmesh.ops.solidify(cl, geom=cl.faces[:], thickness=-0.003)
    mesh_obj(n.name + '_linen', cl, mat_once('towel', lambda: scan_mat('tea towel linen', 'rough_linen', '1k', rough_min=0.8, sat=0.6, target=(0.8, 0.76, 0.66))), parent=n)
    n = content('loaf', 'loaf baking in a tin', 'food', ['bake', 'cut', 'eat'], ROOT, (-0.29, 0.0, 0.31))
    mesh_obj(n.name + '_tin', bm_box(0.22, 0.12, 0.07, (0, 0, 0.035), bevel=0.004), iron, parent=n)
    mesh_obj(n.name + '_crust', bm_box(0.2, 0.1, 0.05, (0, 0, 0.09), bevel=0.03, seg=4), mat_once('crust', lambda: flat_mat('bread crust', (0.30, 0.15, 0.05), rough=0.75)), parent=n)
    META.update(era='IV', type='range_hearth', mass_kg=450, front=[0, -1], built_in=True)

elif RECIPE == 'shop_counter':
  # era V-VI shop counter 2.00 x 0.60 x 1.00: panelled oak front to the customer (-y), open shelves to the keeper,
  # brass scale, cash box with a lid, sweet jar, paper bags, ledger.
  Wc, Dc, Hc = 2.0, 0.6, 1.0; parts = []
  oak = scan_mat('counter oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35); dk = scan_mat('counter dark oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35, target=(0.22, 0.14, 0.08))
  parts.append(mesh_obj(ID + '_top', bm_box(Wc, Dc, 0.04, (0, 0, Hc - 0.02), bevel=0.004), oak, grain=0))
  parts.append(mesh_obj(ID + '_front', bm_box(Wc - 0.04, 0.025, Hc - 0.04, (0, -Dc / 2 + 0.035, (Hc - 0.04) / 2), bevel=0.002), dk, grain=2))
  for k in range(4): parts.append(mesh_obj(ID + '_panel%d' % k, bm_box(0.4, 0.012, 0.6, (-0.72 + k * 0.48, -Dc / 2 + 0.017, 0.48), bevel=0.01, seg=2), dk, grain=2))
  parts.append(mesh_obj(ID + '_kick', bm_box(Wc - 0.04, 0.03, 0.1, (0, -Dc / 2 + 0.045, 0.05), bevel=0.003), dk))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_end%d' % sx, bm_box(0.025, Dc - 0.06, Hc - 0.04, (sx * (Wc / 2 - 0.0325), 0.0, (Hc - 0.04) / 2), bevel=0.002), dk, grain=2))
  for z in (0.08, 0.5): parts.append(mesh_obj(ID + '_shelf%d' % len(parts), bm_box(Wc - 0.09, Dc - 0.1, 0.02, (0, 0.03, z), bevel=0.002), oak, grain=0))
  finish_static(parts)
  brass = flat_mat('scale brass metal', (0.7, 0.55, 0.3), rough=0.3, metal=1.0)
  n = content('scale', 'brass shop scale with weights', 'tool', ['place', 'weigh'], ROOT, (-0.6, 0.0, Hc))
  mesh_obj(n.name + '_base', bm_box(0.32, 0.16, 0.04, (0, 0, 0.02), bevel=0.006), dk, parent=n)
  mesh_obj(n.name + '_post', bm_taper_leg((0, 0, 0.04), (0, 0, 0.3), 0.02, 0.016, round_=True, seg=10), brass, parent=n)
  mesh_obj(n.name + '_beam', bm_taper_leg((-0.14, 0, 0.3), (0.14, 0, 0.3), 0.012, 0.012, round_=True, seg=8), brass, parent=n)
  for sx in (-1, 1):
    mesh_obj(n.name + '_pan%d' % sx, bm_lathe([(0, 0.0), (0.07, 0.0), (0.08, 0.025), (0.077, 0.025), (0.067, 0.004), (0, 0.004)], 32), brass, parent=n).location = (sx * 0.14, 0, 0.1)
    mesh_obj(n.name + '_rod%d' % sx, bm_taper_leg((sx * 0.14, 0, 0.125), (sx * 0.14, 0, 0.3), 0.006, 0.006, round_=True, seg=6), brass, parent=n)
  n = content('cashbox', 'cash box with coins', 'tool', ['open', 'store', 'trade'], ROOT, (0.2, 0.12, Hc), (0, 0, math.pi))
  mesh_obj(n.name + '_box', bm_box(0.3, 0.22, 0.09, (0, 0, 0.045), bevel=0.004), mat_once('cbox', lambda: flat_mat('cash box green paint', (0.12, 0.22, 0.16), rough=0.4, bump=0.25)), parent=n)
  cl_ = empty(n.name + '_lid', (0, 0.11, 0.09), n, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'open_deg': -100})
  mesh_obj(cl_.name + '_slab', bm_box(0.3, 0.22, 0.012, (0, -0.11, 0.006), bevel=0.003), mat_once('cbox', None), parent=cl_)
  n = content('sweets', 'glass jar of boiled sweets', 'food', ['open', 'unwrap', 'eat'], ROOT, (0.75, -0.12, Hc), mass_kg=0.9)
  mesh_obj(n.name + '_jar', bm_lathe([(0, 0), (0.07, 0), (0.072, 0.006), (0.072, 0.24), (0.05, 0.26), (0.045, 0.28), (0.042, 0.28), (0.047, 0.26), (0.069, 0.24), (0.069, 0.006), (0, 0.006)], 40), mat_once('jar', lambda: flat_mat('jar glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0)), parent=n)
  sb = bmesh.new()
  for k in range(70):
    e = egg_bm(0.011, 0.009, 8, 5); a_ = rnd.uniform(0, 6.28); rr = 0.058 * math.sqrt(rnd.random())
    bmesh.ops.translate(e, verts=e.verts, vec=(rr * math.cos(a_), rr * math.sin(a_), 0.007 + rnd.random() * 0.15)); bm_merge(sb, e)
  mesh_obj(n.name + '_sweets', sb, mat_once('sweet', lambda: flat_mat('boiled sweet sugar', (0.50, 0.08, 0.05), rough=0.15, spec=0.5)), parent=n)
  n = content('bags', 'stack of paper bags', 'tool', ['hold', 'fill', 'trade'], ROOT, (0.45, 0.15, Hc))
  mesh_obj(n.name + '_stack', bm_box(0.18, 0.26, 0.03, (0, 0, 0.015), bevel=0.002), mat_once('kraft', lambda: flat_mat('kraft paper', (0.6, 0.45, 0.3), rough=0.75)), parent=n)
  n = content('ledger', 'shop ledger and pencil', 'tool', ['open', 'read', 'write'], ROOT, (-0.15, 0.08, Hc), (0, 0, 0.1))
  mesh_obj(n.name + '_book', bm_box(0.25, 0.34, 0.035, (0, 0, 0.0175), bevel=0.003), mat_once('ledg', lambda: flat_mat('ledger cloth binding', (0.28, 0.08, 0.07), rough=0.6)), parent=n)
  use_point('trade', (0, -Dc / 2 - 0.35, 0), 'trade', facing=[0, 1], side='customer'); use_point('serve', (0, Dc / 2 + 0.35, 0), 'trade', facing=[0, -1], side='keeper')
  use_point('place', (0, 0, Hc), 'place', surface=[Wc - 0.04, Dc - 0.04], height=Hc); use_point('store', (0, 0.1, 0.3), 'store', shelves=2)
  META.update(era='V', type='shop_counter', mass_kg=110, front=[0, -1])

elif RECIPE == 'loom':
  # era II warp-weighted loom 1.40 x 1.00 x 1.70: two uprights leaning back on rear props, cloth beam on top with
  # woven band, heddle rod on forked rests, shed rod, warp threads hanging in two layers to rows of clay loom weights.
  parts = []; wood = scan_mat('loom poles', 'bark_brown_01', '1k', rough_min=0.7, sat=0.7)
  sm = scan_mat('loom smooth wood', os.environ.get('WOOD', 'rough_wood'), '1k', rough_min=0.55, sat=0.7, target=(0.45, 0.35, 0.24))
  lean = math.radians(14); Hb = 1.62
  def up(x_, z): return Vector((x_, -0.3 + z * math.tan(lean), z))
  def floor_cut(b):   # leaning poles: their round ends would dip below the floor
    for v in b.verts: v.co.z = max(v.co.z, 0.0)
    return b
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_upright%d' % sx, floor_cut(bm_taper_leg(up(sx * 0.62, 0), up(sx * 0.62, Hb + 0.06), 0.08, 0.07, round_=True, seg=12)), wood, grain=2))
    parts.append(mesh_obj(ID + '_prop%d' % sx, floor_cut(bm_taper_leg(up(sx * 0.62, 1.2) + Vector((0, 0.03, 0)), Vector((sx * 0.62, 0.48, 0)), 0.06, 0.055, round_=True, seg=10)), wood, grain=2))
    parts.append(mesh_obj(ID + '_rest%d' % sx, bm_taper_leg(up(sx * 0.62, 0.95), up(sx * 0.62, 0.95) + Vector((0, -0.18, 0.04)), 0.04, 0.035, round_=True, seg=8), wood, grain=2))
  parts.append(mesh_obj(ID + '_beam', bm_taper_leg(up(-0.7, Hb), up(0.7, Hb), 0.09, 0.09, round_=True, seg=16), sm, grain=1))
  parts.append(mesh_obj(ID + '_shed_rod', bm_taper_leg(up(-0.62, 0.62) + Vector((0, 0.045, 0)), up(0.62, 0.62) + Vector((0, 0.045, 0)), 0.045, 0.045, round_=True, seg=10), sm, grain=1))
  finish_static(parts)
  heddle = empty(ID + '_heddle', up(0, 0.95) + Vector((0, -0.17, 0.06)), ROOT, {'use': 'weave', 'joint': 'slide', 'axis': [0, 1, 0], 'travel_m': 0.12, 'note': 'pull the heddle rod forward onto the rests to change the shed'})
  mesh_obj(ID + '_heddle_rod', bm_taper_leg((-0.6, 0, 0), (0.6, 0, 0), 0.035, 0.035, round_=True, seg=10), sm, parent=heddle)
  wool = scan_mat('warp wool', 'wool_boucle', '1k', rough_min=0.85, sat=0.6, target=(0.52, 0.46, 0.36))
  wv = scan_mat('woven cloth', 'wool_boucle', '1k', rough_min=0.85, sat=0.6, target=(0.58, 0.50, 0.38))   # undyed wool twill, same yarn as the warp (bright orange linen read as a painted board)
  cloth = bm_box(1.16, 0.012, 0.34, (0, 0, 0), bevel=0.002); M_ = Matrix.Rotation(-lean, 4, 'X')
  for v in cloth.verts: v.co = M_ @ v.co + up(0, Hb - 0.22) + Vector((0, 0.0, 0))
  parts2 = [mesh_obj(ID + '_woven', cloth, wv, parent=ROOT)]
  wb = bmesh.new(); clay = flat_mat('loom weight clay', (0.42, 0.24, 0.15), rough=0.85); wts = bmesh.new()
  for k in range(48):
    x_ = -0.56 + k * (1.12 / 47); back = k % 2; ztop = Hb - 0.39
    p0 = up(x_, ztop) + Vector((0, 0.0, 0)); p1 = Vector((x_, p0.y + (0.06 if back else -0.02), 0.3 + 0.03 * back))
    if not back: p1.y = up(x_, 0.62).y - 0.005; pm = Vector((x_, p1.y, 0.62))
    else: pm = up(x_, 0.62) + Vector((0, 0.07, 0))
    bm_merge(wb, bm_taper_leg(p0, pm, 0.003, 0.003, bevel=0.0)); bm_merge(wb, bm_taper_leg(pm, p1, 0.003, 0.003, bevel=0.0))
    if k % 4 in (0, 1):
      w = bm_lathe([(0.012, -0.03), (0.035, -0.035), (0.045, 0.0), (0.035, 0.035), (0.012, 0.03), (0.01, 0.0)], 14)
      for v in w.verts: v.co = Vector((v.co.x, v.co.z, v.co.y))
      bmesh.ops.translate(w, verts=w.verts, vec=(x_ + 0.012, p1.y, p1.z - 0.045)); bm_merge(wts, w)
  mesh_obj(ID + '_warp', wb, wool, parent=ROOT); mesh_obj(ID + '_weights', wts, clay, parent=ROOT)
  use_point('weave', (0, -0.75, 0), 'weave', facing=[0, 1], stand=True, target='heddle')
  n = content('yarn', 'ball of spun wool yarn on a stick shuttle', 'tool', ['hold', 'weave', 'spin'], ROOT, (-0.45, -0.75, 0))
  yb = bm_lathe([(0, 0), (0.035, 0.008), (0.05, 0.05), (0.035, 0.09), (0, 0.1)], 20, lambda t, z, r: r * (1 + 0.06 * math.sin(9 * t + 40 * z)))
  mesh_obj(n.name + '_ball', yb, wool, parent=n)
  n = content('sword', 'wooden weaving sword', 'tool', ['hold', 'beat', 'weave'], ROOT, (0.35, -0.65, 0), (0, 0, 0.3))
  mesh_obj(n.name + '_blade', bm_box(0.6, 0.05, 0.012, (0, 0, 0.006), bevel=0.004), sm, parent=n)
  META.update(era='II', type='loom', mass_kg=30, front=[0, -1], warp_threads=48, loom_weights=24)

elif RECIPE == 'chest_of_drawers':
  # oak chest of three drawers 0.90 x 0.46 x 0.86: drawers slide on runners, folded clothes inside; key bowl on top.
  Wd, Dp, Ht, T = 0.9, 0.46, 0.86, 0.02; parts = []
  oak = scan_mat('chest oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35); carc = flat_mat('drawer box birch', (0.33, 0.24, 0.15), rough=0.5, bump=0.25)   # owner APPROVED 13 Dec: frozen
  for (sx_, sy_, sz_, c_, g_) in ((T, Dp, Ht - 0.03, (-Wd / 2 + T / 2, 0, (Ht - 0.03) / 2), 2), (T, Dp, Ht - 0.03, (Wd / 2 - T / 2, 0, (Ht - 0.03) / 2), 2), (Wd + 0.02, Dp + 0.015, 0.03, (0, -0.0075, Ht - 0.015), 0),
                                 (Wd - 2 * T, Dp, 0.02, (0, 0, 0.07), 0), (Wd - 2 * T, 0.008, Ht - 0.1, (0, Dp / 2 - 0.004, 0.05 + (Ht - 0.1) / 2), 0), (Wd - 2 * T, 0.02, 0.06, (0, -Dp / 2 + 0.03, 0.03), 0)):
    parts.append(mesh_obj(ID + '_panel%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.0015), oak, grain=g_))
  finish_static(parts)
  dh = (Ht - 0.03 - 0.08) / 3; bw, bd = Wd - 2 * T - 0.006, Dp - 0.04
  kn = scan_mat('folded knit', 'knitted_fleece', '1k', rough_min=0.8, sat=0.8, target=(0.30, 0.34, 0.45)); tee = scan_mat('folded cotton', 'cotton_jersey', '1k', rough_min=0.8, sat=0.6, target=(0.85, 0.85, 0.82))
  for k in range(3):
    z0 = 0.08 + k * dh; dr = empty(ID + '_drawer%d' % k, (0, -Dp / 2, z0), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.36})
    mesh_obj(dr.name + '_front', bm_box(Wd - 2 * T - 0.004, 0.02, dh - 0.006, (0, -0.01, dh / 2), bevel=0.003), oak, parent=dr, grain=0)
    bh = dh - 0.05; db = bmesh.new()
    for (sx_, sy_, sz_, c_) in ((0.01, bd, bh, (-bw / 2 + 0.005, bd / 2 + 0.002, 0.012 + bh / 2)), (0.01, bd, bh, (bw / 2 - 0.005, bd / 2 + 0.002, 0.012 + bh / 2)), (bw, 0.01, bh, (0, bd - 0.003, 0.012 + bh / 2)), (bw, bd, 0.006, (0, bd / 2 + 0.002, 0.015))):
      bm_merge(db, bm_box(sx_, sy_, sz_, c_))
    mesh_obj(dr.name + '_box', db, carc, parent=dr)
    for sx in (-1, 1):
      kb = mesh_obj(dr.name + '_knob%d' % sx, bm_lathe([(0, 0), (0.01, 0), (0.014, 0.02), (0, 0.024)], 16), mat_once('knobwood', lambda: flat_mat('knob dark wood', (0.18, 0.11, 0.06), rough=0.45)), parent=dr)
      kb.rotation_euler = (math.radians(90), 0, 0); kb.location = (sx * bw / 4, -0.02, dh / 2)
    n = content('clothes%d' % k, ['folded jumpers', 'folded t-shirts', 'folded jumpers'][k], 'tool', ['hold', 'wear'], dr, (0, bd / 2, 0.018))
    for j in range(2):
      for q in range(2): mesh_obj(n.name + '_f%d%d' % (j, q), bm_box(0.3, 0.24, 0.045, (-0.17 + j * 0.34, 0, 0.0225 + q * 0.047), bevel=0.015, seg=3), tee if k == 1 else kn, parent=n)
  use_point('open_drawer0', (0, -Dp / 2 - 0.7, 1.4), 'open', target='drawer0', reach=0.5, look_at=[0, -Dp / 2 - 0.36 + 0.2, 0.1])
  use_point('open_drawer2', (0, -Dp / 2 - 0.6, 1.6), 'open', target='drawer2', reach=0.5, look_at=[0, -Dp / 2 - 0.36 + 0.2, 0.08 + 2 * dh + 0.02])
  use_point('store', (0, 0, 0.4), 'store', drawers=3); use_point('place', (0, 0, Ht), 'place', surface=[Wd - 0.04, Dp - 0.04], height=Ht)
  n = content('keybowl', 'bowl with house keys', 'tool', ['hold', 'place', 'lock'], ROOT, (0.25, -0.05, Ht))
  mesh_obj(n.name + '_bowl', bm_lathe([(0, 0), (0.05, 0), (0.09, 0.04), (0.086, 0.042), (0.048, 0.006), (0, 0.006)], 40), mat_once('ceramic', m_ceramic), parent=n)
  mesh_obj(n.name + '_keys', bm_box(0.06, 0.025, 0.004, (0.0, 0.0, 0.008), bevel=0.001), mat_once('keymetal', lambda: flat_mat('key brass metal', (0.7, 0.58, 0.35), rough=0.35, metal=1.0)), parent=n)
  c_books('books', ROOT, (-0.25, 0.0, Ht), 0.25)
  META.update(era='VI', type='chest_of_drawers', mass_kg=40, front=[0, -1])

elif RECIPE == 'coat_stand':
  # bentwood-style coat stand (era V): turned pole on four splayed feet, eight hooks; a wool coat, a scarf and a hat
  # hang on it, an umbrella leans in the ring.
  parts = []; wd = scan_mat('stand beech', 'fine_grained_wood', '1k', rough_min=0.45, sat=0.8, target=(0.30, 0.18, 0.10))
  parts.append(mesh_obj(ID + '_pole', bm_taper_leg((0, 0, 0.1), (0, 0, 1.82), 0.045, 0.04, round_=True, seg=16), wd, grain=2))
  parts.append(mesh_obj(ID + '_knob', bm_lathe([(0, 1.8), (0.03, 1.8), (0.035, 1.84), (0, 1.86)], 20), wd))
  for k in range(4):
    a_ = math.pi / 4 + k * math.pi / 2; parts.append(mesh_obj(ID + '_foot%d' % k, bm_tube([Vector((0, 0, 0.32)), Vector((0.12 * math.cos(a_), 0.12 * math.sin(a_), 0.1)), Vector((0.26 * math.cos(a_), 0.26 * math.sin(a_), 0.012))], 0.015, 10), wd))
  hooks = []
  for k in range(8):
    a_ = k * math.pi / 4; z_ = 1.72 if k % 2 == 0 else 1.6
    parts.append(mesh_obj(ID + '_hook%d' % k, bm_tube([Vector((0.02 * math.cos(a_), 0.02 * math.sin(a_), z_ - 0.05)), Vector((0.12 * math.cos(a_), 0.12 * math.sin(a_), z_ + 0.02)), Vector((0.15 * math.cos(a_), 0.15 * math.sin(a_), z_ + 0.07))], 0.009, 8), wd))
    hooks.append((0.12 * math.cos(a_), 0.12 * math.sin(a_), z_ + 0.02 - 0.012))
  parts.append(mesh_obj(ID + '_ring', bm_tube([Vector((0.11 * math.cos(t_), 0.11 * math.sin(t_), 0.5)) for t_ in np.linspace(0, 2 * math.pi, 25)], 0.008, 8, caps=False), wd))
  finish_static(parts)
  cm = scan_mat('coat wool', 'caban', '1k', rough_min=0.8, sat=0.7, target=(0.22, 0.20, 0.19))
  for k, (hx, hy, hz) in enumerate([hooks[1], hooks[5]]):
    L_ = 1.0 if k == 0 else 0.7; n = content('coat%d' % k, ['wool coat', 'rain jacket'][k], 'tool', ['hold', 'wear'], ROOT, (hx, hy, hz), (0, 0, math.atan2(hy, hx)), hangs=True)
    g = bmesh.new(); rows = []; NZ = 10
    for j in range(NZ + 1):   # hangs from its loop: narrow at the collar, full and slightly away from the pole below
      t_ = j / NZ; z = -0.01 - L_ * t_; hw = 0.05 + 0.2 * min(1, t_ * 5); th = 0.02 + 0.05 * min(1, t_ * 3)
      rows.append([g.verts.new((th * math.cos(b_) + 0.04 * t_ + 0.004 * math.sin(j + b_ * 3), hw * math.sin(b_), z)) for b_ in [2 * math.pi * i / 16 for i in range(16)]])
    for j in range(NZ):
      for i in range(16): g.faces.new((rows[j][i], rows[j][(i + 1) % 16], rows[j + 1][(i + 1) % 16], rows[j + 1][i]))
    g.faces.new(rows[-1][::-1]); g.faces.new(rows[0])
    mesh_obj(n.name + '_cloth', g, cm if k == 0 else mat_once('rainc', lambda: flat_mat('rain jacket nylon', (0.12, 0.25, 0.22), rough=0.4)), parent=n)
  hx, hy, hz = hooks[3]; n = content('hat', 'felt hat', 'tool', ['hold', 'wear'], ROOT, (hx, hy, hz), hangs=True)
  mesh_obj(n.name + '_felt', bm_lathe([(0, -0.07), (0.15, -0.075), (0.15, -0.07), (0.075, -0.065), (0.07, 0.03), (0, 0.035)], 32), mat_once('felt', lambda: flat_mat('hat felt', (0.25, 0.2, 0.15), rough=0.85)), parent=n).location = (0, 0, -0.025)
  n = content('umbrella', 'folded umbrella', 'tool', ['hold', 'open', 'shelter'], ROOT, (0.11, 0.0, 0.0))
  mesh_obj(n.name + '_canopy', bm_lathe([(0, 0.05), (0.03, 0.15), (0.03, 0.7), (0.008, 0.85), (0, 0.88)], 16), mat_once('umb', lambda: flat_mat('umbrella canopy', (0.08, 0.08, 0.1), rough=0.5)), parent=n)
  mesh_obj(n.name + '_shaft', bm_taper_leg((0, 0, 0.0), (0, 0, 0.05), 0.012, 0.012, round_=True, seg=8), mat_once('umbt', lambda: flat_mat('tip metal', (0.6, 0.6, 0.6), rough=0.3, metal=1.0)), parent=n)
  for k in range(4): use_point('hang%d' % k, hooks[2 * k], 'hang', reach=0.4)
  META.update(era='V', type='coat_stand', mass_kg=7, front=[0, -1])

elif RECIPE == 'cradle':
  # era II rocking cradle: flared split-plank sides, shaped head and foot boards, two board rockers under the ends
  # (it rocks side to side), a straw mattress, sheepskin, folded wool blanket and a small pillow.
  # 12 Dec hh11b: the first cradle read as a deep crate (rockers hidden under the box, bedding sunk out of sight).
  parts = []; wood = scan_mat('cradle planks', os.environ.get('WOOD', 'rough_wood'), '2k', rough_min=0.55, sat=0.7, target=(0.44, 0.34, 0.24))
  Lc, zb, Hc = 0.92, 0.15, 0.47; wb, wt = 0.42, 0.56; tb = 0.028   # length, floor underside, side top, width at floor / at top, board
  def slab_xz(poly, y0, t):   # board cut to an outline in x-z, t thick along y from y0
    bm = bmesh.new(); vs = [bm.verts.new((x, y0, z)) for x, z in poly]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, t, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
  def wob(bm, k=0.002):
    for v in bm.verts: v.co += k * Vector((noise.noise(v.co * 6), noise.noise(v.co * 6 + Vector((5, 0, 0))), noise.noise(v.co * 6 + Vector((0, 9, 0)))))
    return bm
  hw = lambda z: wb / 2 + (wt - wb) / 2 * (z - zb) / (Hc - zb)   # outer half width at height z
  for sy, top in ((1, 0.62), (-1, 0.53)):   # head board taller, both with a rounded crest
    poly = [(-hw(zb), zb), (hw(zb), zb), (hw(Hc), Hc)] + [(math.cos(t_) * hw(Hc), Hc + (top - Hc) * math.sin(t_)) for t_ in np.linspace(0.12, math.pi - 0.12, 15)] + [(-hw(Hc), Hc)]
    parts.append(mesh_obj(ID + '_end%d' % sy, wob(slab_xz(poly, sy * Lc / 2 - (tb if sy > 0 else 0), tb)), wood, grain=0))
  ang = math.atan2((wt - wb) / 2, Hc - zb)
  for sx in (-1, 1):
    for k, (z0, z1) in enumerate(((zb, zb + 0.165), (zb + 0.165, Hc))):   # two split planks per side, flared out
      h = z1 - z0 - 0.003; zc = (z0 + z1) / 2
      bp = bm_box(tb, Lc - 2 * tb, h, (0, 0, 0), bevel=0.004, seg=2)
      bmesh.ops.rotate(bp, verts=bp.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(sx * ang, 3, 'Y'))
      bmesh.ops.translate(bp, vec=(sx * (hw(zc) - tb / 2 / math.cos(ang)), 0, zc), verts=bp.verts)
      parts.append(mesh_obj(ID + '_side%d%d' % (sx, k), wob(bp), wood, grain=1))
  fb = bm_box(2 * (hw(zb) - tb / math.cos(ang)) - 0.002, Lc - 2 * tb - 0.004, 0.022, (0, 0, zb + 0.011), bevel=0.003, seg=2)
  parts.append(mesh_obj(ID + '_floor', wob(fb, 0.001), wood, grain=1))
  for sy in (-1, 1):   # rockers: curved boards under the ends, wider than the box so it rocks but does not tip
    xs = np.linspace(-0.37, 0.37, 19); bot = [0.008 + 0.30 * x * x for x in xs]
    topz = [zb if abs(x) < wb / 2 - 0.01 else max(b_ + 0.045, zb - (abs(x) - wb / 2 + 0.01) * 0.55) for x, b_ in zip(xs, bot)]
    poly = [(x, b_) for x, b_ in zip(xs, bot)] + [(x, t_) for x, t_ in zip(xs[::-1], topz[::-1])]
    parts.append(mesh_obj(ID + '_rocker%d' % sy, wob(slab_xz(poly, sy * (Lc / 2 - 0.12) - 0.02, 0.04), 0.0015), wood, grain=0))
  finish_static(parts)
  fl = zb + 0.022
  sack = mat_once('ticking', lambda: scan_mat('straw mattress linen', 'rough_linen', '1k', rough_min=0.85, sat=0.6, target=(0.58, 0.52, 0.40)))
  n = content('mattress', 'straw-filled mattress', 'tool', ['rest', 'lie'], ROOT, (0, 0, fl))
  mw = 2 * hw(fl + 0.07) - 2 * tb / math.cos(ang) - 0.012
  mesh_obj(n.name + '_tick', wob(bm_box(2 * (hw(fl) - tb / math.cos(ang)) - 0.012, Lc - 2 * tb - 0.012, 0.075, (0, 0, 0.0375), bevel=0.025, seg=3), 0.003), sack, parent=n)
  n = content('sheepskin', 'sheepskin lining', 'tool', ['rest', 'warm'], ROOT, (0, 0, fl + 0.075))
  mesh_obj(n.name + '_fleece', wob(bm_box(mw - 0.03, Lc - 2 * tb - 0.06, 0.035, (0, 0, 0.0175), bevel=0.014, seg=3), 0.004), mat_once('fleece', lambda: scan_mat('fleece wool', 'curly_teddy_natural', '1k', rough_min=0.9, sat=0.7, target=(0.82, 0.76, 0.64))), parent=n)
  n = content('blanket', 'small wool blanket', 'tool', ['cover', 'hold'], ROOT, (0, -0.16, fl + 0.11))
  mesh_obj(n.name + '_fold', wob(bm_box(mw - 0.05, 0.36, 0.035, (0, 0, 0.0175), bevel=0.014, seg=3), 0.004), mat_once('bwool', lambda: scan_mat('baby blanket wool', 'knitted_fleece', '1k', rough_min=0.85, sat=0.6, target=(0.55, 0.42, 0.30))), parent=n)
  n = content('pillow', 'small down pillow', 'tool', ['rest'], ROOT, (0, Lc / 2 - tb - 0.12, fl + 0.11))
  mesh_obj(n.name + '_case', wob(bm_box(0.26, 0.17, 0.05, (0, 0, 0.025), bevel=0.022, seg=4), 0.003), sack, parent=n)
  use_point('lie', (0, 0.05, fl + 0.13), 'lay_baby', length=round(Lc - 0.2, 2))
  use_point('rock', (0, -Lc / 2 - 0.35, 0.4), 'rock', target=ID, axis=[0, 1, 0], range_deg=[-8, 8])
  META.update(era='II', type='cradle', mass_kg=12, front=[0, -1], rocks=True)

elif RECIPE == 'bar_stool':
  # kitchen bar stool (era VI): oak round seat 0.36 dia at 0.75, four splayed black steel legs with a foot ring.
  parts = []; oak = scan_mat('stool oak', 'oak_veneer_01', '1k', rough_min=0.45, spec=0.35); st = flat_mat('stool black powder coat steel', (0.04, 0.04, 0.045), rough=0.45)
  sh = 0.75; parts.append(mesh_obj(ID + '_seat', bm_lathe([(0, sh - 0.035), (0.17, sh - 0.035), (0.18, sh - 0.02), (0.178, sh - 0.004), (0.15, sh + 0.0), (0, sh - 0.004)], 48), oak, grain=0))
  for k in range(4):
    a_ = math.pi / 4 + k * math.pi / 2; parts.append(mesh_obj(ID + '_leg%d' % k, bm_taper_leg((0.11 * math.cos(a_), 0.11 * math.sin(a_), sh - 0.035), (0.2 * math.cos(a_), 0.2 * math.sin(a_), 0), 0.022, 0.022, round_=True, seg=10), st))
  parts.append(mesh_obj(ID + '_ring', bm_tube([Vector((0.172 * math.cos(t_), 0.172 * math.sin(t_), 0.27)) for t_ in np.linspace(0, 2 * math.pi, 33)], 0.009, 8, caps=False), st))
  finish_static(parts); use_point('sit', (0, -0.02, sh), 'sit', seat_h=sh, facing=[0, -1], high=True, foot_rest_h=0.27)
  META.update(era='VI', type='bar_stool', mass_kg=6)

elif RECIPE == 'butter_churn':
  # era III-IV plunge churn: coopered oak staves with iron hoops, lid with a dasher through it, cream inside.
  parts = []; wood = scan_mat('churn staves', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8, target=(0.45, 0.33, 0.2)); iron = flat_mat('hoop iron black rust', (0.06, 0.055, 0.05), rough=0.7)
  NSt = 14; H_ = 0.62
  for k in range(NSt):
    a0 = 2 * math.pi * k / NSt; a1 = 2 * math.pi * (k + 1) / NSt - 0.003; st_ = bmesh.new(); rows = []
    for z in (0.0, H_):
      r_ = 0.15 - 0.03 * z / H_; ri = r_ - 0.018
      rows.append([st_.verts.new((rr * math.cos(a), rr * math.sin(a), z)) for (rr, a) in ((r_, a0), (r_, a1), (ri, a1), (ri, a0))])
    for i in range(4): st_.faces.new((rows[0][i], rows[0][(i + 1) % 4], rows[1][(i + 1) % 4], rows[1][i]))
    st_.faces.new(rows[0][::-1]); st_.faces.new(rows[1])
    parts.append(mesh_obj(ID + '_stave%d' % k, st_, wood, grain=2))
  parts.append(mesh_obj(ID + '_bottom', bm_lathe([(0, 0.02), (0.135, 0.02), (0.135, 0.045), (0, 0.045)], 32), wood))
  for z in (0.08, 0.3, 0.54):
    r_ = 0.15 - 0.03 * z / H_ + 0.003; parts.append(mesh_obj(ID + '_hoop%d' % len(parts), bm_lathe([(r_ - 0.004, z - 0.02), (r_, z - 0.02), (r_, z + 0.02), (r_ - 0.004, z + 0.02)], 40), iron))
  finish_static(parts)
  n = content('cream', 'cream for churning', 'ingredient', ['churn', 'pour', 'cook'], ROOT, (0, 0, 0.045), volume_l=6)
  mesh_obj(n.name + '_body', bm_lathe([(0, 0.0005), (0.13, 0.0005), (0.123, 0.3), (0, 0.3)], 40), mat_once('cream', lambda: flat_mat('fresh white cream liquid', (0.80, 0.77, 0.65), rough=0.3, spec=0.5)), parent=n)
  ld = empty(ID + '_lid', (0, 0, H_), ROOT, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.3, 'detach': True})
  mesh_obj(ld.name + '_disc', bm_lathe([(0.018, 0), (0.122, 0), (0.122, 0.025), (0.018, 0.025)], 32), wood, parent=ld)
  da = empty(ID + '_dasher', (0, 0, 0.36), ROOT, {'use': 'churn', 'joint': 'slide', 'axis': [0, 0, 1], 'travel_m': 0.22, 'stroke_per_min': 60})
  mesh_obj(da.name + '_handle', bm_taper_leg((0, 0, 0), (0, 0, 0.75), 0.03, 0.028, round_=True, seg=10), wood, parent=da)
  mesh_obj(da.name + '_cross', bm_box(0.2, 0.03, 0.02, (0, 0, 0.0), bevel=0.003), wood, parent=da)
  use_point('churn', (0, -0.4, 0.95), 'churn', target='dasher', facing=[0, 1])
  use_point('open', (0, -0.5, 1.3), 'open', target='lid', reach=0.5, look_at=[0, 0, 0.3])
  META.update(era='III', type='butter_churn', mass_kg=11, front=[0, -1], makes='butter from cream after ~30 min churning')

elif RECIPE == 'floor_lamp':
  # era VI floor lamp: weighted steel disc, slim pole, linen drum shade; foot switch on the cable.
  parts = []; st = flat_mat('lamp brushed steel metal', (0.6, 0.6, 0.6), rough=0.3, metal=1.0)
  shade = scan_mat('lamp shade linen', 'rough_linen', '1k', rough_min=0.8, sat=0.4, target=(0.85, 0.82, 0.74))
  parts.append(mesh_obj(ID + '_base', bm_lathe([(0, 0), (0.15, 0), (0.15, 0.015), (0.13, 0.025), (0, 0.027)], 48), st))
  parts.append(mesh_obj(ID + '_pole', bm_taper_leg((0, 0, 0.025), (0, 0, 1.42), 0.022, 0.02, round_=True, seg=12), st))
  sb = bm_lathe([(0.22, 1.3), (0.2, 1.58), (0.195, 1.58), (0.215, 1.3)], 64); parts.append(mesh_obj(ID + '_shade', sb, shade))
  parts.append(mesh_obj(ID + '_bulb', bm_lathe([(0, 1.4), (0.03, 1.42), (0.03, 1.46), (0, 1.48)], 16), flat_mat('bulb glass', (1.0, 0.95, 0.85), emit=((1.0, 0.82, 0.6), 0.0))))
  parts.append(mesh_obj(ID + '_switch', bm_box(0.06, 0.04, 0.02, (0.3, -0.1, 0.01), bevel=0.006), flat_mat('switch black', (0.03, 0.03, 0.03), rough=0.4)))
  parts.append(mesh_obj(ID + '_cable', bm_tube([Vector((0.0, 0.14, 0.012)), Vector((0.15, 0.05, 0.004)), Vector((0.3, -0.1, 0.004))], 0.004, 6), flat_mat('cable black', (0.03, 0.03, 0.03), rough=0.5)))
  finish_static(parts)
  use_point('switch', (0.3, -0.1, 0.02), 'switch', target=ID + '_light_bulb', press='foot')
  empty(ID + '_light_bulb', (0, 0, 1.44), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 1000, 'kelvin': 2700, 'emitter': ID + '_bulb', 'glow': [ID + '_shade'], 'glow_transmit': 0.3})
  META.update(era='VI', type='floor_lamp', mass_kg=6, front=[0, -1])

elif RECIPE == 'bread_oven':
  # era II-III clay dome oven 1.10 x 1.20 x 1.10 on a stone plinth: arched mouth with a wooden door, smoke hole, bread
  # baking inside, wooden peel leaning on it. Fired with wood: fire node like the hearths.
  parts = []; clay = scan_mat('oven clay', 'clay_plaster', '1k', rough_min=0.8, sat=0.7, target=(0.5, 0.36, 0.25))
  stone = scan_mat('plinth stone', 'rustic_stone_wall', '2k', rough_min=0.75, sat=0.7)
  ph = 0.55; parts.append(mesh_obj(ID + '_plinth', bm_box(1.1, 1.2, ph, (0, 0, ph / 2), bevel=0.02, seg=2), stone))
  R_ = 0.5; Hd = 0.53; Ri, Hi = R_ - 0.08, 0.45   # smooth half-ellipsoid shell (sparse profile read as a faceted hut roof)
  prof_ = [(R_ * math.cos(t_), ph + Hd * math.sin(t_)) for t_ in np.linspace(0, math.pi / 2, 14)] + [(Ri * math.cos(t_), ph + 0.02 + (Hi - 0.02) * math.sin(t_)) for t_ in np.linspace(math.pi / 2, 0, 14)]
  dm = bm_lathe(prof_, 64, lambda t, z, r: r * (1 + 0.012 * math.sin(5 * t + 13 * z)))
  bmesh.ops.delete(dm, geom=[f for f in dm.faces if f.calc_center_median().y < -0.25 and f.calc_center_median().z < ph + 0.28 and abs(f.calc_center_median().x) < 0.17], context='FACES')
  parts.append(mesh_obj(ID + '_dome', dm, clay))
  parts.append(mesh_obj(ID + '_floor', bm_box(0.84, 0.84, 0.02, (0, 0, ph + 0.01), bevel=0.003), flat_mat('oven floor brick', (0.32, 0.2, 0.14), rough=0.9)))
  finish_static(parts)
  dr = empty(ID + '_door', (-0.17, -R_ - 0.01, ph + 0.02), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'open_deg': -100, 'detach': True})
  mesh_obj(dr.name + '_board', bm_box(0.36, 0.03, 0.26, (0.18, -0.015, 0.13), bevel=0.005), scan_mat('door planks', 'rough_wood', '1k', rough_min=0.6, sat=0.7, target=(0.35, 0.26, 0.18)), parent=dr)
  flame = flat_mat('fire flame', (1.0, 0.45, 0.12), emit=((1.0, 0.45, 0.12), 6.0)); fb = bmesh.new()
  for k in range(4):
    t = bm_lathe([(0, 0), (0.03, 0.0), (0.02, 0.06), (0, 0.12)], 10); bmesh.ops.translate(t, verts=t.verts, vec=(-0.2 + k * 0.13, 0.2, ph + 0.02)); bm_merge(fb, t)
  mesh_obj(ID + '_fire_stream', fb, flame, parent=ROOT)
  empty(ID + '_light_fire', (0, 0.15, ph + 0.15), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 900, 'kelvin': 1900, 'emitter': ID + '_fire_stream', 'fire': True, 'heat_w': 8000, 'bake_c': 230, 'note': 'fire burns 1-2 h, ashes raked out, bread baked on the hot floor'})
  use_point('light', (-0.2, 0.2, ph + 0.05), 'switch', target=ID + '_light_fire', press='strike')
  use_point('open_door', (0, -R_ - 0.7, 1.4), 'open', target='door', reach=0.6, look_at=[0, -0.1, ph + 0.05])
  use_point('bake', (0, -R_ - 0.5, 0), 'bake', facing=[0, 1])
  for k, x in enumerate((-0.12, 0.14)):
    n = content('loaf%d' % k, 'round loaf baking', 'food', ['bake', 'cut', 'eat'], ROOT, (x, -0.05 + 0.12 * k, ph + 0.02))
    mesh_obj(n.name + '_crust', bm_lathe([(0, 0), (0.08, 0), (0.09, 0.02), (0.075, 0.06), (0.03, 0.085), (0, 0.088)], 32, lambda t, z, r: r * (1 + 0.03 * math.sin(5 * t))), mat_once('crust', lambda: flat_mat('bread crust', (0.30, 0.15, 0.05), rough=0.75)), parent=n)
  n = content('peel', 'wooden bread peel', 'tool', ['hold', 'bake', 'lift'], ROOT, (0.45, -0.68, 0.0))
  pb = bm_box(0.26, 0.012, 0.3, (0, 0, 0.15), bevel=0.004); hb = bm_taper_leg((0, 0, 0.3), (0, 0, 1.1), 0.03, 0.028, round_=True, seg=8); bm_merge(pb, hb)
  M_ = Matrix.Rotation(math.radians(-16), 4, 'X')
  for v in pb.verts: v.co = M_ @ v.co
  zmin = min(v.co.z for v in pb.verts)
  for v in pb.verts: v.co.z -= zmin
  mesh_obj(n.name + '_wood', pb, mat_once('board', lambda: scan_mat('board beech', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8)), parent=n)
  META.update(era='II', type='bread_oven', mass_kg=1800, front=[0, -1], built_in=True, outdoor_ok=True)

elif RECIPE in ('coffee_table', 'tv_unit'):
  # era VI living room (buildings thread 11 Dec): coffee_table 1.10 x 0.60 x 0.45 oiled oak, magazine shelf under the
  # top, mugs on it; tv_unit 1.60 x 0.42 x 0.50 low media console: two hinged doors at the ends, open middle bay with a
  # media player, cable hole at the back, top carries the TV (place point with height).
  oak = scan_mat('oak oiled', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.35); parts = []
  if RECIPE == 'coffee_table':
    Wd, Dp, Ht = 1.1, 0.6, 0.45
    parts.append(mesh_obj(ID + '_top', bm_box(Wd, Dp, 0.03, (0, 0, Ht - 0.015), bevel=0.004), oak, grain=0))
    parts.append(mesh_obj(ID + '_shelf', bm_box(Wd - 0.12, Dp - 0.1, 0.018, (0, 0, 0.12), bevel=0.002), oak, grain=0))
    for sx in (-1, 1):
      for sy in (-1, 1): parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_taper_leg((sx * (Wd / 2 - 0.05), sy * (Dp / 2 - 0.05), Ht - 0.03), (sx * (Wd / 2 - 0.06), sy * (Dp / 2 - 0.06), 0), 0.04, 0.028, bevel=0.003), oak, grain=2))
    finish_static(parts)
    use_point('place', (0, 0, Ht), 'place', surface=[Wd - 0.04, Dp - 0.04], height=Ht)
    c_books('books', ROOT, (-0.15, 0.02, 0.129), 0.5)
    n = content('magazines', 'stack of magazines', 'tool', ['hold', 'read'], ROOT, (0.3, -0.02, 0.129), (0, 0, 0.12))
    for k in range(4):
      pg = mesh_obj(n.name + '_m%d' % k, bm_box(0.21, 0.28, 0.006, (0, 0, 0.003 + k * 0.006), bevel=0.0008), mat_once('mag%d' % k, lambda k=k: flat_mat('magazine cover gloss print %d' % k, [(0.75, 0.2, 0.15), (0.2, 0.35, 0.55), (0.9, 0.85, 0.75), (0.25, 0.45, 0.3)][k], rough=0.35, spec=0.45)), parent=n)
      pg.rotation_euler = (0, 0, rnd.uniform(-0.12, 0.12))
    c_cup('mug0', ROOT, (-0.25, 0.08, Ht), (0, 0, 2.2), liquid='tea', level=0.76); c_cup('mug1', ROOT, (-0.1, 0.14, Ht), (0, 0, 0.7), liquid='tea', level=0.38)   # one just poured, one half drunk
    META.update(era='VI', type='coffee_table', mass_kg=18, front=[0, -1])
  else:
    Wd, Dp, Ht, T = 1.6, 0.42, 0.5, 0.019; carc = flat_mat('console inside board', (0.30, 0.22, 0.15), rough=0.5, bump=0.25)
    parts.append(mesh_obj(ID + '_top', bm_box(Wd, Dp, 0.025, (0, 0, Ht - 0.0125), bevel=0.003), oak, grain=0))
    parts.append(mesh_obj(ID + '_bottom', bm_box(Wd - 2 * T, Dp - 0.01, T, (0, 0.0, 0.1 + T / 2), bevel=0.0015), oak, grain=0))
    for x_ in (-Wd / 2 + T / 2, Wd / 2 - T / 2, -0.25, 0.25): parts.append(mesh_obj(ID + '_side%d' % len(parts), bm_box(T, Dp - 0.01, Ht - 0.125, (x_, 0.0, 0.1 + (Ht - 0.125) / 2), bevel=0.0015), oak, grain=2))
    bk = bm_box(Wd - 0.01, 0.006, Ht - 0.13, (0, Dp / 2 - 0.008, 0.1 + (Ht - 0.13) / 2)); bk.normal_update()
    parts.append(mesh_obj(ID + '_back', bk, carc))
    parts.append(mesh_obj(ID + '_grommet', bm_lathe([(0.03, -0.004), (0.035, -0.004), (0.035, 0.004), (0.03, 0.004)], 24), flat_mat('grommet black', (0.03, 0.03, 0.03), rough=0.5))); parts[-1].rotation_euler = (math.radians(90), 0, 0); parts[-1].location = (0, Dp / 2 - 0.008, 0.38)
    parts.append(mesh_obj(ID + '_mid', bm_box(0.5 - T, Dp - 0.03, T, (0, 0.0, 0.29), bevel=0.0015), oak, grain=0))
    st = flat_mat('feet black powder coat steel', (0.04, 0.04, 0.045), rough=0.45)
    for sx in (-1, 1):
      for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx, sy), bm_taper_leg((sx * (Wd / 2 - 0.08), sy * (Dp / 2 - 0.06), 0.1), (sx * (Wd / 2 - 0.08), sy * (Dp / 2 - 0.06), 0), 0.03, 0.022, bevel=0.003), st))
    finish_static(parts)
    for side in (-1, 1):   # doors over the end bays, hinged at the outer edge
      dw = Wd / 2 - 0.25 - 0.004; h = empty(ID + '_door_%s' % ('l' if side < 0 else 'r'), (side * Wd / 2, -Dp / 2 - 0.001, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 100 * side, 'mass_kg': 3})
      mesh_obj(h.name + '_slab', bm_box(dw, T, Ht - 0.13, (-side * dw / 2, -T / 2, 0.1 + (Ht - 0.13) / 2 + 0.002), bevel=0.002), oak, parent=h, grain=2)
      mesh_obj(h.name + '_pull', bm_box(0.012, 0.012, 0.12, (-side * (dw - 0.03), -T - 0.006, 0.36), bevel=0.003), st, parent=h)
      c_books('books_%s' % ('l' if side < 0 else 'r'), ROOT, (side * (Wd / 2 - 0.27), 0.03, 0.1 + T), 0.4)
    n = content('player', 'media player box', 'device', ['switch', 'play'], ROOT, (0, 0.0, 0.1 + T), power_w=12)
    mesh_obj(n.name + '_box', bm_box(0.3, 0.22, 0.05, (0, 0, 0.025), bevel=0.006, seg=3), mat_once('mbox', lambda: flat_mat('player black plastic', (0.05, 0.05, 0.055), rough=0.35)), parent=n)
    mesh_obj(n.name + '_led', bm_box(0.008, 0.002, 0.004, (0.11, -0.111, 0.03)), mat_once('mled', lambda: flat_mat('player led emissive', (0.1, 0.4, 0.2), emit=((0.2, 1.0, 0.4), 0.0))), parent=n)
    c_use(n, 'switch', (0.11, -0.112, 0.03))
    use_point('place', (0, 0, Ht), 'place', surface=[Wd - 0.04, Dp - 0.04], height=Ht, holds='tv')
    use_point('open_door_l', (-0.55, -Dp / 2 - 0.5, 0.9), 'open', target='door_l', reach=0.6, look_at=[-0.52, 0.0, 0.22]); use_point('open_door_r', (0.55, -Dp / 2 - 0.5, 0.9), 'open', target='door_r', reach=0.6, look_at=[0.52, 0.0, 0.22])
    use_point('store', (0, 0, 0.3), 'store', volume_l=round((Wd - 0.1) * (Dp - 0.04) * 0.36 * 1000))
    META.update(era='VI', type='tv_unit', mass_kg=35, front=[0, -1])

elif RECIPE in ('rug', 'hide_rug'):
  # rug: 2.00 x 1.40 flat-woven wool rug, original stepped-diamond design (labels.py rug_weave), knotted warp fringe on
  # the short ends, lies flat with a slightly lifted corner. hide_rug (era I): a hair-on hide laid on the floor.
  parts = []
  if RECIPE == 'rug':
    Lr, Wr, th = 2.0, 1.4, 0.008; nx, ny = 50, 35; bm = bmesh.new(); vs = {}
    for i in range(nx + 1):
      for j in range(ny + 1):
        x = -Lr / 2 + Lr * i / nx; y = -Wr / 2 + Wr * j / ny; z = th + 0.0015 * noise.noise(Vector((x * 3, y * 3, SEED)))
        if i == nx and j == 0: z += 0.012   # a corner turned up a little
        vs[i, j] = bm.verts.new((x, y, max(th * 0.8, z)))
    for i in range(nx):
      for j in range(ny): bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
    planar_uv(bm, Lr, Wr, 0.5, 0.5); bm.normal_update(); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=th * 0.8)
    rugm = label_mat('rug wool weave', 'rug_weave', rough=0.9, spec=0.2)
    parts.append(mesh_obj(ID + '_weave', bm, rugm, uv=False))
    fr = bmesh.new()
    for sx in (-1, 1):
      for k in range(70):
        y = -Wr / 2 + 0.02 + (Wr - 0.04) * k / 69; L_ = 0.07 + 0.008 * noise.noise(Vector((y * 20, sx, 0)))
        bm_merge(fr, bm_tube([Vector((sx * (Lr / 2 - 0.005), y, 0.004)), Vector((sx * (Lr / 2 + L_ * 0.5), y + 0.004 * noise.noise(Vector((y * 31, 1, sx))), 0.0022)), Vector((sx * (Lr / 2 + L_), y + 0.008 * noise.noise(Vector((y * 17, 2, sx))), 0.0022))], 0.0018, 6))
    parts.append(mesh_obj(ID + '_fringe', fr, flat_mat('fringe cotton warp', (0.72, 0.68, 0.58), rough=0.85)))
    finish_static(parts)
    use_point('walk', (0, 0, th), 'walk', surface=[Lr, Wr]); use_point('sit', (0.4, 0, th), 'sit', seat_h=0.0, floor=True)
    META.update(era='IV', type='rug', mass_kg=6, front=[0, -1])
  else:
    hr = scan_mat('hair-on hide', 'curly_teddy_natural', '2k', rough_min=0.75, sat=0.7, target=(0.40, 0.30, 0.20))
    ph_ = [rnd.uniform(0, 6.28) for _ in range(4)]; LOB = [a0 + rnd.uniform(-0.1, 0.1) for a0 in (0.7, 2.44, -0.7, -2.44)]
    def lim_(t):
      v = 0.86 + 0.06 * math.sin(3 * t + ph_[0]) + 0.03 * math.sin(7 * t + ph_[1]) + 0.006 * math.sin(17 * t + ph_[2])
      for a0 in LOB: v += 0.22 * math.exp(-((math.remainder(t - a0, 2 * math.pi)) / 0.2) ** 2)
      for a0 in (0.0, math.pi): v += 0.12 * math.exp(-((math.remainder(t - a0, 2 * math.pi)) / 0.16) ** 2)
      return v
    lx, ly, th = 1.7, 1.2, 0.012; NA, NR = 144, 20; bm = bmesh.new(); cen = bm.verts.new((0, 0, th)); rings = []
    for k in range(1, NR + 1):
      rf = k / NR; row = []
      for m in range(NA):
        t = 2 * math.pi * m / NA; lm = lim_(t) * (1 + (0.012 * math.sin(41 * t + ph_[3]) if k == NR else 0))
        x, y = rf * lm * math.cos(t) * lx / 2, rf * lm * math.sin(t) * ly / 2 / 1.05
        row.append(bm.verts.new((x, y, th * (1 - 0.5 * rf ** 6) + 0.002 * noise.noise(Vector((x * 5, y * 5, SEED))))))
      rings.append(row)
    for m in range(NA): bm.faces.new((cen, rings[0][m], rings[0][(m + 1) % NA]))
    for k in range(NR - 1):
      for m in range(NA): bm.faces.new((rings[k][m], rings[k + 1][m], rings[k + 1][(m + 1) % NA], rings[k][(m + 1) % NA]))
    bm.normal_update(); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.004)
    parts.append(mesh_obj(ID + '_hide', bm, hr)); finish_static(parts)
    use_point('walk', (0, 0, th), 'walk', surface=[lx * 0.8, ly * 0.8]); use_point('sit', (0.2, 0, th), 'sit', seat_h=0.0, floor=True)
    META.update(era='I', type='hide_rug', mass_kg=5, front=[0, -1])

elif RECIPE in ('wall_picture', 'wall_mirror'):
  # wall_picture: an ORIGINAL oil landscape (labels.py) on canvas in a moulded oak frame, 0.84 x 0.64; wall_mirror: a
  # 0.60 x 0.90 mirror in a painted frame. Both HANG on a wall: the back is the plane y = 0 (the wall), the root is the
  # nail/hook point; tw mount='wall' with the hang height of the picture centre. Glass/mirror is the real reflective face.
  parts = []
  if RECIPE == 'wall_picture':
    # 14 Dec: a framed landscape PHOTO print (slim black frame, white mount): the painted canvas read as a render in rooms
    Wf, Hf, fw, dp = 0.70, 0.56, 0.022, 0.028; frm = flat_mat('frame black satin lacquer wood', (0.025, 0.024, 0.023), rough=0.4, spec=0.45, bump=0.15)
  else:
    Wf, Hf, fw, dp = 0.60, 0.90, 0.045, 0.03; frm = flat_mat('frame white paint', (0.75, 0.74, 0.70), rough=0.4, spec=0.45, bump=0.25)
  zc = -0.06 - Hf / 2   # nail 6 cm above the top edge... the hook sits behind the frame, so the frame centre is below it
  for (sx_, sz_, c_) in ((Wf, fw, (0, -dp / 2, zc + Hf / 2 - fw / 2)), (Wf, fw, (0, -dp / 2, zc - Hf / 2 + fw / 2)), (fw, Hf - 2 * fw, (-Wf / 2 + fw / 2, -dp / 2, zc)), (fw, Hf - 2 * fw, (Wf / 2 - fw / 2, -dp / 2, zc))):
    parts.append(mesh_obj(ID + '_frame%d' % len(parts), bm_box(sx_, dp, sz_, c_, bevel=0.006, seg=3), frm, grain=0 if sx_ > sz_ else 2))
  iw, ih = Wf - 2 * fw + 0.01, Hf - 2 * fw + 0.01
  if RECIPE == 'wall_picture':
    pw, ph = 0.46, 0.345; mt = mat_once('mount', lambda: flat_mat('mount board paper', (0.80, 0.79, 0.76), rough=0.8, spec=0.3, bump=0.1))
    parts.append(mesh_obj(ID + '_backing', bm_box(iw, 0.012, ih, (0, -0.007, zc)), flat_mat('backing board', (0.35, 0.28, 0.2), rough=0.8)))
    mx, mz = (iw - pw) / 2, (ih - ph) / 2
    for (sx_, sz_, c_) in ((iw, mz, (0, -0.016, zc + ih / 2 - mz / 2)), (iw, mz, (0, -0.016, zc - ih / 2 + mz / 2)), (mx, ph, (-iw / 2 + mx / 2, -0.016, zc)), (mx, ph, (iw / 2 - mx / 2, -0.016, zc))):
      parts.append(mesh_obj(ID + '_mount%d' % len(parts), bm_box(sx_, 0.003, sz_, c_, bevel=0.0008), mt))
    cv = bm_box(pw + 0.004, 0.001, ph + 0.004, (0, -0.0135, zc)); uvl = cv.loops.layers.uv.verify()
    for f in cv.faces:
      for l in f.loops: l[uvl].uv = ((l.vert.co.x + pw / 2) / pw, (l.vert.co.z - zc + ph / 2) / ph)
    parts.append(mesh_obj(ID + '_canvas', cv, label_mat('photo print paper satin', 'photo_landscape', rough=0.35, spec=0.45), uv=False))
    use_point('look', (0, -1.6, zc), 'look', look_at=[0, -0.02, zc])
    META.update(era='V', type='wall_picture', mass_kg=3)
  else:
    parts.append(mesh_obj(ID + '_glass', bm_box(iw, 0.006, ih, (0, -0.012, zc)), flat_mat('mirror silvered glass metal', (0.92, 0.92, 0.92), rough=0.02, metal=1.0)))
    parts.append(mesh_obj(ID + '_backing', bm_box(iw, 0.008, ih, (0, -0.004, zc)), flat_mat('mirror backing board', (0.4, 0.33, 0.25), rough=0.7)))
    use_point('look', (0, -0.8, zc + 0.1), 'look', look_at=[0, -0.02, zc], reflect=True)
    META.update(era='VI', type='wall_mirror', mass_kg=7)
  finish_static(parts)
  parts.append(mesh_obj(ID + '_wire', bm_tube([Vector((-Wf / 2 + 0.08, -0.004, zc + Hf / 2 - 0.12)), Vector((0, -0.004, zc + Hf / 2 - 0.035)), Vector((Wf / 2 - 0.08, -0.004, zc + Hf / 2 - 0.12))], 0.0012, 6), flat_mat('hanging wire steel metal', (0.6, 0.6, 0.6), rough=0.3, metal=1.0)))
  parts[-1].parent = ROOT
  META.update(front=[0, -1], mount='wall', hang_h=1.5 - zc, wall_plane_y=0.0)

elif RECIPE == 'low_table':
  # era I-II low eating table: one split, adzed plank on two short log stubs, 1.00 x 0.50 x 0.34; people kneel or sit on
  # the floor/hides around it. Carved wooden bowl of berries and a horn cup on it.
  wood = scan_mat('low table plank', os.environ.get('WOOD', 'rough_wood'), '2k', rough_min=0.55, sat=0.7, target=(0.44, 0.34, 0.24))
  bark = scan_mat('stub bark', 'bark_brown_01', '1k', rough_min=0.6, sat=0.55, tint=(0.80, 0.78, 0.78)); parts = []
  Lt, Wt, Ht, Tt = 1.0, 0.5, 0.34, 0.06
  tp = bm_box(Lt, Wt, Tt, (0, 0, Ht - Tt / 2), bevel=0.008, seg=2)
  for v in tp.verts:
    if v.co.z < Ht - 0.01: v.co.z += 0.012 * (abs(v.co.y) / (Wt / 2)) ** 2   # split log: rounded underside
    v.co += 0.003 * Vector((noise.noise(v.co * 6), noise.noise(v.co * 6 + Vector((3, 0, 0))), 0))
  parts.append(mesh_obj(ID + '_top', tp, wood, grain=0))
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_stub%d' % sx, bm_lathe([(0, 0), (0.1, 0), (0.105, 0.02), (0.1, Ht - Tt - 0.01), (0.095, Ht - Tt), (0, Ht - Tt)], 20, lambda t, z, r: r * (1 + 0.05 * math.sin(3 * t + sx) + 0.02 * math.sin(7 * t))), bark))
    parts[-1].location = (sx * (Lt / 2 - 0.16), 0, 0)
  finish_static(parts)
  use_point('place', (0, 0, Ht), 'place', surface=[Lt - 0.06, Wt - 0.04], height=Ht)
  for sy in (-1, 1): use_point('eat_%s' % ('front' if sy < 0 else 'back'), (0, sy * (Wt / 2 + 0.35), 0), 'eat', facing=[0, -sy], seats=2, kneel=True)
  n = content('bowl', 'carved wooden bowl of berries', 'tool', ['hold', 'eat_from'], ROOT, (-0.18, 0.0, Ht))
  mesh_obj(n.name + '_wood', bm_lathe([(0, 0), (0.05, 0), (0.09, 0.03), (0.1, 0.06), (0.092, 0.06), (0.08, 0.032), (0.045, 0.012), (0, 0.012)], 32), wood, parent=n)
  c_berries('berries', n, (0, 0, 0), R=0.07, zfun=lambda rr: 0.012 + 0.6 * max(0, rr - 0.04))
  n = content('cup', 'horn cup of water', 'drink', ['hold', 'open', 'drink', 'pour'], ROOT, (0.22, 0.08, Ht), liquid='water', volume_l=0.25, close='none (open cup)')
  mesh_obj(n.name + '_horn', bm_lathe([(0, 0), (0.03, 0), (0.035, 0.09), (0.031, 0.09), (0.027, 0.008), (0, 0.008)], 24), mat_once('horn', lambda: flat_mat('horn', (0.32, 0.24, 0.16), rough=0.35, spec=0.45)), parent=n)
  mesh_obj(n.name + '_water', bm_lathe([(0, 0.0085), (0.0272, 0.0085), (0.03, 0.07), (0, 0.07)], 24), mat_once('water', m_water), parent=n)
  c_water_skin('water_skin', ROOT, (Lt / 2 + 0.27, 0.06, 0.0), (0, 0, math.radians(200)), litres=4.0)   # filled at the stream, laid by the table to drink from
  META.update(era='I', type='low_table', mass_kg=22, front=[0, -1])
elif RECIPE in ('microwave', 'dishwasher'):
  # era VI kitchen appliances, original designs. One-mesh hollow shells (outer box open at the front + inward liner):
  # separate shell/liner objects read as a closed solid with everything inside it (world_rules 11 Dec).
  enamel = flat_mat('body enamel', (0.86, 0.86, 0.85), rough=0.3, spec=0.5, bump=0.25); liner = flat_mat('cavity liner enamel', (0.80, 0.80, 0.78), rough=0.35, spec=0.45, bump=0.25)
  steel = brushed_mat('front brushed steel metal'); dark = flat_mat('panel black glass', (0.03, 0.03, 0.035), rough=0.15, spec=0.5)
  lamp = flat_mat('display emissive', (0.05, 0.08, 0.06), rough=0.3, emit=((0.3, 1.0, 0.5), 0.0)); parts = []
  def shell(Wd, Dp, z0, z1, cx0, cx1, cz0, cz1, back_t=0.03, front_y=None):
    """outer box (x -Wd/2..Wd/2, y -Dp/2..Dp/2, z z0..z1) open at the front over the cavity, liner inside (x cx0..cx1, z cz0..cz1),
    front frame closing the rest of the front face; returns one bmesh"""
    y0 = -Dp / 2; bm = bm_box(Wd, Dp, z1 - z0, (0, 0, (z0 + z1) / 2), bevel=0.008, seg=3); bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y < -0.99 and f.calc_center_median().y < y0 + 0.001], context='FACES')
    ln = bm_box(cx1 - cx0, Dp - back_t - 0.001, cz1 - cz0, ((cx0 + cx1) / 2, y0 + 0.001 + (Dp - back_t - 0.001) / 2, (cz0 + cz1) / 2), bevel=0.006, seg=2); ln.normal_update()
    bmesh.ops.delete(ln, geom=[f for f in ln.faces if f.normal.y < -0.99 and f.calc_center_median().y < y0 + 0.01], context='FACES'); bmesh.ops.reverse_faces(ln, faces=ln.faces[:])
    bm_merge(bm, ln)
    for (xa, xb, za, zb) in ((-Wd / 2 + 0.002, Wd / 2 - 0.002, z0 + 0.002, cz0), (-Wd / 2 + 0.002, Wd / 2 - 0.002, cz1, z1 - 0.002), (-Wd / 2 + 0.002, cx0, cz0, cz1), (cx1, Wd / 2 - 0.002, cz0, cz1)):
      if xb - xa > 0.001 and zb - za > 0.001: bm_merge(bm, bm_box(xb - xa, 0.002, zb - za, ((xa + xb) / 2, y0 + 0.001, (za + zb) / 2)))
    return bm
  if RECIPE == 'microwave':
    # countertop microwave 0.48 x 0.37 x 0.28: left-hinged door with a dark window, control column on the right (dial,
    # display), glass turntable, lamp; a bowl of soup on the turntable.
    Wd, Dp, Ht = 0.48, 0.37, 0.28; y0 = -Dp / 2; cx0, cx1, cz0, cz1 = -Wd / 2 + 0.025, Wd / 2 - 0.135, 0.035, Ht - 0.03
    parts.append(mesh_obj(ID + '_body', shell(Wd, Dp, 0.008, Ht, cx0, cx1, cz0, cz1), enamel, mats=[enamel]))
    for sx in (-1, 1):
      for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx, sy), bm_lathe([(0, 0), (0.012, 0), (0.012, 0.009), (0, 0.009)], 12), dark)); parts[-1].location = (sx * (Wd / 2 - 0.04), sy * (Dp / 2 - 0.04), 0)
    parts.append(mesh_obj(ID + '_panel', bm_box(0.125, 0.006, Ht - 0.02, (Wd / 2 - 0.0675, y0 - 0.003, Ht / 2 + 0.004), bevel=0.003), dark))
    parts.append(mesh_obj(ID + '_display', bm_box(0.07, 0.002, 0.022, (Wd / 2 - 0.0675, y0 - 0.0065, Ht - 0.05)), lamp))
    parts.append(mesh_obj(ID + '_lamp', bm_box(0.04, 0.03, 0.004, ((cx0 + cx1) / 2 + 0.08, 0.05, cz1 - 0.003)), flat_mat('lamp cover emissive', (0.9, 0.9, 0.85), emit=((1.0, 0.95, 0.8), 0.0))))
    finish_static(parts)
    tt = empty(ID + '_turntable', ((cx0 + cx1) / 2, 0.0, cz0), ROOT, {'use': 'turn', 'joint': 'rotate', 'axis': [0, 0, 1], 'range_deg': [0, 360], 'on_by': 'use_switch'})
    mesh_obj(ID + '_turntable_hub', bm_lathe([(0, 0), (0.03, 0), (0.03, 0.012), (0, 0.012)], 16), dark, parent=tt)
    mesh_obj(ID + '_turntable_glass', bm_lathe([(0, 0.012), (0.125, 0.012), (0.13, 0.02), (0.126, 0.022), (0.12, 0.017), (0, 0.017)], 48), flat_mat('turntable glass', (0.9, 0.95, 0.93), rough=0.04, transmission=1.0), parent=tt)
    dial = empty(ID + '_dial', (Wd / 2 - 0.0675, y0 - 0.006, 0.12), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 300], 'target': ID + '_light_cavity', 'programs': ['defrost', 'low', 'medium', 'high', 'grill']})
    dm = bm_lathe([(0, 0), (0.024, 0), (0.024, 0.02), (0.02, 0.024), (0, 0.024)], 32)
    for v in dm.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
    mesh_obj(ID + '_dial_knob', dm, steel, parent=dial)
    for k in range(3):
      b_ = mesh_obj(ID + '_button%d' % k, bm_box(0.03, 0.006, 0.014, (0, 0, 0), bevel=0.003), steel); b_.parent = ROOT; b_.location = (Wd / 2 - 0.0675, y0 - 0.008, 0.19 + k * 0.022)
    empty(ID + '_light_cavity', ((cx0 + cx1) / 2 + 0.08, 0.05, cz1 - 0.01), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 25, 'kelvin': 3000, 'emitter': ID + '_lamp'})
    dw = cx1 - (-Wd / 2) + 0.012; door = empty(ID + '_door', (-Wd / 2 + 0.002, y0 - 0.002, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -100, 'mass_kg': 1.5, 'latch': 'push button'})
    fr = bmesh.new()
    for (xa, xb, za, zb) in ((0, dw, 0.012, 0.05), (0, dw, Ht - 0.04, Ht - 0.002), (0, 0.06, 0.05, Ht - 0.04), (dw - 0.04, dw, 0.05, Ht - 0.04)):
      bm_merge(fr, bm_box(xb - xa, 0.022, zb - za, ((xa + xb) / 2, -0.011, (za + zb) / 2), bevel=0.003))
    mesh_obj(ID + '_door_frame', fr, enamel, parent=door)
    mesh_obj(ID + '_door_window', bm_box(dw - 0.1, 0.006, Ht - 0.09, (0.06 + (dw - 0.1) / 2, -0.012, Ht / 2 + 0.005)), flat_mat('door window tinted glass', (0.06, 0.06, 0.065), rough=0.05, spec=0.5, transmission=0.55), parent=door)
    mesh_obj(ID + '_door_handle', bm_box(0.018, 0.022, Ht - 0.1, (dw - 0.02, -0.033, Ht / 2), bevel=0.006, seg=3), steel, parent=door)
    use_point('switch', (Wd / 2 - 0.0675, y0 - 0.05, 0.12), 'switch', target=ID + '_dial', press='turn')
    use_point('open_door', (0, y0 - 0.45, 0.35), 'open', target='door', reach=0.6, look_at=[(cx0 + cx1) / 2, 0.0, 0.1])
    use_point('heat', ((cx0 + cx1) / 2, y0 - 0.3, 0.3), 'heat', program_by='use_switch', power_w=800)
    use_point('store', ((cx0 + cx1) / 2, 0.0, 0.12), 'store', volume_l=round((cx1 - cx0) * (Dp - 0.03) * (cz1 - cz0) * 1000))
    n = content('soup', 'bowl of soup', 'food', ['heat', 'cook', 'stir', 'eat'], tt, (0.0, 0.0, 0.017))
    mesh_obj(n.name + '_bowl', bm_lathe([(0, 0), (0.035, 0), (0.06, 0.03), (0.07, 0.06), (0.066, 0.06), (0.056, 0.032), (0.032, 0.006), (0, 0.006)], 40), mat_once('ceramic', m_ceramic), parent=n)
    mesh_obj(n.name + '_soup', bm_lathe([(0, 0.0065), (0.0315, 0.0065), (0.055, 0.03), (0.06, 0.045), (0, 0.045)], 40), mat_once('soup', lambda: flat_mat('tomato soup liquid', (0.40, 0.09, 0.03), rough=0.35, spec=0.45)), parent=n)
    META.update(era='VI', type='microwave', mass_kg=13, power_w=1150, front=[0, -1])
  else:
    # freestanding dishwasher 0.60 x 0.58 x 0.82: one-piece tub, drop-down door hinged at the bottom, two sliding wire
    # racks (plates upright in tines below, glasses upside down above), cutlery basket, controls on the door top edge.
    Wd, Dp, Ht = 0.60, 0.58, 0.82; y0 = -Dp / 2; zk = 0.09; cx0, cx1, cz0, cz1 = -Wd / 2 + 0.03, Wd / 2 - 0.03, zk + 0.03, Ht - 0.04
    parts.append(mesh_obj(ID + '_tub', shell(Wd, Dp, zk, Ht, cx0, cx1, cz0, cz1), liner))
    parts.append(mesh_obj(ID + '_top', bm_box(Wd, Dp, 0.02, (0, 0, Ht + 0.01), bevel=0.003), enamel))
    parts.append(mesh_obj(ID + '_kick', bm_box(Wd - 0.02, 0.02, zk - 0.01, (0, y0 + 0.04, zk / 2), bevel=0.002), dark))
    for sx in (-1, 1):
      for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx, sy), bm_lathe([(0, 0), (0.018, 0), (0.018, 0.006), (0.008, 0.008), (0.008, zk + 0.001), (0, zk + 0.001)], 12), dark)); parts[-1].location = (sx * (Wd / 2 - 0.05), sy * (Dp / 2 - 0.06), 0)
    wire = flat_mat('rack plastic coated wire', (0.55, 0.57, 0.6), rough=0.35, spec=0.45)
    for k, zr in enumerate((cz0 + 0.03, cz0 + 0.33)):   # rack rails on the tub walls
      for sx in (-1, 1): parts.append(mesh_obj(ID + '_rail%d%d' % (k, sx), bm_box(0.012, Dp - 0.08, 0.012, (sx * (cx1 - 0.006), 0.0, zr - 0.012), bevel=0.002), wire))
    finish_static(parts)
    rw, rd = cx1 - cx0 - 0.03, Dp - 0.1
    def rack(k, zr, tines):
      rk = empty(ID + '_rack%d' % k, (0, 0.0, zr), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.42})
      b = bmesh.new(); R = 0.0022
      for i in range(13): x = -rw / 2 + rw * i / 12; bm_merge(b, bm_tube([Vector((x, -rd / 2, 0)), Vector((x, rd / 2, 0))], R, 6))
      for j in range(11): y = -rd / 2 + rd * j / 10; bm_merge(b, bm_tube([Vector((-rw / 2, y, 0.0)), Vector((rw / 2, y, 0.0))], R, 6))   # woven floor: both wire sets at one height
      for (a, c) in (((-rw / 2, -rd / 2), (rw / 2, -rd / 2)), ((-rw / 2, rd / 2), (rw / 2, rd / 2)), ((-rw / 2, -rd / 2), (-rw / 2, rd / 2)), ((rw / 2, -rd / 2), (rw / 2, rd / 2))):
        for zz in (0.0045, 0.09): bm_merge(b, bm_tube([Vector((a[0], a[1], zz)), Vector((c[0], c[1], zz))], 0.003, 6))
      for (x, y) in ((-rw / 2, -rd / 2), (rw / 2, -rd / 2), (-rw / 2, rd / 2), (rw / 2, rd / 2)): bm_merge(b, bm_tube([Vector((x, y, 0.0045)), Vector((x, y, 0.09))], 0.003, 6))
      for ty in tines:
        for i in range(9): x = -rw / 2 + 0.03 + (rw - 0.06) * i / 8; bm_merge(b, bm_tube([Vector((x - 0.012, ty, 0.007)), Vector((x - 0.012, ty, 0.07))], 0.002, 6))
      mesh_obj(ID + '_rack%d_wire' % k, b, wire, parent=rk); return rk
    PY = [-rd / 2 + 0.06 + k * 0.06 for k in range(7)]
    r0 = rack(0, cz0 + 0.03, PY); r1 = rack(1, cz0 + 0.33, [])
    for k, y in enumerate(PY[:6]):
      n = content('plate%d' % k, 'clean dinner plate', 'tool', ['hold', 'place', 'eat'], r0, (0.0, y + 0.03, 0.0022 + 0.135), (math.radians(90), 0, 0), support='wire')   # rim bottom on the middle floor wire
      mesh_obj(n.name + '_plate', bm_lathe([(0, 0.0), (0.08, 0.0), (0.085, 0.006), (0.1, 0.008), (0.135, 0.02), (0.133, 0.022), (0.098, 0.011), (0.08, 0.009), (0, 0.009)], 64), mat_once('ceramic', m_ceramic), parent=n)
    gl = mat_once('jar', lambda: flat_mat('jar glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0))
    for k in range(6):
      n = content('glass%d' % k, 'clean drinking glass', 'tool', ['hold', 'drink', 'pour'], r1, (-0.16 + (k % 3) * 0.16, -0.1 + (k // 3) * 0.16, 0.0022 + 0.11), (math.pi, 0, 0), support='wire')
      mesh_obj(n.name + '_glass', bm_lathe([(0, 0.004), (0.03, 0.0), (0.032, 0.002), (0.036, 0.11), (0.0335, 0.11), (0.0295, 0.006), (0, 0.007)], 40), gl, parent=n)
    n = content('cutlery', 'cutlery basket', 'tool', ['hold', 'eat'], r0, (-rw / 2 + 0.08, rd / 2 - 0.09, 0.0022), support='wire')
    bk = bmesh.new()
    for x in (-0.06, 0.06):
      for y in (-0.05, 0.05): bm_merge(bk, bm_tube([Vector((x, y, 0.0)), Vector((x, y, 0.12))], 0.002, 6))
    for zz in (0.002, 0.06, 0.12): bm_merge(bk, bm_tube([Vector((-0.06, -0.05, zz)), Vector((0.06, -0.05, zz)), Vector((0.06, 0.05, zz)), Vector((-0.06, 0.05, zz)), Vector((-0.06, -0.05, zz))], 0.002, 6))
    bm_merge(bk, bm_box(0.12, 0.1, 0.003, (0, 0, 0.0035)))
    mesh_obj(n.name + '_basket', bk, wire, parent=n)
    cs = mat_once('cutl', lambda: flat_mat('cutlery steel metal', (0.8, 0.8, 0.82), rough=0.2, metal=1.0))
    for k in range(7): mesh_obj(n.name + '_c%d' % k, bm_taper_leg((-0.045 + k * 0.015, -0.02 + 0.006 * (k % 3), 0.0055), (-0.045 + k * 0.015 + 0.004, -0.02 + 0.006 * (k % 3), 0.2), 0.008, 0.016 if k % 2 else 0.006, bevel=0.001), cs, parent=n)
    door = empty(ID + '_door', (0, y0 - 0.002, zk), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': 90, 'mass_kg': 8})
    dh = Ht - zk - 0.002
    mesh_obj(ID + '_door_panel', bm_box(Wd - 0.004, 0.035, dh, (0, -0.0175, dh / 2), bevel=0.006, seg=3), steel, parent=door)
    mesh_obj(ID + '_door_inner', bm_box(Wd - 0.08, 0.01, dh - 0.08, (0, 0.003, dh / 2), bevel=0.004), liner, parent=door)
    mesh_obj(ID + '_door_handle', bm_box(0.3, 0.012, 0.03, (0, -0.041, dh - 0.07), bevel=0.005, seg=3), dark, parent=door)
    mesh_obj(ID + '_door_display', bm_box(0.08, 0.002, 0.016, (0.18, -0.0355, dh - 0.03)), lamp, parent=door)
    empty(ID + '_light_display', (0.18, y0 - 0.04, Ht - 0.03), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 2, 'kelvin': 6500, 'emitter': ID + '_door_display'})
    sw = empty(ID + '_button', (0.25, -0.039, dh - 0.03), door, {'use': 'switch', 'joint': 'press', 'target': ID + '_light_display', 'programs': ['eco 50', 'auto', 'intensive 70', 'quick 35', 'rinse']})
    mesh_obj(ID + '_button_cap', bm_box(0.014, 0.004, 0.014, (0, 0, 0), bevel=0.003), dark, parent=sw)
    use_point('switch', (0.25, y0 - 0.06, Ht - 0.03), 'switch', target=ID + '_button', press='push')
    use_point('open_door', (0, y0 - 0.6, 1.0), 'open', target='door', reach=0.6, look_at=[0.0, 0.0, cz0 + 0.12])
    use_point('pull_lower_rack', (0, y0 - 0.6, 0.9), 'open', target='rack0', reach=0.7, look_at=[0.0, -0.3, cz0 + 0.06])
    use_point('pull_upper_rack', (0, y0 - 0.6, 1.0), 'open', target='rack1', reach=0.7, look_at=[0.0, -0.3, cz0 + 0.36])
    use_point('wash', (0, y0 - 0.4, 0.6), 'wash', program_by='use_switch', water_l=10)
    use_point('load', (0, 0.0, 0.4), 'store', volume_l=round((cx1 - cx0) * (Dp - 0.03) * (cz1 - cz0) * 1000), holds='12 place settings')
    n = content('tablets', 'box of dishwasher tablets', 'tool', ['open', 'hold', 'wash'], ROOT, (Wd / 2 - 0.1, 0.05, Ht + 0.02))
    mesh_obj(n.name + '_box', bm_box(0.12, 0.08, 0.1, (0, 0, 0.05), bevel=0.002), mat_once('tabbox', lambda: flat_mat('tablet box card', (0.2, 0.5, 0.35), rough=0.5)), parent=n)
    META.update(era='VI', type='dishwasher', mass_kg=45, power_w=1900, front=[0, -1])
elif RECIPE == 'laundry_hamper':
  # era V-VI woven laundry hamper 0.50 x 0.36 x 0.60: willow-weave walls with a real wall thickness (hollow), bound
  # rim, hinged lid, worn clothes heaped inside.
  parts = []; wk = label_mat('hamper wicker weave', 'wicker_weave', rough=0.7, spec=0.3); wk['tile'] = 0.15   # ~1 cm strands, as real willow work
  rimm = scan_mat('rim cane binding', 'fine_grained_wood', '1k', rough_min=0.55, sat=0.8, target=(0.50, 0.38, 0.22))
  Wd, Dp, Ht, t_ = 0.50, 0.36, 0.60, 0.012
  def tbox(w, d, h, z0):
    b = bm_box(w, d, h, (0, 0, z0 + h / 2), bevel=0.01, seg=2)
    for v in b.verts: f_ = 1 - 0.06 * (1 - (v.co.z - z0) / h); v.co.x *= f_; v.co.y *= f_   # tapers a little toward the base
    b.normal_update(); bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z > 0.9 and f.calc_center_median().z > z0 + h - 0.005], context='FACES'); return b
  sh = tbox(Wd, Dp, Ht - 0.01, 0.01); inn = tbox(Wd - 2 * t_, Dp - 2 * t_, Ht - 0.01 - t_, 0.01 + t_); bmesh.ops.reverse_faces(inn, faces=inn.faces[:]); bm_merge(sh, inn)
  parts.append(mesh_obj(ID + '_body', sh, wk))
  rb_ = bmesh.new()   # bound rim: four cane strips over the wall top
  for (sx_, sy_, c_) in ((Wd + 0.008, t_ + 0.012, (0, -(Dp / 2 - t_ / 2), Ht - 0.01)), (Wd + 0.008, t_ + 0.012, (0, Dp / 2 - t_ / 2, Ht - 0.01)), (t_ + 0.012, Dp - t_, (-(Wd / 2 - t_ / 2), 0, Ht - 0.01)), (t_ + 0.012, Dp - t_, (Wd / 2 - t_ / 2, 0, Ht - 0.01))):
    bm_merge(rb_, bm_box(sx_, sy_, 0.02, c_, bevel=0.006, seg=2))
  parts.append(mesh_obj(ID + '_rim', rb_, rimm))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx, sy), bm_box(0.04, 0.04, 0.012, (sx * (Wd / 2 - 0.05), sy * (Dp / 2 - 0.05), 0.006), bevel=0.004), rimm))
  finish_static(parts)
  ld = empty(ID + '_lid', (0, Dp / 2 + 0.008, Ht), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': -100, 'mass_kg': 0.6})   # pin just behind the rim so the lid clears it
  mesh_obj(ld.name + '_top', bm_box(Wd + 0.01, Dp + 0.01, 0.025, (0, -(Dp + 0.01) / 2, 0.0125), bevel=0.01, seg=3), wk, parent=ld)
  kn_ = mesh_obj(ld.name + '_knob', bm_lathe([(0, 0), (0.015, 0), (0.018, 0.015), (0, 0.022)], 16), rimm, parent=ld); kn_.location = (0, -Dp + 0.04, 0.025)
  use_point('open', (0, -Dp / 2 - 0.45, 1.0), 'open', target='lid', reach=0.5, look_at=[0, 0, 0.3])
  use_point('store', (0, 0, 0.3), 'store', volume_l=round((Wd - 2 * t_) * (Dp - 2 * t_) * (Ht - 0.03) * 1000 * 0.94), holds='laundry')
  use_point('carry', (0, 0, Ht), 'carry', grip='two_hands', mass_full_kg=7)
  n = content('laundry', 'worn clothes to wash', 'tool', ['hold', 'wash', 'wear'], ROOT, (0, 0, 0.01 + t_))
  for k in range(4):   # crumpled garments: subdivided slabs pushed around by noise, heaped
    w_, d_ = rnd.uniform(0.25, 0.36), rnd.uniform(0.18, 0.26); z_ = k * 0.04
    g_ = bm_box(w_, d_, 0.035, (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.03, 0.03), z_ + 0.0175), bevel=0.012, seg=2)
    bmesh.ops.subdivide_edges(g_, edges=g_.edges[:], cuts=3, use_grid_fill=True)
    for v in g_.verts:
      v.co += Vector((0, 0, 0.012 * noise.noise(v.co * 9 + Vector((k, 0, 0)))))
      v.co.z = max(v.co.z, 0.0006 + (0 if k == 0 else 0.0)); v.co.x = max(-(Wd / 2 - t_ - 0.03), min(Wd / 2 - t_ - 0.03, v.co.x)); v.co.y = max(-(Dp / 2 - t_ - 0.03), min(Dp / 2 - t_ - 0.03, v.co.y))
    if k == 0:
      for v in g_.verts: v.co.z = max(v.co.z, 0.0)
    mesh_obj(n.name + '_g%d' % k, g_, scan_mat('laundry %d' % k, ('cotton_jersey', 'denim_fabric', 'terry_cloth', 'stretch_poplin')[k], '1k', rough_min=0.8, sat=0.7, target=((0.75, 0.2, 0.18), (0.2, 0.28, 0.45), (0.85, 0.85, 0.82), (0.3, 0.5, 0.35))[k]), parent=n)
  META.update(era='VI', type='laundry_hamper', mass_kg=2.5, front=[0, -1])

elif RECIPE == 'spinning_wheel':
  # era III treadle spinning wheel, double drive (original Turnwater design, Saxony family): a two-rail bench on three
  # turned legs, a 12-spoke drive wheel on an iron crank axle, the flyer assembly on a mother-of-all at the far end.
  # 15 Dec (Duet, batch 3 joints): rebuilt as a working mechanism, every joint swept in household/use_check.py 'drive':
  #  - the flyer turns on an axis PARALLEL to the wheel axle (it turned across it before, so no band could drive it),
  #    with its whorls in the wheel's plane: one cord, two loops (wheel groove A -> flyer whorl, groove B -> bobbin whorl)
  #  - shafts ride in bored bearings (leather in the maidens, wood rings on the uprights); before, the axle and the
  #    flyer shaft ran straight through solid posts
  #  - treadle hinged on a bar between the front legs, footman with an eye on the crank pin and an eye on the treadle
  #    pin; treadle angle solved from the crank angle (closed loop), baked as the glTF clip 'spin' (one wheel turn)
  # Axes: x along the bench, -y = the spinner's side (orifice points at them), z up.
  parts = []; wood = scan_mat('wheel wood', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8, target=(0.42, 0.29, 0.17))
  iron = flat_mat('crank iron black rust', (0.08, 0.075, 0.07), rough=0.6, metal=0.0)
  leather = flat_mat('bearing leather dark hide', (0.16, 0.10, 0.06), rough=0.75, spec=0.3)
  wool = scan_mat('wool roving fleece', 'curly_teddy_natural', '1k', rough_min=0.85, sat=0.5, target=(0.82, 0.78, 0.68)); yarnm = scan_mat('spun yarn', 'wool_boucle', '1k', rough_min=0.85, sat=0.5, target=(0.75, 0.70, 0.60))
  zb = 0.40; WX = 0.2; WZ = 0.66; RW = 0.27; NSPOKE = 12             # bench underside, axle centre, rim radius
  FX, FZ = -0.36, 0.61                                                # flyer axis (along y)
  GA, GB = 0.009, -0.009                                              # band planes: A flyer whorl, B bobbin whorl
  RC = 0.05; YC = 0.137                                               # crank throw; footman plane
  HY, HZ = -0.2215, 0.06                                              # treadle hinge line (along x)
  Y_ = Vector((0, 1, 0)); X_ = Vector((1, 0, 0))
  def bm_rev(c, ax, loop, seg=24):
    """closed solid of revolution: loop [(a along ax from c, r), ...] traced round once (bores, grooves, flanges)"""
    bm = bmesh.new(); q = Vector(ax).to_track_quat('Z', 'Y'); c = Vector(c)
    rows = [[bm.verts.new(c + q @ Vector((math.cos(2 * math.pi * k / seg) * r, math.sin(2 * math.pi * k / seg) * r, a))) for k in range(seg)] for a, r in loop]
    for j in range(len(rows)):
      a_, b_ = rows[j], rows[(j + 1) % len(rows)]
      for k in range(seg): bm.faces.new((a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
  def bushing(c, ax, r_in, r_out, L, ch=0.0015):   # a bored bearing / eye: a short tube with chamfered ends
    h = L / 2
    return bm_rev(c, ax, [(-h, r_in), (-h, r_out - ch), (-h + ch, r_out), (h - ch, r_out), (h, r_out - ch), (h, r_in)], 20)
  def vgroove(a0, a1, r_top, depth, r_in, ch=0.0012):   # whorl / rim with one V groove between a0 and a1
    m = (a0 + a1) / 2; w = (a1 - a0) / 2
    return [(a0, r_in), (a0, r_top - ch), (a0 + ch, r_top), (m - w * 0.75, r_top), (m, r_top - depth), (m + w * 0.75, r_top), (a1 - ch, r_top), (a1, r_top - ch), (a1, r_in)]
  # ---- bench, legs, treadle bar
  for sy in (-1, 1): parts.append(mesh_obj(ID + '_rail%d' % sy, bm_box(0.92, 0.04, 0.04, (0, sy * 0.06, zb + 0.02), bevel=0.006), wood, grain=0))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_end%d' % sx, bm_box(0.04, 0.08, 0.04, (sx * 0.44, 0, zb + 0.02), bevel=0.006), wood, grain=1))
  def tprof(d0, d1, beads=(0.07, 0.86)):   # turned leg/upright: bead, cove, long belly, bead, short neck
    P = [(0.0, d0), (beads[0] - 0.03, d0 * 1.02), (beads[0], d0 * 1.22), (beads[0] + 0.04, d0 * 0.86), (0.3, d0 * 0.98), (0.55, (d0 + d1) * 0.54),
         (beads[1] - 0.06, d1 * 0.9), (beads[1], d1 * 1.24), (beads[1] + 0.04, d1 * 0.86), (1.0, d1)]
    return cr_profile(P, 3)
  LEGS = (((-0.42, -0.06, zb), (-0.52, -0.25, 0.0)), ((0.42, -0.06, zb), (0.52, -0.25, 0.0)), ((-0.02, 0.06, zb), (-0.06, 0.28, 0.0)))
  for k, (a, b) in enumerate(LEGS): parts.append(mesh_obj(ID + '_leg%d' % k, bm_turned(a, b, tprof(0.036, 0.028), 16), wood, grain=2))
  def on_leg(k, z):
    a, b = Vector(LEGS[k][0]), Vector(LEGS[k][1]); return a + (b - a) * ((a.z - z) / (a.z - b.z))
  la, lb = on_leg(0, HZ), on_leg(1, HZ)
  parts.append(mesh_obj(ID + '_treadle_bar', bm_turned((la.x + 0.012, HY, HZ), (lb.x - 0.012, HY, HZ), cr_profile([(0.0, 0.026), (0.08, 0.028), (0.5, 0.025), (0.92, 0.028), (1.0, 0.026)], 3), 16), wood, grain=2))
  # ---- wheel uprights with bored bearing rings and turned caps
  for sy in (-1, 1):
    parts.append(mesh_obj(ID + '_upright%d' % sy, bm_turned((WX, sy * 0.06, zb + 0.04), (WX, sy * 0.06, WZ - 0.021), tprof(0.034, 0.03, (0.1, 0.8)), 16), wood, grain=2))
    parts.append(mesh_obj(ID + '_bearing%d' % sy, bushing((WX, sy * 0.06, WZ), Y_, 0.0098, 0.025, 0.03), wood))
    parts.append(mesh_obj(ID + '_upcap%d' % sy, bm_turned((WX, sy * 0.06, WZ + 0.022), (WX, sy * 0.06, WZ + 0.075), cr_profile([(0.0, 0.03), (0.15, 0.036), (0.35, 0.024), (0.7, 0.03), (0.9, 0.02), (1.0, 0.004)], 3), 16), wood, grain=2))
  # ---- mother-of-all, maidens with leather bearings, tension knob
  FY0, FY1 = -0.145, 0.04   # front (orifice) maiden, rear maiden
  parts.append(mesh_obj(ID + '_mother', bm_box(0.06, 0.25, 0.04, (FX, -0.055, zb + 0.06), bevel=0.006), wood, grain=1))
  for nm_, my in (('maidenA', FY0), ('maidenB', FY1)):
    parts.append(mesh_obj(ID + '_' + nm_, bm_turned((FX, my, zb + 0.08), (FX, my, FZ - 0.02), cr_profile([(0.0, 0.036), (0.1, 0.042), (0.2, 0.028), (0.6, 0.032), (0.9, 0.03), (1.0, 0.032)], 3), 16), wood, grain=2))
    parts.append(mesh_obj(ID + '_' + nm_ + '_top', bm_turned((FX, my, FZ + 0.02), (FX, my, 0.735), cr_profile([(0.0, 0.032), (0.2, 0.03), (0.45, 0.038), (0.6, 0.026), (0.8, 0.03), (0.92, 0.02), (1.0, 0.004)], 3), 16), wood, grain=2))
    parts.append(mesh_obj(ID + '_' + nm_ + '_leather', bushing((FX, my, FZ), Y_, 0.0103 if my < 0 else 0.0068, 0.021, 0.03), leather))
  parts.append(mesh_obj(ID + '_tension_knob', bm_turned((-0.457, 0, zb + 0.02), (-0.525, 0, zb + 0.02), cr_profile([(0.0, 0.012), (0.3, 0.012), (0.36, 0.036), (0.55, 0.046), (0.8, 0.04), (0.93, 0.03), (1.0, 0.012)], 3), 20), wood, grain=0))
  # ---- distaff in the rear rail
  DX, DY = -0.2, 0.06
  dst = bm_turned((DX, DY, zb + 0.04), (DX, DY, 1.05), cr_profile([(0.0, 0.03), (0.03, 0.034), (0.06, 0.02), (0.33, 0.018), (0.36, 0.024), (0.39, 0.016), (0.9, 0.014), (0.94, 0.022), (0.98, 0.014), (1.0, 0.004)], 3), 12); parts.append(mesh_obj(ID + '_distaff', dst, wood, grain=2))
  finish_static(parts)
  # ---- drive wheel: double-grooved rim, flanged hub, 12 turned spokes, iron crank axle
  wh = empty(ID + '_wheel', (WX, 0, WZ), ROOT, {'use': 'spin', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 360], 'driven_by': 'treadle'})
  RL = [(-0.017, RW - 0.032), (-0.017, RW - 0.004), (-0.0155, RW)] + vgroove(-0.0155, -0.0025, RW, 0.009, RW)[2:-2] + [(-0.0025, RW), (0.0, RW - 0.0012), (0.0025, RW)] + vgroove(0.0025, 0.0155, RW, 0.009, RW)[2:-2] + [(0.0155, RW), (0.017, RW - 0.004), (0.017, RW - 0.032)]
  mesh_obj(ID + '_wheel_rim', bm_rev((0, 0, 0), Y_, RL, 96), wood, parent=wh, grain=None)
  mesh_obj(ID + '_wheel_hub', bm_turned((0, -0.036, 0), (0, 0.036, 0), cr_profile([(0.0, 0.044), (0.1, 0.066), (0.2, 0.06), (0.36, 0.086), (0.5, 0.092), (0.64, 0.086), (0.8, 0.06), (0.9, 0.066), (1.0, 0.044)], 3), 24), wood, parent=wh)
  SP = cr_profile([(0.0, 0.016), (0.06, 0.023), (0.11, 0.014), (0.3, 0.018), (0.55, 0.023), (0.78, 0.017), (0.87, 0.021), (0.93, 0.013), (1.0, 0.012)], 3)
  for k in range(NSPOKE):
    a = 2 * math.pi * (k + 0.5) / NSPOKE; mesh_obj(ID + '_wheel_spoke%d' % k, bm_turned((0.04 * math.cos(a), 0, 0.04 * math.sin(a)), ((RW - 0.026) * math.cos(a), 0, (RW - 0.026) * math.sin(a)), SP, 12), wood, parent=wh)
  mesh_obj(ID + '_wheel_axle', bm_turned((0, -0.084, 0), (0, 0.126, 0), [(0.0, 0.016), (1.0, 0.016)], 16), iron, parent=wh)
  mesh_obj(ID + '_wheel_axle_nut', bushing((0, -0.083, 0), Y_, 0.004, 0.012, 0.008), iron, parent=wh)
  mesh_obj(ID + '_wheel_crank', bm_box(0.018, 0.008, RC + 0.018, (0, 0.122, -RC / 2), bevel=0.003), iron, parent=wh)
  mesh_obj(ID + '_wheel_crank_pin', bm_turned((0, 0.118, -RC), (0, 0.1495, -RC), [(0.0, 0.008), (0.88, 0.008), (0.885, 0.017), (1.0, 0.017)], 16), iron, parent=wh)
  # ---- flyer (orifice, turned crossbar, two arms with hooks, shaft, flyer whorl) and bobbin (own whorl, yarn)
  fl = empty(ID + '_flyer', (FX, 0, FZ), ROOT, {'use': 'spin', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 360], 'driven_by': 'wheel'})
  mesh_obj(ID + '_flyer_shaft', bm_turned((0, -0.118, 0), (0, 0.068, 0), [(0.0, 0.01), (0.95, 0.01), (0.96, 0.016), (1.0, 0.016)], 12), iron, parent=fl)
  mesh_obj(ID + '_flyer_orifice', bm_rev((0, -0.118, 0), Y_, [(0.004, 0.004), (0.004, 0.0085), (-0.046, 0.0085), (-0.052, 0.0105), (-0.059, 0.0125), (-0.061, 0.011), (-0.061, 0.004)], 16), iron, parent=fl)
  mesh_obj(ID + '_flyer_bar', bm_turned((-0.064, -0.113, 0), (0.064, -0.113, 0), cr_profile([(0.0, 0.012), (0.12, 0.015), (0.3, 0.012), (0.45, 0.018), (0.5, 0.02), (0.55, 0.018), (0.7, 0.012), (0.88, 0.015), (1.0, 0.012)], 3), 12), wood, parent=fl)
  AP = cr_profile([(0.0, 0.014), (0.1, 0.012), (0.6, 0.011), (0.85, 0.009), (0.9, 0.012), (0.96, 0.008), (1.0, 0.003)], 3)
  for sx in (-1, 1): mesh_obj(ID + '_flyer_arm%d' % sx, bm_turned((sx * 0.054, -0.113, 0), (sx * 0.054, -0.028, 0), AP, 12), wood, parent=fl)
  hk = bmesh.new()
  for j in range(7):   # bent wire hooks on the +x arm, the yarn is moved along them to fill the bobbin evenly
    y_ = -0.093 + j * 0.0095; hp = [Vector((0.0585 + 0.0085 * math.sin(math.pi * 0.85 * t), y_ + 0.003 * (1 - math.cos(math.pi * 0.85 * t)), 0.0)) for t in np.linspace(0, 1, 7)]
    bm_merge(hk, bm_tube(hp, 0.0011, 6))
  mesh_obj(ID + '_flyer_hooks', hk, iron, parent=fl)
  mesh_obj(ID + '_flyer_whorl', bm_rev((0, 0, 0), Y_, vgroove(0.002, 0.016, 0.038, 0.007, 0.0045), 32), wood, parent=fl)
  # leader: yarn out of the orifice, along the bar's front, out along the arm to the 3rd hook, then toward the bobbin
  ldr = [Vector((0, -0.30, -0.004)), Vector((0, -0.2, 0)), Vector((0, -0.126, 0)), Vector((0.012, -0.1245, 0)), Vector((0.05, -0.1245, 0)), Vector((0.0625, -0.117, 0)), Vector((0.0625, -0.09, 0)), Vector((0.0625, -0.075, 0)), Vector((0.05, -0.072, 0)), Vector((0.037, -0.071, 0))]
  mesh_obj(ID + '_flyer_leader', bm_tube(ldr, 0.0011, 6), yarnm, parent=fl)
  bb_ = empty(ID + '_bobbin', (FX, 0, FZ), ROOT, {'use': 'spin', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 360], 'driven_by': 'wheel'})
  BL_ = [(-0.101, 0.0068), (-0.101, 0.038), (-0.0995, 0.041), (-0.0965, 0.041), (-0.096, 0.038), (-0.095, 0.012), (-0.031, 0.012), (-0.030, 0.038), (-0.0295, 0.041), (-0.0255, 0.041), (-0.025, 0.038), (-0.024, 0.012), (-0.018, 0.012)] + vgroove(-0.016, -0.002, 0.030, 0.007, 0.012)[1:-1] + [(-0.002, 0.0068)]
  mesh_obj(ID + '_bobbin_spool', bm_rev((0, 0, 0), Y_, BL_, 32), wood, parent=bb_)
  n = content('yarn', 'spun wool yarn on the bobbin', 'tool', ['hold', 'knit', 'weave'], bb_, (0, 0, 0), threaded=True)
  YL = [(-0.0935, 0.0121)] + [(-0.0935 + 0.062 * t, 0.0121 + 0.0175 * math.sin(math.pi * t) ** 0.6 + 0.004 * t * (1 - t)) for t in np.linspace(0.04, 0.96, 14)] + [(-0.0315, 0.0121)]
  def yr(t, z, r): return r * (1 + 0.025 * noise.noise(Vector((math.cos(t) * 3, math.sin(t) * 3, z * 90))) * (1 if r > 0.0125 else 0))
  ybm = bm_rev((0, 0, 0), Y_, YL, 40)
  for v in ybm.verts:   # cross-wound lumps, never past the flanges
    rr = math.hypot(v.co.x, v.co.z)
    if rr > 0.0125: f_ = 1 + 0.03 * noise.noise(Vector((v.co.x * 60, v.co.y * 140, v.co.z * 60))); v.co.x *= f_; v.co.z *= f_
  mesh_obj(n.name + '_wound', ybm, yarnm, parent=n)
  # ---- treadle: a paddle hinged on the bar by two leather-lined knuckles, iron pin at the tail for the footman
  tr = empty(ID + '_treadle', (0, HY, HZ), ROOT, {'use': 'press', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'drives': 'wheel', 'press': 'foot'})
  TY0, TY1 = 0.0265, YC - HY + 0.018            # board from just behind the bar to past the footman pin (node-local y)
  tb = bmesh.new(); outline = [(-0.12, TY0), (0.24, TY0), (0.24, TY1), (0.16, TY1)]; th_ = 0.022
  vs_ = [[tb.verts.new((x_, y_, z_)) for x_, y_ in outline] for z_ in (-th_ / 2, th_ / 2)]
  tb.faces.new(vs_[1]); tb.faces.new(vs_[0][::-1])
  for k in range(4): tb.faces.new((vs_[0][k], vs_[0][(k + 1) % 4], vs_[1][(k + 1) % 4], vs_[1][k]))
  bmesh.ops.bevel(tb, geom=tb.edges[:], offset=0.005, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
  mesh_obj(ID + '_treadle_board', tb, wood, parent=tr, grain=1)
  for kx in (-0.06, 0.18):
    mesh_obj(ID + '_treadle_knuckle%d' % int((kx + 1) * 100), bushing((kx, 0, 0), X_, 0.0155, 0.025, 0.04), leather, parent=tr)
    mesh_obj(ID + '_treadle_strap%d' % int((kx + 1) * 100), bm_box(0.04, 0.012, 0.006, (kx, 0.024, 0.0), bevel=0.002), leather, parent=tr)
  ZP = th_ / 2 + 0.016                          # footman pin height above the board centre
  for cx in (WX - 0.017, WX + 0.017): mesh_obj(ID + '_treadle_cheek%d' % int(cx * 1000), bm_box(0.006, 0.02, ZP + 0.008 - th_ / 2, (cx, YC - HY, th_ / 2 + (ZP + 0.008 - th_ / 2) / 2), bevel=0.0015), iron, parent=tr)
  mesh_obj(ID + '_treadle_pin', bm_turned((WX - 0.02, YC - HY, ZP), (WX + 0.02, YC - HY, ZP), [(0.0, 0.007), (1.0, 0.007)], 12), iron, parent=tr)
  # ---- footman: turned rod, eye on the treadle pin (axis x), eye on the crank pin (axis y)
  T0 = Vector((WX, YC, HZ + ZP)); P0 = Vector((WX, YC, WZ - RC)); FL_ = (P0 - T0).length
  fm = empty(ID + '_footman', T0, ROOT, {'joint': 'follow', 'between': ['treadle_pin', 'wheel_crank_pin'], 'length_m': round(FL_, 4)})
  mesh_obj(ID + '_footman_eye_lo', bushing((0, 0, 0), X_, 0.0052, 0.011, 0.016), iron, parent=fm)
  mesh_obj(ID + '_footman_eye_hi', bushing((0, 0, FL_), Y_, 0.0052, 0.011, 0.010), iron, parent=fm)
  mesh_obj(ID + '_footman_rod', bm_turned((0, 0, 0.0105), (0, 0, FL_ - 0.0105), cr_profile([(0.0, 0.01), (0.05, 0.014), (0.1, 0.011), (0.5, 0.013), (0.9, 0.011), (0.95, 0.014), (1.0, 0.01)], 3), 12), wood, parent=fm)
  # ---- drive band: one cord, two loops, each riding a wheel groove and a whorl groove (open-belt tangents)
  def band_loop(yp, r1, r2):
    c1 = Vector((WX, WZ)); c2 = Vector((FX, FZ)); d = c2 - c1; D = d.length; u = d / D; p = Vector((-u.y, u.x)); s = (r1 - r2) / D; cs = math.sqrt(1 - s * s)
    mp, mm = u * s + p * cs, u * s - p * cs
    def arc(c, r, m0, m1, via, n):
      a0, a1, av = math.atan2(m0.y, m0.x), math.atan2(m1.y, m1.x), math.atan2(via.y, via.x)
      sw = (a1 - a0) % (2 * math.pi); inside = ((av - a0) % (2 * math.pi)) < sw
      if not inside: sw -= 2 * math.pi
      return [c + Vector((math.cos(a0 + sw * t), math.sin(a0 + sw * t))) * r for t in np.linspace(0, 1, n)]
    pts2 = arc(c1, r1, mp, mm, -u, 64) + arc(c2, r2, mm, mp, u, 24)
    pts3 = [Vector((q.x, yp, q.y)) for q in pts2]; pts3.append(pts3[0]); return pts3
  rA, rB, rW = 0.0348, 0.0268, RW - 0.0042          # cord centre radii in the V grooves (about 0.5 mm off both flanks)
  bd = bmesh.new(); bm_merge(bd, bm_tube(band_loop(GA, rW, rA), 0.0018, 8, caps=False)); bm_merge(bd, bm_tube(band_loop(GB, rW, rB), 0.0018, 8, caps=False))
  parts2 = mesh_obj(ID + '_band', bd, flat_mat('drive band cotton cord', (0.85, 0.82, 0.74), rough=0.8)); parts2.parent = ROOT
  RATIO_F, RATIO_B = round(rW / rA, 3), round(rW / rB, 3)
  for o_, r_ in ((fl, RATIO_F), (bb_, RATIO_B)):
    t_ = json.loads(o_['tw']); t_['ratio'] = r_; o_['tw'] = json.dumps(t_)
  t_ = json.loads(wh['tw']); t_.update(ratio_flyer=RATIO_F, ratio_bobbin=RATIO_B); wh['tw'] = json.dumps(t_)
  # ---- the drive, solved: wheel angle -> crank pin -> treadle angle (|pin - treadle pin| = footman length)
  def rot_about(c, ax, ang): return Matrix.Translation(c) @ Matrix.Rotation(ang, 4, ax) @ Matrix.Translation(-c)
  HP = Vector((0, HY, HZ))
  def drive(th):
    P = rot_about(Vector((WX, 0, WZ)), Y_, th) @ P0
    f = lambda a: (P - rot_about(HP, X_, math.radians(a)) @ T0).length - FL_
    a0, a1 = -3.0, 30.0; f0 = f(a0)
    for _ in range(60):
      m = (a0 + a1) / 2; fm_ = f(m)
      if (f0 > 0) == (fm_ > 0): a0, f0 = m, fm_
      else: a1 = m
    ph = math.radians((a0 + a1) / 2); T = rot_about(HP, X_, ph) @ T0
    return ph, T, P
  phs = [math.degrees(drive(math.radians(a))[0]) for a in range(0, 360, 2)]
  # clip 'spin': one wheel turn in 36 frames (1.5 s at 24 fps); the game can also drive it from tw (ratios, mechanism)
  sc.render.fps = 24; NFR = 36
  for o_ in (wh, fl, bb_, tr): o_.rotation_mode = 'XYZ'
  fm.rotation_mode = 'QUATERNION'
  for i in range(NFR + 1):
    th = 2 * math.pi * i / NFR; ph, T, P = drive(th)
    wh.rotation_euler = (0, th, 0); wh.keyframe_insert('rotation_euler', frame=i)
    fl.rotation_euler = (0, th * RATIO_F, 0); fl.keyframe_insert('rotation_euler', frame=i)
    bb_.rotation_euler = (0, th * RATIO_B, 0); bb_.keyframe_insert('rotation_euler', frame=i)
    tr.rotation_euler = (ph, 0, 0); tr.keyframe_insert('rotation_euler', frame=i)
    fm.location = T; fm.keyframe_insert('location', frame=i)
    fm.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((P - T).normalized()); fm.keyframe_insert('rotation_quaternion', frame=i)
  for o_ in (wh, fl, bb_, tr, fm):
    for fc in o_.animation_data.action.fcurves if hasattr(o_.animation_data.action, 'fcurves') else []:
      for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
  sc.frame_start, sc.frame_end = 0, NFR; sc.frame_set(0)
  for o_ in (wh, fl, bb_, tr): o_.rotation_euler = (0, 0, 0)
  fm.location = T0; fm.rotation_quaternion = (1, 0, 0, 0)
  EXPORT_KW = dict(export_animation_mode='ACTIVE_ACTIONS')   # the five keyed nodes export as ONE glTF animation
  nw = content('wool', 'combed wool on the distaff', 'tool', ['spin', 'hold'], ROOT, (DX, DY, 0.78), threaded=True)
  # combed fleece dressed loosely on the distaff: lumpy multi-octave puffs that twist round the staff, a few loose
  # locks hanging, and a linen ribbon criss-crossed down it to hold the fibre on
  def wr(t, z, r):
    tw = t + z * 9.0
    return r * max(0.55, 1 + 0.5 * noise.noise(Vector((math.cos(tw) * 1.6, math.sin(tw) * 1.6, z * 6))) + 0.2 * noise.noise(Vector((math.cos(tw) * 5, math.sin(tw) * 5, z * 18))) + 0.07 * noise.noise(Vector((math.cos(tw) * 14, math.sin(tw) * 14, z * 50))))
  WP = cr_profile([(0.011, 0.0), (0.035, 0.015), (0.058, 0.055), (0.066, 0.11), (0.06, 0.16), (0.044, 0.205), (0.024, 0.24), (0.011, 0.255)], 4)
  mesh_obj(nw.name + '_roving', bm_lathe(WP, 40, wr), wool, parent=nw)
  def wool_r(t, z):   # outer radius of the roving at angle t, height z
    for (r0, z0), (r1, z1) in zip(WP, WP[1:]):
      if z0 <= z <= z1: return wr(t, z, r0 + (r1 - r0) * (z - z0) / max(1e-6, z1 - z0))
    return 0.011
  for k, (t0, z0, L) in enumerate(((0.6, 0.05, 0.09), (2.4, 0.08, 0.07), (4.1, 0.04, 0.11))):   # loose locks
    pts_ = []
    for j in range(9):
      f_ = j / 8; z_ = z0 - L * f_; t_ = t0 + 0.25 * math.sin(f_ * 5 + k)
      rr_ = (wool_r(t0, z0) - 0.004) if j == 0 else max(0.015, wool_r(t0, z0) * (1 - 0.5 * f_)) + 0.006 * math.sin(f_ * 7 + k)
      pts_.append(Vector((rr_ * math.cos(t_), rr_ * math.sin(t_), z_)))
    mesh_obj(nw.name + '_lock%d' % k, bm_tube(pts_, 0.0045, 8), wool, parent=nw)
  rib = flat_mat('linen ribbon faded madder', (0.42, 0.13, 0.10), rough=0.85, spec=0.3)
  rp_ = []
  for j in range(61):
    f_ = j / 60; z_ = 0.03 + 0.2 * f_; t_ = f_ * 2 * math.pi * 2.5; rp_.append(Vector((math.cos(t_), math.sin(t_), 0)) * (wool_r(t_, z_) + 0.004) + Vector((0, 0, z_)))
  mesh_obj(nw.name + '_ribbon', bm_tube(rp_, 0.0022, 6), rib, parent=nw)
  rp_ = []   # the ribbon comes back down the other way: the criss-cross that holds a dressed distaff
  for j in range(61):
    f_ = j / 60; z_ = 0.225 - 0.17 * f_; t_ = 1.3 - f_ * 2 * math.pi * 2.0; rp_.append(Vector((math.cos(t_), math.sin(t_), 0)) * (wool_r(t_, z_) + 0.0085) + Vector((0, 0, z_)))
  mesh_obj(nw.name + '_ribbon2', bm_tube(rp_, 0.0022, 6), rib, parent=nw)
  use_point('spin', (-0.12, -0.62, 0), 'spin', facing=[0, 1], chair_slot=True, seat_h=0.45, target='wheel')
  use_point('treadle', (0.06, -0.12, 0.075), 'press', target='treadle', press='foot')
  META.update(era='III', type='spinning_wheel', mass_kg=7, front=[0, -1], makes='woollen yarn from combed fleece', clip='spin',
              mechanism=dict(kind='treadle_crank', wheel=ID + '_wheel', axis=[0, 1, 0], crank_pin=[round(x, 5) for x in P0], treadle=ID + '_treadle', treadle_axis=[1, 0, 0],
                             treadle_hinge=[0, HY, HZ], foot_point=[round(x, 5) for x in T0], footman=ID + '_footman', footman_len=round(FL_, 5), treadle_range_deg=[-3.0, 30.0],
                             stroke_deg=[round(min(phs), 2), round(max(phs), 2)], band=ID + '_band', rim=ID + '_wheel_rim',
                             followers=[dict(node=ID + '_flyer', ratio=RATIO_F, whorl=ID + '_flyer_whorl'), dict(node=ID + '_bobbin', ratio=RATIO_B, whorl=ID + '_bobbin_spool')]))
elif RECIPE == 'oil_lamp':
  # era II-III clay oil lamp (wheel-thrown, pinched spout, ring handle) on a flat stone: olive/animal oil inside, a
  # twisted flax wick in the spout; lit = a small flame '_stream' mesh + light. 0.13 x 0.08 x 0.05.
  parts = []; clay = scan_mat('lamp fired clay', 'clay_plaster', '1k', rough_min=0.7, sat=0.6, target=(0.50, 0.37, 0.27))
  flame = flat_mat('oil flame emissive', (1.0, 0.6, 0.2), rough=0.5, emit=((1.0, 0.55, 0.18), 6.0), alpha=0.8)
  def lr(t, z, r):   # pinch the spout toward +x
    return r * (1 + 0.55 * max(0.0, math.cos(t)) ** 6 * min(1, z / 0.02)) if r > 0.01 else r
  body = bm_lathe([(0, 0.0), (0.03, 0.0), (0.045, 0.012), (0.048, 0.024), (0.04, 0.034), (0.02, 0.036), (0.016, 0.03), (0.013, 0.03),   # top dish with the filling hole
                   (0.012, 0.026), (0.036, 0.029), (0.042, 0.022), (0.04, 0.012), (0.027, 0.004), (0, 0.004)], 48, lr)
  parts.append(mesh_obj(ID + '_body', body, clay))
  parts.append(mesh_obj(ID + '_handle', bm_tube([Vector((-0.044, 0, 0.012)), Vector((-0.064, 0, 0.016)), Vector((-0.066, 0, 0.03)), Vector((-0.044, 0, 0.031))], 0.006, 10), clay))
  finish_static(parts)
  n = content('oil', 'lamp oil', 'ingredient', ['pour', 'burn', 'fill'], ROOT, (0, 0, 0.0045), volume_l=0.06)
  mesh_obj(n.name + '_pool', bm_lathe([(0, 0.0), (0.026, 0.0), (0.037, 0.008), (0.039, 0.014), (0, 0.014)], 40, lr), mat_once('oil', lambda: flat_mat('olive oil liquid', (0.55, 0.45, 0.12), rough=0.05, spec=0.5, transmission=0.6)), parent=n)
  n = content('wick', 'twisted flax wick', 'tool', ['burn', 'trim'], ROOT, (0.0, 0, 0.0185), threaded=True)
  mesh_obj(n.name + '_cord', bm_tube([Vector((0.03, 0, 0.0)), Vector((0.056, 0, 0.0075)), Vector((0.066, 0, 0.0145))], 0.0028, 8), mat_once('wick', lambda: flat_mat('flax wick sooted', (0.18, 0.15, 0.12), rough=0.8)), parent=n)
  fs = bm_lathe([(0, 0), (0.0045, 0.002), (0.004, 0.01), (0.0018, 0.02), (0, 0.027)], 10); bmesh.ops.translate(fs, verts=fs.verts, vec=(0.067, 0, 0.0345))
  mesh_obj(ID + '_fire_stream', fs, flame, parent=ROOT)
  empty(ID + '_light_fire', (0.067, 0, 0.045), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 12, 'kelvin': 1850, 'emitter': ID + '_fire_stream', 'fire': True, 'fuel': ID + '_c_oil', 'fuel_ml_h': 8})
  use_point('light', (0.068, 0, 0.036), 'switch', target=ID + '_light_fire', press='strike')
  use_point('carry', (-0.065, 0, 0.022), 'carry', grip='finger_ring')
  use_point('fill', (0, 0, 0.034), 'fill', holds='oil')
  META.update(era='II', type='oil_lamp', mass_kg=0.25, front=[1, 0])

elif RECIPE == 'washstand':
  # era IV bedroom washstand 0.76 x 0.45 x 0.80: turned-leg pine stand with a round cut-out holding a glazed basin,
  # splash-back with a towel rail each side, low shelf; ewer of water in the basin, soap dish, towel on the rail.
  parts = []; pine = scan_mat('washstand pine', 'fine_grained_wood', '2k', rough_min=0.5, sat=0.8, target=(0.55, 0.40, 0.24))
  cer = flat_mat('basin glazed earthenware', (0.88, 0.87, 0.83), rough=0.15, spec=0.5); band = flat_mat('glaze blue band', (0.22, 0.32, 0.55), rough=0.15, spec=0.5)
  Wd, Dp, Ht, T = 0.76, 0.45, 0.80, 0.025; br = 0.17; bx = 0.0
  top = bmesh.new(); nseg = 64; outer = []; inner = []   # top board with a round hole: ring of quads hole -> rectangle
  for k in range(nseg):
    a = 2 * math.pi * k / nseg; c, s_ = math.cos(a), math.sin(a); m = max(abs(c) / (Wd / 2), abs(s_) / (Dp / 2))
    outer.append((c / m, s_ / m)); inner.append((bx + br * c, br * s_))
  vt = [[top.verts.new((x, y, z)) for (x, y) in outer] for z in (Ht - T, Ht)] + [[top.verts.new((x, y, z)) for (x, y) in inner] for z in (Ht - T, Ht)]
  for k in range(nseg):
    k1 = (k + 1) % nseg
    top.faces.new((vt[1][k], vt[1][k1], vt[3][k1], vt[3][k])); top.faces.new((vt[0][k1], vt[0][k], vt[2][k], vt[2][k1]))
    top.faces.new((vt[0][k], vt[0][k1], vt[1][k1], vt[1][k])); top.faces.new((vt[2][k1], vt[2][k], vt[3][k], vt[3][k1]))
  parts.append(mesh_obj(ID + '_top', top, pine, grain=0))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_lathe([(0.0, 0), (0.016, 0), (0.019, 0.05), (0.016, 0.1), (0.021, 0.3), (0.017, 0.5), (0.022, 0.55), (0.022, Ht - T - 0.1), (0.02, Ht - T), (0, Ht - T)], 20), pine, grain=2)); parts[-1].location = (sx * (Wd / 2 - 0.035), sy * (Dp / 2 - 0.035), 0)
  parts.append(mesh_obj(ID + '_shelf', bm_box(Wd - 0.04, Dp - 0.04, 0.02, (0, 0, 0.16), bevel=0.003), pine, grain=0))
  parts.append(mesh_obj(ID + '_apron', bm_box(Wd - 0.1, 0.018, 0.09, (0, -Dp / 2 + 0.035, Ht - T - 0.045), bevel=0.002), pine, grain=0))
  parts.append(mesh_obj(ID + '_splash', bm_box(Wd, 0.02, 0.22, (0, Dp / 2 - 0.01, Ht + 0.11), bevel=0.004), pine, grain=0))
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_bracket%d' % sx, bm_box(0.02, Dp - 0.12, 0.12, (sx * (Wd / 2 - 0.01), 0.05, Ht + 0.06), bevel=0.004), pine, grain=1))
    parts.append(mesh_obj(ID + '_rail%d' % sx, bm_taper_leg((sx * (Wd / 2 + 0.002), -Dp / 2 + 0.06, Ht + 0.1), (sx * (Wd / 2 + 0.002), Dp / 2 - 0.03, Ht + 0.1), 0.016, 0.016, round_=True, seg=12), pine, grain=1))
  parts.append(mesh_obj(ID + '_basin', bm_lathe([(0, Ht - 0.1), (0.1, Ht - 0.1), (0.15, Ht - 0.07), (br + 0.003, Ht - 0.02), (br + 0.04, Ht + 0.004), (br + 0.046, Ht + 0.012), (br + 0.035, Ht + 0.012), (br - 0.004, Ht - 0.012), (0.145, Ht - 0.066), (0.098, Ht - 0.094), (0, Ht - 0.094)], 64), cer))
  parts.append(mesh_obj(ID + '_band', bm_lathe([(br + 0.036, Ht + 0.0125), (br + 0.046, Ht + 0.0125), (br + 0.046, Ht + 0.0128), (br + 0.036, Ht + 0.0128)], 64), band))
  finish_static(parts)
  n = content('ewer', 'ewer of washing water', 'drink', ['hold', 'open', 'pour', 'drink', 'wash'], ROOT, (bx + 0.02, 0.0, Ht - 0.094), liquid='water', volume_l=2.5, close='none (open jug)')
  mesh_obj(n.name + '_jug', bm_lathe([(0, 0.0), (0.06, 0.0), (0.075, 0.06), (0.08, 0.13), (0.06, 0.2), (0.055, 0.25), (0.07, 0.28), (0.066, 0.282), (0.05, 0.25), (0.055, 0.2), (0.076, 0.13), (0.071, 0.06), (0.056, 0.006), (0, 0.006)], 48, lambda t, z, r: r * (1 + 0.25 * max(0.0, math.cos(t)) ** 8 * max(0.0, (z - 0.22) / 0.06))), cer, parent=n)
  mesh_obj(n.name + '_handle', bm_tube([Vector((-0.06, 0, 0.23)), Vector((-0.11, 0, 0.2)), Vector((-0.1, 0, 0.1)), Vector((-0.074, 0, 0.08))], 0.009, 10), cer, parent=n)
  mesh_obj(n.name + '_water', bm_lathe([(0, 0.0065), (0.0555, 0.0065), (0.0705, 0.06), (0.0755, 0.13), (0.06, 0.18), (0, 0.18)], 40), mat_once('water', m_water), parent=n)
  c_soap('soap', ROOT, (Wd / 2 - 0.1, -0.1, Ht))
  n = content('towel', 'linen hand towel on the rail', 'tool', ['hold', 'dry', 'wipe'], ROOT, (Wd / 2 + 0.002, 0.03, Ht + 0.1), hangs=True)
  cl = bmesh.new(); rows = []
  for j in range(9):
    a_ = math.pi * j / 8; rows.append([cl.verts.new((-0.0115 * math.cos(a_), y_, 0.0115 * math.sin(a_))) for y_ in (-0.16, 0.0, 0.16)])
  rows = [[cl.verts.new((v.co.x, v.co.y, v.co.z - 0.3)) for v in rows[0]]] + rows + [[cl.verts.new((v.co.x, v.co.y, v.co.z - 0.22)) for v in rows[-1]]]
  for j in range(len(rows) - 1):
    for i in range(2): cl.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
  cl.normal_update(); bmesh.ops.solidify(cl, geom=cl.faces[:], thickness=-0.003)
  mesh_obj(n.name + '_linen', cl, mat_once('towel', lambda: scan_mat('hand towel linen', 'rough_linen', '1k', rough_min=0.8, sat=0.6, target=(0.85, 0.82, 0.74))), parent=n)
  use_point('wash', (0, -Dp / 2 - 0.35, 0), 'wash', facing=[0, 1], basin=True, water_by='ewer')
  use_point('place', (Wd / 2 - 0.1, -0.1, Ht), 'place', surface=[0.12, 0.15], height=Ht)
  META.update(era='IV', type='washstand', mass_kg=16, front=[0, -1])
elif RECIPE == 'bathroom_cabinet':
  # era VI wall-hung bathroom cabinet 0.60 x 0.16 x 0.70: painted carcass, two shelves, a mirror door hinged on the
  # left, a glass shelf under it with a cup of toothbrushes; inside toothpaste, a box of plasters, a comb.
  # Hangs like wall_picture: back on the plane y = 0, root = top hanging rail, everything below z = 0.
  parts = []; paint = flat_mat('cabinet white paint', (0.88, 0.88, 0.86), rough=0.4, spec=0.45, bump=0.25)
  mir = flat_mat('mirror silvered glass metal', (0.92, 0.92, 0.92), rough=0.02, metal=1.0); gls = flat_mat('shelf glass', (0.9, 0.95, 0.93), rough=0.03, spec=0.5, transmission=1.0)
  Wd, Dp, Hc, T = 0.60, 0.16, 0.70, 0.016; z1 = -0.02; z0 = z1 - Hc; y1 = 0.0; y0 = -Dp
  for (sx_, sy_, sz_, c_) in ((T, Dp, Hc, (-Wd / 2 + T / 2, -Dp / 2, z0 + Hc / 2)), (T, Dp, Hc, (Wd / 2 - T / 2, -Dp / 2, z0 + Hc / 2)), (Wd - 2 * T, Dp, T, (0, -Dp / 2, z1 - T / 2)), (Wd - 2 * T, Dp, T, (0, -Dp / 2, z0 + T / 2)), (Wd - 2 * T, 0.006, Hc - 2 * T, (0, -0.003, z0 + Hc / 2))):
    parts.append(mesh_obj(ID + '_carc%d' % len(parts), bm_box(sx_, sy_, sz_, c_, bevel=0.0015), paint))
  zs = [z0 + T + 0.22, z0 + T + 0.44]
  for z in zs: parts.append(mesh_obj(ID + '_shelf%d' % len(parts), bm_box(Wd - 2 * T, Dp - 0.03, 0.012, (0, -Dp / 2 + 0.012, z), bevel=0.002), paint))
  parts.append(mesh_obj(ID + '_rail', bm_box(Wd - 0.1, 0.012, 0.02, (0, -0.006, -0.01), bevel=0.002), flat_mat('hanging rail steel metal', (0.5, 0.5, 0.5), rough=0.4, metal=1.0)))   # hook rail on the wall, the cabinet hangs from it
  gz = z0 - 0.06; parts.append(mesh_obj(ID + '_glass_shelf', bm_box(Wd - 0.08, 0.11, 0.008, (0, -0.055, gz), bevel=0.002), gls))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_bracket%d' % sx, bm_box(0.012, 0.1, 0.03, (sx * (Wd / 2 - 0.06), -0.05, gz - 0.019), bevel=0.003), flat_mat('chrome metal', (0.85, 0.85, 0.86), rough=0.08, metal=1.0)))
  finish_static(parts)
  door = empty(ID + '_door', (-Wd / 2, y0 - 0.002, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -105, 'mass_kg': 3})
  mesh_obj(ID + '_door_frame', bm_box(Wd - 0.002, 0.018, Hc - 0.002, ((Wd - 0.002) / 2, -0.009, z0 + Hc / 2), bevel=0.003), paint, parent=door)
  mesh_obj(ID + '_door_mirror', bm_box(Wd - 0.04, 0.004, Hc - 0.04, ((Wd - 0.002) / 2, -0.02, z0 + Hc / 2)), mir, parent=door)
  use_point('open', (0, -0.55, z0 + Hc / 2), 'open', target='door', reach=0.5, look_at=[0, -0.08, zs[0] + 0.08])
  use_point('look', (0, -0.6, z0 + Hc / 2 + 0.05), 'look', look_at=[0, -0.2, z0 + Hc / 2], reflect=True)
  use_point('store', (0, -0.08, z0 + Hc / 2), 'store', shelves=3, volume_l=round((Wd - 2 * T) * (Dp - 0.02) * (Hc - 2 * T) * 1000))
  n = content('toothbrushes', 'cup of toothbrushes', 'tool', ['hold', 'brush', 'rinse'], ROOT, (0.15, -0.055, gz + 0.004))
  mesh_obj(n.name + '_cup', bm_lathe([(0, 0), (0.032, 0), (0.036, 0.1), (0.033, 0.1), (0.029, 0.004), (0, 0.004)], 32), mat_once('ceramic', m_ceramic), parent=n)
  for k, (rgb, ang) in enumerate((((0.2, 0.5, 0.8), 0.18), ((0.85, 0.3, 0.3), -0.15))):
    br_ = mesh_obj(n.name + '_brush%d' % k, bm_taper_leg((0, 0, 0.0045), (0, 0, 0.18), 0.012, 0.009, round_=True, seg=10), mat_once('tb%d' % k, lambda rgb=rgb: flat_mat('toothbrush plastic %.1f' % rgb[0], rgb, rough=0.3)), parent=n)
    br_.rotation_euler = (0, ang, ang * 2)
  c_tube = content('toothpaste', 'tube of toothpaste', 'tool', ['hold', 'open', 'squeeze', 'brush'], ROOT, (-0.1, -0.07, zs[0] + 0.006))
  tb = bm_taper_leg((-0.075, 0, 0.0225), (0.075, 0, 0.0225), 0.045, 0.035, round_=True, seg=20)
  for v in tb.verts: v.co.z = 0.0225 + (v.co.z - 0.0225) * (1 - 0.7 * max(0, v.co.x / 0.075))   # flattened toward the crimped end
  mesh_obj(c_tube.name + '_body', tb, mat_once('paste', lambda: flat_mat('toothpaste tube print', (0.86, 0.88, 0.91), rough=0.35, spec=0.45)), parent=c_tube)
  mesh_obj(c_tube.name + '_cap', bm_taper_leg((-0.09, 0, 0.0225), (-0.075, 0, 0.0225), 0.02, 0.02, round_=True, seg=16), mat_once('pcap', lambda: flat_mat('cap white plastic', (0.86, 0.86, 0.86), rough=0.4)), parent=c_tube)
  n = content('plasters', 'box of plasters', 'tool', ['open', 'hold', 'dress'], ROOT, (0.12, -0.07, zs[0] + 0.006))
  mesh_obj(n.name + '_box', bm_box(0.09, 0.05, 0.06, (0, 0, 0.03), bevel=0.002), mat_once('plbox', lambda: flat_mat('plaster box card', (0.85, 0.3, 0.25), rough=0.62)), parent=n)
  n = content('comb', 'wide-tooth comb', 'tool', ['hold', 'comb'], ROOT, (0.0, -0.07, zs[1] + 0.006))
  mesh_obj(n.name + '_comb', bm_box(0.15, 0.04, 0.004, (0, 0, 0.002), bevel=0.0012), mat_once('combm', lambda: flat_mat('comb dark plastic', (0.08, 0.06, 0.05), rough=0.35)), parent=n)
  META.update(era='VI', type='bathroom_cabinet', mass_kg=9, front=[0, -1], mount='wall', hang_h=1.85, wall_plane_y=0.0)
else:
  raise SystemExit('unknown recipe ' + RECIPE)

# ---------------------------------------------------------------- bevel weld, LODs, export
# specular sanity (shortcuts thread glb_audit 12 Dec): glTF KHR specular = 2 x Principled 'Specular IOR Level'. A dielectric
# above 0.5 reads as a plastic film (oiled oak 0.7, apple 0.9, cheese wax 0.8); dry paper/cloth ~0.3. Metals/glass untouched.
DRY = ('paper', 'card', 'label', 'print', 'cloth', 'linen', 'cotton', 'wool', 'fabric', 'towel', 'book', 'magazine', 'notepad', 'kraft', 'jersey', 'denim', 'terry', 'poplin', 'fleece', 'hide', 'straw', 'rush', 'clay', 'plaster', 'brick', 'stone', 'bark', 'wick', 'roving', 'yarn', 'canvas', 'flame', 'emissive')
# Dielectric finishes (glass, glaze, enamel, lacquer, plastic, screens, lenses) keep a real dielectric's reflection:
# Blender 0.5 = glTF specular 1.0 = IOR 1.5 (verified on the 4.5 exporter). Capping them at 0.25 halved F0, so glazed
# porcelain, enamel, phone screens and glass doors read as matte paint (Duet material pass 12 Dec). They win over DRY
# ('door glass graphite print', 'bulb glass emissive' are glass; 'torch rubber plastic' is soft, not hard plastic). Word list: qa/material_words.json when present.
import re
try:
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import material_words as _MW; is_dielectric = lambda n: _MW.classify(n) == 'dielectric'
except Exception:
  _D = re.compile(r'glass|crystal|lens|screen|display|mirror(?! back)|water(?!.*(?:label|print|bottle))|eye|cornea|\btears?\b|\bice\b|glaz|enamel|porcelain|china|lacquer|varnish|french polish|shellac|gloss|plastic|acrylic|phenolic|bakelite|powder.?coat|boiled sweet|candy', re.I); is_dielectric = lambda n: bool(_D.search(n)) and not re.search(r'rubber|lanyard|silicone|cable jacket', n, re.I)
for m_ in bpy.data.materials:
  if not m_.use_nodes: continue
  for n_ in m_.node_tree.nodes:
    if n_.type != 'BSDF_PRINCIPLED': continue
    if n_.inputs['Metallic'].default_value > 0.5 or n_.inputs['Transmission Weight'].default_value > 0.5: continue
    cap = 0.5 if is_dielectric(m_.name) else (0.15 if any(w in m_.name.lower() for w in DRY) else 0.25)
    sp = n_.inputs['Specular IOR Level']
    if not sp.is_linked and sp.default_value > cap: sp.default_value = cap
# food and drink states (owner rule: everything usable in its own way; catalog: 'eat and drink states not covered'):
# every food content gets an 'eaten' morph target and every drink/ingredient a 'used' level morph on its liquid or fill
# mesh, so the game shows a mug draining, a loaf going, a jar emptying with one weight 0..1 (glTF morph targets; the
# gates judge the full state). Liquid: the surface sinks to the bottom and narrows with the vessel (no poke-through);
# food: eaten away from one end along its longest side, a 6 % end left (the heel of the loaf, the core).
LIQ = re.compile(r'liquid|water|milk|soup|crema|juice|\btea\b|coffee|porridge|stew|wine|beer|grain|rice|lentil|almond|oat|barley|honey|cream|butter|\boil\b|flour|meal|sugar|salt|yoghurt|cheese|dough|wool', re.I)
SPOON = re.compile(r'porridge|soup|stew|yoghurt|honey|butter|pottage|gruel', re.I)   # spooned foods go down in their vessel like a drink
def _states():
  for c in CONTENTS:
    node = sc.objects.get(c['node']); kind = c.get('kind')
    if node is None or kind not in ('food', 'drink', 'ingredient'): continue
    ms = [o for o in sc.objects if o.type == 'MESH' and len(o.data.vertices) and (o.parent == node or (o.parent and o.parent.parent == node))]
    if kind != 'food': ms = [o for o in ms if any(m and LIQ.search(m.name) for m in o.data.materials)]
    if not ms: continue
    key = 'eaten' if kind == 'food' else 'used'
    for o in ms:
      V = np.array([v.co[:] for v in o.data.vertices]); lo_, hi_ = V.min(0), V.max(0)
      o.shape_key_add(name='Basis', from_mix=False); sk = o.shape_key_add(name=key, from_mix=False)
      if kind == 'food' and not any(m and SPOON.search(m.name) for m in o.data.materials):
        ax = 0 if hi_[0] - lo_[0] >= hi_[1] - lo_[1] else 1
        for i, v in enumerate(V): q = list(v); q[ax] = lo_[ax] + (v[ax] - lo_[ax]) * 0.06; sk.data[i].co = q
      else:
        cx, cy = (lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2; zb, zt = lo_[2], hi_[2]; band = max(0.003, (zt - zb) * 0.12)
        rr = np.hypot(V[:, 0] - cx, V[:, 1] - cy); r_bot = rr[V[:, 2] < zb + band].max() if (V[:, 2] < zb + band).any() else 0; r_top = max(rr.max(), 1e-6)
        sxy = min(1.0, max(0.05, r_bot / r_top))
        for i, v in enumerate(V): sk.data[i].co = (cx + (v[0] - cx) * sxy, cy + (v[1] - cy) * sxy, zb + (v[2] - zb) * 0.04)
    c['states'] = ['whole', 'eaten'] if kind == 'food' else ['full', 'empty']; c['morph'] = key
    t_ = json.loads(node['tw']) if isinstance(node.get('tw'), str) else dict(node.get('tw') or {}); t_.update(states=c['states'], morph=key); node['tw'] = json.dumps(t_)
_states()
# coincident faces (shared qa/world_rules 'surfaces', 12 Dec: 20 items had boxes butting flush, e.g. a carcass back's
# end face in the plane of the side's outer face): coplanar, same-facing, overlapping faces render black in Cycles and
# z-fight in the game. The smaller face of each such pair is the buried one (a panel end against its neighbour): push
# it 2 mm into its own part. Faces on the ground plane are left alone (rest), and each face moves once.
def _deoverlap(min_area=0.0004, step=0.002):
  def _is_content(o):
    while o is not None:
      if '_c_' in o.name: return True
      o = o.parent
    return False
  import bmesh as _bm
  bpy.context.view_layer.update(); obs = [o for o in sc.objects if o.type == 'MESH' and len(o.data.polygons)]
  buckets = {}
  for o in obs:
    if o.data.users > 1: o.data = o.data.copy()
    mw = o.matrix_world; r3 = mw.to_3x3()
    for p_ in o.data.polygons:
      n = (r3 @ p_.normal).normalized(); ax = max(range(3), key=lambda k: abs(n[k]))
      if abs(n[ax]) < 0.999 or p_.area < 1e-6: continue
      vs = [mw @ o.data.vertices[i].co for i in p_.vertices]; c = vs[0][ax]
      u, v = [k for k in range(3) if k != ax]
      bb = (min(q[u] for q in vs), min(q[v] for q in vs), max(q[u] for q in vs), max(q[v] for q in vs))
      area = (bb[2] - bb[0]) * (bb[3] - bb[1])
      buckets.setdefault((ax, 1 if n[ax] > 0 else -1, math.floor(c * 1000)), []).append((o, p_.index, bb, area, ax, n[ax], c))
  ext = {o.name: [max((o.matrix_world @ v.co)[k] for v in o.data.vertices) - min((o.matrix_world @ v.co)[k] for v in o.data.vertices) for k in range(3)] for o in obs}   # never push through a thin part (cloth, paper, labels)
  moved = {}
  pairs = []   # faces under 1 mm apart, also across a mm-bin edge (12 Dec, buildings: cradle planks 0.6 mm apart sat in two
  # bins at the origin and in one bin at room coordinates, so the item passed here and z-fought in the house)
  for key, L in buckets.items():
    N = buckets.get((key[0], key[1], key[2] + 1), [])
    pairs += [(L[i], L[j]) for i in range(len(L)) for j in range(i + 1, len(L))] + [(a, b) for a in L for b in N if abs(a[6] - b[6]) < 0.001]
  for a, b in pairs:
        if a[0] is b[0] and a[1] == b[1]: continue
        ou = min(a[2][2], b[2][2]) - max(a[2][0], b[2][0]); ov = min(a[2][3], b[2][3]) - max(a[2][1], b[2][1])
        if ou > 1e-3 and ov > 1e-3 and ou * ov > min_area:
          for s_ in sorted((a, b), key=lambda t: t[3]):   # the smaller face, unless its part is too thin to take the push
            if ext[s_[0].name][s_[4]] > 4 * step and not _is_content(s_[0]): moved.setdefault((s_[0].name, s_[1]), s_); break   # contents keep their resting faces (a fruit bowl's floor pushed 2 mm floated the oranges)
  per = {}
  for (on, pi), s_ in moved.items(): per.setdefault(on, []).append(s_)
  for on, L in per.items():
    o = sc.objects[on]; mwi = o.matrix_world.inverted(); r3i = mwi.to_3x3(); done = set()
    for (_, pi, _bb, _a, ax, nx, _c) in L:
      d = [0.0, 0.0, 0.0]; d[ax] = -step * (1 if nx > 0 else -1); dl = r3i @ Vector(d)
      for vi in o.data.polygons[pi].vertices:
        if (vi, ax) in done: continue
        o.data.vertices[vi].co += dl; done.add((vi, ax))
    o.data.update()
  if moved: print('DEOVERLAP', len(moved), 'faces pushed', step * 1000, 'mm into their parts')
if os.environ.get('DEOVERLAP', '1') != '0': _deoverlap()
# use history (owner gap sheet 12 Dec: "too clean"): grime, edge wear, colour variation, soot by fire, baked into one
def uv_repair(objs, k=1e-3):
  # 13 Dec (shared glb_audit 'uvcollapse'): faces with real area whose UVs collapse to a line or point (bevels, end caps,
  # one-point UVs on hidden faces) read as a flat smear. Per mesh and material, box-project those faces in local metres at
  # the material's own median texel density, so the texture continues at real scale. Faces with good UVs are untouched.
  import numpy as _np
  for o in objs:
    if o.type != 'MESH' or not o.data.uv_layers: continue
    bm = bmesh.new(); bm.from_mesh(o.data); n_fix = 0
    for uvl in list(bm.loops.layers.uv.values()):   # every layer: weathering adds a baked 'wx' layer beside the texture UVs
      n_fix += _uv_repair_layer(bm, uvl, k)
    if n_fix: bm.to_mesh(o.data); print('UV_REPAIR', o.name, n_fix)
    bm.free()
def _uv_repair_layer(bm, uvl, k):
    import numpy as _np
    bym = {}
    for f in bm.faces:
      a3 = f.calc_area()
      if a3 < 1e-9: continue
      uv = [l[uvl].uv for l in f.loops]; au = 0.0
      for i in range(1, len(uv) - 1): au += 0.5 * abs((uv[i].x - uv[0].x) * (uv[i + 1].y - uv[0].y) - (uv[i + 1].x - uv[0].x) * (uv[i].y - uv[0].y))
      bym.setdefault(f.material_index, []).append((f, au / a3))
    n_fix = 0
    for mi, L_ in bym.items():
      d_ = _np.array([d for _, d in L_]); live = d_[d_ > 1e-3 * d_.max()] if d_.max() > 0 else d_   # reference = faces that really carry the texture (a print's many edge faces can be most of its faces)
      med = float(_np.median(live)) if len(live) else 0.0
      if med <= 0 or (d_ < k * med).all(): continue   # the whole material on one texel: flat colour by design
      sc_ = math.sqrt(med)   # UV units per metre
      for f, d in L_:
        if d >= k * med: continue
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u_, v_ = [i for i in range(3) if i != ax]
        for l in f.loops: l[uvl].uv = (l.vert.co[u_] * sc_, l.vert.co[v_] * sc_)
        n_fix += 1
    return n_fix
uv_repair(list(sc.objects))   # before the weather bake, so the baked wear follows real texture UVs
# atlas per item (household/weather.py over the shared common/weathering.py graph); before the LOD copies so they share it
try:
  _room = next((i.get('room', 'modern') for i in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'household.json')))['items'] if i['id'] == ID), 'modern')
except Exception: _room = 'modern'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import weather as _weather
info['weather'] = _weather.weather_item(sc, ROOT, ID, RECIPE, _room); print('WEATHER', json.dumps({k: v for k, v in info['weather'].items() if k != 'materials'}))
meshes = [o for o in sc.objects if o.type == 'MESH']
for o in meshes: o.name = o.name + '_LOD0'
def decimated(o, frac, lvl):
  c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c); c.name = o.name.replace('_LOD0', '_LOD%d' % lvl); c.parent = o.parent; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
  n = sum(len(p.vertices) - 2 for p in c.data.polygons)
  if n > 60 and frac < 1 and c.data.shape_keys: c.shape_key_clear()   # far LODs keep the full state only (decimate can't carry morphs)
  if n > 60 and frac < 1:
    d = c.modifiers.new('dec', 'DECIMATE'); d.ratio = max(frac, 60 / n); d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = c; bpy.ops.object.modifier_apply(modifier='dec')
  return c
for o in meshes:
  decimated(o, 0.4, 1); decimated(o, 0.12, 2)
for im in bpy.data.images:
  if im.size[0] > 1024 and not im.name.endswith('_wx'): im.scale(1024, max(1, int(im.size[1] * 1024 / im.size[0])))
# size from LOD0 static + closed moving parts
bpy.context.view_layer.update()
pts = [o.matrix_world @ v.co for o in sc.objects if o.type == 'MESH' and o.name.endswith('_LOD0') for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
info['size_m'] = [round(hi[i] - lo[i], 3) for i in range(3)]
info['tris'] = {lvl: sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects if o.type == 'MESH' and o.name.endswith('_LOD%d' % lvl)) for lvl in range(3)}
meta = META
ROOT['tw'] = json.dumps(dict(kind='household', id=ID, recipe=RECIPE, size_m=info['size_m'], uses=USES, contents=CONTENTS, made_by='household/make.py', sources=sorted(set(info['sources'])), **({'offline_stand_ins': sorted(set(info['offline']))} if info.get('offline') else {}), **meta))
info['meta'] = meta; info['uses'] = USES; info['contents'] = [c['id'] for c in CONTENTS]
for o in sc.objects: o.select_set(True)
uv_repair(list(sc.objects))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa', 'vcol_active.py')).read()); vcol_active(list(sc.objects))   # 13 Dec shared fix: any colour layer ships as COLOR_0, never a white COLOR_0 beside it
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_bl.glb'), use_selection=True, export_format='GLB', export_extras=True, **globals().get('EXPORT_KW', {}))   # a recipe with a clip (spinning wheel) sets EXPORT_KW
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(os.path.join(OUT, ID + '_bl.glb')))
json.dump(info, open(os.path.join(OUT, ID + '_make.json'), 'w'), indent=1)
print('MAKE_DONE', ID, json.dumps({k: info[k] for k in ('size_m', 'tris')}))
