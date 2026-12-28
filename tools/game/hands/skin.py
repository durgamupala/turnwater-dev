"""hand.npz + rig.npz -> hand_mesh.npz (mesh, uv, weights, nails) and the pictures colour.png, normal.png (SIZE x SIZE).
Everything that makes skin look like skin is put on by hand here, in millimetres: folds over the joints, lines of the palm, the fine net of
lines, veins, sinews, redness of knuckles and tips, nails with half moon and free edge."""
import numpy as np, cv2, sys
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
RIG, HAND, OUT = sys.argv[1:4]; S = int(sys.argv[4]) if len(sys.argv) > 4 else 1024
d = np.load(RIG); h = np.load(HAND); names = [n.replace('LeftHand', '') or 'Hand' for n in h['names']]; at = h['at']; flat = h['flat']; P = h['midP']; Fq = h['midF']; rng = np.random.default_rng(7)
A = {n: at[i] for i, n in enumerate(names)}; FL = {n: flat[i] for i, n in enumerate(names)}
# ---- uv: SOMA's own chart of the left hand, the forearm in a strip below
K = 0.86
n = 'c_skin_mid'; c = d[n + '_c']; ix = d[n + '_i']; st = np.concatenate([[0], np.cumsum(c)]); W0 = d['bind'][[j.split('/')[-1] for j in d['joints']].index('LeftHand')].T
key = {}; PM = d[n + '_P']; uvs = d[n + '_st']; uvi = d[n + '_sti']
import importlib; tr = cKDTree(P); wj = [j.split('/')[-1] for j in d['wj']]
R = W0[:3, :3] / np.linalg.norm(W0[:3, :3], axis=0); N = np.load(sys.argv[5], allow_pickle=True); tn = [str(x) for x in N['t_pose_world__v0.2.0__joint_names']]; Q = N['t_pose_world__v0.2.0'][tn.index('LeftHand')] @ R.T
dd, near = tr.query((PM - W0[:3, 3]) @ Q.T / 100); same = np.where(dd < 1e-5, near, -1)
face_uv = {}
for k in range(len(c)):
    f = same[ix[st[k]:st[k + 1]]]
    if (f >= 0).all(): face_uv[tuple(sorted(set(f)))] = dict(zip(f.tolist(), uvs[uvi[st[k]:st[k + 1]]].tolist()))
V, UV, FF, seen = [], [], [], {}
def vert(i, uv):
    k = (i, round(uv[0], 5), round(uv[1], 5))
    if k not in seen: seen[k] = len(V); V.append(i); UV.append(uv)
    return seen[k]
lo, hi = np.array([1.5077, .0069]), np.array([1.9923, .4909])
for q in Fq:
    m = face_uv[tuple(sorted(set(q.tolist())))]; u = np.array([m[int(i)] for i in q])
    if (u >= lo - 1e-3).all() and (u <= hi + 1e-3).all(): w = (u - lo) / (hi - lo).max(); w = np.stack([w[:, 0] * K + .004, 1 - (1 - w[:, 1]) * K - .004], 1)
    else:
        p = P[q]; a = np.arctan2(p[:, 1], p[:, 2]) / (2 * np.pi) % 1
        if a.max() - a.min() > .5: a[a < .5] += 1
        w = np.stack([a * .84 / 1.06 + .005, (p[:, 0] + .076) / .09 * .1 + .004], 1)
    FF.append([vert(int(i), x) for i, x in zip(q, w)])
V = np.array(V); UV = np.array(UV); FF = np.array(FF); X = P[V].copy(); WT = h['W'][V]; T = np.concatenate([FF[:, [0, 1, 2]], FF[:, [0, 2, 3]]]); T = T[[len(set(t)) == 3 for t in T.tolist()]]
def normals(P, T):
    n = np.zeros_like(P); c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for k in range(3): np.add.at(n, T[:, k], c)
    return n / np.maximum(1e-12, np.linalg.norm(n, axis=1))[:, None]
