"""Deadstill armoured rail wagon: ds_wagon and ds_gunwagon (same wagon, gun turret), near + far version, one shared atlas.

  python ds_wagon.py OUTDIR [T]        T = working texture size (2048, delivered at half)

glTF space throughout: metres, y up, +z forward, origin on the rail top. The low-poly is parametric. Every surface has a
flat "chart" measured in metres; plates, straps, rivets, dents and dings are sculpted there as a real height in metres
(so the normal map comes from true sizes), then worn: rust in the seams, chips on proud edges, streaks running down,
dust on what faces up. Occlusion between parts is baked with Cycles on the assembled wagon.
The +x side / rear end / +x half roof are authored once and turned 180 degrees about y for the other half: nothing is mirrored."""
import json, math, os, struct, subprocess, sys, io
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../factory/real'))
import polyhaven as ph

OUT = sys.argv[1]
T = int(sys.argv[2]) if len(sys.argv) > 2 else 2048
os.makedirs(OUT, exist_ok=True)
RNG = np.random.default_rng(7)
A = np.array

# ---------------------------------------------------------------- charts: name -> width, height (m), px/m at T=2048
CH = {}
def chart(name, w, h, du, dv=None, edge=0., shared=False):
    CH[name] = dict(w=w, h=h, du=du, dv=dv or du, edge=edge, shared=shared)

ZB, XW, XB, XE = 4.05, 1.46, 1.40, 1.30          # body half length; half width at waist, bottom, eave
Y0, YW, YE = 1.00, 2.02, 2.74
S1 = math.hypot(XW - XB, YW - Y0); S2 = S1 + math.hypot(XW - XE, YE - YW)
RX, RY, YC = 1.39, 2.77, 3.30                    # roof edge and crown
RR = (RX ** 2 + (YC - RY) ** 2) / (2 * (YC - RY)); AM = math.asin(RX / RR); RS = RR * AM; RYC = YC - RR
ZR = 4.12
FULL = 2040.
chart('side', 2 * ZB, S2, FULL / (2 * ZB), 286)
chart('roof', 2 * ZR, RS + .06, FULL / (2 * ZR), 236)
chart('end', 2 * XW, 3.30 - Y0, 250)
chart('sole', 2 * ZB, .20, FULL / (2 * ZB), 170)
chart('trim', 2.4, .08, 200, 220, shared=True)
chart('reveal', .5, .08, 160, 200, shared=True)
chart('flap', .70, .21, 250, edge=.008); chart('flapi', .70, .21, 250, edge=.008)
chart('rod', 1.2, .12, 170, 170, shared=True)
chart('gen', .8, .30, 170, edge=.012, shared=True)
chart('dark', .5, .3, 110, shared=True)
chart('under', 2.0, 1.35, 90)
chart('wood', 2.70, .74, 210)
chart('beam', 2.8, .32, 200, edge=.012)
chart('wheel', .92, .92, 215); chart('wheelb', .96, .96, 90); chart('tread', 1.45, .15, 130, 130)
chart('frame', 2.64, .70, 215)
chart('abox', .26, .28, 260, edge=.012); chart('coil', .54, .30, 230)
chart('batt', .95, .42, 200, edge=.012); chart('battt', .95, .34, 110, edge=.012)
chart('tank', 1.08, 1.36, 120); chart('tankc', .36, .36, 180)
chart('hatch', 1.0, 1.0, 200, edge=.015); chart('coam', 1.0, .16, 180)
chart('vent', .9, .26, 170); chart('ventc', .42, .42, 230)
chart('bufs', .85, .20, 170); chart('bufh', .44, .44, 230); chart('bufb', .44, .44, 90)
chart('lampb', .24, .34, 260, edge=.01); chart('lens', .24, .34, 300)
chart('tread2', 1.2, .28, 190, edge=.01)
chart('hose', .5, .14, 160)
chart('turw', math.pi * 1.10, .80, 245); chart('turt', 2.16, 2.16, 175); chart('turb', math.pi * 1.32, .20, 170)
chart('cupw', math.pi * .84 / 2, .34, 230); chart('cupt', .90, .90, 200)
chart('mant', 1.0, .66, 240, edge=.02); chart('barrel', 3.4, .9, 150, 110)


def pack():
    """Skyline packing at T x T; common scale found by bisection. Full-width strips keep their width."""
    def attempt(k):
        P = 5; sky = [[0, 0, T]]; pos = {}
        def size(c): return (T if c['w'] * c['du'] > 2000 else int(c['w'] * c['du'] * k * T / 2048) + 2 * P), int(c['h'] * c['dv'] * (min(k, 1.12) if c['w'] * c['du'] > 2000 else k) * T / 2048) + 2 * P
        S = {n: size(c) for n, c in CH.items()}
        for n in sorted(S, key=lambda n: (-(S[n][0] == T), -S[n][1], -S[n][0])):
            w, h = S[n]; best = None
            for i, (x, y, l) in enumerate(sky):
                if x + w > T: break
                top, j, left = 0, i, w
                while left > 0: top = max(top, sky[j][1]); left -= sky[j][2]; j += 1
                if best is None or (top + h, x) < best[:2]: best = (top + h, x, top)
            if best is None or best[0] > T: return None
            t, x, y = best; pos[n] = (x, y, w, h); new = []
            for a, b, l in sky:
                for p, q in ((a, min(a + l, x)), (max(a, x + w), a + l)):
                    if q > p: new.append([p, b, q - p])
            sky = sorted(new + [[x, t, w]])
        return pos
    lo, hi = .5, 2.2
    for _ in range(18):
        m = (lo + hi) / 2; p = attempt(m)
        if p: lo, best = m, p
        else: hi = m
    print('atlas scale', round(lo, 3), 'free', 1 - sum(p[2] * p[3] for p in best.values()) / T / T)
    for n, (x, y, w, h) in best.items():
        c = CH[n]; c['px'] = (x, y, w, h); c['pad'] = 5
        c['ru'], c['rv'] = (w - 10) / c['w'], (h - 10) / c['h']
pack()


def atlas_uv(name, uv):
    c = CH[name]; x, y, w, h = c['px']; p = c['pad']; uv = np.asarray(uv, float)
    return np.stack([(x + p + uv[..., 0] * c['ru']) / T, (y + h - p - uv[..., 1] * c['rv']) / T], -1)


# ---------------------------------------------------------------- mesh
class Geo:
    def __init__(s): s.p, s.n, s.c, s.uv, s.u = [], [], [], [], []
    def tri(s, p, uv, ch, n=None, uniq=True):
        p = A(p, float)
        fn = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(fn)
        if L < 1e-9: return
        s.p.append(p); s.n.append(np.tile(fn / L, (3, 1)) if n is None else A(n, float)); s.uv.append(A(uv, float)); s.c.append(ch); s.u.append(uniq)
    def quad(s, p, uv, ch, n=None, uniq=True):
        for i in ((0, 1, 2), (0, 2, 3)): s.tri([p[k] for k in i], [uv[k] for k in i], ch, None if n is None else [n[k] for k in i], uniq)
    def add(s, g, R=None, t=(0, 0, 0), uniq=None):
        R = np.eye(3) if R is None else A(R, float); f = np.linalg.det(R) < 0
        for p, n, c, uv, u in zip(g.p, g.n, g.c, g.uv, g.u):
            o = [0, 2, 1] if f else [0, 1, 2]
            s.p.append((p @ R.T + A(t))[o]); s.n.append((n @ R.T)[o]); s.c.append(c); s.uv.append(uv[o]); s.u.append(u if uniq is None else uniq)
        return s
R180 = np.diag([-1., 1, -1]); MX = np.diag([-1., 1, 1]); MZ = np.diag([1., 1, -1])
def ry(a): c, s = math.cos(a), math.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rx(a): c, s = math.cos(a), math.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def box(lo, hi, faces='+x-x+y-y+z-z', ch=None, d='gen'):
    """Axis box; ch maps a face to a chart (stretched to fit it exactly); others use a cut of the shared plate chart."""
    g = Geo(); lo, hi = A(lo, float), A(hi, float); ch = ch or {}; seen = set()
    for i in range(0, len(faces), 2):
        f = faces[i:i + 2]; a = 'xyz'.index(f[1]); s = 1 if f[0] == '+' else -1
        U = {(0, 1): (0, 0, -1), (0, -1): (0, 0, 1), (1, 1): (1, 0, 0), (1, -1): (1, 0, 0), (2, 1): (1, 0, 0), (2, -1): (-1, 0, 0)}[(a, s)]
        N = np.zeros(3); N[a] = s; U = A(U, float); V = np.cross(N, U); c0 = (lo + hi) / 2; e = (hi - lo) / 2
        w, h = abs(U @ e), abs(V @ e); c = c0 + N * abs(N @ e)
        p = [c - U * w - V * h, c + U * w - V * h, c + U * w + V * h, c - U * w + V * h]; n = ch.get(f, d); C = CH[n]
        if f in ch: q = [(0, 0), (C['w'], 0), (C['w'], C['h']), (0, C['h'])]
        else:
            r = h > w; W_, H_ = (2 * h, 2 * w) if r else (2 * w, 2 * h); W_, H_ = min(W_, C['w']), min(H_, C['h'])
            q = [(0, 0), (W_, 0), (W_, H_), (0, H_)]
            if r: q = [(0, H_), (0, 0), (W_, 0), (W_, H_)]
        g.quad(p, q, n, uniq=n not in seen and not C['shared']); seen.add(n)
    return g

def tube(P, r, n, ch='rod', caps=False, v1=None):
    g = Geo(); P = [A(p, float) for p in P]; C = CH[ch]; L = [0.]
    for a, b in zip(P, P[1:]): L.append(L[-1] + np.linalg.norm(b - a))
    k = min(1, C['w'] / L[-1]); rings = []; y = None; unit = lambda v: v / np.linalg.norm(v)
    for i, p in enumerate(P):                       # parallel-transported ring, mitred along the bend at the corners
        a = unit(P[i] - P[i - 1]) if i else unit(P[1] - P[0]); b = unit(P[i + 1] - P[i]) if i < len(P) - 1 else a; d = unit(a + b); cs = max(.5, d @ a)
        if y is None: y = unit(np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]))
        y = unit(y - d * (y @ d)); x = np.cross(y, d); bend = b - a; bend = unit(bend) if np.linalg.norm(bend) > 1e-6 else np.zeros(3)
        N = [x * math.cos(t) + y * math.sin(t) for t in (2 * math.pi * j / n + math.pi / n for j in range(n + 1))]; rr = r[i] if isinstance(r, (list, tuple)) else r
        rings.append((L[i] * k, [p + (q + bend * (q @ bend) * (1 / cs - 1)) * rr for q in N], N))
    for (la, pa, na), (lb, pb, nb) in zip(rings, rings[1:]):
        for j in range(n):
            q = [pa[j], pa[j + 1], pb[j + 1], pb[j]]; v0, vb = C['h'] * j / n, C['h'] * (j + 1) / n
            m = [na[j], na[j + 1], nb[j + 1], nb[j]]; uv = [(la, v0), (la, vb), (lb, vb), (lb, v0)]
            if np.cross(q[1] - q[0], q[2] - q[0]) @ (m[0] + m[1]) < 0: q, m, uv = q[::-1], m[::-1], uv[::-1]
            g.quad(q, uv, ch, m, uniq=not C['shared'])
    return g

