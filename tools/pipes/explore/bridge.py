"""The railway bridge of day 2 in two halves, its broken edge, the toll hut with its bar gate, and the walls of the gorge.

  python bridge.py OUT.blend|OUT.glb
Frame: x = metres along the bridge from your side (a), y = -b, z = 0 top of the deck. Five arches of 22 m on stone piers; the
middle arch breaks at its crown, x = 55. Everything is made of slices, so a half is exactly its slices.
"""
import json, math, os, random, sys
import bpy
import bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Matrix, Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from furnish import Furnish
from shell import Kit, scan_materials
from bakery import TABLE as BT, leaf, sash
from workshop import _bar

L, HALF, PAR = 110., 3.7, .95     # length, half the way between the parapets, their height
WO = HALF + .45                   # outside of the parapet
CROWN = -1.55                     # underside of every arch at its top
# Three arches on each side of one very thick "stop pier" in the middle. Thin piers only stand while an arch pushes on both sides; the thick one also stands when all arches beyond it are gone
# (reckoned with the real weights: the line of force stays .70 m from its middle, inside the middle third of .97 m). The bridge breaks along the far face of that pier, x = 55.
ARCHES = [(8.45, 6.85), (25.35, 6.85), (42.25, 6.85), (62.75, 7.85), (81.65, 7.85), (100.55, 7.85)]      # middle and radius
PIERS = [(16.9, 3.2), (33.8, 3.2), (52.0, 5.8), (72.2, 3.2), (91.1, 3.2)]                               # middle and thickness
SPR = CROWN - 7.85                # top of the piers; the smaller arches stand on a metre of upright stone
DEEP = -45.                       # the river
TRACK = -1.35
OUT_TINT = (1.06, .945, 1.01)
FOOT = 0                          # no damp green foot: the walls stand in the open, not in a street
TABLE = {**BT,
    'soot': dict(rgb=(.006, .0055, .005), rough=1.), 'block': dict(film='stone', relief=.03, ph='large_sandstone_blocks_01', rgb=(.42, .38, .31), mute=.45, even=.85, tint=(.86, .84, .82)), 'ring': dict(film='stone', ph='sandstone_blocks_08', rgb=(.5, .43, .33), mute=.45, tint=(.72, .70, .67)), 'cope': dict(film='stone', ph='sandstone_blocks_08', rgb=(.5, .43, .33), mute=.7, tint=(.66, .665, .66)),
    'setts': dict(film='slab', ph='red_sandstone_pavement', rgb=(.3, .3, .29), mute=.7, tint=(1.30, 1.33, 1.22)), 'ballast': dict(film='cobble', ph='ganges_river_pebbles', tile=1.6, rgb=(.25, .24, .22), mute=.5, tint=(.55, .54, .52)), 'sleeper': dict(film='wood', ph='old_planks_02', turn=1, rgb=(.12, .09, .07), mute=.3, tint=(.55, .5, .45)),
    'rock': dict(film='stone', ph='cliff_side', tile=11., rgb=(.3, .26, .22), mute=.78, even=.35, tint=(.92, .93, .95)), 'rubble': dict(film='stone', ph='own_torn', tile=2., rgb=(.45, .4, .33), mute=.6, tint=(2.0, 1.92, 1.75)), 'steel': dict(rgb=(.20, .195, .19), rough=.35), 'rusty': dict(film='metal', ph='metal_plate_02', rgb=(.14, .1, .08), mute=.2, tint=(.75, .62, .52)),
    'hutwood': dict(film='wood', ph='weathered_brown_planks', rgb=(.3, .22, .16), mute=.5, tint=(.95, .92, .84)), 'frame': dict(film='wood', ph='old_planks_02', turn=1, rgb=(.2, .16, .12), mute=.3, tint=(.8, .76, .68)), 'barwhite': dict(ph='white_planks_clean', turn=1, rgb=(.6, .58, .5), tint=(.85, .82, .74)), 'barblack': dict(ph='white_planks_clean', turn=1, rgb=(.05, .05, .05), tint=(.09, .09, .10)),
    'blade': dict(film='earth', ph='grass_ground', tile=1.2, rgb=(.2, .19, .09), mute=.25, tint=(1.35, 1.62, .90)), 'hill': dict(film='earth', ph='grass_ground', tile=46., rgb=(.2, .19, .09), mute=.25, tint=(.58, .82, .50)), 'tree': dict(film=None, ph='own_foliage', tile=6., round=1, rgb=(.08, .11, .05), mute=.12, tint=(1.0, 1.02, .92)), 'ridge': dict(rgb=(.215, .262, .235), rough=1.), 'fence': dict(film='wood', ph='weathered_brown_planks', rgb=(.3, .22, .16), mute=.6, tint=(1.15, 1.12, 1.04)), 'grass': dict(film='earth', ph='grass_ground', tile=5., rgb=(.2, .19, .09), mute=.25, tint=(.64, .84, .54)), 'path': dict(film='earth', ph='stony_dirt_path', tile=3., rgb=(.3, .26, .2), mute=.4, tint=(.95, .92, .86)), 'water': dict(rgb=(.05, .07, .065), rough=.2),
    'card': dict(rgb=(.66, .63, .54), rough=.6), 'ink': dict(rgb=(.03, .03, .035), rough=.7),
}
for n_, a_, c_ in (('hay', 'hill', (1., .84, .60)), ('ley', 'hill', (.60, .70, .68)), ('mead', 'hill', (.80, .96, .72))): TABLE[n_] = {**TABLE[a_], 'as': a_, 'shade': c_}          # fields of other colours, on the same picture


def arch(x):
    """(middle, radius, height it springs at) of the arch over x, or None at a pier"""
    return next(((c, r, CROWN - r) for c, r in ARCHES if abs(x - c) < r), None)


def cuts(a, b):
    xs = {a, b}
    for c, r in ARCHES: xs |= {round(c - r * math.cos(math.pi * j / 24), 5) for j in range(25)}
    return sorted(x for x in xs if a <= x <= b)


