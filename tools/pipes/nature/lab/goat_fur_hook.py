# shot hook (exec'd with obs): split eyeballs/lids off the goat body (they must stay bare and wet), then grow fibre fur
# on the body with fibres/fur.py. FUR env = json opts (lab/goat_fur.json).
import bpy, os, sys, json, bmesh
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(os.environ.get('GOAT_LAB', __file__ if '__file__' in globals() else '.'))), '..', '..', 'fibres'))
_fp = os.environ.get('FUR_PY'); exec(open(_fp).read().split("if 'obs' in globals()")[0])
_o = json.loads(open(os.environ['FUR']).read()) if os.path.exists(os.environ.get('FUR', '')) else json.loads(os.environ.get('FUR', '{}'))
_sc = bpy.context.scene; _sc.cycles.samples = int(_o.pop('samples', 128)); _sc.cycles.use_denoising = bool(_o.pop('denoise', False))
for _m in [x for x in obs if x.type == 'MESH']:
  _bare = [i for i, s in enumerate(_m.material_slots) if s.material and s.material.name.split('.')[0] in ('goat_eye', 'goat_lid', 'goat_horn')]
  if _bare:
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = _m; _m.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
    for i in _bare: _m.active_material_index = i; bpy.ops.object.material_slot_select()
    bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
  _eyes = [x for x in bpy.data.objects if x.type == 'MESH' and x is not _m and any(sl.material and sl.material.name.startswith('goat_eye') for sl in x.material_slots)]
  _ec = []
  for _x in _eyes:   # eyeball centres (each eye = one connected sphere; split by side)
    import numpy as _np
    _v = _np.array([_x.matrix_world @ v.co for v in _x.data.vertices]); _mx = _np.median(_v[:, 0])
    for _s in (_v[:, 0] < _mx, _v[:, 0] >= _mx):
      if _s.any(): _ec.append(_v[_s].mean(0))
  _src = _m
  if _ec:   # fibres must not grow over the cornea: sample roots on a copy with the eye surround cut out (copy hidden in render)
    _src = _m.copy(); _src.data = _m.data.copy(); bpy.context.scene.collection.objects.link(_src); _src.hide_render = True
    _bm = bmesh.new(); _bm.from_mesh(_src.data); _bm.transform(_src.matrix_world); _bm.faces.ensure_lookup_table(); _R = float(_o.pop('eye_clear_m', 0.03))
    _kill = [f for f in _bm.faces if min(((f.calc_center_median() - __import__('mathutils').Vector(c)).length for c in _ec)) < _R]
    _bm.transform(_src.matrix_world.inverted()); bmesh.ops.delete(_bm, geom=_kill, context='FACES'); _bm.to_mesh(_src.data); _bm.free()
    for _md in list(_src.modifiers): _src.modifiers.remove(_md)
    _src.matrix_world = _m.matrix_world.copy(); print('GOATFUR eye clear faces', len(_kill), 'eyes', len(_ec))
  fur_on(_src, **_o)
