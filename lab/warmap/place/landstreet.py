"""The street up to the clock tower, seen from the tower's foot, late in the day: where the land-ship comes (day 7, src/war/ship). Same kit as the square (tools/game/square/scene.py).
   MODELS=<unpacked town models> python landstreet.py out=/tmp/s [w= h= spp= share=1] -> out.npz + out.json, packed by market_pack.py. The eye is 3 m up; the game looks level and shifts the picture, so any part of this picture lies right.
   You push your gun up the street between the parts of the fight, so the same street is painted from four stands: p=0, 14, 28, 40 metres up it. The gun itself goes with you: gun=1 paints it alone, see-through (land_gun)."""
import os, sys, math, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SQ = os.path.abspath(HERE + '/../../../tools/game/square'); src = open(SQ + '/scene.py').read(); __file__ = SQ + '/scene.py'
exec(src[:src.index('# ---------- always there')]); R = random.Random(5)
bpy.ops.mesh.primitive_plane_add(size=600); bpy.context.object.data.materials.append(MUDM); bpy.context.object.location.z = -.03
bpy.ops.mesh.primitive_grid_add(x_subdivisions=2, y_subdivisions=2, size=1); g = bpy.context.object; g.scale = (44, 200, 1); g.location = (0, 80, 0); g.data.materials.append(COB)
X = float(A.get('half', 9.7))
def row(names, x, y0, face):
    for n, w in names: put('town_house_' + n, x + R.uniform(-.4, .4), y0 + w / 2, face); y0 += w
row([('d', 11), ('f', 9), ('a', 10), ('c', 8.6), ('d', 11), ('f', 9), ('a', 10), ('c', 9), ('d', 11)], -X - 4.4, 9, 90); row([('c', 8.6), ('a', 10), ('d', 11), ('f', 9), ('c', 8.6), ('a', 10), ('d', 11), ('f', 9), ('a', 10)], X + 4.4, 12, -90)
for i, (n, x, y) in enumerate((('e', -9, 108), ('a', 4, 112), ('c', 15, 106), ('d', -21, 112), ('f', 27, 110))): put('town_house_' + n, x, y, 0)
exec(src[src.index('def hills()'):src.index("# the gun's place")])
STEEL_ = mat('st', col=(.18, .17, .16), rough=.4, metal=.8)
# his way in: broken houses, stones he has pushed aside, the ruts of iron feet
def rubble(x, y, n, s):
    for _ in range(n): a = R.uniform(0, math.tau); q = abs(R.gauss(0, s)); k = R.uniform(.12, .6); box(x + q * math.cos(a), y + q * math.sin(a), k * .3 + max(0, s * .45 - q * .4), k * 1.3, k, k * .8, R.choice((STONE, STONE, WOODD, SLATE)), R.uniform(0, 180), Matrix.Rotation(R.uniform(0, 3), 4, (R.random() + .1, R.random(), R.random())), .02)
rubble(-9.4, 41, 260, 2.1); rubble(9.6, 56, 240, 2.2); rubble(-9.4, 74, 170, 2.0); rubble(8.8, 27, 90, 1.2)
for _ in range(260): k = R.uniform(.05, .22); box(R.uniform(-9.5, 9.5), R.uniform(10, 90), k * .3, k * 1.4, k, k * .7, STONE, R.uniform(0, 180), None, .01)
for i in range(9):
    for s in (-1, 1): y = 62 + i * 5.2 + (2.6 if s > 0 else 0); box(s * 5.6, y, .004, 3.3, 3.9, .02, MUDM, R.uniform(-4, 4))
