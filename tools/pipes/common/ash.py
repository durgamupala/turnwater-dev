"""Shared ash bed + charcoal (13 Dec, asset + effects threads): one look for the hearth ring, the fire scar and the
campfire. Plain bpy + numpy; every colour lives in image pixels (survives glTF export, no shader tricks).

  exec(open(COMMON + '/ash.py').read())        # or importlib
  alb, height, rough = ash_maps(severity_HxW, px_m, seed, scan_dir)   # texture path (decals): sRGB albedo, metres, roughness
  mat = ash_material('ash', radius=0.42, seed=1, scan_dir=CACHE + '/burned_ground_01')
  bed = ash_bed('ash', radius=0.42, seed=1, scan_dir=...)      # low ragged mound, planar UV over its extent
  lumps = charcoal(10, spread=0.14, seed=1)                      # list of objects, matte charred split-wood chunks

Why (hearth split, CPU field z vs a real fire pit scan at -2.5): stones alone -3.8; a charred (near-black, uniform)
burned-ground disc -7.2; the raw scan at half height -5.15 but it reads as tan pine needles, not ash; rock scans
charred black for charcoal read as glossy pebbles (-1.5). Real fire beds: pale grey-white ash in the middle (burnt
needles/twigs leave white ash in their own shapes), a black char band, then scorched brown soil fading into the
ground; charcoal is matte black split wood cracked into small rectangles (alligatoring), silvery-grey on the faces.

Look knobs (env, for labs): ASH_GREY (0.5: ash = scan grain x this), ASH_CHAR (0.14; 0.05 fails glb_audit dark), ASH_ZONES '0.55,0.8'
(ash/char/soil radii as fractions of the radius), ASH_TILE_M (2.0 m: the scan's real size)."""
import os as _ao, math as _am
try: import bpy   # plain-Python importers (effects make_scorch) get bpy without setting ASH.bpy
except ImportError: pass
import numpy as _an


def _ash_scan(scan_dir, res=1024):
  p = None
  for k in ('Diffuse_2k.jpg', 'Diffuse_1k.jpg', 'diff_1k.jpg'):
    if scan_dir and _ao.path.exists(_ao.path.join(scan_dir, k)): p = _ao.path.join(scan_dir, k); break
  if p is None:   # offline stand-in: brown noise (CPU sandboxes); never shipped (photo gates catch it)
    r = _an.random.default_rng(3); return _an.clip(0.25 + 0.1 * r.random((res, res, 3)).astype(_an.float32) * _an.array([1, 0.85, 0.7]), 0, 1)
  im = bpy.data.images.load(p, check_existing=True); w, h = im.size
  a = _an.array(im.pixels[:], _an.float32).reshape(h, w, 4)[..., :3]; return a


def _smooth_noise(n, oct_, seed):
  r = _an.random.default_rng(seed); out = _an.zeros((n, n), _an.float32)
  for o, amp in oct_:
    g = r.random((o + 1, o + 1)).astype(_an.float32); ix = _an.linspace(0, o, n, endpoint=False); i0 = ix.astype(int); f = ix - i0
    f = f * f * (3 - 2 * f); a = g[i0][:, i0] * (1 - f)[None, :] + g[i0][:, i0 + 1] * f[None, :]; b = g[i0 + 1][:, i0] * (1 - f)[None, :] + g[i0 + 1][:, i0 + 1] * f[None, :]
    out += amp * (a * (1 - f)[:, None] + b * f[:, None])
  return out / sum(a_ for _, a_ in oct_)


