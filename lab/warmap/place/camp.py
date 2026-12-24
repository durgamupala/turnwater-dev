"""The Marshal's camp at night, seen steeply from above: the three camps of lab/camp/rules.js (day 6, staying unseen). Kit from tools/game/square/scene.py.
   MODELS=<unpacked town models> python camp.py n=0 out=/tmp/c0 [w= h= spp= share=1] -> out.npz + out.json, packed by market_pack.py
   A spot (x, y) of the rules (390 x 700, y down) lies at ((x - 195) * SX, (700 - y) * SY): deeper than wide, so that the slanted eye sees the camp as the rules have it."""
import os, sys, math, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SQ = os.path.abspath(HERE + '/../../../tools/game/square'); src = open(SQ + '/scene.py').read(); __file__ = SQ + '/scene.py'
exec(src[:src.index('# ---------- always there')])
HERE = REPO + '/lab/warmap/place'; N = int(A.get('n', 0)); C = json.load(open(REPO + '/game/src/war/camps.json'))[N]; SX = 11.6 / 390; SY = SX * 1.26; R = random.Random(60 + N)
def at(x, y): return (x - 195) * SX, (700 - y) * SY
def noisy(name, a, b, scale, tex=None, rough=.95):
    """two grounds in one: worn earth where men walk, grass elsewhere"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; p = nt.nodes['Principled BSDF']; p.inputs['Roughness'].default_value = rough; g = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.42,) * 3; L.new(g.outputs['Position'], mp.inputs[0])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P + 'forest_ground_04_d.webp', check_existing=True); L.new(mp.outputs[0], t.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8; L.new(g.outputs['Position'], n.inputs[0]); r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .44; r.inputs[2].default_value = .60; L.new(n.outputs[0], r.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(r.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*a, 1); mx.inputs[7].default_value = (*b, 1); mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; L.new(t.outputs[0], mu.inputs[6]); L.new(mx.outputs[2], mu.inputs[7]); L.new(mu.outputs[2], p.inputs['Base Color'])
    bw = nt.nodes.new('ShaderNodeRGBToBW'); L.new(t.outputs[0], bw.inputs[0]); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .05; L.new(bw.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], p.inputs['Normal']); return m
bpy.ops.mesh.primitive_plane_add(size=300); bpy.context.object.data.materials.append(noisy('earth', (1.0, 1.06, .92), (.55, .92, .55), .22))
# grass: thin blades in tufts, thicker away from where they walk
GR = mat('grass', col=(.10, .15, .045), rough=.9); GR2 = mat('grass2', col=(.19, .18, .07), rough=.9)
def tufts(n, area, avoid):
    v, f = [], []
    for _ in range(n):
        x, y = area()
        if avoid(x, y): continue
        for _ in range(9):
            a = R.uniform(0, math.tau); h = R.uniform(.09, .26); q = R.uniform(0, .16); bx, by = x + math.cos(a) * q, y + math.sin(a) * q; l = R.uniform(.02, .10); w = .012; i = len(v); v += [(bx - w * math.sin(a), by + w * math.cos(a), 0), (bx + w * math.sin(a), by - w * math.cos(a), 0), (bx + l * math.cos(a), by + l * math.sin(a), h)]; f.append((i, i + 1, i + 2))
    mesh(v, f, R.choice((GR, GR2)))
rect = [(*at(x, y + h), *at(x + w, y)) for x, y, w, h in C['tents']]
def on_way(x, y): return abs(x) < 5.8 and 0 < y < 700 * SY and R.random() < .80
for _ in range(4): tufts(1500, lambda: (R.uniform(-9, 9), R.uniform(-4, 36)), on_way)
for _ in range(2): tufts(420, lambda: (R.uniform(-5.8, 5.8), R.uniform(0, 25)), lambda x, y: False)
EARTH = noisy('worn', (1.7, 1.62, 1.36), (1.3, 1.3, 1.1), .8)
TROD = set()
def path(p, w):
    v, f = [], []; q = [at(*a) for a in p]
    for (x0, y0), (x1, y1) in zip(q, q[1:]):
        k = tuple(sorted(((round(x0, 2), round(y0, 2)), (round(x1, 2), round(y1, 2)))))
        if k in TROD: continue   # there and back is one path
        TROD.add(k); lift = .006 + .003 * len(TROD)
        L_ = math.hypot(x1 - x0, y1 - y0); n = max(2, int(L_ / .3)); nx, ny = -(y1 - y0) / L_, (x1 - x0) / L_
        for i in range(n + 1): t = i / n; b = len(v); x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; v += [(x + nx * (w + R.uniform(-.1, .1)), y + ny * (w + R.uniform(-.1, .1)), lift), (x - nx * (w + R.uniform(-.1, .1)), y - ny * (w + R.uniform(-.1, .1)), lift)]; i and f.append((b - 2, b - 1, b + 1, b))
    o = mesh(v, f, EARTH); o.data.update(); [q.flip() for q in o.data.polygons if q.normal.z < 0]
for g_ in C['guards']: path(g_['p'], .26)
# ---------- tents
def cloth(lit):
    m = bpy.data.materials.new('cloth'); m.use_nodes = True; nt = m.node_tree; L = nt.links; p = nt.nodes['Principled BSDF']; o = nt.nodes['Material Output']; g = nt.nodes.new('ShaderNodeNewGeometry'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.7; n.inputs['Detail'].default_value = 7; L.new(g.outputs['Position'], n.inputs[0]); c = nt.nodes.new('ShaderNodeValToRGB'); c.color_ramp.elements[0].position = .32; c.color_ramp.elements[0].color = (.30, .26, .18, 1); c.color_ramp.elements[1].position = .68; c.color_ramp.elements[1].color = (.56, .50, .37, 1); L.new(n.outputs[0], c.inputs[0]); L.new(c.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .95
    w = nt.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 220; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .004; L.new(g.outputs['Position'], w.inputs[0]); L.new(w.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], p.inputs['Normal'])
    t = nt.nodes.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = (.85, .55, .25, 1); s = nt.nodes.new('ShaderNodeMixShader'); s.inputs[0].default_value = .38; L.new(p.outputs[0], s.inputs[1]); L.new(t.outputs[0], s.inputs[2]); L.new(s.outputs[0], o.inputs[0]); return m
CLO = cloth(1); SEAM = mat('seam', col=(.20, .165, .11), rough=.95)
def tent(x0, y0, x1, y1, lit):
    """a soldiers' ridge tent: sagging ridge, sides pulled out by ropes, open or tied front"""
    w, d = x1 - x0, y1 - y0; along = w >= d * .92; L, B = (w, d) if along else (d, w); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; H_ = min(1.95, .62 * B + .55); M = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(0 if along else math.pi / 2, 4, 'Z'); b4 = set(sc.collection.objects); n, k = 28, 14; ph = R.uniform(0, 6)
    for s in (-1, 1):
        v, f = [], []
        for i in range(n + 1):
            u = i / n; a = (u - .5) * L
            for j in range(k + 1):
                q = j / k; sag = .10 * math.sin(math.pi * u) ** 1.2; pull = .035 * abs(math.sin(u * math.pi * 4)); z = (H_ - sag) * (1 - q) + .03 * q; y = s * B / 2 * (q ** .92) - s * (.07 * math.sin(math.pi * q) + pull * q); fold = .012 * math.sin(a * 9 + ph + q * 3) * q; v.append((a, y, z + fold))
        for i in range(n):
            for j in range(k): p = i * (k + 1) + j; f.append((p, p + 1, p + k + 2, p + k + 1))
        o = mesh(v, f, CLO); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; o.modifiers.new('s', 'SOLIDIFY').thickness = .012
    for i in range(1, int(L / .72) + 1):   # the seams between the widths of cloth
        a = -L / 2 + i * L / (int(L / .72) + 1)
        for s in (-1, 1):
            pts = [(a, s * B / 2 * (q ** .92) - s * .07 * math.sin(math.pi * q) + s * .012, (H_ - .10 * math.sin(math.pi * (a / L + .5)) ** 1.2) * (1 - q) + .045) for q in [j / 8 for j in range(9)]]; [beam(u, v, .016, SEAM) for u, v in zip(pts, pts[1:])]
    beam((-L / 2 - .1, 0, H_ + .02), (L / 2 + .1, 0, H_ + .02), .045, WOODD)
    if R.random() < .7: q = .55; a = R.uniform(-.3, .3) * L; box(a, -B / 2 * q ** .92 + .05, H_ * (1 - q) + .03, .34, .30, .012, SEAM, 0, Matrix.Rotation(math.atan2(H_, B / 2), 4, 'X'))
    for e in (-1, 1):   # the ends: one tied shut, one with its flap back
        a = e * L / 2; gap = .20 if (e > 0) == (lit > .5) else .015
        for s in (-1, 1): mesh([(a, s * gap, .03), (a, s * B / 2 * .97, .03), (a, s * .02, H_ - .02), (a - e * .02, s * (gap * .4 + .01), H_ * .55)], [(0, 1, 2, 3)], CLO).modifiers.new('s', 'SOLIDIFY').thickness = .012
        beam((a, 0, 0), (a, 0, H_ + .12), .05, WOODD); beam((a, 0, H_), (a + e * .62, 0, .02), .014, ROPE)
    for i in range(4):
        a = (i / 3 - .5) * L * .94
        for s in (-1, 1): beam((a, s * B * .40, H_ * .22), (a, s * (B / 2 + .26), .02), .012, ROPE); beam((a, s * (B / 2 + .27), -.05), (a, s * (B / 2 + .24), .14), .03, WOODD)
    bpy.context.view_layer.update()
    for o in set(sc.collection.objects) - b4: o.matrix_world = M @ o.matrix_world
    if lit: glow(cx + R.uniform(-.3, .3) * w * .5, cy, .55, 62 * lit, (1, .56, .20), .10); glow(cx + (w / 2 + .35 if along else 0), cy - (0 if along else d / 2 + .35), .5, 16 * lit, (1, .55, .2), .1)
