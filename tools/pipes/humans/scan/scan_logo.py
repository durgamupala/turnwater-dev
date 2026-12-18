# Paint brand marks off scanned shoes (no brands in the game). HSRD Ama 042 wears white sneakers with a dark side logo.
# Shoe texels = UV triangles of OBJ faces below FEET_FRAC of the body height; logo = dark, low-saturation texels inside
# mostly-white shoe areas; filled by OpenCV inpaint from the surrounding white. Writes a copy of the scan folder.
#   python scan_logo.py SCAN_DIR OUT_DIR      (needs cv2: /workspace/mpenv/bin/python)
import numpy as np, cv2, shutil, os, sys, glob
D, O = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'; os.makedirs(O, exist_ok=True)
FR = float(os.environ.get('FEET_FRAC', '0.085'))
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
mask = mask > 0; hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); v = hsv[..., 2].astype(int); s_ = hsv[..., 1].astype(int)
white = mask & (v > 165) & (s_ < 60)
near = cv2.dilate(white.astype(np.uint8), np.ones((81, 81), np.uint8)) > 0
dens = cv2.blur(white.astype(np.float32), (151, 151))
logo = cv2.dilate((mask & near & (v < 120) & (s_ < 90) & (dens > 0.12)).astype(np.uint8), np.ones((5, 5), np.uint8))
out = img.copy()
if logo.any():
  ly, lx = np.nonzero(logo); x0, x1, y0, y1 = max(lx.min() - 40, 0), lx.max() + 40, max(ly.min() - 40, 0), ly.max() + 40
  out[y0:y1, x0:x1] = cv2.inpaint(img[y0:y1, x0:x1], logo[y0:y1, x0:x1], 7, cv2.INPAINT_TELEA)
cv2.imwrite(O + os.path.basename(png), out)
for f in os.listdir(D):
  if not f.endswith(('.png', '.zip')) and not os.path.exists(O + f): shutil.copy(D + f, O + f)
print('SCAN_LOGO', O, 'logo_px', int(logo.sum()))
