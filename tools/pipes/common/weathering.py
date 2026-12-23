"""Shared weathering / wear layer for ANY pipeline glb (12 Dec, owner gap sheet: quern too clean, pot plastic-even,
dugout toy-dark, mast spotless, car flat paint: the common cause is surfaces with no use history).

Bakes into each mesh's own base-colour texture (survives glTF export; shader-only tricks don't, see LESSONS):
  grime   ambient-occlusion crevices darkened toward a dirt tint
  edge    convex edges (Bevel normal vs true normal) worn lighter / to bare material
  var     low-frequency colour/value variation in object space (no two patches the same)
  soot    (clay, wood near fire) fire-cloud blotches rising from the base
  lichen  (stone, old wood) pale crust patches on up/side faces, never in hollows
  grey    (wood outdoors) sun-silvering toward grey on upward faces

Run:  blender -b -P weathering.py -- in.glb out.glb PRESET [key=value ...]
      PRESET = stone|clay|wood|wood_wet|metal|paint|plaster|leather|none ; keys override the preset numbers
From Python inside Blender: import weathering; weathering.apply(objs, 'stone', size=None)
Writes <out>.weather.json (preset, numbers, images baked). Objects named *_c_* (modelled contents) are left alone.
Only LOD0 (or LOD-less) meshes are baked; LOD1/LOD2 sharing the image pick up the result through the same image.
Flat-colour (untextured) materials get a new 1k image if the mesh has UVs.
"""
import bpy, sys, os, json, math, re

PRESETS = {
  # grime: crevice darkening 0-1, gtint: dirt colour (linear multiplier), edge: edge lightening 0-1, etint: worn colour mult,
  # var: value variation amplitude, vscale: variation scale (per metre), hue: warm/cool drift, soot/lichen/grey: 0 = off
  'stone':   dict(grime=0.55, gtint=(0.45, 0.42, 0.38), edge=0.22, etint=(1.25, 1.22, 1.18), var=0.30, vscale=3.0, hue=0.06, lichen=0.6),
  'clay':    dict(grime=0.45, gtint=(0.42, 0.36, 0.30), edge=0.20, etint=(1.15, 1.10, 1.05), var=0.40, vscale=4.0, hue=0.14, soot=1.0, soot_h=0.8),
  'wood':    dict(grime=0.60, gtint=(0.40, 0.36, 0.32), edge=0.25, etint=(1.20, 1.15, 1.08), var=0.25, vscale=2.5, hue=0.05, grey=0.45),
  'wood_wet':dict(grime=0.65, gtint=(0.35, 0.33, 0.30), edge=0.15, etint=(1.10, 1.08, 1.05), var=0.25, vscale=2.0, hue=0.04, grey=0.45, lichen=0.12, lichen_up=0.6),
  'metal':   dict(grime=0.60, gtint=(0.35, 0.30, 0.26), edge=0.35, etint=(1.35, 1.35, 1.35), var=0.12, vscale=5.0, hue=0.03),
  'paint':   dict(grime=0.45, gtint=(0.45, 0.42, 0.40), edge=0.30, etint=(0.80, 0.78, 0.75), var=0.10, vscale=3.0, hue=0.02),
  'plaster': dict(grime=0.50, gtint=(0.50, 0.46, 0.40), edge=0.15, etint=(1.10, 1.08, 1.05), var=0.20, vscale=1.5, hue=0.04, lichen=0.15),
  'leather': dict(grime=0.50, gtint=(0.40, 0.35, 0.30), edge=0.30, etint=(1.25, 1.18, 1.10), var=0.18, vscale=6.0, hue=0.04),
  'none':    dict(grime=0, edge=0, var=0),
}
DEF = dict(grime=0, gtint=(0.45, 0.42, 0.38), edge=0, etint=(1.2, 1.2, 1.2), var=0, vscale=3.0, hue=0, soot=0, lichen=0, grey=0,
           ao_dist=0.04, edge_r=0.006, soot_h=0.45, soot_col=(0.03, 0.026, 0.022), lichen_col=(0.50, 0.52, 0.45), lichen_up=1.1, grey_col=(0.42, 0.41, 0.39),
           seed=7.0, samples=24, size=0, use=0.0, use_r=0.028, use_len=0.11)

def _np(nt, t, **kw):
  n = nt.nodes.new(t)
  for k, v in kw.items(): setattr(n, k, v)
  return n
def _mr(nt, src, a, b, c=0.0, d=1.0):
  m = nt.nodes.new('ShaderNodeMapRange'); m.clamp = True
  m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b; m.inputs['To Min'].default_value = c; m.inputs['To Max'].default_value = d
  nt.links.new(src, m.inputs['Value']); return m.outputs['Result']
