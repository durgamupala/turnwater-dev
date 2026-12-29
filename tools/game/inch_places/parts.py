"""What yard, lane and bridge of An Inch are built from, in map metres (x along Oven Street, z across, y up; game/src/inch/map.ts). Uses the street's own photos and light (tools/game/walkstreet/kit.py).
Rule of all of it: a wall is flat to six centimetres where people walk, because its hard edge in things/*.ts is flat. Nothing is painted on that sticks out further."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'walkstreet'))
import kit
from kit import *
P = lambda x, y, z: Vector((-z, -x, y))
MA['mud'] = surf('mud', 'brown_mud_leaves_01', 2., (.95, .85, .75), .3); SIZE['mud'] = ('brown_mud_leaves_01', 2., False)
MA['dust'] = surf('dust', 'brown_mud_leaves_01', 3.1, (1.80, 2.02, 4.3), .15); SIZE['dust'] = ('brown_mud_leaves_01', 3.1, False)
MA['frame'] = plain('frame', (.40, .40, .37), .6)
MA['board'] = surf('board', 'weathered_planks', 1.4, (1.25, 1.12, .95), .3); SIZE['board'] = ('weathered_planks', 1.4, False)
MA['fresh'] = surf('fresh', 'brown_planks_09', 1.6, (1.9, 1.6, 1.15), .12); SIZE['fresh'] = ('brown_planks_09', 1.6, False)
MA['rust'] = plain('rust', (.075, .045, .03), .8); MA['ember'] = plain('ember', (.03, .028, .026), .9)
for i, c in enumerate(((.10, .13, .12), (.13, .115, .085), (.075, .095, .125))): MA[f'gate{i}'] = plain(f'gate{i}', c, .7); SIZE[f'gate{i}'] = ('painted', 1.2, False)
class Part(MB):
    def turn(s, k):
        """in a mirrored frame everything new since face k looks inward: turn it round"""
        if s.X.determinant() < 0:
            for i in range(k, len(s.f)):
                s.f[i] = s.f[i][::-1]
                if i in s.uv: s.uv[i] = s.uv[i][::-1]
    def box(s, *a, **k): n = len(s.f); MB.box(s, *a, **k); s.turn(n)
    def cyl(s, *a, **k): n = len(s.f); MB.cyl(s, *a, **k); s.turn(n)
    def b(s, x0, x1, y0, y1, z0, z1, m, rot=None):
        """a box between these map coordinates; rot = turn about y, radians"""
        r = Matrix.Rotation(rot, 3, 'Z') if rot else None; s.box(P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (z1 - z0, x1 - x0, y1 - y0), m, r)
    def rod(s, a, b, r, m, n=10, r1=None): s.cyl(P(*a), P(*b), r, r if r1 is None else r1, m, n)
    def flat(s, x0, x1, z0, z1, y, m, n=2.):
        nx, nz = max(1, round((x1 - x0) / n)), max(1, round((z1 - z0) / n))
        for i in range(nx):
            for j in range(nz):
                a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz; q = [P(a, y, c), P(b, y, c), P(b, y, d), P(a, y, d)]
                s.__dict__.setdefault('sure', set()).add(len(s.f)); s.face(q if newell(q).z > 0 else q[::-1], m)
def local(x0, z0, a, o):
    """a wall's own frame: u along a, out along o (map directions as (x, z)), v up; it starts at (x0, z0)"""
    return Matrix(((-a[1], -o[1], 0, -z0), (-a[0], -o[0], 0, -x0), (0, 0, 1, 0), (0, 0, 0, 1)))
