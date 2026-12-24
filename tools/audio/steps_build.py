"""Build the footstep sprites for game/src/audio/steps.ts from CC0 recordings (opengameart.org, fetched by steps_fetch.py).

    /tmp/sndqa/venv/bin/python3 tools/audio/steps_build.py [RAW=/tmp/stp/raw] [OUT=game/public/audio/steps]

Every take is a real recorded step, hoof, buckle or drum hit: sliced at its onset (5 ms pre-roll, 3.5 ms fade in), trimmed where it falls
40 dB under its peak (+40 ms, 30 ms cos^2 fade out), rumble cut (HP 70 Hz), voiced so the transient lives in the phone band (a gentle
+dB presence where the recording is dull), and normalised so every take hits the same phone-band punch (30 ms RMS through the phone filter).
Grounds that have no recording of their own are layered from real ones (mud = sand/boot step + a real slime squelch, cobble = stone step +
boot heel + gravel grit, stone = indoor heel steps + a short room). One mono mp3 sprite per ground (+ hooves, kit), 90 ms of silence
between takes, and steps.json with each take's [start, length, foot] in seconds. credits.json lists every source."""
import sys, os, json, subprocess, glob
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly

RAW = sys.argv[1] if len(sys.argv) > 1 else '/tmp/stp/raw'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '../../game/public/audio/steps')
SR = 48000
GAP = 0.09
KBPS = 64
rng = np.random.default_rng(1905)


def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(r, np.float32).astype(np.float64)


def sos(kind, f, order=2):
    return butter(order, f, kind, fs=SR, output='sos')


def hp(x, f, o=2): return sosfilt(sos('highpass', f, o), x)
def lp(x, f, o=2): return sosfilt(sos('lowpass', f, o), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'bandpass', fs=SR, output='sos'), x)


def peaking(x, f0, gain_db, q=0.8):
    """RBJ peaking EQ"""
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return sosfilt(np.concatenate([b / a[0], a / a[0]])[None, :], x)


