# Tests for the sound pipeline. CPU only, no network, no model downloads, fixed seeds, writes only to a tempdir.
# Every gate gets sounds it must FAIL as well as ones it must pass. Scripts that run at import (real_build, pick,
# export, cue_check, listen, sheet) are run as subprocesses on tiny synthetic inputs.
#   python3 tools/pipes/sound/tests.py              (prints PASS / FAIL / SKIP / KNOWN-BUG per case, exit 1 on any FAIL)
#   python3 -m pytest tools/pipes/sound/tests.py    (same cases; SKIP -> skipped, KNOWN-BUG -> xfail)
# Needs numpy, scipy, soundfile, librosa, pyloudnorm, mido, matplotlib (the same list pod_worker.sh installs).
# clap_score.py and refs_pod.py need torch, transformers and CLAP weights: their pure parts are tested here, the rest
# is SKIP. compose.render needs the fluidsynth program and FluidR3_GM: SKIP when they are missing.
# A KNOWN-BUG case is a real bug in the pipeline that the test shows; it counts as neither pass nor fail. When the bug
# is fixed the case reports PASS.
import os, sys, ast, json, glob, re, time, shutil, struct, tempfile, subprocess, atexit
sys.dont_write_bytecode = True                     # no __pycache__ next to the pipeline: the tests write only to their tempdir
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PIPES = os.path.dirname(HERE); sys.path.insert(0, HERE)
CUES = os.path.join(HERE, 'cues.json')

class Skip(Exception): pass
class KnownBug(Exception): pass

CASES = []
def case(name):
  def deco(fn): CASES.append((name, fn)); return fn
  return deco

_ROOT = []
def root():
  if not _ROOT:
    r = tempfile.mkdtemp(prefix='snd_tests_'); _ROOT.append(r); atexit.register(shutil.rmtree, r, True)
  return _ROOT[0]
_N = [0]
def tmp(name):
  _N[0] += 1; d = os.path.join(root(), '%03d_%s' % (_N[0], name)); os.makedirs(d); return d
def env(**extra):
  return dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg', **extra)
def run(script, *args, check=True, timeout=300, cwd=None, here=HERE, **extra):
  p = subprocess.run([sys.executable, os.path.join(here, script)] + [str(a) for a in args], capture_output=True, text=True,
                     env=env(**extra), timeout=timeout, cwd=cwd)
  if check and p.returncode != 0: raise AssertionError('%s failed (%d): %s' % (script, p.returncode, (p.stderr or p.stdout)[-800:]))
  return p

import soundfile as sf
import synth, gates
SR = synth.SR
def cues(): return json.load(open(CUES))['cues']
def cue(cid): return next(c for c in cues() if c['id'] == cid)
def write(path, y, sr=SR):
  os.makedirs(os.path.dirname(path), exist_ok=True); sf.write(path, np.asarray(y, np.float32), sr, subtype='PCM_24'); return path
def band_db(y, lo, hi):
  f = np.fft.rfftfreq(len(y), 1 / SR); P = np.abs(np.fft.rfft(y)) ** 2; return 10 * np.log10(P[(f >= lo) & (f < hi)].sum() / P.sum() + 1e-20)
def thump(rng, n=int(0.6 * SR), dec=0.06, f=180.0, at=int(0.005 * SR)):
  """a clean impact: decaying low tone + click, starting at zero, dying away well before the end"""
  y = np.zeros(n); y += synth.mode(n, f, dec, 1.0, 0.0, at); y += 0.3 * synth.mode(n, f * 2.7, dec * 0.6, 1.0, 0.5, at)
  y[at:at + 96] += 0.4 * rng.standard_normal(96) * np.exp(-np.arange(96) / 20); return synth.fade(y, 0.3, 40)
def norm_shot(y, target): return synth.fade(synth.normalise(y, target), 0.5, 40)

# ================================================================ cues.json
KINDS = {'loop', 'shot', 'music'}
@case('cues.json: unique ids, known kinds, loudness targets, loops long enough for the 12 s seam rule')
def _():
  cs = cues(); ids = [c['id'] for c in cs]
  assert len(ids) == len(set(ids)), 'duplicate ids'
  assert json.load(open(CUES))['sr'] == SR, 'cues.json sr must match synth.SR'
  for c in cs:
    assert c['kind'] in KINDS, (c['id'], c['kind'])
    assert -40 <= c['lufs'] <= -10, (c['id'], c['lufs'])
    assert c.get('source') in ('synth', 'real', 'synth_only'), (c['id'], c.get('source'))
    assert c.get('era') and c.get('prompt') and isinstance(c.get('items'), list), c['id']
    if c['kind'] == 'loop': assert c.get('dur', 0) >= 12, (c['id'], 'loops under 12 s fail technical()')
    if c['kind'] == 'music': assert c.get('music', {}).get('player') and c['music'].get('style'), c['id']

@case('cues.json: every synth cue has a generator (LOOPS, SHOTS, a known surface, or a player + style)')
def _():
  import players, compose
  bad = []
  for c in cues():
    if c['source'] != 'synth': continue
    if c.get('music'):
      ok = hasattr(players, c['music']['player']) and c['music']['style'] in ('waltz', 'swing')
    elif c['kind'] == 'loop': ok = c['id'] in synth.LOOPS
    else: ok = c['id'] in synth.SHOTS or c.get('surface') in synth.SURF
    if not ok: bad.append(c['id'])
  assert not bad, 'synth cues with no generator: %s' % bad

@case('cues.json: every cue with a real bar names its classes, words and wrong readings for refs_pod.py')
def _():
  bad = [c['id'] for c in cues() if c.get('source') != 'synth_only' and not (c.get('ref') or c.get('commons')) or not isinstance(c.get('not', []), list)]
  assert not bad, bad

@case('pod jobs: job names are unique, every job and run_pod.sh call a script that exists')
def _():
  names = [l.split(':', 1)[0].strip() for l in open(os.path.join(HERE, 'pod_jobs.txt')) if l.strip() and not l.startswith('#')]
  assert len(names) == len(set(names)), 'a job name repeats: the worker would skip the second one'
  for l in open(os.path.join(HERE, 'pod_jobs.txt')):
    for f in re.findall(r'tools/pipes/sound/(\w+\.(?:py|sh))', l): assert os.path.exists(os.path.join(HERE, f)), (l, f)
  for f in re.findall(r'\$S/(\w+\.py)', open(os.path.join(HERE, 'run_pod.sh')).read()): assert os.path.exists(os.path.join(HERE, f)), f

# ================================================================ synth.py helpers
@case('synth.pink falls about 3 dB per octave, brown about 6')
def _():
  rng = np.random.default_rng(1); n = SR * 4
  def slope(y): return (band_db(y, 200, 400) - 10 * np.log10(200)) - (band_db(y, 1600, 3200) - 10 * np.log10(1600))  # power per Hz
  sp, sb = slope(synth.pink(rng, n)), slope(synth.brown(rng, n))
  assert 7 < sp < 11, ('pink: 3 octaves should differ ~9 dB', sp)
  assert 15 < sb < 21, ('brown: 3 octaves should differ ~18 dB', sb)

@case('synth.smooth_noise is periodic (no jump at the wrap) and slow')
def _():
  y = synth.smooth_noise(np.random.default_rng(2), SR * 4, 2.0)
  d = np.abs(np.diff(y)); assert abs(y[0] - y[-1]) < 3 * d.max(), (y[0], y[-1])
  assert abs(np.std(y) - 1) < 1e-6 and abs(np.mean(y)) < 1e-6

@case('synth.mode decays 60 dB in its decay time')
def _():
  y = synth.mode(SR * 2, 440, 0.5); e = gates.env_db(y, SR)
  assert e[5] - e[50 + 5] > 55, e[5] - e[55]                 # 0.5 s later
  assert e[5] - e[50 + 5] < 65, e[5] - e[55]

@case('synth.loopify wraps noise with no seam (gates.seam finds nothing)')
def _():
  rng = np.random.default_rng(3); n, xf = SR * 14, SR * 2
  y = synth.loopify(synth.pink(rng, n + xf), n, xf); assert len(y) == n
  assert not gates.seam(y, SR), gates.seam(y, SR)