def half(k, n, a, b):
    way, n = n, n.replace('bridge', 'arches'); F = k.face; xs = cuts(a, b)
    for s in (-1, 1):
        y = -s * 0 + s * WO; fl = lambda q: q if s < 0 else q[::-1]
        for u, v in zip(xs, xs[1:]):              # spandrel walls over the arches, straight down over the piers
            m = arch((u + v) / 2); c, R, S0 = m or (0, 0, SPR); rise = lambda x: S0 + math.sqrt(max(0, R * R - (x - c) ** 2)); zu, zv = (rise(u), rise(v)) if m else (SPR, SPR); q = [(u, y, zu), (v, y, zv), (v, y, -.18), (u, y, -.18)]; F(n, fl(q), 'block', fl([(p[0], p[2]) for p in q]))
            if m is None: continue
            P = lambda x, r_, o: (c + (x - c) * r_ / R, s * (WO + o), S0 + (math.sqrt(max(0, R * R - (x - c) ** 2))) * r_ / R); arc = lambda x: R * math.acos(max(-1, min(1, (c - x) / R)))
            au, av = arc(u), arc(v); r1 = R + .72       # the ring of cut stones stands a little proud
            q = [P(u, R, .06), P(v, R, .06), P(v, r1, .06), P(u, r1, .06)]; F(n, fl(q), 'ring', fl([(au, 0), (av, 0), (av, .72), (au, .72)])); q = [P(u, r1, .06), P(v, r1, .06), P(v, r1, 0), P(u, r1, 0)]; F(n, fl(q), 'ring', fl([(au, 0), (av, 0), (av, .06), (au, .06)]))
    for u, v in zip(xs, xs[1:]):
        m = arch((u + v) / 2)
        if m is None: continue
        c, R, S0 = m; rise = lambda x: S0 + math.sqrt(max(0, R * R - (x - c) ** 2)); arc = lambda x: R * math.acos(max(-1, min(1, (c - x) / R))); zu, zv = rise(u), rise(v)
        q = [(u, WO + .06, zu), (v, WO + .06, zv), (v, -WO - .06, zv), (u, -WO - .06, zu)]; F(n, q, 'block', [(0, arc(u)), (0, arc(v)), (2 * WO, arc(v)), (2 * WO, arc(u))])
    # piers: a step at the springing, slightly tapered, pointed against the stream
    for c, R in ARCHES:                        # the upright metre under the smaller arches
        if a <= c <= b and CROWN - R > SPR + .01:
            for e in (-1, 1): x = c + e * R; q = [(x, -WO - .06, SPR), (x, WO + .06, SPR), (x, WO + .06, CROWN - R), (x, -WO - .06, CROWN - R)]; F(n, q if e < 0 else q[::-1], 'block', [(p[1], p[2]) for p in (q if e < 0 else q[::-1])]); [k.box(n, *sorted((x, x + e * .72)), *sorted((s * WO, s * (WO + .06))), SPR, CROWN - R, 'ring', skip='-z +z') for s in (-1, 1)]
    for c, thick in PIERS:
        h = thick / 2
        if not (a <= c <= b): continue
        w = h + .18; k.box(n, c - w, c + w, -WO - .18, WO + .18, SPR - .55, SPR, 'cope', grain='x')
        for (z0, g0), (z1, g1) in (((DEEP - 1, 1.15), (SPR - .55, 0.0)),):
            o = [(-h, -WO), (h, -WO), (h, WO), (-h, WO)]; B = [(c + x + math.copysign(g0, x), y + math.copysign(g0 * .7, y), z0) for x, y in o]; T = [(c + x, y, z1) for x, y in o]
            for j in range(4): q = [B[j], B[(j + 1) % 4], T[(j + 1) % 4], T[j]]; F(n, q, 'block', [(p[0] if j % 2 == 0 else p[1], p[2]) for p in q])
            for s in (-1, 1):                      # cutwaters up to a third of the height
                zc = DEEP + 13; tip0, tip1 = (c, s * (WO + 3.4), z0), (c, s * (WO + 2.4), zc); g = g0 * (1 - (zc - z0) / (z1 - z0)); A0, A1, C0, C1 = (c - h - g0, s * (WO + g0 * .7), z0), (c - h - g, s * (WO + g * .7), zc), (c + h + g0, s * (WO + g0 * .7), z0), (c + h + g, s * (WO + g * .7), zc); top = (c, s * (WO + .2), zc + 2.6)
                for q in ([A0, tip0, tip1, A1], [tip0, C0, C1, tip1], [A1, tip1, top], [tip1, C1, top]): F(n, q if s < 0 else q[::-1], 'block', [(1.5 * abs(p[0] - c), p[2]) for p in (q if s < 0 else q[::-1])])
        # a pilaster runs up the pier to the parapet
        for s in (-1, 1): e = h if thick > 4 else h - .6; k.box(n, c - e, c + e + (.1 if thick > 4 else 0), *sorted((s * WO, s * (WO + .22))), SPR, -.18, 'block', skip='-z +z')
    n = way
    # cornice on corbels, parapet with a coping in slabs
    for s in (-1, 1):
        y = s * WO; k.box(n, a, b, *sorted((y - s * .02, y + s * .26)), -.18, .02, 'cope', grain='x'); x = math.ceil(a / 1.1) * 1.1 + .25
        while x < b - .2: k.box(n, x - .14, x + .14, *sorted((y, y + s * .20)), -.46, -.18, 'ring', skip='+z', grain='z'); x += 1.1
        i0, i1 = sorted((s * HALF, s * (WO - .03))); k.wall(n, 'x', i0, i1, a, b, 0, PAR - .12, 'block', 'block'); n_ = round((b - a) / 1.375); w = (b - a) / n_
        n_ = round((b - a) / 5.5); w = (b - a) / n_
        for j in range(n_): k.box(n, a + j * w, a + (j + 1) * w, i0 - .04, i1 + .04, PAR - .12, PAR, 'cope', skip=('' if j == 0 else '-x ') + ('' if j == n_ - 1 else '+x'), grain='x')          # no gaps between the slabs: hidden ends would bleed black into the light picture
        for c, w in ((0, .45), *((c, t / 2 - 1.15) for c, t in PIERS), (110, .45)):               # a stout post over each pier
            if c in (0, 110) and c in (a, b): e = c - .9 if c == 0 else c; k.box(n, e, e + .9, i0 - .09, i1 + .30, -1.1, PAR + .18, 'block', skip='-z'); k.box(n, e - .1, e + 1.0, i0 - .19, i1 + .40, PAR + .18, PAR + .34, 'cope', grain='x')
            if a <= c <= b and c not in (0, 110): k.box(n, c - w, c + w, i0 - .09, i1 + .12, 0, PAR + .18, 'block', skip='-z'); k.box(n, c - w - .1, c + w + .1, i0 - .19, i1 + .22, PAR + .18, PAR + .34, 'cope', grain='x')
    # the way: stone flags to walk on, a bed of broken stone for the rails with a kerb
    ky = TRACK + 1.18; m = 'setts'
    for u in range(int(a), int(b), 11): v = min(b, u + 11); k.slab(n, u, v, ky + .16, HALF, 0, m); k.slab(n, u, v, -HALF, ky, -.0, 'ballast')
    for i, u in enumerate(range(int(a), int(b), 11)): e = .0006 * (i % 2); k.box(n, u, min(b, u + 11), ky + e, ky + .16 + e, -.003, .05 + e, 'cope', grain='x', skip='-z -x +x'); rails(k, n, u, min(b, u + 11), e=e)          # in lengths that do not touch: one long strip would need the whole width of the light picture


def rails(k, n, a, b, far=False, e=0):
    r = random.Random(int(a)); x = a + .33
    while x < b - .15:
        k.box(n, x - .12, x + .12, TRACK - 1.08 + r.uniform(-.03, .03), TRACK + 1.08 + r.uniform(-.03, .03), -.02, .035, 'sleeper', skip='-z', grain='y')
        for s in (() if far else (-1, 1)): y = TRACK + s * .755; k.box(n, x - .07, x + .07, y - .11, y + .11, .035, .05, 'rusty', skip='-z')
        x += .6875
    for s in (-1, 1):
        y = TRACK + s * .755 + e; k.box(n, a, b, y - .065, y + .065, .05, .066, 'rusty', skip='-z', grain='x'); k.box(n, a, b, y - .010, y + .010, .066, .112, 'rusty', skip='-z +z', grain='x'); k.box(n, a, b, y - .035, y + .035, .112, .138, 'rusty', skip='+z', grain='x'); k.face(n, [(a, y - .035, .14), (b, y - .035, .14), (b, y + .035, .14), (a, y + .035, .14)], 'steel')
        x = a + 5.5
        while x < b + 5 and not far: [k.box(n, x - .3, x + .3, *sorted((y + d * .012, y + d * .03)), .066, .108, 'rusty', grain='x') for d in (-1, 1)]; x += 11


