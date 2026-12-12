# Render a gas state the way a camera sees it, with real light physics (numpy/torch, no Blender needed):
#   - soot radiates as a blackbody: per-wavelength Planck B(lambda, T) times soot absorption ~ 1/lambda, integrated
#     against the CIE 1931 colour matching functions -> linear sRGB. Brightness therefore climbs ~T^10 in the visible at
#     1200 K: cores glow, tips fade, as in real flames. No hand-picked flame colours.
#   - soot also absorbs (dark smoke over bright flame), smoke scatters ambient + fire light (single scatter)
#   - a camera: exposure, per-channel soft clip (real sensors clip R then G, so orange cores go yellow-white)
# render_ortho(state) -> (rgb_premult_linear, alpha) looking along +y (front view), used for flipbooks and shots.
import math, numpy as np, torch

def _cmf(lam):
  # CIE 1931 2-deg analytic multi-lobe fit (Wyman, Sloan, Shirley 2013)
  def g(x, mu, s1, s2): s = np.where(x < mu, s1, s2); return np.exp(-0.5 * ((x - mu) / s) ** 2)
  x = 1.056 * g(lam, 599.8, 37.9, 31.0) + 0.362 * g(lam, 442.0, 16.0, 26.7) - 0.065 * g(lam, 501.1, 20.4, 26.2)
  y = 0.821 * g(lam, 568.8, 46.9, 40.5) + 0.286 * g(lam, 530.9, 16.3, 31.1)
  z = 1.217 * g(lam, 437.0, 11.8, 36.0) + 0.681 * g(lam, 459.0, 26.0, 13.8)
  return np.stack([x, y, z], -1)
XYZ2RGB = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])

def blackbody_table(T0=300.0, T1=3000.0, n=271, soot=True):
  lam = np.arange(380, 781, 5.0); c = _cmf(lam); Ts = np.linspace(T0, T1, n)
  h, k, cc = 6.626e-34, 1.381e-23, 2.998e8; L = lam * 1e-9
  rgb = []
  for T in Ts:
    B = 2 * h * cc ** 2 / L ** 5 / (np.exp(np.minimum(h * cc / (L * k * T), 700)) - 1)
    if soot: B = B * (550e-9 / L)            # soot emissivity ~ 1/lambda (Rayleigh-limit small particles)
    XYZ = (B[:, None] * c).sum(0) * 5e-9; rgb.append(XYZ2RGB @ XYZ)
  rgb = np.maximum(np.array(rgb), 0)
  return Ts, rgb

