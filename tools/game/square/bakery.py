# Bram's plot, four in the morning: python3 bakery.py out=/tmp/x state=0..5,full [w= h= spp=]. State n = the pieces that are back; 5 = the bakery stands again, with Bram at his door; full = the bakery as only you remember it; shelf = inside it, close to his shelves, nobody there (film=<folder> draws Bram alone, walking in and reaching for the flour); room = the same with its front open, so the oven, its door and the table are seen where they will stand
import sys, math, os, numpy as np
import scene as s; from scene import *
for o in list(sc.objects): bpy.data.objects.remove(o)
R = s.R; A = s.A; R.seed(3); rng = np.random.RandomState(5); ST = A.get('state', '0'); SH = ST == 'shelf'; ROOM = ST == 'room' or SH; MEM = ST in ('full', 'room', 'shelf'); N = 5 if MEM else int(ST); FULL = N == 5
WARM = (1, .56, .22); CRUST = [mat(f'crust{i}', col=c, rough=.6) for i, c in enumerate(((.46, .20, .055), (.56, .28, .09), (.36, .14, .035)))]
RED = mat('red', col=(.42, .045, .03), rough=.9); CREAM = mat('cream', col=(.72, .62, .44), rough=.9); GREEN = mat('green', col=(.022, .075, .055), rough=.5); GOLD = mat('gold', col=(.75, .48, .13), rough=.35, metal=.8); GLOWY = mat('glowy', col=(1, .7, .4), emit=((1, .55, .2), 2.2)); EMB = mat('emb', col=(1, .3, .05), emit=((1, .30, .05), 9)); CLAY = mat('clay', col=(.30, .13, .07), rough=.55); FLOUR = mat('flour', col=(.8, .76, .68), rough=1)
# the ground: cobbles up to the plot, then wild grass
def plane(x0, x1, y0, y1, z, m): return mesh([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], m)
plane(-60, 60, -40, 90, -.03, MUDM); plane(-40, 40, -30, .0, 0, COB); [box(x * .62 + .3, .05, .02, .58, .22, .2, STONE, R.uniform(-2, 2)) for x in range(-34, 34)]
def grass(n, x0, x1, y0, y1, hole=None):
    x = rng.uniform(x0, x1, n); y = y0 + (y1 - y0) * rng.uniform(0, 1, n) ** 1.5; k = np.sin(x * 1.7 + 1) * np.cos(y * 1.3) * .5 + np.sin(x * .6 - y * .9) * .5; keep = rng.uniform(0, 1, n) < .75 + .4 * k
    if hole is not None: keep &= ~hole(x, y)
    x, y, k = x[keep], y[keep], k[keep]; n = len(x); h = (.20 + .16 * k + rng.uniform(0, .16, n)).clip(.06); a = rng.uniform(0, 6.28, n); b = rng.uniform(.1, .6, n) * h; w = rng.uniform(.006, .013, n) * 1.5; c, d = np.cos(a), np.sin(a); e = rng.uniform(0, 6.28, n); lx, ly = np.cos(e) * b, np.sin(e) * b
    v = np.stack([np.c_[x - c * w, y - d * w, 0 * x], np.c_[x + c * w, y + d * w, 0 * x], np.c_[x + lx * .4 + c * w * .7, y + ly * .4 + d * w * .7, h * .6], np.c_[x + lx * .4 - c * w * .7, y + ly * .4 - d * w * .7, h * .6], np.c_[x + lx, y + ly, h]], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 5
    me = bpy.data.meshes.new('g'); me.from_pydata(v.tolist(), [], (i + [0, 1, 2, 3]).tolist() + (i + [3, 2, 4]).tolist()); me.materials.append(GRASS); o = bpy.data.objects.new('g', me); sc.collection.objects.link(o)
GRASS = mat('grass', col=(.075, .125, .03), rough=.7); GRASS.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .0
HX = .2; HY0 = 3.6   # the house front stands here
grass(130000, -4.4, 4.6, .15, 12, (lambda x, y: (abs(x - HX) < 3.4) & (y > HY0 - 1.5)) if FULL else (lambda x, y: ((x - 1.2) ** 2 / 2.2 + (y - 3.4) ** 2 < 1.1) if N else x > 99)); grass(60000, -14, 14, 12, 34)
# neighbours to both sides, and the wooded hills behind
put('town_house_c', -9.0, 3.2, 0); put('town_house_a', 9.6, 3.6, 0); put('town_house_d', -13, 30, 20); put('town_house_f', 12, 33, -10); s.hills()
[beam((x, 13, 0), (x + R.uniform(-.05, .05), 13, 1.1), .09, WOOD) for x in np.arange(-4.5, 5, 1.1)]; [beam((-4.6, 13, z), (4.8, 13, z + .03), .07, WOOD) for z in (.45, .9)]
def loaf(x, y, z, q=1, yaw=0, long=False):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=(x, y, z)); o = bpy.context.object; o.scale = (.21 * q, .085 * q, .07 * q) if long else (.15 * q, .135 * q, .10 * q); o.rotation_euler = (0, 0, yaw); o.data.materials.append(R.choice(CRUST)); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
def oven(x, y, lit, door):   # a bread oven of brick: a low table, a dome, a mouth, a short chimney
    box(x, y, .42, 1.9, 1.7, .84, BRICK, bev=.03); box(x, y - .06, .88, 2.05, 1.85, .09, STONE); bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=(x, y + .05, .92)); o = bpy.context.object; o.scale = (.88, .8, .86); o.data.materials.append(BRICK); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    box(x, y - .78, 1.16, .84, .34, .56, BRICK, bev=.04); box(x, y - .93, 1.13, .52, .1, .38, mat('soot', col=(.012, .01, .009), rough=1)); cyl(x, y + .25, 1.95, .17, .8, BRICK, .15); cyl(x, y + .25, 2.36, .21, .09, STONE)
    if lit: box(x, y - .965, 1.0, .44, .06, .10, EMB); glow(x, y - 1.15, 1.12, 42, (1, .40, .10), .1)
    if door: box(x - .42, y - 1.16, 1.14, .05, .46, .42, IRON, 14); cyl(x - .50, y - 1.24, 1.16, .03, .12, BRASS, rot=Matrix.Rotation(1.57, 4, 'Y'))
