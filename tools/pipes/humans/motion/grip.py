# Grip socket of a hand, per frame, on the game skeleton: where a held item's handle sits and how it is turned.
# Ported from the owner's Duet-chat pipeline (branch people-cpu, tools/pipes/people_cpu/props.py hand_frame), with the
# game's joint names. Use in Blender:  from grip import hand_frame; origin, f, a, n = hand_frame(arm, 'r')
#   f = wrist -> knuckles, a = little -> index finger, n = out of the palm (toward the curled fingers' side)
# The handle axis of a held tool runs along a (through the fist), its working end along f or -f.
import numpy as np
def _p(arm, bone, tail=False):
  pb = arm.pose.bones[bone]; return np.array(arm.matrix_world @ (pb.tail if tail else pb.head))
def hand_frame(arm, side):
  W = _p(arm, 'hand_' + side); M = _p(arm, 'middle_01_' + side); I = _p(arm, 'index_01_' + side)
  K = _p(arm, 'pinky_01_' + side); T = _p(arm, 'middle_02_' + side, tail=True)
  f = M - W; f /= np.linalg.norm(f); a = I - K; a -= f * (a @ f); a /= np.linalg.norm(a); n = np.cross(f, a)
  if (T - M) @ n < 0: n = -n
  return M * 0.75 + W * 0.25 + n * 0.022 + f * 0.012, f, a, n
def socket_matrix(arm, side):
  """4x4 world matrix: origin = grip, X = handle axis (a), Y = f, Z = n."""
  o, f, a, n = hand_frame(arm, side); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = a, f, n, o; return M
