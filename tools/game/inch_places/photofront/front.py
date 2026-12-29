"""python3 front.py SHEET.json OUT.glb AO.png : the house front of layout.json as a solid thing. u along the house, v up, d out of the wall. uv = its place in the photo sheet, uv1 = its place in the picture of shade, which is worked out here under a plain sky with the street and the houses opposite standing round it"""
import bpy, bmesh, json, sys, os, math, random
R = json.load(open(sys.argv[1])); L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layout.json'))); W = L['span'][1] - L['span'][0]; TOP = L['top']; W0, H0 = 1536, 1024; PX = 90
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; F = []; GL = []; rnd = random.Random(3)
def rect(n, a=0., b=0., c=1., d=1., flip=False):  # part of a piece of the sheet, from its lower left (0, 0) to its upper right (1, 1)
    x0, y0, x1, y1 = R[n]; x0 += 1.5; y0 += 1.5; x1 -= 1.5; y1 -= 1.5; f = (lambda s, t: ((x0 + (x1 - x0) * ((1 - s) if flip else s)) / W0, 1 - (y1 - (y1 - y0) * t) / H0)); return [f(a, b), f(c, b), f(c, d), f(a, d)]
TINT = []; now = [(1, 1, 1)]
def quad(p, uv): F.append((p, uv)); TINT.append(now[0])
def box(u0, u1, v0, v1, d0, d1, uv, side=None, full='', slant=(0, 0)):  # full: 'sides' or 'top' wear a whole piece of the sheet instead of a stretched rim
    """front face from the sheet; the edges take the strip of the sheet that lies next to them"""
    a, b, c, d = uv; e = .035; mix = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t); vl, vr = v1 + slant[0], v1 + slant[1]
    quad([(u0, v0, d1), (u1, v0, d1), (u1, vr, d1), (u0, vl, d1)], uv); s = side or uv
    if side: quad([(u0, v0, d0), (u0, v0, d1), (u0, vl, d1), (u0, vl, d0)], s); quad([(u1, v0, d1), (u1, v0, d0), (u1, vr, d0), (u1, vr, d1)], s); quad([(u0, vl, d1), (u1, vr, d1), (u1, vr, d0), (u0, vl, d0)], s); quad([(u0, v0, d0), (u1, v0, d0), (u1, v0, d1), (u0, v0, d1)], s); return
    if full == 'sides': quad([(u0, v0, d0), (u0, v0, d1), (u0, vl, d1), (u0, vl, d0)], [b, a, d, c]); quad([(u1, v0, d1), (u1, v0, d0), (u1, vr, d0), (u1, vr, d1)], [b, a, d, c])
    else: quad([(u0, v0, d0), (u0, v0, d1), (u0, vl, d1), (u0, vl, d0)], [mix(a, b, e), a, d, mix(d, c, e)]); quad([(u1, v0, d1), (u1, v0, d0), (u1, vr, d0), (u1, vr, d1)], [b, mix(b, a, e), mix(c, d, e), c])
    quad([(u0, vl, d1), (u1, vr, d1), (u1, vr, d0), (u0, vl, d0)], [d, c, b, a] if full == 'top' else [d, c, mix(c, b, e * .5), mix(d, a, e * .5)]); quad([(u0, v0, d0), (u1, v0, d0), (u1, v0, d1), (u0, v0, d1)], [mix(a, d, e * .5), mix(b, c, e * .5), b, a])
wuv = lambda u, v: ((R['wall'][0] + 1 + u * PX * .998) / W0, 1 - (R['wall'][3] - 1 - v * PX * .998) / H0)
# the wall with its openings (hidden behind the stone round them)
S = .17; holes = [(w['u'] - w['w'] / 2 - .07, w['u'] + w['w'] / 2 + .07, w['v'] - .06, w['v'] + w['h'] + .12) for w in L['windows']]; du, dw, dh = L['door']; holes.append((du - dw, du + dw, 0, dh)); PL = .52
US = sorted({0, W, *[q for h in holes for q in h[:2]]}); VS = sorted({PL - .02, TOP, *[q for h in holes for q in h[2:] if q > PL]})
for u0, u1 in zip(US, US[1:]):
    for v0, v1 in zip(VS, VS[1:]):
        if not any(a < (u0 + u1) / 2 < b and c < (v0 + v1) / 2 < d for a, b, c, d in holes): quad([(u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0)], [wuv(u0, v0), wuv(u1, v0), wuv(u1, v1), wuv(u0, v1)])