def ash_maps(severity, px_m, seed=1, scan_dir=None):
  """texture path (effects fire scar decal): severity HxW in 0..1 (0 scorched brown soil, ~0.35 char, ~0.65 grey ash,
  1 white ash) at px_m metres per pixel -> (albedo sRGB HxWx3 float, height m HxW, roughness HxW). The burned-ground
  scan gives real grain at its real size (ASH_TILE_M); its bright straw needles become white ash flakes in the ash
  zones, char in the char band, and are dulled in the soil (effects 13 Dec: straw strands read as hair at the edge)."""
  sev = _an.clip(_an.asarray(severity, _an.float32), 0, 1); H, W = sev.shape; tile = float(_ao.environ.get('ASH_TILE_M', 2.0))
  sc = _ash_scan(scan_dir); sh, sw = sc.shape[:2]
  xs = _an.arange(W) * px_m; ys = _an.arange(H) * px_m
  u = ((xs / tile + 0.37 * seed) % 1.0 * sw).astype(int); v = ((ys / tile + 0.61 * seed) % 1.0 * sh).astype(int)
  S = sc[v[:, None], u[None, :]]
  L = S @ _an.array([0.2126, 0.7152, 0.0722], _an.float32); Lm = max(1e-3, float(L.mean()))
  sat = S.max(-1) - S.min(-1)
  needles = _an.clip((sat - 0.08) * 6, 0, 1) * _an.clip((L - 0.25) * 4, 0, 1)
  n = max(H, W)
  def nz(oct_, s_): return _smooth_noise(n, oct_, s_)[:H, :W]
  # v2 (13 Dec): v1 (flat lifted grey + 4 mm grit + a hard black band) read as salt-and-pepper on a black disc (-7.6
  # vs the raw scan -5.15), as effects found. Keep the scan's OWN contrast at every zone: only its hue and mean move.
  g = float(_ao.environ.get('ASH_GREY', 0.42)); ch = float(_ao.environ.get('ASH_CHAR', 0.14))
  grain = _an.clip(L / Lm, 0.2, 2.5)
  gq = grain * (1 - needles) + _an.clip(grain, 0.2, 1.0) * needles * 0.9         # v3: white needle strands read as hay/frost: burnt needles fall into the ash
  ashc = (g * gq)[..., None] * _an.array([1.0, 0.985, 0.95], _an.float32)
  charc = (ch * gq)[..., None] * _an.array([1.0, 0.97, 0.93], _an.float32)
  soil = S * (1 - 0.4 * needles[..., None]) + needles[..., None] * S.mean(-1, keepdims=True) * 0.4 * 0.7   # straw dulled (read as hair)
  white = ashc * 1.3
  def step(a, b, x): return _an.clip((x - a) / (b - a), 0, 1)[..., None]
  patch = step(0.25, 0.75, nz(((5, 1.0), (16, 0.5)), seed + 3))
  col = soil * (1 - step(0.1, 0.45, sev)) + charc * step(0.1, 0.45, sev)
  ta = step(0.45, 0.8, sev) * (0.55 + 0.45 * patch)                              # ash lies in drifts over the char, not a flat disc
  col = col * (1 - ta) + ashc * ta
  col = col * (1 - step(0.95, 1.0, sev)) + white * step(0.95, 1.0, sev)
  grit = _an.zeros_like(L)
  height = 0.012 * _an.clip((sev - 0.45) / 0.55, 0, 1) ** 0.8 + 0.0015 * (grain - 1) + 0.002 * grit
  rough = 0.97 - 0.05 * step(0.2, 0.4, sev)[..., 0] * (1 - step(0.5, 0.7, sev)[..., 0])
  return _an.clip(col, 0, 1), height.astype(_an.float32), rough.astype(_an.float32)


def ash_image(name, radius, seed=1, scan_dir=None, res=1024):
  """the bed's own colour image, covering [-radius*1.15, +radius*1.15]^2 (planar UV): radial severity with ragged edges"""
  E = radius * 1.15; xs = _an.linspace(-E, E, res, endpoint=False); X, Y = _an.meshgrid(xs, xs)
  r = _an.hypot(X, Y) / radius + 0.4 * (_smooth_noise(res, ((3, 1.0), (9, 0.5), (30, 0.25)), seed) - 0.5)   # v2: wider wobble, no clean circle
  z0, z1 = [float(x) for x in _ao.environ.get('ASH_ZONES', '0.55,0.8').split(',')]
  sev = _an.interp(r, [0.0, z0, z1, 1.1], [0.8, 0.62, 0.35, 0.0]).astype(_an.float32)
  col, _, _ = ash_maps(sev, 2 * E / res, seed, scan_dir)
  img = bpy.data.images.new(name + '_ash', res, res, alpha=False); px = _an.ones((res, res, 4), _an.float32); px[..., :3] = col
  img.pixels[:] = px.ravel(); img.pack(); return img


