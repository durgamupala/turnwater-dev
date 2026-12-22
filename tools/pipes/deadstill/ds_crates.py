"""ds_crates: Deadstill's stack of supply crates (three plank crates, a pair of ammunition chests, rope lashing).

  python ds_crates.py WORKDIR [atlas px, default 1024]

Every board, post, strap and nail is laid out from one table of parts. A part makes its own high version (rounded, chipped, split,
nailed, textured from one plank of a Poly Haven scan) and its own low version (front + edges in one UV strip). For the bake the parts
are moved 3 m apart, so no ray can hit a neighbour; AO is baked on the assembled low-poly. Tones, dust, stains, rust, paint and rope are
then put on in texture space from the real position of each texel. World here is the game's: metres, y up; Blender gets (x,-z,y).
"""
import math, os, subprocess, sys
import bpy
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../factory/real'))
import polyhaven as ph

OUT = sys.argv[1]
PX = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
SS = 2
BP = PX * SS
ID = 'ds_crates'
R = np.random.default_rng(11)

# one plank per row: scan, along-grain axis, (a0, a1) along, (b0, b1) across, as fractions of the picture from its top left
PINE = [(.165, .77, .139, .175), (.075, .68, .085, .121), (.0, .51, .302, .343), (.13, .73, .356, .393), (.10, .70, .615, .653),
        (.485, 1., .667, .704), (.16, .77, .718, .756), (.51, 1., .771, .807), (.13, .735, .874, .912)]
AGED = [(.062, .705, .245, .287), (.49, 1., .462, .496), (.0, .41, .51, .549), (.49, 1., .562, .599), (.35, .90, .822, .861)]
OLD = [(.0, .9, a / 476 + .012, b / 476 - .012) for a, b in ((78, 148), (148, 217), (217, 284), (284, 351), (351, 420))]
BROWN = [(.0, 1., (i * 36.6 + 57) / 476 + .008, (i * 36.6 + 93) / 476 - .008) for i in range(11)]
SCANS = {'pine': ('raw_plank_wall', 0, PINE), 'aged': ('raw_plank_wall', 0, AGED), 'old': ('old_planks_02', 1, OLD),
         'brown': ('weathered_brown_planks', 0, BROWN), 'rough': ('rough_wood', 1, [(.0, 1., k / 6, (k + 1) / 6) for k in range(6)])}
MATS = ['raw_plank_wall', 'old_planks_02', 'weathered_brown_planks', 'rough_wood']

P = []          # parts
NAILS = []      # (position, outward normal, rust strength)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Frame:
    """yawed box frame: local (x right, y up, z front) -> game"""
    def __init__(s, x, y, z, yaw, tip=0.):
        c, q = math.cos(yaw), math.sin(yaw)
        s.o = np.array([x, y, z], float)
        s.m = np.array([[c, 0, q], [0, 1, 0], [-q, 0, c]]) @ np.array([[math.cos(tip), -math.sin(tip), 0], [math.sin(tip), math.cos(tip), 0], [0, 0, 1]])

    def p(s, *v):
        return s.o + s.m @ np.array(v, float)

    def d(s, *v):
        return s.m @ np.array(v, float)


def noise1(n, step, rg):
    """smooth random curve, n samples, features every `step` samples"""
    k = max(3, int(n / step) + 2)
    return np.interp(np.linspace(0, k - 1, n), np.arange(k), rg.random(k))


def board(c, u, n, L, W, T, wood='pine', tone=1., kind='wood', edges=True, ends='', post=0., nails=(), key=None, slant=(0, 0), warp=.007,
          group='', lod=True, chips=1., dens=1., bolts=(), split=.4, tint=(1, 1, 1), fresh=0):
    """centre of the FRONT face, grain direction, outward normal. ends: any of '-+' . post>0: square post whose +v side also shows."""
    u, n = unit(u), unit(n)
    v = np.cross(n, u)
    w = R.uniform(-warp, warp, 4)
    if post:
        sec = [(-W / 2, -post), (-W / 2, 0), (W / 2, 0), (W / 2, -T), (W / 2 - post, -T)]
    elif edges:
        sec = [(-W / 2, -T), (-W / 2, 0), (W / 2, 0), (W / 2, -T)]
    else:
        sec = [(-W / 2, 0), (W / 2, 0)]
    P.append(dict(c=np.asarray(c, float), u=u, v=v, n=n, L=L, W=W, T=T, wood=wood, tone=tone * R.uniform(.82, 1.14), kind=kind, sec=sec, ends=ends, post=post,
                  nails=list(nails), key=key, slant=slant, warp=w, group=group, lod=lod, chips=chips, dens=dens, bolts=list(bolts), split=split, fresh=fresh,
                  tint=np.array(tint) * R.uniform(.96, 1.04, 3), seed=int(R.integers(1 << 30))))
    for a, b in nails:
        NAILS.append((c + u * a + v * b, n, R.uniform(.3, 1.)))
    for a, b in bolts:
        NAILS.append((c + u * a + v * b, n, R.uniform(.7, 1.2)))
    return P[-1]


def warpf(p, a, b):
    """corner offsets, bilinear over the board"""
    s, t = a / p['L'] + .5, b / p['W'] + .5
    w = p['warp']
    return (w[0] * (1 - s) + w[1] * s) * (1 - t) + (w[2] * (1 - s) + w[3] * s) * t


def place(p, a, b, h):
    """board coordinates -> game position"""
    a = a + np.where(a > 0, p['slant'][1], p['slant'][0]) * (b / p['W']) * np.clip(np.abs(a) / p['L'] * 4 - 1, 0, 1)
    h = h + warpf(p, a, b)
    return p['c'] + np.multiply.outer(a, p['u']) + np.multiply.outer(b, p['v']) + np.multiply.outer(h, p['n'])


# ------------------------------------------------------------------ the stack
def widths(total, n, gap):
    w = R.uniform(.75, 1.3, n)
    w = w / w.sum() * (total - gap * (n - 1))
    x, out = -total / 2, []
    for k in w:
        out.append((x + k / 2, k))
        x += k + gap
    return out


def pick(mix):
    return R.choice(list(mix), p=np.array(list(mix.values())) / sum(mix.values()))


