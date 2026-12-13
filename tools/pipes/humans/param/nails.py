# Paint finger- and toenails through the MH-UV nail mask (param/nail_uvmask.py), 13 Dec.
# Plate = the skin's own low-pass tone lifted toward a translucent pink-beige (nails read lighter than the skin around
# them on every skin tone, most on dark skin), with a thin darker cuticle rim; roughness map (optional) drops to a
# polished-keratin 0.32 on the plate.
#   python3 nails.py ALBEDO.png OUT.png [--mask param/nail_uvmask.png] [--rough IN_R.png OUT_R.png] [--amt 1.0]
import sys, os, numpy as np
from PIL import Image, ImageFilter
A = sys.argv[1:]
def opt(k, n=1):
  if k in A: i = A.index(k); v = A[i + 1:i + 1 + n]; del A[i:i + 1 + n]; return v
  return None
MASK = (opt('--mask') or [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nail_uvmask.png')])[0]
RO = opt('--rough', 2); AMT = float((opt('--amt') or ['1.0'])[0]); IN, OUT = A[:2]
im = Image.open(IN); mode = im.mode; X = np.asarray(im.convert('RGB')).astype(np.float64) / 255
H, W = X.shape[:2]
Mi = Image.open(MASK).convert('L').resize((W, H), Image.BILINEAR); M = np.asarray(Mi).astype(np.float64) / 255
core = np.asarray(Mi.filter(ImageFilter.MinFilter(5))).astype(np.float64) / 255   # plate without its rim
rim = np.clip(M - core, 0, 1)
lin = X ** 2.2
tone = np.asarray(Image.fromarray((X * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 256))).astype(np.float64) / 255
tl = tone ** 2.2
plate = np.clip(0.45 * tl + 0.55 * np.array([0.62, 0.42, 0.38]) * (0.35 + 0.65 * tl.mean(-1, keepdims=True) ** 0.35), 0, 1)
out = lin * (1 - AMT * core[..., None]) + plate * AMT * core[..., None]
out = out * (1 - 0.25 * AMT * rim[..., None])            # cuticle / nail-fold shadow
Y = np.clip(out ** (1 / 2.2), 0, 1)
Image.fromarray((Y * 255 + 0.5).astype(np.uint8)).save(OUT)
rep = {'nail_texels': int((M > 0.5).sum()), 'plate_lum': round(float((Y.mean(-1)[core > 0.5]).mean()) if (core > 0.5).any() else 0, 3)}
if RO:
  R = np.asarray(Image.open(RO[0]).convert('L').resize((W, H))).astype(np.float64) / 255
  R = R * (1 - AMT * M) + 0.32 * AMT * M; Image.fromarray((R * 255 + 0.5).astype(np.uint8)).save(RO[1])
print('NAILS', OUT, rep)
