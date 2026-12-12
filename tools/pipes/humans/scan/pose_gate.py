# Pose gate for a real scan used as the approach-D bake source: must be standing, arms down and away from the face.
# Reads MediaPipe Pose Landmarker (Apache-2.0) landmarks on a front render (scan/pose_shot.py). Runs in the mediapipe venv.
#   python3 pose_gate.py MODEL.task IMG.png [OUT.json]  -> POSE_GATE PASS|FAIL {...}; exit 0 pass, 1 fail
# Model: storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task
# Rules (image y grows down; L = shoulder-to-ankle length in the image):
#   standing: hip->knee->ankle go down, knee-to-ankle >= 0.6 x hip-to-knee in image height (kneeling folds the shin)
#   arms down: each wrist below its shoulder by >= 0.15 L, never above the shoulder line
#   face clear: each wrist (and index tip) >= 0.18 L from the nose and mouth corners (hand on chin, cup, phone)
import sys, json, math
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
det = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
  base_options=mpt.BaseOptions(model_asset_path=sys.argv[1]), num_poses=1, min_pose_detection_confidence=0.3))
img = mp.Image.create_from_file(sys.argv[2]); W, H = img.width, img.height
r = det.detect(img); rep = {'img': sys.argv[2], 'why': []}
if not r.pose_landmarks: rep['why'].append('no person found')
else:
  P = [(p.x * W, p.y * H) for p in r.pose_landmarks[0]]
  d = lambda a, b: math.hypot(P[a][0] - P[b][0], P[a][1] - P[b][1])
  NOSE, MOUTH, SH, WR, IDX, HIP, KN, AN = 0, (9, 10), (11, 12), (15, 16), (19, 20), (23, 24), (25, 26), (27, 28)
  L = ((P[11][1] + P[12][1]) / 2 - (P[27][1] + P[28][1]) / 2); L = abs(L) or 1
  rep['L_px'] = round(L)
  for s, nm in ((0, 'left'), (1, 'right')):
    hk = P[KN[s]][1] - P[HIP[s]][1]; ka = P[AN[s]][1] - P[KN[s]][1]
    rep['%s_shin_ratio' % nm] = round(ka / max(hk, 1), 2)
    if hk <= 0 or ka < 0.6 * hk: rep['why'].append('%s leg not standing (shin %.2f of thigh)' % (nm, ka / max(hk, 1)))
    drop = (P[WR[s]][1] - P[SH[s]][1]) / L; rep['%s_wrist_drop' % nm] = round(drop, 2)
    if drop < 0.15: rep['why'].append('%s hand raised (wrist %.2f L below shoulder)' % (nm, drop))
    near = min(d(j, k) for j in (WR[s], IDX[s]) for k in (NOSE,) + MOUTH) / L; rep['%s_hand_face' % nm] = round(near, 2)
    if near < 0.18: rep['why'].append('%s hand at the face (%.2f L)' % (nm, near))
rep['verdict'] = 'PASS' if not rep['why'] else 'FAIL'
print('POSE_GATE', rep['verdict'], json.dumps(rep), flush=True)
if len(sys.argv) > 3: json.dump(rep, open(sys.argv[3], 'w'), indent=1)
import os; os._exit(0 if rep['verdict'] == 'PASS' else 1)
