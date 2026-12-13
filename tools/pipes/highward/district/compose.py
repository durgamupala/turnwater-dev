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
  if d.get('towers') == 'pads':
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

rope_m = bpy.data.materials.new('track_rope'); rope_m.use_nodes = True; b = rope_m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.4, 0.4, 0.39, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.45
def rope(p0, p1, r=0.035):
  bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=(p1 - p0).length, location=(p0 + p1) / 2)
  o = bpy.context.object; o.rotation_euler = (p1 - p0).to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(rope_m); o.name = 'track_rope'; return o

for t in L.get('trams', []):
  ca = V((isl[t['from']]['x'], isl[t['from']]['y'], ZD)); cb = V((isl[t['to']]['x'], isl[t['to']]['y'], ZD))
  ea, d_ = edge(t['from'], cb); eb, _ = edge(t['to'], ca); yaw = math.degrees(math.atan2(d_.y, d_.x))
  # docks at both deck edges, the cabin's rope 6.2 m over the deck (the dock's platform meets the cabin floor)
  for e_, s_ in ((ea, 1), (eb, -1)):
    place(os.path.join(IT, 'hw_sky_dock.glb'), (e_ - d_ * s_ * 3.0).x, (e_ - d_ * s_ * 3.0).y, ZD, yaw + 90)
  zr = ZD + 6.2; rope(ea + V((0, 0, zr - ZD)) - d_ * 8, eb + V((0, 0, zr - ZD)) + d_ * 8)
  for f in t.get('cabins', []):
    pc = ea.lerp(eb, f); p = os.path.join(IT, 'hw_skytram_cabin.glb'); r, mn, mx = load(p)
    c = (mn + mx) / 2; h = mx.z - mn.z
    r.matrix_world = Matrix.Translation(V((pc.x, pc.y, zr - (h - 0.596)))) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation(V((-c.x, -c.y, -mn.z)))
  print('TRAM', t['from'], t['to'], 'span', round((eb - ea).length, 1))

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
  pos, tgt, lens = shots[v]; co.location = pos; co.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
  sc.render.filepath = '%s_%s.png' % (OUT, v); bpy.ops.render.render(write_still=True); print('VIEW', v, sc.render.filepath)
print('DISTRICT_DONE')