def lathe(o, d, prof, n, half=False, seam=0., smooth=False):
    """prof: list of (axial, radius, chart, mode) - each entry after the first describes the band leading to it. mode strip|disc."""
    g = Geo(); o, d = A(o, float), A(d, float); x = A([0, 1., 0]) if abs(d[1]) < .9 else A([1., 0, 0]); x -= d * (x @ d); x /= np.linalg.norm(x); y = np.cross(d, x)
    an = [2 * math.pi * j / n + seam for j in range(n + 1)]; D = [x * math.cos(t) + y * math.sin(t) for t in an]
    cum = {}
    segN = [None] + [A([b[1] - a[1], a[0] - b[0]]) for a, b in zip(prof, prof[1:])]     # (axial, radial) normal, outward for growing axial
    for i in range(1, len(prof)):
        a, b = prof[i - 1], prof[i]; ch, mode = b[2], b[3]; C = CH[ch]
        Ln = math.hypot(b[0] - a[0], b[1] - a[1]); nn = A([-(b[1] - a[1]), b[0] - a[0]]) / Ln
        v0 = cum.get(ch, 0.); cum[ch] = v0 + Ln
        na = nb = nn
        if len(b) > 4: na, nb = [A(q, float) / np.linalg.norm(q) for q in b[4]]
        rep = 2 if half else 1
        for j in range(n):
            P = [o + d * a[0] + D[j] * a[1], o + d * a[0] + D[j + 1] * a[1], o + d * b[0] + D[j + 1] * b[1], o + d * b[0] + D[j] * b[1]]
            N = [d * q[0] + D[k] * q[1] for q, k in ((na, j), (na, j + 1), (nb, j + 1), (nb, j))]
            if mode == 'disc':
                sg = 1 if nn[0] > 0 else -1
                uv = [(C['w'] / 2 + sg * r * math.sin(an[k] - seam) * -1, C['h'] / 2 + r * math.cos(an[k] - seam)) for r, k in ((a[1], j), (a[1], j + 1), (b[1], j + 1), (b[1], j))]
                u_ok = True
            else:
                m = n // rep; j0 = j % m; w = C['w'] / m
                uv = [(j0 * w, v0), ((j0 + 1) * w, v0), ((j0 + 1) * w, min(v0 + Ln, C['h'])), (j0 * w, min(v0 + Ln, C['h']))]; u_ok = j < m
            c = np.cross(P[2] - P[0], P[3] - P[1])
            if c @ (N[0] + N[1] + N[2] + N[3]) < 0: P, N, uv = P[::-1], N[::-1], uv[::-1]
            for t in ((0, 1, 2), (0, 2, 3)):
                q = [P[k] for k in t]
                if min(np.linalg.norm(q[0] - q[1]), np.linalg.norm(q[1] - q[2]), np.linalg.norm(q[0] - q[2])) < 1e-6: continue
                g.tri(q, [uv[k] for k in t], ch, [N[k] for k in t], u_ok and not C['shared'])
    return g

def layered(outline, lines, rects, pos, nrm, ch, wall='trim', skip=None, uvf=None, rim=None):
    """A flat chart cut into plates at different heights, with real side walls. rects: u0,v0,u1,v1,h[,wallchart]"""
    V, Ed = [], []
    def poly(P):
        b = len(V); V.extend(Vector(p) for p in P); Ed.extend((b + i, b + (i + 1) % len(P)) for i in range(len(P)))
    poly(outline)
    for a, b in lines: i = len(V); V.extend([Vector(a), Vector(b)]); Ed.append((i, i + 1))
    for r in rects: poly([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])
    vs, es, fs = delaunay_2d_cdt(V, Ed, [], 0, 1e-4)[:3]; vs = A([tuple(v) for v in vs]); g = Geo(); O = A(outline)
    def inside(q):
        c = False
        for i in range(len(O)):
            a, b = O[i], O[i - 1]
            if (a[1] > q[1]) != (b[1] > q[1]) and q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
        return c
    uvf = uvf or (lambda p: p); H = {}; E = {}
    for f in fs:
        f = list(f); P = vs[f]
        if (P[1] - P[0])[0] * (P[2] - P[0])[1] - (P[1] - P[0])[1] * (P[2] - P[0])[0] < 0: f = f[::-1]; P = vs[f]
        c = P.mean(0)
        if not inside(c): continue
        k = -1
        for i, r in enumerate(rects):
            if r[0] < c[0] < r[2] and r[1] < c[1] < r[3]: k = i
        h = rects[k][4] if k >= 0 else 0.
        for i in range(3): E.setdefault(tuple(sorted((f[i], f[(i + 1) % 3]))), []).append((f[i], f[(i + 1) % 3], h, k, c))
        if h is None: continue
        g.tri([pos(*p, h) for p in P], [uvf(p) for p in P], ch, [nrm(p, c) for p in P])
    for (a, b), L in E.items():
        if len(L) == 1:
            i, j, h, k, c = L[0]; lo, hi, wc = rim or 0., h, wall
            if h is None or hi - lo < 1e-6 or (rim is None and ch != 'side'): continue
        else:
            if None in (L[0][2], L[1][2]) or abs(L[0][2] - L[1][2]) < 1e-6: continue
            i, j, hi, k, c = max(L, key=lambda t: t[2]); lo = min(t[2] for t in L)
            kk = [t for t in L if t[2] == lo][0][3]; r = rects[kk] if kk >= 0 else rects[k]; r = r if len(r) > 5 else rects[k]; wc = r[5] if len(r) > 5 and lo < 0 else wall
        C = CH[wc]; ln = min(np.linalg.norm(vs[j] - vs[i]), C['w']); u = (vs[i][0] * 1.3 + vs[i][1]) % max(1e-3, C['w'] - ln) if ln < C['w'] else 0
        g.quad([pos(*vs[i], lo), pos(*vs[j], lo), pos(*vs[j], hi), pos(*vs[i], hi)], [(u, 0), (u + ln, 0), (u + ln, C['h']), (u, C['h'])], wc, uniq=False)
    return g

# ---------------------------------------------------------------- the wagon
WIN = [.70, 1.70, 2.70, 5.40, 6.40, 7.40]; PORT = [1.20, 2.20, 5.90, 6.90]; WS = S1 + .345
def side_pos(u, s, h):
    nl, nu = A([(YW - Y0), XB - XW]) / S1, A([(YE - YW), XW - XE]) / (S2 - S1)
    if s < S1 - 1e-6: t = s / S1; x, y = XB + (XW - XB) * t, Y0 + (YW - Y0) * t; n = nl
    elif s > S1 + 1e-6: t = (s - S1) / (S2 - S1); x, y = XW + (XE - XW) * t, YW + (YE - YW) * t; n = nu
    else: x, y = XW, YW; n = (nl + nu) / 2; n = n / (n @ n) * 1.
    return A([x + n[0] * h, y + n[1] * h, ZB - u])
def side_nrm(p, c):
    return A([(YW - Y0), XB - XW, 0]) / S1 if c[1] < S1 else A([(YE - YW), XW - XE, 0]) / (S2 - S1)
SIDE = [(0, S1 - .05, 3.3, S1 + .05, .03), (4.8, S1 - .05, 2 * ZB, S1 + .05, .03), (3.30, .09, 4.80, 1.64, .06), (3.2, .01, 6.4, .07, .07), (3.2, 1.665, 6.4, 1.725, .08)]
SIDE += [q for w in WIN for q in [(w - .39, WS - .15, w + .39, WS + .15, .045), (w - .30, WS - .075, w + .30, WS + .075, -.10, 'reveal')]]
SIDE += [(3.80, WS - .06, 4.30, WS + .06, -.03, 'reveal')]
NARC = 4
def roof_pos(u, s, h):
    if s < -1e-6: return A([RX + h, RY + s, ZR - u])
    a = AM - s / RR; r = RR + h; return A([r * math.sin(a), RYC + r * math.cos(a), ZR - u])
def roof_nrm(p, c):
    if c[1] < 0: return A([1., 0, 0])
    a = AM - p[1] / RR; return A([math.sin(a), math.cos(a), 0])
RIB = [.06 + i * (2 * ZR - .12) / 7 for i in range(8)]
def end_pos(u, v, h): return A([XW - u, Y0 + v, -ZB - h])
def end_out():
    P = [(XW - XB, 0), (XW + XB, 0), (2 * XW, YW - Y0), (XW + XE, YE - Y0)]
    for i in range(1, 8): a = AM * (1 - i / 4); P.append((XW + (RR - .02) * math.sin(a) * .985, RYC + (RR - .02) * math.cos(a) - Y0))
    return P + [(XW - XE, YE - Y0), (0, YW - Y0)]
END = [(.06, YW - Y0 - .05, .93, YW - Y0 + .05, .03), (1.99, YW - Y0 - .05, 2.86, YW - Y0 + .05, .03), (1.01, .06, 1.91, 1.98, .05), (1.21, 1.42, 1.71, 1.58, -.05, 'reveal'),
       (.26, 1.22, .86, 1.44, .045), (.33, 1.27, .79, 1.39, -.06, 'reveal'), (2.06, 1.22, 2.66, 1.44, .045), (2.13, 1.27, 2.59, 1.39, -.06, 'reveal')]
FR = [(-1.30, .56), (-1.15, .34), (-.65, .34), (-.42, .24), (.42, .24), (.65, .34), (1.15, .34), (1.30, .56), (1.30, .70), (1.12, .80), (.52, .80), (.38, .92), (-.38, .92), (-.52, .80), (-1.12, .80), (-1.30, .70)]
WR, WB, WZ = .45, .90, 2.75                       # wheel radius, half wheelbase, bogie centre
XT = 1.425                                         # tread centre: the game's rails run at x +-1.45

def wheel(n):
    pr = [(-.05, .0), (-.075, .47, 'wheelb', 'disc'), (-.042, .476, 'tread', 'strip'), (.065, .444, 'tread', 'strip'), (.045, .0, 'wheel', 'disc')]
    if n < 10: pr = [(-.06, .47), pr[3][:1] + (.45, 'tread', 'strip'), pr[4]]
    return lathe((0, 0, 0), (1, 0, 0), [(a[0], a[1], *(a[2:] or ('wheel', 'disc'))) for a in pr], n)

def grab(a, b, out, r=.014, n=3):
    a, b, out = A(a, float), A(b, float), A(out, float); return tube([a, a + out, b + out, b], r, n)

def vent(x, z, n):
    y = RYC + math.sqrt(RR ** 2 - x * x); g = lathe((x, y - .04, z), (0, 1, 0), [(0, .13, 'vent', 'strip'), (.12, .105, 'vent', 'strip')], n)
    return g.add(lathe((x, y - .04, z), (0, 1, 0), [(.10, .105, 'ventc', 'disc'), (.12, .205, 'dark', 'strip'), (.17, .20, 'vent', 'strip'), (.245, .0, 'ventc', 'disc', ((.6, .5), (1, 0)))], n))

