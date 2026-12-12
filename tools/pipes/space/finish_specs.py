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
import json, sys
CLS = {'paint': {'mats': ['hull_paint', 'hull_white', 'radiator_white', 'rail_yellow', 'fender_blue', 'panel', 'water_tank'],
                 'queries': ['painted metal tank', 'white painted steel', 'painted metal surface'], 'control_scan': 'propane_tank', 'control_query': 'propane tank'},
       'metal': {'mats': ['steel', 'al_li', 'al_li_frost', 'alloy', 'truss', 'nozzle_alloy', 'tank_foil'],
                 'queries': ['galvanized sheet metal', 'brushed aluminium', 'stainless steel surface'], 'control_scan': 'modular_airduct_rectangular_01', 'control_query': 'air duct'},
       'cloth': {'mats': ['seat_fabric', 'fabric', 'strap'],
                 'queries': ['upholstery fabric', 'canvas fabric texture', 'woven fabric'], 'control_scan': 'Ottoman_01', 'control_query': 'ottoman'}}
NEED = {'spacecraft_crewed': ('carry people up out of the air and bring them home', 'Lifts a crew capsule above the air on stacked rocket stages, then brings the crew back through the air under its heat shield.'),
        'space_station': ('a place to live and work above the air for months', 'Keeps a crew alive in orbit: air, water, food, power from the sun, and a way in for visiting craft.'),
        'spacecraft_lander': ('set people down on the great moon and bring them back up', 'Brakes down onto the moon on its own engine, stands on folding legs, and lifts its cabin back to orbit.'),
        'satellite': ('talk across the whole face of Veyra at once', 'Hangs over one spot of the turning planet and passes radio between places that cannot see each other.'),
        'spacecraft_transfer': ('carry a crew across to the red sister world and stop there', 'Leaves orbit round Veyra with one long burn, coasts round the sun for most of a year, and burns again to be caught by the sister world, with a water-walled shelter for solar storms.'),
        'vehicle_rover': ('travel further on the moon than a suited walker can', 'Carries two suited people over loose moon dust on wide wire wheels, on battery power.')}
def finish(out):
  f_ = out['fit']; parts = f_['assembly']['parts']; ph = out.setdefault('photo', {})
  mats = {}
  for k, c in CLS.items():
    ids = [p['id'] for p in parts if p['material'] in c['mats']]
    if ids: mats[k] = {'query': c['queries'][0], 'queries': c['queries'], 'control_scan': c['control_scan'], 'control_query': c['control_query'], 'parts': ids}
  ph['materials'] = mats; ph['control_scan'] = 'propane_tank'; ph['control_query'] = 'propane tank'; ph['material_query'] = 'white painted steel'   # colour gate reads this: our hulls are white
  # game era (catalog): suborbital hops in VII Signal; orbit from VII; moon landing and rovers in Open Sky (B)
  out['era'] = {'era6_suborbital_hop': 'VII', 'era7_moon_lander': 'B', 'era7_moon_rover': 'B'}.get(out['id'], out.get('era') or 'VII' if out['id'].startswith('era7') else out.get('era'))
  # shared wear layer (common/weathering.py via invent/run.sh 'weather'): launch vehicles carry exhaust soot up from the
  # engine end and handling grime; craft that only ever fly in vacuum stay nearly clean (no air, no rain), with panel
  # variation; landers and rovers pick up fine grey dust low down
  WX = {'spacecraft_crewed': 'paint grime=0.3 edge=0.15 var=0.12 soot=0.55 soot_h=0.18',
        'spacecraft_lander': 'paint grime=0.35 edge=0.12 var=0.12', 'vehicle_rover': 'paint grime=0.4 edge=0.2 var=0.12',
        'space_station': 'paint grime=0.12 edge=0.08 var=0.08', 'satellite': 'paint grime=0.1 edge=0.08 var=0.06',
        'spacecraft_transfer': 'paint grime=0.12 edge=0.08 var=0.08'}
  if f_.get('item_type') in WX: out['weather'] = WX[f_['item_type']]
  n, d = NEED.get(f_.get('item_type'), (None, None))
  if n:
    out.setdefault('engine', {})['need'] = n; f_['assembly'].setdefault('theory', {}).setdefault('does', d)
  return out
if __name__ == '__main__':
  for p in sys.argv[1:]:
    o = finish(json.load(open(p))); json.dump(o, open(p, 'w'), indent=1); print('FINISHED', p, sorted(o['photo']['materials']))