def table(x, y, yaw=0, full=True):
    box(x, y, .86, 1.7, .62, .07, WOOD, yaw); [box(x + a, y + b, .42, .09, .09, .84, WOODD, yaw) for a in (-.72, .72) for b in (-.22, .22)]
    if full: [loaf(x - .6 + i * .3, y + (.1 if i % 2 else -.1), .97, 1, R.uniform(-.5, .5), i % 3 == 1) for i in range(5)]
def sign(x, y, z, w=1.0):   # a hanging board with a loaf on it
    beam((x, y + .9, z + .55), (x, y - .15, z + .55), .06, IRON); [beam((x, y + b, z + .55), (x, y + b, z + .3), .02, IRON) for b in (.05, .6)]; o = box(x, y + .32, z - .02, .06, .8, .62, GREEN)
def words(t, x, y, z, size, m, rot=(1.5708, 0, 0)):
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.font = bpy.data.fonts.load('/tmp/sq/bc800.ttf', check_existing=True); c.size = size; c.extrude = .012; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.materials.append(m); c.space_character = 1.08; o = bpy.data.objects.new('t', c); o.location = (x, y, z); o.rotation_euler = rot; sc.collection.objects.link(o)
def sack(x, y, k=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=(x, y, .36 * k)); o = bpy.context.object; o.scale = (.27 * k, .24 * k, .40 * k); o.data.materials.append(SACK)
    for v in o.data.vertices: v.co = Vector([math.copysign(abs(c) ** .7, c) for c in v.co])
    [setattr(p, 'use_smooth', True) for p in o.data.polygons]; cyl(x, y, .76 * k, .07 * k, .12 * k, SACK, .12 * k)
