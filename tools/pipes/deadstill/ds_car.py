"""Deadstill army motor wagon (ds_car): near + far version, one atlas. An invented vehicle of about 1912, no known make.

  python ds_car.py OUTDIR [T]        T = working texture size (2048, delivered at half);  --geo: counts only;  --keepao: reuse the AO bake

glTF space throughout: metres, y up, +z forward, wheels on y=0. Two primitives make everything: loft (a cross-section carried along
a path) and grid (a sheet of points). Each part gets its own flat chart in metres, so every texel knows where it sits on the wagon:
mud follows height and wheel spray, dust follows what faces up, oil follows the engine. The canvas is a Blender cloth simulation
hung over the hoops and tied down; the low-poly is sampled from it and the difference becomes its height map.
The far version is the same call with fewer sections, on the same charts."""
import io, json, math, os, struct, subprocess, sys
import bpy
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../factory/real'))
import polyhaven as ph

OUT = sys.argv[1]; T = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 2048
os.makedirs(OUT, exist_ok=True)
A = np.array
unit = lambda v: A(v, float) / max(1e-9, np.linalg.norm(v))
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
RJ = np.random.default_rng(5)

# ---------------------------------------------------------------- charts and mesh
CH = {}          # name -> w, h (m), den (relative density), mat, eu / ev: real edges in u / v, caps
def chart(name, w, h, den, mat, eu=(), ev=()):
    if name not in CH: CH[name] = dict(w=w, h=h, den=den, mat=mat, eu=list(eu), ev=list(ev))
    return CH[name]

class Geo:
    def __init__(s): s.p, s.n, s.c, s.uv, s.u = [], [], [], [], []
    def tri(s, p, uv, ch, n=None, uniq=True):
        p = A(p, float); fn = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(fn)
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
R180 = np.diag([-1., 1, -1]); MX = np.diag([-1., 1, 1])
def ry(a): c, s = math.cos(a), math.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rx(a): c, s = math.cos(a), math.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])

FAR = False
def pick(n, q): return q if isinstance(q, list) else sorted(set(list(range(n))[::q] + [n - 1]))
def loft(name, S, mat='paint', den=1., smooth=False, skip=(), caps='', lod=(), rep=1, closed=False, crease=None):
    """S: sections (k, n, 3), corners in order round the path. caps: '0', '1' or '01'. lod: None = left out of the far version, or
    (step or list along, step or list round). rep: the texture repeats along the path. crease: smooth across edges flatter than this many degrees."""
    S = A(S, float); g = Geo(); k, n = S.shape[:2]
    C = S.mean(1); i = int(np.argmax(np.linalg.norm(S - C[:, None], axis=2).max(1))); d = C[min(i + 1, k - 1)] - C[max(i - 1, 0)]
    if closed: d = C[(i + 1) % (k - 1)] - C[i - 1 if i else k - 2]
    ar = sum(np.cross(S[i, j] - C[i], S[i, (j + 1) % n] - C[i]) for j in range(n))
    if ar @ d < 0: S = S[:, ::-1]; skip = {(n - 2 - j) % n for j in skip}
    lu = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=2).mean(1))]; Lt = lu[-1] / rep
    pr = np.linalg.norm(np.roll(S, -1, 1) - S, axis=2).max(0); pr[[j % n for j in skip]] = 0; lv = np.r_[0, np.cumsum(pr)]; H = lv[-1]; ncap = len(caps); W = max(Lt, 1e-3)
    if FAR and name in CH: lu = lu * CH[name]['Lt'] / Lt; Lt = CH[name]['Lt']; lv = CH[name]['lv'] if len(CH[name]['lv']) == n + 1 else lv * CH[name]['h'] / H
    if caps:
        fr = []
        for q in caps:
            R = S[0] if q == '0' else S[-1]; o = R.mean(0); nn = unit(sum(np.cross(R[j] - o, R[(j + 1) % n] - o) for j in range(n))) * (-1 if q == '0' else 1)
            a = max((R[(j + 1) % n] - R[j] for j in range(n)), key=np.linalg.norm); up = A([0, 1., 0]) if abs(nn[1]) < .8 else unit(a); x = unit(np.cross(up, nn)); y = np.cross(nn, x)
            uv = np.stack([(R - o) @ x, (R - o) @ y], 1); fr.append((R, nn, uv - uv.min(0), np.ptp(uv, axis=0)))
        W2, capH = sum(f[3][0] + .01 for f in fr), max(f[3][1] for f in fr); chart(name + '#', W2, capH, den, mat, eu=[0], ev=[0]); CH[name + '#'].setdefault('cap', [(sum(q[3][0] + .01 for q in fr[:i]), *f[3]) for i, f in enumerate(fr)])
    if len({j % n for j in skip}) < n: chart(name, W, H, den, mat, eu=[0, Lt] if caps else [], ev=list(lv) if (not smooth and crease is None) else []); CH[name].setdefault('Lt', Lt); CH[name].setdefault('lv', lv)
    ks, js = list(range(k)), list(range(n + 1))
    if FAR:
        if lod is None: return Geo()
        if lod: ks, js = pick(k, lod[0]), pick(n + 1, lod[1])
    S2 = np.concatenate([S, S[:, :1]], 1); Q = S2[ks][:, js]; m = len(js) - 1
    # face normals, then vertex normals where smooth
    fn = np.zeros((len(ks) - 1, m, 3))
    for a in range(len(ks) - 1):
        for b in range(m): fn[a, b] = np.cross(Q[a + 1, b + 1] - Q[a, b], Q[a, b + 1] - Q[a + 1, b])
    fu = fn / np.maximum(np.linalg.norm(fn, axis=2, keepdims=True), 1e-9); sg = 1.
    c0 = Q[:-1, :-1].mean(1, keepdims=True); 
    if (fu * (Q[:-1, :-1] - c0)).sum() < 0 and not closed: sg = 1.
    def vn(a, b, fa, fb):
        r = np.zeros(3); base = fu[fa, fb]; lim = math.cos(math.radians(180 if smooth else (crease or 0)))
        for da in (-1, 0):
            for db in (-1, 0):
                aa = a + da
                if closed: aa %= len(ks) - 1
                if 0 <= aa < len(ks) - 1:
                    q = fn[aa, (b + db) % m]
                    if fu[aa, (b + db) % m] @ base >= lim - 1e-6: r += q
        return unit(r)
    for a in range(len(ks) - 1):
        for b in range(m):
            if all(j % n in skip for j in range(js[b], js[b + 1])): continue
            P = [Q[a, b], Q[a, b + 1], Q[a + 1, b + 1], Q[a + 1, b]]; u0, u1 = lu[ks[a]], lu[ks[a + 1]]; r = int(u0 / Lt + 1e-6); u0, u1 = u0 - r * Lt, min(u1 - r * Lt, Lt)
            uv = [(Lt - u0, lv[js[b]]), (Lt - u0, lv[js[b + 1]]), (Lt - u1, lv[js[b + 1]]), (Lt - u1, lv[js[b]])]
            N = None if not smooth and crease is None else [vn(a, b, a, b), vn(a, b + 1, a, b), vn(a + 1, b + 1, a, b), vn(a + 1, b, a, b)]
            o = [0, 1, 2, 3]
            if np.cross(P[2] - P[0], P[3] - P[1]) @ np.cross(Q[a + 1, b + 1] - Q[a, b], Q[a, b + 1] - Q[a + 1, b]) < 0: o = [3, 2, 1, 0]
            # outward = away from the section's middle for a right-handed ring: ring runs ccw about the path, so outward = edge x path
            e, pth = P[1] - P[0] + P[2] - P[3], P[3] - P[0] + P[2] - P[1]; outn = np.cross(e, pth)
            f = np.cross(P[o[2]] - P[o[0]], P[o[3]] - P[o[1]])
            if f @ outn < 0: o = o[::-1]
            if N is not None: N = [q if q @ outn > 0 else -q for q in N]
            g.quad([P[i] for i in o], [uv[i] for i in o], name, None if N is None else [N[i] for i in o], uniq=r == 0)
    if caps:
        x0, y0 = 0., 0.
        for R, nn, uv, sz in fr:
            ii = js[:-1]; q = [(x0 + a, y0 + b) for a, b in uv]
            for i in range(1, len(ii) - 1):
                t = [ii[0], ii[i], ii[i + 1]]; p = [R[j] for j in t]
                if np.cross(p[1] - p[0], p[2] - p[0]) @ nn < 0: t = t[::-1]
                g.tri([R[j] for j in t], [q[j] for j in t], name + '#')
            x0 += sz[0] + .01
    return g

def rect(c, X, Y, w, h): c, X, Y = A(c, float), unit(X), unit(Y); return [c + X * a * w / 2 + Y * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
def ngon(c, X, Y, r, n, ph=0.): c, X, Y = A(c, float), unit(X), unit(Y); return [c + r * (X * math.cos(ph + 2 * math.pi * i / n) + Y * math.sin(ph + 2 * math.pi * i / n)) for i in range(n)]
def box(name, lo, hi, axis, mat='paint', seg=1, jit=0., skip=(), caps='01', den=1., lod=(), tw=0.):
    """Straight board or bar along an axis, sides in the order -a, +b, +a, -b of the other two axes (a, b in xyz order after axis)."""
    lo, hi = A(lo, float), A(hi, float); a, b = [(1, 2), (2, 0), (0, 1)][axis]; S = []
    for i in range(seg + 1):
        t = i / seg; R = []
        for p, q in ((0, 0), (1, 0), (1, 1), (0, 1)): v = np.zeros(3); v[axis] = lo[axis] + (hi[axis] - lo[axis]) * t; v[a] = (lo, hi)[p][a]; v[b] = (lo, hi)[q][b]; R.append(v)
        R = A(R); R[:, a] += RJ.normal(0, jit); R[:, b] += RJ.normal(0, jit); S.append(R)
    return loft(name, S, mat, den, skip=skip, caps=caps, lod=lod)
def tube(name, P, r, n, mat='iron', den=1., caps='', lod=(), smooth=True, flat=1.):
    P = [A(p, float) for p in P]; S = []; y = None
    for i, p in enumerate(P):
        a = unit(P[i] - P[i - 1]) if i else unit(P[1] - P[0]); b = unit(P[i + 1] - P[i]) if i < len(P) - 1 else a; d = unit(a + b)
        if y is None: y = unit(np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]))
        y = unit(y - d * (y @ d)); x = np.cross(y, d); rr = r[i] if isinstance(r, (list, tuple)) else r; bend = b - a; bend = unit(bend) if np.linalg.norm(bend) > 1e-6 else np.zeros(3); cs = max(.6, d @ a)
        R = A(ngon((0, 0, 0), x, y * flat, rr, n, math.pi / n)); R = R + np.outer(R @ bend * (1 / cs - 1), bend); S.append(p + R)
    return loft(name, S, mat, den, smooth=smooth, caps=caps, lod=lod)
def lathe(name, o, d, prof, n, mat='iron', den=1., caps='', lod=(), crease=50, ph=0., skip=()):
    o, d = A(o, float), unit(d); x = A([0, 1., 0]) if abs(d[1]) < .9 else A([1., 0, 0]); x = unit(x - d * (x @ d)); y = np.cross(d, x)
    return loft(name, [ngon(o + d * a, x, y, max(r, 1e-4), n, ph) for a, r in prof], mat, den, caps=caps, lod=lod, crease=crease, skip=skip)
def ring(name, prof, n, mat, rep=2, den=1., lod=(), crease=35, wob=0., skip=()):
    """Closed ring round the x axis; prof = (x, radius) corners."""
    S = [];  w = [1 + wob * math.sin(2 * math.pi * i / n * 2 + .7) + wob * .7 * math.sin(2 * math.pi * i / n * 3) for i in range(n)]
    for i in range(n + 1): a = 2 * math.pi * i / n; S.append([(x, r * w[i % n] * math.cos(a), r * w[i % n] * math.sin(a)) for x, r in prof])
    return loft(name, S, mat, den, lod=lod, rep=rep, closed=True, crease=crease, skip=skip)
def grid(name, P, mat, den=1., smooth=True, lod=(), flip=False, eu=(), ev=()):
    """Sheet of points (m, n, 3), u along m, v along n; faces u x v (or the other way with flip)."""
    P = A(P, float); m, n = P.shape[:2]; du = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1); dv = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0)
    lu, lv = np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)]; chart(name, lu[-1], lv[-1], den, mat, eu, ev); g = Geo()
    a, b = list(range(m)), list(range(n))
    if FAR:
        if lod is None: return g
        if lod: a, b = pick(m, lod[0]), pick(n, lod[1])
    Q = P[np.ix_(a, b)]; gu, gv = np.gradient(Q, axis=0) if len(a) > 1 else 0, np.gradient(Q, axis=1); N = np.cross(gu, gv); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); N = -N if flip else N
    fu = (lambda u: lu[-1] - u) if flip else (lambda u: u)
    for i in range(len(a) - 1):
        for j in range(len(b) - 1):
            ij = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; ij = ij[::-1] if flip else ij
            g.quad([Q[q] for q in ij], [(fu(lu[a[q[0]]]), lv[b[q[1]]]) for q in ij], name, [N[q] for q in ij] if smooth else None)
    return g

