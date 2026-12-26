"""One blast in the ground, worked out as moving air (numba, about ten minutes on 4 cores) and photographed into a table of pictures.
Air: buoyancy, two-step advection, exact pressure by cosine transforms. What is in it: soot, thrown earth, heat.
The spikes are clods on real arcs that drag dust behind them. blast.py out.npz [cells across]"""
import sys, time, numpy as np, scipy.fft as sf
from numba import njit, prange, set_num_threads
set_num_threads(4); OUT = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 144
L = 2.0; dx = L / N; NX = NY = N; NZ = int(N * 1.0)          # the box is 2 wide, 2 high; 1 = the height the first throw reaches
T_END = 6.0; FR = 64; POW = 1.75; TF = T_END * (np.arange(FR) / (FR - 1)) ** POW + .012
rng = np.random.default_rng(7)

@njit(parallel=True, fastmath=True)
def advect(q, u, v, w, dt, out):
    nx, ny, nz = q.shape
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                x = min(max(i - dt * u[i, j, k], 0.), nx - 1.001); y = min(max(j - dt * v[i, j, k], 0.), ny - 1.001); z = min(max(k - dt * w[i, j, k], 0.), nz - 1.001)
                a = int(x); b = int(y); c = int(z); f = x - a; g = y - b; h = z - c
                out[i, j, k] = ((q[a, b, c] * (1 - h) + q[a, b, c + 1] * h) * (1 - g) + (q[a, b + 1, c] * (1 - h) + q[a, b + 1, c + 1] * h) * g) * (1 - f) + ((q[a + 1, b, c] * (1 - h) + q[a + 1, b, c + 1] * h) * (1 - g) + (q[a + 1, b + 1, c] * (1 - h) + q[a + 1, b + 1, c + 1] * h) * g) * f

@njit(parallel=True, fastmath=True)
def correct(q, q1, q2, u, v, w, dt, out):
    """MacCormack, kept between the values it came from"""
    nx, ny, nz = q.shape
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                x = min(max(i - dt * u[i, j, k], 0.), nx - 1.001); y = min(max(j - dt * v[i, j, k], 0.), ny - 1.001); z = min(max(k - dt * w[i, j, k], 0.), nz - 1.001)
                a = int(x); b = int(y); c = int(z); lo = 1e9; hi = -1e9
                for d in range(2):
                    for e in range(2):
                        for f in range(2):
                            s = q[a + d, b + e, c + f]; lo = min(lo, s); hi = max(hi, s)
                out[i, j, k] = min(max(q1[i, j, k] + .5 * (q[i, j, k] - q2[i, j, k]), lo), hi)

t1 = np.zeros((NX, NY, NZ), np.float32); t2 = t1.copy()
def move(q, u, v, w, dt):
    o = np.empty_like(q); advect(q, u, v, w, dt, t1); advect(t1, u, v, w, -dt, t2); correct(q, t1, t2, u, v, w, dt, o); return o

kx = 2 * np.cos(np.pi * np.arange(NX) / NX) - 2; ky = 2 * np.cos(np.pi * np.arange(NY) / NY) - 2; kz = 2 * np.cos(np.pi * np.arange(NZ) / NZ) - 2
LAP = (kx[:, None, None] + ky[None, :, None] + kz[None, None, :]).astype(np.float32); LAP[0, 0, 0] = 1
def project(u, v, w, push):
    d = np.zeros_like(u); d[1:] += .5 * (u[1:] + u[:-1]); d[:-1] -= .5 * (u[1:] + u[:-1]); d[:, 1:] += .5 * (v[:, 1:] + v[:, :-1]); d[:, :-1] -= .5 * (v[:, 1:] + v[:, :-1]); d[:, :, 1:] += .5 * (w[:, :, 1:] + w[:, :, :-1]); d[:, :, :-1] -= .5 * (w[:, :, 1:] + w[:, :, :-1]); d = -d - push
    h = sf.dctn(d, type=2, workers=4) / LAP; h[0, 0, 0] = 0; p = sf.idctn(h, type=2, workers=4)
    u[1:-1] -= .5 * (p[2:] - p[:-2]); v[:, 1:-1] -= .5 * (p[:, 2:] - p[:, :-2]); w[:, :, 1:-1] -= .5 * (p[:, :, 2:] - p[:, :, :-2]); w[:, :, 0] = 0