Fm = np.concatenate([Fq[:, [0, 1, 2]], Fq[:, [0, 2, 3]]]); NM = normals(P, Fm)[V]; hP, hF = h['hiP'], h['hiF']; hT = np.concatenate([hF[:, [0, 1, 2]], hF[:, [0, 2, 3]]]); hN = normals(hP, hT)
# ---- nails: a thin curved plate of its own on each finger tip
NAIL = {'Thumb': ('Thumb3', 'ThumbEnd', .0180, .0118, .0064, .5), 'Index': ('Index4', 'IndexEnd', .0170, .0102, .0052, -.12), 'Middle': ('Middle4', 'MiddleEnd', .0118, .0106, .0054, 0), 'Ring': ('Ring4', 'RingEnd', .0088, .0100, .0051, 0), 'Pinky': ('Pinky4', 'PinkyEnd', .0084, .0082, .0041, 0)}
def frame(f):
    a, b, *_ = NAIL[f]; x = A[b] - A[a]; x /= np.linalg.norm(x); y = FL[a].T @ np.array([0, .6, .8] if f == 'Thumb' else [0, 1., 0]); y -= x * (y @ x); y /= np.linalg.norm(y); return A[a], np.stack([x, y, np.cross(x, y)])
nV, nN, nUV, nT, nW, beds = [], [], [], [], [], {}
for k, f in enumerate(NAIL):
    a, b, u0, L, w, tilt = NAIL[f]; O, B = frame(f)
    if tilt: cs, sn = np.cos(tilt), np.sin(tilt); B = np.stack([B[0], B[1] * cs + B[2] * sn, B[2] * cs - B[1] * sn])
    q = (hP - O) @ B.T; m = hN @ B.T; s = (q[:, 0] > u0 + .0018) & (q[:, 0] < u0 + L - .001) & (np.abs(q[:, 2]) < w * .8) & (m[:, 1] > .35) & (q[:, 1] > 0) & (np.abs(q[:, 1]) < .015)
    M = np.stack([np.ones(s.sum()), q[s, 0] - u0, q[s, 2], q[s, 2] ** 2, (q[s, 0] - u0) ** 2], 1); co, *_ = np.linalg.lstsq(M, q[s, 1], rcond=None); co[3] = np.clip(co[3], -.36 / w, -.2 / w); co[4] = np.clip(co[4], -12, 0); co[0] = np.median(q[s, 1] - M[:, 1:] @ co[1:]) ; print(f, 'nail points', s.sum(), 'fit', co.round(3).tolist())
    nu, nw = 10, 12; g = []; curve_ = lambda x, z: co[0] + co[1] * (x - u0) + co[2] * z + co[3] * z * z + co[4] * (x - u0) ** 2
    o_ = (np.abs(q[:, 0] - u0 - L / 2) < L * 1.4) & (np.abs(q[:, 2]) < w * 2) & (q[:, 1] > -.002) & (np.abs(q[:, 1]) < .015); tz = cKDTree(q[o_][:, [0, 2]]); qy = q[o_][:, 1]
    def skin(xz): dd_, ii_ = tz.query(xz, k=8); ww_ = 1 / (dd_ ** 2 + 6e-4 ** 2); return (qy[ii_] * ww_).sum(-1) / ww_.sum(-1)
    def plate(xz): sk = skin(xz); k_ = np.clip(((xz[:, 0] - u0) / L - .6) / .35, 0, 1); return np.clip(curve_(xz[:, 0], xz[:, 1]), sk + .0001 + .0005 * k_, sk + .0004 + .0022 * k_)
    def shape(t, r, out=0.): root = .36 * (1 - np.sqrt(1 - .95 * r * r)); end = 1.0 - .30 * (1 - np.sqrt(1 - .88 * r * r)); return np.stack([u0 + (L + out) * (root + (end - root) * t) - out * (1 - t) , r * (w + out) * (.93 + .07 * np.minimum(1, t * 1.6))], -1)
    rr = np.sin(np.linspace(-.5, .5, 81) * np.pi); tt_ = np.linspace(0, 1, 41); ring = np.concatenate([shape(0 * rr, rr), shape(tt_, 0 * tt_ + 1), shape(0 * rr + 1, -rr), shape(1 - tt_, 0 * tt_ - 1)]) * 1e3
    def off(xz): return np.array([-cv2.pointPolygonTest(ring.astype(np.float32).reshape(-1, 1, 2), (float(a_), float(b_)), True) for a_, b_ in np.asarray(xz) * 1e3])   # mm outside the nail's outline
    # finer skin along the outline, twice; then the skin goes down under the plate and stands round it as a fold
    for finer in range(3):
        qv = (X - O) @ B.T; near_ = (qv[:, 1] > -.001) & (np.abs(qv[:, 1]) < .015) & (np.abs(qv[:, 0] - u0 - L / 2) < L) & (np.abs(qv[:, 2]) < w * 2); D_ = np.full(len(X), 9e9); D_[near_] = off(qv[near_][:, [0, 2]]); cut_ = {}; Xl, Ul, Wl, Vl = [X], [UV], [WT], [V]; cnt = len(X); lim = (1.2, .7, .3)[finer]; T2 = []
        def crosses(t): m_ = D_[t]; return (m_ < 1e3).all() and m_.min() < lim and m_.max() > -lim
        want = {tuple(sorted((t[i], t[(i + 1) % 3]))) for t in T.tolist() if crosses(np.array(t)) for i in range(3)}
        want = {e for e in want if np.linalg.norm(X[e[0]] - X[e[1]]) > .0005}
        for e in sorted(want): Xl.append((X[[e[0]]] + X[[e[1]]]) / 2); Ul.append((UV[[e[0]]] + UV[[e[1]]]) / 2); Wl.append((WT[[e[0]]] + WT[[e[1]]]) / 2); Vl.append(V[[e[0]]]); cut_[e] = cnt; cnt += 1
        for t in T.tolist():
            m_ = [cut_.get(tuple(sorted((t[i], t[(i + 1) % 3])))) for i in range(3)]; k_ = sum(x is not None for x in m_)
            if k_ == 0: T2.append(t)
            elif k_ == 3: T2 += [[t[0], m_[0], m_[2]], [m_[0], t[1], m_[1]], [m_[2], m_[1], t[2]], [m_[0], m_[1], m_[2]]]
            elif k_ == 1: i = [x is not None for x in m_].index(True); a_, b_, c2_ = t[i], t[(i + 1) % 3], t[(i + 2) % 3]; T2 += [[a_, m_[i], c2_], [m_[i], b_, c2_]]
            else: i = m_.index(None); a_, b_, c2_ = t[i], t[(i + 1) % 3], t[(i + 2) % 3]; p_, r_ = m_[(i + 1) % 3], m_[(i + 2) % 3]; T2 += [[a_, b_, p_], [a_, p_, r_], [r_, p_, c2_]]
        X = np.concatenate(Xl); UV = np.concatenate(Ul); WT = np.concatenate(Wl); V = np.concatenate(Vl); T = np.array(T2)
    qv = (X - O) @ B.T; inb = (qv[:, 1] > -.001) & (np.abs(qv[:, 1]) < .015) & (np.abs(qv[:, 0] - u0 - L / 2) < L) & (np.abs(qv[:, 2]) < w * 2); xz = qv[inb][:, [0, 2]]; D_ = off(xz); tq = (xz[:, 0] - u0) / L; free_ = np.clip((tq - .8) / .15, 0, 1)
    ins = np.clip((-.04 - .3 * free_ - D_) / (.3 + .4 * free_), 0, 1); ins = ins * ins * (3 - 2 * ins); under_ = plate(xz) - .0005 + .0002 * free_; fold_ = .00022 * np.exp(-((D_ - .55) / .6) ** 2) * (1 - free_); y_ = qv[inb][:, 1]; X[inb] += ((np.minimum(y_, under_) - y_) * ins + fold_ * (1 - ins))[:, None] * B[1]; print('   finer to', len(X))
    for i in range(nu + 1):
        t = i / nu; r = np.sin((np.arange(nw + 1) / nw - .5) * np.pi); xz = shape(np.full(nw + 1, t), r, .00012); y = plate(xz); sk = skin(xz); rim = np.maximum((np.abs(r) > .999) * 1., (i == 0) * 1.) * (1 - .8 * (t > .85)); y = y - rim * .0003
        g += [(xz[j, 0], y[j], xz[j, 1], t, r[j]) for j in range(nw + 1)]
    g = np.array(g); base = sum(map(len, nV)); p = O + g[:, :3] @ B; nV.append(p); beds[f] = (O, B, u0, L, w)
    nUV.append(np.stack([.885 + (g[:, 4] * .5 + .5) * .1, .02 + k * .19 + g[:, 3] * .17], 1)); tt = []
    for i in range(nu):
        for j in range(nw): a0 = base + i * (nw + 1) + j; tt += [[a0, a0 + nw + 1, a0 + 1], [a0 + 1, a0 + nw + 1, a0 + nw + 2]]
    tt = np.array(tt); nx = normals(np.concatenate(nV), tt)[base:]
    if (nx @ B[1]).mean() < 0: tt = tt[:, ::-1]; nx = -nx
    nT.append(tt); nN.append(nx); w0 = np.zeros((len(p), len(names) + 1)); w0[:, names.index(a)] = 1; nW.append(w0)
