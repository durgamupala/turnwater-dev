"""Builds every piece of the walkable street, leaves out what nobody can see, lays out the light pictures: python3 town.py -> WORK/town.blend. Then bake.py <piece>, then pack.py <piece>."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from plan import *
PIC = dict(church=1024, far=2048, near=2048, back=1024, shut=512, ground=2048, walls=512)
def back_frame(s, x, z0): return Matrix(((0, s, 0, x), (-1, 0, 0, -z0), (0, 0, 1, 0), (0, 0, 0, 1)))  # a wall that looks the other way: out is away from the street
def dwelling(h, backside):
    s, X, z0, L_ = h['s'], abs(h['x']), h['z'], h['L']; R.seed(int(z0 * 100) + 7 * s); bays = max(2, round(L_ / 2.5)); door = R.randrange(bays); GW_[0] = h['wall']
    g = MB(); g.X = frame(s, X, z0); g.front = True; top = facade(g, L_, h['floors'], h['fh'], bays, h['wall'], door, h['shop'], h['k']); g.front = False; b = len(g.f); roof(g, L_, top, h['deep'], R.uniform(3.2, 4.2), h['roof'], h['dorm'])
    for i in range(b, len(g.f)):  # the two end walls look away from the middle of the house
        if i in g.sure: continue
        q = [Vector(g.v[j]) for j in g.f[i]]; n = newell(q).normalized()
        if abs(n.y) > .95:
            c = -sum(p.y for p in q) / len(q); out = 1 if c > z0 + L_ / 2 else -1; now = -n.y * (-1 if g.X.determinant() < 0 else 1); g.sure.add(i)
            if now * out < 0: g.f[i] = g.f[i][::-1]
    if h['shop']:
        for b in (door - 1, door + 1):
            if 0 <= b < bays:
                u = (b + .5) * L_ / bays; c = 'cloth1' if h['k'] % 2 else 'cloth2'; w = 2.4
                for i in range(8): a, e = u - w / 2 + w * i / 8, u - w / 2 + w * (i + 1) / 8; m = c if i % 2 else 'cloth1'; g.face([(a, .1, 3.), (e, .1, 3.), (e, 1.35, 2.42), (a, 1.35, 2.42)], m); g.face([(a, .1, 2.98), (a, 1.35, 2.40), (e, 1.35, 2.40), (e, .1, 2.98)], m); g.face([(a, 1.35, 2.42), (e, 1.35, 2.42), (e, 1.36, 2.2), (a, 1.36, 2.2)], m)
        u = (door + .5) * L_ / bays + .9; g.box((u, .55, 3.3), (.04, 1.1, .04), 'iron'); g.box((u, .7, 2.92), (.05, .7, .5), 'paint1')
    out = [g.done('h')]
    if backside: g = MB(); g.X = back_frame(s, s * (X + h['deep'] + .02), z0); g.front = True; facade(g, L_, h['floors'], h['fh'], max(2, bays - 1), h['wall'], R.randrange(2), False, h['k'] + 1); out.append(g.done('h'))
    return out
INSIDE = {'': MB(), '_shut': MB()}  # what nobody sees is left out, back walls and all: without something solid in every house the sun would shine through it from behind and out of its windows
P_ = {k: [] for k in PIC}; P_['church'] = [church(.2, END)]
for h in rows(): P_[h['row']  if h['row'] != 'shop' else 'back'] += dwelling(h, h['row'] == 'far'); INSIDE['_shut' if h['row'] == 'shut' else ''].box(W(h['x'] + h['s'] * (.34 + h['deep'] - .34) / 2 + h['s'] * .17, (h['floors'] * h['fh'] + .3) / 2, h['z'] + h['L'] / 2), (h['deep'] - .68, h['L'] - .1, h['floors'] * h['fh'] + .3), 'dark')
INSIDE[''].box(W(3.4, 5.5, END + 9.5), (10.2, 16.5, 11), 'dark'); [v.done('inside' + k) for k, v in INSIDE.items()]
# the ground: stones on road and lanes, laid flat; slabs and kerbs along the houses, broken where a lane or the player's path goes out
def flat(x0, x1, z0, z1, y, m, n=6.):
    g = MB(); nx, nz = max(1, round((x1 - x0) / n)), max(1, round((z1 - z0) / n))
    for i in range(nx):
        for j in range(nz): a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz; g.face([W(a, y, c), W(b, y, c), W(b, y, d), W(a, y, d)], m)
    return g.done('g')
MA['mud'] = surf('mud', 'brown_mud_leaves_01', 2., (.95, .85, .75), .3); SIZE['mud'] = ('brown_mud_leaves_01', 2., False)
G = P_['ground']; G += [flat(-5.6, 5.6, -9, END - 1, 0, 'ground', 4.)] + [flat(5.6, BACK[0] + .02, a - .3, b + .3, 0, 'ground', 4.) for a, b in CUT] + [flat(BACK[0] - .02, BACK[1], B0, B1, 0, 'ground', 4.)]
G += [flat(-12, -5.6, *PATH, 0, 'mud', 3.), flat(-15, -5.6, END - 3.2, END + 6, 0, 'ground', 4.), flat(5.6, 15, END - 3.2, END + 6, 0, 'ground', 4.)]
G += [flat(HALF + 8.4, BACK[0], a, b, 0, 'mud', 4.) for a, b in ((B0, CUT[0][0]), (CUT[0][1], CUT[1][0]), (CUT[1][1], B1))] + [flat(BACK[1], BACK[1] + 12.4, *PLOT, 0, 'mud', 4.), flat(BACK[1], BACK[1] + .8, B0, B1, .002, 'mud', 6.)] + [flat(-30, -HALF, 2, 22.7, -.01, 'mud', 4.), flat(-HALF - 6, -5.5, -9, -6.9, -.01, 'mud', 4.), flat(5.5, HALF + 6, -9, -6.9, -.01, 'mud', 4.)] + [flat(*x, -9, END - 3, .03, 'mud', 8.) for x in ((-7.2, -5.5), (5.5, 7.2))]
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
    g.box(W((x0 + x1) / 2, h / 2, (z0 + z1) / 2), (abs(x1 - x0), z1 - z0, h), 'wall5'); lx, lz = abs(x1 - x0), z1 - z0; n = max(1, round(max(lx, lz) / 1.1))
    for i in range(n): t = (i + .5) / n; c = ((x0 + x1) / 2, h + .05, z0 + lz * t) if lz > lx else (min(x0, x1) + lx * t, h + .05, (z0 + z1) / 2); g.box(W(*c), (lx + .12, lz / n - .01, .1) if lz > lx else (lx / n - .01, lz + .12, .1), 'trim')
T = .34; wall(-9.4, -9, -HALF - 6, HALF + 6, 2.7); wall(END - 2.2, END + 1, -HALF - 5, -HALF + .4, 2.6); wall(END - 2.2, END + 2.6, HALF - .4, HALF + 5, 2.6)
wall(B0 - T, B0, HALF + 8, BACK[1] + 8, 2.4); wall(B1, B1 + T, HALF + 8, BACK[1] + 8, 2.4); wall(B0, SHOP[0], BACK[1], BACK[1] + T, 2.1); wall(PLOT[0], PLOT[1], BACK[1] + 12, BACK[1] + 12 + T, 2.1)
for a, c in ((B0, 9.3), (17.2, CUT[0][0]), (CUT[0][1], 40.), (41.5, CUT[1][0])): wall(a, c, BACK[0] - T, BACK[0], 1.9)
P_['walls'] = [g.done('w')]
# where eyes can be: the street, the lanes, your yard, the bakery's roof
eyes = [W(x, y, z) for z in range(-8, 74, 4) for x in (-6.2, -2.5, 2.5, 6.2) for y in (.7, 1.7, 3.2)] + [W(x, y, z) for z in (68, 70.5, 72.) for x in (-8.5, -6, -3.5, -1, 2, 5, 8.5) for y in (.9, 1.7, 3.2)]
eyes += [W(x, y, (a + b) / 2 + q) for a, b in CUT for x in (8, 11, 14, 17) for y in (.9, 2.6) for q in (-1.5, 1.5)] + [W(x, y, z) for z in range(-4, 66, 3) for x in (18.9, 20.4, 22.) for y in (.8, 2.6)] + [W(x, 7.9, z) for x in (12, 14, 16.2) for z in (9.8, 12.8, 15.8)] + [W(x, y, z) for x in (-9, -14, -22, -28) for z in (9, 14, 21) for y in (1.6, 2.8)] + [W(x, 1.6, z) for x in (25, 30, 34) for z in (25, 29, 33.5)]
_b = set(O); bpy.ops.import_scene.gltf(filepath=WORK + 'bakery_grey.glb'); bak = MB()  # the bakery's box model from its makers: only its outside
for q in [q for q in O if q not in _b]:
    if q.type == 'MESH' and not q.name.startswith('col') and (q.name.startswith(('outside', 'glass_outside')) or 'door' in q.name): X_ = Matrix.Translation(W(HALF, PAVE, 12.8)) @ Matrix.Rotation(-PI / 2, 4, 'Z') @ q.matrix_world; [bak.face([X_ @ q.data.vertices[v].co for v in p.vertices], 'wall0') for p in q.data.polygons]
for q in [q for q in O if q not in _b]: bpy.data.objects.remove(q)
print('bakery', len(bak.f), [round(min(v[i] for v in bak.v), 1) for i in range(3)], [round(max(v[i] for v in bak.v), 1) for i in range(3)]); bak = bak.done('bakery'); hm = MB(); hm.box(W(-12.2, 2.2, 14), (9.6, 12, 4.4), 'wall4'); hm = hm.done('home'); far = MB(); far.box(W(0, -.6, 40), (300, 300, .9), 'mud'); far = far.done('beyond')
F = {k: gather(v) for k, v in P_.items()}; F['church'] = [([Vector((p.x, p.y, max(p.z, 0))) for p in P], *r) for P, *r in F['church'] if max(p.z for p in P) > .001]; rest = gather([bak, hm, far]); [bpy.data.objects.remove(o) for v in P_.values() for o in v]
F['ground'] = [(P[::-1] if m == 'mud' and newell(P).z < 0 else P, m, uv, 1 if m == 'mud' else sure) for P, m, uv, sure in F['ground']]  # earth looks up, also where a slab lies on it
# looking round from every such place: whatever a look meets first must stay, however little of it shows
_v, _t, _of = [], [], []
for k, v in list(F.items()) + [('', rest)]:
    for i, q in enumerate(v): b = len(_v); _v += q[0]; _t.append(tuple(range(b, b + len(q[0])))); _of.append((k, i))
_tree = BVHTree.FromPolygons(_v, _t); MUST = {k: set() for k in PIC}; rr = random.Random(1)
for e in eyes:
    for _ in range(700):
        h = _tree.ray_cast(e, Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, .5))))
        if h[2] is not None and _of[h[2]][0]: MUST[_of[h[2]][0]].add(_of[h[2]][1])
for i, q in enumerate(F['ground']):
    if q[1] == 'mud': MUST['ground'].add(i)
only = sys.argv[1:] or list(PIC); tot = 0
door = W(-3.7, 1.5, 74)
def dens(k):
    if k == 'church': return lambda c, n: max(.32, min(1.6, 1.5 - (c - door).length * .062)) * (1 if n.z > -.2 else .5)
    if k in ('ground', 'walls'): return lambda c, n: 1.
    return lambda c, n: (1.35 if c.z < 3.3 else .8 if c.z < 6.8 else .5) * (.5 if n.z < -.5 else 1)
bpy.ops.wm.save_as_mainfile
for k in PIC:
    print('---', k); f = tidy(F[k], eyes, [q for j, v in F.items() if j != k for q in v] + rest, must=MUST[k]) if k in only else [(P, m, uv, newell(P).normalized()) for P, m, uv, _ in F[k] if newell(P).length > 1e-6]
    o = mesh(k, f); tot += sum(len(q[0]) - 2 for q in f)
    if k in only: o['fine'] = pack(o, PIC[k], dens(k)); o['pic'] = PIC[k]
print('all triangles', tot); plain_photos(); so, to = sun(); sky(); so['to'] = list(to); bpy.ops.wm.save_as_mainfile(filepath=WORK + 'town.blend', compress=False)
