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
    lo, hi, d, am = P['tn']; L = min(int(SR * d * 2.5), n - at - int(SR * 0.004)); x = np.arange(L) / SR
    # rise, then a plain exponential decay to ~-75 dB (the old sin-window closed from -40 dB to silence in 30 ms: the
    # 13 Dec CPU pre-check sheet showed every synth step with a hard edge at ~0.3 s)
    env = (1 - np.exp(-x / (0.15 * d))) * np.exp(-x / (d / 3.5))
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
  # moving resonance = a blend of fixed band-passes run over the WHOLE signal, weights following f_res (log-frequency
  # interpolation). Filtering per 1024-sample block restarted the filter state at every block edge: a click ~47 times a second.
  cs = np.geomspace(260, 1450, 9); bands = [bp(stream_n, c * 0.9, c * 1.1) for c in cs]
  pos = np.interp(np.log(f_res), np.log(cs), np.arange(len(cs))); col = np.zeros(m)
  for i, band in enumerate(bands): col += np.clip(1 - np.abs(pos - i), 0, 1) * band
  y[:m] = (0.6 * col + 0.4 * stream_n) * np.minimum(1, np.minimum(s * 20, (1 - s) * 15))
  for at in rng.integers(0, m, rng.poisson(120 * d)):
    r = rng.uniform(1e-3, 4e-3); f0 = 3.26 / r; dd = 0.13 * f0 + 0.0072 * f0 ** 1.5; L = int(SR * min(5 / dd, 0.04)); tt = np.arange(L) / SR
    add(y, 0.15 * np.sin(TAU * f0 * (1 + 0.1 * dd * tt) * tt) * np.exp(-dd * tt), at)
  return fade(conv(y, outdoor_ir(rng, 0.25, ground_ms=2, wet=0.15)), 5, 200)

# ---------- era I camp and tools (the Band's own things: household/camp.py, devices/recipes_era1_kit.py) ----------
# Shared parts: ring() = a bank of two-pole resonators (an object's modes); impulses() = an event train placed sample-
# exact; stick_slip() = friction as a train of slips whose rate follows pressure and speed (Akay 2002, "Acoustics of
# friction", JASA 111), heard through the modes of what is rubbed; bubble() = Minnaert resonance (as stream()).
def ring(x, modes):
  """x through a bank of resonators: modes = [(f, dec, amp)], dec = 60 dB decay time (s)"""
  y = np.zeros(len(x))
  for f, dec, a in modes:
    if f >= SR / 2 - 200: continue
    r = np.exp(-6.91 / (dec * SR)); w = TAU * f / SR
    y += a * (1 - r) * ss.lfilter([1.0], [1.0, -2 * r * np.cos(w), r * r], x)
  return y
def impulses(n, times, amps):
  x = np.zeros(n)
  for t, a in zip(times, amps):
    i = int(t * SR)
    if 0 <= i < n: x[i] += a
  return x
def stick_slip(rng, n, rate, amp, jitter=0.25):
  """slip events: instantaneous rate (Hz, array) and loudness (array) per sample; jitter = randomness of each slip"""
  ph = np.cumsum(rate * (1 + jitter * rng.standard_normal(n) * 0.2)) / SR; k = np.nonzero(np.diff(np.floor(ph)) > 0)[0]
  x = np.zeros(n); x[k] = amp[k] * rng.lognormal(0, jitter, len(k)); return x
def bubble(rng, r, a, chirp=(0.05, 0.3)):
  f0 = 3.26 / r; d = 0.13 * f0 + 0.0072 * f0 ** 1.5; L = int(SR * min(6.0 / d, 0.12)); t = np.arange(L) / SR
  f = f0 * (1 + rng.uniform(*chirp) * d * t); return a * np.sin(TAU * np.cumsum(f) / SR) * np.exp(-d * t)

