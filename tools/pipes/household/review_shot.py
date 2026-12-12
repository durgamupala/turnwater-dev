# Offline design-review shots for household items (CPU Cycles, no downloads): a plain kitchen corner (pale worktop
# or floor, painted wall, window light from the left, soft fill) so the shape, proportions, panel lines and moving parts
# can be judged on a machine that can't reach Poly Haven. NOT a gate and not a substitute for room_shot.py: materials
# built with SCAN_OFFLINE=1 are stand-ins, and the real-photo / colour / paste gates still need the pod run.
#   blender -b -P review_shot.py -- ITEM_bl.glb OUT.png [VIEW] [STATE] [RES] [SAMPLES]
#   VIEW = three_q (default) | front | side | top | close ; STATE = '' | open | on | open_on
import bpy, sys, os, json, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]
VIEW = A[2] if len(A) > 2 else 'three_q'; STATE = A[3] if len(A) > 3 else ''; RES = int(A[4]) if len(A) > 4 else 900; SPP = int(A[5]) if len(A) > 5 else 96
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=IN); obs = list(sc.objects)
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else {}
root = next((o for o in obs if tw(o).get('kind') and not tw(o).get('content')), None); meta = tw(root) if root else {}
for o in obs:   # game LOD1/2 hidden: judge LOD0
  if o.type == 'MESH' and ('_LOD1' in o.name or '_LOD2' in o.name): o.hide_render = True
for o in obs:
  t_ = tw(o)
  if 'open' in STATE and t_.get('use') == 'open' and t_.get('joint') in ('hinge', 'slide') and '_c_' not in o.name:
    ax = Vector(t_.get('axis', [0, 0, 1]))
    if t_.get('joint') == 'hinge':
      o.rotation_mode = 'XYZ'; a_ = math.radians(t_.get('open_deg', 90)) * 0.9; o.rotation_euler = tuple(ax * a_)
    else: o.location = o.location + ax * float(t_.get('open_m', t_.get('open', 0.3))) * 0.9
  if 'on' in STATE and t_.get('use') == 'light':
    for em in [m for m in obs if m.type == 'MESH' and m.name.startswith(t_.get('emitter', '#'))]:
      for sl in em.material_slots:
        if sl.material and sl.material.use_nodes:
          for n_ in sl.material.node_tree.nodes:
            if n_.type == 'BSDF_PRINCIPLED':
              n_.inputs['Emission Strength'].default_value = float(t_.get('emit_strength', 6.0))
              if not n_.inputs['Emission Color'].links and max(n_.inputs['Emission Color'].default_value[:3]) < 0.01: n_.inputs['Emission Color'].default_value = (1.0, 0.78, 0.5, 1)
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in obs if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); ctr = (lo + hi) / 2; dims = hi - lo
place = os.environ.get('PLACE', 'table' if dims.z < 0.6 else 'floor')
def mat(name, rgb, rough, spec=0.4):
  m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec; return m
def box(name, c, s, m):
  bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = sc.objects[-1] if False else bpy.context.active_object; o.name = name; o.scale = s; o.data.materials.append(m); return o
wall_y = hi.y + 0.004; base_z = lo.z
if place == 'table':   # a worktop under it, the wall behind
  box('worktop', (ctr.x, wall_y - 0.31, base_z - 0.02), (2.4, 0.62, 0.04), mat('worktop stone', (0.62, 0.60, 0.57), 0.35, 0.5))
  box('cabinets', (ctr.x, wall_y - 0.30, base_z - 0.47), (2.4, 0.58, 0.86), mat('cabinet paint', (0.30, 0.33, 0.32), 0.45))
  box('floor', (ctr.x, wall_y - 2, base_z - 0.94), (8, 8, 0.02), mat('floor', (0.42, 0.33, 0.25), 0.5))
else:
  box('floor', (ctr.x, wall_y - 2, base_z - 0.01), (8, 8, 0.02), mat('floor', (0.42, 0.33, 0.25), 0.5))
box('wall', (ctr.x, wall_y + 0.01, base_z + 1.4), (8, 0.02, 4), mat('wall paint', (0.78, 0.77, 0.74), 0.8, 0.3))
# light: a big soft window light from front-left, a weaker fill from the right, a little skylight
def area(name, loc, size, w, col=(1, 1, 1)):
  l = bpy.data.lights.new(name, 'AREA'); l.energy = w; l.size = size; l.color = col; o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
  d = ctr - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o
s = max(dims.x, dims.z, 0.3)
area('key', ctr + Vector((-1.8, -1.6, 1.4)) * max(s, 0.6), 1.6 * max(s, 0.6), 150 * max(s, 0.6) ** 2, (1.0, 0.97, 0.92))
area('fill', ctr + Vector((1.9, -1.4, 0.6)) * max(s, 0.6), 2.0 * max(s, 0.6), 42 * max(s, 0.6) ** 2, (0.92, 0.95, 1.0))
area('top', ctr + Vector((0, -0.5, 2.0)) * max(s, 0.6), 2.0 * max(s, 0.6), 55 * max(s, 0.6) ** 2)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.6, 0.68, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
# camera
az, el = {'three_q': (-35, 14), 'front': (0, 8), 'side': (-80, 10), 'top': (-20, 55), 'close': (-25, 18)}.get(VIEW, (-35, 14))
az = float(os.environ.get('VIEW_AZ', az)); el = float(os.environ.get('VIEW_EL', el))
cd = bpy.data.cameras.new('cam'); cd.lens = 50; cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
fill = float(os.environ.get('FILL', 0.62 if VIEW != 'close' else 1.4)); tgt = ctr.copy()
if VIEW == 'close': tgt = Vector((ctr.x, lo.y, lo.z + dims.z * 0.72))
r = max(dims.x, dims.z, dims.y * 0.8) / fill / (2 * math.tan(cd.angle / 2)) + dims.y / 2
dirv = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
cam.location = tgt + dirv * r; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.clip_start = max(0.01, r * 0.05)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 0.8); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('REVIEW_SHOT', OUT)
