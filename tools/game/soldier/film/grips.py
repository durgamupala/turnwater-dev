"""his hands really close on this rifle.   grips.py HAND.npz [...]  -> grips.npz
Every way he holds it (WAYS) is where the hand lies in the rifle's own axes; then each finger joint bends until its skin touches the wood. HAND.npz comes from handflat.py.
regrip.py afterwards puts the hands into the men's files and every movement on these grips."""
import sys, os, json, struct, numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..'); PUB = HERE + '/../../../../game/public/next/'
if __name__ == '__main__': ARGS = sys.argv[1:]; sys.argv = ['fit', PUB + 'army.bin']
from fit import J, B
SCALE = .92; F4 = ('index', 'middle', 'ring', 'pinky'); nrm = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
"""side, way: the fingers' direction, the thumb's, how far along the wood (0 = the small of the stock, + to the muzzle), and how far from the wrist the wood lies"""
WAYS = {'_r': dict(A=((.63, -.34, .70), (-.57, .41, .71), -.095), S=((-.27, -.93, .26), (-.23, .33, .92), -.10)),
        '_l': dict(A=((-.71, .33, .62), (.61, -.15, .78), .165), S=((-.94, -.02, .35), (.35, -.10, .93), .27))}
def rel(s, f, t):
    f = nrm(np.array(f, float)); t = np.array(t, float); t = nrm(t - (t @ f) * f); k = 1 if s == '_l' else -1; N = np.stack([f, np.cross(f, t), t], 1); N0 = np.stack([[k, 0, 0], np.cross([k, 0, 0], [0, 0, 1.]), [0, 0, 1.]], 1); return N @ N0.T
def film(m):
    d = open(PUB + f'film_{m}.bin', 'rb').read(); k = struct.unpack('<I', d[:4])[0]; L = json.loads(d[4:4 + k])[0]; g = lambda t, o, n: np.frombuffer(d, t, n, 4 + k + o); v = L['verts']; return g('<f4', L['P'], v * 3).reshape(-1, 3).astype(float), g('u1', L['B'], v * 4).reshape(-1, 4), g('<u2', L['F'], L['index']).reshape(-1, 3)
class Wood:
    """how far a point is from the rifle, minus = inside; on a grid of 2 mm"""
    def __init__(s, lo, hi, h=.002):
        keep = f"/tmp/wood_{lo[2]}_{hi[2]}.npz"
        P, Bn, F = film('a'); r = Bn[:, 0] == 23; T = P[F[r[F].all(1)]]; s.lo, s.h = np.array(lo), h; n = np.round((np.array(hi) - s.lo) / h).astype(int) + 1; s.n = n
        if os.path.exists(keep): s.d = np.load(keep)['d']; return
        g = s.lo + np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1) * h; Q = g.reshape(-1, 3)
        rng = np.random.default_rng(0); T = T[(T[..., 2].max(1) > lo[2] - .05) & (T[..., 2].min(1) < hi[2] + .05)]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); i = rng.choice(len(T), 400000, p=a / a.sum()); u = rng.random((400000, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]; D = T[i, 0] + (T[i, 1] - T[i, 0]) * u[:, :1] + (T[i, 2] - T[i, 0]) * u[:, 1:]
        d = cKDTree(D).query(Q)[0]; w = np.zeros(len(Q)); T = P[F[r[F].all(1)]]; I = np.where((Q[:, 0] > -.03) & (Q[:, 0] < .07) & (Q[:, 1] > -.09) & (Q[:, 1] < .042))[0]; q = Q[I].astype(np.float32); v = np.zeros(len(I))
        for t in T.astype(np.float32): a, b, c = t[0] - q, t[1] - q, t[2] - q; A, Bb, C = np.sqrt((a * a).sum(1)), np.sqrt((b * b).sum(1)), np.sqrt((c * c).sum(1)); v += np.arctan2(a[:, 0] * (b[:, 1] * c[:, 2] - b[:, 2] * c[:, 1]) + a[:, 1] * (b[:, 2] * c[:, 0] - b[:, 0] * c[:, 2]) + a[:, 2] * (b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0]), A * Bb * C + (a * b).sum(1) * C + (b * c).sum(1) * A + (c * a).sum(1) * Bb)
        w[I] = v
        s.d = np.where(w / (2 * np.pi) > .5, -d, d).reshape(n); np.savez(keep, d=s.d)
    def __call__(s, p):
        x = np.clip((p - s.lo) / s.h, 0, np.array(s.n) - 1.001); i = x.astype(int); f = x - i; o = 0
        for c in np.ndindex(2, 2, 2): o = o + s.d[tuple((i + c).T)] * np.prod(np.where(c, f, 1 - f), axis=1)
        return o