class Cam:
  def __init__(s, P, device='cpu'):
    s.P = P; s.dev = device; Ts, rgb = blackbody_table()
    # normalise so soot at T_ref (default 1300 K) with unit soot*path gives luminance 1 before exposure
    Tref = P.get('T_ref', 1300.0); i = np.searchsorted(Ts, Tref); Y = rgb[i] @ np.array([0.2126, 0.7152, 0.0722])
    s.T0, s.dT = Ts[0], Ts[1] - Ts[0]; s.tab = torch.tensor(rgb / Y, dtype=torch.float32, device=device)

  def bb(s, T):
    i = ((T - s.T0) / s.dT).clamp(0, len(s.tab) - 1.001); i0 = i.floor().long(); f = (i - i0)[..., None]
    return s.tab[i0] * (1 - f) + s.tab[i0 + 1] * f

  def _noise(s, shape, cell, seed):
    import torch.nn.functional as Fn
    gen = torch.Generator().manual_seed(seed); Z, Y, X = shape
    cell = cell if isinstance(cell, (list, tuple)) else (cell, cell, cell); c = [max(2, int(n / cc)) for n, cc in zip(shape, cell)]
    n = torch.randn((1, 1, c[0], c[1], c[2]), generator=gen)
    return Fn.interpolate(n, size=shape, mode='trilinear', align_corners=False)[0, 0].to(s.dev)

  def turbulence(s, g):
    # sub-grid turbulence (the idea of wavelet turbulence, Kim et al. 2008): the solver resolves ~1 cm cells and damps
    # the small eddies that make real flames ragged (footage roughness 260-1800 vs ours 79). Unresolved eddies are
    # added at render time: a smooth noise displacement carried up with the plume, growing with height (plume eddies
    # scale with distance from the source), plus flame intermittency: above the continuous zone the soot sheet tears
    # into separate tongues (McCaffrey's intermittent region), modelled by a moving noise threshold that rises with height
    import torch.nn.functional as Fn
    P = s.P; Z, Y, X = g.smoke.shape; key = (Z, Y, X)
    if getattr(s, '_tk', None) != key:
      cpx = P.get('turb_cell_m', 0.08) / g.dx
      # tongues are coherent through the flame's depth (seen edge-on they are sheets): intermittency noise is stretched
      # along the view axis so the projection does not average the tears away into grain
      ci = P.get('tongue_m', 0.12) / g.dx
      s._tn = [s._noise(key, cpx, 11 + i) for i in range(3)] + [s._noise(key, (ci * 1.6, ci * 4, ci), 21)]; s._tk = key
    sh = int(g.t * P.get('turb_rise', 1.2) / g.dx)                         # eddies ride up with the gas
    N = [torch.roll(n, shifts=-sh, dims=0) for n in s._tn]                  # roll toward +z over time
    h = torch.linspace(0, 1, Z, device=s.dev)[:, None, None]
    amp = P.get('turb_amp', 0.0) * (0.2 + h)                                # metres, grows with height
    zz, yy, xx = torch.meshgrid(*(torch.linspace(-1, 1, n, device=s.dev) for n in (Z, Y, X)), indexing='ij')
    ext = [Z * g.dx / 2, Y * g.dx / 2, X * g.dx / 2]
    grid = torch.stack([xx + N[2] * amp / ext[2], yy + N[1] * amp / ext[1], zz + N[0] * amp / ext[0]], -1)[None]
    def warp(f): return Fn.grid_sample(f[None, None], grid, mode='bilinear', padding_mode='border', align_corners=True)[0, 0]
    sm, T = warp(g.smoke), warp(g.T)
    if P.get('intermittency', 0) > 0:
      thr = -1.2 + 2.4 * h ** 1.2                                           # continuous near the bed, torn above
      sm = sm * torch.sigmoid((N[3] / (N[3].std() + 1e-6) - thr * P['intermittency']) * 4)
    return sm, T

  def render_ortho(s, g, light_dir=(0.3, -0.5, 0.8)):
    P = s.P; dx = g.dx
    if P.get('turb_amp', 0) > 0:
      import types; sm, T = s.turbulence(g); g = types.SimpleNamespace(smoke=sm, T=T, dx=g.dx, shape=g.shape, t=g.t)
    if P.get('cond_T'):
      # steam: water vapour is invisible; it shows only where mixing has cooled it below saturation and droplets
      # condense. So a real steam jet has a CLEAR gap a few nozzle widths long before the white cloud starts (and a
      # hot vent shimmers but is transparent right at the mouth). Visible = smoke x condensed share from the gas
      # temperature: 0 above cond_T, 1 below cond_T - cond_band (kelvin)
      import types; cf = ((P['cond_T'] - g.T) / P.get('cond_band', 15.0)).clamp(0, 1)
      g = types.SimpleNamespace(smoke=g.smoke * cf, T=g.T, dx=g.dx, shape=g.shape, t=g.t)
    ka = P.get('k_abs', 25.0)                  # soot extinction per (smoke unit * metre)
    ke = P.get('k_emit', 1.0)                  # soot emission scale (relative to absorption, Kirchhoff)
    # emission density: hot soot radiates; cold smoke does not. luminous zone is where soot is hot
    E = s.bb(g.T) * (g.smoke * ka * ke)[..., None]                          # (Z,Y,X,3) per metre
    sig = g.smoke * ka                                                     # (Z,Y,X)
    # single scattering of ambient (sky) light, attenuated by smoke above (shadow from the sky dome straight up)
    amb = torch.tensor(P.get('ambient_rgb', [0.02, 0.022, 0.026]), device=s.dev)
    alb = torch.tensor(P.get('tint', [1.0, 1.0, 1.0]), device=s.dev) * P.get('albedo', 0.35)   # dust is soil-coloured, smoke grey
    up = torch.flip(torch.cumsum(torch.flip(sig, [0]), 0), [0]) * dx
    S = (sig * torch.exp(-up))[..., None] * amb * alb
    # sun: single scattering with self-shadow, light from direction (x, z) mix of up- and side-marched optical depth
    if P.get('sun_rgb'):
      ld = P.get('sun_dir', [0.6, 0.0, 0.8]); n_ = math.hypot(ld[0], ld[2]); lx, lz = abs(ld[0]) / n_, ld[2] / n_
      side = torch.cumsum(sig, 2) * dx if ld[0] < 0 else torch.flip(torch.cumsum(torch.flip(sig, [2]), 2), [2]) * dx
      tau_l = up * lz + side * lx
      g_ = P.get('phase_g', 0.4); ct = -ld[1] / math.sqrt(sum(x * x for x in ld))   # camera looks along +y
      ph = (1 - g_ * g_) / (4 * math.pi * (1 + g_ * g_ - 2 * g_ * ct) ** 1.5) * 4 * math.pi
      S = S + (sig * torch.exp(-tau_l))[..., None] * torch.tensor(P['sun_rgb'], device=s.dev) * alb * ph
    # multiple scattering (ms_octaves > 0; Wrenninge's octave approximation, a = b = c = 0.5): a high-albedo medium
    # (steam, cloud: albedo ~0.95+) passes light on through many bounces, so a thick plume stays WHITE inside. Single
    # scattering alone made dense steam grey-black at its base (12 Dec CPU sheet of a denser fumarole)
    for k in range(1, int(P.get('ms_octaves', 0)) + 1):
      a_k, b_k, c_k = 0.5 ** k, 0.5 ** k, 0.5 ** k
      S = S + (sig * torch.exp(-up * b_k))[..., None] * amb * alb * a_k
      if P.get('sun_rgb'):
        gk = g_ * c_k; phk = (1 - gk * gk) / (4 * math.pi * (1 + gk * gk - 2 * gk * ct) ** 1.5) * 4 * math.pi
        S = S + (sig * torch.exp(-tau_l * b_k))[..., None] * torch.tensor(P['sun_rgb'], device=s.dev) * alb * phk * a_k
    # fire light scattering in the smoke (fire = sum of emission, at the flame centroid)
    if P.get('fire_scatter', 1.0) > 0:
      w = (E.sum(-1)); tot = float(w.sum()) + 1e-9
      zz, yy, xx = torch.meshgrid(*(torch.arange(n, device=s.dev, dtype=torch.float32) for n in g.shape), indexing='ij')
      c = [float((w * a).sum()) / tot for a in (zz, yy, xx)]
      r2 = ((zz - c[0]) ** 2 + (yy - c[1]) ** 2 + (xx - c[2]) ** 2) * dx * dx + 0.05
      fire_rgb = E.sum((0, 1, 2)) * dx ** 3
      S = S + (sig / (4 * math.pi * r2))[..., None] * fire_rgb * P.get('albedo', 0.35) * P.get('fire_scatter', 1.0)
    src = E + S
    # march along +y (camera at -y): front-to-back compositing
    tau = sig * dx; Tr = torch.exp(-torch.cumsum(tau, 1)); Tr_prev = torch.cat([torch.ones_like(Tr[:, :1]), Tr[:, :-1]], 1)
    # exact per-cell: contribution = src/sig * (1 - exp(-tau)) ~ src*dx for thin cells
    frac = torch.where(tau > 1e-5, (1 - torch.exp(-tau)) / sig.clamp(min=1e-9), torch.full_like(tau, dx))
    rgb = (src * (Tr_prev * frac)[..., None]).sum(1)         # (Z, X, 3)
    alpha = 1 - Tr[:, -1]
    return torch.flip(rgb, [0]).cpu().numpy(), torch.flip(alpha, [0]).cpu().numpy()   # top row first

