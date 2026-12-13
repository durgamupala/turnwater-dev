# Eye material for MakeHuman helper eyes (B and D): the old material was flat grey 0.6, so every body looked blind (the
# 'mannequin' read on the 12 Dec gap sheet). Planar UVs from the front of each eyeball + a painted eye texture (sclera
# with a warm edge, iris with radial fibres and a dark limbal ring, pupil), glossy coat for the cornea (exports as
# KHR_materials_clearcoat). Call from Blender:  import eyes; eyes.apply(obj, iris=(r, g, b))  (env IRIS='r,g,b' wins).
import bpy, os, math
import numpy as np
def texture(iris, S=256, seed=3):
  rng = np.random.default_rng(seed); y, x = (np.mgrid[0:S, 0:S] + 0.5) / S * 2 - 1; d = np.hypot(x, y); a = np.arctan2(y, x)
  # 13 Dec: sclera 0.80 glowed (doll eyes next to the real scan). Real sclera reads ~0.55-0.6, warmer and pinker towards
  # the corners, with fine vessels, and sits in the shadow of the upper lid and lashes
  sclera = np.array([0.60, 0.56, 0.52]); edge = np.array([0.50, 0.36, 0.33])
  img = sclera + (edge - sclera) * np.clip((d - 0.5) / 0.5, 0, 1)[..., None] ** 1.5
  ves = np.zeros((S, S))
  for _ in range(14):   # vessels: thin wavy lines running in from the corners
    a0 = rng.uniform(-0.5, 0.5) + (0 if rng.random() < 0.5 else math.pi); rr = np.linspace(1.0, 0.5 + 0.1 * rng.random(), 120)
    th = a0 + 0.12 * np.sin(rr * rng.uniform(8, 20)); xi = ((rr * np.cos(th) + 1) / 2 * S).astype(int).clip(0, S - 1); yi = ((rr * np.sin(th) + 1) / 2 * S).astype(int).clip(0, S - 1)
    ves[yi, xi] = np.maximum(ves[yi, xi], np.linspace(0.6, 0.0, 120))
  img = img * (1 - 0.35 * ves[..., None]) + np.array([0.45, 0.08, 0.06]) * 0.35 * ves[..., None]
  fib = 0.75 + 0.25 * np.sin(a * 64 + rng.uniform(0, 6)) * np.sin(a * 23 + 1.7) + 0.08 * rng.standard_normal((S, S))
  ir = np.array(iris) * (0.65 + 0.55 * np.clip(1 - d / 0.46, 0, 1))[..., None] * fib[..., None]
  ir = ir * (1 - 0.55 * np.clip((d - 0.38) / 0.08, 0, 1))[..., None]          # limbal ring
  img = np.where((d < 0.46)[..., None], ir, img)
  img = np.where((d < 0.17)[..., None], np.array([0.015, 0.012, 0.012]), img)  # pupil
  img = img * (1 - 0.45 * np.clip((y - 0.15) / 0.55, 0, 1) ** 1.2)[..., None]   # upper lid + lash shadow (v up = +y after the flip)
  img = img * (1 - 0.3 * np.clip((np.abs(x) - 0.55) / 0.4, 0, 1))[..., None]    # corners sit deeper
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
def tuck(o, cl=0.0012, near=0.004):
  """13 Dec: on hybrid bodies the face warp moves the lids but not the helper eyeballs, so an eyeball corner can poke
  out through the lid skin (a white wedge at the outer corner). Eye vertices in front of the skin surface and close to
  it (= through the lid, not inside the opening, where the nearest skin is the lid rim several mm away) go back behind it."""
  from mathutils import Vector
  from mathutils.bvhtree import BVHTree
  me = o.data; slots = {i for i, s in enumerate(o.material_slots) if s.material and s.material.name.lower().startswith('eye')}
  if not slots: return 0
  co = [v.co.copy() for v in me.vertices]; ev = sorted({v for p in me.polygons if p.material_index in slots for v in p.vertices})
  sk = [list(p.vertices) for p in me.polygons if p.material_index not in slots]; bvh = BVHTree.FromPolygons(co, sk)
  moved = 0
  for i in ev:
    loc, nrm, _, d = bvh.find_nearest(co[i])
    if loc is None or d > near: continue
    if (co[i] - loc).dot(nrm) > -cl: me.vertices[i].co = loc - nrm * cl; moved += 1
  print('EYES_TUCK', o.name, moved, 'of', len(ev)); return moved