def turn(ax, a, at): ax = nrm(np.array(ax, float)); x, y, z = ax; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); M = np.eye(4); M[:3, :3] = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K; M[:3, 3] = at - M[:3, :3] @ at; return M
class Hand:
    """the open hand in the soldier's rest pose"""
    def __init__(h, z, s):
        k = 1 if s == '_l' else -1; at = z['J'][-2 if s == '_l' else -1]; h.s, h.k = s, k; me = z['flat'][:, 0] * k > 0; h.me = me; go = lambda p: J['hand' + s] + SCALE * (p - at); h.P = go(z['flat'][me]); names = list(z['names']); h.W = {}; h.shut = go(z['shut'][me])
        for f in F4 + ('thumb',): h.W[f] = np.stack([z['W'][me][:, names.index(f'{f}_{j}{s}')] for j in ('01', '02', '03')], 1)
        h.at = {f: [go(z['J'][names.index(f'{f}_{j}{s}')]) for j in ('01', '02', '03')] for f in F4 + ('thumb',)}; h.tail = {f: go(z['tail'][names.index(f'{f}_03{s}')]) for f in F4 + ('thumb',)}
        fing = sum(w.sum(1) for w in h.W.values()); h.palm = (fing < .1) & (h.P[:, 0] * k > J['hand' + s][0] * k + .025) & (h.P[:, 1] < J['hand' + s][1] - .004)
    def bones(h, f, a, side=0., spread=(0, 0)):
        """the three bone turns of finger f, bent by a[0..2]; the thumb goes round to face them by `spread`"""
        A = h.at[f]; o = []; M = np.eye(4)
        if f == 'thumb':
            d = nrm(h.tail[f] - A[0]); M = turn((h.k, 0, 0), spread[0] * h.k, A[0]) @ turn((0, 1, 0), spread[1] * h.k, A[0]); hinge = nrm(np.cross(d, np.array([0, -1., 0]) + .55 * np.array([h.k, 0, 0])))   # the thumb bends across the palm
            for j in range(3): M = M @ turn(hinge, a[j], A[j]); o.append(M)
        else:
            M = turn((0, 1, 0), side * h.k, A[0])
            for j in range(3): M = M @ turn((0, 0, -h.k), a[j], A[j]); o.append(M)
        return o
    def pose(h, pose):
        X = np.c_[h.P, np.ones(len(h.P))]; o = h.P.copy()
        for f, m in pose.items():
            for j in range(3): o += h.W[f][:, j:j + 1] * ((X @ m[j].T)[:, :3] - h.P)
        return o
    def one(h, f, m, sel):
        X = np.c_[h.P[sel], np.ones(len(sel))]; o = h.P[sel].copy()
        for j in range(3): o += h.W[f][sel, j:j + 1] * ((X @ m[j].T)[:, :3] - h.P[sel])
        return o