LIT = {0: (.9, 0, 1, .0, .8), 1: (0, .9, 1, 0, .8, 0, 1), 2: (.9, 0, 0, .9, 0, 1, .0, .7)}[N]
for i, q in enumerate(rect): tent(*[v + e for v, e in zip(q, (.12, .16, -.12, -.16))], LIT[i])
# ---------- the hut he lets nobody into: old boards, one window with a light
def hut(x, y):
    M = Matrix.Translation((x, y + .9, 0)); b4 = set(sc.collection.objects); w, d, h = 2.7, 2.1, 1.75; LG = mat('lit', col=(1, .7, .3), emit=((1, .52, .16), 9.0)); OLD = mat('old', P + 'rough_wood_d.webp', 1, rough=.9, size=1.1, nk=.6, tint=(.78, .66, .52))
    for i in range(12): a = -w / 2 + (i + .5) * w / 12; [box(a, s * d / 2, h / 2, w / 12 - .012, .05, h + R.uniform(-.02, .03), OLD, 0, None, .006) for s in (-1, 1) if not (s < 0 and 5 <= i <= 7)]
    for i in range(9): b = -d / 2 + (i + .5) * d / 9; [box(s * w / 2, b, h / 2, .05, d / 9 - .012, h, OLD, 0, None, .006) for s in (-1, 1)]
    box(.02, -d / 2 - .02, .72, .60, .06, 1.44, WOODD); box(.02, -d / 2 - .045, .72, .05, .03, 1.40, IRON); box(-.82, -d / 2 - .03, 1.02, .52, .05, .50, LG, 0, None, 0); [box(-.82 + e, -d / 2 - .06, 1.02, .035, .03, .54, WOODD) for e in (-.27, 0, .27)]; [box(-.82, -d / 2 - .06, 1.02 + e, .56, .03, .035, WOODD) for e in (-.26, 0, .26)]
    for s in (-1, 1):
        for r_ in range(7):
            for i in range(14): a = -w / 2 - .18 + (i + .5) * (w + .36) / 14; q = r_ / 7; box(a, s * (d / 2 + .26) * (1 - q) - s * .10, h + .06 + q * .78, (w + .36) / 14 - .01, .27, .022, OLD, 0, Matrix.Rotation(-s * -.62, 4, 'X') @ Matrix.Rotation(R.uniform(-.02, .02), 4, 'Z'), .004)
    for s in (-1, 1): mesh([(-w / 2 - .17, s * (d / 2 + .24), h - .02), (w / 2 + .17, s * (d / 2 + .24), h - .02), (w / 2 + .17, 0, h + .80), (-w / 2 - .17, 0, h + .80)], [(0, 1, 2, 3)], OLD).modifiers.new('s', 'SOLIDIFY').thickness = .05
    for s in (-1, 1): mesh([(s * w / 2, -d / 2, h), (s * w / 2, d / 2, h), (s * w / 2, 0, h + .74)], [(0, 1, 2)], OLD).modifiers.new('s', 'SOLIDIFY').thickness = .04
    cyl(.85, .35, h + .85, .10, .9, IRON); beam((-1.55, -d / 2 - .3, 0), (-1.55, -d / 2 - .3, 1.5), .07, WOODD); bpy.context.view_layer.update()
    for o in set(sc.collection.objects) - b4: o.matrix_world = M @ o.matrix_world
    glow(x - .82, y - .65, 1.0, 130, (1, .55, .2), .25); glow(x + .02, y - .85, 1.75, 60, (1, .6, .28), .05)
