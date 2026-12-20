# Bake repainted views back into the scan texture (gpu/run_hide.sh). For every view: cloth pixels (class map, eroded)
# that face the camera carry ratio = repainted / base render per channel; ratios are splatted into a GRID x GRID
# texture-space grid weighted by facing^P, holes filled by push-pull, upsampled bilinear and multiplied into the
# base texture's cloth texels. So the base keeps its 8k fold/grain detail and gains the image model's seams,
# lacing and wear at grid resolution.
# blender -b -P bake.py -- BASE_TEX CLSMAP OUT_TEX VIEWDIR [VIEWDIR ...]   env BAKE_GRID 4096, BAKE_P 3, BAKE_CLS "4,5,6" (clsmap = names index + 1: top 4, bottom 5, shoe 6)
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; BASE, CLS, OUT = A[:3]; VDS = A[3:]
E = lambda k, d: os.environ.get(k, d)
G = int(E('BAKE_GRID', '4096')); P = float(E('BAKE_P', '3')); CL = [int(x) for x in E('BAKE_CLS', '4,5,6').split(',')]
GEN = E('BAKE_GEN', 'g')   # suffix of the repainted image: <view>_<GEN>.png


def load(p, nc=False):
  im = bpy.data.images.load(p)
  if nc: im.colorspace_settings.name = 'Non-Color'
  w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
  return a.reshape(h, w, 4)   # row 0 = bottom (bpy), same for every image here


def erode(m, r):
  o = m.copy()
  for _ in range(r):
    o[1:] &= m[:-1]; o[:-1] &= m[1:]; o[:, 1:] &= m[:, :-1]; o[:, :-1] &= m[:, 1:]; m = o.copy()
  return o


acc = np.zeros((G, G, 3), np.float64); wsum = np.zeros((G, G), np.float64); dhit = np.zeros((G, G), bool); nv = 0
for vd in VDS:
  for v in json.load(open(os.path.join(vd, 'views.json'))):
    gp = os.path.join(vd, '%s_%s.png' % (v['name'], GEN))
    if not os.path.exists(gp): continue
    u = load(os.path.join(vd, v['name'] + '_u.exr'), True); c = load(os.path.join(vd, v['name'] + '_c.png')); g = load(gp)
    m = np.round(load(os.path.join(vd, v['name'] + '_m.png'), True)[..., 0] * 255).astype(int)
    if g.shape != c.shape:   # model output size can differ by rounding: nearest resize
      yy = (np.arange(c.shape[0]) * g.shape[0] / c.shape[0]).astype(int); xx = (np.arange(c.shape[1]) * g.shape[1] / c.shape[1]).astype(int); g = g[yy][:, xx]
    cloth = erode(np.isin(m, CL) & (u[..., 3] > 0.99), 2)
    dm = np.isin(m, CL)
    for _ in range(8): d_ = dm.copy(); d_[1:] |= dm[:-1]; d_[:-1] |= dm[1:]; d_[:, 1:] |= dm[:, :-1]; d_[:, :-1] |= dm[:, 1:]; dm = d_
    dm &= (u[..., 3] > 0.99) & (u[..., 2] > 0.2)   # what the model repainted (zgen dilates its mask by 8 px too)
    f = np.clip(u[..., 2], 0, 1); w = cloth * f ** P * (f > 0.2)
    r = np.clip((g[..., :3] + 0.03) / (c[..., :3] + 0.03), 0.3, 2.4)
    ix = np.clip((u[..., 0] % 1 * G).astype(int), 0, G - 1); iy = np.clip((u[..., 1] % 1 * G).astype(int), 0, G - 1)
    k = w > 0
    dhit[(u[..., 1] % 1 * G).astype(int).clip(0, G - 1)[dm], (u[..., 0] % 1 * G).astype(int).clip(0, G - 1)[dm]] = True
    k = k | (dm & (f > 0.2))   # repainted rim pixels (print leftovers inside the shirt) also carry their ratio
    w = np.where(k & (w == 0), 0.05 * f ** P, w)
    np.add.at(acc, (iy[k], ix[k]), r[k] * w[k, None]); np.add.at(wsum, (iy[k], ix[k]), w[k]); nv += 1
