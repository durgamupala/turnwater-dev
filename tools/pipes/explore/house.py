"""One ordinary house of the first street, built the bakery's way (trial, 25 Dec): thick walls, set-back windows, rooms behind the glass, weather where water runs.

  python house.py OUT.blend [bare]
Blender metres: x -3.8..3.8 along the street (right of who looks at it = +x), y 0 = face of the bricks, street toward -y, z 0 = the road, pavement .12.
It takes the place of the street's near row, s 31.2 to 38.8: same front line, eaves 6.9, ridge 10.46. In the game: turned half round, x = 35 - s, y = w depth.
"""
import json, math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import bpy
    from mathutils import Matrix, Vector, noise
    from furnish import Furnish
    from shell import Kit, scan_materials
except ImportError: pass

X, E, P0, F0, C0, F1, C1, EV = 3.8, .42, .12, .30, 3.16, 3.42, 6.36, 6.9
D, RH = 4.3, 10.46                      # to the ridge: depth and height
T = .030                                # plaster on the bricks
DX = 2.53                               # the door's middle
LOW = [(-3.05, -2.01, 1.02, 2.62), (-.56, .48, 1.02, 2.62)]; UP = [(-3.02, -2.04, 4.22, 5.80), (-.53, .45, 4.22, 5.80), (2.04, 3.02, 4.22, 5.80)]; DOOR = (DX - .54, DX + .54, F0, F0 + 2.62)
SUN = (.777, -.314, .545); OUT_TINT = (1.03, .97, .97); FOOT = 0.
PAL = dict(green=(.115, .17, .135), pale=(.58, .55, .48), blue=(.10, .15, .17))
paint = lambda c, r=.62: dict(film='paint', ph='white_planks_clean', turn=1, rgb=c, tint=tuple(q * 1.55 for q in c), rough=r)
TABLE = {
    'plaster': dict(film='plaster', relief=.007, ph='painted_plaster_wall', tile=2.0, mute=.4, rgb=(.6, .5, .34), tint=(1.62, 1.33, .95)), 'brick': dict(film='brick', relief=.014, ph='brick_wall_08', rgb=(.38, .22, .16), mute=.75, tint=(1.72, 1.18, .90)),
    'stone': dict(film='stone', relief=.006, ph='concrete_floor_worn_001', tile=1.6, rgb=(.5, .45, .36), mute=.6, tint=(1.25, 1.13, .93)), 'tiles': dict(film='tiles', relief=.05, ph='clay_roof_tiles_02', tile=2.5, rgb=(.34, .17, .1), mute=.50, tint=(.74, .76, .74)),
    'shut': paint(PAL['green']), 'door': {'as': 'wash', 'shade': (.150, .215, .235), 'film': 'paint', 'ph': 'white_plaster_02', 'rgb': PAL['blue']}, 'cream': paint(PAL['pale']), 'wood': dict(film='wood', ph='weathered_brown_planks', rgb=(.3, .2, .13), mute=.5, tint=(.80, .74, .64)), 'dark': dict(film='wood', ph='dark_wood', rgb=(.2, .12, .07), mute=.85, soft=.55, tint=(1.5, 1.28, .95)),
    'wash': dict(film='paint', ph='white_plaster_02', rgb=(.6, .56, .47), even=.95, mute=.6, tint=(1.72, 1.60, 1.36)), 'paper': {'as': 'wash', 'shade': (.52, .60, .46), 'film': 'paint', 'ph': 'white_plaster_02', 'rgb': (.36, .40, .28)}, 'paper2': {'as': 'wash', 'shade': (.80, .66, .52), 'film': 'paint', 'ph': 'white_plaster_02', 'rgb': (.5, .4, .3)},
    'linen': dict(ph='rough_linen', mute=1., rgb=(.5, .47, .4), tint=(1.0, .93, .78)), 'drape': {'as': 'linen', 'shade': (.40, .44, .34), 'ph': 'rough_linen', 'rgb': (.26, .28, .2)}, 'lace': {'as': 'linen', 'shade': (1., 1., .98), 'ph': 'rough_linen', 'rgb': (.66, .64, .58)},
    'iron': dict(rgb=(.040, .040, .042), rough=.55, metal=.6), 'brass': dict(rgb=(.42, .26, .09), rough=.35, metal=1.), 'glass': dict(rgb=(.8, .88, .88), rough=.05, alpha=.14), 'enamel': dict(rgb=(.62, .60, .54), rough=.25), 'clay': dict(rgb=(.38, .20, .12), rough=.9), 'soil': dict(rgb=(.05, .038, .028), rough=.95), 'void': dict(rgb=(.012, .011, .010), rough=.95),
    'leaf1': dict(rgb=(.075, .125, .045), rough=.7), 'leaf2': dict(rgb=(.13, .18, .065), rough=.7), 'bloom': dict(rgb=(.72, .68, .56), rough=.8), 'print': dict(rgb=(.32, .30, .22), rough=.8), 'zinc': dict(rgb=(.19, .20, .20), rough=.55, metal=.5), 'plate': dict(rgb=(.34, .42, .46), rough=.3), 'lead': dict(rgb=(.17, .175, .18), rough=.7), 'col': dict(rgb=(.8, .1, .6)), 'flame': dict(rgb=(1., .165, .012), rough=.9),
}

STAIN_TOP = 1.; ALB = dict(plaster=.40, cream2=.52, brick=.42, wood=.50, stone=.62, tiles=.56, cream=.80, zinc=.55, clay=.6, shut=.85, door=.9)          # brought to the brightness of the houses beside it
# ---- weather: what a point of the outside is multiplied by (read by pack.py, one small picture for the whole house)
def _n(p, s=0):
    i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); r = 0
    h = lambda q: np.modf(np.abs(np.sin(q @ np.array([127.1, 311.7, 74.7])[:p.shape[-1]] + s) * 43758.5453))[0]
    for k in range(2 ** p.shape[-1]): b = np.array([k >> j & 1 for j in range(p.shape[-1])]); r = r + h(i + b) * np.prod(np.where(b, f, 1 - f), -1)
    return r