def post(x, y, board=True):   # the shop's sign on two posts, while there is no shop
    [beam((x + a, y, 0), (x + a, y, 2.35), .1, WOODD) for a in (-1.25, 1.25)]; box(x, y - .06, 2.05, 2.9, .07, .56, GREEN, bev=.02); words("BRAM'S BREAD", x, y - .11, 2.05, .40, GOLD)
def house():
    put('town_house_e', HX, HY0 + 5.2, 0); y = HY0 - .2 + float(A.get('hy', 0))
    x0, x1 = HX - .75, HX + 2.75; yb = y + .75   # the shop window: a deep, lit box of bread
    plane(x0, x1, y - .0, yb, .62, WOODD); mesh([(x0, yb, .6), (x1, yb, .6), (x1, yb, 2.5), (x0, yb, 2.5)], [(0, 1, 2, 3)], mat('back', P_ + 'rough_wood_d.webp', 1, rough=.8, size=1.2, tint=(1.0, .72, .45)))
    box((x0 + x1) / 2, y + .37, .31, x1 - x0 + .1, .8, .62, GREEN, bev=.02); box((x0 + x1) / 2, y + .37, 2.55, x1 - x0 + .1, .8, .1, GREEN); [box(x, y + .37, 1.55, .09, .8, 2.0, GREEN) for x in (x0, x1)]; [box(x0 + (x1 - x0) * k, y, 1.55, .055, .06, 1.9, GREEN) for k in (0, .333, .667, 1)]; box((x0 + x1) / 2, y, 2.14, x1 - x0, .05, .05, GREEN); box((x0 + x1) / 2, y - .02, .64, x1 - x0 + .16, .2, .06, CREAM)
    for r, z in enumerate((.78, 1.28, 1.78)):
        yy = y + (.18 if r == 0 else .5); box((x0 + x1) / 2, yy + (.1 if r == 0 else 0), z - .09, x1 - x0 - .1, .42, .035, WOOD)
        i = x0 + .24
        while i < x1 - .2: q = R.random(); loaf(i, yy + R.uniform(-.04, .04), z + .02, 1.05, R.uniform(-.35, .35) if q < .5 else 1.2, q < .5); i += .36 if q < .5 else .29
    for k in (.2, .5, .8): glow(x0 + (x1 - x0) * k, y + .2, 2.38, 20, WARM, .06)
    n = 14; W_ = (x1 - x0 + .5) / n   # the awning, red and cream
    for i in range(n): a = x0 - .25 + i * W_; o = mesh([(a, y + .1, 3.12), (a + W_, y + .1, 3.12), (a + W_, y - 1.15, 2.62), (a, y - 1.15, 2.62), (a + W_, y - 1.17, 2.42), (a + W_ / 2, y - 1.17, 2.36), (a, y - 1.17, 2.42)], [(0, 1, 2, 3), (3, 2, 4, 5, 6)], CREAM if i % 2 else RED); o.modifiers.new('s', 'SOLIDIFY').thickness = .015
    box(HX + .4, y + .02, 3.42, 5.2, .1, .56, GREEN, bev=.02); words("BRAM'S BREAD", HX + .4, y - .05, 3.42, .46, GOLD)
    for a, z in ((-1.5, 5.6), (1.5, 5.6)): glow(HX + a, HY0 + 2.6, z, 260, WARM, .3)
    glow(HX - 1.9, y - .35, 2.55, 26, WARM, .08); cyl(HX - 1.9, y - .2, 2.55, .09, .26, LAMP, .12, n=8); cyl(HX - 1.9, y - .2, 2.72, .14, .1, IRON, .03, n=8)
    table(HX - .3 + 2.6, y - 1.0, 4); sack(HX - 3.0, y - .35); sack(HX - 2.75, y - .75, .85); [loaf(HX + 2.1 + .13 * i, y - 1.05, 1.08, .9, 1.2, True) for i in range(5)]
