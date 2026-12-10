# Turnwater people: Quaternius Universal Base Characters + Modular Outfits (both CC0) on the shared 65-joint UE-style rig.
# Builds one character: base head (body hidden under clothes is removed), outfit, hair rigged to Head, eyebrows.
#   /tmp/bpyenv/bin/python tools/art/people_q.py -- BASE_DIR OUTFIT_DIR NAME SEX SKIN OUTFIT HAIR TINT OUT.glb [PREVIEW.png]
#   SEX Female|Male, SKIN Dark|Light, OUTFIT e.g. Female_Peasant, HAIR e.g. Hair_Buns or none, TINT hex for cloth or '-', HAIRC hex hair colour
import bpy, sys, os, math
a = sys.argv[sys.argv.index('--') + 1:]
BASE, OUTF, NAME, SEX, SKIN, OUTFIT, HAIR, TINT, HAIRC, OUT = a[:10]
PREV = a[10] if len(a) > 10 else None
UE = os.path.join(BASE, 'Base Characters', 'Godot - UE')
TEX = os.path.join(BASE, 'Base Characters', 'Textures')
HAIRD = os.path.join(BASE, 'Hairstyles', 'Rigged to Head Bone', 'glTF (Godot -Unreal)')
bpy.ops.wm.read_factory_settings(use_empty=True)

def imp(path):
  before = set(bpy.data.objects)
  bpy.ops.import_scene.gltf(filepath=path)
  return [o for o in bpy.data.objects if o not in before]

base = imp(os.path.join(UE, f'Superhero_{SEX}_FullBody.gltf'))
arm = [o for o in base if o.type == 'ARMATURE'][0]
arm.name = NAME
body = [o for o in base if o.type == 'MESH' and any(m and 'Superhero' in m.name for m in o.data.materials)][0]
# keep only head + neck of the body: the outfit covers the rest (no clipping, fewer triangles)
KEEP = ('Head', 'neck_01') + (('foot_l', 'foot_r', 'ball_l', 'ball_r', 'calf_l', 'calf_r', 'calf_twist_01_l', 'calf_twist_01_r', 'calf_twist_02_l', 'calf_twist_02_r') if TINT.startswith('hide') else ())  # era I goes barefoot
keep = {body.vertex_groups[n].index for n in KEEP if n in body.vertex_groups}
import bmesh
bm = bmesh.new(); bm.from_mesh(body.data)
dl = bm.verts.layers.deform.active
kill = [v for v in bm.verts if sum(w for g, w in v[dl].items() if g in keep) < 0.5]
bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(body.data); bm.free()
# skin tone
if SKIN == 'Light':
  for m in body.data.materials:
    for n in m.node_tree.nodes:
      if n.type == 'TEX_IMAGE' and 'BaseColor' in n.image.name or (n.type == 'TEX_IMAGE' and 'Dark' in n.image.name):
        p = os.path.join(TEX, f'T_Superhero_{SEX}_Light_BaseColor.png' if SEX == 'Female' else 'T_Superhero_Male_Ligh.png')
        n.image = bpy.data.images.load(p)

def bind(objs):
  for o in objs:
    if o.type == 'MESH':
      mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
      for md in o.modifiers:
        if md.type == 'ARMATURE': md.object = arm
      if not any(md.type == 'ARMATURE' for md in o.modifiers):
        md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm
  for o in objs:
    if o.type in ('ARMATURE', 'EMPTY'): bpy.data.objects.remove(o)

cloth = imp(os.path.join(OUTF, 'Exports', 'glTF (Godot-Unreal)', 'Outfits', f'{OUTFIT}.gltf'))
if TINT.startswith('hide'):  # no laced boots in year 0
  feet = [o for o in cloth if o.type == 'MESH' and o.name.endswith('_Feet')]
  cloth = [o for o in cloth if o not in feet]
  for o in feet: bpy.data.objects.remove(o)
cloth_mesh = [o for o in cloth if o.type == 'MESH']
if TINT.startswith('hide'):
  # era I: the woven cloth re-dyed as tanned hide and buckskin (tools/art/hide_tex.py makes the texture)
  HIDE = os.environ.get('HIDE_TEX', '/tmp/hide/T_Peasant_BaseColor_hide.png')
  img = bpy.data.images.load(HIDE)
  for o in cloth_mesh:
    for m in o.data.materials:
      if not m or not m.node_tree: continue
      for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and 'BaseColor' in n.image.name and 'Regular' not in n.image.name: n.image = img