def end_kit(L, front):
    """What hangs on one end, written for the rear (-z)."""
    g = Geo(); n8, n12 = (10, 12) if not L else (5, 6)
    g.add(box((-1.4, .72, -4.17), (1.4, 1.04, -4.03), '-z+x-x+y-y', {'-z': 'beam'}))
    for i, x in enumerate((.90, -.90)):
        o = (x, .90, -4.17); b = Geo()
        if not L:
            b.add(lathe(o, (0, 0, -1), [(0, .135, 'bufs', 'strip'), (.15, .10, 'bufs', 'strip'), (.15, .062, 'dark', 'strip'), (.24, .062, 'rod', 'strip')], 8))
            b.add(lathe(o, (0, 0, -1), [(.235, .0, 'bufb', 'disc'), (.245, .21, 'bufb', 'disc'), (.29, .21, 'bufs', 'strip'), (.325, .0, 'bufh', 'disc', ((1, .35), (1, 0)))], 16))
        else:
            b.add(lathe(o, (0, 0, -1), [(0, .12, 'bufs', 'strip'), (.24, .09, 'bufs', 'strip')], 4)); b.add(lathe(o, (0, 0, -1), [(.235, .0, 'bufb', 'disc'), (.28, .21, 'bufb', 'disc'), (.325, .0, 'bufh', 'disc')], 7))
        g.add(b, uniq=None if i == 0 else False)
    # draw hook and screw link
    hk = [(-4.17, .84), (-4.17, .95), (-4.33, .955), (-4.345, 1.01), (-4.41, 1.02), (-4.45, .93), (-4.40, .84), (-4.30, .82)]
    if not L:
        c = A([-4.31, .90])
        for sx in (.03, -.03):
            for a, b in zip(hk, hk[1:] + hk[:1]):
                P = [(sx, c[1], c[0]), (sx, a[1], a[0]), (sx, b[1], b[0])]; q = [(.3 + (z + 4.31) * 1., .1 + (y - .9) * .5) for _, y, z in P]
                if sx > 0: P, q = P[::-1], q[::-1]
                g.tri(P, q, 'gen', uniq=False)
        for a, b in zip(hk[1:], hk[2:] + hk[:1]): g.quad([(.03, a[1], a[0]), (-.03, a[1], a[0]), (-.03, b[1], b[0]), (.03, b[1], b[0])][::1], [(0, 0), (.06, 0), (.06, .1), (0, .1)], 'gen', uniq=False)
        g.add(tube([(.055, .92, -4.36), (.06, .62, -4.31), (-.06, .62, -4.31), (-.055, .92, -4.36)], .02, 4))
        g.add(tube([(0, .66, -4.31), (0, .42, -4.28)], .028, 5))
        for sx in (.42, -.42): g.add(tube([(sx, .80, -4.17), (sx * 1.0, .78, -4.27), (sx * .97, .60, -4.33), (sx * .90, .47, -4.28), (sx * .84, .46, -4.20)], [.03, .03, .028, .028, .034], 4, 'hose'))
    else: g.add(box((-.05, .80, -4.42), (.05, 1.0, -4.17), '-z+x-x+y-y'))
    # sill step, ladder, grab irons, corner steps
    g.add(box((-.50, 1.0, -4.34), (.50, 1.035, -4.05), '+y-z+x-x', {'+y': 'tread2'}))
    lx = .98
    if not L:
        for x in (.56, -.56): g.add(grab((x, 1.45, -4.05), (x, 2.45, -4.05), (0, 0, -.11), .016, 4))
        g.add(grab((-1.32, 1.2, -4.05), (-1.32, 1.85, -4.05), (0, 0, -.09)))
        for x in (1.24, -1.24):
            g.add(box((x - .16, .30, -4.16), (x + .16, .33, -3.96), '+y-y-z+z', {'+y': 'tread2'}), uniq=False)
            for s in (-.16, .16): g.quad([(x + s, .30, -4.13), (x + s, .74, -4.13), (x + s, .74, -4.0), (x + s, .30, -4.0)], [(0, 0), (.44, 0), (.44, .12), (0, .12)], 'gen', uniq=False); g.quad([(x + s, .30, -4.0), (x + s, .74, -4.0), (x + s, .74, -4.13), (x + s, .30, -4.13)], [(0, .12), (.44, .12), (.44, 0), (0, 0)], 'gen', uniq=False)
    return g

def lamp(L):
    g = Geo(); lx = .98
    if not L:
        for s in (-.19, .19): g.add(tube([(lx + s, 1.02, -4.17), (lx + s, 2.82, -4.17), (lx + s, 3.14, -4.10)], .020, 3))
        for i in range(8): y = 1.14 + i * .235; g.add(tube([(lx - .19, y, -4.17), (lx + .19, y, -4.17)], .015, 3))
    x, y, z = -.98, 1.33, -4.09          # tail lamp: lantern on a bracket, red lens astern and to the side
    g.add(box((x - .13, y, z - .24), (x + .13, y + .34, z), '-z-x+x+y', {'-z': 'lens', '-x': 'lampb', '+x': 'lampb'}))
    if not L:
        g.add(lathe((x, y + .34, z - .12), (0, 1, 0), [(0, .15, 'dark', 'strip'), (.05, .10, 'vent', 'strip'), (.07, .055, 'vent', 'strip'), (.13, .055, 'vent', 'strip'), (.15, .0, 'dark', 'disc')], 7), uniq=False)
        g.add(box((x - .10, y - .05, z - .22), (x + .10, y, z + .04), '-y-z+x-x'))
        g.add(lathe((x, y + .175, z - .235), (0, 0, -1), [(0, .125, 'gen', 'strip'), (.045, .115, 'gen', 'strip')], 10), uniq=False)
        g.add(grab((x - .08, y + .36, z - .12), (x + .08, y + .36, z - .12), (0, .15, 0), .010))
    return g

def build(L, gun):
    G = Geo(); H = Geo()                              # H: the half that is turned round for the other side
    so = [(0, 0), (2 * ZB, 0), (2 * ZB, S1), (2 * ZB, S2), (0, S2), (0, S1)]
    H.add(layered(so, [((0, S1), (2 * ZB, S1))], [] if L else SIDE, side_pos, side_nrm, 'side'))
    na = 3 if L else NARC; W = 2 * ZR
    ro = [(0, -.05)] + [(W, -.05)] + [(W, RS * i / na) for i in range(na + 1)] + [(0, RS * i / na) for i in range(na, -1, -1)]
    H.add(layered(ro, [((0, RS * i / na), (W, RS * i / na)) for i in range(na)], [] if L else [(r - .045, 0, r + .045, RS + 1, .03) for r in RIB], roof_pos, roof_nrm, 'roof', uvf=lambda p: (p[0], p[1] + .05)))
    H.quad([(XE - .02, YE - .01, ZR), (XE - .02, YE - .01, -ZR), (RX, RY - .05, -ZR), (RX, RY - .05, ZR)], [(0, 0), (.5, 0), (.5, .1), (0, .1)], 'dark')
    eo = end_out(); H.add(layered(eo, [], [] if L else END, end_pos, lambda p, c: A([0, 0, -1.]), 'end'))
    if not L: # lead-in under the roof overhang at the end
        for i in range(8):
            a0, a1 = AM - i * AM / 4, AM - (i + 1) * AM / 4; f = lambda a, r: (r * math.sin(a), RYC + r * math.cos(a))
            (xa, ya), (xb, yb) = f(a0, RR), f(a1, RR); H.quad([(xa, ya - .05, -ZR), (xb, yb - .05, -ZR), (xb, yb + .03, -ZR), (xa, ya + .03, -ZR)], [(i * .2, 0), (i * .2 + .2, 0), (i * .2 + .2, .08), (i * .2, .08)], 'trim', uniq=False)
    # solebar, floor
    H.quad([(1.30, .80, ZB), (1.30, .80, -ZB), (1.30, 1.0, -ZB), (1.30, 1.0, ZB)], [(0, 0), (8.1, 0), (8.1, .2), (0, .2)], 'sole')
    if not L: H.quad([(1.30, .80, -ZB), (1.30, .80, ZB), (1.18, .80, ZB), (1.18, .80, -ZB)], [(0, 0), (2.4, 0), (2.4, .08), (0, .08)], 'trim'); H.quad([(1.18, .80, -ZB), (1.18, .80, ZB), (1.18, .99, ZB), (1.18, .99, -ZB)], [(0, 0), (.5, 0), (.5, .1), (0, .1)], 'dark')
    for k in range(1 if L else 2):
        z0, z1 = (ZB, -ZB) if L else (ZB - k * ZB, -k * ZB); H.quad([(0, .99, z0), (0, .99, z1), (XB, .99, z1), (XB, .99, z0)][::1], [(0, 0), (2, 0), (2, 1.35), (0, 1.35)], 'under', uniq=k == 0)
    H.add(end_kit(L, False))
    # window shutters dropped open, each hung a little differently
    lit = [16, 23, 12, 20, 8, 24]
    for i, w in enumerate(WIN):
        p, up = side_pos(w, WS - .135, .05), None; a = math.radians(-lit[i] - 13); d = A([math.sin(-a), -math.cos(a), 0]); q = p + d * .20; Z = A([0, 0, .33]); th = A([math.cos(a), math.sin(-a), 0]) * .016
        H.quad([p + Z, q + Z, q - Z, p - Z][::-1], [(.7, .21), (.7, 0), (0, 0), (0, .21)], 'flapi', uniq=i == 0)
        H.quad([p + Z, q + Z, q - Z, p - Z], [(0, .21), (0, 0), (.7, 0), (.7, .21)], 'flap', uniq=i == 0)
        if not L: # closing plate edge
            t = A([-d[1], d[0], 0]) * .014
            H.quad([q + Z, q + Z + t, q - Z + t, q - Z], [(0, 0), (0, .03), (.66, .03), (.66, 0)], 'gen', uniq=False)
    if not L:
        # door furniture: hangers on the top rail, long handle, catch
        for u in (3.55, 4.55): p = side_pos(u, 1.695, .08); H.add(box(p - A([.02, .10, .05]), p + A([.045, .05, .05]), '+x+z-z-y+y'))
        H.add(grab(side_pos(4.62, .62, .06), side_pos(4.62, 1.22, .06), (.055, 0, 0), .014, 4)); H.add(grab(side_pos(3.12, .55, .0), side_pos(3.12, 1.45, .0), (.09, 0, 0)))
        H.add(box((1.30, .50, -.62), (1.56, .535, .62), '+y+x-y+z-z', {'+y': 'tread2'}), uniq=False)
        for z in (-.5, .5): H.add(tube([(1.33, .84, z), (1.40, .52, z)], .018, 3)); H.add(tube([(1.30, .84, z), (1.54, .52, z)], .014, 3))
    # truss rods under the body
    if not L: H.add(tube([(1.12, .80, 1.62), (1.12, .52, .75), (1.12, .52, -.75), (1.12, .80, -1.62)], .022, 4)); [H.add(box((1.08, .52, z - .05), (1.16, .82, z + .05), '+x-x+z-z')) for z in (-.75, .75)]
    # bogie half: side frame, axle boxes, springs, wheels
    fz = WZ
    def fpos(u, v, h): return A([1.50 + h, v, fz - u])
    for s in (1, -1):
        B = Geo()
        if not L:
            B.add(layered(FR, [], [(-.30, .42, .30, .76, -.075, 'dark')], lambda u, v, h: A([1.55 + h, v, -u]), lambda p, c: A([1., 0, 0]), 'frame', uvf=lambda p: (p[0] + 1.32, p[1] - .23), rim=-.06))
            c = (1.49, .55, 0.)
            for a, b in zip(FR, FR[1:] + FR[:1]): B.tri([c, (1.49, b[1], -b[0]), (1.49, a[1], -a[0])], [(.25, .15), (.25 + b[0] * .15, b[1] * .3), (.25 + a[0] * .15, a[1] * .3)], 'dark', uniq=False)
            for z in (-.15, .15): B.add(lathe((1.512, .43, z), (0, 1, 0), [(0, .085, 'coil', 'strip'), (.32, .085, 'coil', 'strip')], 7), uniq=z < 0)
        else: B.add(box((1.49, .32, -1.25), (1.55, .84, 1.25), '+x-x+y-y+z-z', {'+x': 'frame'}))
        for j, z in enumerate((-WB, WB)):
            if not L: B.add(box((1.52, .31, z - .14), (1.60, .61, z + .14), '+x+y-y+z-z', {'+x': 'abox'}), uniq=j == 0)
            B.add(wheel(8 if L else 14), rx(.4 + 1.1 * j + s * .3), (XT, WR, z), uniq=j == 0)
            if not L:
                for q in (-1, 1): B.add(box((XT - .06, .33, z + q * .50 - .045), (XT + .05, .62, z + q * .50 + .025), '+x+z-z'), uniq=False)
        H.add(B, t=(0, 0, s * fz), uniq=None if s > 0 else False)
    G.add(H); G.add(H, R180, uniq=False)
    # across the wagon
    for s in (1, -1):
        for z in (-WB, WB): G.add(tube([(-XT, WR, s * fz + z), (XT, WR, s * fz + z)], .075, 6)) if not L else 0
        if not L:
            G.add(box((-1.49, .46, s * fz - .17), (1.49, .74, s * fz + .17), '+z-z-y'))
        for z in (0.55, 1.45): G.add(box((-1.18, .84, s * z - .05), (1.18, .99, s * z + .05), '+z-z-y')) if not L else 0
    G.add(box((-.17, .76, -4.05), (.17, .99, 4.05), '+x-x-y'))
    # battery box one side, air tanks and brake cylinder the other
    G.add(box((.72, .44, -.475), (1.09, .86, .475), '+x-x-y+z-z', {'+x': 'batt'}))
    for i, (x, y, r) in enumerate(((-.86, .62, .17),) if L else ((-.86, .62, .17), (-.46, .60, .15))):
        G.add(lathe((x, y, -.68), (0, 0, 1), [(-.05, .0, 'tankc', 'disc'), (0, r, 'tankc', 'disc', ((-1, 0), (-.7, .7))), (1.36, r, 'tank', 'strip'), (1.41, .0, 'tankc', 'disc', ((.7, .7), (1, 0)))], 6 if L else (12, 8)[i]), uniq=None if i == 0 else False)
    if not L:
        G.add(lathe((.40, .66, -1.35), (0, 0, 1), [(0, .0, 'tankc', 'disc'), (0, .15, 'tankc', 'disc'), (.42, .15, 'gen', 'strip'), (.46, .04, 'dark', 'disc'), (.95, .035, 'rod', 'strip')], 8), uniq=False)
        G.add(tube([(-.42, .78, 4.15), (-.62, .74, 2.0), (-.62, .74, -2.0), (-.42, .78, -4.15)], .028, 4))
    # roof: walkway, vents, stove pipe, hatch
    for s in (1, -1):
        w = Geo(); y = YC + .055
        if not L:
            for i in range(3):
                x = -.36 + i * .25; v = i * .25; e = [0, .012, -.006][i]
                for z0, z1, uq in ((1.42, 4.10, True),) if gun else ((1.42, 4.10, True), (.62, 1.41, False)):
                    u0 = 0 if uq else 1.0 + i * .2; u1 = u0 + z1 - z0 if not uq else 2.7
                    w.quad([(x + .22, y + e, z0), (x, y + e, z0), (x, y + e, z1), (x + .22, y + e, z1)], [(u0, v + .22), (u0, v), (u1, v), (u1, v + .22)], 'wood', uniq=uq)
                    for xx, fl in (((x, 1),) if i == 0 else ((x + .22, 0),) if i == 2 else ()):
                        q = [(xx, y + e - .035, z0), (xx, y + e - .035, z1), (xx, y + e, z1), (xx, y + e, z0)]; t = [(u0, v + .10), (u1, v + .10), (u1, v + .13), (u0, v + .13)]
                        w.quad(q[::-1] if not fl else q, t[::-1] if not fl else t, 'wood', uniq=False)
                    w.quad([(x + .22, y + e - .035, z1), (x + .22, y + e, z1), (x, y + e, z1), (x, y + e - .035, z1)], [(2.6, v + .22), (2.65, v + .22), (2.65, v), (2.6, v)], 'wood', uniq=False)
            for z in (1.47, 2.70, 3.95) if gun else (.72, 1.47, 2.70, 3.95): w.add(box((-.42, YC - .06, z - .035), (.42, y - .03, z + .035), '+z-z+x-x+y'))
        else:
            z0 = 1.42 if gun else .62; w.quad([(.36, y, z0), (-.36, y, z0), (-.36, y, 4.1), (.36, y, 4.1)], [(0, .74), (0, 0), (2.7, 0), (2.7, .74)], 'wood', uniq=False); w.quad([(.36, y - .12, z0), (.36, y, z0), (.36, y, 4.1), (.36, y - .12, 4.1)], [(0, .1), (0, .13), (2.7, .13), (2.7, .1)], 'wood', uniq=False)
        G.add(w, None if s > 0 else R180, uniq=None if s > 0 else False)
    for i, (x, z) in enumerate(((.80, 3.35), (.80, 1.75), (-.80, -3.35), (-.80, -1.75))): G.add(vent(x, z, 8) if not L else box((x - .14, 3.10, z - .14), (x + .14, 3.32, z + .14), '+x-x+z-z+y', {'+y': 'ventc'}), uniq=None if i == 0 else False)
    if not L:
        px, pz = -.86, 2.55; py = RYC + math.sqrt(RR ** 2 - px * px)
        G.add(lathe((px, py - .06, pz), (0, 1, 0), [(0, .15, 'vent', 'strip'), (.08, .075, 'vent', 'strip'), (.30, .072, 'gen', 'strip'), (.30, .0, 'dark', 'disc')], 7), uniq=False)
        G.add(lathe((px, py - .06, pz), (0, 1, 0), [(.325, .0, 'dark', 'disc'), (.33, .15, 'dark', 'disc'), (.395, .0, 'ventc', 'disc')], 7), uniq=False)
    if not gun:
        y0, y1 = YC - .06, YC + .095
        G.add(box((-.52, y0, -.52), (.52, y1, .52), '+x-x+z-z', {k: 'coam' for k in ('+x', '-x', '+z', '-z')}))
        if not L:
            lid = box((-.50, 0, -1.0), (.50, .035, 0), '+y-y+x-x+z-z', {'+y': 'hatch'}); lid.add(grab((-.18, .035, -.80), (.18, .035, -.80), (0, .055, 0), .013))
            for x in (-.3, .3): lid.add(box((x - .05, .03, -.10), (x + .05, .055, .05), '+y+x-x-z+z'))
            G.add(lid, rx(0.0), (0, y1, .50))
        else: G.quad([(-.5, y1, .5), (.5, y1, .5), (.5, y1, -.5), (-.5, y1, -.5)], [(0, 0), (1, 0), (1, 1), (0, 1)], 'hatch', uniq=False)
    G.add(lamp(L))
    if gun: G.add(turret(L))
    return G

