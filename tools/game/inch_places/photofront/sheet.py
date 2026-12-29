"""python3 -I sheet.py HOUSE.jpg WALL.jpg DOOR.jpg OUT.png STONE.jpg [CHECK.jpg]: cuts a house front out of real photos into one sheet (1536 x 1024) for front.py.
All three are CC0 (PD12M): HOUSE images/54592f5e-f503-5682-a37e-d39fd431ad42 (shutters), WALL and DOOR: see README.md. Colours are measured against the sunlit white wall in each photo, so the sun goes out; STONE is Poly Haven's large_sandstone_blocks (CC0); shade comes back from our own street (front.py)"""
import sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as G, map_coordinates as MC
rd = lambda f: (np.asarray(Image.open(f).convert('RGB'), 'f4') / 255) ** 2.2
H, W24, W64 = rd(sys.argv[1]), rd(sys.argv[2]), rd(sys.argv[3]); rng = np.random.RandomState(7); WHITE = .60
def size(a, k): im = [Image.fromarray(a[..., c]).resize((max(1, round(a.shape[1] * k)), max(1, round(a.shape[0] * k))), Image.BOX if k < .5 else Image.LANCZOS) for c in range(3)]; return np.dstack([np.asarray(i) for i in im])
S = np.zeros((1024, 1536, 3), 'f4'); RECT = {}
def put(n, a, x, y): S[y:y + a.shape[0], x:x + a.shape[1]] = a; RECT[n] = [x, y, x + a.shape[1], y + a.shape[0]]
ref = np.median(H[420:540, 40:900].reshape(-1, 3), 0); P = H / ref * WHITE
def warp(c, w, h):  # four corners in the photo (tl, tr, br, bl) -> an upright piece
    c = np.array(c, 'f4'); u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); q = [(c[0][i] * (1 - u) + c[1][i] * u) * (1 - v) + (c[3][i] * (1 - u) + c[2][i] * u) * v for i in (0, 1)]; return np.dstack([MC(P[..., k], [q[1], q[0]], order=1) for k in range(3)])
SH = {'a1': [(157, 147), (229, 156), (224, 350), (154, 350)], 'a2': [(428, 147), (499, 136), (494, 343), (421, 343)], 'b1': [(535, 134), (616, 143), (613, 342), (533, 342)], 'b2': [(823, 137), (901, 129), (900, 340), (821, 340)], 'c1': [(964, 131), (1039, 141), (1043, 338), (964, 337)], 'c2': [(1249, 143), (1324, 131), (1329, 340), (1252, 340)], 'd1': [(130, 614), (207, 625), (207, 812), (128, 812)], 'd2': [(409, 625), (481, 614), (479, 863), (405, 863)], 'e1': [(524, 614), (609, 625), (607, 865), (523, 865)]}
if len(sys.argv) > 6:
    im = Image.open(sys.argv[1]).convert('RGB'); d = ImageDraw.Draw(im)
    for D, col in ((SH, 'yellow'),): [d.polygon(q, outline=col) for q in D.values()]
    im.crop((90, 90, 1360, 930)).resize((1905, 1260)).save(sys.argv[6])
# the wall: real pieces of three old walls sewn together along the lines where they differ least
PX = 135; src = []
def add(a, k, boxes, keep=1.):
    b = size(a, k); g = np.dstack([G(b[..., c], 34) for c in range(3)]); m = np.median(b.reshape(-1, 3), 0)
    for x0, y0, x1, y1 in boxes: q = b[y0:y1, x0:x1]; low = np.dstack([G(q[..., c], 30) for c in range(3)]); mean = q.mean((0, 1)); q = q / low * (1 + keep * (low / mean - 1)); src.append(np.clip(1 + (q - 1) * 1.5, .3, 1.5))
