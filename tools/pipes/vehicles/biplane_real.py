# era6_biplane: an original two-seat fabric biplane of about 1914, for flying from the seat, walking round and passing overhead.
# Linen wings with ribs, scalloped trailing edge and separate ailerons, one bay of paired struts; nine-cylinder engine at the mouth of an
# open cowl; race number, name and red bands; chocks and tie-down ropes in a node of their own (era6_biplane_tiedown, hide at will); carved
# laminated propeller; two cockpits; bungee-sprung V undercarriage; every wire has a fitting at each end.
#   python biplane_real.py -- OUTDIR [--tex] [--geo]      (--tex repaints the atlases, --geo stops before the AO bake/pack)
# Frame: x forward, y left, z up in the airframe's own axes: d = metres behind the propeller hub, h = above the thrust line;
# W() leans the airframe tail-down about the hub. The game's origin, eye, wheel places and node names are kept.
import bpy, sys, os, math, json, subprocess, struct
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import biplane_tex as bt
from biplane_tex import uv, RIB, SPARS, AIL, STAT, STRUT, KD, KW, KT, KB, KC, blade
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
os.makedirs(OUT, exist_ok=True)
ID = 'era6_biplane'
R = np.random.default_rng(6)
HUB, TILT, Y0 = np.array([7.52, 0., 1.62]), math.radians(7.3), 5.0
WHEEL = {'left': np.array([6.216237, .853699, .362159]), 'right': np.array([6.216237, -.858763, .362159])}
RW = .3621
ct, st_ = math.cos(TILT), math.sin(TILT)
unit = lambda v: np.asarray(v, float) / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def W(d, y, h):
    d, y, h = np.broadcast_arrays(np.asarray(d, float), np.asarray(y, float), np.asarray(h, float))
    return np.stack([HUB[0] - d * ct - h * st_, y, HUB[2] - d * st_ + h * ct], -1)


def Wi(p):
    """world -> d, y, h"""
    x, z = p[..., 0] - HUB[0], p[..., 2] - HUB[2]
    return -(x * ct + z * st_), p[..., 1], -x * st_ + z * ct


# ------------------------------------------------------------------------------------------------ mesh store
GEO, LOD = {}, False


class Geo:
    def __init__(s): s.v, s.f, s.u, s.c, s.m, s.n = [], [], [], [], [], 0


def add(node, V, F, U, mat, col=1.):
    """V (n,3), F list of arrays (k, 3|4) into V, U per-vertex uv, col scalar | (n,) | (n,3)."""
    g = GEO.setdefault(node + ('_lod' if LOD else ''), Geo())
    V = np.asarray(V, float).reshape(-1, 3)
    col = np.asarray(col, float)
    c = np.broadcast_to(col[..., None] if col.ndim == 1 and len(col) == len(V) and len(V) != 3 else col, (len(V), 3))
    g.v.append(V); g.u.append(np.asarray(U, float).reshape(-1, 2)); g.c.append(c)
    for f in F:
        if len(f): g.f.append(np.asarray(f) + g.n); g.m.append(np.full(len(f), mat))
    g.n += len(V)


def grid(node, P, U, mat, col=1., out=None, wrap=False):
    """P (n, m, 3) sheet of quads. out = a point the faces must look away from (or a direction function), to set the winding."""
    n, m = P.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    a = (i * m + j).ravel()
    F = np.stack([a, a + 1, a + m + 1, a + m], -1)
    V = P.reshape(-1, 3)
    if out is not None:
        N = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
        C = V[F].mean(1)
        o = out(C) if callable(out) else C - np.asarray(out)
        if (N * o).sum() < 0: F = F[:, [0, 3, 2, 1]]                       # same diagonal, so thin upper and lower skins never cross
    if np.ndim(col) == 2: col = np.asarray(col).reshape(-1)
    elif np.ndim(col) == 3: col = np.asarray(col).reshape(-1, 3)
    add(node, V, [F], np.asarray(U).reshape(-1, 2), mat, col)


def fan(node, ring, U, mat, col=1., nrm=None):
    c = ring.mean(0)
    n = len(ring)
    V = np.vstack([ring, c])
    F = np.stack([np.full(n, n), np.arange(n), (np.arange(n) + 1) % n], -1)
    if nrm is not None and (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) @ np.asarray(nrm, float)).sum() < 0: F = F[:, ::-1]
    add(node, V, [F], np.vstack([U, U.mean(0)]), mat, col)


def frames(P, up):
    P = np.asarray(P, float)
    t = unit(np.gradient(P, axis=0)) if len(P) > 2 else np.repeat(unit(P[1:] - P[:1]), 2, 0)
    up = np.broadcast_to(np.asarray(up, float), P.shape)
    b = unit(up - (up * t).sum(1, keepdims=True) * t)
    return t, b, np.cross(t, b)


CIRC = lambda n, tw=0.: np.stack([np.cos(np.arange(n) / n * 2 * np.pi + tw), np.sin(np.arange(n) / n * 2 * np.pi + tw)], -1)
FOIL = np.array([[-.5, 0], [-.30, .40], [.06, .47], [.5, .05], [.5, -.05], [.06, -.47], [-.30, -.40]])      # a = chord (nose at -), b = thickness
RECT = np.array([[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]])


def tube(node, P, sect, size, up, reg, mat, col=1., uvl=None, uvr=None, caps=(0, 0), ends=None):
    """Sweep a closed section along P. size: scalar | (n,) | (n,2). up = direction of the section's first axis. uv along x of the region."""
    P = np.asarray(P, float)
    n, m = len(P), len(sect)
    size = np.asarray(size, float)
    size = np.broadcast_to(size[:, None] if size.ndim == 1 and len(size) == n and n != 2 else size, (n, 2)) if size.ndim < 2 else size
    t, a, b = frames(P, up)
    V = P[:, None] + a[:, None] * (sect[None, :, :1] * size[:, None, :1]) + b[:, None] * (sect[None, :, 1:] * size[:, None, 1:])
    V = np.concatenate([V, V[:, :1]], 1)
    _, _, _, _, _, x0, y0, w, h = bt.REG[reg]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    if uvl is None: o = R.uniform(0, max(w - L[-1], 0)); s = min(1, w / max(L[-1], 1e-6)); uu = x0 + o + L * s
    else: uu = x0 + w * (uvl[0] + (uvl[1] - uvl[0]) * L / max(L[-1], 1e-9))
    r = uvr or (0, 1)
    vv = y0 + h * (r[0] + (r[1] - r[0]) * np.arange(m + 1) / m)
    grid(node, V, uv(reg, uu[:, None], vv[None]), mat, col if np.ndim(col) != 1 else np.repeat(np.asarray(col)[:, None], m + 1, 1), out=lambda C: C - P[np.argmin(((C[:, None] - P[None]) ** 2).sum(2), 1)] if n > 2 else C - (P[0] + (P[1] - P[0]) * (((C - P[0]) @ (P[1] - P[0])) / ((P[1] - P[0]) @ (P[1] - P[0])))[:, None]))
    for e, k in zip((0, -1), caps):
        if k:
            U = uv(reg, x0 + w * .5 + sect[:, 0] * w * .1, y0 + h * .5 + sect[:, 1] * h * .1)
            fan(node, V[e, :-1], U, mat, np.asarray(col).ravel()[0] if np.ndim(col) < 2 else 1., nrm=t[e] * (1 if e else -1))


def box(node, c, ax, size, reg, mat, col=1.):
    """c centre, ax 3x3 rows = axes, size 3."""
    ax, s = np.asarray(ax, float), np.asarray(size, float) / 2
    c = np.asarray(c, float)
    x0, y0, w, h = bt.REG[reg][5:]
    ou, ov = R.uniform(0, max(w - 2 * s.max(), 0)), R.uniform(0, max(h - 2 * s.max(), 0))
    for k in range(3):
        i, j = [q for q in range(3) if q != k]
        for sg in (-1, 1):
            if LOD and k == 2 and sg < 0: pass
            q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
            V = c + ax[k] * s[k] * sg + q[:, :1] * s[i] * ax[i] + q[:, 1:] * s[j] * ax[j]
            F = np.array([[0, 1, 2, 3]])
            if np.cross(V[1] - V[0], V[2] - V[0]) @ (ax[k] * sg) < 0: F = F[:, ::-1]
            add(node, V, [F], uv(reg, x0 + ou + (q[:, 0] + 1) * s[i], y0 + ov + (q[:, 1] + 1) * s[j]), mat, col)


def lathe(node, c, axis, prof, n, reg, mat, col=1., up=(0, 0, 1), arc=(0, 2 * np.pi), uvx=None, uvy=None):
    """prof [(along axis, radius)], uv x = round, y = along the profile."""
    axis = unit(axis)
    a = unit(np.asarray(up, float) - (np.asarray(up, float) @ axis) * axis)
    b = np.cross(axis, a)
    th = np.linspace(arc[0], arc[1], n + 1)
    pr = np.asarray(prof, float)
    V = np.asarray(c, float) + pr[:, None, :1] * axis + pr[:, None, 1:] * (np.cos(th)[None, :, None] * a + np.sin(th)[None, :, None] * b)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))])
    x0, y0, w, h = bt.REG[reg][5:]
    ux = uvx or (0, 1); uy = uvy or (0, 1)
    uu = x0 + w * (ux[0] + (ux[1] - ux[0]) * np.linspace(0, 1, n + 1))
    vv = y0 + h * (uy[0] + (uy[1] - uy[0]) * L / max(L[-1], 1e-9))
    mid = np.asarray(c, float) + axis * pr[:, 0].mean()
    # winding by the profile's own sense: outward = left of the direction of travel along (axis, radius)
    i, j = np.meshgrid(np.arange(len(pr) - 1), np.arange(n), indexing='ij')
    m = n + 1
    q = (i * m + j).ravel()
    F = np.stack([q, q + 1, q + m + 1, q + m], -1)
    add(node, V.reshape(-1, 3), [F], uv(reg, uu[None], vv[:, None]).reshape(-1, 2), mat, col if np.ndim(col) != 1 else np.repeat(col, m))
    return V


FAB, HARD, BODY, GLASS = 0, 1, 2, 3
AIR = unit(W(-1, 0, 0) - W(0, 0, 0))                                          # forward along the thrust line
UPB = unit(W(0, 0, 1) - W(0, 0, 0))
LEFT = np.array([0., 1, 0])
B = 'body'

# ------------------------------------------------------------------------------------------------ wings
CH = bt.CHORD
DIH = math.radians(3.0)
WING = {'u': dict(d=.78, h=1.17, inc=math.radians(2.2), y0=0., tip=4.86), 'l': dict(d=1.20, h=-.46, inc=math.radians(2.6), y0=.462, tip=4.62)}
XC = np.array([0, .014, .07, .21, AIL[2] / CH * .62, AIL[2] / CH])                                   # chord fractions to the aileron hinge
XT = np.array([AIL[2] / CH, .87, 1.])


