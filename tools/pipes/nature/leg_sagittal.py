# Keep every leg bone's clip rotation in the body's side plane (21 Dec, wb21 wolf: trot/gallop/lie_rest legs splayed out
# sideways like a frog because the IK knee plane drifted on long, near-straight legs).
#   blender -b -P leg_sagittal.py -- RIGGED_bl.glb OUT_bl.glb [clips_regex] [keep]
# quad_rig makes each bone's local X lateral (align_roll), so fore/aft flexion is a rotation about local X. Each baked
# leg/foot key is reduced to its X-axis swing (twist + abduction dropped; 'keep' 0..1 keeps that share of them).
import bpy, sys, re, math, os
from mathutils import Quaternion
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; RX = re.compile(a[2] if len(a) > 2 else '.*'); KEEP = float(a[3]) if len(a) > 3 else 0.0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 60
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
  if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
LEG = re.compile(r'^(leg_|foot_)')
def fcs(act):
  if hasattr(act, 'fcurves'): return list(act.fcurves)
  out = []
  for ly in act.layers:
    for st in ly.strips:
      for cb in getattr(st, 'channelbags', []): out += list(cb.fcurves)
  return out
n = 0
for act in bpy.data.actions:
  if not RX.search(act.name): continue
  by = {}
  for fc in fcs(act):
    m = re.match(r'pose\.bones\["(.+)"\]\.rotation_quaternion', fc.data_path)
    if m and LEG.match(m.group(1)): by.setdefault(m.group(1), {})[fc.array_index] = fc
  for bn, comp in by.items():
    if len(comp) < 4: continue
    frames = sorted({round(k.co[0], 3) for fc in comp.values() for k in fc.keyframe_points})
    vals = {f: Quaternion([comp[i].evaluate(f) for i in range(4)]) for f in frames}
    for f, q in vals.items():
      q.normalize(); ang = 2 * math.atan2(q.x, q.w); qx = Quaternion((math.cos(ang / 2), math.sin(ang / 2), 0, 0))
      qn = qx.slerp(q, KEEP) if KEEP > 0 else qx
      for i in range(4): comp[i].keyframe_points.insert(f, qn[i], options={'REPLACE', 'FAST'})
      n += 1
    for fc in comp.values(): fc.update()
print('SAGITTAL keys', n)
for ac in bpy.data.actions: ac.use_frame_range = True; ac.frame_start, ac.frame_end = ac.frame_range
for o_ in bpy.context.selected_objects: o_.select_set(False)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_animations=True, export_animation_mode='ACTIONS', export_skins=True,
                          export_def_bones=True, export_force_sampling=True, export_frame_range=False)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try:
  import low_spec; print('low_spec', str(low_spec.fix(OUT))[:200])
except Exception as ex: print('low_spec failed', ex)