# ---------------------------------------------------------------- the canvas, really hung
HOOP = [-2.34, -1.56, -.75, .05]; ZC0, ZC1 = -2.42, .12
_s = [(1.045, 1.32), (1.03, 1.40), (.995, 1.50), (.972, 1.62), (.962, 1.76)] + [(.96 * math.cos(a) ** .80, 1.80 + .46 * math.sin(a) ** .92) for a in np.linspace(.12, math.pi / 2, 14)]
_p = A(_s + [(-x, y) for x, y in _s[::-1][1:]]); _l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_p, axis=0), axis=1))]; ARC = _l[-1]
def prof(s, inset=0.):
    x, y = np.interp(s, _l, _p[:, 0]), np.interp(s, _l, _p[:, 1]); e = 1e-2; t = A([np.interp(s + e, _l, _p[:, 0]) - np.interp(s - e, _l, _p[:, 0]), np.interp(s + e, _l, _p[:, 1]) - np.interp(s - e, _l, _p[:, 1])]); t = t / np.maximum(np.linalg.norm(t, axis=0), 1e-9)
    return x - t[1] * inset, y + t[0] * inset * 1.
TIES = [-2.36, -2.02, -1.60, -1.22, -.84, -.42, .06]
def sag(G):
    """Old canvas has stretched: it hangs in between the hoops, each bay by its own amount, most on the shoulders and crown."""
    G = np.stack([gaussian_filter(G[..., k], (1.5, 1.5), mode='nearest') for k in range(3)], -1); z = np.linspace(ZC0, ZC1, len(G)); s = np.linspace(0, ARC, G.shape[1]); e = np.minimum(s, ARC - s); k = np.zeros(len(z))
    for a, b, d in zip(HOOP, HOOP[1:], (.050, .068, .042)): t = np.clip((z - a) / (b - a), 0, 1); k += d * np.sin(math.pi * t) ** 1.3 * (t > 0) * (t < 1)
    w = ss(.18, .75, e) * (1 + .22 * np.sin(s * 2.1 + .6)); d = G - A([0, 1.5, 0]); d[..., 2] = 0; d /= np.linalg.norm(d, axis=2, keepdims=True); G -= d * (k[:, None] * w[None])[..., None]
    hem = np.exp(-(np.minimum(z - ZC0, 9) / .05)); G[..., 1] -= .012 * hem[:, None] * np.sin(s * 9)[None]; return G
def unit_rows(d): d = d * A([1., 1, 0]); return d / np.linalg.norm(d, axis=1, keepdims=True)
def hang():
    f = f'{OUT}/cloth.npy'
    if os.path.exists(f): return sag(np.load(f))
    nu, nv = 150, 196; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = np.random.default_rng(3)
    s = np.linspace(0, ARC, nv); x, y = prof(s); z = np.linspace(ZC0, ZC1, nu); B = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
    P = np.zeros((nu, nv, 3)); P[..., 0], P[..., 1], P[..., 2] = x[None], y[None], z[:, None]
    c = P.copy(); m = A([0, 1.5, 0]); out = P - m; out[..., 2] = 0; c += out / np.linalg.norm(out, axis=2, keepdims=True) * (.022 + .004 * r.standard_normal((nu, nv, 1)))
    idx = np.arange(nu * nv).reshape(nu, nv); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new('cloth'); me.from_pydata(B(c).reshape(-1, 3).tolist(), [], F.tolist()); o = bpy.data.objects.new('cloth', me); sc.collection.objects.link(o)
    vg = o.vertex_groups.new(name='pin')
    for t in TIES:
        i = int(round((t - ZC0) / (ZC1 - ZC0) * (nu - 1)))
        for j in (0, 1, nv - 2, nv - 1): vg.add([int(idx[i, j])], 1., 'REPLACE')
    for zz in (HOOP[0], HOOP[-1]):
        i = int(round((zz - ZC0) / (ZC1 - ZC0) * (nu - 1)))
        for j in range(24, nv - 20, 24): vg.add([int(idx[i, j])], 1., 'REPLACE')
    for zz in HOOP:
        px, py = prof(np.linspace(.12, ARC - .12, 60)); S = [ngon((a, b, zz), unit((b - 1.6, 0, 0)) * 0 + unit((a, (b - 1.5), 0)), (0, 0, 1), .018, 8) for a, b in zip(px, py)]
        V = B(A(S)).reshape(-1, 3); q = np.arange(len(V)).reshape(-1, 8); fc = [(int(q[i, j]), int(q[i, (j + 1) % 8]), int(q[i + 1, (j + 1) % 8]), int(q[i + 1, j])) for i in range(len(q) - 1) for j in range(8)]
        m2 = bpy.data.meshes.new('h'); m2.from_pydata(V.tolist(), [], fc); h = bpy.data.objects.new('h', m2); sc.collection.objects.link(h); h.modifiers.new('c', 'COLLISION'); h.collision.thickness_outer = .006; h.collision.cloth_friction = 11
    md = o.modifiers.new('cl', 'CLOTH'); q = md.settings; q.quality = 7; q.mass = .55; q.tension_stiffness = 60; q.compression_stiffness = 60; q.shear_stiffness = 25; q.bending_stiffness = 3.5; q.air_damping = 3; q.tension_damping = 15; q.vertex_group_mass = 'pin'; q.pin_stiffness = 1; q.shrink_min = -.014
    md.collision_settings.use_collision = True; md.collision_settings.distance_min = .006; md.collision_settings.use_self_collision = False; md.point_cache.frame_end = 70; sc.frame_end = 70
    for fr in range(1, 71): sc.frame_set(fr)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); v = np.zeros(nu * nv * 3); e.data.vertices.foreach_get('co', v); v = v.reshape(nu, nv, 3); G = np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1); np.save(f, G)
    print('cloth moved', np.linalg.norm(G - P, axis=2).max(), 'y', G[..., 1].min(), G[..., 1].max(), 'x', G[..., 0].min(), G[..., 0].max()); return sag(G)

