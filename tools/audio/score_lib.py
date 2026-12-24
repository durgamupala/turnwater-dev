"""Turnwater score: a small sampler over real recorded instruments (VSCO 2 Community Edition, CC0, Versilian Studios).
Every pitched sample's pitch is measured (harmonic product spectrum) and the instrument's naming octave is corrected from the median
of name vs measurement; a note takes the nearest sample in the wanted dynamic layer, round-robins cycle, the sample is resampled to pitch
(cubic), sustains longer than their recording are extended by equal-power crossfades inside the held part (never a synth).
Mono, 44.1 kHz (the recordings' own rate). Used by score_compose.py."""
import glob, json, os, re
import numpy as np, soundfile as sf
from scipy import signal

SR = 44100
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
DYN = {'ppp': 0, 'pp': 1, 'p': 2, 'mp': 3, 'mf': 4, 'f': 5, 'ff': 6, 'fff': 7, 'quiet': 1, 'loud': 5}
CACHE = '/tmp/score_cache'
MAXSHIFT = 3  # semitones a recording may be moved


def midi(s):
    m = re.fullmatch(r'([A-G][#b]?)(-?\d)', s.strip()); assert m, s; return 12 * (int(m[2]) + 1) + NOTE[m[1]]


# name: (glob under the VSCO root, kind). sus = held (extended, released on note end), hit = one-shot (rings out)
INST = {
    'vln': ('Strings/Violin Section/susVib/*.wav', 'sus'), 'vln_trem': ('Strings/Violin Section/Trem/*.wav', 'sus'),
    'vln_spic': ('Strings/Violin Section/Spic/*.wav', 'hit'), 'vln_pizz': ('Strings/Violin Section/Pizz/*.wav', 'hit'),
    'vla': ('Strings/Viola Section/susvib/*.wav', 'sus'), 'vla_trem': ('Strings/Viola Section/trem/*.wav', 'sus'),
    'vla_spic': ('Strings/Viola Section/spic/*.wav', 'hit'), 'vla_pizz': ('Strings/Viola Section/pizz/*.wav', 'hit'),
    'vc': ('Strings/Cello Section/susvib/*.wav', 'sus'), 'vc_trem': ('Strings/Cello Section/trem/*.wav', 'sus'),
    'vc_spic': ('Strings/Cello Section/spic/*.wav', 'hit'), 'vc_pizz': ('Strings/Cello Section/pizzT/*.wav', 'hit'),
    'cb': ('Strings/Solo Contrabass/SusNV/*.wav', 'sus'), 'cb_pizz': ('Strings/Solo Contrabass/Pizz/*.wav', 'hit'),
    'cb_spic': ('Strings/Solo Contrabass/Spic/*.wav', 'hit'), 'cb_trem': ('Strings/Solo Contrabass/Trem/*.wav', 'sus'),
    'solo_vln': ('Strings/Solo Violin/Arco Vib/*.wav', 'sus'), 'harp': ('Strings/Harp/*.wav', 'hit'),
    'piano': ('Keys/Upright Nr1/*.wav', 'hit'), 'glock': ('Percussion/Glock/*.wav', 'hit'),
    'hn': ('Brass/F Horn/sus/*.wav', 'sus'), 'hn_stac': ('Brass/F Horn/stac/*.wav', 'hit'), 'hn_mute': ('Brass/F Horn/mute/*.wav', 'sus'),
    'tpt': ('Brass/Trumpet/sus/*.wav', 'sus'), 'tpt_stac': ('Brass/Trumpet/stac/*.wav', 'hit'),
    'tbn': ('Brass/Tenor Trombone/sus/*.wav', 'sus'), 'tbn_stac': ('Brass/Tenor Trombone/stac/*.wav', 'hit'),
    'tuba': ('Brass/Tuba/sus/*.wav', 'sus'), 'tuba_stac': ('Brass/Tuba/stac/*.wav', 'hit'),
    'cl': ('Woodwinds/Clarinet/susLong/*.wav', 'sus'), 'fl': ('Woodwinds/Flute/susvib/*.wav', 'sus'),
    'ob': ('Woodwinds/Oboe/Vib/*.wav', 'sus'), 'bsn': ('Woodwinds/Bassoon/sus/*.wav', 'sus'),
    'timp': ('Percussion/Timpani/Timpani*_Hit_*.wav', 'hit'), 'timp_roll': ('Percussion/Timpani/Rolls/*.wav', 'sus'),
}
# unpitched: name -> (glob, kind)
DRUM = {'snare': ('Percussion/Snare2-HitSN_*.wav', 'hit'), 'snare_off': ('Percussion/Snare2-HitNS_*.wav', 'hit'),
        'snare_roll': ('Percussion/Snare2-rollSN_*.wav', 'sus'), 'bd': ('Percussion/BDrumNewhit_*.wav', 'hit'),
        'cym': ('Miscellania Raw/Misc 1/cymb_timp*.wav', 'hit'), 'gong': ('Miscellania Raw/Misc 1/cymb_gong*.wav', 'hit')}


