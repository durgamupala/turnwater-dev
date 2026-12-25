"""Pieces that only some houses have, in the pattern of deep.py and the same local frame (u along the street, y out over it, v up); t = deep_home.Tools(K, g, r). Each is a function of its own, called before the house is bent.
gable: the end of the roof looks at the street, with a loft door and its hoist beam; walled: a window closed with bricks long ago; timber: a beam over a window; boards: shutters of planks; great: one wide window that breaks through the eaves; parapet: a low wall before the roof; rafters, brick_eaves: two plain ways to end a roof; ties: iron wall ties."""
import math, random
from mathutils import Vector, Matrix, noise
PI = math.pi
def tiles(t, at, u0, u1, k, mat, n, skip=lambda u, a, b: False, w=.27, cut=None):
    """tiles laid in courses on a slope: at(u, s, up) gives the place for s = 0 (foot) to 1 (ridge), up = metres off the slope; cut = (u, u): tiles are sawn off along these two lines where the hole lies between them"""
    r = t.r; L = u1 - u0; m = math.ceil(L / w) + 1; l = (Vector(at(u0, 1, 0)) - Vector(at(u0, 0, 0))).length; n = Vector(n)
    for j in range(k):
        s0, s1 = j / k, min(1, (j + 1) / k + .012)
        for i in range(-1, m):
            a = u0 + (i + (.5 if j % 2 else 0)) * w; b = min(a + w - .006, u1); a = max(a, u0)
            if cut and a < cut[0] < b and skip(cut[0] + .01, s0, s1): b = cut[0]
            if cut and a < cut[1] < b and skip(cut[1] - .01, s0, s1): a = cut[1]
            if b - a < .03 or skip((a + b) / 2, s0, s1) or r.random() < .003: continue
            d = r.uniform(-.004, .008); p = s0 - (.018 if r.random() < .05 else 0) + r.uniform(-.002, .002); A, B, C, D = at(a, p, .036 + d), at(b, p, .036 + d + r.uniform(-.003, .003)), at(b, s1, .005), at(a, s1, .005); uv = [(a, s0 * l), (b, s0 * l), (b, s1 * l), (a, s1 * l)]
            t.q([A, B, C, D], mat, n, uv); t.q([at(a, p, -.003), at(b, p, -.003), B, A], mat, (0, 0, -1) if abs(n.y) < .2 else (0, n.y, -.6), [(a, 0), (b, 0), (b, .04), (a, .04)])
    N = k if cut else 6
    for a, b in (((u0, cut[0]), (cut[0], cut[1]), (cut[1], u1)) if cut else ((u0, u1),)):
        m = 4 if cut and a == cut[0] else max(1, round((b - a) / 1.4)) if cut else 1
        for j in range(N):
            for i in range(m):
                c, d = a + (b - a) * i / m, a + (b - a) * (i + 1) / m
                if not skip((c + d) / 2, j / N, (j + 1) / N): t.q([at(c, j / N, -.03), at(d, j / N, -.03), at(d, (j + 1) / N, -.03), at(c, (j + 1) / N, -.03)], 'dark', n)
def roll(t, a, b, mat, R0=.125, R1=.150, step=.4):
    """ridge tiles between two points, as one closed roll that swells at every joint"""
    a, b = Vector(a), Vector(b); n = max(1, round((b - a).length / step)); d = (b - a).normalized(); side = Vector((-d.y, d.x, 0)).normalized(); up = Vector((0, 0, 1)); arc = lambda c, R: [c + side * (R * 1.15 * math.cos(PI * i / 4)) + up * (R * 1.1 * math.sin(PI * i / 4) - .05) for i in range(5)]; arc_ = arc; arc = lambda c, R: [c + side * (R * 1.15) - up * .22, *arc_(c, R), c - side * (R * 1.15) - up * .22]
    for k in range(n):
        p, q = a.lerp(b, k / n), a.lerp(b, (k + 1) / n); A, B = arc(p, R1), arc(q, R0); l = (q - p).length
        for i in range(6): f = PI * max(0, min(4, i - .5)) / 4; t.q([A[i], B[i], B[i + 1], A[i + 1]], mat, side * math.cos(f) + up * math.sin(f), [(k * l, i * .1), (k * l + l, i * .1), (k * l + l, i * .1 + .1), (k * l, i * .1 + .1)])
        if k: C = arc(p, R0); [t.q([C[i], A[i], A[i + 1], C[i + 1]], mat, -d) for i in range(6)]
        else: t.q(A, mat, -d)
