"""The trailer's own score, played by recordings of real players one note at a time (VS Chamber Orchestra: Community Edition, Versilian Studios, CC0: github.com/sgossner/VSCO-2-CE).
   python3 lab/front/score.py SAMPLES_FOLDER OUT.wav [NOTES.py]       (theme_notes.py = the main theme, as Raju chose on 2 Jan, with a bass of its own)   SAMPLES_FOLDER = the unpacked VSCO-2-CE-master.  72 to the minute, one bar 3.333 s, so that every cut of edit.json falls on a beat."""
import sys, os, glob, re, numpy as np, soundfile as sf
from math import gcd
from scipy.signal import resample_poly, fftconvolve, butter, sosfilt
from concurrent.futures import ProcessPoolExecutor
ROOT, OUT = sys.argv[1], sys.argv[2]; NOTES = sys.argv[3] if len(sys.argv) > 3 else 'score_notes.py'; SR = 48000; BEAT = 60 / 72; BAR = 4 * BEAT; LEN = 19 * BAR + 3; NN = {n: i for i, n in enumerate('C C# D D# E F F# G G# A A# B'.split())}; rng = np.random.default_rng(11)
# name: folder, place from left to right, how deep in the hall, loudness
I = {'vln': ('Strings/Violin Section/susVib', -.45, .32, 1), 'vlns': ('Strings/Violin Section/Spic', -.45, .25, 1), 'vlnt': ('Strings/Violin Section/Trem', -.45, .35, 1), 'vla': ('Strings/Viola Section/susvib', .15, .32, 1), 'vlas': ('Strings/Viola Section/spic', .2, .25, 1), 'vc': ('Strings/Cello Section/susvib', .4, .3, 1), 'vcs': ('Strings/Cello Section/spic', .4, .22, 1), 'cb': ('Strings/Solo Contrabass/SusVib', .5, .3, 1), 'cbs': ('Strings/Solo Contrabass/Spic', .5, .22, 1), 'solo': ('Strings/Solo Violin/Arco Vib', -.12, .45, 1), 'hn': ('Brass/F Horn/sus', -.3, .5, 1), 'tb': ('Brass/Tenor Trombone/sus', .35, .42, 1), 'tbs': ('Brass/Tenor Trombone/stac', .35, .38, 1), 'tu': ('Brass/Tuba/sus', .25, .42, 1), 'tp': ('Brass/Trumpet/sus', .1, .5, 1), 'harp': ('Strings/Harp', -.6, .35, 1), 'pno': ('Keys/Upright Nr1', 0, .5, 1)}
HZ = np.fft
def pitch(y, sr, nm):
    s = y[int(.15 * sr):int(.95 * sr)]; s = s if len(s) > 6000 else y[:int(.5 * sr)]; s = s * np.hanning(len(s)); S = np.abs(HZ.rfft(s, 1 << 18)); f = sr / (1 << 18); S /= S.max() + 1e-12; c = nm + np.arange(-.6, .61, .02)
    def score(m):
        f0 = 440 * 2 ** ((m - 69) / 12); t = 0
        for h in range(1, 9):
            i = int(round(f0 * h / f))
            if i + 3 < len(S): t += np.log(1e-3 + S[max(0, i - 2):i + 3].max()) / h ** .3
        return t
    v = [score(q) for q in c]; return float(c[int(np.argmax(v))])
def octave(k, files):
    """their names count octaves in different ways: the whole instrument's shift is the one that fits most notes"""
    return 12 if k not in ('solo', 'harp', 'pno') else 0
def read(a):
    k, f = a; g = re.search(r'_([A-G]#?)(-?\d)_', f)
    if not g: return None
    x, sr = sf.read(f, dtype='float32'); x = x if x.ndim > 1 else np.stack([x, x], 1); y = x.mean(1); e = np.sqrt(np.convolve(y ** 2, np.ones(480) / 480, 'same')); on = max(0, int(np.argmax(e > e.max() * .06)) - int(.004 * sr)); x = x[on:on + int(9 * sr)]; y = x.mean(1); nm = NN[g[1]] + 12 * int(g[2]) + 12 + octave(k, None); p = pitch(y, sr, nm); body = y[int(.05 * sr):int(1.2 * sr)]
    lay = re.search(r'_(v\d|pp|p|mf|mp|f|ff)[_.]', f[f.rfind('/'):]); return dict(k=k, f=f, p=p, nm=nm, x=x, sr=sr, r=float(np.sqrt((body ** 2).mean()) + 1e-9), lay=lay[1] if lay else '', bright=0)
LAY = {'v1': 0, 'v2': .5, 'v3': 1, 'v4': 1, 'pp': 0, 'p': .2, 'mp': .4, 'mf': .5, 'f': 1, 'ff': 1}
def load():
    J = [(k, f) for k, v in I.items() for f in sorted(glob.glob(f'{ROOT}/{v[0]}/*.wav'))]
    with ProcessPoolExecutor(4) as p: R = [r for r in p.map(read, J, chunksize=6) if r]
    B = {}; [B.setdefault(r['k'], []).append(r) for r in R]; return B
dry = np.zeros((int(LEN * SR), 2), np.float32); wet = np.zeros_like(dry); last = {}
def put(x, t, g, pan, depth):
    i = int(t * SR); x = x[:max(0, len(dry) - i)]
    if i < 0 or not len(x): return
    l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414; y = x * np.array([l, r], np.float32) * g; dry[i:i + len(x)] += y * (1 - depth * .5); wet[i:i + len(x)] += y * depth
