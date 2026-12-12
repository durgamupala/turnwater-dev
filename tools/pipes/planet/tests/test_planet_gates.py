# Planted-fault tests for planet_gates.py: each gate must PASS the clean planet and FAIL a planet broken the way
# real pipelines break (shallow oceans, smooth blob coasts, noise relief, wrong land share, backwards storms, tropical
# snow, bright green seas). Run from tools/pipes/planet:  python3 -m unittest tests.test_planet_gates
import os, sys, subprocess, tempfile, shutil, unittest
import numpy as np
from PIL import Image
from scipy import ndimage
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import planet_gates as PG, cloudsrc
TMP = tempfile.mkdtemp(); HP = os.path.join(TMP, 'h.npy')

def setUpModule():
  subprocess.run([sys.executable, os.path.join(HERE, 'veyra_height.py'), HP, '1024', '1209'], check=True, capture_output=True)
def tearDownModule(): shutil.rmtree(TMP, ignore_errors=True)
def H(): return np.load(HP)
def lat2d(h): return np.abs(PG.lat_of(h.shape[0]))[:, None] * np.ones((1, h.shape[1]))

def maps(h, ocean=(0.012, 0.02, 0.078), ice_tropics=False, clouds=None):
  d = tempfile.mkdtemp(dir=TMP); Hh, W = h.shape; lat = lat2d(h); sea = h < 0
  al = np.where(sea[..., None], np.array(ocean), np.array([0.35, 0.33, 0.25])).astype(np.float32)
  ice = ((lat > 70) & ~sea).astype(np.float32)
  if ice_tropics: ice = np.maximum(ice, ((lat < 20) & ~sea & (h < 800)).astype(np.float32))
  mk = np.stack([sea.astype(np.float32), ice, np.zeros_like(ice)], -1)
  if clouds is None:   # Earth-like zonal cover: equator band, dry subtropics, storm tracks, plus weather noise
    z = 0.18 * np.exp(-(lat / 7) ** 2) + 0.28 * np.exp(-((lat - 55) / 10) ** 2) + 0.1
    clouds = np.clip(z + 0.05 * ndimage.gaussian_filter(np.random.default_rng(3).random(h.shape), 3), 0, 1)
  for n, a in (('albedo.webp', al), ('mask.webp', mk), ('clouds.webp', np.stack([clouds] * 3, -1))):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(d, n), lossless=True)
  return d

class Clean(unittest.TestCase):
  def test_clean_passes(self):
    r = PG.run(HP, maps(H()))
    self.assertEqual(r['verdict'], 'PASS', r['gates'])

class Terrain(unittest.TestCase):
  def test_shallow_ocean(self):
    h = H(); h[h < 0] *= 0.25
    self.assertFalse(PG.g_hypso(h)[0])
  def test_mountain_world(self):
    h = H(); h[h > 0] = h[h > 0] * 2.5
    self.assertFalse(PG.g_hypso(h)[0])
  def test_too_much_land(self):
    h = H() + 1500.0
    self.assertFalse(PG.g_land(h)[0])
  def test_blob_coasts(self):
    h = ndimage.gaussian_filter(H(), 8, mode='wrap')
    self.assertFalse(PG.g_coast(h)[0])
  def test_noise_relief(self):
    h = H() + np.random.default_rng(1).normal(0, 900, H().shape).astype(np.float32)
    self.assertFalse(PG.g_spectrum(h)[0])

class Surface(unittest.TestCase):
  def test_tropical_snow(self): self.assertFalse(PG.g_ice(H(), maps(H(), ice_tropics=True))[0])
  def test_green_bright_ocean(self): self.assertFalse(PG.g_ocean(maps(H(), ocean=(0.15, 0.35, 0.2)), H())[0])
  def test_flat_clouds(self): self.assertFalse(PG.g_clouds(maps(H(), clouds=np.full(H().shape, 0.3)))[0])
  def test_backwards_storms(self):
    ew = lambda cl: np.roll(cl[:, ::-1], int(cl.shape[1] * 137 / 360), 1)
    self.assertFalse(cloudsrc.turn_ok(ew)); self.assertTrue(cloudsrc.turn_ok())

if __name__ == '__main__': unittest.main()
