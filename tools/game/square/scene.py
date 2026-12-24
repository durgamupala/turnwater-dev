# The square: one fixed eye, path-traced. blender-python: python3 scene.py out=x.png w=390 h=.. spp=.. state=gun,forge1,...
import bpy, sys, math, random, os
from mathutils import Vector, Matrix
A = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x); HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../../..'); U = os.environ.get('MODELS', '/tmp/sq/u') + '/'; H = REPO + '/game/public/next/home/'; P = REPO + '/game/public/tex/pbr/'
STATE = set(A.get('state', '').split(',')); R = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
LIB = {}
def glb(n):
    if n not in LIB:
        b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=U + n + '.glb'); new = [o for o in bpy.data.objects if o not in b]; bpy.context.view_layer.update()
        LIB[n] = [(o.data, o.matrix_world.copy(), o.name) for o in new if o.type == 'MESH']
        for o in new: bpy.data.objects.remove(o)
    return LIB[n]
def put(n, x, y, yaw=0, z=0, s=1, skip=()):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(s, 4); r = []
    for me, m, nm in glb(n):
        if any(k in nm for k in skip): continue
        o = bpy.data.objects.new(nm, me); o.matrix_world = M @ m; sc.collection.objects.link(o); r.append(o)
    return r
def mat(name, d=None, n=None, col=(.5, .5, .5), rough=.8, metal=0, size=2, emit=None, nk=1, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Base Color'].default_value = (*col, 1)
    if emit: b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    if d:
        g = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; nt.links.new(g.outputs['Position'], mp.inputs[0])
        def im(f, raw=False):
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True); t.projection = 'BOX'; t.projection_blend = .25; nt.links.new(mp.outputs[0], t.inputs[0])
            if raw: t.image.colorspace_settings.name = 'Non-Color'
            return t
        t = im(d); c = t.outputs[0]
        if tint: mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; nt.links.new(c, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); c = mx.outputs[2]
        ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = .35; ns.inputs['Detail'].default_value = 6; nt.links.new(g.outputs['Position'], ns.inputs[0]); mr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(ns.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = .62; mr.inputs[4].default_value = 1.12
        m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1; nt.links.new(c, m2.inputs[6]); nt.links.new(mr.outputs[0], m2.inputs[7]); nt.links.new(m2.outputs[2], b.inputs['Base Color'])
        if n: bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .03 * nk; bp.inputs['Strength'].default_value = .9; bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(im(d).outputs[0], bw.inputs[0]); nt.links.new(bw.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m
COB = mat('cob', H + 'cobble_d.webp', 1, rough=.72, size=2.7, tint=(.92, .86, .80)); MUDM = mat('mud', P + 'brown_mud_02_d.webp', 1, rough=.9, size=2.6); WOOD = mat('wood', P + 'rough_wood_d.webp', 1, rough=.85, size=1.6, nk=.4, tint=(1.1, .95, .78)); WOODD = mat('woodd', P + 'rough_wood_d.webp', 1, rough=.85, size=1.6, nk=.4, tint=(.55, .45, .36)); STONE = mat('stone', H + 'path_d.webp', 1, rough=.85, size=2.2)
IRON = mat('iron', col=(.05, .052, .056), rough=.45, metal=.7); BRASS = mat('brass', col=(.6, .4, .14), rough=.32, metal=1); SACK = mat('sack', col=(.36, .29, .19), rough=.95); CANVAS = mat('canvas', col=(.62, .54, .40), rough=.95); BLUE = mat('blue', col=(.05, .13, .36), rough=.9); RED = mat('red', col=(.38, .04, .03), rough=.9); ROPE = mat('rope', col=(.42, .32, .18), rough=.95); FIRE = mat('fire', col=(1, .4, .1), emit=((1, .36, .07), 26)); LAMP = mat('lamp', col=(1, .8, .5), emit=((1, .66, .28), 18)); LAMPP = mat('lampp', col=(.8, .78, .7), emit=((1, .66, .28), 18)); BRICK = mat('brick', H + 'brick_d.webp', 1, rough=.9, size=2.2); SLATE = mat('slate', H + 'slate_d.webp', 1, rough=.8, size=2); WHITE = mat('white', col=(.75, .72, .66), rough=.9)
def mesh(v, f, m, bev=0):
    me = bpy.data.meshes.new('m'); me.from_pydata(v, [], f); me.materials.append(m); o = bpy.data.objects.new('m', me); sc.collection.objects.link(o)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2
    return o
def box(x, y, z, w, d, h, m, yaw=0, rot=None, bev=.012):
    o = mesh([(a * w / 2, b * d / 2, c * h / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, bev); o.matrix_world = Matrix.Translation((x, y, z)) @ (rot or Matrix.Rotation(math.radians(yaw), 4, 'Z')); return o
def beam(a, b, w, m): a, b = Vector(a), Vector(b); d = b - a; return box(*((a + b) / 2), w, w, d.length, m, rot=d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
def cyl(x, y, z, r, h, m, r2=None, rot=None, n=32):
    r2 = r if r2 is None else r2; v = [(q * math.cos(i * math.tau / n), q * math.sin(i * math.tau / n), e * h / 2) for e, q in ((-1, r), (1, r2)) for i in range(n)]; o = mesh(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))], m, .01); o.matrix_world = Matrix.Translation((x, y, z)) @ (rot or Matrix()); [setattr(p, 'use_smooth', len(p.vertices) == 4) for p in o.data.polygons]; return o
def bag(x, y, z, yaw):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=(x, y, z)); o = bpy.context.object; o.scale = (.36, .21, .13); o.rotation_euler = (R.uniform(-.06, .06), R.uniform(-.06, .06), math.radians(yaw) + R.uniform(-.1, .1)); o.data.materials.append(SACK); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    for v in o.data.vertices: v.co = Vector([math.copysign(abs(c) ** .62, c) for c in v.co])
def bags(pts, rows=3):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, round(L / .62)); a = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for r in range(rows):
            for i in range(n):
                k = (i + (.5 if r % 2 else .0) + .25) / n
                if k < 1.02: bag(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, .12 + r * .21, a)