def mono(path):
    x, sr = sf.read(path, always_2d=True, dtype='float32'); x = x.mean(1)
    if sr != SR: x = signal.resample_poly(x, SR, sr).astype(np.float32)
    return x


def f0(x):
    """pitch of a recording: harmonic product spectrum over its steadiest 0.6 s after the attack"""
    a = int(0.12 * SR); seg = x[a:a + int(0.6 * SR)]
    if len(seg) < 8192: seg = x[:int(0.6 * SR)]
    seg = seg * np.hanning(len(seg)); N = 1 << 18; S = np.abs(np.fft.rfft(seg, N)); fr = np.fft.rfftfreq(N, 1 / SR); h = S.copy()
    for k in (2, 3, 4): d = S[::k]; h[:len(d)] *= d
    lo, hi = np.searchsorted(fr, [25, 2500]); return float(fr[lo + np.argmax(h[lo:hi])])


def name_pitch(f):
    m = re.search(r'[_-]([A-G]#?)(-?\d)(?=[_.\-])', os.path.basename(f)); return None if not m else 12 * (int(m[2]) + 1) + NOTE[m[1]]


def name_vel(f):
    b = os.path.basename(f).lower()
    m = re.search(r'_v(\d+)', b) or re.search(r'dyn(\d)', b)
    if m: return int(m[1])
    m = re.search(r'_(ppp|pp|p|mp|mf|ff|f|fff|quiet|loud)(?=[_.])', b); return DYN[m[1]] if m else 3


def rr_of(f):
    m = re.search(r'_rr(\d)', os.path.basename(f).lower()) or re.search(r'_(\d)(?:_sum)?\.wav$', os.path.basename(f).lower()); return int(m[1]) if m else 1


