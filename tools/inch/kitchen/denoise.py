"""Take the grain out of baked light with Open Image Denoise's own lightmap filter (pip: pyoidn; Blender's own copy
of the library comes without that filter). OIDN names the library file if it is not on the path.
    from denoise import clean;  light = clean(light)          # float array, height x width x 3
The picture denoiser behind Blender's compositor node keeps the grain of dark walls: it takes it for a pattern."""
import ctypes as C, glob, os, sys
import numpy as np


def clean(a, threads=0):
    lib = C.CDLL(os.environ.get('OIDN') or next(p for d in ('/tmp/w5/oi/x', *sys.path) for p in glob.glob(d + '/**/libOpenImageDenoise.so*', recursive=True) if '/bpy/' not in p)); P = C.c_void_p; Z = C.c_size_t
    def f(name, res, *args): q = getattr(lib, name); q.restype = res; q.argtypes = args; return q
    dev = f('oidnNewDevice', P, C.c_int)(0)
    if threads: f('oidnSetDeviceInt', None, P, C.c_char_p, C.c_int)(dev, b'numThreads', threads)
    f('oidnCommitDevice', None, P)(dev); fl = f('oidnNewFilter', P, P, C.c_char_p)(dev, b'RTLightmap')
    src = np.ascontiguousarray(a, 'f4'); dst = np.zeros_like(src); h, w = src.shape[:2]; img = f('oidnSetSharedFilterImage', None, P, C.c_char_p, P, C.c_int, Z, Z, Z, Z, Z)
    for n, b in ((b'color', src), (b'output', dst)): img(fl, n, b.ctypes.data, 3, w, h, 0, 0, 0)
    f('oidnCommitFilter', None, P)(fl); f('oidnExecuteFilter', None, P)(fl); m = C.c_char_p(); e = f('oidnGetDeviceError', C.c_int, P, C.POINTER(C.c_char_p))(dev, C.byref(m))
    if e: raise RuntimeError(f'denoise: {e} {m.value}')
    f('oidnReleaseFilter', None, P)(fl); f('oidnReleaseDevice', None, P)(dev); return dst


def cover(uv, px):
    """which pixel centres lie inside a triangle of the light picture; uv = triangles x 3 x 2 in 0..1"""
    m = np.zeros((px, px), bool); T = uv * px - .5; lo = np.maximum(0, np.ceil(T.min(1) - 1e-3)).astype(int); hi = np.minimum(px - 1, np.floor(T.max(1) + 1e-3)).astype(int)
    for t, (x0, y0), (x1, y1) in zip(T, lo, hi):
        if x1 < x0 or y1 < y0: continue
        X, Y = np.arange(x0, x1 + 1)[None], np.arange(y0, y1 + 1)[:, None]; e = [(t[(i + 1) % 3, 0] - t[i, 0]) * (Y - t[i, 1]) - (t[(i + 1) % 3, 1] - t[i, 1]) * (X - t[i, 0]) for i in range(3)]
        m[y0:y1 + 1, x0:x1 + 1] |= (np.minimum(np.minimum(*e[:2]), e[2]) >= -1e-4) | (np.maximum(np.maximum(*e[:2]), e[2]) <= 1e-4)
    return m


def fill(a, k):
    """pixels where k is false take the light of their neighbours; a dark pixel inside a piece stays dark"""
    k = k.astype('f4'); lv = [(a * k[..., None], k)]
    while lv[-1][1].shape[0] > 8:
        c, w = lv[-1]; n = c.shape[0] // 2; w2 = w.reshape(n, 2, n, 2).sum((1, 3)); c2 = c.reshape(n, 2, n, 2, 3).sum((1, 3)); q = np.minimum(1, 1 / np.maximum(w2, 1e-6)); lv.append((c2 * q[..., None], np.minimum(w2, 1)))
    up = lv[-1][0] / np.maximum(lv[-1][1], 1e-6)[..., None]
    for c, w in lv[-2::-1]: up = np.repeat(np.repeat(up, 2, 0), 2, 1); up = np.where(w[..., None] > 0, c / np.maximum(w, 1e-6)[..., None], up)
    return up