def crate(name, f, s, h, mix, sides, tone=1., red=False, cracked=None, npl=6, pale=None):
    """f: frame at the crate's centre. sides: 'v' upright boards on rails, 'h' lying boards on posts."""
    tf, tp, pw, st = .034, .022, .092, .05       # frame proud, plank, post width, skid
    H, top, bot = h / 2, h / 2 - .034, -h / 2 + st
    for k in range(4):
        q = Frame(0, 0, 0, k * math.pi / 2)
        N, V = f.m @ q.d(0, 0, 1), f.m @ q.d(1, 0, 0)
        Y = f.d(0, 1, 0)
        at = lambda a, y, z: f.o + V * a + Y * y + N * z
        hh, mid = top - bot, (top + bot) / 2
        # corner post at the right-hand end: u is up, so v = n x u points to -V; use u = down to have v = +V
        board(at(s / 2 - pw / 2, mid, s / 2), -Y, N, hh, pw, pw, 'rough' if R.random() < .5 else 'old', .95 * tone, ends='-+', post=tf, warp=0, chips=1.6)
        nails = lambda L, n, w: [(a + R.uniform(-.012, .012), b * w * .24) for a in np.linspace(-L / 2 + .07, L / 2 - .07, n) for b in (-1, 1)]
        inner = s - 2 * pw
        rails = [(top - .05, .10), (bot + .05, .10)]
        if sides == 'v':
            rails.append((mid + (.05 if red else -.04), .125 if red else .095))
        for i, (y, w) in enumerate(rails):
            board(at(0, y, s / 2 - .001), V, N, inner, w, tf, pick(mix), tone * .95, 'red' if red and i == 2 else 'wood', nails=nails(inner, npl, w), warp=.0035, lod=i < 2 or red, chips=1.3)
        if sides == 'h':       # one brace from corner to corner, turned about on every other side
            yy = hh - .2
            a = math.atan2(yy, inner) * (1 if k % 2 else -1)
            LL = math.hypot(yy, inner) - .16
            board(at(0, mid, s / 2 - .003), V * math.cos(a) + Y * math.sin(a), N, LL, .1, tf - .003, pick(mix), tone, nails=nails(LL, 5, .1), warp=.002, ends='-+', chips=1.4)
        # boards: from post to post behind the frame
        for i, (x, w) in enumerate(widths(s - .05 if sides == 'v' else hh - .01, npl, .013)):
            wood = pick(mix)
            z = s / 2 - tf + R.uniform(-.004, .001)
            tn = tone * (1.25 if pale == (k, i) else 1)
            wood = 'pine' if pale == (k, i) else wood
            if sides == 'v' and cracked == (k, i):
                # snapped between the top rail and the middle one: splinters of different length, pushed in
                y0, y1 = mid + .1, top - .09
                w3 = [w * .3, w * .42, w * .28]
                xx = x - w / 2
                for j, ww in enumerate(w3):
                    cx = xx + ww / 2
                    xx += ww
                    l1, l2 = [(.2, .05), (.13, .17), (.24, .08)][j]
                    lean = R.uniform(-.09, .09)
                    dn, up = Y, -Y
                    inn = [.04, .07, .025][j]
                    top_d = unit(-Y - N * inn / l1 * 1.1 + V * lean * .5)
                    board(at(cx, y1 + .02, z - .001) + top_d * l1 / 2, top_d, N - top_d * (N @ top_d), l1 + .04, ww - .002, tp, wood, tn * 1.1, ends='+', slant=(0, [.10, -.15, .12][j]), fresh=1, warp=0, chips=2.5, lod=j == 1, split=1)
                    bd = unit(Y - N * inn / l2 * .5 + V * lean)
                    board(at(cx, y0 - .02, z - .001) + bd * l2 / 2, bd, N - bd * (N @ bd), l2 + .04, ww - .002, tp, wood, tn * 1.1, ends='+', slant=(0, [-.11, .16, -.08][j]), fresh=1, warp=0, chips=2.5, lod=j == 1, split=1)
                board(at(x, (bot + y0) / 2, z), Y, N, y0 - bot, w, tp, wood, tn)
                continue
            if sides == 'v':
                board(at(x, mid, z), Y, N, hh, w, tp, wood, tn)
            else:
                board(at(0, mid + x, z), V, N, s - 2 * tf - .02, w, tp, wood, tn)
        # corner irons: one plate on this face, one round the corner, top and bottom
        for y, kk in ((top - .05, 0), (bot + .05, 1)):
            key = f'iron{(k + kk) % 3}'
            bl = [(-.075, 0), (0, .012), (.07, -.008)]
            board(at(s / 2 - .11, y, s / 2 + .004), V, N, .22, .052, .005, 'rough', 1, 'iron', edges=False, key=key + 'a', warp=0, bolts=bl, lod=False, dens=1.3)
            V2, N2 = -N, V
            board(f.o + V * (s / 2 + .004) + Y * y + N * (s / 2 - .11), V2, N2, .22, .052, .005, 'rough', 1, 'iron', edges=False, key=key + 'b', warp=0, bolts=bl, lod=False, dens=1.3)
    # deck and floor, boards along x, battens and skids
    X, Y, Z = f.d(1, 0, 0), f.d(0, 1, 0), f.d(0, 0, 1)
    ws = widths(s - .012, npl, .012)
    for i, (z, w) in enumerate(ws):
        wood = pick(mix)
        board(f.p(0, top, 0) + Z * z + Y * R.uniform(-.004, .001), X, Y, s - .006, w, tp, wood, tone, ends='-+', key=f'{name}deck{i}', lod=False)
        board(f.p(0, bot, 0) + Z * z, X, -Y, s - .006, w, tp, wood, tone * .8, ends='-+', key=f'{name}deck{i}', lod=False)
    for i in range(3):       # the far version's deck: three boards for six
        z0, z1 = -s / 2 + s / 3 * i, -s / 2 + s / 3 * (i + 1)
        P.append(dict(quad=[f.p(a, top, b) for a, b in ((-s / 2, z1), (s / 2, z1), (s / 2, z0), (-s / 2, z0))], strip=f'{name}deck{2 * i + 1}', lodonly=True))
    P.append(dict(quad=[f.p(a, bot - .001, b) for a, b in ((-s / 2, -s / 2), (s / 2, -s / 2), (s / 2, s / 2), (-s / 2, s / 2))], strip=f'{name}deck2', lodonly=True))
    for i, x in enumerate((-s / 2 + .075, s / 2 - .075)):
        board(f.p(x, H, 0) + Z * R.uniform(-.012, .012), Z, Y, s + R.uniform(-.02, .03), .11, .034, pick(mix), tone, ends='-+', nails=[(a, b) for a in np.linspace(-s / 2 + .1, s / 2 - .1, npl) for b in (-.025, .025)], key=f'{name}bat{i}', chips=2.2, warp=0)
        board(f.p(0, -H, 0) + Z * x, X, -Y, s - .02, .1, st, 'rough', tone * .8, ends='-+', chips=1.6, warp=0)
    # the dark inside, seen through the gaps
    e = s / 2 - tf - tp - .012
    P.append(dict(box=(f, e, bot + tp, top - tp), back=.16 if cracked else 0))


def rope(pts, r=.021, n=5, kind='rope', lod=False, smooth=True):
    P.append(dict(tube=np.array(pts, float), r=r, n=n, kind=kind, lodtube=lod))


def chest(name, f, w, h, d, tone, open_=0.):
    """ammunition chest: painted boards, iron-bound corners, two hasps, two hinges, rope beckets"""
    X, Y, Z = f.d(1, 0, 0), f.d(0, 1, 0), f.d(0, 0, 1)
    H, lid, sk = h / 2, .085, .035
    bot, seam = -H + sk, H - lid
    for k, (N, V, ww, dd) in enumerate(((Z, X, w, d), (X, -Z, d, w), (-Z, -X, w, d), (-X, Z, d, w))):
        at = lambda a, y, z: f.o + V * a + Y * y + N * z
        bh = seam - bot
        c1 = bh * R.uniform(.42, .58)
        for y, hh in ((bot + c1 / 2, c1 - .004), (bot + c1 + (bh - c1) / 2, bh - c1 - .004)):
            board(at(0, y, dd / 2 - .012), V, N, ww - .03, hh, .02, pick({'aged': 1, 'old': 2}), tone, 'drab', edges=False, warp=.002, lod=False)
        P.append(dict(quad=[at(a * (ww / 2 - .012), y, dd / 2 - .012) for a, y in ((-1, bot), (1, bot), (1, seam), (-1, seam))], strip=f'p{len(P) - 1}', lodonly=True))
        board(at(0, seam + lid / 2, dd / 2), V, N, ww, lid - .004, .024, pick({'aged': 1, 'old': 2}), tone, 'drab', edges=True, warp=0, chips=1.5)
        for sx in (-1, 1):
            if k % 2:
                board(at(sx * (ww / 2 - .06), (bot + seam) / 2, dd / 2 + .012), Y, N, bh, .085, .026, 'old', tone, 'drab', nails=[(a, b) for a in (-.13, 0, .13) for b in (-.02, .02)], warp=0, chips=1.5, lod=False)
            board(at(sx * (ww / 2 - .028), (bot + seam) / 2, dd / 2 - (.006 if k % 2 == 0 else -.0135)), Y, N, bh, .056, .005, 'rough', 1, 'iron', edges=False, key=f'ang{(k + sx) % 3}', warp=0, bolts=[(-.12, .006), (.02, -.006), (.14, .004)], lod=False)
        if k % 2:       # rope becket through a cleat
            y = bot + bh * .62
            board(at(0, y + .03, dd / 2 + .018), V, N, .3, .07, .032, 'old', tone * .9, 'drab', nails=[(-.13, 0), (.13, 0)], warp=0, key=name + 'cl', lod=False)
            rope([at(a, y - b, dd / 2 + z) for a, b, z in ((-.1, -.02, .016), (-.105, .02, .04), (-.06, .095, .05), (.06, .1, .05), (.105, .025, .04), (.1, -.02, .016))], .014, 4)
        if k == 0:
            for sx in (-1, 1):
                x = sx * ww * .27
                board(at(x, seam - .01, dd / 2 + .007), -Y, N, .17, .05, .006, 'rough', 1, 'iron', edges=False, key='hasp', warp=0, bolts=[(-.06, 0), (-.035, .0)], lod=False, dens=1.4)
                board(at(x, seam - .055, dd / 2 + .032), V, N, .036, .05, .034, 'rough', 1, 'iron', ends='-+', key='staple', warp=0, lod=False, dens=1.3)
        if k == 2:
            for sx in (-1, 1):
                board(at(sx * ww * .28, seam - .03, dd / 2 + .006), Y, N, .24, .055, .006, 'rough', 1, 'iron', edges=False, key='hinge', warp=0, bolts=[(-.09, 0), (-.05, .01), (.06, 0), (.09, 0)], lod=False, dens=1.2)
                board(at(sx * ww * .28, seam, dd / 2 + .02), V, N, .06, .022, .022, 'rough', 1, 'iron', key='pin', warp=0, lod=False, dens=1.3)
    for i, (z, ww) in enumerate(widths(d + .01, 3, .004)):
        board(f.p(0, H, 0) + Z * z, X, Y, w + .012, ww, .02, pick({'aged': 1, 'old': 2}), tone, 'drab', edges=False, warp=.001, chips=1.6, lod=name == 'D2')
    board(f.p(0, bot, 0), X, -Y, w - .02, d - .02, .02, 'old', .8, 'wood', edges=False, warp=0, dens=.45, lod=name == 'D1')
    for z in (-1, 1):
        board(f.p(0, -H, 0) + Z * z * (d / 2 - .09), X, -Y, w - .06, .07, sk, 'rough', .8, ends='-+', key='csk', warp=0, lod=False)