def foil(x):
    """Thin cambered section of the period: (top, bottom) as fractions of chord."""
    cam = .066 * (1 - ((x - .36) / np.where(x < .36, .36, .64)) ** 2)
    th = .040 * np.sqrt(np.clip(x, 0, 1) / .10) * np.exp(.5 * (1 - x / .10)) * .42 + .021 * np.sin(np.pi * np.clip(x, 0, 1) ** .55) + .0022
    return cam + th * np.where(x > 0, 1, 0), cam * .80 - th * .62 * np.where(x > 0, 1, 0)


def wpt(w, side, y, x, z):
    """wing point: y = distance out, x = metres behind the leading edge, z = metres above the chord line."""
    q = WING[w]
    ci, si = math.cos(q['inc']), math.sin(q['inc'])
    d = q['d'] + x * ci + z * si
    h = q['h'] - x * si + z * ci + np.maximum(y - .55, 0) * math.tan(DIH) + .004 * np.sin(y * 1.9) * np.sin(y * .8 + side)
    return W(d, side * y, h)


def tipcut(w, y):
    """how much the rounded tip takes from the leading and trailing edges at y (m)."""
    e = np.clip((y - (WING[w]['tip'] - .74)) / .74, 0, 1)
    f = 1 - np.sqrt(np.clip(1 - e ** 2.3, 0, 1))
    cut = .34 * np.sqrt(np.clip(1 - (y / .50) ** 4, 0, 1)) if w == 'u' else 0.                       # the pilot's view upwards
    return .60 * f * CH, CH - .36 * f * CH - cut


def wing(w, side):
    q = WING[w]
    ribs = RIB[RIB >= q['y0'] - .02]
    if w == 'l': ribs = np.concatenate([[q['y0']], ribs[ribs > q['y0'] + .06]])
    if LOD: ys = np.array([q['y0'], .56, 2.05, 4.1, q['tip'] - .2, q['tip']]); mid = np.zeros(len(ys), bool)
    else:
        m = (ribs[1:] + ribs[:-1]) / 2
        ys = np.concatenate([ribs, m, q['tip'] - np.array([.28, .17, .085, .035, .009, 0])]); mid = np.concatenate([ribs * 0, m * 0 + 1, np.zeros(6)]).astype(bool)
        ex_ = [AIL[0], AIL[1]] + ([.33, .46, .49, .505] if w == 'u' else []); ys = np.concatenate([ys, ex_]); mid = np.concatenate([mid, [False] * len(ex_)])
        o = np.argsort(ys); ys, mid = ys[o], mid[o]
        k = np.concatenate([[True], np.diff(ys) > .008]); ys, mid = ys[k], mid[k]
        ail = [ys[np.argmin(abs(ys - AIL[0]))], ys[np.argmin(abs(ys - AIL[1]))]]
    xs = np.array([0, .13, .42, 1.]) if LOD else np.concatenate([XC, XT[1:]])

    def sheet(sel, xs_, x_shift=0., droop=0., z_off=0.):
        y, md = ys[sel], mid[sel]
        le, te = tipcut(w, y)
        full = xs_[None] * CH
        H0 = AIL[2]; H1 = np.minimum(H0, le + (te - le) * .82)[:, None]          # rows bunch up evenly inside the rounded tip
        x = np.where(full < H0, le[:, None] + (H1 - le[:, None]) * full / H0, H1 + (te[:, None] - H1) * (full - H0) / (CH - H0))
        if not LOD: x = x - np.where(md, .026, 0)[:, None] * np.clip((full / CH - .86) / .14, 0, 1)       # cloth pulls the wire edge into scallops
        c = np.maximum(te - le, .02)[:, None]
        t, b = foil(np.clip((x - le[:, None]) / c, 0, 1))
        s = np.clip(c / CH, .25, 1)
        q_ = np.clip((WING[w]['tip'] - y) / .20, 0, 1)[:, None]; t, b = t * CH * s * q_, b * CH * s * q_       # the tip bow lies flat
        e = np.sin(np.pi * np.clip((x - le[:, None]) / c, 0, 1)) * .004; t, b = t + e, b - e
        sag = np.where(md, .0075, 0)[:, None] * np.sin(np.pi * np.clip(x / CH, 0, 1) ** .7)
        t, b = t - sag, b + sag * .6
        if droop:
            dx = x - AIL[2]; t, b = t - dx * droop, b - dx * droop
        return y, x + x_shift, t, b

    def skin(y, x, t, b, col_t=1., col_b=1., full=False):
        if full:                                                                # meet the coarser neighbour without a slit
            for j in (1, 3): f = (x[0, j] - x[0, j - 1]) / (x[0, j + 1] - x[0, j - 1]); b[0, j] = b[0, j - 1] * (1 - f) + b[0, j + 1] * f
        Pt, Pb = wpt(w, side, y[:, None], x, t), wpt(w, side, y[:, None], x, b)
        o = lambda C: np.broadcast_to(UPB, C.shape)
        grid(B, Pt, uv('wt', y[:, None], x), FAB, col_t, out=o)
        j = np.r_[0, 2, 4:x.shape[1]] if x.shape[1] > 5 and not full else np.arange(x.shape[1])      # the flat underside needs fewer rows
        grid(B, Pb[:, j], uv('wu' if w == 'u' else 'wl', y[:, None], x[:, j]), FAB, col_b, out=lambda C: -o(C))
        return Pt, Pb

    def close(Pa, Pb, u, reg, away, col=.55):
        grid(B, np.stack([Pa, Pb], 1), np.stack([u, np.where(u[..., :1] > .5, u - .010, u + [.010, -.010])], 1), FAB, col, out=lambda C: np.broadcast_to(away, C.shape))

    n = len(ys)
    if LOD:
        y, x, t, b = sheet(slice(None), xs); Pt, Pb = skin(y, x, t, b)
        if w == 'l': close(Pt[0], Pb[0], uv('wt', y[0], x[0]), 'wt', -side * LEFT)
        return
    i0, i1 = int(np.argmin(abs(ys - AIL[0]))), int(np.argmin(abs(ys - AIL[1])))
    hx = AIL[2] / CH
    front = np.concatenate([XC[:-1], [hx - .012 / CH]])
    aft = np.concatenate([[hx + .010 / CH], XT[1:]])
    y, x, t, b = sheet(slice(0, i0 + 1), np.concatenate([XC, XT[1:]])); Pt, Pb = skin(y, x, t, b)
    if w == 'l': close(Pt[0], Pb[0], uv('wt', y[0], x[0]), 'wt', -side * LEFT)
    k = np.argmin(abs(x[-1] - AIL[2])); close(Pt[-1, k:], Pb[-1, k:], uv('wt', y[-1], x[-1, k:]), 'wt', side * LEFT)
    y, x, t, b = sheet(slice(i0, i1 + 1), front); Pt, Pb = skin(y, x, t, b); close(Pt[:, -1], Pb[:, -1], uv('wt', y, x[:, -1]), 'wt', -AIR, .4)
    y, x, t, b = sheet(slice(i1, n), np.concatenate([XC, XT[1:]])); Pt, Pb = skin(y, x, t, b, full=True)
    k = np.argmin(abs(x[0] - AIL[2])); close(Pt[0, k:], Pb[0, k:], uv('wt', y[0], x[0, k:]), 'wt', -side * LEFT)
    y, x, t, b = sheet(slice(i0, i1 + 1), aft, droop=.052 if side > 0 else .040)
    y = y.copy(); y[0] += .012; y[-1] -= .012
    Pt, Pb = skin(y, x, t, b); close(Pt[:, 0], Pb[:, 0], uv('wt', y, x[:, 0]), 'wt', AIR, .45)
    for e, s_ in ((0, -1), (-1, 1)): close(Pt[e], Pb[e], uv('wt', y[e], x[e]), 'wt', s_ * side * LEFT)


def wz(w, y, x, top):
    t, b = foil(np.array(x / CH)); return (float(t) if top else float(b)) * CH


def on_wing(w, side, y, x, top, up=0.): return wpt(w, side, np.array(y), np.array(x), np.array(wz(w, y, x, top) + (up if top else -up)))


# ------------------------------------------------------------------------------------------------ wires, struts
def wire(p0, p1, r=.0036, tb=.26, twin=0., reg='st', col=.75):
    if LOD: return
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = unit(p1 - p0); L = np.linalg.norm(p1 - p0)
    s = unit(np.cross(t, LEFT)) if abs(t @ LEFT) < .95 else UPB
    for o in ((-twin, twin) if twin else (0,)):
        a, b = p0 + s * o, p1 + s * o
        tube(B, np.array([a, b]), CIRC(3, R.uniform(0, 2)), r, s, reg, HARD, col)
        if tb and L > .8:                                                      # turnbuckle: a brass barrel between two eyes
            q = a + t * (tb + (.03 if o > 0 else 0)); tube(B, np.array([q, q + t * .035, q + t * .085, q + t * .12]), CIRC(3), np.array([.0045, .0125, .0125, .0045]), s, 'br', HARD, .8)
    for q, k in ((p0, 1), (p1, -1)):                                           # eye plate
        a, b, u = q - t * k * .012, q + t * k * .05, uv('st', [.02, .06, .06, .02], [.02, .02, .09, .09])
        V = np.array([a - s * (.015 + twin), a + s * (.015 + twin), b + s * (.008 + twin), b - s * (.008 + twin)]); n = np.cross(t, s) * .0035
        add(B, V, [np.array([[0, 1, 2, 3]])], u, HARD, .85)


