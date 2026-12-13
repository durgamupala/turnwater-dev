"""Sound gates: technical checks (loudness, peaks, DC, clipping, loop seams, tails, variation spread) and the real-recording
bar (our features vs the same features of real recordings of the same thing, judged by the real recordings' own spread,
and every real recording must pass the same bar leave-one-out first: the control).

  features(y, sr, cue)            -> dict of numbers (also run on refs by refs_pod.py)
  technical(files, cue)           -> list of failures
  vs_real(our_feats, ref_feats)   -> (fails, report)
CLI: python gates.py cues.json OUTDIR [ref_feats.json] -> OUTDIR/gates.json
"""
import json, os, sys, glob
import numpy as np, soundfile as sf
import scipy.signal as ss

BANDS = [50 * 2 ** (i / 3) for i in range(26)]  # 50 Hz .. 16 kHz third octaves

def click_ratio(y, sr=48000):
  """lone sample-level spikes: |second difference| over the louder of its two 10 ms sides (an attack is loud AFTER it,
  so it scores low; a digital click has quiet on both sides). Real crackle (fire, rain) reaches ~70, so the bar is the
  cue's own real recordings, not a fixed number."""
  y = np.asarray(y, dtype=np.float64); d = np.abs(np.diff(y, 2)); w = int(0.01 * sr); n = len(d)
  if n < 4 * w: return 0.0
  c = np.cumsum(np.r_[0, d]); i = np.arange(n); lo = np.clip(i - w, 0, n); hi = np.clip(i + w, 0, n); i3 = np.minimum(i + 3, n)
  side = np.maximum((c[i] - c[lo]) / np.maximum(1, i - lo), (c[hi] - c[i3]) / np.maximum(1, hi - i3))
  r = d / (side + 1e-9); r[:w] = 0; r[-w:] = 0
  r[d < 1e-3 * (np.max(np.abs(y)) + 1e-12)] = 0  # inaudible (< -60 dB of the peak): the last corner of a fade into digital silence scored 119x (13 Dec)
  return float(r.max())

def dropout_db(y, sr=48000):
  """a sudden hole in a running sound: how far a 5 ms frame sits under BOTH neighbours 20 ms away (real loops <= 35 dB)"""
  h = int(0.005 * sr); n = len(y) // h
  if n < 12: return 0.0
  e = 20 * np.log10(np.sqrt((np.asarray(y[:n * h], dtype=np.float64).reshape(n, h) ** 2).mean(1)) + 1e-9)
  nb = np.minimum(np.r_[e[4:], [e[-1]] * 4], np.r_[[e[0]] * 4, e[:-4]])
  return float((nb - e)[4:-4].max())
DROPOUT_DB = 50  # real loops measured 11 Dec: p95 25, max 35 dB (cricket pauses); a 30 ms digital gap is 150

def judged(files, cue, sr=48000):
  """what a listener (and the real recordings) actually hear. Footsteps are never heard alone: real refs are walks, and
  a lone cut step reads as a thump or a gunshot to CLAP. So footsteps are judged as walks: the variations in a walking
  rhythm (~1.8 steps/s, small timing jitter) over a faint outdoor floor. Everything else is judged file by file."""
  ys = [sf.read(p)[0] for p in files]; ys = [y.mean(1) if y.ndim > 1 else y for y in ys]
  if not cue.get('surface'): return ys
  out = []
  for k in range(2):
    rng = np.random.default_rng(7 + k); n = int(sr * 6.0); w = np.zeros(n); t = 0.3
    order = list(rng.permutation(len(ys))) * 3
    while t < 5.4 and order:
      y = ys[order.pop()] * rng.uniform(0.8, 1.0); s = int(t * sr); L = min(len(y), n - s); w[s:s + L] += y[:L]; t += 0.55 * rng.uniform(0.92, 1.08)
    fl = np.cumsum(rng.standard_normal(n)); fl = fl - np.convolve(fl, np.ones(480) / 480, 'same'); fl /= (np.std(fl) + 1e-9)
    out.append(w + 10 ** (-58 / 20) * fl)
  return out

