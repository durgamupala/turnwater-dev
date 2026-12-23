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
    # a coat is laid in hand-size bundles: their strands clump down the slope at every width from a straw to a hand
    rc = np.random.default_rng(12)
    hc = np.zeros((1280, 2048), np.float32)
    for (sr, sw), g_ in (((34, 1.9), .8), ((55, 4.2), 1.), ((90, 9.), .9), ((150, 22.), .7)):
        q_ = gaussian_filter(rc.standard_normal((1280, 2048)).astype(np.float32), (sr, sw), mode=('reflect', 'wrap'))
        hc += g_ * q_ / q_.std()
    hc /= hc.std()
    d = np.clip(d * np.clip(1 + (fine - 1) * .7, .3, 2.)[..., None], 0, .9)
    d = d * np.exp(.30 * np.clip(hc, -2.6, 2.) - .04)[..., None]
    d = np.clip(d * .40 / d.mean(), 0, .9)
    nn = np.concatenate([(n[..., :2] * 2 - 1) + (fn[..., :2] * 2 - 1) * .6, n[..., 2:] * 2 - 1], 2)
    nn[..., 0] -= np.clip(np.gradient(gaussian_filter(hc, .8, mode='wrap'), axis=1) * 2.4, -1.1, 1.1)
    nn[..., 1] += np.clip(np.gradient(hc, axis=0) * 2.4, -.5, .5)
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


def still_water():
    m = bpy.data.materials.new('still_water')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.022, .024, .018, 1)
    b.inputs['Roughness'].default_value = .06
    return m


def rusty():
    m = bpy.data.materials.new('rusted_iron')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.105, .060, .040, 1)
    b.inputs['Roughness'].default_value = .82
    b.inputs['Specular IOR Level'].default_value = .25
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
    base = -.17 * (1 - np.clip(np.abs(x) / HX, 0, 1) ** 2.2) * (.25 + .75 * r)
    return base + .075 * vnoise(np.stack(np.broadcast_arrays(x * .62 + 3, np.asarray(y) * .5, 0 * x), -1), 5)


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
        off = off + wob + .052           # the plan's room size is clear of the stones that bulge most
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
# no two lights alike: each was made for the shutter that was to hand  (half width, sill, head, shift along the wall)
_vary = {('front', 0): (.195, 1.14, 1.56, .10), ('front', 1): (.335, .86, 1.60, .06), ('front', 2): (.275, 1.04, 1.54, .22),
         ('back', 0): (.30, .98, 1.55, 0.), ('back', 1): (.20, 1.12, 1.52, 0.), ('back', 2): (.27, 1.0, 1.60, 0.), ('right', 0): (.215, 1.22, 1.72, .28)}
for f_ in ('front', 'back', 'left', 'right'):
    for k_, o_ in enumerate(sorted((o for o in OPN if o['face'] == f_ and not o['door']), key=lambda o: o['u'])):
        if (f_, k_) in _vary:
            o_['hw'], o_['z0'], o_['z1'], du_ = _vary[(f_, k_)]
            o_['u'] += du_
        o_['wood_head'] = (f_, k_) in (('front', 1), ('back', 0), ('back', 2))
print('OPENINGS', [(o['face'], round(o['u'], 2), o['hw'], o['z0'], o['z1']) for o in OPN])
REV = .19    # depth of the outer reveal, then the timber frame, then a wider inner reveal so the leaf folds back into it
SPL = .17

# ---------------------------------------------------------------- stone colours and faces
PAL = [((.62, .55, .455), 34), ((.68, .60, .48), 24), ((.54, .485, .41), 20), ((.64, .53, .41), 12), ((.57, .45, .36), 5), ((.72, .63, .46), 7), ((.51, .49, .455), 5)]     # one hill: buff sandstone, some iron-stained
_pc = np.array([p[0] for p in PAL]) * 1.04       # the maps hold real rock albedo (about .25)
_pw = np.array([p[1] for p in PAL], float)
_pw /= _pw.sum()


def tone(r=R):
    c = _pc[r.choice(len(PAL), p=_pw)]
    return np.clip(c * r.lognormal(0, .15) * (1 + r.normal(0, .016, 3)), .15, 1.)


LIME = 0.


def weather(p, c, nz, cavity, inner=False):
    """Vertex colour of a stone: damp dark foot, moss on ledges and low down, rain streaks, soot-dry inside."""
    p = np.asarray(p, float)
    c = np.broadcast_to(c, p.shape).copy()
    if LIME and not inner:          # what is left of last spring's limewash
        q = fbm(p * 2.1, 31) + .5 * vnoise(p * 7, 32)
        k = np.clip(LIME + q * .9, 0, 1)[:, None] * np.clip((p[:, 2:3] - .15) / .5, .1, 1)
        c = c * (1 - k) + np.array([.97, .93, .84]) * k
    if inner:
        c = c * .80 * (1 - .25 * np.clip(p[:, 2:3] - 1.7, 0, 1))
    else:
        c *= (1 + .22 * fbm(p * np.array([1.1, 1.1, .45]), 9))[:, None]
        c = damp(p, c)
        north = np.clip(p[:, 1] / HY, 0, 1) * np.clip(1.25 - p[:, 2] / 2.4, .15, 1) * .42
        m = fbm(p * 2.3, 15) * .9 + .3 * vnoise(p * 14, 16) + np.clip(nz, 0, 1) * .45 + north + .40 * np.clip(1 - p[:, 2] / .7, 0, 1) + .25 * cavity - .66
        m = np.clip(m * 2.4, 0, 1)[:, None] * .55
        c = c * (1 - m) + np.array([.30, .31, .13]) * (.8 + .5 * vnoise(p * 9, 4)[:, None]) * m
        # crusts of lichen, grey-white and now and then ochre, on the weather side and high up where it dries
        w_ = .16 * np.clip(p[:, 0] / HX, -1, 1) + .10 * np.clip(p[:, 2] / 2.2, 0, 1.3) + .22 * np.clip(nz, 0, 1)
        k = np.clip((fbm(p * 1.3, 25) + .55 * vnoise(p * 6.5, 26) + w_ - .52) * 3.2, 0, 1)[:, None] * .60 * np.clip((p[:, 2:3] - .3) / .4, 0, 1)
        och = np.clip(vnoise(p * .9, 27) * 4 - 1.4, 0, 1)[:, None]
        c = c * (1 - k) + (np.array([.80, .79, .70]) * (1 - och) + np.array([.80, .60, .27]) * och) * k
    return np.clip(c * (1 - .42 * cavity[:, None]), .02, 1)


def damp(p, c):
    """Rain splashes soil up the wall: brown film to 25-45 cm, and a wet dark line where stone meets earth."""
    p = np.asarray(p, float)
    top = .46 + .15 * vnoise(p * [1.4, 1.4, 0], 17) + .07 * vnoise(p * [6, 6, 0], 18)
    k = np.clip((top - p[..., 2]) / .20, 0, 1)[..., None]
    k = k * (.75 + .35 * vnoise(p * 7, 19)[..., None])
    c = c * (1 - .70 * k) + np.array([.33, .255, .17]) * .70 * k
    wet = np.clip(1 - p[..., 2] / (.24 + .05 * vnoise(p * [3, 3, 0], 21)), 0, 1)[..., None]
    return c * (1 - .30 * k) * (1 - .55 * wet)


def atlas(ext, r=R):
    """A random window in one of the four scans, big enough for a stone reaching ext metres from its centre: f(metres 2D) -> uv."""
    w = np.array([.40, .30, .07, .23]) * [QUAD[q][1] / 2 > 2.1 * ext + .02 for q in range(4)]
    q = r.choice(4, p=w / w.sum()) if w.sum() else 2
    m = max(QUAD[q][1] / 2, 2 * ext + .04)          # half a scan per quadrant; a stone never runs off it (that smeared)
    ang = r.choice([0, math.pi]) + r.normal(0, .25)
    ca, sa = math.cos(ang), math.sin(ang)
    e = min(ext / m + .008, .5)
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
BEDS = [-.24]
while BEDS[-1] < 5.2:           # bed heights shared by all four walls: mostly flat slabs, now and then a thick course
    q_ = BEDS[-1]
    BEDS.append(q_ + (R.uniform(.22, .30) if len(BEDS) < 3 else R.choice([.08, .115, .15, .19, .25], p=[.12, .20, .26, .26, .16] if q_ < 1. else [.24, .30, .26, .15, .05]) * R.uniform(.9, 1.12)))


