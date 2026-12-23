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
blade_gain (brightness of the blades against the photo's grass), shade_grass (blades per m2 in the shadow), shade_lift (times brighter ground in the item's
shadow, set per place from the photo's own shadows), shade_detail (0-1, how much of
the photo's sunlit fine contrast stays in the shadow), hide (list of name parts: leaves out the model's own patch of ground, such as ["ground_bank","foot_grass"], where the photo's takes over).

A natural picture is the default (natural: false gives the older plain view). It is chosen by seed, item, place and az, so the same
call gives the same picture and another seed another framing. Each part can be set by hand:
  shift (-1..1, item off the middle; 0 is centred), tilt (degrees of camera roll), company (a Poly Haven model or a .glb/.gltf path
  standing near the frame's edge, "" for none; none by default), company_at [distance over the item's distance, place across the frame 0..1+],
  tracks (false for none, or the heading in degrees; else read from the wheels' own contact patches), dust (0-1, the place's dust on
  the lowest part, and on bare ground a thin film over the rest), rut_depth (m, bare ground: how deep wheels stand in it), fresh (0-1, how much darker the soil is that they turn up),
  fill (0-1, how far the camera opens up large dark areas; by itself only where the sun gives over 75 % of the light),
  crisp (0-2, fine contrast given back to the panorama; 0 on grass, 1 to 1.5 on bare ground), rough (how much stones or blades hide the low sky from the ground, 0 is a flat sheet), foreground (0 is none, 1-3:
  a few stalks out of focus at a lower corner; easily read as scratches in small pictures), probe (true writes what qa needs to measure
  the ground's brightness and the item's sharpness against the empty place: _probe.npz, _pair.png, _mask.npz).
On a road (places with "park": lane, farm_road, dirt_road) an item smaller than a building is parked on the road's edge, along the road,
with its tracks toward the camera and the verge's own grass at its wheels. That sets view and az, and happens only when none of view,
sky_rot and look is given; a given az picks the nearer of the two ways round. Keys: park (false for none, "left", "right", or true to
force it), skew (degrees its front turns to the verge, 6), verge_h (m, height of the verge's 3D grass, 0 for none), road (panorama column where the road runs away).
"""
import math, os, zlib
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import binary_closing, binary_erosion, binary_fill_holes, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

import polyhaven as ph
from camera_finish import finish as old_finish

# views: (from, to, light on the item, what is behind). Sun column and height are measured from the panorama, not typed in.
PLACES = {
    # farms and houses
    'orchard': dict(hdri='dry_orchard_meadow', use='farm, houses: mown orchard, matted hay, late afternoon sun', blade=.08, litter=.35, mend=[(324.67, 97.38, 62, -150), (127.27, 95.89, 66, 160)], views=[
        (325, 350, 'side light', 'row of apple trees running to the horizon; ground clear to 20 m'),
        (100, 140, 'side light', 'single trees, open field; ground clear to 14 m'),
        (15, 60, 'front light', 'apple trunk at 8 m: only for items nearer than 7 m')]),
    'farmhouse': dict(hdri='belfast_farmhouse', use='farm, houses: short dry lawn, low sun', blade=.035, litter=.5, matted=.3, shade_lift=1.6, big_view=92, views=[
        (285, 345, 'side light', 'reeds, wire fence, open brown hills; ground clear to 9 m'),
        (76, 92, 'front to side light', 'low bank, conifers and palms, fallen trunk on the left; ground clear to 18 m, a house roof at column 100 to hide behind a building'),
        (45, 75, 'front light', 'fallen trunk at 12 m, big trees'),
        (0, 20, 'front light', 'big plane tree and its shadow at 12 m')]),
    'woodside': dict(hdri='turning_area', use='farm, houses: hay cut at a wood edge, track beside it', blade=.09, litter=.6, matted=.8, views=[
        (110, 150, 'side to front light', 'leafy wood edge, cart track on the right; ground clear to 12 m'),
        (325, 345, 'side light', 'white gravel track curving away, bushes')]),
    'winter_orchard': dict(hdri='winter_orchard', use='farm, items under 4 m (trees all round from 8 m): rough winter grass, dead hay, dull evening sky, hardly any shadow', blade=.1, matted=.65, blade_gain=2., views=[
        (50, 80, 'soft front light', 'pruned vines and fruit trees from 9 m'),
        (315, 340, 'soft side light', 'open rows; ground clear to 9 m'),
        (150, 165, 'soft back light', 'open rows')]),
    'dirt_road': dict(hdri='lonely_road_afternoon', use='farm: broad earth road between fields, very low warm sun', grass=.05, blade=.05, litter=.15, stones=1., rim=.012, sink=.01, road=357, verge_h=0., park=[(-1, 3.2, -.2), (1, 3.1, -.2)], views=[
        (345, 370, 'front light', 'road running to the horizon, flat fields'),
        (320, 340, 'side light', 'grass verge, far trees')]),
    'farm_road': dict(hdri='farm_road', use='farm: red gravel road, grey cloud, soft light', grass=.05, blade=.05, litter=.15, stones=1.2, rim=.012, sink=.01, crisp=1.5, road=318, verge_h=.34, park=[(1, 2.0, .1), (-1, 7.5, -1.5)], views=[
        (290, 325, 'soft side light', 'road to the horizon, flat-topped hill'),
        (140, 165, 'soft light', 'road and far hills')]),
    'lane': dict(hdri='smelting_tower_02', use='farm: pale stone lane between gorse banks, bright cloud', grass=.05, blade=.06, litter=.2, stones=1.6, rim=.006, sink=.006, road=332, verge_h=.24, park=[(-1, 2.6, .0), (1, 1.75, .0)], views=[
        (325, 345, 'soft side light', 'lane 4 m wide running down to the hills; not for buildings'),
        (140, 165, 'soft light', 'open gravel, conifers; a small sign at column 162: hide it behind the item (needs "shift": 0)')]),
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
BASE = dict(grass=1., blade=.07, litter=1., stones=.3, rim=.015, spread=.28, sink=.015, matted=.5, blade_gain=1.25, shade_grass=2600., shade_detail=None, shade_lift=1., big_view=None, hide=(),
            natural=True, shift=None, company=None, company_at=None, tracks=None, dust=None, foreground=None, rough=None, rut_depth=None, crisp=None, fresh=None, fill=None, park=None, road=None, verge_h=0.)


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


def shaded(big, E, sun, detail, cast=.42, lift=1.):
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
    return ((g + (out - g) * .74) * lift).astype('f4')


def backplate(pan, view, m, tan_x, tan_y, w, h, mend=()):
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
    for u, v, r, shift in mend:                                                 # leftovers of the panorama's own retouching, cloned over
        y0, x0, r = int(v / 180 * H) - r0, int((u / 360 * W - c0) % W) - a, int(r * W / 16384)
        s = int(shift * W / 16384)
        if r < y0 < part.shape[0] - r and r < min(x0, x0 + s) and max(x0, x0 + s) < part.shape[1] - r:
            yy, xx = np.mgrid[-r:r, -r:r]
            k = np.clip(1.6 - 1.6 * np.hypot(yy, xx) / r, 0, 1)[..., None]
            spot = part[y0 - r:y0 + r, x0 - r:x0 + r]
            spot[:] = spot * (1 - k) + part[y0 - r:y0 + r, x0 + s - r:x0 + s + r] * k
    return np.stack([map_coordinates(part[..., k], [row - r0, cc - a], order=1, mode='nearest') for k in range(3)], -1)


def crisper(big, tx, w, asked, usual):
    """Gives the photo back the fine contrast that ground has in a real picture of this size (measured on 13 real photos: brightness
    steps of 0.17 in log light from pixel to pixel, against 0.06-0.10 here). It never invents: it only lifts what is there."""
    k = asked if asked is not None else usual if usual is not None else 0.
    if not k:
        return big
    s = w / 1200
    lum = np.log(np.maximum(big @ np.array([.2126, .7152, .0722], 'f4'), 1e-5))
    fine, mid = lum - gaussian_filter(lum, 1.7 * s), gaussian_filter(lum, 1.7 * s) - gaussian_filter(lum, 6 * s)
    up = k * np.clip(fine, -.35, .35) + .25 * k * np.clip(mid, -.3, .3)
    return (big * np.exp(up)[..., None]).astype('f4')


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
        p = p[p[:, 2] < top]
        out.append(p[p[:, 2] > -.035] if (p[:, 2] > -.035).any() else p[:0])      # roots or footings deep in the ground are not where it meets the air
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
    c = {**DEF, **BASE, 'ev': 0, **{k: v for k, v in place.items() if k not in ('views', 'use', 'mend', 'park')}}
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
    span = float(np.ptp(pw[:, :2], axis=0).max())
    light = span < 7 and not -1.5 < low < -.05 or c['natural'] and span < 2.5             # a cart or an object, not a building
    dirt = light and c['natural'] and c['grass'] <= .3 and c['rim'] > 0                    # earth or gravel that wheels sink into
    tail = None
    if light and c['natural'] and not -1.5 < low < -.05:
        tail = settle(root, sub, world_points)                                  # which way the tracks of a two-wheeled cart lie
        low = float(world_points(sub)[:, 2].min())
    c['rut'] = 0.
    if dirt:
        c['rut'] = c['rut_depth'] if c['rut_depth'] is not None else (.018 if c['stones'] > 1.3 else .024 if c['stones'] > 1.1 else .016)
    if light and 'sink' not in over:
        c['sink'] = ({True: .018, False: c['rut']} if c['natural'] else {True: .022, False: .013})[c['grass'] > .3] if c['sink'] else 0.
    if light and 'rim' not in over and c['rim']:
        # firm ground hardly bulges: a high rim fills the dark wedge under a tyre, and the wheel looks set on top
        c['rim'] = {True: .010, False: min(c['rim'] * .4, .005)}[c['grass'] > .3] if c['natural'] else max(c['rim'] * 1.9, .022)
    if dirt:
        c['rim'] = .007
    root.location.z = 0 if -1.5 < low < -.05 else -low - c['sink']
    bpy.context.view_layer.update()
    p = world_points(sub)
    spot = None
    if light and c['natural'] and place.get('park') and (c['park'] or c['park'] is None and not {'view', 'sky_rot', 'look'} & set(over)):
        spot = parked(c, over, place, p, tail)
    if c['dust'] is None:
        c['dust'] = (.18 if c['grass'] > .3 else .5) if c['natural'] and light and c['rim'] else 0.
    lo, hi = p.min(0), p.max(0)
    size = float(np.linalg.norm(hi - lo))
    look = Vector(c['look'] or ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * .45))
    dist = c['dist'] or size * 1.35 * c['lens'] / 35
    a = math.radians(c['az'])
    pick = np.random.default_rng([c['seed'] + 77, zlib.crc32(f"{os.path.basename(glb)} {over.get('place')} {c['az']}".encode())])                                # framing by seed: change the seed for another hand
    hand = 1 if pick.random() < .5 else -1
    if c['natural'] and 'tilt' not in over:
        c['tilt'] = float(pick.choice([-1, 1]) * pick.uniform(.5, 1.7))
    cam = Vector((look.x + dist * math.sin(a), look.y - dist * math.cos(a), c['eye']))

    # the panorama is turned so that its column `view` stands behind the middle of the picture
    small = panorama(c['hdri'], '4k')
    E, sun_col, sun_el, sun_E = light_of(small)
    if 'view' in over or 'sky_rot' not in over:
        v = spot['view'] if spot else over.get('view', (c['big_view'] if c['big_view'] is not None and size > 7 else place['views'][0][0]) if place else sun_col + 135)
        rot = 90 - c['az'] - v
    else:
        rot = c['sky_rot']
        v = 90 - c['az'] - rot
    rel = (v - sun_col + 180) % 360 - 180
    print(f'PHOTO_GROUND {c["hdri"]} view {v % 360:.0f} sky_rot {rot:.0f}; sun column {sun_col:.0f}, height {sun_el:.0f}, '
          f'{abs(rel):.0f} degrees off the view (180 = behind the camera)')
    c['road_dir'] = math.pi - math.radians(rot) - math.radians(c['road']) if c['road'] is not None else None
    if spot:
        out_ = c['road_dir'] - spot['side'] * math.pi / 2                       # across the road toward the verge
        across = lambda q: (q[:, :2] - [cam.x, cam.y]) @ [math.cos(out_), math.sin(out_)]
        print(f"parked {'left' if spot['side'] < 0 else 'right'}: az {c['az']:.0f}, view {v % 360:.0f}, middle {across(np.array([look]))[0]:.1f} m off the camera's line, road edge {spot['edge']} m")
    cd = bpy.data.cameras.new('cam')
    co = bpy.data.objects.new('cam', cd)
    s.collection.objects.link(co)
    w, h = c['w'], c['h']
    tx = 18 / c['lens'] * min(1, w / h)
    ty = tx * h / w
    # the item off the middle, as far as it stays whole in the frame
    aim = lambda sx: (look - cam + Vector((math.cos(a), math.sin(a), 0)) * (-sx * tx * (look - cam).length)).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(math.radians(c['tilt']), 3, 'Z')
    sx = c['shift'] if c['shift'] is not None else hand * float(pick.uniform(.18, .34)) if c['natural'] and not c['look'] else 0.
    hand = 1 if sx >= 0 else -1
    if tail is not None and dirt and c['shift'] is None and abs(tail.dot(Vector((math.cos(a), math.sin(a), 0)))) > .2:
        sx = abs(sx) * (-1 if tail.dot(Vector((math.cos(a), math.sin(a), 0))) > 0 else 1)     # leave room where it came from
        hand = 1 if sx >= 0 else -1
    for _ in range(12):
        R = aim(sx)
        q = (p[::7] - np.array(cam)) @ np.array(R)
        if (np.abs(q[:, 0] / -q[:, 2]) / tx).max() < .95 or c['shift'] is not None:
            break
        sx *= .8
    co.location, co.rotation_euler = cam, R.to_euler()
    cd.lens = c['lens']
    s.camera = co
    to_pan = lambda ang: np.pi - ang - math.radians(rot)
    big = backplate(panorama(c['hdri'], c.get('photo_res', '16k')), to_pan, np.array(R), tx, ty, w * 2, h * 2, place.get('mend', ()))
    if c['natural']:                                                            # a stitched panorama has lost the finest contrast that the lens saw
        big = crisper(big, tx, w, over.get('crisp'), c['crisp'] if c['crisp'] is not None else 1. if dirt or c['grass'] > .3 else 0.)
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

    # --- something else ordinary standing about, partly out of the frame, on the same ground with the same contact
    own = sub
    if c['company'] is None:
        c['company'] = ''                                                       # blind reviewers named a lone barrel or tub as a prop in 4 of 6 reviews
    if c['company']:
        mate = neighbour(c['company'], load, drop_lods, cam, a, dist, tx, hand, abs(sx), p, c, pick)
        sub = own + mate
        lo, hi = np.minimum(lo, world_points(mate).min(0)), np.maximum(hi, world_points(mate).max(0))

    # --- ground mesh: fine near the item, coarse outward to the end of its shadow
    con = contact_points(own, rng)
    wheels = wheel_marks(con, p) if light and c['rim'] and c['natural'] and c['tracks'] is not False else []
    if sub is not own:
        con = np.concatenate([con, contact_points(mate, rng)])
    kd = cKDTree(con[:, :2])
    tree = BVHTree.FromPolygons(*_soup(sub), epsilon=0)
    no = Noise(rng)
    paths = track_paths(c, wheels, look, cam, pixels, p) if wheels else []
    relief = ruts(c, paths, look, no) if dirt else None
    reach = min(60., (hi[2] - lo[2]) / math.tan(math.radians(max(sun_el, 8))) + 4)
    fine = max(.018, max(hi[0] - lo[0], hi[1] - lo[1]) / 420)

    flo, fhi = lo.copy(), hi.copy()
    if dirt and paths:
        fine = .013
        q = np.concatenate([q[s_ < 4.6] for q, s_, *_ in paths])
        q = q[pixels(np.concatenate([q, np.zeros((len(q), 1))], 1))[2]]
        if len(q):
            flo[:2], fhi[:2] = np.minimum(lo[:2], q.min(0) + .3), np.maximum(hi[:2], q.max(0) - .3)

    def axis(a, b):
        t, g, x = [], fine, 0
        while x < reach:
            g = min(g * 1.12, .25)
            x += g
            t.append(x)
        t = np.array(t)
        return np.concatenate([(a - .5 - t)[::-1], np.arange(a - .5, b + .5, fine), b + .5 + t])
    X, Y = np.meshgrid(axis(flo[0], fhi[0]), axis(flo[1], fhi[1]))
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
        load = np.clip((load - .14) / .25, .8 if dirt else .12, 1)
        if dirt and wheels:                        # the soil at the wheels is shaped by ruts() instead
            load[np.min([np.hypot(con[:, 0] - q[0], con[:, 1] - q[1]) for q in wheels], 0) < .34] = 0

    if light and c['grass'] > .3:
        bump *= .3                                 # real blades stand in the shadow and break its edge

    def height(x, y, d):
        lump = 1 + .55 * no(x, y, .22, 0) + (.75 if light else .5) * no(x, y, .07, 1)
        z = c['rim'] * load[kd.query(np.stack([np.ravel(x), np.ravel(y)], 1))[1]] * np.exp(-(np.maximum(d - .012, 0) / (.05 + .025 * no(x, y, .4, 2))) ** 2) * np.maximum(lump, .1)
        # rough footing: breaks up the shadow's edge the way turf and clods do; shaded as level ground (see below)
        z = z + bump * no(x, y, .09, 3) * np.clip(d / .1, 0, 1) * (.4 if dirt else 1)
        return z + relief(x, y)[0] if dirt else z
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
    lit = np.ones(len(x))
    if dirt and paths and sharp:                                                # where the photo's ground already lies in shade no sun may draw our ruts
        r, k, ok = pixels(np.stack([x, y, z], 1))
        soft = gaussian_filter(big.mean(-1), w / 50)[r.clip(0, 2 * h - 1).astype(int), k.clip(0, 2 * w - 1).astype(int)]
        lit = np.where(ok, np.clip((soft / np.percentile(soft[ok & (d < 1.4)], 70) - .42) / .25, 0, 1), 1)
        lit = 1 - sharp * (1 - lit)
        z = z - relief(x, y)[0] * (1 - lit) * .8
    shade, d_grid = np.zeros(len(x)), d
    k = pixels(np.stack([x, y, z], 1))[2] | (d < .3)
    shade[k] = in_shade(np.stack([x, y, z], 1)[k])
    if c.get('probe'):
        probe(os.path.splitext(out)[0] + '_probe.npz', x, y, z, d, shade, cam, pixels, tree, con[kd.query(np.stack([x, y], 1))[1], :2])
        first = BVHTree.FromPolygons(*_soup(own), epsilon=0)
        what, far = np.zeros((h // 2, w // 2), 'i1'), np.zeros((h // 2, w // 2), 'f4')     # 1 the item, 2 the company, every other pixel
        for r in range(h // 2):
            for k in range(w // 2):
                v = R @ Vector((((2 * k + 1) / w * 2 - 1) * tx, (1 - (2 * r + 1) / h * 2) * ty, -1))
                t = tree.ray_cast(cam, v)[3]
                if t:
                    f = first.ray_cast(cam, v)[3]
                    what[r, k], far[r, k] = 1 if f and f < t + .01 else 2, t
        np.savez_compressed(os.path.splitext(out)[0] + '_mask.npz', what=what, far=far)
    ny, nx = X.shape
    i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    plate_im = bpy.data.images.new('plate', 2 * w, 2 * h, float_buffer=True, is_data=True)
    plate_im.pixels.foreach_set(np.concatenate([big[::-1], np.ones((2 * h, 2 * w, 1), 'f4')], -1).ravel())
    plate_im.pack()

    if light and c['grass'] > .3 and 'blade_gain' not in over:
        c['blade_gain'] *= 1 + .8 * share                                      # upright blades catch a low sun at a slant, level ground in the photo did not
    detail = c['shade_detail'] if c['shade_detail'] is not None else (.72 if c['grass'] > .3 else .34)
    dark = shaded(big, E, sun_E, detail, .42 - cast, c['shade_lift'] if c['natural'] else 1.)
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
        L.new(t2.outputs[0], mx.inputs[5])
        # tracks: a map laid flat on the ground (red: brightness, green: how far fine stones or blades are pressed smooth, blue: height)
        ge, su, mk, sp, t3, m3, m4 = (N.new('ShaderNode' + n) for n in ('NewGeometry', 'VectorMath', 'TexImage', 'SeparateColor', 'TexImage', 'Mix', 'VectorMath'))
        su.operation, su.inputs[1].default_value, su.inputs[2].default_value = 'MULTIPLY_ADD', (1 / mark_box[2],) * 3, (.5 - mark_box[0] / mark_box[2], .5 - mark_box[1] / mark_box[2], 0)
        mk.name, mk.image, mk.extension, t3.image, t3.extension = 'marks', mark_im, 'EXTEND', soft_im, 'EXTEND'
        m3.data_type, m4.operation = 'VECTOR', 'SCALE'
        L.new(ge.outputs['Position'], su.inputs[0])
        L.new(su.outputs[0], mk.inputs[0])
        L.new(mk.outputs[0], sp.inputs[0])
        L.new(u.outputs['Window'], t3.inputs[0])
        L.new(sp.outputs[1], m3.inputs[0])
        L.new(t.outputs[0], m3.inputs[4])
        L.new(t3.outputs[0], m3.inputs[5])
        L.new(m3.outputs[1], mx.inputs[4])
        L.new(mx.outputs[1], m4.inputs[0])
        L.new(sp.outputs[0], m4.inputs['Scale'])
        L.new(m4.outputs[0], k.inputs[0])
        L.new(m2.outputs[0], k.inputs[1])
        return k.outputs[0]
    # stones and blades hide the low sky from the ground between them, so ground that has lost the high sky goes darker than a flat
    # sheet would: ratio of the light a rough and a flat surface get here, from the sky that the item leaves open
    rough = c['rough'] if c['rough'] is not None else (3. if c['grass'] > .3 else 3. if dirt else 2.2 if c['rim'] else 1.2)
    cav = np.ones(len(x))
    if c['natural'] and rough:
        k = np.flatnonzero((d < 1.4) & pixels(np.stack([x, y, z], 1))[2])
        cav[k] = cavity(small, rot, rough, np.stack([x, y, z], 1)[k], tree, rng, sun_col, sun_el)
        cav = gaussian_filter(cav.reshape(ny, nx), 1.).ravel()
    marks, mark_box = ground_marks(c, paths, look, no, sharp, *((across, spot['edge']) if spot else ()))
    soft_im = bpy.data.images.new('plate_soft', 2 * w, 2 * h, float_buffer=True, is_data=True)
    soft_im.pixels.foreach_set(np.concatenate([gaussian_filter(big, (5, 5, 0))[::-1], np.ones((2 * h, 2 * w, 1), 'f4')], -1).ravel())
    soft_im.pack()
    mark_im = bpy.data.images.new('marks', *marks.shape[1::-1], float_buffer=True, is_data=True)
    mark_im.pixels.foreach_set(marks.astype('f4').ravel())
    mark_im.pack()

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
    bu, sb = N.new('ShaderNodeBump'), N.new('ShaderNodeSeparateColor')
    bu.inputs['Strength'].default_value, bu.inputs['Distance'].default_value = 1., 1.
    L.new(N['marks'].outputs[0], sb.inputs[0])
    L.new(sb.outputs[2], bu.inputs['Height'])
    L.new(nrm.outputs[0], bu.inputs['Normal'])
    L.new(bu.outputs[0], bs.inputs['Normal'])
    near = np.exp(-(np.maximum(d - .01, 0) / .045) ** 2)[:, None]
    soil = np.array(c.get('soil', (.42, .40, .36) if c['natural'] and light and c['grass'] > .3 else (.58, .55, .51) if dirt else (.76, .73, .69)))   # between pressed blades it is dark
    gm = mesh('ground', np.stack([x, y, z], 1), np.stack([i, i + 1, i + 1 + nx, i + nx], 1), (1 - near * (1 - soil)) * cav[:, None], m)
    lv = 1 - .75 * near[:, 0]
    if dirt:
        lv = np.minimum(lv, 1 - relief(x, y)[1] * lit)                                # ruts and lips are lit for real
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
        if light and c['natural']:                  # pressed aside: away from what stands there
            o = q[:, :2] - con[kd.query(q[:, :2])[1], :2]
            head = np.where((d < .09) & (rng.random(k) < .65), np.arctan2(o[:, 1], o[:, 0]) + rng.normal(0, .5, k), head)
            lean = np.where(d < .05, lean * .6 + .4 * rng.uniform(.6, 1.05, k), lean)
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
        # past the shadow the growth thins out over most of a metre: no line where the photo's grass takes over from ours
        outer = np.minimum(gaussian_filter((s2 > .3).astype('f'), min(.30 / fine, 30)) * 2, 1).ravel() if light else 0 * wide
        rim_ = 4 * wide * (1 - wide)
        ok = (np.maximum(wide, outer * .5) > .04) & (d_grid > .015) & pixels(np.stack([x, y, z], 1))[2]
        far_ = np.hypot(x - cam.x, y - cam.y)
        want = np.where(ok, cell * c['shade_grass'] * (np.maximum(np.clip(wide * 3, 0, 1), .30 * outer) if light else .1 + rim_) * np.clip(1.5 - far_ / 12, .25, 1), 0) if c['grass'] > .3 and sharp > .2 and (light or c['natural']) else np.zeros(1)
        k = int(min(want.sum(), 34000))
        if k > 50:
            i_ = rng.choice(len(x), k, p=want / want.sum())
            q = np.stack([x[i_], y[i_]], 1) + rng.uniform(-.55, .55, (k, 2)) * side[i_]
            tuft = no(q[:, 0], q[:, 1], .16, 1) + .5 * no(q[:, 0], q[:, 1], .5, 2)
            keep = tuft > np.where(wide[i_] > .5, -.55, .1 - .5 * wide[i_])           # whole inside the shadow, single tufts outside
            q, band = q[keep], rim_[i_][keep]
            keep = rng.random(len(q)) < growing(np.concatenate([q, np.zeros((len(q), 1))], 1))
            q, band = q[keep], band[keep]
            dq = kd.query(q)[0]
            q = np.concatenate([q, (height(q[:, 0], q[:, 1], dq) - .004)[:, None]], 1)
            k = len(q)
            tuft = no(q[:, 0], q[:, 1], .16, 1) + .5 * no(q[:, 0], q[:, 1], .5, 2)
            flat = rng.random(k) < np.maximum(c['matted'] * .8, .85 * band)               # upright tips along the edge would catch the sun as a neat pale row
            lean = np.where(flat, rng.uniform(.6, 1.0, k), np.abs(rng.normal(.30, .26, k)))
            head = 5 * no(q[:, 0], q[:, 1], .6, 0) + rng.normal(0, .9, k)
            ln = c['blade'] * rng.lognormal(-.1, .4, k).clip(.3, 2) * (1 + .45 * tuft).clip(.4, 1.9) * (1 - .4 * band)
            vv, ff = ribbons(q, head, lean, ln, rng.uniform(.0016, .0040, k), 5, rng.normal(.8, .5, k), rng)
            col = tint(q, .03, (2, 5), c['blade_gain'])
            mesh('shade_blades', vv, ff, (col[:, None] * np.repeat(np.linspace(.6, 1.12, 6), 2)[None, :, None]).reshape(-1, 3), leaf)
            print('blades in the shadow', k)
    if wheels and turf:
        q, head = track_points(paths, pixels, rng)
        k = rng.random(len(q)) < growing(q) if len(q) else []
        if len(q) and k.sum() > 20:
            q, head = q[k], head[k]
            k = len(q)
            q[:, 2] = height(q[:, 0], q[:, 1], kd.query(q[:, :2])[0]) - .003
            vv, ff = ribbons(q, head + rng.normal(0, .35, k), rng.uniform(.85, 1.1, k), c['blade'] * rng.uniform(.6, 1.5, k), rng.uniform(.002, .005, k), 5, rng.normal(.5, .3, k), rng)
            mesh('pressed', vv, ff, np.repeat(tint(q, .04, (2, 5), c['blade_gain'] * .95), 12, 0), leaf)
            print('pressed blades', k)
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
        q, d = spots(int(line * (260 if turf else (420 if c['stones'] > 1.1 else 260) if c['natural'] else 900)), .05 if c['natural'] else .032, .9)
        ok = (d < .11) & (d > .012 * c['natural']) & (rng.random(len(q)) < load[kd.query(q[:, :2])[1]]) if len(q) else d < 0
        q, d = q[ok], d[ok]
        if len(q):
            vv, ff = pebbles(q, rng, *((.0045, .022, .5) if c['natural'] else (.0052, .019)))
            col = tint(q, .02, (1, 4), .84)
            mesh('clods', vv, ff, np.repeat(col, len(vv) // len(q), 0), material('clods', attr_colour)[0])
    if spot and c['verge_h']:
        verge_plants(c, spot, across, con, own, tree, pixels, big, alb, leaf, look, cam, rng, h, w)
    if dirt and paths:                                                          # crumbs and stones thrown out on the lips of the ruts
        P = []
        for t, s_, hd, wd in paths:
            m_ = 3600 if c['stones'] > 1.3 else 1800
            i_ = np.minimum((rng.random(m_) ** 1.5 * len(t) * .75).astype(int), len(t) - 1)
            o_ = rng.choice([-1, 1], m_) * (np.clip(wd, .045, .16) / 2 + np.abs(rng.normal(.032, .022, m_)))
            P.append(np.stack([t[i_, 0] - np.sin(hd[i_]) * o_, t[i_, 1] + np.cos(hd[i_]) * o_], 1))
        q = np.concatenate(P)
        q = q[rng.random(len(q)) < np.clip(.75 + .7 * no(q[:, 0], q[:, 1], .22, 1), .08, 1)]
        if spot and c['verge_h']:
            q = q[across(q) < spot['edge'] + .05]
        q = np.concatenate([q, (height(q[:, 0], q[:, 1], kd.query(q)[0]) - .001)[:, None]], 1)
        q = q[pixels(q)[2]]
        if len(q):
            vv, ff = pebbles(q, rng, *((.0066, .026) if c['stones'] > 1.1 else (.0050, .018)), .4, .2)
            mesh('crumbs', vv, ff, np.repeat(tint(q, .03, (2, 5), 1.05 - .5 * sharp), len(vv) // len(q), 0), material('crumbs', attr_colour)[0]).data.polygons.foreach_set('use_smooth', np.zeros(len(ff), bool))

    if c['dust']:
        r, k, ok = pixels(con)
        if ok.sum() > 5:
            place_col = np.median(big[r[ok].clip(0, 2 * h - 1).astype(int), k[ok].clip(0, 2 * w - 1).astype(int)] * alb, 0)
            dusty(own, (place_col * (1.2 if dirt else 1)).clip(.02, .6), c['dust'], min(.45 if dirt else .34, size * .16), .34 * c['dust'] if dirt else 0.)
            if sub is not own:                                                  # the company has stood out in all weathers
                dusty(mate, (.45 * place_col + .55 * place_col.mean()).clip(.02, .5), .62, 1.7)
    if c['foreground'] is None:
        c['foreground'] = 0.                                                    # single stalks read as scratches when small; on request only
    if c['foreground']:
        front_blades(c, cam, R, tx, ty, -hand, big, alb, leaf, rng, ribbons)
        cd.dof.use_dof = True
        cd.dof.focus_distance = float(np.percentile(np.linalg.norm(p - np.array(cam), axis=1), 20))
        cd.dof.aperture_fstop = 4.5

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
        fill = c['fill'] if c['fill'] is not None else .45 * float(np.clip((share - .75) / .07, 0, 1))
        finish = (lambda *a, **k: camera(*a, empty=plate, fill=fill, cap=1.5 - .35 * float(np.clip((share - .55) / .27, 0, 1)), **k)) if c['natural'] else (lambda *a, **k: old_finish(*a, phone=1., **k))
        finish(full, out, ev=c['ev'], seed=c['seed'])
        if c.get('probe'):                                                      # the empty place through the same exposure
            finish(np.concatenate([full, plate], 1), os.path.splitext(out)[0] + '_pair.png', ev=c['ev'], seed=c['seed'])
    print('SHOT', out)


def neighbour(asset, load, drop_lods, cam, a, dist, tx, side, sx, p, c, pick):
    """A second object on the ground, cut by the frame's edge on the side the item leaves free, clear of the item."""
    objs = [o for o in drop_lods(load(asset if os.path.exists(asset) else ph.model(asset, '2k')))]
    bpy.context.view_layer.update()
    pts = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs if o.type == 'MESH'])
    mid, half = (pts.min(0) + pts.max(0)) / 2, np.ptp(pts[:, :2], axis=0).max() / 2
    fwd, right = Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))
    at = c['company_at'] or (float(pick.uniform(.9, 1.3)), float(pick.uniform(.98, 1.05)))   # distance over the item's, place across the frame
    base = bpy.data.objects.new('company', None)
    bpy.context.collection.objects.link(base)
    for o in objs:
        if not o.parent:
            o.parent = base
    turn = Matrix.Rotation(float(pick.uniform(0, 6.3)), 4, 'Z')
    for far in np.arange(0, 6, .3):                                             # step back until it stands clear of the item
        dd = dist * at[0] + far
        t = Vector((cam.x, cam.y, 0)) + fwd * dd - right * (side * math.tan(math.atan(sx * tx) + math.atan(at[1] * tx)) * dd)
        if np.hypot(p[:, 0] - t.x, p[:, 1] - t.y).min() > half * 1.15 + .12:
            break
    base.matrix_world = Matrix.Translation((t.x, t.y, -pts[:, 2].min() - .012)) @ turn @ Matrix.Translation((-mid[0], -mid[1], 0))
    bpy.context.view_layer.update()
    print('company', asset, f'at {dd:.1f} m')
    return objs