def note(k, t, d, m, v, swell=None, att=None, rel=None):
    """k instrument, t and d in beats, m pitch, v 0..1; swell (from, to): the loudness moves over the note"""
    short = k in ('vlns', 'vlas', 'vcs', 'cbs', 'tbs'); B = BANK[k]; layers = sorted({LAY.get(r['lay'], .5) for r in B}); L = min(layers, key=lambda q: abs(q - v)); C = [r for r in B if LAY.get(r['lay'], .5) == L] or B; dm = min(abs(r['nm'] - m) for r in C); C = [r for r in C if abs(r['nm'] - m) <= dm + .01]; key = (k, round(m)); n = last[key] = (last.get(key, -1) + 1); r = C[n % len(C)]
    q = 2 ** ((m - r['p']) / 12) * r['sr'] / SR; dur = d * BEAT; need = int((dur + 1.4) * SR * q) + 8; x = r['x'][:need]; idx = np.arange(0, max(1, len(x) - 2), q); i0 = idx.astype(int); fr = (idx - i0)[:, None].astype(np.float32); y = x[i0] * (1 - fr) + x[i0 + 1] * fr; y = y / r['r'] * .05
    ring = k in ('harp', 'pno'); a = att if att is not None else (.002 if short or ring else .09 if k not in ('hn', 'tb', 'tu', 'tp') else .035); R = rel if rel is not None else (.25 if short else 1.2 if ring else .38); n = len(y); tt = np.arange(n) / SR; env = np.minimum(1, tt / a) * np.clip(1 - (tt - dur - (0.1 if short else 0)) / R, 0, 1) ** 1.5
    if swell: env *= np.interp(tt, [0, dur], swell)
    y = (y * env[:, None]).astype(np.float32); _, pan, dep, g = I[k]; put(y, t * BEAT + rng.normal(0, .006) + .012, g * (v ** 1.35), pan, dep)
def hit(pat, t, g, pan=0, depth=.4, rate=1., rel=None, last_=None):
    f = sorted(glob.glob(f'{ROOT}/{pat}')); assert f, pat; key = pat; n = last[key] = last.get(key, -1) + 1; x, sr = sf.read(f[n % len(f)], dtype='float32'); x = x if x.ndim > 1 else np.stack([x, x], 1); e = np.abs(x).max(1); on = int(np.argmax(e > e.max() * .1)); on = max(0, on - 200) if rel is None else 0; x = x[on:]; idx = np.arange(0, len(x) - 2, rate * sr / SR); y = x[idx.astype(int)] / e.max() * .5
    if rel is not None: y = y[:int(rel * SR)].copy(); y *= np.minimum(1, np.arange(len(y)) / (.05 * SR))[:, None]; w = min(len(y), int(.06 * SR)); y[-w:] *= np.linspace(1, 0, w)[:, None]
    if last_: y = y[:int(last_ * SR)] * np.linspace(1, 0, min(len(y), int(last_ * SR)))[:, None] ** 1.2
    put(y, t * BEAT, g * DRUM, pan, depth)
DRUM = 1.7
BANK = load(); print({k: (len(v), 'off by', round(max(abs(r['p'] - r['nm']) for r in v), 2)) for k, v in BANK.items()})
N = lambda s: NN[s[:-1]] + 12 * int(s[-1]) + 12
def line(k, t, s, v, up=0, **kw):
    """'A4:2 A#4:1 A4:1' one after another"""
    for q in s.split(): m, d = q.split(':'); d = float(d); (note(k, t, d * 1.03, N(m) + up, v, **kw) if m != '-' else None); t += d
def chord(k, t, d, s, v, **kw): [note(k, t, d, N(m), v, **kw) for m in s.split()]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), NOTES)).read())
# --- the hall: early reflections, then a dark tail of 2.4 s
n = int(3.2 * SR); tt = np.arange(n) / SR; ir = rng.normal(0, 1, (n, 2)) * (10 ** (-3 * tt / 2.4))[:, None]; lo = sosfilt(butter(2, 2600, fs=SR, output='sos'), ir, axis=0); mid = sosfilt(butter(1, 6500, fs=SR, output='sos'), ir, axis=0) * np.exp(-tt * 3.2)[:, None]; ir = (lo + mid * .7) * np.minimum(1, tt / .03)[:, None]; ir = sosfilt(butter(2, 140, 'high', fs=SR, output='sos'), ir, axis=0)
for d, g in ((.013, .5), (.021, -.4), (.034, .35), (.047, .28), (.061, -.2)): ir[int(d * SR), rng.integers(2)] += g * 9
ir /= np.sqrt((ir ** 2).sum(0)).max(); hall = np.stack([fftconvolve(wet[:, c], ir[:, c])[:len(dry)] for c in (0, 1)], 1); mixd = dry + hall * 1.5; mixd = sosfilt(butter(2, 28, 'high', fs=SR, output='sos'), mixd, axis=0)
mixd = finish(mixd) if 'finish' in globals() else mixd
# gentle glue: loud places give way a little, nothing is cut off
e = np.sqrt(np.convolve((mixd ** 2).mean(1), np.ones(SR // 4) / (SR // 4), 'same')); ref = np.percentile(e, 92); g = np.where(e > ref * .7, (np.maximum(e, 1e-6) / (ref * .7)) ** -.2, 1); mixd = mixd * g[:, None]; pk = np.percentile(np.abs(mixd).max(1), 99.97); mixd = np.tanh(mixd / pk * 1.05) * .95; sf.write(OUT, mixd.astype(np.float32), SR)
print('every bar, dB', [round(float(20 * np.log10(np.sqrt((mixd[int(i * BAR * SR):int((i + 1) * BAR * SR)] ** 2).mean()) + 1e-9))) for i in range(19)])
