# Scan clothes -> era clothes, step 2 (texture): the scanned T-shirt, jeans and sneakers keep every real fold, seam
# and drape from the scan; only their material changes. Classes come from scan_reclothe_cls.py (per face, so a
# printed graphic counts as the shirt). Per class the new albedo = hide colour x the scan's own fold shading
# (luminance over its local mean, clipped) x a soft low-frequency term (worn/darker areas) x leather grain from a
# scanned leather texture. Print texels (not the shirt's own hue) take smoothed shading only, so no text survives.
#   python3 scan_reclothe.py TEX.png CLS.npz LEATHER.(webp|png) OUT.png [--preset era1]
# Colours (linear-ish sRGB 0-255) per class: RC_TOP, RC_BOTTOM, RC_SHOE env "r,g,b"; RC_GRAIN 0.22 strength,
# RC_GRAIN_PX 900 tile size at 8k, RC_SHADE "0.62,1.35" clip.
import sys, os, json
import numpy as np, cv2
TEX, CLS, LEA, OUT = sys.argv[1:5]
E = lambda k, d: os.environ.get(k, d)
col = lambda k, d: np.array([float(x) for x in E(k, d).split(',')])[::-1]   # to BGR
PRE = {'top': col('RC_TOP', '150,112,78'), 'bottom': col('RC_BOTTOM', '112,82,58'), 'shoe': col('RC_SHOE', '92,66,46')}
t = cv2.imread(TEX, cv2.IMREAD_COLOR); H, W = t.shape[:2]
d = np.load(CLS); UV, cls, names = d['uv'], d['cls'], list(d['names'])
# rasterise classes into UV space (image row 0 = v 1)
cm = np.full((H, W), -1, np.int8)
P = np.stack([UV[..., 0] % 1 * (W - 1), (1 - UV[..., 1] % 1) * (H - 1)], -1)
order = np.argsort(cls)   # skin/hair drawn first, clothes over them at shared edges
ext = P.max(1) - P.min(1); big = (ext > float(E('RC_MAX_TRI', '0.03')) * W).any(1)   # seam faces spanning islands
order = order[~big[order]]
for f in order:
  cv2.fillConvexPoly(cm, np.round(P[f] * 4).astype(np.int32), int(cls[f]), lineType=cv2.LINE_8, shift=2)
