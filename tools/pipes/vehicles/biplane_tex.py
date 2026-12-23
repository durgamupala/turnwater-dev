# The three 1024 atlases of era6_biplane: every region is painted in metres (colour, height, roughness, metal), at twice the
# size and then reduced. FAB: doped linen of the wings. HARD: metal, wood, leather, engine, instruments. BODY: linen of body and tail,
# each side by itself because of the lettering, and the engine cowl.
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as gf, map_coordinates
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'factory', 'real'))
import polyhaven as ph
S, T = 2, 1024
lin = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
C = lambda r, g, b: lin(np.array([r, g, b]) / 255.)
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
RIB = np.round(np.concatenate([[.0], np.arange(.42, 4.75, .335)]), 3)          # rib places, metres from the middle
CHORD, STRUT = 1.42, 3.10                                                     # wing chord; place of the one strut pair on each side
SPARS, AIL = (.16, .92), (3.27, 4.42, 1.03)                                    # spar chords; aileron y0, y1, hinge chord
KD = np.array([.62, .95, 1.17, 1.6, 2.0, 2.7, 3.6, 4.6, 5.8, 7.15])            # the body behind the hub: half width, top and bottom longeron, crown
KW = np.array([.455, .435, .42, .41, .405, .40, .385, .325, .21, .022])
KT = np.array([.16, .19, .205, .215, .215, .215, .21, .19, .155, .10])
KB = np.array([-.455, -.445, -.44, -.44, -.44, -.435, -.42, -.395, -.355, -.29])
KC = np.array([.455, .462, .468, .478, .485, .49, .485, .405, .275, .115])
STAT = [1.95, 2.45, 2.93, 3.62, 4.2, 4.8, 5.45, 6.1, 6.7, 7.13]                # body frames behind the hub

# name: atlas, px x y w h, metres x0 y0 w h
REG = {
 'wt': (0, 0, 0, 1024, 276, 0, 0, 5.0, 1.45), 'wu': (0, 0, 276, 1024, 276, 0, 0, 5.0, 1.45), 'wl': (0, 0, 552, 1024, 272, 0, 0, 5.0, 1.45),
 'wc': (0, 0, 824, 200, 200, -.32, -.32, .64, .64), 'pa': (0, 200, 824, 130, 200, 0, 0, .57, .88), 'bl': (0, 330, 824, 140, 200, 0, 0, .7, 1.0),
 'ck': (0, 480, 824, 300, 200, 0, 0, 1.2, .8),
 'fsL': (2, 0, 0, 1024, 224, .9, -.32, 6.35, .82), 'fsR': (2, 0, 224, 1024, 224, .9, -.32, 6.35, .82), 'fd': (2, 0, 448, 1024, 96, .9, 0, 6.35, .56),
 'cw': (2, 0, 544, 1024, 240, 0, 0, 2.9, .52), 'tp': (2, 0, 784, 384, 240, 0, 5.95, 1.95, 1.37),
 'rfL': (2, 384, 784, 320, 240, 6.2, -1.10, 1.60, 1.5), 'rfR': (2, 704, 784, 320, 240, 6.2, -1.10, 1.60, 1.5),
 'me': (1, 0, 0, 512, 256, .55, -.52, 1.0, 1.04), 'cy': (1, 512, 0, 256, 256, 0, 0, .36, .30), 'ca': (1, 768, 0, 256, 256, 0, 0, .5, .5),
 'pl': (1, 0, 256, 512, 256, 1.12, -.32, .9, .82), 'st': (1, 640, 256, 128, 128, 0, 0, .3, .3), 'br': (1, 768, 256, 128, 128, 0, 0, .2, .2),
 'ru': (1, 896, 256, 128, 128, 0, 0, .5, .16), 'le': (1, 512, 384, 128, 128, 0, 0, .4, .4), 'bu': (1, 640, 384, 64, 128, 0, 0, .08, .16),
 'sp': (1, 512, 256, 128, 128, 0, 0, .3, .3),
 'we': (1, 704, 384, 64, 128, 0, 0, .05, .3), 'cu': (1, 768, 384, 128, 128, 0, 0, .2, .2), 'bk': (1, 896, 384, 128, 128, 0, 0, .4, .4),
 's1': (1, 0, 512, 1024, 64, 0, 0, 2.0, .16), 's2': (1, 0, 576, 1024, 64, 0, 0, 2.0, .16),
 'pf': (1, 0, 640, 1024, 128, 0, -.15, 1.28, .30), 'da': (1, 0, 768, 512, 256, -.42, -.52, .84, .5), 'in': (1, 512, 768, 512, 256, 1.6, -.32, 2.3, .84)}
AT = [dict(c=np.full((T * S, T * S, 3), .3, 'f'), n=np.dstack([np.zeros((T * S, T * S, 2), 'f'), np.ones((T * S, T * S), 'f')]), r=np.full((T * S, T * S), .6, 'f'), m=np.zeros((T * S, T * S), 'f')) for _ in range(3)]


def uv(name, x, y, pad=1.2):
    """Metres in a region -> glTF-in-Blender uv (v up), kept inside the region."""
    _, px, py, w, h, x0, y0, W, H = REG[name]
    a = np.clip((np.asarray(x, float) - x0) / W * w, pad, w - pad) + px
    b = np.clip((np.asarray(y, float) - y0) / H * h, pad, h - pad) + py
    return np.stack(np.broadcast_arrays(a / T, 1 - b / T), -1)


class P:
    def __init__(s, name, seed):
        s.a, s.px, s.py, w, h, x0, y0, W, H = REG[name]
        s.w, s.h_, s.name, s.g = w * S, h * S, name, np.random.default_rng(seed)
        s.X, s.Y = np.meshgrid(x0 + (np.arange(s.w) + .5) / s.w * W, y0 + (np.arange(s.h_) + .5) / s.h_ * H)
        s.dx, s.dy = W / s.w, H / s.h_
        z = np.zeros((s.h_, s.w))
        s.c, s.h, s.r, s.m = np.full((s.h_, s.w, 3), .3), z.copy(), z + .6, z.copy()

    def n(s, sx, sy=None, o=1):
        """Smooth noise about -1..1 with feature size sx, sy metres."""
        out = 0
        for k in range(o):
            q = gf(s.g.normal(0, 1, (s.h_, s.w)), ((sy or sx) / s.dy / 2.4 / 2 ** k, sx / s.dx / 2.4 / 2 ** k), mode='reflect')
            out = out + q / (q.std() + 1e-9) * .5 * .55 ** k
        return out

    def seg(s, x0, y0, x1, y1):
        ux, uy = x1 - x0, y1 - y0
        L = ux * ux + uy * uy + 1e-12
        t = np.clip(((s.X - x0) * ux + (s.Y - y0) * uy) / L, 0, 1)
        return np.hypot(s.X - x0 - t * ux, s.Y - y0 - t * uy)

    def box(s, x, y, w, h):
        return np.maximum(np.abs(s.X - x) - w / 2, np.abs(s.Y - y) - h / 2)

    def mix(s, k, col=None, r=None, m=None, f=None):
        if col is not None:
            col = np.asarray(col)
            s.c = s.c * (1 - k[..., None]) + col * k[..., None]
        if f is not None: s.c = s.c * (1 + (f - 1) * k[..., None])
        if r is not None: s.r = s.r * (1 - k) + r * k
        if m is not None: s.m = s.m * (1 - k) + m * k

    def line(s, d, w, soft=None):
        soft = soft or max(s.dx, s.dy) * 1.2
        return np.clip((w / 2 - d) / soft + .5, 0, 1)

    def screw(s, x, y, r=.006, col=(.42, .40, .36), raised=.0012):
        d = np.hypot(s.X - x, s.Y - y)
        k = np.clip((r - d) / s.dx + .5, 0, 1)
        s.mix(np.clip((r * 2.1 - d) / r, 0, 1) * .45, f=.55)
        s.mix(k, col, .38, .8)
        a = s.g.uniform(0, np.pi)
        slot = np.abs((s.X - x) * np.cos(a) + (s.Y - y) * np.sin(a))
        s.mix(k * np.clip((r * .22 - slot) / s.dx + .5, 0, 1), f=.35)
        s.h += k * raised * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))

    def put(s, bump=1.):
        gy, gx = np.gradient(s.h)
        nx, ny = -gx / s.dx * bump, gy / s.dy * bump
        L = np.sqrt(nx * nx + ny * ny + 1)
        sl = (slice(s.py * S, s.py * S + s.h_), slice(s.px * S, s.px * S + s.w))
        A = AT[s.a]
        A['c'][sl], A['r'][sl], A['m'][sl] = np.clip(s.c, .004, .86), np.clip(s.r, .16, .98), np.clip(s.m, 0, 1)
        A['n'][sl] = np.dstack([nx / L, ny / L, 1 / L])


