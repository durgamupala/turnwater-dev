# Enterable building from a plan (plan.py) -> glb. Every era: walls with real openings, floors and ceilings per room,
# stairs (straight or dog-leg) with stairwell, balustrades and handrails, doors and casements/sashes/shutters on hinge
# nodes (tw extras), glass, roofs (gable or flat with parapet), plinth, chimney, half-timbering, light fittings and
# switches, item slots per room (household pipeline items go there; furnish.py), room markers.
#   blender -b -P house.py -- buildings.json ID OUT.glb TEXDIR [SEED]      (or: python house.py -- ... with the bpy module)
# Scan materials: Poly Haven CC0, mapped in world metres by each scan's real dimensions (info API), so a brick is a brick.
# Coordinates: origin at the footprint centre, front (main door) faces -Y; root tw front_az = -90 deg.
import bpy, bmesh, sys, os, math, json, random, urllib.request
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; SPEC, BID, OUT, TEX = A[0], A[1], A[2], A[3]; SEED = int(A[4]) if len(A) > 4 else 1
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import plan as PL
sp0 = PL.load(SPEC, BID); sp = PL.vary(sp0, SEED)
try: P = PL.Plan(sp, SEED).solve()
except ValueError as e: print('VARY_FALLBACK', e); sp = sp0; P = PL.Plan(sp, SEED).solve()   # a varied footprint that can't hold its stair falls back
K = sp['kit_def']; rnd = random.Random(SEED)
TEXRES = os.environ.get('TEXRES', '1k'); UA = {'User-Agent': 'tidewright-pipeline'}
W, D, N, H, SL, TE, TI = P['W'], P['D'], P['storeys'], P['storey_h'], P['slab'], P['wall_ext'], P['wall_int']
OX, OY = -W / 2, -D / 2
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
os.makedirs(TEX, exist_ok=True)

# ---------------- materials
def api(p): return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/' + p, headers=UA), timeout=60).read())
MATS = {}
def scan(asset, tint=None, name=None, rough_min=0.45):
  key = name or asset
  if key in MATS: return MATS[key]
  m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  try:
    f = api('files/' + asset); dims = (api('info/' + asset).get('dimensions') or [2000, 2000])
    tile = max(0.25, float(dims[0]) / 1000.0)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    for k, sock in (('Diffuse', 'Base Color'), ('Rough', 'Roughness'), ('nor_gl', 'Normal')):
      if k not in f: continue
      r_ = TEXRES if TEXRES in f[k] else sorted(f[k])[0]; p = os.path.join(TEX, '%s_%s_%s.jpg' % (asset, k, r_))
      if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f[k][r_]['jpg']['url'], headers=UA), timeout=300).read())
      t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p); nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
      if k != 'Diffuse': t.image.colorspace_settings.name = 'Non-Color'
      if k == 'nor_gl':
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
      elif k == 'Rough':   # floor baked INTO the image: a MAXIMUM node is lost in glTF export (slate floor shipped at 0.13 = wet sheen, glb_audit 12 Dec)
        src = t.image; w, h = src.size; px = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(px); px = px.reshape(-1, 4)
        if px[:, :3].min() < rough_min:
          px[:, :3] = np.maximum(px[:, :3], rough_min); im = bpy.data.images.new('%s_rmin%.2f' % (src.name, rough_min), w, h, alpha=True, float_buffer=False)
          im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.pack(); t.image = im
        nt.links.new(t.outputs['Color'], bs.inputs['Roughness'])
      else:
        nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
    if tint:   # baked into a copy of the colour image: a MULTIPLY node is dropped by the glTF exporter (house tints never shipped before 12 Dec)
      import tintbake; tintbake.bake(m, tint)
  except Exception as e:
    print('SCAN_FAIL', asset, repr(e)[:120]); tile = 1.0; bs.inputs['Base Color'].default_value = (0.5, 0.48, 0.45, 1)
  m['tile'] = tile; m['src'] = asset; MATS[key] = m; return m
def flat(name, rgb, rough=0.5, metal=0.0, transmission=0.0, spec=0.5):
  if name in MATS: return MATS[name]
  m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
  bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
  bs.inputs['Transmission Weight'].default_value = transmission; bs.inputs['IOR'].default_value = 1.5
  try: bs.inputs['Specular IOR Level'].default_value = spec
  except Exception: pass
  m['tile'] = 1.0; MATS[name] = m; return m
paint = K.get('frame_paint'); TN = K.get('tints', {})
def tsc(key, asset, name=None): return scan(asset, tint=TN.get(key), name=name or (key + '_' + asset if key in TN else None))
WP = [float(v) for v in os.environ['WALL_PAINT'].split(',')] if os.environ.get('WALL_PAINT') else K.get('wall_paint')   # modern rooms: smooth emulsion walls (a plaster scan read as mottled concrete indoors)
M = {'ext': tsc('ext', K['ext']), 'ext_in': flat('wall_paint_matte', tuple(WP), rough=0.88, spec=0.3) if WP else tsc('ext_in', K['ext_in']), 'int': flat('wall_paint_matte', tuple(WP), rough=0.88, spec=0.3) if WP else tsc('int', K['int']), 'floor': tsc('floor', K['floor']), 'floor_wet': tsc('floor_wet', K['floor_wet']),
     'floor_core': scan(K.get('floor_core', K['floor'])),
     'ceiling': flat('ceiling_paint_matte', tuple(K['ceiling_paint']), rough=0.85, spec=0.3) if K.get('ceiling_paint') else tsc('ceiling', K['ceiling']),
     'roof': tsc('roof', K['roof']), 'joinery': flat('joinery_painted', tuple(paint), rough=0.35, spec=0.25) if paint else scan(K['joinery']),   # painted frames are smooth paint (a tinted wood scan read brown in bld3)
     'door': scan(K['door_panel'], name='door_panel_' + K['door_panel']), 'slab_edge': scan(K['ext']),
     'glass': flat('window_glass', (0.9, 0.93, 0.92), rough=0.02, transmission=1.0, spec=0.5),
     'metal': flat('fittings_metal', (0.55, 0.53, 0.5), rough=0.35, metal=1.0), 'switch': flat('switch_plate', (0.86, 0.85, 0.82), rough=0.4),
     'lamp': flat('lamp_shade_linen', (0.85, 0.8, 0.7), rough=0.8)}
HW = [flat('door_handle_iron', (0.16, 0.15, 0.14), rough=0.6, metal=1.0), flat('door_handle_brass', (0.78, 0.6, 0.32), rough=0.3, metal=1.0), flat('door_handle_satin_steel', (0.62, 0.62, 0.6), rough=0.35, metal=1.0)]   # door furniture by era (leaf())
HG = [flat('door_hinge_iron', (0.16, 0.15, 0.14), rough=0.6, metal=1.0), flat('door_hinge_brass', (0.74, 0.57, 0.3), rough=0.35, metal=1.0), flat('door_hinge_steel', (0.6, 0.6, 0.58), rough=0.4, metal=1.0)]
if K.get('ext_upper'): M['ext_up'] = scan(K['ext_upper'], tint=TN.get('ext_upper'), name='ext_upper_' + K['ext_upper'])   # two-tone modern facades (cladding over render)
if K.get('ext_ground'): M['ext_g'] = scan(K['ext_ground'], name='ext_ground_' + K['ext_ground'])
if K.get('plinth'): M['plinth'] = scan(K['plinth'], tint=TN.get('plinth'), name='plinth_' + K['plinth'])
if K.get('half_timber'): M['beam'] = scan(K['half_timber'], tint=TN.get('beam'), name='half_timber_beam')
if K.get('chimney'): M['chimney'] = scan(K['chimney'], name='chimney_stack')
# ---- era I-III craft exteriors (b3 job 9): thatch laid as a thick soft mass with a block-cut ridge pinned by hazel
# (thatch.py), and wattle-and-daub walls with a hand-laid lumpy coat, cracks and fallen patches that show the woven
# wattle (daub.py), standing on an oak sill beam over the stone plinth. THATCH=0 / DAUB=0 give the old slab and box.
import thatch, daub, tiles
THATCH = 'thatch' in K['roof'] and K.get('roof_kind') != 'flat' and os.environ.get('THATCH', '1') == '1'
DAUB = bool(K.get('daub')) and os.environ.get('DAUB', '1') == '1'
RPC = sp.get('era') in ('II', 'III') and bool(K.get('course')) and not THATCH and K.get('roof_kind') != 'flat' and os.environ.get('ROOF_PIECES', '1') == '1'   # era III tile and slate roofs laid piece by piece
STAIN = DAUB and os.environ.get('DAUB_STAIN', '1') == '1'   # cracks that read from a distance: stains, halo, clay colour (daub.py stain=True)
DC = 0.05                                   # daub coat depth: the wall core stands DC back from the wall face above the plinth
PH_D = 0.45 if M.get('plinth') else 0.0     # plinth top (the core is thinned from here up)
SILL_TOP = PH_D + 0.2 if DAUB and M.get('plinth') else PH_D   # oak sill beam on the plinth; the coat starts on it
if sp.get('era') == 'VIII' and not K.get('plinth') and not K.get('skin') and os.environ.get('EXTERIOR', '1') == '1' and os.environ.get('FORM', '1') == '1' and os.environ.get('FORM_E8', '1') == '1':
  M['plinth'] = flat('base_course_dark_concrete', (0.2, 0.2, 0.19), rough=0.85, spec=0.3)   # b3 building-form: the wall stands on a dark base course, not straight on the deck
if sp.get('era') == 'II' and not K.get('plinth') and not K.get('daub') and os.environ.get('FORM', '1') == '1' and os.environ.get('FORM_E2', '1') == '1':
  M['plinth'] = scan(K.get('chimney') or 'stone_wall_04', name='plinth_rubble_footing')   # b3 building-form part 2: limewashed walls stand on a rubble footing course, not straight in the grass
DAUB_P = {}; GDAUB = []   # gables to daub: (face u, outward sign, timber cuts (v0, z0, v1, z1), upper edge z(v), end, coat bottom z)
if THATCH or DAUB: M['hazel'] = scan('bark_brown_01', name='hazel_spars')
FLOOR_OF = {'bath': 'floor_wet', 'wc': 'floor_wet', 'kitchen': 'floor_wet' if sp.get('era') in ('V', 'VI', 'VII') else 'floor', 'stair_core': 'floor_core',
            'corridor': 'floor_core', 'shop': 'floor_core' if sp.get('era') in ('VI', 'VII') else 'floor'}

# ---------------- mesh accumulators: one object per (group), many materials, world-metre box UVs
GROUPS = {}
root = bpy.data.objects.new('building', None); sc.collection.objects.link(root)
def G(name):
  if name not in GROUPS: GROUPS[name] = {'bm': bmesh.new(), 'mats': []}
  g = GROUPS[name]
  if not g['bm'].loops.layers.uv: g['bm'].loops.layers.uv.new('UVMap')
  return g
def mi(g, m):
  if m not in g['mats']: g['mats'].append(m)
  return g['mats'].index(m)
def quad_uv(f, uv, tile, n):
  for l in f.loops:
    co = l.vert.co
    if abs(n.z) > 0.7: u, v = co.x, co.y
    elif abs(n.x) > abs(n.y): u, v = co.y, co.z
    else: u, v = co.x, co.z
    l[uv].uv = (u / tile, v / tile)
def box(group, x0, y0, z0, x1, y1, z1, mat, mat_fn=None, local=False):
  """axis-aligned box in PLAN coords (x0..x1 etc.); mat_fn(normal) -> material picks per face (outside vs inside)"""
  if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4: return
  g = G(group); bm = g['bm']; uv = bm.loops.layers.uv['UVMap']; o = (0, 0) if local else (OX, OY)
  v = [bm.verts.new((x + o[0], y + o[1], z)) for x, y, z in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
  for idx, n in (((0, 3, 2, 1), Vector((0, 0, -1))), ((4, 5, 6, 7), Vector((0, 0, 1))), ((0, 1, 5, 4), Vector((0, -1, 0))), ((1, 2, 6, 5), Vector((1, 0, 0))),
                 ((2, 3, 7, 6), Vector((0, 1, 0))), ((3, 0, 4, 7), Vector((-1, 0, 0)))):
    f = bm.faces.new([v[i] for i in idx]); m = mat_fn(n, f) if mat_fn else mat; f.material_index = mi(g, m); quad_uv(f, uv, m.get('tile', 1.0), n)
def poly(group, pts, mat, close=True):
  g = G(group); bm = g['bm']; uv = bm.loops.layers.uv['UVMap']
  vs = [bm.verts.new((x + OX, y + OY, z)) for x, y, z in pts]; f = bm.faces.new(vs); f.normal_update()
  f.material_index = mi(g, mat); quad_uv(f, uv, mat.get('tile', 1.0), f.normal); return f
def prism(group, base, z0, z1, mat):
  """vertical prism over a convex polygon (plan coords)"""
  n = len(base)
  poly(group, [(x, y, z0) for x, y in base[::-1]], mat); poly(group, [(x, y, z1) for x, y in base], mat)
  for i in range(n):
    (ax, ay), (bx, by) = base[i], base[(i + 1) % n]; poly(group, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], mat)
def solid(group, pts_a, pts_b, mat):
  """solid between two matching polygons (each list of (x,y,z) plan coords, same winding)"""
  poly(group, pts_a[::-1], mat); poly(group, pts_b, mat); n = len(pts_a)
  for i in range(n): poly(group, [pts_a[i], pts_a[(i + 1) % n], pts_b[(i + 1) % n], pts_b[i]], mat)
def solid_out(group, pts_a, pts_b, mat):
  """solid() for convex prisms with every face turned away from the centre (callers needn't get the winding right)"""
  n = len(pts_a); cen = sum((Vector(v) for v in pts_a + pts_b), Vector()) / (2 * n); cen = Vector((cen.x + OX, cen.y + OY, cen.z))
  fs_ = [poly(group, pts_a, mat), poly(group, pts_b, mat)] + [poly(group, [pts_a[i], pts_a[(i + 1) % n], pts_b[(i + 1) % n], pts_b[i]], mat) for i in range(n)]
  for f_ in fs_:
    if f_.normal.dot(f_.calc_center_median() - cen) < 0: f_.normal_flip()
def node(name, loc, rot_z=0.0, parent=None, tw=None):
  e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.parent = parent or root
  e.location = loc; e.rotation_euler = (0, 0, rot_z)
  if tw is not None: e['tw'] = json.dumps(tw)
  return e
# ---- weathering in vertex colour (glTF COLOR_0 multiplies base colour in three.js and in Blender's importer, so the
# game shows the same grime as the pipeline renders): splash-back dirt at the wall foot, rain streaks under window
# sills, damp under the eaves, large-scale mottling, lichen/soot on roofs. Exterior groups are cut into a ~0.3 m grid
# first so the colour has vertices to live on. WEATHER=0 turns it off.
from mathutils import noise as _nz
WEATHER = float(os.environ.get('WEATHER', '1'))
# door architraves (era III+): moulded trim round every doorway on each room face; skirting stops at them
ARCH = sp.get('era') in ('III', 'IV', 'V', 'VI') and os.environ.get('ARCH', '1') == '1'   # 14 Dec precheck: e4 living +0.27, kitchen -0.15 (neutral), e7 modern living -0.69 -> off for VII+
ARW = 0.07 if ARCH else 0.0
SILLS = []
# ---- exterior pass (era IV-VII houses; EXTERIOR=0 turns it off): window frames set back in real reveals, sills that
# fill the reveal and throw water clear with a drip, lintels over every opening, a plinth course with a sloped top,
# boxed eaves (fascia + soffit) or a projecting roof-edge band on flat roofs, and round downpipes placed clear of every
# opening and leaf swing. Each era has its own trim (stone, cast stone, precast concrete, pressed steel flashing).
ERA = sp.get('era')
# b3 building-form (15 Dec): era VIII (Highward) joins the exterior pass with its own trim: deep reveals in the 0.3 m
# panel wall, anodised aluminium sills with a drip nose, head flashings, a dark base course where the wall meets the
# deck, the roof-edge band and hopper-headed downpipes. FORM_E8=0 (or FORM=0) = the old flush build.
import form as FM
E8 = ERA == 'VIII' and FM.on('FORM_E8') and not K.get('skin')
# b3 building-form part 2 (16 Dec): era II houses (the village of 400 years later at the end of chapter one): ledged plank
# doors, timber lintels and stone sills on the stone houses, rafter tails under the thatch, a chimney cap course with
# clay pots, worn threshold stones, soil and grass at the wall foot, and yard things that say who lives there.
E2F = ERA == 'II' and FM.on('FORM_E2')
EXT = (ERA in ('IV', 'V', 'VI', 'VII') or E8) and os.environ.get('EXTERIOR', '1') == '1' and not K.get('skin')
REV = float(K.get('reveal', {'IV': 0.11, 'V': 0.09, 'VI': 0.10, 'VII': 0.08, 'VIII': 0.14}.get(ERA, 0.0))) if EXT else 0.0   # frame's outer face back from the wall face
TRIM = {}
if EXT:
  if K.get('lintel'): TRIM['m'] = scan(K['lintel'], name='lintel_' + K['lintel'])
  elif ERA == 'IV': TRIM['m'] = flat('dressed_stone_trim', (0.66, 0.63, 0.57), rough=0.88, spec=0.3)
  elif ERA == 'V': TRIM['m'] = flat('cast_stone_trim', (0.71, 0.68, 0.62), rough=0.86, spec=0.3)
  elif ERA == 'VI': TRIM['m'] = flat('precast_concrete_trim', (0.6, 0.6, 0.58), rough=0.9, spec=0.3)
  elif ERA == 'VIII': TRIM['m'] = flat('anodised_alu_trim_bronze', (0.23, 0.2, 0.17), rough=0.38, metal=1.0)
  else: TRIM['m'] = flat('flashing_paint_graphite', (0.17, 0.18, 0.19), rough=0.55, spec=0.2)
  # sill: (nose proud of the wall, nose height, top above the reveal floor, ears past the jambs)
  TRIM['sill'] = {'IV': (0.055, 0.1, 0.035, 0.06), 'V': (0.05, 0.075, 0.03, 0.05), 'VI': (0.045, 0.07, 0.025, 0.04), 'VII': (0.035, 0.04, 0.012, 0.012), 'VIII': (0.05, 0.035, 0.012, 0.02)}[ERA]
  # lintel: (height, proud of the wall, ears past the jambs)
  TRIM['lintel'] = {'IV': (0.18, 0.015, 0.1), 'V': (0.15, 0.012, 0.1), 'VI': (0.2, 0.01, 0.15), 'VII': (0.05, 0.02, 0.0), 'VIII': (0.06, 0.018, 0.0)}[ERA]
EAVE_CAP = {}   # (orient, wall line) -> highest z a lintel on that wall may reach (soffit / roof band underside)
PLINTH = (0.0, 0.0)   # (height, proud) of the plinth course, read by the downpipes
PATH_X = None   # front path span (plan x): the plinth stops there, the path runs up to the door step
# later-era weathering (wear.py, eras IV-VII): sill-end and coping streaks, gutter drips, balcony stains, moss/algae by
# sun, corner wear, brick soot / washed-out pointing / salt bloom, faded paint. Each has its own WEAR_* flag (0 = off).
import wear as _wear
WR = _wear.Wear(ERA, W, D, N, H, SEED, K, sp, OX, OY)
def weather_rgb(p, n, name, ext_face=True):
  x, y, z = p.x, p.y, p.z; k = 1.0; tint = [1.0, 1.0, 1.0]
  mott = _nz.noise(Vector((x * 0.45, y * 0.45, z * 0.45 + SEED)))
  fine = _nz.noise(Vector((x * 2.3, y * 2.3, z * 2.3 + SEED * 3)))
  if 'roof' in name and 'gutter' not in name:
    k *= 0.86 + 0.1 * mott + 0.05 * fine
    li = max(0.0, _nz.noise(Vector((x * 0.9, y * 0.9, z + SEED * 7))) - 0.25) * 1.4   # lichen/moss patches
    tint = [1.0 - 0.12 * li, 1.0 - 0.02 * li, 1.0 - 0.18 * li]
  else:
    k *= 0.91 + 0.09 * mott + 0.04 * fine   # owner gap sheet 12 Dec: 'flat walls' (was 0.93/0.06/0.03)
    if z < 0.9: k *= 1.0 - 0.28 * math.exp(-max(0.0, z) / 0.35) * (0.8 + 0.4 * max(0, fine))   # rain splash at the foot
    zt = N * H
    if abs(n.z) < 0.5 and zt - 0.7 < z < zt + 0.05: k *= 0.9 + 0.1 * (zt - z) / 0.7            # damp under the eaves
    for (ax, a0, a1, zs, c_) in SILLS:                                                          # streaks under sills
      u = x if ax == 'x' else y; w_ = y if ax == 'x' else x
      if a0 - 0.05 < u < a1 + 0.05 and z < zs and abs(w_ - c_) < 0.08:
        st = 0.5 + 0.5 * _nz.noise(Vector((u * 9.0, SEED, 0.0)))
        k *= 1.0 - 0.16 * st * math.exp(-(zs - z) / 0.9)
  k, tint = WR.rgb(p, n, name, k, tint, ext_face)
  k = 1.0 - (1.0 - k) * WEATHER; tint = [1.0 - (1.0 - t_) * WEATHER for t_ in tint]   # WEATHER scales the strength (1 = as tuned)
  return (max(0.05, k * tint[0]), max(0.05, k * tint[1]), max(0.05, k * tint[2]), 1.0)
