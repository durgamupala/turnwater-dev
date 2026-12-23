"""Open two-seat touring car of about 1910 (era5_motorcar), an invented make: near + far version, two atlases and clear glass.

  python motorcar_real.py OUTDIR [T]     T = working texture size (2048, delivered at half);  --geo: shape only;  --keepao: reuse the AO bake

Shape tools, charts and packing come from deadstill/ds_car.py (loft, grid, lathe, tube, Cv). Model space here: x = left of the car,
y up, z forward, with z equal to the game's x; the file is written in the game's frame (x forward, car's middle at z -0.80).
Wheel centres and radius, steering centre, driver's eye, node names and extras are those of the file it replaces."""
import io, json, math, os, struct, subprocess, sys
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator as PI
from scipy.ndimage import distance_transform_edt, gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../deadstill'))
import ds_car as D
from ds_car import A, unit, ss, Geo, loft, grid, tube, lathe, ring, box, rect, ngon, rx, ry, rz, R180, MX, nz, nq, sm
import bpy
import polyhaven as ph
OUT, T, ID = D.OUT, D.T, 'era5_motorcar'; OLD = os.environ.get('OLD', '/tmp/cur/era5_motorcar.glb')
no = None
R, YC, ZF, ZR, XF, XR = .4216, .4196, 2.4998, .4922, .6685, .6394        # wheels, as in the old file
ATLAS = {'body': 0}                                                     # material -> atlas; everything else goes to atlas 1
for k in ('coach', 'black', 'mahog', 'cloth', 'trim', 'floor'): ATLAS[k] = 0

# The parts are drawn on a 2.0 m wheelbase and then set out on the real one: long panels stretch, everything round keeps its shape and only
# moves. Painters go on seeing the drawn position (Geo.q), so louvres, bolts and doors stay where they were drawn on their panel.
AX = .5424; ZA, ZB = [-9, 1.05, 1.58, 1.98, 2.72, 9], [-9, 1.05, 1.66, 2.08, 3.02, 9.30]
body_z = lambda z: np.interp(z, ZA, ZB)
rail_z = lambda z: np.interp(z, [-9, 1.0, 2.30, 9], [-9, 1.0, 2.30 + AX, 9 + AX])
board_z = lambda z: np.interp(z, [-9, .945, 1.815, 9], [-9, .945, 1.815 + AX, 9 + AX])
LONG = ('tub', 'roll', 'scut', 'bside', 'btop', 'strap', 'hrod', 'floor', 'shaft', 'manif', 'sump')
MOVE = dict(fx=0, wing1=AX, wingu1=AX, wbead1=AX, stay1=AX, spring0=AX, axlef=AX, king=AX, sarm=AX, tie=AX, crossf=AX, spare=.06, sprim=.06, spst=.06, sprest=.06, quad=0, tool=.30, tlatch=.30, tstrap=.30, gen=0, lev=0, knob=0, gate=0, gshaft=0, horn=0, bulb=0, col=0, crank=0, plate=0, drag=0, muff=.10, tail=0)
def setout(parts):
    for nm, (g, piv) in parts.items():
        d = AX if 'wheel_front' in nm else None; g.q = [np.array(p) for p in g.p]; groups = {}
        for i, c in enumerate(g.c): groups.setdefault(c.rstrip('#'), []).append(i)
        for c, ii in groups.items():
            f = rail_z if c.startswith('rail') and not c.startswith('railx') else board_z if c.startswith(('board', 'val')) else body_z if c == '_glass' or c.startswith(LONG) else None; m = max((k for k in MOVE if c.startswith(k)), key=len, default=None)
            if c.startswith('spring1'): m, f = None, (lambda z: z)
            if d is not None: f = lambda z: z + d
            elif c.startswith('brk'): z0 = np.mean([g.p[i][:, 2].mean() for i in ii]); f = lambda z, k=board_z(z0) - z0: z + k
            elif f is None and m is not None: f = lambda z, k=MOVE[m]: z + k
            zc = {}
            if f is None:
                Z = A([g.p[i][:, 2].mean() for i in ii]); o = np.argsort(Z); cut = np.r_[0, np.where(np.diff(Z[o]) > .09)[0] + 1, len(o)]
                for a, b in zip(cut, cut[1:]): m_ = float((Z[o[a:b]].min() + Z[o[a:b]].max()) / 2); zc.update({ii[t]: m_ for t in o[a:b]})
            for i in ii:
                if f is None:           # a small rigid part goes with the place it is fixed to
                    z0 = zc[i]; k = body_z(z0) - z0; g.p[i] = g.p[i] + A([0, 0, k]); continue
                z = g.p[i][:, 2]; e = 1e-3; sl = (f(z + e) - f(z - e)) / (2 * e); n = g.n[i] / np.stack([np.ones(3), np.ones(3), sl], 1); g.p[i] = np.c_[g.p[i][:, :2], f(z)]; g.n[i] = n / np.linalg.norm(n, axis=1, keepdims=True)
        if d is not None: parts[nm] = (g, (piv[0], piv[1], piv[2] + d))
        elif 'bonnet' in nm: parts[nm] = (g, (piv[0], piv[1], float(body_z(piv[2]))))
    return parts
def sheet(name, P, mat, out, **k):
    """grid that faces away from the point (or along the direction function) `out`"""
    P = A(P, float); n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); d = out(P) if callable(out) else P - A(out)
    fl = bool((n * d).sum() < 0); g = grid(name, P, mat, flip=fl, **k); c = D.CH[name]
    if 'lu' not in c: c['lu'] = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]; c['lw'] = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]; c['fl'] = fl
    return g
def inside(g):
    """turn a part inside out (bowls seen from within)"""
    g.p = [q[::-1] for q in g.p]; g.n = [-q[::-1] for q in g.n]; g.uv = [q[::-1] for q in g.uv]; return g
def torus(name, c, ax, R_, r, n, m, mat, rep=2, lod=(), **k):
    ax = unit(ax); X = unit(np.cross(ax, (0, 1, 0) if abs(ax[1]) < .9 else (1, 0, 0))); Y = np.cross(ax, X); S = []
    for i in range(n + 1): a = 2 * math.pi * i / n; o = X * math.cos(a) + Y * math.sin(a); S.append(ngon(A(c) + o * R_, o, ax, r, m))
    return loft(name, S, mat, rep=rep, closed=True, smooth=True, lod=lod, **k)
def strap(name, P, N, w, t, mat='leather', wd=None, **k):
    """flat band through points P lying on a surface with normals N"""
    S = []
    for i, (p, q) in enumerate(zip(P, N)): d = unit(A(P[min(i + 1, len(P) - 1)]) - A(P[max(i - 1, 0)])); q = unit(q); s = np.cross(d, q) if wd is None else A(wd, float); S.append(rect(A(p) + q * t / 2, s, q, w, t))
    return loft(name, S, mat, **k)

# ---------------------------------------------------------------- body lines
HW = PI([-.5, .3, .8, 1.2, 1.58, 1.72, 1.98, 2.72], [.50, .53, .537, .528, .497, .455, .352, .285])
TOPY = PI([1.58, 1.70, 1.84, 1.98, 2.72], [1.292, 1.284, 1.262, 1.243, 1.2246])       # crown of scuttle and bonnet
SHY = PI([1.58, 1.98, 2.72], [1.135, 1.095, 1.085])                                    # where the side turns into the top
def section(z, k=0., n=6, y0=None):
    """one side of the bonnet/scuttle outline from the bottom up to the middle line, k = grown outwards"""
    w, t, s = float(HW(z)) + k, float(TOPY(z)) + k, float(SHY(z)); y0 = (.655 if z > 1.9 else .61) if y0 is None else y0; tb = np.interp(z, [1.58, 1.98], [.045, .030])
    P = [(w - tb * max(0, (.95 - y) / .34) ** 1.8, y) for y in (y0 + (s - y0) * q for q in (0, .28, .60, 1))]
    return P + [(w * math.cos(a) ** .62, s + (t - s) * math.sin(a) ** .95) for a in np.linspace(0, math.pi / 2, n + 1)[1:]]
def outline(z, k=0., n=6, y0=None): P = section(z, k, n, y0); return [(x, y, z) for x, y in P] + [(-x, y, z) for x, y in P[::-1][1:]]

_pl = A([(1.58, .497), (1.40, .516), (1.20, .528), (1.0, .535), (.80, .537), (.62, .533), (.46, .518), (.34, .484), (.255, .425), (.20, .335), (.17, .225), (.157, .11), (.153, 0)])
_pl = np.vstack([_pl, (_pl * [1, -1])[::-1][1:]]); _cl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_pl, axis=0), axis=1))]; LEN = _cl[-1]; PZ, PX = PI(_cl, _pl[:, 0]), PI(_cl, _pl[:, 1])
sy = lambda s: np.minimum(s, LEN - s)                                                # distance back along the body from the scuttle, either side
RIM = PI([0, .10, .18, .55, .70, .82, .98, 1.08, 1.19, 1.28, LEN / 2 - .05, LEN / 2], [1.152, 1.112, 1.096, 1.090, 1.098, 1.170, 1.196, 1.212, 1.345, 1.388, 1.400, 1.400])
LEAN = PI([0, .7, 1.0, 1.25, LEN / 2], [0, .004, .025, .065, .095]); LOW = PI([0, 1.05, 1.22, 1.40, LEN / 2], [.61, .61, .615, .78, .88])
def tub(s, q, inset=0.):
    """point on the body shell: s along the plan line, q 0 bottom .. 1 rim"""
    z, x = float(PZ(s)), float(PX(s)); e = 1e-3; t = unit((float(PX(s + e) - PX(s - e)), 0, float(PZ(s + e) - PZ(s - e)))); n = A([t[2], 0, -t[0]]); n = n if n @ A([x, 0, z - .9]) > 0 else -n
    h = float(sy(s)); y = float(LOW(h)) + (float(RIM(h)) - float(LOW(h))) * q; o = -.045 * max(0, (.95 - y) / .34) ** 1.8 + float(LEAN(h)) * max(0, (y - .93) / .42) ** 1.25 - .010 * max(0, (y - 1.0) / .1) ** 2 * (h < .7)
    return A([x, y, z]) + n * (o - inset), n
SN = np.r_[0, .10, .20, .33, .47, .61, .74, .84, .98, 1.08, 1.14, 1.20, 1.28, 1.40, LEN / 2 - .12]; SN = np.r_[SN, LEN / 2, (LEN - SN)[::-1]]

# ---------------------------------------------------------------- wheels
HUB = [(-.0581, .034), (-.058, .092), (-.030, .092), (-.028, .102), (.029, .102), (.034, .100), (.036, .066), (.060, .054), (.064, .046), (.066, .049), (.078, .049), (.080, .040), (.094, .038), (.098, .028)]
def wheel(rear):
    """at the origin, axle along x, outer face +x: varnished felloe and twelve spokes, steel rim, round-topped pneumatic tyre"""
    g = Geo(); t = 'r' if rear else 'f'; far = D.FAR; w = .051; n = 10 if far else 40
    prof = [(-w * .60, R - .090), (-w * .96, R - .070), (-w * 1.0, R - .040), (-w * .76, R - .012), (-w * .32, R - .0008), (w * .32, R - .0008), (w * .76, R - .012), (w * 1.0, R - .040), (w * .96, R - .070), (w * .60, R - .090)]
    if far: g.add(ring('tyre' + t, [prof[i] for i in (1, 3, 6, 8)], n, 'rubber', skip=(3,)))
    else: g.add(ring('tyre' + t, prof, n, 'rubber', skip=(9,), crease=60, wob=0))
    g.add(Geo() if far else ring('rim' + t, [(-.030, R - .104), (-.041, R - .102), (-.046, R - .092), (-.047, R - .078), (.047, R - .078), (.046, R - .092), (.041, R - .102), (.030, R - .104)], n, 'rimsteel', skip=(3,), crease=30, den=.8))
    g.add(ring('fel' + t, [(-.036, R - .140), (-.036, R - .070), (.036, R - .070), (.036, R - .140)] if far else [(-.019, R - .142), (-.026, R - .135), (-.026, R - .096), (.026, R - .096), (.026, R - .135), (.019, R - .142)], n, 'oak', skip=(1, 3) if far else (2,), crease=40, rep=1))
    ns = 12; r1 = R - .138
    for i in range(ns):
        a = 2 * math.pi * (i + .5) / ns; d = A([0, math.cos(a), math.sin(a)]); q = A([0, -math.sin(a), math.cos(a)])
        def sec(r, wx, wq, m):
            if m == 4: return rect(d * r, (1, 0, 0), q, wx, wq)
            return ngon(d * r, A([1., 0, 0]) * wx / wq, q, wq / 2, m, math.pi / m) if 0 else [d * r + A([1., 0, 0]) * wx / 2 * math.cos(b) + q * wq / 2 * math.sin(b) for b in (np.arange(m) + .5) * 2 * math.pi / m]
        S = [sec(.095, .046, .052, 4), sec(r1, .036, .034, 4)] if far else [sec(.093, .046, .050, 6), sec(.135, .044, .040, 6), sec(.20, .040, .032, 6), sec(r1 - .030, .037, .030, 6), sec(r1 + .001, .042, .050, 6)]
        g.add(loft(f'spoke{t}{i % 6}', S, 'oak', crease=70, skip=(0, 2) if far else ()), uniq=None if i < 6 else False)
    g.add(lathe('hub' + t, (0, 0, 0), (1, 0, 0), HUB, 18, 'hubm', caps='1', lod=([4, 13], 3), crease=45))
    if not far:
        for i in range(12): a = 2 * math.pi * (i + .5) / 12; g.add(lathe(f'hbolt{t}{i % 3}', (.033, .083 * math.cos(a), .083 * math.sin(a)), (1, 0, 0), [(0, .0100), (.0085, .0100), (.0095, .0052), (.016, .0045)], 6, 'iron', caps='1', crease=30), uniq=None if i < 3 else False)
        v = A([0, math.cos(.26), math.sin(.26)]); g.add(tube('valve' + t, [v * (R - .138), v * (R - .160), v * (R - .1605), v * (R - .185), v * (R - .1855), v * (R - .200)], [.0065, .0065, .0050, .0050, .0072, .0060], 7, 'brass', caps='1'))
        if rear: g.add(lathe('drum', (-.052, 0, 0), (-1, 0, 0), [(0, .05), (.001, .145), (.004, .152), (.038, .152), (.042, .140), (.042, .05)], 18, 'iron', crease=35, den=.8))
        else: g.add(lathe('fhub', (-.055, 0, 0), (-1, 0, 0), [(0, .02), (.001, .060), (.018, .058), (.022, .034), (.030, .034)], 10, 'iron', caps='1'))
    return g

# ---------------------------------------------------------------- lamps
def headlamp(s, nm):
    g = Geo(); f = D.FAR; n = 20; u = s > 0; B = [(-.105, .030), (-.098, .050), (-.075, .072), (-.045, .086), (.020, .090), (.024, .103), (.030, .106), (.050, .106), (.056, .100), (.054, .093)]
    if f: g.add(lathe('lamp', (0, 0, 0), (0, 0, 1), B, n, 'lampk', caps='0', crease=40, lod=([0, 3, 7], 3)), uniq=u)
    else: g.add(lathe('lamp', (0, 0, 0), (0, 0, 1), B[:5], n, 'lampk', caps='0', crease=40), uniq=u); g.add(lathe('lampr', (0, 0, 0), (0, 0, 1), B[4:], n, 'brass', crease=40), uniq=u)
    g.add(inside(lathe('mirror', (0, 0, 0), (0, 0, 1), [(-.058, .006), (-.056, .022), (-.042, .050), (-.018, .072), (.022, .088), (.054, .093)], n, 'mirror', caps='0', crease=60)), uniq=u) if not f else g.add(lathe('mirror', (0, 0, 0), (0, 0, 1), [(.030, .093), (.031, .092)], n, 'mirror', caps='1', skip=range(n), lod=(1, 3)), uniq=u)
    if f: return g
    g.add(tube('burner', [(0, -.070, -.012), (0, -.012, -.012)], .006, 5, 'brass', caps='1'), uniq=u); g.add(tube('burnt', [(-.016, .006, -.012), (0, -.012, -.012), (.016, .006, -.012)], .0045, 4, 'brass', caps='01'), uniq=u)
    g.add(lathe('chim', (0, .078, -.012), (0, 1, 0), [(0, .046), (.024, .044), (.027, .053), (.040, .054), (.052, .036), (.056, .040), (.066, .024), (.070, .008)], 12, 'brass', caps='1', crease=40), uniq=u)
    g.add(tube('handle', [(-.030, .135, -.055), (-.034, .172, -.030), (0, .186, -.012), (.034, .172, .006), (.030, .135, .030)], .0045, 5, 'brass'), uniq=u)
    g.add(tube('fork', [(-.116, .015, 0), (-.116, -.040, 0), (-.085, -.100, 0), (0, -.128, 0), (.085, -.100, 0), (.116, -.040, 0), (.116, .015, 0)], .0115, 8, 'black', caps='01'), uniq=u)
    for q in (-1, 1): g.add(lathe('fnut', (q * .100, 0, 0), (q, 0, 0), [(0, .014), (.020, .014), (.022, .018), (.034, .016)], 8, 'brass', caps='1'), uniq=u and q > 0)
    g.add(lathe('hinge', (.100, -.02, .040), (0, 1, 0), [(0, .008), (.04, .008)], 6, 'brass', caps='01'), uniq=u)
    return g
def glassdisc(o, d, r, bow, n=20):
    g = Geo(); o, d = A(o), unit(d); X = unit(np.cross(d, (0, 1, 0))); Y = np.cross(d, X); P = [ngon(o, X, Y, r, n), ngon(o + d * bow * .75, X, Y, r * .5, n)]; c = o + d * bow
    def nn(p): v = p - o; v = v - d * (v @ d); return unit(d + v / r * (2 * bow / r))
    for i in range(n):
        j = (i + 1) % n; a, b, c1, c2 = P[0][i], P[0][j], P[1][j], P[1][i]
        for t in ((a, b, c1), (a, c1, c2), (c2, c1, c)):
            t = t if np.cross(t[1] - t[0], t[2] - t[0]) @ d > 0 else t[::-1]; g.tri(t, [(.97 + .022 * float((p - o) @ X) / r, .5 + .09 * float((p - o) @ Y) / r) for p in t], '_glass', [nn(p) for p in t])
    return g