def wheel_marks(con, p):
    """Contact patches of wheels: long and narrow, two or more lying the same way. [(x, y, width)], heading."""
    from scipy.ndimage import binary_dilation, label
    ij = np.floor((con[:, :2] - con[:, :2].min(0)) / .02).astype(int) + 4
    m = np.zeros(ij.max(0) + 5, bool)
    m[ij[:, 0], ij[:, 1]] = True
    lab = label(binary_dilation(m, iterations=2))[0][ij[:, 0], ij[:, 1]]
    out = []
    tall = cKDTree(p[p[:, 2] > .3][:, :2]) if (p[:, 2] > .3).any() else None
    for k in np.unique(lab):
        q = con[lab == k, :2]
        if len(q) < 12 or tall is None or np.median(tall.query(q)[0]) > .05:        # a wheel stands up above its mark, a yoke or a shaft does not
            continue
        mid = q.mean(0)
        v = np.linalg.svd(q - mid, full_matrices=False)[2]
        ln, wd = np.ptp((q - mid) @ v[0]), np.ptp((q - mid) @ v[1])
        if .16 < ln < .9 and wd < .45 * ln:
            out.append((*mid, max(wd, .035), math.atan2(v[0][1], v[0][0]) % math.pi))
    if len(out) < 2:
        return []
    th = np.array([o[3] for o in out])
    e = [np.abs((th - t + math.pi / 2) % math.pi - math.pi / 2) < .25 for t in th]
    best = max(e, key=lambda q: q.sum())
    if best.sum() < 2:
        return []
    out = [o for o, k in zip(out, best) if k]
    print('wheels found', len(out), [tuple(np.round(o, 2).tolist()) for o in out], 'heading', round(math.degrees(out[0][3])))
    return out