def lufs(y, sr):
  import pyloudnorm as pyln
  if len(y) < int(0.4 * sr): y = np.pad(y, (0, int(0.4 * sr) - len(y)))
  return float(pyln.Meter(sr).integrated_loudness(y))

def true_peak(y):
  return float(20 * np.log10(np.max(np.abs(ss.resample_poly(y, 4, 1))) + 1e-12))

def env_db(y, sr, win=0.01):
  n = int(sr * win); m = len(y) // n
  return 20 * np.log10(np.sqrt(np.mean(y[:m * n].reshape(m, n) ** 2, 1)) + 1e-9)

def features(y, sr, cue):
  y = np.asarray(y, dtype=np.float64)
  if y.ndim > 1: y = y.mean(1)
  f, t, S = ss.stft(y, sr, nperseg=2048, noverlap=1536); P = np.abs(S) ** 2 + 1e-14
  tot = P.sum(0); act = tot > tot.max() * 1e-4  # active frames only (shots have silence)
  Pa = P[:, act] if act.sum() > 2 else P
  spec = Pa.mean(1)
  band = []
  for lo in BANDS:
    hi = lo * 2 ** (1 / 3); m = (f >= lo) & (f < hi); band.append(spec[m].sum() if m.any() else 1e-14)
  band = 10 * np.log10(np.array(band) / sum(band))
  cen = (f[:, None] * Pa).sum(0) / Pa.sum(0)
  flat = np.exp(np.mean(np.log(Pa), 0)) / np.mean(Pa, 0)
  cum = np.cumsum(Pa, 0) / Pa.sum(0); roll = f[np.argmax(cum >= 0.85, 0)]
  e = env_db(y, sr); ea = e[e > e.max() - 50]
  # envelope modulation spectrum (how the loudness moves: slow swells vs grain): energy share per band of env rate
  lin = 10 ** (e / 20); lin = lin - lin.mean(); ms = np.abs(np.fft.rfft(lin * np.hanning(len(lin)))) ** 2; mf = np.fft.rfftfreq(len(lin), 0.01)
  def mband(a, b): return float(ms[(mf >= a) & (mf < b)].sum())
  mods = np.array([mband(0.2, 2), mband(2, 8), mband(8, 32)]) + 1e-12; mods = 10 * np.log10(mods / mods.sum())
  # transient density: onsets per second from spectral flux peaks
  flux = np.maximum(0, np.diff(np.log(P + 1e-10), axis=1)).sum(0); thr = np.median(flux) + 2 * flux.std()
  pk, _ = ss.find_peaks(flux, height=thr, distance=3); dur = len(y) / sr
  out = {'dur': dur, 'lufs': lufs(y, sr), 'tp': true_peak(y), 'dc': float(np.mean(y)),
         'centroid': float(np.median(cen)), 'centroid_sd': float(np.std(np.log(cen + 1))), 'flatness': float(np.median(flat)),
         'rolloff': float(np.median(roll)), 'dyn_sd': float(np.std(ea)), 'mod_slow': float(mods[0]), 'mod_mid': float(mods[1]),
         'mod_fast': float(mods[2]), 'onsets_s': float(len(pk) / max(dur, 0.1)), 'band': [round(float(b), 3) for b in band],
         'click': click_ratio(y, sr)}
  if cue.get('kind') == 'shot':
    # measured around the loudest event only (real refs are often several steps/rings in one clip)
    e1 = 10 ** (env_db(y, sr, 0.001) / 20); i = int(np.argmax(e1)); pkv = e1[i]
    w = e1[max(0, i - 100):i + 1][::-1]; below = np.where(w < 0.1 * pkv)[0]
    out['attack_ms'] = float(below[0] if len(below) else len(w))
    seg = y[i * int(sr * 0.001):i * int(sr * 0.001) + int(sr * 0.6)]; ee = env_db(seg, sr, 0.005) if len(seg) >= int(sr * 0.01) else np.zeros(1)
    below = np.where(ee < ee.max() - 30)[0]
    out['decay30_ms'] = float((below[0] if len(below) else len(ee)) * 5)
  return out

