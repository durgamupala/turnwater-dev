"""The photos of the walkable street as one stack: python3 layers.py -> detail.ktx2 (rgb = sqrt(colour / its average / 4), a = height), mean.json (the averages, linear). CC0, Poly Haven."""
import sys, json, glob, subprocess, os, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import re
src = open(os.path.dirname(os.path.abspath(__file__)) + '/kit.py').read(); LAYERS = eval(re.search(r'^LAYERS = (\[.*?\])', src, re.M).group(1))
WORK = os.environ.get('WORK', '/home/user/walk/'); N = 1024; TK = '/tmp/lab/out/proof/dl_ktx/x/bin/toktx'; mean = {}; files = []
def lin(p): return (np.asarray(Image.open(p).convert('RGB').resize((N * 2, N * 2)), 'f4') / 255) ** 2.2
FILM = os.environ.get('FILM', '1') == '1'; from film import film  # the animated-film look; FILM=0 = the photos as they are
KINDS = dict(large_sandstone_blocks='stone', rough_plaster_broken='plaster', damaged_plaster='plaster', worn_plaster_wall='plaster', castle_brick_07='brick', clay_roof_tiles_02='tiles', roof_tiles_14='tiles', clay_roof_tiles_03='tiles', roof_slates_02='tiles', weathered_planks='wood', brown_planks_09='wood', cobblestone_floor_01='cobble', brown_mud_leaves_01='earth', painted='paint', worn_rock_natural_01='slab', scuffed_cement='slab')
TILE = [1, 2.6, 3, 3.6, 3.6, 2.2, 2.4, 2.6, 2.2, 3, 1.4, 1.6, 2.7, 1.02, 2, .88, 1.2, 1.5, 1.5]  # metres a tile, as in baked.ts
half = lambda a: a.reshape(N, 2, N, 2, -1).mean((1, 3))
def setts(rows=20, seed=11):
    """our own cobbles, 3.6 m a tile: rows of worn setts across the street. Every row is a strip of its own and comes round by itself, so that the game can slide each row along by another amount and never shows the same stones twice"""
    M = N * 2; r = np.random.default_rng(seed); f = np.hypot(np.fft.fftfreq(M)[:, None], np.fft.fftfreq(M)[None]) * M
    def noise(size): a = np.fft.ifft2(np.fft.fft2(r.standard_normal((M, M))) * np.exp(-(f / size) ** 2)).real; return (a / a.std()).astype('f4')
    v, u = ((np.mgrid[0:M, 0:M] + .5) / M * 3.6).astype('f4'); H = 3.6 / rows; row = (v / H).astype(int); y = v - row * H; wob, wob2 = noise(28), noise(28); px = u + .006 * wob; py = y - H / 2 + .0045 * wob2
    rock = lin(glob.glob('/home/user/bk/tx/worn_rock_natural_01_Diffuse_2k.*')[0]).mean(2); rock /= rock.mean(); rel = np.asarray(Image.open(glob.glob('/home/user/bk/tx/worn_rock_natural_01_Displacement_2k.*')[0]), 'f4'); rel = rel if rel.ndim == 2 else rel[..., 0]; rel = np.asarray(Image.fromarray(rel).resize((M, M))); rel = (rel - rel.mean()) / rel.std(); iy, ix = np.mgrid[0:M, 0:M]
    c = np.zeros((M, M, 3), 'f4'); h = np.zeros((M, M), 'f4'); sand = noise(260); clod = noise(60)
    for j in range(rows):
        w = r.uniform(.125, .25, 40); n = int(np.searchsorted(np.cumsum(w), 3.6)); w = w[:n] * 3.6 / w[:n].sum(); b = np.concatenate([[0], np.cumsum(w)]); s = slice(j * M // rows, (j + 1) * M // rows) if M % rows == 0 else (row[:, 0] == j); x = (px[s] % 3.6); k = np.clip(np.searchsorted(b, x, 'right') - 1, 0, n - 1)
        one = lambda lo, hi: r.uniform(lo, hi, n).astype('f4')[k]; hw = (w / 2).astype('f4')[k]; lx = x - (b[:-1] + w / 2).astype('f4')[k]; ly = py[s] - one(-.007, .007); ex, ey, rad = hw - one(.004, .011), H / 2 - one(.008, .018), one(.022, .045)
        qx, qy = np.abs(lx) - ex + rad, np.abs(ly) - ey + rad; d = -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad)  # metres inside the stone's outline
        t = np.clip(d / one(.022, .04), 0, 1); dome = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)); on = np.clip(d / .003 + .5, 0, 1); oy, ox = r.integers(0, M, n)[k], r.integers(0, M, n)[k]; g, e = rock[(iy[s] + oy) % M, (ix[s] + ox) % M], rel[(iy[s] + oy) % M, (ix[s] + ox) % M]
        top = .50 + one(-.13, .13) + .26 * dome + one(-.9, .9) * lx + one(-.9, .9) * ly + .035 * e; low = .20 + .035 * sand[s] + .05 * clod[s]; h[s] = np.where(on > .5, np.maximum(top * on + low * (1 - on), low), low)
        tone = one(.70, 1.28) * (.62 + .42 * dome) * np.clip(1 + .55 * (g - 1), .4, 1.7) * (1 + .04 * e); hue = one(-1, 1); stone = tone[..., None] * np.stack([1.02 + .035 * hue, np.ones_like(hue), .96 - .05 * hue], -1); dirt = (.40 + .07 * sand[s] + .06 * clod[s])[..., None] * np.array([1.10, 1., .80]); c[s] = stone * on[..., None] + dirt * (1 - on[..., None])
    return half(c).astype('f4'), np.clip(half(h[..., None])[..., 0], 0, 1).astype('f4')
