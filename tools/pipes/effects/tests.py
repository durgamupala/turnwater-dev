# Tests for the effects pipeline. CPU only, no network, no model downloads, fixed seeds, writes only to a tempdir.
# Every gate gets inputs it must FAIL as well as ones it must pass. Scripts that run at import (atlas, judge,
# make_footprint, make_ripples, ...) are run as subprocesses on tiny synthetic inputs.
#   python3 tools/pipes/effects/tests.py              (prints PASS / FAIL / SKIP / KNOWN-BUG per case, exit 1 on any FAIL)
#   python3 -m pytest tools/pipes/effects/tests.py    (same cases; SKIP -> skipped, KNOWN-BUG -> xfail)
# Cases that need torch (vrender, fluid, bake_gas, make_particles, make_lightning, judge_looks) are SKIP when torch is
# missing. judge_looks also needs open_clip and its weights: it runs only with FX_TESTS_CLIP=1.
# A KNOWN-BUG case is a real bug in the pipeline that the test shows; it counts as neither pass nor fail. When the bug
# is fixed the case reports PASS.
import os, sys, io, json, math, glob, time, shutil, hashlib, tempfile, subprocess, types, atexit, re
sys.dont_write_bytecode = True                     # no __pycache__ next to the pipeline: the tests write only to their tempdir
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); PIPES = os.path.dirname(HERE); sys.path.insert(0, HERE)
SPEC = os.path.join(HERE, 'effects.json')
LUM = np.array([0.2126, 0.7152, 0.0722])

class Skip(Exception): pass
class KnownBug(Exception): pass

CASES = []
def case(name):
  def deco(fn): CASES.append((name, fn)); return fn
  return deco

# ---------------------------------------------------------------- tempdir, subprocess env (no network, no downloads)
_ROOT = []
def root():
  if not _ROOT:
    r = tempfile.mkdtemp(prefix='fx_tests_'); _ROOT.append(r); atexit.register(shutil.rmtree, r, True)
    os.makedirs(os.path.join(r, 'home', '.cache'), exist_ok=True)
    # open_clip blocker for subprocesses: judge.py would otherwise download CLIP weights when open_clip is installed.
    # It only forces the code's own "open_clip not installed" branch; nothing is faked as passing.
    os.makedirs(os.path.join(r, 'block'), exist_ok=True)
    open(os.path.join(r, 'block', 'open_clip.py'), 'w').write("raise ImportError('open_clip blocked by effects/tests.py (no model downloads)')\n")
  return _ROOT[0]
_N = [0]
def tmp(name):
  _N[0] += 1; d = os.path.join(root(), '%03d_%s' % (_N[0], name)); os.makedirs(d); return d
