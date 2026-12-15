"""Shared ash bed + charcoal (13 Dec, asset + effects threads): one look for the hearth ring, the fire scar and the
campfire. Plain bpy + numpy; every colour lives in image pixels (survives glTF export, no shader tricks).

  exec(open(COMMON + '/ash.py').read())        # or importlib
  alb, height, rough = ash_maps(severity_HxW, px_m, seed, scan_dir)   # texture path (decals): sRGB albedo, metres, roughness
  mat = ash_material('ash', radius=0.42, seed=1, scan_dir=CACHE + '/burned_ground_01')
  bed = ash_bed('ash', radius=0.42, seed=1, scan_dir=...)      # low ragged mound, planar UV over its extent
  lumps = charcoal(10, spread=0.14, seed=1)                      # list of objects: checked split-wood chunks, a third half-burnt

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


CC_TILE = 0.2   # metres covered by one atlas tile (half the image): 2.56 px/mm at 1024


def _vnoise(h, w, oy, ox, rng):
  """smooth value noise, oy cells down and ox across (anisotropic: grain, fibres)"""
  g = rng.random((oy + 2, ox + 2)).astype(_an.float32)
  iy = _an.linspace(0, oy, h, endpoint=False); ix = _an.linspace(0, ox, w, endpoint=False); y0 = iy.astype(int); x0 = ix.astype(int)
  fy = iy - y0; fx = ix - x0; fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
  a = g[y0][:, x0] * (1 - fx) + g[y0][:, x0 + 1] * fx; b = g[y0 + 1][:, x0] * (1 - fx) + g[y0 + 1][:, x0 + 1] * fx
  return a * (1 - fy)[:, None] + b * fy[:, None]


def _fbm(h, w, octs, rng):
  return sum(a * _vnoise(h, w, oy, ox, rng) for oy, ox, a in octs) / sum(a for _, _, a in octs)


def _sstep(a, b, x): t = _an.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _cc_cracks(n, rng, count, along, length, width, ang_sd):
  """hairline cracks as short tapered strokes (with a little wiggle), 0..1 darkness, n x n over CC_TILE metres.
  along=0: strokes run down the rows (ACROSS the grain); along=1: along the columns (WITH the grain)"""
  px = CC_TILE / n; out = _an.zeros((n, n), _an.float32)
  for _ in range(count):
    cx, cy = rng.uniform(0, CC_TILE, 2); hl = rng.uniform(*length) / 2; wd = rng.uniform(*width); a = rng.normal(0, ang_sd) + (0 if along else _am.pi / 2)
    ca, sa = _am.cos(a), _am.sin(a); ex = abs(ca) * hl + 3 * wd + 0.001; ey = abs(sa) * hl + 3 * wd + 0.001
    i0, i1 = max(0, int((cy - ey) / px)), min(n, int((cy + ey) / px) + 1); j0, j1 = max(0, int((cx - ex) / px)), min(n, int((cx + ex) / px) + 1)
    if i0 >= i1 or j0 >= j1: continue
    yy = (_an.arange(i0, i1) + 0.5)[:, None] * px - cy; xx = (_an.arange(j0, j1) + 0.5)[None, :] * px - cx
    t = xx * ca + yy * sa; d = -xx * sa + yy * ca - 0.0005 * _an.sin(t / max(hl, 1e-4) * rng.uniform(2, 5) + rng.uniform(0, 6))
    w = wd * _an.clip(1 - (t / hl) ** 2, 0, 1) ** 0.5
    out[i0:i1, j0:j1] = _an.maximum(out[i0:i1, j0:j1], _an.clip(1 - _an.abs(d) / _an.maximum(w, 1e-6), 0, 1) * (_an.abs(t) < hl))
  return out


def _cc_side(n, rng):
  """split face of charcoal, linear RGB n x n; grain along x (columns), tile = CC_TILE metres. The deep checks across
  the grain are geometry (charcoal_chunk); the face carries what is finer: hairline checks across the grain (2-9 mm
  long, every few mm), a few long thin splits along it, fibre streaks with a dull silvery sheen, faint facets, grey ash
  caught in some cracks. v1 (one brick grid of cells with lit lips) read as masonry."""
  tdark = _cc_cracks(n, rng, 1500, 0, (0.002, 0.009), (0.00012, 0.0003), 0.22)
  ldark = _cc_cracks(n, rng, 160, 1, (0.01, 0.04), (0.0001, 0.0002), 0.04) * 0.85
  fib = _fbm(n, n, ((160, 5, 1.0), (320, 9, 0.5)), rng)                                    # fibres: fine across, long along
  fac = _fbm(n, n, ((30, 12, 1.0),), rng)
  v = 0.024 + 0.007 * (fac - 0.5) + 0.016 * (fib - 0.5) + 0.006 * (_fbm(n, n, ((3, 1, 1.0),), rng) - 0.5)
  dust = _sstep(0.72, 0.9, _fbm(n, n, ((9, 9, 1.0), (30, 30, 0.6)), rng)) * _sstep(0.45, 0.75, _fbm(n, n, ((90, 90, 1.0),), rng)) * 0.5   # fine ash speckle (v2 soft patches read as white paint)
  crack = _an.maximum(tdark, ldark)
  cc = 0.010 + 0.06 * dust                                                                 # crack bottoms: near black, or ash filled
  v = v * (1 - crack) + cc * crack
  v = v * (1 - 0.5 * dust * (1 - crack)) + 0.09 * dust * (1 - crack)
  return _an.stack([v * 0.97, v * 0.985, v * 1.0], -1), crack


def _cc_rings(n, rng, wood=False):
  """end grain as a quarter disc round the tile's corner (the pith sits there; a chunk's end is mapped where its piece
  of the log was): growth rings 1.6-3.6 mm, silvery dense latewood (char) or dark latewood (wood), rays, radial checks
  opening outward from the pith, a few ring shakes (cracks following one ring)"""
  px = CC_TILE / n; X = (_an.arange(n) + 0.5) * px; XX, YY = _an.meshgrid(X, X)
  r = _an.hypot(XX, YY); th = _an.arctan2(YY, XX)
  lowf = _fbm(n, n, ((4, 4, 1.0), (9, 9, 0.5)), rng)
  sp = 0.0026 * (1 + 0.6 * (lowf - 0.5))
  ph = (r + 0.0015 * _an.sin(3 * th + rng.uniform(0, 6)) + 0.0025 * (_fbm(n, n, ((6, 6, 1.0),), rng) - 0.5)) / sp
  f = ph % 1.0; ring = _an.floor(ph)
  late = _sstep(0.62, 0.74, f) * (1 - _sstep(0.93, 1.0, f))
  G = _vnoise(256, 1200, 10, 520, rng); ray = G[_an.clip((r / 0.3 * 255).astype(int), 0, 255), _an.clip((th / (_am.pi / 2) * 1199).astype(int), 0, 1199)]
  K = rng.integers(3, 6) if wood else rng.integers(10, 16); chk = _an.zeros_like(r)
  thw = th + 0.03 * (_fbm(n, n, ((3, 12, 1.0),), rng) - 0.5)
  for _ in range(K):
    tk = rng.uniform(0.03, _am.pi / 2 - 0.03); r0 = rng.uniform(0.0, 0.05); grow = rng.uniform(0.006, 0.016) * (0.4 if wood else 1.0)
    w = _an.clip(0.00015 + grow * (r - r0), 0, 0.0013); d = r * _an.abs(_an.sin(thw - tk))
    chk = _an.maximum(chk, (r > r0) * _an.clip(1 - d / _an.maximum(w, 1e-6), 0, 1) * _an.cos(_an.clip(thw - tk, -1.5, 1.5)))
  shake_r = set(rng.integers(5, 70, 6 if not wood else 2).tolist()); t0 = rng.uniform(0, 1.2, 6)
  sh = _an.zeros_like(r)
  for j, rk in enumerate(shake_r):
    sh = _an.maximum(sh, (ring == rk) * _sstep(0.93, 0.98, f) * (_an.abs(th - t0[j % 6] - 0.2) < 0.25))
  if wood:
    early = _an.array([0.074, 0.042, 0.022], _an.float32); latec = _an.array([0.054, 0.029, 0.014], _an.float32)   # heat-browned (torrefied), not fresh wood
    col = early * (1 - late[..., None]) + latec * late[..., None]
    col = col * (0.88 + 0.24 * ray[..., None]) * (0.62 + 0.38 * _sstep(0.2, 0.7, _fbm(n, n, ((5, 5, 1.0), (14, 14, 0.5)), rng)))[..., None]   # scorched patches
    dk = _an.maximum(chk, sh)[..., None]; col = col * (1 - dk) + _an.array([0.045, 0.024, 0.012], _an.float32) * dk
    return col
  v = 0.027 + 0.026 * late + 0.01 * (ray - 0.5) + 0.006 * (lowf - 0.5)
  dk = _an.maximum(chk, sh * 0.8); v = v * (1 - dk) + 0.011 * dk
  return _an.stack([v * 0.97, v * 0.985, v * 1.0], -1)


def _cc_burnt(n, rng):
  """side tile of a half-burnt chunk: char up to ~11.5 cm (ragged), a scorched band, then brown split wood (latewood
  stripes along the grain) to the tile's end"""
  ch, _ = _cc_side(n, rng)
  px = CC_TILE / n; X = (_an.arange(n) + 0.5) * px; Y = X.copy()
  tx = 0.115 + 0.014 * (_fbm(n, 1, ((14, 1, 1.0), (40, 1, 0.4)), rng)[:, 0] - 0.5)       # ragged burn line, per row
  ph = (Y[:, None] + 0.004 * (_fbm(n, n, ((6, 3, 1.0),), rng) - 0.5)) / 0.0027; f = ph % 1.0
  late = _sstep(0.6, 0.72, f) * (1 - _sstep(0.9, 1.0, f))
  early = _an.array([0.072, 0.04, 0.02], _an.float32); latec = _an.array([0.052, 0.028, 0.013], _an.float32)   # v1 (0.24 early) read as fresh decking
  fib = _fbm(n, n, ((200, 6, 1.0),), rng)
  wood = (early * (1 - late[..., None]) + latec * late[..., None]) * (0.85 + 0.3 * fib[..., None]) * (0.55 + 0.45 * _sstep(0.25, 0.75, _fbm(n, n, ((5, 3, 1.0), (16, 8, 0.5)), rng)))[..., None]
  a = _sstep(tx[:, None] - 0.004, tx[:, None] + 0.008, X[None, :])[..., None]; b = _sstep(tx[:, None] + 0.004, tx[:, None] + 0.03, X[None, :])[..., None]
  scorch = wood * 0.35 * (0.7 + 0.6 * fib[..., None])
  return ch * (1 - a) + scorch * a * (1 - b) + wood * b