def coursed(hl, zlo, zhi, free, fixed, res):
    """Rubble brought to courses: every stone lies flat, longer than it is high, breaking the joint below; some courses are
    made up of two thin slabs, some stones rise through two courses."""
    out, below, jump = [], [], []
    f = free.copy()
    for q in fixed:
        f[max(0, int((q[1] - zlo) / res)):max(0, int((q[3] - zlo) / res)), max(0, int((q[0] + hl) / res)):max(0, int((q[2] + hl) / res))] = False
    for a, b in zip(BEDS, BEDS[1:]):
        if a > zhi:
            break
        h = b - a
        j0, j1 = max(0, int((a - zlo) / res)), max(1, int((b - zlo) / res))
        col = f[j0:j1].mean(0) > .5 if j1 > j0 and j0 < f.shape[0] else np.zeros(f.shape[1], bool)
        for u0, u1 in jump:
            col[max(0, int((u0 + hl) / res)):int((u1 + hl) / res)] = False
        jump, here = [], []
        e = np.flatnonzero(np.diff(np.concatenate([[0], col.astype(int), [0]])))
        for i0, i1 in zip(e[::2], e[1::2]):
            u, end = i0 * res - hl, i1 * res - hl
            while u < end - .02:
                w = float(np.clip(h * R.lognormal(.93, .42), .13, .80))
                if a < 0:
                    w = max(w, R.uniform(.34, .72))
                v = u + w
                for q in below:
                    if abs(v - q) < .045:
                        v = q + (.06 if v >= q else -.06)
                if end - v < .11:
                    v = end
                w = v - u
                k = R.random()
                if h > .15 and w > .24 and k < .45:            # two thin slabs in a thick course
                    m = h * R.uniform(.35, .65)
                    out += [(u, a, v, a + m), (u, a + m, v, b)]
                    if w > .42 and R.random() < .6:
                        c = u + w * R.uniform(.35, .65)
                        out[-1:] = [(u, a + m, c, b), (c, a + m, v, b)]
                elif k > .90 and w > .26 and a > 0 and h < .17:         # a big one through two courses
                    b2 = BEDS[BEDS.index(b) + 1] if b < BEDS[-1] else b
                    if b2 - a < w * 1.02 and f[j0:max(j1, int((b2 - zlo) / res)), max(0, int((u + hl) / res)):int((v + hl) / res)].mean() > .97:
                        out.append((u, a, v, b2))
                        jump.append((u, v))
                    else:
                        out.append((u, a, v, b))
                else:
                    out.append((u, a, v, b))
                here.append(v)
                u = v
        below = here
    return out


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
    if not inner:
        boxes = coursed(hl, zlo, zhi, allowed & ~hole, fixed, res)
        occ[:] = True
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
    pu, pz = uu + warp(ws, .035 if inner else .022), zz + warp(ws + 5, .055 if inner else .050)
    info = []
    for b, q in enumerate(boxes + fixed):
        fx = b >= nB
        cu, cz, a, h = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, (q[2] - q[0]) / 2, (q[3] - q[1]) / 2
        th = 0 if fx else R.normal(0, .055 if inner else .034) * min(1, .2 / a)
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
            dist = np.where(dist < 0, -9., dist - .01)       # a corner or jamb stone keeps its whole place
        hit = dist < best[s]
        best[s][hit] = dist[hit]
        lab[s][hit] = b
    lab[~allowed | hole] = -2
    lab[best > (.05 if inner else .045)] = -1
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
        gap = R.uniform(.25, .75) if inner else R.uniform(.35, .95) + (.6 if R.random() < .12 else 0)
        rad_ = np.maximum(steps[far] - gap, .8)
        pts = np.stack([rad_ * dirs[:, 0], rad_ * dirs[:, 1]], 1) * res
        size = math.sqrt(reg.sum()) * res
        n = int(np.clip(round(6.2 + size * (9 if not inner else 1)), 5, 6 if inner else 12))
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
            st = R.uniform(1.6, 3.2)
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


PINS = 190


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
        n, i = k, 0
        ta, _, na = face_dir(fa)
        tb, _, nb = face_dir(fb)
        while BEDS[i] < ZW + .02:
            j, want = i + 1, R.uniform(.20, .42)      # each corner stone is one to three courses high
            while BEDS[j] - BEDS[i] < want - .05 and j - i < 3:
                j += 1
            z, h = BEDS[i], BEDS[j] - BEDS[i]
            long, short = R.uniform(.52, .95), R.uniform(.26, .42)
            la, lb = (long, short) if n % 2 else (short, long)
            zc = z + h / 2
            jo = np.clip(R.normal(.008, .015, 2), -.008, .036) * [1, 1]
            ka, kb = FACES[fa][2], FACES[fb][2]
            # block in the corner's own frame: along -ta (into face a) and +tb
            corner = wall_pt(fa, ka, zc, 0.)
            c = corner + ta * (jo[0] - la / 2) + tb * (lb / 2 - jo[1])
            th = float(np.clip(R.normal(0, .045), -.009 / long, .009 / long)) * 2      # never sinks into the mortar
            ax = np.array([ta * math.cos(th) + tb * math.sin(th), tb * math.cos(th) - ta * math.sin(th), [0, 0, 1]])
            block(g, c, (la / 2, lb / 2, h / 2 - R.uniform(.004, .009)), ax, rad=.024, seg=.13, rough=1.25)
            BLOCKS.setdefault((fa, False), []).append((ka - la + jo[0] + .010, z, ka, z + h))
            BLOCKS.setdefault((fb, False), []).append((-kb, z, -kb + lb - jo[1] - .010, z + h))
            i = j
            n += 1