hx, hy = at(*C['hut']); hut(hx, hy)
# ---------- what lies about: never where one can walk against the rules
def fire(x, y, e=120):
    for i in range(9): a = i / 9 * math.tau; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.11, location=(x + .36 * math.cos(a), y + .36 * math.sin(a), .04)); bpy.context.object.scale = (1, .8, .7); bpy.context.object.data.materials.append(STONE)
    for i in range(5): a = i * 1.26; beam((x + .28 * math.cos(a), y + .28 * math.sin(a), .03), (x, y, .24), .07, WOODD)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.17, location=(x, y, .08)); bpy.context.object.scale = (1, 1, .4); bpy.context.object.data.materials.append(mat('ember', col=(1, .3, .05), emit=((1, .22, .03), 14))); glow(x, y, .5, e, (1, .42, .12), .16)
def edge(s, k): return s * (5.8 + .35 + k), 0
for i in range(26):   # crates, barrels, sacks beside the camp
    s = -1 if i % 2 else 1; x = s * R.uniform(6.25, 7.6); y = R.uniform(-1, 27); t = R.random()
    if t < .45: crate(x, y, 0, R.uniform(.5, .75), R.uniform(-30, 30)); (R.random() < .4) and crate(x + .05, y, .55, .45, R.uniform(-30, 30))
    elif t < .75: barrel(x, y, 0, R.uniform(.85, 1))
    else: bags([(x - .7, y), (x + .7, y + R.uniform(-.3, .3))], 2)