def charcoal_material(name='charcoal', seed=1, res=1024):
  """one atlas for every chunk (15 Dec v2; v1 was one flat cell pattern on noisy boxes: black rubber lumps). Tiles:
  A (u 0-.5, v 0-.5) split char faces, its top rows v .46-.5 and right columns u .46-.5 near-black crack walls;
  B (u .5-1, v 0-.5) half-burnt sides (char -> brown wood along u); C (u 0-.5, v .5-1) charred end grain rings;
  D (u .5-1, v .5-1) unburnt end grain rings. Colours in pixels (survive glTF export)."""
  r = _an.random.default_rng(seed); h = res // 2; img_ = _an.zeros((res, res, 3), _an.float32)   # rows = v (Blender pixels start bottom-left)
  sideA, _ = _cc_side(h, r); img_[:h, :h] = sideA
  wall = 0.011 + 0.006 * _fbm(h, h, ((40, 40, 1.0),), r)[..., None] * _an.ones(3, _an.float32)
  q = int(h * 0.92); img_[q:h, :h] = wall[q:h]; img_[:h, q:h] = wall[:, q:h]
  img_[:h, h:] = _cc_burnt(h, r); img_[h:, :h] = _cc_rings(h, r); img_[h:, h:] = _cc_rings(h, r, wood=True)
  img = bpy.data.images.new(name + '_img', res, res, alpha=False); px = _an.ones((res, res, 4), _an.float32); px[..., :3] = _srgb_(img_)
  img.pixels[:] = px.ravel(); img.pack()
  # relief (OpenGL normal map, +Y = +v): height from log albedo per tile (cracks dark and low, latewood and fibres light
  # and high, char shrunk below the unburnt wood), so the hairline checks and fibres catch light in the game too
  nrm = _an.zeros((res, res, 3), _an.float32); dpx = CC_TILE / h
  for r0 in (0, h):
    for c0 in (0, h):
      L_ = _an.log(_an.maximum(img_[r0:r0 + h, c0:c0 + h] @ _an.array([0.2126, 0.7152, 0.0722], _an.float32), 1e-4))
      H_ = float(_ao.environ.get('CHAR_RELIEF', 0.00028)) * L_
      H_ = (H_ + _an.roll(H_, 1, 0) + _an.roll(H_, -1, 0) + _an.roll(H_, 1, 1) + _an.roll(H_, -1, 1)) / 5
      gy, gx = _an.gradient(H_, dpx); n_ = _an.stack([-gx, -gy, _an.ones_like(gx)], -1); n_ /= _an.linalg.norm(n_, axis=-1, keepdims=True)
      nrm[r0:r0 + h, c0:c0 + h] = n_ * 0.5 + 0.5
  nim = bpy.data.images.new(name + '_nrm', res, res, alpha=False); nim.colorspace_settings.name = 'Non-Color'; px[..., :3] = nrm; nim.pixels[:] = px.ravel(); nim.pack()
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs[0], b.inputs['Base Color'])
  tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = nim; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
  b.inputs['Roughness'].default_value = float(_ao.environ.get('CHAR_ROUGH', 0.78))   # split char has a dull silvery sheen, not dead matte (v1 0.9 read rubbery)
  if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.15
  return m


