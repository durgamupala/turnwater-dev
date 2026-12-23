# era2_cart with real geometry: every timber is its own hewn, cracked, worn piece (scanned weathered oak on it, grain along the
# timber, end grain on the ends), plank wheels cut from three boards with let-in battens and pegs, wound rope lashings that lie
# on the wood, caked mud with thickness, straw left in the bed. Wood, bast rope and rawhide only.
#   python cart_real.py -- OUT.glb TEXDIR [SEED]     (bpy module; LOD0 + _LOD1/_LOD2 nodes, wheels as own movers)
# Built level (hitched), x forward from the tail, y across centred, z up; the root then tips the cart about the axle until the
# two prop legs under the poles stand on the ground (that is the exported rest pose; tw.use_pose lifts it back to the oxen).
# Round 4: yoke on top of the poles with two hanging bows, prop legs, corner posts the boards are pegged to, a longer axle end
# with a pale linchpin, thicker wheels, timbers of different kinds, calmer grain (LOD0 about 58,000 triangles, as before).
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
A = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX = A[:2]
SEED = int(A[2]) if len(A) > 2 else 4
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'factory', 'real'), os.path.join(HERE, '..', 'qa')]
import polyhaven as ph
R = np.random.default_rng(SEED)
os.makedirs(TEX, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
ID = 'era2_cart'

# ---------------------------------------------------------------- noise (value noise in 3D, about -1..1)
_perm = np.random.default_rng(77).random(4096) * 2 - 1


def vnoise(p, seed=0):
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263 + (i[..., 2] + dz) * 2147483647 + seed * 974711)
                h = (h ^ (h >> 13)) * 1274126177
                v = _perm[(h ^ (h >> 16)) & 4095]
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + v * w
    return out


def fbm(p, seed=0, o=3):
    p = np.asarray(p, float)
    return sum(vnoise(p * 2 ** k, seed + k) * .5 ** k for k in range(o)) / (2 - .5 ** (o - 1))


def n1(x, seed): return vnoise(np.stack([np.asarray(x, float), 0 * np.asarray(x, float) + .37, 0 * np.asarray(x, float) + .71], -1), int(seed) % 100000)
def sst(a, b, x): x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def sd(): return int(R.integers(1e5))


# ---------------------------------------------------------------- material maps
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, None) ** (1 / 2.4) - .055)


def scan(a, k, size=2048):
    im = Image.open(ph.texture(a, '2k')[k]).convert('RGB')
    x = np.asarray(im.resize((size, size), Image.LANCZOS) if im.size[0] != size else im, np.float32) / 255
    return lin(x) if k == 'diff' else x * 2 - 1 if k == 'nor' else x[..., 0]


def flat(d, s, amt):
    """Take out slow light/dark drift so nothing in the scan reads as a repeated blotch."""
    L = d.mean(2)
    b = gaussian_filter(L, s, mode='wrap')
    return d * ((L.mean() / b) ** amt)[..., None]


def nrm_from(h, k):
    gy, gx = np.gradient(h)
    n = np.stack([-gx * k, gy * k, np.ones_like(h)], 2)
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def add_n(a, b):
    n = np.stack([a[..., 0] + b[..., 0], a[..., 1] + b[..., 1], a[..., 2]], 2)
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def save(name, dif, nor, rou):
    out = {}
    orm = np.stack([np.ones_like(rou), rou, np.zeros_like(rou)], 2)
    for k, a, q in (('diff', srgb(np.clip(dif, 0, .9)), 90), ('nor', nor * .5 + .5, 93), ('orm', orm, 85)):
        out[k] = f'{TEX}/{name}_{k}.jpg'
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(out[k], quality=q, subsampling=0)
    return out


def checks(n, rng, size=2048):
    """Drying cracks along the grain: tapered, wandering, some in stepped runs. Returns depth 0..1 (tileable)."""
    D = np.zeros((size, size), np.float32)
    for _ in range(n):
        L = int(rng.uniform(120, 1000))
        w = rng.uniform(.6, 1.6) * (1 + (L > 500) * rng.uniform(.3, 1.4))
        x0, y0 = rng.integers(0, size, 2)
        t = np.arange(L)
        x = x0 + np.cumsum(gaussian_filter(rng.normal(0, 1, L), 18)) * .55 + t * rng.normal(0, .012)
        k = rng.integers(0, 3)
        for c in rng.integers(30, L - 30, k):
            x[c:] += rng.choice([-1, 1]) * rng.uniform(3, 7)      # the crack jumps to the next fibre
        ww = w * np.sin(np.pi * np.clip(t / L, 0, 1)) ** .6 * (1 + .35 * np.interp(t, np.arange(0, L + 40, 20), rng.normal(0, 1, len(np.arange(0, L + 40, 20)))))
        for o in range(-6, 7):
            xi = np.floor(x).astype(int) + o
            d = np.clip(1 - np.abs(xi - x) / np.maximum(ww, .3), 0, 1) * np.clip(ww / w, 0, 1)
            a, b = (y0 + t) % size, xi % size
            D[a, b] = np.maximum(D[a, b], d)
    return D


CALM = .36


