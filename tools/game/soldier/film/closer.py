"""the left hand really closes round the fore-end: fingers beside one another, every joint on the wood (before: spread like a claw, the little finger in the air).
closer.py        -> grips_closer.npz ; closer.py put : writes both shapes (aiming, carrying) into game/public/next/film_[abc].bin
Joints and weights are read off the open hand itself, because the old hand.npz is gone."""
import sys, os, json, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); GO = sys.argv[1:]; sys.path[:0] = [HERE, HERE + '/..']; sys.argv = ['fit', HERE + '/../../../../game/public/next/army.bin']; import grips; from grips import J, F4, GIVE, nrm, turn, cKDTree
g = np.load(HERE + '/grips.npz'); OUTF = os.environ.get('OUT', '/tmp/grips_closer.npz'); PUB = grips.PUB
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1)); s = '_l'; wr = J['hand' + s]
BOX = dict(index=(-.040, -.002, .757), middle=(-.0675, -.0405, .757), ring=(-.101, -.0675, .762), pinky=(-.119, -.092, .754)); BACK = dict(index=.024, middle=.024, ring=.024, pinky=.022); TO = dict(index=-15., middle=-8., ring=-9., pinky=-15.)
class Open:
    def __init__(h, m):
        P = h.P = g[m + s + '_flat']; h.ax = {}; lat = {}; al = {}
        for f in F4:
            z0, z1, x = BOX[f]; q = (P[:, 0] > x) & (P[:, 2] > z0) & (P[:, 2] < z1)
            if f == 'pinky': q &= P[:, 2] < -.0925 - (P[:, 0] - .754) * .18
            if f == 'ring': q &= P[:, 2] > -.0885 - (P[:, 0] - .762) * .28
            Q = P[q]; c = Q.mean(0); d = np.linalg.svd(Q - c)[2][0]; d = d * np.sign(d[0]); t = (Q - c) @ d; tip = c + d * t.max(); web = t.max() - t.min(); L = web + BACK[f]; base = tip - d * L; h.ax[f] = base, d, L; v = P - base; al[f] = v @ d; lat[f] = np.linalg.norm(v - np.outer(al[f], d), axis=1)
        A = np.stack([lat[f] for f in F4], 1); thumb = (P[:, 2] > -.006) & (P[:, 0] < .755) & (P[:, 1] < 1.41)
        # the three gaps between the fingers in the open hand, and how sharp each is: soft in the palm, a clean cut past the web
        x, z = P[:, 0], P[:, 2]; cut = [-.0395 + 0 * x, -.0672 - .04 * (x - .77), -.086 - .47 * (x - .755)]; web = [.757, .762, .757]; up = [sm(.5 + (z - c) / (2 * np.where(x > q, .0002, .0002 + .55 * (q - x + .002)))) for c, q in zip(cut, web)]; up = [up[0], np.maximum(up[1], up[0]), np.maximum.reduce(up)]; w = np.stack([up[0], up[1] - up[0], up[2] - up[1], 1 - up[2]], 1); h.W = {}; h.at = {}; h.lost = 0
        for i, f in enumerate(F4):
            b, d, L = h.ax[f]; j2, j3 = .47 * L, .74 * L; o = w[:, i] * ~thumb; h.at[f] = [b, b + d * j2, b + d * j3]; r = al[f]; up = [sm((r + .011) / .024), sm((r - j2 + .006) / .012), sm((r - j3 + .005) / .010)]; h.W[f] = np.stack([o * (up[0] - up[1]), o * (up[1] - up[2]), o * up[2]], 1)
    def bones(h, f, a, side):
        d = h.ax[f][1]; M = turn((0, 1, 0), side, h.at[f][0]); hi = nrm(np.cross(d, [0, -1., 0])); o = []
        for j in range(3): M = M @ turn(hi, a[j], h.at[f][j]); o.append(M)
        return o
    def one(h, f, m, sel):
        X = np.c_[h.P[sel], np.ones(len(sel))]; o = h.P[sel].copy()
        for j in range(3): o += h.W[f][sel, j:j + 1] * ((X @ m[j].T)[:, :3] - h.P[sel])
        return o