def _srgb_(c):
  c = _an.clip(c, 0, 1); return _an.where(c <= 0.0031308, c * 12.92, 1.055 * _an.power(c, 1 / 2.4) - 0.055)


def _cc_section(rr, w, h):
  """cross-section (y, z), counter-clockwise seen from +x: a split piece of a log is a near-rectangle or a wedge
  (radial split), corners off square, sometimes one corner broken away"""
  if rr.random() < 0.4:
    t = rr.uniform(0.45, 0.75); P = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2 * t, h / 2), (-w / 2 * t, h / 2)]
    if rr.random() < 0.5: P = [(y, -z) for y, z in P][::-1]
  else: P = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
  P = [(y + rr.normal(0, w * 0.065), z + rr.normal(0, h * 0.065)) for y, z in P]
  if rr.random() < 0.35:
    k = int(rr.integers(0, len(P))); a, c, b = P[k - 1], P[k], P[(k + 1) % len(P)]; ta, tb = rr.uniform(0.2, 0.38), rr.uniform(0.2, 0.38)
    P = P[:k] + [(c[0] + (a[0] - c[0]) * ta, c[1] + (a[1] - c[1]) * ta), (c[0] + (b[0] - c[0]) * tb, c[1] + (b[1] - c[1]) * tb)] + P[k + 1:]
  return P