def wood_map():
    """1 m x 1 m, grain up: half rough_wood (deeply weathered oak), a quarter the middles of two silvered beam_wall_01 logs,
    a quarter brown_planks_09 (boards replaced a few years ago: tan, stained, hardly cracked)."""
    rng = np.random.default_rng(11)
    S = 2048
    d, n, h, r = scan('rough_wood', 'diff'), scan('rough_wood', 'nor'), scan('rough_wood', 'disp'), scan('rough_wood', 'rough')
    for cy, cx in ((384, 536), (524, 656), (927, 946)):             # nail heads in the scan: paint wood from beside them
        cy, cx = cy, cx
        yy, xx = np.mgrid[cy - 34:cy + 34, cx - 34:cx + 34]
        m = np.clip(1.6 - np.hypot(yy - cy, xx - cx) / 17, 0, 1)
        for q in (d, n, h, r):
            mm = m[..., None] if q.ndim == 3 else m
            q[yy, xx] = q[yy, xx] * (1 - mm) + q[yy + 90, xx + 6] * mm
    # marks that catch the eye would repeat on every timber: lay plain wood from beside them over all but the knots' relief
    for cx, cy, rx, ry, dx, dy in ((145, 565, 125, 105, 480, 20), (760, 62, 105, 34, -20, 130), (388, 380, 70, 26, 0, -90), (478, 575, 62, 95, 150, 0), (445, 945, 85, 70, 190, 0), (860, 590, 150, 120, -230, 60)):
        cx, cy, rx, ry, dx, dy = (2 * k for k in (cx, cy, rx, ry, dx, dy))
        yy, xx = np.mgrid[cy - ry:cy + ry, cx - rx:cx + rx]
        edge = gaussian_filter(rng.normal(0, 1, (1, 2 * rx)), (0, 3)) * 1.1
        m = np.clip((1 - np.hypot((yy - cy) / ry, (xx - cx) / rx) + edge * .25) * 3.2, 0, 1)
        for q in (d, n, h, r):
            mm = m[..., None] if q.ndim == 3 else m
            q[yy % 2048, xx % 2048] = q[yy % 2048, xx % 2048] * (1 - mm) + q[(yy + dy) % 2048, (xx + dx) % 2048] * mm
    small = lambda q: q.reshape(1024, 2, 1024, 2, -1).mean((1, 3)).squeeze()
    d, n, h, r = (small(q) for q in (flat(d, 150, .55), n, h, r))
    # the second half metre along the grain is another part of the scan, joined along ragged fibres
    ramp = lambda q: np.concatenate([q, np.roll(q, 430, 1)], 0)
    jag = gaussian_filter(rng.normal(0, 1, 1024), 1.2, mode='wrap') * 60 + gaussian_filter(rng.normal(0, 1, 1024), 12, mode='wrap') * 260
    yy = np.arange(S)[:, None]
    m = np.clip(.5 + (np.minimum((yy - 1024 - jag) % S, S - (yy - 1024 - jag) % S)) / 60, 0, 1)   # near both joins use a third copy
    m2 = np.clip(.5 + (np.minimum((yy - jag) % S, S - (yy - jag) % S)) / 60, 0, 1)
    w = np.minimum(np.clip(np.abs(yy - 1024 - jag) / 70 - .5, 0, 1), np.clip(np.minimum((yy - jag) % S, (jag - yy) % S) / 70 - .5, 0, 1))

    def half(q):
        a, b = ramp(q), np.concatenate([np.roll(q, (512, 700), (0, 1))] * 2, 0)
        k = w[..., None] if q.ndim == 3 else w
        return a * k + b * (1 - k)
    d, n, h, r = (half(q) for q in (d, n, h, r))
    # logs, turned so the grain runs up
    bd, bn, bh, br = scan('beam_wall_01', 'diff'), scan('beam_wall_01', 'nor'), scan('beam_wall_01', 'disp'), scan('beam_wall_01', 'rough')
    L = bd.mean(2, keepdims=True)
    green = np.clip((bd[..., 1:2] - np.maximum(bd[..., 0:1], .001)) / L * 5 + .55, 0, 1)
    bd = (L * np.array([1.05, 1, .90])) * (1 - .15 * green)
    rot = lambda q: np.rot90(q)
    bd, bh, br, bn = rot(bd), rot(bh), rot(br), rot(bn)
    bn = np.stack([-bn[..., 1], bn[..., 0], bn[..., 2]], 2)
    prof = bd.mean((0, 2))
    lo = gaussian_filter(prof, 6)
    cuts = [i for i in range(20, S - 20) if lo[i] == lo[i - 20:i + 21].min() and lo[i] < .8 * np.median(lo)]
    keep = []
    for c in cuts:
        if not keep or c - keep[-1] > 120:
            keep.append(c)
    bands = sorted([(b - a, (a + b) // 2) for a, b in zip(keep[:-1], keep[1:])], reverse=True)[:4]
    W = 256
    ov = 40
    out = [np.zeros((S, 1024) + ((3,) if q.ndim == 3 else ()), np.float32) for q in (bd, bn, bh, br)]
    ws = np.zeros((S, 1024), np.float32)
    for i, (bw, c) in enumerate(bands):
        x = np.arange(-ov, W + ov)
        src = np.clip(c - W // 2 + x, 0, S - 1)
        dst = (i * W + x) % 1024
        k = np.clip(np.minimum(x + ov, W + ov - 1 - x) / (2 * ov), 0, 1)[None, :]
        roll = int(rng.integers(0, S))
        for o, q in zip(out, (bd, bn, bh, br)):
            t = np.roll(q, roll, 0)[:, src]
            if t.ndim == 2 and q is bd or q is bh:
                t = t - gaussian_filter(t, (60, 30))
            kk = k[..., None] if t.ndim == 3 else k
            if q is bd:
                t = t / np.maximum(gaussian_filter(t.mean(2), (200, 30))[..., None], .02) * .3
            o[:, dst] += t * kk
        ws[:, dst] += k
    out = [o / (ws[..., None] if o.ndim == 3 else ws) for o in out]
    out[1] = out[1] / np.linalg.norm(out[1], axis=2, keepdims=True)
    h = h - gaussian_filter(h, 40, mode='wrap')
    d = d * .3 / d.mean()
    out[0] = out[0] * .3 / out[0].mean()
    drift = gaussian_filter(rng.normal(0, 1, (S, 1024)), (150, 25), mode='wrap')
    drift = np.clip(drift / drift.std() * .5 + .5, 0, 1)[..., None]
    out[0] = out[0] / out[0].mean((0, 1)) * .3 * (np.array([1.06, 1., .90]) * (1 - drift) + np.array([1.10, 1., .86]) * drift)
    nd, nn_, nh, nr_ = (rot(scan('brown_planks_09', k)) for k in ('diff', 'nor', 'disp', 'rough'))
    nn_ = np.stack([-nn_[..., 1], nn_[..., 0], nn_[..., 2]], 2)
    y0 = S - int(.79 * S)                          # its row of nails: wood from further along the board laid over it
    ny = np.clip(1.6 - np.abs(np.arange(S) - y0) / 60, 0, 1)[:, None]
    for q in (nd, nn_, nh, nr_):
        kk = ny[..., None] if q.ndim == 3 else ny
        q[:] = q * (1 - kk) + np.roll(q, 260, 0) * kk
    x0_ = int(.315 * S)                            # two boards with hardly a joint between them
    nd = nd / np.maximum(gaussian_filter(nd.mean(2), (260, 60))[..., None], .02) * .5 + nd / nd.mean() * .5
    for o, q in zip(out, (nd, nn_, nh - gaussian_filter(nh, (60, 30)), nr_)):
        o[:, 512:] = q[:, x0_:x0_ + 512]
    fresh = out[0][:, 512:]
    fresh *= .3 / fresh.mean()
    fresh /= fresh.mean((0, 1)) / .3
    fresh *= np.array([1.10, 1., .84])
    dm = d.mean((0, 1))
    d = d / dm * .3 * np.array([1.07, 1., .90])
    # lay the two halves side by side with ragged fibre joins
    J = lambda a, b: np.concatenate([a, b], 1)
    D, N, H, Q = J(d, out[0]), J(n, out[1]), J(h, out[2]), J(r, out[3])
    for x0 in (0, 1024, 1536):
        ee = 14
        for M in (D, N, H, Q):
            a = np.roll(M, S // 2 - x0, 1)
            blend = np.linspace(0, 1, 2 * ee)
            l, rr = a[:, S // 2 - 3 * ee:S // 2 - ee].copy(), a[:, S // 2 + ee:S // 2 + 3 * ee].copy()
            b = blend[None, :, None] if a.ndim == 3 else blend[None]
            a[:, S // 2 - ee:S // 2 + ee] = l[:, ::-1] * (1 - b) + rr[:, ::-1] * b
            M[:] = np.roll(a, x0 - S // 2, 1)
    C = checks(120, rng)
    C[:, 1536:] *= checks(9, rng)[:, 1536:] > .02
    H = H * 1. - gaussian_filter(H, 12, mode='wrap')
    fur = np.clip(H / (H.std() * 2.5), -1, 1)
    L = D.mean(2, keepdims=True)
    D = L + (D - L) * .95
    for a, b, mean, k in ((0, 1024, .225, 1.25), (1024, 1536, .285, 1.12), (1536, 2048, .270, 1.05)):
        q = D[:, a:b]
        q = np.clip(q / q.mean(), 0, 3) ** k
        D[:, a:b] = q * mean / q.mean()
    D *= (1 + .38 * np.minimum(fur, .25))[..., None]
    D *= (1 - .80 * np.clip(C * 1.6, 0, 1) ** 1.3)[..., None]
    N[..., :2] *= 1.25
    N = add_n(N, nrm_from(gaussian_filter(-C, .7, mode='wrap'), 2.6))
    N = N / np.linalg.norm(N, axis=2, keepdims=True)
    # the scan's own crack-to-wood contrast is about twice that of ground photographed beside it: draw it in, keep the slow tones
    L = np.clip(D.mean(2), .004, None)
    D *= ((L / gaussian_filter(L, 45, mode='wrap')) ** -CALM)[..., None]
    N[..., :2] *= .72
    N = N / np.linalg.norm(N, axis=2, keepdims=True)
    return D, N, np.clip(Q * .5 + .5, .74, 1), H


EG = .42                         # metres across the end-grain square


def endgrain(D, H):
    """Rings: the long-grain scan bent round the pith, so each year's line is real wood; then rays, checks and saw/axe marks."""
    rng = np.random.default_rng(3)
    D, H = D[:, :1024], H[:, :1024]
    n = 1024
    yy, xx = (np.mgrid[0:n, 0:n] - n / 2) / n * EG
    wob = gaussian_filter(rng.normal(0, 1, (n, n)), 60) * 60 * .010
    r, a = np.hypot(xx * 1.08, yy) + wob, np.arctan2(yy, xx)
    r = np.abs(r) * (1 + .05 * np.sin(a * 2 + 1) + .03 * np.sin(a * 3))
    f = a / (2 * np.pi)
    out = []
    for M in (D.mean(2), H):
        out.append(map_coordinates(M, [(f * 1024) % 2048, (60 + r * 4300) % 1024], order=1, mode='wrap'))
    ring = out[0] / gaussian_filter(out[0], 25)
    hr = out[1] / H.std()
    rays = gaussian_filter(np.random.default_rng(5).normal(0, 1, (720, 64)), (1.2, 6), mode='wrap')
    rays = map_coordinates(rays / rays.std(), [(f % 1) * 720, np.clip(r / .3 * 64, 0, 63)], order=1, mode='wrap')
    pore = gaussian_filter(rng.normal(0, 1, (n, n)), 1.1)
    pore /= pore.std()
    C = np.zeros((n, n))
    for k in range(17):
        a0, r0, r1, w = rng.uniform(-np.pi, np.pi), rng.uniform(0, .05), rng.uniform(.05, .26), rng.uniform(.0006, .0021)
        da = (a - a0 - .10 * np.sin(r * 60 + k) * .5 + np.pi) % (2 * np.pi) - np.pi
        s = np.clip((r - r0) / (r1 - r0), 0, 1)
        ww = w * np.sin(np.pi * s ** .8) ** .7
        C = np.maximum(C, np.clip(1.3 - np.abs(da) * r / np.maximum(ww, 1e-5), 0, 1) * (s > 0) * (s < 1))
    d = .235 * ring ** 1.25 * (1 + .07 * rays - .06 * np.clip(pore, 0, 3)) * (1 + .3 * gaussian_filter(rng.normal(0, 1, (n, n)), 45) * 60)
    d = d * (1 - .85 * C)
    h = hr * .35 + .16 * rays - .22 * np.clip(pore, 0, 2) - 5 * C + gaussian_filter(rng.normal(0, 1, (n, n)), (2, 40)) * 6
    col = d[..., None] * np.array([1.12, 1., .82]) * (.205 / d.mean())
    return col, nrm_from(gaussian_filter(h, .6), .55), np.clip(.9 + .04 * rays, .8, 1)


STRIP = {'withy': (1024, 384, .19), 'ropeA': (1408, 128, 1), 'ropeB': (1536, 128, 1), 'hide': (1664, 192, .09), 'straw': (1856, 192, .09)}   # first row, rows, metres across


def misc_map(wd, wh):
    """Set B: end grain and dried mud squares, then strips that tile along u (1 m): bark, two ropes, rawhide, straw."""
    rng = np.random.default_rng(9)
    S = 2048
    D, N, Q = np.zeros((S, S, 3), np.float32), np.zeros((S, S, 3), np.float32), np.full((S, S), .9, np.float32)
    N[..., 2] = 1
    D[:1024, :1024], N[:1024, :1024], Q[:1024, :1024] = endgrain(wd, wh)
    m = flat(scan('brown_mud_dry', 'diff'), 120, .6)
    m = m / m.mean() * .235
    L = m.mean(2, keepdims=True)
    soft = gaussian_filter(L[..., 0], 5)[..., None]
    k = np.clip((soft + (L - soft) * .75) / .235, 0, None) ** .55       # crust, not gravel
    m = (.30 * k) * np.array([1.13, 1., .80])
    mn = scan('brown_mud_dry', 'nor')
    mn[..., :2] *= .55
    D[:1024, 1024:], N[:1024, 1024:] = m[300:1324, 300:1324], mn[300:1324, 300:1324]
    Q[:1024, 1024:] = .95

    def tile_u(a, o=160):
        w = np.linspace(0, 1, o)[None, :]
        w = w[..., None] if a.ndim == 3 else w
        b = a[:, :S].copy()
        b[:, S - o:] = a[:, S - o:S] * (1 - w) + a[:, -o:][:, :o] * 0 + b[:, :o][:, ::-1] * w
        return b

    def turned(name):
        d, nn = np.rot90(scan(name, 'diff')), np.rot90(scan(name, 'nor'))
        return d, np.stack([-nn[..., 1], nn[..., 0], nn[..., 2]], 2)
    # hazel rod: thin red-brown bark, pale lenticels across it, wrinkles along it, rubbed through to the wood in places
    y, k, _ = STRIP['withy']
    G_ = lambda sg: (lambda q: q / q.std())(gaussian_filter(rng.normal(0, 1, (k, S)), sg, mode='wrap'))
    wr, lo, gr, lent = G_((1.6, 38)), G_((40, 70)), G_((9, 26)), np.zeros((k, S), np.float32)
    for _ in range(620):
        a, b, l, t = rng.integers(0, k), rng.integers(0, S), rng.integers(5, 22), rng.integers(1, 4)
        lent[np.ix_((a + np.arange(l)) % k, (b + np.arange(t)) % S)] = 1
    lent = gaussian_filter(lent, .8, mode='wrap')
    bare = np.clip((lo + .5 * gr + .25 * wr - .75) * 2.2, 0, 1)[..., None]
    c = np.array([.172, .139, .104]) * (1 + .20 * wr + .16 * gr)[..., None] * (1 - .35 * np.clip(-lo, 0, 2) / 2)[..., None]
    c = c * (1 - .7 * lent[..., None]) + np.array([.30, .24, .17]) * .7 * lent[..., None]
    c = c * (1 - bare) + np.array([.32, .272, .205]) * (1 + .13 * wr)[..., None] * bare
    D[y:y + k] = np.clip(c, .015, .7)
    N[y:y + k] = nrm_from(gaussian_filter(wr * .8 + lent * 2.5 - bare[..., 0] * 2, .7, mode='wrap'), .45)
    Q[y:y + k] = .78
    for nm, lay, tone, plies in (('ropeA', 46, (1.12, 1., .78), 2), ('ropeB', 34, (1.08, 1., .84), 3)):
        y, k, _ = STRIP[nm]
        v, u = np.meshgrid((np.arange(k) + .5) / k, (np.arange(S) + .5) / S, indexing='ij')
        ph_ = plies * v + lay * u + .16 * np.sin(2 * np.pi * (3 * u)) + .10 * np.sin(2 * np.pi * (11 * u + v))
        s = ph_ % 1
        ply = np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1))
        # fibres run along the strands
        fn = gaussian_filter(rng.normal(0, 1, (512, 2048)), (.8, 14), mode='wrap')
        fi = map_coordinates(fn / fn.std(), [(s * 60 + np.floor(ph_) * 97) % 512, (u * 2048 * 1.0 + v * 40) % 2048], order=1, mode='wrap')
        lo = gaussian_filter(rng.normal(0, 1, (k, S)), (30, 40), mode='wrap')
        c = .27 * (.25 + .75 * ply ** 1.3) * (1 + .22 * fi) * (1 + .22 * lo / lo.std())
        D[y:y + k] = np.clip(c, .02, .8)[..., None] * np.array(tone)
        N[y:y + k] = nrm_from(gaussian_filter(ply * 6 + fi * .55, .5, mode='wrap'), .55)
        Q[y:y + k] = .95
    y, k, _ = STRIP['hide']
    d, nn = scan('brown_leather', 'diff'), scan('brown_leather', 'nor')
    L = d.mean(2)[700:700 + k]
    L = L / L.mean()
    lo = gaussian_filter(rng.normal(0, 1, (k, S)), (12, 90), mode='wrap')
    D[y:y + k] = np.clip(.25 * L ** 1.2 * (1 + .25 * lo / lo.std()), .04, .7)[..., None] * np.array([1.12, 1., .80])
    N[y:y + k], Q[y:y + k] = nn[700:700 + k], .72
    y, k, _ = STRIP['straw']
    d, nn = turned('thatch_roof_angled')
    d = flat(d, 60, .8)
    L = d.mean(2, keepdims=True)
    D[y:y + k] = np.clip(((L + (d - L) * .8) / d.mean())[800:800 + k] * .40, 0, .75) * np.array([1.04, 1, .80])
    N[y:y + k] = nn[800:800 + k]
    N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-6)
    return D, N, Q


# ---------------------------------------------------------------- mesh collector
class Geo:
    def __init__(s): s.v, s.f, s.uv, s.c, s.n = [], [], [], [], 0

    def add(s, v, faces, uvs, col):
        """faces: list of (k,3|4) index arrays; uvs: list of (k,3|4,2)."""
        v = np.asarray(v, float).reshape(-1, 3)
        s.v.append(v)
        s.c.append(np.array(np.broadcast_to(np.asarray(col, float), (len(v), 3))))
        for f, u in zip(faces, uvs):
            f = np.asarray(f)
            if len(f):
                s.f.append(f + s.n)
                s.uv.append(np.asarray(u, float))
        s.n += len(v)


TILT0 = math.radians(11.6)          # about how far the cart tips onto its prop legs
AX, RW, TRK = .80, .45, .655       # axle x, wheel radius, wheel middle from the centre line
BODY = 'era2_cart_LOD0'
YOKE = 'era2_cart_yoke_LOD0'
YX = 3.76
GEO = {}
def G(node, mat): return GEO.setdefault((node, mat), Geo())


# uv makers: metres -> atlas
COL = {'old': (0., .5), 'silver': (.5, .75), 'new': (.75, 1.)}


def w_uv(across, along, win, age='old', gs=1.):
    """Stays inside the age's own part of the scan, turning back at its edges."""
    a, b = COL[age]
    w = b - a - .012
    t = ((np.asarray(across) * gs + win[0]) / w) % 2
    return np.stack([a + .006 + w * np.where(t < 1, t, 2 - t), np.asarray(along) * gs + win[1]], -1)
def e_uv(a, b, ctr=(0, 0)): return np.stack([np.clip((np.asarray(a) + ctr[0]) / EG + .5, .004, .996) / 2, 1 - np.clip(.5 - (np.asarray(b) + ctr[1]) / EG, .004, .996) / 2], -1)
def m_uv(a, b): return np.stack([.5 + (np.abs((np.asarray(a) / .5) % 2 - 1) * .99 + .005) / 2, .5 + (np.abs((np.asarray(b) / .5) % 2 - 1) * .99 + .005) / 2], -1)
def s_uv(strip, along, v): y, k, _ = STRIP[strip]; return np.stack([np.asarray(along, float), 1 - (y + 3 + np.asarray(v) * (k - 6)) / 2048], -1)


GREY = np.array([.86, .845, .82])


def tone(v=1., warm=0.):
    """A timber's own colour: silver-grey oak, some browner where sheltered."""
    c = GREY * v * np.clip(R.lognormal(0, .17), .70, 1.22) * (1 + R.normal(0, .012, 3))
    return c * (1 + warm * np.array([.10, 0, -.16]))


class Tone:
    """A timber's colour with its age (which scan), grain scale and finish."""
    def __init__(s, col, age='old', gs=1., mat='wood', damp=1.): s.col, s.age, s.gs, s.mat, s.damp = np.asarray(col, float), age, gs, mat, damp


TINT = {'old': (.92, .84, .74), 'silver': (.98, .95, .885), 'new': (.90, .855, .80), 'dark': (.45, .375, .30), 'brown': (.70, .575, .455),
        'ash': (.98, .85, .67), 'honey': (1.0, .79, .55), 'red': (.74, .54, .36)}          # peeled ash, rubbed elm, heartwood


def aged(kind, v=1., mat=None, gs=None):
    c = np.array(TINT[kind]) * v * R.uniform(.92, 1.08) * (1 + R.normal(0, .015, 3))
    return Tone(c, {'dark': 'old', 'brown': 'new', 'ash': 'silver', 'honey': 'silver', 'red': 'old'}.get(kind, kind), gs or R.uniform(.78, 1.35), mat or ('fresh' if kind in ('new', 'brown') else 'wood'))


def rest_h(P):
    """Height above the ground when the cart stands tipped."""
    P = np.asarray(P)
    return (P[..., 2] - RW) * math.cos(TILT0) - (P[..., 0] - AX) * math.sin(TILT0) + RW


def loft(node, V, along, base, ends=(1, 1), cav=None, win=None, seed=0, capmat=None, spiral=0., dirt=0., mat='wood', strip=None, chop=.004, pith=None, wrap=True, tint=None, carved=False):
    """V (n stations, m ring points, 3), along (n) metres of grain. Long grain on the skin, end grain on the caps."""
    V = np.asarray(V, float)
    n, m = V.shape[:2]
    tn_ = base if isinstance(base, Tone) else Tone(base)
    base, age, gs = tn_.col, tn_.age, tn_.gs
    mat = tn_.mat if mat == 'wood' else mat
    win = R.random(2) if win is None else win
    seg = np.linalg.norm(np.roll(V, -1, 1) - V, axis=2).mean(0)
    c = np.concatenate([[0], np.cumsum(seg)])
    P = V.reshape(-1, 3)
    q_ = V - V.mean(1, keepdims=True)
    if os.environ.get('DEBUG'):
        o = ((np.cross(q_, np.roll(q_, -1, 1)).sum(1)) * np.gradient(V.mean(1), axis=0)).sum(1)
        if o.min() < 0:
            print('FLIPPED LOFT', node, n, m, V.mean((0, 1)).round(2), o.min(), o.max())
    along = np.asarray(along, float)
    al = np.repeat(along, m)
    q = np.stack([P[:, 0] * 3, P[:, 1] * 3, P[:, 2] * 3], 1)
    streak = vnoise(np.stack([np.tile(c[:-1], n) * 26 + seed, al * 2.2, 0 * al], 1), seed + 5)
    col = base * (1 + .16 * fbm(q + seed % 97, 3) + .10 * streak)[:, None]
    col = col * (1 - .22 * np.clip(fbm(q * 1.7 + 9, seed % 50) - .1, 0, 1))[:, None]
    if cav is not None:
        k = np.asarray(cav, float).reshape(-1, 1)
        col = col * np.clip(1 - k, .12, 1.25)
    if dirt:                                       # damp gets in at the ends and stains along the fibres
        run = .05 + .16 * np.clip(vnoise(np.stack([np.tile(c[:-1], n) * 38 + seed, 0 * al, 0 * al], 1), seed + 6) + .2, 0, 1)
        e = np.exp(-np.minimum(al - al.min(), al.max() - al) / run) * dirt
        spots = np.clip(vnoise(np.stack([np.tile(c[:-1], n) * 30 + seed, al * 3.1, 0 * al], 1), seed + 8) * 2.4 - .75, 0, 1) * .42
        k = np.clip(e * .5 + spots, 0, .6)[:, None]
        col = col * (1 - k * np.array([.92, 1., 1.10]))
    nz = np.zeros((n, m, 3))                       # undersides stay brown and dark, tops bleach
    nz = np.cross(np.gradient(V, axis=0), np.roll(V, -1, 1) - np.roll(V, 1, 1))
    nz = unit(nz)[..., 2].ravel()
    under = np.clip(nz * (-1 if (np.cross(V[1] - V[0], np.roll(V[0], -1, 0) - V[0]) * (V[0] - V[0].mean(0))).sum() < 0 else 1), -1, 1)
    col = col * (1 + .10 * np.clip(under, 0, 1) - .24 * np.clip(-under, 0, 1))[:, None] * (1 - np.clip(-under, 0, 1)[:, None] * np.array([0, .03, .10]))
    if dirt and 'wheel' not in node:               # near the ground the wood stays wet, dark and splashed with soil
        hh = rest_h(P if node != YOKE else P * [1, 1, 0] + [YX, 0, .80])
        w_ = np.clip(1.15 - hh / .30 + .55 * fbm(q * 2.2, seed + 70), 0, 1)[:, None] * tn_.damp
        col = col * (1 - w_ * np.array([.34, .38, .43]))
        sp_ = np.clip(1.1 - hh / .24 + .9 * fbm(q * 7, seed + 71) - .3 * under, 0, 1)[:, None] * .45
        col = col * (1 - sp_) + np.array([.62, .50, .36]) * .75 * sp_
    if tint is not None:
        col = col * np.asarray(tint(P), float)
    col = np.clip(col, .02, 1)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij')
    i, j = i.ravel(), j.ravel()
    jj = (j + 1) % m
    F = np.stack([i * m + j, i * m + jj, (i + 1) * m + jj, (i + 1) * m + j], 1)
    a0, a1, s0, s1 = c[j], c[j + 1], along[i], along[i + 1]
    if carved:                                     # cut out of a straight log: the shape crosses the grain instead of bending it
        o_, dn_ = P[:, 0], P[:, 2]
        side_ = np.abs(np.ptp(dn_[F], axis=1)) > np.abs(np.ptp(o_[F][:, :2], axis=1))
        A_ = np.where(side_[:, None], dn_[F] + .30, o_[F] + .12)
        S__ = np.stack([s0, s0, s1, s1], 1) + .02 * n1(A_ * 9, seed)
    if strip:
        per = c[-1]
        v0, v1 = a0 / per, a1 / per
        U = np.stack([s_uv(strip, s0 + win[1], v0), s_uv(strip, s0 + win[1], v1), s_uv(strip, s1 + win[1], v1), s_uv(strip, s1 + win[1], v0)], 1)
    else:
        U = w_uv(A_, S__, win, age, gs) if carved else np.stack([*(w_uv(a_ + spiral * s_, s_, win, age, gs) for a_, s_ in ((a0, s0), (a1, s0), (a1, s1), (a0, s1)))], 1)
    G(node, 'misc' if strip else mat).add(P, [F], [U], col)
    for e, on in zip((0, -1), ends):
        if not on:
            continue
        ring = V[e]
        ctr = ring.mean(0)
        t = unit(V[0].mean(0) - V[1].mean(0)) if e == 0 else unit(V[-1].mean(0) - V[-2].mean(0))
        ax = unit(ring[np.argmax(np.linalg.norm(ring - ctr, axis=1))] - ctr)
        ax = unit(ax - t * (ax @ t))
        ay = np.cross(t, ax)
        out = [ring]
        cc = [np.clip(col.reshape(n, m, 3)[e] * .74, .02, 1)]
        for s_ in (.52,):
            r2 = ctr + (ring - ctr) * s_
            r2 = r2 + t * (chop * vnoise(r2 * 60 + seed, 3) + chop * .6)[:, None]
            out.append(r2)
            cc.append(np.clip(np.broadcast_to(base * (.62 if s_ > .5 else .56), (m, 3)) * (1 + .15 * vnoise(r2 * 50, 8))[:, None], .02, 1))
        out.append((ctr + t * chop * .5)[None])
        cc.append((base * .50)[None])
        X = np.vstack(out)
        a = np.arange(m)
        b = (a + 1) % m
        f4 = np.concatenate([np.stack([a + k * m, a + (k + 1) * m, b + (k + 1) * m, b + k * m], 1) for k in (0,)])
        f3 = np.stack([a + m, np.full(m, 2 * m), b + m], 1)
        if e == 0:
            f4, f3 = f4[:, ::-1], f3[:, ::-1]
        f4, f3 = f4[:, ::-1], f3[:, ::-1]
        lim = max(0., EG / 2 - np.linalg.norm(ring - ctr, axis=1).max() - .01)
        off = pith if pith is not None else (R.uniform(-1, 1) * min(lim, .06), R.choice([-1, 1]) * min(lim, R.uniform(.03, .09)))
        uv = e_uv((X - ctr) @ ax, (X - ctr) @ ay, off)
        G(node, 'misc').add(X, [f4, f3], [uv[f4], uv[f3]], np.vstack(cc))


def frames(P, up):
    P = np.asarray(P, float)
    T = unit(np.gradient(P, axis=0))
    S_ = unit(np.cross(np.broadcast_to(np.asarray(up, float), T.shape), T))
    return T, S_, np.cross(T, S_)


def crack_list(k, L, sides, big=1.):
    out = []
    for _ in range(k):
        ln = R.uniform(.25, .7) * L
        s0 = R.choice([-.05 * L, R.uniform(0, L - ln * .7), L - ln * .95])       # most start from an end
        out.append(dict(side=R.choice(sides), c=R.uniform(-.65, .65), s0=s0, s1=s0 + ln, w=R.uniform(.0014, .0036) * big, d=R.uniform(.007, .016) * big, seed=sd()))
    return out


def crack_at(k, s):
    t = (s - k['s0']) / (k['s1'] - k['s0'])
    f = np.where((t > 0) & (t < 1), np.sin(np.pi * np.clip(t, 0, 1)) ** .55, 0)
    if k['s0'] < 0:
        f = np.where(t < .5, 1., f) * (t > -1) * (t < 1)
    if k['s1'] > s.max():
        f = np.where(t > .5, 1., f) * (t > 0)
    return f * (1 + .35 * n1(s * 22, k['seed'])), .006 * n1(s * 7, k['seed'] + 1) + .002 * n1(s * 30, k['seed'] + 2)


def board(node, P, up, w, h, base, cracks=(), rad=.007, nx=4, ny=1, nb=None, rough=1., facet=.0022, step=.045, ragged=.008, dirt=.6, taper=None, chips=3, win=None, notch=(), wear_top=0., rev=1, tint=None, broke=(), carved=False):
    """Hewn or split rectangular timber: w, h half sizes (scalar or per station function of 0..1), its corners worn and chipped,
    cracks as real grooves that run out through the ends."""
    P = np.asarray(P, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(3, int(round(L[-1] / step)) + 1)
    s = np.linspace(0, L[-1], n)
    s[1:-1] += R.uniform(-.25, .25, n - 2) * (s[1] - s[0])
    s = np.sort(np.concatenate([s, [L[-1] * 0 + min(.010, L[-1] * .05), L[-1] - min(.010, L[-1] * .05)]]))
    n = len(s)
    t = s / L[-1]
    P = np.stack([np.interp(s, L, P[:, k]) for k in range(3)], 1)
    seed = sd()
    P = P + np.stack([n1(s * 1.3, seed + k) for k in range(3)], 1) * .006 * rough
    T, X, Y = frames(P, up)
    W = np.broadcast_to(w(t) if callable(w) else w, (n,)).astype(float).copy()
    H = np.broadcast_to(h(t) if callable(h) else h, (n,)).astype(float).copy()
    W *= 1 + .05 * rough * n1(s * 2.5, seed + 11)
    H *= 1 + .06 * rough * n1(s * 3.1, seed + 12)
    # corners: radius per corner and station, knocked off here and there
    rr = np.stack([np.clip(rad * (1 + .55 * n1(s * 9, seed + 20 + k) + .4 * n1(s * 31, seed + 30 + k)), .0015, None) for k in range(4)], 1)
    for _ in range(chips):
        k, c, l, a = R.integers(4), R.choice([0, L[-1], R.uniform(0, L[-1]), R.uniform(0, L[-1])]), R.uniform(.010, .04), R.uniform(.4, 1.5)
        rr[:, k] += rad * a * np.exp(-((s - c) / l) ** 2)
    rr = np.minimum(rr, np.minimum(W, H)[:, None] * .7)
    endw = np.exp(-np.minimum(s, L[-1] - s) / .006)
    rr = rr + endw[:, None] * rad * .5
    rr = np.minimum(rr, np.minimum(W, H)[:, None] * .75)
    # ring template: sides 0 bottom, 1 right, 2 top, 3 left; each from its first corner to its second
    pts = []
    for side in range(4):
        cnt = (nb if nb and side == 0 else nx) if side % 2 == 0 else ny
        its = [(-1, None), (1, None)] + [(x, None) for x in np.linspace(-1, 1, cnt + 1)[1:-1]]
        for k in cracks:
            if k['side'] == side:
                hw = (W if side % 2 == 0 else H).mean()
                its = [i for i in its if abs(i[0]) == 1 or abs(i[0] - k['c']) * hw > 3.2 * k['w'] + .004]
                its += [(k['c'], (k, q)) for q in (-1, 0, 1)]
        its.sort(key=lambda i: i[0] + (i[1][1] * 1e-4 if i[1] else 0))
        pts += [(side, a, b) for a, b in its]
    m = len(pts)
    V, cav = np.empty((n, m, 3)), np.zeros((n, m))
    end = [min(s_, 1) for s_ in (1, 1)]
    for j, (side, a, ck) in enumerate(pts):
        half, dep = (W, H) if side % 2 == 0 else (H, W)
        r0, r1 = rr[:, side], rr[:, (side + 1) % 4]
        u = np.where(a < 0, a * (half - r0), a * (half - r1)) if ck is None else a * half
        out = dep.copy()
        if ck:
            k, q = ck
            f, wob = crack_at(k, s)
            u = u + wob + q * (k['w'] * np.maximum(f, 0) + .0008)
            if q == 0:
                out = out - np.minimum(k['d'] * np.maximum(f, 0), dep * .75)
                cav[:, j] = .66 * np.clip(f, 0, 1)
            else:
                cav[:, j] = .10 * np.clip(f, 0, 1)
        lim = half - .001
        u = np.clip(u, -lim, lim)
        # adze: shallow scallops across the grain, different in each hand's width of the face
        band = np.floor((u / np.maximum(half, 1e-4) + 1) * max(1, round(half.mean() / .045)))
        phs = s / (.085 + .02 * (side % 2)) + vnoise(np.stack([band * 3.1, 0 * s + side, s * 1.2], 1), seed + 7) * 1.3
        out = out + (np.abs((phs % 1) * 2 - 1) - .5) * facet * rough * 1.4
        q3 = np.stack([u * 22 + side * 9, s * 6, 0 * s], 1)
        out = out + .0016 * rough * fbm(q3, seed + 40)
        if wear_top and side == 2:
            out = out - wear_top * np.exp(-(u / (half * .6)) ** 2) * (1 + .5 * n1(s * 5, seed + 60))
        if abs(a) == 1 and ck is None:
            cav[:, j] -= .11
        x, y = [(u, -out), (out, u), (-u, out), (-out, -u)][side]
        V[:, j] = P + X * x[:, None] + Y * y[:, None]
        # ends cut by hand: not square, fibres of uneven length
        for e, sg in ((0, -1), (-1, 1)):
            jit = ragged * (.8 * vnoise(np.array([[x[e] * 28, y[e] * 28, seed + e]]), seed)[0] + .5 * vnoise(np.array([[x[e] * 95, y[e] * 95, seed + e]]), seed + 1)[0])
            V[e, j] += T[e] * jit
    for (s0, s1, side, depth) in notch:
        pass
    for e, c0, wd_, dep_ in broke:                  # a piece has split off the end: (end 0/1, where across the depth -1..1, width, length)
        for j, (side, a, ck) in enumerate(pts):
            f = np.clip(1.5 - abs((V[0 if e == 0 else -1, j] - P[0 if e == 0 else -1]) @ (Y[0] if H.mean() > W.mean() else X[0]) / max(H.mean(), W.mean()) - c0) / wd_, 0, 1)
            ds = np.clip(1 - (s if e == 0 else L[-1] - s) / (dep_ * 3.2), 0, 1) ** 1.6
            V[:, j] += T * ((1 if e == 0 else -1) * dep_ * f * ds * (1 + .25 * R.normal()))[:, None]
    loft(node, V, s * rev, base, cav=cav, win=win, seed=seed, dirt=dirt, tint=tint, carved=carved)
    return P


def rod(node, P, rad, base, sides=10, up=(0, 0, 1), rough=1., step=None, flat_=None, knots=(), cracks=(), spiral=.06, ends=(1, 1), lump=.05, dirt=.5, strip=None, taper_end=0., win=None, tint=None, cav0=0., ragged=.004, pith=(0, 0)):
    """Round timber (pole, stake, bow, peg, axle arm): rad per station fraction; flat_ (angle, fraction) = split or hewn flat."""
    P = np.asarray(P, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    if step:
        s = np.linspace(0, L[-1], max(3, int(round(L[-1] / step)) + 1))
        P = np.stack([np.interp(s, L, P[:, k]) for k in range(3)], 1)
    else:
        s = L
    t = s / s[-1]
    n = len(s)
    seed = sd()
    T, X, Y = frames(P, up)
    r = np.broadcast_to(rad(t) if callable(rad) else rad, (n,)).astype(float).copy()
    th = list(np.arange(sides) / sides * 2 * np.pi + .13)
    its = [(a, None) for a in th]
    for k in cracks:
        its = [i for i in its if abs((i[0] - k['a'] + np.pi) % (2 * np.pi) - np.pi) * r.mean() > 2.6 * k['w'] + .003] + [(k['a'], (k, q)) for q in (-1, 0, 1)]
    its.sort(key=lambda i: i[0] % (2 * np.pi) + (i[1][1] * 1e-4 if i[1] else 0))
    m = len(its)
    V, cav = np.empty((n, m, 3)), np.full((n, m), cav0)
    for j, (a, ck) in enumerate(its):
        aa = np.full(n, a, float)
        f = 0
        if ck:
            k, q = ck
            f, wob = crack_at(k, s)
            aa = aa + (wob * 1.2 + q * (k['w'] * np.maximum(f, 0) + .0006)) / r
        rr = r * (1 + lump * rough * vnoise(np.stack([np.cos(aa) * 1.4 + seed, np.sin(aa) * 1.4, s * 4.5], 1), seed) + lump * .5 * vnoise(np.stack([np.cos(aa) * 4, np.sin(aa) * 4, s * 14], 1), seed + 1))
        for (ks, ka, kr, kh) in knots:
            da = (aa - ka + np.pi) % (2 * np.pi) - np.pi
            rr = rr + kh * np.exp(-((s - ks) / kr) ** 2 - (da * r / kr) ** 2)
            cav[:, j] += .25 * np.exp(-((s - ks) / kr) ** 2 * 2 - (da * r / kr) ** 2 * 2)
        for fa, fr in (flat_ or ()):
            co = np.cos(aa - fa)
            lim = r * (fr + .05 * n1(s * 6, seed + 8) + .035 * (np.abs((s / .09 + n1(s * 2, seed + 4)) % 1 * 2 - 1) - .5))
            rr = np.where(co > .05, np.minimum(rr, lim / np.maximum(co, .05)), rr)
        if ck and ck[1] == 0:
            rr = rr - np.minimum(k['d'] * np.maximum(f, 0), r * .6)
            cav[:, j] += .8 * np.clip(f, 0, 1)
        if taper_end:
            rr = rr * (1 - taper_end * np.exp(-np.minimum(s, s[-1] - s) / (r.mean() * .35)))
        V[:, j] = P + X * (np.cos(aa) * rr)[:, None] + Y * (np.sin(aa) * rr)[:, None]
        for e in (0, -1):
            V[e, j] += T[e] * ragged * vnoise(np.array([[np.cos(a) * 2, np.sin(a) * 2, seed + e]]), seed)[0]
    loft(node, V, s, base, ends=ends, cav=cav, seed=seed, spiral=spiral, dirt=dirt, strip=strip, win=win, pith=pith, tint=tint, chop=min(.004, r.mean() * .15))


def peg(node, c, ax, r=.011, out=.007, deep=.01, base=None):
    ax = unit(ax)
    r = r * R.uniform(.88, 1.15)
    c = np.asarray(c, float)
    ax = unit(ax + R.normal(0, .06, 3))
    P = np.stack([c - ax * deep, c + ax * out * .75])          # cut off nearly flush, eight-sided from the knife
    rod(node, P, lambda t: r * np.array([1.05, .88]), tone(.62, .5) if base is None else base, sides=8, up=np.roll(ax, 1), flat_=[(R.uniform(0, 6), .85), (R.uniform(0, 6), .9)], ends=(0, 1), lump=.08, ragged=.0015, dirt=0)


# ---------------------------------------------------------------- rope and rawhide
def smooth_path(P, step, closed=False):
    P = np.asarray(P, float)
    keep = np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-5])
    P = P[keep]
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1:i + 3]
        k = max(2, int(np.linalg.norm(p2 - p1) / step * 3))
        t = np.linspace(0, 1, k, endpoint=False)[:, None]
        out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out = np.vstack(out + [P[-1:]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    s = np.linspace(0, L[-1], max(3, int(L[-1] / step) + 1))
    return np.stack([np.interp(s, L, out[:, k]) for k in range(3)], 1)


def bvh(nodes):
    V, F, n = [], [], 0
    for (nd, mat), g in GEO.items():
        if nd in nodes:
            vv = np.vstack(g.v)
            for f in g.f:
                F += (f + n).tolist()
            V.append(vv)
            n += len(vv)
    return BVHTree.FromPolygons(np.vstack(V).tolist(), F)


def seat(P, r, tree, pull=5., it=3):
    """Lay the rope on the wood: pushed out where it would sink deeper than a pressed-in rope does, drawn in where it floats."""
    P = np.array(P)
    for k in range(it):
        for i, p in enumerate(P):
            h, nn, _, d = tree.find_nearest(Vector(p))
            if h is None:
                continue
            h, nn = np.array(h), np.array(nn)
            side = (p - h) @ nn
            if side < r * .72:
                P[i] = h + nn * r * .72 if d < 6 * r else p
            elif d < pull * r:
                P[i] = p + (h + unit(p - h) * r * .78 - p) * .7
        if k < it - 1:
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    return P


def tube(node, P, r, col, kind='ropeA', sides=5, tail=False):
    P = np.asarray(P, float)
    n = len(P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    T = unit(np.gradient(P, axis=0))
    X = np.empty_like(T)
    x = np.cross(T[0], [.3, .5, .81])
    for i in range(n):
        x = unit(x - T[i] * (x @ T[i]))
        X[i] = x
    Y = np.cross(T, X)
    a = np.arange(sides) / sides * 2 * np.pi
    seed = sd()
    tw = s * (46 if kind == 'ropeA' else 34) * 2 * np.pi / 2
    rr = r * (1 + .07 * n1(s * 25, seed))[:, None] * (1 + (.13 if tail is not None else 0) * np.cos(2 * (a[None] + tw[:, None])))
    if tail:
        rr[-1] *= .5
    V = P[:, None] + X[:, None] * (np.cos(a) * rr)[..., None] + Y[:, None] * (np.sin(a) * rr)[..., None]
    c = np.asarray(col) * (1 + .22 * fbm(np.stack([s * 7, 0 * s, 0 * s + seed % 91], 1), seed))[:, None]
    C = np.repeat(np.clip(c, .02, 1), sides, 0)
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(sides), indexing='ij'))
    jj = (j + 1) % sides
    F = np.stack([i * sides + j, i * sides + jj, (i + 1) * sides + jj, (i + 1) * sides + j], 1)
    o = R.random()
    U = np.stack([s_uv(kind, s[i] + o, j / sides), s_uv(kind, s[i] + o, (j + 1) / sides), s_uv(kind, s[i + 1] + o, (j + 1) / sides), s_uv(kind, s[i + 1] + o, j / sides)], 1)
    nv = n * sides
    V = np.vstack([V.reshape(-1, 3), P[:1], P[-1:]])
    C = np.vstack([C, C[:1] * .7, C[-1:] * .7])
    k = np.arange(sides)
    kk = (k + 1) % sides
    cap = np.concatenate([np.stack([kk, k, np.full(sides, nv)], 1), np.stack([k, kk, np.full(sides, nv)], 1) + np.array([nv - sides, nv - sides, 1])])
    uc = s_uv(kind, np.array([[0, .004, .002]] * len(cap)) + o, np.array([[.2, .2, .5]] * len(cap)))
    G(node, 'misc').add(V, [F, cap], [U, uc], C)
    if tail:                                       # the cut end has opened into fibres
        for _ in range(3):
            d = unit(T[-1] + R.normal(0, .35, 3))
            blade(node, P[-1] - T[-1] * .004, d, R.uniform(.012, .035), .0011, col, kind='straw', bend=.3)


def strap(node, P, w, th, col, tree=None, side=None):
    """Rawhide strip: flat across the surface it is wound on, edges curled, width uneven."""
    P = np.asarray(P, float)
    n = len(P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    T = unit(np.gradient(P, axis=0))
    N = np.empty_like(P)
    for i, p in enumerate(P):
        h, nn, _, d = tree.find_nearest(Vector(p))
        N[i] = np.array(nn) if (p - np.array(h)) @ np.array(nn) > 0 else unit(p - np.array(h))
    for _ in range(3):
        N[1:-1] = unit(N[:-2] + N[1:-1] + N[2:])
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    B = np.cross(T, N)
    seed = sd()
    ww = w * (1 + .22 * n1(s * 14, seed) + .10 * n1(s * 60, seed + 1))
    cu = th * (.5 + .7 * n1(s * 20, seed + 2))
    prof = [(-1, 0, 0), (-.96, .9, 1), (0, 1.0, 0), (.96, .9, 1), (1, 0, 0), (0, -.35, 0)]
    V = np.stack([P + B * (x * ww)[:, None] + N * (y * th + k * cu)[:, None] for x, y, k in prof], 1)
    m = len(prof)
    c = np.asarray(col) * (1 + .3 * fbm(np.stack([s * 9, 0 * s, 0 * s + seed % 91], 1), seed))[:, None]
    C = np.repeat(c, m, 0) * np.tile([.6, .85, 1.05, .85, .6, .5], n)[:, None]
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij'))
    jj = (j + 1) % m
    F = np.stack([i * m + j, i * m + jj, (i + 1) * m + jj, (i + 1) * m + j], 1)
    v = np.array([.1, .15, .5, .85, .9, .5, .1])
    o = R.random()
    U = np.stack([s_uv('hide', s[i] + o, v[j]), s_uv('hide', s[i] + o, v[j + 1]), s_uv('hide', s[i + 1] + o, v[j + 1]), s_uv('hide', s[i + 1] + o, v[j])], 1)
    e = np.array([[0, 1, 2, 5], [2, 3, 4, 5]])
    F2 = np.vstack([e[:, ::-1], e + (n - 1) * m])
    G(node, 'misc').add(V.reshape(-1, 3), [F, F2], [U, np.broadcast_to(s_uv('hide', np.array([0, .004, .004, 0]) + o, np.array([.2, .2, .4, .4])), (4, 4, 2))], np.clip(C, .02, 1))


def knot(node, c, nrm, size, r, col, kind='ropeA', tails=(.05, .11)):
    """Pulled-tight overhand knot (a trefoil squeezed flat on the lashing) with two loose ends."""
    nrm = unit(nrm)
    x = unit(np.cross(nrm, [.31, .52, .8]))
    y = np.cross(nrm, x)
    t = np.linspace(.15, 2 * np.pi - .15, 21)
    P = np.stack([(np.sin(t) + 2 * np.sin(2 * t)) / 3, (np.cos(t) - 2 * np.cos(2 * t)) / 3, -np.sin(3 * t) * .34 + .42], 1) * size * 1.25
    W = np.asarray(c) + P[:, :1] * x + P[:, 1:2] * y + P[:, 2:] * nrm
    tube(node, W, r, col, kind, sides=5)
    for e in (0, -1):
        d = unit(W[e] - np.asarray(c) + nrm * size * .2)
        ln = R.uniform(*tails)
        q = [W[e], W[e] + d * ln * .16 + nrm * .003 - np.array([0, 0, ln * .06]), W[e] + d * ln * .24 - np.array([0, 0, ln * .38]), W[e] + d * ln * .22 + R.normal(0, .004, 3) - np.array([0, 0, ln * .9])]
        tube(node, smooth_path(q, .024), r * .95, col, kind, sides=5, tail=True)


BAST = np.array([.95, .78, .60])


def rope_col(): return BAST * R.uniform(.80, 1.05) * (1 + R.normal(0, .03, 3))


def cross_lash(node, c, dA, a, dB, b, up, ztop, zbot, r, turns, tree, strapw=0, kind='ropeA', knot_at=1, only=None):
    """Two timbers crossing: upper runs along dA (half width b across it), lower along dB (half width a). Diagonal turns both
    ways over the upper and under the lower, then drawn onto the wood."""
    c, dA, dB, up = np.asarray(c, float), unit(dA), unit(dB), unit(up)
    col = rope_col()
    path = []
    tt = np.array([-1, -.9, -.6, 0, .6, .9, 1])      # taut: straight runs, hard bends over the corners
    for d in ((1, -1) if only is None else (only,)):
        for k in range(turns):
            off = (k - (turns - 1) / 2) * r * (2.05 if not strapw else 1.5) + R.normal(0, r * .25)
            lay = r * .5 * (d < 0)
            for t in tt:
                e = 1 - abs(t) ** 9
                path.append(c + dB * (t * (b + r)) + dA * (d * t * (a + r) + off * (1 - .3 * abs(t))) + up * ((ztop + r + lay) * e + (1 - e) * (ztop + zbot) * .5))
            for t in tt[::-1]:
                e = 1 - abs(t) ** 9
                path.append(c + dB * (t * (b + r)) + dA * (d * t * (a + r) + off * (1 - .3 * abs(t))) + up * ((zbot - r - lay) * e + (1 - e) * (ztop + zbot) * .5))
    P = smooth_path(path, .040 if not strapw else .026)
    P = seat(P, r, tree) if not strapw else seat(P, strapw, tree, pull=16., it=4)
    if strapw:
        strap(node, P, r, strapw, np.array([.80, .72, .58]) * R.uniform(.85, 1.1), tree)
    else:
        tube(node, P, r, col, kind)
    if knot_at and not strapw:
        q = c + dB * (b + r) * knot_at + dA * R.uniform(-.3, .3) * a + up * (ztop + zbot) * .5
        h, nn, _, _ = tree.find_nearest(Vector(q))
        nn = unit(dB * knot_at + up * .3)
        knot(node, q + nn * r * 1.2, nn, r * 2.6, r * .92, col, kind)
    return P


def hull2(pts):
    from scipy.spatial import ConvexHull
    h = ConvexHull(pts)
    return pts[h.vertices]


def wrap(node, sect, x_of, turns, r, tree, kind='ropeA', col=None, step=.026, pitch=2.02, lay2=0):
    """Helix round a bundle: sect (k,2) closed convex outline (y,z); x_of(fraction) gives the 3D origin and axes."""
    col = rope_col() if col is None else col
    H = np.vstack([sect, sect[:1]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
    n = int(turns * L[-1] / .02)
    s = np.linspace(0, turns * L[-1], n)
    p2 = np.stack([np.interp(s % L[-1], L, H[:, k]) for k in (0, 1)], 1)
    ctr = sect.mean(0)
    p2 = p2 + unit(p2 - ctr) * r * 1.0
    k = s / L[-1]
    adv = k * pitch * r + .25 * r * n1(k * 3, sd())
    O, ax, ay, az = x_of
    P = np.asarray(O) + np.outer(adv - turns * pitch * r / 2, ax) + np.outer(p2[:, 0], ay) + np.outer(p2[:, 1], az)
    P = seat(smooth_path(P, step), r, tree)
    tube(node, P, r, col, kind)
    return P, col


def blade(node, p, d, ln, w, col, kind='straw', bend=.2, up=(0, 0, 1)):
    d = unit(d)
    sdv = unit(np.cross(d, up))
    b = unit(np.cross(sdv, d))
    q = np.asarray(p) + np.outer(np.array([0, .5, 1]) * ln, d) + np.outer(np.array([0, bend, 0]) * ln * .25, b)
    V = np.stack([q - sdv * w, q + sdv * w], 1).reshape(-1, 3)
    F = np.array([[0, 1, 3, 2], [2, 3, 5, 4]])
    u0, v0 = R.random(), R.uniform(.05, .9)
    uu = np.repeat(u0 + np.array([0, .5, 1]) * ln, 2)
    uv = s_uv(kind, uu, np.tile([v0, v0 + .05], 3))
    G(node, 'misc').add(V, [F], [uv[F]], np.clip(col, .02, 1))


# ================================================================ the cart (level frame, y centred)
PZ = lambda x: .545 + .43 * np.clip((np.asarray(x, float) - 1.55) / (YX - 1.55), 0, 2) ** 1.45
PY = lambda x: .041 + .365 * np.clip((3.42 - np.asarray(x, float)) / 3.5, 0, 2)


def polep(side, x, seed=0):
    w = 1 if side > 0 else 2
    x = np.asarray(x, float)
    k = sst(1.5, 2.2, x) * (1 - sst(3.0, 3.5, x)) + .12
    return np.stack([x, side * (PY(x) + .022 * k * np.sin(x * 2.1 + w * 2)), PZ(x) + .020 * k * np.sin(x * 2.7 + w * 1.7)], 1)


def handled(P):
    """Where people lift it and the oxen rub against it the poles are pale and smooth; bark brown stays in the hollows under it."""
    k = np.exp(-((P[:, 0] - 2.95) / .42) ** 2) * (.7 + .5 * n1(P[:, 0] * 9 + P[:, 1] * 30, 31))
    return 1 + np.clip(k, 0, 1)[:, None] * np.array([.26, .19, .09])


def poles():
    for side in (1, -1):
        x = np.linspace(-.10 + .03 * side, 3.99 + .035 * side, 48)
        kn = [(R.uniform(.3, 3.9), R.uniform(0, 6.28), R.uniform(.016, .030), R.uniform(.006, .014)) for _ in range(9)]
        cr = [dict(a=a, s0=s0, s1=s1, w=w, d=d, seed=sd()) for a, s0, s1, w, d in ((R.uniform(1.0, 2.2), 1.6, 3.3, .0030, .016), (R.uniform(2.6, 3.4), -.1, 1.0, .0026, .014), (R.uniform(0, .6), 2.4, 4.5, .0028, .015), (R.uniform(5.6, 6.2), 1.2, 2.7, .0024, .012))]
        rod(BODY, polep(side, x), lambda t: .053 - .017 * t, aged('ash' if side > 0 else 'honey', .92 if side > 0 else .95, 'wood', gs=.95), tint=handled, sides=12, flat_=[(math.pi / 2, .66), (math.pi / 2 + side * 1.55, .84)], knots=kn, cracks=cr, spiral=.07, lump=.09, dirt=.8, pith=(.004, .012))
        # a cut-off branch, axed close to the trunk
        for q in (R.uniform(2.0, 2.4), R.uniform(2.7, 3.2)):
            c = polep(side, np.array([q]))[0]
            a = R.uniform(.2, 1.0) * side
            d = unit([.45, math.sin(a) * side * 1.0, -math.cos(a) * .2 + R.uniform(-.4, .4)])
            rod(BODY, np.array([c + d * .02, c + d * .050, c + d * R.uniform(.06, .075)]), lambda t: np.array([.021, .016, .0145]), tone(.7, .3), sides=8, lump=.12, ends=(0, 1), ragged=.007)
    # stretcher between the poles, tenons pegged through
    x = 2.28
    a, b = polep(1, np.array([x]))[0], polep(-1, np.array([x + .03]))[0]
    d = unit(a - b)
    rod(BODY, np.linspace(b - d * .055, a + d * .06, 12), lambda t: .024 + .004 * np.sin(t * 3.1), tone(.82, .1), sides=9, flat_=[(1.4, .8)], cracks=[dict(a=.8, s0=.05, s1=.3, w=.0018, d=.008, seed=sd())], lump=.1)


def axle():
    z = RW
    board(BODY, [[AX, -.575, z], [AX + .004, 0, z - .006], [AX, .575, z]], (0, 0, 1), .058, .056, aged('dark', 1.0), cracks=crack_list(4, 1.15, [0, 1, 3], 1.25), rad=.012, nx=2, ny=2, facet=.004, step=.065, chips=4)
    for sgn in (1, -1):
        y = np.array([.56, .60, .72, .845, .864, .872]) * sgn
        P = np.column_stack([np.full(6, AX), y, np.full(6, z)])
        rod(BODY, P, lambda t: np.array([.040, .037, .0365, .0365, .035, .028]), aged('ash', .70), sides=14, ends=(0, 1), lump=.06, flat_=[(1.1, .88), (2.6, .9), (3.9, .87), (5.4, .9)], cracks=[dict(a=2.3 + sgn, s0=.18, s1=.5, w=.0016, d=.012, seed=sd())], ragged=.003, dirt=0, pith=(.002, -.001))
        # linchpin: whittled oak, thick head, driven down through the arm outside the nave
        yy = .803 * sgn
        top = np.array([AX + .010, yy + .003 * sgn, z + .116])
        bot = np.array([AX - .012, yy - .001 * sgn, z - .108])
        q = np.linspace(0, 1, 12)[:, None]
        prof = lambda t: np.interp(t, [0, .04, .215, .235, .8, 1], [.0205, .0230, .0220, .0140, .0125, .0080])
        board(BODY, top * (1 - q) + bot * q, (1, 0, 0), lambda t: prof(t) * .80, lambda t: prof(t) * 1.15, aged('honey', 1.05), rad=.0022, nx=2, ny=2, step=.013, facet=.0018, ragged=.002, chips=3, rough=.8, cracks=[dict(side=0, c=.1, s0=-.02, s1=.05, w=.0008, d=.005, seed=sd())])


BEAR = (.060, .80, 1.545)
FLOOR = .646


SIDES = {(False, 0): ('old', .92), (False, 1): ('red', 1.0), (True, 0): ('dark', 1.2), (True, 1): ('silver', .95)}
FLOORS = (('dark', 1.1), ('old', 1.0, 'polish'), ('new', .95, 'polish'), ('silver', .88, 'polish'), ('old', .82))


def slid(P):
    """Loads dragged over the tail rub the middle of the bed pale; dirt stays along the sides and in the low corner."""
    x, y = P[:, 0], P[:, 1]
    k = np.exp(-(y / (.30 + .05 * n1(x * 3, 5))) ** 4) * np.clip(1.15 - .25 * x, 0, 1) * (.8 + .4 * vnoise(np.column_stack([x * 2, y * 45, 0 * x]), 6))
    d = np.clip((np.abs(y) - .36) / .10, 0, 1) * .45 + np.clip((x - 1.25) / .3, 0, 1) * .35
    return (.78 + .42 * k)[:, None] * (1 - np.clip(d, 0, .6)[:, None] * np.array([.75, .85, .95]))


def rubbed(z1, z0, s_=1):
    """Top edge handled pale, foot of the board damp and dark; runs of dirt below the stake ties."""
    def f(P):
        t = np.clip((P[:, 2] - z1 + .022) / .016, 0, 1) * (.55 + .5 * n1(P[:, 0] * 4, 21))
        b = np.exp(-np.maximum(P[:, 2] - z0, 0) / .030) * (.7 + .5 * n1(P[:, 0] * 6, 22))
        st = sum(np.exp(-((P[:, 0] - x) / .028) ** 2) for x in BEAR) * .30 * (np.abs(P[:, 1]) > .51)
        return (1 + np.clip(t, 0, 1)[:, None] * np.array([.36, .30, .22])) * (1 - np.clip(.55 * b + st, 0, .7)[:, None] * np.array([.8, .9, 1.]))
    return f


def grip(top):
    return lambda P: 1 + np.clip((P[:, 2] - top + .12) / .09, 0, 1)[:, None] * np.array([.28, .22, .14]) - np.clip((.72 - P[:, 2]) / .12, 0, 1)[:, None] * np.array([.40, .43, .46])


def bed():
    for i, x in enumerate(BEAR):
        a = R.normal(0, .008)
        board(BODY, [[x - a, -.585 + R.uniform(-.015, .015), FLOOR - .034], [x, 0, FLOOR - .036], [x + a, .585 + R.uniform(-.015, .015), FLOOR - .034]], (0, 0, 1), .037, .032, aged(*(('dark', 1.15), ('dark', .95), ('old', .75))[i]), cracks=crack_list(3, 1.17, [1, 3, 1], 1.1), rad=.009, nx=2, ny=2, step=.06, facet=.0035, chips=4, ragged=.004)
    # floor: five split planks of uneven width, gaps, ends not in line
    w = np.array([.185, .225, .165, .215, .19])
    g = R.uniform(.004, .013, 5)
    y = -.497
    for i in range(5):
        yc = y + w[i] / 2
        y += w[i] + g[i]
        x0, x1 = -.02 + R.uniform(-.018, .018), 1.588 + R.uniform(-.012, .006)
        th = R.uniform(.0145, .0185)
        yy = R.uniform(-.005, .005)
        cup = R.uniform(-.004, .004)
        board(BODY, [[x0, yc - yy, FLOOR + th], [.7, yc, FLOOR + th + cup], [x1, yc + yy, FLOOR + th]], (0, 0, 1), w[i] / 2, th, aged(*FLOORS[i]), cracks=crack_list((4, 1, 3, 4, 2)[i], 1.6, [2, 2, 2], 1.0), rad=.0050, nx=4, ny=1, nb=1, facet=.0022, step=.13, chips=4, ragged=.0045, wear_top=.0025, win=R.random(2) * [.03, 1], rev=(1, -1)[i % 2], tint=slid, broke=[(0, .5, .5, .05)] if i == 3 else [])
        for bx in BEAR:
            for q in ((-.28, .27) if w[i] > .2 else (R.uniform(-.2, .2),)):
                peg(BODY, [bx + R.normal(0, .010), yc + q * w[i], FLOOR + 2 * th - .001], (0, 0, 1), .0125, R.uniform(.002, .007), base=tone(R.choice([.5, .9]), .5))
    # four square corner posts stand in the bearers, inside the corners; every board is pegged to them, and the head boards run
    # across the ends of the side boards, so each front corner is a closed lap joint
    PY_ = .4755
    for s in (1, -1):
        for x, top in ((BEAR[0], 1.035), (BEAR[2], 1.085)):
            top += R.uniform(-.018, .018)
            P = np.array([[x, s * PY_, FLOOR - .085], [x, s * PY_, .85], [x + R.normal(0, .004), s * (PY_ + R.normal(0, .003)), top]])
            board(BODY, P, (1, 0, 0), .027, .0265, aged(*{(1, 0): ('red', .95), (1, 1): ('honey', .85), (-1, 0): ('dark', 1.35), (-1, 1): ('red', 1.1)}[(s, int(x > 1))]), cracks=crack_list(2, .5, [0, 2, 1, 3]), rad=.0065, tint=grip(top), nx=2, ny=2, step=.055, facet=.0030, ragged=.004, chips=4, rough=.8)
        # one stake outside, halfway, tied through the boards
        x = BEAR[1]
        top = 1.075 + R.uniform(-.02, .03)
        P = np.array([[x, s * .548, FLOOR - .085], [x + .006, s * .552, .82], [x + .012, s * .560, top]])
        board(BODY, P, (1, 0, 0), .0180, .026, aged(*(('honey', .9) if s > 0 else ('silver', .85))), cracks=crack_list(1, .48, [0, 2, 1]), rad=.0065, tint=grip(top), nx=2, ny=1, step=.05, facet=.0035, ragged=.006, chips=4, rough=1.2)
        for lev, (z0, hh) in enumerate(((.690, .078), (.862, .066))):
            x0, x1 = -.030 + R.uniform(-.010, .010), 1.600 + R.uniform(-.002, .002)
            dz = R.uniform(-.004, .004)
            kd = SIDES[(s > 0, lev)]
            board(BODY, [[x0, s * (.515 + .002 * lev), z0 + hh - dz], [.8, s * .516, z0 + hh + R.uniform(-.004, .004)], [x1, s * (.515 + .001 * lev), z0 + hh + dz * .4]], (0, 0, 1), .0145, hh, aged(*kd), tint=rubbed(z0 + 2 * hh, z0), broke=[(0, .7, .45, .055)] if (s, lev) == (-1, 1) else [], cracks=crack_list(1 if kd[0] in ('honey', 'red') else 3, 1.7, [1, 3], 1.1), rad=.0050, nx=1, ny=3, facet=.0024, step=.12, chips=4, ragged=.003, win=R.random(2) * [.05, 1], rev=(1, -1)[(lev + (s > 0)) % 2])
            for x in (BEAR[0], BEAR[2]):
                for q in (-.42, .42):
                    peg(BODY, [x + q * .030 + R.normal(0, .002), s * .5290, z0 + hh + q * hh + R.normal(0, .003)], (0, s, 0), .0125, R.uniform(.002, .008), deep=.02, base=aged(R.choice(['ash', 'old', 'dark']), .72))
    # head boards: across the front, over the ends of the sides, pegged into both posts
    for lev, (z0, hh) in enumerate(((.655, .095), (.859, .068))):
        x = 1.6165
        board(BODY, [[x, -.5335 + R.uniform(-.003, .003), z0 + hh + R.uniform(-.003, .003)], [x + .001, 0, z0 + hh], [x, .5335 + R.uniform(-.003, .003), z0 + hh + R.uniform(-.003, .003)]], (0, 0, 1), .0150, hh, aged(*(('silver', .92), ('honey', .85))[lev]), tint=rubbed(z0 + 2 * hh, z0), cracks=crack_list(2, 1.06, [1, 3]), rad=.0055, nx=1, ny=3, facet=.0022, step=.10, chips=4, ragged=.003)
        for s in (1, -1):
            for q in (-.45, .45):
                peg(BODY, [x + .0145, s * (PY_ + q * .024) + R.normal(0, .002), z0 + hh - q * hh], (1, 0, 0), .0125, R.uniform(.002, .008), deep=.02, base=aged(R.choice(['ash', 'old', 'dark']), .72))
    for y in (-.20, .215):                         # two cleats keep the head boards in line
        board(BODY, [[1.6475, y, .668], [1.6475, y + .003, .80], [1.6480, y - .003, .955]], (0, 1, 0), .0165, .026, aged('dark' if y > 0 else 'red', 1.15), cracks=crack_list(1, .3, [0, 2]), rad=.006, nx=2, ny=1, step=.05, facet=.003, ragged=.004, chips=3, rough=.8)
        for z in (.715, .795, .905):
            peg(BODY, [1.6635, y + R.normal(0, .006), z], (1, 0, 0), .0120, R.uniform(.005, .010), base=aged('old', .72))


LEGX = 3.02


def level(x, y, z):
    """A point given in the rest pose, in the level frame."""
    c, s = math.cos(TILT0), math.sin(TILT0)
    return np.array([AX + (x - AX) * c - (z - RW) * s, y, RW + (x - AX) * s + (z - RW) * c])


def legs():
    """Two prop legs tied to the poles: they keep the yoke off the ground when the oxen are out."""
    t = bvh([BODY])
    out = []
    for s in (1, -1):
        p = polep(s, np.array([LEGX]))[0]
        rp = .053 - .017 * (LEGX + .1) / 4.05
        gr = p + np.array([0, s * (rp + .019), 0])
        x_ = AX + (p[0] - AX) * math.cos(TILT0) + (p[2] - RW) * math.sin(TILT0)
        foot = level(x_ + .045, gr[1] + s * .185, 0.)
        d = unit(gr - foot)
        L = np.linalg.norm(gr - foot)
        P = foot + np.outer(np.linspace(0, L + .105, 14), d)
        P += np.column_stack([.006 * np.sin(np.linspace(0, 4, 14) + s), .004 * np.sin(np.linspace(0, 6, 14)), np.zeros(14)]) * np.sin(np.linspace(0, np.pi, 14))[:, None]
        seed = sd()
        rod(BODY, P, lambda q: np.interp(q, [0, .04, .5, 1], [.019, .0225, .0225, .0215]), aged('ash' if s < 0 else 'brown', .95), sides=10, up=(1, 0, 0), flat_=[(1.2, .82), (4., .86)], knots=[(R.uniform(.05, .3), R.uniform(0, 6), .015, .004) for _ in range(3)], cracks=[dict(a=.4, s0=.1, s1=.4, w=.0018, d=.008, seed=sd())], lump=.08, ragged=.004)
        out.append((s, p, gr, d, rp))
    t = bvh([BODY])
    for s, p, gr, d, rp in out:                    # each leg tied to its pole: crossed turns, a knot, loose ends
        ax = unit(polep(s, np.array([LEGX + .1]))[0] - polep(s, np.array([LEGX - .1]))[0])
        o = unit(np.cross(d, ax))
        o = o * np.sign(o[1] * s)
        c = (p + gr) / 2
        h = (np.linalg.norm(gr - p)) / 2
        cross_lash(BODY, c, d, rp * .9, ax, .022, o, h + .021, -h - rp, .0098, 3, t, knot_at=1, kind='ropeB')


def lashings():
    t = bvh([BODY])
    # poles on the axle
    for s in (1, -1):
        _, y, pz = polep(s, np.array([AX]))[0]
        cross_lash(BODY, [AX, y, .505], (1, 0, 0), .060, (0, 1, 0), .056, (0, 0, 1), pz + .034 - .505, -.114, .0120, 4, t, knot_at=-s, kind='ropeB', only=-s)
        for x in (BEAR[0], BEAR[2]):              # bearers on the poles
            _, y, pz = polep(s, np.array([x]))[0]
            cross_lash(BODY, [x, y, FLOOR - .068], (0, 1, 0), .050, (1, 0, 0), .040, (0, 0, 1), .062, pz - .048 - FLOOR + .068, .0100, 3, t, knot_at=1 if x > 1 else -1, only=s)
    # stakes to side boards: turns through holes in the board
    for s in (1, -1):
        for x in (BEAR[1],):
            for z in (.775, .930):
                r = .0092
                col = rope_col()
                xs = np.interp(z, [.56, 1.05], [x, x])
                P = []
                for k in range(4):
                    zz = z + (k - 1.5) * r * 1.95 + R.normal(0, .002)
                    P += [[xs - .034, s * .497, zz - .002], [xs + .034, s * .497, zz], [xs + .036, s * .530, zz], [xs + .026, s * .582, zz + .001], [xs, s * .587, zz + .002], [xs - .026, s * .582, zz + .002], [xs - .036, s * .530, zz + .002]]
                P = smooth_path(P, .031)
                Q = P.copy()
                for i, p in enumerate(P):
                    if abs(p[1]) > .545 or abs(p[1]) < .499:
                        h, nn, _, d = t.find_nearest(Vector(p))
                        if d < .02:
                            Q[i] = np.array(h) + unit(np.array([0, 1 if abs(p[1]) > .545 else -1, 0]) * s * .4 + np.array(nn)) * r * .8
                Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
                tube(BODY, Q, r, col, 'ropeB', sides=5)
                if z > .8:
                    knot(BODY, [xs + .034, s * .537, z - .012], (.5, s, 0), r * 2.3, r * .92, col, 'ropeB', tails=(.07, .13))


# ---------------------------------------------------------------- yoke (own node: it rolls on its lashing)
YH = .066                          # half its depth in the middle
YC = np.array([YX, 0, float(PZ(YX)) + .024 + YH - .006])
NECK, YL = .405, .70               # each ox's middle from the cart's, half length


ROLLED = []


def yoked(P):
    """Rubbed pale and greasy where the necks go, dark at the lashing."""
    u = np.abs(P[:, 1])
    k, m = np.exp(-((u - NECK) / .10) ** 2), np.exp(-(u / .10) ** 2)
    return 1 + k[:, None] * np.array([.26, .20, .10]) - m[:, None] * np.array([.26, .28, .30]) - np.clip(vnoise(P * [6, 5, 14], 77) + .1, 0, 1)[:, None] * np.array([.42, .42, .40]) - np.clip((u - .56) / .12, 0, 1)[:, None] * np.array([.14, .16, .18])




def yoke(roll):
    """A carved beam lying across the poles: deep in the middle, scooped from below over each neck, ends turned down a little and
    knobbed. A steamed ash bow hangs under each scoop, its two ends up through the beam and keyed on top."""
    y = np.linspace(-YL, YL, 56)
    u = np.abs(y)
    arch = np.exp(-(np.abs(u - NECK) / .088) ** 2.6)
    end = sst(.575, .60, u) * (1 - sst(.665, .70, u) * .35)
    waist = np.exp(-((u - .600) / .018) ** 2)
    hh = YH - .004 * sst(.06, .20, u) - .021 * arch - .013 * sst(.52, .62, u) - .006 * waist
    top = YH + .004 * arch - .012 * sst(.05, .22, u) - .022 * sst(.50, .70, u) + .003 * np.sin(y * 9)
    P = np.column_stack([.006 * np.sin(y * 3 + 1), y, top - hh])
    H = lambda t: np.interp(t, (y + YL) / (2 * YL), hh)
    W = lambda t: np.interp(t, (y + YL) / (2 * YL), .050 - .003 * arch - .010 * sst(.50, .62, u) - .005 * waist)
    k0 = {k: len(g.v) for k, g in GEO.items()}
    board(YOKE, P, (0, 0, 1), W, H, Tone(np.array([.84, .69, .52]), 'silver', 1.0, 'wood'), win=[.05, .35], carved=True, tint=yoked, rad=.015, nx=4, ny=4, facet=.0036, step=.032, chips=2, ragged=.004, rough=.5)
    zt = lambda yy: float(np.interp(yy, y, top))
    for s in (1, -1):
        hw, dp = .124 + R.uniform(-.004, .004), .365 + R.uniform(-.010, .010)          # half width; how far below the beam's middle
        sk = R.normal(0, .006)
        zl, zr = zt(s * NECK - hw) + .075, zt(s * NECK + hw) + .075
        a = np.linspace(0, np.pi, 19)
        bot = -dp + hw * 1.05
        Q = np.vstack([np.column_stack([np.zeros(9), np.full(9, -hw * .97) + np.linspace(.004, 0, 9), np.linspace(zl, bot + .02, 9)]),
                       np.column_stack([np.zeros(19), -hw * np.cos(a), bot - np.sin(a) * hw * 1.05]),
                       np.column_stack([np.zeros(9), np.full(9, hw * .97) - np.linspace(0, .004, 9), np.linspace(bot + .02, zr, 9)])])
        Q[:, 0] += .008 * np.sin(Q[:, 2] * 7 + s) * (Q[:, 2] < 0)
        Q[:, 1] += s * NECK + sk * np.clip(-Q[:, 2] * 4, 0, 1)
        Q = smooth_path(Q, .024)
        w_ = np.linspace(0, 1, len(Q))
        Q = Q + np.column_stack([.007 * n1(w_ * 7, 60 + s), .007 * n1(w_ * 8, 64 + s), 0 * w_]) * np.sin(np.pi * w_)[:, None]
        L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
        seed = sd()
        rub = lambda P_: 1 + np.clip((-P_[:, 2] - .10) / .10, 0, 1)[:, None] * np.array([.16, .10, .02])
        rod(YOKE, Q, lambda q: (.0172 - .0022 * np.sin(np.pi * q)) * (1 + .09 * n1(q * 9, seed)), np.array([.80, .68, .54]) * (1 if s > 0 else .86), sides=10, up=(1, 0, 0), lump=.09, spiral=.0, dirt=.5, strip='withy', tint=rub, knots=[(k, R.uniform(0, 6.28), .012, .0030) for k in R.uniform(.1, L_[-1] - .1, 3)])
        for e in (0, -1):                          # an oak key through the bow, lying on the beam
            c = Q[e] - np.array([0, 0, .046])
            rod(YOKE, np.array([c + [-.052, .002, .002], c + [-.02, 0, 0], c + [.02, 0, 0], c + [.056, -.003, -.002]]), lambda q: np.array([.0085, .0095, .0092, .0062]), aged('dark', 1.3), sides=7, up=(0, 0, 1), lump=.1, flat_=[(1.5, .75)])
    ROLLED.append(roll)
    c, s_ = math.cos(roll), math.sin(roll)
    M = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
    for k, g in GEO.items():
        if k[0] == YOKE:
            for i in range(k0.get(k, 0), len(g.v)):
                g.v[i] = (g.v[i] + [0, 0, YH]) @ M.T + YC - [0, 0, YH]                 # it rolls on the poles it lies on


def yoke_lash():
    """The beam sits on both poles, held forward by a stout peg between them and tied down with crossed rope."""
    sl = float(np.arctan2(PZ(YX + .1) - PZ(YX - .1), .2))
    ax, up = np.array([math.cos(sl), 0, math.sin(sl)]), np.array([-math.sin(sl), 0, math.cos(sl)])
    c = YC - up * YH + ax * .083
    rod(BODY, c + np.outer([-.11, -.05, .03, .085, .125, .135], up), lambda t: np.array([.014, .0165, .0205, .023, .0225, .015]), aged('ash', .95), sides=10, up=(1, 0, 0), flat_=[(.4, .88), (2.6, .9), (4.4, .86)], lump=.05, ragged=.003)
    t = bvh([BODY, YOKE])
    cross_lash(BODY, YC, (0, 1, 0), .072, ax, .050, up, YH, -YH - .064, .0118, 4, t, knot_at=0, kind='ropeB')
    knot(BODY, YC + up * (YH + .026) + np.array([-.012, .012, 0]), up + [-.35, 0, 0], .030, .0112, BAST * 1.1, 'ropeB', tails=(.12, .19))


# ---------------------------------------------------------------- plank wheels
def in_poly(P, poly):
    a, b = poly, np.roll(poly, -1, 0)
    y = P[:, 1:2]
    up = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'):
        x = a[:, 0] + (y - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
    return ((P[:, :1] < x) & up).sum(1) % 2 == 1


def wheel(node, sgn, turn, tilt, ages):
    """Three thick oak planks (grain along x' in the wheel's own plane), battens let in across them on both faces, pegs, a hewn
    nave driven through the middle plank. Local frame: p along the grain, q across, w out along the axle."""
    seed = sd()
    HT = .043
    ca, sa = math.cos(turn), math.sin(turn)
    tz, tx = tilt
    ax = unit([tx, sgn, tz])                       # the axle direction of this wheel, pointing outwards
    e1 = unit(np.cross([0, 0, 1.], ax))
    e2 = np.cross(ax, e1)
    gp, gq = e1 * ca + e2 * sa, -e1 * sa + e2 * ca
    flip = np.dot(np.cross(gp, gq), ax) < 0
    W3 = lambda p, q, w: np.asarray(p)[..., None] * gp + np.asarray(q)[..., None] * gq + np.asarray(w)[..., None] * ax
    chips = [(R.uniform(0, 2 * np.pi), R.uniform(.008, .034), R.uniform(.003, .011)) for _ in range(15)]
    flats = [(R.uniform(0, 2 * np.pi), R.uniform(.07, .19), R.uniform(.003, .0075)) for _ in range(9)]
    jq = [-.158 + R.uniform(-.014, .014), .140 + R.uniform(-.014, .014)]
    slope = [R.uniform(.02, .055), -R.uniform(.015, .05)]             # split planks taper: the joints are not parallel
    step_ = R.permutation([-.0075, .002, -.0005]) + R.uniform(-.002, .002, 3)        # the planks have crept against each other
    shift = R.uniform(-.006, .006, 3)

    def rad(th, pl):
        r = RW - .003 + step_[pl] + shift[pl] * np.cos(th) - .0085 * np.sin(th) ** 2 + .0030 * n1(th * 3.2, seed) + .0020 * n1(th * 17, seed + 1) + .0012 * n1(th * 47, seed + 4)     # shrunk across the grain: a little oval
        for a, l, d in chips:
            da = np.abs((th - a + np.pi) % (2 * np.pi) - np.pi)
            r = r - d * np.clip(1.4 - da / l, 0, 1) * (1 + .4 * n1(th * 90, seed + 2))
        for a, l, d in flats:
            da = (th - a + np.pi) % (2 * np.pi) - np.pi
            r = r - d * np.clip(1 - (da / l) ** 2, 0, 1)
        return np.minimum(r, RW)
    joint = lambda k, p: jq[k] + slope[k] * p + .0045 * n1(p * 6, seed + 20 + k) + .002 * n1(p * 25, seed + 30 + k)
    gap = [(.0032 + .0045 * R.random(), .014 * R.normal()) for _ in range(2)]
    gapw = lambda k, p: np.clip(gap[k][0] + gap[k][1] * p * .5 + .0015 * n1(p * 9, seed + 40 + k), .0012, .012)
    bat = [(-.205 + R.uniform(-.02, .02), R.normal(0, .035)), (.215 + R.uniform(-.02, .02), R.normal(0, .035))]     # position along the grain, slant
    BW = .034                                      # half width of a batten
    lens = [(-.300 + R.uniform(-.02, .02), .300 + R.uniform(-.02, .02)) for _ in range(4)]
    tn_ = [aged(*a) for a in ages]
    tn = [t.col for t in tn_]
    lift = R.permutation([-.0035, .0, .0035])          # faces not flush
    pl_cr = []
    mudf = lambda th, r: np.clip((r - .235 - .09 * n1(th * 2.3, seed + 70)) / .20, 0, 1) ** 1.3 * (.95 + .5 * n1(th * 5, seed + 71))
    for pl in range(3):
        # outline, counter-clockwise in (p, q)
        def corner(k, sg):                         # where joint k meets the rim
            p = sg * math.sqrt(RW ** 2 - jq[k] ** 2)
            for _ in range(6):
                q = joint(k, np.array([p]))[0]
                th = math.atan2(q, p)
                p = sg * math.sqrt(max(rad(np.array([th]), pl)[0] ** 2 - q * q, 1e-4))
            return p
        out = []
        lo, hi = pl - 1, pl
        def jl(k, a, b, side):
            p = np.linspace(a, b, 21)
            q = joint(k, p) + side * gapw(k, p)
            nick = sum(R.uniform(.002, .006) * np.exp(-((p - R.uniform(-.4, .4)) / R.uniform(.006, .02)) ** 2) for _ in range(3))
            knock = .010 * np.exp(-(np.abs(p) - abs(a) * 0 - min(abs(a), abs(b))) ** 2 / .012 ** 2) * R.uniform(.2, 1.2)
            return np.column_stack([p, q + side * (nick + knock)])
        def arc(t0, t1):
            n = max(3, int(abs(t1 - t0) * RW / .0170))
            th = np.linspace(t0, t1, n + 1)[1:-1]
            r = rad(th, pl)
            return np.column_stack([r * np.cos(th), r * np.sin(th)])
        def ang(k, p): return math.atan2(joint(k, np.array([p]))[0], p)
        if pl == 0:
            a, b = corner(0, -1), corner(0, 1)
            out = [arc(ang(0, a), ang(0, b)), jl(0, b, a, -1)]
        elif pl == 2:
            a, b = corner(1, 1), corner(1, -1)
            out = [arc(ang(1, a), ang(1, b)), jl(1, b, a, 1)]
        else:
            a, b, c, d = corner(0, -1), corner(0, 1), corner(1, 1), corner(1, -1)
            out = [jl(0, a, b, 1), arc(ang(0, b), ang(1, c)), jl(1, c, d, -1), arc(ang(1, d), ang(0, a) + (2 * np.pi if ang(0, a) < 0 else 0))]
        O = np.vstack(out)
        nxt = np.roll(O, -1, 0)
        tn2 = unit(nxt - np.roll(O, 1, 0))
        nr = np.column_stack([tn2[:, 1], -tn2[:, 0]])
        q0, q1 = O[:, 1].min(), O[:, 1].max()
        onrim = np.hypot(O[:, 0], O[:, 1]) > .425
        bev = np.where(onrim, .0115 + .0060 * n1(np.arctan2(O[:, 1], O[:, 0]) * 11, seed + 3 + pl), .0028 + .0012 * n1(O[:, 0] * 30, seed + 9))
        I = O - nr * bev[:, None]
        loops = {}
        win, age_, gs_ = R.random(2) * [.12 if tn_[pl].age == 'old' else .0, 1], tn_[pl].age, R.uniform(.8, .95)
        wm = tn_[pl].mat
        egc = (R.uniform(-.05, .05) - O[:, 1].mean(), R.uniform(.07, .11) * R.choice([-1, 1]))
        for face in (1, -1):
            # cracks along the grain, some opening through the rim
            cr = []
            nc = 4 if face == 1 else 1
            for k in range(nc):
                q = R.uniform(q0 + .03, q1 - .03)
                if any(abs(q - c['q']) < .016 for c in cr):
                    continue
                reach = math.sqrt(max((RW - .012) ** 2 - q * q, .001))
                sg = R.choice([-1, 1])
                thr = R.random() < .75
                ln = R.uniform(.12, .42) * min(1., reach / .3)
                p0 = reach - .004 if thr else R.uniform(0, reach - .03)
                n = max(5, int(ln / .030))
                p = sg * (p0 - np.linspace(0, ln, n))
                qq = q + .010 * n1(p * 6, sd()) + .002 * n1(p * 40, sd())
                t = np.linspace(0, 1, n)
                f = np.maximum(np.where(t < .35, 1, np.sin((1 - (t - .35) / .65) * np.pi / 2) ** .7) if thr else np.sin(np.pi * t) ** .6, 0)
                ww = R.uniform(.0016, .0038) * f * (1 + .3 * n1(p * 30, sd()))
                cr.append(dict(q=q, p=p, qq=qq, w=ww + .0005, d=R.uniform(.012, .024) * f))
            vs, es = [tuple(x) for x in I], [(i, (i + 1) % len(I)) for i in range(len(I))]
            loop = [list(range(len(I)))]
            for c in cr:
                for o in (-1, 0, 1):
                    k0 = len(vs)
                    vs += [(a, b + o * w) for a, b, w in zip(c['p'], c['qq'], c['w'])]
                    es += [(k0 + i, k0 + i + 1) for i in range(len(c['p']) - 1)]
            for bi, (bp, bs) in enumerate(bat):    # trench edges
                ln = lens[bi * 2 + (face < 0)]
                for w in (BW + .0045, BW + .0020):
                    g_ = .006 if w > BW + .003 else .0035
                    qs = np.clip(np.array([ln[0] - g_, ln[1] + g_]), q0 - .02, q1 + .02)
                    for s_ in (-1, 1):
                        qk = np.arange(qs[0], qs[1] + .06, .065).clip(qs[0], qs[1])
                        k0 = len(vs)
                        pp = bp + bs * qk + s_ * w
                        ok = [(a, b) for a, b in zip(pp, qk)]
                        vs += ok
                        es += [(k0 + i, k0 + i + 1) for i in range(len(ok) - 1) if ok[i] != ok[i + 1]]
                    for qe in qs:
                        k0 = len(vs)
                        vs += [(bp + bs * qe - w, qe), (bp + bs * qe + w, qe)]
                        es.append((k0, k0 + 1))
            # interior points, longer along the grain
            gx, gy = np.meshgrid(np.arange(-.45, .45, .054 if face > 0 else .100), np.arange(q0, q1, .038 if face > 0 else .055))
            pt = np.column_stack([gx.ravel(), gy.ravel()]) + R.uniform(-.008, .008, (gx.size, 2))
            lim = np.hypot(pt[:, 0], pt[:, 1]) < .428
            if pl > 0:
                lim &= pt[:, 1] > joint(pl - 1, pt[:, 0]) + .015
            if pl < 2:
                lim &= pt[:, 1] < joint(pl, pt[:, 0]) - .015
            for c in cr:
                lim &= ~((np.abs(pt[:, 1] - np.interp(pt[:, 0], np.sort(c['p']), c['qq'][np.argsort(c['p'])])) < .008) & (pt[:, 0] > c['p'].min() - .01) & (pt[:, 0] < c['p'].max() + .01))
            vs += [tuple(x) for x in pt[lim]]
            r_ = delaunay_2d_cdt([Vector(v) for v in vs], es, loop, 1, 1e-5)
            X = np.array([tuple(v) for v in r_[0]])
            T = np.array(r_[2])
            T = T[in_poly(X[T].mean(1), I)]        # only what lies in the plank (trench lines run on past it)
            # winding
            a_ = X[T]
            ar = (a_[:, 1, 0] - a_[:, 0, 0]) * (a_[:, 2, 1] - a_[:, 0, 1]) - (a_[:, 1, 1] - a_[:, 0, 1]) * (a_[:, 2, 0] - a_[:, 0, 0])
            if ar.sum() < 0:
                T = T[:, ::-1]
            p, q = X[:, 0], X[:, 1]
            rr, th = np.hypot(p, q), np.arctan2(q, p)
            # face height: thicker towards the nave, adzed across, wind and cup, weathered deeper near the rim
            hgt = HT + .007 * (1 - rr / RW) + .0035 * n1(q * 3 + pl * 5, seed + 50 + face) * 1.0
            hgt += (np.abs((p / .095 + 1.4 * vnoise(np.stack([np.floor(q / .055) * 2.7, p * 2, 0 * p], 1), seed + 51 + pl)) % 1 * 2 - 1) - .5) * .0036
            hgt += .0022 * fbm(np.stack([q * 28, p * 6, 0 * p + pl], 1), seed + 52 + face) - .004 * sst(.40, .45, rr)
            hgt += lift[pl] * face
            col = tn[pl] * (1 + .17 * fbm(np.stack([p * 4, q * 11, 0 * p + pl], 1), seed + 53 + face) + .10 * vnoise(np.stack([p * 2.5, q * 60, 0 * p], 1), seed + 54))[:, None]
            dk = np.zeros(len(X))
            for c in cr:
                o = np.argsort(c['p'])
                inside = (p >= c['p'].min() - 1e-6) & (p <= c['p'].max() + 1e-6)
                f = np.clip(1 - np.abs(q - np.interp(p, c['p'][o], c['qq'][o])) / np.interp(p, c['p'][o], c['w'][o]), 0, 1) * inside
                hgt -= f * np.interp(p, c['p'][o], c['d'][o])
                dk = np.maximum(dk, f)
            for bi, (bp, bs) in enumerate(bat):
                ln = lens[bi * 2 + (face < 0)]
                u = np.abs(p - bp - bs * q)
                ins = (u < BW + .0031) & (q > ln[0] - .0045) & (q < ln[1] + .0045)
                hgt = np.where(ins, HT - .013, hgt)
                dk = np.maximum(dk, ins * .75)
                near = np.exp(-np.maximum(u - BW, 0) / .012) * (q > ln[0] - .02) * (q < ln[1] + .02)
                col = col * (1 - .22 * near)[:, None]
            # weather streaks and road dirt: dust towards the rim, grease and damp round the nave
            col = col * (1 - .80 * dk)[:, None]
            md = np.clip(mudf(th, rr) * .95, 0, .9)[:, None] * np.clip(.72 + .75 * fbm(np.column_stack([p * 13, q * 13, 0 * p]), seed + 80), 0, 1)[:, None]
            jd = np.minimum(np.abs(q - joint(0, p)), np.abs(q - joint(1, p)))
            md = np.maximum(md, (np.exp(-jd / .011) * .75 * sst(.10, .22, rr))[:, None])
            col = col * (1 - md) + np.array([.80, .62, .43]) * .80 * md
            sa2 = math.atan2(-gq[2], -gp[2])
            gr = np.clip(np.exp(-np.maximum(rr - .095, 0) / .028) * (1 + .3 * (face > 0)) + .75 * np.exp(-((th - sa2 + np.pi) % (2 * np.pi) - np.pi) ** 2 / .10) * np.exp(-np.maximum(rr - .09, 0) / .075), 0, 1.2)[:, None] * (.75 + .5 * vnoise(np.column_stack([p * 25, q * 25, 0 * p]), seed + 81))[:, None]
            col = col * np.clip(1 - .66 * gr * np.array([.88, 1., 1.10]), .16, 1)
            V = W3(p, q, face * hgt)
            f = T if (face > 0) != flip else T[:, ::-1]
            uv = w_uv(q - q0 if face > 0 else q1 - q, p, win + np.array([0, 0 if face > 0 else .37]), age_, gs_)
            G(node, wm).add(V, [f], [uv[f]], np.clip(col, .02, 1))
            # boundary loop of the finished face
            ed = {}
            for t in T:
                for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                    if (b, a) in ed:
                        del ed[(b, a)]
                    else:
                        ed[(a, b)] = 1
            nx_ = {}
            for a, b in ed:
                nx_.setdefault(a, []).append(b)
            best = []                              # the longest simple loop is the plank's outline
            while nx_:
                walk = [next(iter(nx_))]
                while True:
                    o = nx_.get(walk[-1])
                    if not o:
                        break
                    b = o.pop()
                    if not o:
                        del nx_[walk[-1]]
                    if b in walk:
                        k = walk.index(b)
                        if len(walk) - k > len(best):
                            best = walk[k:]
                        walk = walk[:k + 1]
                    else:
                        walk.append(b)
            lp = best
            assert len(lp) > .8 * len(I), (len(lp), len(I))
            lp = np.array(lp)
            loops[face] = (X[lp], hgt[lp], col[lp], V[lp])
        # edge: bevel row out to the true outline, then across the thickness, stitched between the two faces
        rows = []
        for face in (1, -1):
            x2, hg, cl, v3 = loops[face]
            t2 = unit(np.roll(x2, -1, 0) - np.roll(x2, 1, 0))
            nn = np.column_stack([t2[:, 1], -t2[:, 0]])
            d2 = np.abs(x2[:, None] - I[None]).sum(2).argmin(1)
            b = bev[d2]
            o2 = x2 + nn * b[:, None]
            zz = hg - b * R.uniform(.6, 1.3)
            rows.append((x2, hg * face, o2, zz * face, cl, nn, b))
        def side_uv(xy, w, nn):
            """end grain where the edge cuts the fibres, long grain where it runs with them"""
            return e_uv(xy[:, 1], w, egc), w_uv(w + .11, xy[:, 0], win, age_, gs_)
        def emit(A2, wa, na, ca, B2, wb, nb, cb, quads):
            V = np.vstack([W3(A2[:, 0], A2[:, 1], wa), W3(B2[:, 0], B2[:, 1], wb)])
            xy, w, nn = np.vstack([A2, B2]), np.concatenate([wa, wb]), np.vstack([na, nb])
            ue, ul = side_uv(xy, w, nn)
            f = np.asarray(quads)
            endg = np.abs(nn[f][..., 0].mean(1)) > .42
            if flip:
                f = f[:, ::-1]
            C = np.vstack([ca, cb])
            for m_, k, u in ((endg, 'misc', ue), (~endg, wm, ul)):
                if m_.any():
                    G(node, k).add(V, [f[m_]], [u[f[m_]]], np.clip(C, .02, 1))
        for (x2, z0, o2, z1, cl, nn, b), sg in zip(rows, (1, -1)):
            n = len(x2)
            i = np.arange(n)
            j = (i + 1) % n
            q = np.stack([i, i + n, j + n, j], 1)
            emit(x2, z0, nn, cl * .95, o2, z1, nn, cl * .80, q if sg > 0 else q[:, ::-1])
        (_, _, oa, za, ca_, na, _), (_, _, ob, zb, cb_, nb, _) = rows
        la = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([oa, oa[:1]]), axis=0), axis=1))])
        lb = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([ob, ob[:1]]), axis=0), axis=1))])
        la, lb = la / la[-1], lb / lb[-1]
        i = j = 0
        tri = []
        n, m = len(oa), len(ob)
        while i < n or j < m:
            if j >= m or (i < n and la[i + 1] <= lb[j + 1]):
                tri.append((i % n, n + j % m, (i + 1) % n))
                i += 1
            else:
                tri.append((i % n, n + j % m, n + (j + 1) % m))
                j += 1
        emit(oa, za, na, ca_ * .78, ob, zb, nb, cb_ * .78, np.array(tri))
    # battens in their trenches, pegged through
    for bi, (bp, bs) in enumerate(bat):
        for face in (1, -1):
            q0, q1 = lens[bi * 2 + (face < 0)]
            th = R.uniform(.019, .024)
            qs = np.linspace(q0, q1, 5)
            P = W3(bp + bs * qs + R.normal(0, .0015, 5), qs, np.full(5, face * (HT - .013 + th)) + face * .003 * np.sin(qs * 5 + bi))
            board(node, P, ax * face, lambda t: BW * (1 - .10 * np.abs(t - .5) * 2), th, aged(*(('ash', .85), ('red', 1.05), ('silver', .95), ('honey', .85))[(bi + (sgn > 0) * 2 + (face < 0)) % 4]), cracks=crack_list(3, .6, [2, 2, 1, 3], .95), rad=.007, nx=3 if face > 0 else 1, ny=1, nb=1, step=.055 if face > 0 else .09, facet=.0032, ragged=.004, chips=4, rough=1.2)
            for q in (-.255, -.18, -.09, .085, .19, .25)[::1 if face > 0 else 2]:
                q = q + R.normal(0, .006)
                p = bp + bs * q + R.uniform(-.012, .012)
                peg(node, W3(np.array(p), np.array(q), np.array(face * (HT - .013 + 2 * th - .001))), ax * face, .0140, R.uniform(.003, .010), base=aged('old', R.uniform(.62, .85)))
    # nave: a section of trunk, axed round, driven through; its bore worn oval and greasy, its face checked
    n = 30
    TAU_ = 2 * np.pi * .096 / n
    a = np.arange(n) / n * 2 * np.pi
    cks = [(k * .9 + R.uniform(-.3, .3), R.uniform(.6, 1.) if k % 3 else 1.6, R.uniform(.06, .11)) for k in range(7)]
    prof = [(-.052, .050, 0), (-.054, .080, 0), (-.046, .088, 1), (.0, .108, 1), (.044, .112, 1), (.066, .104, 1), (.098, .093, 1), (.110, .087, 1), (.1165, .077, 2), (.1175, .062, 2), (.1170, .049, 2), (.1150, .0435, 3), (.108, .0410, 3), (.086, .0400, 3), (.030, .0395, 3)]
    V, C, k = np.empty((len(prof), n, 3)), np.empty((len(prof), n, 3)), len(prof)
    bt = np.array(TINT['old']) * np.array([1.0, .93, .82]) * R.uniform(.88, 1.0)
    sa_ = math.atan2(-gq[2], -gp[2])               # local angle that points down: grease runs that way
    ring = []
    for i, (w, r, kind) in enumerate(prof):
        r = np.full(n, r)
        w = np.full(n, w)
        if kind < 3:
            r = r * (1 + .035 * vnoise(np.stack([np.cos(a) * 2, np.sin(a) * 2, 0 * a + i * .6], 1), seed + 90)) 
            fa = (a + .10 * n1(a * 1.5, seed + 95)) % (2 * np.pi / 10) - np.pi / 10            # ten axe-cut flats, worn round on the edges
            r = np.minimum(r, r.mean() * (np.cos(np.pi / 10) * 1.004) / np.cos(fa) * (1 + .018 * n1(a * 1.6 + i * .8, seed + 96)))
        if kind == 3 and i < 13:
            r = r + .0015 * np.clip(n1(a * 5, seed + 91), 0, 1)
        w = w + (.0025 * n1(a * 4 + i, seed + 92) if kind in (2, 3) else 0)
        dk = np.zeros(n)
        for c, d, l in cks:                        # radial checks, deepest at the face
            da = np.abs((a - c + np.pi) % (2 * np.pi) - np.pi)
            f = np.clip(1 - da / .10, 0, 1) * d * np.clip((w - .112 + l) / l, 0, 1) * (kind in (1, 2))
            if kind == 1:
                r = r - f * .007
                f = f * .55
            else:
                w = w - f * .016 * np.clip((r - .052) / .02, 0, 1)
            dk = np.maximum(dk, np.minimum(f * .85, .9))
        aa = a.copy()
        V[i] = W3(r * np.cos(aa), r * np.sin(aa), w)
        g_ = {0: .3, 1: 0., 2: np.clip((.062 - r) / .014, 0, 1), 3: 1.}[kind] * np.ones(n)
        g_ = np.clip(g_ + ((.9 if kind == 2 else .7 * (w > .05)) * np.clip(np.cos(a - sa_) * 1.6 - .75, 0, 1)) + .25 * n1(a * 6 + i, seed + 93) * (kind == 2), 0, 1)
        c = bt * (1 + .13 * vnoise(np.stack([np.cos(a) * 5, np.sin(a) * 5, w * 30], 1), seed + 94))[:, None] * (1 - dk)[:, None]
        C[i] = c * (1 - g_[:, None]) + c * np.array([.30, .22, .15]) * g_[:, None] * (.6 if i > 12 else 1)          # old fat and road dust, dark brown
        ring.append(r)
    wn = R.random(2)
    for i in range(k - 1):
        kind = max(prof[i][2], prof[i + 1][2]) if i > 0 else 2
        u = np.arange(n)
        uu = (u + 1) % n
        X = np.vstack([V[i], V[i + 1]])
        f = np.stack([u, uu, uu + n, u + n], 1)
        f = f if flip else f[:, ::-1]
        f = f[:, ::-1]
        if kind == 2:
            uv = e_uv(np.concatenate([ring[i] * np.cos(a), ring[i + 1] * np.cos(a)]), np.concatenate([ring[i] * np.sin(a), ring[i + 1] * np.sin(a)]), (.004, .006))[f]
        else:
            al = np.array([prof[i][0], prof[i + 1][0]])
            q_ = np.concatenate([u, u]) * TAU_
            q_ = np.where(True, q_, q_)
            base = np.stack([w_uv(u * TAU_, 0 * u + al[0], wn), w_uv((u + 1) * TAU_, 0 * u + al[0], wn), w_uv((u + 1) * TAU_, 0 * u + al[1], wn), w_uv(u * TAU_, 0 * u + al[1], wn)], 1)
            uv = base if (f[0, 0] == u[0] or False) else base
            order = np.stack([u, uu, uu + n, u + n], 1)
            idx = np.argmax(f[:, :, None] == order[:, None, :], axis=2)
            uv = np.take_along_axis(base, idx[..., None], 1)
        G(node, 'misc' if kind == 2 else 'wood').add(X, [f], [uv], np.clip(np.vstack([C[i], C[i + 1]]), .02, 1))
    a_b = np.linspace(0, 2 * np.pi * 3.05, 74)     # three turns of wet-laid rawhide cord keep the nave from splitting
    rb = np.interp(np.full(74, .078) + a_b / (2 * np.pi) * .0098, [.066, .098, .110], [.104, .093, .087]) + .0035
    tube(node, W3(rb * np.cos(a_b), rb * np.sin(a_b), .074 + a_b / (2 * np.pi) * .0098), .0052, np.array([.80, .66, .48]), 'hide', sides=5)
    # mud packed into the joints, sunk or proud of the planks, and grit pressed into the crust
    for k in (0, 1):
        for face in (1, -1) if k == 0 else (1,):
            for sg in (1, -1):
                p = sg * np.linspace(.13, .425, 13)
                q = joint(k, p)
                fill = np.clip(.55 + .8 * n1(p * 11, seed + 110 + k + face) + .9 * (np.abs(p) - .28) / .15, 0, 1)
                wd = gapw(k, p) + .003 + .006 * fill * (.6 + .6 * n1(p * 33, seed + 112))
                zc = HT - .012 + .0165 * fill
                X = np.stack([W3(p, q - wd, face * (zc - .006)), W3(p, q - wd * .3, face * zc), W3(p, q + wd * .4, face * (zc - .0005)), W3(p, q + wd, face * (zc - .006))], 1)
                i, j = (v.ravel() for v in np.meshgrid(np.arange(12), np.arange(3), indexing='ij'))
                f = np.stack([i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4], 1)
                uv = m_uv(np.repeat(np.abs(p), 4) + .3 * k, np.tile([0, .008, .016, .024], 13))
                f = f if ((face > 0) != flip) == (sg > 0) else f[:, ::-1]
                G(node, 'misc').add(X.reshape(-1, 3), [f], [uv[f]], np.clip(np.array([.62, .53, .43]) * (.8 + .3 * vnoise(X.reshape(-1, 3) * 40, 3))[:, None], .02, 1))
    ico = np.array([[0, 0, 1], [.9, 0, .4], [.28, .85, .4], [-.72, .52, .4], [-.72, -.52, .4], [.28, -.85, .4], [.72, .52, -.4], [-.28, .85, -.4], [-.9, 0, -.4], [-.28, -.85, -.4], [.72, -.52, -.4], [0, 0, -1]])
    itri = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5], [0, 5, 1], [1, 6, 2], [2, 7, 3], [3, 8, 4], [4, 9, 5], [5, 10, 1], [2, 6, 7], [3, 7, 8], [4, 8, 9], [5, 9, 10], [1, 10, 6], [6, 11, 7], [7, 11, 8], [8, 11, 9], [9, 11, 10], [10, 11, 6]])
    for _ in range(11):
        a_, on = R.uniform(0, 2 * np.pi), R.random() < .45
        rs = R.uniform(.004, .0105)
        rr_ = RW - .010 if on else R.uniform(.37, .43)
        c_ = W3(np.array(rr_ * math.cos(a_)), np.array(rr_ * math.sin(a_)), np.array(R.uniform(-.025, .025) if on else HT + .001))
        X = c_ + (ico * (1 + R.normal(0, .16, (12, 1)))) @ np.linalg.qr(R.normal(size=(3, 3)))[0] * rs * [1, .8, .7]
        if np.einsum('ij,ij->', X[itri[:, 0]] - c_, np.cross(X[itri[:, 1]] - c_, X[itri[:, 2]] - c_)) < 0:
            tr = itri[:, ::-1]
        else:
            tr = itri
        uv = e_uv(X[:, 0] - c_[0], X[:, 1] - c_[1], (.12, .1))
        G(node, 'misc').add(X, [tr], [uv[tr]], np.array([.80, .77, .74]) * R.uniform(.55, 1.2))
    # dried mud: a crust with its own thickness over the tread and up both faces, broken away in places
    ns = 92
    th = np.linspace(0, 2 * np.pi, ns, endpoint=False)
    dn = math.atan2(-gq[2], -gp[2])
    cols = [(.290, HT + .001, 1), (.325, HT, 1), (.357, HT, 1), (.385, HT, 1), (.410, HT - .001, 1), (.434, HT - .003, 1), (.4455, HT - .010, 1.0), (.4475, .013, .7), (.4475, -.012, .7), (.4455, -HT + .010, 1.), (.434, -HT + .003, 1), (.410, -HT + .001, 1), (.375, -HT, 1), (.325, -HT - .001, 1)]
    X = np.empty((len(cols), ns, 3))
    TT = np.empty((len(cols), ns))
    for i, (r, w, amt) in enumerate(cols):
        pp, qq = r * np.cos(th), r * np.sin(th)
        pl = np.where(qq < joint(0, pp), 0, np.where(qq > joint(1, pp), 2, 1))
        rt = np.choose(pl, [rad(th, k) for k in range(3)])
        on = r > .44
        r2 = np.where(on, rt - (RW - .003 - r), np.minimum(r, rt - .012))
        wh = np.cos(th - dn)
        z = np.stack([pp * 16, qq * 16, 0 * th + w * 30], 1)
        t = (.62 * fbm(z, seed + 100, 3) if on else .60 * fbm(z * .55, seed + 100, 2)) + .42 * vnoise(z * .3, seed + 101) + .10 * wh + (0 if on else .06 - .62 * max(0, .43 - r) / .1)
        t = t + (.10 if on else .06)
        t = np.clip(np.clip(t, -.35, .7) * .013 * amt * (1 + .30 * vnoise(z * 2.3, seed + 102)), -.0035, None)      # thins out to nothing: a feathered edge
        TT[i] = t
        rr2, ww = r2.copy(), np.full(ns, float(w))
        if on:
            rr2 = r2 + t * (.75 if abs(w) > .02 else 1)
            ww = ww + np.sign(w) * t * (.6 if abs(w) > .02 else 0)
        else:
            ww = ww + np.sign(w) * t
        X[i] = W3(rr2 * np.cos(th), rr2 * np.sin(th), ww)
    i, j = (q.ravel() for q in np.meshgrid(np.arange(len(cols) - 1), np.arange(ns), indexing='ij'))
    jj = (j + 1) % ns
    f = np.stack([i * ns + j, i * ns + jj, (i + 1) * ns + jj, (i + 1) * ns + j], 1)
    f = f[(TT.ravel()[f] > 0).any(1)]
    prof_l = np.concatenate([[0], np.cumsum([math.hypot(cols[k + 1][0] - cols[k][0], cols[k + 1][1] - cols[k][1]) for k in range(len(cols) - 1)])])
    fi, fj = f // ns, f % ns
    fj = np.where((fj == 0) & (fj.max(1, keepdims=True) == ns - 1), ns, fj)
    arc_ = fj * (2 * np.pi * RW / ns)
    uv = m_uv(arc_, prof_l[fi])
    # keep each face on one side of the mirror fold
    bad = np.ptp(uv[..., 0], axis=1) > .4
    c = np.array([.70, .60, .49]) * (1 + .20 * fbm(X.reshape(-1, 3) * 9, seed + 103))[:, None] * (.84 + 10 * np.clip(TT.ravel(), 0, .015))[:, None]
    f = f if not flip else f[:, ::-1]
    uv = uv if not flip else uv[:, ::-1]
    f, uv = f[:, ::-1], uv[:, ::-1]
    G(node, 'misc').add(X.reshape(-1, 3), [f], [uv], np.clip(c, .02, 1))
    return ax


