# ORIGINAL FACE for a scan-first figure (scan_rig.py): the scanned person consented to data collection, not to being a
# game character, so her face layout and skin marks must change while staying a natural face of the same build/tone.
#  1. layout: MediaPipe landmarks (face_lm.py) on face_shot.py front shots of the scan figure and of same-sex donor
#     figures; donors are similarity-aligned onto the scan; new layout L' = L + beta * (mean donor - L), each move capped
#     (--cap-mm). The move is written as a 2D (x, z) RBF field (warp.npz) that scan_face_warp.py applies to the scan face
#     geometry: the scan texture rides along on its UVs, so features move without any texture warp.
#  2. skin: donor albedo shots warped (piecewise affine) onto L', tone-matched to the scan face (Lab mean/std in the face
#     hull) and mixed into the scan's mid/fine detail with --alpha; written back into the scan texture through the front
#     camera (texel -> 3D on the face triangles -> moved by the layout field -> pixel). Eyes, inner mouth, nostrils keep
#     the scan's own texels (painted donor eyes read dead).
#   python scan_face_tex.py SCAN_SHOT_DIR LM.json OUT_DIR DONOR_SHOT_DIR [...] [--beta 0.5 --alpha 0.4 --cap-mm 7]
# Needs cv2 + numpy (mpenv). Output tex.png holds a real person's skin: never commit it.
import sys, os, json
import numpy as np, cv2
a = sys.argv[1:]; opt = {}
for k in ('--beta', '--alpha', '--cap-mm', '--sigma'):
  if k in a: i = a.index(k); opt[k] = float(a[i + 1]); del a[i:i + 2]
SD, LMJ, OUT, DON = a[0], a[1], a[2], a[3:]
BETA, ALPHA, CAP, SIG = opt.get('--beta', 0.5), opt.get('--alpha', 0.4), opt.get('--cap-mm', 7.0) / 1000, opt.get('--sigma', 10.0)
os.makedirs(OUT, exist_ok=True); rep = {}
LM = json.load(open(LMJ)); lm = lambda d: np.array(LM[os.path.join(d, 'lit.png')])[:, :2]
cam = json.load(open(os.path.join(SD, 'cam.json'))); W, Hh, size = cam['W'], cam['H'], cam['size']
pxm = size / W                                                   # metres per pixel (ortho)
L = lm(SD)
def sim(src, dst):                                               # similarity (2D) of src onto dst
  ms, md = src.mean(0), dst.mean(0); s0, d0 = src - ms, dst - md
  U, S, Vt = np.linalg.svd(s0.T @ d0); D = np.diag([1, np.sign(np.linalg.det(U @ Vt))]); R = U @ D @ Vt
  sc = (S * np.diag(D)).sum() / (s0 ** 2).sum(); return s0 @ R * sc + md
DL = [sim(lm(d), L) for d in DON]
mv = BETA * (np.mean(DL, 0) - L); n = np.linalg.norm(mv, axis=1) * pxm
mv *= np.minimum(1, CAP / np.maximum(n, 1e-12))[:, None]
# hold the face oval's outer ring still (jaw/temple silhouette stays on the head shape; hair, ears untouched)
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
        172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
mv[OVAL] *= 0.15
# eyes and mouth move as rigid units (spacing changes, shapes do not): squeezing the scan's open smile/teeth or eyelids
# smears them (teeth texels stretched over the lip)
for ring in ([33, 133, 159, 145], [362, 263, 386, 374], [61, 291, 0, 17]):
  c0 = L[ring].mean(0); rr = np.linalg.norm(L[ring[0]] - L[ring[1]]) * 0.75
  g = np.linalg.norm(L - c0, axis=1) < rr; mv[g] = mv[g].mean(0)
