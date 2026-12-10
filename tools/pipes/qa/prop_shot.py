# Photo-bar shot of one prop: on scanned ground, lit by a captured sky (same light as the camp and the game),
# framed the way a person photographs an object (eye a little above, object filling ~60% of the frame).
#   blender -b -P prop_shot.py -- PROP_BL.glb TEX SKY OUT.png [time] [res]
import bpy, sys, os, math, json, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; G, TEX, SKY, OUT = a[:4]; T = a[4] if len(a) > 4 else 'late_afternoon'; RES = int(a[5]) if len(a) > 5 else 640; STUDIO = len(a) > 6 and a[6] == 'studio'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
  pr = bpy.context.preferences.addons['cycles'].preferences
  for t in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = t; pr.get_devices(); break
    except Exception: pass
  for dv in pr.devices: dv.use = True
  sc.cycles.device = 'GPU'
except Exception: pass
sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.render.resolution_x = sc.render.resolution_y = RES
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sky = json.load(open(os.path.join(SKY, 'sky.json')))['times'][T]; YAW = math.radians(sky.get('yaw_deg', 0))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(SKY, 'env_%s.hdr' % T))
rot = nt.nodes.new('ShaderNodeMapping'); rot.inputs['Rotation'].default_value = (0, 0, YAW); nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], rot.inputs[0])
nt.links.new(rot.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.angle = math.radians(0.8)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import light as LGT; print('LIGHT', LGT.setup(bpy, sc, sky, sun))
phi = math.radians(sky['sun_azimuth_deg']) + YAW; el = math.radians(max(4, sky['sun_elevation_deg']))
d = mathutils.Vector((-math.cos(phi) * math.cos(el), math.sin(phi) * math.cos(el), math.sin(el))); sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=G)
obs = [o for o in set(bpy.data.objects) - before]
HASLOD = any(o.type == 'MESH' and '_LOD' in o.name for o in obs)      # buildings are parts without LOD names
for o in obs:
  if HASLOD and o.type == 'MESH' and not o.name.endswith('LOD' + os.environ.get('LOD', '0')): bpy.data.objects.remove(o)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)]); dims = hi - lo
size = max(dims)
bpy.ops.mesh.primitive_plane_add(size=size * 40, calc_uvs=True); g = bpy.context.object; g.location.z = lo.z - 0.002
m = bpy.data.materials.new('g'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
uv = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); r = size * 40 / 3.0; mp.inputs['Scale'].default_value = (r, r, 1); L.new(uv.outputs['UV'], mp.inputs[0])
for k, inp, data in (('d', 'Base Color', False), ('arm', None, True), ('n', None, True)):
  t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, '%s_%s.webp' % (os.environ.get('GROUND', 'forest_ground_04'), k))); L.new(mp.outputs[0], t.inputs[0])
  if data: t.image.colorspace_settings.name = 'Non-Color'
  if k == 'd': L.new(t.outputs[0], b.inputs['Base Color'])
  elif k == 'arm': s_ = n.new('ShaderNodeSeparateColor'); L.new(t.outputs[0], s_.inputs[0]); L.new(s_.outputs[1], b.inputs['Roughness'])
  else: nm = n.new('ShaderNodeNormalMap'); L.new(t.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
g.data.materials.append(m)
if STUDIO:   # neutral seamless backdrop, as museum/reference photos are shot: mid-grey matte, soft light
  m2 = bpy.data.materials.new('studio'); m2.use_nodes = True; bb = m2.node_tree.nodes['Principled BSDF']
  bb.inputs['Base Color'].default_value = (0.42, 0.42, 0.41, 1); bb.inputs['Roughness'].default_value = 1.0
  g.data.materials[0] = m2; sun.data.angle = math.radians(12)
  sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.8, 0.8, 1)
  for l_ in list(sc.world.node_tree.links):
    if l_.to_node.name == 'Background': sc.world.node_tree.links.remove(l_)
  sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.0; sc.view_settings.exposure = math.log2(math.pi / (sun.data.energy * 0.5 + math.pi * 0.8))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
c = (lo + hi) / 2; az = phi + math.radians(150)      # light comes from over the photographer's shoulder, a bit to the side
dist = size / (2 * math.tan(math.radians(39.6) / 2)) / 0.62 + size * 0.3
# things with a front (a building's door) turn it to the camera, as a photographer would
import json as _j
for o in [x for x in bpy.data.objects if x.get('tw') is not None]:     # live objects only (some of obs were removed)
  tw_ = o.get('tw')
  if isinstance(tw_, str) and 'front_az' in tw_ and o.parent is None:
    want = math.atan2(math.sin(az), -math.cos(az))   # importer roots use quaternions: rotate the world matrix
    if '"building"' in tw_: want += math.radians(float(os.environ.get('FRONT_TURN', '15')))   # three-quarter view, as photographed
    o.matrix_world = mathutils.Matrix.Translation(c) @ mathutils.Matrix.Rotation(want - _j.loads(tw_)['front_az'], 4, 'Z') @ mathutils.Matrix.Translation(-c) @ o.matrix_world
    bpy.context.view_layer.update()
