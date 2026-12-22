"""tiles -> one sheet for four men: columns man*12+azimuth, rows pitch*24+frame.  pack_soldiers.py in_dir out_prefix [tile gain]
 A rgb sRGB colour of six lights / k, a coverage;  B sqrt shares right left above front;  C sqrt behind ratio/4, sky, ground, a depth (B, C half size)"""
import sys, os, json, numpy as np; sys.path.insert(0, os.environ.get('PYX', ''))
import OpenEXR; from PIL import Image; from scipy.ndimage import distance_transform_edt
src, out = sys.argv[1:3]; R = 72; r = 36; SC = 2.3; D = SC * 3; LG = ['xp', 'xn', 'yp', 'zp', 'zn', 'sky', 'gnd']; W = np.array([.2126, .7152, .0722]); N = 48
A = np.zeros((N * R, N * R, 4), np.uint8); B = np.zeros((N * r, N * r, 4), np.uint8); C = B.copy()
def dil(x, m):
    if not m.any(): return x
    i = distance_transform_edt(~m, return_distances=False, return_indices=True); return x[i[0], i[1]]
dn = lambda x: x.reshape(r, 2, r, 2, -1).mean((1, 3)); q = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8); enc = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
k = float(os.environ.get('K', 1.15))
for man in range(4):
    for e, el in enumerate((20, 42)):
        for f in range(24):
            for a in range(12):
                P = {p.name().split('.')[-1]: next(iter(p.channels.values())).pixels for p in OpenEXR.File(f'{src}/m{man}_f{f:02d}_e{el}_a{a:02d}.exr').parts}
                al = P['Combined'][..., 3].astype(np.float32); L = np.stack([P['Combined_' + g] for g in LG]).astype(np.float32).clip(0); dz = P['Depth'].astype(np.float32); zn = L[4].copy(); L[4] = 0; x, y = (man * 12 + a), (e * 24 + f)
                m = al > .14; c = L.sum(0) / np.maximum(al, 1e-3)[..., None]; lu = c @ W; c = c * (np.clip(lu / max(np.median(lu[al > .6]), 1e-3), .2, 2.2) ** .55)[..., None]; c = dil(c, m); al = np.clip(al * 1.7, 0, 1);   # folds a little deeper than filmed, thin things kept solid
                A[y * R:(y + 1) * R, x * R:(x + 1) * R] = np.dstack([q(enc(c / k)), q(al)])
                lg = dn(np.moveaxis(L @ W, 0, 2)); s = lg.sum(2, keepdims=True); lg[..., 4:5] = dn((zn @ W)[..., None]) / 4; m2 = dn(al[..., None])[..., 0] > .2; sh = np.sqrt(dil(lg / np.maximum(s, 1e-5), m2))
                h = (D - dz) / SC + .5; ok = (dz < D + SC) & (al > .06); w = dn(ok[..., None].astype(float))[..., 0]; hh = dil(dn(np.where(ok, h, 0)[..., None])[..., 0] / np.maximum(w, 1e-4), w > .01)
                B[y * r:(y + 1) * r, x * r:(x + 1) * r] = q(sh[..., :4]); C[y * r:(y + 1) * r, x * r:(x + 1) * r] = np.dstack([q(sh[..., 4:]), q(hh)])
for n, t in zip('ABC', (A, B, C)): Image.fromarray(t, 'RGBA').save(f'{out}_{n}.png')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
json.dump(dict(k=k, scale=SC, cy=1.05, pitch=[20, 42], tile=R, gain=float(os.environ.get('GAIN', 1)), lift=[0] * 20 + [.35, .5, .6, .6], back=[0] * 11 + [.36] * 3 + [0] * 10), open(out + '.json', 'w')); print(out, A.shape)
