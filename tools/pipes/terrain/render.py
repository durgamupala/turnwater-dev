# Aerial check render of a terrain region: displaced grid from height.png, ground shader from layers.png
# (same layer textures as the camp), sky light from the sky pipeline.   blender -b -P render.py -- TERRAIN_DIR TEX SKY OUT
import bpy, sys, os, json, math
a = sys.argv[sys.argv.index('--') + 1:]; D, TEX, SKY, OUT = a[:4]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
  pr = bpy.context.preferences.addons['cycles'].preferences
  for t in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = t; pr.get_devices(); break
    except Exception: pass
  for dv in pr.devices: dv.use = True
  sc.cycles.device = 'GPU'
except Exception: pass
sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
T = json.load(open(os.path.join(D, 'terrain.json'))); size = T['size_km'] * 1000; rng = T['height_max_m'] - T['height_min_m']
sky = json.load(open(os.path.join(SKY, 'sky.json')))['times']['late_afternoon']
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(SKY, 'env_late_afternoon.hdr'))
nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import light as LGT; print('LIGHT', LGT.setup(bpy, sc, sky, sun))
sun.rotation_euler = (math.radians(90 - 22), 0, math.radians(sky['sun_azimuth_deg'] + sky.get('yaw_deg', 0)))
bpy.ops.mesh.primitive_grid_add(x_subdivisions=1024, y_subdivisions=1024, size=size, calc_uvs=True); g = bpy.context.object
hi = bpy.data.images.load(os.path.join(D, 'height.png')); hi.colorspace_settings.name = 'Non-Color'
tx = bpy.data.textures.new('h', 'IMAGE'); tx.image = hi; tx.extension = 'EXTEND'
m = g.modifiers.new('d', 'DISPLACE'); m.texture = tx; m.texture_coords = 'UV'; m.strength = rng; m.mid_level = 0
bpy.ops.object.shade_smooth()
mt = bpy.data.materials.new('t'); mt.use_nodes = True; n = mt.node_tree.nodes; L = mt.node_tree.links; b = n['Principled BSDF']
uv = n.new('ShaderNodeTexCoord'); li = n.new('ShaderNodeTexImage'); li.image = bpy.data.images.load(os.path.join(D, 'layers.png')); li.image.colorspace_settings.name = 'Non-Color'; li.image.alpha_mode = 'CHANNEL_PACKED'   # 4 weights, not colour+alpha: straight alpha would zero RGB where rock=0
L.new(uv.outputs['UV'], li.inputs[0]); sp = n.new('ShaderNodeSeparateColor'); L.new(li.outputs['Color'], sp.inputs[0])
wts = [sp.outputs[0], sp.outputs[1], sp.outputs[2], li.outputs['Alpha']]
rep = size / 4.0
def tex(i):
  mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (rep, rep, 1); L.new(uv.outputs['UV'], mp.inputs[0])
  t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, i + '_d.webp'), check_existing=True); L.new(mp.outputs[0], t.inputs[0]); return t.outputs['Color']
cur = tex('forest_ground_04')
for wv, i in zip(wts, ['leafy_grass', 'sparse_grass', 'brown_mud_02', 'rocky_terrain_02']):
  mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(wv, mx.inputs['Factor']); L.new(cur, mx.inputs[6]); L.new(tex(i), mx.inputs[7]); cur = mx.outputs[2]
nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 18; nz.inputs['Detail'].default_value = 6; L.new(uv.outputs['UV'], nz.inputs['Vector'])
mv = n.new('ShaderNodeMapRange'); mv.inputs[3].default_value = 0.75; mv.inputs[4].default_value = 1.2; L.new(nz.outputs['Fac'], mv.inputs[0])
mm = n.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1.0; L.new(cur, mm.inputs[6]); L.new(mv.outputs[0], mm.inputs[7]); cur = mm.outputs[2]
L.new(cur, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.9; g.data.materials.append(mt)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 28; cam.data.clip_end = size * 3
import mathutils
# like an aerial photo from a light aircraft: ~1.2 km above the ground, looking ~35 degrees down across the region
cam.location = (-size * 0.42, -size * 0.42, T['height_max_m'] - T['height_min_m'] + 1200)
cam.rotation_euler = (mathutils.Vector((size * 0.1, size * 0.1, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('TERRAIN_RENDER_DONE')
