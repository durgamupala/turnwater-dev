# Planted-fault tests for landcover.py: the generated planet passes; forest everywhere, no forest, salt-and-pepper
# classes and forest in the dry lands each fail.  Run from tools/pipes/planet:  python3 -m unittest tests.test_landcover
import os, sys, subprocess, tempfile, shutil, unittest
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import landcover as LC
TMP = tempfile.mkdtemp(); C0 = L0 = None

def setUpModule():
  global C0, L0
  hp, cp = os.path.join(TMP, 'h.npy'), os.path.join(TMP, 'c.npz')
  for cmd in (['veyra_height.py', hp, '1024', '1209'], ['climate.py', hp, cp, '1024']):
    subprocess.run([sys.executable, os.path.join(HERE, cmd[0])] + cmd[1:], check=True, capture_output=True)
  C0 = dict(np.load(cp)); L0 = LC.classify(C0)
def tearDownModule(): shutil.rmtree(TMP, ignore_errors=True)
def g(L): return {k: v['verdict'] for k, v in LC.gates(C0, L)['gates'].items()}

class Landcover(unittest.TestCase):
  def test_clean(self): self.assertEqual(LC.gates(C0, L0)['verdict'], 'PASS', LC.gates(C0, L0)['gates'])
  def test_forest_everywhere(self):
    L = L0.copy(); L[np.isin(L, (5, 6, 3))] = 7; r = g(L); self.assertEqual(r['forest'], 'FAIL'); self.assertEqual(r['desert'], 'FAIL')
  def test_no_forest(self):
    L = L0.copy(); L[np.isin(L, (4, 7, 8))] = 6; self.assertEqual(g(L)['forest'], 'FAIL')
  def test_salt_and_pepper(self):
    L = L0.copy(); m = np.isin(L, (6, 7, 8)); rng = np.random.default_rng(1); L[m] = rng.choice([6, 7], m.sum()).astype(np.uint8)
    self.assertEqual(g(L)['coherent'], 'FAIL')
  def test_forest_in_dry_land(self):
    L = L0.copy(); m = (C0['height'] > 0) & np.isin(C0['koppen'], (4, 5))
    L[m & (C0['aridity'] < np.quantile(C0['aridity'][m], 0.5))] = 7; L[m & (C0['aridity'] >= np.quantile(C0['aridity'][m], 0.5))] = 6
    self.assertEqual(g(L)['follows_rain'], 'FAIL')

if __name__ == '__main__': unittest.main()