def env():
  # HOME in the tempdir: every ~/.cache the scripts use (tw_plates, tw_scans) lands there and is pre-filled by the tests
  return dict(os.environ, HOME=os.path.join(root(), 'home'), FX_REFCACHE=os.path.join(root(), 'refcache'),
              PYTHONPATH=os.path.join(root(), 'block'), PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg')
def run(script, *args, check=True, timeout=120):
  p = subprocess.run([sys.executable, os.path.join(HERE, script)] + [str(a) for a in args], capture_output=True, text=True, env=env(), timeout=timeout)
  if check and p.returncode != 0: raise AssertionError('%s failed (%d): %s' % (script, p.returncode, (p.stderr or p.stdout)[-600:]))
  return p

def has_torch():
  try: import torch; return True
  except ImportError: return False
def needs_torch():
  if not has_torch(): raise Skip('needs torch')

def spec_file(d, effects, **extra):
  p = os.path.join(d, 'spec.json'); json.dump(dict(effects=effects, **extra), open(p, 'w')); return p
def save_rgba(path, a): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(path)
def save_rgb(path, a): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').save(path)
def load_f(path): return np.asarray(Image.open(path), np.float32) / 255
def smooth_noise(shape, sigma, seed):
  from scipy.ndimage import gaussian_filter
  rng = np.random.default_rng(seed); n = gaussian_filter(rng.random(shape), sigma); return (n - n.min()) / (n.max() - n.min())
def disc(H, W, cy, cx, r, soft=1.5):
  yy, xx = np.mgrid[0:H, 0:W]; return np.clip((r - np.hypot(yy - cy, xx - cx)) / soft, 0, 1)

# ================================================================ measure.py
import measure

@case('measure.dominant_hz finds a 3 Hz flicker at 25 fps')
def _():
  t = np.arange(64) / 25; pk, cen = measure.dominant_hz(np.sin(2 * np.pi * 3 * t) + 0.01 * t, 25)
  assert abs(pk - 3) <= 0.4, pk
  assert 2 < cen < 4.5, cen

@case('measure.dominant_hz: a steady drift is not a flicker (negative)')
def _():
  pk, cen = measure.dominant_hz(0.5 + 0.02 * np.arange(64), 25)
  assert (pk, cen) == (0.0, 0.0), (pk, cen)

def fire_frames(n=48, H=64, W=80, hz=3.0, fps=25, ragged=False, seed=1):
  # an orange emissive blob on black whose size flickers at hz
  rng = np.random.default_rng(seed); yy, xx = np.mgrid[0:H, 0:W]; out = []
  for i in range(n):
    r = 12 + 5 * math.sin(2 * math.pi * hz * i / fps)
    rr = r * (1 + 0.35 * np.sin(7 * np.arctan2(yy - H / 2, xx - W / 2) + i)) if ragged else r
    m = np.hypot(yy - H / 2, xx - W / 2) < rr
    f = np.zeros((H, W, 3), np.float32); f[m] = [1.0, 0.62, 0.18]; f += rng.normal(0, 0.003, f.shape).astype(np.float32); out.append(np.clip(f, 0, 1))
  return np.stack(out)

@case('measure: fire blob gives its flicker rate, orange colour and mask area')
def _():
  A = fire_frames(); m = measure.measure(A, 25, 'fire')
  assert abs(m['flicker_hz'] - 3) <= 0.6, m['flicker_hz']
  assert m['rg'] > 1.4 and m['gb'] > 2.5, (m['rg'], m['gb'])          # orange: R > G > B
  true_area = np.mean([(a.max(-1) > 0.5).mean() for a in A])
  assert abs(m['area_mean'] - true_area) < 0.03, (m['area_mean'], true_area)
  assert m['n'] == len(A) and len(m['area_series']) == len(A)
  for kind, keys in measure.JUDGED.items():
    for k in keys: assert k in m, (kind, k)

@case('measure: a ragged flame scores rougher than a round one')
def _():
  r0 = measure.measure(fire_frames(), 25, 'fire')['rough']; r1 = measure.measure(fire_frames(ragged=True), 25, 'fire')['rough']
  assert r1 > 1.3 * r0, (r0, r1)

@case('measure: non-emissive kinds mask what moves; a still scene has no medium (negative)')
def _():
  H, W = 64, 80; bg = smooth_noise((H, W), 3, 2)[..., None].repeat(3, -1) * 0.3 + 0.3; frames = []
  for i in range(30):
    f = bg.copy(); f[20:40, 5 + i:25 + i] = 0.85; frames.append(f.astype(np.float32))
  mv = measure.measure(np.stack(frames), 25, 'smoke'); st = measure.measure(np.stack([bg.astype(np.float32)] * 30), 25, 'smoke')
  assert mv['area_mean'] > 0.005 and mv['change'] > 0.05, mv
  assert st['area_mean'] == 0 and st['change'] == 0, st

@case('measure: frame files give the same stats as the arrays they hold')
def _():
  d = tmp('measure_files'); A = fire_frames(n=24, H=60, W=320); paths = []
  for i, a in enumerate(A): p = os.path.join(d, '%03d.png' % i); save_rgb(p, a); paths.append(p)
  m1 = measure.measure(paths, 25, 'fire'); m0 = measure.measure(A, 25, 'fire')
  for k in ('area_mean', 'rg', 'gb', 'flicker_hz', 'frame_luma'): assert abs(m1[k] - m0[k]) <= 0.03 * max(1, abs(m0[k])), (k, m0[k], m1[k])

def clipstats(vals, key='change', kind='dust'):
  return [{k: (v if k == key else 1.0) for k in measure.JUDGED[kind]} for v in vals]

@case('measure.judge: inside the real spread passes, outside fails (negative)')
def _():
  clips = clipstats([0.10, 0.12, 0.15, 0.20]); ours = {'change': 0.14, 'area_cv': 1.0}
  ok, out = measure.judge(ours, clips, 'dust'); assert ok and out['change']['pass'], out
  ok, out = measure.judge(dict(ours, change=0.40), clips, 'dust'); assert not ok and not out['change']['pass'], out
  # WIDEN = 0.25 of the range: 0.20 + 0.025 still inside, 0.23 outside
  assert measure.judge(dict(ours, change=0.224), clips, 'dust')[0] and not measure.judge(dict(ours, change=0.23), clips, 'dust')[0]

@case('measure.judge: z rule only with 5+ clips, too few clips is a note not a pass')
def _():
  ours = {'change': -4.0, 'area_cv': 1.0}
  assert not measure.judge(ours, clipstats([0, 0, 0, 10]), 'dust')[0]          # 4 clips: range rule only -> FAIL
  ok, out = measure.judge(ours, clipstats([0, 0, 0, 0, 0, 10]), 'dust')         # 6 clips: |z| 1.5 <= 2 -> PASS
  assert ok and out['change']['z'] is not None and abs(out['change']['z']) <= 2, out
  ok, out = measure.judge(ours, clipstats([0.1]), 'dust'); assert out['change'].get('note') == 'too few clips' and 'pass' not in out['change'], out
  assert measure.judge({}, [], 'decal') == (True, {})                           # kinds with no judged stats

# ---------------------------------------------------------------- smoke flicker: old stat vs flicker_robust
# synth_smoke makes a rising plume with a known truth: steady (no flicker) or puffing at a set rate, with camera noise in
# 8-bit levels, frames resampled from another frame rate the way ffmpeg does, or a lamp flickering the whole scene.
import synth_smoke
_SM = {}
def smoke(seed=1, **kw):
  key = (seed, tuple(sorted(kw.items())))
  if key not in _SM: _SM[key] = measure.measure(synth_smoke.smoke_frames(seed=seed, **kw), 25, 'smoke')
  return _SM[key]

@case('measure: flicker_centroid_hz on smoke follows camera noise, frame-rate conversion and a lamp, not the puffing (shows the fault)')
def _():
  for s in (1, 4):
    clean, noisy = smoke(s, thick=0.2)['flicker_centroid_hz'], smoke(s, thick=0.2, noise=8)['flicker_centroid_hz']
    assert noisy > clean + 1.5, ('camera noise on faint steady smoke moves the old stat', s, clean, noisy)
    assert smoke(s, src_fps=30, noise=2.5)['flicker_centroid_hz'] > 6.5, ('30 fps clip at 25: a 5 Hz frame-drop beat', s)
    base, lamp = smoke(s, noise=2.5)['flicker_centroid_hz'], smoke(s, light_hz=5, light_depth=0.02, noise=2.5)['flicker_centroid_hz']
    assert lamp > base + 1.5, ('a 2% lamp flicker on the whole scene moves the old stat', s, base, lamp)
    m = smoke(s, flicker_hz=3, depth=0.35)                                     # a clean 3 Hz puff
    assert abs(m['flicker_hz'] - 6) <= 0.5 and m['flicker_centroid_hz'] > 4.4, ('|frame difference| peaks twice per puff', s, m['flicker_hz'])

@case('measure.flicker_robust: steady smoke reads 0 through camera noise, 24/30/60 fps conversion and a 5 Hz lamp (negative)')
def _():
  for s in (1, 4):
    for kw in ({}, dict(noise=8), dict(thick=0.2, noise=8), dict(src_fps=24, noise=2.5), dict(src_fps=30, noise=2.5),
               dict(src_fps=60, noise=2.5), dict(light_hz=5, light_depth=0.02, noise=2.5)):
      m = smoke(s, **kw)
      assert m['medium_tiles'] > 50, (s, kw, m['medium_tiles'])          # the plume is found ...
      assert m['flicker_robust_hz'] == 0 and m['flicker_depth'] == 0, (s, kw, m['flicker_robust_hz'], m['flicker_prominence'], m['flicker_hcoh'])   # ... and has no line

@case('measure.flicker_robust: puffing smoke gives its rate within 0.1 Hz, faint and noisy, at 30 fps, under a lamp')
def _():
  for s in (1, 4):
    for hz, kw in ((1.5, dict(noise=2.5)), (1.5, dict(thick=0.2, noise=8)), (3, dict(thick=0.2, noise=8)), (6, dict(noise=2.5)),
                   (2, dict(src_fps=30, noise=2.5)), (2, dict(light_hz=5, light_depth=0.02, noise=2.5))):
      m = smoke(s, flicker_hz=hz, depth=0.35, **kw)
      assert abs(m['flicker_robust_hz'] - hz) <= 0.1, (s, hz, kw, m['flicker_robust_hz'], m['flicker_prominence'], m['flicker_hcoh'])
      assert m['flicker_depth'] > 0.003, (s, hz, kw, m['flicker_depth'])

@case('measure.flicker_robust: camera noise on a still scene is no medium and no flicker; noise and repeated frames are reported (negative)')
def _():
  rng = np.random.default_rng(3); H, W = 180, 320
  bg = (smooth_noise((H, W), 6, 4) * 0.4 + 0.3)[..., None].repeat(3, -1)
  for lv in (2, 6):
    A = np.stack([np.round(np.clip(bg + rng.normal(0, lv / 255, bg.shape), 0, 1) * 255) / 255 for _ in range(100)]).astype(np.float32)
    r = measure.flicker_robust(measure.luma(A), 25)
    assert r['medium_tiles'] == 0 and r['flicker_robust_hz'] == 0, (lv, r)
    assert 0.6 * lv < r['noise_levels'] < 1.25 * lv, (lv, r['noise_levels'])       # luma of grey RGB noise ~ 0.8 x per channel
  assert smoke(1, src_fps=24, noise=2.5)['repeat_frames'] == 4 and smoke(1, noise=2.5)['repeat_frames'] == 0

@case('measure.flicker_robust: the halves\' cross-spectrum is what removes noise; their plain power lets noise in (planted fault)')
def _():
  # Plant the fault: give both halves the same pixels, so camera noise is common to them and passes as the medium.
  A = synth_smoke.smoke_frames(seed=1, thick=0.2, noise=8); L = measure.luma(A)
  good = measure.flicker_robust(L, 25)
  orig = measure._tiles
  def same_halves(L, tile):
    a, b, ny, nx = orig(L, tile); return a, a.copy(), ny, nx
  measure._tiles = same_halves
  try: bad = measure.flicker_robust(L, 25)
  finally: measure._tiles = orig
  assert good['flicker_robust_hz'] == 0, good
  assert bad['medium_tiles'] > good['medium_tiles'] + 20, (good['medium_tiles'], bad['medium_tiles'])

# ================================================================ timelook.py
import timelook as tl
def tex(H, W, seed=5, color=True):
  n = np.stack([smooth_noise((H, W), 2.5, seed + k) for k in range(3)], -1) if color else smooth_noise((H, W), 2.5, seed)[..., None].repeat(3, -1)
  return n.astype(np.float32)
INNER = (slice(20, -20), slice(20, -20))

@case('timelook.align: a known camera pan is recovered exactly')
def _():
  tl._AL.clear(); big = tex(300, 360); F = [big[60:188, 60:220], big[72:200, 52:212]]      # moved 12 px down, 8 px left
  a = tl.align(F, 1, 0); (z, dy, dx), = tl._AL.values()
  assert abs(z - 1) < 1e-3 and abs(dy - 12) < 0.05 and abs(dx + 8) < 0.05, (z, dy, dx)
  assert np.abs(F[1] - F[0])[INNER].mean() > 0.05 and np.abs(a - F[0])[INNER].mean() < 1e-4

@case('timelook.align: a 4% zoom is found and mostly removed')
def _():
  from scipy.ndimage import zoom
  tl._AL.clear(); c = tex(200, 240)
  def zc(z):
    Z = zoom(c, (z, z, 1), order=1); y0 = (Z.shape[0] - 128) // 2; x0 = (Z.shape[1] - 160) // 2; return Z[y0:y0 + 128, x0:x0 + 160].astype(np.float32)
  F = [zc(1.0), zc(1.04)]; a = tl.align(F, 1, 0); (z, dy, dx), = tl._AL.values()
  assert abs(z - 1 / 1.04) < 0.003, z                                         # scipy zoom scales 200->208 and 240->250 rows/cols
  assert np.abs(a - F[0])[INNER].mean() < 0.25 * np.abs(F[1] - F[0])[INNER].mean()

# 96 x 256 frames: align picks the zoom from the phase-correlation peak, and on a 128 px wide frame a 24 px pan already
# tipped it to zoom 0.98; real footage pans far less than 10% of the width between the frames a look uses
def pan_frames(n=16, step=4, color=False):
  big = tex(200, 400 + n * step, 9, color); return [big[30:126, 20 + i * step:20 + i * step + 256] for i in range(n)]
def mover_frames(n=16):
  bg = tex(96, 256, 11, color=False); out = []
  for i in range(n):
    f = bg.copy() * 0.6; f[36:60, 8 + 5 * i:32 + 5 * i] = 1.0; out.append(f)
  return out
def chroma(a): return (a.max(-1) - a.min(-1))[INNER].mean()

@case('timelook.rewind: camera pan alone stays neutral, a moving thing splits into colours (negative)')
def _():
  tl._AL.clear(); P = json.load(open(SPEC))['looks'].get('rewind', {})
  pan = pan_frames(); o = tl.rewind(pan, 10, P)
  assert chroma(o) < 0.005, chroma(o)                                          # camera motion removed by align
  mv = mover_frames(); o2 = tl.rewind(mv, 10, P)
  assert chroma(o2) > 0.03 and chroma(o2) > 10 * chroma(o), (chroma(o), chroma(o2))

@case('timelook.echo: a still scene is unchanged, a moving light leaves ghosts')
def _():
  tl._AL.clear(); P = {**json.load(open(SPEC))['looks'].get('echo', {}), 'dir': 1}
  still = [tex(96, 128, 3)] * 30; o = tl.echo(still, 5, P)
  assert np.abs(o - still[5]).max() < 1e-3, np.abs(o - still[5]).max()
  mv = mover_frames(30); o2 = tl.echo(mv, 2, P)                                # ghosts from frames 8, 14, 20, 26
  ghost = (slice(36, 60), slice(8 + 5 * 8 + 4, 32 + 5 * 8 - 4))
  assert o2[ghost].mean() > mv[2][ghost].mean() + 0.1, (o2[ghost].mean(), mv[2][ghost].mean())

@case('timelook.freeze: every looks.freeze value in effects.json changes the look (params are read)')
def _():
  tl._AL.clear(); L = json.load(open(SPEC))['looks']; P = L['freeze']; F = pan_frames(12, 4, True); t = 6
  base = tl.freeze(F, t, P)
  assert np.array_equal(base, tl.freeze(F, t, P)), 'not deterministic'
  for k, v in P.items():
    o = tl.freeze(F, t, {**P, k: v * 0.5 + 0.05}); assert np.abs(o - base).mean() > 1e-4, 'looks.freeze.%s has no effect' % k

@case('timelook.freeze: the flash falls off with distance (lower frame lit more than upper)')
def _():
  tl._AL.clear(); F = [np.full((96, 128, 3), 0.4, np.float32)] * 9
  def ratio(o): o = tl.lin(o); return o[-10:].mean() / o[:10].mean()           # in linear light: flash x (0.55 + 0.9 y^2)
  r0 = ratio(tl.freeze(F, 4, {'flash': 0.0, 'stars': 0})); r1 = ratio(tl.freeze(F, 4, {'flash': 0.6, 'stars': 0}))
  assert abs(r0 - 1) < 0.05 and r1 > 1.5, (r0, r1)

@case('timelook: judge_looks reads every looks gate and look named in effects.json')
def _():
  L = json.load(open(SPEC))['looks']; src = open(os.path.join(HERE, 'judge_looks.py')).read()
  for k in L.get('gates', {}): assert "G.get('%s'" % k in src, 'gate %s not read by judge_looks.py' % k
  for k in L:
    if k != 'gates': assert "L.get('%s'" % k in src, 'look %s not read by judge_looks.py' % k

@case('timelook.kelvin_rgb: candle light is red, sky light is blue, max channel is 1')
def _():
  c, s = tl.kelvin_rgb(1900), tl.kelvin_rgb(12000)
  assert c[0] > c[1] > c[2] and s[2] > s[0], (c, s)
  assert abs(c.max() - 1) < 1e-9 and abs(s.max() - 1) < 1e-9

@case('timelook.unmaking: the front eats the object as prog runs 0 -> 1, stages reveal the older one')
def _():
  H, W = 64, 128; al = np.zeros((H, W), np.float32); al[24:40, 8:120] = 1; rgb = np.full((H, W, 3), 0.5, np.float32)
  cov = [float((tl.unmaking(rgb, al, p, {})[1] > 0.5).sum() / al.sum()) for p in (0.0, 0.5, 1.0)]
  assert cov[0] > 0.9 and cov[0] > cov[1] > cov[2] and cov[2] < 0.15, cov
  red = np.zeros((H, W, 3), np.float32); red[..., 0] = 0.8; blue = np.zeros((H, W, 3), np.float32); blue[..., 2] = 0.8
  o0, _ = tl.unmaking_stages([(red, al), (blue, al)], 0.0, {}); o1, _ = tl.unmaking_stages([(red, al), (blue, al)], 0.999, {})
  m = al > 0.5; assert o0[m][:, 0].mean() > o0[m][:, 2].mean() and o1[m][:, 2].mean() > o1[m][:, 0].mean()

@case('timelook.unmaking: a wide standing thing (table: top + two legs) is unmade top-down, nothing left hangs; dust lands on its ground line')
def _():
  H, W = 96, 160; al = np.zeros((H, W), np.float32); al[20:28, 10:150] = 1; al[28:90, 14:22] = 1; al[28:90, 138:146] = 1   # long axis is horizontal
  rgb = np.full((H, W, 3), 0.5, np.float32)
  for p in (0.3, 0.6, 0.85):
    o, a = tl.unmaking(rgb, al, p, {}); left = (a > 0.5) & (al > 0.5) & (np.abs(o - 0.5).max(-1) < 0.03)   # material only: the filament is brighter, grains darker
    lab, n = __import__('scipy.ndimage', fromlist=['label']).label(left)
    for i in range(1, n + 1):
      rows = np.nonzero((lab == i).any(1))[0]
      assert rows.max() >= 86, (p, 'a piece hangs in the air', rows.min(), rows.max())
    assert (a[91:] > 0.05).sum() == 0, (p, 'dust fell through the ground line')

@case('timelook.freeze_bolt: shock radius follows the line-blast law (r ~ t^1/2, ~0.6 m at 1 ms), the shell stays above ground')
def _():
  r1, r4 = tl.shock_radius_m(1e-3), tl.shock_radius_m(4e-3)
  assert 0.4 < r1 < 0.9 and abs(r4 / r1 - 2.0) < 1e-6, (r1, r4)
  H, W = 120, 100; ch = np.zeros((H, W), np.float32); ch[10:100, 48:52] = 1; img = np.full((H, W, 3), 0.3, np.float32); img[:, ::7] = 0.6   # vertical stripes behind
  o, r = tl.freeze_bolt(img, ch, 0.05, 1.0, {'ground_row': 100, 'px_m': 0.05})
  assert abs(r * 0.05 - r1) < 1e-6
  diff = np.abs(o - img).max(-1); ring = diff[40:60, 50 + int(r) - 2:50 + int(r) + 3].max(); far = diff[40:60, 2:8].max()
  assert ring > 0.03 and ring > 3 * far, (ring, far)          # the shell is visible where it should be and nowhere else
  assert diff[101:, :35].max() < 1e-3, 'shock drawn under the ground'

@case('backplate.resize_premult: premultiplied cards keep RGB <= A after resizing (Pillow RGBA resize blew faint edges up)')
def _():
  rng = np.random.default_rng(1); a = np.zeros((64, 64, 4), np.float32); al = np.clip(rng.random((64, 64)) * 0.08, 0, 1); a[..., 3] = al; a[..., :3] = al[..., None] * 0.9
  for size in ((160, 160), (24, 24)):
    o = backplate.resize_premult(a, size); assert (o[..., :3].max(-1) <= o[..., 3] + 2 / 255).all(), size
  bad = np.asarray(Image.fromarray((a * 255).astype(np.uint8), 'RGBA').resize((160, 160), Image.LANCZOS), np.float32) / 255
  assert (bad[..., :3].max(-1) > bad[..., 3] + 0.05).any(), 'the planted fault (RGBA resize) should break this, else the test proves nothing'

@case('backplate.camera_solve: the hearth camera puts the card bottom and top on the rows the composite uses')
def _():
  C = {'fov': 70, 'pitch': -8, 'height': 0.62, 'bottom': 0.92, 'W': 640, 'H': 640}; Hm = 1.8
  D, h, pd = backplate.camera_solve(C, Hm); f = 0.5 * 640 / math.tan(math.radians(35))
  def row(z):   # pinhole: point at distance D ahead, height z, camera at height h pitched down pd
    y, zz = D, z - h; yc = y * math.cos(pd) - zz * math.sin(pd); zc = y * math.sin(pd) + zz * math.cos(pd)
    return 320 - f * zc / yc
  assert abs(row(0) - 0.92 * 640) < 0.5 and abs(row(Hm) - 0.30 * 640) < 0.5, (row(0), row(Hm))
  assert 1.2 < h < 1.9, h                       # a standing person's eye, not a drone
  bad = backplate.camera_solve({**C, 'pitch': 8}, Hm)   # planted fault: pitch sign flipped -> a different eye
  assert abs(bad[1] - h) > 0.3, 'pitch sign does not matter? then this test proves nothing'

@case('backplate.visible_share: a speck of an effect in a wide view fails, a framed one passes (CLIP must judge the effect, not the plate)')
def _():
  d = tempfile.mkdtemp(); S = {'height': 0.6, 'bottom': 0.9, 'W': 640, 'H': 640}
  def flip(r, glow=0.0):
    a = np.zeros((100, 100, 4), np.float32); a[..., :3] = glow; yy, xx = np.mgrid[0:100, 0:100]; m = (yy - 70) ** 2 + (xx - 50) ** 2 < r * r
    a[m] = 1.0; f = os.path.join(d, 'r%d_%g.png' % (r, glow)); Image.fromarray((a * 255).astype(np.uint8)).save(f); return f
  small = backplate.visible_share([flip(4)], S); big = backplate.visible_share([flip(30), flip(30)], S)
  assert backplate.visible_share([flip(30)] + [flip(0)] * 9, S) < big / 5, 'one big frame then nothing must not count as framed'
  assert small < 0.02 <= big, (small, big)
  assert backplate.visible_share([flip(0, 0.02)], S) == 0, 'faint card noise is not an effect'
  assert backplate.visible_share([flip(4)], {**S, 'height': 1.0, 'bottom': 1.0}) > small, 'a bigger card in the view must count more'

@case('backplate.visible_extent: a spark shower spread over the view passes, the same sparks bunched in a corner fail')
def _():
  d = tempfile.mkdtemp(); S = {'height': 0.6, 'bottom': 0.9, 'W': 640, 'H': 640}; rng = np.random.default_rng(2)
  def flip(name, spread):
    a = np.zeros((100, 100, 4), np.float32); ys = rng.integers(50 - spread, 50 + spread, 40); xs = rng.integers(50 - spread, 50 + spread, 40)
    a[ys, xs] = 1.0; f = os.path.join(d, name + '.png'); Image.fromarray((a * 255).astype(np.uint8)).save(f); return f
  wide = backplate.visible_extent([flip('w1', 40), flip('w2', 40)], S); tight = backplate.visible_extent([flip('t1', 4)], S)
  assert tight < 0.05 <= wide, (tight, wide)
  assert backplate.visible_share([flip('w3', 40)], S) < 0.02, 'sparse points: coverage alone would fail a real shower (why extent exists)'

@case('timelook.align cache follows the frames, not the list object')
def _():
  # _AL is keyed by id(F): a list refilled in place (or a new list that reuses a freed id) gets the old shift back
  tl._AL.clear(); big = tex(300, 360); F = [big[60:188, 60:220], big[72:200, 52:212]]; tl.align(F, 1, 0)
  F[1] = big[60:188, 76:236]                                                   # now moved 16 px right, not 12 down 8 left
  a = tl.align(F, 1, 0); err = float(np.abs(a - F[0])[INNER].mean())
  if err > 0.01: raise KnownBug('timelook.py:45 caches align() by (id(F), s, t); after F[1] changes, align returns the stale (12, -8) shift (error %.3f). '
                                'judge_looks.py keeps every frame list alive and unchanged, so its results are not affected today.' % err)

# ---------------------------------------------------------------- timelook under a ZOOMING camera (duet/timelook-align-zoom)
# A dry-stone wall (laid courses of rounded stones in six weathered tints, lichen blooms, dark soil joints) filmed by a
# camera that zooms and drifts, and one thrown ember crossing it on a ballistic arc. Everything is rendered from the
# wall's own coordinates, so the true camera warp between any two frames is known exactly.
_WALL = {}
def stone_wall(H=420, W=640, seed=7):
  if seed in _WALL: return _WALL[seed]
  from scipy.ndimage import gaussian_filter
  rng = np.random.default_rng(seed); pts = []; y = 0.0
  while y < H + 40:
    h = rng.uniform(26, 44); x = rng.uniform(-30, 0)
    while x < W + 40: w = rng.uniform(38, 80); pts.append((y + h / 2 + rng.normal(0, 3), x + w / 2)); x += w
    y += h
  yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.full((H, W), 1e9, np.float32); d2 = d.copy(); lab = np.zeros((H, W), int)
  for i, (py, px) in enumerate(pts):                                   # stones = Voronoi cells, wider than tall
    e = ((yy - py) / 0.75) ** 2 + (xx - px) ** 2; m = e < d
    d2 = np.where(m, d, np.minimum(d2, e)); lab = np.where(m, i, lab); d = np.where(m, e, d)
  edge = np.sqrt(d2) - np.sqrt(d); n = len(pts)                        # ~distance to the nearest joint
  tints = np.array([[.62, .56, .47], [.55, .55, .52], [.66, .60, .50], [.48, .47, .44], [.58, .52, .42], [.52, .56, .46]])
  base = tints[rng.integers(0, len(tints), n)][lab] * rng.uniform(0.8, 1.15, n)[lab][..., None]
  grain = sum(a * (lambda g: g / g.std())(gaussian_filter(rng.standard_normal((H, W)), s)) for s, a in ((0.8, .03), (2.5, .04), (7, .05)))
  img = base * (0.35 + 0.65 * np.clip(edge / 9, 0, 1) ** 0.6)[..., None] + grain[..., None]   # stones round off into the joints
  lichen = gaussian_filter(rng.standard_normal((H, W)), 4) > 1.6
  img = np.where(lichen[..., None], img * 0.6 + np.array([.62, .66, .52]) * 0.4, img)
  joint = np.clip(1 - edge / 2.5, 0, 1)[..., None]; img = img * (1 - joint) + np.array([.12, .10, .08]) * joint
  _WALL[seed] = np.clip(img, 0, 1).astype(np.float32); return _WALL[seed]
def timber(H, W):
  if 'timber' not in _WALL:                                            # a hand-cart's planked side: long grain, dark seams
    from scipy.ndimage import gaussian_filter
    g = gaussian_filter(np.random.default_rng(11).standard_normal((H, W)), (9, 0.8)); g = g / g.std()
    seam = (np.arange(H) % 34 < 2)[:, None, None]
    _WALL['timber'] = np.clip((0.30 + 0.05 * g)[..., None] * np.array([1.25, 0.95, 0.7]) * np.where(seam, 0.35, 1.0), 0, 1).astype(np.float32)
  return _WALL['timber']

class ZoomClip:
  # camera i: zoom z0 -> z1 (geometric) about a centre drifting by pan (wall px); ember radius r (wall px);
  # cart = width of a timber cart side sliding right 3 wall px a frame, as a fraction of the frame (None = no cart)
  def __init__(self, n=16, H=120, W=208, z0=1.0, z1=1.2, pan=(4.0, 10.0), r=4.0, cart=None):
    self.n, self.H, self.W, self.z0, self.z1, self.pan, self.r, self.cart = n, H, W, z0, z1, pan, r, cart
    self.wall = stone_wall(); self.WH, self.WW = self.wall.shape[:2]
  def cam(self, i):
    u = i / (self.n - 1); return self.z0 * (self.z1 / self.z0) ** u, self.WH / 2 + self.pan[0] * u, self.WW / 2 + self.pan[1] * u
  def ember(self, i):                                                  # wall position: thrown up and to the right, falling
    u = i / (self.n - 1); return self.WH / 2 + 18 - 60 * u + 70 * u * u, self.WW / 2 - 70 + 120 * u
  def on_screen(self, t, wy, wx):
    z, cy, cx = self.cam(t); return self.H / 2 + (wy - cy) * z, self.W / 2 + (wx - cx) * z
  def cart_x(self, i): x0 = self.WW / 2 - self.W / 2 / self.z0 - 20 + 3.0 * i; return x0, x0 + 20 + self.cart * self.W / self.z0
  def frame(self, i, ember_at=None):
    from scipy.ndimage import map_coordinates
    z, cy, cx = self.cam(i); yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32); wy = cy + (yy - self.H / 2) / z; wx = cx + (xx - self.W / 2) / z
    f = np.stack([map_coordinates(self.wall[..., c], [wy, wx], order=3, mode='reflect') for c in range(3)], -1)
    if self.cart:
      x0, x1 = self.cart_x(i); m = (wx > x0) & (wx < x1); tb = timber(self.WH, self.WW)
      tw = np.stack([map_coordinates(tb[..., c], [wy, wx - 3.0 * i], order=1, mode='reflect') for c in range(3)], -1); f = np.where(m[..., None], tw, f)
    oy, ox = self.ember(i if ember_at is None else ember_at); dd = np.hypot(wy - oy, wx - ox)
    core = np.clip(self.r - dd + 0.5, 0, 1)[..., None]; glow = np.exp(-(dd / (self.r * 2.2)) ** 2)[..., None] * 0.55
    f = f + glow * np.array([1.0, 0.55, 0.2]); f = f * (1 - core) + core * np.array([1.0, 0.86, 0.6])   # white-hot core, orange glow
    return np.clip(f, 0, 1).astype(np.float32)
  def frames(self): return [self.frame(i) for i in range(self.n)]
  def warp(self, s, t):
    # the exact (z, dy, dx) in timelook._shift_zoom terms that lays frame s onto frame t's camera
    zs, ys, xs = self.cam(s); zt, yt, xt = self.cam(t); return zt / zs, -zt * (yt - ys), -zt * (xt - xs)
