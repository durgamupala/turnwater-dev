"""Build the footstep sprites for game/src/audio/steps.ts from CC0 recordings.

    /tmp/sndqa/venv/bin/python3 tools/audio/steps_build.py [RAW=/tmp/stp/raw] [OUT=game/public/audio/steps]

Sources: opengameart.org packs (steps_fetch.py -> RAW), Freesound clips from the FSD50K mirror on huggingface.co, CC0 rows only
(steps_fetch_fsd.py -> /tmp/stp/fsd), and the VSCO 2 Community Edition side drum (CC0, /tmp/score_dl/vsco).
Every take is a real recorded step, hoof, body fall, buckle or drum stroke:
- sliced at its onset (15 ms pre-roll so the mp3's pre-echo lands in silence), trimmed where it falls 40 dB under its peak, faded out
  (40 ms cos^2 after all EQ)
- rumble cut (HP 70-120 Hz)
- voiced so the transient lives in the phone band (presence 2.8 kHz / body 520 Hz / air where a recording is dull)
- step takes: levelled to the same phone-band RMS over their first 200 ms (a pool's spread is under 1 dB); kit and hooves: the same
  phone-band punch (30 ms RMS through the phone filter)
- a take that holds a second event (anything within 7 dB of its peak after 150 ms) is dropped: one take, one footfall
Grounds with no recording of their own are layered from real ones (mud = dirt/sand step + a real slime squelch, cobble = stone step +
boot heel + grit, stone = indoor heel steps + a short room). One mono mp3 sprite per ground (+ hooves, civil, kit), 90 ms of silence
between takes; steps.json holds each take's [start, length, foot, first-loud-sample] in seconds; credits.json lists every source."""
import sys, os, json, subprocess, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from steps_lib import *

RAW = sys.argv[1] if len(sys.argv) > 1 else '/tmp/stp/raw'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '../../game/public/audio/steps')
FSD = '/tmp/stp/fsd'
VSCO = '/tmp/score_dl/vsco/x/VSCO-2-CE-master/Percussion'
GAP = 0.09
KBPS, OUT_SR = 44, 32000   # mono; footsteps carry nothing above 16 kHz that a phone or a mix needs
LATE = -7.0                # a take may hold nothing within 6 dB of its peak after 150 ms

P = lambda *a: os.path.join(RAW, *a)
SRC = {}   # source -> {files, used}
def use(src, f, where):
    e = SRC.setdefault(src, {'files': set(), 'used': set()}); e['files'].add(os.path.basename(f)); e['used'].add(where); return load(f)
def fsd(i, where): return use('fsd:' + i, f'{FSD}/clips/{i}.wav', where)
def vsco(f, where): return use('vsco', f'{VSCO}/{f}', where)


def strength(t):
    """how clean an event is: its 3 ms peak over its median level"""
    e = env(hp(t, 300), 0.003); return e.max() / (np.median(e) + 1e-9)


def best(groups, n):
    """up to n takes from several sources, round-robin, each source's cleanest first"""
    ranked = [sorted(g, key=lambda t: -strength(t)) for g in groups if g]; out = []
    while len(out) < n and any(ranked):
        for r in ranked:
            if r and len(out) < n: out.append(r.pop(0))
    return out


def step_level(x):
    """phone-band RMS over a take's first 200 ms"""
    y = phone(x)[:int(0.2 * SR)]; return np.sqrt((y ** 2).sum() / (0.2 * SR))   # a short take counts its silence: as heard


def single(t, after=0.13): return late_peak(t, after) < LATE   # 0.13 s here is 0.15 s from the start of the packed take (its pre-roll)


# ---------------- opengameart takes ----------------
fz = 'fantozzis-footsteps-grasssand-stone'; fzd = P(fz, 'x/Fantozzi-footsteps/flac')
tw = 'different-steps-on-wood-stone-leaves-gravel-and-mud'; twd = P(tw, 'x')
vh = 'fantasy-weapons-and-apparel-sfx-library'; vhd = P(vh, 'x/sfx')
kn = '50-rpg-sound-effects'; knd = P(kn, 'x/OGG')
mk = 'steps-in-wood-floor'
ws, ds, ig = '9-wet-snow-steps', '4-dry-snow-steps', 'walking-on-snow-sound'
rd = '40-cc0-water-splash-slime-sfx'
bm = 'metal-impact-sounds'

