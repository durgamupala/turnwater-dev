# Indoor photo-bar shot for household items (opt-in; the outdoor prop_shot is unchanged). Household things are
# photographed where they live: on a floor against a wall, or on a table, lit by daylight through a window. The room is
# REAL geometry with scanned materials (Poly Haven CC0), so contact shadows, bounce light and occlusion are physical,
# not a shadow catcher over an HDRI floor at infinity (tested 11 Dec: HDRI interiors + ground patch put a fridge on a
# bed and floors at the wrong scale).
#   blender -b -P room_shot.py -- ITEM_bl.glb OUT.png [RES]
# env: ROOM=modern|hut (hut = era I: daub walls, earth floor, low door light), PLACE=floor|table|wall (wall = back
#      against the wall, for things with a front), VIEW_AZ (deg from the item's front, default 32), CAM_H (eye height),
#      FILL (frame share of the item, default 0.55), SAMPLES (default 160), HDRI (outdoor light through the window),
#      UPMASK=1 (writes OUT.up.png: subject tops red / other surfaces green, for qa/colour_gate.py top_check), CAMERA_POST.
import bpy, bmesh, sys, os, math, json, random, urllib.request
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; G, OUT = A[0], A[1]; RES = int(A[2]) if len(A) > 2 else 640
ROOM = os.environ.get('ROOM', 'modern'); PLACE = os.environ.get('PLACE', 'floor'); UA = {'User-Agent': 'tidewright-pipeline'}
CACHE = os.environ.get('SCAN_CACHE', '/tmp/scan_cache'); rnd = random.Random(int(os.environ.get('SEED', '3')))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)   # logs CYCLES_DEVICE (12 Dec: the old loop fell back to CPU on the pods)
sc.cycles.samples = int(os.environ.get('SAMPLES', '160')); sc.cycles.use_denoising = os.environ.get('DENOISE', '1') == '1'; sc.render.resolution_x = sc.render.resolution_y = RES
sc.cycles.max_bounces = 12; sc.cycles.diffuse_bounces = 5; sc.cycles.transmission_bounces = 12   # glass + liquid need ~6 transmission hops
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
def api(p): return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/' + p, headers=UA), timeout=60).read())
def get(u, p):
  if not os.path.exists(p):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
  return p
def scan_mat(name, asset, res='2k', tint=None, spec=0.3, sat=None):
  f = api('files/' + asset); dims = api('info/' + asset).get('dimensions') or [2000, 2000]
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; m['tile'] = float(dims[0]) / 1000
  for key, sock in (('Diffuse', 'Base Color'), ('Rough', 'Roughness'), ('nor_gl', 'Normal')):
    if key not in f: continue
    r_ = res if res in f[key] else sorted(f[key])[0]; p = get(f[key][r_]['jpg']['url'], os.path.join(CACHE, asset, '%s_%s.jpg' % (key, r_)))
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p)
    if key == 'Diffuse':
      if tint:
        mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[2].default_value = (*tint, 1)
        nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(mx.outputs[0], bs.inputs['Base Color'])
      else: nt.links.new(t.outputs[0], bs.inputs['Base Color'])
    elif key == 'Rough': t.image.colorspace_settings.name = 'Non-Color'; nt.links.new(t.outputs[0], bs.inputs['Roughness'])
    else:
      t.image.colorspace_settings.name = 'Non-Color'; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
  bs.inputs['Specular IOR Level'].default_value = spec
  if sat is not None:   # room only (never exported): hue/sat node is fine here
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; src = bs.inputs['Base Color'].links[0].from_socket
    nt.links.new(src, hs.inputs['Color']); nt.links.new(hs.outputs[0], bs.inputs['Base Color'])
  return m
def slab(name, lo, hi, mat, uvaxes=None):
  """axis-aligned box lo..hi with metre UVs / tile (box projection)"""
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); lo, hi = Vector(lo), Vector(hi)
  for v in bm.verts: v.co = Vector([lo[i] + (v.co[i] + 0.5) * (hi[i] - lo[i]) for i in range(3)])
  uvl = bm.loops.layers.uv.new('UVMap'); tile = mat.get('tile', 1.0); bm.normal_update()
  for f in bm.faces:
    a = max(range(3), key=lambda i: abs(f.normal[i])); ax = [i for i in range(3) if i != a]
    for l in f.loops: l[uvl].uv = (l.vert.co[ax[0]] / tile, l.vert.co[ax[1]] / tile)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); o['tw_aux'] = 1
  return o

