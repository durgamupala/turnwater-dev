"""Shared DSP for the footstep tools (steps_build.py): loading, filters, slicing, tidying, normalising."""
import os, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
SR = 48000


def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(r, np.float32).astype(np.float64)


def sos(kind, f, order=2):
    return butter(order, f, kind, fs=SR, output='sos')


def hp(x, f, o=2): return sosfilt(sos('highpass', f, o), x)
def lp(x, f, o=2): return sosfilt(sos('lowpass', f, o), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'bandpass', fs=SR, output='sos'), x)


def peaking(x, f0, gain_db, q=0.8):
    """RBJ peaking EQ"""
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return sosfilt(np.concatenate([b / a[0], a / a[0]])[None, :], x)


def shelf_hi(x, f0, gain_db):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / 2 * np.sqrt(2); c = np.cos(w)
    b = np.array([A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)])
    a = np.array([(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al])
    return sosfilt(np.concatenate([b / a[0], a / a[0]])[None, :], x)


PHONE = [sos('highpass', 350, 4), sos('lowpass', 9000, 4)]
def phone(x):
    y = x
    for s in PHONE: y = sosfilt(s, y)
    return peaking(y, 3000, 6, 0.9)


def env(x, w=0.002):
    k = max(1, int(w * SR)); return np.sqrt(np.convolve(x ** 2, np.ones(k) / k, 'same') + 1e-20)


def tidy(x, maxlen=0.6, tail_db=-40, hpf=70, pre=0.005):
    """one clean step: onset-aligned, trimmed, faded; returns (audio, onset index inside it)"""
    x = hp(x, hpf, 2) if hpf else x.copy()
    e = env(x); pk = e.max()
    on = int(np.argmax(e > pk * 10 ** (-30 / 20)))
    st = max(0, on - int(pre * SR))
    x = x[st:]; e = e[st:]
    above = np.where(e > pk * 10 ** (tail_db / 20))[0]
    end = min(len(x), (above[-1] if len(above) else len(x)) + int(0.04 * SR), int(maxlen * SR))
    x = x[:end].copy()
    f = min(int(0.03 * SR), len(x) // 3); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    fi = int(0.0035 * SR); x[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2
    return x


def onsets(x, gap=0.25, rel=-24, hpf=150, rise=6):
    """onsets of separate hits in a long take: the 5 ms envelope rising `rise` dB over its 40 ms minimum, within `rel` dB of the loudest"""
    y = hp(x, hpf, 2); e = env(y, 0.005); pk = np.percentile(e, 99.8)
    k = int(0.04 * SR); out = []; i = k; g = int(gap * SR)
    while i < len(e):
        if e[i] > pk * 10 ** (rel / 20) and e[i] > e[i - k:i].min() * 10 ** (rise / 20):
            # walk back to the foot of the rise
            j = i
            while j > 1 and e[j - 1] < e[j] and e[j] > e[i] * 0.3: j -= 1
            out.append(j); i += g
        else:
            i += int(0.001 * SR)
    return out


def slices(x, gap=0.25, rel=-24, maxlen=0.6, **kw):
    on = onsets(x, gap, rel, **kw); res = []
    for a, b in zip(on, on[1:] + [len(x)]):
        s = x[max(0, a - int(0.01 * SR)):min(b - int(0.005 * SR), a + int(maxlen * SR))]
        if len(s) > 0.06 * SR: res.append(s)
    return res


def punch(x):
    """phone-band punch: loudest 30 ms RMS through the phone filter"""
    return env(phone(x), 0.03).max()


def norm(x, target_db=-14.0, ceil_db=-1.0):
    g = 10 ** (target_db / 20) / (punch(x) + 1e-12)
    y = x * g
    pk = np.abs(y).max()
    if pk > 10 ** (ceil_db / 20): y *= 10 ** (ceil_db / 20) / pk
    return y


def mix(*parts):
    """parts: (audio, gain, delay s) summed onto the first's onset"""
    n = max(len(p[0]) + int(p[2] * SR) for p in parts); y = np.zeros(n)
    for a, g, d in parts:
        o = int(d * SR); y[o:o + len(a)] += g * a
    return y


def unit(x): return x / (np.abs(x).max() + 1e-12)


def room(x, rt=0.55, wet_db=-13, lpf=4500, seed=0):
    """a small stone room: early reflections (delayed copies of the step) + an exponentially decaying diffuse tail.
    It is reverb applied to a real step, not a synthesised step."""
    r = np.random.default_rng(seed); n = int(rt * SR); t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-6.9 * t / rt); ir = lp(hp(ir, 300), lpf); ir[:int(0.012 * SR)] = 0
    for d, g in [(0.011, .5), (0.019, .38), (0.027, .3), (0.041, .22)]: ir[int(d * SR)] += g * 3
    ir /= np.sqrt((ir ** 2).sum())
    wet = np.convolve(x, ir)[:len(x) + n]; wet = np.pad(wet, (0, len(x) + n - len(wet)))
    y = np.zeros(len(x) + n); y[:len(x)] = x
    y += unit(wet) * np.abs(x).max() * 10 ** (wet_db / 20) * 3
    return tidy(y, maxlen=1.0, tail_db=-46, hpf=0)


def rate(x, r):
    """resample to play r times faster (pitch up)"""
    from fractions import Fraction
    f = Fraction(1 / r).limit_denominator(60)
    return resample_poly(x, f.numerator, f.denominator)



def late_peak(x, after=0.15):
    """dB of the loudest 20 ms after `after` s, re the take's loudest 20 ms: a second event inside a take shows here"""
    e = env(x, 0.02); a = int(after * SR)
    return 20 * np.log10(e[a:].max() / e.max() + 1e-12) if len(e) > a else -99.0


def harvest(x, gap=0.3, rel=-20, maxlen=0.5, hpf=90, late=-6.0, late_after=0.15, rise=6, onset_hpf=150, tail_db=-40):
    """single clean events from a long recording: sliced at onsets, tidied, kept only if nothing later in the take is within `late` dB"""
    out = []
    for s in slices(x, gap=gap, rel=rel, maxlen=maxlen + 0.05, hpf=onset_hpf, rise=rise):
        t = tidy(s, maxlen=maxlen, hpf=hpf, tail_db=tail_db)
        if len(t) > 0.06 * SR and late_peak(t, late_after) < late: out.append(t)
    return out


def limit(x, thr, look=0.0015, release=0.03):
    """a look-ahead peak limiter (gain never above 1): peaks over `thr` come down, the body of the step is untouched"""
    from scipy.ndimage import minimum_filter1d
    g = np.minimum(1.0, thr / (np.abs(x) + 1e-12)); k = max(1, int(look * SR))
    g = minimum_filter1d(g, 2 * k + 1)   # look ahead and behind: the gain is already down when the peak arrives
    a = np.exp(-1 / (release * SR)); out = np.empty_like(g); s = 1.0
    for i, v in enumerate(g):
        s = v if v < s else v + (s - v) * a; out[i] = s
    return x * out