stoneFZ = {s: tidy(use(fz, f'{fzd}/Fantozzi-Stone{s}.flac', 'cobble')) for s in ['L1', 'L2', 'L3', 'R1', 'R2', 'R3']}
sandFZ = {s: tidy(use(fz, f'{fzd}/Fantozzi-Sand{s}.flac', 'grass, mud, dirt')) for s in ['L1', 'L2', 'L3', 'R1', 'R2', 'R3']}
boots = [tidy(use(vh, f'{vhd}/boots-leather-step-0{i}.wav', 'boot heel layer (cobble, stone, boards, grass, mud, dirt)'), maxlen=0.5) for i in range(1, 5)]
jumps = [tidy(use(vh, f'{vhd}/boots-leather-jump-0{i}.wav', 'kit land'), maxlen=0.6) for i in range(1, 4)]
kfs = [tidy(use(kn, f'{knd}/footstep0{i}.ogg', 'stone'), maxlen=0.4) for i in range(10)]
gravelTW = use(tw, f'{twd}/gravel.ogg', 'cobble grit')
grit = [tidy(hp(gravelTW[int(a * SR):int((a + .25) * SR)], 1200), maxlen=.25) for a in (0.0, 0.1, 0.2, 0.3, 0.4)]
woodMK = [tidy(s, maxlen=0.45, hpf=110) for s in slices(use(mk, P(mk, 'steps%20in%20wood%20floor.wav'), 'wood'), gap=0.35, rel=-16)]
woodTW = [tidy(use(tw, f'{twd}/wood0{i}.ogg', 'boards'), hpf=110) for i in (1, 2, 3)]
leaves = [tidy(use(tw, f'{twd}/leaves0{i}.ogg', 'grass'), maxlen=0.45) for i in (1, 2)]
mudTW = tidy(use(tw, f'{twd}/mud02.ogg', 'mud'))
stoneTW = tidy(use(tw, f'{twd}/stone01.ogg', 'cobble'), hpf=120)
slime = [tidy(use(rd, P(rd, f'x/slime_{i:02d}.ogg'), 'mud squelch'), maxlen=0.4) for i in range(1, 17)]
wet = [tidy(use(ws, P(ws, f'x/qubodup-wet_snow_steps/snow_step_wet-0{i}.flac'), 'snow')) for i in range(1, 10)]
dry = [tidy(use(ds, P(ds, f'x/qubodup-snow_steps_dry/snow_step_dry-0{i}.flac'), 'snow'), hpf=110) for i in range(1, 5)]
igs = [tidy(use(ig, P(ig, f'x/SnowWalk/{n}.ogg'), 'snow')) for n in ('SnowWalk', 'SnowWalk2')]

# ---------------- Freesound (FSD50K, CC0 rows) takes ----------------
H = lambda i, where, **k: harvest(fsd(i, where), **k)
gravelFS = best([H('394856', 'gravel', gap=.3, rel=-22, maxlen=.45), H('394859', 'gravel', gap=.3, rel=-20, maxlen=.45), H('398778', 'gravel', gap=.3, rel=-22, maxlen=.45),
                 [tidy(fsd(i, 'gravel'), maxlen=.45) for i in ('166510', '223154')]], 16)
