"""Gate for Turnwater's score (engine v2: phrases, stems, variants). First: node tools/audio/score_render.mjs DIR (the real Score class in headless
Chromium, OfflineAudioContext at 32 kHz).   /tmp/sndqa/venv/bin/python3 tools/audio/gate_score.py DIR [--json OUT] [--listen LISTEN_DIR]
The phone is the brief's: Butterworth high-pass 350 Hz 24 dB/oct, low-pass 9 kHz 24 dB/oct, +6 dB over 2-4 kHz. Effects pages sit at about
-16 LUFS on it (review1), so "under the effects" below is counted from -16. Short-term loudness = BS.1770 K-weighted mean square over 3 s.
  L1  loudness per mood (integrated, phone, after the fade-in): calm, mystery, kitchen, evening, tension in [-26.5, -22]; win and loss stingers
      (over their own length) in [-26, -19]; and on short-term: no hub or war mood swings more than SWING dB (p10-p90), and none falls under
      -32 (16 under the effects) for more than 3% of its time
  L3  battle follows the danger: integrated phone loudness rises at every step of 0, 0.2, 0.35, 0.5, 0.55, 0.7, 0.9, 1; it rises >= 6 LU from 0.2
      to 0.9; danger 1 is in [-22, -20]; at danger >= 0.5 the battle sits 6-8 LU under the effects (integrated in [-24, -21] for 0.55 and 0.7,
      at 0.9 up to -20) and its short-term never falls more than 12 under them (min >= -28) once it has begun; and the loop's own arc no longer
      leads: at 0.55 the p10-p90 short-term swing is <= 6 dB
  L2  true peak (4x) of every render, full band: <= -1 dBTP
  S1  phrases join exactly: in every render's log each phrase of a group starts exactly where the one before it ends (+-1 sample), and in the
      music no joint clicks (the > 5 kHz one-sample step within +-10 ms of the bar line is no more than 3x the 95th percentile of that statistic
      at random times of the same render, the music's own transients)
  S2  files: every phrase file ends silent (last 10 ms <= -60 dBFS) and starts from silence (its first two samples <= -40 dBFS: no note begins before
      the bar line, and a note on it rises from zero)
  R1  nothing repeats sooner than 3 min: (a) the engine (its log) never plays the same phrase with the same audible variants twice within 180 s;
      (b) in each 6-minute mood render, the log-mel self-similarity (phone, 0.1 s frames, 6 s windows, mean over start times) at every lag from 4
      s to 180 s stays < REPEAT_MAX. The kitchen (a 48 s scene played once, under the opening) keeps the 45 s rule
  T1  mood changes reach their level within 2 s (probe render: every phrase file a 1 over its bars, so the output is the score's own gain)
  T2  no gap in a crossfade (the 3 s after a page change never fall 6 dB under the quieter of both musics' own quietest moments); the probe
      never dips under the lower of its two ends
  T3  no click made by the score: the probe never steps more than 0.002 per sample (stingers' edges and +-2 samples of each logged bar line excepted:
      the probe's own block edges; S1 checks the joints in the music)
  T4  entering a fight lifts the music: the street (3-9 s after the page) is >= 2 LU over the kitchen before it (short-term means)
  D1  ducking: probe at -10 +- 0.5 dB within 120 ms, held, back within 1 dB 1 s after; in the music 10 +- 2 dB under the plain calm render
  Q1  stingers and group changes land on the beat of what was playing (+-1 ms)
  P1  no sample is pitch-shifted more than 3 semitones (shifts.json of the composer)
  M1  decoded memory (every buffer the score holds) stays <= 25 MB in every render
  F1  size: everything in public/audio/score <= SIZE_MAX; the first load (the score.js-loaded manifest + the calm group's first phrase) <= 600 kB
  C1  credits.json names every file, and every source has url, author and a CC0 / public-domain licence
--listen writes LISTEN_DIR/<name>.mp3 (full range, 128k) and <name>_phone.wav (the phone model, as measured)."""
import json, os, subprocess, sys
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(HERE)); AUD = R + '/game/public/audio/score'
sys.path.insert(0, HERE)
from score_build import LAYERS  # noqa: E402  the same table as src/audio/score.ts
REPEAT_MAX, SWING, SIZE_MAX = 0.9, 8.0, 4.0 * 2 ** 20
SHIFTS = os.environ.get('SCORE_SHIFTS', '/tmp/score_wav3/shifts.json')
HUB = ['calm', 'mystery', 'evening', 'tension', 'battle20', 'battle55', 'battle90']
BATTLE = [0, 20, 35, 50, 55, 70, 90, 100]