add(H, PX / 174, [(20, 318, 960, 428)]); add(W24, PX / 560, [(10, 6, 320, 92), (352, 6, 690, 92), (6, 6, 112, 150)]); add(W64, PX / 1100, [(6, 90, 78, 290), (250, 90, 326, 285)])
gw, gh, p, ov = 1026, 1296, 70, 20; out = np.zeros((gh + p, gw + p, 3), 'f4'); st = p - ov; w8 = np.array([len(q[0]) * len(q) ** .5 for q in src]); w8 = w8 / w8.sum()
for y in range(0, gh, st):
    for x in range(0, gw, st):
        best = None
        for _ in range(46):
            q = src[rng.choice(len(src), p=w8)]; a, b = rng.randint(0, q.shape[0] - p + 1), rng.randint(0, q.shape[1] - p + 1); c = q[a:a + p, b:b + p]; c = c[:, ::-1] if rng.rand() < .5 else c; e = 0
            if x: e += ((c[:, :ov] - out[y:y + p, x:x + ov]) ** 2).sum()
            if y: e += ((c[:ov] - out[y:y + ov, x:x + p]) ** 2).sum()
            if best is None or e < best[0]: best = (e, c)
        c = best[1]; m = np.ones((p, p), 'f4')
        def seam(d):  # cheapest way down
            E = d.copy()
            for i in range(1, p): E[i] += np.minimum(np.minimum(np.r_[9e9, E[i - 1, :-1]], E[i - 1]), np.r_[E[i - 1, 1:], 9e9])
            k = int(E[-1].argmin()); r = [k]
            for i in range(p - 2, -1, -1): lo = max(0, k - 1); k = lo + int(E[i, lo:k + 2].argmin()); r.append(k)
            return np.array(r[::-1])
        if x: r = seam(((c[:, :ov] - out[y:y + p, x:x + ov]) ** 2).sum(2)); m[:, :ov] *= np.clip((np.arange(ov)[None] - r[:, None]) / 3 + .5, 0, 1)
        if y: r = seam(((c[:ov] - out[y:y + ov, x:x + p]) ** 2).sum(2).T); m[:ov] *= np.clip((np.arange(ov)[:, None] - r[None]) / 3 + .5, 0, 1)
        out[y:y + p, x:x + p] = out[y:y + p, x:x + p] * (1 - m[..., None]) + c * m[..., None]
wall = out[:gh, :gw]; wall = wall / wall.mean((0, 1)) * WHITE * np.array([1.02, 1., .955]); X = (np.arange(gw) + .5) / PX; Y = (gh - np.arange(gh) - .5) / PX
def wave(q, *f): r = 0 * q; [r.__iadd__(np.interp(q * k + 40, np.arange(400), rng.rand(400)) * g) for k, g in f]; return r / sum(g for _, g in f)
# rain: down from the ends of every sill, off the cornice; the real streaks under an old window (WALL) give their shape
def sew(L, fade=22):  # pieces side by side in no order, each running out into the next
    h = L[0].shape[0]; a = np.zeros((h, gw + 200, 3), 'f4'); w = np.zeros((1, gw + 200, 1), 'f4'); x, last = -30, -1
    while x < gw:
        k = rng.choice([i for i in range(len(L)) if i != last]); last = k; c = L[k]; n = c.shape[1] - rng.randint(0, 22); c = c[:, :n]; c = np.roll(c, rng.randint(-3, 4), 0) * rng.uniform(.88, 1.1); m = np.minimum(np.clip((np.arange(n) + .5) / fade, 0, 1), np.clip((n - np.arange(n) - .5) / fade, 0, 1))[None, :, None]; a[:, x + 60:x + 60 + n] += c * m; w[:, x + 60:x + 60 + n] += m; x += n - fade
    return (a / np.maximum(w, 1e-4))[:, 60:60 + gw]
layout = json.load(open(__file__.replace('sheet.py', 'layout.json'))); ws = size(W24[1360:1660, 540:1090], .245); lum = ws @ np.array([.3, .6, .1]); real = np.clip(1 - lum / np.percentile(lum, 85), 0, .5); real = real / max(real.max(), .01); dark = np.zeros((gh, gw), 'f4')
for i, w in enumerate(layout['windows']):
    a, b = w['u'] - w['w'] / 2 - .22, w['u'] + w['w'] / 2 + .22; ln = [1.5, 1.1, 1.8, 1.3, .9, 1.6, 1.2, 1.4][i]; x0, x1 = int(a * PX), int(b * PX); y0 = int(gh - (w['v'] - .19) * PX); n = min(gh - y0, int(ln * PX)); q = np.asarray(Image.fromarray(real[:, ::-1] if i % 2 else real).resize((x1 - x0, n), 3)); s = np.clip(wave(X[x0:x1], (7., 1.), (19., 1.), (43., .7)) * 2.4 - .8, 0, 1); f = np.exp(-np.linspace(0, 2.6, n))[:, None]; ends = np.exp(-((X[x0:x1] - a - .07) / .05) ** 2) + np.exp(-((X[x0:x1] - b + .07) / .05) ** 2); dark[y0:y0 + n, x0:x1] += f * (.34 * s + .30 * ends) + q * f * .5
