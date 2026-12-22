#!/usr/bin/env python3
"""Soldiers and civilians for armies of thousands (lab/shared/crowd.ts): meshes, three detail levels, baked clips.

  build_army.py clips.json ../army.bin [preview_dir]

Everything here is modelled from formulas (solid shapes blended together, then reduced), so nothing comes from a scan.
clips.json is dump_clips.cjs's output: the game's own CMU walk, run and fall on its shared skeleton. The rifle poses are
solved on top of those legs with two-bone arms. An invented army: long flared coat, pack and bedroll, plain domed helmet.
Needs: numpy scipy scikit-image fast_simplification embreex trimesh
"""
import json, struct, sys
import numpy as np
import fast_simplification, trimesh
from skimage.measure import marching_cubes
from trimesh.ray.ray_pyembree import RayMeshIntersector

src = json.load(open(sys.argv[1])); NAMES = src['names'] + ['rifle', 'spark']; PAR = src['parent']; NB = len(NAMES); B = {n: i for i, n in enumerate(NAMES)}
M4 = lambda a: np.array(a, float).reshape(-1, 4, 4).transpose(0, 2, 1)
REST = M4(src['rest']); J = {n: REST[i][:3, 3] for n, i in B.items() if i < 23}
SLOT = dict(coat=0, gear=1, boot=2, skin=3, helmet=4, rifle=5, spark=6, hair=7)
# which people wear a part: every soldier part is 0; civilians switch theirs on by bit
KIT = dict(all=0, cap=1, scarf=2, hair=3, sack=4, case=5, shawl=6)

# ---------- solid shapes (distance in metres) ----------
v = lambda *a: np.array(a, float); ln = lambda p: np.sqrt((p * p).sum(-1))
def cone(p, a, b, ra, rb, sq=(1, 1, 1)):   # a tapering limb; sq squashes it
    s = 1 / v(*sq); p, a, b = p * s, a * s, b * s; d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return (ln(p - a - t[..., None] * d) - (ra + (rb - ra) * t)) * min(sq)