def turret(L):
    g = Geo(); n = 10 if L else 32; o = (0, 0, 0); Y = (0, 1, 0)
    g.add(lathe(o, Y, [(3.02, 1.32, 'turb', 'strip'), (3.36, 1.32, 'turb', 'strip')], n, half=True))
    g.add(lathe(o, Y, [(3.36, 1.32, 'turb', 'strip'), (3.36, 1.10, 'dark', 'strip')], n, half=True), uniq=False)
    e = .26
    g.add(lathe(o, Y, [(3.36, 1.14, 'turw', 'strip'), (4.10, 1.04, 'turw', 'strip')], n, half=True))
    g.add(lathe(o, Y, [(4.10, 1.04, 'turt', 'disc'), (4.22, .84, 'turt', 'disc', ((.6, .8), (.9, .43))), (4.27, .0, 'turt', 'disc', ((.98, .2), (1, 0)))], n))
    # cupola, set back and to the side
    c = (.40, 0, -.42); m = 6 if L else 16
    g.add(lathe(c, Y, [(4.16, .42, 'cupw', 'strip'), (4.52, .39, 'cupw', 'strip')], m, half=True)); g.add(lathe(c, Y, [(4.52, .44, 'cupt', 'disc'), (4.56, .44, 'trim', 'strip'), (4.64, .0, 'cupt', 'disc', ((.9, .43), (1, 0)))][0 if 0 else 0:], m))
    # mantlet and barrel, laid 5 degrees up
    el = math.radians(-5); B = Geo(); k = (0, 3.76, 0)
    def mantlet():
        g = box((-.50, -.33, .78), (.50, .33, 1.24), '+z+x-x+y-y', {'+z': 'mant'}); o = Geo()      # cast shield: front drawn in to a blunt wedge
        for p, c, uv, u in zip(g.p, g.c, g.uv, g.u): k_ = np.where(p[:, 2] > 1, 1, 0)[:, None]; o.tri(p * (1 - k_ * A([.24, .20, 0])), uv, c, uniq=u)
        return o
    if not L:
        B.add(mantlet())
        B.add(lathe((0, 0, 1.20), (0, 0, 1), [(0, .30, 'gen', 'strip'), (.22, .25, 'gen', 'strip'), (.30, .20, 'dark', 'strip')], 12), uniq=False)
        B.add(lathe((0, 0, 1.2), (0, 0, 1), [(.10, .185, 'barrel', 'strip'), (1.25, .175, 'barrel', 'strip'), (1.27, .135, 'gen', 'strip'), (2.75, .115, 'barrel', 'strip'), (2.80, .165, 'gen', 'strip'), (3.10, .165, 'gen', 'strip'), (3.13, .14, 'gen', 'strip'), (3.13, .075, 'gen', 'strip'), (2.9, .07, 'dark', 'strip'), (2.9, .0, 'dark', 'disc')], 12), uniq=False)
        B.add(tube([(.22, -.05, 1.2), (.22, -.05, 2.15)], .045, 6)); B.add(tube([(-.22, -.05, 1.2), (-.22, -.05, 2.15)], .045, 6)); B.add(box((-.27, -.11, 2.10), (.27, .02, 2.17), '+z-z+x-x+y-y'))
    else:
        B.add(mantlet()); B.add(lathe((0, 0, 1.2), (0, 0, 1), [(0, .19, 'barrel', 'strip'), (1.25, .18, 'barrel', 'strip'), (3.1, .13, 'barrel', 'strip'), (3.1, .0, 'dark', 'disc')], 5), uniq=False)
    g.add(B, rx(el), k)
    if not L:
        for a in (1.9, -1.9, 2.75):
            R = ry(a); g.add(grab((-.16, 4.0, 1.04), (.16, 4.0, 1.04), (0, 0, .08), .014), R)
        g.add(box((-.62, 4.2, .20), (-.36, 4.36, .46), '+z-z+x-x+y'), ry(.3)); g.add(tube([(-.55, 4.2, -.45), (-.55, 4.7, -.45)], .02, 4))
        g.add(box((-.36, 3.50, -1.34), (.36, 3.84, -1.03), '+x-x-z+y-y', {'-z': 'batt'}), ry(-.55), uniq=False)
    return g

# ---------------------------------------------------------------- noise and scans
def fb(n, seed, lo=2, hi=256, p=1.0):
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((n, n))); k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)); k[0, 0] = 1
    a = np.fft.ifft2(f * np.where((k >= lo) & (k <= hi), k ** -p, 0)).real; return (a - a.mean()) / a.std()
NZ = [fb(1024, i, 2, 300, 1.75) for i in range(6)]; SM = [fb(1024, 20 + i, 2, 9, 1.2) for i in range(6)]; FN = fb(1024, 40, 20, 300, .6)
def nz(i, u, v, per=2.):
    """tileable noise, one tile = per metres (per may be (pu, pv))"""
    pu, pv = per if isinstance(per, tuple) else (per, per)
    return map_coordinates(NZ[i % 6], [(v / pv * 1024) % 1024, (u / pu * 1024) % 1024], order=1, mode='grid-wrap')
def nq(N, u, v, per): return map_coordinates(N, [(v / per * 1024) % 1024, (u / per * 1024) % 1024], order=1, mode='grid-wrap')
def scan(a, key='diff'): return np.asarray(Image.open(ph.texture(a, '1k')[key]).convert('RGB').resize((1024, 1024)), np.float32) / 255
SC = {a: scan(a) for a in ('rust_coarse_01', 'rusty_metal_04', 'weathered_planks', 'metal_plate_02')}
def tx(a, u, v, m=1.0): return np.stack([map_coordinates(SC[a][..., k], [(-v / m * 1024) % 1024, (u / m * 1024) % 1024], order=1, mode='grid-wrap') for k in range(3)], -1)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

