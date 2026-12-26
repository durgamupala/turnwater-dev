"""The washing on the lines, cut out and sewn like real clothes and hung up with Blender's cloth
simulation, so that every fold is one the cloth made itself.

    /tmp/env/bpy45/bin/python washing.py OUTFOLDER      (game/public/foot/wash)
    ONLY=shirt_a,sock ... works out some pieces, ONLY=pack puts all of them together

Writes wash.bin + wash.json (positions, normals, uv, light in the folds) and wash.webp (the flat
patterns with their seams, hems, buttons).  In a piece's own space the line runs along x at y = 0,
z = 0; y is up; the pegs stand at `pegs`.
"""
import bpy, sys, json, numpy as np, math
from scipy.spatial import Delaunay, cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[-1].rstrip('/') + '/'
PX, TW, TH = 900, 2048, 1024
rng = np.random.default_rng(5)
ROPE = 0.005

def walk(pts, step, like=None):
    """points along a line of corners, evenly, as many as along `like`; the last corner is left out"""
    out = []; like = like or pts
    for a, b, c, d in zip(pts[:-1], pts[1:], like[:-1], like[1:]):
        a, b = np.array(a, float), np.array(b, float); n = max(1, round(math.dist(c, d) / step))
        out += [a + (b - a) * i / n for i in range(n)]
    return out

def inside(p, poly):
    x, y = p[:, 0], p[:, 1]; c = np.zeros(len(p), bool); j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        c ^= ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi); j = i
    return c

def sheetmesh(poly, step):
    poly = np.array(poly); lo, hi = poly.min(0), poly.max(0); g = []
    for r, y in enumerate(np.arange(lo[1], hi[1], step * 0.87)):
        g += [(x + (r % 2) * step / 2, y) for x in np.arange(lo[0], hi[0], step)]
    g = np.array(g); g = g[inside(g, poly)]; g = g[cKDTree(poly).query(g)[0] > step * 0.6]
    p = np.vstack([poly, g]); t = Delaunay(p).simplices; t = t[inside(p[t].mean(1), poly)]
    a = p[t]; ar = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); t = t[np.abs(ar) > 1e-7]; ar = np.cross(p[t][:, 1] - p[t][:, 0], p[t][:, 2] - p[t][:, 0]); t[ar < 0] = t[ar < 0][:, ::-1]
    return p, t

def cloth(name, V, F, pins, frames, wind, stiff=1.0, selfc=True, move=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name='pin'); vg.add([int(i) for i in pins], 1.0, 'REPLACE')
    m = ob.modifiers.new('c', 'CLOTH'); s = m.settings; s.quality = 7; s.mass = 0.12; s.vertex_group_mass = 'pin'
    s.tension_stiffness = s.compression_stiffness = 14; s.shear_stiffness = 6; s.bending_stiffness = 0.035 * stiff; s.tension_damping = s.compression_damping = 5; s.shear_damping = 3; s.bending_damping = 0.4; s.air_damping = 1.4
    c = m.collision_settings; c.use_self_collision = selfc; c.self_distance_min = 0.004; c.collision_quality = 3; c.use_collision = True; c.distance_min = 0.003
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; sc.render.fps = 25
    bpy.ops.object.effector_add(type='TURBULENCE'); w = bpy.context.object; w.field.strength = wind; w.field.size = 0.45; w.field.noise = 1.5; w.location = (0.3 * wind, 1, 1)
    w.field.keyframe_insert('strength', frame=int(frames * 0.35)); w.field.strength = 0.0; w.field.keyframe_insert('strength', frame=int(frames * 0.6))
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg).to_mesh(); P = np.array([v.co[:] for v in e.vertices]); bpy.data.objects.remove(w); bpy.data.objects.remove(ob)
    return P

# ---------------------------------------------------------------- patterns (x across, y up, metres)
def mirror(half): return half + [(-x, y) for x, y in half[::-1] if x > 1e-6]
def arc(a, b, bow, n=6):
    a, b = np.array(a, float), np.array(b, float); d = b - a; q = np.array([d[1], -d[0]]); return [tuple(a + d * t + q * bow * 4 * t * (1 - t)) for t in np.linspace(0, 1, n)]
