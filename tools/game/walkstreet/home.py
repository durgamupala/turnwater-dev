"""The outside of the player's own house: python3 home.py puts it into WORK/town.blend (every other piece stays as it is), then bake.py home, pack.py home, lamps.py. town.py builds it too.
Holes for door and windows are where game/src/next/house.ts has them, and stay open: the rooms behind are the game's own. The upper floor is closed, nobody goes there.
u = s - 8 along the street, v = height over the paving's zero, front plane at w = -7.37."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
X, Z0, LEN, DEEP, FLOOR, UP, TOP = 7.37, 8.02, 11.96, 9.1, .30, 3.36, 6.55
# middle, width, from, to (over the rooms' floor): see WIN and DOOR in house.ts, which counts from the middle of the house
FRONT = [(2.23, 1.6, .8, 2.3), (6.43, 1.66, .9, 2.42), (9.68, 1.7, .8, 2.3)]; DOOR = (4.78, .985, 0., 2.095); BACK = [(3.78, 1.9, 1.12, 2.32), (9.68, 1.3, 1.25, 2.3)]
OVER = [(2.23, .95), (5.6, .95), (9.68, .95)]; OVER_BACK = [(3.78, .95), (9.68, .95)]; WALL, ROOF, SHUT = 'homewall', 'roof2', 'paint0'
SIZE['homewall'] = SIZE['wall3']; MA['homewall'] = surf('homewall', 'worn_plaster_wall', SIZE['wall3'][1], (1.62, 1.46, 1.20), .3)  # looked after: lighter, less dirt than next door

def skin(g, holes, top=TOP):
    """a wall with holes from u = 0 to LEN: strips beside, under and over each hole, and the sides of the hole"""
    def quad(a, b, c, d):
        if c - a > .001 and d - b > .001: g.face([(a, 0, b), (c, 0, b), (c, 0, d), (a, 0, d)], WALL)
    for low, high, row in ((0, UP, [h for h in holes if h[2] < UP]), (UP, top, [h for h in holes if h[2] >= UP])):
        at = 0
        for u, w, a, b in sorted(row): deep = .26 if w == DOOR[1] else .17; l, r = u - w / 2, u + w / 2; quad(at, low, l, high); quad(l, low, r, a); quad(l, b, r, high); at = r; [g.face(q, WALL) for q in ([(l, 0, a), (l, -deep, a), (l, -deep, b), (l, 0, b)], [(r, 0, b), (r, -deep, b), (r, -deep, a), (r, 0, a)], [(l, 0, b), (l, -deep, b), (r, -deep, b), (r, 0, b)], [(r, 0, a), (r, -deep, a), (l, -deep, a), (l, 0, a)])]
        quad(at, low, LEN, high)

def stones(g, top, front=True):
    dc = DOOR[0]
    for a, b in ((0, dc - .78), (dc + .78, LEN)) if front else ((0, LEN),): g.box(((a + b) / 2, .04, .22), (b - a, .14, .50), 'stone')
    n = 9
    for i in range(n): g.box(((i + .5) * LEN / n, .04, UP), (LEN / n - .008, .13, .17), 'trim')  # the band between the floors, stone by stone
    g.box((LEN / 2, .10, top - .10), (LEN + .1, .30, .20), 'trim'); g.box((LEN / 2, .20, top + .06), (LEN + .2, .50, .11), 'trim')
    for e in (0, 1):
        for k in range(int(top / .42)): w = .44 if k % 2 else .28; g.box((e * LEN + (.5 - e) * w, .02, .42 * k + .2), (w, .1, .37), 'trim')

def shutters(g, u, w, a, b, turn):
    for e in (-1, 1):
        c = Matrix.Rotation(turn[0 if e < 0 else 1] * e, 3, 'Z'); sw = w / 2 + .02 if w < 1.2 else .52; cc = Vector((u + e * (w / 2 + .05), .06, (a + b) / 2)) + c @ Vector((e * sw / 2, 0, 0)); g.box(cc, (sw, .045, b - a), SHUT.replace('paint', 'slat'), c)
        for y in (a + .22, b - .22): g.box((u + e * (w / 2 + .08), .035, y), (.16, .03, .035), 'iron')

def frame_of(g, u, w, a, b, wide=.13):
    """dressed stones round a hole: sill, two sides, and a lintel in three pieces with a key stone"""
    g.box((u, .06, a - .06), (w + .42, .28, .12), 'step')
    for e in (-1, 1): h = (b - a) / 3; [g.box((u + e * (w / 2 + wide / 2 + (.03 if k % 2 else 0)), .015, a + h * (k + .5)), (wide + (.06 if k % 2 else 0), .07, h - .008), 'trim') for k in range(3)]
    s = (w + 2 * wide - .26) / 2; [g.box((u + e * (.13 + s / 2), .02, b + .11), (s, .08, .22), 'trim') for e in (-1, 1)]; g.box((u, .035, b + .13), (.25, .12, .30), 'step')

def front():
    g = MB(); g.X = frame(-1, X, Z0); g.front = True; low = [(u, w, a + FLOOR, b + FLOOR) for u, w, a, b in FRONT]; d = (DOOR[0], DOOR[1], FLOOR - .03, DOOR[3] + FLOOR); high = [(u, w, 4.12, 5.62) for u, w in OVER]
    skin(g, low + [d] + high); stones(g, TOP)
    for (u, w, a, b), t in zip(low, ((.0, .10), (.06, .0), (.0, .16))): frame_of(g, u, w, a, b)
    for (u, w, a, b), t in zip(low, ((.02, None), (None, None), (None, .1))):  # where there is room beside a window it has its shutter
        for e, q in ((-1, t[0]), (1, t[1])):
            if q is not None: c = Matrix.Rotation(q * e, 3, 'Z'); g.box(Vector((u + e * (w / 2 + .2), .09, (a + b) / 2)) + c @ Vector((e * .39, 0, 0)), (.78, .045, b - a), SHUT.replace('paint', 'slat'), c)
    for (u, w, a, b), t in zip(high, ((0, .3), (0, 0), (.12, 0))): window(g, u, a, w, b - a, False, False, SHUT); shutters(g, u, w, a, b, t)
    # boxes for flowers, on iron brackets
    for u, a in ((low[0][0], low[0][2]), (low[2][0], low[2][2])): g.box((u, .30, a - .10), (1.36, .24, .22), 'wood'); [g.box((u + e * .5, .17, a - .24), (.03, .30, .03), 'iron') for e in (-1, 1)]
    # the door: worn stones round it, two steps, a small roof on wooden arms, a lamp
    u, w, a, b = d
    for e in (-1, 1): [g.box((u + e * (w / 2 + .11 + (.04 if k % 2 else 0)), .03, a + .03 + (k + .5) * .42), (.22 + (.08 if k % 2 else 0), .12, .41), 'trim') for k in range(5)]
    g.box((u, .04, b + .13), (w + .60, .15, .26), 'step'); g.box((u, .36, FLOOR - .20), (1.7, .76, .34), 'step'); g.box((u, .93, FLOOR - .32), (2.2, .40, .30), 'step')
    y0, y1, z1, z0, W_ = .02, .86, 3.22, 2.86, 1.02; tilt = math.hypot(y1 - y0, z1 - z0)
    n = 5
    for i in range(n): p, q = u - W_ + 2 * W_ * i / n, u - W_ + 2 * W_ * (i + 1) / n; g.face([(p, y1, z0), (q, y1, z0), (q, y0, z1), (p, y0, z1)][::-1], ROOF, [(p, 0), (q, 0), (q, tilt), (p, tilt)][::-1])
    g.face([(u - W_, y1, z0 - .05), (u + W_, y1, z0 - .05), (u + W_, y0, z1 - .05), (u - W_, y0, z1 - .05)], 'pale')
    g.box((u, y1 - .01, z0 - .035), (2 * W_ + .02, .05, .10), 'wood'); r = Matrix.Rotation(-math.atan2(z1 - z0, y1 - y0), 3, 'X')
    for e in (-1, 1):
        g.box((u + e * (W_ - .02), (y0 + y1) / 2, (z0 + z1) / 2 - .045), (.05, tilt, .11), 'wood', r); g.box((u + e * .86, .05, 2.72), (.09, .09, .84), 'wood'); g.box((u + e * .86, .42, 2.80), (.08, .80, .08), 'wood')
        g.box((u + e * .86, .34, 2.56), (.07, .72, .07), 'wood', Matrix.Rotation(math.radians(40), 3, 'X'))
    g.box((u - 1.30, .05, 2.42), (.09, .03, .20), 'iron'); g.box((u - 1.30, .15, 2.50), (.03, .20, .03), 'iron'); g.box((u - 1.30, .24, 2.30), (.13, .13, .22), 'leaded'); g.box((u - 1.30, .24, 2.43), (.19, .19, .04), 'iron'); g.box((u - 1.30, .24, 2.18), (.15, .15, .03), 'iron')
    g.front = False; return g

def rest(g):
    """roof, gables and the wall to the yard"""
    GW_[0] = 'wall2'; R.seed(808); b = len(g.f); cyl = g.cyl; g.cyl = lambda a, c, r0, r1, m, n=14: cyl(*((q[0], q[1], q[2] - .08) for q in (a, c)), r0, r1, m, n) if m == ROOF else cyl(a, c, r0, r1, m, n)  # the ridge lies in its bed
    roof(g, LEN, TOP, DEEP, 3.3, ROOF, 1); del g.cyl
    for i in range(b, len(g.f)):  # the gables look away from the middle of the house
        if i in g.__dict__.get('sure', ()): continue
        q = [Vector(g.v[j]) for j in g.f[i]]; n = newell(q).normalized()
        if abs(n.y) > .95:
            c = -sum(p.y for p in q) / len(q); g.__dict__.setdefault('sure', set()).add(i); now = -n.y * (-1 if g.X.determinant() < 0 else 1)
            if now * (1 if c > Z0 + LEN / 2 else -1) < 0: g.f[i] = g.f[i][::-1]
def deep_back():
    """the side toward the yard, in the same depth: the kitchen's window and a small one below, two bedrooms above, a rain pipe into its box, wires for a climbing rose"""
    import random, deep, deep_home, deep_more as more
    k = MB(); k.X = Matrix(((0, -1, 0, -(X + DEEP - .02)), (-1, 0, 0, -Z0), (0, 0, 1, 0), (0, 0, 0, 1))); k.sure = set(); r = random.Random(88); t = deep_home.Tools(kit, k, r); G = 3.42; foot = .55; low_ = [(u - w / 2, u + w / 2, a + FLOOR, e + FLOOR) for u, w, a, e in BACK]; high = [(u - w / 2, u + w / 2, 4.12, 5.52) for u, w in OVER_BACK]
    t.around(0, LEN, foot - .08, TOP + .22, low_ + high, 0, 'wall5'); t.plaster(.30, LEN - .30, foot + .02, G - .02, [(*x, .15) for x in low_], 'wall2', .86, 3.1, C=.14); t.plaster(.30, LEN - .30, G + .2, TOP - .14, [(*x, .13) for x in high], 'wall2', .74, 5.7, C=.14)
    for x0, x1, v0, v1 in low_:
        for x, e in ((x0, 1), (x1, -1)): t.q([(x, .03, v0), (x, -.17, v0), (x, -.17, v1), (x, .03, v1)], 'ashlar', (e, 0, 0))
        t.q([(x0, .03, v1), (x1, .03, v1), (x1, -.17, v1), (x0, -.17, v1)], 'ashlar', (0, 0, -1)); t.q([(x0, .03, v0), (x1, .03, v0), (x1, -.17, v0 + .01), (x0, -.17, v0 + .01)], 'ashlar', (0, 0, 1))
    t.q([(.02, -.44, G - .3), (LEN - .02, -.44, G - .3), (LEN - .02, -.44, TOP + .1), (.02, -.44, TOP + .1)], 'dark', (0, 1, 0))
    dressed(t, low_)
    for i, x in enumerate(high): deep_home.window(t, *x, {**deep_home.DEFAULT, 'frame': 'stones', 'window': 'casement', 'shutters': ''}, 'glass', i, 'paint0'); more.boards(t, *x, 'paint0', lost=(1,) if i else ())
    t.moulding([(.03, G), (.09, G + .03), (.10, G + .13), (.0, G + .19)], 0, LEN, 'ashlar', 1.2)
    for e in (0, 1):
        v = .5; i = 0
        while v < TOP - .5: hh = r.uniform(.33, .47); long = (.56 if i % 2 else .34) + r.uniform(-.05, .05); k.box((e * LEN + (.5 - e) * long, .0, v + hh / 2), (long, .15 + r.uniform(-.02, .02), hh - .014), 'ashlar'); v += hh; i += 1
    n = 13; [k.box((LEN * (i + .5) / n, .0, foot / 2), (LEN / n - .004, .17 + r.uniform(-.006, .01), foot), 'trim') for i in range(n)]; t.moulding([(.085, foot - .005), (.10, foot + .01), (.02, foot + .075)], 0, LEN, 'trim', 1.6)
    import rear; rear.eaves(t, LEN, TOP)
    px = 6.75; k.cyl((px, .56, TOP - .30), (px, .15, TOP - .75), .042, .042, 'iron', 8); k.cyl((px, .15, TOP - .71), (px, .15, .30), .045, .045, 'iron', 8); k.cyl((px, .15, .32), (px, .36, .14), .045, .048, 'iron', 8); [k.cyl((px, .15, v), (px, .15, v + .06), .058, .058, 'iron', 8) for v in (1.3, 3.0, 4.7)]
    return k
