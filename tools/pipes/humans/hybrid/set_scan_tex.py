# Put a new base-colour image (and optional roughness / normal maps) on a rigged scan figure's scan material.
#   blender -b -P set_scan_tex.py -- IN.glb TEX.png OUT.glb [ROUGH.png|-] [NORMAL.png|-] [NORMAL_STRENGTH]
# ROUGH.png: greyscale roughness (glTF metallicRoughness G channel; metallic 0). Same UV layout as TEX.
import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; IN, TEX, OUT = A[:3]; RO = A[3] if len(A) > 3 and A[3] != '-' else None
NO = A[4] if len(A) > 4 and A[4] != '-' else None; NS = float(A[5]) if len(A) > 5 else 1.0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
o = max((o for o in bpy.data.objects if o.type == 'MESH' and o.data.uv_layers), key=lambda o: len(o.data.vertices))
done = 0
for m in o.data.materials:
  if not m or not m.node_tree: continue
  nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  ti = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image]
  if not b or not ti: continue
  big = max(ti, key=lambda n: n.image.size[0]); old = big.image
  big.image = bpy.data.images.load(os.path.abspath(TEX)); big.image.name = 'tex'; done += 1
  if RO:
    for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
    r = nt.nodes.new('ShaderNodeTexImage'); r.image = bpy.data.images.load(os.path.abspath(RO)); r.image.colorspace_settings.name = 'Non-Color'
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(r.outputs['Color'], sep.inputs['Color']); nt.links.new(sep.outputs['Green'], b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = 0
  if NO:
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.abspath(NO)); n.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = NS
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
  break
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO', export_animations=True)
print('SET_SCAN_TEX', OUT, done)