def sidelamp(s, nm):
    """small oil lamp: square-shouldered body, bull's-eye in front, chimney, wick knob"""
    g = Geo(); u = s > 0; f = D.FAR; h = lambda y, k: [(-k, y, -k), (k, y, -k), (k, y, k), (-k, y, k)]
    g.add(loft('slbody', [h(-.060, .040), h(-.055, .046), h(.050, .046), h(.056, .038), h(.074, .026)], 'brass', caps='0', crease=30, lod=([0, 4], 1)), uniq=u)
    if f: return g
    g.add(lathe('slrim', (0, -.002, .044), (0, 0, 1), [(0, .042), (.012, .042), (.015, .036), (.010, .033), (-.0, .030)], 14, 'brass', crease=35), uniq=u); g.add(lathe('sleye', (0, -.002, .047), (0, 0, 1), [(.0, .032), (.001, .0315)], 14, 'mirror', caps='1', skip=range(14)), uniq=u)
    g.add(lathe('slch', (0, .072, 0), (0, 1, 0), [(0, .026), (.018, .024), (.020, .033), (.030, .034), (.038, .022), (.042, .026), (.050, .014)], 10, 'brass', caps='1', crease=40), uniq=u)
    g.add(lathe('slfont', (0, -.060, 0), (0, -1, 0), [(0, .034), (.020, .036), (.026, .028), (.030, .010)], 12, 'brass', caps='1', crease=40), uniq=u); g.add(tube('slknob', [(s * .046, -.045, 0), (s * .066, -.045, 0)], .007, 6, 'brass', caps='1'), uniq=u)
    return g

