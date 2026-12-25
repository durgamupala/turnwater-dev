"""The ground floor of a house without a shop, in the pattern of deep.py: brick wall with plaster on it, stones at the foot, windows set back behind sills, a front door with steps, all in real depth.
ground(K, g, h, paint, paint2) builds from the pavement up to the band at the first floor and returns where the openings are; deep.py calls it wherever shop is False, before it bends the house.
K = the kit module, g = the open MB with g.X and g.sure set, h = the entry of the house. Local frame as in deep.py: u along the street, y out over it, v up. h['corners'] = 'stones' leaves the ends to deep.py's corner stones, 'plain' runs the plaster round to the end. All else that differs from house to house stands in h['home'] (see DEFAULT); the same words are in far_row.json."""
import math, os, random
from mathutils import Vector, Matrix, noise
PI = math.pi; PAVE = .12
DEFAULT = dict(
    G=3.55,             # height of the band at the first floor
    bays=3, door=0,     # how many openings, which of them is the door (counted along u)
    case='pillars',     # round the door: 'pillars' (flat pillars and a beam), 'arch' (round top with a fan light), 'hood' (plain frame under a stone slab on brackets)
    leaf='panels',      # the door itself: 'panels', 'pair' (two narrow leaves) or 'planks'
    steps=2,            # 1 to 3; only the first stands on the pavement, the others lie in the door's own depth
    door_w=1.12, win_w=1.04, win_h=1.72, win_v=1.10,
    window='sash',      # 'sash' (upper half slides before the lower) or 'casement' (two wings)
    frame='stones',     # round the windows: 'stones' (single blocks, long and short) or 'moulded' (one drawn frame, far fewer triangles)
    shutters='slats',   # 'slats', 'boards' or ''
    lost=(),            # shutters that are gone: (window counted from 0, side -1 or 1)
    foot=.62,           # height of the foot of big stones
    wall='wall2',       # the plaster; 'wall5' = bare brick, 'stone' = cut blocks
    keep=.62,           # how much of the plaster is left: .3 = a great deal gone, .62 = two or three places, .9 = whole
    grain=.12,          # how fine the broken edge of the plaster is cut
    fine=2,             # 2 = every stone has worn edges; 1 = only the door's own stones, a third fewer triangles for a house in the shade or far from where you walk
    grate=1, scraper=True, lit=.3)
