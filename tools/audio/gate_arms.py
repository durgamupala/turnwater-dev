#!/usr/bin/env python3
"""Gate for the arms battle's sound (firefight.html?arms, game/src/next/armsound.ts), on renders from tools/audio/arms_render.mjs.

  /tmp/sndqa/venv/bin/python3 tools/audio/gate_arms.py DIR [NAME] [--json OUT] [--phone]

Reads DIR/NAME.wav (the scripted battle), NAME_bed.wav (field() only), NAME_warn.wav (field() + early() only), NAME_cues.wav (every cue alone)
and NAME.json. The phone is the brief's: high-pass 350 Hz 24 dB/oct, low-pass 9 kHz 24 dB/oct, +6 dB over 2-4 kHz. Levels are the phone mix,
mono, 50 ms RMS every 10 ms ("pk" = loudest in a window; a moment's window is the 0.6 s after it, cut at the next scripted moment of another kind). Rules:
  L1  integrated loudness of the battle, phone: -17 to -15 LUFS;  L2  true peak (4x) of the full-band render <= -1 dBTP
  L3  no clicks: no isolated sample spikes (2nd difference > CLICK_K x its local RMS and > 0.01), no sudden cuts (a 10 ms level held within 6 dB for
      60 ms, above -40 dBFS, then falling > 18 dB in 20 ms); L4  nothing loops audibly: the bed's waveform autocorrelation (phone, 20 s of it) <= LOOP_MAX for lags 0.3-10 s
  W1  the three weapons are different voices (cue sheet, 3 shots each): features = log2 spectral centroid (/0.5 octave), onsets in the first 1.5 s (/3),
      log2 of the time within 20 dB of the peak (/1); every pair of weapons >= W_DIST apart (Euclidean),
      and their centroids fall rifles > machine gun > cannon, each >= CEN_STEP x the next (crack high, rattle middle, boom low)
  W2  own fire on top: the 3 loudest moments of the battle (pk 0.6 s) are all yours (own fire or your blows landing), and each weapon's median peak
      is >= OWN_OVER dB over the median of their volleys and over their gun's report, and >= 1 dB over the loudest enemy moment
      (their shell or volley landing on you, their riders' crash)
  R1  each loaded cue in the battle peaks (0.8 s; it plays the frame its badge glows, at most 0.28 s after another loaded cue) >= READY_OVER dB over the bed (median of NAME_bed, 1 s before to 0.8 s after),
      and >= READY_MASK dB over the battle mix's median in the 0.3 s before its onset
      (the steepest 40 ms rise in the 0.8 s after the call) (not masked by anything, your own shots' tails included)
  R2  the three loaded cues are distinguishable (cue sheet): centroid, onsets, length as W1, every pair >= R_DIST, and their dominant pitches
      (strongest spectral peak 500 Hz-7 kHz) >= R_PITCH apart (ratio)
  E1  every early warning (volley, gun, riders) starts >= LEAD_MIN s before its threat: its onset is the first frame of NAME_warn >= the bed + 5 dB in the
      warning's window and >= 5 dB over NAME_bed at that moment (300 ms median); and it peaks >= WARN_OVER dB over the bed (median of NAME_bed over the warning's window), in NAME_warn and in the battle mix
  E2  the breaking alarm peaks >= WARN_OVER over the bed, and the warnings are distinct from each other (features as W1, every pair >= W_DIST * 0.8)
  C1  the "now" ping peaks >= NOW_OVER over the mix 0.45-0.08 s before it (the ring's hum included); too soon and dry peak >= 5 dB over the bed
      (cue sheet: too soon is dull, centroid < 1.2 kHz; dry is short, < 0.12 s within 20 dB)
  X1  the captured cannon (a win drags their gun home): in the cue sheet it stays within 20 dB of its peak for >= 2 s, with >= 3 onsets (wheels, hooves, clank)
--phone writes DIR/NAME_phone.wav (the battle through the phone model, untrimmed float). Exit 0 only when every rule passes.
"""
import json, sys, os
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal

