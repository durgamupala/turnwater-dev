"""a drawn portrait's colours laid on his own head, and livelier eyes. Points are paired by hand: px of the front picture (640 px = 0.32 m, middle x 0, z 1.64) with px of the portrait (700 wide)"""
import numpy as np, os
from PIL import Image, ImageFilter
EYES = dict(a=(.30, .37, .42), b=(.36, .30, .16), c=(.26, .15, .075))
MARK = {}   # name: (picture, [(his x, his y, portrait x, portrait y)]), left half of the face as seen; the right half: portrait points of their own
MARK['a'] = ('older.png', [(237, 277, 245, 264), (283, 285, 309, 270), (259, 268, 276, 250), (259, 287, 276, 279), (297, 257, 319, 226), (211, 255, 220, 252), (250, 245, 266, 219), (283, 367, 305, 361), (270, 422, 286, 425), (183, 422, 225, 425), (175, 280, 206, 273)],
    [(403, 277, 452, 266), (357, 285, 387, 271), (381, 268, 419, 249), (381, 287, 419, 277), (343, 257, 371, 225), (429, 255, 476, 249), (390, 245, 427, 217), (357, 367, 394, 361), (370, 422, 412, 425), (457, 422, 485, 425), (465, 280, 496, 273)],
    [(320, 383, 348, 370), (320, 408, 348, 416), (320, 440, 348, 443), (320, 420, 348, 423), (320, 453, 348, 463), (320, 517, 348, 529), (320, 127, 348, 113)])
MARK['b'] = ('young.png', [(231, 367, 253, 268), (281, 377, 313, 273), (256, 361, 283, 253), (256, 381, 283, 279), (296, 352, 327, 240), (202, 356, 227, 243), (250, 346, 280, 225), (284, 458, 320, 355), (271, 517, 303, 421), (192, 517, 237, 440), (170, 371, 205, 268)],
    [(409, 367, 452, 268), (359, 377, 395, 273), (384, 361, 421, 253), (384, 381, 421, 279), (344, 352, 380, 240), (438, 356, 478, 243), (390, 346, 430, 224), (356, 458, 388, 355), (369, 517, 407, 421), (448, 517, 468, 440), (470, 371, 500, 268)],
    [(320, 455, 354, 345), (320, 472, 352, 372), (320, 515, 354, 421), (320, 500, 354, 407), (320, 537, 354, 440), (320, 617, 352, 517), (320, 215, 354, 140)])
MARK['c'] = ('round.png', [(227, 241, 245, 268), (279, 244, 303, 277), (253, 233, 277, 254), (253, 252, 277, 283), (298, 216, 317, 238), (194, 219, 217, 243), (251, 207, 262, 220), (282, 326, 305, 365), (266, 387, 288, 428), (167, 387, 205, 428), (156, 241, 203, 268)],
    [(413, 241, 455, 268), (361, 244, 398, 277), (387, 233, 423, 254), (387, 252, 423, 283), (342, 216, 376, 238), (446, 219, 480, 250), (389, 207, 435, 218), (358, 326, 392, 365), (374, 387, 412, 428), (473, 387, 492, 428), (484, 241, 500, 268)],
    [(320, 310, 348, 335), (320, 338, 348, 376), (320, 383, 348, 427), (320, 369, 348, 412), (320, 409, 348, 446), (320, 452, 350, 535), (320, 94, 350, 125)])
lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def spread(o, SZ):
    """where on him every spot of the picture lies, and which way it looks"""
    me = o.data; me.calc_loop_triangles(); U = me.uv_layers['B'].data; X = np.zeros((SZ, SZ, 3), 'f4'); N = np.zeros((SZ, SZ, 3), 'f4'); K = np.zeros((SZ, SZ), bool)
    for t in me.loop_triangles:
        u = np.array([U[i].uv[:] for i in t.loops]) * SZ - .5; p = np.array([me.vertices[i].co[:] for i in t.vertices]); n = np.array([me.vertices[i].normal[:] for i in t.vertices]); a, b = np.floor(u.min(0)).astype(int) - 2, np.ceil(u.max(0)).astype(int) + 3
        a = np.clip(a, 0, SZ); b = np.clip(b, 0, SZ); gx, gy = np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1])); M = np.array([u[1] - u[0], u[2] - u[0]]).T; d = np.linalg.det(M)
        if abs(d) < 1e-9: continue
        w = np.einsum('ij,jhw->ihw', np.linalg.inv(M), np.stack([gx - u[0, 0], gy - u[0, 1]])); w = np.stack([1 - w[0] - w[1], w[0], w[1]]); e = w.min(0); edge = 2.5 / max(1, abs(d) ** .5); ok = e > -edge; ok &= (e >= 0) | ~K[gy, gx]
        X[gy[ok], gx[ok]] = np.einsum('ihw,ij->hwj', w, p)[ok]; N[gy[ok], gx[ok]] = np.einsum('ihw,ij->hwj', w, n)[ok]; K[gy[ok], gx[ok]] = True
    return X, N, K
def rbf(a, b):
    f = lambda r: np.where(r > 0, r * r * np.log(np.maximum(r, 1e-9)), 0); n = len(a); A = np.zeros((n + 3, n + 3)); A[:n, :n] = f(np.linalg.norm(a[:, None] - a[None], axis=2)) + np.eye(n) * 2; A[:n, n] = 1; A[:n, n + 1:] = a; A[n, :n] = 1; A[n + 1:, :n] = a.T; W = np.linalg.solve(A, np.r_[b, np.zeros((3, 2))])
    def g(q):
        o = np.empty((len(q), 2))
        for i in range(0, len(q), 60000): s = q[i:i + 60000]; o[i:i + 60000] = f(np.linalg.norm(s[:, None] - a[None], axis=2)) @ W[:n] + W[n] + s @ W[n + 1:]
        return o
    return g
