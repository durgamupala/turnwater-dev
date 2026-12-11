# The Circuits engine (11 December 2026): electricity as Veyra's people will meet it, from a cell of two metals in
# brine to a lit town. engines/physics.py has the material laws (resistance with temperature, Ohm, Joule heating,
# coil fields) and engines/electronics.py the semiconductor end (diodes, transistors, gates). This engine joins
# them into working circuits and machines:
#   Cells: the EMF of two electrodes from standard electrode potentials, corrected by the Nernst equation
#     E = E0 - (R T / n F) ln Q; capacity from Faraday's law (charge = n F per mole of the metal used up).
#   Networks: any circuit of resistors, sources (with internal resistance), switches, lamps and diodes, solved by
#     modified nodal analysis (Kirchhoff's current law at every node; Ho, Ruehli and Brennan 1975); diodes by Newton
#     iteration on the Shockley equation.
#   Wires: resistance and heating (physics.resistance), the current that melts a copper wire in a given time
#     (Onderdonk's equation, the classic fusing formula), and the voltage lost along a line.
#   Magnets and machines: an electromagnet's field across an air gap B = mu0 N I / (l_iron / mu_r + g) and its pull
#     F = B^2 A / (2 mu0); a generator's EMF N B A omega; a DC motor's torque k I, back EMF k omega and its speed
#     line; efficiency from copper loss.
#   Alternating current: RMS, impedance of R, L and C in series, resonance, an ideal transformer, and why long
#     lines run at high voltage (the loss I^2 R falls with the square of the voltage).
#   Signals on long wires: the RC time of a line grows with the square of its length (Kelvin's law of squares, 1855),
#     which slowed the first long telegraph cables.
# Plain Python with numpy, no Blender. The invention engine's 'biting_water' and 'current_makes_pull' principles
# and the minds pipeline's physics gate (cells, electromagnet pull, circuits) read it.
import math
import numpy as np

from . import physics as P

F_FARADAY = 96485.332      # C/mol
R_GAS = 8.314462618
MU0 = 4e-7 * math.pi

# Standard reduction potentials at 25 C (V vs the standard hydrogen electrode), CRC Handbook, electrochemical series.
# n: electrons per ion; molar mass g/mol (IUPAC). These are the laws; Veyra's people discover them by experiment.
ELECTRODES = {
  'zinc':      {'E0': -0.762, 'n': 2, 'M': 65.38},
  'iron':      {'E0': -0.447, 'n': 2, 'M': 55.845},
  'tin':       {'E0': -0.138, 'n': 2, 'M': 118.71},
  'lead':      {'E0': -0.126, 'n': 2, 'M': 207.2},
  'hydrogen':  {'E0': 0.000, 'n': 2, 'M': 2.016},
  'copper':    {'E0': 0.342, 'n': 2, 'M': 63.546},
  'silver':    {'E0': 0.800, 'n': 1, 'M': 107.87},
  'magnesium': {'E0': -2.372, 'n': 2, 'M': 24.305},
  'aluminium': {'E0': -1.662, 'n': 3, 'M': 26.982},
  'nickel':    {'E0': -0.257, 'n': 2, 'M': 58.693},
  'gold':      {'E0': 1.498, 'n': 3, 'M': 196.97},
}


def cell_emf(anode, cathode, T_C=25.0, Q=1.0):
  """EMF (V) of a cell: the cathode's potential minus the anode's, with the Nernst correction for the reaction
  quotient Q (1 for standard strengths). The metal lower in the series is the one that dissolves."""
  a, c = ELECTRODES[anode], ELECTRODES[cathode]
  n = min(a['n'], c['n']); T = P.K(T_C)
  return c['E0'] - a['E0'] - R_GAS * T / (n * F_FARADAY) * math.log(Q)


def cell_capacity_Ah(anode, grams):
  """Charge from dissolving that much anode metal (Faraday's law): q = m n F / M, in ampere-hours."""
  a = ELECTRODES[anode]
  return grams / a['M'] * a['n'] * F_FARADAY / 3600.0


def internal_resistance(electrolyte_S_m, gap_m, area_m2):
  """A cell's internal resistance from its electrolyte: R = gap / (sigma A). Sea water about 5 S/m, strong brine
  about 20 S/m, fruit juice about 0.5 S/m (typical measured conductivities)."""
  return gap_m / (electrolyte_S_m * area_m2)


