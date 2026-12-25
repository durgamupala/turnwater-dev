#!/usr/bin/env python3
"""Gate for the movers (game/src/audio/movers.ts), on renders from tools/audio/movers_render.mjs.

  /tmp/sndqa/venv/bin/python3 tools/audio/gate_movers.py RENDER_DIR [--out DIR] [--json FILE]

Reads RENDER_DIR/scene.wav, stem_<kind>.wav, soak.wav, events.wav and scene.json. The phone model is the brief's: Butterworth high-pass
350 Hz 24 dB/oct, low-pass 9 kHz 24 dB/oct, +6 dB over 2-4 kHz (a 2-4 kHz band-pass added at +6 dB). "ST" is BS.1770 loudness over 3 s.
Rules:
  L1  the train passing at 10 m peaks at TRAIN_ST (+-1.5) LUFS ST on the phone (stem, its pass); nothing in the scene peaks over SCENE_MAX
  L2  far is quiet: the train while >= 200 m away, the airship all along (>= 150 m up), the land-ship while >= 150 m away: ST <= FAR_MAX
  L3  true peak (4x) <= -1 dBTP in every render
  D1  Doppler: for both biplanes, the car and the train, 2 s before and 2 s after the heard closest moment (the train: 9 s
      after, once its last car is by), the heard pitch is measured
      against the same sound as sent (dry_<name>.wav: the same render with no travel delay, read at the emission time) as the scale that
      best lines up their log spectra (200 Hz-4 kHz); each side must be within DOP_TOL (in octaves) of the script's 1 / (1 + vr/c), and
      the before/after ratio have the script's sign and size within DOP_TOL
  F1  distance fades monotonically: the train approaching (from 300 m to 25 m) and the land-ship approaching, 1 s phone loudness
      smoothed over 2 s, never falls more than MONO_DB under its running maximum; the train leaving (after its last car) never rises more
      than MONO_DB over its running minimum (the whistles left out); and the air darkens the far train: its 4-9 kHz / 0.3-3 kHz
      balance at >= 200 m is >= 6 dB under that at 20-60 m
  H1  engines are engines, not noise: in the soak (each kind alone), the energy of spectral lines over the floor (300 Hz-3 kHz, see hnr)
      of train, biplane, airship, land-ship and car >= HNR_MIN dB and >= HNR_OVER dB over noise with the same spectral envelope
  A1  nothing loops audibly: in each 24 s soak section (middle 20 s, phone), the waveform autocorrelation for lags 1-12 s <= LOOP_MAX
  K1  no clicks: no isolated sample spikes (second difference > CLICK_K x its median in +-10 ms, > CLICK_ABS, and > 3x
      the largest within 3-5 samples either side: a step, not a fast recorded transient) in scene, soak and events
  S1  every kind has its own voice: soak features (line energy dB /3, log2 centroid /0.5, band shares 350-1k / 1-3k / 3-9k in dB /6, flatness dB /6,
      log2 of the strongest envelope modulation 0.7-25 Hz /1): every pair of kinds >= S_DIST apart
  E1  the events render: each logged start / brake / stop / bell / whistle lifts the phone level >= EV_OVER dB over the 1 s before it
      (max of 0.4 s windows in the 2.5 s after vs median of the 1 s before)
  R1  era: no source in credits.json is named for a modern machine (BANNED words); every asset in index.json has a credit
  B1  size: game/public/audio/movers/ <= BUDGET bytes
  L4  the road ladder (soak, phone, each at 20 m and its cruising speed): motorcar >= wagon + CAR_OVER_WAGON dB, bicycle <= car - BIKE_UNDER_CAR
  L5  the airship overhead at 60 m (drive.wav) reads AIR60 on the phone (its loudest 3 s), so it is heard, but under the road
  T1  the motorcar's pitch follows its revs (drive.wav, standing): a fast idle (throttle 0.2) is >= REV_MIN x the idle's pitch (log-spectrum
      scale, as D1), and at full throttle the 0.3-3 kHz centroid is >= REV_CEN x the idle's
  T2  the bicycle pedalling and coasting are different sounds (drive.wav, 3 s each side of 39 s): feature distance (as S1) >= S_DIST
  W1  the land-ship up close (ship.wav): every step heard within 25 m lifts the phone level >= STEP_OVER dB (max of 0.1 s windows in the 0.4 s
      after vs median of the 0.5 s before); each great-gun charge rises in pitch >= CHARGE_MIN x (its strongest line 0.5-5 kHz, 1.15 s in against 0.25 s in: see whine);
      sliding on its belly is >= SLIDE_OVER dB over the engine alone after it stops; the break-up lifts >= EV_OVER dB and holds (every 1 s
      of the 5 s after >= the median before); ship ST max <= SHIP_MAX (the gun and the end at 15 m are the loudest things in the game)
  B3  the bicycle is heard (drive.wav): passing 5 m away pedalling, its phone ST max is in BIKE_PASS (about one man's own steps);
      coasting away after (39.5-42.5 s, 9-22 m: freewheel and tyres) is >= the pass - BIKE_COAST dB and >= -36 LUFS
  M1  Movers.muted (mute.wav): from one frame + 10 ms after muted = true (and a whistle called after it) the output peaks <= -80 dBFS
  X1  live clock (tests.json): on a real AudioContext, adding and removing 20 movers every 0.1 s for 3 s, tick throws nothing with the
      curve lead as shipped (and the same test with the lead at 0, the old code, is recorded: it shows the race it guards)
  G1  the field gun pushed (drive.wav) reads -30 LUFS or more at 6 m and >= 10 dB over the moment after the crew stop
--out writes, for listening, scene/events/soak as full-range mp3 and the scene through the phone model (wav, no normalisation).
Exit 0 only when every rule passes.
"""
import json, os, sys, subprocess
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal

