# Highward district composer: lays out built, gated Highward items (district islands with their towers, sky plazas,
# glass bridges, sky-tram lines with cabins, skiffs) from a district JSON into one scene, exports it as a glb (game
# layout) and renders views. It places items only: every item keeps its own build, physics and gates.
#   blender -b -P compose.py -- district.json ITEMS_DIR TOWER_GLB HDRI OUT_PREFIX [VIEWS] [SAMPLES]
# ITEMS_DIR/<item>.glb = the item's gated glb (fit/<id>_bl.glb). VIEWS: comma list of wide,bridge,tram (default all).
import bpy, sys, json, math, os
from mathutils import Vector as V, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
L = json.load(open(a[0])); IT, TOWER, HDRI, OUT = a[1], a[2], a[3], a[4]
VIEWS = (a[5] if len(a) > 5 else 'wide,bridge,tram').split(','); SPP = int(a[6]) if len(a) > 6 else 64
HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; ZD = L.get('deck_z', 2000.0)
cache = {}

def bbox(objs):
  mn = V((1e9,) * 3); mx = V((-1e9,) * 3)
  for o in objs:
    if o.type == 'MESH':
      for c in o.bound_box:
        w = o.matrix_world @ V(c); mn = V(map(min, mn, w)); mx = V(map(max, mx, w))
  return mn, mx

def load(path):
  """import once, then linked duplicates (one mesh in memory per item kind), parented to an empty we move"""
  if path not in cache:
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if '_LOD1' in o.name or '_LOD2' in o.name]: new.remove(o); bpy.data.objects.remove(o, do_unlink=True)   # LOD0 only (LODs overlap)
    bpy.context.view_layer.update()
    mn, mx = bbox(new); root = bpy.data.objects.new(os.path.basename(path), None); sc.collection.objects.link(root)
    for o in new:
      if o.parent is None: o.parent = root
    cache[path] = (root, mn, mx, new); root['used'] = 0
  root, mn, mx, objs = cache[path]
  if root['used'] == 0: root['used'] = 1; return root, mn, mx
  r2 = bpy.data.objects.new(root.name + '_i', None); sc.collection.objects.link(r2); mp = {root: r2}
  for o in objs:
    c = o.copy(); sc.collection.objects.link(c); mp[o] = c
  for o in objs: mp[o].parent = mp[o.parent] if o.parent in mp else r2
  return r2, mn, mx

def place(path, x, y, z_bottom, yaw=0.0, centre_on=None):
  r, mn, mx = load(path); c = (mn + mx) / 2 if centre_on is None else centre_on
  R = Matrix.Rotation(math.radians(yaw), 4, 'Z'); r.matrix_world = Matrix.Translation(V((x, y, z_bottom))) @ R @ Matrix.Translation(V((-c.x, -c.y, -mn.z)))
  return r, mn, mx

