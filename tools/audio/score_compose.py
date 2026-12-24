"""Turnwater's score, composed here and played by real recorded instruments (VSCO 2 CE, CC0) through score_lib.py.
  /tmp/sndqa/venv/bin/python3 tools/audio/score_compose.py VSCO_ROOT OUT_WAV_DIR
Every mood is built from short phrases (4 bars) in one tempo and key, each phrase in several stems (layers the game turns up and down), each
stem in two or three variants (other orchestrations of the same bars). The game (src/audio/score.ts) strings phrases together by their `next`
rules and picks a variant per stem each time, never one it played recently, so a mood does not come round again for minutes.
Each file is one phrase of one stem: its bars, then TAIL s of its own ring-out (the next phrase starts at the bar line, over that tail).
OUT/layout.json says what goes where; OUT/shifts.json how far any recording was moved in pitch (at most 3 semitones).

Themes (general, never a character's): HOME (the town: a D major waltz), MYSTERY (Old Tove: a music box in B minor turning on a raised fourth),
WAR (a D minor call: strings, field drum and brass layer up with danger), NIGHT (a G major lullaby on the upright piano). The kitchen holds a
suspended D pedal with the war call far off. Performance: per-note dynamics shaped over each phrase (rise to its peak, fall at its end),
hairpins on long notes, timing humanised by 8-15 ms, a breath before phrase ends, overlapping solo lines, round-robin samples, one hall."""
import json, os, sys, zlib
import numpy as np, soundfile as sf
from scipy import signal
from score_lib import SR, Lib, hall, midi, INST

PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
CH = {'D': 'D F# A', 'Dm': 'D F A', 'G': 'G B D', 'Gm': 'G Bb D', 'A': 'A C# E', 'A7': 'A C# E G', 'Em': 'E G B', 'Bm': 'B D F#', 'C': 'C E G',
      'F': 'F A C', 'F#': 'F# A# C#', 'Bb': 'Bb D F', 'Am': 'A C E', 'D7': 'D F# A C', 'Dsus2': 'D E A', 'Asus4': 'A D E', 'Bbadd9': 'Bb D F C',
      'Gm/D': 'D G Bb', 'Dmadd9': 'D F A E', 'Bbmaj7': 'Bb D F A', 'Cmaj7': 'C E G B', 'Em7': 'E G B D', 'F#7': 'F# A# C# E'}
TAIL = 1.6


def seed(*k): return zlib.crc32(repr(k).encode()) % 100000


def tones(ch): return [PC[t] for t in CH[ch].split()]


def voice(ch, lo, n):
    ps = tones(ch); out = []; m = lo
    while len(out) < n:
        if m % 12 in ps: out.append(m)
        m += 1
    return out


def root(ch, lo):
    r = tones(ch)[0]; m = lo
    while m % 12 != r: m += 1
    return m


def ties(chords):
    """[(chord, start_index, length)] with repeated chords held as one"""
    out = []
    for i, c in enumerate(chords):
        if out and out[-1][0] == c: out[-1][2] += 1
        else: out.append([c, i, 1])
    return out


