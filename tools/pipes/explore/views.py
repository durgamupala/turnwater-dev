"""Quick looks at a building from many cameras: python views.py IN(.glb|.blend) OUTDIR CAMS.json [px] [spp] [back]
CAMS: {name: [ex,ey,ez, tx,ty,tz, lens]} in Blender metres. `back` paints faces seen from behind bright red."""
import json, os, sys, math
import bpy
from mathutils import Vector
src, out, cams = sys.argv[1:4]; px = int(sys.argv[4]) if len(sys.argv) > 4 else 640; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 16; back = 'back' in sys.argv
if src.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=src)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.name.startswith('col_'): bpy.data.objects.remove(o)
if back:
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith('glass'): continue
        nt = m.node_tree; o = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not o or not o.inputs[0].links: continue
        a = o.inputs[0].links[0].from_socket; g = nt.nodes.new('ShaderNodeNewGeometry'); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 0, 0, 1); x = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(g.outputs['Backfacing'], x.inputs[0]); nt.links.new(a, x.inputs[1]); nt.links.new(e.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0])
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_denoising = True; c.max_bounces = 6; c.transparent_max_bounces = 8
if os.environ.get('TH'): sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ['TH'])
if not sc.world: sc.world = bpy.data.worlds.new('w')
if 'Sun' not in bpy.data.objects:
    w = sc.world; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .74, .95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.2
    s = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(s); s.data.energy = 5; s.data.angle = .012; s.data.color = (1, .87, .68); s.rotation_euler = (math.radians(-52), 0, math.radians(-20))
    GZ = float(os.environ.get('GZ', -.13)); g = bpy.data.meshes.new('gr'); g.from_pydata([(-600, -600, GZ), (600, -600, GZ), (600, 600, GZ), (-600, 600, GZ)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new('gr', g); sc.collection.objects.link(go)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .03; os.makedirs(out, exist_ok=True)
for n, v in json.load(open(cams)).items():
    cam.location = v[:3]; cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v[6] if len(v) > 6 else 20; sc.view_settings.exposure = v[7] if len(v) > 7 else 0
    sc.render.resolution_x = px; sc.render.resolution_y = px * 3 // 4; sc.render.filepath = f'{out}/{n}.jpg'; bpy.ops.render.render(write_still=True)
