"""A wall of filled burlap sacks, by calculation: python sacks.py <seed> <half length m> <out.npz> [steps]
Every sack is two sheets of cloth sewn along the rim, or tied at the mouth. Earth inside presses outwards, more at the bottom than at the top, and never changes its volume; so a sack sags,
flattens where another lies on it, and creases where the cloth has too much room. They are laid like bricks: two side by side along the wall, or two across it. x along the wall, y through it, z up."""
import sys, math, time, numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
HD, H, ROWS, STEP = .40, 1.05, 8, .017

def bag(L, W, tied, r):
    """flat bag L x W as points, edges, triangles; cloth place of each point in metres (u, v); which points the string holds"""
    nx, ny = int(round(L / STEP)), int(round(W / STEP)); idx = -np.ones((2, nx + 1, ny + 1), int); V = []; C = []
    for s in (0, 1):
        for i in range(nx + 1):
            for j in range(ny + 1):
                rim = i in (0, nx) or j in (0, ny)
                if s and rim and not (tied and i == nx and 0 < j < ny): idx[s, i, j] = idx[0, i, j]; continue
                x, y = (i / nx - .5) * L, (j / ny - .5) * W; idx[s, i, j] = len(V); V.append((x, y, (1 - 2 * s) * .010 * (1 - abs(2 * i / nx - 1) ** 6) * (1 - abs(2 * j / ny - 1) ** 6) + r.normal() * .0008)); C.append((x, y))
    E, T, B = [], [], []
    for s in (0, 1):
        g = idx[s]
        for i in range(nx + 1):
            for j in range(ny + 1):
                a = g[i, j]
                if i < nx: E.append((a, g[i + 1, j], 0))
                if j < ny: E.append((a, g[i, j + 1], 0))
                if i < nx and j < ny:
                    E += [(a, g[i + 1, j + 1], 1), (g[i + 1, j], g[i, j + 1], 1)]; q = [a, g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]]; q = q if s == 0 else q[::-1]
                    k = (i + j) % 2; T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if k else [(q[1], q[2], q[3]), (q[1], q[3], q[0])]
                if i < nx - 1: B.append((a, g[i + 2, j], 2))
                if j < ny - 1: B.append((a, g[i, j + 2], 2))
    E = np.array(sorted({(min(a, b), max(a, b), k) for a, b, k in E + B if a != b})); V = np.array(V); C = np.array(C)
    ring = np.unique(np.concatenate([idx[0, nx - 4], idx[1, nx - 4]])) if tied else np.zeros(0, int)
    return V, E, np.array(T), C, ring, nx, ny

def layout(HL, r):
    """courses like bricks: (x, y, yaw, L, W, tied, z)"""
    out = []; h = H / ROWS
    for k in range(ROWS):
        x = -HL; first = True; shift = k % 2
        while x < HL - .12:
            left = HL - x; cross = (first and shift) or (not first and r.random() < .20 and left > .8)
            if cross:
                n = 1 if first else 2
                for q in range(n):
                    w = .335 if left > .5 else left; out.append((x + w / 2, 0, (math.pi / 2) * (1 if r.random() < .5 else -1) + r.normal() * .05, .90, w * 1.24, r.random() < .55, k * h)); x += w
            else:
                n = max(1, round(left / .60)); w = left / n * (1 + (r.random() - .5) * .14 if n > 1 else 1); w = min(w, left)
                for v in (-1, 1): out.append((x + w / 2 + r.normal() * .012, v * (HD * .5 - .004 + r.normal() * .008), (0 if r.random() < .5 else math.pi) + r.normal() * .045, w * 1.13 + .02, .475 * (1 + r.normal() * .02), r.random() < .3, k * h))
                x += w
            first = False
    return out