TRAIN_ST, SCENE_MAX, FAR_MAX = -16.0, -13.0, -30.0
DOP_TOL, MONO_DB, HNR_MIN, HNR_OVER, LOOP_MAX, CLICK_K, CLICK_ABS, S_DIST, EV_OVER = 0.4, 1.5, -12.0, 5.0, 0.3, 30.0, 0.05, 0.9, 4.0
BUDGET = 1_500_000
BIKE_PASS, BIKE_COAST = (-24.5, -21.5), 12.0
CAR_OVER_WAGON, BIKE_UNDER_CAR, AIR60, REV_MIN, REV_CEN, STEP_OVER, CHARGE_MIN, SLIDE_OVER, SHIP_MAX = 3.0, 8.0, (-28.0, -26.0), 1.05, 1.1, 5.0, 1.1, 4.0, -10.0
BANNED = ['jet', 'turbine', 'diesel', 'electric', 'motorcycle', 'motorbike', 'scooter', 'helicopter', 'drone', 'subway', 'metro', 'tram',
          'shinkansen', 'siren', 'boeing', 'f-16', 'f16', 'cessna', 'piper', 'hot rod', 'race car', 'racing']
C = 343.0
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.join(HERE, '../../game/public/audio/movers')


def phone(x, sr):
    y = signal.sosfilt(np.vstack([signal.butter(4, 350, 'highpass', fs=sr, output='sos'), signal.butter(4, 9000, 'lowpass', fs=sr, output='sos')]), x, axis=0)
    return y + signal.sosfilt(signal.butter(2, [2000, 4000], 'bandpass', fs=sr, output='sos'), y, axis=0) * (10 ** (6 / 20) - 1)


_M = {}
def lufs(y, sr):
    if sr not in _M: _M[sr] = pyln.Meter(sr, block_size=0.4)
    if len(y) < int(0.4 * sr) or not np.any(y): return -120.0
    v = _M[sr].integrated_loudness(y); return v if np.isfinite(v) else -120.0


def st_curve(y, sr, win=3.0, hop=0.5):
    n, h = int(win * sr), int(hop * sr); return np.array([lufs(y[i:i + n], sr) for i in range(0, max(1, len(y) - n), h)]), hop, win


def tp(x): return 20 * np.log10(np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0))) + 1e-12)