class Cv:
    def __init__(s, name):
        s.name = name; c = CH[name]; x, y, w, h = c['px']; p = c['pad']; s.w, s.H = c['w'], c['h']; s.c = c
        s.U, s.V = np.meshgrid((np.arange(w) + .5 - p) / c['ru'], (h - p - np.arange(h) - .5) / c['rv'])
        z = lambda v=0.: np.full(s.U.shape, float(v)); s.h = z(); s.tone = z(1); s.red = z(); s.wood = z(); s.steel = z(); s.rust = z(); s.dust = z(.35); s.soot = z(); s.oil = z(); s.rub = z(); s.void = z(); s.chip = z(1); s.glow = np.zeros(s.U.shape + (3,)); s.glass = z(); s.rnd = np.random.default_rng(abs(hash(name)) % 1 + sum(map(ord, name)))
        s.o = s.rnd.random(2) * 9
    def m(s, u0, v0, u1, v1, b=.006, rot=0.):
        U, V = s.U - (u0 + u1) / 2, s.V - (v0 + v1) / 2
        if rot: U, V = U * math.cos(rot) + V * math.sin(rot), -U * math.sin(rot) + V * math.cos(rot)
        return np.clip(np.minimum((u1 - u0) / 2 - abs(U), (v1 - v0) / 2 - abs(V)) / b, 0, 1)
    def disc(s, u, v, r, b=.006): return np.clip((r - np.hypot(s.U - u, s.V - v)) / b, 0, 1)
    def up(s, u0, v0, u1, v1, h, b=.006, rot=0.): m = s.m(u0, v0, u1, v1, b, rot); s.h += h * m; return m
    def riv(s, P, r=.021, h=.013):
        ru, rv = s.c['ru'], s.c['rv']; H, W = s.U.shape; p = s.c['pad']
        for u, v in P:
            i, j = p + u * ru, H - p - v * rv; a, b = int(r * ru * 1.6) + 2, int(r * rv * 1.6) + 2
            x0, x1, y0, y1 = max(0, int(i) - a), min(W, int(i) + a), max(0, int(j) - b), min(H, int(j) + b)
            if x0 >= x1 or y0 >= y1: continue
            d = np.hypot(s.U[y0:y1, x0:x1] - u, s.V[y0:y1, x0:x1] - v) / r
            s.h[y0:y1, x0:x1] += h * np.sqrt(np.clip(1 - d * d, 0, 1)); s.rust[y0:y1, x0:x1] += np.exp(-((d - 1.1) / .25) ** 2) * s.rnd.random() * .55
    def row(s, u0, v0, u1, v1, pitch=.095, **k):
        n = max(2, round(math.hypot(u1 - u0, v1 - v0) / pitch)); j = s.rnd.normal(0, .0025, (n + 1, 2)); s.riv([(u0 + (u1 - u0) * i / n + j[i][0], v0 + (v1 - v0) * i / n + j[i][1]) for i in range(n + 1)], **k)
    def frame(s, u0, v0, u1, v1, pitch=.1, **k): [s.row(*q, pitch=pitch, **k) for q in ((u0, v0, u1, v0), (u0, v1, u1, v1), (u0, v0, u0, v1), (u1, v0, u1, v1))]
    def dent(s, a=.005, per=2.4): s.h += a * nq(SM[s.rnd.integers(6)], s.U + s.o[0], s.V + s.o[1], per * 1.5) * .7
    def dings(s, n, r=(.012, .045)):
        for _ in range(n):
            u, v, q = s.rnd.random() * s.w, s.rnd.random() * s.H, s.rnd.uniform(*r); d = np.hypot((s.U - u), (s.V - v) * s.rnd.uniform(.7, 1.3)) / q
            s.h += -q * .22 * np.exp(-d * d * 1.6) + q * .07 * np.exp(-((d - 1.25) / .3) ** 2); s.steel += .9 * ss(1., .55, d); s.rust += .5 * np.exp(-((d - 1.1) / .5) ** 2)
    def win(s, u0, v0, u1, v1, lum=1., panes=3, fig=True):
        """a lamp-lit cabin seen through a slit: hot spot near the lamp, dim corners, someone or something in the way, bars, dirt"""
        m = s.m(u0, v0, u1, v1, .004); W, Hh = u1 - u0, v1 - v0; x, y = (s.U - u0) / W, (s.V - v0) / Hh; lx, ly = s.rnd.uniform(.15, .85), s.rnd.uniform(.55, .95)
        d = np.hypot((x - lx) * W / Hh * .55, y - ly); L = .20 + .95 * np.exp(-(d / .75) ** 2) + .8 * np.exp(-(d / .22) ** 2)
        L *= 1 - .45 * ss(.32, .22, y) ; L *= 1 - .22 * ss(.0, .02, abs(x - s.rnd.uniform(.2, .8)) - .06) * 0
        if fig:
            fx = lx + s.rnd.choice([-1, 1]) * s.rnd.uniform(.22, .4); fx = fx if .08 < fx < .92 else 1 - fx; X = (x - fx) * W / Hh
            b = np.maximum(ss(1.15, .95, np.hypot(X / .26, (y - .62) / .30)), ss(1.1, .95, np.hypot(X / .62, (y + .10) / .52))); L *= 1 - .86 * b
        k = s.rnd.uniform(.1, .9); L *= 1 - .55 * ss(.03, .015, abs(x - k)) * (y > .1); L *= .82 + .07 * nz(2, s.U * 3 + u0, s.V * 3, .8)
        for i in range(1, panes): L *= 1 - .93 * ss(.016, .010, abs(x - i / panes))
        e = np.minimum(np.minimum(s.U - u0, u1 - s.U), np.minimum(s.V - v0, v1 - s.V)); L *= ss(-.002, .016, e)
        L = np.clip(L * lum, 0, 2.0); t = np.clip(L / 1.5, 0, 1)[..., None]; col = A([1., .40, .09]) * (1 - t) + A([1., .80, .46]) * t
        s.glow = np.maximum(s.glow, (col * np.clip(L, 0, 1.25)[..., None] ** .8 * .82) * m[..., None]); s.glass = np.maximum(s.glass, m)
        o = np.hypot(np.maximum(np.maximum(u0 - s.U, s.U - u1), 0), np.maximum(np.maximum(v0 - s.V, s.V - v1), 0)); s.glow += (A([1., .42, .12]) * .13 * lum)[None, None] * (np.exp(-o / .035) * (1 - m))[..., None]

# ---------------------------------------------------------------- painters
def p_side(c):
    c.dent(.007, 2.2); c.dust[:] = .30 + .5 * ss(.45, .0, c.V)
    lap = c.up(-1, .02, 9, .30, .012, .004)                                    # lower strake laps over the one above
    c.row(.12, .265, 3.2, .265); c.row(4.9, .265, 8.0, .265); c.row(.12, .06, 3.1, .06, pitch=.13); c.row(6.5, .06, 8.0, .06, pitch=.13)
    for a, b in ((0, 3.28), (4.82, 8.1)): c.row(a + .1, S1, b - .08, S1); c.row(a + .1, S2 - .035 if b < 4 else S2 - .015, b - .1, S2 - .035 if b < 4 else S2 - .015, pitch=.11, r=.017)
    for u in (1.70, 6.40): c.up(u - .06, .30, u + .06, S1 - .05, .013, .004); c.row(u - .034, .36, u - .034, S1 - .1); c.row(u + .034, .36, u + .034, S1 - .1)
    for u in PORT: c.up(u - .05, S1 + .05, u + .05, S2 - .06, .012, .004); c.row(u, S1 + .11, u, S2 - .1, pitch=.1)
    for u in (.045, 8.055): c.up(u - .05, 0, u + .05, S2, .014, .004); c.row(u, .07, u, S2 - .05, pitch=.1)
    for u in (3.24, 4.86): c.up(u - .045, .08, u + .045, 1.64, .014, .004); c.row(u, .14, u, 1.6, pitch=.11)
    for i, (u0, u1, t) in enumerate(((0, 1.7, .97), (1.7, 3.3, 1.09), (4.8, 6.4, .93), (6.4, 8.1, 1.05))): c.tone *= 1 + (t - 1) * c.m(u0, .3, u1, S1, .003); c.h += -.004 * np.sin(np.clip((c.U - u0) / (u1 - u0), 0, 1) * math.pi) * np.sin(np.clip((c.V - .3) / .7, 0, 1) * math.pi)
    for i, (u0, u1) in enumerate(((0, 1.2), (1.2, 2.2), (2.2, 3.3), (4.8, 5.9), (5.9, 6.9), (6.9, 8.1))): c.tone *= 1 + [.06, -.08, .03, -.04, .09, -.05][i] * c.m(u0, S1, u1, S2, .003)
    st = c.m(-1, .665, 3.29, .895, .003) + c.m(4.81, .665, 9, .895, .003); c.red += st
    for i, w in enumerate(WIN):
        c.frame(w - .355, WS - .118, w + .355, WS + .118, pitch=.118, r=.014, h=.009); c.win(w - .30, WS - .075, w + .30, WS + .075, [1, .85, 1.1, .75, 1.05, .45][i], fig=i in (0, 2, 3, 4))
        for d in (-.2, .2): c.up(w + d - .05, WS - .16, w + d + .05, WS - .125, .012)
    for i, u in enumerate(PORT): # firing port: ring, pivoted cover, dark hole on two
        c.up(u - .14, .31, u + .14, .59, .02, .006); c.frame(u - .115, .335, u + .115, .565, pitch=.23, r=.015); ring = c.disc(u, .45, .092, .005); c.h += .012 * ring
        if i in (1, 2): q = c.disc(u, .45, .062, .008); c.h -= .05 * q; c.void = np.maximum(c.void, q); cov = c.disc(u + .11, .55, .078, .005); c.h += .018 * cov; c.riv([(u + .06, .52)], r=.016)
        else: c.h += .014 * c.disc(u, .45, .07, .006); c.up(u - .085, .437, u + .085, .463, .012, .005); c.riv([(u, .45)], r=.018)
    # sliding door: frame of angle iron, two planks of plate, cross brace, slit, lock
    D = c.m(3.30, .09, 4.80, 1.64, .002) > 0; c.tone *= 1 - .10 * D; c.h -= .012 * (c.m(3.39, .18, 4.71, S1 - .04, .005) + c.m(3.39, S1 + .04, 4.71, 1.56, .005)); c.frame(3.345, .135, 4.755, 1.595, pitch=.105); c.row(3.4, S1, 4.7, S1, pitch=.105)
    c.up(4.02, .18, 4.08, S1 - .04, .010, .004); c.row(4.05, .24, 4.05, S1 - .1, pitch=.11, r=.016)
    for a, b in ((3.45, 3.98), (4.12, 4.66)): # diagonal
        t = (c.U - a) / (b - a); d = (c.V - (.22 + (.72 * t if a < 4 else .72 * (1 - t)))) * .60; q = np.clip((.026 - abs(d)) / .005, 0, 1) * (t > 0) * (t < 1); c.h += .012 * q
    c.up(3.76, WS - .10, 4.34, WS + .10, .014, .004); c.win(3.80, WS - .06, 4.30, WS + .06, .9, 2); c.up(4.52, .84, 4.72, .98, .02); c.riv([(4.56, .91), (4.68, .91)], r=.014)
    for (a, b) in ((.01, .07), (1.665, 1.725)): q = c.m(3.2, a, 6.4, b, .002); c.steel += q * .55 * ss(-.4, .8, nz(1, c.U, c.V, (1.6, .4))); c.riv([(u, (a + b) / 2) for u in np.arange(3.3, 6.4, .31)], r=.015, h=.008)
    c.up(.20, .37, .84, .63, .010, .004, .03); [c.riv([(.24 + .56 * i / 3, .40 + v + .018 * i)], r=.017) for i in range(4) for v in (0, .20)]; c.tone *= 1 + .22 * c.m(.20, .37, .84, .63, .004, .03)
    c.dings(26)