def back():
    if os.environ.get('DEEP'): return deep_back()
    k = MB(); k.X = Matrix(((0, -1, 0, -(X + DEEP - .02)), (-1, 0, 0, -Z0), (0, 0, 1, 0), (0, 0, 0, 1))); k.front = True
    low = [(u, w, a + FLOOR, e + FLOOR) for u, w, a, e in BACK]; high = [(u, w, 4.12, 5.62) for u, w in OVER_BACK]; skin(k, low + high); stones(k, TOP, False)
    for u, w, a, e in low: frame_of(k, u, w, a, e)
    for u, w, a, e in high: window(k, u, a, w, e - a, False, False, SHUT); shutters(k, u, w, a, e, (.0, .1))
    return k

LOOK = dict(coat='wall2', wear=.16, tone=(1.14, 1.06, .92), bays=3, w=.98, tall=.84, jamb='stone', top='lintel', sash='two', shut=True, lost=(9, 9, 9), corner='stone', eaves='rafters', rise=3.5, dorm=[(.30, .24), (.72, .24)], hood='gable', chim=.90, sink=0., paint=(.075, .14, .115), trim=(.085, .13, .095))
def dressed(t, W_):
    g, r = t.g, t.r
    for x0, x1, v0, v1 in W_:  # long and short stones, a lintel in three with its keystone, a sill that throws the rain off
        hh = v1 - v0; c = (x0 + x1) / 2
        for e, x in ((-1, x0), (1, x1)):
            for i in range(4): L_ = .30 if i % 2 else .19; g.box((x + e * L_ / 2, .012, v0 + hh * (i + .5) / 4), (L_, .10 + r.uniform(-.004, .006), hh / 4 - .007), 'ashlar')
        s_ = (x1 - x0 + .5) / 2 - .13
        for e in (-1, 1): g.box((c + e * (.13 + s_ / 2), .012, v1 + .14), (s_ - .004, .10, .28), 'ashlar')
        g.box((c, .03, v1 + .155), (.255, .14, .33), 'ashlar'); t.moulding([(.02, v0 - .17), (.10, v0 - .15), (.17, v0 - .09), (.19, v0 - .085), (.19, v0 - .02), (-.05, v0 + .012)], x0 - .2, x1 + .2, 'ashlar', 3)
