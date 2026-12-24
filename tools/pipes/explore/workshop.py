"""The brothers' workshop on the back lane: one tall room, cart doors, two benches, a cart half built, two hooks and one good coat.

  python workshop.py OUT.(blend|glb) [grey] [bare]
Blender metres: x -5..5 along the lane, y 0 (lane front) .. 7, z up, 0 = the lane's stones. Moving or story parts are nodes of their own:
door_cart_l, door_cart_r, coat_one (day 1 to 3, on the left hook), coat_both (from day 4, over both hooks), sign (hangs from day 4).
"""
import json, math, os, random, sys
import bpy
import bmesh
from mathutils import Matrix, Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bakery import TABLE as BT, leaf, sash
from furnish import Furnish
from shell import Kit, scan_materials

F = .06                                   # floor, a hand above the lane
X, D, E = 5.0, 7.0, .3                    # half width, depth, wall
XI, YB = X - E, D - E
EV, RZ = 3.3, 5.7                         # eaves and ridge; the ridge runs along the lane
CD = (.9, 3.3, F, F + 2.62)               # cart doors
W1, W2 = (-4.3, -2.7, 1.12, 2.5), (-2.0, -.4, 1.12, 2.5)
SKY = (-2.4, -.6)                         # glass in the back slope, x from to
TABLE = {**BT, 'beam': dict(ph='oak_veneer_01', turn=1, tile=1.3, rgb=(.42, .31, .2), tint=(.92, .84, .76)), 'beam2': dict(ph='oak_veneer_01', turn=1, tile=1.3, rgb=(.34, .24, .15), tint=(.66, .56, .47)), 'steel': dict(rgb=(.30, .30, .29), rough=.4), 'stone': {**BT['stone'], 'mute': .5, 'tint': (.72, .72, .70)}, 'brick': dict(ph='brick_wall_08', rgb=(.36, .24, .18), tint=(1.35, 1.02, .82)), 'limewash': {**BT['limewash'], 'tint': (1.55, 1.5, 1.4)}, 'earth': dict(ph='wood_planks', rgb=(.3, .22, .15), mute=.4, tint=(1.0, .96, .88)),
         'coat': dict(ph='poly_wool_herringbone', rgb=(.1, .11, .13), tint=(.46, .49, .56)), 'cast': dict(ph='rust_coarse_01', rgb=(.05, .045, .042), mute=.75, tint=(.42, .39, .37)), 'pencil': dict(rgb=(.13, .115, .10), rough=.8), 'raw': dict(ph='wood_planks', rgb=(.5, .36, .22), mute=.4, tint=(1.75, 1.65, 1.45)), 'leather': dict(rgb=(.20, .105, .05), rough=.6), 'enamel': dict(rgb=(.55, .57, .55), rough=.28)}
slope = lambda y: EV + (RZ - EV) * (y / (D / 2) if y < D / 2 else (D - y) / (D / 2))