def fit(m, w, wood):
    h = Open(m); R, o0 = g[f'{m}{s}_{w}_R'], g[f'{m}{s}_{w}_o']; to = lambda p: (p - wr) @ R.T + o0; new = g[f'{m}{s}_{w}'].copy(); done = None; like = None; mine = sum(h.W[f].sum(1) for f in F4); new = np.where((mine > 0)[:, None], h.P + (new - h.P) * np.clip(1 - mine, 0, 1)[:, None] ** 2, new)
    for f in ('middle', 'index', 'ring', 'pinky'):
        d = h.ax[f][1]; now = np.degrees(np.arctan2(d[2], d[0])); seg = [np.where(h.W[f][:, j] > .5)[0] for j in range(3)]; sel = np.where(h.W[f].sum(1) > .02)[0]; sg = [np.isin(sel, x) for x in seg]; best = (9e9,)
        for goal in TO[f] + np.array([0, 4, 8, -4]) * (1 if f in ('index',) else -1 if f == 'pinky' else 0) if f in ('index', 'pinky') else [TO[f]]:
            side = -np.radians(goal - now)
            def val(a):
                p = h.one(f, h.bones(f, a, side), sel); e = wood(to(p)); c = 0
                for x, k in zip(sg, (.5, 1, 1.2)): v = e[x].min(); c += k * (v if v > -GIVE else 25 * -(v + GIVE) + .0005)
                hit = 0 if done is None else max(0, .0015 - done.query(p[::2])[0].min()); return c + max(0, -(e.min() + GIVE)) * 25 + .004 * abs(a[2] - .6 * a[1]) + 6 * hit + (0 if like is None else .010 * np.abs(np.subtract(a, like)).sum())
            b = (9e9,)
            for a0 in np.arange(-.2, 1.5, .17):
                for a1 in np.arange(.1, 1.8, .17):
                    v = val((a0, a1, .6 * a1)); b = (v, (a0, a1, .6 * a1)) if v < b[0] else b
            st = .08
            while st > .008:
                was = b[1]
                for j in range(3):
                    for e in (-st, st): a = list(b[1]); a[j] = np.clip(a[j] + e, (-.3, .05, .05)[j], (1.6, 1.8, 1.2)[j]); v = val(a); b = (v, tuple(a)) if v < b[0] - 1e-7 else b
                if b[1] == was: st /= 2
            if b[0] < best[0]: best = b[0], b[1], side, goal
        like = best[1]; p = h.one(f, h.bones(f, best[1], best[2]), sel); k = h.W[f][sel].sum(1); new[sel] += p - h.P[sel]; e = wood(to(p)); done = cKDTree(p[k > .5] if done is None else np.r_[done.data, p[k > .5]]); print(m, w, f, 'towards %.0f (was %.0f)' % (best[3], now), 'bent', np.round(np.degrees(best[1])).astype(int), 'mm from the wood', [round(e[x].min() * 1000, 1) for x in sg], 'deepest %.1f' % (e.min() * 1000), flush=True)
    return new
if __name__ == '__main__' and GO[:1] != ['put']:
    wood = grips.Wood((-.09, -.10, .04), (.09, .10, .38)); out = {f'{m}{s}_{w}': fit(m, w, wood) for m in (GO[0] if GO else 'abc') for w in 'AS'}; np.savez(OUTF, **out)

