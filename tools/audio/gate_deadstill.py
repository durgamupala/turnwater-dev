#!/usr/bin/env python3
"""Gate for Deadstill's sound, on renders from tools/audio/deadstill_render.mjs.

  /tmp/sndqa/venv/bin/python3 tools/audio/gate_deadstill.py DIR [NAME] [--json OUT] [--phone]

Reads DIR/NAME.wav (60 s battle), DIR/NAME_cues.wav + DIR/NAME_cues.json (every cue alone). A phone speaker is modelled as
high-pass 350 Hz 24 dB/oct + low-pass 9 kHz 24 dB/oct + a 6 dB bell at 2.8 kHz (spanning 2-4 kHz). Rules:
  1. true peak (4x oversampled) <= -1 dBTP on both renders
  2. every cue's phone-band loudness (max momentary, 400 ms) is within 4 dB of its full-band loudness
  3. the loudest near blast is the loudest cue on the phone, louder than every non-blast cue
  4. repeated identical calls are not identical (peak normalised cross-correlation of successive repeats < 0.9)
--phone also writes DIR/NAME_phone.wav and DIR/NAME_cues_phone.wav. Exit 0 only when every rule passes.
"""
import json, sys, os
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal

TP_MAX, BAND_DB, CORR_MAX = -1.0, 4.0, 0.9


def phone(x, sr):
    y = signal.sosfilt(signal.butter(4, 350, 'highpass', fs=sr, output='sos'), x, axis=0)
    y = signal.sosfilt(signal.butter(4, 9000, 'lowpass', fs=sr, output='sos'), y, axis=0)
    A, w0 = 10 ** (6 / 40), 2 * np.pi * 2800 / sr; al = np.sin(w0) / (2 * 0.9)   # RBJ peaking EQ, Q 0.9 ~ 2-4 kHz
    b = [1 + al * A, -2 * np.cos(w0), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w0), 1 - al / A]
    return signal.lfilter(b, a, y, axis=0)


def true_peak(x):
    return 20 * np.log10(np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0))) + 1e-12)


def momentary_max(meter, x, sr):
    """highest 400 ms K-weighted loudness, 50 ms hop"""
    w, h = int(0.4 * sr), int(0.05 * sr); best = -120.0
    if len(x) < w: x = np.pad(x, ((0, w - len(x)), (0, 0)))
    for i in range(0, len(x) - w + 1, h):
        seg = x[i:i + w]
        if np.max(np.abs(seg)) < 1e-6: continue
        best = max(best, kloud(seg, sr))
    return best


_kf = {}
def kloud(seg, sr):
    """K-weighted loudness of one block (BS.1770, no gating)"""
    if sr not in _kf:
        m = pyln.Meter(sr); _kf[sr] = [(f.b, f.a) for f in m._filters.values()]
    y = seg
    for b, a in _kf[sr]: y = signal.lfilter(b, a, y, axis=0)
    z = np.mean(y ** 2, axis=0)
    return -0.691 + 10 * np.log10(np.sum(z) + 1e-20)


def lufs(x, sr):
    try: return pyln.Meter(sr).integrated_loudness(x)
    except Exception: return float('nan')


