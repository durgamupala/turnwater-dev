# Turnwater: the storm diver. A real human body from the open MakeHuman base (MPFB 2, CC0 assets; the tool itself is
# GPL and is not shipped), in a full drysuit with a closed helmet, so no face or skin textures are needed yet.
# Rigged with MPFB's game-engine skeleton and given poses as actions: fall (freefall arch), ride (crouched on a
# moving wave), sit (in the boat), float (treading water). Exported as one skinned glb for three.js.
#   /tmp/bpyenv/bin/python tools/art/diver.py public/models/diver.glb [preview.png]
import bpy, sys, importlib, addon_utils, math, os
from mathutils import Vector, Euler

args = [a for a in sys.argv if a.endswith('.glb') or a.endswith('.png')]
OUT = args[0]; PREVIEW = args[1] if len(args) > 1 else None
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True, persistent=True)
def imp(pkg, key):
  for m in list(sys.modules):
    if m.endswith(pkg): return getattr(importlib.import_module(m), key)
  raise ValueError(pkg)
HS = imp("mpfb.services.humanservice", "HumanService"); TS = imp("mpfb.services.targetservice", "TargetService")
HP = imp("mpfb.entities.objectproperties", "HumanObjectProperties")
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

h = HS.create_human()
for k, v in {"gender": 0.0, "age": 0.45, "muscle": 0.66, "weight": 0.42, "height": 0.6, "proportions": 0.7,
             "african": 0.4, "asian": 0.3, "caucasian": 0.3}.items():
  try: HP.set_value(k, v, entity_reference=h)
  except Exception as e: print("macro", k, e)
TS.reapply_macro_details(h)
HS.add_builtin_rig(h, "game_engine")
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
arm.name = 'diver_rig'; h.name = 'diver_body'

def mat(name, rgb, rough, metal=0.0, coat=0.0, emit=None, es=3.0, trans=0.0):
  m = bpy.data.materials.new(name); m.use_nodes = True
  p = m.node_tree.nodes['Principled BSDF']
  p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
  p.inputs['Coat Weight'].default_value = coat
  if emit: p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = es
  return m

SUIT = mat('suit_neoprene', (0.03, 0.035, 0.04), 0.5, coat=0.35)
PANEL = mat('suit_panel', (0.75, 0.36, 0.06), 0.45, coat=0.3)            # warm amber shoulder and side panels
GLOW = mat('suit_glow', (0.25, 0.72, 0.69), 0.3, emit=(0.25, 0.72, 0.69), es=2.5)
SHELL = mat('helmet_shell', (0.8, 0.8, 0.78), 0.3, coat=0.8)
VISOR = mat('visor', (0.01, 0.015, 0.02), 0.04, metal=0.6, coat=1.0)
STRAP = mat('harness', (0.09, 0.09, 0.1), 0.7)

# Suit: the whole body in matte neoprene, rubber boots; a flotation vest and shorts in rescue amber over the torso
# (made from the body's own surface pushed outwards, so it moves with the skeleton).
SUIT.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.68
SUIT.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.12
BOOT = mat('boots', (0.02, 0.02, 0.022), 0.8)
body = h
# Keep only the skin surface: MakeHuman's helper geometry (tights, skirt, eyes, teeth, joint cubes) goes.
gi = body.vertex_groups['body'].index
import bmesh as _bm0
bm = _bm0.new(); bm.from_mesh(body.data); dl = bm.verts.layers.deform.active
_bm0.ops.delete(bm, geom=[v for v in bm.verts if gi not in v[dl]], context='VERTS'); bm.to_mesh(body.data); bm.free()
for m in list(body.modifiers):
  if m.type == 'MASK': body.modifiers.remove(m)
body.data.materials.clear(); body.data.materials.append(SUIT); body.data.materials.append(BOOT)
zs = [v.co.z for v in body.data.vertices]; z0, z1 = min(zs), max(zs); H = z1 - z0
for f in body.data.polygons:
  f.use_smooth = True
  if (f.center.z - z0) / H < 0.05: f.material_index = 1