def track_paths(c, wheels, look, cam, pixels, p):
    """Where each wheel came from: points every 4 cm with the heading there. The track bends slowly toward the way the place runs."""
    th = float(np.mean([w[3] - wheels[0][3] if abs(w[3] - wheels[0][3]) < 1 else 0 for w in wheels])) + wheels[0][3]
    if isinstance(c['tracks'], (int, float)) and c['tracks'] is not True:
        th = math.radians(c['tracks'])
    away = c['road_dir'] if c.get('road_dir') is not None else math.atan2(look.y - cam.y, look.x - cam.x)
    dirt = c['rut'] > 0
    # a two-wheeled cart is pulled by its shafts, so its tracks lie behind the other end
    mid = np.mean([q[:2] for q in wheels], 0)
    u = np.array([math.cos(th), math.sin(th)])
    along = np.array([(np.array(q[:2]) - mid) @ u for q in wheels])
    e = (p[:, :2] - mid) @ u
    pulled = 0 if np.ptp(along) > .6 or not dirt else 1 if e.max() > -1.3 * e.min() else -1 if -e.min() > 1.3 * e.max() else 0

    base = float(np.ptp(along)) + .25 if dirt else 0.                           # straight on until the hind wheels have rolled over it too

    def run(th, bend):
        s = np.arange(0, 7.5, .04)
        want = (away - th + math.pi) % (2 * math.pi) - math.pi
        if c.get('road_dir') is not None:                                       # along the road, whichever way is nearer
            want = (want + math.pi / 2) % math.pi - math.pi / 2
        elif dirt and not bend:                                                   # toward the camera the way the place runs is the other way
            want = (want + 2 * math.pi) % (2 * math.pi) - math.pi
        hd = th + (np.sign(want) * np.minimum(abs(want), np.maximum(s - base, 0) * .085) if bend or dirt else .035 * s)
        return s, hd
    best = None
    ways = {0: (th, th + math.pi), 1: (th + math.pi,), -1: (th,)}[pulled]
    if c.get('parked') and pulled == 0:
        ways = [min(ways, key=lambda t: math.cos(t - math.atan2(look.y - cam.y, look.x - cam.x)))]
    for t in ways:
        back = math.cos(t - away) > 0
        s, hd = run(t, back)
        paths = [(np.stack([w[0] + np.cumsum(np.cos(hd)) * .04, w[1] + np.cumsum(np.sin(hd)) * .04], 1), s, hd, w[2]) for w in wheels]
        seen = np.mean([pixels(np.concatenate([q, np.zeros((len(q), 1))], 1))[2].mean() for q, *_ in paths])
        if best is None or seen * (1.25 if back else 1) > best[0]:
            best = (seen * (1.25 if back else 1), paths)
    return best[1]


