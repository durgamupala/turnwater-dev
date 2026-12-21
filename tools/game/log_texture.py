"""Charred-log textures for the camp fire (game/src/world/campfire.ts): Poly Haven bark (CC0) burning toward one end.

  python3 tools/game/log_texture.py BARK_DIFF.jpg BARK_NOR_GL.jpg OUT_DIR

Layout: u = round the log, v = along it (0 = cool outer end, 1 = the end in the fire). Bark (v < 0.3) chars through a
scorched band into black, crazed charcoal (alligator checks from a stretched voronoi, as wood really cracks across the
grain) with grey ash skin on the hottest blocks; the glow map holds only the deepest checks and an ember speckle near
v = 1, so the hot end glows in grains, not as a drawn net. Writes campfire_log_col.webp, _nrm.webp, _glow.webp (512x1024).
"""
import sys, numpy as np
from PIL import Image
diff, nor, out = sys.argv[1:4]; W, H = 512, 1024
rng = np.random.default_rng(5)
bark = np.asarray(Image.open(diff).convert('RGB').resize((W, W)), np.float32) / 255; bark = np.concatenate([bark, bark], 0)   # 1 m of bark tiled along
bn = np.asarray(Image.open(nor).convert('RGB').resize((W, W)), np.float32) / 255; bn = np.concatenate([bn, bn], 0)
v = (np.arange(H)[:, None] + 0.5) / H * np.ones((1, W)); u = (np.arange(W)[None, :] + 0.5) / W * np.ones((H, 1))
def noise(scale, seed):   # smooth value noise via upsampled random grid, wraps in u
  g = np.random.default_rng(seed).random((int(H / W * scale) + 2, scale + 1)); g[:, -1] = g[:, 0]
  im = Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC); return np.asarray(im, np.float32) / 255
n1, n2, n3 = noise(8, 1), noise(24, 2), noise(64, 3)
# alligator checks: voronoi blocks ~2x longer round the log than along it (cracks run across the grain)
P = rng.random((420, 2)) * [W, H]; d1 = np.full((H, W), 1e9, np.float32); d2 = d1.copy(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
for px, py in P:
  dx = np.abs(xx - px); dx = np.minimum(dx, W - dx) * 0.6; dy = (yy - py) * 1.0; d = dx * dx + dy * dy
  m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1)
edge = np.sqrt(d2) - np.sqrt(d1); crack = np.clip(1 - edge / 3.0, 0, 1)
char = np.clip((v - 0.1 - 0.12 * (n1 - 0.5)) / 0.25, 0, 1)                    # bark -> char along the log, ragged front
scorch = np.clip(1 - np.abs(v - 0.12 - 0.12 * (n1 - 0.5)) / 0.1, 0, 1)         # brown scorched band at the front
charcol = (0.035 + 0.05 * n2)[..., None] * np.array([1.0, 0.96, 0.92]) * (1 - 0.7 * crack)[..., None]
ash = np.clip((v - 0.7) / 0.3, 0, 1) * (n3 > 0.66) * (1 - crack) * np.clip((n2 - 0.35) / 0.3, 0, 1)
charcol = charcol * (1 - ash[..., None]) + (0.28 + 0.1 * n3)[..., None] * ash[..., None]
bk = bark * (1 - 0.55 * scorch[..., None]) * np.array([1.0, 0.92, 0.85]) ** scorch[..., None]
col = bk * (1 - char[..., None]) + charcol * char[..., None]
# normals: bark relief where it's bark, check relief where it's char
hgt = np.clip(edge / 4, 0, 1); gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 2; gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 2
cn = np.stack([-gx, -gy, np.ones_like(gx)], -1); cn /= np.linalg.norm(cn, axis=-1, keepdims=True); cn = cn * 0.5 + 0.5
nrm = bn * (1 - char[..., None]) + cn * char[..., None]
hot = np.clip((v - 0.8) / 0.18, 0, 1) ** 1.5
glow = hot * np.clip(crack ** 3 * (n2 > 0.45) + np.clip((n3 - 0.6) / 0.15, 0, 1) * 0.8 * (1 - ash), 0, 1)
for name, a in (('col', col), ('nrm', nrm), ('glow', np.repeat(glow[..., None], 3, -1))):
  Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{out}/campfire_log_{name}.webp', quality=88, method=6)
print('ok')