fbm = lambda p, s=0: (_n(p, s) + .5 * _n(p * 2.1, s + 1) + .25 * _n(p * 4.3, s + 2)) / 1.75
def stain(co, no, mat):
    x, y, z = co.T; q = np.ones((len(co), 3)); st = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); xz = np.stack([x, z], 1)
    def dark(k, c): q[:] = q * (1 - np.clip(k, 0, 1)[:, None] * (1 - np.array(c)))
    front = (y < .06) & (z < EV + .1); wall = front & np.isin(mat, ['plaster', 'brick', 'stone'])
    q *= (.90 + .20 * fbm(xz * .8, 3) + .08 * (fbm(xz * 5, 5) - .5))[:, None]
    run = fbm(np.stack([x * 11, z * .7], 1), 9); fine = fbm(np.stack([x * 34, z * 1.1], 1), 11)          # how water draws down a wall: thin upright lines
    dark(wall * st(6.0, 6.75, z + .5 * (fbm(xz * 1.4, 21) - .5)) * .75, (.46, .44, .42))                          # soot and damp under the eaves
    for a, b, lo, hi in LOW + UP:
        u = np.minimum(np.abs(x - a + .10), np.abs(x - b - .10)); d = lo - .1 - z; L = .7 + .8 * run
        dark(wall * (d > 0) * np.exp(-np.clip(d, 0, 9) / (.38 * L)) * (.75 * np.exp(-(u / .11) ** 2) + .42 * ((x > a - .15) & (x < b + .15))) * (.45 + 1.1 * fine) * 1.5, (.30, .29, .25))
    d = 3.30 - z; dark(wall * (d > 0) * np.exp(-np.clip(d, 0, 9) / .16) * (.2 + .8 * run) * .6, (.5, .5, .46))    # drip line under the string course
    g = np.exp(-((x + 3.52) / .20) ** 2) * st(.35, .75, run + .35 * st(3.2, .4, z)); dark(wall * g * st(6.6, 5.2, z) * .75, (.40, .48, .30))            # a leaking joint in the rain pipe: green
    foot = st(1.0, .08, z - P0 + .75 * (fbm(xz * 1.7, 31) - .5)); dark(wall * foot * .72, (.40, .39, .30)); dark(wall * st(.24, .0, z - P0 + .2 * (fbm(xz * 4, 33) - .5)) * .5, (.42, .47, .30))
    c = np.floor(np.stack([x / .62 + .37, z / .33, y / .5], 1)); h = np.modf(np.abs(np.sin(c @ np.array([12.99, 78.23, 37.7])) * 4375.85))[0]; k = mat == 'stone'; q *= np.where(k[:, None], (.72 + .55 * h)[:, None] * np.stack([1 + .10 * (h - .5), np.ones(len(h)), 1 - .16 * (h - .5)], 1), 1); dark(k * st(.52, .75, fbm(xz * 6, 35) ) * .5, (1.35, 1.35, 1.25)); dark(k * st(.55, .7, fbm(xz * 1.9, 37)) * .6, (.55, .55, .48))          # every stone from its own bed, pale where it has flaked, dark where soot sits
    up = no[:, 2] > .6; dark(np.isin(mat, ['stone']) & up, (.66, .66, .58)); dark((mat == 'stone') & (z < .45) & (np.abs(x - DX) < .34) & up, (1.25, 1.22, 1.15))
    r = mat == 'tiles'; s = fbm(np.stack([x * .9, y * .5], 1), 41); dark(r * st(.48, .72, s) * .6, (.55, .57, .52)); dark(r * st(.62, .75, fbm(np.stack([x * 5, y * 5], 1), 43)) * .55, (1.35, 1.40, .95)); dark(r * st(1.4, -.3, y + (s - .5) * 2) * .45, (.52, .60, .42))
    b = (mat == 'brick') & (z > 7); dark(b * st(10.6, 11.9, z + (fbm(co[:, [0, 2]] * 2, 45) - .5)) * .8, (.35, .33, .32))
    h = np.isin(mat, ['shut', 'cream', 'door']) & (y < .3); w = fbm(np.stack([x * 14, z * 2.2], 1), 51); dark(h * st(.60, .72, w) * .8, (1.7, 1.6, 1.35)); dark(h * (.10 + .25 * st(.4, .7, fbm(xz * 3, 53))), (.7, .7, .66))         # sun-worn paint, bare in places
    q *= np.select([mat == m for m in ALB], [np.full(len(q), v) for v in ALB.values()], .72)[:, None]; return np.clip(q, 0, 1)


def shutter(k, n, hinge, w, h, side, ang, r, gone=()):
    """a leaf of slats on two iron hinges; side = which way it lies from its hinge (+1 = +x), ang = degrees it still stands off the wall"""
    hx, hy, hz = hinge; M = Matrix.Translation((hx, hy, hz)) @ Matrix.Rotation(math.radians(-side * ang), 4, 'Z') @ Matrix.Diagonal((side, 1, 1, 1)); back = ang > 25
    def face(vs, m='shut', uv=None): vs = [M @ Vector(v) for v in vs]; uv = uv; vs, uv = (vs[::-1], uv[::-1] if uv else None) if side < 0 else (vs, uv); k.face(n, vs, m, uv)
    t = .038
    def bar(a, b, lo, hi, up=True, m='shut', y0=-t, y1=0.):
        b_ = .006; o = (a * 3 + lo) % 1; U = lambda p: [(q[2] + o, q[0]) if up else (q[0] + o, q[2]) for q in p]
        f = [(a + b_, y0, lo), (b - b_, y0, lo), (b - b_, y0, hi), (a + b_, y0, hi)]; face(f, m, U(f))
        for x, x2, s in ((a, a + b_, 1), (b, b - b_, -1)): f = [(x, y0 + b_, lo), (x2, y0, lo), (x2, y0, hi), (x, y0 + b_, hi)][::s]; face(f, m, U(f)); f = [(x, y1, lo), (x, y0 + b_, lo), (x, y0 + b_, hi), (x, y1, hi)][::s]; face(f, m, [(q[2], q[1]) for q in f])
        for z, s in ((hi, 1), (lo, -1)): f = [(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)][::s]; face(f, m, [(q[0], q[1]) for q in f])
        if back: f = [(b, y1, lo), (a, y1, lo), (a, y1, hi), (b, y1, hi)]; face(f, m, U(f))
    s = .062; bar(0, s, 0, h); bar(w - s, w, 0, h); mid = h * .46
    for a, b in ((0, .10), (mid, mid + .075), (h - .075, h)): bar(s, w - s, a, b, False, y0=-t + .003)
    for lo, hi in ((.10, mid), (mid + .075, h - .075)):
        m = round((hi - lo) / .066); p = (hi - lo) / m
        for i in range(m):
            z = lo + i * p
            if (round(lo, 2), i) in gone or i in gone and lo > .2: continue
            j = r.uniform(-.004, .004); f = [(s, -.033, z + .004 + j), (w - s, -.033, z + .004 - j), (w - s, -.008, z + p + .010), (s, -.008, z + p + .010)]; face(f, 'shut', [(q[0] + i * .31, q[2]) for q in f]); f = [(s, -.024, z - .003 + j), (w - s, -.024, z - .003 - j), f[1], f[0]]; face(f, 'shut', [(q[0] + i * .31, q[1]) for q in f])
            if back: f = [(w - s, -.024, z - .003), (s, -.024, z - .003), (s, .0, z + p + .004), (w - s, .0, z + p + .004)]; face(f, 'shut', [(q[0] + i * .31, q[2]) for q in f])
    for z in (.17, h - .17): f = [(-.012, -t - .005, z), (.26, -t - .005, z + .006), (.26, -t - .005, z + .020), (-.012, -t - .005, z + .026)]; face(f, 'iron'); f = [(-.012, -t, z), (.26, -t, z + .006), (.26, -t - .005, z + .006), (-.012, -t - .005, z)]; face(f, 'iron')