class Lib:
    def __init__(s, root):
        s.root = root; s.idx = {}; s.audio = {}; s.rr = {}; s.shifts = {}; os.makedirs(CACHE, exist_ok=True); s.used = set()

    def index(s, name):
        if name in s.idx: return s.idx[name]
        pat, kind = INST.get(name) or DRUM[name]; cache = f'{CACHE}/{name}.json'
        if os.path.exists(cache): s.idx[name] = json.load(open(cache)); return s.idx[name]
        fs = sorted(glob.glob(os.path.join(s.root, pat))); assert fs, (name, pat); S = []
        if name in DRUM:
            S = [{'f': f, 'p': 0.0, 'v': name_vel(f)} for f in fs]
        else:
            ms = []
            for f in fs:
                x = mono(f); fm = 69 + 12 * np.log2(f0(x) / 440); nm = name_pitch(f); ms.append((f, fm, nm))
            offs = [round((fm - nm) / 12) * 12 for _, fm, nm in ms if nm is not None]
            off = int(np.median(offs)) if offs else None
            for f, fm, nm in ms:
                p = float(nm + off) if (nm is not None and off is not None) else float(round(fm))
                S.append({'f': f, 'p': p, 'v': name_vel(f), 'meas': round(fm, 2)})
        s.idx[name] = S; json.dump(S, open(cache, 'w')); return S

    def wav(s, f):
        if f not in s.audio: s.audio[f] = mono(f)
        s.used.add(os.path.relpath(f, s.root)); return s.audio[f]

    def pick(s, name, note, vel):
        """the nearest recording in pitch (never more than MAXSHIFT semitones away when one exists, whatever its dynamic layer), then the layer
        nearest the wanted dynamic, then round-robin"""
        S = s.index(name); vs = sorted(set(e['v'] for e in S)); want = vs[min(len(vs) - 1, max(0, int(round(vel * (len(vs) - 1)))))]
        if name in DRUM: cand = S
        else:
            cand = [e for e in S if abs(e['p'] - note) <= MAXSHIFT + 0.01]
            if not cand: b = min(abs(e['p'] - note) for e in S); cand = [e for e in S if abs(e['p'] - note) <= b + 0.01]
        lay = min(set(e['v'] for e in cand), key=lambda v: (abs(v - want), -v)); cand = [e for e in cand if e['v'] == lay]
        best = min(abs(e['p'] - note) for e in cand); near = [e for e in cand if abs(e['p'] - note) <= best + 0.01]
        k = (name, round(note), lay); n = s.rr.get(k, 0); s.rr[k] = n + 1; e = near[n % len(near)]
        if name not in DRUM: sh = round(note - e['p'], 2); s.shifts[name] = max(s.shifts.get(name, 0), abs(sh))
        return e

    def note(s, name, note, dur, vel, rel=0.3, att=0.0, swell=0.0):
        """one note: float32 mono array at SR. dur in s (held part); rel = release; att = an added fade-in; swell = a hairpin over the held part
        (it starts and ends `swell` under its middle), so a long note breathes instead of sitting flat"""
        kind = (INST.get(name) or DRUM[name])[1]; e = s.pick(name, note, vel); x = s.wav(e['f']); ratio = 2 ** ((note - e['p']) / 12) if name not in DRUM else 1.0
        if kind == 'hit':
            n = min(int(len(x) / ratio) - 2, int((dur + rel) * SR)) if dur is not None else int(len(x) / ratio) - 2
        else:
            n = int((dur + rel) * SR)
        need = int(n * ratio) + 4
        if need > len(x): x = extend(x, need) if kind == 'sus' else np.concatenate([x, np.zeros(need - len(x), np.float32)])
        y = resample(x, ratio, n)
        env = np.ones(n, np.float32)
        if kind == 'sus' or dur is not None:
            a = min(n, int(dur * SR)); r = n - a
            if r > 0: env[a:] = np.cos(np.linspace(0, np.pi / 2, r)) ** 2
        if att > 0: k = min(n, int(att * SR)); env[:k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 2
        if swell > 0 and dur:
            a = min(n, int(dur * SR)); x = np.linspace(0, 1, a); env[:a] *= (1 - swell) + swell * np.sin(np.pi * np.clip(x * 1.15, 0, 1)) ** 0.8; env[a:] *= (1 - swell) + swell * np.sin(np.pi * min(1.0, 1.15)) ** 0.8 if a < n else 1
        return y * env * (0.45 + 0.55 * vel)


def resample(x, ratio, n):
    if abs(ratio - 1) < 1e-6: return x[:n].astype(np.float32).copy()
    if ratio > 1.02:  # going up: keep what would alias out
        x = signal.sosfilt(signal.butter(6, 0.45 * SR / ratio, 'low', fs=SR, output='sos'), x)
    t = np.arange(n) * ratio; i = np.floor(t).astype(np.int64); f = (t - i).astype(np.float32)
    xp = np.concatenate([[x[0]], x, [x[-1], x[-1], x[-1]]]).astype(np.float32); i = i + 1
    y0, y1, y2, y3 = xp[i - 1], xp[i], xp[i + 1], xp[i + 2]
    c1 = 0.5 * (y2 - y0); c2 = y0 - 2.5 * y1 + 2 * y2 - 0.5 * y3; c3 = 0.5 * (y3 - y0) + 1.5 * (y1 - y2)
    return (((c3 * f + c2) * f + c1) * f + y1).astype(np.float32)


def extend(x, need):
    """a held note longer than its recording: the held part (between the attack and where the release begins) is crossfaded onto itself"""
    e = np.sqrt(np.convolve(x.astype(np.float64) ** 2, np.ones(2205) / 2205, 'same')); mid = np.median(e[len(e) // 4: 3 * len(e) // 4])
    end = len(x) - 1
    while end > len(x) // 2 and e[end] < mid * 0.5: end -= 1
    a = int(min(0.6 * SR, end * 0.35)); b = end; xf = int(min(0.25 * SR, (b - a) // 3)); out = x[:b].astype(np.float32); k = 0
    w = np.linspace(0, np.pi / 2, xf).astype(np.float32); fi, fo = np.sin(w), np.cos(w)
    while len(out) < need:
        s0 = a + (k * 7919) % max(1, (b - a) // 3); seg = x[s0:b].astype(np.float32); k += 1
        out = np.concatenate([out[:-xf], out[-xf:] * fo + seg[:xf] * fi, seg[xf:]])
    return out


def hall(rt=2.0, pre=0.018, seed=7):
    """a room for the mono mix: early reflections, then decaying noise, darker as it dies (an impulse response, not an instrument)"""
    rng = np.random.default_rng(seed); n = int(rt * 1.3 * SR); t = np.arange(n) / SR; ir = np.zeros(n)
    for lo, hi, k in ((20, 400, 1.15), (400, 3000, 1.0), (3000, 12000, 0.55)):
        b = signal.sosfilt(signal.butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), rng.standard_normal(n)); ir += b * np.exp(-6.9 * t / (rt * k))
    ir *= np.clip(t / 0.03, 0, 1); p = int(pre * SR); ir = np.concatenate([np.zeros(p), ir])
    for d, g in ((0.011, .5), (0.019, .38), (0.027, .32), (0.041, .25), (0.055, .2), (0.071, .15)): ir[int(d * SR)] += g * (1 if rng.random() > .5 else -1)
    return (ir / np.sqrt((ir ** 2).sum())).astype(np.float32)
