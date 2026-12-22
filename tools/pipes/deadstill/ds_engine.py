"""Deadstill armoured steam engine with ram: ds_engine (near) + ds_engine_lod (far), one atlas.

  python ds_engine.py OUTDIR [T] [--geo] [--keepao]      T = working texture size (4096, delivered at half)

glTF space throughout: metres, y up, +z forward, origin on the rail top. Same method, paint and fittings as ds_wagon.py (whose
helpers are repeated here so the recipe stands alone): flat charts measured in metres, plates, rivets and dings sculpted there as
true heights, then worn; occlusion baked with Cycles on the assembled engine. Left and right casing, cab and ram faces are
painted separately, so the two sides differ."""
import json, math, os, struct, subprocess, sys, io
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../factory/real'))
import polyhaven as ph

OUT = sys.argv[1]
T = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 4096
os.makedirs(OUT, exist_ok=True)
A = np.array

# ---------------------------------------------------------------- charts: name -> width, height (m), relative px/m
CH = {}
def chart(name, w, h, du, dv=None, edge=0., shared=False):
    CH[name] = dict(w=w, h=h, du=du, dv=dv or du, edge=edge, shared=shared)

# casing: sloped side then a round back; profile length s from the running board up to the crown
CZ1, CZ0 = 4.25, -2.15; CL = CZ1 - CZ0; CB, CW, CY0, CYC = 1.40, 1.28, 1.76, 2.75
CS1 = math.hypot(CB - CW, CYC - CY0); CSL = CS1 + CW * math.pi / 2
RW, RH = 3.2, 3.0                                  # ram face
# cab and bunker side
DZ, DL, DC = -2.15, 3.90, 2.20                     # front, whole length, cab length
P0, P1, P2, BT = (1.46, 1.00), (1.60, 2.05), (1.44, 3.70), 3.35
DS1 = math.hypot(P1[0] - P0[0], P1[1] - P0[1]); DS2 = DS1 + math.hypot(P2[0] - P1[0], P2[1] - P1[1]); DSB = DS1 + (BT - P1[1]) / (P2[1] - P1[1]) * (DS2 - DS1)
RX, RY, YC = 1.58, 3.66, 4.42; RR = (RX ** 2 + (YC - RY) ** 2) / (2 * (YC - RY)); AM = math.asin(RX / RR); RS = 2 * RR * AM; RYC = YC - RR; ZR1, ZR0 = -1.95, -4.62
AXR = .82; DRZ = (2.60, .75, -1.10); XT = 1.425; WR = .45; THR = -.62; CK = .30         # drivers, crank
for s in 'RL': chart('case' + s, CL, CSL, 185); chart('ram' + s, RW, RH, 215); chart('cab' + s, DL, DS2, 215)
chart('prow', 3.3, .62, 210)
chart('ramb', 5.1, 2.0, 95); chart('deck', 4.5, 1.5, 100)
chart('smoke', math.pi * 2.32, 1.30, 165); chart('sfront', 2.42, 2.42, 215)
chart('funnel', math.pi * 1.02, 2.25, 170); chart('dome', math.pi * 1.04, 1.45, 140)
chart('cabf', 3.2, 3.5, 150); chart('cabr', 3.2, 1.35, 170); chart('back', 3.2, BT - 1.0, 210)
chart('croof', 2.67, RS + .10, 150)
chart('coal', 2.8, 1.7, 190)
chart('sole', DL, .20, 190, 170); chart('rb', 7.8, .36, 130); chart('fbeam', 3.5, .52, 190, edge=.012)
chart('mframe', 8.6, 1.02, 130); chart('ash', 2.7, 1.25, 150); chart('ashr', 2.1, 1.25, 110)
chart('trim', 2.4, .08, 170, 200, shared=True); chart('reveal', .5, .08, 160, 200, shared=True)
chart('flap', .60, .21, 230, edge=.008); chart('flapi', .60, .21, 200, edge=.008)
chart('rod', 1.2, .12, 160, 160, shared=True); chart('gen', .8, .30, 170, edge=.012, shared=True); chart('dark', .5, .3, 110, shared=True)
chart('brass', .9, .34, 160, shared=True); chart('pipe', 1.6, .5, 130, shared=True)
chart('under', 2.0, 1.35, 90); chart('beam', 2.8, .32, 190, edge=.012)
chart('dwheel', 1.74, 1.74, 220); chart('dtread', 1.3, .34, 120, shared=True); chart('crod', 3.95, .28, 200)
chart('wheel', .92, .92, 210); chart('wheelb', .96, .96, 80); chart('tread', 1.45, .15, 120, 120)
chart('frame', 2.64, .70, 200); chart('abox', .26, .28, 240, edge=.012); chart('coil', .54, .30, 210)
chart('cyl', math.pi * .70, 1.10, 200); chart('cylc', .74, .74, 210); chart('chest', .80, .36, 200, edge=.012)
chart('batt', .95, .42, 190, edge=.012); chart('tank', 1.08, 2.0, 120); chart('tankc', .40, .40, 160)
chart('sand', 1.0, .62, 170, edge=.02); chart('sandt', 1.0, .84, 150, edge=.02)
chart('vent', .9, .26, 160); chart('ventc', .42, .42, 200)
chart('bufs', .85, .20, 160); chart('bufh', .44, .44, 220); chart('bufb', .44, .44, 80)
chart('lampb', .24, .34, 240, edge=.01); chart('lens', .24, .34, 280); chart('hlens', .84, .84, 230); chart('slens', .42, .42, 260); chart('drum', 1.4, .50, 160)
chart('tread2', 1.2, .28, 180, edge=.01); chart('hose', .5, .14, 150)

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
    lo, hi = .3, 2.2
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
            if h is None or hi - lo < 1e-6 or (rim is None): continue
        else:
            if None in (L[0][2], L[1][2]) or abs(L[0][2] - L[1][2]) < 1e-6: continue
            i, j, hi, k, c = max(L, key=lambda t: t[2]); lo = min(t[2] for t in L)
            kk = [t for t in L if t[2] == lo][0][3]; r = rects[kk] if kk >= 0 else rects[k]; r = r if len(r) > 5 else rects[k]; wc = r[5] if len(r) > 5 and lo < 0 else wall
        C = CH[wc]; ln = min(np.linalg.norm(vs[j] - vs[i]), C['w']); u = (vs[i][0] * 1.3 + vs[i][1]) % max(1e-3, C['w'] - ln) if ln < C['w'] else 0
        g.quad([pos(*vs[i], lo), pos(*vs[j], lo), pos(*vs[j], hi), pos(*vs[i], hi)], [(u, 0), (u + ln, 0), (u + ln, C['h']), (u, C['h'])], wc, uniq=False)
    return g

# ---------------------------------------------------------------- the engine
def ren(g, m):
    """mirrored copy for the left side, on its own charts where it has them"""
    o = Geo(); o.add(g, MX); o.u = [u and c in m for c, u in zip(o.c, o.u)]; o.c = [m.get(c, c) for c in o.c]; return o
unit = lambda v: A(v, float) / np.linalg.norm(v)

BANDS = [.07 + i * (CL - .14) / 6 for i in range(7)]
def case_pos(u, s, h):
    nl = unit((CYC - CY0, CB - CW))
    if s <= CS1 - 1e-6: t = s / CS1; x, y = CB + (CW - CB) * t, CY0 + (CYC - CY0) * t; n = nl
    else: a = (s - CS1) / CW; n = A([math.cos(a), math.sin(a)]); x, y = CW * n[0], CYC + CW * n[1]
    return A([x + n[0] * h, y + n[1] * h, CZ1 - u])
def case_nrm(p, c):
    if c[1] < CS1: return A([CYC - CY0, CB - CW, 0]) / CS1
    a = max(0, p[1] - CS1) / CW; return A([math.cos(a), math.sin(a), 0])
def rcv(t): k = max(0, 1 - t) ** 1.8; return A([2.558 - .42 * t, .14 + 2.11 * t, 6.12 + .30 * k]), A([0, .14 + 2.66 * t, 7.42 + 1.36 * k])
def ram_pos(u, v, h):
    f = lambda u, v: (lambda q: q[1] + (q[0] - q[1]) * u / RW)(rcv(v / RH)); p = f(u, v); n = np.cross(f(u + .01, v) - f(u - .01, v), f(u, min(v + .01, RH)) - f(u, v - .01)); return p + n / np.linalg.norm(n) * h
def ram_nrm(p, c): a = ram_pos(p[0], min(p[1], RH - .02), 0); return unit(ram_pos(p[0], min(p[1], RH - .02), .1) - a)
BARS = [(.56, .86), (1.31, 1.63), (2.07, 2.38)]
def cab_pos(u, s, h):
    nl, nu = unit((P1[1] - P0[1], P0[0] - P1[0])), unit((P2[1] - P1[1], P1[0] - P2[0]))
    if s < DS1 - 1e-6: t = s / DS1; x, y = P0[0] + (P1[0] - P0[0]) * t, P0[1] + (P1[1] - P0[1]) * t; n = nl
    elif s > DS1 + 1e-6: t = (s - DS1) / (DS2 - DS1); x, y = P1[0] + (P2[0] - P1[0]) * t, P1[1] + (P2[1] - P1[1]) * t; n = nu
    else: x, y = P1; n = unit(nl + nu)
    return A([x + n[0] * h, y + n[1] * h, DZ - u])
def cab_nrm(p, c): return A([P1[1] - P0[1], P0[0] - P1[0], 0]) / DS1 if c[1] < DS1 else A([P2[1] - P1[1], P1[0] - P2[0], 0]) / (DS2 - DS1)
WS = 2.02; WIN = [1.14, 1.80]                       # slit height, slit centres; the door is .10-.80
CABR = [(.82, DS1 - .05, DL, DS1 + .05, .03), (.10, .06, .80, 2.36, .05), (.24, WS - .075, .66, WS + .075, -.06, 'reveal'), (2.17, DS1 + .06, 2.27, 2.30, .035), (2.27, DSB - .10, DL, DSB, .045)]
CABR += [q for w in WIN for q in [(w - .31, WS - .15, w + .31, WS + .15, .045), (w - .23, WS - .075, w + .23, WS + .075, -.08, 'reveal')]]
def croof_pos(u, s, h):
    if s < -1e-6 or s > RS + 1e-6: g = 1 if s < 0 else -1; return A([g * (RX + h), RY - .05, ZR1 - u])
    a = AM - s / RR; r = RR + h; return A([r * math.sin(a), RYC + r * math.cos(a), ZR1 - u])
def croof_nrm(p, c):
    if c[1] < 0 or c[1] > RS: return A([1. if c[1] < 0 else -1., 0, 0])
    a = AM - p[1] / RR; return A([math.sin(a), math.cos(a), 0])
def prof_half(ys):
    f = lambda y: P0[0] + (P1[0] - P0[0]) * (y - P0[1]) / (P1[1] - P0[1]) if y < P1[1] else P1[0] + (P2[0] - P1[0]) * (y - P1[1]) / (P2[1] - P1[1])
    return [(f(y), y) for y in ys]
def roofline(n): return [((RR - .02) * math.sin(AM * (1 - i / n * 1.) * .93), RYC + (RR - .02) * math.cos(AM * (1 - i / n) * .93)) for i in range(0, 2 * n + 1)]
FR = [(-1.30, .56), (-1.15, .34), (-.65, .34), (-.42, .24), (.42, .24), (.65, .34), (1.15, .34), (1.30, .56), (1.30, .70), (1.12, .80), (.52, .80), (.38, .92), (-.38, .92), (-.52, .80), (-1.12, .80), (-1.30, .70)]
WB, BZ = .90, -4.35
FACE = lambda x, z: 0

