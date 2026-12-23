"""LOD0 vs LOD1 region match (round 7, review batch24): render both LODs unlit (albedo x COLOR_0, glass as a dimming
see-through) from the same 4 sides at LOD1 distance, then compare an 8 x 8 grid over the house's screen box: a cell
fails if both LODs cover it and their mean colour differs by more than TOL of the LOD0 cell's brightness (or 0.06 in
absolute value on dark cells), or if one LOD covers it and the other does not (a silhouette change).

  python3 lod_match.py -- OUT.json LOD0.glb LOD1.glb [DIST_M]   (unpacked glbs: Blender cannot read meshopt)"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import albedo_view as AV
A = sys.argv[sys.argv.index('--') + 1:]; OUT, G0, G1 = A[:3]; DIST = float(A[3]) if len(A) > 3 else 40.0
RES, GRID, TOL, ABS = 256, 8, 0.08, 0.06

def shots(g, tag):
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=g); AV.albedo_materials()
  pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' for c in o.bound_box]
  lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
  ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
  sc = AV.unlit_scene(RES, RES, spp=8)
  cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
  cam.data.angle = 2 * math.atan(rad * 1.1 / DIST)
  out = []
  for k, az in enumerate((0, 90, 180, 270)):   # the four sides (front = -y), a little above eye level
    d = Vector((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0.25)).normalized()
    cam.location = ctr + d * DIST; cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    f = '/tmp/_lodm_%s_%d.png' % (tag, k); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
    from PIL import Image
    out.append(np.asarray(Image.open(f).convert('RGBA')).astype(np.float32) / 255.0)
    if os.environ.get('LODM_KEEP'): os.makedirs(os.environ['LODM_KEEP'], exist_ok=True); os.replace(f, os.path.join(os.environ['LODM_KEEP'], os.path.basename(f)))   # keep the renders to look at
    else: os.remove(f)
  return out

I0 = shots(G0, 'l0'); I1 = shots(G1, 'l1')
rep = {'sides': [], 'verdict': 'PASS', 'tol': TOL}
for k, (a, b) in enumerate(zip(I0, I1)):
  m = (a[..., 3] > 0.5) | (b[..., 3] > 0.5); ys, xs = np.where(m)
  if not len(ys): continue
  y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; bad = []; worst = 0.0
  for i in range(GRID):
    for j in range(GRID):
      ya, yb = y0 + (y1 - y0) * i // GRID, y0 + (y1 - y0) * (i + 1) // GRID; xa, xb = x0 + (x1 - x0) * j // GRID, x0 + (x1 - x0) * (j + 1) // GRID
      ca, cb = a[ya:yb, xa:xb], b[ya:yb, xa:xb]
      if ca.size == 0: continue
      cov0, cov1 = ca[..., 3].mean(), cb[..., 3].mean()
      if abs(cov0 - cov1) > 0.25: bad.append({'cell': [i, j], 'coverage': [round(float(cov0), 2), round(float(cov1), 2)]}); continue
      if cov0 < 0.5 or cov1 < 0.5: continue
      w0, w1 = ca[..., 3:4], cb[..., 3:4]
      m0 = (ca[..., :3] * w0).sum((0, 1)) / max(1e-6, w0.sum()); m1 = (cb[..., :3] * w1).sum((0, 1)) / max(1e-6, w1.sum())
      L0 = float(m0 @ np.array([0.2126, 0.7152, 0.0722])); dlt = float(np.abs(m0 - m1).max())
      rel = dlt / max(L0, 1e-3); worst = max(worst, min(rel, dlt / ABS))
      if dlt > max(TOL * L0, ABS): bad.append({'cell': [i, j], 'lod0': [round(float(x), 3) for x in m0], 'lod1': [round(float(x), 3) for x in m1]})
  rep['sides'].append({'side': ('front', 'right', 'back', 'left')[k], 'bad_cells': bad, 'worst': round(worst, 3)})
  if bad: rep['verdict'] = 'FAIL'
json.dump(rep, open(OUT, 'w'), indent=1)
print('LOD_MATCH', rep['verdict'], os.path.basename(G0), ' '.join('%s:%d' % (s['side'], len(s['bad_cells'])) for s in rep['sides']))
sys.exit(1 if rep['verdict'] == 'FAIL' else 0)
