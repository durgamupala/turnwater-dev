# Planted-fault tests for climate.py + rivers.py + hydro_gates.py (and erode.py): the clean planet passes every gate;
# each gate FAILS a planet broken the way generated worlds break (deserts at the equator, jungle at the poles, tundra
# in the tropical lowlands, no rain shadow, comb-like rivers, every hollow a lake or a closed basin, a dried-out world).
# Run from tools/pipes/planet:  python3 -m unittest tests.test_hydro_gates
import os, sys, subprocess, tempfile, shutil, unittest
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import hydro_gates as HG, rivers, erode
TMP = tempfile.mkdtemp(); C0 = N0 = None

def setUpModule():
  global C0, N0
  hp, cp, rp = (os.path.join(TMP, n) for n in ('h.npy', 'c.npz', 'r.npz'))
  for cmd in (['veyra_height.py', hp, '1024', '1209'], ['climate.py', hp, cp, '1024'], ['rivers.py', cp, rp]):
    subprocess.run([sys.executable, os.path.join(HERE, cmd[0])] + cmd[1:], check=True, capture_output=True)
  C0, N0 = dict(np.load(cp)), dict(np.load(rp))
def tearDownModule(): shutil.rmtree(TMP, ignore_errors=True)
def lat2(C): H, W = C['height'].shape; return np.abs((0.5 - (np.arange(H) + 0.5) / H) * 180)[:, None] * np.ones((1, W))
def verdict(C, N, k): return HG.run(C, N)['gates'][k]['verdict']

class Clean(unittest.TestCase):
  def test_all_pass(self):
    r = HG.run(C0, N0); self.assertEqual(r['verdict'], 'PASS', {k: v['value'] for k, v in r['gates'].items() if v['verdict'] != 'PASS'})

class ClimateFaults(unittest.TestCase):
  def test_equator_desert(self):
    C = dict(C0); K = C['koppen'].copy(); land = C['height'] > 0; A = lat2(C)
    K[land & (A < 10)] = 2; K[land & (A >= 15) & (A < 35)] = 4; C['koppen'] = K
    self.assertEqual(verdict(C, N0, 'deserts'), 'FAIL')
  def test_polar_jungle(self):
    C = dict(C0); K = C['koppen'].copy(); K[(C['height'] > 0) & (lat2(C) > 40)] = 1; C['koppen'] = K
    self.assertEqual(verdict(C, N0, 'tropics'), 'FAIL')
  def test_lowland_tundra(self):
    C = dict(C0); K = C['koppen'].copy(); K[(C['height'] > 0) & (C['height'] < 500) & (lat2(C) < 20)] = 6; C['koppen'] = K
    self.assertEqual(verdict(C, N0, 'alpine'), 'FAIL')
  def test_no_rain_shadow(self):
    C = dict(C0); C['P'] = np.full_like(C['P'], 800.0); self.assertEqual(verdict(C, N0, 'shadow'), 'FAIL')
  def test_dried_world(self):
    C = dict(C0); C['P'] = C['P'] * 0.5; self.assertEqual(verdict(C, N0, 'water'), 'FAIL')
  def test_all_dry(self):
    C = dict(C0); K = C['koppen'].copy(); K[(C['height'] > 0) & (K != 6)] = 3; C['koppen'] = K
    self.assertEqual(verdict(C, N0, 'koppen'), 'FAIL')

class RiverFaults(unittest.TestCase):
  def test_all_closed(self):
    N = dict(N0); N['endorheic'] = C0['height'] > 0; self.assertEqual(verdict(C0, N, 'endorheic'), 'FAIL')
  def test_lake_world(self):
    N = dict(N0); N['lake'] = (C0['height'] > 0) & (C0['height'] < 400); self.assertEqual(verdict(C0, N, 'lakes'), 'FAIL')
  def test_straight_rivers(self):
    # length grows as fast as area (L ~ A^1): rivers that never widen into basins
    N = dict(N0); N['length_km'] = N['area_km2'] * 0.01; self.assertEqual(verdict(C0, N, 'hack'), 'FAIL')
  def test_comb_network(self):
    # every first-order stream joins a trunk directly: order 1 hugely outnumbers order 2
    N = dict(N0); s = N['strahler'].copy(); s[s >= 3] = 2; N['strahler'] = s
    self.assertEqual(verdict(C0, N, 'horton'), 'FAIL')

class Balance(unittest.TestCase):
  def bowl(self, P_rim):
    # a closed bowl (rim 900 m, floor 300 m) with a dry floor (150 mm) and a rim of P_rim mm
    H, W = 64, 128; y, x = np.mgrid[0:H, 0:W]; r = np.hypot((y - 32) / 20.0, (x - 64) / 40.0)
    h = np.where(r < 1, 300 + 600 * r ** 2, -1000.0).astype(np.float32)
    T = np.full((H, W), 20.0, np.float32); P_ = np.where(r < 0.3, 150.0, float(P_rim)).astype(np.float32)
    ar = (P_ / (20 * (T + 7))).astype(np.float32)
    return dict(height=h, P=P_, T_mean=T, T_warm=T + 5, T_cold=T - 5, aridity=ar, koppen=np.zeros((H, W), np.uint8))
  def test_dry_bowl_stays_closed(self):
    N = rivers.network(self.bowl(150)); self.assertGreater(int(N['endorheic'].sum()), 0)
  def test_wet_rim_fills_and_spills(self):
    # runoff from a wet rim exceeds what a lake the size of the bowl can evaporate: it overflows to the sea
    N = rivers.network(self.bowl(3000)); self.assertEqual(int(N['endorheic'].sum()), 0)

class Erosion(unittest.TestCase):
  def test_steady_has_no_pits(self):
    rng = np.random.default_rng(1); H, W = 64, 128
    land = np.zeros((H, W), bool); land[10:54, 20:108] = True
    U = np.where(land, rng.random((H, W)) * 100 + 10, 0.0)
    h = erode.steady(U, land, passes=3)
    rec, order, _ = erode._drain(h, land); rec = erode._rho8(h, land, rec, (40075.0 / W) * np.ones(H), 20037.5 / H, rng)
    hr = h.ravel(); r = rec[land.ravel() & (rec >= 0)]; c = np.flatnonzero(land.ravel() & (rec >= 0))
    self.assertTrue((hr[c] >= hr[r] - 1e-6).all())

if __name__ == '__main__': unittest.main()