# features compared to the real recordings (z against their spread); 'band' compared as a profile distance
KEYS = {'music': ['centroid', 'flatness', 'rolloff', 'dyn_sd'], 'loop': ['centroid', 'centroid_sd', 'flatness', 'rolloff', 'dyn_sd', 'mod_slow', 'mod_mid', 'mod_fast', 'onsets_s'],
        'shot': ['centroid', 'flatness', 'rolloff', 'attack_ms', 'decay30_ms']}
LOGK = {'centroid', 'rolloff', 'onsets_s', 'attack_ms', 'decay30_ms'}

FLOOR = {'centroid': 0.08, 'rolloff': 0.08, 'onsets_s': 0.15, 'attack_ms': 0.25, 'decay30_ms': 0.15, 'flatness': 0.01,
         'centroid_sd': 0.03, 'dyn_sd': 0.5, 'mod_slow': 0.5, 'mod_mid': 0.5, 'mod_fast': 0.5}
def _stats(refs, k):
  v = np.array([r[k] for r in refs if k in r], float)
  if k in LOGK: v = np.log(v + 1)
  return float(np.median(v)), max(float(np.std(v)), FLOOR.get(k, 0.05))

def _bandd(a, b): return float(np.sqrt(np.mean((np.array(a) - np.array(b)) ** 2)))

ZHARD = 4.0  # one feature this far from every real recording fails on its own

def _zs(x, refs, kind):
  z = {}
  for k in KEYS[kind]:
    if not all(k in r for r in refs) or k not in x: continue
    med, sd = _stats(refs, k); v = np.log(x[k] + 1) if k in LOGK else x[k]; z[k] = (v - med) / sd
  return z
def _dist(z): return float(np.sqrt(np.mean(np.square(list(z.values()))))) if z else 0.0

def vs_real(ours, refs, kind):
  """ours: list of feature dicts (variations), refs: feature dicts of real recordings of the same thing.
  Real recordings differ a lot (mic, distance, place), so the bar is the real cloud itself: our median sound's feature
  distance (RMS of robust z) must be within the 80th percentile of each real recording's leave-one-out distance, no
  single feature beyond ZHARD, and the spectrum shape within the refs' own leave-one-out spread."""
  rep, fails = {}, []
  if len(refs) < 4: return ['only %d real refs: no bar yet' % len(refs)], {'refs': len(refs)}
  med = {k: float(np.median([o[k] for o in ours])) for k in ours[0] if k != 'band'}
  z = _zs(med, refs, kind); rep['z'] = {k: round(float(v), 2) for k, v in z.items()}
  loo = [_dist(_zs(r, [q for j, q in enumerate(refs) if j != i], kind)) for i, r in enumerate(refs)]
  lim = max(1.0, float(np.percentile(loo, 80))); d = _dist(z); rep['feat_dist'] = round(d, 2); rep['feat_lim'] = round(lim, 2)
  if d > lim: fails.append('sound features %.1f from real (real spread %.1f): worst %s' % (d, lim, ', '.join('%s %+.1f' % kv for kv in sorted(z.items(), key=lambda kv: -abs(kv[1]))[:2])))
  for k, v in z.items():
    if abs(v) > ZHARD: fails.append('%s z %+.1f: unlike every real recording' % (k, v))
  rb = np.median([r['band'] for r in refs], 0)
  bl = [_bandd(r['band'], np.median([q['band'] for j, q in enumerate(refs) if j != i], 0)) for i, r in enumerate(refs)]
  blim = float(np.percentile(bl, 80)); bd = _bandd(np.median([o['band'] for o in ours], 0), rb)
  rep['band_dist'] = round(bd, 2); rep['band_lim'] = round(blim, 2)
  rep['band_diff'] = [round(float(x), 1) for x in (np.median([o['band'] for o in ours], 0) - rb)]
  if bd > blim: fails.append('spectrum shape %.1f dB from real (real spread %.1f)' % (bd, blim))
  rc = [r['click'] for r in refs if 'click' in r]
  if len(rc) >= 4 and 'click' in ours[0]:  # a lone click sharper than any real recording of this thing has
    oc = max(o['click'] for o in ours); rep['click'] = round(oc, 1); rep['click_lim'] = round(1.5 * max(rc), 1)
    if oc > 1.5 * max(rc): fails.append('click: a lone spike %.0fx its surroundings (real recordings at most %.0fx)' % (oc, max(rc)))
  return fails, rep

