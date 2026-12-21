# Invention pipeline, second generator (Blender): the engine's form built the way a person of the era builds it, from
# hand-made parts (split bars of uneven thickness, bent hoops, a faceted hub, rawhide lashings at the joints, pegs),
# dressed with photo-scanned wood and hide (Poly Haven, CC0) and weathered (sun-bleached tops, dirt low down, dark
# grain in the cracks), then baked to one texture set. Image-to-3D loses see-through lattice forms (it flattens their
# depth and fills their gaps); this path keeps the engine's geometry exactly, and the same gates judge both paths.
#   blender -b -P craft.py -- ITEM.json TEX_DIR OUT_RAW.glb [seed] [bake_res]
import bpy, bmesh, sys, os, json, math, random, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; it = json.load(open(a[0])); TEX = a[1]; OUT = a[2]
SEED = int(a[3]) if len(a) > 3 else 1; RES = int(a[4]) if len(a) > 4 else 2048
F = it['fit']; E = it['engine']; rnd = random.Random(SEED)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 16

TEX2K = os.path.normpath(os.path.join(TEX, '..', '..', '..', 'assets', 'pbr_2k'))   # 2k scans for baking (not shipped)
def img(name, data):
  own = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex2k', name)   # invention-only scans
  hw = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'highward', 'tex2k', name)   # Highward scans (metal, concrete, terrazzo)
  if not os.path.exists(own) and os.path.exists(hw): own = hw
  p = own if os.path.exists(own) else os.path.join(TEX2K, name) if os.path.exists(os.path.join(TEX2K, name)) else os.path.join(TEX, name)
  i = bpy.data.images.load(p, check_existing=True)
  if data: i.colorspace_settings.name = 'Non-Color'
  return i