def wall(g, L, top, mat, holes=(), base=True, foot='stone', gable=None):
    """a flat wall with openings. holes: (kind, u of the middle, foot, width, height, colour)"""
    g.wm = mat; H = [(u - w / 2, u + w / 2, v, v + h) for _, u, v, w, h, *_ in holes]; US = sorted({0, L, *(q for h in H for q in h[:2])}); VS = sorted({0, top, *(q for h in H for q in h[2:])}); sure = g.__dict__.setdefault('sure', set()); flip = g.X.determinant() < 0
    def face(q, m, uv=None):  # wound so that it looks out of the wall (local +y), or as given for the reveals; a mirrored frame turns it round
        sure.add(len(g.f)); g.face(q[::-1] if flip else q, m, uv)
    for v0, v1 in zip(VS, VS[1:]):
        run = None
        for u0, u1 in [*zip(US, US[1:]), (L, L)]:
            solid = u1 > u0 and not any(a < (u0 + u1) / 2 < b and c < (v0 + v1) / 2 < d for a, b, c, d in H)
            if solid and run is None: run = u0
            if not solid and run is not None:
                n = max(1, round((u0 - run) / 3.)); [face([(run + (u0 - run) * (k + 1) / n, 0, v0), (run + (u0 - run) * k / n, 0, v0), (run + (u0 - run) * k / n, 0, v1), (run + (u0 - run) * (k + 1) / n, 0, v1)], mat) for k in range(n)]; run = None
    if gable: face([(L, 0, top), (0, 0, top), (L / 2, 0, top + gable)], mat)
    for (kind, u, v, w, h, *c), (a, b, _, d) in zip(holes, H):
        D = {'door': .16, 'win': .16, 'blind': .07, 'shut': .05, 'big': .14, 'way': .16, 'see': .16, 'open': .14}[kind]; c = c[0] if c else 'gate0'
        for q in ([(a, 0, v), (a, -D, v), (a, -D, d), (a, 0, d)], [(b, 0, d), (b, -D, d), (b, -D, v), (b, 0, v)], [(a, 0, d), (a, -D, d), (b, -D, d), (b, 0, d)], [(b, 0, v), (b, -D, v), (a, -D, v), (a, 0, v)]): face(q[::-1], mat)
        stone = 'trim' if mat != 'stone' else 'ashlar'
        if kind not in ('way', 'see', 'open'): g.box((u, .002, d + .11), (w + .34, .05, .22), stone)
        if kind in ('win', 'see'):
            if kind == 'win': g.box((u, -D - .015, v + h / 2), (w, .03, h), 'glass')
            g.box((u, .01, v - .045), (w + .24, .09, .09), stone)
            for e in (-1, 1): g.box((u + e * (w / 2 - .03), -D + .03, v + h / 2), (.06, .06, h), 'frame')
            for y in (.03, h * .5, h - .03): g.box((u, -D + .03, v + y), (w, .06, .06), 'frame')
            g.box((u, -D + .035, v + h / 2), (.04, .06, h), 'frame')
        if kind == 'blind': g.box((u, -D - .02, v + h / 2), (w, .05, h), 'wall5')
        if kind in ('shut', 'big', 'door'): g.box((u, -D - .03, v + h / 2), (w, .02, h), 'iron')  # behind the boards it is dark, not sky
        if kind == 'blind': pass
        elif kind == 'shut':
            g.box((u, .01, v - .045), (w + .24, .09, .09), stone)
            for e in (-1, 1): leaf(g, u + e * w / 4, -D + .02, v, w / 2 - .01, h, c, 5)
        elif kind == 'door': leaf(g, u, -D + .02, v, w, h, c, 7, True); g.box((u, .01, v - .05), (w + .1, .1, .1), 'step') if v > .06 else None
        elif kind == 'big':
            for e in (-1, 1): leaf(g, u + e * w / 4, -D + .02, v, w / 2 - .012, h, c, max(4, round(w / .36)), e > 0)
    if base:
        doors = sorted((a, b) for (k, *_), (a, b, v, _) in zip(holes, H) if v < .3); x = 0
        for a, b in [*doors, (L, L)]:
            if a - x > .08: g.box(((x + a) / 2, .012, .19), (a - x, .05, .46), foot)
            x = b
def leaf(g, u, y, v, w, h, m, n=6, knob=False):
    """a door of upright boards, no two quite alike, with iron straps"""
    r = random.Random(int(u * 991 + v * 77)); 
    for i in range(n): g.box((u + ((i + .5) / n - .5) * w, y + r.uniform(-.003, .003), v + h / 2 + .01), (w / n - .006, .04, h - .02), m)
    g.box((u, y - .025, v + h / 2), (w - .01, .02, h - .03), 'dark')
    for q in (.2, .82): g.box((u, y + .026, v + h * q), (w * .9, .012, .055), 'iron')
    if knob: g.rod2 = None; g.cyl((u + w * .4, y + .02, v + h * .48), (u + w * .4, y + .075, v + h * .48), .012, .012, 'iron', 8); g.cyl((u + w * .4, y + .07, v + h * .48), (u + w * .4, y + .095, v + h * .48), .03, .026, 'iron', 10)
def pipe(g, u, top): g.cyl((u, .034, .1), (u, .034, top), .034, .034, 'iron', 9); [g.box((u, .02, y), (.12, .04, .03), 'iron') for y in (1.2, 3.1, 5.) if y < top]
def coping(g, L, top, thick, m='trim'):
    n = max(1, round(L / .9)); r = random.Random(int(L * 10)); [g.box(((i + .5) * L / n, -thick / 2, top + .035 + r.uniform(-.004, .004)), (L / n - .012, thick + .10, .09), m) for i in range(n)]