A = Frame(-.8, .625, 0, .10)
B = Frame(.70, .59, .18, -.14)
C = Frame(-.09, 1.8, .10, .13)
SA, SB, SC = 1.28, 1.18, 1.12
crate('A', A, SA, 1.25, {'aged': 5, 'brown': 2, 'pine': 2}, 'h', .82, npl=6, pale=(0, 3))
crate('B', B, SB, 1.18, {'old': 5, 'brown': 1.5, 'aged': 1}, 'v', 1.05, npl=6, pale=(1, 4))
crate('C', C, SC, 1.10, {'pine': 5, 'aged': 3, 'old': 1}, 'v', .88, red=True, cracked=(0, 3), npl=6)
for i, x in enumerate((.36, .98)):       # bearers that bring the second crate up to the first one's height
    board(np.array([x, 1.25, .16]), [.05 - .12 * i, 0, 1], [0, 1, 0], 1.34, .13, .068, 'rough', .85, ends='-+', chips=2, warp=0, lod=False)
D1 = Frame(.20, .245, 1.42, .20)
D2 = Frame(.215, .49 + .225, 1.41, .13)
chest('D1', D1, 1.0, .49, .74, 1.)
chest('D2', D2, .98, .45, .72, 1.1)


# ------------------------------------------------------------------ rope
def corners(f, s, d=None):
    d = d or s
    return [f.p(a * s / 2, 0, b * d / 2)[[0, 2]] for a in (-1, 1) for b in (-1, 1)]


def hull(pts):
    from scipy.spatial import ConvexHull
    h = ConvexHull(np.array(pts))
    return h.points[h.vertices]


rr = .021
WY = .80
off = []
for p2 in (corners(A, SA) + corners(B, SB) + corners(D2, .98 + .03, .72 + .03)):
    off += [p2 + rr * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
loop = hull(off)
keep = [loop[0]]
for q in loop[1:]:
    if np.linalg.norm(q - keep[-1]) > .012:
        keep.append(q)
if np.linalg.norm(keep[0] - keep[-1]) < .012:
    keep.pop()
wv = lambda q: WY - .05 * max(0, q[1] - .8)
ring = []
for a, b in zip(keep, keep[1:] + keep[:1]):       # free spans sag a little
    ring.append([a[0], wv(a), a[1]])
    l = np.linalg.norm(b - a)
    if l > .9:
        m = (a + b) / 2
        ring.append([m[0], (wv(a) + wv(b)) / 2 - .018 * l, m[1]])
rope(ring + ring[:1], rr, 5, lod=True)


def xrange(f, s, z0):
    """x of the crate's outline where it crosses the plane z = z0"""
    c = corners(f, s)
    c = [c[0], c[1], c[3], c[2]]
    xs = []
    for a, b in zip(c, c[1:] + c[:1]):
        if (a[1] - z0) * (b[1] - z0) < 0:
            xs.append(a[0] + (b[0] - a[0]) * (z0 - a[1]) / (b[1] - a[1]))
    return min(xs), max(xs)


def ring_knot(c, ax, r=.03, tr=.017, n=6):
    ax = unit(ax)
    a = unit(np.cross(ax, [.3, .2, .9]))
    b = np.cross(ax, a)
    return [c + r * (a * math.cos(t) + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n + 1)]


for z0, dz in ((-.17, .03), (.36, -.04)):
    cl, cr = xrange(C, SC, z0)
    al, _ = xrange(A, SA, z0 - dz)
    _, br = xrange(B, SB, z0 + dz)
    q = rr * .8
    ztop = 2.35 + rr
    pts = [[al - rr, WY - .06, z0 - dz * 1.4], [al - rr, 1.235, z0 - dz], [al + .01, 1.25 + rr, z0 - dz], [cl - q, ztop - .02, z0], [cl + .02, ztop, z0], [(cl + cr) / 2, ztop - .008, z0 + .01],
           [cr - .02, ztop, z0], [cr + q, ztop - .02, z0], [br - .01, 1.18 + rr, z0 + dz], [br + rr, 1.165, z0 + dz], [br + rr, WY - .06, z0 + dz * 1.4]]
    rope(pts, rr, 5, lod=True)
    for p, sg in ((np.array(pts[0]), -1), (np.array(pts[-1]), 1)):       # round turn on the waist rope, and the loose end
        c = p + [sg * .012, .06, 0]
        rope(ring_knot(c, [0, .35, 1], .038, .02), .02, 4)
        rope([c + [sg * .02, -.02, .02], c + [sg * .05, -.09, .045], c + [sg * .028, -.21, .035 + .03 * dz / .04]], .015, 4)
# rope beckets on the crates' sides
for f, s, k, y in ((A, SA, 3, .22), (C, SC, 1, .24), (C, SC, 3, .24), (B, SB, 2, .2), (A, SA, 0, .3)):
    q = Frame(0, 0, 0, k * math.pi / 2)
    N, V = f.m @ q.d(0, 0, 1), f.m @ q.d(1, 0, 0)
    at = lambda a, b, z: f.o + V * a + np.array([0, y + b, 0]) + N * (s / 2 + z)
    rope([at(a, b, z) for a, b, z in ((-.13, .05, -.03), (-.135, .0, .01), (-.07, -.085, .022), (.07, -.09, .022), (.135, -.005, .01), (.13, .05, -.03))], .015, 4)
# sprung nails
for f, s, a, y, k in ((C, SC, .33, .50, 0), (C, SC, -.21, .06, 0), (B, SB, -.2, .47, 0), (A, SA, .3, -.42, 0), (A, SA, -.33, .5, 3), (B, SB, .31, .48, 1)):
    q = Frame(0, 0, 0, k * math.pi / 2)
    N, V = f.m @ q.d(0, 0, 1), f.m @ q.d(1, 0, 0)
    p = f.o + V * a + np.array([0, y, 0]) + N * (s / 2 - .005)
    t = R.uniform(-.02, .02)
    rope([p, p + N * .03, p + N * .045 + V * t + np.array([0, -.022, 0])], .0052, 3, kind='nail')

# ------------------------------------------------------------------ UV charts (metres), packed as rectangles
ROPE_L, ROPE_C = .5, 2 * math.pi * rr
charts, order = {}, []


def chart(key, w, h, dens):
    if key not in charts:
        charts[key] = dict(w=w, h=h, d=dens)
        order.append(key)
        return True
    return False


for i, p in enumerate(P):
    if 'sec' in p:
        s = np.array(p['sec'])
        p['arc'] = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))])
        p['ck'] = p['key'] or f'p{i}'
        p['own'] = chart(p['ck'], p['L'], p['arc'][-1], p['dens'])
        for e in p['ends']:
            chart(p['ck'] + e, p['W'], p['T'], .8 * p['dens'])
