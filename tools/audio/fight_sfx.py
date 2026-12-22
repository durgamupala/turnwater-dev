#!/usr/bin/env python3
"""The Hollow Night (f1) combat sound set: real CC0 recordings (OpenGameArt) layered with own synthesis.

  python3 tools/audio/fight_sfx.py [--src /tmp/snd] [--only f_hit]

Sources are expected flattened to 48 kHz stereo wav in SRC/flat (pack-prefix__name.wav) and cut takes in SRC/cuts
(see the CREDITS.json entries for every pack). Writes game/public/audio/sfx/f_*.mp3 (96 kbps, 44.1 kHz), each
loudness-matched per family and true-peak limited to <= -1.2 dBTP after encoding.
"""
import argparse, os, subprocess, sys
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly, fftconvolve

SR = 48000
ap = argparse.ArgumentParser(); ap.add_argument('--src', default='/tmp/snd'); ap.add_argument('--only', default='')
ap.add_argument('--wav', default='/tmp/snd/fight'); A = ap.parse_args()
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'game/public/audio/sfx'); os.makedirs(A.wav, exist_ok=True)
FLAT, CUTS = os.path.join(A.src, 'flat'), os.path.join(A.src, 'cuts')


# ---------- basics ----------
def ld(name, mono=True):
    p = name if os.path.isabs(name) else (os.path.join(CUTS, name) if os.path.exists(os.path.join(CUTS, name)) else os.path.join(FLAT, name))
    x, sr = sf.read(p, always_2d=True); assert sr == SR, p
    x = x.astype(np.float64)
    return x.mean(1) if mono else x


def sec(x, a, b=None): return x[int(a * SR): (int(b * SR) if b is not None else None)]
def n_(t): return int(round(t * SR))
def db(g): return 10 ** (g / 20)
def sos(kind, f, o=2): return butter(o, f, kind, fs=SR, output='sos')
def hp(x, f, o=2): return sosfilt(sos('highpass', f, o), x, axis=0)
def lp(x, f, o=2): return sosfilt(sos('lowpass', f, o), x, axis=0)
def bp(x, a, b, o=2): return sosfilt(sos('bandpass', [a, b], o), x, axis=0)
def norm(x): return x / (np.abs(x).max() + 1e-12)
def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-20)


def speed(x, r):
    """varispeed (pitch and length together, like a tape): r > 1 higher and shorter"""
    if abs(r - 1) < 1e-4: return x.copy()
    from fractions import Fraction
    f = Fraction(1 / r).limit_denominator(200)
    return resample_poly(x, f.numerator, f.denominator, axis=0)


def st(s): return 2 ** (s / 12)


def place(out, x, t, g=1.0):
    i = n_(t); x = x[: max(0, len(out) - i)].copy(); k = min(len(x), n_(0.004))
    if k: x[-k:] *= np.linspace(1, 0, k)
    out[i:i + len(x)] += x * g; return out


def env_fade(x, fi=0.002, fo=0.02):
    x = x.copy(); a, b = n_(fi), n_(fo)
    sh = (lambda v: v[:, None]) if x.ndim == 2 else (lambda v: v)
    if a: x[:a] *= sh(np.linspace(0, 1, a) ** 2)
    if b: x[-b:] *= sh(np.cos(np.linspace(0, np.pi / 2, b)) ** 2)
    return x