for (x0, y0, x1, y1), l in zip(rect, LIT):   # small things against the tents, inside their ground
    q = R.random(); X = x1 - .2 if q < .5 else x0 + .2
    if q < .7: crate(X, y0 + .02, 0, .36, R.uniform(-20, 20))
FIR = {0: [(-6.9, 12), (6.9, 20.5)], 1: [(6.8, 9), (-6.9, 19)], 2: [(-6.8, 7.5), (6.9, 17)]}[N]
for x, y in FIR: fire(x, y, 520)
for (x, y) in ((-6.0, 5), (6.05, 14.5), (-6.0, 21)): cyl(x, y, 1.1, .035, 2.2, WOODD); box(x + .16 * (1 if x < 0 else -1), y, 2.12, .4, .04, .04, WOODD); lx = x + .32 * (1 if x < 0 else -1); cyl(lx, y, 1.92, .07, .2, mat('lamp', col=(1, .7, .3), emit=((1, .55, .18), 26)), .06, n=10); cyl(lx, y, 2.05, .09, .05, IRON, .03, n=10); glow(lx, y, 1.80, 190, (1, .56, .22), .06)
# ---------- beyond: big tents and wagons. No trees: from up here their tops would cover the camp
put('town_camp_tent_a', -9.6, 7, 20); put('town_camp_tent_a', 10.0, 3, -15); put('town_camp_tent_a', 9.6, 24, 0); put('town_camp_tent_a', -10.2, 25, 40); put('town_camp_tent_b', -3 if hx > 0 else 4, 35.5, 0); put('ds_wagon', 9.2, 13.6, 8, skip=('_lod',)); put('ds_gunwagon', -9.0, 16, -6, skip=('_lod',)); put('town_field_gun', -9 if hx > 0 else 9, 31, 30)
for x, y, e in ((-9.6, 7, 60), (9.6, 24, 60), (-3 if hx > 0 else 4, 35.5, 120)): glow(x, y, 1.2, e, (1, .52, .18), .2)
# ---------- the night: a high moon from the left behind, a little sky
az, el = float(A.get('az', 318)), float(A.get('el', 47)); S = bpy.data.lights.new('moon', 'SUN'); S.energy = float(A.get('sun', 1.9)); S.angle = math.radians(1.2); S.color = (.42, .64, 1); so = bpy.data.objects.new('moon', S); sc.collection.objects.link(so)
D = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); so.rotation_euler = D.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; e = nt.nodes.new('ShaderNodeTexEnvironment'); HDR = REPO + '/lab/public/sky/env_dusk.hdr'; e.image = bpy.data.images.load(HDR); hs = nt.nodes.new('ShaderNodeMix'); hs.data_type = 'RGBA'; hs.blend_type = 'MULTIPLY'; hs.inputs[0].default_value = 1; nt.links.new(e.outputs[0], hs.inputs[6]); hs.inputs[7].default_value = (.36, .62, 1, 1); nt.links.new(hs.outputs[2], bg.inputs[0]); SKY = float(A.get('sky', .15)); bg.inputs[1].default_value = SKY
# the eye: the whole camp between the top bar and the thumb
FOV, PIT, W, HH = float(A.get('fov', 30)), math.radians(float(A.get('pit', 53))), int(A.get('w', 390)), int(A.get('h', 844)); fl = 422 / math.tan(math.radians(FOV / 2)); far_ = 700 * SY; best = None
for di in range(60, 260):
    di *= .25
    for of in range(-40, 41):
        ey, ez = far_ / 2 + of * .25 - di * math.cos(PIT), di * math.sin(PIT)
        def pr(x, y): dd = (y - ey) * math.cos(PIT) + ez * math.sin(PIT); u = (y - ey) * math.sin(PIT) - ez * math.cos(PIT); return 195 + fl * x / dd, 422 - fl * u / dd
        a, b = pr(5.8, 0), pr(5.8, far_)
        if a[0] <= 392 and a[1] <= 780 and b[1] >= 84 and (best is None or di < best[0] - .01 or di < best[0] + .01 and abs(a[1] - 776) < best[3]): best = (di, ey, ez, abs(a[1] - 776))
    if best and di > best[0]: break