def _math(nt, op, a, b):
  m = nt.nodes.new('ShaderNodeMath'); m.operation = op; m.use_clamp = op in ('MULTIPLY', 'ADD', 'SUBTRACT')
  for i, x in enumerate((a, b)):
    if isinstance(x, (int, float)): m.inputs[i].default_value = x
    else: nt.links.new(x, m.inputs[i])
  return m.outputs[0]
def _mix(nt, fac, a, b, blend='MIX'):
  m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = blend; m.clamp_result = True
  for sock, x in (('Factor', fac), ('A', a), ('B', b)):
    s_ = m.inputs[sock] if sock == 'Factor' else [i for i in m.inputs if i.name == sock and i.type == 'RGBA'][0]
    if isinstance(x, (int, float)): s_.default_value = x
    elif isinstance(x, tuple): s_.default_value = tuple(x) + (1.0,) * (4 - len(x))
    else: nt.links.new(x, s_)
  return [o for o in m.outputs if o.type == 'RGBA'][0]
def _noise(nt, coord, scale, detail=4.0, seed=0.0):
  n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
  if 'W' in n.inputs: n.noise_dimensions = '4D'; n.inputs['W'].default_value = seed
  nt.links.new(coord, n.inputs['Vector']); return n

def _base_src(mat):
  """(Principled node, socket feeding Base Color or None, image node or None)"""
  nt = mat.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if not bs: return None, None, None
  inp = bs.inputs['Base Color']
  if not inp.is_linked: return bs, None, None
  src = inp.links[0].from_socket; stack = [src.node]; seen = set()
  while stack:
    n = stack.pop()
    if n.name in seen: continue
    seen.add(n.name)
    if n.type == 'TEX_IMAGE' and n.image: return bs, src, n
    stack += [l.from_node for i in n.inputs for l in i.links]
  return bs, src, None