def box(p, c, h, r=0.02): q = np.abs(p - c) - (v(*h) - r); return ln(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
def ball(p, c, r): r = v(*r); return (ln((p - c) / r) - 1) * r.min()
def join(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def ell(p, y0, y1, c0, c1, r0, r1):   # a flared tube from (y0, half sizes r0) to (y1, r1)
    t = np.clip((p[..., 1] - y0) / (y1 - y0), 0, 1)[..., None]; c = v(*c0) * (1 - t) + v(*c1) * t; r = v(*r0) * (1 - t) + v(*r1) * t; q = np.stack([p[..., 0], p[..., 2]], -1) - c
    d = (ln(q / r) - 1) * r.min(-1); return np.maximum(d, np.abs(p[..., 1] - (y0 + y1) / 2) - abs(y1 - y0) / 2)

def coat(p, woman=False, slit=True):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; hem = 0.40
    d = join(ell(p, 0.98, 1.36, (0, -0.02), (0, -0.015), (0.165, 0.125), (0.205, 0.13)), ball(p, v(0, 1.36, -0.02), (0.2, 0.12, 0.13)), 0.08)
    wave = 0.012 * np.sin(np.arctan2(z, x) * 7) * np.clip((0.9 - y) / 0.4, 0, 1)
    sk = ell(p, 1.04, hem, (0, -0.02), (0, -0.03), (0.165, 0.13), (0.26, 0.235) if woman else (0.30, 0.27)) - wave
    if not woman and slit: sk = np.maximum(sk, -box(p, v(0, 0.42, -0.36), (0.022, 0.3, 0.2), 0.01))   # the riding slit at the back
    d = join(d, sk, 0.05)
    for s in 'lr':
        a, e, h = J['upperarm_' + s], J['lowerarm_' + s], J['hand_' + s]; a = a + v(0, 0.0, 0.02); d = join(d, join(cone(p, a, e, 0.082, 0.062), cone(p, e, h, 0.062, 0.058), 0.03), 0.06)
        d = np.minimum(d, cone(p, h * 0.97 + e * 0.03, h * 0.86 + e * 0.14, 0.068, 0.068))   # turned cuff
    return join(d, ell(p, 1.40, 1.53, (0, -0.03), (0, -0.035), (0.105, 0.095), (0.088, 0.088)), 0.05)   # high collar
def legs(p):
    d = np.full(p.shape[:-1], 9.0)
    for s in 'lr':
        t, k, f, b = J['thigh_' + s], J['calf_' + s], J['foot_' + s], J['ball_' + s]
        l = join(cone(p, t, k, 0.088, 0.062), cone(p, k, f, 0.066, 0.052), 0.03); l = join(l, cone(p, f + v(0, -0.02, -0.02), b + v(0, 0.035, 0.05), 0.05, 0.042, (1, 1, 1)), 0.03); d = np.minimum(d, np.maximum(l, 0.0 - p[..., 1]))
    return np.maximum(d, p[..., 1] - 0.76)   # nothing above the middle of the thigh: it only ever showed through the coat
def head(p): c = v(0, 1.645, 0.02); return join(join(ball(p, c, (0.078, 0.112, 0.098)), cone(p, v(0, 1.5, -0.03), v(0, 1.6, 0), 0.055, 0.055), 0.03), ball(p, v(0, 1.635, 0.115), (0.016, 0.026, 0.022)), 0.02)
def helmet(p):
    c = v(0, 1.68, 0.008); y = p[..., 1]; dome = np.maximum(ball(p, c, (0.122, 0.135, 0.142)), 1.672 - y)
    q = np.stack([p[..., 0] / 0.94, p[..., 2] - 0.0], -1); rim = np.maximum(ln(q) - (0.162 + 0.02 * np.clip(-p[..., 2] / 0.16, 0, 1)), np.abs(y - (1.676 - 0.35 * np.clip(ln(q) - 0.11, 0, 1))) - 0.012)
    return join(dome, rim, 0.03)
def pack(p):
    d = box(p, v(0, 1.235, -0.215), (0.155, 0.19, 0.115), 0.035); d = np.minimum(d, box(p, v(0, 1.17, -0.335), (0.105, 0.09, 0.035), 0.025))
    return np.minimum(d, cone(p, v(-0.19, 1.465, -0.225), v(0.19, 1.465, -0.225), 0.07, 0.07))   # bedroll
def belt(p):
    d = np.maximum(np.abs(ell(p, 0.985, 1.045, (0, -0.02), (0, -0.02), (0.178, 0.143), (0.176, 0.141))) - 0.012, np.abs(p[..., 1] - 1.015) - 0.03)
    for x in (-0.1, 0.1): d = np.minimum(d, box(p, v(x, 1.01, 0.125), (0.05, 0.045, 0.03), 0.012))
    d = np.minimum(d, box(p, v(0.215, 0.93, -0.03), (0.035, 0.085, 0.06), 0.03))
    for s in (-1, 1): d = np.minimum(d, cone(p, v(0.115 * s, 1.05, 0.12), v(0.1 * s, 1.40, 0.095), 0.02, 0.02))
    return d
hands = lambda p: np.minimum(*[cone(p, J['hand_' + s], J['hand_' + s] + v(0.1 * (1 if s == 'l' else -1), 0, 0.01), 0.042, 0.036, (1, 0.8, 1)) for s in 'lr'])
cap = lambda p: np.minimum(np.maximum(ball(p, v(0, 1.69, 0.005), (0.108, 0.09, 0.122)), 1.675 - p[..., 1]), np.maximum(ball(p, v(0, 1.683, 0.1), (0.075, 0.014, 0.07)), -9.0))
scarf = lambda p: join(np.maximum(ball(p, v(0, 1.655, -0.005), (0.1, 0.132, 0.118)), -ball(p, v(0, 1.63, 0.15), (0.066, 0.1, 0.09))), cone(p, v(0, 1.52, -0.03), v(0, 1.45, -0.05), 0.09, 0.12), 0.05)
hair = lambda p: np.maximum(ball(p, v(0, 1.665, -0.004), (0.093, 0.118, 0.112)), -ball(p, v(0, 1.62, 0.14), (0.085, 0.095, 0.1)))
sack = lambda p: join(ball(p, v(0.02, 1.27, -0.3), (0.21, 0.24, 0.19)), ball(p, v(0.05, 1.52, -0.22), (0.08, 0.07, 0.07)), 0.08)

def solid(f, lo, hi, h=0.0085):
    ax = [np.arange(l, u, h) for l, u in zip(lo, hi)]; g = np.stack(np.meshgrid(*ax, indexing='ij'), -1); V, F, _, _ = marching_cubes(f(g), 0, spacing=(h, h, h)); V += v(*lo); t = trimesh.Trimesh(V, F, process=True)
    if t.volume < 0: t.invert()
    return np.array(t.vertices), np.array(t.faces)

# ---------- which bones carry a point ----------
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def on(*pairs):   # weights from (bone, weight array)
    W = np.zeros((len(pairs[0][1]), NB)); [np.add.at(W, (slice(None), B[n]), w) for n, w in pairs]; return W / np.maximum(W.sum(1, keepdims=True), 1e-9)
def w_coat(P):
    x, y, z = P.T; ax = np.abs(x); arm = sm(ax, 0.13, 0.215) * (y > 1.25); W = np.zeros((len(P), NB)); body = 1 - arm; low = sm(y, 0.98, 0.72); up = sm(y, 1.0, 1.12); top = sm(y, 1.16, 1.3); left = sm(x, -0.10, 0.10); leg = low * 0.82; calf = sm(y, 0.55, 0.25) * 0.25
    W[:, B['spine_03']] += body * top; W[:, B['spine_01']] += body * up * (1 - top); W[:, B['pelvis']] += body * (1 - up) * (1 - leg)
    for s, m in (('l', left), ('r', 1 - left)): W[:, B['thigh_' + s]] += body * (1 - up) * leg * m * (1 - calf); W[:, B['calf_' + s]] += body * (1 - up) * leg * m * calf
    for s, m in (('l', x > 0), ('r', x < 0)): e = sm(ax, 0.35, 0.43); W[:, B['upperarm_' + s]] += arm * m * (1 - e); W[:, B['lowerarm_' + s]] += arm * m * e
    return W
def w_legs(P):
    x, y, z = P.T; W = np.zeros((len(P), NB)); k = sm(y, 0.60, 0.47); f = sm(y, 0.13, 0.07); b = sm(z, 0.03, 0.09) * f
    for s, m in (('l', x > 0), ('r', x <= 0)): W[:, B['thigh_' + s]] += m * (1 - k); W[:, B['calf_' + s]] += m * k * (1 - f); W[:, B['foot_' + s]] += m * k * f * (1 - b); W[:, B['ball_' + s]] += m * k * f * b
    return W
rigid = lambda n: lambda P: on((n, np.ones(len(P)))); w_hands = lambda P: on(('hand_l', (P[:, 0] > 0) * 1.0), ('hand_r', (P[:, 0] <= 0) * 1.0))
w_belt = lambda P: on(('pelvis', sm(P[:, 1], 1.08, 1.0)), ('spine_01', sm(P[:, 1], 1.0, 1.08) * sm(P[:, 1], 1.25, 1.15)), ('spine_03', sm(P[:, 1], 1.15, 1.25)))
w_scarf = lambda P: on(('Head', sm(P[:, 1], 1.48, 1.56)), ('spine_03', sm(P[:, 1], 1.56, 1.48)))

# the rifle in its own space: +z to the muzzle, origin at the grip
def bars(L):
    parts = [((0, -0.035, -0.23), (0.022, 0.055, 0.15)), ((0, 0.0, 0.2), (0.022, 0.032, 0.3)), ((0, 0.018, 0.66), (0.011, 0.011, 0.2)), ((0, 0.0, 0.93), (0.005, 0.014, 0.12)), ((0.03, 0.03, 0.02), (0.035, 0.01, 0.012)), ((0, -0.05, 0.09), (0.014, 0.05, 0.035))]
    if L == 1: parts = [((0, -0.03, -0.22), (0.024, 0.055, 0.16)), ((0, 0.0, 0.2), (0.022, 0.032, 0.3)), ((0, 0.01, 0.76), (0.012, 0.014, 0.28))]
    if L == 2: parts = [((0, -0.015, -0.1), (0.028, 0.05, 0.28)), ((0, 0.005, 0.6), (0.017, 0.02, 0.44))]
    ms = [trimesh.creation.box(extents=2 * v(*h)) for _, h in parts]; [m.apply_translation(c) for m, (c, _) in zip(ms, parts)]; t = trimesh.util.concatenate(ms); return np.array(t.vertices), np.array(t.faces)
def stilts(_):   # legs for the lightest detail: four-sided, with a wedge of boot (reducing round legs this far left spikes)
    V, F = [], []
    for s in 'lr':
        x = J['thigh_' + s][0]; rings = [(0.66, 0.07, -0.11, 0.05), (0.34, 0.058, -0.11, 0.03), (0.07, 0.05, -0.12, 0.0), (0.0, 0.055, -0.13, 0.12)]; k = len(V)
        for y, w, z0, z1 in rings: V += [v(x - w, y, z0), v(x + w, y, z0), v(x + w, y, z1), v(x - w, y, z1)]
        for r in range(3):
            for i in range(4): a, b = k + r * 4 + i, k + r * 4 + (i + 1) % 4; F += [[a, b, b + 4], [a, b + 4, a + 4]]
    return np.array(V), np.array(F)
def dome(_):   # the lightest helmet: a six-sided brim, a crown and a point
    V = [v(0.165 * np.cos(a), 1.655, 0.165 * np.sin(a)) for a in np.arange(6) * np.pi / 3] + [v(0.105 * np.cos(a), 1.745, 0.115 * np.sin(a)) for a in np.arange(6) * np.pi / 3] + [v(0, 1.815, 0)]
    return np.array(V), np.array([t for i in range(6) for t in ([i, i + 6, (i + 1) % 6 + 6], [i, (i + 1) % 6 + 6, (i + 1) % 6], [i + 6, 12, (i + 1) % 6 + 6])])
def case(L):   # hanging from the fist, in its own space: civilians have no rifle, so it rides on that bone
    ms = [((-0.03, -0.2, 0), (0.07, 0.14, 0.2))] + ([((-0.03, -0.04, z), (0.01, 0.03, 0.012)) for z in (-0.07, 0.07)] + [((-0.03, -0.01, 0), (0.014, 0.012, 0.08))] if L == 0 else [])
    ts = [trimesh.creation.box(extents=2 * v(*h)) for _, h in ms]; [m.apply_translation(c) for m, (c, _) in zip(ts, ms)]; t = trimesh.util.concatenate(ts); return np.array(t.vertices), np.array(t.faces)
def shawl(L):   # a short cape over the shoulders
    n = (14, 8, 6)[L]; rings = [(1.515, 0.1, 0.1), (1.445, 0.19, 0.14), (1.33, 0.262, 0.182), (1.17, 0.292, 0.212)]; rings = rings if L == 0 else rings[1 if L == 2 else 0::2] if L == 2 else [rings[0], rings[1], rings[3]]; V, F = [], []
    for y, a, b in rings: V += [v(a * np.cos(q), y + (0.03 * np.sin(5 * q) if y < 1.2 else 0), b * np.sin(q) - 0.03) for q in np.arange(n) * 2 * np.pi / n]
    for k in range(len(rings) - 1):
        for i in range(n): a, b = k * n + i, k * n + (i + 1) % n; F += [[a, b, b + n], [a, b + n, a + n]]
    return np.array(V), np.array(F)
def slab(L):   # pack, and at the middle detail its bedroll; deep into the back so no sky shows between them
    ms = [((0, 1.24, -0.2), (0.15, 0.2, 0.13)), ((0, 1.46, -0.215), (0.22, 0.06, 0.06))] if L == 1 else [((0, 1.28, -0.2), (0.165, 0.23, 0.14))]
    ts = [trimesh.creation.box(extents=2 * v(*h)) for _, h in ms]; [m.apply_translation(c) for m, (c, _) in zip(ts, ms)]; t = trimesh.util.concatenate(ts); return np.array(t.vertices), np.array(t.faces)
def spark(L):
    n = 4 if L < 2 else 3; V, F = [], []
    for i in range(n): a = np.pi * i / n; d = v(np.cos(a), np.sin(a), 0) * 0.13; k = len(V); V += [v(0, 0, -0.03), d + v(0, 0, 0.1), v(0, 0, 0.42), -d + v(0, 0, 0.1)]; F += [[k, k + 1, k + 2], [k, k + 2, k + 3]]
    return np.array(V), np.array(F)

BOX = dict(coat=((-0.76, 0.18, -0.42), (0.76, 1.6, 0.34)), legs=((-0.26, -0.02, -0.2), (0.26, 1.08, 0.2)), head=((-0.13, 1.42, -0.13), (0.13, 1.8, 0.17)), helmet=((-0.21, 1.6, -0.23), (0.21, 1.86, 0.21)), pack=((-0.3, 0.98, -0.42), (0.3, 1.58, -0.12)),
           belt=((-0.24, 0.82, -0.2), (0.28, 1.46, 0.2)), hands=((-0.82, 1.34, -0.13), (0.82, 1.5, 0.04)), sack=((-0.24, 0.98, -0.54), (0.28, 1.64, -0.06)))
#        shape   slot     weights             kit     triangles at detail 0, 1, 2
FOLK = {
  'soldier': [('coat', coat, 'coat', w_coat, 'all', (560, 190, 88)), ('legs', legs, 'boot', w_legs, 'all', (300, 96, 48)), ('head', head, 'skin', rigid('Head'), 'all', (110, 24, 12)), ('helmet', helmet, 'helmet', rigid('Head'), 'all', (170, 52, 18)),
              ('pack', pack, 'gear', rigid('spine_03'), 'all', (180, 54, 20)), ('belt', belt, 'gear', w_belt, 'all', (200, 34, 0)), ('hands', hands, 'boot', w_hands, 'all', (72, 24, 0)), ('rifle', None, 'rifle', rigid('rifle'), 'all', None), ('spark', None, 'spark', rigid('spark'), 'all', None)],
  'civilian': [('coat', lambda p: coat(p, True), 'coat', w_coat, 'all', (560, 190, 88)), ('legs', legs, 'boot', w_legs, 'all', (240, 80, 48)), ('head', head, 'skin', rigid('Head'), 'all', (140, 40, 14)), ('hands', hands, 'skin', w_hands, 'all', (72, 24, 0)),
               ('helmet', cap, 'gear', rigid('Head'), 'cap', (90, 30, 10)), ('head', scarf, 'gear', w_scarf, 'scarf', (120, 40, 12)), ('head', hair, 'hair', rigid('Head'), 'hair', (100, 32, 10)),
               ('sack', sack, 'gear', rigid('spine_03'), 'sack', (120, 44, 14)), ('case', case, 'gear', rigid('rifle'), 'case', (99, 99, 99)), ('shawl', shawl, 'gear', rigid('spine_03'), 'shawl', (99, 99, 99))]}

def occlusion(P, N, V, F, rays=96):
    """how much open sky a point sees: folds, under the helmet and pack, and between the legs go darker"""
    r = RayMeshIntersector(trimesh.Trimesh(V, F, process=False)); rng = np.random.default_rng(3); hit = np.zeros(len(P))
    for _ in range(rays): d = rng.normal(size=P.shape); d /= ln(d)[:, None]; d = N + d * 0.98; d /= ln(d)[:, None]; hit += r.intersects_any(P + N * 0.012, d)
    return 1 - hit / rays

def model(kind):
    fine = {}
    for i, (name, f, *_ ) in enumerate(FOLK[kind]): fine[i] = solid(f, *BOX[name]) if f and f not in (case, shawl) else None
    plain = solid(lambda p: coat(p, False, False), *BOX['coat'])   # the riding slit only at full detail: it will not reduce
    rough = solid(lambda p: coat(p, kind == 'civilian', False), *BOX['coat'], 0.022); out = []
    for L in range(3):
        A = dict(P=[], N=[], W=[], S=[], K=[], F=[]); n = 0; part = []
        for i, (name, f, slot, wt, kit, tris) in enumerate(FOLK[kind]):
            if f:
                if not tris[L]: continue
                V, F = f(L) if f in (case, shawl) else slab(L) if L and f is pack else rough if L == 2 and name == 'coat' else {'legs': stilts, 'helmet': dome}[name](L) if L == 2 and f in (legs, helmet) else plain if L and f is coat else fine[i]
                if len(F) > tris[L]: V, F = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int32), target_count=tris[L], agg=9); V = np.asarray(V, float); F = np.asarray(F)
                if f is case or L and f is pack: V, F = V[F].reshape(-1, 3), np.arange(F.size).reshape(-1, 3)   # hard edges
                N = np.array(trimesh.Trimesh(V, F, process=False).vertex_normals)
            else:
                V, F = bars(L) if name == 'rifle' else spark(L); V, F = V[F].reshape(-1, 3), np.arange(F.size).reshape(-1, 3); N = np.repeat(np.cross(V[1::3] - V[::3], V[2::3] - V[::3]), 3, 0); N /= np.maximum(ln(N), 1e-9)[:, None]   # hard edges
            part.append(f'{name} {len(F)}'); A['P'].append(V); A['N'].append(N); A['W'].append(wt(V)); A['S'].append(np.full(len(V), SLOT[slot])); A['K'].append(np.full(len(V), KIT[kit])); A['F'].append(F + n); n += len(V)
        A = {k: np.concatenate(x) for k, x in A.items()}; base = (A['K'] == 0) & (A['S'] < 5); T = A['F'][base[A['F']].all(1)]; ao = np.where(A['S'] >= 5, 1, occlusion(A['P'], A['N'], A['P'], T))
        mud = 1 - 0.28 * sm(A['P'][:, 1], 0.62, 0.3) * (A['S'] == 0); A['AO'] = np.clip(0.25 + 0.75 * ao, 0, 1) * mud
        o = np.argsort(-A['W'], 1)[:, :2]; w = np.take_along_axis(A['W'], o, 1); w /= w.sum(1, keepdims=True); o[w == 0] = o[:, :1].repeat(2, 1)[w == 0]; A['B'], A['BW'] = o, w[:, 0]; out.append(A); print(kind, 'detail', L, len(A['F']), 'triangles', len(A['P']), 'vertices:', ', '.join(part))
    return out

