# shot hook (exec'd with obs): split eyeballs/lids off the goat body (they must stay bare and wet), then grow fibre fur
# on the body with fibres/fur.py. FUR env = json opts (lab/goat_fur.json).
import bpy, os, sys, json, bmesh
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(os.environ.get('GOAT_LAB', __file__ if '__file__' in globals() else '.'))), '..', '..', 'fibres'))
_fp = os.environ.get('FUR_PY'); exec(open(_fp).read().split("if 'obs' in globals()")[0])
_o = json.loads(open(os.environ['FUR']).read()) if os.path.exists(os.environ.get('FUR', '')) else json.loads(os.environ.get('FUR', '{}'))
_sc = bpy.context.scene; _sc.cycles.samples = int(_o.pop('samples', 128)); _sc.cycles.use_denoising = bool(_o.pop('denoise', False))
for _m in [x for x in obs if x.type == 'MESH']:
  _bare = [i for i, s in enumerate(_m.material_slots) if s.material and s.material.name.split('.')[0] in ('goat_eye', 'goat_lid')]
  if _bare:
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = _m; _m.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
    for i in _bare: _m.active_material_index = i; bpy.ops.object.material_slot_select()
    bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
  fur_on(_m, **_o)