def shell(k):
    I, O = 'in_ground', 'outside'
    k.wall(O, 'x', 0, .15, -X, X, -.2, EV, 'brick', None, [CD, W1, W2], 'brick'); k.wall(I, 'x', .15, E, -XI, XI, F, slope(E), None, 'limewash', [CD, W1, W2], 'limewash')
    k.wall(O, 'x', D - .15, D, -X, X, -.2, EV, None, 'brick'); k.wall(I, 'x', YB, D - .15, -XI, XI, F, slope(YB), 'limewash', None)
    for s in (-1, 1):   # gables
        for n, x, y0, y1, m, face in ((O, s * X, 0, D, 'brick', s), (I, s * XI, E, YB, 'limewash', -s)):
            z0 = -.2 if n == O else F; g = [(x, y0, z0), (x, y1, z0), (x, y1, slope(y1)), (x, D / 2, RZ), (x, y0, slope(y0))]; k.face(n, g if face > 0 else g[::-1], m)
    k.slab(I, -XI, XI, E, YB, F, 'earth', grain='x'); k.slab(I, *CD[:2], 0, E, F, 'stone'); k.box(O, CD[0] - .1, CD[1] + .1, -.45, 0, -.2, F - .001, 'stone', skip='-z +y')
    # roof: slates outside, boards inside, a strip of glass to the back
    o = .22; L = math.hypot(D / 2 + o, (RZ - EV) * (1 + o / (D / 2))); dz = (RZ - EV) / (D / 2) * o; T = .10
    def slab_(xa, xb, y, sgn, ta=0., tb=1.):
        P = lambda x, t, d: (x, y + (D / 2 - y) * t, EV - dz + (RZ - EV + dz) * t + d); q = [P(xa, ta, 0), P(xb, ta, 0), P(xb, tb, 0), P(xa, tb, 0)]; u = [P(xa, ta, T), P(xb, ta, T), P(xb, tb, T), P(xa, tb, T)]; uv = [(xa, ta * L), (xb, ta * L), (xb, tb * L), (xa, tb * L)]
        k.face(O, u[::sgn], 'tiles', uv[::sgn]); k.face(I, q[::-sgn], 'pine', uv[::-sgn]); return q, u
    x0, x1 = -X - .12, X + .12; ends = [slab_(x0, x1, -o, 1)]; g0, g1 = .28, .72
    for a, b, ta, tb in ((x0, SKY[0], 0, 1), (SKY[1], x1, 0, 1), (SKY[0], SKY[1], 0, g0), (SKY[0], SKY[1], g1, 1)): slab_(a, b, D + o, -1, ta, tb)
    P = lambda x, t, d: (x, D + o + (D / 2 - D - o) * t, EV - dz + (RZ - EV + dz) * t + d)
    for x in (SKY[0], (SKY[0] * 2 + SKY[1]) / 3, (SKY[0] + 2 * SKY[1]) / 3, SKY[1]): _bar(k, O, P(x, g0 - .01, .06), P(x, g1 + .01, .06), .045, .1, 'paint')
    for t in (g0, g1): _bar(k, O, P(SKY[0], t, .06), P(SKY[1], t, .06), .06, .12, 'paint')
    k.face('glass_outside', [P(SKY[0], g0, .08), P(SKY[0], g1, .08), P(SKY[1], g1, .08), P(SKY[1], g0, .08)], 'glass')
    for y, s in ((-o, 1), (D + o, -1)):   # eaves board, gutter, barge boards
        k.box(O, x0, x1, *sorted((y, y - s * .03)), EV - dz - .03, EV - dz + T, 'paint', grain='x'); k.box(O, x0, x1, *sorted((y - s * .03, y - s * .13)), EV - dz - .02, EV - dz + .07, 'iron')
        for x, e in ((x0, -1), (x1, 1)): A = (x, y, EV - dz); B = (x, D / 2, RZ); vs = [A, B, (x, B[1], B[2] + T), (x, A[1], A[2] + T)]; k.face(O, vs if (s > 0) == (e > 0) else vs[::-1], 'paint', [(0, 0), (L, 0), (L, T), (0, T)])
    k.box(O, x0, x1, D / 2 - .09, D / 2 + .09, RZ + .05, RZ + .15, 'tiles', grain='x')
    # trusses: tie beam, king post, struts; purlins carry the boards
    for x in (-2.95, -.1, 2.75):
        k.box(I, x - .08, x + .08, E, YB, EV - .12, EV + .08, 'oak', skip='-y +y', grain='y'); k.box(I, x - .06, x + .06, D / 2 - .07, D / 2 + .07, EV + .08, RZ - .1, 'oak', skip='-z', grain='z')
        for s in (-1, 1): _bar(k, I, (x, D / 2 + s * (D / 2 - .35), EV + .02), (x, D / 2, RZ - .14), .12, .15, 'oak'); _bar(k, I, (x, D / 2 + s * .05, EV + .3), (x, D / 2 + s * 1.55, slope(D / 2 + 1.55) - .12), .08, .1, 'oak')
    for y in (1.75, D - 1.75): k.box(I, -XI, XI, y - .06, y + .06, slope(y) - .17, slope(y) - .03, 'oak', skip='-x +x', grain='x')
    # windows, cart doors, sills
    for w in (W1, W2): sash(k, O, 'x', .15, *w, 'paint', (3, 2)); k.box(O, w[0] - .1, w[1] + .1, -.06, .1, w[2] - .09, w[2] + .005, 'stone'); k.box(O, w[0] - .12, w[1] + .12, -.015, .02, w[3], w[3] + .22, 'stone', skip='+y'); k.box(I, w[0] - .05, w[1] + .05, .2, E + .05, w[2] - .03, w[2] + .012, 'pine', grain='x')
    k.box(O, CD[0] - .15, CD[1] + .15, -.02, .02, CD[3], CD[3] + .26, 'oak', skip='+y', grain='x')
    for a, b in ((CD[0] - .13, CD[0] + .006), (CD[1] - .006, CD[1] + .13)): k.box(I, a, b, .2, E + .03, F, CD[3] + .13, 'cream', grain='z')
    k.box(I, CD[0] + .006, CD[1] - .006, .2, E + .03, CD[3] - .006, CD[3] + .13, 'cream', grain='x')
    w = (CD[1] - CD[0]) / 2
    for nm, x, s in (('door_cart_l', CD[0], 1), ('door_cart_r', CD[1], -1)): leaf(k, nm, (x, .17, F), w - .003, 2.6, dict(rooms=['lane', 'workshop'], what='cart door'), 'paint', s, -s)


def _bar(k, n, a, b, w, h, mat):
    """a beam between two points, w across, h high"""
    a, b = Vector(a), Vector(b); d = (b - a); L = d.length; d.normalize(); s = d.cross(Vector((0, 0, 1))).normalized(); t = s.cross(d); R = lambda p, i, j: p + s * (i * w / 2) + t * (j * h / 2); c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; o = (a.x * 3 + a.y) % 1
    for i in range(4): p, q = c[i], c[(i + 1) % 4]; vs = [R(a, *p), R(b, *p), R(b, *q), R(a, *q)]; k.face(n, vs, mat, [(o, 0), (o + L, 0), (o + L, .12), (o, .12)])
    k.face(n, [R(a, *p) for p in c][::-1], mat, [(0, 0), (w, 0), (w, h), (0, h)]); k.face(n, [R(b, *p) for p in c], mat, [(0, 0), (w, 0), (w, h), (0, h)])


