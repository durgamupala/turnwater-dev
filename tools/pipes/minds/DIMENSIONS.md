# Other dimensions: plan (catalog `dimensions`, P4, endgame era B "Beyond")

Rule: a dimension is Veyra's own physics with a few constants changed. Every look and every behaviour there is
computed from those constants (`dimensions.py`), so the world stays as real as home: no hand-made "magic" glow.

## What changes and what follows (dimensions.py computes each)

| Constant | Follows |
|---|---|
| gravity g | walking speed (Froude), jump height, fall time, how tall a pole or tower can stand (Greenhill buckling), wave speed, rain speed, air column (sky colour, haze) |
| sun temperature | sun colour and the sky's colour (Planck spectrum through CIE 1931, Rayleigh scattering), sunset colour |
| air pressure | haze, sky depth, sunset reddening |
| light speed | late light (things seen where they were), Doppler colour shift and view squeeze when running |
| space dimensions | fields fall off as 1/r^(n-1): lamps, voices and pull reach less |
| time rate | fires, growth and rust run visibly faster or slower |
| time's arrow | dissipative processes run backward: smoke gathers into wood, rust into iron, made things come apart into their stuff (the Unturner's home) |

First six: heavy_deep, drift_reach, slow_light, four_fold, quick_time, unturners_home (dimensions.json). The swatch
(`dimensions.py --png`) shows each one's sky, sun and sunset colour. `dim_render.py` renders a plain test scene (grey
ground, 18% grey card, white ball, person-height post) under each dimension's sun and sky at noon and at sunset and
gates that the renderer keeps the computed colours (sky chromaticity; card = sun + half sky + ground bounce, within
0.03 chromaticity and 0.8-1.25x luminance). It checks the light path, not beauty: the game's renderer must pass the same
test before a dimension ships. First run (11 Dec): PASS for home, heavy_deep, drift_reach, unturners_home (slow_light,
four_fold and quick_time share home's light). The air test then sets black and glowing cards side by side at 5, 20
and 50 km in air with the computed clean-air extinction (0.0116 /km at 1 bar, Bucholtz 1995, x air density) and gates
glow minus black against exp(-beta d): PASS for all four airs (heavy_deep's far hills fade out by ~105 km, drift_reach's
by ~960 km). Dust and mist come on top from the weather engine; they are not modelled here. The falloff test lights matte cards at
1, 2 and 4 m from a point lamp: four_fold's 1/r^3 is made in the light's own node tree (Light Falloff strength divided by
the ray length) and read back from the render as 1/r^3.00 (home 1/r^2.00): PASS. The game renderer needs the same
per-light term for that dimension.

## How it plugs into the other pipelines

- sky/light: sky_rgb, sun_rgb, sunset_sun_rgb, haze are the light targets (same gates as home skies: horizon glow).
- buildings/infrastructure: tallest_oak_pole_m caps heights (and scales with stuff via E/rho).
- people/motion: walk_m_s, run_max_m_s, jump_m, fall times set animation speeds (gait retarget by Froude number).
- effects: time_rate and arrow (reverse playback of fire, smoke, rust, breakage; the Unmaking dissolve at home is the
  same rule applied locally by the Unturner).
- water: wave speed from g.
- How people get there is the invention engine's job (their own universe and dimension science); dimension doors are
  built through this pipeline like any other device, judged by the same physics gate.

## Doors (rule chosen by the owner, 12 Dec 16:07 UTC)

The one invented rule (dimensions.json `door`): a way opens over an aperture while the magnetic field energy density
everywhere in it is at least U_door = 1.6 MJ/m3 (B = 2.0 T), and closes the instant it falls below. Everything else is
real physics, checked by `physics_gate.door` (net kind `door`: coil, band?, supply {volts, ohm, feeder?}, crossing
{length_m, speed_m_s}):
- the door is a winding round the aperture (its bore); weakest field = on the axis at the faces, B = mu0 N I / (2 sqrt(L^2 + a^2));
- current = supply volts / (winding + feeder resistance); rise time 3 L/R (L = mu0 N^2 pi a^2 / (L + 0.9a));
- held for (thing length + door depth) / speed; the winding heats I^2 R t on its own heat capacity (<= 150 K if covered);
- magnetic pressure on the winding ~4 x B^2/2mu0 -> hoop stress <= half the winding's strength (a steel band helps);
- volts per turn <= the cover's breakdown (~3 kV per mm).
- iron in the field (12 Dec 17:30 UTC): every iron/steel part is pulled with F = V M |grad B| (M = 3B/mu0, at most 1.7e6 A/m; B summed from the winding by Biot-Savart) and must be held (fastener shear / 2, or under half its weight); iron carried through (crossing.iron_kg) is pulled in at 30 cm before the face and fails above half its weight (200 kg of iron: 70 kN). Crossing things must be iron-free. The pull is summed over samples through each part's volume (a ring round the winding nets ~0 but every piece is pulled: its hoop stress = sum|F| / 2 pi / wall section must hold x2). Non-magnetic stainless_steel (austenitic, extra.json) is never pulled. Eddy currents: a metal ring round the winding is a shorted turn while the field rises (EMF = pi a^2 dB/dt, heats <= 100 K); metal carried through (crossing.metal [{material, t_m, m3}]) heats sigma (v dB/dz)^2 t^2 / 12 per m3 (t capped at the skin depth) and drags P / v, which must not beat crossing.push_N.
Smallest walk-through door (designs/eraB_door_ring.json): 1.8 m bore, 220 turns of 20 mm covered copper bar, 1150 V,
15 kA, 17 MW while open, 5.4 t; field up in 4.7 s, held 1.7 s for a walker, winding +68 K.
The invention engine must FIND this threshold by experiment (a strong-magnet test), never be handed it.

## Not done yet (honest)

- No renders: when the effects and sky pipelines exist, each dimension gets a field shot under its own computed sky
  and a gate that the rendered sky/sun colours match these targets.
- Real-photo bar does not exist for other realities; the bar is internal consistency: every visible difference must
  trace back to a changed constant (a reviewer script will diff a dimension's render against home and list each
  difference with its cause).
