"""The sheet of living green for the houses: python3 leaves.py PH LEAF OUT.png   (then toktx, see the last line)
PH = folder with potted_plant_01 of Poly Haven (CC0, gltf 1k), LEAF = game/public/foot/leaf (photographed ivy). Needs bpy.
1024 x 512: two window boxes full of geranium (white; violet) 512x256 each on the left, ivy patch, ivy sprays, hanging ivy, one geranium bush on the right."""
import bpy, sys, math, os, random
from mathutils import Vector, Matrix
PH, LEAF, OUT = sys.argv[-3:]
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{PH}/potted_plant_01/m.gltf'); src = None
    for o in list(bpy.data.objects):
        if o.name.endswith('leaves'): src = o
    m = src.matrix_world.copy(); src.parent = None; src.data.transform(m); src.matrix_world = Matrix()
    for o in list(bpy.data.objects):
        if o != src: bpy.data.objects.remove(o)
    c = sum((Vector(b) for b in src.bound_box), Vector()) / 8; src.data.transform(Matrix.Translation(-c)); return src
def petal(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = .8; return m
def umbel(R, p, r, mat):
    """a ball of small five-petalled flowers"""
    V, F = [], []
    for _ in range(int(26 * (r / .05) ** 2)):
        d = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(.35, 1))).normalized(); c = p + d * r * R.uniform(.8, 1.05); u = d.orthogonal().normalized(); w = d.cross(u); a0 = R.random() * 6; s = R.uniform(.011, .015)
        for k in range(5):
            a = a0 + k * 1.2566; e = u * math.cos(a) + w * math.sin(a); g = w * math.cos(a) - u * math.sin(a); n = len(V); V += [c, c + e * s * .6 + g * s * .42 + d * .002, c + e * s + d * .004, c + e * s * .6 - g * s * .42 + d * .002]; F.append((n, n + 1, n + 2, n + 3))
    me = bpy.data.meshes.new('u'); me.from_pydata(V, [], F); me.materials.append(mat); o = bpy.data.objects.new('u', me); bpy.context.collection.objects.link(o)
def shoot(out, w, h, scale):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.view_settings.view_transform = 'Standard'; wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[1].default_value = 1.15; wd.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale; cam.location = (0, -8, 0); cam.rotation_euler = (math.pi / 2, 0, 0); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
def box(out, col, seed):
    R = random.Random(seed); src = fresh(); m = petal('p', col)
    for i in range(20):
        o = src.copy(); bpy.context.collection.objects.link(o); s = R.uniform(.30, .42); o.scale = (s, s, s * R.uniform(.8, 1)); o.rotation_euler = (R.uniform(-.5, .5), R.uniform(-.5, .5), R.random() * 6.28); o.location = (-.46 + .92 * ((i * 7) % 20 + R.random()) / 20, R.uniform(-.1, .12), -.09 + .10 * R.random() - (.07 if i % 4 == 0 else 0))
    src.hide_render = True
    for i in range(15): umbel(R, Vector((-.46 + .92 * (i + R.random()) / 15, R.uniform(-.2, -.05), R.uniform(-.06, .19))), R.uniform(.024, .042), m)
    shoot(out, 512, 256, 1.1)
def bush(out):
    R = random.Random(9); src = fresh(); m = petal('p', (.62, .60, .55))
    for i in range(9): o = src.copy(); bpy.context.collection.objects.link(o); s = R.uniform(.38, .5); o.scale = (s, s, s); o.rotation_euler = (R.uniform(-.5, .5), R.uniform(-.5, .5), R.random() * 6.28); a = R.random() * 6.28; o.location = (.13 * math.cos(a), .1 * math.sin(a), R.uniform(-.1, .1))
    src.hide_render = True
    for i in range(6): umbel(R, Vector((R.uniform(-.2, .2), -.22, R.uniform(-.05, .22))), R.uniform(.03, .045), m)
    shoot(out, 256, 256, .62)
box('/tmp/g_a.png', (.70, .68, .62), 1); box('/tmp/g_b.png', (.30, .20, .52), 2); bush('/tmp/g_c.png')
from PIL import Image
import numpy as np
S = Image.new('RGBA', (1024, 512)); S.paste(Image.open('/tmp/g_a.png'), (0, 0)); S.paste(Image.open('/tmp/g_b.png'), (0, 256)); S.paste(Image.open('/tmp/g_c.png'), (768, 256))
for n, x, y in (('ivymat', 512, 0), ('ivy', 768, 0), ('ivyfall', 512, 256)): S.paste(Image.open(f'{LEAF}/{n}.webp').convert('RGBA').resize((256, 256), Image.LANCZOS), (x, y))
a = np.asarray(S, 'f4'); rgb, al = a[..., :3].copy(), a[..., 3:] / 255
import cv2  # colour goes on under the cut edge, or every leaf gets a dark rim
fill, wt = rgb * al, al.copy()
for s in (2, 6, 20): b = cv2.GaussianBlur(fill, (0, 0), s); w = cv2.GaussianBlur(wt[..., 0], (0, 0), s)[..., None]; rgb = np.where(al > .5, rgb, np.where(w > .02, b / np.maximum(w, 1e-4), rgb)) if s == 2 else np.where((al > .5) | (rgb.sum(-1, keepdims=True) > 30), rgb, b / np.maximum(w, 1e-4))
Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al * 255]).astype('u1'), 'RGBA').save(OUT)
# toktx --t2 --genmipmap --encode etc1s --clevel 4 --qlevel 200 --assign_oetf srgb game/public/inch/green.ktx2 OUT.png
