"""Deadstill fortress tower, 205 m tall and torn off at the foot: ds_tower + ds_tower_lod, one trim sheet, vertex colours.

  python ds_tower.py OUTDIR [--keeptex] [--geo]

glTF space: metres, y up, +z front, origin in its own middle (y -106..99). Forty storeys in 3.2 m bays. The texture is a
trim sheet of strips measured in metres: six window strips of 16 bays that all differ, so each storey takes its own strip
and offset and nothing repeats in view. Heights are painted in metres; stone, brick, rust, plaster are Poly Haven scans.
COLOR_0 carries what is too big for the sheet: occlusion between parts (ray cast here), tone per panel, rain, soot."""
import json, math, os, struct, subprocess, sys, io, multiprocessing
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../factory/real'))
import polyhaven as ph

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
T, SS = 2048, 2
A = np.array
FL = 3.7                                            # storey on the sheet
# ---------------------------------------------------------------- the sheet: name, px height, metres high, px x0, px wide, metres wide
CH = {}; _y = 0
for row in ([('fA', 140, FL, 0, 2048, 51.2)], [('fB', 140, FL, 0, 2048, 51.2)], [('fC', 140, FL, 0, 2048, 51.2)], [('fD', 140, FL, 0, 2048, 51.2)], [('fE', 140, FL, 0, 2048, 51.2)], [('fF', 140, FL, 0, 2048, 51.2)],
            [('ash', 280, 7.4, 0, 2048, 51.2)], [('con', 140, FL, 0, 2048, 51.2)], [('gir', 84, 1.5, 0, 2048, 36.)], [('pla', 120, 2.4, 0, 2048, 40.96)],
            [('room', 140, FL, 0, 1024, 25.6), ('rub', 140, 3.5, 1024, 1024, 25.6)], [('roof', 140, 3.5, 0, 768, 19.2), ('bri', 140, 3.5, 768, 512, 12.8), ('ban', 140, 3.2, 1280, 640, 16.), ('lens', 140, 1., 1920, 128, 1.)],
            [('red', 72, 1.8, 0, 2048, 51.2)], [('led', 48, .9, 0, 2048, 51.2)], [('top', 64, 1.6, 0, 2048, 51.2)], [('pip', 32, .8, 0, 2048, 51.2)], [('tri', 32, .4, 0, 2048, 36.)], [('cab', 24, .3, 0, 2048, 36.)], [('sla', 32, .8, 0, 2048, 51.2)]):
    for n, h, m, x, w, mw in row: CH[n] = dict(y=_y, h=h, m=m, x=x, w=w, mw=mw)
    _y += row[0][1]
assert _y == T
def atlas_uv(n, uv):
    c = CH[n]; uv = np.asarray(uv, float); e = .75
    return np.stack([(c['x'] + e + np.clip(uv[..., 0] / c['mw'], 0, 1) * (c['w'] - 2 * e)) / T, (c['y'] + c['h'] - e - np.clip(uv[..., 1] / c['m'], 0, 1) * (c['h'] - 2 * e)) / T], -1)

# ================================================================ TEXTURE
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def fb(n, seed, lo=2, hi=256, p=1.0):
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((n, n))); k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)); k[0, 0] = 1
    a = np.fft.ifft2(f * np.where((k >= lo) & (k <= hi), k ** -p, 0)).real; return (a - a.mean()) / a.std()
NZ = SC = None
def nz(i, u, v, per=2.):
    pu, pv = per if isinstance(per, tuple) else (per, per)
    return map_coordinates(NZ[i % 6], [(v / pv * 1024) % 1024, (u / pu * 1024) % 1024], order=1, mode='grid-wrap')
def tx(a, u, v, m=1.0): return np.stack([map_coordinates(SC[a][..., k], [(-v / m * 1024) % 1024, (u / m * 1024) % 1024], order=1, mode='grid-wrap') for k in range(3)], -1)
LIT = {}                                            # strip -> 16 brightnesses, known to the mesh builder

class Cv:
    def __init__(s, n):
        c = CH[n]; s.n = n; s.w, s.H = c['mw'], c['m']; W, H = c['w'] * SS, c['h'] * SS; s.rnd = np.random.default_rng(sum(map(ord, n)) * 7 + 3)
        s.ru, s.rv = W / s.w, H / s.H; s.U, s.V = np.meshgrid((np.arange(W) + .5) / s.ru, (H - np.arange(H) - .5) / s.rv)
        z = lambda v=0.: np.full(s.U.shape, float(v)); s.h = z(); s.rust = z(); s.soot = z(); s.void = z(); s.glass = z(); s.run = z(); s.dust = z(); s.red = z(); s.shade = z(1); s.col = np.zeros(s.U.shape + (3,)); s.rough = z(.85); s.metal = z(); s.glow = np.zeros(s.U.shape + (3,)); s.paint = z(); s.chip = z(1); s.o = s.rnd.random(2) * 40; s.x0 = 0
    def view(s, u0, u1):                            # work on a slice of the strip; done() puts it back
        s.full = {k: a for k, a in s.__dict__.items() if isinstance(a, np.ndarray) and a.ndim > 1}; a, b = max(0, int(u0 * s.ru)), min(s.U.shape[1], int(u1 * s.ru)); s.cut = slice(a, b); s.x0 = a; s.__dict__.update({k: v[:, a:b].copy() for k, v in s.full.items()})
    def done(s):
        for k, v in s.full.items(): v[:, s.cut] = getattr(s, k)
        s.__dict__.update(s.full); s.x0 = 0; del s.full
    def m(s, u0, v0, u1, v1, b=.02): return np.clip(np.minimum((u1 - u0) / 2 - abs(s.U - (u0 + u1) / 2), (v1 - v0) / 2 - abs(s.V - (v0 + v1) / 2)) / b + .5, 0, 1)
    def up(s, u0, v0, u1, v1, h, b=.02): m = s.m(u0, v0, u1, v1, b); s.h += h * m; return m
    def mix(s, c, m): c = np.asarray(c, float); s.col = s.col * (1 - m[..., None]) + (c if c.ndim == 3 else c[None, None]) * m[..., None]
    def riv(s, P, r=.045, h=.03, col=True):
        for u, v in P:
            i, j = u * s.ru - s.x0, (s.H - v) * s.rv; a, b = int(r * s.ru * 1.8) + 2, int(r * s.rv * 1.8) + 2; x0, x1, y0, y1 = max(0, int(i) - a), min(s.U.shape[1], int(i) + a), max(0, int(j) - b), min(s.U.shape[0], int(j) + b)
            if x0 >= x1 or y0 >= y1: continue
            d = np.hypot(s.U[y0:y1, x0:x1] - u, s.V[y0:y1, x0:x1] - v) / r; s.h[y0:y1, x0:x1] += h * np.sqrt(np.clip(1 - d * d, 0, 1)); s.shade[y0:y1, x0:x1] *= 1 - .35 * np.exp(-((d - 1.2) / .3) ** 2); s.rust[y0:y1, x0:x1] += np.exp(-((d - 1.1) / .4) ** 2) * s.rnd.random() * .5
    def row(s, u0, u1, v, pitch=.28, **k): s.riv([(u, v) for u in np.arange(u0, u1, pitch) + s.rnd.normal(0, .006)], **k)

def masonry(c, course, blk, seed, tone=1., joint=.022):
    """coursed blocks: every block its own piece of scan, tone and set; joints partly washed out"""
    r = np.random.default_rng(seed); k = np.floor(c.V / course).astype(int); f = c.V - k * course; U, V = c.U, c.V; nc = int(math.ceil(c.H / course)) + 1
    ids = np.zeros(U.shape); eu = np.zeros(U.shape)
    for i in range(nc):
        cuts = [0.]
        while cuts[-1] < c.w - blk * 1.6: cuts.append(cuts[-1] + blk * r.uniform(.6, 1.5))
        cuts = A(cuts + [c.w]); rowm = k == i; u = U[rowm]; j = np.searchsorted(cuts, u, 'right') - 1; ids[rowm] = i * 400 + j; eu[rowm] = np.minimum(u - cuts[j], cuts[np.minimum(j + 1, len(cuts) - 1)] - u)
    R = r.random((nc * 400 + 400, 5)); q = R[np.clip(ids.astype(int), 0, len(R) - 1)]; wob = .010 * nz(0, U, V, 1.3)
    e = np.minimum(np.minimum(f, course - f) + wob, eu + wob * .8); J = 1 - ss(joint * .5, joint * 1.8, e)
    ou, ov = U + q[..., 0] * 31, V + q[..., 1] * 31
    t1 = tx('concrete_wall_006', ou, ov, 3.); t2 = tx('grey_plaster_03', ov, ou, 2.2); g = (t1.mean(-1) / SC['concrete_wall_006'].mean() * .55 + t2.mean(-1) / SC['grey_plaster_03'].mean() * .45)
    cold, warm, dark = A([.375, .385, .385]), A([.405, .38, .335]), A([.27, .27, .27]); w = ss(.45, 1., q[..., 2])[..., None]; d = ss(.72, 1., q[..., 3])[..., None]
    b = (cold * (1 - w) + warm * w) * (1 - d * .55) + dark * d * .55; b = b * (g ** 1.25 * (.93 + .14 * q[..., 4]) * tone)[..., None]
    b = b * (1 - .24 * J * ss(-1.6, .6, nz(2, U, V, 3.3)))[..., None] ; c.col = b; c.h += .035 * (1 - J) + .018 * (q[..., 4] - .5) + .012 * (t2.mean(-1) - .5) + .012 * nz(3, U, V, 1.1) * (1 - J)
    c.rough[:] = .88; c.shade *= 1 - .25 * ss(.08, 0, f) * (R[:, 0].mean() > 0)
    st = ss(-.2, 1.6, nz(0, U, V, (9., 7.)) + .6 * nz(1, U, V, (1.2, 7.))); c.mix([.23, .225, .215], st * .42); c.mix([.45, .44, .41], ss(.9, 2.1, nz(4, U, V, (2.5, 5.))) * .30)
    return J

LINT = [.40, .385, .345]
def window(c, u0, v0, u1, v1, kind, lum=1., nx=2, ny=3, arch=False, frame=True):
    r = c.rnd; W, H = u1 - u0, v1 - v0; U, V = c.U, c.V
    if frame:                                       # dressed surround, sill and lintel
        L = c.m(u0 - .16, v0 - .02, u1 + .16, v1 + .26, .02); c.mix(A(LINT) * r.uniform(.8, 1.12), L * .75); c.h += .045 * L; S = c.up(u0 - .26, v0 - .20, u1 + .26, v0, .16, .03); c.mix(A(LINT) * .95, S * .8); c.dust += .5 * c.m(u0 - .26, v0 - .06, u1 + .26, v0, .03)
        c.run += c.m(u0 - .24, v0 - .22, u0 - .02, v0 - .16) * r.uniform(.4, 1.1) + c.m(u1, v0 - .22, u1 + .24, v0 - .16) * r.uniform(.4, 1.1); c.shade *= 1 - .5 * c.m(u0 - .24, v0 - .42, u1 + .24, v0 - .2, .12)
    m = c.m(u0, v0, u1, v1, .015)
    if arch: rad = W / 2; m = np.where(V > v1 - rad, np.clip((rad - np.hypot(U - (u0 + u1) / 2, V - (v1 - rad))) / .015 + .5, 0, 1) * (V < v1 + .1), m) * (abs(U - (u0 + u1) / 2) < W)
    x, y = (U - u0) / W, (V - v0) / H; e = np.minimum(np.minimum(U - u0, u1 - U), np.minimum(V - v0, v1 - V)); top = np.clip(v1 - V, 0, 9)
    c.rust *= 1 - m; c.dust *= 1 - m; c.run *= 1 - m
    bars = np.zeros(U.shape)
    for i in range(1, nx): bars = np.maximum(bars, ss(.035, .022, abs(x - i / nx) * W))
    for i in range(1, ny): bars = np.maximum(bars, ss(.035, .022, abs(y - i / ny) * H))
    bars = np.maximum(bars, ss(.075, .06, e)) * m
    if kind in ('lit', 'dark', 'broken'):
        c.h -= .30 * m; c.h += .05 * bars; c.mix([.040, .046, .052], m); c.rough = c.rough * (1 - m) + .16 * m; c.glass = np.maximum(c.glass, m * (1 - bars)); c.mix([.16, .15, .14], bars * .9); c.rough = c.rough * (1 - bars) + .6 * bars
        c.shade *= 1 - m * (.62 * ss(.55, 0, top) + .25 * ss(.3, 0, U - u0) * .6)
        if kind == 'broken': q = m * ss(.1, .3, nz(2, U, V, 1.6)); c.void = np.maximum(c.void, q); c.soot += .9 * np.exp(-((U - (u0 + u1) / 2) / (W * .7)) ** 2) * ss(v1 - .4, v1 + .1, V) * ss(v1 + 1.1, v1, V)
        if kind == 'dark':                          # panes tilt a little differently: some catch the sky, some have blinds
            for i in range(nx):
                for j in range(ny): p = m * (x > i / nx) * (x < (i + 1) / nx) * (y > j / ny) * (y < (j + 1) / ny); c.mix(A([.12, .14, .16]) * r.uniform(.2, 1.35), p * (1 - bars) * .75)
            if r.random() < .4: c.mix([.30, .28, .23], m * (1 - bars) * (y > r.uniform(.3, .75)) * .75)
        if kind == 'lit':
            lx, ly = r.uniform(.15, .85), r.uniform(.72, 1.0); d = np.hypot((x - lx) * W, (y - ly) * H); L = .30 + .75 * np.exp(-(d / 1.0) ** 2) + .8 * np.exp(-(d / .22) ** 2); L *= .55 + .45 * ss(0, .55, y)
            t = r.random()
            if t < .45: cu = ss(.0, .05, r.uniform(.12, .3) - x) + ss(.0, .05, x - r.uniform(.72, .9)); L *= 1 - .62 * np.clip(cu, 0, 1) * (1 + .3 * np.sin(x * W * 60))
            elif t < .65: L *= 1 - .55 * ss(-.02, .02, y - r.uniform(.4, .7))
            if r.random() < .45: fx = r.uniform(.2, .8) * W; X = U - u0 - fx; Y = V - v0; L *= 1 - .8 * np.maximum(ss(.15, .12, np.hypot(X, (Y - .95) * .9)), ss(.29, .24, abs(X) + .10 * ss(.55, .8, Y)) * (Y < .80))
            L *= (1 - .94 * bars) * ss(.0, .09, e + .02) * (.9 + .1 * nz(1, U, V, .9)); L = np.clip(L * lum, 0, 1.7); tt = np.clip(L / 1.4, 0, 1)[..., None]; hue = r.random()
            warm = A([1., .47, .13]) * (1 - hue * .5) + A([1., .56, .22]) * hue * .5; g = (warm * (1 - tt) + A([1., .80, .46]) * tt) * (np.clip(L, 0, 1.3)[..., None] ** .85) * .78
            c.glow = np.maximum(c.glow, g * m[..., None]); o = np.hypot(np.maximum(np.maximum(u0 - U, U - u1), 0), np.maximum(np.maximum(v0 - V, V - v1), 0)); c.glow += A([1., .45, .13])[None, None] * (.055 * lum * np.exp(-o / .16) * (1 - m))[..., None]
    elif kind == 'shut':
        c.h -= .10 * m; steel(c, m, r.uniform(.8, 1.15)); n = r.integers(4, 8); c.h += .02 * m * (((y * n * 1.5) % 1) < .75); c.shade *= 1 - .45 * m * ((y * n * 1.5) % 1 > .8) - .35 * m * ss(.2, 0, top); c.run += .8 * m * ss(.12, .02, V - v0); c.rust += .25 * m
        if r.random() < .5: q = c.m(u0 + W * .2, v0 + H * .55, u1 - W * .2, v0 + H * .62, .01); c.glow = np.maximum(c.glow, A([1., .6, .22])[None, None] * (.8 * q * lum)[..., None])
    elif kind == 'brick':
        c.h -= .12 * m; b = tx('castle_brick_07', U + 3, V, 3.2); c.mix((b * .5 + b.mean(-1, keepdims=True) * .4) * .75, m); c.shade *= 1 - .4 * m * ss(.25, 0, top)
    elif kind == 'board':
        c.h -= .14 * m; p = np.floor(y * H / .24 + .4 * nz(4, U, V, 6.)); w = tx('weathered_planks', V, U, 2.); g = w.mean(-1, keepdims=True); c.mix((w * .4 + g * .6) * A([.9, .82, .7]) * (.8 + .5 * ((p * .37) % 1))[..., None], m); c.shade *= 1 - .6 * m * (((y * H / .24 + .4 * nz(4, U, V, 6.)) % 1) > .88) - .3 * m * ss(.25, 0, top)
    return m