def corner_err(p, q, H, W):
  # largest disagreement (px) between two warps over the frame corners: what a misregistration does at the edges
  def at(w, y, x): z, dy, dx = w; return H / 2 + (y - H / 2) * z + dy, W / 2 + (x - W / 2) * z + dx
  return max(float(np.hypot(*np.subtract(at(p, y, x), at(q, y, x)))) for y in (0, H) for x in (0, W))

def rewind_split(c, F, t, P, align=None):
  # Rewind at frame t, measured against Rewind of a clip that holds frame t still (same trail, pull, tone): what is
  # left is the split. bg = the wall away from every ember position and the cart; ghosts = where the ember WAS at
  # t-gap (green) and t-2*gap (blue), on frame t's camera; now = where it IS (red, the other two channels lose it).
  real = tl.align
  try:
    if align: tl.align = align
    tl._AL.clear(); out = tl.rewind(F, t, P)
  finally: tl.align = real
  tl._AL.clear(); ref = tl.rewind([F[t]] * len(F), t, P); D = out - ref; H, W = D.shape[:2]
  d = int(P.get('gap', 3)); back = max(int(P.get('trail', 8)), 2 * d); z = c.cam(t)[0]; yy, xx = np.mgrid[0:H, 0:W]
  pos = {k: c.on_screen(t, *c.ember(t - k)) for k in range(back + 1)}
  bg = np.ones((H, W), bool)
  for y, x in pos.values(): bg &= np.hypot(yy - y, xx - x) > 3 * 2.2 * c.r * z
  if c.cart:
    for k in range(back + 1):
      x0, x1 = c.cart_x(t - k); sx0 = c.on_screen(t, 0, x0)[1]; sx1 = c.on_screen(t, 0, x1)[1]; bg &= (xx < sx0 - 3) | (xx > sx1 + 3)
  cover = tl._shift_zoom(np.ones((H, W), np.float32), *c.warp(t - back, t), cval=0.0) > 0.999
  bg &= cover; bg[:3] = bg[-3:] = False; bg[:, :3] = bg[:, -3:] = False
  Dm = np.abs(D).max(-1)[bg]
  def spot(k, ch):                                                     # ghost strength and where its light sits
    y, x = pos[k]; R = c.r * z; m = np.hypot(yy - y, xx - x) <= R; w3 = np.hypot(yy - y, xx - x) <= 1.5 * R
    sep = D[..., ch] - D[..., 0] if ch else -(D[..., 1] + D[..., 2]) / 2
    wgt = np.clip(sep, 0, None) * w3; s = wgt.sum() + 1e-9
    return float(sep[m].mean()), float(np.hypot((wgt * yy).sum() / s - y, (wgt * xx).sum() / s - x))
  (g, og), (b, ob), (now, on) = spot(d, 1), spot(2 * d, 2), spot(0, 0)
  return dict(bg_mean=float(Dm.mean()), bg_p99=float(np.percentile(Dm, 99)), bg_px=int(bg.sum()), ghost_g=g, ghost_b=b, now_red=now,
              ghost_off=max(og, ob, on))
SPLIT = dict(bg_mean=0.012, bg_p99=0.08, ghost=0.08, ghost_off=2.0)
def rewind_ok(m):
  bad = []
  if m['bg_mean'] > SPLIT['bg_mean'] or m['bg_p99'] > SPLIT['bg_p99']: bad.append('wall splits')
  if min(m['ghost_g'], m['ghost_b'], m['now_red']) < SPLIT['ghost']: bad.append('ember does not split')
  if m['ghost_off'] > SPLIT['ghost_off']: bad.append('ghosts in the wrong place')
  return bad
def _round1_align(F, s, t):
  # the round-1 estimator, verbatim: phase correlation at 4x down on a 2% zoom grid (0.94..1.06), shift in 4 px steps
  if s == t: return F[s]
  k = 4; a = tl.luma(F[t])[::k, ::k]; b0 = tl.luma(F[s])[::k, ::k]; best = (-1, 1.0, 0, 0)
  for z in (0.94, 0.96, 0.98, 1.0, 1.02, 1.04, 1.06):
    p, dy, dx = tl._pc(a, tl._shift_zoom(b0, z, 0, 0))
    if p > best[0]: best = (p, z, dy * k, dx * k)
  return tl._shift_zoom(F[s], *best[1:])
ZOOMS = {'zoom in': {}, 'zoom in, pan': dict(z1=1.3, pan=(-6.0, 16.0)), 'zoom out, pan': dict(z1=0.85, pan=(6.0, -12.0))}

@case('timelook.align: a zooming, drifting camera with a thrown ember is recovered to 0.05 px at the corners')
def _():
  for nm, kw in ZOOMS.items():
    c = ZoomClip(**kw); F = c.frames()
    for k in (1, 3, 6, 8):                                             # every frame Rewind pulls in at t = 10
      e = corner_err(tl.align_params(tl.luma(F[10]), tl.luma(F[10 - k])), c.warp(10 - k, 10), c.H, c.W)
      assert e < 0.05, (nm, k, e)

@case('timelook.rewind: under a zooming, drifting camera only the thrown ember splits into colours')
def _():
  P = json.load(open(SPEC))['looks'].get('rewind', {})
  for nm, kw in ZOOMS.items():
    c = ZoomClip(**kw); F = c.frames()
    for t in (10, 14):
      m = rewind_split(c, F, t, P); assert not rewind_ok(m), (nm, t, rewind_ok(m), m)

@case('timelook.rewind: a hand-cart crossing ~45% of the frame does not drag the camera')
def _():
  P = json.load(open(SPEC))['looks'].get('rewind', {}); c = ZoomClip(cart=0.3); F = c.frames()
  for t in (10, 14):
    m = rewind_split(c, F, t, P); assert not rewind_ok(m), (t, rewind_ok(m), m)

@case('timelook.rewind under zoom: planted faults each fail, for the right reason (negative)')
def _():
  P = json.load(open(SPEC))['looks'].get('rewind', {}); c = ZoomClip(); F = c.frames(); W_ = c.warp
  def follows_ember(F_, s, t):                                         # dense flow that also carries the ember to now
    y, x = c.on_screen(t, *c.ember(t)); yy, xx = np.mgrid[0:c.H, 0:c.W]
    m = (np.hypot(yy - y, xx - x) < 3 * 2.2 * c.r * c.cam(t)[0])[..., None]; return np.where(m, F_[t], tl._shift_zoom(F_[s], *W_(s, t)))
  faults = {'round-1 align (2% zoom grid, 4 px steps)': (_round1_align, 'wall splits'),
            'align ignores zoom (shift only)': (lambda F_, s, t: tl._shift_zoom(F_[s], 1.0, *W_(s, t)[1:]), 'wall splits'),
            'align over-corrects zoom (z^1.5)': (lambda F_, s, t: tl._shift_zoom(F_[s], W_(s, t)[0] ** 1.5, *W_(s, t)[1:]), 'wall splits'),
            'camera off by 1 px': (lambda F_, s, t: tl._shift_zoom(F_[s], W_(s, t)[0], W_(s, t)[1] + 0.7, W_(s, t)[2] + 0.7), 'wall splits'),
            'align follows the ember too (dense flow)': (follows_ember, 'ember does not split')}
  for nm, (al, why) in faults.items():
    for t in (10, 14):
      bad = rewind_ok(rewind_split(c, F, t, P, al)); assert why in bad, (nm, t, bad)
  m = rewind_split(c, F, 10, P, lambda F_, s, t: tl._shift_zoom(F_[s], *W_(s, t))); assert not rewind_ok(m), ('true camera must pass', m)
  # a cart covering ~75% of the frame IS the majority: pixels alone can't tell it from the camera (the engine uses camera
  # matrices). The check must see the wall split; with the true camera the same clip passes, so the check is fair.
  c2 = ZoomClip(cart=0.6); F2 = c2.frames(); bad = rewind_ok(rewind_split(c2, F2, 10, P)); assert 'wall splits' in bad, bad
  assert not rewind_ok(rewind_split(c2, F2, 10, P, lambda F_, s, t: tl._shift_zoom(F_[s], *c2.warp(s, t))))

# ---------------------------------------------------------------- measure.transition (fire -> smoke of a burst)
def burst(n=40, peak=9, tau=2.5, cut_at=None, rg_jump_at=None, T_peak=1350.0, T_cool=70.0):
  # a fireball: light grows to a peak, then falls by exp(-1/tau) per frame while the soot cools T_cool K per frame and
  # its glow reddens (R/G up). Planted faults: cut_at = the light switches off in one frame; rg_jump_at = the colour
  # jumps 0.6 in one frame. Clean values are those of the explosion_small CPU bake (nx 48): fade ~6 frames, R/G step 0.15
  f = np.arange(n, dtype=float)
  L = np.where(f <= peak, 0.3 + 0.7 * f / peak, np.exp(-(f - peak) / tau)) * 0.044
  T = np.where(f <= peak, T_peak, T_peak - T_cool * (f - peak)); rg = 1.08 + np.clip(f - peak, 0, None) * 0.12
  if cut_at is not None: L[cut_at:] = 0.0
  if rg_jump_at is not None: rg[rg_jump_at:] += 0.6
  rg = np.where(L >= 0.02 * L.max(), rg, np.nan)
  return L, rg, T

@case('measure.transition: a fireball that burns out over several frames and goes dark near 800-1000 K passes')
def _():
  t = measure.transition(*burst(), 25)
  assert t['pass'] and t['peak_frame'] == 9 and t['fade_frames'] >= 3 and t['max_drop'] <= 0.5, t
  assert 700 <= t['glow_out_K'] <= 1100, t

@case('measure.transition: planted faults (switch-off, colour jump, dark while hot, glow from cold soot) each fail their check (negative)')
def _():
  faults = {'drop': burst(cut_at=11),                          # light switched off one frame into the burn-out: a pop
            'colour': burst(rg_jump_at=11),                    # glow colour jumps (white straight to deep red)
            'glow_out': burst(T_cool=10.0),                    # light gone while the soot is still ~1300 K
            'glow_out ': burst(T_peak=900.0, T_cool=40.0)}     # visible glow from soot well under the Draper point
  for name, (L, rg, T) in faults.items():
    t = measure.transition(L, rg, T, 25)
    assert not t['pass'] and not t['checks'][name.strip()], (name, t)
  fast = measure.transition(*burst(tau=0.5), 25)               # burn-out in one or two frames: drop and fade both fail
  assert not fast['checks']['drop'] and not fast['checks']['fade'], fast

# ================================================================ atlas.py
def atlas_case(name, frames, meta, *args):
  d = tmp(name); os.makedirs(os.path.join(d, 'flip'))
  for i, f in enumerate(frames): save_rgba(os.path.join(d, 'flip', '%04d.png' % i), f)
  json.dump({'id': 'tfx', 'kind': 'fire', 'fps': 25, **meta}, open(os.path.join(d, 'fx_meta.json'), 'w'))
  p = run('atlas.py', d, *args)
  return json.load(open(os.path.join(d, 'atlas_gates.json'))), json.load(open(os.path.join(d, 'game', 'tfx.fx.json'))), d, p