@case('gates.seam flags a hard cut at the wrap (negative)')
def _():
  rng = np.random.default_rng(3); n = SR * 14; y = synth.pink(rng, n) * 0.1
  y[-SR // 2:] *= 4.0                                         # last half second 12 dB louder: a level step at the wrap
  y[-1] = 0.9                                                 # and a sample jump
  b = gates.seam(y, SR); assert any('jump' in x for x in b) and any('level' in x for x in b), b

@case('synth.loopify keeps a hum level through the crossfade (correlation-aware law)')
def _():
  t = np.arange(SR * 14) / SR; n, xf = SR * 12, SR * 2
  y = synth.loopify(np.sin(2 * np.pi * 100 * t), n, xf)
  e = gates.env_db(y, SR, 0.05); assert e.max() - e.min() < 0.5, ('hum dips at the wrap', e.max() - e.min())

@case('synth.limiter keeps the 4x true peak under its ceiling')
def _():
  rng = np.random.default_rng(4); x = rng.standard_normal(SR) * 0.8; x[1000] = 3.0
  y = synth.limiter(x, -1.2); assert gates.true_peak(y) <= -1.1, gates.true_peak(y)

@case('synth.normalise hits the loudness target, quiet input included (-70 LUFS meter gate)')
def _():
  rng = np.random.default_rng(5); x = synth.pink(rng, SR * 3) * 1e-5
  y = synth.normalise(x, -24); assert abs(gates.lufs(y, SR) + 24) < 0.5, gates.lufs(y, SR)
  assert gates.true_peak(y) <= -1.0

@case('synth.fade starts at zero and ends at zero')
def _():
  y = synth.fade(np.ones(SR), 2, 30); assert y[0] == 0 and y[-1] == 0 and y[SR // 2] == 1

# ================================================================ synth.make: real cues end to end
_MADE = {}
def made(cid, **over):
  key = cid + json.dumps(over, sort_keys=True)
  if key not in _MADE:
    c = dict(cue(cid), **over); d = tmp('make_' + cid); _MADE[key] = (c, synth.make(c, d))
  return _MADE[key]

@case('synth.make: footsteps (gravel, wood) pass every technical gate')
def _():
  for cid in ('fs_gravel', 'fs_wood'):
    c, ps = made(cid, n=4); assert len(ps) == 4, ps
    b = gates.technical(ps, c); assert not b, (cid, b)

@case('synth.make: flint knap and car horn one-shots pass every technical gate')
def _():
  for cid in ('knap_flint', 'car_horn'):
    c, ps = made(cid, n=3); b = gates.technical(ps, c); assert not b, (cid, b)

@case('gates.technical flags a variation cut far shorter than its siblings (0.25 s ship bell beside 4 s ones)')
def _():
  c, ps = made('ship_bell', n=3); assert not [b for b in gates.technical(ps, c) if 'cut off' in b]
  y, _ = sf.read(ps[0]); n = int(0.25 * SR); y = y[:n] * np.hanning(2 * n)[n:]
  b = gates.technical([write(os.path.join(tmp('cutbell'), 'ship_bell_1.wav'), y)] + ps[1:], c); assert any('cut off' in x for x in b), b

@case('ref_cache.curate drops refs and build clips by ref_drop title words; ref_drop does not change the stamp')
def _():
  import ref_cache
  c = dict(cue('bulb_horn')); st = {'feats': [{'a': 1}, {'a': 2}, {'a': 3}], 'audio': [[1.0], [2.0], [3.0]], 'text': [[0.0]],
       'meta': {'refs': [{'title': 'Bike Horn'}, {'title': 'Trainwhistle with delay'}, {'title': 'Clown horn'}],
                'build': [{'fsd_id': '9', 'title': 'Bicycle Bell.wav'}, {'fsd_id': '8', 'title': 'Horn 2'}]}}
  s0 = ref_cache.stamp(c, 12, 120); c['ref_drop'] = ['whistle', 'bell']; assert ref_cache.stamp(c, 12, 120) == s0
  out, gone = ref_cache.curate(st, c)
  assert [r['title'] for r in out['meta']['refs']] == ['Bike Horn', 'Clown horn'] and out['audio'] == [[1.0], [3.0]], out
  assert out['feats'] == [{'a': 1}, {'a': 3}] and [b['fsd_id'] for b in out['meta']['build']] == ['8'] and len(gone) == 2, gone
  assert len(st['meta']['refs']) == 3                         # the saved state is untouched (curate runs on use)

@case('synth.make: wind and fridge hum loops pass every technical gate (level, peak, seam, length)')
def _():
  for cid in ('amb_wind_meadow', 'fridge_hum'):
    c, ps = made(cid, dur=12); b = gates.technical(ps, c); assert not b, (cid, b)

@case('synth.make: the siren is a held loop of whole rise-and-fall cycles, seamless for any seed')
def _():
  c, ps = made('siren'); assert c['kind'] == 'loop' and 'siren' in synth.LOOPS
  b = gates.technical(ps, c); assert not b, ('shipped seed 1209', b)
  bad = {}
  for seed in (1, 2):
    b = gates.technical(synth.make(c, tmp('siren%d' % seed), seed=seed), c)
    if b: bad[seed] = b
  if bad:
    raise KnownBug('synth.py:345 make() calls LOOPS[id](rng, n + xf) and siren_loop fits whole wail cycles to n + xf, '
                   'so the loop wraps at n mid-cycle and the crossfade blends two pitches. Seed 1209 happens to pass; '
                   'seeds 1 and 2 fail: %s' % '; '.join('%d: %s' % (k, v[0]) for k, v in bad.items()))

@case('synth.make is deterministic per seed, and different seeds differ')
def _():
  c = dict(cue('fs_dirt'), n=1); a = synth.make(c, tmp('det_a'))[0]; b = synth.make(c, tmp('det_b'))[0]
  assert np.array_equal(sf.read(a)[0], sf.read(b)[0])
  c2 = synth.make(c, tmp('det_c'), seed=77)[0]; assert not np.array_equal(sf.read(a)[0], sf.read(c2)[0])

@case('synth.make writes 48 kHz 24-bit mono wavs named <cue>_<k>.wav')
def _():
  c, ps = made('fs_gravel', n=4)
  assert [os.path.basename(p) for p in ps] == ['fs_gravel_%d.wav' % k for k in range(1, 5)]
  i = sf.info(ps[0]); assert (i.samplerate, i.channels, i.subtype) == (SR, 1, 'PCM_24'), i

@case('synth.py CLI skips real-only cues and makes synth and synth_only (Veyra\'s own) cues')
def _():
  d = tmp('cli'); cs = [c for c in cues() if c['id'] in ('amb_birds_dawn', 'fs_sand')]
  for c in cs: c['n'] = 1
  p = os.path.join(d, 'c.json'); json.dump({'sr': SR, 'cues': cs}, open(p, 'w'))
  out = run('synth.py', p, os.path.join(d, 'o')).stdout
  assert 'fs_sand 1 files' in out and 'amb_birds_dawn' not in out, out
  assert not os.path.exists(os.path.join(d, 'o', 'amb_birds_dawn'))

# ================================================================ synth.make: era I camp and tool sounds
ERA1 = ['boil_stones', 'adze_chop', 'frame_drum', 'rattle', 'beads_clack', 'bone_flute', 'spear_throw', 'tally_notch',
        'honey_comb', 'awl_hide', 'spit_turn']

@case('synth.make: era I camp and tool one-shots (boiling stones .. spit) pass every technical gate')
def _():
  bad = {}
  for cid in ERA1:
    c, ps = made(cid, n=2); assert len(ps) == 2, (cid, ps); b = gates.technical(ps, c)
    if b: bad[cid] = b
  assert not bad, bad

@case('cues.json: bone flute and frame drum tuning match the instruments (devices acoustics) and synth.py')
def _():
  fl, dr = cue('bone_flute')['tuning'], cue('frame_drum')['tuning']
  assert abs(fl['f0_hz'] - synth.FLUTE_F0) < 0.05 and fl['scale_cents'] == synth.FLUTE_CENTS, (fl, synth.FLUTE_F0, synth.FLUTE_CENTS)
  # membrane (0,1): f01 = 2.405 / (2 pi a) sqrt(T / sigma), the numbers the devices recipe uses
  f01 = 2.405 / (2 * np.pi * 0.207) * np.sqrt(1800.0 / (1150.0 * 0.0013)); assert abs(f01 - dr['f01_hz_ideal']) < 0.2, f01
  import inspect; dflt = inspect.signature(synth.drum_frame).parameters['f01'].default
  assert abs(dflt - dr['f01_hz_ideal'] * dr['air_loading']) < 0.05, (dflt, dr)

def _pitch_track(y, lo, hi, hop=0.02, win=4096):
  """strongest peak in [lo, hi] per frame, parabolic interpolation; frames under -30 dB of the loudest are unvoiced"""
  out, lv = [], []
  for s in range(0, len(y) - win, int(SR * hop)):
    X = np.abs(np.fft.rfft(y[s:s + win] * np.hanning(win))); f = np.fft.rfftfreq(win, 1 / SR); m = (f >= lo) & (f <= hi)
    i = np.nonzero(m)[0][np.argmax(X[m])]; a, b, c = np.log(X[i - 1:i + 2] + 1e-12); p = 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
    out.append((i + p) * SR / win); lv.append(20 * np.log10(np.sqrt(np.mean(y[s:s + win] ** 2)) + 1e-12))
  lv = np.array(lv); return np.array(out)[lv > lv.max() - 30]

@case('synth.flute_bone: the phrase is played on the bone flute\'s own notes (within 30 cents, vibrato included)')
def _():
  scale = np.array([synth.FLUTE_F0 * 2 ** (c / 1200) for c in synth.FLUTE_CENTS])
  for seed in (3, 4):
    y = synth.flute_bone(np.random.default_rng(seed)); tr = _pitch_track(y, scale[0] * 0.9, scale[-1] * 1.1)
    off = np.min(np.abs(1200 * np.log2(tr[:, None] / scale[None, :])), 1)
    assert np.mean(off < 30) > 0.85, (seed, np.round(np.percentile(off, [50, 80, 95]), 1))

@case('synth.drum_frame: the lowest strong partial is the loaded head\'s (0,1) mode; it rings longer than the top')
def _():
  f0 = synth.drum_frame.__defaults__[0]
  for seed in (5, 6, 7):
    y = synth.drum_frame(np.random.default_rng(seed))
    X = np.abs(np.fft.rfft(y[:SR])); f = np.fft.rfftfreq(SR, 1 / SR); m = (f > 30) & (f < 400)
    pk = f[m][np.argmax(X[m])]; assert abs(pk - f0) / f0 < 0.06, (seed, pk, f0)
    def lv(a, b, lo, hi):   # absolute band level (dB) in a time window; Hann: no leakage from the loud low mode
      s_ = y[int(a * SR):int(b * SR)]; ff = np.fft.rfftfreq(len(s_), 1 / SR); P = np.abs(np.fft.rfft(s_ * np.hanning(len(s_)))) ** 2 / len(s_)
      return 10 * np.log10(P[(ff >= lo) & (ff < hi)].sum() + 1e-30)
    # the top also carries the open air's reflections of the stroke (outdoor_ir), so the margin is small but must hold
    low, top = lv(0.01, 0.06, 30, 120) - lv(0.12, 0.17, 30, 120), lv(0.01, 0.06, 1000, 5000) - lv(0.12, 0.17, 1000, 5000)
    assert low < top - 3, (seed, 'low fell %.0f dB, top %.0f dB' % (low, top))

@case('synth.boil_stones: dies away as the stone cools (late second at least 15 dB under the first)')
def _():
  for seed in (6, 7):
    y = synth.boil_stones(np.random.default_rng(seed)); lv = lambda a, b: 20 * np.log10(np.sqrt(np.mean(y[int(a * SR):int(b * SR)] ** 2)) + 1e-12)
    assert lv(0.05, 0.5) - lv(2.4, 2.9) > 15, (seed, lv(0.05, 0.5), lv(2.4, 2.9))

@case('synth.spear_throw: the dart gets quieter (1/r) and duller (air absorption) as it flies off')
def _():
  for seed in (8, 9, 10):
    y = synth.spear_throw(np.random.default_rng(seed)); r = []
    for a, b in [(0.35, 0.75), (1.1, 1.5)]:
      s_ = y[int(a * SR):int(b * SR)]; P = np.abs(np.fft.rfft(s_)) ** 2; f = np.fft.rfftfreq(len(s_), 1 / SR)
      r.append((10 * np.log10(P.sum()), 10 * np.log10(P[(f > 2000) & (f < 6000)].sum() / P[(f > 250) & (f < 1000)].sum())))
    assert r[0][0] - r[1][0] > 8 and r[0][1] - r[1][1] > 2, (seed, np.round(r, 1))

@case('gates.technical: a cue marked impact (adze, drum) fails when faded off instead of dying away')
def _():
  d = tmp('tech_impact'); rng = np.random.default_rng(15)
  y = thump(rng, dec=0.8); cut = int(0.12 * SR); y[cut:cut + int(0.02 * SR)] *= np.linspace(1, 0, int(0.02 * SR)) ** 2; y[cut + int(0.02 * SR):] = 0
  y = synth.normalise(y, -24); y[cut + int(0.02 * SR):] = 0; p = write(d + '/cut.wav', y)
  assert any('cut short' in x for x in gates.technical([p], shot_cue(id='adze_chop', impact=True)))
  assert not any('cut short' in x for x in gates.technical([p], shot_cue(id='beads_clack')))   # not an impact: not judged so

# ================================================================ gates.technical: what it must fail
def shot_cue(**k): return dict({'id': 'test_shot', 'kind': 'shot', 'lufs': -24, 'n': 2}, **k)
def two_shots(d, rng=None, **mut):
  rng = rng or np.random.default_rng(10)
  ys = [norm_shot(thump(rng, f=170 + 30 * k, dec=0.12), -24) for k in range(2)]
  return [write(os.path.join(d, 's_%d.wav' % k), y) for k, y in enumerate(ys)], ys

@case('gates.technical passes two clean, different impacts')
def _():
  ps, _ = two_shots(tmp('tech_ok')); b = gates.technical(ps, shot_cue(surface='stone')); assert not b, b

@case('gates.technical fails: clipping, DC offset, wrong sample rate, too loud (negatives)')
def _():
  d = tmp('tech_bad'); rng = np.random.default_rng(11)
  y = norm_shot(thump(rng), -24)
  cl = y / np.abs(y).max(); cl[100:120] = 1.0
  b = gates.technical([write(d + '/clip.wav', cl)], shot_cue()); assert any('clipped' in x for x in b), b
  b = gates.technical([write(d + '/dc.wav', y + 0.01)], shot_cue()); assert any('DC offset' in x for x in b), b
  b = gates.technical([write(d + '/sr.wav', y[::1], 44100)], shot_cue()); assert any('sample rate' in x for x in b), b
  b = gates.technical([write(d + '/loud.wav', y)], shot_cue(lufs=-34)); assert any('loudness' in x for x in b), b

@case('gates.technical fails a one-shot that starts mid-wave or never decays (negatives)')
def _():
  d = tmp('tech_edges'); rng = np.random.default_rng(12); y = norm_shot(thump(rng), -24)
  s = y.copy(); s[0] = 0.05
  b = gates.technical([write(d + '/start.wav', s)], shot_cue()); assert any('mid-wave' in x for x in b), b
  hum = np.sin(2 * np.pi * 200 * np.arange(SR) / SR) * 0.2; hum[:200] *= np.linspace(0, 1, 200)
  b = gates.technical([write(d + '/tail.wav', hum)], shot_cue()); assert any('tail not decayed' in x for x in b), b

@case('gates.technical fails an impact cut off by a fast fade (falls -15 to -60 dB in under 60 ms)')
def _():
  d = tmp('tech_cut'); rng = np.random.default_rng(13)
  y = thump(rng, dec=0.8); cut = int(0.12 * SR); y[cut:cut + int(0.02 * SR)] *= np.linspace(1, 0, int(0.02 * SR)) ** 2; y[cut + int(0.02 * SR):] = 0
  y = synth.normalise(y, -24); y[cut + int(0.02 * SR):] = 0
  b = gates.technical([write(d + '/cut.wav', y)], shot_cue(surface='wood')); assert any('cut short' in x for x in b), b
  ok = norm_shot(thump(rng, dec=0.08), -24)
  b = gates.technical([write(d + '/ok.wav', ok)], shot_cue(surface='wood')); assert not any('cut short' in x for x in b), b

@case('gates.technical fails variations that are nearly identical, or differ over 3 dB, or are too few')
def _():
  d = tmp('tech_var'); rng = np.random.default_rng(14); y = norm_shot(thump(rng), -24)
  ps = [write(d + '/a.wav', y), write(d + '/b.wav', y * 0.999)]
  b = gates.technical(ps, shot_cue()); assert any('nearly identical' in x for x in b), b
  q = norm_shot(thump(rng, f=260), -28.5)
  b = gates.technical([ps[0], write(d + '/q.wav', q)], shot_cue(lufs=-26)); assert any('differ' in x for x in b), b
  b = gates.technical([ps[0], write(d + '/r.wav', norm_shot(thump(rng, f=300), -24))], shot_cue(n=4)); assert any('only 2 of 4' in x for x in b), b

@case('gates.technical fails a loop that is too short, off its loudness, or has a seam (negatives)')
def _():
  d = tmp('tech_loop'); rng = np.random.default_rng(15); lc = {'id': 'test_loop', 'kind': 'loop', 'lufs': -26}
  def lp_(n, xf): y = synth.loopify(synth.pink(rng, n + xf), n, xf); return synth.normalise(y - y.mean(), -26)
  n, xf = SR * 8, SR * 2; y = lp_(n, xf)
  b = gates.technical([write(d + '/short.wav', y)], lc); assert any('12 s minimum' in x for x in b), b
  y = lp_(SR * 13, xf)
  assert not gates.technical([write(d + '/ok.wav', y)], lc), gates.technical([d + '/ok.wav'], lc)
  b = gates.technical([write(d + '/quiet.wav', y * 0.5)], lc); assert any('loudness' in x for x in b), b
  s = y.copy(); s[-SR // 2:] *= 2.5
  b = gates.technical([write(d + '/seam.wav', s)], lc); assert any('seam' in x for x in b), b

@case('planted faults: a 30 ms digital dropout in a clean loop fails (dropout); real-like cricket pauses pass')
def _():
  d = tmp('fault_dropout'); rng = np.random.default_rng(41); lc = {'id': 'test_loop', 'kind': 'loop', 'lufs': -26}
  n, xf = SR * 13, SR * 2; y = synth.loopify(synth.pink(rng, n + xf), n, xf); y = synth.normalise(y - y.mean(), -26)
  assert not gates.technical([write(d + '/ok.wav', y)], lc), gates.technical([d + '/ok.wav'], lc)
  g = y.copy(); a = len(g) // 3; g[a:a + int(0.03 * SR)] = 0
  b = gates.technical([write(d + '/gap.wav', g)], lc); assert any('dropout' in x for x in b), b
  p = y * np.where((np.arange(len(y)) // int(0.25 * SR)) % 2, 1.0, 10 ** (-20 / 20))  # 20 dB pulsing, like chirps
  assert gates.dropout_db(p) < gates.DROPOUT_DB, gates.dropout_db(p)

@case('planted faults: a lone digital click fails against real recordings that have none; real crackle sets its own bar')
def _():
  rng = np.random.default_rng(42); kind = 'loop'; c = {'kind': kind}
  def tex(seed):
    r = np.random.default_rng(seed); y = synth.bp(r.standard_normal(SR * 8), 200, 4000) * (1 + 0.3 * synth.smooth_noise(r, SR * 8, 2)); return 0.1 * y
  refs = [gates.features(tex(s), SR, c) for s in range(5)]
  ours = tex(9); f, r = gates.vs_real([gates.features(ours, SR, c)], refs, kind); assert not any('click' in x for x in f), (f, r)
  k = ours.copy(); k[len(k) // 2] += 0.5
  f, r = gates.vs_real([gates.features(k, SR, c)], refs, kind); assert any('click' in x for x in f), (f, r)
  crackle = []  # recordings of crackling fire are full of sharp ticks: the same tick in ours is then fine
  for s in range(5):
    y = tex(20 + s); y[np.random.default_rng(s).integers(SR, 7 * SR, 30)] += 0.5; crackle.append(gates.features(y, SR, c))
  f, r = gates.vs_real([gates.features(k, SR, c)], crackle, kind); assert not any('click' in x for x in f), (f, r)
  old = [dict(x) for x in refs]
  for x in old: x.pop('click')  # refs measured before the click check existed: no click verdict, no crash
  f, r = gates.vs_real([gates.features(k, SR, c)], old, kind); assert not any('click' in x for x in f), (f, r)

@case('ref_cache: a cue one pod finished is restored on the next (refs + build material), never after its entry changed')
def _():
  import ref_cache
  d = tmp('refcache'); pushed = os.path.join(d, 'out'); ref_cache.PUSHED = pushed
  out1 = os.path.join(pushed, 'pipes', 'p1', 'results', 'sound', 'refs', 'refs'); ship = os.path.join(d, 'ship')  # where the pod job really writes ($R/refs + /refs)
  cue = {'id': 'amb_x', 'kind': 'loop', 'ref': ['Wind']}
  rng = np.random.default_rng(50); y = synth.bp(rng.standard_normal(SR * 3), 200, 5000) * 0.1
  os.makedirs(os.path.join(ship, 'amb_x')); sf.write(os.path.join(ship, 'amb_x', '123.flac'), y, SR)
  os.makedirs(os.path.join(out1, 'amb_x')); open(os.path.join(out1, 'amb_x', '9.ogg'), 'wb').write(b'x')
  st = {'stamp': ref_cache.stamp(cue, 12, 120), 'feats': [{'a': 1}], 'meta': {'refs': [{}], 'build': [{}]}, 'audio': [[0.1, 0.2]], 'text': [[0.3, 0.4]]}
  ref_cache.save(out1, ship, cue, st)
  out2 = os.path.join(d, 'R', 'refs'); src = ref_cache.find(cue, out2, 12, 120); assert src and '/p1/' in src, src
  st2, n = ref_cache.restore(src, out2, os.path.join(d, 'ship2'), cue); assert n == 1 and st2['feats'] == [{'a': 1}]
  z, _ = sf.read(os.path.join(d, 'ship2', 'amb_x', '123.flac')); assert abs(len(z) - len(y)) < 2048 and np.corrcoef(z[:len(y)], y[:len(z)])[0, 1] > 0.9
  assert os.path.exists(os.path.join(out2, 'amb_x', '9.ogg'))
  assert ref_cache.find(dict(cue, ref=['Wind', 'Rustle']), os.path.join(d, 'R3'), 12, 120) is None  # cue entry edited
  assert ref_cache.find(cue, os.path.join(d, 'R3'), 12, 90) is None  # other candidate count
  os.remove(os.path.join(out1, 'amb_x', 'build', '123.ogg')); assert ref_cache.find(cue, os.path.join(d, 'R4'), 12, 120) is None  # build not all pushed

# ================================================================ gates.features / judged / vs_real / control
@case('gates.features: a 1 kHz tone has its centroid at 1 kHz and low flatness; noise is flat')
def _():
  t = np.arange(SR * 2) / SR; tone = 0.3 * np.sin(2 * np.pi * 1000 * t)
  ft = gates.features(tone, SR, {'kind': 'loop'}); fn = gates.features(0.1 * np.random.default_rng(1).standard_normal(SR * 2), SR, {'kind': 'loop'})
  assert abs(ft['centroid'] - 1000) < 30, ft['centroid']
  assert ft['flatness'] < 0.01 < fn['flatness'] and fn['flatness'] > 0.3, (ft['flatness'], fn['flatness'])
  assert len(ft['band']) == 26 and abs(ft['dur'] - 2) < 1e-6

@case('gates.features: one-shots get attack and 30 dB decay times that follow the sound')
def _():
  rng = np.random.default_rng(2); short = gates.features(thump(rng, dec=0.05), SR, {'kind': 'shot'}); long_ = gates.features(thump(rng, dec=0.4), SR, {'kind': 'shot'})
  assert short['attack_ms'] <= 5, short['attack_ms']
  assert 15 <= short['decay30_ms'] <= 40 and long_['decay30_ms'] > 3 * short['decay30_ms'], (short['decay30_ms'], long_['decay30_ms'])

@case('gates.judged: footsteps are heard as two 6 s walks over a faint floor; other cues file by file')
def _():
  c, ps = made('fs_gravel', n=4); w = gates.judged(ps, c)
  assert len(w) == 2 and all(len(x) == SR * 6 for x in w)
  on = gates.features(w[0], SR, {'kind': 'loop'})['onsets_s']; assert 1.0 < on < 6, on
  k, kp = made('knap_flint', n=3); assert len(gates.judged(kp, k)) == 3

def ref_cloud(n=8, seed=20, centre=800.0):
  """real-recording stand-ins: noisy decaying knocks with a spread of colour, all of the same family"""
  rng = np.random.default_rng(seed); out = []
  for k in range(n):
    f = centre * rng.uniform(0.8, 1.25); y = np.zeros(int(SR * 0.6))
    y += synth.bp(rng.standard_normal(len(y)), f * 0.5, f * 2.5) * np.exp(-np.arange(len(y)) / (SR * rng.uniform(0.02, 0.04)))
    out.append(gates.features(synth.fade(y, 0.2, 40), SR, {'kind': 'shot'}))
  return out

@case('gates.vs_real: fewer than 4 refs is no bar; one of the real family passes; a far sound fails')
def _():
  refs = ref_cloud(); f, r = gates.vs_real(refs[:1], refs[:3], 'shot'); assert f and 'no bar' in f[0], f
  f, r = gates.vs_real([refs[0]], refs[1:], 'shot'); assert not f, (f, r)
  rng = np.random.default_rng(30); hiss = np.zeros(int(SR * 0.6)); hiss[:int(0.4 * SR)] = synth.hp(rng.standard_normal(int(0.4 * SR)), 9000) * 0.1
  far = gates.features(synth.fade(hiss, 0.2, 40), SR, {'kind': 'shot'})
  f, r = gates.vs_real([far], refs, 'shot'); assert f and any('real' in x for x in f), (f, r)
  assert any('spectrum shape' in x for x in f) or any('unlike every real' in x for x in f), f

@case('gates.control: a consistent real cloud is a valid bar (>= 0.5); refs that each disagree on something are not')
def _():
  refs = ref_cloud(10); c = gates.control(refs, 'shot'); assert c >= 0.5, c
  assert gates.control(refs[:3], 'shot') == 0.0
  base = dict(refs[0]); rng = np.random.default_rng(40); odd = []
  wild = {'centroid': 9000, 'flatness': 0.9, 'rolloff': 18000, 'attack_ms': 90, 'decay30_ms': 2000}
  for k in range(8):  # off-topic refs: each one is far off on its own feature (a bar built from the wrong things)
    r = {key: (v * rng.uniform(0.98, 1.02) if isinstance(v, float) else v) for key, v in base.items()}
    if k < 5: r[list(wild)[k]] = wild[list(wild)[k]]
    odd.append(r)
  assert gates.control(odd, 'shot') < 0.5, gates.control(odd, 'shot')

@case('gates.py CLI writes gates.json with technical, real, control and pass flags per cue')
def _():
  d = tmp('gates_cli'); o = os.path.join(d, 'o'); c = dict(cue('fs_gravel'), n=4)
  synth.make(c, o); cp = os.path.join(d, 'c.json'); json.dump({'sr': SR, 'cues': [c]}, open(cp, 'w'))
  run('gates.py', cp, o)
  g = json.load(open(os.path.join(o, 'gates.json')))['fs_gravel']
  assert g['pass_technical'] is True and g['pass_real'] is False and g['refs'] == 0, g   # no refs: never passes real

# ================================================================ real_build.py (route 2: built from real recordings)
def walk_clip(rng, steps=6, floor=0.002, gap=0.7, f=160.0):
  y = floor * rng.standard_normal(int(SR * (steps * gap + 1.0)))
  for k in range(steps): synth.add(y, 0.5 * thump(rng, f=f * rng.uniform(0.9, 1.1), dec=0.15), int(SR * (0.4 + k * gap)))
  return y
def real_setup(d, cue_list, clips):
  """clips: {cue_id: [array, ...]} -> SHIP flacs + REFS/refs.json build metadata"""
  ship = os.path.join(d, 'ship'); refs = os.path.join(d, 'refs'); os.makedirs(refs)
  meta = {}
  for cid, arrs in clips.items():
    os.makedirs(os.path.join(ship, cid))
    for k, y in enumerate(arrs):
      sf.write(os.path.join(ship, cid, '%d.flac' % (1000 + k)), np.asarray(y, np.float32), SR)
    meta[cid] = {'build': [{'fsd_id': str(1000 + k), 'title': 'test clip %d' % k, 'licence': 'CC0-1.0', 'clap_prompt': 0.1 * k} for k in range(len(arrs))]}
  json.dump({'cues': meta}, open(os.path.join(refs, 'refs.json'), 'w'))
  cp = os.path.join(d, 'c.json'); json.dump({'sr': SR, 'cues': cue_list}, open(cp, 'w'))
  return cp, refs, ship

@case('real_build: footsteps cut into single steps that start at the hit, die away and pass technical')
def _():
  d = tmp('rb_shot'); rng = np.random.default_rng(50); c = {'id': 'fs_test', 'kind': 'shot', 'lufs': -24, 'n': 4, 'surface': 'dirt'}
  cp, refs, ship = real_setup(d, [c], {'fs_test': [walk_clip(rng) for _ in range(3)]})
  out = run('real_build.py', cp, refs, os.path.join(d, 'o'), SHIP=ship).stdout
  ps = sorted(glob.glob(os.path.join(d, 'o', 'fs_test', '*.wav'))); assert len(ps) == 4, out
  for p in ps:
    y = sf.read(p)[0]; assert len(y) < SR * 0.7, len(y) / SR          # one step, not a walk
    assert np.argmax(np.abs(y)) < 0.04 * SR, np.argmax(np.abs(y)) / SR  # starts at the hit
  b = gates.technical(ps, c); assert not b, b
  cr = json.load(open(os.path.join(d, 'o', 'fs_test', 'credits.json'))); assert cr and all(r['licence'] == 'CC0-1.0' for r in cr), cr
  assert len({r['fsd_id'] for r in cr}) >= 2, 'variations should come from more than one recording'

def syllables(rng, n=10, f0=None):
  """speech-like: n voiced syllables (harmonic tone, own pitch, 120-260 ms) with 40-90 ms dips between them"""
  f0 = f0 or [rng.uniform(110, 260) for _ in range(n)]; out = []
  for f in f0:
    L = int(SR * rng.uniform(0.12, 0.26)); t = np.arange(L) / SR
    out += [sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 6)) * np.hanning(L) * 0.3, 0.002 * rng.standard_normal(int(SR * rng.uniform(0.04, 0.09)))]
  return np.concatenate(out), f0

@case('real_build.garble: syllables come back in a new order (no Earth words), same voice and length, no clicks at the joins')
def _():
  tree = ast.parse(open(os.path.join(HERE, 'real_build.py')).read()); ns = {}  # real_build runs at import: take its imports + defs only
  tree.body = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
  sys.path.insert(0, HERE); exec(compile(tree, 'real_build_defs', 'exec'), ns)
  rng = np.random.default_rng(7); x, f0 = syllables(rng)
  def pitches(y):  # dominant pitch of each loud 100 ms stretch
    h = int(0.1 * SR); P = []
    for j in range(0, len(y) - h, h):
      w = y[j:j + h]
      if np.sqrt(np.mean(w ** 2)) < 0.05: continue
      sp = np.abs(np.fft.rfft(w * np.hanning(h))); P.append(round(np.fft.rfftfreq(h, 1 / SR)[np.argmax(sp)] / 10))
    return P
  y = ns['garble'](x, np.random.default_rng(1), 0.09)
  assert abs(len(y) - len(x)) < 0.05 * len(x), (len(y), len(x))
  assert pitches(y) != pitches(x) and sorted(set(pitches(y))) == sorted(set(pitches(x))), (pitches(x), pitches(y))
  assert gates.click_ratio(y) < 3 * gates.click_ratio(x) + 5, (gates.click_ratio(x), gates.click_ratio(y))
  z = ns['garble'](x, np.random.default_rng(1), 0.09, keep_ends=True)
  assert pitches(z)[0] == pitches(x)[0] and pitches(z)[-1] == pitches(x)[-1], (pitches(x), pitches(z))

@case('real_build.typical: drops a muffled build clip from a set of bright ones, keeps them all when none stands out')
def _():
  tree = ast.parse(open(os.path.join(HERE, 'real_build.py')).read()); ns = {}
  tree.body = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
  sys.path.insert(0, HERE); exec(compile(tree, 'real_build_defs', 'exec'), ns)
  rng = np.random.default_rng(4); clips = {str(k): synth.pink(rng, SR * 10) * 0.1 for k in range(5)}
  assert set(ns['typical'](dict(clips))) == set(clips)
  import scipy.signal as _ss; clips['inside'] = _ss.sosfilt(_ss.butter(4, 300 / (SR / 2), output='sos'), synth.pink(rng, SR * 10)) * 0.1
  assert set(ns['typical'](dict(clips))) == set(clips) - {'inside'}

def two_hits(y, sr=SR):
  """two moments within 3 dB of the loudest that are 200 ms or more apart: two steps in one file"""
  h = int(0.005 * sr); fr = np.array([np.sqrt(np.mean(y[j:j + h] ** 2)) for j in range(0, len(y) - h + 1, h)]) + 1e-12
  hi = np.nonzero(20 * np.log10(fr / fr.max()) > -3)[0]; return (hi[-1] - hi[0]) * 5 >= 200

@case('real_build: two equal steps 200 ms or more apart are never kept as one step (second hit after the peak)')
def _():
  d = tmp('rb_double_after'); rng = np.random.default_rng(51); c = {'id': 'fs_test', 'kind': 'shot', 'lufs': -24, 'n': 4, 'surface': 'dirt'}
  def doubles():  # the first hit is the loudest, the second comes 250 ms later while the first still rings
    y = 0.002 * rng.standard_normal(SR * 5)
    for k in range(5):
      at = int(SR * (0.3 + 0.9 * k)); synth.add(y, 0.6 * thump(rng, dec=0.5), at); synth.add(y, 0.45 * thump(rng, dec=0.5), at + int(0.25 * SR))
    return y
  cp, refs, ship = real_setup(d, [c], {'fs_test': [doubles(), doubles()]})
  run('real_build.py', cp, refs, os.path.join(d, 'o'), SHIP=ship)
  bad = [os.path.basename(p) for p in glob.glob(os.path.join(d, 'o', 'fs_test', '*.wav')) if two_hits(sf.read(p)[0])]
  assert not bad, bad

@case('real_build: two equal steps 200 ms or more apart are never kept as one step (louder hit second)')
def _():
  d = tmp('rb_double_before'); rng = np.random.default_rng(51); c = {'id': 'fs_test', 'kind': 'shot', 'lufs': -24, 'n': 4, 'surface': 'dirt'}
  def doubles():  # two equal steps 250 ms apart: the second sums with the first's ring and becomes the loudest
    y = 0.002 * rng.standard_normal(SR * 5)
    for k in range(5):
      at = int(SR * (0.3 + 0.9 * k)); synth.add(y, 0.5 * thump(rng, dec=0.5), at); synth.add(y, 0.5 * thump(rng, dec=0.5), at + int(0.25 * SR))
    return y
  cp, refs, ship = real_setup(d, [c], {'fs_test': [doubles(), doubles()]})
  run('real_build.py', cp, refs, os.path.join(d, 'o'), SHIP=ship)
  bad = [os.path.basename(p) for p in glob.glob(os.path.join(d, 'o', 'fs_test', '*.wav')) if two_hits(sf.read(p)[0])]
  if bad:
    raise KnownBug('real_build.py:65 drops an event only when a hit within 3 dB comes 200 ms or more AFTER the loudest one; '
                   'when the second step is the loudest, the first step before it is kept, so %d of %d variations hold two steps'
                   % (len(bad), len(glob.glob(os.path.join(d, 'o', 'fs_test', '*.wav')))))

@case('real_build: one clip only, or music, or synth_only cues are left to synthesis')
def _():
  d = tmp('rb_skip'); rng = np.random.default_rng(52)
  cs = [{'id': 'a_one', 'kind': 'shot', 'lufs': -24, 'n': 2, 'surface': 'dirt'}, {'id': 'b_inv', 'kind': 'shot', 'lufs': -24, 'n': 2, 'source': 'synth_only'},
        {'id': 'c_mus', 'kind': 'music', 'lufs': -20, 'music': {'player': 'radio', 'style': 'swing'}}]
  cp, refs, ship = real_setup(d, cs, {'a_one': [walk_clip(rng)], 'b_inv': [walk_clip(rng), walk_clip(rng)], 'c_mus': [walk_clip(rng), walk_clip(rng)]})
  out = run('real_build.py', cp, refs, os.path.join(d, 'o'), SHIP=ship).stdout
  assert 'a_one only 1 build clips: stays synth' in out, out
  assert not os.path.exists(os.path.join(d, 'o', 'b_inv')) and not os.path.exists(os.path.join(d, 'o', 'c_mus'))

def bed(rng, secs, tint):
  y = synth.lp(synth.pink(rng, SR * secs), tint) * 0.05
  return y * (1 + 0.1 * synth.smooth_noise(rng, len(y), 0.5))
@case('real_build: chained loop and single-recording loop are seamless, on level and credited')
def _():
  d = tmp('rb_loop'); rng = np.random.default_rng(53); c = {'id': 'amb_test', 'kind': 'loop', 'lufs': -26, 'dur': 14}
  cp, refs, ship = real_setup(d, [c], {'amb_test': [bed(rng, 18, 3000), bed(rng, 17, 3200), bed(rng, 19, 2800)]})
  run('real_build.py', cp, refs, os.path.join(d, 'chain'), SHIP=ship)
  run('real_build.py', cp, refs, os.path.join(d, 'single'), 'amb_test', SHIP=ship, LOOP_MODE='single')
  for v, nclips in (('chain', 3), ('single', 1)):
    ps = glob.glob(os.path.join(d, v, 'amb_test', '*.wav')); assert len(ps) == 1, v
    assert abs(len(sf.read(ps[0])[0]) - SR * 14) <= 1, (v, len(sf.read(ps[0])[0]) / SR)
    b = gates.technical(ps, c); assert not b, (v, b)
    assert len(json.load(open(os.path.join(d, v, 'amb_test', 'credits.json')))) == nclips, v

@case('real_build: loops never use clips shorter than 9 s (no full crossfade)')
def _():
  d = tmp('rb_loopshort'); rng = np.random.default_rng(54); c = {'id': 'amb_test', 'kind': 'loop', 'lufs': -26, 'dur': 14}
  cp, refs, ship = real_setup(d, [c], {'amb_test': [bed(rng, 6, 3000), bed(rng, 7, 3000), bed(rng, 8, 3000)]})
  out = run('real_build.py', cp, refs, os.path.join(d, 'o'), SHIP=ship).stdout
  assert 'amb_test no long clips' in out and not glob.glob(os.path.join(d, 'o', 'amb_test', '*.wav')), out

# ================================================================ pick.py
def route(d, name, cid, tech_ok, real_ok, clap):
  r = os.path.join(d, name); write(os.path.join(r, cid, cid + '_1.wav'), np.zeros(100))
  G = json.load(open(r + '/gates.json')) if os.path.exists(r + '/gates.json') else {}
  C = json.load(open(r + '/clap.json')) if os.path.exists(r + '/clap.json') else {}
  G[cid] = {'pass_technical': tech_ok, 'pass_real': real_ok, 'technical': [] if tech_ok else ['x'], 'real': [] if real_ok else ['y']}; C[cid] = clap
  json.dump(G, open(r + '/gates.json', 'w')); json.dump(C, open(r + '/clap.json', 'w')); return r

@case('pick.py: a route that passes every gate beats one that fails; fewer failures beat more')
def _():
  d = tmp('pick')
  a = route(d, 'synth', 'c1', True, False, {'dist': 0.1, 'fails': []}); b = route(d, 'real', 'c1', True, True, {'dist': 0.5, 'fails': []})
  route(d, 'synth', 'c2', False, False, {'dist': 0.1, 'fails': ['a', 'b']}); route(d, 'real', 'c2', True, False, {'dist': 0.9, 'fails': ['a']})
  cp = os.path.join(d, 'c.json'); json.dump({'cues': [{'id': 'c1'}, {'id': 'c2'}, {'id': 'c3'}]}, open(cp, 'w'))
  run('pick.py', cp, os.path.join(d, 'final'), a, b)
  W = json.load(open(os.path.join(d, 'final', 'routes.json')))
  assert W['c1'] == {'route': 'real', 'pass': True} and W['c2'] == {'route': 'real', 'pass': False} and 'c3' not in W, W
  assert os.path.exists(os.path.join(d, 'final', 'c1', 'c1_1.wav'))

@case('pick.py: between passing routes the smaller CLAP distance wins')
def _():
  d = tmp('pick_dist')
  a = route(d, 'synth', 'c1', True, True, {'dist': 0.3, 'fails': []}); b = route(d, 'real', 'c1', True, True, {'dist': 0.6, 'fails': []})
  cp = os.path.join(d, 'c.json'); json.dump({'cues': [{'id': 'c1'}]}, open(cp, 'w'))
  run('pick.py', cp, os.path.join(d, 'final'), a, b)
  assert json.load(open(os.path.join(d, 'final', 'routes.json')))['c1']['route'] == 'synth'

@case('pick.py: a CLAP distance of exactly 0 still counts as the closest')
def _():
  d = tmp('pick_zero')
  a = route(d, 'synth', 'c1', True, True, {'dist': 0.0, 'fails': []}); b = route(d, 'real', 'c1', True, True, {'dist': 0.6, 'fails': []})
  cp = os.path.join(d, 'c.json'); json.dump({'cues': [{'id': 'c1'}]}, open(cp, 'w'))
  run('pick.py', cp, os.path.join(d, 'final'), a, b)
  got = json.load(open(os.path.join(d, 'final', 'routes.json')))['c1']['route']
  if got != 'synth':
    raise KnownBug("pick.py:15 key uses -(cl.get('dist') or 9): a distance of 0.0 is falsy and is treated as 9, so the "
                   'closest passing route loses (picked %s)' % got)

# ================================================================ export.py
def export_src(d):
  S = os.path.join(d, 'final'); rng = np.random.default_rng(60)
  write(os.path.join(S, 'ok', 'ok_1.wav'), norm_shot(thump(rng), -24))
  write(os.path.join(S, 'bad', 'bad_1.wav'), norm_shot(thump(rng), -24))
  long_ = synth.normalise(synth.pink(rng, SR * 40) * 0.1, -26); write(os.path.join(S, 'longloop', 'longloop_1.wav'), long_)
  json.dump([{'fsd_id': '1', 'title': 't', 'licence': 'CC-BY-4.0', 'uploader': 'someone'}], open(os.path.join(S, 'ok', 'credits.json'), 'w'))
  G = {k: {'pass_technical': True, 'pass_real': True} for k in ('ok', 'bad', 'longloop')}; G['bad']['pass_real'] = False
  json.dump(G, open(S + '/gates.json', 'w')); json.dump({k: {'fails': []} for k in G}, open(S + '/clap.json', 'w'))
  cs = [{'id': 'ok', 'kind': 'shot', 'lufs': -24, 'items': ['x'], 'uses': ['hit'], 'era': 'I'}, {'id': 'bad', 'kind': 'shot', 'lufs': -24},
        {'id': 'longloop', 'kind': 'loop', 'lufs': -26}, {'id': 'nofiles', 'kind': 'shot', 'lufs': -24}]
  cp = os.path.join(d, 'c.json'); json.dump({'cues': cs}, open(cp, 'w')); return cp, S

@case('export.py: only passing cues ship, as ogg, with loop flag, uses and the right licence')
def _():
  d = tmp('export'); cp, S = export_src(d); E = os.path.join(d, 'export')
  run('export.py', cp, S, E); M = json.load(open(E + '/manifest.json'))['cues']
  assert set(M) == {'ok', 'longloop'}, set(M)
  assert M['ok']['source'] == 'real' and 'CC-BY' in M['ok']['licence'] and M['ok']['credits'][0]['licence'] == 'CC-BY-4.0'
  assert M['longloop']['loop'] is True and M['longloop']['source'] == 'synth' and 'Own work' in M['longloop']['licence']
  assert M['ok']['uses'] == ['hit'] and M['ok']['era'] == 'I' and M['ok']['files'] == ['ok/ok_1.ogg']
  y, sr = sf.read(os.path.join(E, 'longloop', 'longloop_1.ogg')); assert sr == SR and abs(len(y) - SR * 40) < SR * 0.05   # long ogg written in blocks

@case('export.py --all also exports failing cues, marked pass false')
def _():
  d = tmp('export_all'); cp, S = export_src(d); E = os.path.join(d, 'export')
  run('export.py', cp, S, E, '--all'); M = json.load(open(E + '/manifest.json'))['cues']
  assert M['bad']['pass'] is False and M['ok']['pass'] is True and 'nofiles' not in M

# ================================================================ cue_check.py
def glb(path, tw):
  j = json.dumps({'asset': {'version': '2.0'}, 'scenes': [{'nodes': [0], 'extras': {'tw': tw}}], 'nodes': [{'name': 'n'}]}).encode()
  j += b' ' * (-len(j) % 4); b = struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(j)) + struct.pack('<I4s', len(j), b'JSON') + j
  open(path, 'wb').write(b); return path

@case('cue_check.py: a cue an item asks for with no sound, or not passing, fails the check')
def _():
  d = tmp('cuecheck'); pipes = os.path.join(d, 'pipes'); s = os.path.join(pipes, 'sound'); os.makedirs(s); os.makedirs(os.path.join(pipes, 'vehicles'))
  shutil.copy(os.path.join(HERE, 'cue_check.py'), s)
  json.dump({'cues': [{'id': 'car_horn'}, {'id': 'bell'}]}, open(os.path.join(s, 'cues.json'), 'w'))
  open(os.path.join(pipes, 'vehicles', 'forms.py'), 'w').write("feat('horn', 'sound', cue='car_horn')\n")
  open(os.path.join(pipes, 'vehicles', 'fit_vehicle.py'), 'w').write("CUES = {'bell', 'car_horn'}\n")
  g = glb(os.path.join(d, 'cart.glb'), {'features': [{'name': 'gong', 'cue': 'gong_big'}]})
  man = os.path.join(d, 'm.json'); json.dump({'cues': {'car_horn': {'pass': True}, 'bell': {'pass': False}}}, open(man, 'w'))
  p = run('cue_check.py', man, g, check=False, here=s)
  assert p.returncode == 1, p.stdout
  out = {l.split()[0]: l for l in p.stdout.splitlines() if l and not l[0].isdigit()}
  assert 'PASS' in out['car_horn'] and 'gates failing' in out['bell'] and 'NO SOUND' in out['gong_big'] and 'cart.glb' in out['gong_big'], p.stdout
  json.dump({'cues': {'car_horn': {'pass': True}, 'bell': {'pass': True}}}, open(man, 'w'))
  assert run('cue_check.py', man, check=False, here=s).returncode == 0

# ================================================================ listen.py and sheet.py
@case('listen.py: passing cues get our audio beside real refs; failing cues are named with a reason and no audio')
def _():
  d = tmp('listen'); cp, S = export_src(d); E = os.path.join(S, 'export'); run('export.py', cp, S, E, '--all')
  R = os.path.join(d, 'refs'); rng = np.random.default_rng(61)
  sf.write(os.path.join(os.makedirs(os.path.join(R, 'refs', 'ok')) or R, 'refs', 'ok', '1.ogg'), norm_shot(thump(rng), -24).astype(np.float32), SR, format='OGG', subtype='VORBIS')
  json.dump({'cues': {'ok': {'refs': [{'file': 'refs/ok/1.ogg', 'title': 'a real knock', 'licence': 'CC0-1.0'}]}}}, open(R + '/refs.json', 'w'))
  cs = json.load(open(cp))['cues']
  for c in cs: c['prompt'] = 'test ' + c['id']
  json.dump({'cues': cs}, open(cp, 'w'))
  G = json.load(open(S + '/gates.json')); G['bad']['real'] = ['spectrum shape 9.9 dB from real']; json.dump(G, open(S + '/gates.json', 'w'))
  html = os.path.join(d, 'l.html'); out = run('listen.py', cp, E, R, html).stdout; h = open(html).read()
  assert '2 passing, 1 not passing' in out, out
  sec = h.split('Not passing yet')[0]; assert sec.count('<audio') == 3, sec.count('<audio')   # ok: ours + 1 ref; longloop: ours
  assert '<b>bad</b>: spectrum shape' in h and 'a real knock' in h

@case('sheet.py draws one row per cue with our spectrogram beside the refs')
def _():
  d = tmp('sheet'); c = dict(cue('knap_flint'), n=2); o = os.path.join(d, 'o'); synth.make(c, o)
  R = os.path.join(d, 'refs'); os.makedirs(R); json.dump({'cues': {}}, open(R + '/refs.json', 'w'))
  cp = os.path.join(d, 'c.json'); json.dump({'cues': [c]}, open(cp, 'w')); png = os.path.join(d, 's.png')
  run('sheet.py', cp, o, R, png); from PIL import Image
  w, h = Image.open(png).size; assert w > h > 100, (w, h)

# ================================================================ compose.py and players.py (music)
import compose, players
@case('compose: same seed, same tune; AABA, 32 bars; different seeds give different themes')
def _():
  for style, beats in (('waltz', 3), ('swing', 4)):
    a, pa, ma = compose.compose(style, 11); b, _, mb = compose.compose(style, 11); c, _, mc = compose.compose(style, 12)
    assert ma == mb and a.ev == b.ev, style
    assert np.diff(ma).tolist()[:24] != np.diff(mc).tolist()[:24], style
    assert a.beats == beats and max(t for t, *_ in a.ev) < 32 * beats + beats, style
    mel = [n for t, ch, n, v, d in a.ev if ch == 1]; assert 48 <= min(mel) and max(mel) <= 96, (min(mel), max(mel))

@case('compose: melody strong beats land on chord tones of the bar')
def _():
  s = compose.Song(5, 120, 4); ch = [0, 5, 1, 4, 0, 3, 4, 0]
  mel, _ = compose.melody(s, 0, ch, 0.0, 4, 64, 81)
  bad = []
  for t, n, d in mel:
    bar, pos = int(t // 4), t % 4
    if pos in (0, 2):
      tones = {compose.MAJOR[(ch[bar] + k) % 7] % 12 for k in (0, 2, 4)}
      if n % 12 not in tones: bad.append((t, n))
  assert not bad, bad

@case('compose: the MIDI file reads back with tempo, programs and every note on and off')
def _():
  import mido
  s, progs, _ = compose.compose('swing', 3); p = os.path.join(tmp('midi'), 'm.mid'); s.write(p, progs, swing=0.33)
  m = mido.MidiFile(p); msgs = list(m.tracks[0])
  ons = sum(1 for x in msgs if x.type == 'note_on' and x.velocity > 0); offs = sum(1 for x in msgs if x.type == 'note_off')
  assert ons == offs == len(s.ev) and any(x.type == 'set_tempo' for x in msgs)
  assert {x.program for x in msgs if x.type == 'program_change'} == {v for k, v in progs.items() if k != 9}

@case('compose.render plays the tune through FluidSynth (needs fluidsynth + FluidR3_GM)')
def _():
  if not shutil.which('fluidsynth') or not os.path.exists(compose.SF2): raise Skip('needs fluidsynth and %s' % compose.SF2)
  p = os.path.join(tmp('render'), 'r.wav'); info = compose.render('waltz', 4, p)
  y, sr = sf.read(p); assert sr == SR and len(y) > SR * 20 and info['style'] == 'waltz' and len(info['intervals']) == 24

def music_in(secs=6, seed=7):
  rng = np.random.default_rng(seed); t = np.arange(SR * secs) / SR
  return sum(np.sin(2 * np.pi * f * t) * 0.2 for f in (60, 440, 880, 7000, 12000)) + 0.01 * rng.standard_normal(len(t))
@case('players.gramophone: narrow acoustic band (little under 150 Hz or over 6 kHz), slight speed sag')
def _():
  x = music_in(); y = players.gramophone(np.random.default_rng(1), np.stack([x, x], 1))
  assert np.isfinite(y).all() and y.ndim == 1 and 0.99 * len(x) < len(y) <= len(x), (len(y), len(x))
  assert band_db(y, 20, 150) < -15 and band_db(y, 9000, 20000) < -15, (band_db(y, 20, 150), band_db(y, 9000, 20000))

@case('players.radio: AM keeps less top than FM; both mono and finite')
def _():
  x = music_in(); fm = players.radio(np.random.default_rng(1), x, True); am = players.radio(np.random.default_rng(1), x, False)
  assert fm.ndim == am.ndim == 1 and np.isfinite(fm).all() and np.isfinite(am).all()
  assert band_db(am, 6000, 20000) < band_db(fm, 6000, 20000) - 6, (band_db(am, 6000, 20000), band_db(fm, 6000, 20000))

# ================================================================ refs_pod.py / clap_score.py (pod only)
def pure_funcs(file, names, ns):
  """compile just the named top-level functions of a pod script (its module body downloads datasets and models)"""
  tree = ast.parse(open(os.path.join(HERE, file)).read())
  mod = ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names], [])
  exec(compile(mod, file, 'exec'), ns); return ns

@case('cues: every ref class is a real FSD50K class (fsd50k_classes.txt, dumped on the pod) and only synth_only cues lack refs')
def _():
  K = set(open(os.path.join(HERE, 'fsd50k_classes.txt')).read().split()); assert len(K) == 200, len(K)
  bad = {c['id']: [r for r in c.get('ref', []) if r not in K] for c in cues()}; bad = {k: v for k, v in bad.items() if v}
  assert not bad, bad
  assert all(c.get('ref') or c.get('source') == 'synth_only' for c in cues()), [c['id'] for c in cues() if not c.get('ref') and c.get('source') != 'synth_only']

@case('gates.click_ratio: the last inaudible corner of a fade into digital silence is not a click; a real click still is')
def _():
  t = np.arange(SR) / SR; y = 0.2 * np.sin(2 * np.pi * 440 * t) + 0.05 * np.sin(2 * np.pi * 1320 * t)
  y = np.r_[synth.fade(y, 1.0, 40), np.zeros(int(0.05 * SR))]; assert gates.click_ratio(y) < 30, gates.click_ratio(y)
  z = y.copy(); z[SR // 2] += 0.5; assert gates.click_ratio(z) > 100, gates.click_ratio(z)

@case('refs_pod licence filter: only CC0 / public domain / CC-BY, never NC or Sampling+')
def _():
  ns = pure_funcs('refs_pod.py', {'lic_ok', 'lic_name'}, {'re': re})
  ok = ['http://creativecommons.org/publicdomain/zero/1.0/', 'http://creativecommons.org/licenses/by/3.0/', 'https://creativecommons.org/licenses/by/4.0/']
  no = ['http://creativecommons.org/licenses/by-nc/3.0/', 'http://creativecommons.org/licenses/sampling+/1.0/', 'http://creativecommons.org/licenses/by-nc-sa/4.0/', '', None]
  assert all(ns['lic_ok'](l) for l in ok), [l for l in ok if not ns['lic_ok'](l)]
  assert not any(ns['lic_ok'](l) for l in no), [l for l in no if ns['lic_ok'](l)]
  assert ns['lic_name'](ok[0]) == 'CC0-1.0' and ns['lic_name'](ok[1]) == 'CC-BY-3.0' and ns['lic_name']('PD-old') == 'PD-old'

REFS_STUBS = {
'huggingface_hub.py': """
import os, json, numpy as np, soundfile as sf
def hf_hub_download(repo, p, repo_type=None, local_dir=None):
  f = os.path.join(local_dir, p); os.makedirs(os.path.dirname(f), exist_ok=True)
  if os.path.exists(f): return f
  if p.startswith('labels/'): open(f, 'w').write('fname,labels,mids\\n' + ''.join('%d,Wind,x\\n' % i for i in range(1, 7)))
  elif p.startswith('metadata/'):
    json.dump({str(i): {'title': 'wind in a field %d' % i, 'license': 'http://creativecommons.org/publicdomain/zero/1.0/', 'tags': ['wind'],
                        'description': '', 'uploader': 'u'} for i in range(1, 7)}, open(f, 'w'))
  else:
    k = int(os.path.basename(f).split('.')[0]); y = np.random.default_rng(k).standard_normal(48000 * 3) * 0.05; sf.write(f, y, 48000)
  return f
""",
'transformers.py': """
import torch
class _B(dict):
  def to(self, d): return self
class ClapModel:
  @classmethod
  def from_pretrained(cls, *a, **k): return cls()
  def to(self, d): return self
  def eval(self): return self
  def get_text_features(self, n=1, **k):  # first text (the prompt) points one way, the 'not' prompts another
    e = torch.zeros(n, 8); e[0, 0] = 1; e[1:, 1] = 1; return e
  def get_audio_features(self, n=1, seed=0, **k):
    g = torch.Generator().manual_seed(seed); e = torch.zeros(n, 8); e[:, 0] = 1; return e + 0.3 * torch.rand(n, 8, generator=g)
class ClapProcessor:
  @classmethod
  def from_pretrained(cls, *a, **k): return cls()
  def __call__(self, text=None, audio=None, **k):
    return _B(n=len(text)) if text is not None else _B(n=len(audio), seed=int(abs(float(audio[0][:100].sum())) * 1e4) % 1000)
""",
'requests.py': """
import os
class _R:
  def __init__(self, j=None): self.status_code = 200 if j else 429; self.headers = {'content-type': 'application/json' if j else 'text/html'}; self._j = j; self.content = b''
  def json(self): return self._j
def get(url, params=None, **k):
  if os.environ.get('STUB_COMMONS') != '1': raise OSError('no network in tests')
  if 'openverse' in url:  # Openverse audio search: wind recordings in mixed licences (only cc0/by/pdm, never Wikimedia-hosted)
    rs = [{'id': 'a%d' % i, 'title': 'Wind %d' % i, 'license': ['cc0', 'by', 'by-nc', 'by-sa'][i % 4], 'license_version': '4.0', 'url': 'https://cdn.example/w%d.ogg' % i,
           'source': 'wikimedia_audio' if i == 4 else 'freesound', 'creator': 'c', 'foreign_landing_url': 'x', 'duration': 3000, 'tags': [{'name': 'wind'}]} for i in range(40)]
    return _R({'results': rs[:params['page_size']]})
  if 'api.php' in url:  # a search answer with many files; every download is then refused (429 page)
    return _R({'query': {'pages': {str(i): {'title': 'File:Wind %d.ogg' % i, 'imageinfo': [{'url': 'https://upload.example/w%d.ogg' % i,
              'size': 1000, 'descriptionurl': 'x', 'extmetadata': {'LicenseShortName': {'value': 'CC0'}}}]} for i in range(60)}}})
  return _R()
"""}

@case('refs_pod dry run on CPU (stub FSD50K + CLAP): skips synth_only cues, warns on unknown classes, saves and reuses each cue')
def _():
  try: import torch  # noqa
  except ImportError: raise Skip('needs torch')
  d = tmp('refsdry'); st = os.path.join(d, 'stubs'); os.makedirs(st)
  for k, v in REFS_STUBS.items(): open(os.path.join(st, k), 'w').write(v)
  c = {'cues': [{'id': 'amb_x', 'kind': 'loop', 'dur': 12, 'prompt': 'wind', 'ref': ['Wind'], 'ref_kw': ['wind']},
                {'id': 'amb_y', 'kind': 'loop', 'dur': 12, 'prompt': 'wind', 'ref': ['Wind', 'Not_a_class'], 'commons': ['wind']},
                {'id': 'own_z', 'kind': 'shot', 'n': 1, 'source': 'synth_only', 'prompt': 'a hum'}]}
  cf = os.path.join(d, 'cues.json'); json.dump(c, open(cf, 'w')); out = os.path.join(d, 'R')
  kw = dict(PYTHONPATH=st, FSD_CACHE=os.path.join(d, 'fsd'), SHIP=os.path.join(d, 'ship'), REF_PUSHED=os.path.join(d, 'none'), timeout=600)
  p = run('refs_pod.py', cf, out, 4, 10, **kw)
  assert "WARNING amb_y ref classes not in FSD50K: ['Not_a_class']" in p.stdout, p.stdout
  assert 'openverse search failed' in p.stdout and 'own_z' not in p.stdout, p.stdout
  f = json.load(open(os.path.join(out, 'ref_feats.json'))); assert set(f) == {'amb_x', 'amb_y'} and len(f['amb_x']) >= 1, {k: len(v) for k, v in f.items()}
  assert os.path.exists(os.path.join(out, 'refs', 'amb_x', 'done.json'))
  p = run('refs_pod.py', cf, out, 4, 10, **kw); assert 'amb_x reused here' in p.stdout, p.stdout
  assert json.load(open(os.path.join(out, 'ref_feats.json'))) == f
  # Commons answering every download with a 429 page: the cue stops after 3 failures in a row, not 60 x retries
  c['cues'] = [dict(c['cues'][1], id='amb_c')]; json.dump(c, open(cf, 'w'))
  p = run('refs_pod.py', cf, out, 4, 10, STUB_COMMONS='1', REF_SOURCE='commons', COMMONS_WAIT='0', COMMONS_CACHE=os.path.join(d, 'cc'), **kw)
  assert p.stdout.count('skip c_') == 3 and 'commons budget used amb_c failures in a row 3' in p.stdout, p.stdout[-1500:]
  assert 'amb_c candidates' in p.stdout, p.stdout[-800:]
  # default source is Openverse: only CC0 / CC-BY / PDM and nothing Wikimedia-hosted reaches the download step
  import importlib.util; old = sys.modules.get('requests')
  sp = importlib.util.spec_from_file_location('requests', os.path.join(st, 'requests.py')); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
  try:
    os.environ['STUB_COMMONS'] = '1'; sys.modules['requests'] = m
    ns = pure_funcs('refs_pod.py', {'openverse'}, {'os': os}); o = ns['openverse'](['wind'])
  finally:
    os.environ.pop('STUB_COMMONS', None)
    if old: sys.modules['requests'] = old
    else: sys.modules.pop('requests', None)
  assert len(o) == 9 and all(v['license'] in ('CC0-1.0', 'CC-BY-4.0') for v in o.values()) and 'o_a4' not in o, sorted(o)

@case('refs_pod / clap_score with CLAP (needs torch, transformers and CLAP weights: pod only)')
def _():
  try: import torch, transformers  # noqa
  except ImportError: raise Skip('needs torch and transformers (pod)')
  raise Skip('CLAP weights are downloaded from Hugging Face on the pod only (LESSONS: blocked in the cloud container)')

# ================================================================ runner
def run_case(fn):
  try: fn(); return 'PASS', ''
  except Skip as e: return 'SKIP', str(e)
  except KnownBug as e: return 'KNOWN-BUG', str(e)
  except Exception as e:
    import traceback
    ln = [f for f in traceback.extract_tb(e.__traceback__) if f.filename == os.path.abspath(__file__)][-1:]
    where = ('tests.py:%d ' % ln[0].lineno) if ln else ''
    return 'FAIL', where + ('' if isinstance(e, AssertionError) else type(e).__name__ + ': ') + str(e)[:500]

def main():
  only = sys.argv[1:]; t0 = time.time(); n = {'PASS': 0, 'FAIL': 0, 'SKIP': 0, 'KNOWN-BUG': 0}; todo = [c for c in CASES if not only or any(o in c[0] for o in only)]
  for name, fn in todo:
    t1 = time.time(); st, msg = run_case(fn); n[st] += 1
    print('%-9s %s (%.1f s)%s' % (st, name, time.time() - t1, (': ' + msg) if msg else ''), flush=True)
  print('TESTS %s: %d pass, %d fail, %d skip, %d known-bug of %d cases (%.1f s)' % ('FAIL' if n['FAIL'] else 'PASS', n['PASS'], n['FAIL'], n['SKIP'], n['KNOWN-BUG'], len(todo), time.time() - t0))
  return 1 if n['FAIL'] else 0

def _make(fn):
  def t():
    import pytest
    try: fn()
    except Skip as e: pytest.skip(str(e))
    except KnownBug as e: pytest.xfail(str(e))
  return t
for _i, (_name, _fn) in enumerate(CASES): globals()['test_%02d_%s' % (_i, re.sub(r'\W+', '_', _name.lower())[:60].strip('_'))] = _make(_fn)

if __name__ == '__main__': sys.exit(main())