CL = {}
def canvas(gu, gv):
    """Low-poly points on the smoothed cloth, and the leftover as height in chart metres."""
    G = hang(); nu, nv = G.shape[:2]; Gs = np.stack([gaussian_filter(G[..., k], (3.2, 2.6), mode='nearest') for k in range(3)], -1)
    iu = np.interp(np.arange(len(gu)), np.arange(len(gu)), (A(gu) - ZC0) / (ZC1 - ZC0) * (nu - 1)); jv = A(gv) / ARC * (nv - 1); I, J = np.meshgrid(iu, jv, indexing='ij')
    L = np.stack([map_coordinates(Gs[..., k], [I, J], order=1, mode='nearest') for k in range(3)], -1)
    # low surface back at the cloth's own resolution, bilinear
    ii, jj = np.interp(np.arange(nu), iu, np.arange(len(iu))), np.interp(np.arange(nv), jv, np.arange(len(jv))); a, b = np.meshgrid(ii, jj, indexing='ij'); lo = np.stack([map_coordinates(L[..., k], [a, b], order=1, mode='nearest') for k in range(3)], -1)
    n = np.cross(np.gradient(lo, axis=0), np.gradient(lo, axis=1)); n = np.stack([gaussian_filter(n[..., k], 3) for k in range(3)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); CL['h'] = ((G - lo) * n).sum(2) * (-1 if TFLIP else 1)
    return L

# ---------------------------------------------------------------- the wagon
RF, RR_, ZF, ZR, XF, XR = .42, .445, 1.71, -1.35, .78, .84
def wheel(rear, var):
    """At the origin, axle along x, outer face +x."""
    R = RR_ if rear else RF; w = .050 if rear else .044; g = Geo(); n = 12 if FAR else 20; t = f'{"r" if rear else "f"}{var}'; st = 2
    g.add(ring('tyre' + t, [(-w * .82, R) if FAR and not rear else (-w, R - .05), (-w * .82, R), (w * .82, R), (w, R - .05), (w * .8, R - .118), (-w * .8, R - .118)], n, 'rubber', wob=.0016, lod=(1, [0, 1, 2, 4, 5, 6]), skip=(0, 4, 5) if FAR and rear else (4,) if FAR else ()))
    if rear: g.add(ring('tyrei' + t, [(-w, R - .145), (-w * .94, R - .002), (.087, R - .001), (.078, R - .05)] if FAR else [(-w, R - .10), (-w * .94, R - .002), (w * .94, R - .002), (.078, R - .05)], n, 'rubber', wob=.0016, den=.7, skip=(2, 3) if FAR else (3,), lod=(1, 1)), t=(-.128, 0, 0))
    ns = 10
    for i in range(ns):
        a = 2 * math.pi * (i + .5) / ns + .11; d = A([0, math.cos(a), math.sin(a)]); q = A([0, -math.sin(a), math.cos(a)]); k = i % 5 if not FAR else 0
        g.add(loft(f'spoke{t}{i % 5}', [rect(d * .06, (1, 0, 0), q, .050, .058), rect(d * (R - .115), (1, 0, 0), q, .040, .040)], 'pwood', skip=(0, 2) if FAR else (), den=.9), uniq=None if i < 5 else False)
    if FAR: g.add(lathe('hub' + t, (0, 0, 0), (1, 0, 0), HUB, 8, 'iron', lod=(4, 2), caps='1'), uniq=False)
    else: g.add(lathe('hub' + t, (0, 0, 0), (1, 0, 0), HUB, 8, 'iron', caps='1'))
    if rear and not FAR: g.add(lathe('drum' + t, (-.27, 0, 0), (1, 0, 0), [(0, .06), (.005, .175), (.085, .175)], 8, 'iron', den=.7), uniq=None)
    return g
LAMP = [(-.115, .036), (-.075, .088), (.045, .106), (.048, .120), (.078, .120), (.082, .102)]
HUB = [(-.05, .086), (.030, .086), (.040, .060), (.092, .046)]

def hoop_pts(z, inset, n, a=.10): s = np.linspace(a, ARC - a, n); x, y = prof(s, 0); m = A([0, 1.55]); d = np.stack([x, y - 1.55], 1); d /= np.linalg.norm(d, axis=1, keepdims=True); return [(p - e[0] * inset, q - e[1] * inset, z) for p, q, e in zip(x, y, d)]

def sack(name, c, size, R, tie=True):
    """Filled sack lying down: a soft cushion with squared ends, one of them tied off."""
    nu, nv = 6, 8; S = []; r = np.random.default_rng(sum(map(ord, name))); L, W, H = size
    for i in range(nu):
        t = -1 + 2 * i / (nu - 1); e = (1 - abs(t) ** 3.2) ** .42 if abs(t) < 1 else 0.; e = max(e, .16); ring_ = []
        for j in range(nv):
            a = 2 * math.pi * j / nv; cx, sx = math.cos(a), math.sin(a); f = lambda q: np.sign(q) * abs(q) ** .75; k = 1 + r.normal(0, .045)
            y = f(sx) * H / 2 * e * k; y = max(y, -H * .40); ring_.append((f(cx) * W / 2 * (e if abs(t) < 1 else .5) * k, y, t * L / 2 + r.normal(0, .006)))
        S.append(ring_)
    return Geo().add(loft(name, S, 'sack', smooth=True, caps='01', lod=(2, 2), den=.9), R, c)

def build():
    global RJ; RJ = np.random.default_rng(5); G = Geo(); L = FAR; no = None
    # ---- frame, springs, axles
    for s, nm in ((1, 'l'), (-1, 'r')):
        zz = [(-2.36, .80, .12), (-1.0, .80, .12), (.6, .80, .12), (1.75, .80, .115), (1.98, .775, .095), (2.16, .715, .075), (2.27, .645, .06)]
        G.add(loft('rail' + nm, [rect((s * .43, y, z), (1, 0, 0), (0, 1, 0), .06, h) for z, y, h in zz], 'paint', caps='01', lod=(3, 1)))
        for q, (zc, yc, half, ye, x) in enumerate(((ZF, .485, .545, .635, .43), (ZR, .525, .60, .70, .53))):
            nm2 = f'spring{q}{nm}'; sp = Geo(); f = lambda t: yc + (ye - yc) * t * t
            if not L:
                sp.add(loft(nm2, [rect((s * x, f(t) , zc + t * half), (1, 0, 0), (0, 1, 0), .062, .020) for t in np.linspace(-1, 1, 5)], 'iron', skip=(), caps=''))
                sp.add(loft(nm2 + 'p', [rect((s * x, f(t) - .010 - d / 2, zc + t * half), (1, 0, 0), (0, 1, 0), .060, d) for t, d in ((-.78, .012), (-.35, .046), (0, .062), (.35, .046), (.78, .012))], 'iron', skip=(), caps=''))
                sp.add(box(nm2 + 'b', (s * x - .045, yc - .09, zc - .05), (s * x + .045, yc + .022, zc + .05), 1, 'iron', caps='1'))
                for e in (-1, 1): sp.add(loft(nm2 + f'h{e}', [rect((s * x, ye - .02, zc + e * half), (1, 0, 0), (0, 0, 1), .075, .045), rect((s * (x + .43) / 2, .75, zc + e * (half - .02)), (1, 0, 0), (0, 0, 1), .075, .05)], 'iron', caps='0'))
            G.add(sp)
    G.add(loft('axlef', [rect((x, y, ZF), (0, 1, 0), (0, 0, 1), .075, .055) for x, y in ((-.72, .42), (-.56, .42), (-.44, .385), (.44, .385), (.56, .42), (.72, .42))], 'iron', lod=(5, 1)))
    G.add(tube('tie', [(-.62, .355, ZF - .17), (.62, .355, ZF - .17)], .015, 3, lod=no))
    G.add(lathe('diff', (-.74, RR_, ZR), (1, 0, 0), [(0, .05), (.42, .062), (.60, .085), (.66, .165), (.74, .185), (.82, .165), (.88, .085), (1.06, .062), (1.48, .05)], 8, 'iron', lod=(8, 2), den=.6))
    G.add(tube('shaft', [(0, .47, ZR + .16), (0, .60, .32)], .032, 4, lod=no))
    G.add(tube('crossf', [(-.43, .645, 2.255), (.43, .645, 2.255)], .022, 4, lod=(1, [0, 1, 2, 4])))
    if not L:
        G.add(loft('gearbox', [rect((0, .66, .26), (1, 0, 0), (0, 1, 0), .20, .20), rect((0, .66, .38), (1, 0, 0), (0, 1, 0), .32, .27), rect((0, .66, .74), (1, 0, 0), (0, 1, 0), .34, .28), rect((0, .66, .86), (1, 0, 0), (0, 1, 0), .24, .22)], 'iron', caps='01'))
        G.add(loft('sump', [rect((0, .70, .86), (1, 0, 0), (0, 1, 0), .44, .28), rect((0, .66, 1.0), (1, 0, 0), (0, 1, 0), .40, .30), rect((0, .66, 1.8), (1, 0, 0), (0, 1, 0), .38, .28), rect((0, .70, 1.96), (1, 0, 0), (0, 1, 0), .34, .20)], 'iron', caps='01', den=.6))
        G.add(tube('exh', [(.24, .74, 1.55), (.30, .60, 1.40), (.30, .565, .95), (.30, .565, .10)], .026, 4))
        G.add(lathe('muff', (.30, .565, .14), (0, 0, -1), [(0, .03), (.03, .078), (.60, .078), (.63, .03)], 6, 'iron'))
        G.add(tube('exht', [(.30, .565, -.48), (.33, .56, -.62), (.56, .55, -.745), (.985, .53, -.77)], .024, 5, caps=''))
    else: G.add(box('sump', (-.22, .54, .3), (.22, .80, 1.95), 2, 'iron', caps='01', den=1), uniq=False)
    # ---- wheels: front pair and rear pair, turned round rather than mirrored
    for i, (rear, x, z) in enumerate(((False, XF, ZF), (True, XR, ZR))):
        w = wheel(rear, 0); G.add(w, rx(.31 + i), (x, RR_ if rear else RF, z)); G.add(w, R180 @ rx(1.17 + i * .6), (-x, RR_ if rear else RF, z), uniq=False)
    # ---- wings and running boards
    WP = [(2.235, .60), (2.21, .74), (2.12, .86), (1.96, .945), (1.75, .975), (1.54, .950), (1.36, .87), (1.21, .755), (1.07, .622), (.96, .568), (.86, .558)]
    for s, nm in ((1, 'l'), (-1, 'r')):
        r = np.random.default_rng(21 + s); top = []
        for i, (z, y) in enumerate(WP):
            t = A(WP[min(i + 1, 10)]) - A(WP[max(i - 1, 0)]); t = unit(t); nz_, ny = -t[1] * -1, -t[0]; nn = A([ny, nz_ * 1.]) ; nn = A([-t[0], t[1]]); row = []
            for x, d in ((.585, -.016), (.67, .006), (.85, .008), (.930, -.008), (.938, -.040)):
                j = r.normal(0, .003) + (-.022 * math.exp(-((i - (2 if s > 0 else 7)) / 1.3) ** 2) * (x > .8)); dz, dy = t[1], -t[0]; d = d * min(1, i / 2) if x > .9 else d; row.append((s * (x - (.045 if i == 0 and x > .9 else 0)), y + dy * (d + j) + (.028 if i == 0 and x > .9 else 0), z + dz * (d + j)))
            top.append(row)
        top = A(top); G.add(grid('wing' + nm, top, 'paint', flip=s > 0, lod=(2, 2)))
        gn = np.cross(np.gradient(top, axis=0), np.gradient(top, axis=1)); gn /= np.linalg.norm(gn, axis=2, keepdims=True); gn *= np.sign(gn[4, 1, 1]); b = (top - gn * A([0, .016, .016, .004, .002])[None, :, None])[::2][:, [0, 1, 2, 4]]
        if not L: G.add(grid('wingu' + nm, b, 'iron', flip=s < 0, den=.6))
        else: G.add(grid('wingu' + nm, b, 'iron', flip=s < 0, den=.6, lod=(1, 3)), uniq=False)
        G.add(tube('stay' + nm, [(s * .46, .76, 1.98), (s * .62, .84, 2.02), (s * .80, .868, 2.02)], .012, 4, lod=no)); G.add(tube('stayb' + nm, [(s * .46, .76, 1.30), (s * .70, .80, 1.30)], .012, 4, lod=no))
        G.add(box('board' + nm, (min(s * .60, s * .94), .500, -.66), (max(s * .60, s * .94), .535, .90), 2, 'wood', seg=3, jit=.004, lod=(3, 1)))
        for z in (-.45, .55): G.add(loft(f'brk{nm}{z > 0}', [rect((s * .44, .72, z), (0, 0, 1), (1, 0, 0), .045, .02), rect((s * .50, .50, z), (0, 0, 1), (1, 0, 0), .045, .02), rect((s * .62, .488, z), (0, 0, 1), (0, 1, 0), .045, .02), rect((s * .92, .488, z), (0, 0, 1), (0, 1, 0), .045, .02)], 'iron', lod=no))
    # toolbox, can
    G.add(box('tool', (-.92, .535, -.36), (-.665, .735, .24), 2, 'pwood', caps='01', skip=(0,))); G.add(loft('toollid', [[(-.94, .735, z), (-.65, .735, z), (-.65, .775, z), (-.94, .762, z)] for z in (-.38, .26)], 'pwood', caps='01', lod=no))
    can = Geo(); can.add(loft('can', [[(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)] for y, x0, x1, z0, z1 in ((.535, .69, .87, .02, .34), (.86, .69, .87, .02, .34), (.885, .705, .855, .035, .325))], 'paint', caps='1', lod=(2, 1)))
    if not L:
        can.add(tube('canh', [(.78, .88, .08), (.78, .925, .10), (.78, .925, .20), (.78, .88, .22)], .010, 4)); can.add(lathe('canc', (.78, .87, .27), (0, 1, 0), [(0, .032), (.05, .032)], 7, 'brass', caps='1'))
        can.add(loft('canst', [rect((x, y, .18), (0, 0, 1), o, .035, .006) for x, y, o in ((.875, .54, (1, 0, 0)), (.875, .80, (1, 0, 0)), (.875, .868, (1, .6, 0)), (.84, .890, (0, 1, 0)), (.70, .890, (0, 1, 0)))], 'leather'))
    G.add(can, rz(0))
    # ---- radiator, bonnet, crank
    ol = [(-.33, .72), (.33, .72), (.345, 1.22), (.325, 1.34), (.235, 1.405), (.09, 1.428), (-.09, 1.428), (-.235, 1.405), (-.325, 1.34), (-.345, 1.22)]
    def shell(z, k): c = A([0, 1.06]); return [(x - np.sign(x) * min(abs(x), k), y - np.clip((y - 1.06) * 6, -1, 1) * k, z) for x, y in ol]
    G.add(loft('radsh', [shell(2.00, 0), shell(2.115, 0), shell(2.135, .018), shell(2.135, .055), shell(2.105, .058)], 'brass', lod=([0, 1, 4], 1), skip=(0,) if L else ()))
    G.add(lathe('radcap', (0, 1.42, 2.06), (0, 1, 0), [(0, .042), (.030, .042), (.036, .055), (.062, .050)], 7, 'brass', caps='1', lod=([0, 3], [0, 2, 4, 6, 7])))
    if 1:
        core = [(x * .84, y) for x, y in ((-.33, .775), (.33, .775), (.34, 1.20), (.315, 1.30), (-.315, 1.30), (-.34, 1.20))]; G.add(loft('core', [[(x, y, z) for x, y in core] for z in (2.10, 2.112)], 'core', caps='1', skip=range(6)))
    G.add(box('tank', (-.25, 1.24, 2.10), (.25, 1.374, 2.126), 0, 'brass', caps='', skip=(0, 1, 3) if L else ()))
    if not L:
        G.add(tube('crank', [(0, .60, 2.02), (0, .60, 2.335), (.012, .595, 2.365), (.06, .43, 2.375), (.065, .415, 2.40), (.065, .415, 2.49)], [.016, .016, .016, .014, .016, .017], 4, caps='1'))
    bs = []
    for z, w, h1, h2, h3 in ((2.005, .312, 1.20, 1.335, 1.372), (1.56, .345, 1.235, 1.368, 1.408), (1.115, .378, 1.265, 1.402, 1.445)): bs.append([(-w, .84, z), (w, .84, z), (w * 1.01, h1, z), (w * .60, h2, z), (0, h3, z), (-w * .60, h2, z), (-w * 1.01, h1, z)])
    G.add(loft('bonnet', bs, 'paint', skip=(0,), lod=(2, 1), den=1.15))
    if not L:
        for s in (1, -1):
            for i, z in enumerate((1.28, 1.86)): w = np.interp(z, [1.115, 2.005], [.378, .312]); G.add(box(f'catch{i}', (min(s * w, s * (w + .022)), .80, z - .02), (max(s * w, s * (w + .022)), .93, z + .02), 1, 'iron', caps='1'), uniq=None if s > 0 else False)
    # ---- cab
    bo = [(-.67, .78), (.67, .78), (.675, 1.40), (.62, 1.50), (.50, 1.535), (-.50, 1.540), (-.62, 1.505), (-.675, 1.41)]
    G.add(loft('dash', [[(x, y, z) for x, y in bo] for z in (1.065, 1.112)], 'paint', caps='01', lod=()))
    G.add(box('floor', (-.66, .795, .12), (.66, .835, 1.065), 0, 'wood', caps='', den=.7))
    G.add(tube('dashrail', [(-.63, 1.50, 1.09), (-.51, 1.552, 1.09), (.51, 1.548, 1.09), (.63, 1.495, 1.09)], .014, 4, 'brass', lod=no))
    so = [(.12, .80), (1.07, .80), (1.07, 1.36), (.985, 1.21), (.86, 1.12), (.66, 1.085), (.12, 1.10)]
    for s, nm in ((1, 'l'), (-1, 'r')): G.add(loft('cabs' + nm, [[(s * x, y, z) for z, y in so] for x in (.655, .680)], 'paint', caps='01', skip=(1,), lod=()))
    G.add(box('seat', (-.64, .835, .16), (.64, 1.045, .60), 0, 'wood', caps='', skip=(0, 3) , den=.7, lod=no))
    for i, (a, b) in enumerate(((-.635, -.01), (.01, .635))):
        S = []
        for t in np.linspace(0, 1, 4): x = a + (b - a) * t; e = 0. if 0 < t < 1 else .02; d = -.022 * math.exp(-((x + .30) / .16) ** 2); S.append([(x, 1.045, .15 + e), (x, 1.045, .63 - e), (x, 1.115 - e, .645 - e), (x, 1.140 - e + d, .42), (x, 1.125 - e, .16 + e)])
        G.add(loft(f'cush{i}', S, 'leather', crease=65, skip=(0,), caps='01', lod=(3, 1)))
    G.add(box('back0', (-.665, 1.235, .135), (.665, 1.375, .165), 0, 'pwood', seg=3, jit=.003, lod=(3, 1), skip=(3,) if L else ())); G.add(box('back1', (-.67, 1.395, .13), (.67, 1.545, .16), 0, 'pwood', seg=3, jit=.003, lod=(3, 1), skip=(3,) if L else ()))
    if not L:
        c0, c1 = A([-.30, .86, 1.0]), A([-.30, 1.33, .66]); d = unit(c1 - c0); G.add(tube('col', [c0, c1 + d * .02], .02, 6)); X = A([1., 0, 0]); Y = np.cross(d, X); W = Geo(); S = []
        for i in range(17): a = 2 * math.pi * i / 16; o = X * math.cos(a) + Y * math.sin(a); S.append(ngon(c1 + o * .205, o, d, .016, 3))
        G.add(loft('swheel', S, 'wood', rep=2, closed=True, smooth=True, den=1.2))
        for a in (.5, .5 + math.pi / 2): o = X * math.cos(a) + Y * math.sin(a); G.add(tube('sspoke', [c1 - o * .2, c1 - d * .03, c1 + o * .2], .008, 3), uniq=a < 1)
        G.add(lathe('hubs', c1 - d * .035, d, [(0, .035), (.045, .032)], 6, 'brass', caps='1'))
        G.add(tube('lever0', [(-.735, .72, .70), (-.735, .98, .78), (-.735, 1.30, .84), (-.735, 1.42, .845)], [.014, .012, .011, .016], 3, caps='1')); G.add(tube('lever1', [(-.715, .72, .60), (-.715, 1.0, .60), (-.705, 1.27, .575)], [.014, .011, .017], 3, caps='1'));
        G.add(box('gate', (-.75, .70, .53), (-.68, .775, .88), 2, 'iron')); G.add(tube('horn', [(-.60, 1.16, 1.13), (-.60, 1.18, 1.24), (-.60, 1.185, 1.30), (-.60, 1.185, 1.345)], [.014, .018, .03, .062], 7, 'brass', den=1.3)); G.add(lathe('hornm', (-.60, 1.185, 1.342), (0, 0, -1), [(0, .061), (.06, .012)], 7, 'core'))
    # ---- lamps
    for s, nm in ((1, 'l'), (-1, 'r')):
        lp = Geo(); o = (0, 0, 0); n = 11
        if not L:
            lp.add(lathe('lamp', o, (0, 0, 1), LAMP, n, 'brass', caps='0'), uniq=s > 0)
            lp.add(lathe('lchim', (0, .085, -.02), (0, 1, 0), [(0, .045), (.036, .045), (.040, .056), (.066, .030)], 6, 'brass', caps='1'), uniq=s > 0)
            lp.add(tube('lfork', [(-.135, .02, -.01), (-.13, -.08, -.01), (0, -.135, -.01), (.13, -.08, -.01), (.135, .02, -.01)], .011, 3), uniq=s > 0); lp.add(lathe('lens' + nm, o, (0, 0, 1), [(.070, .104), (.071, .1035)], n, 'glass', caps='1', skip=range(n)))
        else: lp.add(lathe('lamp', o, (0, 0, 1), LAMP, n, 'brass', lod=([0, 4], 2)), uniq=False); lp.add(lathe('lens' + nm, o, (0, 0, 1), [(.070, .104), (.071, .1035)], n, 'glass', caps='1', skip=range(n), lod=(1, 2)), uniq=False)
        G.add(lp, ry(s * .06) @ rx(.05 if s > 0 else -.02) @ rz(.05 * s), (s * .50, 1.075, 1.99)); G.add(tube('lpost' + nm, [(s * .43, .80, 1.96), (s * .50, .87, 1.98), (s * .50, .945, 1.98)], .015, 5, lod=([0, 2], [0, 2, 3, 5])))
    # ---- load bed
    G.add(grid('bedt', [[(x, 1.03, z) for z in (-2.42, .1)] for x in (-.96, .96)], 'wood', den=.45, flip=True, lod=())); G.add(grid('bedu', [[(x, .985, z) for z in (-2.42, .1)] for x in (-.96, .96)], 'wood', den=.55, lod=()))
    for s, nm in ((1, 'l'), (-1, 'r')):
        G.add(box('sill' + nm, (min(s * .95, s * 1.0), .955, -2.43), (max(s * .95, s * 1.0), 1.045, .11), 2, 'paint', seg=2, jit=.002, caps='01', lod=(2, 1)))
        ys = [(1.052, 1.172), (1.180, 1.322), (1.330, 1.462)]
        for i, (a, b) in enumerate(ys): G.add(box(f'sb{nm}{i}', (min(s * .945, s * .975), a, -2.41 - .01 * RJ.random()), (max(s * .945, s * .975), b, .09 + .012 * RJ.random()), 2, 'pwood', seg=3, jit=.0045, den=1.1, caps='' if L else '01', lod=(3, 1), skip=(0,) if L else ()))
        for i, z in enumerate((-2.34, -1.74, -1.13, -.52, .04)): G.add(box(f'stake{i % 3}{nm}', (min(s * .975, s * 1.008), .90, z - .026), (max(s * .975, s * 1.008), 1.475 if i < 4 else 1.39, z + .026), 1, 'iron', caps='1', skip=(0,) if 0 else (), lod=no), uniq=None if i < 3 else False)
    G.add(box('rsill', (-.95, .95, -2.45), (.95, 1.045, -2.41), 0, 'paint', caps='')); G.add(box('head', (-.945, 1.045, .07), (.945, 1.46, .10), 0, 'pwood', caps='', den=.7, lod=(), skip=(0, 1) if L else ()))
    if not L:
        for i, z in enumerate((-2.22, -1.90, -.79, -.32, .05)): G.add(box(f'cross{i % 2}', (-.95, .86, z - .04), (.95, .985, z + .04), 0, 'wood', caps='', den=.6), uniq=None if i < 2 else False)
    tb = Geo()                                          # tail board, let down on its hinges
    for i, (a, b) in enumerate(((-.215, -.012), (-.420, -.222))): tb.add(box(f'tail{i}', (-.94 + .006 * i, a, -.030), (.945 - .004 * i, b, 0), 0, 'pwood', seg=3, jit=.003, lod=(3, 1), skip=(3,) if L else ()))
    if not L:
        for i, x in enumerate((-.62, .60)): tb.add(box(f'thinge{i}', (x - .03, -.40, -.042), (x + .03, .03, -.028), 1, 'iron', caps='01'))
    G.add(tb, rx(.085) @ rz(.006), (0, .985, -2.452))
    for s in (1, -1): G.add(tube('chain', [(s * .96, 1.40, -2.44), (s * .985, 1.05, -2.47), (s * .99, .78, -2.50), (s * .965, .66, -2.515), (s * .93, .655, -2.505)], .011, 3, den=1.2, lod=no), uniq=None if s > 0 else False)
    # tail lamp on the rear stake
    tl = Geo(); tl.add(box('tlamp', (-.055, 0, -.10), (.055, .15, 0), 1, 'paint', caps='01', den=1.6))
    if not L: tl.add(lathe('tlchim', (0, .15, -.05), (0, 1, 0), [(0, .036), (.022, .030), (.028, .042), (.045, .012)], 5, 'iron')); tl.add(lathe('tlrim', (0, .078, -.10), (0, 0, -1), [(0, .046), (.014, .044), (.014, .036)], 8, 'brass')); tl.add(box('tlbr', (-.02, -.03, -.09), (.02, 0, .10), 2, 'iron', caps='01'))
    G.add(tl, ry(.05) @ rz(-.05), (-1.0, 1.16, -2.455))
    # ---- tilt
    gu = A([ZC0, -2.34, -2.08, -1.82, -1.56, -1.29, -1.02, -.75, -.48, -.21, .05, ZC1]); gv = A([0, .10, .26, .52, .72, .92, 1.16, 1.42]); gv = np.r_[gv, ARC / 2, (ARC - gv)[::-1]]
    VF = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16]          # far columns: keep the shoulders
    P = canvas(gu, gv); G.add(grid('tilt', P, 'canvas', den=.92, lod=([0, 3, 4, 6, 7, 9, 11], VF), flip=TFLIP))
    s = np.linspace(.0, ARC, 13); xi = P[:, :, :].copy(); d = xi - A([0, 1.55, 0]); d[..., 2] = 0; xi -= d / np.linalg.norm(d, axis=2, keepdims=True) * (.10 if L else .030)
    G.add(grid('tilti', A([xi[0], (xi[2] + xi[3]) / 2, (xi[5] + xi[6]) / 2, (xi[8] + xi[9]) / 2, xi[11]])[:, [0, 3, 5, 7, 8, 9, 11, 13, 16]], 'canvas', den=.42, lod=(2, 2), flip=not TFLIP))
    E_ = P[-1]; k = np.arange(len(E_)) % 2          # front panel: shares the edge points of the side sheet, then tucks back behind them
    F2 = [[(np.clip(x, -.965, .965), min(1.36, y - .004), .068), (np.clip(x, -.965, .965) * .6 + x * .4 * .985, min(1.36, y - .004) * .4 + y * .6 - .012, .082 + .016 * o), (x, y, z)] for (x, y, z), o in zip(E_, k)]; F2 = A(F2)
    G.add(grid('tiltf', F2, 'canvas', den=.6, flip=FFLIP, lod=(VF, 2))); G.add(grid('tiltfi', F2[:, [0, 2]] - A([0, 0, .03]), 'canvas', den=.3, flip=not FFLIP, lod=(VF, 1)))
    if not L:
        for i, z in enumerate(HOOP[:1]): G.add(tube(f'hoop{i}', hoop_pts(z, .034, 6 if i else 12, .05), .017, 4 if i == 0 else 3, 'wood', den=.7))
    if 1:
        s = np.linspace(.62, ARC - .62, 11); x, y = prof(s, 0); r = np.random.default_rng(8)
        G.add(tube('roll', [(p * .975, q - .055 - .02 * math.sin(i * 1.9), -2.455 - .008 * math.sin(i * 2.3)) for i, (p, q) in enumerate(zip(x, y))], [.030, .046, .052, .047, .055, .049, .054, .047, .053, .046, .028], 5, 'canvas', caps='01', den=.9, lod=([0, 2, 5, 8, 10], [0, 2, 3, 5])))
    if not L:
        for sd, nm in ((1, 'l'), (-1, 'r')):
            pts = []
            for i, z in enumerate(TIES):
                pts.append((sd * 1.058, 1.345 + .008 * math.sin(i * 3.1), z))
                if i < len(TIES) - 1: zz = (z + TIES[i + 1]) / 2 + .03 * math.sin(i * 2.7); pts.append((sd * 1.012, 1.125 + .016 * math.sin(i * 4.3), zz))
            G.add(tube('rope' + nm, pts, .0095, 3, 'rope', den=.9))
        for i, z in enumerate((-1.93, -1.12)):
            sv = np.linspace(.03, ARC - .03, 11); iu = (z - ZC0) / (ZC1 - ZC0) * 149; C = hang(); Q = [C[int(iu + 2 * math.sin(q * 3)), int(q / ARC * 195)] for q in sv]; Q = [A(q) + unit((q[0], q[1] - 1.55, 0)) * .017 for q in Q]; Q = [(1.012, 1.10, z + .03)] + Q[::1] + [(-1.012, 1.10, z - .02)]
            G.add(tube(f'over{i}', Q, .0095, 3, 'rope', den=.7))
    # ---- load
    G.add(box('crate0', (-.86, 1.03, -2.24), (-.20, 1.47, -1.72), 0, 'wood', caps='01', lod=(), skip=())); 
    if not L:
        for i, (a, b) in enumerate((((-.88, 1.035, -2.262), (-.80, 1.475, -2.24)), ((-.26, 1.035, -2.262), (-.18, 1.475, -2.24)))): G.add(box(f'cbat{i}', a, b, 1, 'wood', caps='1'))
    if 1:
        q = Geo().add(box('crate1', (-.24, 0, -.2), (.24, .27, .2), 0, 'pwood', caps='01')); G.add(q, ry(.22), (-.48, 1.472, -1.96))
    if not L:
        G.add(sack('sack0', (.36, 1.135, -2.06), (.70, .40, .25), ry(1.45))); G.add(sack('sack1', (.60, 1.33, -2.00), (.66, .38, .23), ry(1.75) @ rz(.10))); G.add(sack('sack2', (.42, 1.30, -1.62), (.62, .42, .50), rx(1.25) @ ry(.2)))
    else: G.add(sack('sack0', (.40, 1.20, -2.02), (.74, .42, .36), ry(1.5)), uniq=False)
    return G