CUFF_O, CUFF_I = (0.615, -0.485), (0.545, -0.560)
def shirt(back):
    neck = arc((0, -0.018 if back else -0.075), (0.085, 0.0), 0.10 if back else 0.22)
    return mirror(neck + [(0.235, -0.050), (0.29, -0.095)] + [CUFF_O, CUFF_I] + arc((0.295, -0.285), (0.268, -0.32), 0.2, 4) + [(0.272, -0.74)] + arc((0.272, -0.74), (0, -0.865), -0.13)[1:])
def trousers(back):
    top = 0.03 if back else 0.0
    return mirror([(0, top), (0.205, 0.0), (0.255, -0.22), (0.262, -0.34), (0.232, -1.02), (0.028, -1.02), (0.012, -0.36), (0, -0.345)])
def sock(back): return arc((0.0, 0), (0.0, -0.20), 0.0, 3) + arc((0.0, -0.20), (0.035, -0.265), 0.18, 5)[1:] + arc((0.035, -0.265), (0.19, -0.262), 0.02, 4)[1:] + arc((0.19, -0.262), (0.185, -0.205), 0.45, 5)[1:] + arc((0.185, -0.205), (0.088, -0.165), -0.12, 5)[1:] + [(0.092, 0.0)]

OPEN = {'shirt': lambda p: p[1] < -0.735 or (abs(p[0]) < 0.0865 and p[1] > -0.08) or np.linalg.norm(np.array([abs(p[0]), p[1]]) - np.array(CUFF_O)) + np.linalg.norm(np.array([abs(p[0]), p[1]]) - np.array(CUFF_I)) < math.dist(CUFF_O, CUFF_I) + 1e-4,
        'trousers': lambda p: p[1] > -0.004 or p[1] < -1.018, 'sock': lambda p: p[1] > -0.004}

def sewn(kind, pat, step, hang):
    """two panels, joined where there is a seam and open where there is a hem"""
    fr, bk = pat(False), pat(True); A = np.array(walk(fr + fr[:1], step)); B = np.array(walk(bk + bk[:1], step, fr + fr[:1]))
    if len(A) != len(B): raise SystemExit('panels differ ' + kind)
    p0, t0 = sheetmesh(A, step); p1, t1 = sheetmesh(B, step); n = len(A)
    op = OPEN[kind]; close = np.array([not op(A[i]) for i in range(n)])
    idx1 = np.array([i if i < n and close[i] else -1 for i in range(len(p1))]); new = np.where(idx1 < 0)[0]; idx1[new] = len(p0) + np.arange(len(new))
    ed = lambda p: np.minimum(1, cKDTree(A[close]).query(p)[0] / 0.05)
    V = np.vstack([np.c_[p0[:, 0], -0.003 - 0.012 * ed(p0), p0[:, 1]], np.c_[p1[new][:, 0], 0.003 + 0.012 * ed(p1[new]), p1[new][:, 1]]])
    F = np.vstack([t0, idx1[t1][:, ::-1]]); pat2 = np.vstack([p0, p1[new]]); side = np.r_[np.zeros(len(p0)), np.ones(len(new))]
    # a corner of the back panel that uses a seam point needs its own place on the picture: split later
    Fs = np.r_[np.zeros(len(t0)), np.ones(len(t1))]
    return V, F, Fs, pat2, side

def ambient(P, F, N, n=48, far=0.35):
    # how much of the sky each point sees between its own folds
    bv = BVHTree.FromPolygons(P.tolist(), F.tolist()); k = np.arange(n) + 0.5; ph = np.arccos(1 - k / n); th = np.pi * (1 + 5 ** .5) * k; D = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]; out = np.zeros(len(P))
    for i, (p, nn) in enumerate(zip(P, N)):
        z = Vector(nn); x = z.orthogonal().normalized(); y = z.cross(x); h = w = 0
        for d in D:
            v = x * d[0] + y * d[1] + z * d[2]; r = bv.ray_cast(Vector(p) + z * 0.004, v, far); w += d[2]
            if r[0] is None: h += d[2]
            else: h += d[2] * 0.75 * (r[3] / far) ** 0.7
        out[i] = h / w
    return out

