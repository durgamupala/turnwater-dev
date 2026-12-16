#!/usr/bin/env python3
"""Last step of every space designer (rocket, station, lander, satellite, rover): what the shared invention run needs
beyond the build itself.
 - photo.materials: each material CLASS of the craft against close-up photos of that class, with a Poly Haven scan of
   the same class as the control (invent/run.sh keeps the first query whose control ranks real). Thin films (foil,
   solar cell blankets), glass and ablative are not framed (crop_targets skips < 8 mm, and no real scan exists).
 - photo.control_scan: a real painted-metal scan for the field shot (was a wooden ladder vs 'industrial metal tank').
 - engine.need + theory.does: the need it answers, for the theory page.
Never a likeness check: the classes judge surfaces, not the craft's shape.
   python3 finish_specs.py specs/*.json     (in place; designers also call finish(out))"""
import json, math, sys
CLS = {'paint': {'mats': ['hull_paint', 'hull_white', 'fin_paint', 'radiator_white', 'rail_yellow', 'fender_blue', 'panel', 'water_tank_white'],
                 'queries': ['painted metal tank', 'white painted steel', 'painted metal surface'], 'control_scan': 'propane_tank', 'control_query': 'propane tank'},
       'metal': {'mats': ['steel', 'al_li', 'al_li_frost', 'alloy', 'truss', 'nozzle_alloy', 'tank_foil', 'alloy_deck', 'steel_deck'],
                 'queries': ['galvanized sheet metal', 'brushed aluminium', 'stainless steel surface'], 'control_scan': 'modular_airduct_rectangular_01', 'control_query': 'air duct'},
       'cloth': {'mats': ['seat_fabric', 'fabric', 'strap'],
                 'queries': ['upholstery fabric', 'canvas fabric texture', 'woven fabric'], 'control_scan': 'Ottoman_01', 'control_query': 'ottoman'}}
NEED = {'spacecraft_crewed': ('carry people up out of the air and bring them home', 'Lifts a crew capsule above the air on stacked rocket stages, then brings the crew back through the air under its heat shield.'),
        'space_station': ('a place to live and work above the air for months', 'Keeps a crew alive in orbit: air, water, food, power from the sun, and a way in for visiting craft.'),
        'spacecraft_lander': ('set people down on the great moon and bring them back up', 'Brakes down onto the moon on its own engine, stands on folding legs, and lifts its cabin back to orbit.'),
        'satellite': ('talk across the whole face of Veyra at once', 'Hangs over one spot of the turning planet and passes radio between places that cannot see each other.'),
        'spacecraft_transfer': ('carry a crew across to the red sister world and stop there', 'Leaves orbit round Veyra with one long burn, coasts round the sun for most of a year, and burns again to be caught by the sister world, with a water-walled shelter for solar storms.'),
        'spacecraft_capsule': ('bring a crew home from orbit alive', 'Burns briefly to drop out of orbit, rides the heat of the air down behind a charring shield, then lands under big canopies with a last kick from small rockets.'),
        'sounding_rocket': ('carry instruments up through the whole air and bring them back', 'Fired from a steel rail, a solid-fuel rocket climbs above the air in under a minute; the instrument section falls back under a parachute with its readings.'),
        'crossing_car': ('carry people through a dimension door and bring them back', 'A sealed car with no iron in it, running on compressed air, that drives through an open door into the unknown and keeps its crew breathing on the other side.'),
        'dimension_door': ('open a way into another dimension and drive through it', 'A short thick coil of copper bar round a hole: switched on, it fills the hole with a field strong enough that a way opens there; a sealed car drives through before the copper gets too hot.'),
        'vehicle_rover': ('travel further on the moon than a suited walker can', 'Carries two suited people over loose moon dust on wide wire wheels, on battery power.')}