# ---- the item
def drop_bake_colours(objs):   # Poly Haven COLOR_0 is often a bake mask (CoffeeTable_01, Television_01): the importer multiplies
  # it into base colour and the scan renders near black. Set PS_DROP_VCOL=1 for those control shots only (buildings bake daub weathering into COLOR_0).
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
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=G); obs = list(set(bpy.data.objects) - before)
if os.environ.get('PS_DROP_VCOL') == '1': drop_bake_colours(obs)   # Poly Haven controls only: buildings bake weathering into vertex colour
# clear glass (watch crystal, compass/clock glass, windows) must not cast a solid shadow: without caustics Cycles blocks
# the light through it and everything under the glass went black (devices 11 Dec: compass card read as a hole)
for o_ in obs:
  if o_.type == 'MESH' and any(sl.material and sl.material.use_nodes and any(n_.type == 'BSDF_PRINCIPLED' and n_.inputs['Transmission Weight'].default_value > 0.5 for n_ in sl.material.node_tree.nodes) for sl in o_.material_slots):
    o_.visible_shadow = False
for o in list(obs):
  if o.type == 'MESH' and '_LOD' in o.name and not o.name.endswith('_LOD0'): bpy.data.objects.remove(o); obs.remove(o)
ITEM_KINDS = ('household', 'device', 'tool')   # devices/ (electronics + tools) shares this shot
root = next((o for o in obs if isinstance(o.get('tw'), str) and not json.loads(o['tw']).get('content') and json.loads(o['tw']).get('kind') in ITEM_KINDS), None)
meta = json.loads(root['tw']) if root else {}
bpy.context.view_layer.update()
ms = [o for o in obs if o.type == 'MESH']
pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); dims = hi - lo
if os.environ.get('FRAME_SKIP'):   # 16 Dec: thin trailing parts (a kettle lead running back to the socket) must not set the framing
  import re as _re; _fp = [o.matrix_world @ v.co for o in ms if not _re.search(os.environ['FRAME_SKIP'], o.name) for v in o.data.vertices]
  for i in (0, 1): lo[i] = min(p[i] for p in _fp); hi[i] = max(p[i] for p in _fp)   # placement + aim follow the framed parts (z rest keeps every part)
  dims = Vector([max(p[i] for p in _fp) - min(p[i] for p in _fp) for i in range(3)])
