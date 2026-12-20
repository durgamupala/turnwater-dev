# Pad a scan texture's UV islands outward (push-pull fill of every texel no face covers) so that downsizing to 2K/1K
# for phones does not bleed the empty atlas colour into island borders (grey/blue flecks along seams in game LODs).
#   blender -b -P pad_tex.py -- FIG.glb TEX_IN TEX_OUT        (UVs of the *_scan mesh)
import bpy, sys
import numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
A = sys.argv[sys.argv.index('--') + 1:]; FIG, TI, TO = A[:3]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=FIG)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
img = Image.open(TI).convert('RGB'); W, H = img.size
cov = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(cov); uv = so.data.uv_layers.active.data
for p in so.data.polygons: dr.polygon([(uv[li].uv[0] * W, (1 - uv[li].uv[1]) * H) for li in p.loop_indices], fill=255, outline=255)
m = (np.asarray(cov) > 0).astype(np.float32); a = np.asarray(img).astype(np.float32)
# push: mask-weighted pyramid; pull: fill holes from coarser levels
lv = [(a * m[..., None], m)]
while min(lv[-1][1].shape) > 4:
  c, w = lv[-1]; h2, w2 = c.shape[0] // 2 * 2, c.shape[1] // 2 * 2; c, w = c[:h2, :w2], w[:h2, :w2]
  c = c.reshape(h2 // 2, 2, w2 // 2, 2, 3).sum((1, 3)); w = w.reshape(h2 // 2, 2, w2 // 2, 2).sum((1, 3)); lv.append((c, w))
fill = lv[-1][0] / np.maximum(lv[-1][1], 1e-6)[..., None]
for c, w in reversed(lv[:-1]):
  up = np.repeat(np.repeat(fill, 2, 0), 2, 1); up = np.pad(up, ((0, c.shape[0] - up.shape[0]), (0, c.shape[1] - up.shape[1]), (0, 0)), mode='edge')
  own = c / np.maximum(w, 1e-6)[..., None]; k = np.clip(w, 0, 1)[..., None]; fill = own * k + up * (1 - k)
out = np.where(m[..., None] > 0, a, fill)
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(TO, quality=95)
print('PAD_TEX', TO, 'covered %.1f%%' % (100 * m.mean()))