eye = (0, best[1], best[2]); at_ = (0, best[1] + best[2] / math.tan(PIT), 0); print('EYE', eye, at_)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(FOV); co.location = eye; co.rotation_euler = (Vector(at_) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); cam.clip_end = 600
mk = open(HERE + '/market.py').read(); exec(mk[mk.index('r = sc.render;'):mk.index("json.dump({'sun'")])
json.dump({'sun': [D.x, D.z, -D.y], 'ex_': eye[0], 'ey': eye[2], 'ez': -eye[1], 'lx': at_[0], 'ly': at_[2], 'lz': -at_[1], 'fov': FOV, 'asp': W / HH, 'sunE': S.energy or float(A.get('sun', 1.9)), 'sunC': list(S.color), 'env': SKY, 'hdr': HDR, 'sx': SX, 'sy': SY, 'gain': 5, 'own': {'ex': 1, 'airD': .0012, 'airC': [.05, .08, .14], 'airW': [.07, .09, .14], 'lamps': [[*p, .5, 9] for p in FIR] + [[-5.7, 5, 1.8, 4], [5.7, 14.5, 1.8, 4], [-5.7, 21, 1.8, 4], [hx - .8, hy + .2, 1, 5]],
    'shade': [[(x0 + x1) / 2, -(y0 + y1) / 2, x1 - x0, y1 - y0, .5, 1.6] for x0, y0, x1, y1 in rect] + [[hx, -hy - .9, 2.7, 2.1, 1.75, .8]]}}, open(out + '.json', 'w'))
