"""The sounds of An Inch, S1 to S7, cut from real recordings: inch_sounds.py SRC_DIR (each <freesound id>.wav, 48 kHz mono, see credits.json)
Writes game/public/inch/sound/sounds.mp3 (all of them one after the other) and sounds.json: name -> [start byte, bytes, kind, ...]
  loop  L seconds that meet end to end, with P seconds of itself before and after, so that the silence an MP3 begins with does no harm: play [P, P+L]
  shot  one or more takes; the player never takes the same one twice running
Only two are made and not recorded: `hum`, what a held thing sounds like (nothing real does that), and the order of the bell's strokes."""
import json, os, subprocess, sys, tempfile, numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal
SRC = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/public/inch/sound'); SR = 48000; P, XF = .3, .6; rng = np.random.default_rng(7)
def cut(i, a, d):
    x, sr = sf.read(f'{SRC}/{i}.wav', dtype='float64', start=int(a * SR), frames=int(d * SR)); assert sr == SR and len(x) > .9 * d * SR, (i, a, d, len(x)); return x.copy()
def flt(x, lo=None, hi=None, n=2):
    if lo: x = signal.sosfiltfilt(signal.butter(n, lo, 'hp', fs=SR, output='sos'), x)
    if hi: x = signal.sosfiltfilt(signal.butter(n, hi, 'lp', fs=SR, output='sos'), x)
    return x
def fade(x, a=.004, b=.05):
    x = x.copy(); n, m = int(a * SR), int(b * SR); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2; return x
def hit(i, t, d, before=.03): return cut(i, max(0, t - before), d)  # t = the loudest moment, looked up beforehand
def onset(x, before=.012, th=.12):
    e = np.abs(x); return x[max(0, int(np.argmax(e > th * e.max())) - int(before * SR)):]
def room(x, sec, wet, hi=3000, seed=1):
    r = np.random.default_rng(seed); n = int(sec * SR); h = r.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n); h = flt(h, 150, hi); h /= np.sqrt((h ** 2).sum()); y = np.concatenate([x, np.zeros(n)]); return y + wet * np.pad(signal.fftconvolve(x, h), (0, 1))[:len(y)]
def mix(*parts):
    n = max(int(t * SR) + len(x) for t, x in parts); y = np.zeros(n)
    for t, x in parts: a = int(t * SR); y[a:a + len(x)] += x
    return y
pk = lambda x, p=1.: x * p / np.abs(x).max()
M = pyln.Meter(SR); m1 = pyln.Meter(SR, block_size=.2)
def lufs(x, short):
    x = np.pad(x, (int(.25 * SR),) * 2) if len(x) < SR else x
    return max(m1.integrated_loudness(x[i:i + int(.4 * SR)]) for i in range(0, max(1, len(x) - int(.4 * SR)), int(.1 * SR))) if short else M.integrated_loudness(x)
def level(x, to, short):
    x = x * 10 ** ((to - lufs(x, short)) / 20); p = np.abs(x).max()
    return x if p < .89 else np.tanh(x / .89 * 1.) * .89 if p < 1.8 else np.tanh(x * (1.8 / p) / .89) * .89
def loop(x):
    n = int(XF * SR); L = len(x) - n; y = x[:L].copy(); t = np.linspace(0, np.pi / 2, n); y[:n] = y[:n] * np.sin(t) + x[L:] * np.cos(t); return y
def round_(L, parts):
    """a loop put together from single events: what runs past the end comes in again at the start"""
    y = np.zeros(int(L * SR))
    for t, x in parts: k = (int(t * SR) + np.arange(len(x))) % len(y); np.add.at(y, k, x)
    return y

A = {}  # name: (kind, takes, loudness, kb/s)
def L_(name, x, to=-22, kb=48): A[name] = ('loop', [x], to, kb)
def S_(name, takes, to=-16, kb=64): A[name] = ('shot', takes if isinstance(takes, list) else [takes], to, kb)

