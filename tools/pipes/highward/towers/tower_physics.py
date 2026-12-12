# Highward tower physics (Blender). A tower is built by the buildings pipeline (house.py); this weighs THE BUILT MODEL
# and judges it as a Highward building: it stands on a district island (a deck carried by lift-mineral vacuum cells),
# so its whole weight has to be carried by cell volume, and its wind load at 2,000 m must not tip or slide it.
#   blender -b -P tower_physics.py -- TOWER.glb towers.json ID OUT.json
# Mass: every group house.py draws (slabs, outer walls, inner walls, roof, curtain-wall skin, stairs...) is a set of
# closed boxes, so its signed volume is its real solid volume; volume x the density of what the spec says it is made of
# (structure{}: Highward builds light: cross-laminated timber slabs, timber-framed walls, aluminium-framed glass).
# Densities: CLT 480 kg/m3, timber-frame wall (studs + boards + insulation, as drawn solid) 350, stud partition 300,
# aluminium 2700, glass 2500, steel 7850, concrete 2400 (EN 1991-1-1 Annex A ranges). Stairs and balconies are drawn as solid
# blocks, so they count as solid timber (a steel stair drawn solid would weigh as a 25 m3 steel block).
# Imposed load: EN 1991-1-1 residential 1.5 kN/m2 (shops 4.0) on the measured floor area; furniture and people ride in it.
# Wind: q = 0.5 rho v^2 at Highward's height (ISA), gust v from the spec (default 40 m/s), force coefficient 1.3 on the
# measured windward face; overturning safety = resisting moment / wind moment >= 1.5 (with ties counted if drawn).
# Lift: required vacuum-cell volume = (dead + imposed) / (rho x cell_share) with a 5 % margin; the island carrying it
# must provide that (district_island spec, checked when that item exists; reported here as island_cell_m3_needed).
import bpy, bmesh, sys, os, json, math, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import hw_rules
A = sys.argv[sys.argv.index('--') + 1:]; G, SPEC, ID, OUT = A[0], A[1], A[2], A[3]
sp = next(b for b in json.load(open(SPEC))['buildings'] if b['id'] == ID); S = sp.get('structure', {})
DENS = {'clt': 480.0, 'timber_frame': 350.0, 'stud': 300.0, 'aluminium': 2700.0, 'glass': 2500.0, 'steel': 7850.0, 'concrete': 2400.0}
# group name (house.py, floor prefix dropped) -> what it is made of; unknown groups count as concrete (heaviest common)
MADE = {'slab': S.get('slab', 'clt'), 'floor': S.get('floor', 'clt'), 'roof': S.get('roof', 'clt'), 'roof_core': S.get('core', 'clt'),
        'roof_parapet': S.get('walls_ext', 'timber_frame'), 'walls_ext': S.get('walls_ext', 'timber_frame'), 'walls_int': S.get('walls_int', 'stud'),
        'ceiling': 'stud', 'stairs': S.get('stairs', 'clt'), 'balcony': S.get('balcony', 'clt'), 'canopy': 'aluminium', 'skin_frame': 'aluminium',
        'skin_vision': 'glass', 'skin_spandrel': 'glass', 'glass': 'glass', 'windows': 'aluminium', 'joinery': 'clt', 'lights': 'aluminium', 'soft': 'stud'}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=G)
vol, kg, unknown = {}, {}, {}
lo = [1e9] * 3; hi = [-1e9] * 3
for o in bpy.context.scene.objects:
  if o.type != 'MESH': continue
  bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces)
  v = sum(f.verts[0].co.dot(f.verts[1].co.cross(f.verts[2].co)) / 6 for f in bm.faces)
  for x in bm.verts:
    for i in range(3): lo[i] = min(lo[i], x.co[i]); hi[i] = max(hi[i], x.co[i])
  bm.free()
  g = re.sub(r'^f\d+_', '', o.name.split('.')[0]); g = 'door' if g.startswith('door_') else g
  m = MADE.get(g, 'clt' if g == 'door' else None)
  if m is None: unknown[g] = unknown.get(g, 0) + v; m = 'concrete'
  vol[g] = vol.get(g, 0) + v; kg[g] = kg.get(g, 0) + v * DENS[m]