LUFS_LO, LUFS_HI, TP_MAX = -17.0, -15.0, -1.0
CLICK_K, LOOP_MAX = 14.0, 0.3
W_DIST, OWN_OVER, CEN_STEP = 1.0, 3.0, 1.25
READY_OVER, READY_MASK, R_DIST, R_PITCH = 6.0, 3.0, 1.0, 1.25
LEAD_MIN, WARN_OVER, NOW_OVER = 0.8, 5.0, 6.0
HOP = 0.01


def phone(x, sr):
    y = signal.sosfilt(np.vstack([signal.butter(4, 350, 'highpass', fs=sr, output='sos'), signal.butter(4, 9000, 'lowpass', fs=sr, output='sos')]), x, axis=0)
    return y + signal.sosfilt(signal.butter(2, [2000, 4000], 'bandpass', fs=sr, output='sos'), y, axis=0) * (10 ** (6 / 20) - 1)


def env(y, sr, win=0.05, hop=HOP):
    """RMS envelope in dB of the mono signal: window `win`, every `hop`; frame k covers [k*hop, k*hop+win)"""
    m = y.mean(axis=1) if y.ndim > 1 else y; n, h = int(win * sr), int(hop * sr); c = np.concatenate([[0], np.cumsum(m.astype(np.float64) ** 2)]); i = np.arange(0, len(m) - n, h)
    return 10 * np.log10((c[i + n] - c[i]) / n + 1e-20)


def seg(e, a, b):
    i, j = max(0, int(round(a / HOP))), max(0, int(round(b / HOP))); return e[i:max(i + 1, j)]


def true_peak(x):
    return 20 * np.log10(np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0))) + 1e-12)


def kloud(seg_, sr, _kf={}):
    if sr not in _kf:
        m = pyln.Meter(sr); _kf[sr] = [(f.b, f.a) for f in m._filters.values()]
    y = seg_
    for b, a in _kf[sr]: y = signal.lfilter(b, a, y, axis=0)
    return -0.691 + 10 * np.log10(np.sum(np.mean(y ** 2, axis=0)) + 1e-20)


def mom(y, sr, t, L=0.6):
    """max 400 ms K-weighted loudness in [t, t+L+0.4]"""
    a = int(t * sr); w, h = int(0.4 * sr), int(0.05 * sr); best = -120.0
    for i in range(a, min(len(y) - w, a + int(L * sr)) + 1, h): best = max(best, kloud(y[i:i + w], sr))
    return best


def features(y, sr, t, L):
    """centroid (Hz, phone, frames within 20 dB of the peak), onsets in the first 1.5 s, time within 20 dB of the 50 ms peak, dominant pitch"""
    a, b = int(t * sr), int((t + L) * sr); z = y[a:b].mean(axis=1) if y.ndim > 1 else y[a:b]
    e = env(z, sr); pk = e.max(); live = e > pk - 20; dur = live.sum() * HOP
    f, S = signal.welch(z, sr, nperseg=2048); band = (f > 300) & (f < 9000); cen = float((f[band] * S[band]).sum() / (S[band].sum() + 1e-30))
    # onsets: 5 ms envelope, a jump of >= 6 dB over its 15 ms before, within 25 dB of the peak, >= 40 ms apart
    e5 = env(z[:int(1.5 * sr)], sr, 0.005, 0.0025); ons = []; top = e5.max()
    for k in range(6, len(e5)):
        if e5[k] > top - 25 and e5[k] - e5[k - 6:k].min() >= 6 and (not ons or (k - ons[-1]) * 0.0025 >= 0.04) and e5[k] >= e5[max(0, k - 1)]:
            ons.append(k)
    pb = (f > 500) & (f < 7000); dom = float(f[pb][np.argmax(S[pb])])
    return {'centroid': round(cen), 'onsets': len(ons), 'dur': round(float(dur), 3), 'pitch': round(dom), 'peak': round(float(pk), 1),
            'ioi_cv': round(float(np.std(np.diff(ons)) / (np.mean(np.diff(ons)) + 1e-9)), 2) if len(ons) > 3 else None}


def fdist(p, q):
    return float(np.sqrt((np.log2(p['centroid'] / q['centroid']) / 0.5) ** 2 + ((p['onsets'] - q['onsets']) / 3) ** 2 + np.log2(max(p['dur'], 0.02) / max(q['dur'], 0.02)) ** 2))


