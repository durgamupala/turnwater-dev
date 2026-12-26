"""The blast as pictures: how much light gets in from each side, how solid, how hot, how much of it is earth.
shot.py in.npy out_folder size [sheet]. Table 1: from the right, left, above; solid. Table 2: from behind, from the viewer's side; heat; earth."""
import sys, numpy as np
from numba import njit, prange
from PIL import Image
D = np.load(sys.argv[1], mmap_mode='r'); OUT = sys.argv[2]; S = int(sys.argv[3]); FR = len(D); NX, NY, NZ = D.shape[2:]; U = NX / 2.
KE = 1.5 * 72 / U * (U / 72) / 1.0                                # how solid: per cell of a 144 box, scaled below
@njit(parallel=True, fastmath=True)
def shade(sig, heat, earth, S, out1, out2):
    """from -y; the sun crosses the cloud before it reaches a point, and each bounce lets a little more through"""
    nx, ny, nz = sig.shape
    R = np.zeros_like(sig); Lf = np.zeros_like(sig); T = np.zeros_like(sig); B = np.zeros_like(sig); Fv = np.zeros_like(sig)
    for j in prange(ny):
        for k in range(nz):
            s = 0.
            for i in range(nx): Lf[i, j, k] = s + .5 * sig[i, j, k]; s += sig[i, j, k]
            s = 0.
            for i in range(nx - 1, -1, -1): R[i, j, k] = s + .5 * sig[i, j, k]; s += sig[i, j, k]
    for i in prange(nx):
        for k in range(nz):
            s = 0.
            for j in range(ny): Fv[i, j, k] = s + .5 * sig[i, j, k]; s += sig[i, j, k]
            s = 0.
            for j in range(ny - 1, -1, -1): B[i, j, k] = s + .5 * sig[i, j, k]; s += sig[i, j, k]
        for j in range(ny):
            s = 0.
            for k in range(nz - 1, -1, -1): T[i, j, k] = s + .5 * sig[i, j, k]; s += sig[i, j, k]
    for a in prange(S):
        for b in range(S):
            x = (a + .5) / S * nx - .5; z = (1 - (b + .5) / S) * nz - .5; x = min(max(x, 0.), nx - 1.001); z = min(max(z, 0.), nz - 1.001); i = int(x); k = int(z); f = x - i; g = z - k
            tr = 1.; c = np.zeros(7)
            for j in range(ny):
                w = ((1 - f) * (1 - g), f * (1 - g), (1 - f) * g, f * g); q = ((i, k), (i + 1, k), (i, k + 1), (i + 1, k + 1)); s = 0.; l = np.zeros(5); h = 0.; e = 0.
                for n in range(4):
                    ii, kk = q[n]; ww = w[n]; d = sig[ii, j, kk]; s += ww * d; h += ww * heat[ii, j, kk]; e += ww * earth[ii, j, kk]
                    for m in range(5):
                        o = (R, Lf, T, B, Fv)[m][ii, j, kk]; l[m] += ww * (.62 * np.exp(-o) + .27 * np.exp(-.4 * o) + .11 * np.exp(-.12 * o))
                if s < 1e-4: continue
                al = 1 - np.exp(-s); y = tr * al
                for m in range(5): c[m] += y * l[m]
                c[5] += y * h; c[6] += y * e; tr *= 1 - al
                if tr < .004: break
            A = 1 - tr; v = 1 / max(A, 1e-4); out1[b, a, 0] = c[0] * v; out1[b, a, 1] = c[1] * v; out1[b, a, 2] = c[2] * v; out1[b, a, 3] = A; out2[b, a, 0] = c[3] * v; out2[b, a, 1] = c[4] * v; out2[b, a, 2] = c[5] * v; out2[b, a, 3] = c[6] * v
def frame(n, k=float(sys.argv[5]) if len(sys.argv) > 5 else .055):
    so, ea, he = [np.asarray(D[n][m], np.float32) for m in range(3)]; tot = so + ea; sig = tot * k * 72 / U; a, b = np.zeros((S, S, 4)), np.zeros((S, S, 4)); shade(sig, he, ea / (tot + 1e-4), S, a, b); return a, b
def look(a, b, bg=(.33, .37, .42), sun=(.7, 0, .5, .2, .1), warm=(1.75, 1.35, .95), sky=(.30, .36, .44)):
    """a quick eye check: the shader in the game does the same sum"""
    al = b[..., 3:] * np.array([.12, .09, .062]) + (1 - b[..., 3:]) * np.array([.045, .042, .041]); l = (a[..., :3] * sun[:3]).sum(-1) + (b[..., :2] * sun[3:]).sum(-1); c = al * (l[..., None] * np.array(warm) * 1.5 + np.array(sky) * (.25 + .75 * a[..., 2:3])); h = b[..., 2:3]; c = c + np.array([1., .36, .085]) * 26 * np.clip(h, 0, 1) ** 2.6 + np.array([1, .8, .5]) * 30 * np.clip(h - .55, 0, 1) ** 2
    c = c * a[..., 3:] + np.array(bg) * (1 - a[..., 3:]); c = 1 - np.exp(-c * 1.35); return np.clip(c, 0, 1) ** (1 / 2.2)
if __name__ == '__main__':
    import os; os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 4 and sys.argv[4] == 'sheet':
        pick = [0, 3, 6, 9, 12, 16, 20, 25, 30, 36, 44, 56]; W = np.zeros((3 * S, 4 * S, 3))
        for m, n in enumerate(pick): W[m // 4 * S:(m // 4 + 1) * S, m % 4 * S:(m % 4 + 1) * S] = look(*frame(n))
        Image.fromarray((W * 255).astype(np.uint8)).save(OUT + '/sheet.jpg', quality=92)
    else:
        G = int(FR ** .5); one = np.zeros((G * S, G * S, 4), np.uint8); two = one.copy()
        for n in range(FR):
            a, b = frame(n); a[..., :3] = np.sqrt(a[..., :3]); b[..., :2] = np.sqrt(b[..., :2]); b[..., 2] = np.sqrt(np.clip(b[..., 2], 0, 1)); m = np.minimum(1, 8 * np.minimum(np.minimum(np.arange(S), S - 1 - np.arange(S))[None, :], np.minimum(np.arange(S), S - 1)[:, None]) / S); a[..., 3] *= m
            s = np.s_[n // G * S:(n // G + 1) * S, n % G * S:(n % G + 1) * S]; one[s] = np.clip(a * 255 + .5, 0, 255); two[s] = np.clip(b * 255 + .5, 0, 255)
        np.save(OUT + '/one.npy', one); np.save(OUT + '/two.npy', two)
