"""Space craft finishes read the way glb_audit reads them (duet b3-audit-fixes, 15 Dec). Plain Python, no Blender.

  - a bright (>= 0.3, the albedo rule's bar) finish in finish_specs' METAL class is a bare metal: metal >= 0.5, unless its name says it is coated (frost:
    ice on a cryogenic tank is a dielectric). Bare Al-Li at metal 0.0 was a pale grey plastic: glb_audit's albedo rule
    failed the suborbital hop and the crew launcher on it (42 % of the hop's atlas).
  - a bright (linear luminance >= 0.5) finish in the PAINT class carries a white word, so glb_audit's white_ok class
    (duet/b3-white-ok) reads it as a white coat: the transfer ship's 'water_tank' (0.6) did not.
Every committed spec, and every designer's fresh output, must pass; the old al_li and water_tank lines are planted.

  python3 -m unittest discover -s tools/pipes/space/tests -p 'test_finish_names.py' -v
"""
import glob, json, os, re, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); SPACE = os.path.dirname(HERE); sys.path.insert(0, SPACE)
import finish_specs  # noqa: E402

COATED = re.compile(r'frost|paint|white|coat', re.I)
WHITE = re.compile(r'white|pale|paint|enamel|frost|snow', re.I)
METAL = set(finish_specs.CLS['metal']['mats']); PAINT = set(finish_specs.CLS['paint']['mats'])


def problems(mats):
  out = []
  for name, v in mats.items():
    rgb, metal = v[1], v[3]
    if isinstance(rgb, list) and len(rgb) == 3:
      lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    else:
      continue
    if name in METAL and metal < 0.5 and lum >= 0.3 and not COATED.search(name):   # bright enough to count in the albedo rule
      out.append('%s: metal-class finish at metal %.1f reads as grey plastic' % (name, metal))
    if name in PAINT and lum >= 0.5 and metal < 0.5 and not WHITE.search(name):
      out.append('%s: bright paint (%.2f) with no white word' % (name, lum))
  return out


def spec_mats(path):
  return json.load(open(path))['fit']['assembly']['materials']


class FinishNames(unittest.TestCase):
  def test_planted_old_finishes_are_caught(self):
    old = {'al_li': ['metal_plate', [0.62, 0.62, 0.61], 0.25, 0.0, 2700],
           'al_li_frost': ['metal_plate', [0.68, 0.69, 0.70], 0.35, 0.0, 2700],
           'water_tank': ['metal_plate', [0.6, 0.6, 0.62], 0.35, 0.0, 1000],
           'hull_white': ['metal_plate', [0.62, 0.62, 0.6], 0.25, 0.0, 1850]}
    finish_specs.CLS['paint']['mats'].append('water_tank'); PAINT.add('water_tank')
    try:
      p = problems(old)
    finally:
      finish_specs.CLS['paint']['mats'].remove('water_tank'); PAINT.discard('water_tank')
    self.assertEqual(len(p), 2, p)
    self.assertTrue(p[0].startswith('al_li:') and p[1].startswith('water_tank:'), p)

  def test_committed_specs(self):
    n = 0
    for f in sorted(glob.glob(os.path.join(SPACE, 'specs', '*.json'))):
      try:
        mats = spec_mats(f)
      except (KeyError, TypeError):
        continue
      n += 1
      self.assertEqual(problems(mats), [], os.path.basename(f))
    self.assertGreater(n, 5)

  def test_designers_regenerate_the_committed_specs(self):
    # the committed specs are the designers' output: a hand edit to a spec would be lost on the next design run
    pairs = [('rocket', 'era6_suborbital_hop'), ('rocket', 'era7_crew_launcher'), ('capsule', 'era7_return_capsule'),
             ('railcraft', 'era7_rail_sounder'), ('ship', 'eraB_transfer_ship')]
    with tempfile.TemporaryDirectory() as td:
      for mod, sid in pairs:
        out = os.path.join(td, sid + '.json')
        subprocess.run([sys.executable, mod + '.py', os.path.join('designs', sid + '.json'), out], cwd=SPACE, check=True, capture_output=True)
        self.assertEqual(json.load(open(out)), json.load(open(os.path.join(SPACE, 'specs', sid + '.json'))), sid)
        self.assertEqual(problems(spec_mats(out)), [], sid)


if __name__ == '__main__':
  unittest.main()
