"""A house of the street modelled in real depth (trial, 25 Dec): plaster that has a thickness and has fallen off the bricks, stones that stand out one by one, deep openings, a shop front of wood, a moulded cornice, tiles laid in courses, and the whole house leaning and sagging a little.
house(h) takes the same list entry as town.py's dwelling(); road(x, z) is how high the worn road lies at that place. Local frame: u along the street, y out over it, v up."""
import math, random
from mathutils import Vector, Matrix, noise
PI = math.pi
def smooth(a, b, x): t = max(0., min(1., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def road(x, z):
    """metres above the old flat road: highest in the middle, falling to a gutter before each kerb, worn hollow where wheels run, sunk here and there"""
    a = abs(x); h = .085 * (1 - (a / 5.0) ** 2) - .03 if a < 5. else -.03; h -= .055 * math.exp(-((a - 4.98) / .22) ** 2)
    for c in (1.03 + .2 * math.sin(z * .09), 2.45 + .2 * math.sin(z * .09)): h -= .022 * math.exp(-((a - c) / .22) ** 2)
    return h + .028 * noise.noise((x * .42, z * .42, 3.)) + .012 * noise.noise((x * 1.3, z * 1.3, 9.))
def house(K, h, sign):
    """K = the kit module"""
    s, X, z0, L = h['s'], abs(h['x']), h['z'], h['L']; g = K.MB(); g.X = K.frame(s, X, z0); g.sure = set(); r = random.Random(int(z0 * 10) + 5); fh = h['fh']; G = 3.55; N = h['floors']; top = G + (N - 1) * fh + .35; depth = h['deep']; paint = f"paint{(h['k'] + 2) % 4}"; paint2 = f"paint{h['k'] % 4}"
    def q(ps, mat, n, uv=None):  # a loose face that looks toward n
        ps = [Vector(p) for p in ps]
        if K.newell(ps).dot(Vector(n)) < 0: ps = ps[::-1]; uv = uv[::-1] if uv else None
        g.sure.add(len(g.f)); K._face(g, ps, mat, uv)
    def rect(u0, u1, v0, v1, y, mat, n=(0, 1, 0), step=.8):
        nu, nv = max(1, round((u1 - u0) / step)), max(1, round((v1 - v0) / step))
        for i in range(nu):
            for j in range(nv): a, b, c, d = u0 + (u1 - u0) * i / nu, u0 + (u1 - u0) * (i + 1) / nu, v0 + (v1 - v0) * j / nv, v0 + (v1 - v0) * (j + 1) / nv; q([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], mat, n)
    def moulding(prof, u0, u1, mat, step=1.05, ends=True, miss=()):
        """a profile (y, v) drawn along the house in stones of about a metre; a missing or broken stone now and then"""
        n = max(1, round((u1 - u0) / step))
        for i in range(n):
            if i in miss: continue
            a, b = u0 + (u1 - u0) * i / n + .004, u0 + (u1 - u0) * (i + 1) / n - .004; dy, dv = r.uniform(-.008, .008), r.uniform(-.006, .006); P = [(y + dy, v + dv) for y, v in prof]
            for (y0, v0), (y1, v1) in zip(P, P[1:]): q([(a, y0, v0), (b, y0, v0), (b, y1, v1), (a, y1, v1)], mat, (0, v0 - v1 if False else (v1 - v0) or 1e-6, -(y1 - y0)))
            for u, e in ((a, -1), (b, 1)): q([(u, y, v) for y, v in P] + [(u, -.02, P[-1][1]), (u, -.02, P[0][1])], mat, (e, 0, 0))
    # ---- openings of the upper floors
    bays = 3; H = []  # u0, u1, v0, v1
    for f in range(1, N):
        for b in range(bays): cu = L * (b + .5) / bays + r.uniform(-.05, .05); w = 1.02; hh = 1.78 if f == 1 else 1.42; v = G + (f - 1) * fh + (.72 if f == 1 else .82); H.append((cu - w / 2, cu + w / 2, v, v + hh, f, b))
    # ---- bricks, then plaster on them
    us = sorted({0., L, *[round(x, 4) for o in H for x in o[:2]]}); vs = sorted({G, top, *[round(x, 4) for o in H for x in o[2:4]]})
    for a, b in zip(us, us[1:]):
        for c, d in zip(vs, vs[1:]):
            if not any(o[0] < (a + b) / 2 < o[1] and o[2] < (c + d) / 2 < o[3] for o in H): rect(a, b, c, d, 0, 'wall5')
    C = .115; nu, nv = round((L - .7) / C), round((top - G - .35) / C); U0, V0 = .35, G + .12; T = .038
    def field(u, v):
        f = noise.noise((u * .55 + 7, v * .55, z0)) * .9 + noise.noise((u * 1.7, v * 1.7, z0 + 4)) * .45 + noise.noise((u * 5.2, v * 5.2, 1.)) * .20 + .44  # > 0: plaster still there
        f -= .62 * math.exp(-((v - V0) / .55) ** 2) + .5 * math.exp(-min(u, L - u) / .35) * .8  # it goes first at the foot and at the corners
        for o in H:
            m = max(o[0] - .23 - u, u - o[1] - .23, o[2] - .20 - v, v - o[3] - .32); f = min(f, m * 5)
            under = math.exp(-((u - (o[0] + o[1]) / 2) / .5) ** 2) * math.exp(-max(0, o[2] - v) / .5) * (v < o[2]); f -= .22 * under
        return f
    F = [[field(U0 + i * C, V0 + j * C) for i in range(nu + 1)] for j in range(nv + 1)]; pt = lambda i, j: (U0 + i * C, V0 + j * C); used = set()
    full = lambda i, j: 0 <= i < nu and 0 <= j < nv and (i, j) not in used and min(F[j][i], F[j][i + 1], F[j + 1][i], F[j + 1][i + 1]) > 0
    for j in range(nv):
        for i in range(nu):
            if not full(i, j): continue
            w = 1
            while w < 7 and full(i + w, j): w += 1
            k = 1
            while k < 7 and all(full(i + x, j + k) for x in range(w)): k += 1
            used |= {(i + x, j + y) for x in range(w) for y in range(k)}; a, b = pt(i, j), pt(i + w, j + k); q([(a[0], T, a[1]), (b[0], T, a[1]), (b[0], T, b[1]), (a[0], T, b[1])], 'wall2', (0, 1, 0))
    for j in range(nv):
        for i in range(nu):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; f = [F[y][x] for x, y in c]
            if min(f) > 0 or max(f) <= 0: continue
            P, cut = [], []
            for a, b, fa, fb in zip(c, c[1:] + c[:1], f, f[1:] + f[:1]):
                pa, pb = pt(*a), pt(*b)
                if fa > 0: P.append(pa)
                if (fa > 0) != (fb > 0): t = fa / (fa - fb); m = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t); P.append(m); cut.append(m)
            if len(P) > 2: q([(u, T, v) for u, v in P], 'wall2', (0, 1, 0))
            if len(cut) == 2:  # the broken edge, a finger thick
                (a, b), (c_, d) = cut; mid = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)); n = Vector(((a + c_) / 2 - mid[0], 0, (b + d) / 2 - mid[1])); n = n if n.length > 1e-5 else Vector((0, 0, 1)); q([(a, 0, b), (c_, 0, d), (c_, T, d), (a, T, b)], 'pale' if False else 'wall2', n)
    # ---- windows: jambs of single stones, a sill that throws the rain off, a hood on brackets
    for a, b, v0, v1, f, bay in H:
        D = .40; cu, w, hh = (a + b) / 2, b - a, v1 - v0
        for u, n in ((a, 1), (b, -1)): q([(u, .0, v0), (u, -D, v0), (u, -D, v1), (u, .0, v1)], 'trim', (n, 0, 0))
        q([(a, 0, v1), (b, 0, v1), (b, -D, v1), (a, -D, v1)], 'trim', (0, 0, -1)); q([(a, .02, v0), (b, .02, v0), (b, -D, v0 + .05), (a, -D, v0 + .05)], 'trim', (0, .1, 1))
        n = 5 if hh > 1.5 else 4
        for e, u in ((-1, a), (1, b)):
            for i in range(n): L_ = (.27 if (i + bay) % 2 else .17) + r.uniform(-.02, .02); g.box((u + e * (L_ / 2 - .012), .01, v0 + hh * (i + .5) / n), (L_, .13 + r.uniform(-.012, .02), hh / n - .012), 'trim')
        m = 5; [g.box((cu + (i - 2) * (w + .5) / m, .012 + (.02 if i == 2 else 0), v1 + (.17 if i == 2 else .145)), ((w + .5) / m - .008, .14 + (.05 if i == 2 else 0), .36 if i == 2 else .28), 'trim', Matrix.Rotation((i - 2) * .06, 3, 'Y')) for i in range(m)]
        moulding([(.02, v0 - .17), (.10, v0 - .15), (.17, v0 - .09), (.19, v0 - .085), (.19, v0 - .02), (-.05, v0 + .015)], a - .22, b + .22, 'trim', 3)
        if f == 1:
            moulding([(.06, v1 + .36), (.12, v1 + .38), (.16, v1 + .44), (.26, v1 + .47), (.27, v1 + .52), (.0, v1 + .60)], a - .32, b + .32, 'trim', 3); [(g.box((u, .10, v1 + .26), (.11, .15, .20), 'trim'), g.box((u, .075, v1 + .12), (.09, .09, .12), 'trim')) for u in (a - .20, b + .20)]
        lit = r.random() < .3; g.box((cu, -D - .01, v0 + hh / 2), (w, .03, hh), 'lit' if lit else 'glass')
        for e in (-1, 1):
            g.box((cu + e * (w / 2 - .03), -D + .05, v0 + hh / 2), (.075, .09, hh), 'frame'); g.box((cu + e * w * .25, -D + .035, v0 + hh * .5), (.026, .04, hh), 'frame')
        for y in (.07, hh - .04): g.box((cu, -D + .05, v0 + y), (w, .09, .085), 'frame')
        g.box((cu, -D + .055, v0 + hh / 2), (.085, .10, hh), 'frame')
        for y in (.30, .53, .76): g.box((cu, -D + .035, v0 + hh * y), (w, .04, .028), 'frame')
        if not (f == 2 and bay == 1):
            for e, u in ((-1, a), (1, b)):  # shutters hung on pins, none open quite as far as the next
                if f == 1 and bay == 2 and e == 1: continue  # lost
                t = r.choice((.05, .10, .16, .5)) * e; c = Matrix.Rotation(t, 3, 'Z') @ Matrix.Rotation(r.uniform(-.015, .015) + (.07 if f == 2 and bay == 0 and e < 0 else 0), 3, 'Y'); sw = w / 2 + .02; g.box(Vector((u + e * .02, .125, v0 + hh / 2)) + c @ Vector((e * sw / 2, 0, 0)), (sw, .045, hh), paint2.replace('paint', 'slat'), c)
                for y in (.2, .8): g.box((u + e * .10, .155, v0 + hh * y), (.22, .02, .035), 'iron')
    # ---- corners: big stones, long and short, no two standing out alike
    for e in (0, 1):
        v = .62; i = 0
        while v < top - .55:
            hh = r.uniform(.33, .47); long = .56 if i % 2 else .34; long += r.uniform(-.05, .05); out = .075 + r.uniform(-.02, .03)
            if not (e == 1 and v < G): g.box((e * L + (.5 - e) * long, out / 2 - .06, v + hh / 2), (long, out + .12, hh - .014), 'trim')
            v += hh; i += 1
    # ---- the band over the shop, the band between the floors, the great cornice
    moulding([(.03, G - .02), (.07, G), (.11, G + .07), (.18, G + .09), (.19, G + .15), (.0, G + .22)], 0, L, 'trim')
    b2 = G + fh; moulding([(.03, b2 + .0), (.09, b2 + .03), (.10, b2 + .15), (.14, b2 + .17), (.0, b2 + .22)], 0, L, 'trim', .95, miss=(6,)) if N > 2 else None
    moulding([(.03, top - .52), (.07, top - .50), (.07, top - .40), (.11, top - .38), (.13, top - .30)], 0, L, 'trim', 1.2)
    n = round(L / .46); [g.box((L * (i + .5) / n, .20, top - .20 + r.uniform(-.005, .005)), (.15, .30, .19), 'trim') for i in range(n) if i != 5]
    rect(0, L, top - .32, top - .08, .06, 'trim', step=1.2); moulding([(.06, top - .11), (.40, top - .10), (.42, top - .04), (.50, top + .03), (.52, top + .08), (.52, top + .11), (.05, top + .14)], -.06, L + .06, 'trim', 1.1)
    # ---- the shop: a wooden front, the door set back between two windows
    PL_ = [.42, 3.30, 5.02, L - .42]; W = [(.60, 3.12), (5.20, L - .60)]; HB = .72; HT = 2.66
    g.box((L / 2, -.27, 3.13), (L - .6, .5, .80), 'dark'); g.box((L / 2, -.02, 2.75), (L - .5, .20, .13), paint)  # the beam over windows and door: nothing shows between them and the board
    for u in (.0, L): e = 1 if u == 0 else -1; g.box((u + e * .13, .0, 1.78), (.26, .22, 3.5), 'trim')  # stone piers at the ends
    for u in PL_:  # posts with a foot, a sunk panel and a bracket under the board
        g.box((u, .03, .26), (.36, .26, .52), paint); g.box((u, .015, 1.62), (.30, .17, 2.2), paint)
        for e in (-1, 1): g.box((u + e * .115, .115, 1.62), (.05, .035, 1.95), paint)
        for y in (.67, 2.57): g.box((u, .115, y), (.28, .035, .06), paint)
        g.box((u, .10, 2.80), (.26, .30, .20), paint); g.box((u, .15, 2.98), (.30, .40, .17), paint); g.box((u, .06, 2.67), (.34, .28, .05), paint)
    g.box((L / 2, .08, 3.02), (L - .5, .13, .46), paint); [g.box((L / 2, .16, y), (L - .6, .035, .035), paint) for y in (2.83, 3.21)]
    moulding([(.12, 3.24), (.18, 3.26), (.21, 3.31), (.34, 3.33), (.35, 3.38), (.30, 3.42), (.0, 3.50)], .1, L - .1, paint, 2.8)
    for a, b in W:
        w = b - a; g.box(((a + b) / 2, -.10, .37), (w, .12, HB), paint); m = 3
        for i in range(m):  # panels under the window
            c = a + w * (i + .5) / m; g.box((c, -.035, .38), (w / m - .20, .035, .34), paint)
            for e in (-1, 1): g.box((c, -.03, .38 + e * .22), (w / m - .10, .05, .04), paint); g.box((c + e * (w / m / 2 - .06), -.03, .38), (.04, .05, .44), paint)
        g.box(((a + b) / 2, .0, HB + .035), (w, .34, .07), 'pale'); g.box(((a + b) / 2, -.17, (HB + HT) / 2 + .03), (w, .02, HT - HB), 'glass')
        for i in range(5): u = a + w * i / 4; g.box((u, -.13, (HB + HT) / 2 + .03), (.055 if i in (0, 4) else .035, .07, HT - HB), 'frame')
        for y in (HB + .10, HB + 1.35, HT - .02): g.box(((a + b) / 2, -.13, y), (w, .07, .045), 'frame')
        for i in range(8): g.box((a + w * (i + .5) / 8, -.13, HB + 1.63), (.02, .04, .56), 'frame')
    a, b = PL_[1] + .15, PL_[2] - .15; D = 1.05; cu = (a + b) / 2; w = b - a; ia, ib = a + .18, b - .18
    for u0, u1, n in ((a, ia, 1), (b, ib, -1)):  # the way in narrows
        q([(u0, -.05, .08), (u1, -D, .08), (u1, -D, .76), (u0, -.05, .76)], paint, (n, .2, 0)); q([(u0, -.05, .76), (u1, -D, .76), (u1, -D, 2.72), (u0, -.05, 2.72)], 'glass', (n, .2, 0))
        for t in (.0, .5, 1.): u, y = u0 + (u1 - u0) * t, -.05 - (D - .05) * t; g.box((u + n * .015, y, 1.74), (.05, .05, 1.96), 'frame')
        g.box(((u0 + u1) / 2, -D / 2 - .02, .79), (.07, D - .02, .06), paint, Matrix.Rotation(-n * .177, 3, 'Z'))
    q([(a, -.05, 2.72), (b, -.05, 2.72), (ib, -D, 2.72), (ia, -D, 2.72)], 'pale', (0, 0, -1)); q([(a, .05, .125), (b, .05, .125), (ib, -D, .13), (ia, -D, .13)], 'slab1', (0, 0, 1))
    g.box((cu, -D - .02, 1.42), (ib - ia, .06, 2.62), paint); g.box((cu, -D + .02, 1.72), (.66, .03, 1.15), 'glass')
    for e in (-1, 1): g.box((cu + e * .40, -D + .04, 1.25), (.13, .06, 2.22), paint2); g.box((cu + e * .16, -D + .045, .62), (.22, .03, .50), paint2)
    for y, t in ((.24, .24), (.98, .18), (2.32, .14)): g.box((cu, -D + .04, y), (.93, .06, t), paint2)
    g.box((cu, -D + .03, 2.55), (.9, .03, .30), 'glass'); g.cyl((cu + .39, -D + .05, 1.14), (cu + .39, -D + .13, 1.14), .022, .034, 'brass', 8); g.box((cu, -D + .075, .22), (.72, .012, .16), 'brass')
    g.box((cu, .12, .06), (1.9, .55, .16), 'step')
    for a_, b_ in ((.05, PL_[1] - .2), (PL_[2] + .2, L - .05)): moulding([(.10, -.05), (.14, .0), (.15, .10), (.05, .13)], a_, b_, 'step', .9)
    rect(0, L, 3.40, G + .02, .0, 'trim', step=2.)
    # ---- the roof: tiles in courses, a sagging ridge, dormers that belong to it
    rise = 3.7; k, m_ = 17, round((L + .5) / .27); slope = math.hypot(depth / 2 + .62, rise + .3); sag = lambda u, t: .24 * math.sin(PI * max(0, min(1, u / L))) * t + .06 * noise.noise((u * .7, t * 5, z0)) * t
    def on(u, t, up=0): y = .62 - (depth / 2 + .62) * t; return (u, y + up * .55, top + .10 + (rise + .1) * t - sag(u, t) + up * .8)
    DO = [(L * .30, .27), (L * .72, .27)]; mat = h['roof']; n = (0, .6, .8)
    for j in range(k):
        t0, t1 = j / k, (j + 1) / k + .012
        for i in range(-1, m_):
            a = -.25 + (i + (.5 if j % 2 else 0)) * .27; b = min(a + .264, L + .25); a = max(a, -.25)
            if b - a < .03 or any(abs((a + b) / 2 - du) < .56 and t0 > dt - .03 and t1 < dt + .33 for du, dt in DO): continue
            d = r.uniform(-.004, .010); slip = (.02 if r.random() < .06 else 0) + r.uniform(-.003, .003)
            if r.random() < .012: continue
            A, B, C_, E_ = on(a, t0 - slip, .035 + d), on(b, t0 - slip, .035 + d + r.uniform(-.004, .004)), on(b, t1, .004), on(a, t1, .004); uv = [(a, t0 * slope), (b, t0 * slope), (b, t1 * slope), (a, t1 * slope)]; q([A, B, C_, E_], mat, n, uv); q([on(a, t0 - slip, -.004), on(b, t0 - slip, -.004), B, A], mat, (0, .8, -.6), [(a, 0), (b, 0), (b, .04), (a, .04)])
    for j in range(8): q([on(-.25, j / 8, -.012), on(L + .25, j / 8, -.012), on(L + .25, (j + 1) / 8, -.012), on(-.25, (j + 1) / 8, -.012)], 'dark', n)
    ry = -depth / 2
    for i in range(int((L + .4) / .36)):
        u = -.2 + i * .36; z1, z2 = [on(x, 1.)[2] + .02 for x in (u, u + .38)]; g.cyl((u, ry, z1), (u + .38, ry, z2 + .02), .125, .145, mat, 8)
    q([(-.25, ry, top + rise), (L + .25, ry, top + rise), (L + .25, -depth - .5, top - .2), (-.25, -depth - .5, top - .2)], mat, (0, -.6, .8), [(0, 0), (L, 0), (L, 6), (0, 6)])
    for u, e in ((0, -1), (L, 1)):  # side walls with a coping of stones up the slope
        for i in range(6): y0, y1 = -depth * i / 6, -depth * (i + 1) / 6; tp = lambda y: top + rise * (1 - abs(y + depth / 2) / (depth / 2)); [q([(u, y0, v), (u, y1, v), (u, y1, v + top / 5), (u, y0, v + top / 5)], 'wall5', (e, 0, 0)) for v in [top * x / 5 for x in range(5)]]; q([(u, y0, top), (u, y1, top), (u, y1, tp(y1)), (u, y0, tp(y0))], 'wall5', (e, 0, 0))
    for du, dt in DO:
        c = on(du, dt); y, b = c[1], c[2] - .12; w = 1.02
        for e in (-1, 1): q([(du + e * w / 2, y, b), (du + e * w / 2, y - 1.9, b + .3), (du + e * w / 2, y - 1.9, b + 1.45), (du + e * w / 2, y, b + 1.45)], mat, (e, 0, 0), [(0, 0), (1.9, 0), (1.9, 1.4), (0, 1.4)]); g.box((du + e * .42, y + .02, b + .72), (.20, .16, 1.46), 'pale'); g.box((du + e * .52, y + .04, b + .22), (.16, .20, .34), 'pale')
        g.box((du, y - .09, b + .78), (.66, .03, 1.25), 'glass'); g.box((du, y + .06, b + .10), (1.24, .28, .10), 'pale'); g.box((du, y - .05, b + .78), (.05, .05, 1.2), 'frame'); [g.box((du, y - .05, b + x), (.66, .05, .035), 'frame') for x in (.18, .62, 1.0, 1.38)]
        for e in (-1, 1): q([(du + e * .50, y + .16, b + 1.42), (du + e * .74, y + .16, b + 1.42), (du + e * .74, y - 2.2, b + 1.42), (du + e * .50, y - 2.2, b + 1.42)], 'pale', (0, 0, -1)); q([(du + e * .74, y + .16, b + 1.36), (du + e * .74, y - 2.2, b + 1.36), (du + e * .74, y - 2.2, b + 1.43), (du + e * .74, y + .16, b + 1.43)], 'pale', (e, 0, 0))
        for i in range(8):  # a round hood
            a0, a1 = PI * i / 8, PI * (i + 1) / 8; R1, R0 = .74, .50; p0, p1 = (math.cos(a0), math.sin(a0) * .62), (math.cos(a1), math.sin(a1) * .62); z = b + 1.42
            q([(du + p0[0] * R1, y + .16, z + p0[1] * R1), (du + p1[0] * R1, y + .16, z + p1[1] * R1), (du + p1[0] * R0, y + .16, z + p1[1] * R0), (du + p0[0] * R0, y + .16, z + p0[1] * R0)], 'pale', (0, 1, 0)); q([(du + p0[0] * R1, y + .16, z + p0[1] * R1), (du + p1[0] * R1, y + .16, z + p1[1] * R1), (du + p1[0] * R1, y - 2.4, z + p1[1] * R1), (du + p0[0] * R1, y - 2.4, z + p0[1] * R1)], 'roof3', (p0[0] + p1[0], 0, p0[1] + p1[1]), [(a0, 0), (a1, 0), (a1, 2.4), (a0, 2.4)]); q([(du + p0[0] * R0, y + .16, z + p0[1] * R0), (du + p1[0] * R0, y + .16, z + p1[1] * R0), (du + p1[0] * R0, y - .08, z + p1[1] * R0), (du + p0[0] * R0, y - .08, z + p0[1] * R0)], 'pale', (-p0[0] - p1[0], 0, -p0[1] - p1[1]))
            q([(du, y - .05, z), (du + p0[0] * R0, y - .05, z + p0[1] * R0), (du + p1[0] * R0, y - .05, z + p1[1] * R0)], 'pale', (0, 1, 0))
    # ---- gutter on brackets, a rain pipe with a box, a chimney built of courses
    for i in range(10):
        u0, u1 = -.2 + (L + .4) * i / 10, -.2 + (L + .4) * (i + 1) / 10; z = top + .06 - .012 * abs(i - 5)
        for a0 in range(5): f0, f1 = PI + PI * a0 / 5, PI + PI * (a0 + 1) / 5; q([(u0, .66 + .085 * math.cos(f0), z + .085 * math.sin(f0)), (u1, .66 + .085 * math.cos(f0), z + .085 * math.sin(f0)), (u1, .66 + .085 * math.cos(f1), z + .085 * math.sin(f1)), (u0, .66 + .085 * math.cos(f1), z + .085 * math.sin(f1))], 'iron', (0, math.cos((f0 + f1) / 2), math.sin((f0 + f1) / 2)))
    px = L - .16; g.cyl((px, .66, top + .0), (px, .16, top - .62), .045, .045, 'iron', 8); g.box((px, .16, top - .68), (.24, .20, .22), 'iron'); g.cyl((px, .15, top - .78), (px, .15, .35), .047, .047, 'iron', 8); g.cyl((px, .15, .36), (px, .34, .16), .047, .05, 'iron', 8); [g.cyl((px, .15, v), (px, .15, v + .07), .062, .062, 'iron', 8) for v in (1.2, 3.0, 4.9, 6.8) if v < top - 1]
    cu, cy, cz = L * .10 + .5, ry + .35, top + rise + .75; g.box((cu, cy, cz - 1.0), (1.05, .66, 2.5), 'wall5'); [g.box((cu, cy, cz + .25 + i * .075), (1.05 + .07 * (i + 1), .66 + .07 * (i + 1), .072), 'wall5') for i in range(3)]; g.box((cu, cy, cz + .52), (1.18, .80, .10), 'trim')
    for x in (-.32, .0, .32): hh = r.uniform(.40, .62); g.cyl((cu + x, cy, cz + .55), (cu + x + r.uniform(-.02, .02), cy, cz + .55 + hh), .125, .095, 'roof0', 10); g.cyl((cu + x, cy, cz + .52 + hh), (cu + x, cy, cz + .59 + hh), .125, .125, 'roof0', 10)
    # ---- three hundred years: it leans, it bulges between the floors, the side by the open yard has sunk
    I = g.X.inverted(); out = []
    for p in g.v:
        u, y, v = I @ p; t = max(0., v) / top; low = 1 - smooth(0, L, u); v -= .13 * low * smooth(.6, 4., v); front = smooth(-3., 0., y)
        y += front * (.10 * math.sin(PI * min(1, t)) * (.55 + .45 * math.sin(u * .8 + 1)) + .05 * noise.noise((u * .35, v * .45, z0)) * min(1, t * 4)) - .05 * t; u += .045 * t * low + .012 * noise.noise((v * .6, u * .3, 5.)); v += .028 * noise.noise((u * .5, 2., z0)) * min(1, t * 3)
        out.append(g.X @ Vector((u, y, v)))
    g.v = out; print('deep house: faces', len(g.f), 'triangles', sum(len(f) - 2 for f in g.f)); 
    out = [g.done('deep')]
    if sign:  # the board hangs where the game paints its picture: not bent with the house
        random.seed(0); rr = K.R.__class__(int(z0 * 100) + 7 * s) if hasattr(K.R, '__class__') and K.R.__class__ is random.Random else random.Random(int(z0 * 100) + 7 * s); u = (rr.randrange(3) + .5) * L / 3 + .9; b = K.MB(); b.X = K.frame(s, X, z0); b.box((u, .55, 3.3), (.04, 1.1, .04), 'iron'); sign(b, u, h['k'] + int(z0)); print('sign at', u); out.append(b.done('sign'))
    return out
