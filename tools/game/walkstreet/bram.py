"""The street front of Bram's bakery in the depth of deep.py (only its front: shop, rooms and roof terrace are a building made elsewhere, tools/pipes/explore/bakery.py, and stay as they are).
python3 bram.py puts it into WORK/town.blend (every other piece stays as it is), then bake.py bram, pack.py bram, squeeze.mjs, lamps.py. town.py builds it too, with DEEP set. It is gone with the bakery on day 5: no _gone light.
Door, shop window and the two windows above stand where the rooms have them; the old front (everything between y = -.35 and .18 of the bakery's own frame) is left out by front_() here and by the game (bakery.ts).
u = s - 9.3 along the street, v = height over the paving's zero, front plane at w = 6.7. The upper wall stands a hand further out: that is what gives its windows their depth."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
from deep_home import Tools
X, Z0, LEN, OUT = 6.7, 9.3, 7., .10
DOOR = (5.40, 6.40, .27, 2.37); SHOW = (.75, 4.75, .87, 2.77); UP = [(1.25, 2.35, 4.12, 5.72), (4.65, 5.75, 4.12, 5.72)]  # from, to, low, high
G, TOP, COPE = 3.55, 6.62, 7.36  # the band over the shop, the cornice at the height of the terrace, the wall round the terrace
LOOK = dict(coat='wall3', tone=(1.10, 1.02, .88), keep=1.0, paint=(.080, .165, .112), trim=(.085, .150, .110), words=[('BREAD', .13, 46), ("BRAM\u2019S BAKERY", .5, 72), ('CAKES', .87, 46)])
def front_(p): return -.35 < p[0] - X < .181  # a corner of the bakery's own model that belongs to its old front (x = across)

def ground(t, joiner):
    g, r, P = t.g, t.r, 'paint2'; d0, d1, a, b = DOOR; w0, w1, v0, v1 = SHOW; g.box((LEN / 2, .02, 2.80), (LEN - .5, .16, .07), P)
    for u in (0., LEN): e = 1 if u == 0 else -1; g.box((u + e * .13, .0, 1.78), (.26, .24, 3.5), 'ashlar'); g.box((u + e * .15, .03, .34), (.30, .26, .50), 'ashlar')
    for u, w in ((.50, .30), (5.075, .32), (6.565, .30)):  # posts with a foot, a sunk panel, a cap under the board
        joiner((u, .0, 1.45), (w - .03, .15, 2.66), P, bare=.5); joiner((u, .02, .33), (w + .02, .24, .48), P, bare=.7); joiner((u, .03, .59), (w, .20, .05), P, bare=.6)
        for e in (-1, 1): g.box((u + e * (w / 2 - .045), .085, 1.62), (.045, .035, 1.95), P)
        for y in (.67, 2.57): g.box((u, .085, y), (w - .05, .035, .06), P)
        joiner((u, .05, 2.665), (w + .04, .24, .05), P); joiner((u, .06, 2.75), (w - .05, .25, .13), P)
    joiner((LEN / 2, .08, 3.02), (LEN - .5, .13, .46), P); [g.box((LEN / 2, .16, y), (LEN - .6, .035, .035), P) for y in (2.83, 3.21)]
    t.moulding([(.12, 3.24), (.18, 3.26), (.21, 3.31), (.34, 3.33), (.35, 3.38), (.30, 3.42), (.0, 3.50)], .1, LEN - .1, P, 2.3); t.rect(0, LEN, 3.40, G + .02, .0, 'ashlar', step=2.4)
    # the wall behind the woodwork: closed all round the two openings, which run back to the old glass and the old door
    t.around(0, LEN, .0, 3.45, [SHOW, (d0, d1, 0, b)], -.02, P, step=1.6)
    for (x0, x1, y0, y1), D, m in ((SHOW, .165, 'frame'), ((d0, d1, a, b), .176, P)):
        for x, e in ((x0, 1), (x1, -1)): t.q([(x, .0, y0), (x, -D, y0), (x, -D, y1), (x, .0, y1)], m, (e, 0, 0))
        t.q([(x0, .0, y1), (x1, .0, y1), (x1, -D, y1), (x0, -D, y1)], m, (0, 0, -1))
    # under the window: four sunk panels, a sill worn bare, a drip under it
    w = w1 - w0
    for i in range(4):
        c = w0 + w * (i + .5) / 4; joiner((c, .0, .50), (w / 4 - .20, .05, .40), P, bare=.3); [g.box((c, -.005, .50 + e * .25), (w / 4 - .10, .05, .045), P) for e in (-1, 1)]; [g.box((c + e * (w / 8 - .06), -.005, .50), (.045, .05, .50), P) for e in (-1, 1)]
    joiner(((w0 + w1) / 2, .0, v0 - .035), (w + .02, .33, .07), P, bare=.8); g.box(((w0 + w1) / 2, .03, v0 - .10), (w, .16, .06), P)
    for i in range(5):  # bars where the room's own bars are; the outer ones thicker
        u = w0 + w * i / 4; g.box((u + (.03 if i == 0 else -.03 if i == 4 else 0), -.105, (v0 + v1) / 2), (.065 if i in (0, 4) else .034, .056, v1 - v0), 'frame')
    for y, h in ((v0 + .03, .065), ((v0 + v1) / 2, .044), (v1 - .03, .065)): g.box(((w0 + w1) / 2, -.107, y), (w - .02, .046, h), 'frame')
    # door: a frame, a panel over it, a stone step the feet have hollowed
    for e, x in ((1, d0), (-1, d1)): g.box((x + e * .017, -.075, (a + b) / 2), (.038, .20, b - a), P)
    g.box(((d0 + d1) / 2, -.075, b - .016), (d1 - d0, .20, .038), P); joiner(((d0 + d1) / 2, .01, 2.575), (d1 - d0 - .10, .06, .24), P, bare=.2); g.box(((d0 + d1) / 2, .02, 2.42), (d1 - d0 + .02, .13, .06), P)
    n = 5; dip = lambda i: -.018 * math.sin(PI * i / n) ** 2
    for i in range(n):  # the step
        p, q = d0 - .02 + (d1 - d0 + .04) * i / n, d0 - .02 + (d1 - d0 + .04) * (i + 1) / n; t.q([(p, .20, a - .01 + dip(i)), (q, .20, a - .01 + dip(i + 1)), (q, .02, a + .004), (p, .02, a + .004)], 'step', (0, 0, 1)); t.q([(p, .02, a + .004), (q, .02, a + .004), (q, -.237, a + .004), (p, -.237, a + .004)], 'step', (0, 0, 1)); t.q([(p, .20, .08), (q, .20, .08), (q, .20, a - .01 + dip(i + 1)), (p, .20, a - .01 + dip(i))], 'step', (0, 1, 0))
    for u, e in ((d0 - .02, -1), (d1 + .02, 1)): t.q([(u, -.02, .08), (u, .20, .08), (u, .20, a - .01), (u, -.02, a)], 'step', (e, 0, 0))
    for x, y in ((.05, d0 - .06), (d1 + .06, LEN - .05)): t.moulding([(.14, .04), (.17, .10), (.18, .20), (.08, .235)], x, y, 'step', .9)

def upper(t):
    g, r = t.g, t.r; g.box((LEN / 2, -.06, G + .05), (LEN - .02, .30, .16), 'ashlar'); t.around(0, LEN, G, TOP + .02, UP, 0, 'wall5'); t.plaster(.30, LEN - .30, G + .14, 6.10, [(*x, .15) for x in UP], LOOK['coat'], LOOK['keep'], 5.2, C=.17)
    for a, b, v0, v1 in UP:  # stones long and short, a lintel with its keystone, a deep sill; the panes are the room's own
        D = .152 + OUT; c, w, hh = (a + b) / 2, b - a, v1 - v0
        for u, e in ((a, 1), (b, -1)): t.q([(u, .0, v0), (u, -D, v0), (u, -D, v1), (u, .0, v1)], 'ashlar', (e, 0, 0))
        t.q([(a, .0, v1), (b, .0, v1), (b, -D, v1), (a, -D, v1)], 'ashlar', (0, 0, -1)); t.q([(a, .02, v0), (b, .02, v0), (b, -D, v0 + .012), (a, -D, v0 + .012)], 'ashlar', (0, .1, 1))
        for e, u in ((-1, a), (1, b)): g.box((u + e * .085, -.02, v0 + hh / 2), (.17, .10, hh), 'ashlar'); [g.box((u + e * L_ / 2, .012, v0 + hh * (i + .5) / 5), (L_, .10 + r.uniform(-.004, .006), hh / 5 - .007), 'ashlar') for i in range(5) for L_ in (.19 if i % 2 else .30,)]
        g.box((c, .012, v1 + .15), (w + .62, .11, .30), 'ashlar'); g.box((c, .03, v1 + .165), (.22, .13, .345), 'ashlar'); t.moulding([(.02, v0 - .17), (.10, v0 - .15), (.17, v0 - .09), (.19, v0 - .085), (.19, v0 - .02), (-.05, v0 + .015)], a - .22, b + .22, 'ashlar', 3)
        y = -.128 - OUT
        for e in (-1, 1): g.box((c + e * (w / 2 - .03), y + .012, v0 + hh / 2), (.066, .07, hh), 'frame')
        for q, h in ((.03, .066), (.29, .024), (.5, .05), (.71, .024), (1 - .03 / hh, .066)): g.box((c, y + (.006 if h < .03 else .014), v0 + hh * (q if q != .03 else .03 / hh)), (w - .02, .045 if h < .03 else .07, h), 'frame')
        g.box((c, y + .004, v0 + hh / 2), (.026, .04, hh), 'frame')
        for e, u in ((-1, a), (1, b)):  # shutters, none open quite as far as the next
            k = {(1.25, -1): .06, (1.25, 1): .13, (4.65, -1): .09, (4.65, 1): .05}[a, e] * e; m = Matrix.Rotation(k, 3, 'Z') @ Matrix.Rotation(r.uniform(-.012, .012), 3, 'Y'); sw = w / 2 + .02; g.box(Vector((u + e * .02, .125, v0 + hh / 2)) + m @ Vector((e * sw / 2, 0, 0)), (sw, .045, hh), 'slat0', m); [g.box((u + e * .10, .155, v0 + hh * q), (.22, .02, .035), 'iron') for q in (.2, .8)]
    for e in (0, 1):  # corners of big stones
        v = G + .24; i = 0
        while v < TOP - .60: hh = min(r.uniform(.33, .47), TOP - .52 - v); long = (.52 if i % 2 else .33) + r.uniform(-.04, .04); out = .07 + r.uniform(-.015, .02); g.box((e * LEN + (.5 - e) * long, out / 2 - .06, v + hh / 2), (long, out + .12, hh - .014), 'ashlar'); v += hh; i += 1
    t.moulding([(.03, G - .02), (.07, G), (.11, G + .07), (.18, G + .09), (.19, G + .15), (.0, G + .22)], 0, LEN, 'ashlar')
    # the cornice, and the wall round the terrace: posts, sunk panels, a coping that covers the old one
    t.moulding([(.03, TOP - .52), (.07, TOP - .50), (.07, TOP - .42), (.11, TOP - .40), (.13, TOP - .32)], 0, LEN, 'ashlar', 1.2); t.rect(0, LEN, TOP - .34, TOP - .08, .06, 'ashlar', step=1.2); n = 15
    [g.box((LEN * (i + .5) / n, .20, TOP - .20 + r.uniform(-.005, .005)), (.15, .30, .19), 'ashlar') for i in range(n)]; t.moulding([(.06, TOP - .11), (.40, TOP - .10), (.42, TOP - .04), (.50, TOP + .03), (.52, TOP + .08), (.52, TOP + .11), (.05, TOP + .14)], -.04, LEN + .04, 'ashlar', 1.1)
    p0 = TOP + .13; t.rect(0, LEN, p0, COPE, .06, 'trim', step=1.3); t.moulding([(.05, COPE - .02), (.13, COPE), (.14, COPE + .06)], -.03, LEN + .03, 'trim', 1.15); y1 = -.375 - OUT
    m = 6
    for i in range(m): a, b = -.03 + (LEN + .06) * i / m, -.03 + (LEN + .06) * (i + 1) / m; t.q([(a, .14, COPE + .06), (b, .14, COPE + .06), (b, -.10, COPE + .10), (a, -.10, COPE + .10)], 'ashlar', (0, .2, 1)); t.q([(a, -.10, COPE + .10), (b, -.10, COPE + .10), (b, y1, COPE + .05), (a, y1, COPE + .05)], 'ashlar', (0, -.2, 1)); t.q([(a, y1, COPE + .05), (b, y1, COPE + .05), (b, y1, COPE - .14), (a, y1, COPE - .14)], 'ashlar', (0, -1, 0)); t.q([(a, y1, COPE - .14), (b, y1, COPE - .14), (b, y1 + .06, COPE - .14), (a, y1 + .06, COPE - .14)], 'ashlar', (0, 0, -1))
    for u, e in ((-.03, -1), (LEN + .03, 1)): t.q([(u, .14, COPE - .0), (u, .14, COPE + .06), (u, -.10, COPE + .10), (u, y1, COPE + .05), (u, y1, COPE - .14), (u, -.02, COPE - .14)], 'ashlar', (e, 0, 0)); t.q([(u - e * .03, .06, p0 - .06), (u - e * .03, -.12, p0 - .06), (u - e * .03, -.12, COPE), (u - e * .03, .06, COPE)], 'ashlar', (e, 0, 0))
    ps = [.24, 2.42, 4.58, LEN - .24]
    for u in ps: g.box((u, .02, (p0 + COPE) / 2), (.42, .22, COPE - p0 + .02), 'trim'); g.box((u, .025, p0 + .05), (.47, .24, .10), 'trim'); g.box((u, .025, COPE + .035), (.50, .29, .08), 'trim')
    for a, b in zip(ps, ps[1:]): a += .33; b -= .33; [g.box(((a + b) / 2, .066, v), (b - a, .035, .045), 'trim') for v in (p0 + .13, COPE - .10)]; [g.box((u, .066, (p0 + COPE) / 2 + .015), (.045, .035, COPE - p0 - .20), 'trim') for u in (a + .022, b - .022)]
    for u in (ps[0], ps[3]):  # a stone ball on each end
        pr = [(.13, 0.), (.13, .04), (.07, .07), (.06, .10), (.11, .15), (.135, .22), (.11, .30), (.05, .345), (.0, .355)]; z = COPE + .10; k = 9
        for (r0, h0), (r1, h1) in zip(pr, pr[1:]):
            for i in range(k): a0, a1 = 2 * PI * i / k, 2 * PI * (i + 1) / k; am = (a0 + a1) / 2; at = lambda A, R_, h: (u + R_ * math.cos(A), -.06 + R_ * math.sin(A), z + h); t.q([at(a0, r0, h0), at(a1, r0, h0), at(a1, r1, h1), at(a0, r1, h1)][:4 if r1 else 3], 'trim', (math.cos(am) * (h1 - h0 + .001), math.sin(am) * (h1 - h0 + .001), r0 - r1))
    px = LEN - .16; g.box((px, .16, TOP - .68), (.24, .20, .22), 'iron'); g.cyl((px, .13, TOP - .55), (px, .13, TOP - .30), .045, .045, 'iron', 8); g.cyl((px, .15, TOP - .78), (px, .15, .35), .047, .047, 'iron', 8); g.cyl((px, .15, .36), (px, .34, .16), .047, .05, 'iron', 8); [g.cyl((px, .15, v), (px, .15, v + .07), .062, .062, 'iron', 8) for v in (1.2, 3.0, 4.4)]

def pretzel(t, u):
    """the baker's sign: a gilded pretzel hanging from a wrought arm"""
    g = t.g; y, z = .62, 2.86; g.box((u, .52, 3.30), (.035, .98, .035), 'iron'); g.box((u, .06, 3.30), (.07, .03, .34), 'iron'); g.cyl((u, .08, 3.62), (u, .92, 3.32), .011, .011, 'iron', 5); g.cyl((u, 1.01, 3.30), (u, 1.05, 3.30), .034, .010, 'iron', 7)
    half = [(-.105, -.150), (-.065, -.085), (.0, -.005), (.065, .085), (.140, .135), (.212, .110), (.236, .025), (.205, -.075), (.130, -.150), (.0, -.182)]; rope = half + [(-p, q) for p, q in half[-2::-1]]; N = len(rope); mid = []
    for i in range(N - 1):  # one rope of dough, crossed over itself, thick in the belly and thin at its ends
        p0, p1, p2, p3 = (Vector(rope[max(0, min(N - 1, i + k))]) for k in (-1, 0, 1, 2))
        for f in (0, .5): mid.append(.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
    mid.append(Vector(rope[-1])); M = len(mid) - 1; k = 7; ring = []
    for i, c in enumerate(mid):
        d = (mid[min(M, i + 1)] - mid[max(0, i - 1)]).normalized(); across = Vector((-d.y, d.x)); R0 = .015 + .021 * math.sin(PI * i / M) ** 1.5; off = .020 * (1 if i < 7 else -1 if i > M - 7 else 0); ring.append([(u + off + R0 * math.sin(2 * PI * j / k), y + c.x + across.x * R0 * math.cos(2 * PI * j / k), z + c.y + across.y * R0 * math.cos(2 * PI * j / k)) for j in range(k)])
    for i in range(M):
        for j in range(k): A, B, C_, D = ring[i][j], ring[i][(j + 1) % k], ring[i + 1][(j + 1) % k], ring[i + 1][j]; c = (sum((Vector(p) for p in ring[i]), Vector()) + sum((Vector(p) for p in ring[i + 1]), Vector())) / (2 * k); t.q([A, B, C_, D], 'brass', (Vector(A) + Vector(B) + Vector(C_) + Vector(D)) / 4 - c)
    for R_, n in ((ring[0], mid[0] - mid[1]), (ring[-1], mid[-1] - mid[-2])): t.q(R_, 'brass', (0, n.x, n.y))
    [g.cyl((u, y + e * .14, z + .155), (u, y + e * .14, 3.29), .006, .006, 'iron', 4) for e in (-1, 1)]

def build():
    """the piece, and what pack.py and the page need to know about it"""
    import deep
    r = random.Random(97); lo, hi = kit.MB(), kit.MB(); lo.X = kit.frame(1, X, Z0); hi.X = lo.X @ Matrix.Translation((0, OUT, 0)); lo.sure, hi.sure = set(), set(); kit._nb[0] = 0
    def joiner(c, d, mat, rot=None, bare=.4):  # deep.py's: edges planed off, the paint gone from them where hands and boots pass
        b = len(lo.f); kit._worn(lo, c, d, mat, rot); m = lo.mi('wood')
        for i in range(b, len(lo.f)):
            lo.sure.add(i)
            if i in lo.__dict__.get('slope', ()) and len(lo.f[i]) == 4 and r.random() < bare: lo.m[i] = m
    ground(Tools(kit, lo, r), joiner); upper(Tools(kit, hi, r)); pretzel(Tools(kit, lo, r), 5.075)
    page = lambda u, v: [round(-(lo.X @ Vector((u, .176, v))).y, 4), v, round(-(lo.X @ Vector((u, .176, v))).x, 4)]; n = 24; line = lambda v: [page(.3 + (LEN - .6) * i / n, v) for i in range(n + 1)][::-1]
    deep.BOARDS.append({'top': line(3.165), 'low': line(2.875), 'words': LOOK['words'], 'piece': 'bram'})
    deep.MARKS.append({'to': [list(x) for x in lo.X.inverted()], 'L': LEN, 'G': G, 'top': TOP, 'fh': 9., 'z': [Z0, Z0 + LEN], 'shop': True, 'sills': [[a, b, v] for a, b, v, _ in UP], 'pipe': LEN - .16, 'paint': LOOK['paint'], 'trim': LOOK['trim'], 'coat': [LOOK['coat'], LOOK['tone']], 'piece': 'bram'})
    print('bakery front: triangles', sum(len(f) - 2 for g in (lo, hi) for f in g.f)); return [lo.done('bl'), hi.done('bh')]
def strip(o):
    """takes the old front out of the bakery's model, which stands in the street only to throw its shade"""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if all(front_(o.matrix_world @ v.co) for v in f.verts) and not (abs(f.normal.x) > .9 and f.calc_center_median().x > X + .12)], context='FACES'); b.to_mesh(o.data); b.free()