def wood_mat(name, tint, bleach, tex='rough_wood', scale=3):
  """scanned wood, tinted to the species, sun-bleached on top, dirty low down, darker in the grain"""
  m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
  box = F.get('form') == 'carved'   # one carved block: blended box projection in object space, no UV seams
  uv = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
  L.new(uv.outputs['Object' if box else 'UV'], mp.inputs[0])
  td = n.new('ShaderNodeTexImage'); td.image = img(tex + '_d.webp', False); L.new(mp.outputs[0], td.inputs[0])
  tn = n.new('ShaderNodeTexImage'); tn.image = img(tex + '_n.webp', True); L.new(mp.outputs[0], tn.inputs[0])
  ta = n.new('ShaderNodeTexImage'); ta.image = img(tex + '_arm.webp', True); L.new(mp.outputs[0], ta.inputs[0])
  if box:
    for t_ in (td, tn, ta): t_.projection = 'BOX'; t_.projection_blend = 0.35
  ti = n.new('ShaderNodeMix'); ti.data_type = 'RGBA'; ti.blend_type = 'MULTIPLY'; ti.inputs['Factor'].default_value = 1.0
  L.new(td.outputs[0], ti.inputs[6]); ti.inputs[7].default_value = (*tint, 1)
  # sun bleach: where the noise says the surface is most weathered and on upward faces. Toward a dry warm brown, not
  # silver-grey: (0.40, 0.35, 0.29) was paler than the oak itself and read as white wood (owner 11 Dec, sledge); 0.17 still lit deck tops pale
  geo = n.new('ShaderNodeNewGeometry'); up = n.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], up.inputs[0])
  nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 6; L.new(geo.outputs['Position'], nz.inputs['Vector'])
  bl = n.new('ShaderNodeMath'); bl.operation = 'MULTIPLY_ADD'; L.new(up.outputs['Z'], bl.inputs[0]); bl.inputs[1].default_value = 0.25; L.new(nz.outputs['Fac'], bl.inputs[2])
  blc = n.new('ShaderNodeMapRange'); L.new(bl.outputs[0], blc.inputs[0]); blc.inputs[1].default_value = 0.45; blc.inputs[2].default_value = 0.85; blc.inputs[4].default_value = bleach
  grey = n.new('ShaderNodeMix'); grey.data_type = 'RGBA'; L.new(blc.outputs[0], grey.inputs['Factor']); L.new(ti.outputs[2], grey.inputs[6]); grey.inputs[7].default_value = (0.12, 0.09, 0.06, 1)
  # dirt: darker and browner toward the ground, patchy
  sep = n.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
  dz = n.new('ShaderNodeMapRange'); L.new(sep.outputs['Z'], dz.inputs[0]); dz.inputs[1].default_value = 0.0; dz.inputs[2].default_value = (F['diameter_m'] if 'diameter_m' in F else F['bbox_m'][2]) * 0.45; dz.inputs[3].default_value = 0.65; dz.inputs[4].default_value = 0.0
  nz2 = n.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 14; L.new(geo.outputs['Position'], nz2.inputs['Vector'])
  dm = n.new('ShaderNodeMath'); dm.operation = 'MULTIPLY'; L.new(dz.outputs[0], dm.inputs[0]); L.new(nz2.outputs['Fac'], dm.inputs[1])
  dirt = n.new('ShaderNodeMix'); dirt.data_type = 'RGBA'; L.new(dm.outputs[0], dirt.inputs['Factor']); L.new(grey.outputs[2], dirt.inputs[6]); dirt.inputs[7].default_value = (0.09, 0.07, 0.05, 1)
  L.new(dirt.outputs[2], b.inputs['Base Color'])
  sp = n.new('ShaderNodeSeparateColor'); L.new(ta.outputs[0], sp.inputs[0]); L.new(sp.outputs[1], b.inputs['Roughness'])
  nm = n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.4; L.new(tn.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
  return m

def wax_mat():
  m = bpy.data.materials.new('wax'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
  nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 18; nz.inputs['Detail'].default_value = 8
  cr = n.new('ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], cr.inputs[0])
  cr.color_ramp.elements[0].color = (0.20, 0.13, 0.05, 1); cr.color_ramp.elements[1].color = (0.66, 0.52, 0.24, 1)
  L.new(cr.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.38
  try: b.inputs['Subsurface Weight'].default_value = 0.35; b.inputs['Subsurface Radius'].default_value = (0.02, 0.01, 0.004)
  except KeyError: pass
  bm_ = n.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.25; L.new(nz.outputs['Fac'], bm_.inputs['Height']); L.new(bm_.outputs[0], b.inputs['Normal'])
  return m

def salt_mat():
  """rock salt: a rock scan with its colour taken out and lifted to the pale grey-white of halite, dull, a little glassy"""
  m = bpy.data.materials.new('rock_salt'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
  uv = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.5, 1.5, 1.5); L.new(uv.outputs['UV'], mp.inputs[0])
  td = n.new('ShaderNodeTexImage'); td.image = img('rock_boulder_dry_d.webp', False); L.new(mp.outputs[0], td.inputs[0])
  tn = n.new('ShaderNodeTexImage'); tn.image = img('rock_boulder_dry_n.webp', True); L.new(mp.outputs[0], tn.inputs[0])
  hs = n.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.3; hs.inputs['Value'].default_value = 1.7; L.new(td.outputs[0], hs.inputs['Color'])
  # halite as quarried is rarely pure white: faint amber-pink from iron and clay
  wt_ = n.new('ShaderNodeMix'); wt_.data_type = 'RGBA'; wt_.blend_type = 'MULTIPLY'; wt_.inputs['Factor'].default_value = 1.0
  L.new(hs.outputs[0], wt_.inputs[6]); wt_.inputs[7].default_value = (1.0, 0.9, 0.82, 1)
  L.new(wt_.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.55
  try: b.inputs['Subsurface Weight'].default_value = 0.2; b.inputs['Subsurface Radius'].default_value = (0.03, 0.025, 0.02)
  except KeyError: pass
  nm = n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0; L.new(tn.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
  return m

def hide_mat():
  m = bpy.data.materials.new('hide'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
  uv = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6, 6, 6); L.new(uv.outputs['UV'], mp.inputs[0])
  td = n.new('ShaderNodeTexImage'); td.image = img('brown_leather_d.webp', False); L.new(mp.outputs[0], td.inputs[0])
  ti = n.new('ShaderNodeMix'); ti.data_type = 'RGBA'; ti.blend_type = 'MULTIPLY'; ti.inputs['Factor'].default_value = 1.0; L.new(td.outputs[0], ti.inputs[6]); ti.inputs[7].default_value = (0.62, 0.52, 0.40, 1)
  L.new(ti.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
  return m

M = {'pine': wood_mat('pine', (1.0, 0.85, 0.64), 0.35), 'oak': wood_mat('oak', (0.84, 0.53, 0.27), 0.3), 'hide': hide_mat(), 'wax': wax_mat(),
     'pine_log': wood_mat('pine_log', (1.0, 0.92, 0.82), 0.25, 'bark_brown_01', 1.2), 'oak_log': wood_mat('oak_log', (0.8, 0.72, 0.62), 0.2, 'bark_brown_01', 1.2),
     'granite': wood_mat('granite', (0.8, 0.75, 0.66), 0.05, 'rock_boulder_dry', 0.9), 'granite_b': wood_mat('granite_b', (0.66, 0.64, 0.6), 0.05, 'rock_boulder_dry', 0.9), 'granite_c': wood_mat('granite_c', (0.74, 0.66, 0.54), 0.05, 'rock_boulder_dry', 0.9), 'granite_core': wood_mat('granite_core', (0.36, 0.34, 0.31), 0.05, 'rock_boulder_dry', 0.9), 'rock_salt': salt_mat()}
parts = []
def finish(o, mat):
  o.data.materials.append(M[mat] if mat in M else M['oak']); parts.append(o); return o

def jitter(o, amt, along=None):
  """hand-made: no straight bar, no true circle: bend and bulge along the part, roughen facets"""
  bm = bmesh.new(); bm.from_mesh(o.data); ph = rnd.random() * 10; ph2 = rnd.random() * 10
  for v in bm.verts:
    t = v.co.length * 7 + ph
    v.co += mathutils.Vector((math.sin(t * 1.3 + ph2), math.sin(t * 0.9), math.cos(t * 1.1))) * amt * 0.5
    v.co += mathutils.Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * amt * 0.15
  bm.to_mesh(o.data); bm.free()

def grain_uv(o, kind, r_major=0.0, r_minor=0.02):
  """UVs in metres with the scan's grain (its V direction) along the part: bars along local Z, hoops round local Z"""
  me = o.data; uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(); ou, ov = rnd.random(), rnd.random()
  for poly in me.polygons:
    if kind == 'bar' and abs(poly.normal.z) > 0.7:   # end cap: planar, shows end grain
      for li in poly.loop_indices:
        c = me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = (ou + 0.5 + c.x, ov + 0.5 + c.y)
      continue
    us = []
    for li in poly.loop_indices:
      c = me.vertices[me.loops[li].vertex_index].co
      if kind == 'bar': u = math.atan2(c.y, c.x); rr = math.hypot(c.x, c.y) or 1e-4; v = c.z; us.append([u, rr, v])
      else:
        a_ = math.atan2(c.y, c.x); rho = math.hypot(c.x, c.y); u = math.atan2(c.z, rho - r_major); us.append([u, 0.0, a_ * r_major])
    # keep a face's u continuous across the seam
    u0 = us[0][0]
    for q in us:
      while q[0] - u0 > math.pi: q[0] -= 2 * math.pi
      while q[0] - u0 < -math.pi: q[0] += 2 * math.pi
    for li, q in zip(poly.loop_indices, us):
      rr = q[1] if kind == 'bar' else r_minor
      uvl.data[li].uv = (ou + q[0] * max(rr, 0.002), ov + q[2])
  uvl.name = 'src'

def bar(p0, p1, r, mat, sides=None):
  d = p1 - p0; L_ = d.length
  bpy.ops.mesh.primitive_cylinder_add(vertices=sides or rnd.choice((8, 9, 10)), radius=r, depth=L_, location=(p0 + p1) / 2)
  o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.object.mode_set(mode='OBJECT')
  grain_uv(o, 'bar'); jitter(o, r * 0.3); return finish(o, mat)

def lash(p, axis, r):
  """a rawhide binding: several thin uneven wraps side by side, not one ring"""
  q = axis.to_track_quat('Z', 'Y'); n = rnd.choice((3, 4, 5)); out = None
  for k in range(n):
    off = (k - (n - 1) / 2) * r * 0.42
    bpy.ops.mesh.primitive_torus_add(major_radius=r * rnd.uniform(1.12, 1.22), minor_radius=r * 0.17, major_segments=12, minor_segments=4,
                                     location=p + q @ mathutils.Vector((0, 0, off)))
    o = bpy.context.object; o.rotation_euler = (q @ mathutils.Quaternion((1, 0, 0), rnd.uniform(-0.15, 0.15))).to_euler()
    grain_uv(o, 'hoop', r * 1.17, r * 0.17); jitter(o, r * 0.08); out = finish(o, 'hide')
  return out


def carve():
  """any engine body as one carved piece: the engine's cells, fused (voxel remesh), worked smooth, sized so the wood share
  matches the engine's, then adze-faceted; each face takes the material of the nearest engine cell"""
  from mathutils.kdtree import KDTree
  bb = F['bbox_m']; c_ = F['cell_m']; body = E['body']
  held = E.get('judged', {}).get('measures', {}).get('held_l', 0) / 1000.0
  def cells_obj(under=0.0, feet=0.0):
    """a vessel is made the way a person makes one to the engine's numbers: one block of the main wood, the engine's outer
    size, hollowed to hold the engine's volume of water (the engine's own cells are a coarse search result, not a shape)"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, bb[2] / 2)); o = bpy.context.object; o.scale = (bb[0], bb[1], bb[2])
    bpy.ops.object.transform_apply(scale=True)
    md = o.modifiers.new('bv', 'BEVEL'); md.width = min(bb) * 0.3; md.segments = 6   # rounded block: the engine's mass in its box needs the corners gone (eased edges came out 30 % heavy)
    bpy.ops.object.modifier_apply(modifier='bv')
    bm = bmesh.new(); bm.from_mesh(o.data)
    for v in bm.verts:   # walls lean in towards the top, no side quite straight
      t = v.co.z / bb[2]; v.co.x *= 1 - 0.12 * t + rnd.uniform(-0.01, 0.01); v.co.y *= 1 - 0.12 * t + rnd.uniform(-0.01, 0.01)
    bm.to_mesh(o.data); bm.free()
    floor_z = 0.0
    if held > 0:   # basin: half-ellipsoid of the engine's held volume, opening 60 % of the top
      a_ = bb[0] * 0.30; b_ = bb[1] * 0.30; c_d = floor_z = min(bb[2] * 0.85, 1.0 * held / (2 / 3 * math.pi * a_ * b_))
      bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(rnd.uniform(-.01, .01), rnd.uniform(-.01, .01), bb[2]))
      cav = bpy.context.object; cav.scale = (a_, b_, c_d); bpy.ops.object.transform_apply(scale=True)
      bpy.context.view_layer.objects.active = o
      md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cav; md.solver = 'EXACT'
      bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(cav, do_unlink=True)
    if under > 0:   # hollow foot: the underside dished out inside a rim (unseen standing up): the engine's mass in its size
      bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, location=(0, 0, 0))
      ch = bpy.context.object; ch.scale = (bb[0] * 0.46, bb[1] * 0.46, max(0.01, min(bb[2] * under * 1.3, bb[2] - floor_z - 0.035))); bpy.ops.object.transform_apply(scale=True)   # never into the basin
      bpy.context.view_layer.objects.active = o
      md = o.modifiers.new('ch', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = ch; md.solver = 'EXACT'
      bpy.ops.object.modifier_apply(modifier='ch'); bpy.data.objects.remove(ch, do_unlink=True)
    if feet > 0:   # still too heavy with the foot dished out: a cross channel under it leaves four carved feet
      hh = max(0.01, bb[2] - floor_z - 0.035) * 0.9
      for sx, sy in ((1.2, feet * 0.62), (feet * 0.62, 1.2)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, hh / 2 - 0.01)); cb = bpy.context.object; cb.scale = (bb[0] * sx, bb[1] * sy, hh + 0.02)
        bpy.ops.object.transform_apply(scale=True); bpy.context.view_layer.objects.active = o
        md = o.modifiers.new('ft', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cb; md.solver = 'EXACT'
        bpy.ops.object.modifier_apply(modifier='ft'); bpy.data.objects.remove(cb, do_unlink=True)
    o.select_set(True); bpy.context.view_layer.objects.active = o; return o
  def work(o, push):
    md = o.modifiers.new('rm', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = 0.008
    md = o.modifiers.new('sm', 'SMOOTH'); md.factor = 0.6; md.iterations = 4
    md = o.modifiers.new('dp', 'DISPLACE'); md.strength = push; md.mid_level = 0.0   # push faces out/in along normals
    t = bpy.data.textures.new('adze', 'VORONOI'); t.noise_scale = 0.035; t.distance_metric = 'DISTANCE'
    md = o.modifiers.new('adze', 'DISPLACE'); md.texture = t; md.strength = c_ * 0.06; md.mid_level = 0.5
    for m_ in list(o.modifiers):
      try: bpy.ops.object.modifier_apply(modifier=m_.name)
      except RuntimeError: o.modifiers.remove(m_)   # a zero push is a disabled modifier
  kd = KDTree(len(body))
  for i, (x, y, z, m) in enumerate(body): kd.insert(((x + .5) * c_ - bb[0] / 2, (y + .5) * c_ - bb[1] / 2, (z + .5) * c_), i)
  kd.balance()
  under = 0.0; feet = 0.0
  for it_ in range(8):
    o = cells_obj(under, feet); work(o, 0.0); parts.append(o); sh = share_box(bb); parts.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    print('CRAFT_SIZE under %.3f feet %.3f share %.3f target %.3f' % (under, feet, sh, F['solid_share']))
    if abs(sh - F['solid_share']) < 0.012: break
    if under >= 0.62 and sh > F['solid_share'] and os.environ.get('INVENT_FEET'): feet = min(1.0, feet + (sh - F['solid_share']) * 3.0)   # carved feet read as a cartoon: off by default
    else: under = min(0.62, max(0.0, under + (sh - F['solid_share']) * 2.4))
  o = cells_obj(under, feet); work(o, 0.0)
  main = max(E['materials'], key=lambda k: E['materials'][k]['cells'])   # one block of the main material
  o.data.materials.append(M[main] if main in M else M['oak'])
  me = o.data; uvl = me.uv_layers.new(name='src'); ou, ov = rnd.random(), rnd.random()
  for p in me.polygons:   # box projection in metres, the grain (scan V) running up the walls and along the floor
    n_ = p.normal; ax = max(range(3), key=lambda k: abs(n_[k]))
    for li in p.loop_indices:
      co = me.vertices[me.loops[li].vertex_index].co
      uvl.data[li].uv = (ou + (co.y if ax == 0 else co.x), ov + (co.y if ax == 2 else co.z))
  parts.append(o)

def share_box(bb):
  """wood share of the engine's box, voxelised at 1 cm (BVH nearest + normal sign)"""
  from mathutils.bvhtree import BVHTree
  dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new()
  for o in parts:
    m = o.evaluated_get(dg).to_mesh(); m.transform(o.matrix_world); bm.from_mesh(m); o.evaluated_get(dg).to_mesh_clear()
  bm.normal_update(); tree = BVHTree.FromBMesh(bm); vx = max(0.01, max(bb) / 150); inside = tot = 0
  for i in range(int(bb[0] / vx)):
    for j in range(int(bb[1] / vx)):
      for k in range(int(bb[2] / vx)):
        p = mathutils.Vector((-bb[0] / 2 + (i + .5) * vx, -bb[1] / 2 + (j + .5) * vx, (k + .5) * vx)); tot += 1
        hit = tree.find_nearest(p)
        if hit[0] is not None and (hit[0] - p).dot(hit[1]) > 0: inside += 1
  bm.free(); return inside / max(1, tot)


def block(cx, cy, z, lx, ly, lz, mat, yaw=0.0, rough=False):
  """one rough dressed stone: a bevelled box, its faces knocked uneven"""
  if mat == 'granite': mat = rnd.choice(('granite', 'granite', 'granite_b', 'granite_c'))   # field stones differ stone to stone (one pale tint read flat grey: invent28 crops sat z -2.4)
  bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, z + lz / 2), rotation=(0, 0, yaw)); o = bpy.context.object
  o.scale = (lx, ly, lz); bpy.ops.object.transform_apply(scale=True)
  md = o.modifiers.new('bv', 'BEVEL'); md.width = min(lx, ly, lz) * (0.05 if rough else 0.12); md.segments = 1 if rough else 2; bpy.ops.object.modifier_apply(modifier='bv')
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=4 if rough else 2); bpy.ops.object.mode_set(mode='OBJECT')
  if rough:   # field stone breaks in facets: cellular dents and ridges across each face, not a pillow
    tx = bpy.data.textures.get('stonefacets') or bpy.data.textures.new('stonefacets', 'VORONOI'); tx.noise_scale = min(lx, ly, lz) * 0.9
    md = o.modifiers.new('fc', 'DISPLACE'); md.texture = tx; md.strength = min(lx, ly, lz) * 0.09; md.mid_level = 0.5; md.texture_coords = 'GLOBAL'
    bpy.ops.object.modifier_apply(modifier='fc')
  jitter(o, min(lx, ly, lz) * (0.09 if rough else 0.08))
  if rough:   # field stone, not dressed: each sits a little canted and proud or shy of the wall face
    o.rotation_euler = (rnd.uniform(-.035, .035), rnd.uniform(-.035, .035), yaw + rnd.uniform(-.04, .04)); bpy.ops.object.transform_apply(rotation=True)
  me = o.data; uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(); uvl.name = 'src'; ou, ov = rnd.random(), rnd.random()
  for p in me.polygons:
    ax = max(range(3), key=lambda k: abs(p.normal[k]))
    for li in p.loop_indices:
      co = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
      uvl.data[li].uv = (ou + (co.y if ax == 0 else co.x), ov + (co.y if ax == 2 else co.z))
  return finish(o, mat)

FEAT = []   # what it does (owner 11 Dec: every thing its own real features: horn, lamps, holders, music...): dicts name/kind/pos[/dir/cue/r/depth/reach_from]
USE = []   # where people use it: (kind, x, y, z) in the crafted frame, written as box fractions next to the glb
def ladder(p0, p1, width=0.45, mat='pine_log'):
  """a pole ladder: two rails, rungs lashed every 0.33 m"""
  up = (p1 - p0); L_ = up.length; side = up.cross(mathutils.Vector((0, 0, 1)))
  side = (side.normalized() if side.length > 1e-6 else mathutils.Vector((1, 0, 0))) * width / 2
  if abs(up.normalized().z) > 0.99: side = mathutils.Vector((width / 2, 0, 0))
  for sgn in (-1, 1): bar(p0 + side * sgn, p1 + side * sgn, 0.045, mat, sides=8)
  n_ = int(L_ / 0.33)
  for q in range(1, n_):
    c = p0 + up * (q / n_); bar(c - side * 1.15, c + side * 1.15, 0.022, mat, sides=6)
    if rnd.random() < 0.5: lash(c + side, up.normalized(), 0.05)
  USE.append(('climb_bottom', *p0)); USE.append(('climb_top', *p1))

def wallscan(w, nz, c_, H, crib_top, pick_m, lace=0.0, lace_mat='oak'):
  """dry-stone tower wall as true geometry from a scanned stacked-stone wall (Poly Haven broken_wall, 3 m tile): the
  scan's own displacement pushes every stone out of the wall face, its albedo/normal/roughness ride on top (10 Dec,
  invent28: hand-placed boxes read as soap bars and jutting blocks, crop rank 0.0 against real dry-stone walls)"""
  import numpy as np
  di = img('broken_wall_disp.webp', True); dw, dh = di.size; D = np.array(di.pixels[:], np.float32).reshape(dh, dw, 4)[..., 0]
  TILE = 3.0; DEPTH = float(os.environ.get('WALL_DEPTH', '0.11')); STEP = float(os.environ.get('WALL_STEP', '0.045'))
  top = crib_top; nzr = max(2, int(math.ceil(top / STEP)) + 1); zs = np.linspace(0, top, nzr)
  rad = np.array([max(w[min(nz - 1, int(z_ / c_))] - 0.1, 1.2) / 2 for z_ in zs])
  rad = np.convolve(np.pad(rad, 6, mode='edge'), np.ones(13) / 13, mode='valid')   # the engine's 1 m layers, eased into a batter
  rm = float(rad.max()); na = max(64, int(2 * math.pi * rm / STEP)); th = np.linspace(0, 2 * math.pi, na, endpoint=False)
  t = min(0.55, rm * 2 * 0.28)
  U = (th[None, :] * rm) / TILE; Vv = zs[:, None] / TILE + 0 * U
  def samp(u, v):
    x = (u % 1.0) * (dw - 1); y = (v % 1.0) * (dh - 1); x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    x1 = (x0 + 1) % dw; y1 = (y0 + 1) % dh
    return (D[y0, x0] * (1 - fx) * (1 - fy) + D[y0, x1] * fx * (1 - fy) + D[y1, x0] * (1 - fx) * fy + D[y1, x1] * fx * fy)
  dsp = samp(U, Vv); dsp = dsp - np.median(dsp)
  R = rad[:, None] + dsp * DEPTH
  X = R * np.cos(th)[None, :]; Y = R * np.sin(th)[None, :]; Z = np.repeat(zs[:, None], na, 1)
  verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
  door_r = 0.5 / rm
  faces = []; uvs = []
  for i in range(nzr - 1):
    zc = (zs[i] + zs[i + 1]) / 2
    for j in range(na):
      j2 = (j + 1) % na; ac = (th[j] + (th[j2] if j2 else 2 * math.pi)) / 2
      if zc < 1.85 and abs(math.atan2(math.sin(ac + math.pi / 2), math.cos(ac + math.pi / 2))) < door_r: continue   # doorway facing -y
      faces.append((i * na + j, i * na + j2, (i + 1) * na + j2, (i + 1) * na + j))
      u1 = U[0, j2] if j2 else 2 * math.pi * rm / TILE
      uvs.append(((U[0, j], Vv[i, 0]), (u1, Vv[i, 0]), (u1, Vv[i + 1, 0]), (U[0, j], Vv[i + 1, 0])))
  me = bpy.data.meshes.new('wall'); me.from_pydata(verts.tolist(), [], faces); me.update()
  uvl = me.uv_layers.new(name='src')
  for p_, q_ in zip(me.polygons, uvs):
    for li, uv_ in zip(p_.loop_indices, q_): uvl.data[li].uv = uv_
  o = bpy.data.objects.new('wall', me); bpy.context.scene.collection.objects.link(o)
  bpy.context.view_layer.objects.active = o; o.select_set(True)
  bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  if sum(f.normal.dot(f.calc_center_median().to_2d().to_3d()) for f in bm.faces[:50]) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
  bm.to_mesh(me); bm.free()
  sd = o.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = t; sd.offset = -1; sd.use_rim = True; bpy.ops.object.modifier_apply(modifier='sd')
  # solidify copied the outer UVs onto the inner face: overlapping islands baked as black specks. Inner and rim faces get
  # their own islands (shifted far in u; the bake packer lays them out apart)
  uvl = me.uv_layers['src']
  for p_ in me.polygons:
    c_p = p_.center; rad_ = mathutils.Vector((c_p.x, c_p.y, 0)).normalized()
    if p_.normal.dot(rad_) < 0.5:
      for li in p_.loop_indices: uvl.data[li].uv.x += 40.0
  if 'wallscan' not in M:   # the scan as it is (wood_mat's position-noise bleach/dirt came out as fine black specks at tower scale)
    m = bpy.data.materials.new('wallscan'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
    uvn = n.new('ShaderNodeUVMap'); uvn.uv_map = 'src'
    td = n.new('ShaderNodeTexImage'); td.image = img('broken_wall_d.webp', False); L.new(uvn.outputs[0], td.inputs[0])
    tn = n.new('ShaderNodeTexImage'); tn.image = img('broken_wall_n.webp', True); L.new(uvn.outputs[0], tn.inputs[0])
    ta = n.new('ShaderNodeTexImage'); ta.image = img('broken_wall_arm.webp', True); L.new(uvn.outputs[0], ta.inputs[0])
    ti = n.new('ShaderNodeMix'); ti.data_type = 'RGBA'; ti.blend_type = 'MULTIPLY'; ti.inputs['Factor'].default_value = 1.0
    L.new(td.outputs[0], ti.inputs[6]); ti.inputs[7].default_value = (0.92, 0.9, 0.86, 1); L.new(ti.outputs[2], b.inputs['Base Color'])
    sp = n.new('ShaderNodeSeparateColor'); L.new(ta.outputs[0], sp.inputs[0]); L.new(sp.outputs[1], b.inputs['Roughness'])
    nm = n.new('ShaderNodeNormalMap'); nm.uv_map = 'src'; L.new(tn.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
    M['wallscan'] = m
  finish(o, 'wallscan')
  rr = float(rad[-1]) - t / 2
  if lace > 0:   # rings of timber lacing set into the wall, ends lapped (wood share of the engine's body)
    every = max(1.2, 1.0 / max(lace, 1e-3) * 0.6); zl = every
    while zl < top - 0.5:
      ri = float(np.interp(zl, zs, rad)); nb = 6; a0 = rnd.uniform(0, 1)
      for q in range(nb):
        a1 = q / nb * 2 * math.pi + a0; a2 = (q + 1.08) / nb * 2 * math.pi + a0
        rl = ri - 0.06
        bar(mathutils.Vector((math.cos(a1) * rl, math.sin(a1) * rl, zl)), mathutils.Vector((math.cos(a2) * rl, math.sin(a2) * rl, zl)), 0.12, lace_mat, sides=10)
      zl += every
  r0 = float(rad[0])
  block(0, -r0 + t / 2, 1.85, t * 1.1, 1.5, 0.32, 'granite', -math.pi / 2, True)   # lintel over the doorway
  h = top; wt = rr - t / 2
  for q in range(int(2 * wt / 0.3)):
    y = -wt + (q + .5) * 0.3; hw = math.sqrt(max(0.01, wt * wt - y * y))
    bar(mathutils.Vector((-hw - t * 0.3, y, h + 0.12)), mathutils.Vector((hw + t * 0.3, y, h + 0.12)), 0.12, lace_mat, sides=10)
  ladder(mathutils.Vector((0, wt * 0.3, 0.02)), mathutils.Vector((0, wt * 0.75, h + 0.2)))
  USE.append(('door', 0.0, -r0, 0.0)); USE.append(('stand', 0.0, 0.0, h + 0.25))
  while h < H - 0.1:
    s_ = min(c_ * 0.95, max(0.5, w[min(nz - 1, int(h / c_))] * 0.9)); hb = min(rnd.uniform(0.6, 0.95) * s_, H - h)
    block(rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), h, s_ * rnd.uniform(0.9, 1.0), s_ * rnd.uniform(0.9, 1.0), hb * 0.98, pick_m(), rnd.uniform(-0.2, 0.2), True); h += hb   # rough field stones, not pillow blocks


def stone_build(ext, w, nz, c_, H, crib_top, pick_m, lace=0.0, lace_mat='oak'):
  """dry-stone tower: courses of rough blocks round the engine's (tapering) outline, joints staggered, then single big
  blocks stacked where the engine narrows to a pillar"""
  from collections import Counter
  if os.environ.get('WALLSCAN', '1') == '1' and Counter(pick_m() for _ in range(64)).most_common(1)[0][0] == 'granite':
    return wallscan(w, nz, c_, H, crib_top, pick_m, lace, lace_mat)
  h = 0.0; k = 0
  while h < crib_top - 0.2:
    z = min(nz - 1, int(h / c_)); W = max(w[z] - 0.1, 1.2); hb = rnd.uniform(0.32, 0.5); t = min(0.55, W * 0.28)
    # round in plan, as dry-stone towers are (no mortar: a ring of stones locks itself, corners fall)
    rr = W / 2 - t / 2; circ = 2 * math.pi * rr; a0 = rnd.uniform(0, 1) + (0.5 if k % 2 else 0.0); x = 0.0
    if lace > 0 and k > 1 and (k % max(2, round(1 / lace))) == 0:   # a ring of oak lacing beams, ends lapped
      nb = 6
      for q in range(nb):
        a1 = q / nb * 2 * math.pi + a0; a2 = (q + 1.08) / nb * 2 * math.pi + a0
        bar(mathutils.Vector((math.cos(a1) * rr, math.sin(a1) * rr, h + 0.13)), mathutils.Vector((math.cos(a2) * rr, math.sin(a2) * rr, h + 0.13)), 0.13, lace_mat, sides=10)
      h += 0.26; k += 1; continue
    while x < circ - 0.1:
      ln = min(rnd.uniform(0.3, 1.1), circ - x); a_ = (x + ln / 2) / rr + a0
      door = h < 1.85 and abs(math.atan2(math.sin(a_ + math.pi / 2), math.cos(a_ + math.pi / 2))) < 0.5 / rr   # doorway facing -y
      if not door:
        # dry stone: stones in a course differ in height (thin ones doubled up), sit proud or shy, small pinning stones in gaps
        rr_ = rr + rnd.uniform(-0.02, 0.02); hs = hb * rnd.uniform(0.9, 0.99)
        if rnd.random() < 0.22 and hb > 0.3:
          h1 = hb * rnd.uniform(0.4, 0.6)
          block(math.cos(a_) * rr_, math.sin(a_) * rr_, h, t * rnd.uniform(0.85, 1.0), ln * 0.95, h1 * 0.96, pick_m(), a_, True)
          block(math.cos(a_) * rr_, math.sin(a_) * rr_, h + h1, t * rnd.uniform(0.85, 1.0), ln * rnd.uniform(0.8, 0.95), (hb - h1) * 0.94, pick_m(), a_ + rnd.uniform(-.02, .02), True)
        else:
          block(math.cos(a_) * rr_, math.sin(a_) * rr_, h, t * rnd.uniform(0.85, 1.05), ln * 0.98, hs, pick_m(), a_, True)
          if hb - hs > 0.045:   # a pinning stone wedged into the gap above
            pa = a_ + rnd.uniform(-0.3, 0.3) * ln / rr
            block(math.cos(pa) * (rr + t * 0.3), math.sin(pa) * (rr + t * 0.3), h + hs, t * 0.35, rnd.uniform(0.12, 0.22), (hb - hs) * 0.9, pick_m(), pa + rnd.uniform(-.3, .3), True)
      x += ln
    if h < 1.85 <= h + hb:   # one long lintel stone over the doorway
      block(0, -rr, h + hb, t * 1.05, 1.5, 0.3, pick_m(), -math.pi / 2); h += 0.3
    h += hb; k += 1
  # hearting: the rubble core behind the face stones, so no daylight shows through the joints (doorway left open)
  bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=rr - t * 0.15, depth=h, end_fill_type='NOTHING', location=(0, 0, h / 2))
  hc = bpy.context.object; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=max(2, int(h / 1.5))); bpy.ops.object.mode_set(mode='OBJECT')
  bm = bmesh.new(); bm.from_mesh(hc.data)
  gone = [f for f in bm.faces if f.calc_center_median().z < 1.85 and f.calc_center_median().y < 0 and abs(f.calc_center_median().x) < 0.5]
  bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(hc.data); bm.free()
  jitter(hc, t * 0.1)
  sd = hc.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = t * 0.35; sd.offset = 0; sd.use_rim = True; bpy.ops.object.modifier_apply(modifier='sd')   # closed: the voxel mass test needs a solid
  me = hc.data; uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(); uvl.name = 'src'
  for p in me.polygons:   # cylindrical metre projection (the dominant-axis one smeared into chevrons on the 45 degree faces)
    for li in p.loop_indices:
      co = me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = (math.atan2(co.y, co.x) * rr, co.z)
  from collections import Counter; cm_ = Counter(pick_m() for _ in range(64)).most_common(1)[0][0]
  finish(hc, 'granite_core' if cm_ == 'granite' else cm_)   # rubble core seen through the joints: in shadow, reads as the gaps of a real dry wall
  wt = rr - t / 2   # inner face: a floor of logs on the wall top, a ladder up the inside from the doorway
  for q in range(int(2 * wt / 0.3)):
    y = -wt + (q + .5) * 0.3; hw = math.sqrt(max(0.01, wt * wt - y * y))
    bar(mathutils.Vector((-hw - t * 0.3, y, h + 0.12)), mathutils.Vector((hw + t * 0.3, y, h + 0.12)), 0.12, lace_mat, sides=10)
  ladder(mathutils.Vector((0, wt * 0.3, 0.02)), mathutils.Vector((0, wt * 0.75, h + 0.2)))
  USE.append(('door', 0.0, -rr, 0.0)); USE.append(('stand', 0.0, 0.0, h + 0.25))
  while h < H - 0.1:
    s_ = min(c_ * 0.95, max(0.5, w[min(nz - 1, int(h / c_))] * 0.9)); hb = min(rnd.uniform(0.6, 0.95) * s_, H - h)
    block(rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), h, s_ * rnd.uniform(0.9, 1.0), s_ * rnd.uniform(0.9, 1.0), hb * 0.98, pick_m(), rnd.uniform(-0.2, 0.2)); h += hb


def tower():
  """a tower as a person of the era builds one to the engine's numbers: a log crib (courses of whole logs laid crosswise,
  notched at the corners) following the engine's taper layer by layer, and a single trunk mast where the engine's body
  narrows to a spire; log size is searched so the wood share (so the mass) matches the engine"""
  bb = F['bbox_m']; c_ = F['cell_m']; body = E['body']; H = (max(z for _, _, z, _ in body) + 1) * c_
  nz = max(z for _, _, z, _ in body) + 1; ext = []
  for z in range(nz):
    L_ = [(x, y) for x, y, zz, _ in body if zz == z]
    if not L_: ext.append(ext[-1] if ext else (0, 0, c_)); continue
    xs = [p[0] for p in L_]; ys = [p[1] for p in L_]
    ext.append(((min(xs) + max(xs) + 1) / 2 * c_ - bb[0] / 2, (min(ys) + max(ys) + 1) / 2 * c_ - bb[1] / 2, max(max(xs) - min(xs) + 1, max(ys) - min(ys) + 1) * c_))
  w = []; m_ = 1e9
  for e in ext: m_ = min(m_, e[2]); w.append(m_)   # never wider above than below
  crib_top = max([ (z + 1) * c_ for z in range(nz) if w[z] >= 1.5 * c_ ] or [c_])
  mats = E['materials']; tot = sum(v['cells'] for v in mats.values())
  def log_mat():
    x = rnd.random() * tot
    for k_, v in mats.items():
      x -= v['cells']
      if x <= 0: return (k_ + '_log') if (k_ + '_log') in M else k_
    return 'pine_log'
  def build(d):
    h = d * 0.5; k = 0
    while h < crib_top - d * 0.3:
      z = min(nz - 1, int(h / c_)); W = max(w[z] - d * 1.2, d * 2.5); cx, cy = ext[z][0] * 0.3, ext[z][1] * 0.3
      for sgn in (-1, 1):
        off = sgn * (W / 2 - d / 2); over = d * rnd.uniform(0.25, 0.5)
        if k % 2 == 0: p0, p1 = mathutils.Vector((cx - W / 2 - over, cy + off, h)), mathutils.Vector((cx + W / 2 + over, cy + off, h))
        else: p0, p1 = mathutils.Vector((cx + off, cy - W / 2 - over, h)), mathutils.Vector((cx + off, cy + W / 2 + over, h))
        bar(p0, p1, d / 2 * rnd.uniform(0.9, 1.08), log_mat(), sides=14)
      h += d * 0.82; k += 1
    # floor of split logs on the crib, then the mast to the engine's full height
    W = max(w[min(nz - 1, int(crib_top / c_) - 1)] - d * 1.2, d * 2.5)
    for q in range(max(2, int(W / (d * 0.7)))):
      y = -W / 2 + (q + .5) * W / max(2, int(W / (d * 0.7)))
      bar(mathutils.Vector((-W / 2, y, crib_top)), mathutils.Vector((W / 2, y, crib_top)), d * 0.32, log_mat(), sides=10)
    W0 = max(w[0] - d * 1.2, d * 2.5)   # a pole ladder up the -y face to the floor; stand on the floor
    ladder(mathutils.Vector((0, -W0 / 2 - d - 0.5, 0.02)), mathutils.Vector((0, -W0 / 2 - d * 0.6, crib_top + 0.3)))
    USE.append(('stand', 0.0, 0.0, crib_top + d * 0.35))
    if H > crib_top + c_:
      bar(mathutils.Vector((0, 0, crib_top - d)), mathutils.Vector((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), H)), max(d * 0.75, 0.18), log_mat(), sides=14)
  # logs a crew can move and lift by hand (0.3-0.45 m); the engine's 1 m cells can't say more about the wood than that,
  # so the engine's mass stays the physics mass (extras) and fit_body reports the gap as a note, not a failure
  d = 0.38
  USE.clear()
  stone = [k_ for k_ in mats if k_ in ('granite', 'rock_salt', 'limestone', 'basalt')]
  ns = sum(mats[k_]['cells'] for k_ in stone); nw = sum(mats[k_]['cells'] for k_ in mats if k_ in ('oak', 'pine'))
  if ns >= 0.35 * tot and ns >= nw * 0.8:
    def pick_m():
      x = rnd.random() * sum(mats[k_]['cells'] for k_ in stone)
      for k_ in stone:
        x -= mats[k_]['cells']
        if x <= 0: return k_
      return stone[0]
    stone_build(ext, w, nz, c_, H, crib_top, pick_m, lace=nw / max(1, ns + nw) * 0.6, lace_mat='oak_log' if mats.get('oak', {}).get('cells', 0) >= mats.get('pine', {}).get('cells', 0) else 'pine_log')
  else: build(d)

VEH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vehicles', 'forms.py')
if F['form'] in ('travois', 'dugout', 'raft', 'sledge', 'cart', 'plankboat', 'bicycle', 'motorcar', 'glider', 'biplane', 'hatchback', 'lightjet', 'bus', 'motorcycle', 'cargoship', 'cruiseship', 'steamtug', 'truck', 'mobilecrane', 'coach', 'locomotive', 'packsaddle', 'goodsvan', 'carriage', 'roller', 'lifeboat', 'helicopter', 'balloon', 'speedboat', 'propplane', 'submersible', 'airliner', 'assembly'):   # vehicles + invention assemblies: built from the same hand-made parts and scans (vehicles/forms.py)
  D = max(F['bbox_m']); R = F['bbox_m'][2] / 2; exec(open(VEH).read())
  if os.environ.get('CRAFT_PLANT'): exec(open(os.environ['CRAFT_PLANT']).read())   # planted-fault tests (vehicles/tests/plant.py): break the built vehicle on purpose, then the checks below must catch it
  if MOVERS or USE: exec(open(os.path.join(os.path.dirname(VEH), 'motion_check.py')).read())   # 60 fps motion check while the moving parts are still apart (+ seats, see seats.py)
elif F.get('forms') == 'highward':   # Highward sky-city (highward/forms.py) reuses the vehicle part helpers, not their dispatch
  D = max(F['bbox_m']); R = F['bbox_m'][2] / 2; _vs = open(VEH).read(); exec(_vs[:_vs.rfind("\n{'travois'")])
  if 'paint_wear' not in globals() and os.path.exists(os.path.join(os.path.dirname(VEH), 'bakedetail.py')): exec(open(os.path.join(os.path.dirname(VEH), 'bakedetail.py')).read())   # shared shader wear (fit.wear_paint) when vehicles/forms.py does not load it itself
  exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'highward', 'forms.py')).read())
  if MOVERS: exec(open(os.path.join(os.path.dirname(VEH), 'motion_check.py')).read())   # sliding doors etc. at 60 fps, as for vehicles
