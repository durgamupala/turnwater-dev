"""hidden.py WORK NAME : coats have a lining, shirts sit under waistcoats: made with few triangles these layers cut through each other, and the clothes looked torn (lining showing in dark patches).
Whatever nobody can ever see (shut in on all sides by cloth of the same limb, and two rows of triangles away from every opening) is taken out of NAME_rest.json. Run after rest.py"""
import json, sys, numpy as np
from numba import njit, prange
W, n = sys.argv[1:3]; f = f'{W}/{n}_rest.json'; d = json.load(open(f)); names = json.load(open(f'{W}/{n}.json'))['names']
def limb(k): return 1 if k.endswith('_l') and k.startswith(('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) else 2 if k.endswith('_r') and k.startswith(('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) else 3 if k.endswith('_l') and k.startswith(('calf', 'foot', 'ball', 'thigh')) else 4 if k.endswith('_r') and k.startswith(('calf', 'foot', 'ball', 'thigh')) else 0
R = np.array([limb(k) for k in names]); tri, who, reg, back, rows = [], [], [], [], []
def shells(P, F):
    key = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); G = key[F]
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    m = key.max() + 1; e = np.r_[G[:, [0, 1]], G[:, [1, 2]]]; c = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)), False)[1]; return G, c[G[:, 0]], m
k = 0
for i, q in enumerate(d):
    P = np.array(q['P']).reshape(-1, 3); F = np.array(q['I']).reshape(-1, 3); G, c, m = shells(P, F); J = np.array(q['J']).reshape(-1, 4).astype(int); w = np.array(q['W']).reshape(-1, 4); arm = np.zeros((len(P), 5))
    for a in range(4): np.add.at(arm, (np.arange(len(P)), R[J[:, a]]), w[:, a])
    tri.append(P[F]); who.append(c + k); k += c.max() + 1; reg.append(arm[F].sum(1).argmax(1)); rows.append((G, m)); back.append(len(F))
T = np.concatenate(tri); who = np.concatenate(who); reg = np.concatenate(reg); C = T.mean(1); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
FAR, S = .5, .03; lo = T.min((0, 1)) - .01; dim = (np.ceil((T.max((0, 1)) + .01 - lo) / S)).astype(int) + 1
a0 = np.floor((T.min(1) - lo) / S).astype(int); a1 = np.floor((T.max(1) - lo) / S).astype(int); cells, ids = [], []
for t in range(len(T)):
    for x in range(a0[t, 0], a1[t, 0] + 1):
        for y in range(a0[t, 1], a1[t, 1] + 1):
            for z in range(a0[t, 2], a1[t, 2] + 1): cells.append((x * dim[1] + y) * dim[2] + z); ids.append(t)
cells, ids = np.array(cells), np.array(ids); o = np.argsort(cells, kind='stable'); cells, ids = cells[o], ids[o]; start = np.searchsorted(cells, np.arange(dim.prod() + 1))
g = np.random.default_rng(3).normal(size=(4000, 3)); g /= np.linalg.norm(g, axis=1, keepdims=True); D = []
for v in g[g[:, 2] > .42]:
    if all(v @ u < .93 for u in D): D.append(v)
D = np.array(D[:24])
ok = np.zeros((5, 5), bool); ok[range(5), range(5)] = True; ok[0, 3] = ok[0, 4] = ok[3, 0] = ok[4, 0] = True   # an arm that hangs beside the coat hides nothing: it will be lifted
@njit
def strikes(T, u, px, py, pz, vx, vy, vz, FAR):
    ax, ay, az = T[u, 0, 0], T[u, 0, 1], T[u, 0, 2]; bx, by, bz = T[u, 1, 0] - ax, T[u, 1, 1] - ay, T[u, 1, 2] - az; cx, cy, cz = T[u, 2, 0] - ax, T[u, 2, 1] - ay, T[u, 2, 2] - az
    hx, hy, hz = vy * cz - vz * cy, vz * cx - vx * cz, vx * cy - vy * cx; de = bx * hx + by * hy + bz * hz
    if abs(de) < 1e-14: return False
    tx, ty, tz = px - ax, py - ay, pz - az; a = (tx * hx + ty * hy + tz * hz) / de
    if a < 0 or a > 1: return False
    qx, qy, qz = ty * bz - tz * by, tz * bx - tx * bz, tx * by - ty * bx; b = (vx * qx + vy * qy + vz * qz) / de
    if b < 0 or a + b > 1: return False
    r = (cx * qx + cy * qy + cz * qz) / de; return r > 0 and r < FAR
