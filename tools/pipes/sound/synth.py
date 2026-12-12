"""Our own sounds, made from physics-style models (no samples, no licence). One function per cue family; every sound is
48 kHz mono, normalised to the cue's loudness with a true-peak limiter, loops made seamless by an equal-power wrap
crossfade, one-shots start at zero and decay to silence. Deterministic per seed.

  python synth.py cues.json OUTDIR [cue ...]   -> OUTDIR/<cue>/<cue>_<k>.wav
Models (refs in comments): bubbles = Minnaert resonance with rising chirp (van den Doel 2005); fire = crackle impulses
+ hiss + lapping roar (Farnell, Designing Sound); bells = inharmonic modal partials with split degenerate modes;
horns = periodic source through diaphragm/horn resonances; footsteps = heel/toe phases + surface grain models.
"""
import json, os, sys
import numpy as np, soundfile as sf
import scipy.signal as ss

SR = 48000
TAU = 2 * np.pi

# ---------- helpers ----------
def sos_bp(lo, hi, order=2): return ss.butter(order, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], 'bandpass', output='sos')
def bp(x, lo, hi, order=2): return ss.sosfilt(sos_bp(lo, hi, order), x)
def lp(x, fc, order=2): return ss.sosfilt(ss.butter(order, fc / (SR / 2), 'low', output='sos'), x)
def hp(x, fc, order=2): return ss.sosfilt(ss.butter(order, fc / (SR / 2), 'high', output='sos'), x)
def pink(rng, n):
  w = rng.standard_normal(n); X = np.fft.rfft(w); f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
  y = np.fft.irfft(X / np.sqrt(f), n); return y / (y.std() + 1e-12)
def brown(rng, n):
  w = rng.standard_normal(n); X = np.fft.rfft(w); f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
  y = np.fft.irfft(X / f, n); return y / (y.std() + 1e-12)
