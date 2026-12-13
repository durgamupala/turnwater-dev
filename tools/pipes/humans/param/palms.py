# Lighter, warmer palms and soles through param/palm_uvmask.png (13 Dec). The lighter the person's skin, the smaller
# the change (fair skin: slightly pinker; deep skin: palms ~2x lighter in linear). Fine detail (creases, pores) kept:
# the new tone multiplies the texel's ratio to its own low-pass.
#   python3 palms.py ALBEDO.png OUT.png [--mask param/palm_uvmask.png] [--amt 1.0]
import sys, os, numpy as np
from PIL import Image, ImageFilter
A = sys.argv[1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
MASK = opt('--mask', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'palm_uvmask.png')); AMT = float(opt('--amt', '1.0'))
IN, OUT = A[:2]
X = np.asarray(Image.open(IN).convert('RGB')).astype(np.float64) / 255; H, W = X.shape[:2]
M = np.asarray(Image.open(MASK).convert('L').resize((W, H), Image.BILINEAR)).astype(np.float64) / 255
lin = X ** 2.2 + 1e-4
lowi = Image.fromarray((X * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 200))
low = (np.asarray(lowi).astype(np.float64) / 255) ** 2.2 + 1e-4
sel = M > 0.5
if sel.sum() < 50: print('PALMS skip: mask empty'); sys.exit(0)
sk = np.median(low[sel], axis=0); L = float(sk @ [0.2126, 0.7152, 0.0722])
k = float(np.clip((0.30 - L) / 0.25, 0.12, 0.65)) * AMT                  # how far toward palm tone (dark skin most)
palm = np.array([0.52, 0.28, 0.165]) * (0.75 + 0.6 * np.clip(L / 0.3, 0, 1))  # warm pink-beige, a bit lighter for fair skin
tgt = (sk ** (1 - k)) * (palm ** k)                                        # geometric blend of tones
out = lin * (1 + M[..., None] * (tgt / sk - 1))
Y = np.clip(out, 0, 1) ** (1 / 2.2)
Image.fromarray((Y * 255 + 0.5).astype(np.uint8)).save(OUT)
print('PALMS', OUT, {'skin_lum': round(L, 3), 'k': round(k, 2), 'palm_over_skin': round(float((tgt @ [0.2126, 0.7152, 0.0722]) / L), 2)})