def scan(a, k='diff', rot=False, m=1.0):
    im = np.asarray(Image.open(ph.texture(a, '1k')[k]).convert('RGB'), np.float32) / 255
    im = lin(im) if k == 'diff' else im
    if k == 'diff':
        L = im.mean(2); b = gf(L, 120, mode='wrap'); im = im * ((L.mean() / b) ** .6)[..., None]
    return im.transpose(1, 0, 2) if rot else im


def lay(s, im, size, ox=0, oy=0):
    """Sample a tiling scan at the region's metres."""
    n = im.shape[0]
    q = [((s.Y + oy) / size * n) % n, ((s.X + ox) / size * n) % n]
    return np.dstack([map_coordinates(im[..., i], q, order=1, mode='wrap') for i in range(im.shape[2])])


# ------------------------------------------------------------------------------------------------ doped linen
LINEN, UNDER = C(202, 185, 148), C(220, 199, 148)
RED, INK, CREAM = C(92, 29, 23), C(30, 29, 33), C(214, 202, 168)                      # the machine's own colours: oxblood, black, cream
MUDC = C(112, 92, 70)


def linen(s, base, soil=1.):
    s.c = np.ones_like(s.c) * base
    big, mid = s.n(.55, o=2), s.n(.12, o=3)
    s.c *= (1 + .055 * big + .04 * mid)[..., None]
    warm = s.n(.8, o=2)
    s.c *= 1 + np.dstack([warm * .015, warm * 0, -warm * .06])                         # dope yellows unevenly
    s.c *= (1 + .035 * s.g.normal(0, 1, s.X.shape))[..., None]
    brush = s.n(.25, .012) if s.name != 'fd' else s.n(.2, .02)
    s.c *= (1 + .018 * brush)[..., None]
    s.r = .50 + .07 * mid + .04 * brush
    s.h += .0011 * s.n(.16, o=2)                                                        # slack cloth
    k = sst(.35, 1.7, s.n(.30, o=4) * .8 + s.n(.035, o=3) * .6) * soil                                             # finger grime and old damp
    s.mix(k * .24, C(124, 108, 82), .6)
    for _ in range(int(3 * soil)):                                                      # tide marks
        x, y, r = s.g.uniform(s.X.min(), s.X.max()), s.g.uniform(s.Y.min(), s.Y.max()), s.g.uniform(.05, .16)
        d = np.hypot(s.X - x, s.Y - y) + .03 * s.n(.07) - r
        s.mix(np.exp(-(d / .006) ** 2) * .16 + (d < 0) * .05, C(128, 106, 74))


def tape(s, d, w=.045, along=None, fresh=0., stitch=.07):
    """A pinked, doped tape over a seam or rib with the lacing knots showing through."""
    zig = .0035 * np.abs(((along / .012) % 1) * 2 - 1)
    k = s.line(d + zig, w)
    s.mix(k, f=1.075 + fresh)
    e = np.exp(-((d - w / 2 + zig) / .0035) ** 2)
    s.mix(e * .30, f=.72)
    s.h += k * .0006
    if stitch:
        kn = np.exp(-(((along / stitch) % 1 - .5) * stitch / .006) ** 2 - (d / .007) ** 2)
        s.h += kn * .0014
        s.mix(kn * .45, f=.66)


def patch(s, x, y, w, h, rot=0., tone=None):
    a, b = (s.X - x) * np.cos(rot) + (s.Y - y) * np.sin(rot), -(s.X - x) * np.sin(rot) + (s.Y - y) * np.cos(rot)
    zig = .003 * np.abs(((a + b) / .011 % 1) * 2 - 1)
    d = np.maximum(np.abs(a) - w / 2, np.abs(b) - h / 2) + zig
    k = np.clip(-d / .004 + .5, 0, 1)
    s.mix(k * .9, f=tone or s.g.uniform(.84, 1.12))
    s.mix(np.exp(-(d / .004) ** 2) * .35, f=.65)
    s.h += k * .0005


def oil(s, x0, x1, amt, dirn='y', lo=0.):
    st = s.n(.018, .9) if dirn == 'y' else s.n(1.1, .016)
    st2 = s.n(.05, 1.2) if dirn == 'y' else s.n(1.4, .05)
    k = np.clip(sst(.25, 1.3, st + .7 * st2), 0, 1) * amt
    s.mix(k * .55, C(84, 62, 38), .34)


def specks(s, n, xs, ys, col, rmax=.012, r=.9, op=.8):
    for _ in range(n):
        x, y, q = xs(), ys(), (.0014 + (rmax - .0014) * s.g.random() ** 3.2)
        i0, i1 = int((y - q * 2 - s.Y[0, 0]) / s.dy), int((y + q * 2 - s.Y[0, 0]) / s.dy) + 2
        j0, j1 = int((x - q * 2 - s.X[0, 0]) / s.dx), int((x + q * 2 - s.X[0, 0]) / s.dx) + 2
        i0, j0 = max(i0, 0), max(j0, 0)
        if i0 >= s.h_ or j0 >= s.w or i1 <= 0 or j1 <= 0: continue
        sl = (slice(i0, i1), slice(j0, j1))
        a = s.g.uniform(.6, 1.7)
        t = np.arctan2(s.Y[sl] - y, s.X[sl] - x) - s.g.uniform(0, 6.28)
        d = np.hypot((s.X[sl] - x) / a, s.Y[sl] - y) * (1 + s.g.uniform(.05, .3) * np.sin(s.g.integers(2, 5) * t) + .12 * np.sin(5 * t + 1))
        k = np.clip((q - d) / s.dx * .6 + .5, 0, 1) * op * s.g.uniform(.2, .9)
        s.c[sl] = s.c[sl] * (1 - k[..., None]) + col * k[..., None]
        s.r[sl] = s.r[sl] * (1 - k) + r * k
        s.h[sl] += k * .0009


FONT = '/usr/share/fonts/X11/Type1/c0632bt_.pfb'


SCRIPT = '/usr/share/fonts/X11/Type1/c0633bt_.pfb'