def stone(k, n, c, s, r, mat='rubble'):
    """one torn block: a box with its corners knocked about"""
    M = Matrix.Rotation(r.uniform(-.25, .25), 3, 'X') @ Matrix.Rotation(r.uniform(-.25, .25), 3, 'Y') @ Matrix.Rotation(r.uniform(-.3, .3), 3, 'Z'); P = [Vector(c) + M @ Vector([d * q / 2 * r.uniform(.74, 1.04) for d, q in zip(e, s)]) for e in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        k.face(n, [P[f[0]], P[f[1]], P[f[2]]], mat); k.face(n, [P[f[0]], P[f[2]], P[f[3]]], mat)


def torn(k, n, x, d, z0, z1, room, r):
    """a wall torn through: cut stones toothed at both skins, rough filling in mortar between them. room(z): how far a stone may stick out"""
    skip = '-x' if d > 0 else '+x'; rows = round((z1 - z0) / .62); h = (z1 - z0) / rows; ys = [-WO + .7 + i * (2 * WO - 1.4) / 9 for i in range(10)]
    P = lambda i, j: (x + d * min(max(0, room(z0 + (z1 - z0) * j / 5)), .10 + .16 * noise.noise(Vector((ys[i] * .6, j * 1.1, 8)))), ys[i], z0 + (z1 - z0) * j / 5)
    for i in range(9):                     # the mortar and small stuff behind
        for j in range(5): q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]; q = q if d > 0 else q[::-1]; [k.face(n, list(t), 'rubble', [(p[1], p[2]) for p in t]) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
    for j in range(rows):
        lo = z0 + j * h; most = max(.01, room(lo))
        for s in (-1, 1):                  # the skins: long and short stones in turn
            w = (1.15 if (j + (s > 0)) % 2 else .72) + r.uniform(-.08, .08); out = min(most, (.62 if (j + (s > 0)) % 2 else .16) * r.uniform(.6, 1.25)); k.box(n, *sorted((x - d * .4, x + d * out)), *sorted((s * (WO - w), s * (WO + (.2 if d > 0 else -.02)))), lo, lo + h, 'block', skip=skip, grain='y')
        y = -WO + 1.0 + r.uniform(0, .5)
        while y < WO - 1.0:                # the filling: field stones of every size, some fallen out
            w = r.uniform(.42, 1.05); dep = .9; out = min(most - .10, r.uniform(-.02, .34) + .30 * noise.noise(Vector((y * .5, j * .5, 5)))); y += w * .5
            if r.random() > .16: stone(k, n, (x + d * (out - dep * .42), y, lo + h * .5 + r.uniform(-.09, .09)), (dep, w * 1.12, h * r.uniform(.8, 1.3)), r)
            y += w * .5


def broken(k, n, x, d):
    """the torn end of a half: blocks of the arch, the filling and the way sticking out toward the gap (d = +1 or -1), bent rails"""
    r = random.Random(7 + int(d)); zb = CROWN; ys = [-3.70 + i * 7.4 / 13 for i in range(14)]
    for y in ys:
        low = -3.3 < y < 3.5          # here two wagons come to lie over the edge: nothing may stand up through their floors
        for z in (zb + .33, zb + .92, -.72 if low else -.28):
            u = abs(noise.noise(Vector((y * .5, z * 1.3, 4 + d)))) * 2.2 + (.55 if z < -1 else .15) + r.uniform(0, .35); u = min(u, (.4 if low else .55) if z > -.8 else .75 if z > -1 else 1.0); q = 0          # the higher, the shorter: each carries the next
            while q < u: w = r.uniform(.5, .85); stone(k, n, (x + d * (q + w * .35), y + r.uniform(-.05, .05), z + r.uniform(-.04, .04)), (w, r.uniform(.62, .80), r.uniform(.56, .72)), r, 'rubble' if z < -.3 or q or abs(y) > HALF - .4 else 'setts'); q += w * .85
    # under the way the last arch has torn off the thick pier: no stone reaches past the curve the arch had
    c, R = min((q for q in ARCHES if (q[0] - x) * d > 0), key=lambda q: abs(q[0] - x)); torn(k, n, x, d, CROWN - R + math.sqrt(R * R - (c - x) ** 2), CROWN + .1, lambda z: abs(c - x) - math.sqrt(max(0, R * R - max(0, z - CROWN + R) ** 2)), r)
    for i in range(9): y = -3.4 + i * .78; k.box(n, *sorted((x, x + d * r.uniform(.05, .16))), y, y + .78, -.5, -.015, 'rubble', skip='-x' if d > 0 else '+x', grain='y')          # the broken face of the way itself
    for s in (-1, 1):
        for j in range(5): stone(k, n, (x + d * r.uniform(.05, .9) * (1 - j * .16), s * (HALF + .22), .12 + j * .17), (r.uniform(.5, .8), .42, .24), r, 'rubble')
    for s in (-1, 1):                      # the rails hang down over the edge, twisted, one sleeper still on them
        y = TRACK + s * .755; P = [Vector((x, y, .095))]
        for i in range(1, 9): t = i / 8; P.append(Vector((x + d * (2.6 + s * .5) * math.sin(t * 1.35), y + s * .22 * t * t, .095 - 1.5 * t - 1.4 * (1 - math.cos(t * 1.35)) * (1.2 + s * .25))))
        for p, q in zip(P, P[1:]): _bar(k, n, p, q, .07, .09, 'rusty')
    _bar(k, n, (x + d * 1.5, TRACK - 1.1, -1.15), (x + d * 1.75, TRACK + 1.05, -1.3), .24, .13, 'sleeper')


def torn_far(k, n):
    """what the last arch leaves in the cliff: a thick ragged face of rough stone over the abutment, some long stones still in it"""
    r = random.Random(9); c, R = ARCHES[-1]; torn(k, n, L - 1.0, -1, SPR, -.12, lambda z: (L - 1.0) - (c + math.sqrt(max(0, R * R - (z - CROWN + R) ** 2))), r)
    k.box(n, L - 1.0, L + .6, -WO + .02, WO - .02, SPR, -.14, 'block', skip='+x -z', grain='z')


def swell(y, t, d):
    """how far the wall of the gorge stands out at y, a share t of the way down"""
    z = -.35 + (DEEP - 2) * t; near = min(1, max(0, 1.7 * (1 - abs(y) / (WO + 7)))); ledge = 2.6 * (math.floor(t * 6 + .8 * noise.noise(Vector((y * .05, 3, d)))) / 6) + 5.5 * t * t
    o = ledge + 5.2 * noise.noise(Vector((y * .045, z * .05, 9 * d))) + 2.0 * noise.noise(Vector((y * .16, z * .13, 5 * d))) + .7 * noise.noise(Vector((y * .5, z * .45, 2 * d)))
    return o * (1 - near) + (.25 + 1.1 * t) * near


def gorge(k, n, x, d):
    """a wall of the gorge from the edge at x down to the river; d = +1: it looks toward +x"""
    nu, nz = 54, 22; Y0 = 85
    def P(i, j):
        y = -Y0 + 2 * Y0 * i / nu; y = math.copysign(abs(y / Y0) ** 1.35 * Y0, y); t = j / nz; z = -.35 + (DEEP - 2) * t; near = min(1, max(0, 1.7 * (1 - abs(y) / (WO + 7)))); o = swell(y, t, d); o -= (0 if j else .0) + max(0, abs(y) - 30) * .10; top = 0 if j else min(0, noise.noise(Vector((y * .11, 1, d)))) * 1.0 * (1 - near); return (x + d * o, y, z + (0 if j else .3 + top))
    G = [[P(i, j) for j in range(nz + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nz):
            q = [G[i][j + 1], G[i + 1][j + 1], G[i + 1][j], G[i][j]]; q = q if d > 0 else q[::-1]; uv = lambda p: (p[1] + p[2] * .1, p[2] + p[0] * .3)
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])): k.face(n, list(t), 'rock', [uv(p) for p in t])
    # the abutment under the bridge's end
    for s in (-1, 1): q = [(x, s * WO, DEEP), (x + d * 2.9, s * WO, DEEP), (x + d * 1.6, s * WO, SPR), (x, s * WO, SPR)]; q = q if (s < 0) == (d > 0) else q[::-1]; k.face(n, q, 'block', [(p[0], p[2]) for p in q])
    k.box(n, *sorted((x - d * .5, x + d * 1.78)), -WO - .18, WO + .18, SPR - .55, SPR, 'cope', grain='x')
    q = [(x + d * 2.9, -WO, DEEP), (x + d * 2.9, WO, DEEP), (x + d * 1.6, WO, SPR), (x + d * 1.6, -WO, SPR)]; k.face(n, q if d > 0 else q[::-1], 'block', [(p[1], p[2]) for p in (q if d > 0 else q[::-1])])


FAR = 62.                          # how much land lies behind each edge


def calm(X, y):
    """0 where two pieces of land meet, 1 elsewhere: no small bumps there, so the edges fit"""
    f = lambda v, m: min(1, max(0, abs(v - m) - 6) / 14); return min(f(abs(y), 84), f(max(-X, X - L), 61))


def lift_(X, y, x, d):
    """height of the land behind the edge at x"""
    u = abs(X - x); fl = min(1, max(0, abs(y - 1.6) - 7.5) / 9); return -.07 + fl * min(1, u / 9) * (.55 + calm(X, y) * (.9 * noise.noise(Vector((X * .045, y * .045, 8))) + .35 * noise.noise(Vector((X * .16, y * .16, 3)))) + .022 * max(0, abs(y) - 22) + .020 * max(0, u - 18))


def plain(k, n, x, d):
    """the land behind the edge at x: rough grass that swells away from the line, bare earth beside the rails and along the edge; d = +1: the gorge lies toward +x"""
    nu, nz, Y0 = 54, 22, 85; k2 = Kit(); gorge(k2, 'g', x, d); q = k2.q['g']; top = {}
    for i in range(nu):          # the first two triangles of each column hold its two top points
        a, b = q[i * nz * 2][0], q[i * nz * 2 + 1][0]; P = sorted({tuple(p) for p in a + b}, key=lambda p: -p[2]); P = [p for p in {tuple(p) for p in a + b}]; ys = sorted({round(p[1], 5) for p in P})
        for y in ys: c = max((p for p in P if abs(p[1] - y) < 1e-4), key=lambda p: p[2]); top[y] = c
    T = [top[y] for y in sorted(top)]; m = 12; rows = []
    lift = lambda X, y: lift_(X, y, x, d)
    for j in range(m + 1):
        t = (j / m) ** 1.35; rows.append([(p[0] + (x - d * FAR - p[0]) * t, p[1], p[2] if j == 0 else lift(p[0] + (x - d * FAR - p[0]) * t, p[1])) for p in T])
    for j in range(m):
        for i in range(len(T) - 1):
            a, b, c, e = rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]; f = [a, b, c, e] if d > 0 else [e, c, b, a]; my, mx = (a[1] + b[1]) / 2, (a[0] + e[0]) / 2; mt = 'path' if j == 0 or -6 < my < 8.6 else 'grass'
            for t_ in ((f[0], f[1], f[2]), (f[0], f[2], f[3])): k.face(n, list(t_), mt, [(p[0], p[1]) for p in t_])


