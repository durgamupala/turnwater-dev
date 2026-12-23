#!/usr/bin/env python3
"""Quick look renders for field_gun.py output (Cycles CPU, grass-brown ground, low sun + sky).
  python3 vehicles/gun_shot.py OUT_PREFIX A.glb [B.glb ...]   ->  OUT_PREFIX_{near,side,top50,top50z}.png
Items are laid out along X 4 m apart (gun, limber) the way they stand in the field. top50 = 50 m up at 60 deg elevation
with a 35 mm lens on a 768 px frame (the game's battle camera); top50z = the same crop enlarged 3x for judging."""
import sys, os, math, bpy
from mathutils import Vector
pre, files = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else sys.argv[1], sys.argv[2:]
if '--' in sys.argv: files = sys.argv[sys.argv.index('--') + 2:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for i, f in enumerate(files):
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f)
  for o in set(bpy.data.objects) - before:
    if o.parent is None: o.location.x += i * 4.0 - (len(files) - 1) * 2.0; o.rotation_euler.z += (0.0 if i == 0 else 0.0)
LOD = os.environ.get('LOD', 'hide')   # hide: near meshes only; only: the far LOD in place of the near gun
import os
for r in [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']:
  far = r.name.endswith('_lod')
  if (far and LOD == 'hide') or (LOD == 'only' and not far and r.name + '_lod' in bpy.data.objects):
    for o in [r] + list(r.children_recursive): o.hide_render = True
bpy.ops.mesh.primitive_plane_add(size=400); g = bpy.context.object; m = bpy.data.materials.new('ground'); m.use_nodes = True
b = m.node_tree.nodes['Principled BSDF']; nz = m.node_tree.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6
cr = m.node_tree.nodes.new('ShaderNodeValToRGB'); import os
GR = {'grass': ((0.035, 0.065, 0.018, 1), (0.075, 0.105, 0.035, 1)), 'earth': ((0.10, 0.065, 0.035, 1), (0.17, 0.115, 0.07, 1))}.get(os.environ.get('GROUND', 'grass'))
cr.color_ramp.elements[0].color = GR[0]; cr.color_ramp.elements[1].color = GR[1]
m.node_tree.links.new(nz.outputs[0], cr.inputs[0]); m.node_tree.links.new(cr.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.95; g.data.materials.append(m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.42, 0.55, 0.75, 1); bg.inputs[1].default_value = 0.9
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.0; s.data.color = (1.0, 0.93, 0.82); s.rotation_euler = (math.radians(58), 0, math.radians(220)); s.data.angle = math.radians(2)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.device = 'CPU'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.3
sc.render.resolution_x = sc.render.resolution_y = 768
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def shot(name, az, el, dist, tgt=(0, 0, 0.7), lens=35, res=768):
  t = Vector(tgt); d = Vector((math.cos(math.radians(el)) * math.sin(math.radians(az)), -math.cos(math.radians(el)) * math.cos(math.radians(az)), math.sin(math.radians(el))))
  cam.location = t + d * dist; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
  sc.render.resolution_x = sc.render.resolution_y = res; sc.render.filepath = pre + '_' + name + '.png'; bpy.ops.render.render(write_still=True)
ONLY = os.environ.get('SHOTS', '').split(',') if os.environ.get('SHOTS') else None
_shot = shot
def shot(name, *a, **k):
  if ONLY is None or name in ONLY: _shot(name, *a, **k)
shot('near', 30, 14, 10.0)
shot('side', 120, 10, 9.0)
shot('top50', 20, 60, 57.7, lens=35)
shot('top50z', 20, 60, 57.7, lens=105)
shot('detail', 330, 22, 4.2, tgt=(-2, 0.3, 0.8), lens=35)
shot('rear', 160, 24, 4.0, tgt=(-2, 1.2, 0.7), lens=35)
shot('limber', 220, 22, 4.5, tgt=(2, -0.4, 0.9), lens=35)
