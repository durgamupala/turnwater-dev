# hide_look.py -- texture/material "worn animal hide" post-pass for finished Turnwater people glbs.
#   /tmp/blw -b -P hide_look.py -- IN.glb OUT.glb          (blender -b -P works the same)
# For every garment mesh picked by name regex it:
#   * adds a fresh non-overlapping UV layout (the source UVs are tiled detail UVs, 1 UV unit ~ 0.3-0.6 m,
#     coordinates far outside 0..1, so they cannot carry unique large-scale paint) and makes it the only UV map,
#   * rasterises the rest-pose surface into that layout and evaluates everything in 3D (seamless across islands),
#   * bakes with numpy: base colour (old tiled albedo x hide mottling / smoke patches / panel tones / dark worn
#     hem bands / greasy zones / seams + stitches / crease cavities / worn knees / tie thongs), tangent-space
#     normal map (grain, crease networks, knee+ankle wrinkle rings, seam ridges, thongs), roughness .75-.92,
#   * rewires Base Color / Normal Map / Roughness from Image Texture nodes, kills sheen (KHR sheen=felt look),
#   * exports a glb with the images embedded (WEBP by default, phone friendly).
# Env knobs (all optional):
#   HL_TUNIC  regex for tunic/skirt-like meshes        default 'coat|skirt|tunic|cuff'
#   HL_LEGS   regex for leggings                      default 'legg|trouser|pants'
#   HL_SKIP   regex of meshes never touched            default 'shoe|boot|belt|pouch'
#   HL_RES    texture size for big garments (1024/2048) default 2048 (meshes < 0.15 m2 get 1024)
#   HL_MOTTLE mottling amplitude (fraction of value)   default 0.15
#   HL_EDGE   hem/edge band darkening                  default 0.28
#   HL_SEAM   seam line darkening                      default 0.32
#   HL_KNEE   worn knee lightening                     default 0.15
#   HL_TIES   1 = paint thong ties on leggings         default 0 (v12 review: bands = quilted)
#   HL_RING   knee/ankle wrinkle ring strength          default 0.35
#   HL_CALFSEAM 1 = horizontal mid-calf piece seam       default 0
#   HL_NSTR   normal map strength multiplier           default 1.0
#   HL_ROUGH  base roughness                           default 0.86
#   HL_SEED   random seed                              default from IN file name
#   HL_FMT    export image format WEBP|AUTO|JPEG       default WEBP
#   HL_DUMP   directory to also write the baked PNGs   default none
import bpy, bmesh, sys, os, re, math, zlib
import numpy as np
import faulthandler; faulthandler.enable()
from scipy import ndimage
from scipy.spatial import cKDTree
from PIL import Image

A = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = A[0], A[1]
E = os.environ.get
RE_TUN = re.compile(E('HL_TUNIC', 'coat|skirt|tunic|cuff'), re.I)
RE_LEG = re.compile(E('HL_LEGS', 'legg|trouser|pants'), re.I)
RE_SKIP = re.compile(E('HL_SKIP', 'shoe|boot|belt|pouch'), re.I)
RES = int(E('HL_RES', '2048'))
K_MOT = float(E('HL_MOTTLE', '0.15')); K_EDGE = float(E('HL_EDGE', '0.28')); K_SEAM = float(E('HL_SEAM', '0.32'))
K_KNEE = float(E('HL_KNEE', '0.15')); TIES = E('HL_TIES', '0') == '1'; RING = float(E('HL_RING', '0.35')); CALFSEAM = E('HL_CALFSEAM', '0') == '1'; NSTR = float(E('HL_NSTR', '1.0'))
ROUGH = float(E('HL_ROUGH', '0.86')); FMT = E('HL_FMT', 'WEBP'); DUMP = E('HL_DUMP', '')
SEED = int(E('HL_SEED', str(zlib.crc32(os.path.basename(SRC).encode()) % 100000)))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)


# ---------------------------------------------------------------- noise (3D, numpy)
def _hash(ix, iy, iz, s):
    h = (ix.astype(np.uint64) * np.uint64(73856093)) ^ (iy.astype(np.uint64) * np.uint64(19349663)) \
        ^ (iz.astype(np.uint64) * np.uint64(83492791)) ^ np.uint64((s * 2654435761) & 0xffffffff)
    h = (h ^ (h >> np.uint64(13))) * np.uint64(1274126177)
    h = h ^ (h >> np.uint64(16))
    return (h & np.uint64(0xffff)).astype(np.float32) / 65535.0


