"""Planted-fault tests for the space pipeline's gates: each gate must go red on the fault it is written for, and the
real pipeline's own output must pass. CPU only, no Blender (numpy, scipy, Pillow), about a minute.

  python3 -m unittest discover -s tools/pipes/space/tests -p 'test_*.py' -v

Clean cases are made by the pipeline itself at a small size (body_maps.py, giants.py at 1024; stars.py with no sky map),
then each fault is planted in a copy: a map changed, a number in the stats changed, a file removed.
Gates covered (the seam rule now also compares the median step, so the 3 km date-line cliff on the small moon goes red):
  gates.py        albedo maria sfd resurfaced paterae depth seam poles relief volcano caps
  giant_gates.py  bands zonal albedo spin roche seam poles
  star_gates.py   naked_eye slope flatten plane views
  rocket.py       stage cannot reach its dv; no engine cluster fits the body (was recorded, never enforced)
  run*.sh         every python heredoc parses (run.sh's photo list had its closing '})' inside a comment)
"""
import ast, glob, json, math, os, re, shutil, subprocess, sys, tempfile, unittest

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__)); SPACE = os.path.dirname(HERE); sys.path.insert(0, SPACE)
import gates as MG  # noqa: E402
import giant_gates as GG  # noqa: E402
import star_gates as SG  # noqa: E402
import rocket  # noqa: E402

W = 1024
MOONS = ('small_moon', 'warm_giant_fire_moon', 'ember_sister', 'asteroid_rubble', 'great_moon', 'warm_giant_ice_moon')   # pass at 1024 (great and ice moon since duet moon-crater-1024)
GIANTS = ('giant_warm', 'giant_ringed', 'giant_ice')
CLEAN = {}