GIVE = .0012   # skin gives way by this much
def close(h, wood, s, f, t, z, fixed=None):
    R = rel(s, f, t); k = h.k; wr = J['hand' + s]; best = None; seg = {q: [np.where(h.W[q][:, j] > .45)[0] for j in range(3)] for q in h.W}; ax_ = np.array([0, 0, 1.]); fv = R @ [k, 0, 0.]; nv = R @ [0, -1., 0]
    for far in (np.arange(.060, .085, .006) if fixed is None else [0]):   # how far out in the palm the wood lies
        o = np.array([0, 0, z]) - R @ (np.array([k * far, -.03, 0])); o[2] = z - (R @ np.array([k * far, 0, 0]))[2]; g = lambda p: (p - wr) @ R.T + o
        if fixed is not None: o = fixed
        for _ in range(12 if fixed is None else 0):
            m = wood(g(h.P[h.palm])).min()
            if m > .1: break
            o = o - nv * (-(m + GIVE)) if False else o + nv * (m + GIVE)
        pose = {}; cost = 0
        for i, q in enumerate(F4):
            sel = np.where(h.W[q].sum(1) > .3)[0]; sg = [np.isin(sel, x) for x in seg[q]]; side = (.05, 0, -.05, -.10)[i]; bst = (9e9,)
            def val(a):
                d = wood(g(h.one(q, h.bones(q, a, side), sel))); c = 0
                for x, w in zip(sg, (.7, 1, 1.1)): m = d[x].min(); c += w * (m if m > -GIVE else 25 * -(m + GIVE) + .0005)
                return c + max(0, -(d.min() + GIVE)) * 25 + .0006 * abs(a[2] - .6 * a[1])
            for a in np.arange(-.2, 1.55, .15):
                for b in np.arange(0, 1.85, .15):
                    for c in (.3 * b, .7 * b):
                        v = val((a, b, c));
                        if v < bst[0]: bst = v, (a, b, c)
            st = .07
            while st > .008:
                a0 = bst[1]; 
                for j in range(3):
                    for e in (-st, st):
                        a = list(bst[1]); a[j] = np.clip(a[j] + e, (-.3, 0, 0)[j], (1.6, 1.9, 1.3)[j]); v = val(a)
                        if v < bst[0] - 1e-7: bst = v, tuple(a)
                if bst[1] == a0: st /= 2
            pose[q] = h.bones(q, bst[1], side); cost += bst[0]
        if best is None or cost < best[0]: best = cost, far, o, pose
    cost, far, o, pose = best; g = lambda p: (p - wr) @ R.T + o; q = 'thumb'; sel = np.where(h.W[q].sum(1) > .3)[0]; sg = [np.isin(sel, x) for x in seg[q]]; fingers = cKDTree(h.pose(pose)[sum(h.W[x].sum(1) for x in F4) > .5]); rng = np.random.default_rng(3); bst = (9e9,)
    def val(a):
        p = h.one(q, h.bones(q, a[2:], spread=a[:2]), sel); d = wood(g(p)); c = sum(w * (m if (m := d[x].min()) > -GIVE else 25 * -(m + GIVE)) for x, w in zip(sg, (.5, 1, 1.3))); near = fingers.query(p[::3])[0].min(); return c + max(0, -(d.min() + GIVE)) * 25 + 2 * max(0, .006 - near) + .0015 * (a[0] ** 2 + a[1] ** 2 + .5 * (a[3] - a[4]) ** 2)
    lo, hi = np.array([-.5, -.7, -.3, -.1, -.1]), np.array([1.1, .5, .6, .9, 1.1])
    for _ in range(2500): a = rng.uniform(lo, hi); v = val(a); bst = (v, a) if v < bst[0] else bst
    for r in (.2, .1, .05, .02):
        for _ in range(250): a = np.clip(bst[1] + rng.normal(size=5) * r * (hi - lo), lo, hi); v = val(a); bst = (v, a) if v < bst[0] else bst
    pose[q] = h.bones(q, bst[1][2:], spread=bst[1][:2]); P = h.pose(pose); d = wood(g(P)); rep = {x: ' '.join('%.1f' % (d[seg[x][j]].min() * 1000) for j in range(3)) for x in F4 + ('thumb',)}
    return R, o, P, far, d.min() * 1000, d[h.palm].min() * 1000, rep, cost
if __name__ == '__main__':
    W = {'_r': Wood((-.09, -.12, -.20), (.09, .09, .02)), '_l': Wood((-.09, -.10, .04), (.09, .10, .38))}; out = {}
    for path in ARGS:
        z = np.load(path); man = os.path.basename(os.path.dirname(os.path.abspath(path)))[-1]
        for s in '_r', '_l':
            h = Hand(z, s); out[f'{man}{s}_me'] = h.me; out[f'{man}{s}_shut'] = h.shut; out[f'{man}{s}_flat'] = h.P
            for w, (f, t, at) in WAYS[s].items():
                R, o, P, far, deep, palm, rep, cost = close(h, W[s], s, f, t, at, out.get(f'a{s}_{w}_o'));   # one place for all three men, they share their movements
                print(man, s, w, 'wood %.0f mm out, deepest %.1f mm, palm %.1f, joints:' % (far * 1000, deep, palm), rep, flush=True); out[f'{man}{s}_{w}'] = P; out[f'{man}{s}_{w}_R'] = R; out[f'{man}{s}_{w}_o'] = o
    np.savez(os.environ.get('OUT', 'grips.npz'), **out)