# your side: sandbags, crates, the gun pointing up the street, your people's things
bags([(-5.4, 9.2), (-1.5, 10.1)], 5); bags([(1.5, 10.1), (5.6, 9.2)], 5); bags([(-7.6, 11.6), (-5.4, 11.0)], 4); bags([(5.7, 11.0), (8.0, 11.8)], 4)
P = float(A.get('p', 0)); GUN = put('town_field_gun', 0, 8.9 + P, float(A.get('gyaw', 180)), 0, 1.05); crate(-4.2, 7.7, 0, .8, 14); crate(-4.0, 7.7, .64, .55, -10); barrel(4.2, 7.9); barrel(4.9, 8.4, 0, .9); crate(3.2, 7.4, 0, .6, 30)
for x, y in ((-9.6, 17), (9.7, 33), (-9.7, 50), (9.7, 70)): lamp(x, y, False)
for x, y, a in ((-7.4, 24, 20), (7.8, 41, -35), (-6.9, 60, 70)):   # things people left when they ran
    crate(x, y, 0, .8, a); barrel(x + 1.2, y + .7); beam((x - 1, y - .5, .1), (x + 1.6, y - 1.0, .12), .16, WOODD)
# what you get behind on the way: carts pushed over, a wall blown open, stones. The middle stays free for the gun
def cart(x, y, a, t):   # a hay cart on its side
    M = Matrix.Translation((x, y, .78)) @ Matrix.Rotation(math.radians(a), 4, 'Z') @ Matrix.Rotation(math.radians(t), 4, 'Y'); was = set(sc.collection.objects)
    for i in range(6): box(-.62 + i * .25, 0, 0, .23, 2.9, .05, R.choice((WOOD, WOODD)))
    for s in (-1, 1):
        for k in (.16, .42, .66): box(s * .78, 0, k, .05, 3.0, .15, WOOD, 0)
        for y_ in (-1.4, -.5, .5, 1.4): box(s * .83, y_, .32, .07, .09, .85, WOODD)
        bpy.ops.mesh.primitive_torus_add(major_radius=.62, minor_radius=.05, major_segments=40, location=(s * 1.02, .1, -.22), rotation=(0, math.pi / 2, 0)); bpy.context.object.data.materials.append(WOODD)
        for q in range(6): c_, s_ = math.cos(q * math.pi / 6), math.sin(q * math.pi / 6); beam((s * 1.02, .1 - .6 * c_, -.22 - .6 * s_), (s * 1.02, .1 + .6 * c_, -.22 + .6 * s_), .05, WOODD)
        beam((s * .4, 1.4, -.05), (s * .34, 3.3, .05), .09, WOODD)
    beam((-1.05, .1, -.22), (1.05, .1, -.22), .09, WOODD); bpy.context.view_layer.update()
    for o in set(sc.collection.objects) - was: o.matrix_world = M @ o.matrix_world
