# The way up: the town at dusk, the hill behind it, and the dark city standing on that hill with its gate lit.
# Two pictures so the eye can fly into the gate: near (town and hill, see-through sky) and far (city). Then way_grade.py.
# only=far draws the city alone.
#   MODELS=/tmp/u python3 way.py out=/tmp/way state=folk,bare w=750 h=850 spp=24
import sys; sys.argv += [] if any(a.startswith('state=') for a in sys.argv) else ['state=folk,bare']
import scene as s, math, random, json, numpy as np
from mathutils import Vector
bpy, A, sc = s.bpy, s.A, s.sc; R = random.Random(11); sc.render.film_transparent = True
eye = s.eye; hill = next(o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('hill'))
CY = float(A.get('cy', 330)); GX = float(A.get('gx', 22))   # how far, and where the gate stands
top = max((v.co.z - eye.z) / (v.co.y - eye.y) for v in hill.data.vertices if v.co.y < CY and abs((v.co.x - eye.x) / (v.co.y - eye.y) * (CY - eye.y) + eye.x - GX) < 14)
Z0 = eye.z + top * (CY - eye.y) - 3
before = set(bpy.data.objects)
DARK = s.mat('citystone', s.H + 'path_d.webp', 1, rough=.9, size=9, tint=(.42, .38, .36)); ROOF = s.mat('cityroof', col=(.035, .035, .042), rough=.6); WIN = s.mat('citywin', emit=((1, .52, .14), 1.7)); GATE = s.mat('citygate', emit=((1, .58, .17), 2.2)); BAR = s.mat('citybar', col=(.01, .01, .01))
def windows(x, w, y, z0, z1, p, dx=5, dz=7):
    for i in range(int(w / dx)):
        for j in range(int((z1 - z0) / dz)):
            if R.random() < p: s.box(x - w / 2 + (i + .5) * dx, y - .3, z0 + (j + .5) * dz, 1.1, .5, 2.4, WIN, bev=0)
def spire(x, y, w, h, p):   # the tall ones: the same stepped, pinnacled towers that stand over the fight (their city must be one city)
    z = Z0 - 40; b = w; top = Z0 + h
    for k, (f, up) in enumerate(((1, h * .74), (.8, h * 1.06), (.56, h * 1.3), (.34, h * 1.46))):
        b = w * f; t = Z0 + up; s.box(x, y, (z + t) / 2, b, b, t - z, DARK, bev=.2); s.box(x, y, t, b + 1.1, b + 1.1, 1.1, DARK, bev=.15); n = max(2, int(b / 4))
        for i in range(n + 1): s.box(x - b / 2 + i * b / n, y - b / 2 - .25, (z + t) / 2 + .8, .7, .8, t - z + 1.6, DARK, bev=0)   # ribs
        for q in (-1, 1): [s.cyl(x + q * b / 2, y + o * b / 2, t + w * .13, w * .05, w * .3, ROOF, .03, n=6) for o in (-1, 1)]   # a pinnacle on each corner
        windows(x, b - 2, y - b / 2 - .1, max(z, Z0) + 5, t - 4, p, 2.9, 5); z = t; top = t
    s.cyl(x, y, top + w * .55, b * .46, w * 1.1, ROOF, .1, n=8); s.cyl(x, y, top + w * 1.25, .22, w * .5, ROOF, .05, n=5)
def tower(x, y, w, h, roof, p=.3):   # great dark blocks: steep slate roofs on some, chimneys on the rest
    if roof > 9: spire(x, y, w, h, p); return
    s.box(x, y, Z0 - 40 + (h + 40) / 2, w, w, h + 40, DARK, bev=.3); s.box(x, y, Z0 + h * .8, w + 1.6, w + 1.6, 1.4, DARK, bev=.2); s.box(x, y, Z0 + h, w + 2, w + 2, 1.8, DARK, bev=.2); top = Z0 + h + .9; windows(x, w - 2, y - w / 2, Z0 + 6, Z0 + h - 4, p, 3.4, 6)
    if roof:
        q = w / 2 + .6; s.mesh([(x - q, y - q, top), (x + q, y - q, top), (x + q, y + q, top), (x - q, y + q, top), (x - q * .5, y, top + roof), (x + q * .5, y, top + roof)], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], ROOF); s.cyl(x - q * .5, y, top + roof + 3, .25, 7, ROOF, .05, n=5); s.cyl(x + q * .5, y, top + roof + 3, .25, 7, ROOF, .05, n=5)
    else:
        for i in range(3): s.cyl(x + (i - 1) * w * .3, y, top + 11 + 3 * (i % 2), 1.5, 24 + 6 * (i % 2), DARK, 1.1, n=12); CHIM.append((x + (i - 1) * w * .3, y, top + 23 + 6 * (i % 2)))