def strut(p0, p1, chord=.082, thick=.034, reg='s1', col=1., fit=.055, bow=.004, n=5, foot=None, ends=.62):
    """A streamlined strut that thins to both ends, a steel socket on each end, and with foot=(up at p0, up at p1) a bolted foot plate."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    if LOD:
        tube(B, np.array([p0, p1]), RECT, np.array([[chord * .8, thick]] * 2), -AIR, reg, HARD, col); return
    k = np.linspace(0, 1, n)
    P = p0 + (p1 - p0) * k[:, None] + LEFT * bow * np.sin(np.pi * k)[:, None] * R.choice([-1, 1])
    s = ends + (1 - ends) * np.sin(np.pi * np.clip(k, 0, 1)) ** .7
    tube(B, P, FOIL, np.stack([chord * s, thick * (.75 + .25 * s)], 1), -AIR, reg, HARD, col)
    t = unit(p1 - p0)
    for i, (q, d) in enumerate(((p0, t), (p1, -t))):                           # steel socket and its foot
        if fit: tube(B, np.array([q - d * .004, q + d * fit * .8, q + d * fit]), FOIL, np.array([[chord * ends * 1.22, thick * 1.22]] * 2 + [[chord * ends * 1.12, thick * 1.1]]), -AIR, 'st', HARD, .62, caps=(0, 1))
        if foot: u = foot[i]; f = unit(AIR - (AIR @ u) * u); box(B, q + u * .003, np.stack([f, np.cross(u, f), u]), (.165, .105, .009), 'st', HARD, .55)


STRY = (STRUT,)


def bind(a, b, z, w=.022, c=.105, t=.048):
    if not LOD: tube(B, np.array([a + (b - a) * z, a + (b - a) * (z + w)]), FOIL, np.array([[c, t]] * 2), -AIR, 'bk', HARD, .55)


def rigging():
    y = STRUT
    for side in (1, -1):
        lean = -UPB, UPB
        P = {(w, x): on_wing(w, side, y, x, w == 'l') for w in 'lu' for x in SPARS}
        for x in SPARS:
            a, b = P['l', x], P['u', x]
            strut(a - UPB * .003, b + UPB * .003, .112, .042, 's1', fit=.095, n=7, foot=(UPB, -UPB))
            for z in (.32, .66): bind(a, b, z)                                  # cord bindings against splitting
        cab = {}
        for x, d in zip(SPARS, (1.17, 1.98)):                                  # cabane of grey steel tube, splayed outwards
            lo, hi = W(d, side * .392, .20), on_wing('u', side, .50, x, False, -.003)
            strut(lo, hi, .062, .034, 'sp', fit=.05, n=3, ends=.85, foot=(LEFT * side, -UPB)); cab[x] = (lo, hi)
        nose = W(.70, side * .40, -.30)
        for x, d in zip(SPARS, (1.30, 2.08)):
            root = W(d, side * .425, -.40)
            up, lo = P['u', x] - UPB * .02 - LEFT * side * .05, P['l', x] + UPB * .02 - LEFT * side * .05
            wire(root, up, twin=.022, tb=.34, r=.0044)                                  # flying wires, doubled
            wire(lo, cab[x][1] - UPB * .025 + LEFT * side * .03, tb=.30, r=.0044)       # landing wire
            out = on_wing('u', side, y + 1.05, x, True, .012); king = on_wing('u', side, y, x, True, .19)
            if x == SPARS[1]: king = None
        a, b, c, d = P['l', SPARS[0]] + UPB * .05, P['l', SPARS[1]] + UPB * .05, P['u', SPARS[0]] - UPB * .05, P['u', SPARS[1]] - UPB * .05
        wire(a, d, tb=.22, r=.0030); wire(b, c, tb=.22, r=.0030)                # incidence bracing between the two of a pair
        if not LOD: q = (a + b + c + d) / 4; tube(B, np.array([q - LEFT * .014, q + LEFT * .014]), CIRC(5), .012, AIR, 'ru', HARD, .8, caps=(1, 1))      # where they cross: a fibre disc
        wire(nose, P['l', SPARS[0]] + UPB * .015 - LEFT * side * .08, tb=.35)   # drag wire from the engine bearer
        wire(cab[SPARS[0]][0], cab[SPARS[1]][1], r=.0030, tb=.12); wire(cab[SPARS[1]][0], cab[SPARS[0]][1], r=.0030, tb=.12)
        for x in SPARS: wire(cab[x][0], cab[x][1] * [1, -1, 1], r=.0030, tb=.16)       # crossed from side to side
        # aileron horns, the wire that joins the two ailerons, and the pull wire down the strut
        y1 = 3.86
        H = {}
        for w in 'ul':
            for top in (True, False):
                x = AIL[2] + .05
                base = on_wing(w, side, y1, x, top, 0.); tip = base + UPB * (.135 if top else -.135) + AIR * .045
                H[w, top] = tip
                if LOD: continue
                f = base - AIR * .13
                V = np.array([base + AIR * .02, f, tip - AIR * .012, tip + AIR * .012]); n = LEFT * .004
                for s_ in (1, -1): add(B, V + n * s_, [np.array([[0, 1, 2, 3]])[:, ::(1 if (np.cross(V[1] - V[0], V[2] - V[0]) @ LEFT) * s_ > 0 else -1)]], uv('st', np.array([.02, .15, .14, .11]), np.array([.02, .02, .15, .15])), HARD, .7)
        wire(H['l', True], H['u', False], r=.0030, tb=.4)
        pull = on_wing('l', side, y, SPARS[1] - .12, False, .02)
        wire(H['l', False], pull, r=.0028, tb=0); wire(pull, W(2.02, side * .40, -.41), r=.0028, tb=0)
        wire(H['u', True], on_wing('u', side, y, SPARS[1] - .35, True, .02), r=.0028, tb=0)
        if not LOD:
            for x in SPARS:                                                    # stub spars and pins between the body and the wing root
                a = on_wing('l', side, .47, x, True, -.045); box(B, a + LEFT * side * -.035, np.stack([AIR, LEFT, UPB]), (.05, .10, .055), 's2', HARD, .55); box(B, a + LEFT * side * -.03 + UPB * .035, np.stack([AIR, LEFT, UPB]), (.085, .075, .010), 'st', HARD, .8)
            P_ = np.array([on_wing('l', side, 3.9, .42 + .57 * (1 - math.cos(q)) / 2, False, -.01 + .22 * max(math.sin(q + .1), 0)) for q in np.linspace(0, np.pi, 9)])
            tube(B, P_, CIRC(5), .011, LEFT, 's2', HARD, .8)                    # cane hoop under the lower tip
            for x0, w in ((.30, 'u'), (.30, 'l')):                              # pulleys where the aileron cable turns
                q = on_wing(w, side, y, SPARS[1] - (.35 if w == 'u' else .12), w == 'u', .02); lathe(B, q, LEFT, [(-.008, .006), (-.008, .028), (0, .022), (.008, .028), (.008, .006)], 8, 'br', HARD, .8)
    if not LOD:                                                                           # pitot on the left strut
        a, b = on_wing('l', 1, y, SPARS[0], True), on_wing('u', 1, y, SPARS[0], False)
        q = a + (b - a) * .56 + AIR * .045 + LEFT * .03
        for o in (0, .022): tube(B, np.array([q - UPB * o - AIR * .05, q - UPB * o + AIR * (.20 - o)]), CIRC(5), .006, UPB, 'br', HARD, .8, caps=(0, 1))
        box(B, q - UPB * .01 - LEFT * .015, np.stack([AIR, LEFT, UPB]), (.04, .05, .05), 'st', HARD)


# ------------------------------------------------------------------------------------------------ body
prof = lambda d: [np.interp(d, KD, k) for k in (KW, KT, KB, KC)]
PITS = ((2.10, .37, .262), (3.30, .385, .270))                                   # cockpit openings: centre, half length, half width


def openw(d):
    o = np.zeros_like(np.asarray(d, float))
    for c, a, b in PITS: o = np.maximum(o, b * np.clip(1 - np.abs((d - c) / a) ** 2.6, 0, 1) ** (1 / 2.2))
    return o


def body():
    D = np.array([.62, .84, 1.17, 2.02, 3.3, 5., 7.15]) if LOD else np.unique(np.round(np.concatenate([[.62, .72, .84, 1.0, 1.17, 1.4, 1.62, 2.02, 2.8, 4.0, 4.5, 5.0, 5.6, 6.3, 6.8, 7.15], *[c + a * np.array([-1, -.97, -.86, -.62, -.3, 0, .3, .62, .86, .97, 1]) for c, a, b in PITS]]), 4))
    w, zt, zb, zc = prof(D)
    rnd = np.clip((1.12 - D) / .50, 0, 1) ** .8                                 # round at the engine, flat-sided from the panels back
    nd, ns, nb = (3, 2, 1) if LOD else (6, 3, 1)
    for side in (1, -1):
        k = np.linspace(0, 1, ns + 1)[None]
        z = zt[:, None] + (zb - zt)[:, None] * k
        y = np.repeat(w[:, None], ns + 1, 1)
        rr = np.hypot(w[:, None], 0) ; zc0 = 0.
        yc = np.sqrt(np.clip(.455 ** 2 - (z - zc0) ** 2, 0, None)); yc[:, -1] = 0
        a0 = np.arcsin(np.clip(zt[:, None] / .455, -1, 1)); an = a0 + (-np.pi / 2 - a0) * k                 # even steps round the circle
        y = y + (.455 * np.cos(an) - y) * rnd[:, None]; z = z + (.455 * np.sin(an) - z) * rnd[:, None]
        if not LOD: y = y + .004 * np.sin(D * 7 + side)[:, None] * np.sin(np.pi * k) * (D > 2.05)[:, None]
        P = W(D[:, None], side * y, z)
        o = lambda C: C - np.stack([C[:, 0], C[:, 1] * 0, np.interp(-C[:, 0], -np.array([7.6, .3])[::1], [1.6, .85])], -1)
        for lo, hi, reg, mat in ((.6, 1.171, 'me', HARD), (1.17, 2.021, 'pl', HARD), (2.02, 9, 'fsL' if side > 0 else 'fsR', BODY)):
            q = (D >= lo) & (D <= hi)
            grid(B, P[q], uv(reg, D[q][:, None], -z[q] if reg != 'me' else -z[q]), mat, 1., out=o)
        # bottom
        kb = np.linspace(1, 0, nb + 1)[None]
        yb, zb_ = y[:, -1:], z[:, -1:]
        Pb = W(D[:, None], side * yb * kb, zb_ + .0 * kb)
        for lo, hi, reg, mat in ((.6, 1.171, 'me', HARD), (1.17, 2.021, 'pl', HARD), (2.02, 9, 'fd', BODY)):
            q = (D >= lo) & (D <= hi)
            grid(B, Pb[q], uv(reg, D[q][:, None], (.30 + kb * .1) * np.ones((q.sum(), 1)) if reg == 'pl' else (yb * kb)[q] + (.05 if reg == 'fd' else .1)), mat, np.array([.62, .55, .45]) if reg != 'fd' else np.stack([np.interp(D[q], [2, 4, 7], [.55, .8, .75])] * (nb + 1), 1), out=lambda C: np.broadcast_to(-UPB, C.shape))
        # deck, cut away at the cockpits
        yo = openw(D) if not LOD else np.where((D > 2) & (D < 3.5), .2, 0)
        full = np.linspace(0, 1, nd + 1)[None]
        A0 = np.arccos(np.clip(yo / w, 0, 1))                                  # angle where the opening starts (pi/2 = crown)
        an = full * A0[:, None]
        pw = 1. + .0 * D[:, None]
        yd, zd = w[:, None] * np.cos(an) ** .92, zt[:, None] + (zc - zt)[:, None] * np.sin(an) ** 1.0
        yd[:, -1] = yo
        yr, zr = .455 * np.cos(np.arcsin(.16 / .455) + an / (np.pi / 2) * (np.pi / 2 - np.arcsin(.16 / .455))), .455 * np.sin(np.arcsin(.16 / .455) + an / (np.pi / 2) * (np.pi / 2 - np.arcsin(.16 / .455)))
        yd, zd = yd + (yr - yd) * rnd[:, None], zd + (zr - zd) * rnd[:, None]
        if not LOD:
            strg = (np.arange(nd + 1) % 2 == 1)[None] * (D > 3.8)[:, None]      # stringers under slack cloth
            zd = zd - strg * .006
        Pd = W(D[:, None], side * yd, zd)
        L = np.concatenate([np.zeros((len(D), 1)), np.cumsum(np.hypot(np.diff(yd, axis=1), np.diff(zd, axis=1)), 1)], 1)
        arc = .52 - L
        for lo, hi, reg, mat in ((.6, 1.55, 'me', HARD), (1.4, 3.75, 'dk', HARD), (3.68, 9, 'fd', BODY)):
            if LOD: lo, hi = {'me': (.6, 1.2), 'dk': (1.1, 3.4), 'fd': (3.2, 9)}[reg]
            q = (D >= lo - 1e-6) & (D <= hi)
            if reg == 'dk':
                u = uv('pl', 1.17 + (D[q][:, None] - 1.4) / 2.36 * .83, .13 - arc[q] * .75); col = np.array([.62, .50, .40])
            elif reg == 'me': u, col = uv('me', D[q][:, None], -.14 - (.52 - arc[q]) * .62 + .0), .97
            else: u, col = uv('fd', D[q][:, None], arc[q]), 1.
            grid(B, Pd[q], u, mat, col, out=o)
        if side > 0: rim = {}
    # sternpost edge is closed by the narrow tail itself; firewall behind the engine
    if not LOD:
        a = np.linspace(0, 2 * np.pi, 21)[:-1]
        ring = W(.625, .45 * np.cos(a), .45 * np.sin(a)); fan(B, ring, uv('me', .85 + .25 * np.cos(a), .25 * np.sin(a)), HARD, .42, nrm=AIR)
        for side in (1, -1):                                                   # joint strips and leather collar at the lower wing root
            P = W(np.array([1.17, 1.17]), side * np.array([.424, .424]), np.array([.2, -.43])); box(B, P.mean(0), np.stack([AIR, LEFT, UPB]), (.035, .006, .64), 'st', HARD, 1.1)
        box(B, W(1.16, 0, .472), np.stack([AIR, LEFT, UPB]), (.03, .30, .006), 'st', HARD, 1.1)


def cockpit(i):
    c, a, b = PITS[i]
    th = np.linspace(0, 2 * np.pi, 25)[:-1]
    ed = c - a * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** (2 / 2.6)
    ey = openw(ed) * np.sign(np.sin(th)); ey = np.where(np.abs(np.cos(th)) > .999, 0, ey)
    w, zt, zb, zc = prof(ed)
    ez = zt + (zc - zt) * np.sin(np.arccos(np.clip(np.abs(ey) / w, 0, 1)))
    P = W(ed, ey, ez + .006)
    ctr = P.mean(0)
    if LOD: return
    # padded leather roll, laced round the rim
    t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); o = unit(np.cross(t, UPB)); o = o * np.sign((o * (P - ctr)).sum(1, keepdims=True))
    rr = .023 * (1 + .05 * np.sin(np.arange(24) * 2.4))
    ph = np.linspace(0, 2 * np.pi, 6)
    V = P[:, None] + rr[:, None, None] * (np.cos(ph)[None, :, None] * o[:, None] + np.sin(ph)[None, :, None] * UPB)
    V = np.concatenate([V, V[:1]])
    # wrap the leather four times round the rim, mirrored so it has no seam
    k = np.abs((np.arange(25) / 24 * 8) % 2 - 1)
    grid(B, V, uv('le', (.02 + .36 * k)[:, None], (.05 + .15 * np.abs(ph / np.pi - 1))[None]), HARD, np.repeat((.88 + .1 * R.random(25))[:, None], 6, 1), out=lambda C: C - P[np.argmin(((C[:, None] - P[None]) ** 2).sum(2), 1)])
    # walls, floor, bulkheads
    d0, d1 = c - a - .02, c + a + .06
    for side in (1, -1):
        D = np.array([d0 - .3, c - .2, c + .2, d1]); w, zt, zb, zc = prof(D)
        zz = np.array([.34, .18, -.1, -.40]); yy = np.stack([w * .84, w - .016, w - .016, w - .016], 1)
        ZZ = np.repeat(zz[None], 4, 0); ZZ[:, 3] = zb + .022
        grid(B, W(D[:, None], side * yy, ZZ), uv('in', D[:, None], -zz[None]), HARD, np.array([[1., .95, .7, .42]] * 4), out=lambda C: np.broadcast_to(-side * LEFT, C.shape))
        L = np.array([d0, c - .22, c, c + .22, d1]); w, zt, zb, zc = prof(L); yo = openw(L)                              # underside of the deck, dark
    fl = W(np.array([[d0 - .3] * 2, [d1, d1]]), np.array([[-.34, .34]] * 2), np.repeat(prof(np.array([d0 - .3, d1]))[2][:, None], 2, 1) + .024); grid(B, fl, uv('s2', np.array([[0, .7]] * 2).T, np.array([[0, .15]] * 2)), HARD, .45, out=lambda C: np.broadcast_to(UPB, C.shape))
    for dd, face, reg in ((d0, -1, 'da'), (d1, 1, 'bk')):
        w, zt, zb, zc = prof(np.array(dd)); an = np.linspace(0, np.pi, 11)
        Y = np.concatenate([[-w * .97, w * .97], w * .97 * np.cos(an)[0:]]); Z = np.concatenate([[-.02 if reg == 'da' else float(zb) + .022] * 2, zt + (zc - zt - .012) * np.sin(an)])
        U = uv('da', Y * -1. if False else -Y, -Z) if reg == 'da' else uv('in', 2.3 + Y * .5, -Z)
        fan(B, W(dd, Y, Z), U, HARD, .95 if reg == 'da' else .5, nrm=AIR * face)
        if reg == 'da': fan(B, W(dd - .01, Y, Z), U, HARD, .3, nrm=AIR)
    # seat: laced-leather bucket on a plywood pan
    sz = -.04 if i else .0; sd = c + .12
    k = np.linspace(-1, 1, 7); v = np.linspace(0, 1, 3)
    sy = np.sin(k * 1.35) * .215; sback = .20 * (1 - np.cos(k * 1.35)) * 1.0
    P = W((sd + .17 - sback * 1.15)[None] + v[:, None] * .05, sy[None] * (1 + .05 * v[:, None]), sz + v[:, None] * (.40 - .16 * np.abs(k[None]) ** 2))
    U = uv('le', (.2 + .18 * k)[None], (.03 + .34 * v)[:, None])
    grid(B, P, U, HARD, .85, out=lambda C: np.broadcast_to(AIR, C.shape)); grid(B, P - AIR * .012, U, HARD, .5, out=lambda C: np.broadcast_to(-AIR, C.shape))
    cu = np.linspace(-1, 1, 5); q = np.linspace(-1, 1, 5); CX, CY = np.meshgrid(cu, q, indexing='ij'); puff = (1 - CX ** 4) * (1 - CY ** 4)
    P = W(sd - .02 + CX * .19, CY * .185, sz + .035 * puff ** .5 + .012); grid(B, P, uv('le', .2 + CX * .18, .2 + CY * .18), HARD, .8 + .15 * puff, out=lambda C: np.broadcast_to(UPB, C.shape))
    box(B, W(sd - .02, 0, sz - .006), np.stack([AIR, LEFT, UPB]), (.40, .39, .03), 's2', HARD, .7)
    # lap belt, one end hanging over the seat, brass buckle
    for side in (1, -1):
        P = np.array([W(sd + .10, side * .205, sz - .02), W(sd + .05, side * .195, sz + .075), W(sd - .03, side * .11, sz + .085), W(sd - .06, side * .01, sz + .062)]) if side > 0 or i == 0 else \
            np.array([W(sd + .10, side * .205, sz - .02), W(sd + .02, side * .20, sz + .09), W(sd - .10, side * .15, sz + .075), W(sd - .20, side * .13, sz - .03), W(sd - .205, side * .125, sz - .17)])
        t = unit(np.gradient(P, axis=0)); s = np.repeat(AIR[None], len(P), 0); s = unit(s - (s * t).sum(1, keepdims=True) * t)
        V = np.stack([P - s * .024, P + s * .024], 1); grid(B, V, uv('we', np.array([[0, .05]] * len(P)), np.linspace(0, .3, len(P))[:, None]), HARD, 1., out=lambda C: np.broadcast_to(UPB + side * LEFT * .4, C.shape))
    box(B, W(sd - .06, .012, sz + .068), np.stack([AIR, LEFT, UPB]), (.062, .05, .008), 'br', HARD)
    # stick with a cord-bound grip, rudder bar with straps, rail down the floor
    s0, s1 = W(c - .10, 0, -.39), W(c - .19 + .0, 0, .16)
    tube(B, np.array([s0, s0 + (s1 - s0) * .5, s1]), CIRC(6), np.array([.017, .014, .012]), LEFT, 'st', HARD, 1.2)
    tube(B, np.array([s1 - unit(s1 - s0) * .13, s1 - unit(s1 - s0) * .06, s1 + unit(s1 - s0) * .015]), CIRC(6), np.array([.017, .021, .018]), LEFT, 'bu', HARD, .8, uvl=(.1, .9), uvr=(0, 1), caps=(0, 1))
    tube(B, np.array([s0 - UPB * .005, s0 + UPB * .05]), CIRC(6), .035, LEFT, 'le', HARD, .6)
    rb = c - a - .30 if i else c - a - .22
    if i == 0: rb = c - .33
    else: rb = c - .36
    tube(B, W(np.array([rb + .015, rb, rb + .015]), np.array([-.26, 0, .26]), -.30), RECT, np.array([[.045, .028]] * 3), AIR, 's2', HARD, 1.1, caps=(1, 1))
    for side in (1, -1): tube(B, W(np.array([rb + .03, rb - .01, rb + .03]), side * np.array([.25, .19, .13]), np.array([-.30, -.235, -.30])), RECT, np.array([[.03, .004]] * 3), AIR, 'le', HARD, .7)


def fit_out():
    if LOD: return
    # throttle and mixture on the right wall of the rear seat, petrol tap
    q = W(3.22, -.335, .10); box(B, q, np.stack([AIR, LEFT, UPB]), (.16, .02, .07), 'br', HARD, .8)
    for o, l in ((.035, .13), (-.03, .11)):
        a = q + AIR * o + LEFT * .012; b = a + UPB * l - AIR * .03 + LEFT * .012
        tube(B, np.array([a, b]), CIRC(4), .005, AIR, 'st', HARD, 1.3); tube(B, np.array([b - UPB * .012, b + UPB * .004, b + UPB * .02]), CIRC(6), np.array([.007, .014, .006]), AIR, 'bk' if o > 0 else 'br', HARD, .7)
    # map in a leather case on the left wall, its corner of paper showing
    q = W(3.36, .352, .02); box(B, q, np.stack([AIR, LEFT, UPB]), (.26, .03, .20), 'le', HARD, .9); box(B, q + UPB * .11 + AIR * .02, np.stack([AIR, LEFT, UPB]), (.20, .008, .05), 'pa', FAB, 1.1)
    for o in (-.07, .07): box(B, q + AIR * o - LEFT * .002, np.stack([AIR, LEFT, UPB]), (.02, .036, .205), 'le', HARD, .6)
    # windscreens: three bent panes in a brass frame
    for c, y, h, rake in ((2.10 - .40, .23, .155, .07), (3.30 - .46, .25, .25, .09)):
        k = np.array([-1, -.52, .52, 1.]); yy = y * k; dd = c + .10 * np.abs(k) ** 2.0
        w_, zt, zb, zc = prof(dd); z0 = zt + (zc - zt) * np.sin(np.arccos(np.clip(np.abs(yy) / w_, 0, 1))) + .004
        lo, hi = W(dd, yy, z0), W(dd + rake, yy * .93, z0 + h * np.array([.62, 1, 1, .62]))
        grid(B, np.stack([lo, hi], 1), np.zeros((4, 2, 2)) + .5, GLASS, 1., out=lambda C: np.broadcast_to(AIR, C.shape))
        rim = np.concatenate([lo, hi[::-1]]); 
        for a, b, r in [(rim[j], rim[(j + 1) % 8], .0065) for j in range(8)] + [(lo[1], hi[1], .005), (lo[2], hi[2], .005)]:
            tube(B, np.array([a, b]), CIRC(4), r, unit(np.cross(b - a, AIR) + 1e-6), 'br', HARD, .72)
        for j in (0, 3): box(B, lo[j] - UPB * .004, np.stack([AIR, LEFT, UPB]), (.06, .03, .008), 'st', HARD)
    # ash cover strips along the longerons and across the plywood deck, a screwed plate over the control pulleys
    def dk(d, y, up):
        w_, zt, zb, zc = prof(d); a = np.arccos(np.clip(np.abs(y) / w_, 0, 1)); z = zt + (zc - zt) * np.sin(a); return W(d, y, z + up)
    for side in (1, -1):
        d = np.array([1.19, 2.1, 2.9, 3.72]); w_ = prof(d)[0]; P = W(d, side * (w_ + .003), prof(d)[1] + .004); tube(B, P, RECT, np.array([[.026, .008]] * 4), UPB, 's2', HARD, .95, uvl=(0, 1), uvr=(.1, .9))
    for d0, reg, hw in ((2.70, 's2', .014), (1.60, 'br', .011)):
        y = np.linspace(-.36, .36, 9); V = np.stack([dk(np.full(9, d0 - hw), y, .005), dk(np.full(9, d0 + hw), y, .005)], 1); grid(B, V, uv(reg, np.linspace(.1, .82 if reg == 's2' else .19, 9)[:, None], np.array([[.03, .06]])), HARD, .8, out=lambda C: np.broadcast_to(UPB, C.shape))
    y = np.linspace(-.10, .10, 4); V = np.stack([dk(np.full(4, q), y, .005) for q in (2.80 - .245, 2.80 - .115)]); grid(B, V, uv('me', .88 + np.linspace(-.128, .128, 4)[None], .22 + np.array([[-.098], [.098]])), HARD, .95, out=lambda C: np.broadcast_to(UPB, C.shape))
    # petrol filler, oil filler, sight glass pipe on the tank deck
    for d, y, r, h in ((1.10, .0, .042, .035), (.80, .14, .028, .03)):
        w_, zt, zb, zc = prof(np.array(d)); z = zt + (zc - zt) * math.sin(math.acos(y / w_))
        lathe(B, W(d, y, z - .006), UPB, [(0, r * 1.35), (.006, r * 1.3), (.008, r * .9), (h * .55, r * .9), (h * .6, r), (h, r * .96), (h + .004, r * .5), (h + .004, .001)], 10, 'br', HARD, .85)
    # rolled blanket strapped behind the pilot, a tool roll beside it
    for (d, y0, y1, r, lift, reg, mat) in ((3.95, -.25, .23, .070, .062, 'bl', FAB), (4.085, -.16, .20, .042, .032, 'le', HARD)):
        k = np.linspace(0, 1, 7); yy = y0 + (y1 - y0) * k; w_, zt, zb, zc = prof(np.full(7, d)); z = zt + (zc - zt) * np.sin(np.arccos(np.clip(np.abs(yy) / w_, 0, 1)))
        pin = 1 - .16 * np.exp(-((k - .25) / .06) ** 2) - .16 * np.exp(-((k - .75) / .06) ** 2)
        P = W(d + .008 * np.sin(k * 7), yy, z + lift); tube(B, P, CIRC(8, .2), r * pin, AIR, reg, mat, 1. if reg == 'bl' else .9, uvl=(.02, .98), uvr=(.02, .55), caps=(1, 1))
        for j in (.25, .75):
            yj = y0 + (y1 - y0) * j; zj = np.interp(yj, yy, z) + lift; an = np.linspace(-.55, np.pi + .55, 9); rs = r * .95 + .004
            C_ = W(d - rs * np.cos(an), yj, zj + rs * np.sin(an) * 1.0); C_[[0, -1]] -= UPB * .02
            V = np.stack([C_ - LEFT * .014, C_ + LEFT * .014], 1); grid(B, V, uv('le', np.array([[.1, .13]] * 9), np.linspace(.02, .38, 9)[:, None]), HARD, .55, out=lambda C: C - W(d, yj, zj))
            box(B, C_[3] + unit(C_[3] - W(d, yj, zj)) * .003, np.stack([LEFT, unit(C_[4] - C_[3]), unit(C_[3] - W(d, yj, zj))]), (.036, .026, .006), 'br', HARD, .8)
    # ply walkway battens at both wing roots, a step under the left side
    for side in (1, -1):
        for x in (.62, .78, .94, 1.10): 
            p = on_wing('l', side, .68, x, True, .004); q = on_wing('l', side, .68, x + .02, True, .004); f = unit(p - q); box(B, p, np.stack([f, LEFT, np.cross(f, LEFT)]), (.022, .34, .010), 's2', HARD, .9)
    P = np.array([W(2.72, .37, -.40), W(2.72, .42, -.60), W(2.72, .45, -.63), W(2.72, .56, -.63)]); tube(B, P, CIRC(5), .011, AIR, 'st', HARD, 1.1, caps=(0, 1))
    P = np.array([W(2.80, .37, -.40), W(2.745, .42, -.60)]); tube(B, P, CIRC(4), .008, AIR, 'st', HARD, 1.1)
    # exposed control cables along the tail
    for side in (1, -1):
        for d, h, e in ((5.62, -.02, ELEV[side, True]), (5.85, .10, ELEV[side, False]), (5.74, .035, RUD[side])):
            w_ = np.interp(d, KD, KW); wire(W(d, side * (w_ + .004), h), e, r=.0030, tb=.5)


# ------------------------------------------------------------------------------------------------ tail
ELEV, RUD = {}, {}


def tailplane():
    t0 = .020
    hz = lambda d: .125 + (d - 6.05) * -.012
    ys = np.array([.0, .7, 1.25, 1.52]) if LOD else np.array([.0, .12, .235, .35, .465, .58, .695, .81, .925, 1.10, 1.28, 1.42, 1.495, 1.52])
    md = (np.arange(len(ys)) % 2 == 0) & (ys < 1.3)
    ys = ys * 1.22
    e = np.clip((ys - 1.17) / .684, 0, 1); f = 1 - np.sqrt(np.clip(1 - e ** 2.2, 0, 1))
    le, te = 6.00 + .05 * ys + .38 * f, 7.27 - .30 * f
    for side in (1, -1):
        for part in ('fix', 'elev'):
            k = np.array([0, .035, .22, 1.]) if part == 'fix' else np.array([0, .55, 1.])
            if LOD: k = np.array([0, .1, 1.]) if part == 'fix' else np.array([0, 1.])
            a, b = (le, np.full(len(ys), 6.760)) if part == 'fix' else (np.full(len(ys), 6.782), te)
            y_ = ys.copy()
            if part == 'elev': y_[0] = .06
            b = np.maximum(b - (md * .010 if part == 'elev' and not LOD else 0), a + .004)
            d = a[:, None] + (b - a)[:, None] * k[None]
            g = np.clip((d - le[:, None]) / .1, 0, 1) ** .5 * np.clip((te[:, None] + .02 - d) / .35, .1, 1) * np.clip((1.90 - ys) / .25, .2, 1)[:, None]
            th = t0 * g - (md[:, None] * .003 if not LOD else 0) * np.sin(np.pi * k)[None]
            drp = .06 * (d - 6.78) if part == 'elev' else 0.
            T_, B_ = [W(d, side * y_[:, None], hz(d) - drp + s * th) for s in (1, -1)]
            u = uv('tp', ys[:, None], d)
            grid(B, T_, u, BODY, 1.03, out=lambda C: np.broadcast_to(UPB, C.shape)); grid(B, B_, u, BODY, .93, out=lambda C: np.broadcast_to(-UPB, C.shape))
            if not LOD:
                e_ = -1 if part == 'fix' else 0
                grid(B, np.stack([T_[:, e_], B_[:, e_]], 1), np.stack([u[:, e_], u[:, e_] - [0, .008]], 1), BODY, .4, out=lambda C: np.broadcast_to(-AIR if part == 'fix' else AIR, C.shape))
        # horns
        for top in (True, False):
            y, s_ = .32, 1 if top else -1; base = W(6.80, side * y, hz(6.8) + s_ * .012); tip = base + UPB * s_ * .14 + AIR * .03; ELEV[side, top] = tip
            if not LOD:
                V = np.array([base + AIR * .015, base - AIR * .12, tip - AIR * .012, tip + AIR * .010])
                for q in (1, -1): add(B, V + LEFT * .004 * q, [np.array([[0, 1, 2, 3]])[:, ::(1 if (np.cross(V[1] - V[0], V[2] - V[0]) @ LEFT) * q > 0 else -1)]], uv('st', np.array([.02, .15, .14, .11]), np.array([.02, .02, .15, .15])), HARD)
        # struts below, wires above
        for d, y, z, q in ((6.36, 1.22, .60, 6.80), (6.70, 1.22, .72, 6.95)): wire(W(d, side * y, hz(d) + .02), W(q, side * .03, z), r=.0030, tb=.2)
        wire(W(6.70, side * 1.22, hz(6.7) - .02), W(6.85, side * .05, -.27), r=.0030, tb=.2)
        strut(W(6.38, side * .12, -.29), W(6.44, side * 1.12, hz(6.44) - .018), .042, .022, 's2', fit=.035, n=3)
    # fin and a rounded rudder
    def slab(D0, D1, Z, col=1., thick=.016, mdz=None, gap=(False, False)):
        k = np.linspace(0, 1, 3 if LOD else 4)
        d = D0[:, None] + (D1 - D0)[:, None] * k; e = np.clip(np.minimum(np.linspace(0, 1, len(Z)), np.linspace(1, 0, len(Z))) * 6, .15, 1)
        th = thick * np.clip(1.15 - np.abs(k * 2 - 1) ** 2.2, .2, 1)[None] * e[:, None]
        for s_ in (1, -1): grid(B, W(d, s_ * th, Z[:, None]), uv('rfL' if s_ > 0 else 'rfR', d, -np.repeat(Z[:, None], len(k), 1)), BODY, col, out=lambda C: np.broadcast_to(s_ * LEFT, C.shape))
    Z = np.array([.09, .33, .56, .74]) if LOD else np.array([.09, .20, .32, .44, .56, .67, .74, .775])
    q = (Z - .09) / .685; slab(6.26 + .80 * q ** 1.25, np.full(len(Z), 7.165), Z)
    Z = np.linspace(-.33, 1.03, 5) if LOD else np.array([-.33, -.31, -.25, -.13, .02, .18, .35, .52, .68, .82, .93, 1.0, 1.03])
    q = (Z - .35) / .685; r_ = np.sqrt(np.clip(1 - np.abs(q) ** 2.5, 0, 1))
    fr = np.full(len(Z), 7.19)
    slab(np.minimum(fr, 7.19 + .50 * r_), 7.20 + .52 * r_, Z, .97)
    for side in (1, -1):
        RUD[side] = W(7.20, side * .15, .02)
        if not LOD: tube(B, np.array([W(7.215, side * .012, .02), W(7.20, side * .16, .02)]), RECT, np.array([[.05, .008], [.022, .006]]), AIR, 'st', HARD, caps=(0, 1))
    if not LOD:
        for z in (-.12, .28, .66): box(B, W(7.178, 0, z), np.stack([AIR, LEFT, UPB]), (.05, .040, .035), 'st', HARD, .9)
        tube(B, np.array([W(7.165, 0, -.27), W(7.165, 0, .775)]), CIRC(5), .012, AIR, 'st', HARD, .8)
    # skid: an ash leg on a pivot, pulled up by bungee, iron shoe on the ground
    lo, hi = np.array([.30, 0, .030]), W(6.62, 0, -.318); m = lo + (hi - lo) * .52
    P = np.array([hi, m, lo + [.05, 0, .012], lo + [-.10, 0, .02]])
    if LOD: tube(B, np.array([hi, lo]), RECT, np.array([[.05, .04]] * 2), LEFT, 's2', HARD); return
    tube(B, P, RECT, np.array([[.050, .036], [.050, .038], [.055, .030], [.06, .016]]), LEFT, 's2', HARD, .9, caps=(0, 1))
    tube(B, np.array([lo + [.10, 0, .008], lo + [.03, 0, -.018], lo + [-.10, 0, -.004]]), RECT, np.array([[.062, .008]] * 3), LEFT, 'st', HARD, 1.2, caps=(1, 1))
    for side in (1, -1): tube(B, np.array([m + [0, side * .012, .01], W(6.95, side * .045, -.245)]), CIRC(5), .010, AIR, 'st', HARD, 1.)
    k = np.linspace(0, 1, 9)
    for o in (-.022, 0., .022): lathe(B, m + unit(hi - lo) * (o * 1.15 + .012), unit(hi - lo), [(-.011, .031), (.0, .042), (.011, .031)], 6, 'bu', HARD, .85, uvx=(0, 1), uvy=(.3, .5))


# ------------------------------------------------------------------------------------------------ engine, cowl, propeller
def engine():
    ED = .255                                                                  # the cylinders stand in the mouth of the cowl, so they show from the side too
    c = W(ED, 0, 0)
    e = lambda a: np.cos(a) * UPB + np.sin(a) * LEFT
    n9 = 9
    if LOD:
        fan(B, W(.25, .37 * np.cos(np.arange(9) * .698), .37 * np.sin(np.arange(9) * .698)), uv('cy', .18 + .1 * np.cos(np.arange(9) * .698), .15 + .08 * np.sin(np.arange(9) * .698)), HARD, .45, nrm=AIR); return
    lathe(B, c, AIR, [(-.10, .02), (-.10, .128), (.050, .128), (.060, .122), (.064, .108), (.072, .100), (.092, .070), (.140, .058), (.145, .040), (.182, .036)], 20, 'ca', HARD, .8, uvy=(0, 1))
    for j in range(18): a = j / 18 * 2 * np.pi; p = c + AIR * .060 + e(a) * .114; tube(B, np.array([p, p + AIR * .012]), CIRC(5), .0065, UPB, 'st', HARD, 1.2, caps=(0, 1))    # studs of the nose plate
    fins = np.arange(.172, .336, .0163)
    p = [(.122, .060), (.134, .060), (.136, .050), (.166, .049)]; col = [.6, .8, .7, .6]
    for j, q in enumerate(fins):                                               # turned steel cooling fins, longest where the head is hottest
        rr = .062 + .006 * min(1, j / 6); p += [(q, .049), (q + .0045, rr), (q + .0075, rr)]; col += [.20, 1., 1.]
    p += [(.343, .049), (.350, .050), (.362, .044), (.366, .030), (.367, .001)]; col += [.25, .7, .75, .7, .7]
    for j in range(n9):
        a = j / n9 * 2 * np.pi + .12; r = e(a); s = np.cross(AIR, r); tone = R.uniform(.82, 1.05)
        lathe(B, c, r, p, 12, 'cy', HARD, np.clip(np.array(col) * tone, 0, 1), up=AIR, uvx=(0, 1), uvy=(0, 1))
        head = c + r * .366
        tube(B, np.array([c + AIR * .060 + r * .115 + s * .022, head + AIR * .058 + s * .018]), CIRC(5), .0062, AIR, 'ca', HARD, 1.15)                # push rod in front of each cylinder
        tube(B, np.array([c + AIR * .060 + r * .115 + s * .022, c + AIR * .062 + r * .160 + s * .021]), CIRC(6), .012, AIR, 'br', HARD, .9)
        box(B, head + AIR * .022 + r * .026 + s * .012, np.stack([AIR, r, s]), (.090, .012, .016), 'st', HARD, 1.3)                                   # rocker
        box(B, head + AIR * .010 + r * .010 + s * .012, np.stack([AIR, r, s]), (.018, .034, .030), 'st', HARD, .9)
        tube(B, np.array([head - AIR * .020 + s * .008, head - AIR * .020 + r * .036 + s * .008]), CIRC(6), .015, AIR, 'st', HARD, 1.1, caps=(0, 1))  # valve spring
        q = np.linspace(0, 1, 5)[:, None]; P = (c + AIR * .035 + r * .118 - s * .046) * (1 - q) + (head + AIR * .030 - r * .012 - s * .036) * q + AIR * .028 * np.sin(q * np.pi) - s * .012 * np.sin(q * np.pi)
        tube(B, P, CIRC(7), .0145, AIR, 'cu', HARD, 1.)                                                                                                # copper intake pipe
        for u in (.06, .94): i_ = P[0] + (P[-1] - P[0]) * u; tube(B, np.array([i_ - r * .006, i_ + r * .006]) + AIR * .028 * math.sin(u * math.pi), CIRC(7), .020, AIR, 'br', HARD, .9)
        box(B, c + r * .318 + AIR * .070 - s * .002, np.stack([AIR, r, s]), (.034, .014, .014), 'ru', HARD, 1.6)                                       # plug and its bare brass wire
        tube(B, np.array([c + r * .318 + AIR * .086 - s * .002, c + r * .22 + AIR * .078 + s * .004, c + AIR * .066 + r * .125 + s * .004]), CIRC(3), .0022, AIR, 'br', HARD, 1.)


def cowl():
    n = 12 if LOD else 48
    half = math.radians(141)                                                    # open at the bottom, where the oil goes
    th = np.linspace(-half, half, n + 1)
    pr = np.array([(.045, .424), (.016, .428), (.0, .441), (.004, .457), (.018, .468), (.055, .475), (.11, .476), (.17, .476), (.24, .475), (.31, .473), (.36, .470), (.40, .467)]) if not LOD else np.array([(.02, .43), (.0, .45), (.05, .474), (.40, .467)])
    # the lip stands .215 behind the propeller, just ahead of the cylinders
    rr, dd = pr[:, 1][:, None] * np.ones(n + 1), pr[:, 0][:, None] + .215 - .0 * th
    y0 = np.clip((np.abs(th) - math.radians(112)) / math.radians(29), 0, 1)
    dd = dd + (.110 * y0 ** 1.6)[None] * np.clip(1.15 - pr[:, 0] / .35, 0, 1)[:, None]     # lower corners swept back
    if not LOD:
        x_ = pr[:, 0][:, None]
        dn = .0030 * np.sin(th * 5 + 1)[None] * np.cos(x_ * 14) + .0022 * np.sin(th * 11 + 2)[None]
        g = np.random.default_rng(11)
        for a, x, q, amt in ((.6, .22, .10, .011), (-1.1, .15, .08, .010), (1.75, .28, .10, .011), (-1.9, .10, .08, .011), *[(g.uniform(-2.3, 2.3), g.uniform(.03, .36), g.uniform(.035, .06), g.uniform(.004, .008)) for _ in range(16)]): dn = dn - amt * np.exp(-(((th - a) * .47)[None] ** 2 + (x_ - x) ** 2) / q ** 2)
        rr = rr + dn; dd = dd + (.004 * np.sin(th * 7 + .5) + .003 * np.sin(th * 15))[None] * np.clip(1 - x_ / .06, 0, 1)
    P = W(dd, rr * np.sin(th)[None], rr * np.cos(th)[None])
    U = uv('cw', (th[None] / half * .5 + .5) * 2.9, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))])[:, None])
    ctr = lambda C: C - (HUB + ((C - HUB) @ AIR)[:, None] * AIR) * 1.
    grid(B, P[2:] if not LOD else P, U[2:] if not LOD else U, BODY, 1., out=ctr)
    if LOD: return
    grid(B, P[:3], U[:3], BODY, .6, out=lambda C: -ctr(C))
    k = [2, 6, 11]; Pi = W(dd[k], (rr[k] - .010) * np.sin(th), (rr[k] - .010) * np.cos(th)); grid(B, Pi, U[k], BODY, .25, out=lambda C: -ctr(C))
    for s_, i in ((-1, 0), (1, -1)): tube(B, P[2:, i], CIRC(5), .008, AIR, 'ca', HARD, .8)          # wired edges
    # retaining cable round the back with its tension screw, a leather-lined strap with a buckle in front of it
    a = th[::2]; tube(B, W(.612, .476 * np.sin(a), .476 * np.cos(a)), CIRC(4), .0050, AIR, 'st', HARD, 1.0); box(B, W(.612, .476 * math.sin(1.35), .476 * math.cos(1.35)) + LEFT * .004, np.stack([UPB, LEFT, AIR]), (.10, .016, .018), 'br', HARD, .8)
    a = np.linspace(-half, half, 41); rs = np.interp(.545 - .215, pr[4:, 0], pr[4:, 1]) + .002; V = np.stack([W(.545 + o, (rs + .002) * np.sin(a), (rs + .002) * np.cos(a)) for o in (-.011, .011)], 1)
    grid(B, V, uv('st', np.array([[.02, .05]]), (.02 + .26 * np.abs(np.arange(41) / 40 * 6 % 2 - 1))[:, None]), HARD, .75, out=ctr)
    for a in (-1.25, 1.1): q = unit(math.sin(a) * LEFT + math.cos(a) * UPB); box(B, W(.545, 0, 0) + q * (rs + .008), np.stack([np.cross(q, AIR), AIR, q]), (.055, .034, .012), 'br', HARD, .85)


def propeller():
    """Built about the hub in the airframe's axes; the node hangs in a tilted parent, so it turns true about its own x."""
    node = 'prop'
    park = math.radians(38)
    r = np.array([.05, .4, .8, 1.25]) if LOD else np.array([.0, .08, .16, .26, .40, .58, .78, .98, 1.12, 1.20, 1.235, 1.25])
    ch, an, th, sw = blade(r)
    k = np.array([-1., 0, 1]) if LOD else np.array([-1., -.55, .1, .75, 1.])
    for b in (0, 1):
        up = np.array([0, math.sin(park + b * math.pi), math.cos(park + b * math.pi)]); s = np.cross(up, [1., 0, 0])
        def pt(face):
            q = k[None] * ch[:, None] / 2; edge = np.sqrt(np.clip(1 - np.abs(k) ** 2.4, 0, 1))[None]
            t = (th[:, None] * (.72 * edge + .04) if face else -th[:, None] * (.24 * edge + .04))
            if not LOD and face: q = q + (.0025 * np.sin(r * 40 + b))[:, None] * (k[None] > .9)
            ca, sa = np.cos(an)[:, None], np.sin(an)[:, None]
            x = q * sa + t * ca; y = q * ca - t * sa + sw[:, None]
            return x[..., None] * np.array([1., 0, 0]) + y[..., None] * s + r[:, None, None] * up, q
        for face in (True, False):
            P, q = pt(face); vv = np.array([0, .7])[0] + r[:, None] * np.ones((1, len(k)))
            grid(node if not LOD else B, P if not LOD else W(-P[..., 0], P[..., 1], P[..., 2]), uv('pf', vv + (0 if b == 0 else .015), np.clip(q * (1 if face else .8), -.148, .148)), HARD, 1. if face else .8, out=lambda C: np.broadcast_to((np.array([1., 0, 0]) if not LOD else AIR) * (1 if face else -1), C.shape))
    if LOD: return
    X = np.array([1., 0, 0]); Zp = np.array([0, 0, 1.])
    lathe(node, X * 0, X, [(-.066, .02), (-.066, .083), (.066, .083), (.066, .02)], 16, 'pf', HARD, .8, uvx=(.0, .16), uvy=(.2, .8))        # wooden boss
    lathe(node, X * .066, X, [(0, .080), (.007, .079), (.008, .040), (.030, .037), (.034, .030), (.040, .029), (.052, .020), (.052, .001)], 16, 'st', HARD, 1.25)
    lathe(node, X * -.066, X, [(-.012, .001), (-.012, .080), (.0, .082)], 16, 'st', HARD, 1.1)
    for j in range(8):
        a = j / 8 * 2 * np.pi + park + .2; p = X * .072 + .061 * np.array([0, math.cos(a), math.sin(a)]); tube(node, np.array([p, p + X * .012]), CIRC(6, a), .0095, Zp, 'st', HARD, 1.7, caps=(0, 1)); tube(node, np.array([p + X * .012, p + X * .019]), CIRC(5), .005, Zp, 'br', HARD, 1., caps=(0, 1))