# ---------------------------------------------------------------- the car
def build():
    """-> parts: name -> (Geo, pivot). Everything is made in place."""
    D.RJ = np.random.default_rng(5); L = D.FAR; G, GL = Geo(), Geo(); parts = {}
    # ---- chassis
    for s, nm in ((1, 'l'), (-1, 'r')):
        zz = [(-.44, .585, .05), (-.36, .585, .075), (1.0, .570, .085), (2.30, .570, .085), (2.52, .574, .082), (2.62, .572, .074), (2.71, .566, .066), (2.79, .555, .060), (2.855, .537, .054), (2.905, .515, .049), (2.940, .493, .045), (2.962, .472, .042)]
        G.add(loft('rail' + nm, [rect((s * np.interp(z, [2.0, 2.3], [.36, .345]), y, z), (1, 0, 0), (0, 1, 0), .048, h) for z, y, h in zz], 'black', caps='01', crease=35, den=.6, lod=([0, 4, 11], 1)))
        if not L:
            for q, (zc, yc, half, ye) in ((1, (ZR, .470, .50, .535)),):
                f = lambda t: yc + (ye - yc) * t * t; n2 = f'spring{q}{nm}'; x = s * (.345 if q == 0 else .425)
                G.add(loft(n2, [rect((x, f(t), zc + t * half), (1, 0, 0), (0, 1, 0), .052, .013) for t in np.linspace(-1, 1, 7)], 'iron', caps='01'))
                G.add(loft(n2 + 'p', [rect((x, f(t) - .006 - d / 2, zc + t * half), (1, 0, 0), (0, 1, 0), .050, d) for t, d in ((-.80, .010), (-.4, .032), (0, .050), (.4, .032), (.80, .010))], 'iron', caps='01'))
                for e in (-1, 1): G.add(tube(n2 + f'e{e}', [(x - .032, ye + .004, zc + e * half), (x + .032, ye + .004, zc + e * half)], .013, 6, 'iron', caps='01'))
                for e in (-1, 1): G.add(box(n2 + 'u', (x - .030, yc - .075, zc + e * .035 - .008), (x + .030, yc + .012, zc + e * .035 + .008), 1, 'iron', caps='1'), uniq=None if e > 0 else False)
                if q: G.add(loft(n2 + 'h', [rect((x, .54, zc - half), (1, 0, 0), (0, 0, 1), .03, .03), rect((s * .375, .575, zc - half + .01), (1, 0, 0), (0, 0, 1), .05, .035)], 'iron')); G.add(loft(n2 + 'k', [rect((x, .54, zc + half), (1, 0, 0), (0, 0, 1), .03, .03), rect((s * .375, .575, zc + half - .01), (1, 0, 0), (0, 0, 1), .05, .035)], 'iron'))
    AZ = ZF + AX           # front axle, in finished positions (names in fx.. are not moved again)
    ibeam = lambda x, y, h, w=.054, t=.011: [(x, y + a, AZ + b) for a, b in ((-h / 2, -w / 2), (-h / 2, w / 2), (-h / 2 + t, w / 2), (-h / 2 + t * 1.6, w / 8), (h / 2 - t * 1.6, w / 8), (h / 2 - t, w / 2), (h / 2, w / 2), (h / 2, -w / 2))]
    G.add(loft('fxaxle', [ibeam(x, y, h) for x, y, h in [(q, .352 + .068 * max(0, (abs(q) - .40) / .15) ** 1.35 - .012 * (1 - (q / .40) ** 2) * (abs(q) < .4), .058 + .012 * (abs(q) > .5)) for q in (-.550, -.52, -.48, -.44, -.40, -.31, -.16, 0, .16, .31, .40, .44, .48, .52, .550)]], 'axlepaint', caps='', crease=20, lod=([0, 4, 10, 14], [0, 1, 6, 8]), den=.9))
    if not L:
        Lf = [1., .84, .68, .52, .37, .22]; hs = .470; fy = lambda t: .443 + .040 * t * t
        for s in (1, -1):
            u_ = None if s > 0 else False; x = s * .345
            for i, e in enumerate(Lf):       # six separate leaves, each one shorter
                G.add(loft(f'fxleaf{i}', [rect((x, fy(t) - i * .0098 - .0025 * i * abs(t) ** 3, AZ + t * hs), (1, 0, 0), (0, 1, 0), .050 - .010 * (abs(abs(t) - e) < 1e-6), .0082) for t in np.linspace(-e, e, 9)], 'leafs', caps='01'), uniq=u_)
            for e in (-1, 1): G.add(tube('fxeye', [(x - .031, fy(1) + .006, AZ + e * hs), (x + .031, fy(1) + .006, AZ + e * hs)], .0165, 10, 'leafs', caps=''), uniq=u_ if e > 0 else False); G.add(tube('fxebolt', [(x - .050, fy(1) + .006, AZ + e * hs), (x - .042, fy(1) + .006, AZ + e * hs), (x + .042, fy(1) + .006, AZ + e * hs), (x + .050, fy(1) + .006, AZ + e * hs)], [.010, .013, .013, .010], 6, 'steelp', caps='01'), uniq=u_ if e > 0 else False)
            for q in (-1, 1):                # forked end of the dumb iron, and the shackle behind
                G.add(loft('fxfork', [rect((x + q * .036, y, z), (0, 1, .55), (1, 0, 0), h, .009) for y, z, h in ((fy(1) + .038, AZ + hs - .030, .044), (fy(1) + .006, AZ + hs + .002, .040), (fy(1) - .010, AZ + hs + .016, .022))], 'black', caps='01'), uniq=u_ if q > 0 else False)
                G.add(loft('fxshk', [rect((x + q * .037, y, AZ - hs - a), (0, 0, 1), (1, 0, 0), .030, .008) for y, a in ((fy(1) - .012, 0), (fy(1) + .006, .002), (.545, .022))], 'iron', caps='01'), uniq=u_ if q > 0 else False)
                zq = AZ + q * .036; G.add(tube('fxubolt', [(x - .034, .306, zq), (x - .034, .440, zq), (x - .026, .457, zq), (x + .026, .457, zq), (x + .034, .440, zq), (x + .034, .306, zq)], .0072, 7, 'iron', caps='01'), uniq=u_ if q > 0 else False)
                for a in (-.034, .034): G.add(lathe('fxunut', (x + a, .322, zq), (0, -1, 0), [(0, .013), (.012, .013), (.013, .007)], 6, 'iron', caps='1', crease=30), uniq=u_ if q > 0 and a < 0 else False)
                G.add(box('fxclip', (x - .031, fy(.5) - .040, AZ + q * .235 - .011), (x + .031, fy(.5) + .008, AZ + q * .235 + .011), 1, 'iron', caps='01'), uniq=u_ if q > 0 else False)
            G.add(box('fxpad', (x - .044, .448, AZ - .052), (x + .044, .458, AZ + .052), 1, 'iron', caps='01'), uniq=u_)
            # forked axle end, king pin with its grease cap, stub, arm and track rod end
            for y0_, y1_ in ((.468, .500), (.340, .370)): G.add(lathe('fxyoke', (s * .556, y0_, AZ), (0, 1, 0), [(0, .024), (.004, .029), (.026, .029), (.032, .022)], 12, 'axlepaint', caps='01', crease=35), uniq=u_ if y0_ > .4 else False)
            G.add(tube('fxking', [(s * .556, .336, AZ), (s * .556, .506, AZ)], .0175, 9, 'steelp', caps='01'), uniq=u_); G.add(lathe('fxgcap', (s * .556, .500, AZ), (0, 1, 0), [(0, .017), (.012, .017), (.014, .012), (.022, .012), (.025, .005)], 10, 'brass', caps='1', crease=35), uniq=u_)
            G.add(lathe('fxstub', (s * .556, YC, AZ), (0, 1, 0), [(-.046, .022), (-.042, .031), (.042, .031), (.046, .022)], 12, 'iron', caps='01', crease=35), uniq=u_); G.add(tube('fxsarm', [(s * .556, .392, AZ - .010), (s * .538, .372, AZ - .070), (s * .500, .352, AZ - .165)], [.018, .015, .014], 8, 'iron', caps='1'), uniq=u_)
            G.add(lathe('fxtend', (s * .500, .328, AZ - .165), (0, 1, 0), [(0, .012), (.005, .020), (.036, .020), (.042, .011)], 9, 'iron', caps='01'), uniq=u_)
        G.add(tube('fxtrack', [(-.498, .346, AZ - .165), (.498, .346, AZ - .165)], .0120, 8, 'iron')); G.add(tube('fxdarm', [(-.545, .430, AZ - .012), (-.505, .452, AZ - .060), (-.472, .462, AZ - .110)], [.016, .013, .012], 7, 'iron')); G.add(tube('fxdrag', [(-.470, .462, AZ - .10), (-.412, .466, AZ - .21), (-.393, .470, 2.62), (-.408, .485, 2.10)], .0115, 7, 'iron')); G.add(lathe('fxdball', (-.471, .438, AZ - .108), (0, 1, 0), [(0, .012), (.006, .020), (.036, .020), (.042, .012)], 9, 'iron', caps='01'))
    G.add(lathe('axler', (-.58, YC, ZR), (1, 0, 0), [(0, .034), (.38, .040), (.45, .060), (.49, .105), (.56, .128), (.60, .128), (.67, .105), (.71, .060), (.78, .040), (1.16, .034)], 12, 'iron', lod=([0, 4, 5, 9], 3), den=.7, crease=50))
    if not L:
        G.add(tube('shaft', [(0, .43, ZR + .10), (0, .52, 1.35)], .024, 8, 'iron'))
        for i, z in enumerate((-.38, .30, 1.05)): G.add(box(f'cross{i}', (-.34, .545, z - .025), (.34, .605, z + .025), 0, 'black', caps='', den=.5))
        G.add(loft('gear', [rect((0, .56, z), (1, 0, 0), (0, 1, 0), w, h) for z, w, h in ((1.34, .16, .16), (1.42, .27, .24), (1.72, .28, .25), (1.80, .38, .32), (1.92, .38, .32), (1.96, .30, .24))], 'iron', caps='01', den=.6, crease=30))
        G.add(loft('sump', [rect((0, y, z), (1, 0, 0), (0, 1, 0), w, h) for z, y, w, h in ((1.96, .56, .26, .16), (2.02, .53, .27, .20), (2.50, .55, .25, .18), (2.58, .58, .20, .12))], 'iron', caps='01', den=.6, crease=30))
        for i, z in enumerate((2.14, 2.44)): G.add(loft(f'block{i}', [rect((0, y, z), (1, 0, 0), (0, 0, 1), w, d) for y, w, d in ((.64, .20, .25), (.96, .19, .25), (1.03, .15, .21))], 'iron', caps='1', den=.5, crease=30))
        G.add(tube('manif', [(-.10, .95, 2.52), (-.17, .95, 2.48), (-.17, .95, 2.10), (-.18, .90, 2.03), (-.19, .62, 1.98), (-.20, .50, 1.85), (-.20, .47, 1.20)], .021, 7, 'iron')); G.add(lathe('muff', (-.20, .465, 1.20), (0, 0, -1), [(0, .022), (.015, .062), (.50, .062), (.515, .022)], 12, 'iron', den=.7)); G.add(tube('tail', [(-.20, .465, .70), (-.20, .53, .50), (-.20, .53, .10), (-.235, .465, -.05), (-.24, .455, -.50)], .017, 8, 'iron', caps='1'))
    else: G.add(box('sump', (-.34, .44, .8), (.34, .60, 2.70), 2, 'iron', caps='01', den=.5), uniq=False)
    # ---- wheels
    for nm, rear, s, a in (('front_left', 0, 1, .3), ('front_right', 0, -1, 1.1), ('rear_left', 1, 1, .7), ('rear_right', 1, -1, 1.9)):
        c = (s * (XR if rear else XF), YC, ZR if rear else ZF); parts[f'{ID}_mv_wheel_{nm}'] = (Geo().add(wheel(rear), rx(a) if s > 0 else R180 @ rx(a), c, uniq=None if s > 0 else False), c)
    # ---- wings: thin crowned sheets with a rolled edge, a dark underside, and the running board between them
    FW = [(150, .512), (128, .512), (106, .510), (84, .508), (62, .506), (42, .506), (24, .512), (8, .530)]      # degrees from straight back... measured at the wheel centre, radius
    def arc(zc, deg, r): return zc + r * math.cos(math.radians(deg)), YC + r * math.sin(math.radians(deg))
    front = [arc(ZF, a, r) for a, r in ((15.5, .523), (18, .520), (24, .515), (36, .510), (52, .507), (68, .505), (84, .505), (100, .507), (116, .512), (131, .522), (145, .540), (157, .570))] + [(1.92, .478), (1.86, .420), (1.80, .392)]
    rear = [(.96, .392), (.955, .47)] + [arc(ZR, a, r) for a, r in ((20, .505), (36, .503), (54, .503), (72, .503), (90, .503), (108, .504), (126, .508), (144, .514), (157, .521), (163, .526), (166, .529))]
    for s, nm in ((1, 'l'), (-1, 'r')):
        for fr, C, x0, x1 in ((1, front, .545, .775), (0, rear, .515, .750)):
            C = A(C); r = np.random.default_rng(31 + s + fr); w0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; flat_ = (w0[-3], w0[-1]) if fr else (w0[0], w0[1]); n = 40 if fr else 34; w8 = np.linspace(0, w0[-1], n)
            C = np.c_[PI(w0, C[:, 0])(w8), PI(w0, C[:, 1])(w8)]; XS = (0, .06, .20, .36, .52, .68, .83, .93, 1.); top, und, bead = [], [], []; dent = w8[-1] * (.62 if s > 0 else .3); wav = gaussian_filter(r.normal(0, 1, (n, len(XS))), (2.2, 1.6)); wav /= wav.std()
            for i in range(n):
                t = unit(C[min(i + 1, n - 1)] - C[max(i - 1, 0)]); nn = A([-t[1], t[0]])
                if nn @ (C[i] - A([ZF if fr else ZR, YC])) < 0: nn = -nn
                lip = ss(flat_[1], flat_[0], w8[i]) if fr else ss(flat_[0], flat_[1], w8[i]); e_ = w8[i] if fr else w8[-1] - w8[i]; row, ro2 = [], []; q_ = math.sqrt(max(0., 1 - (1 - min(1., e_ / .075)) ** 2)); hw_ = (x1 - x0) / 2; k_ = 1 - .34 * (1 - q_)
                for j, u in enumerate(XS):
                    d = (.018 * (1 - abs(2 * u - 1) ** 2.4) - .010 * u ** 6 - .006) * (.12 + .88 * lip) + .0011 * wav[i, j] - .010 * math.exp(-((w8[i] - dent) / .10) ** 2) * u ** 4 * (s > 0 or not fr); xx = x0 + hw_ + (u * 2 - 1) * hw_ * k_
                    row.append((s * xx, C[i][1] + nn[1] * d, C[i][0] + nn[0] * d)); e = .005 * (0 < j < len(XS) - 1) * (0 < i < n - 1); ro2.append((s * xx, C[i][1] + nn[1] * (d - e), C[i][0] + nn[0] * (d - e)))
                top.append(row); und.append(ro2); bead.append(A(row[-1]) - A([0, nn[1], nn[0]]) * .004)
            tip_ = top[0] if fr else top[-1]; tip_ = [A(q) - A([0, .003, 0]) for q in tip_]; bead = (tip_[:-1] + bead) if fr else (bead + tip_[:-1][::-1])
            if not L: G.add(tube(f'wbead{fr}{nm}', bead, .0074, 7, 'black', caps='01', den=.5)); G.add(tube(f'wbead{fr}i{nm}', [A(q[0]) for q in top[::2]], .0060, 5, 'black', den=.4))
            c0 = A([s * .65, YC, ZF if fr else ZR]); od = lambda P, c0=c0: (P - c0) * A([0, 1, 1]); keep = [0, 5, 11, 17, 23, 29, 36, 39] if fr else [0, 6, 12, 18, 25, 33]
            G.add(sheet(f'wing{fr}{nm}', top, 'black', od, lod=(keep, [0, 4, 8])))
            und = A(und); q = sheet(f'wingu{fr}{nm}', und[::2, ::2] if not L else und, 'under', lambda P: -od(P), den=.45, lod=(keep, [0, 4, 8])); G.add(q, uniq=False if L else None)
            if not L:           # stays under the wings
                for j, dg in enumerate((66, 122) if fr else (60, 135)):
                    z, y = arc(ZF if fr else ZR, dg, .497); G.add(tube(f'stay{fr}{j}{nm}', [(s * (.36 if j or not fr else .345), .585, z * .7 + (ZF if fr else ZR) * .3 + (.05 if not fr else 0)), (s * .47, y - .10, z), (s * .56, y - .012, z), (s * .72, y - .012, z)], .0115, 7, 'iron', lod=no))
        G.add(box('board' + nm, (min(s * .50, s * .775), .372, .945), (max(s * .50, s * .775), .394, 1.815), 2, 'board', seg=1, lod=()))
        if not L:
            for q, z in enumerate((.975, 1.815 + AX - .045)):       # iron strips that clamp the wing ends to the board
                G.add(box(f'fxstrip{q}{nm}', (min(s * .515, s * .772), .394, z - .021), (max(s * .515, s * .772), .4025, z + .021), 0, 'black', caps='01'))
                for x in (.545, .645, .745): G.add(lathe('fxsbolt', (s * x, .402, z), (0, 1, 0), [(0, .0125), (.003, .0125), (.004, .009), (.010, .008)], 6, 'steelp', caps='1', crease=30), uniq=None if s > 0 and q == 0 and x < .6 else False)
            G.add(tube('tubsill' + nm, [(s * (float(HW(z)) - .040), .624 + .010 * (z > 1.9), z) for z in (.42, .62, .82, 1.02, 1.22, 1.42, 1.58)], .0105, 7, 'black', caps='01', den=.7))
            for i, z in enumerate((1.05, 1.68)): G.add(loft(f'brk{i}{nm}', [rect((s * .345, .56, z), (0, 0, 1), (1, 0, 0), .035, .012), rect((s * .42, .372, z), (0, 0, 1), (1, 1 * s, 0), .035, .012), rect((s * .74, .364, z), (0, 0, 1), (0, 1, 0), .035, .012)], 'iron'))
        vz = lambda z: float(HW(np.interp(board_z(z), ZB, ZA))); G.add(sheet('valance' + nm, [[(s * (vz(z) - .046), .640, z), (s * min(.490, vz(z) + .02), .560, z), (s * .512, .392, z)] for z in (.93, 1.24, 1.55, 1.80)], 'coach', lambda P, s=s: P * 0 + A([s, 0, 0]), den=.7, lod=(3, 2)))
    if not L:
        for s in (1, -1): G.add(sheet('valin', [[(s * (vz(z) - .085), .632, z), (s * .470, .392, z)] for z in (.93, 1.24, 1.55, 1.80)], 'under', lambda P, s=s: P * 0 - A([s, 0, 0]), den=.4), uniq=None if s > 0 else False)
    # ---- body: one U of sheet and wood round the seats, the scuttle in front, the tail behind
    keep = [0, 5, 9, 11, 13, 15]; keep = sorted(set(keep + [30 - k for k in keep])); QV = (0, .14, .34, .58, .80, .93, 1.)
    for nm, q0, q1, kp in (('l', 0, 16, [0, 5, 9, 11, 13, 15]), ('r', 15, 31, [0, 2, 4, 6, 10, 15])): G.add(sheet('tub' + nm, [[tub(s, q)[0] for q in QV] for s in SN[q0:q1]], 'coach', (0, .8, .9), den=1.15, lod=(kp, [0, 3, 6])))
    QI = (0, .5, 1.); G.add(sheet('tubin', [[tub(s, q, .030 if q < 1 else .006)[0] for q in ((.05, .5, 1.) if not L else (0, .5, 1))] for s in SN[::2]], 'trim', lambda P: A([0, .8, .9]) - P, den=.55, lod=([0, 2, 3, 5, 7, 8, 10, 12, 13, 15], 2)))
    S = []; 
    for s in SN: p, n = tub(s, 1.); h = float(sy(s)); r = np.interp(h, [0, .62, .85, 1.1], [.0135, .0135, .030, .036]); p = p - n * (.007 + .75 * (r - .0135)) + A([0, r * .35, 0]); up = A([0, 1., 0]); S.append(ngon(p, n, up, r, 7, .3))
    G.add(loft('roll', S, 'leather', smooth=True, caps='01', lod=(sorted({0, 5, 9, 12, 15, 18, 21, 25, 30}), [0, 2, 4, 7])))
    tl = [(.36, .465, .60, .90), (.235, .486, .60, .975), (.13, .489, .60, 1.03), (.02, .486, .602, 1.035), (-.14, .468, .612, 1.012), (-.28, .428, .64, .965), (-.37, .372, .675, .905), (-.415, .305, .71, .85), (-.432, .22, .745, .81)]
    def sup(w, y0, y1, n, e=.5): c, h = (y0 + y1) / 2, (y1 - y0) / 2; return [(w * np.sign(math.cos(a)) * abs(math.cos(a)) ** e, c + h * np.sign(math.sin(a)) * abs(math.sin(a)) ** (e if math.sin(a) < 0 else .75)) for a in (np.arange(n) + .5) * 2 * math.pi / n]
    G.add(loft('tail_', [[(x, y, z) for x, y in sup(w, a, b, 20)] for z, w, a, b in tl], 'coach', smooth=True, caps='1', den=1.05, lod=([1, 3, 6, 8], 3)))
    sz = (1.99, 1.93, 1.86, 1.78, 1.68, 1.573); sc = [outline(max(z, 1.58), .002 * (z < 1.6))[:0] + [(x, y, z) for x, y, _ in outline(max(z, 1.58), .002 * (z < 1.6))] for z in sz]; G.add(sheet('scuttle', sc, 'coach', (0, .7, 1.8), den=1.15, lod=([0, 3, 5], [0, 3, 5, 9, 13, 15, 18])))
    G.add(sheet('scutin', [[(x * k, .61 + (y - .61) * k, z) for x, y, z in outline(z)[::2]] for z, k in ((1.97, .97), (1.583, .995))], 'floor', lambda P: A([0, .8, 1.7]) - P, den=.35, lod=(1, 3)))
    e = outline(1.58); 
    if not L: G.add(tube('scutbead', [(x, y, z - .004) for x, y, z in e[3:-3]], .0075, 6, 'brass'))
    # ---- bonnet: fixed louvred sides, two lifting tops on a middle hinge
    bz = (1.985, 2.23, 2.48, 2.715)
    for s, nm in ((1, 'left'), (-1, 'right')):
        P = [[(s * x, y, z) for x, y in section(z)[:4]] for z in bz]; G.add(sheet('bside' + nm[0], P, 'coach', lambda P, s=s: P * 0 + A([s, 0, 0]), lod=(3, 3)))
        tp = [[(s * x, y, z) for x, y in section(z, .002)[3:]] for z in bz]; tp = [[(r[0][0], r[0][1] - .004, r[0][2])] + r[1:] for r in tp]; g = Geo(); g.add(sheet('btop' + nm[0], tp, 'coach', (0, .7, 2.3), lod=(3, 3)))
        if not L:
            g.add(sheet('btopu' + nm[0], [[(x * .93, y - .022, z) for x, y, z in r[::2]] for r in tp[::3]], 'under', lambda P: P * 0 - A([0, 1, 0]), den=.3)); z = 2.35; p = section(z, .002)[6]; q = section(z, .002)[7]; n = unit((s * .75, .7, 0))
            m = A([s * (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z])
            for i, z in enumerate((2.12, 2.42)):
                x, y = section(z)[3]; G.add(lathe('catchp', (s * (x - .003), y - .030, z), (s, 0, 0), [(0, .017), (.004, .016), (.006, .008), (.014, .008)], 10, 'brass', caps='1', crease=35), uniq=s > 0 and i == 0); G.add(loft('catchl', [rect((s * (x + .013), y - .030 + d, z + d * .25), (1, 0, 0), (0, 0, 1), .006, w) for d, w in ((-.040, .008), (-.030, .013), (.006, .015), (.012, .010))], 'brass', caps='01'), uniq=s > 0 and i == 0)
        parts[f'{ID}_mv_bonnet_{nm}'] = (g, (0, 1.2246, 2.3743))
    if not L: G.add(tube('hrod', [(0, float(TOPY(z)) + .0015, z) for z in bz], .0060, 7, 'coach', caps='01'))
    # ---- radiator: shell, tubes standing free in front of the fins, filler, all leaning back a little
    ln = lambda p: (p[0], p[1], p[2] - (p[1] - .62) * .045); rs = Geo()
    def shell(z, k): P = section(2.72, .016 - k, y0=.615 + k); return [ln((x, y, z)) for x, y in P] + [ln((-x, y, z)) for x, y in P[::-1][1:]]
    G.add(loft('radsh', [shell(2.712, .010), shell(2.720, 0), shell(2.835, 0), shell(2.850, .008), shell(2.852, .030), shell(2.842, .040), shell(2.812, .042)] if not L else [shell(2.712, 0), shell(2.845, 0), shell(2.845, .038)], 'brass', crease=40, lod=(1, [0, 3, 5, 9, 13, 15, 18]), caps=''))
    k = 1 if L else 0; y0, y1 = .655, 1.115; hw = .238; G.add(loft('core', [[ln(p) for p in ((-hw - .02, y0 - .02, z), (hw + .02, y0 - .02, z), (hw + .02, y1, z), (hw * .8, 1.19, z), (-hw * .8, 1.19, z), (-hw - .02, y1, z))] for z in (2.800, 2.806)], 'core', caps='1', skip=range(6)))
    if not L:
        nt = 17; _t = [q for q in shell(2.8, .036)[4:] if q[0] >= 0][::-1]; _tk = ([q[0] for q in _t], [q[1] for q in _t])
        for i in range(nt):
            x = -hw + 2 * hw * i / (nt - 1); g = loft(f'rtube{i % 4}', [[ln((x + a, y, 2.806 + b)) for a, b in ((-.0055, 0), (-.0045, .013), (0, .017), (.0045, .013), (.0055, 0))] for y in (y0 - .02, y1)], 'tubes', skip=(4,), smooth=True); G.add(g, uniq=None if i < 4 else False)
        G.add(sheet('tankt', [[ln((x, y, z)) for x, y, z in ((a, 1.112, 2.824), (a, 1.122, 2.834), (a, float(np.interp(abs(a), *_tk)), 2.834))] for a in np.linspace(-.246, .246, 9)], 'brass', lambda P: P * 0 + A([0, 0, 1])))
        G.add(sheet('tankb', [[ln((x, y, z)) for x, y, z in ((a, .640, 2.834), (a, .672, 2.834), (a, .682, 2.824))] for a in (-.262, 0, .262)], 'brass', lambda P: P * 0 + A([0, 0, 1])))
        ap = [(.616, 3.150), (.600, 3.178), (.560, 3.186), (.520, 3.172), (.488, 3.130), (.470, 3.060), (.466, 2.960)]
        G.add(sheet('fxapron', [[(x, y + .012 * (abs(x) / .33) ** 3 * (y < .55), z - .030 * (abs(x) / .33) ** 4) for y, z in ap] for x in np.linspace(-.325, .325, 13)], 'black', lambda P: P * 0 + A([0, -.3, 1]), den=1.1))
        for x in (-.300, .300):
            for y in (.590, .535): G.add(lathe('fxabolt', (x, y, 3.166), (0, 0, 1), [(0, .012), (.004, .012), (.005, .009), (.012, .008)], 6, 'iron', caps='1', crease=30), uniq=x < 0 and y > .55)
        cb = 3.176; G.add(lathe('fxcrankb', (0, .548, cb), (0, 0, 1), [(0, .056), (.007, .055), (.009, .034), (.040, .032), (.044, .026), (.056, .024)], 18, 'iron', caps='1', crease=35))
        for i in range(4): a = math.pi * (i / 2 + .25); G.add(lathe('fxcbolt', (.0445 * math.cos(a), .548 + .0445 * math.sin(a), cb + .007), (0, 0, 1), [(0, .0075), (.007, .0068)], 6, 'steelp', caps='1', crease=30), uniq=i == 0)
        hx_, hy_ = .052, .378; G.add(tube('fxcrank', [(0, .548, cb + .05), (0, .548, cb + .086), (.004, .540, cb + .102), (hx_ * .55, .462, cb + .110), (hx_ * .95, hy_ + .012, cb + .116), (hx_, hy_, cb + .130), (hx_, hy_, cb + .160)], [.0155, .0165, .0175, .0140, .0145, .0145, .012], 10, 'iron')); G.add(tube('fxgrip', [(hx_, hy_, cb + z) for z in (.146, .150, .180, .215, .250, .264, .268)], [.012, .0175, .0205, .0215, .0200, .0160, .008], 10, 'swood', caps='01'))
        yp = .012; G.add(box('platef', (-.150, .628 + yp, 3.176), (.150, .708 + yp, 3.1795), 0, 'plate', caps='01', den=2.9))
        for x in (-.118, .118): G.add(box('fxpir', (x - .010, .600, 3.166), (x + .010, .690 + yp, 3.176), 1, 'iron', caps='01'), uniq=x < 0); G.add(lathe('fxpbolt', (x * 1.16, .668 + yp, 3.1795), (0, 0, 1), [(0, .0070), (.003, .0066), (.005, .004)], 8, 'iron', caps='1', crease=30), uniq=x < 0)
        # the maker's name in brass wire, soldered to the tubes: an invented word, one stroke per word
        UN = 'Ellner'; GX = dict(E=(1.05, [(.80, 1.50), (.62, 1.74), (.28, 1.66), (.22, 1.22), (.52, .98), (.20, .78), (.06, .36), (.34, .0), (.78, .12), (1.02, .42)]), l=(.52, [(.30, 1.05), (.36, 1.62), (.20, 1.66), (.12, 1.0), (.16, .22), (.32, .0), (.50, .30)]), n=(.80, [(.12, .80), (.16, .06), (.26, .62), (.46, .84), (.54, .50), (.56, .10), (.68, .0), (.80, .30)]), e=(.62, [(.32, .56), (.34, .84), (.18, .86), (.08, .44), (.22, .02), (.44, .06), (.62, .34)]), r=(.72, [(.10, .82), (.20, .96), (.24, .74), (.44, .78), (.40, .24), (.52, .0), (.74, .22)]))
        Q, x_ = [], 0.
        for ch in UN: w_, q_ = GX[ch]; Q += [(x_ + a, b) for a, b in q_]; x_ += w_
        Q = A(Q); k_ = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; from scipy.interpolate import CubicSpline as CS; Q = CS(k_, Q)(np.linspace(0, k_[-1], 150)); un = .300 / x_; Q = (Q - [x_ / 2, .6]) * un; ca, sa = math.cos(.10), math.sin(.10)
        G.add(tube('fxname', [(lambda x, y: (x, y, 2.8285 + .30 - (y - .62) * .045))(a * ca - b * sa + .16 * b, 1.010 + b * ca + a * sa) for a, b in Q], .0040, 5, 'brass', caps='01'))
        G.add(box('plateb', (-.215, .505, -.835), (.215, .610, -.827), 0, 'plate', caps='01', den=2.4)); [G.add(box('plateh', (x - .010, .60, -.832), (x + .010, .646, -.826), 1, 'iron'), uniq=x > 0) for x in (-.15, .15)]
    G.add(lathe('radcap', ln((0, 1.232, 2.80)), (0, 1, -.045), [(0, .040), (.022, .036), (.026, .046), (.034, .049), (.050, .049), (.056, .040), (.060, .016), (.074, .014), (.080, .008)], 14, 'brass', caps='1', crease=35, lod=([0, 4, 5], 3)))
    # ---- lamps and their irons
    for s, nm in ((1, 'l'), (-1, 'r')):
        o = A([s * .448, 1.010, 2.985]); q = ry(s * .035) @ rx(.03 if s > 0 else -.005) @ rz(.02 * s); G.add(headlamp(s, nm), q, o); L or GL.add(glassdisc((0, 0, .046), (0, 0, 1), .094, .012, 20), q, o)
        G.add(tube('fxpost' + nm, [(s * .372, .560, 3.262), (s * .376, .640, 3.264), (s * .408, .745, 3.276), (s * .446, .830, 3.285), (s * .448, .888, 3.285)], [.0190, .0175, .0165, .0165, .0190], 9, 'black', caps='', lod=([0, 4], [0, 3, 6, 9])))
        if not L:
            G.add(lathe('fxboss', (s * .448, .872, 3.285), (0, 1, 0), [(0, .019), (.004, .026), (.022, .026), (.028, .018)], 10, 'black', caps='01', crease=35), uniq=None if s > 0 else False); G.add(loft('fxfoot', [rect((s * x, .566, 3.262), (0, 0, 1), (0, 1, 0), a, b) for x, a, b in ((.366, .092, .058), (.377, .092, .058), (.380, .082, .048))], 'black', caps='01', crease=20), uniq=None if s > 0 else False)
            for d in (-.034, .034): G.add(lathe('fxfbolt', (s * .379, .566, 3.262 + d), (s, 0, 0), [(0, .010), (.008, .009)], 6, 'iron', caps='1', crease=30), uniq=None if s > 0 and d < 0 else False)
        o = A([s * .520, 1.135, 1.93]); G.add(sidelamp(s, nm), ry(s * .06), o); 
        if not L:
            GL.add(glassdisc((0, -.002, .056), (0, 0, 1), .034, .009, 14), ry(s * .06), o); G.add(tube('slbr' + nm, [(s * .36, 1.03, 1.93), (s * .43, 1.00, 1.93), (s * .515, 1.01, 1.93), (s * .52, 1.05, 1.93)], .0085, 6, 'brass')); G.add(lathe('slfl', (s * .362, 1.035, 1.93), (s, -.05, .3), [(0, .024), (.006, .022)], 10, 'brass', caps='1'), uniq=None if s > 0 else False)
    # ---- windscreen: slim brass tube, clear glass in two panes, mahogany foot, stays
    ws = lambda x, y: A([x, y, 1.600 - (y - 1.30) * .20]); hw, yb, yt, ym = .462, 1.322, 1.700, 1.500
    cr = [(hw - .055 + .055 * math.cos(a), yt - .055 + .055 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 4)]; fr = [(hw, yb)] + cr; fr = fr + [(-x, y) for x, y in fr[::-1]]
    G.add(tube('wsf', [ws(hw, 1.12)] + [ws(x, y) for x, y in fr] + [ws(-hw, 1.12)], .0125, 8, 'brass', caps='', lod=([0, 3, 7, 10], [0, 3, 5, 8]), den=1.2))
    if not L:
        G.add(tube('wsb', [ws(-hw, yb), ws(hw, yb)], .0105, 8, 'brass', den=1.2))
        for s in (1, -1):
            for y in (ym, yb): G.add(lathe('wsk', ws(s * (hw + .004), y), (s, 0, 0), [(0, .013), (.012, .013), (.014, .017), (.026, .015)], 8, 'brass', caps='1'), uniq=None if s > 0 and y == ym else False)
            G.add(tube('stayw', [ws(s * (hw + .012), ym), A([s * .455, 1.150, 1.880])], .0095, 8, 'brass'), uniq=None if s > 0 else False); u_ = None if s > 0 else False
            G.add(lathe('stayf', (s * .440, 1.140, 1.886), (s * .9, .45, 0), [(0, .026), (.006, .025), (.008, .015), (.024, .013), (.028, .006)], 12, 'brass', caps='1', crease=35), uniq=u_)
            f_ = ws(s * hw, 1.17); G.add(box('wsft', (min(s * .470, s * .512), 1.095, f_[2] - .022), (max(s * .470, s * .512), 1.190, f_[2] + .022), 1, 'brass', caps='01', crease=20) if 0 else loft('wsft', [rect((s * x, 1.140, f_[2]), (0, 0, 1), (0, 1, 0), a, b) for x, a, b in ((.440, .060, .120), (.504, .060, .120), (.508, .050, .110))], 'brass', caps='01', crease=20), uniq=u_)
            for y in (1.098, 1.182): G.add(lathe('wsfb', (s * .507, y, f_[2]), (s, 0, 0), [(0, .009), (.007, .008)], 6, 'iron', caps='1', crease=30), uniq=u_ if y < 1.1 else False)
    if not L:                # the glass sits in the channel with its ground edge showing
        q = hw - .0145; ge = [(q, yb + .013)] + [(x - .0145 * np.sign(x), y - .0145) for x, y in cr] + [(-x + .0145, y - .0145) for x, y in cr[::-1]] + [(-q, yb + .013)]; G.add(tube('gledge', [ws(x, y) for x, y in ge], .0046, 5, 'glassedge', den=.7))
    def pane(a, b):
        o = [(hw, a)] + ([(hw, b - .055), (hw - .055, b)] if L else cr); o = o + [(-x, y) for x, y in o[::-1]]
        for d in (0, 1):          # cut to the frame's rounded corners; u, v run over the pane
            f = lambda q: (.5 * (1 - d) + .02 + .40 * (q[0] + hw) / (2 * hw), .98 - .96 * (q[1] - a) / (b - a))
            for m in range(1, len(o) - 1): t = [o[0], o[m], o[m + 1]]; t = t if d else t[::-1]; GL.tri([ws(*q) for q in t], [f(q) for q in t], '_glass')
    pane(yb, yt)
    c = [(x, y) for x, y, z in outline(1.60)][4:-4]; base = [(x * .985, y - .012) for x, y in c if abs(x) < .452]; G.add(loft('wsfoot', [[(x, y, z) for x, y in base[::-1]] + [(max(x for x, _ in base), 1.314, z), (min(x for x, _ in base), 1.314, z)] for z in (1.584, 1.612)] , 'coach', caps='01', crease=20, lod=(1, 4)))
    # ---- dashboard under the scuttle, floor, pedals
    dz = 1.592; dp = [(x * .985, y - .006) for x, y, _ in outline(1.612)[3:-3]]; G.add(loft('dash', [[(x, y, z) for x, y in [(dp[0][0], 1.0)] + dp + [(dp[-1][0], 1.0)]] for z in (dz + .016, dz)], 'mahog', caps='1' if L else '01', crease=20, lod=(1, 4), skip=range(20) if L else (), den=1.3))
    G.add(sheet('floor', [[(x * (float(HW(z)) - .05), y, z) for x in (-1, 1)] for z, y in ((.40, .655), (1.55, .655), (1.72, .74), (1.90, .84))], 'floor', lambda P: P * 0 + A([0, 1, 0]), den=.55, lod=()))
    if not L:
        zd = dz - .001
        def dial(nm, x, y, r, mat='gauge'): G.add(lathe('dr' + nm, (x, y, zd), (0, 0, -1), [(0, r + .010), (.010, r + .010), (.015, r + .004), (.009, r)], 16, 'brass', crease=35)); G.add(lathe('df' + nm, (x, y, zd - .008), (0, 0, -1), [(0, r + .001), (.0005, r)], 16, mat, caps='1', skip=range(16))); GL.add(glassdisc((x, y, zd - .012), (0, 0, -1), r, .004, 12))
        dial('a', -.02, 1.165, .043); dial('b', .30, 1.14, .030)
        G.add(box('oilb', (.075, 1.165, dz - .045), (.225, 1.205, dz), 0, 'brass', caps='01'))         # four drip-feed oilers in a row
        for i in range(4): x = .096 + i * .036; G.add(lathe('oilg', (x, 1.165, dz - .024), (0, -1, 0), [(0, .010), (.006, .010), (.008, .0075), (.040, .0075), (.042, .010), (.050, .008), (.062, .004)], 8, 'oiler', caps='1', crease=30), uniq=i == 0); G.add(lathe('oilk', (x, 1.205, dz - .024), (0, 1, 0), [(0, .006), (.010, .006), (.011, .010), (.017, .009)], 7, 'brass', caps='1'), uniq=i == 0)
        G.add(lathe('sw', (-.40, 1.10, zd), (0, 0, -1), [(0, .028), (.016, .026), (.020, .010), (.022, .010)], 12, 'brass', caps='1')); G.add(box('swl', (-.405, 1.095, dz - .034), (-.395, 1.135, dz - .020), 1, 'brass', caps='01'))
        for i, x in enumerate((-.36, -.25, -.15)): G.add(tube(f'ped{i}', [(x, .68, 1.80), (x, .755, 1.70), (x, .80, 1.655)], .008, 6, 'iron')); G.add(loft('pedp', [rect(A([x, .815, 1.648]) + unit((0, .55, -.83)) * d, (1, 0, 0), (0, .83, .55), w, h) for d, w, h in ((0, .062, .082), (.010, .058, .078))], 'iron', caps='1', crease=20), uniq=i == 0)
        G.add(tube('oilpipe', [(.15, 1.118, dz - .01), (.15, 1.02, dz + .02), (.17, .86, 1.84)], .004, 5, 'brass'))
    # ---- seats
    sx = .485
    def tuft(P, N, u, v, du, dv, d):
        """diamond buttoning pressed into a sheet of points"""
        a, b = u / du, v / dv; f = np.abs(np.sin(math.pi * (a + b) / 2) * np.sin(math.pi * (a - b) / 2)); return P + N * (d * (f ** .55 - .6))[..., None]
    if L: G.add(sheet('cushion', [[(x, y, z) for y, z in ((.70, .90), (.985, .90), (1.0, .55), (.985, .22))] for x in (-sx, sx)], 'leather', (0, .7, .5), lod=()))
    else:
        cz = [(.72, .905), (.86, .925), (.965, .925), (1.018, .890), (1.032, .80), (1.034, .715), (1.030, .63), (1.024, .545), (1.016, .46), (1.004, .375), (.995, .29)]
        X = np.linspace(-sx, sx, 33); vq = np.linspace(0, 10, 21); cz = np.c_[PI(range(11), [q[0] for q in cz])(vq), PI(range(11), [q[1] for q in cz])(vq)]
        P = A([[(x, y, z) for y, z in cz] for x in X]); a = np.abs(X)[:, None]; g = (P[..., 1] > .95); P[..., 1] -= g * (.030 * ss(.40, .485, a) + .026 * np.exp(-((P[..., 0] + .25) / .13) ** 2 - ((P[..., 2] - .56) / .16) ** 2) + .014 * np.exp(-((P[..., 0] - .26) / .15) ** 2 - ((P[..., 2] - .52) / .17) ** 2)) + .016 * np.exp(-(P[..., 0] / .012) ** 2) * g
        v = vq - 4; N = np.zeros_like(P); N[..., 1] = 1; w = np.where((v >= 0), 1., 0)[None, :] * (np.abs(X)[:, None] < .47); P2 = tuft(P, N * w[..., None], np.linspace(0, 12, 33)[:, None] * np.ones((1, 21)), v[None] * np.ones((33, 1)), 2., 2., .017); G.add(sheet('cushion', P2, 'leather', (0, .7, .5), den=1.1))
    # back squab follows the body round, its flutes leaning with it
    s0, s1 = .80, LEN - .80; ns, nv = (41, 9) if L else (97, 19); Sb = np.linspace(s0, s1, ns); vs = np.linspace(0, 1, nv); P, N = np.zeros((ns, nv, 3)), np.zeros((ns, nv, 3))
    for i, s in enumerate(Sb):
        for j, v in enumerate(vs): h = float(sy(s)); lo, hi = float(LOW(h)), float(RIM(h)); y = .97 + (hi + .030 - .97) * v; q = (y - lo) / (hi - lo); p, n = tub(s, q, .032 + np.interp(h, [.80, .95, 1.2], [.014, .040, .050]) * math.sin(math.pi * min(1, .18 + v * .86)) ** .5); P[i, j] = p; N[i, j] = -n
    if not L: P = tuft(P, N, np.linspace(0, 32, ns)[:, None] * np.ones((1, nv)), 0 * np.linspace(0, 6, nv)[None] * np.ones((ns, 1)), 2., 2., .016); P -= N * (.020 * np.exp(-((P[..., 0] + .25) / .13) ** 2 - ((P[..., 1] - 1.14) / .11) ** 2))[..., None]
    G.add(sheet('squab', P, 'leather', lambda P: A([0, 1.1, .9]) - P, den=1.1, lod=([0, 8, 15, 25, 32, 40], [0, 8])))
    if not L:                # the back proper: a deep buttoned squab with its own roll, standing in front of the body
        nu, nv = 61, 31; uu = np.linspace(0, 20, nu); vv = np.linspace(0, 10, nv); P, N = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)); wb = .455
        for i, u in enumerate(uu):
            for j, v in enumerate(vv):
                x = (u / 20 * 2 - 1); y = .985 + .455 * min(v, 9.) / 9; bow = .105 * (1 - abs(x) ** 3.5) ** .5 * (1 - .75 * max(0, (v - 7.6) / 2.4) ** 2); zb = .345 - .115 * (y - .985) / .455 + .030 * x * x
                P[i, j] = (x * wb, y + .010 * math.sin(math.pi * v / 10) * (1 - x * x), zb + bow * (.55 + .45 * math.sin(math.pi * min(1, .12 + v / 11)) ) - .10 * max(0, v - 9.)); n = unit((x ** 5 * .9, .15 + .5 * max(0, v - 8) / 2, 1)); N[i, j] = n
        ed = ss(0, 1., np.minimum(uu, 20 - uu))[:, None] * (ss(0, .8, vv) * ss(10., 9., vv))[None]; P = tuft(P, N * ed[..., None], uu[:, None] * np.ones((1, nv)), vv[None] * np.ones((nu, 1)), 2., 2., .036); P -= N * (.018 * np.exp(-((P[..., 0] + .25) / .13) ** 2 - ((P[..., 1] - 1.16) / .12) ** 2))[..., None]
        G.add(sheet('backsq', P, 'leather', lambda P: P * 0 + A([0, .1, 1]), den=1.2)); G.add(tube('backroll', [(x * wb, 1.440 - .014 * x * x * x * x, .262 + .040 * x * x + .035 * (1 - abs(x) ** 3.5) ** .5) for x in np.linspace(-1, 1, 15)], .024, 9, 'leather', caps='01'))
    # ---- steering
    c = A([-.2509, 1.3751, .9540]); ax = unit((0, -.54, .84)); X = A([1., 0, 0]); Y = np.cross(X, ax); Y = Y if Y[1] > 0 else -Y; W = Geo()
    if not L:
        W.add(torus('swrim', c, ax, .2030, .0135, 36, 8, 'swood', rep=1, den=1.4))
        for i in range(4): a = math.pi / 4 + i * math.pi / 2; o = X * math.cos(a) + Y * math.sin(a); q = unit(np.cross(ax, o)); W.add(loft('sspk', [[p + q * u * w + ax * v * .004 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, w in ((c + ax * .045 + o * .028, .011), (c + ax * .038 + o * .09, .0085), (c + ax * .010 + o * .165, .0075), (c + o * .194, .010))], 'brass', crease=40), uniq=i == 0)
        W.add(lathe('swhub', c + ax * .064, -ax, [(0, .026), (.006, .034), (.028, .034), (.036, .026), (.040, .016), (.052, .014), (.056, .008)], 12, 'brass', caps='1', crease=40)); 
        for i, a in enumerate((.35, 2.6)): o = X * math.cos(a) + Y * math.sin(a); W.add(tube(f'slev', [c + ax * .020 + o * .018, c + ax * .016 + o * .075, c + ax * .006 + o * .105], [.0035, .0035, .008], 6, 'brass', caps='1'), uniq=i == 0)
        G.add(tube('col', [c + ax * .066, c + ax * .40, c + ax * 1.18], [.019, .019, .021], 10, 'black', den=.8)); G.add(lathe('colb', c + ax * .70, ax, [(0, .024), (.006, .034), (.030, .034), (.036, .024)], 12, 'brass', crease=35))
        G.add(loft('colbr', [rect((-.2509, 1.02, 1.768), (1, 0, 0), (0, 0, 1), .05, .03), rect(c + ax * .90, (1, 0, 0), (0, 0, 1), .03, .02)], 'iron'))
    else: W.add(torus('swrim', c, ax, .2030, .014, 5, 3, 'swood', lod=()), uniq=False)
    parts['steering'] = (W, tuple(c))
    # ---- outside right: gear and brake levers, bulb horn, spare tyre;  outside left: tool box, acetylene maker
    if not L:
        pz, py = 1.045, .470
        def lever(nm, x, a, h, grip):
            d = A([0, math.cos(a), -math.sin(a)]); q = A([0, math.sin(a), math.cos(a)]); o = A([x, py, pz]); K = [o + d * h * t + A([-.030 * ss(.35, 1., t), 0, 0]) for t in (-.16, 0, .25, .55, .85, 1.)]
            G.add(loft(nm, [rect(k, (1, 0, 0), q, .011, w) for k, w in zip(K, (.024, .040, .032, .026, .022, .020))], 'iron', caps='01', crease=20)); return K, d
        K0, d0 = lever('lev0', -.612, .10, .640, 0); K1, d1 = lever('lev1', -.640, -.16, .690, 1)
        G.add(lathe('knob', K0[-1] - d0 * .004, d0, [(0, .010), (.008, .018), (.026, .024), (.044, .018), (.050, .008)], 12, 'swood', caps='1', crease=70)); G.add(tube('lev1h', [K1[-1] - d1 * .10, K1[-1] - d1 * .095, K1[-1] - d1 * .03, K1[-1] + d1 * .012, K1[-1] + d1 * .018], [.012, .0155, .0165, .0150, .008], 9, 'swood', caps='01'))
        f_ = A([0, 0, .034]); G.add(tube('lev1g', [K1[-1] - d1 * .02 + f_, K1[-1] - d1 * .10 + f_ * .9, K1[-1] - d1 * .16 + f_ * .5], .0050, 6, 'steelp', caps='01')); G.add(tube('lev1r', [K1[-1] - d1 * .16 + f_ * .5, K1[2] + d1 * .02 + f_ * .5], .0038, 5, 'steelp'))
        for i, x in enumerate((-.592, -.660)):       # two open sectors, teeth on top, legs down to the pivot boss
            th = np.linspace(math.radians(48), math.radians(132), 23); G.add(loft(f'quad{i}', [rect((x, py + rr_ * math.sin(b), pz + rr_ * math.cos(b)), (0, math.sin(b), math.cos(b)), (1, 0, 0), .030 - .009 * (k_ % 2), .007) for k_, b in enumerate(th) for rr_ in (.205 - .0045 * (k_ % 2),)], 'quadp', caps='01', crease=25))
            for k_, b in enumerate((th[1], th[-2])): G.add(loft(f'quadl{i}{k_}', [rect((x, py + q * math.sin(b), pz + q * math.cos(b)), (0, -math.cos(b), math.sin(b)), (1, 0, 0), w, .007) for q, w in ((.0, .030), (.10, .018), (.195, .022))], 'iron', caps='01'))
        G.add(lathe('quadp', (-.575, py, pz), (-1, 0, 0), [(0, .034), (.010, .034), (.012, .024), (.092, .024), (.094, .031), (.106, .031), (.108, .015), (.120, .014)], 14, 'iron', caps='01', crease=35)); G.add(tube('gshaft', [(-.35, py + .02, pz), (-.58, py, pz)], .018, 9, 'iron'))
        G.add(loft('quadb', [rect((-.368, .560, pz), (0, 0, 1), (0, 1, 0), .13, .060), rect((-.480, .500, pz), (0, 0, 1), (0, 1, 0), .075, .040), rect((-.580, py, pz), (0, 0, 1), (0, 1, 0), .06, .050)], 'iron', crease=30))
        e0, e1 = K0[0], K1[0]; G.add(tube('levrod0', [e0 + A([.012, 0, 0]), e0 + A([.05, .03, .30]), (-.50, .46, 1.60)], .0075, 6, 'iron')); G.add(tube('levrod1', [e1, (-.560, .372, .985), (-.520, .400, .915), (-.505, .430, .62)], .0080, 7, 'iron', caps='1')); [G.add(lathe('levpin', q + A([.012, 0, 0]), (-1, 0, 0), [(0, .010), (.022, .010), (.024, .006)], 8, 'steelp', caps='1'), uniq=k_ == 0) for k_, q in enumerate((e0, e1))]
        dhx = float(tub(float(np.interp(-1.12, -PZ(np.linspace(0, .7, 200)), np.linspace(0, .7, 200))), .72)[0][0])
        G.add(lathe('dhr', (dhx - .004, 1.015, 1.105), (1, 0, 0), [(0, .020), (.004, .019), (.006, .009), (.026, .008)], 10, 'brass', caps='1', crease=35)); G.add(tube('dhl', [(dhx + .022, 1.015, 1.105), (dhx + .026, 1.012, 1.14), (dhx + .024, 1.004, 1.185)], [.0085, .0070, .0055], 7, 'brass', caps='01'))
        for i, y in enumerate((.76, .99)): G.add(tube('dhg', [(.516 + (y - .76) * .06, y - .032, 1.478), (.516 + (y - .76) * .06, y + .032, 1.478)], .0085, 7, 'black', caps='01'), uniq=i == 0)
        hx = -.590; G.add(lathe('bulb', (hx, 1.165, .78), (0, 0, 1), [(-.045, .010), (-.035, .026), (-.010, .037), (.020, .036), (.050, .022), (.066, .013)], 12, 'rubber', caps='0', crease=80)); G.add(tube('horn', [(hx, 1.165, .845), (hx, 1.165, .865), (hx, 1.165, 1.02), (hx, 1.165, 1.16), (hx, 1.165, 1.215), (hx, 1.165, 1.245), (hx, 1.165, 1.258)], [.013, .0085, .011, .019, .034, .053, .064], 14, 'brass')); G.add(lathe('hornm', (hx, 1.165, 1.258), (0, 0, -1), [(0, .062), (.020, .045), (.055, .028), (.12, .014)], 14, 'brass', crease=80))
        G.add(loft('hornb', [rect((-.535, 1.10, 1.0), (0, 0, 1), (0, 1, 0), .05, .03), rect((hx, 1.158, 1.0), (0, 0, 1), (0, 1, 0), .02, .02)], 'brass'))
        so = A([-.672, .394 + .392, 1.575]); q = rx(.6) @ rz(0); sp = ring('spare', [(-.030, .304), (-.049, .326), (-.050, .358), (-.036, .386), (.0, .398), (.036, .386), (.050, .358), (.049, .326), (.030, .304), (.0, .316)], 36, 'rubber', crease=70); G.add(sp, rz(-.05) @ q, so); G.add(ring('sprim', [(-.026, .286), (-.036, .296), (-.036, .322), (.036, .322), (.036, .296), (.026, .286)], 36, 'rimsteel', skip=(2,), crease=30, den=.7), rz(-.05), so)
        for i, a in enumerate((-.62, .62, math.pi - .5)):          # straps: two to irons on the board, one up to the body
            o = A([0, -math.cos(a), math.sin(a)]); m = o * .354; t = A([1., 0, 0]); K = [ngon(m, t, o, .050, 8, math.pi / 8 + j) for j in (0,)][0]; w = unit(np.cross(t, o)); G.add(loft(f'spst{i}', [[p * 1 + (p - m) * k + w * z for z, k in ((-.020, .02), (.020, .02), (.020, .13), (-.020, .13))] for p in K + K[:1]], 'leather', crease=50, closed=True), rz(-.05), so)
        for i, a in enumerate((-.42, .42)):       # shaped saddles that cup the tyre
            o_ = A([0, -math.cos(a), math.sin(a)]); z = float(so[2] + o_[2] * .40); G.add(loft(f'sprest{i}', [[(x, y, z + q) for x, y in ((-.745, .394), (-.745, .56), (-.732, .56), (-.722, .45), (-.622, .45), (-.612, .56), (-.599, .56), (-.599, .394))] for q in (-.020, .020)], 'iron', caps='01', crease=20))
        o = rz(-.05) @ A([0, -math.cos(math.pi - .5), math.sin(math.pi - .5)]); G.add(strap('spst9', [so + o * .335, A([-.60, 1.045, 1.655]), A([-.507, 1.055, 1.66])], [(0, 1, 0)] * 3, .036, .006, wd=(0, 0, 1)))
        tb = Geo(); tb.add(box('tool', (.535, .394, 1.36), (.735, .572, 1.74), 2, 'toolbox', caps='01')); tb.add(loft('toollid', [[(.530, .572, z), (.742, .572, z), (.742, .584, z), (.735, .596, z), (.540, .600, z), (.530, .592, z)] for z in (1.350, 1.75)], 'toolbox', caps='01', crease=30)); tb.add(box('tlatch', (.735, .535, 1.53), (.746, .588, 1.57), 1, 'brass', caps='01')); G.add(tb)
        for i, z in enumerate((1.42, 1.68)): G.add(strap(f'tstrap{i}', [(.738, .394, z), (.738, .560, z), (.745, .588, z), (.735, .5985, z), (.60, .6015, z)], [(1, 0, 0), (1, 0, 0), (1, .6, 0), (.2, 1, 0), (0, 1, 0)], .024, .004, wd=(0, 0, 1), crease=40))
        G.add(lathe('gen', (.630, .394, 2.215), (0, 1, 0), [(0, .068), (.012, .070), (.016, .062), (.120, .062), (.126, .067), (.142, .067), (.148, .062), (.225, .060), (.240, .046), (.248, .022), (.262, .020), (.266, .028), (.282, .026)], 16, 'brass', caps='1', crease=35)); G.add(tube('genh', [(.630, .60, 2.280), (.630, .70, 2.270), (.630, .715, 2.215), (.630, .70, 2.160), (.630, .60, 2.150)], .0045, 5, 'brass')); G.add(tube('genp', [(.590, .62, 2.215), (.500, .635, 2.24), (.415, .640, 2.40), (.385, .640, 2.95), (.36, .62, 3.00)], .006, 5, 'rubber'))
    else:
        G.add(ring('spare', [(-.040, .315), (-.040, .39), (.040, .39), (.040, .315)], 9, 'rubber', skip=(3,)), t=(-.672, .394 + .392, 1.575), uniq=False); G.add(box('tool', (.535, .394, 1.36), (.735, .60, 1.74), 2, 'toolbox', caps='01', skip=(0,)), uniq=False)
    # ---- the hood, folded down and strapped behind the seat
    s0, s1 = .97, LEN - .97; ns = 33; Sh = np.linspace(s0, s1, ns); rr = np.random.default_rng(12); S = []; NL = 24; wob = rr.normal(0, 1, (ns, NL)); wob = gaussian_filter(wob, (1.4, .7), mode=('nearest', 'wrap')); wob /= wob.std(); Hc = []
    PIN = (5, 16, 27); Cp = A([tub(q, .9)[0] for q in Sh]); Cn = A([tub(q, .9)[1] for q in Sh]); cs = Cp + Cn * .10; k_ = np.linspace(-1, 1, ns); cs = np.c_[gaussian_filter(cs[:, 0], 3.2, mode='nearest'), cs[:, 1], gaussian_filter(cs[:, 2], 3.2, mode='nearest') - .030 * (1 - k_ ** 2)]
    for i, s in enumerate(Sh):
        p, n = tub(s, .9); e = min(i, ns - 1 - i) / (ns // 2); k = .62 + .38 * ss(0, .45, e) - .22 * (e == 0); pin = max(math.exp(-((i - q) / 1.0) ** 2) for q in PIN); a_, b_ = .072 * k * (1 - .05 * pin), .092 * k * (1 - .15 * pin); t_ = cs[min(i + 1, ns - 1)] - cs[max(i - 1, 0)]; n_ = unit((t_[2], 0, -t_[0])); n = n_ if n_ @ n > 0 else -n_; c = A([cs[i, 0], 1.345 - .055 * (1 - ss(0, .6, e)) + .009 * math.sin(i * .9) + .006 * wob[i, 3], cs[i, 2]]); row = []
        for j in range(NL): t = 2 * math.pi * (j + .3) / NL; f = .84 + .22 * abs(math.sin(2 * t + .55 + .16 * math.sin(i * .5) + .06 * wob[i, j])) ** .55 * (.35 + .65 * (math.cos(t) > -.45)) + .014 * wob[i, j]; row.append(c + n * a_ * f * math.cos(t) + A([0, 1., 0]) * b_ * f * math.sin(t))
        S.append(row); Hc.append((c, n, a_, b_))
    G.add(loft('hood', S, 'cloth', smooth=True, caps='01', lod=(8, 4), den=1.0))
    if not L:                # three ash bows, their ends running forward to the side irons
        for i, (q, w) in enumerate(((.50, .72), (-.40, .90))): G.add(tube(f'bowr{i}', [c + n * a_ * (w - .10 * math.sin(k * .7 + i * 2)) + A([0, b_ * (q + .07 * math.sin(k * .55 + i)), 0]) for k, (c, n, a_, b_) in enumerate(Hc[1:-1])], .0125, 7, 'ash', caps='01', den=.8))
    if not L:
        for i in PIN:
            Sg = A(S[i]); m = Sg.mean(0); w = unit(A(S[i + 1]).mean(0) - A(S[i - 1]).mean(0)); from scipy.spatial import ConvexHull; n = unit(np.cross((0, 1, 0), w)); uv = np.c_[(Sg - m) @ n, (Sg - m)[:, 1]]; H = uv[ConvexHull(uv).vertices]; H = np.vstack([H, H[:1]]); K = [m + n * u + A([0, 1., 0]) * v for u, v in H]
            G.add(loft(f'hstrap{i}', [[p + (p - m) * kk + w * z for z, kk in ((-.014, -.02), (.014, -.02), (.014, .05), (-.014, .05))] for p in K], 'leather', closed=True, crease=60))
        for s, nm in ((1, 'l'), (-1, 'r')):              # hood irons folded back from their pivot
            pv = A([s * .556, 1.10, .60]); G.add(lathe('hpiv', pv - A([s * .024, 0, 0]), (s, 0, 0), [(0, .022), (.018, .020), (.034, .016), (.040, .008)], 10, 'brass', caps='1'), uniq=None if s > 0 else False)
            for i, (z, y, x) in enumerate(((.46, 1.375, .600), (.34, 1.300, .606))): e = A([s * x, y, z]); G.add(loft(f'bow{i}{nm}', [rect(pv + A([s * (.004 + .009 * i), 0, 0]), (1, 0, 0), unit(np.cross((1, 0, 0), e - pv)), .007, .022), rect(e, (1, 0, 0), unit(np.cross((1, 0, 0), e - pv)), .008, .024)], 'iron', caps='01'))
    # ---- behind: dickey lid handle and hinges, luggage irons with a wicker hamper, tail lamp
    if not L:
        G.add(tube('dhand', [(-.05, .985, -.247), (-.045, 1.004, -.250), (.045, 1.004, -.250), (.05, .985, -.247)], .0055, 6, 'brass'))
        for s in (1, -1): G.add(tube('rackl', [(s * .355, .585, -.38), (s * .375, .640, -.47), (s * .375, .640, -.80), (s * .375, .715, -.815)], .0115, 7, 'iron', caps='1'), uniq=None if s > 0 else False)
        for i, (y, z) in enumerate(((.648, -.49), (.648, -.60), (.648, -.71), (.648, -.79), (.712, -.815))): G.add(tube('rackx', [(-.385, y, z), (.385, y, z)], .0095, 6, 'iron', caps='01'), uniq=i == 0)
        for x in (-1, 1):
            for z in (-1, 1): G.add(box('tcorn', (min(x * .287, x * .330), .8305, min(-.635 + z * .108, -.635 + z * .1435)), (max(x * .287, x * .330), .866, max(-.635 + z * .108, -.635 + z * .1435)), 1, 'brass', caps='1'), uniq=x > 0 and z > 0); G.add(box('tcorb', (min(x * .285, x * .3245), .665, min(-.635 + z * .10, -.635 + z * .1385)), (max(x * .285, x * .3245), .705, max(-.635 + z * .10, -.635 + z * .1385)), 1, 'brass', caps='01'), uniq=x > 0 and z > 0)
        G.add(box('tlock', (-.028, .800, -.788), (.028, .862, -.772), 1, 'brass', caps='01'))
        for i, x in enumerate((-.16, .17)): y1 = .915; G.add(loft(f'hst{i}', [[(x + a, *q) for a, q in ((-.013, p), (.013, p), (.013, o), (-.013, o))] for p, o in (((.645, -.496), (.645, -.490)), ((.872, -.490), (.876, -.483)), ((.890, -.510), (.898, -.506)), ((.8965, -.635), (.903, -.635)), ((.890, -.760), (.898, -.764)), ((.872, -.780), (.876, -.787)), ((.645, -.774), (.645, -.780)))], 'leather', crease=50))
        tl = Geo(); tl.add(box('tlamp', (-.036, -.05, -.03), (.036, .05, .03), 1, 'brass', caps='01')); tl.add(lathe('tlch', (0, .05, 0), (0, 1, 0), [(0, .024), (.014, .022), (.017, .029), (.028, .012)], 8, 'brass', caps='1')); tl.add(lathe('tlr', (0, 0, -.030), (0, 0, -1), [(0, .028), (.010, .027), (.010, .022)], 12, 'brass')); tl.add(lathe('tleye', (0, 0, -.032), (0, 0, -1), [(0, .024), (.002, .023)], 12, 'redeye', caps='1', skip=range(12))); G.add(tl, ry(0), (-.40, .80, -.44)); G.add(tube('tlbr', [(-.355, .77, -.37), (-.40, .735, -.40), (-.40, .75, -.44)], .008, 6, 'iron'))
    hp = [[(sx_ * (.320 + k), y, z) for sx_, z in ((-1, -.500 + k), (1, -.500 + k), (1, -.770 - k), (-1, -.770 - k))] for y, k in ((.662, -.008), (.667, 0), (.72, .0), (.829, .0), (.830, .006), (.860, .006), (.884, -.002), (.896, -.03))]
    G.add(loft('hamper', hp, 'trunk', caps='1', crease=30, den=1.0, lod=([0, 5, 7], 1)))
    # ---- a rug left folded on the passenger's side
    if not L:
        rg = []; X = np.linspace(.09, .43, 9); 
        for i, x in enumerate(X): e = .010 * math.sin(i * 1.3); q = .008 * math.sin(i * 2.1 + 1); rg.append([(x, 1.012, .40 + e), (x, 1.016, .74 + e), (x, 1.040 + q, .762 + e), (x + .004, 1.066 + q, .742 + e), (x + .003, 1.076 + q * .5, .58), (x + .002, 1.072, .41 - e), (x, 1.045, .388 - e)])
        G.add(loft('rug', rg, 'wool', smooth=False, crease=60, caps='01', den=.9), ry(.10), (-.05, .003, .03))
    # ---- engine stays hidden, everything else goes through the culling
    parts[ID] = (G, (0, 0, 0)); parts['_glass'] = (GL, (0, 0, 0)); return setout(parts)

# ---------------------------------------------------------------- painters: what each part is, and what has happened to it
def lum_(k, u, v, m=1.): a = D.tx(k, u, v, m); return a / D.SC[k].mean((0, 1))
def ix(c):
    """where a texel lies in the sheet's own rows and columns"""
    C = c.c; u = C['w'] - c.U if C['fl'] else c.U; return np.interp(u, C['lu'], np.arange(len(C['lu']))), np.interp(c.V, C['lw'], np.arange(len(C['lw'])))
def line(d, w, k=.0025): return np.clip((w - abs(d)) / k + .5, 0, 1)
def dents(c, n, r=(.010, .035), a=.03):
    for _ in range(max(1, n // 2)): u, v, q, k, t = c.rnd.random() * c.w, c.rnd.random() * c.H, c.rnd.uniform(*r) * 1.5, c.rnd.uniform(.35, .8), c.rnd.random() * 3; x, y = c.U - u, c.V - v; x, y = (x * math.cos(t) + y * math.sin(t)) / q, (y * math.cos(t) - x * math.sin(t)) / q / k; c.h -= q * a * np.exp(-(x * x + y * y) * (1 + .3 * nz(2, c.U, c.V, .2)))
D.Cv.dings = dents
def door(c, x0, x1, y0, y1, r, amt):
    """gap round a framed door with rounded lower corners, a half-round bead beside it, and a thin hand-drawn line inside"""
    zc, yc, hz, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2; dx, dy = abs(c.Z - zc) - hz + r, (yc - c.Y) - hy + r; d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r
    g = line(d, .0022, .003); c.void = np.maximum(c.void, .9 * g * amt); c.h -= .004 * g * amt; c.h += .0045 * np.sqrt(np.clip(1 - ((d - .013) / .008) ** 2, 0, 1)); c.wear += .22 * ss(.012, .0, abs(d)) * amt; c.dustx += .3 * ss(.02, .0, abs(d - .004)); c.stripe = np.maximum(c.stripe, line(d + .026, .0016, .003)); return d
def hands(c, z, y, r, a=1.): c.touch = np.maximum(c.touch, a * np.exp(-((c.Z - z) ** 2 + (c.Y - y) ** 2) / r ** 2))
def p_tub(c):
    s = c.X > 0; keep = c.dustx.copy(); h0, v0, w0, d0, s0 = [getattr(c, k).copy() for k in ('h', 'void', 'wear', 'dustx', 'stripe')]
    front = c.Z > .92; door(c, 1.045, 1.475, .665, 1.6, .085, np.where(s, 1., .45))
    for k, o in zip(('h', 'void', 'wear', 'dustx', 'stripe'), (h0, v0, w0, d0, s0)): setattr(c, k, np.where(front, getattr(c, k), o))
    seat = ss(.90, .86, c.Z); c.h += .005 * np.sqrt(np.clip(1 - ((c.Y - .985) / .009) ** 2, 0, 1)) * seat; c.stripe = np.maximum(c.stripe, line(c.Y - .958, .0016, .003) * seat); c.stripe = np.maximum(c.stripe, line(c.Y - .690, .0016, .003) * seat * (c.Z > .30))
    hands(c, 1.42, 1.09, .10); hands(c, 1.10, 1.09, .13, .8); c.dings(7, (.012, .05)); c.bolt(c.Z, c.Y, [(z, .640) for z in np.arange(-.2, 1.56, .085)], .0052, .0028); c.bolt(c.Z, c.Y, [(1.535, y) for y in np.arange(.70, 1.08, .075)], .0052, .0028); g_ = line(c.Z - 1.512, .0012, .002) + line(c.Z - .40, .0012, .002) * (c.Y < .95); c.void = np.maximum(c.void, .7 * np.clip(g_, 0, 1)); c.h -= .002 * np.clip(g_, 0, 1); c.h += .0003 * sm(1, c.U, c.V, 1.6); c.wear += .10 * ss(1.06, 1.10, c.Y) * front
    c.scr += s * ss(.12, .0, abs(c.Y - .72)) * front                      # boots scuff the sill
def p_tail_(c):
    top = ss(.35, .75, c.ny); r = .09; dx, dz = abs(c.X) - .27 + r, abs(c.Z + .10) - .175 + r; d = np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(dx, dz), 0) - r; g = line(d, .002, .003) * (c.ny > .2)
    c.void = np.maximum(c.void, .85 * g); c.h -= .004 * g; c.wear += .15 * ss(.012, 0, abs(d)) * (c.ny > .2); c.dustx += .25 * ss(.02, 0, abs(d)) * (c.ny > .2); c.stripe = np.maximum(c.stripe, line(c.Y - .88 - .12 * (c.Z), .0016, .003) * (abs(c.nx) > .5)); c.dings(6, (.012, .05)); c.h += .0003 * sm(2, c.U, c.V, 1.5); c.touch = np.maximum(c.touch, .8 * np.exp(-((c.X / .12) ** 2 + ((c.Z + .25) / .05) ** 2)) * top)
def p_scuttle(c): c.dings(4, (.01, .03)); c.h += .0003 * sm(1, c.U, c.V, 1.4); c.stripe = np.maximum(c.stripe, line(c.Z - 1.615, .0016, .003)); c.stripe = np.maximum(c.stripe, line(c.Y - .700, .0016, .003)); m = ss(.010, .006, abs(c.Z - 1.978)); c.h += .003 * m; c.bolt(c.Z, c.Y, [(1.978, y) for y in (.72, .86, 1.0)] , .006, .004, abs(c.nx) > .7); c.wear += .2 * m
def p_bside(c):
    t = (c.Z - 2.10) / .040; k = np.floor(t); fr = t - k; on = c.m(c.Z, 2.10, 2.10 + 11 * .040, c.Y, .77, .985, .004) * c.m(fr, .08, .92, c.Y, .775, .98, .03)
    c.h += on * .010 * ss(.0, .30, fr) * ss(1.0, .72, fr); c.void = np.maximum(c.void, on * .92 * ss(.70, .78, fr) * ss(.96, .90, fr)); c.dustx += .35 * on * ss(.55, .1, fr); c.wear += .10 * on; c.stripe = np.maximum(c.stripe, line(np.maximum(abs(c.Z - 2.32) - .285, abs(c.Y - .87) - .150), .0016, .003)); c.oil += .30 * ss(.72, .66, c.Y) * ss(0, 1.2, nz(3, c.U, c.V, .4)); c.dings(3); c.bolt(c.Z, c.Y, [(z, y) for y in (.690, 1.035) for z in np.arange(2.02, 2.70, .083)] + [(z, y) for z in (2.02, 2.683) for y in (.775, .86, .945)], .0052, .0028)
    hands(c, 2.42, 1.06, .05, .8); hands(c, 2.12, 1.06, .05, .8); c.wear += .12 * ss(1.06, 1.08, c.Y)
def p_btop(c): c.dings(4, (.012, .04)); c.h += .0003 * sm(1, c.U + c.o[0], c.V, 1.5); c.wear += .16 * ss(.02, 0, np.minimum(c.Z - 1.985, 2.715 - c.Z)); c.bolt(c.Z, abs(c.X), [(z, .030) for z in np.arange(2.02, 2.70, .083)], .0048, .0026); c.touch = np.maximum(c.touch, .9 * np.exp(-((c.Z - 2.35) / .10) ** 2) * ss(.10, .0, abs(abs(c.X) - .22))); c.scr += .5 * ss(.03, .0, abs(c.Z - 2.60))
def p_wing(c):
    x = abs(c.X); fr = c.Z.mean() > 1.2; zc = ZF if fr else ZR; edge = .775 if fr else .750; c.h += .0035 * np.sqrt(np.clip(1 - ((x - edge + .012) / .008) ** 2, 0, 1)); c.h += .0005 * sm(1, c.U + c.o[0], c.V, 2.2); c.dings(4, (.015, .05)); c.wear += .22 * ss(.018, .0, abs(x - edge)) + .10 * ss(1., 2., nz(3, c.U, c.V, .9)); c.scr += .4 * ss(.70, .75, x)
    a = np.degrees(np.arctan2(c.Y - YC, c.Z - zc)); [c.bolt(x, a / 57.3 * .5, [(q, g / 57.3 * .5) for q in ((.60, .70) if fr else (.57, .68))], .0055, .0022) for g in ((66, 122) if fr else (60, 135))]; c.mud += .22 * ss(.60, .42, c.Y); c.scr += .25
def p_fxleaf(c): c.oil += .25 * ss(-.4, 1., nz(1, c.U, c.V, .3)); c.rust += .20; c.dustx += .10; c.steel += .12
def p_fxapron(c): c.low = .16 + .30 * ss(.57, .47, c.Y); c.dings(3, (.012, .03)); c.wear += .08
def p_fxstrip(c): c.wear += .30; c.dustx += .12
def p_tubsill(c): c.wear += .10; c.low *= .5
def p_fxname(c): c.low *= 0; c.touch += .5; c.wear += .2
def p_fxcrank(c): c.low *= .4; c.steel += .22; c.oil += .15
def p_fxgrip(c): c.low *= 0; c.wear += .45
def p_fxaxle(c): c.low *= .55; c.mud += .10; c.oil += .3 * ss(.5, .57, abs(c.X))
def p_wbead(c): c.wear += .30; c.scr += .4
def p_quad(c): c.wear += .2; c.steel += .25; c.oil += .15
def p_crankp(c): c.wear += .2; c.low *= .4
p_crbolt = p_crank = lambda c: None
def p_lampr(c): p_lamp(c)
def p_wingu(c): c.mud += .85
def p_valance(c): c.low = ss(.64, .41, c.Y) * (.34 + .05 * nz(1, c.Z, c.Y, .4)); c.mud += .12 * ss(.50, .40, c.Y); c.h += .001 * sm(1, c.U, c.V, 1.); c.bolt(c.Z, c.Y, [(z, .615) for z in np.arange(.98, 1.86, .11)], .007, .004)
def p_board(c):
    up = c.ny > .7; x = abs(c.X); t = (x - .52) / .016; rib = c.m(x, .525, .762, c.Z, .965, 1.795, .003); c.h += up * rib * .0032 * np.sqrt(np.clip(1 - ((t % 1 - .5) * 2.4) ** 2, 0, 1)); c.over += [('board', up * rib), ('brass', np.clip(1 - rib, 0, 1) * ((x > .757) | (abs(c.Z - 1.38) > .41)) * up), ('brass', (abs(c.ny) < .5) * 1.)]
    tread = up * np.exp(-((c.Z - (1.24 if c.X.mean() > 0 else 1.05)) / .10) ** 2); c.steel += .4 * tread; c.touch += .5 * tread; c.mud += .30 * up * rib * ss(-.3, 1.1, nz(2, c.U, c.V, .6)) * (1 - .4 * tread) + .5 * (c.ny < -.5); c.wear += .2 * tread + .15 * (~up)
    if 1: c.bolt(x, c.Z, [(q, z) for q in (.514, .768) for z in np.arange(1.0, 1.8, .15)], .006, .003, up)
def wheelpos(c): f = c.Z.mean() > 1.2; zc = ZF if f else ZR; c.low = .20 + .22 * ss(-1., 2., nz(3, c.U, c.V, .45) + .5 * nz(1, c.U, c.V, .16)); c.flat = True; return np.hypot(c.Y - YC, c.Z - zc), np.arctan2(c.Z - zc, c.Y - YC), abs(c.X) - (XF if f else XR)
def p_tyre(c):
    r, a, x = wheelpos(c); s = a * R; tr = ss(R - .020, R - .009, r); side = ss(R - .026, R - .040, r); c.h += tr * (.0036 * (np.cos((s / .0220 + (abs(x) / .011) * .5) * 2 * math.pi) > -.2) * (abs(x) > .010) - .0025 * line(abs(x) - .010, .0018) + .0008 * nz(1, c.U, c.V, .3)); c.wear += .5 * tr * ss(.024, .0, abs(x))
    for q in (.046, .062, .066): c.h += .0012 * line(r - (R - q), .0012, .0015)
    c.dustx += .16 * side * ss(-.6, 1.2, nz(1, c.U, c.V, .5)) + .50 * tr - .42 * tr * ss(.0, 1., -np.cos((s / .0220 + (abs(x) / .011) * .5) * 2 * math.pi) - .2); c.mud += .24 * tr + .12 * side * ss(-.2, 1.2, nz(2, c.U, c.V, .7))
    for i in range(14): t = c.rnd.uniform(-3.14, 3.14); rr = R - c.rnd.uniform(.02, .06); d = np.hypot(((a - t + math.pi) % (2 * math.pi) - math.pi) * R / 2, r - rr) / c.rnd.uniform(.003, .008); c.h -= .0015 * ss(1.2, .3, d)
def p_spare(c): r = np.hypot(c.Y - .786, c.Z - 1.575); x = c.X + .672; c.dustx += .10 * ss(.374, .39, r); c.wear += .1; c.h += .0040 * (np.cos((c.U / .0220 + abs(x) / .011 * .5) * 2 * math.pi) > -.2) * (abs(x) > .010) * ss(.374, .386, r); c.low *= .5; [c.h.__iadd__(.0012 * line(r - q, .0012, .0015)) for q in (.350, .362)]
def p_rim(c): r, a, x = wheelpos(c); c.wear += .12 + .2 * ss(R - .080, R - .076, r); c.scr += .3; c.mud += .10 * ss(0, 1.3, nz(2, c.U, c.V, .5)); [c.bolt(a * R, r, [(t * R, R - .100)], .006, .003) for t in (np.arange(12) - 5.5) * math.pi / 6]
def p_fel(c):
    r, a, x = wheelpos(c); f = abs(c.nx) > .6
    k_ = np.floor((a + math.pi) / (math.pi / 3)); c.tone *= 1 + .10 * np.sin(k_ * 7.3 + 1.1)
    for t in (np.arange(6) - 2.5) * math.pi / 3: d = ((a - t + math.pi) % (2 * math.pi) - math.pi) * R; g = line(d, .0009, .002); c.void = np.maximum(c.void, .8 * g); c.h -= .002 * g; c.bolt(d, r, [(-.026, R - .118)], .0050, .003, f)
    c.wear += .10 + .15 * ss(.6, 1.6, nz(3, c.U, c.V, .5)); c.mud += .10 * ss(-.2, 1.2, nz(2, c.U, c.V, .5)); c.dustx += .16 * ss(R - .126, R - .140, r) + .14 * ss(R - .108, R - .098, r)
def p_spoke(c): r, a, x = wheelpos(c); c.tone *= 1 + float(np.clip(c.rnd.normal(0, .13), -.2, .2)); c.tone *= 1 - .22 * ss(.16, .10, r); c.wear += .10 + .15 * c.rnd.random(); c.mud += .10 * ss(.18, .30, r) * ss(-.4, 1, nz(2, c.U, c.V, .4)); c.oil += .55 * ss(.150, .100, r); c.dustx += .25 * ss(.255, .285, r)
def p_hub(c): r, a, x = wheelpos(c); cap = ss(.057, .053, r) * (x > .055); c.over.append(('iron', cap)); c.steel += .55 * cap; c.low *= .6; c.void = np.maximum(c.void, .5 * line(r - .068, .004, .004)); c.oil += .9 * ss(-.7, .5, nz(1, c.U, c.V, .2)) * ss(.095, .062, r) * (1 - .55 * cap) ; c.wear += .25 * cap; c.dustx += .16 + .18 * ss(.080, .100, r) - .06 * cap; c.rust += .15 * cap; c.mud += .12
def p_hbolt(c): wheelpos(c); c.steel += .4; c.oil += .3
def p_valve(c): wheelpos(c)
def p_drum(c): r, a, x = wheelpos(c); c.rust += .4; c.mud += .2; c.steel += .3 * ss(.13, .15, r)
def p_fhub(c): wheelpos(c); c.oil += .5; c.mud += .15
def p_rail(c): S = abs(c.nx) > .7; c.bolt(c.Z, c.Y, [(z + d, .57 + e) for z in (-.38, .30, 1.05, 1.68, 1.98) for d in (-.02, .02) for e in (-.02, .02)], .008, .005, S); c.mud += .16; c.oil += .25 * ss(1.9, 2.2, c.Z) * ss(-.4, 1, nz(1, c.U, c.V, .5)); c.wear += .1
def leaf(c): f = c.Z.mean() > 1.2; q = (c.Z - (ZF if f else ZR)) / (.43 if f else .50); d = ((.462 if f else .470) + ((.505 if f else .535) - (.462 if f else .470)) * q * q + .005 - c.Y) / .0085; t = d % 1; S = abs(c.nx) > .7; g = S * ss(.18, .05, np.minimum(t, 1 - t)); c.h -= .0025 * g; c.void = np.maximum(c.void, .6 * g); c.oil += .4 * ss(-.5, 1, nz(1, c.U, c.V, .4)); c.rust += .25; c.mud += .18
p_spring = leaf
def p_axler(c): c.oil += .5 * np.exp(-(c.X / .2) ** 2); c.mud += .25; c.bolt(c.X * 2, np.arctan2(c.Y - YC, c.Z - ZR) * .13, [(0, t * .13) for t in np.arange(-3, 3.2, .52)], .010, .006)
def p_sump(c): c.oil += .9 * ss(-1., .5, nz(1, c.U, c.V, .5)); c.dustx += .1
p_gear = p_block = p_shaft = p_under = p_crankb = p_sump
def p_manif(c): c.rust += .85
p_muff = p_tailp = p_manif
def p_tail(c): c.rust += .8 ; c.steel += .1
def p_lamp(c): c.dings(4, (.006, .018)); r = np.hypot(abs(c.X) - .448, c.Y - 1.01); c.wear += .10; c.touch = np.maximum(c.touch, .7 * ss(.1, .9, nz(1, c.U, c.V, .4)) * ss(3.00, 3.02, c.Z)); c.h += .0015 * line(c.U - .055, .003)
def p_chim(c): c.soot += .8 * ss(1.10, 1.16, c.Y); c.void = np.maximum(c.void, .9 * (abs((np.arctan2(c.X - c.X.mean(), c.Z - c.Z.mean()) / math.pi * 8) % 1 - .5) < .22) * c.m(c.Y, 1.095, 1.110, c.U, -9, 9, .003))
def p_slch(c): c.soot += .7 * ss(1.21, 1.26, c.Y)
def p_slbody(c):
    z = c.Z - 1.93; c.dings(2, (.005, .012)); s = abs(c.nx) > .7; m = s * c.m(z, -.026, .026, c.Y, 1.106, 1.166, .003); c.over.append(('lampglass', m)); c.h -= .002 * m
def p_mirror(c): r = np.hypot(abs(c.X) - .448, c.Y - 1.01); c.tone *= 1 - .22 * ss(.03, .0, r) - .10 * ss(.080, .092, r); c.tone *= 1 - .9 * ss(.016, .010, r)
def p_radsh(c): c.dings(5, (.008, .02)); c.dustx += .1 * ss(.9, .65, c.Y); c.touch = np.maximum(c.touch, .7 * ss(1.18, 1.23, c.Y) * ss(.2, .0, abs(c.X))); c.bolt(c.X, c.Y, [(x, .64) for x in (-.2, -.07, .07, .2)], .006, .003, c.nz > .6); c.wear += .10
def p_radcap(c): c.touch += .8; c.wear += .2; c.h += .0016 * (np.sin(np.arctan2(c.X, c.Z - 2.77) * 24) > 0) * c.m(c.Y, 1.268, 1.280, c.U, -9, 9, .002)
def p_tank(c): c.dings(2, (.006, .015)); c.wear += .05
def p_core(c): y = c.Y; f = abs((y / .0065) % 1 - .5) * 2; c.void = .55 + .35 * ss(.3, .8, f); c.h += .001 * f
def p_rtube(c): f = abs((c.Y / .0065) % 1 - .5) * 2; c.h += .0016 * f; c.tone *= .72 + .40 * f; c.dustx += .25 * ss(-.3, 1.3, nz(2, c.X * 3, c.Y, .5)); c.tone *= 1 + .10 * nz(1, c.X * 2, c.Y, .4) + c.rnd.normal(0, .05); c.mud += .10 * ss(.85, .65, y_(c))
def y_(c): return c.Y
def p_dash(c):
    f = c.nz < 0; c.touch = np.maximum(c.touch, .5 * np.exp(-(((c.X + .38) / .07) ** 2 + ((c.Y - 1.10) / .06) ** 2)) + .4 * np.exp(-((c.X - .15) / .10) ** 2 - ((c.Y - 1.15) / .06) ** 2)); d = c.Y - 1.018; c.h += .002 * line(d, .006); c.bolt(c.X, c.Y, [(x, 1.03) for x in np.linspace(-.42, .42, 7)], .005, .001); c.oil += .5 * np.exp(-((c.X - .15) / .06) ** 2) * ss(1.11, 1.06, c.Y)
p_dash_ = p_dash
def p_wsfoot_(c): c.wear += .12; c.bolt(c.X, c.Y, [(x, 1.300) for x in np.linspace(-.42, .42, 7)], .005, .001)
def p_floor(c): c.planks(c.X, c.Z, [-.36, -.24, -.12, 0, .12, .24, .36], .004); m = c.m(c.Z, .98, 1.52, c.X, -.40, .40, .006); c.over.append(('mat', m)); c.h += .003 * m; c.dustx += .18; c.mud += .30 * np.exp(-((abs(c.X) - .24) / .10) ** 2 - ((c.Z - 1.42) / .15) ** 2) * ss(-.6, .8, nz(2, c.U, c.V, .5)); c.low *= 0
def p_scutin(c): c.tone *= .55; c.low *= 0
def p_tubin(c): c.low *= 0; c.h += .001 * nz(1, c.U, c.V, .4)
def tufts(c, bu, d=2.):
    u, v = ix(c); return u, v
def p_cushion(c):
    c.low *= 0; u, v = ix(c); u = u * .375; v = v * .5; b = v - 4; top = ss(-.3, .1, b); p, q = (u + b) / 2, (u - b) / 2; dp, dq = abs(p - np.round(p)), abs(q - np.round(q)); cr = np.minimum(dp, dq); c.h += .009 * top * (np.abs(np.sin(math.pi * p) * np.sin(math.pi * q)) ** .45); c.h -= .002 * top * ss(.05, .0, cr); c.dustx += .10 * top * ss(.05, .0, cr); c.tone *= 1 - .45 * top * ss(.14, 0., cr)
    k = top * ss(.085, .06, np.hypot(dp, dq)); c.h += .003 * k; c.wear += .35 * np.exp(-((c.X + .25) / .15) ** 2 - ((c.Z - .60) / .20) ** 2) + .14 * np.exp(-((c.X - .26) / .16) ** 2 - ((c.Z - .55) / .2) ** 2) + .20 * ss(.86, .90, c.Z) * ss(.94, 1., c.Y); pipe = ss(.010, .004, abs(c.Y - .945)) * (c.Z > .87); c.h += .004 * pipe; c.wear += .2 * pipe
    folds(c, .0016)
def folds(c, a): n = nz(2, c.U + .02 * nz(3, c.U, c.V, .4), c.V, .22); c.h -= a * ss(.12, .0, abs(n)) * ss(-.6, 1., nz(1, c.U, c.V, .6))
def p_squab(c): c.low *= 0; u, v = ix(c); f = np.abs(np.sin(math.pi * u / 6)); c.tone *= 1 - .45 * ss(.25, .0, f); c.h += .006 * f ** .5; c.dustx += .06 * ss(.2, 0, f); c.wear += .10; folds(c, .0010)
def p_backsq(c):
    c.low *= 0; u, v = ix(c); u, v = u / 3, v / 3; p, q = (u + v) / 2, (u - v) / 2; dp, dq = abs(p - np.round(p)), abs(q - np.round(q)); cr = np.minimum(dp, dq); c.h += .008 * np.abs(np.sin(math.pi * p) * np.sin(math.pi * q)) ** .45; c.dustx += .06 * ss(.05, 0, cr); c.tone *= 1 - .50 * ss(.13, 0., cr); k = ss(.085, .06, np.hypot(dp, dq)); c.h += .003 * k; c.wear += .34 * np.exp(-((c.X + .25) / .16) ** 2 - ((c.Y - 1.20) / .12) ** 2) + .10 * ss(1.36, 1.42, c.Y) + .04; folds(c, .0012)
def p_backroll(c): c.low *= 0; c.wear += .22; folds(c, .0012)
def p_roll(c): c.low *= 0; folds(c, .0014); c.wear += .10 + .35 * np.exp(-((c.Z - 1.15) / .18) ** 2) + .15 * ss(1.0, .5, c.Z) * ss(-.2, 1.2, nz(3, c.U, c.V, .5)); c.h += .001 * np.sin(c.U / .018 * 2 * math.pi) * line(c.V - c.H * .30, .003) - .002 * line(c.V - c.H * .32, .0015)
def p_hood(c):
    v = c.V / c.H * 2 * math.pi; n = nz(1, c.U, c.V, 2.6, 5.); q = v * 5.5 + .55 * n + .5 * np.sin(c.U * 3.1); c.h += .0065 * np.abs(np.sin(q)) ** .45 + .0025 * np.abs(np.sin(q * 2.3 + .9)) ** .5; c.void = np.maximum(c.void, .55 * ss(.16, .02, np.abs(np.sin(q))))
    for k in (5, 16, 27): d = c.U - (c.c['w'] * (32 - k) / 32); c.h += .0035 * np.sin(v * 9 + d * 22) * np.exp(-(abs(d) / .10) ** 1.3); c.wear += .15 * np.exp(-(d / .05) ** 2)
    c.h += .0010 * nz(4, c.U, c.V, .30); c.tone *= 1 + .05 * nz(3, c.U, c.V, .6); c.dustx += .03; c.low *= .3; c.wear += .2 * ss(.4, 1.6, nz(5, c.U, c.V, .4))
def p_strap(c): c.low *= .5; c.wear += .30 + .2 * c.rnd.random(); c.h -= .001 * line(np.minimum(abs(c.V), abs(c.H - c.V)) - .004, .001)
p_hstrap = p_tstrap = p_hst = p_spst = p_trst = p_straps = p_strapt = p_strap
def p_tool(c): c.low *= .55; f = abs(c.nx) > .7; c.wear += .15; c.dings(3, (.008, .02)); c.bolt(c.Z, c.Y, [(z, y) for z in (1.375, 1.725) for y in (.42, .48, .54)], .006, .003, f); c.scr += .4
def p_toollid(c): c.low *= .6; c.wear += .18; c.scr += .5
def p_gen(c): c.low *= .45; c.dings(4, (.006, .016)); c.wear += .05; c.soot += .25 * ss(.52, .42, c.Y); c.touch += .4 * ss(.62, .66, c.Y)
def p_genp(c): c.dustx += .2
def p_horn(c): c.dings(2, (.005, .012)); c.wear += .12
def p_hornm(c): c.soot += .4 * ss(1.24, 1.18, c.Z)
def p_bulb(c): c.touch += .7; c.low *= 0
def p_lev(c): c.touch += .7 * ss(.8, 1.0, c.Y); c.steel += .10 + .5 * ss(.8, 1.05, c.Y); c.wear += .1
def p_knob(c): c.touch += 1.; c.low *= 0
def p_swrim(c): c.low *= 0; d = c.c['w']; c.wear += .30 + .08 * nz(1, c.U, c.V, 2.); c.touch += .9; [c.__setattr__('void', np.maximum(c.void, .5 * line(c.U - d * q, .0006, .0012))) for q in (.12, .45, .80)]
def p_swhub(c): c.low *= 0; c.touch += .5
p_sspk = p_slev = p_swhub
def p_dfa(c):
    x, y = (c.X - c.X.mean()) / .043, (c.Y - c.Y.mean()) / .043; r = np.hypot(x, y); a = np.arctan2(x, -y); n = 10 if '1' else 8; t = (a / (2 * math.pi / 12)) % 1; tick = (abs(t - .5) > .5 - .07 / np.maximum(r, .2)) * (r > .70) * (r < .88) * (y < .75); c.tint = c.tint * (1 - .85 * tick[..., None]); w = -.9; px, py = math.sin(w), -math.cos(w) * -1; d = abs(x * py - y * px); hand = (d < .045) * (x * px + y * py > -.15) * (r < .72); c.tint = c.tint * (1 - .9 * hand[..., None]); c.tint = c.tint * (1 - .8 * ss(.12, .10, r))[..., None]
def p_dfb(c): x, y = (c.X - c.X.mean()) / .030, (c.Y - c.Y.mean()) / .030; r = np.hypot(x, y); a = np.arctan2(x, -y); t = (a / (2 * math.pi / 12)) % 1; c.tint = c.tint * (1 - .85 * ((abs(t - .5) > .42) * (r > .68) * (r < .88)))[..., None]; hand = ((abs(x + .15 * y) < .05) * (y < .1) * (y > -.6)) | ((abs(y - .2 * x) < .05) * (x > -.1) * (x < .45)); c.tint = c.tint * (1 - .9 * hand)[..., None]
def p_oilg(c): c.over.append(('lampglass', c.m(c.Y, 1.128, 1.155, c.U, -9, 9, .002))); c.oil += .5 * ss(1.128, 1.12, c.Y)
def p_ped(c): c.steel += .5 * (c.nz < 0); c.dustx += .3; c.low *= 0
def p_pedp(c): p_ped(c); c.h += .002 * (np.sin(c.X / .010 * 2 * math.pi) > .2) * (c.nz < -.3)
def p_hamper(c): c.wear += .10; c.void = np.maximum(c.void, .8 * line(c.Y - .8295, .0014, .002)); c.scr += .4; c.dustx += .06 * ss(.6, .9, c.ny); [c.h.__iadd__(.0025 * line(c.X - x, .016, .003)) for x in (-.24, 0., .24)]
def p_rug(c): p = lambda t, w: line((t / .115) % 1 - .5, w, .02); c.low *= 0; x, z = c.X, c.Z + c.Y; c.tint = c.tint * (1 - .42 * p(x, .10))[..., None]; c.tint = c.tint * (1 - .42 * p(z, .10))[..., None]; g = np.maximum(p(x + .057, .022), p(z + .057, .022)); c.tint = c.tint * (1 + g[..., None] * (A([1.35, 1.0, .75]) - 1)); c.h += .003 * sm(1, c.U, c.V, .8) + .0010 * (np.sin(c.U / .006 * 2 * math.pi) * np.sin(c.V / .006 * 2 * math.pi)); fr = 0
def p_wsf(c): c.touch += .25; c.low *= .3
def p_troll(c): c.h += .002 * nz(1, c.U, c.V, .4); c.tone *= .9

def plate(c):
    """black enamel, figures painted by hand with a flat brush: an invented number, read from outside at either end"""
    from PIL import ImageDraw; from scipy.ndimage import map_coordinates
    x = c.X * (1 if c.Z.mean() > 0 else -1); y = c.Y; w, h = 1200, 330; im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); rr = np.random.default_rng(8)
    F = {'4': [[(.70, 1.), (.10, .36), (.98, .37)], [(.70, .80), (.71, .0)]], '6': [[(.84, .93), (.56, 1.), (.22, .74), (.10, .34), (.28, .03), (.62, .0), (.88, .24), (.76, .52), (.44, .58), (.16, .40)]], '8': [[(.52, .54), (.18, .74), (.30, .98), (.66, 1.), (.80, .76), (.48, .52), (.14, .28), (.24, .02), (.70, .0), (.90, .24), (.56, .52)]], '2': [[(.14, .74), (.32, .99), (.66, .98), (.82, .72), (.52, .36), (.12, .02), (.92, .04)]], '7': [[(.10, .95), (.90, .97), (.58, .50), (.40, .0)]], '-': [[(.10, .47), (.62, .50)]]}
    x0 = 96
    for ch in '46-827':
        W = 104 if ch == '-' else 176; dy = rr.normal(0, 5); sl = rr.normal(.07, .015); sc = rr.normal(1, .03)
        for st in F[ch]:
            P = A(st); P = P + rr.normal(0, .012, P.shape); k = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.linspace(0, k[-1], 160); q = np.c_[np.interp(t, k, P[:, 0]), np.interp(t, k, P[:, 1])] if ch in '47-' else PI(k, P)(t); X_ = x0 + (W - 34) * q[:, 0] + sl * 190 * q[:, 1]; Y_ = 268 + dy - 200 * sc * q[:, 1]
            v = np.gradient(np.c_[X_, Y_], axis=0); ang = np.arctan2(v[:, 1], v[:, 0]); rad = 13 + 6.5 * np.abs(np.sin(ang + .35)) + gaussian_filter(rr.normal(0, 7, 160), 9); f = t / t[-1]; rad *= 1 - .18 * ss(.85, 1., f)
            for a, b, q_ in zip(X_, Y_, rad): d.ellipse((a - q_, b - q_, a + q_, b + q_), fill=255)
        x0 += W
    E = [(18, 20), (w - 20, 15), (w - 16, h - 19), (15, h - 15), (18, 20)]; d.line(E, fill=215, width=8)
    n = np.asarray(im, float) / 255; ny, nx = np.mgrid[0:h, 0:w]; wear = D.fb(1200, 91, 12, 90, .8)[:h, :w]; fine = D.fb(1200, 92, 60, 300, .5)[:h, :w]; n = n * (.90 + .05 * fine) * (1 - .85 * ss(1.7, 2.1, wear + .3 * fine)); n = gaussian_filter(n, 1.6)
    H = c.Y.max() - c.Y.min(); X = c.X.max() - c.X.min()
    if X < .1: return np.zeros(c.U.shape)
    u = (x - x.min()) / X * (w - 1); v = (c.Y.max() - y) / max(H, 1e-3) * (h - 1); return map_coordinates(n, [v, u], order=1) * (abs(c.nz) > .6) * (c.nz * (1 if c.Z.mean() > 0 else -1) > 0)
def p_tie(c): c.low *= .5; c.dustx += .10
def p_axlef(c): c.low *= .45; c.mud += .10; c.oil += .3 * ss(.5, .57, abs(c.X))
def p_crankg(c): c.low *= 0; c.wear += .2
def p_crank(c): c.low *= .3; c.oil += .1
def p_platef(c): c.low *= .45; c.dings(5, (.010, .025)); c.mud += .06; c.dustx += .05 + .10 * ss(.2, 1.4, nz(2, c.U, c.V, .3)); chip = ss(.55, .75, .75 * ss(.012, .0, np.minimum(c.U, np.minimum(c.V, c.H - c.V))) * 0 + .42 * nz(4, c.U, c.V, .10) + .25 * nz(5, c.U, c.V, .05) + .30 * ss(.014, .002, abs(abs(c.X) - c.X.max())) + .35 * ss(.010, .001, np.minimum(c.Y - c.Y.min(), c.Y.max() - c.Y))); c.rust += 1.1 * chip
p_plateb = p_platef
def fin(c, ao):
    """what it is made of, how it has been kept, and the road on top -> colour (sRGB), normal, occlusion/roughness/metal"""
    C = c.c; U, V = c.U + c.o[0], c.V + c.o[1]; dn = (C['ru'], C['rv']); n1, n2, n3 = nz(0, U, V, 3.1), nz(1, U, V, 1.1), nq(D.FN, U, V, .8); one = np.ones(U.shape + (3,)); mix = lambda a, b, m: a * (1 - np.asarray(m)[..., None]) + b * np.asarray(m)[..., None]
    G = lambda a, m: gaussian_filter(a, (max(.6, m * dn[1]), max(.6, m * dn[0]))); d = np.full(U.shape, 1.)
    if '#' in c.name:
        for x0, w, h, *_ in C['cap']: d = np.where((c.U >= x0 - .005) & (c.U < x0 + w + .005), np.minimum(np.minimum(c.U - x0, x0 + w - c.U), np.minimum(c.V, h - c.V)), d)
    else:
        for e in C['eu']: d = np.minimum(d, abs(c.U - e))
        for e in C['ev']: d = np.minimum(d, abs(c.V - e))
    soft = c.mat in ('cloth', 'leather', 'dstrap', 'rubber', 'wool', 'wicker', 'mirror', 'gauge', 'trim'); edge = np.zeros_like(U) if soft or not (d < .5).any() else ss(.008, .0, d + .003 * n2 + .002 * n3); c.h -= .002 * (1 - np.clip(d / .004, 0, 1)) ** 2 * (not soft)
    if c.mat in ('coach', 'black'): c.h += .00075 * nq(D.SM[1], U, V, 2.3) + .00035 * nq(D.SM[2], U, V, 1.1)
    hp = c.h - G(c.h, .010); conv, cav = np.clip(hp / .0022, 0, 1), np.clip(-hp / .0022, 0, 1); occ = np.exp(-np.clip(G(c.h, .022) - c.h, 0, 1) / .011); lum = 1 + .025 * n1 + .02 * n2; touch = np.clip(c.touch, 0, 1); sc = D.tx('rusty_metal_04', U, V, 1.0)[..., 2]; mk = 1 - np.clip((sc - .15) / .45, 0, 1); swirl = nq(D.FN, U * 1.6 + .2 * n2, V * .35, .8)
    streak = ss(1.5, 2.4, nq(D.NZ[4], U, V, 1.6, .045)) + ss(1.7, 2.5, nq(D.NZ[5], U, V, .05, 1.4))
    def mat(k):
        z = np.zeros_like(U); metal = z; hh = z
        if k in ('coach', 'black', 'lampk', 'toolbox', 'hubm'):
            base = A([.066, .158, .112]) if k == 'coach' else A([.055, .054, .055]); fade = ss(-.5, 2., n1 + .5 * n2 + 1.4 * (c.ny - .4)); col = base * (lum * (1 + .02 * swirl))[..., None]; col = mix(col, A([.155, .225, .165]) if k == 'coach' else A([.150, .142, .132]), .10 * fade); sr = np.clip(streak * (c.scr * .8 + .10), 0, 1); col = mix(col, col * 1.9 + .03, .5 * sr)
            col = mix(col, A([.62, .54, .34]) * (1 - .15 * ss(.5, 1.5, n2))[..., None], c.stripe * .72 * ss(1.9, .9, n2 + .3 * n3))
            dr = .62 * edge + .30 * conv * ss(0, .3, c.wear) + c.wear * .62 + .10 * n3 * np.clip(edge + c.wear, 0, 1) + .26 * mk * ss(.0, 1.6, n2 + 2. * edge + 1.2 * c.wear); pr = ss(.50, .58, dr); ba = np.clip(ss(.70, .80, dr) + ss(.6, .85, c.steel + .1 * n3), 0, 1)
            col = mix(col, A([.37, .315, .265]) * (1 + .1 * n3)[..., None], pr * .8); col = mix(col, A([.40, .385, .36]) * (1 + .1 * n3)[..., None], ba * .85); rough = (.055 if k == 'coach' else .075) + .025 * ss(0, 1.8, n1) + .07 * sr + .07 * ss(.9, 2.1, nz(3, U, V, 1.3)) + .05 * touch * ss(0, 1.5, nz(5, U, V, .3)) + .35 * pr; metal = .7 * ba; hh = -.0003 * pr
            if k == 'toolbox': rough = rough + .10
        elif k == 'mahog': g = lum_('sapele_veneer', V, U, .9); g = 1 + (g - 1) * 1.15; col = A([.355, .205, .125]) * g * lum[..., None]; col = mix(col, col * 1.3 + .05, .35 * ss(.8, 2., n2)); w = ss(.45, .6, .55 * edge + c.wear + .1 * n3); col = mix(col, A([.47, .34, .22]) * g, w); rough = .10 + .04 * ss(-.2, 1.5, n2) + .10 * touch + .35 * w
        elif k in ('oak', 'swood'):
            g = lum_('oak_veneer_01', V, U, .7); g = 1 + (g - 1) * (1.3 if k == 'oak' else .7); col = (A([.485, .300, .140]) if k == 'oak' else A([.27, .165, .098])) * g * lum[..., None]; w = ss(.42, .62, .45 * edge + c.wear + .25 * mk * ss(0, 1.5, n2) + .08 * n3); col = mix(col, (A([.50, .375, .245]) if k == 'oak' else A([.48, .33, .20])) * g, w * .8); rough = .13 + .04 * ss(0, 1.8, n2) + .30 * w * (k == 'oak') + .05 * w; hh = .0004 * (g.mean(-1) - 1)
        elif k == 'floor': g = lum_('oak_veneer_01', V, U, .9); col = A([.36, .285, .20]) * g * lum[..., None]; rough = .78 + 0 * U; hh = .001 * (g.mean(-1) - 1)
        elif k == 'mat': t = np.sin(c.X / .010 * 2 * math.pi) * np.sin(c.Z / .014 * 2 * math.pi + 1.5 * np.sin(c.X / .010 * math.pi)); col = A([.36, .285, .19]) * (1 + .18 * t + .08 * n3)[..., None]; rough = .95 + 0 * U; hh = .0012 * t
        elif k == 'rimsteel': w = ss(-.2, 1.6, n2 + .5 * n3); col = mix(A([.50, .485, .455]) * lum[..., None], A([.30, .235, .175]) * one, .55 * w); rough = .34 + .30 * w; metal = .75 - .5 * w
        elif k == 'dstrap': col = mix(A([.115, .082, .060]) * lum[..., None], A([.27, .19, .13]) * one, .5 * edge + .3 * ss(.5, 1.8, n2)); rough = .45 + .05 * n2
        elif k == 'ash': g = lum_('oak_veneer_01', V, U, .7); col = A([.33, .245, .160]) * (1 + (g - 1) * 1.1) * lum[..., None]; rough = .50 + .05 * n2
        elif k in ('iron', 'quadp', 'leafs'): b = ss(.45, .8, c.steel + .2 * edge + .1 * n3 + .1 * n2 + .3 * touch); col = mix(A([.155, .148, .138]) * lum[..., None], A([.42, .405, .38]) * (1 + .1 * n3)[..., None], b); rough = .58 - .20 * b + .05 * n2; metal = .8 * b + .15; c.rust += .10 * ss(.4, 1.6, n2 + .4 * n3)
        elif k in ('brass', 'tubes'):
            bright = ss(.0, .8, .92 + .3 * touch + .3 * edge - 1.1 * cav - .9 * (1 - occ) - .45 * (1 - ao) - .10 * ss(.8, 2., n1)); col = mix(A([.44, .33, .18]) * lum[..., None], A([.895, .765, .475]) * one, bright); spots = ss(1.9, 2.7, nz(4, U, V, .45)); col = mix(col, A([.52, .40, .24]) * one, .4 * spots); fp = touch * ss(.2, 1.2, nz(5, U, V, .25))
            rough = .34 - .25 * bright + .03 * ss(0, 2, n2) + .07 * fp + .10 * spots; metal = .85 + .15 * bright
            if k == 'tubes': col = A([.115, .105, .092]) * lum[..., None] * (1 + .5 * conv)[..., None]; rough = .38 + 0 * U; metal = .3 + 0 * U
        elif k == 'mirror': col = A([.80, .785, .72]) * lum[..., None]; s_ = ss(1.2, 2., nz(4, U, V, .16)); col = mix(col, A([.42, .36, .27]) * one, .5 * s_); rough = .05 + .25 * s_ + .04 * ss(0, 2, n2); metal = 1 - .3 * s_
        elif k == 'rubber': t = ss(-.4, 1.6, n1 + .6 * n2); col = mix(A([.125, .122, .120]) * one, A([.180, .175, .168]) * one, .5 * t + .3 * np.clip(c.wear, 0, 1)); rough = .52 + .05 * n2; hh = .0002 * n3
        elif k == 'leather':
            g = lum_('brown_leather', U, V, .55).mean(-1); b = ss(.15, .75, c.wear + .16 * n2 + .10 * n3 + .25 * conv); col = mix(A([.265, .165, .108]) * one, A([.44, .315, .215]) * one, b * .65) * (1 + .40 * (g - 1) + .04 * n1)[..., None]; col = mix(col, A([.13, .085, .06]) * one, .5 * ss(1.1, 2., nz(5, U, V, .5)) * (1 - b)); rough = .30 + .10 * ss(0, 1.5, n2) + .12 * (1 - g) - .10 * np.clip(c.wear, 0, 1); hh = .0006 * (g - 1)
        elif k == 'trim': col = A([.20, .135, .095]) * lum[..., None]; rough = .7 + 0 * U
        elif k == 'cloth': t = np.sin((U + V) / .0045 * 2 * math.pi); col = A([.105, .100, .095]) * (lum * (1 + .04 * t + .04 * n3))[..., None]; col = mix(col, A([.190, .180, .168]) * one, .5 * ss(-.4, 1.6, n1 + .8 * n2 + 1.2 * (c.ny - .5)) + .25 * conv); rough = .55 + .05 * n2; hh = .0002 * n3
        elif k == 'wicker': col = A([.415, .315, .200]) * (lum * (1 + .10 * n3 * .6 + .08 * n2))[..., None]; rough = .66 + .06 * n2
        elif k == 'trunk': g = nz(1, U, V, .12); col = A([.105, .082, .066]) * (lum * (1 + .05 * g))[..., None]; w = ss(.4, .7, .6 * edge + c.wear + .1 * n3); col = mix(col, A([.36, .24, .15]) * one, .7 * w); rough = .34 + .15 * w; hh = .0003 * g
        elif k == 'glassedge': col = A([.62, .74, .68]) * one; rough = .08 + 0 * U
        elif k == 'axlepaint': g = ss(-.3, 1.4, n2 + .5 * n3); col = mix(A([.30, .275, .24]) * lum[..., None], A([.54, .49, .41]) * one, .45 * g + .35 * edge); rough = .42 + .2 * g
        elif k == 'steelp': col = A([.60, .585, .555]) * (lum * (1 + .05 * n3))[..., None]; w = ss(.5, 1.8, n2); col = mix(col, A([.36, .30, .24]) * one, .6 * w); rough = .24 + .25 * w; metal = .95 - .3 * w
        elif k == 'plate': t = plate(c); col = mix(A([.045, .045, .05]) * one, A([.84, .82, .76]) * one, t); rough = .22 + .15 * t; hh = .0006 * t
        elif k == 'wool': col = A([.375, .345, .300]) * (lum * (1 + .05 * n3))[..., None]; rough = .97 + 0 * U
        elif k == 'board': col = A([.175, .168, .160]) * lum[..., None]; col = mix(col, A([.30, .285, .265]) * one, .5 * conv); rough = .80 + 0 * U
        elif k == 'core': col = A([.10, .088, .070]) * one; rough = .8 + 0 * U
        elif k == 'under': col = A([.125, .118, .110]) * lum[..., None]; rough = .75 + 0 * U
        elif k == 'gauge': col = A([.80, .765, .66]) * (lum * (1 - .10 * ss(.6, 1.6, n2)))[..., None]; rough = .5 + 0 * U
        elif k == 'oiler': return mat('brass')
        elif k == 'lampglass': col = A([.40, .33, .20]) * lum[..., None]; rough = .12 + .15 * ss(0, 1.5, n2)
        elif k == 'redeye': r = np.hypot(c.X - c.X.mean(), c.Y - c.Y.mean()) / .024; col = A([.42, .035, .025]) * (.55 + .6 * np.exp(-((c.X - c.X.mean()) ** 2 + (c.Y - c.Y.mean() - .006) ** 2) / .010 ** 2))[..., None]; rough = .10 + 0 * U
        else: raise KeyError(k)
        return col, np.broadcast_to(rough, U.shape), np.broadcast_to(metal, U.shape), hh
    col, rough, metal, hh = mat(c.mat); c.h = c.h + hh
    for k, m in c.over:
        m = np.clip(np.asarray(m, float), 0, 1)
        if m.max() > .01: a, b, e, q = mat(k); col = mix(col, a, m); rough = rough * (1 - m) + b * m; metal = metal * (1 - m) + e * m; c.h = c.h + q * m
    col = col * c.tone[..., None] * c.tint
    rm = np.clip(c.rust * ss(-1., 1., n2 + .4 * n3), 0, .9) * (not soft); col = mix(col, D.tx('rust_coarse_01', U, V, 1.2) * .80, rm); rough = rough * (1 - rm) + .85 * rm; metal = metal * (1 - rm)
    col = mix(col, col * .25 + .012, np.clip(c.soot, 0, 1) * ss(-1.2, .8, n2)); rough = rough + .3 * np.clip(c.soot, 0, 1) * (1 - rough); col = mix(col, A([.022, .020, .018]) * one, c.void); rough = rough * (1 - c.void) + .95 * c.void; metal = metal * (1 - c.void)
    oil = np.clip(c.oil, 0, 1) * ss(-1.2, .8, n2 + .5 * n3); col = mix(col, col * .42 + A([.018, .014, .010]), oil * .85); rough = rough * (1 - oil) + (.36 + .06 * n3) * oil
    # fine road dust: low down, in corners, on what faces up; wiped off where hands and sleeves go
    w3 = .8 * nz(4, c.X + c.Z, c.Y + .7 * c.Z, 2.6) + .25 * nz(5, c.X * 1.7, c.Z + c.Y, .9); up = 0 if c.flat else ss(.35, .95, c.ny); wipe = ss(-.35, .55, np.sin((np.hypot(U - .3 * c.w + .06 * n1, V - .9) + .02 * n2) * 21) + .8 * n1); lac = c.mat in ('coach', 'black') and not c.flat; du = np.clip((-.02 + (.105 * (1 + .14 * n3) * (.86 + .14 * wipe) + .16 * ss(.028, .004, d) if lac else .035 * (1 + .5 * w3)) * up + (.040 * ss(1.25, .75, c.Y) if lac else 0) + .78 * c.low * (1 + (.16 if lac else .40) * w3) + (.12 + .35 * c.low) * (cav + 1 - occ) + .05 * (1 - ao) + c.dustx - .15 * edge - .06 * conv) * c.dust * (1 - .7 * touch) * (1 - .4 * oil) * (1 - .6 * c.void), 0, .80) * (0 if c.mat in ('gauge', 'redeye', 'mirror') else 1)
    col = mix(col, A([.640, .560, .435]) * (1 + .06 * n3)[..., None], du * .95); rough = rough + (.92 - rough) * np.clip(du * 1.3 - .02, 0, 1); metal = metal * (1 - du)
    mu = ss(.40, .80, c.mud + .22 * c.low * (not c.flat) + .10 * w3 + .05 * n3 + .18 * cav - .2 * edge - .10); splat = ss(2.45, 2.85, nq(D.FN, U, V, .30) + .85 * c.low * (.6 if c.flat else 1.) + .5 * c.mud) * (.25 if c.flat else .45) * (c.low > .02); mu = np.clip(np.maximum(mu * .92, splat), 0, 1) * (c.mat not in ('mirror', 'gauge', 'redeye')); wet = ss(.4, 1.6, n2); c.h = c.h + mu * (.0014 + .0009 * n3)
    col = mix(col, A([.500, .420, .310]) * (1 - .22 * wet)[..., None] * (1 + .09 * n3 + .06 * n2)[..., None], mu); rough = rough * (1 - mu) + .95 * mu; metal = metal * (1 - mu)
    AO = np.clip(occ * (.2 + .8 * ao), 0, 1); col = col * (1 - .35 * (1 - occ) - .18 * (1 - ao))[..., None]
    gx, gy = np.gradient(c.h, axis=1) * dn[0], -np.gradient(c.h, axis=0) * dn[1]; n = np.stack([-gx, -gy, np.ones_like(gx)], -1); L = np.linalg.norm(n[..., :2], axis=-1, keepdims=True); n[..., :2] *= np.minimum(1, 1.8 / np.maximum(L, 1e-6)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip(col, 0, 1), n, np.stack([AO, np.clip(rough, .08, 1), np.clip(metal, 0, 1)], -1)

# ---------------------------------------------------------------- culling, baking, file
def flat(parts, ks=None):
    g = Geo(); g.q = []
    for k, (q, _) in parts.items():
        if k != '_glass' and (ks is None or k in ks): g.add(q); g.q += q.q
    return g
def cull(parts):
    """drop what no eye can reach; the fixed car screens itself only (wheels, bonnet and steering move)"""
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    g = flat(parts, (ID, ID + '_mv_bonnet_left', ID + '_mv_bonnet_right')); V = np.concatenate(g.p); t = BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist()); r = np.random.default_rng(1); g = parts[ID][0]; keep = []
    for p, ch in zip(g.p, g.c):
        fn = unit(np.cross(p[1] - p[0], p[2] - p[0])); ok = False
        for i in range(110):
            w = r.dirichlet((.6, .6, .6)); d = r.standard_normal(3); d /= np.linalg.norm(d); d = d if d @ fn > 0 else -d
            if d[1] < -.35: d[1] *= .2
            if t.ray_cast(Vector(w @ p + fn * 1e-3 + d * 1e-3), Vector(d), 9.)[0] is None: ok = True; break
        keep.append(ok)
    for k in ('p', 'n', 'c', 'u', 'uv', 'q'): setattr(g, k, [q for q, a in zip(getattr(g, k), keep) if a])
    print('culled', keep.count(False))
def ao_bake(g, own, away):
    """occlusion between the parts, on the one copy that owns each chart; wheels stand clear so no fixed shadow turns with them"""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = .6
    S = T // 2; img = bpy.data.images.new('ao', S, S, float_buffer=True, is_data=True); mt = bpy.data.materials.new('m'); mt.use_nodes = True; t = mt.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; mt.node_tree.nodes.active = t
    def mesh(ix_, nm):
        P = np.concatenate([g.p[i] + (A([0, 0, 40.]) * away[i]) for i in ix_]); me = bpy.data.meshes.new(nm); me.from_pydata(np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist()); uv = np.concatenate([D.atlas_uv(g.c[i], g.uv[i]) if i in own else np.zeros((3, 2)) for i in ix_]); uv[:, 1] = 1 - uv[:, 1]
        me.uv_layers.new().data.foreach_set('uv', uv.astype(np.float32).ravel()); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); me.materials.append(mt); return o
    o = mesh(sorted(own), 'a'); mesh([i for i in range(len(g.p)) if i not in own], 'b'); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.bake(type='AO', margin=8, margin_type='EXTEND'); r = np.array(img.pixels[:], np.float32).reshape(S, S, 4)[::-1, :, 0]
    return np.repeat(np.repeat(r, 2, 0), 2, 1)
def extras():
    b = open(OLD, 'rb').read(); j = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); ex = {n.get('name'): n.get('extras') for n in j['nodes']}; tw = json.loads(ex[ID]['tw'])
    at = dict(head_lamp_right=(3.335, .352, 1.01), head_lamp_left=(3.335, 1.248, 1.01), side_lamp_right=(2.075, .280, 1.133), side_lamp_left=(2.075, 1.320, 1.133), horn=(1.0, .210, 1.165), hand_brake=(1.155, .172, 1.27), gear_lever=(.950, .145, 1.26), toolbox=(1.85, 1.435, .60), luggage_basket=(-.635, .80, .90), starting_crank=(3.40, .852, .378), crank=(3.40, .852, .378), fuel_cap=(3.075, .80, 1.30), hood=(.08, .80, 1.33), bonnet=(float(body_z(2.3743)), .80, 1.2246), door=(1.40, 1.33, 1.05))   # game frame, z up, as the old extras
    for k, nk in (('uses', 'from'), ('feature_detail', 'name')):
        for q in tw[k]:
            if q.get(nk) in at: q['pos_m'] = list(at[q[nk]])
    for q in tw['movers']:
        if 'front' in q['name']: q['pivot_m'][0] = round(ZF + AX, 4)
        elif 'bonnet' in q['name']: q['pivot_m'] = [round(float(body_z(2.3743)), 4), .8, 1.2246]
    ex[ID] = dict(tw=json.dumps(tw)); return ex