def pane(k, n, a, b, lo, hi, y, cols, rows, mat='cream', f=.058, split=True):
    """a sash window: two frames, the upper one a little further out; the glass sits behind the bars"""
    B = lambda x0, x1, z0, z1, y0, y1, g, sk='': k.box(n, x0, x1, y0, y1, z0, z1, mat, skip=sk or ('+y -z +z' if g == 'z' else '+y -x +x'), grain=g)
    zm = lo + (hi - lo) * .5 if split else hi
    B(a, a + .045, lo, hi, y - .05, y + .06, 'z'); B(b - .045, b, lo, hi, y - .05, y + .06, 'z'); B(a + .045, b - .045, hi - .045, hi, y - .05, y + .06, 'x')
    for z0, z1, d in (((lo, zm + .02, .028), (zm - .02, hi - .045, .0)) if split else ((lo, hi - .045, 0.),)):
        p, q = a + .045, b - .045; B(p, p + f, z0, z1, y + d, y + d + .035, 'z'); B(q - f, q, z0, z1, y + d, y + d + .035, 'z'); B(p + f, q - f, z0, z0 + (.075 if z0 == lo else .045), y + d, y + d + .035, 'x'); B(p + f, q - f, z1 - .045, z1, y + d, y + d + .035, 'x')
        for i in range(1, cols): x = p + f + (q - p - 2 * f) * i / cols; B(x - .010, x + .010, z0 + .045, z1 - .045, y + d + .004, y + d + .03, 'z', '+y -z +z')
        for j in range(1, rows): z = z0 + .06 + (z1 - z0 - .105) * j / rows; B(p + f, q - f, z - .010, z + .010, y + d + .006, y + d + .03, 'x', '+y -x +x')
        g = y + d + .018; k.face('glass_outside', [(p + f, g, z0 + .045), (q - f, g, z0 + .045), (q - f, g, z1 - .045), (p + f, g, z1 - .045)], 'glass')


def cloth(k, n, a, b, lo, hi, y, mat, r, folds=5, deep=.035, gather=0., scallop=0.):
    """a hanging curtain seen from the street; gather: how far it is drawn in at a tie half way down"""
    m = folds * 3; rows = [0, .35, .62, 1.] if gather else [0, 1.]; ph = r.uniform(0, 6); W = []
    for t in rows:
        z = hi + (lo - hi) * t; p = 1 - abs(gather) * math.exp(-((t - .62) / .22) ** 2); row = []
        for i in range(m + 1): u = i / m; x = (a + (b - a) * u * p) if gather >= 0 else (b - (b - a) * (1 - u) * p); row.append((x, y + deep * (.6 + .4 * t) * math.sin(u * folds * math.tau + ph + .5 * math.sin(u * 9)), z + (scallop * abs(math.sin(u * folds * math.pi)) if t == 1. else 0)))
        W.append(row)
    for p, q in zip(W, W[1:]):
        for i in range(m): k.face(n, [q[i], q[i + 1], p[i + 1], p[i]], mat, [((b - a) * j / m * 1.5, z[2]) for j, z in ((i, q[i]), (i + 1, q[i + 1]), (i + 1, p[i + 1]), (i, p[i]))], True)


def front(k, r):
    O = 'outside'; holes = [DOOR] + LOW + UP
    k.wall(O, 'x', 0., E, -X, X, -.1, EV, 'brick', None, holes, skip_reveal=True)
    for a, b, lo, hi in LOW + UP + [DOOR]:         # deep reveals, plastered, turning onto the wall with a soft corner
        y0 = -T; c = .022
        for x, s in ((a, 1), (b, -1)):
            f = [(x, y0 + c, lo), (x, y0 + c, hi), (x, E, hi), (x, E, lo)]; k.face(O, f[::-1] if s > 0 else f, 'plaster', [(q[1], q[2]) for q in (f[::-1] if s > 0 else f)])
        f = [(a, y0 + c, hi), (b, y0 + c, hi), (b, E, hi), (a, E, hi)]; k.face(O, f[::-1], 'plaster')
    # ---- the plaster: a skin with thickness, gone where walls really lose it: at the foot, below a leaking pipe, under one sill, at a corner
    C = .105; nu, nv = round((2 * X - .02) / C), round((EV - .62) / C); U0, V0 = -X + .01, .60; cu, cv = (2 * X - .02) / nu, (EV - .62) / nv; SP = [(-3.55, 1.0, .62, .85), (-3.62, 4.4, .34, 1.0), (.95, .72, .85, .36), (3.45, 3.95, .52, .50), (-1.15, 3.95, .40, .26), (1.5, 6.05, .42, .26), (3.62, 1.2, .32, .5), (-1.4, .70, .4, .22)]
    def field(x, z):
        f = 1.4
        for a, b, w, h in SP: f = min(f, math.hypot((x - a) / w, (z - b) / h) - 1)
        f += .55 * noise.noise((x * 2.3, z * 2.3, 4.)) + .28 * noise.noise((x * 6.1, z * 6.1, 8.)); return f
    cutout = lambda x, z: any(a - .001 < x < b + .001 and lo - .001 < z < hi + .001 for a, b, lo, hi in holes)
    xs = sorted({U0 + i * cu for i in range(nu + 1)}); zs = [V0 + j * cv for j in range(nv + 1)]
    for a, b, lo, hi in holes:                     # grid lines are moved onto the openings
        for v in (a, b): i = min(range(len(xs)), key=lambda i: abs(xs[i] - v)); xs[i] = v
        for v in (lo, hi):
            if v > V0: j = min(range(len(zs)), key=lambda j: abs(zs[j] - v)); zs[j] = v
    F = [[field(x, z) for x in xs] for z in zs]; nu, nv = len(xs) - 1, len(zs) - 1; used = set(); open_ = lambda i, j: cutout((xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2)
    full = lambda i, j: 0 <= i < nu and 0 <= j < nv and (i, j) not in used and not open_(i, j) and min(F[j][i], F[j][i + 1], F[j + 1][i], F[j + 1][i + 1]) > 0
    put = lambda vs, soft=False: k.face(O, vs, 'plaster', [(q[0], q[2]) for q in vs], soft); lost = []
    for j in range(nv):
        for i in range(nu):
            if full(i, j):
                w = 1
                while full(i + w, j): w += 1
                h = 1
                while all(full(i + x, j + h) for x in range(w)): h += 1
                used |= {(i + x, j + y) for x in range(w) for y in range(h)}; a, b, c, d = xs[i], xs[i + w], zs[j], zs[j + h]; put([(a, -T, c), (b, -T, c), (b, -T, d), (a, -T, d)])
    for j in range(nv):
        for i in range(nu):
            if open_(i, j): continue
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; f = [F[y][x] for x, y in c]
            if min(f) > 0 or max(f) <= 0: continue
            P, cut = [], []
            for a, b, fa, fb in zip(c, c[1:] + c[:1], f, f[1:] + f[:1]):
                pa, pb = (xs[a[0]], zs[a[1]]), (xs[b[0]], zs[b[1]])
                if fa > 0: P.append(pa)
                if (fa > 0) != (fb > 0): t = fa / (fa - fb); m = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t); P.append(m); cut.append(m)
            if len(P) > 2: put([(x, -T, z) for x, z in P])
            if len(cut) == 2:                      # the broken edge slopes down to the bricks, wider in one place than in the next
                (a, b), (c_, d) = cut; mid = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)); foot = []
                for x, z in cut: g = Vector((field(x + .02, z) - field(x - .02, z), field(x, z + .02) - field(x, z - .02))); g = -g.normalized(); w = .010 + .030 * abs(noise.noise((x * 9, z * 9, 2.))); foot.append((x + g.x * w, .002, z + g.y * w))
                v = [(a, -T, b), (c_, -T, d), foot[1], foot[0]]; e = (Vector(v[1]) - Vector(v[0])).cross(Vector(v[2]) - Vector(v[0])); put(v if e.y < 0 else v[::-1], True)
    # ---- the foot: big worn stones, a sloping top that throws rain off
    x = -X; n = 0
    while x < X - .01:
        w = min(r.uniform(.62, 1.05), X - x); w = X - x if X - x - w < .35 else w; y = -.062 + r.uniform(-.008, .008); a, b = x, x + w
        if not (a > DOOR[0] - .2 and b < DOOR[1] + .2):
            for p, q in ([(a, min(b, DOOR[0] - .17)), (max(a, DOOR[1] + .17), b)] if b > DOOR[0] - .17 and a < DOOR[1] + .17 else [(a, b)]):
                if q - p < .06: continue
                h = .60 + r.uniform(-.006, .006); k.box(O, p + .004, q - .004, y, .02, -.1, h, 'stone', skip='-z +y +z', grain='x'); f = [(p + .004, y, h), (q - .004, y, h), (q - .004, .004, h + .055), (p + .004, .004, h + .055)]; k.face(O, f, 'stone')
        x += w; n += 1
    for x in (-2.53, .85):                         # cellar gratings
        k.box(O, x - .20, x + .20, -.074, -.06, .24, .46, 'void', skip='+y'); [k.box(O, x - .19 + i * .075, x - .163 + i * .075, -.084, -.07, .25, .45, 'iron', skip='+y -z +z') for i in range(5)]; k.box(O, x - .21, x + .21, -.086, -.066, .45, .475, 'iron', skip='+y'); k.box(O, x - .21, x + .21, -.086, -.066, .225, .25, 'iron', skip='+y')
    # ---- string course and sills, in single stones
    def course(z0, z1, d, stones):
        for i in range(stones): a, b = -X + 2 * X * i / stones, -X + 2 * X * (i + 1) / stones; j = r.uniform(-.005, .005); k.box(O, a + .003, b - .003, -d + j, 0, z0, z1 + j, 'stone', skip='+y', grain='x')
    course(3.30, 3.47, .085, 6); course(3.47, 3.505, .115, 6)
    for a, b, lo, hi in LOW + UP: k.box(O, a - .13, b + .13, -.135, .20, lo - .105, lo + .006, 'stone', grain='x'); k.box(O, a - .10, b + .10, -.09, 0, lo - .15, lo - .105, 'stone', skip='+y', grain='x')
    # a raised plaster band round every opening
    for a, b, lo, hi in LOW + UP:
        w = .135; k.box(O, a - w, a, -T - .022, .0, lo, hi, 'cream2', skip='+y -z +z', grain='z'); k.box(O, b, b + w, -T - .022, .0, lo, hi, 'cream2', skip='+y -z +z', grain='z'); k.box(O, a - w, b + w, -T - .022, .0, hi, hi + w, 'cream2', skip='+y', grain='x')
        if hi < 3: m = (a + b) / 2; v = [(m - .075, hi - .012), (m + .075, hi - .012), (m + .105, hi + .16), (m - .105, hi + .16)]; y = -.105; k.face(O, [(x, y, z) for x, z in v], 'stone'); [k.face(O, [(p[0], y, p[1]), (p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], y, q[1])], 'stone') for p, q in zip(v, v[1:] + v[:1])]; k.box(O, a - w - .05, b + w + .05, -.12, 0, hi + .16, hi + .215, 'stone', skip='+y', grain='x')