def straw():
    """Left from the last load: a thin scatter, thick where it slid down against the head board, chaff in the gaps."""
    t = bvh([BODY])
    n = 0
    while n < 270:
        x = 1.585 - R.exponential(.34)
        y = R.uniform(-.48, .48)
        if x < .02 or (R.random() > .35 + .65 * (vnoise(np.array([[x * 4, y * 4, 5.]]), 3)[0] > -.05)):
            continue
        h = t.ray_cast(Vector((x, y, 1.0)), Vector((0, 0, -1)))
        if h[0] is None or h[0].z < FLOOR - .01:
            continue
        pile = .035 * np.exp(-(1.585 - x) / .16) * (1 + vnoise(np.array([[y * 5, 1., 2.]]), 9)[0])
        z = h[0].z + .0016 + R.random() * (.004 + pile)
        a = R.uniform(0, np.pi)
        ln = R.choice([R.uniform(.012, .04), R.uniform(.05, .22)], p=[.42, .58])
        d = np.array([math.cos(a), math.sin(a), R.normal(0, .05) + pile * R.uniform(-1, 2.5)])
        e = np.array([x, y, z]) + d * ln
        if e[0] > 1.592 or abs(e[1]) > .492 or e[0] < -.06:
            continue
        c = np.array([1., .93, .74]) * R.uniform(.55, 1.)
        blade(BODY, [x, y, z], d, ln, R.uniform(.0011, .0024), c, bend=R.uniform(-.1, .5))
        n += 1