# ---------- clips ----------
def rot(ax, a): ax = v(*ax) / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def swing(a, b): a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else rot(c, np.arctan2(s, a @ b))
KIDS = {i: [j for j in range(23) if (lambda k: any(k == i or (k := PAR[k]) == i for _ in range(12)))(j)] for i in range(23)}
def turn(W, bone, R, about=None):   # rotate a bone and all it carries, in world space
    p = W[B[bone], :3, 3].copy() if about is None else about
    for j in KIDS[B[bone]]: W[j, :3, :3] = R @ W[j, :3, :3]; W[j, :3, 3] = p + R @ (W[j, :3, 3] - p)
def reach(W, s, to, pole):   # two-bone arm
    a, e, h = (W[B[n + s], :3, 3].copy() for n in ('upperarm_', 'lowerarm_', 'hand_')); l1, l2 = np.linalg.norm(e - a), np.linalg.norm(h - e); d = to - a; D = min(np.linalg.norm(d), (l1 + l2) * 0.995); d = d / np.linalg.norm(d); c = (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D)
    q = v(*pole) - (v(*pole) @ d) * d; q /= np.linalg.norm(q); el = a + d * l1 * c + q * l1 * np.sqrt(max(0, 1 - c * c)); turn(W, 'upperarm_' + s, swing(e - a, el - a)); turn(W, 'lowerarm_' + s, swing(W[B['hand_' + s], :3, 3] - W[B['lowerarm_' + s], :3, 3], a + d * D - W[B['lowerarm_' + s], :3, 3]))
