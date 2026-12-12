# Materials quality render: each texture set on a 3 x 3 m ground patch (tiled twice, so seams and repetition
# show), lit by a real captured sky from the sky pipeline (env_<time>.hdr + its measured sun), camera at a
# player's eye height looking 30 degrees down. Output: <OUT>/mat_<id>.png
#   blender -b -P qa_render.py -- TEX_DIR SKY_DIR OUT_DIR [time]
import bpy, sys, os, math, json, glob
a = sys.argv[sys.argv.index('--') + 1:]; TEX, SKY, OUT = a[:3]; T = a[3] if len(a) > 3 else 'afternoon'
os.makedirs(OUT, exist_ok=True)
sky = json.load(open(os.path.join(SKY, 'sky.json')))['times'][T]
ids = sorted({os.path.basename(p)[:-7] for p in glob.glob(TEX + '/*_d.webp')})
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 768, 512
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(SKY, 'env_%s.hdr' % T))
nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.color = sky['sun_rgb']; sun.data.energy = min(6.0, 0.02 * sky['sun_strength'] ** 0.5 + 2.5); sun.data.angle = math.radians(1)
el, az = math.radians(sky['sun_elevation_deg']), math.radians(sky['sun_azimuth_deg'])
sun.rotation_euler = (math.pi / 2 - el, 0, az)
bpy.ops.mesh.primitive_plane_add(size=3); pl = bpy.context.object
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 28; cam.location = (0, -2.6, 1.6); cam.rotation_euler = (math.radians(58), 0, 0)
for i in ids:
  m = bpy.data.materials.new(i); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
  uv = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 2, 1); L.new(uv.outputs['UV'], mp.inputs[0])
  def tex(k, data):
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, '%s_%s.webp' % (i, k)))
    if data: t.image.colorspace_settings.name = 'Non-Color'
    L.new(mp.outputs[0], t.inputs[0]); return t
  L.new(tex('d', False).outputs[0], b.inputs['Base Color'])
  arm = tex('arm', True); sp = n.new('ShaderNodeSeparateColor'); L.new(arm.outputs[0], sp.inputs[0])
  L.new(sp.outputs[1], b.inputs['Roughness']); L.new(sp.outputs[2], b.inputs['Metallic'])
  nm = n.new('ShaderNodeNormalMap'); L.new(tex('n', True).outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
  pl.data.materials.clear(); pl.data.materials.append(m)
  sc.render.filepath = os.path.join(OUT, 'mat_%s.png' % i); bpy.ops.render.render(write_still=True)
print('MAT_QA_DONE', len(ids))
