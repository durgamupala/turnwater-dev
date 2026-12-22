#!/usr/bin/env python3
"""Bakes Deadstill's recorded layers into game/public/next/sfx/ (mono mp3, 96 kbps) and writes credits.json.

  /tmp/sndqa/venv/bin/python3 -I tools/audio/deadstill_sfx.py RAW OUT

RAW holds the CC0 packs as downloaded from OpenGameArt (zips unpacked into folders named after the page slug, see SRC).
Every file is only trimmed, filtered, faded and peak-normalised: the layering, pitch, distance and variation happen at
run time in game/src/next/sound.ts. Pools (sound.ts picks from these by prefix):
  crack_*   transient snaps that start every blast and throw          body_*   mid-band explosion bodies (the punch on a phone)
  big_*     long heavy explosions for size >= 3                        debris_* rocks, wood and junk falling after
  gl_hit_*  a pane cracking                                            gl_brk_* a pane breaking, falling glass
  metal_*   iron that rings when something bounces off the gate
"""
import json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf
from scipy import signal

RAW, OUT = sys.argv[1], sys.argv[2]
CC0 = ('CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/')
PACK = {
    'bang': ('25-cc0-bang-firework-sfx', '25 CC0 bang / firework SFX', 'rubberduck'),
    'bfh': ('75-cc0-breaking-falling-hit-sfx', '75 CC0 breaking / falling / hit sfx', 'rubberduck'),
    'exp4': ('explosions-4', 'Explosions', 'EZduzziteh'),
    'exp0': ('explosion-0', 'Explosion', 'TinyWorlds'),
    'exp8': ('explosion-8', 'Explosion', 'Kutejnikov'),
    'mech': ('mechanical-explosion', 'Mechanical Explosion', 'Spring Spring'),
    'chunky': ('chunky-explosion', 'Chunky Explosion', 'Joth'),
    'sea': ('battle-at-sea', 'Battle at sea', 'Thimras'),
    'metal': ('metal-impact-sounds', 'Metal Impact Sounds', 'BMacZero'),
    'whoosh': ('air-whoosh', 'Air Whoosh', 'pyranostudios'),
    'kenney': ('150-combat-sound-effects', 'Sci-fi Sounds (Kenney, CC0), via the 150 Combat Sound Effects compilation by untamedpixels (source id s04)', 'Kenney (kenney.nl)'),
}
# out name: (pack, file inside RAW/<slug>/, high-pass Hz, low-pass Hz or 0, max seconds, gain dB after normalising)
SRC = {
    'crack_1': ('bang', 'shot_01.ogg', 450, 0, 0.35, 0), 'crack_2': ('bang', 'shot_03.ogg', 450, 0, 0.3, 0),
    'crack_3': ('bang', 'cannon_05.ogg', 400, 0, 0.45, 0), 'crack_4': ('bang', 'bang_05.ogg', 400, 0, 0.45, 0),
    'body_1': ('bang', 'bang_01.ogg', 60, 0, 1.0, 0), 'body_2': ('mech', 'mechanical_explosion.wav', 60, 12000, 1.36, 0), 'body_3': ('bang', 'bang_06.ogg', 60, 0, 1.3, 0),
    'body_4': ('bang', 'cannon_02.ogg', 60, 0, 1.6, 0), 'body_5': ('exp0', 'explosion.wav', 60, 0, 1.0, 0), 'body_6': ('exp4', 'explosions4.ogg', 60, 0, 0.6, 0),
    'body_7': ('exp8', 'explosion_1.wav', 60, 0, 0.75, 0),
    # big takes: every one a distinct attached original file (no page previews, no take used twice); re-shaped by shape() below
    'big_1': ('exp4', 'explosion1_0.ogg', 40, 0, 1.6, 0), 'big_2': ('exp4', 'explosion3.ogg', 40, 0, 1.6, 0), 'big_3': ('sea', 'cannon_hit_wall_1.ogg', 40, 0, 1.0, 0),
    'big_4': ('exp4', 'explosion2.ogg', 40, 0, 1.6, 0), 'big_5': ('sea', 'cannon_hit_cannon_1.ogg', 40, 0, 1.6, 0),
    'big_6': ('kenney', '03_explosions_destruction/explosion_crunch_002_48kHz_16bit_1.26s_e0852ce0_s04.wav', 40, 0, 1.26, 0),
    'big_7': ('bang', 'cannon_01.ogg', 40, 0, 1.24, 0), 'big_8': ('bang', 'cannon_04.ogg', 40, 0, 0.92, 0), 'big_9': ('bang', 'bang_09.ogg', 40, 0, 1.11, 0),
    # the five swings of one recording, each cut to start 30 ms before its own peak (window = where to look for that peak)
    'whoosh_1': ('whoosh', 'whoosh2_0.wav', 150, 0, 0.55, 0, {'start': 0.0, 'peak': 0.75}), 'whoosh_2': ('whoosh', 'whoosh2_0.wav', 150, 0, 0.55, 0, {'start': 0.75, 'peak': 1.0}),
    'whoosh_3': ('whoosh', 'whoosh2_0.wav', 150, 0, 0.55, 0, {'start': 1.8, 'peak': 1.05}), 'whoosh_4': ('whoosh', 'whoosh2_0.wav', 150, 0, 0.55, 0, {'start': 2.85, 'peak': 1.0}), 'whoosh_5': ('whoosh', 'whoosh2_0.wav', 150, 0, 0.55, 0, {'start': 3.85, 'peak': 1.0}),
    'debris_1': ('bfh', 'bfh1_rock_falling_02.ogg', 200, 0, 0.6, 0), 'debris_2': ('bfh', 'bfh1_falling_01.ogg', 200, 0, 1.1, 0), 'debris_3': ('bfh', 'bfh1_falling_03.ogg', 200, 0, 0.85, 0),
    'debris_4': ('bfh', 'bfh1_breaking_02.ogg', 200, 0, 0.6, 0), 'debris_5': ('bfh', 'bfh1_misc_07.ogg', 200, 0, 0.75, 0), 'debris_6': ('bfh', 'bfh1_rock_breaking_01.ogg', 200, 0, 1.15, 0),
    'gl_hit_1': ('bfh', 'bfh1_glass_hit_01.ogg', 400, 0, 0.3, 0), 'gl_hit_2': ('bfh', 'bfh1_glass_hit_02.ogg', 400, 0, 0.33, 0),
    'gl_hit_3': ('bfh', 'bfh1_glass_breaking_02.ogg', 400, 0, 0.3, 0), 'gl_hit_4': ('bfh', 'bfh1_glass_breaking_05.ogg', 400, 0, 0.3, 0),
    'gl_brk_1': ('bfh', 'bfh1_glass_breaking_01.ogg', 300, 0, 0.76, 0), 'gl_brk_2': ('bfh', 'bfh1_glass_breaking_04.ogg', 300, 0, 0.76, 0), 'gl_brk_3': ('bfh', 'bfh1_glass_breaking_06.ogg', 300, 0, 0.92, 0),
    'gl_brk_4': ('bfh', 'bfh1_glass_falling_02.ogg', 300, 0, 0.82, 0),
    'metal_1': ('metal', 'bong1.wav', 80, 0, 2.1, 0), 'metal_2': ('metal', 'bing1.wav', 80, 0, 0.72, 0), 'metal_3': ('bfh', 'bfh1_metal_hit_02.ogg', 80, 0, 0.55, 0),
    'metal_4': ('bfh', 'bfh1_metal_hit_04.ogg', 80, 0, 0.41, 0), 'metal_5': ('bfh', 'bfh1_metal_hit_06.ogg', 80, 0, 0.37, 0),
}
SR = 44100
SAT = {'body': 1.2, 'big': 1.0, 'crack': 2.2, 'debris': 1.8, 'gl': 1.3}