nV, nN, nUV, nT, nW = map(np.concatenate, (nV, nN, nUV, nT, nW))
_k = np.unique(np.round(X * 1e6).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); _m = np.zeros((_k.max() + 1, 3)); _m[_k] = X; NM = normals(_m, _k[T])[_k]
# ---- every dot of the picture gets its place on the hand
def raster(uv, tri, vals):
    img = np.zeros((S, S, vals.shape[1])); msk = np.zeros((S, S), bool)
    for t in tri:
        p = uv[t] * [S, S]; p[:, 1] = S - p[:, 1]; x0, y0 = np.floor(p.min(0) - 1).astype(int); x1, y1 = np.ceil(p.max(0) + 1).astype(int); xs, ys = np.meshgrid(np.arange(max(0, x0), min(S, x1 + 1)), np.arange(max(0, y0), min(S, y1 + 1))); e = np.linalg.det([p[1] - p[0], p[2] - p[0]])
        if abs(e) < 1e-9 or not xs.size: continue
        X_ = xs + .5 - p[0, 0]; Y_ = ys + .5 - p[0, 1]; b = (X_ * (p[2, 1] - p[0, 1]) - Y_ * (p[2, 0] - p[0, 0])) / e; g = (Y_ * (p[1, 0] - p[0, 0]) - X_ * (p[1, 1] - p[0, 1])) / e; o = (b >= -.02) & (g >= -.02) & (b + g <= 1.02)
        img[ys[o], xs[o]] = ((1 - b - g)[o, None] * vals[t[0]] + b[o, None] * vals[t[1]] + g[o, None] * vals[t[2]]); msk[ys[o], xs[o]] = True
    return img, msk