def driver(L, th):
    """a big coupled wheel with real open spokes, outer face +x, crank throw at angle th"""
    g = Geo(); n = 14 if L else 26; X = (1, 0, 0); o = (0, 0, 0); C2 = .87
    if L:
        g.add(lathe(o, X, [(-.06, .84), (.07, .81, 'dtread', 'strip'), (.07, .66, 'dwheel', 'disc')], n)); g.add(lathe(o, X, [(-.06, .66, 'dwheel', 'disc'), (-.06, .84, 'dwheel', 'disc')], n), uniq=False)
    else:
        g.add(lathe(o, X, [(-.075, .67), (-.075, .85, 'dwheel', 'disc')], n), uniq=False)
        g.add(lathe(o, X, [(-.075, .85), (-.04, .86, 'dtread', 'strip'), (-.03, .825, 'dtread', 'strip'), (.07, .815, 'dtread', 'strip')], n))
        g.add(lathe(o, X, [(.07, .815), (.07, .68, 'dwheel', 'disc')], n))
        r = lathe(o, X, [(-.075, .67), (.07, .68, 'gen', 'strip')], n)
        for p, N, u in zip(r.p, r.n, r.uv): g.tri(p[::-1], u[::-1], 'gen', -N[::-1], False)
    m = 10 if L else 12
    for i in range(m):
        a = 2 * math.pi * (i + .5) / m; d = A([0, math.sin(a), math.cos(a)]); e = A([0, math.cos(a), -math.sin(a)]); w0, w1 = (.065, .05) if not L else (.075, .06)
        f = lambda r, w, x: d * r + e * w + A([x, 0, 0]); uv = lambda p: (C2 - p[2], C2 + p[1])
        q = [f(.14, w0, .055), f(.70, w1, .035), f(.70, -w1, .035), f(.14, -w0, .055)]
        if np.cross(q[1] - q[0], q[2] - q[0])[0] < 0: q = q[::-1]
        g.quad(q, [uv(p) for p in q], 'dwheel')
        b = [p * A([0, 1, 1]) + A([-.045, 0, 0]) for p in q][::-1]; g.quad(b, [uv(p) for p in b], 'dwheel', uniq=False)
        if not L:
            for k in (0, 2):
                P = [q[k], q[k] * A([0, 1, 1]) - A([.045, 0, 0]), q[k + 1] * A([0, 1, 1]) - A([.045, 0, 0]), q[k + 1]]
                fn = np.cross(P[1] - P[0], P[2] - P[0]); c_ = sum(P) / 4; side = fn @ (e if (c_ @ e) > 0 else -e); P = P if side > 0 else P[::-1]
                g.quad(P, [(0, 0), (.1, 0), (.1, .3), (0, .3)], 'gen', uniq=False)
    # hub, crank boss, counterweight (opposite the crank)
    g.add(lathe(o, X, [(-.08, .19), (.09, .18, 'gen', 'strip'), (.09, .0, 'dwheel', 'disc')], 6 if L else 12)); 
    if not L: g.add(lathe(o, X, [(-.09, .0, 'dark', 'disc'), (-.09, .19, 'dark', 'disc')], 8), uniq=False)
    k = 3 if L else 6; a0 = th + math.pi - .72; pa = [a0 + 1.44 * i / k for i in range(k + 1)]; ri = .46
    f = lambda r, a, x: A([x, r * math.sin(a), r * math.cos(a)])
    for a, b in zip(pa, pa[1:]):
        for x, sg in ((.062, 1), (-.055, -1)):
            q = [f(ri, a, x), f(.69, a, x), f(.69, b, x), f(ri, b, x)]; q = q if np.cross(q[1] - q[0], q[2] - q[0])[0] * sg > 0 else q[::-1]; g.quad(q, [(C2 - p[2], C2 + p[1]) for p in q], 'dwheel', uniq=sg > 0)
        if not L: q = [f(ri, a, .062), f(ri, a, -.055), f(ri, b, -.055), f(ri, b, .062)]; q = q if np.cross(q[1] - q[0], q[2] - q[0]) @ f(1, (a + b) / 2, 0) < 0 else q[::-1]; g.quad(q, [(0, 0), (0, .1), (.13, .1), (.13, 0)], 'gen', uniq=False)
    return g

def bar(a, b, w, t, ch='crod', uv0=(0, .02), out=(1, 0, 0), uniq=False, faces=4):
    """flat bar from a to b: width w in the wheel plane, thickness t outwards"""
    g = Geo(); a, b, o = A(a, float), A(b, float), A(out, float); d = unit(b - a); e = np.cross(o, d); L_ = np.linalg.norm(b - a); C = CH[ch]; L_ = min(L_, C['w'] - uv0[0]); wv = min(w, C['h'] - uv0[1])
    for n, s in ((o, e), (e, -o), (-o, -e), (-e, o))[:faces]:
        hh, ww = (t / 2, w / 2) if abs(n @ o) > .5 else (w / 2, t / 2)
        q = [a + n * hh - s * ww, b + n * hh - s * ww, b + n * hh + s * ww, a + n * hh + s * ww]; uv = [(uv0[0], uv0[1]), (uv0[0] + L_, uv0[1]), (uv0[0] + L_, uv0[1] + wv), (uv0[0], uv0[1] + wv)]
        if np.cross(q[1] - q[0], q[2] - q[0]) @ n < 0: q, uv = q[::-1], uv[::-1]
        g.quad(q, uv, ch, uniq=uniq and n is o)
    return g
SL = .105; axy = lambda z: AXR + (z - DRZ[1]) * SL     # the cylinder line slopes down to the main axle
def motion(L, th):
    g = Geo(); X = (1, 0, 0); pin = lambda i: A([0, AXR + CK * math.sin(th), DRZ[i] + CK * math.cos(th)]); xs, xc = 1.565, 1.665
    a, b = pin(2) + A([xs, 0, -.10]), pin(0) + A([xs, 0, .10]); g.add(bar(a, b, .18, .055, uniq=True))
    m = pin(1) + A([xc, 0, 0]); Lc = 2.45; zc = m[2] + 2.4
    for _ in range(20): zc = m[2] + math.sqrt(Lc ** 2 - (axy(zc) - m[1]) ** 2)
    x = A([xc, axy(zc), zc]); g.add(bar(m, x, .19, .06, uv0=(.6, .02)))
    if not L:
        for i in range(3): g.add(lathe(pin(i) + A([1.50, 0, 0]), X, [(0, .11), (.105 if i != 1 else .23, .11, 'gen', 'strip'), (.12 if i != 1 else .245, .0, 'brass', 'disc')], 8), uniq=False)
        g.add(lathe(x - A([.05, 0, 0]), X, [(0, .10), (.11, .10, 'gen', 'strip'), (.12, 0, 'gen', 'disc')], 8), uniq=False)
    # crosshead, slide bars, piston rod
    ax = unit((0, SL, 1)); Cc = A([xc, axy(4.55), 4.55])
    g.add(tube([x, Cc - ax * .5], .042, 4 if L else 6), uniq=False)
    if not L:
        g.add(box((xc - .07, x[1] - .19, zc - .13), (xc + .07, x[1] + .19, zc + .13)))
        for s in (-1, 1): p = Cc + A([0, s * .20, 0]); g.add(tube([p - ax * .5, p - ax * 1.98], .036, 4), uniq=False)
        e = Cc - ax * 1.98; g.add(box((1.20, e[1] - .30, e[2] - .05), (xc + .06, 1.70, e[2] + .03)))
    # cylinder with valve chest
    n = 9 if L else 14
    g.add(lathe(Cc - ax * .50, ax, [(0, .0), (0, .35, 'cylc', 'disc')], n), uniq=False)
    g.add(lathe(Cc - ax * .50, ax, [(0, .35), (.07, .35, 'cyl', 'strip'), (.07, .325, 'cyl', 'strip'), (.93, .325, 'cyl', 'strip'), (.93, .35, 'cyl', 'strip'), (1.0, .35, 'cyl', 'strip')] if not L else [(0, .34), (1.0, .34, 'cyl', 'strip')], n))
    g.add(lathe(Cc - ax * .50, ax, [(1.0, .35), (1.0, .20, 'cylc', 'disc'), (1.07, .14, 'cylc', 'disc'), (1.09, .0, 'cylc', 'disc')] if not L else [(1.0, .34), (1.06, 0, 'cylc', 'disc')], n))
    g.add(box((1.40, Cc[1] + .20, 4.12), (1.90, 1.70, 4.98), '+x+z-z', {'+x': 'chest'}))
    if not L:
        g.add(box((1.1, .92, 4.2), (1.45, 1.6, 4.9), '+z-z-y'))
        # valve gear: return crank, eccentric rod, slotted link, valve rod, combination lever
        rc = pin(1) + A([1.80, 0, 0]); ec = rc + A([0, .16 * math.sin(th + 2.0), .16 * math.cos(th + 2.0)]); lk = A([1.80, 1.30, 2.35])
        g.add(bar(rc, ec, .10, .04, uv0=(.2, .1))); g.add(bar(ec, lk + A([0, -.28, 0]), .075, .035, uv0=(1.4, .05)))
        for a, b in (((0, -.30, .03), (0, -.10, -.02)), ((0, -.10, -.02), (0, .12, -.02)), ((0, .12, -.02), (0, .32, .03))): g.add(bar(lk + A(a), lk + A(b), .13, .07, uv0=(.3, .05)))
        g.add(bar(lk + A([0, .16, 0]), (1.78, 1.56, 4.15), .06, .04, uv0=(1, .1))); g.add(bar((1.78, 1.58, zc + .22), (1.78, x[1] - .26, zc + .06), .06, .035, uv0=(2, .1)))
        g.add(box((1.18, 1.20, 2.27), (1.86, 1.27, 2.43), '+y-y+z-z+x')); g.add(tube([(1.86, 1.24, 2.35), (1.86, 1.70, 2.35)], .03, 4))
        for z in (4.2, 4.9): g.add(tube([Cc + A([.05, -.32, z - 4.55]), Cc + A([.05, -.44, z - 4.55]), Cc + A([.05, -.50, z - 4.45])], .022, 3))
    return g

def lamp_front(o, r, L, lens):
    g = Geo(); Z = (0, 0, 1); n = (10 if L else (18 if r > .3 else 12)); d = r * .95
    if L: g.add(lathe(o, Z, [(-d, .0), (-d * .8, r * .7, 'drum', 'strip'), (.04, r, 'drum', 'strip')], n)); g.add(lathe(o, Z, [(.04, r, 'x', 'x'), (.04, .0, lens, 'disc')], n)); return g
    g.add(lathe(o, Z, [(-d, r * .25), (-d * .8, r * .72, 'drum', 'strip', ((-1, .5), (-.4, 1))), (-d * .35, r * .93, 'drum', 'strip', ((-.4, 1), (0, 1))), (0, r * .93, 'drum', 'strip')], n)); g.add(lathe(o, Z, [(-d, .0), (-d, r * .25, 'gen', 'disc')], n), uniq=False)
    g.add(lathe(o, Z, [(-.02, r * .93), (-.01, r, 'brass', 'strip'), (.05, r, 'brass', 'strip'), (.055, r * .90, 'brass', 'strip'), (.02, r * .88, 'brass', 'strip')], n), uniq=False)
    g.add(lathe(o, Z, [(.02, r * .88), (.045, .0, lens, 'disc', ((1, .3), (1, 0)))], n))
    return g

def ram(L):
    g = Geo(); ln = [((0, v), (RW, v)) for v in ((1.0, 2.0) if L else (.24, 1.10, 1.86, 2.60))]
    rc = [(0, a, 2.95, b, .10) for a, b in BARS]
    if not L: rc = [(0, 0, RW, .22, .06), (0, 2.80, RW, RH, .05)] + rc
    H = layered([(0, 0), (RW, 0), (RW, RH), (0, RH)], ln, [] if L else rc, ram_pos, ram_nrm, 'ramR', rim=None if L else -.14)
    if L:
        for _, a, _, b, h in rc: q = [ram_pos(.1, a, h), ram_pos(2.95, a, h), ram_pos(2.95, b, h), ram_pos(.1, b, h)]; H.quad(q, [(.1, a), (2.95, a), (2.95, b), (.1, b)], 'ramR', uniq=False)
    H.quad([(2.52, .30, 6.24), (0, .30, 6.24), (0, 2.22, 6.05), (2.17, 2.22, 6.05)], [(2.55 - 2.52, 0), (2.55, 0), (2.55, 2), (2.55 - 2.17, 2)], 'ramb')
    H.tri([(2.52, .34, 6.24), (0, .34, 8.30), (0, .34, 6.24)][::1], [(0, 0), (2, 0), (2, 1.35)], 'under', uniq=False)
    H.tri([(2.19, 2.23, 6.05), (0, 2.23, 6.05), (0, 2.79, 7.40)], [(2.25 + 2.19, 0), (2.25, 0), (2.25, 1.45)], 'deck')
    if not L:
        for a, b, r in (((1.45, 1.5, 5.4), (2.28, 1.85, 6.08), .07), ((1.25, .75, 5.3), (2.35, .60, 6.2), .07), ((1.6, 1.25, 5.75), (2.42, 1.2, 6.14), .05)): H.add(tube([a, b], r, 6, 'pipe'), uniq=False)
        for x in (.75, 1.5): H.add(box((x - .03, .4, 5.92), (x + .03, 2.1, 6.2), '+x-x-z+y'), uniq=False)
        # towing eye and lamp bracket
        H.add(box((1.66, 2.16, 6.20), (1.78, 2.46, 6.36), '+x-x+z-z')); H.add(box((1.52, 2.44, 6.12), (1.92, 2.48, 6.52), '+y-y+x-x+z-z'))
    H.add(lamp_front(A([1.72, 2.69, 6.40]), .21, L, 'slens'))
    g.add(H); g.add(ren(H, {'ramR': 'ramL', 'ramb': 'ramb', 'deck': 'deck'} if 0 else {'ramR': 'ramL'}))
    # keep the shared back plate and deck charts whole: the left half continues the same chart
    k = len(H.p)
    for i in range(k, len(g.p)):
        if g.c[i] in ('ramb', 'deck'): w = CH[g.c[i]]['w']; uv = g.uv[i].copy(); uv[:, 0] = w - uv[:, 0]; g.uv[i] = uv; g.u[i] = True
    # forged prow
    T_ = [0, .5, 1] if L else [0, .10, .24, .42, .62, .82, 1.0]; S = [(-.21, -.17), (-.055, .10), (.055, .10), (.21, -.17)]; v = 0; pv = None
    for t in T_:
        c = rcv(t)[1]; n = 0.12 * (t == 0) ; R = [c + A([x, 0, z + (.02 if t < .3 else 0)]) for x, z in S]
        if pv is not None:
            v1 = v + np.linalg.norm(c - pv[1])
            for i in range(3): u = [0, .25, .37, .62]; g.quad([pv[0][i], pv[0][i + 1], R[i + 1], R[i]], [(v, u[i]), (v, u[i + 1]), (v1, u[i + 1]), (v1, u[i])], 'prow')
            v = v1
        pv = (R, c)
    R = pv[0]; g.quad(R[::1], [(3.1, .1), (3.1, .2), (3.2, .2), (3.2, .1)], 'prow', uniq=False); R = [rcv(0)[1] + A([x, 0, z]) for x, z in S]; g.quad(R[::-1], [(0, .1), (0, .2), (.1, .2), (.1, .1)], 'prow', uniq=False)
    return g

