#!/usr/bin/env python3
"""Pipeline half of the render-match check: photograph one model with the pipeline's own qa/prop_shot.py (Blender
Cycles via the `bpy` wheel, CPU; ~10 s at 400 px) under the game's light (pipeline sky + sun, BACKPLATE=none, METER=0),
and write the camera, exposure and subject box so the game can shoot the identical frame (tools/game/match.mjs).
  python3 tools/game/match_cycles.py MODEL_BL.glb OUT_PREFIX [time] [res]
Needs: pip install bpy; PIPES=<dir holding tools/pipes from hukg42>, SKY=<public/sky>, TEX=<public/tex/pbr>."""
import sys, os, json, runpy, math
glb, out = sys.argv[1], sys.argv[2]; t = sys.argv[3] if len(sys.argv) > 3 else 'late_afternoon'; res = sys.argv[4] if len(sys.argv) > 4 else '400'
PIPES = os.environ.get('PIPES', '/tmp/pm'); SKY = os.environ.get('SKY', '/tmp/pm/sky'); TEX = os.environ.get('TEX', '/tmp/pm/tex')
os.environ.setdefault('BACKPLATE', 'none'); os.environ.setdefault('METER', '0'); os.environ.setdefault('HDRI_CACHE', '/tmp/pm/hdri')
import bpy
sys.argv = ['blender', '--', glb, TEX, SKY, out + '_cycles.png', t, res]
runpy.run_path(os.path.join(PIPES, 'tools/pipes/qa/prop_shot.py'), run_name='__main__')
sc = bpy.context.scene; cam = sc.camera
def b2t(v): return [v[0], v[2], -v[1]]            # Blender z-up -> three y-up
q = cam.matrix_world.to_quaternion()
# camera looks down its -Z in both; rotate the basis: three quaternion = D * q_b (D = -90 deg about x)
import mathutils
D = mathutils.Quaternion((1, 0, 0), -math.pi / 2); qt = D @ q
subj = [o for o in sc.objects if o.type == 'MESH' and not o.get('tw_aux') and not o.name.lower().startswith(('plane', 'ground', 'catcher', 'litter', 'gap_', 'rubble'))]
lo = [1e9] * 3; hi = [-1e9] * 3
for o in subj:
  for c in o.bound_box:
    w = o.matrix_world @ mathutils.Vector(c)
    for i in range(3): lo[i] = min(lo[i], w[i]); hi[i] = max(hi[i], w[i])
sun = next((o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN'), None)
sd = (sun.matrix_world.to_quaternion() @ mathutils.Vector((0, 0, 1))) if sun else mathutils.Vector((0, 0, 1))
fov = 2 * math.atan(cam.data.sensor_width / 2 / cam.data.lens)
info = {'time': t, 'res': int(res), 'cam_pos': b2t(cam.location), 'cam_quat_three': [qt.x, qt.y, qt.z, qt.w], 'fov_deg_h': math.degrees(fov),
        'shift': [cam.data.shift_x, cam.data.shift_y], 'exposure': sc.view_settings.exposure, 'look': sc.view_settings.look,
        'subject_lo_three': [lo[0], lo[2], -hi[1]], 'subject_hi_three': [hi[0], hi[2], -lo[1]], 'subjects': [o.name for o in subj][:20],
        'ground_y_three': next((o.location.z for o in sc.objects if o.name.startswith('Plane')), None), 'sun_dir_three': b2t(sd), 'sun_energy': sun.data.energy if sun else 0, 'objects': [o.name for o in sc.objects][:60]}
json.dump(info, open(out + '_cycles.json', 'w'), indent=1); print('MATCH_CYCLES', json.dumps(info)[:400])
# Grey-card pass (?grey in the game): every surface 18% grey Lambert-ish, no maps: isolates light + tone from materials
GREY_RGB = [float(v) for v in os.environ.get('GREY_RGB', '0.18,0.18,0.18').split(',')]  # a saturated card tests tone/light chroma too
if os.environ.get('GREY', '1') == '1':
  for mat in bpy.data.materials:
    if not mat.node_tree: continue
    for nd in mat.node_tree.nodes:
      if nd.type == 'BSDF_PRINCIPLED':
        keep = os.environ.get('KEEP', '').split(',')  # e.g. KEEP='Base Color,Normal': diagnose which input differs
        for k in [k for k in ('Base Color', 'Normal', 'Roughness', 'Metallic', 'Alpha') if k not in keep]:
          for l in list(nd.inputs[k].links): mat.node_tree.links.remove(l)
        nd.inputs['Base Color'].default_value = (*GREY_RGB, 1); nd.inputs['Roughness'].default_value = 0.8; nd.inputs['Metallic'].default_value = 0.0; nd.inputs['Alpha'].default_value = 1.0
  sc.render.filepath = out + '_cycles_grey.png'; bpy.ops.render.render(write_still=True); print('GREY_DONE')