print('BAKE views', nv, 'texels hit', int((wsum > 0).sum()))
rat = np.where(wsum[..., None] > 0, acc / np.maximum(wsum[..., None], 1e-9), 0).astype(np.float32); wt = (wsum > 0).astype(np.float32)
# push-pull fill (holes take the blurred average of their neighbourhood)
pyr = [(rat * wt[..., None], wt)]
while pyr[-1][1].shape[0] > 8:
  a, b = pyr[-1]; h2 = a.shape[0] // 2
  pyr.append((a.reshape(h2, 2, h2, 2, 3).sum((1, 3)), b.reshape(h2, 2, h2, 2).sum((1, 3))))
val = pyr[-1][0] / np.maximum(pyr[-1][1][..., None], 1e-9); val[pyr[-1][1] == 0] = 1
for a, b in reversed(pyr[:-1]):
  up = np.repeat(np.repeat(val, 2, 0), 2, 1); own = a / np.maximum(b[..., None], 1e-9)
  val = np.where(b[..., None] > 0, own, up)
# light smoothing of the splat noise (3x3 box twice)
for _ in range(2):
  p_ = np.pad(val, ((1, 1), (1, 1), (0, 0)), mode='edge'); val = sum(p_[i:i + G, j:j + G] for i in range(3) for j in range(3)) / 9
base = bpy.data.images.load(BASE); W, H = base.size
gi = bpy.data.images.new('ratio', G, G, float_buffer=True); gi.pixels.foreach_set(np.concatenate([val, np.ones((G, G, 1), np.float32)], -1).ravel())
gi.scale(W, H); up = np.empty(W * H * 4, np.float32); gi.pixels.foreach_get(up); up = up.reshape(H, W, 4)[..., :3]; bpy.data.images.remove(gi)
cm = bpy.data.images.load(CLS); cm.colorspace_settings.name = 'Non-Color'
if tuple(cm.size) != (W, H): cm.scale(W, H)
cl = np.empty(W * H * 4, np.float32); cm.pixels.foreach_get(cl); cl = np.round(cl.reshape(H, W, 4)[..., 0] * 255).astype(int); bpy.data.images.remove(cm)
px = np.empty(W * H * 4, np.float32); base.pixels.foreach_get(px); px = px.reshape(H, W, 4)
mask = np.isin(cl, CL)
for _ in range(int(E('BAKE_GROW', '6'))):   # thin leftovers (print text strokes, lavender seam texels) inside the cloth take the new colour too
  g_ = mask.copy(); g_[1:] |= mask[:-1]; g_[:-1] |= mask[1:]; g_[:, 1:] |= mask[:, :-1]; g_[:, :-1] |= mask[:, 1:]; mask = g_
# texels the model repainted that still hold bright warm print colours (classed skin by the colour test) count as cloth
di = bpy.data.images.new('dh', G, G); di.pixels.foreach_set(np.repeat(dhit.astype(np.float32)[..., None], 4, -1).ravel()); di.scale(W, H)
dh = np.empty(W * H * 4, np.float32); di.pixels.foreach_get(dh); dh = dh.reshape(H, W, 4)[..., 0] > 0.5; bpy.data.images.remove(di)
r_, g_, b_ = px[..., 0], px[..., 1], px[..., 2]; mx_ = np.maximum(np.maximum(r_, g_), b_); mn_ = np.minimum(np.minimum(r_, g_), b_)
warm = (r_ >= g_) & (r_ > b_) & (mx_ > 0.55) & ((mx_ - mn_) / np.maximum(mx_, 1e-3) > 0.3)
mask |= dh & warm; print('BAKE print texels', int((dh & warm).sum()))
px[..., :3] = np.where(mask[..., None], np.clip(px[..., :3] * up, 0, 1), px[..., :3])
base.pixels.foreach_set(px.ravel()); base.filepath_raw = OUT; base.file_format = 'JPEG' if OUT.lower().endswith('.jpg') else 'PNG'; base.save()
np.save(OUT + '.cov.npy', (wsum > 0).astype(np.uint8)); print('BAKE_DONE', OUT, 'cloth texels', int(mask.sum()))
os._exit(0)