@njit(parallel=True, fastmath=True)
def swirl(u, v, w, eps, dt):
    """the small eddies the grid loses are given back"""
    nx, ny, nz = u.shape; ax = np.zeros_like(u); ay = np.zeros_like(u); az = np.zeros_like(u); m = np.zeros_like(u)
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = .5 * ((w[i, j + 1, k] - w[i, j - 1, k]) - (v[i, j, k + 1] - v[i, j, k - 1])); b = .5 * ((u[i, j, k + 1] - u[i, j, k - 1]) - (w[i + 1, j, k] - w[i - 1, j, k])); c = .5 * ((v[i + 1, j, k] - v[i - 1, j, k]) - (u[i, j + 1, k] - u[i, j - 1, k]))
                ax[i, j, k] = a; ay[i, j, k] = b; az[i, j, k] = c; m[i, j, k] = np.sqrt(a * a + b * b + c * c)
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = m[i + 1, j, k] - m[i - 1, j, k]; b = m[i, j + 1, k] - m[i, j - 1, k]; c = m[i, j, k + 1] - m[i, j, k - 1]; n = np.sqrt(a * a + b * b + c * c) + 1e-5; a /= n; b /= n; c /= n
                u[i, j, k] += dt * eps * (b * az[i, j, k] - c * ay[i, j, k]); v[i, j, k] += dt * eps * (c * ax[i, j, k] - a * az[i, j, k]); w[i, j, k] += dt * eps * (a * ay[i, j, k] - b * ax[i, j, k])

@njit(fastmath=True)
def stamp(P, V, R, S, E, H, hot, u, v, w, soot, earth, heat, drag):
    """every clod leaves dust, heat and wind along the way it flew"""
    nx, ny, nz = u.shape
    for n in range(len(P)):
        r = R[n]; b = int(np.ceil(r * 2)); i0 = int(P[n, 0]); j0 = int(P[n, 1]); k0 = int(P[n, 2])
        for i in range(max(0, i0 - b), min(nx, i0 + b + 1)):
            for j in range(max(0, j0 - b), min(ny, j0 + b + 1)):
                for k in range(max(0, k0 - b), min(nz, k0 + b + 1)):
                    d = ((i - P[n, 0]) ** 2 + (j - P[n, 1]) ** 2 + (k - P[n, 2]) ** 2) / (r * r)
                    if d > 4: continue
                    g = np.exp(-d * 1.6); soot[i, j, k] += S[n] * g; earth[i, j, k] += E[n] * g; heat[i, j, k] = max(heat[i, j, k], H[n] * g); q = drag * g
                    u[i, j, k] += (V[n, 0] - u[i, j, k]) * q; v[i, j, k] += (V[n, 1] - v[i, j, k]) * q; w[i, j, k] += (V[n, 2] - w[i, j, k]) * q

def noise(shape, cell, seed):
    from scipy.ndimage import zoom
    r = np.random.default_rng(seed); c = [int(np.ceil(s / cell)) + 3 for s in shape]; a = zoom(r.standard_normal(c).astype(np.float32), cell, order=3)[:shape[0], :shape[1], :shape[2]]; return a / a.std()

