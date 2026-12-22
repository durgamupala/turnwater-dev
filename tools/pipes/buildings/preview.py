# Quick CPU look at a building glb (for the builder only, not a photo bar): three-quarter outside view and a cutaway
# plan per storey (everything above that storey hidden, ortho from above), doors opened.
#   python preview.py -- IN.glb OUTPREFIX [RES]
import bpy, sys, math, json, os
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUTP = A[0], A[1]; RES = int(A[2]) if len(A) > 2 else 640
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 0.75)
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.68, 0.9, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
gp = bpy.data.meshes.new('g'); gp.from_pydata([(-80, -80, -0.01), (80, -80, -0.01), (80, 80, -0.01), (-80, 80, -0.01)], [], [(0, 1, 2, 3)])
go = bpy.data.objects.new('ground', gp); sc.collection.objects.link(go); gm = bpy.data.materials.new('gm'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.18, 0.22, 0.12, 1); gp.materials.append(gm)
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else None
root = next(o for o in sc.objects if tw(o) and tw(o).get('kind') == 'building'); R = tw(root)
for o in sc.objects:
  t = tw(o)
  if t and t.get('use') == 'door':
    q = o.rotation_quaternion.copy(); o.rotation_mode = 'XYZ'; o.rotation_euler = q.to_euler(); o.rotation_euler.z += math.radians(t.get('open_deg', 90))
bpy.context.view_layer.update()
ms = [o for o in sc.objects if o.type == 'MESH' and o.name != 'ground']
pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]; lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
ctr = (lo + hi) / 2; size = (hi - lo).length
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 28
d = Vector((0.75, -1.0, 0.0)).normalized() * size * 1.15; cam.location = ctr + d + Vector((0, 0, -ctr.z + 1.7 + size * 0.12))
cam.rotation_euler = (ctr + Vector((0, 0, -size * 0.05)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = OUTP + '_out.png'; bpy.ops.render.render(write_still=True)
# cutaways
cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) * 1.08; cam.location = (ctr.x, ctr.y, 200); cam.rotation_euler = (0, 0, 0)
sc.render.resolution_y = int(RES * (hi.y - lo.y) / max(1e-3, hi.x - lo.x)) if hi.y - lo.y < hi.x - lo.x else RES; sc.render.resolution_x = RES
def floor_of(o):
  p = o
  while p is not None:
    n = p.name
    if n.startswith('f') and '_' in n and n[1:n.index('_')].isdigit(): return int(n[1:n.index('_')])
    if n.startswith('roof'): return 999
    p = p.parent
  return None
for f in range(min(R['storeys'], int(os.environ.get('NPLANS', '99')))):
  for o in ms:
    fo = floor_of(o); hide = fo is not None and (fo > f or ('ceiling' in o.name and fo == f) or ('slab' in o.name and fo == f + 1))
    if fo is None:   # door leaves etc: by height
      z = (o.matrix_world @ Vector(o.bound_box[0])).z; hide = z > (f + 1) * R['storey_h'] - 0.25
    o.hide_render = hide
  sun.rotation_euler = (math.radians(25), 0, math.radians(-30))
  cam.location = (ctr.x, ctr.y, f * R['storey_h'] + 1.3); cam.data.clip_start = 0.01; cam.data.clip_end = 60
  cut = f * R['storey_h'] + 1.3
  for o in ms: o.hide_render = min((o.matrix_world @ Vector(c)).z for c in o.bound_box) > cut
  sc.render.filepath = OUTP + '_plan_f%d.png' % f; bpy.ops.render.render(write_still=True)
print('PREVIEW_DONE')
# interior looks: from a room corner at eye height toward the opposite corner (everything visible again)
for o in ms: o.hide_render = False
cam.data.type = 'PERSP'; cam.data.lens = 16; sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 0.75); sc.cycles.samples = 48
sun.rotation_euler = (math.radians(55), 0, math.radians(-30)); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 2.0
rooms = [tw(o) for o in sc.objects if tw(o) and tw(o).get('use') == 'room']
import os
for r in rooms[:int(os.environ.get('NROOMS', '4'))]:
  x0, y0, x1, y1 = r['clear']; z = r['z'] + 1.6
  cam.location = (x0 + 0.3, y0 + 0.3, z); tgt = Vector((x1, y1, r['z'] + 1.0))
  cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
  sc.render.filepath = OUTP + '_in_%s.png' % r['room']; bpy.ops.render.render(write_still=True)
print('INTERIOR_DONE')