def look(z, up=(0, 1, 0)): z = v(*z) / np.linalg.norm(z); x = np.cross(v(*up), z); x /= np.linalg.norm(x); return np.stack([x, np.cross(z, x), z], 1)
def hold(W, off, aim, up=(0, 1, 0), follow=0.35, kick=0.0, pole_r=(-0.7, -1, -0.3), pole_l=(0.6, -1, 0.1)):
    """a rifle at `off` from the chest, pointing along `aim`; both hands go to it"""
    c = W[B['spine_03']]; C = c[:3, :3] @ REST[B['spine_03']][:3, :3].T; yaw = np.arctan2(C[0, 2], C[2, 2]) * follow; Y = rot((0, 1, 0), yaw); R = Y @ look(aim, up); g = c[:3, 3] + Y @ v(*off) - R[:, 2] * kick
    X = np.eye(4); X[:3, :3] = R; X[:3, 3] = g; reach(W, 'r', g + R @ v(-0.01, -0.05, -0.06), pole_r); reach(W, 'l', g + R @ v(0.0, -0.045, 0.27), pole_l); return X
def frames(name): return [M4(f) for f in src['clips'][name]['F']]
def full(W, rifle=None, spark=0): return np.concatenate([W, [np.diag([0, 0, 0, 1.0]) if rifle is None else rifle], [np.diag([0, 0, 0, 1.0]) if not spark else rifle @ np.array([[spark, 0, 0, 0], [0, spark, 0, 0.018], [0, 0, spark, 0.86], [0, 0, 0, 1.0]])]])
CH, CHEST = [], v(0, 0, 0)
clips = {}
def clip(name, dur, loop, fs, stride=0, once_after=None): clips[name] = dict(dur=dur, loop=loop, stride=round(stride, 3), fs=np.stack(fs))
def pace(fs, dur):   # ground speed: how fast the planted foot slides back
    f = np.stack([[w[B['ball_' + s], :3, 3] for s in 'lr'] for w in fs]); dz = -(np.diff(f[:, :, 2], axis=0)) * (len(fs) - 1) / dur; low = f[:-1, :, 1].argmin(1); return float(np.median(dz[np.arange(len(low)), low]))

