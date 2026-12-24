#!/usr/bin/env python3
"""Builds game/public/audio/movers/ (the recordings behind game/src/audio/movers.ts) from the CC0 sources.

  /tmp/sndqa/venv/bin/python3 tools/audio/movers_build.py SRC_DIR [OUT_DIR]

SRC_DIR holds the downloaded sources under the names used in SRC below: fs/<name>.flac are craigsmith's (and a few others')
CC0 Freesound uploads, read from the Hugging Face mirrors MoamenElSayed/freesound-commercial-50k and benjamin-paine/freesound-laion-640k
(rows whose licence column is CC0-1.0); oga/<slug>/<file> are OpenGameArt CC0 packs. See CREDITS below / credits.json.

Every asset is mono, 24 kHz, MP3 40 kb/s. Three shapes:
  loop  a seamless loop of length L (end crossfaded into its start, equal power, 0.6 s), written with P seconds of the loop's own
        tail before it and P of its head after it, so any window [a, a+L] with a in [0, 2P] is the same seamless loop: the player
        loops [P, P+L], which stays seamless whatever priming delay the MP3 decoder adds (< P).
  bed   a stretch of texture (>= 7 s) that the player reads as random overlapping grains (no loop at all).
  shot  one-shots; a pool is several takes in one file, listed as [start, dur, loudest moment (s into the take)] in index.json.
Levels: loops and beds are set to -20 LUFS (BS.1770, full band), shots to a max momentary (400 ms) loudness of -14 LUFS, then
nothing may peak over -1 dBFS. index.json carries, per asset, its shape, L/P or the takes, and its kind.
"""
import json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal

SR = 24000
SRC, OUT = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '../../game/public/audio/movers'))
P, XF = 0.3, 0.6

FS = 'https://freesound.org/people/{u}/sounds/{i}/'
# source name -> (title, author, freesound id or OGA url)
CREDITS = {
    'train_start_away': ('R20-44-Steam Train Start and Away', 'craigsmith', 480824),
    'train_idle_leaves': ('G47-17-Steam Locomotive Idles and Leaves', 'craigsmith', 438766),
    'train_idle': ('G47-05-Steam Engine Train', 'craigsmith', 438754),
    'train_clack': ('R16-20-Train Wheels Clacking', 'craigsmith', 480813),
    'train_whistle_hi': ('R21-49-High Train Whistle', 'craigsmith', 480008),
    'train_brake': ('freno tren', 'lluiset7', 367438),
    'bip_circles': ('G01-07-Biplane Slowly Circles', 'craigsmith', 437714),
    'bip_rotary_revs': ('G02-10-Rotary Biplane Engine Revs and Idles', 'craigsmith', 437734),
    'whoosh_airplane': ('R02-27-Airplane Whoosh', 'craigsmith', 479500),
    'air_2eng_steady': ('G06-13 2 Engine Prop Steady Engine', 'craigsmith', 437831),
    'ls_quiet_motor_wood': ('G40-09-Quiet Motor (a slow wood-burning engine)', 'craigsmith', 438657),
    'ls_thresher': ('G15-20a-Thresher', 'craigsmith', 438116),
    'ls_m4_tank': ('G15-25-M-4 Tank Slow Drive By (tracks)', 'craigsmith', 438121),
    'ls_squeaky_machine': ('R04-58-Squeaky Metal Machine', 'craigsmith', 482743),
    'ls_clank_roll': ('R09-32-Clanking and Rolling', 'craigsmith', 482745),
    'ls_machine_hum': ('R17-53-Steady Machine with Hum', 'craigsmith', 482760),
    'wag_roll_constant': ('R27-26-Wagon Roll Constant', 'craigsmith', 480047),
    'wag_rolls_rattles': ('R22-03-Wagon Rolls with Rattles', 'craigsmith', 480035),
    'wag_metal_rattles': ('R27-41-Metal Gear Rattles on Army', 'craigsmith', 481931),
    'wag_stops': ('R21-66-Wooden Wagon Stops', 'craigsmith', 480032),
    'wag_light': ('G52-13-Light Wagon', 'craigsmith', 437084),
    'horse_stone': ('R13-17-Horse on Stone', 'craigsmith', 479689),
    'horse_pavement': ('G38-10-Horse Walks on Pavement', 'craigsmith', 437103),
    'horse_stagecoach_steady': ('G52-02-Steady Stage Coach', 'craigsmith', 437073),
    'horse_breath': ('R13-05-Horse Breathing', 'craigsmith', 479677),
    'car_crank_idle': ('G13.1-06-Car Crank, Idle, Car Doors', 'craigsmith', 438033),
    'car_old_highspeed': ('R03-54-Old Auto Motor Constant High Speed', 'craigsmith', 481694),
    'car_old_engine': ('R04-47-Old Car Engine', 'craigsmith', 481719),
    'bike_chain': ('Bike chain', 'payattention', 80996),
    'bike_wheel_tick': ('32-170514 1533 (bike wheel tick)', 'Gaulish27', 393036),
    'bike_bell_cs': ('R04-61-Bicycle Bell', 'craigsmith', 479987),
    'oga_steam_whistle': ('Steam whistle', 'bart', 'https://opengameart.org/content/steam-whistle'),
    'oga_clank': ('Mechanical Sounds', 'BMacZero', 'https://opengameart.org/content/mechanical-sounds'),
}
OGA_FILES = {'oga_steam_whistle': 'oga/steam-whistle/steam_whistle.wav', 'oga_clank': 'oga/mechanical-sounds/clank1.wav'}