def _graph(nt, colour_sock, p, box):
  """builds the weathered colour from colour_sock; returns the output socket"""
  tc = _np(nt, 'ShaderNodeTexCoord'); geo = _np(nt, 'ShaderNodeNewGeometry'); obj = tc.outputs['Object']
  D = max(0.2, math.dist(box[0], box[1])); p = dict(p); p['vscale'] = p['vscale'] / D   # blotch counts per object, not per metre
  col = colour_sock
  if p['var'] > 0:   # value + slight hue drift, two scales
    n1 = _noise(nt, obj, p['vscale'], 3.0, p['seed']); n2 = _noise(nt, obj, p['vscale'] * 4.5, 5.0, p['seed'] + 3)
    v = _math(nt, 'ADD', _math(nt, 'MULTIPLY', n1.outputs['Fac'], 0.7), _math(nt, 'MULTIPLY', n2.outputs['Fac'], 0.3))
    v = _mr(nt, v, 0.3, 0.7, 1 - p['var'], 1 + p['var'] * 0.6)
    vc = _np(nt, 'ShaderNodeCombineColor'); [nt.links.new(v, vc.inputs[i]) for i in range(3)]
    col = _mix(nt, 1.0, col, vc.outputs[0], 'MULTIPLY')
    if p['hue'] > 0:
      h = _noise(nt, obj, p['vscale'] * 0.7, 2.0, p['seed'] + 9)
      warm = _mix(nt, 1.0, col, (1.0 + p['hue'] * 1.5, 1.0 + p['hue'] * 0.2, 1.0 - p['hue'] * 1.5), 'MULTIPLY'); cool = _mix(nt, 1.0, col, (1.0 - p['hue'] * 0.6, 1.0 - p['hue'] * 0.5, 1.0 - p['hue'] * 0.4), 'MULTIPLY')   # oxidised orange vs reduced grey-dark, never blue (pot: blue read as mould)
      col = _mix(nt, _mr(nt, h.outputs['Fac'], 0.35, 0.65), cool, warm)
  if p['grey'] > 0:   # sun-silvering on upward faces, patchy
    sep = _np(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    up = _mr(nt, sep.outputs['Z'], -0.2, 0.8, 0.25, 1.0); g = _noise(nt, obj, p['vscale'] * 2, 4.0, p['seed'] + 5)
    f = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', up, _mr(nt, g.outputs['Fac'], 0.35, 0.6, 0.4, 1.0)), p['grey'])
    bw = _np(nt, 'ShaderNodeRGBToBW'); nt.links.new(col, bw.inputs[0])
    gb = _math(nt, 'MULTIPLY', bw.outputs[0], 2.2); grey = _mix(nt, 1.0, p['grey_col'], gb, 'MULTIPLY'); grey = _mix(nt, 0.15, grey, p['grey_col'])   # keep the grain's light/dark (dugout CPU test: 50% flat grey washed the grain out)
    col = _mix(nt, f, col, grey)
  if p['soot'] > 0:   # fire clouds: rise from the base, blotchy, soft
    sep = _np(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(obj, sep.inputs[0])
    z0, z1 = box[0][2], box[1][2]; h = max(1e-4, z1 - z0)
    rise = _mr(nt, sep.outputs['Z'], z0, z0 + h * p['soot_h'], 1.0, 0.0)
    b = _noise(nt, obj, 6.0 / max(h, 0.05), 6.0, p['seed'] + 11)
    blot = _mr(nt, _math(nt, 'ADD', b.outputs['Fac'], _math(nt, 'MULTIPLY', rise, 0.45)), 0.55, 0.85)
    side = _noise(nt, obj, 1.5 / max(h, 0.05), 2.0, p['seed'] + 13)   # one side of the pot sat in the fire
    f = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', blot, _mr(nt, side.outputs['Fac'], 0.3, 0.65, 0.35, 1.0)), p['soot'])
    col = _mix(nt, f, col, p['soot_col'])
  if p['grime'] > 0:
    ao = _np(nt, 'ShaderNodeAmbientOcclusion', samples=16, only_local=True); ao.inputs['Distance'].default_value = p['ao_dist']
    cav = _mr(nt, ao.outputs['AO'], 0.35, 0.95, 1.0, 0.0)
    gn = _noise(nt, obj, p['vscale'] * 8, 6.0, p['seed'] + 17)
    f = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', cav, _mr(nt, gn.outputs['Fac'], 0.3, 0.7, 0.6, 1.0)), p['grime'])
    col = _mix(nt, f, col, _mix(nt, 1.0, col, p['gtint'], 'MULTIPLY'))
  if p['edge'] > 0:
    bv = _np(nt, 'ShaderNodeBevel', samples=8); bv.inputs['Radius'].default_value = p['edge_r']
    d = _np(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); nt.links.new(bv.outputs['Normal'], d.inputs[0]); nt.links.new(geo.outputs['Normal'], d.inputs[1])
    ed = _mr(nt, d.outputs['Value'], 0.995, 0.93)   # 1 - dot: 0 flat, 1 sharp
    ao2 = _np(nt, 'ShaderNodeAmbientOcclusion', samples=8, only_local=True); ao2.inputs['Distance'].default_value = p['ao_dist']
    convex = _mr(nt, ao2.outputs['AO'], 0.8, 0.97)   # sharp + unoccluded = convex edge (sharp + occluded = crease: grime's job)
    en = _noise(nt, obj, 60.0, 8.0, p['seed'] + 19)   # chips: absolute size
    f = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', ed, convex), _mr(nt, en.outputs['Fac'], 0.35, 0.6, 0.2, 1.0)), p['edge'])
    col = _mix(nt, f, col, _mix(nt, 1.0, col, p['etint'], 'MULTIPLY'))
  if p['lichen'] > 0:   # crusts on exposed up/side faces, never in hollows; spotty rosettes
    sep = _np(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    face = _math(nt, 'MULTIPLY', _mr(nt, sep.outputs['Z'], -0.3, 0.5), _mr(nt, sep.outputs['Z'], p['lichen_up'], p['lichen_up'] + 0.2, 1.0, 0.0))   # lichen_up < 1: used tops stay bare
    ao3 = _np(nt, 'ShaderNodeAmbientOcclusion', samples=8, only_local=True); ao3.inputs['Distance'].default_value = p['ao_dist'] * 2
    open_ = _mr(nt, ao3.outputs['AO'], 0.6, 0.9)
    big = _noise(nt, obj, p['vscale'] * 1.2, 3.0, p['seed'] + 23); patch = _mr(nt, big.outputs['Fac'], 0.45, 0.62)
    ros = None
    for sc_, r0 in ((70.0, 0.42), (160.0, 0.38)):   # crust rosettes ~1.5 cm and ~6 mm, absolute size
      v_ = _np(nt, 'ShaderNodeTexVoronoi'); v_.inputs['Scale'].default_value = sc_; v_.inputs['Randomness'].default_value = 1.0; nt.links.new(obj, v_.inputs['Vector'])
      r_ = _math(nt, 'MULTIPLY', _mr(nt, v_.outputs['Distance'], r0, r0 - 0.12), _mr(nt, v_.outputs['Color'] if False else _noise(nt, obj, sc_ * 0.5, 1.0, p['seed'] + sc_).outputs['Fac'], 0.45, 0.6))
      ros = r_ if ros is None else _math(nt, 'MAXIMUM', ros, r_)
    f = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', face, open_), _math(nt, 'MULTIPLY', patch, ros)), min(1.0, p['lichen'] * 1.6))
    ln = _noise(nt, obj, 40.0, 4.0, p['seed'] + 29); ln2 = _noise(nt, obj, 8.0, 2.0, p['seed'] + 31)
    lc = _mix(nt, _mr(nt, ln.outputs['Fac'], 0.3, 0.7), p['lichen_col'], tuple(c * 0.8 for c in p['lichen_col']))
    lc = _mix(nt, _math(nt, 'MULTIPLY', _mr(nt, ln2.outputs['Fac'], 0.6, 0.7), 0.7), lc, (0.62, 0.45, 0.16))   # odd yellow-orange crust
    col = _mix(nt, f, col, lc)
  if p['use'] > 0 and p.get('_uses'):   # use wear: hands darken a grip with oil + dirt, a striking face is worn bright
    pos = geo.outputs['Position']
    def vm(op, a, b=None):
      m = nt.nodes.new('ShaderNodeVectorMath'); m.operation = op
      for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (tuple, list)): m.inputs[i].default_value = tuple(x)
        else: nt.links.new(x, m.inputs[i])
      return m.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else m.outputs['Vector']
    gn = _noise(nt, obj, 90.0, 6.0, p['seed'] + 37)
    brk = _mr(nt, gn.outputs['Fac'], 0.3, 0.7, 0.45, 1.0)
    for u in p['_uses']:
      a = u['at']
      if u['kind'] == 'hold':
        ax = u['axis']; L = (u.get('len') or p['use_len']) / 2; r = u.get('r') or p['use_r']   # a recipe may give its own worn length/radius (wear_len_m, wear_r_m on the hold point; Duet b3 tools fix 3)
        d = vm('SUBTRACT', pos, a); t = vm('DOT_PRODUCT', d, ax)
        tc = _mr(nt, t, -L, L, -L, L)   # clamp along the grip
        sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs[0].default_value = tuple(ax); nt.links.new(tc, sc.inputs['Scale'])
        dist = vm('DISTANCE', d, sc.outputs['Vector'])
        # a recipe may also ask for a harder, darker grip (wear_k: strength x, wear_tint: multiply colour, wear_edge: falloff
        # width as a share of r); without them the grip is exactly as before (edge 0.35 = r*0.7..1.4). Adze grip read at 1 m, not 2 m
        k_ = u.get('k'); e_ = u.get('edge') or 0.35
        f = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', _mr(nt, dist, r * (1.05 - e_), r * (1.05 + e_), 1.0, 0.0), brk), p['use'] if not k_ else min(1.0, p['use'] * k_))
        col = _mix(nt, f, col, _mix(nt, 1.0, col, tuple(u.get('tint') or (0.62, 0.55, 0.48)), 'MULTIPLY'))
      elif u['kind'] == 'strike':
        dist = vm('DISTANCE', pos, a)
        f = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', _mr(nt, dist, 0.012, 0.022, 1.0, 0.0), brk), p['use'] * 0.8)
        col = _mix(nt, f, col, _mix(nt, 1.0, col, p['etint'], 'MULTIPLY'))
  return col

def _lod0(objs):
  ms = [o for o in objs if o.type == 'MESH' and '_c_' not in o.name]
  has = [o for o in ms if 'LOD' in o.name.upper()]
  return [o for o in ms if 'LOD' not in o.name.upper() or 'LOD0' in o.name.upper()] if has else ms

def _siblings(o, objs):
  if 'LOD0' not in o.name: return []
  stem = o.name.split('LOD0')[0]
  return [x for x in objs if x is not o and x.type == 'MESH' and x.name.startswith(stem + 'LOD') and '_c_' not in x.name[len(stem):]]

def _uv_area(o, name):
  import numpy as np
  uv = o.data.uv_layers.get(name)
  if uv is None: return 0.0
  a = np.zeros(len(uv.data) * 2, np.float32); uv.data.foreach_get('uv', a); uvs = a.reshape(-1, 2); area = 0.0
  for poly in o.data.polygons:
    pts = uvs[poly.loop_start:poly.loop_start + poly.loop_total]
    area += 0.5 * abs(float(np.dot(pts[:, 0], np.roll(pts[:, 1], 1)) - np.dot(pts[:, 1], np.roll(pts[:, 0], 1))))
  return area

def _map_scale(o):
  """tiling the material applies in front of the image (Mapping node scale x*y), 1 if none"""
  k = 1.0
  for m in o.data.materials:
    if m and m.use_nodes:
      for n in m.node_tree.nodes:
        if n.type == 'MAPPING':
          sc_ = n.inputs['Scale'].default_value; k = max(k, abs(sc_[0] * sc_[1]))
  return k

def _needs_layout(o):
  """tiled scans (UVs past 0..1, or a Mapping/UV node in front of the image) can't be baked in place: overlapping texels"""
  import numpy as np
  uv = o.data.uv_layers.active
  if uv is None: return True
  a = np.zeros(len(uv.data) * 2, np.float32); uv.data.foreach_get('uv', a)
  if len(a) and (a.min() < -0.01 or a.max() > 1.01): return True
  uvs = a.reshape(-1, 2); area = 0.0; k = 0   # low coverage (small island in a big scan): baked image would be mostly empty texels
  for poly in o.data.polygons:
    pts = uvs[poly.loop_start:poly.loop_start + poly.loop_total]
    x, y = pts[:, 0], pts[:, 1]; area += 0.5 * abs(float(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))))
  if area < 0.2: return True
  for m in o.data.materials:
    if m and m.use_nodes:
      bs, src, img = _base_src(m)
      if img is not None and img.inputs['Vector'].is_linked: return True
  return False

