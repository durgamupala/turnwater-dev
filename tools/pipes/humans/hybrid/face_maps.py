# Face roughness map for a scanned figure (face/skin thread, 20 Dec): the scan material had one roughness everywhere,
# so the eyes were as dry as the cheeks (no wet catchlight: dead eyes) and the face had no sheen pattern. Regions come
# from MediaPipe landmarks on the front render, mapped to texels by face_texels.py:
#   eyes (inside the lids) WET, lips SEMI, T-zone (forehead centre, nose, chin) SHEEN, rest of the skin BASE, with the
#   scan's own albedo high-pass breaking the sheen up at pore scale (darker pores rougher).
#   python face_maps.py TEXELS.npz LM.json OUT_ROUGH.png [--size 4096] [--base 0.55]
# Output: RGB image, G = roughness (glTF metallicRoughness), R = 1 (AO), B = 0 (metallic).
import sys, json
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
a = sys.argv[1:]; opt = {}
for k in ('--size', '--base', '--wet', '--lips', '--sheen', '--tex', '--sclera'):
  if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
TX, LMJ, OUT = a[:3]; S = int(opt.get('--size', 4096)); BASE = float(opt.get('--base', 0.6))
WET, LIPS, SHEEN = float(opt.get('--wet', 0.06)), float(opt.get('--lips', 0.4)), float(opt.get('--sheen', 0.5))
d = np.load(TX); W, H = int(d['W']), int(d['H'])
L = np.array(list(json.load(open(LMJ)).values())[0])[:, :2]
px, py, tu, tv = d['px'], d['py'], d['tu'], d['tv']
rx = int(np.ceil(max(px.max(), L[:, 0].max()))) + 8; ry = int(np.ceil(max(py.max(), L[:, 1].max()))) + 8
# region map in camera pixels
R = np.full((ry, rx), BASE, np.float32)
def fill(idxs, val, blur):
  m = np.zeros((ry, rx), np.float32); cv2.fillPoly(m, [L[idxs].astype(np.int32)], 1.0)
  if blur: m = cv2.GaussianBlur(m, (0, 0), blur)
  global R; R = R * (1 - m) + val * m
iod = np.linalg.norm(L[468] - L[473])                       # eye distance in px: scale for the soft edges
fill([10, 338, 297, 332, 333, 299, 9, 8, 168, 6, 197, 195, 5, 4, 45, 220, 115, 69, 104, 103, 67, 109], SHEEN, iod * 0.3)   # forehead + nose bridge
fill([1, 44, 237, 218, 115, 220, 45, 4, 275, 440, 344, 438, 457, 274], SHEEN - 0.03, iod * 0.15)                         # nose
fill([152, 148, 176, 149, 150, 169, 211, 32, 194, 199, 418, 262, 431, 395, 394, 379, 378, 400, 377], SHEEN + 0.05, iod * 0.25)   # chin
fill([61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146], LIPS, iod * 0.02)      # lips
SCL = float(opt.get('--sclera', 0.22))
for ring in ([33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246], [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]):
  fill(ring, SCL, iod * 0.008)
for ci, edge in ((468, [469, 470, 471, 472]), (473, [474, 475, 476, 477])):   # cornea over the iris: wet
  m = np.zeros((ry, rx), np.float32); r_ = np.mean(np.linalg.norm(L[edge] - L[ci], axis=1)) * 1.08
  cv2.circle(m, tuple(int(v) for v in L[ci]), int(r_), 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), r_ * 0.1); R = R * (1 - m) + WET * m
ok = (px >= 0) & (py >= 0) & (px < rx) & (py < ry)
val = R[py[ok].astype(int), px[ok].astype(int)]
# pore-scale break-up from the albedo (only where not wet)
if '--tex' in opt:
  tex = np.array(Image.open(opt['--tex']).convert('L')).astype(np.float32) / 255
  lum = tex[tv[ok], tu[ok]]
  img = np.zeros((ry, rx), np.float32); cnt = np.zeros((ry, rx), np.float32)
  np.add.at(img, (py[ok].astype(int), px[ok].astype(int)), lum); np.add.at(cnt, (py[ok].astype(int), px[ok].astype(int)), 1)
  img = img / np.maximum(cnt, 1); hp = img - cv2.GaussianBlur(img, (0, 0), iod * 0.02)
  hpv = hp[py[ok].astype(int), px[ok].astype(int)]
  val = np.where(val > 0.2, np.clip(val - hpv * 0.5, 0.4, 0.8), val)
rough = np.full((H, W), BASE, np.float32); rough[tv[ok], tu[ok]] = val
# texels just outside the face set keep BASE; grow the wet/lip values one ring into atlas gutters
rough = cv2.resize(rough, (S, S), interpolation=cv2.INTER_AREA)
out = np.zeros((S, S, 3), np.uint8); out[..., 0] = 255; out[..., 1] = np.clip(rough * 255 + 0.5, 0, 255)
Image.fromarray(out).save(OUT)
print('FACE_MAPS', OUT, json.dumps({'texels': int(ok.sum()), 'wet_texels': int((val < 0.1).sum()), 'lip_texels': int(((val > 0.35) & (val < 0.42)).sum())}))