chart('rope', ROPE_L, ROPE_C, 2.)
chart('dark', .08, .08, 1)
chart('metal', .1, .08, 1)


def pack(px, pad):
    """max-rects, best short side; False when it does not fit"""
    rects = []
    for k in order:
        c = charts[k]
        rects.append((max(2, round(c['w'] * c['d'] * px)) + 2 * pad, max(2, round(c['h'] * c['d'] * px)) + 2 * pad, k))
    rects.sort(key=lambda r: -(max(r[0], r[1]) * 10 + min(r[0], r[1])))
    free, put = [(0, 0, PX, PX)], {}
    for w, h, k in rects:
        best = None
        for (x, y, W, H) in free:
            for a, b, t in ((w, h, 0), (h, w, 1)):
                if a <= W and b <= H:
                    sc = (min(W - a, H - b), max(W - a, H - b))
                    if best is None or sc < best[0]:
                        best = (sc, x, y, a, b, t)
        if best is None:
            return False
        _, x, y, a, b, t = best
        put[k] = (x + pad, y + pad, a - 2 * pad, b - 2 * pad, t)
        nf = []
        for (X, Y, W, H) in free:
            if x >= X + W or x + a <= X or y >= Y + H or y + b <= Y:
                nf.append((X, Y, W, H))
                continue
            if x > X: nf.append((X, Y, x - X, H))
            if x + a < X + W: nf.append((x + a, Y, X + W - x - a, H))
            if y > Y: nf.append((X, Y, W, y - Y))
            if y + b < Y + H: nf.append((X, y + b, W, Y + H - y - b))
        nf = sorted(set(nf), key=lambda r: -r[2] * r[3])
        out = []
        for r in nf:
            if not any(o[0] <= r[0] and o[1] <= r[1] and o[0] + o[2] >= r[0] + r[2] and o[1] + o[3] >= r[1] + r[3] for o in out):
                out.append(r)
        free = out
    return put


pad = 1.5 if PX <= 1024 else 2
pad = int(math.ceil(pad)) if PX > 1024 else 1
lo, hi = 60 * PX / 1024, 220 * PX / 1024
for _ in range(8):
    m = (lo + hi) / 2
    r = pack(m, pad)
    if r:
        lo, PUT = m, r
    else:
        hi = m
print('texels per metre', round(lo), 'charts', len(order), flush=True)


def uv(key, s, t):
    """chart coordinates 0..1 -> atlas uv (v up). A turned chart is rotated, never mirrored."""
    x, y, w, h, turn = PUT[key]
    s, t = np.asarray(s, float), np.asarray(t, float)
    if turn:
        s, t = 1 - t, s
    return np.stack([(x + s * w) / PX, (y + t * h) / PX], -1)


# ------------------------------------------------------------------ low-poly
class Mesh:
    def __init__(s):
        s.v, s.q, s.uv, s.n, s.m, s.at, s.k = [], [], [], [], [], [], 0

    def add(s, v, faces, uvs, nor=None, mat=0, at=0.):
        """faces: k x 4 (or 3) indices; uvs, nor per corner"""
        s.v.append(v)
        for f, u, n in zip(faces, uvs, nor if nor is not None else [None] * len(faces)):
            s.q.append([i + s.k for i in f]); s.uv.append(u); s.n.append(n); s.m.append(mat)
        s.k += len(v)

    def obj(s, name, custom=False):
        v = np.concatenate(s.v)
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
        me = bpy.data.meshes.new(name)
        me.from_pydata(v.tolist(), [], s.q)
        l = me.uv_layers.new(name='uv')
        l.data.foreach_set('uv', np.concatenate([np.asarray(u, float) for u in s.uv]).ravel())
        if custom:
            ns = []
            for f, n in zip(me.polygons, s.n):
                f.use_smooth = True
                ns += [tuple(f.normal)] * len(f.vertices) if n is None else [(a[0], -a[2], a[1]) for a in n]
            me.normals_split_custom_set(ns)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def low_board(M, p, off=0, lod=False):
    ck, s, a = p['ck'], p['sec'], p['arc']
    L = p['L']
    pc = dict(p, c=p['c'] + off)
    if lod:
        if len(s) == 2 or p['post']:
            seg = range(len(s) - 1) if not p['post'] else (1, 2)
        else:       # one quad as wide as the board and its gap, the dark edges folded flat
            g = .006 if p['T'] < .03 else 0
            v = place(pc, np.array([-L / 2, L / 2, L / 2, -L / 2]), np.array([-1, -1, 1, 1]) * (p['W'] / 2 + g), np.zeros(4))
            t0, t1 = (0, 1) if g else (a[1] / a[-1], a[2] / a[-1])
            M.add(v, [[0, 1, 2, 3]], [uv(ck, [0, 1, 1, 0], [t0, t0, t1, t1])])
            return
    else:
        seg = range(len(s) - 1)
    for j in seg:
        (b0, h0), (b1, h1) = s[j], s[j + 1]
        v = place(pc, np.array([-L / 2, L / 2, L / 2, -L / 2]), np.array([b0, b0, b1, b1]), np.array([h0, h0, h1, h1]))
        M.add(v, [[0, 1, 2, 3]], [uv(ck, [0, 1, 1, 0], np.array([a[j], a[j], a[j + 1], a[j + 1]]) / a[-1])])
    if lod:
        return
    for e in p['ends']:
        sg = 1 if e == '+' else -1
        w, T = p['W'] / 2, p['T']
        b = np.array([-w, w, w, -w]) * sg
        v = place(pc, np.full(4, sg * L / 2), b, np.array([-T, -T, 0, 0]))
        M.add(v, [[0, 1, 2, 3]], [uv(ck + e, [0, 1, 1, 0], [0, 0, 1, 1])])


def low_tube(M, p, n=None, cap=True):
    pts, r, n = p['tube'], p['r'], n or p['n']
    m = len(pts)
    closed = np.linalg.norm(pts[0] - pts[-1]) < 1e-6
    tan = np.gradient(pts, axis=0)
    if closed:
        tan[0] = tan[-1] = pts[1] - pts[-2]
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    ref = unit(np.cross(tan[0], [.31, .9, .2]))
    rings, nors = [], []
    for t, c in zip(tan, pts):
        ref = unit(ref - t * (ref @ t))
        bi = np.cross(t, ref)
        an = np.arange(n) * 2 * math.pi / n
        nn = np.outer(np.cos(an), ref) + np.outer(np.sin(an), bi)
        nors.append(nn); rings.append(c + nn * r)
    if closed:
        rings[-1], nors[-1] = rings[0], nors[0]
    metal = p['kind'] == 'nail'
    for i in range(m - 1):
        l = min(1., np.linalg.norm(pts[i + 1] - pts[i]) / ROPE_L * rr / r)
        s0 = (i * .37) % max(1e-3, 1 - l) if l < 1 else 0
        v = np.concatenate([rings[i], rings[i + 1]])
        f, us, ns = [], [], []
        for j in range(n):
            k = (j + 1) % n
            f.append([j, j + n, k + n, k][::-1])
            us.append(uv('metal' if metal else 'rope', np.array([s0, s0 + l, s0 + l, s0])[::-1], 1 - np.array([j, j, j + 1, j + 1])[::-1] / n))
            ns.append([nors[i][j], nors[i + 1][j], nors[i + 1][k], nors[i][k]][::-1])
        M.add(v, f, us, ns)
    if cap and not closed:
        for c, sg in ((0, -1), (-1, 1)):
            f = list(range(n)) if sg > 0 else list(range(n))[::-1]
            M.add(rings[c], [f], [uv('metal' if metal else 'rope', .5 + .1 * np.cos(np.arange(n)), .5 + .3 * np.sin(np.arange(n)))])