def set1(q): cart(-4.7, q + 10.9, 70, 86); bags([(1.9, q + 10.4), (5.2, q + 9.9)], 4); barrel(5.9, q + 10.2); barrel(6.6, q + 10, 0, .9); crate(6.2, q + 11.2, 0, .8, 20); crate(-7.2, q + 9.8, 0, .8, 12); barrel(-2.5, q + 10, 0, .85)
def set2(q): cart(5.6, q + 11.4, 118, -82); rubble(-4.6, q + 10.6, 130, 1.2); beam((-6.4, q + 9.6, .2), (-2.6, q + 11, 1.5), .22, WOODD); beam((-5.6, q + 11.4, .1), (-4.0, q + 9.8, 1.9), .18, WOODD); barrel(-2.2, q + 9.8, 0, .9); crate(3.0, q + 9.7, 0, .75, 25)
def set3(q): rubble(4.9, q + 11, 120, 1.1); rubble(-5.2, q + 10.6, 110, 1.1); bags([(-4.4, q + 9.6), (-1.9, q + 10.2)], 3); beam((3.2, q + 10.2, .1), (6.6, q + 11.6, 1.7), .22, WOODD); crate(2.6, q + 9.8, 0, .7, -20)
set1(14); set2(28); set3(40)
# what you pass close by on the way, so that the street goes past you: lamp posts, things his soldiers hide behind
for x, y in ((-4.9, 14.5), (5.0, 19.5), (-4.9, 30.0), (4.9, 34.0), (-4.9, 45.0)): lamp(x, y, False)
for x, y, a in ((3.0, 15.6, 20), (-3.2, 19.0, -15), (3.1, 30.4, 35), (-3.0, 34.6, 10), (3.1, 45.4, -25)): crate(x, y, 0, .95, a); crate(x + .15, y + .1, .76, .6, a + 25); barrel(x + (1.0 if x > 0 else -1.0), y + .3)
put('ds_wagon' if A.get('wagon') else 'town_gun_limber', 8.2, 20.5, 64, 0, 1.1)
az, el = float(A.get('az', 232)), float(A.get('el', 24)); S = bpy.data.lights.new('sun', 'SUN'); S.energy = float(A.get('sun', 9.0)); S.angle = math.radians(1.2); S.color = (1, .69, .42); so = bpy.data.objects.new('sun', S); sc.collection.objects.link(so)
D = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); so.rotation_euler = D.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; e = nt.nodes.new('ShaderNodeTexEnvironment'); HDR = REPO + '/lab/public/sky/' + A.get('env', 'env_dusk.hdr'); e.image = bpy.data.images.load(HDR); SKY = float(A.get('sky', .42)); bg.inputs[1].default_value = SKY
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(float(A.get('turn', 0))); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], bg.inputs[0])
FOV = float(A.get('fov', 60)); eye = [0, P, 3]; at = [0, P + 10, 3 + 10 * math.tan(math.radians(float(A.get('up', 9))))]; cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; W, HH = int(A.get('w', 440)), int(A.get('h', 640)); cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(FOV); co.location = eye; co.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
BLOCK = []
if A.get('block'):   # what they threw across the street: you blast it open with your own gun (land_block, see-through)
    was = set(sc.collection.objects); y = P + 11; cart(-.9, y, 78, 84); crate(1.6, y - .4, 0, 1.0, 12); crate(1.75, y - .3, .8, .7, 40); crate(2.6, y, 0, .85, -20); barrel(-2.6, y - .3, 0, 1.05); barrel(-3.2, y + .1); bags([(-3.4, y - .9), (.4, y - 1.0)], 3); bags([(.9, y - 1.1), (3.4, y - .9)], 2)
    beam((-2.6, y + .3, .1), (1.4, y - .3, 1.9), .2, WOODD); beam((3.3, y + .2, .1), (.6, y - .1, 1.75), .18, WOODD); beam((-.2, y - .6, .1), (.5, y + .4, 2.3), .16, WOOD); beam((-3.6, y, .3), (-1.6, y - .2, 1.5), .16, WOODD); bpy.context.view_layer.update(); BLOCK = list(set(sc.collection.objects) - was); [setattr(o, "hide_render", True) for o in GUN]
for o in GUN: o.visible_camera = False   # its shade lies in the street, the gun is a picture of its own
if A.get('gun') or BLOCK:   # the same light on the gun alone: 3 m wide, 2.6 m high, seen from the eye; or on the barricade
    for o in sc.objects: o.visible_camera = o in (BLOCK or GUN)
    BOX = (-4.1, 4.1, -.1, 2.7) if BLOCK else (-1.6, 1.6, -.1, 2.6); px = float(A.get('px', 260)); wx, wz = BOX[1] - BOX[0], BOX[3] - BOX[2]; D0 = 10.4 if BLOCK else 8.9; co.location = (0, P, 3); co.rotation_euler = (math.pi / 2, 0, 0); cam.sensor_fit = 'HORIZONTAL'; cam.angle_x = 2 * math.atan(wx / 2 / D0); cam.shift_y = ((BOX[2] + BOX[3]) / 2 - 3) / wx; W, HH = round(wx * px), round(wz * px); s_ = open(REPO + '/lab/warmap/place/landship.py').read(); r = sc.render; exec(s_[s_.index("r.engine = 'CYCLES'"):].replace('round(wx * px), round(wz * px)', 'W, HH')); sys.exit()
m_ = open(REPO + '/lab/warmap/place/market.py').read(); exec(m_[m_.index('r = sc.render;'):].replace("'ez': -eye[1], 'lx': at[0], 'ly': at[2], 'lz': -at[1]", "'ez': 0, 'p': P, 'lx': 0, 'ly': at[2], 'lz': -10"))