def _fill_empty(img, sent):
  """texels no face baked keep the sentinel: grow baked colour into them (a few dilations), then the mean colour.
  Empty black texels bled into mips as dark seams and glb_audit read them as a failed bake (tongs 12 Dec: 98% black)."""
  import numpy as np
  w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
  empty = (px[..., 0] > 0.97) & (px[..., 1] < 0.03) & (px[..., 2] > 0.97)
  if not empty.any(): return
  if empty.all(): px[..., :3] = 0.18
  else:
    mean = px[~empty, :3].mean(0)
    for _ in range(16):   # dilate baked colour 16 texels outward (Blender's own margin is off: it blended the sentinel in)
      if not empty.any(): break
      acc = np.zeros((h, w, 3), np.float32); cnt = np.zeros((h, w), np.float32)
      for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(np.roll(px[..., :3], dy, 0), dx, 1); ok = ~np.roll(np.roll(empty, dy, 0), dx, 1)
        acc += sh * ok[..., None]; cnt += ok
      grow = empty & (cnt > 0)
      px[grow, :3] = acc[grow] / cnt[grow][:, None]; empty = empty & ~grow
    px[empty, :3] = mean
  px[..., 3] = 1.0; img.pixels.foreach_set(px.ravel())

def _dark(bs, im_):
  """near-black finish (linear < 0.04): flat colour, or the image mean (sRGB-encoded byte pixels < 0.21)"""
  if im_ is None or im_.image is None: return max(tuple(bs.inputs['Base Color'].default_value)[:3]) < 0.04
  import numpy as np
  im = im_.image; n = len(im.pixels)
  if n == 0: return False
  px = np.empty(n, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)[::7, :3]
  lin = px if im.is_float else np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
  # 21 Dec (factory, loco): the MEAN of a dark crafted atlas (black smokebox + frames, deep green, dark empty space) fell
  # under 0.04 and the whole loco was skipped (baked [], only relaid out: glb_audit uvcollapse FAIL). Judge p90: a truly
  # near-black part stays under it, an atlas with any lit colour does not
  return float(np.percentile(lin.max(1), 90)) < 0.04