def ash_material(name, radius, seed=1, scan_dir=None):
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = ash_image(name, radius, seed, scan_dir); nt.links.new(t.outputs[0], b.inputs['Base Color'])
  b.inputs['Roughness'].default_value = 0.97                                    # ash and char are dead matte
  if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.15
  nrm = _ao.path.join(scan_dir or '', 'nor_gl_1k.jpg')
  if scan_dir and _ao.path.exists(nrm):
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(nrm, check_existing=True); tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6; nt.links.new(tn.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    uvm = nt.nodes.new('ShaderNodeUVMap'); uvm.uv_map = 'tile'; nt.links.new(uvm.outputs['UV'], tn.inputs['Vector'])
  return m


def ash_bed(name, radius, seed=1, scan_dir=None, depth=None, rings=16, segs=64):
  """low mound (centre `depth`, default 1.2 cm) that feathers into the ground at 1.15 radius; UV 'UVMap' = planar
  over the image extent, 'tile' = metres / ASH_TILE_M for the scan's normal map"""
  import bmesh as _ab
  from mathutils import noise as _anz, Vector as _AV
  depth = 0.012 if depth is None else depth; E = radius * 1.15; tile = float(_ao.environ.get('ASH_TILE_M', 2.0))
  bm = _ab.new(); uv = bm.loops.layers.uv.new('UVMap'); uvt = bm.loops.layers.uv.new('tile')
  c = bm.verts.new((0, 0, depth + 0.002)); rows = []
  for j in range(1, rings + 1):
    t = j / rings; row = []
    for k in range(segs):
      a = 2 * _am.pi * k / segs; rr = E * t * (1 + 0.08 * _anz.noise(_AV((_am.cos(a) * 2, _am.sin(a) * 2, seed))))
      x, y = _am.cos(a) * rr, _am.sin(a) * rr
      z = depth * max(0.0, 1 - (rr / radius) ** 2) ** 0.8 + 0.006 * _anz.noise(_AV((x * 9, y * 9, seed + 1))) * (1 - t) + 0.002 * (1 - t)
      row.append(bm.verts.new((x, y, max(0.0005, z))))
    rows.append(row)
  for k in range(segs): bm.faces.new((c, rows[0][k], rows[0][(k + 1) % segs]))
  for j in range(rings - 1):
    for k in range(segs): bm.faces.new((rows[j][k], rows[j + 1][k], rows[j + 1][(k + 1) % segs], rows[j][(k + 1) % segs]))
  for f in bm.faces:
    for l in f.loops:
      l[uv].uv = (l.vert.co.x / (2 * E) + 0.5, l.vert.co.y / (2 * E) + 0.5); l[uvt].uv = (l.vert.co.x / tile, l.vert.co.y / tile)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  me.uv_layers.active = me.uv_layers['UVMap']
  for p in me.polygons: p.use_smooth = True
  me.materials.append(ash_material(name + '_mat', radius, seed, scan_dir)); return o


def charcoal_material(name='charcoal', seed=1, res=512):
  """matte black charred wood: alligator cracks (rectangular cells along the grain), silvery-grey cell faces, ash dust"""
  r = _an.random.default_rng(seed); n = res
  y, x = _an.mgrid[0:n, 0:n].astype(_an.float32) / n
  cw, chh = 1 / 9.0, 1 / 22.0                                                     # cells longer along the grain (x)
  ox = (_smooth_noise(n, ((6, 1.0),), seed) - 0.5) * 0.03
  gx = (x + ox) / cw; gy = y / chh + _an.floor((x + ox) / cw) * 0.37             # staggered rows
  fx = _an.abs(gx - _an.round(gx)); fy = _an.abs(gy - _an.round(gy))
  crack = _an.clip(1 - _an.minimum(fx * 9, fy * 5), 0, 1) ** 2
  cell = _smooth_noise(n, ((22, 1.0), (60, 0.5)), seed + 2)
  base = 0.035 + 0.05 * cell                                                       # sRGB ~0.2-0.27 after transfer: silvery char
  dust = _an.clip((_smooth_noise(n, ((10, 1.0), (30, 0.5)), seed + 5) - 0.6) * 4, 0, 1) * 0.25
  v = base * (1 - 0.8 * crack) + dust
  col = _an.stack([v * 1.0, v * 0.99, v * 0.97], -1)
  srgb = _an.where(col <= 0.0031308, col * 12.92, 1.055 * _an.power(_an.clip(col, 0, 1), 1 / 2.4) - 0.055)
  img = bpy.data.images.new(name + '_img', n, n, alpha=False); px = _an.ones((n, n, 4), _an.float32); px[..., :3] = srgb
  img.pixels[:] = px.ravel(); img.pack()
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs[0], b.inputs['Base Color'])
  b.inputs['Roughness'].default_value = 0.9
  if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.15
  return m


def charcoal(n, spread=0.14, seed=1, z0=0.0, mat=None):
  """n matte charred split-wood chunks (4-9 cm long, square-ish sections, broken ends), scattered (gauss spread)"""
  import bmesh as _ab
  from mathutils import Vector as _AV, Euler as _AE
  rr = _an.random.default_rng(seed); mat = mat or charcoal_material('charcoal', seed); out = []
  for i in range(n):
    L = rr.uniform(0.04, 0.09); w = L * rr.uniform(0.3, 0.55); h = w * rr.uniform(0.6, 1.0)
    bm = _ab.new(); _ab.ops.create_cube(bm, size=1.0)
    _ab.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    for v in bm.verts:
      c = v.co; e = abs(c.x) * 2
      v.co = _AV((c.x * L, c.y * w * (1 - 0.25 * e ** 3), c.z * h * (1 - 0.3 * e ** 3)))   # ends taper (burnt away)
      v.co += _AV(rr.normal(0, 0.0025, 3))                                       # split / cracked faces, not a box
    uvl = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
      nrm = f.normal; ax = max(range(3), key=lambda k: abs(nrm[k]))
      for l in f.loops:
        co = l.vert.co; uvv = (co.x, co.y) if ax == 2 else (co.x, co.z) if ax == 1 else (co.y, co.z)
        l[uvl].uv = (uvv[0] / 0.12 + 0.5, uvv[1] / 0.12 + 0.5)
    me = bpy.data.meshes.new('charcoal'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('charcoal', me); bpy.context.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = False
    me.materials.append(mat)
    o.location = _AV((rr.normal(0, spread), rr.normal(0, spread), z0 + h / 2)); o.rotation_euler = _AE((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 6.28)))
    out.append(o)
  return out
