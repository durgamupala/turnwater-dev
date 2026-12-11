# Face landmarks (MediaPipe Face Landmarker, Apache-2.0) for the hybrid face warp. Runs in a plain Python with
# mediapipe installed (Blender's Python does not have it):
#   python3 face_lm.py MODEL.task OUT.json IMG1.png [IMG2.png ...]  -> {img: [[x, y, z] * 478] in pixels, or null}
# Model: storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task
# Needs libEGL (apt install libegl1 libgles2) even on CPU.
import sys, json
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from PIL import Image
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
  base_options=mpt.BaseOptions(model_asset_path=sys.argv[1]), num_faces=1, min_face_detection_confidence=0.3,
  min_face_presence_confidence=0.3))
out = {}
for f in sys.argv[3:]:
  w, h = Image.open(f).size; r = det.detect(mp.Image.create_from_file(f))
  out[f] = [[p.x * w, p.y * h, p.z * w] for p in r.face_landmarks[0]] if r.face_landmarks else None
  print('FACE_LM', f, 'found' if out[f] else 'none', flush=True)
json.dump(out, open(sys.argv[2], 'w'))
import os; os._exit(0)   # mediapipe 1.3 crashes in its destructor at exit