def steel(c, m, tone=1., red=0.):
    """war paint over primer over steel, from the armoured wagon's palette"""
    U, V = c.U + c.o[0], c.V + c.o[1]; pl = tx('metal_plate_02', U, V, 3.).mean(-1); pl = pl - pl.mean(); n1, n2 = nz(1, U, V, 5.), nz(2, U, V, 2.1); base = A([.235, .250, .250]) if not red else A([.40, .085, .065])
    col = base * (tone * (1 + .5 * pl + .06 * n1 + .05 * n2))[..., None]; fd = ss(-.4, 2.2, n1 + .5 * n2)[..., None] * .25; col = col * (1 - fd) + (A([.36, .365, .35]) if not red else A([.47, .20, .16])) * fd
    c.mix(col, m); c.rough = c.rough * (1 - m) + (.60 + .05 * n2) * m; c.paint = np.maximum(c.paint, m)

def scar(c, u, v, r, deep=.16):
    a = np.arctan2(c.V - v, c.U - u); d = np.hypot(c.U - u, c.V - v) / (r * (1 + .22 * np.sin(a * 3 + u) + .13 * np.sin(a * 7 + v) + .10 * nz(2, c.U, c.V, 1.))); q = ss(1., .72, d); c.h -= deep * q * (1 - .4 * d); b = tx('rub', c.U, c.V, 3.); c.mix(b * A([.80, .74, .68]), q * .85); c.soot += .55 * ss(2.3, .9, d) * (1 - q); c.shade *= 1 - .45 * ss(.9, .1, d) * ss(v - r, v + r, c.V)
def patch(c, u0, v0, u1, v1):
    m = c.m(u0, v0, u1, v1, .02); c.h = c.h * (1 - m) + .07 * m; steel(c, m, c.rnd.uniform(.9, 1.5)); c.shade *= 1 - .4 * (c.m(u0 - .1, v0 - .14, u1 + .02, v1, .08) - m).clip(0); c.run += c.m(u0, v0 - .05, u1, v0 + .05) * .9; c.rust += .3 * m
    for v in (v0 + .1, v1 - .1): c.row(u0 + .1, u1 - .05, v, .3)
    for u in (u0 + .1, u1 - .1): c.riv([(u, v) for v in np.arange(v0 + .4, v1 - .2, .3)])

COURSE = FL / 8
def ledge(c):                                       # string course that ends every storey
    m = c.up(-1, FL - .30, 99, FL + 1, .14, .03); c.mix(A(LINT) * .86, m * .6); c.shade *= 1 - .5 * c.m(-1, FL - .62, 99, FL - .30, .16); c.run += c.m(-1, FL - .36, 99, FL - .28) * ss(.2, 1.6, nz(4, c.U, c.V * 0, (3.1, 9.))); c.dust += .5 * c.m(-1, FL - .06, 99, FL + 1, .03)
    c.h -= .05 * (c.m(-1, FL - .32, 99, FL - .28, .01)); c.dust += .25 * ss(.35, 0, c.V)
def facade(kind):
    def f(c):
        r = c.rnd; masonry(c, COURSE, 1.05, ord(kind) * 11, joint=.018); ledge(c); lit = []
        order = r.permutation(16); nl = dict(A=7, B=6, C=8, D=3, E=9, F=5)[kind]; lum = np.zeros(16); lum[order[:nl]] = r.choice([.35, .6, .85, 1., 1.15], nl)
        for i in range(16):
            x = i * 3.2 + 1.6; c.view(x - 2.1, x + 2.1); L = lum[i]; off = r.choice(['dark', 'dark', 'dark', 'shut', 'shut', 'board', 'broken', 'brick']) if kind != 'E' else r.choice(['dark', 'dark', 'shut', 'broken']); K = lambda p=.8: 'lit' if L and r.random() < p else off
            if kind == 'A':
                for d in (-.56, .56): window(c, x + d - .37, .95, x + d + .37, 2.75, K(), L or 1, 2, 4)
            elif kind == 'B':
                for d in (-.78, 0, .78): window(c, x + d - .24, 1.15, x + d + .24, 2.85, K(.75), L or 1, 1, 4)
            elif kind == 'C':
                window(c, x - .98, .95, x + .98, 2.6, K(1), L or 1, 4, 3); c.up(x - 1.2, 2.72, x + 1.2, 2.92, .08)
            elif kind == 'D':
                q = r.random()
                if L or q < .35: window(c, x - .30 + (q - .2) * .8, 1.5, x + .30 + (q - .2) * .8, 2.5, K(1), L or 1, 2, 2)
                elif q < .55: scar(c, x + r.uniform(-.5, .5), r.uniform(1.2, 2.3), r.uniform(.35, .75))
                elif q < .75: u = x + r.uniform(-.7, -.3); v = r.uniform(.5, 1.2); patch(c, u, v, u + r.uniform(.9, 1.5), v + r.uniform(1., 1.8))
                else:
                    m = window(c, x - .45, 1.0, x + .45, 1.9, 'shut', 0, frame=False); c.soot += .7 * c.m(x - .6, 1.9, x + .6, 3.2, .5)
            elif kind == 'E': window(c, x - .72, .55, x + .72, 2.95, K(1), L or 1, 3, 5, arch=True)
            elif kind == 'F':                       # armoured storey: plates and firing slits
                m = c.m(x - 1.55, .2, x + 1.55, 3.25, .02); c.h = c.h * (1 - m) + .06 * m; steel(c, m, r.uniform(.85, 1.2)); c.shade *= 1 - .4 * (c.m(x - 1.62, .1, x + 1.62, 3.3, .05) - m).clip(0)
                for v in (.34, 3.1): c.row(x - 1.42, x + 1.45, v, .285)
                for u in (x - 1.42, x + 1.42): c.riv([(u, v) for v in np.arange(.6, 3., .285)])
                c.up(x - .95, 1.55, x + .95, 2.25, .07); window(c, x - .72, 1.72, x + .72, 2.05, 'lit' if L else 'dark', L or 1, 3, 1, frame=False); c.up(x - .9, 2.2, x + .9, 2.36, .16); c.run += c.m(x - .95, 1.5, x + .95, 1.58) * .8; c.rust += .15 * m
            if kind in 'ABCE' and r.random() < .16: scar(c, x + r.uniform(-1, 1), r.uniform(.5, 3.), r.uniform(.15, .38), .12)
            for _ in range(r.integers(0, 5)): u, v = x + r.uniform(-1.4, 1.4), r.uniform(.2, 3.2); q = ss(.07, .03, np.hypot(c.U - u, c.V - v)); c.h -= .04 * q; c.mix([.46, .43, .38], q * .7)
            c.done()
        for _ in range(3):                          # conduit runs with clips
            a = r.uniform(0, 40); v = r.uniform(.25, .5); b = a + r.uniform(5, 11); m = c.up(a, v - .035, b, v + .035, .06, .02); c.mix([.12, .115, .11], m); c.shade *= 1 - .4 * c.m(a, v - .13, b, v - .03, .05)
        LIT[c.n] = lum.tolist()
    return f
PT = {f'f{k}': facade(k) for k in 'ABCDEF'}
def P(f): PT[f.__name__[2:]] = f; return f
@P
def p_ash(c):
    masonry(c, COURSE, .95, 5, joint=.016)
    c.mix([.20, .195, .19], ss(.5, 2., nz(4, c.U, c.V, (1.5, 26.)) + .5 * nz(1, c.U, c.V, (6., 5.))) * .5); c.soot += .25 * ss(.6, 1.8, nz(0, c.U, c.V, (12., 8.)))
    for _ in range(9): scar(c, c.rnd.uniform(1, 50), c.rnd.uniform(.8, 6.5), c.rnd.uniform(.2, .7))
    for _ in range(4): u, v = c.rnd.uniform(1, 47), c.rnd.uniform(.6, 5.); patch(c, u, v, u + c.rnd.uniform(1, 2.2), v + c.rnd.uniform(.9, 1.8))
    c.run += ss(1.2, 2., nz(4, c.U, c.V, (4., 12.))) * .5 * c.m(-1, 6.7, 99, 9)
@P
def p_con(c):
    U, V = c.U, c.V; b = np.floor(V / .23); t = tx('concrete_wall_006', U + 5 * np.sin(b * 12.9), V, 4.); g = t.mean(-1) / SC['concrete_wall_006'].mean(); c.col = A([.36, .355, .335]) * (g ** 1.1 * (1 + .07 * np.sin(b * 7.7)))[..., None]; e = np.minimum(V % .23, .23 - V % .23); c.h += .012 * np.sin(b * 5.1) * .5 - .012 * ss(.02, .0, e) + .008 * nz(3, U, V, 1.); c.shade *= 1 - .22 * ss(.02, 0, e)
    for u in np.arange(0, 51.2, 2.56): c.h -= .02 * ss(.03, .0, abs(U - u)); c.shade *= 1 - .3 * ss(.03, 0, abs(U - u))
    c.riv([(u + d, v) for u in np.arange(0, 51.2, 2.56) for d in (.6, 1.9) for v in (.9, 2.7)], r=.04, h=-.04)
    for _ in range(5): scar(c, c.rnd.uniform(1, 50), c.rnd.uniform(.5, 3.2), c.rnd.uniform(.15, .5))
    c.run += ss(1., 2., nz(4, U, V, (3., 9.))) * .4
@P
def p_gir(c):                                       # plate girder: flange angles, stiffeners, rivets
    steel(c, np.ones(c.U.shape)); c.up(-1, 0, 99, .22, .06); c.up(-1, 1.28, 99, 2, .06); c.shade *= 1 - .35 * c.m(-1, 1.1, 99, 1.28, .08); c.row(.1, 36, .11, .24, r=.04); c.row(.1, 36, 1.39, .24, r=.04)
    for i, u in enumerate(np.arange(.75, 36, 1.5)):
        c.up(u - .06, .2, u + .06, 1.3, .06); c.shade *= 1 - .3 * c.m(u - .14, .2, u + .14, 1.3, .05) * (1 - c.m(u - .06, .2, u + .06, 1.3))
        if i % 4 == 0: c.up(u - .42, .0, u + .42, 1.5, .03); [c.riv([(u + d, v) for v in np.arange(.3, 1.3, .18)], r=.035) for d in (-.32, -.18, .18, .32)]
    c.rust += .12; c.dust += .35 * c.m(-1, .18, 99, .30, .06)
@P
def p_pla(c):                                       # armour plate in staggered sheets
    steel(c, np.ones(c.U.shape)); u = 0; i = 0
    while u < 40.96:
        w = c.rnd.uniform(1.7, 2.6); w = 40.96 - u if u + w > 40 else w; q = c.m(u, -1, u + w, 9, .01); c.col *= (1 + c.rnd.uniform(-.13, .13) * q)[..., None]; c.h += .02 * (i % 2) * q; j = ss(.025, 0, abs(c.U - u)); c.h -= .02 * j; c.shade *= 1 - .5 * j
        c.riv([(u + d, v) for d in (.09, w - .09) for v in np.arange(.12, 2.4, .22)], r=.035, h=.025); u += w; i += 1
    c.row(.1, 41, .1, .22, r=.035); c.row(.1, 41, 2.3, .22, r=.035); c.rust += .1
    for _ in range(14): x, y = c.rnd.uniform(0, 41), c.rnd.uniform(.3, 2.1); d = np.hypot(c.U - x, c.V - y) / c.rnd.uniform(.05, .16); c.h -= .05 * np.exp(-d * d); c.rust += .8 * np.exp(-((d - .8) / .6) ** 2)
@P
def p_room(c):                                      # inside walls laid open: distemper, dado, doors, hearths, a lamp still burning
    U, V = c.U, c.V; pal = [[.40, .37, .28], [.27, .33, .30], [.42, .33, .26], [.33, .34, .35], [.36, .28, .22]]; t = tx('grey_plaster_03', U, V, 4.); g = t.mean(-1) / SC['grey_plaster_03'].mean()
    for i in range(7):
        a = i * 25.6 / 7; b = a + 25.6 / 7; m = c.m(a, -1, b, 9, .01); p = A(pal[i % 5]); c.mix(p * g[..., None], m); c.mix(p * .55 * g[..., None], m * (V < 1.2)); c.h += .08 * (c.m(a - .1, 0, a + .1, 9)); br = ss(.3, .7, nz(i, U, V, 5.)) * m; b_ = tx('castle_brick_07', U, V, 3.2); c.mix(b_ * .7, br * .9); c.h -= .04 * br
        x = a + 1.8 + c.rnd.uniform(-.7, .7)
        if i % 3 == 0: q = c.m(x - .5, 0, x + .5, 2.2, .02); c.void = np.maximum(c.void, q); f = c.m(x - .62, 0, x + .62, 2.32, .02) - q; c.mix([.20, .13, .08], np.clip(f, 0, 1))
        if i in (1, 4): d = np.hypot(U - x, V - 2.5); c.glow += A([1., .58, .22])[None, None] * (.9 * np.exp(-(d / .16) ** 2) + .24 * np.exp(-(d / 1.0) ** 2))[..., None] * m[..., None]
    c.shade *= 1 - .45 * ss(2.6, 3.7, V); c.soot += .25 + .4 * ss(2.4, 3.6, V); c.up(-1, 0, 99, .2, .03)
@P
def p_rub(c): t = tx('rub', c.U, c.V, 3.5); b = tx('broken_wall', c.U, c.V, 3.5); m = ss(-.3, .5, nz(1, c.U, c.V, 6.)); c.col = (t * A([.66, .60, .54])) * (1 - m[..., None]) + b * A([.70, .66, .60]) * m[..., None]; g = c.col.mean(-1); c.h += .5 * (g - gaussian_filter(g, 12)) + .05 * nz(2, c.U, c.V, 2.); c.shade *= np.clip(.7 + 1.6 * (gaussian_filter(g, 2) - gaussian_filter(g, 14)), .35, 1.2)
@P
def p_roof(c):
    steel(c, np.ones(c.U.shape), .85); c.dust += .55
    for u in np.arange(0, 19.2, .8): m = c.up(u - .03, -1, u + .03, 9, .05); c.shade *= 1 - .3 * c.m(u, -1, u + .14, 9, .04) * (1 - m); c.col *= (1 + c.rnd.uniform(-.14, .14) * c.m(u, -1, u + .8, 9, .01))[..., None]
    c.rust += .25; c.soot += .3