elif F['form'] == 'tower':
  D = max(F['bbox_m']); R = F['bbox_m'][2] / 2; tower()
elif F['form'] == 'carved':
  D = max(F['bbox_m']); R = F['bbox_m'][2] / 2; carve()
else:
  D, Lx = F['diameter_m'], F['length_m']; R = D / 2
  zones = E['rolling']['materials_by_zone']
  def pick(zone):
    ms = zones[zone]; t = sum(ms.values()); x = rnd.random() * t
    for m, n_ in ms.items():
      x -= n_
      if x <= 0: return m
    return list(ms)[0]
  prof = E['rolling']['radius_profile_m']; rmax = max(prof); live = [r for r in prof if r > 0]
  hub_r = min(live); n = len(prof); cell = Lx / n
  # wheels exactly where the engine's slices are full, bare axle where its profile pinches (the gap is often off-centre)
  segs = []; cur = None
  for i, r in enumerate(prof):
    full = r >= 0.5 * rmax
    if full and cur is None: cur = [i, i]
    elif full: cur[1] = i
    if not full and cur is not None: segs.append(cur); cur = None
  if cur is not None: segs.append(cur)
  segs = [(-Lx / 2 + s0 * cell, -Lx / 2 + (s1 + 1) * cell) for s0, s1 in segs]
  X = mathutils.Vector((1, 0, 0))

  def wheel(x0, x1, bw, keep):
    """one open cage wheel between x0 and x1: a hoop on each face with crossed slats, axial bars round the rim"""
    for fx in (x0 + bw / 2, x1 - bw / 2):
      bpy.ops.mesh.primitive_torus_add(major_radius=R - bw / 2, minor_radius=bw / 2, major_segments=64, minor_segments=8, location=(fx, 0, R), rotation=(0, math.pi / 2, 0))
      h = bpy.context.object; grain_uv(h, 'hoop', R - bw / 2, bw / 2); jitter(h, bw * 0.3); finish(h, pick('ends'))
      for k in (-1, 0, 1):
        for ang in (0, math.pi / 2):
          off = k * R * 0.5 + rnd.uniform(-0.01, 0.01); hh = math.sqrt(max(0, (R - bw) ** 2 - off ** 2))
          dirv = mathutils.Vector((0, math.cos(ang), math.sin(ang))); perp = mathutils.Vector((0, -math.sin(ang), math.cos(ang)))
          sx = fx + (0.2 if ang else 0.55) * bw * (1 if fx < (x0 + x1) / 2 else -1)   # crossed slats, both inside the wheel
          c = mathutils.Vector((sx, 0, R)) + perp * off
          bar(c - dirv * hh, c + dirv * hh, bw * rnd.uniform(0.4, 0.5), pick('ends'))
          if keep and rnd.random() < 0.6: lash(c + dirv * hh * 0.97, X, bw * 0.45)
    nb = max(6, int(2 * math.pi * R / 0.12))
    for q in range(nb):
      t = q / nb * 2 * math.pi + rnd.uniform(-0.05, 0.05); y, z = math.cos(t) * (R - bw / 2), R + math.sin(t) * (R - bw / 2)
      bar(mathutils.Vector((x0 + bw * 0.3, y, z)), mathutils.Vector((x1 - bw * 0.3, y, z)), bw * rnd.uniform(0.45, 0.55), pick('ends'))
      if keep and rnd.random() < 0.5: lash(mathutils.Vector((rnd.choice((x0 + bw, x1 - bw)), y, z)), X, bw * 0.45)

  def build(bw, keep):
    for x0, x1 in segs:   # faces next to a pinch sit back a little, so hand-made wobble never bridges the gap
      wheel(x0 + (0.3 * bw if x0 > -Lx / 2 + 1e-6 else 0), x1 - (0.3 * bw if x1 < Lx / 2 - 1e-6 else 0), bw, keep)
    mm = pick('middle')
    if mm == 'hide':   # nobody rolls on a bare leather drum: a wooden axle bound in rawhide wraps (the engine's hide share)
      bar(mathutils.Vector((-Lx / 2 * 0.99, 0, R)), mathutils.Vector((Lx / 2 * 0.99, 0, R)), hub_r * 0.92, 'oak', sides=16)
      xw = -Lx / 2 + 0.03
      while xw < Lx / 2 - 0.03:
        lash(mathutils.Vector((xw, 0, R)), X, hub_r * 0.95)
        xw += rnd.uniform(0.1, 0.15)
    else: bar(mathutils.Vector((-Lx / 2 * 0.99, 0, R)), mathutils.Vector((Lx / 2 * 0.99, 0, R)), hub_r, mm, sides=16)
    for x0, x1 in segs:   # a peg through the axle on the inner face of each wheel
      px = x1 + 0.012 if x1 < 0 else x0 - 0.012 if x0 > 0 else None
      if px is not None and abs(px) < Lx / 2: bar(mathutils.Vector((px, -hub_r * 1.3, R)), mathutils.Vector((px, hub_r * 1.3, R)), hub_r * 0.2, 'oak', sides=6)

  def share():
    """wood share of the engine's cylinder, voxelised at 1 cm like fit.py (BVH nearest + normal sign)"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new()
    for o in parts:
      m = o.evaluated_get(dg).to_mesh(); m.transform(o.matrix_world); bm.from_mesh(m); o.evaluated_get(dg).to_mesh_clear()
    bm.normal_update(); tree = BVHTree.FromBMesh(bm); vx = 0.01; inside = tot = 0
    for i in range(int(Lx / vx)):
      for j in range(int(D / vx)):
        for k in range(int(D / vx)):
          p = mathutils.Vector((-Lx / 2 + (i + .5) * vx, -R + (j + .5) * vx, (k + .5) * vx))
          if (p.y ** 2 + (p.z - R) ** 2) > R * R: continue
          tot += 1; hit = tree.find_nearest(p)
          if hit[0] is not None and (hit[0] - p).dot(hit[1]) > 0: inside += 1
    bm.free(); return inside / max(1, tot)

  def clear():
    for o in list(parts): bpy.data.objects.remove(o, do_unlink=True)
    parts.clear()

  # bar size so the wood share matches the engine's, searched on the bare form (no lashings), then built for real
  bw = 0.021 * (F['solid_share'] / 0.19) ** 0.5; seed0 = rnd.getstate()
  for it_ in range(5):
    rnd.setstate(seed0); build(bw, False); sh = share(); clear()
    print('CRAFT_SIZE bar %.4f share %.3f target %.3f' % (bw, sh, F['solid_share']))
    if abs(sh - F['solid_share']) < 0.01: break
    bw *= max(0.7, min(1.4, (F['solid_share'] / max(sh, 1e-3)) ** 0.6))
  rnd.setstate(seed0); build(bw, True)
# clear parts (materials flagged tw_clear: real glass) stay out of the bake: a baked atlas can't carry transmission, and
# opaque dark 'glass' can't show a glass floor or a cabin seen through. They keep one real glass material (KHR
# transmission + IOR in the glb) and are joined back after the bake as a second material slot.
# opening panels (vehicles/forms.py mover kind 'door': doors, tailgate, bonnet) are baked with everything else into the
# one atlas, but every face remembers its panel (face attribute tw_mv) and is split back out into its own node after
# the bake, so the panel can swing in the game (owner via coordinator 11 Dec 22:19)
# wheels and steered parts (fork, bars) are split out the same way (12 Dec): the game rolls a wheel node about its axle
# and steers it about its steering axis, so they can't be welded into the body (CRAFT_WHEEL_NODES=0 keeps them joined)
_CAR = [{'name': m_['name'] + '_carried', 'kind': 'steer', 'objs': m_['carries'], 'centre': m_.get('centre'), 'steer_axis': m_.get('steer_axis'), 'steer_pivot': m_.get('steer_pivot'),
         'suspended': m_.get('suspended', True), 'bump_dir': m_.get('bump_dir'), 'phase': m_.get('phase')} for m_ in (MOVERS if 'MOVERS' in globals() else []) if m_.get('carries')]   # a wheel's castering fork: steers with it, own node
DOORS = [m_ for m_ in (MOVERS if 'MOVERS' in globals() else []) + _CAR if m_['kind'] in ('door', 'rotor') or (m_['kind'] in ('wheel', 'steer') and os.environ.get('CRAFT_WHEEL_NODES', '1') != '0' and m_.get('centre'))]
_dmap = {id(o): k + 1 for k, m_ in enumerate(DOORS) for o in m_['objs']}
_nomat = [o.name for o in parts if o.type == 'MESH' and len(o.data.polygons) and not any(m_ for m_ in o.data.materials)]
if _nomat:   # 12 Dec: carriage doors cut from the body before it had its material baked black; never ship that
  print('CRAFT_NO_MATERIAL FAIL', _nomat[:12]); raise SystemExit('parts with no material bake black: %s' % _nomat[:12])
for o in parts:
  if o.type == 'MESH':
    at_ = o.data.attributes.new('tw_mv', 'INT', 'FACE'); at_.data.foreach_set('value', [_dmap.get(id(o), 0)] * len(o.data.polygons))
if os.environ.get('CRAFT_DUMP'):   # every part's box + material before the join (debugging overlaps the gates report on the joined mesh)
  json.dump([{'name': o.name, 'mat': o.data.materials[0].name if o.data.materials else None, 'lo': [round(min((o.matrix_world @ v.co)[k] for v in o.data.vertices), 3) for k in range(3)],
              'hi': [round(max((o.matrix_world @ v.co)[k] for v in o.data.vertices), 3) for k in range(3)]} for o in parts if o.type == 'MESH' and len(o.data.vertices)], open(os.environ['CRAFT_DUMP'], 'w'))
if os.environ.get('CRAFT_GAPS'):   # every part's nearest distance to any other part (finds loose / floating parts)
  from mathutils.bvhtree import BVHTree as _GB
  _ms = [o for o in parts if o.type == 'MESH' and len(o.data.polygons)]
  _bv = [_GB.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p_.vertices[:] for p_ in o.data.polygons]) for o in _ms]
  for i_, o in enumerate(_ms):
    V_ = [o.matrix_world @ v.co for v in o.data.vertices][::max(1, len(o.data.vertices) // 300)]
    g_ = min(min((b_.find_nearest(v_)[1] or 9) for v_ in V_) for j_, b_ in enumerate(_bv) if j_ != i_) if len(_ms) > 1 else 0
    if g_ > 0.003: print('CRAFT_GAP %s %s %.3f m  z %.2f..%.2f' % (o.name, o.data.materials[0].name if o.data.materials else '', g_, min(v.z for v in V_), max(v.z for v in V_)))
CLEAR = [o for o in parts if o.data.materials and o.data.materials[0].get('tw_clear')]
parts[:] = [o for o in parts if o not in CLEAR]
# kept parts (every material flagged tw_keep: real scanned plants with alpha leaf cards from assets/scatter_bl) keep their
# own scan materials and UVs: an atlas bake loses the alpha cut-out, so leaves would bake as opaque cards
KEEP = [o for o in parts if o.data.materials and all(m_ is not None and m_.get('tw_keep') for m_ in o.data.materials)]
parts[:] = [o for o in parts if o not in KEEP]
# kept parts skip the join below, so they missed its smoothing too: a kept-scan tube (highward glass bridge towers, 19 Dec)
# rendered as flat facets in a close-up. Smooth them the same way, except imported scans that carry their own normals
_kp = [o for o in KEEP if not o.data.has_custom_normals]
if _kp:
  bpy.ops.object.select_all(action='DESELECT')
  for o in _kp: o.select_set(True)
  bpy.context.view_layer.objects.active = _kp[0]
  try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
  except Exception: bpy.ops.object.shade_smooth()
# one mesh, one UV atlas, baked: albedo (diffuse colour), tangent normal, roughness
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); ob = bpy.context.object; ob.name = it['id']
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
# per-part grain UVs (metres, grain along each part) were made at build time and joined as the source layer
src_uv = ob.data.uv_layers['src']
for l in list(ob.data.uv_layers):
  if l.name != 'src': ob.data.uv_layers.remove(l)
# hand-made wood is smooth between facets, crisp at real edges
try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
except Exception: bpy.ops.object.shade_smooth()
# boolean cuts (wheel arches, door shut lines) leave long thin triangles that the 50 deg smoothing blends into the flat
# panel round them: dark spikes round every car's wheel arch (13 Dec, hatchback vehicles67/95). Spec fit.smooth_deg
# re-smooths at a tighter angle (a WEIGHTED_NORMAL modifier here segfaulted craft later on: custom normals + split)
if it.get('fit', {}).get('smooth_deg'):
  try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(float(it['fit']['smooth_deg']))); print('CRAFT_SMOOTH_DEG', it['fit']['smooth_deg'])
  except Exception as e_: print('CRAFT_SMOOTH_DEG failed', e_)
bake_uv = ob.data.uv_layers.new(name='bake'); ob.data.uv_layers.active = bake_uv
# bake atlas = the grain UVs packed at one texel density (long strips per bar/hoop instead of hundreds of chips)
for l_s, l_b in zip(src_uv.data, bake_uv.data): l_b.uv = l_s.uv
# UV cells (spec fit.uv_cell, metres; off by default): pack_islands scales every island by one factor, so the LONGEST
# island sets it; a 1 km keel rib or a 96 m paving disc left ~88 % of the atlas empty (highward island 13 Dec,
# CRAFT_ATLAS area 0.116). Faces are regrouped into islands no bigger than a cell before packing.
_cell = float(F.get('uv_cell') or 0)
if _cell > 0:
  _w = [float(m_.get('tw_texel', 1.0)) if m_ is not None else 1.0 for m_ in ob.data.materials]
  for p_ in ob.data.polygons:
    _ls = list(p_.loop_indices); _c = sum((bake_uv.data[li].uv for li in _ls), bake_uv.data[_ls[0]].uv * 0) / len(_ls)
    _k = _cell / (_w[p_.material_index] if p_.material_index < len(_w) else 1.0)   # cells in metres on the part (tw_texel shrinks UVs later)
    _cx, _cy = math.floor(_c.x / _k), math.floor(_c.y / _k)
    for li in _ls: bake_uv.data[li].uv = bake_uv.data[li].uv + mathutils.Vector((_cx * 3.0 * _k, _cy * 3.0 * _k))   # cells 3 apart: no two overlap
# texel weight per material (tw_texel, default 1): huge plain surfaces (highward island keel: ~250,000 m2 of clad panels
# under a 7,000 m2 street deck) took the whole atlas at one density, leaving ~1 px per metre on the deck (benches,
# planters baked to mush, 12 Dec); their UVs shrink by the weight before packing, so the atlas goes where detail is
_tw = [float(m_.get('tw_texel', 1.0)) if m_ is not None else 1.0 for m_ in ob.data.materials]
if any(w_ != 1.0 for w_ in _tw):
  for p_ in ob.data.polygons:
    w_ = _tw[p_.material_index] if p_.material_index < len(_tw) else 1.0
    if w_ != 1.0:
      for li in p_.loop_indices: bake_uv.data[li].uv = bake_uv.data[li].uv * w_
# long strips (net cords, rails, keels: grain UVs tens of metres long and a few cm wide) set the packer's one texel
# density for every island: a 60 m cord gave the balloon envelope 10 % of the atlas (12 Dec, CRAFT_ATLAS area 0.098).
# Cut every island longer than 8x its width into pieces ~4x their width before packing (seams fall at the cuts).
import numpy as _np
def _split_strips(me, layer, aspect=8.0, piece=4.0):
  bm_ = bmesh.new(); bm_.from_mesh(me); uv_ = bm_.loops.layers.uv[layer]; bm_.faces.ensure_lookup_table()
  par = list(range(len(bm_.faces)))
  def fnd(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
  for e in bm_.edges:
    lf = e.link_faces
    if len(lf) != 2: continue
    a_, b_ = lf
    ok = True
    for v in e.verts:
      la = next(l for l in a_.loops if l.vert == v); lb = next(l for l in b_.loops if l.vert == v)
      if (la[uv_].uv - lb[uv_].uv).length > 1e-5: ok = False; break
    if ok: par[fnd(a_.index)] = fnd(b_.index)
  isl = {}
  for f in bm_.faces: isl.setdefault(fnd(f.index), []).append(f)
  n_cut = 0; tot = 0.0; ISL = []
  for fs in isl.values():
    U = _np.array([l[uv_].uv[:] for f in fs for l in f.loops]); lo_, hi_ = U.min(0), U.max(0)
    if len(U) >= 3 and max(hi_ - lo_) > 0.3:   # a thin island lying diagonally (a slanting rope) wastes its whole box: turn it onto its long axis first
      c0 = U.mean(0); w_, V_ = _np.linalg.eigh(_np.cov((U - c0).T)); d0 = V_[:, 1]; ang = math.atan2(d0[1], d0[0])
      if abs(math.sin(2 * ang)) > 0.2:
        ca, sa = math.cos(-ang), math.sin(-ang)
        for f in fs:
          for l in f.loops: x_, y_ = l[uv_].uv[0] - c0[0], l[uv_].uv[1] - c0[1]; l[uv_].uv = (c0[0] + ca * x_ - sa * y_, c0[1] + sa * x_ + ca * y_)
        U = _np.array([l[uv_].uv[:] for f in fs for l in f.loops]); lo_, hi_ = U.min(0), U.max(0)
    ISL.append((fs, lo_, hi_ - lo_)); tot += sum(f.calc_area() for f in fs)
  # any island wider than G (curved arcs: a ring's box-projected hoop is 13 m across and 3 cm wide) is cut on a G grid
  G = max(0.25, math.sqrt(max(tot, 1e-6)) / 5.0)
  for fs, lo_, ext in ISL:
    ax = int(ext[1] > ext[0]); L_, W_ = ext[ax], max(ext[1 - ax], 1e-4)
    strip = L_ >= aspect * W_ and L_ >= 0.5
    if not strip and max(ext) <= G: continue
    fe = max(max(max(l[uv_].uv[k_] for l in f.loops) - min(l[uv_].uv[k_] for l in f.loops) for k_ in (0, 1)) for f in fs)
    if fe > G:   # one face longer than a grid cell (a 20 m line is 6 long faces): it can't be cut, so it is shrunk to fit a cell (a thin line's texture stretched along it, unseen)
      k_s = G / max(ext); n_cut += 1
      for f in fs:
        for l in f.loops: l[uv_].uv = lo_ + (l[uv_].uv - mathutils.Vector(lo_)) * k_s
      continue
    seg = (max(piece * W_, 0.05), None) if strip else (G, G); n_cut += 1
    for f in fs:
      c_ = [sum(l[uv_].uv[k_] for l in f.loops) / len(f.loops) for k_ in (0, 1)]
      if strip: kk = [0, 0]; kk[ax] = int((c_[ax] - lo_[ax]) // seg[0])
      else: kk = [int((c_[k_] - lo_[k_]) // G) for k_ in (0, 1)]
      if kk[0] or kk[1]:
        for l in f.loops: q = l[uv_].uv; q[0] += kk[0] * 0.013; q[1] += kk[1] * 0.017   # pieces drawn apart: no longer one connected island
  if os.environ.get('CRAFT_UVDBG'):
    big = sorted(ISL, key=lambda t: -max(t[2]))[:8]
    for fs, lo_, ext in big: print('UVDBG island', [round(float(x), 2) for x in ext], 'faces', len(fs), 'mat', me.materials[fs[0].material_index].name if me.materials else None, 'area', round(sum(f.calc_area() for f in fs), 3))
    print('UVDBG islands', len(ISL), 'G', round(G, 2), 'total area', round(tot, 1))
  bm_.to_mesh(me); bm_.free(); return n_cut
def _uv_repair(me, layer, k=1e-3):
  """13 Dec (shared glb_audit 'uvcollapse'; household make.py uv_repair, reused): faces with real area whose UVs collapse
  to a line or point (thin cone/tube/lathe sides: 8 of 11 space crafts) read as a flat smear. Per material, box-project
  those faces in metres at the material's own median texel density on this layer; good faces are untouched."""
  bm_ = bmesh.new(); bm_.from_mesh(me); uvl = bm_.loops.layers.uv[layer]; bym = {}
  for f in bm_.faces:
    a3 = f.calc_area()
    if a3 < 1e-9: continue
    uv = [l[uvl].uv for l in f.loops]; au = 0.0
    for i in range(1, len(uv) - 1): au += 0.5 * abs((uv[i].x - uv[0].x) * (uv[i + 1].y - uv[0].y) - (uv[i + 1].x - uv[0].x) * (uv[i].y - uv[0].y))
    bym.setdefault(f.material_index, []).append((f, au / a3))
  n_fix = 0
  for mi, L_ in bym.items():
    d_ = _np.array([d for _, d in L_]); live = d_[d_ > 1e-3 * d_.max()] if d_.max() > 0 else d_
    med = float(_np.median(live)) if len(live) else 0.0
    if med <= 0 or (d_ < k * med).all(): continue
    sc_ = math.sqrt(med)
    for f, d in L_:
      if d >= k * med: continue
      n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u_, v_ = [i for i in range(3) if i != ax]
      for l in f.loops: l[uvl].uv = (l.vert.co[u_] * sc_, l.vert.co[v_] * sc_)
      n_fix += 1
  if n_fix: bm_.to_mesh(me)
  bm_.free(); return n_fix