def doorway(k, r):
    O = 'outside'; a, b, lo, hi = DOOR
    for s, x in ((-1, a), (1, b)):                 # jamb stones, long and short
        for i in range(8): h = (hi - P0 + .02) / 8; w = (.25 if i % 2 else .16) + r.uniform(-.012, .012); z = P0 - .02 + i * h; k.box(O, *sorted((x - s * .006, x + s * w)), -.088 + r.uniform(-.006, .006), .30, z + .003, z + h - .003, 'stone', skip='+y', grain='z')
    m = (a + b) / 2; k.box(O, a - .22, b + .22, -.09, .30, hi, hi + .26, 'stone', skip='+y', grain='x'); k.box(O, a - .30, b + .30, -.20, 0, hi + .26, hi + .33, 'stone', skip='+y', grain='x'); k.box(O, a - .27, b + .27, -.15, 0, hi + .21, hi + .26, 'stone', skip='+y', grain='x')
    k.box(O, a - .20, b + .20, -.42, .26, -.1, F0 - .02, 'stone', skip='-z +y', grain='x')
    y = .24; f = .07; zt = lo + 2.10            # frame, fanlight, leaf
    for x0, x1 in ((a, a + f), (b - f, b)): k.box(O, x0, x1, y - .04, y + .08, lo - .02, hi, 'door', skip='+y', grain='z')
    k.box(O, a + f, b - f, y - .04, y + .08, hi - f, hi, 'door', skip='+y', grain='x'); k.box(O, a + f, b - f, y - .055, y + .08, zt, zt + .075, 'door', skip='+y', grain='x')
    g0, g1 = zt + .075, hi - f; k.face('glass_outside', [(a + f, y + .02, g0), (b - f, y + .02, g0), (b - f, y + .02, g1), (a + f, y + .02, g1)], 'glass'); [k.box(O, x - .012, x + .012, y, y + .04, g0, g1, 'door', skip='+y -z +z', grain='z') for x in (m - .16, m + .16)]
    p, q, s = a + f, b - f, .115; Y = y + .012
    for x0, x1, z0, z1, g in ((p, p + s, lo, zt, 'z'), (q - s, q, lo, zt, 'z'), (m - .05, m + .05, lo + .22, zt - .12, 'z'), (p + s, q - s, lo, lo + .22, 'x'), (p + s, q - s, zt - .12, zt, 'x'), (p + s, m - .05, lo + .86, lo + 1.02, 'x'), (m + .05, q - s, lo + .86, lo + 1.02, 'x')): k.box(O, x0, x1, Y, Y + .045, z0, z1, 'door', skip='+y', grain=g)
    for x0, x1 in ((p + s, m - .05), (m + .05, q - s)):
        for z0, z1 in ((lo + .22, lo + .86), (lo + 1.02, zt - .12)):          # a field panel: flat middle, sloping sides
            c = .05; v = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; w = [(x0 + c, z0 + c), (x1 - c, z0 + c), (x1 - c, z1 - c), (x0 + c, z1 - c)]; k.face(O, [(x, Y + .014, z) for x, z in w], 'door', [(z, x) for x, z in w]); [k.face(O, [(v[i][0], Y + .034, v[i][1]), (v[(i + 1) % 4][0], Y + .034, v[(i + 1) % 4][1]), (w[(i + 1) % 4][0], Y + .014, w[(i + 1) % 4][1]), (w[i][0], Y + .014, w[i][1])], 'door') for i in range(4)]
    k.cyl(O, (p + .062, Y, lo + .98), (p + .062, Y - .045, lo + .98), .012, 'brass', 8, caps=False); k.cyl(O, (p + .062, Y - .035, lo + .98), (p + .062, Y - .07, lo + .98), .031, 'brass', 12, .024); k.box(O, p + .035, p + .09, Y - .006, Y, lo + .86, lo + 1.08, 'brass', skip='+y')
    k.box(O, m - .115, m + .115, Y - .008, Y, lo + .905, lo + .975, 'brass', skip='+y'); k.box(O, m - .085, m + .085, Y - .012, Y - .007, lo + .925, lo + .955, 'void', skip='+y')
    c = [(m + .052 * math.sin(t), Y - .035, lo + 1.50 + .062 * math.cos(t)) for t in [math.tau * i / 8 for i in range(8)]]; [k.cyl(O, u, v, .008, 'iron', 4, caps=False) for u, v in zip(c, c[1:] + c[:1])]; k.cyl(O, (m, Y, lo + 1.56), (m, Y - .05, lo + 1.56), .02, 'iron', 8); k.box(O, m - .02, m + .02, Y - .02, Y, lo + 1.41, lo + 1.45, 'iron', skip='+y')
    # number 7 on an enamel plate, a bell pull, a boot scraper
    x, z = a - .34, 2.05; k.cyl(O, (x, -T + .004, z), (x, -T - .012, z), .085, 'enamel', 14, .078); bar = lambda u0, w0, u1, w1, w=.012: k.face(O, [(u0 - w, -T - .0135, w0), (u1 - w, -T - .0135, w1), (u1 + w, -T - .0135, w1), (u0 + w, -T - .0135, w0)][::1 if w1 > w0 else -1], 'void'); k.box(O, x - .034, x + .034, -T - .0135, -T - .012, z + .030, z + .048, 'void', skip='+y'); bar(x - .012, z - .046, x + .022, z + .031)
    x = b + .30; k.cyl(O, (x, -T, 1.42), (x, -T - .012, 1.42), .042, 'brass', 10, .036); k.cyl(O, (x, -T - .01, 1.42), (x, -T - .05, 1.42), .010, 'iron', 6, caps=False); k.cyl(O, (x, -T - .045, 1.42), (x, -T - .06, 1.42), .024, 'brass', 10, .018)
    x = a - .42; [k.cyl(O, (u, -.21, P0 - .01), (u, -.21, P0 + .20), .010, 'iron', 4) for u in (x - .11, x + .11)]; k.box(O, x - .11, x + .11, -.214, -.206, P0 + .12, P0 + .165, 'iron')