L2 = L + mv
rep['move_mm_p50_max'] = [round(float(np.median(np.linalg.norm(mv, axis=1)) * pxm * 1000), 2), round(float(np.linalg.norm(mv, axis=1).max() * pxm * 1000), 2)]
# RBF field (Gaussian, sigma in mm) from original pixel -> displacement; plus a zero ring outside the oval
oc = L[OVAL].mean(0); ring = oc + (L[OVAL] - oc) * 1.6
C = np.r_[L, ring]; Dv = np.r_[mv, np.zeros_like(ring)]
sg = SIG / 1000 / pxm
def kern(X, Y): d2 = ((X[:, None] - Y[None]) ** 2).sum(-1); return np.exp(-d2 / (2 * sg * sg))
K = kern(C, C) + 1e-3 * np.eye(len(C)); Wc = np.linalg.solve(K, Dv)
field = lambda X: kern(X, C) @ Wc
# world form for the geometry step: x = cx + (px/W - .5) size ; z = cz - (py/H - .5) size
Cw = np.c_[cam['cx'] + (C[:, 0] / W - 0.5) * size, cam['cz'] - (C[:, 1] / Hh - 0.5) * size]
np.savez(os.path.join(OUT, 'warp.npz'), C=Cw, Wc=np.c_[Wc[:, 0] * pxm, -Wc[:, 1] * pxm], sigma=SIG / 1000, y_front=cam['head'][1])
# ---- 2. skin mix in the moved layout (image space of the front shot)
def tri_warp(img, src, dst, shape):
  h_, w_ = shape[0] - 1, shape[1] - 1; bd = np.array([[0, 0], [w_ / 2, 0], [w_, 0], [w_, h_ / 2], [w_, h_], [w_ / 2, h_], [0, h_], [0, h_ / 2]], float)
  src = np.r_[src, bd]; dst = np.r_[np.clip(dst, 0, [w_, h_]), bd]
  out = np.zeros(shape, np.float32); sd = cv2.Subdiv2D((0, 0, shape[1], shape[0]))
  for p in dst: sd.insert((float(p[0]), float(p[1])))
  for t in sd.getTriangleList():
    pts = t.reshape(3, 2); dd = np.linalg.norm(dst[None] - pts[:, None], axis=2); ii = dd.argmin(1)
    if dd[np.arange(3), ii].max() > 0.05 or len(set(ii)) < 3: continue
    s = src[ii].astype(np.float32); d = dst[ii].astype(np.float32)
    x, y, w, h = cv2.boundingRect(d)
    if w < 1 or h < 1: continue
    M = cv2.getAffineTransform(s, (d - [x, y]).astype(np.float32)); piece = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    m = np.zeros((h, w), np.float32); cv2.fillConvexPoly(m, np.int32(np.round(d - [x, y])), 1.0)
    y1, x1 = min(y + h, shape[0]), min(x + w, shape[1]); piece, m = piece[:y1 - y, :x1 - x], m[:y1 - y, :x1 - x]
    if y < 0 or x < 0: continue
    out[y:y1, x:x1] = out[y:y1, x:x1] * (1 - m[..., None]) + piece * m[..., None]
  return out
rd = lambda d: cv2.imread(os.path.join(d, 'alb.png'))[..., ::-1].astype(np.float32) / 255
sA = rd(SD); shp = sA.shape
sA2 = tri_warp(sA, L, L2, shp)                                   # scan face as it will look after the layout move
hull = np.zeros(shp[:2], np.float32); cv2.fillConvexPoly(hull, np.int32(np.round(L2[OVAL])), 1.0)
for poly in ([33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],          # eyes, mouth, nostrils keep scan
             [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398],
             [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191],
             [64, 48, 115, 220, 45, 4, 275, 440, 344, 278, 294, 327, 326, 2, 97, 98]):   # nostrils/alar creases
  cv2.fillConvexPoly(hull, np.int32(np.round(L2[poly] + (L2[poly] - L2[poly].mean(0)) * 0.35)), 0.0)
hull = cv2.erode(hull, np.ones((15, 15), np.uint8)); hull = cv2.GaussianBlur(hull, (0, 0), 22)
lab = lambda im: cv2.cvtColor(np.clip(im, 0, 1), cv2.COLOR_RGB2Lab)
SL = lab(sA2); m = hull > 0.5; mix = np.zeros_like(SL); nd = 0
for d in DON:
  dw = tri_warp(rd(d), lm(d), L2, shp); DLb = lab(dw)
  for c in range(3):                                             # tone-match the donor face onto the scan face
    DLb[..., c] = (DLb[..., c] - DLb[..., c][m].mean()) / (DLb[..., c][m].std() + 1e-6) * SL[..., c][m].std() + SL[..., c][m].mean()
  mix += DLb; nd += 1