PORT = dict(off=(-0.06, -0.2, 0.2), aim=(0.62, 0.62, 0.42)); LEVEL = dict(off=(-0.17, -0.27, 0.12), aim=(0.12, 0.08, 1)); SHOULDER = dict(off=(-0.12, 0.09, 0.26), aim=(0.02, 0.0, 1), pole_r=(-1, -0.6, 0), pole_l=(0.5, -1, 0))
walk, run, sprint, fall = frames('Walk'), frames('Run'), frames('Sprint'), frames('Fall'); wd, rd, sd = (src['clips'][n]['dur'] for n in ('Walk', 'Run', 'Sprint')); cp = lambda fs: [w.copy() for w in fs]
fs = [];  [fs.append(full(w, hold(w, **PORT))) for w in cp(walk)]; clip('March', wd, True, fs, pace(walk, wd))
fs = [];  [fs.append(full(w, hold(w, **LEVEL))) for w in cp(run)]; clip('Charge', rd, True, fs, pace(run, rd))
fs = []
for w in cp(walk): turn(w, 'spine_01', rot((1, 0, 0), 0.42)); turn(w, 'neck_01', rot((1, 0, 0), -0.3)); R = w[B['spine_03']][:3, :3] @ REST[B['spine_03']][:3, :3].T; X = np.eye(4); X[:3, :3] = R @ look((0.45, 1, 0.0), (0, 0, -1)); X[:3, 3] = w[B['spine_03'], :3, 3] + R @ v(-0.12, -0.22, -0.40); fs.append(full(w, X))   # rifle slung over the pack
clip('Climb', wd * 1.5, True, fs, pace(walk, wd) / 1.5)
def stand(apart=0.09, drop=0.0):   # straight-backed, feet a little apart
    w = REST[:23].copy(); [turn(w, 'thigh_' + s, rot((0, 0, 1), k * apart)) for s, k in (('l', 1), ('r', -1))]; return w
