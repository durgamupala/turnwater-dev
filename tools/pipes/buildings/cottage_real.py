# e2_stone_cottage with real geometry: every wall stone is its own nested, coursed, irregular block (scanned rock on it),
# quoins, jambs, lintels and sills are 3D blocks, the thatch is a thick lumpy roped shell with loose straw ends, the
# wall foot sits in an earth bank. Rooms, openings and item slots come from plan.py, so the walking gates still apply.
#   python cottage_real.py -- buildings.json OUT.glb TEXDIR [SEED]     (bpy module; writes OUT.glb, LOD0 + _LOD1/_LOD2 nodes)
# Coordinates: footprint centre, front faces -Y, floor and outside ground at z = 0, foundations to -0.26 (tw bedded_m).
import bpy, sys, os, math, json, random
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
SPEC, OUT, TEX = A[:3]
SEED = int(A[3]) if len(A) > 3 else 1
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'factory', 'real'), os.path.join(HERE, '..', 'qa')]
import plan as PL
import polyhaven as ph
from PIL import Image, ImageDraw
BID = 'e2_stone_cottage'
sp = PL.load(SPEC, BID)
P = PL.Plan(sp, SEED).solve()
R = np.random.default_rng(SEED)
W, D, TE = P['W'], P['D'], P['wall_ext']
HX, HY = W / 2, D / 2
BED = .26
os.makedirs(TEX, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- noise (vectorised, value noise in 3D, about -1..1)
_perm = np.random.default_rng(77).random(4096) * 2 - 1


def vnoise(p, seed=0):
    p = np.asarray(p, float) + (SEED - 1) * np.array([37.17, 11.71, 5.31])     # a new seed is a new house
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263 + (i[..., 2] + dz) * 2147483647 + seed * 974711)
                h = (h ^ (h >> 13)) * 1274126177
                v = _perm[(h ^ (h >> 16)) & 4095]
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + v * w
    return out


def fbm(p, seed=0, o=3):
    p = np.asarray(p, float)
    return sum(vnoise(p * 2 ** k, seed + k) * .5 ** k for k in range(o)) / (2 - .5 ** (o - 1))


# ---------------------------------------------------------------- mesh collector
class Geo:
    def __init__(s): s.v, s.f, s.uv, s.c, s.n = [], [], [], [], 0

    def add(s, v, faces, uv, col):
        """v (n,3); faces: list of index arrays (k,3|4); uv (n,2) per vertex or list per face array (k,3|4,2); col (n,3) linear."""
        v = np.asarray(v, float)
        s.v.append(v)
        s.c.append(np.broadcast_to(np.asarray(col, float), (len(v), 3)))
        for a, f in enumerate(faces):
            f = np.asarray(f)
            if len(f):
                s.f.append(f + s.n)
                s.uv.append(np.asarray(uv)[f] if not isinstance(uv, list) else uv[a])
        s.n += len(v)


GEO, NODES = {}, {}


def G(node, mat): return GEO.setdefault((node, mat), Geo())


# ---------------------------------------------------------------- scans -> 4 map sets
def tex_load(a, k, size=2048):
    im = Image.open(ph.texture(a, '2k')[k]).convert('RGB')
    return np.asarray(im.resize((size, size), Image.LANCZOS) if im.size[0] != size else im, np.float32) / 255


lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, None) ** (1 / 2.4) - .055)


def level(d, mean, sat=1., even=.0, neutral=None):
    """Scan to a target mean albedo so the vertex colour can tint it down; keep its own contrast. even: take out light/dark drift."""
    from scipy.ndimage import gaussian_filter
    d = lin(d)
    if even:
        L = d.mean(2)
        b = gaussian_filter(L, 160, mode='wrap')
        d = d * ((b.mean() / b) ** even)[..., None]
    L = d.mean(2, keepdims=True)
    d = L + (d - L) * sat
    if neutral is not None:
        d = d / d.mean((0, 1)) * np.array(neutral)
    return np.clip(d * mean / d.mean(), 0, .93)


def save(name, dif, nor, rou):
    out = {}
    orm = np.stack([np.ones_like(rou), rou, np.zeros_like(rou)], 2)
    for k, a, q in (('diff', srgb(dif), 88), ('nor', nor, 92), ('orm', orm, 85)):
        out[k] = f'{TEX}/{name}_{k}.jpg'
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(out[k], quality=q, subsampling=0)
    return out


QUAD = [('rock_boulder_dry', 1.8, .265, .6), ('rock_face_03', 2.7, .255, .45), ('mossy_rock', 3.0, .235, .5), ('tiger_rock', 2.5, .245, .3)]   # scan, metres, mean albedo, saturation kept