def parked(c, over, place, p, tail):
    """Pulled over: on the road's edge, roughly along the road, its front turned a little toward the verge. Sets c['az'] and c['dist'];
    a given az picks the nearer of the two ways round, a given dist is kept as far as the edge allows it."""
    want = c['park'] if isinstance(c['park'], str) else None
    side, edge, k = next((o for o in place['park'] if want in (None, 'left' if o[0] < 0 else 'right')), place['park'][0])
    lo, hi = p.min(0), p.max(0)
    sizes = (hi - lo)[:2]
    ax = int(sizes[1] > sizes[0])
    mid = edge + k * min(sizes.min(), 2.) / 2
    size = float(np.linalg.norm(hi - lo))
    c['dist'] = max(c['dist'] or size * 1.35 * c['lens'] / 35, mid * 1.1)
    off = math.degrees(math.asin(mid / c['dist']))                              # how far beside the road's far end it stands
    view = place['road'] + side * off
    skew = c['skew'] if c.get('skew') is not None else 6.
    if sizes.max() > 1.25 * sizes.min():
        c['parked'] = True
        to_cam = lambda q: Vector((math.sin(math.radians(q)), -math.cos(math.radians(q)), 0))
        azs = [place['road'] - view - 90 + 90 * ax + 180 * k_ for k_ in (0, 1)]
        azs = [(q + side * skew * (1 if tail is None or tail.dot(to_cam(q)) > 0 else -1) + 180) % 360 - 180 for q in azs]
        if 'az' in over:
            az = min(azs, key=lambda q: abs((q - over['az'] + 180) % 360 - 180))
        elif tail is not None:                                                  # its tracks lie toward the camera, its shafts point away
            az = max(azs, key=lambda q: tail.dot(to_cam(q)))
        else:
            az = azs[c['seed'] % 2]
        c['az'] = az
    return dict(side=side, edge=edge, view=view)


