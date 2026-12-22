# Put a new scan texture into a scan_rig glb and recolour the D-body backing where it stands in for clothes (its
# vertex colours were taken from the old garment: lavender/blue patches on a hide top otherwise).
# blender -b -P swap_tex.py -- RIG_bl.glb TEX CLSMAP OUT.glb     env SWAP_CLS "4,5,6", SWAP_SMOOTH 4
import bpy, sys, os
import numpy as np
from mathutils.kdtree import KDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import uvfix
A = sys.argv[sys.argv.index('--') + 1:]; RIG, TEX, CLS, OUT = A[:4]
CL = [int(x) for x in os.environ.get('SWAP_CLS', '4,5,6').split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=RIG)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
print('UVFIX', uvfix.fix(so.data))
new = bpy.data.images.load(TEX); new.pack()
for m in so.data.materials:
  for nd in m.node_tree.nodes:
    # colour maps only, never Non-Color data maps (20 Dec: also replaced the face thread's 4k roughness map)
    if nd.type == 'TEX_IMAGE' and nd.image and nd.image.size[0] >= 4096 and nd.image.colorspace_settings.name != 'Non-Color': nd.image = new; print('swapped', nd.image.name, m.name)


def pix(path, size, nc=False):
  im = bpy.data.images.load(path)
  if nc: im.colorspace_settings.name = 'Non-Color'
  if size and tuple(im.size) != (size, size): im.scale(size, size)
  w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)


small = pix(TEX, 1024); cls = np.round(pix(CLS, 2048, True)[..., 0] * 255).astype(int)
me = so.data; n = len(me.loops); uv = np.empty(n * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(n, 2)
vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi); vuv = np.zeros((len(me.vertices), 2), np.float32); vuv[vi] = uv
kd = KDTree(len(me.vertices))
for v in me.vertices: kd.insert(so.matrix_world @ v.co, v.index)
kd.balance()
for bo in [o for o in bpy.data.objects if o.type == 'MESH' and 'back' in o.name]:
  bm = bo.data
  if not bm.color_attributes: continue
  ca = bm.color_attributes.active_color or bm.color_attributes[0]; nv = len(bm.vertices)
  near = np.array([kd.find(bo.matrix_world @ v.co)[1] for v in bm.vertices]); u = vuv[near]
  cx = np.clip((u[:, 0] % 1 * 2048).astype(int), 0, 2047); cy = np.clip((u[:, 1] % 1 * 2048).astype(int), 0, 2047)
  hit = np.isin(cls[cy, cx], CL)
  sx = np.clip((u[:, 0] % 1 * 1024).astype(int), 0, 1023); sy = np.clip((u[:, 1] % 1 * 1024).astype(int), 0, 1023)
  newc = small[sy, sx, :3]
  # smooth the new colours over backing edges (only among recoloured verts)
  ed = np.empty(len(bm.edges) * 2, np.int32); bm.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
  ed = ed[hit[ed[:, 0]] & hit[ed[:, 1]]]
  for _ in range(int(os.environ.get('SWAP_SMOOTH', '4'))):
    s = newc.copy(); c = np.ones(nv)
    np.add.at(s, ed[:, 0], newc[ed[:, 1]]); np.add.at(s, ed[:, 1], newc[ed[:, 0]]); np.add.at(c, ed[:, 0], 1); np.add.at(c, ed[:, 1], 1)
    newc = s / c[:, None]
  if ca.domain == 'POINT':
    a = np.empty(nv * 4, np.float32); ca.data.foreach_get('color_srgb', a); a = a.reshape(nv, 4); a[hit, :3] = newc[hit]; ca.data.foreach_set('color_srgb', a.ravel())
  else:
    nl = len(bm.loops); bvi = np.empty(nl, np.int32); bm.loops.foreach_get('vertex_index', bvi)
    a = np.empty(nl * 4, np.float32); ca.data.foreach_get('color_srgb', a); a = a.reshape(nl, 4); h = hit[bvi]; a[h, :3] = newc[bvi][h]; ca.data.foreach_set('color_srgb', a.ravel())
  print('BACKING', bo.name, 'recoloured', int(hit.sum()), 'of', nv)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
print('SWAP_DONE', OUT); os._exit(0)
