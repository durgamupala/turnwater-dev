# Engine material -> material class, close-up photo query and scanned control (shared by from_world.py and run.sh).
# Material crops are judged per class (asm3 11 Dec: one query per item, 'fired clay pottery', was used for crops that
# landed on the oak block; every crop ranked 0 and even the control failed against off-topic photos).
MATQ = {'wood': 'weathered wood grain close up', 'stone': 'rough stone surface close up', 'hide': 'raw leather hide texture', 'fibre': 'dry grass straw texture close up',
        'metal': 'old metal surface close up', 'clay': 'fired clay pottery surface close up', 'bone': 'old bone surface close up', 'fat': 'beeswax surface close up'}
KIND = {'oak': 'wood', 'pine': 'wood', 'ash': 'wood', 'bark': 'wood', 'bamboo': 'wood', 'charcoal': 'wood', 'wood': 'wood', 'hide': 'hide', 'leather': 'hide', 'sinew': 'hide',
        'grass': 'fibre', 'reed': 'fibre', 'bast_fibre': 'fibre', 'cord': 'fibre', 'grass_cord': 'fibre', 'bone': 'bone', 'shell': 'bone',
        'clay': 'clay', 'fired_clay': 'clay', 'stoneware': 'clay', 'ochre': 'clay', 'copper': 'metal', 'bronze': 'metal', 'iron': 'metal', 'steel': 'metal', 'tin': 'metal', 'pyrite': 'metal',
        'beeswax': 'fat', 'animal_fat': 'fat', 'tallow': 'fat', 'honey': 'fat', 'resin': 'fat', 'soap': 'fat'}
CTL = {'wood': 'wooden_ladder', 'fibre': 'wooden_ladder', 'hide': 'wooden_ladder', 'stone': 'boulder_01', 'clay': 'boulder_01', 'bone': 'boulder_01', 'metal': 'boulder_01', 'fat': 'wooden_bowl_01'}
CTLQ = {'wooden_ladder': 'wooden ladder', 'boulder_01': 'boulder rock', 'wooden_bowl_01': 'wooden bowl'}
def kind(m): return KIND.get(m, 'stone')
def photo_materials(parts):
  # {class: {query, control_scan, control_query, parts: [ids]}} for every class the build is made of
  out = {}
  for p in parts:
    k = kind(p['material']); e = out.setdefault(k, {'query': MATQ[k], 'control_scan': CTL[k], 'control_query': CTLQ[CTL[k]], 'parts': []}); e['parts'].append(p['id'])
  return out