def measure(d, name='after', write_phone=False):
    x, sr = sf.read(os.path.join(d, name + '.wav'), always_2d=True); c, _ = sf.read(os.path.join(d, name + '_cues.wav'), always_2d=True)
    sheet = json.load(open(os.path.join(d, name + '_cues.json')))
    xp, cp = phone(x, sr), phone(c, sr)
    if write_phone:
        sf.write(os.path.join(d, name + '_phone.wav'), xp.astype(np.float32), sr, subtype='FLOAT'); sf.write(os.path.join(d, name + '_cues_phone.wav'), cp.astype(np.float32), sr, subtype='FLOAT')
    r = {'battle': {'lufs': lufs(x, sr), 'lufs_phone': lufs(xp, sr), 'true_peak': true_peak(x), 'true_peak_phone': true_peak(xp)},
         'cues_true_peak': true_peak(c), 'cues': [], 'repeats': [], 'battle_events': []}
    for q in sheet['cues']:
        a, b = int(q['t'] * sr), int((q['t'] + q['len']) * sr)
        f, p = momentary_max(None, c[a:b], sr), momentary_max(None, cp[a:b], sr)
        r['cues'].append({'name': q['name'], 'kind': q['kind'], 'full': round(f, 2), 'phone': round(p, 2), 'delta': round(p - f, 2), 'peak': round(true_peak(c[a:b]), 2)})
    for g in sheet['repeats']:
        segs = [c[int(t * sr):int((t + 1.2) * sr)].mean(axis=1) for t in g['ts']]; cs = []
        for s1, s2 in zip(segs, segs[1:]):
            k = signal.correlate(s1, s2, mode='full', method='fft'); cs.append(float(np.max(np.abs(k)) / (np.sqrt(np.sum(s1 ** 2) * np.sum(s2 ** 2)) + 1e-12)))
        r['repeats'].append({'name': g['name'], 'corr': [round(v, 3) for v in cs]})
    for e in sheet['battle']:
        a, b = int(e['t'] * sr), int((e['t'] + 0.6) * sr)
        r['battle_events'].append({'t': e['t'], 'call': e['f'] + ('(' + ','.join(str(v) for v in e['a']) + ')'), 'full': round(momentary_max(None, x[a:b], sr), 2), 'phone': round(momentary_max(None, xp[a:b], sr), 2)})
    return r


def gate(r):
    fails = []
    for k, v in (('battle', r['battle']['true_peak']), ('cues', r['cues_true_peak'])):
        if v > TP_MAX: fails.append(f'true peak {k} {v:.2f} dBTP > {TP_MAX}')
    for q in r['cues']:
        if abs(q['delta']) > BAND_DB: fails.append(f"{q['name']}: phone {q['phone']:.1f} vs full {q['full']:.1f} LUFS (delta {q['delta']:+.1f} dB > {BAND_DB})")
    blasts = [q for q in r['cues'] if q['kind'] == 'blast']; others = [q for q in r['cues'] if q['kind'] != 'blast']
    top = max(blasts, key=lambda q: q['phone']); loud = max(others, key=lambda q: q['phone'])
    if top['phone'] <= loud['phone']: fails.append(f"loudest blast on the phone ({top['name']} {top['phone']:.1f}) is not above {loud['name']} ({loud['phone']:.1f})")
    for g in r['repeats']:
        if max(g['corr']) >= CORR_MAX: fails.append(f"{g['name']} repeats too alike (corr {max(g['corr']):.2f})")
    return fails


if __name__ == '__main__':
    argv = sys.argv[1:]; skip = argv.index('--json') + 1 if '--json' in argv else -1
    a = [v for i, v in enumerate(argv) if not v.startswith('--') and i != skip]; d, name = a[0], (a[1] if len(a) > 1 else 'after')
    r = measure(d, name, '--phone' in sys.argv)
    if '--json' in sys.argv: json.dump(r, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
    b = r['battle']; print(f"battle: {b['lufs']:.1f} LUFS full, {b['lufs_phone']:.1f} LUFS phone, true peak {b['true_peak']:.2f} dBTP; cue sheet true peak {r['cues_true_peak']:.2f} dBTP")
    print(f"{'cue':18s} {'full':>7s} {'phone':>7s} {'delta':>6s}")
    for q in r['cues']: print(f"{q['name']:18s} {q['full']:7.1f} {q['phone']:7.1f} {q['delta']:+6.1f}")
    for g in r['repeats']: print(f"repeats {g['name']}: corr {g['corr']}")
    f = gate(r); print('GATE ' + ('PASS' if not f else 'FAIL')); [print('  - ' + v) for v in f]; sys.exit(1 if f else 0)