def letter(s, text, xc, yc, h, col, mirror=False, slant=0., font=FONT, wide=.86, wear=.5, gap=.02):
    """Hand-painted signwriting: chalk-line layout, uneven edges, brush drag, thin places and rubbed-off paint. xc, yc, h in metres."""
    f, w = ImageFont.truetype(font, 400), 0
    ks = [f.getbbox(t) for t in text]; pad = int(400 * gap); w = sum(b[2] - b[0] + pad for b in ks) + sum(130 for t in text if t == ' ') + 200
    im = Image.new('L', (w, 640), 0); d = ImageDraw.Draw(im); x = 100
    for t, b in zip(text, ks):
        if t == ' ': x += 130; continue
        d.text((x - b[0], 100 + int(s.g.normal(0, 3))), t, 255, font=f); x += b[2] - b[0] + pad
    a = np.asarray(im, 'f') / 255
    rows = np.nonzero(a.max(1))[0]; cols = np.nonzero(a.max(0))[0]; r0, r1, c0, c1 = rows[0], rows[-1], cols[0], cols[-1]
    k = (r1 - r0) / h; u, v = (s.X - xc) * (-1 if mirror else 1), s.Y - yc
    u, v = u + h * .010 * s.n(.09) + .0014 * s.n(.02), v + h * .010 * s.n(.09) + .0014 * s.n(.02)
    q = [(r0 + r1) / 2 + v * k, (c0 + c1) / 2 + (u + slant * v) * k / wide]
    a = map_coordinates(gf(a, 1.2), q, order=1, mode='constant')
    thin = np.clip(.93 - wear * .28 * sst(.6, 1.6, s.n(.10, .012, o=2) + .5 * s.n(.02, o=2)) - wear * .5 * sst(1.0, 1.9, s.n(.04, o=3)), .15, 1)
    s.mix(a * thin, col * (1 + .10 * s.n(.12, .02))[..., None], .42 + .05 * s.n(.05)); s.h += a * .0003
    return a


def wing(name, seed, base, under):
    s = P(name, seed)
    linen(s, base)
    X, Y, c = s.X, s.Y, CHORD
    tn = np.random.default_rng(seed + 90).normal(0, .035, len(RIB) + 1)[np.searchsorted(RIB, X)]; s.c *= (1 + gf(tn, 1.5))[..., None]       # each bay took the dope its own way
    s.c *= (1 + .05 * s.n(1.1, .5, o=2))[..., None]
    if under:                                                                           # daylight through the cloth: spars, ribs and
        for q in SPARS: s.mix(np.clip((.034 - np.abs(Y - q)) / .012 + .5, 0, 1) * (.80 + .1 * s.n(.4)), f=np.array([.50, .40, .28]))     # bracing wires show dark
        for i, x in enumerate(RIB): s.mix(np.exp(-((X - x) / .011) ** 4) * .85, f=np.array([.45, .36, .25]))
        for x in (RIB[1:] + RIB[:-1]) / 2: s.mix(np.exp(-((X - x) / .008) ** 4) * (Y < SPARS[0]) * .5, f=.6)
        s.mix(np.exp(-((X[..., None] - RIB) ** 2).min(-1) / .035 ** 2) * .22, f=np.array([.80, .72, .60]))         # the cloth is less bright beside them
        for a, b in ((.42, STRUT), (STRUT, 4.3)):
            for y0, y1 in ((SPARS), (SPARS[::-1])): s.mix(np.exp(-(s.seg(a, y0, b, y1) / .004) ** 2) * .22, f=.55)
        s.mix(np.clip((.05 - Y) / .02 + .5, 0, 1) * .3, f=.7)
    else:                                                                               # from above the frame shows as faint warm bars
        for q in SPARS: s.mix(np.exp(-((Y - q) / .026) ** 4) * .34, f=np.array([.80, .74, .64]))
        for x in RIB: s.mix(np.exp(-((X - x) / .012) ** 4) * .30, f=np.array([.78, .70, .60]))
    for x in RIB[1:]:                                                                   # slack cloth pulls in small folds from the ribs
        s.h += .0009 * np.sin(Y * 2 * np.pi / .055 + 3 * s.n(.3)) * np.exp(-np.abs(X - x) / .045) * sst(-.4, 1.1, s.n(.35))
        d = np.abs(X - x)
        s.h += .0042 * np.exp(-d / .030)
        tape(s, d, .046, Y, fresh=s.g.uniform(-.03, .05))
        s.mix(np.exp(-((d - .035) / .018) ** 2) * .10, f=.72)                           # dust lies along the tape
    for x in (RIB[1:] + RIB[:-1]) / 2: s.h += .0024 * np.exp(-np.abs(X - x) / .022) * sst(.34, .16, Y)
    if not under:
        for q in SPARS: s.h += .0010 * np.exp(-((Y - q) / .035) ** 2)
    tape(s, np.abs(Y - .035), .07, X, stitch=0)
    tape(s, np.abs(Y - c + .035), .06, X, stitch=.09)
    # aileron: hinge gap in shadow, hinges
    a0, a1, hg = AIL
    slot = (np.maximum(np.abs(X - (a0 + a1) / 2) - (a1 - a0) / 2, np.abs(Y - hg)))
    s.mix(np.clip((.012 - slot) / .006, 0, 1), f=.18)
    s.mix(np.exp(-(np.maximum(slot, 0) / .03) ** 2) * .35, f=.55)
    for x in (a0 + .12, (a0 + a1) / 2, a1 - .18):
        s.mix(np.clip(-s.box(x, hg, .035, .09) / .003 + .5, 0, 1), C(70, 66, 60), .45, .7)
        s.mix(np.clip(-s.box(x, hg + .06, .02, .10) / .02 + .5, 0, 1) * .3, C(96, 62, 34))
    # strut feet: metal plate, stain behind it
    s.mix(np.exp(-(np.abs(X - .585) / .004) ** 2) * .85, f=.3); s.mix(np.clip(.045 - np.abs(X - .585), 0, .01) * 22, f=.90)      # joint of the centre section
    for x in (.50, STRUT):
        for q in SPARS:
            s.mix(np.clip(1 - np.abs(X - x - .01) / .03, 0, 1) * sst(q, q + .04, Y) * sst(q + .34, q + .02, Y) * .5, C(98, 72, 44), .45)
            s.mix(np.clip(-s.box(x, q, .10, .15) / .003 + .5, 0, 1), C(74, 72, 68), .42, .75)
            for ox in (-.034, .034):
                for oy in (-.055, .055): s.screw(x + ox, q + oy, .006)
    if under:
        for x in RIB[1:-1]:                                                             # drain eyelets
            d = np.hypot(X - x - .06, Y - c + .09)
            s.mix(np.clip((.010 - d) / .003, 0, 1), C(150, 120, 60), .4, .7); s.mix(np.clip((.005 - d) / .003, 0, 1), f=.1)
        for x, y in ((2.42, .55), (3.72, .86)):                                         # laced inspection flap
            k = s.box(x, y, .16, .12)
            s.mix(np.exp(-(k / .004) ** 2) * .55, f=.45); s.h += np.clip(-k / .004, 0, 1) * .0007
            for u in np.arange(-.06, .07, .02): s.mix(np.clip((.0035 - s.seg(x + u - .006, y + .05, x + u + .006, y + .07)) / .002, 0, 1) * .8, C(70, 58, 40))
    for x, y, w, h, r in {'wt': ((1.55, .62, .16, .11, .1), (3.05, .33, .09, .13, -.2), (4.03, .72, .12, .10, .05), (.95, 1.1, .22, .12, 0)),
                          'wu': ((1.22, .46, .14, .18, .06), (2.78, 1.12, .20, .10, -.1), (3.42, .60, .08, .08, .3)),
                          'wl': ((.88, .70, .17, .12, -.08), (1.7, 1.2, .1, .14, .1), (2.95, .42, .24, .11, 0), (4.4, .5, .09, .12, .2))}[name]:
        patch(s, x, y, w, h, r)
    near = np.exp(-((X - .25) / .55) ** 2)
    oil(s, 0, 0, near * {'wt': .8, 'wu': .35, 'wl': 1.0}[name] * sst(.02, .5, Y))
    s.mix(sst(.10, .0, Y) * (.25 + .2 * s.n(.2)), C(120, 106, 84), .7)                  # leading edge: flies, dust, scuffs
    s.mix(sst(1.26, 1.42, Y) * (.18 + .15 * s.n(.12)), C(112, 94, 66), .6)
    if name == 'wt':                                                                    # boots at the root
        s.mix(np.clip((.32 - np.abs(X - .72)) / .08, 0, 1) * sst(.7, 1.1, Y) * np.clip(.10 + .35 * s.n(.05, .12, o=4), 0, .5), C(116, 98, 74), .75)
    s.mix(sst(.9, 1.9, s.n(.5, .10, o=3)) * .30, C(150, 128, 88), .6)                    # rain and hangar dirt
    g = s.g
    if name == 'wl':
        specks(s, 1500, lambda: abs(g.normal(.85, .32)), lambda: g.beta(1.3, 1.6) * 1.4, MUDC, .013)
        specks(s, 500, lambda: g.uniform(.3, 2.4), lambda: g.uniform(.0, 1.4), MUDC, .008)
        s.mix(np.exp(-((X - .85) / .26) ** 2) * np.clip(.2 + .45 * s.n(.05, .16, o=4), 0, .65) * sst(.0, .4, Y), MUDC * 1.15, .85)
    elif name == 'wt': specks(s, 420, lambda: abs(g.normal(.8, .5)), lambda: g.uniform(.0, 1.4), MUDC * 1.2, .007, op=.5)
    s.put(1.25)