def glb(path, near, far, imgs, ex):
    J = dict(asset=dict(version='2.0', generator='motorcar_real.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=ID, extras=ex[ID], children=[])], meshes=[], accessors=[], bufferViews=[], samplers=[dict(magFilter=9729, minFilter=9987)], images=[], textures=[]); B = bytearray(); tot = {}
    def view(b, **k):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=len(b), **k)); B.extend(b); return len(J['bufferViews']) - 1
    def acc(a, ty, ct, tg, **k): J['accessors'].append(dict(bufferView=view(a.tobytes(), target=tg), componentType=ct, count=len(a), type=ty, **k)); return len(J['accessors']) - 1
    M = A([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]]); off = A([0, 0, -.80]); toG = lambda P: P @ M.T
    def prim(g, ii, mt, o):
        P = toG(np.concatenate([g.p[i] for i in ii])) + off - o; N = toG(np.concatenate([g.n[i] for i in ii])); N /= np.linalg.norm(N, axis=1, keepdims=True); UV = np.concatenate([D.atlas_uv(g.c[i], g.uv[i]) if g.c[i] != '_glass' else g.uv[i] for i in ii])
        _, ix_, inv = np.unique(np.round(np.hstack([P * 2e4, N * 500, UV * 2e4])).astype(np.int64), axis=0, return_index=True, return_inverse=True); P, N, UV = P[ix_].astype(np.float32), N[ix_].astype(np.float32), UV[ix_].astype(np.float32); inv = inv.ravel().astype(np.uint16); assert len(P) < 65536
        at = dict(POSITION=acc(P, 'VEC3', 5126, 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), NORMAL=acc(N, 'VEC3', 5126, 34962))
        at['TEXCOORD_0'] = acc(np.clip(UV, 0, 1), 'VEC2', 5126, 34962)
        return dict(material=mt, indices=acc(inv, 'SCALAR', 5123, 34963), attributes=at)
    def node(nm, gs, piv, parent):
        o = toG(A([piv]))[0] + off if any(piv) else np.zeros(3); pr = []
        g = Geo(); [g.add(q) for q in gs]
        for mt in (0, 1, 2):
            ii = [i for i, c in enumerate(g.c) if (2 if c == '_glass' else ATLAS.get(D.CH[c]['mat'], 1)) == mt]
            if ii: pr.append(prim(g, ii, mt, o))
        J['meshes'].append(dict(name=nm, primitives=pr)); n = dict(name=nm, mesh=len(J['meshes']) - 1)
        if any(piv): n['translation'] = o.tolist()
        if ex.get(nm) and nm != ID: n['extras'] = ex[nm]
        J['nodes'].append(n); k = len(J['nodes']) - 1; (J['nodes'][0]['children'] if parent else J['scenes'][0]['nodes']).append(k); tot[nm] = len(g.p)
    node(ID + '_body', [near[ID][0], near['_glass'][0]], (0, 0, 0), True)
    for k, (g, piv) in near.items():
        if k not in (ID, '_glass'): node(k, [g], piv, True)
    nt = sum(tot.values()); node(ID + '_lod', [g for g, _ in far.values()], (0, 0, 0), False); print(tot, 'NEAR', nt, 'FAR', tot[ID + '_lod'])
    for k, im in enumerate(imgs): b = io.BytesIO(); im.save(b, 'PNG'); J['images'].append(dict(bufferView=view(b.getvalue()), mimeType='image/png', name='glass_film' if k == 6 else ['body', 'fittings'][k // 3] + '_' + ['colour', 'normal', 'orm'][k % 3])); J['textures'].append(dict(sampler=0, source=k))
    tex = lambda k: dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=k), metallicRoughnessTexture=dict(index=k + 2)), normalTexture=dict(index=k + 1), occlusionTexture=dict(index=k + 2))
    J['materials'] = [dict(name='car_lacquer', **tex(0)), dict(name='car_fittings', **tex(3)), dict(name='wind_glass', alphaMode='BLEND', pbrMetallicRoughness=dict(baseColorTexture=dict(index=6), roughnessFactor=.04, metallicFactor=0))]
    while len(B) % 4: B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x4E4942) + B)