def blob(H, W, cy, cx, r, rgb=(1.0, 0.5, 0.1), texture=None):
  a = disc(H, W, cy, cx, r); c = np.array(rgb, np.float32) * (1 if texture is None else texture[..., None])
  return np.dstack([c * a[..., None], a]).astype(np.float32)
def good_frames(n=20, H=64, W=64):
  return [blob(H, W, 32, 32, 8 + 0.4 * i, texture=0.6 + 0.4 * smooth_noise((H, W), 2, i)) for i in range(n)]

@case('atlas: packs frames row by row into an 8-column grid, writes fx.json with grid, size and fps')
def _():
  fr = good_frames(); G, fx, d, _ = atlas_case('atlas_pack', fr, {'loop': False, 'size_m': [2.0, 2.0]})
  im = np.asarray(Image.open(os.path.join(d, 'game', 'tfx_atlas.png'))); W, H = fx['cell_px']
  assert (fx['cols'], fx['rows'], fx['frames'], fx['fps']) == (8, 3, 20, 25), fx
  assert im.shape[:2] == (3 * H, 8 * W) and os.path.exists(os.path.join(d, 'game', 'tfx_atlas.webp'))
  src = [int((np.clip(f[..., 3], 0, 1) * 255 + 0.5).astype(np.uint8).astype(int).sum()) for f in fr]
  for i in range(24):
    r, c = divmod(i, 8); cell = int(im[r * H:(r + 1) * H, c * W:(c + 1) * W, 3].astype(int).sum())
    assert cell == (src[i] if i < 20 else 0), (i, cell)
  assert W < 64 and H < 64, 'auto-crop did nothing'
  assert abs(fx['size_m'][0] / W - 2.0 / 64) < 1e-3, fx['size_m']             # metres per pixel kept through the crop
  assert fx['premultiplied'] and fx['pivot'] == 'bottom_centre' and not fx['loop']

@case('atlas gates: a clean, lively, centred effect passes every gate')
def _():
  G, _, _, p = atlas_case('atlas_good', good_frames(), {'loop': False})
  assert G['pass'], G
  assert 'PASS' in p.stdout

@case('atlas gate edge_leak: an effect cut by the cell side fails (negative)')
def _():
  fr = [blob(64, 64, 32, 4, 10 + 0.3 * i, texture=0.6 + 0.4 * smooth_noise((64, 64), 2, i)) for i in range(20)]
  G, _, _, _ = atlas_case('atlas_edge', fr, {'loop': False})
  assert not G['edge_leak']['pass'] and not G['pass'], G['edge_leak']

@case('atlas gate edge_leak: the bottom edge may touch only for ground_cut effects')
def _():
  fr = [blob(64, 64, 60, 32, 10 + 0.3 * i, texture=0.6 + 0.4 * smooth_noise((64, 64), 2, i)) for i in range(20)]
  G0, _, _, _ = atlas_case('atlas_ground0', fr, {'loop': False}); G1, _, _, _ = atlas_case('atlas_ground1', fr, {'loop': False, 'ground_cut': True})
  assert not G0['edge_leak']['pass'] and G1['edge_leak']['pass'], (G0['edge_leak'], G1['edge_leak'])

def dot_frames(n=24, H=96, W=96):
  return [blob(H, W, 48, 14 + 3 * i, 4, texture=0.7 + 0.3 * smooth_noise((H, W), 2, i)) for i in range(n)]

@case('atlas gate fill: a small thing roaming a big cell fails for fire, passes for sparks (sparse)')
def _():
  G0, _, _, _ = atlas_case('atlas_fill_fire', dot_frames(), {'loop': False})
  assert not G0['fill']['pass'] and G0['fill']['value'] < 0.12, G0['fill']
  G1, _, _, _ = atlas_case('atlas_fill_sparks', dot_frames(), {'loop': False, 'kind': 'sparks'})
  assert G1['fill']['pass'], G1['fill']

@case('atlas gate fill: the reported minimum is the one the gate used')
def _():
  G, _, _, _ = atlas_case('atlas_fill_min', dot_frames(), {'loop': False, 'fill_min': 0.03})
  assert G['fill']['pass'] and G['fill']['value'] < 0.12, G['fill']
  if G['fill']['min'] != 0.03:
    raise KnownBug('atlas.py:69 judges fill against fx_meta fill_min (%.2f here; campfire uses 0.08 via bake_gas) but always writes "min": 0.12 into '
                   'atlas_gates.json, so the gate file and the judge.py "game:" issue text show the wrong threshold (fill %.3f passed)' % (0.03, G['fill']['value']))

@case('atlas gate alive: frozen frames fail; slow media get the lower 0.02 floor')
def _():
  G, _, _, _ = atlas_case('atlas_frozen', [good_frames()[5]] * 20, {'loop': False})
  assert not G['alive']['pass'] and G['alive']['value'] == 0, G['alive']
  base = blob(64, 64, 32, 32, 20, rgb=(0.8, 0.8, 0.8))
  fr = [np.dstack([base[..., :3] * (1 + 0.035 * (-1) ** i), base[..., 3:]]) for i in range(20)]      # 3.5% shimmer per frame
  Gs, _, _, _ = atlas_case('atlas_alive_smoke', fr, {'loop': False, 'kind': 'smoke'}); Gf, _, _, _ = atlas_case('atlas_alive_fire', fr, {'loop': False, 'kind': 'fire'})
  assert 0.02 <= Gs['alive']['value'] < 0.05, Gs['alive']
  assert Gs['alive']['pass'] and not Gf['alive']['pass'], (Gs['alive'], Gf['alive'])

@case('atlas loop: the crossfade hides a drift; an exact-loop claim with a jump fails loop_seam (negative)')
def _():
  fr = [blob(64, 64, 32, 18 + 0.6 * i, 9) for i in range(48)]                  # drifts 28 px, never comes back
  G, fx, _, _ = atlas_case('atlas_loop', fr, {})                               # loop defaults to True: 48 > 3 x 12 frames
  assert fx['loop'] and fx['loop_how'] == 'crossfade' and fx['frames'] == 36 and G['loop_seam']['pass'], (fx['frames'], G['loop_seam'])
  G2, fx2, _, _ = atlas_case('atlas_loop_exact', fr, {'loop': False, 'loop_exact': True})
  # frames that loop as made are not crossfaded, but the engine must still cycle them (fx.json loop true, how 'exact')
  assert fx2['loop'] and fx2['loop_how'] == 'exact' and fx2['frames'] == 48 and not G2['loop_seam']['pass'], (fx2, G2['loop_seam'])
  G3, fx3, _, _ = atlas_case('atlas_loop_short', fr[:30], {})                  # too short to crossfade: plays once
  assert not fx3['loop'] and fx3['loop_how'] is None and fx3['frames'] == 30 and G3['loop_seam']['pass'] and not G3['loop_seam']['judged']

@case("atlas loop: a clean image seam still fails when the maker's own loop measurement failed (negative)")
def _():
  fr = [blob(64, 64, 32, 32 + 6 * math.sin(2 * math.pi * i / 24), 9) for i in range(24)]   # exactly periodic picture
  G, fx, _, _ = atlas_case('atlas_lc_ok', fr, {'loop': False, 'loop_exact': True, 'loop_check': {'pass': True}})
  assert G['loop_seam']['pass'] and G['loop_seam']['maker_check'] is True and fx['loop'] and fx['loop_how'] == 'exact', G['loop_seam']
  # e.g. a particle popping out mid-loop: the last -> first step looks fine, the maker saw the pop
  G2, fx2, _, _ = atlas_case('atlas_lc_bad', fr, {'loop': False, 'loop_exact': False, 'loop_check': {'pass': False}})
  assert G2['loop_seam']['judged'] and not G2['loop_seam']['pass'] and G2['loop_seam']['value'] <= 1.2 and fx2['loop'], G2['loop_seam']

@case('atlas gate budget: an atlas past --max pixels fails (negative)')
def _():
  G, _, _, _ = atlas_case('atlas_budget', good_frames(), {'loop': False}, '--max', 64)
  assert not G['budget']['pass'] and max(G['budget']['px']) > 64, G['budget']
  G, fx, _, _ = atlas_case('atlas_cols', good_frames(), {'loop': False}, '--cols', 5)
  assert (fx['cols'], fx['rows']) == (5, 4) and G['budget']['pass']

def sheet(phase_fn, n=16, H=64, W=64):
  xx = np.arange(W)[None, :].repeat(H, 0); out = []
  for i in range(n):
    a = phase_fn(xx, i).astype(np.float32); out.append(np.dstack([np.repeat(a[..., None], 3, -1) * 0.8, a]))
  return out

@case('atlas tile_x: a sheet that wraps passes, one with a hard seam fails (negative)')
def _():
  wrap = sheet(lambda x, i: 0.5 + 0.4 * np.sin(2 * np.pi * x / 64 + 0.4 * i))
  G, fx, _, _ = atlas_case('atlas_tile_ok', wrap, {'loop': False, 'tile_x': True, 'kind': 'rain'})
  assert G['edge_leak']['pass'] and fx['tile_x'] and fx['cell_px'] == [64, 64], (G['edge_leak'], fx['cell_px'])   # sheets are never cropped
  ramp = sheet(lambda x, i: np.clip(x / 63 + 0.02 * math.sin(i), 0, 1))
  G2, _, _, _ = atlas_case('atlas_tile_seam', ramp, {'loop': False, 'tile_x': True, 'kind': 'rain'})
  assert not G2['edge_leak']['pass'], G2['edge_leak']

# ================================================================ judge.py (gate logic with fake measurements)
def judge_case(name, n_clips=4, shift=None, gates=None, world=None, physics=None, transition=None, judge=None):
  d = tmp(name); fd = os.path.join(d, 'fx'); rd = os.path.join(d, 'real'); os.makedirs(os.path.join(fd, 'shot')); os.makedirs(os.path.join(rd, 'tfire'))
  paths = []
  for i, a in enumerate(fire_frames(n=32, H=48, W=64)): p = os.path.join(fd, 'shot', '%04d.png' % i); save_rgb(p, a); paths.append(p)
  meta = {'id': 'tfire', 'kind': 'fire', 'fps': 25}
  if world: meta['world'] = world
  if physics: meta['physics'] = physics
  if transition: meta['transition'] = transition
  json.dump(meta, open(os.path.join(fd, 'fx_meta.json'), 'w'))
  if gates: json.dump(gates, open(os.path.join(fd, 'atlas_gates.json'), 'w'))
  ours = measure.measure(paths, 25, 'fire'); clips = []
  for c in range(n_clips):
    st = {k: v for k, v in ours.items() if not isinstance(v, list)}
    for k in measure.JUDGED['fire']:
      st[k] = ours[k] * (0.9 + 0.07 * c) + 1e-3 * c
      if shift and k in shift: st[k] = ours[k] + shift[k] * (1 + 0.1 * c)
    clips.append({'tag': 'c%02d' % c, 'title': 'File:Test fire %d.webm' % c, 'page': 'https://example.invalid/%d' % c, **st})
  json.dump({'id': 'tfire', 'clips': clips}, open(os.path.join(rd, 'tfire', 'footage.json'), 'w'))
  sp = spec_file(d, [{'id': 'tfire', 'kind': 'fire', 'judge': judge or {}}])
  p = run('judge.py', sp, 'tfire', fd, rd)
  V = json.load(open(os.path.join(fd, 'verdict.json'))); assert os.path.exists(os.path.join(fd, 'sheet.jpg'))
  return V, p

@case('judge: stats inside the real spread raise no stat issue (CLIP not run on CPU is reported, not passed)')
def _():
  V, p = judge_case('judge_inside')
  stat_issues = [i for i in V['issues'] if 'outside real' in i]
  assert not stat_issues, V['issues']
  assert all(v['pass'] for v in V['stats'].values()), V['stats']
  assert set(V['stats']) == set(measure.JUDGED['fire'])
  assert 'CLIP check not run' in V['issues'] and V['verdict'] == 'FIX'          # never PASS without the CLIP bar
  assert V['real_self_pass'] is not None and 'VERDICT tfire FIX' in p.stdout

@case('judge: stats outside the real spread fail with the stat named (negative)')
def _():
  V, _ = judge_case('judge_outside', shift={'rg': 5.0, 'area_cv': 3.0})
  txt = ' '.join(V['issues'])
  assert 'rg ' in txt and 'area_cv ' in txt and 'outside real' in txt, V['issues']
  assert not V['stats']['rg']['pass'] and V['verdict'] == 'FIX'

@case('judge: fewer than 3 real clips is an issue (bar not trustworthy)')
def _():
  V, _ = judge_case('judge_two_clips', n_clips=2)
  assert any('only 2 real clips' in i for i in V['issues']), V['issues']
  assert V['real_self_pass'] is None

FAKE_PR = """
import os, numpy as np
from PIL import Image
D = 16; rng = np.random.default_rng(0)
v = np.zeros(D); v[0] = 1.0; w = np.zeros(D); w[1] = 1.0
def _n(x): return x / np.linalg.norm(x, axis=-1, keepdims=True)
def commons(q, n): return [('OIL fake %d' % i, 'fake://%d' % i) for i in range(12)]
def fetch(u): return Image.new('RGB', (8, 8), (int(u.split('//')[1]) * 9, 50, 50))
def emb(ims):
  out = []
  for im in ims:
    if im.size == (8, 8): out.append(v + rng.normal(0, 0.15, D))                      # real photos: a cloud around v
    else: out.append(v + rng.normal(0, 0.05, D) if os.environ.get('FAKE_MODE') == 'near' else w + rng.normal(0, 0.05, D))
  return _n(np.array(out))
def dedupe(P): return list(range(len(P)))
def on_topic(P, q, neg=()): return list(range(len(P)))
def relevance(P, s, titles): return list(range(len(P))), []
def temb(ts): return _n(np.array([v + 0.01 * w] + [w + 0.1 * i * v for i in range(1, len(ts))]))
"""
def photo_bar_case(name, mode):
  d = tmp(name + '_pr'); open(os.path.join(d, 'photo_ref.py'), 'w').write(FAKE_PR)
  old = {k: os.environ.get(k) for k in ('FX_PHOTO_REF_DIR', 'FAKE_MODE')}
  os.environ['FX_PHOTO_REF_DIR'] = d; os.environ['FAKE_MODE'] = mode
  try: return judge_case(name, n_clips=0, judge={'photo_query': 'oil:Campfire', 'subject': 'a campfire'})[0]
  finally:
    for k, v_ in old.items():
      if v_ is None: os.environ.pop(k, None)
      else: os.environ[k] = v_

@case('judge photo bar: with no footage, stills that sit in the real-photo cloud pass the CLIP part; far ones fail (negative)')
def _():
  V = photo_bar_case('judge_photo_near', 'near')
  assert V.get('bar', '').startswith('photos') and V['clip'].get('bar') == 'photos', V.get('clip')
  assert not any('CLIP' in i or 'not a photo' in i or 'bar not trustworthy' in i for i in V['issues']), V['issues']
  F = photo_bar_case('judge_photo_far', 'far')
  txt = ' '.join(F['issues']); assert 'real photos' in txt and 'not a photo' in txt and F['verdict'] == 'FIX', F['issues']