def boil_stones(rng):
  """a stone from the coals (~450 C) dropped into water in a bark bucket: the splash and gulp of big bubbles, a
  Leidenfrost crackle while a steam film still wraps the stone, then nucleate boiling that dies as the stone cools"""
  d = rng.uniform(3.2, 4.2); n = int(SR * d); y = np.zeros(n); t = np.arange(n) / SR; t0 = 0.012
  add(y, 0.7 * burst(rng, int(SR * 0.06), 300, 6000, 0.03), int(SR * t0))   # entry splash
  for _ in range(rng.integers(3, 7)): add(y, bubble(rng, rng.uniform(3e-3, 9e-3), rng.uniform(0.25, 0.6)), int(SR * (t0 + rng.uniform(0.005, 0.06))))
  add(y, 0.5 * ring(impulses(int(SR * 0.3), [0.0], [1.0]), [(rng.uniform(140, 200), 0.05, 1.0), (rng.uniform(380, 520), 0.03, 0.5)]), int(SR * (t0 + rng.uniform(0.09, 0.16))))  # stone on the bucket floor
  cool = rng.uniform(0.5, 0.8); film = rng.uniform(0.2, 0.35); on = np.clip((t - t0 - 0.02) / 0.04, 0, 1); tc = np.clip(t - t0, 0, None)
  heat = on * (0.88 * np.exp(-tc / cool) + 0.12 * np.exp(-tc / (3.5 * cool)))   # the stone's skin cools fast, its core slowly
  crack_rate = 2400 * on * np.exp(-np.clip(t - t0, 0, None) / film)   # film boiling: tiny vapour bursts at the stone
  for at in np.nonzero(rng.random(n) < crack_rate / SR)[0]:
    L = int(SR * rng.uniform(0.0004, 0.002)); lo = rng.uniform(1500, 5000)
    add(y, 0.05 * rng.pareto(3.0) * burst(rng, L, lo, min(lo * 2.5, 10000), L / SR * 0.4), at)
  bub_rate = 700 * heat   # nucleate boiling: bubbles grow on the stone and collapse in the cooler water
  for at in np.nonzero(rng.random(n) < bub_rate / SR)[0]:
    add(y, bubble(rng, rng.uniform(0.6e-3, 3e-3), 0.2 * rng.uniform(0.3, 1.0) * heat[at] ** 0.5), at)
  y += bp(rng.standard_normal(n), 2500, 9000) * 0.025 * heat ** 2 * (1 + 0.4 * smooth_noise(rng, n, 9))   # steam hiss
  y += lp(brown(rng, n), 260) * 0.12 * heat * (1 + 0.5 * smooth_noise(rng, n, 5))   # churning water
  return fade(conv(y, outdoor_ir(rng, 0.2, ground_ms=2, wet=0.08)), 0.3, 250)

def adze_chop(rng):
  """knee-hafted greenstone adze dressing a green log: contact click, the log's bending modes, fibres tearing, the
  haft's thud into the hand, sometimes a chip landing"""
  n = int(SR * 0.8); y = np.zeros(n); at = int(SR * 0.004); v = rng.uniform(0.7, 1.0)
  add(y, v * 1.0 * burst(rng, int(SR * 0.0025), 1500, 12000, 0.0009), at)
  fl = rng.uniform(170, 260); logm = [(fl * r, dec, a) for r, dec, a in [(1.0, 0.09, 1.0), (2.33, 0.06, 0.6), (3.9, 0.04, 0.45), (5.7, 0.03, 0.3), (8.1, 0.02, 0.2)]]
  add(y, v * 3.0 * ring(impulses(int(SR * 0.4), [0.0], [1.0]), [(f * rng.uniform(0.95, 1.05), dec, a) for f, dec, a in logm]), at)
  add(y, v * 0.9 * lp(burst(rng, int(SR * 0.05), 60, 700, 0.02), 700), at)   # the haft into the hand: dull low thud
  for _ in range(rng.integers(2, 6)):   # fibres parting under the edge
    L = int(SR * rng.uniform(0.001, 0.004)); lo = rng.uniform(700, 3000)
    add(y, v * 0.25 * rng.uniform(0.3, 1) * burst(rng, L, lo, lo * 3, L / SR * 0.5), at + int(SR * rng.uniform(0.002, 0.03)))
  if rng.random() < 0.6:   # a chip lands on the trodden ground
    add(y, 0.06 * ring(impulses(int(SR * 0.1), [0.0], [1.0]), [(rng.uniform(1400, 2600), 0.02, 1.0), (rng.uniform(3500, 5500), 0.012, 0.6)]), int(SR * rng.uniform(0.18, 0.4)))
  return conv(y, outdoor_ir(rng, 0.22, wet=0.07))

