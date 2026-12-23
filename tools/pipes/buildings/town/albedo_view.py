"""Shared by bake_facades.py and lod_match.py: turn every imported glTF material into an unlit albedo emitter (base
colour texture x COLOR_0, as three.js multiplies them), glass into a dimming see-through (the room behind it at ~40 %,
which is how the lit LOD0 reads at range), and set up an unlit Standard-view Cycles scene with a transparent film."""
import bpy
GLASS_SEE = 0.4

def albedo_materials():
  for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not bs or not out: continue
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    if bs.inputs['Base Color'].links:
      src = bs.inputs['Base Color'].links[0].from_socket
      if src.node.type == 'TEX_IMAGE' or 'Color' in src.name:
        vc = nt.nodes.new('ShaderNodeVertexColor'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        nt.links.new(src, mx.inputs['A']); nt.links.new(vc.outputs['Color'], mx.inputs['B']); src = mx.outputs['Result']
      nt.links.new(src, em.inputs['Color'])
    else:
      em.inputs['Color'].default_value = bs.inputs['Base Color'].default_value
    alpha = bs.inputs['Alpha'].default_value if not bs.inputs['Alpha'].links else 1.0
    if 'glass' in m.name or alpha < 0.5:
      tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (GLASS_SEE, GLASS_SEE, GLASS_SEE, 1)
      nt.links.new(tr.outputs[0], out.inputs['Surface'])
    else:
      nt.links.new(em.outputs[0], out.inputs['Surface'])

def unlit_scene(res_x, res_y, spp=4):
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = False
  sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 32
  sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
  sc.view_settings.exposure = 0.0; sc.view_settings.gamma = 1.0
  sc.render.resolution_x, sc.render.resolution_y = res_x, res_y; sc.render.resolution_percentage = 100
  sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
  w = bpy.data.worlds.new('none'); sc.world = w
  try:
    w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
  except Exception: pass
  return sc