P_ = s.P
# ---------- the pieces, one more each time
JX = -1.5
def jar(x, y, z, k): return [cyl(x, y, z + .15, .135, .30, (CREAM, FLOUR, CLAY, CREAM)[k], n=28), cyl(x, y, z + .325, .145, .05, (WOODD, IRON, WOODD, SACK)[k], .12, n=28)]
def room():   # the oven, its door and the table exactly where the plot will have them, inside a lit room with the house behind and above
    put('town_house_e', HX, HY0 + 6.9, 0); y = 2.7; yb = 6.0; x0, x1 = HX - 3.3, HX + 3.3; pl = lambda k: mat(f'pl{k}', P_ + 'rough_wood_d.webp', 1, rough=.8, size=1.5, tint=k)
    mesh([(x0, yb, 0), (x1, yb, 0), (x1, yb, 3.1), (x0, yb, 3.1)], [(0, 1, 2, 3)], pl((1.0, .74, .50))); [mesh([(x, y, 0), (x, yb, 0), (x, yb, 3.1), (x, y, 3.1)], [(0, 1, 2, 3)], pl((.9, .66, .45))) for x in (x0, x1)]; plane(x0, x1, y, yb, 3.1, pl((.8, .6, .42))); plane(x0, x1, y - .1, yb, .03, pl((.75, .58, .44)))
    [box(x, y, 1.55, .2, .2, 3.1, GREEN) for x in (x0, x1)]; box(HX, y - .05, 3.36, 7.0, .14, .60, GREEN, bev=.02); words("BRAM'S BREAD", HX + .4, y - .15, 3.36, .48, GOLD)
    if SH:   # ten jars and not one name on them; the one he reaches for is drawn with him
        for r_, z in enumerate((1.30, 1.95)): box(HX - 1.2, yb - .22, z, 2.7, .38, .05, WOOD); [jar(JX + (i - 1) * .5, yb - .25, z + .025, (r_ * 5 + i) % 4) for i in range(5) if (r_, i) != (0, 1)]
    for z in (() if SH else (1.55, 2.15)): box(HX - 1.2, yb - .2, z, 2.6, .34, .05, WOOD); [cyl(HX - 2.3 + i * .32, yb - .2, z + .15, .085 + .02 * (i % 2), .24, (FLOUR, CREAM, IRON)[i % 3], n=16) for i in range(8)]
    oven(1.25, 3.9, True, True); table(-1.55, 3.3, -8, True); sack(-2.7, 3.6); sack(-2.55, 3.15, .85); [glow(x, 4.4, 2.75, 70, WARM, .12) for x in (-2, .1, 2.2)]; glow(0, 3.0, 2.7, 40, WARM, .12)
    for a in (-1.5, 1.5): glow(HX + a, HY0 + 4.4, 5.6, 260, WARM, .3)
if ROOM: room()
elif FULL: house()
else:
    if N >= 1: oven(1.25, 3.9, N >= 2, N >= 2); 
    if N >= 3: table(-1.55, 3.3, -8, True); sack(-2.7, 3.6); sack(-2.55, 3.15, .85)
    if N >= 4: post(-.1, 5.1); beam((-1.35, 5.1, 2.3), (1.15, 5.1, 2.3), .02, ROPE)
    for a, b in ((-2.9, 1.7), (3.1, 1.75), (3.0, 7.2), (-2.9, 7.0)): beam((a, b, 0), (a + .03, b, .5), .06, WOOD)   # four pegs: he measured it once and cannot say why