TUN = 176.                         # the line enters its tunnel this far behind the edge


def land(X, y):
    """height of the country round the gorge: swells that rise to hills far off, low where the line runs out through a dip"""
    near = max(0, bend(y) - X, X - L - bend(y)); fl = min(1, max(0, abs(y - 1.6) - 7.5) / 9); far = max(0, math.hypot(max(0, near - 52), max(0, abs(y) - 78)) - 10) / 230; dip = min(1, max(0, abs(y - 1.6) - 14) / 90)
    c = min(1, max(0, near - TUN) / 60); dip = max(dip, .8 * c * c * (3 - 2 * c)); cut = -5.95 < y < 9.15; over = 9.6 * max(0, 1 - max(0, abs(y - 1.6) - 9) / 30) * ((near > TUN + .5) if cut else min(1, max(0, near - TUN + 26) / 26))          # the hill the line goes into
    return over - .07 + fl * min(1, near / 9) * (.55 + calm(X, y) * (.9 * noise.noise(Vector((X * .045, y * .045, 8))) + .35 * noise.noise(Vector((X * .16, y * .16, 3)))) + .022 * max(0, abs(y) - 22) + .020 * max(0, near - 18)) + dip * min(1, max(0, 275 - abs(y)) / 90) * min(1, max(0, bend(y) - X, X - L - bend(y)) / 95) * 46 * min(1.3, far) ** 1.4 * (.80 + .75 * noise.noise(Vector((X * .0065, y * .0065, 2))))


def fade(X, y, z):
    """the country ends in a round slope before the far ridges, never in a cut edge"""
    f = min(1, max(0, (math.hypot(X - L / 2, y) - 325) / 85)); f = f * f * (3 - 2 * f); return z * (1 - f) - 16 * f


def bend(y):
    """how far the gorge has swung aside at y: beyond the bridge's own stretch it curves away, so its end is never seen"""
    return .0066 * max(0, abs(y) - 85) ** 2


def along(y):
    """the way along the gorge's wall up to y, so its picture is not dragged where the wall swings aside"""
    U = max(0, abs(y) - 85); a = .0132; return y if U == 0 else math.copysign(85 + .5 * (U * math.hypot(1, a * U) + math.asinh(a * U) / a), y)


def crown(k, n, c, w, h, r):
    """one tree of a wood: a round crown down to the ground, 25 triangles"""
    a0 = r.random() * 6.3; R_ = [[(c[0] + math.cos(a0 + i * 1.2566 + t * .3) * w * q * r.uniform(.86, 1.14), c[1] + math.sin(a0 + i * 1.2566 + t * .3) * w * q * r.uniform(.86, 1.14), c[2] + h * z + (r.uniform(-.05, .05) * h if t else -2.5)) for i in range(5)] for t, (z, q) in enumerate(((0, .74), (.42, 1.), (.82, .66)))]; top = (c[0] + r.uniform(-.12, .12) * w, c[1] + r.uniform(-.12, .12) * w, c[2] + h)
    def F(t):
        e = (Vector(t[1]) - Vector(t[0])).cross(Vector(t[2]) - Vector(t[0])); m = max(range(3), key=lambda i: abs(e[i]) * (1.3 if i == 2 else 1)); k.face(n, t, 'tree', [tuple(p[i] * .5 for i in range(3) if i != m) for p in t])
    for i in range(5):
        j = (i + 1) % 5; F([R_[2][i], R_[2][j], top])
        for a, b in zip(R_, R_[1:]): F([a[i], a[j], b[j]]); F([a[i], b[j], b[i]])


def grove(k, n, q, seed, each):
    """a wood on a piece of land (four corners): round crowns that grow into each other, taller toward the middle"""
    P = [Vector(p) for p in q]; area = ((P[2] - P[0]).cross(P[3] - P[1])).length / 2; m = max(3, min(10, round(area / each))); r = random.Random(seed); at = []
    for i in range(m):          # each new tree takes the freest of some places
        best = max(((u, v) for u, v in ((r.uniform(.06, .94), r.uniform(.06, .94)) for _ in range(9))), key=lambda g: min([1] + [math.hypot(g[0] - h[0], g[1] - h[1]) for h in at])); at.append(best)
    w = min(8.5, max(4.2, .66 * math.sqrt(area / m)))
    for u, v in at:
        a, b, c_ = (P[0], P[1], P[2]) if u >= v else (P[0], P[2], P[3]); c = a + (b - a) * (u - v) + (c_ - a) * v if u >= v else a + (b - a) * u + (c_ - a) * (v - u); mid = 1 - 1.1 * max(abs(u - .5), abs(v - .5)); crown(k, n, c, w * r.uniform(.8, 1.15), w * r.uniform(1.0, 1.25) * (.75 + .5 * mid), r)


def hedge(k, n, a, b, seed):
    """a grown hedge from a to b: a lumpy roof about as high as a man, 8 m to a piece"""
    a, b = Vector(a), Vector(b); m = max(2, round((b - a).length / 8)); d = (b - a).normalized(); s = Vector((-d.y, d.x, 0)).normalized(); r = random.Random(seed); R_ = []
    for i in range(m + 1):          # five points across: foot, shoulder, top, shoulder, foot; both ends run out round and low
        end = i in (0, m); w = r.uniform(.8, 1.15) * (.55 if end else 1); h = r.uniform(2.2, 3.2) * (.6 if end else 1); p = a.lerp(b, i / m) + s * r.uniform(-.25, .25); up = Vector((0, 0, 1)); R_.append([p - s * w - up * 1.2, p - s * w * .95 + up * h * .62, p + up * h, p + s * w * .95 + up * h * .62, p + s * w - up * 1.2])
    far = (b - a).length / m; F = lambda q, uv: k.face(n, [tuple(p) for p in q], 'tree', uv)
    for i, (u, v) in enumerate(zip(R_, R_[1:])):
        for j in range(4): F([u[j + 1], u[j], v[j], v[j + 1]], [(i * far * .5, j + 1.), (i * far * .5, j), ((i + 1) * far * .5, j), ((i + 1) * far * .5, j + 1.)])
    for q, o, z in ((R_[0], -d, 1), (R_[-1], d, -1)):          # the round end
        c = sum((Vector(p) for p in q[1:4]), Vector()) / 3 + o * .8 - Vector((0, 0, .5)); foot = (q[0] + q[4]) / 2 + o * .9
        for x, y in ((q[0], q[1]), (q[1], q[2]), (q[2], q[3]), (q[3], q[4])): F([x, y, c][::z], [((p - a).dot(s + d) * .5, p.z * .5) for p in (x, y, c)][::z])
        for x, y in ((foot, q[0]), (q[4], foot)): F([x, y, c][::z], [((p - a).dot(s + d) * .5, p.z * .5) for p in (x, y, c)][::z])