def tiedown():
    """Chocks at the wheels, ropes from the strut feet and the skid to iron pickets. A node by itself: hide it when the machine moves."""
    if LOD: return
    node = 'tiedown'
    X, Y_, Z = np.eye(3)
    G = lambda x, y: np.array([x, y, 0.])
    def rope(P, r=.0095, col=1.): P = np.asarray(P, float); tube(node, P, CIRC(5), r, (0.12, .3, 1), 'we', HARD, col, uvr=(0, 1))
    for w in WHEEL.values():
        for s in (1, -1):
            j = R.normal(0, .012, 2); T = np.array([[.180, 0], [.420, 0], [.420, .045], [.345, .172], [.325, .172]]) * [s, 1] + [w[0] + s * .006, -.004]; y = w[1] + j[0]; hw = .15
            V = np.concatenate([np.stack([T[:, 0], np.full(5, y + q), T[:, 1]], -1) for q in (-hw, hw)]); ctr = V.mean(0)
            for k in range(5):
                f = [k, (k + 1) % 5, (k + 1) % 5 + 5, k + 5]; q = V[f]; L = np.linalg.norm(q[1] - q[0]); n = np.cross(q[1] - q[0], q[2] - q[0]); F = np.array([[0, 1, 2, 3]]); F = F if n @ (q.mean(0) - ctr) > 0 else F[:, ::-1]
                o = R.uniform(0, 1.6); add(node, q, [F], uv('ck', o * .5 + np.array([0, 0, 2 * hw, 2 * hw]), o * .3 + np.array([0, L, L, 0])), FAB, 1.)
            for q, d in ((V[:5], -1), (V[5:], 1)): fan(node, q, uv('ck', .5 + q[:, 0] - w[0], .4 + q[:, 2]), FAB, .8, nrm=Y_ * d)
        s = np.sign(w[1]); y = w[1] + s * .165                                    # the two are tied together outside the wheel
        rope([[w[0] - .345, y - s * .02, .10], [w[0] - .33, y + s * .02, .03], [w[0] - .15, y + s * .05, .010], [w[0] + .05, y + s * .03, .009], [w[0] + .22, y + s * .06, .010], [w[0] + .33, y + s * .02, .035], [w[0] + .345, y - s * .02, .10]])
    pegs = [(on_wing('l', s, STRUT, SPARS[0], False, .02) + LEFT * s * .02, G(5.95, s * 4.05)) for s in (1, -1)] + [(np.array([.52, 0., .185]), G(.42, -.62))]
    for a, g in pegs:
        t = unit(g + Z * .16 - a); g1 = g + Z * .15; m = (a + g1) / 2 - Z * .06
        rope([a + Z * .03, a - Z * .02, a + (m - a) * .5 - Z * .006, m, m + (g1 - m) * .5 - Z * .006, g1])
        k = a + (g1 - a) * .22; rope([k - t * .035, k + t * .035], .021, .9)          # hitch, with the loose end hanging
        u = unit(np.cross(t, X) + .2 * X); rope([k + u * .012, k + u * .04 - Z * .05, k + u * .035 - Z * .17, k + u * .055 - Z * .30], .0085)
        q = np.linspace(0, 2.3 * 2 * np.pi, 15); rope(np.stack([g[0] + (.05 + .008 * q) * np.cos(q) + .10, g[1] + (.05 + .007 * q) * np.sin(q) - .05 * np.sign(g[1]), .012 + .0011 * q], -1))      # the rest lies coiled on the grass
        d = unit(np.array([.10, .22 * np.sign(g[1] + 1e-9), 1.])); tube(node, np.array([g - d * .03, g + d * .22]), CIRC(6), .013, X, 'st', HARD, .8, caps=(0, 1)); lathe(node, g + d * .235, Y_, [(-.007, .016), (-.007, .032), (.007, .032), (.007, .016), (-.007, .016)], 10, 'st', HARD, .8)
        rope([g1 + X * .02, g1 + Y_ * .02 + Z * .006, g1 - X * .02, g1 - Y_ * .02 - Z * .006, g1 + X * .02], .010)