@case('judge: failed atlas gates, the ground rule and fire physics each become issues (negative)')
def _():
  V, _ = judge_case('judge_gates', gates={'edge_leak': {'value': 0.2, 'max': 0.03, 'pass': False}, 'fill': {'value': 0.5, 'min': 0.12, 'pass': True}, 'pass': False},
                    world={'solids': {'min_z_m': -0.05, 'pass': False}},
                    physics={'Q_kW': 30, 'flame_h_m': 1.9, 'heskestad_m': 0.6, 'h_ratio': 3.2, 'puff_hz': 0.4, 'puff_law_hz': 1.9, 'pass': False})
  txt = ' | '.join(V['issues'])
  assert 'game: edge_leak' in txt and 'game: fill' not in txt, txt
  assert 'world rule solids broken' in txt and 'fire physics off' in txt, txt
  V2, _ = judge_case('judge_gates_ok', gates={'edge_leak': {'value': 0.0, 'max': 0.03, 'pass': True}, 'pass': True},
                     world={'solids': {'min_z_m': 0.0, 'pass': True}}, physics={'Q_kW': 30, 'flame_h_m': 0.7, 'heskestad_m': 0.6, 'h_ratio': 1.2, 'puff_hz': 1.8, 'puff_law_hz': 1.9, 'pass': True})
  txt2 = ' | '.join(V2['issues'])
  assert 'game:' not in txt2 and 'world rule' not in txt2 and 'physics' not in txt2, txt2

@case('judge: a failed fire-to-smoke transition becomes an issue naming the failed check (negative)')
def _():
  bad = measure.transition(*burst(cut_at=11), 25); ok = measure.transition(*burst(), 25)
  V, _ = judge_case('judge_transition_bad', transition=bad); txt = ' | '.join(V['issues'])
  assert 'fire-to-smoke off: drop' in txt and V['transition']['checks']['drop'] is False, txt
  V2, _ = judge_case('judge_transition_ok', transition=ok)
  assert not any('fire-to-smoke' in i for i in V2['issues']) and V2['transition']['pass'], V2['issues']

# ================================================================ backplate.py (no network: a synthetic plate in a temp cache)
import backplate
def equirect_cache(d, hid, w=512, h=256):
  # R = longitude (u), G = latitude (v), B = 0.5: every plate pixel says where in the panorama it came from
  u = np.linspace(0, 1, w)[None, :].repeat(h, 0); v = np.linspace(0, 1, h)[:, None].repeat(w, 1)
  os.makedirs(d, exist_ok=True); Image.fromarray((np.dstack([u, v, np.full_like(u, 0.5)]) * 255 + 0.5).astype(np.uint8)).save(os.path.join(d, hid + '.jpg'), format='PNG')

@case('backplate.plate: yaw, pitch and fov land where the camera points')
def _():
  d = tmp('plates'); equirect_cache(d, 'testpano'); backplate.CACHE = d
  def centre(**k): P = backplate.plate('testpano', W=65, H=65, **k); return P[32, 32]
  c = centre(); assert abs(c[0] - 0.5) < 0.01 and abs(c[1] - 0.5) < 0.01, c
  c = centre(yaw=90); assert abs(c[0] - 0.75) < 0.01, c                        # looking 90 deg round
  c = centre(pitch=30); assert abs(c[1] - (0.5 - 30 / 180)) < 0.01, c           # looking up: higher in the panorama
  P = backplate.plate('testpano', fov=90, W=65, H=65)
  assert abs(P[32, 0, 0] - (0.5 - 45 / 360)) < 0.01 and abs(P[32, -1, 0] - (0.5 + 45 / 360)) < 0.01, (P[32, 0], P[32, -1])
  assert P[0, 32, 1] < 0.5 < P[-1, 32, 1]                                        # top of the view is sky

@case('backplate.composite: clear card leaves the plate, opaque card sits on its bottom line, sheets tile the width')
def _():
  P = np.full((100, 120, 3), 0.3, np.float32); P[:50] = 0.6
  clear = np.zeros((40, 20, 4), np.float32)
  assert np.allclose(backplate.composite(clear, P, {}), P)
  card = np.zeros((40, 20, 4), np.float32); card[..., 0] = 1.0; card[..., 3] = 1.0
  o = backplate.composite(card, P, {'height': 0.5, 'bottom': 0.8, 'albedo': 0.0})
  red = (o[..., 0] > 0.95) & (o[..., 1] < 0.4)
  ys, xs = np.nonzero(red); assert ys.max() == 79 and ys.min() == 30 and abs((xs.min() + xs.max()) / 2 - 59.5) <= 1, (ys.min(), ys.max(), xs.min(), xs.max())
  sh = np.zeros((40, 20, 4), np.float32); sh[:, :5, 3] = 1; sh[:, :5, 2] = 1
  o2 = backplate.composite(sh, P, {'tile': True, 'tile_scale': 0.25, 'albedo': 0})
  cols = (o2[..., 2] > 0.9).any(0); assert cols[:30].any() and cols[60:90].any() and cols[90:].any(), 'sheet not tiled across the view'

@case('backplate.composite: an emissive card lights the ground around it only when cast_light is set')
def _():
  P = np.full((100, 100, 3), 0.2, np.float32); fl = np.zeros((40, 20, 4), np.float32); fl[10:30, 5:15] = [1, 0.6, 0.2, 1]
  a = backplate.composite(fl, P, {'height': 0.4, 'bottom': 0.8}); b = backplate.composite(fl, P, {'height': 0.4, 'bottom': 0.8, 'cast_light': 3.0})
  near = (slice(80, 90), slice(30, 45))
  assert np.allclose(a[near], 0.2) and b[near].mean() > 0.25, (a[near].mean(), b[near].mean())

@case('backplate.context_frames: one jpg per flipbook frame, night ev darkens the plate')
def _():
  d = tmp('context'); equirect_cache(os.path.join(d, 'cache'), 'nightpano'); backplate.CACHE = os.path.join(d, 'cache')
  os.makedirs(os.path.join(d, 'flip'))
  for i in range(3): save_rgba(os.path.join(d, 'flip', '%04d.png' % i), np.zeros((16, 16, 4)))
  S = {'hdri': 'nightpano', 'W': 64, 'H': 48}
  o0 = backplate.context_frames(os.path.join(d, 'flip'), os.path.join(d, 'ctx0'), S); o1 = backplate.context_frames(os.path.join(d, 'flip'), os.path.join(d, 'ctx1'), {**S, 'ev': -3})
  assert len(o0) == 3 and all(p.endswith('.jpg') for p in o0) and Image.open(o0[0]).size == (64, 48)
  assert load_f(o1[0]).mean() < 0.6 * load_f(o0[0]).mean()

# ================================================================ make_footprint.py (outline and soil rules)
FP_PX = 0.32 / 512
def footprint(name, soil, depth, render=None, scan=None):
  d = tmp(name)
  if scan:
    cd = os.path.join(root(), 'home', '.cache', 'tw_scans'); os.makedirs(cd, exist_ok=True)
    rng = np.random.default_rng(3); n = 512
    alb = 0.35 + 0.3 * smooth_noise((n, n), 1.5, 4); nrm = np.dstack([0.5 + 0.45 * (smooth_noise((n, n), 1.0, 5) - 0.5) * 2, 0.5 + 0.45 * (smooth_noise((n, n), 1.0, 6) - 0.5) * 2, np.ones((n, n))])
    save_rgb(os.path.join(cd, '%s_Diffuse_2k.jpg' % scan), np.repeat(alb[..., None], 3, -1)); save_rgb(os.path.join(cd, '%s_nor_gl_2k.jpg' % scan), nrm)
  R = render or {'ground_rgb': [0.5, 0.4, 0.3]}
  if scan: R = {**R, 'ground_scan': scan}
  sp = spec_file(d, [{'id': 'fp', 'kind': 'decal', 'maker': 'footprint', 'sim': {'soil': soil, 'depth_m': depth}, 'render': R}])
  run('make_footprint.py', sp, 'fp', os.path.join(d, 'out')); o = os.path.join(d, 'out')
  m = json.load(open(os.path.join(o, 'fx_meta.json'))); lo, hi = m['height_range_m']
  h = np.asarray(Image.open(os.path.join(o, 'game', 'fp_height.png')), np.float64) / 65535 * (hi - lo) + lo
  return o, m, h
def row(y): return int(round(y / FP_PX + 128))
def col(x): return int(round(x / FP_PX + 256))
def outline_checks(P):
  # P: pressed mask (rows = y, medial side y > 0; cols = x, heel at -x). Returns problems, empty when it is a bare foot.
  bad = []
  front = []
  for y in (0.028, 0.006, -0.010, -0.023, -0.034):                              # big toe .. little toe centre lines
    c = np.nonzero(P[row(y)])[0]; front.append((c.max() - 256) * FP_PX if len(c) else -1)
  if not all(a > b for a, b in zip(front, front[1:])) or front[0] - front[-1] < 0.025: bad.append('toes do not arc back from the big toe: %s' % np.round(front, 4))
  def medial(x): r = np.nonzero(P[:, col(x)])[0]; return (r.max() - 128) * FP_PX if len(r) else 0
  if not medial(-0.045) < 0.5 * min(medial(-0.09), medial(0.035)): bad.append('no arch cut: medial %.3f vs heel %.3f ball %.3f' % (medial(-0.045), medial(-0.09), medial(0.035)))
  lat = [P[:row(-0.02), col(x)].any() for x in np.arange(-0.095, 0.05, 0.001)]
  if not all(lat): bad.append('lateral border broken')
  return bad

@case('make_footprint: bare-foot outline (toes arc back from the big toe, arch cut, continuous lateral border)')
def _():
  _, m, h = footprint('fp_snow', 'snow', 0.03)
  bad = outline_checks(h < -0.15 * m['depth_m']); assert not bad, bad
  yy, xx = np.mgrid[0:256, 0:512]; oval = ((xx - 256) / 190.0) ** 2 + ((yy - 128) / 70.0) ** 2 < 1   # the checks must reject a plain oval
  assert any('arch' in b for b in outline_checks(oval)) and any('toes' in b for b in outline_checks(oval))

@case('make_footprint: outputs and meta (height/normal/albedo maps, 0.32 x 0.16 m, dent as deep as depth_m)')
def _():
  o, m, h = footprint('fp_mud', 'mud', 0.014)
  for k in ('height', 'normal', 'albedo_mul'): assert Image.open(os.path.join(o, 'game', 'fp_%s.png' % k)).size == (512, 256), k
  assert Image.open(os.path.join(o, 'shot', '0000.png')).size == (512, 256) and os.path.exists(os.path.join(o, 'flip', '0000.png'))
  assert m['size_m'] == [0.32, 0.16] and m['kind'] == 'decal' and m['blend'] == 'decal' and m['soil'] == 'mud'
  assert abs(h.min() + 0.014) < 0.002, h.min()

@case('make_footprint soils: mud pushes up a rim, snow compacts with none, sand walls are softer than mud')
def _():
  _, mm, hm = footprint('fp_mud2', 'mud', 0.014); _, ms, hs = footprint('fp_snow2', 'snow', 0.014); _, md, hd = footprint('fp_sand2', 'sand', 0.014)
  assert hm.max() > 0.004 and hs.max() < 0.001, (hm.max(), hs.max())
  from scipy.ndimage import gaussian_filter
  def wall(h): gy, gx = np.gradient(gaussian_filter(h, 2), FP_PX); return float(np.percentile(np.hypot(gx, gy), 99.5))
  assert wall(hd) < wall(hm), (wall(hd), wall(hm))

@case('make_footprint sand: walls no steeper than the angle of repose (34 deg)')
def _():
  _, m, h = footprint('fp_sand3', 'sand', 0.02)
  from scipy.ndimage import gaussian_filter
  gy, gx = np.gradient(gaussian_filter(h, 2), FP_PX); s = float(np.percentile(np.hypot(gx, gy), 99.5)); tan = math.tan(math.radians(34))
  if s > 1.25 * tan:
    raise KnownBug('make_footprint.py:51 relaxes sand walls with at most 200 local blur passes where slope > tan(34 deg), which stalls: walls stay at slope %.2f '
                   '(%.0f deg) vs %.2f. Running the same loop 5000 times still stalls near 2.25, so it is the method, not the count.' % (s, math.degrees(math.atan(s)), tan))

@case('make_footprint on a ground scan: the pressed mud floor keeps the ground grain, softened (not ironed flat)')
def _():
  o, _, h = footprint('fp_scan', 'mud', 0.014, render={'ground_rgb': [0.3, 0.25, 0.2], 'wet_sheen': 0.35}, scan='testscan_mud')
  from scipy.ndimage import gaussian_filter
  L = load_f(os.path.join(o, 'shot', '0000.png')) @ LUM; hp = np.abs(L - gaussian_filter(L, 3))
  inside = hp[row(-0.01):row(0.01), col(-0.095):col(-0.075)].mean(); outside = hp[row(0.06):row(0.075), col(-0.095):col(-0.075)].mean()
  assert 0.4 * outside < inside < outside, (inside, outside)   # 12 Dec owner: a flat smooth floor read as a sole lying ON the mud

@case('make_scorch fire scar: hotter toward the bed (ash inside char inside browned litter), ground untouched far out, game textures')
def _():
  d = tmp('scorch'); cd = os.path.join(root(), 'home', '.cache', 'tw_scans'); os.makedirs(cd, exist_ok=True); n = 256
  for sid, k in (('testscan_g', 1), ('testscan_c', 2)):
    alb = 0.3 + 0.2 * smooth_noise((n, n), 1.5, k); nrm = np.dstack([np.full((n, n), 0.5), np.full((n, n), 0.5), np.ones((n, n))])
    save_rgb(os.path.join(cd, '%s_Diffuse_2k.jpg' % sid), np.repeat(alb[..., None], 3, -1)); save_rgb(os.path.join(cd, '%s_nor_gl_2k.jpg' % sid), nrm)
  sp = spec_file(d, [{'id': 'fs', 'kind': 'decal', 'maker': 'scorch', 'sim': {'res': 192, 'size_m': 1.8}, 'render': {'ground_scan': 'testscan_g', 'char_scan': 'testscan_c'}}])
  run('make_scorch.py', sp, 'fs', os.path.join(d, 'out')); o = os.path.join(d, 'out'); m = json.load(open(os.path.join(o, 'fx_meta.json')))
  T = m['peak_T_C']; assert T['centre'] > 450 and T['max'] > 650 and T['r_1m'] < 280 and T['max'] < 1100, T   # bed burns to ash, 1 m out litter is at most browned
  b = m['band_share']; assert b['grey_ash'] > 0.01 and b['char'] > 0.01 and b['brown'] > 0.01, b
  A = np.asarray(Image.open(os.path.join(o, 'game', 'fs_albedo.png')), np.float32) / 255
  assert A[..., 3][0].max() == 0 and A[..., 3][96, 96] > 0.9, 'scar fades out before the decal edge and is solid at the centre'
  for f in ('fs_normal.png', 'fs_height.png', '../shot/0000.png'): assert os.path.exists(os.path.join(o, 'game', f)), f

# ================================================================ make_ripples.py
def ripples(name, sim, render=None, env_pano=None):
  d = tmp(name)
  if env_pano: equirect_cache(os.path.join(root(), 'home', '.cache', 'tw_plates'), env_pano)
  sp = spec_file(d, [{'id': 'rp', 'kind': 'rain' if sim.get('mode') == 'rain' else 'splash', 'maker': 'ripples', 'sim': sim, 'render': render or {}}])
  run('make_ripples.py', sp, 'rp', os.path.join(d, 'out')); return os.path.join(d, 'out')

