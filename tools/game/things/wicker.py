"""The scanned basket "wicker_basket_01" (Poly Haven, CC0, 2k gltf) at the size of the old box on Bram's counter: (Blender python) python wicker.py <b.gltf> <out folder>"""
import bpy, os, sys
import numpy as np
from PIL import Image
src, out = sys.argv[1:3]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); o = [q for q in bpy.context.scene.objects if q.type == 'MESH'][0]
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = o.data; P = np.array([v.co for v in me.vertices]); k = .475 / np.ptp(P[:, 0]); P = (P - [P[:, 0].min() / 2 + P[:, 0].max() / 2, P[:, 1].min() / 2 + P[:, 1].max() / 2, P[:, 2].min()]) * k; me.vertices.foreach_set('co', P.ravel()); me.materials.clear(); print('size', np.ptp(P, 0).round(4)); keep = []
for name, n in (('near', 8000), ('mid', 2600), ('far', 700)):
    q = o.copy(); q.data = o.data.copy(); q.name = q.data.name = 'basket_' + name; bpy.context.collection.objects.link(q); d = q.modifiers.new('d', 'DECIMATE'); d.ratio = n / sum(len(f.vertices) - 2 for f in me.polygons); keep.append(q)
bpy.data.objects.remove(o); bpy.ops.export_scene.gltf(filepath=f'{out}/wicker.glb', export_apply=True, export_materials='NONE', export_yup=True)
T = os.path.dirname(src) + '/textures/wicker_basket_01_'; a = np.asarray(Image.open(T + 'diff_2k.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS), np.float32); Image.fromarray(((a * .72 + a.mean(2, keepdims=True) * .28) * [1.16, 1.12, 1.06]).clip(0, 255).astype(np.uint8)).save(f'{out}/wicker_col.png'); Image.open(T + 'nor_gl_2k.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS).save(f'{out}/wicker_nor.png')