def phone(x, sr):
    y = signal.sosfilt(np.vstack([signal.butter(4, 350, 'highpass', fs=sr, output='sos'), signal.butter(4, 9000, 'lowpass', fs=sr, output='sos')]), x)
    return y + signal.sosfilt(signal.butter(2, [2000, 4000], 'bandpass', fs=sr, output='sos'), y) * (10 ** (6 / 20) - 1)


def tp(x): return float(20 * np.log10(np.max(np.abs(signal.resample_poly(x, 4, 1))) + 1e-12))
def lufs(x, sr): return float(pyln.Meter(sr).integrated_loudness(x))


def short_term(x, sr, win=3.0, hop=0.5):
    """BS.1770 short-term loudness (K-weighted, 3 s) every 0.5 s"""
    m = pyln.Meter(sr); y = x.copy()
    for f in m._filters.values(): y = f.apply_filter(y)
    n, h = int(win * sr), int(hop * sr); c = np.concatenate([[0], np.cumsum(y ** 2)]); i = np.arange(0, len(y) - n, h)
    return i / sr + win / 2, -0.691 + 10 * np.log10((c[i + n] - c[i]) / n + 1e-20)


def env(x, sr, win=0.4, hop=0.05):
    n, h = int(win * sr), int(hop * sr); c = np.concatenate([[0], np.cumsum(x.astype(np.float64) ** 2)]); i = np.arange(0, len(x) - n, h)
    return 10 * np.log10((c[i + n] - c[i]) / n + 1e-20)


def jump(x, sr, t, hp):
    i = int(t * sr); a, b = max(1, i - int(.01 * sr)), min(len(x) - 1, i + int(.01 * sr)); A, B = max(0, i - int(.2 * sr)), min(len(x), i + int(.2 * sr))
    d = np.abs(np.diff(hp[a - 1:b + 1])).max(); r = np.sqrt(np.mean(hp[A:B] ** 2)) + 1e-9; return float(d / r)


def melspec(x, sr, hop=0.1):
    f, t, S = signal.stft(x, sr, nperseg=2048, noverlap=2048 - int(hop * sr)); P = np.abs(S) ** 2
    edges = np.geomspace(300, 9000, 41); M = np.stack([P[(f >= edges[k]) & (f < edges[k + 1])].sum(0) for k in range(40)]); return np.log10(M + 1e-10).T


def repeat_score(x, sr, lo, hi, hop=0.1, win=6.0, step=2.0):
    """mean over start times (every 2 s) of the cosine similarity of 6 s log-mel windows at each lag in [lo, hi]: the worst lag"""
    F = melspec(x, sr, hop); F = F - F.mean(0); n = len(F); w = int(win / hop); G = F @ F.T; q = np.einsum('ij,ij->i', F, F)
    cq = np.concatenate([[0], np.cumsum(q)]); best = (-1.0, 0.0); S = np.arange(0, n, int(step / hop))
    for lag in range(int(lo / hop), int(hi / hop) + 1):
        s = S[S + lag + w <= n]
        if not len(s): break
        d = np.concatenate([[0], np.cumsum(np.diagonal(G, lag))]); num = d[s + w] - d[s]; den = np.sqrt((cq[s + w] - cq[s]) * (cq[s + lag + w] - cq[s + lag])) + 1e-12
        v = float(np.mean(num / den))
        if v > best[0]: best = (v, lag * hop)
    return best


