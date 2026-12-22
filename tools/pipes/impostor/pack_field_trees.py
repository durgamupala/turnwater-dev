"""pack_field_trees.py in_dir out_prefix : columns 12 azimuths, rows tree*2+pitch. Same channels as pack_soldiers.py, colour kept as filmed"""
import sys, os, json, numpy as np; sys.path.insert(0, os.environ.get('PYX', ''))
import OpenEXR; from PIL import Image; from scipy.ndimage import distance_transform_edt
src, out = sys.argv[1:3]; R = 192; r = 96; LG = ['xp', 'xn', 'yp', 'zp', 'zn', 'sky', 'gnd']; W = np.array([.2126, .7152, .0722]); T = ['oak_v0', 'oak_v1', 'birch_v0', 'alder_v0']; H = len(T) * 2
A = np.zeros((H * R, 12 * R, 4), np.uint8); B = np.zeros((H * r, 12 * r, 4), np.uint8); C = B.copy(); K = .45
def dil(x, m): i = distance_transform_edt(~m, return_distances=False, return_indices=True); return x[i[0], i[1]]
dn = lambda x: x.reshape(r, 2, r, 2, -1).mean((1, 3)); q = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8); enc = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055); M = []
for t, n in enumerate(T):
    M.append(json.load(open(f'{src}/{n}.json')))
    for e, el in enumerate((14, 34)):
        for a in range(12):
            P = {p.name().split('.')[-1]: next(iter(p.channels.values())).pixels for p in OpenEXR.File(f'{src}/{n}_e{el}_a{a:02d}.exr').parts}; al = P['Combined'][..., 3].astype(np.float32); L = np.stack([P['Combined_' + g] for g in LG]).astype(np.float32).clip(0); zn = L[4].copy(); L[4] = 0; y = t * 2 + e
            A[y * R:(y + 1) * R, a * R:(a + 1) * R] = np.dstack([q(enc(dil(L.sum(0) / np.maximum(al, 1e-3)[..., None], al > .25) / K)), q(al)]); sc = M[-1]['scale']; dz = P['Depth'].astype(np.float32); ok = (dz < 4 * sc) & (al > .06); w = dn(ok[..., None].astype(float))[..., 0]; hh = dil(dn(np.where(ok, (3 * sc - dz) / sc + .5, 0)[..., None])[..., 0] / np.maximum(w, 1e-4), w > .01); lg = dn(np.moveaxis(L @ W, 0, 2)); s = lg.sum(2, keepdims=True); lg[..., 4:5] = dn((zn @ W)[..., None]) / 4; sh = np.sqrt(dil(lg / np.maximum(s, 1e-5), dn(al[..., None])[..., 0] > .2)); B[y * r:(y + 1) * r, a * r:(a + 1) * r] = q(sh[..., :4]); C[y * r:(y + 1) * r, a * r:(a + 1) * r] = np.dstack([q(sh[..., 4:]), q(hh)])
for n, t in zip('ABC', (A, B, C)): Image.fromarray(t, 'RGBA').save(f'{out}_{n}.png')
json.dump(dict(k=K, gain=float(os.environ.get('GAIN', 1)), pitch=[14, 34], trees=M), open(out + '.json', 'w')); print(out, A.shape)
