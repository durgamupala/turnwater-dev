# Props pipeline, Blender half: raw image-to-3D glb -> real-world size, 3 LODs sharing one PBR material,
# textures resized, and quality renders (Cycles, daylight sky) for the automatic check.
#   blender -b -P lod.py -- RAW.glb OUT_DIR ID SIZE_M TRIS [TEX]
import bpy, sys, os, math, mathutils
a = sys.argv[sys.argv.index('--') + 1:]
RAW, OUT, ID, SIZE, TRIS = a[0], a[1], a[2], float(a[3]), int(a[4]); TEX = int(a[5]) if len(a) > 5 else 1024
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=RAW)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
  if o != ob: bpy.data.objects.remove(o)
# stand it on the ground: Pixal3D keeps the photo's camera tilt, so find the convex-hull support plane facing
# most nearly down (largest coplanar area within 55 degrees of straight down) and turn it to face -Z
import bmesh
bm = bmesh.new(); bm.from_mesh(ob.data)
hull = bmesh.ops.convex_hull(bm, input=bm.verts, use_existing_faces=False)
areas = {}
for f in [g for g in hull['geom'] if isinstance(g, bmesh.types.BMFace)]:
  n = f.normal.normalized()
  if n.z > -math.cos(math.radians(55)): continue
  key = (round(n.x * 12), round(n.y * 12), round(n.z * 12))
  a0, v0 = areas.get(key, (0.0, mathutils.Vector()))
  areas[key] = (a0 + f.calc_area(), v0 + n * f.calc_area())
bm.free()
if areas:
  a_best, v_best = max(areas.values(), key=lambda t: t[0])
  down = v_best.normalized(); q = down.rotation_difference(mathutils.Vector((0, 0, -1)))
  ang = math.degrees(q.angle)
  if ang > 1.5:
    ob.data.transform(q.to_matrix().to_4x4()); print('LEVELLED by %.1f deg' % ang)
# real size: longest side = SIZE metres, base on the ground, centred
vs = [v.co for v in ob.data.vertices]
mn = mathutils.Vector([min(v[i] for v in vs) for i in range(3)]); mx = mathutils.Vector([max(v[i] for v in vs) for i in range(3)])
s = SIZE / max(mx - mn)
ob.data.transform(mathutils.Matrix.Scale(s, 4) @ mathutils.Matrix.Translation(-mathutils.Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))))
dims = (mx - mn) * s
# drop floating crumbs: remove loose parts smaller than 0.5% of the vertex count
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=SIZE * 1e-4)
bpy.ops.object.mode_set(mode='OBJECT')
raw_tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
# colour match: the baked albedo comes out paler than the photo it came from; match its colour statistics
# (mean, contrast per channel, used texels only) to the object pixels of the concept photo
CONCEPT = a[6] if len(a) > 6 else None
if CONCEPT and os.path.exists(CONCEPT):
  import numpy as np
  ci = bpy.data.images.load(CONCEPT); cw, ch = ci.size
  cp = np.array(ci.pixels[:], np.float32).reshape(ch, cw, 4)[..., :3]
  bg = np.median(np.concatenate([cp[:8, :8].reshape(-1, 3), cp[:8, -8:].reshape(-1, 3), cp[-8:, :8].reshape(-1, 3), cp[-8:, -8:].reshape(-1, 3)]), 0)
  fg = cp[np.abs(cp - bg).sum(-1) > 0.12]
  bases = set()
  for m in ob.data.materials:
    if not m or not m.node_tree: continue
    for nd in m.node_tree.nodes:
      if nd.type == 'BSDF_PRINCIPLED' and nd.inputs['Base Color'].links:
        src = nd.inputs['Base Color'].links[0].from_node
        if src.type == 'TEX_IMAGE' and src.image: bases.add(src.image)
  if len(fg) > 500:
    for im in bases:
      w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
      used = px[:, :3].sum(-1) > 0.02
      if used.sum() < 100: continue
      if np.abs(px[used, :3].mean(0) - fg.mean(0)).mean() < 0.12: print('COLOUR_OK', im.name); continue
      ma, sa = px[used, :3].mean(0), px[used, :3].std(0) + 1e-4; mc, sc_ = fg.mean(0), fg.std(0)
      px[used, :3] = np.clip((px[used, :3] - ma) / sa * (sc_ * 0.9) + mc, 0, 1)
      im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
      print('COLOUR_MATCH', im.name, 'mean', [round(float(x), 3) for x in ma], '->', [round(float(x), 3) for x in mc])
# textures: resize every image to TEX (keeps aspect)
for im in bpy.data.images:
  if im.size[0] > TEX: im.scale(TEX, max(1, int(im.size[1] * TEX / im.size[0])))
lods = []
for i, frac in enumerate((1.0, 0.35, 0.1)):
  o = ob.copy(); o.data = ob.data.copy(); bpy.context.collection.objects.link(o)
  o.name = '%s_LOD%d' % (ID, i)
  n = sum(len(p.vertices) - 2 for p in o.data.polygons); want = max(80, int(TRIS * frac))
  if n > want:
    d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = want / n; d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
  lods.append((o, sum(len(p.vertices) - 2 for p in o.data.polygons)))
bpy.data.objects.remove(ob)
for i, (o, n) in enumerate(lods): o.location.x = 0
bpy.ops.object.select_all(action='DESELECT')
for o, _ in lods: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '.glb'), use_selection=True, export_format='GLB', export_image_format='AUTO')

# ---------- quality renders ----------
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
  pr = bpy.context.preferences.addons['cycles'].preferences
  for t in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = t; pr.get_devices(); break
    except Exception: pass
  for dv in pr.devices: dv.use = True
  sc.cycles.device = 'GPU'
except Exception: pass
sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = 768
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(140)
try: sky.sun_disc = False
except Exception: pass
sc.view_settings.exposure = -0.6
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.22
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.2; sun.data.angle = math.radians(1.5); sun.rotation_euler = (math.radians(52), 0, math.radians(140))
bpy.ops.mesh.primitive_plane_add(size=SIZE * 30); g = bpy.context.object
gm = bpy.data.materials.new('ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.145, 0.125, 1)
gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95; g.data.materials.append(gm)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
c = mathutils.Vector((0, 0, dims.z / 2)); R = max(dims) * 1.75
def shot(name, az, el, dist=1.0, show=0):
  for i, (o, _) in enumerate(lods): o.hide_render = (i != show)
  d = mathutils.Vector((math.cos(math.radians(el)) * math.sin(math.radians(az)), -math.cos(math.radians(el)) * math.cos(math.radians(az)), math.sin(math.radians(el))))
  cam.location = c + d * R * dist
  cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
  sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
shot('view_front', 25, 18); shot('view_side', 110, 22); shot('view_back', 215, 30)
shot('view_lod2_far', 25, 18, 3.2, 2)
import json
json.dump({'id': ID, 'raw_tris': raw_tris, 'lod_tris': [n for _, n in lods], 'size_m': [round(x, 3) for x in dims],
           'textures': sorted({'%dx%d' % tuple(im.size) for im in bpy.data.images if im.size[0]})}, open(os.path.join(OUT, 'lod.json'), 'w'))
print('LOD_DONE', ID, [n for _, n in lods])