if GO[:1] == ['put']:
    n_ = np.load(OUTF)
    for m in GO[1] if len(GO) > 1 else 'abc':
        fn = PUB + f'film_{m}.bin'; d = open(fn, 'rb').read(); k = struct.unpack('<I', d[:4])[0]; H = json.loads(d[4:4 + k]); b = bytearray(d[4 + k:]); base = np.array(b[:0])
        for L in H:
            v = L['verts']; at = lambda t, q, n: np.frombuffer(bytes(b), t, n, L[q]).copy(); P = at('<f4', 'P', v * 3).reshape(-1, 3).astype(float); N = at('i1', 'N', v * 4).reshape(-1, 4); S = at('u1', 'S', v * 4).reshape(-1, 4); Bn = at('u1', 'B', v * 4).reshape(-1, 4); F = at('<u2', 'F', L['index']).reshape(-1, 3); W = at('<i2', 'H', v * 4).reshape(-1, 4)
            me = np.where(((Bn[:, 0] == 8) | (Bn[:, 1] == 8)) & (Bn[:, 0] != 23))[0]; A0 = g[f'{m}_l_A']; h = Open(m); part = np.c_[np.stack([h.W[f].sum(1) for f in F4], 1), 1e-3 * np.ones(len(A0))].argmax(1); me = me[P[me, 0] > .69]; q, i = cKDTree(A0).query(P[me]); ok = q < .007; me, i = me[ok], i[ok]; nA, nS = np.zeros((len(me), 3)), np.zeros((len(me), 3))   # the small mesh's points lie between those of the full one: each goes with its nearest dozen, like one little plate
            trees = {p: (np.where(part == p)[0], cKDTree(A0[part == p])) for p in range(5)}
            for y, (v_, i_) in enumerate(zip(me, i)):
                ix, tr = trees[part[i_]]; r_, z = tr.query(P[v_], k=9); z = ix[z]; w_ = 1 / (r_ ** 2 + 1e-6); w_ /= w_.sum(); c = w_ @ A0[z]
                for to_, o_ in ((n_[f'{m}_l_A'], nA), (n_[f'{m}_l_S'], nS)):
                    e = w_ @ to_[z]; u_, _, t_ = np.linalg.svd(((A0[z] - c) * w_[:, None]).T @ (to_[z] - e)); o_[y] = (t_.T @ np.diag([1, 1, np.linalg.det(t_.T @ u_.T)]) @ u_.T) @ (P[v_] - c) + e
            k_ = sm(sum(h.W[f].sum(1) for f in F4)[i] / .4)[:, None]; full = np.zeros(v); full[me] = k_[:, 0]; ed = np.r_[F[:, :2], F[:, 1:], F[:, ::2]]; _, wd = np.unique(P.round(5), axis=0, return_inverse=True); wd = wd.ravel()
            for _ in range(3):   # a point of the palm that a curled fingertip touches is no fingertip
                su, ct = np.zeros(wd.max() + 1), np.zeros(wd.max() + 1); np.add.at(su, wd[ed].ravel(), full[ed[:, ::-1]].ravel()); np.add.at(ct, wd[ed].ravel(), 1); av = (su / np.maximum(ct, 1))[wd]; bad = (full - av > .5); full[bad] = 0
            k_ = full[me][:, None]; oS = P[me] + W[me, :3] / 32767 * .16; nA = nA * k_ + P[me] * (1 - k_); nS = nS * k_ + oS * (1 - k_)   # thumb and palm stay as they are in the file
            print(m, len(me), 'points of the hand')
            if not len(me): continue
            D = np.c_[N[:, 3], S[:, 2].astype(int) - 128, S[:, 3].astype(int) - 128] / 127 * .12; new = P.copy(); new[me] = nA; D[me] += P[me] - new[me]; way = nS - nA; W[me, :3] = np.round(way / .16 * 32767); print('widest opening %.3f, other shape %.3f' % (np.abs(D[me]).max(), np.abs(way).max()))
            T = new[F]; fnn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); _, w = np.unique(P.round(5), axis=0, return_inverse=True); w = w.ravel(); acc = np.zeros((w.max() + 1, 3))
            for c in range(3): np.add.at(acc, w[F[:, c]], fnn)
            N[me, :3] = np.round(nrm(acc[w] + 1e-12)[me] * 127); d8 = np.round(np.clip(D / .12, -1, 1) * 127).astype(int); N[me, 3] = d8[me, 0]; S[me, 2:] = d8[me, 1:] + 128
            for q, a in (('P', new.astype('<f4')), ('N', N), ('S', S), ('H', W.astype('<i2'))): b[L[q]:L[q] + a.nbytes] = a.tobytes()
        j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(fn, 'wb').write(struct.pack('<I', len(j)) + j + bytes(b))