gravelRun = best([H('401346', 'gravel run', gap=.25, rel=-20, maxlen=.35), H('394858', 'gravel run', gap=.2, rel=-16, maxlen=.35)], 10)
dirtFS = best([H('422854', 'dirt', gap=.3, rel=-22, maxlen=.4), H('353799', 'dirt', gap=.4, rel=-20, maxlen=.45)], 6)
woodFS = best([H('388504', 'wood', gap=.3, rel=-22, maxlen=.4), H('388509', 'wood', gap=.3, rel=-22, maxlen=.4)], 10)
boardsFS = best([H('405112', 'boards, wood', gap=.3, rel=-24, maxlen=.4)], 9)
runBoot = best([H('420400', 'run (cobble, stone, boards, dirt)', gap=.25, rel=-30, maxlen=.32, rise=8)], 12)
heels = best([H(i, 'civil heels', gap=.3, rel=r, maxlen=.3) for i, r in (('406688', -18), ('429310', -20), ('391920', -20), ('345685', -14), ('406674', -14))], 16)
shoes = best([H(i, 'civil shoes', gap=g, rel=r, maxlen=.32) for i, g, r in (('406678', .3, -18), ('427684', .3, -24), ('429317', .25, -18))], 15)
scuffs = best([H('221650', 'kit scuff', gap=.4, rel=-20, maxlen=.5, rise=4, late=-3), H('428981', 'kit scuff', gap=.25, rel=-18, maxlen=.45, rise=4, late=-3)], 7)
bodies = [tidy(fsd(i, 'kit body (dive)'), maxlen=0.7, hpf=60) for i in ('346692', '346693', '346694', '346695', '187136', '133282')]
creakFS = H('164494', 'kit creak', gap=.4, rel=-20, maxlen=.8, rise=4, late=-3) + H('379288', 'kit creak', gap=.4, rel=-10, maxlen=.55, rise=4, late=-3)
# horses: real hooves. Shod hooves on roads and setts (a horse walking in shoes, horses trampling on a road, a cab in a street),
# hooves on a dirt road, a horse galloping on hard dry ground, and a racing field for the mass of a charge
HS = dict(rel=-24, maxlen=0.2, late=-6, late_after=0.1, rise=8, hpf=120, tail_db=-34)
shod = best([H('345656', 'hooves shod', gap=.15, **{**HS, 'rel': -30}), H('23500', 'hooves shod', gap=.12, **HS), H('388391', 'hooves shod', gap=.1, **{**HS, 'rel': -20, 'rise': 6})], 20)
hoofDirt = best([H('159498', 'hooves dirt', gap=.12, **{**HS, 'rel': -22, 'rise': 6}), H('173159', 'hooves dirt', gap=.1, **{**HS, 'rel': -22, 'rise': 6})], 16)
gallop = best([H('175356', 'hooves gallop', gap=.09, **{**HS, 'rel': -18, 'maxlen': .18, 'rise': 6})], 16)
herd = []
for i in ('392235', '392236', '392237'):
    x = hp(fsd(i, 'hooves herd (a charge)'), 90)
    for a in (0.3, 1.8):
        seg = x[int(a * SR):int((a + 1.3) * SR)].copy(); f = int(0.15 * SR); seg[:f] *= np.sin(np.linspace(0, np.pi / 2, f)) ** 2; seg[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2; herd.append(seg)

# the side drum: VSCO 2 CE Snare2, snares on (strokes), taps (ghost notes, the off-beat), rolls (cut for ruffs)
drum = [tidy(vsco(f'Snare2-HitSN_v{v}_rr{r}_Sum.wav', 'kit drum'), maxlen=0.45, hpf=80) for v in (3, 5, 7, 9) for r in (1, 2)]
taps = [tidy(vsco(f'Snare2-taps_v{v}_rr{r}_Sum.wav', 'kit tap'), maxlen=0.3, hpf=80) for v in (1, 2, 3, 4) for r in (1, 2)]
rolls = []
for v in (3, 5):
    x = vsco(f'Snare2-rollSN_v{v}_rr1_Sum.wav', 'kit roll'); x = tidy(x, maxlen=1.0, hpf=80)
    for a in (0.0, 0.35):
        seg = x[int(a * SR):int((a + 0.42) * SR)].copy(); f = int(0.006 * SR); seg[:f] *= np.linspace(0, 1, f); g = int(0.06 * SR); seg[-g:] *= np.cos(np.linspace(0, np.pi / 2, g)) ** 2; rolls.append(seg)


def voice(x, pres=0.0, body=0.0, air=0.0):
    """make the step read on a phone: presence (2.8 kHz), body (520 Hz, the lowest a phone plays), air shelf (6 kHz)"""
    y = x
    if pres: y = peaking(y, 2800, pres, 0.7)
    if body: y = peaking(y, 520, body, 0.9)
    if air: y = shelf_hi(y, 6000, air)
    return y


LR = lambda i: 'LR'[i % 2]
grounds = {}
# cobble: a hard heel on setts outdoors: Fantozzi's stone steps (scrape and grit) over a leather boot heel; boot heels with a little grit
cob = [(voice(mix((unit(s), 1.0, 0.0), (unit(boots[i % 4]), 0.55, 0.004)), pres=2), k[0]) for i, (k, s) in enumerate(stoneFZ.items())]
cob += [(voice(mix((unit(b), 1.0, 0), (unit(grit[i % len(grit)]), 0.25, 0.006)), pres=5, body=2, air=2), LR(i)) for i, b in enumerate(boots)]
cob += [(voice(mix((unit(stoneTW), 1.0, 0), (unit(grit[-1]), 0.2, 0.004)), pres=4), 'R'), (voice(mix((unit(stoneFZ['L2']), 0.8, 0), (unit(boots[3]), 0.7, 0.002)), pres=3), 'L')]
grounds['cobble'] = {'cobble': cob, 'run': [(voice(mix((unit(r), 1.0, 0), (unit(stoneFZ[k]), 0.45, 0.003)), pres=4, air=2), k[0]) for r, k in zip(runBoot, list(stoneFZ) * 2)]}
# stone: church or hall floor indoors: clean heel clicks (Kenney's indoor steps, leather boot heels) in a small stone room
st = [(room(voice(unit(s), pres=7, body=3, air=3), seed=i), LR(i)) for i, s in enumerate(kfs)] + [(room(voice(unit(b), pres=7, body=2, air=2), seed=20 + i), LR(i)) for i, b in enumerate(boots[:2])]
grounds['stone'] = {'stone': st, 'run': [(room(voice(unit(r), pres=6, air=3), rt=0.45, seed=40 + i), LR(i)) for i, r in enumerate(runBoot[:8])]}
# wood: a house's floorboards (mikeask, singingmonk02, monte32's leather boot on a wooden floor), EQ-matched; creaks are kit takes laid under some steps
grounds['wood'] = {'wood': [(voice(hp(unit(s), 160), pres=6, body=3), LR(i)) for i, s in enumerate(woodMK + woodFS + boardsFS[:5])]}   # HP 160: the floor's thump is below any phone, and it made the peaks run away
# boards: the Wall's planks and duckboards outdoors: a leather boot on a wooden floor (monte32), TinyWorlds' plank knocks, boot + plank
bd = [(voice(unit(s), pres=6, body=2, air=1), LR(i)) for i, s in enumerate(boardsFS)]
bd += [(voice(mix((unit(boots[i]), 0.8, 0), (unit(woodTW[i % 3]), 0.9, 0.002)), pres=3, body=2), LR(i)) for i in range(3)]
grounds['boards'] = {'boards': bd, 'run': [(voice(mix((unit(r), 0.8, 0), (unit(woodTW[i % 3]), 0.8, 0.002)), pres=4), LR(i)) for i, r in enumerate(runBoot[:8])]}
# gravel: real gravel walks (islandan, Anthousai, Yoyodaman234); runs on gravel (GiocoSound, islandan)
grounds['gravel'] = {'gravel': [(voice(unit(s), pres=2), LR(i)) for i, s in enumerate(gravelFS)], 'run': [(voice(unit(s), pres=2), LR(i)) for i, s in enumerate(gravelRun)]}
# dirt: packed earth (IPaddeh, monte32) and Fantozzi's sand steps over a boot heel
dt = [(lp(voice(unit(s), pres=2, body=4), 6000), LR(i)) for i, s in enumerate(dirtFS)]
dt += [(lp(voice(mix((lp(unit(s), 3500), 0.7, 0), (lp(unit(boots[i % 4]), 3000), 0.8, 0.002)), pres=2, body=5), 6000), k[0]) for i, (k, s) in enumerate(sandFZ.items())]
grounds['dirt'] = {'dirt': dt, 'run': [(voice(mix((lp(unit(r), 4000), 0.8, 0), (lp(unit(dirtFS[i % len(dirtFS)]), 5000), 0.6, 0.003)), pres=3), LR(i)) for i, r in enumerate(runBoot[:8])]}
# grass: Fantozzi's grass/sand steps, softened, with a leaf rustle on some; leather boots darkened into turf
gr = []
for i, (k, s) in enumerate(sandFZ.items()):
    parts = [(lp(unit(s), 5000), 1.0, 0)] + ([(lp(unit(leaves[(i // 2) % 2]), 6000), 0.35, 0.01)] if i % 2 == 0 else [])
    gr.append((voice(mix(*parts), body=2), k[0]))
gr += [(voice(mix((lp(unit(b), 2500), 1.0, 0), (lp(unit(sandFZ['L1' if i % 2 else 'R2']), 5000), 0.45, 0.005), (lp(unit(leaves[i % 2]), 6000), 0.3, 0.02)), pres=3), LR(i)) for i, b in enumerate(boots)]
gr += [(voice(mix((lp(unit(sandFZ[k]), 6000), 0.8, 0), (hp(unit(leaves[i % 2]), 1500), 0.45, 0.02 + 0.01 * i)), air=2), k[0]) for i, k in enumerate(['L2', 'R3', 'L3', 'R1'])]
# and real steps in a grassy forest (KieranKeegan, SoundsForHim jogging)
gr += [(voice(lp(unit(tidy(fsd(i, 'grass'), maxlen=.4)), 7000), pres=2), LR(k)) for k, i in enumerate(('422745', '422739'))]
gr += [(voice(lp(unit(s), 7000), pres=1), LR(i)) for i, s in enumerate(H('395562', 'grass', gap=.3, rel=-22, maxlen=.4, late=-7))]
grounds['grass'] = {'grass': gr}
# mud: a step into wet earth: TinyWorlds' mud step; dirt/sand/boot steps darkened, with a real slime squelch pulling out after them
md = [(voice(mix((unit(mudTW), 1, 0), (lp(unit(slime[0]), 4000), 0.4, 0.05)), pres=2), 'L')]
md += [(voice(mix((lp(unit(s), 2600), 0.8, 0), (unit(boots[i % 4]), 0.35, 0), (lp(unit(slime[1 + i]), 4500), 0.75, 0.03 + 0.01 * (i % 3))), pres=3, body=2), k[0]) for i, (k, s) in enumerate(sandFZ.items())]
md += [(voice(mix((lp(unit(dirtFS[i % len(dirtFS)]), 2200), 0.9, 0), (lp(unit(boots[i % 4]), 1800), 0.5, 0), (lp(unit(slime[8 + i]), 5000), 0.8, 0.02 + 0.015 * i)), pres=4, body=3), 'RL'[i % 2]) for i in range(5)]
md += [(voice(mix((lp(unit(dirtFS[(i + 2) % len(dirtFS)]), 2400), 0.9, 0), (lp(unit(slime[13 + i % 3]), 4500), 0.6, 0.025 + 0.01 * i)), pres=4, body=3), LR(i)) for i in range(5)]
grounds['mud'] = {'mud': md}
# snow: qubodup's wet and dry snow steps, IgnasD's snow walk
grounds['snow'] = {'snow': [(voice(unit(s), pres=1), LR(i)) for i, s in enumerate(wet)] + [(voice(unit(s), pres=4, body=2), LR(i)) for i, s in enumerate(dry)] + [(voice(unit(s)), LR(i)) for i, s in enumerate(igs)]}
# more snow: Corsica_S's steps on snow-covered gravel (the single-event ones)
cs = '42-snow-and-gravel-footsteps'
grounds['snow']['snow'] += [(voice(unit(t), pres=2), LR(i)) for i, t in enumerate(t for t in (tidy(use(cs, f, 'snow'), maxlen=.5) for f in sorted(glob.glob(P(cs, 'x/*/*.flac')))) if single(t))]
# more setts: other pairings of Fantozzi's stone steps and the boot heels
grounds['cobble']['cobble'] += [(voice(mix((unit(stoneFZ[k]), 0.9, 0.0), (unit(boots[(i + 2) % 4]), 0.7, 0.006)), pres=3, air=1), k[0]) for i, k in enumerate(['R2', 'L3', 'R1', 'L1'])]
# every step take is one footfall (stone's room tail is the room, not a second step)
DROPPED = {}
for g, pools in grounds.items():
    for pool in pools:
        keep = [(x, f) for x, f in pools[pool] if g == 'stone' or single(x)]; DROPPED[f'{g}/{pool}'] = len(pools[pool]) - len(keep); pools[pool] = keep
print('dropped (second event inside):', {k: v for k, v in DROPPED.items() if v})

civil = {'heel': [(voice(unit(s), pres=2, air=1), LR(i)) for i, s in enumerate(heels) if single(s)], 'shoe': [(voice(unit(s), pres=4, body=2), LR(i)) for i, s in enumerate(shoes) if single(s)]}
hooves = {'shod': [(voice(unit(h), pres=3, air=2), '') for h in shod if single(h, 0.08)], 'dirt': [(voice(unit(h), pres=3, body=2), '') for h in hoofDirt if single(h, 0.08)],
          'gallop': [(voice(unit(h), pres=3, body=2), '') for h in gallop if single(h, 0.08)], 'herd': [(voice(unit(h), pres=2), '') for h in herd]}

kit = {}
kit['buckle'] = [tidy(use(vh, f'{vhd}/belt-buckle-0{i}.wav', 'kit buckle'), maxlen=0.35) for i in range(1, 6)] + [tidy(use(kn, f'{knd}/beltHandle{i}.ogg', 'kit buckle'), maxlen=0.35) for i in (1, 2)]
kit['leather'] = [tidy(use(vh, f'{vhd}/quiver-leather-squeeze-{i:02d}.wav', 'kit leather'), maxlen=0.35) for i in (2, 5, 8, 11)] + [tidy(use(kn, f'{knd}/clothBelt{n}.ogg', 'kit leather'), maxlen=0.4) for n in ('', '2')]
kit['clink'] = [tidy(use(bm, P(bm, f), 'kit clink'), maxlen=0.3) for f in ('clink1_0.wav', 'clink2.wav', 'clink3.wav')] + [tidy(use(kn, f'{knd}/{n}.ogg', 'kit clink'), maxlen=0.3) for n in ('metalClick', 'metalLatch', 'handleCoins')]
kit['land'] = jumps
kit['creak'] = [tidy(use(kn, f'{knd}/creak{i}.ogg', 'kit creak'), maxlen=0.9, hpf=120) for i in (1, 2, 3)] + creakFS
kit['scuff'] = scuffs
kit['body'] = bodies
kit = {k: [(voice(unit(x), pres=2), '') for x in v] for k, v in kit.items()}
kit['drum'] = [(voice(unit(x), pres=1), '') for x in drum]
kit['tap'] = [(voice(unit(x), pres=1), '') for x in taps]
kit['roll'] = [(voice(unit(x), pres=1), '') for x in rolls]

# ---------------- pack ----------------
os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, '*.mp3')): os.remove(f)
LEVEL = {'buckle': -15, 'leather': -15, 'clink': -16, 'drum': -12, 'tap': -15, 'roll': -14, 'land': -13, 'creak': -16, 'scuff': -15, 'body': -12, 'herd': -16, 'gallop': -13, 'shod': -13, 'dirt': -13}
meta = {'sr': OUT_SR, 'files': {}}
def pack(name, groups):
    """groups: {pool: [(audio, foot)]} -> one sprite; steps.json gets {pool: [[start, dur, foot, ref]]}"""
    pcm = [np.zeros(int(GAP * SR))]; t = GAP; pools = {}
    for pool, takes in groups.items():
        even = name not in ('kit', 'hooves')
        if even:
            # step pools: every take at the same phone-band energy over its first 200 ms (what a listener hears as the step's level),
            # the whole pool lowered together if any take would pass -1 dBFS, so the takes stay level with each other
            # a take that is all peak and no body (a floor knock whose energy sits under a phone's 350 Hz) cannot be levelled with the
            # others without its peak running away: keep the takes whose peak is <= 24 dB over their 200 ms phone level (at least 8)
            crest = [20 * np.log10(np.abs(x).max() / (step_level(x) + 1e-12)) for x, _ in takes]
            order = np.argsort(crest); keep = sorted(set(int(i) for i in order[:8]) | {i for i, c in enumerate(crest) if c <= 24})
            if len(keep) < len(takes): print(f'  {name}/{pool}: crest drop {len(takes) - len(keep)} (max kept {max(crest[i] for i in keep):.1f} dB)')
            takes = [takes[i] for i in keep]
            gains = [10 ** (-22 / 20) / (step_level(x) + 1e-12) for x, _ in takes]
            room_ = min(1.0, min(10 ** (-1 / 20) / (np.abs(x).max() * g + 1e-12) for (x, _), g in zip(takes, gains)))
        for k, (x, foot) in enumerate(takes):
            y = x * gains[k] * room_ if even else norm(x, LEVEL.get(pool, -14))
            # the last word on the edges, after all the EQ: silent in, silent out
            # 10 ms more silence in front: the mp3's pre-echo of the attack falls into silence, not into the take's first sample
            y = np.concatenate([np.zeros(int(0.01 * SR)), y])
            fo = int((0.06 if name == 'hooves' else 0.04) * SR); y[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2; fi = int(0.012 * SR); y[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2
            ref = t + int(np.argmax(np.abs(y) > 0.25 * np.abs(y).max())) / SR   # first loud sample: steps.ts finds it again in the decoded mp3 (encoder delay)
            pools.setdefault(pool, []).append([round(t, 5), round(len(y) / SR, 5), foot, round(ref, 5)])
            pcm += [y, np.zeros(int(GAP * SR))]; t += len(y) / SR + GAP
    a = np.concatenate(pcm).astype(np.float32)
    wav = f'/tmp/stp/{name}.f32'; a.tofile(wav)
    mp3 = os.path.join(OUT, f'{name}.mp3')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', wav, '-c:a', 'libmp3lame', '-b:a', f'{KBPS}k', '-ar', str(OUT_SR), mp3], check=True)
    meta['files'][name] = pools
    print(f'{name:7s} {" ".join(f"{k}:{len(v)}" for k, v in pools.items()):60s} {t:5.1f} s {os.path.getsize(mp3) // 1024:4d} KB')

for g, pools in grounds.items(): pack(g, pools)
pack('civil', civil)
pack('hooves', hooves)
pack('kit', kit)
json.dump(meta, open(os.path.join(OUT, 'steps.json'), 'w'), separators=(',', ':'))

# ---------------- credits ----------------
M = json.load(open(P('meta.json'))); F = json.load(open(f'{FSD}/meta.json'))
src = []
for s, e in sorted(SRC.items()):
    used = ', '.join(sorted(e['used'])); files = sorted(e['files'])
    if s.startswith('fsd:'):
        m = F[s[4:]]; src.append(dict(title=m['title'], author=m['author'], freesound_id=m['freesound_id'], url=m['url'], licence='CC0 1.0', licence_url='https://creativecommons.org/publicdomain/zero/1.0/', via=m['via'], used_in=used))
    elif s == 'vsco':
        src.append(dict(title='VSCO 2 Community Edition (Snare2)', author='Versilian Studios (Sam Gossner)', url='https://github.com/sgossner/VSCO-2-CE', licence='CC0 1.0', licence_url='https://creativecommons.org/publicdomain/zero/1.0/', files_used=files, used_in=used))
    else:
        src.append(dict(title=M[s]['title'], author=M[s]['author'], url=M[s]['url'], licence='CC0 1.0', licence_url='https://creativecommons.org/publicdomain/zero/1.0/', files_used=files, used_in=used))
cred = {'licence_note': 'Every recording below is CC0 1.0. opengameart.org: licence read from each page (tools/audio/steps_fetch.py). Freesound: CC0 rows of FSD50K (licence field per clip) from the huggingface.co mirror (tools/audio/steps_fetch_fsd.py); author and Freesound ID credited. VSCO 2 CE: CC0 (its LICENSE). Edits and layering are own work (tools/audio/steps_build.py).',
        'sources': src}
json.dump(cred, open(os.path.join(OUT, 'credits.json'), 'w'), indent=1)
print('total', sum(os.path.getsize(f) for f in glob.glob(OUT + '/*')) // 1024, 'KB')