if os.environ.get('CRAFT_UV_REPAIR', '1') == '1':
  print('CRAFT_UV_REPAIR', _uv_repair(ob.data, 'src'), _uv_repair(ob.data, 'bake'))
  bake_uv = ob.data.uv_layers['bake']; src_uv = ob.data.uv_layers['src']
if os.environ.get('CRAFT_SPLIT_STRIPS', '1') == '1':
  print('CRAFT_STRIPS split', _split_strips(ob.data, 'bake'))
  bake_uv = ob.data.uv_layers['bake']; src_uv = ob.data.uv_layers['src']
# guard (12 Dec): the packed atlas must be one tile with no stacked islands, or parts bake over each other
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
# margin as a fixed fraction of the tile (1 px at 1024): the default SCALED margin grows with island count and left a
# balloon with ~1,100 islands 8-10 % of the atlas (12 Dec; FRACTION tripled the fill on the same islands)
try: bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, margin=0.001, margin_method='FRACTION')
except TypeError: bpy.ops.uv.pack_islands(rotate=True, margin=0.002)
bpy.ops.object.mode_set(mode='OBJECT'); bake_uv = ob.data.uv_layers['bake']; src_uv = ob.data.uv_layers['src']   # edit mode reallocates the layers: old handles crash
_uv = _np.empty(len(bake_uv.data) * 2, _np.float32); bake_uv.data.foreach_get('uv', _uv); _uv = _uv.reshape(-1, 2)
_ar = 0.0
for _p in ob.data.polygons:
  _q = _uv[_p.loop_start:_p.loop_start + _p.loop_total]; _ar += 0.5 * abs(float(_np.dot(_q[:, 0], _np.roll(_q[:, 1], 1)) - _np.dot(_q[:, 1], _np.roll(_q[:, 0], 1))))