def drum_frame(rng, f01=64.2 * 0.85):
  """single-headed rawhide frame drum, 414 mm head (devices frame_drum: f01 = 64.2 Hz for an ideal membrane; air loads
  a real head 10-25 % lower, here 15 %). Modes are circular-membrane Bessel zeros; the strike point (r/a) sets which
  ring; the padded beater's contact time rolls off the top; rawhide pitch falls a little as a loud stroke dies
  (tension modulation)."""
  from scipy.special import jn_zeros, jv
  n = int(SR * 1.4); y = np.zeros(n); at = int(SR * 0.003); v = rng.uniform(0.6, 1.0); rr = rng.uniform(0.25, 0.75)
  load = {(0, 1): 1.0, (1, 1): 0.94 / 0.85, (2, 1): 0.97 / 0.85, (0, 2): 0.96 / 0.85}   # relative to the loaded (0,1)
  j01 = jn_zeros(0, 1)[0]; tau = rng.uniform(0.0018, 0.0032); tt = np.arange(n - at) / SR
  bend = 1 + 0.05 * v * np.exp(-tt / 0.06)
  for m in range(0, 11):   # every mode under 2.5 kHz: the head's upper modes carry its 'skin'
    for k, j in enumerate(jn_zeros(m, 5)):
      f = f01 * j / j01 * load.get((m, k + 1), 0.98 / 0.85)
      if f > 2500: continue
      a = abs(jv(m, j * rr)) * (1.0 if m == 0 and k == 0 else 0.8 / (1 + 0.3 * (m + k))) / (1 + (f * tau) ** 2)
      dec = 0.42 * (f01 / f) ** 0.55 * rng.uniform(0.9, 1.1)
      ph = TAU * np.cumsum(f * bend) / SR + rng.uniform(0, TAU)
      add(y, v * a * np.sin(ph) * np.exp(-6.91 * tt / dec) * (1 - np.exp(-tt / 0.0008)), at)
  add(y, v * 0.25 * lp(burst(rng, int(SR * 0.03), 40, 900, 0.008), 900), at)   # beater thud
  add(y, v * 0.12 * burst(rng, int(SR * 0.025), 180, 1400, 0.006), at)   # the hide's own slap under the beater
  add(y, v * 0.05 * ring(impulses(int(SR * 0.2), [0.0], [1.0]), [(rng.uniform(650, 800), 0.03, 1.0), (rng.uniform(1500, 1800), 0.02, 0.6)]), at)  # ash hoop
  return conv(y, outdoor_ir(rng, 0.3, wet=0.08))

RATTLE_MODES = [(2580, 0.018, 1.0), (960, 0.03, 0.7), (1420, 0.025, 0.6), (1880, 0.02, 0.5), (3300, 0.012, 0.45), (4250, 0.01, 0.3)]
def rattle_rawhide(rng, modes=RATTLE_MODES, pebbles=12, shell=1.0):
  """rawhide globe rattle with a dozen river pebbles (devices rawhide_rattle): shakes as particle collisions heard
  through the dry globe's modes, the lowest cavity mode at ka = 2.08 for the 44 mm inner radius (PhISEM: Cook 1997,
  'Physically informed sonic modeling', CMJ 21)"""
  d = rng.uniform(1.1, 1.6); n = int(SR * (d + 0.4)); hits, amps = [], []; t = 0.02; per = rng.uniform(0.16, 0.24)
  for s in range(rng.integers(3, 7)):   # each reversal of the hand throws the pebbles against the far wall
    e = rng.uniform(0.6, 1.0) * (0.75 if s % 2 else 1.0); k = rng.poisson(pebbles * 1.3 * e)
    hits += list(t + np.abs(rng.gamma(1.5, 0.018, k))); amps += list(e * rng.pareto(3.0, k) * 0.5)
    t += per * rng.uniform(0.85, 1.15)
    if t > d: break
  x = impulses(n, hits, amps); fm = [(f * rng.uniform(0.98, 1.02), dec, a) for f, dec, a in modes]
  y = shell * 2.5 * ring(x, fm)
  for h, a in zip(hits, amps):   # pebble on pebble: a bright tick
    if rng.random() < 0.35: add(y, 0.4 * a * burst(rng, int(SR * 0.0015), 3000, 10000, 0.0006), int(h * SR))
  return fade(conv(y, outdoor_ir(rng, 0.15, wet=0.05)), 0.3, 120)

def beads_clack(rng):
  """a string of shell and tooth beads lifted, worn or taken off: light collisions, thin shell rings high, teeth duller,
  over the soft rustle of the hide cord"""
  d = rng.uniform(0.9, 1.5); n = int(SR * (d + 0.3)); y = np.zeros(n); t = np.arange(n) / SR
  moves = sorted(rng.uniform(0.02, d - 0.15, rng.integers(2, 5)))
  for m in moves:
    k = rng.integers(4, 14); ts = m + np.abs(rng.gamma(1.4, 0.03, k))
    for h in ts:
      a = 0.3 * rng.pareto(3.0) * rng.uniform(0.5, 1)
      if rng.random() < 0.6: md = [(rng.uniform(3200, 4200), 0.008, 1.0), (rng.uniform(5600, 7200), 0.005, 0.7), (rng.uniform(8800, 10500), 0.003, 0.4)]   # shell
      else: md = [(rng.uniform(2100, 2900), 0.005, 1.0), (rng.uniform(4300, 5200), 0.003, 0.5)]   # tooth
      add(y, a * 60 * ring(impulses(int(SR * 0.04), [0.0], [1.0]), md), int(h * SR))
  cord = sum(np.exp(-((t - m - 0.05) / 0.08) ** 2) for m in moves)
  y += bp(rng.standard_normal(n), 900, 5500) * 0.004 * cord
  return fade(conv(y, outdoor_ir(rng, 0.12, wet=0.04)), 0.3, 150)