for a, b, k in ((3.045, 3.1, 0), (4.5, 4.555, 1)): t = rect(f'sill_{1 + k}', .02, .3, .98, .95); box(a, b, .3, 3.22, -.03, .125, t[1:] + t[:1], full='sides')  # a clean stone side behind each post of the old doorway, whose own cut side is ragged
for a, b in ((0, du - dw), (du + dw, W)): t = rect('plinth', a / W, 0, b / W, 1); box(a, b, -.05, PL, -.02, .045, t)
# the sheet's strip along a curve
def arch(i_, w):
    u, hw, v1 = w['u'], w['w'] / 2, w['v'] + w['h']; n = 10; rise = .085; f = lambda s, r: r * (1 - (2 * s - 1) ** 2); fl = bool(w.get('flip')); D1, D0, IN = .03, -.01, -.2; o0, o1 = u - hw - S, u + hw + S; oy = v1 + .165
    for i in range(n):
        s, t = i / n, (i + 1) / n; O = lambda q: (o0 + (o1 - o0) * q, oy + f(q, rise)); I = lambda q: (u - hw + 2 * hw * q, v1 + f(q, rise)); uv = rect(f'arch_{i_}', s, 0, t, 1); (a, b), (c, d), (e, g), (h, k) = I(s), I(t), O(t), O(s)
        quad([(a, b, D1), (c, d, D1), (e, g, D1), (h, k, D1)], uv); quad([(h, k, D1), (e, g, D1), (e, g, D0), (h, k, D0)], [uv[3], uv[2], uv[2], uv[3]]); r = rect(f'jamb_{i_}0', .3, s, .9, t); quad([(a, b, IN), (c, d, IN), (c, d, D1), (a, b, D1)], [r[1], r[2], r[3], r[0]])
    for e, k, fl2 in ((-1, 0, False), (1, 1, True)):
        a, b = sorted((u + e * hw, u + e * (hw + S))); uv = rect(f'jamb_{i_}{k}', 0, 0, 1, 1); v0 = w['v'] - .02
        quad([(a, v0, D1), (b, v0, D1), (b, oy if e > 0 else v1, D1), (a, v1 if e > 0 else oy, D1)], uv); x = u + e * (hw + S); q = [(x, v0, D0), (x, v0, D1), (x, oy, D1), (x, oy, D0)]; quad(q if e < 0 else q[::-1], uv if e < 0 else uv[::-1]); x = u + e * hw; q = [(x, v0, D1), (x, v0, IN), (x, v1, IN), (x, v1, D1)]; quad(q if e < 0 else q[::-1], uv if e < 0 else uv[::-1])
    box(o0 - .02, o1 + .02, w['v'] - .19, w['v'], -.2, .062, rect(f'sill_{i_}'), full='top')