CHIM = []
WY = CY
for a in (-1, 1):   # the wall either side of the gate, in steps
    x = GX + a * 7
    for w, h in ((30, 44), (46, 36), (60, 40), (80, 30)): s.box(x + a * w / 2, WY + 6, Z0 - 40 + (h + 40) / 2, w, 12, h + 40, DARK, bev=.3); windows(x + a * w / 2, w - 2, WY, Z0 + 10, Z0 + h - 3, .2); [s.box(x + a * (k + .5) * 4, WY + 1, Z0 + h + 1.2, 2.2, 2, 2.4, DARK, bev=.1) for k in range(int(w / 4))]; x += a * w
# the gate itself: a lit arch with bars, exactly as in the fight
s.box(GX, WY + 6, Z0 + 44, 14.2, 12, 28, DARK, bev=.3); n = 24; r = 6; H = 24
arch = [(GX - r, WY + 2, Z0)] + [(GX - r * math.cos(i * math.pi / n), WY + 2, Z0 + H + r * math.sin(i * math.pi / n)) for i in range(n + 1)] + [(GX + r, WY + 2, Z0)]; s.mesh(arch, [tuple(range(len(arch)))], GATE)
for i in range(-3, 4): s.box(GX + i * 1.6, WY + 1, Z0 + 15, .42, .3, 31, BAR, bev=0)
for i in range(9): s.box(GX, WY + 1, Z0 + 1.5 + i * 3.3, 12, .3, .42, BAR, bev=0)
for a in (-1, 1): tower(GX + a * 13, WY - 1, 10, 58, 9, .35)
for x, y, w, h, rf in ((-66, 30, 24, 74, 0), (-38, 60, 25, 92, 16), (4, 80, 30, 98, 22), (40, 45, 22, 74, 0), (70, 60, 26, 100, 15), (-100, 40, 24, 74, 12), (106, 40, 26, 76, 0), (-134, 50, 30, 78, 0), (140, 50, 26, 84, 14), (-50, 20, 13, 54, 7), (54, 16, 13, 60, 8), (30, 110, 20, 112, 0)): tower(GX + x, WY + y, w, h, rf, .3)
RED = s.mat('cityflag', col=(.42, .02, .015), rough=.9)
hz = lambda x: max(v.co.z for v in hill.data.vertices if abs(v.co.x - x) < 4 and 245 < v.co.y < CY - 14)
for i in range(9):   # their flags along the crest
    x = GX + (i - 4) * 11 + R.uniform(-3, 3); y = CY - 20; z = hz(x); s.cyl(x, y, z + 3, .16, 9, BAR, n=6); s.mesh([(x + k * 1.1, y + .4 * math.sin(k * 2 + i), z + 7.4 - .18 * k - j * 2.6) for k in range(5) for j in (0, 1)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(4)], RED)
city = [o for o in bpy.data.objects if o not in before]
# light: last sun low from the left, the sky for the rest, lamps on
az, el = math.radians(float(A.get('daz', 292))), math.radians(float(A.get('del', 9))); s.S.energy = float(A.get('dsun', 3.2)); s.S.color = (1, .55, .28); s.so.rotation_euler = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler(); s.LAMPP.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 18
s.e.image = bpy.data.images.load(s.REPO + '/lab/public/sky/env_dusk.hdr', check_existing=True); s.bg.inputs[1].default_value = float(A.get('dsky', .55))
for x, y, z in ((-8.6, 6, 2), (8.8, 9, 2), (8.8, 20, 2), (-8.6, 22, 2)): s.glow(x, y, z, 90, (1, .6, .28), .5)
def shoot(name, hide):
    for o in hide: o.hide_render = True
    f = sc.render.image_settings; f.media_type = 'MULTI_LAYER_IMAGE'; f.file_format = 'OPEN_EXR_MULTILAYER'; f.color_depth = '32'; sc.render.filepath = A['out'] + name + '.exr'; bpy.ops.render.render(write_still=True)
    f.media_type = 'IMAGE'; f.file_format = 'PNG'; f.color_mode = 'RGBA'; f.color_depth = '8'; bpy.data.images['Render Result'].save_render(A['out'] + name + '.png')
    z = next(c.pixels for p in s.OpenEXR.File(A['out'] + name + '.exr').parts for n, c in p.channels.items() if 'Depth' in n); np.save(A['out'] + name + '.npy', np.minimum(z, 1e4).astype(np.float32)); s.os.remove(A['out'] + name + '.exr')
    for o in hide: o.hide_render = False
from bpy_extras.object_utils import world_to_camera_view as wv
bpy.context.view_layer.update(); p = lambda x, z: (lambda c: [round(c.x, 4), round(1 - c.y, 4)])(wv(sc, s.co, Vector((x, WY + 2, z))))
json.dump({'gate': p(GX, Z0 + 15), 'top': p(GX, Z0 + 30), 'foot': p(GX, Z0), 'left': p(GX - 6, Z0 + 15), 'right': p(GX + 6, Z0 + 15), 'chimneys': [(lambda c: [round(c.x, 4), round(1 - c.y, 4)])(wv(sc, s.co, Vector(q))) for q in CHIM]}, open(A['out'] + '.json', 'w'))
if 'only' not in A: shoot('_near', city)
shoot('_far', [o for o in bpy.data.objects if o not in city and o.type == 'MESH']); print('DONE', Z0, open(A['out'] + '.json').read())