def openings():
    global LIME
    g = G('walls_stone', 'stone')
    for o in OPN:
        LIME = .62 if o['face'] == 'front' else 0.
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
                    h = R.choice([.10, .15, .20, .28]) * R.uniform(.85, 1.2) if not inner else R.uniform(.15, .32)
                    if top - z - h < .10:
                        h = top - z
                    l = R.uniform(.32, .62) if k % 2 else R.uniform(.14, .27)
                    if inner:
                        l *= .8
                    l = min(l, room[s])
                    zc = z + h / 2
                    face_p = wall_pt(f, u0 + s * (e + l / 2), zc, 0., inner)
                    d = max(R.normal(.004, .010), -.006)
                    c = face_p + (n * (d - dep / 2) if not inner else -n * (d - dep / 2))
                    ax = np.array([t * s, n * s if False else n, up])
                    hide = {'-y', '+x' if s > 0 else '-x'} if not inner else {'+y', '+x' if s > 0 else '-x'}
                    c = c + t * s * (R.uniform(0, .012) if inner else np.clip(R.normal(.010, .013), -.008, .034))       # no jamb is a ruled line
                    th = 0 if inner else R.normal(0, .030)
                    ax = np.array([t * math.cos(th) + n * math.sin(th), n * math.cos(th) - t * math.sin(th), up])
                    block(g, c, (l / 2, dep / 2, h / 2 - .004), ax, hide=hide, rad=.022, seg=.2 if inner else .12, inner=inner, rough=.95 if inner else 1.25)
                    a, b = sorted((u0 + s * e, u0 + s * (e + l - .012)))
                    BLOCKS.setdefault((f, inner), []).append((a, z, b, z + h))
                    z += h
                    k += 1
            # lintel: one long stone outside, a hewn timber inside
            lh = R.uniform(.19, .23) if o['door'] else R.uniform(.13, .18)
            ov = np.minimum(R.uniform(.20, .32, 2), [room[-1], room[1]])
            uL, uR = u0 - e - ov[0], u0 + e + ov[1]
            z0 = o['z1'] + (.02 if inner else 0)
            c = wall_pt(f, (uL + uR) / 2, z0 + lh / 2, 0., inner)
            if not inner and (o['door'] or o.get('wood_head')):      # a hewn oak head, silvered and split
                for q_, d_ in ((.085, .075), (.20, .06)):
                    beam(G('joinery', 'wood'), c + n * (.018 - q_) - t * (uR - uL) / 2, c + n * (.018 - q_) + t * (uR - uL) / 2, d_, lh / 2 - .004, (.66, .60, .51), wob=.016)
            elif not inner:
                block(g, c + n * (.012 - .15), ((uR - uL) / 2, .15, lh / 2), np.array([t, n, up]), hide=('-y',), rad=.024, seg=.13, col=tone() * .95, rough=1.3)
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
    LIME = 0.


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
            f = lambda x, y: np.stack(np.broadcast_arrays((x / sides * c + twist * y) / THM[0] + off, VS[1] - .01 - (1.4 - np.abs(np.asarray(y) % 2.8 - 1.4)) / THM[1]), -1)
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
        beam(g, (x + pw / 2, y, z0), (x + pw / 2 + R.normal(0, .002), y, z1), th, pw / 2 - (R.uniform(.003, .0065) if h > 1 else R.uniform(.002, .0045)), base, wob=.004, side=(0, 1, 0))
        c = g.c[-1]
        v = g.v[-1]
        if h > 1:           # wet and splashed at the foot, dark with hands round the latch, bleached between
            hand = np.exp(-((v[:, 0] - w + .17) / .13) ** 2 - ((v[:, 2] - 1.10) / .24) ** 2)
            k_ = (1 - .55 * np.clip(1 - v[:, 2] / .38, 0, 1)) * (1 - .55 * hand) * R.uniform(.66, 1.12)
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
    # outside: hand-forged iron straps, tapered to a leaf end, clenched nails
    gi = G(name + '_leaf_iron', 'iron')
    NODES[name + '_leaf_iron'] = e
    rust = np.array([1., .90, .82])
    bz = (.30, 1.50) if h > 1 else (.11, h - .11)
    hz = .025 if h > 1 else .013
    x0, x1 = (.045, w - .14) if h > 1 else (.040, w - .11)
    for z in bz:
        dz = R.normal(0, .006)
        P = [(x0 + (x1 - x0) * q, -.0545, z + dz * q) for q in (0, .33, .68, 1)]
        for a, b, k in zip(P, P[1:], (1., .82, .66)):
            beam(gi, a, b, hz * k, .0032, rust * R.uniform(.75, 1.), wob=.0015, side=(0, 0, 1))
        beam(gi, (x1 - .02, -.0547, z + dz), (x1 + .045, -.0547, z + dz), hz * 1.05, .0034, rust * .9, wob=.004, side=(0, 0, 1))
        for q in np.linspace(.08, .97, 5 if h > 1 else 3):
            px = x0 + (x1 - x0) * q
            pole(gi, [(px, -.0615, z + dz * q), (px, -.0560, z + dz * q)], [.005, .0085], rust * .7, sides=6, lump=.1)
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
    col = np.array(WEAR_WOOD) * 1.05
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
            us = set(np.round(np.linspace(-hl + (0 if inner else .035), hl - (0 if inner else .035), int(hl * 2 / (.4 if inner else .155))), 4))
            zs = set(np.round(np.arange(-BED, 5.2, .4 if inner else .155), 4))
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
            q3 = np.stack([uu, zz, 0 * uu + hash_face(face) * 7], -1)
            corner = np.clip((np.abs(uu) - hl + 1.1) / .3, 0, 1)
            flush = np.clip(fbm(q3 * .75, 205) * 2.2 + .25, 0, 1)
            deep = -.050 if inner else -.026 - .004 * corner + .020 * flush + .010 * vnoise(q3 * 7, 3) - .034 * np.clip(vnoise(q3 * 2.3, 6) - .35, 0, 1)     # washed out here and there
            p = wall_pt(face, uu, zc, deep + 0 * uu, inner)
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
            if not inner:           # earth and lime, pale where dry, brown with soil at the foot
                pp = p.reshape(-1, 3)
                col = damp(pp, (np.array([.58, .50, .40]) + np.array([.24, .23, .22]) * flush.reshape(-1, 1)) * (1 + .34 * fbm(pp * 1.8, 2) + .16 * vnoise(pp * 6, 7))[:, None])
            g.add(p.reshape(-1, 3), [q], uv, np.clip(col, .02, 1))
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
        for u in np.linspace(-hl, hl, int(2 * hl / .11), endpoint=False):
            L.append((face, u))
    prof = [(-.10, None), (.015, 1.15), (.08, .98), (.17, .84), (.27, .72), (.36, .54), (.46, .56), (.58, .40), (.74, .04), (.95, -.9)]     # a gutter worn by the drip of the eave, then a low lip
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
            j = 1 + .30 * vnoise(np.array([p[0] * 1.3, p[1] * 1.3, 0.]), 81) + (.34 * vnoise(np.array([p[0] * 4.1, p[1] * 4.1, 0.]), 281) if d > .5 else 0) + {'front': .12, 'back': -.25}.get(face, -.08)
            q = p + nn * (d * j if d > .05 else d)
            amp = .062 * (1 + .55 * vnoise(np.array([p[0] * .9, p[1] * .9, 3.]), 82))
            door = math.exp(-((u - dr['u']) / .75) ** 4) if face == 'front' else 0
            hh = 1.1 if h is None else h
            q[2] = (amp * hh * (1 - door) + (.030 if h is None or h > 0 else -.02) * door) + .010 * vnoise(q * 6, 83) * (0 if h is not None and h < 0 else 1)
            V.append(q)
    V = np.array(V)
    idx = np.arange(len(V)).reshape(len(prof), n)
    idx = np.column_stack([idx, idx[:, 0]])
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    m = np.clip(.55 + 1.1 * fbm(V * 1.7, 84), 0, 1)[:, None]
    ddoor = np.clip(1.6 - np.hypot(V[:, 0] - dr['u'], (V[:, 1] + HY) * .7), 0, 1)[:, None]
    out_ = np.maximum(np.abs(V[:, 0]) - HX, np.abs(V[:, 1]) - HY)[:, None]
    m = m * (1 - ddoor) * np.clip((out_ - .45) / .3, .12, 1)
    drip = np.exp(-((out_ - .38) / .07) ** 2) * (np.abs(V[:, 1:2]) > HY)
    col = np.array([.70, .60, .47]) * (1 - m) + np.array([.34, .35, .18]) * m
    col = col * (1 - .34 * drip) * (1 - .30 * np.exp(-np.maximum(out_, 0) / .05))
    g.add(V, [q], V[:, :2] / 1.3, np.clip(col * (1 + .3 * fbm(V * 5, 85))[:, None], .03, 1))
    # trodden earth from the door out into the grass, ragged edge
    u = dr['u']
    X, Y = np.meshgrid(np.linspace(-1.35, 1.35, 46), np.linspace(0, 5.6, 84))
    q3 = np.stack([X + u, Y, 0 * X], -1)
    e = np.abs(X - .34 * np.sin(Y * .8) - .10 * vnoise(q3 * [0, 1.2, 0], 86)) / ((.86 - .075 * Y) * (1 + .42 * vnoise(q3 * 2.1, 87) + .42 * vnoise(q3 * 5.5, 88) + .22 * vnoise(q3 * 13, 188)))
    fade = np.clip((5.4 - Y) / 2.4, 0, 1)
    # worn bare at the sill, then only patches of earth between the turf: no rim, no end
    worn = np.clip((Y - .7) / 1.9, 0, 1)
    Z = .032 - .030 * e ** 3 - .030 * (1 - fade) + .008 * vnoise(q3 * 5, 89) - worn * (.014 + .046 * np.maximum(vnoise(q3 * [2.3, 1.5, 0], 90), -.35) + .034 * vnoise(q3 * 6, 91) + .012 * vnoise(q3 * 14, 191))
    Z = np.maximum(Z, -.06)
    turf = np.clip(e * .75 + worn * .35 + .35 * vnoise(q3 * 7, 192) - .30, 0, .85)[..., None]        # roots and dead grass trodden into the edges
    c = np.array([.66, .56, .43]) * (1 - turf) + np.array([.33, .285, .165]) * turf
    c = c * (1 + .30 * fbm(q3 * 2.2, 100) + .14 * vnoise(q3 * 9, 193))[..., None]
    q = quads(*X.shape, flip=True)
    q = q[Z.ravel()[q].max(1) > .001]       # nothing buried
    G('ground_path', 'earth').add(np.stack([X + u, -HY - Y, Z], -1).reshape(-1, 3), [q], (np.stack([X, Y], -1) / 1.3 + .37).reshape(-1, 2), np.clip(c, .03, 1).reshape(-1, 3))
    s = G('flags', 'stone')
    ax = np.eye(3)
    u = dr['u']
    for x, y, a, b in ((u - .02, -HY - .07, .56, .29), (u - .33, -HY - .43, .27, .18), (u + .25, -HY - .47, .31, .21), (u - .10, -HY - .92, .30, .23), (u + .52, -HY - .95, .22, .18), (u + .12, -HY - 1.42, .27, .21)):
        th = R.normal(0, .12)
        ax = np.array([[math.cos(th), math.sin(th), 0], [-math.sin(th), math.cos(th), 0], [0, 0, 1.]])
        block(s, (x, y, (-.012 if y > -HY - .1 else -.024) + R.uniform(-.004, .004)), (a, b, .05), ax, hide=('-z',), rad=.03, seg=.17 if y > -HY - .1 else .22, col=tone() * .8, rough=.7, dish=.020 if y > -HY - .1 else 0)
    for k in range(26):         # stones shed at the foot
        f = list(FACES)[R.integers(4)] if k > 7 else 'right'
        uu = R.uniform(-FACES[f][2], FACES[f][2])
        if f == 'front' and abs(uu - u) < 1.1:
            continue
        p = wall_pt(f, uu, 0., R.uniform(.12, .62))
        z = R.uniform(.03, .065) if k > 5 else R.uniform(.07, .12)
        th = R.uniform(0, 6)
        ax = np.array([[math.cos(th), math.sin(th), 0], [-math.sin(th), math.cos(th), 0], [0, 0, 1.]])
        block(s, (p[0], p[1], .02 + z * .35), (z * R.uniform(1, 1.9), z * R.uniform(.8, 1.4), z), ax, hide=('-z',), rad=z * .7, seg=2. if z < .07 else .12, rough=1.1)
    for k in range(330):        # gravel the drip has washed clean, and grit all over the strip
        f = ('front', 'back')[k % 2] if k < 200 else list(FACES)[R.integers(4)]
        uu = R.uniform(-FACES[f][2] - .15, FACES[f][2] + .15)
        p = wall_pt(f, uu, 0., R.normal(.38, .045) if k < 200 else R.uniform(.05, .7))
        r_ = min(R.gamma(5, .0032) + .006, .008 if f == 'front' and abs(uu - u) < .9 else .05)        # nothing to stub a toe on at the door
        b_ = np.arange(6) / 6 * 2 * np.pi + R.uniform(0, 1)
        sx, sy, th = R.uniform(.8, 1.7), R.uniform(.7, 1.1), R.uniform(0, 3)
        V = [[0, 0, r_ * .8]]
        for f_, h_ in ((.72, .5), (1., -.35)):
            q_ = r_ * f_ * R.uniform(.8, 1.2, 6)
            V += list(np.column_stack([q_ * np.cos(b_) * sx, q_ * np.sin(b_) * sy, np.full(6, r_ * h_)]))
        V = np.array(V)
        V[:, :2] = V[:, :2] @ [[math.cos(th), math.sin(th)], [-math.sin(th), math.cos(th)]]
        i_ = np.arange(6)
        s.add(V + [p[0], p[1], .036 + r_ * .2], [np.stack([0 * i_, 1 + i_, 1 + (i_ + 1) % 6], 1), np.stack([1 + i_, 7 + i_, 7 + (i_ + 1) % 6, 1 + (i_ + 1) % 6], 1)],
              atlas(.05)(V[:, :2]), np.clip(tone() * R.uniform(.8, 1.35), .02, 1))


# ---------------------------------------------------------------- things in use, each its own node
OAKY, ENDS = np.array([.50, .43, .35]), np.array([.80, .64, .44])


def ground_at(u, d): return .045


def log(g, p, ax, L, r, kind, th, bark=None):
    """One billet lying along ax: round, half or quarter; pale cut ends, bark or split face along it."""
    k = {'round': 8, 'half': 6, 'quarter': 5}[kind]
    if kind == 'round':
        b = np.arange(8) / 8 * 2 * np.pi
        o = np.column_stack([np.cos(b), np.sin(b)]) * R.uniform(.88, 1.08, (8, 1))
    elif kind == 'half':
        b = np.linspace(0, np.pi, 5)
        o = np.vstack([np.column_stack([np.cos(b), np.sin(b)]), [[.05, -.08]]]) - [0, .35]
    else:
        b = np.linspace(0, np.pi / 2, 4)
        o = np.vstack([np.column_stack([np.cos(b), np.sin(b)]) * 1.25, [[0, 0]]])
        k = 5
        o = o - o.mean(0)
    o = o[:k] * r
    c_, s_ = math.cos(th), math.sin(th)
    o = o @ np.array([[c_, s_], [-s_, c_]])
    ax = np.asarray(ax, float) / np.linalg.norm(ax)
    a = np.cross([0, 0, 1.], ax)
    a /= np.linalg.norm(a)
    b2 = np.cross(ax, a)
    i = np.arange(k)
    V = np.concatenate([np.asarray(p) + np.outer(o[:, 0] * f, a) + np.outer(o[:, 1] * f, b2) + ax * (q * L / 2) for q, f in ((-1, 1.), (-.1, 1.03), (1, .97))])
    V += R.normal(0, .003, V.shape)
    pl, off = R.integers(5), R.random()
    per = np.linspace(-.12, .12, k + 1)
    F = np.concatenate([np.stack([t * k + i, t * k + (i + 1) % k, (t + 1) * k + (i + 1) % k, (t + 1) * k + i], 1) for t in (0, 1)])
    U = np.concatenate([np.stack([wood_uv(per[i], t * L / 2, pl, off), wood_uv(per[i + 1], t * L / 2, pl, off), wood_uv(per[i + 1], (t + 1) * L / 2, pl, off), wood_uv(per[i], (t + 1) * L / 2, pl, off)], 1) for t in (0, 1)])
    side_ = np.tile((np.array([.34, .29, .24]) if bark is None else bark) * R.lognormal(0, .16), (k, 1))
    if kind != 'round':
        side_[-1] = ENDS * R.uniform(.55, .9)
        if kind == 'quarter':
            side_[[0, -2]] = ENDS * R.uniform(.5, .8)
    g.add(V, [F], [U], np.clip(np.tile(side_, (3, 1)), .02, 1))
    grey = R.uniform(0, 1)          # new cut to weathered
    ec = (ENDS * (1 - grey * .55) + np.array([.46, .43, .39]) * grey * .55) * R.lognormal(0, .10)
    for q, t in ((-1, 0), (1, 2)):
        W_ = np.vstack([V[t * k:t * k + k], V[t * k:t * k + k].mean(0) + ax * q * .002])
        T = np.stack([i, (i + 1) % k, np.full(k, k)], 1)
        T = T[:, ::-1] if q < 0 else T
        g.add(W_, [T], wood_uv(np.r_[o[:, 0], 0] * .9, np.r_[o[:, 1], 0] * .35, pl, off), np.clip(np.vstack([np.tile(ec * .62, (k, 1)), ec * 1.05]), .02, 1))