def smooth(a, b, x): t = max(0., min(1., (x - a) / (b - a))); return t * t * (3 - 2 * t)
class Tools:
    """loose faces that know their outside, and the few shapes everything here is made of"""
    def __init__(s, K, g, r): s.K, s.g, s.r = K, g, r
    def q(s, ps, mat, n, uv=None):
        ps = [Vector(p) for p in ps]
        if s.K.newell(ps).dot(Vector(n)) < 0: ps = ps[::-1]; uv = uv[::-1] if uv else None
        s.g.sure.add(len(s.g.f)); s.K._face(s.g, ps, mat, uv)
    def rect(s, u0, u1, v0, v1, y, mat, n=(0, 1, 0), step=.8):
        nu, nv = max(1, round((u1 - u0) / step)), max(1, round((v1 - v0) / step)); U = lambda i: u0 + (u1 - u0) * i / nu; V = lambda j: v0 + (v1 - v0) * j / nv
        for i in range(nu):
            for j in range(nv): s.q([(U(i), y, V(j)), (U(i + 1), y, V(j)), (U(i + 1), y, V(j + 1)), (U(i), y, V(j + 1))], mat, n)
    def rect_side(s, u, e, y0, y1, v0, v1, mat, step=2.):
        """an end wall, looking along the street"""
        n, m = max(1, round((y1 - y0) / step)), max(1, round((v1 - v0) / step)); Y = lambda i: y0 + (y1 - y0) * i / n; V = lambda j: v0 + (v1 - v0) * j / m
        for i in range(n):
            for j in range(m): s.q([(u, Y(i), V(j)), (u, Y(i + 1), V(j)), (u, Y(i + 1), V(j + 1)), (u, Y(i), V(j + 1))], mat, (e, 0, 0))
    def around(s, u0, u1, v0, v1, holes, y, mat, step=.8):
        """a wall with rectangular holes in it"""
        us = sorted({u0, u1, *[round(x, 4) for o in holes for x in o[:2] if u0 < x < u1]}); vs = sorted({v0, v1, *[round(x, 4) for o in holes for x in o[2:4] if v0 < x < v1]})
        for a, b in zip(us, us[1:]):
            for c, d in zip(vs, vs[1:]):
                if not any(o[0] < (a + b) / 2 < o[1] and o[2] < (c + d) / 2 < o[3] for o in holes): s.rect(a, b, c, d, y, mat, step=step)
    def moulding(s, prof, u0, u1, mat, step=1.05, gap=.0015):
        """a profile (y, v), from its lowest point up, drawn along the house in pieces of about a metre that touch each other"""
        n = max(1, round((u1 - u0) / step))
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n + gap, u0 + (u1 - u0) * (i + 1) / n - gap; dy = s.r.uniform(-.005, .005); P = [(y + dy, v) for y, v in prof]
            for (y0, w0), (y1, w1) in zip(P, P[1:]): s.q([(a, y0, w0), (b, y0, w0), (b, y1, w1), (a, y1, w1)], mat, (0, (w1 - w0) or 1e-6, y0 - y1))
            for u, e in ((a, -1), (b, 1)): s.q([(u, y, v) for y, v in P] + [(u, -.02, P[-1][1]), (u, -.02, P[0][1])], mat, (e, 0, 0))
    def drawn(s, a, b, v0, v1, prof, mat):
        """a frame drawn round three sides of an opening, mitred at the corners; prof = (distance from the opening, y)"""
        for (d0, y0), (d1, y1) in zip(prof, prof[1:]):
            n = lambda out: (out[0] * (y0 - y1), abs(d1 - d0) + 1e-6, out[1] * (y0 - y1))
            for e, u in ((-1, a), (1, b)): s.q([(u + e * d0, y0, v0), (u + e * d1, y1, v0), (u + e * d1, y1, v1 + d1), (u + e * d0, y0, v1 + d0)], mat, n((e, 0)))
            s.q([(a - d0, y0, v1 + d0), (b + d0, y0, v1 + d0), (b + d1, y1, v1 + d1), (a - d1, y1, v1 + d1)], mat, n((0, 1)))
    def plaster(s, u0, u1, v0, v1, holes, mat, keep, seed, C=.12, T=.036, under='wall4'):
        """plaster of a finger's thickness, fallen off where water gets at it: at the foot, at the ends and below a sill. holes = (u0, u1, v0, v1, margin): the coat runs up to that far from the opening"""
        nu, nv = max(1, round((u1 - u0) / C)), max(1, round((v1 - v0) / C)); cu, cv = (u1 - u0) / nu, (v1 - v0) / nv; N = noise.noise
        def field(u, v):
            f = N((u * .55 + 7, v * .55, seed)) * .9 + N((u * 1.7, v * 1.7, seed + 4)) * .45 + N((u * 5.2, v * 5.2, 1.)) * .14 + keep - .40 * math.exp(-((v - v0) / .30) ** 2) - .30 * math.exp(-min(u - u0, u1 - u) / .22)
            for a, b, c, d, *m in holes:
                m = m[0] if m else .2; f = min(f, 5 * (max(a - u, u - b, c - v, v - d) - m))
                if v < c: f -= .20 * math.exp(-((u - (a + b) / 2) / .5) ** 2) * math.exp(-(c - v) / .5)
            return f
        def out(p, w): u, v = p; e = .03; x, y = field(u + e, v) - field(u - e, v), field(u, v + e) - field(u, v - e); l = math.hypot(x, y) or 1.; return u - x / l * w, v - y / l * w
        rough = lambda p: (p[0] + .014 * N((p[0] * 14., p[1] * 14., 5.)), p[1] + .014 * N((p[0] * 14., p[1] * 14., 6.)))
        pt = lambda i, j: (u0 + i * cu, v0 + j * cv); F = [[field(*pt(i, j)) for i in range(nu + 1)] for j in range(nv + 1)]; used = set()
        full = lambda i, j: 0 <= i < nu and 0 <= j < nv and (i, j) not in used and min(F[j][i], F[j][i + 1], F[j + 1][i], F[j + 1][i + 1]) > 0
        for j in range(nv):
            for i in range(nu):
                if full(i, j):
                    w = k = 1
                    while w < 9 and full(i + w, j): w += 1
                    while k < 9 and all(full(i + x, j + k) for x in range(w)): k += 1
                    used |= {(i + x, j + y) for x in range(w) for y in range(k)}; a, b = pt(i, j), pt(i + w, j + k); s.q([(a[0], T, a[1]), (b[0], T, a[1]), (b[0], T, b[1]), (a[0], T, b[1])], mat, (0, 1, 0))
        for j in range(nv):
            for i in range(nu):
                c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; f = [F[y][x] for x, y in c]
                if min(f) > 0 or max(f) <= 0: continue
                P, cut = [], []
                for a, b, fa, fb in zip(c, c[1:] + c[:1], f, f[1:] + f[:1]):
                    pa, pb = pt(*a), pt(*b)
                    if fa > 0: P.append((pa, False))
                    if (fa > 0) != (fb > 0): t = fa / (fa - fb); m = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t); P.append((m, True)); cut.append(m)
                Q = [(*(rough(p) if x else p), T - (.010 if x else 0)) for p, x in P]
                if len(P) > 2: s.q([(u, y, v) for u, v, y in Q], mat, (0, 1, 0))
                if len(cut) == 2 and not any(a - .5 < cut[0][0] < b + .5 and c_ - .4 < cut[0][1] < d + .4 and max(a - cut[0][0], cut[0][0] - b, c_ - cut[0][1], cut[0][1] - d) < m[0] + .03 for a, b, c_, d, *m in holes if m):  # behind a stone frame nobody sees the edge
                    w = [.035 + .04 * (.5 + .5 * N((p[0] * 3.1, p[1] * 3.1, 8.))) for p in cut]; o = [out(p, x) for p, x in zip(cut, w)]; p0, p1 = rough(cut[0]), rough(cut[1]); m = (sum(x[0][0] for x in P) / len(P), sum(x[0][1] for x in P) / len(P)); n = Vector(((p0[0] + p1[0]) / 2 - m[0], 0, (p0[1] + p1[1]) / 2 - m[1]))
                    s.q([(p0[0], .015, p0[1]), (p1[0], .015, p1[1]), (p1[0], T - .010, p1[1]), (p0[0], T - .010, p0[1])], mat, n if n.length > 1e-5 else (0, 0, 1)); s.q([(o[0][0], .0015, o[0][1]), (o[1][0], .0015, o[1][1]), (p1[0], .015, p1[1]), (p0[0], .015, p0[1])], under, n * .3 + Vector((0, 1, 0)))
