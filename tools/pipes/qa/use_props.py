# Usability data + gate for hand-scale items (Blender, CPU). Measures what the game needs to let people USE the thing
# and checks it against what the item is for (props.json "use"):
#   container - water it holds when filled from above (voxel drain test); gate: >= 30% of its outer volume
#               (a pot that came out solid or upside down holds nothing and fails)
#   grip      - bulk thickness along the long axis (where a hand closes); gate: 1.5-7 cm
#   sit       - flat top area at 0.3-0.6 m; gate: >= 0.1 m2 within 3 cm of level
#   carry     - mass from volume x density <= 25 kg for one person (else two-person / drag)
#   grind / hearth / none - recorded only
# Writes root extras {"tw": {...}} into a copy of the glb so the game reads them, plus a report.
#   python use_props.py -- IN_bl.glb OUT_bl.glb USE DENSITY_KG_M3 REPORT.json
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, USE, DENS, REP = A[0], A[1], A[2], float(A[3]), A[4]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
def lod_of(o):
  while o:
    if '_LOD' in o.name: return o.name.rsplit('_LOD', 1)[1][:1]
    o = o.parent
  return None
# LOD0 only (LOD nodes may be empties with the meshes as children; overlaying all LODs breaks the inside test)
def is_content(o):   # modelled contents (water in a skin, grain in a pot) are not the vessel: never fill the cavity test with them
  while o:
    if '"content": true' in str(o.get('tw', '')): return True
    o = o.parent
  return False