@P
def p_bri(c): b = tx('castle_brick_07', c.U, c.V, 3.2); g = b.mean(-1, keepdims=True); c.col = (b * .7 + g * .3) * A([.72, .66, .62]); q = g[..., 0]; c.h += .10 * (gaussian_filter(q, 1) - gaussian_filter(q, 8)); c.soot += .35 + .3 * nz(1, c.U, c.V, 4.).clip(0); [c.up(-1, v, 99, v + .1, .05) for v in (.1, 1.75)]
@P
def p_ban(c):                                       # one banner lying on its side: u runs down the cloth
    U, V = c.U, c.V - .1; f = nz(0, U, V, (16., 1.9)); t = 1 + .05 * f + .06 * nz(1, U, V, 1.3); c.col = A([.33, .062, .050]) * t[..., None]; fade = ss(-.5, 2., nz(2, U, V, 6.)) * .35; c.mix([.44, .16, .12], fade * .6); c.h += .05 * f
    for v in (.12, 2.88): c.mix([.17, .03, .028], c.m(-1, v - .10, 99, v + .10, .02) * .8)
    for u in (4., 8., 12.): c.shade *= 1 - .3 * ss(.05, .0, abs(U - u)); c.h -= .01 * ss(.04, 0, abs(U - u))
    c.soot += .05 + .3 * ss(10., 16., U); c.mix(A([.03, .02, .02]), ss(1.5, 1.9, nz(3, U, V, 3.)) * ss(10, 15, U) * .8); c.rough[:] = .95
@P
def p_lens(c):
    steel(c, np.ones(c.U.shape)); r = np.hypot(c.U - .5, c.V - .5); q = np.clip((.44 - r) / .015 + .5, 0, 1); c.h -= .05 * q; c.glass = q; c.mix([.10, .09, .07], q); f = .75 + .25 * np.cos(r / .44 * 6 * 2 * math.pi); L = (.62 + .7 * np.exp(-(r / .2) ** 2)) * f; bars = np.maximum(ss(.022, .012, abs(c.U - .5)), ss(.022, .012, abs(c.V - .5))); c.glow = (A([1., .74, .40])[None, None] * L[..., None]) * (q * (1 - .8 * bars))[..., None]; c.rough = c.rough * (1 - q) + .1 * q
@P
def p_red(c):                                       # one band of red war paint across the blocks, tired and patchy
    masonry(c, 1.8 / 3, 1.35, 77); U, V = c.U, c.V; n = nz(1, U, V, 5.) + .5 * nz(2, U, V, 1.6); m = c.m(-1, .16, 99, 1.64, .03) * ss(1.7, 1.1, n + .9 * ss(.0, -1., c.h * 30 - .6)); g = c.col.mean(-1, keepdims=True) / .37; c.mix(A([.36, .075, .058]) * (.45 + .55 * g), m * .93); c.rough -= .15 * m
@P
def p_led(c): t = tx('grey_plaster_03', c.U, c.V, 2.6); c.col = A([.38, .37, .345]) * (t.mean(-1) / SC['grey_plaster_03'].mean())[..., None]; c.h += .10 * ss(.32, .36, c.V) + .10 * ss(.66, .70, c.V); c.shade *= 1 - .5 * c.m(-1, .16, 99, .34, .1) - .35 * c.m(-1, .5, 99, .68, .1); [setattr(c, 'h', c.h - .03 * ss(.02, 0, abs(c.U - u))) for u in np.arange(0, 51, 1.6)]; c.run += (c.m(-1, .62, 99, .9) * .6 + c.m(-1, .3, 99, .36)) * ss(-.2, 1.2, nz(4, c.U, 0 * c.V, (2.3, 9.))); c.dust += .3 * c.m(-1, .84, 99, 1, .04)
@P
def p_top(c): t = tx('concrete_wall_006', c.U, c.V, 3.); c.col = A([.40, .385, .355]) * (t.mean(-1) / SC['concrete_wall_006'].mean())[..., None]; c.h += .01 * nz(2, c.U, c.V, 1.); c.dust += .35; c.soot += .15; [setattr(c, 'h', c.h - .03 * ss(.03, 0, abs(c.U - u))) for u in np.arange(0, 51, 1.6)]
@P
def p_pip(c):
    steel(c, np.ones(c.U.shape), .95); c.rust += .3
    for u in np.arange(.4, 51.2, 3.2): c.up(u - .10, -1, u + .10, 9, .06); c.shade *= 1 - .4 * c.m(u - .22, -1, u + .22, 9, .06) * (1 - c.m(u - .1, -1, u + .1, 9)); c.riv([(u, v) for v in np.arange(.05, .8, .14)], r=.03)
@P
def p_tri(c): steel(c, np.ones(c.U.shape), .9); c.rust += .3; c.h += .03 * c.m(-1, .30, 99, 1) + .03 * c.m(-1, -1, 99, .1); c.row(.1, 36, .2, .3, r=.03)
@P
def p_cab(c): n = nz(1, c.U, c.V, 3.); r = tx('rust_coarse_01', c.U, c.V, 2.); c.col = A([.13, .12, .115]) * (1 - ss(-.4, .8, n)[..., None]) + r * .75 * ss(-.4, .8, n)[..., None]; c.rough[:] = .8
@P
def p_sla(c):                                       # broken edge of a floor: concrete, rods, filler
    t = tx('rub', c.U, c.V, 2.6); c.col = t * A([.72, .68, .62]); g = t.mean(-1); c.h += .4 * (g - gaussian_filter(g, 10)); c.shade *= np.clip(.8 + 1.8 * (gaussian_filter(g, 2) - gaussian_filter(g, 12)), .4, 1.2)
    for v in (.16, .62):
        for u in np.arange(.1, 51, .33): u += c.rnd.normal(0, .04); q = ss(.045, .02, np.hypot(c.U - u, c.V - v)); c.h += .06 * q; c.mix([.26, .13, .08], q)

def finish(c):
    U, V = c.U + c.o[0], c.V + c.o[1]; G = lambda a, m: gaussian_filter(a, (max(.6, m * c.rv), max(.6, m * c.ru)), mode=('nearest', 'wrap')); n1, n2, n3 = nz(0, U, V, 7.), nz(1, U, V, 2.3), nz(5, U, V, .9)
    hp = c.h - G(c.h, .05); conv, cav = np.clip(hp / .02, 0, 1), np.clip(-hp / .02, 0, 1); occ = np.exp(-np.clip(G(c.h, .13) - c.h, 0, 1) / .10) * np.exp(-np.clip(G(c.h, .4) - c.h, 0, 1) / .28); nog = 1 - np.maximum(c.glass, c.void)
    # steel: chips to primer and metal, rust from seams
    sc = tx('rusty_metal_04', U, V, 2.6); mk = 1 - np.clip((sc[..., 2] - .15) / .45, 0, 1); pr = c.paint * nog * ss(.36, .55, .5 * conv + .45 * mk * ss(.2, 1.4, n1 + .6 * n2) + .25 * c.rust); c.mix(A([.33, .20, .145]) * (1 + .1 * n3)[..., None], pr * .85)
    ba = c.paint * nog * ss(.72, .95, .6 * conv + .45 * mk + .15 * n3); c.mix([.46, .445, .42], ba * .8); c.metal += .8 * ba; c.rough -= .18 * ba
    rs = np.clip((c.rust * .9 * ss(-.9, 1., n2) + cav * ss(.1, 1.5, n1) * .5) * c.paint, 0, .9) * nog; c.mix(tx('rust_coarse_01', U, V, 3.) * A([.95, .88, .82]), rs)
    # what the rain carries down: dark wash on stone, rust below iron
    src = np.clip(c.run, 0, 1.2) * ss(-.9, 1.1, nz(3, U, V * 0, (1.1, 9.))); k = math.exp(-1 / (.95 * c.rv)); acc = np.zeros(src.shape[1]); run = np.zeros_like(src)
    for i in range(src.shape[0]): acc = np.maximum(acc * k, src[i]); run[i] = acc
    run = gaussian_filter1d(run, 1.2, axis=1, mode='wrap') * (.65 + .35 * ss(-1, 1, nz(2, U, V, (.35, 6.)))) * nog; c.mix(c.col * A([.36, .35, .34]), np.clip(run * .85, 0, .85)); c.mix(tx('rust_coarse_01', U, V, 3.) * .8, np.clip(run * ss(.4, 1.6, n2) * .7, 0, .6))
    c.col *= (1 - .16 * ss(.0, 2.2, nz(4, U, V, (1.7, 14.))) * nog)[..., None]; c.col *= (1 + .07 * n1 * nog)[..., None]
    so = np.clip(c.soot * ss(-1.4, 1., n1 + .4 * n2), 0, .9) * nog; c.mix([.075, .072, .07], so * .8); c.metal *= 1 - so
    du = np.clip(c.dust * (.6 + .3 * n2), 0, .7) * nog; c.mix([.47, .42, .345], du * .8); c.metal *= 1 - du; c.rough = c.rough * (1 - du) + .95 * du
    c.mix([.016, .015, .015], c.void); c.col *= (c.shade * (1 - .55 * (1 - occ)))[..., None]
    gx, gy = np.gradient(c.h, axis=1) * c.ru, -np.gradient(c.h, axis=0) * c.rv; n = np.stack([-gx * .8, -gy * .8, np.ones_like(gx)], -1); L = np.linalg.norm(n[..., :2], axis=-1, keepdims=True); n[..., :2] *= np.minimum(1, 1.5 / np.maximum(L, 1e-6)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip(c.col, 0, 1), n, np.stack([np.clip(occ * (.4 + .6 * c.shade), 0, 1), np.clip(c.rough, .15, 1), np.clip(c.metal, 0, 1)], -1), np.clip(c.glow, 0, 1)

def textures():
    global NZ, SC
    f = f'{OUT}/lit.json'; names = ('col', 'nor', 'orm', 'emi')
    if '--keeptex' in sys.argv and os.path.exists(f): LIT.update(json.load(open(f))); return [Image.open(f'{OUT}/{k}.png') for k in names]
    NZ = [fb(1024, i, 2, 300, 1.75) for i in range(6)]; SC = {a: np.asarray(Image.open(ph.texture(b, '1k')['diff']).convert('RGB').resize((1024, 1024)), np.float32) / 255 for a, b in dict(concrete_wall_006='concrete_wall_006', grey_plaster_03='grey_plaster_03', castle_brick_07='castle_brick_07', weathered_planks='weathered_planks', metal_plate_02='metal_plate_02', rub='rubble', broken_wall='broken_wall', rusty_metal_04='rusty_metal_04', rust_coarse_01='rust_coarse_01').items()}
    X = [np.zeros((T, T, 3), np.float32) for _ in range(4)]; lin = lambda a: np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
    global job
    def job(n):
        q = CH[n]; c = Cv(n); PT[n](c); r = finish(c); dn = lambda a: a.reshape(q['h'], SS, q['w'], SS, 3).mean((1, 3)); m = dn(r[1]); m /= np.linalg.norm(m, axis=-1, keepdims=True); print('painted', n, flush=True)
        return n, [a.astype(np.float32) for a in (srgb(dn(lin(r[0]))), m * .5 + .5, dn(r[2]), srgb(dn(lin(r[3]))))], LIT.get(n)
    with multiprocessing.get_context('fork').Pool(2) as pool:
        for n, r, l in pool.imap_unordered(job, sorted(CH, key=lambda n: -CH[n]['h'] * CH[n]['w'])):
            q = CH[n]; sl = (slice(q['y'], q['y'] + q['h']), slice(q['x'], q['x'] + q['w'])); LIT.update({n: l} if l else {})
            for a, b in zip(X, r): a[sl] = b
    json.dump(LIT, open(f, 'w')); im = [Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)) for a in X]; [a.save(f'{OUT}/{k}.png') for a, k in zip(im, names)]; return im