def windows(k, r):
    for i, (a, b, lo, hi) in enumerate(LOW): pane(k, 'outside', a, b, lo + .006, hi, .20, 2, 2)
    for i, (a, b, lo, hi) in enumerate(UP): pane(k, 'outside', a, b, lo + .006, hi, .20, 2, 2)
    S = lambda w, hx, side, ang, gone=(): shutter(k, 'outside', (hx, -T - .028, w[2] + .012), (w[1] - w[0]) / 2 - .006, w[3] - w[2] - .02, side, ang, r, gone)
    S(LOW[0], LOW[0][0] - .012, -1, 5); S(LOW[0], LOW[0][1] + .012, 1, 7); S(LOW[1], LOW[1][0] - .012, -1, 6, (4,)); S(LOW[1], LOW[1][1] + .012, 1, 4)
    S(UP[0], UP[0][0] - .012, -1, 5); S(UP[0], UP[0][1] + .012, 1, 46); S(UP[1], UP[1][0] - .012, -1, 7); S(UP[1], UP[1][1] + .012, 1, 6, (3, 4)); S(UP[2], UP[2][0] - .012, -1, 5); S(UP[2], UP[2][1] + .012, 1, 8)
    for a, b, lo, hi in LOW + UP:                  # little iron catches that hold the leaves back
        for x, s in ((a - .47, -1), (b + .47, 1)): k.box('outside', x - .007, x + .007, -T - .085, -T, lo - .03, lo - .016, 'iron', skip='+y -y'); k.box('outside', x - .010, x + .010, -T - .085, -T - .073, lo - .06, lo + .045, 'iron', skip='+y -z')


def eaves(k, r):
    O = 'outside'; pr = [(0, 6.50), (.05, 6.52), (.07, 6.60), (.13, 6.64), (.15, 6.70), (.15, 6.76)]; n = 6
    for i in range(n):
        a, b = -X + 2 * X * i / n + .002, -X + 2 * X * (i + 1) / n - .002
        for (y0, z0), (y1, z1) in zip(pr, pr[1:]): k.face(O, [(a, -y0, z0), (b, -y0, z0), (b, -y1, z1), (a, -y1, z1)], 'cream2', [(a, z0), (b, z0), (b, z1 + y1 - y0), (a, z1 + y1 - y0)])
    k.box(O, -X - .02, X + .02, -.46, 0, 6.76, 6.785, 'wood', skip='+y +z', grain='x')
    for i in range(13): x = -X + .12 + i * (2 * X - .24) / 12; k.box(O, x - .035, x + .035, -.44, -.13, 6.66, 6.76, 'wood', skip='+y +z', grain='y')
    # half-round gutter that has sunk a little between its brackets, and the pipe it feeds
    m, g, gx, R = 5, 4, 0, .068; zz = lambda x: 6.80 - .012 * (X - x) / X - .010 * math.sin(x * 2.4) ** 2; yy = -.50
    for i in range(g):
        a, b = -X - .03 + (2 * X + .06) * i / g, -X - .03 + (2 * X + .06) * (i + 1) / g
        for j in range(m):
            t0, t1 = math.pi * j / m, math.pi * (j + 1) / m; q = lambda x, t, R_: (x, yy + R_ * math.cos(t), zz(x) - R_ * math.sin(t)); k.face(O, [q(b, t0, R), q(a, t0, R), q(a, t1, R), q(b, t1, R)][::-1], 'zinc', soft=True)
        k.cyl(O, (a, yy - R, zz(a)), (b, yy - R, zz(b)), .009, 'zinc', 4, caps=False)
    for x in (-3.0, -1.8, -.6, .6, 1.8, 3.0): k.box(O, x - .012, x + .012, yy - R - .012, yy + R, zz(x) - R - .014, zz(x) - R - .002, 'iron'); k.box(O, x - .012, x + .012, yy - R - .014, yy - R - .004, zz(x) - R, zz(x) + .012, 'iron')
    px = -3.62; pts = [(px, yy, 6.74), (px, yy, 6.66), (px, -.13, 6.34), (px, -.13, .34), (px, -.24, .22)]
    for i, (p, q) in enumerate(zip(pts, pts[1:])): k.cyl(O, p, q, .048, 'zinc', 8, caps=i == 3)
    for z in (5.9, 4.1, 2.45, .95): k.cyl(O, (px, -.13, z), (px, -.13, z + .05), .057, 'zinc', 8); k.box(O, px - .075, px + .075, -.135, 0, z + .012, z + .036, 'iron', skip='+y')


