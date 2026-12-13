# Put a new albedo on a glb's skin material (after skin_fill.py), optionally with skin_detail.py's normal and
# roughness maps (glTF normalTexture + metallicRoughnessTexture G).
#   blender -b -P set_tex.py -- IN.glb ALBEDO.png OUT.glb [NORMAL.png ROUGH.png]
import bpy, sys
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
img = bpy.data.images.load(A[1]); NR = A[3:5] if len(A) >= 5 else None
for m in bpy.data.materials:
  if not m.node_tree or m.name.lower().startswith('eye'): continue
  nt = m.node_tree; hit = False
  for n in list(nt.nodes):
    if n.type == 'TEX_IMAGE' and n.outputs['Color'].is_linked and not (n.image and n.image.colorspace_settings.name == 'Non-Color'): n.image = img; hit = True   # albedo only (13 Dec: normal/roughness maps were overwritten when no NR given)
  bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if not hit and bs and m.name.lower().startswith('skin'):   # parametric body (B): flat colour until now -> albedo map
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.links.new(tn.outputs['Color'], bs.inputs['Base Color']); hit = True
  if hit and NR and bs:
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(NR[0]); ti.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(ti.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    tr = nt.nodes.new('ShaderNodeTexImage'); tr.image = bpy.data.images.load(NR[1]); tr.image.colorspace_settings.name = 'Non-Color'
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tr.outputs['Color'], sp.inputs['Color'])
    nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
    print('SET_TEX detail on', m.name)
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'param')); import eyes
for o in [o for o in bpy.data.objects if o.type == 'MESH']: eyes.apply(o); eyes.tuck(o)   # helper eyes: painted iris/pupil, glossy coat
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92, export_extras=True, export_animations=False)   # extras: rigged B keeps tw.pelvis_scale
print('SET_TEX', A[2])
