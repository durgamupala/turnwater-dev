# Era I stone + knapped-flint recipe (factory fix 21 Dec: quern read as a turned rotary millstone, hand_axe as a
# polished soap bar, knapping_kit's core as a smooth black ball). One procedural CPU build for every ground-stone and
# knapped item, so future flint/stone props share it:
#   python3 era1_stone.py OUT_DIR ITEM [ITEM ...]      ITEM = quern | hand_axe | knapping_kit     (system python, bpy 5.x)
# Method
#   knapped flint ("biface"/"core"/"flake"): a lens (two height fields over the outline, thin to a sharp edge) carved by
#     conchoidal scars. Every scar is a shallow concave dish struck from one point on the edge (a plane rising inward at
#     10-25 deg + a paraboloid dish + faint ripple rings around the point of impact); the surface is the MIN of the lens
#     and every dish, so neighbouring scars meet in crisp ridges (aretes) and a scar that bites below the midplane
#     notches the edge (the sinuous zigzag edge). Scars are added until no lens surface is left uncarved except a
#     cortex patch kept on purpose (butt of a hand axe, back of a core).
#   ground stone (saddle quern, rubbing stone): oval slab height field (rounded quarter-round edge, flat bedded base,
#     long worn dish), voxel-remeshed to an even skin, then pecked: Poly Haven CC0 rock_surface scan displacement and
#     colour sampled tri-planar per vertex, smoothed and slightly polished only inside the worn dish.
#   everything: high-res mesh with colour/roughness per vertex -> decimated low mesh (LOD0/1/2) -> Cycles CPU bake of
#     base colour (x baked AO), roughness and tangent normals -> glb (webp + meshopt via gltf-transform, low specular).
import bpy, bmesh, sys, os, math, json, random, subprocess, shutil
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
PH = os.environ.get('PH_DIR', '/tmp/ph1')          # Poly Haven CC0 2k jpgs: <asset>_Diffuse/_Displacement.jpg
NPX = os.environ.get('NPX', 'npx -y @gltf-transform/cli')

# ------------------------------------------------------------------ noise (numpy value noise, vectorised)
_PERM = {}
def vnoise(P, seed=0):
  if seed not in _PERM:
    g = np.random.default_rng(seed); p = g.permutation(256); _PERM[seed] = (np.concatenate([p, p, p]), g.uniform(-1, 1, 256))
  perm, val = _PERM[seed]
  Pi = np.floor(P).astype(np.int64); f = P - Pi; f = f * f * (3 - 2 * f); Pi &= 255
  def h(dx, dy, dz): return val[perm[perm[perm[Pi[:, 0] + dx] + Pi[:, 1] + dy] + Pi[:, 2] + dz]]
  x0 = h(0, 0, 0) * (1 - f[:, 0]) + h(1, 0, 0) * f[:, 0]; x1 = h(0, 1, 0) * (1 - f[:, 0]) + h(1, 1, 0) * f[:, 0]
  x2 = h(0, 0, 1) * (1 - f[:, 0]) + h(1, 0, 1) * f[:, 0]; x3 = h(0, 1, 1) * (1 - f[:, 0]) + h(1, 1, 1) * f[:, 0]
  y0 = x0 * (1 - f[:, 1]) + x1 * f[:, 1]; y1 = x2 * (1 - f[:, 1]) + x3 * f[:, 1]
  return y0 * (1 - f[:, 2]) + y1 * f[:, 2]
def fbm(P, freq, octs=4, seed=0, gain=0.5):
  out = np.zeros(len(P)); a = 1.0; t = 0
  for o in range(octs): out += a * vnoise(P * freq * 2 ** o + o * 17.3, seed + o); t += a; a *= gain
  return out / t

def load_tex(name, kind, lin=True):
  from PIL import Image
  im = np.asarray(Image.open(os.path.join(PH, '%s_%s.jpg' % (name, kind))).convert('RGB'), np.float32) / 255
  return im ** 2.2 if lin else im
def triplanar(tex, P, N, tile):
  """sample tex (H,W,C) tri-planar at points P (N,3) with normals N, tile = metres per texture repeat"""
  H, W = tex.shape[:2]; w = np.abs(N) ** 4; w /= w.sum(1, keepdims=True) + 1e-9; out = 0
  for ax, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):
    u = ((P[:, a] / tile) % 1.0 * W).astype(np.int64) % W; v = ((P[:, b] / tile) % 1.0 * H).astype(np.int64) % H
    out = out + tex[v, u] * w[:, ax:ax + 1]
  return out

# ------------------------------------------------------------------ mesh helpers
def mk_obj(name, V, F, coll=None):
  me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); F = np.asarray(F, np.int64)
  me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
  nl = F.shape[1]; me.loops.add(len(F) * nl); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
  me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', (np.arange(len(F)) * nl).astype(np.int32))
  me.update(calc_edges=True); me.validate()
  ob = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(ob); return ob

def grid_solid(X, Y, ZT, ZB):
  """closed mesh from two height fields on a grid; solid where ZT > ZB. Outside points collapse onto the mid surface
  and are shared by top and bottom, so the rim is welded (watertight, no side band)."""
  ny, nx = X.shape; ins = ZT > ZB; zm = np.where(ins, 0, (ZT + ZB) / 2)
  zt = np.where(ins, ZT, zm); zb = np.where(ins, ZB, zm)
  # vertex ids: top for every point that touches a kept quad; bottom only for inside points
  q = ins[:-1, :-1] | ins[1:, :-1] | ins[:-1, 1:] | ins[1:, 1:]
  used = np.zeros_like(ins); used[:-1, :-1] |= q; used[1:, :-1] |= q; used[:-1, 1:] |= q; used[1:, 1:] |= q
  tid = -np.ones((ny, nx), np.int64); tid[used] = np.arange(used.sum())
  bmask = used & ins; bid = tid.copy(); nb0 = used.sum(); bid[bmask] = nb0 + np.arange(bmask.sum())
  V = np.concatenate([np.stack([X[used], Y[used], zt[used]], 1), np.stack([X[bmask], Y[bmask], zb[bmask]], 1)])
  jj, ii = np.nonzero(q)
  a, b, c, d = (jj, ii), (jj, ii + 1), (jj + 1, ii + 1), (jj + 1, ii)
  FT = np.stack([tid[a], tid[b], tid[c], tid[d]], 1); FB = np.stack([bid[d], bid[c], bid[b], bid[a]], 1)
  F = np.concatenate([FT, FB])
  # split quads into triangles along the shorter diagonal-ish (fixed split) and drop degenerate ones
  T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
  T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
  return V, T

def outline_poly(fn, n=720):
  t = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.array([fn(a) for a in t])

def inside_dist(X, Y, poly):
  """unsigned distance to a closed polygon + inside mask (vectorised ray casting)"""
  P = np.stack([X.ravel(), Y.ravel()], 1); A = poly; B = np.roll(poly, -1, 0); D = np.full(len(P), 1e9); ins = np.zeros(len(P), bool)
  for k in range(0, len(A), 60):
    a = A[k:k + 60]; b = B[k:k + 60]; ab = b - a
    ap = P[:, None, :] - a[None]; t = np.clip((ap * ab[None]).sum(2) / (ab * ab).sum(1)[None], 0, 1)
    d = np.linalg.norm(ap - t[..., None] * ab[None], axis=2); D = np.minimum(D, d.min(1))
    cond = (a[None, :, 1] > P[:, None, 1]) != (b[None, :, 1] > P[:, None, 1])
    xint = a[None, :, 0] + (P[:, None, 1] - a[None, :, 1]) * ab[None, :, 0] / (ab[None, :, 1] + 1e-12)
    ins ^= ((P[:, None, 0] < xint) & cond).sum(1) % 2 == 1
  return D.reshape(X.shape), ins.reshape(X.shape)

def vattr(ob, name, arr):
  """per-vertex float colour attribute (linear)"""
  arr = np.asarray(arr, np.float32)
  if arr.ndim == 1: arr = np.repeat(arr[:, None], 3, 1)
  a = np.ones((len(arr), 4), np.float32); a[:, :3] = arr
  ca = ob.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', a.ravel())

def verts_np(ob):
  a = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(np.float64)
def normals_np(ob):
  a = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('normal', a); return a.reshape(-1, 3).astype(np.float64)
def set_verts(ob, V): ob.data.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); ob.data.update()

def activate(ob):
  bpy.context.view_layer.update()
  for o in bpy.context.view_layer.objects:
    if o is not None: o.select_set(False)
  ob.select_set(True); bpy.context.view_layer.objects.active = ob

