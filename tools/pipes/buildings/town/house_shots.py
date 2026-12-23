# Distance shots of a town house in Blender Cycles (town round): what the player gets - the door at 2 m, the street
# front at 10 m, a car's eye (1.3 m) passing, a corner, and the clock-tower / fields view 35-50 m up - then one sheet.
#   python3 house_shots.py -- IN.glb OUT.jpg [SIZE] [SAMPLES] [names,...]
import bpy, sys, os, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; G, OUT = A[0], A[1]; S = int(A[2]) if len(A) > 2 else 480; SPP = int(A[3]) if len(A) > 3 else 16
ONLY = A[4].split(',') if len(A) > 4 and A[4] else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=G)
for m in bpy.data.materials:   # COLOR_0 multiplies the base colour (as three.js does); Blender's importer leaves it out
  if not m.use_nodes: continue
  nt_ = m.node_tree; bs_ = next((n for n in nt_.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if not bs_ or not bs_.inputs['Base Color'].links: continue
  src = bs_.inputs['Base Color'].links[0].from_socket; vc = nt_.nodes.new('ShaderNodeVertexColor')
  mx = nt_.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  nt_.links.new(src, mx.inputs['A']); nt_.links.new(vc.outputs['Color'], mx.inputs['B']); nt_.links.new(mx.outputs['Result'], bs_.inputs['Base Color'])
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_x = sc.render.resolution_y = S; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.6
sc.cycles.max_bounces = 3; sc.render.threads = int(os.environ.get('THREADS', '3'))
root = next(o for o in sc.objects if o.get('tw') and 'street_z_m' in json.loads(o['tw']))
T = json.loads(root['tw']); zst = T['street_z_m']; W_, D_ = T['footprint_m']; zr = T['ridge_z_m']
# street: setts at the street level in front, a pavement strip, grass behind
bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, zst - 0.002)); gp = bpy.context.object
gm = bpy.data.materials.new('ground'); gm.use_nodes = True; b = gm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.09, 0.085, 0.075, 1); b.inputs['Roughness'].default_value = 0.9; gp.data.materials.append(gm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
try: sky.sun_elevation = math.radians(30); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.3
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.data.angle = math.radians(1.0); sun.rotation_euler = (math.radians(55), 0, math.radians(-35))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
dr = next((o for o in sc.objects if o.name == 'use_enter'), None)
dp = dr.matrix_world.translation.copy() if dr else Vector((0, -D_ / 2, 1))
hy = -D_ / 2
_rid = next((o.name for o in sc.objects if o.name.startswith('town_house_')), 'town_house_a')[11:12]
WX = -0.9 if _rid == 'c' else dp.x + 2.6   # c: the shop's display window (its door is at the right end)
UX, UZ = {'a': 0.0, 'b': 1.2, 'c': 0.0, 'd': 0.0, 'e': 1.3, 'f': 0.0}.get(_rid, 0.0), {'a': 4.6, 'b': 4.9, 'c': 5.05, 'd': 4.7, 'e': 4.5, 'f': 4.8}.get(_rid, 4.7)
VIEWS = {   # name: (camera position, target, lens mm)
  'door_2m': ((dp.x + 0.6, hy - 2.0, 1.6), (dp.x, hy, 1.2), 28),
  'window_2m': ((WX - 0.2, hy - 1.8, 1.65), (WX, hy, 1.4), 30),
  'street_10m': ((2.0, hy - 10.0, 1.7), (0, hy, zr * 0.5), 24),
  'car_7m': ((-W_ / 2 - 3.5, hy - 7.0, 1.3), (0.5, hy, 3.0), 24),
  'corner_8m': ((W_ / 2 + 6.0, hy - 6.5, 1.7), (0, 0, zr * 0.45), 26),
  'up_35m': ((-24, -30, 35), (0, 0, zr * 0.5), 50),
  'eaves_5m_up': ((2.5, hy - 4.5, zr * 0.75), (0, hy + 0.5, zr * 0.82), 24),
  'back_12m': ((-4, D_ / 2 + 12, 3.5), (0, 0, zr * 0.45), 28),
  'upper_win_2m': ((UX + 0.5, hy - 2.0, UZ + 0.1), (UX, hy, UZ), 32),   # an upstairs window from 2 m (a window across a narrow street)
  'room_in': ((dp.x + 0.3, hy + 0.9, 1.6), (dp.x + 1.5, D_ / 2, 1.0), 16),
  'nogl_window': ((WX - 0.2, hy - 1.8, 1.65), (WX, hy, 1.4), 30),
}
for n, (p, t, lens) in VIEWS.items():
  if ONLY and n not in ONLY: continue
  for o in sc.objects:
    if o.type == 'MESH' and 'glass' in o.name: o.hide_render = n.startswith('nogl')
  cam.location = p; d = Vector(t) - Vector(p); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = 0.05
  sc.render.filepath = os.path.join(os.path.dirname(OUT), '_shot_' + n + '.jpg'); sc.render.image_settings.file_format = 'JPEG'
  bpy.ops.render.render(write_still=True); print('SHOT', n, flush=True)
from PIL import Image, ImageDraw
names = [n for n in VIEWS if not ONLY or n in ONLY]; cols = 4 if len(names) > 4 else len(names); rows = (len(names) + cols - 1) // cols
sheet = Image.new('RGB', (cols * S, rows * S), 'black'); d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
  im = Image.open(os.path.join(os.path.dirname(OUT), '_shot_' + n + '.jpg')); x, y = (i % cols) * S, (i // cols) * S; sheet.paste(im, (x, y)); d.text((x + 6, y + 6), n, fill=(255, 255, 0))
sheet.save(OUT, quality=90); print('SHEET', OUT)
