# Offline exterior look (CPU Cycles): 3/4 front view + a close-up of the front corner (eaves, gutter, downpipe, reveals).
# Scan materials that fell back to flat grey (Poly Haven blocked here) get preview colours by name. Preview only.
#   python exterior_shot.py -- IN.glb OUTPREFIX [RES]
import bpy, sys, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUTP = A[0], A[1]; RES = int(A[2]) if len(A) > 2 else 900
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 0.75); sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -1.1
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA' if 'NISHITA' in [i.identifier for i in sky.bl_rna.properties['sky_type'].enum_items] else sky.sky_type
try: sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(215)
except Exception: pass
nt.links.new(sky.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = 0.35
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.2; sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(55), 0, math.radians(-40))
gp = bpy.data.meshes.new('g'); gp.from_pydata([(-90, -90, -0.012), (90, -90, -0.012), (90, 90, -0.012), (-90, 90, -0.012)], [], [(0, 1, 2, 3)])
go = bpy.data.objects.new('ground', gp); sc.collection.objects.link(go); gm = bpy.data.materials.new('gm'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.13, 0.05, 1); gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95; gp.materials.append(gm)
COL = [('brick', (0.3, 0.1, 0.065)), ('granite', (0.09, 0.09, 0.1)), ('sandstone', (0.6, 0.53, 0.4)), ('stone_wall', (0.42, 0.38, 0.31)), ('stacked_stone', (0.42, 0.38, 0.31)),
       ('stucco', (0.74, 0.7, 0.62)), ('plaster', (0.75, 0.72, 0.66)), ('slate', (0.1, 0.11, 0.13)), ('clay_roof', (0.33, 0.12, 0.07)), ('grey_roof', (0.17, 0.17, 0.18)),
       ('thatch', (0.36, 0.28, 0.16)), ('concrete', (0.42, 0.42, 0.4)), ('gravel', (0.13, 0.13, 0.13)), ('paving', (0.33, 0.32, 0.3)), ('path', (0.33, 0.31, 0.28)),
       ('pavement', (0.33, 0.33, 0.32)), ('wood', (0.24, 0.15, 0.09)), ('plank', (0.3, 0.2, 0.12)), ('door', (0.22, 0.13, 0.08)), ('tile', (0.45, 0.44, 0.42))]
COL += [('white_stucco', (0.72, 0.69, 0.62)), ('cast_stone', (0.62, 0.59, 0.53)), ('dressed_stone', (0.58, 0.55, 0.49)), ('precast', (0.52, 0.52, 0.5)),
        ('flashing', (0.05, 0.055, 0.06)), ('gutter', None), ('eaves', None), ('glass', (0.02, 0.03, 0.035)), ('joinery', (0.8, 0.79, 0.75)),
        ('rough_plaster', (0.46, 0.38, 0.28)), ('daub', (0.46, 0.38, 0.28)), ('mud', (0.2, 0.15, 0.1)), ('chimney', (0.3, 0.11, 0.07)), ('metal', (0.2, 0.2, 0.2)), ('render', (0.7, 0.68, 0.63))]
COL.sort(key=lambda kv: -len(kv[0]))
for m in bpy.data.materials:
  if not m.use_nodes: continue
  bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if not bs: continue
  nm = m.name.lower(); src = None
  if bs.inputs['Base Color'].is_linked:
    src = bs.inputs['Base Color'].links[0].from_node
  imgs = [n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
  if any(im.size[0] > 16 for im in imgs): continue   # a real scan (OFFLINE_SCANS=1 builds): keep it, only 8x8 stand-ins get preview colours
  nm += ' ' + ' '.join(im.name.lower() for im in imgs)   # era I materials are named by use ('daub'), their images by scan
  for k, rgb in COL:
    if k in nm:
      if rgb is None: break                       # keep exported factor (flat paint colour)
      mix_ = src if src is not None and src.type == 'MIX' and any(l.from_node.type in ('ATTRIBUTE', 'VERTEX_COLOR') for i in src.inputs for l in i.links) else None
      if mix_ is not None:   # keep the importer's COLOR_0 multiply (the weathering): swap only the stand-in image for the preview colour
        for i in mix_.inputs:
          if i.type != 'RGBA' or not i.enabled or any(l.from_node.type in ('ATTRIBUTE', 'VERTEX_COLOR') for l in i.links): continue
          for l in list(i.links): m.node_tree.links.remove(l)
          i.default_value = (*rgb, 1)
        for l in list(bs.inputs['Normal'].links): m.node_tree.links.remove(l)
      else:
        for l in list(bs.inputs['Base Color'].links) + list(bs.inputs['Normal'].links): m.node_tree.links.remove(l)   # an 8x8 stand-in normal map tilts the shading normal backwards (renders black)
      bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = 0.1 if k == 'glass' else 0.85; break
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in sc.objects:
  if o.type != 'MESH' or o is go: continue
  for v in o.bound_box: p = o.matrix_world @ Vector(v); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def look(pos, tgt, lens):
  cam.location = pos; cam.data.lens = lens; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
c = (lo + hi) / 2; dim = max(hi.x - lo.x, hi.z - lo.z * 0, hi.y - lo.y)
az = math.radians(-32); dist = max(hi.x - lo.x, hi.z) * 1.9 + 6
look(Vector((c.x + math.sin(az) * dist, lo.y - math.cos(az) * dist * 0.95, 1.7 + dist * 0.1)), Vector((c.x, c.y, hi.z * 0.42)), 40)
sc.render.filepath = OUTP + '_out.png'; bpy.ops.render.render(write_still=True)
ztop = max((o.matrix_world @ Vector(v)).z for o in sc.objects if o.type == 'MESH' and o.name.startswith(('roof', 'parapet', 'eaves')) for v in o.bound_box) if any(o.name.startswith(('roof', 'parapet', 'eaves')) for o in sc.objects) else hi.z
walls = [o for o in sc.objects if o.name.startswith('f') and o.name.endswith('walls_ext')] or [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('wall')]   # era I longhouse: wall_* runs
zw = max((o.matrix_world @ Vector(v)).z for o in walls for v in o.bound_box)
tgt = Vector((lo.x + 1.4, lo.y + 0.6, zw - 1.3))
look(tgt + Vector((-2.6, -4.6, 0.2)), tgt, 35)
sc.render.filepath = OUTP + '_close.png'; bpy.ops.render.render(write_still=True)
# wall detail: the front face at eye height (daub coat, cracks, sill beam, plinth), looking a little along the wall
wl = Vector((1e9,) * 3); wh = Vector((-1e9,) * 3)
for o in walls:
  for v in o.bound_box: p = o.matrix_world @ Vector(v); wl = Vector(map(min, wl, p)); wh = Vector(map(max, wh, p))
tgt = Vector((wl.x + (wh.x - wl.x) * 0.3, wl.y, 1.0))
look(tgt + Vector((-1.2, -3.4, 0.55)), tgt, 30)
sc.render.filepath = OUTP + '_wall.png'; bpy.ops.render.render(write_still=True)
import os
if os.environ.get('SHOT_REAR') == '1':   # 3/4 view of the back (the north side in the default layout: algae, moss, drips)
  az = math.radians(148); dist = max(hi.x - lo.x, hi.z) * 1.9 + 6
  look(Vector((c.x + math.sin(az) * dist, hi.y - math.cos(az) * dist * 0.95, 1.7 + dist * 0.1)), Vector((c.x, c.y, hi.z * 0.42)), 40)
  sc.render.filepath = OUTP + '_rear.png'; bpy.ops.render.render(write_still=True)
print('SHOT_DONE', OUTP)
