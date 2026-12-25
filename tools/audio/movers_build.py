#!/usr/bin/env python3
"""Builds game/public/audio/movers/ (the recordings behind game/src/audio/movers.ts) from the CC0 sources.

  /tmp/sndqa/venv/bin/python3 tools/audio/movers_build.py SRC_DIR [OUT_DIR]

SRC_DIR holds the downloaded sources under the names used in SRC below: fs/<name>.flac are craigsmith's (and a few others')
CC0 Freesound uploads, read from the Hugging Face mirrors MoamenElSayed/freesound-commercial-50k and benjamin-paine/freesound-laion-640k
(rows whose licence column is CC0-1.0); oga/<slug>/<file> are OpenGameArt CC0 packs. See CREDITS below / credits.json.

Every asset is mono, 24 kHz, MP3 32 kb/s. Three shapes:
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
    'bip_circles': ('G01-07-Biplane Slowly Circles', 'craigsmith', 437714),
    'bip_rotary_revs': ('G02-10-Rotary Biplane Engine Revs and Idles', 'craigsmith', 437734),
    'whoosh_airplane': ('R02-27-Airplane Whoosh', 'craigsmith', 479500),
    'air_2eng_steady': ('G06-13 2 Engine Prop Steady Engine', 'craigsmith', 437831),
    'ls_quiet_motor_wood': ('G40-09-Quiet Motor (a slow wood-burning engine)', 'craigsmith', 438657),
    'wag_roll_constant': ('R27-26-Wagon Roll Constant', 'craigsmith', 480047),
    'wag_rolls_rattles': ('R22-03-Wagon Rolls with Rattles', 'craigsmith', 480035),
    'wag_metal_rattles': ('R27-41-Metal Gear Rattles on Army', 'craigsmith', 481931),
    'wag_stops': ('R21-66-Wooden Wagon Stops', 'craigsmith', 480032),
    'horse_stone': ('R13-17-Horse on Stone', 'craigsmith', 479689),
    'horse_pavement': ('G38-10-Horse Walks on Pavement', 'craigsmith', 437103),
    'horse_stagecoach_steady': ('G52-02-Steady Stage Coach', 'craigsmith', 437073),
    'horse_breath': ('R13-05-Horse Breathing', 'craigsmith', 479677),
    'car_crank_idle': ('G13.1-06-Car Crank, Idle, Car Doors', 'craigsmith', 438033),
    'car_old_highspeed': ('R03-54-Old Auto Motor Constant High Speed', 'craigsmith', 481694),
    'car_old_engine': ('R04-47-Old Car Engine', 'craigsmith', 481719),
    'bike_bell_cs': ('R04-61-Bicycle Bell', 'craigsmith', 479987),
    'oga_steam_whistle': ('Steam whistle', 'bart', 'https://opengameart.org/content/steam-whistle'),
    'ls_wood_metal_clang': ('R19-46-Wood Hitting Metal Clang', 'craigsmith', 486293),
    'ls_metal_door_slam': ('G31-42-Metal Door with Slam', 'craigsmith', 438480),
    'ls_hollow_thumps': ('R28-55-Thumps on Large Hollow Wooden Surface', 'craigsmith', 481106),
    'ls_chains': ('R26-19-Foley Chains', 'craigsmith', 481924),
    'ls_vents_steam': ('G48-18-Steam Train Vents Steam', 'craigsmith', 438786),
    'ls_steam_hiss': ('R19-39-Steam Hiss', 'craigsmith', 479296),
    'ls_inside_loco': ('R20-32-Inside Steam Locomotive', 'craigsmith', 480818),
    'ls_giant_door_creak': ('R29-47-Giant Door Creaks and Rattles', 'craigsmith', 483357),
    'ls_metal_squeak': ('R16-30-Large Metal Squeak', 'craigsmith', 486283),
    'ls_metal_drag': ('R18-02-Metal Drag for Fantasy', 'craigsmith', 487072),
    'ls_rockslide': ('G43-02-Thunderous Rockslide', 'craigsmith', 438681),
    'ls_ratchet': ('G27-01-Ratchet Crank', 'craigsmith', 438347),
    'ls_steam_catapult': ('G39-15-Steam Catapult', 'craigsmith', 438632),
    'ls_air_hiss_whistle': ('R19-17-Large Air Hiss with Whistle', 'craigsmith', 479294),
    'ls_varispeed': ('R21-36-Vari-Speed Motor', 'craigsmith', 482773),
    'ls_75mm': ('R12-15-75mm Gun Sequence', 'craigsmith', 486023),
    'ls_big_crash': ('R25-09-Big Sustained Crash - Wood and Metal', 'craigsmith', 487130),
    'ls_vehicle_crashes': ('R29-28-Large Metal Vehicle Crashes', 'craigsmith', 487143),
    'ls_metal_clank_ring': ('R16-31-Metal Clank and Ring', 'craigsmith', 486284),
    'ls_expl_metal_debris': ('G33-16-Explosion with Metallic Debris', 'craigsmith', 438522),
    'ls_huge_expl': ('R09-52-Huge Explosion with Long Decay', 'craigsmith', 483280),
    'ls_big_explosion_debris': ('R29-33-Large Explosion with Metal and Glass Debris', 'craigsmith', 483289),
    'gun_wagon_wheels': ('G52-04-Wagon Wheels', 'craigsmith', 437071),
    'gun_cart_rattles': ('R18-39-Wood Chair or Cart Rattles', 'craigsmith', 482766),
    'gun_squeaky_wheel': ('R16-29-Squeaky Wheel', 'craigsmith', 486282),
    'gun_men_grunt': ('R15-27-Men Grunting', 'craigsmith', 483252),
    'gun_man_struggle': ('R21-14-Man Grunts and Struggles', 'craigsmith', 481753),
    'train_hard_stop_steam': ('R20-41-Locomotive Stops Hard with Steam', 'craigsmith', 480821),
    'train_whistle_long2': ('G48-07-Distant Steam Train Whistle', 'craigsmith', 438775),
    'horse_heavy_gallop': ('R13-50-Horse Heavy Gallop', 'craigsmith', 479722),
    'air_wood_creak': ('G27-12-Quiet Wooden Creak', 'craigsmith', 438358),
    'air_paper_flap': ('05-ChasquidoPapeles', 'juan9826', 429904),
    'bike_pedal_rusty': ('Bicycle', 'TiesWijnen', 337078),
    'bike_freewheel': ('freewheel', 'stib', 494328),
    'bike_ride': ('bicycle ride', '13gkopeckak', 378899),
    'bike_pedalling': ('Pedalling No Terrain', 'KevinDuffy1234', 340201),
}
OGA_FILES = {}

# asset -> (shape, kind, [(source, t0, t1), ...], options). Loops are cut 11.2 s long (a 10.6 s loop + its 0.6 s seam; car_run 14 s).
# Options: onsets/dur/gap (shots cut at the strongest onsets), hp/lp (Hz), flat (even out the level over 1 s windows: no baked-in swells),
# pn (shots: levelled in the phone band, 3 dB under the rest), mix (shot: further sources summed onto the first, (source, t0, t1, gain, ramp-in s)), br (kb/s; default 32, LOW below 24).
A = {
    # the train: a running loop, slow chuffs, the standing engine, the wheels on the rail joints, whistles, the brake (steam and iron shoe)
    'train_run': ('loop', 'train', [('train_start_away', 60.0, 71.2)], {}),
    'train_chuff': ('shot', 'train', [('train_idle_leaves', 46.0, 60.0)], {'onsets': 7, 'dur': 0.42}),
    'train_idle': ('loop', 'train', [('train_idle', 24.5, 35.7)], {}),
    'train_roll': ('loop', 'train', [('train_clack', 10.0, 21.2)], {}),
    'train_whistle': ('shot', 'train', [('train_whistle_hi', 0.5, 13.0)], {'onsets': 3, 'dur': 1.6, 'gap': 0.6}),
    'train_whistle_long': ('shot', 'train', [('train_whistle_long2', 8.4, 14.2)], {}),
    'train_brake': ('shot', 'train', [('train_hard_stop_steam', 0.3, 4.4)], {}),
    # the biplane: its rotary engine in flight (levelled: the recording circles), at idle and full out, its start, the air of a fast pass
    'bip_run': ('loop', 'biplane', [('bip_circles', 44.0, 55.2)], {'flat': 1}),
    'bip_idle': ('loop', 'biplane', [('bip_rotary_revs', 26.2, 37.0)], {}),
    'bip_gun': ('bed', 'biplane', [('bip_rotary_revs', 15.0, 20.6)], {}),
    'bip_start': ('shot', 'biplane', [('bip_rotary_revs', 2.6, 8.0)], {}),
    'whoosh': ('shot', 'pass', [('whoosh_airplane', 6.4, 11.4)], {'hp': 900}),
    # the airship: two engines and props (low), the timber and wire of the frame creaking, the gas-bags' fabric fluttering
    'air_run': ('loop', 'airship', [('air_2eng_steady', 10.0, 21.2)], {}),
    'air_creak': ('bed', 'airship', [('air_wood_creak', 12.5, 18.5), ('air_wood_creak', 21.0, 25.0)], {}),
    'air_flutter': ('bed', 'airship', [('air_paper_flap', 0.2, 9.6)], {'lp': 2600}),
    # the land-ship, a steam iron walker: footfalls (iron on stone, the ground's thud, chains, steam on the lift), its engine and pistons,
    # the funnels venting, the iron groaning, the belly sliding (scrape, grind), the arms, the great gun (charge, fire), pieces tearing off, the end
    'ls_engine': ('loop', 'landship', [('ls_quiet_motor_wood', 3.0, 14.2)], {'flat': 1}),
    'ls_pistons': ('loop', 'landship', [('ls_inside_loco', 14.5, 25.1)], {'flat': 1}),
    'ls_foot': ('shot', 'landship', [('ls_metal_door_slam', 5.0, 30.0)], {'onsets': 6, 'dur': 1.25, 'gap': 1.0, 'pn': 1}),
    'ls_thud': ('shot', 'landship', [('ls_hollow_thumps', 0.0, 15.6)], {'onsets': 4, 'dur': 0.9, 'gap': 1.2, 'pn': 1}),
    'ls_chain': ('shot', 'landship', [('ls_chains', 1.0, 20.0)], {'onsets': 4, 'dur': 0.7, 'gap': 0.4, 'pn': 1}),
    'ls_hiss': ('shot', 'landship', [('ls_vents_steam', 1.0, 3.3), ('ls_vents_steam', 6.9, 8.9), ('ls_vents_steam', 15.5, 17.5), ('ls_steam_hiss', 0.0, 2.5)], {'pn': 1}),
    'ls_groan': ('bed', 'landship', [('ls_giant_door_creak', 13.0, 18.0), ('ls_giant_door_creak', 24.0, 29.0)], {}),
    'ls_scrape': ('bed', 'landship', [('ls_metal_drag', 0.5, 10.5)], {}),
    'ls_grind': ('bed', 'landship', [('ls_rockslide', 5.0, 14.0)], {}),
    'ls_arm': ('shot', 'landship', [('ls_ratchet', 18.0, 20.6), ('ls_ratchet', 0.2, 1.6), ('ls_steam_catapult', 7.3, 8.6), ('ls_steam_catapult', 10.9, 12.2)], {}),
    'ls_charge': ('shot', 'landship', [('ls_air_hiss_whistle', 0.55, 2.35)], {'mix': [('ls_varispeed', 9.3, 11.1, 1.3, 1.0)]}),
    'ls_fire': ('shot', 'landship', [('ls_75mm', 3.4, 6.4), ('ls_75mm', 11.0, 13.4), ('ls_75mm', 13.4, 16.4)], {}),
    'ls_tear': ('shot', 'landship', [('ls_metal_clank_ring', 0.0, 2.0), ('ls_expl_metal_debris', 3.0, 6.5), ('ls_big_crash', 5.8, 8.3),
                                     ('ls_vehicle_crashes', 8.0, 11.0), ('ls_vehicle_crashes', 16.3, 19.3)], {}),
    'ls_break': ('shot', 'landship', [('ls_huge_expl', 0.4, 9.0)], {}),
    # the field gun pushed by its crew: wooden wheels on cobbles, the carriage rattling, the axle squeaking, the men heaving
    'gun_wheels': ('bed', 'fieldgun', [('gun_wagon_wheels', 8.5, 17.5)], {}),
    'gun_rattle': ('bed', 'fieldgun', [('gun_cart_rattles', 0.5, 6.0)], {}),
    'gun_squeak': ('shot', 'fieldgun', [('gun_squeaky_wheel', 0.0, 22.0)], {'onsets': 4, 'dur': 0.5, 'gap': 0.5}),
    'gun_grunt': ('shot', 'fieldgun', [('gun_men_grunt', 0.0, 8.0)], {'onsets': 5, 'dur': 0.7, 'gap': 0.3}),
    # the wagon: wheels and body on stone, harness and iron, the stop
    'wag_roll': ('bed', 'wagon', [('wag_roll_constant', 0.7, 6.0), ('wag_rolls_rattles', 0.6, 5.6)], {}),
    'wag_jingle': ('bed', 'wagon', [('wag_metal_rattles', 0.3, 9.3)], {}),
    'wag_stop': ('shot', 'wagon', [('wag_stops', 0.5, 5.5)], {}),
    # horses: single hooves on stone (played in the gait), a gallop bed (one horse, no coach), a snort
    'hoof': ('shot', 'horse', [('horse_stone', 0.5, 14.0), ('horse_pavement', 20.0, 30.0)], {'onsets': 10, 'dur': 0.22}),
    'gallop': ('bed', 'horse', [('horse_heavy_gallop', 2.0, 12.0)], {}),
    'snort': ('shot', 'horse', [('horse_breath', 0.3, 2.6)], {}),
    # the 1905 motorcar: hand-crank start, idle, running, the clatter of its body
    'car_idle': ('loop', 'car', [('car_crank_idle', 5.0, 16.2)], {}),
    'car_run': ('loop', 'car', [('car_old_highspeed', 4.0, 18.6)], {}),   # 14 s: the car at speed has least texture over it
    'car_rattle': ('bed', 'car', [('car_old_engine', 0.6, 10.4)], {}),
    'car_start': ('shot', 'car', [('car_crank_idle', 1.9, 5.4)], {}),
    # the bicycle: pedalling (the chain over the sprocket, the crank creaking at the cadence), coasting (the freewheel), the tyres, the bell
    'bike_chain': ('loop', 'bicycle', [('bike_pedalling', 4.0, 15.2)], {'flat': 1}),
    'bike_crank': ('shot', 'bicycle', [('bike_pedal_rusty', 0.2, 11.8)], {'onsets': 5, 'dur': 0.3, 'gap': 0.5}),
    'bike_free': ('bed', 'bicycle', [('bike_freewheel', 2.4, 6.9)], {}),
    'bike_tyre': ('bed', 'bicycle', [('bike_ride', 9.3, 16.0)], {'hp': 300}),
    'bike_bell': ('shot', 'bicycle', [('bike_bell_cs', 0.5, 9.0)], {'onsets': 2, 'dur': 1.5, 'gap': 1.0}),
}

# broadband noises (crashes, rumble, scrape, creak, flutter, wheels) keep well at 24 kb/s; engines and tones get 32
LOW = {'ls_break', 'ls_tear', 'ls_fire', 'ls_grind', 'ls_scrape', 'ls_groan', 'gun_wheels', 'air_flutter', 'air_creak', 'gallop'}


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


PHONE = signal.butter(4, [350, 9000], 'bandpass', fs=SR, output='sos')
def norm_shot(x, target=-14.0, phone=False):
    """to a max momentary loudness; phone=True instead sets the loudness of the take's first second in the phone's band (350 Hz-9 kHz,
    6 dB under the target), so takes that alternate in a pool (a walker's feet) carry alike on a phone, near or far"""
    n = int(0.4 * SR); best = -99; y = signal.sosfilt(PHONE, x) if phone else x
    if phone: return x * 10 ** ((target - 6.0 - meter.integrated_loudness(np.concatenate([y, np.zeros(SR)])[:SR])) / 20)
    for i in range(0, max(1, len(x) - n), n // 4):
        seg = y[i:i + n]
        if len(seg) == n: best = max(best, meter.integrated_loudness(seg))
    return x * 10 ** ((target - best) / 20)


def flat(x, win=1.0):
    """divide out the slow level (1 s RMS, smoothed): a recording that swells (a plane circling) plays level"""
    n = int(win * SR); e = np.sqrt(np.convolve(x ** 2, np.hanning(n) / np.hanning(n).sum(), 'same')) + 1e-4
    return x / e * np.median(e)


def enc(x, path, br=32):
    pk = np.max(np.abs(x)); x = x * (0.89 / pk) if pk > 0.89 else x
    with tempfile.NamedTemporaryFile(suffix='.wav') as t:
        sf.write(t.name, x.astype(np.float32), SR, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', t.name, '-ac', '1', '-ar', str(SR), '-c:a', 'libmp3lame', '-b:a', f'{br}k', path], check=True)


def main():
    os.makedirs(OUT, exist_ok=True); idx = {}; used = {}
    for k, (shape, kind, parts, o) in A.items():
        for s, *_ in parts: used.setdefault(s, []).append(k)
        br = o.get('br', 24 if k in LOW else 32)
        if shape == 'loop':
            s = cut(*parts[0]); s = flat(s) if o.get('flat') else s; r = loopify(s); L = len(r); r = norm_lufs(r, -20)
            body = np.concatenate([r[L - int(P * SR):], r, r[:int(P * SR)]]); enc(body, f'{OUT}/{k}.mp3', br)
            idx[k] = {'shape': 'loop', 'kind': kind, 'P': P, 'L': round(L / SR, 6)}
        elif shape == 'bed':
            x = np.concatenate([fade(cut(*p), 0.05, 0.05) for p in parts])
            if 'hp' in o: x = signal.sosfilt(signal.butter(2, o['hp'], 'highpass', fs=SR, output='sos'), x)
            if 'lp' in o: x = signal.sosfilt(signal.butter(2, o['lp'], 'lowpass', fs=SR, output='sos'), x)
            x = norm_lufs(x, -20); enc(x, f'{OUT}/{k}.mp3', br); idx[k] = {'shape': 'bed', 'kind': kind, 'dur': round(len(x) / SR, 3)}
        else:
            takes = []
            for p in parts:
                x = cut(*p)
                if 'onsets' in o: takes += [fade(x[a:b], 0.002, min(0.08, o['dur'] / 3)) for a, b in onsets(x, o['onsets'], o['dur'], o.get('gap', 0.15))]
                else: takes.append(fade(x, 0.003, 0.08))
            for src, t0, t1, g, ramp in o.get('mix', []):   # summed onto the first take, faded in over `ramp` s (a rising charge)
                m = cut(src, t0, t1); t = takes[0]; n = min(len(t), len(m)); m = m * np.sqrt(np.mean(t ** 2) / (np.mean(m ** 2) + 1e-12))   # as loud as the take,
                m = m * np.clip(np.arange(len(m)) / (ramp * SR), 0, 1) ** 1.5 * g; t = t.copy(); t[:n] += m[:n]; takes[0] = fade(t, 0.003, 0.08)    # then g x, rising in
                used.setdefault(src, []).append(k)
            if 'hp' in o: takes = [signal.sosfilt(signal.butter(2, o['hp'], 'highpass', fs=SR, output='sos'), t) for t in takes]
            takes = [norm_shot(t, -14.0 - (3.0 if o.get('pn') else 0), bool(o.get('pn'))) for t in takes]; gapn = int(0.05 * SR); out, at = [], []; pos = 0
            for t in takes: e = np.convolve(t ** 2, np.ones(int(0.2 * SR)), 'same'); at.append([round(pos / SR, 4), round(len(t) / SR, 4), round(int(np.argmax(e)) / SR, 3)]); out += [t, np.zeros(gapn)]; pos += len(t) + gapn
            enc(np.concatenate(out), f'{OUT}/{k}.mp3', br); idx[k] = {'shape': 'shot', 'kind': kind, 'takes': at}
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