# USE_STATE=on: lights switched on (emitter glows + a lamp of the node's lumen/kelvin); USE_STATE=open: hinged parts
# turned to their open angle. Shows an item being used in the same shot.
US = os.environ.get('USE_STATE', '')
for o in obs:
  t_ = json.loads(o['tw']) if isinstance(o.get('tw'), str) else {}
  if US == 'open' and t_.get('use') == 'open' and t_.get('joint') == 'hinge' and '_c_' not in o.name and not any(o.name.endswith('_' + k_) for k_ in os.environ.get('OPEN_SKIP', '').split(',') if k_):   # contents keep their own state; OPEN_SKIP=seat keeps named parts shut (toilet: lid up, seat down)
    o.rotation_mode = 'XYZ'; ax = t_.get('axis', [0, 0, 1]); a_ = math.radians(t_.get('open_deg', 90)) * 0.85
    o.rotation_euler = (ax[0] * a_, ax[1] * a_, ax[2] * a_)
  if US == 'on' and t_.get('use') == 'light':
    em = next((m for m in obs if m.type == 'MESH' and m.name.startswith(t_.get('emitter', '#'))), None)
    if em:
      for sl in em.material_slots:
        if sl.material and sl.material.use_nodes:
          for n_ in sl.material.node_tree.nodes:
            if n_.type == 'BSDF_PRINCIPLED':   # screens/lit dials carry their picture in Emission Color and their own strength (devices/)
              n_.inputs['Emission Strength'].default_value = float(t_.get('emit_strength', 25.0))
              if not n_.inputs['Emission Color'].links: n_.inputs['Emission Color'].default_value = (1.0, 0.78, 0.5, 1)
    for gm in [m for m in obs if m.type == 'MESH' and any(m.name.startswith(g_) for g_ in t_.get('glow', []))]:   # thin fabric/paper shades: light passes through
      for sl in gm.material_slots:
        mt = sl.material
        if not mt or not mt.use_nodes or mt.get('_glow'): continue
        nt = mt.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = float(t_.get('glow_transmit', 0.3))
        bc = bs.inputs['Base Color']
        if bc.links: nt.links.new(bc.links[0].from_socket, tr.inputs['Color'])
        else: tr.inputs['Color'].default_value = bc.default_value
        nt.links.new(bs.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface']); mt['_glow'] = 1
    L_ = bpy.data.objects.new('use_light', bpy.data.lights.new('use_light', 'POINT')); sc.collection.objects.link(L_)
    L_.data.energy = t_.get('lumen', 800) / 683 * 4 * math.pi / 0.15 * 0.08; L_.data.color = (1.0, 0.72, 0.45) if t_.get('kelvin', 2700) < 3500 else (1, 0.95, 0.9)
    L_.data.shadow_soft_size = 0.03; L_.location = o.matrix_world.translation
for o in obs:   # running water shows only when switched on (glTF drops hide_render)
  if o.type == 'MESH' and '_stream' in o.name and US != 'on': o.hide_render = True
bpy.context.view_layer.update()
front = meta.get('front')   # [x, y] direction the item's front faces (fridge: [0,-1]); camera stands on that side
_fill_place = PLACE   # framing follows the listed place: a floor item turned to face out from the wall is still photographed with floor margins (hh11b: armchair cropped at 0.72 while its control got 0.55)
if PLACE == 'floor' and front: PLACE = 'wall'

# ---- the room. Item at the origin, its front toward -y. Back wall behind it, window in the left wall.
# close-up shots (small things, camera ~0.3 m) need more texels under the subject: 2k oak/soil read soft next to a sharp
# subject (devices 11 Dec: watch/spanner x1.8-2.4, bow x4.1 on the hut floor). Small subject -> 8k scans for what it sits on.
SMALL = max(dims.x, dims.y, dims.z) < 0.4; NEAR_RES = os.environ.get('NEAR_RES', '8k' if SMALL else '4k')
if ROOM == 'hut':
  floor_m = scan_mat('earth floor', os.environ.get('FLOOR', 'dirt_floor'), os.environ.get('FLOOR_RES', NEAR_RES if PLACE != 'table' else '4k'), tint=(0.62, 0.58, 0.54), sat=float(os.environ.get('HUT_SAT', '0.38')))   # 2k read soft next to sharp props (paste focus x1.6-4.1 on era I tools)
  wall_m = scan_mat('daub wall', os.environ.get('WALL', 'clay_plaster'), tint=(0.8, 0.78, 0.76), sat=float(os.environ.get('HUT_SAT', '0.38')) * 0.75)   # 13 Dec devices thread: hut frames saturation z +2..+4.9 (orange daub + ember light), real controls failed too
  H_room = 2.2
else:
  floor_m = scan_mat('floor oak', os.environ.get('FLOOR', 'large_grey_tiles' if ROOM == 'bath' else 'herringbone_parquet'), os.environ.get('FLOOR_RES', '4k'), sat=float(os.environ.get('FLOOR_SAT', '0.5')))   # hh6: chair/table/bowl failed only on image saturation z +1.6..+2.9 (orange floor)   # hh4: subject x1.4-1.7 sharper than the 2k floor beside it
  wall_m = scan_mat('wall paint', os.environ.get('WALL', 'white_plaster_02'), tint=tuple(float(v) for v in os.environ.get('WALL_TINT', '0.95,0.94,0.92').split(',')))   # painted_plaster_wall read pink-purple (hh1)
  # painted wall: flat emulsion colour over the plaster's relief only (hh2: the plaster scan's stains read as a grungy
  # derelict room beside real home photos, which have clean bright walls)
  _bs = wall_m.node_tree.nodes['Principled BSDF']
  for _l in list(_bs.inputs['Base Color'].links): wall_m.node_tree.links.remove(_l)
  _bs.inputs['Base Color'].default_value = (0.80, 0.78, 0.74, 1); _bs.inputs['Roughness'].default_value = 0.85
  for _l in list(_bs.inputs['Roughness'].links): wall_m.node_tree.links.remove(_l)
  for _n in wall_m.node_tree.nodes:
    if _n.type == 'NORMAL_MAP': _n.inputs['Strength'].default_value = 0.35
  skirt_m = scan_mat('skirting painted', 'white_plaster_02', '1k')
  H_room = 2.6
z0 = lo.z
table_top = 0.0
if PLACE == 'table' and not os.environ.get('SUPPORT_GLB'):   # a plain oak table (0.75 m) under the item
  tm = scan_mat('table oak', os.environ.get('TABLE', 'oak_veneer_01' if ROOM != 'hut' else 'rough_wood'), NEAR_RES, sat=float(os.environ.get('TABLE_SAT', '0.75')))   # 13 Dec devices (0pmsp1): real controls on the oak table scored saturation z +1.4..+1.9; 0.75 passes pliers + control, realness unchanged
  TW, TD, TH = max(1.2, dims.x * 3), max(0.7, dims.y * 2.2), 0.75 if ROOM != 'hut' else 0.5
  slab('table_top', (-TW / 2, -TD / 2 + 0.22, TH - 0.035), (TW / 2, TD / 2 + 0.22, TH), tm)
  for sx in (-1, 1):
    for sy in (-1, 1): slab('table_leg', (sx * (TW / 2 - 0.08) - 0.03, sy * (TD / 2 - 0.08) + 0.22 - 0.03, 0), (sx * (TW / 2 - 0.08) + 0.03, sy * (TD / 2 - 0.08) + 0.22 + 0.03, TH - 0.035), tm)
  table_top = TH
SUP = os.environ.get('SUPPORT_GLB', '') or (os.path.join(os.path.dirname(os.path.abspath(G)), os.environ['SUPPORT_ITEM'] + '_bl.glb') if os.environ.get('SUPPORT_ITEM') else '')   # SUPPORT_ITEM=tv_unit: that item's glb next to this one (run.sh final/); 16 Dec (owner: TV "shoot it on a real unit"): stand the item on another built item (tv on tv_unit)
if SUP and os.path.exists(SUP):
  _b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=SUP); _sup = list(set(bpy.data.objects) - _b4)
  for o_ in list(_sup):
    if o_.type == 'MESH' and '_LOD' in o_.name and not o_.name.endswith('_LOD0'): bpy.data.objects.remove(o_); _sup.remove(o_)
  _drop = set()   # the unit's own stock (a stand-in tv, remotes) would collide with the item
  for o_ in _sup:
    if o_.type != 'MESH' and isinstance(o_.get('tw'), str) and json.loads(o_['tw']).get('content'): _drop |= {o_.name} | {c_.name for c_ in o_.children_recursive}
  _sup = [o_ for o_ in _sup if o_.name not in _drop]
  for nm_ in _drop: bpy.data.objects.remove(bpy.data.objects[nm_])
  bpy.context.view_layer.update()
  _sp = [o_.matrix_world @ v.co for o_ in _sup if o_.type == 'MESH' for v in o_.data.vertices]
  slo = Vector([min(q[i] for q in _sp) for i in range(3)]); shi = Vector([max(q[i] for q in _sp) for i in range(3)])
  for o_ in _sup:
    if o_.parent is None: o_.location += Vector((-(slo.x + shi.x) / 2, -(slo.y + shi.y) / 2 + float(os.environ.get('SUPPORT_DY', '0')), -slo.z))
  table_top = shi.z - slo.z; PLACE = 'table'; SUP_D = shi.y - slo.y
