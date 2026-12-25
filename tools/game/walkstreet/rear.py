"""The back walls of your own row, seen from your garden and from the path beside the house: a plainer cousin of deep.py's fronts, in a piece of its own ('rear') that the page leaves out while you stand in the street.
rear(K, h): h = the entry of plan.rows(). Local frame as in deep.py: u along the row, y out over the gardens, v up."""
import math, random
from mathutils import Vector, Matrix
import deep_home, deep_more as more
PI = math.pi
def eaves(t, L, top):
    """the lower edge of the back slope (deep.roofed ends it at y = .5, top - .2): boards under it, feet of rafters, a gutter"""
    g, r = t.g, t.r; m = round(L / .7); tilt = Matrix.Rotation(-math.atan2(.38, .50), 3, 'X'); t.q([(0, -.02, top + .19), (L, -.02, top + .19), (L, .49, top - .225), (0, .49, top - .225)], 'wood', (0, -.6, -.8)); [g.box((L * (i + .5) / m, .22, top - .065 + r.uniform(-.004, .004)), (.085, .60, .11), 'wood', tilt) for i in range(m)]
    g.box((L / 2, .485, top - .30), (L, .03, .16), 'wood'); g.box((L / 2, .56, top - .27), (L + .04, .12, .09), 'iron')
def rear(K, h):
    look = h['look']; L, z0, X = h['L'], h['z'], abs(h['x']) + h['deep'] + .02; N, fh = h['floors'], h['fh']; top = 3.55 + (N - 1) * fh + .35; r = random.Random(int(z0 * 10) + 300); g = K.MB(); g.X = Matrix(((0, -1, 0, -X), (-1, 0, 0, -z0), (0, 0, 1, 0), (0, 0, 0, 1))); g.sure = set(); t = deep_home.Tools(K, g, r)
    n = max(2, round(L / 2.9)); lo = 3.42; H = []; door = r.randrange(n)
    for f in range(N):
        for b in range(n):
            if f and r.random() < .16: continue  # not every room has a window at the back
            c = L * (b + .5) / n + r.uniform(-.25, .25); w, hh = (r.choice((.92, 1.02, 1.12)), r.choice((1.30, 1.42))) if f else (1.1, 1.25); v = lo + (f - 1) * fh + .80 if f else 1.25; H.append((c - w / 2, c + w / 2, v, v + hh, f, b))
    D_ = [o for o in H if o[4] == 0 and o[5] == door]; H = [o for o in H if o not in D_]; c = L * (door + .5) / n; dr = (c - .48, c + .48, .20, 2.32); holes = [o[:4] for o in H] + [dr]; coat = look.get('coat') or None
    t.around(0, L, .4, top + .22, holes, 0, 'wall5', step=1.6)
    if coat: t.plaster(.04, L - .04, .5, top - .05, [(*o, .12) for o in holes], coat, 1.12 - look.get('wear', .35) * .9, z0, C=.13)
    t.q([(.02, -.40, .1), (L - .02, -.40, .1), (L - .02, -.40, top + .1), (.02, -.40, top + .1)], 'dark', (0, 1, 0))
    for i, (a, b, v0, v1, f, _) in enumerate(H):  # plain windows: wood in a reveal, a stone sill, a lintel of one piece
        cu, w, hh = (a + b) / 2, b - a, v1 - v0
        for u, e in ((a, 1), (b, -1)): t.q([(u, .036, v0), (u, -.26, v0), (u, -.26, v1), (u, .036, v1)], 'wall5', (e, 0, 0))
        t.q([(a, .036, v1), (b, .036, v1), (b, -.26, v1), (a, -.26, v1)], 'wall5', (0, 0, -1)); t.q([(a, .05, v0), (b, .05, v0), (b, -.26, v0 + .04), (a, -.26, v0 + .04)], 'ashlar', (0, .1, 1))
        g.box((cu, .02, v1 + .10), (w + .36, .10, .20), 'wood' if r.random() < .5 else 'ashlar'); g.box((cu, .07, v0 - .06), (w + .24, .20, .11), 'ashlar'); g.box((cu, -.27, v0 + hh / 2), (w, .02, hh), 'glass')
        for e in (-1, 1): g.box((cu + e * (w / 2 - .03), -.22, v0 + hh / 2), (.06, .07, hh), 'frame')
        for y in (.07, hh - .035): g.box((cu, -.22, v0 + y), (w, .07, .07), 'frame')
        g.box((cu, -.215, v0 + hh / 2), (.06, .07, hh), 'frame'); [g.box((cu, -.235, v0 + hh * y), (w, .035, .028), 'frame') for y in (.36, .68)]
        if r.random() < .45: more.boards(t, a, b, v0, v1, 'paint0', lost=(r.choice((-1, 1)),) if r.random() < .4 else ())
    a, b, v0, v1 = dr; c = (a + b) / 2  # the garden door of planks, two steps, a slab over it
    for u, e in ((a, 1), (b, -1)): t.q([(u, .036, v0), (u, -.2, v0), (u, -.2, v1), (u, .036, v1)], 'wall5', (e, 0, 0))
    t.q([(a, .036, v1), (b, .036, v1), (b, -.2, v1), (a, -.2, v1)], 'wall5', (0, 0, -1)); [g.box((a + (b - a) * (i + .5) / 5, -.17 + r.uniform(-.004, .004), (v0 + v1) / 2), ((b - a) / 5 - .006, .05, v1 - v0), 'paint2') for i in range(5)]; [g.box((c, -.135, v0 + y), (.8, .015, .05), 'iron') for y in (.35, 1.7)]
    g.box((c, .22, .11), (1.3, .5, .20), 'step'); g.box((c, .16, v1 + .12), (1.4, .40, .10), 'ashlar')
    k = round(L / 1.1); [g.box((L * (i + .5) / k, .0, .25), (L / k - .004, .16 + r.uniform(-.008, .012), .5), 'trim') for i in range(k)]  # foot
    eaves(t, L, top)
    px = L - .3; g.cyl((px, .56, top - .30), (px, .12, top - .75), .042, .042, 'iron', 6); g.cyl((px, .12, top - .71), (px, .12, .2), .045, .045, 'iron', 6)
    s0 = r.uniform(.8, L - 2.8)
    if not a - 2.1 < s0 < b + .25 and r.random() < .8:  # a lean-to for coal
        g.box((s0 + .9, .62, 1.12), (1.9, 1.24, 2.2), 'wall5'); t.q([(s0 - .15, 1.36, 2.18), (s0 + 1.95, 1.36, 2.18), (s0 + 1.95, .0, 2.72), (s0 - .15, .0, 2.72)], h['roof'], (0, .4, .9), [(0, 0), (2.1, 0), (2.1, 1.46), (0, 1.46)])
    import deep; at_ = look.get; I = g.X.inverted(); deep.MARKS.append({'piece': 'rear', 'to': [list(x) for x in I], 'L': L, 'G': lo, 'top': top, 'fh': fh, 'z': [z0, z0 + L], 'shop': False, 'sills': [[o[0], o[1], o[2]] for o in H], 'pipe': px, 'paint': at_('paint', (.62, 1.12, .74)), 'trim': at_('trim', (1, 1, 1)), 'coat': [coat or 'wall5', at_('tone', (1, 1, 1))]})
    print('back wall at', round(z0, 1), 'triangles', sum(len(f) - 2 for f in g.f)); return [g.done('rear')]