def window(t, a, b, v0, v1, o, lit, i, paint2):
    g, r = t.g, t.r; D = .30; cu, w, hh = (a + b) / 2, b - a, v1 - v0
    for u, n in ((a, 1), (b, -1)): t.q([(u, .03, v0), (u, -D, v0), (u, -D, v1), (u, .03, v1)], 'trim', (n, 0, 0))
    t.q([(a, .03, v1), (b, .03, v1), (b, -D, v1), (a, -D, v1)], 'trim', (0, 0, -1)); t.q([(a, .04, v0 + .012), (b, .04, v0 + .012), (b, -D, v0 + .05), (a, -D, v0 + .05)], 'trim', (0, .1, 1))
    if o['frame'] == 'stones':
        n = 4
        for e, u in ((-1, a), (1, b)):
            for k in range(n): l = (.26 if (k + i) % 2 else .17) + r.uniform(-.015, .015); g.box((u + e * (l / 2 - .006), .005, v0 + hh * (k + .5) / n), (l, .13 + r.uniform(-.008, .012), hh / n - .004), 'trim')
        for k in (-1, 0, 1): g.box((cu + k * (w + .5) / 3, .008 + (.018 if k == 0 else 0), v1 - .006 + (.165 if k == 0 else .145)), ((w + .5) / 3 - .003, .14, .33 if k == 0 else .29), 'trim')  # three stones, close against each other
    else: t.drawn(a, b, v0 - .02, v1, [(0, .03), (.0, .085), (.035, .085), (.05, .06), (.13, .06), (.15, .10), (.19, .10), (.20, .0)], 'trim'); t.moulding([(.02, v1 + .20), (.12, v1 + .22), (.14, v1 + .28), (.02, v1 + .31)], a - .25, b + .25, 'trim', 3)
    t.moulding([(.02, v0 - .16), (.09, v0 - .15), (.10, v0 - .09), (.17, v0 - .08), (.17, v0 - .01), (-.02, v0 + .02)], a - .22, b + .22, 'trim', 3)
    g.box((cu, -D - .01, v0 + hh / 2), (w, .03, hh), lit)
    for e in (-1, 1): g.box((cu + e * (w / 2 - .03), -D + .06, v0 + hh / 2), (.07, .11, hh), 'frame')
    for y in (.075, hh - .035): g.box((cu, -D + .06, v0 + y), (w, .11, .08), 'frame')
    if o['window'] == 'sash':  # the upper half stands a thumb further out than the lower
        m = v0 + hh * .5; g.box((cu, -D + .06, m), (w - .1, .07, .05), 'frame')
        for y0, y1, y in ((v0 + .1, m, .025), (m, v1 - .06, .055)):
            for e in (-1, 1): g.box((cu + e * (w / 2 - .085), -D + y, (y0 + y1) / 2), (.05, .035, y1 - y0), 'frame')
            g.box((cu, -D + y, (y0 + y1) / 2), (.024, .03, y1 - y0), 'frame')
        g.box((cu, -D + .055, m + (v1 - m) * .5), (w - .1, .03, .024), 'frame')
    else:
        g.box((cu, -D + .06, v0 + hh / 2), (.085, .11, hh), 'frame')
        for y in (.36, .69): g.box((cu, -D + .035, v0 + hh * y), (w, .035, .026), 'frame')
    if not o['shutters']: return
    for e, u in ((-1, a), (1, b)):
        if (i, e) in [tuple(x) for x in o['lost']]: [g.box((u + e * .235, .10, v0 + hh * y), (.05, .06, .05), 'iron') for y in (.2, .8)]; continue  # only its two pins are left
        sw = w / 2 - .01; x0 = u + e * .03; c = Matrix.Rotation(r.choice((.03, .05, .08)) * e, 3, 'Z') @ Matrix.Rotation(r.uniform(-.008, .008), 3, 'Y'); at = lambda x, y, z: Vector((x0, .135, v0 + hh / 2)) + c @ Vector((e * x, y, z)); mat = paint2.replace('paint', 'slat') if o['shutters'] == 'slats' else paint2
        g.box(at(sw / 2, 0, 0), (sw, .04, hh - .02), mat, c)
        if o['shutters'] == 'boards': [g.box(at(sw / 2, .028, hh * y), (sw - .03, .022, .11), paint2, c) for y in (-.33, .33)]
        for y in (-.30, .30): g.box(at(.09, .036, hh * y), (.22, .014, .034), 'iron', c)
        g.box((x0 + e * (sw + .02), .115, v0 - .02), (.035, .10, .05), 'iron')  # the catch that holds it open
