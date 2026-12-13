"""Sounds built from real recordings (the audio version of 'build natural things from real scans', LESSONS).
Material = the 'build' half of each cue's real recordings (refs_pod.py, CC0 / public domain / CC-BY only, kept on the
pod in $SHIP); the 'bar' half never goes into a sound, it only judges. Per cue kind:
  loop  : cut the steady part of each clip, chain clips with correlation-aware crossfades, wrap seamlessly, level.
  shot  : split clips into single events at onsets (one footstep, one hit, one ring), keep clean events (event well
          above the clip's floor, not clipped, decays inside the window), pick n from as many different clips as possible.
Writes OUT/<cue>/<cue>_k.wav + OUT/<cue>/credits.json (every clip used: title, author, licence, source: CC-BY needs
the credit in the game). Cues with source 'synth_only' (Veyra's own inventions) and music are skipped.
python real_build.py cues.json REFS_OUT OUT [cue ...]"""
import json, os, sys, glob
import numpy as np, soundfile as sf, librosa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import SR, loopify, normalise, hp, fade
SHIP = os.environ.get('SHIP', '/workspace/sndship')
cues = json.load(open(sys.argv[1]))['cues']; R, O = sys.argv[2], sys.argv[3]; only = set(sys.argv[4:])
meta = json.load(open(R + '/refs.json'))['cues']
WIN = {'shot': 0.7}; LONG = {'voice_call_man': 2.5, 'voice_call_woman': 2.5, 'voice_laugh': 3.0, 'bicycle_bell': 2.0, 'ship_bell': 4.0, 'bell': 2.5, 'ship_whistle': 4.0, 'bulb_horn': 1.5, 'car_horn': 1.5,
                             'klaxon': 2.0, 'siren': 6.0, 'cabin_chime': 2.5, 'pour_water': 3.0, 'knap_flint': 0.6,
                             'thunder': 6.0, 'door_wood': 2.5, 'splash_water': 1.5, 'dog_bark': 1.2,
                             'frame_drum': 1.5, 'bone_flute': 4.0, 'rattle': 1.0,
                             'sheep_bleat': 2.0, 'jet_pass': 12.0}