def sill_z(p):
  """height of the window sill under p (mesh coords), for paint wear on bottom rails"""
  best = None
  for (ax, a0, a1, zs, c_) in SILLS:
    u, w_ = (p.x, p.y) if ax == 'x' else (p.y, p.x)
    if a0 - 0.05 < u < a1 + 0.05 and abs(w_ - c_) < 0.6 and zs - 0.06 < p.z < zs + 2.6 and (best is None or zs > best): best = zs
  return best
WEATHER_GROUPS = ('walls_ext', 'walls_daub', 'wattle', 'plinth', 'site_wall', 'roof', 'gables', 'timbers', 'chimney', 'parapet', 'core', 'lintels', 'sills')
def finish_groups():
  for name, g in GROUPS.items():
    bm = g['bm']
    if not bm.faces: bm.free(); continue
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    if g.get('dense'): import uvfix; uvfix.fix_collapsed(bm)   # crack walls and rod ends seen edge-on by their projection (glb_audit uvcollapse)
    wx = WEATHER > 0 and any(k in name for k in WEATHER_GROUPS) and not g.get('local')
    if wx and not g.get('dense'):   # dense craft meshes (thatch, daub coat, hazel) already have vertices for the colour
      WR.cuts(name, bm, bmesh)   # narrow marks (streaks, corners, tide line) get their own cut lines first
      step = 0.5 if 'roof' in name else 0.3
      vs = [v.co for v in bm.verts]
      for ax in range(3):
        lo_, hi_ = min(v[ax] for v in vs), max(v[ax] for v in vs); t_ = lo_ + step
        while t_ < hi_:
          no = Vector((0, 0, 0)); no[ax] = 1.0; co = Vector((0, 0, 0)); co[ax] = t_
          bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
          t_ += step
      uv = bm.loops.layers.uv['UVMap']
      for f in bm.faces:
        n_ = f.normal; m_ = g['mats'][f.material_index]; tile = m_.get('tile', 1.0)
        for l in f.loops:
          co = l.vert.co
          if abs(n_.z) > 0.7: u_, v_ = co.x, co.y
          elif abs(n_.x) > abs(n_.y): u_, v_ = co.y, co.z
          else: u_, v_ = co.x, co.z
          if 'roof' not in name or abs(n_.z) > 0.99 or abs(n_.z) < 0.05: l[uv].uv = (u_ / tile, v_ / tile)
    col = bm.loops.layers.color.new('Col') if True else None
    tn_ = bm.verts.layers.float_color.get('tint')   # daub.py stain: damp streaks and clay colour (white where unset)
    ao = bm.verts.layers.float.get('ao')   # daub.py: cracks and patch rims darker (occlusion the game can't compute)
    pw = WR.PAINT and WR.on and (name.endswith('_windows') or name == 'eaves_boards' or (g.get('local') and ('sash' in name or 'casement' in name)))
    xf_ = None
    if pw and g.get('local') and g.get('parent') is not None:   # leaves are built in their hinge node's frame: paint by world place
      nd_ = g['parent']; xf_ = (Vector(nd_.location), Matrix.Rotation(nd_.rotation_euler.z, 3, 'Z'))
    for f in bm.faces:
      m_f = g['mats'][f.material_index]; ext_f = m_f is not M['ext_in'] and m_f is not M['int']
      pj = pw and m_f is M['joinery']
      if pj:
        pc_ = f.calc_center_median(); pn_ = f.normal.copy()
        if xf_: pc_ = xf_[0] + xf_[1] @ pc_; pn_ = xf_[1] @ pn_
        near_ = abs(pc_.x) > W / 2 - 0.55 or abs(pc_.y) > D / 2 - 0.55
        pj = near_ and (pn_.z > 0.5 or (abs(pn_.z) < 0.5 and pn_.x * pc_.x + pn_.y * pc_.y > 0)) or name == 'eaves_boards'
      pb_ = WR.BALCONY and WR.on and name.endswith('_balcony') and m_f is M['slab_edge']   # balcony slab edge: the drip line
      if pb_: zf_ = [l.vert.co.z for l in f.loops]; zlo_, zhi_ = min(zf_), max(zf_)
      for l in f.loops:
        if pb_:
          c3 = WR.slab(l.vert.co, f.normal, zlo_, zhi_); l[col] = (c3[0], c3[1], c3[2], 1.0); continue
        if pj:
          q_ = l.vert.co.copy()
          if xf_: q_ = xf_[0] + xf_[1] @ q_
          c3 = WR.paint(q_, pn_, sill_z); l[col] = (c3[0], c3[1], c3[2], 1.0); continue
        c_ = weather_rgb(l.vert.co - Vector((0, 0, 0)), f.normal, name, ext_f) if wx else (1.0, 1.0, 1.0, 1.0)
        if ao is not None: a_ = l.vert[ao]; c_ = (c_[0] * a_, c_[1] * a_, c_[2] * a_, 1.0)
        if tn_ is not None and l.vert[tn_][3] > 0.5: t_ = l.vert[tn_]; c_ = (c_[0] * t_[0], c_[1] * t_[1], c_[2] * t_[2], 1.0)
        l[col] = c_
    if ao is not None: bm.verts.layers.float.remove(ao)
    if tn_ is not None: bm.verts.layers.float_color.remove(tn_)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in g['mats']: me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = g.get('parent') or root
    if 'parent' in g: o.matrix_parent_inverse = g['parent'].matrix_world.inverted()
def rect_minus(r, holes):
  out = [r]
  for h in holes:
    nxt = []
    for (a0, b0, a1, b1) in out:
      if h[0] >= a1 or h[2] <= a0 or h[1] >= b1 or h[3] <= b0: nxt.append((a0, b0, a1, b1)); continue
      if h[1] > b0: nxt.append((a0, b0, a1, h[1]))
      if h[3] < b1: nxt.append((a0, h[3], a1, b1))
      y0_, y1_ = max(b0, h[1]), min(b1, h[3])
      if h[0] > a0: nxt.append((a0, y0_, h[0], y1_))
      if h[2] < a1: nxt.append((h[2], y0_, a1, y1_))
    out = nxt
  return [o for o in out if o[2] - o[0] > 1e-3 and o[3] - o[1] > 1e-3]
ROOMS = {r['id']: r for r in P['rooms']}
def rc(rid):
  r = ROOMS[rid]; c = r['cell']; return ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)

# ---------------- stairwell holes per floor (in the slab of floor f, from the flight below)
HOLES = {f: [] for f in range(N + 1)}
for st in P['stairs']:
  f = st['floor'] + 1
  if st.get('kind') == 'dogleg': HOLES[f].append((st['x0'], st['y0'], st['x1'], st['y1'] + st['land']))
  else: HOLES[f].append((st['x0'], st['y0'] + 0.8, st['x1'], st['y1']))

# ---------------- walls with openings
def ext_side(op_or_wall, rid):
  """+1 if the room's centre lies at larger coordinate than the wall line"""
  cx, cy = rc(rid); c = op_or_wall['c']; return 1 if ((cy if op_or_wall['orient'] == 'x' else cx) > c) else -1
for wl in P['walls']:
  f = wl['floor']; o, c, a, b, t, ext = wl['orient'], wl['c'], wl['a'], wl['b'], wl['t'], wl['ext']
  z0 = f * H; ztop = (f + 1) * H if ext else (f + 1) * H - SL
  if ext and f == 0 and M.get('plinth'): pass
  # end treatment: x walls run over the junctions, y walls stop at faces
  def ex_end(v, hi_end):   # end on the exterior line: exterior walls fill the corner, interior walls stop inside the exterior wall
    on_ext = abs(v - (W - TE / 2 if hi_end else TE / 2)) < 1e-6 if o == 'x' else abs(v - (D - TE / 2 if hi_end else TE / 2)) < 1e-6
    return on_ext
  def runs_on(v):   # another wall continues in line from this end: they abut, no overrun (coincident faces render black)
    return any(w2 is not wl and w2['floor'] == f and w2['orient'] == o and abs(w2['c'] - c) < 1e-6 and (abs(w2['a'] - v) < 1e-6 or abs(w2['b'] - v) < 1e-6) for w2 in P['walls'])
  def through(v):   # a y wall runs on past this end (T-junction on its side): stop at its face, not inside it
    return next((w2['t'] for w2 in P['walls'] if w2['floor'] == f and w2['orient'] != o and abs(w2['c'] - v) < 1e-6 and w2['a'] + 1e-6 < c < w2['b'] - 1e-6), None)
  def x_end(v, hi_end):
    if ex_end(v, hi_end): return (TE / 2 if ext else -TE / 2)
    if runs_on(v): return 0.0
    tt = through(v)
    return -tt / 2 if tt is not None and not ext else TI / 2
  if o == 'x': a, b = a - x_end(a, False), b + x_end(b, True)   # interior walls stop at the exterior wall's inner face (world rules: no solid inside another)
  else: a, b = a + (TE / 2 if abs(a - TE / 2) < 1e-6 else TI / 2), b - (TE / 2 if abs(b - (D - TE / 2)) < 1e-6 else TI / 2)
  ops = sorted([op for op in P['opens'] if op['floor'] == f and op['orient'] == o and abs(op['c'] - c) < 1e-6 and a < op['at'] < b], key=lambda q: q['at'])
  if ext:
    inside = (1 if c < D / 2 else -1) if o == 'x' else (1 if c < W / 2 else -1)
    def mf(n, f_, inside=inside, o=o, f=f):
      nn = n.y if o == 'x' else n.x
      return M['ext_in'] if nn * inside > 0.5 else (M['ext_g'] if f == 0 and 'ext_g' in M else M['ext_up'] if f >= 1 and 'ext_up' in M else M['ext'])
  else: mf = lambda n, f_: M['int']
  grp = 'f%d_walls_%s' % (f, 'ext' if ext else 'int')
  dw_ = DAUB and ext
  if dw_:   # daub wall: the core stops DC behind the face above the plinth; the coat (daub.py) fills that skin
    so_ = -inside; face_ = c + so_ * t / 2; zb0_ = PH_D if f == 0 else z0
    zc0_ = SILL_TOP if f == 0 else z0 + 0.002; zc1_ = ztop - (0.003 if f == N - 1 else 0.002)
    Lw_ = W if o == 'x' else D
    DP_ = DAUB_P.setdefault((f, o, c), {'face': face_, 'sg': so_, 'pieces': [], 'corners': []})
  def box_(p0, p1, d0, d1, zz0, zz1):   # d across the wall, from its centre line
    if o == 'x': box(grp, p0, c + min(d0, d1), zz0, p1, c + max(d0, d1), zz1, None, mf)
    else: box(grp, c + min(d0, d1), p0, zz0, c + max(d0, d1), p1, zz1, None, mf)
  def piece(p0, p1, zz0, zz1):
    if not dw_: box_(p0, p1, -t / 2, t / 2, zz0, zz1); return
    if zz0 < zb0_ - 1e-6: box_(p0, p1, -t / 2, t / 2, zz0, min(zz1, zb0_))
    za_ = max(zz0, zb0_)
    if zz1 - za_ > 1e-4:
      q0, q1 = p0, p1
      if o == 'x':   # the x walls' coat wraps the corners: their core pulls back DC from the corner faces
        if p0 < 1e-6: q0 = DC
        if p1 > Lw_ - 1e-6: q1 = Lw_ - DC
      box_(q0, q1, -so_ * t / 2, so_ * (t / 2 - DC), za_, zz1)
    c0, c1 = max(zz0, zc0_), min(zz1, zc1_)
    if c1 - c0 > 0.02:
      u0_, u1_ = p0, p1
      if o == 'y':   # the y walls' coat stops short of the x walls' coat at the corners
        if abs(p0 - TE) < 1e-6: u0_ = DC + 0.003
        if abs(p1 - (Lw_ - TE)) < 1e-6: u1_ = Lw_ - DC - 0.003
      DP_['pieces'].append((u0_, u1_, c0, c1))
  cur = a
  for op in ops:
    l, r_ = op['at'] - op['w'] / 2, op['at'] + op['w'] / 2
    piece(cur, l, z0, ztop)
    if dw_:
      DP_['corners'] += [(l, z0 + op['head'], -1, 1), (r_, z0 + op['head'], 1, 1)] + ([(l, z0 + op['sill'], -1, -1), (r_, z0 + op['sill'], 1, -1)] if op['sill'] > 0 else [])
    if op['sill'] > 0: piece(l, r_, z0, z0 + op['sill'])
    if z0 + op['head'] < ztop: piece(l, r_, z0 + op['head'], ztop)
    cur = r_
  piece(cur, b, z0, ztop)
  wl['ops'] = ops

# ---------------- openings: door leaves on hinge nodes, frames, windows with glass and opening casements/sashes/shutters
DOORS = []; E2_DOORS = []; E2_POTS = []
SOFT_RGB = [(0.93, 0.91, 0.86), (0.88, 0.86, 0.8), (0.8, 0.78, 0.74), (0.9, 0.88, 0.84), (0.62, 0.58, 0.52), (0.55, 0.6, 0.62)]
def soft(op, f, o, c, t, l, r_, zs, zh, s_in, rt_, room_of_soft=(None,)):
  """window dressing inside every lived-in window: real facades show curtains, nets and blinds (bld3: bare holes read
  black and CG). Modern offices/flats: roller blind part-way down; homes: a pair of drawn-back curtains on a rail, often
  a net. Fabric hangs from the head to the sill, 0.06-0.10 m off the inner wall face, so it never meets item slots."""
  rnd_ = random.Random(hash((f, o, round(c, 2), round(op['at'], 2), SEED)) & 0xffff)
  key = 'soft_%d' % rnd_.randrange(len(SOFT_RGB))
  if key not in M: M[key] = flat('fabric_' + key, SOFT_RGB[int(key[5:])], rough=0.9, spec=0.2)
  face = c + s_in * t / 2; g = 'f%d_soft' % f
  def S(a0, a1, z0_, z1_, d0, d1, mat):
    zc_ = (f + 1) * H - SL - 0.004; dz_ = max(0.0, z1_ - zc_); z0_, z1_ = z0_ - dz_, z1_ - dz_   # never up into the ceiling plane: shift down whole (clamping both would give twin top faces)
    q0, q1 = sorted((face + s_in * d0, face + s_in * d1))
    if o == 'x': box(g, a0, q0, z0_, a1, q1, z1_, mat)
    else: box(g, q0, a0, z0_, q1, a1, z1_, mat)
  modern = sp.get('era') in ('VI', 'VII') or rt_ in ('office', 'meeting', 'study')
  # a door on a perpendicular wall that opens flat against this wall parks its leaf over the window's inner face:
  # then only a blind rolled up above the door head (gate found curtains there, 11 Dec)
  z0w = f * H; zmin = -1e9
  for dop in P['opens']:
    if dop['floor'] != f or dop['orient'] == o or dop['sill'] > 0 or dop['kind'] not in ('door', 'flat_door', 'balcony_door', 'front_door', 'back_door'): continue
    lo_, hi_ = dop['at'] - dop['w'] / 2, dop['at'] + dop['w'] / 2
    hinge_ = lo_ if dop.get('hinge', 'lo') == 'lo' else hi_
    if abs(hinge_ - c) > 0.9 or not (l - dop['w'] - 0.3 < dop['c'] < r_ + dop['w'] + 0.3): continue
    zmin = max(zmin, z0w + dop['head'] + 0.06)
  # things standing against this wall under/beside the window (lamp on a bedside table, machine on a counter):
  # fabric must stay above them
  for sl in P['slots']:
    if sl['room'] != room_of_soft[0]: continue
    bx = sl['box']; a_lo, a_hi = (bx[0], bx[2]) if o == 'x' else (bx[1], bx[3]); d_lo, d_hi = (bx[1], bx[3]) if o == 'x' else (bx[0], bx[2])
    near = min(abs(d_lo - face), abs(d_hi - face)) < 0.25
    if near and a_hi > l - 0.05 and a_lo < r_ + 0.05: zmin = max(zmin, z0w + sl.get('z', 0.0) + bx[4] + 0.04)
  if zmin > -1e8:
    if zh - zmin < 0.04: return
    S(l + 0.02, r_ - 0.02, zh - 0.02, zh + 0.07, 0.03, 0.09, M['metal' if modern else key]); S(l + 0.05, r_ - 0.05, max(zmin, zh - 0.25), zh - 0.02, 0.055, 0.062, M[key]); return
  if modern or rt_ in ('kitchen', 'bath', 'wc', 'shop', 'workshop') or rnd_.random() < 0.3:   # roller blind (kitchens: things stand on the counter under it): cassette at the head + blind pulled 20-60% down
    drop = (zh - zs) * rnd_.uniform(0.2, 0.6)
    S(l + 0.02, r_ - 0.02, zh - 0.02, zh + 0.07, 0.03, 0.09, M['metal' if modern else key])
    S(l + 0.05, r_ - 0.05, zh - drop, zh - 0.02, 0.055, 0.062, M[key])
    S(l + 0.05, r_ - 0.05, zh - drop - 0.03, zh - drop, 0.05, 0.068, M['metal' if modern else key])
    return
  S(l, r_, zh + 0.1, zh + 0.125, 0.064, 0.1, M['metal'])   # rail (wider than the folds' planes)
  for side in (0, 1):   # two curtains gathered at the sides as folds
    w_ = min(rnd_.uniform(0.18, 0.3), (r_ - l) * 0.3); a0 = l + 0.01 if side == 0 else r_ - 0.01 - w_   # stacked inside the opening's width: door leaves beside a window stay clear
    nf = 5
    for k in range(nf):
      d_ = 0.07 + (0.02 if k % 2 else 0.0)
      S(a0 + w_ * k / nf, a0 + w_ * (k + 1) / nf, zs - 0.02 if zs > op['sill'] + 0.01 else zs, zh + 0.1, d_, d_ + 0.012, M[key])
  if rnd_.random() < 0.5:   # net curtain across the glass
    M.setdefault('net', flat('fabric_net_voile', (0.95, 0.95, 0.93), rough=0.9, spec=0.2, transmission=0.6))
    S(l + 0.02, r_ - 0.02, zs + 0.02, zh + 0.05, 0.05, 0.053, M['net'])
def frame_bars(group, o, c, t, l, r_, zs, zh, fw, depth, at_off, mat, sill=True):
  """jambs + head (+ sill if zs>0) of a frame sitting at plane offset at_off from the wall centreline"""
  if o == 'x':
    y0_, y1_ = c + at_off - depth / 2, c + at_off + depth / 2
    box(group, l, y0_, zs, l + fw, y1_, zh, mat); box(group, r_ - fw, y0_, zs, r_, y1_, zh, mat); box(group, l + fw, y0_, zh - fw, r_ - fw, y1_, zh, mat)   # head/sill BETWEEN the jambs: coincident faces in the corners render black in Cycles (self-shadowing) and z-fight in game
    if sill: box(group, l + fw, y0_, zs, r_ - fw, y1_, zs + fw, mat)
  else:
    x0_, x1_ = c + at_off - depth / 2, c + at_off + depth / 2
    box(group, x0_, l, zs, x1_, l + fw, zh, mat); box(group, x0_, r_ - fw, zs, x1_, r_, zh, mat); box(group, x0_, l + fw, zh - fw, x1_, r_ - fw, zh, mat)
    if sill: box(group, x0_, l + fw, zs, x1_, r_ - fw, zs + fw, mat)
def along(group, o, face, sg, u0, u1, prof, mat):
  """a convex profile [(d out from the wall face, z), ...] run along a wall face from u0 to u1 (plan coords)"""
  P3 = (lambda u, d, z: (u, face + sg * d, z)) if o == 'x' else (lambda u, d, z: (face + sg * d, u, z))
  solid_out(group, [P3(u0, d, z) for d, z in prof], [P3(u1, d, z) for d, z in prof], mat)