def verge_plants(c, spot, across, con, own, tree, pixels, big, alb, leaf, look, cam, rng, h, w):
    """Grass and weeds of the road's edge standing round and in front of what is parked there, coloured by the photo's own verge."""
    edge, H = spot['edge'], c['verge_h']
    q = con[rng.integers(0, len(con), 900), :2] + rng.normal(0, .24, (900, 2))
    ext = con[rng.integers(0, len(con), 900), :2]                               # and between camera and item
    to = np.array([cam.x, cam.y]) - ext
    ext = ext + to / np.linalg.norm(to, axis=1, keepdims=True) * rng.uniform(.03, .5, (900, 1)) + rng.normal(0, .2, (900, 2))
    q = np.concatenate([q, ext])
    q = q[rng.random(len(q)) < 1 / (1 + np.exp(-(across(q) - edge - .05) / .10))]
    q = q[np.array([tree.find_nearest(Vector((*t, .06)))[3] > .035 for t in q], bool)] if len(q) else q
    q = q[rng.permutation(len(q))[:190]]
    if len(q) < 4:
        return
    # colours: real pixels of the verge beside it, from root to tip
    u = np.array([math.cos(c['road_dir']), math.sin(c['road_dir'])])
    out = np.array([math.cos(c['road_dir'] - spot['side'] * math.pi / 2), math.sin(c['road_dir'] - spot['side'] * math.pi / 2)])
    m = 20000
    s0 = np.array([look.x, look.y]) - out * across(np.array([look]))[0]
    t = s0 + u * rng.uniform(-2.5, 2.5, (m, 1)) + out * (edge + rng.uniform(.1, .9, (m, 1)))
    r, k, ok = pixels(np.concatenate([t, rng.uniform(.0, H, (m, 1))], 1))
    px = big[r[ok].astype(int), k[ok].astype(int)]
    n = rng.integers(14, 46, len(q))
    root = np.repeat(q, n, 0)
    N_ = len(root)
    tall = np.repeat(rng.lognormal(-.25, .4, len(q)).clip(.3, 1.5), n)
    o = rng.normal(0, .028, (N_, 2))
    head = np.arctan2(o[:, 1], o[:, 0]) + rng.normal(0, .5, N_)
    root = np.concatenate([root + o, np.full((N_, 1), -.004)], 1)
    ln = H * tall * rng.uniform(.45, 1.15, N_)
    vv, ff = ribbons(root, head, np.abs(rng.normal(.12, .14, N_)), ln, rng.uniform(.0025, .0055, N_), 6, rng.normal(.75, .4, N_), rng)
    col = px[rng.integers(0, len(px), N_)] * alb
    base = np.repeat(px[rng.integers(0, len(px), len(q))] * alb, n, 0)          # a tuft is mostly of one colour
    col = (.45 * col + .55 * base) * c['blade_gain'] * 2.5
    up = np.repeat(np.linspace(.6, 1.12, 7), 2)[None, :, None]
    mesh('verge', vv, ff, (col[:, None] * up).reshape(-1, 3).clip(0, .8), leaf)
    print('verge blades', N_, 'in', len(q), 'tufts')