def dark(g, L, top, deep, back=.32): g.box((L / 2, -back - (deep - back) / 2, top / 2 + .02), (L - .04, deep - back, top - .1), 'dark')
def boards(g, x, y, z, long, wide, n, seed, m='board', turn=0, along='x'):
    """a pile of planks: n layers, every one lies a little otherwise"""
    r = random.Random(seed); k = max(1, round(wide / .2)); t = .042; X = Matrix.Translation(P(x, 0, z)) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Translation(-P(x, 0, z)); was = g.X; g.X = was @ X
    for j in range(n):
        for i in range(k):
            c = (i + .5) / k * wide - wide / 2; L = long * r.uniform(.93, 1.); d = r.uniform(-1, 1) * (long - L) / 2; w = wide / k - r.uniform(.004, .02); mm = m if r.random() < .75 else 'fresh' if m == 'board' else 'board'
            if along == 'x': g.b(x + d - L / 2, x + d + L / 2, y + j * (t + .004), y + j * (t + .004) + t, z + c - w / 2, z + c + w / 2, mm)
            else: g.b(x + c - w / 2, x + c + w / 2, y + j * (t + .004), y + j * (t + .004) + t, z + d - L / 2, z + d + L / 2, mm)
    g.X = was
def wheel(g, x, y, z, R_, along='x', wide=.05, spokes=12):
    """a cart wheel standing upright; along = the direction it would roll in"""
    A = (lambda u, v, w: (x + u, y + v, z + w)) if along == 'x' else (lambda u, v, w: (x + w, y + v, z + u)); n = 20
    for i in range(n):
        a, b = 2 * PI * i / n, 2 * PI * (i + 1) / n; mid = (a + b) / 2
        for r0, r1, m, w in ((R_ - .075, R_ - .012, 'wood', wide), (R_ - .012, R_, 'rust', wide + .004)):
            q = lambda r, t, e: P(*A(r * math.cos(t), r * math.sin(t), e * w / 2)); f = [[q(r1, a, -1), q(r1, b, -1), q(r1, b, 1), q(r1, a, 1)], [q(r0, a, 1), q(r1, a, 1), q(r1, b, 1), q(r0, b, 1)], [q(r0, b, -1), q(r1, b, -1), q(r1, a, -1), q(r0, a, -1)], [q(r0, a, -1), q(r0, a, 1), q(r0, b, 1), q(r0, b, -1)]]; c = P(*A((r0 + r1) / 2 * math.cos(mid), (r0 + r1) / 2 * math.sin(mid), 0))
            for p in f: p = p if newell(p).dot(sum(p, Vector()) / 4 - c) > 0 else p[::-1]; g.__dict__.setdefault('sure', set()).add(len(g.f)); g.face(p, m)
    for i in range(spokes): t = 2 * PI * i / spokes + .1; g.rod(A(.05 * math.cos(t), .05 * math.sin(t), 0), A((R_ - .06) * math.cos(t), (R_ - .06) * math.sin(t), 0), .018, 'wood', 6)
    g.rod(A(0, 0, -.09), A(0, 0, .09), .062, 'wood', 12); g.rod(A(0, 0, -.1), A(0, 0, .1), .03, 'iron', 8)
def cart(g, x, z, wide, high, long, along='z', blocks=True, load=0, seed=1):
    """a flat cart body with low sides, on blocks when its wheels are off. Fills its box from edge to edge"""
    a, b = (wide, long) if along == 'z' else (long, wide); x0, x1, z0, z1 = x - a / 2, x + a / 2, z - b / 2, z + b / 2; bed = high * .62; r = random.Random(seed)
    if blocks:
        for u in (x0 + .18, x1 - .18):
            for w in (z0 + .28, z1 - .28):
                for k in range(3): h = (bed - .14) / 3; g.b(u - .15, u + .15, k * h, (k + 1) * h - .006, w - .13, w + .13, 'board', r.uniform(-.09, .09))
    if along == 'z': [g.b(u - .045, u + .045, bed - .13, bed - .02, z0 + .03, z1 - .03, 'wood') for u in (x0 + .2, x1 - .2)]
    else: [g.b(x0 + .03, x1 - .03, bed - .13, bed - .02, w - .045, w + .045, 'wood') for w in (z0 + .2, z1 - .2)]
    n = round((b if along == 'x' else a) / .19)
    for i in range(n): (g.b(x0 + a * i / n + .003, x0 + a * (i + 1) / n - .003, bed - .02, bed + .015 + r.uniform(0, .004), z0 + .03, z1 - .03, 'board') if along == 'z' else g.b(x0 + .03, x1 - .03, bed - .02, bed + .015 + r.uniform(0, .004), z0 + b * i / n + .003, z0 + b * (i + 1) / n - .003, 'board'))
    for y0, y1 in ((bed + .03, bed + .03 + (high - bed) * .42), (bed + .05 + (high - bed) * .45, high)):
        for s in (0, 1): u = x1 - .03 if s else x0; g.b(u, u + .03, y0, y1, z0, z1, 'gate1'); w = z1 - .03 if s else z0; g.b(x0 + .032, x1 - .032, y0, y1, w, w + .03, 'gate1')
    for u in (x0 + .05, x1 - .05):
        for w in (z0 + .055, z1 - .055): g.b(u - .02, u + .02, bed - .1, high, w - .02, w + .02, 'wood')
