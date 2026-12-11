# Outfit: several wearables on one body at once (layers), checked together and photographed.
#   blender -b -P outfit.py -- BODY_BL.glb MOTION.glb OUT_PREFIX ITEM_BL.glb [ITEM_BL.glb ...]
# Layer gate: in every clip frame, points of an OUTER layer (tw.layer higher) must not sit inside an INNER garment's
# solid (a belt inside the coat, a coat inside the mantle). Inside test = ray parity against the inner garment's closed
# shell (solidify makes each garment a closed skin). Prints LAYER <outer> <inner> share; pose sheet of the full outfit.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, MOTION, OUT = A[:3]; ITEMS = A[3:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
def imp(p):
  b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b]
ob = imp(BODY); arm = next(o for o in ob if o.type == 'ARMATURE'); body = max((o for o in ob if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in ob:
  if o not in (arm, body): bpy.data.objects.remove(o, do_unlink=True)
garments = []
furs = []
for it in ITEMS:
  new = imp(it); a2 = next((o for o in new if o.type == 'ARMATURE'), None)
  for o in new:
    if o.type != 'MESH': continue
    tw = json.loads(o.get('tw', '{}')) if isinstance(o.get('tw'), str) else (o.get('tw') or {})
    if not tw: continue   # bone display shapes (Icosphere) and anything that isn't a wearable
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
    for m in o.modifiers:
      if m.type == 'ARMATURE': m.object = arm
    if not any(m.type == 'ARMATURE' for m in o.modifiers): m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm
    if tw.get('fur'): furs.append(o); continue   # fur shells (alpha strands) bend under an outer layer: shown, not layer-gated
    garments.append((o, int(tw.get('layer', 1)), tw.get('id') or o.name))
  for o in new:
    if o.type != 'MESH' or not (any(o is g for g, l, i in garments) or o in furs): bpy.data.objects.remove(o, do_unlink=True)
mo = imp(MOTION); acts = {a.name: a for a in bpy.data.actions}
for o in mo: bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create()
def play(nm):
  a = next((x for n, x in acts.items() if n.startswith(nm)), None)
  if a:
    arm.animation_data.action = a
    if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
  return a
def mesh_of(o):
  e = o.evaluated_get(dg); me = e.to_mesh(); W = o.matrix_world
  vs = [W @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return vs, fs
def inside(bt, x):
  d = Vector((0.31, 0.17, 0.93)).normalized(); o = x + d * 1e-4; n = 0
  for _ in range(12):
    hit = bt.ray_cast(o, d, 3.0)
    if hit[0] is None: break
    n += 1; o = hit[0] + d * 1e-4
  return n % 2 == 1
res = {}
for nm in os.environ.get('CLIPS', 'Idle_Loop,Walk_Loop,Sprint_Loop,Sitting_Idle_Loop,Crouch_Idle_Loop,OverhandThrow').split(','):
  a = play(nm)
  if not a: continue
  for f in np.linspace(a.frame_range[0], a.frame_range[1], 3).astype(int):
    sc.frame_set(int(f)); dg.update(); M = {o.name: mesh_of(o) for o, l, i in garments}
    for oo, lo, io in garments:
      for oi, li, ii in garments:
        if li >= lo or oi is oo: continue
        bt = BVHTree.FromPolygons(*M[oi.name]); vs = M[oo.name][0][::4]
        sh = sum(1 for x in vs if inside(bt, x)) / max(1, len(vs)); k = '%s>%s' % (oo.name, oi.name); res[k] = max(res.get(k, 0), sh)
for k, v in sorted(res.items(), key=lambda x: -x[1]): print('LAYER', k, round(v, 4))
json.dump(res, open(OUT + '_layers.json', 'w'), indent=1)
# sheet
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SHEET_SPP', '24')); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 520, 760
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.3, 0.3, 0.3, 1)
s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(s); s.data.energy = 3.5; s.rotation_euler = (math.radians(50), 0, math.radians(-30))
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 50
H = max(v.co.z for v in body.data.vertices); shots = []
for nm, fr, yaw in [('Idle_Loop', 0.5, 20), ('Idle_Loop', 0.5, 160), ('Walk_Loop', 0.3, 35), ('Sitting_Idle_Loop', 0.5, 25), ('Crouch_Idle_Loop', 0.5, 30)]:
  a = play(nm)
  if not a: continue
  sc.frame_set(int(a.frame_range[0] + fr * (a.frame_range[1] - a.frame_range[0]))); dg.update()
  foc = Vector((0, 0, 0.52 * H)); d = 2.5 * H / 1.7; y = math.radians(yaw)
  c.location = foc + Vector((math.sin(y) * d, -math.cos(y) * d, 0.08 * H)); c.rotation_euler = (foc - c.location).to_track_quat('-Z', 'Y').to_euler()
  p = '%s_%s_%d.png' % (OUT, nm, yaw); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
from PIL import Image
ims = [Image.open(p).convert('RGB') for p in shots]; W_, H_ = ims[0].size; S = Image.new('RGB', (W_ * len(ims), H_))
for i, im in enumerate(ims): S.paste(im, (i * W_, 0))
S.save(OUT + '_outfit.jpg', quality=88); print('OUTFIT_DONE', OUT)