# ---------------------------------------------------------------- networks (modified nodal analysis)
class Circuit:
  """Nodes are names; 'gnd' is 0 V. Add parts, then solve(). Parts: resistor, source (EMF with internal resistance),
  current source, switch, lamp (a resistor that reports its power), diode (Shockley, solved by Newton)."""

  def __init__(self):
    self.parts = []

  def resistor(self, name, a, b, ohms): self.parts.append(('R', name, a, b, float(ohms))); return self
  def lamp(self, name, a, b, ohms, rated_W=None): self.parts.append(('R', name, a, b, float(ohms), rated_W)); return self
  def switch(self, name, a, b, closed=True): self.parts.append(('R', name, a, b, 1e-6 if closed else 1e12)); return self
  def source(self, name, plus, minus, volts, r_int=0.0):
    if r_int > 0:
      mid = name + ':int'
      self.parts.append(('V', name, mid, minus, float(volts)))
      self.parts.append(('R', name + ':r', plus, mid, float(r_int)))
    else:
      self.parts.append(('V', name, plus, minus, float(volts)))
    return self
  def current(self, name, a, b, amps): self.parts.append(('I', name, a, b, float(amps))); return self
  def diode(self, name, anode, cathode, Is=1e-12, n=1.8): self.parts.append(('D', name, anode, cathode, Is, n)); return self

  def solve(self, T_C=25.0, iters=200):
    nodes = sorted({p[2] for p in self.parts} | {p[3] for p in self.parts} - {'gnd'})
    nodes = [x for x in nodes if x != 'gnd']
    idx = {n: i for i, n in enumerate(nodes)}
    vs = [p for p in self.parts if p[0] == 'V']
    N, M = len(nodes), len(vs)
    Vt = P.K(T_C) * 1.380649e-23 / 1.602176634e-19
    v = np.zeros(N)
    for _ in range(iters):
      A = np.zeros((N + M, N + M)); z = np.zeros(N + M)

      def stamp_g(a, b, g):
        ia, ib = idx.get(a), idx.get(b)
        if ia is not None: A[ia, ia] += g
        if ib is not None: A[ib, ib] += g
        if ia is not None and ib is not None: A[ia, ib] -= g; A[ib, ia] -= g

      def stamp_i(a, b, i):        # current i flowing from a to b through the part
        if a in idx: z[idx[a]] -= i
        if b in idx: z[idx[b]] += i
      for p in self.parts:
        if p[0] == 'R': stamp_g(p[2], p[3], 1.0 / p[4])
        elif p[0] == 'I': stamp_i(p[2], p[3], p[4])
        elif p[0] == 'D':
          va = v[idx[p[2]]] if p[2] in idx else 0.0; vc = v[idx[p[3]]] if p[3] in idx else 0.0
          Is, n = p[4], p[5]; vd = min(va - vc, n * Vt * math.log(10.0 / Is))   # cap near 10 A so exp cannot overflow
          e = math.exp(vd / (n * Vt)); i = Is * (e - 1); g = max(Is * e / (n * Vt), 1e-12)
          stamp_g(p[2], p[3], g); stamp_i(p[2], p[3], i - g * vd)
      for k, p in enumerate(vs):
        r = N + k
        if p[2] in idx: A[idx[p[2]], r] += 1; A[r, idx[p[2]]] += 1
        if p[3] in idx: A[idx[p[3]], r] -= 1; A[r, idx[p[3]]] -= 1
        z[r] = p[4]
      x = np.linalg.solve(A + np.eye(N + M) * 1e-15, z)
      dv = x[:N] - v
      v = v + np.clip(dv, -0.1, 0.1) if any(p[0] == 'D' for p in self.parts) else x[:N]
      if np.max(np.abs(dv), initial=0) < 1e-9: break
    V = dict(zip(nodes, v)); V['gnd'] = 0.0
    out = {'V': V, 'I': {}, 'P': {}}
    for p in self.parts:
      dv_ = V[p[2]] - V[p[3]]
      if p[0] == 'R': out['I'][p[1]] = dv_ / p[4]; out['P'][p[1]] = dv_ * dv_ / p[4]
      elif p[0] == 'D':
        out['I'][p[1]] = p[4] * (math.exp(min(dv_, p[5] * Vt * math.log(10.0 / p[4])) / (p[5] * Vt)) - 1)
      elif p[0] == 'I': out['I'][p[1]] = p[4]
    for k, p in enumerate(vs): out['I'][p[1]] = -x[N + k]          # current out of the + terminal
    return out