def gable(t, L, top, depth, rise, roof, wall, paint, keep=.78, loft=(1.0, 1.5), seed=0., side='wall5'):
    """a stepped gable over the whole front; behind it the ridge runs away from the street. Returns the height of its top"""
    g, r = t.g, t.r; n = 6; mid = L / 2; sh = rise / n; sw = mid / (n + 1.3); W, H = loft; lv = top + .45; T = .34; steps = [(i * sw, L - i * sw, top + i * sh, top + (i + 1) * sh) for i in range(n + 1)]
    hole = (mid - W / 2, mid + W / 2, lv, lv + H); skin = wall not in ('wall5', 'stone')
    for a, b, v0, v1 in steps:
        t.around(a, b, v0, v1, [hole], 0, 'wall5' if skin else wall, step=1.); t.rect(a, b, v0, v1, -T, 'wall5', (0, -1, 0), step=2.)
        for u, e in ((a, -1), (b, 1)): t.q([(u, .0, v0), (u, -T, v0), (u, -T, v1), (u, .0, v1)], 'wall5', (e, 0, 0))
        for e, u in ((-1, a), (1, b)):  # a stone on every step, sloping to shed the rain
            x0, x1 = (u - .06, u + sw + .05) if e < 0 else (u - sw - .05, u + .06)
            if v1 < top + (n + 1) * sh - .01: g.box(((x0 + x1) / 2, -T / 2 + .02, v1 + .045), (x1 - x0, T + .16, .09), 'trim', Matrix.Rotation(r.uniform(-.01, .01), 3, 'Y'))
    a, b, _, v1 = steps[-1]; g.box((mid, -T / 2 + .02, v1 + .06), (b - a + .16, T + .2, .12), 'trim'); peak = v1 + .12
    if skin:  # the coat, step by step, always short of the edge
        for i, (a, b, v0, v1) in enumerate(steps): t.plaster(a + .05, b - .05, v0 - (0 if i else .12), v1 + (.0 if i < n else -.02), [(*hole, .13)], wall, keep + .42, seed, C=.24)
    t.rect(.02, L - .02, top - .3, top + .3, -.06, 'dark', step=1.)  # behind the joint of wall and gable
    # the loft door: planks between stone jambs, its beam above
    u0, u1, v0, v1 = hole; D = .22
    for u, e in ((u0, 1), (u1, -1)): t.q([(u, .03, v0), (u, -D, v0), (u, -D, v1), (u, .03, v1)], 'trim', (e, 0, 0)); g.box((u - e * .085, .012, (v0 + v1) / 2), (.18, .11, H), 'trim')
    t.q([(u0, .03, v1), (u1, .03, v1), (u1, -D, v1), (u0, -D, v1)], 'trim', (0, 0, -1)); g.box((mid, .02, v1 + .11), (W + .42, .13, .22), 'wood'); t.moulding([(.02, v0 - .14), (.12, v0 - .13), (.14, v0 - .02), (-.24, v0 + .01)], u0 - .18, u1 + .18, 'trim', 3)
    t.rect(u0 - .02, u1 + .02, v0 - .02, v1 + .02, -D - .012, 'dark', step=3)  # behind the planks: no sky between them
    for i in range(6): g.box((u0 + W * (i + .5) / 6, -D + .02 + r.uniform(-.004, .004), (v0 + v1) / 2), (W / 6 - .006, .05, H), paint)
    for y in (.18, .82): g.box((mid - W * .08, -D + .052, v0 + H * y), (W * .8, .014, .05), 'iron')
    hv = v1 + .62; g.box((mid, .30, hv), (.15, 1.0, .17), 'wood'); g.box((mid, .035, hv - .15), (.26, .10, .10), 'trim'); [g.box((mid + e * .037, .66, hv - .19), (.018, .06, .24), 'iron') for e in (-1, 1)]; g.cyl((mid - .026, .66, hv - .25), (mid + .026, .66, hv - .25), .085, .085, 'iron', 12); g.box((mid, .66, hv - .095), (.17, .08, .02), 'iron')  # the wheel hangs in a fork right under the beam
    # the roof behind: two slopes that fall to the sides, a little lower than the steps
    ry = top + rise * .90
    for e in (-1, 1):
        at = lambda u, s, up, e=e: (mid + e * (mid + .22) * (1 - s) + e * up * .7, u, top - .16 + (ry - top + .16) * s + up * .7); tiles(t, at, -depth, -T + .02, 11, roof, (e * .75, 0, .66), w=1.08)
        for i in range(6): y0, y1 = [-depth + (depth - T + .02) * x / 6 for x in (i, i + 1)]; p = at(0, 0, .055); w_ = (0 if e < 0 else L) - e * .05; t.q([(p[0], y0, p[2]), (p[0], y1, p[2]), (w_, y1, top - .03), (w_, y0, top - .03)], 'wood', (0, 0, -1)); t.q([(p[0], y0, p[2]), (p[0], y1, p[2]), (p[0], y1, p[2] + .05), (p[0], y0, p[2] + .05)], 'wood', (e, 0, 0))  # boards under the overhang, or only the edge of the tiles would show, a loose rod in the sky
    roll(t, (mid, -T, ry + .06), (mid, -depth, ry + .06), roof)
    for u, e in ((0, -1), (L, 1)): t.rect_side(u, e, -depth, 0, 0, top, side)
    t.q([(0, -depth, top), (L, -depth, top), (mid, -depth, ry)], side, (0, -1, 0)); return peak