def roof(k, r):
    O = 'outside'; y0, z0 = -.47, 6.86 - .0; L = math.hypot(D - y0, RH - z0); nx, ny = 10, 5; sag = lambda u, v: -.055 * math.sin(math.pi * v) * (.6 + .4 * math.sin(u * 5 + 1)) - .05 * math.sin(math.pi * u) * v + .018 * noise.noise((u * 7, v * 4, 3.))
    P = lambda u, v: (-X - .03 + (2 * X + .06) * u, y0 + (D - y0) * v, z0 + (RH - z0) * v + sag(u, v)); up = lambda u, v, d: (P(u, v)[0], P(u, v)[1] - d * (RH - z0) / L, P(u, v)[2] + d * (D - y0) / L)
    dm = (-.62, .62, 1.05, 3.1)                    # where the dormer stands through it: x, y
    for i in range(nx):
        for j in range(ny): q = [P(i / nx, j / ny), P((i + 1) / nx, j / ny), P((i + 1) / nx, (j + 1) / ny), P(i / nx, (j + 1) / ny)]; k.face(O, q, 'tiles', [(q_[0], v * L / ny) for q_, v in zip(q, (j, j, j + 1, j + 1))])
    # the lowest row of round tiles stands free over the gutter
    n = 34; w = (2 * X + .06) / n
    for i in range(n):
        x = -X - .03 + (i + .5) * w; j = r.uniform(-.02, .012); u = (i + .5) / n; ln = .30; s = 3; rr = w * .47; a0 = up(u, 0, .0); a = (x, a0[1] - .055 + j, a0[2] - .03); b = (x, a[1] + ln * (D - y0) / L, a[2] + ln * (RH - z0) / L + .012); up_ = Vector((0, -(RH - z0) / L, (D - y0) / L)); ring = lambda c, q: [Vector(c) + Vector((q * math.cos(t), 0, 0)) + up_ * q * .72 * math.sin(t) for t in [math.pi - math.pi * h / s for h in range(s + 1)]]; A, B = ring(a, rr), ring(b, rr * .9); I = ring(a, rr * .74)
        o = r.random() * 2; [k.face(O, [A[h], A[h + 1], B[h + 1], B[h]], 'tiles', [(o + h * .035, 0), (o + h * .035 + .035, 0), (o + h * .035 + .035, ln), (o + h * .035, ln)], True) for h in range(s)]; [k.face(O, [A[h], I[h], I[h + 1], A[h + 1]], 'clay') for h in range(s)]; k.face(O, I[::-1], 'void')
    n = 9
    for i in range(n): u0, u1 = i / n, (i + 1) / n + .006; a, b = P(u0, 1), P(min(u1, 1), 1); j = r.uniform(-.008, .008); k.cyl(O, (a[0], D, a[2] - .02 + j), (b[0], D, b[2] - .035 + j), .118, 'clay', 6, .105, caps=i == n - 1)
    # ---- the dormer: a small house of its own, lead at its foot
    x0, x1, f, zb, zt = -.62, .62, .82, 7.86, 9.12; S = lambda y: z0 + (RH - z0) * (y - y0) / (D - y0)
    k.wall(O, 'x', f, f + .12, x0, x1, S(f) - .15, zt, 'wood', None, [(-.42, .42, 8.12, 8.98)], reveal='cream'); pane(k, O, -.42, .42, 8.12, 8.98, f + .05, 2, 1, split=True); k.box(O, -.50, .50, f - .06, f + .04, 8.06, 8.12, 'cream', skip='+y', grain='x'); [k.box(O, x - .045, x + .045, f - .018, f, 8.12, 9.0, 'cream', skip='+y', grain='z') for x in (-.46, .46)]; k.box(O, -.505, .505, f - .018, f, 8.98, 9.07, 'cream', skip='+y', grain='x')
    yb = lambda z: y0 + (z - z0) * (D - y0) / (RH - z0) + .12
    for x, s in ((x0, -1), (x1, 1)): v = [(x, f, S(f) - .1), (x, yb(zt), zt), (x, f, zt)]; k.face(O, v if s > 0 else v[::-1], 'wood', [(q[1], q[2]) for q in (v if s > 0 else v[::-1])])
    rz = zt + .46; ov = .13; v = [(x0, f, zt), (x1, f, zt), (0, f, rz)]; k.face(O, v, 'wood', [(q[0], q[2]) for q in v])
    for s in (-1, 1):
        e = s * (x1 + ov); ze = zt - ov * .46 / x1; W = math.hypot(x1 + ov, rz - ze); q = [(e, f - .14, ze), (e, yb(ze), ze), (0, yb(rz), rz), (0, f - .14, rz)]; g = [(a, b, c + .055) for a, b, c in q]; o = 1 if s > 0 else -1; uv = [(q[0][1], 0), (q[1][1], 0), (q[2][1], W), (q[3][1], W)]
        k.face(O, g[::o], 'tiles', uv[::o]); k.face(O, q[::-o], 'wood', uv[::-o]); k.face(O, [q[3], q[0], g[0], g[3]][::o], 'cream', [(0, 0), (W, 0), (W, .06), (0, .06)][::o]); k.face(O, [q[0], q[1], g[1], g[0]][::o], 'clay')
        a_, b_ = Vector((e, f - .15, ze - .06)), Vector((0, f - .15, rz - .06)); h = Vector((0, 0, .12)); k.face(O, [a_, b_, b_ + h, a_ + h][::-o], 'cream', [(0, 0), (W, 0), (W, .12), (0, .12)][::-o])
    k.cyl(O, (0, f - .16, rz + .05), (0, yb(rz) + .1, rz + .05), .075, 'clay', 8); k.face(O, [(x0 - .08, f - .20, S(f - .20) + .035), (x1 + .08, f - .20, S(f - .20) + .035), (x1 + .08, f + .01, S(f) + .11), (x0 - .08, f + .01, S(f) + .11)], 'lead')
    # ---- the chimney: bricks, two stepped courses, pots of different height
    cx, cy = 2.55, 3.75; k.box(O, cx - .48, cx + .48, cy - .30, cy + .30, 9.2, 11.55, 'brick', skip='-z'); k.box(O, cx - .53, cx + .53, cy - .35, cy + .35, 11.55, 11.63, 'brick'); k.box(O, cx - .58, cx + .58, cy - .40, cy + .40, 11.63, 11.74, 'brick'); k.box(O, cx - .50, cx + .50, cy - .32, cy + .32, 11.74, 11.80, 'stone')
    for x, h, q in ((cx - .24, .44, .125), (cx + .22, .33, .13)): k.cyl(O, (x, cy, 11.78), (x, cy, 11.78 + h), q, 'clay', 12, q * .84, caps=False); k.cyl(O, (x, cy, 11.78 + h - .05), (x, cy, 11.78 + h), q * 1.02, 'clay', 12); k.cyl(O, (x, cy, 11.78 + h + .001), (x, cy, 11.78 + h + .002), q * .68, 'void', 12)
    k.face(O, [(cx - .56, cy - .42, S(cy - .42) + .03), (cx + .56, cy - .42, S(cy - .42) + .03), (cx + .56, cy - .295, S(cy) + .14), (cx - .56, cy - .295, S(cy) + .14)], 'lead')