def remesh(ob, size):
  m = ob.modifiers.new('rm', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = size; m.adaptivity = 0
  activate(ob); bpy.ops.object.modifier_apply(modifier='rm')

def smooth_verts(ob, iters, mask=None, fac=0.5):
  """laplacian smoothing restricted to mask (numpy over edges)"""
  V = verts_np(ob); E = np.empty(len(ob.data.edges) * 2, np.int32); ob.data.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
  deg = np.bincount(E.ravel(), minlength=len(V)).astype(np.float64)[:, None]
  m = np.ones(len(V)) if mask is None else mask
  for _ in range(iters):
    S = np.zeros_like(V); np.add.at(S, E[:, 0], V[E[:, 1]]); np.add.at(S, E[:, 1], V[E[:, 0]])
    V = V + fac * m[:, None] * (S / np.maximum(deg, 1) - V)
  set_verts(ob, V)

def hi_mat(name, img=None, tile=0.4, disp=None, bump=0.0008):
  """high-res material: base colour from vertex attribute 'col', roughness from 'rgh' (baked to the low mesh).
  img: a scan colour image box-projected in the shader (crisp at bake resolution); 'col' is then a tint multiplier.
  disp: scan height image as shader bump (baked into the normal map)"""
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'
  def boxtex(path, cs):
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    t.image.colorspace_settings.name = cs; t.projection = 'BOX'; t.projection_blend = 0.3; nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
  if img:
    t = boxtex(img, 'sRGB'); mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
    nt.links.new(t.outputs['Color'], mu.inputs['A']); nt.links.new(a.outputs['Color'], mu.inputs['B']); nt.links.new(mu.outputs['Result'], bs.inputs['Base Color'])
  else: nt.links.new(a.outputs['Color'], bs.inputs['Base Color'])
  if disp == 'noise':
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1 / tile; nz.inputs['Detail'].default_value = 6
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = bump
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
  elif disp:
    t = boxtex(disp, 'Non-Color'); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = bump; bp.inputs['Strength'].default_value = 1.0
    nt.links.new(t.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
  r = nt.nodes.new('ShaderNodeAttribute'); r.attribute_name = 'rgh'; sp = nt.nodes.new('ShaderNodeSeparateColor')
  nt.links.new(r.outputs['Color'], sp.inputs[0]); nt.links.new(sp.outputs[0], bs.inputs['Roughness'])
  return m

def make_low(hi, tris, name):
  lo = hi.copy(); lo.data = hi.data.copy(); lo.name = name; bpy.context.scene.collection.objects.link(lo)
  for ca in list(lo.data.color_attributes): lo.data.color_attributes.remove(ca)
  n = len(lo.data.polygons); m = lo.modifiers.new('dec', 'DECIMATE'); m.ratio = min(1.0, tris / max(1, n)); m.use_collapse_triangulate = True
  activate(lo); bpy.ops.object.modifier_apply(modifier='dec')
  lo.data.materials.clear(); return lo

def uv_unwrap(lo, margin=0.004):
  activate(lo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
  bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=margin, area_weight=0.0, scale_to_bounds=False)
  bpy.ops.object.mode_set(mode='OBJECT')
  for p in lo.data.polygons: p.use_smooth = True

def bake(his, lo, size, cage, name, ao_mix=0.55):
  """Cycles CPU bake of his -> lo: colour (x AO), roughness, tangent normal. Returns (col, rough, nrm) float arrays."""
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
  try: sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('BAKE_THREADS', '3'))
  except Exception: pass
  mat = bpy.data.materials.new(name + '_bake'); mat.use_nodes = True; lo.data.materials.clear(); lo.data.materials.append(mat)
  tn = mat.node_tree.nodes.new('ShaderNodeTexImage'); mat.node_tree.nodes.active = tn
  out = {}
  for kind, samples in (('DIFFUSE', 1), ('ROUGHNESS', 1), ('NORMAL', 1), ('AO', 24)):
    im = bpy.data.images.new('%s_%s' % (name, kind), size, size, alpha=False, float_buffer=True)
    if kind in ('NORMAL', 'ROUGHNESS', 'AO'): im.colorspace_settings.name = 'Non-Color'
    tn.image = im; sc.cycles.samples = samples
    activate(lo)
    for h in his: h.select_set(True)
    lo.select_set(True); bpy.context.view_layer.objects.active = lo
    kw = dict(type=kind, use_selected_to_active=True, cage_extrusion=cage, max_ray_distance=cage * 3, margin=16, margin_type='EXTEND')
    if kind == 'DIFFUSE': kw['pass_filter'] = {'COLOR'}
    if kind == 'NORMAL': kw['normal_space'] = 'TANGENT'
    bpy.ops.object.bake(**kw)
    out[kind] = np.array(im.pixels[:], np.float32).reshape(size, size, 4)[..., :3]
    print('BAKED', name, kind, out[kind].mean((0, 1)).round(3), flush=True)
  ao = out['AO'][..., :1]; col = out['DIFFUSE'] * (1 - ao_mix + ao_mix * ao)
  return col, out['ROUGHNESS'][..., 0], out['NORMAL']

def save_png(arr, path, srgb):
  from PIL import Image
  a = np.clip(arr, 0, 1)
  if srgb: a = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
  if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
  Image.fromarray((a[::-1] * 255 + 0.5).astype(np.uint8)).save(path)

def game_mat(name, d, base, rough, nrm):
  save_png(base, os.path.join(d, name + '_d.png'), True)
  orm = np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], -1); save_png(orm, os.path.join(d, name + '_r.png'), False)
  save_png(nrm, os.path.join(d, name + '_n.png'), False)
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  def tex(fn, cs):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, fn)); t.image.colorspace_settings.name = cs; return t
  t = tex(name + '_d.png', 'sRGB'); nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
  t = tex(name + '_r.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs['Color'], sp.inputs[0])
  nt.links.new(sp.outputs[1], bs.inputs['Roughness']); bs.inputs['Metallic'].default_value = 0.0
  t = tex(name + '_n.png', 'Non-Color'); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
  bs.inputs['Specular IOR Level'].default_value = 0.15
  return m

def lod_chain(lo0, base, ratios=(0.4, 0.14)):
  out = [lo0]; lo0.name = base + '_LOD0'; lo0.data.name = base + '_LOD0'
  for k, r in enumerate(ratios, 1):
    o = lo0.copy(); o.data = lo0.data.copy(); o.name = base + '_LOD%d' % k; o.data.name = o.name; bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = r; activate(o); bpy.ops.object.modifier_apply(modifier='dec'); out.append(o)
  return out

def export(objs, root_name, tw, path, root_obj=None):
  if root_obj: root, tw = root_obj
  else:
    root = bpy.data.objects.new(root_name, None); bpy.context.scene.collection.objects.link(root)
  if tw is not None: root['tw'] = json.dumps(tw) if not isinstance(tw, str) else tw
  for o in objs:
    if o.parent is None and o is not root: o.parent = root
  bpy.context.view_layer.update()
  for o in bpy.context.view_layer.objects:
    if o is not None: o.select_set(False)
  keep = [root] + list(root.children_recursive)
  for o in keep: o.select_set(True)
  raw = path[:-4] + '.raw.glb'
  bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', use_selection=True, export_extras=True, export_apply=True,
                            export_attributes=False, export_vertex_color='NONE', export_yup=True)
  t1 = path[:-4] + '.webp.glb'
  subprocess.run('%s webp %s %s --quality 90' % (NPX, raw, t1), shell=True, check=True, capture_output=True)
  subprocess.run('%s meshopt %s %s' % (NPX, t1, path), shell=True, check=True, capture_output=True)
  os.remove(t1)
  sys.path.insert(0, os.path.join(HERE, '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(path))
  print('EXPORTED', path, os.path.getsize(path))

def reset():
  bpy.ops.wm.read_factory_settings(use_empty=True)

# ================================================================== knapped flint
def flint_lens(L, W, H, seed, outline=None, Hb=None, res=0.00045, pts=None, ek=(2.9, 2.9), ep=(2.2, 2.2), lenticular=0):
  """grid + lens height fields for a teardrop/almond biface. Returns dict with X, Y, poly, dist, inside, lens top/bottom."""
  rnd = np.random.default_rng(seed)
  if outline is None:
    ph = rnd.uniform(0, 6.3, 4)
    def outline(a):   # s 0 butt .. 1 tip along +y; half-width sqrt(s)(1-s)^0.9 (max at 36 % from the butt)
      s = (1 - math.cos(a)) / 2; side = 1 if math.sin(a) >= 0 else -1
      w = W / 2 * (s ** 0.5 * (1 - s) ** 0.85) / 0.437 * (1 + 0.05 * math.sin(3 * a + ph[0]) + 0.03 * math.sin(5 * a + ph[1]))
      return (side * w + 0.004 * math.sin(a * 2 + ph[2]) * s, (s - 0.42) * L)
  poly = outline_poly(outline, 900)
  x0, y0 = poly.min(0) - 0.004; x1, y1 = poly.max(0) + 0.004
  X, Y = np.meshgrid(np.arange(x0, x1, res), np.arange(y0, y1, res))
  D, ins = inside_dist(X, Y, poly)
  e = np.where(ins, D, -D)
  s = np.clip((Y - poly[:, 1].min()) / (poly[:, 1].max() - poly[:, 1].min()), 0, 1)
  Hs = H(s) if callable(H) else H * np.ones_like(s); Hbs = Hb(s) if callable(Hb) else (Hs * 0.85 if Hb is None else Hb * np.ones_like(s))
  def lens(Hh, k, pw):
    E = k * Hh; u = np.clip(e / E, 0, 1); return Hh * (1 - (1 - u) ** pw)
  if lenticular:   # biface: each cross-section is a lens of two arcs (z = H (1 - (x/w)^2) across the local width), ends
    # rounded by the edge distance; no medial-axis crease, both faces convex (the distance-only lens makes a tent/pyramid)
    # row extents from the outline itself (exact crossings), not from the grid mask: mask extents step by one grid cell
    # from row to row and the lens then shows as fine stripes in the normal bake (seen 22 Dec)
    yr = Y[:, 0]; A_ = poly; B_ = np.roll(poly, -1, 0); xl = np.zeros(len(yr)); xr = np.zeros(len(yr))
    for j_, yy in enumerate(yr):
      cr_ = (A_[:, 1] - yy) * (B_[:, 1] - yy) <= 0; dy_ = B_[cr_, 1] - A_[cr_, 1]
      if cr_.any():
        xs_ = A_[cr_, 0] + (yy - A_[cr_, 1]) * (B_[cr_, 0] - A_[cr_, 0]) / np.where(np.abs(dy_) < 1e-12, 1e-12, dy_); xl[j_], xr[j_] = xs_.min(), xs_.max()
    c = ((xl + xr) / 2)[:, None]; w = np.maximum((xr - xl) / 2, res)[:, None]; uu = np.clip(1 - ((X - c) / w) ** 2, 0, 1)
    def lens(Hh, k, pw):
      ue = np.clip(e / lenticular, 0, 1); bw = np.clip((0.55 - s) / 0.2, 0, 1)   # butt end round (thick butt), tip end thin
      return np.minimum(Hh * uu, Hh * (bw * np.sqrt(1 - (1 - ue) ** 2) + (1 - bw) * (1 - (1 - ue) ** 2))) * ins
  z0 = np.zeros(X.shape, np.int32)
  return dict(X=X, Y=Y, poly=poly, e=e, ins=ins, s=s, top=lens(Hs, ek[0], ep[0]), bot=lens(Hbs, ek[1], ep[1]), res=res, top_sid=z0, bot_sid=z0.copy())

def carve(G, side, rnd, n_big, n_small, keep=None, beta=(0.12, 0.42), big=(0.022, 0.06), small=(0.006, 0.016), bite=(0.0004, 0.0016), cover_to=0.03,
          follow=False, ripple=0.00008, small_beta=(25, 40)):
  """carve conchoidal scars into G[side] ('top'|'bot'); returns scar id map and ripple-free dish depth map.
  keep(x, y) -> bool mask where no scar may start (cortex kept on purpose)
  follow: each scar is a dish cut INTO the lens (scar = lens + tilt + dish) instead of a plane rising from the edge, so
    the face keeps its lenticular convexity and scars only meet in shallow aretes (planes from every edge = a pyramid)"""
  X, Y, poly = G['X'], G['Y'], G['poly']; Z = G[side].copy(); lens = Z.copy(); sid = np.zeros(Z.shape, np.int32)
  # edge points + inward normals
  n = len(poly); tang = np.roll(poly, -1, 0) - np.roll(poly, 1, 0); tang /= np.linalg.norm(tang, axis=1, keepdims=True)
  inward = np.stack([-tang[:, 1], tang[:, 0]], 1); c = poly.mean(0)
  if ((c - poly) * inward).sum(1).mean() < 0: inward = -inward
  k = [0]
  def scar(i, size, tb):
    q = poly[i]; nn = inward[i]; tt = np.array([-nn[1], nn[0]])
    dx = X - q[0]; dy = Y - q[1]; d = dx * nn[0] + dy * nn[1]; lat = dx * tt[0] + dy * tt[1]
    lat2 = lat * (1 + 0.6 * rnd.uniform(-1, 1) * np.clip(d / size, 0, 1))          # scars fan out or narrow
    wid = size * rnd.uniform(0.55, 0.95); kap = rnd.uniform(0.035, 0.06) * size / (size / 2) ** 2   # dish depth 1-2 % of length
    zq = -rnd.uniform(*bite) * (1 if size > small[1] else 1.4)
    r = np.sqrt(d * d + lat * lat)
    zs = zq + tb * d + kap * ((d - size * 0.45) ** 2 + (lat2 * size / wid) ** 2) - kap * (size * 0.45) ** 2
    if follow:   # dish cut into the lens; deeper (x1.8) so facets and aretes read at 1-4 m; ripples faint, broken, near the strike
      zs = zq + tb * d + 1.8 * (kap * ((d - size * 0.45) ** 2 + (lat2 * size / wid) ** 2) - kap * (size * 0.45) ** 2) + lens
      lam = rnd.uniform(0.0018, 0.0035); ph = rnd.uniform(0, 6.3); brk = np.clip(0.6 + 0.8 * np.sin(lat / (0.3 * size) + ph) * np.sin(r / (0.45 * size) + 2 * ph), 0, 1)
      zs = zs + ripple * np.sin(2 * math.pi * (r + 0.0012 * np.sin(lat / 0.003 + ph)) / lam) * np.exp(-r / (0.55 * size)) * brk
    else:
      lam = rnd.uniform(0.0025, 0.004); zs = zs + ripple * np.sin(2 * math.pi * (r + 0.0015 * np.sin(lat / 0.004)) / lam + rnd.uniform(0, 6)) * np.exp(-r / size) * (0.5 + 0.5 * np.cos(r / lam * 0.7))   # ripple rings
    zs = np.where(d > -0.002, zs, 1.0)
    k[0] += 1; take = zs < Z; Z[take] = zs[take]; sid[take] = k[0]
  ok = np.ones(n, bool)
  if keep is not None: ok = ~keep(poly[:, 0], poly[:, 1])
  idx = np.nonzero(ok)[0]
  for j in range(n_big):
    i = idx[int((j + rnd.uniform(-0.3, 0.3)) / n_big * len(idx)) % len(idx)]; scar(i, rnd.uniform(*big), math.tan(math.radians(rnd.uniform(*beta) * 57.3)))
  # fill: wherever the lens is still uncarved (and not cortex), strike a scar from the nearest edge point
  mask_ok = G['ins'] if keep is None else (G['ins'] & ~keep(X, Y))
  for it in range(60):
    left = mask_ok & (sid == 0) & (G['e'] > 0.0015)
    frac = left.sum() / max(1, mask_ok.sum())
    if frac < cover_to: break
    jj, ii = np.nonzero(left); pick = rnd.integers(len(jj)); p = np.array([X[jj[pick], ii[pick]], Y[jj[pick], ii[pick]]])
    dd = np.linalg.norm(poly[idx] - p, axis=1); i = idx[np.argmin(dd + rnd.uniform(0, 0.01, len(dd)))]
    scar(i, max(big[0], min(big[1] * 1.2, dd.min() * rnd.uniform(1.6, 2.2))), math.tan(math.radians(rnd.uniform(*beta) * 57.3)))
  for j in range(n_small):   # edge retouch: small steep scars all round (the zigzag edge)
    i = idx[int((j + rnd.uniform(0, 1)) / n_small * len(idx)) % len(idx)]; scar(i, rnd.uniform(*small), math.tan(math.radians(rnd.uniform(*small_beta))))
  G[side] = Z; G[side + '_sid'] = sid; G[side + '_lens'] = lens
  return sid

def flint_colours(P, thick, sid, cortex, seed, tone=(0.17, 0.152, 0.128), per_scar=(0.8, 1.2)):
  """flint: grey-brown, cloudy, lighter honey translucency where thin; chalky cortex. Returns col, rough per vertex"""
  cloud = fbm(P, 45, 5, seed, 0.6); band = np.sin(P[:, 0] * 160 + P[:, 1] * 70 + 4 * fbm(P, 20, 3, seed + 3))
  mott = np.clip(fbm(P, 130, 3, seed + 4) * 2.2, -1, 1)                   # small cloudy spots inside the flint
  speck = np.clip(fbm(P, 700, 2, seed + 5) * 3 - 1.8, 0, 1)               # chalky inclusions
  base = np.array(tone)[None] * (0.78 + 0.5 * cloud[:, None] + 0.1 * band[:, None] + 0.14 * mott[:, None])
  base = base * (1 - 0.3 * speck[:, None]) + speck[:, None] * np.array((0.32, 0.29, 0.25))[None] * 0.3
  per = np.random.default_rng(seed).uniform(*per_scar, sid.max() + 2)[sid][:, None]   # each scar a slightly different tone (light catches it differently)
  base = base * per
  thin = np.clip(1 - thick / 0.004, 0, 1)[:, None]
  col = base * (1 - 0.6 * thin) + np.array((0.15, 0.115, 0.08))[None] * 0.6 * thin
  pit = np.clip(fbm(P, 220, 3, seed + 7) * 2.5 - 0.4, 0, 1)
  ctx = np.array((0.25, 0.21, 0.155))[None] * (0.8 + 0.3 * fbm(P, 60, 4, seed + 9)[:, None]) * (1 - 0.35 * pit[:, None])
  stain = np.clip(fbm(P, 15, 3, seed + 11) * 2, 0, 1)[:, None]; ctx = ctx * (1 - 0.3 * stain) + np.array((0.22, 0.13, 0.06))[None] * 0.3 * stain
  cm = np.clip(cortex, 0, 1)[:, None]; col = col * (1 - cm) + ctx * cm
  rough = 0.42 + 0.06 * fbm(P, 40, 3, seed + 13) + 0.04 * thin[:, 0]; rough = rough * (1 - cm[:, 0]) + (0.9 + 0.05 * pit) * cm[:, 0]
  return col, rough

def flint_solid(G, name, seed, cortex_fn=None, cortex_bump=0.0006, cortex_bot=False, per_scar=(0.8, 1.2)):
  """hi-res flint object from carved lens G; cortex = remaining lens surface where cortex_fn says so"""
  ZT, ZB = G['top'], -G['bot']; X, Y = G['X'], G['Y']
  ctop = np.zeros_like(ZT)
  if cortex_fn is not None:
    ctop = (G['top_sid'] == 0) & cortex_fn(X, Y) & G['ins']
    P = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
    bump = (fbm(P, 90, 4, seed + 21).reshape(X.shape) * 0.5 + 0.5) * cortex_bump
    ZT = ZT + np.where(ctop, bump, 0); ctop = ctop.astype(float)
  if cortex_bot:
    P = np.stack([X.ravel(), Y.ravel(), np.ones(X.size)], 1)
    ZB = ZB - (fbm(P, 90, 4, seed + 23).reshape(X.shape) * 0.5 + 0.5) * cortex_bump * ((G['bot_sid'] == 0) & G['ins'] & (G['e'] > 0.001))
  V, T = grid_solid(X, Y, ZT, ZB)
  ob = mk_obj(name, V, T)
  # per-vertex: thickness, scar id, cortex (look up back on the grid)
  res = G['res']; ii = np.clip(np.round((V[:, 0] - X[0, 0]) / res).astype(int), 0, X.shape[1] - 1); jj = np.clip(np.round((V[:, 1] - Y[0, 0]) / res).astype(int), 0, X.shape[0] - 1)
  thick = np.maximum(ZT - ZB, 0)[jj, ii]; top = V[:, 2] >= (ZT + ZB)[jj, ii] / 2
  sid = np.where(top, G['top_sid'][jj, ii], G['bot_sid'][jj, ii] + 1000); sid = np.unique(sid, return_inverse=True)[1]
  ctx = np.where(top, ctop[jj, ii], 1.0 if cortex_bot else 0.0)
  col, rough = flint_colours(V.astype(np.float64), thick, sid, ctx, seed, per_scar=per_scar)
  vattr(ob, 'col', col); vattr(ob, 'rgh', rough)
  for p in ob.data.polygons: p.use_smooth = True
  ob.data.materials.append(hi_mat(name + '_hi'))
  return ob

# ================================================================== items
GRIP_DOC = ("use_grip: where a right hand closes round the item. Origin = centre of the closed fist (on the grip axis, "
            "mid-thickness). Local axes (glTF, right-handed): +Y along the item toward its working end (tip / flame head), "
            "+Z out of the palm (the palm normal, from the palm into the item), +X = Y x Z (toward the wrist for a "
            "hammer grip). Game: item.matrix = handGrip * inverse(use_grip local matrix), where handGrip is the fist frame "
            "in hand_r space (t_man4: origin (-0.045, 0.10, 0.05), grip +Y = hand_r +Z, palm normal = hand_r -X).")

def grip_node(root, loc, rot_bl, tw_extra=None, name='use_grip'):
  """empty for a held item. rot_bl = Blender world 3x3 with columns (tip dir, -palm normal, x) mapped so that after the
  glTF y-up export the node's local +Y = tip direction and +Z = palm normal (see GRIP_DOC)."""
  e_ = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e_); e_.empty_display_size = 0.03
  e_.matrix_world = Matrix.Translation(Vector(loc)) @ Matrix(rot_bl).to_4x4()
  tw_ = {"use": "grip", "hand": "r", "axes": "+Y toward tip, +Z out of the palm, origin = fist centre", "doc": GRIP_DOC}
  tw_.update(tw_extra or {}); e_['tw'] = json.dumps(tw_); e_.parent = root; e_.matrix_parent_inverse = root.matrix_world.inverted()
  return e_

def grip_rot_bl(tip_bl, palm_bl):
  """Blender world rotation for a grip empty: glTF local +Y <- Blender local +Z, glTF local +Z <- Blender local -Y.
  So Blender local Z = tip, local Y = -palm normal, local X = Y x Z."""
  z = np.asarray(tip_bl, float); z /= np.linalg.norm(z); pn = np.asarray(palm_bl, float); pn = pn - z * (pn @ z); pn /= np.linalg.norm(pn)
  y = -pn; x = np.cross(y, z); return [[x[0], y[0], z[0]], [x[1], y[1], z[1]], [x[2], y[2], z[2]]]

def build_hand_axe(out_dir):
  """Acheulean-style flint biface: 16 cm teardrop, LENTICULAR section (round 2, 22 Dec: round 1 was a peaked
  pyramid side-on): both faces similar convex arcs, width:thickness ~3:1, thicker butt; ~50 shallow scars per face cut
  into the lens (follow=True) so the faces stay convex and meet the sinuous edge; a cortex patch on the butt; ripple
  rings strong enough for the normal bake; use_grip node at the butt for the right hand (GRIP_DOC)."""
  reset(); seed = 7; rnd = np.random.default_rng(seed)
  L, W = 0.162, 0.098
  prof = lambda s: (1 - 0.68 * np.clip((s - 0.3) / 0.7, 0, 1) ** 1.1) * (0.8 + 0.2 * np.clip(s / 0.2, 0, 1))
  G = flint_lens(L, W, lambda s: 0.0168 * prof(s), seed, Hb=lambda s: 0.0150 * prof(s), res=0.0003, lenticular=0.012)
  ymin = G['poly'][:, 1].min()
  def cortex(x, y):   # a cortex patch on the butt, top face, slightly off-centre
    return ((x + 0.008) / 0.026) ** 2 + ((y - ymin - 0.006) / 0.026) ** 2 < 1
  kw = dict(follow=True, beta=(-0.02, 0.05), big=(0.016, 0.042), small=(0.004, 0.011), bite=(0.0005, 0.0015), ripple=0.00005, small_beta=(8, 22))
  carve(G, "top", rnd, 50, 110, keep=cortex, **kw)
  carve(G, "bot", rnd, 50, 110, **kw)
  hi = flint_solid(G, 'hand_axe_hi', seed, cortex_fn=cortex, per_scar=(0.93, 1.07))
  # lie on a face: lowest point to 0
  V = verts_np(hi); V[:, 2] -= V[:, 2].min(); set_verts(hi, V)
  print('HI', len(hi.data.polygons), 'dims', [round(x, 3) for x in hi.dimensions])
  # grip: 4.5 cm up from the butt end (the butt fills the fist, the tip stands out past the thumb), mid-thickness;
  # palm against the bottom face (+Z Blender = palm normal), tip +Y Blender
  yb = V[:, 1].min(); band = np.abs(V[:, 1] - (yb + 0.045)) < 0.003; gz = (V[band, 2].max() + V[band, 2].min()) / 2; gx = (V[band, 0].max() + V[band, 0].min()) / 2
  lo = make_low(hi, 16000, 'hand_axe_low'); uv_unwrap(lo, 0.003)
  col, rough, nrm = bake([hi], lo, int(os.environ.get('AXE_TEX', 2048)), 0.0015, 'hand_axe')
  m = game_mat('hand_axe flint knapped', out_dir, col, rough, nrm); lo.data.materials.clear(); lo.data.materials.append(m)
  bpy.data.objects.remove(hi)
  lods = lod_chain(lo, 'hand_axe', (0.33, 0.1))
  root = bpy.data.objects.new('hand_axe', None); bpy.context.scene.collection.objects.link(root)
  for o in lods: o.parent = root
  grip_node(root, (gx, yb + 0.045, gz), grip_rot_bl((0, 1, 0), (0, 0, 1)), {"thickness_m": round(float(np.ptp(V[band, 2])), 4)})
  tw = {"kind": "item", "era": "I", "type": "hand_axe", "form": "Acheulean flint biface, teardrop, lenticular section (both faces convex, ~3:1), cortex butt",
        "held": {"node": "use_grip", "hand": "r", "grip": "power grip round the butt, tip out past the thumb"},
        "sources": "procedural knapping (props/era1_stone.py)", "materials": ["flint (baked)"]}
  export([root], 'hand_axe', None, os.path.join(out_dir, 'hand_axe.glb'), root_obj=(root, tw))

def build_quern(out_dir):
  """Neolithic saddle quern: 56 x 33 x 12 cm oval slab of coarse grey-brown stone with a long worn dish, pecked sides,
  flat bedded base; loaf-shaped rubbing stone resting across the dish; a little flour dust and grain in the hollow."""
  reset(); seed = 3; rnd = np.random.default_rng(seed)
  diff = load_tex('rock_surface', 'Diffuse'); disp = load_tex('rock_surface', 'Displacement', lin=False)[..., 0]
  diff2 = load_tex('worn_rock_natural_01', 'Diffuse')
  Lq, Wq, Hq = 0.56, 0.34, 0.105; ph = rnd.uniform(0, 6.3, 6)
  def outline(a):
    r = 1 + 0.06 * math.sin(2 * a + ph[0]) + 0.045 * math.sin(3 * a + ph[1]) + 0.025 * math.sin(5 * a + ph[2]) + 0.012 * math.sin(9 * a + ph[3])
    sx = 1 - 0.07 * math.cos(a)   # one end a little narrower (the far end of a saddle quern)
    return (math.cos(a) * Lq / 2 * r, math.sin(a) * Wq / 2 * r * sx)
  res = 0.002; poly = outline_poly(outline, 600)
  X, Y = np.meshgrid(np.arange(poly[:, 0].min() - 0.006, poly[:, 0].max() + 0.006, res), np.arange(poly[:, 1].min() - 0.006, poly[:, 1].max() + 0.006, res))
  D, ins = inside_dist(X, Y, poly); e = np.where(ins, D, -D)
  R = 0.075; u = np.clip(e / R, 0, 1)
  Ht = Hq * (1 + 0.06 * X / (Lq / 2)) * (1 - 0.04 * (Y / (Wq / 2)) ** 2)   # a little higher at the far end
  top = Ht * (1 - (1 - u) ** 2) ** 0.62                                   # quarter-round rim, steep sides down to the base
  # the worn dish: long saddle trough along x, concave both ways, depth 2.4 cm, flat-ish floor, soft shoulders
  xd = X / (Lq / 2 * 0.80); yd = Y / (Wq / 2 * 0.8); rr = np.sqrt(xd ** 2 * 1.0 + yd ** 2)
  dish = 0.028 * np.clip(1 - rr ** 2.6, 0, 1) ** 0.9 * (1 - 0.15 * xd)
  top = top - dish * ins
  P2 = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
  top = top + (fbm(P2, 9, 3, seed).reshape(X.shape) * 0.004) * u * (1 - np.clip(dish / 0.01, 0, 1))
  bot = np.where(ins, 0.0, 1.0)
  # grains and flour in the low end of the hollow (grain: 6 x 3 mm swellings)
  gx = rnd.uniform(-0.17, -0.02, 24); gy = rnd.normal(0, 0.04, 24); ga = rnd.uniform(0, 3.14, 24); grain = np.zeros_like(X)
  for x_, y_, a_ in zip(gx, gy, ga):
    dx, dy = X - x_, Y - y_; p_ = dx * math.cos(a_) + dy * math.sin(a_); q_ = -dx * math.sin(a_) + dy * math.cos(a_)
    grain = np.maximum(grain, 0.0016 * np.sqrt(np.clip(1 - (p_ / 0.003) ** 2 - (q_ / 0.0016) ** 2, 0, 1)))
  topg = top + grain
  V, T = grid_solid(X, Y, topg, np.where(ins, 0.0, topg + 1e-4))
  q = mk_obj('quern_hi', V, T); remesh(q, 0.0014)
  P = verts_np(q); N = normals_np(q)
  # look-ups back on the grid
  ii = np.clip(np.round((P[:, 0] - X[0, 0]) / res).astype(int), 0, X.shape[1] - 1); jj = np.clip(np.round((P[:, 1] - Y[0, 0]) / res).astype(int), 0, X.shape[0] - 1)
  wd = np.clip(dish[jj, ii] / 0.006, 0, 1) * (N[:, 2] > 0.6)          # worn grinding surface
  gr = np.clip(grain[jj, ii] / 0.0008, 0, 1) * (N[:, 2] > 0.2)
  side = N[:, 2] > -0.6                                                # base stays flat
  dd = triplanar(disp[..., None], P, N, 0.35)[:, 0]
  peck = np.clip(-fbm(P, 260, 2, seed + 4), 0, 1) ** 1.5               # pecking pits on the dressed sides
  amp = (0.0022 * (dd - 0.5) - 0.0012 * peck) * (1 - 0.85 * wd) * side * (1 - gr)
  P = P + N * amp[:, None]; set_verts(q, P); smooth_verts(q, 2, mask=wd * 0.8, fac=0.5)
  P = verts_np(q); P[:, 2] -= P[:, 2].min(); set_verts(q, P)
  # colour: grey-brown scan, warmer sandy where worn; dish slightly lighter (fresh abraded grains), flour dust lowest
  c1 = triplanar(diff, P, N, 0.42); c2 = triplanar(diff2, P, N, 0.5); c2 = c2.mean(1, keepdims=True) * 0.55 + c2 * 0.45
  mix = np.clip(fbm(P, 5, 3, seed + 6) * 1.5 + 0.35, 0, 1)[:, None]
  col = (c1 * (1 - 0.3 * mix) + c2 * 0.5 * 0.3 * mix) * 1.0; col = col.mean(1, keepdims=True) * 0.3 + col * 0.7   # grey-brown, not orange
  col = col * (1 + 0.12 * wd[:, None])
  lowend = np.clip((-P[:, 0] - 0.02) / 0.12, 0, 1) * wd * np.clip(fbm(P, 30, 3, seed + 8) * 1.6 + 0.4, 0, 1)
  flour = np.array((0.30, 0.26, 0.20))[None]; col = col * (1 - 0.55 * lowend[:, None]) + flour * 0.55 * lowend[:, None]
  col = col * (1 - gr[:, None]) + np.array((0.26, 0.18, 0.085))[None] * gr[:, None]
  col = col * (1 - 0.25 * peck[:, None] * (1 - wd[:, None]))
  # earth stain round the bedded foot
  foot = np.clip(1 - P[:, 2] / 0.025, 0, 1)[:, None]; col = col * (1 - 0.35 * foot) + np.array((0.08, 0.06, 0.04))[None] * 0.35 * foot
  rough = 0.86 - 0.22 * wd + 0.05 * fbm(P, 50, 2, seed + 9) - 0.1 * lowend * 0 + 0.05 * gr
  QIMG = os.path.join(PH, 'rock_surface_Diffuse.jpg'); QDSP = os.path.join(PH, 'rock_surface_Displacement.jpg')
  vattr(q, 'col', np.clip(col / (c1 + 0.004), 0, 4)); vattr(q, 'rgh', rough); q.data.materials.append(hi_mat('quern_hi', QIMG, 0.42, QDSP, 0.0007))
  for p_ in q.data.polygons: p_.use_smooth = True
  # ---- rubbing stone (handstone): loaf 26 x 11 x 6.5 cm, worn flat-convex underside, rough domed back; lies across the dish
  Lr, Wr, Hr = 0.205, 0.102, 0.058; ph2 = rnd.uniform(0, 6.3, 4)
  def outline_r(a):
    r = 1 + 0.04 * math.sin(2 * a + ph2[0]) + 0.03 * math.sin(3 * a + ph2[1])
    c = math.cos(a); s_ = math.sin(a); sq = 2.6   # loaf: superellipse, square-ish ends
    return (np.sign(c) * abs(c) ** (2 / sq) * Lr / 2 * r, np.sign(s_) * abs(s_) ** (2 / sq) * Wr / 2 * r)
  rres = 0.0012; polr = outline_poly(outline_r, 400)
  Xr, Yr = np.meshgrid(np.arange(polr[:, 0].min() - 0.004, polr[:, 0].max() + 0.004, rres), np.arange(polr[:, 1].min() - 0.004, polr[:, 1].max() + 0.004, rres))
  Dr, insr = inside_dist(Xr, Yr, polr); er = np.where(insr, Dr, -Dr)
  # its worn underside has taken the shape of the dish it grinds in (handstones wear to fit their quern): sample the
  # quern's top under every point of the stone, lift the rim of the underside a little (rounded edges)
  yaw = math.radians(84); cx, cy = 0.06, 0.005
  Xw = math.cos(yaw) * Xr - math.sin(yaw) * Yr + cx; Yw = math.sin(yaw) * Xr + math.cos(yaw) * Yr + cy
  qi = np.clip(np.round((Xw - X[0, 0]) / res).astype(int), 0, X.shape[1] - 1); qj = np.clip(np.round((Yw - Y[0, 0]) / res).astype(int), 0, X.shape[0] - 1)
  zq = top[qj, qi]; zref = zq[insr].min()
  ur = np.clip(er / 0.015, 0, 1)
  botr = (zq - zref) + 0.005 * (1 - ur) ** 2
  topr = botr + Hr * (1 - (1 - np.clip(er / 0.045, 0, 1)) ** 2) ** 0.5 * (1 - 0.15 * (Xr / (Lr / 2)) ** 2)
  topr = np.where(insr, topr, botr - 1e-4)
  V, T = grid_solid(Xr, Yr, topr, botr); rs = mk_obj('rubber_hi', V, T); remesh(rs, 0.0014)
  P = verts_np(rs); N = normals_np(rs)
  wr_ = np.clip((-N[:, 2] - 0.5) / 0.3, 0, 1)                          # worn grinding face underneath
  dd = triplanar(disp[..., None], P + 3.1, N, 0.3)[:, 0]; peck = np.clip(-fbm(P, 300, 2, seed + 14), 0, 1) ** 1.5
  P = P + N * ((0.0016 * (dd - 0.5) - 0.0009 * peck) * (1 - 0.9 * wr_))[:, None]; set_verts(rs, P)
  # place: rotate across the trough (long axis along y), find the height where it rests in the dish without touching through
  Rm = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
  P = P @ Rm.T + np.array([cx, cy, zref - 0.005])
  Pq = verts_np(q)
  # quern surface height under each rubber vertex: max quern z in a 3 mm column
  from collections import defaultdict
  key = lambda p: (np.round(p[:, 0] / 0.003).astype(int), np.round(p[:, 1] / 0.003).astype(int))
  kq = key(Pq); zmax = defaultdict(lambda: -1.0)
  order = np.argsort(Pq[:, 2])
  for a_, b_, z_ in zip(kq[0][order], kq[1][order], Pq[order, 2]): zmax[(a_, b_)] = z_
  kr = key(P); need = max(zmax[(a_, b_)] - z_ for a_, b_, z_ in zip(kr[0], kr[1], P[:, 2]))
  P[:, 2] += need + 0.0007; set_verts(rs, P); N = normals_np(rs)
  c1 = triplanar(diff, P, N, 0.42) * 0.95; c1 = c1.mean(1, keepdims=True) * 0.3 + c1 * 0.7; c1 = c1 * (1 + 0.1 * wr_[:, None])
  colr = c1 * (1 - 0.2 * peck[:, None] * (1 - wr_[:, None]))
  dust = wr_ * np.clip(fbm(P, 25, 3, seed + 15) + 0.2, 0, 1); colr = colr * (1 - 0.4 * dust[:, None]) + np.array((0.30, 0.26, 0.2))[None] * 0.4 * dust[:, None]
  vattr(rs, 'col', np.clip(colr / (triplanar(diff, P, N, 0.42) + 0.004), 0, 4)); vattr(rs, 'rgh', 0.85 - 0.2 * wr_); rs.data.materials.append(bpy.data.materials['quern_hi'])
  for p_ in rs.data.polygons: p_.use_smooth = True
  print('HI quern', len(q.data.polygons), 'rubber', len(rs.data.polygons), 'dims', [round(x, 3) for x in q.dimensions], 'rubber z', round(need, 4))
  lq = make_low(q, 9000, 'q_low'); lr = make_low(rs, 2600, 'r_low')
  activate(lq); lr.select_set(True); bpy.ops.object.join(); lo = lq; uv_unwrap(lo, 0.003)
  col, rough, nrm = bake([q, rs], lo, 2048, 0.004, 'quern')
  m = game_mat('quern sandstone stone matte', out_dir, col, rough, nrm); lo.data.materials.clear(); lo.data.materials.append(m)
  bpy.data.objects.remove(q); bpy.data.objects.remove(rs)
  lods = lod_chain(lo, 'quern', (0.35, 0.1))
  tw = {"kind": "item", "era": "I", "type": "quern", "form": "saddle quern: oval stone slab with a long worn dish + loaf rubbing stone (handstone) resting across it",
        "state": "in use: flour dust and a few grains in the low end of the hollow", "bedded_m": 0.015,
        "sources": "Poly Haven CC0 rock_surface + worn_rock_natural_01 scans, procedural form (props/era1_stone.py)", "materials": ["rock_surface (scan)", "worn_rock_natural_01 (scan)"]}
  export(lods, 'quern', tw, os.path.join(out_dir, 'quern.glb'))

def rest_on(P, hz, clear=0.0006, cell=0.003):
  """lift points P (N,3) so the lowest touches the surface z = hz(x, y) with a small clearance; returns lifted P"""
  need = (hz(P[:, 0], P[:, 1]) - P[:, 2]).max(); P = P.copy(); P[:, 2] += need + clear; return P

def split_parts(lo, names):
  """split a joined low mesh by its integer face attribute 'part' into one object per part (same material/UVs)"""
  out = []
  for k, nm in enumerate(names):
    o = lo.copy(); o.data = lo.data.copy(); o.name = nm; o.data.name = nm; bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data); lay = bm.faces.layers.int.get('part')
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] != k], context='FACES')
    bm.to_mesh(o.data); bm.free(); out.append(o)
  bpy.data.objects.remove(lo); return out

