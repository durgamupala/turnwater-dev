# Paint brand marks off scanned shoes (no brands in the game). HSRD Ama 042 wears white sneakers with a dark side logo.
# Shoe texels = UV triangles of OBJ faces below FEET_FRAC of the body height; logo = dark, low-saturation texels inside
# mostly-white shoe areas; filled from the surrounding white leather only. Writes a copy of the scan folder.
#   python scan_logo.py SCAN_DIR OUT_DIR      (needs cv2: /workspace/mpenv/bin/python)
import numpy as np, cv2, shutil, os, sys, glob
D, O = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'; os.makedirs(O, exist_ok=True)
FR = float(os.environ.get('FEET_FRAC', '0.10'))
obj = glob.glob(D + '*_LOD1.obj')[0]; png = glob.glob(D + '*_diffuse.png')[0]
V = []; VT = []; F = []
for l in open(obj):
  if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
  elif l.startswith('vt '): VT.append([float(x) for x in l.split()[1:3]])
  elif l.startswith('f '): F.append([[int(y or 0) for y in (t.split('/') + ['', ''])[:2]] for t in l.split()[1:]])
V = np.array(V); VT = np.array(VT); h = V[:, 2]; lo = h.min() + FR * (h.max() - h.min())   # HSRD OBJ is Z-up
img = cv2.imread(png); H, W = img.shape[:2]; mask = np.zeros((H, W), np.uint8)
for f in F:
  vi = [a[0] - 1 for a in f]; ti = [a[1] - 1 for a in f]
  if h[vi].max() < lo: cv2.fillPoly(mask, [np.array([[VT[t, 0] * W, (1 - VT[t, 1]) * H] for t in ti], np.int32)], 255)
m0 = mask > 0; m = m0   # NO dilation: tiny hair/face islands sit between the shoe islands (a 41 px grow whitened them)
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); hh = hsv[..., 0].astype(int); v = hsv[..., 2].astype(int); s_ = hsv[..., 1].astype(int)
blue = (hh >= 85) & (hh <= 135) & (s_ > 30)                     # denim next to the shoe islands stays as it is
white = m0 & (v > 165) & (s_ < 60)
near = cv2.dilate(white.astype(np.uint8), np.ones((81, 81), np.uint8)) > 0
dens = cv2.blur(white.astype(np.float32), (151, 151))
logo = cv2.dilate((m & near & (v < 140) & (s_ < 110) & (dens > 0.08) & ~blue).astype(np.uint8), np.ones((9, 9), np.uint8)) & (m & ~blue).astype(np.uint8)
out = img.copy()
if logo.any():
  # fill from WHITE leather only (normalised blur): inpaint pulled in the dark gutter/hair islands and left a dark
  # logo-shaped smear (18 Dec 8-side check); then soften the stitched outline the mark leaves in the leather
  y0 = max(int(np.nonzero(logo)[0].min()) - 200, 0); sub = img[y0:].astype(np.float32); w = white[y0:].astype(np.float32)
  num = cv2.GaussianBlur(sub * w[..., None], (0, 0), 30); den = cv2.GaussianBlur(w, (0, 0), 30); fill = num / np.maximum(den[..., None], 1e-4)
  L = logo[y0:] > 0; fe = np.maximum(cv2.GaussianBlur(L.astype(np.float32), (0, 0), 2) * (m[y0:] & ~blue[y0:]), L) * (den > 0.02)
  o = sub * (1 - fe[..., None]) + fill * fe[..., None]
  ring = (cv2.dilate(L.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) & (w > 0); bl = cv2.GaussianBlur(o, (0, 0), 4); o[ring] = bl[ring]
  # leftover dark specks inside white leather
  hv = cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV); wf = cv2.blur(w, (41, 41))
  dk = cv2.dilate((m[y0:] & (hv[..., 2] < 130) & (hv[..., 1] < 80) & ~blue[y0:] & (wf > 0.45)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
  n2 = cv2.GaussianBlur(o * w[..., None], (0, 0), 12); d2 = cv2.GaussianBlur(w, (0, 0), 12); k = dk & ~blue[y0:] & (d2 > 0.05)
  o[k] = (n2 / np.maximum(d2[..., None], 1e-4))[k]; out[y0:] = np.clip(o, 0, 255).astype(np.uint8)
cv2.imwrite(O + os.path.basename(png), out)
for f in os.listdir(D):
  if not f.endswith(('.png', '.zip')) and not os.path.exists(O + f): shutil.copy(D + f, O + f)
print('SCAN_LOGO', O, 'logo_px', int(logo.sum()))