def mathutils_vec(v):
  import mathutils; return mathutils.Vector(tuple(float(x) for x in v))

def _lod_uv_one_island(s_, o, layer='wx'):
  """18 Dec (devices, newer glb_audit uvstretch on TEXCOORD_1): DATA_TRANSFER POLYINTERP_NEAREST takes each LOD corner
  from its own nearest LOD0 face, so a decimated face spanning a smart_project seam gets corners from two islands: a
  strip smeared across the atlas (spear shaft LOD1 11% of the surface at x20-x300). Re-map every LOD face from ONE LOD0
  triangle (the one nearest its centre), extending that triangle's UV plane to the face's corners."""
  from mathutils.bvhtree import BVHTree
  from mathutils.geometry import barycentric_transform
  from mathutils import Vector
  me0 = o.data; me0.calc_loop_triangles(); M0 = o.matrix_world; M1 = s_.matrix_world
  if layer not in me0.uv_layers or layer not in s_.data.uv_layers or not len(me0.loop_triangles): return
  V0 = [M0 @ v.co for v in me0.vertices]; tris = list(me0.loop_triangles)
  bvh = BVHTree.FromPolygons(V0, [t.vertices for t in tris]); u0 = me0.uv_layers[layer].data; u1 = s_.data.uv_layers[layer].data
  for poly in s_.data.polygons:
    hit = bvh.find_nearest(M1 @ poly.center)
    if hit[2] is None: continue
    t = tris[hit[2]]; A, B, C = (V0[i] for i in t.vertices); UA, UB, UC = (Vector((*u0[l].uv, 0.0)) for l in t.loops)
    n = (B - A).cross(C - A)
    if n.length < 1e-14: continue
    n.normalize()
    for li in poly.loop_indices:
      p = M1 @ s_.data.vertices[s_.data.loops[li].vertex_index].co; p = p - n * (p - A).dot(n)
      w = barycentric_transform(p, A, B, C, UA, UB, UC); u1[li].uv = (w.x, w.y)