# --- kitchen
k = cut(434760, 1.5, 33); g = np.interp(np.arange(len(k)) / SR, [0, 3, 8, 13.4, 13.7, 33], [14, 9, 6, 4, 0, 0]); k *= 10 ** (g / 20); steam = cut(608155, 10, 20)
S_('kettle_on', fade(k[:int(13.6 * SR)] + .5 * steam[:int(13.6 * SR)], .8, .5), -20, 64)            # it begins to sing
def tone(x): q = np.abs(np.fft.rfft(x * np.hanning(len(x)))); f = np.fft.rfftfreq(len(x), 1 / SR); q[f < 1500] = 0; return f[q.argmax()]
# the recording has a cut at 13.7 s and goes on lower: bring the second half up to the note the first half ended on
z = k[int(16 * SR):int(33 * SR)]; up = tone(k[int(12.6 * SR):int(13.5 * SR)]) / tone(z[:SR]); z = np.interp(np.arange(0, len(z) - 1, up), np.arange(len(z)), z); print('kettle up by', round(up, 3)); z = z[:int(12.5 * SR)]
L_('kettle', loop(z + .5 * steam[int(2 * SR):int(2 * SR) + len(z)]), -20, 64)
far = room(flt(cut(438404, 3, 24), 180, 1400), 1.6, .7, 1500); L_('crowd', loop(far[int(1.5 * SR):int(22 * SR)]), -26)
L_('bread', loop(cut(272223, 5.85, 4.35)), -26, 64)
w = cut(438518, 8.3, 4.0); w *= np.linspace(.12, 1, len(w)) ** 1.6; S_('whistle', fade(w, .3, .004), -13)
S_('glass', fade(onset(cut(452669, 0, 2.3)), .001, .4), -11, 80)
S_('shards', [fade(cut(452669, 1.35, .9), .01, .2), fade(cut(438324, 8.2, 1.3), .02, .3)], -25)
S_('send', fade(mix((0, pk(cut(568290, 0, .45), .8)), (.03, pk(cut(438636, 4.75, .9), 1.)), (.0, pk(flt(cut(175430, 0, .5), None, 400), .6))), .002, .3), -13, 80)
S_('catch', [fade(mix((0, pk(cut(391945, .1, .5), .5)), (.02, pk(flt(cut(i, .19, .3), None, 1800), 1.))), .002, .15) for i in (164499, 164536)], -17)
b = np.concatenate([cut(175430, 0, .78), np.zeros(int(.3 * SR))]); S_('bang', fade(room(flt(b, 45, 900), 3.2, 1.6, 700), .01, 1.2), -15)      # from the hill, late
S_('cup_roll', fade(cut(389797, .42, 1.15), .01, .1), -22); S_('cup_break', fade(onset(cut(566446, 0, 1.0)), .001, .2), -15)
S_('sweep', [fade(cut(119095, a, d), .05, .2) for a, d in ((0.02, .95), (1.7, 1.5), (4.1, 1.6))], -24)
S_('door_open', fade(cut(438440, .95, 1.25), .01, .2), -21); S_('door_shut', [fade(hit(438440, a, 1.0), .004, .3) for a in (5.0, 8.11, 2.48)], -17)
S_('stove', [fade(hit(460556, a, .8), .004, .3) for a in (1.14, 13.02)], -22)
S_('eat', fade(cut(467625, .55, 1.0), .01, .2), -24); S_('cloth', fade(cut(391945, 0, .74), .02, .2), -26)
S_('dish', [fade(hit(481870, a, .6), .004, .2) for a in (4.01, 6.51, 7.71)], -22)
# --- the street
L_('town', loop(flt(cut(438136, 3, 32), 120)), -26); L_('morning', loop(flt(cut(181891, 2, 24), 1200)), -30)
B = [hit(611469, a, 3.0) for a in (5.83, 9.38, 14.38, 18.93, 26.57, 35.31)]; per = 1.62
L_('bell', flt(round_(per * 12, [(i * per + rng.normal(0, .03), fade(B[(i * 5 + i // 6) % 6], .002, 1.5) * (1. if i % 2 else .8) * rng.uniform(.9, 1.05)) for i in range(12)]), 120), -20, 56)
S_('dog', [fade(cut(479630, a, d), .02, .15) for a, d in ((.75, .75), (3.2, .85), (7.0, 1.4))], -20)
S_('ladder', [fade(cut(569716, 0, .63), .005, .2), fade(cut(485143, 1.0, 1.0), .02, .1)], -22)
# --- the yard
S_('throw', [fade(hit(317849, a, .5, .16), .03, .2) for a in (6.44, 10.16, 11.39, 12.61)], -25)
S_('ball', [fade(cut(164499, .18, .3), .002, .12), fade(cut(164536, .2, .3), .002, .12)] + [fade(flt(hit(533487, a, .3), 150), .004, .12) for a in (1.3, 2.45, 3.6)], -18)
S_('ball_head', [fade(mix((0, pk(flt(hit(483246, a, .3), None, 1500), 1.)), (0, pk(cut(164499, .18, .25), .6))), .002, .12) for a in (1.81, 4.13)], -16)
S_('ball_floor', [fade(flt(hit(487133, a, .45), 90, 5000), .004, .15) for a in (3.31, 6.7, 10.01)], -21)
S_('glass_far', fade(room(flt(cut(452669, 3.45, 1.7), 250, 3800), .7, .5), .002, .4), -19)
S_('bucket', [fade(mix((0, pk(cut(438311, 2.55, .8), .8)), (.02, pk(hit(554585, a, 1.8), 1.))), .002, .4) for a in (18.27, 9.15)], -12)
L_('soup', loop(flt(cut(370933, 8, 14), 150)), -32, 40)
L_('hammer', loop(room(flt(cut(85239, .2, 23), 200, 3000), .8, .4)[:int(23 * SR)]), -30, 40)
# --- up we go
L_('creak', loop(flt(cut(438357, 19, 33), 60)), -25); L_('wind', loop(cut(438863, 10, 26)), -27)
S_('lamp', fade(cut(438356, 5.2, 4.6), .3, .6), -28); S_('plate', [fade(onset(cut(i, 0, 1.4)), .001, .3) for i in (565641, 565642)], -14)
S_('spill', fade(cut(319418, .1, .85), .02, .2), -23); S_('shot_far', [fade(flt(hit(438565, a, 2.6, .05), 80, 2200), .004, 1.) for a in (10.52, 17.06)], -26)
S_('land', fade(mix((0, pk(flt(cut(438311, 2.55, 1.), None, 900), 1.)), (.05, pk(cut(483356, 5.4, 1.4), .35)), (.08, pk(hit(481870, 4.01, .8), .3))), .003, .4), -14)
f, fr = sf.read(f'{SRC}/../fid/Klunkelatten.m.wav'); assert fr == SR; f = f[int(2.25 * SR):int(53.5 * SR)]; f = np.concatenate([fade(f, .02, .8), np.zeros(int(3 * SR))]); L_('fiddle', f, -22, 64)
# --- the lane
R = [onset(hit(486063, a, 2.4, .12), .004) for a in (.66, 4.23, 7.3)]; S_('rifles', fade(mix((0, R[0]), (.17, R[1] * .8), (.43, R[2] * .95)), .001, 1.2), -13, 96)
L_('breath', loop(flt(cut(481743, 1.55, 6.6), 90)), -26); S_('rifle_down', fade(hit(486075, 7.14, 1.0, .15), .02, .4), -22)
S_('plank', [fade(hit(537755, a, .75, .05), .004, .25) for a in (5.36, 7.35, 9.01, 10.39, 11.83)], -16); S_('sit', fade(hit(483248, 6.22, .7, .2), .03, .2), -21)
S_('chair', fade(cut(485143, 1.0, 1.15), .03, .1), -23)
S_('shot', [fade(r, .001, .9) for r in R], -13, 80)
def step(a, d): return fade(cob[int(a * SR):int((a + d) * SR)], .004, .08)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/../../audio/steps/cobble.mp3', '-ac', '1', '-ar', str(SR), f'{SRC}/cobble.wav'], check=True); cob = sf.read(f'{SRC}/cobble.wav')[0]
S_('step', [step(a, d) for a, d, *_ in json.load(open(f'{OUT}/../../audio/steps/steps.json'))['files']['cobble']['cobble'][:8]], -24)   # soldiers, somebody else's feet; your own come from audio/steps
S_('close', [fade(mix((0, pk(flt(cut(391945, .1, .3), None, 2500), .5)), (.05, pk(flt(cut(i, .19, .2), None, 500), 1.))), .01, .1) for i in (164499, 164536)], -20)   # your hand shuts round it
# --- the bridge
L_('river', loop(flt(room(flt(cut(438832, 3, 28), None, 2500), 1.5, .6)[:int(28 * SR)], 80)), -31, 40)
S_('envelope', fade(cut(497337, 2.55, 1.85), .02, .1), -22); S_('paper', fade(cut(447931, .2, 1.2), .02, .15), -23)
L_('fire', loop(cut(483305, .5, 8.0)), -26); S_('burn', fade(mix((0, pk(cut(464052, 0, 1.1), .5)), (.1, pk(cut(483305, .5, 3.2) * np.linspace(1, .1, int(3.2 * SR)), .8))), .003, 1.2), -20)
S_('step_bridge', [fade(room(hit(455064, a, .45, .06), 1.1, .35), .004, .5) for a in (.67, 1.2, 2.28, 3.91)], -19)
# --- the radio on the shelf: between two stations, through a small old loudspeaker
st = flt(cut(325281, 2, 78), 260, 3300, 2); L_('radio', loop(st[:int(18 * SR)]), -30, 48)
x = st[int(22 * SR):int(24.6 * SR)].copy(); t = np.arange(len(x)) / SR; w = flt(x, 900, 2200); k = np.clip((t - .9) / 1.2, 0, 1); S_('radio_clear', fade((x * (1 - k) + w * k * .8) * (1 + .5 * np.sin(2 * np.pi * (2.2 * t + 1.1 * t * t)) * (t < 1.6)) * np.interp(t, [0, .15, 1.0, 2.2, 2.6], [.3, 1, 1, .14, .08]), .02, .3), -21)   # the knob finds her: play it, then let `radio` go on quietly under her voice
# --- what you hold: a low pressing tone with a slow beat, and a grain that gets up into what a phone can play. The player adds the tremble
n = int(8 * SR); t = np.arange(n) / SR; h = sum(a * np.sin(2 * np.pi * round(f0 * 8) / 8 * t + p) for f0, a, p in ((58, .5, 0), (58.5, .4, 1), (116.25, .5, 2), (117, .4, .3), (174.5, .4, 1.1), (233, .33, .2), (234.25, .3, .9), (350, .2, 2.2), (467.5, .14, .4), (701, .07, 1.4)))
z = np.fft.rfft(rng.standard_normal(n)); q = np.fft.rfftfreq(n, 1 / SR); z *= np.exp(-((np.log2(np.maximum(q, 1) / 420)) ** 2) / .5); z = np.fft.irfft(z, n); h = h / np.abs(h).max() + .35 * z / np.abs(z).max() * (1 + .5 * np.sin(2 * np.pi * 3 * t)); L_('hum', h, -24, 48)

# --- write: two packs. sounds.* is there from the first minute; sounds_later.* is fetched only when a scene after S7 is played
os.makedirs(OUT, exist_ok=True); raw = tempfile.mkdtemp() if len(sys.argv) < 3 else sys.argv[2]; os.makedirs(raw, exist_ok=True)
def write(A, file):
    blob, idx = b'', {}
    for name, (kind, takes, to, kb) in A.items():
        if kind == 'loop':
            x = level(takes[0], to, False); p = int(P * SR); y = np.concatenate([x[-p:], x, x[:p]]); meta = [round(len(x) / SR, 4)]
        else:
            y, meta = [], []; at = .06; y.append(np.zeros(int(at * SR)))
            for q_ in takes: q_ = level(q_, to, True); meta.append([round(at, 3), round(len(q_) / SR, 3)]); y += [q_, np.zeros(int(.12 * SR))]; at += len(q_) / SR + int(.12 * SR) / SR
            y = np.concatenate(y)
        sf.write(f'{raw}/{name}.wav', y, SR); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{raw}/{name}.wav', '-ac', '1', '-ar', '32000', '-b:a', f'{kb}k', '-write_xing', '0', '-id3v2_version', '0', f'{raw}/{name}.mp3'], check=True)
        m = open(f'{raw}/{name}.mp3', 'rb').read(); idx[name] = [len(blob), len(m), kind, meta]; blob += m
    open(f'{OUT}/{file}.mp3', 'wb').write(blob); json.dump(dict(pad=P, s=idx), open(f'{OUT}/{file}.json', 'w'), separators=(',', ':')); print(len(idx), 'sounds', len(blob) // 1000, 'KB')
if os.environ.get('ONLY') != 'later': write(A, 'sounds')

# --- the scenes after S7
A = {}
S_('gate_hit', [fade(cut(452780, 13.75, 1.45), .003, .2), fade(cut(452780, 20.38, 3.2), .003, .8), fade(cut(452780, 15.26, .92), .003, .1)], -12, 72)       # a heavy iron gate is struck
x = cut(203175, 0, 9.98); S_('train_pass', fade(x * np.interp(np.arange(len(x)) / SR, [0, 3.2, 5.5, 9.98], [.1, 1, 1, .03]), .5, 1.5), -15)
S_('train_whistle', fade(flt(cut(438775, 8.2, 7.2), 200, 5000), .15, .8), -17)
L_('train', loop(cut(480818, 8.9, 7.8)), -20)                              # in the cab, the fire and the wheels
L_('murmur', loop(room(flt(cut(438361, 3.2, 13.2), 120, 4500), .5, .25)[:int(13.2 * SR)]), -24)
L_('sea', loop(cut(218387, 19, 14.5)), -23)
S_('rope', [fade(flt(cut(500143, a, d), 180), .15, .35) for a, d in ((9.55, 2.9), (19.6, 3.0), (28.2, 2.4))], -19)
b = flt(cut(452780, 20.38, 1.5), None, 420); S_('set_down', fade(mix((0, pk(cut(558254, .1, .7), .5)), (.45, pk(b)), (.47, pk(flt(cut(438685, 14.97, .5), None, 2500), .5)), (.7, pk(flt(cut(438357, 23, 1.8), 80), .4))), .01, .5), -13)   # stone on boards, and the boards answer
L_('airship', loop(flt(cut(437853, 8, 17), 45, 420)), -25)                  # engines far off
S_('spade', [fade(cut(487077, t - .1, .95), .02, .25) for t in (5.7, 7.95, 15.48, 22.75, 25.49)], -18)
S_('belt', [fade(mix((0, pk(fade(cut(391945, .14, .2), .02, .04), .12)), (.16, pk(flt(cut(541109, t - .01, .3), 90, 5000)))), .005, .1) for t in (4.71, 8.49, 9.8)], -16)
x = cut(438681, 6, 15); q = np.interp(np.arange(len(x)) / SR, [0, 3.5, 8, 15], [.05, 1, 1, .02]); S_('avalanche', fade(flt(x, 28) * q, .5, 1.5), -12)
S_('step_snow', [fade(cut(451992, t - .12, .46), .03, .12) for t in (2.72, 3.45, 5.04, 7.29, 8.16, 8.89, 9.76, 10.54)], -22)
S_('knock', [fade(cut(124539, 1.0, .8), .003, .3), fade(cut(124539, .2, .26), .003, .05)], -19)
S_('peg', [fade(mix((0, pk(fade(flt(cut(386098, t, .3), 300, 6000), .001, .22), .6)), (0, pk(fade(flt(cut(124539, 1.03, .3), 60, 900), .002, .15), .8))), .001, .08) for t in (2.975, 6.005, 8.975)], -17)
L_('flap', loop(cut(406380, 10, 15)), -23)                                  # canvas or a kite in the wind
write(A, 'sounds_later')