def bench(k, x0, x1, y0, y1, side):
    """a joiner's bench: thick top, stout legs, a shelf, a wooden vice at one end; `side` -1: you stand on the +y side"""
    n = 'in_ground'; h = F + .86
    for i in range(3): a = (y1 - y0) / 3; k.box(n, x0, x1, y0 + i * a + .002, y0 + (i + 1) * a - .002, h - .08, h, 'beam', grain='x')
    for x in (x0 + .12, x1 - .22):
        for y in (y0 + .05, y1 - .15): k.box(n, x, x + .1, y, y + .1, F, h - .08, 'beam2', skip='-z +z', grain='z')
        k.box(n, x + .02, x + .08, y0 + .15, y1 - .15, F + .16, F + .26, 'beam2', grain='y'); k.box(n, x + .02, x + .08, y0 + .15, y1 - .15, h - .2, h - .08, 'beam2', grain='y')
    k.box(n, x0 + .14, x1 - .14, y0 + .08, y1 - .08, F + .26, F + .285, 'beam2', grain='x'); y = y1 if side < 0 else y0; s = 1 if side < 0 else -1
    k.box(n, x0 + .25, x0 + .5, *sorted((y + s * .05, y + s * .11)), h - .36, h, 'beam', grain='z'); k.cyl(n, (x0 + .375, y, h - .15), (x0 + .375, y + s * .2, h - .15), .02, 'beam2', 8); k.cyl(n, (x0 + .22, y + s * .19, h - .15), (x0 + .53, y + s * .19, h - .15), .011, 'beam2', 6)
    k.box(n, x0, x1, *sorted((y, y + s * .035)), h - .2, h, 'beam', grain='x'); return h


def fittings(k):
    n = 'in_ground'; bench(k, -4.35, -2.35, .42, 1.08, -1); bench(k, -3.9, -1.9, YB - .72, YB - .06, 1)
    # tool board over Tam's bench, a shelf over it, one by the door
    k.box(n, -3.95, -1.85, YB - .025, YB, 1.35, 2.25, 'pine', skip='+y', grain='x'); k.box(n, -4.0, -1.8, YB - .26, YB, 2.36, 2.39, 'beam', grain='x'); k.box(n, .1, 2.2, YB - .3, YB, 1.55, 1.58, 'beam', grain='x')
    for x in (-3.9, -1.95, .25, 2.05): z = 2.36 if x < 0 else 1.55; k.box(n, x, x + .04, YB - .22, YB, z - .2, z, 'pine', grain='z')
    # two hooks beside the door, one board; the pencil marks on the door post: always the same height, two by two
    k.box(n, 3.62, 4.5, E, E + .025, 1.72, 1.86, 'beam', skip='-y', grain='x')
    for x in (3.84, 4.28): k.cyl(n, (x, E + .02, 1.8), (x, E + .1, 1.78), .008, 'iron', 6); k.cyl(n, (x, E + .1, 1.775), (x, E + .115, 1.82), .008, 'iron', 6)
    px, py = CD[1] + .02, E + .0312
    for i, h in enumerate((.92, 1.02, 1.11, 1.19, 1.28, 1.36, 1.45, 1.55, 1.64, 1.70, 1.74, 1.75)):
        w_ = .034 + .008 * ((i * 7) % 5) / 5; d_ = .0005 * ((i * 3) % 4 - 1.5)
        for a in (px, px + .05): k.face(n, [(a + w_, py, F + h + d_), (a, py, F + h), (a, py, F + h + .0024), (a + w_, py, F + h + d_ + .0014)], 'pencil')
    # a stove pipe up through the roof, over the stove's collar
    PX = 4.08 - .13 * math.cos(math.radians(200)); PY = 6.0 - .13 * math.sin(math.radians(200))
    k.cyl(n, (PX, PY, 1.12), (PX, PY, slope(PY) + .02), .06, 'cast', 20, caps=False); [k.cyl(n, (PX, PY, z), (PX, PY, z + .03), .0645, 'cast', 20) for z in (1.75, 2.55)]; k.cyl('outside', (PX, PY, slope(PY)), (PX, PY, RZ + .35), .07, 'cast', 16); k.box(n, 3.4, 4.5, 5.5, 6.55, F, F + .05, 'stone', skip='-z')
    # the cart they are building: a frame on two trestles
    for y in (3.35, 5.05):
        for x in (1.35, 2.75):
            for s in (-1, 1): _bar(k, n, (x + s * .06, y - .22, F), (x + s * .06, y, F + .62), .05, .06, 'beam2'); _bar(k, n, (x + s * .06, y + .22, F), (x + s * .06, y, F + .62), .05, .06, 'beam2')
        k.box(n, 1.2, 2.9, y - .05, y + .05, F + .6, F + .7, 'beam2', grain='x')
    z = F + .7
    for x in (1.5, 2.5): k.box(n, x, x + .09, 2.55, 6.0, z, z + .12, 'beam', grain='y')
    for y in (2.75, 3.45, 4.15, 4.85, 5.55): k.box(n, 1.42, 2.67, y, y + .07, z + .02, z + .1, 'beam', grain='x')
    for i in range(4): k.box(n, 1.44 + i * .2, 1.44 + i * .2 + .19, 3.4, 5.9 - (i % 3) * .02, z + .12, z + .145, 'beam', grain='y')
    k.cyl(n, (-.06, D / 2 + .13, EV - .23), (-.06, D / 2 + .13, EV - .115), .005, 'iron', 6)   # the lantern's hook
    # timber: laid over the tie beams, and leaning in the corner
    r = random.Random(8)
    for i in range(9): x0 = -2.9 + r.uniform(-.5, .2); k.box(n, x0, x0 + r.uniform(3.2, 3.9), 4.4 + i * .19, 4.4 + i * .19 + .17, EV + .08, EV + .115 + .01 * (i % 2), 'pine' if i % 3 else 'beam', grain='x')
    for i in range(5): y = 4.2 + i * .2; _bar(k, n, (4.32 - i % 2 * .05, y, F), (4.63, y + r.uniform(-.05, .05), 2.75 + r.uniform(-.3, .3)), .16, .03, 'beam' if i % 2 else 'pine')


