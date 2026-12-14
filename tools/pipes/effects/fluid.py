# Our own gas solver for fire / smoke / dust / steam (torch: CPU for tests, CUDA on the pod).
# Why not Mantaflow: the pip `bpy` module's Mantaflow fails ("LevelsetGrid has no attribute setConst"), so CPU tests
# were impossible; owning the solver also lets every number be physical and come from the engines later.
#
# Physics, SI units (metres, seconds, kelvin):
#   - Boussinesq buoyancy  a_z = g * (T - Ta) / Ta  - g * soot_weight * smoke   (hot gas rises at real speed, so the
#     puffing / flicker frequency is not tuned: it emerges, and the gate compares it with real footage)
#   - combustion: fuel burns where T > T_ignite at rate k_burn, releasing heat (raises T) and soot
#   - radiative + mixing cooling  dT/dt = -c_rad ((T/T_ref)^4 - (Ta/T_ref)^4) * T_ref   - c_mix (T - Ta)
#   - semi-Lagrangian MacCormack advection, vorticity confinement, Jacobi pressure projection, open top/sides, ground
# Grids are (Z, Y, X), z up, cell size dx (m).
import math, torch
import torch.nn.functional as Fn

class Gas:
  def __init__(s, P, device='cpu', seed=1209):
    s.P = P; s.dev = device; g = torch.Generator(device='cpu').manual_seed(seed); s.gen = g
    s.dx = P['domain_m'][0] / P['nx']
    s.nx = int(P['nx']); s.nz = int(round(P['domain_m'][2] / s.dx)); s.shape = (s.nz, s.nx, s.nx)
    z = lambda: torch.zeros(s.shape, device=device)
    s.u = torch.zeros((3,) + s.shape, device=device)     # (ux, uy, uz)
    s.Ta = float(P.get('T_amb', 290.0)); s.T = z() + s.Ta; s.fuel = z(); s.smoke = z(); s.flame = z(); s.t = 0.0
    # smoke bookkeeping (summed cell values): how much was made, and how much the open-boundary sponge deleted at the
    # sides and the top. Smoke has to cross the sponge to leave, so lost / made is the share of the effect the domain
    # cut off (bake_gas: fx_meta.domain). The image can't show this: the sponge and the card's soft window hide the cut
    s.made = 0.0; s.lost_side = 0.0; s.lost_top = 0.0
    zz, yy, xx = torch.meshgrid(*(torch.arange(n, device=device, dtype=torch.float32) for n in s.shape), indexing='ij')
    s.pos = torch.stack([xx, yy, zz])                     # cell coords
    s.cx = (s.nx - 1) / 2
    s.src = s.source_mask(zz, yy, xx)
    # smooth noise volume for source pockets (moves over time)
    s.noise = Fn.interpolate(torch.rand((1, 1, 8, 16, 16), generator=g).to(device), size=(s.nz, s.nx, s.nx), mode='trilinear', align_corners=False)[0, 0]

  def source_mask(s, zz, yy, xx):
    P = s.P; dx = s.dx; X = (xx - s.cx) * dx; Y = (yy - s.cx) * dx; Z = zz * dx; R = torch.sqrt(X * X + Y * Y)
    kind = P.get('source', 'logs')
    if kind == 'logs':
      # tepee of logs: fuel gas comes off the inner, burning surfaces of a cone (radius shrinks with height)
      r0 = P.get('ring', 0.45) * 0.5; h = P.get('pile_h', 0.32)
      cone_r = r0 * (1 - Z / h).clamp(min=0)
      m = ((R < cone_r + 0.5 * dx) & (R > cone_r - P.get('shell', 0.06)) & (Z < h)).float()
      # gaps between logs: azimuthal pattern of n logs (flames come through the gaps and over the log tops)
      a = torch.atan2(Y, X); n = P.get('logs', 6)
      # gap_floor: fuel share between gaps (0.55 = old near-uniform shell -> a flame column with straight sides, 13 Dec);
      # gap_sharp sharpens the gaps so separate tongues rise; log_jitter gives each log its own burning height
      gf = P.get('gap_floor', 0.55); g = torch.cos(n * a / 2).abs() ** P.get('gap_sharp', 1.0) if 'gap_sharp' in P else torch.cos(n * a).abs()
      m = m * (gf + (1 - gf) * g)
      if P.get('log_jitter', 0):
        k = torch.floor(((a + math.pi) / (2 * math.pi)) * n) % n
        hj = 1 - P['log_jitter'] * (0.5 + 0.5 * torch.sin(k * 2.39996 + 1.3))
        m = m * (Z < h * hj).float()
      core = ((R < r0 * 0.6) & (Z < h * 0.45)).float()   # glowing ember core at the base
      return (m + core).clamp(max=1)
    if kind == 'disc':   # pool / ember bed / torch head
      return ((R < P.get('bed_r', 0.2)) & (Z < P.get('bed_h', 2 * dx) + dx)).float()
    if kind == 'point':
      c = P.get('src_at', [0, 0, 0.1]); d = torch.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2)
      return (d < P.get('src_r', 0.1)).float()
    raise ValueError(kind)

  # ---------- helpers ----------
  def sample(s, f, p, pad='border'):
    # f: (C, Z, Y, X) or (Z, Y, X); p: (3, Z, Y, X) cell coords -> trilinear sample, clamped at the border
    one = f.dim() == 3
    if one: f = f[None]
    n = torch.stack([p[0] / (s.nx - 1), p[1] / (s.nx - 1), p[2] / (s.nz - 1)], -1) * 2 - 1
    r = Fn.grid_sample(f[None], n[None], mode='bilinear', padding_mode=pad, align_corners=True)[0]
    return r[0] if one else r

  def advect(s, f, dt, pad='border'):
    # scalars use pad='zeros' (passed as values relative to ambient): air drawn in through the open sides and top is
    # clean ambient air. With 'border' padding every inflow copied the edge cell's smoke back in and filled the domain.
    # (the limited MacCormack step is not conservative: smoke/dust/fuel go through cadvect, which caps the total)
    one = f.dim() == 3; F = f[None] if one else f
    back = s.pos - s.u * (dt / s.dx)
    a = s.sample(F, back, pad)
    if s.P.get('maccormack', True):
      b = s.sample(a, s.pos + s.u * (dt / s.dx), pad); c = a + 0.5 * (F - b)
      # clamp to the min/max around the back-traced point (keeps MacCormack from overshooting)
      hi = s.sample(Fn.max_pool3d(F[None], 3, 1, 1)[0], back, pad); lo = -s.sample(Fn.max_pool3d(-F[None], 3, 1, 1)[0], back, pad)
      a = torch.maximum(torch.minimum(c, hi), lo)
    return a[0] if one else a

  def outflow(s, f, dt):
    # mass leaving through the open sides and top this step: f x outward normal velocity x dt / dx on boundary cells
    k = dt / s.dx; ux, uy, uz = s.u
    o = (f[-1] * uz[-1].clamp(min=0)).sum() + (f[:, :, -1] * ux[:, :, -1].clamp(min=0)).sum() + (f[:, :, 0] * (-ux[:, :, 0]).clamp(min=0)).sum() \
        + (f[:, -1] * uy[:, -1].clamp(min=0)).sum() + (f[:, 0] * (-uy[:, 0]).clamp(min=0)).sum()
    return o * k

  def cadvect(s, f, dt):
    # mass-conserving advection for smoke/dust/fuel: semi-Lagrangian + limited MacCormack is not conservative (duet test:
    # explosion smoke grew 6x after the burn, dust 11x). Transport can only move mass or let it out through the open
    # boundary, so the total after a step may not exceed (total before - outflow): spurious gain is scaled away. Losses
    # are kept (they are the scheme's small numerical diffusion at the edges, not created mass).
    if not s.P.get('conserve', True): return s.advect(f, dt, 'zeros')
    m0 = f.sum(); out = s.outflow(f, dt); g = s.advect(f, dt, 'zeros').clamp(min=0); m1 = g.sum()
    lim = (m0 - out).clamp(min=0)
    return torch.where(m1 > lim, g * (lim / m1.clamp(min=1e-12)), g)

  def grad(s, f):
    # central differences in cell units, zero-gradient at the border
    gx = torch.zeros_like(f); gy = torch.zeros_like(f); gz = torch.zeros_like(f)
    gx[..., 1:-1] = (f[..., 2:] - f[..., :-2]) / 2; gy[:, 1:-1] = (f[:, 2:] - f[:, :-2]) / 2; gz[1:-1] = (f[2:] - f[:-2]) / 2
    return gx, gy, gz

  def project(s, iters):
    ux, uy, uz = s.u
    div = torch.zeros(s.shape, device=s.dev)
    div[1:-1, 1:-1, 1:-1] = ((ux[1:-1, 1:-1, 2:] - ux[1:-1, 1:-1, :-2]) + (uy[1:-1, 2:, 1:-1] - uy[1:-1, :-2, 1:-1]) + (uz[2:, 1:-1, 1:-1] - uz[:-2, 1:-1, 1:-1])) / 2
    p = torch.zeros_like(div)
    for _ in range(iters):
      q = torch.zeros_like(p)
      q[1:-1, 1:-1, 1:-1] = (p[1:-1, 1:-1, 2:] + p[1:-1, 1:-1, :-2] + p[1:-1, 2:, 1:-1] + p[1:-1, :-2, 1:-1] + p[2:, 1:-1, 1:-1] + p[:-2, 1:-1, 1:-1] - div[1:-1, 1:-1, 1:-1]) / 6
      q[0] = q[1]          # ground: dp/dz = 0 (closed); sides/top stay p = 0 (open air)
      p = q
    gx, gy, gz = s.grad(p); s.u = s.u - torch.stack([gx, gy, gz])
    s.u[2, 0] = s.u[2, 0].clamp(min=0)

  def vorticity(s, eps, dt):
    ux, uy, uz = s.u
    _, uxy, uxz = s.grad(ux); uyx, _, uyz = s.grad(uy); uzx, uzy, _ = s.grad(uz)
    w = torch.stack([uzy - uyz, uxz - uzx, uyx - uxy]) / s.dx     # curl (1/s)
    wm = w.norm(dim=0); gx, gy, gz = s.grad(wm); N = torch.stack([gx, gy, gz]); N = N / (N.norm(dim=0) + 1e-6)
    f = torch.stack([N[1] * w[2] - N[2] * w[1], N[2] * w[0] - N[0] * w[2], N[0] * w[1] - N[1] * w[0]]) * (eps * s.dx)
    s.u = s.u + f * dt

  # ---------- one step ----------
  def step(s, dt):
    P = s.P; g = 9.81
    # source: fuel and heat injected in pockets that drift (real logs emit from moving glowing gaps)
    on = s.t < P.get('emit_until', 1e9)
    off = s.t * P.get('pocket_speed', 0.35) / s.dx
    sh = int(off) % s.nx; nz = torch.roll(s.noise, shifts=(int(off * 0.7) % s.nz, int(off * 0.6) % s.nx, sh), dims=(0, 1, 2))
    pocket = (nz - 0.35).clamp(min=0) / 0.65
    pf = P.get('pocket_floor', 0.0); pocket = pf + (1 - pf) * pocket
    if P.get('pulse'):
      # vents puff at the pool-fire frequency. pulse = [hz, amp, phase_spread_rad]: with a spread the gaps of the bed
      # puff out of step (phase from a smooth noise map over the ground), so the fire does not breathe as one body:
      # fx21 (12 Dec) a single global sine gave a flame whose every tile flickered in step (coherence 0.92, depth
      # 0.92, area CV 1.06) where real campfire footage shows no coherent flicker and area CV 0.04..0.31
      pl = P['pulse']; spread = pl[2] if len(pl) > 2 else 0.0
      if spread:
        ph = spread * (s.noise[0] - s.noise[0].mean()) / (s.noise[0].std() + 1e-6)
        pocket = pocket * (1 + pl[1] * torch.sin(2 * math.pi * pl[0] * s.t + ph)).clamp(min=0)
      else: pocket = pocket * max(0.0, 1 + pl[1] * math.sin(2 * math.pi * pl[0] * s.t))
    if on:
      s.fuel = s.fuel + s.src * pocket * P.get('fuel_rate', 6.0) * dt
      if P.get('src_dT', 700.0) > 0: s.T = torch.where(s.src > 0, torch.maximum(s.T, s.Ta + s.src * P.get('src_dT', 700.0) * (0.5 + pocket)), s.T)
      # direct smoke / dust / steam injection (no combustion): smouldering, kicked-up dust, vapour
      if P.get('smoke_rate'):
        add = s.src * (0.4 + pocket) * P['smoke_rate'] * dt; s.smoke = s.smoke + add; s.made += float(add.sum())
      if P.get('src_up', 0): s.u[2] = s.u[2] + s.src * P['src_up'] * dt * 10
      # a stamp / impact: air squeezed out sideways along the ground (a pure radial burst is all divergence and the
      # pressure solve would delete it; a ground-hugging outflow keeps its curl and rolls up into the real dust ring)
      if P.get('src_burst', 0):
        c = P.get('src_at', [0, 0, 0.05]); X = s.pos[0] * s.dx - (c[0] + s.cx * s.dx); Y = s.pos[1] * s.dx - (c[1] + s.cx * s.dx); Z = s.pos[2] * s.dx
        r = torch.sqrt(X * X + Y * Y) + 1e-3; band = ((Z < P.get('burst_h', 0.06)) & (r < P.get('burst_r', 0.35))).float()
        if P.get('burst_soft'):
          # a real stamp/impact has no hard edge: outflow falls off smoothly with radius and height and is lumpy
          # (the moving pocket noise); the hard cylinder gave a rigid capsule of dust with striped walls (14 Dec)
          band = torch.exp(-2 * (r / P.get('burst_r', 0.35)) ** 2) * torch.exp(-Z / P.get('burst_h', 0.06)) * (1 - P['burst_soft'] + P['burst_soft'] * pocket) * ((r < 3 * P.get('burst_r', 0.35)) & (Z < 4 * P.get('burst_h', 0.06))).float()
        k = band * P['src_burst'] * dt / max(P.get('emit_until', 1), 1e-3)
        s.u[0] = s.u[0] + k * X / r; s.u[1] = s.u[1] + k * Y / r
        if P.get('burst_up'): s.u[2] = s.u[2] + k * P['burst_up']   # stamp also lifts dust: share of the outflow going up
        if P.get('burst_dust'):
          add = band * ((r < P.get('burst_r', 0.35) * P.get('dust_core', 1.0)) & (Z < P.get('burst_h', 0.06) * 1.5) if P.get('burst_soft') else (r < P.get('burst_r', 0.35) * 0.7)).float() * P['burst_dust'] * dt / max(P.get('emit_until', 1), 1e-3); s.smoke = s.smoke + add; s.made += float(add.sum())
    # combustion
    hot = (s.T > P.get('T_ignite', 600.0)).float()
    burn = torch.minimum(s.fuel, s.fuel * P.get('k_burn', 8.0) * dt * hot)
    s.fuel = s.fuel - burn
    s.T = (s.T + burn * P.get('heat', 900.0)).clamp(max=P.get('T_max', 1500.0))   # adiabatic/soot ceiling of a wood fire in air
    s.smoke = s.smoke + burn * P.get('soot', 0.6); s.made += float(burn.sum()) * P.get('soot', 0.6)
    s.flame = burn / dt                                  # reaction rate (luminous soot formation zone)
    # buoyancy
    s.u[2] = s.u[2] + dt * (g * (s.T - s.Ta) / s.Ta * P.get('buoy', 1.0) - g * P.get('soot_weight', 0.0) * s.smoke)
    # ambient wind
    if P.get('wind'):
      wx, wy = P['wind'], 0.0
      if P.get('gust'):
        # outdoor wind is gusty: speed swings by ~30-60% and veers over a few seconds (gust = [amp, hz]); a smoke column
        # sways and breaks up with it instead of standing still. Two incommensurate rates so it never looks periodic
        ga, gh = P['gust'][0], P['gust'][1]; tt = s.t
        wx = P['wind'] * (1 + ga * (0.6 * math.sin(2 * math.pi * gh * tt) + 0.4 * math.sin(2 * math.pi * gh * 2.31 * tt + 1.1)))
        wy = P['wind'] * ga * 0.7 * math.sin(2 * math.pi * gh * 0.73 * tt + 2.0)
      cpl = min(1.0, dt * P.get('wind_couple', 0.5)) * (s.pos[2] / s.nz)
      s.u[0] = s.u[0] + (wx - s.u[0]) * cpl
      if wy: s.u[1] = s.u[1] + (wy - s.u[1]) * cpl
    # sub-grid entrainment: a real plume pulls in cold air and loses momentum to it faster than a coarse grid resolves
    s.u = s.u * math.exp(-dt * P.get('drag', 1.5))
    s.vorticity(P.get('vort', 2.0), dt)
    s.project(int(P.get('jacobi', 40)))
    # advection
    s.u = s.advect(s.u, dt)
    s.T = s.advect(s.T - s.Ta, dt, 'zeros') + s.Ta; s.fuel = s.cadvect(s.fuel, dt); s.smoke = s.cadvect(s.smoke, dt)
    # cooling and dissipation
    Tr = 1000.0
    s.T = s.T - dt * (P.get('c_rad', 0.9) * Tr * ((s.T / Tr) ** 4 - (s.Ta / Tr) ** 4) + P.get('c_mix', 1.2) * (s.T - s.Ta))
    s.T = s.T.clamp(min=s.Ta)
    s.smoke = s.smoke * math.exp(-dt / P.get('smoke_life', 6.0))
    # condensed vapour (steam, breath) evaporates once mixed into unsaturated air: a fixed loss per second removes thin
    # wisps entirely while the dense core survives (a pure exponential life left a faint haze filling the whole box)
    if P.get('evap', 0): s.smoke = (s.smoke - dt * P['evap']).clamp(min=0)
    s.fuel = s.fuel * math.exp(-dt / P.get('fuel_life', 0.4))
    # damp the edge cells (open boundary sponge) so nothing reflects back
    sp = P.get('sponge', 3); m0 = float(s.smoke.sum())
    for d in (1, 2):
      for k in range(sp):
        w = (k + 1) / (sp + 1)
        idx = [slice(None)] * 3; idx[d] = k; s.smoke[tuple(idx)] *= w; idx[d] = -1 - k; s.smoke[tuple(idx)] *= w
    m1 = float(s.smoke.sum()); s.lost_side += m0 - m1
    s.smoke[-sp:] *= torch.linspace(0.9, 0.3, sp, device=s.dev)[:, None, None]; s.lost_top += m1 - float(s.smoke.sum()); s.t += dt

  def run(s, seconds, fps, on_frame, warm=0.0):
    sub = int(s.P.get('substeps', 3)); dt = 1.0 / fps / sub
    nwarm = int(warm * fps)
    for f in range(int((seconds + warm) * fps)):
      for _ in range(sub):
        # CFL: no more than ~1.5 cells per substep
        umax = float(s.u.abs().max()); d = min(dt, 1.5 * s.dx / max(umax, 1e-3)); k = min(int(s.P.get('max_sub', 8)), max(1, int(math.ceil(dt / d))))
        for _ in range(k): s.step(dt / k)
      if f >= nwarm: on_frame(f - nwarm, s)