def beyond(k, n):
    """everything past the two plains and the gorge's own walls, coarse: the gorge winding on, the country with its hills"""
    ys = [84, 90, 96, 103, 110, 118, 127, 137, 148, 160, 174, 190, 208, 228, 250, 270]; land_ = [5, 9, 13, 18, 30, 46, 61, 85, 110, 140, 175, 215, 265, 325, 390]; m = 22
    cells = []; tone = lambda x, y: ('hill', 'hay', 'ley', 'mead')[int(random.Random(f'{x // 52} {(y + 9 * math.sin(x * .02)) // 46}').random() * 4)]
    def tri(q, mt, flip):
        q = q[::-1] if flip else q; e = (Vector(q[2]) - Vector(q[0])).cross(Vector(q[3]) - Vector(q[1])); steep = abs(e.z) < .62 * e.length
        if mt == 'hill':          # one field, with a colour of its own
            c = sum((Vector(p) for p in q), Vector()) / 4; far = max(-c.x, c.x - L); w = min((Vector(q[i]) - Vector(q[i - 1])).length for i in range(4)); mt = 'hill' if w < 9 or c.z > 34 or far < 52 else tone(c.x, c.y); cells.append((q, mt, c, w))
        for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])): k.face(n, list(t), mt, [(p[0], p[1]) if mt != 'rock' and not steep else (along(p[1]) + p[2] * .1, p[2] + (p[0] - bend(p[1])) * .3) for p in t])
    for e in (-1, 1):                                   # up and down the stream
        for d, x in ((1, 0), (-1, L)):                # the bank at x looks toward d
            scrub = [] if d > 0 else scrub; rows = []; k2 = Kit(); gorge(k2, 'g', x, d); edge = sorted({tuple(p) for f in k2.q['g'] for p in f[0] if abs(p[1] - e * 85) < 1e-4}, key=lambda p: -p[2]); assert len(edge) == m + 1          # the cliffs go on from the very points where the gorge's walls end
            for y in ys:
                b = bend(y); back = min(5.5, (y - 30) * .10); g = min(1, (y - 84) / 25); w = min(1, max(0, (y - 185) / 85)); w = w * w * (3 - 2 * w)          # w: far off the cliff sinks into a green slope, so it has no cut end
                top = (land(x - d * 2, e * y) * min(1, max(0, y - 84) / 15) - .05) * (1 - w) + (DEEP + 3) * w; low = DEEP - 2.35
                def at(j):
                    z = top + (low - top) * j / m; v = (1 - w) ** 3; o = v * (swell(e * y, j / m, d) - back) + (1 - v) * (8 * j / m - back) + v * g * (5.5 * noise.noise(Vector((y * .037, z * .06, 11 * d + e))) + 2.4 * noise.noise(Vector((y * .1, z * .16, 5 * e)))) - 16 * w * (1 - j / m); return (x + b + d * o, e * y, z)
                rim = at(0)[0] - x - b; ground = lambda o: (land(x - d * o, e * y)) * (1 - w * math.exp(-o / 60)) + (DEEP + 3) * w * math.exp(-o / 60) - .12 * (y == 84)
                rows.append([(x - d * o + rim * max(0, 1 - o / 61) + b * max(0, 1 - o / 300), e * y, fade(x - d * o + b, e * y, ground(o))) for o in land_[::-1]] + (edge if y == ys[0] else [at(j) for j in range(m + 1)]))
            for row, y in zip(rows, ys):
                if y > 220: r_ = random.Random(f'{y}{x}{e}'); scrub += [(r_, (p[0], p[1], p[2] - .8)) for p in r_.sample([p for p in row[len(land_):] if DEEP + 2.5 < p[2] < DEEP + 26], 3 if y < 260 else 2)] if y < 265 else []
            under = [(p[0], p[1] - e * 4, p[2] - 3) for p in rows[0][:9]]          # the land behind the plain ends here with other points: each side reaches down under the other, so no sky shows between
            for i in range(8): tri([under[i], under[i + 1], rows[0][i + 1], rows[0][i]], 'hill', (d < 0) != (e < 0)); cells.pop()
            for a, b, y0_ in zip(rows, rows[1:], ys):
                if y0_ > 225:          # the low green end of the cliff in a few broad faces: narrow strips take the light in streaks
                    c0 = len(land_); flip = (d < 0) != (e < 0); uv = lambda p: (p[0] + p[2] * .6, p[1])
                    for i in list(range(c0, len(a) - 1, 6)):
                        o = min(i + 6, len(a) - 1)
                        for t in [(a[j], a[j + 1], b[i]) for j in range(i, o)][:None if y0_ < 240 else 0] + ([(a[o], b[o], b[i])] if y0_ < 240 else [(a[i], a[o], b[o]), (a[i], b[o], b[i])]): t = t[::-1] if flip else t; k.face(n, list(t), 'hill', [uv(p) for p in t])
                for i in range(len(land_) if y0_ > 225 else len(a) - 1): tri([a[i], a[i + 1], b[i + 1], b[i]], ('path' if i == len(land_) - 1 and y0_ < 130 else 'hill' if y0_ > 90 or i < len(land_) - 7 else 'grass') if i < len(land_) else 'hill' if y0_ > 225 else 'rock', (d < 0) != (e < 0))
        for r_, p in scrub: crown(k, n, p, r_.uniform(3.6, 5.6), r_.uniform(4.5, 7.5), r_)          # bushes and trees where the green slope comes down to the water, each on a point of the slope
        E_ = [(256, 0), (268, .10), (282, .32), (298, .62), (314, .85), (332, 1), (352, 1), (374, 1), (400, 1)]; xs_ = [bend(270) + L / 2 + u for u in (-440, -350, -290, -235, -185, -140, -100, -66, -33, 0, 33, 66, 100, 140, 185, 235, 290, 350)]          # a green slope closes the gorge where it swings out of sight
        C = lambda i, j: (xs_[i], e * E_[j][0], fade(xs_[i], E_[j][0], (DEEP + .3 if 2 < i < 16 else -4) + ((-DEEP if 2 < i < 16 else 4) + 30 + 26 * noise.noise(Vector((xs_[i] * .012, 7, e)))) * E_[j][1] + (6 * noise.noise(Vector((xs_[i] * .03, E_[j][0] * .03, 4))) if 0 < j else 0)))
        for j in range(len(E_) - 1):
            for i in range(len(xs_) - 1): tri([C(i, j), C(i + 1, j), C(i + 1, j + 1), C(i, j + 1)], 'hill', e < 0)
        for a, b in zip(ys, ys[1:]): q = [(bend(a) - 4, e * a, DEEP + .6), (L + 4 + bend(a), e * a, DEEP + .6), (L + 4 + bend(b), e * b, DEEP + .6), (bend(b) - 4, e * b, DEEP + .6)]; u = [(-4, e * a), (L + 4, e * a), (L + 4, e * b), (-4, e * b)]; k.face('water_gorge', q if e > 0 else q[::-1], 'water', u if e > 0 else u[::-1])
    xs = [61, 85, 110, 140, 150, 163, TUN, TUN + 1, 187, 200, 215, 235, 265, 300, 340, 390]; yy = [-88, -84, -60, -40, -30, -22, -14.9, -5.9, 9.1, 18.1, 25, 33, 45, 62, 84, 88]          # behind the plains
    for x, d in ((0, 1), (L, -1)):
        for a, b in zip(xs, xs[1:]):
            for u, v in zip(yy, yy[1:]): P = lambda s, y: (x - d * s, y, fade(x - d * s, y, land(x - d * s, y)) - 3 * (abs(y) > 86) - .12 * (s == 61) - .2 * (61 < s < TUN + .5 and -6 < y < 9.2)); None if a == TUN and u == -5.9 else tri([P(b, u), P(a, u), P(a, v), P(b, v)], 'path' if u == -5.9 and a < 85 else 'hill' if a > 70 else 'grass', d < 0)
        tunnel(k, n, x - d * TUN, d); a, b = sorted((x - d * FAR, x - d * (TUN + 13.5))); k.slab(n, a, b, -HALF - .6, TRACK + 1.18, -.03, 'ballast')
        for s in (-1, 1): y = TRACK + s * .755; k.box(n, a, b, y - .035, y + .035, -.03, .14, 'rusty', skip='-z -x +x', grain='x')
        for i in range(178): u = x - d * (FAR + .3 + i * .6875); k.box(n, u - .12, u + .12, TRACK - 1.08, TRACK + 1.08, -.03, .035, 'sleeper', skip='-z -y +y ' + ('-x' if d > 0 else '+x'), grain='y')

    # woods on the high ground, hedges between the fields, single trees in the hedges
    line_ = lambda c, o: abs(c.y - 1.6) < o and max(-c.x, c.x - L) < TUN + 6; woods = []; r = random.Random(11); ed = {}
    for i, (q, mt, c, w) in enumerate(cells):
        want = noise.noise(Vector((c.x * .010, c.y * .012, 21))) + (.16 if c.z > 14 else -.12) + r.uniform(-.1, .1)
        if want > .21 and math.hypot(c.x - L / 2, c.y) < 330 and w > 11 and not 222 < abs(c.y) < 262 and not line_(c, 26) and max(-c.x, c.x - L) > 20: woods.append(i); grove(k, n, q, i, 150. if (c - Vector((55, 0, 0))).length < 230 else 330.)
        for u, v in zip(q, q[1:] + q[:1]): ed.setdefault(tuple(sorted((tuple(round(e, 2) for e in u), tuple(round(e, 2) for e in v)))), []).append(i)
    trees = []; woods = set(woods); hedged = hedged_ = 0
    for (u, v), o in sorted(ed.items()):
        if len(o) != 2 or o[0] in woods or o[1] in woods or cells[o[0]][1] == cells[o[1]][1]: continue
        c = (Vector(u) + Vector(v)) / 2; l = (Vector(u) - Vector(v)).length
        if l < 20 or l > 75 or abs(u[2] - v[2]) > .2 * l or abs(c.y) > 222 or c.z > 40 or (c - Vector((55, 0, 0))).length > 262 or abs(c.y - 1.6) < (62 if max(-c.x, c.x - L) > 115 else 16) or max(-c.x, c.x - L) < 50 or 135 < max(-c.x, c.x - L) < 215 or (hedged_ := hedged_ + 1) % 2: continue
        if abs(c.y - 1.6) < 36 and max(-c.x, c.x - L) > 85: continue          # seen from the line it would stand on end beside the tunnel
        hedge(k, n, u, v, hedged); hedged += 1
        if r.random() < .62: trees.append(Vector(u).lerp(Vector(v), r.uniform(.2, .8)))
    print('WOODS', len(woods), 'HEDGES', hedged, 'TREES', len(trees))
    for i, c in enumerate(sorted(trees, key=lambda c: (c - Vector((55, 0, 0))).length)[:24]): q = r.uniform(3., 4.8); k.cyl(n, (c.x, c.y, c.z - .8), (c.x, c.y, c.z + q * 1.0), q * .13, 'frame', 5, caps=False); blob(k, n, (c.x, c.y, c.z + q * 1.55), (q * r.uniform(.95, 1.25), q * r.uniform(.95, 1.25), q * .92), 'tree', 200 + i, .22)
    # far ridges close the view all round, paler and bluer
    for ring, (R_, H_, s_) in enumerate(((470, 34, 5), (520, 62, 9))):
        N_ = 44; g = lambda i: (lambda a: (a, 14 + H_ * (.55 + .9 * noise.noise(Vector((math.cos(a) * 2.6, math.sin(a) * 2.6, s_))) + .3 * noise.noise(Vector((math.cos(a) * 8, math.sin(a) * 8, s_))))))(2 * math.pi * (i % N_) / N_)
        for i in range(N_): (a, h), (b, h2) = g(i), g(i + 1); P = lambda a, z, o: (L / 2 + (R_ + o) * math.cos(a), (R_ + o) * math.sin(a), z); [k.face(n, [P(a, z0 * h - 14 * (z0 == 0), o0), P(a, z1 * h, o1), P(b, z1 * h2, o1), P(b, z0 * h2 - 14 * (z0 == 0), o0)], 'ridge', [(a * R_, z0 * h * 2), (a * R_, z1 * h * 2), (a * R_ + 67, z1 * h2 * 2), (a * R_ + 67, z0 * h2 * 2)]) for z0, o0, z1, o1 in ((0, -60, .6, -28), (.6, -28, 1, 0))]