def charcoal_chunk(rr, mat, burnt=False):
  """one chunk of charcoal (bmesh object) along x: blocky split-wood section with sharp edges (flat faces, no vertex
  noise), deep checks ACROSS the grain (V grooves 1.5-4 mm deep that run part or all the way round, notching the edges),
  one or two splits ALONG the grain, stepped broken ends with the end grain showing growth rings (atlas tile C);
  burnt=True: the +x end stopped burning, brown wood under a charred rim (tiles B, D) and no checks on that end"""
  import bmesh as _ab
  L = rr.uniform(0.03, 0.08); w = float(_an.clip(L * rr.uniform(0.35, 0.6), 0.012, 0.042)); h = w * rr.uniform(0.55, 0.95)
  P = _cc_section(rr, w, h); nP = len(P); EPS = 0.0008
  def nrm(a, b): dy, dz = b[0] - a[0], b[1] - a[1]; l_ = _am.hypot(dy, dz) or 1e-9; return (dz / l_, -dy / l_)   # outward
  # perimeter samples: (y, z, inward dir, arc length s, longitudinal-split id or -1)
  ns = [nrm(P[i], P[(i + 1) % nP]) for i in range(nP)]; lsplit = [] ; S = []; s_acc = 0.0
  nl = int(rr.choice([0, 1, 1, 2]))
  sides_ = sorted(range(nP), key=lambda i: -_am.dist(P[i], P[(i + 1) % nP]))[:max(1, nl)] if nl else []
  for i in range(nP):
    a, b = P[i], P[(i + 1) % nP]; el = _am.dist(a, b); nA = ns[i - 1]; nB = ns[i]
    cy, cz = nA[0] + nB[0], nA[1] + nB[1]; cl = _am.hypot(cy, cz) or 1e-9
    S.append((a[0], a[1], (-cy / cl * 1.25, -cz / cl * 1.25), s_acc, -1))
    ts = [0.5 + rr.uniform(-0.12, 0.12)]
    if i in sides_ and el > 0.01:
      t = rr.uniform(0.3, 0.7); e = EPS / el; ts = [x for x in ts if abs(x - t) > 3 * e] + [t - e, t, t + e]; lsplit.append((len(lsplit), t))
    for t in sorted(ts):
      lid = next((j for j, tt in lsplit if abs(tt - t) < 1e-9), -1)
      S.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (-nB[0], -nB[1]), s_acc + el * t, lid))
    s_acc += el
  Ptot = s_acc; M = len(S)
  ldep = [rr.uniform(0.0012, min(0.0028, 0.25 * min(w, h))) for _ in lsplit]
  lrng = [(rr.uniform(-L / 2, -L / 6), rr.uniform(L / 6, L / 2)) for _ in lsplit]
  # transverse checks
  fb = rr.uniform(0.15, 0.3) if burnt else 0.0; x_hi = L / 2 - (fb * L + 0.004 if burnt else 0.009); x_lo = -L / 2 + 0.009
  ncr = max(1, int(round((x_hi - x_lo) / rr.uniform(0.011, 0.017))))
  xs_ = _an.linspace(x_lo, x_hi, ncr + 2)[1:-1] + rr.uniform(-0.0015, 0.0015, ncr) if x_hi - x_lo > 0.008 else _an.array([])
  cracks = []
  for xc in sorted(xs_):
    g = rr.uniform(0.0007, 0.0015); d = rr.uniform(0.0012, min(0.0042, 0.3 * min(w, h))); s0 = rr.uniform(0, Ptot); span = rr.uniform(0.3, 1.0) * Ptot
    tl = rr.normal(0, 0.07, 2).clip(-0.13, 0.13)                                           # checks run ACROSS the grain, not square to it
    cracks.append((float(xc), g, d, s0, span if span < 0.9 * Ptot else Ptot * 2, tl))
  def cmask(c, s):
    if c[4] > Ptot: return 1.0
    u_ = ((s - c[3]) % Ptot) / c[4]; return _am.sin(_am.pi * u_) ** 0.5 if 0 <= u_ <= 1 else 0.0
  # stations: (x, kind, crack index); ends get a stepped break
  st = [(-L / 2, 'end', -1)]
  for k, c in enumerate(cracks): st += [(c[0] - c[1], 'edge', k), (c[0], 'groove', k), (c[0] + c[1], 'edge', k)]
  st.append((L / 2, 'end', -1)); st.sort(key=lambda q: q[0])
  def steps():
    br = sorted(rr.uniform(0, Ptot, int(rr.integers(2, 5)))); off = rr.uniform(-0.002, 0.0035, len(br) + 1)   # + sticks out, - breaks back (stays clear of the first check)
    return lambda s: float(off[_an.searchsorted(br, s)])
  eA, eB = steps(), steps()
  bow = rr.normal(0, 0.0012, 2); tap = rr.uniform(0.0, 0.12)
  bm = _ab.new(); uvl = bm.loops.layers.uv.new('UVMap'); rows = []; dep = []
  blk = [(1 + rr.normal(0, 0.035), rr.normal(0, 0.0007), rr.normal(0, 0.0007)) for _ in range(len(cracks) + 1)]   # each block between checks shrank its own way: stepped faces
  if not burnt: blk[-1] = (blk[-1][0] * rr.uniform(0.86, 0.97),) + blk[-1][1:]
  blk[0] = (blk[0][0] * rr.uniform(0.86, 0.97),) + blk[0][1:]                                 # burnt-back ends are a little smaller
  seg = 0
  for x, kind, k in st:
    if kind == 'edge' and x > cracks[k][0]: seg = k + 1
    b_ = blk[seg] if not (kind == 'groove') else tuple((a_ + c_) / 2 for a_, c_ in zip(blk[k], blk[k + 1]))
    t = 2 * x / L; sc_ = (1 - tap * t * t) * b_[0]; oy, oz = bow[0] * (1 - t * t) + b_[1], bow[1] * (1 - t * t) + b_[2]; row = []; drow = []
    for (y, z, inw, s, lid) in S:
      xx = x + (cracks[k][5][0] * y + cracks[k][5][1] * z if kind != 'end' else 0.0); dd = 0.0
      if kind == 'end': xx = x + (-eA(s) if x < 0 else eB(s))
      if kind == 'groove': dd = cracks[k][2] * cmask(cracks[k], s); xx += float(_an.clip(rr.normal(0, 0.25 * cracks[k][1]), -0.45 * cracks[k][1], 0.45 * cracks[k][1]))
      if lid >= 0 and lrng[lid][0] <= x <= lrng[lid][1] and kind != 'end':
        tt = min(x - lrng[lid][0], lrng[lid][1] - x) / 0.006; dd = max(dd, ldep[lid] * min(1.0, tt))
      row.append(bm.verts.new((xx, y * sc_ + oy + inw[0] * dd, z * sc_ + oz + inw[1] * dd))); drow.append(dd)
    rows.append(row); dep.append(drow)
  # UV placement: each chunk on its own patch of the tiles (variety from one atlas)
  T = CC_TILE / 0.5
  xo = rr.uniform(0.004, 0.46 * T - L - 0.008); so = rr.uniform(0.0, max(0.0, 0.46 * T - Ptot - 0.002))
  def side_uv(x, s):
    if burnt: return (0.5 + (0.125 + x - (L / 2 - fb * L)) / T, so / T + s / T)
    return ((xo + x + L / 2) / T, (so + s) / T)
  for j in range(len(st) - 1):
    for i in range(M):
      i2 = (i + 1) % M; s1 = S[i][3]; s2 = S[i2][3] if i2 else Ptot
      vs = (rows[j][i], rows[j][i2], rows[j + 1][i2], rows[j + 1][i])
      f = bm.faces.new(vs)
      kj = 'groove' if st[j][1] == 'groove' else st[j + 1][1] if st[j + 1][1] == 'groove' else ''
      gi = j if st[j][1] == 'groove' else j + 1
      tgroove = kj == 'groove' and (dep[gi][i] + dep[gi][i2]) / 2 > 0.0004
      lgroove = (S[i][4] >= 0 or S[i2][4] >= 0) and max(dep[j][i], dep[j + 1][i], dep[j][i2], dep[j + 1][i2]) > 0.0004   # walls of a split along the grain
      for l, (jj, ii, ss) in zip(f.loops, ((j, i, s1), (j, i2, s2), (j + 1, i2, s2), (j + 1, i, s1))):
        x = st[jj][0]
        if tgroove: l[uvl].uv = (0.462 + (x - (st[gi][0] - cracks[st[gi][2]][1])) / T, (so + ss) / T)   # crack walls: dark strip u .46-.5
        elif lgroove: l[uvl].uv = ((xo + x + L / 2) / T, 0.462 + (ss - S[i][3]) / T)              # split walls: dark rows v .46-.5
        else: l[uvl].uv = side_uv(x, ss)
  # end caps: charred rim band, then the face; rings mapped where this piece sat in its log
  phi = rr.uniform(0, 6.283); cph, sph = _am.cos(phi), _am.sin(phi)
  q = [(y * cph - z * sph, y * sph + z * cph) for (y, z, _, _, _) in S]
  py = min(a for a, _ in q) - rr.uniform(0.004, 0.06); pz = min(b for _, b in q) - rr.uniform(0.004, 0.06)
  def ring_uv(y, z, wood):
    a, b = y * cph - z * sph, y * sph + z * cph; return ((0.5 if wood else 0.0) + (a - py) / T, 0.5 + (b - pz) / T)
  rim = min(0.003, 0.22 * min(w, h))
  for end, row, sgn in ((0, rows[0], -1), (1, rows[-1], 1)):
    wood = burnt and end == 1
    inner = []
    for (y, z, inw, s, lid), v in zip(S, row):
      inner.append(bm.verts.new((v.co.x + sgn * rr.normal(0, 0.0004), v.co.y + inw[0] * rim, v.co.z + inw[1] * rim)))
    cy = sum(v.co.y for v in inner) / M; cz = sum(v.co.z for v in inner) / M; cx = sum(v.co.x for v in inner) / M + sgn * rr.normal(0, 0.0012)
    cen = bm.verts.new((cx, cy, cz))
    for i in range(M):
      i2 = (i + 1) % M; quad = (row[i], row[i2], inner[i2], inner[i]); tri = (inner[i], inner[i2], cen)
      if sgn < 0: quad = quad[::-1]; tri = tri[::-1]
      for vs, wd in ((quad, False), (tri, wood)):
        f = bm.faces.new(vs)
        for l in f.loops: l[uvl].uv = ring_uv(l.vert.co.y, l.vert.co.z, wd)
  _ab.ops.recalc_face_normals(bm, faces=bm.faces[:])
  me = bpy.data.meshes.new('charcoal'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('charcoal', me); bpy.context.collection.objects.link(o)
  for p in me.polygons: p.use_smooth = False                                                # sharp split edges
  me.materials.append(mat); return o, h


def charcoal(n, spread=0.14, seed=1, z0=0.0, mat=None):
  """n chunks of charcoal (3-8 cm, blocky split-wood sections, checked across the grain, ring-marked broken ends),
  about a third half-burnt with a brown end, scattered (gauss spread); the caller settles them (physics)"""
  from mathutils import Vector as _AV, Euler as _AE
  rr = _an.random.default_rng(seed); mat = mat or charcoal_material('charcoal', seed); out = []
  nb = max(1, int(round(n * float(_ao.environ.get('CHAR_BURNT', 0.3)))))
  for i in range(n):
    o, h = charcoal_chunk(rr, mat, burnt=i < nb)
    o.location = _AV((rr.normal(0, spread), rr.normal(0, spread), z0 + h / 2)); o.rotation_euler = _AE((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 6.28)))
    out.append(o)
  return out