@njit(parallel=True, fastmath=True)
def solve_edges(X, E, L0, K, start, count):
    for b in prange(len(start)):
        for q in range(start[b], start[b] + count[b]):
            i, j = E[q, 0], E[q, 1]; dx, dy, dz = X[i, 0] - X[j, 0], X[i, 1] - X[j, 1], X[i, 2] - X[j, 2]; d = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9; k = K[q]; c = (d - L0[q]) / d * .5 * (k if d > L0[q] else k * .35)
            X[i, 0] -= c * dx; X[i, 1] -= c * dy; X[i, 2] -= c * dz; X[j, 0] += c * dx; X[j, 1] += c * dy; X[j, 2] += c * dz

@njit(parallel=True, fastmath=True)
def fill(X, F, T, ts, tc, vs, vc, V0, stiff, rho):
    """how the earth presses on the cloth: force on each point"""
    vol = np.zeros(len(ts))
    for b in prange(len(ts)):
        top = -9.; cx = cy = cz = 0.
        for i in range(vs[b], vs[b] + vc[b]):
            top = max(top, X[i, 2]); cx += X[i, 0]; cy += X[i, 1]; cz += X[i, 2]; F[i, 0] = F[i, 1] = F[i, 2] = 0.
        cx /= vc[b]; cy /= vc[b]; cz /= vc[b]; v = 0.
        for t in range(ts[b], ts[b] + tc[b]):
            a, p, c = T[t]; ax, ay, az = X[a, 0] - cx, X[a, 1] - cy, X[a, 2] - cz; bx, by, bz = X[p, 0] - cx, X[p, 1] - cy, X[p, 2] - cz; dx, dy, dz = X[c, 0] - cx, X[c, 1] - cy, X[c, 2] - cz
            v += (ax * (by * dz - bz * dy) - ay * (bx * dz - bz * dx) + az * (bx * dy - by * dx)) / 6
        vol[b] = v; p0 = max(-2e3, min(4e4, stiff * (V0[b] - v) / V0[b]))
        for t in range(ts[b], ts[b] + tc[b]):
            a, p, c = T[t]; ux, uy, uz = X[p, 0] - X[a, 0], X[p, 1] - X[a, 1], X[p, 2] - X[a, 2]; wx, wy, wz = X[c, 0] - X[a, 0], X[c, 1] - X[a, 1], X[c, 2] - X[a, 2]
            nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx; z = (X[a, 2] + X[p, 2] + X[c, 2]) / 3; P = (p0 + rho * 9.81 * (top - z)) / 6
            for i in (a, p, c): F[i, 0] += P * nx; F[i, 1] += P * ny; F[i, 2] += P * nz
    return vol

