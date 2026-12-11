"""Original music for in-world players (gramophone, radio, later the score): our own melodies, made from a seed by
rules (phrase form AABA, motif + development, chord tones on strong beats, passing tones between), never from an
existing tune. Rendered with FluidSynth + FluidR3_GM (MIT licence, apt fluid-soundfont-gm), then given the sound of the
thing that plays it (sound/players.py). Every piece gets a melody fingerprint (interval sequence) logged in
music_log.json so no two pieces share a theme.

  python compose.py STYLE SEED OUT.wav     STYLE = waltz | swing
"""
import json, os, subprocess, sys, tempfile
import numpy as np, mido

SF2 = os.environ.get('SF2', '/usr/share/sounds/sf2/FluidR3_GM.sf2')
MAJOR = [0, 2, 4, 5, 7, 9, 11]
PROG = {  # functional progressions per 8 bars (degrees, 0 = I); B sections move to IV / relative minor
 'A': [[0, 0, 3, 4, 0, 5, 1, 4], [0, 5, 1, 4, 0, 5, 1, 4], [0, 3, 0, 4, 2, 5, 1, 4]],
 'A2': [[0, 0, 3, 4, 0, 5, 4, 0], [0, 5, 1, 4, 0, 3, 4, 0]],
 'B': [[3, 3, 0, 0, 1, 1, 4, 4], [5, 5, 2, 2, 3, 3, 4, 4], [3, 2, 1, 4, 3, 2, 1, 4]],
}
def triad(key, deg, octave=4):
  return [12 * octave + key + MAJOR[(deg + k) % 7] + 12 * ((deg + k) // 7) for k in (0, 2, 4)]
def scale_notes(key, lo, hi): return [n for n in range(lo, hi + 1) if (n - key) % 12 in MAJOR]

class Song:
  def __init__(s, seed, bpm, beats):
    s.rng = np.random.default_rng(seed); s.bpm = bpm; s.beats = beats; s.ev = []  # (time_beats, ch, note, vel, dur_beats)
  def note(s, t, ch, n, v, d): s.ev.append((t, ch, int(n), int(np.clip(v, 1, 127)), d))
  def write(s, path, programs, swing=0.0):
    mid = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mid.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(s.bpm)))
    for ch, pg in programs.items():
      if ch != 9: tr.append(mido.Message('program_change', channel=ch, program=pg, time=0))
      tr.append(mido.Message('control_change', channel=ch, control=91, value=40, time=0))  # reverb send
    msgs = []
    for t, ch, n, v, d in s.ev:
      if swing and (t * 2) % 2 == 1: t += swing / 2  # off-beat eighths late = swing
      j = s.rng.normal(0, 0.012); msgs.append((max(0, t + j), 1, ch, n, v)); msgs.append((max(0, t + j) + d * 0.92, 0, ch, n, 0))
    msgs.sort(key=lambda m: (m[0], m[1])); last = 0
    for t, on, ch, n, v in msgs:
      tk = int(round(t * 480)); tr.append(mido.Message('note_on' if on else 'note_off', channel=ch, note=n, velocity=v, time=tk - last)); last = tk
    mid.save(path)