elif TINT != '-':
  c = int(TINT, 16); rgb = [((c >> s) & 255) / 255 for s in (16, 8, 0)]
  rgb = [x ** 2.2 for x in rgb]
  for o in cloth_mesh:
    for m in o.data.materials:
      if m and 'Regular' not in m.name and not m.name.endswith('_t'):
        m2 = m.copy(); m2.name = m.name + '_t'
        bsdf = [n for n in m2.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        src = bsdf.inputs['Base Color'].links[0].from_socket if bsdf.inputs['Base Color'].links else None
        mix = m2.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0; mix.inputs[7].default_value = (*rgb, 1)
        if src: m2.node_tree.links.new(src, mix.inputs[6])
        m2.node_tree.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
        for i, s in enumerate(o.data.materials):
          if s == m: o.data.materials[i] = m2
bind(cloth)
if TINT.startswith('hide'):
  # a fur mantle over the shoulders, cut from the tunic itself (so it carries the same skin weights), puffed out and ragged
  src = [o for o in cloth_mesh if o.name.endswith('_Body')][0]
  fur = src.copy(); fur.data = src.data.copy(); fur.name = 'Mantle'; bpy.context.collection.objects.link(fur)
  me = fur.data; zs = [ (fur.matrix_world @ v.co).z for v in me.vertices ]; zt = max(zs)
  bm = bmesh.new(); bm.from_mesh(me)
  cut = zt - 0.5
  from mathutils import noise as N
  wm = fur.matrix_world; iw = wm.inverted()
  kill = [v for v in bm.verts if (wm @ v.co).z < cut + 0.07 * N.noise(v.co * 7.0) + 0.04 * N.noise(v.co * 23.0)]
  bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.normal_update()
  for v in bm.verts:
    w = wm @ v.co; push = 0.03 + 0.018 * (N.noise(v.co * 25.0) + 1)
    v.co = iw @ (w + (wm.to_3x3() @ v.normal).normalized() * push)
  bm.to_mesh(me); bm.free()
  fm = bpy.data.materials.new('fur'); fm.use_nodes = True; nt = fm.node_tree; p = nt.nodes['Principled BSDF']
  ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(os.environ.get('FUR_TEX', os.path.join(os.path.dirname(os.environ.get('HIDE_TEX', '/tmp/hide/x')), 'fur.png'))); nt.links.new(ti.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 1.0
  me.materials.clear(); me.materials.append(fm)
if HAIR != 'none':
  for h in HAIR.split('+'): bind(imp(os.path.join(HAIRD, f'{h}.gltf')))
# hair and brows ship as grey strand maps meant to be tinted
c = int(HAIRC, 16); hrgb = [(((c >> s) & 255) / 255) ** 2.2 for s in (16, 8, 0)]
for m in bpy.data.materials:
  if m.node_tree and 'Hair' in m.name:
    bsdf = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    src = bsdf.inputs['Base Color'].links[0].from_socket if bsdf.inputs['Base Color'].links else None
    mix = m.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0; mix.inputs[7].default_value = (*hrgb, 1)
    if src: m.node_tree.links.new(src, mix.inputs[6])
    m.node_tree.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
# the base already carries eyebrows + eyes
for o in list(bpy.data.objects):
  if o.type == 'MESH': o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_yup=True, export_image_format='AUTO')
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('OK', NAME, 'tris', tris, [o.name for o in bpy.data.objects if o.type == 'MESH'])

if PREV:
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'
  sc.render.resolution_x, sc.render.resolution_y = 720, 1080
  sc.view_settings.view_transform = 'AgX'
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
  w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.7, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
  sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5
  sun.rotation_euler = (math.radians(50), 0, math.radians(35)); sc.collection.objects.link(sun)
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
  cam.data.lens = 50
  close = len(a) > 11 and a[11] == 'face'
  if close: cam.location = (0, -1.1, 1.62); cam.rotation_euler = (math.radians(90), 0, 0)
  else: cam.location = (0, -4.6, 1.0); cam.rotation_euler = (math.radians(89), 0, 0)
  sc.render.filepath = PREV; bpy.ops.render.render(write_still=True)