def bucket(g, x, z, R_=.15, h=.33, y=0):
    n = 14
    for i in range(n):
        a, b = 2 * PI * i / n + .012, 2 * PI * (i + 1) / n - .012; q = lambda r, t, v: P(x + r * math.cos(t), y + v, z + r * math.sin(t)); lo, hi = R_ * .82, R_
        for p, o in (([q(lo, a, 0), q(lo, b, 0), q(hi, b, h), q(hi, a, h)], 1), ([q(lo - .016, a, .02), q(lo - .016, b, .02), q(hi - .016, b, h), q(hi - .016, a, h)], -1), ([q(hi, a, h), q(hi, b, h), q(hi - .016, b, h), q(hi - .016, a, h)], 0)):
            c = sum(p, Vector()) / 4 - P(x, y + h / 2, z); n_ = newell(p); ok = n_.z > 0 if o == 0 else n_.dot(Vector((c.x, c.y, 0))) * o > 0; g.__dict__.setdefault('sure', set()).add(len(g.f)); g.face(p if ok else p[::-1], 'wood')
    g.rod((x, y + .02, z), (x, y + .03, z), R_ * .8, 'wood', 14)
    for v in (.07, .25): r = R_ * (.82 + .18 * v / h) + .003; g.cyl(P(x, y + v, z), P(x, y + v + .022, z), r, r + .001, 'rust', 14)
def top(g, L, h, depth, rise, mat, dorm=0):
    """the street's roof, without the rain pipe that would stand out where people walk"""
    k = rise / (depth / 2); was, face = g.cyl, g.face; flip = g.X.determinant() < 0; own = getattr(g, 'wm', 'wall0'); sure = g.__dict__.setdefault('sure', set())
    def cyl(a, b, r0, r1, m, n=14):
        if m == 'iron' and abs(b[2] - .3) < 1e-6: return
        if m == 'iron' and abs(a[1] - .62) < 1e-6: a, b = (a[0], .65, h - .02 - .6 * k), (b[0], .65, h - .6 * k)  # the gutter hangs under the last tile, also on a steep roof: no sky between them
        was(a, b, r0, r1, m, n)
    def ends(q, m, uv=None):  # its end walls lay in the same plane as mine and took all light from them. Now: gables of the same stuff as the house, the rest 15 cm further in, inside the wall
        if m == 'wall0' and len(q) in (3, 4) and len({round(p[0], 4) for p in q}) == 1:
            u = q[0][0]; e = 1 if u else -1
            if len(q) == 4: return face([(u - e * .15, *p[1:]) for p in q], own, uv)
            t = [(u, 0, h), (u, -depth, h), (u, -depth / 2, h + rise - .05)]; t = t if e > 0 else t[::-1]; N = newell([Vector(p) for p in t]); t = t if N.x * e > 0 else t[::-1]; sure.add(len(g.f)); return face(t[::-1] if flip else t, own, [(p[1], p[2]) for p in (t[::-1] if flip else t)])
        return face(q, m, uv)
    g.cyl, g.face = cyl, ends; roof(g, L, h, depth, rise, mat, dorm); del g.cyl, g.face; n = max(1, round(L / 2.))
    for i in range(n):  # boards under the eaves: from below a roof is not only its gutter
        a, b = -.2 + (L + .4) * i / n, -.2 + (L + .4) * (i + 1) / n; q = [(a, -.05, h - .03 + .05 * k), (b, -.05, h - .03 + .05 * k), (b, .6, h - .05 - .6 * k), (a, .6, h - .05 - .6 * k)]; N = newell([g.X @ Vector(p) for p in q]); g.__dict__.setdefault('sure', set()).add(len(g.f)); g.face(q if N.z < 0 else q[::-1], 'board')