FLUTE_F0, FLUTE_CENTS = 551.7, [0, 231, 471, 702, 933, 1200]   # devices bone_flute: notes from acoustics.design_flute
def flute_bone(rng, f0=FLUTE_F0, cents=FLUTE_CENTS):
  """a phrase on the rim-blown bone flute in Veyra's five-step scale: breathy air-jet tone (all harmonics, open at both
  ends), a chiff and a scoop up to pitch at each new breath, slow vibrato that grows on held notes, and wind noise
  shaped by the bore's own resonances"""
  scale = [f0 * 2 ** (c / 1200) for c in cents]; k = rng.integers(1, 4); notes = []; durs = []
  for i in range(rng.integers(4, 8)):   # a small walking melody: steps mostly, an occasional leap, ends low
    k = int(np.clip(k + rng.choice([-1, 1, 1, -2, 2, 0], p=[0.3, 0.3, 0.1, 0.1, 0.1, 0.1]), 0, 5)); notes.append(k)
    durs.append(rng.choice([0.28, 0.42, 0.56, 0.84]))
  notes[-1] = rng.choice([0, 2]); durs[-1] = rng.uniform(0.9, 1.3)
  pre = 0.04; tot = pre + sum(durs) + 0.5; n = int(SR * tot); f = np.zeros(n); amp = np.zeros(n); chiff = np.zeros(n); t = pre
  breath_at = {0} | {i for i in range(1, len(notes)) if rng.random() < 0.3}
  for i, (k, dd) in enumerate(zip(notes, durs)):
    s, e = int(t * SR), int((t + dd) * SR); L = e - s; tt = np.arange(L) / SR; fi = scale[k]
    if i in breath_at: scoop = 1 - 0.025 * np.exp(-tt / 0.05); a0 = np.clip(tt / 0.05, 0, 1); add(chiff, np.exp(-tt[:int(SR * 0.06)] / 0.015), s)
    else:
      fp = f[s - 1] if s else fi; g = np.exp(-tt / 0.018); scoop = (fp / fi) * g + (1 - g); a0 = 0.85 + 0.15 * np.clip(tt / 0.03, 0, 1)
    vib = 1 + (0.006 + 0.004 * rng.random()) * np.clip((tt - 0.18) / 0.3, 0, 1) * np.sin(TAU * rng.uniform(4.4, 5.4) * tt + rng.uniform(0, TAU))
    rel = np.clip((dd - tt) / (0.05 if i + 1 not in breath_at else 0.03), 0, 1) if i < len(notes) - 1 else np.clip((dd - tt) / 0.25, 0, 1)
    f[s:e] = fi * scoop * vib; amp[s:e] = a0 * rel * (1 - 0.08 * k / 5) * (1 + 0.05 * np.sin(TAU * 0.7 * tt))
    t += dd
  f[f == 0] = scale[0]; amp = ss.sosfiltfilt(ss.butter(2, 60 / (SR / 2), output='sos'), amp)
  ph = TAU * np.cumsum(f) / SR; tone = np.zeros(n)
  for h, a in [(1, 1.0), (2, 0.42), (3, 0.2), (4, 0.09), (5, 0.05), (6, 0.025)]: tone += a * np.sin(h * ph + 0.3 * h)
  air = rng.standard_normal(n); jet = np.zeros(n)
  for h in (1, 2, 3):   # turbulence the bore resonates: narrow noise riding on each harmonic
    nb = lp(rng.standard_normal(n), 50 * h) + 1j * lp(rng.standard_normal(n), 50 * h); jet += np.real(nb * np.exp(1j * h * ph)) * (0.9 / h)
  y = amp * (tone + 0.9 * jet / (np.std(jet) + 1e-9) * 0.35 + 0.05 * bp(air, 700, 6000)) + 0.4 * chiff * bp(air, 1500, 7000)
  return fade(conv(hp(y, 200), outdoor_ir(rng, 0.35, wet=0.1)), 2, 300)