# asset -> (shape, kind, [(source, t0, t1), ...], options)
A = {
    # the train: a running loop, slow chuffs, the standing engine, the wheels on the rail joints, whistle, brake
    'train_run': ('loop', 'train', [('train_start_away', 60.0, 74.6)], {}),
    'train_chuff': ('shot', 'train', [('train_idle_leaves', 46.0, 60.0)], {'onsets': 7, 'dur': 0.42}),
    'train_idle': ('loop', 'train', [('train_idle', 24.5, 37.1)], {}),
    'train_roll': ('loop', 'train', [('train_clack', 10.0, 22.6)], {}),
    'train_whistle': ('shot', 'train', [('train_whistle_hi', 0.5, 13.0)], {'onsets': 3, 'dur': 1.6, 'gap': 0.6}),
    'train_whistle_long': ('shot', 'train', [('oga_steam_whistle', 0.0, 2.3)], {}),
    'train_brake': ('shot', 'train', [('train_brake', 0.0, 5.0)], {}),
    # the biplane: its rotary engine in flight, at idle and full out, its start, and the air of a fast pass
    'bip_run': ('loop', 'biplane', [('bip_circles', 44.0, 56.6)], {}),
    'bip_idle': ('loop', 'biplane', [('bip_rotary_revs', 26.2, 37.0)], {}),
    'bip_gun': ('bed', 'biplane', [('bip_rotary_revs', 15.0, 20.6)], {}),
    'bip_start': ('shot', 'biplane', [('bip_rotary_revs', 2.6, 8.0)], {}),
    'whoosh': ('shot', 'pass', [('whoosh_airplane', 6.4, 11.4)], {'hp': 900}),
    # the airship: two engines and their props, steady
    'air_run': ('loop', 'airship', [('air_2eng_steady', 10.0, 24.6)], {}),
    # the land-ship: a slow chugging engine, steam, its tracks, the iron squealing, clanks
    'ls_engine': ('loop', 'landship', [('ls_quiet_motor_wood', 3.0, 17.6)], {}),
    'ls_steam': ('loop', 'landship', [('ls_thresher', 10.0, 22.6)], {}),
    'ls_track': ('loop', 'landship', [('ls_m4_tank', 26.0, 40.6)], {}),
    'ls_groan': ('bed', 'landship', [('ls_squeaky_machine', 1.0, 11.0)], {}),
    'ls_clank': ('shot', 'landship', [('ls_clank_roll', 4.5, 12.0), ('oga_clank', 0, 0.68)], {'onsets': 5, 'dur': 0.5}),
    # the wagon: wheels and body on stone, harness and iron, the stop
    'wag_roll': ('bed', 'wagon', [('wag_roll_constant', 0.7, 9.3), ('wag_rolls_rattles', 0.6, 8.6)], {}),
    'wag_jingle': ('bed', 'wagon', [('wag_metal_rattles', 0.3, 9.3)], {}),
    'wag_stop': ('shot', 'wagon', [('wag_stops', 0.5, 5.5)], {}),
    # horses: single hooves on stone (played in the gait), a gallop bed, a snort
    'hoof': ('shot', 'horse', [('horse_stone', 0.5, 14.0), ('horse_pavement', 20.0, 30.0)], {'onsets': 10, 'dur': 0.22}),
    'gallop': ('bed', 'horse', [('horse_stagecoach_steady', 2.7, 12.2)], {}),
    'snort': ('shot', 'horse', [('horse_breath', 0.3, 2.6)], {}),
    # the 1905 motorcar: hand-crank start, idle, running, the clatter of its body
    'car_idle': ('loop', 'car', [('car_crank_idle', 5.0, 19.6)], {}),
    'car_run': ('loop', 'car', [('car_old_highspeed', 4.0, 18.6)], {}),
    'car_rattle': ('bed', 'car', [('car_old_engine', 0.6, 10.4)], {}),
    'car_start': ('shot', 'car', [('car_crank_idle', 1.9, 5.4)], {}),
    # the bicycle: chain and freewheel, the wheel ticking, the tyre on stone, the bell
    'bike_chain': ('loop', 'bicycle', [('bike_chain', 0.4, 12.9)], {}),
    'bike_tick': ('bed', 'bicycle', [('bike_wheel_tick', 0.0, 7.3)], {}),
    'bike_tyre': ('bed', 'bicycle', [('wag_light', 22.0, 31.0)], {'hp': 700}),
    'bike_bell': ('shot', 'bicycle', [('bike_bell_cs', 0.5, 9.0)], {'onsets': 2, 'dur': 1.5, 'gap': 1.0}),
}