def main():
    u, v, w, soot, earth, heat = [np.zeros((NX, NY, NZ), np.float32) for _ in range(6)]
    X, Y, Z = np.meshgrid(np.arange(NX) - NX / 2, np.arange(NY) - NY / 2, np.arange(NZ), indexing='ij'); U = N / 2.                     # cells to one unit
    rr = np.sqrt(X ** 2 + Y ** 2 + (Z - .03 * U) ** 2) / U; lump = noise((NX, NY, NZ), 9 * N / 144, 1) * .5 + noise((NX, NY, NZ), 4 * N / 144, 2) * .3
    # clods: thrown up in a crown, most of them steep, some flat; each jet is a bundle, so the crown has spikes
    J = 64; K = 44; th = rng.uniform(0, 2 * np.pi, J); el = np.clip(rng.normal(1.13, .25, J), .35, 1.52); sp = rng.uniform(1.75, 4.5, J) * (.62 + .45 * np.sin(el)); pw = rng.uniform(.5, 1.3, J)
    P = []; V = []; R = []; ST = []
    for j in range(J):
        for k in range(K):
            f = .25 + .75 * (k + rng.random()) / K; a = th[j] + rng.normal(0, .045); e = el[j] + rng.normal(0, .04); s = sp[j] * f; P.append([0, 0, .02]); V.append([np.cos(a) * np.cos(e) * s, np.sin(a) * np.cos(e) * s, np.sin(e) * s]); R.append(rng.uniform(.9, 1.9) * (2.3 - 1.35 * f)); ST.append(pw[j] * (1.35 - f))
    P = np.array(P) * U + [NX / 2, NY / 2, 0]; P[:, :2] += rng.normal(0, .03 * U, (len(P), 2)); V = np.array(V) * U; R = np.array(R) * N / 144; ST = np.array(ST); G = 3.1 * U; F = []; t = 0; n = 0; f = 0; T0 = time.time()
    while f < FR:
        vm = max(np.abs(u).max(), np.abs(v).max(), np.abs(w).max(), 1e-3); dt = min(2.6 / vm, .03, TF[f] - t + 1e-6); dt = max(dt, 1e-4)
        if t < .16:                                                                          # the bang itself: hot gas that swells for a moment
            k = np.exp(-t / .05); ball = np.clip(1.25 - rr / (.13 + .30 * (1 - np.exp(-t / .05))) + lump * .35, 0, 1); push = ball * 60 * k; soot += ball * k * dt * 60; heat = np.maximum(heat, np.clip(ball * 1.5, 0, 1) * np.clip(.72 + .30 * lump, .15, 1) * np.exp(-t / .09)); earth += np.clip(1 - rr / .36 + lump * .45, 0, 1) * dt * 60 * k
        else: push = np.zeros_like(u) if n == 0 or t < .3 else push * 0
        alive = (P[:, 2] >= 0); dd = np.exp(-dt * .55); sub = max(1, int(np.ceil(np.abs(V).max() * dt / 1.2)))
        for _ in range(sub):
            h = dt / sub; P += V * h; V[:, 2] -= G * h; V *= np.exp(-h * .55); m = (P[:, 2] > 0) & (P[:, 2] < NZ - 2) & (P[:, 0] > 2) & (P[:, 0] < NX - 3) & (P[:, 1] > 2) & (P[:, 1] < NY - 3)
            if m.any() and t < 1.6: q = ST[m] * h * 46 * np.exp(-t / .5); stamp(P[m], V[m], R[m], q * .35, q, np.zeros(m.sum()), 0., u, v, w, soot, earth, heat, min(.5, h * 26 * np.exp(-t / .35)))
        # what falls back spreads along the ground
        w += dt * (2.6 * U * heat + .40 * U * np.minimum(soot, 1.2) * np.exp(-t / 4) - .30 * U * np.minimum(earth, 2) * np.exp(-t / 1.2)); u += dt * .055 * U * np.minimum(Z / U, 1) * np.exp(-t / 9) * (soot + earth > .01)
        swirl(u, v, w, .34, dt * 60 / 10); project(u, v, w, push)
        uu = move(u, u, v, w, dt); vv = move(v, u, v, w, dt); ww = move(w, u, v, w, dt); soot = np.maximum(move(soot, u, v, w, dt), 0); earth = np.maximum(move(earth, u, v, w, dt), 0); heat = np.maximum(move(heat, u, v, w, dt), 0); u, v, w = uu, vv, ww
        for q in (u, v, w): q[1:-1, 1:-1, 1:-1] += .035 * (q[2:, 1:-1, 1:-1] + q[:-2, 1:-1, 1:-1] + q[1:-1, 2:, 1:-1] + q[1:-1, :-2, 1:-1] + q[1:-1, 1:-1, 2:] + q[1:-1, 1:-1, :-2] - 6 * q[1:-1, 1:-1, 1:-1])
        k = np.exp(-dt * .18); u *= k; v *= k; w *= k; heat *= np.exp(-dt * (3.0 + 5 * (1 - heat))); earth *= np.exp(-dt * (.55 + .5 / (1 + .2 * earth))); soot *= np.exp(-dt * (.32 + .4 / (1 + .2 * soot)))
        edge = np.minimum(np.minimum(X + NX / 2, NX / 2 - X), np.minimum(np.minimum(Y + NY / 2, NY / 2 - Y), NZ - Z)); s = np.clip(edge / (.12 * N), 0, 1); fade = 1 - (1 - s) * min(1, dt * 7); soot *= fade; earth *= fade
        t += dt; n += 1
        if t >= TF[f] - 1e-5: F.append(np.stack([soot, earth, heat]).astype(np.float16)); f += 1; print(f, n, round(t, 3), 'fastest', round(float(vm / U), 1), 'soot', round(float(soot.max()), 2), 'earth', round(float(earth.max()), 2), 'heat', round(float(heat.max()), 2), round(time.time() - T0), 's', flush=True)
    np.save(OUT, np.stack(F))
main()