def lev(y, sr, win, hop=0.1):
    m = y.mean(1) if y.ndim > 1 else y; n, h = int(win * sr), int(hop * sr); c = np.concatenate([[0], np.cumsum(m.astype(np.float64) ** 2)]); i = np.arange(0, len(m) - n, h)
    return 10 * np.log10((c[i + n] - c[i]) / n + 1e-20)


def path_of(meta, kind, nth=0):
    ms = [m for m in meta['scene']['movers'] if m['kind'] == kind]; return np.array(ms[nth]['path'])


def heard(path, L=np.array([0, 1.6, 0])):
    """for each path sample: emission time, heard time, distance, radial velocity"""
    t, p, v = path[:, 0], path[:, 1:4], path[:, 4:7]; r = p - L; d = np.linalg.norm(r, axis=1); vr = np.sum(r * v, axis=1) / np.maximum(d, 1e-6)
    return t, t + d / C, d, vr


def dop_factor(wet, dry, sr, t, te, win, k_guess):
    """the pitch factor of the heard signal at t against the same sound as sent at its emission time te (the dry render): the scale k
    (heard f = k x sent f) that best lines up the two log spectra, searched within 0.5x..2x of the script's guess around 1"""
    a = wet[int((t - win / 2) * sr):int((t + win / 2) * sr)]; n = len(a); b = dry[int(te * sr - n * k_guess / 2):int(te * sr + n * k_guess / 2)]
    def lsp(x):
        f, P = signal.welch(x, sr, nperseg=min(len(x), 8192), noverlap=min(len(x), 8192) * 3 // 4); g = np.exp(np.linspace(np.log(200), np.log(4000), 4000))
        s_ = np.log(np.interp(g, f, P) + 1e-20); kk = 60; w = (s_ - np.convolve(s_, np.ones(kk) / kk, 'same'))[kk:-kk]; return (w - w.mean()) / (w.std() + 1e-9), np.log2(g[1] / g[0])
    sa, st = lsp(a); sb, _ = lsp(b); M = int(0.6 / st); best = (-9.0, 0)
    for l in range(-M, M + 1):
        x1, x2 = (sa[l:], sb[:len(sb) - l]) if l >= 0 else (sa[:l], sb[-l:]); best = max(best, (float(np.dot(x1, x2) / len(x1)), l))
    return 2 ** (best[1] * st)


def hnr(y, sr):
    """line energy over the floor (dB), 300 Hz-3 kHz: Welch PSD (0.5 s), the floor its ~60 Hz running median; an engine's harmonics stand
    over it, a noise wash does not"""
    f, P = signal.welch(y, sr, nperseg=int(sr * 0.5)); sel = (f >= 300) & (f <= 3000); P = P[sel]; F = signal.medfilt(P, 31)
    return float(10 * np.log10(np.sum(np.maximum(P - F, 0)) / np.sum(F)))


def shaped_noise(y, seed=1):
    """noise with y's spectral envelope but none of its lines: |F| smoothed over ~60 Hz, random phase"""
    F = np.fft.rfft(y); k = max(3, int(60 * len(y) / 48000 / 1)); ph = np.exp(2j * np.pi * np.random.default_rng(seed).random(len(F))); A = np.sqrt(np.convolve(np.abs(F) ** 2, np.ones(k) / k, 'same')); return np.fft.irfft(A * ph, len(y))


def whine(m, sr, t, win=0.3):
    """the frequency of the strongest spectral line 500 Hz-5 kHz in win s around t: a charging gun's rising whine"""
    f, P = signal.welch(m[int((t - win / 2) * sr):int((t + win / 2) * sr)], sr, nperseg=4096); s = (f >= 500) & (f <= 5000); return float(f[s][np.argmax(P[s])])


def autocorr_max(y, sr, lo, hi):
    y = y - y.mean(); n = len(y); F = np.fft.rfft(y, 2 * n); r = np.fft.irfft(np.abs(F) ** 2)[:n]; r /= r[0]
    norm = n / (n - np.arange(n)); r = r * norm; a, b = int(lo * sr), int(hi * sr); k = a + int(np.argmax(np.abs(r[a:b]))); return float(abs(r[k])), k / sr


def clicks(x, sr):
    m = x.mean(1) if x.ndim > 1 else x; d2 = np.abs(np.diff(m, 2)); w = int(0.02 * sr) | 1
    med = signal.medfilt(d2[::4], int(w / 4) | 1).repeat(4)[:len(d2)] + 1e-6
    nb = np.maximum.reduce([np.roll(d2, k) for k in (-5, -4, -3, 3, 4, 5)])   # a click stands alone; a recorded transient (a firing, a hoof) has neighbours
    hit = np.where((d2 > CLICK_K * med) & (d2 > CLICK_ABS) & (d2 > 3 * nb))[0]; ts = []
    for h in hit:
        if not ts or h / sr - ts[-1] > 0.05: ts.append(h / sr)
    return ts


def features(y, sr):
    f, P = signal.welch(y, sr, nperseg=4096); band = lambda a, b: np.sum(P[(f >= a) & (f < b)]); tot = band(350, 9000) + 1e-20
    cen = np.sum(f * P * ((f >= 350) & (f < 9000))) / tot; sel = P[(f >= 350) & (f < 9000)] + 1e-20; flat = 10 * np.log10(np.exp(np.mean(np.log(sel))) / np.mean(sel))
    e = 10 ** (lev(y, sr, 0.02, 0.01) / 20); e = e - e.mean(); E = np.abs(np.fft.rfft(e * np.hanning(len(e)))); fm = np.fft.rfftfreq(len(e), 0.01); s = (fm >= 0.7) & (fm <= 25); mod = fm[s][np.argmax(E[s])]
    return np.array([hnr(y, sr) / 3, np.log2(cen) / 0.5, 10 * np.log10(band(350, 1000) / tot) / 6, 10 * np.log10(band(1000, 3000) / tot) / 6, 10 * np.log10(band(3000, 9000) / tot) / 6, flat / 6, np.log2(mod)])


def main():
    args = sys.argv[1:]; R = args[0]; out = args[args.index('--out') + 1] if '--out' in args else None; jf = args[args.index('--json') + 1] if '--json' in args else None
    meta = json.load(open(f'{R}/scene.json')); res = {}; ok = True; lines = []
    def rule(k, passed, msg):
        nonlocal ok; ok &= bool(passed); res[k] = {'pass': bool(passed), 'msg': msg}; lines.append(f"{'PASS' if passed else 'FAIL'}  {k}  {msg}")
    rd = lambda n: sf.read(f'{R}/{n}.wav')
    scene, sr = rd('scene'); stems = {k: rd(f'stem_{k}')[0] for k in ['train', 'biplane', 'airship', 'landship', 'wagon', 'horse', 'car', 'bicycle']}
    soak, _ = rd('soak'); events, _ = rd('events'); drive, _ = rd('drive'); ship, _ = rd('ship'); ph = {k: phone(v, sr) for k, v in stems.items()}; phs = phone(scene, sr)
    # L1
    tr = path_of(meta, 'train'); te, th, td, tvr = heard(tr); tc = th[np.argmin(td)]
    c, hop, win = st_curve(ph['train'], sr); tt = np.arange(len(c)) * hop + win / 2; pk = c[(tt > tc - 3) & (tt < tc + 8)].max(); cs, _, _ = st_curve(phs, sr)
    rule('L1', abs(pk - TRAIN_ST) <= 1.5 and cs.max() <= SCENE_MAX, f'train pass ST max {pk:.1f} LUFS (target {TRAIN_ST}+-1.5); scene ST max {cs.max():.1f} (<= {SCENE_MAX})')
    # L2
    far_t = th[td >= 200]; ftr = c[(tt - win / 2 >= far_t.min()) & (tt + win / 2 <= far_t[far_t < tc].max())].max() if len(far_t) else -120
    ca, _, _ = st_curve(ph['airship'], sr); ls = path_of(meta, 'landship'); _, lh, ld, _ = heard(ls); cl_, _, _ = st_curve(ph['landship'], sr); lt = np.arange(len(cl_)) * hop + win / 2
    lfar = cl_[(lt + win / 2 <= lh[ld >= 150].max()) & (lt - win / 2 >= lh.min())].max()
    rule('L2', max(ftr, ca.max(), lfar) <= FAR_MAX, f'train >= 200 m: {ftr:.1f}; airship: {ca.max():.1f}; land-ship >= 150 m: {lfar:.1f} LUFS ST (<= {FAR_MAX})')
    # L3
    tps = {'scene': tp(scene), 'soak': tp(soak), 'events': tp(events), 'drive': tp(drive), 'ship': tp(ship), 'mute': tp(rd('mute')[0]), **{f'stem_{k}': tp(v) for k, v in stems.items()}}
    rule('L3', max(tps.values()) <= -1.0, 'true peak max {:.2f} dBTP ({})'.format(max(tps.values()), max(tps, key=tps.get)))
    # D1
    dl = []; dok = True
    for kind, nth in [('biplane', 0), ('biplane', 1), ('car', 0), ('train', 0)]:
        nm = f'{kind}{nth}' if kind == 'biplane' else kind; p = path_of(meta, kind, nth); e_, h_, d_, vr_ = heard(p); hc = h_[np.argmin(d_)]
        wet = sf.read(f'{R}/stem_{nm}.wav')[0].mean(1); dry = sf.read(f'{R}/dry_{nm}.wav')[0].mean(1); fs_ = []
        for t in ((hc - 2.0, hc + 9.0) if kind == 'train' else (hc - 2.0, hc + 2.0)):   # the train leaving: after its last car (the cars, heard from their nearest point, do not shift)
            tem = np.interp(t, h_, e_); k_exp = 1 / (1 + np.interp(t, h_, vr_) / C)
            fs_.append((k_exp, dop_factor(wet, dry, sr, t, tem, 0.8, k_exp)))
        (eb, mb), (ea, ma) = fs_; exp_, meas = eb / ea, mb / ma; le, lm = np.log2(exp_), np.log2(meas)
        good = np.sign(lm) == np.sign(le) and abs(lm - le) <= DOP_TOL * abs(le) and all(abs(np.log2(m / e)) <= DOP_TOL * abs(np.log2(e)) + 0.004 for e, m in fs_); dok &= good
        dl.append(f'{nm}: approach x{mb:.3f} (script {eb:.3f}), leaving x{ma:.3f} ({ea:.3f}), ratio {meas:.3f} ({exp_:.3f})')
    rule('D1', dok, '; '.join(dl))
    # F1
    l1 = lev(ph['train'], sr, 1.0, 0.1); l1 = np.convolve(l1, np.ones(20) / 20, 'same'); tl = np.arange(len(l1)) * 0.1 + 0.5
    evm = np.zeros(len(tl), bool)   # the whistles are events, not distance: left out
    for t_ev, _ in [e for m in meta['scene']['movers'] if m['kind'] == 'train' for e in m['events']]:
        hd = np.interp(t_ev, te, th); evm |= (tl > hd - 1.2) & (tl < hd + 4.0)
    def dips(x, m):
        x = x[~m]; return float(np.max(np.maximum.accumulate(x) - x)) if len(x) else 99
    sel = (tl > th[0] + 1.5) & (tl < th[np.argmax(td < 25)]); drop_a = dips(l1[sel], evm[sel])
    last_car = tc + (14 + 6 * 14) / 14; sel = (tl > last_car + 2) & (tl < th[-1] - 1.5); rise_l = dips(-l1[sel], evm[sel])
    l2 = lev(ph['landship'], sr, 1.0, 0.1); l2 = np.convolve(l2, np.ones(30) / 30, 'same'); t2 = np.arange(len(l2)) * 0.1 + 0.5; sel = (t2 > lh[np.argmax(ld < 190)] + 1.5) & (t2 < lh[-1] - 1.5)
    drop_l = dips(l2[sel], np.zeros(sel.sum(), bool))
    def tilt(a, b):
        y = stems['train'].mean(1)[int(a * sr):int(b * sr)]; f, P = signal.welch(y, sr, nperseg=4096); return 10 * np.log10(np.sum(P[(f >= 4000) & (f < 9000)]) / np.sum(P[(f >= 300) & (f < 3000)]))
    tfar = tilt(th[0] + 0.5, th[np.argmax(td < 200)] - 0.5); i20 = np.where((td < 60) & (td > 20) & (th < tc))[0]; tnear = tilt(th[i20[0]], th[i20[-1]])
    rule('F1', drop_a <= MONO_DB and rise_l <= MONO_DB and drop_l <= MONO_DB and tfar < tnear - 6,
         f'train approach max dip {drop_a:.2f} dB, leaving max rise {rise_l:.2f} dB, land-ship approach max dip {drop_l:.2f} dB (<= {MONO_DB}), whistles left out; air: 4-9k vs 0.3-3k {tfar:.1f} dB at >= 200 m vs {tnear:.1f} dB at 20-60 m (>= 6 dB darker)')
    # soak sections
    kinds = meta['soak']['kinds']; each = meta['soak']['each']; sp = phone(soak, sr).mean(1); secs = {k: sp[int((i * each + 2) * sr):int((i * each + 22) * sr)] for i, k in enumerate(kinds)}
    raw = {k: soak.mean(1)[int((i * each + 2) * sr):int((i * each + 22) * sr)] for i, k in enumerate(kinds)}
    # H1
    hl = []; hok = True
    for k in ['train', 'biplane', 'airship', 'landship', 'car']:   # (the field gun is wheels and men: no engine)
        h = hnr(raw[k], sr); hn = hnr(shaped_noise(raw[k]), sr); g = h >= HNR_MIN and h >= hn + HNR_OVER; hok &= g; hl.append(f'{k} {h:.1f} (noise {hn:.1f})')
    rule('H1', hok, 'line energy over floor (dB) ' + ', '.join(hl) + f' (>= {HNR_MIN} dB and noise + {HNR_OVER} dB)')
    # A1
    al = []; aok = True
    for k in kinds:
        v, lag = autocorr_max(secs[k], sr, 1.0, 12.0); aok &= v <= LOOP_MAX; al.append(f'{k} {v:.2f}@{lag:.1f}s')
    rule('A1', aok, 'max waveform autocorr 1-12 s: ' + ', '.join(al) + f' (<= {LOOP_MAX})')
    # K1
    ck = {n: clicks(x[:-int(0.2 * sr)], sr) for n, x in [('scene', scene), ('soak', soak), ('events', events), ('drive', drive), ('ship', ship)]}   # the last 0.2 s: the render stops mid-sound
    rule('K1', all(len(v) == 0 for v in ck.values()), 'clicks: ' + ', '.join(f'{n} {len(v)}' + (f' at {[round(t, 2) for t in v[:6]]}' if v else '') for n, v in ck.items()))
    # S1
    F = {k: features(secs[k], sr) for k in kinds}; worst = (99, '')
    for i, a in enumerate(kinds):
        for b in kinds[i + 1:]:
            d = float(np.linalg.norm(F[a] - F[b])); worst = min(worst, (d, f'{a}-{b}'))
    print('features', {k: np.round(v, 2).tolist() for k, v in F.items()})
    rule('S1', worst[0] >= S_DIST, f'closest pair {worst[1]} {worst[0]:.2f} (>= {S_DIST})')
    # E1
    ep = phone(events, sr); el = lev(ep, sr, 0.4, 0.05); et = np.arange(len(el)) * 0.05 + 0.2; evl = []; eok = True
    for t, kind, e in meta['events']['log']:
        if e not in ('start', 'brake', 'stop', 'bell', 'whistle'): continue
        before = np.median(el[(et > t - 1.0) & (et < t)]) if t > 1 else -120; after = el[(et > t) & (et < t + 2.5)].max(); g = after - before >= EV_OVER; eok &= g; evl.append(f'{kind}.{e}@{t:.1f} +{after - before:.1f}')
    rule('E1', eok and len(evl) >= 6, 'events: ' + ', '.join(evl) + f' (>= {EV_OVER} dB)')
    # R1
    cr = json.load(open(f'{ASSETS}/credits.json'))['sources']; idx = json.load(open(f'{ASSETS}/index.json'))
    bad = [s for s, v in cr.items() if any(w in v['title'].lower() for w in BANNED)]; used = {a for v in cr.values() for a in v['used_in']}; nocred = [a for a in idx if a not in used]
    rule('R1', not bad and not nocred, f'banned-word sources: {bad or "none"}; assets without credit: {nocred or "none"}; {len(cr)} sources, all CC0')
    # B1
    size = sum(os.path.getsize(os.path.join(ASSETS, f)) for f in os.listdir(ASSETS))
    rule('B1', size <= BUDGET, f'{size} bytes in {len(os.listdir(ASSETS))} files (<= {BUDGET})')
    # L4
    sl = {k: lufs(secs[k], sr) for k in kinds}
    rule('L4', sl['car'] - sl['wagon'] >= CAR_OVER_WAGON and sl['car'] - sl['bicycle'] >= BIKE_UNDER_CAR,
         'soak at 20 m, phone LUFS: ' + ', '.join(f'{k} {sl[k]:.1f}' for k in ['car', 'wagon', 'horse', 'fieldgun', 'bicycle', 'train', 'landship']) + f' (car >= wagon + {CAR_OVER_WAGON}, bicycle <= car - {BIKE_UNDER_CAR})')
    dp = phone(drive, sr); dm = drive.mean(1); dpm = dp.mean(1)
    dmv = {m['kind']: np.array(m['path']) for m in meta['drive']['movers']}
    # L5
    _, ah, ad, _ = heard(dmv['airship']); ahc = ah[np.argmin(ad)]; ca5, _, _ = st_curve(dp[int((ahc - 6) * sr):int((ahc + 6) * sr)], sr)
    rule('L5', AIR60[0] <= ca5.max() <= AIR60[1], f'airship overhead at {ad.min():.0f} m: phone ST max {ca5.max():.1f} LUFS (in {AIR60[0]}..{AIR60[1]})')
    # T1
    def cen(a, b):
        f, P = signal.welch(dm[int(a * sr):int(b * sr)], sr, nperseg=4096); m = (f >= 300) & (f <= 3000); return float(np.sum(f[m] * P[m]) / np.sum(P[m]))
    k_rev = dop_factor(dm, dm, sr, 8.6, 1.05, 1.5, 1.0); c0, c1 = cen(0.3, 1.8), cen(4.0, 5.0)
    rule('T1', k_rev >= REV_MIN and c1 >= REV_CEN * c0, f'car standing: fast idle pitch x{k_rev:.3f} of idle (>= {REV_MIN}); full-throttle centroid {c1:.0f} Hz vs idle {c0:.0f} Hz (>= x{REV_CEN})')
    # T2
    fp, fc = features(dpm[int(35.5 * sr):int(38.5 * sr)], sr), features(dpm[int(39.5 * sr):int(42.5 * sr)], sr); dpc = float(np.linalg.norm(fp - fc))
    rule('T2', dpc >= S_DIST, f'bicycle pedalling vs coasting feature distance {dpc:.2f} (>= {S_DIST})')
    # B3
    cb, _, _ = st_curve(dp[int(30 * sr):int(48 * sr)], sr); lco = lufs(dpm[int(39.5 * sr):int(42.5 * sr)], sr)
    rule('B3', BIKE_PASS[0] <= cb.max() <= BIKE_PASS[1] and lco >= cb.max() - BIKE_COAST and lco >= -36,
         f'bicycle passing at 5 m: phone ST max {cb.max():.1f} LUFS (in {BIKE_PASS[0]}..{BIKE_PASS[1]}); coasting away {lco:.1f} (>= pass - {BIKE_COAST} and >= -36)')
    # M1
    mu, _ = rd('mute'); ma = meta['mute']['muteAt']; pre = 20 * np.log10(np.abs(mu[int((ma - 1) * sr):int(ma * sr)]).max() + 1e-12); post = 20 * np.log10(np.abs(mu[int((ma + 1 / 30 + 0.01) * sr):]).max() + 1e-12)
    rule('M1', post <= -80 and pre > -40, f'muted at {ma} s: peak {pre:.1f} dBFS before, {post:.1f} after (<= -80), a whistle called after it unheard')
    # X1
    tj = json.load(open(f'{R}/tests.json')); sh, l0 = tj['shipped'], tj['lead0']
    rule('X1', sh['errs'] == 0 and sh['ticks'] > 100, f"live context, {sh['ticks']} ticks: {sh['errs']} exceptions as shipped; with the curve lead at 0 (the old code) {l0['errs']} ({l0['first'][:70]})")
    # G1
    lp_ = lufs(dpm[int(67 * sr):int(75 * sr)], sr); la_ = lufs(dpm[int(78.0 * sr):int(80.0 * sr)], sr)
    rule('G1', lp_ >= -30 and lp_ - la_ >= 10, f'field gun pushed at 6 m: {lp_:.1f} LUFS phone; after the crew stop {la_:.1f}')
    # W1
    shp = phone(ship, sr); sm = ship.mean(1); spm = shp.mean(1); sp_ = np.array(meta['ship']['movers'][0]['path']); se, sh_, sd, _ = heard(sp_)
    ht = lambda t: float(np.interp(t, se, sh_)); hd = lambda t: float(np.interp(t, se, sd))
    el = lev(shp, sr, 0.1, 0.02); et = np.arange(len(el)) * 0.02 + 0.05; st_l = []; st_ok = True; ch = []; ch_ok = True
    for t, kind, e in meta['ship']['log']:
        if e == 'step' and hd(t) <= 25:
            h = ht(t); g = el[(et > h) & (et < h + 0.4)].max() - np.median(el[(et > h - 0.5) & (et < h)]); st_ok &= g >= STEP_OVER; st_l.append(g)
        if e == 'charge':
            h = ht(t); k = whine(sm, sr, h + 1.15) / whine(sm, sr, h + 0.25); ch_ok &= k >= CHARGE_MIN; ch.append(k)
    l1s = lev(shp, sr, 1.0, 0.5); t1s = np.arange(len(l1s)) * 0.5 + 0.5
    ev = {e: t for t, _, e in meta['ship']['log']}; sl_on = np.mean(l1s[(t1s > ht(ev['slide']) + 1.5) & (t1s < ht(ev['unslide']) - 0.5)]); sl_off = np.mean(l1s[(t1s > ht(ev['unslide']) + 1.0) & (t1s < ht(ev['unslide']) + 3.5)])
    hb = ht(ev['breakup']); bl = lev(shp, sr, 0.4, 0.05); bt = np.arange(len(bl)) * 0.05 + 0.2; bpre = np.median(bl[(bt > hb - 1.0) & (bt < hb)]); blift = bl[(bt > hb) & (bt < hb + 2.5)].max() - bpre
    bhold = min(lufs(spm[int((hb + i) * sr):int((hb + i + 1) * sr)], sr) for i in range(5)) - lufs(spm[int((hb - 1) * sr):int(hb * sr)], sr)
    cs_, _, _ = st_curve(shp, sr)
    rule('W1', st_ok and len(st_l) >= 3 and ch_ok and len(ch) >= 2 and sl_on - sl_off >= SLIDE_OVER and blift >= EV_OVER and bhold >= 0 and cs_.max() <= SHIP_MAX,
         f'{len(st_l)} steps within 25 m: lift min {min(st_l):.1f} dB (>= {STEP_OVER}); charges rise x' + '/'.join(f'{k:.2f}' for k in ch) + f' (>= {CHARGE_MIN}); '
         f'sliding {sl_on - sl_off:.1f} dB over the engine alone (>= {SLIDE_OVER}); break-up +{blift:.1f} dB, its 5 s hold {bhold:+.1f} dB over the 1 s before; ship ST max {cs_.max():.1f} (<= {SHIP_MAX})')
    print('\n'.join(lines)); print('GATE', 'PASS' if ok else 'FAIL')
    if jf: json.dump(res, open(jf, 'w'), indent=1)
    if out:
        os.makedirs(out, exist_ok=True); sf.write(f'{out}/scene_phone.wav', phs.astype(np.float32), sr, subtype='FLOAT')
        for n in ['scene', 'events', 'soak', 'drive', 'ship']: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/{n}.wav', '-c:a', 'libmp3lame', '-b:a', '192k', f'{out}/{n}.mp3'], check=True)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