for i, w in enumerate(L['windows']):
    arch(i, w); u, hw, v0, v1 = w['u'], w['w'] / 2, w['v'], w['v'] + w['h']; D = -.13; P = lambda k: rect('paint', .1 + .13 * (k % 5), .1, .3 + .13 * (k % 5), .95); ir = rect('iron')
    # casement: two leaves, three panes each, the upper rail follows the arch
    for k, (a, b, c, d, z) in enumerate([(u - hw, u - hw + .055, v0, v1, 0), (u + hw - .055, u + hw, v0, v1, 0), (u - hw, u + hw, v0, v0 + .06, .004), (u - .042, u + .042, v0 + .04, v1 + .05, .02)]): box(a, b, c, d, D - .05, D + z, P(k + i))
    for s in range(8): q, t = s / 8, (s + 1) / 8; f = lambda s: v1 + .085 * (1 - (2 * s - 1) ** 2); a, b = u - hw + 2 * hw * q, u - hw + 2 * hw * t; uv = P(s); quad([(a, v1 - .055, D + .001), (b, v1 - .055, D + .001), (b, f(t), D + .001), (a, f(q), D + .001)], uv)
    quad([(u - hw, v1 - .055, D - .05), (u + hw, v1 - .055, D - .05), (u + hw, v1 - .055, D), (u - hw, v1 - .055, D)], P(1))
    for e in (-1, 1):
        a, b = sorted((u + e * .042, u + e * (hw - .055)))
        for k in (0, 1): x = (a, a + .038) if k == 0 else (b - .038, b); box(*x, v0 + .06, v1 - .055, D - .045, D - .008, P(k + 2))
        g0, g1 = v0 + .06, v1 - .055; hh = (g1 - g0) / 3; box(a, b, g0, g0 + .045, D - .045, D - .006, P(2)); box(a, b, g1 - .04, g1, D - .045, D - .007, P(3))
        for k in (1, 2): box(a, b, g0 + hh * k - .013, g0 + hh * k + .013, D - .04, D - .012, P(k))
        lean = rnd.uniform(-.006, .006); GL.append([(a, g0, D - .025 + lean), (b, g0, D - .025 - lean), (b, g1, D - .025 - lean), (a, g1, D - .025 + lean)])
    # behind the glass: a dark room, and curtains drawn aside, each otherwise
    quad([(u - hw - .3, v0 - .3, -.6), (u + hw + .3, v0 - .3, -.6), (u + hw + .3, v1 + .4, -.6), (u - hw - .3, v1 + .4, -.6)], ir)
    if not w.get('shut') and i != 4:
        for e in (-1, 1):
            reach = (.16, .26, .2, .34, .1, .22, .1, .3)[i] * (1 if e < 0 else 1.25); n = 14; at = lambda t: (u + e * (hw + .04 - reach * t), -.235 + .022 * math.sin(t * reach * 75 + i) + .008 * math.sin(t * 9 + i))
            for k in range(n): (x0, d0), (x1, d1) = at(k / n), at((k + 1) / n); q = [(x0, v0 + .02, d0), (x1, v0 + .02, d1), (x1, v1 + .1, d1), (x0, v1 + .1, d0)]; uv = rect('paint', k / n * .8, 0, (k + 1) / n * .8, 1); quad(q if e < 0 else q[::-1], uv if e < 0 else uv[::-1])
    # shutters: open against the wall, never quite alike, or shut
    sw = hw + .005
    for e, k in ((-1, w['sl']), (1, w['sr'])):
        fl = (k[1] == '2') == (e < 0); uv = rect('sh_' + k, flip=fl); low = -.05; g_ = (.70, .98, .84, 1.12, .78, 1.0, .9)[(i * 2 + (e > 0) * 3) % 7]; f_ = rnd.uniform(0, .10); now[0] = (g_ * (1 + f_), g_ * (1 + f_ * .5), g_ * (1 - f_ * .3))  # paint faded and dirtied, each its own way
        if w.get('shut'): a, b = sorted((u + e * .004, u + e * sw)); box(a, b, v0 + .012, v1 + .05, -.03, .012 + .004 * (e > 0), uv, slant=(low, 0) if e < 0 else (0, low)); X = u + e * (hw - .0)
        else:
            a, b = sorted((u + e * (hw + .085), u + e * (hw + .085 + sw))); z = .062 + rnd.uniform(0, .012); lean = rnd.choice((.0, .012, .03, .055)) if (i, e) != (5, 1) else .24; n0 = len(F); box(a, b, v0 - .01 + rnd.uniform(-.006, .006), v1 + .055, z, z + .034, uv, slant=(0, low) if e < 0 else (low, 0)); F[n0:] = [([(x, y, d + lean * abs(x - (u + e * (hw + .085))) / sw) for x, y, d in p], t) for p, t in F[n0:]]  # hangs a little off the wall
        now[0] = (1, 1, 1)
        for h in (.2, .82):
            y = v0 + w['h'] * h; a, b = sorted((u + e * (hw + .055), u + e * (hw + .095))); box(a, b, y - .035, y + .035, .02, .072, ir, side=ir); a, b = sorted((u + e * (hw + .03), u + e * (hw + .06))); box(a, b, y - .012, y + .012, .02, .045, ir, side=ir)  # the pin in the stone
            if not w.get('shut'): s0 = u + e * (hw + .085); a, b = sorted((s0, s0 + e * sw * .72)); n0 = len(F); box(a, b, y - .017, y + .017, z + .03, z + .040, ir, side=ir); F[n0:] = [([(x, y_, d + lean * abs(x - s0) / sw) for x, y_, d in p], t) for p, t in F[n0:]]  # its strap along the boards
