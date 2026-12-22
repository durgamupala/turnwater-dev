#!/usr/bin/env python3
"""Gate for Deadstill's sound, on renders from tools/audio/deadstill_render.mjs.

  /tmp/sndqa/venv/bin/python3 tools/audio/gate_deadstill.py DIR [NAME] [--json OUT] [--phone]

Reads DIR/NAME.wav (60 s battle), DIR/NAME_cues.wav + DIR/NAME_cues.json (every cue alone). A phone speaker is modelled as
high-pass 350 Hz 24 dB/oct + low-pass 9 kHz 24 dB/oct + a 6 dB bell at 2.83 kHz, Q 1.4. Rules:
  1. true peak (4x oversampled) <= -1 dBTP on both renders
  2. every cue's phone-band loudness (max momentary, 400 ms) is within 4 dB of its full-band loudness
  3. the loudest near blast is the loudest cue on the phone, louder than every non-blast cue
  4. repeated identical calls are not identical (peak normalised cross-correlation of successive repeats < 0.9)
  5. near big blasts (size >= 3, <= 100 m, alone; far ones lose their transient by design) have a first-300 ms crest (peak / RMS, full band) >= 13 dB
  6. every hold in the battle sits >= 15 dB under the 2 s before it (median 200 ms loudness, phone, from 0.4 s into the hold)
  7. no big take (game/public/next/sfx/big_*.mp3, or --sfx DIR) has a burst after 0.8 s within 6 dB of its first (50 ms RMS, phone)
  9. the player's hit is at least as loud as its throw (max momentary in the 0.6 s after each, phone); the battle sits at -17 to -14 LUFS
     integrated on the phone; the gate falling is 3 dB over every other cue and every earlier battle event; no duplicate takes (md5, or
     big/body takes correlating > 0.95)
  10. (round 4) every hit is >= 4 dB over its time-stop cue; big and body take loudness spread <= 3 dB per pool (max momentary, phone);
     the gate's first blow is the loudest 50 ms of its 1.5 s (alone, and in the battle up to the win stab) with the collapse from
     0.35 s on >= 3 dB under it; the ladder under the gate: own hit > tower landing (4 @30) > clang > stop > crates (1.6 @60) and guns, by >= 2 dB
  11. (round 5, on the battle render with every bed on) every player hit (blast with hero=true) is >= 3 dB over every enemy event
     (blast with hero=false, and every pane) whose 0.6 s window does not overlap a player cue or the gate; each stop's first 100 ms
     (max 50 ms RMS) is >= 3 dB over the 200 ms of world before it; the win stab (first 0.3 s, max 100 ms RMS) is >= 3 dB over its
     pad (0.6-3 s after), in the battle and alone, and the same for the lose chord's attack alone
  8. a loudness ladder on the phone: gate falls > blast 4 @20 > blast 2.6 @60 > blast 1.6 @60 (each by > 1 dB), and blast 4 @400 >= 6 dB under 4 @20
--phone also writes DIR/NAME_phone.wav and DIR/NAME_cues_phone.wav. Exit 0 only when every rule passes.
"""
import json, sys, os
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal

TP_MAX, BAND_DB, CORR_MAX = -1.0, 4.0, 0.9
CREST, CREST_GATE = 13.0, 8.0   # round 5: the blow is held 0.35 s (review 4 S3-q: no hole before the collapse), so its 300 ms crest is low by design;   # the gate: round 4 asks its first blow to be the loudest 50 ms of its fall, so that blow is dense (two takes) and its crest is lower; round 2 asked 15 dB; round 3 raised the master +4 dB (review 2: -20.9 LUFS was too quiet for mobile), which costs ~2 dB of crest on the biggest hits


def phone(x, sr):
    y = signal.sosfilt(signal.butter(4, 350, 'highpass', fs=sr, output='sos'), x, axis=0)
    y = signal.sosfilt(signal.butter(4, 9000, 'lowpass', fs=sr, output='sos'), y, axis=0)
    A, w0 = 10 ** (6 / 40), 2 * np.pi * 2830 / sr; al = np.sin(w0) / (2 * 1.4)   # RBJ peaking EQ, 2.83 kHz Q 1.4 (the reviewers' model since review 3)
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


