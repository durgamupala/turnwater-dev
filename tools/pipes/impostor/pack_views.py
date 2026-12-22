"""EXR tiles -> atlases. usage: pack_views.py in_dir out_prefix azimuths frames scale(m) centre_y elev [half]
 A: rgb = sRGB colour (sum of the light groups but the one behind / k), a = coverage          full size
 B: sqrt share of light from right, left, above, front                      half size
 C: sqrt (light from behind / that colour / 4), sqrt share white sky, white ground; a = depth (0..1 = +-scale/2 toward that camera)   half size"""
import sys, os, json, numpy as np; sys.path.insert(0, os.environ.get('PYX', ''))
import OpenEXR; from PIL import Image; from scipy.ndimage import distance_transform_edt
src, out, A, F, scale, cy, elev = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]), float(sys.argv[7]); div = int(sys.argv[8]) if len(sys.argv) > 8 else 2
LG = ['xp', 'xn', 'yp', 'zp', 'zn', 'sky', 'gnd']; W = np.array([0.2126, 0.7152, 0.0722])
T = {}; SAT = float(os.environ.get('SAT', 1))
for f in range(F):
    for a in range(A):
        P = {p.name().split('.')[-1]: next(iter(p.channels.values())).pixels for p in OpenEXR.File(f'{src}/f{f:02d}_a{a:02d}.exr').parts}
        T[f, a] = (P['Combined'][..., 3].astype(np.float32), np.stack([P['Combined_' + g] for g in LG]).astype(np.float32).clip(0), P['Depth'].astype(np.float32))
sky = float(os.environ.get('SKYX', 1))   # 20 for tiles baked before the sky colour fix (light adds linearly, so no new render is needed)
if sky != 1:
    for v in T.values(): v[1][5] *= sky
# the light from behind is kept out of the colour (it is 10x at the outline and would leak into every other light there): BACK
BACK = 4.0; ZN = {kk: v[1][4].copy() for kk, v in T.items()}
for v in T.values(): v[1][4] = 0
R = T[0, 0][0].shape[0]; ds = R // int(os.environ.get('TILE', R))
if ds > 1:   # smaller tiles than rendered: box filter
    bx = lambda x: x.reshape(R // ds, ds, R // ds, ds, -1).mean((1, 3))
    for kk, (al, L, dz) in T.items():
        g = (dz < scale * 4); dd = bx((dz * g)[..., None])[..., 0] / np.maximum(bx(g[..., None].astype(float))[..., 0], 1e-6); dd = np.where(bx(g[..., None].astype(float))[..., 0] > 0, dd, 1e9)
        T[kk] = (bx(al[..., None])[..., 0], np.stack([bx(q_) for q_ in L]), dd)
    ZN = {kk: bx(z)for kk, z in ZN.items()}; R //= ds
tot = np.concatenate([(v[1].sum(0) / np.maximum(v[0], .05)[..., None])[v[0] > .5][::7] for v in T.values()]); k = float(np.percentile(tot, 99.7)); D = scale * 3
At = np.zeros((F * R, A * R, 4), np.uint8); r = R // div; Bt = np.zeros((F * r, A * r, 4), np.uint8); Ct = Bt.copy()
enc = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055); q = lambda x: (x.clip(0, 1) * 255 + .5).astype(np.uint8)
def dil(x, m):
    if not m.any(): return x
    i = distance_transform_edt(~m, return_distances=False, return_indices=True); return x[i[0], i[1]]
def dn(x): return x.reshape(r, div, r, div, -1).mean((1, 3))
for (f, a), (al, L, dz) in T.items():
    m = al > 0.25; al_ = np.maximum(al, 1e-3); c = L.sum(0); col = dil(c / al_[..., None], m); col = col * SAT + (col @ W)[..., None] * (1 - SAT)
    At[f * R:(f + 1) * R, a * R:(a + 1) * R] = np.dstack([q(enc(col / k)), q(al)])
    lg = dn(np.moveaxis(L @ W, 0, 2)); s = lg.sum(2, keepdims=True); al2 = dn(al[..., None])[..., 0]; m2 = al2 > 0.2; zn = dn((ZN[f, a] @ W)[..., None]); lg[..., 4:5] = zn / BACK; sh = np.sqrt(dil(lg / np.maximum(s, 1e-5), m2))
    bad = dz > D + scale; h = (D - dz) / scale + 0.5; ok = ~bad & (al > .06); w = dn(ok[..., None].astype(float))[..., 0]; hh = dn((np.where(ok, h, 0))[..., None])[..., 0] / np.maximum(w, 1e-4); hh = dil(hh, w > 0.01)   # carried on past the outline, so a slanted ray finds thin legs and horns; coverage decides
    Bt[f * r:(f + 1) * r, a * r:(a + 1) * r] = q(sh[..., :4]); Ct[f * r:(f + 1) * r, a * r:(a + 1) * r] = np.dstack([q(sh[..., 4:]), q(hh)])
os.makedirs(os.path.dirname(out), exist_ok=True)
for n, t in zip('ABC', (At, Bt, Ct)): Image.fromarray(t, 'RGBA').save(f'{out}_{n}.png')
json.dump(dict(A=A, F=F, scale=scale, cy=cy, elev=elev, k=k, tile=R, gain=float(os.environ.get('GAIN', 1))), open(f'{out}.json', 'w')); print(out, k, At.shape, Bt.shape)
