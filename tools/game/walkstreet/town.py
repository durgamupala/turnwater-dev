"""Builds every piece of the walkable street, leaves out what nobody can see, lays out the light pictures: python3 town.py -> WORK/town.blend. Then bake.py <piece>, then pack.py <piece>."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from plan import *
import home
DEEP = os.environ.get('DEEP')  # the trial: one house and its piece of road in real depth (deep.py), a piece of its own
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
PIC = dict(church=1024, far=2048, near=2048, back=1024, shut=512, ground=2048, walls=512, yard=512, fallen=512, gate=1024, home=1024); LOOSE = ('yard', 'fallen')  # these two take each other's place
if DEEP: import kit, deep, rear, bram; PIC['deep'] = PIC['far2'] = 2048; PIC['rear'] = PIC['bram'] = 1024
def back_frame(s, x, z0): return Matrix(((0, s, 0, x), (-1, 0, 0, -z0), (0, 0, 1, 0), (0, 0, 0, 1)))  # a wall that looks the other way: out is away from the street
def sign(g, u, k):
    """a painted board on two hangers, with the trade cut out of thin metal: key, boot, mug, clock"""
    y, z = .7, 2.86; g.box((u, y, z), (.045, .66, .5), f'paint{k % 4}'); [g.box((u, y + e * .24, z + .345), (.016, .016, .2), 'iron') for e in (-1, 1)]
    for e in (-1, 1): g.box((u, y, z + e * .25), (.066, .72, .045), 'pale'); g.box((u, y + e * .335, z), (.066, .045, .46), 'pale')
    disc = lambda b, c, r, m, w=.032: g.cyl((u - w, y + b, z + c), (u + w, y + b, z + c), r, r, m, 14); bar = lambda b, c, wb, wc, m='brass', w=.064: g.box((u, y + b, z + c), (w, wb, wc), m)
    if k % 4 == 0: disc(-.15, 0, .085, 'brass'); disc(-.15, 0, .045, f'paint{k % 4}', .034); bar(.06, 0, .27, .034); bar(.13, -.045, .03, .08); bar(.18, -.04, .03, .07)
    elif k % 4 == 1: bar(-.06, .05, .13, .24); bar(.03, -.1, .3, .09); bar(-.09, -.16, .09, .04, 'iron'); bar(-.06, .165, .15, .03, 'iron')
    elif k % 4 == 2: bar(-.03, -.02, .2, .26); disc(.1, -.01, .08, 'brass', .026); disc(.1, -.01, .05, f'paint{k % 4}', .028); bar(-.03, .125, .22, .04, 'pale')
    else: disc(0, 0, .19, 'brass'); disc(0, 0, .165, 'pale', .036); bar(0, .06, .018, .12, 'iron', .08); bar(.045, 0, .09, .018, 'iron', .08)
def dwelling(h, backside):
    s, X, z0, L_ = h['s'], abs(h['x']), h['z'], h['L']; R.seed(int(z0 * 100) + 7 * s); bays = max(2, round(L_ / 2.5)); door = R.randrange(bays); GW_[0] = h['wall']
    n = int(z0 * 10) + 7 * s; VAR.update(style=(0, 2, 3, 1, 0, 1, 3, 2)[(h['k'] * 3 + int(z0 / 7) + (s > 0)) % 8], w=(1., .9, 1.1, .96)[n % 4], h=(1., 1.08, .94, 1.04, 1.1)[n % 5], seed=n)  # no two neighbours have the same windows
    g = MB(); g.X = frame(s, X, z0); g.front = True; top = facade(g, L_, h['floors'], h['fh'], bays, h['wall'], door, h['shop'], h['k']); g.front = False; b = len(g.f); roof(g, L_, top, h['deep'], R.uniform(3.2, 4.2), h['roof'], h['dorm'])
    for i in range(b, len(g.f)):  # the two end walls look away from the middle of the house
        if i in g.sure: continue
        q = [Vector(g.v[j]) for j in g.f[i]]; n = newell(q).normalized()
        if abs(n.y) > .95:
            c = -sum(p.y for p in q) / len(q); out = 1 if c > z0 + L_ / 2 else -1; now = -n.y * (-1 if g.X.determinant() < 0 else 1); g.sure.add(i)
            if now * out < 0: g.f[i] = g.f[i][::-1]
            g.m[i] = g.mi('stone' if int(z0) % 3 == 1 else 'wall5')  # side walls were never plastered
    if h['shop']:
        for b in (door - 1, door + 1):
            if 0 <= b < bays:
                u = (b + .5) * L_ / bays; c = 'cloth1' if h['k'] % 2 else 'cloth2'; w = 2.4
                awning(g, u, w, c)
        u = (door + .5) * L_ / bays + .9; g.box((u, .55, 3.3), (.04, 1.1, .04), 'iron'); sign(g, u, h['k'] + int(z0))
    out = [g.done('h')]
    if backside: g = MB(); g.X = back_frame(s, s * (X + h['deep'] + .02), z0); g.front = True; facade(g, L_, h['floors'], h['fh'], max(2, bays - 1), h['wall'], R.randrange(2), False, h['k'] + 1); out.append(g.done('h'))
    return out
def back_of(h):
    """the plain side of a far house that looks at the back lane, for a house whose front is made by deep.py"""
    s, X, z0, L_ = h['s'], abs(h['x']), h['z'], h['L']; R.seed(int(z0 * 100) + 7 * s); GW_[0] = h['wall']; n = int(z0 * 10) + 7 * s; VAR.update(style=(0, 2, 3, 1, 0, 1, 3, 2)[(h['k'] * 3 + int(z0 / 7) + (s > 0)) % 8], w=(1., .9, 1.1, .96)[n % 4], h=(1., 1.08, .94, 1.04, 1.1)[n % 5], seed=n)
    g = MB(); g.X = back_frame(s, s * (X + h['deep'] + .02), z0); g.front = True; facade(g, L_, h['floors'], h['fh'], max(2, round(L_ / 2.5) - 1), h['wall'], R.randrange(2), False, h['k'] + 1); return [g.done('h')]
INSIDE = {'': MB(), '_shut': MB()}  # what nobody sees is left out, back walls and all: without something solid in every house the sun would shine through it from behind and out of its windows
P_ = {k: [] for k in PIC}; P_['church'] = [church(.2, END)]
for h in rows():
    if DEEP and h['look']: k = ('near' if h['z'] < 38 else 'deep') if h['row'] == 'near' else ('far' if h['z'] < 29 else 'far2'); P_[k] += deep.house(kit, h, sign) + (back_of(h) if h['row'] == 'far' else []); deep.MARKS[-1]['piece'] = k; P_['rear'] += rear.rear(kit, h) if h['row'] == 'near' else []
    else: P_[h['row']  if h['row'] != 'shop' else 'back'] += dwelling(h, h['row'] == 'far')
    if DEEP and h['look']: t_ = 3.55 + (h['floors'] - 1) * h['fh'] + (.35 if h['look'].get('eaves') == 'gable' else .9); INSIDE[''].box(W(h['s'] * (abs(h['x']) + 1.3 + (h['deep'] - 1.7) / 2), t_ / 2, h['z'] + h['L'] / 2), (h['deep'] - 1.7, h['L'] - .5, t_), 'dark'); continue
    INSIDE['_shut' if h['row'] == 'shut' else ''].box(W(h['x'] + h['s'] * (.34 + h['deep'] - .34) / 2 + h['s'] * .17, (h['floors'] * h['fh'] + .3) / 2, h['z'] + h['L'] / 2), (h['deep'] - .68, h['L'] - .1, h['floors'] * h['fh'] + .3), 'dark')
INSIDE[''].box(W(3.4, 5.5, END + 9.5), (10.2, 16.5, 11), 'dark'); [v.done('inside' + k) for k, v in INSIDE.items()]
# the ground: stones on road and lanes, laid flat; slabs and kerbs along the houses, broken where a lane or the player's path goes out
def flat(x0, x1, z0, z1, y, m, n=6.):
    g = MB(); nx, nz = max(1, round((x1 - x0) / n)), max(1, round((z1 - z0) / n))
    for i in range(nx):
        for j in range(nz): a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz; g.face([W(a, y, c), W(b, y, c), W(b, y, d), W(a, y, d)], m)
    return g.done('g')
MA['mud'] = surf('mud', 'brown_mud_leaves_01', 2., (.95, .85, .75), .3); SIZE['mud'] = ('brown_mud_leaves_01', 2., False)
G = P_['ground']; G += [flat(-5.6, 5.6, -9, END - 1, 0, 'ground', 4.)] + [flat(5.6, BACK[0] + .02, a - .3, b + .3, 0, 'ground', 4.) for a, b in CUT] + [flat(BACK[0] - .02, BACK[1], YARD, B1, 0, 'ground', 4.), flat(*BACK, -9, B0 - .34, 0, 'ground', 4.), flat(*BACK, B1, B1 + 10, 0, 'ground', 4.), flat(5.5, BACK[0] + .3, -9, B0 - .3, -.012, 'mud', 4.), flat(BACK[1] - .3, BACK[1] + 4, -9, B0, -.012, 'mud', 4.)]
G += [flat(-12, -5.6, *PATH, 0, 'mud', 3.), flat(-15, -5.6, END - 3.2, END + 6, 0, 'ground', 4.), flat(5.6, 15, END - 3.2, END + 6, 0, 'ground', 4.)]
G += [flat(HALF + 8.4, BACK[0], a, b, .004, 'mud', 4.) for a, b in ((B0, CUT[0][0]), (CUT[0][1], CUT[1][0]), (CUT[1][1], B1))] + [flat(BACK[1], BACK[1] + 12.4, *PLOT, 0, 'mud', 4.), flat(BACK[1] - .03, BACK[1] + .8, B0, B1, .002, 'mud', 6.)] + [flat(-30, -HALF, 2, 22.7, -.01, 'mud', 4.), flat(-15.7, -5.5, -9, -6.9, -.01, 'mud', 4.)] + [flat(*x, -9, END - 3, .03, 'mud', 8.) for x in ((-7.2, -5.5), (5.5, 7.2))]
R.seed(9); g = MB()
for s in (-1, 1):
    z = -9.
    while z < END - 3:
        L_ = R.uniform(.9, 1.5); e = min(z + L_, END - 3); gone = any(a - .1 < (z + e) / 2 < b + .1 for a, b in (CUT if s > 0 else (PATH,)))
        if not gone: g.box(W(s * (HALF - 1.4), PAVE / 2 - .1, (z + e) / 2), (.26, e - z - .012, PAVE + .2 + R.uniform(-.012, .012)), 'kerb'); [g.box(W(s * (HALF - 1.27 + q * .72 + .36), PAVE / 2 - .1, (z + e) / 2), (.71, e - z - .014, PAVE + .2 + R.uniform(-.008, .004)), f'slab{R.choice((0, 0, 1, 2))}') for q in range(3)]
        z = e
G.append(g.done('g'))
# walls that close the place: brick with a coping, posts at the ends
g = MB()
def wall(z0, z1, x0, x1, h):
    g.box(W((x0 + x1) / 2, h / 2 - .035, (z0 + z1) / 2), (abs(x1 - x0), z1 - z0, h + .07), 'wall5'); lx, lz = abs(x1 - x0), z1 - z0; n = max(1, round(max(lx, lz) / 1.1))
    for i in range(n): t = (i + .5) / n; c = ((x0 + x1) / 2, h + .05, z0 + lz * t) if lz > lx else (min(x0, x1) + lx * t, h + .05, (z0 + z1) / 2); g.box(W(*c), (lx + .12, lz / n - .01, .1) if lz > lx else (lx / n - .01, lz + .12, .1), 'trim')
T = .34; wall(-9.4, -9, -15.6, BACK[1] + 4, 2.7); wall(-9.4, B0, BACK[1] + 4, BACK[1] + 4 + T, 2.7); wall(-9.4, B0, -15.6 - T, -15.6, 2.7); wall(END - 2.2, END + 1, -HALF - 5, -HALF + .4, 2.6); wall(END - 2.2, END + 2.6, HALF - .4, HALF + 5, 2.6)
wall(B0 - T, B0, HALF + 8, GAP[0], 2.4); wall(B0 - T, B0, GAP[1], BACK[1] + 4, 2.4); wall(B0, SHOP[0], BACK[1], BACK[1] + T, 2.1); wall(PLOT[0], PLOT[1], BACK[1] + 12, BACK[1] + 12 + T, 2.1)
for a, c in ((YARD, 9.3), (17.2, CUT[0][0]), (CUT[0][1], 40.), (41.5, CUT[1][0])): wall(a, c, BACK[0] - T, BACK[0], 1.9)
R.seed(31)
for x, z, y, sx, sz, sy in ((24.6, -8.4, 0, 1.1, .6, .5), (25.7, -8.3, 0, .8, .7, .45), (24.9, -8.4, .5, 1., .55, .42), (25.9, -6.9, 0, .6, 1.2, .5), (12.2, -8.7, 0, .9, .45, .4)): g.box(W(x, y + sy / 2 - .01, z), (sx, sz, sy), 'step', Matrix.Rotation(R.uniform(-.12, .12), 3, 'Z'))  # what the masons left
P_['walls'] = [g.done('w')]
floor = lambda: flat(BACK[0] - .02, BACK[1], B0 - .36, YARD, 0, 'ground', 2.2)
g = MB(); wall(B0 - T, B0, *GAP, 2.4); wall(B0, YARD, BACK[0] - T, BACK[0], 1.9); P_['yard'] = [g.done('y'), floor()]
# the same after the shell: teeth of brick left and right, heaps beside the way, single stones in it
g = MB(); wall(B0, YARD, BACK[0] - T, BACK[0], 1.9); zc = B0 - T / 2
for side, x0 in ((1, GAP[0]), (-1, GAP[1])):
    x = x0
    for h in (2.36, 2.36, 2.0, 1.52, 1.36, .9, .62, .3): w = R.uniform(.12, .19); [g.box(W(x + side * w / 2, h_ / 2 - .01, zc + k * T / 4), (w + .004, T / 2, h_), 'wall5') for k, h_ in ((-1, h + R.uniform(-.14, .06)), (1, h + R.uniform(-.14, .06)))]; x += side * w
def lump(x, z, y, s, m): g.box(W(x, y, z), (s * R.uniform(.8, 1.5), s * R.uniform(.7, 1.1), s * R.uniform(.45, .8)), m, Matrix.Rotation(R.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(R.uniform(-.5, .5), 3, 'X') @ Matrix.Rotation(R.uniform(-.4, .4), 3, 'Y'))
for cx, cz, rad, top, n in ((18.75, -4.5, 1.0, .62, 46), (22.0, -4.35, 1.0, .7, 46), (18.7, -6.1, .9, .42, 26), (22.1, -6.2, .9, .45, 26)):
    ring = lambda k, q: W(cx + math.cos(q) * rad * k * (1 + .16 * math.sin(3 * q + cx)), top * max(0, 1 - k) ** .8 * .72 - .01, cz + math.sin(q) * rad * k * .9)
    for k0, k1 in ((0, .4), (.4, .75), (.75, 1.05)):
        for i in range(10):
            a, b = i * PI / 5, (i + 1) * PI / 5; q = [ring(k0, a), ring(k1, a), ring(k1, b), ring(k0, b)] if k0 else [ring(0, 0), ring(k1, a), ring(k1, b)]; q = q[::-1] if newell(q).z < 0 else q; g.__dict__.setdefault('sure', set()).add(len(g.f)); g.face(q, 'slab0')
    for i in range(n): q, k = R.uniform(0, 2 * PI), R.random() ** .6; lump(cx + math.cos(q) * rad * k * 1.1, cz + math.sin(q) * rad * k, top * max(0, 1 - k) ** .8 * .72 + .05, R.uniform(.12, .34), 'wall5' if R.random() < .8 else 'step')
for i in range(34): lump(R.uniform(19.2, 21.6), R.uniform(-7.2, -2.6), .03, R.uniform(.05, .12), 'wall5')
for x, z in ((19.5, -3.4), (21.4, -3.1), (19.3, -6.9)): g.box(W(x, .06, z), (.9, .44, .1), 'trim', Matrix.Rotation(R.uniform(0, 3), 3, 'Z') @ Matrix.Rotation(.1, 3, 'X'))  # its coping
P_['fallen'] = [g.done('f'), floor()]
VAR.update(style=0, w=1., h=1., calm=1)  # the gate and your own house stay as they were drawn
# the way to the bridge: a narrow house across the end of the back lane, an arch under it, a dark passage behind
g = MB(); X0, LG = 15., 7.9; R.seed(66); UP = 3.75; g.X = Matrix(((1, 0, 0, X0), (0, 1, 0, -B1), (0, 0, 1, 0), (0, 0, 0, 1))); g.front = True; a0, a1 = BACK[0] - X0, BACK[1] - X0; ac = (a0 + a1) / 2; RA = (4 + 1.1 ** 2) / 2.2; low = 3.1 - RA; N_ = 14
arc = [(ac + (a1 - a0) / 2 * math.sin(k) / math.sin(math.asin(2 / RA)), low + RA * math.cos(k)) for k in (math.asin(2 / RA) * (2 * i / N_ - 1) for i in range(N_ + 1))]
def quad(p, q, m): g.face([(p[0], 0, p[1]), (q[0], 0, p[1]), (q[0], 0, q[1]), (p[0], 0, q[1])], m)
quad((0, 0), (a0, UP), 'wall5'); quad((a1, 0), (LG, UP), 'wall5')
for (u, v), (u2, v2) in zip(arc, arc[1:]):
    g.face([(u, 0, v), (u2, 0, v2), (u2, 0, UP), (u, 0, UP)], 'wall5')
    for d0, d1 in ((0, 2), (2, 5), (5, 10)): g.face([(u, -d0, v), (u, -d1, v), (u2, -d1, v2), (u2, -d0, v2)], 'wall5')
for d0, d1 in ((0, 2), (2, 5), (5, 10)): g.face([(a0, -d0, 0), (a0, -d1, 0), (a0, -d1, arc[0][1]), (a0, -d0, arc[0][1])], 'wall5'); g.face([(a1, -d1, 0), (a1, -d0, 0), (a1, -d0, arc[0][1]), (a1, -d1, arc[0][1])], 'wall5')
g.face([(a0, -10, 0), (a1, -10, 0), (a1, -10, 3.2), (a0, -10, 3.2)], 'dark')
for i in range(15): k = math.asin(2 / RA) * (2 * (i + .5) / 15 - 1); g.box((ac + (RA + .17) * math.sin(k), .03, low + (RA + .17) * math.cos(k)), (.30, .16 if i != 7 else .24, .36 if i != 7 else .46), 'step', Matrix.Rotation(k, 3, 'Y'))
for u, e in ((a0, -1), (a1, 1)):
    for i in range(5): g.box((u + e * (.2 if i % 2 else .14), .02, .2 + i * .4), (.4 if i % 2 else .28, .1, .37), 'step')
quad_top = MB(); quad_top.X = g.X @ Matrix.Translation((0, 0, UP)); quad_top.front = True; GW_[0] = 'wall1'; top = facade(quad_top, LG, 1, 2.9, 3, 'wall1', 3, False, 2); quad_top.front = False; b = len(quad_top.f); roof(quad_top, LG, top, 9., 3.2, 'roof2', 1)
for i in range(b, len(quad_top.f)):  # its gables look away from its middle
    if i in quad_top.sure: continue
    q = [Vector(quad_top.v[j]) for j in quad_top.f[i]]; n = newell(q).normalized()
    if abs(n.x) > .95:
        quad_top.sure.add(i)
        if n.x * (sum(p.x for p in q) / len(q) - X0 - LG / 2) < 0: quad_top.f[i] = quad_top.f[i][::-1]
g.box((ac, .10, 3.52), (2.5, .05, .36), 'pale'); [g.box((ac + e * 1.12, .13, 3.52), (.05, .02, .40), 'iron') for e in (-1, 1)]
P_['gate'] = [g.done('g'), quad_top.done('gt')]
tx = bpy.data.curves.new('words', 'FONT'); tx.body = 'To the bridge'; tx.size = .30; tx.align_x = 'CENTER'; tx.align_y = 'CENTER'; tx.resolution_u = 2; tx.font = bpy.data.fonts.load(FONT); wo = O.new('words', tx); sc.collection.objects.link(wo); bpy.context.view_layer.update(); wm = bpy.data.meshes.new_from_object(wo.evaluated_get(bpy.context.evaluated_depsgraph_get()))
g = MB(); g.X = Matrix(((1, 0, 0, X0), (0, 1, 0, -B1), (0, 0, 1, 0), (0, 0, 0, 1))); 
for p in wm.polygons:  # seen from the lane, w runs to the left
    q = [(ac - wm.vertices[v].co.x, .15, 3.52 + wm.vertices[v].co.y) for v in p.vertices]; q = q if newell([Vector(a) for a in q]).y > 0 else q[::-1]; g.__dict__.setdefault('sure', set()).add(len(g.f)); g.face(q, 'dark')
P_['gate'].append(g.done('w')); bpy.data.objects.remove(wo)
INSIDE['gate'] = MB(); INSIDE['gate'].box(W(X0 + LG / 2, 5.3, B1 + 4.6), (LG - .1, 7.9, 2.9), 'dark'); INSIDE['gate'].box(W(X0 + 1.6, 1.8, B1 + 5), (3.1, 9.4, 3.5), 'dark'); INSIDE['gate'].done('inside_gate')
# where eyes can be: the street, the lanes, your yard, the bakery's roof
eyes = [W(x, y, z) for z in range(-8, 74, 4) for x in (-6.2, -2.5, 2.5, 6.2) for y in (.7, 1.7, 3.2)] + [W(x, y, z) for z in (68, 70.5, 72.) for x in (-8.5, -6, -3.5, -1, 2, 5, 8.5) for y in (.9, 1.7, 3.2)]
eyes += [W(x, y, (a + b) / 2 + q) for a, b in CUT for x in (8, 11, 14, 17) for y in (.9, 2.6) for q in (-1.5, 1.5)] + [W(x, y, z) for z in range(-4, 66, 3) for x in (18.9, 20.4, 22.) for y in (.8, 2.6)] + [W(x, 7.9, z) for x in (12, 14, 16.2) for z in (9.8, 12.8, 15.8)] + [W(x, y, z) for x in (-9, -14, -22, -28) for z in (9, 14, 21) for y in (1.6, 2.8)] + [W(x, 1.6, z) for x in (25, 30, 34) for z in (25, 29, 33.5)]
eyes += [W(x, y, z) for x in (19, 21.8) for z in (58, 62, 65.5, 69, 72.5) for y in (.9, 1.7, 2.7)]
eyes += [W(x, y, z) for x in range(7, 26, 3) for z in (-8.3, -7.6) for y in (.9, 1.7, 2.8)] + [W(x, y, z) for x in (16.4, 19, 21.8, 24.5) for z in (-6.2,) for y in (.9, 1.7, 2.8)] + [W(x, 1.7, -8) for x in (-9, -12, -15)]
eyes += home.eyes(); eyes += [W(x, y, z) for x in (-15.5, -19, -23, -29) for z in (3, 9, 15, 21.5) for y in (1.2, 2.4)] if DEEP else []
_b = set(O); bpy.ops.import_scene.gltf(filepath=WORK + 'bakery_grey.glb'); bak = MB()  # the bakery's box model from its makers: only its outside
for q in [q for q in O if q not in _b]:
    if q.type == 'MESH' and not q.name.startswith('col') and (q.name.startswith(('outside', 'glass_outside')) or 'door' in q.name): X_ = Matrix.Translation(W(HALF, PAVE, 12.8)) @ Matrix.Rotation(-PI / 2, 4, 'Z') @ q.matrix_world; [bak.face([X_ @ q.data.vertices[v].co for v in p.vertices], 'wall0') for p in q.data.polygons]
for q in [q for q in O if q not in _b]: bpy.data.objects.remove(q)
print('bakery', len(bak.f), [round(min(v[i] for v in bak.v), 1) for i in range(3)], [round(max(v[i] for v in bak.v), 1) for i in range(3)]); bak = bak.done('bakery'); bpy.context.view_layer.update()
if DEEP: bram.strip(bak); P_['bram'] = bram.build()  # its front in real depth, a piece of its own that goes when the bakery goes
P_['home'] = home.build(); home.solid(); far = MB(); far.box(W(0, -.6, 40), (300, 300, .9), 'mud'); far = far.done('beyond')
F = {k: gather(v) for k, v in P_.items()}; F['church'] = [([Vector((p.x, p.y, max(p.z, 0))) for p in P], *r) for P, *r in F['church'] if max(p.z for p in P) > .001]; rest = gather([bak, far]); [bpy.data.objects.remove(o) for v in P_.values() for o in v]
for k in ('ground', 'yard', 'fallen'): F[k] = [(P[::-1] if m in ('mud', 'ground') and newell(P).z < 0 else P, m, uv, 1 if m in ('mud', 'ground') else sure) for P, m, uv, sure in F[k]]  # earth looks up, also where a slab lies on it
if DEEP:  # the road before it: a crown, gutters, hollows
    up_ = lambda x, z: deep.road(x, z) * deep.smooth(-9, -5, z) * deep.smooth(74, 70, z)
    open(WORK + 'road.bin', 'wb').write(bytes(int(round(max(-.127, min(.127, up_(-5.5 + i * .25, -9 + j * .5) if abs(i - 22) < 22 else -.04)) * 1000)) & 255 for j in range(169) for i in range(45)))  # the same for feet and things: millimetres, every quarter metre across, every half along
    out = []
    for q in F['ground']:
        P, m = q[0], q[1]; x0, x1, z0, z1 = min(p.x for p in P), max(p.x for p in P), min(-p.y for p in P), max(-p.y for p in P)
        if m != 'ground' or x0 < -5.7 or x1 > 5.7: out.append(q); continue
        nx, nz = round((x1 - x0) / .28), round((z1 - z0) / .5); up = lambda x, z: deep.road(x, z) * deep.smooth(-9, -5, z) * deep.smooth(74, 70, z) if abs(x) < 5.59 else -.04
        for i in range(nx):
            for j in range(nz): a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz; out.append(([W(a, up(a, c), c), W(b, up(b, c), c), W(b, up(b, d), d), W(a, up(a, d), d)], m, None, 1))
    F['ground'] = [(P[::-1] if q[0] == 'ground' and newell(P).z < 0 else P, *q) for P, *q in out]
# looking round from every such place: whatever a look meets first must stay, however little of it shows
_v, _t, _of = [], [], []
for k, v in [q for q in F.items() if q[0] not in LOOSE] + [('', rest)]:
    for i, q in enumerate(v): b = len(_v); _v += q[0]; _t.append(tuple(range(b, b + len(q[0])))); _of.append((k, i))
_tree = BVHTree.FromPolygons(_v, _t); MUST = {k: set() for k in PIC}; rr = random.Random(1)
for e in eyes:
    for _ in range(700):
        h = _tree.ray_cast(e, Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, .5))))
        if h[2] is not None and _of[h[2]][0]: MUST[_of[h[2]][0]].add(_of[h[2]][1])
# and once more on the empty plot, where the bakery stood: from day 5 on you walk there between the neighbours' bare side walls
_v, _t, _of = [], [], []
for k, v in [q for q in F.items() if q[0] not in LOOSE and q[0] != 'bram']:
    for i, q in enumerate(v): b = len(_v); _v += q[0]; _t.append(tuple(range(b, b + len(q[0])))); _of.append((k, i))
_tree = BVHTree.FromPolygons(_v, _t); PLOT = 0
for e in [W(x, y, z) for x in (4.5, 7.4, 9.5, 12, 14.5, 17, 19.5) for z in (9.9, 11.5, 13, 14.5, 15.8) for y in (.5, 1.65, 3.)]:
    for _ in range(1500):
        h = _tree.ray_cast(e, Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, .6))))
        if h[2] is not None and _of[h[2]][1] not in MUST[_of[h[2]][0]]: MUST[_of[h[2]][0]].add(_of[h[2]][1]); PLOT += 1
print('kept for the empty plot', PLOT)
for i, q in enumerate(F['ground']):
    if q[1] == 'mud' or (q[1].startswith('slab') and newell(q[0]).normalized().z > .9 and all(8 < -p.y < 17.5 and 5 < p.x < 7.8 for p in q[0])): MUST['ground'].add(i)  # the pavement before the bakery is bare once the bakery is gone
for k in LOOSE: MUST[k] = set(range(len(F[k])))
if DEEP:
    json.dump(deep.MARKS, open(WORK + 'deep_marks.json', 'w')); json.dump(deep.BOARDS, open(WORK + 'boards.json', 'w'))
    for k in ('near', 'deep', 'far', 'far2', 'home', 'rear', 'bram'):
        MUST[k] |= {i for i, q in enumerate(F[k]) if q[1] == 'wall5' and newell(q[0]).length > .6 and abs(newell(q[0]).normalized().y) > .7 and -q[0][0].y < 26 and q[0][0].x < 0}
        tops = [(m['z'], m['top']) for m in deep.MARKS if m['piece'] == k]; high = lambda P: any(z[0] - .3 < -P[0].y < z[1] + .3 and min(p.z for p in P) > t - .5 for z, t in tops)
        MUST[k] |= {i for i, q in enumerate(F[k]) if q[1].startswith(('roof', 'ashlar', 'wall5', 'wood', 'dark')) and newell(q[0]).length > .012 and newell(q[0]).normalized().x * (1 if k in ('near', 'deep', 'home', 'rear') else -1) * (-1 if k == 'rear' else 1) > -.25 and high(q[0])}  # roofs, their dormers and gables: seen from far away between other things, wherever one stands
        MUST[k] |= {i for i, q in enumerate(F[k]) if q[1].startswith(('wall', 'stone')) and abs(newell(q[0]).normalized().x) > .9 and any(3.25 < p.z < 3.9 for p in q[0]) and all(abs(abs(p.x) - 6.75) < .3 or abs(abs(p.x) - 7.4) < .3 for p in q[0])}  # the wall behind the band over the ground floor: a look from below finds the slits there
        MUST[k] |= {i for i, q in enumerate(F[k]) if q[1] == 'dark' and newell(q[0]).length > 16}  # the darkness behind a front
    MUST['bram'] |= bram.must(F['bram'])
only = sys.argv[1:] or list(PIC); tot = 0
door = W(-3.7, 1.5, 74)
def dens(k):
    if k == 'home': return home.dens
    if k == 'bram': return bram.dens
    if k == 'church': return lambda c, n: max(.32, min(1.6, 1.5 - (c - door).length * .062)) * (1 if n.z > -.2 else .5)
    if k in ('ground', 'walls', 'yard', 'fallen'): return lambda c, n: 1.
    return lambda c, n: (1.35 if c.z < 3.3 else .8 if c.z < 6.8 else .5) * (.5 if n.z < -.5 else 1)
bpy.ops.wm.save_as_mainfile
for k in PIC:
    print('---', k); f = tidy(F[k], eyes, [q for j, v in F.items() if j != k and j not in LOOSE for q in v] + rest, must=MUST[k]) if k in only else [(P, m, uv, newell(P).normalized()) for P, m, uv, _ in F[k] if newell(P).length > 1e-6]
    o = mesh(k, f); tot += sum(len(q[0]) - 2 for q in f)
    if k in only: o['fine'] = pack(o, PIC[k], dens(k)); o['pic'] = PIC[k]
json.dump([[round(-p[1], 2), round(p[0], 2), round(p[2], 2), round(p[3], 2)] for p in BOXES], open(WORK + 'boxes.json', 'w')); print('all triangles', tot); bpy.ops.wm.save_as_mainfile(filepath=WORK + 'town_photo.blend', compress=False) if DEEP else None; plain_photos(); so, to = sun(); sky(); so['to'] = list(to); bpy.ops.wm.save_as_mainfile(filepath=WORK + 'town.blend', compress=False)