def low_box(M, p):
    f, e, y0, y1 = p['box']
    c = [f.p(a * e, y, b * e - (p['back'] if b > 0 else 0)) for y in (y0, y1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    fs = [[0, 1, 2, 3], [7, 6, 5, 4], [3, 2, 6, 7], [1, 0, 4, 5], [2, 1, 5, 6], [0, 3, 7, 4]]
    M.add(np.array(c), fs, [uv('dark', [.3, .7, .7, .3], [.3, .3, .7, .7])] * 6)


def spread(i):
    return np.array([(i % 7) * 3., (i // 7 % 7) * 3., (i // 49) * 3.]) + 5


low, dup, lowx, far = Mesh(), Mesh(), Mesh(), Mesh()
for i, p in enumerate(P):
    if 'sec' in p:
        low_board(low if p['own'] else dup, p)
        if p['own']:
            low_board(lowx, p, spread(i))
        if p['lod']:
            low_board(far, p, lod=True)
    elif 'tube' in p:
        low_tube(dup, p)
        if p['lodtube']:
            pts = p['tube']
            q = pts if len(pts) == 11 else pts
            if len(pts) == 11:
                q = pts[[0, 2, 3, 7, 8, 10]]
            else:
                ks = [0]
                for j in range(1, len(pts) - 1):
                    if np.linalg.norm(pts[j] - pts[ks[-1]]) > .16:
                        ks.append(j)
                q = pts[ks + [0]]
            low_tube(far, dict(p, tube=q, r=p['r'] * 1.1), 3, cap=False)
    elif 'box' in p:
        low_box(dup, p)
    elif 'quad' in p:
        far.add(np.array(p['quad']), [[0, 1, 2, 3]], [uv(p['strip'], [0, 1, 1, 0], [0, 0, 1, 1])])


# ------------------------------------------------------------------ high-poly, one board at a time
def axis(L, step, r):
    n = max(2, int((L - 2 * r) / step))
    return np.concatenate([[0, r * .3, r * .65], np.linspace(r, L - r, n + 1), [L - r * .65, L - r * .3, L]]) - L / 2


HV, HF, HU, HM, HMET, hk = [], [], [], [], [], 0


def hadd(v, f, u, mat, met):
    global hk
    HV.append(v); HF.append(f + hk); HU.append(u); HM.append(np.full(len(f), mat)); HMET.append(np.full(len(v), met, float))
    hk += len(v)


def high_board(p, off):
    rg = np.random.default_rng(p['seed'])
    L, W, T = p['L'], p['W'], p['T']
    iron = p['kind'] == 'iron'
    pc = dict(p, c=p['c'] + off)
    r = min(.0035, T * .3) if iron else min(.005, T * .28)
    mx = min(W, T) * .45
    ax, av, at = axis(L, .016, r), axis(W, .0065, r), axis(T, .008, r)
    # closed perimeter: down the left edge, across the front, down the right edge, back
    per = [(-W / 2, t - T / 2) for t in at] + [(v, 0) for v in av[1:]] + [(W / 2, t - T / 2) for t in at[::-1][1:]] + [(v, -T) for v in av[::-1][1:-1]]
    per = np.array(per)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(per, axis=0), axis=1))]) / (2 * T + W)
    na, nb = len(ax), len(per)
    a = np.repeat(ax[:, None], nb, 1); b = np.repeat(per[None, :, 0], na, 0); h = np.repeat(per[None, :, 1], na, 0)
    # worn and chipped arrises: local radius, one curve for each of the four corners
    ch = p['chips'] * (0 if iron else 1)
    rad = np.empty((na, 4))
    for c in range(4):
        base = r * (.7 + 1.1 * noise1(na, 7, rg))
        chip = np.clip(noise1(na, 5, rg) - (.80 - .05 * ch), 0, 1) * .10 * ch + np.clip(noise1(na, 2.2, rg) - .86, 0, 1) * .07 * ch
        near = np.exp(-np.minimum(ax + L / 2, L / 2 - ax) / .03) * rg.random() * .012 * ch
        rad[:, c] = np.minimum(base + chip + near, mx)
    side, topf = (b > 0).astype(int), (h > -T / 2).astype(int)
    rr_ = rad[np.arange(na)[:, None], side * 2 + topf]
    ib, ih = np.clip(b, -W / 2 + rr_, W / 2 - rr_), np.clip(h, -T + rr_, -rr_)
    ia = np.clip(a, -L / 2 + rr_, L / 2 - rr_)
    d = np.stack([a - ia, b - ib, h - ih], -1)
    ln = np.linalg.norm(d, axis=-1, keepdims=True)
    k = np.where(ln > 1e-9, np.minimum(1, rr_[..., None] / np.maximum(ln, 1e-9)), 1)
    a, b, h = ia + d[..., 0] * k[..., 0], ib + d[..., 1] * k[..., 0], ih + d[..., 2] * k[..., 0]
    front = np.clip(1 + h / (T * .5), 0, 1)
    if iron:
        h = h + front * (noise1(na, 6, rg)[:, None] - .5) * .003
    else:
        h = h + front * ((noise1(na, 14, rg)[:, None] - .5) * .004 + (noise1(nb, 6, rg)[None] - .5) * .0025 - .003 * (2 * b / W) ** 2 * rg.uniform(-.6, 1))
        for e in (-1, 1):       # splits running in from the ends
            for _ in range(2):
                if rg.random() < p['split'] and W > .08:
                    b0, ll = rg.uniform(-.38, .38) * W, rg.uniform(.08, .4) * min(1, L)
                    dist = (a * e + ll - L / 2) / ll
                    line = b0 + (noise1(na, 12, rg)[:, None] - .5) * .02
                    h = h - front * np.clip(dist, 0, 1) ** .6 * np.exp(-((b - line) / .0055) ** 2) * min(.012, T * .6)
        if p['ends']:       # ragged end
            j = (noise1(nb, 2.5, rg) - .35)[None] * .010 * ch
            fe = np.clip((np.abs(a) - L / 2 + .02) / .02, 0, 1)
            a = a - np.sign(a) * fe * np.maximum(j, 0)
    name, ax_, rects = SCANS[p['wood']]
    a0, a1, b0, b1 = rects[rg.integers(len(rects))]
    want = min(a1 - a0, L * (.42 if ax_ == 0 else .55))
    s0 = rg.uniform(a0, a1 - want)
    if L < .4:
        want = min(want, .25)
    fs, ft = rg.random() < .5, rg.random() < .5
    su = (a / L + .5) if not fs else 1 - (a / L + .5)
    tt = np.repeat(np.clip(arc, 0, 1)[None], na, 0)
    tt = tt if not ft else 1 - tt
    if p['wood'] == 'rough':
        wd = min(1, W * 1.1) * 1.
        b0 = rg.uniform(0, 1); b1 = b0 + max(.08, wd * .7)
    g, t = s0 + su * want, b0 + tt * (b1 - b0)
    UV = np.stack([g, 1 - t], -1) if ax_ == 0 else np.stack([t, 1 - g], -1)
    v = place(pc, a.ravel(), b.ravel(), h.ravel())
    i = np.arange(na - 1)[:, None] * nb + np.arange(nb)[None]
    i2 = np.arange(na - 1)[:, None] * nb + (np.arange(nb)[None] + 1) % nb
    f = np.stack([i, i + nb, i2 + nb, i2], -1).reshape(-1, 4)
    mat = MATS.index(name)
    hadd(v, f, UV.reshape(-1, 2), mat, 1. if iron else 0.)
    for e, row in ((-1, 0), (1, na - 1)):       # end caps: a fan is enough, its grain comes from the scan stretched across it
        rim = v[row * nb:(row + 1) * nb]
        m = place(pc, np.array([e * (L / 2 - .001)]), np.array([0.]), np.array([-T / 2]))
        vv = np.concatenate([rim, m])
        j = np.arange(nb)
        ff = np.stack([j, (j + 1) % nb, np.full(nb, nb), np.full(nb, nb)], -1)
        ff = ff if e < 0 else ff[:, [1, 0, 2, 3]]
        uu = np.stack([g[row, 0] + .02 * per[:, 1] / T, 1 - (b0 + (per[:, 0] / W + .5) * (b1 - b0))], -1)
        uu = np.concatenate([uu, uu.mean(0)[None]])
        hadd(vv, ff, uu, mat, 1. if iron else 0.)
    for lst, rn, hn in ((p['nails'], .0095, .006), (p['bolts'], .0095, .007)):
        for (x, y) in lst:
            if abs(x) > L / 2 - .005:
                continue
            q, pr = rn * rg.uniform(.85, 1.25), hn * rg.uniform(.6, 1.7)
            tl = rg.uniform(-.35, .35, 2) * (rg.random() < .4)
            an = np.arange(10) * 2 * math.pi / 10
            rs = [(q, -.004), (q, pr * .55), (q * .8, pr * .9), (q * .35, pr)]
            aa = np.concatenate([x + k * np.cos(an) for k, _ in rs]); bb = np.concatenate([y + k * np.sin(an) for k, _ in rs])
            hhh = np.concatenate([np.full(10, z) for _, z in rs]) + (aa - x) * tl[0] + (bb - y) * tl[1]
            vv = place(pc, aa, bb, hhh)
            j = np.arange(10); jj = (j + 1) % 10
            ff = np.concatenate([np.stack([j + 10 * k, jj + 10 * k, jj + 10 * k + 10, j + 10 * k + 10], -1) for k in range(3)] + [np.array([[30, 31, 32, 33], [30, 33, 34, 39], [34, 35, 38, 39], [35, 36, 37, 38]])])
            hadd(vv, ff, np.zeros((40, 2)), mat, 1.)


for i, p in enumerate(P):
    if 'sec' in p and p['own']:
        high_board(p, spread(i))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.render.threads_mode, sc.render.threads = 'FIXED', 2
o_low, o_dup, o_lowx = low.obj('low'), dup.obj('dup'), lowx.obj('lowx')
v = np.concatenate(HV); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
f, u, met = np.concatenate(HF), np.concatenate(HU), np.concatenate(HMET)
me = bpy.data.meshes.new('high')
me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
tri = f[:, 2] == f[:, 3]
fl = np.concatenate([f[~tri].ravel(), f[tri][:, :3].ravel()])
cnt = np.concatenate([np.full((~tri).sum(), 4), np.full(tri.sum(), 3)])
me.loops.add(len(fl)); me.polygons.add(len(cnt))
me.loops.foreach_set('vertex_index', fl)
me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(cnt)[:-1]]))
hm = np.concatenate(HM)
me.polygons.foreach_set('material_index', np.concatenate([hm[~tri], hm[tri]]))
me.update()
me.uv_layers.new(name='src').data.foreach_set('uv', u[fl].ravel())
me.attributes.new('met', 'FLOAT', 'POINT').data.foreach_set('value', met)
me.shade_smooth()
o_high = bpy.data.objects.new('high', me)
sc.collection.objects.link(o_high)
print('high faces', len(cnt), flush=True)