def shelf_hi(x, f0, gain_db):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / 2 * np.sqrt(2); c = np.cos(w)
    b = np.array([A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)])
    a = np.array([(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al])
    return sosfilt(np.concatenate([b / a[0], a / a[0]])[None, :], x)


PHONE = [sos('highpass', 350, 4), sos('lowpass', 9000, 4)]
def phone(x):
    y = x
    for s in PHONE: y = sosfilt(s, y)
    return peaking(y, 3000, 6, 0.9)


def env(x, w=0.002):
    k = max(1, int(w * SR)); return np.sqrt(np.convolve(x ** 2, np.ones(k) / k, 'same') + 1e-20)


def tidy(x, maxlen=0.6, tail_db=-40, hpf=70, pre=0.005):
    """one clean step: onset-aligned, trimmed, faded; returns (audio, onset index inside it)"""
    x = hp(x, hpf, 2) if hpf else x.copy()
    e = env(x); pk = e.max()
    on = int(np.argmax(e > pk * 10 ** (-30 / 20)))
    st = max(0, on - int(pre * SR))
    x = x[st:]; e = e[st:]
    above = np.where(e > pk * 10 ** (tail_db / 20))[0]
    end = min(len(x), (above[-1] if len(above) else len(x)) + int(0.04 * SR), int(maxlen * SR))
    x = x[:end].copy()
    f = min(int(0.03 * SR), len(x) // 3); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    fi = int(0.0035 * SR); x[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2
    return x


def onsets(x, gap=0.25, rel=-24, hpf=150, rise=6):
    """onsets of separate hits in a long take: the 5 ms envelope rising `rise` dB over its 40 ms minimum, within `rel` dB of the loudest"""
    y = hp(x, hpf, 2); e = env(y, 0.005); pk = np.percentile(e, 99.8)
    k = int(0.04 * SR); out = []; i = k; g = int(gap * SR)
    while i < len(e):
        if e[i] > pk * 10 ** (rel / 20) and e[i] > e[i - k:i].min() * 10 ** (rise / 20):
            # walk back to the foot of the rise
            j = i
            while j > 1 and e[j - 1] < e[j] and e[j] > e[i] * 0.3: j -= 1
            out.append(j); i += g
        else:
            i += int(0.001 * SR)
    return out


def slices(x, gap=0.25, rel=-24, maxlen=0.6, **kw):
    on = onsets(x, gap, rel, **kw); res = []
    for a, b in zip(on, on[1:] + [len(x)]):
        s = x[max(0, a - int(0.01 * SR)):min(b - int(0.005 * SR), a + int(maxlen * SR))]
        if len(s) > 0.06 * SR: res.append(s)
    return res


def punch(x):
    """phone-band punch: loudest 30 ms RMS through the phone filter"""
    return env(phone(x), 0.03).max()


def norm(x, target_db=-14.0, ceil_db=-1.0):
    g = 10 ** (target_db / 20) / (punch(x) + 1e-12)
    y = x * g
    pk = np.abs(y).max()
    if pk > 10 ** (ceil_db / 20): y *= 10 ** (ceil_db / 20) / pk
    return y


def mix(*parts):
    """parts: (audio, gain, delay s) summed onto the first's onset"""
    n = max(len(p[0]) + int(p[2] * SR) for p in parts); y = np.zeros(n)
    for a, g, d in parts:
        o = int(d * SR); y[o:o + len(a)] += g * a
    return y


def unit(x): return x / (np.abs(x).max() + 1e-12)


def room(x, rt=0.55, wet_db=-13, lpf=4500, seed=0):
    """a small stone room: early reflections (delayed copies of the step) + an exponentially decaying diffuse tail.
    It is reverb applied to a real step, not a synthesised step."""
    r = np.random.default_rng(seed); n = int(rt * SR); t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-6.9 * t / rt); ir = lp(hp(ir, 300), lpf); ir[:int(0.012 * SR)] = 0
    for d, g in [(0.011, .5), (0.019, .38), (0.027, .3), (0.041, .22)]: ir[int(d * SR)] += g * 3
    ir /= np.sqrt((ir ** 2).sum())
    wet = np.convolve(x, ir)[:len(x) + n]; wet = np.pad(wet, (0, len(x) + n - len(wet)))
    y = np.zeros(len(x) + n); y[:len(x)] = x
    y += unit(wet) * np.abs(x).max() * 10 ** (wet_db / 20) * 3
    return tidy(y, maxlen=1.0, tail_db=-46, hpf=0)


def rate(x, r):
    """resample to play r times faster (pitch up)"""
    from fractions import Fraction
    f = Fraction(1 / r).limit_denominator(60)
    return resample_poly(x, f.numerator, f.denominator)


P = lambda *a: os.path.join(RAW, *a)
SRC = {}   # source slug -> files used (for credits)
def use(slug, f):
    SRC.setdefault(slug, set()).add(os.path.basename(f)); return load(f)


# ---------------- the raw takes ----------------
fz = 'fantozzis-footsteps-grasssand-stone'; fzd = P(fz, 'x/Fantozzi-footsteps/flac')
tw = 'different-steps-on-wood-stone-leaves-gravel-and-mud'; twd = P(tw, 'x')
vh = 'fantasy-weapons-and-apparel-sfx-library'; vhd = P(vh, 'x/sfx')
kn = '50-rpg-sound-effects'; knd = P(kn, 'x/OGG')
pe = 'water-splash-and-sand-footsteps'
mk = 'steps-in-wood-floor'
gb = 'footsteps-0'
ws, ds, cs, ig = '9-wet-snow-steps', '4-dry-snow-steps', '42-snow-and-gravel-footsteps', 'walking-on-snow-sound'
rd = '40-cc0-water-splash-slime-sfx'
hz = 'horse-trotting'
fv, spr, bm = '52-cc0-drums-and-synths', 'an-interesting-snare-drum-sound', 'metal-impact-sounds'

stoneFZ = {s: tidy(use(fz, f'{fzd}/Fantozzi-Stone{s}.flac')) for s in ['L1', 'L2', 'L3', 'R1', 'R2', 'R3']}
sandFZ = {s: tidy(use(fz, f'{fzd}/Fantozzi-Sand{s}.flac')) for s in ['L1', 'L2', 'L3', 'R1', 'R2', 'R3']}
boots = [tidy(use(vh, f'{vhd}/boots-leather-step-0{i}.wav'), maxlen=0.5) for i in range(1, 5)]
jumps = [tidy(use(vh, f'{vhd}/boots-leather-jump-0{i}.wav'), maxlen=0.6) for i in range(1, 4)]
kfs = [tidy(use(kn, f'{knd}/footstep0{i}.ogg'), maxlen=0.4) for i in range(10)]
gravelTW = use(tw, f'{twd}/gravel.ogg')
grit = [tidy(hp(s, 1200), maxlen=0.25) for s in slices(gravelTW, gap=0.05, rel=-18, maxlen=0.25)] + [tidy(hp(gravelTW[int(a * SR):int((a + .25) * SR)], 1200), maxlen=.25) for a in (0.0, 0.2, 0.4)]
sandPE = [tidy(s, maxlen=0.55) for s in slices(use(pe, P(pe, 'sand_footsteps_0.mp3')), gap=0.4, rel=-14)]
woodMK = [tidy(s, maxlen=0.5, hpf=110) for s in slices(use(mk, P(mk, 'steps%20in%20wood%20floor.wav')), gap=0.35, rel=-16)]
woodTW = [tidy(use(tw, f'{twd}/wood0{i}.ogg'), hpf=110) for i in (1, 2, 3)]
creaks = [tidy(use(kn, f'{knd}/creak{i}.ogg'), maxlen=0.9, hpf=120) for i in (1, 2, 3)]
leaves = [tidy(use(tw, f'{twd}/leaves0{i}.ogg'), maxlen=0.45) for i in (1, 2)]
mudTW = tidy(use(tw, f'{twd}/mud02.ogg'))
stoneTW = tidy(use(tw, f'{twd}/stone01.ogg'), hpf=120)
slime = [tidy(use(rd, P(rd, f'x/slime_{i:02d}.ogg')), maxlen=0.4) for i in range(1, 17)]
wet = [tidy(use(ws, P(ws, f'x/qubodup-wet_snow_steps/snow_step_wet-0{i}.flac'))) for i in range(1, 10)]
dry = [tidy(use(ds, P(ds, f'x/qubodup-snow_steps_dry/snow_step_dry-0{i}.flac')), hpf=110) for i in range(1, 5)]
igs = [tidy(use(ig, P(ig, f'x/SnowWalk/{n}.ogg'))) for n in ('SnowWalk', 'SnowWalk2')]
trot = use(hz, P(hz, 'Trot.ogg'))
hoofs = [tidy(s, maxlen=0.22, hpf=120, tail_db=-34) for s in slices(trot, gap=0.075, rel=-16, maxlen=0.22, hpf=400, rise=8)]


def voice(x, pres=0.0, body=0.0, air=0.0):
    """make the step read on a phone: presence (2.8 kHz), body (500 Hz, the lowest a phone plays), air shelf (6 kHz)"""
    y = x
    if pres: y = peaking(y, 2800, pres, 0.7)
    if body: y = peaking(y, 520, body, 0.9)
    if air: y = shelf_hi(y, 6000, air)
    return y


grounds = {}
# cobble: a hard heel on wet setts, outdoors. Fantozzi's stone steps carry the scrape and grit; a leather boot heel under them gives weight;
# some takes are a boot heel with a little gravel grit (the stones are uneven).
cob = []
for i, (k, s) in enumerate(stoneFZ.items()):
    b = boots[i % 4]
    cob.append((voice(mix((unit(s), 1.0, 0.0), (unit(b), 0.55, 0.004)), pres=2), k[0]))
for i, b in enumerate(boots):
    g = grit[i % len(grit)]
    cob.append((voice(mix((unit(b), 1.0, 0), (unit(g), 0.35, 0.006 + 0.004 * i)), pres=5, body=2), 'LR'[i % 2]))
cob.append((voice(mix((unit(stoneTW), 1.0, 0), (unit(grit[-1]), 0.3, 0.004)), pres=4), 'R'))
cob.append((voice(mix((unit(stoneFZ['L2']), 0.8, 0), (unit(boots[3]), 0.7, 0.002), (unit(grit[0]), 0.25, 0.01)), pres=3), 'L'))
grounds['cobble'] = cob

# stone: church or hall floor indoors: clean heel clicks (Kenney's indoor steps, leather boot heels) in a small stone room
st = [(room(voice(unit(s), pres=7, body=3, air=3), seed=i), 'LR'[i % 2]) for i, s in enumerate(kfs)]
st += [(room(voice(unit(b), pres=7, body=2, air=2), seed=20 + i), 'LR'[i % 2]) for i, b in enumerate(boots[:2])]
grounds['stone'] = st

# wood: floorboards (mikeask's floor, TinyWorlds' wood steps); creaks are separate takes (kit) that steps.ts lays under some steps
wd = [(voice(unit(s), pres=4, body=4), 'LR'[i % 2]) for i, s in enumerate(woodMK + woodTW)]
wd += [(voice(mix((unit(boots[i]), 0.9, 0), (unit(woodTW[i % 3]), 0.8, 0.003)), pres=4, body=4), 'LR'[i % 2]) for i in range(2)]
grounds['wood'] = wd

# gravel: crunchy sand-and-stone steps (Peludo), TinyWorlds' gravel, with the boot heel under some
gv = [(voice(unit(s), pres=1), 'LR'[i % 2]) for i, s in enumerate(sandPE)]
gv += [(voice(mix((unit(tidy(gravelTW, maxlen=0.6)), 1, 0), (unit(boots[0]), 0.4, 0)), pres=1), 'L')]
gv += [(voice(mix((unit(sandPE[(i * 3) % len(sandPE)]), 0.9, 0), (unit(grit[i % len(grit)]), 0.6, 0.03), (unit(boots[i + 1]), 0.35, 0)), pres=1), 'LR'[i % 2]) for i in range(2)]
grounds['gravel'] = gv

# grass: Fantozzi's grass/sand steps, softened, with a leaf rustle on some; leather boots darkened into turf
gr = []
for i, (k, s) in enumerate(sandFZ.items()):
    parts = [(lp(unit(s), 5000), 1.0, 0)]
    if i % 2 == 0: parts.append((lp(unit(leaves[(i // 2) % 2]), 6000), 0.35, 0.01))
    gr.append((voice(mix(*parts), body=2), k[0]))
for i, b in enumerate(boots):
    gr.append((voice(mix((lp(unit(b), 2500), 1.0, 0), (lp(unit(sandFZ['L1' if i % 2 else 'R2']), 5000), 0.45, 0.005), (lp(unit(leaves[i % 2]), 6000), 0.3, 0.02)), pres=3), 'LR'[i % 2]))
grounds['grass'] = gr

# mud: a step into wet earth: the sand/boot step darkened, with a real slime squelch pulling out after it, and TinyWorlds' mud step
md = [(voice(mix((unit(mudTW), 1, 0), (lp(unit(slime[0]), 4000), 0.4, 0.05)), pres=2), 'L')]
for i, (k, s) in enumerate(sandFZ.items()):
    md.append((voice(mix((lp(unit(s), 2600), 0.8, 0), (unit(boots[i % 4]), 0.35, 0), (lp(unit(slime[1 + i]), 4500), 0.75, 0.03 + 0.01 * (i % 3))), pres=3, body=2), k[0]))
for i in range(5):
    md.append((voice(mix((lp(unit(boots[i % 4]), 1800), 0.9, 0), (lp(unit(slime[8 + i]), 5000), 0.8, 0.02 + 0.015 * i), (lp(unit(sandPE[i]), 2500), 0.3, 0)), pres=4, body=3), 'RL'[i % 2]))
grounds['mud'] = md

# snow: qubodup's wet and dry snow steps, IgnasD's snow walk
sn = [(voice(unit(s), pres=1), 'LR'[i % 2]) for i, s in enumerate(wet)] + [(voice(unit(s), pres=4, body=2), 'LR'[i % 2]) for i, s in enumerate(dry)] + [(voice(unit(s)), 'LR'[i % 2]) for i, s in enumerate(igs)]
grounds['snow'] = sn

# hooves: single hits sliced from EZduzziteh's trotting horse (the gaits are made in steps.ts by timing them); keep the 14 cleanest
hq = sorted(hoofs, key=lambda h: -(env(hp(h, 400), .01).max() / (np.median(env(h, .01)) + 1e-9)))
hooves = [(voice(unit(h), pres=4, body=2), '') for h in hq[:14]]

# kit: gear on a running soldier (buckles, sling leather, canteen and bayonet clinks), the side drum, the boot landing, floor creaks
kit = {}
kit['buckle'] = [tidy(use(vh, f'{vhd}/belt-buckle-0{i}.wav'), maxlen=0.35) for i in range(1, 6)] + [tidy(use(kn, f'{knd}/beltHandle{i}.ogg'), maxlen=0.35) for i in (1, 2)]
kit['leather'] = [tidy(use(vh, f'{vhd}/quiver-leather-squeeze-{i:02d}.wav'), maxlen=0.35) for i in (2, 5, 8, 11)] + [tidy(use(kn, f'{knd}/clothBelt{n}.ogg'), maxlen=0.4) for n in ('', '2')]
kit['clink'] = [tidy(use(bm, P(bm, f)), maxlen=0.3) for f in ('clink1_0.wav', 'clink2.wav', 'clink3.wav')] + [tidy(use(kn, f'{knd}/{n}.ogg'), maxlen=0.3) for n in ('metalClick', 'metalLatch', 'handleCoins')]
kit['drum'] = [tidy(use(fv, P(fv, f'x/snare{i}.ogg')), maxlen=0.45) for i in range(3)] + [tidy(use(spr, P(spr, 'best_snare_0.wav')), maxlen=0.45)]
kit['rim'] = [tidy(use(fv, P(fv, 'x/side-stick.ogg')), maxlen=0.25)]
kit['land'] = jumps
kit['creak'] = creaks
kit = {k: [(voice(unit(x), pres=2), '') for x in v] for k, v in kit.items()}
# the drum heard from the street is a field side drum, not a kit: a little darker, its rattle kept
kit['drum'] = [(lp(x, 7000), f) for x, f in kit['drum']]

# ---------------- pack ----------------
os.makedirs(OUT, exist_ok=True)
TARGET = {'cobble': -14, 'stone': -14, 'wood': -14, 'gravel': -14, 'grass': -14, 'mud': -14, 'snow': -14, 'hooves': -13}
KIT_T = {'buckle': -15, 'leather': -15, 'clink': -16, 'drum': -12, 'rim': -14, 'land': -13, 'creak': -16}
meta = {'sr': SR, 'files': {}}
def pack(name, groups):
    """groups: {pool: [(audio, foot)]} -> one sprite; returns {pool: [[start, dur, foot]]}"""
    pcm = [np.zeros(int(GAP * SR))]; t = GAP; pools = {}
    for pool, takes in groups.items():
        for x, foot in takes:
            tgt = TARGET.get(pool, KIT_T.get(pool, -14))
            y = norm(x, tgt)
            # the last word on the edges, after all the EQ: silent in, silent out
            fo = int(0.025 * SR); y[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2; fi = int(0.0045 * SR); y[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2
            ref = t + int(np.argmax(np.abs(y) > 0.25 * np.abs(y).max())) / SR   # first loud sample: steps.ts finds it again in the decoded mp3 (encoder delay)
            pools.setdefault(pool, []).append([round(t, 5), round(len(y) / SR, 5), foot, round(ref, 5)])
            pcm += [y, np.zeros(int(GAP * SR))]; t += len(y) / SR + GAP
    a = np.concatenate(pcm).astype(np.float32)
    wav = f'/tmp/stp/{name}.f32'; a.tofile(wav)
    mp3 = os.path.join(OUT, f'{name}.mp3')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', wav, '-c:a', 'libmp3lame', '-b:a', f'{KBPS}k', '-ar', str(SR), mp3], check=True)
    meta['files'][name] = pools
    print(f'{name:7s} {sum(len(v) for v in pools.values()):3d} takes {t:5.1f} s {os.path.getsize(mp3) // 1024:4d} KB')

for g, takes in grounds.items(): pack(g, {g: takes})
pack('hooves', {'hooves': hooves})
pack('kit', kit)
json.dump(meta, open(os.path.join(OUT, 'steps.json'), 'w'), separators=(',', ':'))

# ---------------- credits ----------------
M = json.load(open(P('meta.json')))
cred = {'licence_note': 'Every recording below is CC0 1.0 (public domain dedication) on opengameart.org; licence read from each page by tools/audio/steps_fetch.py. Edits and layering are own work (tools/audio/steps_build.py).',
        'sources': [dict(title=M[s]['title'], author=M[s]['author'], url=M[s]['url'], licence='CC0 1.0', licence_url='https://creativecommons.org/publicdomain/zero/1.0/', files_used=sorted(f), ) for s, f in sorted(SRC.items())]}
USED = {fz: 'cobble, grass, mud', tw: 'cobble (grit), wood, gravel, grass (leaves), mud', vh: 'cobble, stone, wood, gravel, grass, mud (boot heel); kit buckle/leather/land', kn: 'stone; kit buckle/leather/clink/creak',
        pe: 'gravel, mud', mk: 'wood', ws: 'snow', ds: 'snow', ig: 'snow', rd: 'mud (squelch)', hz: 'hooves', fv: 'kit drum/rim', spr: 'kit drum', bm: 'kit clink'}
for c in cred['sources']:
    slug = c['url'].rsplit('/', 1)[1]; c['used_in'] = USED.get(slug, '')
json.dump(cred, open(os.path.join(OUT, 'credits.json'), 'w'), indent=1)
print('total', sum(os.path.getsize(f) for f in glob.glob(OUT + '/*')) // 1024, 'KB')