def spear_throw(rng):
  """a dart cast with the spear-thrower: the arm's swing, the spur leaving the dart's cupped butt, then the 1.6 m
  shaft flying off. The shaft sheds an Aeolian tone (Strouhal 0.2 v/d), the fletching flutters, and as it leaves the
  thrower the pitch falls (Doppler), the level falls with distance and the air takes the highs"""
  d = 1.9; n = int(SR * d); y = np.zeros(n); t = np.arange(n) / SR; tr = rng.uniform(0.2, 0.28)
  sw = np.clip(1 - ((t - tr + 0.1) / 0.13) ** 2, 0, None) ** 2   # arm swing swell peaking just before release
  y += sw * (bp(pink(rng, n), 150, 2200) * 0.5 + bp(rng.standard_normal(n), 1500, 5000) * 0.08)
  add(y, 0.35 * burst(rng, int(SR * 0.003), 1500, 7000, 0.001) + 0.25 * ring(impulses(int(SR * 0.003), [0.0], [1.0]), [(rng.uniform(850, 1100), 0.015, 1.0)])[:int(SR * 0.003)], int(tr * SR))
  add(y, 0.25 * ring(impulses(int(SR * 0.08), [0.0], [1.0]), [(rng.uniform(850, 1100), 0.015, 1.0), (rng.uniform(2300, 2800), 0.01, 0.5)]), int(tr * SR))   # antler spur and board
  v = rng.uniform(22, 30); dia = rng.uniform(0.009, 0.011); fs0 = 0.2 * v / dia; tf = np.clip(t - tr, 0, None)
  dist = 1.0 + v * tf; dop = 343.0 / (343.0 + v * np.clip(tf / 0.15, 0, 1))
  fm = fs0 * dop * (1 + 0.02 * np.sin(TAU * rng.uniform(11, 17) * tf))   # the light shaft flexes as it flies
  z = lp(rng.standard_normal(n), fs0 / 12) + 1j * lp(rng.standard_normal(n), fs0 / 12); z /= np.std(z) + 1e-9
  aeol = np.real(z * np.exp(1j * TAU * np.cumsum(fm) / SR))
  flut = bp(rng.standard_normal(n), 700, 3800) * (0.6 + 0.4 * np.sin(TAU * rng.uniform(40, 70) * tf))
  g = (t > tr) * np.clip(tf / 0.03, 0, 1) / dist
  dart = g * (0.55 * aeol + 0.35 * flut)
  # air absorption: the cutoff falls as the dart gets further away (a smooth blend of fixed low-passes, no block edges)
  fc = np.clip(9000 / (1 + 0.12 * dist), 1200, 9000); cuts = [9000, 5000, 3000, 1800, 1200]
  pos = np.interp(np.log(fc), np.log(cuts[::-1]), np.arange(len(cuts))[::-1]); out = np.zeros(n)
  for i, c_ in enumerate(cuts): out += np.clip(1 - np.abs(pos - i), 0, None) * lp(dart, c_, 1)
  dart = out
  return fade(conv(y + dart, outdoor_ir(rng, 0.4, wet=0.1)), 0.3, 350)

def tally_notch(rng):
  """a flint flake sawn across a hazel tally stick to cut a notch: each stroke a run of stick-slips whose rate follows
  the hand's speed, heard through the stick's bending modes, then the chip flicked off"""
  d = rng.uniform(1.2, 1.8); n = int(SR * (d + 0.3)); y = np.zeros(n); t = 0.03
  sm = [(rng.uniform(560, 680), 0.012, 1.0), (rng.uniform(1550, 1800), 0.008, 0.7), (rng.uniform(3000, 3400), 0.006, 0.5), (rng.uniform(5000, 5600), 0.004, 0.3)]   # held in the hand: damped
  while t < d - 0.2:
    L = int(SR * rng.uniform(0.11, 0.22)); s = np.sin(np.linspace(0, np.pi, L)); pres = rng.uniform(0.6, 1.0)
    x = stick_slip(rng, L, 350 + 650 * s * pres, s * pres, 0.4); seg = 2.0 * ring(x, sm) + 0.3 * bp(rng.standard_normal(L), 2500, 9000) * s * pres * 0.6
    add(y, seg, int(t * SR)); t += L / SR + rng.uniform(0.03, 0.09)
  add(y, 0.25 * ring(impulses(int(SR * 0.05), [0.0], [1.0]), [(rng.uniform(2500, 3500), 0.008, 1.0)]), int(SR * min(t + 0.05, d)))   # chip flicked off
  return fade(conv(y, outdoor_ir(rng, 0.12, wet=0.05)), 0.3, 150)