LEAFN = [0]
# b3 building-form: modern leaves (era VII-VIII) glaze with a sealed double unit (two panes, spacer, beads) so the glass
# has depth and edges; FORM_GLAZE=0 = the old single 8 mm sheet
GLZ = sp.get('era') in ('VII', 'VIII') and FM.on('FORM_GLAZE')
if GLZ: M['spacer'] = flat('glazing_spacer_alu', (0.11, 0.11, 0.115), rough=0.5, metal=1.0)
def leaf(name, o, c, at_plane, hinge_a, across, width, z0_, height, thick, mat, swing, tw, panes=None, glass=False, knob=True):
  """a hinged leaf (door, casement, shutter) on its own node: origin on the hinge line at the wall face it swings
  from, local +X across the opening; the leaf body lies on the wall side of the hinge line so it swings clear of the
  jamb. swing = (world sign along the wall normal it opens toward, degrees); (0, 0) = no swing (sash)"""
  hx, hy = (hinge_a, at_plane) if o == 'x' else (at_plane, hinge_a)
  ang = 0.0 if o == 'x' else math.pi / 2
  if across < 0: ang += math.pi
  ss, deg = swing; sl = (ss * across if o == 'x' else ss * -across) or 1
  ya, yb = (-thick, 0.0) if sl > 0 else (0.0, thick)
  t_ = dict(tw, hinge_axis=[0, 0, 1], closed_deg=0, width=round(width, 3), height=round(height, 3))
  if deg and knob and not glass and deg > 80 and os.environ.get('DOOR_HW', '1') == '1': deg = 80   # 16 Dec: a door stop holds it at 80 deg, or the knob/lever (7 cm proud) hits the wall it opens against
  if deg: t_['open_deg'] = sl * deg
  LEAFN[0] += 1; name = '%s_%d' % (name, LEAFN[0])   # unique: a reused name would overwrite another leaf's mesh
  nd = node(name, (hx + OX, hy + OY, z0_), ang, tw=t_)
  gname = name + '_leaf'; GROUPS[gname] = {'bm': bmesh.new(), 'mats': [], 'parent': nd, 'local': True}; GROUPS[gname]['bm'].loops.layers.uv.new('UVMap')
  if glass:
    fw = 0.05
    box(gname, 0.004, ya, 0, width, yb, fw, mat, local=True); box(gname, 0.004, ya, height - fw, width, yb, height, mat, local=True)
    box(gname, 0.004, ya, fw, fw, yb, height - fw, mat, local=True); box(gname, width - fw, ya, fw, width, yb, height - fw, mat, local=True)
    cols, rows = panes or (1, 1); ym = (ya + yb) / 2
    if GLZ:   # sealed double-glazed units, one per light: full-depth glazing bars, then two 6 mm panes on a 12 mm cavity, a dark spacer bar round each unit's edge and a bead each side
      xs = [fw] + [fw + (width - 2 * fw) * i / cols for i in range(1, cols)] + [width - fw]; zs = [fw] + [fw + (height - 2 * fw) * j / rows for j in range(1, rows)] + [height - fw]
      for x_ in xs[1:-1]: box(gname, x_ - 0.012, ya + 0.002, fw, x_ + 0.012, yb - 0.002, height - fw, mat, local=True)
      for z_ in zs[1:-1]: box(gname, fw, ya + 0.003, z_ - 0.012, width - fw, yb - 0.003, z_ + 0.012, mat, local=True)   # a hair shallower than the uprights: no coincident faces at the crossings
      e_ = 0.0008; sp_, bd_ = 0.009, 0.014
      for i in range(cols):
        for j in range(rows):
          X0 = xs[i] + (0.012 if i else 0.0); X1 = xs[i + 1] - (0.012 if i < cols - 1 else 0.0); Z0 = zs[j] + (0.012 if j else 0.0); Z1 = zs[j + 1] - (0.012 if j < rows - 1 else 0.0)
          for yg in (ym - 0.015, ym + 0.009): box(gname, X0 + e_, yg, Z0 + e_, X1 - e_, yg + 0.006, Z1 - e_, M['glass'], local=True)
          box(gname, X0 + e_, ym - 0.0085, Z0 + e_, X1 - e_, ym + 0.0085, Z0 + sp_, M['spacer'], local=True); box(gname, X0 + e_, ym - 0.0085, Z1 - sp_, X1 - e_, ym + 0.0085, Z1 - e_, M['spacer'], local=True)
          box(gname, X0 + e_, ym - 0.0085, Z0 + sp_ + e_, X0 + sp_, ym + 0.0085, Z1 - sp_ - e_, M['spacer'], local=True); box(gname, X1 - sp_, ym - 0.0085, Z0 + sp_ + e_, X1 - e_, ym + 0.0085, Z1 - sp_ - e_, M['spacer'], local=True)
          for y0b, y1b in ((ya + 0.004, ym - 0.0155), (ym + 0.0155, yb - 0.004)):
            if y1b - y0b < 0.002: continue
            box(gname, X0 + e_, y0b, Z0 + e_, X1 - e_, y1b, Z0 + bd_, mat, local=True); box(gname, X0 + e_, y0b, Z1 - bd_, X1 - e_, y1b, Z1 - e_, mat, local=True)
            box(gname, X0 + e_, y0b, Z0 + bd_ + e_, X0 + bd_, y1b, Z1 - bd_ - e_, mat, local=True); box(gname, X1 - bd_, y0b, Z0 + bd_ + e_, X1 - e_, y1b, Z1 - bd_ - e_, mat, local=True)
    else:
      for i in range(1, cols): x_ = fw + (width - 2 * fw) * i / cols; box(gname, x_ - 0.012, ym - thick / 3, fw, x_ + 0.012, ym + thick / 3, height - fw, mat, local=True)
      for j in range(1, rows): z_ = fw + (height - 2 * fw) * j / rows; box(gname, fw, ym - thick / 3.4, z_ - 0.012, width - fw, ym + thick / 3.4, z_ + 0.012, mat, local=True)   # a hair thinner than the uprights: no coincident faces at the crossings
      box(gname, fw, ym - 0.004, fw, width - fw, ym + 0.004, height - fw, M['glass'], local=True)
  elif E2F:   # ledged plank leaf: boards with hairline joints, ledges on the side it opens into (a hair off the boards)
    nb_ = max(3, int(round((width - 0.01) / 0.16))); bw_ = (width - 0.01) / nb_; rq_ = random.Random(hash((name, SEED)) & 0xffff)
    lf_ = ya > -1e-6; ft_ = yb - ya; bya, byb = (ya, yb - ft_ * 0.4) if not lf_ else (ya + ft_ * 0.4, yb)
    for i_ in range(nb_):
      x0b = 0.006 + i_ * bw_; x1b = x0b + bw_ - 0.0025; dt_ = rq_.uniform(-0.0025, 0.0025); dh_ = rq_.uniform(0.0, 0.006)
      box(gname, x0b, bya + (dt_ if not lf_ else 0), dh_, min(x1b, width - 0.004), byb - (dt_ if lf_ else 0), height - rq_.uniform(0.0, 0.004), mat, local=True)
    lya, lyb = (yb - ft_ * 0.4 + 0.0005, yb) if not lf_ else (ya, ya + ft_ * 0.4 - 0.0005)
    lh2 = 0.12 if height > 1.2 else 0.09
    zls_ = (0.16, height * 0.5 - 0.06, height - 0.28) if height > 1.2 else ((0.07, height - 0.07 - lh2) if height > 0.45 else (height / 2 - lh2 / 2,))
    for zl_ in zls_:
      box(gname, 0.05, lya, zl_, width - 0.05, lyb, zl_ + lh2, M['joinery'], local=True)
  else:
    box(gname, 0.006, ya, 0, width - 0.004, yb, height, mat, local=True)
  # 16 Dec owner review (detail gate): real doors read real by their small parts. Door furniture by era: an iron
  # thumb-latch bar (I-III), a brass knob on a round rose (IV-V), a satin lever on a rose (VI+); butt-hinge knuckles on
  # the hinge edge. Handles sit just off each face, knuckles on the hinge line just inside the leaf's edge.
  en_ = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7}.get(sp.get('era'), 6)
  hw = HW[0 if en_ <= 3 else 1 if en_ <= 5 else 2]; hg = HG[0 if en_ <= 3 else 1 if en_ <= 5 else 2]
  if knob and os.environ.get('DOOR_HW', '1') == '1':
    zk = height * 0.47 if not glass else height * 0.5; xk = width - 0.075
    for side in (-1, 1):
      y0_ = ya if side < 0 else yb
      if en_ <= 3:   # iron latch bar on a plate
        lbox(gname, xk - 0.015, y0_, zk - 0.07, xk + 0.015, y0_ + side * 0.004, zk + 0.07, hw)
        lbox(gname, xk - 0.007, y0_ + side * 0.004, zk - 0.05, xk + 0.007, y0_ + side * 0.022, zk + 0.05, hw)
      else:
        lcyl(gname, xk, zk, y0_, y0_ + side * 0.008, 0.026, hw)                  # rose
        lcyl(gname, xk, zk, y0_ + side * 0.008, y0_ + side * 0.045, 0.008, hw)   # neck
        if en_ <= 5: lcyl(gname, xk, zk, y0_ + side * 0.045, y0_ + side * 0.07, 0.025, hw, n=14)   # knob
        else: lbox(gname, xk - 0.11, y0_ + side * 0.045, zk - 0.009, xk + 0.009, y0_ + side * 0.063, zk + 0.009, hw)   # lever toward the hinge
  if os.environ.get('DOOR_HW', '1') == '1' and height > 0.5 and (knob or glass):   # not shutters: a knuckle on the wall face hit the wall at full swing (e2 potter's house)
    zs_ = [0.15, 0.85] + ([0.5] if height > 1.8 and not glass else [])
    for f_ in zs_:
      zc_ = height * f_; lcylz(gname, 0.006, (ya + yb) / 2 if glass else ya + 0.004, zc_ - (0.045 if height > 1.2 else 0.03), zc_ + (0.045 if height > 1.2 else 0.03), 0.0055, hg)
  if knob and E2F:   # era II: a wooden pull beside the iron latch bar (b3-building-form)
    zk2 = height * 0.5
    for y_, y2_ in ((ya - 0.045, ya - 0.002), (yb + 0.002, yb + 0.045)):
      box(gname, width - 0.15, y_, zk2 - 0.11, width - 0.11, y2_, zk2 + 0.11, M['joinery'], local=True)
  return nd