EM = {}
for a in MATS:
    t = ph.texture(a, '2k')
    m = bpy.data.materials.new(a); m.use_nodes = True
    N, K = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out, bs, em = N.new('ShaderNodeOutputMaterial'), N.new('ShaderNodeBsdfDiffuse'), N.new('ShaderNodeEmission')
    im = {}
    for k in ('diff', 'rough', 'nor'):
        im[k] = N.new('ShaderNodeTexImage'); im[k].image = bpy.data.images.load(t[k])
        if k != 'diff':
            im[k].image.colorspace_settings.name = 'Non-Color'
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'met'
    nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'src'
    inv = N.new('ShaderNodeMath'); inv.operation = 'MULTIPLY_ADD'
    K.new(at.outputs['Fac'], inv.inputs[0]); inv.inputs[1].default_value = -1.1; inv.inputs[2].default_value = 1.4
    K.new(inv.outputs[0], nm.inputs['Strength']); K.new(im['nor'].outputs[0], nm.inputs['Color']); K.new(nm.outputs[0], bs.inputs['Normal'])
    EM[a] = (m, out, bs, em, im, at)
    me.materials.append(m)


def route(what):
    for m, out, bs, em, im, at in EM.values():
        K = m.node_tree.links
        if what == 'normal':
            K.new(bs.outputs[0], out.inputs[0])
        else:
            K.new({'diff': im['diff'], 'rough': im['rough']}[what].outputs[0] if what != 'met' else at.outputs['Fac'], em.inputs[0])
            K.new(em.outputs[0], out.inputs[0])


bm = bpy.data.materials.new('target'); bm.use_nodes = True
tn = bm.node_tree.nodes.new('ShaderNodeTexImage')
bm.node_tree.nodes.active = tn
for o in (o_low, o_dup, o_lowx):
    o.data.materials.append(bm)


def bake(what, samples, active, high=None):
    img = bpy.data.images.new(what, BP, BP, alpha=True, float_buffer=True)
    img.generated_color = (0, 0, 0, 0)
    if what != 'diff':
        img.colorspace_settings.name = 'Non-Color'
    tn.image = img
    sc.cycles.samples = samples
    for o in bpy.data.objects:
        o.select_set(o in (active, high))
        o.hide_render = not (o in (active, high) or (high is None and o is o_dup))
    bpy.context.view_layer.objects.active = active
    kw = dict(use_selected_to_active=bool(high), margin=0, use_clear=True)
    if high:
        kw.update(cage_extrusion=.02, max_ray_distance=.06)
    bpy.ops.object.bake(type={'normal': 'NORMAL', 'ao': 'AO'}.get(what, 'EMIT'), **kw)
    a = np.empty(BP * BP * 4, np.float32); img.pixels.foreach_get(a)
    print('baked', what, flush=True)
    return a.reshape(BP, BP, 4)


sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = .6
B_ = {}
for what in ('diff', 'rough', 'met', 'normal'):
    route(what)
    B_[what] = bake(what, 6 if what != 'normal' else 12, o_lowx, o_high)
B_['ao'] = bake('ao', 48, o_low)

# ------------------------------------------------------------------ where each texel is (rasterised from the low-poly's own charts)
pos, nor, pid = np.zeros((BP, BP, 3), np.float32), np.zeros((BP, BP, 3), np.float32), np.full((BP, BP), -1)
vloc = np.zeros((BP, BP, 2), np.float32)       # along 0..1, across 0..1 of the chart


def fill(key, i, fn, n):
    x, y, w, h, turn = PUT[key]
    e = 1
    X, Y = np.meshgrid(np.arange((x - e) * SS, (x + w + e) * SS), np.arange((y - e) * SS, (y + h + e) * SS))
    X, Y = X.clip(0, BP - 1), Y.clip(0, BP - 1)
    s, t = ((X + .5) / SS - x) / w, ((Y + .5) / SS - y) / h
    if turn:
        s, t = t, 1 - s
    s, t = s.clip(0, 1), t.clip(0, 1)
    if fn:
        q, nn = fn(s, t)
        pos[Y, X] = q; nor[Y, X] = nn
    pid[Y, X] = i; vloc[Y, X, 0] = s; vloc[Y, X, 1] = t


for i, p in enumerate(P):
    if 'sec' not in p or not p['own']:
        continue
    sec, arc = np.array(p['sec']), p['arc'] / p['arc'][-1]

    def strip(s, t):
        b, h = np.interp(t, arc, sec[:, 0]), np.interp(t, arc, sec[:, 1])
        q = place(p, ((s - .5) * p['L']).ravel(), b.ravel(), h.ravel()).reshape(s.shape + (3,))
        j = np.clip(np.searchsorted(arc, t) - 1, 0, len(sec) - 2)
        dd = np.diff(sec, axis=0); dd /= np.linalg.norm(dd, axis=1)[:, None]
        return q, dd[j][..., 0:1] * p['n'] - dd[j][..., 1:2] * p['v']

    fill(p['ck'], i, strip, 0)
    for e in p['ends']:
        sg = 1 if e == '+' else -1
        fill(p['ck'] + e, i, lambda s, t: (place(p, np.full(s.size, sg * p['L'] / 2), ((s - .5) * p['W'] * sg).ravel(), ((t - 1) * p['T']).ravel()).reshape(s.shape + (3,)), np.broadcast_to(p['u'] * sg, s.shape + (3,))), 0)

fld = lambda k, d=0.: np.array([p.get(k, d) if 'sec' in p else d for p in P] + [d])
kind = np.array([{'wood': 0, 'red': 1, 'drab': 2, 'iron': 3}.get(p.get('kind'), 0) if 'sec' in p else 0 for p in P] + [0])[pid]
tone, pin = fld('tone', 1.)[pid], np.array([p['tint'] if 'sec' in p else (1, 1, 1) for p in P] + [(1, 1, 1)])[pid]