def normals(P, F):
    a = P[F]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); N = np.zeros_like(P)
    for i in range(3): np.add.at(N, F[:, i], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

def fewer(P, F, Fs, pat, tris):
    """fewer triangles, more of them where the cloth bends; the picture's coordinates ride along"""
    me = bpy.data.meshes.new('d'); me.from_pydata(P.tolist(), [], F.tolist()); u = me.uv_layers.new(name='u'); s = me.uv_layers.new(name='s')
    li = np.array([l.vertex_index for l in me.loops]); u.data.foreach_set('uv', pat[li].astype('f').ravel()); s.data.foreach_set('uv', np.c_[np.repeat(Fs, 3), np.zeros(len(li))].astype('f').ravel())
    ob = bpy.data.objects.new('d', me); bpy.context.collection.objects.link(ob); m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tris / len(F)); m.use_collapse_triangulate = True
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); Q = np.array([v.co[:] for v in e.vertices]); G = np.array([t.vertices[:] for t in e.loop_triangles]); L = np.array([t.loops[:] for t in e.loop_triangles])
    uv = np.array([d.uv[:] for d in e.uv_layers['u'].data])[L]; ss = np.array([d.uv[0] for d in e.uv_layers['s'].data])[L].mean(1).round(); bpy.data.objects.remove(ob); return Q, G, ss, uv

COL = {('shirt', 0): 0.0, ('shirt', 1): 0.645, ('trousers', 0): 1.29, ('trousers', 1): 1.575, ('linen', 0): 1.86, ('sock', 0): 0.02, ('sock', 1): 0.14}
def place(kind, side, p):
    """from the flat pattern to the picture (metres from its upper left corner)"""
    x, y = np.abs(p[..., 0]), -p[..., 1]
    if kind == 'sock': return np.stack([0.02 + p[..., 0] * 0.6 + 0.16 * side, 0.93 + y * 0.6], -1)
    return np.stack([COL[kind, int(side)] + 0.008 + x, 0.012 + 0.03 + y], -1)