def grow(im, m): i = edt(~m, return_distances=False, return_indices=True); return im[i[0], i[1]]
im, on = raster(UV, T, np.concatenate([X, NM, WT], 1)); im = grow(im, on); p = im[..., :3]; nm = im[..., 3:6]; nm /= np.linalg.norm(nm, axis=2, keepdims=True); wt = im[..., 6:]
# fine mesh: its normals, taken from the nearest place on it
sub = [hP, hN]; tri = hT; mids = (hP[tri[:, 0]] + hP[tri[:, 1]] + hP[tri[:, 2]]) / 3; mn = hN[tri].mean(1); tre = cKDTree(np.concatenate([hP, mids])); an = np.concatenate([hN, mn]); dist, i = tre.query(p.reshape(-1, 3), k=6); wq = 1 / (dist + 1e-4) ** 2; ok = (np.einsum('nkj,nj->nk', an[i], nm.reshape(-1, 3)) > .2); wq = wq * ok + 1e-9; hn = (an[i] * wq[..., None]).sum(1); hn = (hn / np.linalg.norm(hn, axis=1)[:, None]).reshape(S, S, 3)
# ---- where am I: finger, millimetres along it, how far round (0 = back, pi = palm side)
CH = {'Thumb': ['Thumb1', 'Thumb2', 'Thumb3', 'ThumbEnd'], **{f: [f + i for i in ('2', '3', '4', 'End')] for f in ('Index', 'Middle', 'Ring', 'Pinky')}}
fw = np.stack([sum(wt[..., names.index(x)] for x in CH[f]) for f in CH], -1); who = fw.argmax(-1); much = np.take_along_axis(fw, who[..., None], -1)[..., 0]
along = np.zeros((S, S)); phi = np.zeros((S, S)); rad = np.zeros((S, S)); JT = {}
for k, f in enumerate(CH):
    c_ = CH[f]; pt = np.array([A[x] for x in c_]); ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pt, axis=0), axis=1))]); JT[f] = ln * 1e3; m = who == k; q = p[m]; best = np.full(len(q), 9.); a_, f_, r_ = np.zeros(len(q)), np.zeros(len(q)), np.zeros(len(q))
    for i in range(3):
        x = pt[i + 1] - pt[i]; L = np.linalg.norm(x); x /= L; y = FL[c_[i]].T @ np.array([0, .6, .8] if f == 'Thumb' else [0, 1., 0]); y -= x * (y @ x); y /= np.linalg.norm(y); z = np.cross(x, y); r = q - pt[i]; t = r @ x; tc = np.clip(t, -9 if i == 0 else 0, 9 if i == 2 else L); e = np.linalg.norm(r - tc[:, None] * x, axis=1); o = e < best; best[o] = e[o]; a_[o] = (ln[i] + t)[o]; f_[o] = np.arctan2(r @ z, r @ y)[o]; r_[o] = e[o]
    along[m], phi[m], rad[m] = a_ * 1e3, f_, r_ * 1e3