class Stem:
    def __init__(s, lib, bars, bpm, meter, seed, tail=TAIL):
        s.lib, s.beat, s.meter = lib, 60.0 / bpm, meter; s.L = bars * meter * s.beat; n = int(round((s.L + tail + 0.6) * SR)); s.tail = tail
        s.dry = np.zeros(n, np.float32); s.wet = np.zeros(n, np.float32); s.rng = np.random.default_rng(seed)

    def t(s, bar, beat=0.0): return ((bar - 1) * s.meter + beat) * s.beat

    def add(s, inst, note, t, dur, vel, gain=1.0, send=0.25, rel=0.3, att=0.0, hum=0.008, swell=None):
        t = max(0.0, t + s.rng.normal(0, hum)); vel = float(np.clip(vel * (1 + s.rng.normal(0, 0.04)), 0.02, 1))
        if swell is None: swell = 0.22 if (dur and dur > 1.1 and INST.get(inst, ('', 'hit'))[1] == 'sus') else 0.0
        y = s.lib.note(inst, midi(note) if isinstance(note, str) else note, dur, vel, rel, att, swell) * gain; i = int(t * SR); j = min(len(s.dry), i + len(y))
        s.dry[i:j] += y[:j - i] * (1 - send * 0.5); s.wet[i:j] += y[:j - i] * send

    def phrase(s, inst, text, bar=1, vel=(0.35, 0.6, 0.4), legato=1.0, hum=0.013, breath=True, **kw):
        """a sung line: 'D5:1.5 F#5:.5 r:1 | ...' (beats). Dynamics rise to vel[1] at 60 % of the phrase and fall to vel[2]; bar downbeats lean
        a little; '>' accents; the last note comes a breath late and lasts longer; legato > 1 lets notes overlap (no gap between bows)"""
        toks = []; b = 0.0; d = 1.0
        for tok in text.replace('|', ' ').split():
            acc = tok.startswith('>'); tok = tok.lstrip('>')
            if ':' in tok: tok, ds = tok.split(':'); d = float(ds)
            toks.append((b, d, tok, acc)); b += d
        idx = [k for k, x in enumerate(toks) if x[2] != 'r']; tot = max(1e-6, b)
        for k, (b0, d, tok, acc) in enumerate(toks):
            if tok == 'r': continue
            x = b0 / tot; v = vel[0] + (vel[1] - vel[0]) * min(1, x / 0.6) if x < 0.6 else vel[1] + (vel[2] - vel[1]) * (x - 0.6) / 0.4
            if abs((b0 / s.meter) % 1) < 1e-6: v += 0.04
            if acc: v += 0.15
            last = breath and k == idx[-1]; late = (0.045 if last else 0.02 if (breath and len(idx) > 1 and k == idx[-2]) else 0)
            dur = d * s.beat * legato * (1.15 if last else 1)
            for n in tok.split('+'): s.add(inst, n, s.t(bar, b0) + late, dur, min(1, v), hum=hum, **kw)

    def drum(s, inst, pat, bar, vel=0.5, steps=16, **kw):
        st = s.meter * s.beat / steps
        for k, c in enumerate(pat):
            if c in 'Xxg': s.add(inst, 0, s.t(bar) + k * st, None, {'X': min(1, vel + .3), 'x': vel, 'g': vel * .45}[c], hum=0.004, **kw)

    def render(s, rt=2.0, hp=32):
        y = s.dry + signal.fftconvolve(s.wet, hall(rt))[:len(s.dry)].astype(np.float32)
        y = signal.sosfilt(signal.butter(2, hp, 'highpass', fs=SR, output='sos'), y).astype(np.float32)
        n = int(round((s.L + s.tail) * SR)); y = y[:n]; f = int(0.6 * SR); y[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
        a = int(0.0015 * SR); y[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2  # a note on the bar line rises from zero
        return y


OUT = {}   # file name -> audio
LAYOUT = {}


def put(group, sec, stem, var, y):
    name = f'{group}_{sec}_{stem}{var}'; OUT[name] = y
    S = LAYOUT[group]['sections'][sec]; S['stems'].setdefault(stem, []); S['stems'][stem].append(name + '.mp3')


def group(name, bpm, meter, bars, sections, first, rest=()):
    LAYOUT[name] = {'bpm': bpm, 'meter': meter, 'bar': round(60 / bpm * meter, 6), 'tail': TAIL, 'first': first, 'rest': list(rest),
                    'sections': {k: {'len': round(bars * meter * 60 / bpm, 6), 'next': nx, 'stems': {}} for k, nx in sections.items()}}


# ------------------------------------------------------------------ HOME (calm): D major waltz, 3/4, 72 bpm, 4-bar phrases (10 s)
HOME_H = {'ta': ['D', 'A', 'G', 'D'], 'tb': ['Em', 'Bm', 'A', 'D'], 'ba': ['G', 'D', 'Em', 'A'], 'bb': ['Bm', 'G', 'A7', 'D']}
HOME_TOP = {  # the HOME theme (ta, tb) and its bridge (ba, bb): variant 1, variant 2
    'ta': [('cl', 'F#4:1 A4:1 D5:1 | C#5:1.5 B4:.5 A4:1 | B4:1 G4:1 B4:1 | A4:3', (.3, .5, .32)), ('solo_vln', 'A4:1 D5:1 F#5:1 | E5:1.5 D5:.5 C#5:1 | D5:1 B4:1 G5:1 | F#5:3', (.28, .45, .3))],
    'tb': [('cl', 'G4:1 B4:1 E5:1 | D5:1.5 C#5:.5 B4:1 | A4:1 C#5:1 E5:1 | D5:3', (.32, .5, .28)), ('solo_vln', 'E5:1 G5:1 B5:1 | A5:1.5 G5:.5 F#5:1 | E5:1 G5:1 C#5:1 | D5:3', (.3, .48, .28))],
    'ba': [('fl', 'B4:2 A4:1 | A4:1 F#4:1 D5:1 | G4:2 B4:1 | C#5:3', (.3, .45, .3)), ('ob', 'D5:2 C#5:1 | D5:1 A4:1 F#4:1 | B4:2 E5:1 | E5:1.5 D5:.5 C#5:1', (.28, .45, .3))],
    'bb': [('fl', 'D5:1 F#5:1 D5:1 | B4:2 G4:1 | A4:1 C#5:1 E5:1 | D5:3', (.32, .48, .26)), ('ob', 'F#5:2 D5:1 | D5:1 B4:1 G4:1 | E5:1 C#5:1 A4:1 | A4:1 F#4:2', (.3, .45, .26))],
}


def home(lib):
    group('home', 72, 3, 4, {'ta': ['tb'], 'tb': ['ta', 'ba', 'bb'], 'ba': ['bb'], 'bb': ['ta', 'ba']}, 'ta', rest=['bed', 'top'])
    for sec, H in HOME_H.items():
        for v in (1, 2):  # bed: 1 a harp waltz over held violas and celli, 2 a rising harp arpeggio, pizzicato bass, violins held high
            s = Stem(lib, 4, 72, 3, seed=seed(sec, v) + 11)
            for b, ch in enumerate(H, 1):
                r = root(ch, 38); up = voice(ch, 57, 3)
                if v == 1:
                    s.add('harp', r, s.t(b), None, .45, gain=.85, send=.3); [s.add('harp', p, s.t(b, 1 + (k % 2)), None, .3 + .03 * (k % 2), gain=.55, send=.3) for k, p in enumerate(up[:2] + up[1:3])]
                else:
                    for k, p in enumerate([r] + voice(ch, r + 7, 5)): s.add('harp', p, s.t(b, k * .5), None, .4 if k else .5, gain=.7, send=.3, hum=.006)
                    s.add('cb_pizz', r - 12 if r - 12 >= 28 else r, s.t(b), None, .4, gain=.6, send=.2)
            for ch, b0, n in ties(H):
                d = 3 * n * s.beat
                if v == 1:
                    for p in voice(ch, 52, 3): s.add('vla', p, s.t(b0 + 1), d, .2, gain=.36, send=.35, rel=.7, att=.35)
                    s.add('vc', root(ch, 43), s.t(b0 + 1), d, .22, gain=.38, send=.3, rel=.7, att=.3)
                else:
                    for p in voice(ch, 66, 2): s.add('vln', p, s.t(b0 + 1), d, .16, gain=.26, send=.4, rel=.7, att=.5)
                    s.add('vla', root(ch, 50), s.t(b0 + 1), d, .18, gain=.3, send=.35, rel=.7, att=.4)
            put('home', sec, 'bed', v, s.render(rt=2.2))
        for v, (inst, text, vel) in enumerate(HOME_TOP[sec], 1):
            s = Stem(lib, 4, 72, 3, seed=seed(sec, 't', v) + 17); s.phrase(inst, text, vel=vel, gain=.9 if inst != 'solo_vln' else .75, send=.33, rel=.35, legato=1.05)
            if sec in ('tb', 'bb') and v == 1: s.phrase('vla', {'tb': 'B3:3 | F#3:3 | E3:3 | F#3:3', 'bb': 'D4:3 | D4:3 | C#4:3 | D4:3'}[sec], vel=(.16, .22, .16), gain=.35, send=.35, rel=.6, legato=1.02)
            put('home', sec, 'top', v, s.render(rt=2.2))


# ------------------------------------------------------------------ MYSTERY (Old Tove): B minor, 3/4, 66 bpm, 4-bar phrases
MYS_H = {'ma': ['Bm', 'G', 'Em', 'F#'], 'mb': ['G', 'Em', 'C', 'F#'], 'mc': ['Em', 'Bm', 'C', 'F#7']}
MYS_BOX = {'ma': 'F#6:1 B6:1 C#7:.5 D7:.5 | B6:2 G6:1 | E6:1 G6:1 B6:.5 A#6:.5 | C#7:2 F#6:1',
           'mb': 'G6:1 B6:1 D7:.5 E7:.5 | B6:2 G6:1 | E6:1 G6:1 C7:.5 B6:.5 | A#6:2 C#7:1',
           'mc': 'E6:1 G6:1 B6:1 | D7:1.5 C#7:.5 B6:1 | C7:1 G6:1 E6:1 | A#6:1 C#7:1 E7:1'}
MYS_VOICE = {'ma': [('cl', 'B3:3 | D4:2 B3:1 | G3:3 | A#3:3', (.22, .32, .2)), ('fl', 'D5:2 C#5:1 | B4:3 | G4:1.5 A#4:1.5 | C#5:3', (.22, .3, .2))],
             'mb': [('cl', 'D4:2 B3:1 | G3:3 | E4:2 C4:1 | C#4:3', (.22, .32, .2)), ('fl', 'B4:2 D5:1 | E5:3 | E5:1 D5:1 C5:1 | A#4:3', (.22, .3, .2))],
             'mc': [('cl', 'G3:3 | F#3:3 | E3:1.5 G3:1.5 | A#3:3', (.22, .32, .2)), ('fl', 'G4:2 B4:1 | F#4:3 | G4:1 C5:1 E5:1 | C#5:3', (.22, .3, .2))]}


def mystery(lib):
    group('mystery', 66, 3, 4, {'ma': ['mb', 'mc'], 'mb': ['ma', 'mc'], 'mc': ['ma', 'mb']}, 'ma', rest=['box', 'voice'])
    for sec, H in MYS_H.items():
        for v in (1, 2):  # box: 1 the music box over low harp and a viola tremolo, 2 high harp turning the same figure, pizzicato, held viola
            s = Stem(lib, 4, 66, 3, seed=seed(sec, v) + 31)
            for b, ch in enumerate(H, 1): s.add('harp', root(ch, 38), s.t(b), None, .4, gain=.8, send=.4)
            if v == 1:
                s.phrase('glock', MYS_BOX[sec], vel=(.35, .45, .35), gain=.55, send=.45, hum=.01, breath=False)
                for ch, b0, n in ties(H): [s.add('vla_trem', p, s.t(b0 + 1), 3 * n * s.beat, .14, gain=.3, send=.4, rel=.6, att=.6) for p in voice(ch, 57, 2)]
            else:
                s.phrase('harp', ' '.join(t.replace('6:', '5:').replace('7:', '6:') for t in MYS_BOX[sec].split()), vel=(.35, .45, .35), gain=.6, send=.45, hum=.01, breath=False)
                for b, ch in enumerate(H, 1): s.add('vla_pizz', voice(ch, 55, 1)[0], s.t(b, 1), None, .3, gain=.4, send=.35); s.add('vc_pizz', root(ch, 43), s.t(b, 2), None, .3, gain=.4, send=.35)
                s.add('glock', 'F#6' if sec != 'mb' else 'G6', s.t(4, 2), None, .35, gain=.45, send=.5)
                for ch, b0, n in ties(H): s.add('vla', voice(ch, 59, 1)[0], s.t(b0 + 1), 3 * n * s.beat, .14, gain=.28, send=.4, rel=.6, att=.6)
            put('mystery', sec, 'box', v, s.render(rt=2.6))
        for v, (inst, text, vel) in enumerate(MYS_VOICE[sec], 1):
            s = Stem(lib, 4, 66, 3, seed=seed(sec, 'v', v) + 37); s.phrase(inst, text, vel=vel, gain=.8, send=.42, rel=.5, legato=1.05); put('mystery', sec, 'voice', v, s.render(rt=2.6))


# ------------------------------------------------------------------ NIGHT (evening): G major lullaby, 3/4, 60 bpm, 4-bar phrases (12 s)
EVE_H = {'va': ['G', 'G', 'C', 'G'], 'vb': ['D', 'D', 'Am', 'D'], 'vc': ['Am', 'D', 'G', 'G']}
EVE_MEL = {'va': 'B4:2 A4:1 | G4:2 D4:1 | E4:1 G4:1 C5:1 | B4:3', 'vb': 'A4:2 G4:1 | F#4:1 A4:1 D5:1 | C5:2 B4:1 | A4:3', 'vc': 'C5:1 B4:1 A4:1 | G4:1 E4:1 F#4:1 | G4:3 | r:2 D4:1'}


def night(lib):
    group('evening', 60, 3, 4, {'va': ['vb', 'vc'], 'vb': ['va', 'vc'], 'vc': ['va', 'vb']}, 'va', rest=['bed', 'top'])
    for sec, H in EVE_H.items():
        for v in (1, 2):  # bed: 1 the piano's left hand alone, 2 the left hand with a held cello and a soft harp on the bar lines
            s = Stem(lib, 4, 60, 3, seed=seed(sec, v) + 41)
            for b, ch in enumerate(H, 1):
                r = root(ch, 43); hi = voice(ch, r + 7, 2); lean = .03 * (b == 1 or b == 3)
                s.add('piano', r, s.t(b, 0), 2.9, .3 + lean, gain=.8, send=.3, rel=.8, hum=.012); s.add('piano', hi[0], s.t(b, 1), 1.9, .22, gain=.6, send=.3, rel=.8, hum=.012); s.add('piano', hi[1], s.t(b, 2), 1.0, .2, gain=.55, send=.3, rel=.8, hum=.012)
            if v == 2:
                for ch, b0, n in ties(H): s.add('vc', root(ch, 43), s.t(b0 + 1), 3 * n * s.beat, .16, gain=.36, send=.35, rel=.9, att=.8)
                for b, ch in enumerate(H, 1): s.add('harp', voice(ch, 62, 1)[0], s.t(b), None, .3, gain=.35, send=.4)
            put('evening', sec, 'bed', v, s.render(rt=2.4))
        for v, (inst, g) in enumerate([('piano', .9), ('fl', .55)], 1):
            s = Stem(lib, 4, 60, 3, seed=seed(sec, 'm', v) + 47)
            s.phrase(inst, EVE_MEL[sec], vel=(.3, .42, .3) if inst == 'piano' else (.2, .3, .2), gain=g, send=.32, rel=.9 if inst == 'piano' else .5, legato=1.0 if inst == 'piano' else 1.05, hum=.015)
            put('evening', sec, 'top', v, s.render(rt=2.4))


# ------------------------------------------------------------------ KITCHEN: suspended over a D pedal, 60 bpm 4/4, one 12-bar scene (48 s)
def kitchen(lib):
    group('kitchen', 60, 4, 12, {'k': ['k']}, 'k')
    s = Stem(lib, 12, 60, 4, seed=5)
    H = ['Dsus2', 'Dsus2', 'Bbadd9', 'Bbadd9', 'Gm/D', 'Gm/D', 'Asus4', 'Asus4', 'Dmadd9', 'Dmadd9', 'Bbmaj7', 'Asus4']
    for b in range(1, 13, 2): s.add('cb', 'D2', s.t(b), 8.0, .2, gain=.55, send=.3, rel=1.0, att=1.2)
    for ch, b0, n in ties(H): [s.add('vla', p, s.t(b0 + 1), 4.0 * n, .16, gain=.36, send=.45, rel=1.2, att=1.5) for p in voice(ch, 55, 3)]
    for b in range(1, 13): s.add('piano', 'D3' if b % 4 == 1 else 'A2', s.t(b), 3.0, .2 + .02 * (b % 3), gain=.55, send=.4, rel=1.5, hum=.015)
    s.phrase('vln_trem', 'E5+A5:8 | F5+A5:8 | D5+G5:8 | E5+A5:8 | E5+A5:8 | E5+A5:8', vel=(.07, .1, .07), gain=.14, send=.5, rel=1.5, att=2.0, breath=False)
    s.phrase('piano', 'r:2.5 A5:1.5 r:4 | r:1 E6:3 r:4 | r:3 D6:1 r:4 | r:2 C6:2 r:4 | r:1.5 E6:2.5 r:4 | r:2 A5:2 r:4', vel=(.13, .17, .13), gain=.45, send=.55, rel=2.0, breath=False, hum=.02)
    s.phrase('hn_mute', 'D3:1.5 D3:.5 A3:2 | F3:4', bar=7, vel=(.14, .18, .12), gain=.42, send=.55, rel=.8)  # the war call, far away
    s.phrase('solo_vln', 'E6:8 | D6:8', bar=9, vel=(.13, .17, .12), gain=.25, send=.55, rel=1.5, att=2.0)
    for b in (5, 11): s.add('timp_roll', 'D2', s.t(b, 1), 6.0, .3, gain=.35, send=.4, rel=1.5, att=4.5)
    put('kitchen', 'k', 'kitchen', 1, s.render(rt=2.6))


# ------------------------------------------------------------------ WAR (tension + battle): D minor 4/4, 96 bpm, 4-bar phrases (10 s), three stems
WAR_H = {'p1a': ['Dm', 'Dm', 'Gm', 'A'], 'p1b': ['Dm', 'F', 'Gm|A', 'Dm'], 'p2a': ['F', 'F', 'C', 'A'], 'p2b': ['Bb', 'Dm', 'Gm|A', 'A']}
WAR_CALL = {'p1a': 'D:1.5 D:.5 A:2 | F:1 G:1 A:2 | Bb:1.5 A:.5 G:1 F:1 | E:4', 'p1b': 'D:1.5 D:.5 A:2 | C+:1 Bb:1 A:2 | G:1 F:1 E:1 G:1 | D:4',
            'p2a': 'F:1.5 F:.5 C+:2 | A:1 Bb:1 C+:2 | E:1.5 D+:.5 C+:1 G:1 | C#+:4', 'p2b': 'D+:1.5 C+:.5 Bb:1 F:1 | A:2 F:1 D:1 | G:1 Bb:1 A:1 E:1 | A:4'}
WAR_COUNTER = {'p1a': 'A3:4 | A3:4 | Bb3:4 | A3:4', 'p1b': 'A3:4 | A3:4 | Bb3:2 A3:2 | A3:4', 'p2a': 'A3:4 | A3:4 | G3:4 | A3:4', 'p2b': 'Bb3:4 | A3:4 | Bb3:2 A3:2 | A3:4'}


def octave(text, o):
    """the call written without octaves ('C+' = the C above the D it starts on): D..B in octave o, C/C#/'+' one higher"""
    out = []
    for t in text.split():
        if t == '|': out.append(t); continue
        n, d = t.split(':'); up = n.endswith('+'); n = n.rstrip('+'); oo = o + (1 if (up or PC[n] < 2) else 0)
        out.append(f'{n}{oo}:{d}')
    return ' '.join(out)


def halves(ch): return ch.split('|') if '|' in ch else [ch, ch]


def war(lib):
    group('war', 96, 4, 4, {'p1a': ['p1b'], 'p1b': ['p2a'], 'p2a': ['p2b'], 'p2b': ['p1a']}, 'p1a')
    P = {'a': 'X...x.x.X...x.x.', 'b': 'X..gx.x.X.gxx.xx', 'c': 'X.xxX.x.X.xxX.xg', 'd': 'X...X...X.x.x.x.', 'f': 'X.x.x.xxxxxxXXXX', 'e': 'X.gxX.gxX.gxXxxx'}
    for sec, H in WAR_H.items():
        half = [c for ch in H for c in halves(ch)]  # two chords a bar
        # LOW (always): the bed, voiced in the middle where a phone speaker plays it; held across repeated chords; steady, no climax
        for v in (1, 2, 3):
            s = Stem(lib, 4, 96, 4, seed=seed(sec, 'low', v) + 51)
            for ch, h0, n in ties(half):
                t0 = h0 * 2 * s.beat; d = 2 * n * s.beat
                if v == 1:
                    for p in voice(ch, 57, 3): s.add('vla', p, t0, d, .3, gain=.4, send=.3, rel=.3, att=.08, swell=.12)
                    s.add('vln', voice(ch, 67, 1)[0], t0, d, .25, gain=.3, send=.35, rel=.3, att=.1, swell=.12); s.add('vc', root(ch, 45), t0, d, .3, gain=.42, send=.3, rel=.3, swell=.1)
                elif v == 2:
                    for p in voice(ch, 55, 2): s.add('vla_trem', p, t0, d, .32, gain=.42, send=.3, rel=.25, swell=.1)
                    for p in voice(ch, 64, 2): s.add('vln_trem', p, t0, d, .22, gain=.26, send=.35, rel=.25, swell=.1)
                    s.add('vc_trem', root(ch, 45), t0, d, .32, gain=.42, send=.3, rel=.25)
                else:  # the woodwind choir with the celli: another colour for the same bars
                    for k, p in enumerate(voice(ch, 58, 3)): s.add(['cl', 'cl', 'ob'][k], p, t0, d, .3, gain=.42, send=.32, rel=.3, att=.06, swell=.12)
                    s.add('bsn', root(ch, 45), t0, d, .32, gain=.4, send=.3, rel=.3, swell=.1); s.add('vc', root(ch, 45), t0, d, .26, gain=.3, send=.3, rel=.3)
                s.add('cb', root(ch, 33) if root(ch, 33) >= 34 else root(ch, 33) + 12, t0, d, .26, gain=.4, send=.25, rel=.3)
            put('war', sec, 'low', v, s.render())
        # DRIVE (from danger 0.1): the spiccato ostinato, the field snare, the bass drum, timpani on the changes; fills at the phrase ends
        for v in (1, 2):
            s = Stem(lib, 4, 96, 4, seed=seed(sec, 'drive', v) + 61)
            for b, ch in enumerate(H, 1):
                fig = (['R R 5 R 3 R 5 R', 'R 5 8 5 R 5 8 5'] if sec.endswith('a') else ['R R 8 R 5 R 3 5', 'R 8 R 8 5 8 3 8'])[v - 1]
                for k, tok in enumerate(fig.split()):
                    c = halves(ch)[k // 4]; off = {'R': 0, '5': 7, '3': (tones(c)[1] - tones(c)[0]) % 12, '8': 12}[tok]
                    s.add('vla_spic', root(c, 50) + off, s.t(b, k * .5), None, (.6 if k in (0, 4) else .42), gain=.5, send=.2, hum=.004)
                    s.add('vc_spic', root(c, 38) + off, s.t(b, k * .5), None, (.55 if k in (0, 4) else .38), gain=.45, send=.2, hum=.004)
                pat = ('ab' if v == 1 else 'cd')[(b - 1) % 2] if b < 4 else ('f' if sec.endswith('b') else 'e')
                s.drum('snare', P[pat], b, .48, gain=.6, send=.28)
                s.drum('bd', 'X.......x.......', b, .5, gain=.6, send=.25)
                s.add('timp', root(halves(ch)[0], 33), s.t(b), None, .5, gain=.55, send=.3)
                if '|' in ch: s.add('timp', root(halves(ch)[1], 33), s.t(b, 2), None, .45, gain=.5, send=.3)
            put('war', sec, 'drive', v, s.render(rt=1.8))
        # BRASS (from danger 0.3): the WAR call. 1: horns in their middle (D3-E4) over trombones; 2: trumpets above (D4-E5) with a horn counterline
        for v in (1, 2):
            s = Stem(lib, 4, 96, 4, seed=seed(sec, 'brass', v) + 71)
            if v == 1: s.phrase('hn', octave(WAR_CALL[sec], 3), vel=(.5, .68, .5), gain=.75, send=.32, rel=.3, legato=1.02, hum=.012)
            else:
                s.phrase('tpt', octave(WAR_CALL[sec], 4), vel=(.45, .62, .48), gain=.5, send=.35, rel=.3, legato=1.02, hum=.012)
                s.phrase('hn', WAR_COUNTER[sec], vel=(.35, .45, .35), gain=.5, send=.32, rel=.3, legato=1.02)
            for b, ch in enumerate(H, 1):
                for h, c in enumerate(halves(ch)):
                    if h == 1 and '|' not in ch: continue
                    dd = (2 if '|' in ch else 4) * s.beat
                    if v == 1: [s.add('tbn', p, s.t(b, 2 * h), dd, .32, gain=.3, send=.3, rel=.3) for p in voice(c, 50, 2)]
                    else: [s.add('tbn_stac', p, s.t(b, 2 * h + st), None, .5, gain=.32, send=.3) for st in (0, 1.5) for p in voice(c, 50, 2)]
                    s.add('tuba', root(c, 34), s.t(b, 2 * h), dd * .9, .42, gain=.5, send=.25, rel=.25)
            put('war', sec, 'brass', v, s.render())


# ------------------------------------------------------------------ stingers, and the hit that opens a fight
def stingers(lib):
    S = {}
    w = Stem(lib, 1, 96, 4, seed=41, tail=6.5)  # a win: snare roll and timpani, the call turned major, the band on D
    w.add('snare_roll', 0, 0.0, 1.2, .5, gain=.4, send=.3, rel=.05, att=.4); w.add('timp_roll', 'A1', 0.0, 1.2, .5, gain=.5, send=.3, rel=.05, att=.6)
    w.phrase('tpt', 'A4:.5 D5:.5 F#5:1 A5:4', vel=(.55, .7, .65), gain=.5, send=.35, rel=1.2, breath=False); w.phrase('hn', 'A2:.5 D3:.5 F#3:1 A3:4', vel=(.55, .68, .62), gain=.6, send=.35, rel=1.2, breath=False)
    t = w.t(1, 2)
    for p in voice('D', 50, 3): w.add('tbn', p, t, 2.4, .55, gain=.4, send=.35, rel=1.2)
    w.add('tuba', 'D2', t, 2.4, .5, gain=.5, send=.3, rel=1.2); w.add('timp', 'D2', t, None, .8, gain=.9, send=.35); w.add('cym', 0, t, None, .6, gain=.45, send=.4); w.add('bd', 0, t, None, .7, gain=.7, send=.3)
    for p in voice('D', 62, 4): w.add('vln_trem', p, t, 2.4, .4, gain=.3, send=.4, rel=1.2)
    for p in (50, 57, 62): w.add('vla_trem', p, t, 2.4, .4, gain=.35, send=.35, rel=1.2)
    S['win'] = w.render(rt=2.2)
    l = Stem(lib, 2, 60, 4, seed=43, tail=3.0)  # a loss: the call falls over low strings sinking to D minor, a soft timpani roll
    for k, ch in enumerate(['Dm', 'Bb', 'Gm/D', 'Dm']):
        d = 2.0 if k < 3 else 4.5
        for p in voice(ch, 50, 3): l.add('vla', p, 2.0 * k, d, .25, gain=.42, send=.4, rel=1.5 if k == 3 else .4, att=.3)
        l.add('vc', root(ch, 38), 2.0 * k, d, .25, gain=.45, send=.35, rel=1.5 if k == 3 else .4, att=.3)
    l.phrase('hn', 'A3:2 G3:1 F3:1 | E3:2 D3:4', vel=(.42, .45, .3), gain=.6, send=.45, rel=1.5)
    l.add('timp_roll', 'D2', 0.2, 6.0, .3, gain=.4, send=.35, rel=2.0, att=1.0)
    S['loss'] = l.render(rt=2.6)
    h = Stem(lib, 1, 96, 4, seed=45, tail=0.4)  # the hit: the band strikes D minor as a fight opens
    for p in voice('Dm', 50, 3): h.add('tbn_stac', p, 0.0, None, .8, gain=.5, send=.3)
    for p in voice('Dm', 62, 3): h.add('tpt_stac', p, 0.0, None, .7, gain=.4, send=.3)
    for p in voice('Dm', 57, 3): h.add('vla_spic', p, 0.0, None, .8, gain=.5, send=.3)
    h.add('timp', 'D2', 0.0, None, .9, gain=.9, send=.35); h.add('bd', 0, 0.0, None, .8, gain=.7, send=.3); h.add('cym', 0, 0.0, None, .7, gain=.5, send=.4); h.add('tuba_stac', 'D2', 0.0, None, .8, gain=.6, send=.3)
    S['hit'] = h.render(rt=2.0)
    for k, y in S.items(): OUT[k] = y
    LAYOUT['_stingers'] = {k: round(len(y) / SR, 4) for k, y in S.items()}


PIECES = {'home': home, 'mystery': mystery, 'evening': night, 'kitchen': kitchen, 'war': war, 'stingers': stingers}

if __name__ == '__main__':
    root_, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); lib = Lib(root_)
    for f in PIECES.values(): f(lib)
    for name, y in OUT.items(): sf.write(f'{out}/{name}.wav', y.astype(np.float32), SR, subtype='FLOAT')
    json.dump(LAYOUT, open(f'{out}/layout.json', 'w'), indent=1); json.dump(lib.shifts, open(f'{out}/shifts.json', 'w'), indent=1)
    json.dump(sorted(lib.used), open(f'{out}/samples_used.json', 'w'), indent=0)
    print(len(OUT), 'files', round(sum(len(y) for y in OUT.values()) / SR, 1), 's; largest pitch shift', max(lib.shifts.values()), max(lib.shifts, key=lib.shifts.get))