def smooth_noise(rng, n, rate_hz):
  """slow random control signal, ~rate_hz bandwidth, zero mean unit sd, periodic (so loops don't jump)"""
  X = np.zeros(n // 2 + 1, complex); f = np.fft.rfftfreq(n, 1 / SR); m = (f > 0) & (f < rate_hz)
  X[m] = (rng.standard_normal(m.sum()) + 1j * rng.standard_normal(m.sum())) / np.sqrt(np.maximum(f[m], 0.01))
  y = np.fft.irfft(X, n); return y / (y.std() + 1e-12)
def mode(n, f, dec, amp=1.0, ph=0.0, t0=0):
  """decaying sinusoid starting at sample t0 (dec = 60 dB decay time in s)"""
  y = np.zeros(n); L = min(n - t0, int(SR * dec * 1.2) + 1)
  if L <= 0: return y
  t = np.arange(L) / SR; y[t0:t0 + L] = amp * np.sin(TAU * f * t + ph) * np.exp(-6.91 * t / dec); return y
def burst(rng, L, lo, hi, dec):
  """short filtered noise grain of L samples with exponential decay (dec s)"""
  t = np.arange(L) / SR; return bp(rng.standard_normal(L), lo, hi) * np.exp(-6.91 * t / max(dec, 1e-4))
def add(buf, x, at):
  at = int(at)
  if at >= len(buf) or at + len(x) <= 0: return
  s = max(0, -at); e = min(len(x), len(buf) - at); buf[at + s:at + e] += x[s:e]
def outdoor_ir(rng, tail=0.25, ground_ms=4.0, wet=0.12):
  """open-air response: direct + ground reflection + sparse far reflections + short diffuse tail"""
  n = int(SR * (tail + 0.05)); h = np.zeros(n); h[0] = 1.0; h[int(SR * ground_ms / 1000)] += 0.45
  for _ in range(6): h[int(rng.uniform(0.03, tail) * SR)] += rng.uniform(0.02, 0.07) * rng.choice([-1, 1])
  t = np.arange(n) / SR; h += wet * lp(rng.standard_normal(n), 5000) * np.exp(-6.91 * t / tail) * (t > 0.008)
  return h
def conv(x, h): return ss.fftconvolve(x, h)[:len(x)]
def fade(x, a_ms=2.0, r_ms=30.0):
  a = int(SR * a_ms / 1000); r = int(SR * r_ms / 1000); y = x.copy()
  if a: y[:a] *= np.linspace(0, 1, a) ** 2
  if r: y[-r:] *= np.linspace(1, 0, r) ** 2
  return y
def loopify(y, n, xf):
  """wrap crossfade: y has n + xf samples; result has n samples and wraps without a seam. The fade law keeps power
  constant whatever the two overlapping parts share: equal-power for unrelated noise, equal-gain for the same hum
  (per 20 ms block correlation rho: w_in^2 + w_out^2 + 2 rho w_in w_out = 1)."""
  out = y[:n].copy(); a, b = y[:xf], y[n:n + xf]; t = np.linspace(0, 1, xf); fi, fo = t, 1 - t
  B = int(SR * 0.02); rho = np.zeros(xf)
  for k in range(0, xf, B):
    u, v = a[k:k + B], b[k:k + B]; rho[k:k + B] = np.dot(u, v) / (np.sqrt(np.dot(u, u) * np.dot(v, v)) + 1e-12)
  rho = np.convolve(rho, np.ones(B) / B, 'same'); g = 1 / np.sqrt(np.maximum(fi ** 2 + fo ** 2 + 2 * rho * fi * fo, 0.25))
  out[:xf] = (a * fi + b * fo) * g; return out
def mic(rng, x, floor_db=-60):
  """what a recorder adds: rumble cut, faint natural noise floor"""
  x = hp(x, 25); return x + 10 ** (floor_db / 20) * np.sqrt(np.mean(x ** 2) + 1e-12) * 30 * lp(pink(rng, len(x)), 9000) * 0.03
def limiter(x, ceil_db=-1.2):
  """lookahead peak limiter on the 4x-oversampled peak"""
  c = 10 ** (ceil_db / 20); pk = np.abs(ss.resample_poly(x, 4, 1)).reshape(-1, 4).max(1)[:len(x)]
  from scipy.ndimage import minimum_filter1d, uniform_filter1d
  w = int(SR * 0.003); g = minimum_filter1d(np.minimum(1.0, c / (pk + 1e-12)), 2 * w + 1)
  g = uniform_filter1d(g, w + 1)  # smoothing narrower than the min window keeps g under every peak's need
  return x * g
def normalise(x, target, loop=False):
  import pyloudnorm as pyln
  x = x * (0.3 / (np.max(np.abs(x)) + 1e-12))  # quiet raw material would sit under the meter's -70 LUFS gate
  m = pyln.Meter(SR); xx = x if len(x) >= int(0.4 * SR) else np.pad(x, (0, int(0.4 * SR) - len(x)))
  for _ in range(8):
    L = m.integrated_loudness(xx)
    if not np.isfinite(L): return x
    x = x * 10 ** ((target - L) / 20); x = limiter(x)
    xx = x if len(x) >= int(0.4 * SR) else np.pad(x, (0, int(0.4 * SR) - len(x)))
    if abs(m.integrated_loudness(xx) - target) < 0.2: break
  return x

# ---------- ambience ----------
def wind(rng, n, strength=0.4, whistle=0.0):
  g = smooth_noise(rng, n, 0.25); g2 = smooth_noise(rng, n, 1.2)
  gust = np.clip(0.55 + strength * 0.55 * g + 0.12 * g2, 0.05, None)  # gust envelope
  base = pink(rng, n); y = np.zeros(n)
  for lo, hi, w0, w1 in [(60, 220, 0.9, 1.0), (220, 600, 0.35, 0.9), (600, 1600, 0.08, 0.5), (1600, 4500, 0.02, 0.22)]:
    k = np.clip((gust - 0.3) / 0.9, 0, 1); y += bp(base, lo, hi) * (w0 + (w1 - w0) * k) * gust
  rust = hp(rng.standard_normal(n), 2500) * np.clip(gust - 0.45, 0, None) ** 2 * (0.5 + 0.5 * np.abs(smooth_noise(rng, n, 30)))
  y += 0.35 * lp(rust, 9000)
  for f in rng.uniform(380, 950, 3) if whistle else []:
    y += whistle * bp(rng.standard_normal(n), f * 0.985, f * 1.015) * np.clip(gust - 0.6, 0, None) ** 2 * 6
  return y

def stream(rng, n, rate=420, rmin=0.45e-3, rmax=6e-3):
  y = np.zeros(n); cnt = rng.poisson(rate * n / SR)
  ats = rng.integers(0, n, cnt); u = rng.random(cnt)
  rs = rmin * (rmax / rmin) ** (u ** 1.6)  # more small bubbles than big
  for at, r in zip(ats, rs):
    f0 = 3.26 / r; d = 0.13 * f0 + 0.0072 * f0 ** 1.5; L = int(SR * min(6.0 / d, 0.08))
    t = np.arange(L) / SR; xi = rng.uniform(0.05, 0.3); f = f0 * (1 + xi * d * t)
    a = (r / rmax) ** 0.8 * rng.uniform(0.4, 1.0)
    add(y, a * np.sin(TAU * np.cumsum(f) / SR) * np.exp(-d * t), at)
  sw = smooth_noise(rng, n, 0.6)
  bed = bp(pink(rng, n), 400, 6000) * (0.9 + 0.15 * sw) * 0.12 + lp(brown(rng, n), 180) * 0.06
  splash = bp(rng.standard_normal(n), 1800, 7000) * np.clip(smooth_noise(rng, n, 12), 0, None) ** 2 * 0.025
  return y * 0.8 + bed + splash

def rain(rng, n, rate=900):
  y = np.zeros(n); cnt = rng.poisson(rate * n / SR); ats = rng.integers(0, n, cnt)
  amps = rng.lognormal(-1.3, 0.8, cnt)
  for at, a in zip(ats, amps):
    L = int(SR * rng.uniform(0.0015, 0.006)); lo = rng.uniform(600, 2500)
    add(y, a * burst(rng, L, lo, lo * rng.uniform(1.8, 3.5), L / SR * 0.5), at)
    if rng.random() < 0.06:  # drop into a puddle: small bubble
      r = rng.uniform(0.8e-3, 2.5e-3); f0 = 3.26 / r; L2 = int(SR * 0.02); t = np.arange(L2) / SR
      add(y, 0.4 * a * np.sin(TAU * f0 * (1 + 0.1 * f0 * t) * t) * np.exp(-0.13 * f0 * t), at)
  bed = bp(pink(rng, n), 500, 7000) * 0.035 * (1 + 0.1 * smooth_noise(rng, n, 0.4))
  plops = np.zeros(n)  # heavier drops hitting leaves and soil: duller, lower thuds that carry the low end of real rain
  for at in rng.integers(0, n, rng.poisson(60 * n / SR)):
    L = int(SR * 0.012); add(plops, rng.lognormal(-1.0, 0.6) * burst(rng, L, 150, rng.uniform(600, 1500), 0.005), at)
  return y * 0.25 + bed + 0.5 * plops + 0.12 * lp(brown(rng, n), 350)

def crickets(rng, n, count=6):
  y = np.zeros(n); t_all = np.arange(n) / SR
  for k in range(count):
    fc = rng.uniform(4100, 5200); amp = rng.uniform(0.15, 1.0) ** 1.5; period = rng.uniform(0.35, 0.9)
    pulses = rng.integers(3, 6); pper = rng.uniform(0.028, 0.045); pl = pper * 0.55; tcur = rng.uniform(0, period)
    env = np.zeros(n)
    while tcur < n / SR:
      for p in range(pulses):
        s = int((tcur + p * pper) * SR); L = int(pl * SR)
        if s + L < n: env[s:s + L] += np.sin(np.linspace(0, np.pi, L)) ** 0.7 * (1 - 0.08 * p)
      tcur += period * rng.uniform(0.9, 1.1)
    ph = TAU * np.cumsum(fc * (1 + 0.003 * smooth_noise(rng, n, 2))) / SR
    y += amp * env * (np.sin(ph) + 0.12 * np.sin(2 * ph))
  far = bp(rng.standard_normal(n), 5800, 7600) * (0.6 + 0.4 * np.sin(TAU * 38 * t_all)) * 0.05
  return y * 0.5 + far + 0.03 * lp(pink(rng, n), 400)

def campfire(rng, n):
  y = np.zeros(n); act = np.clip(1 + 0.25 * smooth_noise(rng, n, 0.3), 0.2, None)
  cnt = rng.poisson(26 * n / SR); ats = rng.integers(0, n, cnt)
  for at in ats:  # crackles: clusters of tiny impulses
    k = rng.integers(1, 6); a0 = rng.pareto(2.2) * 0.7 * act[at]
    for j in range(k):
      L = int(SR * rng.uniform(0.0008, 0.004)); lo = rng.uniform(600, 3000)
      add(y, a0 * rng.uniform(0.3, 1) * burst(rng, L, lo, min(lo * rng.uniform(2, 4), 11000), L / SR * 0.4), at + int(rng.uniform(0, 0.03) * SR) * (j > 0))
  for at in rng.integers(0, n, rng.poisson(1.2 * n / SR)):  # pops: knots bursting, with a short body resonance
    L = int(SR * 0.03); a = rng.uniform(0.4, 1.0)
    pop = 0.3 * mode(L, rng.uniform(700, 1600), 0.02); pop[:int(SR * 0.004)] += burst(rng, int(SR * 0.004), 400, 9000, 0.002)
    add(y, a * pop, at)
  hiss = bp(rng.standard_normal(n), 2500, 9000) * np.clip(smooth_noise(rng, n, 0.15), -0.5, None) * 0.004 + 0.002 * lp(hp(rng.standard_normal(n), 3000), 10000)
  roar = lp(brown(rng, n), 140) * act * (1 + 0.35 * smooth_noise(rng, n, 4)) * 0.16 + bp(pink(rng, n), 150, 600) * act * 0.008
  return lp(y + hiss + roar, 11000)

# ---------- footsteps ----------
SURF = {  # thump (amp, f), grains (count, lo, hi, spread_s, amp), tail noise (lo, hi, dur, amp), modes [(f, dec, amp)]
 'grass':  dict(th=(0.35, 70), gr=(50, 600, 5000, 0.12, 0.15), tn=(500, 6000, 0.16, 0.35), modes=[]),
 'dirt':   dict(th=(0.9, 85), gr=(45, 400, 5000, 0.07, 0.25), tn=(300, 4000, 0.08, 0.30), modes=[], kn=(200, 3000)),
 'gravel': dict(th=(0.45, 90), gr=(160, 600, 6000, 0.14, 0.35), tn=(600, 5000, 0.12, 0.25), modes=[]),
 'stone':  dict(th=(0.55, 110), gr=(10, 1500, 6000, 0.02, 0.2), tn=(800, 5000, 0.07, 0.15), modes=[(900, 0.02, 0.2), (1800, 0.02, 0.15), (2900, 0.015, 0.1)], click=0.4, kn=(250, 2500)),
 'sand':   dict(th=(0.25, 65), gr=(120, 400, 3200, 0.16, 0.10), tn=(500, 4000, 0.17, 0.25), modes=[]),
 'leaves': dict(th=(0.3, 75), gr=(120, 800, 8000, 0.18, 0.30), tn=(700, 7000, 0.2, 0.25), modes=[]),
 'snow':   dict(th=(0.35, 70), gr=(110, 400, 4500, 0.17, 0.3), tn=(300, 3000, 0.17, 0.3), modes=[], squeak=(1200, 2200)),
 'wood':   dict(th=(0.9, 95), gr=(6, 1500, 6000, 0.02, 0.1), tn=(800, 4000, 0.05, 0.15), modes=[(140, 0.12, 0.3), (230, 0.10, 0.35), (410, 0.08, 0.3), (690, 0.05, 0.25), (1150, 0.04, 0.15)], click=0.5, kn=(250, 3000)),
}
def footstep(rng, surface):
  P = SURF[surface]; n = int(SR * 0.6); y = np.zeros(n); start = int(SR * 0.005)
  phases = [(0, 1.0), (int(SR * rng.uniform(0.07, 0.12)), rng.uniform(0.45, 0.7))]  # heel strike, then toe roll
  for at0, w in phases:
    at = start + at0; a, f = P['th']; f *= rng.uniform(0.85, 1.15)
    L = int(SR * 0.09); t = np.arange(L) / SR
    th = np.sin(TAU * 1.4 * f * t * (1 - 0.25 * t / 0.09)) * np.exp(-t / 0.014) * (1 - np.exp(-t / 0.0015))
    knock = burst(rng, L, P.get('kn', (180, 2000))[0], P.get('kn', (180, 2000))[1], 0.012)  # the mid 'knock' carries a real step (200 Hz-2 kHz)
    add(y, w * a * (0.3 * th + 1.3 * knock), at)
    if 'click' in P: add(y, w * P['click'] * burst(rng, int(SR * 0.003), 2000, 12000, 0.0012), at)
    for fm, dec, am in P['modes']: add(y, w * am * mode(int(SR * dec * 1.3), fm * rng.uniform(0.92, 1.08), dec, ph=rng.uniform(0, TAU)), at)
    c, lo, hi, spread, ga = P['gr']; cnt = rng.poisson(c * w)
    offs = np.abs(rng.gamma(1.6, spread / 3.2, cnt)); amps = rng.pareto(2.5, cnt) * ga
    for o, ag in zip(offs, amps):
      L = int(SR * rng.uniform(0.0007, 0.003)); fl = rng.uniform(lo, hi * 0.7)
      add(y, w * ag * burst(rng, L, fl, min(fl * rng.uniform(1.5, 3), hi), L / SR * 0.5), at + int(o * SR))
    if 'squeak' in P:
      for _ in range(rng.integers(2, 5)):
        fs = rng.uniform(*P['squeak']); L = int(SR * rng.uniform(0.01, 0.03)); tt = np.arange(L) / SR
        add(y, w * 0.12 * np.sin(TAU * fs * tt * (1 + rng.uniform(-0.2, 0.2) * tt / 0.03)) * np.sin(np.pi * tt / tt[-1]) * rng.uniform(0.5, 1), at + int(rng.uniform(0.01, 0.12) * SR))
    lo, hi, d, am = P['tn']; L = int(SR * d)
    env = np.sin(np.linspace(0, np.pi, L)) ** 1.5 * np.exp(-np.linspace(0, 2.5, L))
    add(y, w * am * bp(rng.standard_normal(L), lo, hi) * env, at + int(SR * 0.004))
  y = conv(y, outdoor_ir(rng, tail=0.12 if surface != 'wood' else 0.25, ground_ms=0, wet=0.05))
  return fade(y, 0.3, 120)

# ---------- impacts ----------
def knap(rng):
  n = int(SR * 0.5); y = np.zeros(n); at = int(SR * 0.004)
  add(y, burst(rng, int(SR * 0.002), 1500, 16000, 0.0007) * 1.2, at)  # contact click
  for f in rng.uniform(2600, 8500, 6): add(y, mode(int(SR * 0.04), f, rng.uniform(0.008, 0.03), rng.uniform(0.1, 0.4), rng.uniform(0, TAU)), at)
  for f in rng.uniform(1100, 2200, 2): add(y, mode(int(SR * 0.06), f, rng.uniform(0.02, 0.05), rng.uniform(0.15, 0.3)), at)
  add(y, 0.35 * lp(burst(rng, int(SR * 0.03), 80, 400, 0.012), 400), at)  # hand holding the core
  for _ in range(rng.integers(0, 4)):  # flakes landing
    t2 = at + int(rng.uniform(0.06, 0.25) * SR)
    for f in rng.uniform(4000, 11000, 3): add(y, mode(int(SR * 0.02), f, 0.006, rng.uniform(0.03, 0.1)), t2)
  y = conv(y, outdoor_ir(rng, tail=0.18, wet=0.06)); return fade(y, 0.2, 150)

# ---------- bells ----------
def bell_partials(rng, f0, ratios, amps, decs, strike=0.3, dur=3.0, split=1.5):
  n = int(SR * dur); y = np.zeros(n); at = int(SR * 0.003)
  for r, a, d in zip(ratios, amps, decs):
    f = f0 * r; ds = rng.uniform(0.3, 1.0) * split  # degenerate pair split: slow beating, as in real bells
    add(y, mode(n - at, f - ds / 2, d, a * 0.5, rng.uniform(0, TAU)) + mode(n - at, f + ds / 2, d, a * 0.5, rng.uniform(0, TAU)), at)
  add(y, strike * burst(rng, int(SR * 0.004), 1500, 14000, 0.0015), at); return y
def church_like(rng, f0, dur):
  R = [0.5, 1.0, 1.183, 1.506, 2.0, 2.514, 2.662, 3.011, 4.166]; A = [0.35, 0.55, 0.6, 0.25, 1.0, 0.3, 0.35, 0.25, 0.12]
  D = [dur * 1.0, dur * 0.7, dur * 0.55, dur * 0.4, dur * 0.35, dur * 0.22, dur * 0.2, dur * 0.16, dur * 0.1]
  return bell_partials(rng, f0, R, A, D, strike=0.25, dur=dur * 1.05)
def bicycle_bell(rng):
  f0 = rng.uniform(1900, 2500); R = [1.0, 1.52, 2.27, 2.91, 3.6, 4.4]; A = [0.6, 0.55, 0.6, 0.35, 0.25, 0.15]; D = [0.9, 0.7, 0.5, 0.35, 0.25, 0.18]
  n = int(SR * 1.8); y = np.zeros(n); t = 0.0
  for ring in range(rng.integers(2, 4)):  # thumb lever spins the striker: two quick hits per ring
    for k in range(2):
      add(y, (0.9 - 0.25 * k) * bell_partials(rng, f0, R, A, D, strike=0.6, dur=1.4), int(SR * (t + k * rng.uniform(0.018, 0.028))))
    add(y, 0.25 * burst(rng, int(SR * 0.01), 300, 3000, 0.004), int(SR * max(t - 0.01, 0)))  # thumb lever and spring
    t += rng.uniform(0.11, 0.16)
  return conv(y, outdoor_ir(rng, 0.2, wet=0.06))
def ship_bell(rng): return conv(church_like(rng, rng.uniform(560, 680), 4.5), outdoor_ir(rng, 0.6, wet=0.08))
def hand_bell(rng):
  y = np.zeros(int(SR * 2.4)); f0 = rng.uniform(850, 1050)
  for k in range(rng.integers(2, 4)): add(y, (1 - 0.15 * k) * church_like(rng, f0, 1.8)[:int(SR * 1.9)], int(SR * k * rng.uniform(0.22, 0.3)))
  return conv(y, outdoor_ir(rng, 0.3, wet=0.07))

# ---------- horns, whistles ----------
def source_pulse(f_t, width=0.3):
  ph = np.cumsum(f_t) / SR % 1.0; return (ph < width).astype(float) - width
def resonate(x, peaks):
  y = np.zeros_like(x)
  for f, q, a in peaks: y += a * bp(x, f / (1 + 0.5 / q), f * (1 + 0.5 / q))
  return y
def env_ar(n, a, r):
  e = np.ones(n); A = int(SR * a); R = int(SR * r); e[:A] = np.linspace(0, 1, A) ** 1.5; e[-R:] *= np.linspace(1, 0, R) ** 2; return e
def car_horn(rng):
  d = rng.uniform(0.45, 0.9); n = int(SR * d); y = np.zeros(int(SR * (d + 0.5)))
  for f in (rng.uniform(405, 425), rng.uniform(505, 530)):  # a high and a low disc horn, about a major third apart
    ft = f * (1 + 0.004 * smooth_noise(rng, n, 8)); x = source_pulse(ft, 0.18)
    add(y, resonate(x, [(f, 4, 1.0), (2400, 3, 0.7), (3300, 4, 0.35)]) * env_ar(n, 0.012, 0.03), int(SR * 0.002))
  return fade(conv(hp(y, 200), outdoor_ir(rng, 0.35, wet=0.1)), 0.3, 200)
def bulb_horn(rng):
  y = np.zeros(int(SR * 1.3)); t = 0.02
  for k in range(rng.integers(1, 3)):  # honk (squeeze) or honk-honk
    d = rng.uniform(0.22, 0.32); n = int(SR * d); s = np.linspace(0, 1, n)
    ft = rng.uniform(300, 360) * (1 + 0.12 * np.sin(np.pi * s) - 0.05 * s) * (1 + 0.006 * smooth_noise(rng, n, 25))
    x = source_pulse(ft, 0.12) + 0.08 * rng.standard_normal(n)
    add(y, resonate(x, [(ft.mean(), 3, 0.8), (1250, 2.5, 1.0), (2600, 3, 0.4)]) * env_ar(n, 0.03, 0.05), int(SR * t)); t += d + rng.uniform(0.06, 0.12)
  return fade(conv(hp(y, 180), outdoor_ir(rng, 0.3, wet=0.08)), 0.3, 200)
def klaxon(rng):
  d = rng.uniform(1.0, 1.3); n = int(SR * d); s = np.linspace(0, 1, n)
  rate = 460 * np.clip(np.where(s < 0.35, (s / 0.35) ** 0.6, 1 - 0.55 * (np.clip(s - 0.35, 0, None) / 0.65) ** 1.4), 0.08, None)  # rotor spins up, then the "ga" as it slows
  x = source_pulse(rate * (1 + 0.01 * smooth_noise(rng, n, 30)), 0.08)
  y = resonate(x, [(rate.mean() * 1.0, 2, 0.6), (1050, 5, 1.0), (1900, 4, 0.5), (3100, 4, 0.2)]) * env_ar(n, 0.02, 0.12)
  return fade(conv(hp(np.pad(y, (100, SR // 2)), 150), outdoor_ir(rng, 0.4, wet=0.1)), 0.3, 200)
def siren(rng):
  d = rng.uniform(5.5, 6.5); n = int(SR * d); s = np.arange(n) / SR; per = rng.uniform(3.8, 4.6)
  f = 650 + 650 * (0.5 - 0.5 * np.cos(TAU * s / per)) ** 0.8
  ph = TAU * np.cumsum(f) / SR; x = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.18 * np.sin(3 * ph) + 0.08 * np.sin(5 * ph)
  y = resonate(x, [(1000, 0.7, 1.0), (2800, 2, 0.3)]) * env_ar(n, 0.15, 0.4)
  return fade(conv(np.pad(y, (100, SR // 2)), outdoor_ir(rng, 0.8, wet=0.15)), 0.3, 300)
def siren_loop(rng, n, loop=None):
  """continuous wail (a siren is held while the vehicle runs, so it is a loop): a whole number of rise/fall cycles in
  the LOOP length (not n, which includes the wrap crossfade), so the wrap joins the same pitch"""
  loop = loop or n; s = np.arange(n) / SR; cyc = max(1, round(loop / SR / rng.uniform(3.8, 4.6))); per = loop / SR / cyc
  f = 650 + 650 * (0.5 - 0.5 * np.cos(TAU * s / per)) ** 0.8
  ph = TAU * np.cumsum(f) / SR; x = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.18 * np.sin(3 * ph) + 0.08 * np.sin(5 * ph)
  y = resonate(x, [(1000, 0.7, 1.0), (2800, 2, 0.3)]) + 0.02 * bp(rng.standard_normal(n), 200, 4000)  # faint street air
  return conv(y, outdoor_ir(rng, 0.8, wet=0.15))[:n]
def ship_whistle(rng):
  d = rng.uniform(2.2, 3.2); n = int(SR * d); y = np.zeros(n)
  base = rng.uniform(140, 175)
  for r, a in [(1.0, 1.0), (1.26, 0.8), (1.5, 0.7)]:  # three-chime steam whistle: a chord of open pipes
    f = base * r * (1 + 0.003 * smooth_noise(rng, n, 3)); ph = TAU * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph) + 0.15 * np.sin(4 * ph)
    y += a * tone * (1 + 0.12 * smooth_noise(rng, n, 18))
  steam = bp(rng.standard_normal(n), 600, 5000) * 0.25 * (1 + 0.3 * smooth_noise(rng, n, 10))
  e = env_ar(n, 0.25, 0.5); y = (y + steam) * e
  y = np.pad(y, (100, int(SR * 2.0))); h = outdoor_ir(rng, 1.6, wet=0.25); h[int(SR * rng.uniform(0.35, 0.6))] += 0.25  # harbour echo
  return fade(conv(hp(y, 90), h), 0.3, 400)
def cabin_chime(rng):
  y = np.zeros(int(SR * 2.4)); notes = [rng.choice([1174.7, 1046.5]), 880.0] if rng.random() < 0.5 else [987.8, 784.0]
  for k, f in enumerate(notes):
    add(y, bell_partials(rng, f, [1.0, 2.0, 3.0, 4.2], [1.0, 0.12, 0.05, 0.02], [1.8, 0.9, 0.5, 0.3], strike=0.02, dur=1.9, split=0.4), int(SR * (0.003 + 0.55 * k)))
  room = np.zeros(int(SR * 0.4)); room[0] = 1; t = np.arange(len(room)) / SR; room += 0.08 * rng.standard_normal(len(room)) * np.exp(-6.91 * t / 0.35) * (t > 0.005)
  return fade(conv(lp(y, 6000), room), 0.3, 200)


# ---------- household ----------
def fridge_hum(rng, n, mains=50.0):
  t = np.arange(n) / SR; y = np.zeros(n)
  for h, a in [(1, 0.25), (2, 1.0), (3, 0.35), (4, 0.4), (6, 0.15), (8, 0.08)]:  # compressor motor: mains harmonics, 2x strongest
    y += a * np.sin(TAU * mains * h * t * (1 + 0.0004 * smooth_noise(rng, n, 0.5)) + rng.uniform(0, TAU))
  y *= 0.05 * (1 + 0.05 * smooth_noise(rng, n, 3))
  fan = bp(pink(rng, n), 120, 2500) * 0.02 * (1 + 0.2 * np.sin(TAU * rng.uniform(18, 24) * t))  # condenser fan, blade rate wobble
  y += fan + 0.004 * bp(rng.standard_normal(n), 3000, 8000)
  for at in rng.integers(0, n, rng.poisson(0.3 * n / SR)):  # plastic ticks as it cools
    add(y, 0.08 * burst(rng, int(SR * 0.004), 1500, 7000, 0.0015), at)
  room = outdoor_ir(rng, 0.35, ground_ms=2, wet=0.2); return conv(y, room)
def kettle_boil(rng, n):
  heat = np.ones(n)  # loop = steady rolling boil (heating up is its own one-shot later)
  y = lp(brown(rng, n), 400) * (0.02 + 0.08 * heat) * (1 + 0.3 * smooth_noise(rng, n, 6))
  y += bp(pink(rng, n), 1500, 7000) * 0.03 * np.sin(np.pi * np.clip(heat * 1.3, 0, 1))  # early hiss of nucleating bubbles
  cnt = rng.poisson(300 * n / SR); ats = np.sort(rng.integers(0, n, cnt))
  for at in ats:
    if rng.random() > heat[at] ** 2: continue
    r = rng.uniform(1.5e-3, 6e-3); f0 = 3.26 / r; d = 0.13 * f0 + 0.0072 * f0 ** 1.5; L = int(SR * min(5 / d, 0.05)); tt = np.arange(L) / SR
    add(y, 0.25 * (r / 6e-3) * np.sin(TAU * f0 * (1 + 0.1 * d * tt) * tt) * np.exp(-d * tt), at)
  return conv(y, outdoor_ir(rng, 0.3, ground_ms=2, wet=0.2))
def pour_water(rng):
  d = rng.uniform(2.0, 3.0); n = int(SR * (d + 0.6)); m = int(SR * d); y = np.zeros(n); s = np.linspace(0, 1, m)
  f_res = 280 + 1100 * s ** 1.5  # air column above the water shortens as the cup fills: resonance rises
  stream_n = bp(rng.standard_normal(m), 300, 6000) * 0.25
  col = np.zeros(m)
  for k in range(0, m, 1024):  # moving resonance, blockwise
    fr = f_res[k]; col[k:k + 1024] = bp(stream_n[k:k + 1024 + 0], fr * 0.9, fr * 1.1)[:len(col[k:k + 1024])]
  y[:m] = (0.6 * col + 0.4 * stream_n) * np.minimum(1, np.minimum(s * 20, (1 - s) * 15))
  for at in rng.integers(0, m, rng.poisson(120 * d)):
    r = rng.uniform(1e-3, 4e-3); f0 = 3.26 / r; dd = 0.13 * f0 + 0.0072 * f0 ** 1.5; L = int(SR * min(5 / dd, 0.04)); tt = np.arange(L) / SR
    add(y, 0.15 * np.sin(TAU * f0 * (1 + 0.1 * dd * tt) * tt) * np.exp(-dd * tt), at)
  return fade(conv(y, outdoor_ir(rng, 0.25, ground_ms=2, wet=0.15)), 5, 200)

# ---------- driver ----------
LOOPS = {'amb_wind_meadow': lambda r, n: wind(r, n, 0.35), 'amb_wind_ridge': lambda r, n: wind(r, n, 0.9, whistle=0.5),
         'amb_river_stream': stream, 'amb_rain_light': rain, 'amb_night_crickets': crickets, 'amb_campfire': campfire,
         'fridge_hum': fridge_hum, 'kettle_boil': kettle_boil, 'siren': siren_loop}
SHOTS = {'knap_flint': knap, 'bicycle_bell': bicycle_bell, 'ship_bell': ship_bell, 'bell': hand_bell, 'ship_whistle': ship_whistle,
         'bulb_horn': bulb_horn, 'car_horn': car_horn, 'klaxon': klaxon, 'siren': siren, 'cabin_chime': cabin_chime, 'pour_water': pour_water}

def make(cue, out, seed=1209):
  d = os.path.join(out, cue['id']); os.makedirs(d, exist_ok=True); files = []
  if cue['id'] in LOOPS:
    for k in range(cue.get('n', 1)):
      rng = np.random.default_rng(seed + k); n = int(SR * cue['dur']); xf = int(SR * 2.0)
      y = LOOPS[cue['id']](rng, n + xf, **({'loop': n} if cue['id'] == 'siren' else {})); y = mic(rng, y); y = loopify(y, n, xf)
      y = normalise(y - y.mean(), cue['lufs'], loop=True); files.append(y)
  elif cue.get('music'):
    import players, compose, tempfile
    for k in range(cue.get('n', 1)):
      rng = np.random.default_rng(seed + 7 * k); tmp = tempfile.mktemp(suffix='.wav')
      info = compose.render(cue['music']['style'], seed + 31 * k + 3, tmp); x, _ = sf.read(tmp); os.remove(tmp)
      y = getattr(players, cue['music']['player'])(rng, x); y = mic(rng, y, -70)
      y = normalise(y - y.mean(), cue['lufs']); y = fade(y, 5, 1500); files.append(y)
      log = os.path.join(out, 'music_log.json'); L = json.load(open(log)) if os.path.exists(log) else {}
      L['%s_%d' % (cue['id'], k + 1)] = info; json.dump(L, open(log, 'w'), indent=1)
  else:
    fn = SHOTS.get(cue['id']) or (lambda r: footstep(r, cue['surface']) if 'surface' in cue else None)
    for k in range(cue.get('n', 1)):
      rng = np.random.default_rng(seed + 100 * k); y = fn(rng)
      if y is None: return []
      y = mic(rng, y, -75); y = y - np.linspace(y[0], 0, len(y)) if abs(y[0]) > 0 else y
      y = normalise(y, cue['lufs']); y = fade(y - np.mean(y) * np.hanning(len(y)) / np.mean(np.hanning(len(y))), 0.5, 40); files.append(y)
  paths = []
  for k, y in enumerate(files):
    p = os.path.join(d, '%s_%d.wav' % (cue['id'], k + 1)); sf.write(p, y.astype(np.float32), SR, subtype='PCM_24'); paths.append(p)
  return paths

if __name__ == '__main__':
  cues = json.load(open(sys.argv[1]))['cues']; out = sys.argv[2]; only = set(sys.argv[3:])
  for c in cues:
    if only and c['id'] not in only: continue
    if c['source'] != 'synth': continue
    ps = make(c, out); print(c['id'], len(ps), 'files', flush=True)