def settle(root, objs, world_points):
    """Lets a thing with two wheels tip about its axle until its shafts (or its tail) lie on the ground; says what touches."""
    p = world_points(objs)
    p = p - [0, 0, p[:, 2].min()]
    foot = p[p[:, 2] < .012]
    if len(p) < 200 or len(foot) < 2:
        return
    sizes = np.ptp(p, axis=0)
    ax = 0 if sizes[0] > sizes[1] else 1                                        # the long way of the cart
    if sizes[ax] < 1.2 * sizes[1 - ax] or sizes[ax] < 1.2:
        return
    # the wheels: the lowest spot on each side of the middle line
    m = np.median(p[:, 1 - ax])
    low, tall = np.flatnonzero(p[:, 2] < .05), p[p[:, 2] > .3]
    if not len(tall):
        return
    near = np.zeros(len(p), bool)                                               # a wheel stands up above the spot it touches, a shaft does not
    near[low] = cKDTree(tall[:, :2]).query(p[low, :2])[0] < .06
    sides = [p[near & (np.sign(p[:, 1 - ax] - m) == k)] for k in (-1, 1)]
    if min(map(len, sides)) < 5:
        return
    lowest = [q[np.argsort(q[:, 2])[:12]].mean(0) for q in sides]
    if abs(lowest[0][ax] - lowest[1][ax]) > .15:
        return
    hub = np.mean(lowest, 0)
    e = p[:, ax] - hub[ax]
    if ((np.abs(e) > .45) & (p[:, 2] < .05)).any() and _two_axles(p, e):
        return                                                                  # stands on four wheels
    way = 1 if e.max() > -e.min() else -1
    far = p[e * way > .5 * abs(e * way).max()]
    f = np.stack([(far[:, ax] - hub[ax]) * way, far[:, 2]], 1)
    f = f[f[:, 0] > .5]
    drop = np.arctan2(f[:, 1], f[:, 0]).min()                                    # angle down to the first point that lands
    axis = Vector((0, 1, 0)) if ax == 0 else Vector((-1, 0, 0))
    if abs(drop) > math.radians(.02) and drop < math.radians(40):
        T = Matrix.Translation(Vector((float(hub[0]), float(hub[1]), 0)))
        root.matrix_world = T @ Matrix.Rotation(way * drop, 4, axis) @ T.inverted() @ root.matrix_world
        bpy.context.view_layer.update()
    q = world_points(objs)
    q[:, 2] -= q[:, 2].min()
    e = (q[:, ax] - hub[ax]) * way
    s = np.sign(q[:, 1 - ax] - m)
    w = np.abs(e) < .3
    print(f'two-wheeled: tipped {math.degrees(drop):.1f} degrees, rests on its {"long" if way else ""} end; gap to level ground, mm: '
          f'wheels {q[w & (s < 0), 2].min() * 1000:.0f} {q[w & (s > 0), 2].min() * 1000:.0f}, shaft end {q[e > .5 * e.max(), 2].min() * 1000:.0f}')
    return Vector((-way, 0, 0)) if ax == 0 else Vector((0, -way, 0))


def _two_axles(p, e):
    """True when both sides also touch well away from the first axle, with something wheel-high above the touching spot."""
    k = (np.abs(e) > .45) & (p[:, 2] < .02)
    at = e[k]
    return any(p[(np.abs(e - t) < .12), 2].min() < .02 and ((np.abs(e - t) < .06) & (p[:, 2] > .25)).sum() > 20 for t in np.unique(at.round(1)))


