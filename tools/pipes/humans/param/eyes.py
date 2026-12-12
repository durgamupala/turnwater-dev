# Eye material for MakeHuman helper eyes (B and D): the old material was flat grey 0.6, so every body looked blind (the
# 'mannequin' read on the 12 Dec gap sheet). Planar UVs from the front of each eyeball + a painted eye texture (sclera
# with a warm edge, iris with radial fibres and a dark limbal ring, pupil), glossy coat for the cornea (exports as
# KHR_materials_clearcoat). Call from Blender:  import eyes; eyes.apply(obj, iris=(r, g, b))  (env IRIS='r,g,b' wins).
import bpy, os, math
import numpy as np
def texture(iris, S=256, seed=3):
  rng = np.random.default_rng(seed); y, x = (np.mgrid[0:S, 0:S] + 0.5) / S * 2 - 1; d = np.hypot(x, y); a = np.arctan2(y, x)
  sclera = np.array([0.80, 0.76, 0.72]); edge = np.array([0.72, 0.55, 0.50])
  img = sclera + (edge - sclera) * np.clip((d - 0.55) / 0.45, 0, 1)[..., None] ** 2
  fib = 0.75 + 0.25 * np.sin(a * 64 + rng.uniform(0, 6)) * np.sin(a * 23 + 1.7) + 0.08 * rng.standard_normal((S, S))
  ir = np.array(iris) * (0.65 + 0.55 * np.clip(1 - d / 0.46, 0, 1))[..., None] * fib[..., None]
  ir = ir * (1 - 0.55 * np.clip((d - 0.38) / 0.08, 0, 1))[..., None]          # limbal ring
  img = np.where((d < 0.46)[..., None], ir, img)
  img = np.where((d < 0.17)[..., None], np.array([0.015, 0.012, 0.012]), img)  # pupil
  return np.clip(img, 0, 1)
def apply(o, iris=(0.20, 0.11, 0.05), name='eye'):
  if os.environ.get('IRIS'): iris = tuple(float(v) for v in os.environ['IRIS'].split(','))
  slots = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name.lower().startswith('eye')]
  if not slots: return 0
  me = o.data; uv = me.uv_layers.active or me.uv_layers.new(name='UVMap')
  co = np.array([v.co[:] for v in me.vertices])
  polys = [p for p in me.polygons if p.material_index in slots]
  for side in (1, -1):
    ps = [p for p in polys if side * co[list(p.vertices)].mean(0)[0] > 0]
    if not ps: continue
    vi = sorted({v for p in ps for v in p.vertices}); c = co[vi].mean(0); r = np.abs(co[vi][:, [0, 2]] - c[[0, 2]]).max() or 0.012
    for p in ps:
      for li in p.loop_indices:
        q = co[me.loops[li].vertex_index]; uv.data[li].uv = (0.5 + (q[0] - c[0]) / (2 * r), 0.5 + (q[2] - c[2]) / (2 * r))
  S = 256; t = texture(iris, S); im = bpy.data.images.new(name + '_tex', S, S)
  px = np.concatenate([t[::-1], np.ones((S, S, 1))], -1).astype(np.float32); im.pixels.foreach_set(px.ravel()); im.pack()
  m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  ti = m.node_tree.nodes.new('ShaderNodeTexImage'); ti.image = im; m.node_tree.links.new(ti.outputs['Color'], b.inputs['Base Color'])
  b.inputs['Roughness'].default_value = 0.35; b.inputs['Specular IOR Level'].default_value = 0.25
  b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.03
  for i in slots: o.material_slots[i].material = m
  print('EYES', o.name, len(polys), 'faces', 'iris', [round(v, 2) for v in iris])
  return len(polys)