@case('make_ripples stone: normal-map flipbook tiles both ways, rings spread outward over time')
def _():
  o = ripples('rp_stone', {'n': 64, 'patch_m': 0.6, 'fps': 25, 'frames': 8, 'mode': 'stone', 'dent_m': 0.02, 'dent_h': 0.006})
  m = json.load(open(os.path.join(o, 'fx_meta.json')))
  assert m['blend'] == 'normal_map' and m['tile_x'] and m['tile_y'] and m['drops'] == 1 and m['kind'] == 'splash' and not m['loop_exact']
  fl = [load_f(p) for p in sorted(glob.glob(os.path.join(o, 'flip', '*.png')))]; assert len(fl) == 8 and fl[0].shape == (64, 64, 3)   # RGB normals; atlas.py adds A = 1
  assert Image.open(os.path.join(o, 'shot', '0000.png')).size == (64, int(64 * math.sin(math.radians(20))))
  f = fl[4][..., :3]
  for ax in (0, 1):
    inner = np.abs(np.diff(f, axis=ax)).mean(); seam = np.abs(f.take(0, axis=ax) - f.take(-1, axis=ax)).mean()
    assert seam <= 2.5 * inner + 2 / 255, ('seam', ax, seam, inner)
  yy, xx = np.mgrid[0:64, 0:64]; r = np.hypot(yy - 32, xx - 32)
  def ring_r(img):   # slope-weighted mean radius; a flat normal is stored as 127 (0.5 * 255 truncated)
    s = np.abs(img[..., 0] * 255 - 127) + np.abs(img[..., 1] * 255 - 127); s = np.where(s > 1.5, s, 0); return float((s * r).sum() / max(s.sum(), 1e-9))
  rr = [ring_r(fl[i]) for i in (1, 4, 7)]; assert rr[0] < rr[1] < rr[2], rr

@case('make_ripples rain: Poisson drops, exact-loop flag, same seed gives the same frames')
def _():
  sim = {'n': 48, 'patch_m': 0.5, 'fps': 25, 'frames': 6, 'mode': 'rain', 'rate_m2_s': 300, 'dent_m': 0.006, 'dent_h': 0.002}
  a = ripples('rp_rain_a', sim); b = ripples('rp_rain_b', sim); m = json.load(open(os.path.join(a, 'fx_meta.json')))
  assert m['kind'] == 'rain' and m['loop_exact'] and 10 < m['drops'] < 40, m['drops']   # 300 /m2/s x 0.25 m2 x 0.24 s = 18 expected
  for p in sorted(glob.glob(os.path.join(a, 'flip', '*.png'))): assert np.array_equal(load_f(p), load_f(p.replace(a, b)))

def ripples_patched(name, sim, patch):
  # make_ripples with planted code faults (a copy of the script with [(old, new)] edits)
  d = tmp(name); src = open(os.path.join(HERE, 'make_ripples.py')).read()
  for a, b in patch: assert a in src, 'planted fault no longer matches make_ripples.py: ' + a; src = src.replace(a, b)
  script = os.path.join(d, 'make_ripples.py'); open(script, 'w').write(src)
  sp = spec_file(d, [{'id': 'rp', 'kind': 'rain', 'maker': 'ripples', 'sim': sim, 'render': {}}])
  p = subprocess.run([sys.executable, script, sp, 'rp', os.path.join(d, 'out')], capture_output=True, text=True, env=env(), timeout=120)
  assert p.returncode == 0, p.stderr[-600:]
  return json.load(open(os.path.join(d, 'out', 'fx_meta.json')))
RSIM = {'n': 48, 'patch_m': 0.5, 'fps': 25, 'frames': 8, 'mode': 'rain', 'rate_m2_s': 300, 'dent_m': 0.006, 'dent_h': 0.002, 'visc_boost': 2}

@case('make_ripples rain loop: measured, the field one period on equals frame 0 (all past periods summed in closed form)')
def _():
  for sim in (RSIM, dict(RSIM, leak=0.0)):          # also with no loss but viscosity (the slowest past to sum)
    m = json.load(open(os.path.join(ripples('rp_loop', sim), 'fx_meta.json'))); c = m['loop_check']
    assert m['loop_exact'] and c['pass'] and c['continuation']['levels_max'] < 0.01 and c['image']['pass'], c
    assert c['continuation']['height_m_range'] > 0, c   # a flat pond would pass anything
  m = json.load(open(os.path.join(ripples('rp_stone_once', {'n': 48, 'patch_m': 0.5, 'fps': 25, 'frames': 4, 'mode': 'stone'}), 'fx_meta.json')))
  assert m['loop_check'] is None and not m['loop_exact']   # one stone is a one-shot, nothing claimed

@case('make_ripples rain loop: planted faults each fail (negative)')
def _():
  closed = "    if RAIN: H += spec_of(x0, y0, r, h0) * periodic((t - t0) % T_LOOP)\n"
  two = ("    if RAIN:\n      for k_ in (0, 1, 2):\n        a_ = t - t0 + k_ * T_LOOP\n"
         "        if a_ >= 0: H += spec_of(x0, y0, r, h0) * np.cos(W * a_) * np.exp(-GAM * a_)\n")
  faults = {'only 2 earlier periods summed (the old code)': [(closed, two)],
            'no earlier periods: the loop starts on a calm pond': [(closed, "    if RAIN and t >= t0: H += spec_of(x0, y0, r, h0) * np.cos(W * (t - t0)) * np.exp(-GAM * (t - t0))\n")]}
  passed = []
  for name, patch in faults.items():
    c = ripples_patched('rp_fault', dict(RSIM, leak=0.0), patch)['loop_check']
    if c['pass']: passed.append(name); continue
    assert not c['continuation']['pass'] and c['continuation']['levels_max'] >= 1.0, (name, c)
  assert not passed, 'planted faults that still pass: %s' % passed

@case('make_ripples: the shot reflects a real environment photo when env_hdri is set (from cache, offline)')
def _():
  sim = {'n': 48, 'patch_m': 0.6, 'fps': 25, 'frames': 2, 'mode': 'stone'}
  a = ripples('rp_grad', sim); b = ripples('rp_env', sim, {'env_hdri': 'testlake', 'view_deg': 14, 'fov_deg': 26}, env_pano='testlake')
  sa, sb = load_f(os.path.join(a, 'shot', '0001.png')), load_f(os.path.join(b, 'shot', '0001.png'))
  assert sb.shape[0] == int(48 * math.sin(math.radians(14))) and np.abs(sa.mean((0, 1)) - sb.mean((0, 1))).max() > 0.02

@case('flow: ripples -> atlas passes edge and fill as a tiling normal map')
def _():
  o = ripples('rp_atlas', {'n': 48, 'patch_m': 0.6, 'fps': 25, 'frames': 8, 'mode': 'stone', 'dent_m': 0.02, 'dent_h': 0.006})
  run('atlas.py', o); G = json.load(open(os.path.join(o, 'atlas_gates.json'))); fx = json.load(open(os.path.join(o, 'game', 'rp.fx.json')))
  assert G['edge_leak']['pass'] and G['fill']['pass'] and fx['blend'] == 'normal_map' and fx['tile_x'] and fx['cell_px'] == [48, 48], (G, fx)

# ================================================================ ref_footage.py (no network: get() replaced by canned answers)
def ref_footage():
  os.environ['FX_REFCACHE'] = os.path.join(root(), 'refcache'); import ref_footage as rf
  rf.CACHE = os.environ['FX_REFCACHE']; os.makedirs(rf.CACHE, exist_ok=True); rf.time = types.SimpleNamespace(sleep=lambda s: None)
  return rf
def need_ffmpeg():
  if not (shutil.which('ffmpeg') and shutil.which('ffprobe')): raise Skip('needs ffmpeg')
def make_video(path, frames, fps=25):
  d = path + '_png'; os.makedirs(d)
  for i, f in enumerate(frames): save_rgb(os.path.join(d, '%04d.png' % i), f)
  subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(fps), '-i', os.path.join(d, '%04d.png'), '-c:v', 'mpeg4', '-q:v', '3', '-pix_fmt', 'yuv420p', '-f', 'mp4', path], check=True)
  shutil.rmtree(d)

@case('ref_footage.transcoded: Commons 480p/360p transcode URLs')
def _():
  rf = ref_footage(); u = rf.transcoded('https://upload.wikimedia.org/wikipedia/commons/a/ab/Camp_fire.webm')
  assert u[0] == 'https://upload.wikimedia.org/wikipedia/commons/transcoded/a/ab/Camp_fire.webm/Camp_fire.webm.480p.vp9.webm', u[0]
  assert [x.rsplit('.webm.', 1)[1] for x in u] == ['480p.vp9.webm', '480p.webm', '360p.vp9.webm', '360p.webm']

SEARCH = {'query': {'pages': {
  '1': {'index': 2, 'title': 'File:Camp fire night.webm', 'imageinfo': [{'url': 'https://upload.wikimedia.org/wikipedia/commons/1/11/Camp_fire_night.webm?x=1', 'size': 900000, 'mime': 'video/webm', 'mediatype': 'VIDEO', 'descriptionurl': 'https://commons.wikimedia.org/wiki/File:Camp_fire_night.webm'}]},
  '2': {'index': 1, 'title': 'File:Fire song.ogg', 'imageinfo': [{'url': 'https://upload.wikimedia.org/a.ogg', 'mime': 'audio/ogg', 'mediatype': 'AUDIO'}]},
  '3': {'index': 3, 'title': 'File:Fire truck parade.webm', 'imageinfo': [{'url': 'https://upload.wikimedia.org/wikipedia/commons/3/33/Fire_truck.webm', 'size': 1000, 'mime': 'video/webm', 'mediatype': 'VIDEO', 'descriptionurl': 'p3'}]},
  '4': {'index': 4, 'title': 'File:Lake morning.webm', 'imageinfo': [{'url': 'https://upload.wikimedia.org/wikipedia/commons/4/44/Lake.webm', 'size': 1000, 'mime': 'video/webm', 'mediatype': 'VIDEO', 'descriptionurl': 'p4'}]}}}}

@case('ref_footage.search: drops audio, keeps search order, strips URL queries, caches the answer')
def _():
  rf = ref_footage(); calls = []
  def get(url, tries=6): calls.append(url); return json.dumps(SEARCH).encode()
  rf.get = get; r = rf.search('campfire test one', 12)
  assert [v['title'] for v in r] == ['File:Camp fire night.webm', 'File:Fire truck parade.webm', 'File:Lake morning.webm'], r
  assert r[0]['url'].endswith('Camp_fire_night.webm') and '?' not in r[0]['url'] and r[0]['page'].startswith('https://commons')
  assert 'filetype%3Avideo' in calls[0] and len(rf.search('campfire test one', 2)) == 2 and len(calls) == 1   # second call from cache

@case('ref_footage.event_time: one-shot window starts at the biggest jump (the flash)')
def _():
  need_ffmpeg(); rf = ref_footage(); d = tmp('event'); rng = np.random.default_rng(2)
  fr = [np.clip(0.1 + 0.02 * rng.random((48, 64, 3)) + (0.7 if i >= 50 else 0), 0, 1) for i in range(100)]   # flash at 2.0 s
  v = os.path.join(d, 'flash.mp4'); make_video(v, fr); te = rf.event_time(v, 4.0)
  assert te is not None and abs(te - 2.0) <= 0.3, te

@case('ref_footage.main: offline run filters titles, cuts frames and writes footage.json with measure stats')
def _():
  need_ffmpeg(); rf = ref_footage(); d = tmp('ref_main')
  rf.get = lambda url, tries=6: json.dumps(SEARCH).encode()
  url = 'https://upload.wikimedia.org/wikipedia/commons/1/11/Camp_fire_night.webm'
  rng = np.random.default_rng(7); fr = []
  for i in range(150):
    f = rng.random((96, 128, 3)) * 0.15; f[30:80, 40:90] += np.array([1.0, 0.55, 0.15]) * (0.75 + 0.2 * math.sin(2 * math.pi * 2.5 * i / 25)); fr.append(np.clip(f, 0, 1))
  make_video(os.path.join(rf.CACHE, hashlib.sha1(url.encode()).hexdigest()[:16] + '.vid'), fr)
  spec = {'effects': [{'id': 'tcamp', 'kind': 'fire', 'judge': {'subject': 'a campfire'}, 'real': {'query': 'campfire test two', 'title_any': ['fire'], 'not_title': ['truck'], 'clips': 2, 'secs': 2, 'fps': 25}}]}
  sp = os.path.join(d, 'spec.json'); json.dump(spec, open(sp, 'w'))
  argv, oc = sys.argv, sys.modules.get('open_clip', 0); sys.argv = ['ref_footage.py', sp, os.path.join(d, 'out')]; sys.modules['open_clip'] = None   # no CLIP download
  try:
    out = io.StringIO(); so = sys.stdout; sys.stdout = out
    try: rf.main()
    finally: sys.stdout = so
  finally:
    sys.argv = argv
    if oc == 0: sys.modules.pop('open_clip', None)
    else: sys.modules['open_clip'] = oc
  ft = json.load(open(os.path.join(d, 'out', 'tcamp', 'footage.json')))
  assert [c['title'] for c in ft['clips']] == ['File:Camp fire night.webm'], ft['clips']   # truck: not_title; lake: no title_any word; ogg: audio
  c = ft['clips'][0]; assert c['tag'] == 'c00' and c['frames'] == 50 and abs(c['start_s'] - 1.8) < 0.01, c   # window at 30% of a 6 s clip
  assert len(glob.glob(os.path.join(d, 'out', 'tcamp', 'frames', 'c00_*.jpg'))) == 50
  assert abs(c['flicker_hz'] - 2.5) <= 0.6 and c['rg'] > 1.3 and all(k in c for k in measure.JUDGED['fire']), c

# ================================================================ effects.json schema and the scripts that name effects
def effects(): return json.load(open(SPEC))
MAKERS = {'gas': 'bake_gas.py', 'particles': 'make_particles.py', 'lightning': 'make_lightning.py', 'ripples': 'make_ripples.py', 'footprint': 'make_footprint.py', 'scorch': 'make_scorch.py'}

@case('effects.json: every effect has the fields its maker, atlas and judge read')
def _():
  S = effects(); ids = [e['id'] for e in S['effects']]; bad = []
  if len(ids) != len(set(ids)): bad.append('duplicate ids')
  for e in S['effects']:
    i = e['id']; mk = e.get('maker', 'gas'); sim = e.get('sim')
    if mk not in MAKERS or not os.path.exists(os.path.join(HERE, MAKERS[mk])): bad.append('%s: no maker script for %s' % (i, mk)); continue
    if not isinstance(sim, dict): bad.append('%s: no sim' % i); continue
    if (e['kind'] == 'decal') != (mk in ('footprint', 'scorch')): bad.append('%s: decal kind and footprint/scorch maker go together' % i)
    if e['kind'] != 'decal' and e['kind'] not in measure.JUDGED: bad.append('%s: kind %s has no judged stats in measure.JUDGED' % (i, e['kind']))
    if mk == 'gas':
      if len(sim.get('domain_m', [])) != 3 or not isinstance(sim.get('nx'), int): bad.append('%s: gas needs domain_m [x,y,z] and int nx' % i)
      if sim.get('source', 'logs') not in ('logs', 'disc', 'point'): bad.append('%s: unknown gas source' % i)
    if mk == 'particles':
      for em in [sim.get('emit', {})] + sim.get('more_emits', []):
        if not all(k in em for k in ('speed', 'dia_m', 'T0')): bad.append('%s: emitter needs speed, dia_m, T0' % i)
        if not em.get('rate') and not (em.get('bursts') and em.get('count')): bad.append('%s: emitter needs rate or bursts + count' % i)
      if sim.get('lit') and len(sim.get('lit_rgb', [])) != 3: bad.append('%s: lit particles need lit_rgb' % i)
      if len(sim.get('view_m', [1, 1])) != 2: bad.append('%s: view_m is [w, h]' % i)
    if mk == 'footprint':
      if sim.get('soil') not in ('mud', 'sand', 'snow'): bad.append('%s: soil' % i)
      if not (e.get('photo') or {}).get('query'): bad.append('%s: run_decals.sh reads photo.query' % i)
    R = e.get('real')
    if R is not None and not R.get('query'): bad.append('%s: real without query' % i)
    if R and R.get('window', 'event') != 'event': bad.append('%s: real.window is only "event"' % i)
    ctx = (e.get('judge') or {}).get('context')
    if ctx is not None and not ctx.get('hdri'): bad.append('%s: judge.context needs hdri' % i)
  L = S.get('looks', {})
  for k in ('freeze', 'rewind', 'echo'):
    if not isinstance(L.get(k, {}), dict): bad.append('looks.%s' % k)
  for lf in S.get('look_footage', []):
    if not (lf.get('real') or {}).get('query'): bad.append('look_footage %s: real.query' % lf.get('id'))
  assert not bad, bad