def load(name):
    p = os.path.join(SRC, OGA_FILES[name]) if name in OGA_FILES else os.path.join(SRC, 'fs', name + '.flac')
    x, sr = sf.read(p, always_2d=True); m = x.mean(1)
    if sr != SR: m = signal.resample_poly(m, SR, sr)
    return signal.sosfilt(signal.butter(2, 45, 'highpass', fs=SR, output='sos'), m)


def cut(name, t0, t1):
    m = load(name); return m[int(t0 * SR):int(t1 * SR)] if t1 > 0 else m


def onsets(x, n, dur, gap=0.15):
    """the n strongest onsets at least `gap` apart: [(start, end)] samples"""
    h = int(0.005 * SR); e = np.sqrt(np.convolve(x ** 2, np.ones(h) / h, 'same'))[::h]
    d = np.maximum(0, np.diff(20 * np.log10(e + 1e-6), prepend=-120)); d[:2] = 0
    order = np.argsort(-d); pick = []
    for k in order:
        t = k * h
        if all(abs(t - q) > max(gap, dur) * SR for q in pick) and t + dur * SR < len(x): pick.append(t)
        if len(pick) >= n: break
    return [(max(0, t - int(0.01 * SR)), t + int(dur * SR)) for t in sorted(pick)]


def fade(x, a=0.004, b=0.05):
    x = x.copy(); na, nb = int(a * SR), int(b * SR); x[:na] *= np.linspace(0, 1, na); x[-nb:] *= np.cos(np.linspace(0, np.pi / 2, nb)) ** 2; return x


def loopify(s):
    """s of length L + XF -> seamless loop of length L"""
    X = int(XF * SR); L = len(s) - X; r = s[:L].copy(); w = np.linspace(0, np.pi / 2, X)
    r[:X] = s[:X] * np.sin(w) + s[L:L + X] * np.cos(w); return r


