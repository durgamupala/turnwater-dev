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

# --- main-stuff colour (13 Dec): the colour gate compares the WHOLE object with photos of its main stuff. On mixed
# builds that judged a clay jar and thin shaded legs as oak (wire relay, heliograph luma 0.19 vs 0.24). The studio shot
# gets a mask of the main stuff only (prop_shot UPMASK_SKIP = every other material); shot_main.png keeps those pixels
# and paints the rest with the studio backdrop, so colour_gate's object finder sees only the main stuff.
def main_regex(design):
  from main_stuff import main_stuff
  return '^(?!(%s)(_|$))' % main_stuff(design)

def main_shot(d, min_px=3000):
  import numpy as np
  from PIL import Image
  s, full, mo = (os.path.join(d, n) for n in ('shot.png', 'shot.png.up.png', 'shot.png.upc.png'))
  if not all(os.path.exists(p) for p in (s, full, mo)): return s
  im = np.asarray(Image.open(s).convert('RGB')).copy(); F = np.asarray(Image.open(full).convert('RGB')).max(2) > 127
  M = np.asarray(Image.open(mo).convert('RGB')).max(2) > 127
  if M.sum() < min_px or (~F).sum() < 100: return s
  bg = np.median(im[~F], 0).astype(np.uint8); im[F & ~M] = bg
  out = os.path.join(d, 'shot_main.png'); Image.fromarray(im).save(out); return out

# --- which stuff the tops are (13 Dec): the top check's control is a raw-scan slab of ONE stuff. The line station's
# tops are mostly its pale oak boards, yet it was judged against the clay control (its main stuff by surface). The top
# control is the coloured stuff with the most upward-facing (plan) area.
def top_stuff(design):
  from crop_targets import world_box
  sk = skip(design); import re
  rx = re.compile(sk) if sk else None; A = {}
  for p in design.get('parts', []):
    m = p.get('material')
    if not m or (rx and rx.search(m)): continue
    try: lo, hi = world_box(p)
    except Exception: continue
    sh = p['shape']; up = not p.get('rot') or not any(p.get('rot'))
    import math
    if up and sh['kind'] in ('tube', 'ring'): a = math.pi * (sh['r_out'] ** 2 - sh['r_in'] ** 2)   # a pot's plan is its rim
    elif up and sh['kind'] in ('cylinder', 'disc'): a = math.pi * sh['r'] ** 2
    elif sh['kind'] == 'rod_path':   # a cord's plan is its width x length, never its bounding box
      pts = sh['points']; a = 2 * sh['r'] * sum(math.dist(u, v) for u, v in zip(pts, pts[1:]))
    else: a = float((hi[0] - lo[0]) * (hi[1] - lo[1]))
    A[m] = A.get(m, 0) + a
  if not A:
    from main_stuff import main_stuff; return main_stuff(design)
  return max(A, key=A.get)

def top_ctl(R, i):
  """colour_items 'top_control' for item i in run dir R: the raw-scan field shot of the item's top stuff."""
  try: ts = top_stuff(json.load(open(os.path.join(R, i, 'design.json'))))
  except Exception: return {}
  f = os.path.join(R, '_control_%s' % ts, 'field.png')
  return {'top_control': f} if os.path.exists(f + '.up.png') else {}

# --- all-metal builds (14 Dec, day-90 fivo: one copper coil): every top is a metal mirroring the sky, so 'tops lose
# their colour in sunlight' is physics, not a sheen bug (the top check exists for dielectric sheen, owner 11 Dec).
# Such builds get no top check (verdict 'N/A'); metal colour itself is still judged by the colour gate.
def metal_only(d):
  p = os.path.join(d, 'design.json')
  if not os.path.exists(p): return False
  L = json.load(open(os.path.join(H, 'looks.json')))['looks']
  st = {q.get('material') for q in json.load(open(p)).get('parts', []) if q.get('material')}
  return bool(st) and all(L.get(s, {}).get('albedo') == 'f0' for s in st)
