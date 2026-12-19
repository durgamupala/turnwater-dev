# Falling tree: split a grown/scanned tree glb at a cut height into a stump (stays) and the tree (falls), and bake a
# 60 fps 'fall' clip from rigid-body physics: the tree pivots on its hinge at the cut (rod about one end,
# theta'' = m g d sin(theta) / I with I from the real vertex mass spread), slides nothing, hits the ground when its
# lowest posed point reaches z=0, then rebounds a few degrees with damping. Output: one glb, stump + 'tree_top'
# carrying the action. tw extras record fall time, impact speed, hinge.
#   blender -b -P fall.py -- IN.glb OUT.glb [cut_m=0.6] [dir_deg=0]
import bpy, bmesh, math, sys, json
import numpy as np
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index('--') + 1:]
IN, OUT = A[0], A[1]; CUT = float(A[2]) if len(A) > 2 else 0.6; DIR = math.radians(float(A[3]) if len(A) > 3 else 0.0)
G, FPS = 9.81, 60
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
src = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in src:   # apply transforms so all coordinates are world
  o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None
base_z = min(min(v.co.z for v in o.data.vertices) for o in src)
cut_z = base_z + CUT
fall_dir = Vector((math.cos(DIR), math.sin(DIR), 0))
# trunk centre at the cut: verts within 5 cm of the cut height
near = [v.co for o in src for v in o.data.vertices if abs(v.co.z - cut_z) < 0.05]
cx = sum((p.x for p in near), 0.0) / max(len(near), 1); cy = sum((p.y for p in near), 0.0) / max(len(near), 1)
rad = max((math.hypot(p.x - cx, p.y - cy) for p in near), default=0.15)
hinge = Vector((cx, cy, cut_z)) + fall_dir * rad * 0.8   # hinge wood is left on the fall side (felling notch)
axis = Vector((0, 0, 1)).cross(fall_dir).normalized()
stump_parts, top_parts = [], []
for o in src:
  bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
  low = [f for f in bm.faces if f.calc_center_median().z < cut_z]
  me_s = o.data.copy(); me_t = o.data.copy()
  for me, keep_low in ((me_s, True), (me_t, False)):
    b2 = bmesh.new(); b2.from_mesh(me); b2.faces.ensure_lookup_table()
    kill = [f for f in b2.faces if (f.calc_center_median().z < cut_z) != keep_low]
    bmesh.ops.delete(b2, geom=kill, context='FACES'); b2.to_mesh(me); b2.free()
  bm.free()
  if len(me_s.polygons): ob = bpy.data.objects.new(o.name + '_stump', me_s); bpy.context.scene.collection.objects.link(ob); stump_parts.append(ob)
  if len(me_t.polygons): ob = bpy.data.objects.new(o.name + '_top', me_t); bpy.context.scene.collection.objects.link(ob); top_parts.append(ob)
  bpy.data.objects.remove(o)


def join(parts, name):
  if not parts: return None
  with bpy.context.temp_override(active_object=parts[0], selected_objects=parts, selected_editable_objects=parts): bpy.ops.object.join()
  parts[0].name = name; return parts[0]


stump = join(stump_parts, 'stump'); top = join(top_parts, 'tree_top')
# put the top's origin on the hinge so the clip is a pure rotation
top.data.transform(Matrix.Translation(-hinge)); top.location = hinge
V = np.array([tuple(v.co) for v in top.data.vertices])   # relative to hinge
# mass: wood near the trunk axis dominates; weight verts by local face area x density (bark/wood 1, leaf cards 0.05)
w = np.ones(len(V))
for p in top.data.polygons:
  mat = top.data.materials[p.material_index].name.lower() if top.data.materials else ''
  dens = 0.05 if any(k in mat for k in ('leaf', 'card', 'needle', 'foli')) else 1.0
  for vi in p.vertices: w[vi] += p.area * dens * 50
d_vec = (V * w[:, None]).sum(0) / w.sum(); d = math.hypot(*d_vec[:2]) * 0 + d_vec[2]   # COM height above hinge
I = (w * (V ** 2).sum(1)).sum() / w.sum()   # per unit mass
fd = np.array(fall_dir); ax = np.array(axis)


def lowest(th):   # posed lowest z of the top after rotating th about the hinge axis
  R = np.array(Matrix.Rotation(th, 3, Vector(ax)))
  return (V @ R.T)[:, 2].min() + hinge.z - base_z


th, om, t, frames = 0.02, 0.0, 0.0, []
hit = None
while t < 20:
  a = G * d * math.sin(th) / I; om += a / FPS; th += om / FPS; t += 1 / FPS; frames.append(th)
  if lowest(th) <= 0.0: hit = (t, th, om); break
if hit is None: sys.exit('FALL: never reaches the ground')
t_hit, th_hit, om_hit = hit
# rebound: a few degrees, damped, ~0.8 s
amp = min(math.radians(4.0), 0.06 * om_hit / 3)
for k in range(1, int(0.9 * FPS)):
  s = k / FPS; frames.append(th_hit - amp * math.sin(math.pi * s / 0.25) * math.exp(-s / 0.18) if s < 0.75 else th_hit)
# sign: rotation about axis by +th tips the top toward fall_dir?
R1 = np.array(Matrix.Rotation(0.3, 3, Vector(ax))); sgn = 1 if (np.array([0, 0, 1.0]) @ R1.T) @ fd > 0 else -1
act = bpy.data.actions.new('fall'); top.animation_data_create(); top.animation_data.action = act
top.rotation_mode = 'AXIS_ANGLE'
for i, a_ in enumerate([0.0] * 30 + frames):   # half a second standing first
  top.rotation_axis_angle = (sgn * a_, *ax); top.keyframe_insert('rotation_axis_angle', frame=i + 1)
bpy.context.scene.frame_end = 30 + len(frames); bpy.context.scene.render.fps = FPS
tip_h = V[:, 2].max()
info = {'kind': 'tree_fall', 'cut_m': CUT, 'hinge': [round(x, 3) for x in hinge], 'fall_dir_deg': round(math.degrees(DIR), 1),
        'fall_s': round(t_hit, 2), 'impact_tip_mps': round(om_hit * tip_h, 1), 'com_h_m': round(d, 2), 'height_m': round(tip_h + CUT, 2),
        'clip': 'fall', 'fps': FPS, 'frames': 30 + len(frames)}
top['tw'] = json.dumps(info); stump['tw'] = json.dumps({'kind': 'stump', 'cut_m': CUT})
print('FALL', json.dumps(info))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_animations=True, export_frame_range=False)
print('FALL_DONE', OUT)
