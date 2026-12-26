"""The calculated walls made light for a phone: python pack.py <out folder> <name=wall.npz> ...
Each wall becomes three versions (near, some way off, far). One file a wall, little endian:
  'SBAG', count of versions, then for each: points, triangles; then the same order: place (int16 x3, of 2 m) + nothing, normal (int8 x3 + sack), cloth place (int16 x2, of 1 m), half size of the flat bag (uint8 x2, of 0.6 m), light (uint8 x4: open sky, morning sun, evening sun, 255 = cloth / 0 = string), triangles (uint16)
Place: x through the wall, y up, z along it."""
import sys, math, struct, numpy as np, trimesh, fast_simplification as fs
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector
LOD = [(23000, 'near'), (7500, 'off'), (2200, 'far')]; rad = math.pi / 180
def to_sun(az, el): return np.array([math.cos(az * rad) * math.cos(el * rad), math.sin(el * rad), -math.sin(az * rad) * math.cos(el * rad)])  # as in walk.ts: the world's x, up, z
SUNS = [to_sun(158, 33), to_sun(62, 7)]
def normals(X, T): n = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); N = np.zeros_like(X); [np.add.at(N, T[:, k], n) for k in range(3)]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12), n
def light(X, N, scene, rays=96):
    """how much open sky each point sees, and how much of each sun (soft, as a sun with some size)"""
    r = np.random.default_rng(1); hit = RayMeshIntersector(scene); O = X + N * .003; sky = np.zeros(len(X)); w = np.zeros(len(X)); suns = np.zeros((len(X), 2))
    for _ in range(rays):
        d = r.normal(size=X.shape); d /= np.linalg.norm(d, axis=1, keepdims=True); d = N + d * .999; d /= np.linalg.norm(d, axis=1, keepdims=True); free = ~hit.intersects_any(O, d) & (d[:, 2] > 0); sky += free; w += 1
    for k, s in enumerate(SUNS):
        s = np.array([s[2], s[0], s[1]])  # world -> wall: x = z, y = x, z = up
        for _ in range(12): d = s + r.normal(size=X.shape) * .012; suns[:, k] += ~hit.intersects_any(O + N * .004, d / np.linalg.norm(d, axis=1, keepdims=True))
    return sky / w, suns / 12
def string(p):
    """twine round the neck of a tied bag, twice"""
    c = p.mean(0); u, s, vt = np.linalg.svd(p - c); ax = vt[2]; a, b = vt[0], vt[1]; R = np.linalg.norm(p - c, axis=1).mean() + .003; P = []; T = []; n, m = 26, 4
    for i in range(n + 1):
        t = i / 13 * 2 * math.pi; q = a * math.cos(t) + b * math.sin(t)
        for j in range(m): f = j / m * 2 * math.pi; P.append(c + q * (R + .0032 * math.cos(f)) + ax * (.0032 * math.sin(f) + (i / n - .5) * .009))
    for i in range(n):
        for j in range(m): A, B = i * m + j, i * m + (j + 1) % m; T += [(A, B, A + m), (B, B + m, A + m)]
    return np.array(P), np.array(T)
TALL = 1.02
def tops(X):
    """how high the wall's top lies in the middle: his hands rest there, at the height of the solid"""
    X = X[np.abs(X[:, 1]) < .3]; i = np.floor(X[:, 0] / .06) * 1000 + np.floor(X[:, 1] / .06); return np.median([X[i == k][:, 2].max() for k in np.unique(i)])