def crate(x, y, z, s, yaw): 
    box(x, y, z + s / 2, s, s * .8, s * .8, WOOD, yaw)
    for e in (-1, 1): c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); box(x + c * e * s * .42, y + q * e * s * .42, z + s / 2, .07, s * .84, s * .84, WOODD, yaw)
def barrel(x, y, z=0, s=1):
    for i, (h, r, r2) in enumerate(((.15, .27, .32), (.3, .32, .33), (.45, .33, .32), (.3, .32, .27))): pass
    cyl(x, y, z + .2 * s, .27 * s, .4 * s, WOODD, .33 * s); cyl(x, y, z + .6 * s, .33 * s, .4 * s, WOODD, .27 * s)
    for k in (.12, .4, .68): cyl(x, y, z + k * s, .335 * s if k == .4 else .31 * s, .05 * s, IRON)
def glow(x, y, z, e, c=(1, .55, .22), r=.12):
    l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = c; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); o.location = (x, y, z); sc.collection.objects.link(o)
def lamp(x, y, on=True):
    glow(x, y, 3.45, float(A.get('lamps', 60)))
    cyl(x, y, .25, .16, .5, IRON, .09); cyl(x, y, 1.9, .055, 3, IRON, .04); cyl(x, y, 3.75, .13, .42, LAMPP, .2, n=6); cyl(x, y, 4.05, .24, .2, IRON, .03, n=6); box(x, y, 3.3, .6, .05, .05, IRON)
def wheel(x, y, z, r, yaw, tilt=0):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(90 + tilt), 4, 'X'); bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.05, major_segments=40); o = bpy.context.object; o.matrix_world = M; o.data.materials.append(WOODD)
    for i in range(6): a = i * math.pi / 6; q = beam((-r * math.cos(a), -r * math.sin(a), 0), (r * math.cos(a), r * math.sin(a), 0), .045, WOODD); q.matrix_world = M @ q.matrix_world

# ---------- always there
bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.data.materials.append(MUDM); bpy.context.object.location.z = -.03
bpy.ops.mesh.primitive_grid_add(x_subdivisions=2, y_subdivisions=2, size=1); g = bpy.context.object; g.scale = (26, 60, 1); g.location = (0, 12, 0); g.data.materials.append(COB)
TX, TY = float(A.get('tx', -3.6)), float(A.get('ty', 40))
# the church tower that closes the street of the first fight stands here too, so both places are one town: CHURCH = the file from lab/gunfights/place/st.py church=<file.blend>
CK, CX, CY = float(A.get('ck', .86)), -3.7, -77.6
def church(x, y, k):
    with bpy.data.libraries.load(os.environ['CHURCH']) as (a, b): b.objects = list(a.objects)
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(k, 4) @ Matrix.Translation((-CX, -CY, 0))
    for o in b.objects: o.matrix_world = M @ o.matrix_world; sc.collection.objects.link(o)