if meta.get('mount') == 'wall': table_top = float(meta.get('hang_h', 1.5)) + lo.z; PLACE = 'wall'   # hung: hook at its hang height, back on the wall
back = hi.y - (lo.y + hi.y) / 2 + (0.02 if PLACE == 'wall' else 0.75 if PLACE == 'table' else 0.45)
if SUP and os.path.exists(SUP): back = SUP_D / 2 + float(os.environ.get('SUPPORT_DY', '0')) + 0.03   # unit stands against the wall
# move the item: bottom centre to (0, 0, table_top)
off = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, table_top - lo.z))
for o in obs:
  if o.parent is None: o.location += off
RW = 4.4; left = -max(1.6, dims.x / 2 + 1.2)
slab('floor', (-RW, -RW, -0.05), (RW, back + 0.2, 0.0), floor_m)
slab('back_wall', (-RW, back, 0), (RW, back + 0.15, H_room), wall_m)
# left wall with a window opening (sill 0.9 m modern / small 0.6 m door-like opening in the hut)
WX0, WX1 = (-1.3, -0.1) if ROOM != 'hut' else (-1.0, -0.1); WZ0, WZ1 = (0.9, 2.2) if ROOM != 'hut' else (0.0, 1.6)
for (a, b) in (((left - 0.15, -RW, 0), (left, WX0, H_room)), ((left - 0.15, WX1, 0), (left, back + 0.15, H_room)), ((left - 0.15, WX0, 0), (left, WX1, WZ0)), ((left - 0.15, WX0, WZ1), (left, WX1, H_room))):
  if b[2] - a[2] > 0.01 and b[1] - a[1] > 0.01: slab('left_wall', a, b, wall_m)