# island rims: texels just outside the drawn triangles still feed bilinear/mip lookups; grow each cloth class a few px
# onto texels that are unassigned or still carry the old garment hue
hsv0 = cv2.cvtColor(t, cv2.COLOR_BGR2HSV); hh0 = hsv0[..., 0].astype(int)
oldc = ((hh0 >= 88) & (hh0 <= 160) & (hsv0[..., 1] > 30)) | (hsv0[..., 1] < 40) & (hsv0[..., 2] > 150)
for _ in range(int(E('RC_RIM', '10'))):
  for k in (3, 4, 5):
    gm = cv2.dilate((cm == k).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    cm[gm & ((cm < 0) | ((cm == 0) & oldc))] = k   # never onto skin/hair texels (eye whites, teeth are 'old garment' white)
# lavender/violet texels of the old tee left in other classes (seam rims, armpits): the shirt hue at real saturation is
# never skin or hair on this scan -> top (20 Dec pod: lavender fringes at the sides survived the repaint)
hsv_ = cv2.cvtColor(t, cv2.COLOR_BGR2HSV); h_ = hsv_[..., 0].astype(int); lav = (h_ >= 118) & (h_ <= 160) & (hsv_[..., 1] > 45) & (hsv_[..., 2] > 60)
cm[lav & ((cm <= 0) | ((cm == 1) & (hsv_[..., 1] > 70) & (hsv_[..., 2] > 140)))] = names.index('top')   # unclassed; skin only when light, clear lavender (her shaded skin takes a violet cast from the tee)   # gutters too; del hsv_, h_, lav
# printed graphics: faces of a chest print fail the shirt colour test and may be classed skin/hair. Any non-top
# region (UV space) that the top encloses (>= RC_ENCL of its rim is top) and is small becomes top
kt = names.index('top'); nt_ = ((cm >= 0) & (cm != kt)).astype(np.uint8)   # gutters (-1) are not part of a region
n_, lab_, st_, _ = cv2.connectedComponentsWithStats(nt_, connectivity=4)
for i in range(1, n_):
  x_, y_, w_, h_, a_ = st_[i]
  if a_ > float(E('RC_ENCL_AREA', '0')) * H * W: continue
  sl = (slice(max(y_ - 2, 0), y_ + h_ + 2), slice(max(x_ - 2, 0), x_ + w_ + 2)); comp = (lab_[sl] == i).astype(np.uint8)
  rim = cv2.dilate(comp, np.ones((5, 5), np.uint8)).astype(bool) & ~comp.astype(bool)
  rv = cm[sl][rim]; rv = rv[rv >= 0]
  cb = comp.astype(bool); inside = cm[sl][cb]
  if (np.isin(inside, [names.index('bottom'), names.index('shoe')])).mean() > 0.3: continue   # never eat the trousers/shoes
  if np.median(cv2.cvtColor(t[sl], cv2.COLOR_BGR2HSV)[..., 2][cb]) < float(E('RC_ENCL_V', '110')): continue   # dark = skin/hair, a print is bright
  if rv.size and (rv == kt).mean() >= float(E('RC_ENCL', '0.8')): cm[sl][cb] = kt
# bright warm print colours (orange/yellow/red, far brighter than her skin) mostly surrounded by shirt -> top
hsv_ = cv2.cvtColor(t, cv2.COLOR_BGR2HSV); h_ = hsv_[..., 0].astype(int)
warm = ((h_ < 35) | (h_ > 165)) & (hsv_[..., 1] > 70) & (hsv_[..., 2] > 100) & (cm != kt)
near = cv2.blur((cm == kt).astype(np.float32), (201, 201)) > float(E('RC_PRINT_NEAR', '0.15'))
warm &= E('RC_PRINT_TEX', '0') == '1'   # off: catches her lit skin; the 3D print rule in scan_reclothe_cls does it
cm[warm & near] = kt; print('print texels -> top', int((warm & near).sum()))
lum = cv2.cvtColor(t, cv2.COLOR_BGR2GRAY).astype(np.float32) + 1
hsv = cv2.cvtColor(t, cv2.COLOR_BGR2HSV)
def grain_for(path, gp):
  # high-pass grain (pores, creases of the scanned hide) + a soft colour mottle from the same scan, tiled in UV
  lea = cv2.imread(path, cv2.IMREAD_COLOR); lea = cv2.resize(lea, (gp, gp), interpolation=cv2.INTER_AREA).astype(np.float32)
  gl = cv2.cvtColor(lea.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32); gl = gl / cv2.GaussianBlur(gl, (0, 0), gp / 16) - 1
  mo = cv2.GaussianBlur(lea, (0, 0), gp / 24); mo = mo / mo.reshape(-1, 3).mean(0) - 1
  t_ = lambda x: np.tile(x, (H // gp + 1, W // gp + 1) + ((1,) if x.ndim == 3 else ()))[:H, :W]
  return t_(gl), t_(mo)
GP = int(E('RC_GRAIN_PX', '900')); GR = {}
for nm in ('top', 'bottom', 'shoe'):
  GR[nm] = grain_for(E('RC_LEATHER_' + nm.upper(), LEA), GP)
s0, s1 = map(float, E('RC_SHADE', '0.62,1.35').split(','))
out = t.copy(); rep = {}
for name, base in PRE.items():
  k = names.index(name); m = cm == k
  if not m.any(): continue
  mf = m.astype(np.float32)
  def mblur(x, s): return cv2.GaussianBlur(x * mf, (0, 0), s) / np.maximum(cv2.GaussianBlur(mf, (0, 0), s), 1e-4)
  own = m.copy()
  if name == 'top':   # the shirt's own hue only; print/graphic texels get the smoothed shading
    hh = hsv[..., 0].astype(int); t0, t1 = map(float, E('RC_TOP_HUE', '112,160').split(','))
    own &= (hh >= t0) & (hh <= t1) & (hsv[..., 1] > 40)
  of = own.astype(np.float32)
  loc = cv2.GaussianBlur(lum * of, (0, 0), 24) / np.maximum(cv2.GaussianBlur(of, (0, 0), 24), 1e-4)
  sh = np.clip(lum / np.maximum(loc, 1), s0, s1)
  shs = cv2.GaussianBlur(sh * of, (0, 0), 6) / np.maximum(cv2.GaussianBlur(of, (0, 0), 6), 1e-4)
  sh = np.where(own, sh, np.where(cv2.GaussianBlur(of, (0, 0), 6) > 0.05, shs, 1.0))
  low = mblur(np.where(own, lum, np.nan_to_num(loc)), 120); med = np.median(low[own]) if own.any() else 1
  lowf = np.clip(low / med, 0.72, 1.12) ** 0.7
  grain, mott = GR[name]; g = 1 + float(E('RC_GRAIN', '0.22')) * grain
  c = base[None, None, :] * (sh * lowf * g)[..., None] * (1 + float(E('RC_MOTTLE', '0')) * mott)
  out[m] = np.clip(c[m], 0, 255).astype(np.uint8); rep[name] = int(m.sum())
# arm skin that carries the tee colour in the scan: her own median skin colour x the texel's fold shading
if 'armskin' in names and (cm == names.index('armskin')).any():
  ka = names.index('armskin'); am = cm == ka; sk = (cm == names.index('skin'))
  skc = np.median(t[sk].reshape(-1, 3)[::97], 0) if sk.any() else np.array([60, 80, 110])
  sh_ = np.clip(lum / np.maximum(cv2.GaussianBlur(lum * am, (0, 0), 24) / np.maximum(cv2.GaussianBlur(am.astype(np.float32), (0, 0), 24), 1e-4), 1), 0.75, 1.25)
  out[am] = np.clip(skc[None, :] * sh_[am][:, None], 0, 255).astype(np.uint8); rep['armskin'] = int(am.sum())
# gutters (no face): spread the new colours a few px so mip filtering never pulls old blue/violet in
assigned = cm >= 0; gut = ~assigned
o2 = out.copy(); a2 = assigned.copy()
for _ in range(int(E('RC_DILATE', '10'))):
  nb = cv2.dilate(o2, np.ones((3, 3), np.uint8)); am = cv2.dilate(a2.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
  new = am & ~a2; o2[new] = nb[new]; a2 |= new
out[gut] = o2[gut]
if E('RC_CLSMAP', ''): cv2.imwrite(E('RC_CLSMAP', ''), (cm.astype(np.int16) + 1).astype(np.uint8))   # 0 none, 1+ = names index + 1 (GPU repaint masks)
cv2.imwrite(OUT, out); print('RECLOTHE', OUT, json.dumps(rep))