def expose(rgb_lin, ev, shoulder=1.0, crosstalk=0.0, bloom=0.0, bloom_px=0.0):
  # camera: exposure then per-channel soft clip (filmic shoulder), then sRGB encode.
  #   crosstalk: real sensor dyes overlap spectrally (the blue and green sites still see 550-620 nm light), so a flame
  #     several stops over clips toward yellow-white instead of staying saturated orange (footage gb 1..4.5, not 40)
  #   bloom: lens veiling glare / sensor bleed around overexposed cores (energy above clip spread by a gaussian)
  x = rgb_lin * (2.0 ** ev)
  if crosstalk:
    # neighbouring dyes leak most (G sees red, B sees green), far ones little: rows = what each site also records
    K = np.array([[0.0, 0.15, 0.02], [0.35, 0.0, 0.1], [0.06, 0.3, 0.0]], np.float32)
    x = x + crosstalk * (x @ K.T)
  if bloom and bloom_px:
    from scipy.ndimage import gaussian_filter
    over = np.maximum(x - 1.0, 0)
    x = x + bloom * np.stack([gaussian_filter(over[..., c], bloom_px) for c in range(3)], -1)
  y = 1 - np.exp(-x * shoulder) if shoulder else np.clip(x, 0, 1)
  return np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(np.maximum(y, 0), 1 / 2.4) - 0.055)
