# Head carriage of the real person against the figure (Duet 16 Dec, for STANCE_SCAN in run.sh). Both side renders
# (scan/kp_shot.py: side camera sees the right side, the face points to image right) carry MediaPipe Pose landmarks
# (scan/kp_lm.py). Pitch = angle of ear -> nose below the horizontal; prints the extra HEAD_PITCH_DEG (tip down, +)
# that brings the figure's head to the scan's. Wavecairn set Ama's 32 deg by eye from the same renders.
#   python3 head_pitch.py SCAN_kp_lm.json FIGURE_kp_lm.json      -> HEAD_PITCH <deg>  (0 when either is missing)
import json, math, sys
def pitch(path):
  try: s = json.load(open(path)).get('side')
  except Exception: return None
  if not s: return None
  px = s['px']; nose = px[0]; ears = [px[8], px[7]]   # right ear first (the side camera's side), else the left
  ear = max(ears, key=lambda e: e[2])
  if min(nose[2], ear[2]) < 0.3: return None
  return math.degrees(math.atan2(nose[1] - ear[1], nose[0] - ear[0]))   # image y runs down: + = nose below the ear
a, b = pitch(sys.argv[1]), pitch(sys.argv[2])
d = 0.0 if a is None or b is None else max(-40.0, min(40.0, a - b))
print('HEAD_PITCH %.1f' % d, json.dumps({'scan_deg': a, 'figure_deg': b}))
