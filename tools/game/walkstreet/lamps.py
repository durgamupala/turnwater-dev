"""python3 lamps.py <out folder> <piece...> : what lit windows and street lamps throw on walls and paving once it is dark -> <piece>_lamp.ktx2 (one grey picture, sqrt of the light). Straight from every lamp to every dot, no rays: a few seconds a piece."""
import sys, os, json, subprocess, numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
WORK = os.environ.get('WORK', '/home/user/walk/'); TK = '/tmp/lab/out/proof/dl_ktx/x/bin/toktx'; OUT, *PIECES = sys.argv[1:]
LAMPS = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/lamps.json'))  # street lamps: s, height, w
def patches(d): T = d['tri']; _, c = np.unique((d['uv1'] * 65535).round().astype('i8') @ np.array([1, 70000]), return_inverse=True); c = c.reshape(-1); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); return connected_components(coo_matrix((np.ones(len(e)), (c[e[:, 0]], c[e[:, 1]])), shape=(c.max() + 1,) * 2))[1][c]
src = []  # place, way it looks, how strong
for k in ('near', 'far', 'back', 'shut', 'gate', 'home') + (('deep', 'far2', 'rear', 'bram') if os.environ.get('DEEP') else ()):
    if not os.path.exists(f'{WORK}{k}.npz'): print('without the windows of', k); continue
    d = np.load(f'{WORK}{k}.npz'); g = np.char.startswith(d['mats'][d['mat']], 'glass') | np.char.startswith(d['mats'][d['mat']], 'ware'); lab = patches(d)
    for q in np.unique(lab[g]):
        v = np.flatnonzero((lab == q) & g); m = d['pos'][v].mean(0); id_ = (np.sin(m @ [12.9, 78.2, 37.7]) * 43758.5) % 1; size = np.ptp(d['uv0'][v], 0)
        shop = str(d['mats'][d['mat'][v[0]]]).startswith('ware') and size[1] > 1.5  # a shop is always lit, and brighter than a parlour; panes that face each other in a doorway count half, or the door glows
        if id_ > .36 or shop: src.append((*m, *d['nor'][v[0]], size[0] * size[1] * (.6 + .4 * (id_ * 7 % 1)) * .55 * (2.2 if shop else 1) * (.45 if shop and abs(d['nor'][v[0]][1]) > .6 else 1), size[0] * size[1]))
win = np.array(src, 'f4'); print(len(win), 'lit windows', len(LAMPS), 'lamps')
for k in PIECES:
    d = np.load(f'{WORK}{k}.npz'); S = min(d['light'].shape[0], 1024); T = d['tri']; U = d['uv1'] * S - .5; im = Image.fromarray(np.zeros((S, S), 'i4')); dr = ImageDraw.Draw(im)
    e1, e2 = U[T[:, 1]] - U[T[:, 0]], U[T[:, 2]] - U[T[:, 0]]; T = T[np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) > 1e-5]
    for i, t in enumerate(T): dr.polygon([tuple(p) for p in U[t]], fill=i + 1, outline=i + 1)
    I = np.asarray(im); y, x = np.nonzero(I); t = T[I[y, x] - 1]; a, b, c = (U[t[:, j]] for j in range(3)); p = np.stack([x, y], 1); cr = lambda u, v: u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; det = cr(b - a, c - a); det = np.where(np.abs(det) < 1e-6, 1e-6, det); wb = np.clip(cr(p - a, c - a) / det, 0, 1); wc = np.clip(cr(b - a, p - a) / det, 0, 1)
    P = (d['pos'][t[:, 0]] + (d['pos'][t[:, 1]] - d['pos'][t[:, 0]]) * wb[:, None] + (d['pos'][t[:, 2]] - d['pos'][t[:, 0]]) * wc[:, None]).astype('f4'); N = d['nor'][t[:, 0]].astype('f4'); E = np.zeros(len(P), 'f4')
    def add(at, way, power, area, reach):
        near = np.flatnonzero(np.abs(P - at).max(1) < reach); v = at - P[near]; r2 = (v * v).sum(1); r = np.sqrt(r2) + 1e-4; f = np.clip((v * N[near]).sum(1) / r, 0, 1) * .9 + .1 * ((v * N[near]).sum(1) > 0); out = np.clip(-(v @ way) / r, 0, 1) if way is not None else 1; E[near] += power * f * out / (r2 + area) * np.clip(1 - (r / reach) ** 2, 0, 1) ** 2
    for s, h, w, *p in LAMPS: add(np.array([w, -s, h], 'f4'), None, p[0] if p else 1.5, .02 if p else .25, 4. if p else 13.)
    for q in win: add(q[:3] + q[3:6] * .12, q[3:6], q[6], q[7] / 3, 11.)
    pic = np.zeros((S, S), 'f4'); pic[y, x] = E; on = I > 0; r = np.where(on, pic, np.nan)
    import warnings; warnings.simplefilter('ignore')
    for _ in range(4): r = np.where(np.isnan(r), np.nanmean(np.stack([np.roll(r, s, (0, 1)) for s in ((0, 1), (1, 0), (0, -1), (-1, 0))]), 0), r)
    r = np.nan_to_num(r); g = (np.sqrt(np.clip(r / 1.2, 0, 1)) * 255 + .5).astype('u1'); f = f'{WORK}{k}_lamp.png'; Image.fromarray(g).save(f, compress_level=1)
    subprocess.run([TK, '--t2', '--genmipmap', '--encode', 'etc1s', '--clevel', '2', '--qlevel', '160', '--assign_oetf', 'linear', '--assign_primaries', 'none', f'{OUT}/{k}_lamp.ktx2', f], check=True); print(k, 'strongest', round(float(E.max()), 2), os.path.getsize(f'{OUT}/{k}_lamp.ktx2') // 1024, 'KB')