def sign(k):
    """both names on it; it hangs from an iron arm over the lane"""
    n = 'sign'; x = .35; k.node(n, (x, -.42, 2.92), dict(use='look', joint='hinge', axis=[0, 0, 1], closed_deg=0, open_deg=6, day_from=4, what='the sign with both names'))
    k.box(n, x - .015, x + .015, -.98, 0, 2.94, 2.97, 'iron'); k.box(n, x - .02, x + .02, -.9, -.12, 2.28, 2.82, 'paint', grain='y')
    k.box(n, x - .035, x + .035, -.012, 0, 2.62, 3.03, 'iron'); _bar(k, n, (x, -.005, 2.68), (x, -.34, 2.945), .014, .014, 'iron')
    for y in (-.8, -.22): k.cyl(n, (x, y, 2.82), (x, y, 2.94), .006, 'iron', 5)


def wheel(f, wood, iron, r=.55):
    """a cart wheel lying flat, 12 spokes"""
    k = 'wheel'
    if k in f.src: return f.src[k]
    R = [([(0, 0, .0), (0, 0, .05), (0, 0, .15), (0, 0, .2)], .085, 0), ([(0, 0, -.005), (0, 0, .205)], .03, 1)]
    for i in range(12): a = math.tau * i / 12; c, s = math.cos(a), math.sin(a); R.append(([(c * .07, s * .07, .1), (c * (r - .06), s * (r - .06), .1)], .02, 0))
    me = f.tubes('wheel_a', R, [wood, iron], 8); V = [v.co[:] for v in me.vertices]; Fc = [tuple(p.vertices) for p in me.polygons]; mi = [p.material_index for p in me.polygons]; n = 48
    for r0, r1, z0, z1, m in ((r - .085, r, .065, .135, 0), (r, r + .012, .06, .14, 1)):
        b = len(V)
        for i in range(n): a = math.tau * i / n; V += [(math.cos(a) * q, math.sin(a) * q, z) for q, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))]
        for i in range(n):
            j = (i + 1) % n
            for e in range(4): h = (e + 1) % 4; Fc.append((b + i * 4 + e, b + j * 4 + e, b + j * 4 + h, b + i * 4 + h)); mi.append(m)
    t = wood.get('tile', 1); me = f._mesh(k, V, Fc, [wood, iron], mi, uvs=lambda c, nn: (math.hypot(c.x, c.y) / t, (math.atan2(c.y, c.x) * .4 + c.z) / t)); me.polygons.foreach_set('use_smooth', [False] * len(me.polygons)); me.set_sharp_from_angle(angle=.6); return me


