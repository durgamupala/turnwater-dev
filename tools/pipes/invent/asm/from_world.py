#!/usr/bin/env python3
"""World Clock (open invention v2) -> invention item specs for asm/run.sh.
   python3 from_world.py WORLD.json|ASSEMBLIES.json OUT_DIR [max]
Reads world.json open.places[].works[].assembly (or a plain list of assemblies), adds what the 3D side needs: how it is
used (from what the engine says it does), the material photo query for the crop check (never an object query: owner
11 Dec 12:55), and tolerances. Nothing here changes the engine's design."""
import json, sys, os, collections
src, out = sys.argv[1], sys.argv[2]; mx = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6
d = json.load(open(src))
if isinstance(d, dict):
  op = d.get('open', d); A = [w['assembly'] for pl in op.get('places', []) for w in pl.get('works', []) if w.get('assembly')]
else: A = d
MATQ = {'wood': 'weathered wood grain close up', 'stone': 'rough stone surface close up', 'hide': 'raw leather hide texture', 'fibre': 'dry grass straw texture close up',
        'metal': 'old metal surface close up', 'clay': 'fired clay pottery surface close up', 'bone': 'old bone surface close up', 'fat': 'beeswax surface close up'}
KIND = {'oak': 'wood', 'pine': 'wood', 'ash': 'wood', 'bark': 'wood', 'bamboo': 'wood', 'charcoal': 'wood', 'hide': 'hide', 'leather': 'hide', 'sinew': 'hide',
        'grass': 'fibre', 'reed': 'fibre', 'bast_fibre': 'fibre', 'cord': 'fibre', 'grass_cord': 'fibre', 'bone': 'bone', 'shell': 'bone',
        'clay': 'clay', 'fired_clay': 'clay', 'stoneware': 'clay', 'ochre': 'clay', 'copper': 'metal', 'bronze': 'metal', 'iron': 'metal', 'steel': 'metal', 'tin': 'metal', 'pyrite': 'metal',
        'beeswax': 'fat', 'animal_fat': 'fat', 'tallow': 'fat', 'honey': 'fat', 'resin': 'fat', 'soap': 'fat'}
CTL = {'wood': 'wooden_ladder', 'fibre': 'wooden_ladder', 'hide': 'wooden_ladder', 'stone': 'boulder_01', 'clay': 'boulder_01', 'bone': 'boulder_01', 'metal': 'boulder_01', 'fat': 'wooden_bowl_01'}
USES = [('litres', 'store'), ('holds', 'hold'), ('cuts', 'cut'), ('pierces', 'cut'), ('warms the body', 'wear'), ('light', 'light'), ('boils', 'heat'), ('fires to', 'heat'),
        ('shelters', 'use'), ('floats', 'drive'), ('travel', 'drive'), ('heard', 'play'), ('blows', 'blow'), ('marks', 'read'), ('swings', 'use'), ('stands', 'use'),
        ('snares', 'use'), ('nets', 'use'), ('sews', 'use'), ('keeps food', 'store'), ('dresses wounds', 'use'), ('carries current', 'use'), ('toil', 'pull')]
# the engine's material densities, so the build's bill of materials weighs what the engine weighed (pass the clock's
# open_invention.json as a 4th argument; without it assembly.py uses its own table)
DENS = {}
if len(sys.argv) > 4:
  _j = json.load(open(sys.argv[4])); DENS = {k: v.get('density') for k, v in dict(_j['materials'], **_j['made']).items()}
os.makedirs(out, exist_ok=True); n = 0
for a in A[:mx]:
  F = a['fit']; AS = F['assembly']; bb = F['bbox_m']; AS['bowl_c'] = 'base'   # the engine's bowl c is its base
  if DENS: AS['densities'] = {p['material']: DENS[p['material']] for p in AS['parts'] if DENS.get(p['material'])}
  vol = collections.Counter()
  for p in AS['parts']: vol[KIND.get(p['material'], 'stone')] += 1
  main = vol.most_common(1)[0][0]
  does = a.get('theory', {}).get('does', '')
  verbs = sorted({v for k, v in USES if k in does}) or ['use']
  top = [0.0, 0.0, max(0.05, bb[2] * 0.8)]
  AS.setdefault('uses', [{'kind': v, 'at': top} for v in verbs])
  spec = {'id': a['id'], 'name': a.get('name', a['id']), 'size': max(bb), 'tris': 40000,
          'prompt': '(invention from the World Clock: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
          'photo': {'invention': True, 'material_query': MATQ[main], 'control_query': 'wooden ladder' if CTL[main] == 'wooden_ladder' else 'boulder rock', 'control_scan': CTL[main]},
          'fit': dict(F, shape_bar='novel', item_type='invention', tol={'size': 0.15, 'mass': 0.5}, payload_kg=F.get('payload_kg', 0.0),
                      density=F.get('density', 700), contents=F.get('contents', []), features_required=[]),
          'theory': a.get('theory', {}), 'engine': dict(a.get('engine', {}), kind='invention', name=a.get('name', a['id']), materials=a.get('engine', {}).get('materials') or {m: {'cells': 1, 'density': 700} for m in {p['material'] for p in AS['parts']}})}
  json.dump(spec, open(os.path.join(out, a['id'] + '.json'), 'w'), indent=1); n += 1
print('FROM_WORLD', n, 'specs ->', out)