for i, k in enumerate(LAYERS):
    if k == 'flat':  # awnings and small painted things: a hint of cloth
        r = np.random.default_rng(3); y, x = np.mgrid[0:N, 0:N] / N * 2 * np.pi; w = np.sin(x * 128) * np.sin(y * 128); s = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * np.exp(-np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None]) ** 2 * (N / 6) ** 2)).real; s /= s.std(); c = np.repeat((1 + .05 * w + .06 * s)[..., None], 3, 2).astype('f4'); h = (.5 + .06 * w).astype('f4')
    elif k == 'leaded':  # six by six panes in lead, each a little brighter or darker and set a little askew
        r = np.random.default_rng(4); y, x = np.mgrid[0:N, 0:N] / N * 6; e = np.minimum(np.abs(x - np.round(x)), np.abs(y - np.round(y))); lead = np.clip((.062 - e) / .012, 0, 1); v = r.uniform(.6, 1.5, (6, 6, 1)) * r.uniform(.8, 1.2, (6, 6, 3)); a = r.uniform(-1, 1, (6, 6, 2)) * .5; iy, ix = np.minimum(y.astype(int), 5), np.minimum(x.astype(int), 5)
        c = v[iy, ix] * (1 - lead[..., None]) + .3 * lead[..., None]; h =   .3 + .12 * (a[iy, ix, 0] * (x % 1 - .5) + a[iy, ix, 1] * (y % 1 - .5)); h = h * (1 - lead) + .9 * lead; c = c.astype('f4'); c /= c.mean((0, 1)); h = h.astype('f4')
    elif k == 'slats':  # fourteen sloping boards to a tile, each light at its lower lip and dark under the next
        r = np.random.default_rng(5); yy = np.mgrid[0:N, 0:N][0] / N * 14; y = 1 - yy % 1; board = r.uniform(.86, 1.12, 14)[yy.astype(int) % 14]; q = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * np.exp(-(np.fft.fftfreq(N)[:, None] * N / 150) ** 2 - (np.fft.fftfreq(N)[None] * N / 6) ** 2)).real; q /= q.std(); c = np.repeat(((.74 + .34 * y - .62 * np.clip((y - .84) / .1, 0, 1)) * board * (1 + .07 * q))[..., None], 3, 2).astype('f4'); c /= c.mean(); h = np.clip(y * 1.12, 0, 1); h = np.where(y > .9, (1 - y) * 10 * h, h).astype('f4')
    elif k == 'painted':  # old oil paint on wood: grain that runs upward shows through, brush strokes, and chips down to the bare wood
        r = np.random.default_rng(7); fy, fx = np.fft.fftfreq(N)[:, None] * N, np.fft.fftfreq(N)[None] * N
        def grain(along, across, low=0): a = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * np.exp(-(fy / along) ** 2 - (fx / across) ** 2) * (np.hypot(fx, fy) >= low)).real; return (a / a.std()).astype('f4')  # comes round without a seam
        g, s, big, bit = grain(5, 160, 12), grain(16, 420, 60), grain(5, 7, 1), grain(22, 60, 4); chip = np.clip((big * .62 + bit * .55 + g * .22 - 1.62) / .12, 0, 1); rim = np.clip((big * .62 + bit * .55 + g * .22 - 1.42) / .2, 0, 1) * (1 - chip)
        c = np.repeat((1 + .07 * g + .05 * s + .05 * big - .22 * rim)[..., None], 3, 2); c = c * (1 - chip[..., None]) + chip[..., None] * np.array([1.75, 1.5, 1.2]) * (1 + .16 * s + .1 * g)[..., None]; c = np.clip(c, .1, 3.9).astype('f4'); c /= c.mean((0, 1)); h = np.clip(.72 + .035 * g + .03 * s - .34 * chip, 0, 1).astype('f4')
    else:
        c = half(lin(glob.glob(f'/home/user/bk/tx/{k}_Diffuse_2k.*')[0])); m = c.mean((0, 1)); mean[k] = [float(q) for q in m]; c = c / m; g = np.asarray(Image.open(glob.glob(f'/home/user/bk/tx/{k}_Displacement_2k.*')[0]), 'f4'); g = g[..., 0] if g.ndim == 3 else g; g = np.asarray(Image.fromarray(g).resize((N, N), Image.BOX)); lo, hi = np.percentile(g, (.5, 99.5)); h = np.clip((g - lo) / (hi - lo), 0, 1)
    if k in ('worn_rock_natural_01', 'scuffed_cement'):  # soft photos: more of their own light and dark, and dirt in the hollows, or a stone looks like card
        g = c.mean(2, keepdims=True); c = (g + (c - g) * .6) ** (1.5 if k[0] == 'w' else 2.6) * (.45 + 1.1 * h[..., None]); c /= c.mean((0, 1)); c = c.astype('f4')
    if k == 'cobblestone_floor_01' and FILM: c, h = setts(); c /= c.mean((0, 1))  # the photo only lends its average colour
    elif FILM and k in KINDS: c, h = film(c, h, TILE[i], KINDS[k]); c /= c.mean((0, 1))
    a = np.dstack([np.sqrt(np.clip(c / 4, 0, 1)), h]); p = f'{WORK}l{i:02}.png'; Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype('u1'), 'RGBA').save(p, compress_level=1); files.append(p)  # row 0 is v = 0
json.dump(mean, open(WORK + 'mean.json', 'w'))
subprocess.run([TK, '--t2', '--genmipmap', '--layers', str(len(files)), '--encode', 'etc1s', '--clevel', '2', '--qlevel', '128', '--assign_oetf', 'linear', '--assign_primaries', 'none', WORK + 'detail.ktx2', *files], check=True); print(len(files), 'layers', os.path.getsize(WORK + 'detail.ktx2') // 1024, 'KB')