def walled(t, a, b, v0, v1):
    """bricks of another batch, set back a hand, laid by somebody in a hurry"""
    r = t.r; g = t.g; n = round((v1 - v0) / .075); D = .085
    for u, e in ((a, 1), (b, -1)): t.q([(u, .03, v0), (u, -D, v0), (u, -D, v1), (u, .03, v1)], 'trim', (e, 0, 0))
    t.q([(a, .03, v1), (b, .03, v1), (b, -D, v1), (a, -D, v1)], 'trim', (0, 0, -1)); t.rect(a, b, v0, v1, -D, 'wall5', step=2)
    for _ in range(9): j = r.randrange(n); u = a + .12 + r.random() * (b - a - .24); g.box((u, -D, v0 + (j + .5) * (v1 - v0) / n), (.21, .03 + r.random() * .02, .062), 'wall5')  # a few stand out
def timber(t, a, b, v1):
    """a beam over the opening, its ends in the wall, checked by the years"""
    t.g.box(((a + b) / 2, .015, v1 + .11), (b - a + .56, .13, .22), 'wood', Matrix.Rotation(t.r.uniform(-.012, .012), 3, 'Y')); t.g.box(((a + b) / 2 + .1, .078, v1 + .12), (b - a - .1, .012, .012), 'dark')
