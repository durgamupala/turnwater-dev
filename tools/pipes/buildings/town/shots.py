# Distance shots of a town building in Blender Cycles (town round): the views the player really gets - street 2-10 m,
# a car's eye, the fields ~50 m out and up, and looking out from the lookout - that the hall audit's fixed framing
# can't give for a 34 m tower.
#   python3 shots.py -- IN.glb OUTDIR [SIZE] [SAMPLES] [names,...]
import bpy, sys, os, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; G, OUT = A[0], A[1]; S = int(A[2]) if len(A) > 2 else 640; SPP = int(A[3]) if len(A) > 3 else 24
ONLY = A[4].split(',') if len(A) > 4 else None
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=G)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_x = sc.render.resolution_y = S; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.9
sc.cycles.max_bounces = 4
# ground: a street of setts at the street level, grass beyond
zst = min((o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' for c in o.bound_box)
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, zst - 0.002)); gp = bpy.context.object
gm = bpy.data.materials.new('ground'); gm.use_nodes = True; b = gm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.11, 0.1, 0.085, 1); b.inputs['Roughness'].default_value = 0.95; gp.data.materials.append(gm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
try: sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(220)
except Exception: pass
nt.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.35
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.2; sun.data.angle = math.radians(1.0); sun.rotation_euler = (math.radians(58), 0, math.radians(40))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
look = next((o for o in sc.objects if o.name == 'lookout'), None)
L = look.matrix_world.translation if look else Vector((0, 2.4, 25.5))
VIEWS = {   # name: (camera position, target, lens mm)
  'street_door_3m': ((0.9, -6.0, 1.1), (0.0, -2.8, 1.3), 24),
  'street_door_2m': ((0.5, -4.9, 1.55), (-0.1, -2.8, 0.6), 30),
  'street_8m_up': ((-5.5, -8.5, 1.6), (0, 0, 9.0), 18),
  'car_30m': ((18, -25, 1.3), (0, 0, 14), 28),
  'fields_50m_up': ((-40, 60, 35), (0, 0, 18), 35),
  'fields_80m': ((70, -55, 22), (0, 0, 17), 50),
  'belfry_close': ((4.5, -9.5, 22.8), (0, -2.8, 21.6), 35),
  'lookout_out': (tuple(L), tuple(L + Vector((0.6, 6, -2.2))), 22),
  'lookout_rail': (tuple(L + Vector((-0.8, -0.3, 0))), tuple(L + Vector((1.2, 1.0, -1.1))), 18),
  'spire_from_walk': (tuple(L + Vector((-0.6, 0.2, 0))), (0, 0, L.z + 4.5), 18),
  'room_in': ((0.0, -1.4, 1.6), (0.6, 1.5, 1.2), 16),
  'clock_close': ((2.5, -9.0, 17.7), (0, -2.8, 17.7), 35),
}
lamp = bpy.data.objects.new('lamp', bpy.data.lights.new('lamp', 'POINT')); sc.collection.objects.link(lamp); lamp.data.energy = 0
for n, (p, t, lens) in VIEWS.items():
  lamp.data.energy = 150 if n == 'room_in' else 0; lamp.location = (0.0, -0.6, 2.6)   # a lantern for the ground room
  if ONLY and n not in ONLY: continue
  cam.location = p; d = Vector(t) - Vector(p); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = 0.05
  sc.render.filepath = os.path.join(OUT, n + '.jpg'); sc.render.image_settings.file_format = 'JPEG'
  bpy.ops.render.render(write_still=True); print('SHOT', n, flush=True)