def vnoise(q, scale, seed):
    """value noise at world points"""
    g = np.random.default_rng(seed).random((32, 32, 32))
    c = (q * scale + 100).reshape(-1, 3).T
    return ndimage.map_coordinates(g, c, order=1, mode='grid-wrap').reshape(q.shape[:-1])


def fbm(q, scale, seed, o=3):
    return sum(vnoise(q, scale * 2 ** k, seed + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))


sm = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, k: a * (1 - k[..., None]) + np.asarray(b) * k[..., None]
lin = lambda h: np.array([((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3294 for c in bytes.fromhex(h)])

hit = B_['normal'][..., 3] > .4
used = pid >= 0
ao = B_['ao'][..., 0].copy()
ao[B_['ao'][..., 3] < .5] = np.nan


def dilate(a, ok):
    i = ndimage.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    return a[tuple(i)]


ao = dilate(np.nan_to_num(ao), ~np.isnan(ao))
cov = B_['diff'][..., 3] > .4
col = dilate(B_['diff'][..., :3], cov).astype(float)
rough = dilate(B_['rough'][..., 0], cov).astype(float)
met = dilate(B_['met'][..., 0], cov).clip(0, 1).astype(float)
nrm = dilate(B_['normal'][..., :3], hit) * 2 - 1

# wood: each board its own tone, a little of the sun's grey, a little brown
grey = col.mean(-1, keepdims=True)
sat = (.60 + .12 * np.sin(pid * 2.7))[..., None]
col = grey + (col - grey) * sat
lum = col.mean(-1)
# pull every board toward one weathered tone: same timber yard, same years outside
means = ndimage.mean(lum, pid, np.arange(len(P)))
means = np.append(np.nan_to_num(means, nan=.2), .2)
gain = (.135 / np.maximum(means, .02)) ** .62
gain[np.array([p.get('kind') == 'iron' if 'sec' in p else True for p in P] + [True])] = 1
warmth = np.array([1.07, 1., .87])
col = col * gain[pid][..., None] * warmth * (tone[..., None] * pin)
up = nor[..., 1]
n1, n2, n3 = fbm(pos, 5, 1), fbm(pos, 22, 5), fbm(pos, 2.1, 9)
al = np.stack([pos[..., 0] * 30, pos[..., 1] * 2.2, pos[..., 2] * 30], -1)
drip = fbm(al, 1, 21)
grain = sm(lum / (ndimage.uniform_filter(lum, 25) + 1e-4), .78, 1.18)
# weather: silver-grey where the sun and rain reach, darker wet stains running down
side = np.abs(up) < .5
col = mix(col, (col.mean(-1) * 1.02)[..., None] * np.array([1.03, 1., .93]), sm(n3, .4, .68) * .45)
stain = sm(drip, .50, .70) * side * .62 + sm(n1, .56, .70) * .5
col *= (1 - stain * .62)[..., None]
bl = sm(n1 * .6 + n2 * .4, .57, .64) * sm(n3, .5, .7)
col *= (1 - .35 * bl)[..., None]
# paint: drab on the chests, one dark red band; worn off along the grain, at the arrises and where hands and ropes rub
edge = np.zeros((BP, BP))
for i, p in enumerate(P):
    if 'sec' in p and p['own']:
        pass
t_in = vloc[..., 1]
arcs = np.array([(p['arc'][1] / p['arc'][-1]) if 'sec' in p and len(p['sec']) > 2 else 0 for p in P] + [0])[pid]
wid = np.array([p['W'] if 'sec' in p else 1 for p in P] + [1])[pid]
Ls = np.array([p['L'] if 'sec' in p else 1 for p in P] + [1])[pid]
arcL = np.array([p['arc'][-1] if 'sec' in p else 1 for p in P] + [1])[pid]
dv = np.minimum(np.abs(t_in - arcs), np.abs(1 - arcs - t_in)) * arcL
du = np.minimum(vloc[..., 0], 1 - vloc[..., 0]) * Ls
edge = np.exp(-np.minimum(dv, du) / .012)
worn = sm(n2 * .5 + n1 * .5 + edge * .22 + (grain - .5) * -.12 + sm(drip, .55, .8) * .08, .545, .64)
gr = fbm(np.stack([vloc[..., 0] * Ls * 7, t_in * arcL * 70, pid * 3.7], -1), 1, 41)      # flakes along the grain
worn = sm(worn * .55 + gr * .75 + edge * .1, .66, .73)
for k, c in ((1, lin('5a130f')), (2, lin('45442f'))):
    m = kind == k
    pc = c * (.72 + .55 * grain[..., None]) * (.8 + .45 * n3[..., None]) * (.6 + .4 * tone[..., None])
    pc = mix(pc, np.array(lin('7d6f52' if k == 2 else '8a5a48')), sm(n1, .5, .75) * .22)
    w = worn * (1. if k == 2 else .9) * (np.abs(nor @ np.ones(3)) >= 0)
    col = np.where(m[..., None], mix(pc, col * .62, w), col)
    rough = np.where(m, rough * .55 + .36 + .1 * w, rough)
# end grain drinks the dirt
endf = np.zeros((BP, BP), bool)
for i, p in enumerate(P):
    if 'sec' in p and p['own']:
        for e in p['ends']:
            x, y, w, h, _ = PUT[p['ck'] + e]
            endf[(y - 1) * SS:(y + h + 1) * SS, (x - 1) * SS:(x + w + 1) * SS] = True
col = np.where(endf[..., None], col * .62, col)
# pale fresh wood where an arris has chipped or a rope or a boot has scuffed it
scuff = sm(edge * .5 + n2 * .55, .72, .86) * (kind != 3) * (met < .3)
col = mix(col, np.array(lin('b0926a')) * (.7 + .6 * grain[..., None]), scuff * .42)
fr = np.array([p.get('fresh', 0) if 'sec' in p else 0 for p in P] + [0])[pid] * sm(vloc[..., 0], .62, .9)
col = mix(col, np.array(lin('b08a58')) * (.5 + .7 * grain[..., None]), fr * .7)
sc2 = sm(fbm(np.stack([pos[..., 0] * 3, pos[..., 1] * 45, pos[..., 2] * 3], -1), 1, 33), .69, .76) * sm(n3, .45, .6) * side * (kind != 3)
col = mix(col, np.array(lin('a89070')), sc2 * .1)
# iron
iron = np.maximum(met, 0)
rust = sm(n2 * .6 + n1 * .4, .44, .6)
icol = mix(np.broadcast_to(np.array([.085, .08, .075]), col.shape), np.array(lin('6a3a20')) * (.6 + .8 * n2[..., None]), rust * .75)
bare = sm(edge * .5 + n2 * .6, .66, .85) * (1 - rust * .7) * (kind == 3)
icol = mix(icol, np.array([.33, .31, .29]), bare * .6)
# rust weeping from nails and straps
npos = np.array([n[0] for n in NAILS]); nst = np.array([n[2] for n in NAILS])
sq = np.array([1, .16, 1])
flat = (pos + [0, .05, 0]).reshape(-1, 3) * sq
okp = used.ravel()
d, j = cKDTree(npos * sq).query(flat[okp], k=3, distance_upper_bound=.05, workers=2)
streak = np.zeros(BP * BP)
j2 = np.minimum(j, len(npos) - 1)
q3 = pos.reshape(-1, 3)[okp][:, None] - npos[j2]
hz = np.hypot(q3[..., 0], q3[..., 2])
dn = -q3[..., 1]
ln_ = .10 + .16 * nst[j2]
s_ = np.exp(-(hz / .011) ** 2) * np.where(dn > -.006, np.clip(1 - dn / ln_, 0, 1), 0) * nst[j2] * np.isfinite(d)
halo = np.exp(-((np.linalg.norm(q3, axis=-1)) / .019) ** 2) * np.isfinite(d) * .8
streak[okp] = np.maximum(s_, halo).max(1)
streak = streak.reshape(BP, BP) * (.5 + n2)
col = mix(col, col * np.array([.42, .27, .19]), np.clip(streak, 0, 1) * .85)
col = mix(col, icol, sm(iron, .25, .7))
rough = np.where(iron > .4, .52 + .35 * rust - .15 * bare, rough * .6 + .38)
metal = sm(iron, .3, .7) * (.85 - .65 * rust)
# dust on whatever faces the sky, mud and splash at the foot, soot in the crevices
dust = sm(up, .5, .95) * (.22 + .5 * sm(n1, .35, .7)) * (.5 + .5 * ao)
foot = np.exp(-np.maximum(pos[..., 1], 0) / .13) * (.45 + .7 * n2) * .8 + np.exp(-np.maximum(pos[..., 1], 0) / .3) * sm(n2, .55, .7) * .35
col = mix(col, np.array(lin('8a7658')) * (.8 + .35 * n2[..., None]), np.clip(dust, 0, .62))
col = mix(col, np.array(lin('5f4e38')) * (.7 + .5 * n2[..., None]), np.clip(foot, 0, .85))
rough = np.clip(rough + dust * .2 + foot * .2, .3, .97)
metal *= 1 - np.clip(dust + foot, 0, .9)
aoc = np.clip(ao, 0, 1)
col *= (.38 + .62 * np.clip(aoc * 1.35, 0, 1))[..., None]
miss = used & ~cov & (pid >= 0)
col = np.where(miss[..., None], col * .35, col)
orm = np.stack([aoc, rough, metal], -1)

# rope: three strands laid together, drawn straight into its chart; dark tile for the inside; bare rusty wire for the sprung nails
x, y, w, h, turn = PUT['rope']
X, Y = np.meshgrid(np.arange((x - 1) * SS, (x + w + 1) * SS), np.arange((y - 1) * SS, (y + h + 1) * SS))
s, t = ((X + .5) / SS - x) / w, ((Y + .5) / SS - y) / h
if turn:
    s, t = t, 1 - s


def ropeh(s, t):
    ph_ = 3 * t + 4 * 3 / 3 * s * 2
    return np.abs(np.sin(math.pi * ph_)) ** .55 + .08 * np.sin(2 * math.pi * (ph_ * 5 - s * 60))


hgt = ropeh(s, t) * .0075
e = 1e-3
gs, gt = (ropeh(s + e, t) - ropeh(s - e, t)) / (2 * e) * .0055 / ROPE_L, (ropeh(s, t + e) - ropeh(s, t - e)) / (2 * e) * .0055 / ROPE_C
gs, gt = np.clip(gs, -1.4, 1.4), np.clip(gt, -1.4, 1.4)
nn = np.stack([-gs, -gt, np.ones_like(gs)], -1)
if turn:       # chart turned: along runs up the picture, across runs to the left
    nn = np.stack([gt, -gs, np.ones_like(gs)], -1)
nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
rn = np.random.default_rng(3)
fz = ndimage.zoom(rn.random((9, 40)), (s.shape[0] / 9, s.shape[1] / 40), order=1)[:s.shape[0], :s.shape[1]]
rc = lin('6f5f45') * (.28 + .75 * (hgt / .0075).clip(0, 1.1))[..., None] * (.5 + .8 * fz)[..., None]
col[Y, X] = rc; nrm[Y, X] = nn
orm[Y, X] = np.stack([.55 + .45 * (hgt / .0075).clip(0, 1), np.full_like(s, .93), np.zeros_like(s)], -1)


def tile(k, c, o, var=0.):
    x, y, w, h, _ = PUT[k]
    sl = (slice((y - 1) * SS, (y + h + 1) * SS), slice((x - 1) * SS, (x + w + 1) * SS))
    z = rn.random(col[sl].shape[:2])[..., None]
    col[sl] = np.array(c) * (1 + var * (z - .5)); orm[sl] = o; nrm[sl] = (0, 0, 1)


tile('dark', [.0035, .0028, .002], (.12, 1., 0))
tile('metal', [.16, .10, .065], (1, .6, .5), .8)
for k in ('rope', 'dark', 'metal'):
    x, y, w, h, _ = PUT[k]
    used[(y - 1) * SS:(y + h + 1) * SS, (x - 1) * SS:(x + w + 1) * SS] = True

# ------------------------------------------------------------------ down to size, pad, save, export
def down(a):
    a = np.stack([dilate(a[..., i], used) for i in range(a.shape[-1])], -1)
    return a.reshape(PX, SS, PX, SS, -1).mean((1, 3))


srgb = lambda c: np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, 1) ** (1 / 2.4) - .055)
cc, oo, nn = srgb(down(col).clip(0, 1)), down(orm), down(nrm)
nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9
T = {}
for k, a in (('col', cc), ('orm', oo), ('nor', nn * .5 + .5)):
    T[k] = f'{OUT}/{ID}_{k}.png'
    Image.fromarray((a[::-1].clip(0, 1) * 255 + .5).astype(np.uint8)).save(T[k])

