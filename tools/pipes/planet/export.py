# Export the planet maps in the exact form the game's opening reads (public/tex/planet/):
#   albedo.webp (sRGB), normal.webp (tangent, +x east, +y north), clouds.webp (R cover),
#   lights.webp (R intensity, G time the light appears: 0 early .. 1 late, coasts first), mask.webp (R sea, G ice)
#   python3 export.py MAPS_DIR OUT_DIR [W]
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage
M, OUT = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 4096; H = W // 2
os.makedirs(OUT, exist_ok=True)
def ld(f, mode='RGB'): return Image.open(os.path.join(M, f)).convert(mode).resize((W, H), Image.LANCZOS)
src = 'veyra_albedo_8192.jpg' if os.path.exists(os.path.join(M, 'veyra_albedo_8192.jpg')) else 'veyra_albedo_4096.webp'
ld(src).save(os.path.join(OUT, 'albedo.webp'), quality=95, method=6)   # q88 drew 16 px blocks on the dark seas (game thread, 19 Dec)
ld('veyra_normal_4096.webp').save(os.path.join(OUT, 'normal.webp'), quality=90)
cl = np.asarray(ld('veyra_clouds_4096.webp', 'L'))
Image.fromarray(np.stack([cl, cl, cl], -1)).save(os.path.join(OUT, 'clouds.webp'), quality=92, method=6)
mk = np.asarray(ld('veyra_mask_4096.webp'), np.float32) / 255
sea, ice, li = mk[..., 0] > 0.5, mk[..., 1], mk[..., 2]
pad = W // 8; L = np.concatenate([~sea[:, -pad:], ~sea, ~sea[:, :pad]], 1)
cd = ndimage.distance_transform_edt(L)[:, pad:-pad]
t = np.clip(cd / (W / 90), 0, 1) * 0.7 + 0.3 * ndimage.gaussian_filter(np.random.default_rng(5).random((H, W)), W / 400)
t = (t - t.min()) / (t.max() - t.min())
if os.path.exists(os.path.join(M, 'veyra_lights_4096.png')):   # settle.py: towns + when each was settled (best ground first)
  lt = np.asarray(ld('veyra_lights_4096.png'), np.float32) / 255; li, t = lt[..., 0], lt[..., 1]
Image.fromarray((np.stack([li, t * (li > 0.01), np.zeros_like(li)], -1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'lights.webp'), quality=92)
Image.fromarray((np.stack([sea.astype(np.float32), ice, np.zeros_like(ice)], -1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'mask.webp'), quality=92)
print('EXPORT_OK', OUT, W, H)