# ---------------------------------------------------------------- build
def tris(): return sum(len(f) * (f.shape[1] - 2) for g in GEO.values() for f in g.f)


def timed(fn, *a):
    t0 = tris()
    x = fn(*a)
    print('PART', fn.__name__, tris() - t0)
    return x


timed(poles)
timed(axle)
timed(bed)
ROLL = -TILT0 + .07                     # the bows hang when the cart stands on its legs
timed(legs)
timed(yoke, ROLL)
timed(lashings)
timed(yoke_lash)
timed(straw)
WH = {}
for name, sgn, turn, tilt, ages in (('left', 1, math.radians(71), (-.062, .012), (('red', 1.05), ('old', .92), ('dark', 1.3))), ('right', -1, math.radians(-27), (-.020, -.030), (('dark', 1.35), ('old', .97), ('red', 1.1)))):
    WH[name] = (timed(wheel, f'era2_cart_mv_wheel_{name}_LOD0', sgn, turn, tilt, ages), np.array([AX, sgn * TRK, RW]))


def allv(node): return np.vstack([np.vstack(g.v) for (n, m), g in GEO.items() if n == node])


# rest pose: tip the body about the axle until the yoke or bows meet the ground the wheels stand on
def tipped(v, a):
    c, s = math.cos(a), math.sin(a)
    x, y, z = v[:, 0] - AX, v[:, 1], v[:, 2] - RW
    v = np.column_stack([v[:, 0], y * math.cos(LEAN) - z * math.sin(LEAN), v[:, 2]])
    z = y * math.sin(LEAN) + z * math.cos(LEAN)
    return np.column_stack([AX + x * c + z * s, v[:, 1], RW - x * s + z * c])


