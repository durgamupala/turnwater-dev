"""The `photo_ground` way of photographing an item: the panorama's own ground is the ground.

The camera stands exactly where the panorama was taken, so the photo needs no warping and its perspective is right for a
flat ground `eye` metres below. The ground mesh takes, at every point, the photo pixel it covers divided by the light the
panorama throws on level ground. Lit again by the same panorama it gives the photo back, except where the item blocks or
bounces light: sun shadow, contact shadow and colour bounce all come from the render. Real 3D blades, litter and pushed-up
soil stand near the places where the item touches the ground and, on grass, all over its shadow, so the shadow's edge climbs
tufts instead of lying on a flat sheet; each blade takes its colour from photo pixels at its root. The photo's ground was in the
sun: where the item shades it, its own small sun shadows (tyre marks, grass tips) are toned down and its colour is taken back
from the blue of the sky the way a camera's white balance and the eye of the shaded grass itself do (see `shaded`).

  python photo_scene.py SUBJECT.glb OUT.jpg '{"place":"orchard","az":35,"dist":5}'
  python photo_scene.py list

Keys on top of photo_scene's: place (PLACES below), view (panorama column in the middle of the picture, 0-360 degrees from its
left edge; default is the place's first), sky_rot (used instead of view when given), hdri (any Poly Haven panorama with a flat
near ground, when no place is given; on bare earth or gravel also set "grass":0.05, or blades of earth colour appear), grass / litter / stones (multipliers of the place's amounts, 0 is none), blade (m, blade
length), rim (m, height of the pushed-up soil), spread (m, how far the 3D growth reaches from the contact), sink (m),
blade_gain (brightness of the blades against the photo's grass), shade_grass (blades per m2 in the shadow), shade_detail (0-1, how much of
the photo's sunlit fine contrast stays in the shadow), hide (list of name parts: leaves out the model's own patch of ground, such as ["ground_bank","foot_grass"], where the photo's takes over).
"""
import math, os
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import binary_closing, binary_erosion, binary_fill_holes, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

import polyhaven as ph
from camera_finish import finish

# views: (from, to, light on the item, what is behind). Sun column and height are measured from the panorama, not typed in.
PLACES = {
    # farms and houses
    'orchard': dict(hdri='dry_orchard_meadow', use='farm, houses: mown orchard, matted hay, late afternoon sun', blade=.08, litter=.35, views=[
        (325, 350, 'side light', 'row of apple trees running to the horizon; ground clear to 20 m'),
        (100, 140, 'side light', 'single trees, open field; ground clear to 14 m'),
        (15, 60, 'front light', 'apple trunk at 8 m: only for items nearer than 7 m')]),
    'farmhouse': dict(hdri='belfast_farmhouse', use='farm, houses: short dry lawn, low sun', blade=.035, litter=.5, matted=.3, views=[
        (285, 345, 'side light', 'reeds, wire fence, open brown hills; ground clear to 9 m'),
        (76, 92, 'front to side light', 'low bank, conifers and palms, fallen trunk on the left; ground clear to 18 m, a house roof at column 100 to hide behind a building'),
        (45, 75, 'front light', 'fallen trunk at 12 m, big trees'),
        (0, 20, 'front light', 'big plane tree and its shadow at 12 m')]),
    'woodside': dict(hdri='turning_area', use='farm, houses: hay cut at a wood edge, track beside it', blade=.09, litter=.6, views=[
        (110, 150, 'side to front light', 'leafy wood edge, cart track on the right; ground clear to 12 m'),
        (325, 345, 'side light', 'white gravel track curving away, bushes')]),
    'winter_orchard': dict(hdri='winter_orchard', use='farm, items under 4 m (trees all round from 8 m): rough winter grass, dead hay, dull evening sky, hardly any shadow', blade=.1, matted=.65, blade_gain=2., views=[
        (50, 80, 'soft front light', 'pruned vines and fruit trees from 9 m'),
        (315, 340, 'soft side light', 'open rows; ground clear to 9 m'),
        (150, 165, 'soft back light', 'open rows')]),
    'dirt_road': dict(hdri='lonely_road_afternoon', use='farm: broad earth road between fields, very low warm sun', grass=.05, blade=.05, litter=.15, stones=1., rim=.012, sink=.01, views=[
        (345, 370, 'front light', 'road running to the horizon, flat fields'),
        (320, 340, 'side light', 'grass verge, far trees')]),
    'farm_road': dict(hdri='farm_road', use='farm: red gravel road, grey cloud, soft light', grass=.05, blade=.05, litter=.15, stones=1.2, rim=.012, sink=.01, views=[
        (290, 325, 'soft side light', 'road to the horizon, flat-topped hill'),
        (140, 165, 'soft light', 'road and far hills')]),
    'lane': dict(hdri='smelting_tower_02', use='farm: pale stone lane between gorse banks, bright cloud', grass=.05, blade=.06, litter=.2, stones=1.6, rim=.006, sink=.006, views=[
        (325, 345, 'soft side light', 'lane 4 m wide running down to the hills; not for buildings'),
        (140, 165, 'soft light', 'open gravel, conifers; small sign at column 162, hide it behind the item')]),
    'churchyard': dict(hdri='red_church', use='village: cobbled yard, winter sun', grass=.03, blade=.03, litter=.35, stones=.25, rim=.0, sink=.0, views=[
        (35, 70, 'front light', 'bare wood, grey pole at column 72; church wall left of column 30'),
        (232, 262, 'back light', 'misty wood')]),
    # 1900-1930 military and industry
    'rail_yard': dict(hdri='abandoned_hopper_terminal_03', use='military, industry: old rail yard, mossy gravel, hazy sun', grass=.04, blade=.05, litter=.4, stones=1.6, rim=.012, sink=.01, views=[
        (85, 130, 'side light', 'long old works building, birches; ground clear to 25 m'),
        (15, 50, 'front light', 'birches, heaps from 10 m'),
        (230, 260, 'back light', 'flat yard, dark wood')]),
    'gravel_yard': dict(hdri='abandoned_hopper_terminal_04', use='military, industry: pale gravel yard, hard sun', grass=.03, blade=.05, litter=.2, stones=1.6, rim=.012, sink=.01, views=[
        (20, 100, 'front light', 'sleepers and wood edge from 14 m, blue sky'),
        (330, 360, 'side light', 'dark wood edge')]),
    'old_works': dict(hdri='abandoned_tank_farm_02', use='military, industry: trampled earth yard, spring sun', grass=.08, blade=.05, litter=.8, stones=1.2, rim=.015, sink=.012, views=[
        (110, 130, 'side light', 'end of a brick shed, bank, birches; ground clear to 16 m'),
        (285, 299, 'side light', 'bare orchard, small white houses; ground clear to 14 m; a person and metal gates stand right of column 326, keep them out of frame'),
        (75, 100, 'front light', 'brick shed with modern windows: only behind a large item')]),
}
TURF = (.45, .60)       # colour strength of the photo's ground: bare gravel below the first, growth above the second
BASE = dict(grass=1., blade=.07, litter=1., stones=.3, rim=.015, spread=.28, sink=.015, matted=.5, blade_gain=1.25, shade_grass=2600., shade_detail=None, hide=())