dead = sum(kg.values()); W_, D_, Ht = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
N = int(sp.get('storeys', 1)); fl_area = sp['W'] * sp['D'] * N   # gross floor area (the plan's own footprint per storey)
q_imp = sum((4.0 if 'shop' in sp['floors'][min(f, len(sp['floors']) - 1)] else 1.5) for f in range(N)) * sp['W'] * sp['D'] * 1000 / hw_rules.G0   # kg
issues = []; notes = []
if any(abs(v) > 0.5 for v in vol.values() if v < 0): issues.append('a group has negative volume (inside-out boxes): mass cannot be measured')
if unknown: notes.append('groups counted as concrete (no material named): %s' % ', '.join('%s %.1f m3' % (k, v) for k, v in unknown.items()))
alt = max(sp.get('altitude_m', hw_rules.HIGHWARD_ALT_M), hw_rules.HIGHWARD_ALT_M); rho = hw_rules.isa_rho(alt)
cs = sp.get('cell_share', 0.92); need_m3 = (dead + q_imp) * 1.05 / (rho * cs)
# wind on the long face, base of the tower as the pivot; resisting = dead weight x half the short width (+ ties)
vg = S.get('gust_ms', 40.0); qw = 0.5 * rho * vg * vg; Fw = 1.3 * qw * max(W_, D_) * Ht; Mw = Fw * Ht / 2
ties_kN = S.get('ties_kN', 0.0); Mr = dead * hw_rules.G0 * min(W_, D_) / 2 + ties_kN * 1000 * min(W_, D_)
ot = Mr / max(Mw, 1e-6)
if ot < 1.5: issues.append('overturning safety %.2f < 1.5 in a %.0f m/s gust at %d m (ties %.0f kN)' % (ot, vg, alt, ties_kN))
slide = 0.5 * dead * hw_rules.G0 / max(Fw, 1e-6)   # timber/steel on a deck, friction 0.5
if slide < 1.5 and ties_kN <= 0: issues.append('sliding safety %.2f < 1.5 with no ties to the island deck' % slide)
press = (dead + q_imp) * hw_rules.G0 / (W_ * D_) / 1000   # kN/m2 on the island deck
deck_cap = sp.get('island_deck_kpa', 60.0)
if press > deck_cap: issues.append('bearing %.1f kN/m2 > island deck %.0f kN/m2' % (press, deck_cap))
if N == 13: issues.append('13 storeys (owner rule: never 13)')
r = {'id': ID, 'verdict': 'FAIL' if issues else 'PASS', 'issues': issues, 'notes': notes,
     'size_m': [round(W_, 2), round(D_, 2), round(Ht, 2)], 'storeys': N, 'floor_area_m2': round(fl_area),
     'dead_kg': round(dead), 'imposed_kg': round(q_imp), 'by_group_kg': {k: round(v) for k, v in sorted(kg.items(), key=lambda x: -x[1])[:12]},
     'altitude_m': alt, 'air_density_kg_m3': round(rho, 4), 'island_cell_m3_needed': round(need_m3), 'cell_share': cs,
     'gust_ms': vg, 'wind_kN': round(Fw / 1000, 1), 'overturning_safety': round(ot, 2), 'sliding_safety': round(slide, 2),
     'bearing_kpa': round(press, 1), 'stands_on': sp.get('stands_on', 'district_island'),
     'lift_mineral': 'Veyra lift mineral vacuum cells (real_basis needs_research)'}
json.dump(r, open(OUT, 'w'), indent=1)
print('TOWER_PHYSICS', r['verdict'], json.dumps({k: r[k] for k in ('dead_kg', 'imposed_kg', 'island_cell_m3_needed', 'overturning_safety', 'sliding_safety', 'bearing_kpa')}), '; '.join(issues))