def pack(src, dst):
    d = np.load(src); X, T, C, own, meta = d['X'].astype(float), d['T'], d['C'], d['own'], d['meta']; X = X.copy(); X[:, 2] = np.maximum(X[:, 2], .001) * TALL / tops(X); N, fn = normals(X, T); scene = trimesh.Trimesh(X, T, process=False); g = trimesh.Trimesh([[-9, -9, 0], [9, -9, 0], [9, 9, 0], [-9, 9, 0]], [[0, 1, 2], [0, 2, 3]], process=False)
    sky, sun = light(X, N, trimesh.util.concatenate([scene, g])); keep = sky[T].max(1) > .015; area = np.linalg.norm(fn, axis=1) / 2; total = area[keep].sum(); back = np.concatenate([np.arange((own[T[:, 0]] == b).sum()) >= (own[T[:, 0]] == b).sum() / 2 for b in range(own.max() + 1)]); out = []; STEP = float(np.diff(np.unique(np.round(C[own == 0][:, 0], 6)))[0])
    for want, name in LOD:
        P, NN, CC, HF, LI, ID, TT = [], [], [], [], [], [], []; n = 0
        for b in range(own.max() + 1):
            f = T[(own[T[:, 0]] == b) & keep]
            if not len(f): continue
            used, inv = np.unique(f, return_inverse=True); f2 = inv.reshape(-1, 3); p = X[used]; a = area[(own[T[:, 0]] == b) & keep].sum(); goal = max(12, int(want * a / total))
            if goal < len(f2): p2, t2 = fs.simplify(p.astype('f4'), f2.astype('i4'), target_count=goal, agg=4, lossless=False)
            else: p2, t2 = p, f2
            tm = trimesh.Trimesh(p, f2, process=False); q, dist, tri = trimesh.proximity.closest_point(tm, p2); bc = np.clip(trimesh.triangles.points_to_barycentric(tm.triangles[tri], q), 0, 1); bc = np.nan_to_num(bc / (bc.sum(1, keepdims=True) + 1e-9), nan=1 / 3); vi = used[f2[tri]]; mix = lambda A: (A[vi] * bc[..., None]).sum(1)
            nn = mix(N); bad = np.linalg.norm(nn, axis=1) < .3; n2, _ = normals(np.asarray(p2, float), t2); nn[bad] = n2[bad]; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
            if name == 'far': nn = n2 * .5 + nn * .5; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
            # the cloth's own place: a triangle that reaches round the sewn rim goes on in the same direction there, as if the other sheet were folded out
            half = meta[b, 3:5] / 2; c2 = mix(C); side = back[np.where((own[T[:, 0]] == b) & keep)[0]][tri]; c3 = c2[t2].copy(); s3 = side[t2]; e3 = (half - np.abs(c3)); rim = e3.min(2) < STEP * .4; votes = np.where(rim, 0, np.where(s3, 1, -1)).sum(1); flip = ~rim & ((votes[:, None] > 0) != s3); k3 = e3.argmin(2)
            for q3 in (0, 1): m3 = flip & (k3 == q3); c3[..., q3] = np.where(m3, np.sign(c3[..., q3]) * (2 * half[q3] - np.abs(c3[..., q3])), c3[..., q3])
            key = np.c_[t2.reshape(-1), np.round(c3.reshape(-1, 2) * 1e4).astype(int)]; _, first, inv3 = np.unique(key, axis=0, return_index=True, return_inverse=True); v3 = t2.reshape(-1)[first]; c2 = c3.reshape(-1, 2)[first]; li = np.c_[mix(np.c_[sky, sun]), np.ones(len(p2))][v3]; p2 = p2[v3]; nn = nn[v3]; t2 = inv3.reshape(-1, 3)
            P.append(p2); NN.append(nn); CC.append(c2); HF.append(np.tile(half, (len(p2), 1))); LI.append(li); ID.append(np.full(len(p2), b)); TT.append(t2 + n); n += len(p2)
            if name == 'near' and meta[b, 5]:
                L = meta[b, 3]; nx = int(round(L / STEP)); c = np.where(own == b)[0]; x0 = ((nx - 4) / nx - .5) * L; ring = c[np.abs(C[c, 0] - x0) < 1e-4]
                if len(ring) and sky[ring].max() > .05: sp, st = string(X[ring]); sn, _ = normals(sp, st); P.append(sp); NN.append(sn); CC.append(np.zeros((len(sp), 2))); HF.append(np.full((len(sp), 2), .3)); k_ = np.median(sky[ring]); LI.append(np.tile([max(.3, k_), np.median(sun[ring, 0]), np.median(sun[ring, 1]), 0], (len(sp), 1))); ID.append(np.full(len(sp), b)); TT.append(st + n); n += len(sp)
        P, NN, CC, HF, LI, ID, TT = [np.concatenate(v) for v in (P, NN, CC, HF, LI, ID, TT)]; assert len(P) < 65536
        ax = [1, 2, 0]; t = TT  # the wall runs along the world's z, up is y
        out.append((P[:, ax], NN[:, ax], CC, HF, LI, ID, t)); print(name, len(P), 'points', len(t), 'triangles', flush=True)
    with open(dst, 'wb') as f:
        f.write(b'SBAG' + struct.pack('<I', len(out))); [f.write(struct.pack('<II', len(o[0]), len(o[6]))) for o in out]
        for P, NN, CC, HF, LI, ID, t in out:
            q = lambda a, s, ty, lo, hi: np.clip(np.round(a * s), lo, hi).astype(ty); f.write(np.c_[q(P / 2, 32767, '<i2', -32767, 32767), np.zeros(len(P), '<i2')].astype('<i2').tobytes()); f.write(np.c_[q(NN, 127, 'i1', -127, 127), (ID % 127).astype('i1')].tobytes()); f.write(q(CC, 32767, '<i2', -32767, 32767).tobytes()); f.write(np.c_[q(HF / .6, 255, 'u1', 0, 255), (meta[ID, 5] > 0).astype('u1') * 255, np.zeros(len(P), 'u1')].tobytes()); f.write(q(LI, 255, 'u1', 0, 255).tobytes()); b = t.astype('<u2').tobytes(); f.write(b + b'\0' * (-len(b) % 4))
if __name__ == '__main__':
    for a in sys.argv[2:]: n, s = a.split('='); pack(s, f'{sys.argv[1]}/{n}.bin'); 