def tunnel(k, n, X, d):
    """the mouth of the tunnel: a wall of cut stone across the cutting, a ring of long stones round the arch, a dark barrel behind"""
    w, sp, m = 2.35, 3.1, 10; y0, y1, H_ = -8.4, 11.6, 9.9; A = [(TRACK + w * math.cos(math.pi * i / m), sp + w * math.sin(math.pi * i / m)) for i in range(m + 1)]; A = [(TRACK + w, -.1)] + A + [(TRACK - w, -.1)]
    def F(q, mt, want, uv):
        v = [Vector(p) for p in q]; q = q if (v[1] - v[0]).cross(v[2] - v[0]).dot(Vector(want)) > 0 else q[::-1]; k.face(n, q, mt, [uv(p) for p in q])
    at = lambda p, o=0: (X + d * o, p[0], p[1]); yz = lambda p: (p[1], p[2]); f = (d, 0, 0)
    F([at((TRACK + w, -.3)), at((y1, -.3)), at((y1, H_)), at((TRACK + w, H_))], 'block', f, yz); F([at((y0, -.3)), at((TRACK - w, -.3)), at((TRACK - w, H_)), at((y0, H_))], 'block', f, yz)
    for a, b in zip(A[1:-1], A[2:-1]): F([at(a), at((a[0], H_)), at((b[0], H_)), at(b)], 'block', f, yz)
    out = lambda p: (TRACK + (p[0] - TRACK) * 1.24, sp + (p[1] - sp) * 1.24) if p[1] >= sp else (TRACK + (p[0] - TRACK) * 1.24, p[1])
    for a, b in zip(A, A[1:]):
        o, c = out(a), out(b); F([at(a, .14), at(o, .14), at(c, .14), at(b, .14)], 'ring', f, yz); F([at(o, .14), at(o), at(c), at(c, .14)], 'ring', (0, (o[0] + c[0]) / 2 - TRACK, (o[1] + c[1]) / 2 - sp + .01), lambda p: (p[1] + p[2], p[0]))
        for g0, g1 in ((.14, -.9), (-.9, -14)): F([at(a, g0), at(b, g0), at(b, g1), at(a, g1)], 'block' if g0 > 0 else 'soot', (0, TRACK - (a[0] + b[0]) / 2, sp - .01 - (a[1] + b[1]) / 2), lambda p: (p[1] + p[2], p[0]))
    F([at((TRACK - w, -.1), -14), at((TRACK + w, -.1), -14), at((TRACK + w, 6), -14), at((TRACK - w, 6), -14)], 'soot', f, yz)
    a, b = sorted((X + d * .28, X - d * .9)); k.box(n, a, b, y0 - .15, y1 + .15, H_ - .05, H_ + .3, 'cope', grain='y')
    a, b = sorted((X + d * .16, X)); k.box(n, a, b, y0, y1, H_ - .75, H_ - .5, 'cope', grain='y')


def blob(k, n, c, s, mat, seed, rough_=.3, cut=-2.):
    """a rounded lump, 80 triangles: a boulder, or a tree far off"""
    if not BALL:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); BALL.extend([[v.co.copy() for v in f.verts] for f in bm.faces]); bm.free()
    P = lambda v: tuple(c[i] + s[i] * v[i] * (1 + rough_ * noise.noise(v * 1.4 + Vector((seed * 7.3, 0, 0))) * 1.6) for i in range(3))
    for t in BALL:
        if max(v.z for v in t) < cut: continue          # what is under the ground would only darken the rest
        q = [P(v) for v in t]; m = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[0])); a = max(range(3), key=lambda i: abs(m[i])); k.face(n, q, mat, [tuple(p[i] for i in range(3) if i != a) for p in q])


BALL = []


def rough(k, n, x, d):
    """what grows and lies on the plain: tufts of long grass, stones by the edge, a post and rail fence beside the line"""
    r = random.Random(5 + d); H = lambda X, y: lift_(X, y, x, d)
    mid = []
    for i in range(60):          # tufts stand in threes and fours
        u, y = 1.5 + 45 * r.random() ** 1.5, (-1) ** i * (5.6 + 34 * r.random() ** 1.8) + (3.4 if i % 2 == 0 else 0); X = x - d * u; z = H(X, y) - .03; s = r.uniform(.6, 1.25); a0 = r.random() * 6.3
        if i % 4 < 2: mid = (mid + [(u, y)])[-2:]
        else: u, y = mid[i % 2][0] + r.uniform(-.55, .55), mid[i % 2][1] + r.uniform(-.55, .55); X = x - d * u; z = H(X, y) - .03
        if x == 0 and X > -13 and 0 < y < 9.5: continue
        for j in range(8):
            a = a0 + j * .785 + r.uniform(-.3, .3); c, q = math.cos(a), math.sin(a); w, h, o = .019 * s, r.uniform(.12, .34) * s, r.uniform(.03, .15) * s; b = (X + c * .03, y + q * .03, z); t = (X + c * (o + .03), y + q * (o + .03), z + h); l, m = (b[0] - q * w, b[1] + c * w, z), (b[0] + q * w, b[1] - c * w, z)
            k.face(n, [l, m, t], 'blade', [(0, 0), (w * 2, 0), (w, h)]); k.face(n, [m, l, t], 'blade', [(0, 0), (w * 2, 0), (w, h)])
    for i in range(20):
        y = (-1) ** i * r.uniform(7, 44); X = x - d * r.uniform(1.0, 13); q = r.uniform(.18, .55)
        if x == 0 and 0 < y < 9.5: continue
        blob(k, n, (X, y, H(X, y) - q * .3), (q * 1.4, q, q * .75), 'rubble', 40 + i + 50 * d, .24)
    for i in range(13 if x else 12):          # low bushes toward the sides, thicker away from the line
        y = (-1) ** i * r.uniform(17, 60); X = x - d * r.uniform(3, 58); q = r.uniform(.6, 1.5); blob(k, n, (X, y, H(X, y) + q * .35), (q * r.uniform(1., 1.7), q * r.uniform(1., 1.5), q * .8), 'tree', 90 + i + 50 * d, .26, -.42)
    for y in (-8.2, 11.4):
        u = 3.
        while u < FAR - 1:
            X = x - d * u; z = H(X, y); k.box(n, X - .055, X + .055, y - .055, y + .055, z - .15, z + 1.12, 'fence', skip='-z', grain='z')
            if u + 2.9 < FAR: X2 = x - d * (u + 2.9); z2 = H(X2, y); [_bar(k, n, (X, y + .06, z + h + r.uniform(-.02, .02)), (X2, y + .06, z2 + h + r.uniform(-.02, .02)), .03, .10, 'fence') for h in (.52, .95)]
            u += 2.9