TFLIP, FFLIP = True, True

# ---------------------------------------------------------------- drop what no eye can reach
def cull(g):
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    V = np.concatenate(g.p); t = BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist()); r = np.random.default_rng(1); keep = []
    for p, n, ch in zip(g.p, g.n, g.c):
        if ch.startswith(('tilt', 'wing')): keep.append(True); continue
        fn = unit(np.cross(p[1] - p[0], p[2] - p[0])); ok = False
        for i in range(90):
            w = r.dirichlet((.6, .6, .6)); d = r.standard_normal(3); d /= np.linalg.norm(d); d = d if d @ fn > 0 else -d
            o = w @ p + fn * 1e-3 + d * 1e-3
            if t.ray_cast(Vector(o), Vector(d), 9.)[0] is None: ok = True; break
        keep.append(ok)
    for k in 'pncu': setattr(g, k, [q for q, a in zip(getattr(g, k), keep) if a])
    g.uv = [q for q, a in zip(g.uv, keep) if a]; print('culled', keep.count(False)); return g

def pack():
    """Skyline packing at T x T; common scale found by bisection."""
    PAD = 4
    def attempt(k):
        sky = [[0, 0, T]]; pos = {}; S = {n: (int(c['w'] * c['den'] * k) + 2 + 2 * PAD, int(c['h'] * c['den'] * k) + 2 + 2 * PAD) for n, c in CH.items()}
        for n in sorted(S, key=lambda n: (-S[n][1], -S[n][0])):
            w, h = S[n]; best = None
            if w > T: return None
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
    lo, hi = 40., 700.; best = None
    for _ in range(18):
        m = (lo + hi) / 2; p = attempt(m)
        if p: lo, best = m, p
        else: hi = m
    print('atlas px/m (delivered)', round(lo / 2), 'free', round(1 - sum(p[2] * p[3] for p in best.values()) / T / T, 3), 'charts', len(CH))
    for n, (x, y, w, h) in best.items(): c = CH[n]; c['px'] = (x, y, w, h); c['pad'] = PAD; c['ru'], c['rv'] = (w - 2 * PAD) / c['w'], (h - 2 * PAD) / c['h']
def atlas_uv(name, uv):
    c = CH[name]; x, y, w, h = c['px']; p = c['pad']; uv = np.asarray(uv, float)
    return np.stack([(x + p + uv[..., 0] * c['ru']) / T, (y + h - p - uv[..., 1] * c['rv']) / T], -1)

def where(g):
    """Position and normal on the wagon for every texel, from the one copy that owns each chart."""
    Pm, Nm, ok = np.zeros((T, T, 3), np.float32), np.zeros((T, T, 3), np.float32), np.zeros((T, T), bool)
    for p, n, c, uv, u in zip(g.p, g.n, g.c, g.uv, g.u):
        if not u: continue
        q = atlas_uv(c, uv) * T; x0, y0 = np.floor(q.min(0)).astype(int) - 1; x1, y1 = np.ceil(q.max(0)).astype(int) + 1; x0, y0 = max(x0, 0), max(y0, 0)
        X, Y = np.meshgrid(np.arange(x0, min(x1, T)) + .5, np.arange(y0, min(y1, T)) + .5); a, b, d = q; D = (b[1] - d[1]) * (a[0] - d[0]) + (d[0] - b[0]) * (a[1] - d[1])
        if abs(D) < 1e-9: continue
        w0 = ((b[1] - d[1]) * (X - d[0]) + (d[0] - b[0]) * (Y - d[1])) / D; w1 = ((d[1] - a[1]) * (X - d[0]) + (a[0] - d[0]) * (Y - d[1])) / D; w2 = 1 - w0 - w1; m = np.minimum(np.minimum(w0, w1), w2) > -.04
        if not m.any(): continue
        W = np.stack([w0, w1, w2], -1)[m]; sl = (slice(y0, y0 + X.shape[0]), slice(x0, x0 + X.shape[1])); Pm[sl][m] = W @ p; Nm[sl][m] = W @ n; ok[sl] |= m
    return Pm, Nm, ok