def control(refs, kind):
  """leave-one-out: each real recording judged against the others. Returns pass fraction (bar is valid if >= 0.5; ~0.65 by construction with two p80 tests, lower = refs disagree)."""
  if len(refs) < 4: return 0.0
  ok = 0
  for i, r in enumerate(refs):
    f, _ = vs_real([r], [q for j, q in enumerate(refs) if j != i], kind); ok += not f
  return ok / len(refs)

def seam(y, sr):
  """loop seam: the wrap point must not stand out from the rest of the file (sample jump, spectral flux, level)."""
  d = np.abs(np.diff(y)); jump = abs(y[0] - y[-1]); pj = float(np.percentile(d, 99.9))
  w = 1024; a = np.concatenate([y[-w:], y[:w]]); fr = lambda x: np.abs(np.fft.rfft(x * np.hanning(len(x))))
  def fluxat(x, i): return float(np.sum(np.maximum(0, np.log(fr(x[i:i + w]) + 1e-9) - np.log(fr(x[i - w:i]) + 1e-9))))
  fs = fluxat(a, w); idx = np.random.default_rng(1).integers(w, len(y) - w, 1000); fl = [fluxat(y, i) for i in idx]
  lv = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9); h = sr // 2
  l0, l1 = lv(y[:h]), lv(y[-h:]); steps = [abs(lv(y[i - h:i]) - lv(y[i:i + h])) for i in range(h, len(y) - h, h // 2)]
  bad = []
  if jump > pj: bad.append('seam sample jump %.4f > p99.9 %.4f' % (jump, pj))
  if fs > np.percentile(fl, 99.9): bad.append('seam spectral flux %.0f > p99.9 %.0f' % (fs, np.percentile(fl, 99.9)))
  if abs(l0 - l1) > max(1.0, np.percentile(steps, 95)): bad.append('seam level step %.1f dB (elsewhere p95 %.1f)' % (l0 - l1, np.percentile(steps, 95)))
  return bad

def technical(files, cue):
  bad = []; fe = []; lv = []
  for p in files:
    y, sr = sf.read(p); y = y.mean(1) if y.ndim > 1 else y; n = os.path.basename(p)
    L = lufs(y, sr); tp = true_peak(y)
    if cue['kind'] == 'loop' and abs(L - cue['lufs']) > 1.0: bad.append('%s loudness %.1f LUFS, target %d' % (n, L, cue['lufs']))
    if cue['kind'] != 'loop' and not (cue['lufs'] - 6 <= L <= cue['lufs'] + 1):  # one-shots: a sharp hit can't reach a loudness target under the peak ceiling
      bad.append('%s loudness %.1f LUFS, target %d (-6/+1 for one-shots)' % (n, L, cue['lufs']))
    lv.append(L)
    if tp > -1.0: bad.append('%s true peak %.1f dBTP > -1' % (n, tp))
    if abs(np.mean(y)) > 0.002: bad.append('%s DC offset %.4f' % (n, np.mean(y)))
    if np.mean(np.abs(y) > 0.999) > 0: bad.append('%s clipped samples' % n)
    if sr != 48000: bad.append('%s sample rate %d' % (n, sr))
    if cue['kind'] == 'loop':
      bad += ['%s %s' % (n, b) for b in seam(y, sr)]
      if len(y) / sr < 12: bad.append('%s loop only %.1f s (12 s minimum or the repeat is heard)' % (n, len(y) / sr))
      dd = dropout_db(y, sr)
      if dd > DROPOUT_DB: bad.append('%s dropout: a 5 ms hole %.0f dB under the sound around it' % (n, dd))
    else:
      if abs(y[0]) > 1e-3: bad.append('%s starts mid-wave (%.3f)' % (n, y[0]))
      if 20 * np.log10(np.sqrt(np.mean(y[-480:] ** 2)) + 1e-12) > -60: bad.append('%s tail not decayed to -60 dBFS' % n)
      if cue.get('surface') or cue['id'].startswith('knap') or cue.get('impact'):  # impacts must die away on their own, not be faded off
        h = int(0.005 * sr); fr = np.array([np.sqrt(np.mean(y[j:j + h] ** 2)) for j in range(0, len(y) - h + 1, h)]) + 1e-12
        db = 20 * np.log10(fr / fr.max()); hi = np.nonzero(db > -15)[0][-1]; lo = np.nonzero(db[hi:] < -60)[0]
        fall = (lo[0] if len(lo) else len(db) - hi) * 5  # ms from the last -15 dB moment to -60 dB
        if fall < 60: bad.append('%s cut short: falls from -15 to -60 dB in %d ms (a natural decay takes 60 ms or more)' % (n, fall))
    fe.append(y)
  if len(lv) > 1 and max(lv) - min(lv) > 3: bad.append('variations differ %.1f dB in loudness' % (max(lv) - min(lv)))
  if cue['kind'] == 'shot' and len(fe) > 1:
    m = min(len(x) for x in fe); cs = [abs(np.corrcoef(fe[i][:m], fe[j][:m])[0, 1]) for i in range(len(fe)) for j in range(i + 1, len(fe))]
    if max(cs) > 0.9: bad.append('variations nearly identical (corr %.2f): repeats will be heard' % max(cs))
    if len(fe) < cue.get('n', 1): bad.append('only %d of %d variations' % (len(fe), cue['n']))
    ln = [len(x) for x in fe]  # one variation far shorter than the others was cut off (gates passed 0.25 s ship bells beside 4 s ones)
    if min(ln) < 0.3 * max(ln) and max(ln) > 0.5 * 48000: bad.append('a variation is %.2f s beside %.2f s: cut off' % (min(ln) / 48000, max(ln) / 48000))
  return bad

if __name__ == '__main__':
  cues = json.load(open(sys.argv[1]))['cues']; OUT = sys.argv[2]
  rf = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and os.path.exists(sys.argv[3]) else {}
  res = {}
  for c in cues:
    files = sorted(glob.glob('%s/%s/*.wav' % (OUT, c['id'])))
    if not files: continue
    tech = technical(files, c); ours = [features(y, 48000, c) for y in judged(files, c)]
    refs = rf.get(c['id'], []); ctrl = control(refs, c['kind'])
    real_f, rep = vs_real(ours, refs, c['kind'])
    if refs and ctrl < 0.5: real_f = ['real-recording control passes only %.0f%%: bar not valid yet' % (100 * ctrl)] + real_f
    res[c['id']] = {'technical': tech, 'real': real_f, 'report': rep, 'control': round(ctrl, 2), 'refs': len(refs),
                    'pass_technical': not tech, 'pass_real': bool(refs) and not real_f}
    print('%-20s tech %-4s real %-4s ctrl %.2f %s' % (c['id'], 'ok' if not tech else 'FAIL', 'ok' if res[c['id']]['pass_real'] else 'FAIL', ctrl, (tech + real_f)[:3]))
  json.dump(res, open(OUT + '/gates.json', 'w'), indent=1)