BUILDING = any(isinstance(o.get('tw'), str) and '"building"' in o.get('tw') for o in bpy.data.objects)
cam.location = c + mathutils.Vector((-math.cos(az), math.sin(az), 0)) * dist * 0.93 + mathutils.Vector((0, 0, dist * 0.38))
if BUILDING:   # buildings are photographed by a person standing on the ground: eye height, a little to the side
  cam.location = c + mathutils.Vector((-math.cos(az), math.sin(az), 0)) * dist; cam.location.z = lo.z + 1.65
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
# Fill the frame the way the reference photos do (10 Dec: real-scan controls failed the photo bar because the object
# sat small in a big flat backdrop: contrast z -3.7). Project the mesh, aim at its projected centre, pull in until the
# object spans FILL of the frame, and give the frame the object's own aspect (clamped to 3:4 .. 4:3).
from bpy_extras.object_utils import world_to_camera_view as w2c
FILL = float(os.environ.get('FILL', '0.86')); bpy.context.view_layer.update()
if BUILDING and 'FILL' not in os.environ: FILL = 0.62     # buildings are photographed with their setting around them
ms = [o for o in bpy.data.objects if o.type == 'MESH' and o != g]
P3 = [o.matrix_world @ v.co for o in ms for v in list(o.data.vertices)[::max(1, len(o.data.vertices) // 4000)]]
for it in range(7):
  bpy.context.view_layer.update(); q = [w2c(sc, cam, p_) for p_ in P3]
  u0, u1 = min(x.x for x in q), max(x.x for x in q); v0, v1 = min(x.y for x in q), max(x.y for x in q)
  aspect = sc.render.resolution_x / sc.render.resolution_y
  wpx, hpx = (u1 - u0) * aspect, (v1 - v0)       # extents in units of frame height
  if it == 0:
    a_ = min(4 / 3, max(3 / 4, wpx / max(hpx, 1e-6)))
    sc.render.resolution_x, sc.render.resolution_y = (RES, int(RES / a_)) if a_ >= 1 else (int(RES * a_), RES)
    continue
  # aim at the projected centre, then scale distance so the larger relative extent hits FILL
  k = max((u1 - u0), (v1 - v0)) / FILL
  tgt = c; off = cam.location - tgt; cam.location = tgt + off * k
  if BUILDING: cam.location.z = lo.z + 1.65
  cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
  # shift the lens so the object's projected centre sits mid-frame
  cam.data.shift_x += (u0 + u1 - 1) * 0.5 * min(1, aspect) ; cam.data.shift_y += (v0 + v1 - 1) * 0.5 * min(1, 1 / aspect)
print('FRAME', sc.render.resolution_x, sc.render.resolution_y, round(u1 - u0, 2), round(v1 - v0, 2))
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (c - cam.location).length; cam.data.dof.aperture_fstop = 4.0
# setting: photos of buildings and big outdoor things show them among trees, not on an empty plane (10 Dec photo bar:
# roundhouses read low-saturation and atypical). FIELD_TREES = folder of our own pipeline trees (scatter *_bl.glb);
# they stand behind the subject, after framing, so they never change the framing.
FT = os.environ.get('FIELD_TREES', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'assets', 'scatter_bl'))
if FT != 'none' and not STUDIO and os.path.isdir(FT):
  import random, glob
  rng = random.Random(7); fs = sorted(f for pat in os.environ.get('FIELD_TREES_GLOB', 'island_tree_*_bl.glb,tree_small_*_bl.glb').split(',') for f in glob.glob(os.path.join(FT, pat)))
  fwd = (c - cam.location); fwd.z = 0; fwd.normalize(); sd_ = mathutils.Vector((-fwd.y, fwd.x, 0))
  for k_ in range(int(os.environ.get('FIELD_TREE_N', '7'))):
    if not fs: break
    b_ = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=rng.choice(fs)); new_ = [o for o in set(bpy.data.objects) - b_]
    for o in new_:                                   # LOD0 only
      if o.type == 'MESH' and '_LOD' in o.name and not o.name.endswith('LOD0'): bpy.data.objects.remove(o)
    roots = [o for o in set(bpy.data.objects) - b_ if o.parent is None]
    pos = c + fwd * (size * rng.uniform(0.8, 2.2) + 3) + sd_ * rng.uniform(-0.75, 0.75) * (size + 4); pos.z = lo.z
    sc_ = rng.uniform(1.6, 2.6) * max(1.0, size / 8)      # grown trees stand well above a house
    for o in roots: o.location = o.location + pos; o.rotation_mode = 'XYZ'; o.rotation_euler.z += rng.uniform(0, 6.28); o.scale = o.scale * sc_
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('PROP_SHOT_DONE')
