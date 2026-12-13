# Which stuffs the colour gate's top check should leave out, and which mask it should use (13 Dec).
# top_check asks whether an object's sunlit tops lose their colour against its own sides (owner 11 Dec: the sledge deck
# "still white"). On a mixed object that question is unfair to stuffs with no colour to lose: the bird loft's granite
# footing has a big, honestly grey top under a brown wooden loft (minds12a: top sat 0.02 vs sides 0.36). Those stuffs
# (achromatic looks: stone, iron, and every metal, whose tops mirror the sky) are masked out of a second UPMASK render
# (prop_shot UPMASK_SKIP -> field.png.upc.png); the coloured stuffs' tops are still judged against their sides.
#   python3 top_mask.py skip DESIGN.json     -> regex of material-name prefixes to leave out ('' = none)
#   python3 top_mask.py pick ITEM_DIR        -> the field shot to judge: field_c.png (linked to the masked render) when
#                                               that mask still holds enough tops, else field.png
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__))
ACHRO = 0.25   # (max - min) / max of the look's linear albedo below this = no colour to lose (granite 0.15, oak 0.57)

def skip(design):
  L = json.load(open(os.path.join(H, 'looks.json')))['looks']
  st = sorted({p.get('material') for p in design.get('parts', []) if p.get('material')})
  out = []
  for s in st:
    a = L.get(s, {}).get('albedo')
    if a == 'f0' or L.get(s, {}).get('clear'): out.append(s); continue
    if isinstance(a, list) and (max(a) - min(a)) / max(max(a), 1e-4) < ACHRO: out.append(s)
  if len(out) == len(st): return ''   # all achromatic: the gate's own achromatic rule handles it
  return '^(%s)(_|$)' % '|'.join(out) if out else ''

def enough(mask):
  import numpy as np
  from PIL import Image
  m = np.asarray(Image.open(mask).convert('RGB'), np.float32) / 255
  up = (m[..., 0] > 0.5).sum(); sd = ((m[..., 1] > 0.5) & ~(m[..., 0] > 0.5)).sum()
  return up >= 200 and sd >= 200 and up >= 0.03 * (up + sd)   # colour_gate._tops 'few' rule

def pick(d):
  f = os.path.join(d, 'field.png'); c = f + '.upc.png'
  if os.path.exists(c) and enough(c):
    fc = os.path.join(d, 'field_c.png')
    for a, b in ((f, fc), (c, fc + '.up.png')):
      if os.path.lexists(b): os.remove(b)
      os.symlink(os.path.basename(a), b)
    return fc
  return f

if __name__ == '__main__':
  if sys.argv[1] == 'skip': print(skip(json.load(open(sys.argv[2]))))
  else: print(pick(sys.argv[2]))