# ------------------------------------------------------------------------------------------------ undercarriage
def gear():
    ax = {s: WHEEL['left' if s > 0 else 'right'] for s in (1, -1)}
    a0 = np.array([6.216237, 0, .3622])
    for s in (1, -1):
        foot = a0 + [0, s * .655, .035]
        for d, reg in ((1.02, 's1'), (2.00, 's1')): strut(W(d, s * .36, -.425), foot + [.03 if d < 1.5 else -.03, 0, .01], .092, .044, reg, fit=.085, col=.95, ends=.78)
        if LOD: continue
        # steel shoe at the foot of the V with a slot for the axle, bungee over and under
        box(B, foot + [0, 0, -.035], np.stack([[1., 0, 0], LEFT, [0, 0, 1.]]), (.135, .030, .135), 'st', HARD, 1.)
        for sx in (-.044, .044):
            lathe(B, foot + [0, -s * .048 if sx < 0 else s * .062, -.035], LEFT, [(-.030, .024), (-.026, .046), (-.010, .050), (-.007, .045), (.007, .050), (.023, .047), (.030, .024)], 9, 'bu', HARD, .8, uvx=(0, 1), uvy=(.1, .7), up=(0, 0, 1))
    if LOD:
        tube(B, np.array([a0 + [0, -.80, 0], a0 + [0, .80, 0]]), RECT, np.array([[.10, .03]] * 2), (1, 0, 0), 's2', HARD); return
    tube(B, np.array([a0 + [0, -.925, 0], a0 + [0, .925, 0]]), CIRC(8), .019, (1, 0, 0), 'st', HARD, 1.2, caps=(1, 1))
    for x in (-.052, .052): tube(B, np.array([a0 + [x, -.64, -.012], a0 + [x, 0, -.008], a0 + [x, .64, -.012]]), CIRC(6), .016, (1, 0, 0), 's2', HARD, .8)
    P = np.array([a0 + [-.012, y, -.0] for y in (-.60, -.2, .2, .60)]); tube(B, P, FOIL, np.array([[.175, .055]] * 4), (-1, 0, 0), 's1', HARD, .75, caps=(1, 1))     # fairing board
    for s in (1, -1):
        for d in (1.02, 2.00): wire(W(d, s * .34, -.43), a0 + [.05 if d < 1.5 else -.05, -s * .63, .05], tb=.25, r=.0036)
        # linch pin and washer outside each wheel
        lathe(B, ax[s] + [0, s * .062, 0], [0, s, 0], [(0, .034), (.006, .034), (.007, .02), (.03, .02), (.032, .001)] if True else 0, 10, 'st', HARD, 1.3)


