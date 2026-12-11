"""Build a loop from real CC0/CC-BY recordings (cues with source 'real', e.g. birds): scatter the kept clips (refs_pod
ship/ copies) across the loop at different distances (level + air absorption lowpass), over a quiet synth bed of the
same place, then seamless wrap crossfade + loudness. Writes OUT/<cue>/<cue>_k.wav and OUT/<cue>/credits.json (every
clip used, its licence and author: CC-BY needs the credit in the game's credits screen).
python real_build.py cues.json REFS_OUT SYNTH_OUT"""
import json, os, sys, glob
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import SR, wind, loopify, normalise, lp, hp, mic
cues = json.load(open(sys.argv[1]))['cues']; R, O = sys.argv[2], sys.argv[3]
meta = json.load(open(R + '/refs.json'))['cues']
for c in cues:
  if c.get('source') != 'real': continue
  clips = sorted(glob.glob('%s/ship/%s/*.flac' % (R, c['id'])))
  if len(clips) < 3: print(c['id'], 'only', len(clips), 'clips'); continue
  info = {r['fsd_id']: r for r in meta[c['id']]['refs']}; d = O + '/' + c['id']; os.makedirs(d, exist_ok=True); used = {}
  for k in range(c.get('n', 1)):
    rng = np.random.default_rng(1209 + k); n = int(SR * c['dur']); xf = int(SR * 2); N = n + xf
    y = 0.25 * wind(rng, N, 0.2); y = y / (np.sqrt(np.mean(y ** 2)) + 1e-9) * 0.02
    t = 0.0
    while t < N / SR:
      p = clips[rng.integers(len(clips))]; x, _ = sf.read(p); x = x.mean(1) if x.ndim > 1 else x
      x = hp(x, 150); x = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * 0.1
      dist = rng.uniform(1, 4); x = lp(x, 16000 / dist) / dist  # farther = quieter and duller
      s = int(t * SR); L = min(len(x), N - s); env = np.ones(L); f = min(int(0.3 * SR), L // 2); env[:f] = np.linspace(0, 1, f); env[-f:] = np.linspace(1, 0, f)
      y[s:s + L] += x[:L] * env; used[os.path.basename(p)[:-5]] = 1; t += rng.uniform(0.3, 0.7) * len(x) / SR
    y = mic(rng, y); y = loopify(y, n, xf); y = normalise(y - y.mean(), c['lufs'], loop=True)
    sf.write('%s/%s_%d.wav' % (d, c['id'], k + 1), y.astype(np.float32), SR, subtype='PCM_24')
  json.dump([{k2: info[i][k2] for k2 in ('fsd_id', 'title', 'uploader', 'licence', 'licence_url', 'freesound')} for i in used if i in info],
            open(d + '/credits.json', 'w'), indent=1)
  print(c['id'], 'built from', len(used), 'real clips')