# ---------------------------------------------------------------- noise and scans
def fb(n, seed, lo=2, hi=256, p=1.0):
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((n, n))); k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)); k[0, 0] = 1
    a = np.fft.ifft2(f * np.where((k >= lo) & (k <= hi), k ** -p, 0)).real; return (a - a.mean()) / a.std()
def nq(N, u, v, pu, pv=None): pv = pv or pu; return map_coordinates(N, [(v / pv * 1024) % 1024, (u / pu * 1024) % 1024], order=1, mode='grid-wrap')
def tx(a, u, v, m=1.0): return np.stack([map_coordinates(SC[a][..., k], [(-v / m * 1024) % 1024, (u / m * 1024) % 1024], order=1, mode='grid-wrap') for k in range(3)], -1)
def noise():
    global NZ, SM, FN, SC
    SM = [fb(1024, 20 + i, 2, 10, 1.1) for i in range(6)]
    NZ = [fb(1024, i, 2, 300, 1.75) for i in range(6)]; FN = fb(1024, 40, 20, 300, .6)
    scan = lambda a: np.asarray(Image.open(ph.texture(a, '1k')['diff']).convert('RGB').resize((1024, 1024)), np.float32) / 255
    SC = {a: scan(a) for a in ('rust_coarse_01', 'rusty_metal_04', 'weathered_planks', 'metal_plate_02')}
def nz(i, u, v, per=2., pv=None): return nq(NZ[i % 6], u, v, per, pv)

def sm(i, u, v, per=2., pv=None): return nq(SM[i % 6], u, v, per, pv)

class Cv:
    def __init__(s, name, Pm, Nm, ok):
        c = CH[name]; x, y, w, h = c['px']; p = c['pad']; s.c, s.name, s.w, s.H, s.mat = c, name, c['w'], c['h'], c['mat']; sl = (slice(y, y + h), slice(x, x + w))
        s.U, s.V = np.meshgrid((np.arange(w) + .5 - p) / c['ru'], (h - p - np.arange(h) - .5) / c['rv']); o = ok[sl]; P, N = Pm[sl], Nm[sl]
        if not o.all() and o.any(): i = distance_transform_edt(~o, return_distances=False, return_indices=True); P, N = P[tuple(i)], N[tuple(i)]
        s.X, s.Y, s.Z = P[..., 0], P[..., 1], P[..., 2]; s.nx, s.ny, s.nz = N[..., 0], N[..., 1], N[..., 2]; z = lambda v=0.: np.full(s.U.shape, float(v))
        s.h = z(); s.tone = z(1); s.tint = np.ones(s.U.shape + (3,)); s.red = z(); s.wear = z(); s.rust = z(); s.oil = z(); s.void = z(); s.steel = z(); s.glow = np.zeros(s.U.shape + (3,)); s.glass = z(); s.mud = z(); s.dust = z(1); s.over = []
        s.rnd = np.random.default_rng(sum(map(ord, name)) * 7); s.o = s.rnd.random(2) * 9
    def m(s, a, a0, a1, b, b0, b1, k=.004): return np.clip(np.minimum((a1 - a0) / 2 - abs(a - (a0 + a1) / 2), (b1 - b0) / 2 - abs(b - (b0 + b1) / 2)) / k + .5, 0, 1)
    def ln(s, a, at, w=.003, k=.002): return np.clip((w - abs(a - at)) / k + .5, 0, 1)
    def bolt(s, a, b, P, r=.014, h=.008, on=1.):
        for p, q in P: d = np.hypot(a - p, b - q) / r; s.h += h * np.sqrt(np.clip(1 - d * d, 0, 1)) * on; s.rust += np.exp(-((d - 1.15) / .3) ** 2) * s.rnd.random() * .6 * on; s.wear += .25 * (d < 1) * on
    def dings(s, n, r=(.010, .035), a=.16):
        for _ in range(n): u, v, q = s.rnd.random() * s.w, s.rnd.random() * s.H, s.rnd.uniform(*r); d = np.hypot(s.U - u, (s.V - v) * s.rnd.uniform(.6, 1.4)) / q; s.h += -q * a * np.exp(-d * d * 1.6) + q * .05 * np.exp(-((d - 1.25) / .3) ** 2); s.wear += .5 * ss(1., .4, d)
    def planks(s, a, along, cuts, gap=.004, nails=()):
        """boards side by side across coordinate a, each its own tone; dark gaps, nails at given places along"""
        e = [-9.] + list(cuts) + [9.]
        for i in range(len(e) - 1): m = (a >= e[i]) & (a < e[i + 1]); s.tone *= np.where(m, 1 + s.rnd.normal(0, .10), 1); s.h += np.where(m, s.rnd.normal(0, .0015), 0)
        for q in cuts: g = s.ln(a, q, gap / 2, .003); s.h -= .008 * g; s.void = np.maximum(s.void, .85 * g)
        for x in nails:
            for q0, q1 in zip([None] + list(cuts), list(cuts) + [None]):
                for q in ((q1 if q1 is not None else q0) + (-.03 if q1 is not None else .03),) + ((q0 + .03,) if q0 is not None and q1 is not None else ()): s.bolt(a, along, [(q + s.rnd.normal(0, .004), x + s.rnd.normal(0, .005))], .007, .0025); s.rust += .7 * np.exp(-(np.hypot(a - q, (along - x)) / .018) ** 2)

# ---------------------------------------------------------------- painters: named by the chart's stem
def p_rail(c):
    S = abs(c.nx) > .7; c.h -= .014 * S * c.m(c.Z, -9, 1.7, c.Y, .758, .842, .004); c.bolt(c.Z, c.Y, [(z + d, y) for z in (-2.22, -1.90, -1.35, -.79, -.32, .3, .9, 1.16) for d in (-.03, .03) for y in (.775, .825)], .012, .008, S); c.rust += .15; c.dings(8)
def leaves(c, base):
    q = 0 if c.Z.mean() > 0 else 1; zc, yc, half, ye = ((ZF, .485, .545, .635), (ZR, .525, .60, .70))[q]; f = yc + (ye - yc) * ((c.Z - zc) / half) ** 2; d = (f - c.Y + .010); t = (d / .0125) % 1; S = abs(c.nx) > .7
    c.h -= .004 * S * ss(.16, .05, np.minimum(t, 1 - t)); c.void = np.maximum(c.void, .6 * S * ss(.14, .05, np.minimum(t, 1 - t))); c.oil += .35 * ss(-.5, 1, nz(1, c.U, c.V, .7)); c.rust += .3; c.steel += .25 * ss(.2, 1.4, nz(2, c.U, c.V, .3)); c.mud += .15
    for e in (-.36, .36): c.h += .006 * c.m(c.Z, zc + e - .014, zc + e + .014, c.Y, -9, 9)
def p_spring(c): leaves(c, 0)
p_springlp = p_springrp = p_springl = p_springr = p_spring
def p_gearbox(c): c.oil += .9 * ss(-.8, .6, nz(1, c.U, c.V, .8)); c.bolt(c.X, c.Y, [(.15 * math.cos(a), .66 + .12 * math.sin(a)) for a in np.arange(8) * .785], .012, .01, abs(c.nz) > .6); c.h += .01 * (abs(c.Y - .66) < .012) * (abs(c.nx) > .5); c.rust += .1
def p_sump(c): p_gearbox(c); c.oil += .5 * ss(.2, 1.2, nz(3, c.U, c.V, .5)); c.h += .006 * (abs(c.Z * 9 % 1 - .5) < .12) * (c.ny < -.5)
def p_diff(c): a = np.arctan2(c.Y - RR_, c.Z - ZR); c.bolt(c.X * 3, a, [(x * 3, t) for x in (-.07, .07) for t in np.arange(-3, 3.2, .628)], .05, .008); c.oil += .45 * np.exp(-(c.X / .25) ** 2); c.rust += .25; c.mud += .2
def p_exh(c): c.rust += .9; c.steel += .1; c.tone *= .8
p_exht = p_muff = p_exh
def p_shaft(c): c.oil += .4; c.steel += .25
def wheelpos(c): q = c.Z.mean() > 0; yc, zc, R = (RF, ZF, RF) if q else (RR_, ZR, RR_); return np.hypot(c.Y - yc, c.Z - zc), np.arctan2(c.Z - zc, c.Y - yc), R
def p_tyre(c):
    r, a, R = wheelpos(c); s = a * R; side = abs(c.nx) > .55; n3 = nq(FN, c.U, c.V, .5); wood = ss(R - .064, R - .067, r); steel = ss(R - .050, R - .053, r) * (1 - wood)
    c.over += [('pwood', wood), ('iron', steel)]; c.h += -.006 * steel - .002 * wood; c.steel += .35 * steel; c.rust += .4 * steel
    tr = (1 - wood) * (1 - steel); c.h += tr * (.0016 * nz(1, c.U, c.V, .25) + .001 * n3)
    for i in range(26):          # chunks and cracks out of the solid rubber
        t, x, w = c.rnd.uniform(-3.14, 3.14), c.rnd.choice([-1, 1]) * c.rnd.uniform(.012, .05), c.rnd.uniform(.006, .02); d = np.hypot((((a - t + math.pi) % (2 * math.pi)) - math.pi) * R / 1.6, (c.X - c.X.mean() - x)) / w; c.h -= .006 * tr * ss(1.1, .5, d + .2 * n3)
    for t in np.arange(-math.pi, math.pi, math.pi / 5) + .11: c.h -= .004 * wood * c.ln(((a - t + .3) % (2 * math.pi)) * R, .2, .0015); c.tone *= 1 + wood * .0
    c.bolt(s, r, [((t) * R, R - .09) for t in np.arange(-2.9, 3.2, math.pi / 5)], .011, .007, wood * side); c.wear += .10 * wood; c.mud += .31 + .16 * ss(-.4, 1.2, nz(2, c.U, c.V, .8)) + .12 * tr * (~side); c.tone *= 1 + .10 * nz(3, c.U, c.V, .9)
p_tyrei = p_tyre
def p_spoke(c): r, a, R = wheelpos(c); c.mud += .25 + .4 * ss(.2, .34, r); c.wear += .12 + .1 * c.rnd.random(); c.tone *= 1 + c.rnd.normal(0, .08); c.oil += .5 * ss(.14, .08, r)
def p_hub(c): r, a, R = wheelpos(c); c.bolt(r * np.cos(a), r * np.sin(a), [(.066 * math.cos(t), .066 * math.sin(t)) for t in np.arange(8) * math.pi / 4], .010, .009, abs(c.nx) > .6); c.oil += .9 * ss(-.6, .5, nz(1, c.U, c.V, .3)); c.mud += .15; c.over += [('brass', ss(.047, .043, r) * (abs(c.nx) > .6))]
def p_drum(c): c.rust += .6; c.mud += .35; c.steel += .15
def p_wing(c):
    x = abs(c.X); c.h += .007 * np.sqrt(np.clip(1 - ((x - .925) / .010) ** 2, 0, 1)) + .006 * np.sqrt(np.clip(1 - ((x - .600) / .008) ** 2, 0, 1)); c.h += .0045 * sm(1, c.U + c.o[0], c.V, 2.6)
    c.dings(5, (.015, .06), .11); c.bolt(x, c.Z, [(q, z) for z in (2.02, 1.30) for q in (.64, .74, .83)], .011, .006); c.wear += .28 * ss(.90, .935, x) + .16 * ss(.9, 1.8, nz(3, c.U, c.V, .9)); c.mud += .45 * ss(.72, .52, c.Y) + .12 * ss(2.12, 2.23, c.Z); c.rust += .5 * ss(.02, .0, abs(x - .915)) * ss(-.2, 1, nz(4, c.U, c.V, .4)); c.dust *= 1.15
    t = c.m(c.Z, 1.30, 1.55, x, .66, .80, .10) * (c.X > 0); c.steel += .28 * t         # where a boot climbs up
def p_wingu(c): c.mud += .85; c.rust += .4; c.h += .003 * sm(1, c.U, c.V, 1.6)
def p_board(c):
    x = abs(c.X); up = c.ny > .7; c.h += .0020 * nq(NZ[1], c.Z, x, 1.8, .06); c.planks(np.where(up | (c.ny < -.7), x, 9), c.Z, [.71, .83], .006, (-.60, -.1, .45, .84))
    for z0, z1 in ((.50, .84),): m = up * c.m(c.Z, z0, z1, x, .66, .925, .003); c.over += [('iron', m)]; g = np.maximum(ss(.75, .95, np.cos((c.Z + x) * 2 * math.pi / .045)), ss(.75, .95, np.cos((c.Z - x) * 2 * math.pi / .045))); c.h += m * (.003 + .002 * g); c.steel += m * (.45 * g + .35 * ss(-.5, 1, nz(1, c.U, c.V, .5)))
    e = c.m(x, .925, .95, c.Y, -9, 9, .003); c.over += [('iron', e)]; c.steel += .4 * e; c.rust += .35 * e; c.wear += .4; c.mud += .30 * up * ss(-.4, 1, nz(2, c.U, c.V, .7)) + .75 * (c.ny < -.7) + .3 * (abs(c.ny) < .5)