bpy.ops.wm.read_factory_settings(use_empty=True)
m = bpy.data.materials.new(ID); m.use_nodes = True
m.use_backface_culling = True
N, K = m.node_tree.nodes, m.node_tree.links
b = N['Principled BSDF']
tx = {}
for k in T:
    tx[k] = N.new('ShaderNodeTexImage'); tx[k].image = bpy.data.images.load(T[k])
    if k != 'col':
        tx[k].image.colorspace_settings.name = 'Non-Color'
K.new(tx['col'].outputs[0], b.inputs['Base Color'])
sp = N.new('ShaderNodeSeparateColor'); K.new(tx['orm'].outputs[0], sp.inputs[0])
K.new(sp.outputs[1], b.inputs['Roughness']); K.new(sp.outputs[2], b.inputs['Metallic'])
nm = N.new('ShaderNodeNormalMap'); K.new(tx['nor'].outputs[0], nm.inputs['Color']); K.new(nm.outputs[0], b.inputs['Normal'])
g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
gn = N.new('ShaderNodeGroup'); gn.node_tree = g; K.new(sp.outputs[0], gn.inputs['Occlusion'])
full = Mesh()
for q in (low, dup):
    full.v += q.v; full.q += [[i + full.k for i in f] for f in q.q]; full.uv += q.uv; full.n += q.n; full.k += q.k
for M, name in ((full, ID), (far, ID + '_lod')):
    o = M.obj(name, custom=True)
    o.data.materials.append(m)
    o.data.calc_loop_triangles()
    vv = np.concatenate(M.v)
    print(name, 'boards', sum('sec' in p for p in P), 'tris', len(o.data.loop_triangles), 'min', vv.min(0).round(3), 'max', vv.max(0).round(3), flush=True)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/{ID}_src.glb', export_format='GLB', export_yup=True, export_image_format='AUTO', export_tangents=False)
if '--nopack' not in sys.argv:
    G = '/tmp/gt/node_modules/.bin/gltf-transform'
    a, b_ = f'{OUT}/{ID}_a.glb', f'{OUT}/{ID}_b.glb'
    for c in ([G, 'webp', f'{OUT}/{ID}_src.glb', a, '--slots', '{baseColor*,occlusion*,metallic*}', '--quality', '88'],
              [G, 'webp', a, b_, '--slots', 'normalTexture', '--near-lossless', 'true', '--quality', '60']):
        subprocess.run(c, check=True, stdout=subprocess.DEVNULL)
    # meshopt without quantised positions, so both root nodes keep identity transforms
    js = f'{OUT}/pack.mjs'
    open(js, 'w').write('''import { createRequire } from 'module'; const q = createRequire('/tmp/gt/node_modules/x.js');
const { NodeIO } = q('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshoptCompression } = q('@gltf-transform/extensions'), F = q('@gltf-transform/functions'), M = q('meshoptimizer');
await M.MeshoptEncoder.ready; await M.MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': M.MeshoptEncoder, 'meshopt.decoder': M.MeshoptDecoder });
const d = await io.read(process.argv[2]);
await d.transform(F.reorder({ encoder: M.MeshoptEncoder }), F.quantize({ pattern: /^(NORMAL|TEXCOORD_0)$/, quantizeNormal: 10, quantizeTexcoord: 14 }));
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(process.argv[3], d);''')
    subprocess.run(['node', js, b_, f'{OUT}/{ID}.glb'], check=True)
    print('packed KB', os.path.getsize(f'{OUT}/{ID}.glb') // 1024)