def vnoise(P, scale, s):  # value noise in [-1,1], feature size ~scale metres
    q = P / scale + 1000.0
    i = np.floor(q); f = (q - i).astype(np.float32); i = i.astype(np.int64)
    u = f * f * (3 - 2 * f)
    r = 0
    for dx in (0, 1):
        wx = u[:, 0] if dx else 1 - u[:, 0]
        for dy in (0, 1):
            wy = u[:, 1] if dy else 1 - u[:, 1]
            for dz in (0, 1):
                wz = u[:, 2] if dz else 1 - u[:, 2]
                r = r + wx * wy * wz * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, s)
    return r * 2 - 1


def fbm(P, scale, octs, s, gain=0.5):
    t = 0; a = 1; n = 0
    for k in range(octs):
        t = t + a * vnoise(P, scale / (2 ** k), s + 17 * k); n += a; a *= gain
    return t / n


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def wrapang(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


# ---------------------------------------------------------------- body landmarks from the rig
def bone_head(rx):
    if not arm: return None
    for b in arm.data.bones:
        if re.search(rx, b.name, re.I): return np.array(arm.matrix_world @ b.head_local)
    return None


def lm():
    L = {}
    for side, sx in (('l', 1), ('r', -1)):
        L['knee_' + side] = bone_head(r'^(calf|shin|lowerleg|knee)[_.]?%s$' % side)
        L['foot_' + side] = bone_head(r'^(foot|ankle)[_.]?%s$' % side)
        L['uarm_' + side] = bone_head(r'^(upperarm|upper_arm|arm)[_.]?%s$' % side)
        L['farm_' + side] = bone_head(r'^(lowerarm|forearm|lower_arm)[_.]?%s$' % side)
    L['spine'] = bone_head(r'^spine_?0?1$|^spine$')
    return L


LM = lm()
print('HL landmarks', {k: (None if v is None else np.round(v, 3).tolist()) for k, v in LM.items()})


# ---------------------------------------------------------------- per-mesh bake
def mesh_arrays(o):
    me = o.data
    me.calc_loop_triangles()
    nv = len(me.vertices)
    co = np.zeros(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    W = np.array(o.matrix_world, np.float64)
    cw = co @ W[:3, :3].T + W[:3, 3]
    vn = np.zeros(nv * 3, np.float32); me.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3) @ W[:3, :3].T
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
    T = len(me.loop_triangles)
    lt = np.zeros(T * 3, np.int64); me.loop_triangles.foreach_get('loops', lt); lt = lt.reshape(-1, 3)
    vt = np.zeros(T * 3, np.int64); me.loop_triangles.foreach_get('vertices', vt); vt = vt.reshape(-1, 3)
    return cw, vn, lt, vt


def true_boundary_points(o, cw):
    # glTF import splits verts on UV/normal seams: weld a copy to find the real open edges (hems, cuffs, neck)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    W = np.array(o.matrix_world)
    pts = []
    for e in bm.edges:
        if len(e.link_faces) == 1:
            a, b = e.verts[0].co, e.verts[1].co
            for t in (0, .25, .5, .75):
                p = a.lerp(b, t); pts.append(W[:3, :3] @ np.array(p) + W[:3, 3])
    bm.free()
    return np.array(pts) if pts else np.zeros((0, 3))


def new_uv_layout(o):
    me = o.data
    old = me.uv_layers.active.name
    old_uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[old].data.foreach_get('uv', old_uv); old_uv = old_uv.reshape(-1, 2)
    nl = me.uv_layers.new(name='hlUV'); me.uv_layers.active = nl
    for ob in bpy.context.view_layer.objects: ob.select_set(False)
    o.hide_set(False); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0, scale_to_bounds=False)
    try:
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, margin=0.003)
    except Exception as ex:
        print('HL pack_islands failed', ex)
    bpy.ops.object.mode_set(mode='OBJECT')
    nl = me.uv_layers['hlUV']; new_uv = np.zeros(len(me.loops) * 2, np.float32); nl.data.foreach_get('uv', new_uv); new_uv = new_uv.reshape(-1, 2)
    return old, old_uv, nl, new_uv


