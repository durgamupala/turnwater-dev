"""Turnwater score: from the composed phrases (score_compose.py) to what the game ships.
  /tmp/sndqa/venv/bin/python3 tools/audio/score_build.py WAV_DIR game/public/audio/score
1. Each stem is levelled (a slow leveller over the phone band, +-6 dB, so no phrase of a bed sinks under the effects or bursts out of them; rests
   stay rests), then each file's peaks are held to CREST dB over its stem's phone loudness (look-ahead limiter).
2. Each group (stems that play together) is scaled as one, so its loudest layering peaks at PEAK dBTP; the balance inside stays as composed.
3. The per-mood trims (dB, in score.json) are measured, not guessed: each mood's mix, made as src/audio/score.ts makes it (LAYERS), over every
   phrase and every variant (rests included), through the phone model (high-pass 350 Hz 24 dB/oct, low-pass 9 kHz 24 dB/oct, +6 dB over
   2-4 kHz), is set to TARGET (BS.1770). The battle's trim is a curve over danger (DANGER) that makes its loudness follow BATTLE(d).
4. Files are resampled to 32 kHz and encoded mono MP3 (VBR). score.json is the manifest the game reads; credits.json lists every sample."""
import json, os, subprocess, sys, itertools
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal
from scipy.ndimage import minimum_filter1d

SR, OUT_SR, VBR, PEAK = 44100, 32000, '7', -1.5
TARGET = {'calm': -24.0, 'mystery': -24.5, 'kitchen': -26.0, 'evening': -25.0, 'tension': -26.0, 'win': -21.0, 'loss': -23.0, 'hit': -21.0}
DANGER = [round(0.1 * k, 1) for k in range(11)]
BATTLE_PTS = [(0.0, -28.5), (0.2, -27.8), (0.5, -24.0), (0.9, -21.3), (1.0, -20.9)]  # battle loudness (phone LUFS) over danger: 6.5 LU from 0.2 to 0.9
BAL = {('home', 'bed'): 3.0, ('evening', 'bed'): 2.0, ('mystery', 'box'): 4.0}  # dB on a stem after levelling: accompaniment nearer its melody
LIFT_MAX, LIFT_ROOM = 9.0, 3.0  # while a stem rests the others rise, to LIFT_ROOM LU under the full mix, at most LIFT_MAX dB
CREST = {'low': 13.0, 'drive': 15.0, 'brass': 14.0, 'bed': 15.0, 'top': 16.0, 'box': 17.0, 'voice': 15.0, 'kitchen': 16.0}


def BATTLE(d): return float(np.interp(d, [p[0] for p in BATTLE_PTS], [p[1] for p in BATTLE_PTS]))


def ss(a, b, x): t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def LAYERS(mood, d=1.0):
    """the same table as layers() in src/audio/score.ts: (group, {stem: gain})"""
    if mood in ('calm', 'win'): return 'home', {'bed': 1.0, 'top': 1.0}
    if mood == 'mystery': return 'mystery', {'box': 1.0, 'voice': 1.0}
    if mood == 'evening': return 'evening', {'bed': 1.0, 'top': 1.0}
    if mood == 'kitchen': return 'kitchen', {'kitchen': 1.0}
    if mood == 'tension': return 'war', {'low': 1.0, 'drive': 0.4, 'brass': 0.0}
    if mood == 'battle': return 'war', {'low': 1.0, 'drive': ss(0.05, 0.45, d) * (0.75 + 0.25 * d), 'brass': ss(0.3, 0.75, d)}
    raise KeyError(mood)


def phone(x, sr=SR):
    y = signal.sosfilt(np.vstack([signal.butter(4, 350, 'highpass', fs=sr, output='sos'), signal.butter(4, 9000, 'lowpass', fs=sr, output='sos')]), x)
    return y + signal.sosfilt(signal.butter(2, [2000, 4000], 'bandpass', fs=sr, output='sos'), y) * (10 ** (6 / 20) - 1)


def tp(x): return 20 * np.log10(np.max(np.abs(signal.resample_poly(x, 4, 1))) + 1e-12)
def lufs(x, sr=SR): return pyln.Meter(sr).integrated_loudness(phone(x, sr))


def env_db(x, win=1.0, hop=0.05):
    p = phone(x) ** 2; n, h = int(win * SR), int(hop * SR); c = np.concatenate([[0], np.cumsum(p)]); i = np.arange(0, max(1, len(x) - n), h)
    return i + n // 2, 10 * np.log10((c[np.minimum(i + n, len(p))] - c[i]) / n + 1e-14)