_out = float(((_uv < -1e-4) | (_uv > 1 + 1e-4)).any(1).mean())
print('CRAFT_ATLAS area %.3f outside %.4f %s' % (_ar, _out, 'PASS' if _ar <= 1.02 and _out == 0 else 'FAIL (islands stacked or off the image)'))
print('CRAFT_ATLAS_FILL %.3f %s' % (_ar, 'OK' if _ar >= 0.35 else 'LOW (one long island sets the texel density for all: split strips / tw_texel)'))
for m in M.values():   # the materials read the source UVs, the bake writes the atlas
  for nd in m.node_tree.nodes:
    if nd.type == 'TEX_COORD':
      u = m.node_tree.nodes.new('ShaderNodeUVMap'); u.uv_map = 'src'
      for l in list(nd.outputs['UV'].links): m.node_tree.links.new(u.outputs[0], l.to_socket)
out_imgs = {}
def bake(kind, data):
  im = bpy.data.images.new('bake_' + kind, RES, RES, float_buffer=False); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; out_imgs[kind] = im
  for m in M.values():
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; t.name = 'BAKE'
    uvn = m.node_tree.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'; m.node_tree.links.new(uvn.outputs[0], t.inputs[0])
    m.node_tree.nodes.active = t
  bpy.context.view_layer.objects.active = ob; ob.select_set(True)
  if kind == 'albedo':
    sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE', margin=8)
  elif kind == 'normal':
    bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=8)
  elif kind == 'ao':   # contact darkening where parts meet and in crevices, as dirt and shade gather on real things
    if sc.world is None: sc.world = bpy.data.worlds.new('w_ao')
    sc.world.light_settings.distance = float(F.get('ao_dist', os.environ.get('CRAFT_AO_DIST', '0.25'))); s0_ = sc.cycles.samples; sc.cycles.samples = 64
    bpy.ops.object.bake(type='AO', margin=8); sc.cycles.samples = s0_
  else:
    bpy.ops.object.bake(type='ROUGHNESS', margin=8)
  for m in M.values():
    for nd in list(m.node_tree.nodes):
      if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
