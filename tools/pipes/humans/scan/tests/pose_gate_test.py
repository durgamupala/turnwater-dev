# Planted-fault test for scan/pose_gate.py: real HSRD front renders that must FAIL (kneeling with an arm up, hand on the
# chin, cup at the face) or PASS (relaxed standing). File names say the expected verdict.
#   MPPY=/path/to/mediapipe/python python3 pose_gate_test.py POSE_MODEL.task
import glob, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); PY = os.environ.get('MPPY', sys.executable); bad = 0
for f in sorted(glob.glob(os.path.join(H, '*.jpg'))):
  want = 'PASS' if os.path.basename(f).startswith('pass') else 'FAIL'
  out = subprocess.run([PY, os.path.join(H, '..', 'pose_gate.py'), sys.argv[1], f], capture_output=True, text=True).stdout
  got = 'PASS' if 'POSE_GATE PASS' in out else 'FAIL'; bad += got != want
  print('ok ' if got == want else 'BAD', os.path.basename(f), got)
print('POSE_GATE_TEST', 'PASS' if not bad else 'FAIL', bad, 'wrong'); sys.exit(1 if bad else 0)
