# Turnwater motion library: Quaternius Universal Animation Library 1 + 2 (CC0), all on one UE-style skeleton
# (pelvis, spine_01.., thigh_l, calf_l, foot_l, ball_l, fingers). Picks the clips the game uses and exports them on the
# female mannequin as one glb; the game plays them on any character with the same skeleton.
#   /tmp/bpyenv/bin/python tools/art/anims.py UAL1_UE.fbx UAL2.glb MANNEQUIN.glb OUT.glb
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[-4:]
UAL1, UAL2, MAN, OUT = a
KEEP = ['Idle_Loop', 'Idle_Talking_Loop', 'Walk_Loop', 'Jog_Fwd_Loop', 'Sprint_Loop', 'Crouch_Idle_Loop', 'Crouch_Fwd_Loop', 'Jump_Start', 'Jump_Loop',
        'Jump_Land', 'Roll', 'Interact', 'PickUp_Table', 'Push_Loop', 'Fixing_Kneeling', 'Spell_Simple_Enter', 'Spell_Simple_Idle_Loop', 'Spell_Simple_Shoot',
        'Spell_Simple_Exit', 'Hit_Chest', 'Death01', 'Sitting_Idle_Loop', 'Sitting_Talking_Loop', 'Dance_Loop',
        'Idle_FoldArms_Loop', 'Idle_No_Loop', 'Yes', 'Walk_Carry_Loop', 'TreeChopping_Loop', 'Farm_Harvest', 'Farm_PlantSeed', 'Consume', 'OverhandThrow',
        'Hit_Knockback', 'Idle_Lantern_Loop', 'LayToIdle', 'ClimbUp_1m_RM', 'Slide_Loop', 'Slide_Start', 'Slide_Exit', 'NinjaJump_Start', 'NinjaJump_Land', 'NinjaJump_Idle_Loop']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=MAN)
man = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
names = {b.name for b in man.data.bones}
before = set(bpy.data.actions.keys())
bpy.ops.import_scene.gltf(filepath=UAL2)
if UAL1.lower().endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=UAL1, automatic_bone_orientation=False, ignore_leaf_bones=True)
else: bpy.ops.import_scene.gltf(filepath=UAL1)
acts = {}
for act in bpy.data.actions:
  if act.name in before: continue
  base = act.name.split('|')[-1]
  for k in KEEP:
    if base == k or base.startswith(k + '.') or act.name.endswith('|' + k) or act.name == k:
      bones = {fc.data_path.split('"')[1] for fc in act.fcurves if fc.data_path.startswith('pose.bones')}
      match = len(bones & names) / max(1, len(bones))
      if k not in acts or match > acts[k][1]: acts[k] = (act, match)
print('FOUND', len(acts), 'of', len(KEEP), {k: round(v[1], 2) for k, v in acts.items()})
# put each chosen action on the mannequin as its own NLA track (the glTF exporter writes one animation per track)
man.animation_data_create()
for k, (act, m) in acts.items():
  act.name = k
  t = man.animation_data.nla_tracks.new(); t.name = k; t.strips.new(k, int(act.frame_range[0]), act)
for o in list(bpy.context.scene.objects):
  if o != man and o.parent != man and o.type in ('ARMATURE', 'MESH', 'EMPTY') and not (o.parent and o.parent == man):
    if o.name not in [c.name for c in man.children_recursive]: bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
                          export_optimize_animation_size=True, export_def_bones=False)
print('EXPORTED', OUT)