def low(t, q, H):
    """the ground floor of the player's house in the depth of deep.py: brick, a coat of plaster, dressed stones; the openings are where the rooms have them, and stay open"""
    import deep_more as more
    g = t.g; r = t.r; G = 3.55; foot = .62; u, w, a, b = DOOR[0], DOOR[1], FLOOR - .03, DOOR[3] + FLOOR; W_ = [(c - w_ / 2, c + w_ / 2, v0 + FLOOR, v1 + FLOOR) for c, w_, v0, v1 in FRONT]; d0, d1 = u - w / 2, u + w / 2
    t.around(0, LEN, foot - .08, G + .02, W_ + [(d0, d1, 0, b)], 0, 'wall5'); t.plaster(.30, LEN - .30, foot + .02, G - .03, [(d0, d1, 0, b, .26)] + [(*x, .15) for x in W_], 'wall2', 1.0, 8.4, C=.12)
    for x0, x1, v0, v1, D in [(*x, .17) for x in W_] + [(d0, d1, a, b, .26)]:
        for x, e in ((x0, 1), (x1, -1)): t.q([(x, .03, v0), (x, -D, v0), (x, -D, v1), (x, .03, v1)], 'ashlar', (e, 0, 0))
        t.q([(x0, .03, v1), (x1, .03, v1), (x1, -D, v1), (x0, -D, v1)], 'ashlar', (0, 0, -1)); t.q([(x0, .03, v0), (x1, .03, v0), (x1, -D, v0 + .01), (x0, -D, v0 + .01)], 'ashlar', (0, 0, 1))
    dressed(t, W_)
    for (x0, x1, v0, v1), T in zip(W_, ((.05, None), (None, None), (None, .10))):  # a shutter where there is room for one, on its pins
        for e, x, k in ((-1, x0, T[0]), (1, x1, T[1])):
            if k is None: continue
            c = Matrix.Rotation(k * e, 3, 'Z'); g.box(Vector((x + e * .03, .125, (v0 + v1) / 2)) + c @ Vector((e * .39, 0, 0)), (.78, .045, v1 - v0), 'slat0', c); [g.box((x + e * .12, .155, v0 + (v1 - v0) * y), (.24, .02, .035), 'iron') for y in (.2, .8)]
    for x0, x1, v0, v1 in (W_[0], W_[2]): c = (x0 + x1) / 2; g.box((c, .30, v0 - .10), (1.36, .24, .22), 'wood'); [g.box((c + e * .5, .17, v0 - .24), (.03, .30, .03), 'iron') for e in (-1, 1)]
    e0, e1 = d0 - .30, d1 + .30  # the foot of big stones, its sloping top; a grating over the cellar
    for x, y in ((0, e0), (e1, LEN)):
        k = max(1, round((y - x) / .85)); c = [x + (y - x) * (i + (r.uniform(-.12, .12) if 0 < i < k else 0)) / k for i in range(k + 1)]; [g.box(((p + q_) / 2, .0, (foot - .1) / 2), (q_ - p - .003, .17 + r.uniform(-.006, .010), foot + .1), 'trim') for p, q_ in zip(c, c[1:])]; t.moulding([(.085, foot - .005), (.10, foot + .01), (.02, foot + .075)], x, y, 'trim', 1.6)
    for e, x in ((-1, d0), (1, d1)):  # the door between stones, under a cut lintel; two worn steps
        for k in range(5): L_ = .30 if k % 2 else .22; g.box((x + e * L_ / 2, .03, a + .02 + (k + .5) * (b - a) / 5), (L_, .14 + r.uniform(-.004, .006), (b - a) / 5 - .007), 'ashlar')
    g.box((u, .035, b + .15), (w + .62, .15, .30), 'ashlar'); g.box((u, .05, b + .165), (.26, .17, .36), 'ashlar'); g.box((u, .36, FLOOR - .20), (1.7, .76, .34), 'step'); g.box((u, .95, .085), (2.26, .50, .15), 'step')  # the lower one lies over the place where the ground was kept dark by it
    y0, y1, z1, z0, O = .02, .92, 3.32, 2.92, 1.06; at = lambda x, k, up: (x, y1 + (y0 - y1) * k, z0 + (z1 - z0) * k + up)  # a small tiled roof on wooden arms
    more.tiles(t, at, u - O, u + O, 4, 'roof2', (0, .4, .9), w=.24); t.q([at(u - O, 0, -.05), at(u + O, 0, -.05), at(u + O, 1, -.05), at(u - O, 1, -.05)], 'wood', (0, -.3, -1)); t.moulding([(.0, z1 + .0), (.10, z1 + .02), (.02, z1 + .09)], u - O, u + O, 'ashlar', 1.1)
    tilt = math.hypot(y1 - y0, z1 - z0); rot = Matrix.Rotation(-math.atan2(z1 - z0, y1 - y0), 3, 'X'); g.box((u, y1 - .01, z0 - .045), (2 * O + .02, .05, .12), 'wood')
    for e in (-1, 1):
        g.box((u + e * (O - .02), (y0 + y1) / 2, (z0 + z1) / 2 - .055), (.05, tilt, .12), 'wood', rot); x = u + e * .90; g.box((x, .06, 2.74), (.10, .10, .90), 'wood'); g.box((x, .44, 2.84), (.09, .84, .09), 'wood'); g.box((x, .055, 2.27), (.13, .12, .05), 'wood')
        for i in range(4): p, k = [(.08 + .60 * math.sin(f), 2.38 + .44 * (1 - math.cos(f))) for f in (i * PI / 8, (i + 1) * PI / 8)]; m_ = Vector((x, (p[0] + k[0]) / 2, (p[1] + k[1]) / 2)); g.box(m_, (.07, math.hypot(k[0] - p[0], k[1] - p[1]) + .02, .075), 'wood', Matrix.Rotation(math.atan2(k[1] - p[1], k[0] - p[0]), 3, 'X'))  # bent arms
    x = u - 1.30; g.box((x, .05, 2.42), (.09, .03, .20), 'iron'); g.box((x, .15, 2.50), (.03, .20, .03), 'iron'); g.box((x, .24, 2.30), (.13, .13, .22), 'leaded'); g.box((x, .24, 2.43), (.19, .19, .04), 'iron'); g.box((x, .24, 2.18), (.15, .15, .03), 'iron'); [g.box((x + i * .07, .24 + j * .07, 2.30), (.014, .014, .24), 'iron') for i in (-1, 1) for j in (-1, 1)]