def breathe(w, k, a=1): turn(w, 'spine_02', rot((1, 0, 0), 0.02 * a * np.sin(k))); turn(w, 'spine_03', rot((0, 1, 0), 0.03 * a * np.sin(k - 0.8))); turn(w, 'Head', rot((0, 1, 0), 0.12 * a * np.sin(k + 0.6))); return w
n = 48; fs = []
for i in range(n + 1): w = breathe(stand(), 2 * np.pi * i / n); fs.append(full(w, hold(w, **PORT)))
clip('Ready', 3.2, True, fs); ready = frames('Ready')[0]
def aiming(k, kick=0.0, rise=0.0):
    w = ready.copy(); turn(w, 'spine_01', rot((1, 0, 0), -0.12)); c = w[B['spine_03']][:3, :3] @ REST[B['spine_03']][:3, :3].T; turn(w, 'spine_01', rot((0, 1, 0), -np.arctan2(c[0, 2], c[2, 2]) - 0.35)); breathe(w, k, 0.25); turn(w, 'spine_03', rot((1, 0, 0), -kick * 1.6)); h = w[B['Head']][:3, :3] @ REST[B['Head']][:3, :3].T; turn(w, 'Head', rot((0, 1, 0), -np.arctan2(h[0, 2], h[2, 2])))
    a = dict(SHOULDER); a['aim'] = (0.02, rise, 1); return w, hold(w, follow=0, kick=kick, **a)