def body_side(name, seed, mir):
    s = P(name, seed)
    linen(s, LINEN * np.array([.74, .72, .69]), 1.9)
    X, Z = s.X, -s.Y
    zt, zb = np.interp(X, KD, KT), np.interp(X, KD, KB)                                 # longerons
    mid = (Z - zb) / (zt - zb)
    s.h += .0030 * np.sin((mid + .25 * s.n(.6)) * 2 * np.pi * 3.5) * sst(.2, 1.4, s.n(.7, .4)) + .0018 * s.n(.5, .035, o=2)       # long slack folds
    for x in STAT: s.mix(np.exp(-((X - x) / .013) ** 4) * .62, f=np.array([.70, .62, .52]))     # uprights and longerons through the cloth
    for z in (zt - .012, zb + .012): s.mix(np.exp(-((Z - z) / .014) ** 4) * .52, f=np.array([.70, .62, .52]))
    for z, w in ((zt, .03), (zb, .03)):
        s.h += .004 * np.exp(-np.abs(Z - z) / .022)
        s.mix(np.exp(-((Z - z) / .03) ** 2) * .16, f=.8)
    tape(s, np.abs(Z - zt + .02), .05, X, stitch=0); tape(s, np.abs(Z - zb - .02), .05, X, stitch=.05)
    for x in STAT[1:-1]:
        s.h += .0034 * np.exp(-np.abs(X - x) / .026); s.mix(np.exp(-((X - x) / .02) ** 2) * .14, f=.78)
    for a, b in zip(STAT[1:-1], STAT[2:]):                                              # bracing wires just touching the cloth
        i, j = [np.interp([a, b], KD, q) for q in (KT, KB)]
        for q in ((a, -i[0], b, -j[1]), (a, -j[0], b, -i[1])): s.mix(np.exp(-(s.seg(*q) / .006) ** 2) * .16, f=.7)
    # lacing where the cloth meets the plywood
    x0 = 2.02
    d = np.abs(X - x0)
    s.mix(np.clip((.034 - d) / .004, 0, 1) * .6, f=.86); s.h += np.clip((.034 - d) / .008, 0, 1) * .0012
    s.mix(np.exp(-(d / .003) ** 2) * .8, f=.35)
    for z in np.arange(-.40, .20, .032):
        for u in (-.017, .017):
            q = np.hypot(X - x0 - u, Z - z); s.mix(np.clip((.0052 - q) / .002, 0, 1), C(134, 108, 60), .4, .7); s.mix(np.clip((.0024 - q) / .002, 0, 1), f=.2)
        k = np.clip((.0034 - np.minimum(s.seg(x0 - .017, -z, x0 + .017, -z - .016), s.seg(x0 - .017, -z - .032, x0 + .017, -z - .016))) / .002, 0, 1)
        s.mix(k, C(158, 140, 104), .8); s.h += k * .0015
    # leather guard where control cables leave the body, their rust streak; a big sewn panel, patches
    for x, z in ((5.72, .02), (5.95, -.10)):
        k = np.clip(-(np.hypot((X - x) / .075, (Z - z) / .03) - 1) / .12, 0, 1)
        s.mix(k, C(92, 56, 32), .6); s.h += k * .0015
        s.mix(np.clip((.007 - s.seg(x - .03, -z, x + .03, -z)) / .003, 0, 1), f=.15)
        s.mix(np.exp(-((Z - z + .015 * s.n(.1)) / .018) ** 2) * sst(x, x + .06, X) * sst(x + .7, x + .1, X) * .35, C(126, 78, 42))
    for x in STAT:                                                                      # cloth pulled into short folds at the uprights, dirt settled in them
        k = np.exp(-np.abs(X - x) / .07) * sst(-.2, 1.2, s.n(.25, .15)); w = np.sin((Z + .5 * np.abs(X - x)) * 2 * np.pi / .06 + 2 * s.n(.3)); s.h += .0011 * k * w; s.mix(k * np.clip(w, 0, 1) * .16, f=.72)
    s.mix(sst(.0, 1.5, s.n(.6, .16, o=4)) * .58, C(122, 102, 74), .6); s.mix(np.exp(-((Z - zt + .05) / .05) ** 2) * np.clip(.2 + .4 * s.n(.25, .04, o=3), 0, .5), C(120, 100, 72), .6)     # hands on the top longeron
    s.mix(sst(.35, .02, mid) * np.clip(.35 + .45 * s.n(.22, .05, o=4), 0, .8), C(104, 86, 62), .66)      # dirt thrown up along the bottom edge
    s.mix(np.clip(sst(.6, 1.7, s.n(.022, .5) + .4 * s.n(.3)) * sst(.95, .7, mid), 0, 1) * .30, C(110, 92, 66), .62)   # rain runs
    # painted markings: the race number between two red bands, the machine's name under the cockpits
    red = RED * (1 + .10 * s.n(.3, .03, o=2) + .05 * s.n(.05))[..., None]
    fade = np.clip(.95 - .2 * sst(.7, 1.9, s.n(.10, .05, o=3)) - .5 * sst(1.4, 1.9, s.n(.025, o=3)) - .06 * s.n(.2, .015, o=2), .2, 1)
    for x, w in ((4.02, .11), (5.42, .11)):
        e = .0025 * s.n(.04, .02); k = np.clip((w / 2 - np.abs(X - x) + e) / .004 + .5, 0, 1); s.mix(k * fade, red, .46); s.h += k * .0002
    letter(s, '274', 4.72, .105, .41, INK, mir, wide=.95, gap=.10)
    letter(s, 'Marigold', 2.98, .075, .135, RED, mir, slant=.16, font=SCRIPT, wide=1.0, wear=.8, gap=-.006)
    for x, z, w, h, r in ((2.45, -.23, .20, .15, .05), (4.42, -.19, .12, .10, -.1), (5.75, -.2, .09, .08, .3), (6.45, -.09, .16, .09, .02)) if mir else ((3.62, -.24, .16, .13, -.05), (5.02, .02, .11, .14, .1), (6.1, -.12, .13, .09, .3)): patch(s, x, -z, w, h, r)
    k = s.box(6.3, .10, .24, .12); s.mix(np.exp(-(k / .004) ** 2) * .5, f=.5)
    oil(s, 0, 0, np.clip(1.25 - (X - 1.9) / 3.2, 0, 1) * (.35 + .65 * sst(.12, -.35, Z)), 'x')
    s.mix(np.clip(1.2 - (X - 1.9) / 2.2, 0, 1) * sst(-.12, -.42, Z) * np.clip(.35 + .5 * s.n(.5, .08, o=2), 0, .8), C(96, 74, 48), .42)
    g = s.g
    low = lambda: .43 - abs(g.normal(0, .13))
    specks(s, 900, lambda: g.uniform(2.0, 7.2), low, MUDC, .010)
    specks(s, 700, lambda: g.uniform(5.2, 7.2), lambda: g.uniform(-.05, .35), MUDC, .012)
    s.mix(sst(5.2, 7.0, X) * sst(.0, -.25, Z) * np.clip(.15 + .4 * s.n(.12, .06, o=4), 0, .6), MUDC * 1.2, .85)
    s.put(1.5)