def film():
    """what makes clear glass visible: sky glare and road film on the outside (left half), a nearly clean inside (right half); plain alpha"""
    n = 256; u, v = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n); out = np.zeros((n, n, 4)); x = np.where(u < .47, (u - .02) / .40, (u - .52) / .40); y = v; e = np.minimum(np.minimum(x * .92, (1 - x) * .92), np.minimum(y, 1 - y) * .55); N = D.fb(n, 77, 2, 60, 1.2); F = D.fb(n, 78, 20, 120, .5)
    t = x * .9 + (1 - y) * .55 + .012 * N; glare = .11 * ss(.52, .60, t + .02 * np.sin(y * 5)) * ss(.90, .80, t) * ss(1.1, .1, y) + .05 * ss(.98, 1.01, t) * ss(1.12, 1.08, t); rub = ss(.75, 1.05, np.hypot((x - .52) / .36, (y - .42) / .34) + .05 * N); dust = .36 * ss(.060, .0, e + .012 * N) + (.050 + .016 * F) * rub + .13 * ss(.80, 1.0, y + .05 * N) * rub
    a = np.where(u < .47, .022 + glare + dust, .05 + .45 * dust); a = np.where(u > .94, .16, a); out[..., :3] = A([.66, .70, .70]) + (A([.62, .55, .44]) - A([.66, .70, .70])) * np.clip(dust / .12, 0, 1)[..., None]; out[..., 3] = np.clip(a, .012, .6); return Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