def boards(t, a, b, v0, v1, paint, lost=(), D=.0):
    """a pair of shutters made of three planks and two battens; lost = sides (-1, 1) that are gone"""
    g, r = t.g, t.r; hh = v1 - v0; sw = (b - a) / 2 - .01
    for e, u in ((-1, a), (1, b)):
        if e in lost: [g.box((u + e * .03, .11, v0 + hh * y), (.05, .06, .05), 'iron') for y in (.2, .8)]; continue
        c = Matrix.Rotation(r.choice((.03, .06, .10)) * e, 3, 'Z') @ Matrix.Rotation(r.uniform(-.01, .01), 3, 'Y'); at = lambda x, y, z: Vector((u + e * .03, .135, (v0 + v1) / 2)) + c @ Vector((e * x, y, z))
        for i in range(3): g.box(at(sw * (i + .5) / 3, 0, r.uniform(-.006, .006)), (sw / 3 - .006, .034, hh - .02), paint, c)
        for y in (-.33, .33): g.box(at(sw / 2, .028, hh * y), (sw - .04, .022, .11), paint, c); g.box(at(.09, .043, hh * y), (.24, .012, .034), 'iron', c)
def great_hole(cu, w, top, h, at):
    """skip for tiles(): the part of the great roof that lies under the window's own"""
    v1, rise = top + h, w * .40
    return lambda u, a, b: abs(u - cu) < w / 2 and at(u, (a + b) / 2, 0)[2] < v1 + rise * (1 - abs(u - cu) / (w / 2)) - .10
def great(t, cu, w, top, h, roof, wall, paint, keep=.9, back=3.2, seed=0.):
    """a wide window that rises from the wall itself through the eaves, under a small gable of its own"""
    g, r = t.g, t.r; a, b = cu - w / 2, cu + w / 2; v0, v1 = top - .35, top + h; rise = w * .40; W = [(cu - w * .40, cu - .06), (cu + .06, cu + w * .40)]; s0, s1 = top + .32, v1 - .22; skin = wall not in ('wall5', 'stone'); y = .05
    for p, q_ in W:
        c = (p + q_) / 2; ww = q_ - p; hh = s1 - s0; [t.q([(u, y, s0), (u, -.2, s0), (u, -.2, s1), (u, y, s1)], 'trim', (e, 0, 0)) for u, e in ((p, 1), (q_, -1))]; t.q([(p, y, s1), (q_, y, s1), (q_, -.2, s1), (p, -.2, s1)], 'trim', (0, 0, -1)); g.box((c, -.21, (s0 + s1) / 2), (ww, .03, hh), 'glass')
        for e in (-1, 1): g.box((c + e * (ww / 2 - .03), -.15, (s0 + s1) / 2), (.07, .09, hh), 'frame')
        for x in (.03, .5, .97): g.box((c, -.15, s0 + hh * x), (ww, .08, .06), 'frame')
        g.box((c, -.16, (s0 + s1) / 2), (.03, .05, hh), 'frame')
    t.around(a, b, v0, v1, [(*x, s0, s1) for x in W], y, wall if not skin else wall, step=1.); t.moulding([(y, s0 - .13), (y + .08, s0 - .12), (y + .10, s0 - .02), (y - .1, s0 + .01)], a + .08, b - .08, 'trim', 3)
    for u, e in ((a, -1), (b, 1)): t.q([(u, y, v0), (u, -back, v0), (u, -back, v1), (u, y, v1)], roof, (e, 0, 0), [(0, 0), (back, 0), (back, v1 - v0), (0, v1 - v0)])
    t.moulding([(y - .02, v1 - .05), (y + .04, v1 - .04), (y + .06, v1 + .03), (y - .02, v1 + .05)], a, b, 'trim', .8)  # a band over the joint of wall and gable
    t.q([(a, y, v1), (b, y, v1), (cu, y, v1 + rise)], wall, (0, 1, 0)); g.cyl((cu, y - .02, v1 + rise * .42), (cu, y + .03, v1 + rise * .42), .17, .17, 'trim', 12); g.cyl((cu, y - .01, v1 + rise * .42), (cu, y + .036, v1 + rise * .42), .12, .12, 'dark', 12)
    for e in (-1, 1):
        at = lambda u, s, up, e=e: (cu + e * (w / 2 + .28) * (1 - s) + e * up * .4, u, v1 - rise * .56 / w + (rise + rise * .56 / w) * s + up); tiles(t, at, -back, y + .24, 6, roof, (e * .4, 0, .9), w=.36)
        for i in range(5):  # boards under the overhang in front and at the side: from below no daylight between the front board and the wall
            y0, y1 = [-back + (back + y + .23) * x / 5 for x in (i, i + 1)]; A, B, C, D = at(y0, 0, .0), at(y1, 0, .0), at(y1, 1, -.035), at(y0, 1, -.035); lo = lambda p, k=.07: (p[0], p[1], p[2] - k); t.q([lo(A), lo(B), lo(C), lo(D)], 'wood', (-e * .4, 0, -.9)); t.q([A, B, lo(B), lo(A)], 'wood', (e, 0, 0))
        p, q_ = at(y + .22, 0, 0), at(y + .22, 1, 0); d = Vector(q_) - Vector(p); g.box((Vector(p) + d / 2 - Vector((0, 0, .09))), (d.length + .05, .045, .17), paint, Matrix.Rotation(-math.atan2(d.z, d.x), 3, 'Y'))
    roll(t, (cu, y + .24, v1 + rise + .06), (cu, -back, v1 + rise + .06), roof, .10, .12)