def build():
    if os.environ.get('DEEP'):
        import deep
        a = deep.house(kit, dict(row='near', s=-1, x=X, z=Z0, L=LEN, fh=2.65, floors=2, deep=DEEP, k=0, shop=False, roof=ROOF, look=LOOK, ground=low), None); deep.MARKS[-1]['piece'] = 'home'; return a + [back().done('hb')]
    g = front(); rest(g); k = back(); return [g.done('hf'), k.done('hb')]
def solid():
    """something that keeps sun and sky out while baking: the closed upper floor, and the rooms below, set back from the holes"""
    m = MB(); x = -(X + DEEP / 2); m.box(W(x, (UP + TOP) / 2 - .02, Z0 + LEN / 2), (DEEP - (1.3 if os.environ.get('DEEP') else .7), LEN - .1, TOP - UP + .3), 'dark'); m.box(W(x, 1.5, Z0 + LEN / 2), (DEEP - 1.6, LEN - .3, 3.0), 'dark'); m.box(W(-X - .30, FLOOR + 1.05, Z0 + DOOR[0]), (.05, 1.0, 2.1), 'paint0'); m.box(W(x, .13, Z0 + LEN / 2), (DEEP - .5, LEN - .1, .3), 'dark'); return m.done('inside_home')
def eyes(): return [W(x, y, z) for x in (-17.2, -18.5, -20.5) for z in range(8, 21, 2) for y in (1.0, 1.7)] + [W(x, y, z) for z in range(-8, 50, 3) for x in (-6.2, -5.8, -2.5, 2.5, 6.2) for y in (.7, 1.7, 3.2)] + [W(x, y, z) for x in (-9, -14, -18, -22, -28) for z in (9, 14, 19, 21.4) for y in (.9, 1.7, 2.8)] + [W(-8.2, 1.9, Z0 + u) for u in (2.2, 4.8, 6.4, 9.7)] + [W(-15.6, 1.9, Z0 + u) for u in (3.8, 9.7)]
def dens(c, n): return (1.5 if c.z < 3.4 else .95) * (.5 if n.z < -.5 else 1) if c.x > -8.5 else .55 if c.z < 6.6 else .45

