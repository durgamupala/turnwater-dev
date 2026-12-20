# Phone-ready game glb of a scan-first figure (face/skin thread, 20 Dec): every image downsized (base colour to
# TEX_PX, data maps to DATA_PX), WEBP inside the glb, no stray helper meshes, skins + extras kept.
#   blender -b -P game_pack.py -- IN.glb|IN.blend OUT.glb [TEX_PX 4096] [DATA_PX 1024]
import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]; TP = int(A[2]) if len(A) > 2 else 4096; DP = int(A[3]) if len(A) > 3 else 1024
if IN.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=IN)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in list(bpy.data.objects):
  if o.type == 'MESH' and len(o.data.vertices) < 100: bpy.data.objects.remove(o, do_unlink=True)
  elif o.type in ('CAMERA', 'LIGHT', 'CURVES'): bpy.data.objects.remove(o, do_unlink=True)   # strand hair is render-only; the game uses cards
# one copy per source image: materials that loaded the same file each got their own datablock (name.001)
first = {}
for im in list(bpy.data.images):
  k = (bpy.path.abspath(im.filepath) or im.name.split('.')[0]) if im.filepath else im.name.rsplit('.', 1)[0] if im.name[-4:-3] == '.' and im.name[-3:].isdigit() else im.name
  if k in first and first[k].colorspace_settings.name == im.colorspace_settings.name:
    for m in bpy.data.materials:
      for nd in (m.node_tree.nodes if m.node_tree else []):
        if nd.type == 'TEX_IMAGE' and nd.image == im: nd.image = first[k]
  else: first.setdefault(k, im)
rep = []
for im in bpy.data.images:
  if im.size[0] == 0 or im.users == 0: continue
  data = im.colorspace_settings.name in ('Non-Color', 'Linear', 'Raw')
  tgt = DP if data else TP
  if not data and any(im.name.startswith(k) for k in ('wear_', 'ama_base', 'brown_leather')): tgt = min(tgt, int(os.environ.get('GARMENT_PX', '1024')))   # plain hide garments / hidden D body
  if max(im.size) > tgt:
    s = tgt / max(im.size); im.scale(max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s)))
  rep.append((im.name, tuple(im.size)))
tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_image_format='WEBP', export_image_quality=88)
print('GAME_PACK', OUT, os.path.getsize(OUT) >> 20, 'MB', 'faces', tris, rep)