body = np.vstack([allv(BODY), allv(YOKE)])
wz = {n: allv(f'era2_cart_mv_wheel_{n}_LOD0') + WH[n][1] for n in WH}
LEAN = 0.                      # two worn wheels are never the same height: the cart leans until both stand
for _ in range(6):
    g2 = {n: tipped(v, TILT0)[:, 2].min() for n, v in wz.items()}
    LEAN += (g2['right'] - g2['left']) / (2 * TRK)
lo_, hi_ = 0., .5
for _ in range(40):
    mid = (lo_ + hi_) / 2
    g0 = min(tipped(v, mid)[:, 2].min() for v in wz.values())
    lo_, hi_ = (mid, hi_) if tipped(body, mid)[:, 2].min() > g0 + .003 else (lo_, mid)
TILT = lo_
GROUND = min(tipped(v, TILT)[:, 2].min() for v in wz.values())
print('ROLL', round(math.degrees(ROLL), 1), round(math.degrees(ROLLED[0]), 1), 'low: yoke', round(tipped(allv(YOKE), TILT)[:, 2].min() - GROUND, 4), 'body', round(tipped(allv(BODY), TILT)[:, 2].min() - GROUND, 4))
print('TILT', round(math.degrees(TILT), 2), 'GROUND', round(GROUND, 4), {n: round(float(tipped(v, TILT)[:, 2].min()), 4) for n, v in wz.items()})