@njit(parallel=True, fastmath=True)
def touch(X, O, T, cand, thick, mu, lim, own, tb, home3):
    """points stay outside the other sacks, and rub on them; ground at 0"""
    n = len(X); D = np.zeros((n, 3))
    for i in prange(n):
        best = 1e9; bn0 = bn1 = bn2 = 0.; sx = sy = sz = 0.; bt = -1
        for q in range(cand.shape[1]):
            t = cand[i, q]
            if t < 0: continue
            a, b, c = T[t]; abx, aby, abz = X[b, 0] - X[a, 0], X[b, 1] - X[a, 1], X[b, 2] - X[a, 2]; acx, acy, acz = X[c, 0] - X[a, 0], X[c, 1] - X[a, 1], X[c, 2] - X[a, 2]; apx, apy, apz = X[i, 0] - X[a, 0], X[i, 1] - X[a, 1], X[i, 2] - X[a, 2]
            nx, ny, nz = aby * acz - abz * acy, abz * acx - abx * acz, abx * acy - aby * acx; l = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12; nx /= l; ny /= l; nz /= l; d = apx * nx + apy * ny + apz * nz
            # a sack above another can only be pushed up by it, one beside it only sideways: so none slips into its neighbour
            A, Q = own[i], tb[t]; hz = home3[A, 2] - home3[Q, 2]
            if hz > .05:
                if nz < .05: continue
            elif hz < -.05:
                if nz > -.05: continue
            else:
                hx, hy = home3[A, 0] - home3[Q, 0], home3[A, 1] - home3[Q, 1]; hl = math.sqrt(hx * hx + hy * hy) + 1e-9
                if (nx * hx + ny * hy) / hl < .1: continue
            d00 = abx * abx + aby * aby + abz * abz; d01 = abx * acx + aby * acy + abz * acz; d11 = acx * acx + acy * acy + acz * acz; d20 = apx * abx + apy * aby + apz * abz; d21 = apx * acx + apy * acy + apz * acz; den = d00 * d11 - d01 * d01 + 1e-14; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
            if v > -.15 and w > -.15 and v + w < 1.15 and abs(d) < best and d > -.09: best = abs(d); sd = d; bn0, bn1, bn2 = nx, ny, nz; bt = t
        if bt >= 0 and sd < thick:
            p = min(lim, thick - sd) * .5; D[i, 0] += p * bn0; D[i, 1] += p * bn1; D[i, 2] += p * bn2
            mx, my, mz = X[i, 0] - O[i, 0], X[i, 1] - O[i, 1], X[i, 2] - O[i, 2]; s = mx * bn0 + my * bn1 + mz * bn2; mx -= s * bn0; my -= s * bn1; mz -= s * bn2; m = math.sqrt(mx * mx + my * my + mz * mz) + 1e-12; f = min(1., mu * p / m); D[i, 0] -= f * mx; D[i, 1] -= f * my; D[i, 2] -= f * mz
        if X[i, 2] < 0:
            D[i, 2] -= X[i, 2]; D[i, 0] -= .7 * (X[i, 0] - O[i, 0]); D[i, 1] -= .7 * (X[i, 1] - O[i, 1])
    for i in prange(n):
        X[i, 0] += D[i, 0]; X[i, 1] += D[i, 1]; X[i, 2] += D[i, 2]