def take(I, p):
    h, w = I.shape[:2]; x = np.clip(p[:, 0], 0, w - 1.01); y = np.clip(p[:, 1], 0, h - 1.01); i, j = x.astype(int), y.astype(int); u, v = (x - i)[:, None], (y - j)[:, None]; return (I[j, i] * (1 - u) + I[j, i + 1] * u) * (1 - v) + (I[j + 1, i] * (1 - u) + I[j + 1, i + 1] * u) * v
def blur(I, r):
    """three plain averages one after another: as good as a soft lens"""
    n = int(r) | 1; h = n // 2
    for _ in range(3):
        for ax in (0, 1): c = np.cumsum(np.pad(I, [(h + 1, h) if k == ax else (0, 0) for k in range(3)], 'edge'), axis=ax, dtype='f8'); I = (np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(c.shape[ax] - n), ax)) / n
    return I
def portrait(C, o, man, where):
    if man not in MARK or not os.path.exists(where + MARK[man][0]): print('no portrait for', man); return C
    SZ = C.shape[0]; nm, L, R, M = MARK[man]; S = 700; I = Image.open(where + nm).convert('RGB').resize((S, S), 3); I = lin(np.asarray(I).astype('f4') / 255); m = np.array(L + R + M, float)
    yy, xx = np.mgrid[0:S, 0:S]   # the eyes themselves are his own: skin where the picture shows them
    for q in (L, R):
        c = np.array(q[:4], float)[:, 2:]; cx, cy = c[:2].mean(0)[0], c[2:].mean(0)[1]; rx = abs(c[0, 0] - c[1, 0]) / 2; ry = abs(c[2, 1] - c[3, 1]) / 2; d = np.hypot((xx - cx) / rx, (yy - cy) / ry); w = sm(1.05, .8, d)[..., None]; I = I * (1 - w) + np.array([.33, .19, .125]) * w
    low = blur(I, 38); l = low.mean(2, keepdims=True); face = ((xx - 352) / 130) ** 2 + ((yy - 340) / 180) ** 2 < 1; t = low[face].mean(0); I = I * np.minimum((t.mean() / l) ** .75, 1.2); ch = low / l; I *= ((t / t.mean()) / ch) ** .85   # its lamp taken out, half its blush too
    X, N, K = spread(o, SZ); k = K & (X[..., 2] > 1.4); p = np.c_[320 + X[k][:, 0] / .32 * 640, 320 - (X[k][:, 2] - 1.64) / .32 * 640]; n = N[k]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    g = rbf(m[:, :2], m[:, 2:]); q = p * [-1, 1] + [640, 0]; a, b = take(I, g(p)), take(I, g(q)); near = sm(320 - 26, 320 + 26, p[:, 0])[:, None]; P = .5 * a + .5 * b
    if man == 'a': l = P.mean(1, keepdims=True); f = (np.abs(p[:, 0] - 320) < 110) & (n[:, 1] < -.5); T = P[f].mean(0) / P[f].mean(); P = l * T * .45 + P * .55; q_ = np.median(l[f]); P *= ((l / q_) ** -.35)   # his picture is lit in strong orange and blue: half of it out, and softer
    top, chin = M[-1][1], M[-2][1]; jaw = abs(L[9][0] - 320); r = np.abs(p[:, 0] - 320) / jaw
    w = sm(.22, .55, -n[:, 1]) * sm(top - 25, top + 12, p[:, 1]) * sm(chin + 4, chin - 22, p[:, 1]) * sm(1.12, .9, r)
    l = P.mean(1, keepdims=True); q_ = np.median(l[w > .6]); P *= np.minimum(1, (l / q_) ** -.55) * np.where(l < q_, (l / q_) ** -.12, 1); red = np.clip(P[:, :1] / P.mean(1, keepdims=True) - 1.62, 0, 1); P[:, :1] *= 1 - red * .5   # painted shine and redness out: the street's own light does that
    c = C[k]; f = (w > .9) & (p[:, 1] < L[7][1]); gain = P[f].mean(0) / c[f].mean(0); P *= 1.06 / gain; gain = np.array([1.06]); print('portrait', man, 'gain', gain.round(2), 'spots', f.sum()); C = C.copy(); C[k] = c * gain * (1 - w[:, None]) + P * w[:, None]; return C
def eyes(C, o, man):
    """a lighter iris with a dark rim and a small light in it"""
    SZ = C.shape[0]; X, N, K = spread(o, SZ); C = C.copy(); q = C[K]; x = X[K]; dark = (q.mean(1) < .22); out = q.copy()
    for s in (1, -1):
        h = x[:, 0] * s > 0; e = h & dark & (np.abs(x[:, 1] - x[h, 1].min()) < .006)
        if not e.any(): continue
        cx, cz = np.median(x[e, 0]), np.median(x[e, 2]); r = np.hypot(x[:, 0] - cx, x[:, 2] - cz); R = np.percentile(r[e], 92); front = h & (x[:, 1] < x[h, 1].min() + .012); t = r / R; col = np.array(EYES[man]) * (.45 + .75 * sm(.35, .8, t))[:, None] * (1 - .75 * sm(.8, 1.02, t))[:, None]; col[t < .4] = .006
        d = np.hypot(x[:, 0] - cx + .33 * R, x[:, 2] - cz - .38 * R); col = np.where((d < .2 * R)[:, None], .9, col); w = (front * sm(1.08, .96, t))[:, None]; white = front & (t > 1.05); out[white] = out[white] * .5 + np.array([.52, .47, .42]) * .5; out = out * (1 - w) + col * w; print('eye', man, s, round(float(R), 4), int(e.sum()))
    C[K] = out; return C