WD, WN, WQ, WHH = wood_map()
MD, MN, MQ = misc_map(WD, WHH)
MAPS = {'wood': save('cart_oak', WD, WN, WQ), 'misc': save('cart_endgrain_mud_rope', MD, MN, MQ)}


def material(name, maps, rough=1., bump=1.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']

    def im(k):
        x = N.new('ShaderNodeTexImage')
        x.image = bpy.data.images.load(maps[k])
        if k != 'diff':
            x.image.colorspace_settings.name = 'Non-Color'
        return x
    vc = N.new('ShaderNodeVertexColor')
    vc.layer_name = 'Col'
    mx = N.new('ShaderNodeMix')
    mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
    mx.inputs[0].default_value = 1
    L.new(im('diff').outputs[0], mx.inputs[6])
    L.new(vc.outputs[0], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs['Base Color'])
    s = N.new('ShaderNodeSeparateColor')
    L.new(im('orm').outputs[0], s.inputs[0])
    if rough != 1:
        ml = N.new('ShaderNodeMath')
        ml.operation = 'MULTIPLY'
        ml.inputs[1].default_value = rough
        L.new(s.outputs[1], ml.inputs[0])
        L.new(ml.outputs[0], b.inputs['Roughness'])
    else:
        L.new(s.outputs[1], b.inputs['Roughness'])
    L.new(s.outputs[2], b.inputs['Metallic'])
    n = N.new('ShaderNodeNormalMap')
    n.inputs['Strength'].default_value = bump
    L.new(im('nor').outputs[0], n.inputs['Color'])
    L.new(n.outputs[0], b.inputs['Normal'])
    b.inputs['Specular IOR Level'].default_value = .22
    m.use_backface_culling = False
    return m


MATS = {'wood': material('weathered_oak', MAPS['wood'], 1., 1.25), 'fresh': material('newer_oak', MAPS['wood'], .92, .8), 'polish': material('worn_smooth_oak', MAPS['wood'], .78, .6), 'misc': material('endgrain_mud_rope_straw', MAPS['misc'])}


def to_mesh(name, parts, pivot):
    V, C, S_, I_, U, M_ = [], [], [], [], [], []
    n = 0
    for mat, g in parts:
        V.append(np.vstack(g.v))
        C.append(np.vstack(g.c))
        for f, u in zip(g.f, g.uv):
            S_.append(np.full(len(f), f.shape[1]))
            I_.append((f + n).ravel())
            U.append(u.reshape(-1, 2))
            M_.append(np.full(len(f), list(MATS).index(mat)))
        n += len(V[-1])
    V, C, S_, I_, U, M_ = np.vstack(V), np.vstack(C), np.concatenate(S_), np.concatenate(I_), np.vstack(U), np.concatenate(M_)
    _, first, inv = np.unique(np.round(V, 5), axis=0, return_index=True, return_inverse=True)     # weld joined skins
    V, C, I_ = V[first], C[first], inv.ravel()[I_]
    V = V - pivot
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype('f').ravel())
    me.loops.add(len(I_))
    me.loops.foreach_set('vertex_index', I_.astype('i'))
    me.polygons.add(len(S_))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(S_)[:-1]]).astype('i'))
    for k in MATS:
        me.materials.append(MATS[k])
    me.polygons.foreach_set('material_index', M_.astype('i'))
    me.update(calc_edges=True)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.astype('f').ravel())
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', np.column_stack([C, np.ones(len(C))]).astype('f').ravel())
    me.color_attributes.active_color = ca
    me.polygons.foreach_set('use_smooth', [True] * len(S_))
    me.validate()
    me.set_sharp_from_angle(angle=math.radians(38))
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


