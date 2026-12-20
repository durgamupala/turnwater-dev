# Clean dark photogrammetry flecks on the scan fingers/hands (dark nail-tip wedges, black seam slivers).
#   blender -b -P finger_tex.py -- FIG.glb TEX_IN TEX_OUT   env FT_DARK .55 (texel lum < FT_DARK x local mean -> refill), FT_W .5
# Texels of faces whose finger/hand weight > FT_W are masked (UV raster); outliers get the local masked mean colour + the
# texel's own fine detail scaled down, then feathered.
import bpy, sys, os, numpy as np, cv2
from PIL import Image, ImageDraw
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); me = so.data
Image.MAX_IMAGE_PIXELS = None; T = np.asarray(Image.open(A[1]).convert('RGB')).astype(np.float32) / 255; H, W = T.shape[:2]
gi = {g.index for g in so.vertex_groups if g.name.startswith(('hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))}
vw = np.array([sum(g.weight for g in v.groups if g.group in gi) for v in me.vertices])
uv = me.uv_layers.active.data; m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); n = 0
for p in me.polygons:
  if np.mean(vw[list(p.vertices)]) <= float(E('FT_W', '.5')): continue
  pts = [(uv[li].uv[0] * W, (1 - uv[li].uv[1]) * H) for li in p.loop_indices]; d.polygon(pts, fill=255); n += 1
M = (np.asarray(m) > 0).astype(np.float32)
lum = T @ np.array([.299, .587, .114], np.float32)
med = np.median(lum[M > 0])
# good = skin-like texels (red over blue, not near-black); atlas filler blocks (denim, purple, black) and dark flecks are bad
good = (M > 0) & (T[..., 0] > T[..., 2] + .03) & (lum > float(E('FT_DARK', '.55')) * med)
bad = (M > 0) & ~good
G = good.astype(np.float32); mean = None
for k in (41, 121, 361):  # widen until every bad texel has good neighbours
  den = cv2.blur(G, (k, k)); mk = np.stack([cv2.blur(T[..., c] * G, (k, k)) for c in range(3)], -1) / (den[..., None] + 1e-6)
  mean = mk if mean is None else np.where((den > .05)[..., None] & (mean.sum(-1, keepdims=True) == 0), mk, mean)
  mean = np.where((den > .05)[..., None], mean, mean * 0) if k == 41 else mean
b8 = cv2.morphologyEx(bad.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); bad = (cv2.dilate(b8, np.ones((3, 3), np.uint8)) > 0) & (M > 0)
print('FT good', int(good.sum()), 'bad_raw', int((M > 0).sum() - good.sum()))
hp = T - cv2.GaussianBlur(T, (0, 0), 3)
fill = np.clip(mean + .5 * hp, 0, 1)
a = cv2.GaussianBlur(bad.astype(np.float32), (0, 0), 2)[..., None] * M[..., None]
out = T * (1 - a) + fill * a
Image.fromarray((out * 255 + .5).astype(np.uint8)).save(A[2], quality=95)
print('FINGER_TEX faces', n, 'mask_px', int(M.sum()), 'refilled', int(bad.sum()))
