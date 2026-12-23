"""Takes trees (and their shadows) that ended up standing in the open river out of the map pictures, and paints the same water there.
Run with the Python that has scipy:  <blender python> river.py <folder of renders>   -> writes *_r.png, which pack.py prefers."""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
R = sys.argv[1].rstrip('/') + '/'
def clean(a, top, s=1):   # a: uint8 picture; top: rows above this are gorge and stay; s: sharpness against the 4440 wide map
    q = a.astype('f4'); r, g, b = q[..., 0], q[..., 1], q[..., 2]; teal = (b > r + 9) & (g > r + 6) & (b > g - 4); teal[:top] = False
    teal = nd.binary_opening(teal, iterations=int(4 * s)); lab, n = nd.label(teal)
    if not n: return a, 0
    size = nd.sum(teal, lab, range(1, n + 1)); water = np.isin(lab, 1 + np.flatnonzero(size > 40000 * s * s)); pad = np.pad(water, 1); pad[0] = pad[-1] = False
    full = nd.binary_fill_holes(water); lum = q.mean(-1); ok = water & (lum > 0)
    def smooth(v, m, sg):
        k = 4; vv, mm = v[::k, ::k] * m[::k, ::k, None], m[::k, ::k].astype('f4'); o = np.stack([nd.gaussian_filter(vv[..., i], sg / k) for i in range(3)], -1) / np.maximum(1e-4, nd.gaussian_filter(mm, sg / k))[..., None]
        return nd.zoom(o, (v.shape[0] / o.shape[0], v.shape[1] / o.shape[1], 1), order=1)[:v.shape[0], :v.shape[1]]
    for _ in range(2): base = smooth(q, ok, 60 * s); ok = water & (lum > base.mean(-1) * .94)
    ok = nd.binary_opening(ok, iterations=2); bad = full & (nd.gaussian_filter((~ok & full).astype('f4'), 2 * s) > .25); bad = nd.binary_dilation(bad, iterations=int(7 * s)) & full
    base = smooth(q, ok & ~bad, 50 * s); hi = q - base; std = hi[ok & ~bad].std(0); rng = np.random.default_rng(3); ns = nd.gaussian_filter(rng.standard_normal(lum.shape).astype('f4'), (.6 * s, 1.6 * s)); ns *= std.mean() / ns.std()
    w = np.minimum(nd.gaussian_filter(bad.astype('f4'), 2.5 * s) * 1.6, 1)[..., None] * full[..., None]; return np.clip(q * (1 - w) + (base + ns[..., None] * .8) * w, 0, 255).astype('u1'), int(bad.sum())
def tiles():
    big = np.zeros((6360, 4440, 3), 'u1')
    for j in range(6):
        for i in range(4): big[j * 1060:(j + 1) * 1060, i * 1110:(i + 1) * 1110] = np.asarray(Image.open(f'{R}m1_{i}_{j}.png').convert('RGB'))
    x0 = 2220; c, n = clean(big[2900:, x0:], 0); big[2900:, x0:] = c; print('tiles', n)
    for j in range(2, 6):
        for i in range(2, 4): Image.fromarray(big[j * 1060:(j + 1) * 1060, i * 1110:(i + 1) * 1110]).save(f'{R}m1_{i}_{j}_r.png')
if __name__ == '__main__':
    tiles()
    if os.path.exists(R + 'm2_wreck.png'): c, n = clean(np.asarray(Image.open(R + 'm2_wreck.png').convert('RGB')), 0, 2); Image.fromarray(c).save(R + 'm2_wreck_r.png'); print('wreck', n)