def melody(song, key, chords, start, beats, lo, hi, motif=None):
  """one 8-bar phrase over chords; returns (notes, motif rhythm). Strong beats take chord tones, others step."""
  rng = song.rng; sc = scale_notes(key, lo, hi)
  if motif is None:  # one-bar rhythm motif, in beats
    pats = [[1, 1, 1], [2, 1], [1.5, 0.5, 1], [0.5, 0.5, 1, 1], [1, 0.5, 0.5, 1]] if beats == 3 else \
           [[1, 1, 1, 1], [1.5, 0.5, 1, 1], [0.5, 0.5, 1, 2], [1, 0.5, 0.5, 1.5, 0.5], [2, 1, 1]]
    motif = pats[rng.integers(len(pats))]
  out = []; cur = sc[len(sc) // 2]; t = start
  for b, deg in enumerate(chords):
    ct = [n for n in sc if (n - key) % 12 in [(MAJOR[(deg + k) % 7]) % 12 for k in (0, 2, 4)]]
    rhythm = motif if b % 4 != 3 else ([beats] if b == 7 else motif[:max(1, len(motif) - 1)] + [sum(motif[len(motif) - 1:])])
    pos = 0.0
    for k, d in enumerate(rhythm):
      strong = pos == 0 or (beats == 4 and pos == 2)
      arch = np.sin(np.pi * (b * beats + pos) / (8 * beats))  # phrase rises then falls
      target = lo + (hi - lo) * (0.35 + 0.4 * arch)
      if strong: cand = sorted(ct, key=lambda n: abs(n - cur) + 0.3 * abs(n - target) + rng.uniform(0, 2))
      else:
        i = sc.index(min(sc, key=lambda n: abs(n - cur))); step = rng.choice([-1, 1, 1, -2, 2]) if rng.random() < 0.85 else rng.choice([-3, 3])
        cand = [sc[int(np.clip(i + step, 0, len(sc) - 1))]]
      cur = cand[0]; out.append((t + pos, cur, d)); pos += d
    t += beats
  return out, motif

def compose(style, seed):
  rng = np.random.default_rng(seed); key = int(rng.integers(0, 12)) - 12 * (rng.integers(0, 12) > 7)
  if style == 'waltz':
    s = Song(seed, int(rng.integers(132, 160)), 3); progs = {0: 0, 1: 40, 2: 32}  # piano, violin, (cello-ish bass via 32)
  else:
    s = Song(seed, int(rng.integers(112, 136)), 4); progs = {0: 0, 1: 71, 2: 32, 9: 0}  # piano comp, clarinet, upright bass, kit
  form = ['A', 'A2', 'B', 'A2']; t = 0.0; motif = None; mel_log = []; A_mel = None
  for sec in form:
    ch = PROG['A' if sec == 'A' else sec][rng.integers(len(PROG['A' if sec == 'A' else sec]))]
    if sec == 'A2' and A_mel is not None and rng.random() < 0.6:  # restate the theme with a closing cadence
      mel = [(t + (tt - A_mel[0][0]), n, d) for tt, n, d in A_mel]; mel = mel[:-2] if len(mel) > 3 else mel
      last_t = t + 7 * s.beats; mel = [m for m in mel if m[0] < last_t] + [(last_t, 60 + key + 12 * (key < 0), s.beats)]
    else:
      mel, motif = melody(s, key, ch, t, s.beats, 64 + key % 12, 81 + key % 12, motif if sec != 'B' else None)
      if sec == 'A': A_mel = mel
    for i, (tt, n, d) in enumerate(mel):
      s.note(tt, 1, n, 78 + 14 * np.sin(np.pi * ((tt - t) / (8 * s.beats))) + rng.normal(0, 5), d)
    mel_log += [n for _, n, _ in mel]
    for b, deg in enumerate(ch):  # accompaniment
      tri = triad(key, deg, 4); root = triad(key, deg, 2)[0]; bt = t + b * s.beats
      if style == 'waltz':
        s.note(bt, 2, root, 70, 1.0); s.note(bt, 0, root + 12, 58, 1.0)
        for k in (1, 2): [s.note(bt + k, 0, n, 50 + rng.normal(0, 4), 0.8) for n in tri]
      else:
        walk = [root, root + MAJOR[2] % 12 if rng.random() < 0.5 else root + 7, root + 7, root + rng.choice([10, 11, 5, 4])]
        for k, n in enumerate(walk): s.note(bt + k, 2, n, 80 if k in (0, 2) else 70, 0.95)
        for k in (1, 3): [s.note(bt + k + (0.5 if rng.random() < 0.25 else 0), 0, n, 52 + rng.normal(0, 5), 0.45) for n in tri]
        for k in range(4):
          s.note(bt + k, 9, 51, 55 + rng.normal(0, 5), 0.5); s.note(bt + k + 0.5, 9, 51, 40, 0.25) if k in (1, 3) else None
          if k in (1, 3): s.note(bt + k, 9, 44, 50, 0.2)
          if rng.random() < 0.12: s.note(bt + k + 0.5, 9, 38, 35, 0.2)
    t += 8 * s.beats
  return s, progs, mel_log

def render(style, seed, out):
  s, progs, mel = compose(style, seed); d = tempfile.mkdtemp(); mp = d + '/m.mid'
  s.write(mp, progs, swing=0.33 if style == 'swing' else 0.0)
  subprocess.run(['fluidsynth', '-ni', '-g', '0.6', '-r', '48000', '-F', out, SF2, mp], check=True, capture_output=True)
  iv = np.diff(mel).tolist(); return {'style': style, 'seed': seed, 'bpm': s.bpm, 'intervals': iv[:24], 'secs': len(mel)}

if __name__ == '__main__':
  print(json.dumps(render(sys.argv[1], int(sys.argv[2]), sys.argv[3])))
