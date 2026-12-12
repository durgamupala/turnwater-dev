# Invention pipeline, step 2a (Blender): the engine's form as a plain clay blockout at its exact size, rendered the way
# the concept photos are framed. The concept photo is then painted OVER this (image-to-image), so the photo, and the 3D
# made from it, keep the engine's proportions instead of whatever an image model thinks the words mean.
#   blender -b -P blockout.py -- ITEM.json OUT.png
import bpy, sys, json, math, bmesh, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; it = json.load(open(a[0])); OUT = a[1]; F = it['fit']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x = sc.render.resolution_y = 1024
sc.view_settings.view_transform = 'AgX'
clay = bpy.data.materials.new('clay'); clay.use_nodes = True; b = clay.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.16, 0.11, 0.07, 1); b.inputs['Roughness'].default_value = 0.8
parts = []
def add(o): o.data.materials.append(clay); parts.append(o); return o
D, L = F['diameter_m'], F['length_m']; R = D / 2
def solid_share(objs):
  v = 0.0
  for o in objs:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); v += abs(bm.calc_volume()); bm.free()
  return v / (math.pi * R * R * L)
if F['form'] == 'wheelset':
  prof = it['engine']['rolling']['radius_profile_m']; rmax = max(prof); live = [r for r in prof if r > 0]
  hub_r = min(live); cell = L / max(1, len([r for r in prof if r > 0]))
  hub_len = max(cell, sum(cell for r in prof if 0 < r < 0.5 * rmax)); wt = (L - hub_len) / 2
  def build(bar):
    for o in list(parts): bpy.data.objects.remove(o)
    parts.clear()
    for s in (-1, 1):
      xc = s * (L / 2 - wt / 2)
      for fx in (xc - wt / 2 + bar / 2, xc + wt / 2 - bar / 2):         # each wheel is a cage: a hoop and crossed slats on both faces
        bpy.ops.mesh.primitive_torus_add(major_radius=R - bar / 2, minor_radius=bar / 2, major_segments=64, minor_segments=10, location=(fx, 0, R), rotation=(0, math.pi / 2, 0)); add(bpy.context.object)
        for k in (-1, 0, 1):
          for ang in (0, math.pi / 2):
            h = 2 * math.sqrt(max(0, (R - bar) ** 2 - (k * R * 0.5) ** 2))
            bpy.ops.mesh.primitive_cube_add(size=1, location=(fx, 0, R)); c = add(bpy.context.object)
            c.scale = (bar * 0.8, bar * 0.9, h); c.rotation_euler = (ang, 0, 0)
            off = mathutils.Vector((0, k * R * 0.5, 0)); off.rotate(mathutils.Euler((ang, 0, 0))); c.location += off
      for q in range(10):                                               # axial bars round the rim join the two faces
        t = q / 10 * 2 * math.pi
        bpy.ops.mesh.primitive_cylinder_add(radius=bar / 2, depth=wt, location=(xc, math.cos(t) * (R - bar / 2), R + math.sin(t) * (R - bar / 2)), rotation=(0, math.pi / 2, 0)); add(bpy.context.object)
    bpy.ops.mesh.primitive_cylinder_add(radius=hub_r, depth=L * 0.98, location=(0, 0, R), rotation=(0, math.pi / 2, 0)); add(bpy.context.object)
    bpy.context.view_layer.update(); return solid_share(parts)
  bar = 0.04
  for _ in range(12):   # slat/rim thickness so the wood share matches the engine's (it measured how much wood there is)
    s = build(bar); bar *= (F['solid_share'] / max(s, 1e-3)) ** 0.5; bar = min(max(bar, 0.012), R * 0.4)
  s = build(bar); print('BLOCKOUT solid %.3f (engine %.3f) bar %.3f' % (s, F['solid_share'], bar))
else:
  bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=L, location=(0, 0, R), rotation=(0, math.pi / 2, 0)); add(bpy.context.object)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.75, 0.76, 1)
bpy.ops.mesh.primitive_plane_add(size=50); g = bpy.context.object; gm = bpy.data.materials.new('bg'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.7, 0.7, 0.71, 1); g.data.materials.append(gm)
for loc, e in (((2, -2, 3), 110), ((-2, -1, 2), 45)):
  l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = 2; l.location = loc
  l.rotation_euler = (mathutils.Vector((0, 0, R)) - l.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
size = max(D, L); dist = size / (2 * math.tan(math.radians(39.6) / 2)) / 0.62
az = math.radians(35); cam.location = (math.sin(az) * dist * 0.9, -math.cos(az) * dist * 0.9, R + dist * 0.42)
cam.rotation_euler = (mathutils.Vector((0, 0, R)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('BLOCKOUT_DONE')