bake('albedo', False); bake('normal', True); bake('rough', True)
if globals().get('PLATEWORK') and os.path.exists(os.path.join(os.path.dirname(VEH), 'platework.py')):   # 21 Dec: rivets, plate joints, lining in numpy (vehicles/platework.py)
  exec(open(os.path.join(os.path.dirname(VEH), 'platework.py')).read())
AO_K = float(F.get('ao', os.environ.get('CRAFT_AO', '0.6')))
if AO_K > 0:   # 11 Dec: crafted things read as 3D renders (realness z ~-4.5) while a real scan in the same shot passes; scans carry
  # their cavity shade and grime in the albedo, our tiled scans on clean parts did not. Bake AO and multiply it in (mildly).
  import numpy as _np
  bake('ao', True); _a = out_imgs.pop('ao'); _pa = _np.empty(len(_a.pixels), dtype=_np.float32); _a.pixels.foreach_get(_pa); _pa = _pa.reshape(-1, 4)[:, :1]
  _c = out_imgs['albedo']; _pc = _np.empty(len(_c.pixels), dtype=_np.float32); _c.pixels.foreach_get(_pc); _pc = _pc.reshape(-1, 4)
  _lin = _np.where(_pc[:, :3] <= 0.04045, _pc[:, :3] / 12.92, ((_pc[:, :3] + 0.055) / 1.055) ** 2.4) * (1 - AO_K * (1 - _np.clip(_pa, 0, 1)))
  _pc[:, :3] = _np.where(_lin <= 0.0031308, _lin * 12.92, 1.055 * _np.power(_np.clip(_lin, 0, 1), 1 / 2.4) - 0.055); _c.pixels.foreach_set(_pc.ravel()); _c.update()
  print('CRAFT_AO', AO_K, 'mean ao %.3f' % float(_pa.mean()))
GRIME = float(F.get('grime', os.environ.get('CRAFT_GRIME', '0.7' if F['form'] in ('bicycle', 'motorcar', 'hatchback', 'lightjet', 'glider', 'biplane', 'cart', 'plankboat', 'steamer', 'sailship', 'bus', 'motorcycle', 'cargoship', 'cruiseship', 'steamtug', 'truck', 'mobilecrane', 'coach', 'locomotive', 'packsaddle', 'goodsvan', 'carriage', 'roller', 'lifeboat', 'helicopter', 'balloon', 'speedboat', 'propplane', 'submersible', 'airliner') else '0')))
if GRIME > 0:   # used machines carry road dust and grime low down and in blotches; clean CG reads as a render (realness z -6..-10)
  import numpy as _np
  saved = {}; bb_ = [ob.matrix_world @ __import__('mathutils').Vector(c) for c in ob.bound_box]; z0_ = min(c.z for c in bb_); hg_ = float(F.get('grime_h', 0.45))
  for m in M.values():
    nt_ = m.node_tree; out_ = next(nd for nd in nt_.nodes if nd.type == 'OUTPUT_MATERIAL'); saved[m.name] = [l.from_socket for l in out_.inputs['Surface'].links]
    geo = nt_.nodes.new('ShaderNodeNewGeometry'); geo.name = 'BAKE_GEO'; sep = nt_.nodes.new('ShaderNodeSeparateXYZ'); sep.name = 'BAKE_SEP'; nt_.links.new(geo.outputs['Position'], sep.inputs[0])
    mr = nt_.nodes.new('ShaderNodeMapRange'); mr.name = 'BAKE_MR'; mr.inputs['From Min'].default_value = z0_; mr.inputs['From Max'].default_value = z0_ + hg_; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
    nt_.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nz = nt_.nodes.new('ShaderNodeTexNoise'); nz.name = 'BAKE_NZ'; nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6; nt_.links.new(geo.outputs['Position'], nz.inputs['Vector'])
    cm = nt_.nodes.new('ShaderNodeCombineXYZ'); cm.name = 'BAKE_CM'; nt_.links.new(mr.outputs[0], cm.inputs[0]); nt_.links.new(nz.outputs['Fac'], cm.inputs[1]); nt_.links.new(geo.outputs['Pointiness'], cm.inputs[2])
    em = nt_.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_EM'; nt_.links.new(cm.outputs[0], em.inputs[0]); nt_.links.new(em.outputs[0], out_.inputs['Surface'])
  im = bpy.data.images.new('bake_grime', RES, RES, float_buffer=False); im.colorspace_settings.name = 'Non-Color'
  for m in M.values():
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; t.name = 'BAKE'
    uvn = m.node_tree.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'; m.node_tree.links.new(uvn.outputs[0], t.inputs[0]); m.node_tree.nodes.active = t
  bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.bake(type='EMIT', margin=8)
  for m in M.values():
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL')
    for nd in list(m.node_tree.nodes):
      if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
    for so_ in saved[m.name]: m.node_tree.links.new(so_, out_.inputs['Surface'])
  _g = _np.empty(len(im.pixels), dtype=_np.float32); im.pixels.foreach_get(_g); _g = _g.reshape(-1, 4)
  low, nzv, cav = _np.clip(_g[:, 0], 0, 1), _np.clip(_g[:, 1], 0, 1), _np.clip(_g[:, 2], 0, 1)
  blot = _np.clip((nzv - 0.45) * 4, 0, 1)
  amt = GRIME * _np.clip(0.75 * low ** 1.5 * (0.5 + 0.5 * blot) + 0.25 * blot * 0.4 + 0.5 * _np.clip((0.5 - cav) * 4, 0, 1), 0, 0.85)   # low down, blotchy, and in crevices
  _c = out_imgs['albedo']; _pc = _np.empty(len(_c.pixels), dtype=_np.float32); _c.pixels.foreach_get(_pc); _pc = _pc.reshape(-1, 4)
  _lin = _np.where(_pc[:, :3] <= 0.04045, _pc[:, :3] / 12.92, ((_pc[:, :3] + 0.055) / 1.055) ** 2.4)
  dust = _np.array(F.get('grime_colour', (0.16, 0.13, 0.095)), _np.float32)   # dry road dust over dark paint lightens, over pale paint darkens
  _lin = _lin * (1 - amt[:, None]) + dust[None, :] * amt[:, None]
  _pc[:, :3] = _np.where(_lin <= 0.0031308, _lin * 12.92, 1.055 * _np.power(_np.clip(_lin, 0, 1), 1 / 2.4) - 0.055); _c.pixels.foreach_set(_pc.ravel()); _c.update()
  _r = out_imgs['rough']; _pr = _np.empty(len(_r.pixels), dtype=_np.float32); _r.pixels.foreach_get(_pr); _pr = _pr.reshape(-1, 4)
  _pr[:, :3] = _pr[:, :3] * (1 - amt[:, None]) + 0.85 * amt[:, None]; _r.pixels.foreach_set(_pr.ravel()); _r.update()   # dust is matt
  bpy.data.images.remove(im); print('CRAFT_GRIME', GRIME, 'mean %.3f' % float(amt.mean()))
METAL = any(m.get('tw_metal', 0) > 0 and m.users > 0 for m in M.values())
if METAL:   # painted/bare metal parts (wheels, frames): bake a metalness map too (emission = each material's metalness)
  saved = {}
  for m in M.values():
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL'); saved[m.name] = [l.from_socket for l in out_.inputs['Surface'].links]
    em = m.node_tree.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_EM'; v_ = float(m.get('tw_metal', 0)); em.inputs[0].default_value = (v_, v_, v_, 1)
    m.node_tree.links.new(em.outputs[0], out_.inputs['Surface'])
  im = bpy.data.images.new('bake_metal', RES, RES, float_buffer=False); im.colorspace_settings.name = 'Non-Color'; out_imgs['metal'] = im
  for m in M.values():
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; t.name = 'BAKE'
    uvn = m.node_tree.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'; m.node_tree.links.new(uvn.outputs[0], t.inputs[0]); m.node_tree.nodes.active = t
  bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.bake(type='EMIT', margin=8)
  for m in M.values():
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL')
    for nd in list(m.node_tree.nodes):
      if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
    for so_ in saved[m.name]: m.node_tree.links.new(so_, out_.inputs['Surface'])