def rear_kit(L):
    """same draw gear, buffers, ladder and lamp as the wagon's end (written at the wagon's place, moved back 2 m)"""
    g = Geo(); g.add(box((-1.4, .72, -4.17), (1.4, 1.04, -4.03), '-z+x-x+y-y', {'-z': 'beam'}))
    for i, x in enumerate((.90, -.90)):
        o = (x, .90, -4.17); b = Geo()
        if not L:
            b.add(lathe(o, (0, 0, -1), [(0, .135, 'bufs', 'strip'), (.15, .10, 'bufs', 'strip'), (.15, .062, 'dark', 'strip'), (.24, .062, 'rod', 'strip')], 8))
            b.add(lathe(o, (0, 0, -1), [(.235, .0, 'bufb', 'disc'), (.245, .21, 'bufb', 'disc'), (.29, .21, 'bufs', 'strip'), (.325, .0, 'bufh', 'disc', ((1, .35), (1, 0)))], 16))
        else: b.add(lathe(o, (0, 0, -1), [(0, .12, 'bufs', 'strip'), (.24, .09, 'bufs', 'strip')], 4)); b.add(lathe(o, (0, 0, -1), [(.235, .0, 'bufb', 'disc'), (.28, .21, 'bufb', 'disc'), (.325, .0, 'bufh', 'disc')], 7))
        g.add(b, uniq=None if i == 0 else False)
    hk = [(-4.17, .84), (-4.17, .95), (-4.33, .955), (-4.345, 1.01), (-4.41, 1.02), (-4.45, .93), (-4.40, .84), (-4.30, .82)]
    if not L:
        c = A([-4.31, .90])
        for sx in (.03, -.03):
            for a, b in zip(hk, hk[1:] + hk[:1]):
                P = [(sx, c[1], c[0]), (sx, a[1], a[0]), (sx, b[1], b[0])]; q = [(.3 + (z + 4.31), .1 + (y - .9) * .5) for _, y, z in P]
                if sx > 0: P, q = P[::-1], q[::-1]
                g.tri(P, q, 'gen', uniq=False)
        for a, b in zip(hk[1:], hk[2:] + hk[:1]): g.quad([(.03, a[1], a[0]), (-.03, a[1], a[0]), (-.03, b[1], b[0]), (.03, b[1], b[0])], [(0, 0), (.06, 0), (.06, .1), (0, .1)], 'gen', uniq=False)
        g.add(tube([(.055, .92, -4.36), (.06, .62, -4.31), (-.06, .62, -4.31), (-.055, .92, -4.36)], .02, 4)); g.add(tube([(0, .66, -4.31), (0, .42, -4.28)], .028, 5))
        for sx in (.42, -.42): g.add(tube([(sx, .80, -4.17), (sx, .78, -4.27), (sx * .97, .60, -4.33), (sx * .90, .47, -4.28), (sx * .84, .46, -4.20)], [.03, .03, .028, .028, .034], 4, 'hose'))
        for x in (1.24, -1.24):
            g.add(box((x - .16, .30, -4.16), (x + .16, .33, -3.96), '+y-y-z+z', {'+y': 'tread2'}), uniq=False)
            for s in (-.16, .16): g.add(box((x + s - .012, .30, -4.13), (x + s + .012, .74, -4.0), '+x-x-z'), uniq=False)
        for s in (-.19, .19): g.add(tube([(.98 + s, 1.02, -4.17), (.98 + s, 3.10, -4.17), (.98 + s, 3.42, -4.06)], .020, 3))
        for i in range(9): y = 1.14 + i * .235; g.add(tube([(.79, y, -4.17), (1.17, y, -4.17)], .015, 3))
    else:
        g.add(box((-.05, .80, -4.42), (.05, 1.0, -4.17), '-z+x-x+y-y'))
        for s in (-.19, .19): g.add(tube([(.98 + s, 1.02, -4.17), (.98 + s, 3.42, -4.10)], .022, 3))
        for i in range(0, 9, 2): y = 1.14 + i * .235; g.add(tube([(.79, y, -4.17), (1.17, y, -4.17)], .02, 3))
    x, y, z = -.98, 1.33, -4.09; g.add(box((x - .13, y, z - .24), (x + .13, y + .34, z), '-z-x+x+y', {'-z': 'lens', '-x': 'lampb', '+x': 'lampb'}))
    if not L:
        g.add(lathe((x, y + .34, z - .12), (0, 1, 0), [(0, .15), (.05, .10, 'vent', 'strip'), (.07, .055, 'vent', 'strip'), (.13, .055, 'vent', 'strip'), (.15, .0, 'dark', 'disc')], 7), uniq=False)
        g.add(box((x - .10, y - .05, z - .22), (x + .10, y, z + .04), '-y-z+x-x')); g.add(lathe((x, y + .175, z - .235), (0, 0, -1), [(0, .125, 'gen', 'strip'), (.045, .115, 'gen', 'strip')], 10), uniq=False)
    return Geo().add(g, t=(0, 0, -2.0))

def wheel(n):
    pr = [(-.05, .0), (-.075, .47, 'wheelb', 'disc'), (-.042, .476, 'tread', 'strip'), (.065, .444, 'tread', 'strip'), (.045, .0, 'wheel', 'disc')]
    if n < 10: pr = [(-.06, .47), pr[3][:1] + (.45, 'tread', 'strip'), pr[4]]
    return lathe((0, 0, 0), (1, 0, 0), [(a[0], a[1], *(a[2:] or ('wheel', 'disc'))) for a in pr], n)
def grab(a, b, out, r=.014, n=3): a, b, out = A(a, float), A(b, float), A(out, float); return tube([a, a + out, b + out, b], r, n)

def coal(L):
    g = Geo(); r = np.random.default_rng(5); nx, nz_ = (6, 4) if L else (15, 9); X, Z = np.linspace(-1.42, 1.42, nx + 1), np.linspace(-4.36, -6.02, nz_ + 1); Y = np.zeros((nx + 1, nz_ + 1))
    f = lambda x, z: 3.24 + .46 * math.exp(-((x - .15) / .85) ** 2 - ((z + 5.0) / .62) ** 2) + .14 * math.exp(-((x + .8) / .5) ** 2 - ((z + 5.55) / .4) ** 2)
    P = A([[(x + r.uniform(-.06, .06) * (0 < i < nx), f(x, z) + r.uniform(-.05, .05) * (.4 if L else 1), z + r.uniform(-.06, .06) * (0 < j < nz_)) for j, z in enumerate(Z)] for i, x in enumerate(X)]); uv = lambda p: (np.clip(p[0] + 1.4, .01, 2.79), np.clip(p[2] + 6.03, .01, 1.69) if 0 else np.clip(-4.35 - p[2], .01, 1.69))
    for i in range(nx):
        for j in range(nz_): q = [P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]][::1]; q = q if np.cross(q[1] - q[0], q[2] - q[0])[1] > 0 else q[::-1]; g.quad(q, [uv(p) for p in q], 'coal')
    if not L:
        for k in range(26):                      # loose lumps
            x, z = r.uniform(-1.2, 1.2), r.uniform(-5.9, -4.55); c = A([x, f(x, z) + .03, z]); s = r.uniform(.07, .14); V = [unit(v) * s * r.uniform(.75, 1.2) * A([1, .62, 1]) for v in ((1, .1, .1), (-1, 0, .3), (.1, 1, 0), (.2, 0, 1), (0, .1, -1))]
            for a, b in ((0, 3), (3, 1), (1, 4), (4, 0)): q = [c + V[a], c + V[b], c + V[2]]; q = q if np.cross(q[1] - q[0], q[2] - q[0]) @ (sum(q) / 3 - c) > 0 else q[::-1]; o = r.uniform(0, 1.4); g.tri(q, [(.6 + o, .5), (.6 + o + 2 * s, .5), (.6 + o + s, .5 + 2 * s)], 'coal', uniq=False)
    return g

def side_kit(L):
    """everything the two sides share, for +x"""
    H = Geo(); na = 5 if L else 8
    so = [(0, 0), (CL, 0), (CL, CS1)] + [(CL, CS1 + (CSL - CS1) * i / na) for i in range(1, na + 1)] + [(0, CS1 + (CSL - CS1) * i / na) for i in range(na, 0, -1)] + [(0, CS1)]
    H.add(layered(so, [((0, CS1 + (CSL - CS1) * i / na), (CL, CS1 + (CSL - CS1) * i / na)) for i in range(na)], [(b - .065, 0, b + .065, CSL + 1, .035) for b in BANDS], case_pos, case_nrm, 'caseR', rim=None))
    # casing front end plate
    pts = [case_pos(0, s, 0) for s in [0, CS1] + [CS1 + (CSL - CS1) * i / 4 for i in range(1, 5)]]; c0 = (0, CY0, CZ1)
    for a, b in zip(pts, pts[1:]): H.tri([c0, a, b], [(.4, .02), (.02, .1), (.1, .28)], 'gen', uniq=False)
    # cab and bunker side
    o = [(0, 0), (DL, 0), (DL, DS1), (DL, DSB), (DC, DSB), (DC, DS2), (0, DS2), (0, DS1)]
    H.add(layered(o, [((0, DS1), (DL, DS1))], [] if L else CABR, cab_pos, cab_nrm, 'cabR'))
    H.quad([(1.30, .80, DZ), (1.30, .80, -6.05), (1.30, 1.0, -6.05), (1.30, 1.0, DZ)], [(0, 0), (DL, 0), (DL, .2), (0, .2)], 'sole')
    H.quad([(0, .99, DZ), (0, .99, -6.05), (1.46, .99, -6.05), (1.46, .99, DZ)], [(0, 0), (2, 0), (2, 1.35), (0, 1.35)], 'under')
    # running board, main frame
    H.add(box((1.10, 1.70, -2.15), (1.75, 1.77, 5.62), '+x+z-y'), uniq=False); H.quad([(1.75, 1.77, 5.62), (1.75, 1.77, -2.15), (1.39, 1.77, -2.15), (1.39, 1.77, 5.62)], [(0, 0), (7.77, 0), (7.77, .36), (0, .36)], 'rb')
    H.quad([(1.17, .56, 5.6), (1.17, .56, -3.0), (1.17, 1.58, -3.0), (1.17, 1.58, 5.6)], [(0, 0), (8.6, 0), (8.6, 1.02), (0, 1.02)], 'mframe')
    H.quad([(1.17, .56, -.3), (1.17, .56, 5.6), (1.17, 1.2, 5.6), (1.17, 1.2, -.3)][::-1] if 0 else [(1.10, .56, -3.0), (1.10, .56, 5.6), (1.10, 1.58, 5.6), (1.10, 1.58, -3.0)], [(8.6, 0), (0, 0), (0, 1.02), (8.6, 1.02)], 'mframe', uniq=False)
    H.quad([(1.17, .56, -3.0), (1.17, .56, 5.6), (1.10, .56, 5.6), (1.10, .56, -3.0)], [(0, 0), (.5, 0), (.5, .07), (0, .07)], 'dark', uniq=False)
    H.quad([(0, 1.58, 5.6), (0, 1.58, -2.2), (1.15, 1.58, -2.2), (1.15, 1.58, 5.6)], [(0, 0), (2, 0), (2, 1.35), (0, 1.35)], 'under', uniq=False)
    # firebox side below the cab, with the damper glowing
    H.quad([(1.22, .42, -.35), (1.22, .42, -2.95), (1.22, 1.58, -2.95), (1.22, 1.58, -.35)], [(.05, 0), (2.65, 0), (2.65, 1.16), (.05, 1.16)], 'ash')
    # trailing bogie, the wagon's
    for s in (1,):
        B = Geo()
        if not L:
            B.add(layered(FR, [], [(-.30, .42, .30, .76, -.075, 'dark')], lambda u, v, h: A([1.55 + h, v, -u]), lambda p, c: A([1., 0, 0]), 'frame', uvf=lambda p: (p[0] + 1.32, p[1] - .23), rim=-.06)); c = (1.49, .55, 0.)
            for a, b in zip(FR, FR[1:] + FR[:1]): B.tri([c, (1.49, b[1], -b[0]), (1.49, a[1], -a[0])], [(.25, .15), (.25 + b[0] * .15, b[1] * .3), (.25 + a[0] * .15, a[1] * .3)], 'dark', uniq=False)
            for z in (-.15, .15): B.add(lathe((1.512, .43, z), (0, 1, 0), [(0, .085, 'coil', 'strip'), (.32, .085, 'coil', 'strip')], 7), uniq=z < 0)
        else: B.add(box((1.49, .32, -1.25), (1.55, .84, 1.25), '+x-x+y-y+z-z', {'+x': 'frame'}))
        for j, z in enumerate((-WB, WB)):
            if not L: B.add(box((1.52, .31, z - .14), (1.60, .61, z + .14), '+x+y-y+z-z', {'+x': 'abox'}), uniq=j == 0)
            B.add(wheel(9 if L else 14), rx(.4 + 1.1 * j), (XT, WR, z), uniq=j == 0)
        H.add(B, t=(0, 0, BZ))
    for z, a in ((5.20, .7), (3.82, 2.0)): H.add(wheel(9 if L else 16), rx(a), (XT, WR, z), uniq=False)
    if not L:
        H.add(box((1.50, .34, 3.55), (1.56, .56, 5.45), '+x+y-y+z-z')); [H.add(box((1.52, .32, z - .13), (1.60, .60, z + .13), '+x+y-y+z-z', {'+x': 'abox'}), uniq=False) for z in (5.20, 3.82)]
    # steam pipe to the cylinder
    H.add(tube([(1.0, 2.95, 4.72), (1.42, 2.78, 4.72), (1.64, 2.42, 4.70), (1.64, 1.66, 4.62)], .13, 5 if L else 9, 'pipe'), uniq=False)
    if L:
        H.add(box((1.33, .60, -2.3), (1.44, .68, 3.5), '-y'), uniq=False) if 0 else 0
        for i, w in enumerate(WIN): p = cab_pos(w, WS - .135, .05); q = p + A([.09, -.18, 0]); Z = A([0, 0, .27]); H.quad([p + Z, q + Z, q - Z, p - Z][::-1], [(.6, .21), (.6, 0), (0, 0), (0, .21)], 'flapi', uniq=False); H.quad([p + Z, q + Z, q - Z, p - Z], [(0, .21), (0, 0), (.6, 0), (.6, .21)], 'flap', uniq=False)
        H.add(tube([case_pos(u, CS1 + .22, .11) for u in (.1, CL - .15)], .02, 3), uniq=False); H.add(box((1.44, .34, -2.86), (1.70, .42, -2.26), '+y-y+x+z-z'), uniq=False); H.add(box((1.60, .55, 5.50), (1.76, 1.72, 5.86), '+x-x+z-z'), uniq=False); H.add(tube([(1.45, 1.5, 5.4), (2.28, 1.85, 6.08)], .07, 4, 'pipe'), uniq=False); H.add(tube([(1.25, .75, 5.3), (2.35, .60, 6.2)], .07, 4, 'pipe'), uniq=False)
        for z in DRZ: H.add(box((XT - .06, .60, z - AXR - .13), (XT + .05, 1.5, z - AXR), '+x+z-z-x'), uniq=False)
    if not L:
        H.add(lathe((1.64, 1.77, 4.63), (0, 1, 0), [(0, .24), (.05, .24, 'gen', 'strip'), (.05, .0, 'tankc', 'disc')], 10), uniq=False)
        # hand rail on stanchions
        R = [case_pos(u, CS1 + .22, .11) for u in (.1, CL - .15)]; H.add(tube(R, .018, 4), uniq=False)
        for u in (.35, 1.75, 3.15, 4.55, 5.95): H.add(tube([case_pos(u, CS1 + .22, .0), case_pos(u, CS1 + .22, .12)], .020, 3), uniq=False)
        # sand pipes
        for z, e in ((1.05, 1.55), (.65, -.12)):
            H.add(tube([(.40, 3.96, z)] + [case_pos(CZ1 - z - (e - z) * k * .5, CSL - d, .035) for k, d in ((0, .75), (.4, 1.35), (1, 2.02), (1.4, 2.85))] + [(1.44, 1.72, z + (e - z) * .9)], .024, 4), uniq=False); H.add(tube([(1.45, 1.72, z + (e - z) * .9), (1.43, .95, e), (1.42, .28, e + (-.1 if e < 0 else .1) * 0)], .022, 3), uniq=False)
        # brakes: hanger, shoe, pull rod
        for z in DRZ:
            q = z - AXR - .06; H.add(box((XT - .06, .60, q - .07), (XT + .05, 1.02, q + .05), '+x-x+z-z+y-y')); H.add(bar((XT + .07, 1.55, q + .02), (XT + .07, .45, q + .04), .07, .03, 'gen', (0, .05)))
        H.add(tube([(1.30, .42, 1.8), (1.30, .42, -2.0)], .025, 3), uniq=False)
        # cab: shutters, hand rails, steps
        for i, w in enumerate(WIN):
            p = cab_pos(w, WS - .135, .05); a = math.radians((18, 27)[i] + 10); d = A([math.sin(a), -math.cos(a), 0]); q = p + d * .20; Z = A([0, 0, .27])
            H.quad([p + Z, q + Z, q - Z, p - Z][::-1], [(.6, .21), (.6, 0), (0, 0), (0, .21)], 'flapi', uniq=i == 0); H.quad([p + Z, q + Z, q - Z, p - Z], [(0, .21), (0, 0), (.6, 0), (.6, .21)], 'flap', uniq=i == 0)
            t = A([math.cos(a), math.sin(a), 0]) * .014; H.quad([q + Z, q - Z, q - Z + t, q + Z + t], [(0, 0), (.6, 0), (.6, .03), (0, .03)], 'gen', uniq=False)
        for u in (.04, .87): H.add(grab(cab_pos(u, .35, 0), cab_pos(u, 1.75, 0), (.10, 0, 0), .017, 4), uniq=False)
        for y, x in ((.34, 1.66), (.68, 1.63)): H.add(box((x - .22, y, -2.86), (x + .04, y + .03, -2.26), '+y-y+x+z-z', {'+y': 'tread2'}), uniq=False)
        for z in (-2.86, -2.26): H.add(box((1.44, .34, z - .012), (1.64, 1.0, z + .012), '+z-z+x'), uniq=False)
        # front steps
        for y in (.55, 1.0, 1.4): H.add(box((1.56, y, 5.50), (1.80, y + .03, 5.86), '+y-y+x+z-z', {'+y': 'tread2'}), uniq=False)
        for z in (5.50, 5.86): H.add(box((1.60, .55, z - .012), (1.76, 1.72, z + .012), '+z-z+x-x'), uniq=False)
    return H

