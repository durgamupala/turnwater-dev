"""The thing that plays the music gives it its sound: gramophone (acoustic horn, 78 rpm shellac: narrow band, horn
resonances, surface crackle and hiss, wow from an off-centre disc, wind-up speed sag) and radio (small speaker cone, AM/
FM band, light saturation, cabin). Input stereo or mono 48 kHz music, output mono."""
import numpy as np, scipy.signal as ss
from synth import SR, bp, lp, hp, pink, smooth_noise, burst, add, resonate, conv
def warp(x, rate):
  """resample by a time-varying speed (1 = normal): wow/flutter/sag"""
  pos = np.cumsum(rate); pos = pos[pos < len(x) - 1]; i = pos.astype(int); f = pos - i
  return x[i] * (1 - f) + x[i + 1] * f
def gramophone(rng, x):
  x = x.mean(1) if x.ndim > 1 else x; n = len(x); t = np.arange(n) / SR
  rpm_hz = 78 / 60; rate = 1 + 0.0035 * np.sin(2 * np.pi * rpm_hz * t + rng.uniform(0, 6)) + 0.0008 * smooth_noise(rng, n, 9) - 0.006 * t / t[-1]
  y = warp(x, rate)
  y = bp(y, 150, 5000, 3); y = resonate(y, [(650, 1.2, 0.7), (1150, 2.0, 0.6), (2400, 2.5, 0.45), (3300, 3, 0.2)]) + 0.25 * y
  y = np.tanh(2.2 * y / (np.abs(y).max() + 1e-9)) * 0.6
  m = len(y); cr = np.zeros(m)
  for at in rng.integers(0, m, rng.poisson(22 * m / SR)): add(cr, min(rng.pareto(2.0), 2.5) * 0.04 * burst(rng, int(SR * 0.0012), 1500, 9000, 0.0005), at)
  # (pareto pops capped at 2.5: the uncapped tail made a lone pop 174x its surroundings, real 78s at most ~53x)
  rev = 1 / rpm_hz  # a scratch that ticks once per turn
  for k in np.arange(rng.uniform(0, rev), m / SR, rev): add(cr, 0.05 * burst(rng, int(SR * 0.002), 800, 6000, 0.0008), int(k * SR))
  hiss = bp(pink(rng, m), 1500, 12000) * 0.012 * (1 + 0.3 * np.sin(2 * np.pi * rpm_hz * np.arange(m) / SR))
  rumble = bp(pink(rng, m), 30, 140) * 0.02  # turntable motor + platter rumble: real 78 transfers carry it (pre-check: 13 dB short under 200 Hz)
  return y + cr + hiss + rumble
def radio(rng, x, fm=True):
  x = x.mean(1) if x.ndim > 1 else x
  lo, hi = (120, 9000) if fm else (180, 4500)
  y = bp(x, lo, hi, 3); y = resonate(y, [(180, 1.5, 0.5), (2800, 2, 0.25)]) + 0.8 * y
  y = np.tanh(1.6 * y / (np.abs(y).max() + 1e-9)) * 0.7
  if not fm: y = y + 0.01 * bp(pink(rng, len(y)), 2000, 5000)
  cab = np.zeros(int(SR * 0.08)); cab[0] = 1; tt = np.arange(len(cab)) / SR
  cab += 0.15 * rng.standard_normal(len(cab)) * np.exp(-6.91 * tt / 0.06) * (tt > 0.002)  # small closed cabin
  return conv(y, cab)