# material-ID map (not shipped): one flat colour per source material, so the white-patch pass (qa/delight.py MATID=)
# judges each texel against its own material: a stainless roof beside dark paint is two materials, not a pale patch
_used = [m for m in M.values() if m.users > 0 and not m.get('tw_clear')]
if len(_used) > 1:
  saved = {}
  for k_, m in enumerate(_used, 1):
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL'); saved[m.name] = [l.from_socket for l in out_.inputs['Surface'].links]
    em = m.node_tree.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_ID'; em.inputs[0].default_value = ((k_ // 64 % 8) / 7, (k_ // 8 % 8) / 7, (k_ % 8) / 7, 1)
    m.node_tree.links.new(em.outputs[0], out_.inputs['Surface'])
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.name = 'BAKE'
    uvn = m.node_tree.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'; m.node_tree.links.new(uvn.outputs[0], t.inputs[0])
  im_id = bpy.data.images.new('bake_matid', min(RES, 1024), min(RES, 1024), float_buffer=False); im_id.colorspace_settings.name = 'Non-Color'
  for m in _used:
    t = next(nd for nd in m.node_tree.nodes if nd.name.startswith('BAKE') and nd.type == 'TEX_IMAGE'); t.image = im_id; t.interpolation = 'Closest'; m.node_tree.nodes.active = t
  bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.bake(type='EMIT', margin=2)
  for m in _used:
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL')
    for nd in list(m.node_tree.nodes):
      if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
    for so_ in saved[m.name]: m.node_tree.links.new(so_, out_.inputs['Surface'])
  im_id.filepath_raw = OUT[:-4] + '.matid.png'; im_id.file_format = 'PNG'; im_id.save(); print('CRAFT_MATID', len(_used), 'materials')
  import json as _jm; _jm.dump({m.name: [round((k_ // 64 % 8) / 7, 4), round((k_ // 8 % 8) / 7, 4), round((k_ % 8) / 7, 4)] for k_, m in enumerate(_used, 1)}, open(OUT[:-4] + '.matid.json', 'w'))   # which colour is which material (crops aim by it)
# clean-CG gate (21 Dec, factory: the era IV loco shipped pale mint, flat and spotless and read as a toy at 8-10 m on a
# phone): every painted part ('paint' in its material name) of a vehicle is judged on the final albedo per source
# material (matid map): median linear luma > CLEANCG_LUMA 0.09 = pale toy paint (real working paint is darker and less
# saturated than memory: LESSONS motor car, truck), local variation (median CV in 8x8 texel blocks) < CLEANCG_CV 0.06 =
# flat CG paint with no breakup, wear or detail. Both: FAIL; flat alone: WARN (pale alone is a real livery). Writes OUT.cleancg.json; CRAFT_CLEANCG line.
try:
  import numpy as _np, json as _jc
  _mp = OUT[:-4] + '.matid.png'; _mj = OUT[:-4] + '.matid.json'
  if os.path.exists(_mp) and os.path.exists(_mj) and any('paint' in k for k in _jc.load(open(_mj))):
    _mi = bpy.data.images.load(_mp); _w = _mi.size[0]; _q = _np.empty(_w * _w * 4, _np.float32); _mi.pixels.foreach_get(_q); _q = _q.reshape(_w, _w, 4)[..., :3]; bpy.data.images.remove(_mi)
    _al = out_imgs['albedo']; _W = _al.size[0]; _a = _np.empty(_W * _W * 4, _np.float32); _al.pixels.foreach_get(_a); _a = _a.reshape(_W, _W, 4)[..., :3]
    _f = _W // _w; _a = _a[:_w * _f, :_w * _f].reshape(_w, _f, _w, _f, 3).mean((1, 3)) if _f > 1 else _a
    _lum = _np.where(_a <= 0.04045, _a / 12.92, ((_a + 0.055) / 1.055) ** 2.4) @ _np.array([0.2126, 0.7152, 0.0722], _np.float32)
    _res = {}; _LU, _CV = float(os.environ.get('CLEANCG_LUMA', '0.09')), float(os.environ.get('CLEANCG_CV', '0.06'))
    for _nm, _col in _jc.load(open(_mj)).items():
      if 'paint' not in _nm or 'white' in _nm: continue
      _m = (_np.abs(_q - _np.array(_col, _np.float32)).max(-1) < 0.03)
      if _m.sum() < 256: continue
      _h = (_w // 8) * 8; _lb = _lum[:_h, :_h].reshape(_h // 8, 8, _h // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 64); _mb = _m[:_h, :_h].reshape(_h // 8, 8, _h // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 64).all(-1)
      _cv = float(_np.median(_lb[_mb].std(-1) / _np.maximum(_lb[_mb].mean(-1), 1e-4))) if _mb.sum() > 8 else None
      _l = float(_np.median(_lum[_m])); _pale, _flat = _l > _LU, (_cv is not None and _cv < _CV)
      _res[_nm] = {'luma': round(_l, 4), 'cv': None if _cv is None else round(_cv, 4), 'verdict': 'FAIL' if _pale and _flat else 'WARN' if _flat else 'PASS'}   # pale alone is fine (white airliner, cream bus, yellow crane)
    _jc.dump(_res, open(OUT[:-4] + '.cleancg.json', 'w'), indent=1)
    print('CRAFT_CLEANCG %s %s' % ('FAIL' if any(v['verdict'] == 'FAIL' for v in _res.values()) else 'WARN' if any(v['verdict'] == 'WARN' for v in _res.values()) else 'PASS', _res), flush=True)
except Exception as _e: print('CRAFT_CLEANCG not checked', repr(_e)[:100])
# natural wood, hide, stone and wax are never mirror-glossy: floor the baked roughness (white-patch audit, 10 Dec)
import numpy as _np
_r = out_imgs['rough']; _px = _np.empty(len(_r.pixels), dtype=_np.float32); _r.pixels.foreach_get(_px)
# 0.5 still lit slat tops white in sun (11 Dec). (A comment once swallowed the two statements below: keep them first.)
_px = _px.reshape(-1, 4); _px[:, :3] = _np.maximum(_px[:, :3], float(F.get("rough_min", os.environ.get("CRAFT_ROUGH_MIN", "0.65")))); _r.pixels.foreach_set(_px.ravel()); _r.update()
for k, im in out_imgs.items(): im.filepath_raw = os.path.join(os.path.dirname(OUT), 'craft_%s.png' % k); im.file_format = 'PNG'; im.save()
# final single material on the atlas
fm = bpy.data.materials.new('baked'); fm.use_nodes = True; n = fm.node_tree.nodes; L = fm.node_tree.links; b = n['Principled BSDF']
uvn = n.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'
def tex(k):
  t = n.new('ShaderNodeTexImage'); t.image = out_imgs[k]; L.new(uvn.outputs[0], t.inputs[0]); return t
L.new(tex('albedo').outputs[0], b.inputs['Base Color'])
if METAL:   # glTF has ONE metallicRoughness texture (G rough, B metal): two separate images exported the rough map as metal
  # too (vehicles26: rubber tyres came out 70% metallic, silver-white in sun). Pack them into one image first.
  _m = out_imgs['metal']; _pm = _np.empty(len(_m.pixels), dtype=_np.float32); _m.pixels.foreach_get(_pm); _pm = _pm.reshape(-1, 4)
  _pk = _np.ones_like(_px); _pk[:, 1] = _px[:, 0]; _pk[:, 2] = _pm[:, 0]; _pk[:, 0] = 1.0
  _o = bpy.data.images.new('bake_mr', _r.size[0], _r.size[1], alpha=False); _o.colorspace_settings.name = 'Non-Color'; _o.pixels.foreach_set(_pk.ravel()); _o.update()
  _o.filepath_raw = os.path.join(os.path.dirname(OUT), 'craft_mr.png'); _o.file_format = 'PNG'; _o.save(); out_imgs['mr'] = _o
  sp_ = n.new('ShaderNodeSeparateColor'); L.new(tex('mr').outputs[0], sp_.inputs[0]); L.new(sp_.outputs['Green'], b.inputs['Roughness']); L.new(sp_.outputs['Blue'], b.inputs['Metallic'])
else: L.new(tex('rough').outputs[0], b.inputs['Roughness'])
# dry weathered wood, bark, hide and rough stone are porous and dusty: almost no mirror-like sheen. At the default
# specular level (0.5) the bright sky reflecting off every upward face at a low camera turned the sledge deck grey-white
# (owner 11 Dec, twice); a real scanned ladder went white on top the same way. Waxed items keep some.
_dry_lv = float(os.environ.get('CRAFT_SPEC', '0.0'))   # wax keeps its own sheen through the map (was 0.3 on the whole atlas)
# Per-part sheen from the shared word list (qa/material_words.json, 12 Dec): one atlas carries clear-coat paint, glass,
# plastic lenses, rubber and seat cloth, and one specular value for all of them either dulled the lacquer and lenses
# (motor car: everything 0) or made tyres and cloth glossy (hatchback: everything 1.0). A material may set tw_spec
# (glTF specularFactor) itself: a clear-coated paint is lacquer although the word 'paint' alone means natural sheen.
# Blender 'Specular IOR Level' = specularFactor / 2. Dry parts keep the craft level above (sledge tops, owner 11 Dec).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import material_words as _MW
def _lv(m):
  if m.get('tw_spec') is not None: return float(m['tw_spec']) / 2
  c = _MW.classify(m.name, float(m.get('tw_metal', 0)))
  return {'dielectric': 0.5, 'semi': 0.25}.get(c, _dry_lv)   # metal ignores specular: no map just for it
_sp_used = [m for m in M.values() if m.users > 0 and not m.get('tw_clear')]
_lvs = {m.name: _lv(m) for m in _sp_used}
_cls = {m.name: ('lacquer' if m.get('tw_spec', 0) >= 0.8 else _MW.classify(m.name, float(m.get('tw_metal', 0)))) for m in _sp_used}
if F.get('spec_level') is not None and len(set(_lvs.values())) <= 1: _lvs = {k: float(F['spec_level']) for k in _lvs}   # old single-value specs
_coat_by = {}
if len(set(round(v, 3) for v in _lvs.values())) > 1:
  saved = {}
  for m in _sp_used:
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL'); saved[m.name] = [l.from_socket for l in out_.inputs['Surface'].links]
    em = m.node_tree.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_EM'; v_ = min(1.0, _lvs[m.name] * 2); em.inputs[0].default_value = (v_, v_, v_, 1)
    m.node_tree.links.new(em.outputs[0], out_.inputs['Surface'])
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.name = 'BAKE'
    uvn_ = m.node_tree.nodes.new('ShaderNodeUVMap'); uvn_.uv_map = 'bake'; m.node_tree.links.new(uvn_.outputs[0], t.inputs[0])
  im_sp = bpy.data.images.new('bake_spec', min(RES, 512), min(RES, 512), alpha=True, float_buffer=False); im_sp.colorspace_settings.name = 'Non-Color'
  for m in _sp_used:
    t = next(nd for nd in m.node_tree.nodes if nd.name == 'BAKE'); t.image = im_sp; m.node_tree.nodes.active = t
  for o_ in bpy.context.selected_objects: o_.select_set(False)
  bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.bake(type='EMIT', margin=8)
  for m in _sp_used:
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL')
    for nd in list(m.node_tree.nodes):
      if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
    for so_ in saved[m.name]: m.node_tree.links.new(so_, out_.inputs['Surface'])
  # glTF reads specularFactor from the texture's ALPHA (RGB is specular colour): alpha = factor, white RGB, and the
  # same Alpha x 0.5 node the Blender importer builds, so export and re-import (lod.py) keep factor 1.0 = level 0.5
  _ps = _np.empty(len(im_sp.pixels), dtype=_np.float32); im_sp.pixels.foreach_get(_ps); _ps = _ps.reshape(-1, 4); _ps[:, 3] = _ps[:, 0]; _ps[:, :3] = 1.0
  im_sp.pixels.foreach_set(_ps.ravel()); im_sp.update()
  im_sp.filepath_raw = os.path.join(os.path.dirname(OUT), 'craft_spec.png'); im_sp.file_format = 'PNG'; im_sp.save(); out_imgs['spec'] = im_sp
  _mm = n.new('ShaderNodeMath'); _mm.operation = 'MULTIPLY'; _mm.inputs[1].default_value = 0.5
  L.new(tex('spec').outputs['Alpha'], _mm.inputs[0]); L.new(_mm.outputs[0], b.inputs['Specular IOR Level'])
  print('CRAFT_SPEC_MAP', {k: round(v * 2, 2) for k, v in sorted(_lvs.items())})
  _coat_by = {m.name: float(m['tw_coat']) for m in _sp_used if m.get('tw_coat') is not None}   # Duet b3 car realism 16 Dec
  if _coat_by:   # a material that sets tw_coat (car paint) gets the coat, whatever its base specular: real car paint is a
    # diffuse/metallic base with a LOW dielectric sheen under one sharp coat; the old mask (coat where spec 1.0) put the coat
    # over a full-spec base, doubling every sky reflection (hatchback white roof, 13 Dec). Baked the same way as the spec map.
    for m in _sp_used:
      out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL'); saved[m.name] = [l.from_socket for l in out_.inputs['Surface'].links]
      em = m.node_tree.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_EM'; v_ = min(1.0, _coat_by.get(m.name, 0.0)); em.inputs[0].default_value = (v_, v_, v_, 1)
      m.node_tree.links.new(em.outputs[0], out_.inputs['Surface'])
      t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.name = 'BAKE'
      uvn_ = m.node_tree.nodes.new('ShaderNodeUVMap'); uvn_.uv_map = 'bake'; m.node_tree.links.new(uvn_.outputs[0], t.inputs[0])
    im_cb = bpy.data.images.new('bake_coatmask', im_sp.size[0], im_sp.size[1], alpha=True, float_buffer=False); im_cb.colorspace_settings.name = 'Non-Color'
    for m in _sp_used:
      t = next(nd for nd in m.node_tree.nodes if nd.name == 'BAKE'); t.image = im_cb; m.node_tree.nodes.active = t
    for o_ in bpy.context.selected_objects: o_.select_set(False)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.bake(type='EMIT', margin=8)
    for m in _sp_used:
      out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL')
      for nd in list(m.node_tree.nodes):
        if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
      for so_ in saved[m.name]: m.node_tree.links.new(so_, out_.inputs['Surface'])
    _cm = _np.empty(len(im_cb.pixels), dtype=_np.float32); im_cb.pixels.foreach_get(_cm); _cm = _cm.reshape(-1, 4)[:, 0]; bpy.data.images.remove(im_cb)
  if F.get('clearcoat') or _coat_by:   # owner gap sheet 12 Dec: car paint read flat. Clear-coated paint = a glossy dielectric coat over a
    # rougher base: glTF KHR_materials_clearcoat (Coat Weight from an image's R; coat roughness constant). Coat where the
    # spec map says lacquer/dielectric (factor 1.0: paint, lenses), none on rubber, trim, cloth.
    _ct = _np.zeros((len(_ps), 4), dtype=_np.float32); _ct[:, :3] = ((_cm >= 0.5) if _coat_by else (_ps[:, 3] >= 0.99))[:, None]; _ct[:, 3] = 1.0
    im_ct = bpy.data.images.new('bake_coat', im_sp.size[0], im_sp.size[1], alpha=False, float_buffer=False); im_ct.colorspace_settings.name = 'Non-Color'
    im_ct.pixels.foreach_set(_ct.ravel()); im_ct.update(); im_ct.filepath_raw = os.path.join(os.path.dirname(OUT), 'craft_coat.png'); im_ct.file_format = 'PNG'; im_ct.save(); out_imgs['coat'] = im_ct
    _tc = n.new('ShaderNodeTexImage'); _tc.image = im_ct; _uc = n.new('ShaderNodeUVMap'); _uc.uv_map = 'bake'; L.new(_uc.outputs[0], _tc.inputs[0])
    L.new(_tc.outputs['Color'], b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = float(F.get('coat_rough', 0.03)); b.inputs['Coat IOR'].default_value = 1.5
    print('CRAFT_COAT', round(float(_ct[:, 0].mean()), 3))
else:
  b.inputs['Specular IOR Level'].default_value = next(iter(_lvs.values()), _dry_lv)
# name says the glossiest finish on the atlas, so low_spec/glb_audit never cap the map's lacquer and glass
_top = max(_cls.values(), key=lambda c: {'lacquer': 3, 'dielectric': 3, 'semi': 1}.get(c, 0)) if _cls else 'dry'
if (_top in ('lacquer', 'dielectric') and max(_lvs.values(), default=0) >= 0.45) or _coat_by: fm.name = 'baked_lacquer'   # a coated paint is lacquer though its base sheen is low
elif _top == 'semi' and max(_lvs.values(), default=0) >= 0.2: fm.name = 'baked_wax'
if METAL and float(_pm[:, 0].mean()) >= 0.5: fm.name = 'baked_metal' + ('_lacquer' if fm.name == 'baked_lacquer' else '')   # mostly bare metal (a steel mast): named so glb_audit/low_spec read it as metal (12 Dec: 'metalness 0.81 on a non-metal')
nm = n.new('ShaderNodeNormalMap'); nm.uv_map = 'bake'; L.new(tex('normal').outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
ob.data.materials.clear(); ob.data.materials.append(fm)
ob.data.uv_layers.remove(ob.data.uv_layers['src']); ob.data.uv_layers['bake'].active_render = True
ob.name = 'raw'
if CLEAR:
  bpy.ops.object.select_all(action='DESELECT')
  for o in CLEAR:
    # 15 Dec (step 1, sky-tram glass uvcollapse 1.3%): a fresh 'bake' layer gives every face the default unit square,
    # so triangles and n-gons (pane rims, curved nose panes) got two corners on one UV point. Keep the part's own metre
    # box UVs ('src') as its 'bake' layer and box-project any face that still collapses (_uv_repair).
    ls_ = list(o.data.uv_layers)
    for l in ls_[1:]: o.data.uv_layers.remove(l)
    if ls_: o.data.uv_layers[0].name = 'bake'
    else:
      uvl_ = o.data.uv_layers.new(name='bake')
      for p_ in o.data.polygons:
        ax_ = max(range(3), key=lambda k_: abs(p_.normal[k_])); u_, v_ = [k_ for k_ in range(3) if k_ != ax_]
        for li_ in p_.loop_indices: co_ = o.data.vertices[o.data.loops[li_].vertex_index].co; uvl_.data[li_].uv = (co_[u_], co_[v_])
    _uv_repair(o.data, 'bake'); o.select_set(True)
  bpy.context.view_layer.objects.active = CLEAR[0]
  if len(CLEAR) > 1: bpy.ops.object.join()
  gl = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
  bpy.ops.object.select_all(action='DESELECT'); gl.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob
  bpy.ops.object.join(); ob = bpy.context.object; ob.name = 'raw'; print('CRAFT_CLEAR', len(CLEAR), 'glass parts')
if KEEP:
  bpy.ops.object.select_all(action='DESELECT')
  for o in KEEP:
    ls_ = list(o.data.uv_layers)
    for l in ls_[1:]: o.data.uv_layers.remove(l)
    if ls_: o.data.uv_layers[0].name = 'bake'
    else: o.data.uv_layers.new(name='bake')
    o.select_set(True)
  bpy.context.view_layer.objects.active = KEEP[0]
  if len(KEEP) > 1: bpy.ops.object.join()
  kp = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
  bpy.ops.object.select_all(action='DESELECT'); kp.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob
  bpy.ops.object.join(); ob = bpy.context.object; ob.name = 'raw'; print('CRAFT_KEEP', len(KEEP), 'scanned plant parts')
if DOORS:   # split every opening panel back out of the baked mesh: own node, same atlas material, hinge in movers.json
  ob.data.update(); at_ = ob.data.attributes.get('tw_mv'); vals = [0] * len(ob.data.polygons)
  if at_ is not None: at_.data.foreach_get('value', vals)
  for k, m_ in enumerate(DOORS):
    for p_, v_ in zip(ob.data.polygons, vals): p_.select = (v_ == k + 1)
    if not any(v_ == k + 1 for v_ in vals): print('CRAFT_DOOR_EMPTY', m_['name']); continue
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT')
    for p_, v_ in zip(ob.data.polygons, vals): p_.select = (v_ == k + 1)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    dn_ = [o for o in bpy.context.selected_objects if o != ob][0]; dn_.name = 'mv_' + m_['name']
    ob.data.update(); at_ = ob.data.attributes.get('tw_mv'); vals = [0] * len(ob.data.polygons); at_.data.foreach_get('value', vals)
  for o in bpy.context.scene.objects:
    if o.type == 'MESH' and o.data.attributes.get('tw_mv') is not None: o.data.attributes.remove(o.data.attributes['tw_mv'])
  def _r5(v): return [round(float(x), 5) for x in v] if v is not None else None
  def _mvj(m_):
    if m_['kind'] == 'door':
      return {'name': m_['name'], 'node': 'mv_' + m_['name'], 'kind': 'door', 'pivot': _r5(m_['pivot']), 'axis': _r5(m_['axis']),
              'open_deg': m_['open_deg'], 'rest': m_.get('rest', 'shut'), 'slide': _r5(m_.get('slide')), 'plug': _r5(m_.get('plug'))}
    if m_['kind'] == 'rotor':   # node origin on the shaft, axis = the shaft: the game spins it (rpm in the spec)
      return {'name': m_['name'], 'node': 'mv_' + m_['name'], 'kind': 'rotor', 'pivot': _r5(m_['pivot']), 'axis': _r5(m_['axis']), 'open_deg': None, 'rest': 'shut', 'rpm': m_.get('rpm')}
    # wheel: node origin on its centre, axis = axle; steer part (fork, bars): origin on the steering head, axis = steering axis
    st_ = m_.get('steer_axis'); sp_ = m_.get('steer_pivot') or (m_['centre'] if st_ else None)
    piv_ = m_['centre'] if m_['kind'] == 'wheel' else (sp_ or m_['centre'])
    ax_ = m_['axis'] if m_['kind'] == 'wheel' else (st_ or [0, 0, 1])
    return {'name': m_['name'], 'node': 'mv_' + m_['name'], 'kind': m_['kind'], 'pivot': _r5(piv_), 'axis': _r5(ax_), 'open_deg': None, 'rest': 'shut',
            'R': round(float(m_.get('R', 0)), 4) if m_['kind'] == 'wheel' else None, 'steer_axis': _r5(st_), 'steer_pivot': _r5(sp_),
            'suspended': bool(m_.get('suspended', True)), 'bump_dir': _r5(m_.get('bump_dir') or [0, 0, 1]), 'phase': m_.get('phase')}
  json.dump([_mvj(m_) for m_ in DOORS], open(OUT[:-4] + '.movers.json', 'w'), indent=1)
  print('CRAFT_DOORS', len(DOORS), ' '.join(m_['name'] for m_ in DOORS))
elif ob.data.attributes.get('tw_mv') is not None: ob.data.attributes.remove(ob.data.attributes['tw_mv'])
def _outward_all():   # 18 Dec (shared qa/inverted.py): flip any closed island wound inside-out (negative signed volume) before export
  import bmesh as _bm
  nflip = 0
  for o_ in bpy.context.scene.objects:
    if o_.type != 'MESH' or not o_.data.polygons: continue
    bm_ = _bm.new(); bm_.from_mesh(o_.data); bm_.faces.ensure_lookup_table(); seen_ = set(); flip_ = []
    for f0 in bm_.faces:
      if f0.index in seen_: continue
      isl, st = [], [f0]; seen_.add(f0.index)
      while st:
        f = st.pop(); isl.append(f)
        for e in f.edges:
          for g in e.link_faces:
            if g.index not in seen_: seen_.add(g.index); st.append(g)
      if not all(len(e.link_faces) == 2 for f in isl for e in f.edges): continue   # open island: not judged
      vol = sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in isl for i in range(1, len(f.verts) - 1)) / 6.0
      if vol * (1 if o_.matrix_world.determinant() >= 0 else -1) < -1e-9: flip_ += isl
    # 19 Dec (highward): flipping a whole island by its volume sign is wrong when the island's winding is MIXED (welded
    # lamp body + bezel + lens): the sign follows the biggest part and the right-way faces turned in (island warning
    # lenses faced away from their beams; fit 'no lens facing its beam'). Make each flagged island consistent and
    # outward with recalc (normal_update first) instead of reversing it.
    if flip_:
      bm_.normal_update(); _bm.ops.recalc_face_normals(bm_, faces=flip_); bm_.to_mesh(o_.data); o_.data.update(); nflip += 1
    bm_.free()
  print('CRAFT_OUTWARD flipped islands in', nflip, 'objects')
_outward_all()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='WEBP', use_selection=False)
if FEAT:
  vs_ = [o_.matrix_world @ v.co for o_ in bpy.context.scene.objects if o_.type == 'MESH' for v in o_.data.vertices]; lo_ = [min(v[k] for v in vs_) for k in range(3)]; hi_ = [max(v[k] for v in vs_) for k in range(3)]
  def _fx(f):
    d = dict(f); d['frac'] = [round((f['pos'][k] - lo_[k]) / max(1e-6, hi_[k] - lo_[k]), 4) for k in range(3)]; del d['pos']
    if 'dir' in d: d['dir'] = [round(float(x), 4) for x in d['dir']]
    return d
  json.dump([_fx(f) for f in FEAT], open(OUT[:-4] + '.features.json', 'w'), indent=1); print('CRAFT_FEATURES', len(FEAT), ' '.join(f['name'] for f in FEAT))
if USE:
  vs_ = [o_.matrix_world @ v.co for o_ in bpy.context.scene.objects if o_.type == 'MESH' for v in o_.data.vertices]; lo_ = [min(v[k] for v in vs_) for k in range(3)]; hi_ = [max(v[k] for v in vs_) for k in range(3)]
  json.dump([{'kind': u[0], 'frac': [round((u[1 + k] - lo_[k]) / max(1e-6, hi_[k] - lo_[k]), 4) for k in range(3)]} for u in USE],
            open(OUT[:-4] + '.use.json', 'w'), indent=1)
if 'ASM_REPORT' in globals(): json.dump(ASM_REPORT, open(OUT[:-4] + '.assembly.json', 'w'), indent=1)   # invention parts, fasteners, build checks
print('CRAFT_DONE', len(ob.data.polygons), 'faces', 'use points', len(USE))
if len(a) > 5:
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.62, 0.66, 1)
  bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(30))); bpy.context.object.data.energy = 3.5
  bpy.ops.object.camera_add(location=(D * 1.9, -D * 1.9, D * 1.25)); c = bpy.context.object; sc.camera = c
  c.rotation_euler = (mathutils.Vector((0, 0, R)) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 45
  sc.view_settings.view_transform = 'AgX'; sc.cycles.samples = 48; sc.render.resolution_x = sc.render.resolution_y = 1024
  sc.render.filepath = a[5]; bpy.ops.render.render(write_still=True); print('CRAFT_REF', a[5])