def bone_world(name, tail=False):
  b = arm.data.bones[name]; return arm.matrix_world @ (b.tail_local if tail else b.head_local)

def attach(obj, bone):
  obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone
  # keep its world placement: parent inverse is the bone's rest matrix at its tail
  b = arm.data.bones[bone]
  obj.matrix_parent_inverse = (arm.matrix_world @ b.matrix_local @ __import__('mathutils').Matrix.Translation((0, b.length, 0))).inverted()

# Helmet: a shell around the head, a dark visor across the face, a lamp on the brow.
hd, ht = bone_world('head'), bone_world('head', True)
centre = hd + (ht - hd) * 0.36
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=0.128, location=centre)
helmet = bpy.context.object; helmet.name = 'helmet'; helmet.scale = (0.98, 1.08, 1.14); helmet.data.materials.append(SHELL)
bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=0.13, location=centre + Vector((0, -0.012, 0.0)))
visor = bpy.context.object; visor.name = 'visor'; visor.scale = (0.95, 1.07, 0.9); visor.data.materials.append(VISOR)
bpy.ops.object.shade_smooth()
# keep only the front of the visor
import bmesh
bm = bmesh.new(); bm.from_mesh(visor.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -0.04], context='VERTS'); bm.to_mesh(visor.data); bm.free()
bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.03, location=centre + Vector((0, -0.125, 0.085)), rotation=(math.pi / 2, 0, 0))
lamp = bpy.context.object; lamp.name = 'helmet_lamp'; lamp.data.materials.append(GLOW)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.112, location=centre)
inner = bpy.context.object; inner.name = 'helmet_inner'; inner.data.materials.append(VISOR)
for o in (helmet, visor, lamp, inner): attach(o, 'head')

# Backpack (flotation and flare pack) and a chest harness.
s3, s3t = bone_world('spine_03'), bone_world('spine_03', True)
bpy.ops.mesh.primitive_cube_add(size=1, location=s3 + Vector((0, 0.17, 0.02)))
pack = bpy.context.object; pack.name = 'pack'; pack.scale = (0.3, 0.12, 0.4); pack.data.materials.append(STRAP)
bpy.ops.object.transform_apply(scale=True)
bv = pack.modifiers.new('b', 'BEVEL'); bv.width = 0.04; bv.segments = 4
bpy.ops.mesh.primitive_cube_add(size=1, location=s3 + Vector((0, 0.235, 0.12)))
flare = bpy.context.object; flare.name = 'pack_light'; flare.scale = (0.2, 0.01, 0.03); flare.data.materials.append(GLOW)
bpy.ops.object.transform_apply(scale=True)
attach(pack, 'spine_03'); attach(flare, 'spine_03')

def gear(name, size, loc, bone, m, bevel=0.035, rot=(0, 0, 0)):
  bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
  o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True)
  b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 5
  o.data.materials.append(m); bpy.ops.object.shade_smooth(); attach(o, bone); return o

# A real rescue flotation vest: two buoyancy panels on the chest, a collar, side straps, and a belt with a pouch.
s2, s1, pv = bone_world('spine_02'), bone_world('spine_01'), bone_world('pelvis')
for side in (-1, 1):
  top = bone_world('neck_01')
  gear('pack_vest_%d' % side, (0.17, 0.12, 0.31), top + Vector((side * 0.072, -0.095, -0.21)), 'spine_03', PANEL, 0.045)
  gear('pack_vestlow_%d' % side, (0.16, 0.11, 0.15), top + Vector((side * 0.07, -0.08, -0.42)), 'spine_02', PANEL, 0.035)
  gear('pack_strap_%d' % side, (0.03, 0.26, 0.05), s3 + Vector((side * 0.16, 0.02, -0.06)), 'spine_03', STRAP, 0.01)