def build(L):
    G = Geo(); H = side_kit(L); G.add(H); G.add(ren(H, {'caseR': 'caseL', 'cabR': 'cabL'}))
    G.add(ram(L)); G.add(rear_kit(L)); G.add(coal(L))
    # coupled wheels and motion, the two sides a quarter turn apart
    for s in (1, -1):
        th = THR if s > 0 else THR + math.pi / 2; M = Geo()
        for i, z in enumerate(DRZ): M.add(driver(L, th), t=(XT, AXR, z), uniq=None if i == 1 and s > 0 else False)
        M.add(motion(L, th)); G.add(M, None if s > 0 else MX, uniq=None if s > 0 else False)
    # smokebox, its front, funnel, dome, sandbox
    Z, Y = (0, 0, 1), (0, 1, 0); n = 18 if L else 30; o = (0, 2.85, 4.20)
    G.add(lathe(o, Z, [(0, 1.16), (1.24, 1.16, 'smoke', 'strip')], n))
    if not L: G.add(lathe(o, Z, [(1.18, 1.16), (1.18, 1.20, 'trim', 'strip'), (1.27, 1.20, 'trim', 'strip')], n), uniq=False)
    e = 1.27 if not L else 1.24; R1 = 1.20 if not L else 1.16
    G.add(lathe(o, Z, [(e, R1), (e, .82, 'sfront', 'disc'), (e + .06, .78, 'sfront', 'disc'), (e + .16, .40, 'sfront', 'disc', ((1, .35), (1, .15))), (e + .18, .0, 'sfront', 'disc', ((1, .15), (1, 0)))] if not L else [(e, R1), (e, .8, 'sfront', 'disc'), (e + .16, 0, 'sfront', 'disc')], n if L else 24))
    if not L:
        c = A([0, 2.85, 4.2 + 1.45]); G.add(lathe(c - A([0, 0, .06]), Z, [(0, .11), (.10, .09, 'brass', 'strip'), (.13, .0, 'brass', 'disc')], 8), uniq=False)
        for a in (.5, 2.3): d = A([math.sin(a), math.cos(a), 0]); G.add(tube([c + A([0, 0, .03 + a * .02]), c + d * .34 + A([0, 0, .06])], .02, 4), uniq=False)
        for y in (2.45, 3.25): G.add(box((-1.06, y - .05, 5.46), (-.30, y + .05, 5.58), '+z+y-y+x-x')); G.add(tube([(-.94, y - .11, 5.58), (-.94, y + .11, 5.58)], .035, 5), uniq=False)
        G.add(tube([(-.80, 3.62, 5.60), (0 - .45, 3.80, 5.60)], .018, 3), uniq=False); G.add(tube([(.45, 3.80, 5.60), (.85, 3.55, 5.60)], .018, 3), uniq=False)
        # saddle
        G.add(box((-.85, 1.55, 4.30), (.85, 2.0, 5.40), '+z-z+x-x'))
    n = 12 if L else 20; f = (0, 3.80, 4.80)
    G.add(lathe(f, Y, [(0, .66), (.14, .52, 'funnel', 'strip', ((.4, 1), (.5, 1))), (.34, .45, 'funnel', 'strip', ((.5, 1), (0, 1))), (1.38, .51, 'funnel', 'strip'), (1.46, .62, 'funnel', 'strip'), (1.68, .66, 'funnel', 'strip'), (1.75, .58, 'funnel', 'strip')] if not L else [(0, .60), (.3, .46, 'funnel', 'strip'), (1.40, .52, 'funnel', 'strip'), (1.45, .65, 'funnel', 'strip'), (1.75, .60, 'funnel', 'strip')], n))
    q = lathe(f, Y, [(1.75, .58), (1.15, .45, 'dark', 'strip')], n)
    for p, N, u in zip(q.p, q.n, q.uv): G.tri(p[::-1], u[::-1], 'dark', -N[::-1], False)
    G.add(lathe(f, Y, [(1.15, .45), (1.15, .0, 'dark', 'disc')], n), uniq=False)
    n = 11 if L else 18
    G.add(lathe((0, 3.92, 2.45), Y, [(0, .64), (.12, .52, 'dome', 'strip', ((.5, 1), (.2, 1))), (.50, .51, 'dome', 'strip', ((0, 1), (.15, 1))), (.70, .40, 'dome', 'strip', ((.3, 1), (.8, .8))), (.80, .20, 'dome', 'strip', ((.8, .8), (1, .3))), (.83, .0, 'ventc', 'disc')] if not L else [(0, .58), (.5, .52, 'dome', 'strip'), (.8, .2, 'dome', 'strip'), (.82, 0, 'ventc', 'disc')], n))
    G.add(box((-.42, 3.82, .35), (.42, 4.42, 1.35), '+x-x+z-z+y', {'+x': 'sand', '+y': 'sandt'}))
    if not L:
        for z in (.62, 1.08): G.add(lathe((0, 4.42, z), Y, [(0, .20), (.05, .20, 'gen', 'strip'), (.10, .0, 'ventc', 'disc')], 10), uniq=False)
        for z in (.40, .85, 1.30): G.add(box((-.45, 4.36, z - .03), (.45, 4.44, z + .03), '+y+x-x+z-z'))
    # safety valves, whistle, steam pipes on the crown
    G.add(box((-.26, 3.92, -1.05), (.26, 4.12, -.45), '+x-x+z-z+y'))
    for x in (-.12, .12): G.add(lathe((x, 4.12, -.75), Y, [(0, .10), (.30, .085, 'brass', 'strip'), (.30, .12, 'brass', 'strip'), (.38, .11, 'brass', 'strip'), (.38, .0, 'dark', 'disc')] if not L else [(0, .11), (.38, .1, 'brass', 'strip')], 5 if L else 9), uniq=False)
    G.add(lathe((.62, 3.82, -1.62), Y, [(0, .05), (.22, .05, 'brass', 'strip'), (.24, .09, 'brass', 'strip'), (.30, .09, 'brass', 'strip'), (.33, .075, 'brass', 'strip'), (.60, .075, 'brass', 'strip'), (.66, .0, 'brass', 'disc')] if not L else [(0, .06), (.62, .07, 'brass', 'strip')], 4 if L else 8), uniq=False)
    if not L:
        G.add(tube([(0.12, 4.16, -.48), (.12, 4.16, .2), (.52, 4.05, .35), (.55, 4.02, 1.45), (.30, 4.2, 2.0)], .035, 5), uniq=False)
        G.add(tube([(-.30, 4.15, 2.1), (-.62, 3.98, 1.8), (-.64, 3.97, -1.9), (-.64, 3.97, -2.2)], .045, 5, 'pipe'), uniq=False)
        G.add(tube([(-.12, 4.47, -.75), (-.12, 4.62, -.75), (.12, 4.62, -.75), (.12, 4.47, -.75)], .014, 3), uniq=False)
    # head lamp on its bracket
    G.add(lamp_front(A([0, 4.02, 5.92]), .42, L, 'hlens')); G.add(box((-.24, 3.52, 5.46), (.24, 3.60, 5.98), '+y-y+z+x-x'))
    if not L:
        for x in (-.2, .2): G.add(box((x - .03, 3.42, 5.46), (x + .03, 3.72, 5.66), '+x-x+z'))
        G.add(lathe((0, 4.36, 5.66), Y, [(0, .12), (.10, .10, 'vent', 'strip'), (.12, .15, 'vent', 'strip'), (.17, .0, 'ventc', 'disc')], 8), uniq=False)
        for x in (-.17, 0, .17): h = math.sqrt(.40 ** 2 - x * x); G.add(tube([(x, 4.02 - h, 5.985), (x, 4.02 + h, 5.985)], .013, 3), uniq=False)
        a_ = [math.radians(a) for a in range(20, 161, 20)]; v = [A([.45 * math.cos(a), 4.02 + .45 * math.sin(a), 0]) for a in a_]      # peak
        for a, b in zip(v, v[1:]):
            q = [a + A([0, 0, 5.90]), b + A([0, 0, 5.90]), b * A([1, 1, 0]) + A([0, 0, 6.16]), a + A([0, 0, 6.16])]; c = (a + b) / 2 - A([0, 4.02, 0]); q = q if np.cross(q[1] - q[0], q[2] - q[0]) @ c > 0 else q[::-1]
            for w in (q, q[::-1]): G.quad(w, [(0, 0), (.16, 0), (.16, .26), (0, .26)], 'gen', uniq=False)
    # front beam, cab front and back, roof
    G.add(box((-1.75, .95, 5.62), (1.75, 1.47, 5.80), '+z-z+x-x+y-y', {'+z': 'fbeam'}))
    rl = roofline(3 if L else 5); pr = prof_half([1.0, 2.05, 3.62]); of = [(x, y) for x, y in pr] + rl + [(-x, y) for x, y in pr[::-1]]
    G.add(layered([(1.6 + x, y - 1.0) for x, y in [(-a, b) for a, b in pr] + [(-a, b) for a, b in rl] + [(a, b) for a, b in pr[::-1]]][::-1], [], [] if L else [(1.6 + s * 1.20 - .17, 2.47, 1.6 + s * 1.20 + .17, 2.62, -.06, 'reveal') for s in (-1, 1)], lambda u, v, h: A([u - 1.6, 1.0 + v, DZ + h]), lambda p, c: A([0, 0, 1.]), 'cabf'))
    lo = 3.15; pb = prof_half([lo, 3.62]); ob = [(1.6 - x, y - lo) for x, y in pb] + [(1.6 - x, y - lo) for x, y in rl] + [(1.6 + x, y - lo) for x, y in pb[::-1]]
    G.add(layered(ob[::-1], [], [] if L else [(1.6 + s * .72 - .28, .42, 1.6 + s * .72 + .28, .58, -.06, 'reveal') for s in (-1, 1)], lambda u, v, h: A([1.6 - u, lo + v, DZ - DC - h]), lambda p, c: A([0, 0, -1.]), 'cabr'))
    pb = prof_half([1.0, 2.05, BT]); G.add(layered(([(1.6 - x, y - 1) for x, y in pb] + [(1.6 + x, y - 1) for x, y in pb[::-1]])[::-1], [], [] if L else [(0, BT - 1.10, 3.2, BT - 1.0, .045)], lambda u, v, h: A([1.6 - u, 1 + v, -6.05 - h]), lambda p, c: A([0, 0, -1.]), 'back'))
    # bunker lip, inside face
    for s in (1, -1): G.quad([(s * 1.47, BT, -4.35), (s * 1.47, BT, -6.05), (s * 1.38, BT, -6.05), (s * 1.38, BT, -4.35)][::-s], [(0, 0), (.8, 0), (.8, .09), (0, .09)][::-s], 'gen', uniq=False); G.quad([(s * 1.38, BT, -4.35), (s * 1.38, BT, -6.0), (s * 1.38, 3.1, -6.0), (s * 1.38, 3.1, -4.35)][::-s], [(0, .3), (.8, .3), (.8, 0), (0, 0)][::-s], 'gen', uniq=False)
    G.quad([(-1.47, BT, -6.05), (-1.47, BT, -5.98), (1.47, BT, -5.98), (1.47, BT, -6.05)], [(0, .09), (0, 0), (.8, 0), (.8, .09)], 'gen', uniq=False); G.quad([(1.47, BT, -5.98), (-1.47, BT, -5.98), (-1.47, 3.1, -5.98), (1.47, 3.1, -5.98)][::-1], [(0, .3), (.8, .3), (.8, 0), (0, 0)], 'gen', uniq=False)
    na = 6 if L else 10; W = ZR1 - ZR0; ro = [(0, -.05), (W, -.05)] + [(W, RS * i / na) for i in range(na + 1)] + [(W, RS + .05), (0, RS + .05)] + [(0, RS * i / na) for i in range(na, -1, -1)]
    G.add(layered(ro, [((0, RS * i / na), (W, RS * i / na)) for i in range(na + 1)], [] if L else [(r - .045, 0, r + .045, RS, .03) for r in (.05, .90, 1.77, W - .05)], croof_pos, croof_nrm, 'croof', uvf=lambda p: (p[0], p[1] + .05)))
    for i in range(na):                                # underside of the roof overhang and its edge
        f = lambda s, h, z: A([(RR + h) * math.sin(AM - s / RR), RYC + (RR + h) * math.cos(AM - s / RR), z]); a, b = RS * i / na, RS * (i + 1) / na
        for z, zi, s in ((ZR1, DZ - .02, 1), (ZR0, DZ - DC + .02, -1)):
            G.quad([f(a, .02, z), f(b, .02, z), f(b, -.05, z), f(a, -.05, z)][::s], [(i * .2, .08), (i * .2 + .2, .08), (i * .2 + .2, 0), (i * .2, 0)][::s], 'trim', uniq=False); G.quad([f(a, -.05, z), f(b, -.05, z), f(b, -.05, zi), f(a, -.05, zi)][::s], [(0, 0), (.3, 0), (.3, .2), (0, .2)][::s], 'dark', uniq=False)
    y = YC
    G.add(box((-.45, y - .06, -3.75), (.45, y + .10, -2.75), '+x-x+z-z+y', {'+y': 'sandt'}), uniq=False)
    if not L: G.add(grab((-.18, y + .10, -3.0), (.18, y + .10, -3.0), (0, .06, 0), .013)); [G.add(box((x - .05, y + .09, -3.8), (x + .05, y + .13, -3.6), '+y+x-x+z-z')) for x in (-.3, .3)]; G.add(lathe((.95, 4.05, -4.15), Y, [(0, .13), (.17, .105, 'vent', 'strip'), (.15, .20, 'dark', 'strip'), (.21, .20, 'vent', 'strip'), (.28, .0, 'ventc', 'disc')], 8))
    # firebox pan: rear and underside, glowing
    G.quad([(1.22, .42, -2.95), (-1.22, .42, -2.95), (-1.22, 1.58, -2.95), (1.22, 1.58, -2.95)], [(0, 0), (2.1, 0), (2.1, 1.16), (0, 1.16)], 'ashr'); G.quad([(-1.22, .42, -2.95), (1.22, .42, -2.95), (1.22, .42, -.35), (-1.22, .42, -.35)], [(0, .1), (2.1, .1), (2.1, 1.25), (0, 1.25)], 'ashr', uniq=False); G.quad([(-1.22, .42, -.35), (1.22, .42, -.35), (1.22, 1.58, -.35), (-1.22, 1.58, -.35)], [(0, 0), (.5, 0), (.5, .3), (0, .3)], 'dark', uniq=False)
    if L:
        G.add(lathe((1.60, 1.80, 3.45), Y, [(0, .17), (1.0, .16, 'vent', 'strip'), (1.02, 0, 'tankc', 'disc')], 6), uniq=False); G.add(box((1.42, 1.77, -1.65), (1.74, 2.13, -.70), '+x+y+z-z', {'+x': 'batt'}), uniq=False); G.add(lathe((-1.62, 2.02, -.9), Z, [(-.05, .0), (0, .19, 'tankc', 'disc'), (2.0, .19, 'tank', 'strip'), (2.05, .0, 'tankc', 'disc')], 7), uniq=False)
        for z in DRZ + (5.20, 3.82, BZ - WB, BZ + WB): y_ = AXR if z in DRZ else WR; G.add(tube([(-XT, y_, z), (XT, y_, z)], .09, 4), uniq=False)
        G.add(box((-1.1, .50, 4.35), (1.1, .68, 4.7), '+z-z-y')); G.add(box((-1.49, .46, BZ - .17), (1.49, .74, BZ + .17), '+z-z-y'))
    if not L:
        for z in DRZ: G.add(tube([(-XT, AXR, z), (XT, AXR, z)], .10, 7), uniq=False); G.add(box((-1.1, .60, z - 1.0), (1.1, .74, z - .86), '+z-z-y')) if z > -1 else 0
        for z in (5.20, 3.82): G.add(tube([(-XT, WR, z), (XT, WR, z)], .075, 6), uniq=False)
        for z in (-WB, WB): G.add(tube([(-XT, WR, BZ + z), (XT, WR, BZ + z)], .075, 6), uniq=False)
        G.add(box((-1.49, .46, BZ - .17), (1.49, .74, BZ + .17), '+z-z-y')); G.add(box((-1.1, .50, 4.35), (1.1, .68, 4.7), '+z-z-y'))
        # right side: air pump and toolbox; left: long air tank and a feed pipe
        for x, y0, r, h in ((1.60, 1.80, .17, .42), (1.60, 2.36, .15, .40)): G.add(lathe((x, y0, 3.45), Y, [(0, .0), (0, r, 'tankc', 'disc'), (h, r, 'vent', 'strip'), (h + .03, .0, 'tankc', 'disc')], 9), uniq=False)
        G.add(lathe((1.60, 2.2, 3.45), Y, [(0, .06), (.18, .06, 'rod', 'strip')], 5), uniq=False); G.add(box((1.33, 1.9, 3.38), (1.5, 2.7, 3.52), '+z-z+y-y')); G.add(tube([(1.60, 2.78, 3.45), (1.60, 3.02, 3.50), (1.25, 3.35, 3.7), (1.0, 3.55, 4.25)], .035, 4), uniq=False)
        G.add(box((1.42, 1.77, -1.65), (1.74, 2.13, -.70), '+x+y+z-z', {'+x': 'batt'}))
        G.add(lathe((-1.62, 2.02, -.9), Z, [(-.05, .0, 'tankc', 'disc'), (0, .19, 'tankc', 'disc', ((-1, 0), (-.7, .7))), (2.0, .19, 'tank', 'strip'), (2.05, .0, 'tankc', 'disc', ((.7, .7), (1, 0)))], 10)); [G.add(box((-1.78, 1.77, z - .05), (-1.40, 1.96, z + .05), '+z-z-x')) for z in (-.6, .8)]
        G.add(tube([(-1.60, 2.2, 1.0), (-1.56, 2.38, 1.3), (-1.43, 2.42, 1.7), (-1.42, 2.42, 3.6), (-1.50, 2.3, 3.75), (-1.5, 1.77, 3.8)], .03, 4), uniq=False)
    return G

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
        z = lambda v=0.: np.full(s.U.shape, float(v)); s.h = z(); s.tone = z(1); s.red = z(); s.wood = z(); s.steel = z(); s.rust = z(); s.dust = z(.35); s.soot = z(); s.oil = z(); s.rub = z(); s.void = z(); s.brass = z(); s.coal = z(); s.polish = z(); s.chip = z(1); s.glow = np.zeros(s.U.shape + (3,)); s.glass = z(); s.rnd = np.random.default_rng(abs(hash(name)) % 1 + sum(map(ord, name)))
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

