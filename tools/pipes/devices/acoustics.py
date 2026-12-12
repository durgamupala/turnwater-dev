"""Instrument physics for the devices pipeline (pure numpy, runs in Blender's python and plain python3).

One model is used twice: the recipe DESIGNS an instrument with it (where the holes go, how tight the head is), and
devices/use_check.py RECOMPUTES the notes from the exported mesh (hole positions, bore and wall measured by rays), so a
claim in the glb extras is never trusted on its own (minds/physics_gate.py rule: every claim recomputed).

Flute (open both ends: rim-blown notch flute)
  Plane-wave transfer matrices along a cylindrical bore, lossless. Each tone hole is a shunt branch plus a small series
  term (Keefe 1990, "Woodwind air column models", JASA 88): open hole  Zs = j Z0h tan(k te)/... with
  te = tan(k t)/k + b (1.40 - 0.58 (b/a)^2), series length ta = -0.47 b (b/a)^4 / (tanh(1.84 t/b) + 0.62 (b/a)^2 +
  0.64 b/a); closed hole Zs = -j Z0h / tan(k t) with its own (smaller) series term. The foot radiates as an unflanged
  open end (Levine-Schwinger low-frequency limit: end correction 0.6133 a, resistance (ka)^2 / 4). The player blows
  across the open top, which acts as an open end partly covered by the lip: correction EMB_CORR * a (assumed 0.9 a,
  between unflanged 0.61 a and a half-covered opening). A note sounds where the total reactance seen by the jet,
  Im(Zin) + Z0 k * emb, crosses zero upward (an impedance minimum of the air column).
Drum (rawhide head on a frame)
  Ideal circular membrane, fundamental (0,1) mode: f01 = 2.405 / (2 pi a) * sqrt(T / sigma), T tension per metre,
  sigma areal density (rawhide density x thickness). Air loading lowers a real head by 10-25 %: reported, not hidden.
"""
import math
import numpy as np

RHO, C = 1.204, 343.2          # air at 20 C
EMB_CORR = 0.9                 # embouchure end correction in bore radii (see above)


def _z0(r): return RHO * C / (math.pi * r * r)


def _mat_cyl(k, L, Z0):
  c, s = math.cos(k * L), math.sin(k * L)
  return np.array([[c, 1j * Z0 * s], [1j * s / Z0, c]], complex)


def _hole(k, a, b, t, open_):
  """2x2 matrix of one tone hole (shunt + series), Keefe 1990"""
  Z0, Zh = _z0(a), _z0(b); d = b / a
  if open_:
    te = math.tan(k * t) / k + b * (1.40 - 0.58 * d * d)
    Zs = 1j * Zh * k * te
    ta = -0.47 * b * d ** 4 / (math.tanh(1.84 * t / b) + 0.62 * d * d + 0.64 * d)
  else:
    Zs = -1j * Zh / math.tan(k * t)
    ta = -0.47 * b * d ** 4 / (1.0 / math.tanh(1.84 * t / b) + 0.62 * d * d + 0.64 * d)
  Za = 1j * Z0 * k * ta
  return np.array([[1, Za / 2], [0, 1]], complex) @ np.array([[1, 0], [1 / Zs, 1]], complex) @ np.array([[1, Za / 2], [0, 1]], complex)


def zin(f, L, a, holes, opened):
  """input impedance at the blowing end of a bore of length L, radius a; holes = [(x, b, t)] measured from the blowing
  end; opened = set of hole indexes that are open"""
  k = 2 * math.pi * f / C; Z0 = _z0(a); M = np.eye(2, dtype=complex); x0 = 0.0
  for i, (x, b, t) in sorted(enumerate(holes), key=lambda q: q[1][0]):
    M = M @ _mat_cyl(k, x - x0, Z0) @ _hole(k, a, b, t, i in opened); x0 = x
  M = M @ _mat_cyl(k, L - x0, Z0)
  ZL = Z0 * (0.25 * (k * a) ** 2 + 1j * k * 0.6133 * a)
  return (M[0, 0] * ZL + M[0, 1]) / (M[1, 0] * ZL + M[1, 1])