def wheel(name):
    s = 1 if name == 'left' else -1
    node = f'wheel_{name}'
    n = 14 if LOD else 28
    ax = np.array([0, s, 0.])
    T0 = .037
    if LOD: pr = [(-.03, .29), (-.03, .345), (.0, RW - .001), (.03, .345), (.03, .29)]
    else:
        q = np.linspace(-2.5, 2.5, 7); pr = [(T0 * math.sin(k) * 1.0, RW - .001 - T0 + T0 * math.cos(k) * (1.0)) for k in q]
    c = np.zeros(3) if not LOD else WHEEL[name]
    nd = node if not LOD else B
    lathe(nd, c, ax, pr, n, 'ru', HARD, 1., uvx=(0, 4.96) if False else (0, 1), uvy=(.02, .98))
    # laced linen discs over the spokes
    for f, h in ((1, .058), (-1, .050)):
        rings = [(.312, .016), (.20, .034), (.055, h)] if not LOD else [(.304, .016), (.05, h)]
        th = np.linspace(0, 2 * np.pi, n + 1); V = np.stack([c + f * z * ax + r * (1 + .004 * np.sin(th * 9) * (r < .25))[:, None] * np.stack([np.cos(th), 0 * th, np.sin(th)], -1) for r, z in rings])
        U = np.stack([uv('wc', r * 1.0 * np.cos(th + f), r * np.sin(th + f)) for r, z in rings]); grid(nd, V, U, FAB, np.array([.92, .97, .9])[:len(rings)][:, None] * np.ones((1, n + 1)), out=lambda C: np.broadcast_to(f * ax, C.shape))
        if not LOD:
            lathe(nd, c, ax * f, [(h - .006, .056), (h + .002, .056), (h + .004, .024)], 10, 'st', HARD, 1.)
    if LOD: fan(nd, np.array([c + ax * .058 + .05 * np.array([math.cos(a), 0, math.sin(a)]) for a in np.arange(6) * np.pi / 3]), uv('st', .15 + .1 * np.cos(np.arange(6)), .15 + .1 * np.sin(np.arange(6))), HARD, 1., nrm=ax)