def make_maps():
    M = {}
    a = [np.zeros((2048, 2048, 3), np.float32), np.zeros((2048, 2048, 3), np.float32), np.zeros((2048, 2048), np.float32)]
    for i, (n, m, mean, sat) in enumerate(QUAD):
        y, x = (i // 2) * 1024, (i % 2) * 1024
        cut = (slice(y, y + 1024), slice(x, x + 1024))
        a[0][cut] = level(tex_load(n, 'diff'), mean, sat, .7, None if n == 'mossy_rock' else (1.06, 1.0, .90))[512:1536, 400:1424]
        a[1][cut] = tex_load(n, 'nor')[512:1536, 400:1424]
        a[2][cut] = np.clip(tex_load(n, 'rough')[512:1536, 400:1424, 0], .72, 1)
    M['stone'] = save('stone', *a)
    # thatch map: 1280 rows of a real weathered reed roof with single straws from a close-range scan laid in, then 384 rows
    # of cut reed ends (packed ends drawn from the scan's own colours), then 384 rows of scanned moss
    from scipy.ndimage import gaussian_filter
    from scipy.spatial import cKDTree
    d = level(tex_load('reed_roof_03', 'diff'), .40, .75, .6, (1.07, 1., .84))[700:1980]
    n = tex_load('reed_roof_03', 'nor')[700:1980]
    rr = tex_load('reed_roof_03', 'rough')[700:1980, :, 0]
    sz = 410
    fine = np.asarray(Image.fromarray(lin(tex_load('thatch_roof_angled', 'diff')).mean(2)).resize((sz, sz), Image.LANCZOS))
    fn = np.asarray(Image.fromarray((tex_load('thatch_roof_angled', 'nor') * 255).astype(np.uint8)).resize((sz, sz), Image.LANCZOS), np.float32) / 255
    fine, fn = np.tile(fine, (4, 5))[:1280, :2048], np.tile(fn, (4, 5, 1))[:1280, :2048]
    fine = fine / gaussian_filter(fine, 14, mode='wrap')
    d = np.clip(d * np.clip(1 + (fine - 1) * 1.1, .25, 2.2)[..., None], 0, .9)
    nn = np.concatenate([(n[..., :2] * 2 - 1) + (fn[..., :2] * 2 - 1) * .9, n[..., 2:] * 2 - 1], 2)
    n = nn / np.linalg.norm(nn, axis=2, keepdims=True) * .5 + .5
    rg = np.random.default_rng(9)
    gx, gy = np.meshgrid(np.arange(0, 2048, 6.4), np.arange(-3, 390, 5.6))
    gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * 3.2
    pt = np.stack([gx.ravel(), gy.ravel()], 1) + rg.normal(0, 1.3, (gx.size, 2))
    ra = rg.uniform(2.2, 4.1, len(pt))
    yy, xx = np.mgrid[0:384, 0:2048]
    di, ix = cKDTree(np.concatenate([pt, pt + [2048, 0], pt - [2048, 0]])).query(np.stack([xx.ravel(), yy.ravel()], 1))
    ix = ix % len(pt)
    k = di / ra[ix]
    hgt = np.where(k < 1, np.sqrt(np.clip(1 - k ** 2, 0, 1)) * .6 + .4 * rg.random(len(pt))[ix], 0) - np.where((k < .45) & (ra[ix] > 2.9), .5, 0)
    hgt = gaussian_filter(hgt.reshape(384, 2048), .7, mode=('nearest', 'wrap'))
    base = d[rg.integers(0, 1280, len(pt)), rg.integers(0, 2048, len(pt))] * rg.lognormal(.05, .28, (len(pt), 1))
    dc = base[ix].reshape(384, 2048, 3) * np.clip(.34 + 1.05 * hgt, .2, 1.25)[..., None]
    nc = np.stack([-np.gradient(hgt, axis=1) * 1.6, np.gradient(hgt, axis=0) * 1.6, np.ones_like(hgt)], 2)
    nc = nc / np.linalg.norm(nc, axis=2, keepdims=True) * .5 + .5
    dm = level(tex_load('concrete_moss', 'diff'), .17, .62, .3)[300:684]
    M['thatch'] = save('thatch', np.vstack([d, np.clip(dc, 0, .9), dm]), np.vstack([n, nc, tex_load('concrete_moss', 'nor')[300:684]]), np.vstack([np.clip(rr, .82, 1), np.full((384, 2048), .95), np.full((384, 2048), .97)]))
    M['wood'] = save('wood', level(tex_load('wood_planks_grey', 'diff'), .30, .5, .5), tex_load('wood_planks_grey', 'nor'), np.clip(tex_load('wood_planks_grey', 'rough')[..., 0], .7, 1))
    M['earth'] = save('earth', level(tex_load('brown_mud_dry', 'diff'), .255, .55, .5, (1.09, 1., .86)), tex_load('brown_mud_dry', 'nor'), np.clip(tex_load('brown_mud_dry', 'rough')[..., 0], .8, 1))
    return M


THM = (2.5, 2.5)         # thatch map in metres


def material(name, maps):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']

    def im(k):
        x = N.new('ShaderNodeTexImage')
        x.image = bpy.data.images.load(maps[k])
        if k != 'diff':
            x.image.colorspace_settings.name = 'Non-Color'
        return x
    vc = N.new('ShaderNodeVertexColor')
    vc.layer_name = 'Col'
    mx = N.new('ShaderNodeMix')
    mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
    mx.inputs[0].default_value = 1
    L.new(im('diff').outputs[0], mx.inputs[6])
    L.new(vc.outputs[0], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs['Base Color'])
    s = N.new('ShaderNodeSeparateColor')
    L.new(im('orm').outputs[0], s.inputs[0])
    L.new(s.outputs[1], b.inputs['Roughness'])
    L.new(s.outputs[2], b.inputs['Metallic'])
    n = N.new('ShaderNodeNormalMap')
    L.new(im('nor').outputs[0], n.inputs['Color'])
    L.new(n.outputs[0], b.inputs['Normal'])
    b.inputs['Specular IOR Level'].default_value = .25
    m.use_backface_culling = False
    return m


# ---------------------------------------------------------------- the four walls: faces run counter-clockwise, inward = left of t
ZW = 2.30                        # outside wall height at the eaves
PITCH = math.radians(41)
TAN = math.tan(PITCH)
BAT = .022                       # batter: walls lean in 22 mm per metre
FACES = {'front': ((0, -1), (1, 0), HX, HY), 'right': ((1, 0), (0, 1), HY, HX), 'back': ((0, 1), (-1, 0), HX, HY), 'left': ((-1, 0), (0, -1), HY, HX)}   # normal, tangent, half length, distance


def sag(x, y):
    """Old roof timbers: the ridge dips between the gables, the slopes are never one plane."""
    x = np.asarray(x, float)
    r = 1 - np.abs(y) / (HY + .3)
    base = -.115 * (1 - np.clip(np.abs(x) / HX, 0, 1) ** 2.2) * (.25 + .75 * r)
    return base + .055 * vnoise(np.stack(np.broadcast_arrays(x * .62 + 3, np.asarray(y) * .5, 0 * x), -1), 5)


def z_under(x, y):
    a = .16
    return ZW + HY * TAN - (np.sqrt(np.asarray(y, float) ** 2 + a * a) - a) * TAN + sag(x, y)


def wall_pt(face, u, z, d, inner=False):
    """Point on a wall face: u along, z up, d out of the face. The whole face leans, bows and waves."""
    n, t, hl, dist = FACES[face]
    u, z, d = (np.asarray(q, float) for q in np.broadcast_arrays(u, z, d))
    if inner:
        off = dist - TE - d
        uu = u
        wob = .012 * vnoise(np.stack([u * .9, z * .9, 0 * u], -1), 40 + hash_face(face))
        off = off + wob + .040           # the plan's room size is clear of the stones that bulge most
    else:
        k = (hl - BAT * np.maximum(z, 0)) / hl
        uu = u * k
        edge = np.clip((hl - np.abs(u)) / 1.7, 0, 1) ** 1.6
        off = dist - BAT * np.maximum(z, 0) + d + edge * (.034 * vnoise(np.stack([u * .55, z * .7, 0 * u], -1), 20 + hash_face(face)) + .014 * vnoise(np.stack([u * 1.7, z * 1.9, 0 * u], -1), 30 + hash_face(face)))
    return np.stack([n[0] * off + t[0] * uu, n[1] * off + t[1] * uu, z], -1)


def hash_face(f): return list(FACES).index(f)


def face_dir(face):
    n, t = FACES[face][:2]
    return np.array([t[0], t[1], 0.]), np.array([0, 0, 1.]), np.array([n[0], n[1], 0.])


# openings in face coordinates: (face, u centre, half width, sill, head, kind, plan entry)
OPN = []
for op in P['opens']:
    if op['kind'] == 'door':
        continue
    if op['orient'] == 'x':
        fc = 'front' if op['c'] < D / 2 else 'back'
        w = (3.45 if fc == 'back' and abs(op['at'] - 2.3126) < .02 else op['at']) - W / 2      # two lights, not a pair
    else:
        fc = 'left' if op['c'] < W / 2 else 'right'
        w = op['at'] - D / 2
    u = w * (1 if fc in ('front', 'right') else -1)
    door = op['kind'] == 'front_door'
    OPN.append(dict(face=fc, u=u, hw=(.95 if door else op['w']) / 2, z0=-.02 if door else op['sill'], z1=1.90 if door else op['head'], door=door, op=op))
REV = .19    # depth of the outer reveal, then the timber frame, then a wider inner reveal so the leaf folds back into it
SPL = .17

# ---------------------------------------------------------------- stone colours and faces
PAL = [((.60, .56, .49), 34), ((.70, .66, .58), 20), ((.50, .475, .43), 20), ((.62, .52, .42), 11), ((.72, .64, .50), 9), ((.46, .465, .45), 8), ((.56, .45, .38), 4), ((.84, .81, .74), 3)]
_pc = np.array([p[0] for p in PAL]) * 1.28       # the maps hold real rock albedo (about .25)
_pw = np.array([p[1] for p in PAL], float)
_pw /= _pw.sum()


def tone(r=R):
    c = _pc[r.choice(len(PAL), p=_pw)]
    return np.clip(c * r.lognormal(0, .17) * (1 + r.normal(0, .016, 3)), .15, 1.)


def weather(p, c, nz, cavity, inner=False):
    """Vertex colour of a stone: damp dark foot, moss on ledges and low down, rain streaks, soot-dry inside."""
    p = np.asarray(p, float)
    c = np.broadcast_to(c, p.shape).copy()
    if inner:
        c = c * .80 * (1 - .25 * np.clip(p[:, 2:3] - 1.7, 0, 1))
    else:
        foot = np.clip(1 - p[:, 2] / .55, 0, 1) * (.6 + .5 * fbm(p * 1.6, 3))
        c *= (1 - .38 * np.clip(foot, 0, 1))[:, None]
        c *= (1 + .24 * fbm(p * np.array([1.1, 1.1, .45]), 9))[:, None]
        north = np.clip(p[:, 1] / HY, 0, 1) * .25
        m = fbm(p * 2.3, 15) * .9 + np.clip(nz, 0, 1) * .45 + north + .55 * np.clip(1 - p[:, 2] / .8, 0, 1) + .25 * cavity - .62
        m = np.clip(m * 2.6, 0, 1)[:, None] * .38
        c = c * (1 - m) + np.array([.31, .36, .14]) * (.8 + .5 * vnoise(p * 9, 4)[:, None]) * m
    return np.clip(c * (1 - .30 * cavity[:, None]), .02, 1)


def atlas(ext, r=R):
    """A random window in one of the four scans, big enough for a stone reaching ext metres from its centre: f(metres 2D) -> uv."""
    w = np.array([.36, .30, .13, .21]) * [QUAD[q][1] / 2 > 2.1 * ext + .02 for q in range(4)]
    q = r.choice(4, p=w / w.sum()) if w.sum() else 2
    m = QUAD[q][1] / 2          # half a scan per quadrant
    ang = r.choice([0, math.pi]) + r.normal(0, .25)
    ca, sa = math.cos(ang), math.sin(ang)
    e = min(ext / m + .01, .5)
    ctr = r.uniform(e, 1 - e, 2)

    def f(xy):
        xy = np.asarray(xy)
        k = np.stack([xy[..., 0] * ca - xy[..., 1] * sa, xy[..., 0] * sa + xy[..., 1] * ca], -1) / m + ctr
        k = .004 + np.clip(k, 0, 1) * .992
        return np.stack([(k[..., 0] + q % 2) / 2, 1 - ((1 - k[..., 1]) + q // 2) / 2], -1)
    return f


# ---------------------------------------------------------------- block stones (quoins, jambs, lintels, sills, flags)
def block(g, c, half, ax, hide=(), rad=.022, rough=1., col=None, seg=.13, inner=False, seed=None, moss=0., dish=0.):
    """Rounded, chipped, slightly skewed box. ax: 3 axis vectors; hide: sides not built, e.g. '-z'."""
    c, half, ax = np.asarray(c, float), np.asarray(half, float), np.asarray(ax, float)
    seed = int(R.integers(1e6)) if seed is None else seed
    r = min(rad * R.uniform(.7, 1.35), half.min() * .8)
    lines = []
    for h in half:
        n = max(1, int(round(2 * (h - r) / seg)))
        a = np.linspace(-(h - r), h - r, n + 1)
        if n > 1:
            a[1:-1] += R.uniform(-.25, .25, n - 1) * (a[1] - a[0])
        lines.append(np.concatenate([[-h], a, [h]]))
    key, V, F = {}, [], []
    axes = []
    skew = R.normal(0, .035, (3, 3)) * (1 - np.eye(3)) * np.array([1, 1, .45]) * rough
    for k in range(3):
        for sgn in (-1, 1):
            if ('-' if sgn < 0 else '+') + 'xyz'[k] in hide:
                continue
            i, j = [q for q in range(3) if q != k]
            if (k == 1) != (sgn < 0):
                i, j = j, i
            La, Lb = lines[i], lines[j]
            idx = np.empty((len(La), len(Lb)), int)
            for a in range(len(La)):
                for b in range(len(Lb)):
                    p = np.zeros(3)
                    p[k], p[i], p[j] = sgn * half[k], La[a], Lb[b]
                    kk = tuple(np.round(p, 5))
                    if kk not in key:
                        key[kk] = len(V)
                        V.append(p)
                    idx[a, b] = key[kk]
            q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            F.append(q)
            axes.append((i, j, k, sgn))
    V = np.array(V)
    q = np.clip(V, -(half - r), half - r)
    d = V - q
    L_ = np.linalg.norm(d, axis=1, keepdims=True)
    nrm = d / np.maximum(L_, 1e-9)
    # corners knocked off unevenly
    chip = 1 + .9 * vnoise(V * 9 + seed, seed % 97)[:, None] * rough * (np.count_nonzero(np.abs(d) > 1e-6, axis=1)[:, None] > 1)
    B = q + nrm * r * np.where(L_ > r * 1.01, np.clip(chip, .1, 1.6), 1)
    B = B + B @ skew
    B += nrm * ((min(.016, half.min() * .13) * vnoise(V * 4 + seed, 1) + .007 * vnoise(V * 13 + seed, 2)) * rough)[:, None]
    B[:, 2] -= dish * np.exp(-(B[:, 0] / (half[0] * .5)) ** 2) * (V[:, 2] > 0)
    X = c + B @ ax
    wn = nrm @ ax
    m = atlas(float(np.sort(half)[1:] @ np.sort(half)[1:]) ** .5)
    uv = [m(np.stack([V[f][..., i], V[f][..., j]], -1)) for f, (i, j, k, sgn) in zip(F, axes)]
    cav = np.clip(np.count_nonzero(np.abs(d) > 1e-6, axis=1) - 1, 0, 1) * .35
    if np.linalg.det(ax) < 0:
        F, uv = [f[:, ::-1] for f in F], [u[:, ::-1] for u in uv]
    col = tone() if col is None else col
    g.add(X, F, uv, weather(X, col, wn[:, 2] + moss, cav, inner))


# ---------------------------------------------------------------- face stones: pack boxes in wandering courses, then grow them to nest
def rubble(face, inner=False):
    hl = FACES[face][2] - (TE if inner else 0)
    gable = face in ('left', 'right')
    zlo = -.02 if inner else -.24
    top = lambda u: (z_under(np.full_like(u, FACES[face][3] * (1 if face == 'right' else -1) * (.9 if inner else 1)), u) + .16 if gable
                     else z_under(u, np.full_like(u, HY - (TE if inner else 0))) + .12)
    zhi = float(top(np.linspace(-hl, hl, 60)).max())
    res = .0125
    nx, nz = int(2 * hl / res), int((zhi - zlo) / res)
    uu, zz = np.meshgrid(-hl + (np.arange(nx) + .5) * res, zlo + (np.arange(nz) + .5) * res)
    allowed = zz < top(uu)
    fixed = []       # boxes held by blocks: u0,z0,u1,z1
    for q in BLOCKS.get((face, inner), []):
        fixed.append(q)
    hole = np.zeros_like(allowed)
    for o in OPN:
        if o['face'] == face:
            e = SPL if inner else 0
            hole |= (np.abs(uu - o['u'] * 1) < o['hw'] + e) & (zz > o['z0'] - .01) & (zz < o['z1'] + (.02 if inner else 0))
    cw, ch = (.11, .085) if inner else (.06, .045)
    gx, gz = int(2 * hl / cw), int((zhi - zlo) / ch)
    occ = np.zeros((gz + 60, gx), bool)
    for j in range(gz):
        for i in range(gx):
            a, b = min(nz - 1, int((j + .5) * ch / res)), min(nx - 1, int((i + .5) * cw / res))
            if hole[a, b] or not allowed[a, b]:
                occ[j, i] = True
    for q in fixed:
        i0, i1 = int(round((q[0] + hl) / cw)), int(round((q[2] + hl) / cw))
        j0, j1 = int(round((q[1] - zlo) / ch)), int(round((q[3] - zlo) / ch))
        occ[max(j0, 0):max(j1, 0), max(i0, 0):max(i1, 0)] = True
    occ[gz:] = True
    boxes, joints = [], {}
    order = np.argwhere(~occ)
    k = 2.6 if inner else 1.80
    for j, i in order:
        if occ[j, i]:
            continue
        lowz = zlo + j * ch
        big = R.random()
        if big < .13:
            w, h = R.uniform(.36, .66), R.uniform(.17, .29)
        elif big < .70:
            w, h = R.uniform(.20, .46), R.uniform(.085, .17)
        else:
            w, h = R.uniform(.10, .24), R.uniform(.045, .10)
        if lowz < .22 and R.random() < .5:
            w, h = R.uniform(.35, .75), R.uniform(.20, .33)     # big footing stones
        w, h = w * k, h * k
        wi, hi = max(1, int(round(w / cw))), max(1, int(round(h / ch)))
        r = 0
        while r < wi and i + r < gx and not occ[j, i + r]:
            r += 1
        wi = min(wi, r)
        if r - wi <= (1 if inner else 2):
            wi = r
        for _ in range(3):      # no running joints: shift the right end off the joint below
            if (j, i + wi) in joints and wi > 2:
                wi -= 1
        t = 0
        while t < hi and not occ[j + t, i:i + wi].any():
            t += 1
        hi = max(1, t)
        if hi * ch > wi * cw * 1.25:
            hi = max(1, int(wi * cw * (1.25 if wi > 1 else R.uniform(1.2, 2.9)) / ch))
        occ[j:j + hi, i:i + wi] = True
        for z_ in range(j, j + hi + 1):
            joints[(z_, i + wi)] = joints[(z_, i)] = 1
        boxes.append((-hl + i * cw, zlo + j * ch, -hl + (i + wi) * cw, zlo + (j + hi) * ch))
    # grow: every point of the face goes to the stone whose (tilted, jittered) box is nearest
    nB = len(boxes)
    best = np.full(allowed.shape, 9., np.float32)
    lab = np.full(allowed.shape, -1, np.int32)
    warp = lambda s, a: a * vnoise(np.stack([uu * 1.1, zz * 1.1, 0 * uu], -1), s) + .3 * a * vnoise(np.stack([uu * 6, zz * 6, 0 * uu], -1), s + 3)
    ws = 50 + hash_face(face) + 10 * inner
    pu, pz = uu + warp(ws, .035), zz + warp(ws + 5, .055)
    info = []
    for b, q in enumerate(boxes + fixed):
        fx = b >= nB
        cu, cz, a, h = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, (q[2] - q[0]) / 2, (q[3] - q[1]) / 2
        th = 0 if fx else R.normal(0, .055) * min(1, .2 / a)
        if not fx:
            cu, cz = cu + R.normal(0, .008), cz + R.normal(0, .007)
            a, h = a * R.uniform(.86, 1.06), h * R.uniform(.84, 1.08)
        x0, x1 = max(0, int((cu - a - .16 + hl) / res)), min(nx, int((cu + a + .16 + hl) / res))
        y0, y1 = max(0, int((cz - h - .16 - zlo) / res)), min(nz, int((cz + h + .16 - zlo) / res))
        info.append((cu, cz, a, h))
        if x1 <= x0 or y1 <= y0:
            continue
        s = (slice(y0, y1), slice(x0, x1))
        su, sz = (uu[s], zz[s]) if fx else (pu[s], pz[s])
        du, dz = su - cu, sz - cz
        du, dz = du * math.cos(th) + dz * math.sin(th), -du * math.sin(th) + dz * math.cos(th)
        wedge = 0 if fx else R.normal(0, .10)
        ex, ez = np.abs(du) - a * (1 + wedge * dz / h), np.abs(dz) - h * (1 + .6 * wedge * du / a)
        rr = min(a, h) * (0 if fx else R.uniform(.15, .55))
        dist = np.minimum(np.maximum(ex, ez), 0) + np.hypot(np.maximum(ex + rr, 0), np.maximum(ez + rr, 0)) * .5 + np.maximum(np.maximum(ex, ez), 0) * .5
        if fx:
            dist = dist - .01
        hit = dist < best[s]
        best[s][hit] = dist[hit]
        lab[s][hit] = b
    lab[~allowed | hole] = -2
    lab[best > (.05 if inner else .10)] = -1
    g = G('walls_stone', 'stone')
    count = 0
    cover = Image.new('L', (nx, nz), 0)
    pen = ImageDraw.Draw(cover)
    px = lambda q: [((a_ + hl) / res, (b_ - zlo) / res) for a_, b_ in q]
    for q in fixed:
        pen.rectangle(px([(q[0], q[1]), (q[2], q[3])]), fill=1)
    for b in range(nB):
        cu, cz, a, h = info[b]
        x0, x1 = max(0, int((cu - a - .16 + hl) / res)), min(nx, int((cu + a + .16 + hl) / res))
        y0, y1 = max(0, int((cz - h - .16 - zlo) / res)), min(nz, int((cz + h + .16 - zlo) / res))
        reg = lab[y0:y1, x0:x1] == b
        if reg.sum() < 12:
            continue
        ys, xs = np.nonzero(reg)
        if min(np.bincount(xs).max(), np.bincount(ys).max()) < 3:
            continue
        cx, cy = xs.mean(), ys.mean()
        if not reg[int(round(cy)), int(round(cx))]:
            continue
        # outline: rays in box-stretched directions, then keep the strongest corners
        K = 40
        th = np.linspace(0, 2 * np.pi, K, endpoint=False) + R.uniform(0, .15)
        asp = a / h
        dirs = np.stack([np.cos(th) * asp, np.sin(th)], 1)
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        steps = np.arange(0, 80, .5)
        rx, ry = cx + dirs[:, :1] * steps, cy + dirs[:, 1:] * steps
        ix, iy = np.round(rx).astype(int), np.round(ry).astype(int)
        ok = (ix >= 0) & (iy >= 0) & (ix < reg.shape[1]) & (iy < reg.shape[0])
        ins = np.zeros_like(ok)
        ins[ok] = reg[iy[ok], ix[ok]]
        far = np.where(ins.all(1), len(steps) - 1, np.argmin(ins, 1))
        gap = R.uniform(.25, .75) + (.5 if R.random() < .12 else 0)
        rad_ = np.maximum(steps[far] - gap, .8)
        pts = np.stack([rad_ * dirs[:, 0], rad_ * dirs[:, 1]], 1) * res
        size = math.sqrt(reg.sum()) * res
        n = int(np.clip(round(5.5 + size * (8.5 if not inner else 1)), 5, 6 if inner else 12))
        keep = list(range(K))
        while len(keep) > n:
            p0, p1, p2 = pts[[keep[i - 1] for i in range(len(keep))]], pts[keep], pts[[keep[(i + 1) % len(keep)] for i in range(len(keep))]]
            ar = np.abs((p1[:, 0] - p0[:, 0]) * (p2[:, 1] - p0[:, 1]) - (p1[:, 1] - p0[:, 1]) * (p2[:, 0] - p0[:, 0]))
            keep.pop(int(ar.argmin()))
        ol = pts[keep]
        c0 = np.array([(cx + x0 + .5) * res - hl, (cy + y0 + .5) * res + zlo])
        stone(g, face, c0, ol, size, inner)
        pen.polygon(px(ol + c0), fill=1)
        count += 1
    if not inner:           # wedges and pinnings: small stones driven into every gap the big ones leave
        from scipy.ndimage import distance_transform_edt
        void = (np.asarray(cover) == 0) & allowed & ~hole
        dist = distance_transform_edt(np.pad(void, 1))[1:-1, 1:-1]
        cand = np.argwhere((dist > .95) & (dist >= np.maximum.reduce([np.roll(dist, s_, a_) for s_ in (-1, 1) for a_ in (0, 1)])))
        cand = cand[np.argsort(-dist[cand[:, 0], cand[:, 1]])]
        used, pins = np.zeros((0, 3)), 0
        for y_, x_ in cand:
            d_ = dist[y_, x_] * res
            c0 = np.array([(x_ + .5) * res - hl, (y_ + .5) * res + zlo])
            if len(used) and (np.hypot(*(used[:, :2] - c0).T) < used[:, 2] + d_ * .8).any():
                continue
            m_ = void[max(0, y_ - 6):y_ + 7, max(0, x_ - 6):x_ + 7]
            yy_, xx_ = np.nonzero(m_)       # lie along the gap
            cv = np.cov(np.stack([xx_, yy_])) if len(xx_) > 3 else np.eye(2)
            ax_ = np.linalg.eigh(cv)[1][:, 1]
            st = R.uniform(1.2, 2.2)
            a_ = np.linspace(0, 2 * np.pi, 5, endpoint=False) + R.uniform(0, 1.2)
            o_ = np.stack([np.cos(a_) * d_ * st, np.sin(a_) * d_ * 1.12], 1) * R.uniform(.85, 1.2, (5, 1))
            o_ = np.stack([o_[:, 0] * ax_[0] - o_[:, 1] * ax_[1], o_[:, 0] * ax_[1] + o_[:, 1] * ax_[0]], 1)
            if ax_[0] * ax_[0] + ax_[1] * ax_[1] < .5:
                continue
            stone(g, face, c0, o_, d_ * 1.8, False, pin=True)
            used = np.vstack([used, [*c0, d_ * st]])
            pins += 1
            if pins >= PINS:
                break
        print('PINS', face, pins, 'of', len(cand))
    print('RUBBLE', face, 'tris', sum(len(f) * (f.shape[1] - 2) for f in g.f), 'in' if inner else 'out', count)


PINS = 250


def stone(g, face, c0, ol, size, inner, pin=False):
    n = len(ol)
    m = atlas(float(np.linalg.norm(ol, axis=1).max()) + .085)
    jut = R.normal(0, .010) + (R.uniform(.005, .018) if R.random() < .06 else 0) - (.02 if size < .11 else 0)
    if pin:
        jut = -.012 + R.normal(0, .005)
    tilt = R.normal(0, .045, 2)
    er = min(.019, size * .10) * R.uniform(.7, 1.3)        # edge rounding
    puff = size * R.uniform(.02, .075)
    fac = [(R.normal(0, 1, 2), R.uniform(.15, .75), R.uniform(.05, .28)) for _ in range(2 if size > .15 else 1)]     # broken facets
    rmax = np.linalg.norm(ol, axis=1).mean()

    def h(p):
        r = np.linalg.norm(p, axis=1) / rmax
        z = puff * (1 - np.clip(r, 0, 1.3) ** 2) + p @ tilt
        for d, o, s in fac:
            d = d / np.linalg.norm(d)
            z = np.minimum(z, puff * .8 - s * np.maximum(p @ d - o * rmax * .8, 0) + np.minimum(p @ d, 0) * 0)
        return z + (.006 if size > .12 else .003) * R.normal(0, 1, len(p))
    small = size < .13 or inner
    L = np.linalg.norm(ol, axis=1, keepdims=True)
    rings = [] if inner or pin or size < .13 else [(ol * .98, None, -.055, .7)]
    rings.append((ol, None, -max(er * .95, .026 if inner or pin or size < .13 else 0), .3))
    if not small and size > .27:
        rings.append((ol * (1 - er * .42 / L), None, -er * .3, .1))
    inn = ol * (1 - np.minimum(er * 1.25 / L, .5))
    rings.append((inn, 1, 0, 0))
    if size > .24 and not inner:
        rot = (ol + np.roll(ol, -1, 0)) / 2
        rings.append((rot * .52 + R.normal(0, .02 * size, ol.shape), 1, 0, 0))
    hh = h(ol) if True else 0
    V, C, U = [], [], []
    for q, top, dz, cav in rings:
        z = h(q) if top else hh * .8 + dz
        V.append(np.column_stack([q, z + jut]))
        C.append(np.full(n, cav))
        dep = np.maximum(-dz, 0)
        U.append(q * (1 + dep / np.maximum(L, .02)))
    V.append([[0, 0, float(h(np.zeros((1, 2)))[0]) + jut]])
    C.append([0.])
    U.append(np.zeros((1, 2)))
    V, C, U = np.vstack(V), np.concatenate(C), np.vstack(U)
    F, T = [], []
    i = np.arange(n)
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        F.append(np.stack([a + i, a + (i + 1) % n, b + (i + 1) % n, b + i], 1))
    a, e = (len(rings) - 1) * n, len(rings) * n
    T = np.stack([a + i, a + (i + 1) % n, np.full(n, e)], 1)
    X = wall_pt(face, V[:, 0] + c0[0], V[:, 1] + c0[1], V[:, 2], inner)
    if inner:           # inside faces look the other way: turn the winding round
        F = [f[:, ::-1] for f in F]
        T = T[:, ::-1]
    up = np.clip(V[:, 1] / max(np.abs(ol[:, 1]).max(), 1e-3), 0, 1) * (C > .05)
    g.add(X, F + [T], m(U), weather(X, tone(), up, C, inner))


# ---------------------------------------------------------------- blocks at corners and openings (they reserve their place in the faces)
BLOCKS = {}


def quoins():
    g = G('walls_stone', 'stone')
    names = list(FACES)
    for k, fa in enumerate(names):          # corner between the end of face fa and the start of the next one
        fb = names[(k + 1) % 4]
        z, n = -.24, k
        ta, _, na = face_dir(fa)
        tb, _, nb = face_dir(fb)
        while z < ZW + .02:
            h = R.choice([.16, .19, .23, .28, .35]) * R.uniform(.92, 1.1) if z > .1 else R.uniform(.28, .38)
            h = min(h, ZW + .10 - z) if ZW + .1 - z > .12 else .12
            la, lb = (R.uniform(.52, .85), R.uniform(.26, .40)) if n % 2 else (R.uniform(.26, .40), R.uniform(.52, .85))
            zc = z + h / 2
            jo = R.normal(.002, .006, 2)
            ka, kb = FACES[fa][2], FACES[fb][2]
            # block in the corner's own frame: along -ta (into face a) and +tb
            corner = wall_pt(fa, ka, zc, 0.)
            c = corner + ta * (jo[0] - la / 2) + tb * (lb / 2 - jo[1])
            th = R.normal(0, .018)
            ax = np.array([ta * math.cos(th) + tb * math.sin(th), tb * math.cos(th) - ta * math.sin(th), [0, 0, 1]])
            block(g, c, (la / 2, lb / 2, h / 2 - .003), ax, hide=('-x', '+y'), rad=.017, seg=.13, rough=.85)
            BLOCKS.setdefault((fa, False), []).append((ka - la + .012, z, ka, z + h))
            BLOCKS.setdefault((fb, False), []).append((-kb, z, -kb + lb - .012, z + h))
            z += h
            n += 1


def openings():
    g = G('walls_stone', 'stone')
    for o in OPN:
        f, u0, hw = o['face'], o['u'], o['hw']
        t, up, n = face_dir(f)
        for inner in (False, True):
            e = hw + (SPL if inner else 0)
            dep = .30 if inner else .25
            room = {-1: .9, 1: .9}      # half the gap to the next opening on this wall
            for q in OPN:
                if q['face'] == f and q is not o:
                    side = 1 if q['u'] > u0 else -1
                    room[side] = min(room[side], (abs(q['u'] - u0) - e - q['hw'] - (SPL if inner else 0)) / 2 - .012)
            for s in (-1, 1):
                z = o['z0'] - (.0 if o['door'] else 0)
                if o['door']:
                    z = -.22 if not inner else -.02
                top = o['z1'] + (.02 if inner else 0)
                k = R.integers(2)
                while z < top - .02:
                    h = R.uniform(.15, .34) if o['door'] else R.uniform(.12, .30)
                    if top - z - h < .10:
                        h = top - z
                    l = R.uniform(.36, .58) if k % 2 else R.uniform(.17, .30)
                    if inner:
                        l *= .8
                    l = min(l, room[s])
                    zc = z + h / 2
                    face_p = wall_pt(f, u0 + s * (e + l / 2), zc, 0., inner)
                    d = R.normal(.004, .008)
                    c = face_p + (n * (d - dep / 2) if not inner else -n * (d - dep / 2))
                    ax = np.array([t * s, n * s if False else n, up])
                    hide = {'-y', '+x' if s > 0 else '-x'} if not inner else {'+y', '+x' if s > 0 else '-x'}
                    c = c + t * s * R.uniform(0, .012)
                    ax = np.array([t, n, up])
                    if np.dot(np.cross(ax[0], ax[1]), ax[2]) < 0:
                        ax = np.array([t, n, up])
                    block(g, c, (l / 2, dep / 2, h / 2 - .004), ax, hide=hide, rad=.02 if not inner else .025, seg=.2 if inner else .16, inner=inner, rough=.95)
                    a, b = sorted((u0 + s * e, u0 + s * (e + l)))
                    BLOCKS.setdefault((f, inner), []).append((a, z, b, z + h))
                    z += h
                    k += 1
            # lintel: one long stone outside, a hewn timber inside
            lh = R.uniform(.19, .23) if o['door'] else R.uniform(.13, .18)
            ov = np.minimum(R.uniform(.20, .32, 2), [room[-1], room[1]])
            uL, uR = u0 - e - ov[0], u0 + e + ov[1]
            z0 = o['z1'] + (.02 if inner else 0)
            c = wall_pt(f, (uL + uR) / 2, z0 + lh / 2, 0., inner)
            if not inner:
                block(g, c + n * (.012 - .15), ((uR - uL) / 2, .15, lh / 2), np.array([t, n, up]), hide=('-y',), rad=.022, seg=.16, col=tone() * .95)
            else:
                beam(G('joinery', 'wood'), c + n * .16 - t * (uR - uL) / 2, c + n * .16 + t * (uR - uL) / 2, .19, lh / 2, (.42, .36, .30))
            BLOCKS.setdefault((f, inner), []).append((uL, z0, uR, z0 + lh))
            if not o['door']:       # sill slab
                sh = R.uniform(.07, .11)
                sov = np.minimum(R.uniform(.05, .16, 2), [room[-1], room[1]])
                uL, uR = u0 - e - sov[0], u0 + e + sov[1]
                c = wall_pt(f, (uL + uR) / 2, o['z0'] - sh / 2 - .02 * inner, 0., inner)
                d2 = .16 if not inner else .21
                block(g, c + (n if not inner else -n) * (.03 - d2), ((uR - uL) / 2, d2, sh / 2), np.array([t, n, up]), hide=('-y',) if not inner else ('+y',), rad=.018, seg=.2, inner=inner, moss=.5 if not inner else 0)
                BLOCKS.setdefault((f, inner), []).append((uL, o['z0'] - sh, uR, o['z0']))


# ---------------------------------------------------------------- wood
def wood_uv(x, l, plank, off):
    """x across a plank (m, 0..w), l along; each plank of the scan is .30 m wide in a 1.5 m tile."""
    return np.stack(np.broadcast_arrays((plank + .5) * .2 + np.asarray(x) / 1.5, np.asarray(l) / 1.5 + off), -1)


def beam(g, a, b, hw, hh, col, wob=.006, hide=(), side=None):
    """Hewn timber or plank from a to b; hw half width, hh half height (thin side), wavy edges."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    d /= L
    ref = np.array([0, 0, 1.]) if abs(d[2]) < .9 else np.array([1., 0, 0])
    if side is not None:
        s = np.asarray(side, float)
    else:
        s = np.cross(ref, d)
        s /= np.linalg.norm(s)
    t = np.cross(d, s)
    n = max(2, int(L / .30) + 1)
    sd = R.uniform(0, 99)
    q = np.array([(-1, -.8), (-.93, -1), (.93, -1), (1, -.8), (1, .8), (.93, 1), (-.93, 1), (-1, .8)])
    V, C = [], []
    for k, l in enumerate(np.linspace(0, L, n)):
        w = vnoise(np.array([[l * 1.7 + sd, i, 0] for i in range(4)]), 8) * wob
        p = a + d * l + s * w[0] + t * w[1]
        V.append(p + np.outer(q[:, 0] * (hw + w[2]), s) + np.outer(q[:, 1] * (hh + w[3] * .5), t))
    V = np.vstack(V)
    pl, off = R.integers(5), R.random()
    per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(q * [hw, hh], -1, 0) - q * [hw, hh], axis=1))])
    F, U = [], []
    i = np.arange(8)
    ls = np.linspace(0, L, n)
    for k in range(n - 1):
        F.append(np.stack([k * 8 + i, k * 8 + (i + 1) % 8, k * 8 + 8 + (i + 1) % 8, k * 8 + 8 + i], 1))
        x0, x1 = (per[i] - per[4]) % .27 - .135, None
        x1 = x0 + (per[i + 1] - per[i])
        U.append(np.stack([wood_uv(x0, ls[k], pl, off), wood_uv(x1, ls[k], pl, off), wood_uv(x1, ls[k + 1], pl, off), wood_uv(x0, ls[k + 1], pl, off)], 1))
    for e, base in ((0, 0), (1, (n - 1) * 8)):
        o = [0, 1, 2, 3, 4, 5, 6, 7]
        o = o[::-1] if e == 0 else o
        quads = [[o[0], o[1], o[2], o[3]], [o[0], o[3], o[4], o[7]], [o[4], o[5], o[6], o[7]]]
        F.append(np.array(quads) + base)
        U.append(np.array([[wood_uv(q[j, 0] * hw * .9, q[j, 1] * hh * 3, pl, off) for j in k] for k in quads]))
    col = np.asarray(col) * R.lognormal(0, .12) * (1 + R.normal(0, .02, 3))
    c = col * (1 + .22 * fbm(V * np.array([3, 3, 3]), 6))[:, None]
    g.add(V, F, U, np.clip(c, .02, 1))


def pole(g, pts, rad, col, sides=7, lump=.12, uvm='wood', twist=0.):
    """Round pole or rope through pts."""
    pts = np.asarray(pts, float)
    n = len(pts)
    tan = np.gradient(pts, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    ref = np.array([.31, .17, 1.]) if abs(tan[0, 2]) < .8 else np.array([1., .2, 0])
    s = np.cross(ref, tan)
    s /= np.linalg.norm(s, axis=1, keepdims=True)
    t = np.cross(tan, s)
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    r = np.broadcast_to(np.asarray(rad, float), (n,))
    sd = R.uniform(0, 50)
    rr = r[:, None] * (1 + lump * vnoise(np.stack([np.repeat(l[:, None], sides, 1) * 4 + sd, np.repeat(a[None], n, 0), np.zeros((n, sides))], -1), 3))
    V = (pts[:, None] + s[:, None] * (np.cos(a)[None, :, None] * rr[..., None]) + t[:, None] * (np.sin(a)[None, :, None] * rr[..., None])).reshape(-1, 3)
    i = np.arange(sides)
    F, U = [], []
    pl, off = R.integers(5), R.random()
    c = 2 * np.pi * float(r.mean())
    for k in range(n - 1):
        F.append(np.stack([k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i], 1))
        if uvm == 'wood':
            f = lambda x, y: wood_uv((x / sides - .5) * min(c, .26), y, pl, off)
        else:
            f = lambda x, y: np.stack(np.broadcast_arrays((x / sides * c + twist * y) / THM[0] + off, y / THM[1] + off), -1)
        U.append(np.stack([f(i, l[k]), f(i + 1, l[k]), f(i + 1, l[k + 1]), f(i, l[k + 1])], 1))
    for e, base in ((0, 0), (1, (n - 1) * sides)):
        o = i[::-1] if e == 0 else i
        T = np.array([[o[0], o[j], o[j + 1]] for j in range(1, sides - 1)])
        F.append(T + base)
        U.append(np.array([[f(np.cos(a[j]) * sides / 6, l[-1] + np.sin(a[j]) * float(r.mean())) for j in k] for k in T]))
    col = np.asarray(col) * R.lognormal(0, .1)
    g.add(V, F, U, np.clip(col * (1 + .25 * fbm(V * 4, 6))[:, None], .02, 1))


WEAR_WOOD = (.60, .55, .48)


LEATHER = (.27, .16, .09)


def leaf(name, tw, loc, ang, w, h, planks, exposed=True, ajar=0):
    """Plank leaf on its own hinge node. Local x along the leaf, y inward (the side it opens to), hinge at the inner corner."""
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    # ajar: the node rests a little open; open_deg is always the swing still left from that rest pose, closed_deg goes back to shut
    e.location, e.rotation_euler = loc, (0, 0, ang + math.radians(ajar))
    if ajar:
        tw.update(open_deg=tw['open_deg'] - ajar, closed_deg=-ajar, rest='ajar')
    e['tw'] = json.dumps(tw)
    NODES[name + '_leaf'] = e
    g = G(name + '_leaf', 'wood')
    x, th = 0., .017
    ws = R.uniform(.68, 1.32, planks)
    ws = ws / ws.sum() * w
    base = np.array(WEAR_WOOD)
    for k, pw in enumerate(ws):
        y = -.034 + R.normal(0, .0022)
        z0, z1 = R.uniform(0, .026 if h > 1 else .012), h - R.uniform(0, .014)
        n0 = g.n
        beam(g, (x + pw / 2, y, z0), (x + pw / 2 + R.normal(0, .002), y, z1), th, pw / 2 - R.uniform(.002, .0045), base, wob=.004, side=(0, 1, 0))
        c = g.c[-1]
        v = g.v[-1]
        if h > 1:           # wet and splashed at the foot, dark with hands round the latch, bleached between
            hand = np.exp(-((v[:, 0] - w + .17) / .13) ** 2 - ((v[:, 2] - 1.10) / .24) ** 2)
            k_ = (1 - .55 * np.clip(1 - v[:, 2] / .38, 0, 1)) * (1 - .45 * hand) * R.uniform(.82, 1.12)
        else:
            k_ = np.full(len(v), R.uniform(.82, 1.12))
        g.c[-1] = np.clip(c * k_[:, None], .02, 1)
        x += pw
    zs = (.24, h / 2, h - .24) if h > 1 else (.10, h - .10)
    for z in zs:            # ledges inside, treenails through to the face
        beam(g, (.035, -.004, z), (w - .035, -.004, z + R.normal(0, .004)), .055 if h > 1 else .035, .0125, base * .85, wob=.003, side=(0, 0, 1))
        x = 0
        for pw in ws:
            for q in ((.28, .72) if pw > .13 else (.5,)):
                p = (x + pw * q + R.normal(0, .004), 0, z + R.normal(0, .010))
                pole(g, [(p[0], -.0535, p[2]), (p[0], -.045, p[2])], .0075, base * .5, sides=6, lump=.05)
            x += pw
    if not exposed:
        return
    # outside: oak strap hinges pegged across the boards, bound to the hinge side with leather
    bz = (.30, 1.52) if h > 1 else (.11, h - .11)
    hz = .036 if h > 1 else .021
    x0, x1 = (.062, w - .12) if h > 1 else (.052, w - .075)
    for z in bz:
        dz = R.normal(0, .008)
        xm = x0 + (x1 - x0) * .5
        beam(g, (x0, -.0625, z), (xm, -.0625, z + dz / 2), hz, .0095, base * .62, wob=.004, side=(0, 0, 1))
        beam(g, (xm - .01, -.0620, z + dz / 2), (x1, -.0620, z + dz), hz * .74, .0085, base * .62, wob=.004, side=(0, 0, 1))
        for q in np.linspace(.13, .94, 5 if h > 1 else 3):
            px = x0 + (x1 - x0) * q
            pole(g, [(px, -.080, z + dz * q + R.normal(0, .006)), (px, -.066, z + dz * q)], .0085, base * .42, sides=6, lump=.1)
        for px in ((x0 + .022, x0 + .052) if h > 1 else (x0 + .018,)):       # leather binding
            beam(g, (px, -.0665, z - hz - .010), (px + R.normal(0, .003), -.0665, z + hz + .010), .0125, .0085, LEATHER, wob=.002, side=(1, 0, 0))
    if h > 1:
        xh = w - .165       # a crooked branch for a handle, worn pale where it is gripped
        zz = np.linspace(.90, 1.20, 7)
        pole(g, np.column_stack([xh + .012 * np.sin((zz - .9) * 9), -.058 - .052 * np.sin((zz - .9) / .30 * np.pi) ** .6, zz]), np.array([.019, .016, .0145, .014, .0145, .016, .020]), base * .95, sides=8)
        for z in (.905, 1.195):
            pole(g, [(xh, -.082, z), (xh, -.055, z)], .009, base * .4, sides=6, lump=.1)
        # latch: the thong comes out through a hole and lifts the wooden bar inside
        xl, zl = w - .11, 1.33
        pole(g, [(xl, -.0555, zl), (xl, -.0515, zl)], .015, (.05, .04, .03), sides=8, lump=.05)
        pole(g, [(xl, -.050, zl), (xl - .002, -.066, zl - .004), (xl - .004, -.066, zl - .05), (xl + .003, -.064, zl - .11), (xl, -.066, zl - .165)], .0048, LEATHER, sides=5, lump=.2)
        pole(g, [(xl, -.066, zl - .160), (xl, -.067, zl - .172), (xl, -.066, zl - .186)], np.array([.007, .011, .006]), LEATHER, sides=6, lump=.3)
        beam(g, (w - .30, .0205, zl), (w - .015, .0205, zl + .004), .022, .010, base * .7, side=(0, 0, 1))
        for px in (w - .24, w - .09):
            beam(g, (px, .026, zl - .045), (px, .026, zl + .045), .012, .018, base * .55, side=(1, 0, 0))
    else:                   # turn-button and thong
        xl = w - .085
        beam(g, (xl, -.066, h * .5 - .05), (xl + .006, -.066, h * .5 + .05), .013, .011, base * .55, side=(1, 0, 0))
        pole(g, [(xl, -.078, h * .5), (xl - .004, -.080, h * .5 - .05), (xl + .003, -.079, h * .5 - .10)], .0036, LEATHER, sides=5, lump=.2)


AJAR = {('front', 0): 34, ('front', 2): 13, ('back', 1): 22}      # shutters left as the last person left them


def frames():
    g = G('joinery', 'wood')
    col = np.array(WEAR_WOOD) * .82
    names = []
    for i, o in enumerate(OPN):
        t, up, n = face_dir(o['face'])
        hw, z0, z1 = o['hw'], o['z0'], o['z1']
        fw = .05 if o['door'] else .035
        P0 = lambda u, z, d: np.append((wall_pt(o['face'], o['u'], z1, 0.) + t * u - n * d)[:2], z)
        dd = REV + .035
        for s in (-1, 1):
            beam(g, P0(s * (hw - fw / 2), z0 - .03, dd), P0(s * (hw - fw / 2), z1 + .01, dd), fw / 2 + .012, .035, col, side=t)
        beam(g, P0(-hw, z1 - fw / 2 + .01, dd), P0(hw, z1 - fw / 2 + .01, dd), .034, fw / 2 + .006, col, side=n)
        if not o['door']:
            beam(g, P0(-hw, z0 + .014, dd), P0(hw, z0 + .014, dd), .034, .018, col, side=n)
        lw = 2 * hw - .06 if o['door'] else 2 * hw - .035
        zb, zt = (.030, z1 - .022) if o['door'] else (z0 + .043, z1 - .016)
        dl = dd + .035 + .015 + .052       # hinge pin: inner face of the leaf
        loc = P0(-lw / 2, zb, dl)
        op = o['op']
        room = next(r for r in op['rooms'] if r)
        if o['door']:
            nm = 'door_front_door_f0_0_1'
            tw = {'use': 'door', 'opens': 'inward', 'mass_kg': 35, 'rooms': [None, room], 'lock': True, 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'width': round(lw, 3), 'height': round(zt - zb, 3), 'open_deg': 85}
        else:
            nm = 'shutter_f0_%d' % i
            tw = {'use': 'open', 'what': 'window shutter', 'room': room, 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'width': round(lw, 3), 'height': round(zt - zb, 3), 'open_deg': 85}
        leaf(nm, tw, loc, math.atan2(t[1], t[0]), lw, zt - zb, 5 if o['door'] else 3, ajar=16 if o['door'] else AJAR.get((o['face'], round(o['u'] - .1)), 0))
    # partition: upright boards either side of the inner door
    op = next(q for q in P['opens'] if q['kind'] == 'door')
    px, yc, hw = op['c'] - W / 2, op['at'] - D / 2, op['w'] / 2
    y = -(HY - TE) - .02
    inn = np.array([.46, .39, .31])
    while y < HY - TE:
        w = R.uniform(.14, .24)
        a, b = y, min(y + w, HY - TE + .02)
        if b > yc - hw and a < yc + hw:
            if a < yc - hw - .04:
                b = yc - hw
            elif b > yc + hw + .04:
                a = yc + hw
            else:
                a, b = max(a, yc - hw), min(b, yc + hw)
        mid = (a + b) / 2
        over = a >= yc - hw - .001 and b <= yc + hw + .001
        zb, zt = (1.87 if over else -.05), float(z_under(px, mid)) - .02
        beam(g, (px + R.normal(0, .003), mid, zb), (px, mid, zt), .015, (b - a) / 2 - .002, inn, wob=.004, side=(1, 0, 0))
        y = b if not over else max(b, y + .05)
    for s in (-1, 1):
        beam(g, (px, yc + s * (hw - .03), -.05), (px, yc + s * (hw - .03), 1.90), .035, .03, inn * .9, side=(1, 0, 0))
    beam(g, (px, yc - hw, 1.865), (px, yc + hw, 1.865), .035, .028, inn * .9, side=(1, 0, 0))
    beam(g, (px - .05, -(HY - TE) - .05, 2.25), (px - .05, HY - TE + .05, 2.27), .045, .06, inn * .9)
    lw = op['w'] - .09
    loc = (px + .035 + .015 + .052, yc + lw / 2, .03)
    leaf('door_door_f0_1_2', {'use': 'door', 'opens': 'into f0_1_sleep', 'mass_kg': 18, 'rooms': ['f0_0_main', 'f0_1_sleep'], 'lock': False, 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'width': round(lw, 3), 'height': 1.80, 'open_deg': 85}, loc, -math.pi / 2, lw, 1.80, 4)


def timbers():
    """Open roof: crooked couples with a collar, purlins and a ridge pole, all under the thatch."""
    g = G('roof_timbers', 'wood')
    c = np.array([.36, .30, .24])
    for x in np.linspace(-3.55, 3.55, 6):
        x = x + R.normal(0, .05)
        if abs(x - (P['opens'][1]['c'] - W / 2)) < .15:
            x += .3
        for s in (-1, 1):
            y = np.linspace(2.45, .02, 8)
            z = z_under(np.full(8, x), s * y) - .10
            pole(g, np.column_stack([x + .02 * vnoise(np.column_stack([y * 1.1, y * 0 + x, y * 0 + s]), 2), s * y, z]), np.linspace(.062, .045, 8), c)
        z = 3.32 + R.normal(0, .03)
        ye = (ZW + HY * TAN - z) / TAN
        pole(g, np.column_stack([np.full(5, x + .085), np.linspace(-ye, ye, 5), z + .015 * R.normal(0, 1, 5)]), .042, c)
    for y in (-1.95, -1.3, -.65, 0, .65, 1.3, 1.95):
        x = np.linspace(-4.05, 4.05, 16)
        z = z_under(x, np.full(16, y)) - (.035 if y else .06)
        pole(g, np.column_stack([x, y + .02 * vnoise(np.column_stack([x * .8, 0 * x + y, 0 * x]), 9), z]), .034 if y else .055, c, sides=6)


# ---------------------------------------------------------------- core behind the stones (earth packing), floor, ground
def core():
    g = G('walls_core', 'earth')
    for face in FACES:
        for inner in (False, True):
            hl = FACES[face][2] - (TE if inner else 0)
            ho = [o for o in OPN if o['face'] == face]
            e = SPL if inner else 0
            us = set(np.round(np.linspace(-hl + (0 if inner else .035), hl - (0 if inner else .035), int(hl * 2 / (.4 if inner else .25))), 4))
            zs = set(np.round(np.arange(-BED, 5.2, .4 if inner else .25), 4))
            for o in ho:
                us |= {o['u'] - o['hw'] - e - .02, o['u'] + o['hw'] + e + .02}
                zs |= {o['z0'], o['z1'] + .02}
            us, zs = np.array(sorted(us)), np.array(sorted(zs))
            uu, zz = np.meshgrid(us, zs)
            if face in ('left', 'right'):
                tp = z_under(np.full_like(uu, FACES[face][3] * (1 if face == 'right' else -1)), uu)
            else:
                tp = z_under(uu, np.full_like(uu, HY - (TE if inner else 0)))
            zc = np.minimum(zz, tp + .08)
            p = wall_pt(face, uu, zc, np.full_like(uu, -.027) + (0 if inner else .010) * vnoise(np.stack([uu * 5, zz * 5, 0 * uu], -1), 3), inner)
            idx = np.arange(uu.size).reshape(uu.shape)
            q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
            cu, cz = uu.ravel()[q].mean(1), zz.ravel()[q].mean(1)
            ok = (zc.ravel()[q].max(1) - zc.ravel()[q].min(1)) > 1e-4
            for o in ho:
                ok &= ~((np.abs(cu - o['u']) < o['hw'] + e + .018) & (cz > o['z0']) & (cz < o['z1'] + .02))
            q = q[ok]
            if inner:
                q = q[:, ::-1]
            uv = np.stack([uu.ravel(), zz.ravel()], 1) / 1.3
            col = np.array([.46, .42, .36]) * (1 + .3 * fbm(p.reshape(-1, 3) * 2, 2))[:, None]
            g.add(p.reshape(-1, 3), [q], uv, np.clip(col * (1.15 if not inner else 1.), 0, 1))
    # reveal backing: short tunnels through the wall at every opening, just behind the jamb stones
    for o in OPN:
        t, up, n = face_dir(o['face'])
        for d0, d1, e in ((.05, REV + .07, .03), (REV + .06, TE - .04, SPL + .03)):
            a = [wall_pt(o['face'], o['u'], 1., 0.) * [1, 1, 0] + t * s * (o['hw'] + e) - n * d for s in (-1, 1) for d in (d0, d1)]
            z0, z1 = o['z0'] - .04, o['z1'] + e + .02
            V = np.array([p + up * z for p in a for z in (z0, z1)])      # s-,d0:0,1 s-,d1:2,3 s+,d0:4,5 s+,d1:6,7
            F = np.array([[0, 2, 3, 1], [4, 5, 7, 6], [1, 3, 7, 5], [0, 4, 6, 2]])
            U = [np.array([[[0, 0], [.2, 0], [.2, .7], [0, .7]]] * 4) * 1.]
            g.add(V, [F], U, (.34, .30, .25))
        # step between the outer and the wider inner tunnel, behind the timber frame
        a = wall_pt(o['face'], o['u'], 1., 0.) * [1, 1, 0] - n * (REV + .062)
        i0, i1, b0, b1 = o['hw'] - .012, o['hw'] + SPL + .05, z0 - .05, z1 + .03
        V = np.array([a + t * u + up * z for u, z in ((-i1, b0), (-i0, b0), (-i0, o['z1'] - .004), (i0, o['z1'] - .004), (i0, b0), (i1, b0), (i1, b1), (-i1, b1))])
        g.add(V, [np.array([[0, 1, 2, 7], [2, 3, 6, 7], [4, 5, 6, 3]])], np.array([[0, 0], [.1, 0], [.1, .8], [.5, .8], [.5, 0], [.6, 0], [.6, .9], [0, .9]]), (.34, .30, .25))
    # the floor: beaten earth, worn hollow along the way in
    n = (52, 30)
    X, Y = np.meshgrid(np.linspace(-HX + TE - .17, HX - TE + .17, n[0]), np.linspace(-HY + TE - .17, HY - TE + .17, n[1]))
    pts = np.stack([X, Y, 0 * X], -1)
    Z = .009 * fbm(pts * 1.4, 71) + .003 * vnoise(pts * 7, 72) - .004
    grid(G('floor', 'earth'), np.stack([X, Y, Z], -1), np.stack([X, Y], -1) / 1.3, np.clip(np.array([.85, .75, .63]) * (1 + .25 * fbm(pts * .9, 73))[..., None], 0, 1))


def grid(g, P3, uv, col, flip=False):
    h, w = P3.shape[:2]
    i = np.arange(h * w).reshape(h, w)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    g.add(P3.reshape(-1, 3), [q[:, ::-1] if flip else q], uv.reshape(-1, 2), col.reshape(-1, 3))


def ground():
    """Earth bank the wall has settled into, higher where rain and feet have left it, dying into the meadow; flags at the door."""
    g = G('ground_bank', 'earth')
    dr = next(o for o in OPN if o['door'])
    L = []
    for face in FACES:
        hl = FACES[face][2]
        for u in np.linspace(-hl, hl, int(2 * hl / .14), endpoint=False):
            L.append((face, u))
    prof = [(-.10, None), (.015, 1.), (.07, .72), (.15, .34), (.26, -.05), (.42, -1.1)]
    n = len(L)
    V = []
    for k, (d, h) in enumerate(prof):
        for face, u in L:
            hl = FACES[face][2]
            p = wall_pt(face, u, 0., 0.)
            nn = face_dir(face)[2].copy()
            nxt = list(FACES)[(hash_face(face) - 1) % 4]
            if u < -hl + .5:                                        # fan round the corners
                w = (u + hl) / .5
                nn = nn * (.5 + .5 * w) + face_dir(nxt)[2] * (.5 - .5 * w) * (1 if u > -hl else 1)
            prv = list(FACES)[(hash_face(face) + 1) % 4]
            if u > hl - .5:
                w = (hl - u) / .5
                nn = nn * (.5 + .5 * w) + face_dir(prv)[2] * (.5 - .5 * w)
            j = 1 + .5 * vnoise(np.array([p[0] * 1.3, p[1] * 1.3, 0.]), 81)
            q = p + nn * (d * j if d > .05 else d)
            amp = .062 * (1 + .55 * vnoise(np.array([p[0] * .9, p[1] * .9, 3.]), 82))
            door = math.exp(-((u - dr['u']) / .75) ** 4) if face == 'front' else 0
            hh = 1.1 if h is None else h
            q[2] = (amp * hh * (1 - door) + (.004 if h is None or h > 0 else -.02) * door) + .010 * vnoise(q * 6, 83) * (0 if h is not None and h < 0 else 1)
            V.append(q)
    V = np.array(V)
    idx = np.arange(len(V)).reshape(len(prof), n)
    idx = np.column_stack([idx, idx[:, 0]])
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    m = np.clip(.55 + 1.1 * fbm(V * 1.7, 84), 0, 1)[:, None]
    ddoor = np.clip(1.6 - np.hypot(V[:, 0] - dr['u'], (V[:, 1] + HY) * .7), 0, 1)[:, None]
    m = m * (1 - ddoor)
    col = np.array([.56, .51, .435]) * (1 - m) + np.array([.32, .35, .17]) * m
    g.add(V, [q], V[:, :2] / 1.3, np.clip(col * (1 + .3 * fbm(V * 5, 85))[:, None], .03, 1))
    s = G('flags', 'stone')
    ax = np.eye(3)
    u = dr['u']
    for x, y, a, b in ((u - .02, -HY + .02, .50, .23), (u - .33, -HY - .43, .27, .18), (u + .25, -HY - .47, .31, .21), (u - .10, -HY - .92, .30, .23), (u + .52, -HY - .95, .22, .18), (u + .12, -HY - 1.42, .27, .21)):
        th = R.normal(0, .12)
        ax = np.array([[math.cos(th), math.sin(th), 0], [-math.sin(th), math.cos(th), 0], [0, 0, 1.]])
        block(s, (x, y, -.022 + R.uniform(-.004, .008)), (a, b, .05), ax, hide=('-z',), rad=.03, seg=.17 if y > -HY - .1 else .22, col=tone() * .8, rough=.7, dish=.020 if y > -HY - .1 else 0)
    for k in range(34):         # stones shed at the foot, washed pebbles on the drip line
        f = list(FACES)[R.integers(4)]
        uu = R.uniform(-FACES[f][2], FACES[f][2])
        if f == 'front' and abs(uu - u) < 1.:
            continue
        drip = k > 9 and f in ('front', 'back')
        p = wall_pt(f, uu, 0., R.normal(.36, .04) if drip else R.uniform(.10, .38))
        z = R.uniform(.014, .032) if drip else R.uniform(.03, .075)
        th = R.uniform(0, 6)
        ax = np.array([[math.cos(th), math.sin(th), 0], [-math.sin(th), math.cos(th), 0], [0, 0, 1.]])
        block(s, (p[0], p[1], z * .35), (z * R.uniform(1, 1.9), z * R.uniform(.8, 1.4), z), ax, hide=('-z',), rad=z * .7, seg=2., rough=1.1)


# ---------------------------------------------------------------- thatch
XE = HX + .20                       # verge overhang
SE = (HY + .36) / math.cos(PITCH)     # slope length ridge -> eave edge
TT = .28


def base_curve(s, x):
    """Underside of the thatch: signed arc length s from the ridge; returns y, z and the outward normal (ny, nz)."""
    y = np.asarray(s, float) * math.cos(PITCH)
    z = z_under(x, y)
    # the normal swings over the rounded ridge
    k = y / np.sqrt(y * y + .20 ** 2) * TAN
    ln = np.sqrt(1 + k * k)
    return y, z, k / ln, 1 / ln


def lumps(s, x):
    p = np.stack(np.broadcast_arrays(np.asarray(x) * 1., np.asarray(s) * 1., 0. * np.asarray(x)), -1)
    c = .036 * vnoise(p * [.9, .8, 1], 60) + .022 * vnoise(p * [2.3, 1.5, 1], 61)
    q = lambda k, z: np.stack(np.broadcast_arrays(np.asarray(s) * k, np.sign(x) * 1., z + 0. * np.asarray(x)), -1)
    v = np.clip((np.abs(x) - XE + .30) / .30, 0, 1) * (.055 * vnoise(q(1.5, 0), 164) + .034 * vnoise(q(4.6, 0), 165))       # the gable edge is never one thickness
    return c + v - worn(s, x) * .085 + .035 * np.exp(-(np.asarray(s) / .30) ** 2)


def worn(s, x):
    """Thin places where the old coat has rotted into a hollow."""
    p = np.stack(np.broadcast_arrays(np.asarray(x) * .75, np.asarray(s) * .85, 0. * np.asarray(x)), -1)
    return np.clip((vnoise(p, 160) - .28) * 2.2, 0, 1) * np.clip(np.abs(s) - .5, 0, 1)


def off_full(s, x): return TT + lumps(s, x)


def turn(a, end, r=(.085, .025), v=(.93, .77)):
    """Share of the thickness left where the coat turns down over its cut edge."""
    return np.interp(np.abs(a), [end - r[0], end - r[1], end, end + .02], [1., *v, .45])


def off_top(s, x): return off_full(s, x) * turn(x, XE, (.045, .012), (.97, .88)) * turn(s, SE)


def edge_s(s, x):
    """Eave line of an old roof: it wanders, and single bundles have slipped."""
    a, g = np.sign(s), np.clip((np.abs(s) - 2.6) / 1.2, 0, 1)
    q = lambda k: np.stack(np.broadcast_arrays(np.asarray(x) * k, a * 1., 0. * np.asarray(x)), -1)
    return s + a * g * (.065 * vnoise(q(.8), 64) + .030 * vnoise(q(3.6), 65))


def edge_x(s, x):
    a, g = np.sign(x), np.clip((np.abs(x) - 3.9) / .7, 0, 1)
    q = lambda k: np.stack(np.broadcast_arrays(np.asarray(s) * k, a * 1., 0. * np.asarray(s)), -1)
    return x + a * g * (.060 * vnoise(q(1.1), 66) + .046 * vnoise(q(4.2), 67))


def surf(s, x, o):
    y, z, ny, nz = base_curve(s, x)
    return np.stack([np.broadcast_to(x, np.shape(y)) + 0., y + ny * o, z + nz * o], -1)


# the thatch map: top 1280 rows straw (runs down), then 384 rows of cut reed ends, then 384 rows of moss; 2.5 m across
VS, VE, VM = (.38, .995), (.192, .370), (.005, .183)


def straw_uv(u, d, q, w=0):
    """Per-face uv for faces q: u across, d down the slope in metres; the strand band restarts every 1.2 m."""
    d_ = np.abs(d.ravel()[q])
    b = np.floor(d_.min(1, keepdims=True) / 1.2) * 1.2
    return np.stack([u.ravel()[q] / 2.5 + b * .37, VS[1] - np.clip(d_ - b, 0, 1.53) / 2.5], -1)


def quads(h, w, flip=False):
    i = np.arange(h * w).reshape(h, w)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    return q[:, ::-1] if flip else q


def thatch():
    g = G('roof_thatch', 'thatch')
    # the packed under-coat, cut square at eave and verge
    r = .085
    lip = [(XE - .045, 1.), (XE - .012, .97), (XE, .88), (XE - .018, .62), (XE - .030, .36), (XE - .055, .12), (XE - .10, 0.), (HX - .12, -.02)]
    X = [(-x, f) for x, f in lip[::-1]] + [(x, 1.) for x in np.linspace(-(XE - .045), XE - .045, 56)[1:-1]] + lip
    lipe = [(SE - r, 1.), (SE - r * .3, .93), (SE, .80), (SE - .03, .45), (SE - .07, .16), (SE - .12, 0.), ((HY - .1) / math.cos(PITCH), -.02)]
    S = [(-s, f) for s, f in lipe[::-1]] + [(s, 1.) for s in np.concatenate([np.linspace(-(SE - r), -.45, 30)[1:], np.linspace(-.35, .35, 7), np.linspace(.45, SE - r, 30)[:-1]])] + lipe
    xx, ss = np.meshgrid([q[0] for q in X], [q[0] for q in S])
    fx, fs = np.meshgrid([q[1] for q in X], [q[1] for q in S])
    f = np.clip(fx, 0, 1) * np.clip(fs, 0, 1)
    o = off_full(ss, xx) * f + np.minimum(np.minimum(fx, fs), 0) * .5
    V = surf(edge_s(ss, xx), edge_x(ss, xx), o)
    q = quads(*V.shape[:2])
    uv = straw_uv(xx, ss, q)
    fm, fxm = f.ravel()[q].mean(1), fx.ravel()[q].mean(1)
    cut = (fm < .97) & (fm > .10)                      # faces of the cut edges show reed ends
    fsm = fs.ravel()[q].mean(1)
    along = np.where((fxm < .97)[:, None], ss.ravel()[q], 0) + np.where((fsm < .97)[:, None], xx.ravel()[q], 0)
    uv[cut] = np.stack([along / 2.5, VE[0] + f.ravel()[q] * (VE[1] - VE[0])], -1)[cut]
    c = thatch_col(V, ss, np.where(f < .97, f * .45 + .50, f)) * .8
    band = vnoise(np.stack([ss * .9, f * 7, np.sign(xx) * (fx < .97)], -1), 166) + .6 * vnoise(np.stack([ss * 4., f * 11, xx * 0], -1), 167)
    c = c * np.where(f < .97, 1 + .34 * band, 1)[..., None]     # the layers of many re-thatchings show in the cut edge
    g.add(V.reshape(-1, 3), [q], [uv], c.reshape(-1, 3))
    # underside seen from the rooms
    xi, si = np.meshgrid(np.linspace(-HX + .3, HX - .3, 30), np.linspace(-(HY - .3) / math.cos(PITCH), (HY - .3) / math.cos(PITCH), 29))
    Vi = surf(si, xi, .02 * vnoise(np.stack([xi * 2, si * 2, 0 * xi], -1), 69))
    q = quads(*xi.shape, flip=True)
    g.add(Vi.reshape(-1, 3), [q], [straw_uv(xi, si, q)], np.clip(np.array([.26, .20, .15]) * (1 + .3 * fbm(Vi * 1.5, 70))[..., None], .02, 1).reshape(-1, 3))
    FR = []         # straw ends to grow: s, x, height, kind, length scale
    bundles(FR)
    ridge(FR)
    straws(FR)
    hazel()
    moss_cushions()


def bundles(FR):
    """The visible coat: overlapping bundles laid from the eave up, each with its own thickness, slip and cut butt."""
    g = G('roof_bundles', 'thatch')
    cc = np.array([-1, -.6, 0, .6, 1])
    tt = np.array([0, .55, .96, 1.])
    for sg in (-1, 1):
        d = SE + .012
        k = 0
        while d > .52:
            x = -XE + R.uniform(-.02, .10)
            while x < XE + .02:
                w = R.uniform(.24, .46)
                L = R.uniform(.55, .80)
                e = R.normal(0, .075 if k else .016)
                row = .26 * vnoise(np.array([x * .7, d * 3., sg]), 161) * (k > 0)
                s0 = d + e + row
                lift = float(np.clip(R.gamma(2, .0065), .004, .045)) if k else R.uniform(.012, .035)
                yaw = R.normal(0, .05)
                xc = float(np.clip(x + w / 2, -XE + w * .5 + .10, XE - w * .5 - .10))
                rag = R.normal(0, .016 if k else .012, 5)
                s = np.abs(s0) - (1 - tt)[:, None] * L + np.where(tt > .9, 1, 0)[:, None] * rag
                s[3] -= .030
                s = np.maximum(s, .12)
                xs = xc + cc * w / 2 * (1 + .10 * (tt[:, None] - .5)) + yaw * (tt[:, None] - 1) * L
                arc = 1 - .75 * cc ** 2
                h = np.array([0, .5, 1., 0])[:, None] * lift * arc
                h[0] = -.018
                h[3] = -.016
                h[1:3, [0, 4]] -= .016 if k else .008
                h = h + .003 * R.normal(0, 1, h.shape) * np.array([0, 1, 1, 0])[:, None]
                ss = sg * s
                X_ = edge_x(ss, xs)
                S_ = edge_s(ss, xs)
                h = np.where(np.abs(xs) > XE - .10, np.minimum(h, .006), h)
                V = surf(S_, X_, off_top(ss, xs) + h)
                q = quads(4, 5, flip=sg < 0)
                u0, v0 = R.random(), R.uniform(0, .6)
                U = np.stack([u0 + (xs - xc) / 2.5, VS[1] - (v0 + tt[:, None] * L + 0 * xs) / 2.5], -1).reshape(-1, 2)
                uv = U[q]
                butt = q.min(1) >= 10
                e_ = np.stack([u0 + (xs - xc) / 2.5, np.where(np.arange(4)[:, None] >= 3, VE[0] + .03, VE[0] + .03 + (lift + .02) / 2.5) + 0 * xs], -1).reshape(-1, 2)
                uv[butt] = e_[q][butt]
                tn = R.lognormal(0, .045) * (1 + R.normal(0, .010, 3))
                shade = np.array([.92, .98, 1., .60])[:, None, None]
                c = thatch_col(V, ss, np.ones_like(ss)) * tn * shade
                shown = k == 0 or lift > .024
                if shown:           # the rest has settled into the coat: only its straw ends show
                    g.add(V.reshape(-1, 3), [q], [uv], np.clip(c, .02, 1).reshape(-1, 3))
                n = int(w * (60 if k == 0 else 120 if shown else 45))
                a = R.uniform(-.95, .95, n)
                FR.append((sg * np.interp(a, cc, s[2]), xc + a * w / 2, off_top(sg * np.interp(a, cc, s[2]), xc + a * w / 2) + np.interp(a, cc, h[2]) * R.uniform(.2, 1, n), 'b'))
                x += w * R.uniform(.68, .86)
            d -= R.uniform(.34, .54) if k else .26
            k += 1


def ridge(FR):
    """A separate ridge: bundles bent over the top, thick and uneven, ends left ragged."""
    g = G('roof_ridge', 'thatch')
    x = -XE + .035
    c = np.array([-1, -.5, 0, .5, 1])
    while x < XE - .10:
        w = R.uniform(.36, .62)
        l0, l1 = R.uniform(.66, .86, 2)
        xc = min(x + w / 2, XE - .035 - w / 2)
        th = .098 + R.normal(0, .016) + .030 * vnoise(np.array([x * 1.4, 0, 0]), 162)
        s = np.concatenate([[-l0 + .02, -l0], np.linspace(-l0 + .05, -.16, 3), [-.06, 0, .06], np.linspace(.16, l1 - .05, 3), [l1, l1 - .02]])
        m = len(s)
        h = np.interp(np.abs(s), [0, .25, .75], [1.12, 1, .72]) * th
        h[[0, -1]] = -.02
        rag = np.zeros((m, 5))
        rag[:2] = R.normal(0, .018, 5)
        rag[-2:] = R.normal(0, .018, 5)
        S = s[:, None] + rag
        Xs = xc + c * w / 2 + .03 * R.normal() * s[:, None]
        H = h[:, None] * (1 - .16 * c ** 4) + np.where(np.arange(m) % (m - 1) == 0, 0, 1)[:, None] * R.normal(0, .005, (m, 5))
        H = np.where(np.abs(Xs) > XE - .03, H * .25, H)
        V = surf(S, Xs, off_top(S, Xs) + H)
        q = quads(m, 5)
        u0 = R.random()
        U = np.stack([u0 + (Xs - xc) / 2.5, VS[1] - (.89 + np.clip(S, -.89, .89)) * .85 / 2.5], -1).reshape(-1, 2)
        uv = U[q]
        b = (q.min(1) < 5) | (q.max(1) >= (m - 1) * 5)
        e_ = np.stack([u0 + (Xs - xc) / 2.5, VE[0] + .04 + (H + .02) / 2.5], -1).reshape(-1, 2)
        uv[b] = e_[q][b]
        col = thatch_col(V, S, np.ones_like(S)) * 1.12 * R.lognormal(0, .03)
        col[[0, -1]] *= .60
        g.add(V.reshape(-1, 3), [q], [uv], np.clip(col, .02, 1).reshape(-1, 3))
        for e, l in ((1, l0), (-2, l1)):
            n = int(w * 75)
            a = R.uniform(-.95, .95, n)
            se = np.interp(a, c, S[e])
            FR.append((se, xc + a * w / 2, off_full(se, xc + a * w / 2) + np.interp(a, c, H[e]) * R.uniform(.2, 1, n), 'r'))
        x += w * R.uniform(.74, .90)


def thatch_col(V, s, f):
    """Weathered: grey-brown, darker down the slope and in rain streaks, dull olive film where the moss sits."""
    p = V.copy()
    n1 = fbm(p * [1.0, .45, .45], 90, 4)
    streak = vnoise(np.stack([p[..., 0] * 5, s * .55, 0 * s], -1), 91) + .5 * vnoise(np.stack([p[..., 0] * 13, s * .8, 0 * s], -1), 92)
    grey = np.array([.325, .306, .28])
    warm = np.array([.42, .355, .275])
    k = np.clip(.45 + 1.2 * n1, 0, 1)[..., None]
    c = grey * k + warm * (1 - k)
    c = c * (1 + .24 * streak + .24 * n1)[..., None]
    low = np.clip((np.abs(s) - 2.3) / 1.6, 0, 1)
    c = c * (1 - .25 * low)[..., None] * (1 - .42 * worn(s, p[..., 0]))[..., None]
    m = np.clip(mossy(p, s) * 2.2, 0, 1)[..., None] * .55
    c = c * (1 - m) + np.array([.155, .165, .105]) * m
    c = c * (.42 + .58 * np.clip(f * 1.15, 0, 1))[..., None]
    return np.clip(c, .02, 1)


def mossy(p, s):
    north = np.clip(p[..., 1] / 1.5, 0, 1)
    low = np.clip((np.abs(s) - 2.3) / 1.6, 0, 1)
    return fbm(p * 1.15, 93, 4) * 1.25 + .26 * north + .16 * low - .30


def cushion(g, c, n, r, h, col):
    """One moss cushion: a small lumpy dome sitting on what it grows on."""
    n = n / np.linalg.norm(n)
    a = np.cross(n, [.3, .9, .2])
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    k = 5
    th = np.linspace(0, 2 * np.pi, k, endpoint=False) + R.uniform(0, 1)
    V, U = [], []
    for rr, hh in ((1, -.25), (.72, .62)):
        q = rr * r * R.uniform(.72, 1.25, k)
        V.append(c + np.outer(np.cos(th) * q, a) + np.outer(np.sin(th) * q, b) + n * hh * h)
        U.append(np.column_stack([np.cos(th) * rr * r, np.sin(th) * rr * r]))
    V.append([c + n * h])
    U.append([[0, 0]])
    V, U = np.vstack(V), np.vstack(U)
    U = U / 2.5 + [R.random(), (VM[0] + VM[1]) / 2 + R.uniform(-.045, .045)]
    i = np.arange(k)
    F = [np.stack([i, (i + 1) % k, k + (i + 1) % k, k + i], 1), np.stack([k + i, k + (i + 1) % k, np.full(k, 2 * k)], 1)]
    g.add(V, F, U, np.clip(np.asarray(col) * np.concatenate([np.full(k, .55), np.full(k, .95), [1.1]])[:, None], .02, 1))


def moss_cushions():
    g = G('moss', 'thatch')
    tree = roof_tree()
    made = tries = 0
    while made < 820 and tries < 9000:
        tries += 1
        s, x = R.uniform(-SE, SE), R.uniform(-XE + .05, XE - .05)
        p, n = drop(tree, s, x)
        if p is None or mossy(p[None], np.array([s]))[0] < R.uniform(.08, .40):
            continue
        wide = R.uniform(.03, .11)
        for _ in range(R.integers(6, 34)):
            r = float(np.clip(R.lognormal(-3.85, .45), .009, .055))
            q, m = drop(tree, float(np.clip(s + R.normal(0, wide * 1.4), -SE + .03, SE - .03)), float(np.clip(x + R.normal(0, wide), -XE + .03, XE - .03)))
            if q is None:
                continue
            cushion(g, q, n, r, r * R.uniform(.22, .48), np.array([.50, .55, .50]) * R.lognormal(0, .24) * (1 + R.normal(0, .05, 3)))
            made += 1
    # and on the wall: low ledges, sills and the damp foot
    n = 0
    while n < 110:
        f = list(FACES)[R.choice(4, p=[.18, .16, .46, .20])]
        u, z = R.uniform(-FACES[f][2], FACES[f][2]), R.exponential(.32)
        if z > 1.9 or any(o['face'] == f and abs(u - o['u']) < o['hw'] + .1 and z > o['z0'] - .1 for o in OPN):
            continue
        nn = face_dir(f)[2]
        r = float(np.clip(R.lognormal(-3.8, .4), .010, .05))
        cushion(g, wall_pt(f, u, z, -.004), nn + [0, 0, .7], r, r * .6, np.array([.42, .47, .42]) * R.lognormal(0, .2))
        n += 1


def roof_tree():
    from mathutils.bvhtree import BVHTree
    V, F, n = [], [], 0
    for k in ('roof_thatch', 'roof_bundles', 'roof_ridge'):
        g = GEO[(k, 'thatch')]
        V.append(np.vstack(g.v))
        F += [q for f in g.f for q in (f + n).tolist()]
        n += g.n
    return BVHTree.FromPolygons(np.vstack(V).tolist(), F)


def drop(tree, s, x):
    """Topmost straw at (s, x), and the way out from it."""
    from mathutils import Vector
    y, z, ny, nz = (float(q) for q in base_curve(s, x))
    n = np.array([0, ny, nz])
    h = tree.ray_cast(Vector(np.array([x, y, z]) + n * .8), Vector(-n), .8)
    return (None, n) if h[0] is None else (np.array(h[0]), n)


def hazel():
    """Split hazel holds the coat (no iron): two lines and crossed spars each side of the ridge, one line above the eave."""
    g = G('roof_hazel', 'wood')
    tree = roof_tree()
    col = np.array([.50, .42, .33])

    def rod(a, b, r, n, lift=.45, sides=4):
        P = []
        for t in np.linspace(0, 1, n):
            p, m = drop(tree, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if p is not None:
                P.append(p + m * r * lift)
        if len(P) < 2:
            return
        P = np.array(P)
        if len(P) > 3:              # a stiff rod bridges the hollows
            Q = P.copy()
            Q[1:-1] = (P[:-2] + P[1:-1] * 2 + P[2:]) / 4
            P = np.where(Q[:, 2:] > P[:, 2:], Q, P)
        pole(g, P, r * np.linspace(1.1, .8, len(P)), col * R.lognormal(0, .16), sides=sides, lump=.2)
    for sg in (-1, 1):
        lines = []
        for d in (.20, .58):
            x, j = -XE + .05, 0
            wob = R.uniform(0, 9)
            f = lambda q, d=d, wob=wob: sg * (d + .035 * float(vnoise(np.array([q * .9, wob, 0.]), 163)))
            while x < XE - .25:
                l = min(R.uniform(1.2, 2.1), XE - .04 - x)
                rod((f(x) + R.normal(0, .012), x), (f(x + l) + R.normal(0, .012), x + l), R.uniform(.0115, .015), max(4, int(l / .28)))
                x += l - R.uniform(.08, .25)
            lines.append(f)
        x = -XE + .12
        while x < XE - .35:
            w = R.uniform(.30, .48)
            for a, b in ((0, 1), (1, 0)):
                if R.random() < .93:
                    e = R.normal(0, .02, 4)
                    rod((lines[a](x) + sg * (.03 if a else -.03) + e[0], x + e[1]), (lines[b](x + w) + sg * (.03 if b else -.03) + e[2], x + w + e[3]), R.uniform(.0085, .0115), 4, .9, 4)
            x += w * R.uniform(.9, 1.2)
        x = -XE + R.uniform(.1, .4)
        while x < XE - .3:
            l = min(R.uniform(1.3, 2.3), XE - .06 - x)
            a, b = sg * (SE - .47 + R.normal(0, .025)), sg * (SE - .47 + R.normal(0, .025))
            rod((a, x), (b, x + l), R.uniform(.009, .0125), max(4, int(l / .28)))
            for q in np.arange(x + .1, x + l, .42):
                q = q + R.normal(0, .05)
                m = a + (b - a) * np.clip((q - x) / l, 0, 1)
                rod((m - sg * .05, q - .012), (m + sg * .05, q + .012), .006, 3, 2.2, 4)
            x += l - R.uniform(-.2, .2)


def straws(FR):
    """Cut and loose straw ends: at every butt, the ridge skirt, thick on the eave and verge, strays elsewhere. Two triangles each."""
    g = G('roof_straw', 'thatch')
    rows = [(np.concatenate([q[0] for q in FR if q[3] == k]), np.concatenate([q[1] for q in FR if q[3] == k]), np.concatenate([q[2] for q in FR if q[3] == k]), k) for k in 'br']
    n_e, n_v, n_t = 2300, 2600, 1700
    s, x = np.sign(R.uniform(-1, 1, n_e)) * (SE - .008), R.uniform(-XE + .03, XE - .03, n_e)
    fr = R.uniform(.05, .98, n_e)
    rows.append((s - np.sign(s) * .05 * np.clip(.6 - fr, 0, 1), x, off_full(s, x) * fr, 'e'))
    s, x = R.uniform(-SE + .06, SE - .06, n_v), np.sign(R.uniform(-1, 1, n_v)) * (XE - .008)
    fr = R.uniform(.05, 1., n_v)
    rows.append((s, x - np.sign(x) * .05 * np.clip(.6 - fr, 0, 1), off_full(s, x) * fr, 'v'))
    s, x = np.sign(R.uniform(-1, 1, n_t)) * SE * np.sqrt(R.uniform(.02, .93, n_t)), R.uniform(-XE + .1, XE - .1, n_t)
    rows.append((s, x, off_full(s, x) + .012, 't'))
    for s, x, o, kind in rows:
        n = len(s)
        A0 = surf(edge_s(s, x), edge_x(s, x), o)
        dn = surf(edge_s(s + np.sign(s) * .02, x), edge_x(s, x), o) - A0
        dn /= np.linalg.norm(dn, axis=1, keepdims=True)
        y, z, ny, nz = base_curve(s, x)
        N_ = np.stack([0 * ny, ny, nz], 1)
        side = np.tile([1., 0, 0], (n, 1))
        long = np.where(R.random(n) < .10, R.uniform(1.8, 3.4, n), 1)
        if kind in 'br':
            L = R.gamma(4, .0135, n) * np.minimum(long, 1.8) + .012
            d = dn + side * R.normal(0, .20, (n, 1)) + N_ * R.normal(-.02, .07, (n, 1)) - np.array([0, 0, .03])
        elif kind == 'e':
            L = R.gamma(3, .011, n) * long + .008
            d = dn + side * R.normal(0, .26, (n, 1)) + N_ * R.normal(-.05, .16, (n, 1)) - np.array([0, 0, .28])
        elif kind == 'v':
            L = R.gamma(3, .009, n) * long + .008
            d = dn * R.uniform(.5, 1.3, (n, 1)) + side * np.sign(x)[:, None] * R.uniform(.25, 1.0, (n, 1)) + N_ * R.normal(-.05, .2, (n, 1))
        else:
            L = R.gamma(4, .022, n) + .03
            d = dn + side * R.normal(0, .30, (n, 1)) + N_ * np.abs(R.normal(.02, .09, (n, 1)))
        w = R.uniform(.0035, .0085, n)
        back = {'t': 0., 'b': .05, 'r': .05}.get(kind, .025)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        ws = np.cross(d, N_ + R.normal(0, .5, (n, 3)))
        ws /= np.linalg.norm(ws, axis=1, keepdims=True)
        a, b = A0 - d * back, A0 + d * L[:, None]
        b[:, 2] -= L * L * 1.6
        V = np.stack([a - ws * w[:, None] / 2, a + ws * w[:, None] / 2, b + ws * w[:, None] * .35, b - ws * w[:, None] * .35], 1).reshape(-1, 3)
        q = np.arange(4 * n).reshape(n, 4)
        u0, v0 = R.random(n), R.uniform(.60, .98, n)
        ln, dw = (L + back) / 2.5, w / 2.5
        U = np.stack([np.stack([u0, v0], 1), np.stack([u0 + dw, v0], 1), np.stack([u0 + dw, v0 - ln], 1), np.stack([u0, v0 - ln], 1)], 1).reshape(-1, 2)
        c = thatch_col(A0, s, np.ones(n)) * R.lognormal(.02 if kind in 'br' else .08, .20 if kind in 'br' else .32, (n, 1))
        if kind in 'ev':
            c = c * .88
        g.add(V, [q], U, np.clip(np.repeat(c, 4, 0), .02, 1))


# ---------------------------------------------------------------- grass at the wall foot (geometry blades)
def tufts():
    g = G('foot_grass', 'thatch')
    dr = next(o for o in OPN if o['door'])
    n = 0
    for face in FACES:
        hl = FACES[face][2]
        for u in np.arange(-hl, hl, .05):
            p = wall_pt(face, u, 0., 0.)
            d = vnoise(p * 1.2, 99) + .4 * vnoise(p * 4, 98)
            if d < R.uniform(-1.1, .55) or (face == 'front' and abs(u - dr['u']) < .8):
                continue
            nn = face_dir(face)[2]
            q = p + nn * (.02 + .30 * R.random() ** 1.6) + [0, 0, .012]
            k = R.integers(4, 8)
            a = R.uniform(0, 2 * np.pi, k)
            hgt = R.gamma(5, .026, k) * (1.1 + .4 * d) + .03
            lean = R.uniform(.1, .75, k)
            w = R.uniform(.002, .0042, k)
            dv = np.column_stack([np.cos(a), np.sin(a), 0 * a])
            sd = np.column_stack([-np.sin(a), np.cos(a), 0 * a])
            b0 = q + dv * R.uniform(0, .022, (k, 1))
            m0 = b0 + dv * (hgt * lean * .35)[:, None] + np.outer(hgt * .62, [0, 0, 1])
            t0 = b0 + dv * (hgt * lean)[:, None] + np.outer(hgt * (1 - lean * .25), [0, 0, 1])
            V = np.stack([b0 - sd * w[:, None], b0 + sd * w[:, None], m0 + sd * w[:, None] * .8, m0 - sd * w[:, None] * .8, t0], 1).reshape(-1, 3)
            i = np.arange(k)[:, None] * 5
            uv = np.tile([[R.random(), R.uniform(.45, .85)]], (5 * k, 1)) + np.tile(np.array([[0, 0], [.002, 0], [.002, .05], [0, .05], [.001, .08]]), (k, 1))
            c = np.where(R.random((k, 1)) < .28, np.array([[.62, .52, .30]]), np.array([[.24, .33, .085]])) * R.lognormal(0, .22, (k, 1))
            g.add(V, [i + [0, 1, 2, 3], i + [3, 2, 4]], uv, np.clip(np.repeat(c, 5, 0) * np.tile([.55, .55, 1, 1, 1.1], k)[:, None], .02, 1))
            n += k


# ---------------------------------------------------------------- build
openings()
quoins()
for fc_ in FACES:
    rubble(fc_)
    rubble(fc_, True)
core()
frames()
timbers()
thatch()
ground()
tufts()

MAPS = make_maps()
MATS = {'stone': material('dry_stone_rock', MAPS['stone']), 'thatch': material('straw_thatch', MAPS['thatch']),
        'wood': material('weathered_oak', MAPS['wood']), 'earth': material('beaten_earth', MAPS['earth'])}
SHARP = {'stone': 33, 'wood': 40, 'thatch': 70, 'earth': 180}
root = bpy.data.objects.new('building', None)
sc.collection.objects.link(root)


def to_mesh(name, g, mat):
    me = bpy.data.meshes.new(name)
    V = np.vstack(g.v)
    C = np.vstack(g.c)
    sizes = np.concatenate([np.full(len(f), f.shape[1]) for f in g.f])
    idx = np.concatenate([f.ravel() for f in g.f])
    uv = np.concatenate([np.asarray(u, float).reshape(-1, 2) for u in g.uv])
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype('f').ravel())
    me.loops.add(len(idx))
    me.loops.foreach_set('vertex_index', idx.astype('i'))
    me.polygons.add(len(sizes))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype('i'))
    me.update(calc_edges=True)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype('f').ravel())
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', np.column_stack([C, np.ones(len(C))]).astype('f').ravel())
    me.color_attributes.active_color = ca
    me.polygons.foreach_set('use_smooth', [True] * len(sizes))
    me.validate()
    if SHARP[mat] < 180:
        me.set_sharp_from_angle(angle=math.radians(SHARP[mat]))
    me.materials.append(MATS[mat])
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


TRI = {}
for (name, mat), g in GEO.items():
    o = to_mesh(name, g, mat)
    o.parent = NODES.get(name, root)
    TRI[name] = int(sum(len(f) * (f.shape[1] - 2) for f in g.f))
    if name in ('ground_bank', 'foot_grass'):
        o['tw_ground'] = 1
for e in NODES.values():
    e.parent = root


def empty(name, loc, rz, tw):
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    e.location, e.rotation_euler, e.parent = loc, (0, 0, rz), root
    e['tw'] = json.dumps(tw)


for r in P['rooms']:
    x0, y0, x1, y1 = r['clear']
    cl = [round(x0 - HX, 3), round(y0 - HY, 3), round(x1 - HX, 3), round(y1 - HY, 3)]
    empty('room_' + r['id'], ((cl[0] + cl[2]) / 2, (cl[1] + cl[3]) / 2, 0), 0,
          {'use': 'room', 'room': r['id'], 'type': r['type'], 'floor': 0, 'clear': cl, 'z': 0., 'area_m2': r['area'], 'glazing_m2': r['glazing_m2'], 'habitable': r['type'] == 'main'})
RZ = {'+x': 0, '-x': math.pi, '+y': math.pi / 2, '-y': -math.pi / 2, 'all': 0}
for i, sl in enumerate(P['slots']):
    x0, y0, x1, y1, h = sl['box']
    loc = [(x0 + x1) / 2 - HX, (y0 + y1) / 2 - HY, sl.get('z', 0.)]
    if sl.get('mount') == 'wall':           # hangs from a peg, clear of the rough stones
        loc[0 if 'x' in sl['face'] else 1] += .075 * (1 if '+' in sl['face'] else -1)
    tw = {'use': 'slot', 'holds': sl['kind'], 'room': sl['room'], 'size': [round(x1 - x0, 3), round(y1 - y0, 3), h], 'face': sl['face'], 'uses': sl['uses']}
    tw.update({k: sl[k] for k in ('on', 'mount') if k in sl})
    empty('slot_%d_%s' % (i, sl['kind']), loc, RZ.get(sl['face'], 0), tw)
uses = sorted({u for sl in P['slots'] for u in sl['uses']} | {'open', 'enter', 'close', 'lock', 'look_out'})
root['tw'] = json.dumps({'kind': 'building', 'bedded_m': BED, 'era': sp['era'], 'type': sp['type'], 'id': BID, 'enterable': True, 'front_az': -math.pi / 2, 'storeys': 1, 'storey_h': P['storey_h'],
                         'wall_ext_m': TE, 'daylight_min': None, 'site': None, 'footprint_m': [W, D], 'headroom_min': sp['headroom'], 'rooms': len(P['rooms']), 'uses': [{'use': u} for u in uses],
                         'contents': [{'id': 'slot_%d' % i, 'kind': 'item', 'name': s['kind'].replace('_', ' '), 'uses': s['uses'], 'room': s['room']} for i, s in enumerate(P['slots'])],
                         'materials': [q[0] for q in QUAD] + ['reed_roof_03', 'wood_planks_grey', 'brown_mud_dry'], 'unplaced': P['unplaced'],
                         'sources': 'Poly Haven CC0 scans; original geometry from cottage_real.py, rooms from plan.py (no copied buildings)'})
print('TRIS', sum(TRI.values()), json.dumps(TRI))


def lods():
    """_LOD1 (about a third) and _LOD2 (about 8 %) beside every LOD0 mesh, on the same hinge node; loose straw and grass
    are thinned and widened instead of collapsed."""
    count = {1: 0, 2: 0}
    for o in [q for q in sc.objects if q.type == 'MESH']:
        fit = '_leaf' in o.name or o.name in ('joinery', 'walls_core', 'floor')      # parts that must keep clear of the openings
        for lv, share in (((1, .62), (2, .30)) if fit else ((1, .30), (2, .075))):
            if o.name == 'roof_hazel' and lv == 2:      # thinner than a pixel at that distance
                continue
            if o.name in ('roof_straw', 'foot_grass'):
                if lv == 2:
                    continue
                g = next(v for k, v in GEO.items() if k[0] == o.name)
                k = 4 if o.name == 'roof_straw' else 5
                V, C = np.vstack(g.v).reshape(-1, k, 3), np.vstack(g.c).reshape(-1, k, 3)
                U = np.concatenate([np.asarray(u).reshape(-1, 4, 2) for u in g.uv if np.asarray(u).shape[1] == 4])
                pick = np.random.default_rng(3).random(len(V)) < .28
                V, C, U = V[pick], C[pick], U[pick]
                mid = (V[:, [0, 3]] + V[:, [1, 2]]) / 2
                V[:, [0, 3]] = mid + (V[:, [0, 3]] - mid) * 1.8
                V[:, [1, 2]] = mid + (V[:, [1, 2]] - mid) * 1.8
                h = Geo()
                h.add(V[:, :4].reshape(-1, 3), [np.arange(4 * len(V)).reshape(-1, 4)], U.reshape(-1, 2), C[:, :4].reshape(-1, 3))
                q = to_mesh(o.name + '_LOD1', h, next(k_[1] for k_ in GEO if k_[0] == o.name))
            else:
                q = o.copy()
                q.data = o.data.copy()
                q.name = q.data.name = f'{o.name}_LOD{lv}'
                sc.collection.objects.link(q)
                m = q.modifiers.new('d', 'DECIMATE')
                m.ratio = share
                bpy.context.view_layer.update()
                me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                q.modifiers.clear()
                q.data = me
                me.name = q.name
                a_ = SHARP[next(k[1] for k in GEO if k[0] == o.name)]
                if a_ < 180:
                    me.set_sharp_from_angle(angle=math.radians(a_ + 8))
                if me.color_attributes:
                    me.color_attributes.active_color_index = 0
            q.parent = o.parent
            if o.get('tw_ground'):
                q['tw_ground'] = 1
            count[lv] += sum(len(p.vertices) - 2 for p in q.data.polygons)
    print('LODS', count)


if os.environ.get('LODS', '1') == '1':
    lods()
for o in sc.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE', export_image_format='AUTO', export_tangents=False)
try:
    import low_spec
    print('LOW_SPEC', low_spec.fix(OUT))
except Exception as ex:
    print('LOW_SPEC_FAIL', repr(ex)[:100])
print('COTTAGE_DONE', OUT, os.path.getsize(OUT))