# ---------------------------------------------------------------- painters: small fittings, as on the wagon
def p_plate(c, dust=.35, dings=1, rust=.0): c.dent(.003, 1.2); c.dust[:] = dust; c.dings(dings, (.006, .014)); c.rust += rust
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
def p_tank(c):
    p_plate(c, .5, 6, .08)
    for v in (.25, 1.05): c.h += .012 * c.m(-1, v, 9, v + .06); c.riv([(u, v + .03) for u in (.2, .74)], r=.018)
    c.row(0, .04, 1.08, .04, pitch=.06, r=.012); c.row(0, 1.32, 1.08, 1.32, pitch=.06, r=.012); c.row(.5, .08, .5, 1.28, pitch=.07, r=.011)
def p_tankc(c): p_plate(c, .4, 1, .1); r = np.hypot(c.U - .18, c.V - .18); c.h += .015 * np.clip((.035 - r) / .006, 0, 1); c.riv([(.18 + .14 * math.cos(a), .18 + .14 * math.sin(a)) for a in np.arange(14) * math.pi / 7], r=.010, h=.007)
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

# ---------------------------------------------------------------- painters: the engine
def plate(c, u0, v0, u1, v1, h=.012, pitch=.13, r=.021, tone=1., gap=True):
    """a bolted-on armour plate: raised, bolted round the edge, dark gap round it"""
    c.up(u0, v0, u1, v1, h, .006); c.frame(u0 + .055, v0 + .055, u1 - .055, v1 - .055, pitch=pitch, r=r, h=.014); c.tone *= 1 + (tone - 1) * c.m(u0, v0, u1, v1, .004)
    d = np.maximum(np.maximum(u0 - c.U, c.U - u1), np.maximum(v0 - c.V, c.V - v1)); c.h -= .008 * np.exp(-(np.clip(d, 0, 1) / .008) ** 2) * (d > 0); c.rust += .35 * np.exp(-(abs(d) / .012) ** 2)
def scar(c, u, v, L_, a, w=.03, d=.02):
    """gouge down to bright steel, thrown-up lip on one side"""
    x, y = c.U - u, c.V - v; t = x * math.cos(a) + y * math.sin(a); n = -x * math.sin(a) + y * math.cos(a); wv = n + .22 * w * nz(3, c.U, c.V, .5); k = np.clip(1 - (t / (L_ / 2)) ** 2, 0, 1) ** .5; ww = w * (k + 1e-3)
    c.h += -d * np.exp(-(wv / ww) ** 2) * k + d * .4 * np.exp(-((wv - 1.5 * ww) / (.5 * ww)) ** 2) * k; c.steel += 1.2 * np.exp(-(wv / (1.1 * ww)) ** 4) * (k > .05); c.rust += .35 * np.exp(-((abs(wv) - 1.6 * ww) / (.5 * ww)) ** 2) * k
def hit(c, u, v, r):
    e_ = c.rnd.uniform(0, 3.1); x_, y_ = c.U - u, c.V - v; d = np.hypot(x_ * math.cos(e_) + y_ * math.sin(e_), (y_ * math.cos(e_) - x_ * math.sin(e_)) * c.rnd.uniform(1.1, 1.9)) / r * (1 + .16 * nz(2, c.U, c.V, .4)); c.h += -r * .30 * np.exp(-d * d * 1.8) + r * .12 * np.exp(-((d - 1.15) / .22) ** 2); c.steel += 1.1 * ss(1.05, .7, d); c.rust += .6 * np.exp(-((d - 1.35) / .35) ** 2); c.soot += .35 * np.exp(-(d / 2.4) ** 2)