def sounding(L, a, holes, opened, fmin=150.0, fmax=4000.0, guess=None):
  """lowest note of the air column: the first upward zero crossing of the reactance the jet sees"""
  def X(f): return (zin(f, L, a, holes, opened).imag + _z0(a) * (2 * math.pi * f / C) * EMB_CORR * a) / _z0(a)
  fs = np.geomspace(guess * 0.75, guess * 1.33, 60) if guess else np.geomspace(fmin, fmax, 900); xs = [X(f) for f in fs]
  for i in range(len(fs) - 1):
    if xs[i] < 0 <= xs[i + 1] and abs(xs[i]) < 50 and abs(xs[i + 1]) < 50:   # skip the tan() poles (impedance maxima)
      lo, hi = fs[i], fs[i + 1]
      for _ in range(40):
        m = 0.5 * (lo + hi)
        if X(m) < 0: lo = m
        else: hi = m
      return 0.5 * (lo + hi)
  return sounding(L, a, holes, opened, fmin, fmax) if guess else None


def notes(L, a, holes, order):
  """frequencies of each fingering: order = hole indexes in the order they are lifted (lowest note first); fingering n
  has the first n holes of that order open"""
  return [sounding(L, a, holes, set(order[:n])) for n in range(len(order) + 1)]


def cents(f, f0): return 1200 * math.log2(f / f0)


def design_flute(L, a, targets_c, diam, wall, order_x0=None):
  """place holes (lifted in order, from the foot upward) so fingering n sounds targets_c[n] cents above fingering 0.
  diam/wall: per-hole diameter and chimney length. Each hole is solved by bisection on its position, the holes below it
  open (as they are when it is lifted). Returns hole list [(x, b, t)] and the root frequency."""
  f0 = sounding(L, a, [], set()); holes = []
  for n, tc in enumerate(targets_c[1:]):
    b, t = diam[n] / 2, wall[n]; want = f0 * 2 ** (tc / 1200)
    lo, hi = 0.25 * L, (holes[-1][0] - 0.004 if holes else L - 0.012)
    def err(x):
      h = holes + [(x, b, t)]
      return sounding(L, a, h, set(range(len(h))), guess=want) - want
    if err(hi) > 0 or err(lo) < 0:
      raise ValueError('hole %d cannot reach %.0f c' % (n + 1, tc))
    for _ in range(30):
      m = 0.5 * (lo + hi)
      if err(m) > 0: lo = m
      else: hi = m
    holes.append((0.5 * (lo + hi), b, t))
  # closed holes above load the bore and pull the lower notes flat: re-solve every hole with all others present
  # (closed when they are closed in that fingering), against the root as it sounds with every hole closed
  for _ in range(4):
    f0 = sounding(L, a, holes, set())
    for n in range(len(holes)):
      want = f0 * 2 ** (targets_c[n + 1] / 1200); b, t = holes[n][1], holes[n][2]
      lo = holes[n + 1][0] + 0.004 if n + 1 < len(holes) else 0.2 * L
      hi = holes[n - 1][0] - 0.004 if n > 0 else L - 0.012
      def err(x):
        h = list(holes); h[n] = (x, b, t); return sounding(L, a, h, set(range(n + 1)), guess=want) - want
      if err(hi) > 0 or err(lo) < 0: continue
      for _ in range(30):
        m = 0.5 * (lo + hi)
        if err(m) > 0: lo = m
        else: hi = m
      holes[n] = (0.5 * (lo + hi), b, t)
  return holes, sounding(L, a, holes, set())


def drum_f01(radius, tension_n_per_m, sigma_kg_m2):
  return 2.405 / (2 * math.pi * radius) * math.sqrt(tension_n_per_m / sigma_kg_m2)


def note_name(f):
  """nearest equal-tempered name only as a listener's hint (the scale itself is Veyra's own, not equal-tempered)"""
  n = round(12 * math.log2(f / 440.0)); nm = ['A', 'A#', 'B', 'C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#'][n % 12]
  return '%s%d%+d' % (nm, 4 + (n + 9) // 12, round(1200 * math.log2(f / 440.0) - 100 * n))


if __name__ == '__main__':
  # quick self-test: a bare pipe of 0.3 m, 6 mm bore radius sounds near c / 2(L + corrections)
  L, a = 0.30, 0.006
  f = sounding(L, a, [], set()); print('bare pipe', round(f, 1), 'Hz; simple formula', round(C / (2 * (L + (0.6133 + EMB_CORR) * a)), 1))
  T = [0, 231, 471, 702, 933, 1200]
  h, f0 = design_flute(L, a, T, [0.0058, 0.0056, 0.0056, 0.0052, 0.0050], [0.0022] * 5)
  ns = notes(L, a, h, list(range(len(h))))
  print('holes mm', [round(x * 1000, 1) for x, _, _ in h]); print('cents', [round(cents(x, ns[0])) for x in ns], [note_name(x) for x in ns])