def gate_tail(x, floor_db=-42, hold=0.03, rel=0.06):
    """remove room noise after a take ends: smooth gain to 0 once the level stays below floor (rel. to peak)"""
    m = np.abs(x); w = n_(0.008); e = np.sqrt(np.convolve(m ** 2, np.ones(w) / w, 'same')); th = e.max() * db(floor_db)
    above = np.where(e > th)[0]; end = above[-1] if len(above) else len(x) - 1
    end = min(len(x), end + n_(hold)); y = x[:end + n_(rel)].copy(); r = min(n_(rel), len(y))
    y[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2; return y


def onset(x, th_db=-30):
    e = np.abs(x); i = np.argmax(e > e.max() * db(th_db)); return x[max(0, i - n_(0.001)):]


def tight(x, hold=0.025, tau=0.07):
    """keep the attack, force a fast decay after it (punch, not room)"""
    t = np.arange(len(x)) / SR; return x * np.where(t < hold, 1.0, np.exp(-(t - hold) / tau))


def tanh_sat(x, drive):
    return np.tanh(x * drive) / np.tanh(drive)


def noise(t, rng): return rng.standard_normal(n_(t))


def adsr(nn, a, d_tau, shape=1.0):
    t = np.arange(nn) / SR; e = np.where(t < a, (t / max(a, 1e-6)) ** shape, np.exp(-(t - a) / d_tau)); return e


def bell(nn, peak, width, skew=1.0):
    t = np.arange(nn) / SR; w = np.where(t < peak, width, width * skew); return np.exp(-0.5 * ((t - peak) / w) ** 2)


def sweep_filter_noise(nn, f_curve, q, rng, order=2):
    """noise through a band-pass whose centre follows f_curve (Hz per sample), block-wise with state carry"""
    x = rng.standard_normal(nn); y = np.zeros(nn); B = 256; zi = None
    from scipy.signal import sosfilt_zi
    for i in range(0, nn, B):
        fc = float(np.clip(f_curve[min(i + B // 2, nn - 1)], 40, 18000)); bw = fc / q
        s = butter(order, [max(20, fc - bw / 2), min(23000, fc + bw / 2)], 'bandpass', fs=SR, output='sos')
        if zi is None: zi = sosfilt_zi(s) * 0
        y[i:i + B], zi = sosfilt(s, x[i:i + B], zi=zi)
    return y


def sine_sweep(t, f0, f1, tau, rng=None, curve='exp'):
    nn = n_(t); tt = np.arange(nn) / SR
    f = f1 + (f0 - f1) * np.exp(-tt / tau) if curve == 'exp' else np.linspace(f0, f1, nn)
    ph = 2 * np.pi * np.cumsum(f) / SR; return np.sin(ph)


def endfade(x, frac=0.45):
    """a generated layer never stops on a step: cosine fade over its last `frac`"""
    k = max(1, int(len(x) * frac)); x = x.copy(); x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2; return x


def sub_thump(t, f0, f1, tau_f, tau_a, drive=1.6):
    """a body kick: pitch-falling sine, saturated so phones hear its harmonics"""
    x = sine_sweep(t, f0, f1, tau_f) * adsr(n_(t), 0.002, tau_a); return endfade(tanh_sat(x, drive))


def verb_ir(t, rt, rng, lp_f=5000, pre=0.012, er=()):
    """outdoor valley: a few early reflections (ground, rock walls) and a soft decaying tail"""
    nn = n_(t); ir = np.zeros(nn); ir[0] = 1.0
    for d, g in er: ir[n_(d)] += g
    ir[0] = 0   # the dry path is added by reverb()
    tail = rng.standard_normal(nn) * np.exp(-6.9 * np.arange(nn) / SR / rt); tail[:n_(pre)] = 0
    tail = lp(tail, lp_f); ir += tail / np.sqrt(np.sum(tail ** 2)); return ir   # tail energy = direct energy; `wet` sets the mix


def reverb(x, ir, wet):
    y = fftconvolve(x, ir)[: len(x) + len(ir) - 1]; d = np.zeros_like(y); d[:len(x)] = x
    return d + y * wet


def stereo(x, width=0.25, rng=None, delay_ms=0.0):
    """mono -> stereo: a decorrelated side (short all-pass-ish delay difference) at `width`"""
    if delay_ms <= 0: delay_ms = 7.0
    d = n_(delay_ms / 1000); side = np.concatenate([np.zeros(d), x[:-d]]) - x; side = hp(side, 300)
    return np.stack([x + side * width, x - side * width], 1)


def grains_rewind(src, dur, r0, r1, rng, grain=0.045, dens=1.0):
    """tape-rewind chatter: reversed grains of src read faster and faster (r0 -> r1)"""
    nn = n_(dur); out = np.zeros(nn); t = 0.0; srcr = src[::-1]
    while t < dur:
        k = t / dur; r = r0 * (r1 / r0) ** (k ** 1.4); g = n_(grain * (0.7 + 0.6 * rng.random()))
        a = rng.integers(0, max(1, len(srcr) - int(g * r) - 2)); seg = srcr[a: a + int(g * r) + 2]
        seg = speed(seg, r)[:g]; seg = seg * np.hanning(len(seg)); place(out, seg, t, 0.8 + 0.4 * rng.random())
        t += grain * 0.5 / dens
    return out


def ringmod(x, f, mix=0.35):
    t = np.arange(len(x)) / SR; return x * (1 - mix) + x * np.sin(2 * np.pi * f * t) * mix


def envelope(x, ms=10):
    w = max(1, n_(ms / 1000)); return np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same'))


def whisperize(x, rng, bands=(300, 600, 1200, 2400, 4800, 9000)):
    """noise shaped by the voice's band envelopes: breath with the voice's contour, no pitch"""
    nz = rng.standard_normal(len(x)); y = np.zeros(len(x))
    for a, b in zip(bands[:-1], bands[1:]):
        y += bp(nz, a, b) * envelope(bp(x, a, b), 12)
    return y


# ---------- loudness / peak ----------
def lufs(x):
    m = pyln.Meter(SR); y = x if x.ndim == 2 else np.stack([x, x], 1)
    if len(y) < SR * 0.4: y = np.vstack([y, np.zeros((n_(0.5), 2))])
    return m.integrated_loudness(y)


def tpk(x):
    y = x if x.ndim == 2 else x[:, None]; return 20 * np.log10(max(np.abs(resample_poly(y[:, c], 4, 1)).max() for c in range(y.shape[1])) + 1e-12)


def limit(x, ceil_db=-1.6, look=0.0015, rel=0.06):
    """look-ahead peak limiter on the 4x-oversampled peak envelope (stereo-linked)"""
    y = x if x.ndim == 2 else x[:, None]
    pk = np.max(np.abs(np.stack([resample_poly(y[:, c], 4, 1)[::4][:len(y)] for c in range(y.shape[1])], 1)), 1)
    pk = np.maximum(pk, np.abs(y).max(1)); c = db(ceil_db); g = np.minimum(1, c / (pk + 1e-12))
    L = n_(look); g = _minfilt(g, L)
    a = np.exp(-1 / (rel * SR)); s = np.empty_like(g); v = 1.0
    for i in range(len(g)):
        v = g[i] if g[i] < v else a * v + (1 - a) * g[i]; s[i] = v
    y = y * s[:, None]; return y if x.ndim == 2 else y[:, 0]


def _minfilt(g, L):
    from scipy.ndimage import minimum_filter1d
    return minimum_filter1d(g, 2 * L + 1, origin=0)


def finish(x, target, name, ceil=-1.6, clip=0.0):
    x = x if x.ndim == 2 else stereo(x, 0.0)
    x = hp(x, 28, 2)
    if clip:   # soft-clip the first millisecond peaks (sub + snap) so the family sits at one loudness without pumping
        x = x / np.abs(x).max(); x = np.tanh(x * clip) / np.tanh(clip)
    for _ in range(3):
        x = x * db(target - lufs(x)); x = limit(x, ceil)
    x = env_fade(x, 0.0005, 0.012)
    wav = os.path.join(A.wav, name + '.wav'); sf.write(wav, x.astype(np.float32), SR, subtype='FLOAT')
    mp3 = os.path.join(OUT, name + '.mp3'); g = 0.0
    for _ in range(4):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', f'volume={g}dB', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '96k', mp3], check=True)
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', mp3, '-f', 'f32le', '-ac', '2', '-ar', '44100', '-'])
        y = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); T = 20 * np.log10(max(np.abs(resample_poly(y[:, c], 4, 1)).max() for c in range(2)) + 1e-12)
        if T <= -1.2: break
        g -= (T + 1.25)
    print(f'{name:16s} {len(x) / SR:5.2f}s  {lufs(x):6.1f} LUFS  tp(mp3) {T:5.2f}')


RNG = lambda s: np.random.default_rng(s)
IR_VALLEY = lambda rng: verb_ir(1.6, 1.1, rng, 3500, 0.02, ((0.011, 0.25), (0.137, 0.12), (0.211, 0.07)))


# ---------- the families ----------
SWISH = [f'swishes-sound-__swish-{i}.wav' for i in range(1, 14)]


def whoosh_core(dur, f_lo, f_hi, peak, rng, q=1.6):
    nn = n_(dur); b = bell(nn, peak, dur * 0.17, 1.5)
    fcurve = f_lo + (f_hi - f_lo) * b; x = sweep_filter_noise(nn, fcurve, q, rng) * b
    return x


def swing(i, heavy):
    rng = RNG(100 + i + 50 * heavy); dur = (0.42 if heavy else 0.26) * rng.uniform(0.9, 1.12); nn = n_(dur); out = np.zeros(nn + n_(0.2))
    pk = (0.115 if heavy else 0.09) * rng.uniform(0.88, 1.12)   # the blade connects at 0.14 s: the whoosh peaks just before
    # the tear: two real swishes (different takes, slowed for the axe's weight) carry the sound
    for k in range(3 if heavy else 2):
        s = ld(SWISH[(i * 5 + k * 7 + 3 * heavy) % 13]); s = speed(onset(s), rng.uniform(0.5, 0.62) if heavy else rng.uniform(0.68, 0.92))
        s = gate_tail(s, -40); place(out, norm(s) * (0.75 if k == 0 else 0.45), max(0, pk - 0.05 - 0.015 * k + rng.uniform(-0.01, 0.01)))
    # the blade edge's doppler (a narrow band sweeping up and back) and the head's mass (low band), under the takes
    out[:nn] += whoosh_core(dur, rng.uniform(500, 800), rng.uniform(1700, 2900) * (0.7 if heavy else 1), pk, rng, rng.uniform(2.5, 4.0)) * 0.35
    out[:nn] += whoosh_core(dur, 80, 220 if heavy else 340, pk + 0.005, rng, 1.2) * (1.0 if heavy else 0.45)
    if heavy:   # the haft's low 'vvum' and an arm/cloth flap
        out[:nn] += sine_sweep(dur, 72, 50, 0.2) * bell(nn, pk, 0.05) * 0.25
        b = ld(['battle-sound-e__swish_2.wav', 'battle-sound-e__swish_4.wav'][i % 2]); place(out, norm(speed(onset(b), rng.uniform(0.75, 0.9))) * 0.4, max(0, pk - 0.08))
    out = out[: nn + n_(0.08)]; out = env_fade(out, 0.003, 0.08)
    out = reverb(out, IR_VALLEY(rng), 0.06)[: len(out) + n_(0.12)]
    return stereo(out, 0.35)


IMPACT_BODY = ['punch_17.wav', 'punch_18.wav', 'punch_19.wav', 'punch_20.wav', 'punch_22.wav', 'punch_25.wav', 'punch_26.wav', 'punch_31.wav', 'punch_33.wav']
CRUNCH = ['75-cc0-breakin__bfh1_wood_breaking_01.wav', '75-cc0-breakin__bfh1_wood_breaking_02.wav', '75-cc0-breakin__bfh1_rock_breaking_01.wav',
          '75-cc0-breakin__bfh1_rock_breaking_02.wav', '100-cc0-sfx__paper_01.wav', '100-cc0-sfx__paper_03.wav', '100-cc0-sfx-2__sfx100v2_stones_01.wav',
          '75-cc0-breakin__bfh1_wood_breaking_03.wav']
SNAP = ['75-cc0-breakin__bfh1_wood_hit_01.wav', '75-cc0-breakin__bfh1_wood_hit_02.wav', '100-cc0-sfx-2__sfx100v2_wood_hit_01.wav', '100-cc0-sfx-2__sfx100v2_wood_hit_02.wav',
        '75-cc0-breakin__bfh1_hit_07.wav', '100-cc0-sfx__slam_02.wav']


def impact(i, fin=False, rng=None):
    rng = rng or RNG(200 + i + 40 * fin); dur = 1.3 if fin else 0.8; out = np.zeros(n_(dur))
    body = gate_tail(onset(ld(IMPACT_BODY[i % len(IMPACT_BODY)])), -36); body = lp(speed(body, rng.uniform(0.72, 0.95) if not fin else 0.7), 3200)
    body = tight(norm(body), 0.03, 0.09 if fin else 0.06); place(out, body * 0.8, 0.0)
    place(out, norm(bp(body, 220, 900)) * 0.35, 0.0)   # the chest/torso knock: what a phone speaker carries
    sn = gate_tail(onset(ld(SNAP[rng.integers(len(SNAP))])), -34); sn = hp(speed(sn, rng.uniform(0.85, 1.2)), 1500)[: n_(0.05)]
    place(out, env_fade(norm(sn), 0.0003, 0.02) * 0.8, 0.0)
    ci = rng.permutation(len(CRUNCH))
    for k in range(2 if fin else 1 + (i % 2)):   # ash/char crunch: dry crackle, no squish
        cr = gate_tail(onset(ld(CRUNCH[ci[k]])), -36); cr = bp(speed(cr, rng.uniform(0.9, 1.4)), 600, 7000)[: n_(0.28)]
        place(out, tight(norm(cr), 0.02, rng.uniform(0.05, 0.09)) * (0.75 - 0.25 * k), rng.uniform(0.003, 0.012) + 0.025 * k)
    out += np.pad(sub_thump(0.32 if fin else 0.18, rng.uniform(90, 140), rng.uniform(38, 55) if not fin else 34, 0.04, 0.09 if not fin else 0.2, 2.6), (0, n_(dur) - n_(0.32 if fin else 0.18))) * (0.8 if fin else 0.6)
    puff = endfade(hp(lp(noise(0.5, rng), 5500), 900) * adsr(n_(0.5), 0.008, 0.09)); place(out, puff * 0.11, 0.012)   # ash puff
    if fin:   # finisher: a deeper second body + valley slap + long ash cloud
        b2 = lp(speed(gate_tail(onset(ld(IMPACT_BODY[(i + 4) % len(IMPACT_BODY)])), -36), 0.55), 900); place(out, tight(norm(b2), 0.04, 0.12) * 0.6, 0.012)
        cloud = endfade(bp(noise(1.1, rng), 1200, 7000) * adsr(n_(1.1), 0.05, 0.35)) * (1 + 0.6 * rng.standard_normal(n_(1.1)).clip(-1, 1)); place(out, lp(cloud, 6000) * 0.05, 0.03)
    out = reverb(out, verb_ir(1.2, 0.75, rng, 3000, 0.02, ((0.011, 0.2), (0.137, 0.08))), 0.07 if fin else 0.035)[: n_(dur)]
    return stereo(out, 0.18)


def kill(i):
    rng = RNG(300 + i); dur = 1.9; out = np.zeros(n_(dur))
    falls = ['75-cc0-breakin__bfh1_rock_falling_0%d.wav' % k for k in (1, 3, 5, 7, 9)] + ['75-cc0-breakin__bfh1_falling_0%d.wav' % k for k in (2, 4, 6)]
    f = gate_tail(onset(ld(falls[i % len(falls)])), -40); f = lp(hp(speed(f, rng.uniform(0.6, 0.75)), 120), 4500)[: n_(1.4)]
    place(out, env_fade(norm(f), 0.002, 0.3) * 0.55, 0.05)
    th = lp(speed(gate_tail(onset(ld(IMPACT_BODY[(i * 2 + 1) % len(IMPACT_BODY)])), -36), 0.5), 600); place(out, tight(norm(th), 0.04, 0.1) * 0.5, 0.0)
    out += np.pad(sub_thump(0.35, 80, 32, 0.08, 0.16, 1.8), (0, n_(dur) - n_(0.35))) * 0.45
    # dissolve: grainy sand/ash hiss pouring away
    nn = n_(1.5); g = rng.standard_normal(nn); grains = (rng.random(nn) < 0.012).astype(float); grains = np.convolve(grains, np.hanning(n_(0.004)), 'same')
    sand = hp(lp(g * (0.25 + grains * 2.2), 7500), 1600) * adsr(nn, 0.15, 0.5) * np.cos(np.linspace(0, np.pi / 2, nn)) ** 2; place(out, sand * 0.12, 0.08)
    # crumble crackle from a char crunch, slowed
    cr = bp(speed(gate_tail(onset(ld(CRUNCH[i % len(CRUNCH)])), -38), 0.8), 500, 6000); place(out, env_fade(norm(cr[: n_(0.5)]), 0.001, 0.2) * 0.3, 0.02)
    out = reverb(out, IR_VALLEY(rng), 0.14)[: n_(dur)]
    return stereo(out, 0.3)


def shatter(i):
    rng = RNG(400 + i); dur = 2.0; out = np.zeros(n_(dur))
    brk = ['ice-breakingsh__LedasLuzta.wav', 'ice-breakingsh__LedasLuzta33.wav', 'ice-breakingsh__LedasLuzta4.wav', 'glass-break__glass_breaking.wav', 'ice-breakingsh__LedasLuzta5.wav']
    gb = ['75-cc0-breakin__bfh1_glass_breaking_0%d.wav' % k for k in (1, 3, 4, 6, 2)]
    a = gate_tail(onset(ld(brk[i % len(brk)])), -40); place(out, norm(hp(speed(a, rng.uniform(0.9, 1.05)), 250)) * 0.75, 0.0)
    b = gate_tail(onset(ld(gb[i % len(gb)])), -40); place(out, norm(hp(speed(b, rng.uniform(0.8, 0.95)), 400)) * 0.45, 0.004)
    # crystalline ring: inharmonic partials, fast decays (the frozen body singing as it breaks)
    nn = n_(1.2); t = np.arange(nn) / SR; f0 = rng.uniform(1900, 2600); ring = np.zeros(nn)
    for k, (r, tau) in enumerate([(1, 0.22), (1.53, 0.16), (2.31, 0.12), (3.07, 0.08), (4.12, 0.05)]):
        ring += np.sin(2 * np.pi * f0 * r * t + rng.uniform(0, 6.28)) * np.exp(-t / tau) * (0.8 ** k)
    place(out, ring * 0.09, 0.003)
    for k in range(3):   # debris tinkle settling
        fl = gate_tail(onset(ld('75-cc0-breakin__bfh1_glass_falling_0%d.wav' % (1 + (i + k) % 4))), -42)
        place(out, norm(hp(speed(fl, rng.uniform(1.0, 1.3)), 1500)) * (0.3 - 0.07 * k), 0.12 + 0.18 * k + rng.uniform(0, 0.06))
    body = lp(speed(gate_tail(onset(ld(IMPACT_BODY[i % len(IMPACT_BODY)])), -36), 0.75), 1500); place(out, tight(norm(body), 0.03, 0.07) * 0.55, 0.0)
    out += np.pad(sub_thump(0.3, 95, 36, 0.05, 0.12, 2.0), (0, n_(dur) - n_(0.3))) * 0.6
    out = reverb(out, IR_VALLEY(rng), 0.2)[: n_(dur)]
    return stereo(out, 0.45)


def freeze(i):
    rng = RNG(500 + i); dur = 1.8; out = np.zeros(n_(dur))
    cs = gate_tail(onset(ld('ice-spells__coldsnap.wav')), -45)[: n_(1.2)]; cs = hp(speed(cs, [1.0, 0.85, 1.15][i % 3]), 500)
    place(out, env_fade(norm(cs), 0.0005, 0.3) * 0.85, 0.0)
    ic = gate_tail(onset(ld(['ice-spells__ice.wav', 'ice-breakingsh__LedasLuzta2.wav', 'ice-breakingsh__LedasLuzta33.wav'][i % 3])), -40)
    place(out, norm(hp(speed(ic, 1.35), 1800)) * 0.25, 0.03)   # frost crackling over the body
    # glassy time-stop 'shing': bright partials that freeze in pitch (no decay of pitch), quick swell then a held shimmer
    nn = n_(1.4); t = np.arange(nn) / SR; f0 = [1320, 1480, 1175][i % 3]; sh = np.zeros(nn)
    for k, r in enumerate([1, 2.01, 2.76, 4.07, 5.43]):   # each partial a detuned pair (beating shimmer, not a test tone), shorter up high
        for dt in (-1, 1):
            sh += np.sin(2 * np.pi * (f0 * r + dt * rng.uniform(1.5, 4)) * t + rng.uniform(0, 6.3)) * (0.6 ** k) * np.exp(-t / (0.5 / (1 + k * 0.6)))
    sh *= adsr(nn, 0.003, 10.0); sh = sh * (1 + 0.5 * bp(rng.standard_normal(nn), 20, 80) / 0.05).clip(0, 2); place(out, sh * 0.09, 0.0)
    # the world stops: a noise bed tape-stopped (pitch falls to nothing) + a sub drop
    w = bp(noise(0.7, rng), 300, 5000); w = speed(w, 1.0); ts = np.zeros(n_(0.7)); r = np.linspace(1.0, 0.05, n_(0.7)) ** 1.5
    pos = np.cumsum(r); pos = pos[pos < len(w) - 1]; ts[:len(pos)] = np.interp(pos, np.arange(len(w)), w) * np.linspace(1, 0, len(pos)) ** 1.2
    place(out, lp(ts, 4000) * 0.12, 0.0)
    sd = sine_sweep(1.0, 150, 28, 0.22) * adsr(n_(1.0), 0.003, 0.35); place(out, endfade(tanh_sat(sd, 3.0)) * 0.6, 0.0)
    out = reverb(out, verb_ir(2.0, 1.6, rng, 7000, 0.015, ((0.05, 0.2),)), 0.25)[: n_(dur)]
    return stereo(out, 0.5)


def thaw(i):
    rng = RNG(550 + i); dur = 0.9; out = np.zeros(n_(dur))
    src = ld(['ice-breakingsh__LedasLuzta4.wav', 'ice-breakingsh__LedasLuzta5.wav', 'ice-breakingsh__LedasLuzta.wav'][i % 3])
    c = gate_tail(onset(src), -40)[: n_(0.45)]; place(out, env_fade(norm(hp(speed(c, 1.1), 600)), 0.0005, 0.12) * 0.7, 0.0)
    # time resumes: a short reversed air rising into the crack
    w = whoosh_core(0.35, 400, 2500, 0.3, rng)[::-1][::-1]; place(out, w * adsr(len(w), 0.3, 0.02, 2) * 0.35, 0.0)
    out += np.pad(sub_thump(0.15, 140, 60, 0.03, 0.05, 1.5), (0, n_(dur) - n_(0.15))) * 0.3
    out = reverb(out, IR_VALLEY(rng), 0.15)[: n_(dur)]
    return stereo(out, 0.35)


def rewind(i):
    """0.6 s of rewound time: reversed whoosh and tape chatter rising, snap at 0.6 s, a short tail"""
    rng = RNG(600 + i); T = 0.6; dur = 1.1; out = np.zeros(n_(dur))
    srcs = [ld('cave-in__cave_in_-_starninjas.wav'), ld('ghoul_04.wav'), ld('punch_19.wav'), ld('ghost-breath__ghostbreath.wav')]
    s = np.concatenate([srcs[i % 4], srcs[(i + 1) % 4]]); ch = grains_rewind(bp(s, 200, 7000), T, 1.0, 3.2, rng, 0.04)
    place(out, ch * adsr(n_(T), T * 0.9, 0.02, 1.5) * 0.35, 0.0)
    # reversed swell: a whoosh reversed so it grows into the snap; rising pitch band
    nn = n_(T); fcur = np.linspace(300, 3500, nn) ** 1.0; sw = sweep_filter_noise(nn, fcur, 2.5, rng) * np.linspace(0.1, 1, nn) ** 2
    place(out, sw * 0.5, 0.0)
    # rising tone (tape speeding) under it
    tt = np.arange(nn) / SR; f = 110 * 2 ** (tt / T * 2.5); tone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    place(out, lp(tone, 1800) * np.linspace(0, 1, nn) ** 3 * 0.035, 0.0)
    # the snap: wood crack + sub tick, then a tiny shimmer tail
    sn = gate_tail(onset(ld(SNAP[i % len(SNAP)])), -36)[: n_(0.12)]; place(out, env_fade(norm(hp(sn, 800)), 0.0003, 0.05) * 0.8, T)
    place(out, sub_thump(0.14, 160, 60, 0.02, 0.04, 2.0) * 0.6, T)
    tl = endfade(bp(noise(0.4, rng), 2500, 9000) * adsr(n_(0.4), 0.002, 0.08)); place(out, tl * 0.06, T)
    out = reverb(out, IR_VALLEY(rng), 0.12)[: n_(dur)]
    return stereo(out, 0.5)


def loop_(i):
    """the time loop: a huge hit as the world snaps back, then a reversed swell pulling into a second, softer landing"""
    rng = RNG(700 + i); dur = 2.6; out = np.zeros(n_(dur))
    hit = impact(i + 3, True, rng)[:, 0]; place(out, hit * 0.9, 0.0)
    out += np.pad(endfade(tanh_sat(sine_sweep(1.0, 70, 25, 0.3) * adsr(n_(1.0), 0.003, 0.4), 2.0)), (0, n_(dur) - n_(1.0))) * 0.7
    # reversed swell: a reverberant boom reversed (the past rushing back)
    b = gate_tail(onset(ld('cave-in__cave_in_-_starninjas.wav')), -45)[: n_(1.4)]; b = reverb(lp(b, 3000), verb_ir(2.5, 2.0, rng, 3000), 0.6)[: n_(1.4)]
    b = b[::-1] * np.linspace(0, 1, len(b)) ** 1.5; place(out, norm(b) * 0.55, 0.4)
    ch = grains_rewind(bp(ld('ghoul_02.wav'), 250, 6000), 1.3, 0.8, 2.5, rng, 0.05); place(out, ch * np.linspace(0, 1, len(ch)) ** 2 * 0.18, 0.5)
    place(out, sub_thump(0.4, 90, 38, 0.06, 0.15, 2.0) * 0.7, 1.8)
    sn = gate_tail(onset(ld(SNAP[(i + 2) % len(SNAP)])), -36)[: n_(0.1)]; place(out, env_fade(norm(hp(sn, 900)), 0.0003, 0.04) * 0.4, 1.8)
    out = reverb(out, IR_VALLEY(rng), 0.18)[: n_(dur)]
    return stereo(out, 0.5)


GRUNTS = ['sls_00.wav', 'sls_02.wav', 'sls_03.wav', 'sls_06.wav', 'sls_07.wav', 'pain-sounds-by__Painsounds_v2_-_Track_2_-_Hurgh.wav']


def hurt(i):
    rng = RNG(800 + i); dur = 1.0; out = np.zeros(n_(dur))
    body = tight(norm(lp(speed(gate_tail(onset(ld(IMPACT_BODY[(i * 3 + 2) % len(IMPACT_BODY)])), -36), 0.72), 2200)), 0.03, 0.07); place(out, body * 0.8, 0.0); place(out, norm(bp(body, 220, 900)) * 0.35, 0.0)
    out += np.pad(sub_thump(0.2, 95, 45, 0.04, 0.08, 2.0), (0, n_(dur) - n_(0.2))) * 0.6
    sn = gate_tail(onset(ld(SNAP[(i + 1) % len(SNAP)])), -34)[: n_(0.04)]; place(out, env_fade(norm(hp(sn, 2000)), 0.0003, 0.015) * 0.3, 0.0)
    g = gate_tail(onset(ld(GRUNTS[i % len(GRUNTS)])), -38)[: n_(0.7)]; g = speed(g, rng.uniform(0.94, 1.03))
    g = hp(lp(g, 7000), 120); place(out, env_fade(norm(g), 0.004, 0.1) * 0.8, 0.035)
    out = reverb(out, IR_VALLEY(rng), 0.08)[: n_(dur)]
    return stereo(out, 0.15)


def unmade(x, rng, semis, ring_f, breath=0.35):
    """the Hollow's voice: a real snarl pitched down, ring-modulated a little, doubled by its own breath shape"""
    y = speed(x, st(semis)); y = ringmod(y, ring_f, 0.3); w = whisperize(y, rng)
    y = norm(y) * (1 - breath) + norm(w) * breath
    dbl = speed(x, st(semis - 0.35))[: len(y)]; y[:len(dbl)] += norm(ringmod(dbl, ring_f * 1.5, 0.3)) * 0.3   # a second, detuned throat
    return hp(y, 90)


def hiss(i):
    """windup tell: a rising inhale hiss (0.6 s) that ends sharp, readable over the fight"""
    rng = RNG(900 + i); dur = 0.75; T = 0.6; out = np.zeros(n_(dur))
    br = ld(['ghost-breath__ghostbreath.wav', 'ghost-breath__montageAudio-20120408_40142754.wav', '80-cc0-creatur__breath.wav', '80-cc0-creture__breath_02.wav'][i % 4])
    br = onset(br); br = br[: n_(T * 1.4)][::-1]; br = speed(br, 1.4)[: n_(T)]   # reversed exhale = an inhale
    nn = n_(T); fc = 1200 * 2 ** (np.linspace(0, 1, nn) ** 1.5 * 1.6); ris = sweep_filter_noise(nn, fc, 3.0, rng)
    e = np.linspace(0.05, 1, nn) ** 2.2; e[-n_(0.02):] *= np.linspace(1, 0, n_(0.02))
    br = np.pad(br, (0, max(0, nn - len(br))))[:nn]
    place(out, (norm(hp(br, 500)) * 0.6 + norm(ris) * 0.5) * e, 0.0)
    rat = speed(gate_tail(onset(ld(['snarl3_01.wav', 'snarl3_03.wav', 'snatk_02.wav', 'snarl3_05.wav'][i % 4])), -40), st(-5))[: nn]
    place(out, hp(rat, 200) * np.linspace(0, 1, len(rat)) ** 2 * 0.3 / (np.abs(rat).max() + 1e-9), 0.0)
    out = reverb(out, IR_VALLEY(rng), 0.12)[: n_(dur)]
    return stereo(out, 0.3)


def shriek(i):
    """the blow: a short unmade shriek over the Hollow's arm whoosh"""
    rng = RNG(1000 + i); dur = 0.9; out = np.zeros(n_(dur))
    src = ['snatk_00.wav', 'snatk_03.wav', 'snatk_05.wav', '80-cc0-creture__attack_02.wav', '80-cc0-creatur__scream_01.wav', 'snatk_07.wav'][i % 6]
    v = gate_tail(onset(ld(src)), -38)[: n_(0.7)]; v = unmade(v, rng, rng.uniform(-4, -2), rng.uniform(28, 45), 0.3)[: n_(0.6)]
    place(out, env_fade(norm(v), 0.005, 0.15) * 0.8, 0.02)
    w = whoosh_core(0.32, 250, 1100, 0.12, rng, 1.5); place(out, w * 0.5, 0.0)
    out = reverb(out, IR_VALLEY(rng), 0.12)[: n_(dur)]
    return stereo(out, 0.3)


def death(i):
    """the Hollow's death exhale: a long, falling breath that thins into ash"""
    rng = RNG(1100 + i); dur = 2.0; out = np.zeros(n_(dur))
    src = ['80-cc0-creture__die_02.wav', 'undead-moans__undead-2.wav', 'ghoul_07.wav', '80-cc0-creture__die_04.wav', 'undead-moans__undead-4.wav'][i % 5]
    v = gate_tail(onset(ld(src)), -40)[: n_(1.4)]; y = unmade(v, rng, rng.uniform(-6, -4), rng.uniform(20, 32), 0.5)
    y = y[: n_(1.8)]; nn = len(y); fall = np.exp(-np.arange(nn) / SR / 0.45) * np.cos(np.linspace(0, np.pi / 2, nn))
    place(out, norm(y) * fall * 0.7, 0.0)
    ex = whisperize(y, rng); place(out, norm(lp(ex, 6000)) * np.linspace(0.2, 1, len(ex)) * np.linspace(1, 0, len(ex)) * 0.35, 0.15)
    out = reverb(out, IR_VALLEY(rng), 0.18)[: n_(dur)]
    return stereo(out, 0.3)


def wave(i):
    """wave start: a bone horn call over two war-drum hits"""
    rng = RNG(1200 + i); dur = 3.6; out = np.zeros(n_(dur))
    h = ld('their-coming-g__theircoming.wav'); calls = [(0.0, 2.9), (3.45, 6.4), (6.95, 9.9)]; a, b = calls[i % 3]
    hc = gate_tail(sec(h, a, b), -40); hc = speed(hc, [0.94, 0.89, 1.0][i % 3]); hc = lp(hc, 6000)
    place(out, env_fade(norm(hp(hc, 180)), 0.01, 0.5) * 0.95, 0.18)
    dr = ld('horde-war-drum__horde_war_drums_by_william_hector.wav'); hits = [0.0, 0.47, 0.94, 1.88]
    for k, t in enumerate([0.0, 0.55]):
        d = gate_tail(onset(sec(dr, hits[(i + k) % 4], hits[(i + k) % 4] + 0.45)), -36); d = norm(lp(d, 5000)); place(out, (d + norm(bp(tanh_sat(d, 4), 250, 1500)) * 0.4) * (0.8 - 0.2 * k), t)
        place(out, sub_thump(0.4, 70, 40, 0.08, 0.18, 1.6) * 0.45, t)
    out = reverb(out, verb_ir(3.0, 2.2, rng, 3000, 0.03, ((0.18, 0.2), (0.41, 0.12))), 0.3)[: n_(dur)]
    return stereo(out, 0.4)


def snatch(i):
    rng = RNG(1300 + i); dur = 1.2; out = np.zeros(n_(dur))
    fire = ld(['80-cc0-rpg-sfx__spell_fire_01.wav', '80-cc0-rpg-sfx__spell_fire_04.wav', '80-cc0-rpg-sfx__spell_fire_06.wav'][i % 3])
    place(out, norm(gate_tail(onset(fire), -40)) * 0.6, 0.02)
    w = whoosh_core(0.4, 200, 900, 0.15, rng, 1.3); place(out, w * 0.6, 0.0)
    v = unmade(gate_tail(onset(ld(['snatk_04.wav', 'snatk_06.wav', 'snatk_09.wav'][i % 3])), -38)[: n_(0.5)], rng, -1, 50, 0.4)
    place(out, env_fade(norm(v), 0.005, 0.12) * 0.45, 0.08)
    out = reverb(out, IR_VALLEY(rng), 0.12)[: n_(dur)]
    return stereo(out, 0.35)


def heart(i):
    """one lub-dub (the low-health loop plays them at a rate set by health); saturated so a phone speaker hears it"""
    rng = RNG(1400 + i); h = ld('heartbeat-sing__heartbeat.mp3_.wav'); h = onset(h)[: n_(0.75)]
    h = speed(h, [1.0, 0.95, 1.05][i % 3]); h = gate_tail(h, -40); y = tanh_sat(norm(lp(h, 900)) * 1.0, 2.5)
    knock = bp(tanh_sat(y, 8.0), 250, 900); y = y * 0.6 + norm(knock) * 0.55   # the chest knock a phone speaker can play
    y = env_fade(y, 0.001, 0.08); return stereo(y, 0.0)


FAM = {   # name: (builder, variants, LUFS target)
    'f_swing': (lambda i: swing(i, False), 5, -19.0), 'f_swingh': (lambda i: swing(i, True), 4, -17.5),
    'f_hit': (lambda i: impact(i), 6, -14.0), 'f_fin': (lambda i: impact(i, True), 3, -13.0),
    'f_kill': (kill, 4, -16.0), 'f_shatter': (shatter, 4, -14.5),
    'f_freeze': (freeze, 3, -15.0), 'f_thaw': (thaw, 3, -19.0), 'f_rewind': (rewind, 3, -15.0), 'f_loop': (loop_, 3, -14.0),
    'f_hurt': (hurt, 5, -14.5), 'f_hiss': (hiss, 4, -19.0), 'f_shriek': (shriek, 5, -16.0), 'f_death': (death, 4, -18.0),
    'f_wave': (wave, 3, -15.0), 'f_snatch': (snatch, 3, -16.0), 'f_heart': (heart, 3, -18.0),
}
CLIP = {'f_hit': 2.0, 'f_fin': 2.0, 'f_hurt': 1.6, 'f_loop': 1.6, 'f_shatter': 1.4, 'f_kill': 1.4}
if __name__ == '__main__':
    for name, (fn, nv, tgt) in FAM.items():
        if A.only and name not in A.only.split(','): continue
        for i in range(nv): finish(fn(i), tgt, f'{name}_{i + 1}', clip=CLIP.get(name, 0.0))