PARTS, ALL = [], []
def keep(name, kind, P, F, Fs, pat, tris, pegs, linen=None):
    N = normals(P, F); ao = ambient(P, F, N); aob = ambient(P, F, -N); tr = cKDTree(P)
    Q, G, ss, uv = fewer(P, F, Fs, pat, tris); k = tr.query(Q)[1]
    if not linen: # half of each panel is painted and used twice: no triangle may reach across its middle line
        Q = list(Q); G2, S2, U2, new = [], [], [], {}
        def cut(a, b, wa, wb):
            t = wa[0] / (wa[0] - wb[0]); e = (min(a, b), max(a, b))
            if e not in new: new[e] = len(Q); Q.append(Q[a] + (Q[b] - Q[a]) * t)
            return new[e], np.array([0.0, wa[1] + (wb[1] - wa[1]) * t])
        for f, s, w in zip(G, ss, uv):
            if kind == 'sock' or w[:, 0].min() > -1e-6 or w[:, 0].max() < 1e-6: G2.append(f); S2.append(s); U2.append(w); continue
            for sg in (1, -1):
                po = []
                for i in range(3):
                    a, b, wa, wb = f[i], f[(i + 1) % 3], w[i], w[(i + 1) % 3]
                    if wa[0] * sg >= 0: po.append((a, wa))
                    if wa[0] * wb[0] < 0: po.append(cut(int(a), int(b), wa, wb))
                for i in range(1, len(po) - 1): G2.append([po[0][0], po[i][0], po[i + 1][0]]); S2.append(s); U2.append(np.array([po[0][1], po[i][1], po[i + 1][1]]))
        Q, G, ss, uv = np.array(Q), np.array(G2), np.array(S2), np.array(U2); k = tr.query(Q)[1]
    out, look, tri = [], {}, []
    for f, s, w in zip(G, ss, uv):
        q = linen(w) if linen else place(kind, s, w)
        for v, c in zip(f, q):
            key = (int(v), round(float(c[0]), 4), round(float(c[1]), 4))
            if key not in look: look[key] = len(out); out.append([*Q[v][[0, 2, 1]] * [1, 1, -1], *N[k[v]][[0, 2, 1]] * [1, 1, -1], c[0] * PX / TW, c[1] * PX / TH, ao[k[v]], aob[k[v]]])
            tri.append(look[key])
    PARTS.append({'name': name, 'verts': len(out), 'index': len(tri), 'pegs': pegs, 'wide': [float(Q[:, 0].min()), float(Q[:, 0].max())], 'low': float(Q[:, 2].min())}); np.savez(OUT + '_' + name, out=np.array(out, 'f4'), tri=np.array(tri, 'u2'), part=json.dumps(PARTS[-1])); print(name, len(out), len(tri) // 3, PARTS[-1]['wide'], PARTS[-1]['low'], flush=True)

STEP = 0.019
def hung(name, kind, pat, tris, pegs, wind, flip, frames=105, stiff=1.0, seed=0):
    V, F, Fs, p, side = sewn(kind, pat, STEP if kind != 'sock' else 0.012, None); base = p.copy(); W = V.copy()
    if flip: # by its hem, the arms hanging down, as a shirt dries without a peg's mark on the shoulder
        W[:, 2] = -W[:, 2]; W[:, 0] = -W[:, 0]
    pin = []
    for px, py in pegs:
        d = np.hypot(p[:, 0] * (-1 if flip else 1) - px, p[:, 1] - py); grip = (np.abs(p[:, 0] * (-1 if flip else 1) - px) < 0.013) & (d < 0.055); pin += list(np.where(grip)[0]) # as deep as the peg's two legs reach
        for s in (0, 1): q = np.where(side == s)[0]; pin += list(q[np.argsort(d[q])[:4 if kind != 'sock' else 3]])
    pin = np.unique(pin)
    # every pegged point goes up to the line; between the pegs the cloth is a little slack
    zz = np.array([(-py if flip else py) for _, py in pegs]); order = np.argsort([a for a, _ in pegs]); xs = np.array([a for a, _ in pegs])[order]; zs = zz[order]
    lift = np.interp(W[:, 0], xs, zs); W[:, 2] -= lift.max() + (lift - lift.max()) * np.clip(1 - (lift.max() - W[:, 2]) / 0.6, 0, 1) if flip else 0; W[:, 2] -= W[pin][:, 2].max() - 0.014
    flat = np.where(side == 1, -0.0062, -0.0076) # both layers lie between the line and the peg's front leg
    keepx = 0.91; W[:, 1] += creases(W, seed) * np.clip(-W[:, 2] * 12, 0, 1)
    g = W.copy(); g[pin, 0] *= keepx if len(pegs) > 1 else 1.0
    W[:, 1] += 0.006 * np.sin(W[:, 0] * 31 + seed) ; W[pin] = g[pin]; W[pin, 1] = flat[pin]
    P = cloth(name, W, F, pin, frames, wind, stiff)
    keep(name, kind, P, F, Fs, p, tris, [float(px) * (keepx if len(pegs) > 1 else 1) for px, _ in pegs])

def creases(W, seed):
    """what wringing left in the cloth: long soft creases, mostly downwards, a few across"""
    r = np.random.default_rng(seed + 40); o = np.zeros(len(W))
    for k in range(26):
        a = r.normal(0, 0.45) + (np.pi / 2 if r.random() < 0.22 else 0); f = r.uniform(14, 60); c = (W[:, 0] - r.uniform(-0.4, 0.4), W[:, 2] + r.uniform(0.0, 0.95)); u = c[0] * np.cos(a) + c[1] * np.sin(a); v = -c[0] * np.sin(a) + c[1] * np.cos(a)
        o += 0.22 / f * np.exp(-(u * f / 3.2) ** 2 - (v / r.uniform(0.22, 0.6)) ** 2) * np.cos(u * f + r.uniform(0, 6))
    return o

def folded(name, wide, front, back, tris, wind, pegs, seed, frames=105, gather=0.86):
    """linen thrown over the line: one side longer than the other"""
    pol = walk([(-wide / 2, -back), (wide / 2, -back), (wide / 2, front), (-wide / 2, front), (-wide / 2, -back)], STEP); pol = pol + [np.array([x, 0.0]) for x in ()]
    p, t = sheetmesh(pol, STEP); r = ROPE + 0.0025; s = p[:, 1]; a = np.clip(s / r, -np.pi / 2, np.pi / 2); over = np.abs(s) - np.pi / 2 * r
    W = np.c_[p[:, 0], -np.sin(a) * r, np.where(over > 0, -over, np.cos(a) * r)]
    f = lambda x: 0.004 * np.sin(x * 23 + seed) + 0.003 * np.sin(x * 51 + seed * 2); near = (np.abs(s) < 0.013) | (np.abs(s) < 0.06) & (np.min([np.abs(p[:, 0] * gather - q) for q in pegs], 0) < 0.013); W[:, 0] *= 1 - (1 - gather) 
    W[:, 1] += np.where(near, 0, 1) * (0.030 * np.sin(p[:, 0] * 21 + seed + 0.5 * np.sin(p[:, 0] * 5)) + 0.012 * np.sin(p[:, 0] * 47 + seed * 3)) * np.clip(np.abs(s) * 7, 0, 1) + creases(W, seed) * np.where(near, 0, 1) * np.clip(np.abs(s) * 9, 0, 1)
    P = cloth(name, W, t, np.where(near)[0], frames, wind, 1.3)
    def lin(w):
        dx = wide / 2 - np.abs(w[:, 0]); dy = np.where(w[:, 1] > 0, front - w[:, 1], w[:, 1] + back); tri = lambda d, lim, lo: np.where(d < lim, d, lo + np.abs((d - lo) % (2 * (lim - lo)) - (lim - lo)) * -1 + (lim - lo)) if lim < 9 else d
        return np.stack([1.86 + 0.008 + tri(dx, 0.36, 0.12), 0.042 + np.minimum(dy, 0.95)], -1)
    keep(name, 'linen', P, t, np.zeros(len(t)), p, tris, pegs, lin)

def paint():
    # the flat clothes: undyed cloth (the game dyes it), hems and seams with their stitches, buttons, wear
    yy, xx = np.mgrid[0:TH, 0:TW].astype('f'); im = Image.new('L', (TW, TH), 0); dr = ImageDraw.Draw(im); soft = Image.new('L', (TW, TH), 0); ds = ImageDraw.Draw(soft); hi = Image.new('L', (TW, TH), 0); dh = ImageDraw.Draw(hi); q = lambda kind, side, x, y: tuple(place(kind, side, np.array([x, y])) * PX)
    def seam(kind, side, pts, off=0.0, double=True, wide=9):
        P = [q(kind, side, *p) for p in pts]; ds.line(P, fill=120, width=wide, joint='curve'); dr.line(P, fill=150, width=2, joint='curve')
        if double: stitch([(a[0], a[1]) for a in P], 6)
    def stitch(P, off):
        for a, b in zip(P[:-1], P[1:]):
            a, b = np.array(a), np.array(b); d = b - a; L = np.hypot(*d); d = d / max(L, 1e-6); n = np.array([-d[1], d[0]])
            for k in np.arange(0, L, 5.0): u = a + d * k + n * off; w = u + d * 3.0; dr.line([tuple(u), tuple(w)], fill=95, width=1); dh.line([tuple(u + n), tuple(w + n)], fill=60, width=1)
    for s in (0, 1):
        o = [(x, y) for x, y in shirt(bool(s)) if x >= -1e-6]; nk = o[:6]; hem = [p for p in o if p[1] <= -0.739]
        seam('shirt', s, [(x, y - 0.028) for x, y in nk]); seam('shirt', s, [(x, y + 0.012) for x, y in hem]); seam('shirt', s, [(0.235, -0.05), (0.232, -0.16), (0.262, -0.29)], wide=12)
        d = (np.array(CUFF_O) + CUFF_I) / 2 - np.array([0.27, -0.19]); d /= np.linalg.norm(d); cu = [tuple(np.array(CUFF_O) - d * 0.055), tuple(np.array(CUFF_I) - d * 0.055)]; seam('shirt', s, cu, wide=12)
        for k in range(9): a = np.array(cu[0]) + (np.array(cu[1]) - cu[0]) * (k + 0.5) / 9; ds.line([q('shirt', s, *a), q('shirt', s, *(a - d * rng.uniform(0.03, 0.07)))], fill=70, width=3) # gathers into the cuff
        if s: seam('shirt', s, [(0, -0.115), (0.225, -0.125)]); ds.line([q('shirt', 1, 0.012, -0.12), q('shirt', 1, 0.012, -0.5)], fill=60, width=8)
        else:
            seam('shirt', 0, [(0.017, -0.08), (0.017, -0.42), (0, -0.425)])
            for y in (-0.095, -0.18, -0.265, -0.35): c = q('shirt', 0, 0.0, y); ds.ellipse([c[0] - 7, c[1] - 7, c[0] + 7, c[1] + 9], fill=140); dh.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill=255); dr.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], outline=120); dr.point([(c[0] + 1.5, c[1] - 1.5), (c[0] + 1.5, c[1] + 1.5)], fill=255)
        t = 0.03 if s else 0.0
        seam('trousers', s, [(0, t - 0.042), (0.212, -0.042)]); seam('trousers', s, [(0, -1.02 + 0.03), (0.24, -1.02 + 0.03)]); seam('trousers', s, [(0.0, -0.04), (0.0, -0.345)], wide=12); ds.line([q('trousers', s, 0.13, -0.05), q('trousers', s, 0.135, -1.0)], fill=45, width=5)
        for x in ((0.07, 0.15) if not s else (0.05,)): c = q('trousers', s, x, t * (1 - x / 0.2) - 0.02); ds.ellipse([c[0] - 9, c[1] - 9, c[0] + 9, c[1] + 10], fill=150); dr.ellipse([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], fill=190); dh.ellipse([c[0] - 4, c[1] - 5, c[0] + 1, c[1]], fill=60)
        if not s: seam('trousers', 0, [(0.125, -0.045), (0.232, -0.19)]); seam('trousers', 0, [(0.028, -0.045), (0.030, -0.17), (0, -0.215)])
        if s: a = [(0.075, -0.13), (0.185, -0.13), (0.185, -0.135)]; seam('trousers', 1, a); P = [q('trousers', 1, *p) for p in [(0.10, -0.555), (0.19, -0.55), (0.187, -0.66), (0.103, -0.655), (0.10, -0.555)]]; ds.line(P, fill=140, width=7); stitch(P, 5); dh.polygon(P, fill=34) # a mended seat of wear
        c0 = q('sock', s, 0, -0.045); c1 = q('sock', s, 0.09, -0.045); ds.line([c0, c1], fill=90, width=3)
        for k in range(14): a = q('sock', s, 0.0033 + k * 0.0066, 0); b = q('sock', s, 0.0033 + k * 0.0066, -0.045); ds.line([a, b], fill=80, width=2)
    # linen: a hem all round, with a second line of stitches
    X, Y = (1.868) * PX, 0.042 * PX; ds.line([(X + 14, 0), (X + 14, TH)], fill=80, width=10); ds.line([(X, Y + 22), (TW, Y + 22)], fill=80, width=12); stitch([(X + 14, Y), (X + 14, TH)], 0); stitch([(X, Y + 22), (TW, Y + 22)], 0)
    def smooth(n, sx, sy): from_ = rng.normal(size=(TH, TW)); from scipy.ndimage import gaussian_filter as g; a = g(from_, (sy, sx), mode='wrap'); return a / a.std()
    weave = smooth(0, 6, 0.55) * 0.5 + smooth(0, 0.55, 6) * 0.5; slub = smooth(0, 26, 0.8) + smooth(0, 0.8, 30); wear = smooth(0, 70, 70); mott = smooth(0, 14, 18)
    L = 0.86 + 0.028 * weave + 0.010 * slub + 0.022 * wear + 0.012 * mott; so = np.asarray(soft.filter(ImageFilter.GaussianBlur(2.6)), 'f') / 255; ln = np.asarray(im.filter(ImageFilter.GaussianBlur(0.5)), 'f') / 255; hh = np.asarray(hi.filter(ImageFilter.GaussianBlur(0.6)), 'f') / 255
    L = L * (1 - 0.38 * so) * (1 - 0.42 * ln) + 0.16 * hh; rgb = np.stack([L * 1.0, L * (0.985 - 0.012 * np.clip(wear, 0, 2)), L * (0.955 - 0.03 * np.clip(wear, 0, 2))], -1)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype('u1')).save(OUT + 'wash.webp', quality=88, method=6)