if __name__ == '__main__':
    import bpy
    bpy.ops.wm.open_mainfile(filepath=WORK + 'town.blend')
    kit.sc = bpy.context.scene; kit.O = bpy.data.objects;
    for k in list(MA):
        if bpy.data.materials.get(k): MA[k] = bpy.data.materials[k]
        else: del MA[k]
    if 'wood' not in MA: MA['wood'] = surf('wood', 'weathered_planks', 1.4, (.9, .72, .55), .4, .01)  # nobody used it before
    if 'homewall' not in MA: MA['homewall'] = surf('homewall', 'worn_plaster_wall', SIZE['wall3'][1], (1.62, 1.46, 1.20), .3)
    plain_photos()
    for n in ('home', 'inside_home', 'hf', 'hb'):
        if n in kit.O: bpy.data.objects.remove(kit.O[n])
    parts = build(); solid(); bpy.context.view_layer.update(); F = gather(parts); [bpy.data.objects.remove(o) for o in parts]
    other = []
    for o in kit.O:
        if o.type == 'MESH' and o.name not in ('goods', 'home', 'inside_home', 'yard', 'fallen', 'gate', 'shut', 'inside_shut'): other += [([o.matrix_world @ o.data.vertices[i].co for i in p.vertices], '', None, 0) for p in o.data.polygons]
    must = {i for i, q in enumerate(F) if min(p.z for p in q[0]) > TOP - .5 and newell(q[0]).length > .012 and newell(q[0]).normalized().x > -.25 or q[1] == 'dark' and newell(q[0]).length > 16 or newell(q[0]).normalized().x < -.5 and newell(q[0]).length > .4 and min(p.x for p in q[0]) < -X - DEEP + .3} if os.environ.get('DEEP') else ()  # the roof is seen from far away, wherever one stands
    if os.environ.get('DEEP'): import deep; j = json.load(open(WORK + 'deep_marks.json')); json.dump([m for m in j if m['piece'] != 'home'] + deep.MARKS, open(WORK + 'deep_marks.json', 'w'))
    S_ = 1024; f = tidy(F, eyes(), other, must=must); o = mesh('home', f); o['fine'] = pack(o, S_, dens); o['pic'] = S_; bpy.ops.wm.save_as_mainfile(filepath=WORK + 'town.blend', compress=False)
