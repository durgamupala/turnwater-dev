# Where the material crops should look (13 Dec, CPU pre-check): invent/crops.py without targets frames ~0.4 x the whole
# build and, after 360 failed tries, takes whatever it hits. On the bird loft (3 m tall) all 3 crops were a 7 cm post
# against grey studio sky (realness z -5 vs the raw-scan slab control -1.2): the photo bar judged the framing, not the
# wood. This writes crops.py's CROP_TARGETS: the main stuff's broad parts (world boxes from the design, relative to
# the build's min corner), biggest first, so every crop is filled by that stuff's surface.
#   python3 crop_targets.py DESIGN.json OUT.json   (prints the number of boxes; 0 -> no file, crops.py's default)
import json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shapes as S
from main_stuff import main_stuff, area

def world_box(p):
  sh = p['shape']; k = sh['kind']; d = {a: v for a, v in sh.items() if a != 'kind'}
  R = S.euler(p.get('rot')); at = np.asarray(p.get('at', (0, 0, 0)), float)
  if k == 'rod_path':   # points are in the part's frame; never mirror them about the origin
    P = (R @ np.asarray(S.path_points(k, d), float).T).T + at; return P.min(0) - d['r'], P.max(0) + d['r']
  he = np.abs(R) @ np.asarray(S.half_extent_local(k, d), float); return at - he, at + he

def targets(D, min_mid=0.08):
  m = main_stuff(D); boxes = []; lo_all = None
  for p in D['parts']:
    try: lo, hi = world_box(p)
    except Exception: continue
    lo_all = lo if lo_all is None else np.minimum(lo_all, lo)
    ext = np.sort(hi - lo)
    if p['material'] == m and ext[1] >= min_mid:
      dz = hi[2] - lo[2]; flat = dz < 0.3 * ext[1]   # a flat board or deck: its face is up, look from above
      boxes.append((area(p), lo, hi, [50, 85] if flat else None, p['id']))
  if not boxes:   # no single broad part (day-90 vuga, 14 Dec: 17 reeds of 4 cm in a lashed hex bundle, crops were one reed
    # against sky): the main stuff's touching bodies together, as one box. Only for packed bundles: a union of spaced
    # logs showed sky in the gaps (fire relay, 13 Dec), so the bodies' summed width must fill the box's width.
    bs = [(p, *world_box(p)) for p in D['parts'] if p['material'] == m and p.get('role') not in ('floor',)]
    if len(bs) >= 3:
      lo = np.min([b[1] for b in bs], 0); hi = np.max([b[2] for b in bs], 0); ext = np.sort(hi - lo)
      fill = sum(np.prod(np.sort(b[2] - b[1])[:2]) for b in bs) / max(np.prod(ext[:2]), 1e-9)   # cross-section packing
      if ext[1] >= min_mid and fill >= 0.6:
        dz = hi[2] - lo[2]; flat = dz < 0.3 * ext[1]
        return m, [dict({'lo': (lo - lo_all).round(4).tolist(), 'hi': (hi - lo_all).round(4).tolist(), 'parts': [b[0]['id'] for b in bs]}, **({'el': [50, 85]} if flat else {}))]
  boxes.sort(key=lambda b: -b[0])
  return m, [dict({'lo': (lo - lo_all).round(4).tolist(), 'hi': (hi - lo_all).round(4).tolist(), 'parts': [pid]}, **({'el': el} if el else {})) for _, lo, hi, el, pid in boxes[:4]]

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); m, bx = targets(D)
  if bx: json.dump([{'tag': 'main', 'boxes': bx}], open(sys.argv[2], 'w'))
  print(len(bx))