def p_case(c):
    R = c.name.endswith('R'); r = c.rnd; c.dent(.007, 2.2); c.dust[:] = .30 + .35 * ss(.5, 0, c.V) + .30 * ss(2.3, 3.0, c.V); c.soot += .55 * ss(2.1, 3.03, c.V) * ss(5.5, .5, c.U) + .25 * ss(1.8, .0, c.U) * ss(1.2, 2.4, c.V)
    for b in BANDS: c.row(b, .06, b, CSL, pitch=.12, r=.022, h=.015); c.tone *= 1 - .20 * c.m(b - .065, 0, b + .065, 9, .003)
    tl = [1.07, .92, 1.12, .96, .88, 1.05] if R else [.94, 1.10, .97, 1.13, .90, 1.02]
    for i in range(6):
        a, b = BANDS[i] + .085, BANDS[i + 1] - .085; m = (a + b) / 2
        c.tone *= 1 + (r.uniform(.90, 1.10) - 1) * c.m(a, 0, b, 9, .003)
        for v0, v1 in ((0, 1.0), (1.0, 1.95), (1.95, 9)): c.chip *= 1 + (r.choice([.25, .45, .7, 1.0, 1.15]) - 1) * c.m(a, v0, b, v1, .003)
        if not R and i == 3:      # a lower plate shot away: studs, lagging and pipes underneath
            q = c.m(a, .10, b, .96, .006); c.h -= .05 * q; c.tone *= 1 - .45 * q; c.rust += .75 * q; c.dust *= 1 - .5 * q
            for v in (.30, .52, .72): c.h += .045 * np.sqrt(np.clip(1 - ((c.V - v) / .045) ** 2, 0, 1)) * q
            for u in np.arange(a + .06, b, .14): c.riv([(u, .13), (u + .02, .93)], r=.018, h=.03)
            for u in (a + .22, b - .25): c.h += .03 * c.m(u - .03, .10, u + .03, .96, .005)
        else:
            plate(c, a + .02, .08, b - .02, .95, .016, .14, .022, tl[i])
            if (i + R) % 3 == 1:                          # cooling louvres
                for k in range(6): v = .25 + .09 * k; e = np.clip((c.V - v) / .055, 0, 1) * (c.V < v + .055); c.h += .028 * e * c.m(a + .16, 0, b - .16, 2, .008); c.void = np.maximum(c.void, .8 * (abs(c.V - v - .060) < .008) * c.m(a + .17, 0, b - .17, 2, .008))
            elif (i + R) % 3 == 2: c.up(m - .20, .38, m + .20, .66, .018); c.riv([(m + x, .52 + y) for x in (-.16, .16) for y in (-.10, .10)], r=.018); c.up(m - .05, .47, m + .05, .57, .03)
            for u in (a + .20, b - .20): c.h += .02 * np.clip((.012 - abs(np.hypot(c.U - u, c.V - .84) - .038)) / .005, 0, 1)
        plate(c, a + .01, 1.06, b - .01, 1.86, .010, .15, .019, 1 + (tl[(i + 2) % 6] - 1) * .8); c.row(a + .05, 2.02, b - .05, 2.02, pitch=.13); c.row(a + .05, 2.92, b - .05, 2.92, pitch=.14); c.up(a, 2.0, b, 2.42, .006)
    u0 = 5.45 if R else 1.35                              # a newer plate still in primer, laid on askew
    c.up(u0 - .30, 1.22, u0 + .32, 1.70, .014, .005, .04); c.riv([(u0 - .25 + .52 * i / 3, 1.27 + v + .02 * i) for i in range(4) for v in (0, .35)], r=.018); c.rust += .42 * c.m(u0 - .30, 1.22, u0 + .32, 1.70, .004, .04); c.tone *= 1 + .18 * c.m(u0 - .30, 1.22, u0 + .32, 1.70, .004, .04)
    c.red += c.m(5.33 if R else 5.33, 1.13, 9, 1.32, .003) * 0
    q = np.exp(-((c.U - 5.0) / .30) ** 2) * ss(.9, 2.9, c.V) * ss(-.6, 1.2, nz(3, c.U, c.V, (.25, 3.))); c.dust += .55 * q        # lime from the safety valves
    for _ in range(3): hit(c, r.uniform(.3, 6), r.uniform(.2, 1.9), r.uniform(.035, .07))
    c.dings(34); c.steel += .35 * np.exp(-((c.V - CS1 - .22) / .10) ** 2) * ss(-.1, 1.3, nz(4, c.U, c.V, 1.1))
p_caseR = p_caseL = p_case
def p_ram(c):
    r = c.rnd; R = c.name.endswith('R'); u, v = c.U, c.V; c.dent(.018, 1.6); c.tone[:] = .66; c.chip[:] = .45 + .7 * ss(1.0, .2, u) + .4 * ss(.5, .1, v); c.dust[:] = .16 + .55 * ss(1.2, 0, v) * (.6 + .4 * ss(-1, 1, nz(1, u, v, 1.4)))
    ed = c.m(-1, 0, 9, .22, .006); c.steel += .9 * ss(.20, .02, v + .03 * nz(2, u, v, .7)) + .55 * ss(.55, .05, u + .10 * nz(4, u, v, 1.1)) * ss(-.6, .8, nz(1, u, v, .6)); c.row(.35, .16, 3.1, .16, pitch=.24, r=.028, h=.02)
    for w in ((1.08, 2.14) if R else (.98, 2.20)): c.up(w - .09, .24, w + .09, 2.80, .014, .005); c.row(w - .05, .32, w - .05, 2.74, pitch=.12, r=.023); c.row(w + .05, .32, w + .05, 2.74, pitch=.12, r=.023)
    for i, (a, b) in enumerate(((.24, .56), (.86, 1.31), (1.63, 2.07), (2.38, 2.80))):
        for j in range(3): x0, x1 = [(.1, 1.0), (1.17, 2.05), (2.25, 3.2)][j]; c.tone *= 1 + (r.uniform(.84, 1.14) - 1) * c.m(x0, a, x1, b, .003); c.h -= .006 * np.sin(np.clip((u - x0) / (x1 - x0), 0, 1) * math.pi) * np.sin(np.clip((v - a) / (b - a), 0, 1) * math.pi)
    for a, b in BARS:                                     # the red bars
        q = c.m(-1, a, 2.96, b, .002); w = ss(1.45, 2.3, nz(3, u, v, (1.2, .5)) + 1.6 * ss(.75, .1, u) + .3 * ss(.5, 0, v)); c.chip *= 1 - .5 * q; c.tone += .34 * q; c.dust *= 1 - .8 * q; c.red += q * (1 - .92 * w); c.steel += .75 * q * w; c.steel += .8 * q * (np.exp(-(abs(v - b) / .016)) + .7 * np.exp(-(abs(v - a) / .012))) * ss(-1.2, .6, nz(2, u, v, .5)); c.row(.42, (a + b) / 2, 2.88, (a + b) / 2, pitch=.23, r=.030, h=.022); c.rust += .3 * np.exp(-((v - a + .02) / .03) ** 2)
    c.row(.3, 2.90, 3.1, 2.90, pitch=.14, r=.022); c.row(3.12, .3, 3.12, 2.8, pitch=.13, r=.022); c.up(3.05, .22, 3.3, 2.8, .012)
    for i in range(14): scar(c, r.uniform(.2, 2.6), r.uniform(.15, 2.6), r.uniform(.3, 1.6), r.uniform(-.22, .16) - (.5 if i % 6 == 0 else 0), r.uniform(.007, .024), r.uniform(.006, .016))
    for _ in range(6): hit(c, r.uniform(.4, 2.9), r.uniform(.4, 2.7), r.uniform(.04, .10))
    c.dings(9, (.012, .03)); mud = ss(.7, 1.9, nz(5, u, v, .9) + 1.5 * ss(1.1, .1, v)); c.dust += .5 * mud * ss(1.6, .3, v)
p_ramR = p_ramL = p_ram
def p_prow(c):
    c.dent(.02, .9); c.steel[:] = .95; c.polish[:] = .45 * ss(-.4, .8, nz(1, c.U, c.V, .5)); c.dust[:] = .06; c.steel -= .9 * ss(.2, 1.4, nz(2, c.U, c.V, .8)) * ss(.02, .16, abs(c.V - .31)); c.rust += .25; c.row(.1, .05, 3.2, .05, pitch=.22, r=.028, h=.02); c.row(.1, .57, 3.2, .57, pitch=.22, r=.028, h=.02)
    for _ in range(26): scar(c, c.rnd.uniform(0, 3.1), c.rnd.uniform(.1, .5), c.rnd.uniform(.08, .4), c.rnd.uniform(1.2, 1.9), .012, .010)
    c.dings(40, (.012, .04)); c.dust += .5 * ss(.5, 0, c.U)
def p_ramb(c):
    p_plate(c, .75, 10, .25); [c.up(u - .06, 0, u + .06, 3, .03, .01) for u in (.6, 1.4, 2.55, 3.7, 4.5)]; [c.up(0, v - .05, 9, v + .05, .03, .01) for v in (.5, 1.4)]; [c.row(.1, v, 5, v, pitch=.15, r=.022) for v in (.5, 1.4, 1.93)]
def p_deck(c): p_plate(c, .85, 8, .1); g = ((c.U / .11 + c.V / .11) % 1 < .2) ^ ((c.U / .11 - c.V / .11) % 1 < .2); c.h += .004 * gaussian_filter(g.astype(float), .8); c.steel += .35 * ss(-.2, 1.2, nz(2, c.U, c.V, 1.2)); [c.row(a, .06, b, .06, pitch=.12) for a, b in ((.1, 4.4),)]
def p_smoke(c):
    w = c.w; c.dent(.006, 1.6); c.tone[:] = .56; c.chip[:] = .45; c.soot[:] = .75; c.dust[:] = .06; c.rust += .30 * ss(.2, 1.5, nz(1, c.U, c.V, 1.3))
    for v in (.06, 1.18): c.up(-1, v - .055, 9, v + .055, .012, .004); c.row(0, v, w, v, pitch=.095, r=.021)
    for u in (w / 2 - .05, w / 2 + .05): c.row(u, .16, u, 1.08, pitch=.09, r=.018)
    for u in (w * .22, w * .78): c.up(u - .24, .34, u + .24, .92, .016); c.frame(u - .20, .38, u + .20, .88, pitch=.13, r=.018)
    c.soot += .4 * np.exp(-((np.minimum(c.U, w - c.U)) / 1.0) ** 2); c.dings(14)
def p_sfront(c):
    x, y = c.U - 1.21, c.V - 1.21; r = np.hypot(x, y); a = np.arctan2(y, x); c.dent(.004, 1.4); c.tone[:] = .60; c.chip[:] = .7; c.soot[:] = .5 + .4 * ss(.3, 1., y); c.dust[:] = .10 + .3 * ss(-.4, -1.1, y)
    pol = lambda R_, n, **k: c.riv([(1.21 + R_ * math.cos(q), 1.21 + R_ * math.sin(q)) for q in np.arange(n) * 2 * math.pi / n + .06], **k)
    pol(1.12, 46, r=.021); pol(.93, 34, r=.018); c.h += .020 * np.clip((r - 1.045) / .008, 0, 1); c.h += .018 * np.clip((.80 - r) / .008, 0, 1); ringr = ss(.012, .0, abs(r - .815)); c.h -= .02 * ringr; c.rust += .5 * np.exp(-((r - .83) / .025) ** 2)
    for q in np.arange(14) * 2 * math.pi / 14 + .2: c.up(1.21 + .82 * math.cos(q) - .055, 1.21 + .82 * math.sin(q) - .025, 1.21 + .82 * math.cos(q) + .055, 1.21 + .82 * math.sin(q) + .025, .035, .008, q)       # dogs round the door
    pol(.90, 14, r=.022, h=.02); c.red += ss(.012, .0, abs(r - .985) - .045) * (1 - .8 * ss(.2, 1.5, nz(1, c.U, c.V, .9))); c.h += .01 * np.clip((.42 - r) / .008, 0, 1); pol(.36, 10, r=.016); c.steel += .5 * np.exp(-((r - .80) / .012) ** 2); c.dings(12)
def p_funnel(c):
    c.dent(.005, 1.2); c.tone[:] = .56; c.chip[:] = .5; c.soot[:] = .55 + .5 * ss(.8, 1.9, c.V); c.dust[:] = .05; c.rust += .35 * ss(.6, 1.5, nz(2, c.U, c.V, 1.1)); c.row(0, .10, c.w, .10, pitch=.12, r=.020)
    for v in (.40, 1.12): c.up(-1, v - .035, 9, v + .035, .014, .004); c.row(0, v, c.w, v, pitch=.10, r=.017)
    c.row(c.w * .5, .46, c.w * .5, 1.06, pitch=.08, r=.016); c.row(0, 1.50, c.w, 1.50, pitch=.13, r=.018); c.soot += .5 * ss(-.2, 1.2, nz(3, c.U, c.V, (.3, 2.))) * ss(.3, 1.4, c.V); c.dings(8)
def p_dome(c):
    c.dent(.005, 1.3); c.dust[:] = .4 + .3 * ss(.8, 1.3, c.V); c.soot[:] = .35; c.row(0, .10, c.w, .10, pitch=.11, r=.020); c.brass = np.maximum(c.brass, c.m(-1, .60, 9, .69, .004)); c.up(-1, .60, 9, .69, .012, .004); c.row(0, .78, c.w, .78, pitch=.11, r=.015); c.dings(8)