def mean_f(fs):
    return {'centroid': float(np.exp(np.mean([np.log(f['centroid']) for f in fs]))), 'onsets': float(np.mean([f['onsets'] for f in fs])), 'dur': float(np.exp(np.mean([np.log(max(f['dur'], 0.02)) for f in fs]))),
            'pitch': float(np.median([f['pitch'] for f in fs]))}


def clicks(x, sr):
    m = x.mean(axis=1); d2 = np.abs(np.diff(m, 2)); w = int(0.0025 * sr)
    c = np.concatenate([[0], np.cumsum(d2 ** 2)]); n = len(d2); i = np.arange(n); lo, hi = np.clip(i - w, 0, n), np.clip(i + w, 0, n)
    loc = np.sqrt(np.maximum(0, c[hi] - c[lo] - d2 ** 2) / np.maximum(1, hi - lo - 1)); bad = np.where((d2 > CLICK_K * loc) & (d2 > 0.01))[0]
    e = env(x, sr, 0.01, 0.0025); drops = []
    for k in range(24, len(e) - 8):   # a sound held (its 60 ms before within 6 dB) and then dropped > 18 dB in 20 ms: cut off, not decaying
        if e[k] > -40 and e[k] - e[k + 8] > 18 and e[k - 24:k].min() > e[k] - 6 and e[k - 24:k].max() < e[k] + 6: drops.append(round(k * 0.0025, 3))
    return [round(b / sr, 4) for b in bad[:20]], len(bad), drops[:20]


def loopiness(b, sr, t0=0.3, L=20.0):
    z = b[int(t0 * sr):int((t0 + L) * sr)].mean(axis=1); z = z - z.mean(); dec = 4; z = signal.resample_poly(z, 1, dec); s2 = sr // dec
    F = np.fft.rfft(z, 2 * len(z)); ac = np.fft.irfft(F * np.conj(F))[:len(z)]; ac /= ac[0] + 1e-30; n = len(z) - np.arange(len(z)); ac = ac * len(z) / np.maximum(n, 1)
    lo, hi = int(0.3 * s2), int(10 * s2); k = lo + int(np.argmax(np.abs(ac[lo:hi]))); return round(float(abs(ac[k])), 3), round(k / s2, 2)