back = np.clip((np.cos(phi) + .15) * 1.6, 0, 1); palmn = -nm[..., 1]; F_ = np.clip((much - .5) * 4, 0, 1); mm = p * 1e3
def noise(sc, seed, q=None):
    """smooth noise in space, `sc` mm wide"""
    q = (mm if q is None else q) / sc + 100 + seed * 17.3; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); r = np.random.default_rng(seed).random((64, 64, 64)); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + r[(i[..., 0] + a) % 64, (i[..., 1] + b) % 64, (i[..., 2] + c) % 64] * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return o * 2 - 1
H = np.zeros((S, S)); line = np.zeros((S, S)); red = np.zeros((S, S)); pale = np.zeros((S, S))
wob = noise(4, 1) * .55 + noise(1.6, 2) * .25
def crease(dist, wide, deep, m=1): 
    global H, line
    g = np.exp(-(dist / wide) ** 2) * m; H -= deep * g; line = np.maximum(line, g * min(1, deep * 2.2)); H += deep * .22 * np.exp(-((np.abs(dist) - wide * 2.2) / (wide * 1.4)) ** 2) * m
for k, f in enumerate(CH):
    m = (who == k) * F_; j = JT[f]; pip, dip = (j[1], j[2]); th = f == 'Thumb'
    for joint, rows, gap, deep in ((pip, 7 if not th else 4, 1.55, .17), (dip, 5, 1.15, .13)):
        side = np.clip(1.25 - np.abs(phi) / 1.15, 0, 1); br = np.clip(noise(3, 9 + k) * .9 + .75, .15, 1)
        for r in range(rows): o = (r - (rows - 1) / 2) * gap; crease(along - joint - o * (1 + .35 * phi ** 2) - wob * .9 + .6, .32, deep * (1 - .45 * abs(o) / (rows * gap / 2)), m * side * br)
        red += m * np.exp(-((along - joint) / 5.5) ** 2) * np.clip(np.cos(phi), 0, 1)
    under = np.clip((-np.cos(phi) + .35) * 1.4, 0, 1)
    for o, w, dp in (((-.9, .38, .34), (1.1, .34, .3)) if not th else ((0, .4, .3),)): crease(along - pip - o + wob * .8, w, dp, m * under)
    crease(along - dip + wob * .8, .36, .3, m * under)
    if not th:
        for o, w, dp in ((-1.0, .4, .34), (1.3, .3, .2)): crease(along - pip * .52 - o + wob, w, dp, m * under)
    else: crease(along - pip * .42 + wob, .4, .2, m * under)
    pale += m * under * .4; red += m * np.clip((along - j[2] - 6) / 10, 0, 1) * .55
