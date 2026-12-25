"""the film look, painted and shaped on a finished man, after sbake.py and touch.py: larger, lit eyes, softer skin, and beards that end in hairs instead of a cut edge.   look.py out_a a|b|c
Goes from film_bake.png and bake0..2.json (kept the first time), so it can be run again."""
import json, os, shutil, sys, numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
D, MAN = sys.argv[1], sys.argv[2]; GROW = .19
IRIS = dict(a=(.045, .075, .10), b=(.062, .058, .026), c=(.05, .024, .010)); COLOUR = dict(a=(.115, .105, .095), b=(.075, .042, .022), c=(.05, .027, .014)); STUB = dict(a=.30, b=.16, c=.55)
for k in (0, 1, 2):
    if not os.path.exists(f'{D}/bake{k}.json'): shutil.copy(f'{D}/film{k}.json', f'{D}/bake{k}.json')
if not os.path.exists(D + '/film_bake.png'): shutil.copy(D + '/film.png', D + '/film_bake.png')
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4); srgb = lambda s: np.where(s <= .0031308, s * 12.92, 1.055 * np.maximum(s, 1e-9) ** (1 / 2.4) - .055)
f0 = json.load(open(D + '/bake0.json'))['parts']; I = np.asarray(Image.open(D + '/film_bake.png').convert('RGBA')).astype('f4') / 255; SZ = I.shape[0]; C = lin(I[..., :3]); A = I[..., 3].copy()
rng = np.random.default_rng(4); HAIR = rng.random(4096)
def spread(part, pad):
    """for every spot of the picture that belongs to this part: where on him it lies and which way it looks"""
    P, N, U, F = (np.array(part[k]) for k in ('P', 'N', 'UV', 'F')); X = np.zeros((SZ, SZ, 3), 'f4'); M = np.zeros((SZ, SZ, 3), 'f4'); T = np.full((SZ, SZ), -1); K = np.zeros((SZ, SZ), bool)
    for n, t in enumerate(F):
        u = U[t] * SZ - .5; a = np.clip(np.floor(u.min(0)).astype(int) - pad, 0, SZ); b = np.clip(np.ceil(u.max(0)).astype(int) + pad + 1, 0, SZ); x, y = np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1])); m = np.array([u[1] - u[0], u[2] - u[0]]).T; d = np.linalg.det(m)
        if abs(d) < 1e-9: continue
        w = np.einsum('ij,jhw->ihw', np.linalg.inv(m), np.stack([x - u[0, 0], y - u[0, 1]])); w = np.stack([1 - w[0] - w[1], w[0], w[1]]); e = w.min(0); ok = (e > -pad / max(1, abs(d) ** .5)) & ((e >= 0) | ~K[y, x])
        X[y[ok], x[ok]] = np.einsum('ihw,ij->hwj', w, P[t])[ok]; M[y[ok], x[ok]] = np.einsum('ihw,ij->hwj', w, N[t])[ok]; T[y[ok], x[ok]] = n; K[y[ok], x[ok]] |= (e >= 0)[ok]
    return X, M, T, T >= 0
def blur(I, w, n):
    n |= 1; h = n // 2; I = I * w[..., None]; w = w.astype('f4')[..., None]
    for _ in range(3):
        for ax in (0, 1): I, w = ((lambda c: (np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(c.shape[ax] - n), ax)) / n)(np.cumsum(np.pad(q, [(h + 1, h) if k == ax else (0, 0) for k in range(3)]), axis=ax, dtype='f8')) for q in (I, w))
    return I / np.maximum(w, 1e-6)