def main():
    near = build(); cull(near); D.FAR = True; far = build(); cull(far); D.FAR = False
    if '--geo' in sys.argv: print('near', sum(len(g.p) for g, _ in near.values()), 'far', sum(len(g.p) for g, _ in far.values())); return near, far
    whole = flat(near); fg = flat(far); used = set(whole.c) | set(fg.c); CH = {n: c for n, c in D.CH.items() if n in used}; ownc = {c for c, u in zip(whole.c, whole.u) if u}; print('unowned', used - ownc)
    first = {}
    away = []
    for k, (g, _) in near.items():
        if k != '_glass': away += [{'front_left': 1, 'front_right': 2, 'rear_left': 3, 'rear_right': 4}.get(k.split('wheel_')[-1], 0)] * len(g.p)
    D.noise()
    for a in ('sapele_veneer', 'oak_veneer_01', 'brown_leather'): D.SC[a] = np.asarray(Image.open(ph.texture(a, '1k')['diff']).convert('RGB').resize((1024, 1024)), np.float32) / 255
    imgs = []
    for at in (0, 1):
        D.CH = {n: c for n, c in CH.items() if ATLAS.get(c['mat'], 1) == at}; D.pack(); own = {i for i, c in enumerate(whole.c) if whole.u[i] and c in D.CH}; f = f'{OUT}/ao{at}_{T}.npy'; sub = Geo()
        for i in sorted(own): sub.p.append(whole.q[i]); sub.n.append(whole.n[i]); sub.c.append(whole.c[i]); sub.uv.append(whole.uv[i]); sub.u.append(True)
        Pm, Nm, ok = D.where(sub)
        if '--keepao' in sys.argv and os.path.exists(f): ao = np.load(f)
        else: ao = ao_bake(whole, own, away); np.save(f, ao)
        X = [np.zeros((T, T, 3), np.float32) for _ in range(3)]; X[1][..., 2] = 1; X[0][:] = .2; X[2][:] = (1, .8, 0)
        for n in D.CH:
            c = D.Cv(n, Pm, Nm, ok); zz = np.zeros(c.U.shape); c.stripe, c.touch, c.dustx, c.scr, c.soot = [zz.copy() for _ in range(5)]; c.low = np.clip((.50 + .16 * nz(1, c.X + c.Z, c.Y + c.X, .5) + .10 * nz(2, c.Z, c.Y + c.X, .16)) * ss(.76, .44, c.Y + .05 * nz(3, c.X + c.Z, c.Y, 1.1)) + .24 * np.exp(-((c.Z - 1.86) / .17) ** 2 - ((c.Y - .60) / .20) ** 2) + .35 * np.exp(-((c.Z + .10) / .25) ** 2 - ((c.Y - .66) / .14) ** 2), 0, 1); c.flat = False; b = n.rstrip('#'); st = b.rstrip('0123456789'); fn = None
            for q in (b, st, b[:-1] if b[-1:] in 'lr' else b, st[:-1] if st[-1:] in 'lrfp' else st, st.rstrip('lr').rstrip('0123456789'), st[:6], st[:5], st[:4], st[:3]):
                for t in ((q + '_', q) if n.endswith('#') else (q,)): fn = fn or globals().get('p_' + t)
            if fn: fn(c)
            x, y, w, h = D.CH[n]['px']; sl = (slice(y, y + h), slice(x, x + w)); r = fin(c, gaussian_filter(np.clip(ao[sl], 0, 1), 2))
            for a, q in zip(X, r): a[sl] = q
        H = T // 2; dn = lambda a: a.reshape(H, 2, H, 2, 3).mean((1, 3)); lin = lambda a: np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
        n = dn(X[1]); n /= np.linalg.norm(n, axis=-1, keepdims=True); im = [Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)) for a in (srgb(dn(lin(X[0]))), n * .5 + .5, dn(X[2]))]; imgs += im
        for a, k in zip(im, ('col', 'nor', 'orm')): a.save(f'{OUT}/{k}{at}.png')
    imgs.append(film()); D.CH = CH; glb(f'{OUT}/{ID}_src.glb', near, far, imgs, extras()); D.packed(ID)
if __name__ == '__main__': main()