# ---------------------------------------------------------------- wires
def wire(material, length_m, diameter_m, current_A, T_C=20.0):
  """A wire's resistance, voltage drop and heat per metre."""
  area = math.pi * diameter_m ** 2 / 4
  R = P.resistance(material, length_m, area, P.K(T_C))
  return {'R_ohm': R, 'drop_V': current_A * R, 'heat_W_per_m': current_A ** 2 * R / length_m, 'area_mm2': area * 1e6}


def fusing_current(diameter_m, seconds, ambient_C=25.0, melt_C=1083.0):
  """Onderdonk's equation for copper: I = A sqrt(log10((Tm - Ta) / (234 + Ta) + 1) / (33 t)), A in circular mils."""
  cmil = (diameter_m * 1000 / 0.0254) ** 2          # mils squared = circular mils for a round wire
  return cmil * math.sqrt(math.log10((melt_C - ambient_C) / (234 + ambient_C) + 1) / (33 * seconds))


def line_loss(power_W, volts, R_line_ohm, pf=1.0):
  """Power lost in a line delivering power_W at volts: I = P / (V pf), loss = I^2 R."""
  I = power_W / (volts * pf)
  return {'I_A': I, 'loss_W': I * I * R_line_ohm, 'loss_share': I * I * R_line_ohm / power_W}


def line_rc_time(length_m, r_ohm_per_m, c_F_per_m):
  """Time constant of a long uninsulated-return line (s): R C grows with length squared (Kelvin 1855)."""
  return r_ohm_per_m * c_F_per_m * length_m ** 2


# ---------------------------------------------------------------- magnets and machines
def electromagnet(turns, current_A, iron_len_m, gap_m, area_m2, mu_r=2000.0):
  """Field (T) across a gap and the pull (N) on the armature, with the iron saturating near 1.6 T (soft iron)."""
  B = MU0 * turns * current_A / (iron_len_m / mu_r + max(gap_m, 1e-6))
  B = min(B, 1.6)
  return {'B_T': B, 'pull_N': B * B * area_m2 / (2 * MU0)}


def generator_emf(turns, B_T, area_m2, rpm):
  """Peak and RMS EMF of a coil turning in a field (Faraday): e = N B A omega."""
  w = rpm * 2 * math.pi / 60
  pk = turns * B_T * area_m2 * w
  return {'peak_V': pk, 'rms_V': pk / math.sqrt(2), 'freq_Hz': rpm / 60}


def dc_motor(volts, R_arm, k, load_Nm=0.0):
  """Permanent-field DC motor: torque k I, back EMF k omega. Returns no-load speed, stall torque, and at the given
  load the speed (rpm), current, mechanical power and efficiency."""
  w0 = volts / k; T_stall = k * volts / R_arm
  I = load_Nm / k; w = (volts - I * R_arm) / k
  Pm = load_Nm * max(w, 0); Pe = volts * I
  return {'no_load_rpm': w0 * 60 / (2 * math.pi), 'stall_Nm': T_stall, 'rpm': max(w, 0) * 60 / (2 * math.pi), 'I_A': I,
          'P_mech_W': Pm, 'efficiency': Pm / Pe if Pe > 0 else 0.0}


# ---------------------------------------------------------------- alternating current
def impedance(R=0.0, L=0.0, C=None, f=50.0):
  w = 2 * math.pi * f
  X = w * L - (1 / (w * C) if C else 0.0)
  Z = complex(R, X)
  return {'Z_ohm': abs(Z), 'phase_deg': math.degrees(math.atan2(X, R)), 'pf': R / abs(Z) if abs(Z) else 1.0}


def resonance_Hz(L, C): return 1 / (2 * math.pi * math.sqrt(L * C))


def transformer(V1, N1, N2, I2=0.0):
  V2 = V1 * N2 / N1
  return {'V2': V2, 'I1': I2 * N2 / N1}


def rms(peak): return peak / math.sqrt(2)


def town_supply(load_W, distance_m, volts_options=(230.0, 2300.0, 23000.0), wire_d_m=0.004, material='copper'):
  """Why towns step the voltage up: the same load sent the same distance down a pair of wires at each voltage."""
  out = []
  for V in volts_options:
    w = wire(material, 2 * distance_m, wire_d_m, 1.0)
    out.append(dict(volts=V, **line_loss(load_W, V, w['R_ohm'])))
  return out