E = np.array(f0['Human.high-poly']['P']); EYE = {s: (lambda q: np.array([(q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2, q[:, 2].max()]))(E[E[:, 0] * s > 0]) for s in (1, -1)}; print('eyes', EYE[1].round(4))
# ---- his skin: one colour more than many, less orange, a little blood in cheeks, nose and ears
X, N, T, K = spread(f0['Human'], 3); head = K & (X[..., 1] > EYE[1][1] - .20) & (np.abs(X[..., 0]) < .12); ys, xs = np.nonzero(head); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; box = np.s_[y0:y1, x0:x1]
x, q = X[box], C[box]; h = head[box]; r = np.minimum(*(np.hypot(x[..., 0] - e[0], (x[..., 1] - e[1]) * 1.4) for e in EYE.values())); soft = blur(q, h, 25); w = (h * .55 * sm(.018, .034, r) * (1 - .8 * np.exp(-(np.hypot(x[..., 0] / 1.6, x[..., 1] - EYE[1][1] + .073) / .012) ** 2)))[..., None]; q = q * (1 - w) + soft * w
l = q.mean(2, keepdims=True); q = l + (q - l) * .84; q = q * [.97, 1.01, 1.06]; med = np.median(l[h]); q = np.where(l > med, q * (np.maximum(l, 1e-4) / med) ** -.35, q)
ck = sum(np.exp(-(((x[..., 0] - s * .043) / .019) ** 2 + ((x[..., 1] - EYE[1][1] + .037) / .017) ** 2)) for s in (1, -1)) * sm(.06, .1, x[..., 2]); ns = np.exp(-((x[..., 0] / .014) ** 2 + ((x[..., 1] - EYE[1][1] + .04) / .013) ** 2)) * sm(.13, .16, x[..., 2]); q = q * (1 + (.10 * ck + .13 * ns)[..., None] * [.55, -.38, -.42])
# ---- his beard: its edge breaks up into hairs, and under it lies stubble
B = f0['beard']; bP = np.array(B['P']); bF = np.array(B['F']); key = np.round(bP, 5); _, idx = np.unique(key, axis=0, return_inverse=True); idx = idx.ravel(); ed = {}
for t in bF:
    for a, b in ((0, 1), (1, 2), (2, 0)): k = tuple(sorted((idx[t[a]], idx[t[b]]))); ed.setdefault(k, []).append((bP[t[a]], bP[t[b]]))
rim = [v[0] for v in ed.values() if len(v) == 1]; print('beard rim', len(rim), 'of', len(ed))
def to(p, S):
    o = np.full(len(p), 9.)
    for a, b in S: d = b - a; t = np.clip(((p - a) @ d) / max(d @ d, 1e-12), 0, 1); o = np.minimum(o, np.linalg.norm(p - a - t[:, None] * d, axis=1))
    return o
def feather(part, S, deep, cut=True):
    X, _, _, K = spread(part, 2); k = K; p = X[k].astype(float); e = to(p, S); ang = np.arctan2(p[:, 0], p[:, 2] - .06); n = HAIR[(np.floor(ang * 210 + p[:, 1] * 60).astype(int)) % 4096] * .65 + HAIR[(np.floor(ang * 90 - p[:, 1] * 140).astype(int) + 700) % 4096] * .35; A[k] = A[k] if not cut else np.where(e < deep, np.minimum(A[k], sm(.15, .5, e / deep - n * .62 + .32)), np.maximum(A[k], .0)); m = np.array(COLOUR[MAN]); s_ = HAIR[(np.floor(ang * 260 + p[:, 1] * 90).astype(int)) % 4096]; t_ = HAIR[(np.floor(ang * 60 + p[:, 1] * 45).astype(int) + 99) % 4096]; C[k] = m * (.62 + .55 * s_ + .22 * t_)[:, None]; return m   # one colour in fine strands, no patches
hair = feather(B, rim, .019)
feather(f0['tash'], rim[:1], .01, False)
p = x[h].astype(float); d = np.min([np.linalg.norm(p[:, None] - bP[bF].mean(1)[None, i::8], axis=2).min(1) for i in range(8)], axis=0); u = sm(.020, .004, d) * (.75 + .5 * HAIR[(np.floor(p[:, 0] * 2600) * 31 + np.floor(p[:, 1] * 2600) * 17).astype(int) % 4096]); c = q[h]; q[h] = c * (1 - np.clip(u * STUB[MAN], 0, 1)[:, None]) + (hair * .75 + c * .12) * np.clip(u * STUB[MAN], 0, 1)[:, None]; C[box] = np.where(h[..., None], q, C[box])
LID = np.median(C[box][h & (r > .012) & (r < .020)], axis=0); UP, LO = .60, -.93
# ---- his hands: the colour of his face, darker and redder over the joints and between the fingers
import re
rest = json.load(open(D + '/bake0.json'))['rest']; fc = np.median(C[box][h & (x[..., 2] > .10) & (x[..., 1] < EYE[1][1] - .01) & (x[..., 1] > EYE[1][1] - .06) & (np.abs(x[..., 0]) > .02)], axis=0)
for s, g in ((1, 'l'), (-1, 'r')):
    k = K & (X[..., 0] * s > rest['hand_l'][0] - .03); p = X[k].astype(float); n = N[k]; c = C[k]; m = np.median(c, axis=0); print('hand', g, m.round(3), 'face', fc.round(3)); c = c * (fc * .90 / m); J_ = {a: np.array(b) for a, b in rest.items() if re.search('_0[123]_' + g, a)}
    for a, q in J_.items():
        i = a.split('_')[1]; d = np.linalg.norm(p - q, axis=1); out = (n * (p - q)).sum(1) / np.maximum(d, 1e-5); w = np.exp(-(d / (.013 if i == '01' else .010)) ** 2) * (out > .3); c = c * (1 - (.42 * w)[:, None] * [.45, 1., 1.05])   # blood under thin skin
        nx = J_.get(a.replace(i, '0%d' % (int(i) + 1)))
        if nx is not None: u = (nx - q) / np.linalg.norm(nx - q); al = (p - q) @ u; ln = np.linalg.norm(p - q - al[:, None] * u, axis=1) < .016; c = c * (1 - .34 * (ln * np.exp(-((al - .0) / .0013) ** 2)))[:, None]   # the fold in the skin at the joint
    for f1, f2 in (('index', 'middle'), ('middle', 'ring'), ('ring', 'pinky')):   # the shade between two fingers
        for i in '01', '02':
            j = '0%d' % (int(i) + 1); a0, a1 = ((J_[f'{f1}_{e}_{g}'] + J_[f'{f2}_{e}_{g}']) / 2 for e in (i, j)); wd = (J_[f'{f2}_{i}_{g}'] - J_[f'{f1}_{i}_{g}']); wd = wd / np.linalg.norm(wd); u = (a1 - a0); l_ = np.linalg.norm(u); u = u / l_; al = (p - a0) @ u; c = c * (1 - .55 * np.exp(-(((p - a0) @ wd) / .0024) ** 2) * ((al > -.004) & (al < l_ + .004) & (np.linalg.norm(p - a0 - al[:, None] * u, axis=1) < .02)))[:, None]
    C[k] = c
# ---- his eyes: light whites, a clear iris with a dark rim, and the sky in them
X, N, T, K = spread(f0['Human.high-poly'], 2)
for s in (1, -1):
    c = EYE[s]; k = K & (X[..., 0] * s > 0); p = X[k]; r = np.hypot(p[:, 0] - c[0], p[:, 1] - c[1]); R = .0080; t = r / R; front = p[:, 2] > c[2] - .012; white = np.array([.36, .325, .29]) * (1 - .62 * sm(-.001, .008, p[:, 1] - c[1]))[:, None]; iris = np.array(IRIS[MAN]) * (.55 + .9 * sm(.35, .8, t) * (1 - .45 * sm(-.002, .005, p[:, 1] - c[1])))[:, None] * (1 - .8 * sm(.84, 1., t))[:, None]; iris = np.where((t < .47)[:, None], .006, iris); w = sm(1.06, .97, t)[:, None]; o = white * (1 - w) + iris * w; g = sm(.42, .30, np.hypot(p[:, 0] - c[0] + .34 * R, p[:, 1] - c[1] - .30 * R) / R)[:, None]; o = o * (1 - g) + g * .98; dx = (p[:, 0] - c[0]) / R; dy = (p[:, 1] - c[1]) / R; up = UP - .22 * dx ** 2; lo = LO + .20 * dx ** 2; edge = np.minimum(up - dy, dy - lo)   # his lids rest on the iris: a white ring all round it is a stare
    lid = LID * np.where(dy > 0, .80, .95)[:, None]; o = np.where((edge < 0)[:, None], lid, o * (1 - .55 * sm(.30, .0, up - dy))[:, None]); o = o * (1 - .82 * np.exp(-((dy - up - .04) / .075) ** 2) - .35 * np.exp(-((dy - lo) / .07) ** 2)).clip(0, 1)[:, None]
    C[k] = np.where(front[:, None], o, C[k]); print('eye', s, int((front & (t < 1)).sum()), 'spots')
Image.fromarray((np.dstack([srgb(np.clip(C, 0, 1)), A]).clip(0, 1) * 255 + .5).astype('u1')).save(D + '/film.png')
# ---- and larger: everything round an eye moves away from its middle, lids, lashes and brows with it
for k in (0, 1, 2):
    f = json.load(open(f'{D}/bake{k}.json'))
    for n, v in f['parts'].items():
        if n in ('beard', 'tash'): P = np.array(v['P'], float); q = P - [0, EYE[1][1] - .05, .02]; q[:, 1] *= .8; v['N'] = (q / np.linalg.norm(q, axis=1, keepdims=True)).tolist()
        if n not in ('Human', 'Human.high-poly', 'Human.eyebrow'): continue
        P = np.array(v['P'], float); o = P.copy()
        for s, c in EYE.items(): d = P[:, :2] - c[:2]; r = np.hypot(d[:, 0], d[:, 1]); w = GROW * np.exp(-(r / .021) ** 2) * (P[:, 2] > .07); o[:, :2] += d * w[:, None]
        v['P'] = o.tolist()
    # the moustache: a full walrus past the corners of his mouth, thick, drooping, thin at its ends (never the short one under the nose)
    v = f['parts']['tash']; P = np.array(v['P'], float); H = np.array(f['parts']['Human']['P']); hz = LinearNDInterpolator(*(lambda q: (q[:, :2], q[:, 2]))(H[(H[:, 2] > .07) & (np.abs(H[:, 0]) < .09) & (np.abs(H[:, 1] - P[:, 1].mean()) < .06)])); hn = NearestNDInterpolator(hz.points, hz.values.ravel()); face = lambda a, b: np.where(np.isnan(z_ := hz(a, b)), hn(a, b), z_)
    u = P[:, 0] / np.abs(P[:, 0]).max(); bins = np.linspace(-1, 1, 9); hi = np.array([P[np.abs(u - b_) <= max(.2, np.abs(u - b_).min() + .01)][:, 1].max() for b_ in bins]); low = np.array([P[np.abs(u - b_) <= max(.2, np.abs(u - b_).min() + .01)][:, 1].min() for b_ in bins]); w = np.clip((P[:, 1] - np.interp(u, bins, low)) / np.maximum(np.interp(u, bins, hi - low), 1e-4), 0, 1); a = np.abs(u)
    x = np.sign(u) * a * .052; top = P[:, 1].max() - .002 - .026 * a ** 1.9; deep = .023 * (1 - .15 * a) * (1 - a ** 5 * .75); y = top - deep * (1 - w); rise = np.clip(P[:, 2] - face(P[:, 0], P[:, 1]), 0, .008); z = face(x, y) + .0015 + rise * .8 + .006 * np.sin(np.pi * np.clip(w, .12, .88)) * (1 - .5 * a ** 2)
    v['P'] = np.c_[x, y, z].tolist()
    for n in ('beard', 'tash'):   # one man's beard came out of the bake inside out, and shone like skin
        v = f['parts'][n]; P, F, N_ = (np.array(v[a]) for a in 'PFN'); q = (np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) * N_[F].mean(1)).sum(1)
        if (q > 0).mean() < .5: v['F'] = F[:, ::-1].tolist(); print(k, n, 'turned right side out')
    json.dump(f, open(f'{D}/film{k}.json', 'w'))
