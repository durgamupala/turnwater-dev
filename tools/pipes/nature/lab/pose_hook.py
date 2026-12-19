# prop_shot PS_HOOK: pose a rigged glb on one clip/frame (POSE_CLIP, POSE_FRAME) so hand shots don't catch a mid-gallop frame
import bpy, os
_clip = os.environ.get('POSE_CLIP', 'idle'); _fr = int(os.environ.get('POSE_FRAME', '1'))
for _a in [o for o in obs if o.type == 'ARMATURE']:
  _act = next((a for a in bpy.data.actions if a.name.split('_')[0] == _clip or a.name.startswith(_clip)), None)
  if _act:
    _a.animation_data_create(); _a.animation_data.action = _act; print('POSE', _a.name, _act.name, _fr)
bpy.context.scene.frame_set(_fr)
