"""The voices of mission 57, made from nothing but pulses, breath and a throat (source and filter): a tiger that roars, growls and puffs, a parrot, running water. Our own, no licence. Run: python voices.py OUT_DIR"""
import sys, subprocess, numpy as np
from scipy.signal import butter, sosfilt, lfilter
SR = 44100; R = np.random.default_rng(57); OUT = sys.argv[1]
def band(x, lo, hi, n=2): return sosfilt(butter(n, [lo, hi], 'band', fs=SR, output='sos'), x)
def low(x, f, n=2): return sosfilt(butter(n, f, 'low', fs=SR, output='sos'), x)
def form(x, l):
    o = np.zeros_like(x)
    for f, bw, g in l:
        r = np.exp(-np.pi * bw / SR); a = [1, -2 * r * np.cos(2 * np.pi * f / SR), r * r]; y = lfilter([1 - r], a, x); o += g * y / (np.abs(y).max() + 1e-9)
    return o
def curve(T, pts): t = np.linspace(0, 1, int(T * SR)); return np.interp(t, [p[0] for p in pts], [p[1] for p in pts])
def wob(n, hz, amt): x = low(R.standard_normal(n + SR), hz)[SR:]; return 1 + amt * x / (x.std() + 1e-9)
def voice(f, rough):
    """pulses of the voice folds: no two the same, every second one weaker (that's what sounds big)"""
    n = len(f); ph = np.cumsum(f * wob(n, 18, rough * .5)) / SR; k = np.floor(ph).astype(int); fr = ph - k; amp = 1 + rough * 3 * R.standard_normal(k.max() + 2); amp[::2] *= 1 - min(.6, rough * 4); s = np.where(fr < .6, np.sin(np.pi * fr / .6) ** 2, 0) * amp[k]; return np.diff(s, prepend=0)
def save(name, x, top=.8, drive=1.0):
    x = np.tanh(drive * x / np.abs(x).max()) ; x = x / np.abs(x).max() * top; f = int(.006 * SR); x[:f] *= np.linspace(0, 1, f); x[-4 * f:] *= np.linspace(1, 0, 4 * f)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '80k', f'{OUT}/{name}.mp3'], input=x.astype(np.float32).tobytes(), check=True); print(name, round(len(x) / SR, 2))
def room(x, T=.5, g=.16): n = int(T * SR); h = R.standard_normal(n) * np.exp(-np.arange(n) / SR * 9); y = np.fft.irfft(np.fft.rfft(np.pad(x, (0, n))) * np.fft.rfft(h, len(x) + n), len(x) + n); return np.pad(x, (0, n)) + g * y / (np.abs(y).max() + 1e-9) * np.abs(x).max()
# the roar: starts in the throat, opens like a door, falls off into a cough
for i, (T, top) in enumerate([(2.3, 205), (1.9, 185)]):
    f = curve(T, [(0, 92), (.13, top * .8), (.32, top), (.62, top * .78), (1, 74)]); e = curve(T, [(0, 0), (.06, .35), (.2, 1), (.6, .9), (.82, .4), (1, 0)]) * wob(int(T * SR), 24, .16); n = len(f)
    src = voice(f, .13); br = R.standard_normal(n) * np.clip(voice(f, .1) * 6 + .25, 0, 1.5); op = curve(T, [(0, .3), (.25, 1), (.65, .9), (1, .25)])
    a = form(src, [(330, 110, 1), (640, 130, .85), (1180, 210, .5), (2350, 380, .24)]); b = form(src, [(240, 90, 1), (480, 120, .5)]); c = band(br, 350, 2900)
    save(f'roar_{i+1}', room((a * op + b * (1 - op) + .30 * c / np.abs(c).max() * op) * e), .92, 2.2)
# the growl: so slow that one hears each pulse
for i, (T, f0) in enumerate([(1.5, 37), (1.2, 43)]):
    f = curve(T, [(0, f0 * .85), (.4, f0 * 1.15), (1, f0 * .8)]); e = curve(T, [(0, 0), (.15, .8), (.6, 1), (1, 0)]) * wob(len(f), 9, .12); s = voice(f, .07); br = band(R.standard_normal(len(f)), 200, 1400) * np.clip(np.sin(np.pi * 2 * np.cumsum(f) / SR), 0, 1)
    save(f'growl_{i+1}', (form(s, [(145, 60, 1), (290, 90, .9), (610, 140, .5), (1250, 260, .2)]) + .12 * br) * e, .8, 1.8)
# the puff through the nose, with which tigers say good day: flutter in two or three short breaths
for i, l in enumerate([[.17, .15, .24], [.16, .26]]):
    o = []
    for d in l:
        n = int(d * SR); t = np.arange(n) / SR; e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** .7; fl = .35 + .65 * np.clip(np.sin(2 * np.pi * np.cumsum(np.full(n, 31.) * wob(n, 12, .08)) / SR), 0, 1); x = R.standard_normal(n); o += [(band(x, 130, 620) + .25 * band(x, 900, 2400)) * fl * e, np.zeros(int(.045 * SR))]
    save(f'chuff_{i+1}', np.concatenate(o), .7, 1.3)
# a parrot: a scream with a crack in it
for i, l in enumerate([[(.19, 1500, 2300), (.26, 2200, 1250)], [(.12, 1900, 2500), (.10, 1800, 2400), (.24, 2350, 1400)]]):
    o = []
    for d, a, b in l:
        f = curve(d, [(0, a), (.35, max(a, b) * 1.08), (1, b)]) * (1 + .035 * np.sin(2 * np.pi * 62 * np.arange(int(d * SR)) / SR)); ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(k * ph) / k ** .8 for k in (1, 2, 3, 4)) * (1 + .5 * np.sign(np.sin(ph * .05))) + .5 * band(R.standard_normal(len(f)), 1800, 6000); o += [x * curve(d, [(0, 0), (.08, 1), (.7, .8), (1, 0)]), np.zeros(int(.05 * SR))]
    save(f'parrot_{i+1}', np.concatenate(o), .55, 1.2)
# water out of a hose, goes round without a seam
n = 3 * SR; x = R.standard_normal(n + SR // 2); w = band(x, 500, 5200) * wob(n + SR // 2, 14, .22) + 1.2 * band(x, 120, 420); k = SR // 2; w[:k] = w[:k] * np.linspace(0, 1, k) + w[n:n + k] * np.linspace(1, 0, k); w = w[:n]; w = w / np.abs(w).max() * .6
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '64k', f'{OUT}/hose_1.mp3'], input=w.astype(np.float32).tobytes(), check=True)
