"""The church at the end of the street, second building (26 Dec): walls with real openings, windows set deep in cut stone with tracery before leaded glass, a door in stepped arches, buttresses that step back, moulded courses.
python3 church.py puts it into WORK/town.blend in place of the old one (every other piece stays); then bake.py church, pack.py church, lamps.py. Nave front at s 76.5, tower front at s 74.9, as before: the clock and what stops you did not move.
x across, y up, z toward and into the church."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
from mathutils.geometry import tessellate_polygon
from math import sin, cos, pi, atan2, hypot
NX, NZ, TX, TF, TW, FLOOR = 3.4, 76.5, -3.7, 74.9, 5.4, .50   # nave: middle and front; tower: middle, front, width; the landing before the doors
g = None; rnd = random.Random(26)
OUT = Vector((0, 0, -1))
def f(ps, mat, way, uv=None):
    """a face that looks the way `way` (x, y, z) says"""
    q = [W(*p) for p in ps]; n = newell(q); w = W(*way)
    if n.length < 1e-7: return
    if n.dot(w) < 0: q = q[::-1]; uv = uv[::-1] if uv else None
    g.__dict__.setdefault('sure', set()).add(len(g.f)); g.face(q, mat, uv)
def plate(outer, holes, z, mat):
    """a flat piece with holes in it, looking at the street"""
    P = [p for l in [outer] + holes for p in l]
    for t in tessellate_polygon([[Vector((*p, 0)) for p in l] for l in [outer] + holes]): f([(*P[i], z) for i in t], mat, (0, 0, -1))
def lancet(x, y, w, h, n=5, step=.40, foot=0.):
    """a pointed opening as a path from its left foot over the top to its right foot, cut where the stones meet"""
    sp = y + h - w * .866; k = max(1, round((sp - y + foot) / step)); L = [(x - w / 2, y - foot + (sp - y + foot) * i / k) for i in range(k)]; L += [(x + w / 2 - w * cos(a), sp + w * sin(a)) for a in (i / n * pi / 3 for i in range(n + 1))]
    return L + [(2 * x - a, b) for a, b in L[-2::-1]]
def ring(x, y, r, n): return [(x + r * sin(i / n * 2 * pi), y + r * cos(i / n * 2 * pi)) for i in range(n)]
def moved(L, o, closed=False):
    """the same path o further into the wall"""
    R_ = []; n = len(L)
    for i, p in enumerate(L):
        a = L[i - 1] if i or closed else None; b = L[(i + 1) % n] if i < n - 1 or closed else None; d = [((q[0] - p_[0]), (q[1] - p_[1])) for p_, q in ((a, p), (p, b)) if p_ and q]; N = [(-v / hypot(u, v), u / hypot(u, v)) for u, v in d]; mx, my = sum(q[0] for q in N), sum(q[1] for q in N); l = hypot(mx, my); mx, my = mx / l, my / l; k = o / max(.5, mx * N[0][0] + my * N[0][1]); R_.append((p[0] + mx * k, p[1] + my * k))
    return R_
def cut(L, prof, z, mat='ashlar', closed=False, long=0., gap=.005):
    """stones laid along a path: prof = (how far into the wall, how deep) from outside in. Each stone its own, a dark joint between them; long = every other one of the upright ones reaches further into the wall"""
    n = len(L); rows = [moved(L, o, closed) for o, _ in prof]; far = moved(L, prof[0][0] + long, closed)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; up = abs(L[i][0] - L[j][0]) < 1e-6; m = ((L[i][0] + L[j][0]) / 2, (L[i][1] + L[j][1]) / 2)
        def pt(row, e): a, b = row[i], row[j]; l = hypot(b[0] - a[0], b[1] - a[1]); t = gap / max(l, .01); t = 1 - t if e else t; return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        R_ = [far if long and up and i % 2 and k < 2 else r for k, r in enumerate(rows)]
        inn = rows[-1][i]; w = (m[0] - (rows[0][i][0] + rows[0][j][0]) / 2, m[1] - (rows[0][i][1] + rows[0][j][1]) / 2); l = hypot(*w) or 1; w = (w[0] / l, w[1] / l)
        for k in range(len(prof) - 1):
            a, b = R_[k], R_[k + 1]; za, zb = z + prof[k][1], z + prof[k + 1][1]; do, dz = prof[k + 1][0] - prof[k][0], zb - za
            way = (w[0] * dz, w[1] * dz, -abs(do) - 1e-3) if dz >= 0 else (-w[0], -w[1], -.05)
            f([(*pt(a, 0), za), (*pt(a, 1), za), (*pt(b, 1), zb), (*pt(b, 0), zb)], mat, way)
        if long and up:  # the two ends of the part that stands before the wall
            for e, s in ((0, -1), (1, 1)): s = s if L[j][1] > L[i][1] else -s; f([(*pt(R_[0], e), z + prof[0][1]), (*pt(R_[1], e), z + prof[1][1]), (*pt(rows[2], e), z + prof[2][1]), (*pt(rows[2], e), z + prof[0][1])], mat, (0, s, 0))
def behind(L, prof, z, closed=False):
    """darkness behind the joints of such a path, or the sky would shine through them"""
    K = L if closed else [p for i, p in enumerate(L) if i in (0, len(L) - 1) or not (abs(L[i - 1][0] - p[0]) < 1e-6 and abs(L[i + 1][0] - p[0]) < 1e-6)]
    rows = [[(*p, z + d + .03) for p in moved(K, o + .03, closed)] for o, d in prof]; n = len(K)
    for a, b in zip(rows, rows[1:]):
        for i in range(n if closed else n - 1): j = (i + 1) % n; f([a[i], a[j], b[j], b[i]], 'dark', (sum(p[0] for p in L) / len(L) - (a[i][0] + a[j][0]) / 2, sum(p[1] for p in L) / len(L) - (a[i][1] + a[j][1]) / 2 if closed else -.3, -.5))
def edge(hole, z0, z1, mat='ashlar', closed=True, bev=.03):
    """the sides of a hole in thin stone, its front edge taken off"""
    o = moved(hole, bev, closed); n = len(hole)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; c = ((hole[i][0] + hole[j][0]) / 2 - (o[i][0] + o[j][0]) / 2, (hole[i][1] + hole[j][1]) / 2 - (o[i][1] + o[j][1]) / 2, 0)
        f([(*o[i], z0), (*o[j], z0), (*hole[j], z0 + bev), (*hole[i], z0 + bev)], mat, (c[0], c[1], -bev)); f([(*hole[i], z0 + bev), (*hole[j], z0 + bev), (*hole[j], z1), (*hole[i], z1)], mat, c)
    return o
def course(x0, x1, z, prof, mat='ashlar', lo=.7, hi=1.2, ends=True):
    """a row of moulded stones along a wall that looks at the street: prof = (height, how far it stands out) from below up"""
    x = x0
    while x < x1 - .02:
        l = min(rnd.uniform(lo, hi), x1 - x); l = x1 - x if x1 - x - l < .3 else l; a, b = x + .004, x + l - .004
        for (y0, o0), (y1, o1) in zip(prof, prof[1:]): f([(a, y0, z - o0), (b, y0, z - o0), (b, y1, z - o1), (a, y1, z - o1)], mat, (0, o0 - o1 + (1e-3 if o0 >= o1 else 0), -abs(y1 - y0) - 1e-4))
        for q, s in ((a, -1), (b, 1)):
            if ends or q in (x0 + .004, x1 - .004): f([(q, y, z - o) for y, o in prof] + [(q, prof[-1][0], z + .02), (q, prof[0][0], z + .02)], mat, (s, 0, 0))
        x += l
def around(y, prof, h=TW / 2, mat='ashlar'):
    """the same round all four sides of the tower"""
    cz = TF + TW / 2
    for (y0, o0), (y1, o1) in zip(prof, prof[1:]):
        for k in range(4):
            c, s = [(0, -1), (1, 0), (0, 1), (-1, 0)][k]; t = (-s, c); q = lambda yy, o, e: (TX + c * (h + o) + t[0] * e * (h + o), y + yy, cz + s * (h + o) + t[1] * e * (h + o))
            if k == 2: continue
            f([q(y0, o0, -1), q(y0, o0, 1), q(y1, o1, 1), q(y1, o1, -1)], mat, (c * abs(y1 - y0) + c * 1e-4, o0 - o1, s * abs(y1 - y0) + s * 1e-4))
def buttress(x, z, w, steps, way=(0, -1), base=True):
    """a pier against a wall at (x, z), standing out the way it says, w wide: steps = (from, to, how far out). Rough wall stone, each step closed by a sloping stone with a drip; dressed stones at its corners below"""
    n = Vector((way[0], way[1])); t = Vector((-n.y, n.x)); q = lambda a, o, y: (x + t.x * a + n.x * o, y, z + t.y * a + n.y * o); N3, T3 = (n.x, 0, n.y), (t.x, 0, t.y); h = w / 2
    for i, (y0, y1, d) in enumerate(steps):
        nxt = steps[i + 1][2] if i + 1 < len(steps) else 0.; fall = (d - nxt) * 1.35; H = h - .02 * i
        f([q(-H, d, y0), q(H, d, y0), q(H, d, y1), q(-H, d, y1)], 'stone', N3)
        for e in (-1, 1): f([q(e * H, -.05, y0), q(e * H, d, y0), q(e * H, d, y1), q(e * H, -.05, y1)], 'stone', (e * T3[0], 0, e * T3[2]))
        o, k, b = .07, H + .07, y1 - .02  # the stone on top: a drip, then the slope
        f([q(-k, d + o, b), q(k, d + o, b), q(k, d + o, b + .14), q(-k, d + o, b + .14)], 'ashlar', N3); f([q(-k, d + o, b), q(k, d + o, b), q(k, -.02, b), q(-k, -.02, b)], 'ashlar', (0, -1, 0))
        f([q(-k, d + o, b + .14), q(k, d + o, b + .14), q(k, nxt, b + .14 + fall), q(-k, nxt, b + .14 + fall)], 'ashlar', (N3[0], .7, N3[2]))
        for e in (-1, 1): f([q(e * k, d + o, b), q(e * k, d + o, b + .14), q(e * k, nxt, b + .14 + fall), q(e * k, -.05, b + .14 + fall), q(e * k, -.05, b)], 'ashlar', (e * T3[0], 0, e * T3[2]))
        y, c = y0 + (.95 if i == 0 and base else .0), 0
        while y < y1 - .2:  # long and short at the two free corners
            s = min(rnd.uniform(.30, .42), y1 - .02 - y); y_ = y + s - .008
            qk = (rnd.uniform(.75, 1.25), rnd.uniform(.75, 1.25))
            for e in (-1, 1):
                a, b_ = ((.30, .17) if (c + (e > 0)) % 2 else (.17, .30)); a = min(a * qk[e > 0], H - .03); b_ = min(b_ * qk[e < 0], d - .02); r = .006; E = e * (H + r); I = e * (H - a); D = d + r
                f([q(E, D, y), q(I, D, y), q(I, D, y_), q(E, D, y_)], 'ashlar', N3); f([q(E, D, y), q(E, d - b_, y), q(E, d - b_, y_), q(E, D, y_)], 'ashlar', (e * T3[0], 0, e * T3[2]))
            y += s; c += 1
    if base:
        d = steps[0][2]
        for y0, y1, o0, o1 in ((0, .70 + FLOOR * .3, .14, .14), (.70 + FLOOR * .3, .90 + FLOOR * .3, .14, .0)):
            k0, k1 = h + o0, h + o1; f([q(-k0, d + o0, y0), q(k0, d + o0, y0), q(k1, d + o1, y1), q(-k1, d + o1, y1)], 'ashlar', (N3[0], .3 if o0 > o1 else 0, N3[2]))
            for e in (-1, 1): f([q(e * k0, 0, y0), q(e * k0, d + o0, y0), q(e * k1, d + o1, y1), q(e * k1, 0, y1)], 'ashlar', (e * T3[0], .3 if o0 > o1 else 0, e * T3[2]))
REVEAL = [(.24, .02), (.24, -.035), (.12, -.035), (.085, .03), (.085, .10), (0, .22), (0, .46)]
DOOR = [(.66, .02), (.66, -.05), (.52, -.05), (.47, .03), (.47, .20), (.33, .20), (.28, .26), (.28, .44), (.14, .44), (.09, .50), (0, .60), (0, .84)]
def hood(L, z, o=.30):
    """the moulding over an arch that keeps the rain off it"""
    sp = max(p[1] for p in L) - abs(L[-1][0] - L[0][0]) * .866; top = [p for p in L if p[1] > sp - .001]; top = [(top[0][0], sp - .22)] + top + [(top[-1][0], sp - .22)]; cut(top, [(o + .10, .02), (o + .08, -.10), (o, -.10), (o - .03, .0)], z, gap=.003)
    for e in (0, -1): x, y = moved(top, o + .035)[e]; g.box(W(x, y - .05, z - .06), (.17, .16, .14), 'ashlar')
def window(x, y, w, h, z, lights=2, bars=True):
    """glass deep in the wall behind stone tracery. Returns the hole it needs"""
    L = lancet(x, y, w, h, foot=.30); cut(L, REVEAL, z, long=.09); behind(L, REVEAL, z); hood(L, z); O_ = lancet(x, y, w, h); zt, zg = z + .30, z + .41
    f([(x - w / 2, y, z + .44), (x + w / 2, y, z + .44), (x + w / 2, y - .27, z - .02), (x - w / 2, y - .27, z - .02)], 'ashlar', (0, 1, -.5))
    s = w / 2 + .30; [f([(x - s, y - .27, z - .02 - o0), (x + s, y - .27, z - .02 - o0), (x + s, y - .27 + d, z - o1), (x - s, y - .27 + d, z - o1)], 'ashlar', v) for o0, o1, d, v in ((0, .10, 0, (0, 1, 0)), (.08, .10, -.13, (0, 0, -1)))]; f([(x - s, y - .40, z - .10), (x + s, y - .40, z - .10), (x + s, y - .40, z + .02), (x - s, y - .40, z + .02)], 'ashlar', (0, -1, 0)); [f([(x + e * s, y - .27, z - .10), (x + e * s, y - .40, z - .10), (x + e * s, y - .40, z + .02), (x + e * s, y - .27, z + .02)], 'ashlar', (e, 0, 0)) for e in (-1, 1)]
    f([(*p, zg) for p in O_], 'leaded', (0, 0, -1))
    if lights == 2:
        lw = (w - .11) / 2 - .045; sp = y + h - w * .866; hh = sp - y + lw * .866 - .05; holes = [lancet(x + e * (lw / 2 + .055), y + .04, lw, hh, 4, 9) for e in (-1, 1)] + [ring(x, sp + w * .43, w * .150, 10)]
    else: holes = [lancet(x, y + .04, w - .12, h - .10, 5, 9)]
    plate(O_, [edge(q, zt, zg) for q in holes], zt, 'ashlar')
    for q in holes[:lights]: f([(q[0][0], q[0][1], zt + .03), (q[-1][0], q[-1][1], zt + .03), (q[-1][0], q[-1][1], zg), (q[0][0], q[0][1], zg)], 'ashlar', (0, 1, 0))
    k = int(h / .62)
    if bars: [g.box(W(x, y + .62 * (i + .55), zg - .02), (w - .1, .018, .018), 'iron') for i in range(k) if y + .62 * (i + .55) < y + h - w * .75]
    return moved(L, .22)
def build():
    global g, rnd; rnd = random.Random(26); g = MB(); cz = 76.; T_ = TF + TW / 2
    # nave: its front with the windows and the wheel in it, the sides, the slates
    holes = [window(NX + e * 2.7, 4.62, 1.5, 5.5, NZ) for e in (-1, 1)]; c = ring(NX, 13.1, 1.12, 32); cut(c, [(.30, .02), (.30, -.05), (.18, -.05), (.12, .04), (.12, .12), (0, .22), (0, .42)], NZ, closed=True); behind(c, [(.30, .02), (.30, -.05), (.18, -.05), (.12, .04), (.12, .12), (0, .22), (0, .42)], NZ, True); holes.append(moved(c, .28, True))
    def petal(a, r0=.36, r1=.80, w0=.10, w1=.235):  # between two spokes, round at its outer end
        P = [(-w0, r0), (-w1, r1)] + [(-w1 * cos(b), r1 + w1 * sin(b)) for b in (pi / 4, pi / 2, 3 * pi / 4)] + [(w1, r1), (w0, r0)]; return [(NX + u * cos(a) + v * sin(a), 13.1 - u * sin(a) + v * cos(a)) for u, v in P]
    wheel = [petal(i * pi / 4) for i in range(8)] + [ring(NX, 13.1, .17, 10)]; plate(c, [edge(q, NZ + .24, NZ + .38) for q in wheel], NZ + .24, 'ashlar'); f([(*p, NZ + .38) for p in c], 'leaded', (0, 0, -1))
    plate([(-1.0, 0), (8.4, 0), (8.4, 11.6), (NX, 16.6), (-1.6, 11.6), (-1.0, 11.6)], holes, NZ, 'stone')
    f([(8.4, 0, NZ), (8.4, 0, NZ + 17), (8.4, 11.6, NZ + 17), (8.4, 11.6, NZ)], 'stone', (1, 0, 0)); f([(-1.6, 6, NZ + 2), (-1.6, 6, NZ + 17), (-1.6, 11.6, NZ + 17), (-1.6, 11.6, NZ)], 'stone', (-1, 0, 0))
    for e in (-1, 1): f([(NX, 16.75, NZ + .1), (NX + e * 5.35, 11.4, NZ + .1), (NX + e * 5.35, 11.4, NZ + 17.4), (NX, 16.75, NZ + 17.4)], 'roof3', (e, 1, 0), [(0, 7.6), (0, 0), (17.3, 0), (17.3, 7.6)])
    a = pi / 4
    for e in (-1, 1):  # the gable's coping: long stones on the slope, a drip under them
        long = 5.25 * 2 ** .5 if e > 0 else 4.5 * 2 ** .5; d = .12
        while d < long - .05:
            l = min(rnd.uniform(.75, 1.15), long - d); k = (d + l / 2) / 2 ** .5; rot = Matrix.Rotation(e * a, 3, 'Y')
            g.box(W(NX + e * (k + .07), 16.6 - k + .07, NZ - .01), (l - .01, .52, .16), 'ashlar', rot); g.box(W(NX + e * (k - .05), 16.6 - k - .05, NZ - .05), (l - .01, .20, .12), 'ashlar', rot); d += l
    g.box(W(8.5, 11.35, NZ - .02), (.62, .60, .55), 'ashlar'); g.box(W(8.42, 10.98, NZ - .0), (.42, .44, .22), 'ashlar')
    g.box(W(NX, 16.86, NZ), (.50, .46, .42), 'ashlar'); g.box(W(NX, 17.2, NZ), (.30, .30, .30), 'ashlar'); g.box(W(NX, 17.95, NZ), (.15, .15, 1.3), 'ashlar'); g.box(W(NX, 18.15, NZ), (.76, .14, .15), 'ashlar')
    for i in range(12): p, q = [(NX + .22 * cos(b), 18.15 + .22 * sin(b)) for b in (i * pi / 6, (i + 1) * pi / 6)]; g.cyl(W(*p, NZ), W(*q, NZ), .04, .04, 'ashlar', 5)
    foot = [(0, .16), (.78 + .1, .16), (.96 + .1, .06), (1.10, -.01)]; sill = [(3.76, 0), (3.84, .11), (3.93, .12), (4.10, 0)]
    for x0, x1 in ((-1.0, NX - .52), (NX + .52, 7.62)): course(x0, x1, NZ, foot, ends=False); course(x0, x1, NZ, sill, ends=False)
    buttress(NX, NZ, .88, [(0, 3.7, 1.08), (3.7, 7.3, .74), (7.3, 10.2, .42)]); buttress(8.10, NZ, .92, [(0, 3.7, 1.0), (3.7, 7.3, .70), (7.3, 10.4, .42)])
    for z in (77.2, 81.5, 86.): buttress(8.4, z, .85, [(0, 4.2, .95), (4.2, 9.2, .55)], (1, 0))
    # the tower: door, window, clock, two bell openings with slats
    D = lancet(TX, FLOOR, 2.3, 4.75, 7, .45); cut(D, DOOR, TF, gap=.002); behind(D, DOOR[1:], TF); hood(D, TF, .74); sp = FLOOR + 4.75 - 2.3 * .866
    for e in (-1, 1):
        for o, z in ((.40, .115), (.21, .355)):  # slim columns in the corners of the arch
            x = TX + e * (1.15 + o); g.cyl(W(x, FLOOR + .30, TF + z), W(x, sp - .22, TF + z), .058, .058, 'ashlar', 10); g.box(W(x, FLOOR + .13, TF + z), (.19, .19, .26), 'ashlar'); g.cyl(W(x, FLOOR + .24, TF + z), W(x, FLOOR + .33, TF + z), .09, .062, 'ashlar', 10); g.cyl(W(x, sp - .24, TF + z), W(x, sp - .06, TF + z), .06, .105, 'ashlar', 10); g.box(W(x, sp - .01, TF + z), (.23, .23, .10), 'ashlar')
    Z = TF + .74; g.box(W(TX, sp - .03, Z - .02), (2.34, .20, .22), 'ashlar'); A_ = [p for p in lancet(TX, FLOOR, 2.3, 4.75, 7, .45) if p[1] > sp - .001]; tr = [ring(TX + u, sp + v, r, 22) for u, v, r in ((0, 1.18, .30), (-.42, .50, .30), (.42, .50, .30))]; plate(A_, [edge(q, Z - .06, Z + .06) for q in tr], Z - .06, 'ashlar'); f([(*p, Z + .06) for p in A_], 'leaded', (0, 0, -1))
    top = sp - .13
    for e in (-1, 1):
        for j in range(5): g.box(W(TX + e * (.12 + j * .228), (FLOOR + top) / 2, Z + .02 - .010 * ((j * 7 + e) % 3)), (.222, .06, top - FLOOR), 'pdoor')
        for y in (.45, 1.40, 2.35): y += FLOOR; g.box(W(TX + e * .62, y, Z - .035), (1.00, .02, .085), 'iron'); g.cyl(W(TX + e * .13, y, Z - .03), W(TX + e * .13, y, Z - .06), .065, .045, 'iron', 10); [g.cyl(W(TX + e * (.28 + q * .24), y, Z - .04), W(TX + e * (.28 + q * .24), y, Z - .062), .024, .015, 'iron', 6) for q in range(4)]
        for q in range(10): b, b_ = q * pi / 5, (q + 1) * pi / 5; g.cyl(W(TX + e * .15 + cos(b) * .09, FLOOR + 1.15 + sin(b) * .09, Z - .06), W(TX + e * .15 + cos(b_) * .09, FLOOR + 1.15 + sin(b_) * .09, Z - .06), .012, .012, 'iron', 5)
    holes = [[p for p in moved(D, .64)]]; holes.append(window(TX, 7.55, 1.1, 3.9, TF, 1))
    for e in (-1, 1):
        B = lancet(TX + e * 1.02, 18.98, 1.0, 2.55); cut(B, [(.17, .02), (.17, -.03), (.09, -.03), (.05, .06), (0, .14), (0, .50)], TF); holes.append(moved(B, .15)); f([(*p, TF + .5) for p in B], 'dark', (0, 0, -1))
        for i in range(13):
            y = 19.05 + i * .185; m = B[0][0], B[-1][0]; l = 1. if y < 20.6 else 2 * (1. * (max(0, 1 - ((y - (18.98 + 2.55 - .866)) / 1.) ** 2)) ** .5 - .5)
            if l > .15: g.box(W(TX + e * 1.02, y, TF + .30), (l, .26, .022), 'wood', Matrix.Rotation(.75, 3, 'X'))
        f([(m[0] - .15, 18.98, TF + .3), (m[1] + .15, 18.98, TF + .3), (m[1] + .15, 18.90, TF - .05), (m[0] - .15, 18.90, TF - .05)], 'ashlar', (0, 1, -.2))
    h = TW / 2; plate([(TX - h, 0), (TX + h, 0), (TX + h, 22), (TX - h, 22)], holes, TF, 'stone')
    for e in (-1, 1): f([(TX + e * h, 0, TF), (TX + e * h, 0, TF + TW), (TX + e * h, 22, TF + TW), (TX + e * h, 22, TF)], 'stone', (e, 0, 0))
    f([(TX - h, 11, TF + TW), (TX + h, 11, TF + TW), (TX + h, 22, TF + TW), (TX - h, 22, TF + TW)], 'stone', (0, 0, 1))
    band = [(-.16, -.01), (-.08, .12), (.02, .13), (.24, -.01)]; [around(y, band) for y in (6.42, 12.4, 18.55)]; around(21.95, [(-.30, -.01), (-.14, .10), (-.02, .12), (.0, .22), (.16, .22), (.24, .04)])
    for e in (-1, 1):
        x0, x1 = sorted((TX + e * (h - .0), TX + e * 1.88)); course(TX + e * 2.3 - .35 if e < 0 else TX + 1.86, TX - 1.86 if e < 0 else TX + 2.3 + .35, TF, foot, ends=False)
        buttress(TX + e * (h - .50), TF, .98, [(0, 6.2, .82), (6.2, 12.2, .56), (12.2, 17.2, .32)]); buttress(TX + e * h, TF + .62, .98, [(0, 6.2, .62), (6.2, 12.2, .46), (12.2, 17.2, .30)], (e, 0))
    g.cyl(W(TX, 15.5, TF + .05), W(TX, 15.5, TF - .14), 1.45, 1.45, 'ashlar', 36); g.cyl(W(TX, 15.5, TF), W(TX, 15.5, TF - .18), 1.22, 1.22, 'frame', 36); [g.box(W(TX + sin(i * pi / 6) * 1.02, 15.5 + cos(i * pi / 6) * 1.02, TF - .2), (.07, .05, .22), 'dark', Matrix.Rotation(i * pi / 6, 3, 'Y')) for i in range(12)]
    # a parapet of open work round the foot of the spire, a pinnacle at each corner
    for k in range(3):
        c_, s_ = [(0, -1), (1, 0), (-1, 0)][k]; t = (-s_, c_)
        for i in range(7): u = (i - 3) * .66; p = (TX + c_ * (h - .10) + t[0] * u, T_ + s_ * (h - .10) + t[1] * u); up = i % 2 == 0; g.box(W(p[0], 22.40 + (.16 if up else 0), p[1]), ((.665, .22, .5 + (.32 if up else 0)) if s_ else (.22, .665, .5 + (.32 if up else 0))), 'stone'); g.box(W(p[0], 22.69 + (.32 if up else 0), p[1]), ((.70, .34, .09) if s_ else (.34, .70, .09)), 'ashlar')
    b0, hh, r0 = 22.1, 10.6, 2.62
    for i in range(8):
        A2 = [(cos((i + q + .5) * pi / 4), sin((i + q + .5) * pi / 4)) for q in (0, 1)]; m = (A2[0][0] + A2[1][0], .4, A2[0][1] + A2[1][1]); f([(TX + A2[0][0] * r0, b0, T_ + A2[0][1] * r0), (TX + A2[1][0] * r0, b0, T_ + A2[1][1] * r0), (TX, b0 + hh, T_)], 'roof3', m, [(0, 0), (2., 0), (1., hh)])
        q = A2[0]; g.cyl(W(TX + q[0] * r0, b0, T_ + q[1] * r0), W(TX + q[0] * .06, b0 + hh - .1, T_ + q[1] * .06), .075, .04, 'ashlar', 5)
    for a_ in (-1, 1):
        for b_ in (-1, 1):
            x, z = TX + a_ * (h - .22), T_ + b_ * (h - .22); g.box(W(x, 22.75, z), (.56, .56, 1.5), 'ashlar'); g.box(W(x, 23.55, z), (.70, .70, .12), 'ashlar'); C = [(x + u * .29, 23.6, z + v * .29) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for i in range(4): p, q = C[i], C[(i + 1) % 4]; f([p, q, (x, 25.5, z)], 'ashlar', (p[0] + q[0] - 2 * x, .3, p[2] + q[2] - 2 * z))
            g.box(W(x, 25.45, z), (.17, .17, .12), 'ashlar'); g.box(W(x, 25.62, z), (.10, .10, .2), 'ashlar')
    top = W(TX, 0, T_); g.cyl(top + Vector((0, 0, b0 + hh - .3)), top + Vector((0, 0, b0 + hh + 1.6)), .05, .03, 'iron', 6); g.box(top + Vector((0, 0, b0 + hh + 1.1)), (.7, .05, .05), 'iron')
    for i in range(3):  # the steps, each cut from several long stones
        x = .2 - (15 - i) / 2; e = -x + .4
        while x < e - .05: l = min(rnd.uniform(1.5, 2.3), e - x); l = e - x if e - x - l < .6 else l; g.box(W(x + l / 2, .1 + i * .16, cz - 3.2 + i * .45), (l - .008, 1.2, .18), 'step'); x += l
    f([(-7.3, FLOOR, 74.3), (9.2, FLOOR, 74.3), (9.2, FLOOR, 76.6), (-7.3, FLOOR, 76.6)], 'step', (0, 1, 0)); g.box(W(.2, .25, 74.32), (14.6, .06, .5), 'step')
    return [g.done('church_new')]
def eyes(): return [W(x, y, z) for z in (-8, 0, 10, 20, 30, 40, 48, 55, 60, 64, 68, 71) for x in (-5.4, -3, 0, 3, 5.4) for y in (.9, 1.7, 3.2)] + [W(x, y, z) for x in (10, 13) for z in (62, 70, 74) for y in (1.7,)] + [W(0, 30, 10), W(-10, 25, 30), W(10, 25, 30)]
door = W(TX, 2.5, 74)
def dens(c, n): return max(.30, min(1.5, 1.45 - (c - door).length * .062)) * (1 if n.z > -.2 else .5)
if __name__ == '__main__':
    import bpy
    bpy.ops.wm.open_mainfile(filepath=WORK + 'town.blend'); kit.sc = bpy.context.scene; kit.O = bpy.data.objects
    for k in list(MA):
        if bpy.data.materials.get(k): MA[k] = bpy.data.materials[k]
        else: del MA[k]
    if 'wood' not in MA: MA['wood'] = surf('wood', 'weathered_planks', 1.4, (.9, .72, .55), .4, .01)
    plain_photos(); S_ = kit.O['church'].get('pic', 1024) if 'church' in kit.O else 1024
    if 'church' in kit.O: bpy.data.objects.remove(kit.O['church'])
    parts = build(); bpy.context.view_layer.update(); F = gather(parts); [bpy.data.objects.remove(o) for o in parts]; F = [([Vector((p.x, p.y, max(p.z, 0))) for p in P], *r) for P, *r in F if max(p.z for p in P) > .001]; F = [q for q in F if sum((b - q[0][0]).cross(c - q[0][0]).length for b, c in zip(q[0][1:], q[0][2:])) > 1e-6]; other = []
    for o in kit.O:
        if o.type == 'MESH' and o.name not in ('goods', 'yard', 'fallen', 'shut', 'inside_shut', 'inside'): other += [([o.matrix_world @ o.data.vertices[i].co for i in p.vertices], '', None, 0) for p in o.data.polygons]
    must = {i for i, q in enumerate(F) if newell(q[0]).length > .008 and q[1] != 'iron' and newell(q[0]).normalized().y > -.3}
    q = tidy(F, eyes(), other, must=must); o = mesh('church', q); o['fine'] = pack(o, S_, dens); o['pic'] = S_; bpy.ops.wm.save_as_mainfile(filepath=WORK + 'town.blend', compress=False)