isl = {}
for d in L['islands']:
  p = os.path.join(IT, d['item'] + '.glb')
  spec = json.load(open(os.path.join(HW, 'specs', d['item'] + '.json')))['fit']
  root, mn, mx = place(p, d['x'], d['y'], 0.0, d.get('yaw', 0))
  bpy.context.view_layer.update()
  # deck height from a ray (the deck is the highest wide surface inside half the radius)
  dg = bpy.context.evaluated_depsgraph_get(); R_ = spec['deck_r']; zs = []
  for k in range(8):
    q = V((d['x'] + 0.55 * R_ * math.cos(k * 0.785 + 0.3), d['y'] + 0.55 * R_ * math.sin(k * 0.785 + 0.3), 5000))
    h = sc.ray_cast(dg, q, V((0, 0, -1)))
    if h[0]: zs.append(h[1].z)
  zt = sorted(zs)[len(zs) // 2]; root.location.z += ZD - zt
  isl[d['key']] = dict(d, R=R_, spec=spec, root=root)
  print('ISLAND', d['key'], d['item'], 'deck', round(zt, 2))
  if d.get('towers') == 'pads' and not os.path.exists(TOWER): print('TOWER_MISSING', TOWER, '(pads left empty: the tower is built by the buildings pipeline on a pod)')
  elif d.get('towers') == 'pads':
    for t in spec['towers']:
      yw = math.radians(d.get('yaw', 0)); tx = d['x'] + t['x'] * math.cos(yw) - t['y'] * math.sin(yw); ty = d['y'] + t['x'] * math.sin(yw) + t['y'] * math.cos(yw)
      place(TOWER, tx, ty, ZD + 0.27, d.get('yaw', 0))   # on its 0.25 m pad
bpy.context.view_layer.update()

def edge(k, toward):
  i = isl[k]; c = V((i['x'], i['y'], ZD)); d_ = (toward - c); d_.z = 0; d_.normalize(); return c + d_ * i['R'], d_

for ka, kb in L.get('bridges', []):
  ca = V((isl[ka]['x'], isl[ka]['y'], ZD)); cb = V((isl[kb]['x'], isl[kb]['y'], ZD))
  ea, d_ = edge(ka, cb); eb, _ = edge(kb, ca); mid = (ea + eb) / 2
  yaw = math.degrees(math.atan2(d_.y, d_.x)); p = os.path.join(IT, 'hw_glass_bridge.glb')
  place(p, mid.x, mid.y, ZD, yaw); print('BRIDGE', ka, kb, 'gap', round((eb - ea).length, 1))

rope_m = bpy.data.materials.new('track_rope_steel'); rope_m.use_nodes = True; b = rope_m.node_tree.nodes['Principled BSDF']   # steel wire rope: glb_audit reads metal from the name
b.inputs['Base Color'].default_value = (0.4, 0.4, 0.39, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.45
def rope(p0, p1, r=0.035):
  bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=(p1 - p0).length, location=(p0 + p1) / 2)
  o = bpy.context.object; o.rotation_euler = (p1 - p0).to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(rope_m); o.name = 'track_rope'; return o

# sky-tram lines (15 Dec): the cabin stops BESIDE the platform, so each dock lies along its line (its long x axis on the
# rope's line, its track line, dock spec track_y from the platform centre, under the rope) and wholly on the deck inside
# the rim; was turned across the line (yaw + 90) and centred 3 m in from the rim, so a 36 m dock hung 15 m out over the
# drop and the cabin met its end wall. A line through both island centres runs into the towers (pads at y +-15, 24 x 18 m),
# so each line is shifted sideways (same shift at both ends, the rope stays straight) to the smallest shift whose two
# docks and cabin lanes find clear deck: rays down over the platform and the lane from the rim inward must land on the
# deck top (not a tree, lamp, planter, pad, other dock or off the deck) and miss the tower footprints (also when the
# tower glb isn't built). The rope height comes from the cabin as built: its grip sits photo.hang_drop below the cabin
# top, so the cabin floor (fit floor_z_m, measured) meets the platform top (dock plat_z). A fixed 6.2 m put the 6.12 m
# cabin's floor 0.68 m above the platform. Known gap: the cabin still crosses the deck's rim balustrade (needs a gate).
TRAM_ID, DOCK_ID = 'hw_skytram_cabin', 'hw_sky_dock'
tS = json.load(open(os.path.join(HW, 'specs', TRAM_ID + '.json'))); dS = json.load(open(os.path.join(HW, 'specs', DOCK_ID + '.json')))['fit']
HANG_DROP = float(tS['photo'].get('hang_drop', 0.6)); DOCK_L = float(dS['plat_l']); DOCK_W = float(dS['plat_w']); TRACK_Y = float(dS.get('track_y', -3.6))
CAB_W = float(tS['fit'].get('bbox_m', [0, 3.1])[1])   # cabin width (spec; built 3.10 m)
RIM_IN = 2.5   # the dock's outer end this far inside the deck edge (balustrade and its footing)

def towers_xy(k):   # tower footprints (world, padded) of island k
  i = isl[k]; yw = math.radians(i.get('yaw', 0)); out = []
  for t in (i['spec'].get('towers') or []) if i.get('towers') == 'pads' else []:
    out.append((i['x'] + t['x'] * math.cos(yw) - t['y'] * math.sin(yw), i['y'] + t['x'] * math.sin(yw) + t['y'] * math.cos(yw), t['w'] / 2 + 1.0, t['d'] / 2 + 1.0, yw))
  return out

def clear_end(k, p_rim, din):
  """the dock + cabin lane laid inward from p_rim (on the line, at the deck edge) along din: free deck? returns (ok, why)"""
  i = isl[k]; ci = V((i['x'], i['y'], 0)); nn = V((-din.y, din.x, 0))   # dock local +x = din, local +y = nn
  # dock frame: track (local y TRACK_Y) on the line; platform local y -W/2..W/2; cabin lane round TRACK_Y
  y0, y1 = min(-DOCK_W / 2, TRACK_Y - CAB_W / 2 - 0.3), max(DOCK_W / 2, TRACK_Y + CAB_W / 2 + 0.3)
  dg = bpy.context.evaluated_depsgraph_get(); x_ = RIM_IN
  while x_ <= RIM_IN + DOCK_L + 1.0:
    y_ = y0
    while y_ <= y1 + 1e-6:
      q = p_rim + din * x_ + nn * (y_ - TRACK_Y); q.z = 0
      if (q - ci).length > i['R'] - 1.0: return False, 'off deck at %.1f m' % x_
      for tx, ty, hw, hd, yw in towers_xy(k):
        lx = (q.x - tx) * math.cos(-yw) - (q.y - ty) * math.sin(-yw); ly = (q.x - tx) * math.sin(-yw) + (q.y - ty) * math.cos(-yw)
        if abs(lx) < hw and abs(ly) < hd: return False, 'tower footprint at %.1f m' % x_
      h = sc.ray_cast(dg, V((q.x, q.y, ZD + 60)), V((0, 0, -1)))
      if not h[0] or abs(h[1].z - ZD) > 0.15: return False, ('nothing' if not h[0] else '%s %.2f m up' % (h[4].name, h[1].z - ZD)) + ' at %.1f m' % x_
      y_ += 1.0
    x_ += 1.0
  return True, ''

lanes = []   # cabin lanes of docks already placed: blocks the rays see, removed before export
OFFS = [0.0] + [s_ * m_ for m_ in range(2, 41, 2) for s_ in (1, -1)]
for t in L.get('trams', []):
  ka, kb = t['from'], t['to']; ca = V((isl[ka]['x'], isl[ka]['y'], ZD)); cb = V((isl[kb]['x'], isl[kb]['y'], ZD))
  Ra, Rb = isl[ka]['R'], isl[kb]['R']; pick = None; why = []
  def ends(oa, ob):   # the line through ca + n*oa and cb + n*ob (n: normal of the centre line), cut at each deck edge
    d0 = cb - ca; d0.z = 0; d0.normalize(); n0 = V((-d0.y, d0.x, 0)); pa, pb = ca + n0 * oa, cb + n0 * ob
    d_ = pb - pa; d_.normalize(); res = []
    for c_, R_, sgn in ((ca, Ra, 1), (cb, Rb, -1)):   # far crossing of the circle seen from the other island
      w_ = pa - c_; bq = w_.dot(d_); cq = w_.dot(w_) - R_ * R_; disc = bq * bq - cq
      if disc <= 0: return None
      tq = -bq + sgn * math.sqrt(disc); res.append(pa + d_ * tq)
    return res[0], res[1], d_
  # each end alone first (offsets along the centre line's normal), then pairs, smallest total shift first, re-checked exactly
  fixed = t.get('shift')
  def cands(k, R_, end):   # offsets at which this end alone is clear (with the far end on the centre line), and why the others aren't
    ok_, no_ = [], []
    for o in OFFS:
      e3 = ends(o, 0.0) if end == 0 else ends(0.0, o)
      if abs(o) >= R_ - 6 or not e3: continue
      r_ = clear_end(k, e3[end], -e3[2] if end == 0 else e3[2])
      (ok_ if r_[0] else no_).append(o if r_[0] else (o, r_[1]))
    return ok_, no_
  (cand_a, no_a), (cand_b, no_b) = (([float(fixed[0])], []), ([float(fixed[1])], [])) if fixed else (cands(ka, Ra, 0), cands(kb, Rb, 1))
  for oa, ob in sorted(((x, y) for x in cand_a for y in cand_b), key=lambda q: (abs(q[0]) + abs(q[1]), abs(q[0] - q[1])))[:40]:
    e3 = ends(oa, ob)
    if not e3: continue
    ea, eb, d_ = e3; oka, wa = clear_end(ka, ea, -d_); okb, wb = clear_end(kb, eb, d_)
    if oka and okb: pick = (oa, ob); break
    why.append((oa, ob, wa, wb))
  if pick is None: print('TRAM_NO_ROOM', ka, kb, 'ends clear alone:', cand_a[:6], cand_b[:6], 'pairs:', why[:3], '| %s blocked:' % ka, no_a[:41] if not cand_a else '', '| %s blocked:' % kb, no_b[:41] if not cand_b else ''); continue
  o = pick; yaw = math.degrees(math.atan2(d_.y, d_.x)); inset = RIM_IN + DOCK_L / 2
  pc_ = os.path.join(IT, TRAM_ID + '.glb'); r0, mn0, mx0 = load(pc_); h_cab = mx0.z - mn0.z; zr = ZD + h_cab - HANG_DROP
  for e_, din in ((ea, -d_), (eb, d_)):
    nn = V((-din.y, din.x, 0)); c_ = e_ + din * inset - nn * TRACK_Y   # dock centre: its track line on the rope line
    place(os.path.join(IT, DOCK_ID + '.glb'), c_.x, c_.y, ZD, math.degrees(math.atan2(din.y, din.x)))
    lc = e_ + din * (inset / 2 + DOCK_L / 4); bpy.ops.mesh.primitive_cube_add(size=1, location=(lc.x, lc.y, ZD + 1.5))   # the lane, rim to the dock's far end
    lb = bpy.context.object; lb.name = 'lane_block'; lb.scale = (inset + DOCK_L / 2, CAB_W + 0.6, 3.0); lb.rotation_euler = (0, 0, math.atan2(din.y, din.x)); lanes.append(lb)
  bpy.context.view_layer.update()   # later lines see these docks and their lanes
  rope(ea - d_ * (inset + DOCK_L / 2 + 2) + V((0, 0, zr - ZD)), eb + d_ * (inset + DOCK_L / 2 + 2) + V((0, 0, zr - ZD)))   # rope runs the docks' length
  first = True
  for f in t.get('cabins', []):
    pc = ea.lerp(eb, f); r, mn, mx = (r0, mn0, mx0) if first else load(pc_); first = False
    c = (mn + mx) / 2; h = mx.z - mn.z
    r.matrix_world = Matrix.Translation(V((pc.x, pc.y, zr - (h - HANG_DROP)))) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation(V((-c.x, -c.y, -mn.z)))
  if not t.get('cabins'):   # measured only: take the unplaced cabin out with everything under it
    for o_ in [r0] + list(r0.children_recursive): bpy.data.objects.remove(o_, do_unlink=True)
    if cache.get(pc_, (None,))[0] is r0: cache.pop(pc_)   # it was the cached original: the next cabin imports afresh
  print('TRAM', ka, kb, 'shift', o, 'span', round((eb - ea).length, 1), 'rope z', round(zr - ZD, 3), 'cabin underside over deck', round(zr - (h_cab - HANG_DROP) - ZD, 3), '(its floor floor_z_m above that = platform top plat_z %.2f)' % float(dS['plat_z']), 'tried', why[:3])

for lb in lanes: bpy.data.objects.remove(lb, do_unlink=True)
for s in L.get('skiffs', []):
  place(os.path.join(IT, 'hw_sky_skiff.glb'), s['x'], s['y'], ZD + s['dz'], s.get('yaw', 0))
bpy.context.view_layer.update()

# sky + sun (Poly Haven sky-only HDRI: no ground at 2 km)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(HDRI); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.0; sun.angle = math.radians(0.6); so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(52), 0, math.radians(35))
if OUT.endswith('.glb') or os.environ.get('EXPORT'):
  bpy.ops.export_scene.gltf(filepath=OUT + '.glb', export_format='GLB', export_extras=True); print('EXPORT', OUT + '.glb')
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 30000
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = int(os.environ.get('W_', 1600)), int(os.environ.get('H_', 1000))
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
A = isl['A']; cx = sum(i['x'] for i in isl.values()) / len(isl); cy = sum(i['y'] for i in isl.values()) / len(isl)
shots = {
  'wide': (V((cx + 520, cy + 330, ZD + 210)), V((cx, cy, ZD - 120)), 30),
  'bridge': (V((42, 30, ZD + 9)), V((84, -4, ZD + 2)), 24),   # only when the layout has bridges (13 Dec layout has none)
  'tram': (V((isl['B']['x'] + 70, isl['B']['y'] - 90, ZD + 14)), V((isl['B']['x'] - 10, isl['B']['y'] - 140, ZD + 4)), 28),
}
for v in VIEWS:
  if v == 'bridge' and not L.get('bridges'): print('VIEW bridge skipped: no bridges in this layout'); continue
  pos, tgt, lens = shots[v]; co.location = pos; co.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
  sc.render.filepath = '%s_%s.png' % (OUT, v); bpy.ops.render.render(write_still=True); print('VIEW', v, sc.render.filepath)
print('DISTRICT_DONE')