meter = pyln.Meter(SR)
def norm_lufs(x, target):
    return x * 10 ** ((target - meter.integrated_loudness(x)) / 20)


def norm_shot(x, target=-14.0):
    n = int(0.4 * SR); best = -99
    for i in range(0, max(1, len(x) - n), n // 4):
        seg = x[i:i + n]
        if len(seg) == n: best = max(best, meter.integrated_loudness(seg))
    return x * 10 ** ((target - best) / 20)


def enc(x, path):
    pk = np.max(np.abs(x)); x = x * (0.89 / pk) if pk > 0.89 else x
    with tempfile.NamedTemporaryFile(suffix='.wav') as t:
        sf.write(t.name, x.astype(np.float32), SR, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', t.name, '-ac', '1', '-ar', str(SR), '-c:a', 'libmp3lame', '-b:a', '40k', path], check=True)


def main():
    os.makedirs(OUT, exist_ok=True); idx = {}; used = {}
    for k, (shape, kind, parts, o) in A.items():
        for s, *_ in parts: used.setdefault(s, []).append(k)
        if shape == 'loop':
            s = cut(*parts[0]); r = loopify(s); L = len(r); r = norm_lufs(r, -20)
            body = np.concatenate([r[L - int(P * SR):], r, r[:int(P * SR)]]); enc(body, f'{OUT}/{k}.mp3')
            idx[k] = {'shape': 'loop', 'kind': kind, 'P': P, 'L': round(L / SR, 6)}
        elif shape == 'bed':
            x = np.concatenate([fade(cut(*p), 0.05, 0.05) for p in parts])
            if 'hp' in o: x = signal.sosfilt(signal.butter(2, o['hp'], 'highpass', fs=SR, output='sos'), x)
            x = norm_lufs(x, -20); enc(x, f'{OUT}/{k}.mp3'); idx[k] = {'shape': 'bed', 'kind': kind, 'dur': round(len(x) / SR, 3)}
        else:
            takes = []
            for p in parts:
                x = cut(*p)
                if 'onsets' in o and p[0] != 'oga_clank': takes += [fade(x[a:b], 0.002, min(0.08, o['dur'] / 3)) for a, b in onsets(x, o['onsets'], o['dur'], o.get('gap', 0.15))]
                else: takes.append(fade(x, 0.003, 0.08))
            if 'hp' in o: takes = [signal.sosfilt(signal.butter(2, o['hp'], 'highpass', fs=SR, output='sos'), t) for t in takes]
            takes = [norm_shot(t) for t in takes]; gapn = int(0.05 * SR); out, at = [], []; pos = 0
            for t in takes: e = np.convolve(t ** 2, np.ones(int(0.2 * SR)), 'same'); at.append([round(pos / SR, 4), round(len(t) / SR, 4), round(int(np.argmax(e)) / SR, 3)]); out += [t, np.zeros(gapn)]; pos += len(t) + gapn
            enc(np.concatenate(out), f'{OUT}/{k}.mp3'); idx[k] = {'shape': 'shot', 'kind': kind, 'takes': at}
        print(k, idx[k] if shape != 'shot' else len(idx[k]['takes']), 'takes', flush=True)
    json.dump(idx, open(f'{OUT}/index.json', 'w'), indent=0)
    cr = {}
    for s, ks in used.items():
        t, u, i = CREDITS[s]
        cr[s] = {'title': t, 'author': u, 'licence': 'CC0 1.0', 'url': FS.format(u=u, i=i) if isinstance(i, int) else i,
                 'via': 'Hugging Face mirror of Freesound (licence column CC0-1.0)' if isinstance(i, int) else 'OpenGameArt', 'used_in': ks}
    json.dump({'note': 'Every recording here is CC0 (public domain dedication). Assets: index.json; build: tools/audio/movers_build.py', 'sources': cr}, open(f'{OUT}/credits.json', 'w'), indent=1)
    tot = sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT)); print('total bytes', tot)


if __name__ == '__main__':
    main()