def p_tool(c):
    f = c.nx < -.7; c.h += .0015 * nq(NZ[1], c.Z, c.Y, 1.6, .05); c.planks(np.where(abs(c.ny) < .5, c.Y, 9), c.Z, [.632], .004)
    for z in (-.33, .21): m = c.m(c.Z, z - .022, z + .022, c.Y, 0, 9, .002) * (abs(c.ny) < .5); c.over += [('iron', m)]; c.h += .004 * m; c.bolt(c.Z, c.Y, [(z, .56), (z, .60), (z, .67), (z, .71)], .007, .004, f)
    m = f * c.m(c.Z, -.085, -.035, c.Y, .66, .78, .002); c.over += [('iron', m)]; c.h += .006 * m; c.steel += .4 * m; c.wear += .15; c.mud += .3 * ss(.64, .54, c.Y)
def p_toollid(c): c.wear += .22; c.h += .0015 * nq(NZ[1], c.Z, c.X, 1.6, .05); [c.over.append(('iron', c.m(c.Z, z - .022, z + .022, c.X, -9, 9, .002))) for z in (-.33, .21)]; c.dust *= 1.1
def p_can(c):
    b = abs(c.nx) > .7; z, y = c.Z - .18, c.Y - .70; c.tone *= .80; c.tint *= A([1.02, 1.0, .92])
    for s in (1, -1): d = abs(z * .72 + s * y * .69); c.h += .007 * b * ss(.020, .008, d) * c.m(z, -.115, .115, y, -.125, .125, .01)
    c.h -= .004 * b * c.ln(np.maximum(abs(z) / .135, abs(y) / .145), 1, .03, .02); c.dings(6); c.wear += .22 * (c.Y > .84) + .12; c.oil += .5 * ss(.10, .0, abs(z - .09)) * ss(-.3, .8, nz(1, c.U, c.V, .3)); c.rust += .3 * ss(.60, .54, c.Y)
def p_canst(c): c.wear += .2
def p_radsh(c):
    c.wear += .02; c.h += .0016 * sm(1, c.U, c.V, 2.); c.dings(9, (.008, .025)); c.wear += .15; c.oil += .15; c.dust *= .8; c.mud += .25 * ss(.95, .75, c.Y); c.rust += .12 * ss(.2, .9, nz(2, c.U, c.V, .4))
def p_tank(c): c.h += .001 * sm(1, c.U, c.V, 1.5); c.bolt(c.X, c.Y, [(x, 1.258) for x in np.linspace(-.26, .26, 9)], .007, .004); c.h += .006 * c.m(c.X, -.10, .10, c.Y, 1.29, 1.345, .006)  # a blank cast boss, no name on it
def p_core(c):
    x, y = c.X, c.Y; t = abs((x / .026) % 1 - .5) * 2; f = abs((y / .009) % 1 - .5) * 2; c.h += .005 * np.sqrt(np.clip(1 - t * t * 1.6, 0, 1)) + .0012 * f; c.void = .75 * ss(.70, .95, t); c.mud += .45 * ss(-.2, 1.2, nz(2, x, y, .7) + 1.2 * ss(1.1, .8, y)); c.tone *= 1 + .25 * nz(1, x, y, .3) * .5
    for i in range(7): px, py = c.rnd.uniform(-.25, .25), c.rnd.uniform(.8, 1.2); c.tone *= 1 + .5 * ss(.03, .01, np.hypot(x - px, (y - py) * 1.5))
    for q in (.93, 1.08): c.h += .008 * c.ln(y, q, .006); c.void *= 1 - c.ln(y, q, .007)
def p_crank(c): c.steel += .5 * (c.Z > 2.36); c.oil += .3; c.rust += .25; c.over += [('wood', ss(2.40, 2.405, c.Z))]
def p_bonnet(c):
    S = abs(c.nx) > .8; y, z = c.Y, c.Z; t = (z - 1.24) / .047; k = np.floor(t); fr = t - k; on = S * c.m(z, 1.24, 1.24 + 14 * .047, y, .925, 1.135, .004)      # pressed louvres
    c.h += on * (.011 * ss(.10, .24, fr) * ss(1.0, .55, fr)); c.void = np.maximum(c.void, on * .92 * ss(.02, .06, fr) * ss(.17, .13, fr)); c.rust += .45 * on * ss(.0, .05, fr) * ss(.35, .2, fr)
    c.h += .006 * S * (c.m(z, 1.15, 1.97, y, .855, .885, .006) + c.m(z, 1.15, 1.97, y, 1.17, 1.195, .006)); c.h += .008 * np.sqrt(np.clip(1 - (c.X / .010) ** 2, 0, 1)) * (c.ny > .5); c.void = np.maximum(c.void, .6 * c.ln(abs(c.X), .013, .0012, .0015) * (c.ny > .5) + .5 * c.ln((abs(c.X) / .012) * 0 + (z / .06) % 1, .5, .02, .02) * (abs(c.X) < .010) * (c.ny > .5))
    c.bolt(z, y, [(zz, yy) for zz in (1.135, 1.985) for yy in np.arange(.87, 1.24, .072)], .008, .005, S); c.bolt(z, c.X, [(zz, x) for zz in (1.135, 1.985) for x in (-.27, -.14, -.05, .05, .14, .27)], .008, .005, ~S)
    c.h += .006 * sm(1, c.U + c.o[0], c.V, 1.5); c.dings(9, (.012, .05)); c.oil += .8 * S * ss(.93, .85, y) * ss(-.6, .8, nz(3, z, y, .5)) + .3 * on * ss(.5, 1.4, nz(4, z, y, .5, .9)); c.wear += .22 * ss(.05, .0, abs(z - 1.55)) * S * ss(.15, .0, abs(y - 1.09)) + .18 * ss(.8, 1.7, nz(5, c.U, c.V, 1.))
    c.tone *= np.where(c.X > 0, 1.05, .96); c.tint *= np.where((S & (c.X < 0))[..., None], A([1.05, 1.0, .93]), 1)              # one side panel came off another wagon
def p_dash(c): c.wear += .30; c.h += .001 * nz(1, c.U, c.V, .3)
def p_dash_(c):
    f = c.nz > 0; c.h += .005 * sm(1, c.U + c.o[0], c.V, 1.4); c.dings(7, (.012, .04)); c.wear += .20 * ss(1.44, 1.53, c.Y) + .10 * ss(.8, 1.7, nz(4, c.U, c.V, .8)); e = np.maximum(abs(c.X) / .675, 0)
    for y0, y1 in ((.80, .85), (1.24, 1.275)): m = c.m(c.Y, y0, y1, c.X, -.66, .66, .002); c.h += .007 * m; c.bolt(c.X, c.Y, [(x, (y0 + y1) / 2) for x in np.linspace(-.62, .62, 11)], .008, .005)
    for x in (-.645, .645): c.bolt(c.X, c.Y, [(x, y) for y in np.arange(.90, 1.4, .09)], .008, .005)
    c.void = np.maximum(c.void, .55 * c.ln(abs(c.X), .0, .0015) * (c.Y > 1.275)); c.mud += .22 * f * ss(1.0, .80, c.Y)
def p_floor(c): c.planks(c.X, c.Z, [-.44, -.22, .0, .22, .44], .006, (.2, .98)); c.mud += .5 * ss(-.6, .8, nz(1, c.U, c.V, .7)); c.oil += .3; c.wear += .3
def p_cabs(c): c.wear += .35
def p_cabs_(c):
    c.h += .004 * sm(1, c.U + c.o[0], c.V, 1.2); c.dings(6, (.012, .04)); c.h += .006 * c.m(c.Z, .20, .96, c.Y, .875, 1.045, .010); c.wear += .10 + .16 * ss(1.02, 1.09, c.Y); c.mud += .20 * ss(1.0, .80, c.Y); c.bolt(c.Z, c.Y, [(z, .825) for z in np.arange(.17, 1.05, .11)] + [(1.045, y) for y in np.arange(.9, 1.35, .09)], .008, .005)
def p_cush(c):
    x, z = c.X, c.Z; up = c.ny > .5; c.tone *= 1 + .06 * nz(1, c.U, c.V, .4)
    b = sum(np.exp(-(np.hypot(x - q, z - w) / .035) ** 2) for q in (-.55, -.33, -.10, .12, .33, .54) for w in (.28, .47)); c.h -= .010 * up * b; c.h += .004 * sm(2, c.U, c.V, 1.2); c.void = np.maximum(c.void, .5 * up * ss(.55, .8, b))
    c.wear += .35 * up * np.exp(-((x + .3) / .2) ** 2 - ((z - .45) / .16) ** 2) + .1
    t = c.m(x + .4 * (z - .4), .24, .37, z, .37, .43, .012); t = t * ss(.2, .5, t + .25 * nq(FN, c.U, c.V, .4)); c.over += [('sack', t)]; c.h -= .004 * t; c.dust *= .7
def p_back(c): c.h += .0014 * nq(NZ[1], c.X, c.Y, 1.8, .05); c.wear += .28 + .3 * np.exp(-((c.X + .3) / .2) ** 2); c.bolt(c.X, c.Y, [(x, c.Y.mean() + d) for x in (-.55, 0, .55) for d in (-.04, .04)], .009, .005, c.nz > .6)
def p_swheel(c): c.wear += .4; c.oil += .3; c.dust *= .3; c.tone *= .7
def p_lever(c): c.steel += .75 * ss(1.2, 1.3, c.Y) + .2; c.oil += .3; c.dust *= .5
def p_horn(c): c.wear += .2
def p_lamp(c): c.wear += .2 + .3 * ss(-.2, 1., nz(1, c.U, c.V, .4)); c.dings(5, (.008, .02)); c.bolt(c.U, c.V, [], .01)
def p_lens_(c):
    cx, cy = (c.X.min() + c.X.max()) / 2, (c.Y.min() + c.Y.max()) / 2; x, y = (c.X - cx) / .104, (c.Y - cy) / .104; r = np.hypot(x, y); left = cx > 0; c.glass[:] = 1; h = np.hypot(x - .05, y + .10)
    L = .20 + .55 * np.exp(-(h / .55) ** 2) + 1.2 * np.exp(-(h / .20) ** 2); L *= .84 + .16 * np.cos(r * 5 * 2 * math.pi); L *= ss(1.0, .93, r); L *= 1 - .5 * ss(.2, 1.4, nz(1, c.X, c.Y, .25) - .9 * y) ; L *= 1. if left else .62
    if not left: a = np.arctan2(y - .3, x + .35); [L.__imul__(1 - .7 * ss(.035, .01, abs(np.sin((a - t) / 1)) * np.hypot(x + .35, y - .3)) * (np.cos(a - t) > 0)) for t in (.3, 1.9, 3.6, 5.0)]
    t = np.clip(L / 1.4, 0, 1)[..., None]; c.glow = (A([1., .42, .10]) * (1 - t) + A([1., .80, .46]) * t) * np.clip(L, 0, 1.1)[..., None]
def p_sill(c): S = abs(c.nx) > .7; c.h -= .010 * S * c.m(c.Y, .972, 1.028, c.Z, -9, 9, .004); c.dings(8); c.wear += .15; c.rust += .2; c.bolt(c.Z, c.Y, [(z, 1.0) for z in np.arange(-2.3, .1, .29)], .012, .008, S); c.mud += .25
def p_rsill(c): c.dings(6); c.wear += .35; c.rust += .25; c.bolt(c.X, c.Y, [(x, 1.0) for x in np.arange(-.84, .9, .28)], .012, .008); c.mud += .2
def board_(c, a, lohi):
    c.h += .0022 * nq(NZ[1], a, c.Y + c.nx * .1, 1.8, .055) + .001 * nq(NZ[2], a, c.Y, 1.2, .02); c.tone *= 1 + c.rnd.normal(0, .07)
    for i in range(3):       # splits running in from an end
        q, w = c.rnd.uniform(c.Y.min() + .02, c.Y.max() - .02), c.rnd.uniform(.1, .5); e = a.min() if i % 2 else a.max(); d = abs(a - e); g = c.ln(c.Y + .006 * np.sin(a * 9 + i), q, .0014, .002) * ss(w, w * .5, d); c.h -= .005 * g; c.void = np.maximum(c.void, .7 * g)
    e = np.minimum(a - a.min(), a.max() - a); c.wear += .35 * ss(.10, .0, e) + .06 + .12 * c.rnd.random()
def p_sbl(c):
    board_(c, c.Z, 0); out = c.nx * np.sign(c.X.mean()) > .6; y = (c.Y.min() + c.Y.max()) / 2; top = c.Y.max() > 1.4
    for z in (-2.34, -1.74, -1.13, -.52, .04): c.bolt(c.Z, c.Y, [(z, y - .03), (z, y + .03)], .010, .005, ~out); c.wear += .22 * ss(.05, .02, abs(c.Z - z)) * out; c.rust += .5 * ss(.045, .028, abs(c.Z - z)) * ss(-.2, 1, nz(2, c.U, c.V, .3)) * out
    if top: c.wear += .35 * (c.ny > .6)
    if '1' in c.name: c.red += out * c.m(c.Z, -.485, .02, c.Y, 0, 9, .003)
    c.mud += .22 * ss(1.2, 1.05, c.Y); c.h -= .010 * out * c.m(c.Z, c.rnd.uniform(-2, -1), 9, c.Y, y + .02, y + .024, .003) * 0
p_sbr = p_sbl
def p_tail(c):
    board_(c, c.X, 0); c.red += ('0' in c.name) * (c.nz < -.5) * 1.; c.bolt(c.X, c.Y, [(x + d, c.Y.mean()) for x in (-.62, .60) for d in (-.0,)], .011, .007); c.wear += .12; c.mud += .3 * ss(.80, .58, c.Y)
    for x in (-.93, .93): m = (abs(c.nz) > .6) * ss(.035, .03, abs(c.X - x)); c.over += [('iron', m)]; c.h += .004 * m