def p_cab(c):
    R = c.name.endswith('R'); c.dent(.007, 2.1); c.dust[:] = .28 + .5 * ss(.5, 0, c.V)
    c.up(.84, .0, 9, .28, .012, .004); c.row(.9, .245, DL - .05, .245); c.row(.9, .05, DL - .05, .05, pitch=.13); c.row(.9, DS1, DL - .08, DS1); c.row(.08, DS2 - .04, DC - .08, DS2 - .04, pitch=.11, r=.017); c.row(DC + .12, DSB - .05, DL - .08, DSB - .05, pitch=.12, r=.018)
    c.row(2.22, DS1 + .12, 2.22, 2.28, pitch=.1); c.up(DL - .10, 0, DL + 1, 3, .014, .004); c.row(DL - .05, .08, DL - .05, DSB - .15, pitch=.1); c.up(3.0, .28, 3.12, DS1 - .05, .013, .004); c.row(3.03, .34, 3.03, .96); c.row(3.09, .34, 3.09, .96); c.up(1.42, DS1 + .05, 1.52, DS2, .012, .004); c.row(1.47, 1.2, 1.47, 2.62, pitch=.1)
    for i, (a, b, v0, v1) in enumerate(((.82, 3.0, .28, DS1), (3.12, 3.8, .28, DS1), (.82, 1.42, DS1, DS2), (1.52, 2.17, DS1, DS2), (2.27, 3.1, DS1, DSB), (3.1, 3.8, DS1, DSB))): c.tone *= 1 + ([.09, -.10, -.06, .07, .12, -.11][i] * (1 if R else -1)) * c.m(a, v0, b, v1, .003); c.chip *= 1 + ([.5, 1.0, .3, .8, .4, .9][i if R else 5 - i] - 1) * c.m(a, v0, b, v1, .003); c.h -= .005 * np.sin(np.clip((c.U - a) / (b - a), 0, 1) * math.pi) * np.sin(np.clip((c.V - v0) / (v1 - v0), 0, 1) * math.pi)
    c.red += c.m(.82, .665, 9, .895, .003)               # the train's band carries on from the wagons
    # door: two panels, slit, hinges, handle
    D = c.m(.10, .06, .80, 2.36, .002) > 0; c.tone *= 1 - .10 * D; c.h -= .012 * (c.m(.19, .16, .71, .92, .005) + c.m(.19, 1.02, .71, 1.72, .005)); c.frame(.145, .11, .755, 2.31, pitch=.115, r=.017)
    for v in (.35, 1.25, 2.2): c.up(.08, v - .035, .36, v + .035, .016); c.riv([(.17, v), (.24, v), (.31, v)], r=.014)
    c.up(.20, WS - .115, .70, WS + .115, .014, .004); c.win(.24, WS - .075, .66, WS + .075, 1.0, 2, False); c.up(.60, 1.30, .74, 1.44, .02); c.up(.50, 1.355, .70, 1.385, .035, .01); c.steel += .7 * c.m(.50, 1.35, .70, 1.39, .008) + .5 * np.exp(-((c.U - .62) / .10) ** 2 - ((c.V - 1.42) / .16) ** 2)
    for i, w in enumerate(WIN): c.frame(w - .275, WS - .118, w + .275, WS + .118, pitch=.118, r=.014, h=.009); c.win(w - .23, WS - .075, w + .23, WS + .075, [1.1, .85][i] if R else [.8, 1.15][i], 3, i == (0 if R else 1))
    if R: c.up(2.55, 1.25, 3.2, 1.75, .012, .004, -.05); c.riv([(2.61 + .53 * i / 3, 1.33 + v - .027 * i) for i in range(4) for v in (0, .37)], r=.018); c.tone *= 1 - .2 * c.m(2.55, 1.25, 3.2, 1.75, .004, -.05); c.rust += .3 * c.m(2.55, 1.25, 3.2, 1.75, .004, -.05)
    else: c.up(3.25, 1.5, 3.65, 1.95, .02); c.frame(3.29, 1.54, 3.61, 1.91, pitch=.16, r=.016); c.h += .012 * c.disc(3.45, 1.72, .10)
    for u in (1.9, 2.6): c.up(u - .16, .36, u + .16, .60, .012); c.frame(u - .13, .385, u + .13, .575, pitch=.13, r=.013)
    c.soot += .5 * np.exp(-((c.U - 2.9) / .9) ** 2 - ((c.V - DSB) / .30) ** 2)      # coal dust over the bunker edge
    for _ in range(2): hit(c, c.rnd.uniform(1, 3.6), c.rnd.uniform(.4, 1.6), c.rnd.uniform(.03, .06))
    c.dings(20)
p_cabR = p_cabL = p_cab
def p_cabf(c):
    c.dent(.006, 2); c.dust[:] = .3; c.soot[:] = .35 + .3 * ss(2.2, 3.3, c.V)
    for s in (-1, 1): x = 1.6 + s * 1.20; c.up(x - .21, 2.43, x + .21, 2.66, .014); c.win(x - .17, 2.47, x + .17, 2.62, 1.0, 2, False)
    c.riv([(1.6 + q * math.sin(a), 1.75 + q * math.cos(a)) for q in (1.36,) for a in np.linspace(-1.5, 1.5, 34)], r=.017); c.riv([(1.6 + (RR - .10) * math.sin(AM * a) * .96, RYC - 1 + (RR - .10) * math.cos(AM * a)) for a in np.linspace(-.92, .92, 26)], r=.017); c.dings(10)
def p_cabr(c):
    c.dent(.005, 1.6); c.dust[:] = .35; c.soot[:] = .4 + .5 * ss(.5, .1, c.V); c.row(.25, .28, 2.95, .28, pitch=.12)
    for s in (-1, 1): x = 1.6 + s * .72; c.up(x - .34, .36, x + .34, .64, .014); c.frame(x - .31, .385, x + .31, .615, pitch=.125, r=.012); c.win(x - .28, .42, x + .28, .58, .95 if s < 0 else .7, 3, s < 0)
    c.riv([(1.6 + (RR - .10) * math.sin(AM * a) * .96, RYC - 3.15 + (RR - .10) * math.cos(AM * a)) for a in np.linspace(-.92, .92, 26)], r=.017); c.up(1.54, .3, 1.66, 1.3, .012); c.row(1.6, .36, 1.6, 1.12, pitch=.09); c.dings(6)
def p_back(c):
    c.dent(.007, 2); c.dust[:] = .3 + .5 * ss(.5, 0, c.V); H = c.H; c.up(-1, 0, 9, .26, .012, .004); c.row(.2, .225, 3.0, .225); c.row(.2, .05, 3.0, .05, pitch=.13); c.row(.12, 1.05, 3.08, 1.05); c.row(.2, H - .05, 3.0, H - .05, pitch=.12)
    for u in (1.12, 2.08): c.up(u - .06, .26, u + .06, H - .1, .013, .004); c.row(u - .035, .32, u - .035, H - .16); c.row(u + .035, .32, u + .035, H - .16)
    for s in (0, 1): c.riv([((3.2 - x if s else x), v) for v in np.linspace(.08, H - .15, 22) for x in [1.6 - (prof_half([1 + v])[0][0]) + .07]], r=.018)
    c.red += c.m(-1, .665, 9, .895, .003); [c.__setattr__('tone', c.tone * (1 + t * c.m(a, .26, b, H, .003))) for a, b, t in ((0, 1.06, .07), (1.18, 2.02, -.07), (2.14, 3.2, .04))]
    c.up(1.30, 1.35, 1.92, 1.95, .016); c.frame(1.35, 1.40, 1.87, 1.90, pitch=.13, r=.017); c.up(1.42, 1.60, 1.80, 1.66, .02); c.soot += .55 * ss(H - .6, H, c.V) * ss(-.8, 1, nz(3, c.U, c.V, (.4, 2.5))); hit(c, 2.5, 1.45, .06); c.dings(14)
def p_croof(c):
    s = c.V - .05; c.dent(.008, 2.0); c.dust[:] = .60; c.soot += .55 * ss(2.4, .2, c.U) + .25; c.chip[:] = .8
    for r in (.05, .90, 1.77, 2.62): c.row(r, .08, r, RS, pitch=.10, r=.018)
    for i, (a, b) in enumerate(((.1, .85), (.95, 1.72), (1.82, 2.57))): c.tone *= 1 + [.06, -.08, .04][i] * c.m(a, -1, b, 9, .002); [c.row(a, v, b, v, r=.018) for v in (.75, RS - .7)]; c.h += .010 * c.m(a, .72, b, RS - .67, .004); c.row(a, .07, b, .07, pitch=.12, r=.017); c.row(a, RS - .02, b, RS - .02, pitch=.12, r=.017)
    c.up(1.95, .2, 2.4, .62, .012, .004, .06); c.rust += .3 * c.m(1.95, .2, 2.4, .62, .004, .06); c.dings(24, (.012, .05))
def p_coal(c):
    c.coal[:] = 1; r = c.rnd; n = 620; P = r.random((n, 2)) * A([c.w + .2, c.H + .2]) - .1; Q = np.stack([c.U.ravel(), c.V.ravel()], -1); d, i = cKDTree(P).query(Q, k=2); g = r.normal(0, .55, (n, 2)); o = r.uniform(0, .035, n); k = i[:, 0]
    h = o[k] + ((Q - P[k]) * g[k]).sum(1) * .45; e = np.clip((d[:, 1] - d[:, 0]) / .012, 0, 1); c.h += (h - .03 * (1 - e)).reshape(c.U.shape); c.tone *= (r.uniform(.6, 1.7, n)[k] * (.35 + .65 * e)).reshape(c.U.shape)
def p_sole(c):
    p_plate(c, .55, 6, .15); c.h += .012 * (c.m(-1, 0, 9, .03) + c.m(-1, .17, 9, .2)); c.row(.1, .10, 3.8, .10, pitch=.27, r=.02)
def p_rb(c): p_tread2(c); c.dust[:] = .7; c.steel += .25 * ss(.0, 1.3, nz(1, c.U, c.V, 1.2)); [c.up(u - .004, 0, u + .004, 1, -.01, .003) for u in np.arange(1.3, 7.7, 1.3)]; c.oil += .3 * ss(.4, 1.6, nz(2, c.U, c.V, 1.))
def p_fbeam(c): p_plate(c, .45, 14); c.red += c.m(.05, .10, 3.45, .42, .004) * (1 - .8 * ss(.1, 1.4, nz(1, c.U, c.V, 1.))); c.row(.08, .05, 3.42, .05, pitch=.13); c.row(.08, .47, 3.42, .47, pitch=.13); [c.riv([(u + a, .26 + b) for a in (-.1, .1) for b in (-.1, .1)], r=.03, h=.024) for u in (.5, 1.75, 3.0)]
def p_mframe(c):
    p_plate(c, .6, 20, .2); c.oil += .55 * ss(-.4, 1.1, nz(1, c.U, c.V, 1.1)); c.tone *= .85; z = lambda q: 5.6 - q
    for a in DRZ:
        u = z(a); c.up(u - .20, 0, u + .20, .55, .03, .01); c.riv([(u + s * .16, v) for s in (-1, 1) for v in (.08, .2, .32, .44)], r=.022, h=.018)
        for k in range(7): c.up(u - .62 + .07 * k, .66 + .035 * k * 0 + .028 * k, u + .62 - .07 * k, .69 + .028 * k, .02 + .001 * k, .004)
    for u in (1.95, 3.9, 5.75): q = np.clip((.16 - np.hypot((c.U - u) * .6, c.V - .36)) / .01, 0, 1); c.h -= .04 * q; c.void = np.maximum(c.void, .8 * q)
    c.row(.1, .95, 8.5, .95, pitch=.14, r=.02); c.row(.1, .06, 8.5, .06, pitch=.28, r=.02)
def fire(c, u0, v0, u1, v1, lum=1., bars=8):
    """grate seen through a damper: coals, brighter low down, bars in front"""
    m = c.m(u0, v0, u1, v1, .006); y = (c.V - v0) / (v1 - v0); n = nz(1, c.U, c.V, .35) + .7 * nz(2, c.U, c.V, .16); L = np.clip(.55 + .30 * n + .35 * (1 - y), .05, 1.3) * lum
    for i in range(1, bars): L *= 1 - .92 * ss(.018, .010, abs(c.U - u0 - (u1 - u0) * i / bars))
    t = np.clip(L - .45, 0, .8)[..., None] / .8; c.glow = np.maximum(c.glow, (A([1., .26, .035]) * (1 - t) + A([1., .74, .30]) * t) * np.clip(L, 0, 1)[..., None] * m[..., None]); c.glass = np.maximum(c.glass, m); c.up(u0 - .05, v0 - .05, u1 + .05, v0, .02); c.up(u0 - .05, v1, u1 + .05, v1 + .05, .02)
    o = np.hypot(np.maximum(np.maximum(u0 - c.U, c.U - u1), 0), np.maximum(np.maximum(v0 - c.V, c.V - v1), 0)); c.glow += (A([1., .30, .06]) * .20 * lum)[None, None] * (np.exp(-o / .07) * (1 - m))[..., None]