BASE_RHO = {'steel': 7850, 'iron': 7870}   # invent/assembly.py MATS for materials a spec does not list itself
def ground_kg(parts, mats):
  """Mass of the parts a craft stands on (launch mount, pad, rail tower: 'ground': True), from their exact shapes."""
  kg = 0.0
  for p in parts:
    if not p.get('ground'): continue
    rho = mats[p['material']][4] if p['material'] in mats else BASE_RHO[p['material']]   # assembly.py's own defaults
    if p['shape'] in ('plank', 'plate', 'block'): V = p['size'][0] * p['size'][1] * p['size'][2]
    elif p['shape'] == 'rod': V = math.pi * p['r'] ** 2 * math.dist(p['p0'], p['p1'])
    else: raise ValueError('ground part %s: shape %s has no exact volume here' % (p['id'], p['shape']))
    kg += V * rho
  return kg
def finish(out):
  f_ = out['fit']; parts = f_['assembly']['parts']; ph = out.setdefault('photo', {})
  # the fit check weighs the whole build (its bill of materials), so a craft standing on a concrete mount must say so:
  # mass_kg = the craft + its ground parts (launcher spec 38.8 t vs a 107 t slab after PR 120 would have failed fit)
  f_.setdefault('mass_craft_kg', f_['mass_kg']); g_ = ground_kg(parts, f_['assembly']['materials'])
  f_['mass_kg'] = round(f_['mass_craft_kg'] + g_, 1)
  if g_: f_['mass_ground_kg'] = round(g_, 1)
  mats = {}
  for k, c in CLS.items():
    ids = [p['id'] for p in parts if p['material'] in c['mats']]
    if ids: mats[k] = {'query': c['queries'][0], 'queries': c['queries'], 'control_scan': c['control_scan'], 'control_query': c['control_query'], 'parts': ids}
  ph['materials'] = mats; ph['control_scan'] = 'propane_tank'; ph['control_query'] = 'propane tank'; # colour gate reads this: most hulls are white (designers' own close-up queries often find no refs); the relay is
  # mostly gold foil and dark cells, so 'white painted steel' judged it darker + more saturated (p56 space9): it keeps its own
  # the transfer ship is mostly its 163 m2 of dark cell wings (p64 space14: 'darker than the real ones', luma 0.09 vs
  # white-steel photos), so it is judged against photos of what most of it is; the station likewise (CPU colour check
  # 13 Dec: luma 0.16 vs white steel 0.24 floor; PASS against photos of stations in orbit, white modules + dark wings)
  if f_.get('item_type') not in ('satellite', 'spacecraft_transfer', 'space_station') or not ph.get('material_query'): ph['material_query'] = 'white painted steel'
  # game era (catalog): suborbital hops in VII Signal; orbit from VII; moon landing and rovers in Open Sky (B)
  out['era'] = {'era6_suborbital_hop': 'VII', 'era7_moon_lander': 'B', 'era7_moon_rover': 'B'}.get(out['id'], out.get('era') or 'VII' if out['id'].startswith('era7') else out.get('era'))
  # shared wear layer (common/weathering.py via invent/run.sh 'weather'): launch vehicles carry exhaust soot up from the
  # engine end and handling grime; craft that only ever fly in vacuum stay nearly clean (no air, no rain), with panel
  # variation; landers and rovers pick up fine grey dust low down
  WX = {'spacecraft_crewed': 'paint grime=0.3 edge=0.15 var=0.12 soot=0.55 soot_h=0.18',
        'spacecraft_lander': 'paint grime=0.35 edge=0.12 var=0.12', 'vehicle_rover': 'paint grime=0.4 edge=0.2 var=0.12',
        'space_station': 'paint grime=0.12 edge=0.08 var=0.08', 'satellite': 'paint grime=0.1 edge=0.08 var=0.06',
        'spacecraft_transfer': 'paint grime=0.12 edge=0.08 var=0.08',
        'spacecraft_capsule': 'paint grime=0.25 edge=0.12 var=0.12 soot=0.7 soot_h=0.35',
        'sounding_rocket': 'paint grime=0.3 edge=0.18 var=0.1 soot=0.6 soot_h=0.15',
        'dimension_door': 'paint grime=0.3 edge=0.12 var=0.12', 'crossing_car': 'paint grime=0.3 edge=0.15 var=0.1'}
  if f_.get('item_type') in WX: out['weather'] = WX[f_['item_type']]
  # craft.py floors baked roughness at 0.65 (dry wood, hide, stone): foil and paint coats need their own sheen, or the
  # foil reads as matte film (13 Dec); the per-material rough values above still decide, this only lowers the floor
  f_['rough_min'] = 0.25
  # surface finish (13 Dec, by eye: every white hull read as quilted plaster, the metal_plate scan's tread relief under
  # white paint): paint, enamel and cell cover glass are smooth dielectric coats with their own sheen; foil, bare alloy,
  # concrete and fabric keep their scan relief
  FIN = {'seam': {'smooth': True, 'rough': 0.5, 'metal': 0.0, 'spec': 1.0}, 'hull_white': {'smooth': True, 'rough': 0.45, 'metal': 0.0, 'spec': 1.0}, 'hull_paint': {'smooth': True, 'rough': 0.45, 'metal': 0.0, 'spec': 1.0}, 'fin_paint': {'smooth': True, 'rough': 0.45, 'metal': 0.0, 'spec': 1.0},
         'radiator_white': {'smooth': True, 'rough': 0.55, 'metal': 0.0, 'spec': 1.0}, 'rail_yellow': {'smooth': True, 'rough': 0.5, 'metal': 0.0, 'spec': 1.0},
         'fender_blue': {'smooth': True, 'rough': 0.45, 'metal': 0.0, 'spec': 1.0}, 'solar_cells': {'smooth': True, 'rough': 0.15, 'metal': 0.0, 'spec': 1.0},
         'window_glass': {'smooth': True, 'rough': 0.05, 'metal': 0.0, 'spec': 1.0}, 'lamp_glass': {'smooth': True, 'rough': 0.05, 'metal': 0.0, 'spec': 1.0}}
  # multi-layer insulation is crinkled film: a creased scan (leather creases) for its relief, shiny metal coat, low albedo
  # pattern (13 Dec, by eye: flat metal_plate foil read as painted wood)
  for k_, m_ in f_['assembly']['materials'].items():
    if k_.startswith('foil') or k_ == 'tank_foil':
      if isinstance(m_, list): f_['assembly']['materials'][k_] = ['brown_leather', m_[1], 0.5, 1.0, m_[4], {'rough': 0.28, 'metal': 1.0, 'scale': 0.8}]
  if any(p_['material'] == 'glass' for p_ in parts) and 'glass' not in f_['assembly']['materials']:   # shared MATS glass kept the scan relief: a blotchy grey window (crossing car, 13 Dec)
    f_['assembly']['materials']['glass'] = ['metal_plate', [0.05, 0.06, 0.06], 0.0, 0.0, 2500]
  FIN['glass'] = {'smooth': True, 'rough': 0.05, 'metal': 0.0, 'spec': 1.0}
  for k_, m_ in f_['assembly']['materials'].items():
    if k_ in FIN and isinstance(m_, list): f_['assembly']['materials'][k_] = m_[:2] + [min(m_[2], 0.06)] + m_[3:5] + [FIN[k_]]   # scan albedo mottle too (contrast 0.3 still blotched the paint)
  n, d = NEED.get(f_.get('item_type'), (None, None))
  if n:
    out.setdefault('engine', {})['need'] = n; f_['assembly'].setdefault('theory', {}).setdefault('does', d)
  return out
if __name__ == '__main__':
  for p in sys.argv[1:]:
    o = finish(json.load(open(p))); json.dump(o, open(p, 'w'), indent=1); print('FINISHED', p, sorted(o['photo']['materials']))
