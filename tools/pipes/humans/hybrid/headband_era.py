# Era I headband: the scan's printed floral band -> plain tanned-hide band, in the scan texture (face/skin thread, 20 Dec).
# Finds head faces above the eyes, rasterises their UV tris into a mask, keeps the saturated/bright print texels (hair and
# skin are dark and low-sat), dilates, then paints a hide tone carrying a damped copy of the band's own shading (folds stay).
#   blender -b -P headband_era.py -- RIG.glb LM3D.json TEX_IN TEX_OUT [MASK_OUT]   env BAND_DETECT (original scan tex), BAND_RGB "112,78,50", BAND_SAT .28
import bpy, sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
Image.MAX_IMAGE_PIXELS = None
A = sys.argv[sys.argv.index('--') + 1:]; RIG, LM, TI, TO = A[:4]; MO = A[4] if len(A) > 4 else None
E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=RIG)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
L3 = np.array([p if p is not None else [np.nan] * 3 for p in json.load(open(LM))])
eye_z = float(np.nanmean(L3[[33, 263], 2])); fh = L3[10]
Mw = np.array(so.matrix_world); me = so.data
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]
uvl = me.uv_layers.active.data
img = Image.open(TI).convert('RGB'); W, H = img.size
mask = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(mask); n = 0; polys = []
cx, cy = fh[0], fh[1] + 0.09   # head centre ~9 cm behind the forehead point
for p in me.polygons:
  c = co[list(p.vertices)].mean(0)
  if c[2] < fh[2] - float(E('BAND_BELOW_CM', '1.5')) / 100 or np.hypot(c[0] - cx, c[1] - cy) > 0.16: continue
  if c[2] < fh[2] + 0.005 and abs(c[0] - fh[0]) < float(E('BAND_FRONT_HALF_CM', '6')) / 100 and c[1] < fh[1] + 0.05: continue   # forehead skin
  poly = [(uvl[li].uv[0] * W, (1 - uvl[li].uv[1]) * H) for li in p.loop_indices]; polys.append(poly)
  dr.polygon(poly, fill=255); n += 1
head = np.asarray(mask) > 0
a = np.asarray(img).astype(np.float32) / 255
# detect the band on the ORIGINAL scan texture when given (an already-recoloured hide texture has tan band parts that read as skin)
ad = np.asarray(Image.open(E('BAND_DETECT', TI)).convert('RGB').resize((W, H))).astype(np.float32) / 255 if E('BAND_DETECT', '') else a
mx, mn = ad.max(2), ad.min(2); sat = (mx - mn) / np.maximum(mx, 1e-4)
# dark brown skin is saturated too: the print is told apart by brightness (skin and hair stay under ~0.4)
r_, g_, b_ = ad[..., 0], ad[..., 1], ad[..., 2]
skinlike = (r_ >= g_) & (g_ >= b_ - 0.02) & (mx < float(E('BAND_SKIN_V', '.62')))   # warm brown, not bright: skin/scalp
band = head & ~skinlike & (((sat > float(E('BAND_SAT', '.28'))) & (mx > float(E('BAND_V', '.25')))) | (mx > 0.6))
bm = Image.fromarray((band * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(int(E('BAND_GROW', '17')))).filter(ImageFilter.MinFilter(7))
bm = Image.fromarray(((np.asarray(bm) > 0) & head).astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(2))
# face-level fill: a head face whose corners/centre mostly sit on band texels is band as a whole (the print's dark motif
# bits and fold shadows otherwise stay as stripes)
bmA = np.asarray(bm) > 64; fm = Image.new('L', (W, H), 0); fd = ImageDraw.Draw(fm); nf = 0
for poly in polys:
  pts = poly + [tuple(np.mean(poly, 0))]
  hit = sum(bmA[min(H - 1, int(y)), min(W - 1, int(x))] for x, y in pts)
  if hit >= max(2, len(pts) // 2): fd.polygon(poly, fill=255); nf += 1
bm = Image.fromarray(np.maximum(np.asarray(bm), np.asarray(fm.filter(ImageFilter.MaxFilter(3))))).filter(ImageFilter.GaussianBlur(1.5))
print('BAND_FACES', nf)
w = np.asarray(bm).astype(np.float32)[..., None] / 255
L = a @ np.array([.2126, .7152, .0722], np.float32)
Lb = L[w[..., 0] > 0.5]; mu = float(np.median(Lb)) if Lb.size else 0.4
# only the band's broad folds carry over (blurred luminance), not the print's motif edges
Lf = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(float(E('BAND_BLUR', '14'))))).astype(np.float32) / 255
shade = np.clip(1 + float(E('BAND_GAIN', '0.3')) * (Lf - mu) / max(mu, 1e-3), 0.7, 1.2)[..., None]
rgb = np.array([float(x) for x in E('BAND_RGB', '112,78,50').split(',')], np.float32) / 255
rng = np.random.default_rng(7); grain = 1 + 0.06 * (rng.random((H, W, 1)).astype(np.float32) - 0.5)
out = a * (1 - w) + np.clip(rgb * shade * grain, 0, 1) * w
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(TO, quality=95)
if MO: bm.save(MO)
print('HEADBAND', json.dumps({'head_faces': n, 'band_px': int((w[..., 0] > 0.5).sum()), 'mu': round(mu, 3)}))