def rasterize(uvpix, lt, R):
    tri = -np.ones((R, R), np.int64); bary = np.zeros((R, R, 3), np.float32)
    P = uvpix[lt]  # T,3,2
    for t in range(len(lt)):
        a, b, c = P[t]
        x0 = max(int(np.floor(min(a[0], b[0], c[0]))), 0); x1 = min(int(np.ceil(max(a[0], b[0], c[0]))), R - 1)
        y0 = max(int(np.floor(min(a[1], b[1], c[1]))), 0); y1 = min(int(np.ceil(max(a[1], b[1], c[1]))), R - 1)
        if x1 < x0 or y1 < y0: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        w0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
        w1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not m.any(): continue
        yy, xx = ys[m], xs[m]
        tri[yy, xx] = t; bary[yy, xx] = np.stack([w0[m], w1[m], w2[m]], -1)
    return tri, bary


def sample_img(img, uv):
    if img is None or img.size[0] == 0: return np.full((len(uv), 3), 0.6, np.float32)
    w, h = img.size
    px = np.zeros(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    x = np.floor((uv[:, 0] % 1.0) * w).astype(int) % w; y = np.floor((uv[:, 1] % 1.0) * h).astype(int) % h
    return px[y, x, :3]


def body_axis_angle(P, front=np.array([0, -1.0])):
    # angle around a vertical axis through the torso, 0 = front (-Y), +90 = character's left (+X)
    c = LM['spine'] if LM['spine'] is not None else np.array([0, 0, 0])
    d = P[:, :2] - c[:2]
    return np.arctan2(d[:, 0], -d[:, 1]), np.linalg.norm(d, axis=1)


def leg_frames(P, verts):
    # per leg, per 2 cm height bin centroid of the legging mesh -> angle around each leg axis
    side = np.where(P[:, 0] >= 0, 1, -1)
    ang = np.zeros(len(P), np.float32); rad = np.zeros(len(P), np.float32)
    for s in (1, -1):
        vm = verts[(np.sign(verts[:, 0]) == s)]
        if len(vm) < 10: continue
        zb = np.arange(vm[:, 2].min(), vm[:, 2].max() + 0.02, 0.02)
        idx = np.clip(np.digitize(vm[:, 2], zb) - 1, 0, len(zb) - 1)
        cx = np.array([vm[idx == k, 0].mean() if (idx == k).any() else np.nan for k in range(len(zb))])
        cy = np.array([vm[idx == k, 1].mean() if (idx == k).any() else np.nan for k in range(len(zb))])
        ok = ~np.isnan(cx); zc = zb[ok] + 0.01
        cx = ndimage.uniform_filter1d(cx[ok], 3); cy = ndimage.uniform_filter1d(cy[ok], 3)
        m = side == s
        x0 = np.interp(P[m, 2], zc, cx); y0 = np.interp(P[m, 2], zc, cy)
        dx = (P[m, 0] - x0) * s; dy = P[m, 1] - y0   # mirrored: +angle = toward the outside of that leg
        ang[m] = np.arctan2(dx, -dy); rad[m] = np.hypot(dx, dy)
    return ang, rad, side


def bake(o, kind):
    me = o.data
    cw, vn, lt, vt = mesh_arrays(o)
    area = 0.5 * np.linalg.norm(np.cross(cw[vt[:, 1]] - cw[vt[:, 0]], cw[vt[:, 2]] - cw[vt[:, 0]]), axis=1).sum()
    R = RES if area > 0.15 else 1024
    mat = me.materials[0] if me.materials else None
    if mat is None or not mat.use_nodes: print('HL skip (no node material)', o.name); return
    if mat.users > 1: mat = mat.copy(); me.materials[0] = mat
    nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    # the old albedo image (directly or through the vertex-colour multiply)
    def src_img(sock):
        if not sock.is_linked: return None
        n = sock.links[0].from_node
        if n.type == 'TEX_IMAGE': return n
        for i in n.inputs:
            if i.is_linked and i.links[0].from_node.type == 'TEX_IMAGE': return i.links[0].from_node
        return None
    bc_node = src_img(bsdf.inputs['Base Color'])
    old, old_uv, nl, new_uv = new_uv_layout(o)
    uvpix = new_uv * R - 0.5
    tri, bary = rasterize(uvpix, lt, R)
    cov = tri >= 0
    # fill the empty texels from their nearest covered texel (dilation for mips / filtering)
    _, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True)
    tri = tri[iy, ix]; bary = bary[iy, ix]
    t = tri.reshape(-1); b = bary.reshape(-1, 3)
    P = np.einsum('nk,nkd->nd', b, cw[vt[t]]).astype(np.float32)
    N = np.einsum('nk,nkd->nd', b, vn[vt[t]]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    OUV = np.einsum('nk,nkd->nd', b, old_uv[lt[t]])
    alb = sample_img(bc_node.image if bc_node else None, OUV)
    # smooth the old tiled albedo a little (its own tiling repeat is what reads as knit at distance)
    texel = math.sqrt(area / max(cov.mean(), 1e-6)) / R
    print('HL', o.name, kind, 'R', R, 'cover %.2f' % cov.mean(), 'texel %.2f mm' % (texel * 1000))
    s = SEED + (zlib.crc32(o.name.encode()) % 997)
    n_ = len(P)
    V = np.ones(n_, np.float32)          # value multiplier
    H = np.zeros(n_, np.float32)         # height (m)
    Rg = np.full(n_, ROUGH, np.float32)  # roughness
    warm = np.zeros(n_, np.float32)      # +warm / -cool hue push

    # --- hide-wide: big soft mottling (smoking / tanning unevenness), smoke patches, fine grain, creases
    m1 = fbm(P, 0.20, 3, s); m2 = fbm(P, 0.06, 2, s + 5)
    V *= 1 + K_MOT * m1 + 0.05 * m2 + 0.08 * fbm(P, 0.38, 2, s + 3)
    blot = sstep(0.25, 0.55, fbm(P, 0.12, 2, s + 9))
    V *= 1 - 0.12 * blot
    warm += 0.6 * fbm(P, 0.25, 2, s + 11)
    grain = fbm(P, 0.003, 2, s + 21)
    H += 0.00020 * grain
    cr = 1 - np.abs(fbm(P, 0.05, 3, s + 31))
    crease = cr ** 8
    H -= 0.0007 * crease
    V *= 1 - 0.06 * crease
    Rg += 0.03 * m2 + 0.02 * grain

    seamd = np.full(n_, 9.0, np.float32)   # distance to nearest seam centre line (m)
    along = P[:, 2].copy()                 # coordinate along the seam (for stitch spacing)

    if kind == 'tunic':
        ang, rad = body_axis_angle(P)
        # panel tones: front / back / left sleeve / right sleeve differ like separate hides
        ua = LM['uarm_l']; xs = (ua[0] if ua is not None else 0.16) + 0.03
        sleeve = np.abs(P[:, 0]) > xs
        panel = np.where(sleeve, np.where(P[:, 0] > 0, 2, 3), np.where(np.abs(ang) < np.pi / 2, 0, 1))
        rng = np.random.default_rng(s)
        tone = 1 + rng.uniform(-0.10, 0.10, 4).astype(np.float32)
        V *= tone[panel]
        # side seams of the body (x extremes) and a centre-back seam, armhole + sleeve underseams
        dside = rad * np.minimum(np.abs(wrapang(ang - np.pi / 2)), np.abs(wrapang(ang + np.pi / 2)))
        dback = rad * np.abs(wrapang(ang - np.pi))
        db = np.where(sleeve, 9.0, np.minimum(dside, dback))
        ua_z = ua[2] if ua is not None else 1.32
        phi = np.arctan2(P[:, 2] - ua_z, P[:, 1] - (ua[1] if ua is not None else 0))
        rho = np.hypot(P[:, 2] - ua_z, P[:, 1])
        dunder = np.where(sleeve, rho * np.abs(wrapang(phi + np.pi / 2)), 9.0)
        darm = np.where(P[:, 2] > ua_z - 0.12, np.abs(np.abs(P[:, 0]) - xs), 9.0)
        # short front neck slit (laced/sewn) so a seam reads from the front too
        dneck = np.where((P[:, 2] > ua_z - 0.20) & ~sleeve & (np.abs(ang) < 0.6), rad * np.abs(ang), 9.0)
        db = np.minimum(db, dneck)
        seamd = np.minimum(np.minimum(db, dunder), darm)
        along = np.where(darm < np.minimum(db, dunder), P[:, 1] + P[:, 2], np.where(sleeve, P[:, 0], P[:, 2]))
        # dark, irregular worn band toward the hems. Garments are closed solidified shells (no open edges), so the
        # hem is found as the lowest ring of the body part (min z per angle bin) and the outermost ring of each
        # sleeve; real open edges (if a mesh has any) count too.
        cwb = cw[np.abs(cw[:, 0]) <= xs]
        dists = [np.full(n_, 9.0, np.float32)]
        if len(cwb) > 50:
            angv, _ = body_axis_angle(cwb)
            nb = 48; bi = ((angv + np.pi) / (2 * np.pi) * nb).astype(int) % nb
            hz = np.full(nb, np.nan)
            for k in range(nb):
                if (bi == k).any(): hz[k] = cwb[bi == k, 2].min()
            okb = ~np.isnan(hz); hz = np.interp(np.arange(nb), np.arange(nb)[okb], hz[okb], period=nb)
            hz = ndimage.uniform_filter1d(hz, 3, mode='wrap')
            ap = (ang + np.pi) / (2 * np.pi) * nb - 0.5
            hzp = np.interp(ap, np.arange(nb), hz, period=nb)
            dists.append(np.where(sleeve, 9.0, P[:, 2] - hzp))
        for sx in (1, -1):
            sv = cw[(np.sign(cw[:, 0]) == sx) & (np.abs(cw[:, 0]) > xs)]
            if len(sv) > 20:
                xm = np.abs(sv[:, 0]).max()
                dists.append(np.where(sleeve & (np.sign(P[:, 0]) == sx), xm - np.abs(P[:, 0]), 9.0))
        bp = true_boundary_points(o, cw)
        if len(bp) > 8:
            dists.append(cKDTree(bp).query(P, workers=4)[0])
        d = np.min(np.stack(dists), 0)
        wband = 0.06 * (1 + 0.6 * fbm(P, 0.07, 2, s + 41))
        eb = 1 - sstep(0.25 * wband, wband, d)
        V *= 1 - K_EDGE * eb * (0.75 + 0.5 * sstep(-0.3, 0.6, fbm(P, 0.03, 2, s + 43)))
        Rg -= 0.05 * eb; warm -= 0.3 * eb
        H += 0.0006 * np.exp(-(d / 0.006) ** 2)    # slightly rolled / thickened edge
        V *= 1 - 0.12 * np.exp(-(d / 0.005) ** 2)  # raw cut edge line
        # greasy zones: belly / where hands wipe (front, waist to upper thigh), underarms
        sp = LM['spine']; zw = sp[2] if sp is not None else 0.95
        front = np.clip(-N[:, 1], 0, 1)
        g = front * np.exp(-((P[:, 2] - (zw - 0.08)) / 0.14) ** 2) * np.exp(-(P[:, 0] / 0.14) ** 2)
        g += 0.8 * np.exp(-((np.abs(P[:, 0]) - xs) / 0.05) ** 2) * np.exp(-((P[:, 2] - (ua_z - 0.10)) / 0.06) ** 2)
        g *= 0.7 + 0.6 * sstep(-0.4, 0.5, fbm(P, 0.05, 2, s + 51))
        g = np.clip(g, 0, 1)
        V *= 1 - 0.12 * g; Rg -= 0.08 * g; warm -= 0.4 * g

    if kind == 'legs':
        verts = cw
        ang, rad, side = leg_frames(P, verts)
        kz = np.where(side > 0, (LM['knee_l'] if LM['knee_l'] is not None else [0, 0, verts[:, 2].min() + 0.38])[2],
                      (LM['knee_r'] if LM['knee_r'] is not None else [0, 0, verts[:, 2].min() + 0.38])[2])
        fz = np.where(side > 0, (LM['foot_l'] if LM['foot_l'] is not None else [0, 0, verts[:, 2].min()])[2],
                      (LM['foot_r'] if LM['foot_r'] is not None else [0, 0, verts[:, 2].min()])[2])
        z = P[:, 2]
        # each leg = separately smoked hide pieces: upper piece / lower piece joined by an oblique seam at mid-calf
        jz = kz - 0.17 + 0.03 * np.sin(ang + 0.6 * side)
        rng = np.random.default_rng(s)
        tone = 1 + rng.uniform(-0.08, 0.08, 4).astype(np.float32)
        piece = (z < jz).astype(int) + np.where(side > 0, 0, 2)
        V *= tone[piece]
        # long seams: front-outer (visible from front and side) and back-inner
        d1 = rad * np.abs(wrapang(ang - math.radians(65)))
        d2 = rad * np.abs(wrapang(ang - math.radians(-150)))
        d3 = np.abs(z - jz)
        if not CALFSEAM: d3 = d3 + 1e3   # v12 review: horizontal bands read as quilted trousers
        seamd = np.minimum(np.minimum(d1, d2), d3)
        along = np.where(d3 < np.minimum(d1, d2), rad * ang, z)
        # wrinkle rings at knee (front + back) and bunching above the ankle
        wrp = 2.2 * fbm(P, 0.06, 2, s + 61)
        env = np.exp(-((z - kz) / 0.075) ** 2) + sstep(fz + 0.20, fz + 0.06, z) * sstep(fz - 0.02, fz + 0.04, z)
        env *= 0.6 + 0.5 * sstep(-0.5, 0.5, fbm(P, 0.08, 1, s + 63))
        rings = np.sin(2 * np.pi * z / 0.032 + wrp + 0.8 * np.sin(ang * 2))
        valley = np.clip(-rings, 0, 1) ** 1.5 * env
        H += 0.0016 * RING * rings * env
        V *= 1 - 0.16 * RING * valley
        # sag folds down the shin/thigh (long soft vertical folds instead of skin-tight)
        sag = np.sin(ang * 5 + 3 * fbm(P, 0.15, 2, s + 65))
        H += 0.0012 * sag; V *= 1 - 0.05 * np.clip(-sag, 0, 1)
        # worn, lighter, rougher knees (front)
        fwd = np.clip(np.cos(ang - 0.15 * side), 0, 1)   # 0 rad = front of leg
        kn = np.exp(-((z - kz + 0.01) / 0.065) ** 2) * fwd ** 2 * (0.7 + 0.5 * sstep(-0.4, 0.5, fbm(P, 0.04, 2, s + 67)))
        V *= 1 + K_KNEE * kn; Rg += 0.05 * kn; warm -= 0.5 * kn
        # dirt toward the ankle + darker back of knee
        dirt = sstep(fz + 0.22, fz + 0.02, z) * (0.6 + 0.4 * fbm(P, 0.05, 2, s + 69))
        V *= 1 - 0.14 * dirt
        V *= 1 - 0.08 * np.exp(-((z - kz) / 0.06) ** 2) * np.clip(-np.cos(ang), 0, 1)
        # thong ties: below the knee and above the ankle
        if TIES:
            for zc in (kz - 0.085, fz + 0.115):
                zz = zc + 0.012 * np.sin(ang + 1.0)
                tb = np.exp(-((z - zz) / 0.0065) ** 4)
                V *= 1 - 0.38 * tb; H += 0.0020 * tb; Rg -= 0.04 * tb
                H -= 0.0008 * np.exp(-((z - zz) / 0.016) ** 2) * (1 - tb)  # hide pinched in around the thong

    # --- seams with stitches (sinew): dark line + dirt halo + raised flap, light stitch dashes
    if (seamd < 1).any():
        wob = 0.002 * fbm(P, 0.04, 1, s + 71)
        dd = np.abs(seamd + wob)
        core = np.exp(-(dd / 0.0028) ** 2); halo = np.exp(-(dd / 0.014) ** 2)
        V *= (1 - K_SEAM * core) * (1 - 0.10 * halo)
        H += 0.0009 * np.exp(-((dd - 0.004) / 0.004) ** 2) - 0.0005 * core
        st = (np.mod(along / 0.009, 1.0) < 0.45) & (dd > 0.002) & (dd < 0.0055)
        V = np.where(st, V * 1.18, V); H += 0.0003 * st
        Rg += 0.03 * halo

    # ---------------------------------------------------------------- compose images
    # keep the garment's overall tone: renormalise so the median value multiplier is ~1
    V = V / np.median(V[cov.reshape(-1)])
    V = np.clip(V, 0.45, 1.5)
    col = alb.astype(np.float32)
    mean = col.mean(0)  # flatten most of the old tiled pattern, keep 35% of its detail
    col = mean + 0.35 * (col - mean)
    col = col * V[:, None]
    hue = np.stack([1 + 0.04 * warm, 1 + 0.005 * warm, 1 - 0.05 * warm], -1)
    col = np.clip(col * hue, 0, 1)
    Rg = np.clip(Rg, 0.75, 0.92)
    Hi = H.reshape(R, R)
    gy, gx = np.gradient(Hi.astype(np.float64))
    k = NSTR / texel
    nx, ny = -gx * k, -gy * k
    nz = np.ones_like(nx); nl_ = np.sqrt(nx * nx + ny * ny + 1)
    nrm = np.stack([nx / nl_, ny / nl_, nz / nl_], -1) * 0.5 + 0.5
    imgs = {}
    base = o.name.replace('.', '_')
    for key, arr in (('col', col.reshape(R, R, 3)), ('nrm', nrm), ('rgh', np.stack([np.ones_like(Rg), Rg, np.zeros_like(Rg)], -1).reshape(R, R, 3))):
        a8 = (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)[::-1]   # blender rows are bottom-up
        path = os.path.join(DUMP or '/tmp', 'hl_%s_%s.png' % (base, key))
        Image.fromarray(a8).save(path)
        im = bpy.data.images.load(path); im.name = 'hl_%s_%s' % (base, key); im.pack()
        im.colorspace_settings.name = 'sRGB' if key == 'col' else 'Non-Color'
        imgs[key] = im
    # ---------------------------------------------------------------- rewire material
    def tex(im, loc):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; n.location = loc; return n
    tc = tex(imgs['col'], (-700, 300))
    if bc_node is not None and bsdf.inputs['Base Color'].links and bsdf.inputs['Base Color'].links[0].from_node != bc_node:
        mix = bsdf.inputs['Base Color'].links[0].from_node     # keep the vertex-colour multiply
        for i in mix.inputs:
            if i.is_linked and i.links[0].from_node == bc_node: nt.links.new(tc.outputs['Color'], i)
    else:
        nt.links.new(tc.outputs['Color'], bsdf.inputs['Base Color'])
    tn = tex(imgs['nrm'], (-700, -300))
    nm = next((n for n in nt.nodes if n.type == 'NORMAL_MAP'), None) or nt.nodes.new('ShaderNodeNormalMap')
    nm.uv_map = ''; nm.inputs['Strength'].default_value = 1.0
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    tr = tex(imgs['rgh'], (-700, 0))
    sep = nt.nodes.new('ShaderNodeSeparateColor'); sep.location = (-400, 0)
    nt.links.new(tr.outputs['Color'], sep.inputs['Color'])
    for nm_ in ('Roughness', 'Metallic'):
        for l in list(bsdf.inputs[nm_].links): nt.links.remove(l)
    bsdf.inputs['Metallic'].default_value = 0.0
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    bsdf.inputs['Sheen Weight'].default_value = 0.0      # KHR sheen = velvet/felt read
    bsdf.inputs['Coat Weight'].default_value = 0.0
    bsdf.inputs['Specular IOR Level'].default_value = min(bsdf.inputs['Specular IOR Level'].default_value, 0.3)
    for n in list(nt.nodes):   # drop now-unused texture nodes so they are not exported
        if n.type == 'TEX_IMAGE' and not any(out.is_linked for out in n.outputs): nt.nodes.remove(n)
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE': n.interpolation = 'Linear'
    # new UV map becomes the only one
    me.uv_layers.remove(me.uv_layers[old])
    me.uv_layers['hlUV'].name = 'UVMap'
    me.uv_layers.active = me.uv_layers['UVMap']; me.uv_layers['UVMap'].active_render = True


done = []
for o in list(bpy.data.objects):
    if o.type != 'MESH' or RE_SKIP.search(o.name): continue
    kind = 'legs' if RE_LEG.search(o.name) else ('tunic' if RE_TUN.search(o.name) else None)
    if kind is None: continue
    bake(o, kind); done.append((o.name, kind))
print('HL done', done)
kw = dict(filepath=OUT, export_format='GLB', export_skins=True, export_animations=True, export_apply=False)
if FMT != 'AUTO':
    kw['export_image_format'] = FMT
try:
    bpy.ops.export_scene.gltf(**kw, export_image_quality=88)
except TypeError:
    bpy.ops.export_scene.gltf(**kw)
print('HL wrote', OUT, os.path.getsize(OUT) // 1024, 'KB')
os._exit(0)