def p_ash(c): p_plate(c, .5, 6, .4); c.soot[:] = .4; c.frame(.08, .05, 2.6, 1.1, pitch=.14); fire(c, 1.95, .16, 2.52, .44, 1.05, 7); fire(c, .30, .16, 1.10, .34, .9, 9); fire(c, 1.25, .16, 1.80, .34, .8, 6)
def p_ashr(c): p_plate(c, .5, 4, .5); c.soot[:] = .5; fire(c, .25, .30, .95, .62, 1., 8); fire(c, 1.15, .30, 1.85, .62, .85, 8); c.frame(.06, .06, 2.04, 1.1, pitch=.15)
def p_brass(c): p_plate(c, .22, 1); c.brass[:] = 1; c.oil += .25 * ss(0, 1.2, nz(1, c.U, c.V, .7)); c.soot += .3 * ss(0, 1.5, nz(2, c.U, c.V, .9))
def p_pipe(c): p_plate(c, .35, 2, .15); c.tone[:] = .88; [c.up(u - .02, -1, u + .02, 9, .008, .004) for u in (.18, .72, 1.25)]; c.soot += .25
def p_dwheel(c):
    x, y = c.U - .87, c.V - .87; r = np.hypot(x, y); p_plate(c, .55, 4, .15); c.tone[:] = .55; c.dust[:] = .30; c.oil += .75 * ss(.42, .05, r) + .3 * ss(-.2, 1.2, nz(1, c.U, c.V, .8)); c.steel += 1.2 * ss(.775, .795, r); c.polish += .9 * ss(.785, .80, r); c.h += .012 * ss(.692, .685, r) ; c.rust += .35 * np.exp(-((r - .77) / .02) ** 2); c.h -= .004 * np.exp(-((r - .745) / .006) ** 2); c.riv([(.87 + .725 * math.cos(q), .87 + .725 * math.sin(q)) for q in np.arange(24) * math.pi / 12 + .13], r=.014); c.h += .02 * np.clip((.10 - r) / .01, 0, 1); c.red += 0
def p_dtread(c): c.polish[:] = .9; c.steel[:] = 1.1; c.dust[:] = .08; c.chip[:] = 0; c.rust += .1
def p_crod(c):
    c.dent(.001, 1.); c.steel[:] = 1.25; c.dust[:] = .02; c.polish[:] = 1 - .55 * c.m(.35, .070, 3.6, .150, .02) - .25 * ss(.6, 1.8, nz(1, c.U, c.V, .8)); c.oil += .30 * ss(.2, 1.5, nz(2, c.U, c.V, .7)); c.h -= .010 * c.m(.35, .070, 3.6, .150, .010); c.oil += .35 * c.m(.35, .070, 3.6, .150, .02); c.dust += .12 * c.m(.35, .070, 3.6, .150, .02); c.rust += .2 * ss(.8, 1.8, nz(3, c.U, c.V, .6)); [c.riv([(u, .22)], r=.015) for u in (.3, 1.9, 3.6)]
def p_cyl(c): p_plate(c, .35, 4, .1); c.oil += .35 * ss(-.2, 1.2, nz(1, c.U, c.V, 1.)); [c.row(0, v, c.w, v, pitch=.09, r=.018, h=.014) for v in (.035, 1.05)]; [c.up(-1, v - .02, 9, v + .02, .010) for v in (.38, .72)]; c.row(c.w / 2, .16, c.w / 2, .94, pitch=.1, r=.014)
def p_cylc(c): p_plate(c, .35, 2, .1); r = np.hypot(c.U - .37, c.V - .37); c.oil += .35; c.steel += .4 * np.exp(-((r - .22) / .02) ** 2); c.riv([(.37 + .275 * math.cos(a), .37 + .275 * math.sin(a)) for a in np.arange(14) * math.pi / 7], r=.022, h=.02); c.h += .015 * np.clip((.09 - r) / .008, 0, 1)
def p_chest(c): p_plate(c, .35, 3, .1); c.oil += .35; c.frame(.05, .05, .75, .31, pitch=.09, r=.017, h=.014)
def p_sand(c): c.dent(.004, 1.2); c.dust[:] = .45; c.soot[:] = .2; c.frame(.05, .05, .95, .57, pitch=.10, r=.017); c.h += .012 * c.m(.12, .12, .88, .50, .01); c.dings(5)
def p_sandt(c): c.dent(.004, 1.2); c.dust[:] = .7; c.soot[:] = .45; c.frame(.06, .06, .94, .78, pitch=.11, r=.018); c.steel += .3 * np.exp(-((c.U - .5) / .2) ** 2 - ((c.V - .42) / .2) ** 2); c.dings(5)
def p_drum(c): p_plate(c, .3, 4, .1); c.brass = np.maximum(c.brass, c.m(-1, .36, 9, .40, .003)); c.row(0, .10, c.w, .10, pitch=.10, r=.010)
def lens(c, R_, cx):
    """oil headlight: reflector rings, a burner that burns out white, dirt on the glass"""
    r = np.hypot(c.U - cx, c.V - cx) / R_; q = np.clip((1 - r) / .03, 0, 1); L = .46 + 1.25 * np.exp(-(r / .40) ** 2)  + .10 * np.cos(np.arctan2(c.V - cx, c.U - cx) * 16) * ss(.45, .9, r) + .10 * ss(-.2, 1, nz(1, c.U, c.V, .6)); L *= 1 - .35 * ss(.4, 1.7, nz(2, c.U, c.V, .45)) * ss(.3, .9, r); L = np.maximum(L * (1 - .25 * ss(.85, 1., r)), .46 + .16 * ss(.62, .82, r) - .22 * ss(.90, 1., r))
    t = np.clip(L - .5, 0, 1)[..., None]; c.glow = (A([1., .62, .26]) * (1 - t) + A([1., .90, .66]) * t) * np.clip(L, 0, 1)[..., None] * q[..., None]; c.glass = q; c.tone[:] = 1.1
def p_hlens(c): lens(c, .385, .42)
def p_slens(c): lens(c, .19, .21)

# ---------------------------------------------------------------- weathering: heights and masks -> colour, normal, ORM, light
def finish(c, ao):
    C = c.c; U, V = c.U + c.o[0], c.V + c.o[1]; dn = (C['ru'], C['rv']); n1, n2, n3 = nz(0, U, V, 3.1), nz(1, U, V, 1.1), nq(FN, U, V, .8)
    if C['edge']:
        d = np.minimum(np.minimum(c.U, c.w - c.U), np.minimum(c.V, c.H - c.V)); c.h -= .5 * C['edge'] * (1 - np.clip(d / C['edge'], 0, 1)) ** 2
    paint = (1 - c.wood) * (1 - c.rub) * (1 - c.brass) * (1 - c.coal)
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
    br = A([.52, .39, .20]) * (1 + .10 * n3 + .10 * n2)[..., None]; bm = c.brass * (1 - .35 * ss(.6, 1.8, n1 + n2)); col = mix(col, br, bm); rough = rough * (1 - bm) + .40 * bm; metal = np.maximum(metal * (1 - c.brass), .9 * bm)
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
    po = np.clip(c.polish - .30 * ss(.3, 1.6, n1 + .5 * n3), 0, 1) * (1 - .2 * np.clip(rm, 0, 1)); col = mix(col, A([.67, .645, .60]) * (1 + .06 * n3 + .06 * n2)[..., None], po); rough = rough * (1 - po) + (.36 + .05 * n2) * po; metal = metal * (1 - po) + .80 * po
    k_ = c.coal; col = mix(col, A([.052, .050, .050])[None, None] * c.tone[..., None], k_); rough = rough * (1 - k_) + (.66 + .10 * n2) * k_; metal *= 1 - k_
    AO = np.clip(occ * (.28 + .72 * ao), 0, 1); col *= (1 - .55 * (1 - occ) - .22 * (1 - ao))[..., None]
    gx, gy = np.gradient(c.h, axis=1) * dn[0], -np.gradient(c.h, axis=0) * dn[1]; q = 1.15; n = np.stack([-gx * q, -gy * q, np.ones_like(gx)], -1); L = np.linalg.norm(n[..., :2], axis=-1, keepdims=True); n[..., :2] *= np.minimum(1, 2.2 / np.maximum(L, 1e-6)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip(col, 0, 1), n, np.stack([AO, np.clip(rough, .2, 1), np.clip(metal, 0, 1)], -1), np.clip(c.glow, 0, 1)

def ao_bake(g, targets):
    """Occlusion between parts on the assembled engine, baked on the one copy that owns each chart."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = 1.2
    S = T // 2; img = bpy.data.images.new('ao', S, S, float_buffer=True, is_data=True); mat = bpy.data.materials.new('m'); mat.use_nodes = True; t = mat.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; mat.node_tree.nodes.active = t
    def mesh(ix, nm):
        P = np.concatenate([g.p[i] for i in ix]); me = bpy.data.meshes.new(nm); me.from_pydata(P.tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist()); uv = np.concatenate([atlas_uv(g.c[i], g.uv[i]) for i in ix]); uv[:, 1] = 1 - uv[:, 1]
        me.uv_layers.new().data.foreach_set('uv', uv.astype(np.float32).ravel()); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); me.materials.append(mat); return o
    a = [i for i in range(len(g.p)) if g.u[i] and g.c[i] in targets]; s = set(a); o = mesh(a, 'a'); mesh([i for i in range(len(g.p)) if i not in s], 'b')
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.bake(type='AO', margin=8, margin_type='EXTEND'); r = np.array(img.pixels[:], np.float32).reshape(S, S, 4)[::-1, :, 0]
    return np.repeat(np.repeat(r, 2, 0), 2, 1)

def glb(path, meshes, imgs):
    J = dict(asset=dict(version='2.0', generator='ds_engine.py'), scene=0, scenes=[dict(nodes=list(range(len(meshes))))], nodes=[], meshes=[], accessors=[], bufferViews=[], extensionsUsed=['KHR_materials_emissive_strength'], samplers=[dict(magFilter=9729, minFilter=9987)], images=[], textures=[]); B = bytearray()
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
    J['materials'] = [dict(name='ds_engine', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1), occlusionTexture=dict(index=2), emissiveTexture=dict(index=3), emissiveFactor=[1, 1, 1], extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=3.0)))]
    while len(B) % 4: B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x4E4942) + B)
PACK = """import { createRequire } from 'module'; const q = createRequire('/tmp/gt/node_modules/x.js');
const { NodeIO } = q('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } = q('@gltf-transform/extensions'), F = q('@gltf-transform/functions'), M = q('meshoptimizer');
await M.MeshoptEncoder.ready; await M.MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': M.MeshoptEncoder, 'meshopt.decoder': M.MeshoptDecoder });
const d = await io.read(process.argv[2]);
await d.transform(F.reorder({ encoder: M.MeshoptEncoder }), F.quantize({ pattern: /^(NORMAL|TEXCOORD_0)$/, quantizeNormal: 10, quantizeTexcoord: 14 }));
d.createExtension(KHRMeshQuantization).setRequired(true); d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(process.argv[3], d);"""
def packed(n):
    """WebP textures and meshopt; positions stay unquantised so both nodes keep identity transforms"""
    G = '/tmp/gt/node_modules/.bin/gltf-transform'; a, b = f'{OUT}/{n}_a.glb', f'{OUT}/{n}_b.glb'
    c_ = f'{OUT}/{n}_c.glb'
    for i, o, sl, q in ((f'{OUT}/{n}_src.glb', a, '{baseColor*,emissive*}', '86'), (a, c_, '{occlusion*,metallic*}', '78'), (c_, b, 'normalTexture', '93')): subprocess.run([G, 'webp', i, o, '--slots', sl, '--quality', q, '--effort', '100'], check=True, stdout=subprocess.DEVNULL)
    os.remove(c_)
    open(f'{OUT}/pack.mjs', 'w').write(PACK); subprocess.run(['node', f'{OUT}/pack.mjs', b, f'{OUT}/{n}.glb'], check=True); os.remove(a); os.remove(b); print(n, 'packed KB', os.path.getsize(f'{OUT}/{n}.glb') // 1024)


def main():
    M = [build(0), build(1)]
    for g in M: print(len(g.p), {c: g.c.count(c) for c in sorted(set(g.c), key=lambda c: -g.c.count(c))[:22]}); P = np.concatenate(g.p); print(P.min(0).round(2), P.max(0).round(2))
    im = None
    if '--geo' in sys.argv: im = [Image.new('RGB', (8, 8), c) for c in ((128, 128, 128), (128, 128, 255), (255, 150, 0), (0, 0, 0))]
    else:
        own = {c for c in CH if not CH[c]['shared']}; f = f'{OUT}/ao{T}.npz'
        if os.path.exists(f) and '--keepao' in sys.argv: a0 = np.load(f)['arr_0']
        else: a0 = ao_bake(M[0], own); np.savez(f, a0)
        X = [np.zeros((T, T, 3), np.float32) for _ in range(4)]; X[1][..., 2] = 1; X[0][:] = .25; X[2][:] = (1, .8, 0)
        for n in CH:
            c = Cv(n); globals()['p_' + n](c); x, y, w, h = CH[n]['px']; sl = (slice(y, y + h), slice(x, x + w)); ao = np.ones((h, w)) * .85 if CH[n]['shared'] else gaussian_filter(np.clip(a0[sl], 0, 1), 2)
            for a, r in zip(X, finish(c, ao)): a[sl] = r
        H = T // 2; dn = lambda a: a.reshape(H, 2, H, 2, 3).mean((1, 3)); lin = lambda a: np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
        n = dn(X[1]); n /= np.linalg.norm(n, axis=-1, keepdims=True); im = [srgb(dn(lin(X[0]))), n * .5 + .5, dn(X[2]), srgb(dn(lin(X[3])))]; im = [Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)) for a in im]
        for a, k in zip(im, ('col', 'nor', 'orm', 'emi')): a.save(f'{OUT}/{k}.png')
    N = 'ds_engine'; glb(f'{OUT}/{N}_src.glb', [(N, M[0]), (N + '_lod', M[1])], im); glb(f'{OUT}/{N}_near.glb', [(N, M[0])], im)
main()
if '--geo' not in sys.argv: packed('ds_engine')