def p_roof(c):
    s = c.V - .05; c.dent(.008, 2.0); c.dust[:] = .62 + .25 * ss(.9, .1, s); c.chip[:] = .8
    for i in range(7):
        a, b = RIB[i] + .045, RIB[i + 1] - .045; c.tone *= 1 + [.05, -.09, .08, -.03, -.10, .06, .0][i] * c.m(a, 0, b, 2, .002)
        c.h += -.006 * np.sin(np.clip((c.U - a) / (b - a), 0, 1) * math.pi) * (.6 + .4 * nz(3, c.U, s, 1.7)); v = .74 + .02 * (i % 2); q = c.m(a, -.02, b, v, .004); c.h += .010 * q; c.row(a + .05, v - .035, b - .05, v - .035, r=.018)
        c.row(a + .03, .06, b - .03, .06, pitch=.12, r=.017)
    for r in RIB: c.row(r, .06, r, RS, pitch=.10, r=.018); c.h += .004 * c.m(r - .045, -1, r + .045, 3, .004)
    c.up(4.75, .22, 5.35, .60, .012, .004, -.05); [c.riv([(4.80 + .5 * i / 3, .27 + v - .025 * i)], r=.018) for i in range(4) for v in (0, .28)]; c.tone *= 1 - .22 * c.m(4.75, .22, 5.35, .6, .004, -.05); c.rust += .3 * c.m(4.75, .22, 5.35, .6, .004, -.05)
    c.soot += .8 * np.exp(-((c.U - 6.67) / .9) ** 2 - ((s - .95) / .7) ** 2) + .55 * ss(.9, 1.5, s); c.dings(30, (.012, .05))
    walk = np.exp(-((s - 1.12) / .16) ** 2) * ss(-.3, 1., nz(4, c.U, c.V, 1.3)); c.steel += .35 * walk

def p_end(c):
    c.dent(.007, 2.0); c.dust[:] = .28 + .5 * ss(.5, 0, c.V); v0 = YW - Y0
    c.up(-1, .0, 5, .26, .012, .004); c.row(.12, .225, .98, .225); c.row(1.95, .225, 2.8, .225)
    for a, b in ((.1, .92), (2.0, 2.82)): c.row(a, v0, b, v0); c.row(a, .05, b, .05, pitch=.13)
    for a in np.linspace(-.92, .92, 26): c.riv([(XW - (RR - .09) * math.sin(AM * a) * .985, RYC + (RR - .09) * math.cos(AM * a) - Y0)], r=.017)
    for s in (0, 1):
        f = lambda u: 2 * XW - u if s else u
        for q in np.linspace(.08, 1.70, 17): e = .1 + (.06 - .06 * q / v0 if q < v0 else (XW - XE) * (q - v0) / (YE - YW)) - .06 + .02; c.riv([(f(e), q)], r=.018)
    c.up(.62, .26, .74, v0 - .05, .012, .004); c.row(.655, .32, .655, .92); c.row(.705, .32, .705, .92); c.up(2.18, .26, 2.30, v0 - .05, .012, .004); c.row(2.215, .32, 2.215, .92); c.row(2.265, .32, 2.265, .92)
    c.tone *= 1 + .08 * c.m(0, .26, .68, v0, .003) - .07 * c.m(2.24, .26, 3, v0, .003) + .05 * c.m(0, v0, 1.0, 3, .003)
    c.red += c.m(-1, .665, 1.0, .895, .003) + c.m(1.92, .665, 4, .895, .003)
    for u in (.56, 2.36): c.frame(u - .27, 1.243, u + .27, 1.417, pitch=.135, r=.013, h=.009); c.win(u - .23, 1.27, u + .23, 1.39, .9 if u < 1 else .6, 2)
    # door: raised frame, two panels, hinges, slit, wheel lock
    c.up(.93, .02, 1.99, 2.06, .012, .004); c.row(.97, .1, .97, 1.98, r=.016); c.row(1.95, .1, 1.95, 1.98, r=.016); D = c.m(1.01, .06, 1.91, 1.98, .002) > 0; c.tone *= 1 - .12 * D
    c.h -= .012 * (c.m(1.10, .15, 1.82, .84, .005) + c.m(1.10, .93, 1.82, 1.33, .005)); c.frame(1.055, .105, 1.865, 1.935, pitch=.115, r=.017)
    for v in (.32, .95, 1.72): c.up(1.00, v - .035, 1.36, v + .035, .016); c.riv([(1.12, v), (1.22, v), (1.32, v)], r=.014); c.up(.985, v - .06, 1.02, v + .06, .03, .01)
    c.up(1.16, 1.375, 1.76, 1.625, .014, .004); c.win(1.21, 1.42, 1.71, 1.58, 1.1, 2)
    d = np.hypot(c.U - 1.70, c.V - .885); c.h += .03 * np.clip((.013 - abs(d - .085)) / .006, 0, 1) + .03 * c.disc(1.70, .885, .025); a = np.arctan2(c.V - .885, c.U - 1.70); c.h += .02 * (abs(np.sin(a * 2)) * d < .010) * (d < .085); c.steel += .6 * (abs(d - .085) < .016)
    c.soot += .3 * ss(1.9, 2.3, c.V); c.dings(14)

def p_plate(c, dust=.35, dings=1, rust=.0): c.dent(.003, 1.2); c.dust[:] = dust; c.dings(dings, (.006, .014)); c.rust += rust
def p_sole(c):
    p_plate(c, .55, 10, .15); c.h += .012 * (c.m(-1, 0, 9, .03) + c.m(-1, .17, 9, .2)); c.row(.1, .10, 8, .10, pitch=.27, r=.02)
    for u in np.arange(.9, 8, .9): c.up(u - .025, .03, u + .025, .17, .02)
def p_trim(c): p_plate(c, .3, 0, .05); c.h -= .01 * ss(.05, .08, c.V); c.steel += .35 * ss(.055, .08, c.V) * ss(-.6, 1., nz(1, c.U, c.V, .5)); c.rust += .4 * ss(.02, .0, c.V)
def p_reveal(c): p_plate(c, .1, 0); c.glow += (A([1., .45, .13]) * .55)[None, None] * (ss(.085, .0, c.V) * (.75 + .25 * nz(0, c.U, c.V, .3)))[..., None]
def p_flap(c): p_plate(c, .3, 2); [c.up(u - .035, .06, u + .035, .22, .012) for u in (.15, .55)]; c.riv([(u, v) for u in (.15, .55) for v in (.09, .15)], r=.012); c.up(.30, .03, .40, .055, .014)
def p_flapi(c): p_plate(c, .4, 1); c.steel += .2; c.glow += (A([1., .42, .12]) * .20)[None, None] * ss(0., .22, c.V)[..., None]
def p_rod(c): p_plate(c, .3, 0, .1); c.steel += .55 * ss(-.2, 1.1, nz(2, c.U, c.V, .5))
def p_gen(c): p_plate(c, .35, 0, .05); c.steel += .12
def p_dark(c): p_plate(c, .3, 0, .2); c.tone[:] = .72; c.chip[:] = .2
def p_under(c):
    p_plate(c, .7, 0, .35); c.tone[:] = 1.; c.oil += .2 * ss(0, 1.3, nz(3, c.U, c.V, 1.4))
    for u in np.arange(.2, 2, .4): c.h += .02 * c.m(u - .03, -1, u + .03, 3)
def p_wood(c):
    c.wood[:] = 1; c.h += .0025 * nz(1, c.U + .3, c.V, (1.6, .05)); c.dust[:] = .35
    for i in range(3): v = i * .25; c.tone *= 1 + [.10, -.20, .0][i] * c.m(-1, v, 4, v + .22, .001); c.riv([(u, v + q) for u in (.05, 1.28, 2.53) for q in (.05, .17)], r=.013, h=.006); c.steel += 0
    for u in (.05, 1.28, 2.53): c.rust += .35 * np.exp(-((c.U - u) / .03) ** 2)
    for i in range(3): e = np.minimum(abs(c.V - i * .25), abs(c.V - i * .25 - .22)); c.tone *= 1 - .45 * np.exp(-e / .008); c.tone *= 1 - .6 * np.exp(-abs(c.U - [.98, 1.72, 1.3][i]) / .006) * c.m(-1, i * .25, 4, i * .25 + .22)
    c.h -= .012 * (c.m(1.62, .25, 1.95, .33, .012, .1)); c.steel *= 0
def p_beam(c):
    p_plate(c, .4, 5); c.tone *= 1.05; c.row(.08, .27, 2.72, .27, pitch=.13); c.row(.08, .05, 2.72, .05, pitch=.13)
    for u in (.5, 2.3): c.up(u - .19, .0, u + .19, .32, .018, .005); c.riv([(u + a, .16 + b) for a in (-.15, .15) for b in (-.11, .11)], r=.024, h=.02)
    c.up(1.2, .04, 1.6, .28, .02, .005); c.riv([(a, b) for a in (1.24, 1.56) for b in (.08, .24)], r=.022, h=.018)
    for u in (.98, 1.82): q = c.disc(u, .24, .045); c.h += .015 * q
def p_wheel(c):
    r = np.hypot(c.U - .46, c.V - .46); a = np.arctan2(c.V - .46, c.U - .46); c.dust[:] = .5; c.oil += .4 * ss(.3, .05, r); n = 9
    sp = abs(((a * n / (2 * math.pi)) + .5) % 1 - .5) * 2 * math.pi / n * r; void = np.clip((r - .125) / .012, 0, 1) * np.clip((.345 - r) / .012, 0, 1) * np.clip((sp - (.036 - .03 * (r - .1))) / .010, 0, 1)
    c.h += -.045 * void; c.void = void * .92; c.h += .012 * np.clip((r - .37) / .008, 0, 1) - .004 * c.m(0, 0, 1, 1) + .03 * np.clip((.085 - r) / .01, 0, 1) - .02 * np.clip((.03 - r) / .005, 0, 1); c.steel += .8 * ss(.405, .43, r); c.rust += .25; c.riv([(.46 + .39 * math.cos(q), .46 + .39 * math.sin(q)) for q in np.arange(9) * 2 * math.pi / 9 + .35], r=.013)
def p_wheelb(c): p_plate(c, .5, 0, .4); r = np.hypot(c.U - .48, c.V - .48); c.h -= .03 * np.clip((r - .14) / .02, 0, 1) * np.clip((.36 - r) / .02, 0, 1); c.steel += .7 * ss(.40, .44, r); c.oil += .4
def p_tread(c): c.steel[:] = 1.1; c.rust += .12; c.dust[:] = .1; c.chip[:] = 0
def p_frame(c):
    p_plate(c, .6, 4, .12); c.oil += .25 * ss(.0, 1.2, nz(1, c.U, c.V, .9)); x, y = c.U - 1.32, c.V + .23
    # rib that follows the outline
    d = np.full(c.U.shape, 9.)
    for (a, b) in zip(FR, FR[1:] + FR[:1]): a, b = A(a), A(b); t = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]))
    c.h += .022 * np.clip((.045 - d) / .008, 0, 1)
    c.riv([(1.32 + s * u, v - .23) for s in (-1, 1) for u, v in ((.40, .40), (.40, .55), (.40, .72), (.54, .40), (.54, .55), (.54, .70), (1.12, .70), (1.2, .58), (.66, .73), (.9, .74))], r=.022, h=.016)
    for s in (-1, 1): c.up(1.32 + s * .47 - .115, .13, 1.32 + s * .47 + .115, .54, .010); c.up(1.32 + s * .9 - .19, .07, 1.32 + s * .9 + .19, .42, .008)
