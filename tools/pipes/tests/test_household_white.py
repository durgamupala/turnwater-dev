"""Household white finishes read the way glb_audit's albedo rule reads them (duet b3-household-white, 15 Dec).
Plain Python, no Blender: parses the flat_mat/mo_* calls in household/make.py and modern.py.

  - a bright (linear luminance >= 0.6) opaque, non-metal, non-emissive PLASTIC must carry a white_ok word: glb_audit's
    white_ok class (duet/b3-white-ok) no longer lets every 'plastic' through, so 'seat plastic' at 0.9 would FAIL
  - a white_ok finish must stay at or under WHITE_OK_MAX 0.9: real white plastic, paint and glaze sit ~0.75-0.88
    linear; above 0.9 reads as a blown render white (and FAILs the audit's ceiling)
Planted faults: the old toilet seat and toothpaste cap lines must be caught.

  python3 -m unittest discover -s tools/pipes/tests -p 'test_household_white.py'
"""
import json, os, re, unittest

PIPES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HH = os.path.join(PIPES, 'household')
_words = json.load(open(os.path.join(PIPES, 'qa', 'material_words.json')))
# the shared class once duet/b3-white-ok is merged; until then the same words, copied from that branch
WHITE_OK = re.compile(_words.get('white_ok', r'white|white_?ok|pale|paint|enamel|powder.?coat|limestone|marble|chalk|lime|gypsum|alabaster|travertine|quartz|plaster|frost|snow|clear|card|tuning scale|dial|tape blade|printed|glaze|china|fleece|pulp|paste|cheese|peel|towel|terry|knit|laundry|print|gauge|scourer|board|salt|straw|reed|thatch|rush|glass|soap|bone|shell|sand|wax|cloud|ice|foam|tooth|teeth|eye|cotton|linen|sail|canvas|porcelain|light|lamp|emit|screen'), re.I)
CALL = re.compile(r"(flat_mat|mo_\w+)\('([^']+)',\s*\(([0-9.]+),\s*([0-9.]+),\s*([0-9.]+)\)([^\n]*)")


def problems(src):
  out = []
  for m in CALL.finditer(src):
    name = m.group(2); rgb = [float(x) for x in m.group(3, 4, 5)]; rest = m.group(6)
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    if m.group(1) == 'mo_glass' or re.search(r'metal=1|transmission=|emit=', rest.split(')')[0] + rest[:80]): continue
    if lum >= 0.6 and 'plastic' in name and not WHITE_OK.search(name):
      out.append('%s: bright plastic (%.2f) with no white_ok word' % (name, lum))
    if lum > 0.9 and WHITE_OK.search(name) and not re.search(r'light|lamp|emit|screen|cloud|snow', name):
      out.append('%s: white_ok finish at %.2f, over WHITE_OK_MAX 0.9' % (name, lum))
  return out


class HouseholdWhite(unittest.TestCase):
  def test_planted_old_lines_are_caught(self):
    old = ("seatm = flat_mat('seat plastic', (0.9, 0.9, 0.88), rough=0.3, spec=0.5)\n"
           "x = flat_mat('cap white plastic', (0.95, 0.95, 0.95), rough=0.4)\n"
           "y = flat_mat('toe grille plastic', (0.04, 0.04, 0.045), rough=0.5)\n"
           "z = flat_mat('tap chrome metal', (0.86, 0.86, 0.87), rough=0.06, metal=1.0)\n")
    p = problems(old)
    self.assertEqual(len(p), 2, p)
    self.assertIn('seat plastic', p[0]); self.assertIn('cap white plastic', p[1])

  def test_household_sources_clean(self):
    for f in ('make.py', 'modern.py'):
      self.assertEqual(problems(open(os.path.join(HH, f)).read()), [], f)


if __name__ == '__main__':
  unittest.main()