def run(seed, HL, steps=2600, say=print):
    r = np.random.default_rng(seed); S = layout(HL, r); X = []; E = []; K = []; L0 = []; T = []; C = []; own = []; rings = []; vs = []; vc = []; es = []; ec = []; ts = []; tc = []; V0 = []; meta = []; n = 0
    for b, (x, y, yaw, L, W, tied, z) in enumerate(S):
        V, e, t, c, ring, nx, ny = bag(L, W, tied, r); co, si = math.cos(yaw), math.sin(yaw); P = np.c_[V[:, 0] * co - V[:, 1] * si + x, V[:, 0] * si + V[:, 1] * co + y, V[:, 2] + z + .06]
        # the bag starts shorter and narrower than it is: the cloth has room to fold
        P[:, :2] = (P[:, :2] - [x, y]) * .77 + [x, y]; e = e[r.permutation(len(e))]; rest = np.linalg.norm(c[e[:, 0]] - c[e[:, 1]], axis=1)
        vs.append(n); vc.append(len(V)); es.append(sum(map(len, E))); ec.append(len(e)); ts.append(sum(map(len, T))); tc.append(len(t)); X.append(P); E.append(e[:, :2] + n); K.append(np.choose(e[:, 2], [1., .35, .06])); L0.append(rest); T.append(t + n); C.append(c); own += [b] * len(V); rings.append(ring + n); n += len(V)
        full = .130 * (L * .84) * (W * .76) * (1 + r.normal() * .06); V0.append(full * (.94 if tied else 1)); meta.append((x, y, yaw, L, W, tied, z))
    X, E, K, L0, T, C, own = np.concatenate(X), np.concatenate(E), np.concatenate(K), np.concatenate(L0), np.concatenate(T), np.concatenate(C), np.array(own); vs, vc, es, ec, ts, tc, V0 = map(np.array, (vs, vc, es, ec, ts, tc, V0)); O = X.copy(); F = np.zeros_like(X); m = 24. / vc[own][:, None]; dt = 1 / 420.; cand = None; tb = own[T[:, 0]]; t0 = time.time(); say(len(S), 'sacks', n, 'points')
    home = np.array([q[:2] for q in S]); home3 = np.array([[q[0], q[1], q[6]] for q in S], float); tilt = r.normal(size=(len(S), 2)) * [.02, .04]
    for k in range(steps):
        g = min(1, k / (steps * .35)); V = V0 * (.12 + .88 * g)
        if k % 10 == 0:
            mid = X[T].mean(1); tree = cKDTree(mid); d, q = tree.query(X, k=40, workers=4); q = np.where(tb[q] != own[:, None], q, -1); q = np.where(d < .09, q, -1); o = np.argsort(q < 0, axis=1, kind='stable')[:, :14]; cand = np.take_along_axis(q, o, 1)
        vol = fill(X, F, T, ts, tc, vs, vc, V, 6e4, 1500.); vel = (X - O) * (.94 if k < steps * .8 else .85); N = X + vel + F / m * dt * dt; N[:, 2] -= .15 * 9.81 * dt * dt; mv = N - X; l = np.linalg.norm(mv, axis=1, keepdims=True); N = X + mv * np.minimum(1, .004 / (l + 1e-9)); O = X; X = N
        for it in range(7):
            solve_edges(X, E, L0, K, es, ec)
            for q in rings:
                if len(q): c0 = X[q].mean(0); dv = X[q] - c0; l = np.linalg.norm(dv, axis=1, keepdims=True); goal = .016 + .10 * max(0, 1 - g * 1.6); X[q] -= dv * np.maximum(0, 1 - goal / (l + 1e-9)) * .6
            if it % 2 == 0: touch(X, O, T, cand, .005, .7, .012, own, tb, home3)
        # the men lay each sack in its place, along the string, and level: it may sag and turn a little, not wander
        N = np.add.reduceat; co = N(X, vs) / vc[:, None]; dx = X - co[own]; ax = np.array([[math.cos(q[2]), math.sin(q[2])] for q in S]) if k == 0 else ax; hold = .14 if k < steps * .8 else .05
        for d_ in (ax, np.c_[-ax[:, 1], ax[:, 0]]):
            a = (dx[:, :2] * d_[own]).sum(1); sl = N(a * dx[:, 2], vs) / N(a * a, vs); mv = -hold * (sl - tilt[:, 0 if d_ is ax else 1])[own] * a; X[:, 2] += mv; O[:, 2] += mv
        side = np.c_[-ax[:, 1], ax[:, 0]]; a = (dx[:, :2] * ax[own]).sum(1); b = (dx[:, :2] * side[own]).sum(1); tw = N(a * b, vs) / N(a * a, vs); mv = -hold * tw[own][:, None] * a[:, None] * side[own] + hold * (home - co[:, :2])[own]; X[:, :2] += mv; O[:, :2] += mv
        # a board beaten on top, and on both faces: the men dress the wall with the back of a spade
        if k > steps * .4: X[:, 2] = np.minimum(X[:, 2], H + .015)
        X[:, 1] = np.clip(X[:, 1], -HD - .045, HD + .045); X[:, 0] = np.clip(X[:, 0], -HL - .045, HL + .045)
        if k % 400 == 0 or k == steps - 1: say(k, 'top %.3f' % X[:, 2].max(), 'fill %.2f' % (vol / V0).mean(), 'moves %.2f mm' % (np.abs(X - O).max() * 1e3), '%.0f s' % (time.time() - t0), flush=True)
    return dict(X=X, T=T, C=C, own=own, meta=np.array(meta, float), HL=HL, vs=vs, vc=vc)
if __name__ == '__main__': np.savez_compressed(sys.argv[3], **run(int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[4]) if len(sys.argv) > 4 else 2600))