def p_abox(c): p_plate(c, .45, 1, .05); c.oil += .6 * ss(.2, .0, c.V); c.up(.045, .05, .215, .22, .018, .008); c.up(.10, .20, .16, .26, .02); c.riv([(a, b) for a in (.03, .23) for b in (.03, .25)], r=.014)
def p_coil(c): t = (c.V + c.U / .54 * .062) % .062 / .062; c.h += .02 * np.sqrt(np.clip(1 - ((t - .5) / .40) ** 2, 0, 1)); c.void = .85 * (abs(t - .5) > .42); c.oil += .5; c.dust[:] = .5; c.steel += .15
def p_batt(c):
    p_plate(c, .45, 3); c.tone *= .92
    for a, b in ((.03, .465), (.485, .92)): c.h -= .010 * c.m(a + .04, .05, b - .04, .33, .006); c.up(a, .345, b, .395, .012); c.up((a + b) / 2 - .03, .28, (a + b) / 2 + .03, .39, .022); [c.up(a + .10, v, b - .10, v + .018, .012) for v in (.09, .13, .17)]
    c.frame(.02, .02, .93, .40, pitch=.13, r=.011, h=.007)
def p_battt(c): p_plate(c, .6, 1)
def p_tank(c):
    p_plate(c, .5, 6, .08)
    for v in (.25, 1.05): c.h += .012 * c.m(-1, v, 9, v + .06); c.riv([(u, v + .03) for u in (.2, .74)], r=.018)
    c.row(0, .04, 1.08, .04, pitch=.06, r=.012); c.row(0, 1.32, 1.08, 1.32, pitch=.06, r=.012); c.row(.5, .08, .5, 1.28, pitch=.07, r=.011)
def p_tankc(c): p_plate(c, .4, 1, .1); r = np.hypot(c.U - .18, c.V - .18); c.h += .015 * np.clip((.035 - r) / .006, 0, 1); c.riv([(.18 + .14 * math.cos(a), .18 + .14 * math.sin(a)) for a in np.arange(14) * math.pi / 7], r=.010, h=.007)
def p_hatch(c):
    p_plate(c, .6, 5, .05); c.h += .010 * c.m(.10, .10, .90, .90) ; c.frame(.05, .05, .95, .95, pitch=.112, r=.017)
    for v in (.36, .62): c.up(.13, v, .87, v + .05, .012); c.row(.18, v + .025, .82, v + .025, pitch=.16, r=.012)
    c.steel += .4 * np.exp(-((c.U - .5) / .16) ** 2 - ((c.V - .80) / .07) ** 2)
def p_coam(c): p_plate(c, .45, 1, .1); c.row(.05, .05, .95, .05, pitch=.1, r=.017)
def p_vent(c): p_plate(c, .5, 2, .15); c.soot += .25
def p_ventc(c): p_plate(c, .6, 2, .15); r = np.hypot(c.U - .21, c.V - .21); c.h += .008 * np.clip((.03 - r) / .005, 0, 1); c.soot += .3; c.riv([(.21 + .165 * math.cos(a), .21 + .165 * math.sin(a)) for a in np.arange(8) * math.pi / 4], r=.011, h=.007)
def p_bufs(c): p_plate(c, .35, 1, .15); c.steel += .5 * ss(.14, .2, c.V); c.oil += .3
def p_bufh(c): p_plate(c, .15, 0, .10); r = np.hypot(c.U - .22, c.V - .22); c.steel += 1.1 * ss(.205, .165, r + .012 * nz(1, c.U, c.V, 1.5)); c.oil += .6 * np.exp(-((r - .06) / .06) ** 2) * ss(-1.2, 1, nz(2, c.U, c.V, 1.2)); c.h += .0006 * np.sin(r / .0095 * 2 * math.pi)
def p_bufb(c): p_plate(c, .3, 0, .4)
def p_lampb(c): p_plate(c, .2, 1); q = c.disc(.12, .19, .034); c.h += .01 * c.disc(.12, .19, .05); c.glow += (A([1., .05, .02]) * .75)[None, None] * (q * .8)[..., None]; c.glass = q
def p_lens(c):
    p_plate(c, .2, 0); r = np.hypot(c.U - .12, c.V - .175); q = np.clip((.100 - r) / .006, 0, 1); c.h += .012 * np.clip((.115 - r) / .004, 0, 1); f = .72 + .28 * np.cos(r / .100 * 5 * 2 * math.pi)
    L = (.42 + .9 * np.exp(-((np.hypot(c.U - .115, c.V - .165)) / .042) ** 2)) * f; w = np.clip(L - .8, 0, .5)[..., None]; c.glow = (A([1., .035, .015])[None, None] * np.clip(L, 0, 1)[..., None] + w * A([0, .85, .45])) * q[..., None]; c.glass = q
