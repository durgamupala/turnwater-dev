# tone the D body texture to the scan's skin: per-channel ratio of medians (scan skin texels from the class map vs D skin texels)
import bpy, numpy as np, sys
A = sys.argv[sys.argv.index('--') + 1:]; DB, SCANTEX, CLSNPZ, OUT = A[:4]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=DB)
st = bpy.data.images.load(SCANTEX); W, H = st.size; sp = np.empty(W * H * 4, np.float32); st.pixels.foreach_get(sp); sp = sp.reshape(H, W, 4)[..., :3]
d = np.load(CLSNPZ); c = d['uv'].mean(1)[d['cls'] == 1]
s = sp[np.clip((c[:, 1] % 1 * H).astype(int), 0, H - 1), np.clip((c[:, 0] % 1 * W).astype(int), 0, W - 1)]
s = s[(s.mean(1) > 0.06) & (s[:, 0] > s[:, 2] * 1.15)]; print("TONE n", len(s)); ms = np.median(s, 0)
body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
im = next(n.image for m in body.data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] >= 1024)
w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)
# D skin texels: sample at the body's face-centre UVs (head + hands only, the skin-showing parts)
me = body.data; uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
q = px.reshape(h, w, 4)[np.clip((uv[:, 1] % 1 * h).astype(int), 0, h - 1), np.clip((uv[:, 0] % 1 * w).astype(int), 0, w - 1), :3]
q = q[(q.mean(1) > 0.06) & (q[:, 0] > q[:, 2] * 1.15)]; md = np.median(q, 0)
r = ms / md; print('TONE scan', ms.round(3), 'D', md.round(3), 'ratio', r.round(3))
import os
y = px[:, :3] * r[None]
if os.environ.get('TONE_KNEE'):   # hue-preserving soft knee: a hard clip at ratio ~2.7 turned bright hand texels white/pale blue (Jade j15)
  k = float(os.environ['TONE_KNEE']); mx = y.max(1, keepdims=True)
  tgt = np.where(mx > k, k + (1 - k) * np.tanh((mx - k) / (1 - k)), mx); y = y * (tgt / np.maximum(mx, 1e-6))
px[:, :3] = np.clip(y, 0, 1); im.pixels.foreach_set(px.ravel()); im.pack()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False)
print('TONE_DONE', OUT)