def build():
    for s in (1, -1):
        for w in 'ul': wing(w, s)
    body(); tailplane(); engine(); cowl(); rigging(); gear()
    for i in (0, 1): cockpit(i)
    fit_out(); propeller(); tiedown()
    for n in WHEEL: wheel(n)
    # a few cloth patches doped on by hand, different on each side
    if not LOD:
        for w, side, y, x, a, b, rot in (('l', 1, 2.42, .52, .15, .11, .2), ('u', -1, 1.92, .58, .13, .17, .1), ('u', 1, 1.25, .60, .12, .10, -.15), ('l', -1, 3.6, .60, .10, .14, .05), ('u', -1, 3.75, .4, .16, .12, .1)):
            top = w == 'l' and side > 0
            q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [a / 2, b / 2]; q = q @ np.array([[math.cos(rot), math.sin(rot)], [-math.sin(rot), math.cos(rot)]])
            V = np.stack([on_wing(w, side, y + k[0], x + k[1], top, .003) for k in q]); F = np.array([[0, 1, 2, 3]])
            if (np.cross(V[1] - V[0], V[2] - V[0]) @ UPB > 0) != top: F = F[:, ::-1]
            o = R.uniform(0, .35, 2); add(B, V, [F], uv('pa', .05 + o[0] + q[:, 0] + a / 2, .05 + o[1] + q[:, 1] + b / 2), FAB, R.uniform(.88, 1.06))


