# Field-shot pose for a travois: built as used (crossing held up at ~1 m where the puller stands), but photographed with
# nobody pulling it the raised crossing hangs in the air and the whole frame reads as floating (vehicles14, 11 Dec).
# A travois at rest lies with its crossing down on the ground: rotate about the dragging tail ends until the highest
# point (the crossing) meets the ground plane. Since 12 Dec (world_rules settle/stable: held up with nobody pulling, it
# topples) this IS the shipped pose: run.sh rewrites fit/ID_bl.glb with it, and the used pose goes into the root's tw
# extras as use_pose {pivot, axis, deg}: the game lifts the crossing to the puller by that turn about the tail ends.
#   blender -b -P rest_pose.py -- IN_bl.glb OUT_bl.glb
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
import json
# two-wheeled cart (12 Dec, world_rules stable: balanced on its axle with the shafts held up): parked, it tips forward
# about its axle until the shaft tips rest on the ground. Its wheel nodes (tw_hinge kind wheel) give the axle; the
# wheels are round, so turning about the axle keeps them on the ground.
WH = [o for o in obs if o.get('tw_hinge') and json.loads(o['tw_hinge']).get('kind') == 'wheel' and o.name.endswith('LOD0')]
if len(a) > 2 and a[2] == 'axle' and WH:
  bpy.context.view_layer.update()
  ax_c = sum((o.matrix_world.translation for o in WH), mathutils.Vector()) / len(WH)
  vs = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]; lo = min(v.z for v in vs)
  far = max(vs, key=lambda v: abs(v.x - ax_c.x)); sgn_ = 1 if far.x > ax_c.x else -1   # the shaft end, farthest from the axle
  tip = [v for v in vs if (v.x - ax_c.x) * sgn_ > 0.6 * abs(far.x - ax_c.x)]
  best = None
  for k in range(1, 900):   # pitch the shaft end down in 0.05 deg steps until it first touches the ground
    t_ = math.radians(0.05 * k) * sgn_
    Rk = mathutils.Matrix.Translation(ax_c) @ mathutils.Matrix.Rotation(t_, 4, 'Y') @ mathutils.Matrix.Translation(-ax_c)
    if min((Rk @ v).z for v in tip) <= lo + 0.001: best = t_; break
  if best is None: print('REST_POSE axle: shafts never reach the ground'); sys.exit(1)
  R = mathutils.Matrix.Translation(ax_c) @ mathutils.Matrix.Rotation(best, 4, 'Y') @ mathutils.Matrix.Translation(-ax_c)
  roots = [o for o in bpy.context.scene.objects if o.parent is None]
  for o in roots: o.matrix_world = R @ o.matrix_world
  bpy.context.view_layer.update()
  for o in roots:
    if 'tw' in o.keys():
      tw = json.loads(o['tw']); tw['use_pose'] = {'pivot_m': [round(x, 4) for x in ax_c], 'axis': [0, 1, 0], 'deg': round(-math.degrees(best), 2),
                                                   'note': 'rest = shafts on the ground; turn by deg about the axle to lift them to the animal'}
      o['tw'] = json.dumps(tw)
  print('REST_POSE axle deg', round(math.degrees(best), 2))
  bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='WEBP', export_extras=True); sys.exit(0)
vs = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
lo = min(v.z for v in vs); xmin = min(v.x for v in vs); xmax = max(v.x for v in vs)
hi = max(vs, key=lambda v: v.z)
end = xmin if abs(hi.x - xmax) < abs(hi.x - xmin) else xmax          # tail = the end away from the crossing
tail = [v for v in vs if abs(v.x - end) < 0.15 * (xmax - xmin)]; pivot = mathutils.Vector((end, 0, min(v.z for v in tail)))
# angle that brings the crossing's lowest underside to the ground: rotate about the y axis through the pivot
top = [v for v in vs if abs(v.x - hi.x) < 0.1 * (xmax - xmin)]; under = min(top, key=lambda v: v.z)
ang = math.atan2(under.z - pivot.z, abs(under.x - pivot.x)) * (1 if under.x > pivot.x else -1)
R = mathutils.Matrix.Translation(pivot) @ mathutils.Matrix.Rotation(ang, 4, 'Y') @ mathutils.Matrix.Translation(-pivot)
roots = [o for o in bpy.context.scene.objects if o.parent is None]
for o in roots: o.matrix_world = R @ o.matrix_world
bpy.context.view_layer.update()
lo2 = min((o.matrix_world @ v.co).z for o in obs for v in o.data.vertices)
for o in roots: o.location.z -= lo2 - lo
# both tails down: hand-made poles end at slightly different heights, so after the pitch it can rest on one tail and the
# crossing (a line: world_rules stable 12 Dec). Roll about the long axis through the crossing contact until the lowest
# point of each tail is level, then re-ground: a three-point stand.
bpy.context.view_layer.update()
vs2 = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
x0_, x1_ = min(v.x for v in vs2), max(v.x for v in vs2); ym_ = sum(v.y for v in vs2) / len(vs2)
tl = [v for v in vs2 if abs(v.x - end) < 0.15 * (x1_ - x0_)]
L_ = min((v for v in tl if v.y < ym_), key=lambda v: v.z, default=None); R_ = min((v for v in tl if v.y >= ym_), key=lambda v: v.z, default=None)
roll = 0.0
if L_ is not None and R_ is not None and abs(R_.y - L_.y) > 0.1:
  roll = math.atan2(R_.z - L_.z, R_.y - L_.y)
  cz = min(vs2, key=lambda v: v.z if abs(v.x - end) > 0.5 * (x1_ - x0_) else 1e9)
  Rr = mathutils.Matrix.Translation(cz) @ mathutils.Matrix.Rotation(-roll, 4, 'X') @ mathutils.Matrix.Translation(-cz)
  for o in roots: o.matrix_world = Rr @ o.matrix_world
  bpy.context.view_layer.update(); lo3 = min((o.matrix_world @ v.co).z for o in obs for v in o.data.vertices)
  for o in roots: o.location.z -= lo3 - lo
print('REST_POSE angle deg', round(math.degrees(ang), 1), 'roll deg', round(math.degrees(roll), 2))
import json
for o in roots:
  if 'tw' in o.keys():
    tw = json.loads(o['tw']); tw['use_pose'] = {'pivot_m': [round(x, 4) for x in pivot], 'axis': [0, 1, 0], 'deg': round(-math.degrees(ang), 2),
                                                 'note': 'rest = crossing on the ground; turn by deg about axis through pivot (then re-ground) to hold it up for pulling'}
    o['tw'] = json.dumps(tw)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='WEBP', export_extras=True)
