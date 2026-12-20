# Hero LODs of a scan-first figure for phones (face/skin thread, 20 Dec; launch budget: LOD0 ~60k tris all in, LOD1
# ~15k, base colour 2K (4K high tier), data maps 1K, phone glb < 8 MB). The scan mesh is decimated (collapse, UVs and
# skin weights kept, the face protected: Head-weighted faces keep FACE_KEEP x the ratio), and the lost relief is baked
# into a tangent normal map from the full scan (Cycles, rest pose). The backing body is decimated harder (mostly hidden).
#   blender -b -P game_lod.py -- IN.glb OUT_DIR [BODY_TRIS 38000] [LOD1_TRIS 10000]
# OUT_DIR/lod0_nrm.png, lod1_nrm.png and OUT_DIR/body_lod0.blend / body_lod1.blend (meshes ready for game_pack.py)
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]; T0 = int(A[2]) if len(A) > 2 else 38000; T1 = int(A[3]) if len(A) > 3 else 10000
E = lambda k, d: os.environ.get(k, d); os.makedirs(OUT, exist_ok=True); NPX = int(E('NRM_PX', '1024'))
def load():
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
  for o in list(bpy.data.objects):
    if o.type == 'MESH' and len(o.data.vertices) < 100: bpy.data.objects.remove(o, do_unlink=True)
def tri_count(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def decimate(o, target, face_keep=1.0):
  # the scan comes as UV-split islands: collapsing open island borders tears cracks, so weld them first (UVs are per
  # face corner and survive the weld; the seam stays a UV seam)
  import bmesh
  if E('WELD', '1') == '1': bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=float(E('WELD_MM', '0.2')) / 1000); bm.to_mesh(o.data); bm.free(); o.data.update()
  n = tri_count(o)
  if n <= target: return
  ratio = target / n
  if face_keep > 1 and 'Head' in o.vertex_groups:   # protect the face: decimate the rest harder
    vg = o.vertex_groups.new(name='_keep'); gi = o.vertex_groups['Head'].index
    for v in o.data.vertices:
      w = next((g.weight for g in v.groups if g.group == gi), 0.0); vg.add([v.index], 1.0 - min(1.0, w), 'REPLACE')
  m = o.modifiers.new('dec', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.use_collapse_triangulate = True
  if face_keep > 1 and '_keep' in o.vertex_groups:
    m.vertex_group = '_keep'; m.vertex_group_factor = float(E('FACE_FACTOR', '6')); m.invert_vertex_group = False
  m.ratio = ratio
  bpy.context.view_layer.objects.active = o
  for _ in range(6):   # the vertex-group factor shifts the result: re-aim the ratio on the measured count
    dg = bpy.context.evaluated_depsgraph_get(); got = len(o.evaluated_get(dg).to_mesh().loop_triangles) if False else None
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); got = len(me.loop_triangles); e.to_mesh_clear()
    if abs(got - target) / target < 0.05: break
    m.ratio = min(1.0, m.ratio * target / max(got, 1))
  arm_mods = [x for x in o.modifiers if x.type == 'ARMATURE']
  for x in arm_mods: x.show_viewport = False
  bpy.ops.object.modifier_apply(modifier='dec')
  for x in arm_mods: x.show_viewport = True
  if '_keep' in o.vertex_groups: o.vertex_groups.remove(o.vertex_groups['_keep'])
def bake_normal(hi, lo, path):
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
  img = bpy.data.images.new('nrm', NPX, NPX); img.colorspace_settings.name = 'Non-Color'; img.generated_color = (0.5, 0.5, 1, 1)
  for m in lo.data.materials:
    nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; nt.nodes.active = n
  for x in hi.modifiers: x.show_render = x.show_viewport = False
  for x in lo.modifiers: x.show_render = x.show_viewport = False
  bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
  sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = float(E('CAGE_MM', '4')) / 1000; sc.render.bake.max_ray_distance = 0.012
  sc.render.bake.margin = 4
  bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
  img.filepath_raw = path; img.file_format = 'PNG'; img.save()
  for x in lo.modifiers: x.show_render = x.show_viewport = True
  for m in lo.data.materials:   # wire it
    nt = m.node_tree; b = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None); t = next(x for x in nt.nodes if x.type == 'TEX_IMAGE' and x.image == img)
    if b and m.name.startswith('skin_scan'):
      nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    elif b is None or not m.name.startswith('skin_scan'): nt.nodes.remove(t)
rep = {}
for lod, tgt in (('lod0', T0), ('lod1', T1)):
  load(); scan = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
  back = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_back')), None)
  hi = scan.copy(); hi.data = scan.data.copy(); bpy.context.scene.collection.objects.link(hi); hi.name = 'hi'
  decimate(scan, tgt, face_keep=2 if lod == 'lod0' else 1)
  if back is not None: decimate(back, max(800, int(tgt * 0.06)))
  if lod == 'lod1':
    for o in list(bpy.data.objects):
      if o.type == 'MESH' and o.name.endswith('_lashes'): bpy.data.objects.remove(o, do_unlink=True)   # 8 m+: lashes invisible
  bake_normal(hi, scan, os.path.join(OUT, '%s_nrm.png' % lod))
  bpy.data.objects.remove(hi, do_unlink=True)
  rep[lod] = {o.name: tri_count(o) for o in bpy.data.objects if o.type == 'MESH'}
  bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'body_%s.blend' % lod), compress=True)
print('GAME_LOD', json.dumps(rep))