top = np.clip(wave(X, (5., 1.), (13., 1.), (31., .6)) * 2.2 - .7, 0, 1); d_ = (Y.max() - Y)[:, None]; dark += np.exp(-d_ / (.12 + .8 * top[None])) * (.10 + .30 * top[None]); wall = wall * np.exp(-G(dark, 1.0)[..., None] * np.array([.80, .92, 1.10]))
# the foot: damp and moss as they are on DOOR, the wall above its plinth
f = size(W64, PX / 1100 * 1.0); med = np.median(f[60:200, 6:80].reshape(-1, 3), 0); f = f / med; L_, R_ = f[270:326, 2:84], f[270:326, 246:326]; row = sew([L_, R_[:, ::-1], L_[:, ::-1], R_]); hfoot = row.shape[0]; at = gh - int(.52 * PX) - hfoot; mix = np.clip(np.arange(hfoot) / 34, 0, 1)[:, None, None]; wall[at:at + hfoot] = wall[at:at + hfoot] * (1 - mix + mix * np.clip(row, .12, 1.15))

# a few cracks, from the corners of openings as they run in real walls
def crack(u, v, du, dv, n, deep):
    x, y, a = u, v, np.arctan2(dv, du); a0 = a
    for i in range(n):
        a = a0 + (a - a0) * .86 + rng.normal(0, .42); x += np.cos(a) * .012; y += np.sin(a) * .012; c, d = x * PX, gh - y * PX; k = deep * (1 - i / n) ** .6
        X0, Y0 = int(c), int(d)
        if 1 < X0 < gw - 2 and 1 < Y0 < gh - 2: wall[Y0, X0] *= 1 - k; wall[Y0 + 1, X0] *= 1 - k * .45; wall[Y0, X0 + 1] *= 1 - k * .45
crack(6.3 + .70, 1.22, .35, -1, 34, 0.39); crack(1.3 - .70, 4.45, -.3, -1, 60, 0.35); crack(3.8 + .7, 5.95, .5, 1, 75, 0.35); crack(6.3 - .72, 5.95, -.45, 1, 90, 0.32); crack(3.05, 3.3, -.8, .7, 70, 0.39); crack(1.3 + .7, 7.35, .6, -1, 55, 0.28)
wall[at + hfoot:] *= .5; put('wall', size(wall, 2 / 3), 0, 0)
pl = sew([q[333:404] for q in (f[:, 2:80], f[:, 248:324][:, ::-1], f[:, 2:80][:, ::-1], f[:, 248:324])]); l = pl.mean(2, keepdims=True); put('plinth', size((l * np.array([1.05, 1., .9]) + (pl - l) * .45) * .52 + .02, 2 / 3), 0, 870)
x = 1040
for i, (n, c) in enumerate(SH.items()): put('sh_' + n, (lambda a: (lambda l: l + (a - l) * .62)(a @ np.array([.3, .6, .1], 'f4')[:, None]) * .92)(warp(c, 86, 262)), 694 + i % 9 * 92, 4)
# the stone round the windows: every window its own blocks, cut out of a scanned wall of dressed sandstone (STONE), with the joints between them
ST = rd(sys.argv[5]); BL = [(97, 103, 175, 188), (212, 103, 335, 188), (370, 105, 493, 188), (115, 198, 247, 245), (277, 198, 409, 248), (92, 255, 205, 338), (212, 255, 335, 338), (370, 255, 470, 338), (118, 346, 248, 398), (282, 346, 408, 398), (182, 405, 338, 455), (372, 405, 493, 458)]
BLK = []
for a, b, c, d in BL: q = size(ST[int(b * 4.137) + 14:int(d * 4.137) - 14, int(a * 4.137) + 14:int(c * 4.137) - 14], .30); l = G(q @ np.array([.3, .6, .1], 'f4'), .7); gx, gy = np.abs(np.diff(l, axis=1)).mean(), np.abs(np.diff(l, axis=0)).mean(); BLK += [q, np.rot90(q)] if max(gx, gy) / min(gx, gy) < 1.32 else []; print('stone', a, b, round(float(gx / gy), 2))  # chiselled lines read as wood grain: those stones are left out
def block(w, h):  # one stone, w along and h across
    ok = [q for q in BLK if q.shape[1] >= w and q.shape[0] >= h]
    if ok: q = ok[rng.randint(len(ok))]; a, b = rng.randint(0, q.shape[0] - h + 1), rng.randint(0, q.shape[1] - w + 1); q = q[a:a + h, b:b + w]
    else: q = max(BLK, key=lambda q: min(q.shape[1] / w, 1) * q.shape[1]); q = np.dstack([q, q])[..., :3]; q = np.concatenate([q, q[:, ::-1]] * 3, 1); b = rng.randint(0, q.shape[1] - w + 1); q = q[:h, b:b + w] if q.shape[0] >= h else size(q[:, b:b + w], h / q.shape[0])[:h, :w]
    q = q[::rng.choice([-1, 1]), ::rng.choice([-1, 1])]; l = q @ np.array([.3, .6, .1], 'f4'); m = np.median(l); t = q / np.maximum(l[..., None], .004); t = 1 + (t / np.median(t.reshape(-1, 3), 0) - 1) * .55; return np.clip((l / m)[..., None], .3, 1.9) ** .85 * t * np.array([.345, .303, .252]) * rng.uniform(.80, 1.16) * (1 + rng.uniform(-.03, .03, 3))