gear('pack_collar', (0.26, 0.17, 0.06), bone_world('neck_01') + Vector((0, 0.0, -0.03)), 'spine_03', PANEL, 0.028)
gear('pack_belt', (0.36, 0.24, 0.06), pv + Vector((0, 0.0, 0.07)), 'pelvis', STRAP, 0.025)
gear('pack_pouch', (0.12, 0.05, 0.1), pv + Vector((0.1, -0.13, 0.04)), 'pelvis', STRAP, 0.02)
for side, foot in ((1, 'foot_l'), (-1, 'foot_r')):
  f0, f1 = bone_world(foot), bone_world(foot, True)
  mid = (f0 + f1) / 2 + Vector((0, 0, -0.03)); ang = math.atan2((f1 - f0).x, -(f1 - f0).y)
  gear('pack_boot_%s' % foot, (0.092, 0.235, 0.085), mid + Vector((0, -0.02, 0)), foot, BOOT, 0.045, rot=(0, 0, ang))

# ---------------- poses as actions (rotations in each bone's own axes, radians)
POSES = {
  'float': {},
  'fall': {'spine_01': (-0.25, 0, 0), 'spine_02': (-0.2, 0, 0), 'neck_01': (-0.35, 0, 0),
           'upperarm_l': (0.2, 0.0, 1.05), 'upperarm_r': (0.2, 0.0, -1.05), 'lowerarm_l': (0, 0, -0.9), 'lowerarm_r': (0, 0, 0.9),
           'thigh_l': (-0.15, 0, 0.35), 'thigh_r': (-0.15, 0, -0.35), 'calf_l': (1.2, 0, 0), 'calf_r': (1.2, 0, 0)},
  'ride': {'spine_01': (0.35, 0, 0.0), 'spine_02': (0.2, 0.25, 0), 'neck_01': (-0.3, -0.3, 0),
           'upperarm_l': (0.1, 0, 0.9), 'upperarm_r': (-0.3, 0, -0.7), 'lowerarm_l': (0, 0, -0.4), 'lowerarm_r': (0, 0, 0.6),
           'thigh_l': (-0.9, 0, 0.15), 'thigh_r': (-0.4, 0, -0.25), 'calf_l': (1.3, 0, 0), 'calf_r': (0.9, 0, 0)},
  'sit': {'thigh_l': (-1.5, 0, 0.08), 'thigh_r': (-1.5, 0, -0.08), 'calf_l': (1.5, 0, 0), 'calf_r': (1.5, 0, 0),
          'spine_01': (0.15, 0, 0), 'upperarm_l': (0.4, 0, 0.35), 'upperarm_r': (0.4, 0, -0.35), 'lowerarm_l': (0, 0, -1.0), 'lowerarm_r': (0, 0, 1.0)},
}
bpy.context.view_layer.objects.active = arm
arm.animation_data_create()
for pb in arm.pose.bones: pb.rotation_mode = 'XYZ'
for name, rot in POSES.items():
  act = bpy.data.actions.new(name); act.use_fake_user = True
  arm.animation_data.action = act
  for pb in arm.pose.bones:
    pb.rotation_euler = Euler(rot.get(pb.name, (0, 0, 0)))
    pb.keyframe_insert('rotation_euler', frame=1)
    pb.keyframe_insert('rotation_euler', frame=2)
  tr = arm.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 1, act)
arm.animation_data.action = None

if PREVIEW:
  # Contact sheet: each pose rendered with Cycles (CPU), side by side.
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.render.resolution_x, sc.render.resolution_y = 420, 620
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.32, 0.35, 0.4, 1)
  bpy.ops.object.light_add(type='AREA', location=(-1.5, -2.5, 2.8)); L = bpy.context.object; L.data.energy = 400; L.data.size = 2
  L.rotation_euler = (math.radians(55), 0, math.radians(-30))
  bpy.ops.object.camera_add(location=(1.6, -3.4, 1.3)); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 50
  cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
  frames = []
  for name in POSES:
    arm.animation_data.action = bpy.data.actions[name]; sc.frame_set(1)
    p = PREVIEW.replace('.png', '_%s.png' % name); sc.render.filepath = p; bpy.ops.render.render(write_still=True); frames.append(p)
  arm.animation_data.action = None
  print('PREVIEWS', frames)

for o in bpy.data.objects: o.select_set(o.name.startswith(('diver', 'helmet', 'visor', 'pack')))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                          export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_morph=False)
print('EXPORTED', OUT, os.path.getsize(OUT))