def props():
    fy = lambda u, z, d: wall_pt('front', u, z, d)
    # firewood under the eave, ends out, stacked by hand between two stakes
    g = G('prop_firewood', 'wood')
    u0, u1 = .92, 2.02
    for d in (.12, .34):
        a, b = fy(u0 - .05, .07, d), fy(u1 + .05, .07, d)
        pole(g, [a, (a + b) / 2, b], .035, OAKY * .7)
    top = lambda u: .74 + .12 * math.sin((u - u0) * 2.2 + .4) + .07 * float(vnoise(np.array([u * 3.1, 0., 0.]), 401))
    placed = []
    rng_u = np.arange(u0 + .03, u1, .012)
    hmap = np.full(len(rng_u), .105)
    for _ in range(900):            # drop each billet into the lowest place
        r = float(np.clip(R.gamma(9, .0058), .026, .085))
        w = max(1, int(r / .012 * .95))
        best = None
        for i in range(w, len(rng_u) - w):
            z = hmap[i - w:i + w + 1].max()
            if best is None or z < best[0] - .002:
                best = (z, i)
        if best is None:
            continue
        z, i = best
        if z + r > top(rng_u[i]):
            if len(placed) > 40 and R.random() < .5:
                break
            continue
        kind = R.choice(['round', 'half', 'quarter'], p=[.34, .30, .36])
        L = R.uniform(.31, .41)
        p = fy(rng_u[i], 0., .235 + R.normal(0, .018))
        log(g, [p[0], p[1], z + r * .92], [R.normal(0, .05), 1, R.normal(0, .03)], L, r * 1.03, kind, R.uniform(0, 6.3))
        hmap[i - w:i + w + 1] = z + r * 1.72 * np.sqrt(np.clip(1 - (np.arange(-w, w + 1) / (w + 1)) ** 2, .35, 1))
        placed.append(r)
    for u in (u0 - .03, u1 + .04):
        a = fy(u, 0., .28)
        pole(g, [a + [0, 0, -.1], a + [R.normal(0, .015), .01, .5], a + [R.normal(0, .03), .02, 1.0 + R.uniform(0, .12)]], .024, OAKY * .9)
    for q in ((1.25, .72, .5), (1.72, .83, 2.2), (.62, .78, 1.1)):
        p = fy(q[0], 0., q[1])
        r = R.uniform(.04, .06)
        log(g, [p[0], p[1], .035 + r], [math.cos(q[2]), math.sin(q[2]), 0], .34, r, 'quarter', R.uniform(0, 6))
    # chopping block, the axe left in it, chips round it
    g = G('prop_chopping_block', 'wood')
    c = fy(1.42, 0., 1.32)
    log(g, [c[0], c[1], .19], [.02, .03, 1.], .42, .20, 'round', 0.) if False else None
    b = np.linspace(0, 2 * np.pi, 13)[:-1]
    rr = .195 * R.uniform(.9, 1.1, 12)
    ring = lambda f, z: np.column_stack([c[0] + np.cos(b) * rr * f, c[1] + np.sin(b) * rr * f, np.full(12, z) + R.normal(0, .004, 12)])
    V = np.vstack([ring(1.14, -.03), ring(1.0, .16), ring(.98, .36), ring(.94, .375), ring(.5, .372), [[c[0], c[1], .368]]])
    i = np.arange(12)
    F = [np.stack([t * 12 + i, t * 12 + (i + 1) % 12, t * 12 + 12 + (i + 1) % 12, t * 12 + 12 + i], 1) for t in range(4)]
    T = np.stack([48 + i, 48 + (i + 1) % 12, np.full(12, 60)], 1)
    pu = lambda t: np.stack([wood_uv((i % 6) / 6 * .26 - .13, V[t * 12 + i, 2], 2, .3), wood_uv((i % 6 + 1) / 6 * .26 - .13, V[t * 12 + i, 2], 2, .3), wood_uv((i % 6 + 1) / 6 * .26 - .13, V[t * 12 + 12 + i, 2], 2, .3), wood_uv((i % 6) / 6 * .26 - .13, V[t * 12 + 12 + i, 2], 2, .3)], 1)
    flat_ = lambda q: wood_uv((V[q, 0] - c[0]) * .55, (V[q, 1] - c[1]) * .5, 3, .6)
    col = np.vstack([np.tile([.24, .20, .16], (12, 1)), np.tile([.34, .29, .235], (12, 1)), np.tile([.36, .31, .25], (12, 1)), np.tile([.52, .43, .32], (24, 1)), [[.60, .50, .37]]])
    g.add(V, F + [T], [pu(0), pu(1), pu(2), flat_(F[3]), flat_(T)], col)
    top_ = np.array([c[0] - .03, c[1] + .02, .372])
    dirn = np.array([-.62, -.35, .70])
    dirn /= np.linalg.norm(dirn)
    pts = [top_ + [.02, .01, .045] + dirn * t + [0, 0, -.05 * math.sin(t * 4)] for t in np.linspace(-.02, .66, 6)]
    pole(g, pts, np.array([.017, .015, .014, .014, .015, .018]), np.array([.72, .58, .41]), sides=7, lump=.05)
    gi = G('prop_axe_head', 'iron')
    h = pts[0]
    f_ = np.array([.45, .25, .0])
    f_ /= np.linalg.norm(f_)
    side = np.array([-f_[1], f_[0], 0])
    down = np.cross(side, dirn)
    down = -down if down[2] > 0 else down
    P = lambda a_, b_, w_: h + down * a_ + dirn * b_ + side * w_
    V = np.array([P(-.03, -.022, -.013), P(-.03, .022, -.013), P(-.03, .022, .013), P(-.03, -.022, .013), P(.035, -.022, -.013), P(.035, .024, -.013), P(.035, .024, .013), P(.035, -.022, .013), P(.13, -.045, -.0015), P(.13, .05, -.0015), P(.13, .05, .0015), P(.13, -.045, .0015)])
    q = np.array([[0, 1, 2, 3]] + [[a_ + e, a_ + (e + 1) % 4, a_ + 4 + (e + 1) % 4, a_ + 4 + e] for a_ in (0, 4) for e in range(4)])
    g_uv = np.random.default_rng(1).random((12, 2)) * .1
    gi.add(V, [q[:, ::-1]], g_uv, np.array([.95, .92, .9]))
    n = 90
    a = R.uniform(0, 2 * np.pi, n)
    d = .20 + R.gamma(2., .13, n)
    for x_, y_ in zip(c[0] + np.cos(a) * d, c[1] + np.sin(a) * d * .8):
        e = R.uniform(0, 3)
        l_, w_ = R.uniform(.012, .038), R.uniform(.006, .014)
        t_, s_ = np.array([math.cos(e), math.sin(e), R.normal(0, .25)]) * l_, np.array([-math.sin(e), math.cos(e), R.normal(0, .3)]) * w_
        z_ = .046 if y_ > -HY - .75 else .012
        p = np.array([x_, y_, z_])
        g.add([p - t_ - s_, p + t_ - s_ * .7, p + t_ * .9 + s_, p - t_ * .8 + s_ * .8], [np.array([[0, 1, 2, 3]])], wood_uv(np.array([-.02, -.02, .02, .02]), np.array([0, .05, .05, 0]), 1, R.random()), np.clip(ENDS * R.uniform(.7, 1.25), 0, 1))
    # a plank on two stones by the door
    g, st = G('prop_bench', 'wood'), G('prop_bench_stones', 'stone')
    a, b = fy(-1.0, 0., .25), fy(.02, 0., .24)
    beam(g, [a[0], a[1], .43], [b[0], b[1], .445], .145, .027, OAKY * 1.25, wob=.012, side=(0, 1, 0))
    for q in (.17, .83):
        p = a + (b - a) * q
        for z0_, z1_ in ((.0, .22), (.22, .405)):
            block(st, [p[0] + R.normal(0, .012), p[1] + .01, (z0_ + z1_) / 2], (R.uniform(.09, .13), .125, (z1_ - z0_) / 2 + .002), np.eye(3), rad=.022, seg=.14, rough=1.3)
    # staved tub under the eave for rain
    g = G('prop_water_tub', 'wood')
    c = fy(-2.62, 0., .36)
    n = 14
    H_, r0, r1 = .46, .235, .285
    for i in range(n):
        a0 = i / n * 2 * np.pi
        o, t = np.array([math.cos(a0), math.sin(a0), 0]), np.array([-math.sin(a0), math.cos(a0), 0])
        n0 = len(g.v)
        beam(g, c + o * r0 + [0, 0, .035], c + o * r1 + [0, 0, .035 + H_ + R.normal(0, .005)], math.pi * (r0 + r1) / 2 / n * .985, .011, OAKY * R.uniform(.82, 1.15), wob=.002, side=t)
        v = g.v[-1]
        g.c[-1] = np.clip(g.c[-1] * np.where(np.hypot(v[:, 0] - c[0], v[:, 1] - c[1]) < np.interp(v[:, 2], [.035, .5], [r0, r1]), .45, 1)[:, None] * (1 - .35 * np.clip(1 - v[:, 2] / .2, 0, 1))[:, None], .02, 1)
    for z_ in (.13, .40):
        r_ = r0 + (r1 - r0) * (z_ - .035) / H_ + .016
        b = np.linspace(0, 2 * np.pi, 25)
        pole(g, np.column_stack([c[0] + r_ * np.cos(b), c[1] + r_ * np.sin(b), z_ + .004 * np.sin(b * 3)]), .011, OAKY * .8, sides=5, lump=.15)
    w = G('prop_tub_water', 'water')
    b = np.linspace(0, 2 * np.pi, 21)[:-1]
    i = np.arange(20)
    w.add(np.vstack([np.column_stack([c[0] + .262 * np.cos(b), c[1] + .262 * np.sin(b), np.full(20, .405)]), [[c[0], c[1], .405]]]), [np.stack([i, (i + 1) % 20, np.full(20, 20)], 1)], np.random.default_rng(2).random((21, 2)), (1., 1., 1.))
    # wooden hay fork and a besom leaned on the wall
    g = G('prop_hay_fork', 'wood')
    a, b = fy(3.42, 0., .46), fy(3.60, 1.62, .045)
    a[2] = .04
    ash = np.array([.74, .63, .48])
    m = lambda t, k=0.: a + (b - a) * t + np.array([.012 * math.sin(t * 5), -.012 * math.sin(t * 4), 0]) + np.array([k, 0, 0])
    pole(g, [m(t) for t in np.linspace(0, .74, 7)], np.linspace(.0175, .015, 7), ash, sides=7, lump=.10)
    for k in (-1, 1):
        pole(g, [m(.73), m(.80, k * .035), m(.88, k * .066), m(1.0, k * .075)], np.array([.013, .011, .010, .006]), ash, sides=6, lump=.1)
    g, gs = G('prop_besom', 'wood'), G('prop_besom_twigs', 'wood')
    a, b = fy(-1.02, 0., .11), fy(-1.05, 1.28, .05)
    pole(g, [a + (b - a) * t for t in np.linspace(.30, 1, 5)], .0135, ash * .9, sides=6)
    for k in range(34):
        e = R.uniform(0, 2 * np.pi)
        r_ = R.uniform(.01, .032)
        o = np.array([math.cos(e), math.sin(e), 0])
        p = a + (b - a) * .42 + o * r_ * .6
        q = a + [0, 0, .045] + o * r_ * R.uniform(1.6, 2.8) * [1.2, .8, 0] + [R.normal(0, .01), 0, R.uniform(0, .04)]
        pole(gs, [p, (p + q) / 2 + o * .012, q], np.array([.0035, .003, .0015]), np.array([.30, .22, .16]), sides=3, lump=.1)
    pole(g, [a + (b - a) * .345 + [.036 * math.cos(t), .036 * math.sin(t), .004 * t] for t in np.linspace(0, 12.6, 26)], .004, np.array([.6, .5, .36]), sides=4)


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