root = bpy.data.objects.new(ID, None)
sc.collection.objects.link(root)
YO = .80                                    # exported frame: tail corner at the origin, as the old recipe (y 0..1.6)
TRI, OBJ = {}, {}
for node in dict.fromkeys(k[0] for k in GEO):
    piv = np.zeros(3)
    for n in WH:
        if f'wheel_{n}_' in node:
            piv = np.zeros(3)                # wheel vertices are already about their own centre
    if node == YOKE:
        piv = YC
    o = to_mesh(node, [(m, g) for (nd, m), g in GEO.items() if nd == node], piv)
    o.location = piv + np.array([0, YO, 0])
    for n in WH:
        if f'wheel_{n}_' in node:
            o.location = WH[n][1] + np.array([0, YO, 0])
    o.parent = root
    OBJ[node] = o
    TRI[node] = sum(len(p.vertices) - 2 for p in o.data.polygons)
print('TRIS', sum(TRI.values()), TRI)


def hinge(n):
    ax, _ = WH[n]
    a = ax * (-1 if ax[1] > 0 else 1)
    r3 = lambda v: [round(float(x), 4) for x in v]
    return json.dumps({'panel': f'wheel_{n}', 'kind': 'wheel', 'axis_blender': r3(a), 'axis_gltf': r3([a[0], a[2], -a[1]]), 'open_deg': None, 'rest': 'shut', 'slide_gltf': None, 'roll': True, 'R_m': round(RW - GROUND, 4), 'steer_axis_gltf': None, 'steer_offset_gltf': None, 'suspended': False, 'bump_gltf': [0.0, 1.0, 0.0], 'phase': None})