def must(F):
    """the wall behind stones, plaster and panels stays whole: through a hair's gap one would look into the lit room"""
    return {i for i, q in enumerate(F) if q[1] in ('wall5', 'paint2') and newell(q[0]).length > .1 and newell(q[0]).normalized().x < -.9}
def dens(c, n): return (1.35 if c.z < 3.5 else .85) * (.5 if n.z < -.5 else 1)

if __name__ == '__main__':
    os.environ['DEEP'] = '1'; import deep, bpy
    bpy.ops.wm.open_mainfile(filepath=WORK + 'town.blend')
    kit.sc = bpy.context.scene; kit.O = bpy.data.objects
    for k in list(MA):
        if bpy.data.materials.get(k): MA[k] = bpy.data.materials[k]
        else: del MA[k]
    if 'bram' in kit.O: bpy.data.objects.remove(kit.O['bram'])
    parts = build(); strip(kit.O['bakery']) if 'bakery' in kit.O else None; bpy.context.view_layer.update(); F = gather(parts); [bpy.data.objects.remove(o) for o in parts]; other = []
    for o in kit.O:
        if o.type == 'MESH' and o.name not in ('goods', 'yard', 'fallen', 'shut', 'inside_shut'): other += [([o.matrix_world @ o.data.vertices[i].co for i in p.vertices], '', None, 0) for p in o.data.polygons]
    eyes = [W(x, y, z) for z in range(-8, 50, 3) for x in (-6.2, -5.8, -2.5, 2.5, 5.6, 6.0) for y in (.7, 1.7, 3.2)] + [W(x, 7.9, z) for x in (7.6, 9., 12.) for z in (9.8, 12.8, 15.8)]
    for f, new in (('deep_marks.json', deep.MARKS), ('boards.json', deep.BOARDS)): j = json.load(open(WORK + f)) if os.path.exists(WORK + f) else []; json.dump([m for m in j if m.get('piece') != 'bram'] + new, open(WORK + f, 'w'))
    f = tidy(F, eyes, other, must=must(F)); o = mesh('bram', f); print('after tidy', sum(len(q[0]) - 2 for q in f)); plain_photos(); o['fine'] = pack(o, 1024, dens); o['pic'] = 1024; bpy.ops.wm.save_as_mainfile(filepath=WORK + 'town.blend', compress=False)