def door(t, a, b, o, paint, paint2):
    """returns (sill, head): where the way in begins and how high its opening goes"""
    g, r = t.g, t.r; cu, w = (a + b) / 2, b - a; n = max(1, min(3, o['steps'])); rise = .15; top = PAVE + n * rise; D = .34 + .27 * (n - 1); arch = o['case'] == 'arch'; h = 2.16; head = top + h + (.42 if not arch else 0); R_ = w / 2; crown = head + (R_ if arch else 0)
    for k in range(n):  # worn hollow in the middle, where three hundred years of feet have passed
        y0, y1 = (.34 if k == 0 else -.02 - .27 * (k - 1)), (-.02 - .27 * k if k < n - 1 else -D); x = .20 if k == 0 else 0; v = PAVE + rise * (k + 1); us = [a - x + (w + 2 * x) * i / 6 for i in range(7)]; dip = lambda u: .014 * math.exp(-((u - cu) / .3) ** 2)
        for u, u_ in zip(us, us[1:]):
            m = y0 - .035; t.q([(u, m, v - dip(u)), (u_, m, v - dip(u_)), (u_, y1, v - dip(u_) * .4), (u, y1, v - dip(u) * .4)], 'step', (0, 0, 1)); t.q([(u, y0, v - .035), (u_, y0, v - .035), (u_, m, v - dip(u_)), (u, m, v - dip(u))], 'step', (0, 1, 1)); t.q([(u, y0, v - rise - .06), (u_, y0, v - rise - .06), (u_, y0, v - .035), (u, y0, v - .035)], 'step', (0, 1, 0))
        if k == 0: [t.q([(u, y0, v - rise - .06), (u, -.02, v - rise - .06), (u, -.02, v), (u, y0 - .035, v), (u, y0, v - .035)], 'step', (e, 0, 0)) for u, e in ((us[0], -1), (us[-1], 1))]
    for u, e in ((a, 1), (b, -1)): t.q([(u, .03, PAVE - .02), (u, -D, PAVE - .02), (u, -D, head), (u, .03, head)], 'trim', (e, 0, 0))
    arc = [(cu - R_ * math.cos(PI * i / 12), head + R_ * math.sin(PI * i / 12)) for i in range(13)]
    if arch:
        for i, (p, q_) in enumerate(zip(arc, arc[1:])): t.q([(p[0], .03, p[1]), (q_[0], .03, q_[1]), (q_[0], -D, q_[1]), (p[0], -D, p[1])], 'trim', (cu - (p[0] + q_[0]) / 2, 0, head - (p[1] + q_[1]) / 2))
    else: t.q([(a, .03, head), (b, .03, head), (b, -D, head), (a, -D, head)], 'pale', (0, 0, -1))
    # the leaf, its frame, the light above it
    bar = top + 2.10; fr = .07; [g.box((u, -D + .06, (top + head) / 2), (fr, .12, head - top), 'pale') for u in (a + fr / 2, b - fr / 2)]; g.box((cu, -D + .07, bar + .03), (w, .14, .08), 'pale'); lw = w - 2 * fr
    if arch:
        t.q([(p[0], -D + .02, p[1]) for p in arc] + [(b, -D + .02, bar), (a, -D + .02, bar)], 'glass', (0, 1, 0)); rin = lambda s_: [(cu + (p[0] - cu) * s_, head + (p[1] - head) * s_) for p in arc]; I = rin(.86)
        for p, q_, i, j in zip(arc, arc[1:], I, I[1:]): t.q([(p[0], -D + .10, p[1]), (q_[0], -D + .10, q_[1]), (j[0], -D + .10, j[1]), (i[0], -D + .10, i[1])], 'pale', (0, 1, 0)); t.q([(i[0], -D + .10, i[1]), (j[0], -D + .10, j[1]), (j[0], -D + .02, j[1]), (i[0], -D + .02, i[1])], 'pale', (cu - i[0], 0, head - i[1]))
        for x in (30, 60, 90, 120, 150): f = math.radians(x); l = R_ * .70; g.box((cu + math.cos(f) * (.13 + l / 2), -D + .045, head + math.sin(f) * (.13 + l / 2)), (l, .03, .024), 'frame', Matrix.Rotation(-f, 3, 'Y'))
        for i in range(8): f, k = PI * i / 8, PI * (i + 1) / 8; t.q([(cu + math.cos(x) * R, -D + .055, head + math.sin(x) * R) for x, R in ((f, .16), (k, .16), (k, .12), (f, .12))], 'frame', (0, 1, 0))
        g.box((cu, -D + .05, head - .0), (w - .1, .05, .04), 'frame')
    else:
        g.box((cu, -D + .02, (bar + head) / 2), (lw, .03, head - bar), 'glass'); [g.box((cu + e * lw / 3 / 2, -D + .05, (bar + head) / 2 + .02), (.028, .04, head - bar), 'frame') for e in (-1, 1)]; g.box((cu, -D + .07, head - .03), (w, .12, .06), 'pale')
    J = lambda c, d, m=paint: t.K._worn(g, c, d, m, None); y = -D + .02; z0, z1 = top + .012, bar - .01; H = z1 - z0
    if o['leaf'] == 'planks':
        m = 6; [J((a + fr + lw * (i + .5) / m, y + r.uniform(-.004, .004), z0 + H / 2), (lw / m - .003, .06, H)) for i in range(m)]; [g.box((a + fr + lw * .42, y + .042, z0 + H * v), (lw * .84, .012, .06), 'iron') for v in (.16, .84)]; knob = (b - fr - .11, 1.02)
    else:
        leaves = [(a + fr, b - fr)] if o['leaf'] == 'panels' else [(a + fr, cu - .004), (cu + .004, b - fr)]
        for c, d in leaves:
            W_ = d - c; m = (c + d) / 2; [g.box((m, y - .03, z0 + H * (i + .5) / 6), (W_, .03, H / 6), paint) for i in range(6)]; s_ = .105 if len(leaves) == 1 else .08; [J((x, y + .01, z0 + H / 2), (s_, .06, H)) for x in (c + s_ / 2, d - s_ / 2)]
            for v, k in ((.10, .20), (.47, .17), (.965, .15)): J((m, y + .01, z0 + H * v), (W_ - 2 * s_, .058, k))
            cols = [m] if len(leaves) == 2 else [m - (W_ - 2 * s_) / 4 - .012, m + (W_ - 2 * s_) / 4 + .012]; pw = (W_ - 2 * s_ - (.09 if len(cols) == 2 else 0)) / len(cols)
            if len(cols) == 2: J((m, y + .009, z0 + H * .53), (.09, .056, H * .82))
            for x in cols:
                for v0, v1 in ((.155, .43), (.51, .925)): J((x, y - .002, z0 + H * (v0 + v1) / 2), (pw - .07, .05, H * (v1 - v0) - .07))  # raised panels; the board behind them is in short pieces and a finger further back, because the house's lean bends every corner by itself and one long board would come up through them
        if len(leaves) == 2: [t.K._box(g, (cu, y + .04, z0 + H * (i + .5) / 6), (.04, .075, H / 6), paint, None) for i in range(6)]  # a strip over the joint of the two leaves
        knob = ((cu if len(leaves) == 1 else cu - .06), .98) if len(leaves) == 2 else (b - fr - .055, 1.0)
        g.box((cu if len(leaves) == 1 else leaves[0][0] + (leaves[0][1] - leaves[0][0]) / 2, y + .042, z0 + H * .47), (.24, .008, .055), 'brass')
    g.cyl((knob[0], y + .03, top + knob[1]), (knob[0], y + .075, top + knob[1]), .012, .012, 'brass', 6); g.cyl((knob[0], y + .07, top + knob[1]), (knob[0], y + .115, top + knob[1]), .036, .028, 'brass', 10)
    g.box((cu, -D + .03, top + .012), (lw, .16, .03), 'step')  # the threshold
    # round it
    if o['case'] == 'pillars':
        for e, u in ((-1, a), (1, b)): x = u + e * .13; g.box((x, .06, (top + .34) / 2 - .01), (.30, .20, top + .36), 'trim'); g.box((x, .045, (top + .34 + head - .1) / 2), (.24, .15, head - .1 - top - .34), 'trim'); g.box((x, .055, head - .04), (.28, .18, .05), 'trim'); g.box((x, .065, head + .045), (.31, .21, .11), 'trim')
        t.rect(a - .27, b + .27, head + .10, head + .32, .11, 'trim', step=3); [t.q([(u, -.02, head + .1), (u, .11, head + .1), (u, .11, head + .32), (u, -.02, head + .32)], 'trim', (e, 0, 0)) for u, e in ((a - .27, -1), (b + .27, 1))]; t.q([(a - .27, .0, head + .10), (b + .27, .0, head + .10), (b + .27, .11, head + .10), (a - .27, .11, head + .10)], 'trim', (0, 0, -1))
        t.rect(a, b, head, head + .10, .02, 'trim', step=3); t.moulding([(.10, head + .32), (.16, head + .335), (.18, head + .38), (.29, head + .40), (.30, head + .46), (.0, head + .52)], a - .36, b + .36, 'trim', 4); m = .27, .52
    elif arch:
        o_ = [(cu + (p[0] - cu) * (1 + .15 / R_), head + (p[1] - head) * (1 + .15 / R_)) for p in arc]; X0, X1, Y1 = a - .30, b + .30, crown + .30; far = [(X0, head + (Y1 - head) * i / 4) for i in range(4)] + [(X0 + (X1 - X0) * i / 4, Y1) for i in range(5)] + [(X1, Y1 - (Y1 - head) * i / 4) for i in range(1, 5)]
        for p, q_, k, l, f0, f1 in zip(arc, arc[1:], o_, o_[1:], far, far[1:]):
            n_ = (p[0] + q_[0] - 2 * cu, 0, p[1] + q_[1] - 2 * head); t.q([(p[0], .10, p[1]), (q_[0], .10, q_[1]), (l[0], .10, l[1]), (k[0], .10, k[1])], 'trim', (0, 1, 0)); t.q([(k[0], .10, k[1]), (l[0], .10, l[1]), (l[0], .045, l[1]), (k[0], .045, k[1])], 'trim', n_); t.q([(p[0], .10, p[1]), (q_[0], .10, q_[1]), (q_[0], .03, q_[1]), (p[0], .03, p[1])], 'trim', [-x for x in n_]); t.q([(k[0], .045, k[1]), (l[0], .045, l[1]), (f1[0], .045, f1[1]), (f0[0], .045, f0[1])], 'trim', (0, 1, 0))
        for e, u in ((-1, a), (1, b)):
            for k in range(4): v = -.03 + (head + .03) * (k + .5) / 4; g.box((u + e * .15, .0, v), (.30, .10 + r.uniform(0, .012), (head + .03) / 4 - .004), 'trim')
            g.box((u + e * .075, -.03, head - .03), (.22, .31, .09), 'trim'); t.q([(u + e * .30, -.02, head), (u + e * .30, .045, head), (u + e * .30, .045, Y1), (u + e * .30, -.02, Y1)], 'trim', (e, 0, 0))
        g.box((cu, .07, crown + .09), (.17, .15, .30), 'trim'); t.moulding([(.02, Y1), (.09, Y1 + .01), (.11, Y1 + .06), (.0, Y1 + .09)], X0 - .03, X1 + .03, 'trim', 3); m = .30, .39
    else:
        t.drawn(a, b, top - .15, head, [(0, .03), (.0, .09), (.04, .09), (.055, .06), (.15, .06), (.17, .105), (.21, .105), (.22, .0)], 'trim')
        for e, u in ((-1, a), (1, b)): x = u + e * .11; g.box((x, .055, (top + .13) / 2 - .01), (.24, .16, top + .15), 'trim'); t.g.box((x, .12, head + .33), (.12, .22, .16), 'trim'); g.box((x, .085, head + .21), (.10, .13, .10), 'trim')
        t.moulding([(.0, head + .40), (.36, head + .41), (.40, head + .45), (.40, head + .50), (.0, head + .56)], a - .30, b + .30, 'trim', 4); m = .22, .56
    return top, crown, m
