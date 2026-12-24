"""The hut nobody may go into (day 6): the wall of drawings, a child's bed, one small glove, the note. Kit from tools/game/square/scene.py.
   MODELS=<unpacked town models> python hut.py out=<file.webp> [w= h= spp=]    The page's finds (game/src/war/camp_hut.ts) are shares of this picture."""
import os, sys, math, random, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); SQ = os.path.abspath(HERE + '/../../../tools/game/square'); src = open(SQ + '/scene.py').read(); __file__ = SQ + '/scene.py'
exec(src[:src.index('# ---------- always there')])
HERE = REPO + '/lab/warmap/place'; R = random.Random(7); T = '/tmp/hut_tex'; os.makedirs(T, exist_ok=True); W, HH = int(A.get('w', 1048)), int(A.get('h', 1688))
# ---------- what somebody drew: pencil, pressed hard, on old paper
def paper(w, h, i):
    r = np.random.default_rng(i); a = np.ones((h, w, 3)) * np.array([(228, 214, 182), (219, 203, 168), (234, 222, 196)][i % 3]); n = np.asarray(Image.fromarray((r.random((h // 24 + 1, w // 24 + 1)) * 255).astype('u1')).resize((w, h), Image.BICUBIC)).astype(float) / 255; a *= (.90 + .12 * n)[..., None]; a += r.normal(0, 3.5, (h, w, 1)); e = np.minimum.reduce([np.arange(w)[None].repeat(h, 0), np.arange(w)[::-1][None].repeat(h, 0), np.arange(h)[:, None].repeat(w, 1), np.arange(h)[::-1][:, None].repeat(w, 1)]); a *= (1 - .22 * np.exp(-e / 14))[..., None]; return Image.fromarray(np.clip(a, 0, 255).astype('u1'))
def stroke(d, pts, col=(52, 47, 44), w=4, wob=2.2, over=2):
    """a hand draws it: two passes that do not quite meet"""
    for _ in range(over):
        q = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 16)); q += [(x0 + (x1 - x0) * k / n + R.uniform(-wob, wob), y0 + (y1 - y0) * k / n + R.uniform(-wob, wob)) for k in range(n + 1)]
        for a, b in zip(q, q[1:]): d.line([a, b], fill=tuple(int(c * R.uniform(.8, 1.25)) for c in col), width=max(1, int(w * R.uniform(.6, 1.25))))
def house(i, kind, crossed):
    w, h = (420, 480) if i % 4 else (480, 400); im = paper(w, h, i); d = ImageDraw.Draw(im); cx, g = w / 2, h * .80
    def rect(x0, y0, x1, y1, **k): stroke(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], **k)
    def shade(x0, y0, x1, y1, s=11):
        x = x0 - (y1 - y0) * .5
        while x < x1: a, b = max(x0, x), min(x1, x + (y1 - y0) * .5); (b > a) and stroke(d, [(a, y1 - (a - x) * 2), (b, y1 - (b - x) * 2)], (110, 100, 92), 2, 1, 1); x += s
    if kind == 'tower':
        rect(cx - 45, h * .30, cx + 45, g); stroke(d, [(cx - 58, h * .30), (cx, h * .10), (cx + 58, h * .30)]); c = [(cx + 27 * math.cos(a / 12 * math.tau), h * .41 + 27 * math.sin(a / 12 * math.tau)) for a in range(13)]; stroke(d, c); stroke(d, [(cx, h * .41), (cx, h * .41 - 19)]); stroke(d, [(cx, h * .41), (cx + 13, h * .41 + 6)]); shade(cx + 12, h * .52, cx + 45, g); rect(cx - 14, g - 60, cx + 14, g)
        stroke(d, [(cx + 128 * math.cos(a / 26 * math.tau + .3), h * .46 + 190 * math.sin(a / 26 * math.tau + .3)) for a in range(29)], (168, 26, 20), 9, 3, 2)
    else:
        b, t = R.uniform(.27, .34) * w, h * R.uniform(.40, .47); rect(cx - b, t, cx + b, g); stroke(d, [(cx - b - 20, t + 4), (cx - b * R.uniform(-.1, .2), h * .18), (cx + b + 20, t + 4)]); rect(cx - 22, g - 84, cx + 22, g); rect(cx - b + 18, t + 26, cx - b + 66, t + 74); rect(cx + b - 66, t + 26, cx + b - 18, t + 74); stroke(d, [(cx - b + 42, t + 26), (cx - b + 42, t + 74)], w=2); stroke(d, [(cx + b - 42, t + 26), (cx + b - 42, t + 74)], w=2); x = cx + b * .45; rect(x, h * .20, x + 26, h * .31); shade(cx - b, t + 90, cx - 30, g)
        if kind == 'bread': rect(cx - b - 10, t + 84, cx + b + 10, t + 104); [stroke(d, [(cx + b * k - 14, g + 16), (cx + b * k, g + 6), (cx + b * k + 14, g + 16)], w=3) for k in (-.6, 0, .6)]
        if kind == 'smoke': stroke(d, [(x + 13, h * .19), (x + 28, h * .13), (x + 8, h * .09), (x + 30, h * .04)], (110, 100, 92), 3)
        if kind == 'tree': stroke(d, [(w * .1, g), (w * .1, g - 90)]); stroke(d, [(w * .1 + 32 * math.cos(a), g - 118 + 38 * math.sin(a)) for a in [k / 9 * math.tau for k in range(10)]], (80, 88, 60), 3)
    stroke(d, [(14, g), (w - 14, g + 3)], (90, 80, 72), 3)
    if crossed: stroke(d, [(w * .13, h * .13), (w * .88, h * .86)], (172, 24, 18), 13, 3, 2); stroke(d, [(w * .87, h * .12), (w * .12, h * .88)], (172, 24, 18), 13, 3, 2)
    im = im.filter(ImageFilter.GaussianBlur(.7)); p = f'{T}/d{i}.png'; im.save(p); return p, w / h
def note():
    w, h = 460, 420; im = paper(w, h, 5); f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf', 62)
    for i, s in enumerate(('The voice', 'comes in through', 'their clock tower.', 'Tomorrow.')):
        L = Image.new('L', (w, 110), 0); tw = sum(f.getlength(q) * .93 for q in s); x = (w - tw) / 2 + R.uniform(-8, 8)
        for q in s:   # by hand: no two letters alike
            g = Image.new('L', (110, 110), 0); ImageDraw.Draw(g).text((55, 55), q, fill=int(R.uniform(200, 255)), font=f.font_variant(size=int(62 * R.uniform(.92, 1.08))), anchor='mm', stroke_width=R.choice((0, 0, 1))); g = g.rotate(R.uniform(-7, 5), Image.BICUBIC); a_ = f.getlength(q) * .93; L.paste(255, (int(x + a_ / 2 - 55), int(R.uniform(-3, 3))), g); x += a_
        L = L.rotate(R.uniform(.2, 2.0), Image.BICUBIC); im.paste((40, 28, 36), (0, 26 + i * 84), L)
    d = ImageDraw.Draw(im); stroke(d, [(w * .30, 388), (w * .72, 384)], (44, 32, 40), 4, 1.5, 1); im.save(T + '/note.png'); return T + '/note.png', w / h
def pic(path):
    m = bpy.data.materials.new('p'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path); nt.links.new(t.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .92; return m
def pin(path, asp, x, z, h, rot):
    """a sheet on the wall, curling off it at the bottom, with a pin"""
    w = h * asp; n = 10; v, f, uv = [], [], []; cu = R.uniform(.012, .05); sk = R.uniform(-1, 1)
    for j in range(n + 1):
        for i in range(n + 1): a, b = i / n - .5, j / n; px, pz = a * w, (.5 - b) * h; c, s = math.cos(rot), math.sin(rot); v.append((x + px * c - pz * s, -.036 - cu * b ** 3 * (1 + sk * a * 1.6) - .004 * math.sin(a * 9 + sk * 5) * b, z + px * s + pz * c)); uv.append((i / n, 1 - j / n))
    for j in range(n):
        for i in range(n): k = j * (n + 1) + i; f.append((k, k + n + 1, k + n + 2, k + 1))
    o = mesh(v, f, pic(path)); u = o.data.uv_layers.new() if not o.data.uv_layers else o.data.uv_layers[0]
    for l in o.data.loops: u.data[l.index].uv = uv[l.vertex_index]
    for q in o.data.polygons: q.use_smooth = True
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.009, location=(x + math.sin(rot) * h * -.44, -.047, z + math.cos(rot) * h * .455)); bpy.context.object.data.materials.append(IRON)
# ---------- the room: old boards, one small window with the moon in it
OLD = mat('old', P + 'rough_wood_d.webp', 1, rough=.88, size=1.0, nk=.9, tint=(.46, .36, .27)); DARK = mat('dark', P + 'rough_wood_d.webp', 1, rough=.85, size=.9, nk=.9, tint=(.30, .22, .16)); BED = mat('bed', P + 'rough_wood_d.webp', 1, rough=.7, size=.6, nk=.6, tint=(.52, .34, .21))
for i in range(17): w = .185; x = (i - 8) * w; box(x, .02 + R.uniform(-.006, .006), 1.5, w - .007, .04, 3.4, OLD, 0, None, .006)
box(0, -.03, 2.80, 3.4, .10, .12, DARK); box(0, -.02, .06, 3.4, .03, .12, DARK)
for j in range(12): box(0, -.10 - j * .20, -.02, 3.6, .193, .04, DARK, 0, None, .005)
# ---------- the drawings
KIND = ['smoke', '', 'tree', 'bread', '', 'tower', 'smoke', 'tree', '', '', 'smoke']; CROSS = {2, 3, 7, 9}
SPOT = [(-.55, 2.44), (-.13, 2.48), (.31, 2.43), (-.60, 2.06), (-.16, 2.09), (.28, 2.05), (-.53, 1.68), (-.11, 1.71), (.33, 1.66), (-.56, 1.31), (-.13, 1.33)]   # all inside the narrowest phone; the note is the twelfth
for i, (x, z) in enumerate(SPOT): p, a = house(i, KIND[i], i in CROSS); pin(p, a, x + R.uniform(-.02, .02), z + R.uniform(-.02, .02), .36 if a < 1 else .31, R.uniform(-.09, .09))
p, a = note(); pin(p, a, .36, 1.27, .33, .05)
# ---------- the bed: made, and dusty
bx0, bx1, by0, by1, bz = -.70, .70, -.80, -.12, .46
for x, h in ((bx0, 1.02), (bx1, .80)):
    for y in (by0, by1): box(x, y, h / 2, .062, .062, h, BED, 0, None, .012); bpy.ops.mesh.primitive_uv_sphere_add(radius=.042, location=(x, y, h + .025)); bpy.context.object.data.materials.append(BED)
    for k in range(3): box(x, (by0 + by1) / 2, h * .62 + k * .13 - .06, .03, by1 - by0, .09, BED, 0, None, .008)
for y in (by0, by1): box((bx0 + bx1) / 2, y, .34, bx1 - bx0, .035, .15, BED, 0, None, .008)
def soft(name, col, scale=60, k=.4):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; p = nt.nodes['Principled BSDF']; p.inputs['Roughness'].default_value = 1; g = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.2; n.inputs['Detail'].default_value = 6; L.new(g.outputs['Object'], n.inputs[0]); c = nt.nodes.new('ShaderNodeValToRGB'); c.color_ramp.elements[0].position = .3; c.color_ramp.elements[1].position = .75; c.color_ramp.elements[0].color = (*[v * .78 for v in col], 1); dust = [v * .85 + .05 for v in col]; c.color_ramp.elements[1].color = (*dust, 1); L.new(n.outputs[0], c.inputs[0]); L.new(c.outputs[0], p.inputs['Base Color'])
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = scale; w.inputs['Distortion'].default_value = 1.2; L.new(g.outputs['Object'], w.inputs[0]); b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = k; b.inputs['Distance'].default_value = .004; L.new(w.outputs[0], b.inputs['Height']); L.new(b.outputs[0], p.inputs['Normal']); return m
LINEN = soft('linen', (.52, .48, .40)); WOOL = soft('wool', (.12, .19, .27), 46, .8); FOLD = soft('fold', (.42, .40, .34)); RED = soft('red', (.55, .022, .015), 90, 1.0); CUFF = soft('cuff', (.50, .44, .33), 90, 1.0)
def cloth(x0, x1, y0, y1, z, drop, m, out_, thick=.02):
    """a blanket that lies on the bed and hangs over its near side"""
    n, k = 60, 46; v, f = [], []; ph = [R.uniform(0, 6) for _ in range(5)]; ln = (y1 - y0) + drop
    for i in range(n + 1):
        for j in range(k + 1):
            x = x0 + (x1 - x0) * i / n; s = j / k * ln; top = s <= (y1 - y0); y = y1 - min(s, y1 - y0); over_ = max(0, s - (y1 - y0)); wr = .007 * math.sin(x * 9 + ph[0] + y * 7) + .005 * math.sin(x * 23 + ph[1] - y * 11) + .006 * math.sin(y * 17 + ph[2] + x * 4); e = min(1, (y - y0) / .05) if top else 0; zz = z + wr - (1 - e) * .018 * (1 if top else 0) - (.018 if not top else 0) - over_ * .995; yy = y - (over_ and (out_ + .022 * math.sin(x * 13 + ph[3]) * min(1, over_ / .1) + .012 * math.sin(x * 31 + ph[4]))); v.append((x, yy, zz))
    for i in range(n):
        for j in range(k): a = i * (k + 1) + j; f.append((a, a + 1, a + k + 2, a + k + 1))
    o = mesh(v, f, m); [setattr(q, 'use_smooth', True) for q in o.data.polygons]; s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick; o.modifiers.new('b', 'SUBSURF').render_levels = 1; return o
def puff(x, y, z, w, d, h, m, rot=0, dent=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); o = bpy.context.object; o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False, scale=True); b = o.modifiers.new('b', 'BEVEL'); b.width = h * .46; b.segments = 5; s = o.modifiers.new('s', 'SUBSURF'); s.render_levels = 3; t = bpy.data.textures.new('c', 'CLOUDS'); t.noise_scale = .17; q = o.modifiers.new('d', 'DISPLACE'); q.texture = t; q.strength = .028; o.rotation_euler = (0, 0, rot); o.data.materials.append(m); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; return o
puff((bx0 + bx1) / 2 - .06, (by0 + by1) / 2, bz - .035, bx1 - bx0 - .20, by1 - by0 - .05, .15, LINEN)
cloth(bx0 + .40, bx1 - .045, by0 - .005, by1 + .01, bz + .100, .33, WOOL, .062); cloth(bx0 + .385, bx0 + .53, by0 - .012, by1 + .01, bz + .124, .30, FOLD, .100, .018)
puff(bx0 + .215, (by0 + by1) / 2 - .01, bz + .115, .31, .52, .13, LINEN, .04)
# one small glove, knitted, on the pillow
gx, gy, gz = bx0 + .20, by0 + .17, bz + .215; ang = .62; ca, sa = math.cos(ang), math.sin(ang)
def G(u, v, w=0): return gx + 1.4 * (u * ca - v * sa), gy + 1.4 * (u * sa + v * ca), gz + w
def flat(a, b, r, m, th=.55):
    a, b = Vector(a), Vector(b); d = b - a; r *= 1.4; bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=14, location=(a + b) / 2); o = bpy.context.object; o.scale = (d.length / 2 + r, r, r * th); o.rotation_euler = (0, 0, math.atan2(d.y, d.x)); o.data.materials.append(m); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; return o
