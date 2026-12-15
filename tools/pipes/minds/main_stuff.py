# The stuff a minds build shows most of: summed outer surface by stuff, where a coat (role 'coating', a paint or daub
# over a host part) takes the face it covers from its host. pod_gates.sh judges each build's close-up crops and colour
# against real photos of THIS stuff. 13 Dec: an ochre-painted granite pot was judged against granite photos (the
# 0.04 mm coat had almost no area of its own) and read saturation z +4.3.
import shapes as S


def area(p):
  # true outer surface for round forms: the bounding box of a thin rod_path ring (tally store's 3 mm hide thong round
  # an 18 cm pot) counted as a 0.19 x 0.19 m slab, so the build was judged as hide while it shows red clay (13 Dec)
  import math
  sh = p['shape']; k = sh['kind']
  if k == 'rod_path':
    pts = sh['points']; L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:])); return 2 * math.pi * sh['r'] * L
  if k == 'sphere': return 4 * math.pi * sh['r'] ** 2
  if k == 'cylinder': return 2 * math.pi * sh['r'] * (sh['h'] + sh['r'])
  if k == 'tube': return 2 * math.pi * (sh['r_out'] + sh['r_in']) * sh['h'] + 2 * math.pi * (sh['r_out'] ** 2 - sh['r_in'] ** 2)
  he = S.half_extent_local(k, {a: v for a, v in sh.items() if a != 'kind'})
  return 8 * (he[0] * he[1] + he[1] * he[2] + he[0] * he[2])


def main_stuff(D):
  A = {}; byid = {p['id']: p for p in D['parts']}
  for p in D['parts']: A[p['material']] = A.get(p['material'], 0) + area(p)
  for p in D['parts']:
    if p.get('role') != 'coating': continue
    sh = p['shape']; a = area(p)
    host = next((q for q in D['parts'] if q is not p and q['shape'].get('r_out') is not None and sh.get('r_in') is not None
                 and abs(q['shape']['r_out'] - sh['r_in']) < 0.002), None)
    hm = host['material'] if host else max((m for m in A if m != p['material']), key=A.get, default=None)
    if hm and hm != p['material']:
      A[hm] = max(0.0, A[hm] - a); A[p['material']] += a   # the coat's own face, counted once more for the face it hides
  return max(A, key=A.get)