slab('right_wall', (RW - 0.15 if False else 2.6, -RW, 0), (2.75, back + 0.15, H_room), wall_m)
slab('ceiling', (-RW, -RW, H_room), (RW, back + 0.15, H_room + 0.1), wall_m if ROOM == 'hut' else skirt_m)
if ROOM != 'hut':
  slab('skirting', (-RW, back - 0.015, 0), (2.6, back, 0.09), skirt_m)
  for o_ in [o for o in bpy.data.objects if o.name.startswith('left_wall')]: pass
  # window frame (painted wood) + glass-free opening so the HDRI is seen through it
  for (a, b) in (((left - 0.15, WX0 - 0.06, WZ0 - 0.06), (left + 0.02, WX0, WZ1 + 0.06)), ((left - 0.15, WX1, WZ0 - 0.06), (left + 0.02, WX1 + 0.06, WZ1 + 0.06)),
                 ((left - 0.15, WX0, WZ0 - 0.06), (left + 0.06, WX1, WZ0)), ((left - 0.15, WX0, WZ1), (left + 0.02, WX1, WZ1 + 0.06))):
    slab('window_frame', a, b, skirt_m)
if ROOM == 'bath' and float(os.environ.get('BATH_TILE_H', '1.25')) > 0:   # 13 Dec CPU precheck: bare painted walls read as a render (bath tub -6.0); real bathrooms are tiled to shoulder height
  tz = float(os.environ.get('BATH_TILE_H', '1.25')); tm_ = scan_mat('wall tiles glazed', os.environ.get('BATH_TILE', 'long_white_tiles'), '2k')
  slab('wall_tiles', (-RW, back - 0.012, 0.09), (2.6, back, tz), tm_)
  for (a, b) in (((left, -RW, 0.09), (left + 0.012, WX0, tz)), ((left, WX1, 0.09), (left + 0.012, back, tz)), ((left, WX0, 0.09), (left + 0.012, WX1, min(tz, WZ0)))):
    if b[2] - a[2] > 0.01: slab('wall_tiles_l', a, b, tm_)
if ROOM == 'hut' and os.environ.get('HUT_DRESS', '1') == '1':   # 13 Dec CPU precheck: a real scanned stump read -7.6 in the bare daub box; real hut interiors show the timber frame
  pm_ = scan_mat('hut post bark', 'bark_brown_01', '2k', sat=0.45, tint=(0.85, 0.83, 0.82))
  def post(name, p0, p1, r):
    bm = bmesh.new(); d = Vector(p1) - Vector(p0); q = d.to_track_quat('Z', 'Y'); n = 24; L_ = d.length; rows = []
    for j in range(9):
      z = L_ * j / 8; rr = r * (1 + 0.06 * math.sin(j * 1.7 + r * 40)); rows.append([bm.verts.new(Vector(p0) + q @ Vector((math.cos(2 * math.pi * k / n) * rr, math.sin(2 * math.pi * k / n) * rr, z))) for k in range(n)])
    uvl = bm.loops.layers.uv.new('UVMap'); tile = pm_.get('tile', 1.0)
    for j in range(8):
      for k in range(n):
        f = bm.faces.new((rows[j][k], rows[j][(k + 1) % n], rows[j + 1][(k + 1) % n], rows[j + 1][k]))
        for l, (jj, kk) in zip(f.loops, ((j, k), (j, k + 1), (j + 1, k + 1), (j + 1, k))): l[uvl].uv = (kk / n * 2 * math.pi * r / tile, L_ * jj / 8 / tile)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(pm_); o['tw_aux'] = 1
    for p_ in me.polygons: p_.use_smooth = True
  for x_ in (-1.25, 1.35): post('hut_post', (x_, back - 0.06, 0.0), (x_ + 0.03, back - 0.06, H_room), 0.07)
  post('hut_post_l', (left + 0.06, back - 1.9, 0.0), (left + 0.06, back - 1.92, H_room), 0.065)
  post('hut_plate', (-RW, back - 0.08, H_room - 0.35), (2.6, back - 0.08, H_room - 0.33), 0.06)
# 14 Dec CPU precheck: modern items in a bare box read as renders (meeting table -8.6, cupboard -8.4, detail z -1.4..-1.9);
# real home photos show a lived-in room. ROOM_DRESS=1 (opt-in: tested 14 Dec, meeting table -8.6 -> -8.8, cupboard -8.4 -> -8.6, no gain; modern only) hangs our own framed picture on the back wall
# and stands our potted plant in a back corner, both clear of the subject, from DRESS_DIR (built wall_picture/potted_plant
# glbs). Controls are shot in the same dressed room, so the bar stays fair. The UPMASK pass renders the subject only.
DRESS_DIR = os.environ.get('DRESS_DIR', '')
if ROOM == 'modern' and DRESS_DIR and os.environ.get('ROOM_DRESS', '0') == '1' and not any(k_ in os.path.basename(G) for k_ in ('wall_picture', 'potted_plant')):
  def dress(fn, loc, rz=0.0):
    pth = os.path.join(DRESS_DIR, fn)
    if not os.path.exists(pth): return
    b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=pth); new = list(set(bpy.data.objects) - b4)
    for o_ in list(new):
      if o_.type == 'MESH' and '_LOD' in o_.name and not o_.name.endswith('_LOD0'): bpy.data.objects.remove(o_); new.remove(o_)
    for o_ in new:
      o_['tw_aux'] = 1
      if o_.parent is None: o_.location = Vector(loc); o_.rotation_euler = (0, 0, rz)
  xp = dims.x / 2 + 0.75
  if xp + 0.35 < 2.5: dress('wall_picture_bl.glb', (xp, back, 1.55))
  xl = -(dims.x / 2 + 0.5)
  if xl - 0.2 > left + 0.1: dress('potted_plant_bl.glb', (xl, back - 0.3, 0.0), 0.7)