def tag_part(ob, k):
  a = ob.data.attributes.new('part', 'INT', 'FACE'); a.data.foreach_set('value', np.full(len(ob.data.polygons), k, np.int32))

def build_knapping_kit(out_dir):
  """a flint knapper's spot: a soft scraped hide (irregular outline, thin rolled edges lying on the ground), a part-worked
  flint core (cortex back, conchoidal scars), flakes and chips struck off it, an antler billet (soft hammer, tines cut
  off) and a quartzite hammerstone. Nodes and use markers as the shipped kit (camp.py) so the game's use points hold."""
  reset(); seed = 11; rnd = np.random.default_rng(seed); his = []; lows = []; names = []
  # ---------------------------------------------------------------- hide
  ph = rnd.uniform(0, 6.3, 8); RX, RY = 0.39, 0.29
  def hout(a):
    lobe = sum(0.16 * math.exp(-((math.atan2(math.sin(a - c), math.cos(a - c))) / 0.16) ** 2) for c in (0.75, -0.75, 2.45, -2.45))
    neck = 0.10 * math.exp(-((math.atan2(math.sin(a), math.cos(a))) / 0.22) ** 2) - 0.05 * math.exp(-((math.atan2(math.sin(a - math.pi), math.cos(a - math.pi))) / 0.3) ** 2)
    r = 0.84 + lobe + neck + 0.07 * math.sin(3 * a + ph[0]) + 0.04 * math.sin(5 * a + ph[4]) + 0.03 * math.sin(7 * a + ph[1]) + 0.012 * math.sin(17 * a + ph[2]) + 0.006 * math.sin(31 * a + ph[3])
    return (math.cos(a) * RX * r, math.sin(a) * RY * r)
  hres = 0.0016; poly = outline_poly(hout, 900)
  X, Y = np.meshgrid(np.arange(poly[:, 0].min() - 0.005, poly[:, 0].max() + 0.005, hres), np.arange(poly[:, 1].min() - 0.005, poly[:, 1].max() + 0.005, hres))
  D, ins = inside_dist(X, Y, poly); e = np.where(ins, D, -D)
  P2 = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
  ang = np.arctan2(Y / RY, X / RX); curlamp = np.clip(fbm(np.stack([np.cos(ang).ravel() * 1.5, np.sin(ang).ravel() * 1.5, np.full(X.size, 3.0)], 1), 1, 3, seed + 1).reshape(X.shape) * 2.2 - 0.25, 0, 1)
  curl = 0.02 * curlamp * np.clip(1 - e / 0.035, 0, 1) ** 2.2                  # a few stretches of edge roll up, the rest lies flat
  wr = 1 - np.abs(fbm(P2, 3.5, 3, seed + 2).reshape(X.shape)); wr = np.clip((wr - 0.65) / 0.35, 0, 1) ** 2 * 0.004 * np.clip(e / 0.03, 0, 1)   # soft creases
  sag = 0.002 * (fbm(P2, 4, 2, seed + 3).reshape(X.shape) * 0.5 + 0.5)
  base = curl + wr + sag * np.clip(e / 0.05, 0, 1); base -= base[ins].min()
  thick = 0.0032 * np.clip(e / 0.008, 0, 1) ** 0.6
  ZT = np.where(ins, base + thick, base); ZB = np.where(ins, base, base + 1e-5)
  V, T = grid_solid(X, Y, ZT, ZB); hide = mk_obj('hide_hi', V, T)
  ii = np.clip(np.round((V[:, 0] - X[0, 0]) / hres).astype(int), 0, X.shape[1] - 1); jj = np.clip(np.round((V[:, 1] - Y[0, 0]) / hres).astype(int), 0, X.shape[0] - 1)
  top = V[:, 2] >= (ZT + ZB)[jj, ii] / 2 + 1e-6; ev = e[jj, ii]; Pv = V.astype(np.float64)
  f = fbm(Pv, 9, 5, seed + 4); g = fbm(Pv * np.array([1, 6, 1]), 25, 3, seed + 5)   # scrape streaks run across the hide
  smoke = np.clip(fbm(Pv, 3, 3, seed + 6) * 1.8, 0, 1)
  flesh = np.array((0.17, 0.115, 0.07))[None] * (0.78 + 0.4 * f[:, None] + 0.1 * g[:, None]) * (1 - 0.45 * smoke[:, None])
  spot = np.clip(fbm(Pv, 60, 2, seed + 7) * 3 - 1.7, 0, 1)[:, None]; flesh = flesh * (1 - 0.35 * spot)
  stain = np.clip(fbm(Pv, 6, 4, seed + 10) * 2.5 - 0.2, 0, 1)[:, None]; flesh = flesh * (1 - 0.45 * stain) + np.array((0.09, 0.05, 0.025))[None] * 0.25 * stain   # fat/smoke stains
  dust = np.clip(1 - np.hypot(Pv[:, 0] + 0.06, Pv[:, 1] - 0.03) / 0.2, 0, 1) * np.clip(fbm(Pv, 40, 3, seed + 8) + 0.3, 0, 1)   # flint dust round the core
  flesh = flesh * (1 - 0.3 * dust[:, None]) + np.array((0.26, 0.25, 0.23))[None] * 0.3 * dust[:, None]
  rim = np.clip(1 - ev / 0.006, 0, 1)[:, None]; hair = np.array((0.075, 0.052, 0.032))[None] * (0.8 + 0.4 * fbm(Pv, 150, 2, seed + 9)[:, None])
  col = np.where(top[:, None], flesh * (1 - rim * 0.7) + hair * rim * 0.7, hair)
  LW = os.path.join(PH, 'leather_white_Diffuse.jpg')   # Poly Haven CC0 leather_white: the grain; colour is the tint over its mean
  vattr(hide, 'col', col / np.array((0.309, 0.295, 0.218))[None]); vattr(hide, 'rgh', np.where(top, 0.86 + 0.06 * f, 0.9)); hide.data.materials.append(hi_mat('hide_hi', LW, 0.22, LW, 0.0005))
  for p_ in hide.data.polygons: p_.use_smooth = True
  def hz(x, y):   # hide top under (x, y)
    i_ = np.clip(np.round((x - X[0, 0]) / hres).astype(int), 0, X.shape[1] - 1); j_ = np.clip(np.round((y - Y[0, 0]) / hres).astype(int), 0, X.shape[0] - 1)
    i2 = np.clip(i_ + 1, 0, X.shape[1] - 1); j2 = np.clip(j_ + 1, 0, X.shape[0] - 1); i0 = np.clip(i_ - 1, 0, None); j0 = np.clip(j_ - 1, 0, None)
    return np.maximum.reduce([ZT[j_, i_], ZT[j2, i_], ZT[j0, i_], ZT[j_, i2], ZT[j_, i0]])
  his.append(hide); names.append('hide_pad'); lows.append(make_low(hide, 7000, 'hide_low'))
  # ---------------------------------------------------------------- flint core (cortex back, worked top)
  CORE = np.array([-0.06, 0.03])
  def core_out(a):
    r = 1 + 0.08 * math.sin(2 * a + 1.0) + 0.05 * math.sin(3 * a + 2.0)
    return (math.cos(a) * 0.05 * r, math.sin(a) * 0.04 * r)
  G = flint_lens(0, 0, lambda s_: 0.03 + 0 * s_, seed + 20, outline=core_out, Hb=lambda s_: 0.018 + 0 * s_, res=0.0004, ek=(1.0, 1.0), ep=(2.6, 2.2))
  keepc = lambda x, y: (x - 0.03) ** 2 / 0.03 ** 2 + (y + 0.01) ** 2 / 0.035 ** 2 < 1    # cortex left on one shoulder
  carve(G, 'top', rnd, 22, 30, keep=keepc, beta=(0.75, 1.05), big=(0.025, 0.05), small=(0.006, 0.012), bite=(0.001, 0.003), cover_to=0.05)
  core = flint_solid(G, 'core_hi', seed + 20, cortex_fn=keepc, cortex_bump=0.0012, cortex_bot=True)
  V = verts_np(core); V[:, 2] -= V[:, 2].min(); V[:, :2] += CORE; V = rest_on(V, hz); set_verts(core, V)
  his.append(core); names.append('flint_core'); lows.append(make_low(core, 3500, 'core_low'))
  # ---------------------------------------------------------------- flakes + chips
  placed = [(CORE, 0.065), (np.array([0.16, -0.07]), 0.07), (np.array([0.07, 0.11]), 0.05), (np.array([0.0, 0.14]), 0.05), (np.array([0.14, 0.07]), 0.05)]
  def spot(rmin, rmax, cl):
    for _ in range(200):
      a = rnd.uniform(0, 6.3); r = rnd.uniform(rmin, rmax); p = CORE + np.array([math.cos(a) * r * 1.2, math.sin(a) * r])
      if all(np.linalg.norm(p - q) > cl + rq for q, rq in placed) and abs(p[0]) < 0.3 and abs(p[1]) < 0.2: placed.append((p, cl)); return p
    return None
  FL = []; nfl = 0
  for k in range(21):
    big_ = k < 9; L = rnd.uniform(0.035, 0.07) if big_ else rnd.uniform(0.01, 0.02); W = L * rnd.uniform(0.5, 0.8)
    pos = spot(0.07, 0.2, L * 0.55) if big_ else spot(0.05, 0.24, L * 0.6)
    if pos is None: continue
    ph_ = rnd.uniform(0, 6.3, 3)
    def fo(a, L=L, W=W, ph_=ph_):
      s_ = (1 - math.cos(a)) / 2; side = 1 if math.sin(a) >= 0 else -1
      w = W / 2 * (0.35 + 0.65 * math.sin(math.pi * min(1, s_ * 1.15)) ** 0.7) * (1 + 0.1 * math.sin(3 * a + ph_[0]) + 0.05 * math.sin(7 * a + ph_[1]))
      return (side * w, (s_ - 0.5) * L)
    Gf = flint_lens(L, W, lambda s_: L * 0.11 * (1 - 0.7 * s_) + 0.0004, seed + 100 + k, outline=fo, Hb=lambda s_: L * 0.03 * (1 - s_) + 0.0002, res=0.00025 if big_ else 0.00018, ek=(3.0, 4.0))
    carve(Gf, 'top', rnd, rnd.integers(2, 4), 6 if big_ else 2, beta=(0.25, 0.45), big=(L * 0.5, L * 0.9), small=(L * 0.08, L * 0.15), bite=(0.0001, 0.0004), cover_to=0.6 if rnd.random() < 0.3 else 0.15)
    fl = flint_solid(Gf, 'flake_hi_%d' % k, seed + 100 + k, cortex_fn=(lambda x, y: np.ones_like(x, bool)) if rnd.random() < 0.3 else None, cortex_bump=0.0003)
    V = verts_np(fl)
    if rnd.random() < 0.25: V[:, 2] = -V[:, 2]; fl.data.flip_normals()       # some lie ventral face up
    a_ = rnd.uniform(0, 6.3); Rm = np.array([[math.cos(a_), -math.sin(a_), 0], [math.sin(a_), math.cos(a_), 0], [0, 0, 1]])
    V = V @ Rm.T; V[:, 2] -= V[:, 2].min(); V[:, :2] += pos; V = rest_on(V, hz, 0.0004); set_verts(fl, V); FL.append(fl); nfl += big_
  activate(FL[0])
  for o in FL[1:]: o.select_set(True)
  bpy.ops.object.join(); flakes = bpy.context.view_layer.objects.active; flakes.name = 'flakes_hi'
  his.append(flakes); names.append('flint_flakes'); lows.append(make_low(flakes, 4200, 'flakes_low'))
  # ---------------------------------------------------------------- antler billet: red-deer beam, burr end = striking head, tines sawn off
  NT, NA = 140, 28; Lb = 0.27; t = np.linspace(0, 1, NT)
  path = np.stack([0.05 + (t - 0.5) * Lb * 0.97, 0.115 + 0.035 * np.sin(math.pi * t) - 0.01 * t, np.zeros(NT)], 1)
  a0 = math.radians(-24); Ra = np.array([[math.cos(a0), -math.sin(a0), 0], [math.sin(a0), math.cos(a0), 0], [0, 0, 1]])
  path = (path - path.mean(0)) @ Ra.T + np.array([0.06, 0.12, 0])
  rad = 0.0165 - 0.004 * t + 0.0065 * np.exp(-((t - 0.035) / 0.018) ** 2)          # burr ring near the head
  tan_ = np.gradient(path, axis=0); tan_ /= np.linalg.norm(tan_, axis=1, keepdims=True)
  up = np.array([0, 0, 1.0]); nrm = np.cross(tan_, up); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True); bnm = np.cross(nrm, tan_)
  phi = np.linspace(0, 2 * math.pi, NA, endpoint=False)
  def tube(path, rad, tan_, nrm, bnm):
    V = []; F = []; n = len(path)
    for i in range(n):
      for j in range(NA): V.append(path[i] + rad[i] * (math.cos(phi[j]) * nrm[i] + math.sin(phi[j]) * bnm[i]))
    for i in range(n - 1):
      for j in range(NA): F.append((i * NA + j, i * NA + (j + 1) % NA, (i + 1) * NA + (j + 1) % NA, (i + 1) * NA + j))
    c0 = len(V); V.append(path[0]); c1 = len(V); V.append(path[-1])
    for j in range(NA): F.append((c0, (j + 1) % NA, j, j)); F.append((c1, (n - 1) * NA + j, (n - 1) * NA + (j + 1) % NA, (n - 1) * NA + j))
    F = [f if f[2] != f[3] else f[:3] for f in F]; return np.array(V), F
  Vb, Fb = tube(path, rad, tan_, nrm, bnm)
  tris = [];
  for f in Fb: tris += [f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
  allV = [Vb]; allF = [np.array(tris)]; off = len(Vb)
  for ts, side, ln in ((0.3, 1, 0.026), (0.62, -1, 0.02)):                    # tine stubs, sawn flat
    i = int(ts * (NT - 1)); d = 0.6 * side * nrm[i] + 0.12 * up + 0.65 * tan_[i]; d /= np.linalg.norm(d)
    tt = np.linspace(0, 1, 12); sp = path[i][None] + (tt[:, None] * (ln + rad[i])) * d[None]; sr = 0.0105 - 0.002 * tt
    st = np.repeat(d[None], 12, 0); sn = np.cross(st, up); sn /= np.linalg.norm(sn, axis=1, keepdims=True); sb = np.cross(sn, st)
    Vs, Fs = tube(sp, sr, st, sn, sb); tr = []
    for f in Fs: tr += [f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
    allV.append(Vs); allF.append(np.array(tr) + off); off += len(Vs)
  bill = mk_obj('billet_hi', np.concatenate(allV), np.concatenate(allF)); remesh(bill, 0.0009)
  P = verts_np(bill); N = normals_np(bill)
  # antler surface: long furrows + pearling knobs, smoother and polished toward the striking head
  dd = np.linalg.norm(P[:, None, :2] - path[None, ::4, :2], axis=2); tv = t[::4][dd.argmin(1)]
  q = P - path[::4][dd.argmin(1)]; ang = np.arctan2((q * bnm[::4][dd.argmin(1)]).sum(1), (q * nrm[::4][dd.argmin(1)]).sum(1))
  furrow = np.sin(ang * 9 + 3 * fbm(P, 30, 3, seed + 30)) * 0.5 + 0.5
  pearl = np.clip(fbm(P, 220, 2, seed + 31) * 2.5 - 0.6, 0, 1) * np.clip((tv - 0.08) / 0.2, 0, 1)
  worn = np.clip(1 - tv / 0.12, 0, 1) * (np.abs(tv - 0.035) > 0.025)
  burr = np.exp(-((tv - 0.035) / 0.015) ** 2) * np.clip(fbm(P, 350, 2, seed + 33) * 2 + 0.3, 0, 1)   # coronet: knobbly ring
  P = P + N * (-0.0007 * furrow * (1 - worn) + 0.0006 * pearl * (1 - worn) + 0.0018 * burr)[:, None]; set_verts(bill, P)
  colb = np.array((0.24, 0.20, 0.15))[None] * (0.8 + 0.3 * fbm(P, 20, 3, seed + 32)[:, None]) * (1 - 0.45 * furrow[:, None] * (1 - worn[:, None]))
  colb = colb * (1 + 0.25 * pearl[:, None]); colb = colb * (1 - worn[:, None] * 0.25) + np.array((0.22, 0.17, 0.12))[None] * worn[:, None] * 0.25
  cut = np.zeros(len(P))
  for ts, side, ln in ((0.3, 1, 0.026), (0.62, -1, 0.02)): pass
  vattr(bill, 'col', colb); vattr(bill, 'rgh', 0.72 - 0.2 * worn + 0.05 * furrow); bill.data.materials.append(hi_mat('antler_hi', None, 0.002, 'noise', 0.00025))
  V = verts_np(bill); V[:, 2] -= V[:, 2].min(); V = rest_on(V, hz); set_verts(bill, V)
  for p_ in bill.data.polygons: p_.use_smooth = True
  his.append(bill); names.append('antler_billet'); lows.append(make_low(bill, 3200, 'billet_low'))
  # ---------------------------------------------------------------- hammerstone: quartzite river cobble, battered at one end
  bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0); me = bpy.data.meshes.new('hs'); bm.to_mesh(me); bm.free()
  hs = bpy.data.objects.new('hammer_hi', me); bpy.context.scene.collection.objects.link(hs)
  P = verts_np(hs); d = P / np.linalg.norm(P, axis=1, keepdims=True)
  P = d * np.array([0.044, 0.034, 0.026]) * (1 + 0.07 * fbm(d, 1.2, 2, seed + 40)[:, None])
  P[:, 2] = np.where(P[:, 2] < -0.017, -0.017 - (P[:, 2] + 0.017) * 0.25, P[:, 2])                                  # a flatter side it lies on
  bat = np.clip((P[:, 0] - 0.034) / 0.01, 0, 1)
  P[:, 0] -= bat * 0.003 * (0.5 + 0.5 * fbm(P, 400, 2, seed + 41)); set_verts(hs, P)
  Rm = np.array([[math.cos(0.6), -math.sin(0.6), 0], [math.sin(0.6), math.cos(0.6), 0], [0, 0, 1]]); P = P @ Rm.T + np.array([0.16, -0.07, 0])
  P[:, 2] -= P[:, 2].min(); P = rest_on(P, hz); set_verts(hs, P); N = normals_np(hs)
  ctex = load_tex('rock_boulder_dry', 'Diffuse'); colh = triplanar(ctex, P, N, 0.25); colh = colh.mean(1, keepdims=True) * 0.4 + colh * 0.6
  colh = colh * np.array((0.3, 0.285, 0.26))[None] * (0.8 + 0.4 * fbm(P, 40, 3, seed + 42)[:, None]); batv = np.clip(((P - np.array([0.16, -0.07, 0])) @ Rm)[:, 0] / 0.01 - 3.4, 0, 1)
  colh = colh * (1 - 0.4 * batv[:, None]) + np.array((0.36, 0.33, 0.29))[None] * 0.4 * batv[:, None]
  vattr(hs, 'col', colh); vattr(hs, 'rgh', 0.7 + 0.2 * batv); hs.data.materials.append(hi_mat('cobble_hi', None, 0.003, 'noise', 0.0002))
  for p_ in hs.data.polygons: p_.use_smooth = True
  his.append(hs); names.append('hammerstone'); lows.append(make_low(hs, 1600, 'hammer_low'))
  # ---------------------------------------------------------------- one atlas: join lows, unwrap, bake, split back into the kit's nodes
  for k, o in enumerate(lows): tag_part(o, k)
  activate(lows[0])
  for o in lows[1:]: o.select_set(True)
  bpy.ops.object.join(); lo = bpy.context.view_layer.objects.active; uv_unwrap(lo, 0.002)
  print('KIT tris', len(lo.data.polygons), 'flakes', nfl, flush=True)
  col, rough, nrm = bake(his, lo, 2048, 0.0015, 'knapping_kit')
  m = game_mat('knapping kit flint hide stone antler', out_dir, col, rough, nrm); lo.data.materials.clear(); lo.data.materials.append(m)
  for h in his: bpy.data.objects.remove(h)
  parts = split_parts(lo, names)
  root = bpy.data.objects.new('knapping_kit', None); bpy.context.scene.collection.objects.link(root)
  for o in parts: o.parent = root
  def marker(nm, loc, tw_):
    e_ = bpy.data.objects.new(nm, None); bpy.context.scene.collection.objects.link(e_); e_.location = loc; e_['tw'] = json.dumps(tw_); e_.parent = root
  marker('use_knap', (-0.06, 0.03, 0.06), {"use": "craft", "craft": "knapping", "tool": "hammerstone", "tools": ["hammerstone", "antler_billet"], "makes": ["flake", "blade", "scraper"]})
  marker('use_sit', (0, -0.45, 0), {"use": "sit", "floor": True})
  tw = {"kind": "item", "era": "I", "sources": "Poly Haven CC0 rock_boulder_dry scan + procedural knapping/hide/antler (props/era1_stone.py); forms from Mesolithic camp reconstructions",
        "type": "knapping_kit", "state": "flint core part-worked (cortex back, conchoidal scars), %d flakes + chips struck off it, antler billet (tines sawn off), quartzite hammerstone, on a scraped hide" % nfl,
        "area_m": [round(float(poly[:, 0].ptp() if hasattr(poly[:, 0], 'ptp') else np.ptp(poly[:, 0])), 2), round(float(np.ptp(poly[:, 1])), 2)],
        "materials": ["flint (baked)", "hide (baked)", "antler (baked)", "rock_boulder_dry (scan)"], "bedded_m": 0.0}
  export([root], 'knapping_kit', None, os.path.join(out_dir, 'knapping_kit.glb'), root_obj=(root, tw))

if __name__ == '__main__':
  a = sys.argv[1:]; OUT = a[0]; os.makedirs(OUT, exist_ok=True)
  for it in a[1:]:
    {'hand_axe': build_hand_axe, 'quern': build_quern, 'knapping_kit': build_knapping_kit}.get(it, lambda d: (_ for _ in ()).throw(SystemExit('unknown ' + it)))(OUT)