def ruts(c, paths, look, no):
    """The ground's shape where wheels rolled: a rut as deep as the wheels stand in it, soil pressed up in broken lips beside it and
    a little pushed up ahead of the wheel. Gives f(x, y) -> height (m), 0..1 where the shape is."""
    S, n = 15., 2000
    g = (np.arange(n) + .5) / n * S - S / 2
    X, Y = np.meshgrid(g + look.x, g + look.y)
    x, y = X.ravel(), Y.ravel()
    D = c['rut']
    H, M, rut = np.zeros(n * n), np.zeros(n * n), np.zeros(n * n)
    clod = .95 + .34 * no(X, Y, .30, 0).ravel() + .22 * no(X, Y, .07, 1).ravel()
    patch = np.clip(.9 + .45 * no(X, Y, .7, 2).ravel(), .25, 1.2)
    for q, s, hd, wd in paths:
        wd = float(np.clip(wd, .045, .16))
        ahead = np.stack([q[0, 0] - np.cos(hd[0]) * np.arange(.04, .15, .02), q[0, 1] - np.sin(hd[0]) * np.arange(.04, .15, .02)], 1)
        d, i = cKDTree(np.concatenate([q, ahead])).query(np.stack([x, y], 1), distance_upper_bound=.3)
        k = np.flatnonzero(np.isfinite(d))
        i, d = i[k], d[k]
        fore = i >= len(q)
        t = np.where(fore, 0, s[np.minimum(i, len(q) - 1)])
        old = np.clip(1.15 - t / 6.5, 0, 1) * np.where(t < .5, 1, patch[k])       # it loses itself farther back, unevenly
        e = np.maximum(d - wd / 2, 0)
        deep = np.where(fore, .0, 1.) / (1 + (e / .011) ** 4)
        lip = np.exp(-((e - .032) / .019) ** 2) * np.clip(clod[k], 0, 2)
        h = old * D * (-deep + 1.1 * lip)
        a = np.zeros(n * n)
        a[k] = h
        H = np.where(np.abs(a) > np.abs(H), a, H)
        a = np.zeros(n * n)
        a[k] = np.exp(-(np.maximum(e - .05, 0) / .02) ** 2)
        M = np.maximum(M, a)
        # soil pushed up just ahead
        f = np.hypot(x - (q[0, 0] - math.cos(hd[0]) * (.05 + math.sqrt(.9 * D))), y - (q[0, 1] - math.sin(hd[0]) * (.05 + math.sqrt(.9 * D))))
        H = np.maximum(H, D * .7 * np.exp(-(f / .05) ** 2) * np.clip(clod, 0, 1.6)) if len(q) else H
    H, M = H.reshape(n, n), M.reshape(n, n)

    def at(px, py):
        r, k = (np.asarray(py) - look.y + S / 2) / S * n - .5, (np.asarray(px) - look.x + S / 2) / S * n - .5
        return [map_coordinates(m, [r, k], order=1, mode='constant') for m in (H, M)]
    return at


def ground_marks(c, paths, look, no, sharp, across=None, edge=0.):
    S, n = 18., 1500
    M = np.zeros((n, n, 4))
    M[..., 0] = M[..., 3] = 1
    box = (look.x, look.y, S)
    if not paths:
        return M, box
    g = (np.arange(n) + .5) / n * S - S / 2
    X, Y = np.meshgrid(g + look.x, g + look.y)
    turf = c['grass'] > .3
    core, ridge = np.zeros((n, n)), np.zeros((n, n))
    for q, s, hd, wd in paths:
        d, i = cKDTree(q).query(np.stack([X.ravel(), Y.ravel()], 1), distance_upper_bound=.35)
        ok = np.isfinite(d)
        i = i[ok]
        e = d[ok] / (wd / 2 + .02) * (1 + .22 * no(X.ravel()[ok], Y.ravel()[ok], .12, 1))
        fade = np.clip(1 - s[i] / 7.4, 0, 1) ** .6 * np.clip((.92 if c['rut'] else .72) + (.3 if c['rut'] else .5) * no(X.ravel()[ok], Y.ravel()[ok], .45, 2), .15, 1.1)
        a = np.zeros(n * n)
        a[ok] = fade / (1 + np.maximum(e, 0) ** (12 if c['rut'] else 6))
        core = np.maximum(core, a.reshape(n, n))
        a = np.zeros(n * n)
        a[ok] = fade * np.exp(-((e - 1.5) / .38) ** 2)
        ridge = np.maximum(ridge, a.reshape(n, n))
    ridge *= 1 - core
    # broken by the grain of the ground: a tyre presses the high stones and misses the hollows
    grain = no(X, Y, .035, 0) + .8 * no(X, Y, .09, 3)
    core, ridge = core * np.clip(.8 + .35 * grain, 0, 1.2), ridge * np.clip(.25 + .9 * grain, 0, 1.3)
    if turf:
        M[..., 0] = 1 + .26 * core - .24 * ridge
        M[..., 1], M[..., 2] = .7 * core, -.014 * core
    else:
        # the shape is ruts(); a wheel breaks the dry pale skin, and what it turns up below is darker: deep in earth, little in gravel
        # under cloud the tone does the work, no sun draws the rut
        fresh = .44 if c['rut'] < .02 else .44 - .2 * sharp
        fresh = c['fresh'] if c['fresh'] is not None else fresh
        if across is not None and c['verge_h']:
            soft = 1 - .7 / (1 + np.exp(-(across(np.stack([X.ravel(), Y.ravel()], 1)).reshape(n, n) - edge) / .08))
            core, ridge = core * soft, ridge * soft
        M[..., 0] = 1 - fresh * core - .45 * fresh * ridge
        M[..., 1] = (.38 if c['stones'] > 1.3 else .45) * core                  # gravel keeps its grain, earth is rolled smooth
    return M, box


def track_points(paths, pixels, rng):
    P, H = [], []
    for q, s, hd, wd in paths:
        n = 1500
        i = np.minimum((rng.random(n) ** 1.3 * len(q)).astype(int), len(q) - 1)
        o = rng.normal(0, wd * .45 + .012, n)
        P.append(np.stack([q[i, 0] - np.sin(hd[i]) * o, q[i, 1] + np.cos(hd[i]) * o, 0 * o], 1))
        H.append(hd[i])
    P, H = np.concatenate(P), np.concatenate(H)
    k = pixels(P)[2]
    return P[k], H[k]