def deck():
    s = P('fd', 22)
    linen(s, LINEN * np.array([.88, .85, .80]), 1.4)
    for x in (4.02, 5.42): s.mix(np.clip((.055 - np.abs(s.X - x)) / .004 + .5, 0, 1) * np.clip(.92 - .4 * sst(.6, 1.6, s.n(.06, .03, o=3)), .2, 1), RED * (1 + .1 * s.n(.2))[..., None], .46)
    X, Y = s.X, s.Y
    for y in (0., .13, .26, .39, .50):
        s.h += .0036 * np.exp(-np.abs(Y - y) / .016); s.mix(np.exp(-((Y - y) / .015) ** 2) * .12, f=.8)
    for x in STAT: tape(s, np.abs(X - x), .05, Y, stitch=.06)
    k = sst(3.6, 3.75, X) * sst(4.6, 3.9, X); s.mix(k * np.clip(.1 + .35 * s.n(.06, o=4), 0, .4), C(120, 104, 80), .65)
    patch(s, 5.0, .2, .2, .12); patch(s, 6.2, .1, .1, .1)
    oil(s, 0, 0, sst(3.4, 1.5, X) * .7 + .12, 'x')
    s.put(1.25)


def tail():
    s = P('tp', 23)
    linen(s, (LINEN + UNDER) / 2)
    X, Y = s.X, s.Y
    for x in np.arange(.14, 1.85, .27):
        d = np.abs(X - x); s.h += .0036 * np.exp(-d / .022); tape(s, d, .04, Y); s.mix(np.exp(-((d) / .009) ** 4) * .25, f=.72)
    for y in (6.04, 6.38, 6.72, 6.82): s.mix(np.exp(-((Y - y) / .016) ** 4) * .24, f=.72)
    s.mix(np.clip((.013 - np.abs(Y - 6.77)) / .006, 0, 1), f=.15)
    for x in (.36, .96, 1.5): s.mix(np.clip(-s.box(x, 6.77, .03, .08) / .003 + .5, 0, 1), C(70, 66, 60), .45, .7)
    patch(s, 1.02, 6.5, .1, .13, .1); patch(s, .55, 6.98, .13, .09, -.1)
    g = s.g; specks(s, 700, lambda: abs(g.normal(.35, .4)), lambda: g.uniform(6.05, 7.3), MUDC, .009, op=.65)
    s.mix(np.clip(.0 + .45 * s.n(.2, o=3), 0, .45) * sst(1.4, .1, X), MUDC * 1.25, .85); s.put(1.25)
    for nm, seed, mir in (('rfL', 24, False), ('rfR', 29, True)):
        s = P(nm, seed)
        linen(s, LINEN * np.array([.74, .72, .69]), 1.7)
        X, Z = s.X, -s.Y
        for z in np.arange(-.20, 1.0, .2):
            d = np.abs(Z - z - (X - 7.2) * .12); s.h += .0036 * np.exp(-d / .02); tape(s, d, .04, X); s.mix(np.exp(-(d / .009) ** 4) * .25, f=.72)
        s.mix(np.exp(-((X - 7.23) / .022) ** 4) * .25, f=.7)
        # rudder in red with the number in cream; the brush went over the tapes
        k = np.clip((X - 7.193 + .002 * s.n(.05)) / .004 + .5, 0, 1); fade = np.clip(.95 - .16 * sst(.8, 2.0, s.n(.12, o=3)) - .35 * sst(1.5, 2.0, s.n(.03, o=3)) - .10 * s.n(.05, .3), .2, 1)
        s.mix(k * fade, RED * (1 + .12 * s.n(.25, o=2) + .06 * s.n(.02, .2))[..., None], .44)
        letter(s, '274', 7.435, -.36, .175, CREAM, mir, wide=.92, wear=.8, gap=.09)
        patch(s, 7.42, -.03, .12, .15, .1) if mir else patch(s, 6.95, -.32, .10, .13, -.1)
        g = s.g; specks(s, 420, lambda: g.uniform(6.3, 7.7), lambda: .3 - abs(g.normal(0, .25)), MUDC, .010)
        s.mix(sst(.05, -.3, Z) * np.clip(.2 + .4 * s.n(.07, o=4), 0, .6), MUDC * 1.2, .85); s.put(1.25)
    s = P('wc', 25)                                                                     # laced wheel cover
    linen(s, C(150, 146, 136), 2.)
    q, a = np.hypot(s.X, s.Y), np.arctan2(s.Y, s.X)
    for k in range(18): s.h += .0012 * np.exp(-(np.abs(((a / np.pi * 9 + k * 0) % 1) - .5) / .06) ** 2) * .4
    s.mix(np.exp(-((q - .272) / .004) ** 2) * .5, f=.5)
    st = np.exp(-((q - .272) / .009) ** 2) * (((a / (2 * np.pi) * 46) % 1) < .4); s.mix(st * .7, C(80, 64, 42)); s.h += st * .001
    v = np.hypot(s.X - .19, s.Y - .09); s.mix(np.clip((.022 - v) / .003, 0, 1), C(58, 48, 36), .7)
    s.mix(np.exp(-((v - .024) / .004) ** 2) * .7, C(92, 62, 38), .6)
    s.mix(sst(.17, .03, q) * .55 * np.clip(.7 + .4 * s.n(.05, o=2), 0, 1), C(60, 46, 32), .4)
    s.mix(np.clip(.05 + .25 * s.n(.05, o=4) + sst(.13, .30, q) * .55, 0, .8), MUDC * 1.2, .92)
    g = s.g; specks(s, 700, lambda: g.uniform(-.31, .31), lambda: g.uniform(-.31, .31), MUDC * 1.0, .009)
    s.put(1.25)
    s = P('pa', 26); linen(s, LINEN * .95); s.put()
    s = P('ck', 60); g = scan('wood_table_worn'); g = lay(s, g, .7) / g.mean((0, 1)); s.c = g ** 1.3 * C(134, 122, 104); s.c *= (1 + .14 * s.n(.3, .02, o=2))[..., None]; s.r[:] = .9; s.h += .0012 * s.n(.3, .006, o=2)      # grey old deal
    s.mix(sst(.4, 1.6, s.n(.12, o=3)) * .6, MUDC, .95); s.mix(sst(1.0, 1.4, s.n(.3, .008)) * .7, f=.35); s.put()
    s = P('bl', 27)                                                                     # grey wool blanket with a dull red stripe
    s.c = np.ones_like(s.c) * C(110, 106, 96) * (1 + .10 * s.n(.012) + .06 * s.n(.1))[..., None]
    s.mix(np.clip((.05 - np.abs(s.Y - .16)) / .01, 0, 1) * .85, C(104, 46, 38)); s.mix(np.clip((.012 - np.abs(s.Y - .25)) / .006, 0, 1) * .85, C(104, 46, 38))
    s.h += .002 * s.n(.012) + .004 * s.n(.12, .03); s.r[:] = .95; s.put()


# ------------------------------------------------------------------------------------------------ hard parts
def alu(s, base=C(174, 172, 166), polish=.5):
    s.c = np.ones_like(s.c) * base
    m = s.n(.09, o=3)
    s.c *= (1 + .10 * m + .05 * s.n(.4))[..., None]
    s.m[:] = .88
    s.r = .40 + .10 * m + .05 * s.n(.004, .05) + .04 * s.n(.05, .004)
    s.h += .0018 * s.n(.11, o=2)