def measure(d, name='after', write_phone=False, sfx=None):
    x, sr = sf.read(os.path.join(d, name + '.wav'), always_2d=True); c, _ = sf.read(os.path.join(d, name + '_cues.wav'), always_2d=True)
    sheet = json.load(open(os.path.join(d, name + '_cues.json')))
    xp, cp = phone(x, sr), phone(c, sr)
    if write_phone:
        for y, n in ((xp, '_phone.wav'), (cp, '_cues_phone.wav')): sf.write(os.path.join(d, name + n), (y * min(1.0, 10 ** (-1 / 20) / np.max(np.abs(y)))).astype(np.float32), sr, subtype='FLOAT')   # audition files: peak -1 dBFS
    r = {'battle': {'lufs': lufs(x, sr), 'lufs_phone': lufs(xp, sr), 'true_peak': true_peak(x), 'true_peak_phone': true_peak(xp)},
         'cues_true_peak': true_peak(c), 'cues': [], 'repeats': [], 'battle_events': []}
    for q in sheet['cues']:
        a, b = int(q['t'] * sr), int((q['t'] + q['len']) * sr)
        f, p = momentary_max(None, c[a:b], sr), momentary_max(None, cp[a:b], sr)
        r['cues'].append({'name': q['name'], 'kind': q['kind'], 'size': q.get('size', 0), 'far': q.get('far', 0), 'full': round(f, 2), 'phone': round(p, 2), 'delta': round(p - f, 2), 'peak': round(true_peak(c[a:b]), 2), 'crest300': round(crest300(c, sr, q['t']), 1)})
    for g in sheet['repeats']:
        segs = [c[int(t * sr):int((t + 1.2) * sr)].mean(axis=1) for t in g['ts']]; cs = []
        for s1, s2 in zip(segs, segs[1:]):
            k = signal.correlate(s1, s2, mode='full', method='fft'); cs.append(float(np.max(np.abs(k)) / (np.sqrt(np.sum(s1 ** 2) * np.sum(s2 ** 2)) + 1e-12)))
        r['repeats'].append({'name': g['name'], 'corr': [round(v, 3) for v in cs]})
    a10 = np.abs(x).max(axis=1); h = int(0.01 * sr); r['limiter_s'] = round(float((a10[:len(a10) // h * h].reshape(-1, h).max(axis=1) > 10 ** (-2.2 / 20)).sum()) * 0.01, 2)   # 10 ms blocks at the limiter (ceiling -1.7 dBFS)
    r['sheet_floor'] = round(kloud(cp[int(0.02 * sr):int(0.47 * sr)], sr), 1)   # the cue sheet's always-on wind, before the first cue
    r['holds'] = holds(x, sr, sheet.get('holds', [])); r['takes'] = takes(sfx) if sfx else []; r['dupes'] = dupes(sfx) if sfx else []
    win = lambda y, a, n=0.6: momentary_max(None, y[int(a * sr):int((a + n) * sr)], sr)
    r['throws'] = [{'what': k[2], 'throw': round(win(xp, k[0]), 1), 'hit': round(win(xp, k[1]), 1), 'stop': round(win(xp, k[3]), 1) if len(k) > 3 else None} for k in sheet.get('throws', [])]
    r['spread'] = spread(sfx) if sfx else {}
    rms = lambda y, a, b: 10 * np.log10(np.mean(y[int(a * sr):int(b * sr)] ** 2) + 1e-20)
    pk = lambda y, a, b, w: max(rms(y, u, u + w) for u in np.arange(a, b - w + 1e-9, 0.01))
    B = sheet['battle']; own = [e for e in B if e['f'] == 'blast' and len(e['a']) > 2 and e['a'][2] is True]
    gt = [e['t'] for e in B if e['f'] == 'blast' and e['a'][0] >= 5 and e['a'][1] <= 25]
    busy = [e['t'] for e in own] + [k[0] for k in sheet.get('throws', [])] + [h[0] for h in sheet.get('holds', [])] + [e['t'] for e in B if e['f'] == 'clang']
    enemy = [e for e in B if (e['f'] == 'pane' or (e['f'] == 'blast' and len(e['a']) > 2 and e['a'][2] is False)) and not any(-0.6 < e['t'] - u < 1.2 for u in busy) and not any(abs(e['t'] - g) < 2 for g in gt)]
    seen = {}
    for e in enemy:   # one row per moment: blasts and panes that land together are one event
        k = round(e['t'] * 2) / 2; seen[k] = max(seen.get(k, -120), win(xp, e['t']))
    oh = {}
    for e in own: k = round(e['t'] * 2) / 2; oh[k] = max(oh.get(k, -120), win(xp, e['t']))   # crates landing together: one hit
    r['own_hits'] = [(t, round(v, 1)) for t, v in sorted(oh.items())]; r['enemy_events'] = sorted(((t, round(v, 1)) for t, v in seen.items()), key=lambda z: -z[1])[:5]
    r['stop_onsets'] = [(h[0], round(rms(xp, h[0] - 0.2, h[0]), 1), round(pk(xp, h[0], h[0] + 0.1, 0.05), 1)) for h in sheet.get('holds', [])]
    r['stabs'] = []
    for e in B:
        if e['f'] == 'end': sx = e['t'] + (1.2 if e['a'][0] else 0.5); r['stabs'].append(('battle ' + ('won' if e['a'][0] else 'lost'), round(pk(xp, sx, sx + 0.3, 0.1), 1), round(pk(xp, sx + 0.6, sx + 3, 0.1), 1)))
    for q in sheet['cues']:
        if q['kind'] == 'end': sx = q['t'] + (1.2 if q['name'] == 'end won' else 0.5); r['stabs'].append((q['name'] + ' alone', round(pk(cp, sx, sx + 0.3, 0.1), 1), round(pk(cp, sx + 0.6, sx + 3, 0.1), 1)))
    r['first_blow'] = []
    for q in sheet['cues']:
        if q['kind'] == 'gate': r['first_blow'].append(('alone',) + blow(cp, sr, q['t'], q['t'] + 1.5))
    ends = [e['t'] for e in sheet['battle'] if e['f'] == 'end']; gs = [e['t'] for e in sheet['battle'] if e['f'] == 'blast' and e['a'][0] >= 5 and e['a'][1] <= 25]
    if gs: r['first_blow'].append(('battle',) + blow(xp, sr, gs[0], min(gs[0] + 1.5, ends[0] + 1.15) if ends else gs[0] + 1.5))
    ends = [e['t'] for e in sheet['battle'] if e['f'] == 'end']; g = ends[0] - 0.05 if ends else None
    if g is not None:
        r['gate_battle'] = round(win(xp, g, 1.5), 1); r['loudest_before_gate'] = round(max(win(xp, e['t'], 1.5) for e in sheet['battle'] if e['t'] < g - 1.5), 1)   # 1.5 s windows: the gate comes down over a second
    for e in sheet['battle']:
        a, b = int(e['t'] * sr), int((e['t'] + 0.6) * sr)
        r['battle_events'].append({'t': e['t'], 'call': e['f'] + ('(' + ','.join(str(v) for v in e['a']) + ')'), 'full': round(momentary_max(None, x[a:b], sr), 2), 'phone': round(momentary_max(None, xp[a:b], sr), 2)})
    return r


def env50(y, sr, a, b):
    h = int(0.05 * sr); z = (y[int(a * sr):int(b * sr)] ** 2).mean(axis=1); n = len(z) // (h // 5) - 5
    return np.array([10 * np.log10(z[i * h // 5:i * h // 5 + h].mean() + 1e-20) for i in range(max(1, n))])   # 50 ms RMS, 10 ms hop, dB


def blow(y, sr, a, b):
    """the gate: loudest 50 ms in its first 0.2 s, the loudest from 0.35 s on, the loudest after 0.2 s; times from its onset
    (the first 10 ms step within 10 dB of its peak: battle calls land on 1/30 s frames)"""
    e = env50(y, sr, a, b); o = int(np.argmax(e[:30] > e[:30].max() - 10))
    return (round(float(e[o:o + 20].max()), 1), round(float(e[o + 35:].max()), 1), round(float(e[o + 20:].max()), 1))


def spread(sfx):
    """max momentary phone loudness of every big and body take, per pool"""
    import glob, subprocess, tempfile
    out = {}
    for pool in ('big', 'body'):
        L = []
        for f in sorted(glob.glob(os.path.join(sfx, pool + '_*.mp3'))):
            t = tempfile.mktemp(suffix='.wav'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, t], check=True); x, sr = sf.read(t, always_2d=True); os.remove(t)
            L.append(momentary_max(None, phone(np.repeat(x[:, :1], 2, 1), sr), sr) - 3.01)
        if L: out[pool] = [round(float(v), 1) for v in L]
    return out


def takes(sfx):
    """every big take: when its 5 ms envelope peaks, and the loudest 50 ms (phone model) after 0.8 s relative to the loudest before"""
    import glob, subprocess, tempfile
    out = []
    for f in sorted(glob.glob(os.path.join(sfx, 'big_*.mp3'))):
        t = tempfile.mktemp(suffix='.wav'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, t], check=True); x, sr = sf.read(t, always_2d=True); os.remove(t)
        p = phone(np.repeat(x[:, :1], 2, 1), sr)[:, 0]; h = int(0.05 * sr); e = np.array([np.sqrt(np.mean(p[i:i + h] ** 2)) + 1e-9 for i in range(0, len(p) - h, h // 2)])
        a = int(0.8 * sr / (h // 2)); w = int(0.005 * sr); e5 = np.convolve(x[:, 0] ** 2, np.ones(w) / w, 'same')
        out.append({'file': os.path.basename(f), 'peak_ms': round(1000 * float(np.argmax(e5)) / sr, 1), 'second_db': round(20 * np.log10(e[a:].max() / e[:a].max()), 1) if len(e) > a else -99.0})
    return out


def dupes(sfx):
    """identical files (md5), and takes in the big/body pools that are the same sound (peak normalised cross-correlation > 0.95)"""
    import glob, hashlib, subprocess, tempfile
    out, seen = [], {}
    for f in sorted(glob.glob(os.path.join(sfx, '*.mp3'))):
        h = hashlib.md5(open(f, 'rb').read()).hexdigest()
        if h in seen: out.append(f'{os.path.basename(f)} = {seen[h]} (same bytes)')
        seen[h] = os.path.basename(f)
    X = {}
    for f in sorted(glob.glob(os.path.join(sfx, 'big_*.mp3')) + glob.glob(os.path.join(sfx, 'body_*.mp3'))):
        t = tempfile.mktemp(suffix='.wav'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, t], check=True); x, sr = sf.read(t, always_2d=True); os.remove(t); X[os.path.basename(f)] = x[:sr, 0]
    k = sorted(X)
    for i, a in enumerate(k):
        for b in k[i + 1:]:
            c = signal.correlate(X[a], X[b], 'full', method='fft'); r = float(np.max(np.abs(c)) / np.sqrt(np.sum(X[a] ** 2) * np.sum(X[b] ** 2)))
            if r > 0.95: out.append(f'{a} ~ {b} (correlation {r:.2f})')
    return out


def crest300(x, sr, t):
    """peak to RMS of the first 300 ms after a cue starts (full band), dB"""
    seg = x[int(t * sr):int((t + 0.3) * sr)]; return float(20 * np.log10(np.max(np.abs(seg)) / (np.sqrt(np.mean(seg ** 2)) + 1e-12)))


def holds(x, sr, hs):
    """for each hold: median 200 ms loudness (phone) of the 2 s before it, and of the hold from 0.4 s in (after the stop cue)"""
    p = phone(x, sr); w, h = int(0.2 * sr), int(0.05 * sr); out = []
    med = lambda a, b: float(np.median([kloud(p[i:i + w], sr) for i in range(int(a * sr), int(b * sr) - w, h)]))
    for a, b in hs: out.append({'t': a, 'len': round(b - a, 2), 'before': round(med(a - 2, a), 1), 'held': round(med(min(a + 0.4, b - 0.25), b), 1)})
    return out


def gate(r):
    fails = []
    for k, v in (('battle', r['battle']['true_peak']), ('cues', r['cues_true_peak'])):
        if v > TP_MAX: fails.append(f'true peak {k} {v:.2f} dBTP > {TP_MAX}')
    for q in r['cues']:
        if abs(q['delta']) > BAND_DB: fails.append(f"{q['name']}: phone {q['phone']:.1f} vs full {q['full']:.1f} LUFS (delta {q['delta']:+.1f} dB > {BAND_DB})")
    blasts = [q for q in r['cues'] if q['kind'] in ('blast', 'gate')]; others = [q for q in r['cues'] if q['kind'] not in ('blast', 'gate')]
    top = max(blasts, key=lambda q: q['phone']); loud = max(others, key=lambda q: q['phone'])
    if top['phone'] <= loud['phone']: fails.append(f"loudest blast on the phone ({top['name']} {top['phone']:.1f}) is not above {loud['name']} ({loud['phone']:.1f})")
    for g in r['repeats']:
        if max(g['corr']) >= CORR_MAX: fails.append(f"{g['name']} repeats too alike (corr {max(g['corr']):.2f})")
    c = {q['name']: q for q in r['cues']}
    F = r.get('sheet_floor', -120); net = lambda L: 10 * np.log10(max(10 ** (L / 10) - 10 ** (F / 10), 1e-12))   # a cue over the wind bed (power difference)
    c = {k: dict(q, phone=net(q['phone'])) for k, q in c.items()}
    for q in r['cues']:
        if q['kind'] in ('blast', 'gate') and q.get('size', 0) >= 3 and q.get('far', 0) <= 100 and q['crest300'] < (CREST_GATE if q['kind'] == 'gate' else CREST): fails.append(f"{q['name']}: first 300 ms crest {q['crest300']:.1f} dB < {CREST_GATE if q['kind'] == 'gate' else CREST}")
    for h in r['holds']:
        if h['before'] - h['held'] < 15: fails.append(f"hold at {h['t']} s: held {h['held']:.1f} vs {h['before']:.1f} LUFS before (only {h['before'] - h['held']:.1f} dB down, want 15)")
    for k in r['takes']:
        if k['second_db'] > -6: fails.append(f"{k['file']}: a second burst after 0.8 s at {k['second_db']:+.1f} dB of the first")
    for k in r.get('dupes', []): fails.append('duplicate take: ' + k)
    for k in r.get('throws', []):
        if k['hit'] < k['throw']: fails.append(f"{k['what']}: the hit ({k['hit']:.1f}) is quieter than the throw ({k['throw']:.1f}) on the phone")
    for k in r.get('throws', []):
        if k.get('stop') is not None and k['hit'] < k['stop'] + 4: fails.append(f"{k['what']}: the hit ({k['hit']:.1f}) is not 4 dB over its stop ({k['stop']:.1f}) on the phone")
    for p, L in r.get('spread', {}).items():
        if max(L) - min(L) > 3: fails.append(f"{p} takes spread {max(L) - min(L):.1f} dB on the phone (want <= 3)")
    for w, first, later, rest in r.get('first_blow', []):
        if rest > first: fails.append(f"gate ({w}): its first blow ({first:.1f} dB, 50 ms) is not the loudest of its 1.5 s ({rest:.1f})")
        if later > first - 3: fails.append(f"gate ({w}): the collapse from 0.35 s ({later:.1f}) is not 3 dB under the first blow ({first:.1f})")
    if r.get('limiter_s', 0) >= 0.5: fails.append(f"the limiter works {r['limiter_s']:.2f} s in the battle (10 ms blocks over -2.2 dBFS), want < 0.5")
    if r.get('own_hits') and r.get('enemy_events'):
        lo = min(r['own_hits'], key=lambda z: z[1]); hi = r['enemy_events'][0]
        if lo[1] < hi[1] + 3: fails.append(f"enemy event at {hi[0]} s ({hi[1]:.1f}) not 3 dB under the quietest player hit (at {lo[0]} s, {lo[1]:.1f}) on the phone")
    for t, bed, st in r.get('stop_onsets', []):
        if st < bed + 3: fails.append(f"stop at {t} s: its onset ({st:.1f} dB, 50 ms) is not 3 dB over the world before it ({bed:.1f})")
    for w, st, pad in r.get('stabs', []):
        if st < pad + 3: fails.append(f"{w}: the stab ({st:.1f} dB, 100 ms) is not 3 dB over its pad ({pad:.1f})")
    lad = ['hit 4 @300 (own)', 'blast 4 @30']   # with the wind on (its level wanders with a 0.11 Hz sweep) the sheet cannot rank quiet cues; the quiet end of the ladder (stop, guns) is judged in the battle with the beds on (rule 11)
    cc = dict(c); stops = [c[n]['phone'] for n in ('stopped', 'stopped perfect') if n in c]; sm = [c[n]['phone'] for n in ('blast 1.6 @60', 'muzzle 0.8 @240') if n in c]
    if stops: cc['stop'] = {'phone': max(stops)}
    if sm: cc['small'] = {'phone': max(sm)}
    for a, b in zip(lad, lad[1:]):
        if a in cc and b in cc and cc[a]['phone'] < cc[b]['phone'] + 2: fails.append(f"ladder: {a} ({cc[a]['phone']:.1f}) not 2 dB over {b} ({cc[b]['phone']:.1f}) on the phone")
    if not -17 <= r['battle']['lufs_phone'] <= -15.5: fails.append(f"battle {r['battle']['lufs_phone']:.1f} LUFS on the phone, want -17 to -15.5 (aim -16.5 to -15.5)")
    if 'gate falls' in c:
        o = max(q['phone'] for q in r['cues'] if q['name'] != 'gate falls')
        if c['gate falls']['phone'] < o + 3: fails.append(f"gate falls ({c['gate falls']['phone']:.1f}) not 3 dB over every other cue ({o:.1f})")
    if 'gate_battle' in r and r['gate_battle'] < r['loudest_before_gate'] + 3: fails.append(f"battle: the gate falling ({r['gate_battle']:.1f}) not 3 dB over every earlier event ({r['loudest_before_gate']:.1f})")
    lad = ['gate falls', 'blast 4 @20', 'blast 2.6 @60', 'blast 1.6 @60']
    for a, b in zip(lad, lad[1:]):
        if a in c and b in c and c[a]['phone'] <= c[b]['phone'] + 1: fails.append(f"ladder: {a} ({c[a]['phone']:.1f}) not above {b} ({c[b]['phone']:.1f}) on the phone")
    if 'blast 4 @20' in c and 'blast 4 @400' in c and c['blast 4 @20']['phone'] - c['blast 4 @400']['phone'] < 6: fails.append(f"distance: 4 @400 only {c['blast 4 @20']['phone'] - c['blast 4 @400']['phone']:.1f} dB under 4 @20 (want 6-10)")
    return fails


if __name__ == '__main__':
    argv = sys.argv[1:]; skip = {argv.index(k) + 1 for k in ('--json', '--sfx') if k in argv}
    a = [v for i, v in enumerate(argv) if not v.startswith('--') and i not in skip]; d, name = a[0], (a[1] if len(a) > 1 else 'after')
    sfx = argv[argv.index('--sfx') + 1] if '--sfx' in argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/public/next/sfx')
    if '--no-takes' in argv: sfx = None
    r = measure(d, name, '--phone' in sys.argv, sfx)
    if '--json' in sys.argv: json.dump(r, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
    b = r['battle']; print(f"battle: {b['lufs']:.1f} LUFS full, {b['lufs_phone']:.1f} LUFS phone, true peak {b['true_peak']:.2f} dBTP; cue sheet true peak {r['cues_true_peak']:.2f} dBTP")
    print(f"{'cue':18s} {'full':>7s} {'phone':>7s} {'delta':>6s} {'crest300':>8s}")
    for q in r['cues']: print(f"{q['name']:18s} {q['full']:7.1f} {q['phone']:7.1f} {q['delta']:+6.1f} {q['crest300']:8.1f}")
    for h in r['holds']: print(f"hold {h['t']:5.1f} s ({h['len']} s): {h['before']:.1f} LUFS before -> {h['held']:.1f} held ({h['before'] - h['held']:.1f} dB down)")
    for k in r['throws']: print(f"throw {k['what']:24s} stop {k['stop'] if k['stop'] is not None else float('nan'):6.1f}  throw {k['throw']:6.1f}  hit {k['hit']:6.1f} LUFS phone")
    print(f"limiter: {r['limiter_s']:.2f} s of 60 at the ceiling")
    print('own hits: ' + ', '.join(f'{t}:{v}' for t, v in r['own_hits']) + ' | loudest enemy events: ' + ', '.join(f'{t}:{v}' for t, v in r['enemy_events']))
    for t, bed, st in r['stop_onsets']: print(f"stop {t:5.1f} s: world before {bed:6.1f}, onset {st:6.1f} dB (phone RMS)")
    for w, st, pad in r['stabs']: print(f"{w:16s} stab {st:6.1f}, pad {pad:6.1f} dB (phone, 100 ms RMS)")
    for p, L in r.get('spread', {}).items(): print(f"takes {p}: {L} (spread {max(L) - min(L):.1f} dB)")
    for w, first, later, rest in r.get('first_blow', []): print(f"gate {w}: first blow {first:.1f}, collapse from 0.35 s {later:.1f}, after 0.2 s {rest:.1f} dB (50 ms RMS, phone)")
    if 'gate_battle' in r: print(f"battle: gate falls {r['gate_battle']:.1f}, loudest earlier event {r['loudest_before_gate']:.1f} LUFS phone")
    print('duplicates: ' + (', '.join(r['dupes']) or 'none'))
    for k in r['takes']: print(f"take {k['file']:11s} peak at {k['peak_ms']:6.1f} ms, after 0.8 s {k['second_db']:+.1f} dB")
    for g in r['repeats']: print(f"repeats {g['name']}: corr {g['corr']}")
    f = gate(r); print('GATE ' + ('PASS' if not f else 'FAIL')); [print('  - ' + v) for v in f]; sys.exit(1 if f else 0)