def p_stake(c): c.rust += .35; c.wear += .25; c.steel += .15 * ss(1.40, 1.47, c.Y); c.bolt(c.Z - c.Z.mean(), c.Y, [(0, y) for y in (1.0, 1.08, 1.14, 1.22, 1.28, 1.36, 1.43)], .011, .007); c.dings(2)
def p_head(c): c.planks(c.Y, c.X, [1.18, 1.32], .005); c.wear += .2
def p_bedt(c): c.planks(c.X, c.Z, np.arange(-.80, .9, .16), .006); c.wear += .3; c.mud += .2
def p_bedu(c): c.planks(c.X, c.Z, np.arange(-.80, .9, .16), .006); c.mud += .45 * ss(.9, .1, abs(c.Z - ZR) + .3 * abs(abs(c.X) - .8)) + .15; c.oil += .15 * ss(.4, 0, abs(c.X))
def p_cross(c): c.mud += .35; c.h += .002 * nq(NZ[1], c.X, c.Y, 1.8, .06)
def p_tlamp(c):
    f = c.nz < -.8; r = np.hypot(c.X - c.X[f].mean(), c.Y - (c.Y[f].mean() + .003)) if f.any() else c.X * 0 + 1; q = f * ss(.040, .036, r); c.glass = q; L = (.40 + .7 * np.exp(-(r / .016) ** 2)) * (.8 + .2 * np.cos(r / .036 * 4 * 2 * math.pi)); c.glow = (A([1., .035, .015]) * np.clip(L, 0, 1)[..., None] + np.clip(L - .85, 0, .4)[..., None] * A([0, .8, .4])) * q[..., None]; c.tone *= .7; c.wear += .25
def p_tilt(c):
    G = CL['h']; nu, nv = G.shape; iu = (c.w - c.U if TFLIP else c.U) / c.w * (nu - 1); jv = c.V / c.H * (nv - 1); c.h += np.clip(map_coordinates(G, [iu, jv], order=3, mode='nearest'), -.05, .05) * .85
    z, s = c.Z, c.V * ARC / c.H; e = np.minimum(s, ARC - s); r = c.rnd
    for i, q in enumerate((-1.655, -.70)): w = q + .006 * np.sin(s * 5 + i); m = ss(.019, .016, abs(z - w)); c.h += .0022 * m; c.tone *= 1 - .07 * m; [c.h.__isub__(.002 * ss(.0035, .001, abs(z - w - d)) * (np.sin(s * 2 * math.pi / .011) > -.3)) for d in (-.013, .013)]; c.tone *= np.where(z > w, 1 + (-.07, .05)[i], 1); c.tone *= 1 - .16 * ss(.006, .0, abs(z - w - .020))
    hem = ss(.052, .049, np.minimum(e, z - z.min())); c.h += .0025 * hem; c.tone *= 1 - .05 * hem
    for t in TIES:          # eyelets, with the pull that comes out of them
        d = np.hypot(z - t, e - .030); c.over += [('iron', ss(.021, .018, d))]; c.h += .003 * ss(.022, .018, d); c.void = np.maximum(c.void, ss(.011, .008, d)); b = np.arctan2(z - t, e + .02); c.h += .0045 * np.cos(b * 11 + 3 * t) * np.exp(-d / .16) * ss(.02, .05, d); c.rust += .8 * np.exp(-((d - .024) / .012) ** 2)
    P = [(-1.95, .62, .30, .22, .06, 1.17, (1.04, 1., .90)), (-1.10, 2.62, .24, .34, -.09, .80, (.96, 1., 1.0)), (-.36, 1.02, .20, .17, .12, 1.12, (1.08, .98, .84)), (-2.12, 2.35, .19, .24, .03, .88, (1.03, 1., .92)), (-.30, 2.05, .30, .16, -.05, 1.10, (1., 1.02, .98))]
    for pz, ps, w, l, a, t, ti in P:
        x, y = (z - pz) * math.cos(a) + (s - ps) * math.sin(a), -(z - pz) * math.sin(a) + (s - ps) * math.cos(a); wob = .004 * np.sin(y * 31 + pz * 9) + .004 * np.sin(x * 27); m = c.m(x + wob, -w / 2, w / 2, y + wob, -l / 2, l / 2, .003); c.h += .0025 * m + .0018 * m * nz(1, c.U, c.V, .3); c.tone *= 1 + (t - 1) * m; c.tint = c.tint * (1 + (A(ti) - 1) * m[..., None])
        i = np.minimum(w / 2 - abs(x + wob), l / 2 - abs(y + wob)); st = ss(.0035, .001, abs(i - .012)) * (np.sin((x + y) * 2 * math.pi / .016) > -.2); c.h -= .002 * st; c.tone *= 1 - .35 * st; c.tone *= 1 - .22 * ss(.006, .0, -i) * (i < 0)
    x, y = z + 1.22, s - 1.32; q = np.hypot(x + .3 * y, y / 2.6) / .022; c.void = np.maximum(c.void, .95 * ss(1.1, .8, q + .15 * nq(FN, c.U, c.V, .3))); c.h += .003 * np.exp(-((q - 1.3) / .35) ** 2)      # a small tear
    for hz in HOOP: c.tone *= 1 + .10 * np.exp(-((z - hz) / .018) ** 2) * ss(-.4, .8, nz(3, z, s, .5)) - .10 * np.exp(-((abs(z - hz) - .035) / .02) ** 2)
    for i in range(7):      # tide marks where rain stood and dried
        a, b, q = r.uniform(-2.2, 0), r.uniform(.5, ARC - .5), r.uniform(.10, .30); d = np.hypot(z - a, (s - b) * .8) + .035 * nz(2, z + i, s, .9); c.tone *= 1 - .09 * ss(q, q - .05, d) - .13 * np.exp(-((d - q) / .010) ** 2)
    c.tone *= 1 - .16 * ss(.5, .0, e) * (1 + .4 * nz(4, z, s, .3, 1.6)); c.mud += .30 * ss(.34, .0, e) * ss(-.4, 1.2, nz(5, z, s, .5)); c.tone *= 1 - .22 * ss(.4, 1.8, nz(0, z, s, .22, 2.6)) * ss(1.7, .5, e); c.tone *= 1 + .06 * nz(1, z, s, 1.1)
def p_tilti(c): c.tone *= .72; c.dust *= .3; c.h += .006 * sm(1, c.U, c.V, 2.4)
def p_tiltfi(c): c.tone *= .7; c.dust *= .3
def p_tiltf(c): c.h += .006 * sm(1, c.X, c.Y, 3.2, 5.) + .0012 * nz(2, c.X, c.Y, .9, 2.); c.tone *= .92 - .2 * ss(1.75, 1.4, c.Y); c.h += .003 * c.ln(c.X, .28, .02); c.tone *= 1 - .3 * c.ln(c.X, .30, .003)
def p_roll(c): c.h += .012 * np.sin(c.V / c.H * 2 * math.pi * 3 + c.U * 5 + nz(1, c.U, c.V, .5)) + .0015 * nz(2, c.U, c.V, .5); c.tone *= .95; [c.over.append(('rope', c.ln(c.U, q * c.w, .010))) or c.h.__iadd__(-.012 * ss(.05, .0, abs(c.U - q * c.w)) + .010 * c.ln(c.U, q * c.w, .010)) for q in (.07, .3, .52, .74, .93)]
def p_rope(c): c.h += .0025 * np.sin(c.U / .020 * 2 * math.pi + c.V / c.H * 2 * math.pi * 2)
p_over = p_rope
def p_hoop(c): c.wear += .3; c.h += .001 * nq(NZ[1], c.U, c.V, 1.8, .05)
def p_chain(c): t = c.U / .034 % 1; c.void = .8 * ss(.10, .05, np.minimum(t, 1 - t)); c.h += .006 * np.sin(t * math.pi) + .003 * np.cos(c.V / c.H * 4 * math.pi + math.pi * np.floor(c.U / .034)); c.steel += .3; c.rust += .4
def p_crate(c):
    a = np.where(abs(c.ny) > .7, c.Z, c.Y); al = np.where(abs(c.nx) > .7, c.Z, c.X); y0 = c.Y.min(); H = c.Y.max() - y0; cuts = [y0 + H * t for t in (.33, .665)]; k = abs(c.ny) < .5
    c.h += .002 * nq(NZ[1], al, a, 1.8, .05); c.planks(np.where(k, a, 9), al, cuts, .006); z0 = (c.Z.min() + c.Z.max()) / 2; c.planks(np.where(k, 9, a), al, [z0 - .08, z0 + .08], .006); c.wear += .2
def p_cbat(c): c.h += .0015 * nq(NZ[1], c.Y, c.X, 1.8, .05); c.bolt(c.X - c.X.mean(), c.Y, [(d, y) for y in (1.09, 1.18, 1.25, 1.33, 1.41) for d in (-.015, .015)], .006, .002, c.nz < -.5); c.wear += .2; c.tone *= 1.08
def p_sack(c):
    c.h += .008 * sm(1, c.U + c.o[0], c.V, 1.5) + .0012 * nz(2, c.U, c.V + c.o[1], .5); g = ss(.16, .0, np.minimum(c.U, c.w - c.U)); c.h += .010 * g * np.sin(c.V * 2 * math.pi / .055 + nz(1, c.U, c.V, .3)); v = c.H * .27; c.h += .004 * ss(.012, .004, abs(c.V - v)) - .004 * ss(.003, .001, abs(c.V - v - .014)); c.tone *= 1 + c.rnd.normal(0, .09) + .08 * nz(3, c.U, c.V, .6); c.h += .0006 * (np.sin(c.U * 2 * math.pi / .009) + np.sin(c.V * 2 * math.pi / .009)); c.tone *= 1 - .20 * ss(.3, 1.5, nz(4, c.U, c.V, .7)); c.mud += .12
def p_catch(c): c.steel += .4; c.wear += .3
def p_axlef(c): c.mud += .35; c.rust += .2; c.oil += .3 * ss(.55, .70, abs(c.X))
def p_brkl(c): c.mud += .3; c.rust += .3
p_brkr = p_brkl