def turned(s, k, p=.032, sc=.17):
    """Engine turning: overlapping rows of polished spots."""
    row = np.floor(s.Y / p); x = s.X + (row % 2) * p / 2
    q = np.hypot((x / p % 1 - .5), (s.Y / p % 1 - .5)) * p
    w = np.sin(q * 2 * np.pi / .0042) * .5 + (.6 - q / p)
    s.c *= (1 + k * sc * w)[..., None]; s.r += k * .05 * w


def scuffs(s, n, amt=.3, L=.08):
    for _ in range(n):
        x, y, a, l = s.g.uniform(s.X.min(), s.X.max()), s.g.uniform(s.Y.min(), s.Y.max()), s.g.normal(0, .6), s.g.uniform(.2, 1) * L
        k = np.clip((.0014 - s.seg(x, y, x + l * np.cos(a), y + l * np.sin(a))) / s.dx + .5, 0, 1) * amt * s.g.uniform(.3, 1)
        s.mix(k, f=s.g.choice([.55, 1.35])); s.r += k * .15


def grime(s, k): s.mix(np.clip(k, 0, 1), C(38, 31, 24), .55, .15)


def hard():
    s = P('me', 40); X, Z = s.X, -s.Y                                                   # front panels .55-1.2 (and deck over the tank to 1.55)
    alu(s, C(160, 158, 151)); s.r += .08; turned(s, (np.abs(X - .86) < .23) * 1. * (Z > -.1), .034, .20); scuffs(s, 70)
    for x in (.64, 1.13):
        s.mix(np.exp(-((X - x) / .003) ** 2) * .85, f=.25); s.h -= np.exp(-((X - x) / .004) ** 2) * .0015; grime(s, np.exp(-((X - x - .012) / .014) ** 2) * .45)
        for z in np.arange(-.48, .50, .075): s.screw(x + .022, -z + s.g.normal(0, .002), .0065, (.46, .43, .38)); grime(s, np.exp(-(((X - x - .024) / .008) ** 2)) * sst(z, z - .005, Z) * sst(z - .09, z, Z) * .35)
    k = s.box(.88, .22, .26, .20); s.mix(np.exp(-(k / .003) ** 2) * .85, f=.25); s.h += np.clip(-k / .004, 0, 1) * .0012
    for ox in (-.115, .115):
        for oy in (-.085, .085): s.screw(.88 + ox, .22 + oy, .007, (.55, .45, .25))
    for i in range(5):                                                                  # louvres
        k = np.clip(-s.box(.80 + i * .045, -.03, .018, .16) / .004, 0, 1); s.h += k * .006 * np.clip((s.X - .79 - i * .045) / .018 + .5, 0, 1); s.mix(np.clip(-s.box(.811 + i * .045, -.03, .006, .15) / .003, 0, 1), f=.15)
    grime(s, sst(-.05, -.5, Z) * (.42 + .35 * s.n(.12, .05, o=3))); grime(s, sst(.35, 1.1, s.n(.5, .014)) * .55 * sst(.45, .8, X)); grime(s, np.clip(s.n(.10, o=4) * .5 + s.n(.02, o=3) * .4 - .35, 0, .35)); s.put(1.2)

    s = P('cw', 41); X, Y = s.X, s.Y                                                    # cowl: x round, y from lip inside (0) to the back edge (.50)
    alu(s, C(158, 156, 150)); s.c *= (1 + .02 * s.n(.9, .003) + .09 * s.n(.16, o=3))[..., None]; s.r += -.09 + .02 * s.n(.9, .003) + .07 * s.n(.12, o=3)
    s.h += .0034 * s.n(.15, o=2)
    for _ in range(16):
        x, y, q = s.g.uniform(0, 2.9), s.g.uniform(.14, .46), s.g.uniform(.012, .045); d2 = ((X - x) ** 2 + ((Y - y) * s.g.uniform(.6, 1.6)) ** 2) / q ** 2
        s.h -= .22 * q * np.exp(-d2); s.mix(np.exp(-(np.sqrt(d2) - 1.1) ** 2 * 9) * .25, f=1.25)
    scuffs(s, 170, .35, .12)
    lowq = sst(.75, 1.0, np.abs(X - 1.45) / 1.45)                                       # both ends of the strip are the bottom
    # red band round the front edge, chipped to the metal by stones
    chip = np.clip(sst(1.05, 1.35, s.n(.009, o=3) + .5 * s.n(.06, o=2) + .55 * sst(.045, .01, np.abs(Y - .05))) + sst(1.2, 1.5, s.n(.035, .012, o=3) + .8 * sst(.012, .0, np.abs(Y - .15))), 0, 1)
    band = np.clip((.150 + .0015 * s.n(.05) - Y) / .003 + .5, 0, 1) * np.clip(1 - chip * .9, 0, 1); s.mix(band * .96, RED * (1 + .12 * s.n(.2, o=2))[..., None], .40 + .08 * s.n(.05), .0); s.h += band * .0004
    for x in (.02, .98, 1.95, 2.88): s.mix(np.exp(-((X - x) / .003) ** 2) * .85, f=.22); [s.screw(x + o, y, .006) for y in np.arange(.17, .47, .042) for o in (-.018, .018)]; grime(s, np.exp(-((X - x) / .03) ** 2) * .30 * (Y > .15))
    k = np.exp(-((Y - .448) / .003) ** 2); s.mix(k * .8, f=.3); [(s.screw(x, .468, .007), grime(s, np.exp(-((X - x) / .008) ** 2) * sst(.468, .478, Y) * .5)) for x in np.arange(.06, 2.9, .10)]
    for x0 in (.62, 2.02):                                                              # hinged flap with its fasteners
        k = s.box(x0 + .1, .30, .26, .17); s.mix(np.exp(-(k / .003) ** 2) * .85, f=.22); s.h += np.clip(-k / .004, 0, 1) * .0012; grime(s, np.exp(-(np.maximum(k, 0) / .012) ** 2) * .3 * (k > 0))
        for ox in (-.11, .11):
            for oy in (-.065, .065): s.screw(x0 + .1 + ox, .30 + oy, .008, (.55, .45, .25))
    grime(s, sst(.1, 1.2, s.n(.014, .5) + .5 * s.n(.05, .7)) * (.12 + .75 * lowq) * sst(.10, .3, Y)); grime(s, sst(.07, .0, Y) * .75); grime(s, lowq * (.4 + .3 * s.n(.1, o=2)))
    for _ in range(26):                                                                 # castor oil flung out of the front and blown back
        x, y, l, q = s.g.normal(1.45, .9), s.g.uniform(.10, .30), s.g.uniform(.08, .32), s.g.uniform(.003, .010)
        s.mix(np.clip(1 - np.abs(X - x - .012 * s.n(.12, .3)) / q, 0, 1) * sst(y, y + .01, Y) * sst(y + l, y + l * .3, Y) * .6, C(58, 40, 22), .26, .2)
    s.mix(np.clip(s.n(.05, .20, o=4) * .7 + s.n(.02, .05, o=2) * .4 - .30, 0, .45) * .7, C(132, 110, 82), .62, .4)
    s.mix(sst(1.1, 2.0, s.n(.10, o=4)) * .4, C(120, 118, 112), .62, .6); s.put(1.2)

    ply = scan('plywood')
    s = P('pl', 42); X, Z = s.X, -s.Y                                                   # varnished ply, 1.12-2.02
    s.c = lay(s, ply, .8) * C(152, 120, 86) / C(128, 100, 70); s.c *= (1 + .05 * s.n(.3))[..., None]; s.r = .33 + .08 * s.n(.08, o=3); s.h += .0008 * s.n(.12)
    for x in (1.15, 1.985):
        for z in np.arange(-.42, .24, .055): s.screw(x, -z + s.g.normal(0, .0015), .0052, (.50, .38, .16))
    for z in (.195, -.415):
        for x in np.arange(1.2, 1.97, .07): s.screw(x, -z, .0052, (.50, .38, .16))
    k = s.box(1.60, .10, .30, .26); s.mix(np.exp(-(k / .003) ** 2) * .8, f=.25); s.h += np.clip(-k / .003, 0, 1) * .001
    for y in (.0, .2): s.mix(np.clip(-s.box(1.465, y + .01, .05, .03) / .002, 0, 1), C(122, 92, 44), .4, .8)
    s.mix(np.clip((.012 - np.hypot(X - 1.73, s.Y - .10)) / .003, 0, 1), C(150, 116, 58), .35, .85); s.mix(np.exp(-(np.hypot(X - 1.71, s.Y - .10) / .05) ** 2) * .35, f=.6)
    s.mix(np.clip(-s.box(1.60, .36, .20, .07) / .006, 0, 1) * .75, C(120, 84, 50), .7)   # foot worn step
    s.mix(sst(.75, 1.7, s.n(.05, o=3)) * .5, C(176, 142, 100), .7); s.mix(sst(1.0, 1.9, s.n(.09, .02, o=2)) * .5, f=.55)
    s.mix(sst(-.1, -.44, Z) * np.clip(.4 + .5 * s.n(.35, .06, o=2), 0, .9), C(50, 34, 20), .36); s.mix(np.clip(-(X - 1.14) / .02 + .5, 0, 1) * .5, f=.4); s.put()

    s = P('cy', 43); X, Y = s.X, s.Y                                                    # cylinder: y 0 = foot, .30 = head
    s.c[:] = C(142, 137, 128); s.m[:] = .85; s.r[:] = .42; s.c *= (1 + .12 * s.n(.05, o=3))[..., None]
    k = sst(.10, .22, Y); s.mix(k * .55, C(96, 70, 50), .5, .7); s.mix(sst(.05, .0, Y) * .8, C(46, 38, 30), .4); s.mix(np.clip(s.n(.04, .1, o=2) - .2, 0, .8), C(56, 42, 30), .4, .5); s.put(1.)

    for nm, col, r, m, dirt in (('ca', C(168, 166, 158), .48, .8, .45), ('st', C(92, 91, 88), .46, .75, .3), ('br', C(176, 138, 74), .36, .92, .4), ('cu', C(150, 92, 62), .40, .9, .5)):
        s = P(nm, 44 + len(nm + str(r))); s.c[:] = col; s.c *= (1 + .12 * s.n(.05, o=3))[..., None]; s.r[:] = r; s.r += .10 * s.n(.03, o=3); s.m[:] = m; s.h += .0004 * s.n(.012)
        s.mix(np.clip(s.n(.05, o=3) * .7 - .1, 0, 1) * dirt, C(44, 34, 25), .6, .2)
        if nm == 'st': s.mix(np.clip(s.n(.03, o=3) - .55, 0, 1) * .9, C(112, 68, 40), .8, .2); s.mix(sst(1.2, 1.9, s.n(.006)) * .7, C(150, 148, 142), .35, .9)
        if nm == 'br': s.mix(np.clip(s.n(.07, o=2) - .3, 0, 1) * .5, C(100, 84, 50), .55)
        s.put()
    s = P('ru', 49); X, Y = s.X, s.Y; s.c[:] = C(52, 50, 48); s.r[:] = .85               # y across the tyre
    s.c *= (1 + .15 * s.n(.03, o=3))[..., None]; tr = np.abs(Y - .08) < .026
    for o in (-.018, -.006, .006, .018): s.h -= .0025 * np.exp(-((Y - .08 - o) / .0018) ** 2)
    s.h -= .001 * tr * (((X + Y * .5) / .02 % 1) < .15)
    s.mix(np.clip(.30 + .35 * s.n(.04, o=4), 0, .75) * sst(.055, .02, np.abs(Y - .08)), MUDC * 1.15, .95); s.mix(np.clip(.02 + .35 * s.n(.03, o=4), 0, .6), MUDC, .95); s.put()
    L = scan('brown_leather')
    s = P('le', 50); s.c = lay(s, L, .5) * 1.35; s.c *= (1 + .16 * s.n(.12, o=2))[..., None]; s.r = .50 + .1 * s.n(.05); s.h += .0005 * s.n(.010, o=2) + .0009 * s.n(.014, .10)
    s.mix(sst(.5, 1.9, s.n(.04, o=4)) * .4, C(140, 104, 74), .6); s.mix(sst(.6, 1.6, s.n(.04, .15)) * .5, f=.45); s.put(1.4)
    s = P('bu', 51); a = (s.Y + s.X * .12) / .0125 % 1; s.h += .004 * np.sqrt(np.clip(1 - (a * 2 - 1) ** 2, 0, 1)); s.c[:] = C(126, 112, 88); s.r[:] = .9
    s.mix(1 - np.sqrt(np.clip(1 - (a * 2 - 1) ** 2, 0, 1)), f=.25); s.mix((((s.X * 2 + s.Y) / .006 % 1) < .3) * .5, C(66, 62, 74)); s.mix(np.clip(.35 + .5 * s.n(.03), 0, .8), C(70, 56, 42)); s.put(.8)
    s = P('we', 52); s.c[:] = C(148, 134, 104); s.r[:] = .92; s.c *= (1 + .10 * np.sin(s.Y * 2 * np.pi / .004) * np.sign(np.sin(s.X * 2 * np.pi / .012)) + .12 * s.n(.05))[..., None]
    for x in (.006, .044): s.mix(np.exp(-((s.X - x) / .0015) ** 2) * (((s.Y / .008) % 1) < .6) * .7, f=.45)
    s.mix(np.clip(s.n(.02, .06, o=4) * .5, 0, .5), C(96, 80, 58)); s.put()
    s = P('sp', 59); s.c[:] = C(70, 76, 70); s.r[:] = .48; s.c *= (1 + .10 * s.n(.05, o=3))[..., None]; k = sst(.7, 1.3, s.n(.02, o=4)); s.mix(k * .7, C(128, 122, 112), .45, .6); grime(s, np.clip(s.n(.06, o=2) * .5 - .1, 0, .5)); s.put()   # grey-green paint on steel tube
    s = P('bk', 53); s.c[:] = C(88, 66, 44); s.r[:] = .8; s.c *= (1 + .2 * s.n(.03, o=3))[..., None]; s.put()     # dark inside stuff

    V, W = scan('oak_veneer_01', rot=True), scan('wood_table_worn')
    for nm, seed, tint in (('s1', 54, C(138, 98, 66)), ('s2', 55, C(122, 98, 74))):    # varnished spruce: struts, 2 m of grain
        s = P(nm, seed); g = lay(s, V, .55, 0, .1 * seed) / V.mean((0, 1)); s.c = g ** 1.15 * tint; s.c *= (1 + .08 * s.n(.35, .05) + .05 * s.n(.7, .006))[..., None]
        s.r = .30 + .07 * s.n(.2, .02, o=2); s.h += .0004 * s.n(.4, .008)
        s.mix(sst(.85, 1.7, s.n(.10, .02, o=3)) * .55, tint * 1.5 + .05, .65); s.mix(sst(1.0, 1.9, s.n(.05, .01, o=2)) * .6, f=.4)
        s.mix(sst(.5, 1.6, s.n(.3, .04, o=2)) * .3, f=.6); s.put()
    prop_map()

    s = P('da', 57); X, Y = s.X, s.Y                                                    # instrument board, 0.84 m wide
    s.c = lay(s, W, .9) * 1.25; s.r = .34 + .06 * s.n(.05); s.c *= (1 + .08 * s.n(.1))[..., None]
    for i, (x, y, q, kind) in enumerate(((-.21, -.34, .058, 0), (-.055, -.36, .072, 1), (.12, -.345, .060, 2), (.245, -.30, .040, 3), (-.27, -.21, .034, 3))):
        d, a = np.hypot(X - x, Y - y), np.arctan2(X - x, -(Y - y))
        s.mix(np.clip((q * 1.45 - d) / (q * .3), 0, 1) * .5, f=.45)
        k = np.clip((q * 1.17 - d) / .003 + .5, 0, 1); s.mix(k, C(178, 140, 76), .30, .92); s.h += .006 * np.exp(-((d - q * 1.08) / (q * .07)) ** 2)
        f = np.clip((q * .98 - d) / .002 + .5, 0, 1); s.mix(f, C(28, 27, 26) if i % 2 == 0 else C(206, 198, 176), .20, 0.)
        ink = C(200, 192, 170) if i % 2 == 0 else C(36, 32, 28)
        for u in np.linspace(-2.3, 2.3, 24 if kind != 3 else 9):
            long_ = 1 if abs((u + 2.3) / 4.6 * 4 % 1) < .1 else 0
            t = np.abs(np.angle(np.exp(1j * (a - u)))) * d; s.mix(np.clip((.0016 + .0008 * long_ - t) / .0012, 0, 1) * (d < q * .9) * (d > q * (.74 - .12 * long_)), ink)
        u = (-1.6, .5, -2.1, -.4, 1.2)[i]
        nd = s.seg(x - .2 * q * np.sin(u), y + .2 * q * np.cos(u), x + .78 * q * np.sin(u), y - .78 * q * np.cos(u)); s.mix(np.clip((.0024 - nd) / .0014, 0, 1), ink); s.mix(np.clip((.006 - d) / .002, 0, 1), C(150, 118, 60), .3, .9)
        for o in range(4): s.screw(x + q * 1.12 * np.sin(o * 1.571 + .8), y - q * 1.12 * np.cos(o * 1.571 + .8), .0035, (.4, .34, .2))
    for x in (.05, .10, .15):                                                           # switches
        d = np.hypot(X - x, Y + .20); s.mix(np.clip((.016 - d) / .002, 0, 1), C(40, 34, 28), .35); s.h += .006 * np.clip((.016 - d) / .004, 0, 1); s.mix(np.clip((.005 - d) / .002, 0, 1), C(186, 150, 84), .25, .9)
    s.mix(np.clip(-s.box(-.10, -.18, .13, .035) / .003, 0, 1), C(150, 118, 62), .4, .85); [s.screw(-.10 + o, -.18, .004, (.3, .26, .16)) for o in (-.055, .055)]
    s.mix(sst(.8, 1.7, s.n(.04, o=3)) * .4, C(150, 104, 64), .6); s.put(1.)

    s = P('in', 58); X, Z = s.X, -s.Y                                                   # inside of the body: daylight through cloth, spruce frame
    s.c[:] = C(152, 128, 84); s.c *= (1 + .10 * s.n(.3, o=2) + .05 * s.g.normal(0, 1, X.shape))[..., None]; s.r[:] = .85
    wd = lay(s, V, .6) / V.mean((0, 1)) * C(150, 98, 52)
    def bar(d, w):
        k = np.clip((w / 2 - d) / .003 + .5, 0, 1); s.mix(np.exp(-(np.maximum(d - w / 2, 0) / .02) ** 2) * .5, f=.45); s.c = s.c * (1 - k[..., None]) + wd * k[..., None]; s.r = s.r * (1 - k) + .45 * k; s.h += k * .008
    s.mix((X < 2.02) * 1., C(142, 104, 62))
    for a, b in ((1.62, 2.02), (2.02, 2.62), (2.62, 3.24), (3.24, 3.85)):
        for q in ((a, -.18, b, .42), (a, .42, b, -.18)): s.mix(np.clip((.0035 - s.seg(*q)) / .002, 0, 1), C(70, 68, 64), .4, .8)
    for x in (1.65, 2.02, 2.62, 3.24, 3.84): bar(np.abs(X - x), .034)
    for z in (.18, -.42): bar(np.abs(Z - z), .04)
    for x in (2.02, 2.62, 3.24):
        for z in (.18, -.42): s.mix(np.clip(-s.box(x, -z, .07, .07) / .003, 0, 1), C(66, 64, 60), .45, .7); s.screw(x, -z, .008)
    s.mix(sst(-.15, -.5, Z) * .5, C(60, 46, 32)); s.put()


