# class map by bones for an all-dark outfit (black sweater/jeans vs dark skin: colour can't split them)
import bpy, numpy as np, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; RIG, TEX, OUT = A[:3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=RIG)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); me = so.data
img = bpy.data.images.load(TEX); W, H = img.size
px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)[..., :3]
me.calc_loop_triangles(); LT = me.loop_triangles
uvl = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uvl); uvl = uvl.reshape(-1, 2)
TL = np.array([tuple(t.loops) for t in LT]); TV = np.array([tuple(t.vertices) for t in LT]); UV = uvl[TL]
V = np.array([so.matrix_world @ v.co for v in me.vertices]); C3 = V[TV].mean(1)
def vw(pred):
  gi = {g.index for g in so.vertex_groups if pred(g.name)}; w = np.zeros(len(me.vertices))
  for v in me.vertices: w[v.index] = sum(g.weight for g in v.groups if g.group in gi)
  return w
hd = vw(lambda n: n in ('Head', 'neck_01'))[TV].mean(1)
hn = vw(lambda n: 'hand' in n or any(t in n for t in ('thumb', 'index', 'middle', 'ring', 'pinky')))[TV].mean(1)
ft = vw(lambda n: n.startswith(('foot', 'ball')))[TV].mean(1)
c = UV.mean(1); col = px[np.clip((c[:, 1] % 1 * H).astype(int), 0, H - 1), np.clip((c[:, 0] % 1 * W).astype(int), 0, W - 1)]
lum = col.mean(1); top = C3[:, 2].max()
cls = np.full(len(TV), 3, np.int8)   # top
cls[hd > 0.5] = 1; cls[hn > 0.5] = 3; cls[ft > 0.5] = 5
hair = (hd > 0.5) & (C3[:, 2] > top - float(os.environ.get('CB_HAIR_CM', '13')) / 100) & (lum < float(os.environ.get('CB_HAIR_LUM', '0.06')))
cls[hair] = 2
if os.environ.get("CB_HAIR_COL"):
  zl = top - float(os.environ.get("CB_HAIR_DROP_CM", "60")) / 100
  hc = (C3[:, 2] > zl) & (lum < float(os.environ.get("CB_HAIR_COL"))) & (col[:, 0] > col[:, 2] * 1.15) & (hn < 0.5)
  hc &= ~((hd > 0.5) & (lum > float(os.environ.get("CB_SKIN_LUM", "0.3"))))
  if os.environ.get("CB_HC_HEADFREE"): hc &= ~((hd > 0.5) & (C3[:, 2] < top - float(os.environ.get("CB_HAIR_CM", "13")) / 100))   # mouth corner / nostril / ear shadows were classed hair and dropped (Jade j9)
  cls[hc] = 2
if os.environ.get("CB_SKINCOL"):   # V-neck blouse: neck + upper chest are scan skin even off neck_01 weights (Jade j2 torn chin)
  zs = top - float(os.environ.get("CB_SKIN_DROP_CM", "38")) / 100
  r_, g_, b_ = col[:, 0], col[:, 1], col[:, 2]
  sk = (C3[:, 2] > zs) & (lum > float(os.environ.get("CB_SKINCOL"))) & ((r_ - b_) / np.maximum(lum, 1e-3) > float(os.environ.get("CB_SKIN_WARM", "0.18"))) & (r_ >= g_) & (hn < 0.5) & (cls != 2) & (C3[:, 1] < np.median(C3[hd > 0.5, 1]) - float(os.environ.get('CB_SKIN_FRONT_CM', '1')) / 100)
  cls[sk] = 1; print('CB_SKINCOL', int(sk.sum()), np.percentile(lum[sk], [5, 50, 95]).round(2), np.percentile(lum[(hd > 0.5) & (cls == 1)], [5, 50, 95]).round(2))
if os.environ.get("CB_NECKSKIN"):   # shadowed throat under the chin (neck_01 weighted) read as cloth -> hole under the jaw when posed (Jade j11)
  nk = vw(lambda n: n == 'neck_01')[TV].mean(1)
  r_, g_, b_ = col[:, 0], col[:, 1], col[:, 2]
  ns = (nk > 0.3) & (lum > float(os.environ.get("CB_NECKSKIN"))) & ((r_ - b_) / np.maximum(lum, 1e-3) > 0.15) & (r_ >= g_) & (cls == 3)
  cls[ns] = 1; print('CB_NECKSKIN', int(ns.sum()))
if os.environ.get("CB_COOLCLOTH"):   # navy polo collar on neck_01 weights stayed as 'skin' (David): cool dark texels below the chin = cloth
  zc = top - float(os.environ.get("CB_COOL_DROP_CM", "20")) / 100
  cc = (cls == 1) & (col[:, 2] > col[:, 0] * float(os.environ.get("CB_COOLCLOTH"))) & (lum < 0.4)
  cc &= (C3[:, 2] < zc) | ((C3[:, 2] < top - float(os.environ.get("CB_BACK_DROP_CM", "14")) / 100) & (C3[:, 1] > np.median(C3[hd > 0.5, 1])))   # back collar sits higher
  cls[cc] = 3; print('CB_COOLCLOTH', int(cc.sum()))
  if os.environ.get("CB_DARKCLOTH"):   # shadowed collar texels below the chin
    zd = top - float(os.environ.get("CB_DARK_DROP_CM", "20")) / 100; dc = (cls == 1) & (C3[:, 2] < zd) & (lum < float(os.environ["CB_DARKCLOTH"])) & (C3[:, 1] > np.median(C3[hd > 0.5, 1])); cls[dc] = 3; print('CB_DARKCLOTH', int(dc.sum()))
if os.environ.get("CB_NOTWARM"):   # polo collar with white dots: any not-warm texel low on the neck is cloth (skin has r well above b)
  zc2 = top - float(os.environ.get("CB_COOL_DROP_CM", "20")) / 100; zb2 = top - float(os.environ.get("CB_BACK_DROP_CM", "14")) / 100
  wr = (col[:, 0] - col[:, 2]) / np.maximum(lum, 1e-3); bk = C3[:, 1] > np.median(C3[hd > 0.5, 1]) - float(os.environ.get('CB_NOTWARM_SIDE_CM', '0')) / 100   # SIDE_CM widens the back rule round the sides (polo collar below the ears)
  nw = (cls == 1) & (wr < float(os.environ["CB_NOTWARM"])) & ((C3[:, 2] < zc2) | ((C3[:, 2] < zb2) & bk)); cls[nw] = 3; print('CB_NOTWARM', int(nw.sum()))
if os.environ.get("CB_HEADZONE_CM"):   # short grey hair low on the back of the head rides neck_01/spine weights (hair-luma test off): keep it
  hz = (C3[:, 2] > top - float(os.environ["CB_HEADZONE_CM"]) / 100) & (cls == 3) & (hn < 0.5) & (lum > float(os.environ.get("CB_DARKCLOTH", "0"))) & ~((col[:, 2] >= col[:, 0]) | (lum > float(os.environ.get("CB_HZ_WHITE", "9")))); cls[hz] = 1; print('CB_HEADZONE', int(hz.sum()))
print('CLS_BONE', {n: int((cls == i).sum()) for i, n in enumerate(['other', 'skin', 'hair', 'top', 'bottom', 'shoe'])})
np.savez_compressed(OUT, uv=UV.astype(np.float32), cls=cls, z=C3[:, 2].astype(np.float32), c3=C3.astype(np.float32), names=np.array(['other', 'skin', 'hair', 'top', 'bottom', 'shoe', 'band', 'armskin']))
os._exit(0)