def river(k):
    """dark quick water down in the gorge; its movement is the page's shader"""
    k.face('water_gorge', [(-4, -84, DEEP + .6), (L + 4, -84, DEEP + .6), (L + 4, 84, DEEP + .6), (-4, 84, DEEP + .6)], 'water', [(-4, -84), (L + 4, -84), (L + 4, 84), (-4, 84)])


HX, HY = -7., 5.5                 # the hut's middle (b = -5.5 is y = +5.5)


def hut(k):
    """the toll-keeper's hut, 3 by 3 m: plank walls on a stone foot, tiled roof, stove pipe, a window and a door to the way"""
    n = 'hut'; k.node(n, (HX, HY, 0), dict(use='look', what='toll hut', light=1.5)); h, H, t = 1.5, 2.25, .09; z0 = .16
    k.box(n, HX - h - .08, HX + h + .08, HY - h - .08, HY + h + .08, -.2, z0 - .01, 'cope', skip='-z', grain='x'); k.slab(n, HX - h, HX + h, HY - h, HY + h, z0, 'boards')
    door = (HX - 1.05, HX - .15, z0, z0 + 1.95); win = (HX + .25, HX + 1.15, z0 + .95, z0 + 1.75); wy = (HY - .45, HY + .45, z0 + .95, z0 + 1.75); ze = z0 + H
    k.wall(n, 'x', HY - h, HY - h + t, HX - h, HX + h, z0, ze, 'hutwood', 'hutwood', [door, win], 'frame'); k.wall(n, 'x', HY + h - t, HY + h, HX - h, HX + h, z0, ze, 'hutwood', 'hutwood')
    k.wall(n, 'y', HX - h, HX - h + t, HY - h, HY + h, z0, ze, 'hutwood', 'hutwood'); k.wall(n, 'y', HX + h - t, HX + h, HY - h, HY + h, z0, ze, 'hutwood', 'hutwood', [wy], 'frame')
    for sx in (-1, 1):
        for sy in (-1, 1): k.box(n, *sorted((HX + sx * (h + .03), HX + sx * (h - .09))), *sorted((HY + sy * (h + .03), HY + sy * (h - .09))), z0 - .01, ze, 'frame', grain='z')
    sash(k, n, 'x', HY - h + .02, *win, 'cream', (2, 2), .05); sash(k, n, 'y', HX + h - .07, *wy, 'cream', (2, 2), .05)
    k.box(n, win[0] - .08, win[1] + .08, HY - h - .10, HY - h, win[2] - .05, win[2], 'frame', grain='x'); [k.box(n, a, a + .07, HY - h - .02, HY - h, door[2], door[3] + .07, 'frame', grain='z') for a in (door[0] - .07, door[1])]; k.box(n, door[0], door[1], HY - h - .02, HY - h, door[3], door[3] + .07, 'frame', grain='x')
    # roof, ridge along the way
    o, hr = .28, ze + 1.05; ym = HY
    for x, s in ((HX - h, -1), (HX + h, 1)): q = [(x, HY - h, ze), (x, HY + h, ze), (x, ym, hr)]; k.face(n, q if s > 0 else q[::-1], 'hutwood', [(p[2], p[1]) for p in (q if s > 0 else q[::-1])]); q = [(p[0] - s * t, p[1], p[2]) for p in q]; k.face(n, q[::-1] if s > 0 else q, 'hutwood')
    sl = 1.05 / h; LL = math.hypot(h + o, (h + o) * sl)
    for s in (-1, 1):
        e = (HY + s * (h + o), ze - o * sl); q = [(HX - h - o, *e), (HX + h + o, *e), (HX + h + o, ym, hr), (HX - h - o, ym, hr)]; up = [(a, b, c + .09) for a, b, c in q]; uv = [(q[0][0], 0), (q[1][0], 0), (q[1][0], LL), (q[0][0], LL)]
        k.face(n, up if s < 0 else up[::-1], 'tiles', uv if s < 0 else uv[::-1]); k.face(n, q[::-1] if s < 0 else q, 'hutwood', [(p[0], p[1]) for p in (q[::-1] if s < 0 else q)])
        w = [q[0], q[1], up[1], up[0]]; k.face(n, w if s < 0 else w[::-1], 'frame'); 
        for a, b, f in ((1, 2, 1), (3, 0, 1)): w = [q[a], q[b], up[b], up[a]]; k.face(n, w if s < 0 else w[::-1], 'frame', [(0, 0), (LL, 0), (LL, .09), (0, .09)])
    k.box(n, HX - h - o, HX + h + o, ym - .08, ym + .08, hr + .04, hr + .13, 'tiles', grain='x'); k.cyl(n, (HX + .8, HY + .8, z0), (HX + .8, HY + .8, hr + .55), .055, 'iron', 12); k.cyl(n, (HX + .8, HY + .8, hr + .55), (HX + .8, HY + .8, hr + .66), .11, 'iron', 12, .02)
    leaf(k, 'door_hut', (door[0], HY - h + t / 2, z0), door[1] - door[0], 1.94, dict(parent='hut', what='door of the toll hut'), 'paint', 1, 1)
    # a counter under the window, a shelf, hooks
    k.box(n, HX + .1, HX + h - t, HY - h + t, HY - h + .55, z0 + .82, z0 + .86, 'pine', grain='x'); k.box(n, HX + .12, HX + .17, HY - h + t, HY - h + .5, z0, z0 + .82, 'frame', grain='z'); k.box(n, HX - 1.2, HX + .4, HY + h - t - .22, HY + h - t, z0 + 1.45, z0 + 1.48, 'pine', grain='x')
    # board with the toll, beside the door
    k.box(n, HX - 1.44, HX - 1.16, HY - h - .035, HY - h, z0 + 1.1, z0 + 1.62, 'barwhite', skip='+y', grain='z')


def gate(k):
    """the bar across the way at a = -3: a tapered pole on an iron post with a stone for a counterweight"""
    n = 'gate'; x = -3.; y0 = HALF + .35; z = 1.05; k.box('bridge_0_55', x - .16, x + .16, y0 - .16, y0 + .16, -.2, 1.0, 'block', skip='-z', grain='z'); k.node(n, (x, y0, z), dict(use='open', joint='hinge', axis=[1, 0, 0], closed_deg=0, open_deg=78, what='bar gate'))
    m = 12; a, b = y0 + 1.1, -HALF + .1
    for i in range(m): u, v = a + (b - a) * i / m, a + (b - a) * (i + 1) / m; r = lambda q: .068 - .028 * (a - q) / (a - b); k.cyl(n, (x, u, z), (x, v, z), r(u), 'barwhite' if i % 2 else 'barblack', 12, r(v), caps=i in (0, m - 1))
    k.box(n, x - .17, x + .17, y0 + .72, y0 + 1.12, z - .42, z - .08, 'rubble', grain='x'); [k.box(n, x - .025, x + .025, u - .02, u + .02, z - .1, z + .08, 'iron') for u in (y0 + .8, y0 + 1.04)]; k.cyl(n, (x - .2, y0, z), (x + .2, y0, z), .03, 'iron', 10)
    p = 'bridge_0_55'; k.box(p, x - .09, x + .09, -HALF - .08, -HALF + .12, -.1, .98, 'frame', skip='-z', grain='z'); [k.box(p, x + d * .09 - .02, x + d * .09 + .02, -HALF - .06, -HALF + .10, .98, 1.16, 'iron') for d in (-1, 1)]