@njit(parallel=True)
def lined(T, C, N, who, start, ids, lo, dim, S, thick):
    """is there, right behind it, the other side of the same cloth?"""
    n = len(T); o = np.full(n, -1)
    for t in prange(n):
        vx, vy, vz = -N[t, 0], -N[t, 1], -N[t, 2]; last = -1
        for e in range(4):
            s = e * thick / 3; a, b, c = int((C[t, 0] + vx * s - lo[0]) / S), int((C[t, 1] + vy * s - lo[1]) / S), int((C[t, 2] + vz * s - lo[2]) / S); g = (a * dim[1] + b) * dim[2] + c
            if g == last: continue
            last = g
            for j in range(start[g], start[g + 1]):
                u = ids[j]
                if u != t and N[u, 0] * vx + N[u, 1] * vy + N[u, 2] * vz > .5 and strikes(T, u, C[t, 0], C[t, 1], C[t, 2], vx, vy, vz, thick): o[t] = u; break
            if o[t] >= 0: break
    return o
@njit(parallel=True)
def look(T, C, N, who, reg, start, ids, lo, dim, D, ok, S, FAR):
    n = len(T); share = np.zeros(n)
    for t in prange(n):
        zx, zy, zz = N[t, 0], N[t, 1], N[t, 2]
        if abs(zx) < .8: xx, xy, xz = 0., -zz, zy
        else: xx, xy, xz = zz, 0., -zx
        l = np.sqrt(xx * xx + xy * xy + xz * xz) + 1e-12; xx /= l; xy /= l; xz /= l; yx, yy, yz = zy * xz - zz * xy, zz * xx - zx * xz, zx * xy - zy * xx; hits = 0
        px, py, pz = C[t, 0] + zx * .0008, C[t, 1] + zy * .0008, C[t, 2] + zz * .0008
        for k in range(len(D)):
            vx, vy, vz = xx * D[k, 0] + yx * D[k, 1] + zx * D[k, 2], xy * D[k, 0] + yy * D[k, 1] + zy * D[k, 2], xz * D[k, 0] + yz * D[k, 1] + zz * D[k, 2]; hit = False; last = -1
            for e in range(int(FAR / (S * .25)) + 1):
                s = e * S * .25; a, b, c = int((px + vx * s - lo[0]) / S), int((py + vy * s - lo[1]) / S), int((pz + vz * s - lo[2]) / S)
                if a < 0 or b < 0 or c < 0 or a >= dim[0] or b >= dim[1] or c >= dim[2]: continue
                g = (a * dim[1] + b) * dim[2] + c
                if g == last: continue
                last = g
                for j in range(start[g], start[g + 1]):
                    u = ids[j]
                    if u != t and ok[reg[t], reg[u]] and strikes(T, u, px, py, pz, vx, vy, vz, FAR): hit = True; break
                if hit: break
            if hit: hits += 1
        share[t] = hits / len(D)
    return share
share = look(T, C, N, who, reg, start, ids, lo, dim, D, ok, S, FAR); i0 = 0; pair = lined(T, C, N, who, start, ids, lo, dim, S, .016); inner = (pair >= 0) & (share > .45) & (share > share[pair] + .2)
for q, (G, m), c in zip(d, rows, back):
    h = share[i0:i0 + c] > .9; li = inner[i0:i0 + c]; i0 += c
    if q['kind'] in ('head', 'eyes', 'hair', 'bits'): continue
    for _ in range(2): seen = np.zeros(m, bool); seen[G[~h].ravel()] = True; h &= ~seen[G].any(1)
    if q['kind'] == 'cloth': seen = np.zeros(m, int); np.add.at(seen, G[~li].ravel(), 1); h |= li & (seen[G] == 0).any(1)   # the lining goes whole, but for the row that folds round the hem: cloth is drawn from both sides
    print(n, q['n'], c, 'triangles,', int(h.sum()), 'never seen'); F = np.array(q['I']).reshape(-1, 3)[~h]; u, F2 = np.unique(F, return_inverse=True)
    for k_, s in (('P', 3), ('N', 3), ('UV', 2), ('J', 4), ('W', 4)):
        if q.get(k_): q[k_] = np.array(q[k_]).reshape(-1, s)[u].ravel().tolist()
    q['I'] = F2.ravel().tolist()
json.dump(d, open(f, 'w'))