def curve(pts, n=900):
    pts = np.array(pts, float); t = np.linspace(0, len(pts) - 1, n); from scipy.interpolate import CubicSpline; return CubicSpline(range(len(pts)), pts)(t)
pal = np.clip(palmn * 2.2, 0, 1) * (1 - F_ * .8)
def onpalm(pts, wide, deep, seed):
    global H
    c_ = curve(pts); q = np.stack([mm[..., 0] + noise(6, seed) * .9 + noise(2, seed + 1) * .35, mm[..., 2] + noise(6, seed + 2) * .9 + noise(2, seed + 3) * .3], -1); dist, i = cKDTree(c_).query(q.reshape(-1, 2)); t = i / len(c_); f = np.clip(np.minimum(t, 1 - t) * 6 + .2, 0, 1); crease(dist.reshape(S, S), wide, deep, pal * f.reshape(S, S))
onpalm([(74, 34), (60, 21), (42, 11), (22, 7), (6, 10)], .6, .34, 31); onpalm([(74, 33), (63, 18), (52, 0), (43, -20), (36, -36)], .55, .3, 35); onpalm([(58, -44), (66, -28), (74, -10), (84, 8)], .55, .32, 39)
for i in range(16): a = rng.uniform(0, 6.28); x, z = rng.uniform(12, 80), rng.uniform(-34, 26); l = rng.uniform(5, 13); onpalm([(x, z), (x + np.cos(a) * l / 2, z + np.sin(a) * l / 2 + rng.uniform(-1, 1)), (x + np.cos(a) * l, z + np.sin(a) * l)],   .3, .09, 50 + i * 4)
for x0, dp in ((-4, .24), (-12, .16), (-15, .1)): crease(mm[..., 0] - x0 + wob * 1.3 + (mm[..., 2] / 30) ** 2 * 2, .5, dp, np.clip(palmn * 2, 0, 1) * (1 - F_))
dors = np.clip(nm[..., 1] * 1.8, 0, 1) * (1 - F_ * .85)
def ridge(pts, wide, high, seed, blue=0.):
    global H, vein
    c_ = curve(pts); q = np.stack([mm[..., 0], mm[..., 2] + noise(14, seed) * 2.4], -1); dist, i = cKDTree(c_).query(q.reshape(-1, 2)); t = i / len(c_); g = np.exp(-(dist / wide) ** 2) * np.clip(np.minimum(t, 1 - t) * 5, 0, 1); g = g.reshape(S, S) * dors; H += high * g
    if blue: vein = np.maximum(vein, g * blue)
vein = np.zeros((S, S))
for f in ('Index', 'Middle', 'Ring', 'Pinky'): e = A[f + '2'] * 1e3; ridge([(4, e[2] * .16 + 2), (e[0] * .5, e[2] * .6 + 1), (e[0] - 4, e[2])], 2.4, .30, 91); red += np.exp(-(((mm[..., 0] - e[0]) / 8) ** 2 + ((mm[..., 2] - e[2]) / 7) ** 2)) * dors * 1.1
for i, v in enumerate(([(-40, -12), (-10, -14), (18, -18), (44, -27), (66, -28)], [(18, -18), (40, -11), (66, -8)], [(-30, 16), (0, 15), (26, 12), (48, 13), (70, 12)], [(26, 12), (44, 3), (62, -7)])): ridge(v, 1.9, .30, 101 + i, 1.)
for f in ('Index', 'Middle', 'Ring', 'Pinky'):
    e = A[f + '2'] * 1e3
    for r in range(5): crease(np.hypot(mm[..., 0] - e[0] + 16, (mm[..., 2] - e[2]) * .8) - 12 - r * 1.9 + wob * 1.2, .34, .08, np.exp(-(((mm[..., 0] - e[0]) / 6) ** 2 + ((mm[..., 2] - e[2]) / 6.5) ** 2)) * dors)