ms = [o for o in sc.objects if o.type == 'MESH' and lod_of(o) in (None, '0') and not is_content(o)]
vs, fs = [], []
for o in ms:
  e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; b = len(vs)
  vs += [M @ v.co for v in me.vertices]; fs += [[b + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
B = BVHTree.FromPolygons(vs, fs); V = np.array([v[:] for v in vs]); lo, hi = V.min(0), V.max(0); dims = hi - lo
N = 48; step = float(dims.max() / N)
# 15 Dec: a slender vessel (a 1.1 m plunge churn with its dasher) got 2.3 cm voxels, and the surface pass swelled its
# 1.8 cm staves to ~5 cm, halving the 24 l it holds; resolve the narrow side with >= 24 cells (capped at ~300k cells)
fine = float(dims.min() / 24)
if fine < step and float(np.prod(dims / fine)) <= 3e5: step = fine
gx = np.arange(lo[0] + step / 2, hi[0], step); gy = np.arange(lo[1] + step / 2, hi[1], step); gz = np.arange(lo[2] + step / 2, hi[2], step)
solid = np.zeros((len(gx), len(gy), len(gz)), bool)
for i, x in enumerate(gx):
  for j, y in enumerate(gy):
    # parity along +z: count crossings (robust for open, non-manifold scans: odd = inside)
    z0 = lo[2] - 0.01; hits = []; p = Vector((x, y, z0))
    while True:
      h = B.ray_cast(p, Vector((0, 0, 1)), float(hi[2] - p.z + 0.02))
      if h[0] is None: break
      hits.append(h[0].z); p = h[0] + Vector((0, 0, 1e-4))
      if len(hits) > 40: break
    for k in range(0, len(hits) - 1, 2):
      solid[i, j, (gz > hits[k]) & (gz < hits[k + 1])] = True
PAR = solid.copy()
# thin shells (single-surface walls from image-to-3D) have no inside for the parity test: voxels the surface passes
# through count as solid too, so a thin pot wall still holds water
for i, x in enumerate(gx):
  for j, y in enumerate(gy):
    for k, z in enumerate(gz):
      if not solid[i, j, k] and B.find_nearest(Vector((x, y, z)), step * 0.87)[0] is not None: solid[i, j, k] = True
cell = step ** 3; vol_solid = float(solid.sum() * cell)
rep = {'use': USE, 'size_m': [round(float(d), 3) for d in dims], 'solid_l': round(vol_solid * 1000, 2), 'mass_kg': round(vol_solid * DENS, 2)}
# thin shells: voxels a surface merely passes through are counted whole, so a 1 cm pot wall weighs as a 2-3 cm one
# (10 Dec: clay pot 28.7 kg). If most solid voxels came from the surface pass, mass = surface area x wall x density.
rep["parity_share"] = round(float(PAR.sum() / max(1, solid.sum())), 3)
# surface-pass voxels straddle the surface: count them half (volume and mass), the whole voxel still blocks water
vol_est = float((PAR.sum() + 0.5 * (solid.sum() - PAR.sum())) * cell)
rep['solid_l'] = round(vol_est * 1000, 2); rep['mass_kg'] = round(vol_est * DENS, 2)
if PAR.sum() < 0.3 * solid.sum():
  area = 0.0
  for o in ms:
    e = o.evaluated_get(dg); me = e.to_mesh(); sx = o.matrix_world.to_scale(); area += sum(p.area for p in me.polygons) * abs(sx[0] * sx[1]); e.to_mesh_clear()
  WALL = float(__import__('os').environ.get('SHELL_WALL', '0.01'))
  rep['thin_shell'] = True; rep['surface_m2'] = round(area, 3); rep['mass_kg'] = round(area * WALL * DENS, 2); rep['solid_l'] = round(area * WALL * 1000, 2)
gates = {}
if USE in ('container', 'store'):   # store: a container that stays put (a daub grain bin, ~50 kg empty), no carry gate
  # water held: pour from above; an empty voxel drains if it can reach the grid's sides or bottom moving only down or
  # sideways. Held = empty voxels that can't drain. (An upside-down pot holds nothing; a solid lump holds nothing.)
  E = ~solid; D = np.zeros_like(solid)
  D[0, :, :] |= E[0]; D[-1, :, :] |= E[-1]; D[:, 0, :] |= E[:, 0]; D[:, -1, :] |= E[:, -1]; D[:, :, 0] |= E[:, :, 0]
  for _ in range(400):
    N_ = D.copy()
    N_[1:] |= D[:-1]; N_[:-1] |= D[1:]; N_[:, 1:] |= D[:, :-1]; N_[:, :-1] |= D[:, 1:]     # sideways
    N_[:, :, 1:] |= D[:, :, :-1]                                                          # voxel above a drained one drains
    N_ &= E
    if (N_ == D).all(): break
    D = N_
  # ...and it must be FILLABLE: poured from above, water falls/spreads through empty voxels from the top boundary.
  # A sealed shell (image-to-3D often caps a pot's mouth) holds nothing a person could pour in.
  Fz = np.zeros_like(solid); Fz[:, :, -1] = E[:, :, -1]
  for _ in range(400):
    N_ = Fz.copy(); N_[:, :, :-1] |= Fz[:, :, 1:]                                     # falls down
    N_[1:] |= Fz[:-1]; N_[:-1] |= Fz[1:]; N_[:, 1:] |= Fz[:, :-1]; N_[:, :-1] |= Fz[:, 1:]   # spreads
    N_ &= E
    if (N_ == Fz).all(): break
    Fz = N_
  held = E & ~D & Fz
  rep['sealed_cavity_l'] = round(float((E & ~D & ~Fz).sum() * cell) * 1000, 2)
  if USE == 'store' and rep['sealed_cavity_l'] > 0:   # 15 Dec: a lidded store (oak grain bin, plunge churn) is built shut;
    held = E & ~D; rep['lidded'] = True                 # it is filled with the lid off, so its closed cavity is what it holds
  outer = float((solid | held).sum() * cell)
  rep['holds_l'] = round(float(held.sum() * cell) * 1000, 2); rep['held_share'] = round(float(held.sum() * cell) / max(1e-9, outer), 3)
  gates['holds_water'] = rep['held_share'] >= 0.3
elif USE == 'bag':
  # a skin/leather bag is a closed flexible shell: what it holds is its enclosed volume (filled ~85%), what it weighs is
  # its skin (surface x 3 mm x density); 10 Dec: the water skin came out a closed blob and failed as an open container
  area = 0.0
  for o in ms:
    e = o.evaluated_get(dg); me = e.to_mesh(); sx = o.matrix_world.to_scale(); area += sum(p.area for p in me.polygons) * abs(sx[0] * sx[1]); e.to_mesh_clear()
  rep['holds_l'] = round(vol_est * 0.85 * 1000, 2); rep['surface_m2'] = round(area, 3); rep['mass_kg'] = round(area * 0.003 * DENS, 2)
  rep['full_mass_kg'] = round(rep['mass_kg'] + rep['holds_l'], 2)
  gates['holds_water'] = rep['holds_l'] >= 0.5; gates['one_person_carry'] = rep['full_mass_kg'] <= 25
elif USE == 'grip':
  # hand-held: the bulk of the body (80th percentile of each slice's smaller extent along the long axis) must fit a hand
  ax = int(np.argmax(dims)); thick = []
  for k in range(solid.shape[ax]):
    sl = np.take(solid, k, axis=ax)
    if sl.any():
      a_ = np.nonzero(sl.any(1))[0]; b_ = np.nonzero(sl.any(0))[0]
      thick.append(float(min(a_.max() - a_.min() + 1, b_.max() - b_.min() + 1) * step))
  t80 = float(np.percentile(thick, 80)) if thick else None
  rep['grip_thickness_m'] = round(t80, 3) if thick else None
  gates['grip'] = bool(thick) and 0.015 <= t80 <= 0.07
elif USE == 'sit':
  best = 0
  for k, z in enumerate(gz):
    if 0.3 <= z <= 0.6:
      top = solid[:, :, k] & ~solid[:, :, min(k + 1, len(gz) - 1)]; best = max(best, float(top.sum() * step * step))
  rep['seat_m2'] = round(best, 3); gates['seat'] = best >= 0.1
if USE in ('carry', 'container', 'grip'):
  gates['one_person_carry'] = rep['mass_kg'] <= 25
rep['gates'] = gates; rep['verdict'] = 'PASS' if all(gates.values()) else ('FIX' if gates else 'INFO')
root = bpy.data.objects.new('use_root', None); sc.collection.objects.link(root)
for o in list(sc.objects):
  if o.parent is None and o != root: o.parent = root
root['tw'] = json.dumps({k: v for k, v in rep.items() if k not in ('gates',)})
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True)
json.dump(rep, open(REP, 'w'), indent=1)
print('USE', USE, rep['verdict'], json.dumps(rep))