def pt3(a, b, c=0.): return np.stack(np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float), np.asarray(c, float)), -1)


_q = np.random.default_rng(SEED + 400)
STEPS = {}                          # lower edges of the coats, laid from the eave up, for each slope
for _a in (-1, 1):
    _c = [SE - .42]
    while _c[-1] > 1.15:
        _c.append(_c[-1] - _q.uniform(.44, .72))
    STEPS[_a] = np.array(_c[::-1])
ROPE_X = [-XE + .30]
while ROPE_X[-1] < XE - .75:
    ROPE_X.append(ROPE_X[-1] + _q.uniform(.62, 1.10))
ROPE_X = np.array(ROPE_X)
LUM = (-1.52, .17, .19)             # smoke hole over the hearth: x, half width along x, half width along the slope


def rope_x(k, s): return ROPE_X[k] + .035 * vnoise(pt3(np.asarray(s, float) * .8, k * 3.7), 210) * np.clip(np.abs(s) * 2, 0, 1)


def course(s, x):
    """Height of the coats above the even slope: each swells to its cut lower edge, then drops to the one below."""
    s, x = np.broadcast_arrays(np.asarray(s, float), np.asarray(x, float))
    out = np.zeros(s.shape)
    for a, C in STEPS.items():
        for k, c in enumerate(C):
            t = (np.abs(s) - (c - .50)) / .50
            amp = .025 * np.clip(.75 + 1.1 * vnoise(pt3(x * .8, k * 5.3, a), 211), .10, 1.7)
            out = out + np.where((np.sign(s) == a) & (t > 0) & (t <= 1), amp * np.clip(t, 0, 1) ** 1.6, 0)
    return out


def lumps(s, x):
    """Old coats: swelling and sinking, grooves running down the slope, a dent under every rope."""
    a = np.sign(s)
    soft = .042 * vnoise(pt3(x * np.float64(.8), np.asarray(s) * .7), 60) + .024 * vnoise(pt3(np.asarray(x) * 2.1, np.asarray(s) * 1.1), 61)
    comb = .011 * vnoise(pt3(np.asarray(x) * 8.5, np.asarray(s) * 1.3), 62)
    edge = np.clip((np.abs(x) - XE + .35) / .35, 0, 1) * (.030 * vnoise(pt3(np.asarray(s) * 1.3, a), 164) + .018 * vnoise(pt3(np.asarray(s) * 5, a), 165))
    dent = sum(-.020 * np.exp(-((x - rope_x(k, s)) / .055) ** 2) for k in range(len(ROPE_X)))
    thin = -.075 * np.clip((np.abs(s) - 2.4) / 1.5, 0, 1) - .05 * np.clip((np.abs(x) - 3.8) / .8, 0, 1)
    return soft + comb + edge + dent + thin + course(s, x) + .02 * np.exp(-(np.asarray(s) / .30) ** 2)


def off_full(s, x): return TT + lumps(s, x)


def edge_s(s, x):
    """The eave line of an old roof wanders a little."""
    a, g = np.sign(s), np.clip((np.abs(s) - 2.6) / 1.2, 0, 1)
    s = s - a * .13 * np.clip((np.abs(s) - SE + .5) / .5, 0, 1) ** 2 * np.clip((np.abs(x) - XE + .42) / .42, 0, 1) ** 2      # corners worn round
    mid = np.clip((np.abs(s) - .85) / .3, 0, 1) * (1 - g)
    return (s + a * g * (.075 * vnoise(pt3(np.asarray(x) * .7, a), 64) + .032 * vnoise(pt3(np.asarray(x) * 3.1, a), 65) + .024 * vnoise(pt3(np.asarray(x) * 7.5, a), 69))
            + a * mid * (.045 * vnoise(pt3(np.asarray(x) * .9, np.asarray(s) * .8, a), 212) + .028 * vnoise(pt3(np.asarray(x) * 4.5, np.asarray(s) * 1.5, a), 213)))


def edge_x(s, x):
    a, g = np.sign(x), np.clip((np.abs(x) - 3.9) / .7, 0, 1)
    x = x - a * .11 * np.clip((np.abs(x) - XE + .5) / .5, 0, 1) ** 2 * np.clip((np.abs(s) - SE + .50) / .50, 0, 1) ** 2
    return x + a * g * (.045 * vnoise(pt3(np.asarray(s) * .9, a), 66) + .024 * vnoise(pt3(np.asarray(s) * 4.2, a), 67))


def surf(s, x, o):
    y, z, ny, nz = base_curve(s, x)
    return np.stack([np.broadcast_to(x, np.shape(y)) + 0., y + ny * o, z + nz * o], -1)


# the thatch map: top 1280 rows straw (runs down), then 384 rows of cut reed ends, then 384 rows of moss (leaf green); 2.5 m across
VS, VE, VM = (.38, .995), (.192, .370), (.005, .183)


def straw_uv(x, s):
    """Unbroken down the whole slope: the 1.5 m strand map folds back on itself, so no line crosses the straw."""
    x, d = np.broadcast_arrays(np.asarray(x, float), np.abs(np.asarray(s, float)))
    f = 1.5 - np.abs(d % 3. - 1.5)
    return np.stack([x / 2.5 + .055 * vnoise(pt3(x * .45, d * .5, np.sign(s)), 168), VS[1] - f / 2.5], -1)


def quads(h, w, flip=False):
    i = np.arange(h * w).reshape(h, w)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    return q[:, ::-1] if flip else q


def _cols():
    '''Mesh columns: even, with three on every rope so the dent under it is a dent.'''
    x = np.linspace(-(XE - .075), XE - .075, 112)[1:-1]
    r = np.concatenate([ROPE_X + k for k in (-.055, 0, .055)])
    r = r[np.abs(r) < XE - .10]
    x = x[np.abs(x[:, None] - r[None]).min(1) > .026]
    return np.sort(np.concatenate([x, r]))


def _rows(a):
    '''Rows down one slope: even, with a tight pair at the lower edge of every coat.'''
    d = np.arange(1, 37) * .112
    r = np.concatenate([STEPS[a] + k for k in (-.05, -.001, .014)])
    d = d[(d < SE - .14) & (np.abs(d[:, None] - r[None]).min(1) > .035)]
    return np.sort(np.concatenate([d, r]))