def lbox(gname, x0, y0, z0, x1, y1, z1, mat): box(gname, min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1), mat, local=True)
def _lfaces(gname, rings, mat):
  g = G(gname); bm = g['bm']; uv = bm.loops.layers.uv['UVMap']; k = mi(g, mat); vs = [[bm.verts.new(c) for c in r] for r in rings]; n = len(rings[0])
  cen = sum((Vector(c) for r in rings for c in r), Vector()) / (n * len(rings)); fs_ = [bm.faces.new(vs[0]), bm.faces.new(vs[-1])]
  for a, b in zip(vs[:-1], vs[1:]): fs_ += [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
  for f_ in fs_:
    f_.normal_update()
    if f_.normal.dot(f_.calc_center_median() - cen) < 0: f_.normal_flip()
    f_.material_index = k; quad_uv(f_, uv, mat.get('tile', 1.0), f_.normal)
def lcyl(gname, cx, cz, y0, y1, r, mat, n=12):   # cylinder along y (leaf-local coords)
  _lfaces(gname, [[(cx + r * math.cos(2 * math.pi * i / n), y_, cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for y_ in (y0, y1)], mat)
def lcylz(gname, cx, cy, z0, z1, r, mat, n=10):   # cylinder along z (hinge knuckle)
  _lfaces(gname, [[(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z_) for i in range(n)] for z_ in (z0, z1)], mat)
for op in P['opens']:
  f = op['floor']; o, c, w = op['orient'], op['c'], op['w']; z0 = f * H; l, r_ = op['at'] - w / 2, op['at'] + w / 2
  t = TE if any(abs(c - v) < 1e-6 for v in ((TE / 2, D - TE / 2) if o == 'x' else (TE / 2, W - TE / 2))) else TI
  kind = op['kind']; room = op['rooms'][0] if op['rooms'][0] else op['rooms'][1]
  if kind in ('door', 'front_door', 'back_door', 'flat_door', 'balcony_door'):
    into = op['into']; s_in = ext_side(op, into)
    fw = 0.045; frame_bars('f%d_joinery' % f, o, c, t, l, r_, z0, z0 + op['head'], fw, t - 0.002, 0.0, M['joinery'], sill=False)
    plane = c + s_in * (t / 2 - 0.004); hinge_lo = op.get('hinge', 'lo') == 'lo'
    ha = (l + fw) if hinge_lo else (r_ - fw); across = 1 if hinge_lo else -1
    ext_door = kind not in ('door',)
    nd = leaf('door_%s_f%d_%d' % (kind, f, len(DOORS)), o, c, plane, ha, across, w - 2 * fw - 0.01, z0 + 0.008, op['head'] - fw - 0.012, 0.05 if ext_door else 0.04,
              M['door'], (s_in, 90), {'use': 'door', 'opens': 'inward' if ext_door else 'into ' + into, 'mass_kg': 35 if ext_door else 18, 'rooms': op['rooms'], 'lock': ext_door},
              **({'panes': (1, 2), 'glass': True} if kind == 'balcony_door' else {}))
    DOORS.append(nd)
    if ARCH:   # two jambs + head, 20 mm proud of each room face (skirting is 15 mm); the open leaf stands inside the frame
      for sd_ in ((s_in,) if ext_door else (1, -1)):
        a_ = c + sd_ * t / 2; b_ = a_ + sd_ * 0.02; lo_, hi_ = min(a_, b_), max(a_, b_)
        # clamp to the room on this side: a door next to a cross wall would push its jamb into that wall
        rr_ = [ROOMS[q]['clear'] for q in op['rooms'] if q in ROOMS and ((ROOMS[q]['clear'][1] + ROOMS[q]['clear'][3]) / 2 - c if o == 'x' else (ROOMS[q]['clear'][0] + ROOMS[q]['clear'][2]) / 2 - c) * sd_ > 0]
        ul_, uh_ = ((rr_[0][0], rr_[0][2]) if o == 'x' else (rr_[0][1], rr_[0][3])) if rr_ else (l - ARW, r_ + ARW)
        for u0, u1, za_, zb_ in ((max(l - ARW, ul_), l, z0 + 0.004, z0 + op['head']), (r_, min(r_ + ARW, uh_), z0 + 0.004, z0 + op['head']), (max(l - ARW, ul_), min(r_ + ARW, uh_), z0 + op['head'], z0 + op['head'] + ARW)):
          if u1 - u0 < 0.02: continue
          if o == 'x': box('f%d_joinery' % f, u0, lo_, za_, u1, hi_, zb_, M['joinery'])
          else: box('f%d_joinery' % f, lo_, u0, za_, hi_, u1, zb_, M['joinery'])
    if E2F and ext_door and f == 0: E2_DOORS.append((op, -s_in))   # a worn threshold stone takes the step's place (built with the yard, after the roof)
    if ext_door and f == 0 and kind == 'front_door' and not E2F:   # door step
      so = -s_in
      if o == 'x': box('f0_joinery', l - 0.15, min(c + so * t / 2, c + so * (t / 2 + 0.35)), -0.2, r_ + 0.15, max(c + so * t / 2, c + so * (t / 2 + 0.35)), 0.0, M.get('plinth', M['ext']))
  else:
    s_in = ext_side(op, room); out = -s_in; zs, zh = z0 + op['sill'], z0 + op['head']
    rt_ = ROOMS[room]['type'] if room in ROOMS else ''
    if kind != 'shutter' and rt_ in PL.HABITABLE and sp.get('era') not in ('I', 'II') and os.environ.get('SOFT', '1') == '1': soft(op, f, o, c, t, l, r_, zs, zh, s_in, rt_, (room,))
    if K.get('skin') and f >= 1: continue   # curtain-wall skin: the outer skin carries the glazing, the wall only has the opening
    SILLS.append(('x' if o == 'x' else 'y', l + (OX if o == 'x' else OY), r_ + (OX if o == 'x' else OY), zs, c + out * TE / 2 + (OY if o == 'x' else OX)))
    WR.sill(*SILLS[-1])
    glass = K.get('glass', True); off = out * (t / 2 - 0.09) if kind != 'shutter' else 0.0
    xr_ = EXT and kind != 'shutter' and abs(t - TE) < 1e-6   # exterior pass: the frame stands back REV in a reveal
    if xr_: off = out * (t / 2 - REV - 0.05)
    if kind == 'shutter':   # unglazed opening, plank shutter inside, opens inward
      if E2F: frame_bars('f%d_joinery' % f, o, c, t, l, r_, zs, zh, 0.05, 0.14, s_in * (t / 2 - 0.07), M['joinery'])   # era II form: a frame at the room face, the wall's own reveal shows outside
      else: frame_bars('f%d_joinery' % f, o, c, t, l, r_, zs, zh, 0.05, t, 0.0, M['joinery'])
      plane = c + s_in * (t / 2 - 0.004)
      DOORS.append(None); leaf('shutter_f%d_%d' % (f, len(DOORS)), o, c, plane, l + 0.05, 1, w - 0.104, zs + 0.054, zh - zs - 0.108, 0.035, M['joinery'], (s_in, 100),
           {'use': 'open', 'what': 'window shutter', 'room': room}, knob=False)
      continue
    fw = 0.07 if kind != 'curtain' else 0.05
    frame_bars('f%d_windows' % f, o, c, t, l, r_, zs, zh, fw, 0.1, off, M['joinery'])
    # plastered reveal lining (15 Dec owner review: brick showed INSIDE the room round every window of the brick terrace):
    # the opening's side, head and bottom faces between the inner wall face and the frame get 12 mm of the inside finish
    if abs(t - TE) < 1e-6 and sp.get('era') not in ('I', 'II') and os.environ.get('REVEAL', '1') == '1':
      da_, db_ = c + s_in * t / 2, c + off + s_in * 0.05; lo_, hi_ = min(da_, db_), max(da_, db_); LT = 0.012
      if hi_ - lo_ > 0.01:
        for u0, u1, za_, zb_ in ((l, l + LT, zs, zh), (r_ - LT, r_, zs, zh), (l + LT, r_ - LT, zh - LT, zh), (l + LT, r_ - LT, zs, zs + LT)):
          if o == 'x': box('f%d_reveals' % f, u0, lo_, za_, u1, hi_, zb_, M['ext_in'])
          else: box('f%d_reveals' % f, lo_, u0, za_, hi_, u1, zb_, M['ext_in'])
    # sills: stone/timber outside, board inside
    if op['sill'] > 0.05 and xr_:   # exterior pass: the sill fills the reveal floor up to the frame and its nose sheds water clear of the wall
      np_, nh_, st_, ear_ = TRIM['sill']; face_ = c + out * t / 2; fr_ = c + out * (t / 2 - REV + 0.003)
      g_ = 'f%d_sills' % f
      if o == 'x': box(g_, l + 0.002, min(fr_, face_), zs, r_ - 0.002, max(fr_, face_), zs + st_, TRIM['m'])
      else: box(g_, min(fr_, face_), l + 0.002, zs, max(fr_, face_), r_ - 0.002, zs + st_, TRIM['m'])
      slope_ = min(0.012, st_ * 0.6)   # weathered top: falls outward
      along(g_, o, face_, out, l - ear_, r_ + ear_, [(0.0, zs + st_ - nh_), (np_, zs + st_ - nh_), (np_, zs + st_ - slope_), (0.0, zs + st_)], TRIM['m'])
      a_ = c + s_in * t / 2   # board inside as before
      if o == 'x': box('f%d_joinery' % f, l - 0.04, min(a_, a_ + s_in * 0.04), zs - 0.04, r_ + 0.04, max(a_, a_ + s_in * 0.04), zs, M['joinery'])
      else: box('f%d_joinery' % f, min(a_, a_ + s_in * 0.04), l - 0.04, zs - 0.04, max(a_, a_ + s_in * 0.04), r_ + 0.04, zs, M['joinery'])
    elif op['sill'] > 0.05:
      for side_, dep, mat_ in ((out, 0.07, M.get('plinth', M['joinery'])), (s_in, 0.04, M['joinery'])):
        a_ = c + side_ * t / 2
        if o == 'x': box('f%d_joinery' % f, l - 0.04, min(a_, a_ + side_ * dep), zs - 0.04, r_ + 0.04, max(a_, a_ + side_ * dep), zs, mat_)
        else: box('f%d_joinery' % f, min(a_, a_ + side_ * dep), l - 0.04, zs - 0.04, max(a_, a_ + side_ * dep), r_ + 0.04, zs, mat_)
    panes = K.get('panes', [1, 1]); ih, iw = zh - zs - 2 * fw, w - 2 * fw
    if kind in ('shop_window', 'curtain'):   # fixed glazing with mullions
      nm = max(1, int(round(iw / (1.5 if kind == 'shop_window' else 1.2))))
      for i in range(1, nm):
        x_ = l + fw + iw * i / nm
        if o == 'x': box('f%d_windows' % f, x_ - 0.03, c + off - 0.045, zs + fw, x_ + 0.03, c + off + 0.045, zh - fw, M['joinery'])   # between head and sill bars, a hair slimmer: no coincident faces
        else: box('f%d_windows' % f, c + off - 0.045, x_ - 0.03, zs + fw, c + off + 0.045, x_ + 0.03, zh - fw, M['joinery'])
      if o == 'x': box('f%d_glass' % f, l + fw, c + off - 0.005, zs + fw, r_ - fw, c + off + 0.005, zh - fw, M['glass'])
      else: box('f%d_glass' % f, c + off - 0.005, l + fw, zs + fw, c + off + 0.005, r_ - fw, zh - fw, M['glass'])
      continue
    if kind == 'sash':   # two sashes; the lower one slides up (tw slide)
      hh = ih / 2
      for k_, (zz, plane_off) in enumerate(((zs + fw, 0.025), (zs + fw + hh, -0.025))):
        p_ = c + off + out * plane_off
        nd = leaf('sash_f%d_%d_%d' % (f, len(DOORS), k_), o, c, p_, l + fw, 1, iw, zz + 0.003, hh - 0.006, 0.045, M['joinery'], (0, 0),
                  dict({'use': 'open' if k_ == 0 else 'fixed', 'what': 'sash window', 'room': room}, **({'slide_axis': [0, 0, 1], 'travel_m': round(hh * 0.9, 3)} if k_ == 0 else {})),  # only the lower sash slides
                 
                  panes=(panes[0], max(1, panes[1] // 2)), glass=True, knob=False)
      continue
    # casement: one leaf up to 1.0 m, else two meeting in the middle; open outward
    nleaf = 1 if iw <= 1.0 else 2; lw = iw / nleaf; plane = c + off + out * 0.05
    for k_ in range(nleaf):
      hinge_lo = k_ == 0; ha = (l + fw) if hinge_lo else (r_ - fw); across = 1 if hinge_lo else -1
      leaf('casement_f%d_%d_%d' % (f, len(DOORS), k_), o, c, plane, ha, across, lw - 0.004, zs + fw + 0.004, ih - 0.008, 0.05, M['joinery'], (out, 85),
           {'use': 'open', 'what': 'casement window', 'opens': 'outward', 'room': room}, panes=(max(1, panes[0] // nleaf), panes[1]), glass=glass, knob=True)
    DOORS.append(None)

# ---------------- curtain-wall skin (towers): unitised modules hung off the slab edges from floor 1 up
# vision glass in front of the ribbon openings, opaque back-painted spandrel glass over slab + sill zone, aluminium mullions/transoms
if K.get('skin') == 'curtain' and N > 1:
  MOD = K.get('skin_module', 1.5); SO = 0.12; MD = 0.16; mw = 0.06
  M['vision'] = flat('window_glass_vision', tuple(K.get('vision_rgb', (0.55, 0.62, 0.64))), rough=0.02, transmission=1.0, spec=0.6)
  M['spandrel'] = flat('spandrel_glass_backpainted', tuple(K.get('spandrel_rgb', (0.16, 0.19, 0.21))), rough=0.06, spec=0.6)
  M['mullion'] = flat('mullion_aluminium_steel', tuple(K.get('mullion_rgb', (0.33, 0.34, 0.35))), rough=0.35, metal=1.0)
  ws_, wh_, sl_ = sp.get('window', [1.0, 1.3, 0.9])
  ztop = N * H + K.get('parapet', 1.0)
  for o, line, L, s_ in (('x', -SO, W, -1), ('x', D + SO, W, 1), ('y', -SO, D, -1), ('y', W + SO, D, 1)):
    n = max(1, int(round((L + 2 * SO) / MOD))); a0 = -SO; step = (L + 2 * SO) / n
    ey = 0.003 if o == 'y' else 0.0   # side faces' members a few mm slimmer: where they meet the front's at a corner no faces coincide
    def B(grp, p0, p1, z0_, z1_, d0, d1, mat):
      q0, q1 = sorted((line + s_ * d0, line + s_ * d1))
      if o == 'x': box(grp, p0, q0, z0_, p1, q1, z1_, mat)
      else: box(grp, q0, p0, z0_, q1, p1, z1_, mat)
    # zone edges: vision = sill..head of each floor, spandrel = the rest, up to the parapet top
    bands = []; z = H
    for f in range(1, N):
      zs_, zh_ = f * H + sl_, f * H + min(sl_ + wh_, H - SL - 0.05)
      bands += [(z, zs_, 'spandrel'), (zs_, zh_, 'vision')]; z = zh_
    bands.append((z, ztop - 0.012, 'spandrel'))   # top panel ends under the coping
    for z0_, z1_, kind_ in bands:
      for k in range(n):
        p0, p1 = a0 + k * step + mw / 2 + 0.003, a0 + (k + 1) * step - mw / 2 - 0.003
        B('skin_%s' % kind_, p0, p1, z0_ + 0.015, z1_ - 0.015, -0.004, 0.004, M[kind_])
      B('skin_frame', a0, a0 + L + 2 * SO, z0_ - 0.012 + ey, z0_ + 0.012 - ey, -0.01, 0.07, M['mullion'])   # transom
    B('skin_frame', a0, a0 + L + 2 * SO, ztop - 0.02 + ey, ztop + 0.04 - ey, -0.03 - ey, 0.1, M['mullion'])      # coping
    for k in range(n + 1):
      p = a0 + k * step; B('skin_frame', p - mw / 2 + ey, p + mw / 2 - ey, H - 0.02 + ey, ztop - ey, -SO + 0.02, MD, M['mullion'])
  # slab-edge closers behind the skin (no see-through gap at each floor) + roof deck over the gap
  for f in range(1, N + 1):
    z = f * H
    for x0_, y0_, x1_, y1_ in ((-SO + 0.01, -SO + 0.01, W + SO - 0.01, 0), (-SO + 0.01, D, W + SO - 0.01, D + SO - 0.01), (-SO + 0.01, 0, 0, D), (W, 0, W + SO - 0.01, D)):   # closers stop short of the glass plane
      box('skin_frame', x0_, y0_, z - SL + 0.007, x1_, y1_, z - 0.007, M['spandrel'])   # off the floor planes: rays from treads/floors at exactly z graze coplanar faces and read as 'inside'
  # entrance: storey 0 stays a recessed stone base; canopy over the front door
  dr = next((op for op in P['opens'] if op['kind'] == 'front_door'), None)
  if dr and dr['orient'] == 'x':
    cw = dr['w'] + 3.0; zc = min(H - 0.3, dr['head'] + 0.9)
    box('f0_canopy', dr['at'] - cw / 2, -2.4, zc, dr['at'] + cw / 2, 0.0, zc + 0.22, M['mullion'])

# ---------------- entrance canopy (modern kits): flat slab on the facade over the front door
if K.get('canopy') and not K.get('skin'):
  dr = next((op for op in P['opens'] if op['kind'] == 'front_door'), None)
  if dr and dr['orient'] == 'x':
    cw = dr['w'] + 1.6; zc = dr['head'] + 0.35
    box('f0_canopy', dr['at'] - cw / 2, -1.3, zc, dr['at'] + cw / 2, 0.0, zc + 0.16, M.get('canopy_m') or M['metal'])
# ---------------- site: a worn path from the street to the front door (bld3 field shots: every building stood on bare
# ground, real photos always show how people reach the door), material by era unless the kit names one
PATHS = {'II': 'stony_dirt_path', 'III': 'cobblestone_floor_01', 'IV': 'grey_stone_path', 'V': 'patterned_paving', 'VI': 'concrete_pavement', 'VII': 'precast_stone_paving'}
pm_ = K.get('path', PATHS.get(sp.get('era')))
if pm_ and os.environ.get('SITE', '1') == '1':
  dr = next((op for op in P['opens'] if op['kind'] == 'front_door'), None)
  if dr and dr['orient'] == 'x':
    M['path'] = scan(pm_, name='site_path_' + pm_); pw = max(1.2, dr['w'] + 0.6) if N < 3 else max(2.6, dr['w'] + 1.6); pl = K.get('path_len', 4.0)
    box('site_path', dr['at'] - pw / 2, -pl, -0.02, dr['at'] + pw / 2, -0.01 if not E2F else -0.78, 0.025, M['path'])   # era II: the path stops at the worn step stone
    PATH_X = (dr['at'] - pw / 2, dr['at'] + pw / 2)
    if sp.get('era') in ('V', 'VI', 'VII'):   # kerb edging
      for x_ in (dr['at'] - pw / 2 - 0.06, dr['at'] + pw / 2):
        box('site_path', x_, -pl, -0.05, x_ + 0.06, -0.01, 0.06, M.get('plinth', M['slab_edge']))
    # front garden (owner gap sheet 12 Dec: 'a clean white box ... no garden'): every real photo of a family house shows
    # its plot - a low boundary wall on the street line with a gap where the path comes through, and side walls back to
    # the house. Kits opt in with "garden" (eras IV-VI houses); lawn and planting come from the field shot's ground.
    if K.get('garden') and os.environ.get('GARDEN', '1') == '1':
      gm_ = M.get('plinth') or M['ext']; cm_ = M.get('slab_edge') or gm_; GX = K.get('garden_side', 1.4); GT = 0.23
      gh = K.get('garden_wall_h', 0.62); yf = -pl - 0.02; gap0, gap1 = dr['at'] - pw / 2 - 0.15, dr['at'] + pw / 2 + 0.15
      for x0_, x1_ in ((-GX - GT, gap0), (gap1, W + GX + GT)):
        box('site_wall', x0_, yf - GT, 0.0, x1_, yf, gh, gm_); box('site_wall', x0_ - 0.03, yf - GT - 0.03, gh, x1_ + 0.03, yf + 0.03, gh + 0.06, cm_)
      for xs_ in (-GX - GT, W + GX):   # side walls from the street line back to the front corners of the house
        box('site_wall', xs_, yf, 0.0, xs_ + GT, min(1.2, D * 0.3), gh, gm_); box('site_wall', xs_ - 0.03, yf + 0.03, gh, xs_ + GT + 0.03, min(1.2, D * 0.3) + 0.03, gh + 0.06, cm_)
# ---------------- balconies: cantilevered slab outside each balcony door, steel railing with glass infill, drip edge
for op in P['opens']:
  if op['kind'] != 'balcony_door': continue
  f = op['floor']; z = f * H; o, c = op['orient'], op['c']; out_ = -1 if c < (D / 2 if o == 'x' else W / 2) else 1
  face = c + out_ * TE / 2; dep = K.get('balcony_depth', 1.4); bw = K.get('balcony_w', 2.6)
  a0, a1 = max(0.2, op['at'] - bw / 2), min((W if o == 'x' else D) - 0.2, op['at'] + bw / 2)
  M.setdefault('rglz', flat('balcony_glazing', (0.88, 0.92, 0.91), rough=0.03, transmission=1.0, spec=0.5))   # not 'glass': it lights no room
  M.setdefault('rail', flat('railing_steel_painted', tuple(K.get('rail_rgb', (0.16, 0.17, 0.18))), rough=0.45, metal=0.8))
  def BB(grp, p0, p1, z0_, z1_, d0, d1, mat):
    q0, q1 = sorted((face + out_ * d0, face + out_ * d1))
    if o == 'x': box(grp, p0, q0, z0_, p1, q1, z1_, mat)
    else: box(grp, q0, p0, z0_, q1, p1, z1_, mat)
  g = 'f%d_balcony' % f
  WR.balcony('x' if o == 'x' else 'y', a0 + (OX if o == 'x' else OY), a1 + (OX if o == 'x' else OY), face + (OY if o == 'x' else OX), z - 0.2)
  BB(g, a0, a1, z - 0.2, z - 0.03, 0.0, dep, M['slab_edge'])            # slab, top just under the room floor (step down)
  BB(g, a0, a1, z - 0.03, z - 0.02, 0.0, dep - 0.02, M.get('floor_ext', M['floor_core']))
  # railing: top rail, bottom rail, posts every ~1.2 m, glass infill (front + returns)
  for p0, p1, d0, d1 in ((a0, a1, dep - 0.05, dep), (a0, a0 + 0.05, 0.02, dep - 0.05), (a1 - 0.05, a1, 0.02, dep - 0.05)):   # returns butt the front rail (no coincident faces)
    BB(g, p0, p1, z + 1.04, z + 1.1, d0, d1, M['rail']); BB(g, p0, p1, z + 0.08, z + 0.12, d0, d1, M['rail'])
  npst = max(2, int((a1 - a0) / 1.2) + 1)
  for k in range(npst):
    p = a0 + (a1 - a0) * k / (npst - 1); p = min(max(p, a0 + 0.025), a1 - 0.025)
    BB(g, p - 0.02, p + 0.02, z - 0.03, z + 1.04, dep - 0.045, dep - 0.005, M['rail'])   # posts a hair inside the rails' faces
  for dd in (dep - 0.025,): BB(g, a0 + 0.03, a1 - 0.03, z + 0.12, z + 1.04, dd - 0.006, dd + 0.006, M['rglz'])
  for p0, p1 in ((a0, a0 + 0.012), (a1 - 0.012, a1)): BB(g, p0, p1, z + 0.12, z + 1.04, 0.04, dep - 0.05, M['rglz'])

# ---------------- floors, ceilings, slabs, plinth
for f in range(N + 1):
  z = f * H; holes = HOLES.get(f, [])
  if f == 0: box('f0_slab', TE / 2, TE / 2, -0.25, W - TE / 2, D - TE / 2, -0.005, M['slab_edge'])
  elif f < N or K.get('roof_kind') != 'none':
    for rr in rect_minus((TE, TE, W - TE, D - TE), holes): box('f%d_slab' % f, rr[0], rr[1], z - SL + 0.01, rr[2], rr[3], z - 0.005, M['ceiling'])
for r in P['rooms']:
  f = r['floor']; z = f * H; cx0, cy0, cx1, cy1 = r['clear']; mat = M[FLOOR_OF.get(r['type'], 'floor')]
  for rr in rect_minus((cx0, cy0, cx1, cy1), HOLES.get(f, [])): box('f%d_floor' % f, rr[0], rr[1], z - 0.005, rr[2], rr[3], z + 0.004, mat)
  zc = (f + 1) * H - SL
  for rr in rect_minus((cx0, cy0, cx1, cy1), HOLES.get(f + 1, []) if f + 1 < N or True else []): box('f%d_ceiling' % f, rr[0], rr[1], zc, rr[2], rr[3], zc + 0.004, M['ceiling'])
  # skirting boards along the room's walls (gaps at doors)
  if sp.get('era') not in ('I', 'II'):
    gaps = [(op['orient'], op['c'], op['at'] - op['w'] / 2 - ARW, op['at'] + op['w'] / 2 + ARW) for op in P['opens'] if op['floor'] == f and r['id'] in op['rooms'] and op['sill'] == 0]
    for o_, c_, a0, a1, fixed in (('x', r['cell'][1], cx0, cx1, cy0), ('x', r['cell'][3], cx0, cx1, cy1 - 0.015), ('y', r['cell'][0], cy0 + 0.015, cy1 - 0.015, cx0), ('y', r['cell'][2], cy0 + 0.015, cy1 - 0.015, cx1 - 0.015)):
      segs = [(a0, a1)]
      for g_ in gaps:
        if g_[0] == o_ and abs(g_[1] - c_) < 1e-6: segs = [s2 for s_ in segs for s2 in ((s_[0], min(s_[1], g_[2])), (max(s_[0], g_[3]), s_[1])) if s2[1] - s2[0] > 0.05]
      for s0, s1 in segs:
        if o_ == 'x': box('f%d_joinery' % f, s0, fixed, z + 0.004, s1, fixed + 0.015, z + 0.1, M['joinery'])   # on the floor finish (its top is z + 4 mm)
        else: box('f%d_joinery' % f, fixed, s0, z + 0.004, fixed + 0.015, s1, z + 0.1, M['joinery'])
# hot-water radiators under windows (plan fixtures, era V-VII): twin panel on wall brackets, pressed vertical channels,
# flow/return pipes from the floor with valves. Plan keeps a 0.25 m zone in front clear of furniture.
if P.get('fixtures'):
  M['radiator'] = flat('radiator_enamel', (0.82, 0.82, 0.8), rough=0.3, spec=0.5)
  for fx in P['fixtures']:
    if fx['kind'] != 'radiator': continue
    r = next(q for q in P['rooms'] if q['id'] == fx['room']); cx0, cy0, cx1, cy1 = r['clear']; z = fx['floor'] * H; g_ = 'f%d_radiators' % fx['floor']
    a0, a1, za, zb = fx['at'] - fx['w'] / 2, fx['at'] + fx['w'] / 2, z + fx['z0'], z + fx['z1']
    if fx['orient'] == 'x':
      wf, sg = (cy0, 1) if fx['face_lo'] else (cy1, -1)
      def bx(u0, u1, d0, d1, z0_, z1_): box(g_, u0, min(wf + sg * d0, wf + sg * d1), z0_, u1, max(wf + sg * d0, wf + sg * d1), z1_, M['radiator'])
    else:
      wf, sg = (cx0, 1) if fx['face_lo'] else (cx1, -1)
      def bx(u0, u1, d0, d1, z0_, z1_): box(g_, min(wf + sg * d0, wf + sg * d1), u0, z0_, max(wf + sg * d0, wf + sg * d1), u1, z1_, M['radiator'])
    bx(a0, a1, 0.035, 0.05, za, zb)            # back panel
    bx(a0, a1, 0.062, 0.077, za, zb)           # front panel
    bx(a0 + 0.02, a1 - 0.02, 0.05, 0.062, zb - 0.012, zb - 0.004)   # top grille rail between the panels
    nrib = int((a1 - a0 - 0.06) / 0.055)
    for k in range(nrib + 1):                  # pressed channels on the front face
      u = a0 + 0.03 + k * (a1 - a0 - 0.06) / max(nrib, 1); bx(u - 0.009, u + 0.009, 0.077, 0.081, za + 0.035, zb - 0.035)
    for u in (a0 + 0.12, a1 - 0.12):           # wall brackets
      bx(u - 0.02, u + 0.02, 0.006, 0.035, za + 0.25 * (zb - za), za + 0.25 * (zb - za) + 0.05)
    for u, vh in ((a0 - 0.045, 0.06), (a1 + 0.045, 0.05)):   # flow/return pipe up from the floor, valve body, elbow into the panel end
      bx(u - 0.011, u + 0.011, 0.045, 0.067, z + 0.004, za + 0.03)
      bx(u - 0.02, u + 0.02, 0.04, 0.072, za - 0.02 - vh, za - 0.02)
      bx(u + 0.011, a0, 0.048, 0.064, za + 0.012, za + 0.03) if u < a0 else bx(a1, u - 0.011, 0.048, 0.064, za + 0.012, za + 0.03)
# cornice / coving where wall meets ceiling (era III-VI rooms): a stepped profile, two boxes per wall. Real rooms all
# have this line; ours were a bare white box (detail z -1.5..-3.4 on every interior, worst in the top quarter of the
# frame). x-wall runs butt the y-wall runs (overlapping corner tops would be coplanar same-facing = black).
if sp.get('era') in ('III', 'IV', 'V', 'VI') and os.environ.get('CORNICE', '1') == '1':
  for r in P['rooms']:
    if r['type'] in ('hall', 'landing', 'core', 'store', 'byre', 'warehouse', 'stall_byre') or not r.get('habitable', r['type'] in PL.HABITABLE): continue
    f = r['floor']; zc = (f + 1) * H - SL; cx0, cy0, cx1, cy1 = r['clear']
    if cx1 - cx0 < 1.2 or cy1 - cy0 < 1.2: continue
    big = sp.get('era') in ('III', 'IV')
    prof = ((0.03, 0.06), (0.06, 0.035)) if not big else ((0.045, 0.1), (0.09, 0.05), (0.12, 0.022))   # (depth from wall, drop below ceiling), outermost last
    # stay above the curtain rails/blinds of tall windows (townhouse sashes: rail at head + 0.125 touched the cornice)
    heads_ = [op['head'] for op in P['opens'] if op['floor'] == f and r['id'] in op['rooms']]
    room_ = zc - (f * H + max(heads_ + [0.0]) + 0.15)
    if room_ < 0.025: continue
    sc_ = min(1.0, room_ / prof[0][1]); prof = tuple((d_, dr_ * sc_) for d_, dr_ in prof)
    D_ = prof[-1][0]; d0 = 0.0
    for dep, drop in prof:   # side-by-side strips (never overlapping: stacked boxes would share their top plane)
      box('f%d_cornice' % f, cx0, cy0 + d0, zc - drop, cx1, cy0 + dep, zc, M['ceiling'])
      box('f%d_cornice' % f, cx0, cy1 - dep, zc - drop, cx1, cy1 - d0, zc, M['ceiling'])
      box('f%d_cornice' % f, cx0 + d0, cy0 + D_, zc - drop, cx0 + dep, cy1 - D_, zc, M['ceiling'])
      box('f%d_cornice' % f, cx1 - dep, cy0 + D_, zc - drop, cx1 - d0, cy1 - D_, zc, M['ceiling'])
      d0 = dep
# dado (era IV-V habitable rooms, DADO=1 opt-in: CPU precheck A/B 13 Dec scored it WORSE, living -3.17 -> -3.53, detail unchanged): lower wall in a darker paint 3 mm proud from skirting top to
# 0.9 m, capped by a 5 mm rail. Kept under 6 mm so wall-backed furniture (furnish sets it 6 mm off the wall) never meets it.
if sp.get('era') in ('IV', 'V') and os.environ.get('DADO', '0') == '1':
  M['dado'] = flat('wall_paint_dado', tuple(K.get('dado_paint', (0.33, 0.36, 0.30))), rough=0.85, spec=0.3)
  for r in P['rooms']:
    if r['type'] in ('hall', 'landing', 'core', 'store', 'byre', 'warehouse', 'stall_byre') or not r.get('habitable', r['type'] in PL.HABITABLE): continue
    f = r['floor']; z = f * H; cx0, cy0, cx1, cy1 = r['clear']; zt = z + 0.9
    gaps = [(op['orient'], op['c'], op['at'] - op['w'] / 2 - 0.03, op['at'] + op['w'] / 2 + 0.03) for op in P['opens'] if op['floor'] == f and r['id'] in op['rooms'] and op['sill'] < 0.93]
    for o_, c_, a0, a1, fixed, sg in (('x', r['cell'][1], cx0 + 0.005, cx1 - 0.005, cy0, 1), ('x', r['cell'][3], cx0 + 0.005, cx1 - 0.005, cy1, -1), ('y', r['cell'][0], cy0, cy1, cx0, 1), ('y', r['cell'][2], cy0, cy1, cx1, -1)):
      segs = [(a0, a1)]
      for g_ in gaps:
        if g_[0] == o_ and abs(g_[1] - c_) < 1e-6: segs = [s2 for s_ in segs for s2 in ((s_[0], min(s_[1], g_[2])), (max(s_[0], g_[3]), s_[1])) if s2[1] - s2[0] > 0.05]
      for s0, s1 in segs:
        for d0_, d1_, za_, zb_, m_ in ((0.0, 0.003, z + 0.1, zt - 0.03, M['dado']), (0.0, 0.005, zt - 0.03, zt, M['joinery'])):
          lo_, hi_ = sorted((fixed + sg * d0_, fixed + sg * d1_))
          if o_ == 'x': box('f%d_dado' % f, s0, lo_, za_, s1, hi_, zb_, m_)
          else: box('f%d_dado' % f, lo_, s0, za_, hi_, s1, zb_, m_)
if M.get('plinth'):   # plinth skin on the outside face of the ground-floor walls, broken at door openings
  ph = 0.45; d_ = 0.03
  if EXT: ph, d_ = {'IV': (0.5, 0.04), 'V': (0.45, 0.03), 'VI': (0.6, 0.03), 'VII': (0.3, 0.015), 'VIII': (0.2, 0.018)}[ERA]
  PLINTH = (ph, d_)
  for wl in P['walls']:
    if wl['floor'] != 0 or not wl['ext']: continue
    o, c = wl['orient'], wl['c']; face = c - TE / 2 if (c < (D if o == 'x' else W) / 2) else c + TE / 2
    a0, a1 = (-d_, W + d_) if o == 'x' else (0.0, D)   # side skins butt the front/back skins (overlapping corners render black)
    segs = [(a0, a1)]
    for op in P['opens']:
      if op['floor'] == 0 and op['orient'] == o and abs(op['c'] - c) < 1e-6 and op['sill'] == 0 and not (EXT and op['kind'] == 'balcony_door'):
        st_ = 0.15 if op['kind'] == 'front_door' and not E2F else 0.0   # the door step takes the plinth's place there (no overlapping skins); era II form: the threshold stone sits in the opening
        l_, r2 = op['at'] - op['w'] / 2 - st_, op['at'] + op['w'] / 2 + st_
        if EXT and op['kind'] == 'front_door' and PATH_X and o == 'x' and c < D / 2: l_, r2 = min(l_, PATH_X[0] - 0.02), max(r2, PATH_X[1] + 0.02)   # the path runs up to the step: no plinth under it
        segs = [s2 for s_ in segs for s2 in ((s_[0], min(s_[1], l_)), (max(s_[0], r2), s_[1])) if s2[1] - s2[0] > 0.02]
      elif EXT and op['kind'] == 'balcony_door' and op['floor'] == 0 and op['orient'] == o and abs(op['c'] - c) < 1e-6:   # ground-floor balcony: its slab meets the wall there, the plinth stops at it (no overlapping skins)
        bw_ = K.get('balcony_w', 2.6); l_, r2 = max(0.2, op['at'] - bw_ / 2) - 0.01, min((W if o == 'x' else D) - 0.2, op['at'] + bw_ / 2) + 0.01
        segs = [s2 for s_ in segs for s2 in ((s_[0], min(s_[1], l_)), (max(s_[0], r2), s_[1])) if s2[1] - s2[0] > 0.02]
      elif EXT and op['floor'] == 0 and op['orient'] == o and abs(op['c'] - c) < 1e-6 and op['sill'] + TRIM['sill'][2] - TRIM['sill'][1] < ph + 0.01:   # low window: its sill would sit on the plinth
        l_, r2 = op['at'] - op['w'] / 2 - TRIM['sill'][3] - 0.01, op['at'] + op['w'] / 2 + TRIM['sill'][3] + 0.01
        segs = [s2 for s_ in segs for s2 in ((s_[0], min(s_[1], l_)), (max(s_[0], r2), s_[1])) if s2[1] - s2[0] > 0.02]
    for p0, p1 in segs:
      sg = -1 if face < (D if o == 'x' else W) / 2 else 1   # skin sits on the outer face, not inside the wall
      if EXT:   # plinth course with a weathered (sloped) top: water runs off it, the shadow line reads like real coursing
        ch_ = min(0.04, d_ * 1.2); along('f0_plinth', o, face, sg, p0, p1, [(0.0, -0.25), (d_, -0.25), (d_, ph - ch_), (0.004, ph), (0.0, ph)], M['plinth']); continue
      if o == 'x': box('f0_plinth', p0, min(face, face + sg * d_), -0.25, p1, max(face, face + sg * d_), ph, M['plinth'])
      else: box('f0_plinth', min(face, face + sg * d_), p0, -0.25, max(face, face + sg * d_), p1, ph, M['plinth'])

# ---------------- stairs, balustrades, handrails
# ---------------- daub walls (b3 job 9): oak sill beam on the plinth, then the coat with its cracks, fallen patches and wattle
if DAUB:
  SB = M.get('beam', M['joinery']); SBP = 0.05   # sill beam: proud of the wall face, weathered (chamfered) top
  if M.get('plinth'):
    for wl in P['walls']:
      if wl['floor'] != 0 or not wl['ext']: continue
      o, c = wl['orient'], wl['c']; Lw_ = W if o == 'x' else D; sg = -1 if c < (D if o == 'x' else W) / 2 else 1; face = c + sg * TE / 2
      a0, a1 = (-SBP, W + SBP) if o == 'x' else (DC + 0.003, D - DC - 0.003)   # x sills run over the corners, y sills butt them
      segs = [(a0, a1)]
      for op in P['opens']:
        if op['floor'] == 0 and op['orient'] == o and abs(op['c'] - c) < 1e-6 and op['sill'] < SILL_TOP + 0.05:
          st_ = 0.15 if op['kind'] == 'front_door' else 0.0
          l_, r2 = op['at'] - op['w'] / 2 - st_, op['at'] + op['w'] / 2 + st_
          segs = [s2 for s_ in segs for s2 in ((s_[0], min(s_[1], l_)), (max(s_[0], r2), s_[1])) if s2[1] - s2[0] > 0.05]
      for p0, p1 in segs:
        along('f0_sills_beam', o, face, sg, p0, p1, [(-DC + 0.002, PH_D + 0.001), (SBP, PH_D + 0.001), (SBP, SILL_TOP - 0.03), (SBP - 0.03, SILL_TOP), (-DC + 0.002, SILL_TOP)], SB)

def spindles(group, pts, z0, height, step=0.12, mat=None):
  mat = mat or M['joinery']
  for k_, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
    L = math.hypot(bx - ax, by - ay); n = max(1, int(L / step))
    for i in range(0 if k_ == 0 else 1, n + 1):   # the corner spindle once (a twin at the same spot renders black)
      x_, y_ = ax + (bx - ax) * i / n, ay + (by - ay) * i / n; box(group, x_ - 0.02, y_ - 0.02, z0 - 0.012, x_ + 0.02, y_ + 0.02, z0 + height, mat)   # foot set into the floor edge: no bottom face in a tread's or skirting's plane
    e_ = 0.003 * k_   # each run's rail a few mm lower/narrower: no shared faces where runs meet at a corner
    box(group, min(ax, bx) - 0.035 + e_, min(ay, by) - 0.035 + e_, z0 + height, max(ax, bx) + 0.035 - e_, max(ay, by) + 0.035 - e_, z0 + height + 0.05 - e_, mat)
STAIRS = []
for k, st in enumerate(P['stairs']):
  g = 'f%d_stairs' % st['floor']; z0 = st['z0']; rise, going = st['rise'], st['going']; R_ = st['risers']; mt = M['joinery'] if sp.get('era') in ('II', 'III', 'IV', 'V') else M['floor_core']
  if st.get('kind') == 'dogleg':
    half = R_ // 2; x0, x1, mid, y0, y1, land = st['x0'], st['x1'], st['mid'], st['y0'], st['y1'], st['land']
    for i in range(half):   # flight 1 up +y on the east half
      e_ = 0.0015 * (i % 2); box(g, mid + 0.05 + e_, y0 + i * going, z0 + i * rise - 0.18 if i else z0, x1 - e_, y0 + (i + 1) * going, z0 + (i + 1) * rise, mt)
    zl = z0 + half * rise; box(g, x0, y1, zl - 0.2, x1, y1 + land, zl, mt)
    for i in range(R_ - half):   # flight 2 up -y on the west half
      e_ = 0.0015 * (1 + i % 2); box(g, x0 + e_, y1 - (i + 1) * going, zl + i * rise - 0.18, mid - 0.05 - e_, y1 - i * going, zl + (i + 1) * rise, mt)
    box(g, mid - 0.05, y0, z0, mid + 0.05, y1, zl + 1.0, M['int'])   # spine wall between flights
    # upper landing guard: east half of the hole's near edge (above flight 1 foot)
    spindles('f%d_stairs' % (st['floor'] + 1), [(mid, y0), (x1 - 0.04, y0)], st['z1'], 1.0)
    st['flights'] = [dict(x0=mid, x1=x1, y0=y0, y1=y1, dir='+y', z0=z0, z1=zl, n=half), dict(x0=x0, x1=mid, y0=y0, y1=y1, dir='-y', z0=zl, z1=st['z1'], n=R_ - half)]
  else:
    x0, x1, y0, y1 = st['x0'], st['x1'], st['y0'], st['y1']
    for i in range(R_):
      e_ = 0.0015 * (i % 2); box(g, x0 + e_, y0 + i * going - 0.03, max(z0, z0 + i * rise - 0.2), x1 - e_, y0 + (i + 1) * going, z0 + (i + 1) * rise, mt)   # alternate treads 1.5 mm in: nosing overlaps share no side plane
    stacked_below = any(o_['floor'] == st['floor'] - 1 and abs(o_['x0'] - x0) < 1e-6 and abs(o_['y0'] - y0) < 1e-6 for o_ in P['stairs'])   # 3+ storeys: flights stacked in one stairwell
    stacked_above = any(o_['floor'] == st['floor'] + 1 and abs(o_['x0'] - x0) < 1e-6 and abs(o_['y0'] - y0) < 1e-6 for o_ in P['stairs'])
    # closed string / spandrel panel on the open (x0) side, with a cupboard opening under the top steps (ground flight only:
    # under an upper flight is the stairwell)
    for i in range(R_ - 7 if not stacked_below else 0):
      box(g, x0 - 0.03, y0 + i * going, z0, x0, y0 + (i + 1) * going, z0 + (i + 1) * rise - 0.15, M['int'])
    # handrail on the open side, newel posts at foot and head
    sh_ = 0.004 * (st['floor'] % 2)   # stacked flights (3+ storeys): rail/balusters of alternate floors 4 mm apart, no shared face planes (castle keep 12 Dec)
    ya, yb, za, zb = y0 + sh_, y1 + sh_, z0 + rise + 0.9, st['z1'] + 0.9
    n_ = 24
    for i in range(n_):
      t0, t1 = i / n_, (i + 1) / n_
      box(g, x0 - 0.06, ya + (yb - ya) * t0, za + (zb - za) * t0 - 0.03, x0 - 0.01, ya + (yb - ya) * t1, za + (zb - za) * t1 + 0.02, M['joinery'])
    for i in range(0, R_, 1):
      yy = y0 + sh_ + (i + 0.5) * going; box(g, x0 - 0.05, yy - 0.015, z0 + (i + 1) * rise, x0 - 0.02, yy + 0.015, za + (zb - za) * ((i + 0.5) / R_), M['joinery'])
    box(g, x0 - 0.1, y0 - 0.05, z0, x0, y0 + 0.05, za + 0.15, M['joinery'])
    # cupboard door under the head of the flight (hinged node)
    cy0 = y0 + (R_ - 7) * going
    if not stacked_below: leaf('door_understair_f%d' % st['floor'], 'y', x0, x0 - 0.03, cy0 + 0.05, 1, min(0.7, y1 - cy0 - 0.25), z0 + 0.01, min(1.75, z0 + (R_ - 7) * rise - 0.2 - z0), 0.025,
         M['joinery'], (-1, 95), {'use': 'door', 'what': 'under-stair cupboard', 'opens': 'into hall', 'mass_kg': 6})
    # landing balustrade on the upper floor around the stairwell (passage side + foot end)
    hy0 = y0 + 0.8; zu = st['z1']
    if stacked_above: spindles('f%d_stairs' % (st['floor'] + 1), [(x0 - 0.08, y1), (x0 - 0.08, y0 + (R_ - 1) * going * 0.55)], zu, 0.95)   # beside the flight's balusters (x0-0.05..-0.02), never in their line: in line they crossed them and shared faces at any spacing (towers 12 Dec)   # the next flight rises out of this stairwell: guard only where the drop is
    else: spindles('f%d_stairs' % (st['floor'] + 1), [(x0 - 0.025, y1 - 0.04), (x0 - 0.025, hy0), (x1 - 0.04, hy0)], zu, 0.95)   # rail ends clear of the walls
    st['flights'] = [dict(x0=x0, x1=x1, y0=y0, y1=y1, dir='+y', z0=z0, z1=st['z1'], n=R_)]
  STAIRS.append(node('stair_%d' % k, (OX, OY, 0), tw={'use': 'climb', 'bottom': [st['bottom'][0] + OX, st['bottom'][1] + OY, st['bottom'][2]],
                                                    'top': [st['top'][0] + OX, st['top'][1] + OY, st['top'][2]], 'rise': rise, 'going': going, 'risers': R_,
                                                    'flights': [{k2: (v + (OX if k2 in ('x0', 'x1') else OY if k2 in ('y0', 'y1') else 0)) if isinstance(v, float) and k2[0] in 'xy' else v for k2, v in fl.items()} for fl in st['flights']],
                                                    'floors': [st['floor'], st['floor'] + 1]}))

# ---------------- roof
ZT = N * H
if K.get('roof_kind') == 'flat':
  pa = K.get('parapet', 1.0)
  core0_ = P['stairs'][0] if P['stairs'] and P['stairs'][0].get('kind') == 'dogleg' else None
  box('roof', (core0_['x1'] + TI / 2) if core0_ else TE, TE, ZT - SL + 0.004, W - TE, D - TE, ZT + 0.05, M['roof'])   # bottom on the ceiling plaster, not in its plane   # the roof-access core stands on the walls/slab there, not in the roof deck
  core_ = P['stairs'][0] if P['stairs'] and P['stairs'][0].get('kind') == 'dogleg' else None
  cx = core_['x1'] + TI / 2 if core_ else 0.0   # the roof-access core rises from the facade line there: no parapet inside it
  for x0_, y0_, x1_, y1_ in ((cx, 0, W, TE), (cx, D - TE, W, D), (0, TE, TE, D - TE), (W - TE, TE, W, D - TE)):
    if core_ and x1_ <= TE + 1e-6: continue
    box('roof_parapet', x0_, y0_, ZT, x1_, y1_, ZT + pa, M['ext'])
  box('roof_parapet', cx if cx else -0.03, -0.03, ZT + pa, W + 0.03, TE + 0.03, ZT + pa + 0.06, M['metal']); box('roof_parapet', cx if cx else -0.03, D - TE - 0.03, ZT + pa, W + 0.03, D + 0.03, ZT + pa + 0.06, M['metal'])
  if E8:   # b3 building-form: the coping runs round the side parapets too (it stopped at the corners and read as two caps)
    for x0_, x1_ in ((-0.03, TE + 0.03), (W - TE - 0.03, W + 0.03)):
      if core_ and x1_ <= TE + 0.03 + 1e-6: continue
      box('roof_parapet', x0_, TE + 0.033, ZT + pa, x1_, D - TE - 0.033, ZT + pa + 0.057, M['metal'])
  # stair core rises above the roof as a small house with its own roof (roof access)
  if P['stairs'] and P['stairs'][0].get('kind') == 'dogleg':
    st = P['stairs'][0]; box('roof_core', 0, 0, ZT, st['x1'] + TI / 2, D, ZT + 2.8, M['ext']); box('roof_core', -0.05, -0.05, ZT + 2.8, st['x1'] + TI / 2 + 0.05, D + 0.05, ZT + 3.0, M['metal'])
else:
  pitch = math.radians(K.get('pitch', 40)); ev = K.get('eave', 0.4); rt = K.get('roof_t', 0.22); along_x = {'x': True, 'y': False}.get(sp.get('ridge'), W >= D * 0.9)   # terraces: ridge parallel to the street
  span = D if along_x else W; L_ = W if along_x else D; rise_ = span / 2 * math.tan(pitch); zr = ZT + rise_
  ov = ev; dz = ov * math.tan(pitch)
  def RP(u, v, z):   # u along ridge, v across (0..span)
    return (u, v, z) if along_x else (v, u, z)
  BODY = None
  if THATCH:   # one thick thatch mass over both slopes (thatch.py), underside on the old deck's underside
    nz = rt / math.cos(pitch); ze = ZT - dz
    chq = []; CH_U = None
    if K.get('chimney'):
      cw_ = 0.55 if sp.get('era') != 'II' else 0.8; CH_U = (L_ * 0.82 - cw_ / 2, L_ * 0.82 + cw_ / 2); chq = [(CH_U[0], CH_U[1], span / 2 - 0.35, span / 2 + 0.35)]
    BODY = thatch.Body(-ov, L_ + ov, -ov, span / 2, ze, zr, nz, SEED, quiet=chq, lip=max(0.08, min(0.32, ov - 0.08)))
    def P3T(u, v, z): q = RP(u, v, z); return (q[0] + OX, q[1] + OY, z)
    gr = G('roof'); gr['dense'] = True; gh = G('roof_hazel'); gh['dense'] = True
    BODY.build(gr['bm'], gr['bm'].loops.layers.uv['UVMap'], P3T, mi(gr, M['roof']), tile=M['roof'].get('tile', 1.0) * 1.6)
    thatch.ridge(gr['bm'], gr['bm'].loops.layers.uv['UVMap'], P3T, BODY, mi(gr, M['roof']), (gh['bm'], gh['bm'].loops.layers.uv['UVMap'], mi(gh, M['hazel'])),
                 tile=M['roof'].get('tile', 1.0) * 1.6, gaps=[CH_U] if CH_U else ())
  for side in ((0, 1) if not THATCH else ()):
    v_e = -ov if side == 0 else span + ov; v_r = span / 2
    ze = ZT - dz; nz = rt / math.cos(pitch)
    a = [RP(-ov, v_e, ze), RP(L_ + ov, v_e, ze), RP(L_ + ov, v_r, zr), RP(-ov, v_r, zr)]
    b = [(x, y, z + nz) for x, y, z in a]
    # RP swaps u and v when the ridge runs along y, which mirrors the winding: flip again there, or the deck and its
    # courses come out inside out (clock tower / castle keep seed 2: fascia read as coplanar with the deck edge, 15 Dec)
    flip_ = (side == 1) != (not along_x)
    if flip_: a, b = a[::-1], b[::-1]
    solid('roof', a, b, M['roof'])   # the deck
    # courses: each row of slates/tiles sits proud at its lower edge, so the roof shows real shadow lines and a
    # stepped verge like photographed roofs (a flat textured slab read as a painted plane). course = exposed length.
    cr = K.get('course')
    if cr and RPC:   # ROOF_PIECES: hundreds of separate tiles or slates (tiles.py)
      if side == 0:
        hol_ = []
        if K.get('chimney'): cwp_ = 0.55 if sp.get('era') != 'II' else 0.8; hol_ = [(L_ * 0.82 - cwp_ / 2, L_ * 0.82 + cwp_ / 2, span / 2 - 0.35, span / 2 + 0.35)]
        gt_ = G('roof_courses'); gt_['dense'] = True
        tpp_ = math.tan(pitch); deck_ = lambda v, tpp_=tpp_, nz=nz: ZT + min(v, span - v) * tpp_ + nz
        def P3R(u, v, z): q = RP(u, v, z); return (q[0] + OX, q[1] + OY, z)
        ny_ = (lambda sd: (-1 if sd == 0 else 1) if along_x else 0)   # world +y taken as north: the +y pitch is the shaded one
        shd_ = tuple(min(1.0, 0.3 + 0.6 * max(0, ny_(sd)) + (0.15 if ny_(sd) == 0 else 0.0)) for sd in (0, 1))
        sun_ = None
        if os.environ.get('ROOF_SUN', '1') == '1':   # ROOF_SUN: moss from a day of sun with the stack (and any placer boxes) casting shade
          bx_ = []
          if K.get('chimney'):
            c0_ = RP(L_ * 0.82 - cwp_ / 2, span / 2 - 0.35, 0); c1_ = RP(L_ * 0.82 + cwp_ / 2, span / 2 + 0.35, 0)
            bx_.append((min(c0_[0], c1_[0]) + OX, min(c0_[1], c1_[1]) + OY, ZT, max(c0_[0], c1_[0]) + OX, max(c0_[1], c1_[1]) + OY, zr + 1.15))
          for b_ in sp.get('shade_boxes', ()): bx_.append((b_[0] + OX, b_[1] + OY, b_[2], b_[3] + OX, b_[4] + OY, b_[5]))   # neighbour or tree, building coords
          sun_ = {'lat': float(os.environ.get('ROOF_SUN_LAT', sp.get('lat', 48.0))), 'north_deg': float(sp.get('north_deg', 90.0)), 'boxes': bx_}
        pan_ = 'slate' not in K['roof'] and K.get('pantile', True) and os.environ.get('ROOF_PANTILE', '1') == '1'   # ROOF_PANTILE: curved pantiles for clay
        RPR = tiles.Roof(gt_['bm'], gt_['bm'].loops.layers.uv['UVMap'], P3R, -ov, L_ + ov, -ov, span / 2, deck_, mi(gt_, M['roof']), seed=SEED, course=cr,
                         t=K.get('course_t', 0.025), slate='slate' in K['roof'], shade=shd_, holes=hol_, tile=M['roof'].get('tile', 1.0), pantile=pan_, sun=sun_)
      RPR.slope(side)
      if side == 1: print('ROOF_PIECES', json.dumps(RPR.n))
    elif cr:
      ct = K.get('course_t', 0.025); Ls = math.hypot(v_r - v_e, zr - ze); nrow = max(2, int(Ls / cr))
      for i in range(nrow):
        t0, t1 = i / nrow, min(1.0, (i + 1) / nrow + 0.02)
        va, vb = v_e + (v_r - v_e) * t0, v_e + (v_r - v_e) * t1; za, zb = ze + (zr - ze) * t0 + nz, ze + (zr - ze) * t1 + nz
        jit = 0.004 * _nz.noise(Vector((i * 0.7, side, SEED)))
        ui = 0.003 + 0.003 * (i % 2)   # verge ends stepped per row: neighbouring rows / the deck never share an end plane
        lo_ = [RP(-ov + ui, va, za + 0.002), RP(L_ + ov - ui, va, za + 0.002), RP(L_ + ov - ui, vb, zb + 0.002), RP(-ov + ui, vb, zb + 0.002)]
        hi_ = [RP(-ov + ui, va, za + ct + jit), RP(L_ + ov - ui, va, za + ct + jit), RP(L_ + ov - ui, vb, zb + 0.006), RP(-ov + ui, vb, zb + 0.006)]
        if flip_: lo_, hi_ = lo_[::-1], hi_[::-1]
        solid('roof_courses', lo_, hi_, M['roof'])
  # ridge cap and fascia boards
  if RPC:   # half-round ridge tiles bedded in lime mortar
    gt_ = G('roof_courses'); mm_ = flat('lime_mortar', (0.63, 0.61, 0.56), rough=0.95, spec=0.3)
    rtm_ = M['roof'] if 'slate' not in K['roof'] else flat('ridge_clay', (0.34, 0.15, 0.085), rough=0.8, spec=0.35)
    def P3G(u, dv, z): q = RP(u, span / 2 + dv, z); return (q[0] + OX, q[1] + OY, z)
    zcov_ = lambda dv, tpp_=math.tan(pitch), nz=rt / math.cos(pitch), ct_=RPR.top_h: ZT + (span / 2 - abs(dv)) * tpp_ + nz + ct_   # on top of the last course
    print('ROOF_RIDGE', json.dumps(tiles.ridge(gt_['bm'], gt_['bm'].loops.layers.uv['UVMap'], P3G, -ov, L_ + ov, zcov_, mi(gt_, rtm_), mi(gt_, mm_), seed=SEED, slope=math.tan(pitch), tile=1.0, gaps=[(L_ * 0.82 - (0.55 if sp.get('era') != 'II' else 0.8) / 2, L_ * 0.82 + (0.55 if sp.get('era') != 'II' else 0.8) / 2)] if K.get('chimney') else ())))
  if not THATCH and not RPC: box('roof', *(( -ov - 0.012, span / 2 - 0.12, zr + rt / math.cos(pitch) - 0.05, L_ + ov + 0.012, span / 2 + 0.12, zr + rt / math.cos(pitch) + 0.08) if along_x else
               (span / 2 - 0.12, -ov - 0.012, zr + rt / math.cos(pitch) - 0.05, span / 2 + 0.12, L_ + ov + 0.012, zr + rt / math.cos(pitch) + 0.08)), M['roof'])   # ridge a little proud of the verge
  # gable walls (triangles over the end walls), outside material out, plaster in
  # DAUB_GABLE (b3 follow-up): on daub houses the gable is daubed like the walls below it: core set back by the coat,
  # the frame carried up with principal rafters along both slopes, and the coat laid between, under the rafters
  GD = DAUB and os.environ.get('DAUB_GABLE', '1') == '1'; gdc_ = DC if GD else 0.0
  for e_ in (0, 1):
    u0 = 0 if e_ == 0 else L_ - TE
    zg = ZT + 0.002   # base just above the wall top (coplanar tops render black)
    ua_, ub_ = (u0 + gdc_, u0 + TE) if e_ == 0 else (u0, u0 + TE - gdc_)
    tri_a = [RP(ua_, 0, zg), RP(ua_, span, zg), RP(ua_, span / 2, zr)]
    tri_b = [RP(ub_, 0, zg), RP(ub_, span, zg), RP(ub_, span / 2, zr)]
    if (e_ == 0) == along_x: tri_a, tri_b = tri_b, tri_a
    solid_out('roof_gables', tri_a, tri_b, M['ext'])   # (the old winding swap left the far gable inside out)
    if M.get('beam'):   # timber-framed gable: tie beam, collar, king post and studs on the outer face (real frames carry on up)
      bw_, pro_ = 0.16, 0.025; uo, us = (0.0, -1) if e_ == 0 else (L_, 1); tp_ = math.tan(pitch); GCUT = []
      def GB(v0, v1, z0_, z1_, pr):
        a_, b_ = RP(uo - us * gdc_, v0, z0_), RP(uo + us * pr, v1, z1_)   # daubed: the timbers go back to the core, the coat lies between them
        box('roof_timbers', min(a_[0], b_[0]), min(a_[1], b_[1]), z0_, max(a_[0], b_[0]), max(a_[1], b_[1]), z1_, M['beam']); GCUT.append((v0, z0_, v1, z1_))
      hgt = lambda v: ZT + min(v, span - v) * tp_ - 0.06   # under the roof deck
      GB(0.25, span - 0.25, ZT + 0.002, ZT + 0.002 + bw_, pro_ - 0.005)             # tie beam
      zc_ = ZT + (zr - ZT) * 0.5; vc = (zc_ + bw_ - ZT + 0.06) / tp_ + 0.02
      if span / 2 - vc > 0.3: GB(vc, span - vc, zc_, zc_ + bw_, pro_ - 0.005)       # collar
      rh_ = 0.17 / math.cos(pitch); zt_ = lambda v, tp_=tp_, span=span: ZT + min(v, span - v) * tp_ - 0.004   # principal rafters: 17 cm deep, just under the roof
      for vv in (span / 2 - bw_ / 2, span * 0.25 - bw_ / 2, span * 0.75 - bw_ / 2):  # king post + two studs
        top = min(hgt(vv), hgt(vv + bw_)) if not GD else min(zt_(vv), zt_(vv + bw_)) - rh_ + 0.03   # daubed: up into the rafter
        if top - ZT > 0.4: GB(vv, vv + bw_, ZT + 0.006, top, pro_)
      if GD:
        for sd_ in (0, 1):   # one rafter per slope, from the tie beam to the apex, a little proud of the posts
          va_, vs_ = 0.0075 / tp_, (rh_ + 0.0075) / tp_
          pr2 = [(va_, ZT + 0.0035), (span / 2, zt_(span / 2)), (span / 2, zt_(span / 2) - rh_), (vs_, ZT + 0.0035)]   # foot 1.5 mm off the tie beam's underside plane
          if sd_: pr2 = [(span - v_, z_) for v_, z_ in pr2]
          pa_ = [RP(uo - us * gdc_, v_, z_) for v_, z_ in pr2]; pb_ = [RP(uo + us * (pro_ + 0.004), v_, z_) for v_, z_ in pr2]
          solid_out('roof_timbers', pa_, pb_, M['beam'])
        ztop_ = lambda v, zt_=zt_, rh_=rh_: zt_(v) - rh_ - 0.004   # the coat's upper edge: tucked under the rafter
        GDAUB.append((uo, us, GCUT, ztop_, e_, ZT + 0.002 + bw_))
    elif GD: GDAUB.append((0.0 if e_ == 0 else L_, -1 if e_ == 0 else 1, [], lambda v, tp_=math.tan(pitch), span=span: ZT + min(v, span - v) * tp_ - 0.006, e_, ZT + 0.004))
  # attic floor boards visible from nowhere; ceiling slab already closes the top storey
  if K.get('chimney'):
    nz_c = rt / math.cos(pitch); u_c = L_ * 0.82; cw = 0.55 if sp.get('era') != 'II' else 0.8
    x0_, y0_ = RP(u_c - cw / 2, span / 2 - 0.35, 0)[:2]; x1_, y1_ = RP(u_c + cw / 2, span / 2 + 0.35, 0)[:2]
    tp = math.tan(pitch); zt = lambda v: ZT + min(v, span - v) * tp + nz_c + 0.025   # top of the roof covering (+ course strips)
    vm = span / 2; v0, v1 = vm - 0.35, vm + 0.35; zc_ = zr + 0.9; rc_ = zr + nz_c + 0.1
    prof = [(v0, zt(v0)), (vm - 0.13, zt(vm - 0.13)), (vm - 0.13, rc_), (vm + 0.13, rc_), (vm + 0.13, zt(vm + 0.13)), (v1, zt(v1)), (v1, zc_), (v0, zc_)]
    if BODY is not None:   # thatch: the stack stands on the thatch top (highest point under its footprint), through the ridge gap
      zb_ = lambda v: max(BODY.top(u_c - cw / 2 + cw * i / 8, v) for i in range(9)) + 0.012
      zc_ = zb_(vm) + 1.0   # a stack must clear thatch by a good metre (sparks); it also tops the ridge roll
      prof = [(v0, zb_(v0)), (vm, zb_(vm)), (v1, zb_(v1)), (v1, zc_), (v0, zc_)]
    pa = [RP(u_c - cw / 2, v, z) for v, z in prof]; pb = [RP(u_c + cw / 2, v, z) for v, z in prof]
    solid('roof_chimney', pa if along_x else pb, pb if along_x else pa, M['chimney'])
    WR.chimney(x0_ + OX, y0_ + OY, x1_ + OX, y1_ + OY, zc_ + 0.25)
    if E2F:   # era II form: an oversailing cap course throws rain off the stack, a mortar fillet sloped up to two round clay pots
      q0_, q1_ = RP(u_c - cw / 2 - 0.045, v0 - 0.045, 0), RP(u_c + cw / 2 + 0.045, v1 + 0.045, 0)
      box('roof_chimney', min(q0_[0], q1_[0]), min(q0_[1], q1_[1]), zc_ - 0.2, max(q0_[0], q1_[0]), max(q0_[1], q1_[1]), zc_ - 0.12, M['chimney'])
      fl_ = [(u_c - cw / 2 + 0.02, v0 + 0.02), (u_c + cw / 2 - 0.02, v0 + 0.02), (u_c + cw / 2 - 0.02, v1 - 0.02), (u_c - cw / 2 + 0.02, v1 - 0.02)]
      ft_ = [(u_c - 0.32, vm - 0.17), (u_c + 0.32, vm - 0.17), (u_c + 0.32, vm + 0.17), (u_c - 0.32, vm + 0.17)]
      pa_ = [RP(u_, v_, zc_ - 0.008) for u_, v_ in fl_]; pb_ = [RP(u_, v_, zc_ + 0.045) for u_, v_ in ft_]
      if not along_x: pa_, pb_ = pa_[::-1], pb_[::-1]
      solid('roof_chimney', pa_, pb_, M['chimney'])
      E2_POTS[:] = [(RP(u_c + dx, vm, 0)[0] + OX, RP(u_c + dx, vm, 0)[1] + OY, zc_ + 0.037) for dx in (-0.16, 0.16)]
    else:
      for dx in (-0.12, 0.12):
        cxp, cyp = RP(u_c + dx, span / 2, 0)[:2]; box('roof_chimney', cxp - 0.07, cyp - 0.07, zc_, cxp + 0.07, cyp + 0.07, zc_ + 0.25, M['chimney'])

# ---------------- exterior pass: eaves and roof edge (era IV-VII houses, EXT)
EXTG = 'eaves_boards'   # fascia, soffit, bargeboards: painted timber, kept off the roof's lichen tint
if EXT and K.get('roof_kind') != 'flat':
  # boxed eaves: fascia board at the deck edge, level soffit back to the wall (a dark shadow line under the eaves that
  # every photographed house has; the bare deck edge read as a cardboard lid). Detached houses also get bargeboards
  # under the verges; terraces share their verges with the neighbours and keep the plain tiled verge.
  em = flat('eaves_paint', tuple(K.get('eaves_rgb', (0.9, 0.89, 0.86) if ERA != 'IV' else (0.13, 0.13, 0.12))), rough=0.5, spec=0.25)
  FT, nz_ = 0.025, rt / math.cos(pitch); ze_ = ZT - dz
  zs1 = ze_ - 0.004; zs0 = zs1 - 0.018   # soffit board
  for side in (0, 1):
    sv = -1 if side == 0 else 1; ve = -ov if side == 0 else span + ov; vw = 0.0 if side == 0 else span
    def RB(u0, u1, v0, v1, z0_, z1_):
      a_, b_ = RP(u0, v0, z0_), RP(u1, v1, z1_); box(EXTG, min(a_[0], b_[0]), min(a_[1], b_[1]), z0_, max(a_[0], b_[0]), max(a_[1], b_[1]), z1_, em)
    RB(-ov - FT, L_ + ov + FT, min(ve, ve + sv * FT), max(ve, ve + sv * FT), ze_ - 0.17, ze_ + nz_ - 0.03)   # fascia
    if ov > 0.08: RB(-ov, L_ + ov, min(ve, vw), max(ve, vw), zs0, zs1)                                    # soffit
    EAVE_CAP[('x' if along_x else 'y', round(TE / 2 if side == 0 else span - TE / 2, 4))] = zs0 - 0.006
  if not sp.get('party_walls') and ov > 0.08:
    for uo, us in ((-ov, -1), (L_ + ov, 1)):
      for side in (0, 1):
        ve = -ov if side == 0 else span + ov; vr = span / 2
        prof = [(ve, ze_ - 0.14), (vr, zr - 0.14), (vr, zr + nz_ - 0.06), (ve, ze_ + nz_ - 0.06)]
        solid_out(EXTG, [RP(uo, v, z) for v, z in prof], [RP(uo + us * FT, v, z) for v, z in prof], em)
if EXT and K.get('roof_kind') == 'flat':
  # projecting roof-edge band: the flat-roof eaves (a crisp shadow line at the top of the wall). Precast concrete on
  # era VI blocks, a slim graphite pressed-metal fascia on era VII. Lintels below stay under it.
  PB, BH = {'VI': (0.22, 0.32), 'VII': (0.3, 0.22), 'VIII': (0.16, 0.2)}.get(ERA, (0.2, 0.25)); zb0, zb1 = ZT - BH * 0.55, ZT + BH * 0.45
  bm_ = TRIM['m']
  box('parapet_band', -PB, -PB, zb0, W + PB, 0.0, zb1, bm_); box('parapet_band', -PB, D, zb0, W + PB, D + PB, zb1, bm_)
  box('parapet_band', -PB, 0.0, zb0, 0.0, D, zb1, bm_); box('parapet_band', W, 0.0, zb0, W + PB, D, zb1, bm_)
  for o_, c_ in (('x', TE / 2), ('x', D - TE / 2), ('y', TE / 2), ('y', W - TE / 2)): EAVE_CAP[(o_, round(c_, 4))] = zb0 - 0.006
  WR.parapet(zb0, PB)

# ---------------- rainwater goods (eras IV+ pitched roofs): gutters along both eaves, downpipes at the corners to the ground
if not EXT and K.get('roof_kind') != 'flat' and K.get('gutters', sp.get('era') in ('IV', 'V', 'VI', 'VII')):
  gm = flat('gutter_paint', tuple(K.get('gutter_rgb', (0.06, 0.06, 0.065))), rough=0.45, spec=0.25)   # paint = natural-sheen cap 0.5 factor (= level 0.25; colour_gate sheen FIX on bld21b)
  for side in (0, 1):
    v_out = (-ov - 0.06) if side == 0 else (span + ov + 0.06); ze = ZT - dz - 0.02
    a_ = RP(-ov, v_out - 0.06, ze - 0.11); b_ = RP(L_ + ov, v_out + 0.06, ze)
    box('roof_gutters', min(a_[0], b_[0]), min(a_[1], b_[1]), a_[2], max(a_[0], b_[0]), max(a_[1], b_[1]), b_[2], gm)
    for u_ in (-ov + 0.25, L_ + ov - 0.25):
      p_ = RP(u_, v_out, 0)
      vin = 0.0 if side == 0 else span   # the pipe drops in front of the wall face
      q_ = RP(u_, vin + (-0.07 if side == 0 else 0.07), 0)
      box('roof_gutters', q_[0] - 0.04, q_[1] - 0.04, 0.05, q_[0] + 0.04, q_[1] + 0.04, ze - 0.35, gm)
      box('roof_gutters', min(p_[0], q_[0]) - 0.035, min(p_[1], q_[1]) - 0.035, ze - 0.4, max(p_[0], q_[0]) + 0.035, max(p_[1], q_[1]) + 0.035, ze - 0.1, gm)   # offset a hair slimmer than the pipe: no coincident sides
# exterior pass: half-round gutters on the fascia, round downpipes with swan necks, wall brackets, shoes and gullies,
# each pipe placed where no opening, leaf swing, balcony, canopy or path is (flat roofs: hopper heads under the band)
def wall_opens(o, c): return [op for op in P['opens'] if op['orient'] == o and abs(op['c'] - c) < 1e-6]
def pipe_spots(o, c, L, n=2, margin=0.34):
  bad = []
  for op in wall_opens(o, c):
    bad.append((op['at'] - op['w'] / 2 - margin, op['at'] + op['w'] / 2 + margin))
    if op['kind'] == 'balcony_door': bw_ = K.get('balcony_w', 2.6); bad.append((op['at'] - bw_ / 2 - 0.2, op['at'] + bw_ / 2 + 0.2))
    if op['kind'] == 'front_door' and K.get('canopy'): bad.append((op['at'] - op['w'] / 2 - 1.2, op['at'] + op['w'] / 2 + 1.2))
  if PATH_X and o == 'x' and c < D / 2: bad.append((PATH_X[0] - 0.3, PATH_X[1] + 0.3))
  spots = []
  for u0, st_ in ((0.24, 0.1), (L - 0.24, -0.1)):
    u = u0
    while 0.2 <= u <= L - 0.2 and abs(u - u0) < 2.5:
      if all(not (a_ < u < b_) for a_, b_ in bad) and all(abs(u - q) > 1.5 for q in spots): spots.append(u); break
      u += st_
  return spots[:n]
def downpipe(o, face, sg, u, ztop, Rp, pm, top_from=None):
  """round downpipe on the wall face at u: shoe + gully at the foot, collars and wall straps every ~1.8 m; top_from =
  (d, z) of the gutter outlet: a 45 deg swan neck runs from there back to the wall"""
  g_ = 'rainwater'; pd_ = PLINTH[1] if M.get('plinth') else 0.0; ax = pd_ + Rp + 0.012
  def PT(u_, d_, z_): return (u_, face + sg * d_, z_) if o == 'x' else (face + sg * d_, u_, z_)
  def ring(d_, r_, z0_, z1_, d1_=None, n=12):
    d1_ = d_ if d1_ is None else d1_
    solid_out(g_, [PT(u + r_ * math.cos(2 * math.pi * k / n), d_ + r_ * math.sin(2 * math.pi * k / n), z0_) for k in range(n)],
              [PT(u + r_ * math.cos(2 * math.pi * k / n), d1_ + r_ * math.sin(2 * math.pi * k / n), z1_) for k in range(n)], pm)
  def BX(u0, u1, d0, d1, z0_, z1_):
    a_, b_ = PT(u0, d0, z0_), PT(u1, d1, z1_); box(g_, min(a_[0], b_[0]), min(a_[1], b_[1]), z0_, max(a_[0], b_[0]), max(a_[1], b_[1]), z1_, pm)
  zj = ztop
  if top_from:
    do_, zo_ = top_from; zn_ = zo_ - 0.07; dl_ = do_ - ax
    ring(do_, Rp, zn_, zo_ + 0.004)                       # outlet drop from the gutter
    ring(ax, Rp, zn_ - dl_, zn_ + 0.002, d1_=do_)        # 45 deg swan neck back to the wall
    zj = zn_ - dl_ + 0.004
  ring(ax, Rp, 0.1, zj)                                   # the pipe
  ring(ax, Rp + 0.008, 0.06, 0.13)                        # shoe socket
  BX(u - Rp * 0.75, u + Rp * 0.75, ax, ax + Rp + 0.06, 0.05, 0.11)   # shoe kicks the water out over the gully
  BX(u - 0.15, u + 0.15, pd_ + 0.006, ax + Rp + 0.16, -0.03, 0.035)   # gully grate kerb
  z_ = max(PLINTH[0] + 0.5, 0.9)
  while z_ < zj - 0.35:                                   # collar + strap into the wall
    ring(ax, Rp + 0.007, z_, z_ + 0.045); BX(u - 0.015, u + 0.015, 0.0, ax - Rp + 0.004, z_, z_ + 0.045); z_ += 1.8
  WR.downpipe(o, u + (OX if o == 'x' else OY), face + (OY if o == 'x' else OX), zj)
if EXT:
  gm = flat('gutter_paint', tuple(K.get('gutter_rgb', {'IV': (0.06, 0.06, 0.065), 'V': (0.07, 0.07, 0.075), 'VI': (0.24, 0.25, 0.26), 'VII': (0.17, 0.18, 0.19), 'VIII': (0.2, 0.18, 0.16)}[ERA])), rough=0.45, spec=0.25)
  Rp = {'IV': 0.038, 'V': 0.036, 'VI': 0.05, 'VII': 0.05, 'VIII': 0.045}[ERA]
  if K.get('roof_kind') != 'flat':
    zg = ZT - dz - 0.005
    for side in (0, 1):
      sv = -1 if side == 0 else 1; vf = (-ov - 0.025) if side == 0 else (span + ov + 0.025)   # fascia's outer face
      prof = [(0.0, zg), (0.0, zg - 0.06), (0.03, zg - 0.11), (0.09, zg - 0.11), (0.12, zg - 0.06), (0.125, zg)]   # half-round gutter on the fascia
      pa_ = [RP(-ov - 0.025, vf + sv * d_, z_) for d_, z_ in prof]; pb_ = [RP(L_ + ov + 0.025, vf + sv * d_, z_) for d_, z_ in prof]
      solid_out('rainwater', pa_, pb_, gm)
      o_ = 'x' if along_x else 'y'; c_ = TE / 2 if side == 0 else span - TE / 2; face_ = 0.0 if side == 0 else span
      WR.eaves(o_, face_ + (OY if along_x else OX), -ov + (OX if along_x else OY), L_ + ov + (OX if along_x else OY), ZT - dz - 0.03)
      for u_ in pipe_spots(o_, c_, L_):
        downpipe(o_, face_, sv, u_, zg - 0.11, Rp, gm, top_from=(ov + 0.025 + 0.06, zg - 0.105))
  else:
    zb0_ = EAVE_CAP[('x', round(TE / 2, 4))] + 0.006
    for o_, c_, face_, sv, L in (('y', TE / 2, 0.0, -1, D), ('y', W - TE / 2, W, 1, D), ('x', D - TE / 2, D, 1, W)):
      for u_ in pipe_spots(o_, c_, L, n=1 if o_ == 'y' else 2):
        pd_ = PLINTH[1] if M.get('plinth') else 0.0; ax_ = pd_ + Rp + 0.012
        PT = (lambda u, d, z: (u, face_ + sv * d, z)) if o_ == 'x' else (lambda u, d, z: (face_ + sv * d, u, z))
        top = [PT(u_ + du, d, zb0_ - 0.003) for du, d in ((-0.14, 0.004), (0.14, 0.004), (0.14, ax_ + Rp + 0.07), (-0.14, ax_ + Rp + 0.07))]
        bot = [PT(u_ + du, d, zb0_ - 0.3) for du, d in ((-0.07, 0.004), (0.07, 0.004), (0.07, ax_ + Rp + 0.01), (-0.07, ax_ + Rp + 0.01))]
        solid_out('rainwater', bot, top, gm)   # hopper head under the roof band
        downpipe(o_, face_, sv, u_, zb0_ - 0.296, Rp, gm)
# ---------------- lintels over openings: era IV kits name a stone; the exterior pass gives every era IV-VII house its own
if EXT:
  lh_, lp_, le_ = TRIM['lintel']; byw = {}
  for op in P['opens']:
    o, c = op['orient'], op['c']
    if not any(abs(c - v) < 1e-6 for v in ((TE / 2, D - TE / 2) if o == 'x' else (TE / 2, W - TE / 2))): continue
    byw.setdefault((op['floor'], o, round(c, 4)), []).append([op['at'] - op['w'] / 2 - le_, op['at'] + op['w'] / 2 + le_, op['floor'] * H + op['head']])
  for (f, o, c), iv in byw.items():
    side = -1 if (o == 'x' and c < D / 2) or (o == 'y' and c < W / 2) else 1; face = c + side * TE / 2; Lw = W if o == 'x' else D
    cap = min(EAVE_CAP.get((o, c), 1e9), ZT - 0.006) if f == N - 1 else 1e9
    iv.sort(key=lambda q: (q[2], q[0])); mg = []
    for a_, b_, z_ in iv:   # one lintel over openings that share a head and nearly touch
      if mg and abs(mg[-1][2] - z_) < 1e-4 and a_ <= mg[-1][1] + 0.05: mg[-1][1] = max(mg[-1][1], b_)
      else: mg.append([a_, b_, z_])
    out_ = []
    for a_, b_, z_ in sorted(mg, key=lambda q: q[2]):
      z1_ = min(z_ + lh_, cap)
      if z1_ - z_ < 0.04: continue
      a_, b_ = max(a_, 0.02), min(b_, Lw - 0.02)
      for a2, b2, z2, z3 in out_:   # a lower lintel already there: this one's ears stop at it
        if a_ < b2 and b_ > a2 and z_ < z3 and z1_ > z2:
          if a2 > a_ and a2 < b_ - 0.2 and b2 >= b_: b_ = a2 - 0.002
          elif b2 < b_ and b2 > a_ + 0.2 and a2 <= a_: a_ = b2 + 0.002
      if b_ - a_ < 0.2: continue
      out_.append((a_, b_, z_, z1_))
      if o == 'x': box('f%d_lintels' % f, a_, min(face, face + side * lp_), z_, b_, max(face, face + side * lp_), z1_, TRIM['m'])
      else: box('f%d_lintels' % f, min(face, face + side * lp_), a_, z_, max(face, face + side * lp_), b_, z1_, TRIM['m'])
elif K.get('lintel'):
  lm = scan(K['lintel'], name='lintel_' + K['lintel'])
  for op in P['opens']:
    o, c = op['orient'], op['c']; ext = any(abs(c - v) < 1e-6 for v in ((TE / 2, D - TE / 2) if o == 'x' else (TE / 2, W - TE / 2)))
    if not ext: continue
    side = -1 if (o == 'x' and c < D / 2) or (o == 'y' and c < W / 2) else 1; face = c + side * TE / 2; z_ = op['floor'] * H + op['head']
    l_, r2 = op['at'] - op['w'] / 2 - 0.1, op['at'] + op['w'] / 2 + 0.1
    if o == 'x': box('f%d_lintels' % op['floor'], l_, min(face, face + side * 0.015), z_, r2, max(face, face + side * 0.015), z_ + 0.18, lm)
    else: box('f%d_lintels' % op['floor'], min(face, face + side * 0.015), l_, z_, max(face, face + side * 0.015), r2, z_ + 0.18, lm)

# ---- b3 building-form part 2 (FORM_E2): a squared oak lintel over every outside opening of the limewashed stone houses,
# proud of the wall so it throws a shadow line, ears bedded past the jambs; on the top floor it stops under the eave
if E2F and not K.get('daub') and not K.get('lintel') and not EXT:
  LM2 = scan('rough_wood', tint=(0.78, 0.7, 0.6), name='lintel_oak_e2'); byw2 = {}
  for op in P['opens']:
    o, c = op['orient'], op['c']
    if not any(abs(c - v) < 1e-6 for v in ((TE / 2, D - TE / 2) if o == 'x' else (TE / 2, W - TE / 2))): continue
    byw2.setdefault((op['floor'], o, round(c, 4)), []).append([op['at'] - op['w'] / 2 - 0.15, op['at'] + op['w'] / 2 + 0.15, op['floor'] * H + op['head']])
  for (f, o, c), iv in byw2.items():
    side = -1 if (o == 'x' and c < D / 2) or (o == 'y' and c < W / 2) else 1; face = c + side * TE / 2; Lw = W if o == 'x' else D
    cap = ZT - 0.006 if f == N - 1 else (f + 1) * H - 0.01
    iv.sort(key=lambda q: (q[2], q[0])); mg = []
    for a_, b_, z_ in iv:
      if mg and abs(mg[-1][2] - z_) < 1e-4 and a_ <= mg[-1][1] + 0.05: mg[-1][1] = max(mg[-1][1], b_)
      else: mg.append([a_, b_, z_])
    for a_, b_, z_ in mg:
      z1_ = min(z_ + 0.17, cap); a_, b_ = max(a_, 0.03), min(b_, Lw - 0.03)
      if z1_ - z_ < 0.06 or b_ - a_ < 0.3: continue
      if o == 'x': box('f%d_lintels' % f, a_, min(face, face + side * 0.028), z_, b_, max(face, face + side * 0.028), z1_, LM2)
      else: box('f%d_lintels' % f, min(face, face + side * 0.028), a_, z_, max(face, face + side * 0.028), b_, z1_, LM2)

# ---------------- half-timbering (exposed frame on the outside face of timber-frame houses)
if M.get('beam'):
  bw = 0.16; pro = 0.025
  for wl in P['walls']:
    if not wl['ext']: continue
    f = wl['floor']; o, c = wl['orient'], wl['c']; a, b = (0, W) if o == 'x' else (0, D)
    side = -1 if (o == 'x' and c < D / 2) or (o == 'y' and c < W / 2) else 1
    face = c + side * TE / 2
    bk_ = -DC if DAUB else 0.0   # daub walls: the timbers go back through the coat to the core, the daub fills the panels between
    def beam(p0, p1, z0_, z1_, pro=pro):   # posts stand 5 mm prouder than rails: no coincident faces at the joints (black in Cycles)
      if DAUB and o == 'y':   # the x walls' timbers own the corners; rails stop short of the posts' end planes
        e_ = DC + (0.003 if pro > 0.0249 else 0.009); p0, p1 = max(p0, e_), min(p1, D - e_)
      if DAUB: DAUB_P.get((f, o, c), {}).setdefault('cuts', []).append((p0, z0_, p1, z1_))
      if o == 'x': box('f%d_timbers' % f, p0, min(face + side * bk_, face + side * pro), z0_, p1, max(face + side * bk_, face + side * pro), z1_, M['beam'])
      else: box('f%d_timbers' % f, min(face + side * bk_, face + side * pro), p0, z0_, max(face + side * bk_, face + side * pro), p1, z1_, M['beam'])
    rail = lambda p0, p1, z0_, z1_: beam(max(p0, a + 0.006), min(p1, b - 0.006), z0_, z1_, pro - 0.005)   # ends inside the corner posts' end faces
    z0 = f * H + ((SILL_TOP if DAUB and M.get('plinth') else 0.45) if f == 0 else 0); z1 = (f + 1) * H - (0.03 if f == N - 1 else 0.0)   # head beam clear of the eave underside (world rules)
    ops = [op for op in P['opens'] if op['floor'] == f and op['orient'] == o and abs(op['c'] - c) < 1e-6]
    segs = [(a, b)]   # the sole plate stops at doorways
    for op in ops:
      if op['sill'] == 0:
        l_, r2 = op['at'] - op['w'] / 2 - 0.006, op['at'] + op['w'] / 2 + 0.006   # ends buried in the door posts
        segs = [s2 for s_ in segs for s2 in ((s_[0], min(s_[1], l_)), (max(s_[0], r2), s_[1])) if s2[1] - s2[0] > 0.02]
    if not (DAUB and f == 0 and M.get('plinth')):   # daub walls: the sill beam is the sole plate
      for p0, p1 in segs: rail(p0, p1, z0, z0 + bw)
    rail(a, b, z1 - bw, z1)
    posts = [a, b - bw]
    for op in ops: posts += [op['at'] - op['w'] / 2 - bw, op['at'] + op['w'] / 2]
    u = a + 1.1
    while u < b - 1.0:
      if all(abs(u - p) > 0.5 for p in posts) and not any(op['at'] - op['w'] / 2 - 0.2 < u < op['at'] + op['w'] / 2 + 0.2 for op in ops): posts.append(u)
      u += 1.1
    spans = []
    for p in sorted(posts):   # posts that would overlap (door post beside a window post) become one wider post
      if spans and p < spans[-1][1] + 0.01: spans[-1][1] = max(spans[-1][1], p + bw)
      else: spans.append([p, p + bw])
    for p0_, p1_ in spans: beam(p0_, p1_, z0 + 0.004, z1 - 0.004)   # ends inside the sole/head rails' top and bottom planes
    # corner braces (real frames are triangulated): in the end bays, from the sole rail up to the corner post, unless
    # an opening is in that bay. Front plane between the rails' and the posts' planes (no coincident faces).
    def brace(g0, g1, zb, zt):
      dh, dv = abs(g1 - g0), zt - zb; Lb = math.hypot(dh, dv); wh, wv = bw * Lb / dv, bw * Lb / dh
      if dh < 0.5 or wv > dv * 0.4: return
      sg_ = 1 if g0 < g1 else -1   # g0 = corner post face, g1 = foot of the brace (away from the corner)
      q2 = [(g1 - sg_ * wh, zb), (g1, zb), (g0, zt), (g0, zt - wv)]   # the foot nearer the corner meets the post lower (no bow-tie)
      bp = pro - 0.0025
      def P3(u, z_, off):
        return (u, face + side * off, z_) if o == 'x' else (face + side * off, u, z_)
      A_ = [P3(u, z_, 0.0) for u, z_ in q2]; B_ = [P3(u, z_, bp) for u, z_ in q2]
      cen = sum((Vector(v) for v in A_ + B_), Vector()) / 8
      fs_ = [poly('f%d_timbers' % f, A_, M['beam']), poly('f%d_timbers' % f, B_, M['beam'])] + [poly('f%d_timbers' % f, [A_[i], A_[(i + 1) % 4], B_[(i + 1) % 4], B_[i]], M['beam']) for i in range(4)]
      for f_ in fs_:   # every face points away from the brace's centre
        if f_.normal.dot(f_.calc_center_median() - Vector((cen.x + OX, cen.y + OY, cen.z))) < 0: f_.normal_flip()
    if len(spans) >= 3:
      zb_, zt_ = z0 + (0.0 if DAUB and f == 0 and M.get('plinth') else bw), z1 - bw - 0.004
      for (c0, c1), (n0, n1) in ((spans[0], spans[1]), (spans[-1], spans[-2])):
        g0, g1 = (c1, n0) if c1 < n0 else (c0, n1)
        lo_, hi_ = min(g0, g1), max(g0, g1)
        if any(op['at'] + op['w'] / 2 > lo_ - 0.05 and op['at'] - op['w'] / 2 < hi_ + 0.05 for op in ops): continue
        brace(g0, g1, zb_, zt_)
    for op in ops:
      if op['sill'] > 0: rail(op['at'] - op['w'] / 2 + 0.004, op['at'] + op['w'] / 2 - 0.004, f * H + op['sill'] - bw - 0.004, f * H + op['sill'] - 0.004)   # rails run between the posts
      rail(op['at'] - op['w'] / 2 + 0.004, op['at'] + op['w'] / 2 - 0.004, f * H + op['head'], f * H + op['head'] + bw)

# ---------------- room markers, lights and switches, item slots
REQ = []
for r in P['rooms']:
  f = r['floor']; z = f * H; cx0, cy0, cx1, cy1 = r['clear']
  node('room_%s' % r['id'], ((cx0 + cx1) / 2 + OX, (cy0 + cy1) / 2 + OY, z), tw={'use': 'room', 'room': r['id'], 'type': r['type'], 'floor': f,
       'clear': [cx0 + OX, cy0 + OY, cx1 + OX, cy1 + OY], 'z': z, 'area_m2': r['area'], 'glazing_m2': r.get('glazing_m2', 0), 'habitable': r['type'] in PL.HABITABLE})
  lt = K.get('light', 'none')
  if lt == 'electric':
    zc = (f + 1) * H - SL; mx, my = (cx0 + cx1) / 2, (cy0 + cy1) / 2
    stz = [(q['x0'] - 0.4, q['y0'] - 0.6, q['x1'] + 0.4, q['y1'] + 0.6 + q.get('land', 0)) for q in P['stairs'] if q['floor'] in (f, f - 1)]
    def clear_(px, py): return min([max(a - px, px - c, b - py, py - d) for a, b, c, d in stz] or [9.0])   # >0: outside every stair zone
    best_ = None
    for fx in (0.5, 0.3, 0.7, 0.15, 0.85):   # pendant clear of flights and stairwells (world rules: lamp inside the stair)
      for fy in (0.5, 0.25, 0.75, 0.1, 0.9):
        px, py = cx0 + (cx1 - cx0) * fx, cy0 + (cy1 - cy0) * fy; sc_ = clear_(px, py)
        if best_ is None or sc_ > best_[0] + 1e-6: best_ = (sc_, px, py)
        if sc_ > 0.2: break
      if best_[0] > 0.2: break
    mx, my = best_[1], best_[2]
    Lr = max(0.08, min(0.45, zc - z - 2.2 - 0.19))   # shade bottom >= 2.2 m: door leaves (2.05 m) and heads pass under it
    box('f%d_lights' % f, mx - 0.01, my - 0.01, zc - Lr, mx + 0.01, my + 0.01, zc, M['metal'])
    prism('f%d_lights' % f, [(mx + 0.17 * math.cos(2 * math.pi * k / 24), my + 0.17 * math.sin(2 * math.pi * k / 24)) for k in range(24)], zc - Lr - 0.19, zc - Lr, M['lamp'])   # drum shade
    lamp = node('light_%s' % r['id'], (mx + OX, my + OY, zc - Lr - 0.05), tw={'use': 'light', 'kind': 'ceiling pendant', 'room': r['id'], 'watts': 9, 'on': False})
    dr = next((op for op in P['opens'] if op['floor'] == f and r['id'] in op['rooms'] and op['sill'] == 0), None)
    if dr:   # switch on the wall beside the door's latch side, inside this room, 1.1 m up
      s_in = ext_side(dr, r['id']); t_ = TE if dr['kind'] != 'door' else TI; side_off = dr['at'] + (dr['w'] / 2 + 0.15) * (1 if dr.get('hinge', 'lo') == 'lo' else -1)
      if dr['orient'] == 'x':
        yy = dr['c'] + s_in * (t_ / 2); box('f%d_lights' % f, side_off - 0.04, min(yy, yy + s_in * 0.012), z + 1.06, side_off + 0.04, max(yy, yy + s_in * 0.012), z + 1.14, M['switch'])
        sp_ = (side_off + OX, yy + s_in * 0.012 + OY, z + 1.1)
      else:
        xx = dr['c'] + s_in * (t_ / 2); box('f%d_lights' % f, min(xx, xx + s_in * 0.012), side_off - 0.04, z + 1.06, max(xx, xx + s_in * 0.012), side_off + 0.04, z + 1.14, M['switch'])
        sp_ = (xx + s_in * 0.012 + OX, side_off + OY, z + 1.1)
      node('switch_%s' % r['id'], sp_, tw={'use': 'switch', 'controls': 'light_%s' % r['id'], 'room': r['id']})
  elif lt in ('candle', 'gas'):
    node('light_%s' % r['id'], ((cx0 + cx1) / 2 + OX, (cy0 + cy1) / 2 + OY, z + (1.6 if lt == 'gas' else 0.9)),
         tw={'use': 'light', 'kind': 'gas mantle' if lt == 'gas' else 'candle', 'room': r['id'], 'on': False})
FACE = {'+x': 0.0, '+y': 90.0, '-x': 180.0, '-y': -90.0, 'all': 0.0}
for i, sl in enumerate(P['slots']):
  x0_, y0_, x1_, y1_, h_ = sl['box']; f = ROOMS[sl['room']]['floor']; z = f * H + sl.get('z', 0)
  node('slot_%d_%s' % (i, sl['kind']), ((x0_ + x1_) / 2 + OX, (y0_ + y1_) / 2 + OY, z), math.radians(FACE.get(sl['face'], 0)),
       tw={'use': 'slot', 'holds': sl['kind'], 'room': sl['room'], 'size': [round(x1_ - x0_, 3), round(y1_ - y0_, 3), h_], 'face': sl['face'],
           'uses': sl['uses'], **({'on': sl['on']} if sl.get('on') else {}), **({'mount': sl['mount']} if sl.get('mount') else {})})

if DAUB:   # the coat goes in last: it is cut round every timber set into the wall
  for (f, o, c), dp in sorted(DAUB_P.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
    face, sg = dp['face'], dp['sg']
    pieces_ = [(q[0], q[2], q[1], q[3]) for p_ in dp['pieces'] for q in rect_minus((p_[0], p_[2], p_[1], p_[3]), dp.get('cuts', []))]   # panels between the timbers
    pc_ = [(a0, z0_, -1, -1, 0.3) for a0, z0_, a1, z1_ in dp.get('cuts', [])] + [(a1, z1_, 1, 1, 0.3) for a0, z0_, a1, z1_ in dp.get('cuts', [])]   # panel corners crack too
    if o == 'x': Pw = lambda u, d, z, face=face, sg=sg: (u + OX, face - sg * DC + sg * d + OY, z)
    else: Pw = lambda u, d, z, face=face, sg=sg: (face - sg * DC + sg * d + OX, u + OY, z)
    gc = G('f%d_walls_daub' % f); gc['dense'] = True; gw = G('f%d_wattle' % f); gw['dense'] = True
    info = daub.coat(gc['bm'], gc['bm'].loops.layers.uv['UVMap'], Pw, mi(gc, M['ext']), pieces_, seed=SEED * 7 + f * 3 + (1 if o == 'x' else 2) + int(c * 10),
                     wattle=(gw['bm'], gw['bm'].loops.layers.uv['UVMap'], mi(gw, M['hazel'])), corners=dp['corners'] + pc_, DC=DC, crack_density=0.35, tile=M['ext'].get('tile', 1.0),
                     patch_density=float(os.environ.get('DAUB_PATCH', 0.32)), stain=STAIN)
    print('DAUB', f, o, round(c, 2), json.dumps(info))
  if K.get('roof_kind') != 'flat':
    for uo, us, cuts_, ztop_, e_, zb0_ in GDAUB:   # gables: panels between the frame members, under the rafters
      vm0, vm1 = DC + 0.003, span - DC - 0.003
      pieces_ = [(q[0], q[2], q[1], q[3]) for q in rect_minus((vm0, zb0_, vm1, zr), cuts_)]
      pc_ = [(a0, z0_, -1, -1, 0.3) for a0, z0_, a1, z1_ in cuts_] + [(a1, z1_, 1, 1, 0.3) for a0, z0_, a1, z1_ in cuts_]
      def Pw(v, d, z, uo=uo, us=us): q = RP(uo + us * (d - DC), v, z); return (q[0] + OX, q[1] + OY, z)
      gc = G('gables_daub'); gc['dense'] = True; gw = G('gables_wattle'); gw['dense'] = True
      info = daub.coat(gc['bm'], gc['bm'].loops.layers.uv['UVMap'], Pw, mi(gc, M['ext']), pieces_, seed=SEED * 7 + 50 + e_, top=ztop_, stain=STAIN,
                       wattle=(gw['bm'], gw['bm'].loops.layers.uv['UVMap'], mi(gw, M['hazel'])), corners=pc_, DC=DC, crack_density=0.35, tile=M['ext'].get('tile', 1.0),
                       patch_density=float(os.environ.get('DAUB_PATCH', 0.32)) * 0.6, patch_low=False)
      print('DAUB gable', e_, json.dumps(info))

# ---- b3 building-form: the Highward flat's front, where the player stands at the door (FORM_CLUTTER=0 = bare deck):
# a slatted timber bench on anodised flat-bar frames under the living-room window, and a cast planter of tall grasses
if E8 and FM.on('FORM_CLUTTER'):
  fd_ = next((op for op in P['opens'] if op['kind'] == 'front_door' and op['floor'] == 0 and op['orient'] == 'x' and op['c'] < D / 2), None)
  if fd_:
    def free_(a_, b_):   # a run of the front wall clear of doors and their steps
      return all(b_ < op['at'] - op['w'] / 2 - 0.3 or a_ > op['at'] + op['w'] / 2 + 0.3 for op in P['opens'] if op['orient'] == 'x' and op['c'] < D / 2 and op['floor'] == 0 and op['sill'] < 0.5)
    BL, PLW = 1.6, 0.8; x_ = fd_['at'] + fd_['w'] / 2 + 0.55; spots_ = []
    while x_ + BL + 0.4 + PLW < W - 0.4:
      if free_(x_, x_ + BL + 0.4 + PLW): spots_.append(x_); break
      x_ += 0.1
    if spots_:
      bx0 = spots_[0]; bx1 = bx0 + BL; yb0, yb1 = -0.478, -0.08; zt = 0.44; TM = scan('rough_wood', name='bench_timber_slats')
      for k_ in range(5):   # slats with 12 mm gaps, ends proud of the frames
        y0s = yb1 - 0.002 - k_ * 0.082; box('site_bench', bx0, y0s - 0.07, zt - 0.035, bx1, y0s, zt, TM)
      for xe in (bx0 + 0.12, bx1 - 0.17):   # each end a closed flat-bar frame, rails between the uprights
        box('site_bench', xe, yb0 + 0.02, 0.0, xe + 0.05, yb0 + 0.05, zt - 0.036, TRIM['m']); box('site_bench', xe, yb1 - 0.05, 0.0, xe + 0.05, yb1 - 0.02, zt - 0.036, TRIM['m'])
        box('site_bench', xe + 0.001, yb0 + 0.05, zt - 0.066, xe + 0.049, yb1 - 0.05, zt - 0.036, TRIM['m']); box('site_bench', xe + 0.001, yb0 + 0.05, 0.0, xe + 0.049, yb1 - 0.05, 0.03, TRIM['m'])
      px0 = bx1 + 0.4; px1 = px0 + PLW; py0, py1 = -0.53, -0.08; CC = flat('planter_cast_concrete', (0.44, 0.43, 0.4), rough=0.9, spec=0.3)
      box('site_planter', px0, py1 - 0.05, 0.0, px1, py1, 0.5, CC); box('site_planter', px0, py0, 0.0, px1, py0 + 0.05, 0.5, CC)
      box('site_planter', px0, py0 + 0.05, 0.0, px0 + 0.05, py1 - 0.05, 0.5, CC); box('site_planter', px1 - 0.05, py0 + 0.05, 0.0, px1, py1 - 0.05, 0.5, CC)
      SO_ = FM.vc_mat(flat('planter_soil', (0.11, 0.08, 0.06), rough=0.95, spec=0.3)); box('site_planter_soil', px0 + 0.052, py0 + 0.052, 0.002, px1 - 0.052, py1 - 0.052, 0.44, SO_)
      def _fobj(name, bm, mat, parent=None):
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = root
        for p_ in me.polygons: p_.use_smooth = True
        return o
      F8 = FM.Form(_fobj, {'grass': FM.vc_mat(FM.flat_mat('grass_blades', (0.3, 0.37, 0.16), 0.7))}, root, SEED)
      F8.tufts([(Vector((px0 + 0.14 + (PLW - 0.28) * i / 3 + OX, (py0 + py1) / 2 + 0.06 * ((-1) ** i) + OY, 0.445)), 0.1, 0.55, None) for i in range(4)], name='planter_grasses')

finish_groups()
# leaf groups were built in node-local coordinates: parent without inverse so they ride the hinge node
for name, g in GROUPS.items():
  if g.get('local'):
    o = bpy.data.objects.get(name)
    if o: o.parent = g['parent']; o.matrix_parent_inverse = Matrix.Identity(4); o.location = (0, 0, 0)
if 'thatch' in K['roof'] and os.environ.get('STRAW', '1') == '1':   # loose stalks + ragged eave butts on thatch
  import straw; bpy.context.view_layer.update(); straw.add(bpy.data.objects['roof'], M['roof'], SEED)
# ---- b3 building-form part 2 (FORM_E2): the yard round an era II house. The soil banks against the footing with a
# drip line under the eave, a worn threshold stone at every outside door, rafter tails under the thatch, clay pots on
# the stack, and the things that say who lives here stood along the front wall (hay and a trough at the ox stable,
# sacks at the trader's, a woodpile and a chopping block at the farm). All from its own random stream.
if E2F:
  def _fobj2(name, bm, mat, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = root
    for p_ in me.polygons: p_.use_smooth = True
    return o
  F2 = FM.Form(_fobj2, {'soil': FM.vc_mat(scan('brown_mud_02', tint=(0.95, 0.88, 0.78), name='yard_soil')), 'grass': FM.vc_mat(FM.flat_mat('grass_blades', (0.31, 0.36, 0.15), 0.75)),
                        'stone': scan('rock_face_03', name='threshold_stone'), 'wood': scan('rough_wood', name='yard_timber'), 'bark': scan('bark_brown_01', name='yard_bark'),
                        'clay': scan('brown_mud_02', tint=(1.3, 0.92, 0.66), name='fired_clay'), 'water': FM.water_mat('trough_water'),
                        'hay': scan('thatch_roof_angled', tint=(1.35, 1.22, 0.8), name='loose_hay'), 'sack': FM.flat_mat('sack_cloth', (0.46, 0.39, 0.28), 0.95)}, root, SEED)
  PD2 = 0.03 if M.get('plinth') else 0.0; TY2 = (sp.get('type') or '').lower(); KEEP2 = []
  def wall2(o, c):   # outside face of an outside wall: (world point on the face at u=0, along, outward)
    if o == 'x': so = -1 if c < D / 2 else 1; return Vector((OX, OY + c + so * TE / 2, 0)), Vector((1, 0, 0)), Vector((0, so, 0))
    so = -1 if c < W / 2 else 1; return Vector((OX + c + so * TE / 2, OY, 0)), Vector((0, 1, 0)), Vector((so, 0, 0))
  DR2 = []   # outside doors: (mid on the face (world), outward, width)
  for op, so in E2_DOORS:
    p0, al, ou = wall2(op['orient'], op['c']); DR2.append((p0 + al * op['at'], ou, op['w']))
  # pots on the stack
  if E2_POTS: F2.pots([Vector(q) for q in E2_POTS], h=0.42)
  # threshold: a stone sill in the opening (between the jambs, clear of the leaf) and a step worn hollow outside it
  if FM.on('FORM_DOOR'):
    A2 = FM.Acc(); ST2 = scan('rock_face_03', name='threshold_stone')
    for (op, so), (mid, ou, w_) in zip(E2_DOORS, DR2):
      o, c = op['orient'], op['c']; face = c + so * TE / 2; dep = min(0.14, TE - 0.1); l, r_ = op['at'] - w_ / 2 + 0.047, op['at'] + w_ / 2 - 0.047
      if o == 'x': box('f0_threshold', l, min(face, face - so * dep), 0.002, r_, max(face, face - so * dep), 0.032, ST2)
      else: box('f0_threshold', min(face, face - so * dep), l, 0.002, max(face, face - so * dep), r_, 0.032, ST2)
      F2.slab(A2, mid + ou * (PD2 + 0.4), ou, 0.62, min(w_ + 0.3, 1.6), 0.07, dish=0.022, top=0.035, seed=SEED + 11 + len(KEEP2)); KEEP2.append((mid + ou * 0.5, max(0.6, w_ / 2 + 0.3)))
    A2.done(_fobj2, 'door_steps', F2.M['stone'], root)
  # rafter tails under the thatch eaves (the two long walls)
  if FM.on('FORM_EAVES') and THATCH and bpy.data.objects.get('roof'):
    runs2 = []
    for c_ in (TE / 2, (D if along_x else W) - TE / 2):
      p0, al, ou = wall2('x' if along_x else 'y', c_); n_ = max(2, int((L_ - 0.7) / 0.6))
      runs2 += [(p0 + al * (0.35 + (L_ - 0.7) * i / n_) + ou * 0.045, ou) for i in range(n_ + 1)]
    print('FORM rafters', F2.rafters(bpy.data.objects['roof'], runs2, r=0.06, name='rafter_tails'))
  # things standing about, by who lives here
  if FM.on('FORM_CLUTTER'):
    if 'stable' in TY2: kit2 = ['hay', 'trough', 'block']
    elif 'byre' in TY2 or 'farm' in TY2: kit2 = ['woodpile', 'trough', 'block', 'jar']
    elif 'trader' in TY2 or 'store' in TY2 or 'granary' in TY2: kit2 = ['sacks', 'jar', 'jar', 'bench']
    elif 'watch' in TY2: kit2 = ['woodpile', 'jar', 'bench']
    elif 'shrine' in TY2: kit2 = ['jar']
    elif 'potter' in TY2: kit2 = ['jar', 'jar', 'jar', 'bench']
    elif 'smith' in TY2 or 'bake' in TY2 or 'workshop' in TY2: kit2 = ['woodpile', 'block', 'trough']
    else: kit2 = ['bench', 'woodpile', 'jar', 'block']
    SZ2 = {'bench': (1.75, 0.38), 'woodpile': (1.5, 0.36), 'jar': (0.5, 0.3), 'trough': (1.5, 0.45), 'hay': (1.9, 0.66), 'sacks': (2.2, 0.36), 'block': (0.5, 1.3)}
    walls2 = [('x', TE / 2, W), ('y', TE / 2, D), ('y', W - TE / 2, D)]   # front first, then the two ends
    used2 = {}
    def free2(o, c, a_, b_, Lw):
      if a_ < 0.45 or b_ > Lw - 0.45: return False
      for op in P['opens']:
        if op['floor'] == 0 and op['orient'] == o and abs(op['c'] - c) < 1e-6 and op['sill'] < 0.3 and not (b_ < op['at'] - op['w'] / 2 - 0.45 or a_ > op['at'] + op['w'] / 2 + 0.45): return False
      if o == 'x' and c < D / 2 and PATH_X and not (b_ < PATH_X[0] - 0.3 or a_ > PATH_X[1] + 0.3): return False
      return all(b_ < u0 - 0.25 or a_ > u1 + 0.25 for u0, u1 in used2.get((o, c), []))
    for k2 in kit2:
      ln, dist = SZ2[k2]; done2 = False
      for o, c, Lw in walls2:
        if k2 == 'block': ln = 0.5
        cands = [0.45 + 0.05 * i for i in range(int((Lw - 0.9 - ln) / 0.05) + 1)]
        fd_ = next((op['at'] for op in P['opens'] if op['kind'] == 'front_door' and op['orient'] == o and abs(op['c'] - c) < 1e-6), Lw / 2)
        cands.sort(key=lambda a_: abs(a_ + ln / 2 - fd_))   # close to the door, where things are used
        for a_ in cands:
          if not free2(o, c, a_, a_ + ln, Lw): continue
          used2.setdefault((o, c), []).append((a_, a_ + ln)); p0, al, ou = wall2(o, c); cen = p0 + al * (a_ + ln / 2) + ou * (PD2 + dist); done2 = True
          if k2 == 'bench': F2.bench(cen, al)
          elif k2 == 'woodpile': F2.woodpile(cen, al, length=1.3, rows=5)
          elif k2 == 'jar': F2.jar(cen, name='storage_jar_%d' % len(KEEP2), z0=-0.03)   # below the soil skirt's lowest flat (-0.02), so the jar foot is never coplanar with it
          elif k2 == 'trough': F2.trough(cen, al)
          elif k2 == 'hay': F2.hay(cen, al)
          elif k2 == 'sacks': F2.sacks(cen, al, n=4)
          elif k2 == 'block': F2.block(cen)
          KEEP2.append((cen, ln / 2 + 0.2)); break
        if done2: break
      print('FORM_E2 clutter', k2, done2)
  # ground: soil banked against the footing, trodden flat at the doors and the path, grass at its rim
  if FM.on('FORM_GROUND'):
    smp2 = FM.rect_samples(W / 2 + PD2, D / 2 + PD2, step=0.12, rc=0.02)
    def fl2(p):
      v = 0.0
      for mid, ou, w_ in DR2:
        d_ = p - mid; al_ = abs(d_.dot(Vector((-ou.y, ou.x, 0)))); out_ = d_.dot(ou)
        if -0.2 < out_ < 1.2: v = max(v, math.exp(-(max(0.0, al_ - w_ / 2) / 0.3) ** 2))
      if PATH_X and p.y < OY + 0.5 and PATH_X[0] - 0.2 < p.x - OX < PATH_X[1] + 0.2: v = 1.0
      return v
    W2 = F2.skirt(smp2, width=(0.6, 0.95), bank=0.055, drip=K.get('eave', 0.4) + 0.05, flatten=fl2, name='ground_skirt', inner=-0.008, tread=0.006)
    def av2(q):
      if fl2(q) > 0.3: return True
      return any((q - c_).length < r_ for c_, r_ in KEEP2)
    F2.tufts(F2.rim_spots(smp2, W2, av2))
uses = sorted({u for sl in P['slots'] for u in sl['uses']} | {'open', 'enter', 'close', 'lock'} | ({'climb'} if P['stairs'] else set()) | ({'switch'} if K.get('light') == 'electric' else set()) | {'look_out'})
contents = [{'id': 'slot_%d' % i, 'kind': 'item', 'name': sl['kind'].replace('_', ' '), 'uses': sl['uses'], 'room': sl['room']} for i, sl in enumerate(P['slots'])]
root['tw'] = json.dumps({'kind': 'building', 'bedded_m': 0.26, 'era': sp.get('era'), 'type': sp.get('type'), 'id': BID, 'enterable': True, 'front_az': -math.pi / 2,   # bedded_m: foundations (slab, plinth) go 0.25 m into the ground
                         'storeys': N, 'storey_h': H, 'wall_ext_m': TE, 'daylight_min': sp.get('daylight_min'), 'site': sp.get('site'), 'footprint_m': [W, D], 'headroom_min': sp.get('headroom', 2.1), 'rooms': len(P['rooms']),
                         'uses': [{'use': u} for u in uses], 'contents': contents, 'materials': sorted({m.get('src', m.name) for m in MATS.values()}),
                         'unplaced': P['unplaced'], 'sources': 'Poly Haven CC0 scans; original plans from plan.py (no copied buildings)'})
for o in sc.objects: o.select_set(True)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
# bmesh colour layers come out with NO active colour attribute; export_vertex_color='ACTIVE' then writes a white COLOR_0
# and our weathering as COLOR_1, which every importer ignores (13 Dec: all building weathering was invisible since 12 Dec)
for _o in bpy.data.objects:
  if _o.type == 'MESH' and len(_o.data.color_attributes) and not _o.data.color_attributes.active_color:
    _ca = _o.data.color_attributes; _ca.active_color = _ca.get('Col') or _ca[0]; _ca.render_color_index = _ca.active_color_index
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
json.dump(P, open(OUT.replace('.glb', '.plan.json'), 'w'), indent=1)
sys.path.insert(0, os.path.join(HERE, '..', 'qa'))
try:
  import low_spec; print('LOW_SPEC', low_spec.fix(OUT))
except Exception as e: print('LOW_SPEC_FAIL', repr(e)[:100])
print('HOUSE_DONE', OUT, json.dumps({'rooms': len(P['rooms']), 'opens': len(P['opens']), 'stairs': len(P['stairs']), 'slots': len(P['slots']), 'groups': len(GROUPS)}))
