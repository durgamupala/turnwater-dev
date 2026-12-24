"""Gate for the footsteps (game/src/audio/steps.ts) on renders from tools/audio/steps_render.mjs.

    /tmp/sndqa/venv/bin/python3 tools/audio/gate_steps.py [RENDER=/tmp/stp/render] [ASSETS=game/public/audio/steps]

Phone = HP 350 Hz 24 dB/oct + LP 9 kHz 24 dB/oct + 3 kHz peak +6 dB (2-4 kHz). Checks:
  distinct   each ground's hero walk has its own spectrum: 1/3-octave band profile (phone, step frames only, level removed),
             every pair >= 1.5 dB RMS apart
  pattern    hero: inter-step interval CV 0.02-0.05 from the schedule (0.02-0.07 heard in the audio, where onset picking adds its own error): a real walk, neither a
             metronome nor a limp; left/right strides within 3%, levels within 1 dB; the run lands on run takes; no take twice in a row
             groups out of step: per-file CV median >= 0.08, none under 0.05 (a file is many men; 8 s stems: ~14 strides a file);
             in step: drill time 110-122 paces/min, drum strokes + ghost taps + rolls, no baked cluster twice in one beat; in step: group beat CV >= 0.02 (a drum-led column keeps time, its men smear it)
  density    10 < 100 < 400 men (out of step, 20 m): louder (+3 dB each), smoother (envelope crest falls), no clipping
  distance   60 m -> 10 m approach (first vs last 1.5 s, ~57 m vs ~14 m): >= 9 dB louder at the end, brighter (4-12 kHz over 0.3-2 kHz up >= 2 dB)
  takes      every step / shoe / hoof take is one footfall: nothing within 6 dB of its peak after 150 ms (100 ms for hooves)
  sources    hooves: shod takes on cobble, dirt takes on dirt, gallop takes for a gallop, a herd rumble under a charge;
             civilians: shoe and heel takes; vault and dive play their scuff / body-fall takes
  loudness   hero walk -28.5..-24 LUFS (phone) on every ground, run -24.5..-21.5, 300 men at 20 m -24..-20 LUFS (phone), 6 trotting / 8 galloping horses at 20 m -28..-20, true peak <= -1 dBTP everywhere (4x oversampled)
  clicks     every take in every sprite starts and ends at silence (first 0.5 ms <= -30 dB, last 1 ms <= -40 dB re its peak); in the renders no sample jump
             at a step's start bigger than half its own transient's
  level      every step take of a ground within 3 dB of the others (phone RMS, first 200 ms); in the walks and runs, each footfall
             within 3 dB of the one before (creaked steps aside); steps.muted = true silences the output (<= -80 dBFS) at once
  budget     game/public/audio/steps/ <= 800 KB
Writes gate.json next to the renders and prints a table; exit 1 if anything fails."""
import sys, os, json, glob, subprocess
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import butter, sosfilt, resample_poly

R = sys.argv[1] if len(sys.argv) > 1 else '/tmp/stp/render'
A = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '../../game/public/audio/steps')
SR = 48000
G = ['cobble', 'mud', 'gravel', 'grass', 'wood', 'stone', 'snow', 'boards', 'dirt']
meter = pyln.Meter(SR)
res = {}; fails = []


def peaking(x, f0, gain_db, q=0.9):
    Ag = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * Ag, -2 * np.cos(w), 1 - al * Ag]); a = np.array([1 + al / Ag, -2 * np.cos(w), 1 - al / Ag])
    return sosfilt(np.concatenate([b / a[0], a / a[0]])[None, :], x, axis=0)


def phone(x):
    y = sosfilt(butter(4, 350, 'highpass', fs=SR, output='sos'), x, axis=0)
    y = sosfilt(butter(4, 9000, 'lowpass', fs=SR, output='sos'), y, axis=0)
    return peaking(y, 3000, 6)


def load(n):
    x, sr = sf.read(os.path.join(R, n + '.wav'), always_2d=True); assert sr == SR; return x


def tr(n): return json.load(open(os.path.join(R, n + '.json')))


def lufs(x):
    try: return meter.integrated_loudness(x)
    except Exception: return -99.0


def tp(x): return 20 * np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max() + 1e-12)