# behind the camera: closed (a real room); camera sits inside
slab('front_wall', (-RW, -RW - 0.15, 0), (RW, -RW, H_room), wall_m)

# ---- light: daylight HDRI outside (seen through the window) + its sun through the window toward the item
HD = os.environ.get('HDRI', 'kloofendal_48d_partly_cloudy_puresky')
hp = os.path.join(os.environ.get('HDRI_CACHE', '/tmp/hdri'), HD + '_2k.hdr')
if not os.path.exists(hp): get(api('files/' + HD)['hdri']['2k']['hdr']['url'], hp)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hp)
nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = float(os.environ.get('SKY_GAIN', '1.0'))
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = float(os.environ.get('SUN', '1.6' if ROOM != 'hut' else '1.0')); sun.data.angle = math.radians(1.0 if ROOM != 'hut' else 4.0)   # 13 Dec owner: hut light read harsh (hard door beam across the bed): weaker, softer sun in the smoky hut. Local A/B (knapping kit, hide bed): skylight 70 W killed contact shadows (paste 3%), 15 W + sun 1.0 keeps them (9%, 84%); dirt_floor scan has the detail clay_floor_001 lacked (hide bed read x1.6 sharper than the floor)
# sun comes in through the window, falls on the floor short of the item (a patch of sun beside things, as in photos)
win_c = Vector((left, (WX0 + WX1) / 2, (WZ0 + WZ1) / 2)); target = Vector((0.35 if ROOM != 'hut' else 0.0, -0.5, table_top))
d = (target - win_c).normalized(); sun.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
# window portal light (Cycles samples the opening: clean interiors at low sample counts)
pl = bpy.data.objects.new('portal', bpy.data.lights.new('portal', 'AREA')); sc.collection.objects.link(pl); pl.data.shape = 'RECTANGLE'
pl.data.size = WX1 - WX0; pl.data.size_y = WZ1 - WZ0; pl.data.cycles.is_portal = True; pl.location = (left - 0.07, (WX0 + WX1) / 2, (WZ0 + WZ1) / 2); pl.rotation_euler = (0, math.radians(90), 0)
if ROOM != 'hut' and float(os.environ.get('FILL_LIGHT', '1')) > 0:
  # soft fill from behind/above the photographer (ceiling bounce, how home interiors are actually lit and shot):
  # hh2 rooms had black corners and a hard window key vs bright, even real home photos
  fa = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA')); sc.collection.objects.link(fa); fa.data.shape = 'RECTANGLE'
  fa.data.size = 2.0; fa.data.size_y = 1.2; fa.data.energy = 140 * float(os.environ.get('FILL_LIGHT', '1')); fa.data.color = (1.0, 0.96, 0.9)
  fy_ = float(os.environ.get('FILL_Y', '-0.6'))   # hh4 paste gate: a fill right behind the camera flattened contact shadows under every base
  fa.location = (0.6, fy_ if fy_ > -RW + 0.6 else -RW + 0.6, H_room - 0.05); fa.rotation_euler = (0, 0, 0)
if ROOM == 'hut':   # era I: an ember glow low in the room's middle-left (the hearth), warm, weak
  # + daylight from the smoke hole / thatch gaps: a big soft overhead area light, so the door beam is not the only key
  sk = bpy.data.objects.new('smokehole', bpy.data.lights.new('smokehole', 'AREA')); sc.collection.objects.link(sk); sk.data.shape = 'DISK'; sk.data.size = 1.6
  sk.data.energy = float(os.environ.get('HUT_SKY_W', '15')); sk.data.color = (0.95, 0.97, 1.0); sk.location = (0.2, -0.6, H_room - 0.05)
  fl = bpy.data.objects.new('hearth_glow', bpy.data.lights.new('hearth_glow', 'POINT')); sc.collection.objects.link(fl); fl.data.energy = float(os.environ.get('HEARTH_W', '20')); fl.data.color = (1.0, 0.55, 0.25); fl.data.shadow_soft_size = 0.35; fl.location = (-0.9, -1.4, 0.25)