# ------------------------------------------------------------------------------------------------ blender: meshes, AO, export
def material(name, f, glass=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']
    m.use_backface_culling = False
    if 'linen' in name: b.inputs['Specular IOR Level'].default_value = .19           # dry cloth, not a mirror to the sky
    if glass:
        b.inputs['Base Color'].default_value = (.80, .82, .74, 1); b.inputs['Roughness'].default_value = .08; b.inputs['Alpha'].default_value = .16; m.surface_render_method = 'BLENDED'; return m
    def im(p, data):
        x = N.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(p); x.image.name = os.path.basename(p)[:-4]
        if data: x.image.colorspace_settings.name = 'Non-Color'
        return x
    vc, mx = N.new('ShaderNodeVertexColor'), N.new('ShaderNodeMix'); vc.layer_name = 'Col'; mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'; mx.inputs[0].default_value = 1
    L.new(im(f[0], False).outputs[0], mx.inputs[6]); L.new(vc.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], b.inputs['Base Color'])
    s = N.new('ShaderNodeSeparateColor'); L.new(im(f[2], True).outputs[0], s.inputs[0]); L.new(s.outputs[1], b.inputs['Roughness']); L.new(s.outputs[2], b.inputs['Metallic'])
    n = N.new('ShaderNodeNormalMap'); L.new(im(f[1], True).outputs[0], n.inputs['Color']); L.new(n.outputs[0], b.inputs['Normal'])
    return m


def to_mesh(name, g, mats, angle=42):
    V, U, C = np.vstack(g.v), np.vstack(g.u), np.vstack(g.c)
    F, M = [], []
    for f, m in zip(g.f, g.m):
        if f.shape[1] == 4:
            # quads collapsed to a point or a line at one side become triangles; empty ones go
            for q, mm in zip(f, m):
                k = [q[0]]
                for i in q[1:]:
                    if np.linalg.norm(V[i] - V[k[-1]]) > 2e-5: k.append(i)
                if len(k) > 1 and np.linalg.norm(V[k[-1]] - V[k[0]]) <= 2e-5: k.pop()
                if len(k) >= 3: F.append(k); M.append(mm)
        else:
            for q, mm in zip(f, m): F.append(list(q)); M.append(mm)
    ok = [np.linalg.norm(np.cross(V[k[1]] - V[k[0]], V[k[2]] - V[k[0]])) + (np.linalg.norm(np.cross(V[k[2]] - V[k[0]], V[k[3]] - V[k[0]])) if len(k) > 3 else 0) > 1e-9 for k in F]
    F, M = [f for f, o in zip(F, ok) if o], [m for m, o in zip(M, ok) if o]
    _, first, inv = np.unique(np.round(V, 5), axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    I = np.concatenate(F); S = np.array([len(f) for f in F])
    me = bpy.data.meshes.new(name); me.vertices.add(len(first)); me.vertices.foreach_set('co', V[first].astype('f').ravel())
    me.loops.add(len(I)); me.loops.foreach_set('vertex_index', inv[I].astype('i')); me.polygons.add(len(S)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(S)[:-1]]).astype('i'))
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', np.array(M, 'i')); me.update(calc_edges=True)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', U[I].astype('f').ravel())
    for nm in ('Col', 'AO'):
        a = me.color_attributes.new(nm, 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.column_stack([C[I] if nm == 'Col' else np.ones((len(I), 3)), np.ones(len(I))]).astype('f').ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(S)); nl = len(me.loops); me.validate(); assert nl == len(me.loops), ('faces dropped', name, nl, len(me.loops))
    me.set_sharp_from_angle(angle=math.radians(angle))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def bake_ao(objs, hide):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.render.threads_mode, sc.render.threads = 'FIXED', 1
    sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = .7
    for o in hide: o.hide_render = True
    for o in objs: o.hide_render = False; o.data.color_attributes.active_color = o.data.color_attributes['AO']; o.data.attributes.active_color_name = 'AO'
    gnd = None
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    for o in objs:
        me = o.data; n = len(me.loops); a, c = np.empty(n * 4, 'f'), np.empty(n * 4, 'f')
        me.color_attributes['AO'].data.foreach_get('color', a); me.color_attributes['Col'].data.foreach_get('color', c)
        a, c = np.clip(a.reshape(-1, 4)[:, 0], 0, 1), c.reshape(-1, 4)
        # average round each vertex and normal side, so big polygons do not show the bake's noise
        k = .30 + .70 * np.clip(a / .92, 0, 1) ** .85
        print('AO', o.name, np.percentile(a, [5, 50, 95]).round(2))
        if 'body' in o.name and not o.name.endswith('_lod'):                     # light falls into the open cockpits; keep them readable
            vi = np.empty(n, 'i'); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co)
            d, y, h = Wi(co.reshape(-1, 3)[vi]); inside = (np.abs(y) < np.interp(d, KD, KW) - .012) & (h > -.41) & (h < np.interp(d, KD, KC) - .01) & (d > 1.62) & (d < 3.80)
            k = np.where(inside, np.maximum(k, .50 + .5 * bt.sst(-.35, .4, h)), k)
        c[:, :3] *= np.stack([k, k ** 1.06, k ** 1.14], 1); np.clip(c, 0, 1., out=c)
        me.color_attributes['Col'].data.foreach_set('color', c.ravel()); me.color_attributes.remove(me.color_attributes['AO']); me.color_attributes.active_color = me.color_attributes['Col']
    for o in hide: o.hide_render = False


PACK = """import { createRequire } from 'module'; const q = createRequire('/tmp/gt/node_modules/x.js');
const { NodeIO } = q('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } = q('@gltf-transform/extensions'), F = q('@gltf-transform/functions'), M = q('meshoptimizer');
await M.MeshoptEncoder.ready; await M.MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': M.MeshoptEncoder, 'meshopt.decoder': M.MeshoptDecoder });
const d = await io.read(process.argv[2]);
await d.transform(F.reorder({ encoder: M.MeshoptEncoder }), F.quantize({ pattern: /^(NORMAL|TEXCOORD_0|COLOR_0)$/, quantizeNormal: 10, quantizeTexcoord: 14, quantizeColor: 8 }));
d.createExtension(KHRMeshQuantization).setRequired(true); d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(process.argv[3], d);"""


def pack(src, dst):
    G = '/tmp/gt/node_modules/.bin/gltf-transform'; a, b = f'{OUT}/_a.glb', f'{OUT}/_b.glb'
    for c in ([G, 'webp', src, a, '--slots', '{baseColor*,occlusion*,metallic*}', '--quality', '90'], [G, 'webp', a, b, '--slots', 'normalTexture', '--quality', '94']): subprocess.run(c, check=True, stdout=subprocess.DEVNULL)
    open(f'{OUT}/pack.mjs', 'w').write(PACK); subprocess.run(['node', f'{OUT}/pack.mjs', b, dst], check=True); os.remove(a); os.remove(b)


def old_extras():
    b = open('/tmp/cur/bp.glb' if os.path.exists('/tmp/cur/bp.glb') else '/tmp/cur/era6_biplane.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
    return {x['name']: x['extras'] for x in json.loads(b[20:20 + n])['nodes'] if x.get('extras') and x.get('name')}


def main():
    global LOD
    bpy.ops.wm.read_factory_settings(use_empty=True)
    files = [[f'{OUT}/tex/{a}_{k}.png' for k in ('col', 'nor', 'orm')] for a in ('fabric', 'hard', 'body')]
    if '--tex' in A or not os.path.exists(files[2][2]): os.makedirs(f'{OUT}/tex', exist_ok=True); bt.paint(f'{OUT}/tex')
    build(); LOD = True; build(); LOD = False
    mats = [material('doped_linen', files[0]), material('metal_wood_leather', files[1]), material('linen_body', files[2]), material('windscreen_glass', None, True)]
    ob = {n: to_mesh(n, g, mats) for n, g in GEO.items()}
    for n, o in ob.items(): print('TRIS', n, sum(len(p.vertices) - 2 for p in o.data.polygons))
    print('NEAR', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in ob.items() if not n.endswith('_lod')))
    sc = bpy.context.scene; ex = {}
    try: ex = old_extras()
    except Exception as e: print('NO_EXTRAS', e)
    mt = bpy.data.objects.new('prop_mount', None); sc.collection.objects.link(mt); mt.location = HUB; mt.rotation_euler = (0, -TILT, 0)
    ob['prop'].parent = mt
    for n in WHEEL: ob[f'wheel_{n}'].location = WHEEL[n]
    bpy.context.view_layer.update()
    near = [o for n, o in ob.items() if not n.endswith('_lod')]; far = [ob['body_lod']]
    tie = [ob['tiedown']]; near = [o for o in near if o not in tie]                 # it can be hidden, so nothing else may carry its shade
    bake_ao(near, far + tie); bake_ao(far, near + tie); bake_ao(tie, far)
    root = bpy.data.objects.new(ID, None); sc.collection.objects.link(root)
    for k, v in ex.get(ID, {}).items(): root[k] = v
    names = {'body': ID + '_body', 'prop': 'propeller', 'body_lod': ID + '_lod', 'tiedown': ID + '_tiedown', 'wheel_left': f'{ID}_mv_wheel_left', 'wheel_right': f'{ID}_mv_wheel_right'}
    off = np.array([0, Y0, 0])
    for n, o in ob.items():
        o.name = names[n]; o.data.name = names[n]
        if n != 'prop': o.location = np.array(o.location) + off; o.parent = root if n != 'body_lod' else None
        for k, v in ex.get(names[n], {}).items(): o[k] = v
    mt.location = np.array(mt.location) + off; mt.parent = root
    for o in list(far): o.data.materials.pop(index=3)
    for o in sc.objects: o.select_set(True); o.hide_render = False
    src = f'{OUT}/{ID}_src.glb'
    bpy.ops.export_scene.gltf(filepath=src, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE', export_image_format='AUTO', export_tangents=False)
    if '--geo' in A: return
    pack(src, f'{OUT}/{ID}.glb'); print('PACKED_KB', os.path.getsize(f'{OUT}/{ID}.glb') / 1024)


if __name__ == '__main__': main()