def parapet(t, L, top, posts=4, h=.80):
    """a low wall with posts and a flat coping, standing on the cornice before the roof"""
    g, r = t.g, t.r; t.rect(0, L, top, top + h, .06, 'trim', step=1.3); t.rect(0, L, top, top + h, -.22, 'trim', (0, -1, 0), step=3); t.moulding([(.05, top + h - .02), (.13, top + h), (.14, top + h + .08), (-.08, top + h + .12), (-.30, top + h + .07)], -.04, L + .04, 'trim', 1.15)
    for i in range(posts + 1): u = .24 + (L - .48) * i / posts; g.box((u, -.07, top + h / 2 + .02), (.44, .38, h + .02), 'trim'); g.box((u, -.07, top + h + .14), (.54, .50, .09), 'trim')
    for i in range(posts): a, b = .24 + (L - .48) * i / posts + .36, .24 + (L - .48) * (i + 1) / posts - .36; [g.box(((a + b) / 2, .062, v), (b - a, .035, .05), 'trim') for v in (top + .16, top + h - .14)]; [g.box((u, .062, top + h / 2 + .01), (.05, .035, h - .30), 'trim') for u in (a + .025, b - .025)]
    for u, e in ((0, -1), (L, 1)): t.q([(u, .06, top), (u, -.22, top), (u, -.22, top + h), (u, .06, top + h)], 'trim', (e, 0, 0))
def rafters(t, L, top, out=.50, but=(0, 0)):
    """the feet of the rafters show under the tiles"""
    n = round(L / .55); [t.g.box((L * (i + .5) / n, out / 2, top - .06 + t.r.uniform(-.006, .006)), (.09, out, .13), 'wood', Matrix.Rotation(-.22, 3, 'X')) for i in range(n) if not but[0] - .05 < L * (i + .5) / n < but[1] + .05]; t.g.box((L / 2, .05, top - .17), (L, .12, .12), 'wood'); t.rect(0, L, top - .08, top + .42, .015, 'dark', step=3)  # no sky between wall and tiles
def brick_eaves(t, L, top):
    """three courses of brick, each further out, the middle one toothed"""
    for i, (y, v) in enumerate(((.06, .24), (.12, .16), (.18, .08))):
        if i != 1: t.g.box((L / 2, y / 2, top - v), (L, y, .075), 'wall5')
        else: n = round(L / .24); [t.g.box((L * (j + .5) / n, y / 2, top - v), (.115, y, .075), 'wall5') for j in range(n)]
def ties(t, us, v):
    """iron plates that hold the floor beams to the wall"""
    for u in us: c = Matrix.Rotation(t.r.uniform(-.12, .12), 3, 'Y'); t.g.box((u, .055, v), (.045, .03, .52), 'iron', c); t.g.box((u, .075, v), (.09, .03, .09), 'iron', c)