def hung(g, u, v, w, h, m, side=1, hold=True):
    """a door that opens: it lies on the wall round its opening, 6 cm in all, handle and straps too. side = where the handle is"""
    r = random.Random(int(u * 97 + w * 13)); n = max(4, round(w / .17))
    for i in range(n): g.box((u + ((i + .5) / n - .5) * w, .019 + r.uniform(-.002, .002), v + h / 2), (w / n - .005, .034, h - .01), m)
    for q in (.16, .84): g.box((u, .041, v + h * q), (w - .04, .009, .055), 'iron')
    g.box((u, .006, v + h / 2), (w - .01, .01, h - .02), 'dark')
    if hold: g.box((u + side * (w / 2 - .11), .041, v + h * .49), (.05, .01, .2), 'iron'); g.box((u + side * (w / 2 - .11), .052, v + h * .49), (.022, .014, .13), 'iron')
def crate(g, x0, x1, y0, y1, z0, z1, m='board'):
    t = .022; n = max(2, round((y1 - y0) / .14)); H = (y1 - y0) / n
    for k in range(n):
        a, b = y0 + k * H + .004, y0 + (k + 1) * H - .004
        g.b(x0 + .02, x1 - .02, a, b, z0 + .02, z0 + .02 + t, m); g.b(x0 + .02, x1 - .02, a, b, z1 - .02 - t, z1 - .02, m); g.b(x0 + .02, x0 + .02 + t, a, b, z0 + .043, z1 - .043, m); g.b(x1 - .02 - t, x1 - .02, a, b, z0 + .043, z1 - .043, m)
    for x in (x0, x1 - .06):
        for z, w in ((z0, .02), (z1 - .02, .02)): g.b(x, x + .06, y0, y1, z, z + w, m)
    k = max(2, round((x1 - x0) / .16)); [g.b(x0 + (x1 - x0) * i / k + .003, x0 + (x1 - x0) * (i + 1) / k - .003, y1 - .025, y1, z0 + .003, z1 - .003, m) for i in range(k)]
def barrel(g, x, z, r=.29, h=.88):
    q = [(.0, .84), (.16, .93), (.36, .99), (.5, 1.), (.64, .99), (.84, .93), (1., .84)]
    for (a, s), (b, t) in zip(q, q[1:]): g.rod((x, a * h, z), (x, b * h, z), r * s, 'wood', 18, r * t)
    for a, s in ((.05, .875), (.25, .965), (.75, .965), (.95, .875)): g.rod((x, a * h - .02, z), (x, a * h + .02, z), r * s + .004, 'rust', 18)

def finish(name, parts, eyes, dens, size, rest=(), must=lambda q: False, grey=False, env=1.3):
    """leaves out what no eye finds, lays out the light picture, saves WORK/<name>.blend for bake.py"""
    F = gather([p.done('p') for p in parts]); rest = gather([p.done('r') for p in rest]); V_, T = [], []
    for q in F + rest: b = len(V_); V_ += q[0]; T.append(tuple(range(b, b + len(q[0]))))
    tree = BVHTree.FromPolygons(V_, T); rr = random.Random(1); keep = {i for i, q in enumerate(F) if must(q)}
    for e in eyes:
        for _ in range(2500):
            h = tree.ray_cast(e, Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, .5))))
            if h[2] is not None and h[2] < len(F): keep.add(h[2])
    f = tidy(F, eyes, rest, must=keep); o = mesh(name, f); 
    for q in [q for q in O if q.type == 'MESH' and q.name.startswith('p') and q.name != name]: bpy.data.objects.remove(q)
    o['fine'] = pack(o, size, dens); o['pic'] = size; plain_photos(); so, to = sun(); sky(env); so['to'] = list(to)
    if grey:  # a closed sky: brighter overhead than at its edge, no sun, nothing yellow
        so.data.energy = 0; nt = sc.world.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); rp = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], rp.inputs[0]); rp.color_ramp.elements[0].color = (.42, .43, .45, 1); rp.color_ramp.elements[1].color = (1.0, 1.02, 1.05, 1); nt.links.new(rp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = env
    bpy.ops.wm.save_as_mainfile(filepath=WORK + name + '.blend', compress=False); return o
def ring(x0, x1, z0, z1, step, ys=(.7, 1.7, 2.8)):
    nx, nz = max(1, round((x1 - x0) / step)), max(1, round((z1 - z0) / step)); return [P(x0 + (x1 - x0) * i / nx, y, z0 + (z1 - z0) * j / nz) for i in range(nx + 1) for j in range(nz + 1) for y in ys]
