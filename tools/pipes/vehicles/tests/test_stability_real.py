# Stability faults on a real built boat (needs a CPU chain output: STAB_DIR = the vehicle's work dir with item.json,
# raw_5.use.json and c5/<id>.glb, e.g. /tmp/lv/era7_lifeboat after chain.sh). Each case runs vehicles/fit_vehicle.py:
#   none            the boat as built rights itself (no stability issue)
#   weights_high    engines, fuel and fit-out lifted to wheelhouse height: capsizes (and the engines sit outside the hull)
#   aft_door_open   measured with the watertight door open: the house floods, it can't come back up
import json, os, re, subprocess, sys, tempfile, unittest
D = os.environ.get('STAB_DIR', '/tmp/lv/era7_lifeboat'); BL = os.environ.get('BLENDER_PY', '/tmp/bpyenv/bin/python')
FIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fit_vehicle.py')


def fit(item, env=None):
  it = json.load(open(os.path.join(D, 'item.json'))); item(it); t = tempfile.mkdtemp(); ij = os.path.join(t, 'item.json'); json.dump(it, open(ij, 'w'))
  e = dict(os.environ, USE_JSON=os.path.join(D, 'raw_5.use.json'), **(env or {}))
  out = subprocess.run([BL, FIT, '--', os.path.join(D, 'c5', it['id'] + '.glb'), ij, os.path.join(t, 'fit')], env=e, capture_output=True, text=True).stdout
  m = re.search(r'^FIT (\{.*\})$', out, re.M); return [i for i in json.loads(m.group(1))['issues'] if i.startswith('stability')] if m else ['NO FIT']


@unittest.skipUnless(os.path.exists(os.path.join(D, 'item.json')), 'no built boat in STAB_DIR')
class RealBoat(unittest.TestCase):
  def test_as_built_rights_itself(self): self.assertEqual(fit(lambda it: None), [])

  def test_weights_high_capsizes(self):
    def up(it):
      for x in it['fit']['extra_kg']: x['at'][2] = 0.6
    iss = fit(up); self.assertTrue(any('capsizes' in i for i in iss), iss)

  def test_door_open_floods(self):
    iss = fit(lambda it: None, {'FIT_OPEN': 'aft_door'}); self.assertTrue(any('capsizes' in i for i in iss), iss)


if __name__ == '__main__': unittest.main()
