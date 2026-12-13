# Body + its hair in one glb, for shots that take one body file (wear/dress_shot.sh: 13 Dec dressed D was bald).
# Hair meshes are bound to the body's Head bone (spring chains dropped: a still/idle look only, not for the game).
#   blender -b -P with_hair.py -- BODY_bl.glb HAIR_bl.glb OUT_bl.glb
import bpy, sys
A = sys.argv[sys.argv.index('--') + 1:]; BODY, HAIR, OUT = A[:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=BODY); mine = set(bpy.data.objects)
arm = [o for o in mine if o.type == 'ARMATURE'][0]
bpy.ops.import_scene.gltf(filepath=HAIR); new = [o for o in bpy.data.objects if o not in mine]
for o in [o for o in list(mine) if o.type == 'MESH' and len(o.data.vertices) < 200]: mine.discard(o); bpy.data.objects.remove(o, do_unlink=True)   # stray Cube/Icosphere
nb = max(len(o.data.vertices) for o in mine if o.type == 'MESH')
hair = [o for o in new if o.type == 'MESH' and len(o.data.vertices) >= 200 and abs(len(o.data.vertices) - nb) > 0.02 * nb]   # the hair file may carry a copy of the body
n = 0
for o in hair:
  mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
  for m in list(o.modifiers): o.modifiers.remove(m)
  o.vertex_groups.clear(); g = o.vertex_groups.new(name='Head'); g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
  o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted()
  if len(o.data.vertices) > 0.85 * nb:   # wear/make.py + outfit.py take the LARGEST mesh as the body (13 Dec: garments fitted to the hair)
    bpy.context.view_layer.objects.active = o; dm = o.modifiers.new('dec', 'DECIMATE'); dm.ratio = 0.55 * nb / len(o.data.vertices)   # export re-splits seams: leave room
    bpy.ops.object.modifier_apply(modifier=dm.name)
  md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm; n += 1
for o in new:
  if o not in hair: bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_animations=False)
print('WITH_HAIR', OUT, n, 'hair meshes')
