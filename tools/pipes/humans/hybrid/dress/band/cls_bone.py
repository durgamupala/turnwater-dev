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
print('CLS_BONE', {n: int((cls == i).sum()) for i, n in enumerate(['other', 'skin', 'hair', 'top', 'bottom', 'shoe'])})
np.savez_compressed(OUT, uv=UV.astype(np.float32), cls=cls, z=C3[:, 2].astype(np.float32), names=np.array(['other', 'skin', 'hair', 'top', 'bottom', 'shoe', 'band', 'armskin']))
os._exit(0)