def rooms(k, r):
    n = 'in_ground'; x0, xw, x1, yb = -3.5, 1.72, 3.55, 4.1
    # walls inside, floor by floor: parlour and hall below, two bedrooms above
    k.wall(n, 'x', .30, E, x0, xw, F0, C0, None, 'paper', LOW, reveal='cream', skip_reveal=True); k.wall(n, 'x', .30, E, xw + .1, x1, F0, C0, None, 'wash', [DOOR], skip_reveal=True)
    for a, b, z0, z1, m in ((x0, xw, F0, C0, 'paper'), (xw + .1, x1, F0, C0, 'wash'), (x0, .95, F1, C1, 'paper2'), (1.05, x1, F1, C1, 'wash')):
        k.face(n, [(a, yb, z0), (b, yb, z0), (b, yb, z1), (a, yb, z1)], m); k.face(n, [(a, E, z0), (a, yb, z0), (a, yb, z1), (a, E, z1)], m); k.face(n, [(b, yb, z0), (b, E, z0), (b, E, z1), (b, yb, z1)], m)
        k.face(n, [(a, E, z0), (b, E, z0), (b, yb, z0), (a, yb, z0)], 'wood', [(E, a), (E, b), (yb, b), (yb, a)]); k.face(n, [(a, yb, z1), (b, yb, z1), (b, E, z1), (a, E, z1)], 'wash')
        k.box(n, a, b, yb - .02, yb, z0, z0 + .16, 'dark', skip='+y -z -x +x', grain='x'); k.box(n, a, b, yb - .03, yb, z1 - .36, z1 - .32, 'dark', skip='+y -x +x', grain='x')
    k.wall(n, 'x', .30, E, x0, .95, F1, C1, None, 'paper2', UP[:2], skip_reveal=True); k.wall(n, 'x', .30, E, 1.05, x1, F1, C1, None, 'wash', UP[2:], skip_reveal=True)
    # ---- parlour: fireplace with a clock, dresser with plates, a table by the window
    c = -1.0; y = yb; k.box(n, c - .75, c + .75, y - .32, y, F0, C0, 'paper', skip='+y -z +z'); y -= .32; k.box(n, c - .62, c - .44, y - .05, y, F0, F0 + 1.12, 'dark', skip='+y', grain='z'); k.box(n, c + .44, c + .62, y - .05, y, F0, F0 + 1.12, 'dark', skip='+y', grain='z'); k.box(n, c - .74, c + .74, y - .17, y, F0 + 1.12, F0 + 1.17, 'dark', skip='+y', grain='x'); k.box(n, c - .44, c + .44, y - .04, y, F0 + .78, F0 + 1.12, 'dark', skip='+y', grain='x'); k.box(n, c - .44, c + .44, y - .015, y - .005, F0, F0 + .78, 'void', skip='+y')
    k.box(n, c - .11, c + .11, y - .14, y - .03, F0 + 1.17, F0 + 1.42, 'dark', grain='z'); k.cyl(n, (c, y - .141, F0 + 1.31), (c, y - .148, F0 + 1.31), .07, 'enamel', 10); [k.cyl(n, (c + d, y - .09, F0 + 1.17), (c + d, y - .09, F0 + 1.37), .035, 'brass', 6, .018) for d in (-.52, .52)]
    k.box(n, c - .42, c + .42, y - .03, y, F0 + 1.62, F0 + 2.22, 'dark', skip='+y', grain='x'); k.box(n, c - .36, c + .36, y - .034, y - .03, F0 + 1.68, F0 + 2.16, 'print', skip='+y')
    a, b, y = .45, 1.62, yb; k.box(n, a, b, y - .46, y, F0, F0 + .86, 'dark', skip='+y -z', grain='x'); k.box(n, a - .02, b + .02, y - .48, y, F0 + .86, F0 + .89, 'dark', skip='+y', grain='x'); [k.box(n, x, x + .03, y - .22, y, F0 + .89, F0 + 2.05, 'dark', skip='+y', grain='z') for x in (a, b - .03)]
    for z in (1.25, 1.62, 2.02): k.box(n, a + .03, b - .03, y - .22, y, F0 + z, F0 + z + .025, 'dark', skip='+y', grain='x'); [k.face(n, [(a + .16 + i * .21 + .092 * math.cos(math.tau * j / 10), y - .08, F0 + z + .125 + .092 * math.sin(math.tau * j / 10)) for j in range(10)], 'plate' if (i + int(z * 9)) % 2 else 'enamel') for i in range(5) if z < 2]
    t = F0 + .74; k.box(n, -.62, .52, .75, 1.45, t - .03, t, 'dark', grain='x'); [k.box(n, x, x + .055, y_, y_ + .055, F0, t - .03, 'dark', skip='-z +z', grain='z') for x in (-.56, .40) for y_ in (.80, 1.34)]; k.box(n, -.66, .56, .71, 1.49, t, t + .006, 'linen'); k.box(n, -.66, .56, .705, .712, t - .22, t + .006, 'linen', skip='+y')
    k.cyl(n, (-.05, 1.05, t), (-.05, 1.05, t + .02), .07, 'brass', 8, .05); k.cyl(n, (-.05, 1.05, t + .02), (-.05, 1.05, t + .11), .018, 'brass', 6, caps=False); k.cyl(n, (-.05, 1.05, t + .11), (-.05, 1.05, t + .19), .07, 'brass', 10, .045); k.cyl(n, (-.05, 1.05, t + .30), (-.05, 1.05, t + .46), .13, 'enamel', 10, .055, caps=False); k.cyl('glass_outside', (-.05, 1.05, t + .19), (-.05, 1.05, t + .42), .026, 'glass', 8, .022, caps=False)
    # hall: a rail with a coat and a hat, stairs that go up
    for i in range(9): z = F0 + (i + 1) * .2; k.box(n, xw + .1, xw + .95, 1.9 + i * .235, 2.14 + i * .235, z - .2, z, 'wood', skip='+y -x -z', grain='x')
    # ---- above: beds, a wardrobe, a washstand
    z = F1; k.box(n, -3.4, -2.35, 2.0, 4.05, z + .28, z + .58, 'linen'); k.box(n, -3.42, -2.33, 2.0, 3.4, z + .56, z + .64, 'drape'); k.box(n, -3.42, -2.33, 4.02, 4.08, z, z + 1.15, 'dark', grain='x'); k.box(n, -3.3, -2.45, 3.6, 3.95, z + .58, z + .74, 'linen'); k.box(n, -.75, .35, 3.55, yb, z, z + 2.05, 'dark', skip='+y -z', grain='z'); k.box(n, -.80, .40, 3.50, yb, z + 2.05, z + 2.14, 'dark', skip='+y', grain='x'); [k.box(n, x0_, x1_, 3.54, 3.552, z + .25, z + 1.9, 'dark', grain='z') for x0_, x1_ in ((-.70, -.22), (-.18, .30))]
    k.box(n, 2.4, 3.4, 3.65, yb, z, z + .8, 'dark', skip='+y -z', grain='x'); k.box(n, 2.6, 3.2, yb - .03, yb, z + 1.15, z + 1.85, 'dark', skip='+y', grain='z'); k.box(n, 2.65, 3.15, yb - .034, yb - .03, z + 1.2, z + 1.8, 'plate', skip='+y')
    # ---- curtains, each window as somebody left it
    yc = E - .055
    for i, (a, b, lo, hi) in enumerate(LOW): cloth(k, n, a + .02, b - .02, lo + .05, lo + .80, yc - .05, 'lace', r, 7, .018, 0, .03); k.cyl(n, (a, yc - .05, lo + .81), (b, yc - .05, lo + .81), .007, 'brass', 4, caps=False)
    for w, m, u, v in ((LOW[0], 'drape', .27, .27), (LOW[1], 'drape', .24, .30), (UP[0], 'linen', .30, .22), (UP[2], 'linen', .27, .27)):
        a, b, lo, hi = w; cloth(k, n, a - .03, a + u, lo - .10, hi - .02, yc, m, r, 3, .030, .45); cloth(k, n, b - v, b + .03, lo - .10, hi - .02, yc, m, r, 3, .030, -.45)
    a, b, lo, hi = UP[1]; k.box(n, a + .03, b - .03, yc - .02, yc - .012, lo + .72, hi - .02, 'lace', skip='+y'); k.cyl(n, (a + .02, yc - .016, lo + .715), (b - .02, yc - .016, lo + .715), .011, 'dark', 6); k.cyl(n, ((a + b) / 2, yc - .016, lo + .71), ((a + b) / 2, yc - .016, lo + .62), .003, 'linen', 4)
    k.wall(n, 'x', 1.6, 1.7, -.6, .6, 7.9, 9.1, 'wash', None); k.face(n, [(-.6, .95, 8.0), (.6, .95, 8.0), (.6, 1.6, 8.0), (-.6, 1.6, 8.0)], 'wood'); cloth(k, n, -.40, -.12, 8.14, 8.95, 1.0, 'linen', r, 3, .02); cloth(k, n, .16, .40, 8.14, 8.95, 1.0, 'linen', r, 3, .02)