def chain(clips, n, rng, xf=int(SR * 1.5)):
  out = np.zeros(0); order = list(rng.permutation(len(clips)))
  while len(out) < n:
    if not order: order = list(rng.permutation(len(clips)))
    x = clips[order.pop()]
    if len(out) == 0: out = x.copy(); continue
    k = min(xf, len(x) // 3, len(out)); a, b = out[-k:], x[:k]; t = np.linspace(0, 1, k)
    rho = np.dot(a, b) / (np.sqrt(np.dot(a, a) * np.dot(b, b)) + 1e-12); g = 1 / np.sqrt(np.maximum((1 - t) ** 2 + t ** 2 + 2 * rho * t * (1 - t), 0.25))
    out = np.concatenate([out[:-k], (a * (1 - t) + b * t) * g, x[k:]])
  return out

def steady(x):
  """drop handling noise at the ends and level the clip to its median short-term loudness"""
  x = x[int(0.5 * SR):-int(0.5 * SR)] if len(x) > 4 * SR else x
  from scipy.ndimage import uniform_filter1d  # (np.convolve with a 1 s box is O(n*SR): it hung the pod for 20+ min)
  r = np.sqrt(uniform_filter1d(x ** 2, SR)) + 1e-9; return x / np.median(r)

CREST = {'knap_flint': 34}  # a knap IS a sharp click with a tiny body: real ones measure 22-32 dB crest; 24 threw most away
TAIL = {'knap_flint': 0.1}  # floor fade after the die-away point (and min ring = tail/3, 15-60 ms): stone on stone rings out in ~40 ms (real knaps decay30 40 ms; 200 ms gave 85-325)
MINLEN = {'klaxon': 0.6, 'voice_call_man': 0.5, 'voice_call_woman': 0.5, 'voice_laugh': 0.8, 'surface': 0.28, 'knap_flint': 0.15, 'thunder': 1.5, 'door_wood': 0.5, 'pour_water': 1.2, 'splash_water': 0.4, 'ship_whistle': 0.6}  # onsets closer than this are one event (a rumble, a creak-then-shut)
def events(x, maxlen, minlen=0.06, impact=False, tail=0.2, crest_max=24, first_hit=False):
  """single events: onsets closer than minlen are one event (a crunching step has many little onsets); each event ends
  20 ms before the next one starts and fades out, so no slice carries the attack of the next step."""
  on = librosa.onset.onset_detect(y=x, sr=SR, units='samples', backtrack=True, delta=0.12, wait=max(1, int(minlen * SR / 512)))
  pk0 = max(0, int(np.argmax(np.abs(x))) - int(0.01 * SR))  # the loudest hit is always an event: onset_detect misses a hit at
  if first_hit and (not len(on) or pk0 < on[0] - minlen * SR):  # the very start of a clip (no frames before it): only a peak BEFORE every onset,
    on = np.sort(np.append(on, pk0)).astype(int)  # which left short knap clips with only their flakes (knaps only: on footsteps it cut steps short at the next onset)
  floor = np.percentile(np.abs(x), 30) + 1e-6; out = []
  hf = int(0.005 * SR); xf = x[:len(x) // hf * hf].reshape(-1, hf); bg = np.percentile(np.sqrt(np.mean(xf ** 2, 1)), 10) + 1e-9  # the recording's own quiet floor
  for i, s in enumerate(on):
    s = max(0, s - int(0.004 * SR)); nxt = on[i + 1] - int(0.02 * SR) if i + 1 < len(on) else len(x)
    e = min(len(x), s + int(maxlen * SR), nxt); ev = x[s:e]
    if len(ev) > int(0.03 * SR):  # start at the main hit (game triggers it when the foot lands): 15 ms before the first -12 dB point
      env = np.sqrt(np.convolve(ev ** 2, np.ones(96) / 96, 'same')); k = int(np.argmax(env > env.max() * 0.25))
      s2 = max(0, k - int(0.015 * SR)); ev = ev[s2:]
    if len(ev) < int(minlen * SR): continue
    # end where the hit has really died away (35 dB under its peak), not where the window or the next onset forces it:
    # round10 sheet showed steps sliced off at -10..-20 dB and faded in 30 ms, which sounds chopped
    if impact:  # steps/knaps only: a whistle or horn holds its tone and stops on purpose
     h = int(0.005 * SR); fr = np.array([np.sqrt(np.mean(ev[j:j + h] ** 2)) for j in range(0, len(ev) - h + 1, h)]) + 1e-9
     db = 20 * np.log10(fr / fr.max()); p = int(np.argmax(db))
     quiet = min(-20, max(-35, 20 * np.log10(bg / fr.max()) + 4))  # died away = 35 dB down, or back to the recording's floor (gravel walks never fall silent)
     below = np.nonzero(db[p:] < quiet)[0]  # (and at least 60 ms of ring after the peak, or it is a click / a floor too loud to cut from)
     if not len(below) or below[0] < round(max(0.015, min(0.06, tail / 3)) / 0.005): continue  # still sounding when the window or the next step forces an end: it would be chopped
     q = (p + below[0]) * h; L = int(tail * SR); db = db[:p + below[0] + 1]
     # from the point it has died away, the floor fades on an exponential tail, 66 dB over 200 ms (dB falls in a straight line
     # like a real decay). Truncating there and fading (rounds 10-12) still fell 45 dB in 40-55 ms; real steps take 80 ms+.
     tl = ev[q:q + L]
     while len(tl) < L: tl = np.concatenate([tl, tl[::-1]])[:L] if len(tl) else np.zeros(L)  # short of floor: mirror it (it is quiet noise)
     ev = np.concatenate([ev[:q], tl * 10 ** (-66 / 20 * np.arange(L) / L)])
     far = np.abs(np.arange(len(db)) - p) >= int(0.2 / 0.005)
     if (db[far] > -3).any(): continue  # a second hit as loud as the first, before or after it: two steps, not one
    if len(ev) < int(minlen * SR): continue
    if not impact and e == nxt and e < len(x):  # a bell/whistle/horn cut by the next onset while still sounding is chopped
      tl = np.sqrt(np.mean(ev[-int(0.02 * SR):] ** 2)) / (np.max(np.abs(ev)) + 1e-9)  # (13 Dec sheet: ship bells of 0.25 s beside 4 s ones)
      if 20 * np.log10(tl + 1e-9) > -26: continue
    pk = np.max(np.abs(ev)); snr = 20 * np.log10(pk / floor)
    crest = 20 * np.log10(pk / (np.sqrt(np.mean(ev ** 2)) + 1e-9))
    if pk > 0.99 or snr < 18 or crest > crest_max: continue  # clipped, buried in the floor, or a lone click with no body
    end_rms = np.sqrt(np.mean(ev[-int(0.02 * SR):] ** 2)); decay = 20 * np.log10(end_rms / pk + 1e-9)
    out.append((snr + min(0, decay + 30), ev))
  return out

def garble(x, rng, min_s=0.12, keep_ends=False):
  """invented language from real voices (era I band speaks no Earth language): cut the recording at its syllable gaps
  (energy dips at least min_s apart) and play the syllables in a new order, joined with 12 ms equal-power crossfades.
  Voice, breath, pitch and room stay real; the words are gone."""
  import scipy.signal as _ss
  h = int(0.01 * SR); e = np.sqrt(np.convolve(x ** 2, np.ones(h) / h, 'same'))[::h]
  e = np.convolve(e, np.ones(5) / 5, 'same'); cut, _ = _ss.find_peaks(-e, distance=max(1, int(min_s / 0.01)))
  b = [0] + [int(k * h) for k in cut] + [len(x)]; seg = [x[b[i]:b[i + 1]] for i in range(len(b) - 1) if b[i + 1] - b[i] > int(0.03 * SR)]
  if len(seg) < 3: return x
  if keep_ends:  # a one-shot keeps its onset first and its die-away last (the cutter shaped those); the middle is reordered
    lv = np.array([np.sqrt(np.mean(g ** 2)) for g in seg]); last = int(np.nonzero(lv > 0.3 * lv.max())[0][-1])  # last loud syllable: it and the quiet after it stay put
    if last < 3: return x
    mid = 1 + rng.permutation(last - 1)
    if (mid == np.arange(1, last)).all(): mid = mid[::-1]
    order = np.concatenate([[0], mid, np.arange(last, len(seg))])
  else:
    order = rng.permutation(len(seg))
    if (order == np.arange(len(seg))).all(): order = order[::-1]
  k = int(0.012 * SR); t = np.linspace(0, np.pi / 2, k); out = seg[order[0]].copy()
  for i in order[1:]:
    y = seg[i]
    if len(out) > k and len(y) > k: out = np.concatenate([out[:-k], out[-k:] * np.cos(t) + y[:k] * np.sin(t), y[k:]])
    else: out = np.concatenate([out, y])
  return out

def typical(clips):
  """the build clips that sound like their own set: third-octave profile of each clip (first 12 s) vs the set's median,
  drop clips over 1.5x the set's median distance (and 6 dB); at least 3 stay, all if fewer than 4. Judged against the BUILD set only, never the bar.
  13 Dec: car idle was chained from engines heard inside the car (-15 dB above 1 kHz), leaf steps from floorboards and
  dragging feet (+17 dB under 200 Hz): they passed by < 5%. Set TYPICAL=0 to use every clip."""
  if len(clips) < 4 or os.environ.get('TYPICAL') == '0': return clips
  import scipy.signal as _ss
  f = np.fft.rfftfreq(4096, 1 / SR); prof = {}
  for k, x in clips.items():
    _, P = _ss.welch(x[:SR * 12], SR, nperseg=4096); b = []
    for lo in [50 * 2 ** (i / 3) for i in range(26)]:
      m = (f >= lo) & (f < lo * 2 ** (1 / 3)); b.append(P[m].sum() if m.any() else 1e-14)
    b = 10 * np.log10(np.array(b) / sum(b) + 1e-14); prof[k] = b
  med = np.median(list(prof.values()), 0); dist = {k: np.sqrt(np.mean((v - med) ** 2)) for k, v in prof.items()}
  lim = max(1.5 * np.median(list(dist.values())), 6.0)  # an outlier, not just the far half: shots need enough events, loops enough long clips
  best = [k for k in sorted(dist, key=dist.get) if dist[k] <= lim]
  if len(best) < 3: best = sorted(dist, key=dist.get)[:3]
  n = len(best)
  if n == len(clips): return clips
  print('typical clips: kept %d of %d (dropped %s)' % (n, len(clips), ', '.join('%s %.1f dB' % (k, dist[k]) for k in sorted(set(clips) - set(best)))), flush=True)
  return {k: clips[k] for k in best}

def eq_match(clips):
  """level every clip's low background (< 400 Hz) to the clips' median, so chained loops don't jump in rumble where one
  recording hands over to the next"""
  import scipy.signal as ss
  f = np.fft.rfftfreq(8192, 1 / SR); specs = []
  for x in clips:
    _, P = ss.welch(x, SR, nperseg=8192); specs.append(10 * np.log10(P + 1e-14))
  med = np.median(specs, 0); out = []
  for x, sp in zip(clips, specs):
    g = np.clip(med - sp, -12, 12); g = np.convolve(g, np.ones(31) / 31, 'same')  # smooth across ~180 Hz
    g = g * np.clip((400 - f) / 200, 0, 1)  # only the low background (rumble, wind on the mic) is matched: full-band matching blurred what makes wind and crickets sound like themselves (round7: both stopped passing)
    h = ss.firwin2(2047, f / (SR / 2), 10 ** (g / 20)); out.append(ss.fftconvolve(x, h, 'same'))
  return out

for c in cues:
  if (only and c['id'] not in only) or c.get('music') or c.get('source') == 'synth_only': continue
  files = sorted(glob.glob('%s/%s/*.flac' % (SHIP, c['id'])))
  if len(files) < 2: print(c['id'], 'only', len(files), 'build clips: stays synth'); continue
  info = {r['fsd_id']: r for r in meta.get(c['id'], {}).get('build', [])}
  clips = {os.path.basename(f)[:-5]: hp(sf.read(f)[0], 30) for f in files}; d = O + '/' + c['id']; os.makedirs(d, exist_ok=True)
  for f in glob.glob(d + '/*.wav'): os.remove(f)
  used = set(); rng = np.random.default_rng(1209)
  if c.get('garble') and c['kind'] == 'loop': clips = {k: garble(x, np.random.default_rng(1209 + j)) for j, (k, x) in enumerate(sorted(clips.items()))}
  if c['kind'] == 'loop':
    ids = [k for k, x in clips.items() if len(x) > 9 * SR]  # every hand-over gets the full 3 s crossfade
    import scipy.signal as _ss
    lowb = {k: 10 * np.log10(np.mean(_ss.sosfilt(_ss.butter(2, 400 / (SR / 2), output='sos'), clips[k]) ** 2) / (np.mean(clips[k] ** 2) + 1e-12) + 1e-12) for k in ids}
    if len(ids) >= 3:  # same kind of background only: a clip with no low rumble next to one full of it reads as a cut (birds, round8)
      m = np.median(list(lowb.values())); ids = [k for k in ids if abs(lowb[k] - m) < 6] or ids
    ids = list(typical({k: clips[k] for k in ids}))  # judged among the long clips only (car idle: 2 of 12 were long)
    if len(ids) < 2: print(c['id'], 'no long clips'); continue
    if os.environ.get('LOOP_MODE') == 'single' or c.get('loop_single'):  # one whole recording looped on itself: keeps one place's character intact
      # (loop_single: tonal loops (sirens, engines, hums): chaining two recordings crossfades two pitches = two sirens at once)
      best = sorted(ids, key=lambda i: -(info.get(i, {}).get('clap_prompt') or 0) - 0.002 * len(clips[i]) / SR)[:c.get('n', 1)]
      for k, i in enumerate(best):
        x = steady(clips[i]); xf = int(SR * 2); n = min(int(SR * c['dur']), len(x) - xf)
        y = loopify(x[:n + xf], n, xf); y = normalise(y - y.mean(), c['lufs'], loop=True)
        sf.write('%s/%s_%d.wav' % (d, c['id'], k + 1), y.astype(np.float32), SR, subtype='PCM_24'); used.add(i)
      json.dump([info.get(i, {'fsd_id': i}) for i in sorted(used)], open(d + '/credits.json', 'w'), indent=1)
      print(c['id'], 'single-recording loop from', best, flush=True); continue
    for k in range(c.get('n', 1)):
      n = int(SR * c['dur']); xf = int(SR * 2); y = chain(eq_match([steady(clips[i]) for i in ids]), n + xf, np.random.default_rng(1209 + k), xf=int(SR * 3))
      y = loopify(y[:n + xf], n, xf); y = normalise(y - y.mean(), c['lufs'], loop=True)
      sf.write('%s/%s_%d.wav' % (d, c['id'], k + 1), y.astype(np.float32), SR, subtype='PCM_24'); used |= set(ids)
  else:
    pool = []; clips = typical(clips)
    for i, x in clips.items():
      for score, ev in events(x, LONG.get(c['id'], WIN['shot']), MINLEN['surface'] if c.get('surface') else MINLEN.get(c['id'], 0.06), impact=bool(c.get('surface')) or c['id'].startswith('knap'), tail=TAIL.get(c['id'], 0.2), crest_max=CREST.get(c['id'], 24), first_hit=c['id'].startswith('knap')): pool.append((score, i, ev))
    if pool:  # an event far shorter than the cue's usual length was cut off (a bell's next strike, a horn's second toot)
      ln = np.percentile([len(e) for _, _, e in pool], 75); ok = [p for p in pool if len(p[2]) >= 0.3 * ln]
      if len(ok) >= c.get('n', 1): pool = ok
    pool.sort(key=lambda p: -p[0]); pick = []; per = {}
    for score, i, ev in pool:  # spread across recordings: at most ceil(n / clips) + 1 events from one clip
      if per.get(i, 0) >= max(1, c.get('n', 1) // max(1, len(clips)) + 1): continue
      pick.append((i, ev)); per[i] = per.get(i, 0) + 1
      if len(pick) >= c.get('n', 1): break
    for score, i, ev in pool:  # still short of variations: take more from any recording (different events, never the same one twice)
      if len(pick) >= c.get('n', 1): break
      if not any(e is ev for _, e in pick): pick.append((i, ev)); per[i] = per.get(i, 0) + 1
    if len(pick) < max(2, c.get('n', 1) // 2): print(c['id'], 'only', len(pick), 'clean events: stays synth'); continue
    for k, (i, ev) in enumerate(pick):
      # fade the EVENT, then pad: fading after the 50 ms pad (rounds up to 18) faded only the silence, so every event that
      # ends at the next onset (thunder, splash, door, horns...) stopped dead -> a click (13 Dec CPU pre-check: 179-655x)
      if c.get('garble'): ev = garble(ev, np.random.default_rng(1209 + k), 0.09, keep_ends=True)  # a call keeps one voice, its syllables reordered
      y = np.pad(fade(hp(ev, 25), 1.0, max(25, min(80, len(ev) / SR * 300))), (0, int(0.05 * SR)))
      if not np.isfinite(y).all() or np.max(np.abs(y)) < 1e-4: continue
      y = normalise(y, c['lufs']); y = fade(y - np.mean(y) * np.hanning(len(y)) / np.mean(np.hanning(len(y))), 0.5, 40)
      if not np.isfinite(y).all(): continue
      sf.write('%s/%s_%d.wav' % (d, c['id'], k + 1), y.astype(np.float32), SR, subtype='PCM_24'); used.add(i)
  json.dump([info.get(i, {'fsd_id': i}) for i in sorted(used)], open(d + '/credits.json', 'w'), indent=1)
  print(c['id'], 'built from', len(used), 'real recordings', flush=True)