def named_ids():
  # (source, id) for every effect id the pod queue and the run scripts name
  out = []
  for qf in sorted(glob.glob(os.path.join(PIPES, 'pod', 'queue.d', '*.txt'))) + [os.path.join(PIPES, 'pod', 'queue.txt')]:
    if not os.path.exists(qf): continue
    for ln in open(qf):
      ln = ln.split('#', 1)[0]
      for part in ln.split('&&'):
        t = part.split()
        for script, skip in (('effects/run.sh', 2), ('effects/ref_footage.py', 3)):
          k = next((j for j, w in enumerate(t) if w.endswith(script)), None)
          if k is not None: out += [('%s (%s)' % (os.path.basename(qf), script.split('/')[1]), w) for w in t[k + skip:]]
  src = open(os.path.join(HERE, 'run_decals.sh')).read(); m = re.search(r'for s in ([a-z ]+); do .*make_footprint\.py \$S footprint_\$s', src)
  assert m, 'run_decals.sh loop not found'
  out += [('run_decals.sh', 'footprint_' + s) for s in m.group(1).split()]
  return out

@case('effects.json: every id the pod queue, run.sh and run_decals.sh name exists')
def _():
  S = effects(); ids = {e['id']: e for e in S['effects']}; looks = {e['id'] for e in S.get('look_footage', [])}
  named = named_ids(); assert any(s.startswith('run_decals') for s, _ in named)
  bad = [(s, i) for s, i in named if i not in ids and not (i in looks and 'ref_footage' in s)]
  bad += [(s, i) for s, i in named if s == 'run_decals.sh' and ids.get(i, {}).get('maker') != 'footprint']
  default = [e['id'] for e in S['effects'] if e.get('real')]                     # run.sh with no ids runs these
  bad += [('run.sh default', i) for i in default if not ids[i]['real'].get('query')]
  assert not bad, bad

KEY = re.compile(r"""(?:\.get\(|\[)\s*'([A-Za-z_0-9]+)'""")
def keys_read(*files): return set(KEY.findall(''.join(open(os.path.join(HERE, f)).read() for f in files)))
@case('effects.json: every setting is read by the code that uses it (no dead or misspelled keys)')
def _():
  S = effects(); unread = []
  for e in S['effects']:
    mk = e.get('maker', 'gas'); src = {'gas': ('fluid.py', 'bake_gas.py'), 'particles': ('make_particles.py',), 'lightning': ('make_lightning.py',),
                                       'ripples': ('make_ripples.py',), 'footprint': ('make_footprint.py',), 'scorch': ('make_scorch.py',)}[mk]
    K = keys_read(*src); KR = K | (keys_read('vrender.py') if mk == 'gas' else set())
    sec = [('sim', e.get('sim'), K), ('quick', e.get('quick'), K), ('emit', (e.get('sim') or {}).get('emit'), K), ('plume', (e.get('sim') or {}).get('plume'), K),
           ('render', e.get('render'), KR), ('quick_render', e.get('quick_render'), KR), ('real', e.get('real'), keys_read('ref_footage.py')),
           ('judge', e.get('judge'), keys_read('judge.py')), ('judge.context', (e.get('judge') or {}).get('context'), keys_read('backplate.py', 'fire_bed.py', 'judge.py')),
           ('judge.context.bed', ((e.get('judge') or {}).get('context') or {}).get('bed'), keys_read('fire_bed.py')),
           ('atlas', e.get('atlas'), keys_read('bake_gas.py'))]
    for em in (e.get('sim') or {}).get('more_emits', []): sec.append(('more_emits', em, K))
    for name, d, ks in sec:
      unread += ['%s.%s.%s' % (e['id'], name, k) for k in (d or {}) if k not in ks]
  known = {'dust_puff.sim.burst_up'}
  assert set(unread) <= known, sorted(set(unread) - known)
  if unread: raise KnownBug('effects.json:549 dust_puff sets sim.burst_up = 0.5 but fluid.py / bake_gas.py never read burst_up (fluid.py reads src_up, src_burst, '
                            'burst_h, burst_r, burst_dust), so the intended upward kick of the dust puff is not applied')

@case('effects.json: footprint photo settings reach the photo bar')
def _():
  src = open(os.path.join(HERE, 'run_decals.sh')).read(); unread = []
  for e in effects()['effects']:
    for k in (e.get('photo') or {}):
      if "ph['%s']" % k not in src and "ph.get('%s'" % k not in src: unread.append('%s.photo.%s' % (e['id'], k))
  known = {'footprint_%s.photo.%s' % (s, k) for s in ('mud', 'sand', 'snow') for k in ('title_any', 'subject')}
  assert set(unread) <= known, sorted(set(unread) - known)
  if unread: raise KnownBug('run_decals.sh:12 passes only photo.query to qa/photo_ref.py; photo.title_any and photo.subject in effects.json (all three footprints) are '
                            'never used, so the photo bar does not filter Commons titles or use the subject wording they set')

# ================================================================ torch parts (run when torch is installed, CPU)
@case('vrender: blackbody soot colour warms with less heat, camera crosstalk clips flames toward yellow-white')
def _():
  needs_torch(); import vrender
  Ts, rgb = vrender.blackbody_table(); c1 = rgb[np.searchsorted(Ts, 1000)]; c2 = rgb[np.searchsorted(Ts, 2500)]
  assert c1[0] > c1[1] > c1[2] and c2[2] / c2[0] > c1[2] / c1[0], (c1, c2)
  Y = rgb @ LUM; assert np.all(np.diff(Y[20:]) >= 0) and Y[-1] > 1e3 * Y[20]   # brighter as it heats (from 500 K)
  x = np.array([[[4.0, 0.8, 0.05]]]); e0 = vrender.expose(x, 0.0, 1.0, 0.0); e1 = vrender.expose(x, 0.0, 1.0, 1.0)
  assert 0 <= e0.min() and e1.max() <= 1 and e1[..., 1] / e1[..., 2] < e0[..., 1] / e0[..., 2], (e0, e1)
  assert np.all(vrender.expose(x, 1.0) >= vrender.expose(x, 0.0))

@case('fluid.Gas: hot gas from a disc source rises and stays finite')
def _():
  needs_torch(); import torch; from fluid import Gas
  P = {'domain_m': [0.4, 0.4, 0.6], 'nx': 12, 'source': 'disc', 'bed_r': 0.08, 'fuel_rate': 0, 'smoke_rate': 2.0, 'src_dT': 300, 'T_ignite': 1e9, 'jacobi': 10, 'substeps': 1}
  torch.manual_seed(0); g = Gas(P, 'cpu', 1209); zc = []
  def frame(i, s):
    w = s.smoke.sum((1, 2)); zc.append(float((w * torch.arange(len(w), dtype=torch.float32)).sum() / w.sum().clamp(min=1e-9)))
  g.run(0.6, 25, frame)
  assert all(torch.isfinite(t).all() for t in (g.u, g.T, g.smoke)) and float(g.smoke.min()) >= -1e-6
  assert zc[-1] > zc[2] + 1 and float(g.u[2].max()) > 0, zc

@case('make_particles: sparks never go below the ground (world rule solids passes)')
def _():
  needs_torch(); d = tmp('particles')
  sim = {'fps': 25, 'frames': 6, 'substeps': 4, 'shutter': 0.5, 'rho': 7000, 'cp': 650, 'eps': 0.9, 'T_dead': 950, 'burn_w_m2': 1.6e6, 'burn_above': 1300, 'burn_tau': 0.35,
         'emit': {'bursts': [0.0], 'count': 30, 'at': [0, 0, 0.3], 'dir': [0.3, 0, -1], 'cone_deg': 20, 'speed': 4.0, 'dia_m': 0.00015, 'T0': 1750}, 'view_m': [1.2, 0.9], 'gain': 4e5}
  sp = spec_file(d, [{'id': 'tsp', 'kind': 'sparks', 'maker': 'particles', 'sim': sim, 'render': {'cell': 64}}])
  run('make_particles.py', sp, 'tsp', os.path.join(d, 'out')); m = json.load(open(os.path.join(d, 'out', 'fx_meta.json')))
  assert m['world']['solids']['pass'] and m['world']['solids']['min_z_m'] >= -0.01, m['world']
  assert len(glob.glob(os.path.join(d, 'out', 'flip', '*.png'))) == 6 and m['ground_cut'] and m['blend'] == 'additive'

# planted faults for the ground rule: each must turn world.solids red, the clean runs beside them must stay green.
# Before 12 Dec the check sampled positions only while the shutter was open, so 4 of these 6 faults passed.
PSIM = {'fps': 25, 'frames': 6, 'substeps': 4, 'shutter': 0.5, 'rho': 7000, 'cp': 650, 'eps': 0.9, 'T_dead': 950, 'burn_w_m2': 1.6e6, 'burn_above': 1300, 'burn_tau': 0.35,
        'emit': {'bursts': [0.0], 'count': 30, 'at': [0, 0, 0.3], 'dir': [0.3, 0, -1], 'cone_deg': 20, 'speed': 4.0, 'dia_m': 0.00015, 'T0': 1750}, 'view_m': [1.2, 0.9], 'gain': 4e5}
def particles_solids(name, emit=None, patch=None, **sim):
  # run make_particles on PSIM changed by emit/sim; patch = [(old, new)] edits a copy of the script (a planted code fault)
  d = tmp(name); P = json.loads(json.dumps(PSIM)); P['emit'].update(emit or {}); P.update(sim); script = os.path.join(HERE, 'make_particles.py')
  if patch:
    src = open(script).read()
    for a, b in patch: assert a in src, 'planted fault no longer matches make_particles.py: ' + a; src = src.replace(a, b)
    script = os.path.join(d, 'make_particles.py'); open(script, 'w').write(src); shutil.copy(os.path.join(HERE, 'vrender.py'), d)
  sp = spec_file(d, [{'id': 'g', 'kind': 'sparks', 'maker': 'particles', 'sim': P, 'render': {'cell': 64}}])
  p = subprocess.run([sys.executable, script, sp, 'g', os.path.join(d, 'out')], capture_output=True, text=True, env=env(), timeout=120)
  assert p.returncode == 0, p.stderr[-600:]
  m = json.load(open(os.path.join(d, 'out', 'fx_meta.json'))); m['_out'] = os.path.join(d, 'out'); return m

@case('make_particles ground rule: clean sparks pass, also on a card that shows some ground (view_z0 < 0)')
def _():
  needs_torch()
  for kw in ({}, {'view_z0': -0.2}):
    m = particles_solids('ground_clean', **kw); w = m['world']['solids']
    assert w['pass'] and w['checked'] > 100 and w['below'] == 0 and w['image_px_below'] == 0 and w['min_z_m'] == 0.0, (kw, w)
    assert m['ground_cut'] == (not kw), m['ground_cut']   # a card whose bottom row is not the ground must not claim it
  w = particles_solids('ground_high', emit={'dir': [0, 0, 1]})['world']['solids']   # thrown up, never lands: lowest is reported, not 0
  assert w['pass'] and w['min_z_m'] > 0.2, w
  w = particles_solids('ground_source', emit={'at': [0, 0, 0], 'spread_m': 0.01, 'dir': [0, 0, 1]})['world']['solids']   # a jet from the surface
  assert w['pass'] and w['below'] == 0, w

@case('make_particles solid chips: opaque, land and stay visible on a flat or downward-tilted card; nothing below ground')
def _():
  needs_torch()
  for kw in ({}, {'view_z0': -0.3, 'view_tilt_deg': 30}):
    m = particles_solids('solid_chips', emit={'dia_m': 0.02, 'speed': 1.5, 'dir': [0.3, 0, 0.6]}, solid=True, lit=True, lit_rgb=[0.3, 0.3, 0.3], frames=25, **kw)
    assert m['solid'] and m['blend'] == 'alpha' and m['world']['solids']['pass'], (kw, m['world'])
    out = os.path.join(m['_out'], 'flip'); last = np.asarray(Image.open(sorted(glob.glob(out + '/*.png'))[-1]), np.float32) / 255
    assert last[..., :3].max() == 0, 'solid chips carry no light of their own'
    assert (last[..., 3] > 0.05).sum() >= 3, (kw, 'landed chips vanished (dropped off the card or killed on landing)')

@case('make_particles ground rule: planted faults each fail (negative)')
def _():
  needs_torch(); buried = {'at': [0, 0, -0.05], 'dir': [0, 0, 1]}
  faults = {
    'ground bounce removed': (dict(patch=[("S['p'][hit, 2] = 0; S['v'][hit] *= np.array([0.3, 0.3, -0.25])", 'pass')]), 'step'),
    'emitter buried, fires with the shutter open': (dict(emit=buried), 'birth'),
    'emitter buried, fires with the shutter closed': (dict(emit=dict(buried, bursts=[0.025])), 'birth'),     # substep 2 of 4: shutter shut
    'emitter buried, fires during warm-up': (dict(emit=dict(buried, bursts=[-0.05]), warm_s=0.1), 'birth'),
    'projection draws everything 0.4 m low': (dict(view_z0=-0.2, patch=[('(scr_h(p0) - base_z)', '(scr_h(p0) + base_z)'), ('(scr_h(p1) - base_z)', '(scr_h(p1) + base_z)')]), 'image'),
    'nothing emitted': (dict(emit={'count': 0}), 'empty')}
  passed = []
  for name, (kw, how) in faults.items():
    w = particles_solids('ground_fault', **kw)['world']['solids']
    if w['pass']: passed.append(name); continue
    if how in ('step', 'birth'): assert w['below'] > 0 and w['first_below']['where'] == how and w['min_z_m'] < -0.01, (name, w)
    if how == 'image': assert w['image_px_below'] > 0 and w['below'] == 0, (name, w)
    if how == 'empty': assert w['checked'] == 0 and w['min_z_m'] is None, (name, w)
  assert not passed, 'planted faults that still pass: %s' % passed

