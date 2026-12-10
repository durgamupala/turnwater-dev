# Invention pipeline, material crops (Blender): when an invention's form is new (no real equivalent to compare the whole
# object with), every surface must still read as real. Close-up crops of the surface are rendered under the same studio
# light as prop_shot (qa/light.py sun + sky, exposure from the measured light) and judged by qa/photo_ref.py against
# real close-up photos of that material in use (rank >= 0.3, image stats within 1.5 z: verdict in run.sh).
#   blender -b -P crops.py -- MODEL_BL.glb OUT_PREFIX [n=3] [res=512]
# Writes OUT_PREFIX_0.png ... : aimed at surface points found by rays from outside toward the centre, camera along the
# surface normal at a distance that frames ~ a quarter of the object (a hand's width on a wheel, a few logs on a tower).
import bpy, sys, os, math, mathutils, random
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; N = int(a[2]) if len(a) > 2 else 3; RES = int(a[3]) if len(a) > 3 else 512
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 64
try:
  pr = bpy.context.preferences.addons['cycles'].preferences
  for t in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = t; pr.get_devices(); break
    except Exception: pass
  for dv in pr.devices: dv.use = True
  sc.cycles.device = 'GPU'
except Exception: pass
bpy.ops.import_scene.gltf(filepath=SRC)
obs = [o for o in sc.objects if o.type == 'MESH']
lod0 = [o for o in obs if o.name.endswith('LOD0')] or obs
for o in obs:
  if o not in lod0: o.hide_render = True
dg = bpy.context.evaluated_depsgraph_get()
import bmesh
bm = bmesh.new()
for o in lod0:
  m = o.evaluated_get(dg).to_mesh(); m.transform(o.matrix_world); bm.from_mesh(m); o.evaluated_get(dg).to_mesh_clear()
tree = BVHTree.FromBMesh(bm); vs = [v.co.copy() for v in bm.verts]; bm.free()
lo = mathutils.Vector([min(v[k] for v in vs) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in vs) for k in range(3)])
c = (lo + hi) / 2; size = max(hi - lo)
# studio: neutral grey world, soft sun from over the camera's shoulder, AgX, exposure from the light (as prop_shot studio)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
# outdoor daylight, as real close-ups of a wall or a log are taken: hard sun (0.5 deg disc, ~5x the sky) raking across
# the surface, blue-grey sky fill. The soft studio light read 2-3 z low on contrast against every material's photos.
bg.inputs[0].default_value = (0.42, 0.5, 0.62, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = math.radians(0.53)
sun.data.color = (1.0, 0.95, 0.88)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = math.log2(math.pi / (sun.data.energy * 0.6 + math.pi * 0.5)) + float(os.environ.get('CROP_EV', '0.7'))   # invent29: raking-sun crops read luma z -2.3
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
sc.render.resolution_x = sc.render.resolution_y = RES
rnd = random.Random(7); done = 0; tries = 0
while done < N and tries < 400:
  tries += 1
  az = rnd.uniform(0, 2 * math.pi); el = rnd.uniform(math.radians(-10), math.radians(45))
  d = mathutils.Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
  start = c + d * size * 2 + mathutils.Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), rnd.uniform(-.35, .35))) * size
  hit, nrm, idx, dist = tree.ray_cast(start, (c - start).normalized())
  if hit is None or nrm.dot(-(c - start).normalized()) < 0.4: continue
  # a material close-up is about a metre across at most (a few stones, a few logs), smaller on small things
  frame = min(size * 0.4, 1.0) if size < 4 else min(size * 0.22, 3.2)   # big builds: a stretch of wall, as real wall photos show it, not a 1 m patch
  back = frame / (2 * math.tan(math.radians(39.6) / 2))
  look = (nrm * 0.7 + d * 0.3).normalized()
  cam.location = hit + look * back
  cam.rotation_euler = (hit - cam.location).to_track_quat('-Z', 'Y').to_euler()
  # raking: sun ~55-65 deg off the surface normal, from the side of the camera, so relief throws shadows
  side = nrm.cross(mathutils.Vector((0, 0, 1))); side = side.normalized() if side.length > 1e-3 else mathutils.Vector((1, 0, 0))
  sun.rotation_euler = (nrm * 0.5 + side * 0.6 + mathutils.Vector((0, 0, 0.6))).normalized().to_track_quat('Z', 'Y').to_euler()
  # nothing between camera and surface
  h2 = tree.ray_cast(cam.location, (hit - cam.location).normalized())
  if h2[0] is None or (h2[0] - hit).length > frame * 0.1: continue
  # the surface must fill the frame: rays through the corners and edge middles all land on the object near the aim point
  q_ = cam.rotation_euler.to_quaternion(); rx = q_ @ mathutils.Vector((1, 0, 0)); ry = q_ @ mathutils.Vector((0, 1, 0)); fw = q_ @ mathutils.Vector((0, 0, -1))
  miss = 0
  for u_, v_ in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)):
    r_ = (fw * back + rx * u_ * frame * 0.46 + ry * v_ * frame * 0.46).normalized()
    h3 = tree.ray_cast(cam.location, r_)
    if h3[0] is None or (h3[0] - cam.location).length > back * 2.5: miss += 1
  if miss > 1 and tries < 360: continue
  sc.render.filepath = '%s_%d.png' % (OUT, done); bpy.ops.render.render(write_still=True); done += 1
print('CROPS_DONE', done)