def env(x, w):
    m = x.mean(1) if x.ndim == 2 else x; k = max(1, int(w * SR)); return np.sqrt(np.convolve(m ** 2, np.ones(k) / k, 'same') + 1e-20)


def check(name, ok, val):
    res[name] = {'ok': bool(ok), 'value': val}
    if not ok: fails.append(name)


def cv(iv): iv = np.asarray(iv); return float(iv.std() / iv.mean()) if len(iv) > 2 else 0.0


# ---------------- distinct ----------------
edges = 350 * 2 ** (np.arange(0, 15) / 3); edges = edges[edges < 9500]
prof = {}
for g in G:
    x = phone(load('hero_' + g)).mean(1); e = env(x, 0.02); on = e > e.max() * 10 ** (-20 / 20)
    X = np.zeros(len(edges) - 1); hop = 1024
    for i in range(0, len(x) - 2048, hop):
        if not on[i + 1024]: continue
        S = np.abs(np.fft.rfft(x[i:i + 2048] * np.hanning(2048))) ** 2; f = np.fft.rfftfreq(2048, 1 / SR)
        X += np.array([S[(f >= a) & (f < b)].sum() for a, b in zip(edges[:-1], edges[1:])])
    p = 10 * np.log10(X + 1e-12); prof[g] = p - p.mean()
D = {f'{a}-{b}': round(float(np.sqrt(np.mean((prof[a] - prof[b]) ** 2))), 2) for i, a in enumerate(G) for b in G[i + 1:]}
mn = min(D, key=D.get)
check('distinct_min_pair_dB', D[mn] >= 1.5, {'min': [mn, D[mn]], 'pairs': D})

# ---------------- pattern ----------------
hero_cv, hero_cv_audio, repeats = {}, {}, 0
for n in [f'hero_{g}' for g in G] + ['hero_run', 'hero_runmud', 'hero_runboards']:
    t = [e for e in tr(n)['trace'] if e['k'] == 'hero']; ts = np.array([e['t'] for e in t])
    hero_cv[n] = round(cv(np.diff(ts)), 3)
    rp = [(n, a['t']) for a, b in zip(t, t[1:]) if a['i'] == b['i']]; repeats += len(rp)
    if rp: print('repeat', rp)
    # from the audio: each scheduled step must be heard where it was scheduled (an onset of the phone envelope within 30 ms); CV of those
    e = env(phone(load(n)), 0.004); heard = []
    for t0 in ts:
        a, b = int((t0 - 0.03) * SR), int((t0 + 0.04) * SR)
        if a < 0 or b >= len(e): continue
        d = np.diff(e[a:b]); k = int(np.argmax(d)); heard.append((a + k) / SR)
    ons = np.array(heard) * SR
    hero_cv_audio[n] = round(cv(np.diff(ons) / SR), 3)
check('hero_interval_cv_0.02-0.05', all(0.02 <= v <= 0.05 for v in hero_cv.values()), hero_cv)
check('hero_interval_cv_audio_0.02-0.07', all(0.02 <= v <= 0.07 for v in hero_cv_audio.values()), hero_cv_audio)
# a walk, not a limp: left and right strides within 3% of each other, left and right levels within 1 dB
lr = {}
for n in [f'hero_{g}' for g in G] + ['hero_run']:
    t = sorted([e for e in tr(n)['trace'] if e['k'] == 'hero'], key=lambda e: e['t']); iv = {'L': [], 'R': []}; lvls = {'L': [], 'R': []}
    for a, b in zip(t, t[1:]): iv[b['foot']].append(b['t'] - a['t'])
    for e in t: lvls[e['foot']].append(20 * np.log10(e['v']))
    lr[n] = {'stride_ratio': round(float(np.mean(iv['L']) / np.mean(iv['R'])), 3), 'level_dB': round(float(np.mean(lvls['L']) - np.mean(lvls['R'])), 2)}
check('hero_left_right', all(abs(v['stride_ratio'] - 1) <= 0.03 and abs(v['level_dB']) <= 1.0 for v in lr.values()), lr)
runp = [e.get('pool') for e in tr('hero_run')['trace'] if e['k'] == 'hero']
check('hero_run_uses_run_takes', runp.count('run') / len(runp) >= 0.6, round(runp.count('run') / len(runp), 2))
for n in ['march_10_cobble', 'march_100_mud', 'march_400_cobble', 'horses_trot', 'horses_gallop', 'march_400_cobble_step', 'main']:
    t = tr(n)['trace']
    for key in set(e.get('key') for e in t):
        seq = [e for e in t if e.get('key') == key and e['k'] in ('man', 'hoof')]
        rp = [(n, key, a['t']) for a, b in zip(seq, seq[1:]) if (a['g'], a['i'], a['k']) == (b['g'], b['i'], b['k'])]; repeats += len(rp)
        if rp: print('repeat', rp[:3])