# ------------------------------------------------------------------------------------------------ propeller: carved from glued boards
def blade(r):
    """radius -> chord, pitch angle, thickness, sweep of the middle line (m)."""
    r = np.asarray(r, float)
    ch = np.interp(r, [0, .09, .2, .38, .62, .85, 1.05, 1.17, 1.225, 1.25], [.13, .135, .14, .175, .212, .208, .176, .135, .09, .025])
    th = np.interp(r, [0, .09, .2, .38, .62, .85, 1.05, 1.25], [.10, .10, .082, .052, .034, .024, .017, .008])
    return ch, np.arctan2(1.75, 2 * np.pi * np.maximum(r, .24)) * np.clip((r - .04) / .22, 0, 1) ** .8, th, .018 * np.sin(np.clip(r / 1.25, 0, 1) * np.pi)


def prop_map():
    s = P('pf', 56); X, Y = s.X, s.Y                                                    # x radius, y chord offset
    ch, an, th, _ = blade(X[0])
    q = np.clip(Y / (ch / 2), -1.1, 1.1)
    face = Y * np.sin(an) + th * .8 * (1 - q ** 2) + .004 * s.n(.5, .05)                # how deep the cut goes through the stack of boards
    lam = np.floor(face / .0165 + 50)
    W, V = scan('wood_table_worn'), scan('oak_veneer_01', rot=True)
    tn = np.random.default_rng(5).uniform(.82, 1.18, 120)[lam.astype(int) % 120]
    g = lay(s, V, .7) / V.mean((0, 1))
    odd = (lam % 2)[..., None]
    s.c = (g ** 1.2) * (C(80, 50, 35) * odd + C(122, 82, 53) * (1 - odd)) * tn[..., None]
    f = face / .0165 % 1; e = np.minimum(f, 1 - f); s.mix(np.exp(-(e / .05) ** 2) * .55, f=.42)
    s.r = .40 + .07 * s.n(.1, o=2); s.h += .0003 * s.n(.3, .006)
    le = sst(.72, .90, q); worn = le * sst(.25, .8, X) * np.clip(.65 + .5 * s.n(.05, .02, o=2), 0, 1)
    s.mix(worn * .85, C(172, 142, 104), .75); s.h -= worn * .001 * (1 + s.n(.008))
    s.mix(sst(1.10, 1.14, X) * (q > .35), C(150, 116, 60), .38, .85); [s.screw(x, .5 * float(np.interp(x, X[0], ch)) * k, .004, (.6, .5, .3)) for x in (1.13, 1.16, 1.19) for k in (.5, .8)]
    s.mix(sst(.9, 1.8, s.n(.08, .02, o=3)) * .5, f=.5); s.mix(sst(.25, .1, X) * .4, f=.5); g_ = s.g
    specks(s, 200, lambda: g_.uniform(.3, 1.2), lambda: g_.uniform(-.1, .1), C(60, 44, 30), .004, .6, .6); s.put()


def paint(out):
    wing('wt', 11, LINEN, False); wing('wu', 12, UNDER, True); wing('wl', 13, UNDER * .97, True)
    body_side('fsL', 21, False); body_side('fsR', 28, True); deck(); tail(); hard()
    dn = lambda a: a.reshape(T, S, T, S, -1).mean((1, 3)).squeeze()
    files = []
    for i, A in enumerate(AT):
        n = dn(A['n']); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        orm = np.dstack([np.ones((T, T)), dn(A['r']), dn(A['m'])])
        f = []
        for k, a in (('col', srgb(dn(A['c']))), ('nor', n * .5 + .5), ('orm', orm)):
            p = f'{out}/{["fabric", "hard", "body"][i]}_{k}.png'; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(p); f.append(p)
        files.append(f)
    return files


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True); print(paint(sys.argv[1]))
