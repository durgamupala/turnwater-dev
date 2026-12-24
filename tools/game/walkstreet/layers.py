"""The photos of the walkable street as one stack: python3 layers.py -> detail.ktx2 (rgb = sqrt(colour / its average / 4), a = height), mean.json (the averages, linear). CC0, Poly Haven."""
import sys, json, glob, subprocess, os, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import re
src = open(os.path.dirname(os.path.abspath(__file__)) + '/kit.py').read(); LAYERS = eval(re.search(r'^LAYERS = (\[.*?\])', src, re.M).group(1))
WORK = os.environ.get('WORK', '/home/user/walk/'); N = 1024; TK = '/tmp/lab/out/proof/dl_ktx/x/bin/toktx'; mean = {}; files = []
def lin(p): return (np.asarray(Image.open(p).convert('RGB').resize((N * 2, N * 2)), 'f4') / 255) ** 2.2
half = lambda a: a.reshape(N, 2, N, 2, -1).mean((1, 3))
for i, k in enumerate(LAYERS):
    if k == 'flat': c = np.ones((N, N, 3), 'f4'); h = np.full((N, N), .5, 'f4')
    elif k == 'leaded':  # six by six panes in lead, each a little brighter or darker and set a little askew
        r = np.random.default_rng(4); y, x = np.mgrid[0:N, 0:N] / N * 6; e = np.minimum(np.abs(x - np.round(x)), np.abs(y - np.round(y))); lead = np.clip((.062 - e) / .012, 0, 1); v = r.uniform(.6, 1.5, (6, 6, 1)) * r.uniform(.8, 1.2, (6, 6, 3)); a = r.uniform(-1, 1, (6, 6, 2)) * .5; iy, ix = np.minimum(y.astype(int), 5), np.minimum(x.astype(int), 5)
        c = v[iy, ix] * (1 - lead[..., None]) + .3 * lead[..., None]; h =   .3 + .12 * (a[iy, ix, 0] * (x % 1 - .5) + a[iy, ix, 1] * (y % 1 - .5)); h = h * (1 - lead) + .9 * lead; c = c.astype('f4'); c /= c.mean((0, 1)); h = h.astype('f4')
    elif k == 'slats':  # eight sloping boards to a tile, each light at its lower lip and dark under the next
        y = (np.mgrid[0:N, 0:N][0] / N * 8) % 1; y = 1 - y; c = np.repeat((.45 + .85 * np.clip(y * 1.25, 0, 1) - .75 * np.clip((y - .86) / .1, 0, 1))[..., None], 3, 2).astype('f4'); c /= c.mean(); h = np.clip(y * 1.12, 0, 1); h = np.where(y > .9, (1 - y) * 10 * h, h).astype('f4')
    else:
        c = half(lin(glob.glob(f'/home/user/bk/tx/{k}_Diffuse_2k.*')[0])); m = c.mean((0, 1)); mean[k] = [float(q) for q in m]; c = c / m; g = np.asarray(Image.open(glob.glob(f'/home/user/bk/tx/{k}_Displacement_2k.*')[0]), 'f4'); g = g[..., 0] if g.ndim == 3 else g; g = np.asarray(Image.fromarray(g).resize((N, N), Image.BOX)); lo, hi = np.percentile(g, (.5, 99.5)); h = np.clip((g - lo) / (hi - lo), 0, 1)
    a = np.dstack([np.sqrt(np.clip(c / 4, 0, 1)), h]); p = f'{WORK}l{i:02}.png'; Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype('u1'), 'RGBA').save(p, compress_level=1); files.append(p)  # row 0 is v = 0
json.dump(mean, open(WORK + 'mean.json', 'w'))
subprocess.run([TK, '--t2', '--genmipmap', '--layers', str(len(files)), '--encode', 'etc1s', '--clevel', '2', '--qlevel', '128', '--assign_oetf', 'linear', '--assign_primaries', 'none', WORK + 'detail.ktx2', *files], check=True); print(len(files), 'layers', os.path.getsize(WORK + 'detail.ktx2') // 1024, 'KB')