# ---- camera: a person standing (modern) or crouching (hut), three-quarter from the front
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = float(os.environ.get('LENS', '50'))
c = Vector((0, 0, table_top + dims.z / 2)); az = math.radians(float(os.environ.get('VIEW_AZ', '32')))
size = max(dims.x, dims.z, dims.y * 0.8); fov = 2 * math.atan(18 / cam.data.lens)
_fill_def = '0.42' if _fill_place == 'table' else '0.72' if _fill_place == 'wall' else '0.55'
if ROOM == 'hut' and _fill_place == 'floor' and dims.z < 0.35 * max(dims.x, dims.y) and max(dims.x, dims.y) > 1.0: _fill_def = '0.75'   # 13 Dec: long low things in a small hut (beds, hides) are photographed close; at 0.55 the bed sat 5.6 m off, lost in the room
if _fill_place == 'floor' and max(dims.x, dims.y) < 0.75 and dims.z < 0.3 * max(dims.x, dims.y) and 'ELEV' not in os.environ: os.environ['ELEV'] = '50'; _fill_def = '0.7'   # 13 Dec: small flat kits on the floor (knapping pad, tally sticks) are photographed close from above, not as a speck at 0.55
_fill_def = str(float(os.environ.get('FILL', _fill_def)) * float(os.environ.get('FILL_MUL', '1'))); os.environ.pop('FILL', None)   # 14 Dec: FILL_MUL for the 3-view median verdict (v2 = FILL x0.85)
dist = max(float(os.environ.get('MIN_DIST', '0')) or (0.3 if size < 0.4 else 0.6), size / (2 * math.tan(fov / 2)) / float(os.environ.get('FILL', _fill_def)))   # tall things against a wall are photographed filling the frame
camh = float(os.environ.get('CAM_H', '0')) or min(1.55, max(table_top + dims.z * 1.25, c.z + dist * 0.45))
if ROOM == 'hut' and 'CAM_H' not in os.environ: camh = min(camh, 1.1)
if os.environ.get('ELEV'): camh = c.z + dist * math.sin(math.radians(float(os.environ['ELEV'])))   # small flat things (tools, phones) are photographed from above (LESSONS)
flat = math.sqrt(max(0.05, dist * dist - (camh - c.z) ** 2))
cam.location = Vector((math.sin(az) * flat, -math.cos(az) * flat, camh))
_d0 = (c - cam.location).length
cam.location.y = max(cam.location.y, -RW + 0.3); cam.location.x = min(max(cam.location.x, left + 0.3), 2.4)
cam.location.z = min(cam.location.z, H_room - 0.12)   # never above the ceiling (ELEV on a 3 m ard put the hut camera at 4.2 m: frame = roof, spear frame black)
_d = (c - cam.location).length; _fill = float(os.environ.get('FILL', _fill_def))
_lens_fit = 36 * min(_fill, 0.7) * _d / max(size, 1e-3)   # the room walls held the camera closer than the framing wanted: widen the lens instead
if _d < _d0 * 0.98 and _lens_fit < cam.data.lens and 'LENS' not in os.environ: cam.data.lens = max(18.0, _lens_fit); print('ROOM_SHOT lens widened to %.0f mm (camera held %.2f m from the subject by the room)' % (cam.data.lens, _d))
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.clip_start = min(0.1, 0.02 * (c - cam.location).length); cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (c - cam.location).length; cam.data.dof.aperture_fstop = float(os.environ.get('FSTOP', '5.6'))