import os; os.makedirs(OUT, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
only = os.environ.get('ONLY', '')
JOBS = [('shirt_a', lambda n: hung(n, 'shirt', shirt, 2600, [(-0.175, -0.029), (0.175, -0.029)], 5, False, seed=1)),
        ('shirt_b', lambda n: hung(n, 'shirt', shirt, 2600, [(-0.18, -0.030), (0.165, -0.027)], 9, False, seed=4)),
        ('trousers', lambda n: hung(n, 'trousers', trousers, 2400, [(-0.185, 0.0), (0.185, 0.0)], 8, False, seed=2)),
        ('sock', lambda n: hung(n, 'sock', sock, 420, [(0.046, 0.0)], 4, False, seed=3)),
        ('sheet', lambda n: folded(n, 1.25, 0.84, 0.70, 3200, 9, [-0.52, 0.02, 0.53], 1)),
        ('sheet_b', lambda n: folded(n, 0.98, 0.72, 0.80, 2700, 11, [-0.40, 0.41], 5)),
        ('towel', lambda n: folded(n, 0.50, 0.46, 0.36, 1200, 7, [-0.17, 0.18], 3))]
if only != 'pack':
    for n, j in JOBS:
        if not only or n in only.split(','): j(n)
if only in ('', 'pack'):
    paint(); PARTS = []; ALL = []
    for n, _ in JOBS: z = np.load(OUT + '_' + n + '.npz'); PARTS.append(json.loads(str(z['part']))); ALL.append((z['out'], z['tri'])); os.remove(OUT + '_' + n + '.npz') if 'KEEP' not in os.environ else 0
    with open(OUT + 'wash.bin', 'wb') as f:
        for a, i in ALL: # positions in 0.1 mm, normals in bytes, the light on both sides in half a byte each
            n = len(a); f.write(np.round(a[:, :3] * 10000).astype('<i2').tobytes() + (b'\0\0' if n % 2 else b'')); f.write(np.round(np.clip(a[:, 6:8], 0, 1) * 65535).astype('<u2').tobytes()); f.write(np.c_[np.round(a[:, 3:6] * 127).astype('i1').view('u1'), (np.round(np.clip(a[:, 8], 0, 1) * 15) * 16 + np.round(np.clip(a[:, 9], 0, 1) * 15)).astype('u1')].tobytes()); f.write(i.tobytes() + (b'\0\0' if len(i) % 2 else b''))
    json.dump(PARTS, open(OUT + 'wash.json', 'w')); print('DONE', os.path.getsize(OUT + 'wash.bin'))