mix /= nd
# keep the scan's own low frequencies (its light-free tone field) and its finest grain; swap ALPHA of the mid band
blur = lambda x, s: cv2.GaussianBlur(x, (0, 0), s)
lo_s, mid_s = blur(SL, 12), blur(SL, 1.0); lo_d = blur(mix, 12); mid_d = blur(mix, 1.0)
new = lo_s + (1 - ALPHA) * (mid_s - lo_s) + ALPHA * (mid_d - lo_d) + (SL - mid_s)
newRGB = cv2.cvtColor(new.astype(np.float32), cv2.COLOR_Lab2RGB)
delta = (newRGB - sA2) * hull[..., None]                         # change, in the moved layout
cv2.imwrite(os.path.join(OUT, 'preview.png'), np.uint8(np.clip(np.concatenate([sA, sA2, sA2 + delta], 1), 0, 1)[..., ::-1] * 255))
rep['delta_mean'] = round(float(np.abs(delta)[m].mean()), 4)
# ---- 3. write back into the scan texture: texel -> 3D (face triangles) -> pixel -> moved pixel -> delta
T = np.load(os.path.join(SD, 'tris.npz')); tex = cv2.imread(os.path.join(SD, 'tex.png'))[..., ::-1].astype(np.float32) / 255
TH, TW = tex.shape[:2]; uv = T['uv'].copy(); uv[..., 0] *= TW; uv[..., 1] = (1 - uv[..., 1]) * TH
P = T['p']; VN = T['vn'] if 'vn' in T.files else np.repeat(T['n'][:, None], 3, 1)
fac = lambda ny: np.clip((-ny - 0.3) / 0.5, 0, 1)
acc = np.zeros((TH, TW, 3), np.float32); wacc = np.zeros((TH, TW), np.float32)
for t in range(len(uv)):
  if fac(VN[t][:, 1]).max() <= 0: continue
  u = uv[t]; x0, y0 = np.floor(u.min(0)).astype(int); x1, y1 = np.ceil(u.max(0)).astype(int)
  if x1 <= x0 or y1 <= y0: continue
  xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5); q = np.c_[xs.ravel(), ys.ravel()]
  Mb = np.c_[u[1] - u[0], u[2] - u[0]]
  if abs(np.linalg.det(Mb)) < 1e-9: continue
  b = np.linalg.solve(Mb, (q - u[0]).T).T; b = np.c_[1 - b.sum(1), b]; k = (b >= -1e-3).all(1)
  if not k.any(): continue
  p3 = b[k] @ P[t]; px = np.c_[(p3[:, 0] - cam['cx']) / size + 0.5, (cam['cz'] - p3[:, 2]) / size + 0.5] * [W, Hh]
  pm = px + field(px)
  ix = np.clip(np.round(pm).astype(int), 0, [W - 1, Hh - 1]); dl = delta[ix[:, 1], ix[:, 0]]
  qi = (q[k] - 0.5).astype(int); qi = np.clip(qi, 0, [TW - 1, TH - 1])
  fw = fac(b[k] @ VN[t][:, 1]); acc[qi[:, 1], qi[:, 0]] += dl * fw[:, None]; wacc[qi[:, 1], qi[:, 0]] += 1
mk = wacc > 0; acc[mk] /= wacc[mk][:, None]
# spread the change ~6 texels into the UV gutters: bilinear/mip sampling at island edges mixed changed and unchanged
# texels into thin dark seam lines on the face
ys, xs = np.nonzero(mk); y0, y1, x0, x1 = ys.min() - 8, ys.max() + 9, xs.min() - 8, xs.max() + 9
sub, sm_ = acc[y0:y1, x0:x1].copy(), mk[y0:y1, x0:x1].astype(np.float32)
for _ in range(6):
  num = cv2.blur(sub * sm_[..., None], (3, 3)); den = cv2.blur(sm_, (3, 3)); fill = (sm_ == 0) & (den > 0)
  sub[fill] = num[fill] / den[fill][:, None]; sm_[fill] = 1
acc[y0:y1, x0:x1] = sub
tex = np.clip(tex + acc, 0, 1); rep['texels'] = int(mk.sum())
cv2.imwrite(os.path.join(OUT, 'tex.png'), np.uint8(tex[..., ::-1] * 255))
json.dump(rep, open(os.path.join(OUT, 'face_tex.json'), 'w')); print('SCAN_FACE_TEX', json.dumps(rep))