def apply(objs, preset='stone', **over):
  p = dict(DEF); p.update(PRESETS.get(preset, {})); p.update(over)
  if p['grime'] <= 0 and p['edge'] <= 0 and p['var'] <= 0 and p['soot'] <= 0 and p['lichen'] <= 0 and p['grey'] <= 0 and p['use'] <= 0: return {'preset': preset, 'baked': []}
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(p['samples'])
  try:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import cycles_gpu; cycles_gpu.use_gpu(sc)
  except Exception: pass
  sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.margin = 0; sc.render.bake.use_clear = False   # keep the sentinel in texels no face covers (_fill_empty)
  objs = list(objs); report = {'preset': preset, 'numbers': dict(p), 'baked': [], 'relayout': []}
  if p['use'] > 0:   # use points from glTF extras 'tw' on use_* empties (hold: grip centre + grip_axis; strike: face point)
    us = []
    for o in objs:
      tw = o.get('tw') if hasattr(o, 'get') else None
      if not tw or not o.name.startswith('use_'): continue
      try: d_ = json.loads(tw) if isinstance(tw, str) else dict(tw)
      except Exception: continue
      at = tuple(o.matrix_world.translation)
      if d_.get('use') == 'hold' and d_.get('grip_axis'):
        ax = tuple(mathutils_vec(d_['grip_axis']).normalized())   # recipes write grip_axis in the item's (world) frame
        us.append({'kind': 'hold', 'at': at, 'axis': ax, 'len': d_.get('wear_len_m'), 'r': d_.get('wear_r_m'), 'k': d_.get('wear_k'), 'tint': d_.get('wear_tint'), 'edge': d_.get('wear_edge')})
      elif d_.get('use') == 'strike': us.append({'kind': 'strike', 'at': at})
    p['_uses'] = us; report['uses'] = us
  import mathutils
  import numpy as np
  for o in _lod0(objs):
    if not o.data.materials or not any(m and m.use_nodes for m in o.data.materials): continue
    sib = _siblings(o, objs)
    pts = [mathutils.Vector(c) for c in o.bound_box]
    box = (tuple(min(v[i] for v in pts) for i in range(3)), tuple(max(v[i] for v in pts) for i in range(3)))
    relay = _needs_layout(o)
    size = int(p['size']) or 0
    for m in o.data.materials:
      if m and m.use_nodes:
        _, _, im_ = _base_src(m)
        if im_ is not None: size = max(size, *im_.image.size)
    size = int(min(4096, max(1024, size or 1024)))
    if p.get('size_max'): size = int(min(size, p['size_max']))   # cap for very large items: a 4k bake over ~500k faces ran past the pod's 1 h job cap (Highward islands, 13 Dec)
    if relay:   # own layout for the baked colour; LOD siblings get it by nearest-face transfer
      render_uv = o.data.uv_layers.active.name if o.data.uv_layers.active else None
      wx = o.data.uv_layers.new(name='wx'); o.data.uv_layers.active = wx
      if render_uv: o.data.uv_layers[render_uv].active_render = True
      bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
      bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
      bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
      if render_uv: o.data.uv_layers[render_uv].active_render = True
      if render_uv and not p['size']:   # keep the scan's texel density: a tiled handle squeezed into one 1k layout lost its grain (hammer 12 Dec)
        src_tex = _uv_area(o, render_uv) * _map_scale(o) * size * size; new_area = max(0.05, _uv_area(o, 'wx'))
        dim = max(o.dimensions); cap = 4096 if dim > 1.0 else 2048
        want = math.sqrt(src_tex / new_area); floor = 256 if dim < 0.03 else 512 if dim < 0.1 else 1024   # small parts (knobs, pins) need no 1k image: bake time and texture memory go with texels (37-part reckoner: 10 min CPU at 1k each)
        size = int(min(cap, max(floor, 2 ** math.ceil(math.log2(max(1.0, want)) - 0.25))))
        if p.get("size_max"): size = int(min(size, p["size_max"]))
      report['relayout'].append(o.name)
    uvname = o.data.uv_layers.active.name
    img = bpy.data.images.new(o.name + '_wx', size, size, alpha=False); img.colorspace_settings.name = 'sRGB'
    SENT = (1.0, 0.0, 1.0, 1.0); img.generated_color = SENT
    # the object's own colour atlas = the image under most of its faces. Parts that bring their own textures in their own
    # UVs (scanned shrubs joined in, tiled over the whole 0..1 square) keep them: baked into the shared image they painted
    # leaf colour over a 1 km keel (highward island 12 Dec), as glass once painted the tram white
    import collections as _co
    _cnt = _co.Counter(p_.material_index for p_ in o.data.polygons)
    def _im(i_):
      m_ = o.data.materials[i_] if i_ < len(o.data.materials) else None
      if not m_ or not m_.use_nodes: return None
      n_ = _base_src(m_)[2]; return n_.image if n_ is not None else None
    srcim = next((_im(i_) for i_, _ in _cnt.most_common() if _im(i_) is not None), None)
    if not relay:   # start from the source colour: a part that uses only a corner of a shared atlas leaves the rest unbaked
      if srcim is not None and srcim.size[0] > 0:
        cp = srcim.copy()
        if tuple(cp.size) != (size, size): cp.scale(size, size)
        img.pixels.foreach_set(np.asarray(cp.pixels[:], dtype=np.float32)); bpy.data.images.remove(cp)
    copies = {}; restore = []; skip = []
    for i, m in enumerate(o.data.materials):
      if not m or not m.use_nodes: continue
      if m.name not in copies: copies[m.name] = m.copy(); copies[m.name].name = m.name + ' wx'   # 13 Dec (devices 026fed8e): no object name (iron_hatchet put 'iron' into the haft's material name; material gates read names)
      mc = copies[m.name]; o.data.materials[i] = mc
      nt = mc.node_tree; bs, src, im_ = _base_src(mc)
      if not bs: continue
      tw_ = bs.inputs.get('Transmission Weight') or bs.inputs.get('Transmission')
      es_ = bs.inputs.get('Emission Strength')
      lit_ = (es_ is not None and (es_.is_linked or es_.default_value > 0)) or bool(re.search(r'lens|lamp|\bled\b|screen|display|bulb|filament|printed', m.name, re.I))   # 18 Dec (devices d1d4951b): printed scales on relaid-out parts baked black
      # lamp lenses, screens, glowing dials keep their own colour; an LED lens that is off imports with no emission at all, hence the name words (drill: pale wear texture -> glb_audit albedo FAIL)
      if _dark(bs, im_): lit_ = True   # near-black flat holes (ports, vents): no wear to show, the bake only pushed them under 0.01 (flashlight port: glb_audit dark FAIL)
      own_ = (not relay) and im_ is not None and srcim is not None and im_.image != srcim   # its own texture set (see srcim)
      if mc.get('tw_clear') or lit_ or own_ or (tw_ is not None and not tw_.is_linked and tw_.default_value > 0.5):
        # glass keeps its own colour: bake it into a throwaway image so it never paints the shared one
        dummy = bpy.data.images.get('_wx_skip') or bpy.data.images.new('_wx_skip', 8, 8)
        t0 = _np(nt, 'ShaderNodeTexImage'); t0.image = dummy; nt.nodes.active = t0
        skip.append((nt, t0)); continue
      colour = src
      if src is None:
        rgb = _np(nt, 'ShaderNodeRGB'); rgb.outputs[0].default_value = tuple(bs.inputs['Base Color'].default_value); colour = rgb.outputs[0]
      out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
      old = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].is_linked else None
      em = _np(nt, 'ShaderNodeEmission'); nt.links.new(_graph(nt, colour, p, box), em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
      tgt = _np(nt, 'ShaderNodeTexImage'); tgt.image = img; nt.nodes.active = tgt
      restore.append((mc, out, old, em, tgt, bs))
    if not restore:
      for nt_, t0 in skip: nt_.nodes.remove(t0)
      continue
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='EMIT', use_clear=False)
    _fill_empty(img, SENT); img.pack()
    for nt_, t0 in skip: nt_.nodes.remove(t0)
    for mc, out, old, em, tgt, bs in restore:
      nt = mc.node_tree
      if old is not None: nt.links.new(old, out.inputs['Surface'])
      nt.nodes.remove(em)
      uvn = _np(nt, 'ShaderNodeUVMap'); uvn.uv_map = uvname; nt.links.new(uvn.outputs[0], tgt.inputs['Vector'])
      nt.links.new(tgt.outputs['Color'], bs.inputs['Base Color'])
    for s_ in sib:
      for i, m in enumerate(s_.data.materials):
        if m and m.name in copies: s_.data.materials[i] = copies[m.name]
      if relay and 'wx' not in s_.data.uv_layers:
        ruv = s_.data.uv_layers.active.name if s_.data.uv_layers.active else None
        s_.data.uv_layers.new(name='wx')
        if ruv: s_.data.uv_layers[ruv].active_render = True
        md = s_.modifiers.new('wxuv', 'DATA_TRANSFER'); md.object = o; md.use_loop_data = True; md.data_types_loops = {'UV'}
        md.loop_mapping = 'POLYINTERP_NEAREST'; md.layers_uv_select_src = 'wx' if hasattr(md, 'layers_uv_select_src') else md.layers_uv_select_src
        md.layers_uv_select_dst = 'NAME'
        bpy.ops.object.select_all(action='DESELECT'); s_.select_set(True); bpy.context.view_layer.objects.active = s_
        bpy.ops.object.modifier_apply(modifier=md.name)
        _lod_uv_one_island(s_, o)
    report['baked'].append({'object': o.name, 'image': img.name, 'size': size, 'siblings': [x.name for x in sib]})
  return report

