# Engine material -> material class, close-up photo query and scanned control (shared by from_world.py and run.sh).
# Material crops are judged per class (asm3 11 Dec: one query per item, 'fired clay pottery', was used for crops that
# landed on the oak block; every crop ranked 0 and even the control failed against off-topic photos).
# asm4 (11 Dec): Commons answered 'old bone surface close up' with strawberries and the moon, 'fired clay pottery' with
# museum sherd micrographs, and every control ranked 0. Each class now has several queries; run.sh keeps the first
# whose own real-scan control (CTL, a Poly Haven scan of that material) ranks as real against it.
MATQS = {'wood': ['weathered wood grain', 'old wooden plank', 'wood texture'], 'stone': ['stone wall texture', 'rough rock surface', 'boulder'],
         'hide': ['rawhide', 'leather texture', 'tanned hide'], 'fibre': ['hemp rope', 'wicker basket', 'straw rope'],
         'metal': ['rusty iron', 'old iron tool', 'rusted metal surface'], 'clay': ['terracotta flower pot', 'terracotta pot', 'clay pot'],
         'bone': ['bone tool', 'animal bone', 'antler tool'], 'fat': ['beeswax block', 'beeswax candle', 'tallow candle']}
MATQ = {k: v[0] for k, v in MATQS.items()}
KIND = {'oak': 'wood', 'pine': 'wood', 'ash': 'wood', 'bark': 'wood', 'bamboo': 'wood', 'charcoal': 'wood', 'wood': 'wood', 'hide': 'hide', 'leather': 'hide', 'sinew': 'hide',
        'grass': 'fibre', 'reed': 'fibre', 'bast_fibre': 'fibre', 'cord': 'fibre', 'grass_cord': 'fibre', 'bone': 'bone', 'shell': 'bone',
        'clay': 'clay', 'fired_clay': 'clay', 'stoneware': 'clay', 'ochre': 'clay', 'copper': 'metal', 'bronze': 'metal', 'iron': 'metal', 'steel': 'metal', 'tin': 'metal', 'pyrite': 'metal',
        'beeswax': 'fat', 'animal_fat': 'fat', 'tallow': 'fat', 'honey': 'fat', 'resin': 'fat', 'soap': 'fat'}
CTL = {'wood': 'wooden_ladder', 'fibre': 'wicker_basket_01', 'hide': 'wooden_ladder', 'stone': 'boulder_01', 'clay': 'planter_pot_clay', 'bone': 'boulder_01', 'metal': 'rusted_wheel_rim_01', 'fat': 'wooden_bowl_01'}
CTLQ = {'wooden_ladder': 'wooden ladder', 'boulder_01': 'boulder rock', 'wooden_bowl_01': 'wooden bowl', 'wicker_basket_01': 'wicker basket', 'planter_pot_clay': 'terracotta pot', 'rusted_wheel_rim_01': 'rusty wheel rim'}
def kind(m): return KIND.get(m, 'stone')
def photo_materials(parts):
  # {class: {query, control_scan, control_query, parts: [ids]}} for every class the build is made of
  out = {}
  for p in parts:
    k = kind(p['material']); e = out.setdefault(k, {'query': MATQ[k], 'queries': MATQS[k], 'control_scan': CTL[k], 'control_query': CTLQ[CTL[k]], 'parts': []}); e['parts'].append(p['id'])
  return out
