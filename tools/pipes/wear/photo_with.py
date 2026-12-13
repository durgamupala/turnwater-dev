# Companion garments for a wearable's photo shot (13 Dec, pod wph2: every field shot showed one garment on a bare
# mannequin and read as a render, realness -6..-8; real reference photos are of dressed people).
#   python3 photo_with.py wear.json ITEM_ID  -> space-separated ids of the garments worn WITH it in the shot
# Fills the upper / lower / feet slots the item does not cover from a set of its own era (item key 'photo_with'
# overrides). The companions are dressed with outfit.py, kept out of the framing (prop_shot FRAME_EXCLUDE) and are not
# judged: only the item is.
import json, sys
SETS = [(5, {'upper': 'cotton_tee', 'lower': 'denim_jeans', 'feet': 'trainers'}),
        (3, {'upper': 'linen_tunic', 'lower': 'corduroy_trousers', 'feet': 'leather_boots'}),
        (0, {'upper': 'hide_coat', 'lower': 'hide_leggings', 'feet': 'hide_shoes'})]
def slot(it):
  t = it.get('type', '')
  if t.startswith('garment_upper') and it.get('kind') != 'cape': return 'upper'
  if t.startswith('garment_lower'): return 'lower'
  if t.startswith('footwear'): return 'feet'
  return None
items = {i['id']: i for i in json.load(open(sys.argv[1]))['items']}; it = items[sys.argv[2]]
if 'photo_with' in it: print(' '.join(it['photo_with'])); sys.exit(0)
era = int(it.get('era', 6)); S = next(s for e, s in SETS if era >= e)
if era == 2: S = dict(S, lower='hide_leggings')   # linen tunic era: no woven trousers yet
print(' '.join(c for k, c in S.items() if k != slot(it) and c in items and c != it['id']))