# ---- meter + render + camera post (same camera model as prop_shot)
METER = float(os.environ.get('METER', '0.48' if ROOM != 'hut' else '0.4'))   # hh1: real home photos are bright (fridge luma z -1.6 at 0.42)
if US == 'on': sc.world.node_tree.nodes['Background'].inputs[1].default_value *= 0.08; sun.data.energy *= 0.05; METER = min(METER, 0.3)   # dusk: the lamp is the light
rx = sc.render.resolution_x; smp = sc.cycles.samples
sc.render.resolution_percentage = 25; sc.cycles.samples = 24; tmp_ = OUT + '.meter.png'; lum = 0
for _ in range(4):
  sc.render.filepath = tmp_; bpy.ops.render.render(write_still=True)
  im_ = bpy.data.images.load(tmp_); px_ = np.array(im_.pixels[:], np.float32).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im_)
  _l = px_ @ np.array([0.2126, 0.7152, 0.0722]); _n = int(round(math.sqrt(_l.size))); _l2 = _l.reshape(_n, -1); _q = _n // 4
  _cw = float(os.environ.get('METER_CENTRE', '0.6'))   # 13 Dec CPU prechecks: centre_luma z -2.5..-2.9 on items AND real controls in every room: expose for the subject (centre half), not the whole frame
  lum = float((1 - _cw) * _l.mean() + _cw * _l2[_q:_n - _q, _q:_n - _q].mean()); step = max(-2.0, min(2.0, 1.6 * math.log2(METER / max(lum, 1e-3))))
  if abs(step) < 0.08: break
  sc.view_settings.exposure += step
print('METER', round(lum, 3), 'exposure', round(sc.view_settings.exposure, 2))
try: os.remove(tmp_)
except OSError: pass
sc.render.resolution_percentage = 100; sc.cycles.samples = smp
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
json.dump({'surface': 'hard', 'room': ROOM, 'place': PLACE, 'size_m': [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)]}, open(OUT + '.meta.json', 'w'))   # paste_gate: floors/tables are hard surfaces, a clean base line is right there
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
if float(os.environ.get('CAMERA_POST', '1')) > 0:
  import camera_post
  im_ = bpy.data.images.load(OUT); w_, h_ = im_.size; a_ = np.array(im_.pixels[:], np.float32).reshape(h_, w_, 4)
  awb = float(os.environ.get('AWB', '0.6'))   # camera auto white balance (partial grey world): hh3 hut shots of the REAL bowl scan were saturation z +3.1 vs photos (warm room cast)
  if awb > 0:
    m_ = a_[..., :3].reshape(-1, 3).mean(0); a_[..., :3] *= ((m_.mean() / np.maximum(m_, 1e-4)) ** awb)[None, None, :]; a_[..., :3] = np.clip(a_[..., :3], 0, 1)
  warm = float(os.environ.get('WARM', '0.06'))   # camera 'daylight/auto' WB keeps homes a little warm; grey-world alone left walls blue-grey (hh8b)
  if warm: a_[..., 0] *= 1 + warm; a_[..., 2] *= 1 - warm; a_[..., :3] = np.clip(a_[..., :3], 0, 1)
  a_[..., :3] = camera_post.apply(a_[::-1, :, :3], float(os.environ.get('CAMERA_POST', '1')))[::-1]
  im_.pixels[:] = a_.ravel(); im_.filepath_raw = OUT; im_.file_format = 'PNG'; im_.save()
if os.environ.get('UPMASK') == '1':   # same mask as qa/prop_shot.py: subject up-facing (red) vs other surfaces (green)
  mm = bpy.data.materials.new('tw_upmask'); mm.use_nodes = True; t_ = mm.node_tree; t_.nodes.clear()
  geo = t_.nodes.new('ShaderNodeNewGeometry'); sep = t_.nodes.new('ShaderNodeSeparateXYZ'); t_.links.new(geo.outputs['True Normal'], sep.inputs[0])
  gt = t_.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.6; t_.links.new(sep.outputs['Z'], gt.inputs[0])
  inv = t_.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; t_.links.new(gt.outputs[0], inv.inputs[1])
  cc = t_.nodes.new('ShaderNodeCombineColor'); t_.links.new(gt.outputs[0], cc.inputs[0]); t_.links.new(inv.outputs[0], cc.inputs[1])
  em = t_.nodes.new('ShaderNodeEmission'); t_.links.new(cc.outputs[0], em.inputs[0]); oo = t_.nodes.new('ShaderNodeOutputMaterial'); t_.links.new(em.outputs[0], oo.inputs[0])
  for o in bpy.data.objects:
    if o.type == 'MESH' and o not in ms: o.hide_render = True
  for o in ms:
    for k in range(len(o.material_slots)): o.material_slots[k].material = mm
  w0 = bpy.data.worlds.new('tw_black'); w0.use_nodes = True; w0.node_tree.nodes['Background'].inputs[1].default_value = 0; sc.world = w0
  for o in bpy.data.objects:
    if o.type == 'LIGHT': o.hide_render = True
  sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.cycles.samples = 4
  sc.render.filepath = OUT + '.up.png'; bpy.ops.render.render(write_still=True); print('UPMASK', OUT + '.up.png')
print('ROOM_SHOT_DONE', json.dumps({'room': ROOM, 'place': PLACE, 'cam_h': round(camh, 2), 'dist': round(dist, 2)}))