# the fine net of lines: cells of a millimetre on the back, longer and flatter inside
def cells(sc, seed, stretch=(1, 1, 1)):
    g = np.random.default_rng(seed); q = (mm * stretch + np.stack([noise(3, seed), noise(3, seed + 1), noise(3, seed + 2)], -1) * .5).reshape(-1, 3); pts = g.uniform([-85, -65, -65], [195, 30, 80], (int(280 * 95 * 145 / sc ** 3), 3)); pts = pts[cKDTree(mm[::3, ::3].reshape(-1, 3) * stretch).query(pts, distance_upper_bound=sc * 1.6)[0] < 1e3]; dd, _ = cKDTree(pts).query(q, k=2); return ((dd[:, 1] - dd[:, 0]) / sc).reshape(S, S)
c1 = cells(1.5, 5); c2 = cells(.95, 6); outer = np.where(F_ > .5, back, np.clip(nm[..., 1] * 1.5 + .4, 0, 1)); net = np.clip(1 - c1 / .28, 0, 1) * .055 + np.clip(1 - c2 / .3, 0, 1) * .03; H -= net * (outer * .85 + .15) * (S / 1024) ** .3; H += noise(.7, 77) * .012
# nail bed: the skin runs up to the plate in a rounded fold
bedm = np.zeros((S, S))
for k, f in enumerate(NAIL):
    O, B, u0, L, w = beds[f]; q = (p - O) @ B.T; m = (who == list(CH).index(f)) & (q[..., 1] > 0); t = (q[..., 0] - u0) / L; r = np.abs(q[..., 2]) / w; e = np.maximum(np.maximum(-t * 1.0, (t - 1.15)), (r - 1) * .6) * 10; H += m * .16 * np.exp(-((e - 1.6) / 1.0) ** 2) * (t < .9); red += m * .5 * np.exp(-((e - 1.4) / 1.2) ** 2); bedm = np.maximum(bedm, m * np.clip(1 - e, 0, 1) * (t < 1.02))