for n in WH:
    OBJ[f'era2_cart_mv_wheel_{n}_LOD0']['tw_hinge'] = hinge(n)
OBJ[YOKE]['tw_yoke'] = json.dumps({'kind': 'yoke', 'axis_blender': [0, 1, 0], 'axis_gltf': [0, 0, -1], 'hitched_deg': round(-math.degrees(ROLLED[0]), 2), 'note': 'rest = cart on its prop legs, bows hanging; turn by hitched_deg about its own length when hitched so the bows still hang'})

SHARE = {1: {'body': .235, 'wheel': .26, 'yoke': .26}, 2: {'body': .058, 'wheel': .075, 'yoke': .085}}
cnt = {1: 0, 2: 0}
for node, o in list(OBJ.items()):
    kind = 'wheel' if 'wheel' in node else 'yoke' if 'yoke' in node else 'body'
    for lv in (1, 2):
        q = o.copy()
        q.data = o.data.copy()
        q.name = node.replace('LOD0', f'LOD{lv}')
        sc.collection.objects.link(q)
        m = q.modifiers.new('d', 'DECIMATE')
        m.ratio = SHARE[lv][kind]
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        q.modifiers.clear()
        q.data = me
        me.name = q.name
        me.set_sharp_from_angle(angle=math.radians(50))
        me.color_attributes.active_color_index = 0
        cnt[lv] += sum(len(p.vertices) - 2 for p in me.polygons)
print('LODS', cnt)

# root: the tip about the axle, resting on z = 0
for n in WH:                     # winding check: wheel skins must face out
    me = OBJ[f'era2_cart_mv_wheel_{n}_LOD0'].data
    ax = WH[n][0]
    N_ = np.empty(len(me.polygons) * 3, 'f')
    C_ = N_.copy()
    A_ = np.empty(len(me.polygons), 'f')
    me.polygons.foreach_get('normal', N_), me.polygons.foreach_get('center', C_), me.polygons.foreach_get('area', A_)
    N_, C_ = N_.reshape(-1, 3), C_.reshape(-1, 3)
    w, nw = C_ @ ax, N_ @ ax
    rv = C_ - np.outer(w, ax)
    rr = np.linalg.norm(rv, axis=1)
    f_ = (np.abs(nw) > .9) & (rr > .12) & (np.abs(w) > .03)
    e_ = (np.abs(nw) < .5) & (rr > .435) & (np.abs(w) < .03)
    b_ = (rr < .12) & (np.abs(nw) < .5) & (rr > .08) & (w > .05)
    out_ = (N_ * rv).sum(1)
    print('WINDING', n, 'faces', round(float(A_[f_ & (nw * w > 0)].sum() / A_[f_].sum()), 3), 'rim', round(float(A_[e_ & (out_ > 0)].sum() / A_[e_].sum()), 3), 'nave', round(float(A_[b_ & (out_ > 0)].sum() / A_[b_].sum()), 3))
root.rotation_euler = (LEAN, TILT, 0)
c_, s_ = math.cos(TILT), math.sin(TILT)
p0 = np.array([AX, 0, RW])
p1 = np.array([AX, YO * math.cos(LEAN) - RW * math.sin(LEAN), YO * math.sin(LEAN) + RW * math.cos(LEAN)])     # the axle's middle after the lean
root.location = (AX - (p1[0] * c_ + p1[2] * s_), YO - p1[1], RW - GROUND - (-p1[0] * s_ + p1[2] * c_))

lev = np.vstack([body] + list(wz.values()))
dim = lev.max(0) - lev.min(0)
r4 = lambda v: [round(float(x), 4) for x in v]
hitch = r4([YX, YO, YC[2]])
feats = [{'name': 'yoke', 'kind': 'control', 'pos_m': hitch, 'ok': True, 'issues': [], 'does': 'the yoke rests on the oxen necks, tied by rawhide'},
         {'name': 'axle', 'kind': 'control', 'pos_m': r4([AX, YO + .78, RW]), 'ok': True, 'issues': [], 'does': 'wheels turn on the fixed axle; greased with fat'}]
mass, com = 185., r4([1.12, YO, .60])
load, sit = r4([AX, YO, FLOOR + .034]), r4([1.35, YO, FLOOR + .034])
root['vehicle'] = json.dumps({'id': ID, 'name': 'two-wheeled plank-wheel cart', 'kind': 'wheeled'})
root['physics'] = json.dumps({'mass_kg': mass, 'com_m': com, 'density': 700, 'colliders': [{'shape': 'box', 'centre': r4((lev.max(0) + lev.min(0)) / 2 + [0, YO, 0]), 'size': r4(dim)}], 'frame': 'glTF y-up after export; length along x, corner at origin'})
root['function'] = json.dumps({'how': 'rolls', 'wheels_down': True, 'hitch_m': hitch[2], 'payload_kg': 400.0, 'features': feats})
root['use_points'] = json.dumps([{'kind': 'load', 'pos_m': load}, {'kind': 'sit', 'pos_m': sit}, {'kind': 'hitch', 'pos_m': hitch}])
root['features'] = json.dumps(feats)
root['fit'] = json.dumps({'form': 'cart_real', 'scale': 1.0, 'size_m': r4(dim), 'bbox_spec': [4.2, 1.6, 1.15], 'mass_kg': mass, 'mass_spec': 180.0, 'com_m': com})
root['tw'] = json.dumps({'kind': 'vehicle', 'type': 'cart', 'uses': [{'use': 'carry', 'pos_m': load, 'from': 'load'}, {'use': 'place', 'pos_m': load, 'from': 'load'}, {'use': 'sit', 'pos_m': sit, 'from': 'sit'}, {'use': 'pull', 'pos_m': hitch, 'from': 'hitch'}],
                         'features': ['axle', 'yoke'], 'contents': [], 'feature_detail': feats,
                         'movers': [{'name': f'wheel_{n}', 'kind': 'wheel', 'pivot_m': r4(WH[n][1] + [0, YO, 0]), 'axis': r4(WH[n][0] * (-1 if WH[n][0][1] > 0 else 1)), 'open_deg': None, 'rest': 'shut', 'slide_m': None} for n in ('right', 'left')],
                         'use_pose': {'pivot_m': r4([AX, YO, RW]), 'axis': [0, 1, 0], 'deg': round(-math.degrees(TILT), 2), 'note': 'rest = shafts on the ground; turn by deg about the axle to lift them to the animal'},
                         'sources': 'Poly Haven CC0 scans; original geometry from cart_real.py'})
print('SIZE level', dim.round(3))
for o in sc.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE', export_image_format='AUTO', export_tangents=False)
try:
    import low_spec
    print('LOW_SPEC', low_spec.fix(OUT))
except Exception as ex:
    print('LOW_SPEC_FAIL', repr(ex)[:100])
print('CART_DONE', OUT, os.path.getsize(OUT))