TARGET = {'whoosh': -18.0, 'body': -19.0, 'big': -20.5,   # big/body: set so no take meets the -1 dBFS peak cap, which kept the pools 5-8 dB apart (review 3); sound.ts TRIM brings the level back
          'crack': -20.5, 'debris': -20.0, 'gl_hit': -18.5, 'gl_brk': -19.0, 'metal': -18.5}


def phone_loud(x, first=False):
    """loudest 400 ms of x through the phone model of tools/audio/gate_deadstill.py, in LUFS"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gate_deadstill as G
    y = G.phone(np.stack([x, x], 1), SR)
    if first: return G.kloud(y[:int(0.3 * SR)], SR) - 3.01   # big and body takes: matched on their first 300 ms, the punch
    return G.momentary_max(None, y, SR) - 3.01   # mono file, played on both channels: count it once


def shelf(f0, db):
    A, w = 10 ** (db / 40), 2 * np.pi * f0 / SR; al = np.sin(w) / 2 * np.sqrt(2); c = np.cos(w); sA = 2 * np.sqrt(A) * al   # RBJ low shelf, S = 1
    b = [A * ((A + 1) - (A - 1) * c + sA), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - sA)]; a = [(A + 1) + (A - 1) * c + sA, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - sA]
    return np.array(b) / a[0], np.array(a) / a[0]


def load(p):
    if p.endswith('.mp3'):
        t = tempfile.mktemp(suffix='.wav'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', p, t], check=True); x, sr = sf.read(t, always_2d=True); os.remove(t)
    else: x, sr = sf.read(p, always_2d=True)
    x = x.mean(1)
    if sr != SR: x = signal.resample_poly(x, SR, sr)
    return x


def shape(x, name):
    """punch, then get out of the way: a big take starts on its loudest 5 ms (a swell is cut), keeps 60 ms, then is pulled down
    10 dB by 0.2 s, 16 dB by 0.7 s and 30 dB by 1.6 s (the run-time debris layers are the tail); a body loses 7 dB by 0.3 s, 12 by 0.8 s"""
    if name.startswith('big'):
        w = int(0.005 * SR); e = np.convolve(x * x, np.ones(w) / w, 'same'); pk = int(np.argmax(e[:int(0.5 * SR)]))
        if pk > int(0.03 * SR): x = x[pk - int(0.004 * SR):]; x[:64] *= np.linspace(0, 1, 64)
        t = np.arange(len(x)) / SR; db = np.interp(t, [0, 0.025, 0.2, 0.7, 1.6], [0, 0, -10, -16, -30])
        return x * 10 ** (db / 20)
    if name.startswith('body'):
        t = np.arange(len(x)) / SR; return x * 10 ** (np.interp(t, [0, 0.03, 0.3, 0.8, 1.6], [0, 0, -7, -12, -24]) / 20)
    return x


def bake(name, pack, f, hp, lp, secs, gain, o=None):
    o = o or {}; x = load(os.path.join(RAW, PACK[pack][0], f)); x = x[int(o.get('start', 0) * SR):]
    if 'peak' in o:   # a swing: start 30 ms before its loudest 50 ms, so it peaks at the release
        w = int(0.05 * SR); e = np.convolve(x[:int(o['peak'] * SR)] ** 2, np.ones(w) / w, 'same'); x = x[max(0, int(np.argmax(e)) - int(0.03 * SR)):]; o = dict(o, raw=1)
    x = signal.sosfiltfilt(signal.butter(2, hp, 'highpass', fs=SR, output='sos'), x)
    if lp: x = signal.sosfiltfilt(signal.butter(4, lp, 'lowpass', fs=SR, output='sos'), x)
    pk = np.max(np.abs(x[:int(2.5 * SR)])); on = 0 if o.get('raw') else max(0, int(np.argmax(np.abs(x) > pk * 0.06)) - int(0.002 * SR))   # start 2 ms before the onset
    x = x[on:on + int(secs * SR)]
    env = np.abs(x); th = pk * 10 ** (-58 / 20); last = np.where(env > th)[0]; x = x[:last[-1] + 1] if len(last) else x
    if o.get('raw'): m = int(0.01 * SR); x[:m] *= np.linspace(0, 1, m)
    x = shape(x, name); n = min(len(x) // 3, int((0.25 if name.startswith('big') else 0.12) * SR)); x[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2; x[:32] *= np.linspace(0, 1, 32)
    if name.startswith('big'):   # a phone cannot play the boom: trade 6 dB of it for the mid band (the run-time thump brings the sub back)
        b, a = shelf(150, -6); x = signal.lfilter(b, a, x)
    sat = SAT.get(name.split('_')[0], 0)
    if sat: x = np.tanh(sat * x / np.max(np.abs(x))) / np.tanh(sat)   # denser: a few dB less crest, harmonics a phone can play
    # takes in a pool must be interchangeable: match their loudness as a phone plays it (max momentary, K-weighted, phone-band), peak <= -1 dBFS
    if name.startswith('crack'): x *= 10 ** (-4 / 20) / np.max(np.abs(x))   # cracks set the peak a limiter sees: match them on peak, -4 dBFS
    else: x *= 10 ** ((TARGET[name.rsplit('_', 1)[0]] - phone_loud(x) + gain) / 20)
    pk = np.max(np.abs(x))
    if pk > 10 ** (-1 / 20): x *= 10 ** (-1 / 20) / pk
    t = tempfile.mktemp(suffix='.wav'); sf.write(t, x.astype(np.float32), SR, subtype='PCM_16')
    dst = os.path.join(OUT, name + '.mp3'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', t, '-ac', '1', '-ar', str(SR), '-c:a', 'libmp3lame', '-b:a', '96k', dst], check=True); os.remove(t)
    return len(x) / SR, os.path.getsize(dst)


os.makedirs(OUT, exist_ok=True); credits, total = {}, 0
for name, (pack, f, hp, lp, secs, gain, *o) in SRC.items():
    d, size = bake(name, pack, f, hp, lp, secs, gain, o[0] if o else None); total += size
    slug, title, author = PACK[pack]; c = credits.setdefault(slug, {'title': title, 'author': author, 'source_url': 'https://opengameart.org/content/' + slug, 'licence': CC0[0], 'licence_url': CC0[1], 'files': []})
    c['files'].append({'file': name + '.mp3', 'source_file': f.split('/')[-1].replace('%20', ' '), 'edits': f'mono, HP {hp} Hz' + (f', LP {lp} Hz' if lp else '') + (', low shelf -6 dB at 150 Hz' if name.startswith('big') else '') + (f', tanh saturation x{SAT[name.split("_")[0]]}' if name.split('_')[0] in SAT else '') + (f', cut from {o[0]["start"]} s' if o and 'start' in o[0] else '') + (', re-shaped: starts on its peak, -10 dB by 0.2 s, -16 dB by 0.7 s, -30 dB by 1.6 s' if name.startswith('big') else ', -7 dB by 0.3 s, -12 dB by 0.8 s' if name.startswith('body') else '') + f', {d:.2f} s, faded, loudness-matched within its pool on the phone model (peak at most -1 dBFS, often lower), 96 kbps mp3'})
    print(f'{name:10s} {d:5.2f}s {size / 1024:6.1f} KB  <- {pack}/{f}')
json.dump({'note': 'Deadstill sound layers. All recordings are CC0 1.0 (no attribution required; credited anyway). Made by tools/audio/deadstill_sfx.py; layered, pitched and placed at run time by game/src/next/sound.ts, which also synthesises every cue so nothing is silent before these load.',
           'files': sorted(SRC), 'sources': list(credits.values())}, open(os.path.join(OUT, 'credits.json'), 'w'), indent=1)
print(f'total {total / 1024:.0f} KB in {len(SRC)} files')
