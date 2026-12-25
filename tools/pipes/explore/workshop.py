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
OUT_TINT = (1.06, .945, 1.01)
DUST = (178, 142, 98)                     # sawdust, not flour
ONE_SIDE = [('ground', (-3.05, -2.67, 5.80, 6.05, F + .52, F + .883), (0, .75, -.66))]          # the cloth over Tam's bench
GAIN = 1.25                               # one big room with small windows: its light a step up
DUST_SOFT = (.8, .45, .62)               # how sharp its edge is, how thick it lies, how far it reaches
BORROW = {'pencil': ('cream', 'card')}              # strokes thinner than a dot of the light picture take the light of the wood under them
TABLE = {**BT, 'beam': dict(film='wood', ph='dark_wood', rgb=(.42, .31, .2), mute=.85, soft=.6, tint=(4.9, 4.15, 2.75), cap=(1.55, .60)), 'beam2': dict(film='wood', ph='dark_wood', rgb=(.34, .24, .15), mute=.88, soft=.6, tint=(3.1, 2.5, 1.78)), 'raw': dict(ph='dark_wood', rgb=(.5, .36, .22), mute=.85, tint=(5.6, 4.8, 3.2)),
         'stone': {**BT['stone'], 'tint': (.66, .65, .63)}, 'brick': dict(film='brick', relief=.012, ph='brick_wall_08', rgb=(.36, .24, .18), mute=.25, tint=(1.85, 1.46, 1.20)), 'earth': dict(film='wood', ph='wood_planks', rgb=(.3, .22, .15), mute=.45, tint=(1.32, 1.20, 1.02)),
         'coat': dict(ph='poly_wool_herringbone', rgb=(.1, .11, .13), tint=(.50, .53, .60)), 'cast': dict(film='metal', ph='rust_coarse_01', rgb=(.05, .045, .042), mute=.75, tint=(.42, .39, .37)), 'pencil': dict(rgb=(.17, .155, .14), rough=.8), 'leather': dict(rgb=(.20, .105, .05), rough=.6), 'grit': dict(film='slab', ph='concrete_floor_worn_001', tile=1.2, rgb=(.36, .33, .28), mute=.5, tint=(.80, .72, .60)), 'soot': dict(rgb=(.006, .005, .004), rough=1), 'lining': dict(rgb=(.075, .062, .052), rough=.75), 'hoop': dict(rgb=(.10, .085, .075), rough=.6, metal=.5), 'sawdust': dict(rgb=(.40, .26, .125), rough=.95), 'tyre': dict(rgb=(.06, .055, .052), rough=.55, metal=.6)}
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
    for w in (W1, W2): sash(k, O, 'x', .15, *w, 'paint', (3, 2), inner=(I, 1)); k.box(O, w[0] - .1, w[1] + .1, -.06, .1, w[2] - .09, w[2] + .005, 'stone'); k.box(O, w[0] - .12, w[1] + .12, -.015, .02, w[3], w[3] + .22, 'stone', skip='+y'); k.box(I, w[0] - .05, w[1] + .05, .2, E + .05, w[2] - .03, w[2] + .012, 'pine', grain='x')
    k.box(O, CD[0] - .15, CD[1] + .15, -.02, .02, CD[3], CD[3] + .26, 'oak', skip='+y', grain='x')
    for a, b in ((CD[0] - .13, CD[0] + .006), (CD[1] - .006, CD[1] + .13)): k.box(I, a, b, .2, E + .03, F, CD[3] + .13, 'cream', grain='z')
    k.box(I, CD[0] + .006, CD[1] - .006, .2, E + .03, CD[3] - .006, CD[3] + .13, 'cream', grain='x')
    k.box(I, CD[0] + .006, CD[1] - .006, .197, .245, CD[2], CD[2] + .035, 'beam2', skip='-z', grain='x'); k.box(I, CD[0] + .006, CD[1] - .006, .197, .245, CD[3] - .05, CD[3] - .005, 'beam2', grain='x')          # sill and head the doors shut against: no daylight under or over them
    k.box(O, CD[0], CD[1], .0, .197, F - .02, F + .008, 'stone', skip='-z +y', grain='x')
    w = (CD[1] - CD[0]) / 2
    for nm, x, s in (('door_cart_l', CD[0], 1), ('door_cart_r', CD[1], -1)): leaf(k, nm, (x, .17, F), w - .003, 2.606, dict(rooms=['lane', 'workshop'], what='cart door', out=[0, -1]), 'paint', s, -s)


