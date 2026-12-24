"""What is behind the door the old man leaves open (day 7): your own valley on another morning, with a different town in it. MODELS=.. python landdoor.py out=/tmp/d w= h= spp="""
import os, sys, math, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SQ = os.path.abspath(HERE + '/../../../tools/game/square'); src = open(SQ + '/scene.py').read(); __file__ = SQ + '/scene.py'
exec(src[:src.index('# ---------- always there')]); R = random.Random(21)
GRASS = mat('grass', P + 'forest_ground_04_d.webp', 1, rough=1, size=9, nk=2, tint=(.62, .95, .42)); bpy.ops.mesh.primitive_plane_add(size=900); bpy.context.object.data.materials.append(GRASS)
exec(src[src.index('def hills()'):src.index("# the gun's place")]); bpy.data.materials['hill'].node_tree
bpy.context.view_layer.update(); hl = sc.collection.objects[-1]; hl.location = (0, 60, 0)
put('town_clock_tower', 9, 78, 0, 0, 1.25); K = 'abcdef'; n = 0
for ring_, rad in enumerate((17, 29, 42, 56)):
    m_ = (7, 11, 15, 18)[ring_]
    for i in range(m_):
        a = math.tau * i / m_ + ring_ * .3 + R.uniform(-.08, .08); x, y = 6 + rad * 1.15 * math.cos(a), 80 + rad * .8 * math.sin(a)
        if y < 40 and abs(x - 2) < 6: continue
        put('town_house_' + K[(n * 5 + ring_) % 6], x, y, math.degrees(a) + 90 + R.uniform(-9, 9)); n += 1
pts = [(-6, 6), (-3, 22), (3, 36), (1, 50), (6, 66)]; [mesh([(x0 - 2.4, y0, .05), (x0 + 2.4, y0, .05), (x1 + 2.2, y1, .05), (x1 - 2.2, y1, .05)], [(0, 1, 2, 3)], MUDM) for (x0, y0), (x1, y1) in zip(pts, pts[1:])]
for _ in range(110): x, y = R.uniform(-90, 90), R.uniform(16, 150); (abs(x - 6) > 72 or y > 132) and True and put(R.choice(('oak_tree', 'birch_tree')), x, y, R.uniform(0, 360), 0, R.uniform(.8, 1.3))
put('town_field_gun', -6.2, 19, 200, 0, 1.6); GOLD_ = mat('flag', col=(.05, .30, .20), rough=.9)
def flag(x, y, z, h, m):
    cyl(x, y, z + h / 2, .09, h, WOODD); N_ = 14; v, f = [], []
    for i in range(N_ + 1):
        for j in (0, 1): k = i / N_; v.append((x + k * 4, y + .3 * math.sin(k * 7) * k, z + h - .1 - j * 2.4 - .3 * k * k))
    for i in range(N_): f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    mesh(v, f, m)
flag(-10, 22, 0, 9, GOLD_); flag(12, 34, 0, 8, GOLD_); flag(-24, 60, 6, 9, GOLD_)
az, el = 238, 24; S = bpy.data.lights.new('sun', 'SUN'); S.energy = 13; S.angle = .02; S.color = (1, .82, .58); so = bpy.data.objects.new('sun', S); sc.collection.objects.link(so); D = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); so.rotation_euler = D.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); HDR = REPO + '/lab/public/sky/env_sunrise.hdr'; e.image = bpy.data.images.load(HDR); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(float(A.get('turn', 100))); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); SKY = 1.6; nt.nodes['Background'].inputs[1].default_value = SKY
FOV = 40; eye = [-7, -30, 33]; at = [4.5, 70, 6]; cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; W, HH = int(A.get('w', 300)), int(A.get('h', 450)); cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(FOV); co.location = eye; co.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
m_ = open(REPO + '/lab/warmap/place/market.py').read(); exec(m_[m_.index('r = sc.render;'):])
from PIL import Image
f = 1 - np.exp(-np.clip(np.minimum(z, 500) - 110, 0, None) / 1100); c = col * (1 - f[..., None]) + np.array([1.7, 1.25, .85]) * f[..., None]; g_ = c.mean(-1, keepdims=True); c = np.clip(g_ + (c - g_) * 1.35, 0, None); c = .62 * (c / .62) ** 1.25 * 1.25; Image.fromarray((np.sqrt(np.clip(c / 4, 0, 1)) * 255 + .5).astype('u1')).save(out + '.webp', quality=88, method=6); Image.fromarray((np.clip(c * 1.2 / (1 + c * 1.1), 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(out + '.jpg')