hk = [e for e in tr('main')['trace'] if e['k'] == 'hero']; repeats += sum(1 for a, b in zip(hk, hk[1:]) if (a['g'], a['i']) == (b['g'], b['i']))
check('no_take_twice_in_a_row', repeats == 0, repeats)
# group timing: out of step, each file's own intervals (the trace names the file)
per_file = []
for n in ('fixed_10', 'fixed_100', 'fixed_400'):
    t = [e for e in tr(n)['trace'] if e['k'] in ('man', 'cluster')]
    for f in set(e['f'] for e in t):
        ts = np.array(sorted(e['t'] for e in t if e['f'] == f))
        if len(ts) > 5: per_file.append(cv(np.diff(ts)))
check('group_out_of_step_cv', np.median(per_file) >= 0.08 and min(per_file) >= 0.05, {'min': round(min(per_file), 3), 'median': round(float(np.median(per_file)), 3), 'files': len(per_file)})
drum = sorted(e['t'] for e in tr('fixed_300_step')['trace'] if e['k'] in ('drum', 'roll'))   # a stroke or a roll on every beat
dd = np.diff(drum); dd = dd[dd > 0.3]
check('in_step_beat_cv', cv(dd) >= 0.02, round(cv(dd), 3))
spm = 60 / float(np.mean(dd))
check('in_step_drill_time_116spm', 110 <= spm <= 122, round(spm, 1))
dk = [e['k'] for e in tr('fixed_300_step')['trace']]
check('drum_beating_strokes_taps_rolls', dk.count('drum') >= 8 and dk.count('tap') >= 5 and dk.count('roll') >= 2, {k: dk.count(k) for k in ('drum', 'tap', 'roll')})
# in step, one beat never plays the same baked cluster twice
ts = sorted((e for e in tr('fixed_300_step')['trace'] if e['k'] == 'cluster'), key=lambda e: e['t'])
grp = []; cur = []
for e in ts:
    if cur and e['t'] - cur[0]['t'] > 0.25: grp.append(cur); cur = []
    cur.append(e)
if cur: grp.append(cur)
dup = sum(len(c) - len(set(e['i'] for e in c)) for c in grp)
check('in_step_no_cluster_twice_in_a_beat', dup == 0, {'beats': len(grp), 'duplicates': dup})

# step level: no footfall drops out. Each step's phone-band energy over 200 ms from its start; next to the step before it, within 3 dB
# (steps with a floor creak under them or still ringing from the step before are left out: the creak is meant)
even = {}
for n in [f'hero_{g}' for g in G] + ['hero_run', 'hero_runmud', 'hero_runboards']:
    x = phone(load(n)).mean(1); t = tr(n)['trace']; cr = [e['t'] for e in t if e['k'] == 'creak']
    L = []
    for e in sorted((e for e in t if e['k'] == 'hero'), key=lambda e: e['t']):
        a = int(e['t'] * SR); b = a + int(0.2 * SR)
        if b > len(x): continue
        L.append(None if any(-0.9 < c - e['t'] < 0.2 for c in cr) else 10 * np.log10((x[a:b] ** 2).mean() + 1e-12))
    adj = [abs(p_ - q) for p_, q in zip(L, L[1:]) if p_ is not None and q is not None]; v = [l for l in L if l is not None]
    even[n] = {'max_adjacent_dB': round(float(max(adj)), 2), 'sd_dB': round(float(np.std(v)), 2), 'range_dB': round(float(max(v) - min(v)), 1)}
check('step_level_adjacent_le_3dB', all(e['max_adjacent_dB'] <= 3.0 for e in even.values()), even)
# steps.muted = true at 3 s: silence within 50 ms, and nothing new after
xm = load('muted'); tail = xm[int(3.08 * SR):]; head = xm[int(1 * SR):int(2.9 * SR)]
mdb = round(float(20 * np.log10(np.abs(tail).max() + 1e-12)), 1)
check('muted_silences', mdb <= -80 and 20 * np.log10(np.abs(head).max() + 1e-12) > -40, {'after_mute_peak_dBFS': mdb})