church(TX, TY, CK)
def hurt():
    '''day 7, his guns have reached the clock tower: a corner is bitten out above the dial, a hole beside the door, soot, and the stones lie on the steps'''
    q = random.Random(5); dark = mat('broken', P + 'lichen_rock_d.webp', col=(.2, .17, .14), rough=1, size=1.6, tint=(.6, .52, .44))
    body = max((o for o in sc.objects if o.type == 'MESH' and o.name.startswith('church')), key=lambda o: len(o.data.vertices)); F = TY - 2.9 * CK; L_, R_ = TX - 2.9 * CK, TX + 2.9 * CK
    def bite(x, y, z, s, seed):
        soot.append((x, y, z, max(s)))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1, location=(x, y, z)); c = bpy.context.object; c.scale = s; n = random.Random(seed); cells = [Vector([n.uniform(-1, 1) for _ in range(3)]) for _ in range(90)]
        for v in c.data.vertices: k = min(range(90), key=lambda i: (cells[i] - v.co).length); v.co *= .74 + .4 * random.Random(seed * 99 + k).random()
        c.data.materials.append(dark); bpy.context.view_layer.update(); span = lambda o: [f([(o.matrix_world @ Vector(k))[i] for k in o.bound_box]) for f in (min, max) for i in range(3)]; a = span(c)
        for o in parts:
            b = span(o)
            if any(b[i] > a[i + 3] or b[i + 3] < a[i] for i in range(3)): continue
            m = o.modifiers.new('cut', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.material_mode = 'TRANSFER'; bpy.context.view_layer.update()
            with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier='cut')
        bpy.data.objects.remove(c)
    if body.data.users > 1: body.data = body.data.copy()
    # it is many closed blocks that touch: each is cut by itself, or the cut eats the whole tower
    with bpy.context.temp_override(object=body, active_object=body, selected_objects=[body], selected_editable_objects=[body]): bpy.ops.mesh.separate(type='LOOSE')
    parts = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('church')]; stone = body.data.materials[0]; bpy.context.view_layer.update(); soot = []
    import bmesh
    for o in parts: bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    bite(R_ + .1, F + .2, 19.2 * CK, (1.7, 1.7, 2.3), 3); bite(R_ - .5, F - .1, 10.9 * CK, (1.15, 1.2, 1.4), 8); bite(L_ + 1.1, F - .1, 8 * CK, (.7, .75, .8), 4)
    for m in {s for o in parts for s in o.data.materials if s and s.use_nodes}:   # soot round each hole, thinner upwards
        nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or not b.inputs['Base Color'].links: continue
        src = b.inputs['Base Color'].links[0].from_socket; g = nt.nodes.new('ShaderNodeNewGeometry'); ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.3; nt.links.new(g.outputs['Position'], ns.inputs['Vector'])
        for x, y, z, s in soot:
            mp = nt.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'; mp.inputs['Location'].default_value = (-x, -y, -(z + s * .5) * .62); mp.inputs['Scale'].default_value = (1, 1, .62); ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 1.6; mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = s * .7 + .5; mr.inputs['From Max'].default_value = s * 1.7 + 1; mr.inputs['To Min'].default_value = .22; mr.inputs['To Max'].default_value = 1; mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'
            nt.links.new(g.outputs['Position'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], ln.inputs[0]); nt.links.new(ns.outputs[0], ad.inputs[0]); nt.links.new(ln.outputs['Value'], ad.inputs[2]); nt.links.new(ad.outputs[0], mr.inputs['Value']); nt.links.new(src, mx.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs['Scale']); src = mx.outputs[0]
        nt.links.new(src, b.inputs['Base Color'])
    for i in range(110):   # what fell
        u = abs(q.gauss(0, 1)); x = R_ - .9 + q.gauss(0, 1.5); y = F - .7 - u * 1.5; s = q.uniform(.12, .62) * (1.25 - min(.7, u * .3)); bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, s * .38), rotation=(q.uniform(-.5, .5), q.uniform(-.5, .5), q.uniform(0, 3))); o = bpy.context.object; o.scale = (s * 1.35, s, s * .8); o.data.materials.append(dark if i % 3 else stone)
    return F, R_
HY = float(A.get('hyaw', 0))
def row(names, x, y0, face):
    for n, w in names: put('town_house_' + n, x, y0 + w / 2, face); y0 += w
row([('a', 10), ('d', 11), ('c', 8), ('f', 9)], -14.2, 1, 90); row([('c', 9), ('a', 10), ('f', 9), ('d', 11)], 14.4, 2, -90)
put('town_house_f', 5.2, 34, 0); put('town_house_d', 14.5, 41, 0); put('town_house_c', -12.6, 42, 0); put('town_house_a', 6, 50, 0); put('town_house_e', -3, 56, 0); put('town_house_d', -13, 53, 0)
for x, y in ((-3.9, -4.5), (3.9, -4.5), (-1, 20), (4.4, 21)): lamp(x, y)
def hills():   # wooded hills: noise on noise, smooth, dark with trees
    NX, NY = 220, 70; xs = np.linspace(-330, 330, NX); ys = np.linspace(75, 420, NY); X, Y = np.meshgrid(xs, ys); Z = np.zeros_like(X); q = np.random.RandomState(4)
    for i, (f, h) in enumerate(((.011, 20), (.02, 10), (.045, 4.5), (.11, 1.6), (.3, .8))):
        for _ in range(4): t = q.uniform(0, 6.28); p = q.uniform(0, 6.28); Z += h * .5 * np.sin((X * math.cos(t) + Y * math.sin(t)) * f + p)
    Z = (Z + 26) * np.clip((Y - 80) / 190, 0, 1) - 2 + (Y - 80).clip(0) * .09; v = np.c_[X.ravel(), Y.ravel(), Z.ravel()].tolist(); f = [(j * NX + i, j * NX + i + 1, (j + 1) * NX + i + 1, (j + 1) * NX + i) for j in range(NY - 1) for i in range(NX - 1)]
    o = mesh(v, f, mat('hill', P + 'forest_ground_04_d.webp', 1, rough=1, size=22, nk=30, tint=(.34, .46, .22))); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