def main(d, name='arms', out_json=None, write_phone=False):
    J = json.load(open(f'{d}/{name}.json')); x, sr = sf.read(f'{d}/{name}.wav'); b, _ = sf.read(f'{d}/{name}_bed.wav'); w, _ = sf.read(f'{d}/{name}_warn.wav'); q, _ = sf.read(f'{d}/{name}_cues.wav')
    P, PB, PW, PQ = phone(x, sr), phone(b, sr), phone(w, sr), phone(q, sr)
    if write_phone: sf.write(f'{d}/{name}_phone.wav', P.astype(np.float32), sr, subtype='FLOAT')
    E, EB, EW = env(P, sr), env(PB, sr), env(PW, sr)
    R = {'rules': {}, 'name': name, 'nosfx': J.get('nosfx')}; ok = R['rules']
    def rule(k, passed, **v): ok[k] = {'pass': bool(passed), **v}
    # L1-L4
    lu = pyln.Meter(sr).integrated_loudness(P[:int(60 * sr)]); tp = true_peak(x); rule('L1 loudness phone', LUFS_LO <= lu <= LUFS_HI, lufs=round(lu, 2), full_band=round(pyln.Meter(sr).integrated_loudness(x[:int(60 * sr)]), 2))
    rule('L2 true peak', tp <= TP_MAX, dbtp=round(tp, 2))
    ck, nck, drops = clicks(x, sr); rule('L3 clicks', nck == 0 and not drops, spikes=nck, at=ck, cuts=drops)
    lp_, lag = loopiness(PB, sr); rule('L4 no audible loop (bed)', lp_ <= LOOP_MAX, max_autocorr=lp_, lag_s=lag)
    # the cue sheet
    F = {}
    for c in J['cues']: F.setdefault(c['what'], []).append(features(PQ, sr, c['t'], c['len']))
    R['sheet'] = {k: v for k, v in F.items()}
    W = {i: mean_f(F[f'fire{i}']) for i in range(3)}; wd = {f'{i}-{j}': round(fdist(W[i], W[j]), 2) for i in range(3) for j in range(i + 1, 3)}
    cen = [W[i]['centroid'] for i in range(3)]; order = cen[0] >= cen[1] * CEN_STEP and cen[1] >= cen[2] * CEN_STEP
    rule('W1 weapons distinct', min(wd.values()) >= W_DIST and order, dist=wd, centroid=[round(W[i]['centroid']) for i in range(3)], onsets=[round(W[i]['onsets'], 1) for i in range(3)], dur=[round(W[i]['dur'], 2) for i in range(3)], mg_ioi_cv=F['fire1'][0]['ioi_cv'])
    # the battle's moments
    grp = lambda c: 'own' if c in ('own', 'ownblow') else c
    for m in J['moments']:   # its loudest 50 ms in the 0.6 s after it, or up to the next scripted moment of another kind (at least 0.15 s; a shot is not cut by its own landing)
        nxt = min([u['t'] for u in J['moments'] if u['t'] > m['t'] + 1e-6 and grp(u['cls']) != grp(m['cls'])] + [1e9]); m['pk'] = round(float(seg(E, m['t'], max(m['t'] + 0.15, min(m['t'] + 0.6, nxt - 0.02))).max()), 1)
    ranked = sorted([m for m in J['moments'] if m['cls'] in ('own', 'ownblow', 'enemy')], key=lambda m: -mom(P, sr, m['t'], 0.2))
    top3 = [(m['what'], round(mom(P, sr, m['t'], 0.2), 1)) for m in ranked[:3]]; top_ok = all(m['cls'] in ('own', 'ownblow') for m in ranked[:3])
    med = lambda what: float(np.median([m['pk'] for m in J['moments'] if m['what'] == what]))
    foe_v, foe_g = med('foefire'), med('theirgun'); own_med = {f'fire{i}': round(med(f'fire{i}'), 1) for i in range(3)}
    enemy_top = max(m['pk'] for m in J['moments'] if m['cls'] == 'enemy')
    rule('W2 own fire on top', top_ok and min(own_med.values()) >= max(foe_v, foe_g) + OWN_OVER and min(own_med.values()) >= enemy_top + 1, top3=top3, own_median=own_med, their_volley=round(foe_v, 1), their_gun=round(foe_g, 1),
         enemy_max={m['what']: m['pk'] for m in J['moments'] if m['cls'] == 'enemy'})
    # R1 ready over the bed, R2 distinct
    rr = []
    for m in J['moments']:
        if m['cls'] != 'ready': continue
        bed = float(np.median(seg(EB, m['t'] - 1, m['t'] + 0.8))); i0 = int(round(m['t'] / HOP)); rise = [E[k] - E[k - 4:k].min() for k in range(i0, i0 + 80)]; k0 = i0 + int(np.argmax(rise))   # the cue's onset: the steepest 40 ms rise in the 0.8 s after the call
        pk = float(E[k0:k0 + 30].max()); before = float(np.median(E[k0 - 30:k0 - 2]))   # its peak, and what was playing just before it
        rr.append({'what': m['what'], 't': m['t'], 'over_bed': round(pk - bed, 1), 'over_mix_before': round(pk - before, 1)})
    rule('R1 ready over bed, not masked', all(r['over_bed'] >= READY_OVER and r['over_mix_before'] >= READY_MASK for r in rr), cues=rr)
    RD = {i: mean_f(F[f'ready{i}']) for i in range(3)}; rd = {f'{i}-{j}': round(fdist(RD[i], RD[j]), 2) for i in range(3) for j in range(i + 1, 3)}
    pitches = [RD[i]['pitch'] for i in range(3)]; pr = min(max(a, c) / min(a, c) for a, c in [(pitches[0], pitches[1]), (pitches[0], pitches[2]), (pitches[1], pitches[2])])
    rule('R2 ready cues distinct', min(rd.values()) >= R_DIST and pr >= R_PITCH, dist=rd, pitch=[round(p) for p in pitches], min_pitch_ratio=round(pr, 2), centroid=[round(RD[i]['centroid']) for i in range(3)], onsets=[RD[i]['onsets'] for i in range(3)], dur=[round(RD[i]['dur'], 2) for i in range(3)])
    # E1 warnings
    ww = []
    for m in J['moments']:
        if m['cls'] != 'warn': continue
        k = m['kind']; th = m.get('threat'); a = (th - (3.6 if k == 'gun' else 2.2)) if k in ('volley', 'gun') else m['t'] - 0.1; z = (th if k in ('volley', 'gun') else m['t'] + 1.8)
        bed = float(np.median(seg(EB, a - 0.5, z))); s_ = seg(EW, a, z); bs = signal.medfilt(seg(EB, a, z), 31); hit = np.where((s_ >= bed + 5) & (s_ >= bs + 5))[0]   # over the bed's median and over the bed at that moment (their shell's whistle, the gallop)
        onset = a + hit[0] * HOP if len(hit) else None; pk_w = float(s_.max()); pk_full = float(seg(E, a, z).max())
        r = {'kind': k, 't': m['t'], 'threat': th, 'onset': round(onset, 2) if onset is not None else None, 'lead': round(th - onset, 2) if (th is not None and onset is not None) else None, 'over_bed': round(pk_w - bed, 1), 'over_bed_in_mix': round(pk_full - bed, 1)}
        r['pass'] = bool(onset is not None) and r['over_bed'] >= WARN_OVER and r['over_bed_in_mix'] >= WARN_OVER and (th is None or r['lead'] >= LEAD_MIN); ww.append(r)
    rule('E1 warnings early and over bed', all(r['pass'] for r in ww), warnings=ww)
    WF = {k: mean_f(F[f'warn_{k}']) for k in ('volley', 'gun', 'riders', 'breaking')}; ks = list(WF); wdist = {f'{a}-{c}': round(fdist(WF[a], WF[c]), 2) for i, a in enumerate(ks) for c in ks[i + 1:]}
    rule('E2 warnings distinct', min(wdist.values()) >= W_DIST * 0.8, dist=wdist)
    # C1 the catch
    nows = []
    for m in J['moments']:
        if m['what'] != 'now': continue
        pk = float(seg(E, m['t'] - 0.05, m['t'] + 0.3).max()); before = float(seg(E, m['t'] - 0.45, m['t'] - 0.08).max()); nows.append({'t': m['t'], 'over_before': round(pk - before, 1)})
    soon = [m for m in J['moments'] if m['what'] in ('tooSoon', 'dry1', 'dry2')]; so = []
    for m in soon:
        bed = float(np.median(seg(EB, m['t'] - 1, m['t'] + 0.3))); so.append({'what': m['what'], 'over_bed': round(float(seg(E, m['t'], m['t'] + 0.3).max()) - bed, 1)})
    ts, dr = mean_f(F['tooSoon']), mean_f(F['dry0'])
    rule('C1 catch cues', all(n['over_before'] >= NOW_OVER for n in nows) and all(s['over_bed'] >= 5 for s in so) and ts['centroid'] < 1200 and dr['dur'] < 0.12, now=nows, soon_dry=so, too_soon_centroid=round(ts['centroid']), dry_dur=round(dr['dur'], 3))
    cp = F.get('captured')
    if cp:   # X1 the win's captured cannon (cue sheet): heard as one ~2.6 s move, ending on a clank
        f = cp[0]; rule('X1 captured cannon', f['dur'] >= 2.0 and f['onsets'] >= 3, dur=f['dur'], onsets=f['onsets'], peak=f['peak'], centroid=f['centroid'])
    R['moments'] = J['moments']; R['pass'] = all(v['pass'] for v in ok.values())
    if out_json: json.dump(R, open(out_json, 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    return R


def show(R):
    print(f"gate_arms {R['name']} (nosfx={R['nosfx']}): {'PASS' if R['pass'] else 'FAIL'}")
    for k, v in R['rules'].items():
        vv = {a: c for a, c in v.items() if a != 'pass'}; print(f"  {'ok  ' if v['pass'] else 'FAIL'} {k}: {json.dumps(vv, default=lambda o: o.item() if hasattr(o, "item") else str(o))[:1400]}")


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; js = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    if js in a: a.remove(js)
    R = main(a[0], a[1] if len(a) > 1 else 'arms', js, '--phone' in sys.argv); show(R); sys.exit(0 if R['pass'] else 1)