def ground(K, g, h, paint, paint2):
    o = {**DEFAULT, **h.get('home', {})}; L, z0 = h['L'], h['z']; r = random.Random(int(z0 * 10) + 71 * h['s']); t = Tools(K, g, r); G = o['G']; n = o['bays']; ends = (.02, L - .02) if h.get('corners') == 'plain' else (.30, L - .30); g.__dict__.setdefault('sure', set()); first = len(g.f); worn = g.box
    def plain(c, d, mat, rot=None): b = len(g.f); K._box(g, c, d, mat, rot); g.sure.update(range(b, len(g.f)))
    cu = [L * (i + .5) / n for i in range(n)]; di = o['door']; a, b = cu[di] - o['door_w'] / 2, cu[di] + o['door_w'] / 2; top, crown, m = door(t, a, b, o, paint, paint2)
    if o['fine'] < 2: g.box = lambda c, d, mat, rot=None: (plain if mat == 'trim' else worn)(c, d, mat, rot)
    W = [(cu[i] - o['win_w'] / 2, cu[i] + o['win_w'] / 2, o['win_v'], o['win_v'] + o['win_h']) for i in range(n) if i != di]; lits = [('lit' if r.random() < o['lit'] else 'glass') for _ in W]
    for i, (w, l) in enumerate(zip(W, lits)): window(t, *w, o, l, i, paint2)
    holes = [(a, b, PAVE - .3, crown if o['case'] != 'arch' else crown + .12)] + W; bare = {'wall5': 'wall5', 'stone': 'stone'}.get(o['wall'], 'wall5'); t.around(0, L, o['foot'] - .08, G + .02, holes, 0, bare)
    if o['wall'] not in ('wall5', 'stone'): t.plaster(*ends, o['foot'] + .02, G - .03, [(a, b, 0, crown, m[0] - .05)] + [(*w, .13) for w in W], o['wall'], o['keep'], z0, C=o.get('grain', .12))
    # the foot: big stones, a sloping top that sheds the rain, cut away for the door and for the cellar's light
    f = o['foot']; gr = None
    if o['grate'] and f > .5: i = [k for k in range(n) if k != di][(o['grate'] - 1) % (n - 1)]; gr = (cu[i] - .34, cu[i] + .34)
    edge = {'pillars': .282, 'arch': .302}.get(o['case'], .232); runs = [(0, a - edge), (b + edge, L)]
    if gr: runs = [q for x, y in runs for q in (((x, gr[0]), (gr[1], y)) if x < gr[0] and gr[1] < y else ((x, y),))]
    for x, y in runs:
        k = max(1, round((y - x) / .85)); c = [x + (y - x) * (i + (r.uniform(-.12, .12) if 0 < i < k else 0)) / k for i in range(k + 1)]; [g.box(((p + q_) / 2, .0, (f - .1) / 2), (q_ - p - .003, .17 + r.uniform(-.006, .010), f + .1), 'trim') for p, q_ in zip(c, c[1:])]; t.moulding([(.085, f - .005), (.10, f + .01), (.02, f + .075)], x, y, 'trim', 1.6)
    if gr:
        x, y = gr; c = (x + y) / 2; g.box((c, .0, f - .08), (y - x + .002, .17, .17), 'trim'); g.box((c, .0, .10), (y - x + .002, .17, .16), 'trim'); t.moulding([(.085, f - .005), (.10, f + .01), (.02, f + .075)], x, y, 'trim', 3); t.rect(x, y, .15, f - .15, -.16, 'dark', step=3)
        for u, e in ((x, 1), (y, -1)): t.q([(u, .085, .17), (u, -.16, .17), (u, -.16, f - .16), (u, .085, f - .16)], 'trim', (e, 0, 0))
        t.q([(x, .08, .178), (y, .08, .178), (y, -.16, .178), (x, -.16, .178)], 'trim', (0, 0, 1)); [g.box((x + (y - x) * (i + .5) / 6, .02, f / 2 + .01), (.02, .02, f - .30), 'iron') for i in range(6)]
    if o['scraper']:  # for muddy boots, beside the step
        u = b + edge + .14 if b + edge + .4 < L else a - edge - .14; [g.box((u + e * .11, .20, PAVE + .08), (.018, .03, .20), 'iron') for e in (-1, 1)]; g.box((u, .20, PAVE + .125), (.22, .012, .035), 'iron')
    if o['fine'] < 2: del g.box
    if os.environ.get('COUNT'):
        c = {}
        for x, m_ in zip(g.f[first:], g.m[first:]): c[g.names[m_]] = c.get(g.names[m_], 0) + len(x) - 2
        print(c)
    print('ground floor: triangles', sum(len(x) - 2 for x in g.f[first:])); return dict(door=(a, b, top, crown), windows=[(*w, l) for w, l in zip(W, lits)], foot=f, G=G, paint=paint, sills=[[w[0], w[1], w[2]] for w in W])