import numpy as np
hills()
# the gun's place: a low stone step with nothing on it
GX, GY = 0, 1.2
cyl(GX, GY, .09, 2.75, .18, STONE, 2.7, n=64); cyl(GX, GY, .26, 2.35, .17, STONE, 2.3, n=64)
if 'gun' in STATE: put('town_field_gun', GX + .1, GY, float(A.get('gyaw', 302)), .35, 1.12)
def flag(x, y, z, h, m, s=1):
    cyl(x, y, z + h / 2, .035, h, WOODD); n = 14; v = []; f = []
    for i in range(n + 1):
        for j in (0, 1): k = i / n; v.append((x + k * 1.5 * s, y + .16 * math.sin(k * 7) * k, z + h - .08 - j * .95 * s - .16 * k * k))
    for i in range(n): f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    o = mesh(v, f, m); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
if 'big' in STATE: put('town_field_gun', GX + .3, GY + .2, float(A['gyaw']) if 'gyaw' in A else 296, .35, 1.75)
if STATE & {'gun', 'big'}: flag(GX - 2.0, GY + 1.0, .3, 3.6, BLUE)
if 'gun2' in STATE: put('town_field_gun', -4.4, 2.6, 318, 0, .95)
if 'gun3' in STATE: put('town_field_gun', 5.0, 2.2, 304, 0, .95)
# ---------- people: the game's own, posed (folk.py)
sys.path.insert(0, HERE); import folk, numpy as np
def dyed(kind, coat, gear=(.12, .09, .06)):
    k = f'{kind}{coat}'; m = bpy.data.materials.get(k)
    if m: return m
    m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .85; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(folk.TEX[kind], check_existing=True); h = nt.nodes.new('ShaderNodeSeparateColor'); h.mode = 'HSV'; L.new(t.outputs[0], h.inputs[0]); a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'dye'
    def M(op, *v):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate(v): (L.new(x, n.inputs[i]) if hasattr(x, 'is_output') else setattr(n.inputs[i], 'default_value', x))
        return n.outputs[0]
    def SS(v, lo, hi): n = nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; L.new(v, n.inputs[0]); n.inputs[1].default_value = lo; n.inputs[2].default_value = hi; return n.outputs[0]
    g = M('MULTIPLY', M('SUBTRACT', 1, SS(h.outputs[2], .20, .28) if kind[0] != 's' else SS(h.outputs[1], .36, .50)), a.outputs['Fac']); sc_ = nt.nodes.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; sc_.inputs[0].default_value = coat; L.new(M('DIVIDE', h.outputs[2], .127), sc_.inputs['Scale']); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(g, mx.inputs[0]); br = nt.nodes.new('ShaderNodeVectorMath'); br.operation = 'SCALE'; br.inputs['Scale'].default_value = 1.35; L.new(t.outputs[0], br.inputs[0]); L.new(br.outputs[0], mx.inputs[6]); L.new(sc_.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], b.inputs['Base Color']); return m
def man(kind, x, y, yaw, clip, t, coat, z=0, s=1, o=None, kit=None):
    v, f, u, sl = folk.body(kind, clip, t, kit); me = bpy.data.meshes.new('man'); me.from_pydata(v.tolist(), [], f[:, ::1].tolist()); uv = me.uv_layers.new(); idx = f.reshape(-1); c = u[idx].astype(np.float32); c[:, 1] = 1 - c[:, 1]; uv.data.foreach_set('uv', c.reshape(-1)); at = me.attributes.new('dye', 'FLOAT', 'POINT'); at.data.foreach_set('value', (((sl < 10.5) | (sl == 14) | (sl == 16)).astype(np.float32))); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.materials.append(dyed(kind, coat))
    if o is None: o = bpy.data.objects.new('man', me); sc.collection.objects.link(o)
    else: old = o.data; o.data = me; bpy.data.meshes.remove(old)
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(s, 4); return o
BLU = (.022, .042, .10)
if 'folk' in STATE:
    man('sol_a', -2.35, .95, 20, 'Ready', 1, BLU, .33); man('sol_b', 2.1, .1, -25, 'Ready', 2.2, BLU, .33); man('sol_c', 3.0, -1.6, -140, 'Stand', 1, BLU); man('w_young', 2.2, -2.3, 30, 'Stand', 2, (.30, .10, .07)); man('m_heavy', -3.2, -2.0, 60, 'Stand', 3, (.16, .11, .06)); man('w_old', -2.5, -1.5, -60, 'Stand', 1, (.09, .12, .16)); man('m_young', -1.2, 13, 170, 'Walk', .8, (.14, .10, .05)); man('w_young', -3.0, 24, 10, 'Walk', 1.6, (.10, .15, .20))
# neighbours who came home from The Street, one more each time
HOME = [('m_heavy', -3.4, 5.4, 25, 'Stand', 1.4, (.62, .56, .46)), ('w_young', 1.6, 5.6, -20, 'Wave', .7, (.10, .20, .34)), ('w_old', .1, 6.6, 8, 'Stand', 2.4, (.30, .08, .06)), ('m_young', -1.7, 7.2, 15, 'Stand', .4, (.12, .22, .12))]
for i, q in enumerate(HOME):
    if f'home{i + 1}' in STATE: man(*q)