def nocase(o, keep=None):   # the townsman's suitcase is a loose part of his body: take it from his hand
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); seen = set(); bad = []
    for v in b.verts:
        if v in seen: continue
        st, part = [v], []; seen.add(v)
        while st:
            q = st.pop(); part.append(q)
            for e in q.link_edges:
                w_ = e.other_vert(q)
                if w_ not in seen: seen.add(w_); st.append(w_)
        if max(q.co.z for q in part) < .86 and max(q.co.x for q in part) < -.2: bad += part
    if keep is not None: keep += [tuple(round(c, 4) for c in q.co) for q in bad]
    bmesh.ops.delete(b, geom=bad, context='VERTS'); b.to_mesh(o.data); b.free()
# Bram: a gravedigger with a lantern, or a baker at his door
if SH: pass
elif FULL and not MEM: nocase(man('m_heavy', HX - 1.75, HY0 - 1.25, 12, 'Stand', 1.4, (.78, .74, .66)))
else:   # in the memory the same man, on the same spot, is a baker
    bx, by = -1.15, -1.5; nocase(man('m_heavy', bx, by, float(A.get('byaw', 28)), 'Stand', 1.4, (.10, .10, .11) if not MEM else (.78, .74, .66)))
if not FULL:
     hx, hy = [(Matrix.Rotation(math.radians(28), 4, 'Z') @ Vector((-.30, -.15, 0)))[i] + (bx, by)[i] for i in (0, 1)]; beam((hx, hy, 0), (hx, hy, 1.14), .045, WOOD); box(hx, hy - .01, .17, .23, .03, .33, IRON, 20); box(hx, hy, 1.15, .2, .04, .04, WOODD, 20)
if 1: cyl(-.35, -.75, .05, .1, .06, IRON); cyl(-.35, -.75, .17, .07, .2, LAMP, .075, n=10); cyl(-.35, -.75, .31, .11, .08, IRON, .03, n=10); glow(-.35, -.98, .24, 16, WARM, .06)
# ---------- light: before the sun, blue, with the first pink behind the hills
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = float(A.get('sun', 1.1)); sun.angle = .15; sun.color = (1, .62, .50); so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = Vector((-.75, .5, .33)).to_track_quat('Z', 'Y').to_euler()
nt = sc.world.node_tree; [setattr(n, 'image', bpy.data.images.load(s.REPO + '/lab/public/sky/' + A.get('env', 'env_misty.hdr'))) for n in nt.nodes if n.type == 'TEX_ENVIRONMENT']; bg = nt.nodes['Background']; src = bg.inputs['Color'].links[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (.36, .55, 1.0, 1); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bg.inputs['Color']); bg.inputs['Strength'].default_value = float(A.get('sky', .5))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(float(A.get('fov', 58))); eye = Vector((float(A.get('ex', .0)), float(A.get('ey', -9.6)), 2.3)); at = Vector((float(A.get('ax', .1)), 6, float(A.get('az', 2.6)))); co.location = eye; co.rotation_euler = (at - eye).to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.exposure = float(A.get('ev', 1.0)); sc.cycles.max_bounces = 5
if 'info' in A:
    bpy.context.view_layer.update(); print({n: [[round(min((o.matrix_world @ Vector(c))[i] for o in put(n, 0, 0) for c in o.bound_box), 2), round(max((o.matrix_world @ Vector(c))[i] for o in put(n, 0, 0) for c in o.bound_box), 2)] for i in range(3)] for n in ('town_house_e', 'town_house_c', 'town_house_a')})
elif 'spots' in A:   # where the ten jars stand on the picture, lower shelf first
    import json; from bpy_extras.object_utils import world_to_camera_view as wv; bpy.context.view_layer.update(); json.dump([[round(c.x, 4), round(1 - c.y, 4)] for z in (1.30, 1.95) for i in range(5) for c in [wv(sc, co, Vector((JX + (i - 1) * .5, 5.75, z + .18)))]], open(A['spots'], 'w'))