def level(x, target, rng=6.0):
    """slow leveller: towards `target` (dB, phone RMS over 1 s), at most +-rng dB, smooth (1.5 s); what is near silence is left alone"""
    at, e = env_db(x); g = np.clip(target - e, -rng, rng); g[e < target - 24] = 0.0
    k = max(1, int(1.5 / 0.05)); g = np.convolve(np.pad(g, k, mode='edge'), np.ones(k) / k, 'same')[k:-k]
    return x * 10 ** (np.interp(np.arange(len(x)), at, g) / 20)


def limit(y, ceil_db, look=0.006, rel=0.15, hop=32):
    c = 10 ** (ceil_db / 20); need = np.minimum(1.0, c / (np.abs(y) + 1e-12)); n = len(y); m = -(-n // hop)
    blk = np.pad(need, (0, m * hop - n), constant_values=1).reshape(m, hop).min(1); w = max(1, int(look * SR / hop))
    g = minimum_filter1d(blk, 2 * w + 1); k = np.exp(-hop / (rel * SR)); out = np.empty_like(g); v = 1.0
    for i in range(m): v = g[i] if g[i] < v else g[i] + (v - g[i]) * k; out[i] = v
    sm = np.convolve(np.pad(out, w, mode='edge'), np.ones(w) / w, 'same')[w:w + m]; sm = np.minimum(sm, g)
    return y * np.interp(np.arange(n), np.arange(m) * hop + hop / 2, sm)


def mp3(y, path):
    tmp = path + '.tmp.wav'; sf.write(tmp, signal.resample_poly(y, 320, 441).astype(np.float32), OUT_SR, subtype='FLOAT')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-ac', '1', '-ar', str(OUT_SR), '-c:a', 'libmp3lame', '-q:a', VBR, '-write_xing', '1', path], check=True); os.remove(tmp)


def mixes(G, W, gains, rest, only=None):
    """every phrase in every variant combination (a resting stem counts as a variant: the others then rise by the group's lift, as score.ts
    does), each a mix at these gains (the phrase's bars only); never all stems resting. only=False: just the combinations without a rest; a stem's
    name: just those where it rests"""
    out = []; lift = G.get('lift', {})
    for sec, S in G['sections'].items():
        names = list(S['stems']); opts = [[f[:-4] for f in S['stems'][k]] + ([None] if k in rest else []) for k in names]; n = int(S['len'] * SR)
        for combo in itertools.product(*opts):
            resting = [k for k, f in zip(names, combo) if f is None]
            if len(resting) == len(names) or (only is False and resting) or (isinstance(only, str) and only not in resting): continue
            up = 10 ** (max([lift.get(k, 0.0) for k in resting] + [0.0]) / 20); y = np.zeros(max(len(W[f]) for f in combo if f))
            for k, f in zip(names, combo):
                if f and gains.get(k, 0): y[:len(W[f])] += W[f] * gains[k] * up
            out.append(y[:n])
    return out


def main(src, out):
    os.makedirs(out, exist_ok=True); LAY = json.load(open(f'{src}/layout.json')); stingers = LAY.pop('_stingers')
    W = {f[:-4]: sf.read(f'{src}/{f}', dtype='float64')[0] for f in os.listdir(src) if f.endswith('.wav')}
    for f in list(os.listdir(out)):
        if f.endswith('.mp3'): os.remove(f'{out}/{f}')
    for g, G in LAY.items():  # 1. level each stem towards its own median, then hold its peaks
        stems = {}
        for S in G['sections'].values():
            for k, fs in S['stems'].items(): stems.setdefault(k, []).extend(f[:-4] for f in fs)
        for k, fs in stems.items():
            _, e = env_db(np.concatenate([W[f] for f in fs])); tgt = float(np.median(e[e > e.max() - 30]))
            for f in fs: W[f] = level(W[f], tgt)
            lu = lufs(np.concatenate([W[f] for f in fs]))
            for f in fs: W[f] = limit(W[f], lu + CREST[k]) * 10 ** (BAL.get((g, k), 0.0) / 20)
    for k in stingers: W[k] = limit(W[k], lufs(W[k]) + 14.0)
    meas = {}
    for g, G in LAY.items():  # the rests' lift, measured at unity
        if not G['rest']: continue
        u = {k: 1.0 for S in G['sections'].values() for k in S['stems']}; G['lift'] = {}
        a = lufs(np.concatenate(mixes(G, W, u, G['rest'], only=False))); b = {k: lufs(np.concatenate(mixes(G, W, u, G['rest'], only=k))) for k in G['rest']}
        G['lift'] = {k: round(float(np.clip(a - b[k] - LIFT_ROOM, 0, LIFT_MAX)), 2) for k in G['rest']}; meas[g + '_rest'] = {'full': round(a, 2), 'resting': {k: round(v, 2) for k, v in b.items()}, 'lift': G['lift']}
    for g, G in LAY.items():  # 2. one scale per group: its loudest layering of any phrase peaks at PEAK
        full = mixes(G, W, {k: 1.0 for S in G['sections'].values() for k in S['stems']}, G['rest']); s = 10 ** ((PEAK - max(tp(y) for y in full)) / 20)
        for S in G['sections'].values():
            for fs in S['stems'].values():
                for f in fs: W[f[:-4]] *= s
    for k in stingers: W[k] *= 10 ** ((PEAK - tp(W[k])) / 20)
    trim = {}
    for mood in ('calm', 'mystery', 'kitchen', 'evening', 'tension'):  # 3. trims over every phrase and variant
        g, L = LAYERS(mood); M = mixes(LAY[g], W, L, LAY[g]['rest']); lu = lufs(np.concatenate(M)); t = min(TARGET[mood] - lu, PEAK - max(tp(y) for y in M))
        trim[mood] = round(t, 2); meas[mood] = {'phone_lufs_at_unity': round(lu, 2), 'trim': trim[mood]}
    curve = []
    for d in DANGER:
        g, L = LAYERS('battle', d); M = mixes(LAY['war'], W, L, []); lu = lufs(np.concatenate(M)); curve.append(round(min(BATTLE(d) - lu, PEAK - max(tp(y) for y in M)), 2))
    trim['battle'] = curve[-1]; meas['battle_curve'] = curve
    for k in stingers: trim[k] = round(min(TARGET[k] - lufs(W[k]), PEAK - tp(W[k])), 2)
    M = {'v': 2, 'rate': OUT_SR, 'groups': {}, 'stingers': {}, 'trim': trim, 'curve': {'battle': curve}, 'danger': DANGER, 'target_phone_lufs': {**TARGET, 'battle': BATTLE_PTS}}
    for g, G in LAY.items():  # 4. files and manifest
        M['groups'][g] = G; G['files'] = sorted({f for S in G['sections'].values() for fs in S['stems'].values() for f in fs})
        for f in G['files']: mp3(W[f[:-4]], f'{out}/{f}')
    for k in stingers: mp3(W[k], f'{out}/{k}.mp3'); M['stingers'][k] = {'file': f'{k}.mp3', 'len': round(len(W[k]) / SR, 4)}
    M['groups']['war']['files'] += [s['file'] for s in M['stingers'].values()]  # the stingers and the hit come with the war
    json.dump(M, open(f'{out}/score.json', 'w'), indent=1)
    sizes = {f: os.path.getsize(f'{out}/{f}') for f in sorted(os.listdir(out)) if f.endswith('.mp3')}
    per = {g: sum(sizes[f] for f in G['files']) for g, G in M['groups'].items()}
    print(json.dumps({'trim': trim, 'measured': meas, 'group_bytes': per, 'files': len(sizes), 'total_mib': round(sum(sizes.values()) / 2 ** 20, 3)}, indent=1))
    used = json.load(open(f'{src}/samples_used.json'))
    C = {'about': 'Turnwater score: original music composed for the game (tools/audio/score_compose.py) and played only by recorded acoustic instruments from VSCO 2 Community Edition. Licence of the samples: CC0 1.0 (LICENSE in the repository). The music itself is dedicated to the public domain (CC0) by its authors, so nothing here needs attribution; Versilian Studios ask for credit, given here.',
         'sources': [{'name': 'VSCO 2: Community Edition (Versilian Chamber Orchestra 2 CE) 1.1.0', 'author': 'Versilian Studios (Sam Gossner), Simon Dalzell (Ivy Audio); sample cutting Elan Hickler (Soundemote)',
                      'licence': 'CC0 1.0 Universal', 'licence_url': 'https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/LICENSE', 'url': 'https://github.com/sgossner/VSCO-2-CE',
                      'download': 'https://codeload.github.com/sgossner/VSCO-2-CE/zip/refs/heads/master', 'homepage': 'http://vis.versilstudios.net/vsco-community.html', 'samples_used': len(used), 'sample_list': used}],
         'files': {f: {'made_from': 'VSCO 2 CE samples (see sample_list), composed and rendered by tools/audio/score_compose.py, built by tools/audio/score_build.py', 'licence': 'CC0 1.0'} for f in sizes}}
    json.dump(C, open(f'{out}/credits.json', 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