# ---------- Bram's stall, once his bakery stands again
BX, BY = float(A.get('bx', -1.15)), float(A.get('by', 10.2))
if 'stall' in STATE:
    q = 1.1; RED = mat('red', col=(.45, .05, .03), rough=.9); CRM = mat('crm', col=(.78, .68, .50), rough=.9); GRN = mat('grn', col=(.02, .09, .06), rough=.5); CR = [mat(f'cr{i}', col=c, rough=.6) for i, c in enumerate(((.55, .26, .07), (.68, .36, .12)))]
    for a in (-1.45, 1.45):
        for b in (-.6, .7): beam((BX + a * q, BY + b * q, 0), (BX + a * q, BY + b * q, 2.35 * q), .1, WOODD)
    box(BX, BY - .45 * q, .47 * q, 2.9 * q, .7 * q, .94 * q, GRN); box(BX, BY - .5 * q, .97 * q, 3.1 * q, .95 * q, .08, WOOD)
    for i in range(20): bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, location=(BX + (-1.3 + (i % 10) * .29) * q, BY + (-.72 + (i // 10) * .36) * q, 1.08 * q + (i // 10) * .1)); o = bpy.context.object; o.scale = (.17, .13, .11); o.data.materials.append(CR[i % 2]); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    n = 10; w_ = 3.5 * q / n
    for i in range(n): a = BX - 1.75 * q + i * w_; mesh([(a, BY + .85 * q, 2.95 * q), (a + w_, BY + .85 * q, 2.95 * q), (a + w_, BY - 1.15 * q, 2.3 * q), (a, BY - 1.15 * q, 2.3 * q), (a + w_, BY - 1.16 * q, 2.08 * q), (a, BY - 1.16 * q, 2.08 * q)], [(0, 1, 2, 3), (3, 2, 4, 5)], CRM if i % 2 else RED).modifiers.new('s', 'SOLIDIFY').thickness = .02
    glow(BX, BY - .3, 2.1 * q, 60); man('m_heavy', BX + .35, BY + .25, 0, 'Stand', 1.4, (.86, .82, .74)); man('w_old', BX - .7, BY - 1.9, 165, 'Stand', 1.0, (.30, .08, .06))
# ---------- the three sites
SITE = {'tower': (-4.7, 9.2), 'kitchen': (4.7, 8.6), 'forge': (3.9, 18.2)}
def ground(x, y, w, d):
    o = mesh([(x + w / 2 * a + R.uniform(-.2, .2), y + d / 2 * b + R.uniform(-.2, .2), .012) for a, b in ((-1, -1), (0, -1.06), (1, -1), (1.05, 0), (1, 1), (0, 1.05), (-1, 1), (-1.05, 0))], [tuple(range(8))], MUDM)
def empty(x, y, w, d):
    ground(x, y, w, d); c = [(x + a * w / 2 * .86, y + b * d / 2 * .86) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for p in c: beam((*p, 0), (p[0] + R.uniform(-.05, .05), p[1], .95), .08, WOOD)
    for p, q in zip(c, c[1:] + c[:1]): beam((*p, .72), (*q, .72), .025, ROPE)
def building(x, y, w, d, h):
    ground(x, y, w, d); xs = [x - w * .42, x, x + w * .42]; ys = [y - d * .4, y + d * .4]
    for a in xs:
        for b in ys: beam((a, b, 0), (a, b, h + R.uniform(.2, .8)), .11, WOOD)
    for lv in (h * .36, h * .72, h):
        for b in ys: beam((xs[0] - .4, b, lv), (xs[-1] + .4, b, lv), .08, WOOD)
        for a in xs: beam((a, ys[0] - .3, lv), (a, ys[1] + .3, lv), .08, WOOD)
    for i in range(5): box(x - w * .3 + i * .0, ys[0] - .1 + i * .26, h * .36 + .07, w * .95, .23, .045, WOOD, R.uniform(-1.5, 1.5))
    for i in range(4): box(x + w * .1, ys[0] + i * .26, h * .72 + .07, w * .6, .23, .045, WOOD, R.uniform(-1.5, 1.5))
    beam((xs[0], ys[0], 0), (xs[1], ys[0], h * .72), .07, WOOD); beam((xs[2], ys[0], h * .36), (xs[1], ys[0], h), .07, WOOD)
    for e in (-.22, .22): beam((x + w * .3 + e, y - d * .75, 0), (x + w * .3 + e, ys[0], h * .74), .06, WOODD)
    for i in range(9): k = (i + .7) / 10; beam((x + w * .3 - .22, y - d * .75 + (d * .35) * k, h * .74 * k), (x + w * .3 + .22, y - d * .75 + (d * .35) * k, h * .74 * k), .04, WOODD)
    n = 12; v = []; f = []   # a sheet over the work
    for i in range(n + 1):
        for j in range(n + 1): u, q = i / n, j / n; v.append((x - w * .46 + u * w * .92, y - d * .43 - .10 - .07 * math.sin(u * 17) * (1 - q) , h * .98 - q * h * .5 - .14 * math.sin(u * math.pi) * (1 - q)))
    for i in range(n):
        for j in range(n): a = i * (n + 1) + j; f.append((a, a + 1, a + n + 2, a + n + 1))
    o = mesh(v, f, CANVAS); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    for i in range(6): box(x - w * .28 + R.uniform(-.1, .1), y - d * .62 + (i % 3) * .2, .08 + (i // 3) * .13, 1.9, .17, .11, WOOD, R.uniform(-4, 4))
def scaffold(x, y, w, d, h):
    xs = [x - w / 2, x - w / 6, x + w / 6, x + w / 2]; Y = (y - d / 2, y - d / 2 - .8)
    for a in xs:
        for b in Y: beam((a, b, 0), (a, b, h + R.uniform(.3, .9)), .12, WOOD)
    for lv in (h * .36, h * .7, h):
        for b in Y: beam((xs[0] - .4, b, lv), (xs[-1] + .4, b, lv), .09, WOOD)
        for i in range(3): box(x, Y[1] + .14 + i * .26, lv + .07, w + .5, .24, .05, WOOD, R.uniform(-1, 1))
    beam((xs[0], Y[1], 0), (xs[1], Y[1], h * .7), .07, WOOD); beam((xs[3], Y[1], 0), (xs[2], Y[1], h * .7), .07, WOOD)
    for i in range(6): box(x + R.uniform(-.1, .1), y - d / 2 - 1.5 + (i % 3) * .2, .08 + (i // 3) * .13, 1.9, .17, .11, WOOD, R.uniform(-4, 4))
for k, (x, y) in SITE.items():
    w, d, h = {'tower': (3.6, 3.6, 4.6), 'kitchen': (4.6, 4.2, 3.1), 'forge': (5.0, 4.4, 3.8)}[k]; lv = next((i for i in (3, 2, 1) if STATE & {f'{k}{i}', f'{k}{i}up'}), 0)
    if STATE & {k + '1up', k + '2up'}: scaffold(*{'tower': (x, y - .2, 3.4, 4.2, 5.2), 'kitchen': (x + .1, y - .6, 5.0, 4.6, 3.4), 'forge': (x + .3, y - .9, 5.4, 4.4, 5.2)}[k])
    if k + 'job' in STATE: building(x, y, w, d, h); continue
    if not lv: 'bare' in STATE or empty(x, y, w, d); continue
    ground(x, y, w, d)
    if k == 'tower':
        T = 4.6 + lv * 1.1; r = 1.25
        for a in (-1, 1):
            for b in (-1, 1): beam((x + a * r * 1.3, y + b * r * 1.3, 0), (x + a * r * .92, y + b * r * .92, T + 1.9), .2, WOODD)
        for z0, z1 in ((.3, T * .5), (T * .5, T)):
            for a, b, c, d2 in ((-1, -1, 1, -1), (1, -1, 1, 1), (-1, 1, -1, -1), (-1, 1, 1, 1)):
                q = lambda s, t, z: (x + s * r * (1.3 - .38 * z / (T + 1.9)), y + t * r * (1.3 - .38 * z / (T + 1.9)), z); beam(q(a, b, z0), q(c, d2, z1), .09, WOOD); beam(q(c, d2, z0), q(a, b, z1), .09, WOOD); beam(q(a, b, z1), q(c, d2, z1), .13, WOODD)
        for i in range(13): box(x - 1.62 + i * .27, y, T + .05, .25, 3.3, .07, WOOD)
        for a, b, c, d2 in ((-1, -1, 1, -1), (1, -1, 1, 1), (-1, 1, -1, -1)):
            for i in range(3): beam((x + a * 1.6, y + b * 1.6, T + .28 + i * .3), (x + c * 1.6, y + d2 * 1.6, T + .28 + i * .3), .16 if i < 2 else .1, WOOD)
        for s in (-1, 1): mesh([(x - 2, y + s * 2, T + 2.0), (x + 2, y + s * 2, T + 2.0), (x + 2, y, T + 3.2), (x - 2, y, T + 3.2)], [(0, 1, 2, 3)], SLATE).modifiers.new('s', 'SOLIDIFY').thickness = .08
        for e in (-.24, .24): beam((x + e, y - 2.6, 0), (x + e, y - 1.5, T + .9), .06, WOODD)
        for i in range(16): q = (i + .5) / 16; beam((x - .24, y - 2.6 + 1.1 * q, (T + .9) * q), (x + .24, y - 2.6 + 1.1 * q, (T + .9) * q), .04, WOODD)
        cyl(x + .7, y - 1.75, T + 1.65, .09, .26, LAMP, .13); glow(x, y, T + 1.6, 40); flag(x - 1.2, y, T + 2.5, 2.6, BLUE, .8); bags([(x - 1.9, y - 2.2), (x - .5, y - 2.2)], 3); crate(x + 1.6, y - 2.1, 0, .6, 12)
        cyl(x + .3, y - 1.75, T + .95, .05, 1.0, IRON, rot=Matrix.Rotation(1.45, 4, 'X')); cyl(x + .3, y - 1.2, T + .92, .1, .5, IRON, rot=Matrix.Rotation(1.45, 4, 'X'))
        if lv > 1: bags([(x + 1.0, y - 3.6), (x + 2.9, y - 3.6)], 3); bags([(x + 2.9, y - 3.6), (x + 3.2, y - 2.2)], 3); put('town_field_gun', x + 2.0, y - 2.1, 0, 0, .8)
        if lv > 2: cyl(x - .9, y - 1.4, T + 1.45, .36, .4, IRON, .42, rot=Matrix.Rotation(1.35, 4, 'X')); cyl(x - .9, y - 1.62, T + 1.5, .33, .06, LAMP, rot=Matrix.Rotation(1.35, 4, 'X')); flag(x + 1.4, y, T + 2.5, 2.4, BLUE, .8)
    elif k == 'kitchen':
        if lv > 1: put('town_camp_tent_a', x - 3.3, y + 1.6, -15, 0, .95)
        if lv > 2: box(x + 1.0, y - 3.6, .74, 2.6, .8, .06, WOOD, 5); [box(x + 1.0 + a, y - 3.6, .36, .08, .7, .72, WOODD, 5) for a in (-1.1, 1.1)]; [cyl(x - .1 + i * .32, y - 3.65 + (i % 2) * .22, .85, .12, .14, BRASS if i % 3 else WHITE, .14, n=14) for i in range(8)]; box(x + 1.0, y - 4.3, .42, 2.4, .3, .05, WOOD, 5); [beam((x + .1 + i * .5, y - 1.62, 2.1 + .1 * (i % 2)), (x + .6 + i * .5, y - 1.62, 2.1 + .1 * ((i + 1) % 2)), .03, ROPE) for i in range(4)]; [cyl(x + .1 + i * .5, y - 1.66, 1.98, .06, .16, LAMP, .08, n=6) for i in range(5)]
        put('town_camp_tent_b', x + .1, y + .5, float(A.get('kyaw', 0)), 0, .82); put('town_camp_kit', x - .9, y - 2.3, 20, 0, 1.0)
        cyl(x - .9, y - 2.3, .14, .22, .1, FIRE); glow(x - .9, y - 2.5, .5, 90, (1, .42, .12)); glow(x, y + .3, 1.7, 45); box(x + 1.1, y - 2.2, .74, 1.9, .7, .06, WOOD, -6)
        for a in (-.8, .8): box(x + 1.1 + a, y - 2.2, .36, .07, .6, .72, WOODD, -6)
        for i in range(6): cyl(x + .4 + i * .27, y - 2.25 + (i % 2) * .16, .83, .075, .09, WHITE, .1, n=16)
        cyl(x + 1.75, y - 2.1, .93, .17, .3, IRON); barrel(x + 2.2, y - 1.5); barrel(x + 2.35, y - 2.2, 0, .85); crate(x - 2.1, y - 1.7, 0, .6, 25)
    else:
        put('town_house_e', x + .6, y + 1.2, float(A.get('fyaw', 0)), 0, .8); 
        cyl(x - 1.9, y + 1.5, 3.1, .62, 6.2, BRICK, .42); cyl(x - 1.9, y + 1.5, 6.25, .5, .22, BRICK); X, Y = x - 1.6, y - 1.6
        for a in (-1.2, 1.2): beam((X + a, Y - .9, 0), (X + a, Y - .9, 2.3), .14, WOODD)
        mesh([(X - 1.5, Y - 1.15, 2.25), (X + 1.5, Y - 1.15, 2.25), (X + 1.5, Y + 1.5, 3.1), (X - 1.5, Y + 1.5, 3.1)], [(0, 1, 2, 3)], SLATE).modifiers.new('s', 'SOLIDIFY').thickness = .07
        box(X, Y + .6, .45, 1.2, .9, .9, BRICK); box(X, Y + .55, .95, .9, .6, .12, FIRE); glow(X, Y + .1, 1.4, 160, (1, .38, .1)); box(X + .9, Y - .7, .55, .5, .2, .16, IRON); box(X + .9, Y - .7, .24, .3, .3, .48, WOODD); wheel(x + 1.4, y - 1.5, .62, .6, 12, -14); wheel(x + 2.0, y - 1.35, .62, .6, -8, -16); barrel(x + 2.7, y - 1.2)
        if lv > 1: put('town_house_e', x - 3.5, y + 2.6, 0, 0, .6); cyl(x - 5.0, y + 2.4, 3.4, .5, 6.8, BRICK, .36); cyl(x - 5.0, y + 2.4, 6.85, .42, .2, BRICK); cyl(x + 3.0, y + .6, 2.9, .5, 5.8, BRICK, .36); cyl(x + 3.0, y + .6, 5.85, .42, .2, BRICK); [crate(x + 2.9 + (i % 2) * .7, y - 2.1 + (i // 2) * .7, 0, .62, 8 * i) for i in range(3)]
        if lv > 2: put('town_field_gun', x - 3.5, y - 2.4, 20, 0, .95); flag(x + .6, y + .4, 6.4, 3, BLUE, .9); flag(x - 3.5, y + 2.2, 4.2, 2.8, BLUE, .8)
        cyl(x + .5, y - 2.2, .28, .1, 2.2, BRASS, .15, rot=Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Rotation(.2, 4, 'X'))
# ---------- light: the sun low behind the right-hand roofs, the sky for the rest
el, az = float(A.get('el', 30)), float(A.get('az', 62)); S = bpy.data.lights.new('sun', 'SUN'); S.energy = float(A.get('sun', 6.5)); S.angle = math.radians(1.2); S.color = (1, .70, .42); so = bpy.data.objects.new('sun', S); sc.collection.objects.link(so)
D = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); so.rotation_euler = D.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(REPO + '/lab/public/sky/' + A.get('env', 'env_late_afternoon.hdr')); nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(A.get('sky', 1.0))
# warm haze that thickens with distance is added after, from the depth
if 'hurt' in STATE: hurt()
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; W, HH = int(A.get('w', 390)), int(A.get('h', 624)); cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(float(A.get('fov', 54))); eye = Vector([float(v) for v in A.get('eye', '0,-24,16').split(',')]); at = Vector([float(v) for v in A.get('at', '0,8,1.5').split(',')]); co.location = eye; co.rotation_euler = (at - eye).to_track_quat('-Z', 'Y').to_euler()
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, HH; r.resolution_percentage = 100; c = sc.cycles; c.samples = int(A.get('spp', 24)); c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.max_bounces = 5; c.seed = 1; r.threads_mode = 'FIXED'; r.threads = 4
if 'crop' in A: x0, x1, y0, y1 = [float(v) for v in A['crop'].split(',')]; r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, y0, y1
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(A.get('ev', 0)); bpy.context.view_layer.use_pass_z = True
import OpenEXR
def shoot(out):
    f = r.image_settings; f.media_type = 'MULTI_LAYER_IMAGE'; f.file_format = 'OPEN_EXR_MULTILAYER'; f.color_depth = '32'; r.filepath = out + '.exr'; bpy.ops.render.render(write_still=True); f.media_type = 'IMAGE'; f.file_format = 'PNG'; f.color_mode = 'RGB'; f.color_depth = '8'; bpy.data.images['Render Result'].save_render(out + '.png')
    z = next(c.pixels for p in OpenEXR.File(out + '.exr').parts for n, c in p.channels.items() if 'Depth' in n); np.save(out + '.npy', np.minimum(z, 1e4).astype(np.float32)); os.remove(out + '.exr')
def anchors(f):
    from bpy_extras.object_utils import world_to_camera_view as wv; import json; bpy.context.view_layer.update(); pr = lambda x, y, z: (lambda c: [round(c.x, 4), round(1 - c.y, 4)])(wv(sc, co, Vector((x, y, z)))); K = SITE
    json.dump({'at': {'tower': pr(K['tower'][0], K['tower'][1], 8.9), 'kitchen': pr(K['kitchen'][0], K['kitchen'][1], 4.2), 'forge': pr(K['forge'][0], K['forge'][1], 7.2), 'gun': pr(GX, GY, 1.4), **{f'home{i + 1}': pr(q[1], q[2], 2.1) for i, q in enumerate(HOME)}, 'stall': pr(BX, BY, 3.9), 'fire': pr(K['kitchen'][0] - .9, K['kitchen'][1] - 2.3, .4), 'smoke': pr(K['forge'][0] - 1.9, K['forge'][1] + 1.5, 6.5), 'muzzle': pr(-1.3, -.6, 1.5), 'clock': (lambda a, b: [*a, round((a[1] - b[1]) * HH / W, 4)])(pr(TX, TY - 2.9 * CK, 15.5 * CK), pr(TX, TY - 2.9 * CK, 17.94 * CK))}, 'site': {k: pr(x, y - 1, 0) for k, (x, y) in K.items()}}, open(f, 'w'))
if 'anchors' in A: anchors(A['anchors']); print('DONE'); sys.exit()
LIGHT = {'eve': (float(A.get('eaz', 232)), float(A.get('eel', 24)), 8.5, 60, 'env_late_afternoon.hdr'), 'dawn': (200, 30, 4.5, 0, 'env_sunrise.hdr'), 'dusk': (float(A.get('daz', 300)), float(A.get('del', 7)), float(A.get('dsun', 1.6)), 60, 'env_dusk.hdr')}
if 'lights' in A:
    for l in A['lights'].split(','):
        az, el, e_, lm, hd = LIGHT[l]; S.energy = e_; LAMPP.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 18 if lm else 0; el = math.radians(el); az = math.radians(az); so.rotation_euler = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler(); e.image = bpy.data.images.load(REPO + '/lab/public/sky/' + hd, check_existing=True)
        for o in sc.objects:
            if o.type == 'LIGHT' and o.data.type == 'POINT' and 3.4 < o.location.z < 3.5: o.data.energy = lm
        shoot(A['out'] + '_' + l)
elif __name__ == '__main__': shoot(A.get('out', '/tmp/sq/t')); print('DONE')