def p_tread2(c): p_plate(c, .45, 0, .08); g = ((c.U / .055 + c.V / .055) % 1 < .24) & (((c.U - c.V) / .055 // 1) % 2 < 1) | ((c.U / .055 - c.V / .055) % 1 < .24) & (((c.U + c.V) / .055 // 1) % 2 < 1); c.h += .003 * gaussian_filter(g.astype(float), .8); c.steel += .45 * ss(-.4, .9, nz(2, c.U, c.V, .6))
def p_hose(c): c.rub[:] = 1; c.h += .003 * np.cos(c.U / .022 * 2 * math.pi); c.dust[:] = .4; q = c.m(-.1, -1, .045, 1) + c.m(.455, -1, .9, 1); c.rub *= 1 - q; c.steel += .4 * q
def p_turw(c):
    c.dent(.007, 1.8); w = c.w; c.dust[:] = .3; c.up(-1, .0, 9, .10, .012); c.row(.05, .05, w - .05, .05, pitch=.09); c.up(-1, .68, 9, .80, .010); c.row(.05, .71, w - .05, .71, pitch=.1)
    for i, u in enumerate((.02, .88, 1.73, 2.6, w - .02)): c.up(u - .06, .1, u + .06, .68, .013); c.row(u - .034, .15, u - .034, .64); c.row(u + .034, .15, u + .034, .64)
    for i in range(4): c.tone *= 1 + [.08, -.06, .03, -.09][i] * c.m(.86 * i, .1, .86 * (i + 1), .68, .003)
    for u in (.45, 2.17): c.up(u - .20, .36, u + .20, .52, .022); c.frame(u - .18, .375, u + .18, .505, pitch=.12, r=.011); c.win(u - .14, .41, u + .14, .47, .8, 1, False)
    c.red += c.m(-1, .56, 9, .66, .003) * 0; c.dings(12)
def p_turt(c):
    c.dent(.006, 1.8); c.dust[:] = .65; r = np.hypot(c.U - 1.08, c.V - 1.08); n = 40; c.riv([(1.08 + q * math.cos(a), 1.08 + q * math.sin(a)) for q in (.98, .80) for a in np.arange(n) * 2 * math.pi / n], r=.018)
    c.up(1.02, -1, 1.14, 3, .012, .004); c.row(1.055, .2, 1.055, 1.95); c.row(1.105, .2, 1.105, 1.95); c.tone *= 1 + .07 * (c.U > 1.08); c.soot += .3 * ss(.9, 0, c.V); c.dings(10)
def p_turb(c): p_plate(c, .6, 4, .12); c.h += .02 * c.m(-1, .12, 9, .24); c.row(.05, .07, c.w - .05, .07, pitch=.12, r=.022, h=.018)
def p_cupw(c): p_plate(c, .3, 3); c.up(-1, 0, 9, .05, .012); [(c.up(u - .11, .14, u + .11, .25, .016), c.win(u - .085, .175, u + .085, .22, .8, 1, False)) for u in (.22, .66, 1.10)]; c.row(.05, .025, 1.3, .025, pitch=.08, r=.013)
def p_cupt(c): p_plate(c, .6, 3); r = np.hypot(c.U - .45, c.V - .45); c.h += .012 * np.clip((.34 - r) / .006, 0, 1); c.riv([(.45 + .39 * math.cos(a), .45 + .39 * math.sin(a)) for a in np.arange(16) * math.pi / 8], r=.014); c.up(.33, .74, .57, .80, .02); c.up(.38, .14, .52, .17, .02)
def p_mant(c): p_plate(c, .3, 5); c.frame(.05, .05, .95, .61, pitch=.11, r=.021); c.h += .012 * c.disc(.5, .33, .27)
def p_barrel(c): p_plate(c, .2, 0); c.steel += .28 * ss(-.3, 1.2, nz(1, c.U, c.V, 1.)); c.oil += .5; c.dust *= .5

# ---------------------------------------------------------------- weathering: heights and masks -> colour, normal, ORM, light
def finish(c, ao):
    C = c.c; U, V = c.U + c.o[0], c.V + c.o[1]; dn = (C['ru'], C['rv']); n1, n2, n3 = nz(0, U, V, 3.1), nz(1, U, V, 1.1), nq(FN, U, V, .8)
    if C['edge']:
        d = np.minimum(np.minimum(c.U, c.w - c.U), np.minimum(c.V, c.H - c.V)); c.h -= .5 * C['edge'] * (1 - np.clip(d / C['edge'], 0, 1)) ** 2
    paint = (1 - c.wood) * (1 - c.rub)
    c.h += (.00016 * nq(FN, U, V, .6) + .0009 * nz(5, U, V, 1.2)) * paint
    G = lambda a, m: gaussian_filter(a, (max(.6, m * dn[1]), max(.6, m * dn[0])))
    hp = c.h - G(c.h, .016); conv, cav = np.clip(hp / .0035, 0, 1), np.clip(-hp / .0035, 0, 1); occ = np.exp(-np.clip(G(c.h, .035) - c.h, 0, 1) / .02)
    # colours (sRGB)
    lum = 1 + .03 * n1 + .025 * n2 + .02 * n3
    col = A([.235, .250, .250])[None, None] * (lum * c.tone)[..., None]
    fade = ss(-.6, 2.4, n1 + .5 * n2)[..., None]; col = col * (1 - .22 * fade) + A([.36, .365, .35]) * .22 * fade
    pl = tx('metal_plate_02', U, V, 1.6).mean(-1); col *= (1 + .55 * (pl - pl.mean()))[..., None]
    red = np.clip(c.red, 0, 1) * (1 - .9 * ss(1.15, 1.6, n2 + .35 * n3 + .5 * n1)); rc = A([.40, .085, .065])[None, None] * (lum * (.95 + .6 * (pl - pl.mean())))[..., None]; col = col * (1 - red[..., None]) + rc * red[..., None]
    rough = .60 + .05 * n2 - .05 * fade[..., 0]; metal = np.zeros_like(U)
    # chips: scanned flaking, driven by proud edges
    sc = tx('rusty_metal_04', U, V, 1.1); mk = 1 - np.clip((sc[..., 2] - .15) / .45, 0, 1); drive = (.62 * conv + .16 * ss(.6, 2., n1) + .10 * n3 * conv + .34 * mk * ss(1.0, 2.0, n1 + .6 * n2)) * c.chip
    prim = ss(.34, .42, drive) * paint; bare = np.clip(ss(.50, .60, drive) + ss(.55, .75, c.steel + .16 * n3 + .12 * n2), 0, 1) * paint * (1 - c.wood)
    mix = lambda a, b, m: a * (1 - m[..., None]) + b * m[..., None]
    col = mix(col, A([.33, .20, .145]) * (1 + .10 * n3)[..., None], prim * .85); rough += .12 * prim
    # scratches: fine, mostly along the train
    scr = ss(2.2, 2.7, nz(2, U, V, (3.5, .10))) * .5 * ss(0, 1, n1) * paint; bare = np.clip(np.maximum(bare, scr * .7 * c.chip), 0, 1)
    st = A([.46, .445, .42]) * (1 + .10 * n3 + .08 * n2)[..., None]; col = mix(col, st, bare); rough = rough * (1 - bare) + (.40 + .06 * n3) * bare; metal = np.maximum(metal, .88 * bare)
    # rust: seams, rivet rings, broken edges, and what runs out of them
    src = np.clip(cav * ss(-.1, 1.6, n2 + .6 * n1) * .8 + c.rust * ss(-1., .9, n2 + .4 * n3) + .45 * prim * ss(.1, 1., n2), 0, 1) * (1 - .8 * c.wood)
    run = np.zeros_like(src); k = math.exp(-1 / (.13 * dn[1])); acc = np.zeros(src.shape[1]); s2 = np.clip(src - .30, 0, 1)
    for i in range(src.shape[0]): acc = np.maximum(acc * k, s2[i]); run[i] = acc
    run = gaussian_filter(run, (0, .6)) * ss(-.3, 1.2, nz(3, U, V, (.35, 3.))); rm = np.clip(src * .85 + run * .55, 0, 1) * (1 - .55 * c.oil) * (1 - c.rub)
    rt = tx('rust_coarse_01', U, V, 1.3) * A([1.02, .95, .90]); col = mix(col, rt * (1 + .12 * n3)[..., None], np.clip(rm, 0, .92)); rough = rough * (1 - rm) + .86 * rm; metal *= 1 - rm
    if c.wood.any():
        w = tx('weathered_planks', V * 1., U, 1.4); g = w.mean(-1, keepdims=True); w = (w * .35 + g * .65) * A([.92, .84, .74]) * 1.15; w *= (c.tone * (1 + .07 * nz(1, U, V, (1.6, .05))))[..., None]
        col = mix(col, w, c.wood * (1 - .8 * ss(.003, .006, c.h) * 0)); rough = rough * (1 - c.wood) + .84 * c.wood; col = mix(col, rt * .8, np.clip(c.rust * c.wood * ss(-.5, 1, n2), 0, .7))
    col = mix(col, A([.075, .073, .07]) * (1 + .1 * n2)[..., None], c.rub); rough = rough * (1 - c.rub) + .72 * c.rub
    # rain streaks, soot, oil, dust (dust sits in corners and on ledges, wiped off proud edges)
    fine = nz(5, U, V, (.9, 9.)); rain = ss(.2, 2.2, fine) * .16 * paint; col *= (1 - rain)[..., None]
    so = np.clip(c.soot * ss(-1.2, 1.2, n1 + .4 * n2), 0, .85); col = mix(col, A([.075, .072, .07])[None, None] * np.ones_like(col), so * .8); rough = rough * (1 - so) + .9 * so; metal *= 1 - so
    oil = np.clip(c.oil * ss(-.8, 1.1, n2), 0, .85); col = mix(col, col * A([.40, .36, .32]), oil); rough = rough * (1 - oil) + .34 * oil
    fine2 = nz(2, U, V, (.45, 3.2)); led = np.clip((G(np.roll(c.h, 0), .01) - c.h) / .006, 0, 1); du = np.clip(c.dust * (.40 + .10 * n1 + .07 * n2 + .70 * led + .06 * n3 + .08 * fine2) - .28 * conv, 0, .66); col = mix(col, A([.50, .435, .345]) * (1 + .05 * n3)[..., None], du); rough = rough * (1 - du) + .92 * du; metal *= 1 - du
    col = mix(col, A([.018, .017, .017])[None, None] * np.ones_like(col), c.void); rough = rough * (1 - c.void) + .95 * c.void; metal *= 1 - c.void
    col = mix(col, A([.10, .07, .045])[None, None] * np.ones_like(col), c.glass); rough = rough * (1 - c.glass) + .18 * c.glass; metal *= 1 - c.glass
    AO = np.clip(occ * (.28 + .72 * ao), 0, 1); col *= (1 - .55 * (1 - occ) - .22 * (1 - ao))[..., None]
    gx, gy = np.gradient(c.h, axis=1) * dn[0], -np.gradient(c.h, axis=0) * dn[1]; q = 1.15; n = np.stack([-gx * q, -gy * q, np.ones_like(gx)], -1); L = np.linalg.norm(n[..., :2], axis=-1, keepdims=True); n[..., :2] *= np.minimum(1, 2.2 / np.maximum(L, 1e-6)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip(col, 0, 1), n, np.stack([AO, np.clip(rough, .2, 1), np.clip(metal, 0, 1)], -1), np.clip(c.glow, 0, 1)

def ao_bake(g, targets):
    """Occlusion between parts on the assembled wagon, baked on the one copy that owns each chart."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = 1.2
    S = T // 2; img = bpy.data.images.new('ao', S, S, float_buffer=True, is_data=True); mat = bpy.data.materials.new('m'); mat.use_nodes = True; t = mat.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; mat.node_tree.nodes.active = t
    def mesh(ix, nm):
        P = np.concatenate([g.p[i] for i in ix]); me = bpy.data.meshes.new(nm); me.from_pydata(P.tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist()); uv = np.concatenate([atlas_uv(g.c[i], g.uv[i]) for i in ix]); uv[:, 1] = 1 - uv[:, 1]
        me.uv_layers.new().data.foreach_set('uv', uv.astype(np.float32).ravel()); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); me.materials.append(mat); return o
    a = [i for i in range(len(g.p)) if g.u[i] and g.c[i] in targets]; s = set(a); o = mesh(a, 'a'); mesh([i for i in range(len(g.p)) if i not in s], 'b')
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.bake(type='AO', margin=8, margin_type='EXTEND'); r = np.array(img.pixels[:], np.float32).reshape(S, S, 4)[::-1, :, 0]
    return np.repeat(np.repeat(r, 2, 0), 2, 1)

def glb(path, meshes, imgs):
    J = dict(asset=dict(version='2.0', generator='ds_wagon.py'), scene=0, scenes=[dict(nodes=list(range(len(meshes))))], nodes=[], meshes=[], accessors=[], bufferViews=[], extensionsUsed=['KHR_materials_emissive_strength'], samplers=[dict(magFilter=9729, minFilter=9987)], images=[], textures=[]); B = bytearray()
    def view(b, **k): 
        while len(B) % 4: B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=len(b), **k)); B.extend(b); return len(J['bufferViews']) - 1
    def acc(a, ty, ct, tg, **k): J['accessors'].append(dict(bufferView=view(a.tobytes(), target=tg), componentType=ct, count=len(a), type=ty, **k)); return len(J['accessors']) - 1
    for i, (nm, g) in enumerate(meshes):
        P, N = np.concatenate(g.p), np.concatenate(g.n); N /= np.linalg.norm(N, axis=1, keepdims=True); UV = np.concatenate([atlas_uv(c, u) for c, u in zip(g.c, g.uv)])
        _, ix, inv = np.unique(np.round(np.hstack([P * 2e4, N * 500, UV * 2e4])).astype(np.int64), axis=0, return_index=True, return_inverse=True); P, N, UV = P[ix].astype(np.float32), N[ix].astype(np.float32), UV[ix].astype(np.float32); inv = inv.ravel().astype(np.uint16)
        J['meshes'].append(dict(name=nm, primitives=[dict(material=0, indices=acc(inv, 'SCALAR', 5123, 34963), attributes=dict(POSITION=acc(P, 'VEC3', 5126, 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), NORMAL=acc(N, 'VEC3', 5126, 34962), TEXCOORD_0=acc(UV, 'VEC2', 5126, 34962)))])); J['nodes'].append(dict(name=nm, mesh=i))
        print(nm, 'tris', len(inv) // 3, 'verts', len(P), 'min', P.min(0).round(3), 'max', P.max(0).round(3))
    for k, im in enumerate(imgs): b = io.BytesIO(); im.save(b, 'PNG'); J['images'].append(dict(bufferView=view(b.getvalue()), mimeType='image/png', name=['colour', 'normal', 'orm', 'light'][k])); J['textures'].append(dict(sampler=0, source=k))
    J['materials'] = [dict(name='ds_wagon', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1), occlusionTexture=dict(index=2), emissiveTexture=dict(index=3), emissiveFactor=[1, 1, 1], extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=3.0)))]
    while len(B) % 4: B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x4E4942) + B)

def main():
    M = {(L, g): build(L, g) for L in (0, 1) for g in (False, True)}
    for k, g in M.items(): print(k, len(g.p), {c: sum(1 for x in g.c if x == c) for c in sorted(set(g.c), key=lambda c: -g.c.count(c))[:14]})
    if '--geo' in sys.argv:
        for p, c in zip(M[0, False].p, M[0, False].c):
            if p[:, 0].max() > 1.6005: print(c, p.round(3).tolist())
        for k, g in M.items(): print(k, len(g.p))
        return
    gunc = {'turw', 'turt', 'turb', 'cupw', 'cupt', 'mant', 'barrel'}; own = {c for c in CH if not CH[c]['shared']}
    f = f'{OUT}/ao{T}.npz'
    if os.path.exists(f) and '--keepao' in sys.argv: a0, a1 = np.load(f).values()
    else: a0, a1 = ao_bake(M[0, False], own - gunc), ao_bake(M[0, True], gunc); np.savez(f, a0, a1)
    X = [np.zeros((T, T, 3)) for _ in range(4)]; X[1][..., 2] = 1; X[0][:] = .25; X[2][:] = (1, .8, 0)
    for n in CH:
        c = Cv(n); globals()['p_' + n](c); x, y, w, h = CH[n]['px']; sl = (slice(y, y + h), slice(x, x + w)); ao = np.ones((h, w)) * .85 if CH[n]['shared'] or n == 'barrel' else gaussian_filter(np.clip((a1 if n in gunc else a0)[sl], 0, 1), 2)
        for a, r in zip(X, finish(c, ao)): a[sl] = r
    H = T // 2; dn = lambda a: a.reshape(H, 2, H, 2, 3).mean((1, 3)); lin = lambda a: np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
    n = dn(X[1]); n /= np.linalg.norm(n, axis=-1, keepdims=True); im = [srgb(dn(lin(X[0]))), n * .5 + .5, dn(X[2]), srgb(dn(lin(X[3])))]
    im = [Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)) for a in im]
    for a, k in zip(im, ('col', 'nor', 'orm', 'emi')): a.save(f'{OUT}/{k}.png')
    for g, nm in ((False, 'ds_wagon'), (True, 'ds_gunwagon')): glb(f'{OUT}/{nm}_src.glb', [(nm, M[0, g]), (nm + '_lod', M[1, g])], im); glb(f'{OUT}/{nm}_near.glb', [(nm, M[0, g])], im)     # near only, for photo_scene.py
PACK = """import { createRequire } from 'module'; const q = createRequire('/tmp/gt/node_modules/x.js');
const { NodeIO } = q('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } = q('@gltf-transform/extensions'), F = q('@gltf-transform/functions'), M = q('meshoptimizer');
await M.MeshoptEncoder.ready; await M.MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': M.MeshoptEncoder, 'meshopt.decoder': M.MeshoptDecoder });
const d = await io.read(process.argv[2]);
await d.transform(F.reorder({ encoder: M.MeshoptEncoder }), F.quantize({ pattern: /^(NORMAL|TEXCOORD_0)$/, quantizeNormal: 10, quantizeTexcoord: 14 }));
d.createExtension(KHRMeshQuantization).setRequired(true); d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(process.argv[3], d);"""
def packed(n):
    """WebP textures (normals near-lossless) and meshopt; positions stay unquantised so both nodes keep identity transforms"""
    G = '/tmp/gt/node_modules/.bin/gltf-transform'; a, b = f'{OUT}/{n}_a.glb', f'{OUT}/{n}_b.glb'
    for c in ([G, 'webp', f'{OUT}/{n}_src.glb', a, '--slots', '{baseColor*,occlusion*,metallic*,emissive*}', '--quality', '88'], [G, 'webp', a, b, '--slots', 'normalTexture', '--near-lossless', 'true', '--quality', '60']): subprocess.run(c, check=True, stdout=subprocess.DEVNULL)
    open(f'{OUT}/pack.mjs', 'w').write(PACK); subprocess.run(['node', f'{OUT}/pack.mjs', b, f'{OUT}/{n}.glb'], check=True); os.remove(a); os.remove(b); print(n, 'packed KB', os.path.getsize(f'{OUT}/{n}.glb') // 1024)
main()
if '--geo' not in sys.argv: [packed(n) for n in ('ds_wagon', 'ds_gunwagon')]
