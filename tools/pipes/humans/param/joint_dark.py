# Darker, more creased skin over knuckles, elbows and knees through param/joint_uvmask.png (13 Dec). Strength by skin
# darkness (deep skin up to -45% linear, fair skin ~-8% and slightly redder); crease detail gets a contrast lift.
#   python3 joint_dark.py ALBEDO.png OUT.png [--mask param/joint_uvmask.png] [--amt 1.0]
import sys, os, numpy as np
from PIL import Image, ImageFilter
A = sys.argv[1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
MASK = opt('--mask', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'joint_uvmask.png')); AMT = float(opt('--amt', '1.0'))
IN, OUT = A[:2]
X = np.asarray(Image.open(IN).convert('RGB')).astype(np.float64) / 255; H, W = X.shape[:2]
M = np.asarray(Image.open(MASK).convert('L').resize((W, H), Image.BILINEAR)).astype(np.float64) / 255
lin = X ** 2.2 + 1e-4
low = (np.asarray(Image.fromarray((X * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 300))).astype(np.float64) / 255) ** 2.2 + 1e-4
sel = M > 0.4
if sel.sum() < 50: print('JOINT_DARK skip: mask empty'); sys.exit(0)
L = float(np.median(low[sel] @ [0.2126, 0.7152, 0.0722]))
a = float(np.clip(0.08 + (0.25 - L) * 1.9, 0.08, 0.45)) * AMT
tint = np.array([1.0, 1 - 0.35 * a, 1 - 0.55 * a]) * (1 - a)            # darker, a little warmer/redder
det = (lin / low) ** (1 + 1.4 * M[..., None] * AMT)                     # creases: more contrast
out = low * det * (1 + M[..., None] * (tint - 1))
Y = np.clip(out, 0, 1) ** (1 / 2.2)
Image.fromarray((Y * 255 + 0.5).astype(np.uint8)).save(OUT)
print('JOINT_DARK', OUT, {'skin_lum': round(L, 3), 'darken': round(a, 2)})