def thatch():
    g = G('roof_thatch', 'thatch')
    # rows over eave - ridge - eave, columns verge to verge; both edges are cut through the full thickness
    lip = [(XE - .075, 1.), (XE - .028, .955), (XE - .006, .85), (XE, .62), (XE - .006, .34), (XE - .016, .08), (XE - .045, 0.), (HX - .12, -.02)]
    X = [(-x, f) for x, f in lip[::-1]] + [(x, 1.) for x in _cols()] + lip
    lipe = [(SE - .105, 1.), (SE - .055, .965), (SE - .022, .87), (SE - .004, .62), (SE, .34), (SE - .008, .08), (SE - .05, 0.), ((HY - .1) / math.cos(PITCH), -.02)]
    S = [(-s, f) for s, f in lipe[::-1]] + [(-s, 1.) for s in _rows(-1)[::-1]] + [(0, 1.)] + [(s, 1.) for s in _rows(1)] + lipe
    xx, ss = np.meshgrid([q[0] for q in X], [q[0] for q in S])
    fx, fs = np.meshgrid([q[1] for q in X], [q[1] for q in S])
    f = np.clip(fx, 0, 1) * np.clip(fs, 0, 1)
    o = off_full(ss, xx) * f + np.minimum(np.minimum(fx, fs), 0) * .5
    V = surf(edge_s(ss, xx), edge_x(ss, xx), o)
    q = quads(*V.shape[:2])
    q = q[~in_lum(xx.ravel()[q].mean(1), ss.ravel()[q].mean(1))]
    uv = straw_uv(xx, ss).reshape(-1, 2)[q]
    fm, fxm, fsm = f.ravel()[q].mean(1), fx.ravel()[q].mean(1), fs.ravel()[q].mean(1)
    cut = (fm < .95) & (fm > .04)
    along = np.where((fxm < .95)[:, None], ss.ravel()[q], 0) + np.where((fsm < .95)[:, None], xx.ravel()[q], 0)
    uv[cut] = np.stack([along / 2.5, VE[0] + .02 + f.ravel()[q] * .13], -1)[cut]
    c = thatch_col(V, ss, np.where(f < .97, f * .5 + .45, f))
    band = vnoise(np.stack([ss * .9 + xx * .9, f * 7, np.sign(xx) * (fx < .97)], -1), 166) + .6 * vnoise(np.stack([ss * 4. + xx * 4, f * 11, 0 * xx], -1), 167)
    c = c * np.where(f < .97, 1 + .36 * band, 1)[..., None]     # many re-thatchings show as layers in the cut
    g.add(V.reshape(-1, 3), [q], [uv], np.clip(c, .02, 1).reshape(-1, 3))
    # underside seen from the rooms
    xi, si = np.meshgrid(np.linspace(-HX + .3, HX - .3, 30), np.linspace(-(HY - .3) / math.cos(PITCH), (HY - .3) / math.cos(PITCH), 29))
    Vi = surf(si, xi, .02 * vnoise(np.stack([xi * 2, si * 2, 0 * xi], -1), 69))
    g.add(Vi.reshape(-1, 3), [(lambda q: q[~in_lum(xi.ravel()[q].mean(1), si.ravel()[q].mean(1), .04)])(quads(*xi.shape, flip=True))], straw_uv(xi, si).reshape(-1, 2), np.clip(np.array([.26, .20, .15]) * (1 + .3 * fbm(Vi * 1.5, 70))[..., None], .02, 1).reshape(-1, 3))
    straws(ridge())
    hazel()
    ropes()
    lum()
    moss()


def in_lum(x, s, e=0.): return (np.abs(x - LUM[0]) < LUM[1] + e) & (np.abs(s) < LUM[2] + e)


def skirt(x, sg):
    """How far the ridge straw hangs down each side: hand laid, so its lower edge comes and goes."""
    x = np.asarray(x, float)
    return .60 + .075 * vnoise(pt3(x * .9, sg), 170) + .055 * vnoise(pt3(x * 3.3, sg), 171) + .030 * vnoise(pt3(x * 9., sg), 172)


def ridge():
    """Loose straw folded over the ridge: one soft cap, thin at its uneven lower edge, straw ends left ragged."""
    g = G('roof_ridge', 'thatch')
    x = np.concatenate([[-XE + .012], np.linspace(-XE + .02, XE - .02, 104), [XE - .012]])
    t = np.array([-1, -.985, -.90, -.74, -.56, -.38, -.20, 0, .20, .38, .56, .74, .90, .985, 1])
    X, T = np.meshgrid(x, t)
    S = T * np.where(T < 0, skirt(X, -1.), skirt(X, 1.))
    H = .105 * np.interp(np.abs(T), [0, .4, .75, .90, .985, 1], [1.15, 1.0, .88, .74, .46, -.25]) * (1 + .5 * vnoise(pt3(X * 1.3, T * 1.1), 173)) + (np.abs(T) < .95) * (.012 * vnoise(pt3(X * 4.5, S * 2.2), 174) + .005 * vnoise(pt3(X * 11, S * 1.5), 175))
    H[:, [0, -1]] = -.02
    V = surf(S, X, off_full(S, X) + H)
    c = thatch_col(V, S, np.ones_like(S), ridge=True)
    c[[0, 1, -2, -1]] *= .62
    q = quads(*X.shape)
    q = q[~in_lum(X.ravel()[q].mean(1), S.ravel()[q].mean(1))]
    g.add(V.reshape(-1, 3), [q], straw_uv(X + .7, S + np.sign(S) * .2).reshape(-1, 2), np.clip(c, .02, 1).reshape(-1, 3))
    n = 3000
    x = R.uniform(-XE + .03, XE - .03, n)
    sg = np.sign(R.uniform(-1, 1, n))
    s = sg * (skirt(x, sg) - R.gamma(1.5, .012, n))
    return s, x, off_full(s, x) + R.uniform(.010, .062, n)


def thatch_col(V, s, f, ridge=False):
    """Weathered: each coat its own age, long dark rain streaks, wet and mossy to the eave and on the shaded side, lichen in blotches."""
    x, s = np.broadcast_arrays(V[..., 0], np.asarray(s, float))
    a = np.sign(s) * 3.
    n1 = fbm(pt3(x * .7, s * .45, a), 90, 4)
    streak = .8 * vnoise(pt3(x * 2.3, s * .22, a), 91) + .8 * vnoise(pt3(x * 5.5, s * .32, a), 92) + .6 * vnoise(pt3(x * 9., s * .5, a), 97)
    k = np.clip(.5 + 1.3 * n1, 0, 1)[..., None]
    c = np.array([.33, .30, .262]) * k + np.array([.44, .350, .240]) * (1 - k)
    if ridge:               # the ridge was renewed a few summers ago
        c = np.array([.56, .445, .29]) * (1 + .22 * n1 + .16 * streak)[..., None]
    else:
        num = np.zeros(s.shape)
        for a_, C in STEPS.items():
            num = np.where(np.sign(s) == a_, np.searchsorted(C, np.abs(s).ravel()).reshape(s.shape), num)
            seen = np.clip(.6 + 1.5 * vnoise(pt3(x * .9, num * 4.7, a), 226), .05, 1.3)
            for q in C:         # shadowed and wet just under an edge, bleached straw ends just above it
                t = np.abs(s) - q
                on = np.sign(s) == a_
                c = c * (1 - np.where(on & (t > .002), .34 * seen * np.exp(-t / .055), 0) + np.where(on & (t <= .002), .16 * np.exp(t / .06), 0))[..., None]
        c = c * (1 + .24 * vnoise(pt3(num * 7.3 + .5, a * 5, x * .35), 214))[..., None]
        repair = np.clip((vnoise(pt3(x * .55 + 4, num * 3.1, a), 215) - .38) * 6, 0, 1)[..., None]      # a length of coat laid later
        c = c * (1 - repair * .8) + np.array([.52, .41, .27]) * repair * .8
    low = np.clip((np.abs(s) - 2.3) / 1.7, 0, 1)
    c = c * np.clip(1 + .42 * streak + .24 * n1 - .30 * low, .28, 1.6)[..., None]
    m = np.clip(mossy(V, s) * 3.2, 0, 1)[..., None] * (.45 if ridge else .82)
    c = c * (1 - m) + np.array([.225, .235, .085]) * (1 + .4 * vnoise(V * 5, 94)[..., None]) * m
    # lichen: ochre and grey crusts, more toward the ridge where it dries
    l = fbm(V * np.array([1.0, 1.0, 1.0]), 216, 2) + .55 * vnoise(V * 4.2, 217) + .35 * vnoise(V * 10, 218)
    ok = np.clip((l - .60 - (.15 if ridge else 0)) * 4.5, 0, 1)[..., None] * .78 * (1 - .8 * m)
    c = c * (1 - ok) + np.array([.62, .42, .13]) * (1 + .3 * vnoise(V * 7, 219)[..., None]) * ok
    l = fbm(V * 1.3 + 9, 220, 2) + .6 * vnoise(V * 6 + 3, 221)
    ok = np.clip((l - .62) * 4., 0, 1)[..., None] * .55 * (1 - m)
    c = c * (1 - ok) + np.array([.60, .60, .54]) * ok
    return np.clip(c * (.42 + .58 * np.clip(f * 1.15, 0, 1))[..., None], .02, 1)


def mossy(p, s):
    north = np.clip(p[..., 1] / 1.2, 0, 1)
    low = np.clip((np.abs(s) - 2.0) / 2.0, 0, 1)
    return fbm(p * .85, 93, 4) * 1.15 + .30 * vnoise(p * 4.5, 95) + .13 * vnoise(p * 11, 96) + .38 * north + .42 * low + .16 * np.clip((np.abs(p[..., 0]) - 3.4) / 1.2, 0, 1) - .47


def roof_tree():
    from mathutils.bvhtree import BVHTree
    V, F, n = [], [], 0
    for k in ('roof_thatch', 'roof_ridge'):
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
    """Split hazel pins the ridge straw: crooked runners and odd slanting spars, none two alike, some lost."""
    g = G('roof_hazel', 'wood')
    tree = roof_tree()
    col = np.array([.66, .57, .45])

    def rod(a, b, r, n, lift=.25, sides=5):
        P = []
        bow = R.normal(0, .022)
        for t in np.linspace(0, 1, n):
            p, m = drop(tree, a[0] + (b[0] - a[0]) * t + bow * math.sin(t * math.pi), a[1] + (b[1] - a[1]) * t)
            if p is not None:
                P.append(p + m * r * lift)
        if len(P) > 1:
            pole(g, P, r * np.linspace(1.15, .7, len(P)), col * R.lognormal(0, .22), sides=sides, lump=.3)
    for sg in (-1, 1):
        for d in (.15, .47):
            x = -XE + R.uniform(.04, .3)
            while x < XE - .25:
                l = min(R.uniform(.9, 2.2), XE - .04 - x)
                rod((sg * (d + R.normal(0, .035)), x), (sg * (d + R.normal(0, .035)), x + l), R.uniform(.0095, .0135), max(4, int(l / .22)))
                x += l + R.uniform(-.25, .22)
        x = -XE + R.uniform(.1, .3)
        while x < XE - .4:          # crossed spars, set by eye
            w = R.uniform(.24, .38)
            for q in (1, -1):
                if R.random() < .90:
                    rod((sg * (.14 + R.normal(0, .02)), x + (0 if q > 0 else w)), (sg * (.48 + R.normal(0, .025)), x + (w if q > 0 else 0) + R.normal(0, .03)), R.uniform(.007, .0105), 4, .5)
            x += w * R.uniform(.95, 1.35)