flat(G(-.018, 0), G(.018, 0), .036, RED, .5)
for v, l in ((-.026, .066), (-.009, .078), (.009, .075), (.026, .060)): flat(G(.02, v), G(l, v * 1.25), .0098, RED, .95)
flat(G(-.012, -.026), G(.028, -.056), .0105, RED, .95); flat(G(-.058, -.004), G(-.046, .004), .030, CUFF, .55)
# a stool, a cold candle, a wooden horse nobody plays with
box(1.06, -.42, .40, .34, .30, .035, BED, 12, None, .01); [box(1.06 + a, -.42 + b, .19, .035, .035, .40, BED, 12) for a in (-.13, .13) for b in (-.10, .10)]; cyl(1.08, -.42, .455, .022, .08, LINEN, .021, n=20); cyl(1.08, -.42, .423, .055, .012, IRON, .06, n=24)
hx, hy = -.40, -1.15; box(hx, hy, .155, .19, .07, .075, BED, 24, None, .025); [box(hx + math.cos(.42) * a - math.sin(.42) * b, hy + math.sin(.42) * a + math.cos(.42) * b, .065, .022, .022, .13, BED, 24, None, .006) for a in (-.07, .07) for b in (-.022, .022)]; beam((hx + .08, hy + .035, .18), (hx + .125, hy + .055, .27), .045, BED); box(hx + .15, hy + .066, .272, .085, .036, .04, BED, 24, None, .012)
# ---------- light: a lamp held in front of you, and the moon through a gap
def area(loc, to, e, size, col):
    L = bpy.data.lights.new('a', 'AREA'); L.energy = e; L.size = size; L.color = col; o = bpy.data.objects.new('a', L); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-.55, -2.4, 1.75), (0, 0, 1.1), 74, .20, (1, .62, .30)); area((1.7, -1.5, 2.9), (.1, -.2, .8), 26, .10, (.45, .66, 1)); area((0, -3, 3.2), (0, 0, 1), 5, 2.5, (.8, .8, 1))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = .0
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(47); co.location = (0, -4.0, 2.15); co.rotation_euler = (Vector((0, 0, 1.14)) - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.clip_end = 60
mk = open(HERE + '/market.py').read(); exec(mk[mk.index('r = sc.render;'):mk.index("out = A['out']")]); c.max_bounces = 7; r.threads = 4
col, _ = shoot('/tmp/hut'); x = col * float(A.get('ex', 1.5)); x = x * (1 + x / 9) / (1 + x); im = Image.fromarray((np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype('u1')); im.save(A['out'], quality=86)