def honey_comb(rng):
  """wild honeycomb broken by hand: wax cells crushing in a soft crackle, honey strands pulling apart in sticky pops,
  slow drips onto the leaves it lies on"""
  d = rng.uniform(1.8, 2.6); n = int(SR * d); y = np.zeros(n); t = np.arange(n) / SR; b0 = rng.uniform(0.05, 0.15); bl = rng.uniform(0.4, 0.8)
  rate = 320 * np.clip((t - b0) / 0.05, 0, 1) * np.exp(-np.clip(t - b0, 0, None) / (bl / 2.5))
  wax = np.zeros(n)
  for at in np.nonzero(rng.random(n) < rate / SR)[0]:
    L = int(SR * rng.uniform(0.0015, 0.006)); lo = rng.uniform(700, 3000)   # soft wax: no hard ticks
    add(wax, 0.05 * rng.lognormal(0, 0.5) * burst(rng, L, lo, min(lo * 2.2, 6000), L / SR * 0.5), at)
  y += lp(wax, 5000, 4)   # a crushed cell has no sharp edge: nothing above the cells' own band
  for _ in range(rng.integers(3, 8)):   # sticky separation: a small suction pop that rises in pitch
    L = int(SR * 0.04); tt = np.arange(L) / SR; f = rng.uniform(150, 380) * (1 + 3 * tt / 0.04)
    add(y, rng.uniform(0.05, 0.12) * np.sin(TAU * np.cumsum(f) / SR) * np.exp(-tt / 0.008) * (1 - np.exp(-tt / 0.002)), int(SR * (b0 + rng.uniform(0.05, bl + 0.2))))
  for _ in range(rng.integers(2, 5)):   # drips onto a leaf
    add(y, 0.12 * ring(impulses(int(SR * 0.1), [0.0], [1.0]), [(rng.uniform(380, 700), 0.04, 1.0), (rng.uniform(1100, 1600), 0.02, 0.4)]) + 0.04 * np.pad(lp(burst(rng, int(SR * 0.01), 80, 1500, 0.004), 1500), (0, int(SR * 0.09))), int(SR * rng.uniform(b0 + bl * 0.6, d - 0.25)))
  y += bp(rng.standard_normal(n), 400, 2500) * 0.01 * np.exp(-((t - b0 - bl / 2) / bl) ** 2)   # hands on the wax
  return fade(conv(y, outdoor_ir(rng, 0.15, wet=0.05)), 0.3, 200)

def awl_hide(rng):
  """sewing with the bone awl: the point pressed into smoked hide creaks (stick-slip through the hide's damped
  modes), pops through, then the sinew drawn after it rasps through the hole"""
  d = rng.uniform(1.4, 2.0); n = int(SR * d); y = np.zeros(n); t0 = 0.03
  hm = [(rng.uniform(260, 340), 0.03, 1.0), (rng.uniform(700, 850), 0.02, 0.7), (rng.uniform(1500, 1800), 0.012, 0.4), (rng.uniform(2600, 3100), 0.008, 0.25)]
  L = int(SR * rng.uniform(0.25, 0.45)); s = np.linspace(0, 1, L); press = s ** 1.5
  add(y, 3.0 * ring(stick_slip(rng, L, 140 + 260 * press, 0.3 + 0.7 * press, 0.3), hm), int(t0 * SR))
  tp = t0 + L / SR; add(y, 0.5 * burst(rng, int(SR * 0.008), 400, 3500, 0.003) + 0.3 * np.pad(lp(burst(rng, int(SR * 0.004), 60, 500, 0.002), 500), (0, int(SR * 0.004))), int(tp * SR))   # through
  ts = tp + rng.uniform(0.15, 0.3); L2 = int(SR * rng.uniform(0.35, 0.6)); s2 = np.sin(np.linspace(0, np.pi, L2))
  sinew = 1.2 * ring(stick_slip(rng, L2, 600 + 900 * s2, s2, 0.5), [(f * 1.6, dec, a) for f, dec, a in hm]) + bp(rng.standard_normal(L2), 1200, 6000) * 0.03 * s2
  add(y, sinew, int(ts * SR))
  return fade(conv(y, outdoor_ir(rng, 0.12, wet=0.04)), 0.3, 150)

def spit_turn(rng):
  """the green-wood roasting spit turned a quarter in its forked posts: a low wood-on-wood creak (stick-slip through
  the fork's modes), ending as the spit drops back into its seat with a small knock"""
  d = rng.uniform(1.0, 1.6); n = int(SR * (d + 0.4)); y = np.zeros(n)
  fm = [(rng.uniform(230, 290), 0.06, 1.0), (rng.uniform(480, 560), 0.05, 0.8), (rng.uniform(880, 980), 0.035, 0.5), (rng.uniform(1450, 1650), 0.02, 0.3)]
  L = int(SR * d); s = np.linspace(0, 1, L); sp = np.sin(np.pi * s) ** 0.6 * (1 + 0.3 * smooth_noise(rng, L, 3))
  add(y, 2.5 * ring(stick_slip(rng, L, 70 + 160 * np.clip(sp, 0, None), np.clip(sp, 0, None), 0.35), fm), int(SR * 0.02))
  add(y, 0.4 * ring(impulses(int(SR * 0.3), [0.0], [1.0]), [(f, dec * 1.5, a) for f, dec, a in fm]), int(SR * (0.02 + d)))
  return fade(conv(y, outdoor_ir(rng, 0.2, wet=0.06)), 0.3, 200)