me = bpy.data.meshes.new('front'); V = [p for q, _ in F for p in q]; me.from_pydata([(u, -d, v) for u, v, d in V], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(F))]); a = me.uv_layers.new(name='UVMap'); a.data.foreach_set('uv', [x for _, t in F for p in t for x in p]); b = me.uv_layers.new(name='shade'); ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER'); ca.data.foreach_set('color', [x for t in TINT for _ in range(4) for x in (*[min(1., c / 1.25) for c in t], 1.)]); o = bpy.data.objects.new('photo_front', me); sc.collection.objects.link(o)
# places in the picture of shade
bpy.context.view_layer.objects.active = o; o.select_set(True); me.uv_layers.active_index = 1; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=.002, correct_aspect=False, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.002); bpy.ops.object.mode_set(mode='OBJECT'); print('faces', len(me.polygons))
m = bpy.data.materials.new('white'); m.use_nodes = True; nt = m.node_tree; nt.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.5, .5, .5, 1); im = bpy.data.images.new('ao', 1024, 1024, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t; me.materials.append(m)
def wallbox(n, x0, x1, y0, y1, z0, z1, c):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); q = bpy.context.object; q.scale = (x1 - x0, y1 - y0, z1 - z0); k = bpy.data.materials.new(n); k.use_nodes = True; k.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1); q.data.materials.append(k); return q
wallbox('road', -40, 40, -40, 12, -.2, -.06, (.2, .2, .2)); wallbox('over', -40, 40, -26, -13.4, 0, 10.5, (.3, .28, .24)); wallbox('left', -12, -.01, .02, 8, 0, 8.6, (.3, .3, .3)); wallbox('right', W + .01, 20, .02, 8, 0, 8.6, (.3, .3, .3)); wallbox('eaves', -.1, W + .1, -.42, .5, TOP + .02, TOP + .5, (.35, .33, .3)); wallbox('behind', 0, W, .3, 8, 0, TOP, (.05, .05, .05))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes; tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6; pw.use_clamp = False; mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0.0; ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 2.6; ad.inputs[2].default_value = .25; K = w.node_tree.links; K.new(tc.outputs['Generated'], sx.inputs[0]); K.new(sx.outputs[2], mx.inputs[0]); K.new(mx.outputs[0], pw.inputs[0]); K.new(pw.outputs[0], ad.inputs[0]); K.new(ad.outputs[0], N['Background'].inputs[1])  # brighter overhead than along the street, so whatever hangs over something shades it
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = 160; c.max_bounces = 3; c.use_denoising = False; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; sc.render.bake.margin = 6; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}); import numpy as np; from PIL import Image
from scipy.ndimage import gaussian_filter
A = np.array(im.pixels[:], 'f4').reshape(1024, 1024, 4)[::-1, :, 0]; print('shade', np.percentile(A[A > 0], (5, 50, 95))); WL = [i for i, f in enumerate(F) if abs(f[0][0][2]) < 1e-6 and abs(f[0][2][2]) < 1e-6]; b_ = me.uv_layers['shade'].data; mid = []
for i in WL: q = np.array([b_[i * 4 + k].uv[:] for k in range(4)]).mean(0); mid.append(A[int((1 - q[1]) * 1023), int(q[0] * 1023)])
K = np.median(mid) / .60; print('wall', np.median(mid), 'over', (A / K > 1).mean()); A = gaussian_filter(A, .45); Image.fromarray((np.clip(A / K, 0, 1) ** .5 * 255 + .5).astype('u1')).save(sys.argv[3])
g = bpy.data.meshes.new('glass'); g.from_pydata([(u, -d, v) for q in GL for u, v, d in q], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(GL))]); go = bpy.data.objects.new('photo_glass', g); sc.collection.objects.link(go); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); go.select_set(True); me.materials.clear()
bpy.ops.export_scene.gltf(filepath=sys.argv[2], use_selection=True, export_format='GLB', export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True)