def _box(x, r):
    p = np.pad(x, [(r + 1, r)] * 2 + [(0, 0)] * (x.ndim - 2)).cumsum(0).cumsum(1); d = 2 * r + 1; return p[d:, d:] - p[:-d, d:] - p[d:, :-d] + p[:-d, :-d]


def lend(a, uv, tri, black):
    """narrow faces that came out black lie half inside another thing or were too thin for the bake: each takes the light of the
    nearest good faces that look the same way. uv and tri: triangles x 3 x 2 and x 3 x 3. Changes a."""
    from mathutils.kdtree import KDTree
    n = a.shape[0]; no = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); A2 = np.linalg.norm(no, axis=1); no = no / np.maximum(A2, 1e-12)[:, None]; small = A2 / np.maximum(np.linalg.norm(tri - np.roll(tri, 1, 1), axis=2).max(1), 1e-9) < .4
    c = tri.mean(1); at = np.clip((uv.mean(1) * n).astype(int), 0, n - 1); v = a[at[:, 1], at[:, 0]].astype('f8'); good = v.max(1) >= black; g = np.flatnonzero(good); t = KDTree(len(g))
    for i in g: t.insert(c[i], int(i))
    t.balance(); done = 0
    for i in np.flatnonzero(small & ~good):
        q = t.find_n(c[i], 40); j = np.array([p[1] for p in q]); d = np.array([p[2] for p in q]); w = np.maximum(0, no[j] @ no[i]) ** 2 / (d + .03) ** 2
        if w.sum() < 1e-6: continue
        col = (v[j] * w[:, None]).sum(0) / w.sum(); T = uv[i] * n; x0, y0 = np.maximum(0, np.floor(T.min(0))).astype(int); x1, y1 = np.minimum(n, np.ceil(T.max(0)) + 1).astype(int); X, Y = np.arange(x0, x1)[None] + .5, np.arange(y0, y1)[:, None] + .5
        e = [((T[(k + 1) % 3, 0] - T[k, 0]) * (Y - T[k, 1]) - (T[(k + 1) % 3, 1] - T[k, 1]) * (X - T[k, 0])) / max(1e-6, float(np.hypot(*(T[(k + 1) % 3] - T[k])))) for k in range(3)]          # distance to each side, in pixels
        if e[0].size: m = (np.minimum(np.minimum(*e[:2]), e[2]) > -.75) | (np.maximum(np.maximum(*e[:2]), e[2]) < .75); p = a[y0:y1, x0:x1]; p[m & (p.max(2) < black)] = col; done += 1
    print('LIGHT dark narrow faces mended', done)


def finish(a, uv, black=0, tri=None):
    """raw light -> clean light (black: see lend): single bright grains out, gaps filled, grain smoothed"""
    if black and tri is not None: a = a.copy(); lend(a, uv, tri, black)
    T = uv * a.shape[0]; e = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1); thin = np.abs(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])) < 1.5 * e; uv = uv[~thin]          # strips narrower than a pixel and a half are missed by the bake, not dark
    l = a.max(2) > 0; k = l | (cover(uv, a.shape[0]) & (_box(l.astype('f8'), 1) > .5)); a = a.astype('f8')        # wholly black patches lie under other things: they take their edge's light, so nothing black shows at a seam
    w = k.astype('f8')
    for _ in range(2): m = (_box(a * w[..., None], 2) - a * w[..., None]) / np.maximum(_box(w, 2) - w, 1)[..., None]; l, lm = a.max(2), m.max(2); a = np.where((l > 3 * lm + .004)[..., None], m, a)
    a = np.maximum(clean(fill(a.astype('f4'), k)), 0).astype('f8'); l = a.mean(2, keepdims=True) + 1e-5
    c = a / l
    for _ in range(2): b = l * c; c = np.clip(_box(b * w[..., None], 9) / np.maximum(_box(l * w[..., None], 9), 1e-9), .94 * a / l, 1.06 * a / l)      # colour changes slower than brightness: no pink and green stains on dim walls
    a = l * c
    return a.astype('f4')
