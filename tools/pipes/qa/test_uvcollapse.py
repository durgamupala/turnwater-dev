"""planted fault for glb_audit 'uvcollapse' (13 Dec): a 0.6 m bar with metre box UVs, bored by a cylinder whose UV layer
has another name (the works bug, ecc5176c) -> FAIL; the same cut through common/cut_uv.py -> no uvcollapse.
Run: /tmp/bpyenv/bin/python tools/pipes/qa/test_uvcollapse.py   (or blender -b -P ... -- )"""
import bpy, numpy as np, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE, '..', 'common', 'cut_uv.py')).read())
OUT = os.environ.get('OUT', '/tmp/test_cutwall'); os.makedirs(OUT, exist_ok=True)
def build(fix):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (0.6, 0.03, 0.03); bpy.ops.object.transform_apply(scale=True)
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=1.0); bpy.ops.object.mode_set(mode='OBJECT')
  bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.1, vertices=20); c = bpy.context.object; c.data.uv_layers[0].name = 'cutter'
  if fix: cut_uv(o, c, scale_m=1.0)
  else:
    md = o.modifiers.new('cut', 'BOOLEAN'); md.object = c; md.solver = 'EXACT'; bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(c)
  m = bpy.data.materials.new('wood'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage')
  im = bpy.data.images.new('w', 64, 64); im.pixels[:] = (np.random.RandomState(1).rand(64 * 64 * 4) * 0.3 + 0.2).tolist(); im.pack(); t.image = im
  m.node_tree.links.new(t.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); o.data.materials.append(m)
  p = os.path.join(OUT, 'cut_%s.glb' % ('fix' if fix else 'fault')); bpy.ops.export_scene.gltf(filepath=p, export_format='GLB'); return p
ok = True
for fix in (0, 1):
  p = build(fix); r = subprocess.run([sys.executable if 'python' in os.path.basename(sys.executable) else 'python3', os.path.join(HERE, 'glb_audit.py'), p], capture_output=True, text=True).stdout
  hit = 'uvcollapse:' in r; good = hit != bool(fix); ok &= good
  print('UVCOLLAPSE_TEST', 'fix' if fix else 'fault', 'caught' if hit else 'clean', 'OK' if good else 'WRONG')
print('UVCOLLAPSE_TEST', 'PASS' if ok else 'FAIL'); sys.stdout.flush(); os._exit(0 if ok else 1)