# ================================================================ MESH
R = None                                            # one generator per build so near and far agree where it matters
def V(*a): return A(a, float)
def unit(v): return v / np.linalg.norm(v)
def ry(a): c, s = math.cos(a), math.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def euler(x, y, z):
    cx, sx, cz, sz = math.cos(x), math.sin(x), math.cos(z), math.sin(z); return ry(y) @ A([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ A([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
class Geo:
    def __init__(s): s.p, s.n, s.uv, s.c, s.t = [], [], [], [], []
    def tri(s, p, uv, ch, t, n=None):
        p = A(p, float); f = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(f)
        if L < 1e-7: return
        s.p.append(p); s.n.append(np.tile(f / L, (3, 1)) if n is None else A(n, float)); s.uv.append(atlas_uv(ch, A(uv, float))); s.c.append(ch); s.t.append(np.broadcast_to(A(t, float), (3,)))
    def quad(s, p, uv, ch, t=1., n=None):
        for i in ((0, 1, 2), (0, 2, 3)): s.tri([p[k] for k in i], [uv[k] for k in i], ch, t, None if n is None else [n[k] for k in i])
G = None; LOD = False
THIN = {'tri', 'cab', 'pip', 'led', 'sla', 'gir'}
STRIP = {'gir', 'tri', 'pip', 'cab', 'led', 'sla', 'pla', 'red', 'top'}
def ro(ch, w): return R.random() * max(0., CH[ch]['mw'] - w)
def jit(t, a=.05): return np.broadcast_to(A(t, float), (3,)) * (1 + R.uniform(-a, a))
def panel(o, eu, ev, ch, t=1., bands=None, turn=None, dbl=False):
    """rectangle from corner o along eu and ev (eu x ev points out), filled with strips of the sheet"""
    o, eu, ev = A(o, float), A(eu, float), A(ev, float); w, h = np.linalg.norm(eu), np.linalg.norm(ev); C = CH[ch]
    if (h > w if turn is None else turn) and ch in STRIP: o, eu, ev, w, h = o + eu, ev, -eu, h, w
    nb = 1 if ch in THIN else bands or max(1, round(h / C['m'] * (.75 if LOD else 1) - .1)); nu = max(1, math.ceil(w / C['mw'] - .01))
    for j in range(nb):
        for i in range(nu):
            a = o + eu * i / nu + ev * j / nb; W = min(w / nu, C['mw']); u = ro(ch, W); H = C['m'] if h / nb > C['m'] * .5 else h / nb; tt = jit(t, .035)
            q = [a, a + eu / nu, a + eu / nu + ev / nb, a + ev / nb]; uv = [(u, 0), (u + W, 0), (u + W, H), (u, H)]; G.quad(q, uv, ch, tt)
            if dbl: k = unit(np.cross(eu, ev)) * .25; G.quad([p_ - k for p_ in q[::-1]], uv[::-1], ch, tt * .8)
def box(c, size, ch='gir', t=1., rot=None, top=None, skip='', bot=None):
    """size along local x, y, z; faces named +x -x +y -y +z -z"""
    c = A(c, float); e = A(size, float) / 2; M = np.eye(3) if rot is None else rot; X, Y, Z = M[:, 0] * e[0], M[:, 1] * e[1], M[:, 2] * e[2]; t = jit(t)
    F = {'+z': (c - X - Y + Z, 2 * X, 2 * Y), '-z': (c + X - Y - Z, -2 * X, 2 * Y), '+x': (c + X - Y + Z, -2 * Z, 2 * Y), '-x': (c - X - Y - Z, 2 * Z, 2 * Y), '+y': (c - X + Y + Z, 2 * X, -2 * Z), '-y': (c - X - Y - Z, 2 * X, 2 * Z)}
    for k, (o, a, b) in F.items():
        if k in skip: continue
        panel(o, a, b, (top or ch) if k == '+y' else (bot or ch) if k == '-y' else ch, t * (.8 if k == '-y' else 1))
def frame_of(d, up=(0, 1, 0)):
    d = unit(d); x = np.cross(up, d); x = np.cross((1, 0, 0), d) if np.linalg.norm(x) < 1e-3 else x; x = unit(x); return np.stack([x, np.cross(d, x), d], 1)
def beam(a, b, w, h=None, ch='gir', t=1., ends=False): a, b = A(a, float), A(b, float); L = np.linalg.norm(b - a); box((a + b) / 2, (w, h or w, L), ch, t, frame_of(b - a), skip='' if ends else '+z-z')
def tube(P, r, n=5, ch='pip', t=1., cap=False):
    P = [A(p, float) for p in P]
    if ch == 'cab' and n == 3 and max(A(r).ravel()) < .14:
        for a, b in zip(P, P[1:]): c = (a + b) / 2 * V(1, 0, 1); bar(a, b, float(np.mean(r)), c + V(.03, 0, .02), t)
        return
    L = 0; y = None; rings = []; C = CH[ch]; u0 = ro(ch, sum(np.linalg.norm(b - a) for a, b in zip(P, P[1:])))
    for i, p in enumerate(P):
        a = unit(P[i] - P[i - 1]) if i else unit(P[1] - P[0]); b = unit(P[i + 1] - P[i]) if i < len(P) - 1 else a; d = unit(a + b); y = unit(np.cross(d, V(.3, 1, .2) if abs(d[1]) < .9 else V(1, 0, .2))) if y is None else y; y = unit(y - d * (y @ d)); x = np.cross(y, d); L += np.linalg.norm(P[i] - P[i - 1]) if i else 0; rr = r[i] if isinstance(r, (list, tuple)) else r
        N = [x * math.cos(q) + y * math.sin(q) for q in (2 * math.pi * j / n for j in range(n + 1))]; rings.append((u0 + L, [p + q * rr for q in N], N))
    t = jit(t)
    for (la, pa, na), (lb, pb, nb) in zip(rings, rings[1:]):
        for j in range(n):
            q = [pa[j], pa[j + 1], pb[j + 1], pb[j]]; m = [na[j], na[j + 1], nb[j + 1], nb[j]]; uv = [(la, C['m'] * j / n), (la, C['m'] * (j + 1) / n), (lb, C['m'] * (j + 1) / n), (lb, C['m'] * j / n)]
            if np.cross(q[1] - q[0], q[2] - q[0]) @ (m[0] + m[1]) < 0: q, m, uv = q[::-1], m[::-1], uv[::-1]
            G.quad(q, uv, ch, t, m if n > 4 else None)
def lathe(o, prof, n, t=1., phase=0., smooth=True, d=(0, 1, 0), arc=None):
    """prof: (along, radius, chart for the band that ends here). Discs use the chart planar."""
    o = A(o, float); M = frame_of(A(d, float)) if tuple(d) != (0, 1, 0) else np.stack([V(1, 0, 0), V(0, 0, 1) * -1, V(0, 1, 0)], 1); an = [phase + 2 * math.pi * j / n for j in range(n + 1)]; D = [M[:, 0] * math.cos(a) + M[:, 1] * math.sin(a) for a in an]; ax = M[:, 2]; t = jit(t)
    for a, b in zip(prof, prof[1:]):
        ch = b[2]; C = CH[ch]; L = math.hypot(b[0] - a[0], b[1] - a[1]); nn = A([-(b[1] - a[1]), b[0] - a[0]]) / L; disc = abs(nn[0]) > .8 and ch not in ('led', 'pla'); W = 2 * math.pi * max(a[1], b[1]); u0 = ro(ch, W) if W < C['mw'] else 0; k = min(1, C['mw'] / W); h = min(L, C['m']) if L < C['m'] * .5 else C['m']
        nb = 1 if L < C['m'] * 1.6 or LOD or ch in THIN else round(L / C['m'])
        for q in range(nb):
            f0, f1 = q / nb, (q + 1) / nb; r0, r1, y0, y1 = a[1] + (b[1] - a[1]) * f0, a[1] + (b[1] - a[1]) * f1, a[0] + (b[0] - a[0]) * f0, a[0] + (b[0] - a[0]) * f1
            for j in range(n):
                P_ = [o + ax * y0 + D[j] * r0, o + ax * y0 + D[j + 1] * r0, o + ax * y1 + D[j + 1] * r1, o + ax * y1 + D[j] * r1]; N = [ax * nn[0] + D[i] * nn[1] for i in (j, j + 1, j + 1, j)]
                if disc: s = CH[ch]['m'] / 2; g = lambda r, i: (u0 % max(.01, C['mw'] - 2 * s) + s + r / max(a[1], b[1], s) * s * math.cos(an[i]), s + r / max(a[1], b[1], s) * s * math.sin(an[i])); uv = [g(r0, j), g(r0, j + 1), g(r1, j + 1), g(r1, j)]
                else: w = W * k / n; uv = [(u0 + j * w, 0), (u0 + (j + 1) * w, 0), (u0 + (j + 1) * w, h), (u0 + j * w, h)]
                if np.cross(P_[2] - P_[0], P_[3] - P_[1]) @ (N[0] + N[1] + N[2] + N[3]) < 0: P_, N, uv = P_[::-1], N[::-1], uv[::-1]
                G.quad(P_, uv, ch, t, N if smooth else None)

BASIS = [(V(math.cos(a), 0, -math.sin(a)), V(math.sin(a), 0, math.cos(a))) for a in (i * math.pi / 2 for i in range(4))]     # 0 front +z, 1 right +x, 2 back, 3 left; right-hand seen from outside
def fp(s, u, y, d): r, o = BASIS[s]; return r * u + o * d + V(0, y, 0)
def fbox(s, u, y, d, size, ch='gir', t=1., **k): r, o = BASIS[s]; box(fp(s, u, y, d), size, ch, t, np.stack([r, V(0, 1, 0), o], 1), **k)
SEC = [(-75., 63., 12., 5, 17), (-12., 45., 9.6, 4, 12), (33., 30., 7.2, 3, 8), (63., 12., 4.32, 2, 3)]    # foot, height, half width, bays, storeys: the old tower's setbacks
def style(k, q, s):
    if k == 0: return 'D' if q in (0, 1, 7) else 'F' if q in (8, 15, 16) else 'E' if q in (11, 12) else 'AB'[(q // 3) % 2] if q > 1 else 'D'
    if k == 1: return 'F' if q in (0, 11) else 'E' if q == 5 else 'C' if q in (3, 7, 8) else 'A' if q < 7 else 'B'
    if k == 2: return 'F' if q in (0, 3, 4) else 'D' if q == 5 else 'B' if q < 3 else 'C'
    return 'C' if q == 1 else 'F'
def plan():
    """which piece of sheet every storey uses: chosen once, shared by near and far"""
    r = np.random.default_rng(41); out = {}
    for k, (y, h, hw, n, fl) in enumerate(SEC):
        for s in range(4):
            last = []
            for q in range(-8 if k == 0 else 0, fl):
                st = 'f' + ('AD'[q % 2] if q < 0 else style(k, q, s)); lum = A(LIT[st]); want = 0. if q < 0 else (.75 if math.sin(q * 2.1 + s * 1.7 + k * 2) > .1 else .22) * (.45 if s == 2 else 1.) * (.4 if k == 0 and q < 3 else 1.); lit = [(lum[i:i + n] > 0).mean() for i in range(17 - n)]
                sc = [abs(lit[i] - want - r.uniform(-.12, .12)) + (9 if any(abs(i - l) < 1 for l in last[-4:]) else 0) for i in range(17 - n)]; i = int(np.argmin(sc)); last.append(i); out[k, s, q] = (st, i * 3.2, r.uniform(.90, 1.06))
    return out

HOLE = (0, 2.6, -53.4, 5.2, 4.6)                    # the great shell hole on the front: side, u, y, radii
def nodes(ua, ub, step): n = max(1, round((ub - ua) / step)); return np.linspace(ua, ub, n + 1)
def torn(s, u):                                     # how far down the wall still hangs on side s at u
    x = u * .35 + s * 5.3; d = 5.2 + 5.5 * math.sin(x * 1.3 + 1) + 3.4 * math.sin(x * 2.9 + s) ; j = R2[int((u + 40) * 1.25) % 97 + s * 100]; return -75. - np.clip(round((d + (j - .5) * 5) / .4625) * .4625, .3, 15.)
R2 = np.random.default_rng(5).random(600)

def wallfill(k, s, ua, ub, lo, hi, d, PL, x0=None, t=1.):
    """facade between two lines (each a pair of heights at ua, ub), storey by storey"""
    y, h, hw, n, fl = SEC[k]; bw = n * 1.6; f = h / fl; X0 = -bw if x0 is None else x0; W = 3.2 * n / (2 * bw)
    for q in range(-8 if k == 0 else 0, fl):
        a, b = y + q * f, y + (q + 1) * f; la, lb, ha, hb = (float(np.clip(z, a, b)) for z in (*lo, *hi))
        if ha - la < 1e-3 and hb - lb < 1e-3: continue
        st, off, tn = PL[k, s, q]; uv = lambda u, z: (off + (u - X0) * W, (z - a) / f * FL)
        G.quad([fp(s, ua, la, d), fp(s, ub, lb, d), fp(s, ub, hb, d), fp(s, ua, ha, d)], [uv(ua, la), uv(ub, lb), uv(ub, hb), uv(ua, ha)], st, t * tn)
def stump(p, eu, eo, y, ch, t, sd, dp=1.):          # the last courses of a pier, broken off in steps; p at the left end of its foot
    w = np.linalg.norm(eu); n = max(1, round(w / (1.2 if not LOD else 2.6))); u = ro(ch, w); C = CH[ch]; e = unit(eo)
    for i in range(n):
        l = .4625 * (1 + int(R2[(sd * 37 + i * 13) % 500] * (5 if n > 1 else 2))); a, b = p + eu * i / n, p + eu * (i + 1) / n; dn = V(0, -l, 0); x0, x1 = u + w * i / n, u + w * (i + 1) / n
        G.quad([a + dn, b + dn, b, a], [(x0, C['m'] - l), (x1, C['m'] - l), (x1, C['m']), (x0, C['m'])], ch, t); G.quad([a + dn - e * dp, b + dn - e * dp, b + dn, a + dn], [(x0 % 20, 0), (x0 % 20 + 1, 0), (x0 % 20 + 1, 1.2), (x0 % 20, 1.2)], 'rub', .9)
        if not LOD: G.quad([b + dn - e * dp, a + dn - e * dp, a - e * dp, b - e * dp], [(x0 % 20, 0), (x0 % 20 + 1, 0), (x0 % 20 + 1, l), (x0 % 20, l)], 'rub', .7)
        if not LOD: G.quad([a + dn, a, a - e * dp, a + dn - e * dp], [(x0 % 20, 0), (x0 % 20, l), (x0 % 20 + 1, l), (x0 % 20 + 1, 0)], 'rub', .8); G.quad([b + dn - e * dp, b - e * dp, b, b + dn], [(x0 % 20, 0), (x0 % 20, l), (x0 % 20 + 1, l), (x0 % 20 + 1, 0)], 'rub', .8)
def ragged(s, us, ys, d, th, up=False, inner=0., ch='rub'):
    """the broken thickness of a wall along a cut line, and a strip of its inside face"""
    for a, b, ya, yb in zip(us, us[1:], ys, ys[1:]):
        w = abs(b - a); u = ro(ch, w + 1); p = [fp(s, a, ya, d - th), fp(s, b, yb, d - th), fp(s, b, yb, d), fp(s, a, ya, d)]; uv = [(u, 0), (u + w, 0), (u + w, th * 1.3), (u, th * 1.3)]; G.quad(p if not up else p[::-1], uv if not up else uv[::-1], ch, .95)
        if inner: G.quad([fp(s, b, yb, d - th), fp(s, a, ya, d - th), fp(s, a, inner, d - th), fp(s, b, inner, d - th)], [(u, 0), (u + w, 0), (u + w, 3.4), (u, 3.4)], 'rub', .55)

def gun(s, u, y, d, L=4.2, r=.26, el=.10, yaw=0., n=5):
    n = 3 if LOD else n; o = fp(s, u, y, d); dr, do = BASIS[s]; D = unit(do * math.cos(yaw) + dr * math.sin(yaw) + V(0, el, 0)); pr = [(0, r * 1.7, 'tri'), (L * .17, r * 1.5, 'tri'), (L * .18, r * 1.1, 'tri'), (L * .9, r * .68, 'tri'), (L, r * .9, 'tri'), (L * .99, 0, 'cab')]
    lathe(o, pr if not LOD else [(0, r * 1.4, 'tri'), (L, r * .7, 'tri')], n, .72, d=D)
def shield(s, u, y, d, w=2.3, h=1.9, dp=1.5):       # sloped armour housing round a gun
    r, o = BASIS[s]; P0 = [fp(s, u + a * w / 2, y + b * h / 2, d) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; P1 = [fp(s, u + a * w * .36, y + b * h * .32, d + dp) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; q = ro('pla', 3)
    G.quad(P1, [(q, .3), (q + 1.7, .3), (q + 1.7, 1.6), (q, 1.6)], 'pla', .95)
    for i in range(4): j = (i + 1) % 4; G.quad([P0[i], P0[j], P1[j], P1[i]], [(q, 0), (q + 2.2, 0), (q + 1.9, 1.5), (q + .3, 1.5)], 'pla', .9)
def bar(a, b, r, o, t=.8):                          # flat bar seen from two sides, for rails, posts, rungs
    e = unit(np.cross(b - a, o)) * r; q = ro('cab', 5); L = np.linalg.norm(b - a); Q = [a - e, b - e, b + e, a + e]; uv = [(q, 0), (q + L, 0), (q + L, .3), (q, .3)]; G.quad(Q, uv, 'cab', t); k = unit(np.cross(Q[1] - Q[0], Q[2] - Q[0])) * .03; G.quad([p_ - k for p_ in Q[::-1]], uv[::-1], 'cab', t * .8)
def rail(P, h=1.1, r=.045, t=.8):                   # handrail with posts; thin, so near only
    if LOD: return
    P = [A(p, float) for p in P]
    for a, b in zip(P, P[1:]):
        L = np.linalg.norm(b - a); m = max(1, round(L / 3.2))
        o = np.cross(b - a, (0, 1, 0)) + V(0, .01, 0)
        for z in (h,): bar(a + V(0, z, 0), b + V(0, z, 0), r, o, t)
        for i in range(m + 1): p = a + (b - a) * i / m; bar(p, p + V(0, h, 0), r, o, t)
def ladder(s, u, y0, y1, d, w=.5):
    if LOD: return
    for x in (-w / 2, w / 2): bar(fp(s, u + x, y0, d), fp(s, u + x, y1, d), .06, BASIS[s][1], .9)
    for y in np.arange(y0 + .5, y1, 1.2): q = ro('cab', 1); G.quad([fp(s, u - w / 2, y, d), fp(s, u + w / 2, y, d), fp(s, u + w / 2, y + .08, d), fp(s, u - w / 2, y + .08, d)], [(q, 0), (q + .5, 0), (q + .5, .3), (q, .3)], 'cab', .9)
def corbels(s, u0, u1, n, y, d, dp, h, w=.6, ch='ash'):
    for i in range(n):                              # stepped brackets under a gallery
        u = u0 + (u1 - u0) * i / (n - 1); P0 = [fp(s, u - w / 2, y - h, d), fp(s, u + w / 2, y - h, d), fp(s, u + w / 2, y, d + dp), fp(s, u - w / 2, y, d + dp)]; q = ro(ch, 2); L = math.hypot(h, dp)
        G.quad(P0, [(q, 0), (q + w, 0), (q + w, L), (q, L)], ch, .8)
        for a, fl in ((-w / 2, 0), (w / 2, 1)): T_ = [fp(s, u + a, y - h, d), fp(s, u + a, y, d + dp), fp(s, u + a, y, d)]; uv = [(q, 0), (q + dp, h), (q, h)]; G.tri(T_ if not fl else [T_[0], T_[2], T_[1]], uv if not fl else [uv[0], uv[2], uv[1]], ch, .75)
def crenels(s, w, y, d, h, n, ch='ash', th=.6):
    if LOD: return
    for i in range(n): u = (i + .5) / n * w - w / 2; fbox(s, u, y + h / 2, d - th / 2, (w / n * .56, h, th), ch, .95, top='top', skip='-y-z')
def lamp(p, D, r=1.1, n=8):                        # searchlight: drum, lens, yoke
    n = 5 if LOD else n; D = unit(A(D, float)); p = A(p, float); lathe(p - D * r * .7, [(0, 0, 'tri'), (0, r * .75, 'tri'), (r * .3, r, 'pla'), (r * 1.35, r, 'pla')] if not LOD else [(0, r * .7, 'tri'), (r * 1.35, r, 'pla')], n, .9, d=D); M = frame_of(D); c = p + D * r * .62
    for j in range(n): a, b = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n; f = lambda q: M[:, 0] * math.cos(q) + M[:, 1] * math.sin(q); g = lambda q: (.5 + .44 * math.cos(q), .5 + .44 * math.sin(q)); G.tri([c, c + f(a) * r * .93, c + f(b) * r * .93], [(.5, .5), g(a), g(b)], 'lens', 1.)
    if not LOD: x = M[:, 0]; [beam(p + x * r * 1.1 * k, p + x * r * .5 * k - V(0, r * 1.7, 0), .14, ch='tri') for k in (-1, 1)]

def build(lod):
    global G, LOD, R
    G, LOD, R = Geo(), lod, np.random.default_rng(12); PL = plan()
    # ------------------------------------------------ walls
    for k, (y0, h, hw, n, fl) in enumerate(SEC):
        bw = n * 1.6 if k < 3 else 2.8; top = y0 + h; pw = hw - bw; pd = [.75, .7, .6, .45][k]
        for s in range(4):
            if k == 0:
                us = nodes(-bw, bw, 1.07 if not lod else 5.4); lo = [torn(s, (a + b) / 2) for a, b in zip(us, us[1:])]; hu, hy, hr, hq = HOLE[1:]
                for a, b, la in zip(us, us[1:], lo): wallfill(k, s, a, b, (la, la), (-75., -75.), hw, PL)
                if s or lod: wallfill(k, s, -bw, bw, (-75., -75.), (top, top), hw, PL)
                else:                               # round the shell hole the wall is cut finely, elsewhere storeys run whole
                    f = h / fl; h0, h1 = y0 + 4 * f, y0 + 8 * f; wallfill(k, s, -bw, bw, (y0, y0), (h0, h0), hw, PL); wallfill(k, s, -bw, bw, (h1, h1), (top, top), hw, PL); e0, e1 = hu - hr, hu + hr; wallfill(k, s, -bw, e0, (h0, h0), (h1, h1), hw, PL); wallfill(k, s, e1, bw, (h0, h0), (h1, h1), hw, PL); us2 = nodes(e0, e1, .75)
                    hz = [[math.sqrt(max(0, 1 - ((u - hu) / hr) ** 2)) * hq * (.75 + .45 * R2[i + o]) for i, u in enumerate(us2)] for o in (300, 400)]
                    for i in range(len(us2) - 1): c, e = us2[i:i + 2]; lo2, hi2 = (hy - hz[1][i], hy - hz[1][i + 1]), (hy + hz[0][i], hy + hz[0][i + 1]); wallfill(k, s, c, e, (h0, h0), lo2, hw, PL); wallfill(k, s, c, e, hi2, (h1, h1), hw, PL); ragged(s, [c, e], lo2, hw, 1.1, up=True); ragged(s, [c, e], hi2, hw, 1.1)
                for i, l in enumerate(lo):
                    a, b = us[i:i + 2]; ragged(s, [a, b], [l, l], hw, 1.0, inner=-75.)
                    if not lod and i and abs(lo[i - 1] - l) > .1: m = max(lo[i - 1], l); n_ = min(lo[i - 1], l); sg = 1 if l > lo[i - 1] else -1; Q = [fp(s, a, n_, hw), fp(s, a, n_, hw - 1.), fp(s, a, m, hw - 1.), fp(s, a, m, hw)]; q = ro('rub', 2); uv = [(q, 0), (q + 1, 0), (q + 1, min(3.4, m - n_)), (q, min(3.4, m - n_))]; G.quad(Q if sg > 0 else Q[::-1], uv if sg > 0 else uv[::-1], 'rub', .9)
            elif k < 3: wallfill(k, s, -bw, bw, (y0, y0), (top, top), hw, PL)
            else:
                for q in range(fl): a = y0 + q * 4.; st, off, tn = PL[k, s, q]; G.quad([fp(s, -bw, a, hw), fp(s, bw, a, hw), fp(s, bw, a + 4, hw), fp(s, -bw, a + 4, hw)], [(off, 0), (off + 6.4, 0), (off + 6.4, FL), (off, FL)], st, tn)
            # pilasters: riveted iron between the bays, stone on the middle stage
            for i in range(1, n) if k < 3 else ():
                u = -bw + i * 3.2; pc = 'gir'; w = .62 if k != 1 else .75; dp = .5; ylo = torn(s, u) + R.uniform(-3, 1.5) if k == 0 else y0; seg = [(ylo, top)]
                if s == 0 and k == 0 and abs(u - hu) < hr: z = math.sqrt(1 - ((u - hu) / hr) ** 2) * hq; seg = [(ylo, hy - z * R.uniform(.7, 1.)), (hy + z * R.uniform(.2, .9), top)]
                for a, b in seg:
                    if lod: panel(fp(s, u - w / 2, a, hw + dp), BASIS[s][0] * w, V(0, b - a, 0), pc, .95)
                    else: fbox(s, u, (a + b) / 2, hw + dp / 2, (w, b - a, dp), pc, .95, skip='-z+y' if k == 0 else '-z+y-y', bot='rub')
            # string courses
            for q in range(3, fl, 3) if k < 3 else ():
                if s == 0 and k == 0 and q == 6: continue
                y = y0 + q * h / fl; dp = .35
                if not lod: r_, o_ = BASIS[s]; panel(fp(s, -bw, y - .45, hw + dp), r_ * 2 * bw, V(0, .5, 0), 'led', 1.); panel(fp(s, -bw, y + .05, hw + dp), r_ * 2 * bw, -o_ * dp, 'top', 1.)
            # corner piers: two outer faces and their returns, running down broken below the tear
            r_, o_ = BASIS[s]; D = hw + pd; ch = .55 if not lod else 0.
            for side in (-1, 1):
                yb = y0 if k else ([-86.6, -79.2, -91., -82.4][s] if side > 0 else [-86.6, -79.2, -91., -82.4][(s + 3) % 4]); hh = top + (5 if k < 3 else 1.) - yb
                a, b = (bw, hw + pd - ch) if side > 0 else (-hw - pd + ch, -bw); panel(fp(s, a, yb, D), r_ * (b - a), V(0, hh, 0), 'ash' if k < 2 else 'con' if k == 2 else 'pla', [.96, .92, .95, .9][k], turn=False)
                u = side * bw; q = fp(s, u, yb, hw if side > 0 else hw + pd); panel(q, o_ * pd * side, V(0, hh, 0), 'ash' if k < 2 else 'con', .85, bands=(max(1, round(hh / 14)) if not lod else 1), turn=False)
            c0 = fp(s, hw + pd - ch, yb, D); yb = y0 if k else [-86.6, -79.2, -91., -82.4][s]; hh = top + (5 if k < 3 else 1.) - yb; c0 = fp(s, hw + pd - ch, yb, D); c1 = fp(s, hw + pd, yb, D - ch)
            if k == 0:
                for sd, sg in ((s * 2, 1), (s * 2 + 1, -1)): yy = [-86.6, -79.2, -91., -82.4][s if sg > 0 else (s + 3) % 4]; a = bw if sg > 0 else -hw - pd; stump(fp(s, a, yy, D - .06), r_ * (hw + pd - bw), o_, yy, 'ash', .96, sd, 1.4)
            panel(c0, c1 - c0, V(0, hh, 0), 'ash' if k < 2 else 'con' if k == 2 else 'pla', 1., turn=False) if not lod else 0
    # pier heads: battered base, cap, pyramid roof with finial
    for k, (y0, h, hw, n, fl) in enumerate(SEC[:3]):
        pw = hw - n * 1.6; pd = [.75, .7, .6][k]; c = hw + pd - (pw + pd) / 2; w = pw + pd; y = y0 + h + 5
        for s in range(4):
            o = fp(s, c, y, c); M = BASIS[s][0]; RM = np.stack([BASIS[s][0], V(0, 1, 0), BASIS[s][1]], 1)
            if k == 0: continue
            box(o + V(0, .25, 0), (w + .7, .7, w + .7), 'led', 1., RM, top='top'); r8 = w * .62
            for a, hq in ((0, 0),): lathe(o + V(0, .6, 0), [(0, w * .66, 'top')] * (not lod) + [(.9 if not lod else 0, w * .52, 'roof'), (4.4 if k == 1 else 5.2, .12, 'roof')], 4, .8, math.pi / 4, smooth=False)
            tube([o + V(0, 4.6, 0), o + V(0, 8.2, 0)], [.13, .04], 3, 'cab')
            if not lod:
                for z in (y - 3.6, y - 1.9): fbox(s, hw - pw / 2 + .3, z, hw + pd + .02, (.7, 1.0, .06), 'cab', .5, skip='-z')
    # battered buttresses on the lower stage
    for s in range(4):
        for side in (-1, 1):
            r_, o_ = BASIS[s]; w = 2.6; u = side * 9.9; d0 = 12.75; y1 = -47. + (s % 2) * 3.7; yb = -75. - [1.2, 4.6, 3.1, 7.4][s] - side * 1.9; dp = 2.7
            f = lambda x, y, e: fp(s, x, y, d0 + e); zz = [yb, -60., y1] if not lod else [yb, y1]; ee = [dp, dp * .72, 0.] if not lod else [dp, 0.]
            for a, b, ea, eb in zip(zz, zz[1:], ee, ee[1:]):
                nn = 1 if lod else 2
                for i in range(nn):
                    a1, b1, e1, e2 = a + (b - a) * i / nn, a + (b - a) * (i + 1) / nn, ea + (eb - ea) * i / nn, ea + (eb - ea) * (i + 1) / nn; q = ro('ash', 3); G.quad([f(u - w / 2, a1, e1), f(u + w / 2, a1, e1), f(u + w / 2, b1, e2), f(u - w / 2, b1, e2)], [(q, 0), (q + w, 0), (q + w, 7.4), (q, 7.4)], 'ash', 1.)
                    for sg in (-1, 1): x = u + sg * w / 2; Q = [f(x, a1, 0), f(x, a1, e1), f(x, b1, e2), f(x, b1, 0)]; uv = [(q, 0), (q + e1, 0), (q + e2, 7.4), (q, 7.4)]; G.quad(Q[::-1] if sg > 0 else Q, uv[::-1] if sg > 0 else uv, 'ash', .88)
            q = ro('rub', 3); G.quad([f(u - w / 2, yb, 0), f(u + w / 2, yb, 0), f(u + w / 2, yb, dp), f(u - w / 2, yb, dp)], [(q, 0), (q + w, 0), (q + w, dp), (q, dp)], 'rub'); stump(f(u - w / 2, yb, dp - .05), r_ * w, o_, yb, 'ash', 1., s * 5 + side + 20, 1.5)
    for f in (core_and_tear, galleries, outside, crown): n0 = len(G.p); f(lod); print(f.__name__, len(G.p) - n0, 'walls' if f is core_and_tear else '', n0 if f is core_and_tear else '')
    return G

RST = (.92, .68, .52)                               # steel torn open: scale and rust, no paint left
def core_and_tear(lod):
    # floor that closes the shaft, broken slabs hanging below it, core walls, columns and girders
    def slab(y, hw, dx, dz, tilt, sd, th=.8):
        r = np.random.default_rng(sd); n = 7 if lod else 16; M = euler(tilt[0], 0, tilt[1]); c = V(dx, y, dz); P = []
        for i in range(n): a = 2 * math.pi * i / n + .1; q = 1 / max(abs(math.cos(a)), abs(math.sin(a))); P.append(V(math.cos(a) * q, 0, math.sin(a) * q) * hw * (1 - r.random() ** 1.6 * (.62 if y < -76 else .0)))
        W = [c + M @ p for p in P]; dn = M @ V(0, -th, 0); C = CH['con']
        for i in range(n):
            j = (i + 1) % n; g = lambda p: ((p[0] + 13) % 40, min(3.7, abs(p[2]) / hw * 3.7)); G.tri([c, W[j], W[i]], [g(p) for p in (V(0, 0, 0), P[j], P[i])], 'con', .8); G.tri([c + dn, W[i] + dn, W[j] + dn], [g(p) for p in (V(0, 0, 0), P[i], P[j])], 'con', .62)
            L = min(9., np.linalg.norm(W[j] - W[i])); u = ro('sla', L); G.quad([W[j] + dn, W[i] + dn, W[i], W[j]], [(u, 0), (u + L, 0), (u + L, .8), (u, .8)], 'sla', 1.15)
            if not lod and y < -76:                 # rods and mesh left hanging out of the edge
                for _ in range(i % 3 == 0): f = r.random(); p = W[i] * (1 - f) + W[j] * f; o = unit((p - c) * V(1, 0, 1)); l = r.uniform(.8, 2.6); x_ = p + dn * .5 + o * l * .5 + V(0, -.15 * l, 0); x2 = np.cross(o, (0, 1, 0)); bar(p + dn * .5, x_, .07, x2 + V(0, .5, 0), 1.2); bar(x_, x_ + o * l * .25 + V(r.uniform(-.4, .4), -l * .75, r.uniform(-.4, .4)), .07, x2 + o, 1.2)
        return W
    panel(V(-11.6, -75.3, -11.6), V(23.2, 0, 0), V(0, 0, 23.2), 'con', .6, bands=3 if lod else 6)
    for s in range(4):                              # inside faces and foot of each corner pier where it hangs free
        r_, o_ = BASIS[s]; yb = [-86.6, -79.2, -91., -82.4][s]; y2 = -75.2; q = 4.75; panel(fp(s, 8, yb, 8), o_ * q, V(0, y2 - yb, 0), 'rub', .6, bands=max(1, round((y2 - yb) / 5))); panel(fp(s, 8 + q, yb, 8), -r_ * q, V(0, y2 - yb, 0), 'rub', .6, bands=max(1, round((y2 - yb) / 5))); panel(fp(s, 8, yb, 8), r_ * q, o_ * q, 'rub', .9, bands=1)
    L = [(-78.9, 10.6, .3, -.4, (.02, .01), 2), (-82.6, 10., -.8, .4, (-.03, .03), 3), (-86.4, 8.7, .9, -.6, (.05, -.04), 4), (-90.4, 7.2, -.9, .8, (-.06, .08), 9), (-94.6, 5.4, .8, .3, (.12, -.09), 6), (-98.6, 3.8, -.3, -.5, (-.14, .16), 7)]
    for i, a in enumerate(L):
        if lod and i % 2: continue
        slab(*a)
    r = np.random.default_rng(77)
    for i, (y, hw, dx, dz, _, sd) in enumerate(L):  # partition walls standing on or hanging from each floor
        for j in range((1 if i < 4 and i % 2 == 0 else 0) if lod else (5 if i < 4 else 2)):
            a = (j % 4) * math.pi / 2 + (math.pi if j > 3 else 0); o = hw * r.uniform(.18, .62); w = hw * r.uniform(.7, 1.3); M = ry(a); u = r.random() * (25.6 - w); c = M @ V(r.uniform(-.2, .2) * hw, 0, o) + V(dx, y, dz); x, z = M[:, 0], M[:, 2]; hh = 3.25; cut = r.uniform(.2, 1.)
            pts = [c - x * w / 2, c + x * w / 2 * cut, c + x * w / 2 + V(0, hh * .5, 0), c + x * w / 2 + V(0, hh, 0), c - x * w / 2 + V(0, hh, 0)]; uv = [(u, 0), (u + w * (.5 + cut / 2), 0), (u + w, 1.85), (u + w, 3.7), (u, 3.7)]; th = z * .28
            for q in ((0, 1, 2), (0, 2, 3), (0, 3, 4)): G.tri([pts[k] + th for k in q], [uv[k] for k in q], 'room', 1.); G.tri([pts[k] - th for k in q[::-1]], [uv[k] for k in q[::-1]], 'room', .9)
            if not lod:
                for a_, b_ in ((0, 1), (1, 2), (2, 3), (4, 0)): p0, p1 = pts[a_], pts[b_]; G.quad([p0 - th, p1 - th, p1 + th, p0 + th], [(1, 0), (3, 0), (3, .8), (1, .8)], 'sla', .9)
    for x in (-3.2, 3.2):                           # the lift and stair core keeps going deepest
        for z in (-3.2, 3.2):
            yb = [-97, -101, -94, -103.5][int(x > 0) * 2 + int(z > 0)]; k = r.uniform(-1.5, 1.5, 2); a, b, c = V(x, -75, z), V(x, yb + 7, z), V(x + k[0], yb, z + k[1]); beam(a, b, .75, ch='gir', t=.9); beam(b, c, .75, ch='gir', t=RST, ends=True)
    for x, z in ((0, -3.2), (-3.2, 0), (0, 3.2)):
        M = ry(0 if x == 0 else math.pi / 2); w = 5.6; bands = 3 if lod else 5
        for i in range(bands): u = r.random() * 19; h = 19 / bands; o = V(x, -75 - (i + 1) * h, z); e = M[:, 0]; k = 1 - i / bands * .45; panel(o - e * w / 2 * k, e * w * k, V(0, h, 0), 'room', .85, bands=1, dbl=True)
    for s in range(4):                              # edge girders, columns and what is left of the frame, bent outward
        ro_, oo = BASIS[s]
        for i, u in enumerate((-8.2, -3.6, 1.2, 6.2)):
            l = r.uniform(5, 17) if not (lod and i in (0, 3)) else 0
            if not l: continue
            b = r.uniform(-.6, 2.6); y0 = -76.; a = fp(s, u, y0, 10.2); m = fp(s, u + r.uniform(-.6, .6), y0 - l * .62, 10.1); c = fp(s, u + r.uniform(-2, 2), y0 - l, 10.1 + b); beam(a, m, .55, .5, 'gir', RST); beam(m, c, .5, .42, 'gir', RST, ends=True)
        for y, k in ((-79.2, 1.), (-82.9, .85), (-86.7, .6)):
            if lod and y < -80: continue
            w = 19 * k * r.uniform(.7, 1.); u = r.uniform(-1, 1) * (19 - w) / 2; a, c = fp(s, u - w / 2, y + r.uniform(-1.6, 0), 10.2), fp(s, u + w / 2, y + r.uniform(-1.6, 0), 10.2 + r.uniform(-1, 1.5)); m = a * .45 + c * .55 + oo * r.uniform(-.3, 1.) + V(0, r.uniform(-1.4, .1), 0); beam(a, m, .45, .85, 'gir', RST, ends=True); beam(m, c, .45, .8, 'gir', RST, ends=True)
    for i in range(5 if lod else 20):               # loose girders, pipes and rods dangling
        a = r.random() * 6.28; q = r.uniform(2, 10); y = r.uniform(-90, -77) if q < 7 else r.uniform(-84, -77); p = V(math.cos(a) * q, y, math.sin(a) * q); l = r.uniform(4, 12); d = unit(V(math.cos(a) * r.uniform(-.2, .7), -1, math.sin(a) * r.uniform(-.2, .7)))
        if i % 3 == 0: m = p + d * l * .55; w = r.uniform(.3, .55); beam(p, m, w, ch='gir', t=RST); beam(m, m + (d + V(r.uniform(-.5, .5), 0, r.uniform(-.5, .5))) * l * .4, w, ch='gir', t=RST, ends=True)
        elif i % 3 == 1: tube([p, p + d * l * .55, p + d * l * .8 + V(r.uniform(-1, 1), 0, r.uniform(-1, 1)), p + d * l + V(r.uniform(-2, 2), 0, r.uniform(-2, 2))], r.uniform(.10, .28), 5, 'pip', 1.)
        elif not lod: tube([p + V(0, 2, 0), p + d * l * .5, p + d * l + V(r.uniform(-1, 1), 0, r.uniform(-1, 1))], .06, 3, 'cab', 1.2)
    beam(V(1.5, -92, -1), V(.9, -99.5, .1), .5, ch='gir', t=RST); beam(V(.9, -99.5, .1), V(-.8, -105.9, .9), .46, ch='gir', t=RST, ends=True)
    for i in range(5 if lod else 20):               # lumps of masonry still held by the rods
        a = r.random() * 6.28; q = r.uniform(1, 10.6); y = -76.5 - r.random() ** .8 * (27 - q * 1.5); s = r.uniform(1., 3.3) * (1.25 if lod else 1.); lump(V(math.cos(a) * q, y, math.sin(a) * q), s, r)
    for i, (s, u, y, w, h, rz, rx) in enumerate(((0, -5.2, -86.5, 4.2, 5.2, .22, .2), (1, 3.4, -85., 5., 4., -.3, .35), (2, -2.6, -88., 4.4, 5.6, .15, -.2), (3, 2.8, -87.2, 3.8, 5., -.2, .28), (0, 3.9, -90.8, 3.4, 4.4, -.35, .1), (3, -4.4, -83.6, 4., 3.2, .3, .5))):
        if lod and i > 3: continue                  # panes of the outer wall, windows and all, hanging by their rods
        M = np.stack([BASIS[s][0], V(0, 1, 0), BASIS[s][1]], 1) @ euler(rx, 0, rz); o = fp(s, u, y, 9.6 - (-80 - y) * .25); st = 'fA' if i % 2 else 'fD'; q = 3.2 * [1, 4, 9, 12, 14, 7][i]
        n = 4; bot = [-h / 2 + R2[i * 9 + j] * h * .5 for j in range(n)]; top = [h / 2 - R2[i * 9 + j + 5] * h * .4 for j in range(n)]
        for j in range(n):
            x0, x1 = -w / 2 + w * j / n, -w / 2 + w * (j + 1) / n; g = lambda x, y, z: o + M @ V(x, y, z); v = lambda y: np.clip((y + h / 2) / h, 0, 1) * FL; a, b = bot[j], top[j]; U0, U1 = q + (x0 + w / 2), q + (x1 + w / 2)
            G.quad([g(x0, a, .4), g(x1, a, .4), g(x1, b, .4), g(x0, b, .4)], [(U0, v(a)), (U1, v(a)), (U1, v(b)), (U0, v(b))], st, 1.); G.quad([g(x1, a, -.4), g(x0, a, -.4), g(x0, b, -.4), g(x1, b, -.4)], [(1 + j, .2), (j, .2), (j, 3.4), (1 + j, 3.4)], 'rub', .9)
            G.quad([g(x0, a, -.4), g(x1, a, -.4), g(x1, a, .4), g(x0, a, .4)], [(j, 0), (j + 1, 0), (j + 1, 1), (j, 1)], 'rub'); G.quad([g(x0, b, .4), g(x1, b, .4), g(x1, b, -.4), g(x0, b, -.4)], [(j, 0), (j + 1, 0), (j + 1, 1), (j, 1)], 'rub')
            for x, k in ((x0, 0), (x1, 1)): Q = [g(x, a, -.4), g(x, a, .4), g(x, b, .4), g(x, b, -.4)]; uv = [(j, 0), (j + 1, 0), (j + 1, 3), (j, 3)]; G.quad(Q[::-1] if k else Q, uv[::-1] if k else uv, 'rub', .95)
    # rooms behind the shell hole
    s, hu, hy, hr, hq = HOLE; r_, o_ = BASIS[s]; y1 = -56.47; dp = 5.
    if lod:
        P_ = [fp(s, hu + hr * .92 * math.cos(a) * k, hy + hq * .8 * math.sin(a) * k, 12.55) for a, k in ((0, 1), (.8, .85), (1.7, 1.), (2.5, .8), (3.3, 1.), (4.1, .9), (4.8, .75), (5.6, 1.))]
        for i in range(1, 7): G.tri([P_[0], P_[i], P_[i + 1]], [(1, 1), (2, 1), (2, 2)], 'rub', .10)
        return
    x0, x1, z0, z1, d0, d1 = hu - 6.6, hu + 5.2, -60.9, -48.4, 5.6, 11.9; W_ = x1 - x0; H_ = z1 - z0     # the dark behind: a closed room so no sky shows through
    panel(fp(s, x0, z0, d0), r_ * W_, V(0, H_, 0), 'room', .5); panel(fp(s, x0, z0, d1), -o_ * (d1 - d0), V(0, H_, 0), 'room', .6); panel(fp(s, x1, z0, d0), o_ * (d1 - d0), V(0, H_, 0), 'room', .6); panel(fp(s, x0, z0, d1), r_ * W_, -o_ * (d1 - d0), 'con', .5, bands=1); panel(fp(s, x0, z1, d0), r_ * W_, o_ * (d1 - d0), 'con', .4, bands=1)
    for y, u0, u1 in ((-60.2, hu - 6, hu + 6), (-56.5, hu - 5.2, hu + 4.4), (-52.8, hu - 5.6, hu + 5.4), (-49.1, hu - 6, hu + 6)):
        for a in np.arange(u0, u1 - .1, 2.): b = min(u1, a + 2.); e0, e1 = (11.6 - R2[int(a * 7) % 80 + 200] * 2.8, 11.6 - R2[int(b * 7) % 80 + 200] * 2.8); q = ro('sla', 3); G.quad([fp(s, a, y - .5, e0), fp(s, b, y - .5, e1), fp(s, b, y, e1), fp(s, a, y, e0)], [(q, 0), (q + 2, 0), (q + 2, .8), (q, .8)], 'sla'); G.quad([fp(s, a, y, e0), fp(s, b, y, e1), fp(s, b, y, 6.), fp(s, a, y, 6.)], [(q, 0), (q + 2, 0), (q + 2, 3.7), (q, 3.7)], 'con', .8); G.quad([fp(s, a, y - .5, 6.), fp(s, b, y - .5, 6.), fp(s, b, y - .5, e1), fp(s, a, y - .5, e0)], [(q, 0), (q + 2, 0), (q + 2, 3.7), (q, 3.7)], 'con', .6)
    for i, y in enumerate((-60.2, -56.5, -52.8)): panel(fp(s, hu - 6.2, y, 6.2), r_ * 12.4, V(0, 3.3, 0), 'room', 1.)
    for u in (hu - 4.4, hu + .5, hu + 4.2): panel(fp(s, u, -60.2, 10.4), -o_ * 4.2, V(0, 11, 0), 'room', .9, dbl=True)
    for u, l, b in ((hu - 1.6, 4.5, 1.6), (hu + 1.7, 3., .8), (hu + 3, 5, 1.9)): a = fp(s, u, hy + hq * .8, 11.4); beam(a, a + V(0, -l * .5, 0) + o_ * .3, .3, .45, 'gir'); beam(a + V(0, -l * .5, 0) + o_ * .3, a + V(0, -l, 0) + o_ * b, .3, .45, 'gir', ends=True)
    for i in range(14): u = hu + r.uniform(-4.5, 4.5); y = [-56.7, -53., -49.4][i % 3]; a = fp(s, u, y, 11.); tube([a, a + o_ * 1.2 + V(0, -.2, 0), a + o_ * r.uniform(1.2, 2.) + V(0, -r.uniform(.8, 2.2), 0)], .055, 3, 'cab', 1.2)
    for i in range(6): lump(fp(s, hu + r.uniform(-4, 4), [-59.7, -56.1, -52.4][i % 3], r.uniform(9.5, 11.6)), r.uniform(.5, 1.2), r)
def lump(c, s, r):
    P = [c + V(x, y, z) * s * .5 * r.uniform(.55, 1.2, 3) + r.uniform(-.1, .1, 3) * s for x, y, z in ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1), (-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1))]; ch = 'rub' if r.random() < .7 else 'ash'; u = r.random() * 18
    for f in ((3, 2, 6, 7), (1, 0, 4, 5), (2, 1, 5, 6), (0, 3, 7, 4), (7, 6, 5, 4), (0, 1, 2, 3)): G.quad([P[i] for i in f], [(u, .5), (u + s, .5), (u + s, .5 + s), (u, .5 + s)], ch, r.uniform(.75, 1.1))

def galleries(lod):
    n16 = 8 if lod else 12
    def ring(y, w, h, d, parapet, corb, win='fF', out=1.7, sides=(0, 1, 2, 3)):
        """armoured gallery all round: corbels, plated wall with slits, red band, walk, parapet"""
        hw = w / 2
        for s in sides:
            r_, o_ = BASIS[s]; n = round(w / 3.2); off = [0, 3.2, 6.4, 1.6][s] + 3.2 * 2; wd = 3.2 * n
            G.quad([fp(s, -hw, y, hw), fp(s, hw, y, hw), fp(s, hw, y + h, hw), fp(s, -hw, y + h, hw)], [(off, 0), (off + wd, 0), (off + wd, FL), (off, FL)], win, .95)
            panel(fp(s, -hw, y, d), r_ * w, o_ * (hw - d), 'con', .6, bands=1)
            if corb: corbels(s, -hw + .9, hw - .9, corb if not lod else max(3, corb // 2), y, d, hw - d - .15, 2.6)
            panel(fp(s, -hw - .25, y + h, hw + .25), r_ * (w + .5), V(0, .55, 0), 'led', 1.); panel(fp(s, -hw - .25, y + h, d), r_ * (w + .5), o_ * (hw + .25 - d), 'top', .7); panel(fp(s, -hw - .25, y + h + .55, hw + .25), r_ * (w + .5), -o_ * (hw - d), 'top', 1.)
            if parapet: panel(fp(s, -hw, y + h + .55, hw), r_ * w, V(0, parapet, 0), 'red' if parapet > 1.3 else 'pla', 1.); panel(fp(s, hw, y + h + .55, hw - .35), -r_ * w, V(0, parapet, 0), 'pla', .7); panel(fp(s, -hw, y + h + .55 + parapet, hw), r_ * w, -o_ * .35, 'top')
    # the great gallery at the first setback
    ring(-17.2, 28.2, 3.7, 12., 1.8, 9)
    for s in range(4):
        crenels(s, 22, -11.15 + .0, 14.1, .85, 7, 'ash')
        for u in ((-6.4, 0., 6.4) if s != 2 else (-6.4, 6.4)): shield(s, u, -15.2, 14.1, 2.5, 2.1, 1.7); gun(s, u, -15.1, 15.4, 5.6 if u == 0 else 4.6, .34, .06, R.uniform(-.25, .25))
        o = fp(s, 13., 0, 13.); n = 4 if lod else 8     # corner turret with a hat
        lathe(o, [(-21.5, .5, 'ash'), (-17.6, 2.9, 'ash'), (-11.2, 3.0, 'pla'), (-10.9, 3.4, 'led'), (-10.3, 2.6, 'led'), (-8.6, 2.5, 'fF'), (-8.4, 3.1, 'tri'), (-5.4, 1.15, 'roof'), (-3.6, .12, 'roof')] if not lod else [(-21.5, .5, 'ash'), (-17.2, 3., 'ash'), (-10.6, 3.1, 'pla'), (-8.5, 2.7, 'fF'), (-3.6, .1, 'roof')], n, .95); tube([o + V(0, -3.8, 0), o + V(0, .6, 0)], [.12, .05], 3, 'cab')
        c = unit(o); M = lambda: None
        for a in ((-.0,) if lod else (-.55, .55)):    # quick-firers in the turret, on the diagonal
            D = ry(a) @ c; lathe(o + V(0, -14.6, 0) + D * 2.6, [(0, .5, 'tri'), (.5, .24, 'tri'), (2.9, .15, 'tri'), (2.9, 0, 'cab')] if not lod else [(0, .35, 'tri'), (2.9, .16, 'tri')], 3 if lod else 5, .7, d=unit(D + V(0, .12, 0)))
    # half-way gun balconies on three sides
    for s, u, w in ((0, -4.8, 6.6), (1, 0., 10.), (3, 3.2, 8.2)):
        y = -41.7; r_, o_ = BASIS[s]; d1 = 12.; d2 = 14.6
        if lod: fbox(s, u, y + .5, 13.3, (w, 2.4, 2.6), 'pla', .85, skip='-z'); gun(s, u, y + 1.65, d2 - .3, 3.8, .3); continue
        corbels(s, u - w / 2 + .4, u + w / 2 - .4, 3 if lod else 5, y, d1, 2.3, 2.6, .5, 'gir'); fbox(s, u, y + .2, (d1 + d2) / 2, (w, .4, d2 - d1), 'gir', .9, top='top', skip='-z'); fbox(s, u, y + 1.05, d2 - .1, (w, 1.35, .2), 'pla', 1.); [fbox(s, u + q * (w / 2 - .1), y + 1.05, (d1 + d2) / 2, (.2, 1.35, d2 - d1), 'pla', .95, skip='-z+z') for q in (-1, 1)]
        for g in ((0,) if w < 7 else (-w / 4, w / 4)): shield(s, u + g, y + 1.6, d2 - 1.5, 2., 1.8, 1.4); gun(s, u + g, y + 1.65, d2 - .3, 3.8, .27, .1, R.uniform(-.4, .4))
        fbox(s, u, y + 4.3, d1 + .9, (w * .9, .16, 1.9), 'roof', .8, skip='-z')
    # second setback: a lighter ring
    ring(29.4, 22.4, 3.0, 9.6, 1.1, 7)
    for s in range(4):
        for u in ((-5., 5.) if s != 2 else (0.,)): gun(s, u, 31.3, 11.2, 3.4, .24, .16, R.uniform(-.3, .3))
        if not lod: rail([fp(s, -11, 34.05, 11.), fp(s, 11, 34.05, 11.)], 1.8)
    # the drum
    y = 46.6; ph = math.pi / n16
    lathe((0, 0, 0), [(y - 4.2, 7.2, 'con'), (y, 9.6, 'con'), (y + .5, 9.7, 'led'), (y + 4.1, 9.7, 'fF'), (y + 4.6, 10.1, 'led'), (y + 4.6, 9.2, 'top'), (y + 5.8, 9.2, 'red'), (y + 5.8, 8.8, 'top'), (y + 4.6, 8.8, 'pla'), (y + 4.7, 7., 'top')] if not lod else [(y - 4.2, 7.2, 'con'), (y, 9.6, 'con'), (y + 4.6, 9.8, 'fF'), (y + 5.8, 9.2, 'red'), (y + 5.4, 7., 'top')], n16, .97, ph)
    for j in range(8): a = j * math.pi / 4 + .39; D = V(math.sin(a), .1, math.cos(a)); lathe(V(0, y + 2.45, 0) + D * V(9.3, 0, 9.3), [(0, .62, 'tri'), (.8, .29, 'tri'), (3.9, .18, 'tri'), (3.9, 0, 'cab')] if not lod else [(0, .5, 'tri'), (3.9, .2, 'tri')], 3 if lod else 5, .7, d=unit(D))

def outside(lod):
    # flying fins on the upper stage, stepped like the old ones
    for j in range(8):
        a = j * math.pi / 4; M = ry(a); d = [7.2, 9.6][j % 2]; e = [11.3, 13.4][j % 2] - .5; w = 1.1 if j % 2 == 0 else 1.5; pr = [(d - 1, 34.), (e, 34.), (e, 40.), (e - .9, 41.5), (d + .4, 45.2 if j % 2 == 0 else 56.), (d - 1, 47. if j % 2 == 0 else 58.5)]; f = lambda p, x: M @ V(x, p[1], p[0]); q = ro('ash', 9)
        for sg in (-1, 1):
            for t in ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)): Q = [f(pr[i], sg * w / 2) for i in t]; uv = [(q + pr[i][0] - 6, (pr[i][1] - 34) % 1e9 * 7.4 / 25) for i in t]; G.tri(Q if sg < 0 else Q[::-1], uv if sg < 0 else uv[::-1], 'ash', .9)
        for a_, b_ in ((1, 2), (2, 3), (3, 4), (4, 5)): p0, p1 = pr[a_], pr[b_]; L = min(7.4, math.hypot(p1[0] - p0[0], p1[1] - p0[1])); G.quad([f(p0, -w / 2), f(p0, w / 2), f(p1, w / 2), f(p1, -w / 2)], [(q, 0), (q + w, 0), (q + w, L), (q, L)], 'ash' if a_ < 3 else 'top' if L < 1.6 else 'ash', 1.02)
    # middle stage: crossed girders bolted over the outer bays
    for s in range(4):
        for u in ((-4.8, 4.8) if s in (1, 3) else (-4.8,) if s == 0 else ()):
            for i, y in enumerate((-6., 5.5, 17.)):
                if lod: [G.quad([fp(s, u - g * 1.5 - .22, y, 10.6), fp(s, u - g * 1.5 + .22, y, 10.6), fp(s, u + g * 1.5 + .22, y + 11, 10.6), fp(s, u + g * 1.5 - .22, y + 11, 10.6)], [(0, 0), (0, 1.5), (11, 1.5), (11, 0)], 'gir') for g in (-1, 1)]; continue
                d = 10.45; w = 1.5; h = 11.
                if s == 0 and i == 1 and False: continue
                beam(fp(s, u - w, y, d), fp(s, u + w, y + h, d), .4, .5, 'gir', 1.); beam(fp(s, u + w, y, d + .12), fp(s, u - w, y + h, d + .12), .32, .5, 'gir', 1.); beam(fp(s, u - 1.9, y, d), fp(s, u + 1.9, y, d), .3, .6, 'gir', .95)
    # lift tower: open lattice up the left face, winch house on top
    s, u0, d0, d1 = 3, -4.6, 13.2, 16.4; w = 1.7; y0, y1 = -66., 17.; nb = 4 if lod else 11
    for u in (-w, w):
        for d in (d0, d1): yy = y0 - R.uniform(0, 3); beam(fp(s, u0 + u, yy, d), fp(s, u0 + u, y1, d), .34, ch='gir', t=.95, ends=not lod)
    for i in range(nb):
        a, b = y0 + (y1 - y0) * i / nb, y0 + (y1 - y0) * (i + 1) / nb; z = 1 if i % 2 else -1
        for (ua, da), (ub, db) in (((-w, d1), (w, d1)), ((w, d0), (w, d1)), ((-w, d1), (-w, d0))):
            if lod and da != db: continue
            P0, P1 = (ua, da), (ub, db); P0, P1 = (P0, P1) if z > 0 else (P1, P0); tube([fp(s, u0 + P0[0], a, P0[1]), fp(s, u0 + P1[0], b, P1[1])], .11, 3, 'tri', .95); tube([fp(s, u0 + ua, b, da), fp(s, u0 + ub, b, db)], .13, 3, 'tri', .95) if not lod else 0
        if i in (3, 5, 8, 10) and not lod: hh = 12.4 if b < -12 else 9.8; fbox(s, u0, b - .1, (hh + d0) / 2, (2.6, .2, d0 - hh), 'gir', .9, top='top', skip='-z+z'); rail([fp(s, u0 - 1.3, b, hh), fp(s, u0 - 1.3, b, d0)]); rail([fp(s, u0 + 1.3, b, hh), fp(s, u0 + 1.3, b, d0)])
    fbox(s, u0, -29.5, (d0 + d1) / 2, (2.7, 3.2, 2.5), 'pla', 1., top='roof'); fbox(s, u0, y1 + 1.8, (d0 + d1) / 2 - .4, (4.4, 3.6, 4.6), 'pla', .95, top='roof'); fbox(s, u0, y1 + 3.75, (d0 + d1) / 2 - .4, (5., .3, 5.2), 'roof', .8); fbox(s, u0, y1 + 1.2, 11., (2.4, .3, 5.), 'gir', .9, top='top')
    # zigzag stair on the right face
    if not lod:
        s = 1; d = 11.05; ua, ub = -3.0, 2.8
        for i in range(8):
            y = -10.6 + i * 3.75; p, q = (ua, ub) if i % 2 == 0 else (ub, ua); a, b = fp(s, p, y, d + .3), fp(s, q, y + 3.75, d + .3)
            for o in (-.45, .45): e = BASIS[s][1] * o; bar(a + e, b + e, .17, BASIS[s][1], .9)
            r_ = unit((b - a) * V(1, 0, 1)); G.quad([a - BASIS[s][1] * .45, a + BASIS[s][1] * .45, b + BASIS[s][1] * .45, b - BASIS[s][1] * .45][::1 if i % 2 else -1], [(0, 0), (0, .3), (5, .3), (5, 0)], 'tri', .7); G.quad([a - BASIS[s][1] * .45, a + BASIS[s][1] * .45, b + BASIS[s][1] * .45, b - BASIS[s][1] * .45][::-1 if i % 2 else 1], [(0, 0), (0, .3), (5, .3), (5, 0)], 'tri', .55)
            fbox(s, q + (.7 if q > 0 else -.7), y + 3.7, d - .1, (1.6, .14, 1.9), 'tri', .85); e = BASIS[s][1] * .45; [bar(a + e + V(0, z, 0), b + e + V(0, z, 0), .05, BASIS[s][1], .9) for z in (1.05,)]; m = q + (1.5 if q > 0 else -1.5); rail([fp(s, q, y + 3.77, d + .8), fp(s, m, y + 3.77, d + .8), fp(s, m, y + 3.77, d - .9)])
    # pipes down the left and front, brackets, broken off at the tear
    r = np.random.default_rng(8); hot = [(3, 4.2, .42, -20.5), (3, 5.2, .30, -20.5), (3, 6.0, .30, -34.), (0, 7.1, .34, -20.5), (0, 7.75, .20, -44.), (2, -6.4, .55, 28.), (2, -5.0, .38, 28.), (2, 2.4, .25, -20.5), (1, 7.3, .28, -20.5), (1, -6.7, .22, -30.)]
    for i, (s, u, rr, yt) in enumerate(hot):
        if lod and rr < .40: continue
        yb = -75 - r.uniform(1, 14); d = 13.2 + rr; b = r.uniform(.5, 3); P_ = [fp(s, u, yt, 12. if yt < 0 else 11.), fp(s, u, yt, d)] if yt < 0 else [fp(s, u, yt, 12.), fp(s, u, -16., 14.7), fp(s, u, -21., 14.7), fp(s, u, -23., d)]
        P_ += [fp(s, u, -74, d), fp(s, u + r.uniform(-.8, .8), (yb - 74) / 2 - 1, d + b * .3), fp(s, u + r.uniform(-1.5, 1.5), yb, d + b)]; tube(P_, rr, 3 if lod else 5, 'pip', .95)
        if not lod: [fbox(s, u, y, 12.9, (rr * 2 + .3, .28, 1.3), 'tri', .9, skip='-z+y-y') for y in np.arange(-68, min(yt, -20) - 2, 11.1)]
    for s, u, y0, y1, d in ((0, -6.9, -38., -18., 12.65), (2, 6.6, -70., -20., 12.65), (0, 5.4, -10., 28., 10.4), (2, 0., 36., 46., 7.5)): ladder(s, u, y0, y1, d)
    if not lod:                                     # cable runs sagging between the stages
        for a, b, sg in ((fp(0, 8.4, 34, 10.9), fp(0, 12.6, -11, 14), 1.4), (fp(1, -8, 34, 10.9), fp(1, -12.6, -11, 14), 1.2), (fp(3, 7, 34, 10.9), fp(3, 9.6, -11, 14), 1.6), (fp(2, 5, 34, 10.9), fp(2, 8.6, -11, 14), 1.4)): tube([a, a * .7 + b * .3 + V(0, -sg, 0), a * .3 + b * .7 + V(0, -sg, 0), b], .07, 3, 'cab', .8)
        # balconies with railings, small doors
        for s, u, k, y in ((0, 3.2, 1, 4.4), (0, 0., 1, 15.6), (2, -3.2, 1, 8.), (2, 3.2, 0, -34.2), (0, 6.4, 0, -30.5), (0, 0, 2, 58.)): d = SEC[k][2]; fbox(s, u, y, d + .9, (2.9, .25, 1.8), 'led', .9, top='top', skip='-z'); rail([fp(s, u - 1.4, y + .1, d + .3), fp(s, u - 1.4, y + .1, d + 1.75), fp(s, u + 1.4, y + .1, d + 1.75), fp(s, u + 1.4, y + .1, d + .3)]); fbox(s, u, y - .5, d + .4, (2.2, .8, .8), 'led', .8, skip='-z+y')
        # plates bolted over old wounds
        for s, u, y, w, h, k in ((0, -6.4, -29.5, 3.3, 5.1, 0), (1, 3.4, -57., 4.4, 3.8, 0), (2, -2., -49., 5., 6.2, 0), (3, -1.2, -47., 3.6, 4.4, 0), (1, 4.8, 24., 2.9, 3.6, 1), (0, 1.6, 21., 2.8, 3.2, 1), (2, 3., 12., 3., 5., 1)): d = SEC[k][2]; fbox(s, u, y, d + .62, (w, h, .12), 'pla', 1.1 if k else .9, skip='-z', rot=None) if False else box(fp(s, u, y, d + .60), (w, h, .14), 'pla', 1.05, np.stack([BASIS[s][0], V(0, 1, 0), BASIS[s][1]], 1) @ euler(0, 0, R.uniform(-.03, .03)), skip='-z')
    # stacks at the back left of the middle setback
    for i, (x, z, rr, yt) in enumerate(((-7.7, -9.3, 1.15, 57.), (-4.9, -9.6, .85, 52.), (-9.8, -6., .85, 49.))):
        lathe((x, 0, z), [(33., rr * 1.35, 'bri'), (35.2, rr * 1.3, 'bri'), (35.6, rr * 1.05, 'led'), (yt - 1.8, rr * .88, 'bri'), (yt - 1.6, rr * 1.14, 'tri'), (yt - .4, rr * 1.1, 'tri'), (yt + .6, rr * .84, 'pip'), (yt + .2, 0, 'cab')] if not lod else [(33., rr * 1.3, 'bri'), (yt + .6, rr * .9, 'bri'), (yt - .5, 0, 'cab')], 4 if lod else 7, .95)
        if not lod: [lathe((x, 0, z), [(y, rr * 1.12, 'cab'), (y + .22, rr * 1.12, 'cab')], 8, 1.) for y in (39., 44.5)]; tube([V(x, yt - 2, z), V(x * .6, 46, z * .6)], .05, 3, 'cab')
    # red cloth: two on the front, one on each flank
    for s, u, yt, w, L, d in ((0, -1.6, 27.9, 3.1, 19., 10.35), (0, 8.0, 27.9, 3.1, 23., 10.5), (1, -8.1, 27.9, 3.1, 21., 10.5), (3, 8.1, 27.9, 3.1, 23., 10.5)):
        n, m = (3, 1) if lod else (7, 3); q = .1; tl = .5
        def cl(i, j): v = i / n; x = j / m - .5; return fp(s, u + x * w * (1 - .05 * math.sin(v * 3)), yt - v * L * 1. - (R2[j + 500 + s * 5] * 1.5 if i == n and not lod else 0), d + .62 + .26 * (1 + math.sin(v * 7 + x * 5 + u)) * v + .10 * math.sin(x * 12 + v * 3))
        for i in range(n):
            for j in range(m):
                Q = [cl(i + 1, j), cl(i + 1, j + 1), cl(i, j + 1), cl(i, j)]; uv = [((i + 1) / n * 16, q + j / m * 3.), ((i + 1) / n * 16, q + (j + 1) / m * 3.), (i / n * 16, q + (j + 1) / m * 3.), (i / n * 16, q + j / m * 3.)]; G.quad(Q, uv, 'ban', 1.); G.quad([p_ - BASIS[s][1] * .06 for p_ in Q[::-1]], uv[::-1], 'ban', .7) if not lod else 0
        beam(fp(s, u - w / 2 - .3, yt, d + .62), fp(s, u + w / 2 + .3, yt, d + .62), .2, ch='tri')

def crown(lod):
    n = 6 if lod else 12
    for y, w in ((33., 19.4), (63., 14.8)): panel(V(-w / 2, y + .06, w / 2), V(w, 0, 0), V(0, 0, -w), 'top', .9, bands=2 if lod else 6)
    # platforms with searchlights at the foot of the command post
    for s in range(4):
        r_, o_ = BASIS[s]; fbox(s, 0, 62.4, 8.6, (5.4, .5, 3.6), 'gir', .9, top='top', skip='-z'); corbels(s, -2.2, 2.2, 2 if lod else 3, 62.2, 7.2, 3., 2.8, .35, 'gir')
        if not lod: fbox(s, 0, 63.2, 10.35, (5.4, 1.1, .12), 'pla', .95); [fbox(s, q * 2.65, 63.2, 9., (.12, 1.1, 2.7), 'pla', .95) for q in (-1, 1)]
        yaw = [.35, -.5, .2, .6][s]; D = o_ * math.cos(yaw) + r_ * math.sin(yaw) + V(0, .22, 0); lamp(fp(s, 0, 65.1, 9.), D, 1.25)
        o = fp(s, 5.9, 69, 5.9)                     # corner masts with yards
        beam(fp(s, 6.4, 68., 6.4), fp(s, 6.1, 86. - s * 2.3, 6.1), .26 if not lod else .3, ch='tri', t=.9)
        if not lod: y = 80 - s * 2.; tube([fp(s, 4.6, y, 6.3), fp(s, 7.8, y, 6.3)], .06, 3, 'cab'); tube([fp(s, 5.2, y + 2.4, 6.3), fp(s, 7.2, y + 2.4, 6.3)], .05, 3, 'cab'); tube([fp(s, 6.1, y + 2, 6.1), V(0, 88, 0)], .045, 3, 'cab'); tube([fp(s, 6.1, y, 6.1), fp(s, 10.8, 38, 10.8)], .045, 3, 'cab')
    # command post roof: overhanging gallery, dome-like stepped roof
    lathe((0, 0, 0), [(73.6, 5.2, 'con'), (74.8, 6.6, 'led'), (75.3, 6.6, 'led'), (75.3, 6.1, 'top'), (76.4, 6.1, 'red'), (76.4, 5.8, 'top'), (75.4, 5.8, 'pla'), (75.4, 3.4, 'top'), (78.6, 3.2, 'fF'), (78.8, 3.8, 'tri'), (80.4, 2.4, 'roof'), (82.2, 1.1, 'roof')] if not lod else [(73.6, 5.2, 'con'), (75., 6.6, 'led'), (76.4, 6.2, 'red'), (75.6, 3.4, 'top'), (78.7, 3.4, 'fF'), (82.2, 1.1, 'roof')], n, .95, math.pi / n)
    if not lod: rail([V(6.3 * math.cos(a), 76.4, 6.3 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)][:13], .7)
    lamp(V(2.6, 78.2, 4.6), (.5, .15, 1), .8, 8); 
    # lattice mast
    m = 2 if lod else 5; yy = np.linspace(81, 94.6, m + 1); w = lambda y: 1.05 - (y - 81) / 13.6 * .85
    for i in range(4):
        a, b = math.pi / 4 + i * math.pi / 2, math.pi / 4 + (i + 1) * math.pi / 2; f = lambda q, y: V(math.cos(q) * w(y) * 1.4, y, math.sin(q) * w(y) * 1.4); tube([f(a, 81), f(a, 94.6)], .13, 3, 'tri', .9)
        for j in range(m): P0, P1 = (a, b) if j % 2 else (b, a); tube([f(P0, yy[j]), f(P1, yy[j + 1])], .07, 3, 'cab') if not lod or i % 2 else 0; tube([f(a, yy[j + 1]), f(b, yy[j + 1])], .06, 3, 'cab') if not lod else 0
    tube([V(0, 93, 0), V(0, 99, 0)], [.16, .05], 4, 'tri')
    for y, l in ((89., 3.4), (92.4, 2.4), (95.2, 1.5)): tube([V(-l, y, .15), V(l, y, .15)], .08, 3, 'cab')
    if not lod: tube([V(0, 86, -2.4), V(0, 86, 2.4)], .08, 3, 'cab')

# ================================================================ vertex colours
def cull(g, bvh, cap):
    """drop what can never be seen, then the quads that matter least (open sky they see x size) down to the cap"""
    k = 60; i = np.arange(k) + .5; q = i * 2.399963; z = i / k; H = np.stack([np.sqrt(1 - z * z) * np.cos(q), np.sqrt(1 - z * z) * np.sin(q), z], 1); sc = np.zeros(len(g.p)); nrm = []
    for a, p in enumerate(g.p):
        x = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(x); f = x / L; nrm.append(f); D = [Vector(d) for d in H @ frame_of(f).T]; c = p.mean(0)
        sc[a] = sum(bvh.ray_cast(Vector(o + f * .03), d, 400.)[3] is None for o in [c] + [v * .9 + c * .1 for v in p] for d in D) / (4 * k) * (L / 2) ** .8
    a = 0
    while a < len(sc) - 1:                          # the two halves of a quad live or die together
        if np.allclose(g.p[a][0], g.p[a + 1][0]) and np.allclose(g.p[a][2], g.p[a + 1][1]): sc[a] = sc[a + 1] = (sc[a] + sc[a + 1]) / 2 if min(sc[a], sc[a + 1]) + max(sc[a], sc[a + 1]) > 0 else 0; a += 1
        a += 1
    ar = A([np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / 2 for p in g.p]); solid = A([c in ('rub', 'room') for c in g.c]) & (ar > .25) | A([c == 'con' and (-62 < p[:, 1].mean() < -47 or p[:, 1].mean() < -75) for c, p in zip(g.c, g.p)]); sc[(solid | A([p[:, 1].max() > 95 for p in g.p])) & (sc > 0)] += 1e3     # broken faces and rooms: a missing one shows the sky
    seen = np.flatnonzero(sc > 0); lim = np.sort(sc[seen])[max(0, len(seen) - cap)] if len(seen) > cap else 0; keep = [a for a in seen if sc[a] > lim or lim == 0]
    print('built', len(g.p), 'visible', len(seen), 'kept', len(keep), 'cut below', round(float(lim), 4), 'm2')
    for l in ('p', 'n', 'uv', 'c', 't'): setattr(g, l, [getattr(g, l)[a] for a in keep])
def shade(g, bvh):
    P = np.stack(g.p); N = np.stack(g.n); cen = P.mean(1, keepdims=True); S = P * .86 + cen * .14; k = 44; i = np.arange(k) + .5; ph_ = i * 2.399963; rr = np.sqrt(i / k); H = np.stack([rr * np.cos(ph_), rr * np.sin(ph_), np.sqrt(1 - rr ** 2)], 1); memo = {}; ao = np.ones(P.shape[:2]); far = 11.
    for a in range(len(P)):
        for b in range(3):
            n = unit(N[a, b]); key = (*np.round(S[a, b] * 5).astype(int), *np.round(n * 4).astype(int)); v = memo.get(key)
            if v is None:
                M = frame_of(n); o = Vector(S[a, b] + n * .12); hit = 0.
                for d in H @ M.T:
                    q = bvh.ray_cast(o, Vector(d), far)[3]
                    if q is not None: hit += (1 - q / far) ** .7
                v = memo[key] = 1 - hit / k
            ao[a, b] = v
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; f = lambda s, L: np.sin(x / L * 6.28 + s) * np.sin(y / (L * 2.3) * 6.28 + s * 2.1) * np.cos(z / L * 6.28 + s * 1.7); big = f(1., 23) * .5 + f(4., 9.7) * .35 + f(2., 41) * .5
    col = np.stack(g.t)[:, None, :] * np.ones(P.shape); met = A([c in ('gir', 'pla', 'tri', 'pip', 'cab', 'roof') for c in g.c])[:, None]
    lum = np.where(met, .84, 1.05) * (.36 + .64 * np.clip(ao, 0, 1) ** 1.1) * (1 + .19 * big)
    lum *= 1 - .16 * np.clip((-20 - y) / 55, 0, 1) * (y > -76)                                # the foot is older and wetter
    soot = np.zeros(lum.shape)
    for cx, cy, cz, rr, hh, s in ((-7.7, 58, -9.3, 3., 11, .75), (-4.9, 53, -9.6, 2.6, 9, .6), (-9.8, 50, -6, 2.6, 9, .6), (2.6, -46, 12.5, 5, 9, .55), (0, 60, -8, 8, 16, .35)): soot = np.maximum(soot, s * np.exp(-((x - cx) ** 2 + (z - cz) ** 2) / rr ** 2 - np.where(y > cy, (y - cy) / hh * 1.4, (cy - y) / hh) ** 2))
    for s in range(4):                              # rain washes down under each gallery, in tongues
        u = (P @ BASIS[s][0]); o = N @ BASIS[s][1] > .7
        for y0, L in ((-19.5, 16), (28, 12), (-42, 9)): soot = np.maximum(soot, o * np.where(y < y0, np.exp(-(y0 - y) / L), 0) * .5 * (.6 + .4 * np.sin(u * 1.9 + s * 2 + y0)))
    lum *= 1 - soot; warm = (.03 * f(3., 31) + .02)[..., None] * A([1., .1, -1.2]); fresh = np.clip((-75.5 - y) / 3, 0, 1) * ~met; col = col * (lum * (1 + .55 * fresh))[..., None] * (1 + warm)
    up = np.clip(N[..., 1], 0, 1) * met; col *= 1 + .18 * up[..., None] * A([1., .85, .6])
    return np.clip(col * .98, .03, 1)

def glb(path, meshes, imgs):
    J = dict(asset=dict(version='2.0', generator='ds_tower.py'), scene=0, scenes=[dict(nodes=list(range(len(meshes))))], nodes=[], meshes=[], accessors=[], bufferViews=[], extensionsUsed=['KHR_materials_emissive_strength'], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], images=[], textures=[]); B = bytearray()
    def view(b, **k):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=len(b), **k)); B.extend(b); return len(J['bufferViews']) - 1
    def acc(a, ty, ct, tg, **k): J['accessors'].append(dict(bufferView=view(a.tobytes(), target=tg), componentType=ct, count=len(a), type=ty, **k)); return len(J['accessors']) - 1
    for i, (nm, g, C) in enumerate(meshes):
        Pp, N, UV, C = np.concatenate(g.p), np.concatenate(g.n), np.concatenate(g.uv), C.reshape(-1, 3); N = N / np.linalg.norm(N, axis=1, keepdims=True); C8 = np.hstack([np.round(C * 255), np.full((len(C), 1), 255)]).astype(np.uint8)
        _, ix, inv = np.unique(np.round(np.hstack([Pp * 1e3, N * 100, UV * 1e4, C8 // 3])).astype(np.int64), axis=0, return_index=True, return_inverse=True); Pp, N, UV, C8 = Pp[ix].astype(np.float32), N[ix].astype(np.float32), UV[ix].astype(np.float32), C8[ix]; inv = inv.ravel().astype(np.uint16 if len(ix) < 65535 else np.uint32)
        J['meshes'].append(dict(name=nm, primitives=[dict(material=0, indices=acc(inv, 'SCALAR', 5123 if inv.dtype == np.uint16 else 5125, 34963), attributes=dict(POSITION=acc(Pp, 'VEC3', 5126, 34962, min=Pp.min(0).tolist(), max=Pp.max(0).tolist()), NORMAL=acc(N, 'VEC3', 5126, 34962), TEXCOORD_0=acc(UV, 'VEC2', 5126, 34962), COLOR_0=acc(C8, 'VEC4', 5121, 34962, normalized=True)))])); J['nodes'].append(dict(name=nm, mesh=i)); print(nm, 'tris', len(inv) // 3, 'verts', len(Pp), 'min', Pp.min(0).round(2), 'max', Pp.max(0).round(2))
    for k, im in enumerate(imgs): b = io.BytesIO(); im.save(b, 'PNG'); J['images'].append(dict(bufferView=view(b.getvalue()), mimeType='image/png', name=['colour', 'normal', 'orm', 'light'][k])); J['textures'].append(dict(sampler=0, source=k))
    J['materials'] = [dict(name='ds_tower', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1), occlusionTexture=dict(index=2), emissiveTexture=dict(index=3), emissiveFactor=[1, 1, 1], extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=3.0)))]
    while len(B) % 4: B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x4E4942) + B)
PACK = """import { createRequire } from 'module'; const q = createRequire('/tmp/gt/node_modules/x.js');
const { NodeIO } = q('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } = q('@gltf-transform/extensions'), F = q('@gltf-transform/functions'), M = q('meshoptimizer');
await M.MeshoptEncoder.ready; await M.MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': M.MeshoptEncoder, 'meshopt.decoder': M.MeshoptDecoder });
const d = await io.read(process.argv[2]);
await d.transform(F.reorder({ encoder: M.MeshoptEncoder }), F.quantize({ pattern: /^(NORMAL|TEXCOORD_0)$/, quantizeNormal: 10, quantizeTexcoord: 14 }));
d.createExtension(KHRMeshQuantization).setRequired(true); d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(process.argv[3], d);"""
def packed(n):
    Q = '/tmp/gt/node_modules/.bin/gltf-transform'; a, b = f'{OUT}/{n}_a.glb', f'{OUT}/{n}_b.glb'
    for c in ([Q, 'webp', f'{OUT}/{n}_src.glb', a, '--slots', '{baseColor*,occlusion*,metallic*,emissive*}', '--quality', '80'], [Q, 'webp', a, b, '--slots', 'normalTexture', '--quality', '74']): subprocess.run(c, check=True, stdout=subprocess.DEVNULL)
    open(f'{OUT}/pack.mjs', 'w').write(PACK); subprocess.run(['node', f'{OUT}/pack.mjs', b, f'{OUT}/{n}.glb'], check=True); os.remove(a); os.remove(b); print(n, 'packed KB', os.path.getsize(f'{OUT}/{n}.glb') // 1024)
def main():
    im = textures(); near, far = build(False), build(True)
    for g in (near, far): c = {k: g.c.count(k) for k in set(g.c)}; print(len(g.p), sorted(c.items(), key=lambda t: -t[1]))
    if '--geo' in sys.argv: return
    P = np.concatenate(near.p); bvh = BVHTree.FromPolygons([Vector(p) for p in P], np.arange(len(P)).reshape(-1, 3).tolist()); cull(near, bvh, 12000); cull(far, bvh, 2500); glb(f'{OUT}/ds_tower_src.glb', [('ds_tower', near, shade(near, bvh)), ('ds_tower_lod', far, shade(far, bvh))], im); packed('ds_tower')
if __name__ == '__main__': main()