def _over(pts, r, lift, tree):
    P = []
    for s_, x_ in pts:
        if in_lum(x_, s_, .09):
            continue
        p, m = drop(tree, s_, x_)
        if p is not None:
            P.append(p + m * r * lift)
    return P


HANG = []


def ropes():
    '''Straw-and-heather rope over the coat, dented into it, a stone tied to each end under the eave; two lines run along to hold them.'''
    g, st = G('roof_ropes', 'thatch'), G('roof_weights', 'stone')
    tree = roof_tree()
    col = np.array([.43, .38, .305])
    dr = next(o for o in OPN if o['door'])
    for k in range(len(ROPE_X)):
        ss = np.linspace(-SE + .04, SE - .04, 36)
        P = _over([(q, float(rope_x(k, q))) for q in ss], .013, .35, tree)
        ends = []
        for sg, e, e2 in ((-1, P[0], P[1]), (1, P[-1], P[-2])):
            L = R.choice([.10, .20, .30, .46]) * R.uniform(.8, 1.2)
            lit = [o['u'] for o in OPN if o['face'] == ('front' if sg < 0 else 'back') and not o['door']]
            if (sg < 0 and abs(e[0] - dr['u']) < .75) or min(abs(e[0] * -sg - q) for q in lit) < .36 or R.random() < .22:        # none over a door or a light: tied back short to a peg in the wall head
                L = .05
            d = (e - e2) / np.linalg.norm(e - e2)
            q = e + d * .06 + [0, 0, -.045]
            w = q + [R.normal(0, .02), 0, -L]
            ends.append([q, (q + w) / 2 + [R.normal(0, .008), 0, 0], w])
            if L > .1:
                h = np.array([R.uniform(.055, .12), R.uniform(.05, .085), R.uniform(.065, .125)])
                a = R.uniform(0, 3)
                ax = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1.]])
                block(st, w - [0, 0, h[2] * .9], h, ax, rad=.055, seg=.12, rough=1.6)
                for t_ in (0, math.pi / 2):      # the rope goes round it
                    b = np.linspace(0, 2 * np.pi, 9)
                    c_, s_ = math.cos(a + t_), math.sin(a + t_)
                    r_ = h[0 if t_ == 0 else 1] * 1.06
                    pole(g, np.column_stack([w[0] + c_ * r_ * np.sin(b), w[1] + s_ * r_ * np.sin(b), w[2] - h[2] * .9 + h[2] * 1.05 * np.cos(b)]), .008, col * .8, sides=4, lump=.3, uvm='straw', twist=6.)
        P = ends[0][::-1] + P + ends[1]
        pole(g, P, .0135 * R.uniform(.85, 1.2), col * R.lognormal(0, .12), sides=5, lump=.35, uvm='straw', twist=9.)
    for sg in (-1, 1):
        for base in ((1.9, 3.3) if sg > 0 else (3.05,)):
            knots = np.concatenate([[-XE + .06], ROPE_X, [XE - .06]])
            off = R.normal(0, .07, len(knots))
            xs = np.linspace(-XE + .06, XE - .06, 46)
            t = np.abs(xs[:, None] - knots[None]).min(1)
            P = _over([(sg * (base + float(np.interp(x_, knots, off)) + .07 * min(t_, .5) + .035 * float(vnoise(np.array([x_ * 1.7, base, sg]), 230))), x_) for x_, t_ in zip(xs, t)], .011, .4, tree)
            pole(g, P, .0115, col * R.lognormal(0, .12), sides=5, lump=.35, uvm='straw', twist=9.)


def lum():
    '''Smoke hole over the hearth: a leaning box of split boards let down through the thatch, tarred by smoke, straw packed round its foot.'''
    g = G('roof_smoke_hole', 'wood')
    x0, hx, hs = LUM[0], .245, .25
    zr = float(z_under(np.array([x0]), np.array([0.]))[0])
    zb, zt = zr - .10, zr + TT + .50
    lean = np.array([.035, -.02, 0])
    col = np.array([.50, .455, .40])
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = np.array([sx, sy, 0.])
        t = np.array([-sy, sx, 0.])
        k = 4
        for i in range(k):
            q = (i + .5) / k * 2 - 1
            lo_ = np.array([x0, 0, zb]) + n * hx + t * q * hx
            hi_ = np.array([x0, 0, zt + R.normal(0, .014)]) + n * hx * .84 + t * q * hx * .84 + lean
            n0 = len(g.c)
            beam(g, lo_, hi_, hx / k * .95, .011, col * R.uniform(.75, 1.2), wob=.005, side=t)
            v = g.v[-1]
            ins = ((v - np.array([x0, 0, 0])) @ n) < np.interp(v[:, 2], [zb, zt], [hx, hx * .84])
            soot = np.clip((v[:, 2] - zt + .30) / .30, 0, 1) * .55
            g.c[-1] = np.clip(g.c[-1] * np.where(ins, .16, 1 - soot)[:, None], .02, 1)
    for z_, f in ((zt - .10, .86), (zr + TT + .20, .95)):           # hoops of split hazel
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n, t = np.array([sx, sy, 0.]), np.array([-sy, sx, 0.])
            c = np.array([x0, 0, z_]) + lean * (z_ - zb) / (zt - zb) + n * (hx * f + .02)
            beam(g, c - t * hx * (f + .10), c + t * hx * (f + .10), .022, .009, col * .8, side=(0, 0, 1))
    r = G('roof_ridge', 'thatch')
    b = np.linspace(0, 2 * np.pi, 25)
    tree = roof_tree()
    P = []
    for a in b:
        m_ = 1 / max(abs(math.cos(a)), abs(math.sin(a))) ** .75
        x_, y_ = x0 + math.cos(a) * (hx + .05) * m_, math.sin(a) * (hx + .05) * m_
        p, _ = drop(tree, y_ / math.cos(PITCH), x_)
        P.append(p if p is not None else P[-1])
    P[-1] = P[0]
    pole(r, np.array(P) + [0, 0, .015], .075, (.40, .32, .22), sides=8, lump=.4, uvm='straw')


def moss():
    '''Cushions of moss standing on the straw, thick at the eave, on the edges of the coats and on the shaded slope.'''
    g = G('roof_moss', 'thatch')
    tree = roof_tree()
    n = 0
    for _ in range(9000):
        if n >= 520:
            break
        a = 1 if R.random() < .5 else -1
        s_, x_ = a * R.uniform(.7, SE - .10), R.uniform(-XE + .08, XE - .08)
        if R.random() < .45:
            s_ = a * (R.choice(STEPS[a]) + R.normal(0, .03))
        y_, z_, _, _ = base_curve(s_, x_)
        if mossy(np.array([x_, float(y_), float(z_) + TT]), np.array(s_)) < R.uniform(.02, .30):
            continue
        p, m = drop(tree, s_, x_)
        if p is None:
            continue
        r = min(R.gamma(3, .0075) + .010, .048)
        d = np.cross([1., 0, 0], m) * a
        k = 5 if r < .03 else 7
        b = np.arange(k) / k * 2 * np.pi + R.uniform(0, 1)
        V = [p + m * r * .30]
        for f, h in ((.62, .20), (1.10, -.12)):
            q = r * f * R.uniform(.75, 1.25, k)
            V += list(p + np.outer(q * np.cos(b), [1, 0, 0]) + np.outer(q * np.sin(b) * 1.5, d) + m * r * h)
        i = np.arange(k)
        F = [np.stack([0 * i, 1 + i, 1 + (i + 1) % k], 1), np.stack([1 + i, 1 + k + i, 1 + k + (i + 1) % k, 1 + (i + 1) % k], 1)]
        V = np.array(V)
        if np.dot(np.cross(V[1] - V[0], V[2] - V[0]), m) < 0:
            F = [f[:, ::-1] for f in F]
        o_ = np.array([R.random(), R.uniform(VM[0] + .06, VM[1] - .06)])
        uv = np.vstack([[0, 0], np.column_stack([np.cos(b), np.sin(b)]) * r * .62, np.column_stack([np.cos(b), np.sin(b)]) * r * 1.05]) / 2.5 + o_
        c = np.array([.40, .42, .165]) * R.lognormal(0, .28) * (1 + R.normal(0, .06, 3))
        g.add(V, F, uv, np.clip(np.outer(np.r_[1.15, np.full(k, .95), np.full(k, .55)], c), .02, 1))
        n += 1
    print('MOSS', n)