def _bar(k, n, a, b, w, h, mat):
    """a beam between two points, w across, h high"""
    a, b = Vector(a), Vector(b); d = (b - a); L = d.length; d.normalize(); s = d.cross(Vector((0, 0, 1)) if abs(d.z) < .999 else Vector((1, 0, 0))).normalized(); t = s.cross(d); R = lambda p, i, j: p + s * (i * w / 2) + t * (j * h / 2); c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; o = (a.x * 3 + a.y) % 1
    for i in range(4): p, q = c[i], c[(i + 1) % 4]; vs = [R(a, *p), R(b, *p), R(b, *q), R(a, *q)]; k.face(n, vs, mat, [(o, 0), (o + L, 0), (o + L, .12), (o, .12)])
    k.face(n, [R(a, *p) for p in c][::-1], mat, [(0, 0), (w, 0), (w, h), (0, h)]); k.face(n, [R(b, *p) for p in c], mat, [(0, 0), (w, 0), (w, h), (0, h)])


def rag(f, m):
    """a cloth thrown over the front edge of a bench: a part lies on top, the rest hangs; origin on the edge"""
    nx, ny, w = 26, 30, .32; V = []; Fc = []; U = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            a, t = i / nx - .5, j / ny * .46; sk = .02 * noise.noise(Vector((a * 3, 1, 4))); t = t + sk * (j / ny if j > ny / 2 else 1 - j / ny); q = noise.noise(Vector((a * 9, t * 5, 2))); x = a * w * (1 - .12 * max(0, t - .16) / .3) + .02 * noise.noise(Vector((t * 8, 3, a)))
            if t < .15: p = (x, .15 - t, .007 + .016 * abs(q))
            elif t < .18: e = (t - .15) / .03 * math.pi / 2; p = (x, -.014 * math.sin(e), -.007 + .014 * math.cos(e) + .010 * abs(q) * (1 - e / 1.6))
            else: p = (x, -.014 - .035 * (t - .18) / .28 * (1 + q) - .012 * abs(q), -.007 - (t - .18))
            V.append(p); U.append((a * w / .3, t / .3))
    for j in range(ny):
        for i in range(nx): q = j * (nx + 1) + i; Fc.append((q, q + nx + 1, q + nx + 2, q + 1))
    n_ = len(V); V += [(x, y + (.004 if z < -.006 else 0), z - (.004 if z >= -.006 else 0)) for x, y, z in V]; U += U; Fc += [tuple(c + n_ for c in q[::-1]) for q in Fc]
    me = bpy.data.meshes.new('rag'); me.from_pydata(V, [], Fc); uv = me.uv_layers.new(name='UVMap')
    for l in me.loops: uv.data[l.index].uv = U[l.vertex_index]
    me.polygons.foreach_set('use_smooth', [True] * len(Fc)); me.materials.append(m); return me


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
    for x in (3.90, 4.22): k.cyl(n, (x, E + .02, 1.8), (x, E + .1, 1.78), .008, 'iron', 6); k.cyl(n, (x, E + .1, 1.775), (x, E + .115, 1.82), .008, 'iron', 6)
    px, py = CD[1] + .014, E + .0312; q_ = random.Random(5); st = lambda a, b, w=.0026: k.face(n, [(a[0], py, F + a[1]), (b[0], py, F + b[1]), (b[0], py, F + b[1] + w), (a[0], py, F + a[1] + w)][::1 if a[0] > b[0] else -1], 'pencil')
    up = lambda x, z0, z1, w=.0026: k.face(n, [(x + w, py, F + z0), (x, py, F + z0), (x + .001, py, F + z1), (x + w + .001, py, F + z1)], 'pencil')
    for h in (.90, 1.03, 1.12, 1.25, 1.34, 1.47, 1.60, 1.69, 1.745):          # a line for each brother, never one higher than the other
        for j, x in enumerate((px + .054, px)):          # Corin's on the left as you stand before them
            a = q_.uniform(0, .008); d = q_.uniform(-.0022, .0022); L = q_.uniform(.032, .043); st((x + a, h), (x + a + L * .55, h + d * .5)); st((x + a + L * .5, h + d * .5), (x + a + L, h + d))
            z = h + .008; c = x + a + .008 + q_.uniform(0, .012)
            if j: st((c, z + .015), (c + .013, z + .016), .0022); up(c + .006, z, z + .016, .0022)
            else: P_ = [(c + .006 - .0065 * math.cos(t), z + .008 + .0085 * math.sin(t)) for t in (-.9, -1.6, -2.5, -3.5, -4.5, -5.3)]; [k.face(n, [(u[0], py, F + u[1]), (v[0], py, F + v[1]), (c + .006 + (v[0] - c - .006) * .68, py, F + z + .008 + (v[1] - z - .008) * .72), (c + .006 + (u[0] - c - .006) * .68, py, F + z + .008 + (u[1] - z - .008) * .72)][::-1], 'pencil') for u, v in zip(P_, P_[1:])]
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
    # the fire behind the stove door's bars
    c, s_ = math.cos(math.radians(200)), math.sin(math.radians(200)); W_ = lambda o, u, z: (4.08 + c * o - s_ * u, 6.0 + s_ * o + c * u, F + .05 + z)
    quad = lambda o, u0, u1, z0, z1: [W_(o, u0, z0), W_(o, u1, z0), W_(o, u1, z1), W_(o, u0, z1)]
    k.face(n, quad(.2375, -.054, .054, .432, .552), 'soot')                                                                    # the opening
    k.face('flame_ground', quad(.2385, -.052, .052, .434, .450), 'flame', [(2, .1), (3, .1), (3, .30), (2, .30)])            # embers
    for o, u0, u1, h_ in ((.2390, -.066, .026, .10), (.2395, -.020, .066, .085), (.2400, -.045, .045, .118)): k.face('flame_ground', quad(o, max(u0, -.053), min(u1, .053), .440, .440 + h_), 'flame', [((max(u0, -.053) - u0) / (u1 - u0), .02), ((min(u1, .053) - u0) / (u1 - u0), .02), ((min(u1, .053) - u0) / (u1 - u0), .95), ((max(u0, -.053) - u0) / (u1 - u0), .95)])
    for u in (-.036, -.012, .012, .036): _bar(k, n, W_(.2435, u, .430), W_(.2435, u, .554), .009, .006, 'cast')                # bars
    for z0 in (.428, .556): _bar(k, n, W_(.2425, -.062, z0), W_(.2425, .062, z0), .012, .012, 'cast')                          # and their frame
    for u in (-.058, .058): _bar(k, n, W_(.2425, u, .428), W_(.2425, u, .556), .012, .012, 'cast')
    # a drawing pinned to the back wall: the wheel, and its twelve spokes
    k.box(n, 2.42, 2.98, YB - .004, YB, 1.36, 1.80, 'card', skip='+y'); cx, cz, y_ = 2.70, 1.60, YB - .0052
    ln = lambda a, b, w=.0022: (lambda d: k.face(n, [(a[0] - d[1] * w, y_, a[1] + d[0] * w), (a[0] + d[1] * w, y_, a[1] - d[0] * w), (b[0] + d[1] * w, y_, b[1] - d[0] * w), (b[0] - d[1] * w, y_, b[1] + d[0] * w)], 'pencil'))(((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)))
    pt = lambda r_, i, m: (cx + r_ * math.cos(math.tau * i / m), cz + r_ * math.sin(math.tau * i / m))
    for r_, m in ((.155, 24), (.132, 24), (.028, 10)): [ln(pt(r_, i, m), pt(r_, i + 1, m)) for i in range(m)]
    for i in range(12): ln(pt(.028, i, 12), pt(.132, i, 12), .0014)
    ln((2.54, 1.405), (2.86, 1.405), .0014); ln((2.54, 1.398), (2.54, 1.412)); ln((2.86, 1.398), (2.86, 1.412)); [k.box(n, x - .005, x + .005, YB - .009, YB - .003, z - .005, z + .005, 'brass', skip='+y') for x in (2.435, 2.965) for z in (1.785,)]
    # a plank across two low trestles, half sawn through; what is cut lies under it
    for x in (-1.75, -.55):
        for q in (-1, 1): _bar(k, n, (x - .16 * q, 3.12, F), (x, 3.22, F + .50), .05, .055, 'beam2'); _bar(k, n, (x - .16 * q, 3.58, F), (x, 3.48, F + .50), .05, .055, 'beam2')
        k.box(n, x - .05, x + .05, 3.05, 3.65, F + .46, F + .55, 'beam2', grain='y')
    k.box(n, -2.15, -.905, 3.22, 3.46, F + .55, F + .585, 'beam', grain='x'); k.box(n, -.9055, .02, 3.22, 3.354, F + .55, F + .585, 'beam', skip='-x', grain='x'); k.box(n, -.9055, .02, 3.366, 3.46, F + .55, F + .585, 'beam', skip='-x', grain='x')          # the cut runs from the end to the blade
    # planks in a pile along the west wall
    q_ = random.Random(4)
    for i in range(9): a, b = i % 3, i // 3; y = 4.95 + q_.uniform(-.10, .06); x = -4.60 + a * .235 + q_.uniform(-.01, .01); k.box(n, x, x + .22, y, min(YB - .1, y + 1.55), F + .10 + b * .062, F + .10 + b * .062 + .04, 'beam' if (a + b) % 3 else 'pine', grain='y')
    for y in (5.15, 5.75, 6.3): k.box(n, -4.62, -3.88, y, y + .07, F, F + .10, 'beam2', grain='x'); [k.box(n, -4.61, -3.9, y, y + .03, F + .141 + b * .062, F + .161 + b * .062, 'beam2', grain='x') for b in (0, 1)]
    # offcuts: on Tam's bench and under the plank
    for i in range(11):
        t_, (x, y, z) = i < 6, (q_.uniform(-2.42, -2.05), q_.uniform(5.97, 6.2), F + .86) if i < 6 else (q_.uniform(-1.7, -.2), q_.uniform(3.1, 3.6), F); a, b, c_ = q_.uniform(.04, .11), q_.uniform(.02, .045), q_.uniform(.015, .04)
        k.box(n, -a, a, -b, b, 0, c_, 'beam' if i % 3 else 'pine', grain='x', xf=Matrix.Translation((x, y, z)) @ Matrix.Rotation(q_.uniform(0, 3), 4, 'Z'))
    # the grindstone, in its frame over a trough
    gx, gy = .15, 1.55
    for y in (-.13, .13): k.box(n, gx - .42, gx + .42, gy + y - .03, gy + y + .03, F + .50, F + .57, 'beam2', grain='x'); [_bar(k, n, (gx + a * 1.12, gy + y * 1.5, F), (gx + a, gy + y, F + .52), .055, .055, 'beam2') for a in (-.34, .34)]
    for x in (-.36, .36): k.box(n, gx + x - .03, gx + x + .03, gy - .1, gy + .1, F + .51, F + .56, 'beam2', grain='y')
    k.cyl(n, (gx, gy - .045, F + .60), (gx, gy + .045, F + .60), .27, 'grit', 32); k.cyl(n, (gx, gy - .20, F + .60), (gx, gy + .25, F + .60), .014, 'iron', 8); k.box(n, gx - .012, gx + .012, gy + .235, gy + .25, F + .42, F + .61, 'iron'); k.cyl(n, (gx, gy + .245, F + .43), (gx, gy + .36, F + .43), .016, 'beam', 8)
    for y in (-.13, .13): k.box(n, gx - .045, gx + .045, gy + y - .028, gy + y + .028, F + .565, F + .632, 'iron')          # the axle runs in iron blocks
    k.box(n, gx - .30, gx + .30, gy - .085, gy + .085, F + .30, F + .42, 'beam2', grain='x')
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
    me = f.tubes('wheel_a', R, [wood, iron], 12); V = [v.co[:] for v in me.vertices]; Fc = [tuple(p.vertices) for p in me.polygons]; mi = [p.material_index for p in me.polygons]; n = 48
    for r0, r1, z0, z1, m in ((r - .085, r, .065, .135, 0), (r, r + .012, .06, .14, 1)):
        b = len(V)
        for i in range(n): a = math.tau * i / n; V += [(math.cos(a) * q, math.sin(a) * q, z) for q, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))]
        for i in range(n):
            j = (i + 1) % n
            for e in range(4): h = (e + 1) % 4; Fc.append((b + i * 4 + e, b + j * 4 + e, b + j * 4 + h, b + i * 4 + h)); mi.append(m)
    t = wood.get('tile', 1); me = f._mesh(k, V, Fc, [wood, iron], mi, uvs=lambda c, nn: (math.hypot(c.x, c.y) / t, (math.atan2(c.y, c.x) * .4 + c.z) / t) if math.hypot(c.x, c.y) < r - .09 else ((math.atan2(c.y, c.x) % (math.tau / 6)) * r / t, (math.hypot(c.x, c.y) + c.z) / t + .31 * (math.atan2(c.y, c.x) // (math.tau / 6)))); me.polygons.foreach_set('use_smooth', [False] * len(me.polygons)); me.set_sharp_from_angle(angle=.6); return me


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
    for i in (0, 1, 3, 5): x = -.25 + i * .1; q = .7 + .12 * (i % 3); R.append(([(x, 0, .30), (x, 0, .29), (x, 0, .2), (x, 0, .17)], .014, 0)); R.append(([(x, 0, .17), (x, 0, .17 - .2 * q)], .0065 + .001 * i, 1))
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
    P(f.axe(mat('beam'), mat('steel')), (-3.60, YB - .027, 1.50), 180, tris=99999, tilt=(0, 6)); [P(f.tubes('peg_', [([(0, 0, 0), (0, -.07, .012)], .007, 0)], [mat('beam2')], 6), (-3.62 + x, YB - .025, 2.02), 0, tris=24) for x in (-.03, .03)]; P('handsaw_wood', (-2.15, YB - .05, 1.5), 90, tris=99999, tilt=(90, 0)); P(f.tubes('peg_saw', [([(0, 0, 0), (0, -.085, .010)], .009, 0)], [mat('beam')], 8), (-2.167, YB - .025, 1.742), 0, tris=40); P(chisels(f, mat('raw'), mat('steel')), (-3.0, YB - .05, 1.62), 0, tris=600); P(rope(f, mat('hessian')), (4.66, 3.6, 1.75), 90, tris=700); P(spokes(f, mat('raw')), (-1.45, 5.35, F), 20, tris=1000); P('hand_plane_no4', (-2.4, YB - .13, 2.39), 90, tris=3600, scale=.9); P('wooden_bucket_01', (.55, YB - .16, 1.58), 0, tris=900, scale=.55); P('wooden_crate_02', (1.6, YB - .16, 1.58), 90, tris=700, scale=.4); P('ceramic_pot', (1.08, YB - .16, 1.58), 0, tris=600, scale=.42)
    # two stools, two cups, one crate between them, by the stove
    P(stove(f, mat('cast'), mat('iron'), mat('brass')), (4.08, 6.0, F + .05), 200, tris=99999)
    P('wooden_stool_01', (3.0, 6.32, F), 10, tris=3200); P('wooden_stool_01', (3.62, 4.92, F), 80, tris=3200)
    P('wooden_crate_01', (2.98, 5.72, F), 95, tris=1700, scale=.8); c = cup(f, mat('enamel')); P(c, (2.92, 5.62, F + .285), 30, tris=1000); P(c, (3.03, 5.84, F + .285), 160, tris=1000)
    # wheels: one leaning, two stacked, one waiting for its tyre
    P(w, (4.52, 2.55, F + .56), 90, tris=1900, tilt=(80, 0)); P(w, (4.42, 1.95, F + .555), 90, tris=1900, tilt=(74, 0)); P(w, (.35, 5.3, F), 0, tris=1900); P(w, (.38, 5.27, F + .2), 14, tris=1900)
    P('wooden_ladder', (-4.25, 4.2, F), 90, tris=900, scale=1.15); P(f.broom(mat('beam2'), mat('straw'), mat('iron')), (.72, E + .16, F), 0, tris=600, tilt=(5, 0)); P('wooden_bucket_02', (-1.3, 6.2, F), 0, tris=900, scale=.8); P('vintage_hand_drill', (-3.05, 6.06, h + .066), 118, tris=1500, tilt=(90, 0)); P('small_oil_can_01', (-3.86, 6.10, h), 20, tris=1100, scale=.8); P(cup(f, mat('enamel')), (-3.42, 6.50, h), 70, tris=1000); P('wooden_crate_02', (-3.62, 6.36, h), 24, tris=700, scale=.42); P(rope(f, mat('hessian')), (-2.47, 6.45, h + .012), 0, tris=700, tilt=(90, 0), scale=.72); P(rag(f, mat('linen')), (-2.86, 5.92, h), 0, tris=420); P('handsaw_wood', (-.976, 3.36, F + .62), 90, tris=99999, tilt=(62, 0)); [P(f.dust(None), (x, y, F + .002 + .001 * i), t, tris=2, scale=q) for i, (x, y, t, q) in enumerate(((-.95, 3.35, 0, 1.3), (2.05, 4.2, 90, 1.9), (-3.3, 1.45, 0, 1.2), (-2.9, 5.55, 0, 1.2)))]
    P('wooden_crate_01', (-4.2, 2.3, F), 92, tris=1700); P('wooden_crate_01', (-4.22, 2.32, F + .33), 85, tris=1700, scale=.9); P('Lantern_01', (-.06, D / 2 + .13, EV - .535), 0, tris=1500, scale=1.1)
    # the coat, both ways
    for nm, two, at in (('coat_one', False, (3.90, E + .026, 1.80)), ('coat_both', True, (4.06, E + .026, 1.795 + 25))): P(f.coat(nm, mat('coat'), mat('lining'), mat('iron'), two=two, seed=two * 2), at, 0, tris=7400, name=nm)          # coat_both is lit high in the open air, so that it throws no shade on the wall behind coat_one; pack.py then gives it coat_one's brightness (`like`)
    # iron tyres waiting on pegs, Corin's drawing of the wheel
    for i, (R_, y) in enumerate(((.55, 3.55), (.46, 3.62), (.38, 3.50))): P(f.tubes(f'tyre_{i}', [([(.012 * i, R_ * math.sin(math.tau * j / 28), R_ * math.cos(math.tau * j / 28)) for j in range(29)], .017, 0)], [mat('hoop')], 6), (-XI + .05 + .034 * i, y, 1.98 - R_), 0, tris=99999)
    P(f.tubes('peg_long', [([(0, 0, 0), (.16, 0, .02)], .012, 0)], [mat('beam2')], 8), (-XI, 3.56, 1.945), 0, tris=40)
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
    for b in ((-4.35, -2.35, .42, 1.2, .86), (-3.9, -1.9, YB - .84, YB, .86), (1.2, 2.9, 2.55, 5.95, .85), (3.4, XI, 5.5, 6.55, 1.2), (2.68, 3.2, 5.3, 6.1, .3), (2.8, 3.2, 6.12, 6.5, .45), (3.42, 3.82, 4.72, 5.12, .45), (4.2, XI, 1.4, 3.1, 1.1), (-.2, .92, 4.75, 5.85, .4), (4.25, XI, 4.1, 5.1, 2.5), (-XI, -3.75, 1.85, 2.8, .65), (-XI, -3.8, 3.5, 4.9, 1.4), (-1.6, -1.0, 5.9, 6.5, .3), (-2.2, .05, 3.02, 3.68, .62), (-XI, -3.86, 4.9, YB, .32), (-.3, .6, 1.3, 1.85, .88)): B(R, *b[:4], F, F + b[4])


def uses(k):
    U = k.use; w = (CD[0] + CD[1]) / 2
    U('use_cart_doors', (w, .17, F + 1.05), (w, -.8, 0), (w, .2, 1.05), ['open'], node=['door_cart_l', 'door_cart_r']); U('use_bench_corin', (-3.35, .8, F + .86), (-3.35, 1.62, F), (-3.35, .7, F + .85), ['make', 'look', 'take']); U('use_bench_tam', (-2.9, 6.3, F + .86), (-2.9, 5.48, F), (-2.9, 6.4, F + .85), ['make', 'look', 'take'])
    U('use_coat', (4.06, .5, 1.5), (4.0, 1.15, F), (4.06, .3, 1.4), ['look', 'take'], node=['coat_one', 'coat_both']); U('use_marks', (CD[1] + .06, E + .03, F + 1.4), (3.1, 1.0, F), (CD[1] + .06, .3, F + 1.4), ['look']); U('use_balls', (-2.1, 6.5, F + .92), (-1.65, 5.6, F), (-2.1, 6.5, F + .9), ['take'])
    U('use_cups', (2.98, 5.72, F + .3), (2.45, 6.4, F), (2.98, 5.72, F + .3), ['look', 'drink']); U('use_stool', (3.62, 4.92, F + .45), (3.62, 4.35, F), (3.62, 6, F + .5), ['sit']); U('use_sign', (.35, -.42, 2.5), (.35, -1.9, 0), (.35, -.4, 2.5), ['look'], node='sign')


def building():
    k = Kit(); k.round = dict(stone=.02, oak=.008, pine=.007, earth=.007, cream=.006, paint=.006, beam=.007, beam2=.008, brick=.008); shell(k); fittings(k); sign(k); colliders(k); uses(k); return k


if __name__ == '__main__':
    out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); k = building(); mat = scan_materials(os.environ.get('TEX', '/tmp/w5/phtex'), TABLE, grey='grey' in sys.argv); root, made = k.build(mat); root.name = 'workshop'
    if 'bare' not in sys.argv:
        f = Furnish(os.environ.get('PH', '/tmp/w5/ph'), os.environ.get('SACKS', ''), root, k); dress(f, mat); print('THINGS', f.n, 'phone triangles', sum(o.get('tw_tris', 0) for o in bpy.data.objects))
        for o in list(bpy.data.objects):
            if o.name.startswith('coat_'): o.name = o.name[:-4]; o['tw_part'] = 1; o['tw'] = json.dumps(dict(use='look', day_from=1 if 'one' in o.name else 4, day_to=3 if 'one' in o.name else 99, **({} if 'one' in o.name else dict(shift=[0, 0, -25], like='coat_one'))))
        for s, a, x in ((1, 90, .372), (-1, -90, .328)): f.letters('CORIN\n& TAM', (x, -.51, 2.55), .19, mat('gilt'), 'ground').rotation_euler = (math.radians(90), 0, math.radians(a))
    tri = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in made.items()}; print('TRIS', sum(v for n, v in tri.items() if not n.startswith('col_')), tri); sc = bpy.context.scene
    sc['tw_lamps'] = json.dumps([[-.06, D / 2 + .13, EV - .36, 16, .07], [3.72, 5.75, F + .5, 4, .22]]); sc['tw_movers'] = json.dumps(dict(door_cart_l='ground', door_cart_r='ground', sign='outside'))
    sc['tw_blocks'] = json.dumps([[-60, 60, -60, 0, -.4, -.02, .24, .21, .18], [-60, 60, 0, 60, -.5, -.06, .24, .21, .18], [-11, -5.02, -.3, .04, 0, 2.1, .34, .27, .22], [5.05, 16, 0, 8, 0, 6.0, .36, .31, .26], [-30, -2, -13, -4.4, 0, 6, .32, .28, .23], [5, 30, -13, -4.4, 0, 6, .32, .28, .23], [-2, 5, -14, -5, 0, 6, .4, .37, .32]])
    if out.endswith('.glb'): bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_yup=True)
    else: bpy.ops.wm.save_as_mainfile(filepath=out)