# loop rule: a steady emitter is folded into a loop and claimed exact. Measured now (pops, rate/count/light seam, world,
# image seam); each planted fault must turn loop_check red on the part meant to catch it, the clean runs stay green.
LSIM = {'fps': 25, 'frames': 12, 'substeps': 4, 'shutter': 0.5, 'rho': 7000, 'cp': 650, 'eps': 0.9, 'T_dead': 950, 'burn_w_m2': 1.6e6, 'burn_above': 1300, 'burn_tau': 0.35,
        'life_s': 1.5, 'emit': {'rate': 300, 'at': [0, 0, 0.3], 'dir': [0, 0, 1], 'cone_deg': 40, 'speed': 2.0, 'dia_m': 0.00015, 'T0': 1750}, 'view_m': [1.2, 0.9], 'gain': 4e5}
LRAIN = {'fps': 25, 'frames': 12, 'substeps': 4, 'shutter': 0.5, 'rho': 1000, 'cp': 4186, 'eps': 0, 'lit': True, 'lit_rgb': [0.8, 0.85, 0.95], 'life_s': 1.5, 'tile_x': True,
         'emit': {'rate': 400, 'box': [[-0.5, -0.2, 1.0], [0.5, 0.2, 1.1]], 'dir': [0, 0, -1], 'cone_deg': 3, 'speed': 5.0, 'dia_m': 0.002, 'T0': 290, 'T0_sigma': 0, 'gust': 0.7, 'gust_cycles': 1},
         'wind': 0.5, 'view_m': [1.0, 1.0], 'gain': 40000.0}
LEMB = dict(LSIM, rho=150, cp=1500, T_dead=798, burn_w_m2=4.5e5, burn_above=700, burn_tau=1.2, turb=1.0, life_s=3.0, view_m=[1.2, 2.0],
            emit={'rate': 80, 'at': [0, 0, 0.25], 'dir': [0, 0, 1], 'cone_deg': 35, 'speed': 1.2, 'dia_m': 0.001, 'T0': 1150, 'spread_m': 0.1},
            plume={'u_max': 2.5, 'w_m': 0.18, 'swirl': 0.35, 'swirl_hz': 1.3})
def particles_loop(name, base, emit=None, patch=None, **sim):
  d = tmp(name); P = json.loads(json.dumps(base)); P['emit'].update(emit or {}); P.update(sim); script = os.path.join(HERE, 'make_particles.py')
  if patch:
    src = open(script).read()
    for a, b in patch: assert a in src, 'planted fault no longer matches make_particles.py: ' + a; src = src.replace(a, b)
    script = os.path.join(d, 'make_particles.py'); open(script, 'w').write(src); shutil.copy(os.path.join(HERE, 'vrender.py'), d)
  sp = spec_file(d, [{'id': 'lp', 'kind': 'rain' if P.get('lit') else 'embers', 'maker': 'particles', 'sim': P, 'render': {'cell': 64}}])
  p = subprocess.run([sys.executable, script, sp, 'lp', os.path.join(d, 'out')], capture_output=True, text=True, env=env(), timeout=180)
  assert p.returncode == 0, p.stderr[-600:]
  return json.load(open(os.path.join(d, 'out', 'fx_meta.json'))), os.path.join(d, 'out')

@case('make_particles loop: steady sparks, a gusting tiled rain sheet and embers in a swirling plume measure exact and pack as loops')
def _():
  needs_torch()
  for nm, base in (('sparks', LSIM), ('rain', LRAIN), ('embers', LEMB)):
    m, o = particles_loop('loop_' + nm, base); c = m['loop_check']
    assert m['loop_exact'] and c['pass'], (nm, {k: c[k] for k in ('pops', 'series', 'image', 'world')})
    assert sum(c['births']) > 20 and max(c['card_count']) > 0, (nm, c['births'], c['card_count'])     # something was really looped
    assert c['pops']['in']['particles'] == 0 and (c['pops']['out']['particles'] == 0 or nm == 'embers'), (nm, c['pops'])   # embers may end as dark ash (0 levels)
    run('atlas.py', o, '--loop', 2); G = json.load(open(os.path.join(o, 'atlas_gates.json'))); fx = json.load(open(os.path.join(o, 'game', 'lp.fx.json')))
    assert G['loop_seam']['judged'] and G['loop_seam']['pass'] and fx['loop'] and fx['loop_how'] == 'exact' and fx['frames'] == 12, (nm, G['loop_seam'], fx)
  assert c['world']['max_speed_m_s'] > 1 and abs(c['world']['swirl_hz'][0] * 12 / 25 - round(c['world']['swirl_hz'][0] * 12 / 25)) < 1e-3, c['world']   # whole cycles
  m, _ = particles_loop('loop_burst', PSIM)          # a one-shot burst claims no loop
  assert m['loop_check'] is None and not m['loop_exact']

@case('make_particles loop: planted faults (jump, pop out, pop in, drift, bounds, unfolded) each fail (negative)')
def _():
  needs_torch()
  gm = "gm = 1.0 + emit.get('gust', 0.0) * math.sin(2 * math.pi * emit.get('gust_cycles', 2) * (f + s / sub) / n_fr)"
  faults = {
    # the sim stops while sparks still glow: the fold cuts them off mid-loop
    'stops before it empties (pop out)': (LSIM, dict(life_s=0.3), 'pops.out'),
    # lit drops that have not reached the ground when the sim stops (an effect that does not empty out)
    'rain still falling when the sim stops (pop out)': (LRAIN, dict(life_s=0.1), 'pops.out'),
    # recording starts after a warm-up: what the warm-up emitted appears from nowhere at the first loop frame
    'warm-up kept for a folded loop (pop in)': (LSIM, dict(warm_s=0.2, patch=[('if FOLD: warm = 0.0; total', 'if FOLD: total')]), 'pops.in'),
    # gusts not a whole number of cycles per loop: the rate jumps at the seam
    'gust 1.25 cycles per loop (jump)': (LRAIN, dict(emit={'gust_cycles': 1.25}), 'series.rate'),
    # the rate creeps up through the loop and snaps back
    'emission ramps over the loop (drift)': (LSIM, dict(patch=[(gm, 'gm = 1.0 + 0.8 * (f + s / sub) / n_fr')]), 'series.rate'),
    # plume swirl not snapped to the loop: embers from different periods sway against each other
    'plume swirl off the loop period (world drift)': (LEMB, dict(patch=[('return max(1, round(hz * LOOP_T)) / LOOP_T if FOLD else hz', 'return hz')]), 'world'),
    # the sim's 5 m bounds delete sparks still in view (ortho card: depth y does not hide them)
    'bounds delete particles in view': (LSIM, dict(emit={'at': [0, 4.7, 0.4], 'dir': [0, 1, 0], 'cone_deg': 5, 'speed': 6.0}), 'pops.bounds_kill'),
    # frames not folded: the loop starts empty and ends full
    'frames not folded (jump)': (LSIM, dict(patch=[('  frames = fo\n', '  frames = frames[:n_fr]\n')]), 'series.light')}
  passed = []
  for name, (base, kw, part) in faults.items():
    m, _ = particles_loop('loop_fault', base, **kw); c = m['loop_check']
    if c['pass']: passed.append(name); continue
    a, b = (part.split('.') + [None])[:2]; got = c[a][b] if b else c[a]
    assert not got['pass'] and not m['loop_exact'], (name, part, {k: c[k] for k in ('pops', 'series', 'image', 'world')})
    if a == 'pops': assert got['particles'] > 0 and got['levels'] >= 1.0, (name, got)
  assert not passed, 'planted faults that still pass: %s' % passed

@case('make_lightning: the main channel runs from cloud to ground and is written as 3D geometry')
def _():
  needs_torch(); d = tmp('lightning')
  sp = spec_file(d, [{'id': 'tl', 'kind': 'lightning', 'maker': 'lightning', 'sim': {'grid_w': 24, 'grid_h': 48, 'eta': 6, 'field': 0.3, 'height_m': 480}, 'render': {'cell': 64}}])
  run('make_lightning.py', sp, 'tl', os.path.join(d, 'out')); B = json.load(open(os.path.join(d, 'out', 'game', 'tl_bolt.json')))
  mz = [z for s in B['segments'] if s['main'] for z in (s['a'][2], s['b'][2])]
  assert max(mz) >= 470 and min(mz) <= 2 * 480 / 48 + 1e-6, (max(mz), min(mz))
  m = json.load(open(os.path.join(d, 'out', 'fx_meta.json'))); assert m['frames'] == len(m['flash']) == 10 and max(m['flash']) == 1.0

@case('bake_gas -> atlas: a tiny fire bakes flipbook, shot, fire-physics record, then packs')
def _():
  needs_torch(); d = tmp('bake')
  sim = {'domain_m': [0.4, 0.4, 0.6], 'nx': 12, 'fps': 25, 'frames': 6, 'warm_s': 0.2, 'source': 'disc', 'bed_r': 0.08, 'fuel_rate': 6, 'jacobi': 10, 'substeps': 1}
  sp = spec_file(d, [{'id': 'tf', 'kind': 'fire', 'sim': sim, 'render': {'cell': 32}}]); o = os.path.join(d, 'out')
  run('bake_gas.py', sp, 'tf', o); m = json.load(open(os.path.join(o, 'fx_meta.json')))
  assert len(glob.glob(os.path.join(o, 'flip', '*.png'))) == 6 and len(glob.glob(os.path.join(o, 'shot', '*.png'))) == 6
  assert m['ground_cut'] and isinstance(m['physics']['pass'], bool) and m['physics']['puff_law_hz'] == round(1.5 / 0.16 ** 0.5, 2)
  run('atlas.py', o, '--loop', 2); assert os.path.exists(os.path.join(o, 'game', 'tf_atlas.webp'))

def tiny_burst(D, nx, H, **sim):
  s = {'domain_m': [D, D, H], 'nx': nx, 'fps': 25, 'frames': 14, 'warm_s': 0.0, 'source': 'point', 'src_at': [0, 0, 0.15], 'src_r': 0.2, 'fuel_rate': 30,
       'src_dT': 1200, 'T_ignite': 500, 'emit_until': 0.15, 'k_burn': 6, 'heat': 900, 'T_max': 1700, 'soot': 0.5, 'buoy': 1.4, 'jacobi': 10,
       'substeps': 1, 'max_sub': 4, 'pocket_floor': 1.0, **sim}
  return {'id': 'tx', 'kind': 'explosion', 'loop': False, 'sim': s, 'render': {'cell': 32, 'k_abs': 8, 'fire_scatter': 0.05}}

@case('bake_gas domain check: a burst in a cramped domain fails edge_leak by the smoke the boundary deleted, though its border alpha passes (negative)')
def _():
  needs_torch(); out = {}
  for tag, D, nx, H in (('roomy', 3.0, 20, 3.6), ('cramped', 1.2, 8, 1.2)):   # same 0.15 m cells
    d = tmp('bake_domain_' + tag); o = os.path.join(d, 'out'); run('bake_gas.py', spec_file(d, [tiny_burst(D, nx, H)]), 'tx', o)
    run('atlas.py', o); out[tag] = (json.load(open(os.path.join(o, 'fx_meta.json'))), json.load(open(os.path.join(o, 'atlas_gates.json'))))
  (mr, gr), (mc, gc) = out['roomy'], out['cramped']
  assert mr['domain']['judged'] and mr['domain']['pass'] and mr['domain']['lost_share'] <= 0.02 and gr['edge_leak']['pass'], (mr['domain'], gr['edge_leak'])
  assert not mc['domain']['pass'] and mc['domain']['lost_share'] > 0.2 and mc['domain']['first_over_frame'] is not None, mc['domain']
  # the sponge and the soft window hide the cut: the border alpha alone would pass, so only the domain record fails it
  assert gc['edge_leak']['value'] <= 0.03 and not gc['edge_leak']['pass'] and not gc['pass'], gc['edge_leak']
  # a burst whose source reaches the ground stands on it: its card may touch the bottom edge
  assert mr['ground_cut'] and mc['ground_cut'] and isinstance(mr['transition']['pass'], bool) and len(mr['transition']['light']) == 14

@case('bake_gas domain check: a looping plume records what left the top but is not judged on it; an airburst is not ground_cut')
def _():
  needs_torch(); d = tmp('bake_domain_loop'); o = os.path.join(d, 'out')
  e = tiny_burst(1.2, 8, 1.2, src_at=[0, 0, 0.6]); e['loop'] = True
  run('bake_gas.py', spec_file(d, [e]), 'tx', o); m = json.load(open(os.path.join(o, 'fx_meta.json')))
  assert not m['domain']['judged'] and m['domain']['pass'] and m['domain']['lost_share'] > 0.02, m['domain']
  assert not m['ground_cut'], m['ground_cut']

@case('judge_looks: every look judged on real-style footage writes a verdict per look')
def _():
  needs_torch()
  try: import open_clip
  except ImportError: raise Skip('needs open_clip')
  if os.environ.get('FX_TESTS_CLIP') != '1': raise Skip('needs CLIP ViT-L-14 weights (download); set FX_TESTS_CLIP=1 to run')
  d = tmp('looks'); rd = os.path.join(d, 'real', 'looks_motion'); os.makedirs(os.path.join(rd, 'frames')); clips = []
  for c in range(2):
    for i, f in enumerate(pan_frames(40, 4, True)): save_rgb(os.path.join(rd, 'frames', 'c%02d_%03d.jpg' % (c, i)), f)
    clips.append({'tag': 'c%02d' % c, 'title': 'File:Test street %d.webm' % c})
  json.dump({'clips': clips}, open(os.path.join(rd, 'footage.json'), 'w'))
  run('judge_looks.py', SPEC, os.path.join(d, 'real'), os.path.join(d, 'looks'), timeout=600)
  V = json.load(open(os.path.join(d, 'looks', 'looks_verdict.json')))
  assert set(V) == {'freeze', 'rewind', 'echo'} and all(len(v['clips']) == 2 and v['verdict'] in ('PASS', 'FIX') for v in V.values())

# ================================================================ runner
def run_case(fn):
  try: fn(); return 'PASS', ''
  except Skip as e: return 'SKIP', str(e)
  except KnownBug as e: return 'KNOWN-BUG', str(e)
  except Exception as e:
    import traceback
    ln = [f for f in traceback.extract_tb(e.__traceback__) if f.filename == os.path.abspath(__file__)][-1:]   # line of the failing check
    where = ('tests.py:%d ' % ln[0].lineno) if ln else ''
    return 'FAIL', where + ('' if isinstance(e, AssertionError) else type(e).__name__ + ': ') + str(e)[:500]

def main():
  t0 = time.time(); n = {'PASS': 0, 'FAIL': 0, 'SKIP': 0, 'KNOWN-BUG': 0}
  for name, fn in CASES:
    st, msg = run_case(fn); n[st] += 1
    print('%-9s %s%s' % (st, name, (': ' + msg) if msg else ''), flush=True)
  print('TESTS %s: %d pass, %d fail, %d skip, %d known-bug of %d cases (%.1f s)' % ('FAIL' if n['FAIL'] else 'PASS', n['PASS'], n['FAIL'], n['SKIP'], n['KNOWN-BUG'], len(CASES), time.time() - t0))
  return 1 if n['FAIL'] else 0

# pytest: one test per case
def _make(fn):
  def t():
    import pytest
    try: fn()
    except Skip as e: pytest.skip(str(e))
    except KnownBug as e: pytest.xfail(str(e))
  return t
for _i, (_name, _fn) in enumerate(CASES): globals()['test_%02d_%s' % (_i, re.sub(r'\W+', '_', _name.lower())[:60].strip('_'))] = _make(_fn)

if __name__ == '__main__': sys.exit(main())