def trim(M, mood, d):
    if mood == 'battle': c = M['curve']['battle']; x = d * (len(c) - 1); i = min(len(c) - 2, int(x)); return c[i] + (c[i + 1] - c[i]) * (x - i)
    return M['trim'][mood]


def expected(mood, d, M):
    if mood == 'loss': return 0.0
    _, L = LAYERS(mood, d); return sum(L.values()) * 10 ** ((trim(M, mood, d) - (3 if mood == 'win' else 0)) / 20)


PAGE = {'home': ('calm', 0), 'open': ('kitchen', 0), 'evening': ('evening', 0), 'street': ('battle', .6), 'wall': ('battle', .6), 'tove': ('mystery', 0)}


def decode(path, sr):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(np.float64)


def main(d, out_json=None, listen=None):
    info = json.load(open(f'{d}/render.json')); M = info['manifest']; sr = info['sr']; res = {'rules': {}}; rng = np.random.default_rng(3); RN = info['renders']
    W = {k: sf.read(f'{d}/{k}.wav', dtype='float64')[0] for k in RN}; PH = {k: phone(x, sr) for k, x in W.items() if not RN[k]['probe']}
    def rule(name, ok, **kw): res['rules'][name] = {'pass': bool(ok), **kw}

    # L1 / L3 / L2
    lv, sw, low = {}, {}, {}
    for m in ['calm', 'mystery', 'kitchen', 'evening', 'tension'] + [f'battle{b}' for b in BATTLE]:
        x = PH['mood_' + m][int(3 * sr):]; lv[m] = round(lufs(x, sr), 2); t, st = short_term(x, sr); st = st[t > 2]
        sw[m] = round(float(np.percentile(st, 90) - np.percentile(st, 10)), 1); low[m] = {'min': round(float(st.min()), 1), 'under_-32_pct': round(float(np.mean(st < -32) * 100), 1)}
    for m in ('win', 'loss'):
        e = next(e for e in RN['mood_' + m]['events'] if e['what'] == 'sting' and e['sec'] == m); lv[m] = round(lufs(PH['mood_' + m][int(e['t'] * sr):int((e['t'] + e['len']) * sr)], sr), 2)
    ok = all(-26.5 <= lv[m] <= -22 for m in ('calm', 'mystery', 'kitchen', 'evening', 'tension')) and all(-26 <= lv[m] <= -19 for m in ('win', 'loss')) \
        and all(sw[m] <= SWING and low[m]['under_-32_pct'] <= 3 for m in HUB)
    rule('L1 loudness per mood (phone LUFS; short-term swing and floor)', ok, lufs={m: lv[m] for m in ('calm', 'mystery', 'kitchen', 'evening', 'tension', 'win', 'loss')}, swing_p10_p90=sw, short_term_floor=low)
    bl = [lv[f'battle{b}'] for b in BATTLE]; rise = round(lv['battle90'] - lv['battle20'], 2)
    ok = all(b > a for a, b in zip(bl, bl[1:])) and rise >= 6 and -22 <= lv['battle100'] <= -20 and all(-24 <= lv[f'battle{b}'] <= -21 for b in (55, 70)) and -24 <= lv['battle90'] <= -20 \
        and all(low[f'battle{b}']['min'] >= -28 for b in (50, 55, 70, 90, 100)) and sw['battle55'] <= 6
    rule('L3 battle follows the danger', ok, lufs_by_danger=dict(zip([b / 100 for b in BATTLE], bl)), rise_0_2_to_0_9=rise, short_term_min={b / 100: low[f'battle{b}']['min'] for b in BATTLE}, swing_0_55=sw['battle55'])
    tps = {k: round(tp(x), 2) for k, x in W.items() if not RN[k]['probe']}; rule('L2 true peak <= -1 dBTP', max(tps.values()) <= -1.0, worst=max(tps.items(), key=lambda kv: kv[1]))

    # S1 / S2
    gap, clicks = [], []
    for k, r in RN.items():
        last = {}
        for e in r['events']:
            if e['what'] == 'start': last[e['group']] = None
            if e['what'] != 'phrase': continue
            p = last.get(e['group'])
            if p is not None: gap.append(abs(e['t'] - p) * sr)
            last[e['group']] = e['t'] + e['len']
        if not r['probe'] and k.startswith('mood_') and RN[k]['dur'] >= 90:
            x = W[k]; hp = signal.sosfilt(signal.butter(4, 5000, 'highpass', fs=sr, output='sos'), x); ts = rng.uniform(2, len(x) / sr - 0.5, 300)
            ref = float(np.percentile([jump(x, sr, t, hp) for t in ts], 95))
            js = [jump(x, sr, e['t'], hp) for e in r['events'] if e['what'] == 'phrase' and 1 < e['t'] < len(x) / sr - 0.5]
            if js: clicks.append({'render': k, 'worst_joint': round(max(js) / ref, 2), 'joints': len(js)})
    rule('S1 phrases join exactly, no click at joints', max(gap) <= 1.0 and all(c['worst_joint'] <= 3 for c in clicks), worst_gap_samples=round(max(gap), 3), joints=len(gap), worst_click_over_music=max(clicks, key=lambda c: c['worst_joint']))
    ends, starts = {}, {}
    for f in sorted(os.listdir(AUD)):
        if not f.endswith('.mp3'): continue
        x = decode(f'{AUD}/{f}', sr); ends[f] = round(float(20 * np.log10(np.abs(x[-int(.01 * sr):]).max() + 1e-12)), 1); starts[f] = round(float(20 * np.log10(np.abs(x[:2]).max() + 1e-12)), 1)
    phr = [f for f in ends if not any(f.startswith(s) for s in ('sting_', 'hit'))]
    rule('S2 files end silent and start clean', all(ends[f] <= -60 for f in ends) and all(starts[f] <= -40 for f in phr), worst_end=max(ends.items(), key=lambda kv: kv[1]), worst_start=max(((f, starts[f]) for f in phr), key=lambda kv: kv[1]))

    # R1
    ra, rb = {}, {}
    for m in HUB + ['kitchen']:
        k = 'mood_' + m; seen, worst = {}, 1e9; G = None
        for e in RN[k]['events']:
            if e['what'] != 'phrase': continue
            G = M['groups'][e['group']]; key = (e['sec'], tuple(sorted(e['picks'].items())))
            if key in seen: worst = min(worst, e['t'] - seen[key])
            seen[key] = e['t']
        ra[m] = round(worst, 1) if worst < 1e9 else None
        hi = 45.0 if m == 'kitchen' else 180.0; x = PH[k][int(3 * sr):]; hi = min(hi, len(x) / sr - 10)
        v, lag = repeat_score(x, sr, 4.0, hi); rb[m] = {'max_similarity': round(v, 3), 'at_lag_s': round(lag, 1)}
    ok = all((v is None or v >= (45 if m == 'kitchen' else 180)) for m, v in ra.items()) and all(v['max_similarity'] < REPEAT_MAX for v in rb.values())
    rule(f'R1 no repeat sooner than 3 min (similarity < {REPEAT_MAX})', ok, engine_soonest_same_phrase_s=ra, spectral=rb)

    # T1 / T2 / T3 / T4 (journey)
    P = W['journey_probe']; J = PH['journey']; calls = RN['journey']['calls']; mood, dg = 'calm', 0.0; t1 = []; ducks = [c for c in calls if c[1] == 'duck']
    for c in calls:
        t, m = c[0], c[1]
        if m == 'duck': continue
        if m == 'page': mood2, d2 = PAGE[c[2]]; d2 = dg if (mood2 == 'battle' and mood == 'battle') else d2
        else: mood2, d2 = c[2], (c[3] if len(c) > 3 else dg)
        mood, dg = mood2, d2
        if mood == 'win': continue
        nxt = [k[0] for k in calls if k[0] > t and k[1] != 'duck']; tc = min(t + 2.0, (nxt[0] if nxt else 1e9) - 0.02)
        if tc < t + 0.5 or any(dk[0] - 0.1 <= tc <= dk[0] + dk[3] / 1000 + 1.0 for dk in ducks): continue
        want = expected(mood, dg, M) + sum(10 ** (M['trim'].get(e['sec'], 0) / 20) for e in RN['journey_probe']['events'] if e['what'] == 'sting' and e['t'] <= tc - 0.01 <= e['t'] + e['len']); got = float(np.mean(np.abs(P[int(tc * sr) - 64:int(tc * sr)])))
        err = (0.0 if got < 1e-3 else 99.0) if want == 0 else abs(20 * np.log10(got / want + 1e-12))
        t1.append({'t': t, 'call': c[1:], 'checked_at': round(tc, 2), 'want': round(want, 4), 'got': round(got, 4), 'err_db': round(err, 2)})
    rule('T1 mood changes reach their level within 2 s', all(e['err_db'] <= 1.0 for e in t1), worst=max(t1, key=lambda e: e['err_db']), checked=len(t1))
    E = env(J, sr); hop = 0.05; t2 = []
    for c in calls:
        t = c[0]
        if t >= 3 and (c[1] == 'page' or (c[1] == 'set' and c[2] == 'win')):
            before = float(E[int((t - 3) / hop):int(t / hop)].min()); after = float(E[int((t + 3) / hop):int((t + 6) / hop)].min()); lo = float(E[int(t / hop):int((t + 3) / hop)].min())
            pb, pa = float(np.mean(P[int((t - .2) * sr):int(t * sr)])), float(np.mean(P[int((t + 4.5) * sr):int((t + 4.7) * sr)])); pmin = float(P[int(t * sr):int((t + 4.5) * sr)].min())
            t2.append({'t': t, 'call': c[1:], 'before': round(before, 1), 'after': round(after, 1), 'lowest': round(lo, 1), 'ok': lo >= min(before, after) - 6 and (c[1:] == ['set', 'win'] or pmin >= min(pb, pa) * 0.98)})
    rule('T2 no gap in crossfades', all(e['ok'] for e in t2), changes=t2)
    st = np.abs(np.diff(P)); skip = np.zeros(len(st), bool)
    for e in RN['journey_probe']['events']:
        if e['what'] == 'sting':
            for x in (e['t'], e['t'] + e['len']): a = int(x * sr); skip[max(0, a - 2):a + int(0.05 * sr)] = True
    for e in RN['journey_probe']['events']:
        if e['what'] == 'phrase': a = int(round(e['t'] * sr)); skip[max(0, a - 2):a + 2] = True  # one sample either side of a bar line: S1 checks the joints
    st[skip] = 0; k = int(st.argmax()); rule('T3 no click made by the score', st[k] <= 0.002, worst_step={'t': round(k / sr, 3), 'max': round(float(st[k]), 5)})
    tS = next(c[0] for c in calls if c[1:] == ['page', 'street']); tt, sj = short_term(J, sr, hop=0.25)
    kit = float(np.mean(sj[(tt > tS - 8) & (tt < tS - 1)])); street = float(np.mean(sj[(tt > tS + 3) & (tt < tS + 9)]))
    rule('T4 entering a fight lifts the music', street - kit >= 2, kitchen=round(kit, 1), street=round(street, 1), lift=round(street - kit, 1))

    # D1
    DP, DA, C = W['duck_probe'], PH['duck'], PH['mood_calm']; lvl = lambda a, b: float(20 * np.log10(np.mean(np.abs(DP[int(a * sr):int(b * sr)])) + 1e-12)); base = lvl(9.5, 9.9)
    at, held, back = lvl(10.12, 10.14) - base, lvl(10.7, 10.79) - base, lvl(11.75, 11.8) - base
    rms = lambda x, a, b: 20 * np.log10(np.sqrt(np.mean(x[int(a * sr):int(b * sr)] ** 2)) + 1e-12); music = float(rms(DA, 10.15, 10.75) - rms(C, 10.15, 10.75))
    rule('D1 ducking', abs(at + 10) <= .5 and abs(held + 10) <= .5 and abs(back) <= 1 and abs(music + 10) <= 2, at_120ms=round(at, 2), at_790ms=round(held, 2), after_1s=round(back, 2), music_db=round(music, 2))

    # Q1
    q = []
    for k, r in RN.items():
        cur = None
        for e in r['events']:
            if e['what'] == 'phrase': cur = e if (cur is None or e['group'] == cur['group'] or e['t'] >= cur['t'] + cur['len'] - 1e-6 or True) else cur
            if e['what'] in ('sting', 'start') and cur is not None and e['t'] < cur['t'] + cur['len'] + 1e-6 and e['t'] > 0.1 and e.get('sec') != 'hit':
                b = 60 / M['groups'][cur['group']]['bpm']; x = (e['t'] - cur['t']) / b; q.append({'render': k, 'what': e['what'], 't': round(e['t'], 3), 'off_ms': round(abs(x - round(x)) * b * 1000, 2)})
            if e['what'] == 'start': cur = None if e['group'] != (cur or {}).get('group') else cur
    rule('Q1 stingers and group changes on the beat', all(v['off_ms'] <= 1 for v in q) and q, checked=len(q), worst=max(q, key=lambda v: v['off_ms']) if q else None)

    # P1 / M1
    sh = json.load(open(SHIFTS)); top = max(sh.items(), key=lambda kv: abs(kv[1])); rule('P1 pitch shift <= 3 semitones', abs(top[1]) <= 3.0 + 1e-6, largest=top, samples=len(sh))
    mem = {k: round(r['mem_bytes'] / 1e6, 1) for k, r in RN.items()}; rule('M1 decoded memory <= 25 MB', max(mem.values()) <= 25, worst_mb=max(mem.items(), key=lambda kv: kv[1]))

    # F1 / C1
    sizes = {f: os.path.getsize(f'{AUD}/{f}') for f in sorted(os.listdir(AUD))}; tot = sum(sizes.values()); H = M['groups']['home']; first = H['sections'][H['first']]
    fl = os.path.getsize(f'{AUD}/score.json') + sum(sizes[f] for fs in first['stems'].values() for f in fs)
    rule('F1 sizes', tot <= SIZE_MAX and fl <= 600_000, total_mib=round(tot / 2 ** 20, 3), limit_mib=SIZE_MAX / 2 ** 20, first_load_bytes=fl, groups={g: sum(sizes[f] for f in G['files']) for g, G in M['groups'].items()})
    cr = json.load(open(f'{AUD}/credits.json')); miss = [f for f in sizes if f.endswith('.mp3') and f not in cr.get('files', {})]
    src_ok = cr.get('sources') and all(s.get('url') and s.get('author') and ('CC0' in s.get('licence', '') or 'public domain' in s.get('licence', '').lower()) for s in cr['sources'])
    rule('C1 credits complete', not miss and bool(src_ok), missing=miss, sources=[{k: s[k] for k in ('name', 'author', 'licence', 'url')} for s in cr['sources']])

    res['pass'] = all(r['pass'] for r in res['rules'].values())
    if out_json: json.dump(res, open(out_json, 'w'), indent=1)
    if listen:
        os.makedirs(listen, exist_ok=True)
        for k, x in W.items():
            if RN[k]['probe'] or k == 'duck': continue
            sf.write(f'{listen}/{k}_phone.wav', PH[k], sr, subtype='PCM_16')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{d}/{k}.wav', '-c:a', 'libmp3lame', '-b:a', '128k', f'{listen}/{k}.mp3'], check=True)
    return res


def show(R):
    for k, v in R['rules'].items():
        print(('PASS ' if v['pass'] else 'FAIL ') + k + '  ' + json.dumps({a: b for a, b in v.items() if a not in ('pass', 'changes', 'sources')})[:900])
    print('GATE', 'PASS' if R['pass'] else 'FAIL')


if __name__ == '__main__':
    a = sys.argv[1:]; js = a[a.index('--json') + 1] if '--json' in a else None; li = a[a.index('--listen') + 1] if '--listen' in a else None
    R = main(a[0], js, li); show(R); sys.exit(0 if R['pass'] else 1)