# ---------------------------------------------------------------- what things are made of, and the road on top
def finish(c, ao):
    C = c.c; U, V = c.U + c.o[0], c.V + c.o[1]; dn = (C['ru'], C['rv']); n1, n2, n3 = nz(0, U, V, 3.1), nz(1, U, V, 1.1), nq(FN, U, V, .8); one = np.ones(U.shape + (3,)); mix = lambda a, b, m: a * (1 - m[..., None]) + b * m[..., None]
    G = lambda a, m: gaussian_filter(a, (max(.6, m * dn[1]), max(.6, m * dn[0])))
    # real edges of the part: rounded, nicked, first to lose their paint
    d = np.full(U.shape, 1.)
    if '#' in c.name:
        for x0, w, h, *_ in C['cap']: d = np.where((c.U >= x0 - .005) & (c.U < x0 + w + .005), np.minimum(np.minimum(c.U - x0, x0 + w - c.U), np.minimum(c.V, h - c.V)), d)
    else:
        for e in C['eu']: d = np.minimum(d, abs(c.U - e))
        for e in C['ev']: d = np.minimum(d, abs(c.V - e))
    er = .007 if c.mat in ('pwood', 'wood') else .004; edge = ss(.016, .0, d + .006 * n2 + .003 * n3) if (d < .5).any() else np.zeros_like(U); c.h -= er * .5 * (1 - np.clip(d / er, 0, 1)) ** 2
    if c.mat in ('pwood', 'wood'): c.h -= .006 * ss(1.2, 2.2, nz(3, U, V, .5)) * ss(.02, .0, d)
    hp = c.h - G(c.h, .014); conv, cav = np.clip(hp / .003, 0, 1), np.clip(-hp / .003, 0, 1); occ = np.exp(-np.clip(G(c.h, .03) - c.h, 0, 1) / .016)
    pl = tx('metal_plate_02', U, V, 1.6).mean(-1); pl = pl - pl.mean(); sc = tx('rusty_metal_04', U, V, 1.0); mk = 1 - np.clip((sc[..., 2] - .15) / .45, 0, 1); rt = tx('rust_coarse_01', U, V, 1.2) * A([.96, .93, .90])
    lum = 1 + .035 * n1 + .03 * n2 + .02 * n3; gu, gv = (U, V)
    grain = tx('weathered_planks', V, U, 1.3); gm = grain.mean(-1, keepdims=True); grain = (grain * .40 + gm * .60) * A([.96, .87, .75]) * 1.12; gr = (gm[..., 0] - gm.mean())
    fade = ss(-.8, 2.2, n1 + .5 * n2)
    def mat(k):
        ru = np.zeros_like(U)
        if k in ('paint', 'pwood'):
            wood = k == 'pwood'; col = A([.365, .372, .285]) * (lum * (1 + .5 * pl))[..., None]; col = mix(col, A([.470, .468, .385]) * lum[..., None], .55 * fade)     # olive grey, chalked by sun
            r_ = np.clip(c.red, 0, 1); col = mix(col, A([.40, .090, .065]) * (lum * (1 + .6 * pl))[..., None], r_); col = mix(col, A([.42, .20, .16]) * one, r_ * .35 * fade)
            dr = .50 * edge + .26 * conv + c.wear * .55 + .12 * ss(.6, 2., n1) + .08 * n3 * np.clip(edge + conv, 0, 1) + (.30 * mk + (.45 * gr if wood else 0)) * ss(-.2, 1.6, n1 + .7 * n2 + 1.6 * edge)
            if wood: p = ss(.36, .50, dr); col = mix(col, grain * c.tone[..., None] * .95, p); rough = .74 + .10 * p; metal = 0 * p; col *= (1 + .5 * gr * (1 - p))[..., None]; hh = -.0006 * p
            else:
                pr = ss(.34, .42, dr); ba = np.clip(ss(.52, .64, dr) + ss(.55, .8, c.steel + .12 * n3 + .10 * n2), 0, 1); col = mix(col, A([.33, .215, .165]) * (1 + .1 * n3)[..., None], pr * .85); col = mix(col, A([.40, .385, .355]) * (1 + .12 * n3 + .08 * n2)[..., None], ba * .9); rough = .74 + .05 * n2 + .08 * pr; rough = rough * (1 - ba) + .48 * ba; metal = .75 * ba; hh = -.0004 * pr; ru = .5 * pr * ss(.0, 1.2, n2)
        elif k == 'wood': col = grain * lum[..., None] * .92; rough = .86 + .04 * n3; metal = 0 * lum; hh = .0008 * gr
        elif k == 'iron': b = ss(.45, .8, c.steel + .2 * edge + .12 * n3 + .1 * n2); col = mix(A([.185, .180, .165]) * (lum * (1 + .5 * pl))[..., None], A([.41, .395, .365]) * (1 + .12 * n3)[..., None], b); rough = .70 - .22 * b + .05 * n2; metal = .8 * b + .15; hh = 0 * b; ru = .18 * ss(.2, 1.4, n2 + .4 * n3)
        elif k == 'brass': b = ss(.05, .9, c.wear + .35 * edge + .4 * conv + .06 * n3 + .08 * n2); col = mix(A([.31, .260, .175]) * lum[..., None], A([.56, .455, .285]) * (1 + .08 * n3)[..., None], b * .75); v = ss(1.1, 2.2, nz(4, U, V, .5) + cav); col = mix(col, A([.27, .30, .23]) * one, .35 * v); rough = .62 - .24 * b + .06 * n2; metal = .55 + .35 * b; hh = 0 * b
        elif k == 'rubber': col = A([.215, .205, .190]) * (lum * (1 + .4 * n3 * .3))[..., None]; rough = .92 + 0 * lum; metal = 0 * lum; hh = 0 * lum
        elif k == 'canvas': col = A([.520, .485, .385]) * (lum * (1 + .03 * n3))[..., None]; col = mix(col, A([.625, .600, .510]) * one, .55 * ss(-.8, 1.8, n1 + 1.2 * (c.ny - .5))); rough = .95 + 0 * lum; metal = 0 * lum; hh = .0003 * n3
        elif k == 'sack': col = A([.575, .505, .385]) * (lum * (1 + .05 * n3))[..., None]; rough = .96 + 0 * lum; metal = 0 * lum; hh = .0005 * n3
        elif k == 'rope': col = A([.45, .385, .275]) * lum[..., None]; rough = .95 + 0 * lum; metal = 0 * lum; hh = 0 * lum
        elif k == 'leather': b = ss(.25, .7, c.wear + .2 * edge + .2 * n2 + .1 * n3); col = mix(A([.150, .112, .085]) * lum[..., None], A([.31, .225, .155]) * lum[..., None], b); rough = .62 + .14 * b; metal = 0 * lum; hh = -.0008 * ss(.6, 1.2, abs(nz(2, U, V, .25)))
        elif k == 'core': col = A([.13, .12, .105]) * lum[..., None]; rough = .7 + 0 * lum; metal = .35 + 0 * lum; hh = 0 * lum
        elif k == 'glass': col = A([.20, .16, .11]) * one; rough = .16 + .3 * ss(0, 1.5, n2); metal = 0 * lum; hh = 0 * lum
        return col, np.broadcast_to(rough, U.shape), np.broadcast_to(metal, U.shape), hh, ru
    col, rough, metal, hh, ru = mat(c.mat); c.h = c.h + hh; c.rust = c.rust + ru
    for k, m in c.over:
        if np.max(m) > .01: m = np.clip(np.asarray(m, float), 0, 1); a, b, e, q, ru = mat(k); c.rust = c.rust + ru * m; col = mix(col, a, m); rough = rough * (1 - m) + b * m; metal = metal * (1 - m) + e * m
    col = col * c.tone[..., None] * c.tint if c.mat != 'pwood' else col * (.5 + .5 * c.tone)[..., None] * c.tint
    soft = c.mat in ('canvas', 'sack', 'rope', 'leather', 'rubber', 'glass')
    # rust in seams and what runs from it
    src = np.clip(cav * ss(.2, 1.7, n2 + .6 * n1) * (.6 if not soft and c.mat not in ('wood', 'pwood') else 0) + c.rust * ss(-1., .9, n2 + .4 * n3), 0, 1) * (.35 if c.mat == 'brass' else .8)
    run = np.zeros_like(src); k = math.exp(-1 / (.10 * dn[1])); acc = np.zeros(src.shape[1]); s2 = np.clip(src - .35, 0, 1)
    gy = np.gradient(c.Y, axis=0).mean(); vert = abs(c.ny) < .6
    if abs(gy) > 1e-5:
        for i in (range(src.shape[0]) if gy < 0 else range(src.shape[0] - 1, -1, -1)): acc = np.maximum(acc * k, s2[i]); run[i] = acc
        run = gaussian_filter(run, (0, .6)) * vert * ss(-.3, 1.2, nz(3, U, V, .3, 3.))
    rm = np.clip(src * .85 + run * .5, 0, .92) * (1 - .6 * np.clip(c.oil, 0, 1)); col = mix(col, rt * (1 + .12 * n3)[..., None], rm); rough = rough * (1 - rm) + .88 * rm; metal = metal * (1 - rm)
    col = mix(col, A([.022, .020, .018]) * one, c.void); rough = rough * (1 - c.void) + .95 * c.void; metal = metal * (1 - c.void)
    oil = np.clip(c.oil, 0, 1) * ss(-1.2, .8, n2 + .5 * n3); col = mix(col, col * .36 + A([.018, .014, .010]), oil * .85); rough = rough * (1 - oil) + (.42 + .08 * n3) * oil; metal = metal * (1 - .5 * oil)
    # dust on what faces up and in the corners, then mud from the road
    keep = 1 - c.glass; w3 = .8 * nz(4, c.X + c.Z, c.Y + .7 * c.Z, 2.6) + .25 * nz(5, c.X * 1.7, c.Z + c.Y, .9); up = ss(.15, .95, c.ny) * (.44 + .10 * w3 + .20 * cav); du = np.clip((up + .10 + .18 * (1 - ao) + .22 * (1 - occ) * (1 - .5 * c.void) - .22 * edge + .05 * w3) * c.dust * (1 - .75 * oil), 0, .85) * keep
    col = mix(col, A([.535, .480, .385]) * (1 + .05 * n3)[..., None], du * (.75 if c.mat in ('canvas', 'sack') else 1)); rough = rough * (1 - du) + .94 * du; metal = metal * (1 - du)
    under = ss(-.3, -.9, c.ny); mu = ss(.35, .75, c.mud + .42 * ss(.95, .30, c.Y) + .18 * under * ss(1.1, .7, c.Y) + .11 * w3 + .05 * n3 + .22 * cav - .28 * edge - .25) * keep; c.h = c.h + mu * (.0022 + .0012 * n3)
    splat = ss(2.35, 2.75, nq(FN, U, V, .30) + .75 * ss(1.35, .5, c.Y) + .4 * c.mud) * ss(1.75, 1.0, c.Y) * keep * .7; mu = np.maximum(mu * .93, splat); wet = ss(.4, 1.6, n2 + 1.2 * ss(.5, .1, c.Y) - .5)
    col = mix(col, (A([.435, .365, .275]) * (1 - .30 * wet)[..., None]) * (1 + .10 * n3 + .07 * n2)[..., None], mu); rough = rough * (1 - mu) + (.96 - .10 * wet) * mu; metal = metal * (1 - mu)
    AO = np.clip(occ * (.25 + .75 * ao), 0, 1); col = col * (1 - .45 * (1 - occ) - .24 * (1 - ao))[..., None]; gl = c.glass; rough = rough * (1 - gl) + .22 * gl
    gx, gy = np.gradient(c.h, axis=1) * dn[0], -np.gradient(c.h, axis=0) * dn[1]; q = 1.1; n = np.stack([-gx * q, -gy * q, np.ones_like(gx)], -1); L = np.linalg.norm(n[..., :2], axis=-1, keepdims=True); n[..., :2] *= np.minimum(1, 1.8 / np.maximum(L, 1e-6)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip(col, 0, 1), n, np.stack([AO, np.clip(rough, .2, 1), np.clip(metal, 0, 1)], -1), np.clip(c.glow, 0, 1)

def ao_bake(g):
    """Occlusion between parts on the assembled wagon standing on the ground, baked on the one copy that owns each chart."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = .9
    S = T // 2; img = bpy.data.images.new('ao', S, S, float_buffer=True, is_data=True); mat = bpy.data.materials.new('m'); mat.use_nodes = True; t = mat.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; mat.node_tree.nodes.active = t
    def mesh(ix, nm):
        P = np.concatenate([g.p[i] for i in ix]); me = bpy.data.meshes.new(nm); me.from_pydata(np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist()); uv = np.concatenate([atlas_uv(g.c[i], g.uv[i]) for i in ix]); uv[:, 1] = 1 - uv[:, 1]
        me.uv_layers.new().data.foreach_set('uv', uv.astype(np.float32).ravel()); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); me.materials.append(mat); return o
    a = [i for i in range(len(g.p)) if g.u[i]]; s = set(a); o = mesh(a, 'a'); mesh([i for i in range(len(g.p)) if i not in s], 'b')
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.bake(type='AO', margin=8, margin_type='EXTEND'); r = np.array(img.pixels[:], np.float32).reshape(S, S, 4)[::-1, :, 0]
    return np.repeat(np.repeat(r, 2, 0), 2, 1)

def glb(path, meshes, imgs):
    J = dict(asset=dict(version='2.0', generator='ds_car.py'), scene=0, scenes=[dict(nodes=list(range(len(meshes))))], nodes=[], meshes=[], accessors=[], bufferViews=[], extensionsUsed=['KHR_materials_emissive_strength'], samplers=[dict(magFilter=9729, minFilter=9987)], images=[], textures=[]); B = bytearray()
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
    J['materials'] = [dict(name='ds_car', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1), occlusionTexture=dict(index=2), emissiveTexture=dict(index=3), emissiveFactor=[1, 1, 1], extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=3.0)))]
    while len(B) % 4: B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x4E4942) + B)

def main():
    global FAR
    near = cull(build()); FAR = True; far = cull(build()); FAR = False; used = set(near.c) | set(far.c); [CH.pop(n) for n in list(CH) if n not in used]
    print('near', len(near.p), 'far', len(far.p))
    if '--geo' in sys.argv: return
    own = {c for c, u in zip(near.c, near.u) if u}; print('unowned charts', used - own); pack(); noise(); Pm, Nm, ok = where(near)
    f = f'{OUT}/ao{T}.npy'
    if os.path.exists(f) and '--keepao' in sys.argv: ao = np.load(f)
    else: ao = ao_bake(near); np.save(f, ao)
    X = [np.zeros((T, T, 3)) for _ in range(4)]; X[1][..., 2] = 1; X[0][:] = .25; X[2][:] = (1, .8, 0)
    for n in CH:
        c = Cv(n, Pm, Nm, ok); b = n.rstrip('#'); st = b.rstrip('0123456789'); f = None; cand = [b, st, 'x']; 
        for q in (st[:-1] if st[-1:] in 'lr' else st, st[:4], st[:5]): cand.append(q)
        for q in cand:
            for t in ((q + '_', q) if n.endswith('#') else (q,)): f = f or globals().get('p_' + t)
        if f: f(c)
        x, y, w, h = CH[n]['px']; sl = (slice(y, y + h), slice(x, x + w)); r = finish(c, gaussian_filter(np.clip(ao[sl], 0, 1), 2))
        for a, q in zip(X, r): a[sl] = q
    H = T // 2; dn = lambda a: a.reshape(H, 2, H, 2, 3).mean((1, 3)); lin = lambda a: np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
    n = dn(X[1]); n /= np.linalg.norm(n, axis=-1, keepdims=True); im = [srgb(dn(lin(X[0]))), n * .5 + .5, dn(X[2]), srgb(dn(lin(X[3])))]
    im = [Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)) for a in im]
    for a, k in zip(im, ('col', 'nor', 'orm', 'emi')): a.save(f'{OUT}/{k}.png')
    glb(f'{OUT}/ds_car_src.glb', [('ds_car', near), ('ds_car_lod', far)], im); glb(f'{OUT}/ds_car_near.glb', [('ds_car', near)], im); glb(f'{OUT}/ds_car_far.glb', [('ds_car', far)], im)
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
    for c in ([G, 'webp', f'{OUT}/{n}_src.glb', a, '--slots', '{baseColor*,occlusion*,metallic*,emissive*}', '--quality', '88'], [G, 'webp', a, b, '--slots', 'normalTexture', '--quality', '95']): subprocess.run(c, check=True, stdout=subprocess.DEVNULL)
    open(f'{OUT}/pack.mjs', 'w').write(PACK); subprocess.run(['node', f'{OUT}/pack.mjs', b, f'{OUT}/{n}.glb'], check=True); os.remove(a); os.remove(b); print(n, 'packed KB', os.path.getsize(f'{OUT}/{n}.glb') // 1024)
if __name__ == '__main__':
    main()
    if '--geo' not in sys.argv: packed('ds_car')