def plants(k, r):
    """a box of trailing green on the middle sill, a pot on the step: single small leaves, so the edge is never a card"""
    O = 'outside'; a, b, lo, hi = UP[1]; x0, x1, y0, y1, z0 = a + .06, b - .06, -.125, .06, lo + .006
    k.box(O, x0, x1, y0, y1, z0, z0 + .16, 'wood', skip='-z +z', grain='x'); k.face(O, [(x0, y0, z0 + .145), (x1, y0, z0 + .145), (x1, y1, z0 + .145), (x0, y1, z0 + .145)], 'soil'); [k.box(O, x - .012, x + .012, y0 - .012, y0, z0 - .04, z0 + .10, 'iron', skip='+y') for x in (x0 + .12, x1 - .12)]
    def leaf(c, d, s, m):
        d = Vector(d).normalized(); t = d.cross(Vector((r.uniform(-.4, .4), r.uniform(-1, .2), 1))).normalized(); c = Vector(c); u = t.cross(d).normalized() * s * .12
        q = [c, c + d * s * .5 + t * s * .30 - u, c + d * s, c + d * s * .5 - t * s * .30 - u]; n_ = (q[1] - q[0]).cross(q[2] - q[0]); q = q if n_.y < .25 * abs(n_.z) + 1e-9 and (n_.z > 0 or n_.y < 0) else q[::-1]; k.face(O, q, m, soft=True)
    def bush(cx, cy, cz, w, n, hang, bloom):
        for i in range(n):
            x = cx + r.uniform(-w, w); fall = r.random() < hang; z = cz + (r.uniform(-.30, .04) * r.random() if fall else r.uniform(0, .17) * (1 - (abs(x - cx) / w) ** 3)); y = cy - (.09 + r.uniform(0, .05) if fall else r.uniform(-.07, .10)); leaf((x, y, z), (r.uniform(-.7, .7), -r.uniform(.3, 1), r.uniform(-.9, .1) if fall else r.uniform(-.2, .8)), r.uniform(.05, .085), 'leaf1' if r.random() < .55 else 'leaf2')
        for i in range(bloom):
            x, y, z = cx + r.uniform(-w, w) * .9, cy - r.uniform(.05, .14), cz + r.uniform(.02, .17)
            for j in range(5): t = math.tau * j / 5 + x; leaf((x, y, z), (math.cos(t), -.35, math.sin(t)), .026, 'bloom')
    bush((x0 + x1) / 2, (y0 + y1) / 2 - .02, z0 + .14, .40, 190, .45, 6)
    px, py = DOOR[0] - .36 + .0, -.30
    px = DOOR[1] + .34; py = -.27; k.cyl(O, (px, py, P0), (px, py, P0 + .22), .095, 'clay', 14, .135, caps=False); k.cyl(O, (px, py, P0 + .20), (px, py, P0 + .245), .148, 'clay', 14, .150, caps=False); k.cyl(O, (px, py, P0 + .215), (px, py, P0 + .222), .138, 'soil', 12); bush(px, py + .05, P0 + .23, .15, 85, .25, 4)


def building():
    k = Kit(); k.round = dict(stone=.014, cream2=.012, door=.005); r = random.Random(7)
    front(k, r); doorway(k, r); windows(k, r); eaves(k, r); roof(k, r); rooms(k, r); plants(k, r)
    # an old house is never quite square: it leans and has sunk toward one side. Straight lines stay straight, so nothing opens
    for n, fs in k.q.items():
        for i, (vs, m, uv, soft) in enumerate(fs):
            for v in vs: x, y, z = v; v.x += .0022 * z * (1 + .15 * x) - .004; v.z += (.0036 * x - .0009 * x * z) * min(1, max(0, z) / .6) * 1.0 if z > .6 else 0; v.y += .0030 * max(0, z - .6)
    return k


TABLE['cream2'] = {'as': 'plaster', 'shade': (1.0, 1.0, 1.02), 'film': 'plaster', 'ph': 'painted_plaster_wall', 'tile': 2.0, 'rgb': (.62, .55, .42)}
if __name__ == '__main__':
    out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); k = building(); mat = scan_materials(os.environ.get('TEX', '/tmp/w5/phtex'), TABLE, grey='grey' in sys.argv); root, made = k.build(mat); root.name = 'house'
    f = Furnish(os.environ.get('PH', '/tmp/w5/ph'), '', root, k); f.put(f.lathe('jug', [(.001, .004), (.05, 0), (.075, .05), (.08, .10), (.055, .17), (.05, .20), (.06, .225), (.05, .22), (.001, .12)], [mat('plate')], 20), (-2.75, .30, LOW[0][2] + .02), 30, 'ground', 90)
    tri = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in made.items()}; by = {}
    for n, fs in k.q.items():
        for vs, m, *_ in fs: by[m] = by.get(m, 0) + len(vs) - 2
    print('TRIS', sum(tri.values()), tri, by); sc = bpy.context.scene; sc['tw_sun'] = json.dumps(SUN); sc['tw_lamps'] = json.dumps([[-.05, 1.05, F0 + 1.12, 9, .08], [DX + .3, 1.6, 2.6, 5, .1], [2.6, 3.2, F1 + 1.3, 3, .1]]); sc['tw_movers'] = '{}'; sc['tw_sunmap'] = 1
    # the neighbours, the pavement, the road and the houses across the street
    sc['tw_blocks'] = json.dumps([[-60, 60, -60, -1.55, -.4, 0, .24, .21, .18], [-60, 60, -1.55, 0, -.4, .12, .30, .27, .24], [3.82, 12.4, -.16, 9, 0, 9.55, .5, .38, .24], [-13, -3.82, -.11, 9, 0, 9.5, .42, .30, .22], [-60, 60, 4.7, 40, -.5, 0, .2, .19, .15], [-30, 3.0, -22, -13.24, 0, 8.6, .42, .33, .24], [7.8, 30, -22, -13.24, 0, 9.2, .40, .28, .2]])
    bpy.ops.wm.save_as_mainfile(filepath=out)