def coat(f, name, mat, hooks, at, lining):
    """a long coat hanging: one hook, or its shoulders spread over two"""
    V = []; Fc = []; nu, nv = 72, 60; spread = .0 if hooks == 1 else .44; H = 1.12; off = Vector((hooks * 5, 1, 2)); t = mat.get('tile', .3)
    for j in range(nv + 1):
        v = j / nv; top = max(0, 1 - v / .16)
        for i in range(nu):
            a = math.tau * i / nu; w = (.055 + .16 * min(1, v / .16) ** .6 + .055 * v) if hooks == 1 else (.25 + .05 * v); d = (.045 + .055 * min(1, v / .2) + .02 * v) if hooks == 1 else (.035 + .06 * min(1, v / .2) + .02 * v)
            fold = (.013 + .020 * v) * min(1, v / .12) * (math.sin(a * 7 + 1.7 * noise.noise(Vector((math.cos(a), math.sin(a), v * 1.6)) + off) * 2.2) + .5 * math.sin(a * 13 + v * 2)); n_ = noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, v * 5)) + off) * .014
            x = math.cos(a) * (w + fold + n_); y = math.sin(a) * (d + fold * .7 + n_); sag = 0 if hooks == 1 else .10 * max(0, 1 - v / .3) * (1 - min(1, abs(x) / .24) ** 2)
            V.append((x, max(-.075, y) + .085, -v * H - sag - (.03 * (x / .22) ** 2 if hooks == 1 else 0) * (1 - v) + .012 * noise.noise(Vector((a, 3, 7))) * v))
    for j in range(nv):
        for i in range(nu): b = (i + 1) % nu; Fc.append((j * nu + i, (j + 1) * nu + i, (j + 1) * nu + b, j * nu + b))
    mi = [0] * len(Fc)
    caps = []
    def tube(P, r0, r1, m, n=20, seed=0):
        b = len(V); P = [Vector(p) for p in P]; s = None; q = len(P)
        for i, p in enumerate(P):
            a = (P[min(i + 1, q - 1)] - P[max(i - 1, 0)]).normalized(); s = (a.orthogonal() if s is None else s - a * s.dot(a)).normalized(); u = a.cross(s); r = r0 + (r1 - r0) * i / (q - 1)
            for g in range(n): c = math.tau * g / n; w = r * (1 + .16 * noise.noise(Vector((math.cos(c) * 1.4, math.sin(c) * 1.4, i * .55 + seed)))); V.append(tuple(p + s * math.cos(c) * w + u * math.sin(c) * w * .72))
        for i in range(q - 1):
            for g in range(n): h = (g + 1) % n; Fc.append((b + i * n + g, b + i * n + h, b + (i + 1) * n + h, b + (i + 1) * n + g)); mi.append(m)
        caps.extend(([b + g for g in range(n)][::-1], [b + (q - 1) * n + g for g in range(n)]))
    sx = .15 if hooks == 1 else .25
    for s in (-1, 1): tube([(s * (.014 + sx * (.75 + .35 * min(1, u * 4)) + .015 * math.sin(u * 5 + s)), .10 + .035 * math.sin(u * 3), -.10 - u * .66) for u in [i / 16 for i in range(17)]], .078, .058, 0, seed=s * 3)
    cw = .085 if hooks == 1 else .2   # the turned-down collar
    tube([(cw * math.sin(a), .085 + .05 * math.cos(a) * (1 if hooks == 1 else .6), -.02 - .05 * (1 - math.cos(a)) - (0 if hooks == 1 else .06 * math.cos(a) ** 2)) for a in [math.radians(-150 + 300 * i / 18) for i in range(19)]], .026, .026, 0, 12, 9)
    for r in caps: Fc.append(tuple(r)); mi.append(0)
    Fc.append(tuple(range(nu))[::-1]); mi.append(0); Fc.append(tuple(nv * nu + i for i in range(nu))); mi.append(0)
    raw_ = bpy.data.meshes.new(name + '_raw'); raw_.from_pydata(V, [], Fc); bm = bmesh.new(); bm.from_mesh(raw_); bmesh.ops.triangulate(bm, faces=bm.faces)
    # body, sleeves and collar melt into one skin, so nothing gapes where they meet
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(raw_); bm.free(); o = bpy.data.objects.new('coat_tmp', raw_); bpy.context.collection.objects.link(o)
    m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .0065; m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 9; bpy.context.view_layer.update()
    w = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); V = []; no = [v.normal.copy() for v in w.vertices]
    for v, n_ in zip(w.vertices, no):      # the front edge laps over, the lapels lie on top
        x, y, z = v.co; d = 0
        if n_.y > .35 and y > .10:
            if .012 < x < .10 and abs(x) < cw + .1 and z < -.12: d += .005 * min(1, (x - .012) / .004)
            q = (-.05 - z) / .27; lap = .02 + .10 * (1 - q) if 0 < q < 1 else 0       # lapels: wide at the collar, gone at the top button
            if .008 < abs(x) < lap: d += .008
        if n_.z < -.8: z += .014                                               # cuffs and hem are hollow
        V.append((x + n_.x * d, y + n_.y * d, z + n_.z * d))
    Fc = [tuple(p.vertices) for p in w.polygons]; mi = [1 if p.normal.z < -.8 else 0 for p in w.polygons]; front = lambda z: max((q[1] for q in V if abs(q[0] - .045) < .012 and abs(q[2] - z) < .012), default=.2)
    for i in range(4):   # buttons
        z = -.34 - i * .16; b = len(V); y = front(z) + .003
        for q, dy in ((.0145, -.004), (.0145, .001), (.011, .003), (.009, .0012)): V += [(.045 + q * math.cos(math.tau * g / 12), y + dy, z + q * math.sin(math.tau * g / 12)) for g in range(12)]
        for q in range(3): Fc += [(b + q * 12 + g, b + q * 12 + (g + 1) % 12, b + q * 12 + 12 + (g + 1) % 12, b + q * 12 + 12 + g)[::-1] for g in range(12)]; mi += [1] * 12
        Fc.append(tuple(range(b + 36, b + 48))[::-1]); mi.append(1)
    me = f._mesh(name, V, Fc, [mat, lining], mi, uvs=lambda c, n: ((c.x + (c.y if abs(n.x) > .6 else 0)) / t, c.z / t)); return f.put(me, at, 0, 'ground', 6400, name=name)


def lathe(f, k, prof, mats, n=28):
    if k in f.src: return f.src[k]
    V = [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z) for r, z in prof for i in range(n)]; Fc = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]
    return f._mesh(k, V, Fc, mats, uvs=lambda c, nn: (c.x, c.y + c.z))