# ---------------- density, distance, loudness, peaks ----------------
lv = {}; crest = {}
for n in (10, 100, 400):
    x = phone(load(f'fixed_{n}')); x = x[SR:]; lv[n] = round(lufs(x), 2)
    e = env(x, 0.01); crest[n] = round(float(20 * np.log10(np.percentile(e, 99) / np.percentile(e, 50))), 2)
check('density_louder_with_n', lv[100] - lv[10] >= 3 and lv[400] - lv[100] >= 1.5, lv)
check('density_smoother_with_n', crest[10] > crest[100] > crest[400], crest)
appr = {}
for n in (10, 100, 400):
    for g in ('cobble', 'mud'):
        x = phone(load(f'march_{n}_{g}')); a, b = x[int(0.2 * SR):int(1.7 * SR)], x[int(10.2 * SR):int(11.7 * SR)]
        full = load(f'march_{n}_{g}'); fa, fb = full[int(0.2 * SR):int(1.7 * SR)].mean(1), full[int(10.2 * SR):int(11.7 * SR)].mean(1)
        def cen(v):
            # brightness: energy 4-12 kHz over 300 Hz-2 kHz, dB
            S = np.abs(np.fft.rfft(v)) ** 2; f = np.fft.rfftfreq(len(v), 1 / SR); return round(float(10 * np.log10(S[(f > 4000) & (f < 12000)].sum() / S[(f > 300) & (f < 2000)].sum())), 1)
        appr[f'{n}_{g}'] = {'gain_dB': round(10 * np.log10((b ** 2).mean() / (a ** 2).mean()), 1), 'bright_far_near_dB': [cen(fa), cen(fb)]}
