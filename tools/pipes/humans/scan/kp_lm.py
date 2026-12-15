# MediaPipe Pose (Apache-2.0) landmarks on scan/kp_shot.py renders -> OUT/kp_lm.json (pixels, visibility, world
# landmarks). Runs in the mediapipe venv:  python kp_lm.py MODEL.task DIR
import sys, json, os
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
det = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
  base_options=mpt.BaseOptions(model_asset_path=sys.argv[1]), num_poses=1, min_pose_detection_confidence=0.3))
out = {}
for v in ('front', 'side'):
  img = mp.Image.create_from_file(os.path.join(sys.argv[2], v + '.png')); r = det.detect(img)
  if not r.pose_landmarks: out[v] = None; continue
  out[v] = {'px': [[p.x * img.width, p.y * img.height, p.visibility] for p in r.pose_landmarks[0]],
            'world': [[p.x, p.y, p.z] for p in r.pose_world_landmarks[0]]}
json.dump(out, open(os.path.join(sys.argv[2], 'kp_lm.json'), 'w'))
print('KP_LM', {k: (v is not None) for k, v in out.items()})
os._exit(0)
