# Offline design-review shot for outdoor era I camp items (CPU Cycles, no downloads): the item on the camp ground
# (public/tex/pbr forest_ground_04, the game's own), lit by the game's own sky (public/sky env_*.hdr). Judges shape,
# proportion, how things sit together and the lit / unlit states. NOT a gate: photo_ref / colour / paste stay pod gates.
#   blender -b -P camp_shot.py -- ITEM_bl.glb OUT.png [VIEW] [STATE] [RES] [SAMPLES] [SKY]
#   VIEW = three_q | front | top | close ; STATE = '' | on   (on: fire / emitters lit, dusk sky)
import bpy, sys, os, json, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]
VIEW = A[2] if len(A) > 2 else 'three_q'; STATE = A[3] if len(A) > 3 else ''; RES = int(A[4]) if len(A) > 4 else 900; SPP = int(A[5]) if len(A) > 5 else 64
SKY = A[6] if len(A) > 6 else ('dusk' if STATE == 'on' else 'late_afternoon')
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=IN); obs = list(sc.objects)
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else {}
for o in obs:
  if o.type == 'MESH' and ('_LOD1' in o.name or '_LOD2' in o.name): o.hide_render = True
lit = STATE == 'on'
for o in obs:   # flames ('_stream' emitters) show only when lit, as in the game
  if o.type == 'MESH' and '_stream' in o.name and not lit: o.hide_render = True
  if not lit and o.type == 'MESH':
    for sl in o.material_slots:
      m = sl.material
      if m and m.use_nodes and 'emissive' in m.name and 'coal' not in m.name:
        for n_ in m.node_tree.nodes:
          if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Emission Strength'].default_value = 0.0
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in obs if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); ctr = (lo + hi) / 2; dims = hi - lo
# ground: the game's camp ground scan, 2 m tiles
bpy.ops.mesh.primitive_plane_add(size=max(12, dims.length * 6), location=(ctr.x, ctr.y, 0)); g = bpy.context.object
m = bpy.data.materials.new('ground'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.5, 0.5, 0.5); nt.links.new(tc.outputs['Object'], mp.inputs[0])
for k, sock in (('d', 'Base Color'), ('n', None)):
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(ROOT, 'public/tex/pbr/forest_ground_04_%s.webp' % k)); nt.links.new(mp.outputs[0], t.inputs[0])
  if sock: nt.links.new(t.outputs[0], bs.inputs[sock])
  else:
    t.image.colorspace_settings.name = 'Non-Color'; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
bs.inputs['Roughness'].default_value = 0.9; bs.inputs['Specular IOR Level'].default_value = 0.2; g.data.materials.append(m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; et = w.node_tree.nodes.new('ShaderNodeTexEnvironment')
et.image = bpy.data.images.load(os.path.join(ROOT, 'public/sky/env_%s.hdr' % SKY)); w.node_tree.links.new(et.outputs[0], w.node_tree.nodes['Background'].inputs[0])
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35 if lit else 1.0
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 0.6 if lit else 3.5; sun.rotation_euler = (math.radians(55), 0, math.radians(-35)); sun.data.angle = math.radians(2)
if lit:   # the fire's own light (the game spawns it from the tw light node)
  for o in obs:
    t_ = tw(o)
    if t_.get('use') == 'light':
      L = bpy.data.objects.new('firelight', bpy.data.lights.new('firelight', 'POINT')); sc.collection.objects.link(L); L.location = o.matrix_world.translation
      L.data.energy = t_.get('lumen', 1000) / 683 * 40; L.data.color = (1.0, 0.55, 0.25); L.data.shadow_soft_size = 0.15
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50; cam.data.clip_start = 0.01
R = max(dims.x, dims.y, dims.z * 1.6)
if VIEW == 'top': d = Vector((0.0, -0.15, 1.0))
elif VIEW == 'front': d = Vector((0.0, -1.0, 0.35))
elif VIEW == 'close': d = Vector((0.45, -0.8, 0.55)); R *= 0.55
else: d = Vector((0.75, -1.0, 0.62))
d.normalize(); cam.location = ctr + d * R * 1.9; cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 0.7); sc.view_settings.view_transform = 'AgX'; sc.render.filepath = OUT
bpy.ops.render.render(write_still=True); print('SHOT', OUT)
