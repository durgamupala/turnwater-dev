# The stuff a minds build shows most of: summed outer surface by stuff, where a coat (role 'coating', a paint or daub
# over a host part) takes the face it covers from its host. pod_gates.sh judges each build's close-up crops and colour
# against real photos of THIS stuff. 13 Dec: an ochre-painted granite pot was judged against granite photos (the
# 0.04 mm coat had almost no area of its own) and read saturation z +4.3.
import shapes as S


def area(p):
  he = S.half_extent_local(p['shape']['kind'], {k: v for k, v in p['shape'].items() if k != 'kind'})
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