# ---------- driver ----------
def intercom(rng):
  """an intercom / PA key-up: button click, a short burst of band-limited line hiss (300-3400 Hz, like a speaker line),
  a soft two-tone attention chime through the same small speaker, and the release click"""
  n = int(SR * 1.6); y = np.zeros(n)
  def click(at, a): add(y, a * hp(rng.standard_normal(int(SR * 0.004)), 1500) * np.exp(-np.arange(int(SR * 0.004)) / 40), at)
  click(int(SR * 0.02), 0.5)
  h0, h1 = int(SR * 0.05), int(SR * 1.35); hiss = bp(rng.standard_normal(h1 - h0), 300, 3400) * 0.03; y[h0:h1] += hiss * np.minimum(1, np.minimum(np.arange(h1 - h0), np.arange(h1 - h0)[::-1]) / 480)
  f1 = rng.choice([659.3, 698.5]); f2 = f1 * 0.8
  for at, f in [(0.18, f1), (0.55, f2)]:
    m = int(SR * 0.7); t = np.arange(m) / SR; tone = (np.sin(TAU * f * t) + 0.3 * np.sin(TAU * 2 * f * t)) * np.exp(-t / 0.35) * np.minimum(1, t / 0.004)
    add(y, 0.35 * tone, int(SR * at))
  click(int(SR * 1.36), 0.4)
  y = bp(y, 280, 3600)  # the small speaker
  return fade(conv(y, outdoor_ir(rng, 0.15, ground_ms=1, wet=0.1)), 0.5, 80)

# ---------- Veyra's own (no real recording exists: synth_only, technical gates + sheet; original designs) ----------
def time_freeze(rng):
  """Freeze: the world's sound is pulled up into a glassy shimmer and stops dead on a struck crystalline chord"""
  n = int(SR * 1.6); t = np.arange(n) / SR; y = np.zeros(n); stop = int(SR * 0.55)
  sw = hp(rng.standard_normal(stop), 400) * np.linspace(0, 1, stop) ** 2; f = 300 * 2 ** (np.linspace(0, 3.2, stop))
  ph = TAU * np.cumsum(f) / SR; y[:stop] = 0.25 * sw * (0.6 + 0.4 * np.sin(ph)) + 0.15 * np.sin(ph) * np.linspace(0, 1, stop) ** 3
  base = rng.uniform(820, 900)
  for r, a, dec in [(1.0, 1.0, 0.9), (1.5, 0.6, 0.7), (2.76, 0.4, 0.45), (4.07, 0.25, 0.3), (5.4, 0.15, 0.2)]:
    y += a * 0.35 * mode(n, base * r * (1 + 0.002 * rng.standard_normal()), dec, 1.0, rng.uniform(0, TAU), stop)
  y[stop:stop + 64] += 0.5 * rng.standard_normal(64) * np.exp(-np.arange(64) / 12)
  return fade(conv(y, outdoor_ir(rng, 0.9, wet=0.25)), 0.5, 300)