def apply_vc(objs, preset='stone', **over):
  """WEATHERING AS VERTEX COLOUR (wear thread, 12 Dec): apply() re-bakes the base colour into one new image laid out
  by smart_project, so a tiled scan's fine weave (denim twill, jersey knit) is resampled at ~1-2 mm per texel and
  goes soft. Here only the weathering MULTIPLIER (the same grime/edge/variation graph on white) is baked into the
  mesh's colour attribute (glTF COLOR_0, multiplied with the base colour by every renderer), multiplied into any
  colour attribute already there; the tiled scan stays sharp. Needs about 1 cm mesh density for crisp grime.
  Values above 1 (edge lightening) are scaled down by the 99th percentile, so the attribute stays in 0..1."""
  import numpy as np
  p = dict(DEF); p.update(PRESETS.get(preset, {})); p.update(over); p.setdefault('use', 0)
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(p['samples'])
  try:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import cycles_gpu; cycles_gpu.use_gpu(sc)
  except Exception: pass
  sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.target = 'VERTEX_COLORS'
  rep = {'preset': preset, 'vc': []}
  import mathutils
  for o in _lod0(objs):
    if o.type != 'MESH' or not len(o.data.vertices): continue
    me = o.data; pts = [mathutils.Vector(c) for c in o.bound_box]
    box = (tuple(min(v[i] for v in pts) for i in range(3)), tuple(max(v[i] for v in pts) for i in range(3)))
    old = me.color_attributes.active_color.name if me.color_attributes.active_color else None
    wx = me.color_attributes.new('wx_vc', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = wx
    mat = bpy.data.materials.new('wx_bake'); mat.use_nodes = True; nt = mat.node_tree
    for n in list(nt.nodes):
      if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); rgb = _np(nt, 'ShaderNodeRGB'); rgb.outputs[0].default_value = (1, 1, 1, 1)
    em = _np(nt, 'ShaderNodeEmission'); nt.links.new(_graph(nt, rgb.outputs[0], p, box), em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
    mats = list(me.materials); me.materials.clear(); me.materials.append(mat)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='EMIT')
    me.materials.clear()
    for m in mats: me.materials.append(m)
    bpy.data.materials.remove(mat)
    n = len(me.loops); a = np.empty(n * 4, np.float32); me.color_attributes['wx_vc'].data.foreach_get('color', a); a = a.reshape(-1, 4)[:, :3]
    a = a / max(1.0, float(np.percentile(a, 99)))
    if old and old in me.color_attributes:
      ca = me.color_attributes[old]
      if ca.domain == 'CORNER':
        b = np.empty(n * 4, np.float32); ca.data.foreach_get('color', b); b = b.reshape(-1, 4); b[:, :3] *= a; ca.data.foreach_set('color', b.ravel())
      me.color_attributes.remove(me.color_attributes['wx_vc']); me.color_attributes.active_color = me.color_attributes[old]
    else:
      b = np.ones((n, 4), np.float32); b[:, :3] = a; me.color_attributes['wx_vc'].data.foreach_set('color', b.ravel()); me.color_attributes['wx_vc'].name = 'Col'
    me.color_attributes.render_color_index = me.color_attributes.active_color_index
    rep['vc'].append({'object': o.name, 'mean': [round(float(x), 3) for x in a.mean(0)], 'p5': round(float(np.percentile(a.mean(1), 5)), 3)})
  sc.render.bake.target = 'IMAGE_TEXTURES'
  return rep

if __name__ == '__main__':
  a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
  src, dst, preset = a[0], a[1], (a[2] if len(a) > 2 else 'stone')
  over = {}
  for kv in a[3:]:
    k, v = kv.split('=', 1); over[k] = tuple(float(x) for x in v.split(',')) if ',' in v else float(v)
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.import_scene.gltf(filepath=src)
  vc = over.pop('vc', 0)   # vc=1: weathering as vertex colour (apply_vc), no texture bake: for very large meshes (Highward islands ~500k faces ran past the pod's 1 h cap baking 4k images, 13 Dec)
  info = (apply_vc if vc else apply)(list(bpy.context.scene.objects), preset, **over)
  bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='AUTO', export_extras=True, **({'export_vertex_color': 'ACTIVE'} if vc else {}))   # vc: the default 'MATERIAL' drops a colour attribute no material node reads
  json.dump(info, open(dst + '.weather.json', 'w'), indent=1, default=str)
  print('WEATHER', preset, 'baked', [b['object'] for b in info.get('baked', [])] or [v['object'] for v in info.get('vc', [])], 'relayout', info.get('relayout'))