def stove(f, m, iron, brass):
    """a cast-iron potbelly stove: four feet, ash pit, belly, hot plate with two lids and a collar for the pipe; its door looks along +x"""
    V = []; Fc = []; mi = []; n = 48
    def turn(prof, c=(0, 0), k=n, q=0):
        b = len(V); V.extend((c[0] + r * math.cos(math.tau * i / k), c[1] + r * math.sin(math.tau * i / k), z) for r, z in prof for i in range(k))
        for j in range(len(prof) - 1):
            for i in range(k): Fc.append((b + j * k + i, b + j * k + (i + 1) % k, b + (j + 1) * k + (i + 1) % k, b + (j + 1) * k + i)); mi.append(q)
    belly = lambda z: .150 + .062 * math.sin(math.pi * min(1, max(0, (z - .30) / .42))) ** .8
    turn([(.02, .115), (.19, .115), (.205, .122), (.205, .138), (.19, .146), (.165, .150), (.158, .165), (.158, .262), (.170, .270), (.176, .280), (.170, .292), (.156, .300)])
    body = [(belly(z), z) for z in [.300 + .42 * i / 22 for i in range(23)]]; k = 11; body[k:k + 1] = [(belly(.50) + .001, .497), (belly(.50) + .009, .502), (belly(.50) + .009, .516), (belly(.52) + .001, .521)]
    turn(body + [(.166, .728), (.170, .738), (.166, .748), (.150, .754)]); turn([(.150, .752), (.226, .756), (.236, .762), (.236, .776), (.228, .783), (.05, .784), (.001, .784)])
    for x, y in ((.075, -.105), (.075, .105)): turn([(.082, .784), (.082, .789), (.074, .7905), (.030, .7905), (.026, .786), (.001, .786)], (x, y), 32)
    turn([(.092, .784), (.092, .796), (.074, .804), (.0665, .81), (.0665, 1.06), (.001, 1.06)], (-.13, 0), 32)
    def patch(a0, a1, z0, z1, out, q=0, rad=belly, nz=10):      # a plate that follows the belly, with an edge
        g = 14; b = len(V)
        for lift in (0, out):
            for j in range(nz + 1):
                z = z0 + (z1 - z0) * j / nz
                for i in range(g + 1): a = math.radians(a0 + (a1 - a0) * i / g); r = rad(z) + lift; V.append((r * math.cos(a), r * math.sin(a), z))
        w = g + 1; o = b + (nz + 1) * w
        for j in range(nz):
            for i in range(g): Fc.append((o + j * w + i, o + j * w + i + 1, o + (j + 1) * w + i + 1, o + (j + 1) * w + i)); mi.append(q)
        ring = [i for i in range(w)] + [j * w + g for j in range(1, nz + 1)] + [nz * w + i for i in range(g - 1, -1, -1)] + [j * w for j in range(nz - 1, 0, -1)]
        for i, c in enumerate(ring): d = ring[(i + 1) % len(ring)]; Fc.append((b + c, b + d, o + d, o + c)); mi.append(q)
    patch(-36, 36, .355, .655, .010); patch(-31, 31, .372, .638, .018); patch(-24, 24, .395, .615, .013 + .010); drum = lambda z: .158; patch(-34, 34, .176, .252, .010, rad=drum, nz=3); patch(-12, 12, .200, .226, .016, 1, drum, 2)
    T = lambda r, a, z: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)
    runs = [([T(belly(z) + .016, 40, z - .022), T(belly(z) + .016, 40, z + .022)], .010, 0) for z in (.43, .58)] + [([T(belly(z) + .018, 41, z), T(belly(z) + .022, 30, z)], .007, 0) for z in (.43, .58)]
    runs += [([T(belly(.51) + .018, -28, .51), T(belly(.51) + .052, -30, .512)], .006, 0), ([T(belly(.51) + .050, -30, .512), T(belly(.51) + .055, -30, .490), T(belly(.51) + .060, -30, .455)], .009, 2), ([T(.165, 0, .214), T(.196, 0, .214)], .007, 0), ([T(.194, 0, .214), T(.214, 0, .214)], .012, 2)]
    runs += [([T(.15, a, .135), T(.185, a, .115), T(.205, a, .07), T(.20, a, .03), T(.225, a, .008), T(.245, a, .004)], .017, 0) for a in (45, 135, 225, 315)]
    t = f.tubes('stove_t', runs, [m, iron, brass], 9); b = len(V); V.extend(tuple(v.co) for v in t.vertices)
    for p in t.polygons: Fc.append(tuple(b + i for i in p.vertices)); mi.append(p.material_index)
    return f._mesh('potbelly_stove', V, Fc, [m, iron, brass], mi, uvs=lambda c, nn: (math.atan2(c.y, c.x) * .2 / .6, (c.z + (0 if abs(nn.z) < .7 else c.x)) / .6))


def cup(f, m):
    if 'cup' in f.src: return f.src['cup']
    me = lathe(f, 'cup_', [(.001, .0), (.036, 0), (.040, .006), (.041, .078), (.0425, .081), (.039, .079), (.037, .01), (.001, .008)], [m]); V = [v.co[:] for v in me.vertices]; Fc = [tuple(p.vertices) for p in me.polygons]
    h = f.tubes('cup_h', [([(.039 + .028 * math.sin(a), 0, .042 + .026 * math.cos(a)) for a in [math.radians(8 + 164 * i / 10) for i in range(11)]], .0045, 0)], [m], 6); b = len(V); V += [v.co[:] for v in h.vertices]; Fc += [tuple(b + i for i in p.vertices) for p in h.polygons]
    return f._mesh('cup', V, Fc, [m], uvs=lambda c, n: (c.x, c.z))


def chisels(f, wood, iron):
    R = []
    for i in range(6): x = -.25 + i * .1; q = .7 + .12 * (i % 3); R.append(([(x, 0, .30), (x, 0, .29), (x, 0, .2), (x, 0, .17)], .014, 0)); R.append(([(x, 0, .17), (x, 0, .17 - .2 * q)], .0065 + .001 * i, 1))
    R.append(([(-.32, .028, .16), (.32, .028, .16)], .018, 0)); return f.tubes('chisels', R, [wood, iron], 8)


def rope(f, m): return f.tubes('rope', [([((.17 + .012 * math.sin(a * 3.1)) * math.sin(a), .012 * math.sin(a * 1.7) + a * .0022, -(.21 + .015 * math.sin(a * 2.3)) * math.cos(a)) for a in [i * .3 for i in range(126)]], .009, 0)], [m], 5)