def strip(w, h, cuts):  # stones in a row, w along; a joint of old mortar between them, the rims worn pale here and there
    a = np.zeros((h, w, 3), 'f4'); at = [0, *[int(w * c) for c in cuts], w]; e = np.minimum(np.arange(h) + .5, h - np.arange(h) - .5)[:, None]; n = G(rng.rand(h, w), 2.2); n = (n - n.min()) / np.ptp(n)
    for x0, x1 in zip(at, at[1:]): a[:, x0:x1] = block(x1 - x0, h)
    a *= (1 + .34 * np.exp(-e / 1.1) * np.clip(n * 2.2 - .7, 0, 1))[..., None]
    for x in at[1:-1]: j = np.exp(-((np.arange(w)[None] + .5 - x - (n - .5) * 2.4) / .85) ** 2)[..., None]; a = a * (1 - j) + j * (np.array([.40, .375, .32]) * (.55 + .5 * n[..., None])); k = np.exp(-((np.arange(w)[None] - .9 - x - (n - .5) * 2.4) / .7) ** 2)[..., None]; a *= 1 - .5 * k
    return a
slots = [(694, 274 + r * 40) for r in range(6)] + [(960, 274 + r * 40) for r in (0, 1)] + [(1226 + c * 0, 274 + r * 40) for r in range(6) for c in (0,)] + [(694 + c * 266, 826 + r * 40) for r in range(4) for c in range(3)]
jy = lambda q: q + rng.uniform(-.05, .05)
for i in range(8):
    put(f'arch_{i}', strip(258, 34, [jy(.2), jy(.42), jy(.6), jy(.8)] if i % 3 else [jy(.33), jy(.68)]), *slots.pop(0))
    a = strip(258, 36, [] if i % 4 else [jy(.6)]); a *= (1 - .45 * np.clip((np.arange(36) - 20) / 16, 0, 1) * np.clip(G(rng.rand(258), 6)[:] * 14 - 6.4, 0, 1)[:, None]).T[..., None]; put(f'sill_{i}', a, *slots.pop(0))
    for k in (0, 1): put(f'jamb_{i}{k}', np.rot90(strip(284, 34, [jy(.3), jy(.66)] if (i + k) % 2 else [jy(.24), jy(.5), jy(.77)])), 694 + (2 * i + k) * 42, 532)
g = np.clip(size(W64[300:1500, 60:640], .11)[:120, :60] / med, .5, 1.1); put('paint', g * np.array([.60, .585, .54]), 1130, 360); put('iron', np.full((16, 16, 3), .02, 'f4'), 1200, 360)
Image.fromarray((np.clip(S, 0, 1) ** (1 / 2.2) * 255 + .5).astype('u1')).save(sys.argv[4]); json.dump(RECT, open(sys.argv[4][:-4] + '.json', 'w'))
# grain for standing close: half a metre of DOOR's plaster, evened out, its edges meet
q = W64[900:1500, 2020:2620] @ np.array([.3, .6, .1], 'f4'); q = q / G(q, 40); t = np.clip(np.abs(np.arange(600) - 299.5) / 300 * 4 - 3, 0, 1); r = np.roll(q, (300, 300), (0, 1)); m = np.maximum(t[:, None], t[None]); q = q * (1 - m) + r * m; q = np.clip((q - q.mean()) * 1.6 + .5, 0, 1); Image.fromarray((q * 255).astype('u1')).resize((256, 256), 3).save(sys.argv[4][:-4] + '_grain.png')