def show_places():
    for k, p in PLACES.items():
        print(f"{k:12} {p['hdri']:30} {p['use']}")
        for a, b, light, what in p['views']:
            print(f'{"":14}view {a}-{b}: {light}; {what}')


def panorama(asset, res):
    """(H, W, 3) float array, first row on top; the 16k one is kept as a half-float file and read lazily."""
    npy = f'{ph.CACHE}/{asset}/{res}.npy'
    if not os.path.exists(npy):
        im = bpy.data.images.load(ph.hdri(asset, res))
        W, H = im.size
        a = np.empty(W * H * im.channels, 'f')
        im.pixels.foreach_get(a)
        a = a.reshape(H, W, -1)[::-1, :, :3]
        tmp = f'{npy}.{os.getpid()}.npy'
        np.save(tmp, np.minimum(a, 65000).astype('f2') if res == '16k' else a)
        os.replace(tmp, npy)
        bpy.data.images.remove(im)
    return np.load(npy, mmap_mode='r')


def light_of(pan):
    """Light falling on level ground (rgb), the sun's column (degrees) and height, and the part of that light that is the sun's (rgb)."""
    H, W, _ = pan.shape
    el = (.5 - (np.arange(H // 2) + .5) / H) * np.pi
    dw = (np.pi / H) * (2 * np.pi / W) * np.cos(el)
    E = np.einsum('hwc,h->c', np.asarray(pan[:H // 2], 'f8'), np.sin(el) * dw)
    sm = gaussian_filter(np.asarray(pan[:H // 2]).mean(-1), 3, mode='wrap')
    r, k = np.unravel_index(sm.argmax(), sm.shape)
    yy, xx = np.arange(max(0, r - H // 45), min(H // 2, r + H // 45)), (np.arange(k - H // 45, k + H // 45)) % W
    part = np.asarray(pan[yy], 'f8')[:, xx]
    ring = np.median(np.concatenate([part[0], part[-1], part[:, 0], part[:, -1]]), 0)            # sky just beside the sun
    sun = np.einsum('hwc,h->c', np.maximum(part - ring, 0), (np.sin(el) * dw)[yy])
    return E, (k + .5) / W * 360, math.degrees(el[r]), np.minimum(sun, E * .97)


def shaded(big, E, sun, detail, cast=.42):
    """The photo's sunlit ground made ready to stand in shade: fine contrast that only the low sun drew is eased out, and most of
    the blue-green cast a pure sky light would give it is taken back."""
    lum = np.maximum(big.mean(-1), 1e-5)
    L = np.log(lum)
    soft = gaussian_filter(L, big.shape[1] / 60)
    hi = L - soft
    keep = detail * hi - .12 * np.maximum(hi, 0)
    if detail < .5:                                                             # bare ground: ruts and tyre ribs were drawn by the sun alone
        keep = np.where(keep < 0, .10 * np.tanh(keep / .10), keep)
    out = big * np.exp(keep - hi)[..., None]
    sky = (E - sun) / E
    k = (sky.mean() / np.maximum(sky, 1e-3)) ** cast
    out = out * (k / (k @ np.array([.2126, .7152, .0722])))
    g = out.mean(-1, keepdims=True)
    return (g + (out - g) * .74).astype('f4')


def backplate(pan, view, m, tan_x, tan_y, w, h):
    """The straight camera picture of the panorama (m: camera to world, with `view` rotated onto the panorama)."""
    H, W, _ = pan.shape
    x, y = np.meshgrid(((np.arange(w) + .5) / w * 2 - 1) * tan_x, (1 - (np.arange(h) + .5) / h * 2) * tan_y)
    d = np.stack([x, y, -np.ones_like(x)], -1) @ m.T
    col = (view(np.arctan2(d[..., 1], d[..., 0])) % (2 * np.pi)) / (2 * np.pi) * W - .5
    row = (.5 - np.arctan2(d[..., 2], np.hypot(d[..., 0], d[..., 1])) / np.pi) * H - .5
    r0, r1 = max(0, int(row.min()) - 3), min(H, int(row.max()) + 4)
    c0 = int(np.floor(np.median(col))) - W // 2
    cc = (col - c0) % W
    a, b = max(0, int(cc.min()) - 3), min(W, int(cc.max()) + 4)
    part = np.asarray(pan[r0:r1])[:, (np.arange(a, b) + c0) % W].astype('f4')
    return np.stack([map_coordinates(part[..., k], [row - r0, cc - a], order=1, mode='nearest') for k in range(3)], -1)


def contact_points(objs, rng, top=.07):
    """Points spread over the item's surface where it is within `top` of the ground."""
    out = []
    for o in objs:
        if o.type != 'MESH' or o.hide_render:
            continue
        me = o.data
        me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3, 'f')
        me.vertices.foreach_get('co', v)
        M = np.array(o.matrix_world)
        v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        t = np.empty(len(me.loop_triangles) * 3, 'i')
        me.loop_triangles.foreach_get('vertices', t)
        T = v[t.reshape(-1, 3)]
        T = T[T[..., 2].min(1) < top]
        if not len(T):
            continue
        ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
        n = np.minimum(np.ceil(ar / .0002), 4000).astype(int)
        T = np.repeat(T, n, 0)
        a, b = rng.random((2, len(T), 1))
        f = a + b > 1
        a, b = np.where(f, 1 - a, a), np.where(f, 1 - b, b)
        p = T[:, 0] + a * (T[:, 1] - T[:, 0]) + b * (T[:, 2] - T[:, 0])
        out.append(p[(p[:, 2] < top)])
    p = np.concatenate(out)
    p = p[np.unique((p[:, :2] * 100).round().astype(int), axis=0, return_index=True)[1]]                 # one per cm
    # a floor touches the ground all over; only the outline of the footing meets the open ground
    ij = np.floor((p[:, :2] - p[:, :2].min(0)) / .02).astype(int) + 6
    m = np.zeros(ij.max(0) + 7, bool)
    m[ij[:, 0], ij[:, 1]] = True
    m = binary_fill_holes(binary_closing(m, iterations=4))
    return p[(m & ~binary_erosion(m, iterations=3))[ij[:, 0], ij[:, 1]]]


class Noise:
    """Smooth 2D noise in metres, -1..1."""
    def __init__(self, rng):
        self.g = [gaussian_filter(rng.normal(size=(256, 256)), 1.2, mode='wrap') for _ in range(4)]
        self.g = [g / (2 * g.std()) for g in self.g]

    def __call__(self, x, y, size, k=0):
        return map_coordinates(self.g[k], [np.asarray(y) / size * 3 + 17 * k, np.asarray(x) / size * 3], order=1, mode='wrap')


def material(name, colour, rough=.9, through=0.):
    """Diffuse material whose colour comes from colour(nodes, links)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out, d = N.new('ShaderNodeOutputMaterial'), N.new('ShaderNodeBsdfDiffuse')
    c = colour(N, L)
    L.new(c, d.inputs['Color'])
    last = d.outputs[0]
    if through:
        t, mx = N.new('ShaderNodeBsdfTranslucent'), N.new('ShaderNodeMixShader')
        L.new(c, t.inputs[0])
        mx.inputs[0].default_value = through
        L.new(last, mx.inputs[1])
        L.new(t.outputs[0], mx.inputs[2])
        last = mx.outputs[0]
    L.new(last, out.inputs[0])
    return m, N, L, out, d


def attr_colour(N, L):
    a = N.new('ShaderNodeAttribute')
    a.attribute_name = 'tint'
    return a.outputs['Color']


def mesh(name, v, f, col, mat):
    """v (n, 3), f (m, 3 or 4), col (n, 3) or None."""
    me = bpy.data.meshes.new(name)
    k = f.shape[1]
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.astype('f').ravel())
    me.loops.add(f.size)
    me.loops.foreach_set('vertex_index', f.astype('i').ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype='i'))
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    if col is not None:
        me.attributes.new('tint', 'FLOAT_COLOR', 'POINT').data.foreach_set(
            'color', np.concatenate([col, np.ones((len(v), 1))], 1).astype('f').ravel())
    me.update(calc_edges=True)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def ribbons(root, head, lean, length, width, segs, curl, rng):
    """Bent tapering blades. lean: 0 upright .. 1 lying down; curl adds bend along the blade."""
    n = len(root)
    s = np.linspace(0, 1, segs + 1)
    ang = (lean[:, None] * 1.35 + curl[:, None] * s) .clip(0, 2.05)            # from vertical
    step = length[:, None] / segs
    out = np.concatenate([np.zeros((n, 1)), np.cumsum(np.sin(ang[:, :-1]) * step, 1)], 1)
    up = np.concatenate([np.zeros((n, 1)), np.cumsum(np.cos(ang[:, :-1]) * step, 1)], 1)
    up = np.maximum(up, .003 + .004 * rng.random((n, 1)) * (s > 0))
    turn = head[:, None] + rng.normal(0, .25, (n, 1)) * s
    c = np.stack([root[:, None, 0] + out * np.cos(turn), root[:, None, 1] + out * np.sin(turn), root[:, None, 2] + up], -1)
    side = head + np.pi / 2 + rng.normal(0, .5, n)
    wd = width[:, None] / 2 * (1 - s ** 2.2 * .93)
    off = np.stack([np.cos(side)[:, None] * wd, np.sin(side)[:, None] * wd, rng.normal(0, .3, (n, 1)) * wd], -1)
    v = np.stack([c - off, c + off], 2).reshape(-1, 3)
    b = (np.arange(n)[:, None] * 2 * (segs + 1) + np.arange(segs)[None] * 2).ravel()
    return v, np.stack([b, b + 1, b + 3, b + 2], 1)


def shoot(glb, out, over, DEF, load, drop_lods, world_points):
    place = PLACES[over['place']] if over.get('place') else {}
    c = {**DEF, **BASE, 'ev': 0, **{k: v for k, v in place.items() if k not in ('views', 'use')}}
    amount = {k: c[k] * over.get(k, 1) for k in ('grass', 'litter', 'stones')}
    c.update(over)
    c.update(amount)
    rng = np.random.default_rng(c['seed'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    sub = drop_lods(load(glb))
    for o in [o for o in sub if any(k in o.name for k in c['hide'])]:
        sub.remove(o)
        bpy.data.objects.remove(o)
    root = bpy.data.objects.new('subject', None)
    s.collection.objects.link(root)
    for o in sub:
        if not o.parent:
            o.parent = root
    bpy.context.view_layer.update()
    # models stand on z=0; one built with a footing below that line keeps it, others are set down on their lowest point
    pw = world_points(sub)
    low = float(pw[:, 2].min())
    light = float(np.ptp(pw[:, :2], axis=0).max()) < 7 and not -1.5 < low < -.05     # a cart or an object, not a building
    if light and 'sink' not in over:
        c['sink'] = {True: .022, False: .013}[c['grass'] > .3] if c['sink'] else 0.
    if light and 'rim' not in over and c['rim']:
        c['rim'] = max(c['rim'] * 1.9, .022)
    root.location.z = 0 if -1.5 < low < -.05 else -low - c['sink']
    bpy.context.view_layer.update()
    p = world_points(sub)
    lo, hi = p.min(0), p.max(0)
    size = float(np.linalg.norm(hi - lo))
    look = Vector(c['look'] or ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * .45))
    dist = c['dist'] or size * 1.35 * c['lens'] / 35
    a = math.radians(c['az'])
    cam = Vector((look.x + dist * math.sin(a), look.y - dist * math.cos(a), c['eye']))

    # the panorama is turned so that its column `view` stands behind the middle of the picture
    small = panorama(c['hdri'], '4k')
    E, sun_col, sun_el, sun_E = light_of(small)
    if 'view' in over or 'sky_rot' not in over:
        v = over.get('view', place['views'][0][0] if place else sun_col + 135)
        rot = 90 - c['az'] - v
    else:
        rot = c['sky_rot']
        v = 90 - c['az'] - rot
    rel = (v - sun_col + 180) % 360 - 180
    print(f'PHOTO_GROUND {c["hdri"]} view {v % 360:.0f} sky_rot {rot:.0f}; sun column {sun_col:.0f}, height {sun_el:.0f}, '
          f'{abs(rel):.0f} degrees off the view (180 = behind the camera)')
    cd = bpy.data.cameras.new('cam')
    co = bpy.data.objects.new('cam', cd)
    s.collection.objects.link(co)
    R = (look - cam).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(math.radians(c['tilt']), 3, 'Z')
    co.location, co.rotation_euler = cam, R.to_euler()
    cd.lens = c['lens']
    s.camera = co
    w, h = c['w'], c['h']
    tx = 18 / c['lens'] * min(1, w / h)
    ty = tx * h / w
    to_pan = lambda ang: np.pi - ang - math.radians(rot)
    big = backplate(panorama(c['hdri'], c.get('photo_res', '16k')), to_pan, np.array(R), tx, ty, w * 2, h * 2)
    plate = big.reshape(h, 2, w, 2, 3).mean((1, 3))
    # the sky's share of the light gets part of the white balance too, on the item and the ground alike, so the item's shaded side
    # is no bluer than the shade it stands in; where the light is nearly all sky the photo is balanced for it already
    cast = .30 * min(1., float((sun_E / E).mean()) / .5)
    sky = (E - sun_E) / E
    sky_wb = (sky.mean() / np.maximum(sky, 1e-3)) ** cast
    sky_wb /= sky_wb @ np.array([.2126, .7152, .0722])
    sky_top = 4 * float(np.percentile(np.asarray(small[:len(small) // 2:4, ::4]).mean(-1), 99))
    alb = np.pi / (sun_E + sky_wb * (E - sun_E))                                                             # photo radiance -> colour of level ground

    def pixels(q):
        """World points -> position in the big picture (row, col), and whether they are in the frame."""
        d = (q - np.array(cam)) @ np.array(R)
        z = np.maximum(-d[:, 2], 1e-3)
        x, y = (d[:, 0] / z / tx + 1) * w, (1 - d[:, 1] / z / ty) * h
        return y, x, (d[:, 2] < -.05) & (x > 0) & (x < 2 * w) & (y > 0) & (y < 2 * h)

    # --- ground mesh: fine near the item, coarse outward to the end of its shadow
    con = contact_points(sub, rng)
    kd = cKDTree(con[:, :2])
    tree = BVHTree.FromPolygons(*_soup(sub), epsilon=0)
    no = Noise(rng)
    reach = min(60., (hi[2] - lo[2]) / math.tan(math.radians(max(sun_el, 8))) + 4)
    fine = max(.018, max(hi[0] - lo[0], hi[1] - lo[1]) / 420)

    def axis(a, b):
        t, g, x = [], fine, 0
        while x < reach:
            g = min(g * 1.12, .25)
            x += g
            t.append(x)
        t = np.array(t)
        return np.concatenate([(a - .5 - t)[::-1], np.arange(a - .5, b + .5, fine), b + .5 + t])
    X, Y = np.meshgrid(axis(lo[0], hi[0]), axis(lo[1], hi[1]))
    x, y = X.ravel(), Y.ravel()
    d = kd.query(np.stack([x, y], 1), distance_upper_bound=1.5)[0]
    d = np.where(np.isfinite(d), d, 1.5)

    # as high as turf, but never so steep that it throws specks of shadow of its own under a low sun
    t = np.arange(0, 2, .01)
    slope = np.percentile(np.abs(np.diff(no(*np.meshgrid(t, t), .09, 3), axis=1)) / .01, 99.8)
    bump = min(c['blade'] * .16, .7 * math.tan(math.radians(max(sun_el, 4))) / slope)

    load = np.ones(len(con))                       # a wheel presses the ground up, a rod lying on it does not
    if light:
        load = np.array([(lambda t: t[0].z if t[0] else 0.)(tree.ray_cast(Vector((*q[:2], 9.)), Vector((0, 0, -1)))) for q in con])
        load = np.clip((load - .14) / .25, .12, 1)

    if light and c['grass'] > .3:
        bump *= .3                                 # real blades stand in the shadow and break its edge

    def height(x, y, d):
        lump = 1 + .55 * no(x, y, .22, 0) + (.75 if light else .5) * no(x, y, .07, 1)
        z = c['rim'] * load[kd.query(np.stack([np.ravel(x), np.ravel(y)], 1))[1]] * np.exp(-(np.maximum(d - .012, 0) / (.05 + .025 * no(x, y, .4, 2))) ** 2) * np.maximum(lump, .1)
        # rough footing: breaks up the shadow's edge the way turf and clods do; shaded as level ground (see below)
        return z + bump * no(x, y, .09, 3) * np.clip(d / .1, 0, 1)
    z = height(x, y, d)
    ang = math.pi - math.radians(rot) - math.radians(sun_col)
    share = float((sun_E / E).mean())
    sharp = float(np.clip((share - .12) / .30, 0, 1))                            # no hard shadow under cloud
    print(f'sun gives {share:.0%} of the light on the ground; sky balance {np.round(sky_wb, 2)}')

    def in_shade(q, rays=5):
        """0 sunlit .. 1 in the item's shadow, for points (n, 3)."""
        o = np.zeros(len(q))
        if sharp == 0:
            return o
        for i in range(rays):
            da, de = ((i % 3) - 1) * .006, ((i // 2) - 1) * .006
            el = math.radians(max(sun_el, 3)) + de
            v = Vector((math.cos(ang + da) * math.cos(el), math.sin(ang + da) * math.cos(el), math.sin(el)))
            o += [tree.ray_cast(Vector((*p[:2], p[2] + .012)), v)[0] is not None for p in q]
        return o / rays * sharp
    shade, d_grid = np.zeros(len(x)), d
    k = pixels(np.stack([x, y, z], 1))[2] | (d < .3)
    shade[k] = in_shade(np.stack([x, y, z], 1)[k])
    ny, nx = X.shape
    i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    plate_im = bpy.data.images.new('plate', 2 * w, 2 * h, float_buffer=True, is_data=True)
    plate_im.pixels.foreach_set(np.concatenate([big[::-1], np.ones((2 * h, 2 * w, 1), 'f4')], -1).ravel())
    plate_im.pack()

    if light and c['grass'] > .3 and 'blade_gain' not in over:
        c['blade_gain'] *= 1 + .8 * share                                      # upright blades catch a low sun at a slant, level ground in the photo did not
    detail = c['shade_detail'] if c['shade_detail'] is not None else (.72 if c['grass'] > .3 else .34)
    dark = shaded(big, E, sun_E, detail, .42 - cast)
    dark_im = bpy.data.images.new('plate_shaded', 2 * w, 2 * h, float_buffer=True, is_data=True)
    dark_im.pixels.foreach_set(np.concatenate([dark[::-1], np.ones((2 * h, 2 * w, 1), 'f4')], -1).ravel())
    dark_im.pack()

    def photo(N, L):
        t, u, k = N.new('ShaderNodeTexImage'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeVectorMath')
        t.image, t.extension = plate_im, 'EXTEND'
        L.new(u.outputs['Window'], t.inputs[0])
        k.operation = 'MULTIPLY'
        at, m2 = N.new('ShaderNodeAttribute'), N.new('ShaderNodeVectorMath')
        at.attribute_name, m2.operation = 'tint', 'MULTIPLY'
        L.new(at.outputs['Color'], m2.inputs[0])
        m2.inputs[1].default_value = alb
        t2, sh, mx = N.new('ShaderNodeTexImage'), N.new('ShaderNodeAttribute'), N.new('ShaderNodeMix')
        t2.image, t2.extension, sh.attribute_name, mx.data_type = dark_im, 'EXTEND', 'shade', 'VECTOR'
        L.new(u.outputs['Window'], t2.inputs[0])
        L.new(sh.outputs['Fac'], mx.inputs[0])
        L.new(t.outputs[0], mx.inputs[4])
        L.new(t2.outputs[0], mx.inputs[5])
        L.new(mx.outputs[1], k.inputs[0])
        L.new(m2.outputs[0], k.inputs[1])
        return k.outputs[0]
    m, N, L, mo, bs = material('ground', photo)
    # level shading away from the rim, so the photo's own relief is not lit twice; the rim itself is shaded for real
    g, at, mix, nrm = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeAttribute'), N.new('ShaderNodeMix'), N.new('ShaderNodeVectorMath')
    at.attribute_name = 'level'
    mix.data_type = 'VECTOR'
    nrm.operation = 'NORMALIZE'
    L.new(at.outputs['Fac'], mix.inputs[0])
    L.new(g.outputs['Normal'], mix.inputs[4])
    mix.inputs[5].default_value = (0, 0, 1)
    L.new(mix.outputs[1], nrm.inputs[0])
    L.new(nrm.outputs[0], bs.inputs['Normal'])
    near = np.exp(-(np.maximum(d - .01, 0) / .045) ** 2)[:, None]
    soil = np.array(c.get('soil', (.76, .73, .69)))
    gm = mesh('ground', np.stack([x, y, z], 1), np.stack([i, i + 1, i + 1 + nx, i + nx], 1), 1 - near * (1 - soil), m)
    lv = 1 - .75 * near[:, 0]
    gm.data.attributes.new('level', 'FLOAT', 'POINT').data.foreach_set('value', lv.astype('f'))

    gm.data.attributes.new('shade', 'FLOAT', 'POINT').data.foreach_set('value', shade.astype('f'))

    # --- growth and litter close to the contact

    def spots(n, spread, clump):
        """n points around the contact line, thinning outward, in frame, not inside the item."""
        q = con[rng.integers(0, len(con), n * 6), :2] + rng.normal(0, spread, (n * 6, 2))
        d = kd.query(q)[0]
        k = (d > .004) & (rng.random(len(q)) < np.exp(-d / spread) * np.clip(.62 + clump * no(q[:, 0], q[:, 1], .5, 1) + .3 * no(q[:, 0], q[:, 1], .14, 2), .02, 1))
        q, d = q[k], d[k]
        q = np.concatenate([q, height(q[:, 0], q[:, 1], d)[:, None]], 1)
        k = pixels(q)[2]
        q, d = q[k][:int(n * 1.0)], d[k][:int(n * 1.0)]
        ok = np.array([tree.ray_cast(Vector((*r[:2], r[2] + .001)), Vector((0, 0, 1)), .03)[0] is None for r in q], bool) if len(q) else np.zeros(0, bool)
        return q[ok], d[ok]

    if turf_place := c['grass'] > .3:
        bal = gaussian_filter(big * alb, (12, 12, 0))                               # colour of the ground around each pixel, sunlight taken out
        sat = 1 - bal.min(-1) / np.maximum(bal.max(-1), 1e-5)

    def growing(q):
        """0 on bare track or gravel .. 1 on turf or hay, read from the photo's colour."""
        if not turf_place or not light:
            return np.ones(len(q))
        r, k, _ = pixels(q)
        return np.clip((sat[r.clip(0, 2 * h - 1).astype(int), k.clip(0, 2 * w - 1).astype(int)] - TURF[0]) / (TURF[1] - TURF[0]), 0, 1)

    def tint(q, jitter, pick, gain):
        """Colour from the photo around each root: the `pick`-th darkest of six nearby pixels, so the mix of straw, green and
        earth is the photo's own."""
        px = []
        sq = in_shade(q, 3)[:, None]
        for _ in range(6):
            e = q.copy()
            e[:, :2] += rng.normal(0, jitter, (len(q), 2))
            r, k, _ = pixels(e)
            r, k = r.clip(0, 2 * h - 1).astype(int), k.clip(0, 2 * w - 1).astype(int)
            px.append(big[r, k] * (1 - sq) + dark[r, k] * sq)
        px = np.stack(px, 1)
        o = np.argsort(px.mean(-1), 1)
        idx = o[np.arange(len(q)), rng.integers(pick[0], pick[1] + 1, len(q))]
        col = px[np.arange(len(q)), idx]
        if light:                                  # light bouncing from blade to blade deepens their colour again
            col = (lambda g: g + (col - g) * .78)(col.mean(-1, keepdims=True))
        return (col * alb * gain).clip(0, .8)

    line = len(np.unique((con[:, :2] / .1).astype(int), axis=0)) * .1            # rough length of the contact, m
    leaf, *_ = material('blades', attr_colour, through=.4)
    turf = c['grass'] > .3
    n = int(line * ((2300 if turf else 1100) if light else 3400) * c['grass'])
    if n:
        q, d = spots(n, c['spread'], .55)
        ok = rng.random(len(q)) < growing(q)
        q, d = q[ok], d[ok]
        k = len(q)
        flat = rng.random(k) < c['matted']
        lean = np.where(flat, rng.uniform(.72, 1.05, k), np.abs(rng.normal(.18, .2, k)))
        grain = 2.5 * no(q[:, 0], q[:, 1], .6, 0)                                # neighbours lie the same way
        head = np.where(rng.random(k) < .55, grain * 2 + rng.normal(0, .5, k), rng.random(k) * 7)
        # nobody mows right up to a wall: a taller uneven fringe there; a cart only presses up what it stands in
        edge = .9 if line < 12 else (2.2 + 2.6 * no(q[:, 0], q[:, 1], 1.1, 3)).clip(.5, 6)
        ln = c['blade'] * rng.lognormal(0, .4, k).clip(.35, 2.2) * np.where(flat, 1.2, .6 + edge * np.exp(-d / .07))
        q[:, 2] -= .004
        if light and c['grass'] > .3:           # tufts bent up and aside against what stands in them, over it in front
            ln = ln * (.72 + .55 * np.exp(-d / .03) * rng.random(k))
        vv, ff = ribbons(q, head, lean, ln, rng.uniform(.0020, .0052, k), 5, rng.normal(.8, .5, k), rng)
        col = tint(q, .05 if line < 12 else .3, (2, 5) if turf or not light else (4, 5), c['blade_gain'] * (1 if line < 12 else 1.45))     # a thick fringe shades itself
        # roots sit in shade and old thatch
        up = np.repeat(np.linspace(.55, 1.15, 6) if light and turf else np.linspace(.6, 1.08, 6), 2)[None, :, None]
        mesh('blades', vv, ff, (col[:, None] * up).reshape(-1, 3), leaf)
        print('blades', k)
        # turf standing in the shadow and just round it: the shadow breaks over real blades
        s2 = shade.reshape(ny, nx)
        wide = gaussian_filter((s2 > .3).astype('f'), 5).ravel()
        side = np.stack([np.abs(np.gradient(X, axis=1)).ravel(), np.abs(np.gradient(Y, axis=0)).ravel()], 1)
        cell = side.prod(1)
        ok = (wide > .04) & (d_grid > .015) & pixels(np.stack([x, y, z], 1))[2]
        far_ = np.hypot(x - cam.x, y - cam.y)
        want = np.where(ok, cell * c['shade_grass'] * np.clip(wide * 3, .25, 1) * np.clip(1.5 - far_ / 12, .25, 1), 0) if c['grass'] > .3 and sharp > .2 and light else np.zeros(1)
        k = int(min(want.sum(), 34000))
        if k > 50:
            i_ = rng.choice(len(x), k, p=want / want.sum())
            q = np.stack([x[i_], y[i_]], 1) + rng.uniform(-.55, .55, (k, 2)) * side[i_]
            tuft = no(q[:, 0], q[:, 1], .16, 1) + .5 * no(q[:, 0], q[:, 1], .5, 2)
            q = q[tuft > -.55]
            q = q[rng.random(len(q)) < growing(np.concatenate([q, np.zeros((len(q), 1))], 1))]
            dq = kd.query(q)[0]
            q = np.concatenate([q, (height(q[:, 0], q[:, 1], dq) - .004)[:, None]], 1)
            k = len(q)
            tuft = no(q[:, 0], q[:, 1], .16, 1) + .5 * no(q[:, 0], q[:, 1], .5, 2)
            flat = rng.random(k) < c['matted'] * .8
            lean = np.where(flat, rng.uniform(.6, 1.0, k), np.abs(rng.normal(.22, .22, k)))
            head = 5 * no(q[:, 0], q[:, 1], .6, 0) + rng.normal(0, .9, k)
            ln = c['blade'] * rng.lognormal(-.1, .4, k).clip(.3, 2) * (1 + .45 * tuft).clip(.4, 1.9)
            vv, ff = ribbons(q, head, lean, ln, rng.uniform(.0020, .0048, k), 5, rng.normal(.8, .5, k), rng)
            col = tint(q, .03, (2, 5), c['blade_gain'])
            mesh('shade_blades', vv, ff, (col[:, None] * np.repeat(np.linspace(.6, 1.12, 6), 2)[None, :, None]).reshape(-1, 3), leaf)
            print('blades in the shadow', k)
    n = int(line * 26 * c['litter'])
    if n:
        q, d = spots(n, c['spread'] * 1.5, .7)
        k = len(q)
        vv, ff = leaves(q, rng)
        base = np.array([(.17, .11, .06), (.24, .17, .10), (.11, .075, .05), (.28, .22, .14)])[rng.integers(0, 4, k)]
        lum = tint(q, .1, (2, 4), 1).mean(-1, keepdims=True)
        col = base * (.35 + .65 * (lum / .16)).clip(.4, 1.8) * rng.uniform(.7, 1.2, (k, 1))
        mesh('leaves', vv, ff, np.repeat(col, 15, 0), material('leaves', attr_colour, through=.12)[0])
        q, d = spots(int(line * 14 * c['litter']) + 1, c['spread'] * 1.4, .5)
        if len(q):
            q[:, 2] += .003
            vv, ff = twigs(q, rng)
            col = np.array([.16, .125, .09]) * rng.uniform(.6, 1.5, (len(q), 1))
            mesh('twigs', vv, ff, np.repeat(col, 20, 0), material('twigs', attr_colour)[0])
    n = int(line * 70 * c['stones'])
    if n:
        q, d = spots(n, c['spread'] * 1.1, .7)
        vv, ff = pebbles(q, rng)
        col = tint(q, .03, (2, 5), 1.1)
        mesh('pebbles', vv, ff, np.repeat(col, len(vv) // max(len(q), 1), 0), material('pebbles', attr_colour)[0])

    if light and c['rim']:
        q, d = spots(int(line * (260 if turf else 900)), .032, .8)
        ok = (d < .085) & (rng.random(len(q)) < load[kd.query(q[:, :2])[1]]) if len(q) else d < 0
        q, d = q[ok], d[ok]
        if len(q):
            vv, ff = pebbles(q, rng, .0052, .019)
            col = tint(q, .02, (1, 4), .84)
            mesh('clods', vv, ff, np.repeat(col, len(vv) // len(q), 0), material('clods', attr_colour)[0])

    # --- light: the same panorama
    wd = s.world = bpy.data.worlds.new('sky')
    wd.use_nodes = True
    N, L = wd.node_tree.nodes, wd.node_tree.links
    e, mp, tc = N.new('ShaderNodeTexEnvironment'), N.new('ShaderNodeMapping'), N.new('ShaderNodeTexCoord')
    e.image = bpy.data.images.load(ph.hdri(c['hdri'], '4k'))
    mp.inputs['Rotation'].default_value[2] = math.radians(rot)
    L.new(tc.outputs['Generated'], mp.inputs[0])
    L.new(mp.outputs[0], e.inputs[0])
    lum, ramp, wb = N.new('ShaderNodeRGBToBW'), N.new('ShaderNodeMapRange'), N.new('ShaderNodeMix')
    wb.data_type, wb.blend_type, wb.clamp_result = 'RGBA', 'MULTIPLY', False
    for k, val in (('From Min', sky_top), ('From Max', sky_top * 3), ('To Min', 1.), ('To Max', 0.)):       # the sun's disc keeps its colour
        ramp.inputs[k].default_value = val
    wb.inputs[7].default_value = (*map(float, sky_wb), 1)
    L.new(e.outputs[0], lum.inputs[0])
    L.new(lum.outputs[0], ramp.inputs[0])
    L.new(ramp.outputs[0], wb.inputs[0])
    L.new(e.outputs[0], wb.inputs[6])
    L.new(wb.outputs[2], N['Background'].inputs[0])
    wd.cycles.sampling_method, wd.cycles.sample_map_resolution = 'MANUAL', 4096

    s.render.engine = 'CYCLES'
    s.cycles.samples = c['spp']
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 8
    s.cycles.diffuse_bounces = 6
    s.cycles.transparent_max_bounces = 24
    s.render.threads_mode, s.render.threads = 'FIXED', c['threads']
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.film_transparent = True
    s.view_layers[0].use_pass_object_index = False
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_mode = 'RGBA'
    s.render.image_settings.color_depth = '16'
    exr = os.path.splitext(out)[0] + '.exr'
    s.render.filepath = exr
    if c['blend']:
        bpy.ops.wm.save_as_mainfile(filepath=c['blend'])
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(exr)
    px = np.empty(w * h * im.channels, 'f')
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, -1)[::-1]
    # beyond the ground mesh the photo stands as taken
    full = px[..., :3] + plate * (1 - px[..., 3:4].clip(0, 1))
    np.save(os.path.splitext(out)[0] + '_plate.npy', plate.astype('f2')) if c.get('keep_plate') else None
    if not c['raw']:
        finish(full, out, ev=c['ev'], seed=c['seed'], phone=1.)
    print('SHOT', out)


def _soup(objs):
    V, F, n = [], [], 0
    for o in objs:
        if o.type != 'MESH' or o.hide_render:
            continue
        me = o.data
        me.calc_loop_triangles()
        M = o.matrix_world
        V += [M @ v.co for v in me.vertices]
        F += [tuple(i + n for i in t.vertices) for t in me.loop_triangles]
        n = len(V)
    return V, F


def leaves(q, rng):
    """Small curled dead leaves: 3 x 5 points, lying at odd angles."""
    k = len(q)
    u, t = np.meshgrid([-1, 0, 1], np.linspace(0, 1, 5))
    u, t = u.ravel(), t.ravel()
    L, W = rng.uniform(.018, .05, (k, 1)), rng.uniform(.3, .6, (k, 1))
    prof = np.array([.08, .75, 1, .7, .05])[(t * 4).round().astype(int)]
    curl, fold = rng.normal(.5, .6, (k, 1)), rng.uniform(-.2, .8, (k, 1))
    a = np.stack([L * (t - .5), L * W * prof * u, L * (curl * (t - .5) ** 2 + fold * W * prof * abs(u))], -1)
    a += rng.normal(0, .04, a.shape) * L[..., None]
    return _place(a, q, rng, .35, .004), _grid(k, 5, 3)


def twigs(q, rng):
    k = len(q)
    t = np.linspace(-.5, .5, 5)
    ln, r = rng.uniform(.03, .16, (k, 1)), rng.uniform(.001, .0028, (k, 1))
    mid = np.stack([ln * t, ln * .12 * np.cumsum(rng.normal(0, .5, (k, 5)), 1), ln * .05 * rng.normal(0, 1, (k, 5))], -1)
    an = np.arange(4) * np.pi / 2
    ring = np.stack([0 * an, np.cos(an), np.sin(an)], -1)[None, None]
    a = (mid[:, :, None] + ring * (r * np.linspace(1.2, .6, 5))[:, :, None, None]).reshape(k, -1, 3)
    f = []
    for i in range(4):
        for j in range(4):
            f.append([i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j])
    return _place(a, q, rng, .1, 0.), (np.array(f)[None] + np.arange(k)[:, None, None] * 20).reshape(-1, 4)


def pebbles(q, rng, size=.0035, most=.016):
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=2, radius=1)
    v = np.array([x.co[:] for x in b.verts])
    f = np.array([[x.index for x in y.verts] for y in b.faces])
    b.free()
    k = len(q)
    r = (size * rng.lognormal(0, .6, (k, 1, 1))).clip(.002, most)
    a = v[None] * (1 + .28 * np.einsum('kc,vc->kv', rng.normal(size=(k, 3)), v)[..., None].clip(-1, 1)) * np.array([1, .8, .55]) * r
    return _place(a, q, rng, .3, 0.), (f[None] + np.arange(k)[:, None, None] * len(v)).reshape(-1, 3)


def _place(a, q, rng, tip, lift):
    k = len(q)
    M = np.array([Matrix.Rotation(rng.random() * 7, 3, 'Z') @ Matrix.Rotation(rng.normal(0, tip), 3, 'X') @ Matrix.Rotation(rng.normal(0, tip), 3, 'Y') for _ in range(k)]).reshape(k, 3, 3)
    a = np.einsum('kij,kvj->kvi', M, a)
    q = q.copy()
    q[:, 2] += lift
    return (a + q[:, None]).reshape(-1, 3)


def _grid(k, r, c):
    b = np.array([[i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j] for i in range(r - 1) for j in range(c - 1)])
    return (b[None] + np.arange(k)[:, None, None] * r * c).reshape(-1, 4)