def spokes(f, m):
    r = random.Random(3); R = []
    for i in range(11): y = -.17 + (i % 6) * .068 + (.034 if i > 5 else 0); z = .022 + (.04 if i > 5 else 0); d = r.uniform(-.05, .05); R.append(([(-.3 + d, y, z), (-.1 + d, y, z), (.3 + d, y + r.uniform(-.02, .02), z)], .02, 0))
    return f.tubes('spokes', R, [m], 7)


def dress(f, mat):
    P = f.put; h = F + .86; r = random.Random(2); w = wheel(f, mat('raw'), mat('iron'))
    # Corin's bench by the window: everything in its place
    P('hand_plane_no4', (-3.55, .78, h), 8, tris=3600); P('wooden_hammer_01', (-2.75, .8, h + .02), 78, tris=400, tilt=(90, 0)); P('handsaw_wood', (-4.05, .72, h + .01), 4, tris=99999, tilt=(0, 90)); P('wooden_lantern_01', (-2.5, .58, h), 20, tris=1200, scale=.6)
    # Tam's bench at the back: everything at once
    P('handsaw_wood', (-3.2, 6.25, h + .01), 70, tris=99999, tilt=(0, 90)); P('wooden_bowl_01', (-2.1, 6.5, h), 0, tris=500, scale=.8); P('wooden_hammer_01', (-3.65, 6.4, h + .02), 20, tris=400, tilt=(90, 0)); P('wooden_spoon', (-2.75, 6.5, h), 20, tris=200)
    for i in range(3): P(lathe(f, 'ball', [(.036 * math.sin(math.pi * j / 14) + 1e-4, .036 - .036 * math.cos(math.pi * j / 14)) for j in range(15)], [mat('leather')], 22), (-2.1 + .045 * math.cos(i * 2.1), 6.5 + .045 * math.sin(i * 2.1), h + .035), 40 * i, tris=170)
    # hung on the board, stood on the shelves
    P('wooden_axe_02', (-3.62, YB - .085, 1.42), 0, tris=600, scale=.9); P('handsaw_wood', (-2.15, YB - .06, 1.5), 0, tris=99999, tilt=(90, 0)); P(chisels(f, mat('raw'), mat('steel')), (-3.0, YB - .05, 1.62), 0, tris=600); P(rope(f, mat('hessian')), (4.66, 3.6, 1.75), 90, tris=700); P(spokes(f, mat('raw')), (-1.45, 5.35, F), 20, tris=1000); P('hand_plane_no4', (-2.4, YB - .13, 2.39), 90, tris=3600, scale=.9); P('wooden_bucket_01', (.55, YB - .16, 1.58), 0, tris=900, scale=.55); P('wooden_crate_02', (1.6, YB - .16, 1.58), 90, tris=700, scale=.4); P('ceramic_pot', (1.08, YB - .16, 1.58), 0, tris=600, scale=.42)
    # two stools, two cups, one crate between them, by the stove
    P(stove(f, mat('cast'), mat('iron'), mat('brass')), (4.08, 6.0, F + .05), 200, tris=99999)
    P('wooden_stool_01', (3.0, 6.32, F), 10, tris=3200); P('wooden_stool_01', (3.42, 5.12, F), 80, tris=3200)
    P('wooden_crate_01', (2.98, 5.72, F), 95, tris=800, scale=.8); c = cup(f, mat('enamel')); P(c, (2.92, 5.62, F + .285), 30, tris=1000); P(c, (3.03, 5.84, F + .285), 160, tris=1000)
    # wheels: one leaning, two stacked, one waiting for its tyre
    P(w, (4.52, 2.55, F + .56), 90, tris=1900, tilt=(80, 0)); P(w, (4.42, 1.95, F + .555), 90, tris=1900, tilt=(74, 0)); P(w, (.35, 5.3, F), 0, tris=1900); P(w, (.38, 5.27, F + .2), 14, tris=1900)
    P('wooden_ladder', (-4.25, 4.2, F), 90, tris=900, scale=1.15); P(f.broom(mat('beam2'), mat('straw'), mat('iron')), (.72, E + .16, F), 0, tris=600, tilt=(5, 0)); P('wooden_bucket_02', (-1.3, 6.2, F), 0, tris=900, scale=.8)
    P('wooden_crate_01', (-4.2, 2.3, F), 92, tris=800); P('wooden_crate_01', (-4.22, 2.32, F + .33), 85, tris=800, scale=.9); P('Lantern_01', (-.06, D / 2 + .13, EV - .535), 0, tris=1500, scale=1.1)
    # the coat, both ways
    coat(f, 'coat_one', mat('coat'), 1, (3.84, E + .03, 1.80), mat('iron')); coat(f, 'coat_both', mat('coat'), 2, (4.06, E + .03 + 1.1, 1.80), mat('iron'))   # lit a step out from the wall, see `shift`
    # curls of shaved wood under the planes
    for q in range(18):
        a = r.uniform(0, 6.28); R = r.uniform(.007, .014); n = r.randrange(9, 16); wd = r.uniform(.012, .022); V = [((R + i * .0012) * math.cos(i * .55), j * wd + i * .002, R + (R + i * .0012) * math.sin(i * .55)) for i in range(n) for j in (0, 1)]; kk = f'curl_{q % 5}'
        if kk not in f.src: f._mesh(kk, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], [mat('raw')], uvs=lambda c, nn: (c.x * 3, c.y * 3))
        side = q % 2; P(f.src[kk], ((-3.5 if side else -2.9) + r.gauss(0, .42), (1.45 if side else 5.75) + r.gauss(0, .17), F), math.degrees(a), tris=30)