def cavity(pan, rot, rough, q, tree, rng, sun_col, sun_el, n=80):
    H, W, _ = pan.shape
    st = 4
    L = np.asarray(pan[:H // 2:st, ::st]).mean(-1).astype('f8')
    el = (.5 - (np.arange(L.shape[0]) * st + st / 2) / H) * np.pi
    u = (np.arange(L.shape[1]) * st + st / 2) / W * 2 * np.pi
    far = np.arccos(np.clip(np.sin(el)[:, None] * math.sin(math.radians(sun_el)) + np.cos(el)[:, None] * math.cos(math.radians(sun_el)) * np.cos(u - math.radians(sun_col)), -1, 1))
    P = np.where(far < .07, 0, L) * (np.sin(el) * np.cos(el))[:, None]
    k = rng.choice(P.size, n, p=(P / P.sum()).ravel())
    e, t = el[k // L.shape[1]], math.pi - math.radians(rot) - u[k % L.shape[1]]
    D = np.stack([np.cos(e) * np.cos(t), np.cos(e) * np.sin(t), np.sin(e)], 1)
    G = 2 / (1 + np.sqrt(1 + (rough / np.tan(e)) ** 2))                          # Smith's shadowing of a rough surface
    dirs = [Vector(v) for v in D]
    see = np.array([[tree.ray_cast(o, v)[0] is None for v in dirs] for o in (Vector((a, b, z + .006)) for a, b, z in q)], 'f4')
    low = G[e < .5].mean() if (e < .5).any() else G.min()
    # a little light always comes off the item and the ground beside it, and it comes in low
    return (((see * G).mean(1) + .05 * low) / G.mean() / (see.mean(1) + .05)).clip(.1, 1.2)


def dusty(objs, col, amount, top, film=0.):
    """Dust and dried splashes of the place's own ground: most low down, some in corners and on what faces up, thin and even elsewhere.
    film: how much of it lies on level surfaces higher up."""
    for m in {sl.material for o in objs if o.type == 'MESH' for sl in o.material_slots if sl.material and sl.material.use_nodes}:
        N, L = m.node_tree.nodes, m.node_tree.links

        def new(kind, at=None, **kw):
            n = N.new('ShaderNode' + kind)
            for k, v in kw.items():
                setattr(n, k, v)
            for k, v in (at or {}).items():
                if hasattr(v, 'links'):
                    L.new(v, n.inputs[k])
                else:
                    n.inputs[k].default_value = v
            return n
        calc = lambda op, a, b: new('Math', {0: a, 1: b}, operation=op).outputs[0]
        ramp = lambda x, a, b, c0, c1, kind='SMOOTHSTEP': new('MapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': c0, 'To Max': c1}, interpolation_type=kind).outputs[0]
        for b in [n for n in N if n.type == 'BSDF_PRINCIPLED']:
            g = new('NewGeometry')
            z = new('SeparateXYZ', {0: g.outputs['Position']}).outputs[2]
            up = new('SeparateXYZ', {0: g.outputs['Normal']}).outputs[2]
            # the edge of the splashes is uneven, the coat itself is not: broad drift within a tenth, fine grain within a fifth
            wavy = ramp(new('TexNoise', {'Vector': g.outputs['Position'], 'Scale': 5., 'Detail': 2.}).outputs[0], .3, .7, -.08, .08)
            fine = ramp(new('TexNoise', {'Vector': g.outputs['Position'], 'Scale': 70., 'Detail': 5.}).outputs[0], .3, .7, .78, 1.18)
            low = ramp(calc('ADD', z, calc('MULTIPLY', wavy, min(1., top * 2))), 0., top, amount, 0., 'SMOOTHERSTEP')
            f = low
            if film:
                nook = ramp(new('AmbientOcclusion', {'Distance': .07}, samples=4, only_local=False).outputs['AO'], .35, .95, film * 1.1, 0.)
                f = calc('MAXIMUM', f, calc('ADD', ramp(up, .1, 1., film * .22, film), nook))
            f = calc('MULTIPLY', f, fine)
            for name, target in (('Base Color', (*map(float, col), 1)), ('Roughness', .92), ('Metallic', 0.), ('Coat Weight', 0.)):
                i = b.inputs[name]
                if not i.links and name in ('Metallic', 'Coat Weight') and i.default_value == 0:
                    continue
                kind = ('RGBA', 6, 7, 2) if name == 'Base Color' else ('FLOAT', 2, 3, 0)
                mx = new('Mix', {0: f, kind[1]: i.links[0].from_socket if i.links else i.default_value, kind[2]: target}, data_type=kind[0], clamp_factor=True)
                L.new(mx.outputs[kind[3]], i)


def front_blades(c, cam, R, tx, ty, side, big, alb, leaf, rng, ribbons):
    """A few tall stalks close to the lens at the lower corner, out of focus the way a real aperture leaves them."""
    n = int(16 * c['foreground'])
    R = np.array(R)
    dep, ln = rng.uniform(.6, 1.05, n), rng.uniform(.42, .70, n)
    tip = np.stack([side * tx * dep * rng.uniform(.62, 1.05, n), ty * dep * rng.uniform(-1., -.3, n), -dep], 1) @ R.T + np.array(cam)
    q = tip - np.array([0, 0, .95]) * ln[:, None]
    hh, ww, _ = big.shape
    col = np.median(big[int(hh * .8):].reshape(-1, 3), 0) * alb * 1.3
    v, f = ribbons(q, rng.uniform(0, 6.3, n), rng.uniform(.05, .22, n), ln, rng.uniform(.004, .010, n), 9, rng.normal(.35, .2, n), rng)
    o = mesh('front_blades', v, f, np.repeat(col[None] * rng.uniform(.7, 1.3, (n, 1)), 20, 0).clip(0, .7), leaf)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def metered(lum, wgt):
    return min(.175 / np.exp((np.log(lum + 1e-4) * wgt).sum() / wgt.sum()), 2.4 / max(np.percentile(lum, 97), 1e-4))


def camera(lin, out, ev=0., seed=0, quality=90, empty=None, fill=0., cap=1.5):
    """An ordinary phone or compact camera, set to what 49 real photos of cars, carts and barrels measure (see README): deeper
    shade and a higher white than camera_finish.py, a touch of clipped sky, less grain, less colour. The same for the whole picture."""
    from PIL import Image
    rng = np.random.default_rng(seed)
    h, w, _ = lin.shape
    x = np.clip(lin, 0, None).astype('f4')
    Yw = np.array([.2126, .7152, .0722], 'f4')
    lum = x[:, :min(w, h * 3 // 2)] @ Yw
    hh, ww = lum.shape
    yy, xx = np.mgrid[0:hh, 0:ww]
    r2 = ((xx / ww - .5) ** 2 + (yy / hh - .5) ** 2) * 2
    wgt = np.exp(-r2 * 2.5)
    gain = metered(lum, wgt) * 2 ** ev
    if empty is not None:                                                       # a large dark item may not burn out the sunlit place round it
        g0 = metered(empty @ Yw, wgt) * 2 ** ev
        print(f'exposure {gain:.2f}, of the empty place {g0:.2f}')
        gain = min(gain, g0 * cap)
    if ww < w:                                                                  # the same picture twice, side by side
        r2 = np.concatenate([r2] * (w // ww), 1)
    x *= gain * (1 - .16 * r2)[..., None]
    if fill:                                                                    # a phone opens up large dark areas when sun and shade lie far apart
        b = np.log2(np.maximum(x @ Yw, 1e-4))
        r_, e_ = max(ww // 40, 4), .8                                            # guided filter: no halo along the edges
        m1 = gaussian_filter(b, r_)
        va = gaussian_filter(b * b, r_) - m1 * m1
        k_ = va / (va + e_)
        base = gaussian_filter(k_, r_) * b + gaussian_filter(m1 * (1 - k_), r_)
        x = x * 2 ** (fill * np.clip(math.log2(.22) - base, 0, 3.5))[..., None]
    glow = np.stack([gaussian_filter(np.minimum(x[..., k], 8), ww / 90) for k in range(3)], -1)
    x = x * .982 + glow * .018
    x = np.stack([gaussian_filter(x[..., k], .42) for k in range(3)], -1)
    x = np.minimum(x, 4.)                                                       # the sensor is full
    soft = np.stack([gaussian_filter(x[..., k], .9) for k in range(3)], -1)
    x = x + .6 * np.clip(x - soft, -.25 * np.minimum(x, soft), .25 * soft)       # a pixel beside a sun glint loses a share of its own light, not of the glint's
    shot = rng.normal(size=x.shape).astype('f4')
    shot = .6 * shot + .8 * np.stack([gaussian_filter(shot[..., k], .7) for k in range(3)], -1)
    x = np.clip(x + .45 * shot * np.sqrt(np.maximum(x, 0) * 2.2e-4 + 1.2e-6), 0, None)
    curve = lambda v: 1.105 * v ** 1.72 / (v ** 1.72 + .261)
    y0 = np.maximum(x @ Yw, 1e-6)[..., None]
    y = .5 * curve(x) + .5 * x / y0 * curve(y0)                                 # half per channel, half by brightness: shade keeps its colour
    g = (y @ Yw)[..., None]
    y = np.clip(g + (y - g) * .86, 0, 1)
    y = np.where(y <= .0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - .055)
    kw = {} if out.endswith('.png') else dict(quality=quality)
    Image.fromarray((y * 255 + .5).astype('u1')).save(out, **kw)


def probe(path, x, y, z, d, shade, cam, pixels, tree, foot):
    """For qa: which picture point shows which open ground point, how far that is from the contact, and what is above it."""
    q = np.stack([x, y, z + .004], 1)
    r, k, ok = pixels(q)
    ok &= np.hypot(x - cam.x, y - cam.y) < 25
    i = np.flatnonzero(ok)
    see = np.array([tree.ray_cast(Vector(q[j]), cam - Vector(q[j]))[0] is None for j in i], bool)
    i = i[see]
    up = np.array([tree.ray_cast(Vector(q[j]), Vector((0, 0, 1)), 3.)[0] is not None for j in i], bool)
    o, t = np.stack([x, y], 1)[i] - foot[i], np.array([cam.x, cam.y]) - foot[i]
    front = (o * t).sum(1) / np.maximum(np.linalg.norm(o, axis=1) * np.linalg.norm(t, axis=1), 1e-6)
    np.savez(path, front=front, row=r[i] / 2, col=k[i] / 2, d=d[i], shade=shade[i], under=up)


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


def pebbles(q, rng, size=.0035, most=.016, odd=.28, broken=0.):
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=1 if broken else 2, radius=1)
    v = np.array([x.co[:] for x in b.verts])
    f = np.array([[x.index for x in y.verts] for y in b.faces])
    b.free()
    k = len(q)
    r = (size * rng.lognormal(0, .6, (k, 1, 1))).clip(.002, most)
    a = v[None] * (1 + odd * np.einsum('kc,vc->kv', rng.normal(size=(k, 3)), v)[..., None].clip(-1, 1)) * np.array([1, .8, .55]) * r
    if broken:
        a = a * (1 + rng.normal(0, broken, (k, len(v), 1)).clip(-.45, .45))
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