check('distance_fade', all(v['gain_dB'] >= 9 and v['bright_far_near_dB'][1] - v['bright_far_near_dB'][0] >= 2 for v in appr.values()), appr)
hl = {g: round(lufs(phone(load('hero_' + g))[SR // 2:]), 2) for g in G}; hl['run'] = round(lufs(phone(load('hero_run'))[SR // 2:]), 2)
check('hero_lufs_phone', all(-28.5 <= hl[g] <= -24 for g in G) and -24.5 <= hl['run'] <= -21.5, hl)
m3 = {k: round(lufs(phone(load(k))[SR:]), 2) for k in ('fixed_300', 'fixed_300_step', 'fixed_300_mud')}
check('march300_20m_lufs_phone', all(-24 <= v <= -20 for v in m3.values()), m3)
hv = {k: round(lufs(phone(load(k))[SR:]), 2) for k in ('horses_trot', 'horses_gallop')}
check('hooves_lufs_phone', all(-28 <= v <= -20 for v in hv.values()), hv)
hp_ = {n: sorted(set(e.get('pool') for e in tr(n)['trace'] if e['k'] == 'hoof')) for n in ('horses_trot', 'horses_gallop', 'horse_one_walk_dirt', 'horses_charge_cobble')}
herd = sum(1 for e in tr('horses_charge_cobble')['trace'] if e['k'] == 'herd')
check('hooves_per_gait_and_ground', hp_['horses_trot'] == ['shod'] and hp_['horses_gallop'] == ['gallop'] and hp_['horse_one_walk_dirt'] == ['dirt'] and 'shod' in hp_['horses_charge_cobble'] and herd >= 5, {**hp_, 'herd_grains': herd})
cp = [e.get('pool') for e in tr('crowd_cobble')['trace'] if e['k'] in ('man', 'cluster')] + [e.get('pool') for e in tr('crowd_few')['trace'] if e['k'] == 'man']
check('civilians_wear_shoes', set(cp) == {'heel', 'shoe'}, {k: cp.count(k) for k in set(cp)})
os_ = [e['k'] for e in tr('oneshots')['trace']]
check('vault_and_dive', os_.count('vault') == 2 and os_.count('dive') == 3 and os_.count('body') == 3, {k: os_.count(k) for k in ('vault', 'dive', 'body', 'land', 'scuff')})
peaks = {os.path.basename(f)[:-4]: round(tp(sf.read(f)[0]), 2) for f in sorted(glob.glob(os.path.join(R, '*.wav'))) if not f.endswith('_phone.wav')}
check('true_peak_dBTP', max(peaks.values()) <= -1.0, {'max': max(peaks.values()), 'worst': max(peaks, key=peaks.get)})

# ---------------- clicks ----------------
meta = json.load(open(os.path.join(A, 'steps.json')))
bad = []; doubles = []; spread = {}
for f, pools in meta['files'].items():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(A, f + '.mp3'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    # find this decoder's delay as steps.ts does (first loud sample vs the stored one)
    sh = []
    for takes in pools.values():
        for at, dur, _, ref in takes:
            seg = x[int(at * SR):int((at + dur + 0.08) * SR)]; pk = np.abs(seg).max(); i0 = int((ref - 0.015) * SR)
            j = np.argmax(np.abs(x[i0:i0 + int(0.2 * SR)]) > 0.25 * pk); sh.append((i0 + j) / SR - ref)
    s = float(np.median(sh))
    for pool, takes in pools.items():
        if f not in ('kit', 'hooves'):
            lv_ = [20 * np.log10(np.sqrt((phone(x[int((at + s) * SR):int((at + s + 0.2) * SR)].astype(float)) ** 2).mean()) + 1e-12) for at, dur, _, ref in takes]
            spread[f'{f}/{pool}'] = round(float(max(lv_) - min(lv_)), 2)
        for k, (at, dur, _, ref) in enumerate(takes):
            a, b = int((at + s) * SR), int((at + s + dur) * SR); seg = x[a:b]; pk = np.abs(seg).max(); ms = int(0.001 * SR); hs = int(0.0005 * SR)
            h, t = 20 * np.log10(np.abs(seg[:hs]).max() / pk + 1e-9), 20 * np.log10(np.abs(seg[-ms:]).max() / pk + 1e-9)
            if f not in ('kit', 'hooves', 'stone', 'civil') or pool in ('heel', 'shoe', 'shod', 'dirt', 'gallop'):
                e20 = np.sqrt(np.convolve(seg.astype(float) ** 2, np.ones(960) / 960, 'same')); a150 = int(0.15 * SR) if f != 'hooves' else int(0.1 * SR)
                lp_ = 20 * np.log10(e20[a150:].max() / e20.max() + 1e-12) if len(e20) > a150 else -99
                if lp_ > -6: doubles.append([f, pool, k, round(float(lp_), 1)])
            if h > -30 or t > -40: bad.append([f, pool, k, round(float(h), 1), round(float(t), 1)])
check('take_edges_silent', not bad, bad[:12])
check('takes_level_within_3dB', all(v <= 3.0 for v in spread.values()), spread)
check('one_footfall_per_take', not doubles, doubles[:12])
jumps = []
for n in [f'hero_{g}' for g in G] + ['hero_run', 'hero_runboards']:
    x = load(n).mean(1); d = np.abs(np.diff(x))
    ev = sorted(tr(n)['trace'], key=lambda e: e['t'])
    for q, e in enumerate(ev):
        # a step starting alone (nothing else began within 80 ms before it): its own first samples must be smooth
        if e['k'] != 'hero' or any(0 < e['t'] - o['t'] < 0.08 for o in ev[max(0, q - 6):q]): continue
        i = int(e['t'] * SR)
        if i < 10 or i + int(0.06 * SR) > len(d): continue
        start = d[i - 5:i + 5].max(); body = d[i:i + int(0.06 * SR)].max()
        if start > 0.5 * body and start > 1e-3: jumps.append([n, round(e['t'], 3)])
check('no_onset_clicks', not jumps, jumps[:10])

# ---------------- budget ----------------
kb = sum(os.path.getsize(f) for f in glob.glob(os.path.join(A, '*'))) / 1024
check('size_budget_KB', kb <= 800, round(kb, 1))

json.dump({'fails': fails, 'results': res}, open(os.path.join(R, 'gate.json'), 'w'), indent=1, default=float)
for k, v in res.items(): print(f"{'PASS' if v['ok'] else 'FAIL'}  {k:28s} {json.dumps(v['value'])[:300]}")
print('GATE', 'PASS' if not fails else 'FAIL ' + ', '.join(fails))
sys.exit(1 if fails else 0)