def colliders(k):
    B = k.col; R = 'workshop'
    for a, b in ((-X, CD[0]), (CD[1], X)): B(R, a, b, 0, E, -.2, EV)
    B(R, CD[0], CD[1], 0, E, CD[3], EV); B(R, -X, X, YB, D, -.2, EV)
    for s in (-1, 1): B(R, *sorted((s * XI, s * X)), E, YB, -.2, RZ)
    B(R, -XI, XI, 0, YB, F - .2, F); k.ramp(R, CD[0] - .1, CD[1] + .1, -.6, -.02, 0, F, .2); k.ramp(R, -X, X, 0, EV, D / 2, RZ, .1); k.ramp(R, -X, X, D, EV, D / 2, RZ, .1)
    for b in ((-4.35, -2.35, .42, 1.2, .86), (-3.9, -1.9, YB - .84, YB, .86), (1.2, 2.9, 2.55, 5.95, .85), (3.4, XI, 5.5, 6.55, 1.2), (2.68, 3.2, 5.3, 6.1, .3), (2.8, 3.2, 6.12, 6.5, .45), (3.22, 3.62, 4.92, 5.32, .45), (4.2, XI, 1.4, 3.1, 1.1), (-.2, .92, 4.75, 5.85, .4), (4.25, XI, 4.1, 5.1, 2.5), (-XI, -3.75, 1.85, 2.8, .65), (-XI, -3.8, 3.5, 4.9, 1.4), (-1.6, -1.0, 5.9, 6.5, .3)): B(R, *b[:4], F, F + b[4])


def uses(k):
    U = k.use; w = (CD[0] + CD[1]) / 2
    U('use_cart_doors', (w, .17, F + 1.05), (w, -.8, 0), (w, .2, 1.05), ['open'], node=['door_cart_l', 'door_cart_r']); U('use_bench_corin', (-3.35, .8, F + .86), (-3.35, 1.62, F), (-3.35, .7, F + .85), ['make', 'look', 'take']); U('use_bench_tam', (-2.9, 6.3, F + .86), (-2.9, 5.48, F), (-2.9, 6.4, F + .85), ['make', 'look', 'take'])
    U('use_coat', (4.06, .5, 1.5), (4.0, 1.15, F), (4.06, .3, 1.4), ['look', 'take'], node=['coat_one', 'coat_both']); U('use_marks', (CD[1] + .06, E + .03, F + 1.4), (3.1, 1.0, F), (CD[1] + .06, .3, F + 1.4), ['look']); U('use_balls', (-2.1, 6.5, F + .92), (-1.65, 5.6, F), (-2.1, 6.5, F + .9), ['take'])
    U('use_cups', (2.98, 5.72, F + .3), (2.45, 6.4, F), (2.98, 5.72, F + .3), ['look', 'drink']); U('use_stool', (3.42, 5.12, F + .45), (3.42, 4.55, F), (3.42, 6, F + .5), ['sit']); U('use_sign', (.35, -.42, 2.5), (.35, -1.9, 0), (.35, -.4, 2.5), ['look'], node='sign')


def building():
    k = Kit(); shell(k); fittings(k); sign(k); colliders(k); uses(k); return k


if __name__ == '__main__':
    out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); k = building(); mat = scan_materials(os.environ.get('TEX', '/tmp/w5/phtex'), TABLE, grey='grey' in sys.argv); root, made = k.build(mat); root.name = 'workshop'
    if 'bare' not in sys.argv:
        f = Furnish(os.environ.get('PH', '/tmp/w5/ph'), os.environ.get('SACKS', ''), root, k); dress(f, mat); print('THINGS', f.n, 'phone triangles', sum(o.get('tw_tris', 0) for o in bpy.data.objects))
        for o in list(bpy.data.objects):
            if o.name.startswith('coat_'): o.name = o.name[:-4]; o['tw_part'] = 1; o['tw'] = json.dumps(dict(use='look', day_from=1 if 'one' in o.name else 4, day_to=3 if 'one' in o.name else 99, **({} if 'one' in o.name else dict(shift=[0, -1.1, 0]))))
        for s, a, x in ((1, 90, .372), (-1, -90, .328)): f.letters('CORIN\n& TAM', (x, -.51, 2.55), .19, mat('gilt'), 'ground').rotation_euler = (math.radians(90), 0, math.radians(a))
    tri = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in made.items()}; print('TRIS', sum(v for n, v in tri.items() if not n.startswith('col_')), tri); sc = bpy.context.scene
    sc['tw_lamps'] = json.dumps([[-.06, D / 2 + .13, EV - .36, 16, .07], [3.72, 5.75, F + .5, 4, .22]]); sc['tw_movers'] = json.dumps(dict(door_cart_l='ground', door_cart_r='ground', sign='outside'))
    sc['tw_blocks'] = json.dumps([[-60, 60, -60, 0, -.4, -.02, .24, .21, .18], [-60, 60, 0, 60, -.5, -.06, .24, .21, .18], [-11, -5.02, -.3, .04, 0, 2.1, .34, .27, .22], [5.05, 16, 0, 8, 0, 6.0, .36, .31, .26], [-30, -2, -13, -4.4, 0, 6, .32, .28, .23], [5, 30, -13, -4.4, 0, 6, .32, .28, .23], [-2, 5, -14, -5, 0, 6, .4, .37, .32]])
    if out.endswith('.glb'): bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_yup=True)
    else: bpy.ops.wm.save_as_mainfile(filepath=out)