# ---- normal picture
def grad(v): return np.gradient(v, axis=1), -np.gradient(v, axis=0)   # along u, along v (up)
H = grow(H, on); px = np.stack([grad(p[..., i])[0] for i in range(3)], -1) * 1e3; py = np.stack([grad(p[..., i])[1] for i in range(3)], -1) * 1e3; inner = cv2.erode(on.astype(np.uint8), np.ones((3, 3))) > 0
for v in (px, py): v[:] = grow(v, inner)
lx = np.linalg.norm(px, axis=2, keepdims=True); ly = np.linalg.norm(py, axis=2, keepdims=True); hx, hy = grad(H); hx = grow(hx, inner); hy = grow(hy, inner); tx = px / lx; ty = py / ly; tx = tx - nm * (tx * nm).sum(2, keepdims=True); tx /= np.linalg.norm(tx, axis=2, keepdims=True); by = np.cross(nm, tx); by *= np.sign((by * ty).sum(2, keepdims=True))
g = hn - tx * np.clip(hx[..., None] / lx, -1.2, 1.2) - by * np.clip(hy[..., None] / ly, -1.2, 1.2); g /= np.linalg.norm(g, axis=2, keepdims=True); tan = np.stack([(g * tx).sum(2), (g * by).sum(2), np.clip((g * nm).sum(2), .15, 1)], -1); tan /= np.linalg.norm(tan, axis=2, keepdims=True)
# ---- colour, as light gives it back (0..1, linear), for a skin of middle tone; the game tints it
inside = np.clip(np.where(F_ > .5, 1 - back, np.clip(palmn * 1.6 + .3, 0, 1)), 0, 1); inside = gf(inside, S / 300)
col = np.array([.52, .305, .205]) * (1 - inside[..., None]) + np.array([.60, .355, .255]) * inside[..., None]
mot = noise(9, 201) * .5 + noise(3.5, 202) * .35 + noise(1.4, 203) * .2; col = col * (1 + mot[..., None] * np.array([.045, .085, .10])); red = np.clip(gf(red, S / 400), 0, 1.2); col = col * (1 - red[..., None] * np.array([.03, .17, .16])); col = col * (1 - gf(line, .6)[..., None] * np.array([.20, .30, .30])); col = col * (1 - vein[..., None] * np.array([.13, .03, -.04])); col = col * (1 - np.clip(net / .06, 0, 1)[..., None] * .06 * outer[..., None])
fre = np.clip(noise(1.3, 210) * noise(5, 211) * 4 - 1.15, 0, 1) * outer; col = col * (1 - fre[..., None] * np.array([.18, .28, .32])); col = col * (1 - bedm[..., None] * np.array([.0, .06, .05])); col = grow(col, on)
# nails
u, v = np.meshgrid((np.arange(S) + .5) / S, 1 - (np.arange(S) + .5) / S); tan[:, int(.878 * S):] = [0, 0, 1]; 
for k, f in enumerate(NAIL):
    r = (u - .885) / .1 * 2 - 1; t = (v - .02 - k * .19) / .17; m = (r > -1.12) & (r < 1.12) & (t > -.04) & (t < 1.06); L = NAIL[f][3]; bed = np.array([.555, .325, .238]); c_ = np.ones((S, S, 1)) * bed; streak = np.sin(r * 23 + k) * .008; c_ = c_ * (1 + streak[..., None] + (-.05) * np.cos((t[..., None] - .55) * 6) - .05 * r[..., None] ** 2); size = {'Thumb': .24, 'Index': .16, 'Middle': .15, 'Ring': .1, 'Pinky': .02}[f]; lun = np.clip((size * (1 - (r / .8) ** 2 * .75) - t) / .09, 0, 1)[..., None]; c_ = c_ * (1 - lun * .6) + np.array([.60, .395, .31]) * lun * .6; e0 = 1 - (.0008 / L) - .02 * r * r + .012 * np.sin(r * 5 + k * 2); free = np.clip((t - e0) / .04, 0, 1)[..., None]; dirt = np.clip(1 - np.abs(t - e0 - .02) / .035, 0, 1)[..., None] * (.35 + .3 * np.sin(r * 7 + k)[..., None] ** 2); c_ = c_ * (1 - free) + np.array([.56, .40, .30]) * free; c_ = c_ * (1 - dirt * .25); side = np.clip((np.abs(r) - .86) / .14, 0, 1)[..., None]; cut = np.clip(1 - t / .06, 0, 1)[..., None]; c_ = c_ * (1 - np.maximum(side, cut) * np.array([.12, .3, .3])); col = np.where(m[..., None], c_, col)
    hh = (np.sin(r * 41 + k) * .5 + np.sin(r * 97 + k * 3) * .4) * .02; tan[..., 0] = np.where(m, np.cos(r * 9 + k) * .012, tan[..., 0])
srgb = lambda x: np.where(x < .0031308, x * 12.92, 1.055 * np.clip(x, 1e-6, 1) ** (1 / 2.4) - .055)
cv2.imwrite(OUT + '/colour.png', (srgb(np.clip(col, 0, 1))[..., ::-1] * 255).round().astype(np.uint8)); tan /= np.linalg.norm(tan, axis=2, keepdims=True); cv2.imwrite(OUT + '/normal.png', ((tan * .5 + .5)[..., ::-1] * 255).round().astype(np.uint8))
nail = np.concatenate([np.zeros(len(X)), np.repeat(np.arange(1, 6), len(nV) // 5)]); np.savez(OUT + '/hand_mesh.npz', P=np.concatenate([X, nV]), N=np.concatenate([NM, nN]), UV=np.concatenate([UV, nUV]), T=np.concatenate([T, nT + len(X)]), W=np.concatenate([WT, nW]), names=np.array(names + ['ForeArm']), at=at, flat=flat, nail=nail)
print('points', len(X) + len(nV), 'triangles', len(T) + len(nT))