elif 'film' in A:   # Bram alone: everything else only hides what is behind it. (seconds, x, y): in through the shop, then his hand goes up by itself
    import json, folk; from bpy_extras.object_utils import world_to_camera_view as wv
    r = sc.render; r.film_transparent = True; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; os.makedirs(A['film'], exist_ok=True)
    for o in sc.objects: o.is_holdout = o.type != 'LIGHT'
    FPS, N = 8, 100; WAY = [(0, -.45, -.4), (2.2, -.22, 2.4), (4.2, -.3, 4.5), (5, -.99, 5.36), (99, -.99, 5.36)]; v0 = folk.body('m_heavy', 'Wave', .62)[0]; ix = int(np.argmin(v0[:, 1])); case = []; o = man('m_heavy', 0, 0, 0, 'Stand', 1.4, (.10, .10, .11)); nocase(o, case); case = set(case); gone = [k for k, q in enumerate(folk.body('m_heavy', 'Stand', 1.4)[0]) if tuple(round(float(c), 4) for c in q) in case]; print('case', len(gone)); ss = lambda k: (lambda k: k * k * (3 - 2 * k))(min(1, max(0, k))); foot = 0; last = None; meta = []; REACH, TAKE, TURN = 7.2, 8.6, 9.2; J = jar(0, 0, 0, 1); pick = [int(k) for k in A['only'].split(',')] if 'only' in A else range(N)
    for i in range(N):
        t = i / FPS; j = max(k for k in range(len(WAY)) if WAY[k][0] <= t); a, b = WAY[j], WAY[min(j + 1, len(WAY) - 1)]; k = (t - a[0]) / max(1e-6, b[0] - a[0]); x, y = a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k
        if last: foot += math.hypot(x - last[0], y - last[1])
        last = (x, y); yw = [math.degrees(math.atan2(WAY[q + 1][1] - WAY[q][1], -(WAY[q + 1][2] - WAY[q][2]))) % 360 for q in range(3)] + [215]; yaw = yw[min(j, 3)]
        if 0 < j < 4: yaw = yw[j - 1] + (yw[j] - yw[j - 1]) * ss((t - a[0]) / .45)
        if j < 3: clip, ct = 'Walk', (foot / 1.16) % 1 * 2.83
        elif t < REACH: clip, ct = 'Stand', t
        elif t < TAKE: clip, ct = 'Wave', .62 * ss((t - REACH) / .8)
        else: clip, ct = 'Wave', .62 * (1 - ss((t - TAKE) / .9)); yaw = 215 + 48 * ss((t - TURN) / 1.0)
        if i not in pick: continue
        o = man('m_heavy', x, y, yaw, clip, ct, (.10, .10, .11), o=o); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[q] for q in gone], context='VERTS'); bm.to_mesh(o.data); bm.free(); F_ = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'); h = F_ @ Vector(folk.body('m_heavy', 'Wave', ct)[0][ix].tolist()); p = Vector((JX, 5.75, 1.325)); q = h + (F_.to_3x3() @ Vector((-.06, -.10, 0))) + Vector((0, 0, -.17)); w = ss((t - TAKE) / .25) if t > TAKE else 0; p = p.lerp(q, w)
        J[0].location = p + Vector((0, 0, .15)); J[1].location = p + Vector((0, 0, .325)); bpy.context.view_layer.update(); print(i, 'hand', [round(c, 2) for c in h])
        pts = [wv(sc, co, z.matrix_world @ Vector(c)) for z in [o, *J] for c in z.bound_box]; x0, x1, y0, y1 = [min(max(v, 0), 1) for v in (min(p.x for p in pts) - .006, max(p.x for p in pts) + .006, min(p.y for p in pts) - .004, max(p.y for p in pts) + .004)]
        r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, y0, y1; r.filepath = f"{A['film']}/{i:03d}.png"; bpy.ops.render.render(write_still=True); meta.append([i, round(x0, 4), round(1 - y1, 4), round(x1 - x0, 4), round(y1 - y0, 4)])
    if 'only' not in A: json.dump({'fps': FPS, 'n': N, 'f': meta}, open(A['film'] + '/meta.json', 'w'))
    print('DONE')
else: s.shoot(A['out']); print('DONE')