clip('Aim', 2.4, True, [full(*aiming(2 * np.pi * i / 36)) for i in range(37)])
fs = []
for i in range(31): t = i / 30; k = 0.075 * np.exp(-t * 9) * min(1, t * 40); w, X = aiming(0, k, k * 1.9); fs.append(full(w, X, (0.8, 1.15, 0.5)[i] if i < 3 else 0))
clip('Fire', 1.0, False, fs)
fs = []
for i, w in enumerate(cp(fall)):   # the rifle leaves the hands and comes to rest beside the body
    t = i / (len(fall) - 1); X = hold(fall[0].copy(), **PORT); k = min(1, t * 1.7); Y = X.copy(); Y[:3, :3] = X[:3, :3] @ rot((0.3, 1, 0.2), -2.2 * k); Y[:3, 3] = X[:3, 3] * (1 - k) + v(-0.75, 0.05, 0.35) * k; Y[1, 3] = max(0.05, X[1, 3] + 0.25 * k * 2 - 1.8 * k * k)
    if t < 0.12: Y = hold(w, **PORT)
    fs.append(full(w, Y))
clip('Fall', src['clips']['Fall']['dur'], False, fs)
fs = []
# thrown: five flung shapes melting into each other, so no two bodies in the air look the same; the middle stays put, the caller turns the body
FLUNG = [   # back bend, head, arm raise l r, arm swing l r, elbow l r, thigh lift l r, thigh spread l r, knee l r
    (-0.25, -0.25, 0.9, -0.3, 0.3, -0.3, -0.5, 0.7, -0.7, 0.35, 0.28, -0.25, 0.8, 0.55), (0.75, 0.45, -0.75, -0.9, -0.9, 0.8, -0.9, 0.6, -1.35, -1.0, 0.1, -0.1, 1.5, 1.2),
    (-0.55, -0.4, 1.15, 1.0, 0.5, 0.2, -0.2, 0.3, 0.45, 0.25, 0.2, -0.3, 0.7, 1.1), (0.3, -0.1, -0.5, 1.1, -0.6, 0.4, -1.1, 0.2, 0.3, -1.1, 0.35, -0.05, 0.4, 1.3), (0.05, 0.3, 0.2, 0.15, -0.8, -0.6, -0.3, 1.2, -0.35, -0.75, 0.4, -0.4, 0.15, 0.5)]
for i in range(121):
    k = i / 24; a, b = np.array(FLUNG[int(k) % 5]), np.array(FLUNG[(int(k) + 1) % 5]); u = k % 1; u = u * u * (3 - 2 * u); back, nod, rl, rr, sl, sr, el, er, tl, tr, pl, pr, kl, kr = a * (1 - u) + b * u; w = REST[:23].copy()
    turn(w, 'spine_01', rot((1, 0, 0), back * 0.92)); turn(w, 'spine_03', rot((1, 0, 0), back * 0.08)); turn(w, 'Head', rot((1, 0, 0), nod))
    for s, m, up, sw, bend, lift, out, knee in (('l', 1, rl, sl, el, tl, pl, kl), ('r', -1, rr, sr, er, tr, pr, kr)):
        turn(w, 'upperarm_' + s, rot((0, 0, 1), m * up) @ rot((0, 1, 0), sw)); turn(w, 'lowerarm_' + s, rot((0, 1, 0), bend)); turn(w, 'thigh_' + s, rot((1, 0, 0), lift) @ rot((0, 0, 1), out)); turn(w, 'calf_' + s, rot((1, 0, 0), knee))
    fs.append(full(w))
clip('Tumble', 6.0, True, fs)
# civilians
def carry(w, lean=0.35):   # the case hangs from the right fist and swings a little with it
    h = w[B['hand_r']]; c = h[:3, :3] @ REST[B['hand_r']][:3, :3].T; g = h[:3, 3] + c @ v(-0.07, 0, 0.01); X = np.eye(4); X[:3, :3] = rot((1, 0, 0), -lean * np.clip(g[2] - w[B['pelvis'], 2, 3], -0.6, 0.6)); X[:3, 3] = g; return X