def cards(k):
    """the game they left: two hands of cards and a heap on the table before the hut"""
    r = random.Random(11); tx, ty, z = HX + 1.45, HY - 2.28, .805
    for c, (dx, dy, a, m) in enumerate(((-.27, .04, 1.5, 5), (.27, -.03, -1.6, 5), (.02, .02, .3, 9))):
        for i in range(m):
            t = a + (i - m / 2) * (.16 if c < 2 else .9) + r.uniform(-.1, .1); x, y = tx + dx + math.cos(t + 1.57) * .05 * (c < 2) + r.uniform(-.03, .03) * (c == 2), ty + dy + math.sin(t + 1.57) * .05 * (c < 2) + r.uniform(-.03, .03) * (c == 2); zz = z + .0012 * (i + 1)
            R = lambda u, v, e=0: (x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t), zz + e); w, h = .031, .044; k.face('hut', [R(-w, -h), R(w, -h), R(w, h), R(-w, h)], 'card')
            for u, v in ((-.4, .5), (.4, -.5), (0, 0)): k.face('hut', [R(w * u - .005, h * v - .006, .0005), R(w * u + .005, h * v - .006, .0005), R(w * u + .005, h * v + .006, .0005), R(w * u - .005, h * v + .006, .0005)], 'ink')


def dress(f, mat):
    for i, (t, s) in enumerate((('TOLL', .085), ('FOOT  1', .046), ('HORSE  2', .046), ('CART  4', .046), ('TRAIN  40', .046))): f.letters(t, (HX - 1.30, HY - 1.5 - .0355, .16 + 1.55 - (0 if not i else .035 + i * .085)), s, mat('ink'), 'outside')
    P = f.put; r = random.Random(2)
    # the card table in front of the hut: two chairs, cards, a lantern, a jug
    tx, ty = HX + 1.45, HY - 2.28; P('round_wooden_table_01', (tx, ty, 0), 20, 'outside', 1500, .8); P('painted_wooden_chair_01', (tx - .75, ty + .1, 0), 95, 'outside', 1100, .85); P('painted_wooden_chair_01', (tx + .78, ty - .1, 0), -80, 'outside', 1100, .85)
    P('Lantern_01', (HX + 1.1, HY - 1.5 + .35, .16 + .86), 30, 'outside', 1500); P('ceramic_pot', (HX - .8, HY + 1.28, .16 + 1.48), 0, 'outside', 600, .5); P('jug_01', (HX - .2, HY + 1.28, .16 + 1.48), 60, 'outside', 600, .8); P('wooden_stool_01', (HX + .75, HY - .55, .16), 10, 'outside', 1500); P('wooden_bucket_01', (HX - 1.75, HY - 1.2, 0), 10, 'outside', 900, .85)


def build():
    k = Kit(); k.round = dict(cope=.025, ring=.02, frame=.007, barwhite=.004, pine=.006); k.node('bridge_0_55', (0, 0, 0), dict(what='near half', light=1.1)); k.node('bridge_55_110', (55, 0, 0), dict(what='far half', light=.8)); k.node('arches_0_55', (0, 0, 0), dict(what='arches and piers of the near half', light=.3, parent='bridge_0_55')); k.node('arches_55_110', (55, 0, 0), dict(what='arches and piers of the far half', light=.25, parent='bridge_55_110')); half(k, 'bridge_0_55', 0, 55); half(k, 'bridge_55_110', 55, L)
    # the way in front of the bridge
    n = 'bridge_0_55'; k.slab(n, -12, 0, TRACK + 1.34, HY + 2.4, 0, 'setts'); k.slab(n, -12, 0, -HALF - .6, TRACK + 1.18, 0, 'ballast'); k.box(n, -12, 0, TRACK + 1.18, TRACK + 1.34, -.003, .05, 'cope', grain='x', skip='-z +x'); rails(k, n, -12, 0)
    # the land on both sides, the line running on through it, the river below
    k.node('plain_near', (0, 0, 0), dict(what='land behind your edge', light=.07)); k.node('plain_far', (L, 0, 0), dict(what='land behind the far edge', light=.07)); plain(k, 'plain_near', 0, 1); plain(k, 'plain_far', L, -1); rough(k, 'plain_near', 0, 1); rough(k, 'plain_far', L, -1); river(k); k.node('far_land', (0, 0, 0), dict(what='the country beyond', light=.045)); beyond(k, 'far_land')
    for m, a, b in (('plain_near', -FAR, -12), ('plain_far', L, L + FAR)): k.slab(m, a, b, -HALF - .6, TRACK + 1.18, -.004, 'ballast'); rails(k, m, a, b, True); k.box(m, a, b, -HALF - .9, -HALF - .6, -.3, -.004, 'path', skip='-z -x +x', grain='x'); k.slab(m, a, b, TRACK + 1.18, TRACK + 1.5, -.012, 'path')
    k.box(n, -12, 0, HY + 2.4, HY + 2.56, -.3, .02, 'cope', skip='-z', grain='x'); k.box(n, -12.16, -12, TRACK + 1.34, HY + 2.56, -.3, .02, 'cope', skip='-z', grain='y')
    k.node('broken_near', (55, 0, 30), dict(shift=[0, 0, -30], what='torn end, hidden until the bridge has fallen', hidden=1)); broken(k, 'broken_near', 55, 1); k.node('broken_far', (L, 0, 30), dict(shift=[0, 0, -30], what='torn masonry left in the far cliff, hidden until the bridge has fallen', hidden=1)); torn_far(k, 'broken_far')
    for m in ('broken_near', 'broken_far'): k.q[m] = [([Vector((p[0], p[1], p[2] + 30)) for p in f[0]], *f[1:]) for f in k.q[m]]          # built and lit up in the open air, `shift` brings it down: it would lay black shadows on the whole bridge
    k.node('gorge_near', (0, 0, 0), dict(what='wall of the gorge', light=.10)); k.node('gorge_far', (L, 0, 0), dict(what='wall of the gorge', light=.10)); gorge(k, 'gorge_near', 0, 1); gorge(k, 'gorge_far', L, -1); hut(k); cards(k); gate(k)
    # plain boxes that stop feet and camera
    for r_, a, b in (('bridge_0_55', 0, 55), ('bridge_55_110', 55, L)):
        k.col(r_, a, b, -WO, WO, -1, 0)
        for s in (-1, 1): k.col(r_, a, b, *sorted((s * HALF, s * WO)), 0, 1.0)
    k.col('bridge_0_55', -12, 0, -HALF - .6, HY + 2.4, -1, 0); k.col('plain_near', -FAR, 0, -40, 40, -1.2, -.07); k.col('plain_far', L, L + FAR, -40, 40, -1.2, -.07); t = .1; h = 1.5; z0 = .16; H = z0 + 2.25; k.col('hut', HX - h, HX + h, HY - h, HY + h, 0, z0); k.col('hut', HX - h, HX + h, HY + h - t, HY + h, z0, H); k.col('hut', HX - h, HX + h, HY - h, HY + h, H, H + .8)
    for x in (HX - h, HX + h - t): k.col('hut', x, x + t, HY - h, HY + h, z0, H)
    for a, b in ((-h, -1.05), (-.15, h)): k.col('hut', HX + a, HX + b, HY - h, HY - h + t, z0, H)
    k.col('door_hut', HX - 1.05, HX - .15, HY - h, HY - h + .06, z0, z0 + 1.95); k.col('hut', HX + 1.0, HX + 1.9, HY - 2.73, HY - 1.83, 0, .8); k.col('gate', -3.1, -2.9, -HALF + .1, HALF + .5, .9, 1.15); k.col('bridge_0_55', -3.16, -2.84, HALF + .19, HALF + .51, 0, 1.05)
    return k


if __name__ == '__main__':
    out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); k = build(); mat = scan_materials(os.environ.get('TEX', '/tmp/w5/phtex'), TABLE); root, made = k.build(mat); root.name = 'bridge'
    f = Furnish(os.environ.get('PH', '/tmp/w5/ph'), os.environ.get('SACKS', ''), root, k); f.white = .33; dress(f, mat)
    tri = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in made.items()}; print('TRIS', sum(tri.values()), tri); sc = bpy.context.scene
    sc['tw_lamps'] = '[]'; sc['tw_black'] = .05; sc['tw_sheets'] = '["rock"]'; sc['tw_movers'] = json.dumps({n: 'outside' for n in tri}); sc['tw_blocks'] = json.dumps([[-300, 400, -300, 300, -48, DEEP, .16, .17, .16]])
    if out.endswith('.glb'): bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_yup=True)
    else: bpy.ops.wm.save_as_mainfile(filepath=out)