def setUpModule():
  root = tempfile.mkdtemp(prefix='space_gates_'); CLEAN['root'] = root
  for k in ('moons', 'giants', 'stars'): os.makedirs(os.path.join(root, k))
  py = [sys.executable, '-I']
  jobs = [py + [os.path.join(SPACE, 'body_maps.py'), b, os.path.join(root, 'moons'), str(W)] for b in MOONS]
  jobs += [py + [os.path.join(SPACE, 'giants.py'), b, os.path.join(root, 'giants'), str(W)] for b in GIANTS]
  jobs += [py + [os.path.join(SPACE, 'stars.py'), os.path.join(root, 'stars'), '0']]
  procs = [subprocess.Popen(j, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for j in jobs]
  for j, p in zip(jobs, procs):
    out = p.communicate()[0]
    if p.returncode: raise RuntimeError('clean build failed: %s\n%s' % (' '.join(j[2:]), out[-2000:]))


def tearDownModule(): shutil.rmtree(CLEAN.get('root', ''), ignore_errors=True)


def copy(kind):
  d = tempfile.mkdtemp(prefix=kind + '_', dir=CLEAN['root']); src = os.path.join(CLEAN['root'], kind)
  for f in os.listdir(src): shutil.copy(os.path.join(src, f), d)
  return d


def jload(p):
  with open(p) as f: return json.load(f)


def jsave(p, o):
  with open(p, 'w') as f: json.dump(o, f)
def lin(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
def png_load(p): return np.asarray(Image.open(p).convert('RGB'), np.float32) / 255.0
def png_save(p, a): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p)


class Gate(unittest.TestCase):
  def red(self, r, gate):
    self.assertIn(gate, r['gates'], 'gate %s did not run' % gate)
    self.assertEqual(r['gates'][gate]['verdict'], 'FAIL', '%s stayed green on its planted fault: %s' % (gate, r['gates'][gate]))
    self.assertEqual(r['verdict'], 'FAIL')

  def green(self, r):
    self.assertEqual(r['verdict'], 'PASS', {k: v for k, v in r['gates'].items() if v['verdict'] != 'PASS'})


class MoonGates(Gate):
  """space/gates.py on body_maps.py's own maps"""

  def body(self, name):
    d = copy('moons'); f = lambda k: os.path.join(d, name + k)   # noqa: E731
    return d, f

  def stats(self, name, **kw):
    d, f = self.body(name); st = jload(f('_stats.json')); st.update(kw); jsave(f('_stats.json'), st); return MG.run(d, name)

  def heights(self, name, fn):
    d, f = self.body(name); h = np.load(f('_height.npy')); np.save(f('_height.npy'), fn(h).astype(np.float32)); return MG.run(d, name)

  def test_clean_bodies_pass(self):
    for b in MOONS:
      with self.subTest(body=b): self.green(MG.run(os.path.join(CLEAN['root'], 'moons'), b))
    r = MG.run(os.path.join(CLEAN['root'], 'moons'), 'warm_giant_fire_moon'); self.assertTrue({'resurfaced', 'paterae'} <= set(r['gates']))
    r = MG.run(os.path.join(CLEAN['root'], 'moons'), 'ember_sister'); self.assertTrue({'volcano', 'caps'} <= set(r['gates']))

  # albedo: the map the renderer uses, not the number the generator wrote
  def test_albedo_map_too_bright(self):
    d, f = self.body('small_moon'); png_save(f('_albedo.png'), srgb(lin(png_load(f('_albedo.png'))) * 1.35))
    self.red(MG.run(d, 'small_moon'), 'albedo')

  def test_albedo_map_too_dark(self):
    d, f = self.body('asteroid_rubble'); png_save(f('_albedo.png'), srgb(lin(png_load(f('_albedo.png'))) * 0.6))
    self.red(MG.run(d, 'asteroid_rubble'), 'albedo')

  def test_albedo_stats_alone_cannot_fake_it(self):   # before the fix only the stats were read; now the map wins
    self.green(self.stats('small_moon', near_albedo=0.9, maria_near=0.9))

  # maria: the mare mask (red channel) on the near side
  def test_maria_mask_empty(self):
    d, f = self.body('small_moon'); m = png_load(f('_mask.png')); m[..., 0] = 0; png_save(f('_mask.png'), m)
    self.red(MG.run(d, 'small_moon'), 'maria')

  def test_maria_mask_flooded(self):
    d, f = self.body('small_moon'); m = png_load(f('_mask.png')); m[:, :, 0] = np.maximum(m[:, :, 0], (np.arange(m.shape[1]) % 3 == 0)[None, :]); png_save(f('_mask.png'), m)
    self.red(MG.run(d, 'small_moon'), 'maria')

  # sfd: crater size-frequency slope
  def test_sfd_too_shallow(self):   # small craters lost (e.g. a stamping bug): N(>D) flattens
    d, f = self.body('small_moon'); st = jload(f('_stats.json')); Dm = st['Dmin_km']
    st['craters'] = [c for c in st['craters'] if c[0] > 6 * Dm or c[0] < 2 * Dm]; jsave(f('_stats.json'), st)
    self.red(MG.run(d, 'small_moon'), 'sfd')

  def test_sfd_too_steep(self):     # small craters multiplied
    d, f = self.body('small_moon'); st = jload(f('_stats.json')); Dm = st['Dmin_km']
    st['craters'] += [c for c in st['craters'] if 2 * Dm < c[0] < 3 * Dm] * 6; jsave(f('_stats.json'), st)
    self.red(MG.run(d, 'small_moon'), 'sfd')

  # sfd on the two moons that used to fail at 1024 (duet moon-crater-1024): the faults a crater stamper really makes
  def test_sfd_size_pile(self):   # the old small-fresh-crater draw: 660 craters evenly between 1.2 and 4 x Dmin
    d, f = self.body('great_moon'); st = jload(f('_stats.json')); Dm = st['Dmin_km']; rng = np.random.default_rng(5)
    st['craters'] += [[float(x), 0.1, 0.2, 'simple'] for x in Dm * rng.uniform(1.2, 4, 660)]; jsave(f('_stats.json'), st)
    self.red(MG.run(d, 'great_moon'), 'sfd')

  def test_sfd_ice_moon_band_missing(self):   # a size band lost on a sparsely cratered moon (281 craters)
    d, f = self.body('warm_giant_ice_moon'); st = jload(f('_stats.json')); Dm = st['Dmin_km']
    st['craters'] = [c for c in st['craters'] if c[0] > 4 * Dm or c[0] < 1.6 * Dm]; jsave(f('_stats.json'), st)
    self.red(MG.run(d, 'warm_giant_ice_moon'), 'sfd')

  def test_sfd_ice_moon_too_steep(self):   # small craters doubled
    d, f = self.body('warm_giant_ice_moon'); st = jload(f('_stats.json')); Dm = st['Dmin_km']
    st['craters'] += [c for c in st['craters'] if c[0] < 1.5 * Dm]; jsave(f('_stats.json'), st)
    self.red(MG.run(d, 'warm_giant_ice_moon'), 'sfd')

  def test_sfd_ice_moon_too_shallow(self):   # every second small crater never stamped
    d, f = self.body('warm_giant_ice_moon'); st = jload(f('_stats.json')); Dm = st['Dmin_km']
    small = [i for i, c in enumerate(st['craters']) if c[0] < 2 * Dm]
    drop = set(small[::2]); st['craters'] = [c for i, c in enumerate(st['craters']) if i not in drop]; jsave(f('_stats.json'), st)
    self.red(MG.run(d, 'warm_giant_ice_moon'), 'sfd')

  # resurfaced / paterae: the volcanic moon
  def test_resurfaced_has_craters(self):
    d, f = self.body('warm_giant_fire_moon'); st = jload(f('_stats.json')); st['craters'] = [[40.0, 0.2, 0.3, 'old']]; jsave(f('_stats.json'), st)
    self.red(MG.run(d, 'warm_giant_fire_moon'), 'resurfaced')

  def test_paterae_none(self): self.red(self.stats('warm_giant_fire_moon', paterae=0), 'paterae')

  def test_paterae_too_many(self):
    st = jload(os.path.join(CLEAN['root'], 'moons', 'warm_giant_fire_moon_stats.json'))
    self.red(self.stats('warm_giant_fire_moon', paterae=st['paterae'] * 3), 'paterae')

  # depth: measured rim-to-floor on the height map against Pike's fresh-crater depth
  def test_depth_craters_smoothed_away(self):
    def blur(h): return ndimage.gaussian_filter(h, sigma=12, mode=('nearest', 'wrap'))
    self.red(self.heights('small_moon', blur), 'depth')

  def test_depth_craters_too_deep(self):
    self.red(self.heights('small_moon', lambda h: h * 2.2), 'depth')

  def test_depth_too_few_measured(self):   # only small craters left in the list: fewer than 8 can be measured
    d, f = self.body('ember_sister'); st = jload(f('_stats.json')); px = 2 * math.pi * st['radius_km'] / W
    st['craters'] = [c for c in st['craters'] if c[0] / px < 8]; jsave(f('_stats.json'), st)
    self.red(MG.run(d, 'ember_sister'), 'depth')

  # seam / poles / relief: the height map itself
  def test_seam_step_at_date_line(self):   # a cliff along the date line, 4 x the steepest 1 % of the body's own steps
    def step(h): h = h.copy(); h[:, h.shape[1] // 2:] += 4 * np.percentile(np.abs(np.diff(h, axis=1)), 99); return h
    for b in ('small_moon', 'ember_sister'):
      with self.subTest(body=b): self.red(self.heights(b, step), 'seam')

  def test_seam_blind_spot_3km_cliff_small_moon(self):   # was a known gap (fixed 12 Dec: median step too): the p99 rule scales with the
    # body's steepest crater walls, so a 3 km cliff along the whole date line of the small moon still passes
    def step(h): h = h.copy(); h[:, h.shape[1] // 2:] += 3000.0; return h
    self.red(self.heights('small_moon', step), 'seam')

  def test_poles_spread(self):
    def spread(h): h = h.copy(); h[0] += np.random.default_rng(1).normal(0, 0.1 * (h.max() - h.min()), h.shape[1]); return h
    self.red(self.heights('small_moon', spread), 'poles')

  def test_relief_big_body_mountain(self):   # 25 km on a 3600 km world: past what gravity holds (1.2 % of radius)
    def peak(h):
      H, W_ = h.shape; r, c = np.unravel_index(np.argmax(h), h.shape); yy, xx = np.mgrid[0:H, 0:W_]
      return h + 25000.0 * np.exp(-((yy - r) ** 2 + ((xx - c + W_ // 2) % W_ - W_ // 2) ** 2) / (2 * 6.0 ** 2))
    self.red(self.heights('ember_sister', peak), 'relief')

  def test_relief_small_body(self): self.red(self.heights('small_moon', lambda h: h * 1.3), 'relief')
  def test_relief_rubble_pile(self): self.red(self.heights('asteroid_rubble', lambda h: h * 1.15), 'relief')

  # volcano / caps: the red sister planet
  def test_volcano_taller_than_gravity_allows(self):
    st = jload(os.path.join(CLEAN['root'], 'moons', 'ember_sister_stats.json')); v = [list(x) for x in st['volcanoes_km']]; v[0][0] = 30.0
    self.red(self.stats('ember_sister', volcanoes_km=v), 'volcano')

  def test_caps_missing(self): self.red(self.stats('ember_sister', cap_share=0.0), 'caps')
  def test_caps_snowball(self): self.red(self.stats('ember_sister', cap_share=0.2), 'caps')


class GiantGates(Gate):
  """space/giant_gates.py on giants.py's own maps"""

  def body(self, name):
    d = copy('giants'); f = lambda k: os.path.join(d, name + k)   # noqa: E731
    return d, f

  def albedo(self, name, fn):
    d, f = self.body(name); png_save(f('_albedo.png'), srgb(fn(lin(png_load(f('_albedo.png')))))); return GG.run(d, name)

  def test_clean_giants_pass(self):
    for b in GIANTS:
      with self.subTest(body=b): self.green(GG.run(os.path.join(CLEAN['root'], 'giants'), b))
    self.assertIn('roche', GG.run(os.path.join(CLEAN['root'], 'giants'), 'giant_ringed')['gates'])

  def test_bands_too_many(self):   # stripes far narrower than the Rhines scale allows
    def stripes(a):
      lat = (0.5 - (np.arange(a.shape[0]) + 0.5) / a.shape[0]) * 180
      zebra = 1 + 0.6 * np.sin(2 * np.pi * lat / 12.0)   # a zone every 12 deg: 10 between +-60 where the Rhines scale gives ~5
      return np.clip(a.mean() * zebra[:, None, None] + (a - a.mean(1, keepdims=True)) * 0.3, 0, 1)
    self.red(self.albedo('giant_warm', stripes), 'bands')

  def test_bands_spin_disagrees_with_map(self):   # the map no longer matches the spin it claims: a 16x slower spin wants a quarter of the jets
    # (the count used to be smoothed at the claimed spacing, so it followed the claim and passed)
    d, f = self.body('giant_warm'); st = jload(f('_stats.json')); st['rotation_h'] = st['rotation_h'] * 16; jsave(f('_stats.json'), st)
    self.red(GG.run(d, 'giant_warm'), 'bands')
    d, f = self.body('giant_ice'); st = jload(f('_stats.json')); st['rotation_h'] = st['rotation_h'] / 16; jsave(f('_stats.json'), st)
    self.red(GG.run(d, 'giant_ice'), 'bands')   # and the other way: a 16x faster spin wants four times the jets drawn

  def test_zonal_painted_stripes(self):   # pure stripes, no storms or eddies
    self.red(self.albedo('giant_warm', lambda a: np.repeat(a.mean(1, keepdims=True), a.shape[1], 1)), 'zonal')

  def test_zonal_noise_no_bands(self):
    def noise(a):
      rng = np.random.default_rng(3); n = ndimage.gaussian_filter(rng.normal(0, 1, a.shape[:2]), 6, mode='wrap')
      return np.clip(a.mean() * (1 + 1.5 * n / n.std())[..., None] * np.ones_like(a), 0, 1)
    self.red(self.albedo('giant_ringed', noise), 'zonal')

  def test_albedo_too_dark(self): self.red(self.albedo('giant_ice', lambda a: a * 0.5), 'albedo')
  def test_albedo_too_bright(self): self.red(self.albedo('giant_warm', lambda a: np.clip(a * 1.6, 0, 1)), 'albedo')

  def test_spin_too_fast(self):
    d, f = self.body('giant_warm'); st = jload(f('_stats.json')); st['rotation_h'] = 3.0; jsave(f('_stats.json'), st)
    self.red(GG.run(d, 'giant_warm'), 'spin')

  def test_spin_report_cannot_hide_it(self):   # a fast spin with a small reported flattening: q is worked out here
    d, f = self.body('giant_warm'); st = jload(f('_stats.json')); st.update(rotation_h=3.0, flattening=0.01, q=0.01); jsave(f('_stats.json'), st)
    self.red(GG.run(d, 'giant_warm'), 'spin')

  def rings(self, fn):
    d, f = self.body('giant_ringed'); r = jload(f('_rings.json')); fn(r); jsave(f('_rings.json'), r); return GG.run(d, 'giant_ringed')

  def test_roche_rings_outside_limit(self):
    def out(r): r['r'] = [x * 1.4 for x in r['r']]
    self.red(self.rings(out), 'roche')

  def test_roche_rings_in_the_clouds(self):
    def inn(r): r['r'] = [0.95] + r['r']; r['tau'] = [0.5] + r['tau']; r['bright'] = [1.0] + r['bright']   # ring matter below the cloud tops
    self.red(self.rings(inn), 'roche')

  def test_seam_step(self):
    def step(a): a = a.copy(); a[:, a.shape[1] // 2:] *= 1.5; return np.clip(a, 0, 1)
    self.red(self.albedo('giant_ice', step), 'seam')

  def test_poles_spread(self):
    def spread(a): a = a.copy(); a[0] = np.random.default_rng(2).uniform(0, 1, a[0].shape); return a
    self.red(self.albedo('giant_warm', spread), 'poles')


class StarGates(Gate):
  """space/star_gates.py on stars.py's own output (no gate read stars_stats.json before)"""

  def counts(self, **kw):
    d = copy('stars'); p = os.path.join(d, 'stars_stats.json'); st = jload(p)
    for k, v in kw.items():
      if k == 'plane': st['plane_share'] = v
      else: st['counts'][k.replace('m', '').replace('_', '.')] = v
    jsave(p, st); return SG.run(d)

  def clean(self): return jload(os.path.join(CLEAN['root'], 'stars', 'stars_stats.json'))['counts']

  def test_clean_sky_passes(self):
    self.green(SG.run(os.path.join(CLEAN['root'], 'stars')))
    for v in SG.VIEWS: self.assertTrue(os.path.exists(os.path.join(CLEAN['root'], 'stars', 'stars_%s.png' % v)), v)   # stars.py's save was in a comment

  def test_naked_eye_too_few(self): self.red(self.counts(m6_5=4000), 'naked_eye')
  def test_naked_eye_too_many(self): self.red(self.counts(m6_5=20000), 'naked_eye')
  def test_slope_too_shallow(self): self.red(self.counts(m2=self.clean()['2'] * 6), 'slope')
  def test_flatten_faint_counts_steepen(self):
    c = self.clean(); self.red(self.counts(m11=int(c['9'] * 10 ** (0.6 * 2))), 'flatten')
  def test_plane_faint_stars_uniform(self): self.red(self.counts(plane={'naked_eye': 0.2, 'faint': 0.175}), 'plane')

  def view(self, name, fn):
    d = copy('stars'); p = os.path.join(d, 'stars_%s.png' % name); fn(p); return SG.run(d)

  def test_views_missing(self): self.red(self.view('band', os.remove), 'views')
  def test_views_black(self): self.red(self.view('core', lambda p: png_save(p, np.zeros((100, 150, 3)))), 'views')
  def test_views_blown_out(self): self.red(self.view('field', lambda p: png_save(p, np.ones((100, 150, 3)))), 'views')


class CraftGuards(unittest.TestCase):
  """rocket.py's design guards (the craft's other checks are the shared invention gates)"""

  def design(self, name, **kw):
    D = jload(os.path.join(SPACE, 'designs', name + '.json')); D.update(kw); return D

  def test_clean_designs_build(self):
    for n in ('era6_suborbital_hop', 'era7_crew_launcher'):
      with self.subTest(design=n):
        _, st = rocket.design(self.design(n)); self.assertTrue(all(s['fits'] for s in st))

  def test_stage_cannot_reach_dv(self):
    with self.assertRaisesRegex(ValueError, 'cannot reach its dv'): rocket.design(self.design('era6_suborbital_hop', dv_split=[9000]))

  def test_engines_do_not_fit(self):   # used to set fits=False and build the craft anyway
    with self.assertRaisesRegex(ValueError, 'no engine cluster fits'): rocket.design(self.design('era7_crew_launcher', diameter_m=1.2))


def heredocs(path):
  """python bodies of every <<'PY' heredoc in a shell script"""
  lines = open(path).read().splitlines(); out = []; i = 0
  while i < len(lines):
    m = re.search(r"<<-?\s*'(PY)'", lines[i])
    if m and not lines[i].lstrip().startswith('#'):
      j = i + 1
      while j < len(lines) and lines[j] != m.group(1): j += 1
      out.append((i + 1, '\n'.join(lines[i + 1:j]))); i = j
    i += 1
  return out


class ScriptsParse(unittest.TestCase):
  """the shell stages' embedded python must parse (set -e stops the stage on a syntax error, before the photo bar)"""

  def test_space_heredocs_parse(self):
    for sh in sorted(glob.glob(os.path.join(SPACE, '*.sh'))):
      for ln, body in heredocs(sh):
        with self.subTest(script=os.path.basename(sh), line=ln): ast.parse(body)

  def test_planted_comment_swallows_brace(self):   # the run.sh fault: the closing '})' typed after a comment
    p = os.path.join(tempfile.mkdtemp(dir=CLEAN['root']), 'x.sh')
    open(p, 'w').write("python3 - <<'PY'\nit = []\nit.append({'id': 'a',\n  'r': [1, 2]   # note})\nprint(it)\nPY\n")
    (ln, body), = heredocs(p)
    with self.assertRaises(SyntaxError): ast.parse(body)



class CrossingCarFaults(unittest.TestCase):
  """craft_gates.py crossing car, on its built record (tests/data): iron, fit, bore, range, crew air, rollover"""
  def _g(self, edit=None):
    sys.path.insert(0, SPACE); import craft_gates as CG
    sp = os.path.join(SPACE, 'specs', 'eraB_crossing_car.json'); S = json.load(open(sp))
    A = json.load(open(os.path.join(SPACE, 'tests', 'data', 'eraB_crossing_car.assembly.json')))
    if edit: edit(S, A)
    return {k: v[0] for k, v in CG.crossing(S, A, sp).items()}
  def test_clean(self): self.assertTrue(all(self._g().values()))
  def test_steel_axle(self):
    def e(S, A): A['fasteners'][0]['material'] = 'steel'
    self.assertFalse(self._g(e)['no_iron'])
  def test_untold_fastener_is_iron(self):
    def e(S, A): A['fasteners'][0].pop('material')   # assembly.py makes an unnamed fastener iron
    self.assertFalse(self._g(e)['no_iron'])
  def test_too_tall(self):
    def e(S, A):
      for p in A['parts']:
        if p['id'] == 'cabin': p['bbox_rel'][1][2] += 0.4
    r = self._g(e); self.assertFalse(r['fits']); self.assertFalse(r['bore'])
  def test_low_pressure(self):
    def e(S, A): S['fit']['crossing']['design']['bottle_bar'] = 10
    self.assertFalse(self._g(e)['range'])
  def test_no_absorber(self):
    def e(S, A): A['parts'] = [p for p in A['parts'] if p['id'] != 'lioh']
    self.assertFalse(self._g(e)['crew_air'])
  def test_eddy_drag(self):
    def e(S, A):
      for p in A['parts']:
        if p['material'] == 'gfrp': p['material'] = 'alloy'; p['mass_kg'] *= 2700 / 1850   # solid aluminium saddles and posts
      S['fit']['crossing']['design']['push_N'] = 2000
    self.assertFalse(self._g(e)['eddy'])
  def test_solid_block_mass(self):
    """run(): a part massed as a solid block (the p52 lander) pushes built mass past 2x the design"""
    import tempfile; sys.path.insert(0, SPACE); import craft_gates as CG
    A = json.load(open(os.path.join(SPACE, 'tests', 'data', 'eraB_crossing_car.assembly.json'))); sp = os.path.join(SPACE, 'specs', 'eraB_crossing_car.json')
    self.assertEqual(CG.run(sp, os.path.join(SPACE, 'tests', 'data', 'eraB_crossing_car.assembly.json'))['gates']['mass']['verdict'], 'PASS')
    A['mass_kg'] *= 13
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f: json.dump(A, f)
    self.assertEqual(CG.run(sp, f.name)['gates']['mass']['verdict'], 'FAIL'); os.remove(f.name)
  def test_traction(self):
    def e(S, A): S['fit']['crossing']['design']['push_N'] = 20000
    self.assertFalse(self._g(e)['traction'])
  def test_top_heavy(self):
    def e(S, A):
      for p in A['parts']:
        if p['id'] == 'cabin': p['mass_kg'] *= 30; p['bbox_rel'][0][2] += 1.5; p['bbox_rel'][1][2] += 1.5
    self.assertFalse(self._g(e)['rollover'])


class SpecMaterials(unittest.TestCase):
  """every part and fastener material of every craft spec is defined (13 Dec: a trailing comment swallowed the station's
  'solar_cells' entry and its wings fell back to a default material)"""
  def test_all_defined(self):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    base = set(re.findall(r"'(\w+)': \(\('", open(os.path.join(here, '..', 'invent', 'assembly.py')).read()))
    for f in sorted(glob.glob(os.path.join(here, 'specs', '*.json'))):
      A = json.load(open(f))['fit']['assembly']; M = set(A['materials']) | base
      miss = {p['material'] for p in A['parts'] if p['material'] not in M} | {j['material'] for j in A['joints'] if j.get('material') and j['material'] not in M}
      self.assertFalse(miss, '%s: undefined materials %s' % (os.path.basename(f), sorted(miss)))

if __name__ == '__main__':
  unittest.main()


class CraftGateFaults(unittest.TestCase):
  """craft_gates.py on synthetic built records (no Blender): a lander on stilts, a narrow rover, a fat station module"""
  def _asm(self, half_span, cg_h, foot_parts=4):
    parts = [{'id': 'body', 'mass_kg': 1000.0, 'bbox_rel': [[half_span - 1, half_span - 1, cg_h - 0.5], [half_span + 1, half_span + 1, cg_h + 0.5]]}]
    for k in range(foot_parts):
      a = 2 * math.pi * k / foot_parts; x, y = half_span + half_span * math.cos(a), half_span + half_span * math.sin(a)
      parts.append({'id': 'pad%d' % k, 'mass_kg': 5.0, 'bbox_rel': [[x - 0.1, y - 0.1, 0.0], [x + 0.1, y + 0.1, 0.05]], 'samples_rel': [[x, y, 0.0]]})
    return {'parts': parts}

  def _run(self, typ, asm, extra=None):
    import tempfile
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import craft_gates as CG
    d = tempfile.mkdtemp(); sp = {'id': 't', 'fit': {'item_type': typ, 'assembly': {'parts': [], 'theory': {}}}}
    if extra: sp['fit'].update(extra)
    json.dump(sp, open(d + '/s.json', 'w')); json.dump(asm, open(d + '/a.json', 'w'))
    return CG.run(d + '/s.json', d + '/a.json')

  def test_lander_wide_footprint_passes(self):
    self.assertEqual(self._run('spacecraft_lander', self._asm(3.0, 2.0))['verdict'], 'PASS')

  def test_lander_on_stilts_fails_tip(self):   # same feet, centre of mass 6 m up: tips on a 27 deg slope
    self.assertEqual(self._run('spacecraft_lander', self._asm(3.0, 6.0))['gates']['tip']['verdict'], 'FAIL')

  def test_rover_narrow_track_fails_rollover(self):
    self.assertEqual(self._run('vehicle_rover', self._asm(0.4, 0.9))['gates']['rollover']['verdict'], 'FAIL')

  def test_station_module_wider_than_launcher_fails(self):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    S = json.load(open(os.path.join(here, 'specs', 'era8_orbital_station.json')))
    for p in S['fit']['assembly']['parts']:
      if p['id'].startswith('module') and p['shape'] == 'lathe': p['profile'] = [[x * 1.6, z] for x, z in p['profile']]
    import tempfile; d = tempfile.mkdtemp(); sp = os.path.join(here, 'specs', '_t_station.json')
    json.dump(S, open(sp, 'w')); json.dump({'parts': []}, open(d + '/a.json', 'w'))
    try:
      sys.path.insert(0, here); import craft_gates as CG
      self.assertEqual(CG.run(sp, d + '/a.json')['gates']['fits']['verdict'], 'FAIL')
      self.assertEqual(CG.run(os.path.join(here, 'specs', 'era8_orbital_station.json'), d + '/a.json')['gates']['fits']['verdict'], 'PASS')
    finally: os.remove(sp)

  # relay satellite: gates re-derive the link, power and heat from the BUILT parts, so a part shrunk after design fails
  def _sat(self, edit=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    S = json.load(open(os.path.join(here, 'specs', 'era7_relay_satellite.json')))
    if edit:
      for p in S['fit']['assembly']['parts']: edit(p)
    sp = os.path.join(here, 'specs', '_t_sat.json'); json.dump(S, open(sp, 'w'))
    try:
      sys.path.insert(0, here); import craft_gates as CG; return CG.run(sp, sp)['gates']
    finally: os.remove(sp)

  def test_satellite_clean_passes(self):
    self.assertTrue(all(v['verdict'] == 'PASS' for k, v in self._sat().items() if not k.startswith('_')))

  def test_satellite_small_wings_fail_power(self):
    def e(p):
      if p.get('material') == 'solar_cells': p['size'][1] *= 0.7
    self.assertEqual(self._sat(e)['power']['verdict'], 'FAIL')

  def test_satellite_small_radiators_fail_heat(self):   # e.g. a height cap on the panels
    def e(p):
      if p.get('material') == 'radiator_white': p['size'][2] *= 0.6
    self.assertEqual(self._sat(e)['heat']['verdict'], 'FAIL')

  def test_satellite_small_dish_fails_beam_and_power(self):   # half the dish: 4 x less gain, beam twice as wide
    def e(p):
      if p['id'] == 'dish': p['profile'] = [[x * 0.5, z] for x, z in p['profile']]
    g = self._sat(e); self.assertEqual(g['beam']['verdict'], 'FAIL'); self.assertEqual(g['power']['verdict'], 'FAIL')


class NebulaGateFaults(unittest.TestCase):
  """nebula_gates.py on planted stats: a glow far bigger than the cluster can ionise, inverted line layers, no dust"""
  def _st(self, **k):
    st = {'stromgren_pc': 10.0, 'bins_rs': [i * 0.1 for i in range(25)], 'tau_median': 3.0,
          'ha_profile': [1.0 if i < 9 else 0.02 for i in range(24)], 'o3_profile': [1.0 if i < 5 else 0.0 for i in range(24)],
          's2_profile': [0.0 if i < 7 else (1.0 if i < 11 else 0.0) for i in range(24)]}
    st.update(k); import tempfile; d = tempfile.mkdtemp(); json.dump(st, open(d + '/n_stats.json', 'w'))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import nebula_gates as NG
    return NG.run(d, 'n')['gates']

  def test_clean_passes(self): self.assertTrue(all(v['verdict'] == 'PASS' for v in self._st().values()))
  def test_glow_too_big(self): self.assertEqual(self._st(ha_profile=[1.0] * 24)['size']['verdict'], 'FAIL')
  def test_o3_outside(self): self.assertEqual(self._st(o3_profile=[0.0] * 12 + [1.0] * 12)['layers']['verdict'], 'FAIL')
  def test_no_dust(self): self.assertEqual(self._st(tau_median=0.1)['dust']['verdict'], 'FAIL')


class TransferShipFaults(unittest.TestCase):
  """craft_gates.py transfer ship: gates re-derive dv, shelter, power and heat from the built parts"""
  def _g(self, edit=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    S = json.load(open(os.path.join(here, 'specs', 'eraB_transfer_ship.json')))
    if edit:
      for p in S['fit']['assembly']['parts']: edit(p)
    d = os.path.join(here, 'specs', '_t_ship'); os.makedirs(d, exist_ok=True)
    sp = os.path.join(here, 'specs', 'eraB_transfer_ship_t.json'); json.dump(S, open(sp, 'w'))
    dp = os.path.join(here, 'designs', 'eraB_transfer_ship_t.json')
    import shutil; shutil.copy(os.path.join(here, 'designs', 'eraB_transfer_ship.json'), dp)
    S['id'] = 'eraB_transfer_ship_t'; json.dump(S, open(sp, 'w'))
    try:
      sys.path.insert(0, here); import craft_gates as CG; return CG.run(sp, sp)['gates']
    finally:
      os.remove(sp); os.remove(dp); shutil.rmtree(d, ignore_errors=True)

  def test_clean_passes(self): self.assertTrue(all(v['verdict'] == 'PASS' for k, v in self._g().items() if not k.startswith('_')))

  def test_short_fuel_tank_fails_dv(self):   # a tank cut 20 % short: the built shell holds too little
    def e(p):
      if p['id'] == 'fuel_tank': L = p['profile'][-1][1]; p['profile'] = [[r, z * 0.8] for r, z in p['profile']]
    self.assertEqual(self._g(e)['dv']['verdict'], 'FAIL')

  def test_thin_shelter_fails(self):
    def e(p):
      if p['id'] == 'shelter': p['wall'] = 0.08
    self.assertEqual(self._g(e)['shelter']['verdict'], 'FAIL')

  def test_wings_sized_for_home_sunlight_fail_power(self):   # sized at 1.0 instead of 1.46: (1/1.46)^2 = 47 % short
    def e(p):
      if p.get('material') == 'solar_cells': p['size'][1] *= 0.47
    self.assertEqual(self._g(e)['power']['verdict'], 'FAIL')


class CraftUprightFault(unittest.TestCase):
  def test_toppled_build_fails_upright(self):   # p46 space3: the rest settle laid the launcher down, stand still passed
    import tempfile; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import craft_gates as CG
    d = tempfile.mkdtemp(); sp = {'id': 't', 'fit': {'item_type': 'spacecraft_lander', 'assembly': {'parts': [], 'theory': {}}}}
    parts = [{'id': 'body', 'mass_kg': 100.0, 'bbox_rel': [[2, 2, 0.5], [4, 4, 1.5]]}] + [{'id': 'pad%d' % k, 'mass_kg': 5.0, 'bbox_rel': [[x - 0.1, y - 0.1, 0], [x + 0.1, y + 0.1, 0.05]]} for k, (x, y) in enumerate(((0, 0), (6, 0), (6, 6), (0, 6)))]
    json.dump(sp, open(d + '/s.json', 'w'))
    for turn, want in ((0.0, 'PASS'), (91.9, 'FAIL')):
      json.dump({'parts': parts, 'rest_turn_deg': turn}, open(d + '/a.json', 'w'))
      self.assertEqual(CG.run(d + '/s.json', d + '/a.json')['gates']['upright']['verdict'], want)


class CometGateFaults(unittest.TestCase):
  """comet_gates.py on planted stats: an oversized coma, an ion tail pointing off the solar wind, a straight dust tail"""
  def _g(self, **k):
    st = {'Rc_km': 6e4, 'coma_half_km': 7e4, 'aberration_deg': 4.8, 'ion_angle_deg': 4.9, 'dust_angle_deg': 28.0, 'dust_y_near': 4e6, 'dust_y_far': 1.7e7}
    st.update(k); import tempfile; d = tempfile.mkdtemp(); json.dump(st, open(d + '/c_stats.json', 'w'))
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import comet_gates as CG
    return CG.run(d, 'c')['gates']
  def test_clean(self): self.assertTrue(all(v['verdict'] == 'PASS' for v in self._g().values()))
  def test_coma_too_big(self): self.assertEqual(self._g(coma_half_km=3e5)['coma']['verdict'], 'FAIL')
  def test_ion_off_wind(self): self.assertEqual(self._g(ion_angle_deg=15.0)['ion']['verdict'], 'FAIL')
  def test_dust_straight(self): self.assertEqual(self._g(dust_y_far=3e6)['dust']['verdict'], 'FAIL')


class SystemGateFaults(unittest.TestCase):
  """Star system gates (system_gates.py) must fail on broken layouts, not only pass the clean one."""
  def _r(self, edit=None, bodies_edit=None):
    import copy, system as SY, system_gates as YG
    S = copy.deepcopy(SY.load('system.json')); B = copy.deepcopy(SY.load('bodies.json')['bodies'])
    if edit: edit(S)
    if bodies_edit: bodies_edit(B)
    return YG.run(SY.derive(S, B), S)
  def _p(self, S, pid): return next(p for p in S['planets'] if p['id'] == pid)
  def test_clean(self): self.assertTrue(all(v['ok'] for v in self._r().values()))
  def test_giants_crowded(self): self.assertFalse(self._r(lambda S: self._p(S, 'giant_ringed').update(a_au=7.0))['hill']['ok'])
  def test_giant_too_warm(self): self.assertFalse(self._r(lambda S: self._p(S, 'giant_warm').update(a_au=2.2))['giants_cold']['ok'])
  def test_moon_period_off(self): self.assertFalse(self._r(bodies_edit=lambda B: B['warm_giant_ice_moon'].update(period_days=3.4))['moons']['ok'])
  def test_moon_inside_roche(self): self.assertFalse(self._r(bodies_edit=lambda B: B['warm_giant_fire_moon'].update(orbit_km=90000, period_days=0.62))['moons']['ok'])
  def test_belt_without_gaps(self): self.assertFalse(self._r(lambda S: S['belt'].update(gap_half_width_au=0.0))['belt']['ok'])
  def test_belt_into_ember(self): self.assertFalse(self._r(lambda S: S['belt'].update(inner_au=1.5))['belt']['ok'])


class SounderFaults(unittest.TestCase):
  """craft_gates.py launch-rail sounding rocket: flight, stability, flutter, rail exit and case are re-flown from the
  BUILT parts (railcraft.measured), so a cut fin, a short rail or a thin case fails even if the theory page says fine"""
  def _g(self, edit=None):
    sys.path.insert(0, SPACE); import craft_gates as CG, railcraft as RC
    S = json.load(open(os.path.join(SPACE, 'specs', 'era7_rail_sounder.json'))); D = json.load(open(os.path.join(SPACE, 'designs', 'era7_rail_sounder.json')))
    if edit:
      for p in S['fit']['assembly']['parts']: edit(p)
    return self._direct(CG, S, D)
  def _direct(self, CG, S, D):
    import tempfile, shutil
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, 'specs')); os.makedirs(os.path.join(d, 'designs'))
    sp = os.path.join(d, 'specs', 'x.json'); json.dump(S, open(sp, 'w')); json.dump(D, open(os.path.join(d, 'designs', 'x.json'), 'w'))
    try: return {k: v[0] for k, v in CG.sounder(S, os.path.join(d, 'designs', 'x.json')).items()}
    finally: shutil.rmtree(d)
  def _fin(self, k, val):
    def e(p):
      if p['id'].startswith('fin'): p['size'][k] = val
    return e
  def test_clean(self): self.assertTrue(all(self._g().values()))
  def test_thin_fins_flutter(self): self.assertFalse(self._g(self._fin(1, 0.0015))['flutter'])
  def test_stub_fins_unstable(self): self.assertFalse(self._g(self._fin(0, 0.06))['stability'])
  def test_short_rail(self):
    def e(p):
      if p['id'] == 'rail': p['size'][2] = 3.0; p['c'][2] = 1.5
    self.assertFalse(self._g(e)['rail_exit'])
  def test_thin_case(self):
    def e(p):
      if p['id'] == 'case': p['wall'] = 0.0015
    self.assertFalse(self._g(e)['case'])
  def test_short_grain(self):
    def e(p):
      if p['id'] == 'grain': p['p1'][2] = p['p0'][2] + (p['p1'][2] - p['p0'][2]) * 0.7
    self.assertFalse(self._g(e)['apogee'])


class GroundMass(unittest.TestCase):
  """finish_specs: a craft on a launch mount or pad declares the mount's mass, so the fit check (whole build BOM) holds"""
  def test_launcher_counts_mount(self):
    S = json.load(open(os.path.join(SPACE, 'specs', 'era7_crew_launcher.json')))['fit']
    sl = [p for p in S['assembly']['parts'] if p['id'] == 'mount_slab'][0]; x, y, z = sl['size']
    self.assertGreater(S['mass_kg'], S['mass_craft_kg'] + x * y * z * 2400 * 0.99)
  def test_idempotent(self):
    sys.path.insert(0, SPACE); import finish_specs as FS, copy
    S = json.load(open(os.path.join(SPACE, 'specs', 'era7_rail_sounder.json'))); m = S['fit']['mass_kg']
    self.assertAlmostEqual(FS.finish(copy.deepcopy(S))['fit']['mass_kg'], m, places=1)


class CapsuleFaults(unittest.TestCase):
  """craft_gates.py return capsule: entry, shield, canopies and retros re-derived from the BUILT parts"""
  def _g(self, edit=None):
    sys.path.insert(0, SPACE); import craft_gates as CG
    S = json.load(open(os.path.join(SPACE, 'specs', 'era7_return_capsule.json'))); dp = os.path.join(SPACE, 'designs', 'era7_return_capsule.json')
    if edit:
      for p in S['fit']['assembly']['parts']: edit(p)
    return {k: v[0] for k, v in CG.capsule(S, dp).items()}
  def _set(self, pid, **kw):
    def e(p):
      if p['id'] == pid: p.update(kw)
    return e
  def test_clean(self): self.assertTrue(all(self._g().values()))
  def test_thin_shield(self): self.assertFalse(self._g(self._set('heatshield', wall=0.012))['shield'])
  def test_small_pack(self):
    def e(p):
      if p['id'] == 'chute_pack': p['r'] *= 0.6
    self.assertFalse(self._g(e)['chutes'])
  def test_short_retros(self):
    def e(p):
      if p['id'].startswith('retro'): p['p0'] = [p['p0'][0], p['p0'][1], p['p1'][2] - 0.05]
    self.assertFalse(self._g(e)['touchdown'])


class DoorGateFaults(unittest.TestCase):
  """craft_gates.py dimension door gate: the minds physics gate on its winding, car clearance, ramp, flywheel, house"""
  def _g(self, edit=None):
    sys.path.insert(0, SPACE); import craft_gates as CG
    S = json.load(open(os.path.join(SPACE, 'specs', 'eraB_door_gate.json')))
    if edit: edit(S)
    return {k: v[0] for k, v in CG.door(S, {'rest_turn_deg': 0.0}).items()}
  def test_clean(self): self.assertTrue(all(self._g().values()))
  def test_weak_supply(self):
    def e(S): S['fit']['door']['minds_design']['nets'][0]['supply']['volts'] *= 0.8   # 20 % less current: under 2 T
    self.assertFalse(self._g(e)['door_physics'])
  def test_slow_crossing(self):
    def e(S): S['fit']['door']['minds_design']['nets'][0]['crossing']['speed_m_s'] = 0.3   # held 13 s: copper cooks
    self.assertFalse(self._g(e)['door_physics'])
  def test_wide_car(self):
    def e(S): S['fit']['door']['car']['car_w_m'] = 2.6
    self.assertFalse(self._g(e)['clear'])
  def test_steep_ramp(self):
    def e(S):
      for p in S['fit']['assembly']['parts']:
        if p['id'].startswith('ramp'): p['pitch'] = math.copysign(16.0, p['pitch'])
    self.assertFalse(self._g(e)['ramp'])
  def test_overspun_flywheel(self):
    def e(S): S['fit']['door']['flywheel']['rim_m_s'] = 320.0
    self.assertFalse(self._g(e)['flywheel'])
  def test_iron_pull(self):
    """built record: the stainless band/pipes are held; an ordinary steel band or iron bolts near the faces are yanked"""
    sys.path.insert(0, SPACE); import craft_gates as CG
    S = json.load(open(os.path.join(SPACE, 'specs', 'eraB_door_gate.json'))); A = json.load(open(os.path.join(SPACE, 'tests', 'data', 'eraB_door_gate.assembly.json')))
    self.assertTrue(CG.door_iron(S, A)[0])
    for p in S['fit']['assembly']['parts']:
      if p['id'] == 'band': p['material'] = 'steel'
    self.assertFalse(CG.door_iron(S, A)[0])
  def test_small_house(self):
    def e(S):
      for p in S['fit']['assembly']['parts']:
        if p['id'] == 'switch_house': p['size'] = [3.0, 3.0, 3.2]
    self.assertFalse(self._g(e)['house'])


class SkyPlanetFaults(unittest.TestCase):
  """system_gates 'sky': the worlds' ephemeris must show real planet motion, not drawn paths"""
  def test_no_retrograde_fails(self):
    import copy, system as SY, system_gates as YG
    S = SY.load('system.json'); o = SY.derive(S); e = SY.ephemeris(o, years=12, step=2)
    self.assertTrue(YG.g_sky(o, S, e)[0])
    f = copy.deepcopy(e)
    for rows in f['rows'].values():
      for i, r in enumerate(rows): r[1] = (i * 0.5) % 360   # steady eastward drift: no loops
    self.assertFalse(YG.g_sky(o, S, f)[0])


class GalaxyGateFaults(unittest.TestCase):
  """galaxy_gates.py on the face-on stats of a small real build, then planted faults: wrong disk scale, arms wound
  off the bulge's pitch, H II off the arms, a blue core, an inclined disk with no near-side dust"""
  @classmethod
  def setUpClass(cls):
    sys.path.insert(0, SPACE); import galaxy as GX
    G = json.load(open(os.path.join(SPACE, 'galaxies.json')))['galaxies']['galaxy_tilted_spiral']
    g = GX.Galaxy(dict(G, hii=60), np.random.default_rng(G['seed'])); cls.st = GX.faceon_stats(g, n=160)
    cls.st.update({'inc_deg': 62, 'near_far_ratio': 0.9, 'core_red_blue': 1.5, 'arm_red_blue': 0.6, 'tau_V_median_disk': 1.2})

  def _g(self, **k):
    import galaxy_gates as GG2; st = dict(self.st); st.update(k); return GG2.check(st)

  def test_clean_passes(self): self.assertTrue(all(v[0] for v in self._g().values()), self._g())
  def test_disk_scale(self): self.assertFalse(self._g(Rd_kpc=self.st['Rd_kpc'] * 1.4)['disk'][0])
  def test_pitch_off_bulge(self): self.assertFalse(self._g(pitch_bt_deg=self.st['pitch_in_deg'] + 8)['pitch'][0])
  def test_hii_off_arms(self): self.assertFalse(self._g(hii_on_arms=0.5)['hii'][0])
  def test_blue_core(self): self.assertFalse(self._g(core_red_blue=0.6)['colour'][0])
  def test_no_near_dust(self): self.assertFalse(self._g(near_far_ratio=1.0)['dust'][0])