def time_rewind(rng):
  """Rewind: a gust of the last moment played backwards, rising to the point it snaps back"""
  n = int(SR * 1.3); src = bp(rng.standard_normal(n), 200, 7000) * (1 + 0.6 * smooth_noise(rng, n, 14))
  env = np.exp(-np.arange(n) / (0.25 * SR)); hit = src * env
  for k in rng.integers(0, n // 2, 18): hit[k:k + 200] += 0.6 * np.sin(TAU * rng.uniform(300, 2500) * np.arange(min(200, n - k)) / SR) * np.exp(-np.arange(min(200, n - k)) / 60)
  y = conv(hit, outdoor_ir(rng, 0.6, wet=0.3))[::-1]  # reversed: swells up, the reverb arrives before the sound
  y = y * (1 + 0.5 * np.sin(TAU * np.cumsum(np.linspace(4, 22, n)) / SR))  # tape-like flutter speeding up
  return fade(np.r_[y, np.zeros(int(SR * 0.3))], 20, 120)

def time_echo(rng):
  """Echo: one soft pulse that repeats a beat late, each repeat higher and thinner (a moment copied forward)"""
  n = int(SR * 2.2); y = np.zeros(n); f0 = rng.uniform(220, 260)
  for k in range(5):
    at = int(SR * (0.02 + 0.32 * k)); g = 0.75 ** k; f = f0 * (1.12 ** k)
    add(y, g * mode(int(SR * 0.6), f, 0.25, 1.0, 0.0, 0) + g * 0.3 * mode(int(SR * 0.6), f * 3.01, 0.12, 1.0, 0.0, 0), at)
    add(y, g * 0.15 * hp(rng.standard_normal(int(SR * 0.04)), 2000 + 800 * k) * np.exp(-np.arange(int(SR * 0.04)) / 300), at)
  return fade(conv(y, outdoor_ir(rng, 1.0, wet=0.3)), 1.0, 300)

def highward_hum(rng, n):
  """Highward's lift-mineral hum: a deep, steady chord with slow beating partials and a breath of high air (a loop)"""
  t = np.arange(n) / SR; f0 = 55.0; y = np.zeros(n)
  for r, a in [(1, 1.0), (2, 0.5), (3, 0.3), (4.98, 0.12), (7.02, 0.06)]:
    beat = 1 + 0.25 * np.sin(TAU * t * (0.07 * r) + rng.uniform(0, TAU))  # slow drift, whole cycles not needed: loopify blends
    y += a * beat * np.sin(TAU * f0 * r * t + rng.uniform(0, TAU))
  air = bp(rng.standard_normal(n), 3000, 9000) * 0.03 * (1 + 0.5 * smooth_noise(rng, n, 0.3))
  return 0.3 * y + air

def hospital_monitor(rng, n, loop=None):
  """a bedside patient monitor: a soft ~1 kHz beep on every heartbeat (about 72 a minute, a whole number of beats per
  loop so the loop never stutters), small-speaker band, a faint fan under it"""
  L = loop or n; beats = max(1, round(L / (SR * 60 / rng.uniform(66, 78)))); per = L / beats; f = rng.choice([880.0, 960.0, 1000.0])
  y = np.zeros(n); m = int(SR * 0.09); t = np.arange(m) / SR
  tone = (np.sin(TAU * f * t) + 0.15 * np.sin(TAU * 3 * f * t)) * np.minimum(1, t / 0.003) * np.minimum(1, (t[::-1]) / 0.012)
  k = 0
  while int(k * per) < n:
    at = int(k * per); add(y, 0.3 * tone[:n - at] * (1 + 0.03 * rng.standard_normal()), at); k += 1
  y = bp(y, 400, 5000)
  fan = lp(rng.standard_normal(n), 900) * 0.004
  return y + fan

def dimension_door(rng):
  """Veyra's dimension door opening: air pulled inward (a rising filtered rush), a low pressure thump as the frame
  locks, then a soft two-note ring from the far side (original design; nothing real to match)"""
  n = int(SR * 2.4); y = np.zeros(n); t = np.arange(n) / SR; m = int(SR * 0.9)
  rush = bp(rng.standard_normal(m), 150, 6000) * np.linspace(0, 1, m) ** 2.5
  sweep = np.sin(TAU * np.cumsum(np.geomspace(60, 420, m)) / SR) * np.linspace(0, 1, m) ** 3
  y[:m] = 0.3 * rush + 0.15 * sweep
  k = int(SR * 0.4); thump = np.sin(TAU * 48 * np.arange(k) / SR) * np.exp(-np.arange(k) / (0.09 * SR)); add(y, 0.8 * thump, m)
  f = rng.uniform(300, 340)
  for r, a in [(1.0, 1.0), (1.5, 0.6)]: y += 0.18 * a * mode(n, f * r, 0.8, 1.0, rng.uniform(0, TAU), m + int(SR * 0.05))
  return fade(conv(y, outdoor_ir(rng, 0.8, wet=0.25)), 2, 300)

LOOPS = {'amb_wind_meadow': lambda r, n: wind(r, n, 0.35), 'amb_wind_ridge': lambda r, n: wind(r, n, 0.9, whistle=0.5),
         'amb_river_stream': stream, 'amb_rain_light': rain, 'amb_night_crickets': crickets, 'amb_campfire': campfire,
         'fridge_hum': fridge_hum, 'kettle_boil': kettle_boil, 'siren': siren_loop, 'highward_hum': highward_hum,
         'hospital_monitor': hospital_monitor}
SHOTS = {'knap_flint': knap, 'bicycle_bell': bicycle_bell, 'ship_bell': ship_bell, 'bell': hand_bell, 'ship_whistle': ship_whistle,
         'bulb_horn': bulb_horn, 'car_horn': car_horn, 'klaxon': klaxon, 'siren': siren, 'cabin_chime': cabin_chime, 'pour_water': pour_water,
         'boil_stones': boil_stones, 'adze_chop': adze_chop, 'frame_drum': drum_frame, 'rattle': rattle_rawhide,
         'beads_clack': beads_clack, 'bone_flute': flute_bone, 'spear_throw': spear_throw, 'tally_notch': tally_notch,
         'honey_comb': honey_comb, 'awl_hide': awl_hide, 'spit_turn': spit_turn,
         'intercom': intercom, 'time_freeze': time_freeze, 'time_rewind': time_rewind, 'time_echo': time_echo,
         'dimension_door': dimension_door}

def make(cue, out, seed=1209):
  d = os.path.join(out, cue['id']); os.makedirs(d, exist_ok=True); files = []
  if cue['id'] in LOOPS:
    for k in range(cue.get('n', 1)):
      rng = np.random.default_rng(seed + k); n = int(SR * cue['dur']); xf = int(SR * 2.0)
      y = LOOPS[cue['id']](rng, n + xf, **({'loop': n} if cue['id'] in ('siren', 'hospital_monitor') else {})); y = mic(rng, y); y = loopify(y, n, xf)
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
    if c['source'] not in ('synth', 'synth_only'): continue  # synth_only = Veyra's own things: only we can make them
    ps = make(c, out); print(c['id'], len(ps), 'files', flush=True)