clip('Walk', wd, True, [full(w, carry(w)) for w in walk], pace(walk, wd)); clip('Run', sd, True, [full(w, carry(w)) for w in sprint], pace(sprint, sd))
fs = []
for i, w in enumerate(cp(fall)):   # a civilian's fall: the case drops and tips over beside them
    k = min(1, 2.2 * i / (len(fall) - 1)); X = carry(fall[0].copy()); Y = np.eye(4); Y[:3, :3] = rot((0, 0, 1), np.pi / 2 * k * k) @ rot((0, 1, 0), 0.5 * k); Y[:3, 3] = X[:3, 3] * (1 - k) + v(-0.95, 0, 0.35) * k; Y[1, 3] = X[1, 3] * (1 - k * k) + 0.1 * k * k; fs.append(full(w, Y))
clip('Drop', src['clips']['Fall']['dur'], False, fs)
def seam(fs, n):   # a stretch of a longer take whose end melts back into its start
    m = 12; out = [w.copy() for w in fs[:n + 1]]
    for i in range(m + 1):
        k = i / m; k = k * k * (3 - 2 * k); a, b = fs[n - m + i], fs[i] if i < len(fs) else fs[0]; tgt = fs[0]; X = a * (1 - k) + tgt * k
        for j in range(len(X)): u, _, vt = np.linalg.svd(X[j, :3, :3]); X[j, :3, :3] = u @ vt
        out[n - m + i] = X
    return out
clip('Stand', 6.0, True, [full(w, carry(w, 0)) for w in seam(frames('Talk'), 90)])
fs = []
for i in range(49):   # ducking on bent knees, arms over the head, shaking a little
    k = 2 * np.pi * i / 48; w = stand(0.07); f0 = w[B['ball_l'], 1, 3]
    for s, lift in (('l', -0.85), ('r', -0.45)): dip = 0.05 * np.sin(2 * k); turn(w, 'thigh_' + s, rot((1, 0, 0), lift - dip)); turn(w, 'calf_' + s, rot((1, 0, 0), 1.3 + 2 * dip)); turn(w, 'foot_' + s, rot((1, 0, 0), -1.3 - lift - dip))   # one foot ahead, both flat
    turn(w, 'spine_01', rot((1, 0, 0), 0.5 + 0.07 * np.sin(k)) @ rot((0, 1, 0), 0.1 * np.sin(k + 1))); turn(w, 'spine_03', rot((1, 0, 0), 0.35 + 0.02 * np.sin(2 * k))); turn(w, 'Head', rot((1, 0, 0), 0.15) @ rot((0, 1, 0), 0.2 * np.sin(k)))
    H = w[B['Head']]; R = H[:3, :3] @ REST[B['Head']][:3, :3].T
    for s, m in (('l', 1), ('r', -1)): reach(w, s, H[:3, 3] + R @ v(0.1 * m, 0.17, -0.02 + 0.05 * m), (m, 0.1, 0.6))
    w[:, 1, 3] -= min(w[B['ball_l'], 1, 3], w[B['ball_r'], 1, 3]) - f0; X = np.eye(4); X[:3, 3] = v(-0.34, 0.36, 0.1); fs.append(full(w, X))   # the case set down beside them
clip('Cower', 2.4, True, fs)

# ---------- write ----------
INV = np.concatenate([np.linalg.inv(REST), np.eye(4)[None].repeat(2, 0)]); rows, head_ = [], {}; at = 0
for n, c in clips.items():
    S = np.einsum('fbij,bjk->fbik', c['fs'], INV); 
    if c['loop']: S[-1] = S[0]   # the last row repeats the first, so the graphics chip can blend across the seam
    head_[n] = dict(at=at, n=len(S), dur=round(c['dur'], 4), loop=c['loop'], stride=c['stride']); rows.append(S[:, :, :3, :].reshape(len(S), -1)); at += len(S)
pose = np.concatenate(rows).astype(np.float16); blob = bytearray(); H = dict(bones=NB, rows=at, clips=head_, kits=KIT, folk={}, pose=0)
def put(a, t):
    blob.extend(b'\0' * (-len(blob) % 4)); o = len(blob); blob.extend(np.ascontiguousarray(a, dtype=t).tobytes()); return o
H['pose'] = put(pose, '<f2')
for kind in FOLK:
    H['folk'][kind] = []
    for A in model(kind):
        H['folk'][kind].append(dict(verts=len(A['P']), index=A['F'].size, P=put(A['P'], '<f4'), N=put(np.concatenate([np.round(A['N'] * 127), np.zeros((len(A['P']), 1))], 1), 'i1'), B=put(np.stack([A['B'][:, 0], A['B'][:, 1], np.round(A['BW'] * 255), A['K']], 1), 'u1'), S=put(np.stack([A['S'], np.round(A['AO'] * 255), 0 * A['S'], 0 * A['S']], 1), 'u1'), F=put(A['F'].ravel(), '<u2')))
j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(sys.argv[2], 'wb').write(struct.pack('<I', len(j)) + j + blob); print({n: (c['n'], c['stride']) for n, c in head_.items()}); print('bytes', len(j) + len(blob))