def straws(FR):
    """Straw ends: short and dense in the cut eave and verge and under the ridge, and single straws lying combed down the coat."""
    g = G('roof_straw', 'thatch')
    rows = [(*FR, 'r')]
    n_e, n_v, n_t = 4600, 3000, 2600
    fr = {'e': R.uniform(.04, .95, n_e), 'v': R.uniform(.04, .95, n_v)}
    s, x = np.sign(R.uniform(-1, 1, n_e)) * (SE - .012), R.uniform(-XE + .02, XE - .02, n_e)
    rows.append((s - np.sign(s) * .24 * np.clip(fr['e'] - .60, 0, 1), x, off_full(s, x) * fr['e'], 'e'))
    s, x = R.uniform(-SE + .04, SE - .04, n_v), np.sign(R.uniform(-1, 1, n_v)) * (XE - .010)
    rows.append((s, x - np.sign(x) * .12 * np.clip(fr['v'] - .70, 0, 1), off_full(s, x) * fr['v'], 'v'))
    s, x = np.sign(R.uniform(-1, 1, n_t)) * SE * R.uniform(.12, .965, n_t), R.uniform(-XE + .04, XE - .04, n_t)
    rows.append((s, x, off_full(s, x) - .0005, 't'))
    n_c = 3600                      # the cut ends of every coat, in bunches
    a = np.sign(R.uniform(-1, 1, n_c))
    s = np.where(a > 0, R.choice(STEPS[1], n_c), R.choice(STEPS[-1], n_c)) * a
    x = R.uniform(-XE + .03, XE - .03, n_c)
    k = vnoise(pt3(x * 6, s * 3, a), 222) > R.uniform(-1.1, .35, n_c)
    s, x = s[k], x[k]
    rows.append((s - np.sign(s) * R.uniform(.002, .03, len(s)), x, off_full(s - np.sign(s) * .004, x) - R.uniform(0, .02, len(s)), 'c'))
    for s, x, o, kind in rows:
        n = len(s)
        A0 = surf(edge_s(s, x), edge_x(s, x), o)
        dn = surf(edge_s(s + np.sign(s) * .02, x), edge_x(s, x), o) - A0
        dn /= np.linalg.norm(dn, axis=1, keepdims=True)
        y, z, ny, nz = base_curve(s, x)
        N_ = np.stack([0 * ny, ny, nz], 1)
        side = np.tile([1., 0, 0], (n, 1))
        long = np.where(R.random(n) < .08, R.uniform(1.6, 2.6, n), 1)
        flat, w = .5, R.uniform(.0030, .0062, n)
        if kind == 'r':
            L = R.gamma(3, .012, n) * long + .012
            d = dn + side * R.normal(0, .22, (n, 1)) + N_ * R.normal(-.05, .08, (n, 1))
        elif kind == 'e':
            bunch = np.clip(vnoise(pt3(x * 5.5, np.sign(s) * 2), 223) + .3 * vnoise(pt3(x * 17, np.sign(s) * 2), 224), -.6, 1)
            L = (R.gamma(2.6, .0155, n) * long + .008) * (1 + 1.3 * bunch)
            d = dn + side * (R.normal(0, .26, (n, 1)) + .3 * vnoise(pt3(x * 7, 5.), 225)[:, None]) + N_ * R.normal(-.05, .16, (n, 1)) - np.array([0, 0, .32])
        elif kind == 'c':
            L = R.gamma(3, .014, n) + .012
            d = dn + side * R.normal(0, .20, (n, 1)) + N_ * R.normal(.02, .06, (n, 1))
        elif kind == 'v':
            L = R.gamma(3, .0085, n) * long + .006
            d = dn * R.uniform(.25, 1.0, (n, 1)) + side * np.sign(x)[:, None] * R.uniform(.5, 1.0, (n, 1)) + N_ * R.normal(0, .2, (n, 1))
        else:
            L = R.gamma(4, .030, n) + .05
            d = dn + side * R.normal(0, .085, (n, 1)) + N_ * R.normal(0, .005, (n, 1))
            flat, w = .05, R.uniform(.0028, .0055, n)
        back = {'t': 0., 'r': .05, 'c': .04}.get(kind, .025)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        ws = np.cross(d, N_ + R.normal(0, flat, (n, 3)))
        ws /= np.linalg.norm(ws, axis=1, keepdims=True)
        a, b = A0 - d * back, A0 + d * L[:, None]
        if kind != 't':
            b[:, 2] -= L * L * 1.6
        V = np.stack([a - ws * w[:, None] / 2, a + ws * w[:, None] / 2, b + ws * w[:, None] * .35, b - ws * w[:, None] * .35], 1).reshape(-1, 3)
        q = np.arange(4 * n).reshape(n, 4)
        u0, v0 = R.random(n), R.uniform(.60, .98, n)
        ln, dw = (L + back) / 2.5, w / 2.5
        U = np.stack([np.stack([u0, v0], 1), np.stack([u0 + dw, v0], 1), np.stack([u0 + dw, v0 - ln], 1), np.stack([u0, v0 - ln], 1)], 1).reshape(-1, 2)
        c = thatch_col(A0, s, np.ones(n)) * R.lognormal({'t': .10, 'r': .25, 'c': .30, 'e': .10}.get(kind, -.05), .30, (n, 1))
        if kind in fr:
            c = c * (.55 + .45 * fr[kind])[:, None]
        g.add(V, [q], U, np.clip(np.repeat(c, 4, 0), .02, 1))


# ---------------------------------------------------------------- grass at the wall foot (geometry blades)
def tufts():
    """Grass left standing where no scythe reaches, longest on the shaded side, and nettles in the rich soil at the foot."""
    g = G('foot_grass', 'thatch')
    dr = next(o for o in OPN if o['door'])
    for face in FACES:
        hl = FACES[face][2]
        for u in np.arange(-hl, hl, .042):
            p = wall_pt(face, u, 0., 0.)
            d = vnoise(p * 1.1, 99) + .4 * vnoise(p * 4, 98) + {'back': .35, 'left': .15}.get(face, 0)
            if d < R.uniform(-1.1, .45) or (face == 'front' and abs(u - dr['u']) < R.uniform(.6, 1.1)):
                continue
            nn = face_dir(face)[2]
            edge = R.random() < {'front': .97, 'right': .85}.get(face, .7)      # trodden and dripped bare beside the wall: it starts again at the lip
            q = p + nn * (R.uniform(.60, 1.02) if edge else .02 + .10 * R.random()) + [0, 0, .01]
            k = R.integers(4, 9)
            a = R.uniform(0, 2 * np.pi, k)
            hgt = (R.gamma(5, .030, k) * (1.15 + .5 * d) + .04) * (.55 if edge else .9)
            lean = R.uniform(.1, .8, k)
            w = R.uniform(.0022, .0045, k)
            dv = np.column_stack([np.cos(a), np.sin(a), 0 * a])
            sd = np.column_stack([-np.sin(a), np.cos(a), 0 * a])
            b0 = q + dv * R.uniform(0, .022, (k, 1))
            m0 = b0 + dv * (hgt * lean * .35)[:, None] + np.outer(hgt * .62, [0, 0, 1])
            t0 = b0 + dv * (hgt * lean)[:, None] + np.outer(hgt * (1 - lean * .25), [0, 0, 1])
            V = np.stack([b0 - sd * w[:, None], b0 + sd * w[:, None], m0 + sd * w[:, None] * .8, m0 - sd * w[:, None] * .8, t0], 1).reshape(-1, 3)
            i = np.arange(k)[:, None] * 5
            uv = np.tile([[R.random(), R.uniform(.45, .85)]], (5 * k, 1)) + np.tile(np.array([[0, 0], [.002, 0], [.002, .05], [0, .05], [.001, .08]]), (k, 1))
            c = np.where(R.random((k, 1)) < .38, np.array([[.52, .43, .24]]), np.array([[.23, .27, .085]])) * R.lognormal(0, .24, (k, 1))
            g.add(V, [i + [0, 1, 2, 3], i + [3, 2, 4]], uv, np.clip(np.repeat(c, 5, 0) * np.tile([.5, .5, 1, 1, 1.1], k)[:, None], .02, 1))
    n = G('foot_nettles', 'thatch')
    beds = [('back', -3.3, .5), ('back', .6, .8), ('back', 2.6, .4), ('right', 1.6, .55), ('right', -1.4, .3), ('left', -1.2, .6), ('left', 1.8, .4), ('front', 4.2, .18)]
    for f, c0, sp in beds:
        for _ in range(int(24 * sp) + 3):
            u = float(np.clip(c0 + R.normal(0, sp * .6), -FACES[f][2] + .1, FACES[f][2] - .1))
            nettle(n, wall_pt(f, u, 0., R.uniform(.05, .30)), face_dir(f)[2], R.uniform(.18, .50))


def nettle(g, p, out, h):
    lean = out * R.uniform(-.02, .28) + R.normal(0, .10, 3)
    lean[2] = 0
    at = lambda t: p + lean * h * t ** 1.6 + np.array([0, 0, h * t])
    tn = R.lognormal(0, .16) * np.array([.80, .95, .78])
    mv = (VM[0] + VM[1]) / 2
    a0 = R.uniform(0, 3)
    s = np.array([math.cos(a0), math.sin(a0), 0]) * .0028
    P = np.array([at(t) + k * s for t in (0, .5, 1) for k in (-1, 1)])
    g.add(P, [np.array([[0, 1, 3, 2], [2, 3, 5, 4]])], np.array([[0, 0], [.002, 0], [0, .05], [.002, .05], [0, .1], [.002, .1]]) + [R.random(), VM[0] + .03], np.array([.95, .95, .62]) * tn * .6)
    n = max(3, int(h / .062))
    for k in range(n):
        t = .22 + .78 * (k + .5) / n
        L = .088 * (1.15 - .65 * t) * R.uniform(.75, 1.25) * min(1, .5 + h)
        for sg in (0, math.pi):
            a = a0 + k * math.pi / 2 + sg + R.normal(0, .25)
            d = np.array([math.cos(a), math.sin(a), 0])
            b = np.array([-math.sin(a), math.cos(a), 0])
            dr_ = R.uniform(.15, .75)
            q = at(t)
            V = np.array([q, q + d * L * .42 + b * L * .30 + [0, 0, L * (.10 - dr_ * .2)], q + d * L * .48 - [0, 0, L * dr_ * .3], q + d * L * .42 - b * L * .30 + [0, 0, L * (.10 - dr_ * .2)], q + d * L - [0, 0, L * dr_]])
            U = np.array([[0, 0], [.42, .3], [.48, 0], [.42, -.3], [1, 0]]) * L / 2.5 + [R.random(), mv]
            g.add(V, [np.array([[0, 2, 1], [0, 3, 2], [1, 2, 4], [2, 3, 4]])], U, np.clip(tn * R.lognormal(0, .14) * np.array([.7, 1., .8, 1., 1.1])[:, None] * (.6 + .4 * t), .02, 1.6).clip(0, 1))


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
props()
tufts()

MAPS = make_maps()
MATS = {'iron': rusty(), 'water': still_water(), 'stone': material('dry_stone_rock', MAPS['stone']), 'thatch': material('straw_thatch', MAPS['thatch']),
        'wood': material('weathered_oak', MAPS['wood']), 'earth': material('beaten_earth', MAPS['earth'])}
SHARP = {'iron': 40, 'water': 180, 'stone': 33, 'wood': 40, 'thatch': 70, 'earth': 180}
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
    if name in ('ground_bank', 'ground_path', 'foot_grass', 'foot_nettles'):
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
        for lv, share in (((1, .62), (2, .30)) if fit else ((1, .278), (2, .062))):
            if o.name in ('roof_hazel', 'foot_nettles', 'roof_moss', 'prop_besom_twigs', 'prop_besom', 'prop_axe_head', 'prop_tub_water') and lv == 2:      # thinner than a pixel at that distance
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
