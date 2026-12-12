# effects: game effects judged against real footage

This pipeline makes the era I effects for the game and checks each one against real video of the same thing.
It makes:

- flipbook atlases for fire, smoke, dust, steam, an explosion, sparks, embers, rain, snow, a stone splash and lightning
- tiling normal-map flipbooks for ripples (a stone dropped in still water, rain on a pond)
- footprint decals (height, normal and albedo multiplier) for mud, sand and snow
- extras the engine can use: the lightning bolt as 3D segments, a frozen particle still and its particle state
- a numpy reference of the time-power looks (Freeze, Rewind, Echo, Unmaking) and a judge for them on real footage

Every effect, its solver settings, its render settings and its real-footage search live in `effects.json`.

## Effects in effects.json

| id | kind | maker |
|---|---|---|
| campfire | fire | gas |
| flint_sparks | sparks | particles |
| campfire_embers | embers | particles |
| lightning_strike | lightning | lightning |
| campfire_smoke | smoke | gas |
| dust_puff | dust | gas |
| steam_vent | steam | gas |
| rain_heavy | rain | particles |
| snow_fall | rain | particles |
| stone_splash | splash | particles |
| explosion_small | explosion | gas |
| stone_ripples | splash | ripples |
| rain_on_pond | rain | ripples |
| footprint_mud, footprint_sand, footprint_snow | decal | footprint |

`maker` picks the script: `gas` is `bake_gas.py` (the default when `maker` is missing), any other value runs
`make_<maker>.py`. `effects.json` also holds `look_footage` (the `looks_motion` footage search) and `looks` (the time
look settings and their gates).

## Flow (run.sh)

    ref_footage.py   real videos from Wikimedia Commons -> OUT/real/<id>/frames/*.jpg + footage.json (measure.py stats)
    bake_gas.py      own gas solver (fluid.py) + renderer (vrender.py)  \
    make_<maker>.py  particles, lightning, ripples, footprint           -> OUT/<id>/flip, shot, fx_meta.json (+ game/ extras)
    atlas.py         flip frames -> game atlas + fx.json + atlas_gates.json
    judge.py         shot frames vs the real clips (measure.py), CLIP in context (backplate.py) -> verdict.json + sheet.jpg

`run.sh` does this for each id, then deletes `OUT/<id>/flip` and `OUT/<id>/ctx` (the atlas holds the frames).

### What each script reads and writes

- `ref_footage.py EFFECTS.json OUT [ids...]`: for each effect (and each `look_footage` entry) with `real.query`, it
  searches Commons for videos (each ` | `-separated query, 12 hits each, `filetype:video`). It drops audio files,
  titles with a `real.not_title` word, and titles without a `real.title_any` word. It downloads a 480p or 360p
  transcode, or the original file when no transcode works and it is under 60 MB, cuts `real.secs` seconds (default 4) at `real.fps` (default 25) and
  360 px tall with ffmpeg, and keeps up to `real.clips` clips (default 6) of at least 8 frames. The window starts at
  30% of the video (earlier if it would run past the end); with `real.window: "event"` it starts 0.3 s before the biggest frame-to-frame luma jump. When
  torch and open_clip are installed, a clip is kept only if CLIP scores the subject at least as high as every distractor prompt;
  without them every clip is kept. Writes `OUT/<id>/frames/<tag>_NNN.jpg` and `OUT/<id>/footage.json` (title, page,
  start, frame count and the `measure.py` stats per clip). Downloads and search answers are cached in `FX_REFCACHE`
  (default `/workspace/fx_refcache` when `/workspace` exists, else `/tmp/fx_refcache`).
- `bake_gas.py EFFECTS.json ID OUT [--quick]`: runs `fluid.Gas` (Boussinesq buoyancy, combustion, radiative and mixing
  cooling, MacCormack advection, vorticity confinement, Jacobi pressure projection, open sides and top, closed ground)
  and renders each frame with `vrender.Cam` (soot as a blackbody through the CIE 1931 curves, absorption, single
  scattering, camera exposure with a soft shoulder, optional sensor crosstalk and glare). When `render.turb_amp` is
  above 0 (campfire: 0.06 m), the renderer adds sub-grid turbulence before rendering: a noise displacement with
  `turb_cell_m` cells that rides up at `turb_rise` m/s and grows with height, and, with `intermittency` above 0, the
  soot tears into separate tongues (`tongue_m`) higher in the flame. Exposure is metered
  over the clip (`render.meter_target`, default 2.5, at the `render.meter_pct` percentile, default 99.7) unless
  `render.auto_ev` is false; the lit media (smoke, dust, steam) set it false and use `render.ev`. Writes `OUT/flip/NNNN.png` (RGB the effect emits, A coverage), `OUT/shot/NNNN.png`
  (the same over `render.backplate_rgb`) and `OUT/fx_meta.json`. For fire and torch kinds `fx_meta.physics` records
  mean flame height and puffing rate (see Gates).
- `make_particles.py EFFECTS.json ID OUT [--quick]`: particles with sphere drag (Schiller-Naumann), gravity, an
  optional buoyant plume, radiation and convection cooling, burning heat, blackbody colour, and a shutter that draws
  each particle's path in a frame as a streak. Particles that reach the ground bounce and lose most of their speed; lit drops (`sim.lit`) end there.
  Steady emitters (`emit.rate`) emit for one period and the frames are folded; `fx_meta.loop_exact` is true only when
  the measured `fx_meta.loop_check` passes (see Gates). With a plume, its swirl runs whole cycles per loop. `sim.tile_x`
  sheets (rain, snow) wrap sideways. A source on or above the ground throws from the surface (its spread never starts a
  particle inside the ground). Writes flip, shot, `fx_meta.json` with `world.solids` (the ground rule, see Gates),
  and, when particles are alive at mid-clip, `game/<id>_frozen.png` and `game/<id>_frozen_state.json`.
- `make_lightning.py EFFECTS.json ID OUT [--quick]`: grows a leader by Laplacian growth (`sim.eta`), lights the
  cloud-to-ground path at full current and branches by the charge that drained through them, and plays
  `sim.timeline` (default 10 frames: leader, return stroke, dark, restrokes, decay, off). Writes flip, shot,
  `fx_meta.json` and `game/<id>_bolt.json` (3D segments with current and a `main` flag).
- `make_ripples.py EFFECTS.json ID OUT`: water waves from omega^2 = g k + (sigma / rho) k^3, solved in Fourier space on
  a periodic patch, so the result tiles both ways. `sim.mode: "rain"` drops at Poisson times and places and repeats
  them every period, with every earlier period summed in closed form (exact loop); its waves also lose energy as they
  cross the patch and leave (`sim.leak`, default 1 = one crossing, c_g / patch), as rings do in a real pond.
  `fx_meta.loop_check` measures the loop. Otherwise one drop in the centre. Writes `OUT/flip/NNNN.png` (RGB normal map; `atlas.py` adds A = 1), `OUT/shot/NNNN.png`
  (a perspective view pitched down `render.view_deg`, default 20, reflecting a sky gradient with a dark far bank or, with
  `render.env_hdri`, a Poly Haven photo; N px wide and N x sin(view_deg) tall) and `fx_meta.json`.
- `make_footprint.py EFFECTS.json ID OUT`: a bare right foot (heel, cut-away arch, continuous lateral border, broad
  ball, five toe pads that arc back from the big toe) pressed `sim.depth_m` into `sim.soil`. Mud pushes the volume up
  in a rim, sand is relaxed toward the angle of repose (`sim.repose_deg`, default 34), snow compacts with no rim.
  Writes `OUT/game/<id>_height.png` (16-bit, normalised; the range is `fx_meta.height_range_m`), `<id>_normal.png`,
  `<id>_albedo_mul.png`, a lit `shot/0000.png`, `flip/0000.png` and `fx_meta.json`. The decal is 512 x 256 px for
  0.32 x 0.16 m. With `render.ground_scan` the shot uses that Poly Haven ground scan (diffuse and GL normal); the
  pressed floor flattens the scan relief and mud gets a wet sheen (`render.wet_sheen`).
- `atlas.py FX_DIR [--cols 8] [--loop 12] [--max 4096] [--mb 3.0]`: reads `FX_DIR/flip/*.png` and `fx_meta.json`.
  Loops by crossfading the last `--loop` frames into the first ones and dropping the head, when `fx_meta.loop` (default
  true) and there are more than 3 x `--loop` frames. Crops every frame to where the effect ever shows (alpha > 0.02)
  plus a 4% margin, centred on the pivot, keeping the bottom for `ground_cut` effects; `tile_x` sheets are not cropped.
  Writes `game/<id>_atlas.png`, `game/<id>_atlas.webp` (quality 90), `game/<id>.fx.json` (grid, frames, fps, cell px,
  size in metres, pivot, blend, loop, loop_how, tile_x, premultiplied) and `atlas_gates.json`. `loop` is true when the
  engine should cycle the frames: `loop_how` is `crossfade` (atlas made it) or `exact` (the maker's frames already loop).
- `judge.py EFFECTS.json ID FX_DIR REAL_DIR`: measures `FX_DIR/shot` with `measure.py`, compares with
  `REAL_DIR/<id>/footage.json`, runs CLIP, reads `atlas_gates.json` and `fx_meta.json`, writes `verdict.json` and
  `sheet.jpg` (ours, ours in context when judged in context, three real clips, six frames each).
- `backplate.py`: `plate()` cuts a rectilinear view (yaw, pitch, fov) out of a Poly Haven tonemapped panorama, cached
  in `~/.cache/tw_plates`. `composite()` lays a flipbook frame on the plate (emissive RGB, plus A x scene light x
  albedo, over (1 - A) x plate; `tile` sheets repeat across the view; `cast_light` brightens the plate around the
  base). `context_frames()` does this for every flip frame, with `ev` to darken night plates. judge.py uses it when
  the effect has `judge.context`. Also `python3 backplate.py EFFECTS.json ID FX_DIR` writes `FX_DIR/ctx/*.jpg`.
- `timelook.py`: Freeze, Rewind, Echo, Unmaking (and `unmaking_stages`) on float sRGB frames. Before Rewind, Echo and
  Freeze use other moments, `align()` warps them onto frame t with a global zoom and shift, so camera motion is
  removed and only world motion shows. `align_params()` finds them: phase-correlation candidates on a 1% zoom grid
  (0.85 to 1.18) plus "no motion", each refined by Tukey-weighted Gauss-Newton, the one with the lowest median
  residual kept, then refined coarse-to-fine to about 0.01 px (about 0.15 s for a 540 x 960 pair). The camera is
  what most of the frame agrees on: a mover under about half the frame does not pull it; one over that is ambiguous.
- `judge_looks.py EFFECTS.json REAL_DIR OUT_DIR`: judges Freeze, Rewind and Echo on every `REAL_DIR/looks_motion` clip
  (fetched with `ref_footage.py EFFECTS.json OUT/real looks_motion`). Look settings come from `effects.json` `looks`.
  Writes `OUT_DIR/looks_verdict.json` and `looks_sheet.jpg`.

## Running

    bash tools/pipes/effects/run.sh OUT_DIR [id ...]
    bash tools/pipes/effects/run_decals.sh OUT_DIR
    python3 tools/pipes/effects/ref_footage.py tools/pipes/effects/effects.json OUT/real looks_motion
    python3 tools/pipes/effects/judge_looks.py tools/pipes/effects/effects.json OUT/real OUT/looks

`run.sh`:
- with no ids it runs every effect that has a `real` entry (all but the footprints)
- installs ffmpeg with apt-get when it is missing, and `open_clip_torch` with pip when `import open_clip` fails
- `QUICK=1` passes `--quick`: bake_gas and make_particles merge `quick` into `sim` and `quick_render` into
  `render`, make_lightning merges `quick` into `sim`; make_ripples and make_footprint ignore it
- `LOOP=n` sets the atlas crossfade length (default 12)
- ends with `EFFECTS_RUN_DONE`

`run_decals.sh` builds `footprint_mud`, `footprint_sand` and `footprint_snow` into `OUT_DIR/footprint_<soil>`, writes
`OUT_DIR/photo_items.json` (each footprint's `photo.query`, 30 photos, fixed "not" prompts and title words, and its
`shot/0000.png`), runs `tools/pipes/qa/photo_ref.py` on it into `OUT_DIR/photo` (a failure there does not stop the
script) and ends with `DECALS_DONE`.

The pod jobs for this branch are in `tools/pipes/pod/queue.d/project-thread-5p68ll.txt` (fx1 to fx13).

## Gates

Numbers below are the ones in the code or in `effects.json`.

### atlas.py (atlas_gates.json; each must pass)

| gate | passes when |
|---|---|
| edge_leak | the highest alpha in a border band (2 px, or cell height / 64 if larger) of every frame is <= 0.03, and, when `fx_meta.domain.judged` (one-shot gas effects, `loop` false), `fx_meta.domain.pass` (see Domain check). The bottom band is skipped for `ground_cut`, the top band for `top_cut`. For `tile_x` sheets the value is 0.03 x (alpha jump across the left/right seam) / (jump between neighbouring inner columns) / 1.5, so a seam jump over 1.5 x a normal column step fails |
| loop_seam | the jump from the last frame to the first is <= 1.2 x the 95th percentile frame step, and `fx_meta.loop_check.pass` is not false. Judged when the atlas loops or the maker says its frames loop (`loop_exact` or `loop_check`) |

### Loop measurement (fx_meta.loop_check; make_particles steady emitters, make_ripples rain)

`loop_exact` is never assumed: it is `loop_check.pass`.

| maker | part | passes when |
|---|---|---|
| particles | pops.out | particles still alive when the sim stops (the fold cuts them off mid-loop), run one more frame, draw under 1 8-bit level of the atlas after exposure |
| particles | pops.in | particles born before recording starts (they appear from nowhere at loop frame 0) draw under 1 level |
| particles | pops.bounds_kill | particles the sim's 5 m bounds delete while inside the card draw under 1 level |
| particles | series.rate | the emission rate's bend (second difference) across the seam <= 1.2 x the largest bend elsewhere |
| particles | series.card, series.light | particles in the card and light drawn: seam step <= 1.2 x the 95th-percentile step |
| particles | world | the plume and wind, sampled over the card at 16 times, equal themselves one period later (within 1% of the top speed) |
| particles | image | the displayed RGBA last -> first step <= 1.2 x the 95th-percentile step |
| ripples | continuation | the field the sim makes one period on equals frame 0: max stored normal difference < 1 level |
| ripples | image | normal-map last -> first step <= 1.2 x the 95th-percentile step |

`tests.py` plants a fault for each part (sim stopped early, rain still falling, warm-up kept, gusts off whole cycles,
a rate ramp, plume swirl off the loop, bounds deleting sparks in view, frames not folded; ripples with 2 or 0 earlier
periods) beside clean runs.
| fill | the mean share of the cell with alpha > 0.02 is >= `fx_meta.fill_min` (default 0.12; campfire sets 0.08 through `atlas.fill_min`). Sparks, embers, rain, snow, splash, lightning and debris kinds always pass |
| budget | longest atlas side <= `--max` (4096) and webp size <= `--mb` (3.0 MB) |
| alive | median frame step / mean frame content >= 0.05, or >= 0.02 for smoke, steam and dust. Normal maps measure content from the flat normal |

### Domain check (fx_meta.domain; bake_gas, judged in atlas edge_leak)

The border alpha can't see a gas domain that is too small: the solver's sponge (3 cells at the sides, a damped top) and
the card's soft window (`render.fade_top`, `render.fade_side`) fade a cut-off cloud to nothing at the edge, so the card
shows a cloud cut off flat, not a hard edge. `fluid.Gas` sums the smoke the sponge deletes (`lost_side`, `lost_top`)
and the smoke made (`made`). `fx_meta.domain.lost_share` is the worst frame's lost / (lost + smoke present), with
`worst_frame`, `first_over_frame` and the side/top split. It passes when <= `atlas.domain_lost_max` (default 0.02).
Judged only for one-shot effects (`loop` false): looping plumes leave through the top by design.

`ground_cut` (bake_gas): true for fire, torch, smoke, steam and dust kinds, and for any gas effect whose source reaches
the ground (`logs`, `disc`, or a `point` source with `src_at` z - `src_r` <= one cell). `ground_cut` in effects.json wins.

### Fire-to-smoke transition (fx_meta.transition; explosion kind, judged in judge.py)

`measure.transition()` on the flipbook's emitted light per frame (mean luminance of the premultiplied RGB), the glow's
R/G per frame and the sim's emission-weighted soot temperature per frame. After the light peaks:

| check | passes when |
|---|---|
| drop | no single frame loses more than 0.5 of the peak light (a pop or a switch-off) |
| fade | the glow takes >= 3 frames to fall under 10% of the peak |
| colour | while the glow is >= 10% of the peak, its R/G moves <= 0.35 per frame |
| glow_out | the emission-weighted soot temperature in the last frame still >= 5% of the peak is 700 to 1100 K (hot soot can't go dark; soot near the Draper point, 798 K, is too faint to show beside a fireball) |

`fx_meta.transition` also keeps `light` and `soot_T_K` per frame. A failed transition is a judge issue ("fire-to-smoke off").

### measure.py and judge.py (verdict.json)

`measure.py` masks the effect in each frame (frame files are resized to 320 px wide). For fire, embers, sparks, lightning, explosion
and torch the mask is bright pixels: luma > max(0.55, 0.7 x 99th percentile), lightning > max(0.5, 0.6 x 99.5th
percentile). For other kinds it is pixels that change: frame-to-frame luma change > max(0.02, 0.5 x 97th
percentile). It reports area, area variation, flicker and brightness frequencies, change rate, colour ratios
(R/G, G/B), mask saturation and luma, frame luma and contrast, and roughness (perimeter^2 / area).

Stats judged per kind (`measure.JUDGED`):

| kind | stats |
|---|---|
| fire | flicker_centroid_hz, area_cv, change, rg, gb, mask_sat, rough |
| torch | flicker_centroid_hz, area_cv, change, rg, gb, mask_sat |
| embers | change, rg, gb |
| sparks | change, rg, gb, rough |
| smoke | area_cv, change, flicker_centroid_hz |
| dust, steam, splash, rain | area_cv, change |
| lightning | rough, mask_sat, gb |
| explosion | change, rg, gb, area_cv |

A stat passes when it is inside the real clips' [min, max] widened by 25% of that range on each side, or, with 5 or
more clips, within 2 standard deviations of their mean. With fewer than 2 clips a stat is only noted.

`judge.py` gives PASS only when there are no issues. Each of these is an issue:
- fewer than 3 real clips
- a judged stat outside the real spread
- CLIP (ViT-L-14-quickgelu, OpenAI weights): the share of real clips that are less typical than ours (similarity to
  the real clips' centroid, leave-one-out for the real ones) is below `judge.rank_min` (default 0.2), or our realness z (video frame vs 3D render, CGI, game effect, digital painting
  prompts) is below `judge.realz_min` (default -2.5). If torch or open_clip is missing or there are no clips, "CLIP check not
  run" is itself an issue, so a run without CLIP never passes
- any failed gate in `atlas_gates.json`
- a failed rule in `fx_meta.world`. Particles: `solids` checks every particle at birth and after every substep
  (warm-up and closed shutter included), every streak end drawn, and the raw radiance in card rows wholly below the
  ground line. It passes only when at least one particle was checked, none was more than 1 cm below ground and no
  pixel below the ground line was lit; it records `min_z_m` (true lowest, not capped at 0), `drawn_min_z_m`,
  `checked`, `below`, `first_below` (birth or step, sim time, depth) and `image_px_below`. `ground_cut` is true only
  when the card starts at the ground (`view_z0` 0)
- a failed `fx_meta.transition` (explosion from bake_gas, see Fire-to-smoke transition)
- a failed `fx_meta.physics` (fire and torch from bake_gas): mean flame height L must be 0.6 to 1.6 x Heskestad
  L_H = max(0.05, 0.235 Q^0.4 - 1.02 D), and the puffing rate 0.5 to 2 x f = 1.5 / sqrt(D), with D = `sim.ring` when
  `sim.source` is "logs", else 2 x `sim.bed_r`

`verdict.json` also records `real_self_pass`: the share of real clips that pass when judged against the others. It is
reported, not gated.

### Smoke flicker (flicker_centroid_hz vs flicker_robust_hz)

`flicker_centroid_hz` is still the judged smoke stat, but on smoke it does not measure flicker. Its signal is the area of
the frame-difference mask, so a puff peaks twice per cycle (reads ~2x the rate), differencing pushes slow drift toward
the middle of the band, camera noise crossing the mask threshold adds white flicker, and a clip converted to 25 fps
from 30 or 60 drops a frame on a 5 Hz beat. `flicker_study.py` shows it on `synth_smoke.py` plumes with a known truth
(5 seeds, 100 frames at 25 fps, 320 x 180; noise in 8-bit levels at mid grey):

| clip | truth | old Hz | new Hz |
|---|---|---|---|
| steady, clean | 0 | 1.4 - 2.5 | 0 |
| steady faint, noise 2.5 / 5 / 8 | 0 | 2.4-3.5 / 3.3-4.7 / 4.5-5.1 | 0 |
| steady, shot at 24 / 30 / 60 fps | 0 | 5.5-6.1 / 7.1-7.4 / 8.6-9.0 | 0 |
| steady, 2% lamp flicker at 5 Hz | 0 | 3.8 - 5.8 | 0 |
| puff 1.5 Hz (clean / faint, noise 8) | 1.5 | 1.7-2.9 / 4.3-4.8 | 1.46 - 1.55 |
| puff 3 Hz faint, noise 8 | 3 | 4.7 - 5.2 | 2.98 - 3.00 |
| puff 6 Hz | 6 | 6.8 - 7.3 | 5.99 - 6.00 |
| puff 2 Hz shot at 30 fps / under the lamp | 2 | 7.2-7.5 / 4.0-5.5 | 1.98 - 2.00 |
| puff 1.5 Hz, weak (depth 0.1), faint, noise 5 | 1.5 | 3.4 - 4.6 | 0 (below detection) |

So the real clips' 4.6 - 7.9 Hz fits camera noise, frame-rate conversion and lamp flicker, and is not evidence of a smoke
flicker at that rate.

`flicker_robust_hz` (measure.flicker_robust, reported by `measure()` for every kind, not judged yet) never differences
frames. It follows the light level in 8 px tiles, splits each tile into two interleaved halves and keeps only their
cross-spectrum, so camera noise (independent between halves) averages out and the medium's motion stays. The frame is
first divided by the median relative level over all tiles (a lamp). Medium tiles are those whose halves agree and whose
light moves more than 0.75 level. A flicker is a spectral line that stands >= 4 x above a power-law fit of the medium's
spectrum and is in phase across each row of the plume (row coherence >= 0.6); otherwise it is 0.0. Also reported:
`flicker_prominence`, `flicker_hcoh`, `flicker_depth` (line rms / tile light), `coherent_centroid_hz`, `medium_tiles`,
`noise_levels` (camera noise estimate, 8-bit levels) and `repeat_frames` (frames identical to the one before, a sign of
frame-rate conversion). Limits: puffs at depth ~0.1 on faint smoke read 0; a plume filling more than half the frame
would be taken for the lamp; a puff wavelength under ~2 tiles (16 px) is missed.

To judge smoke on it, re-run `ref_footage.py` on the real smoke clips (needs the clips; footage.json then carries the new
keys), check `repeat_frames` and `noise_levels` per clip, then set `JUDGED['smoke']` to `flicker_robust_hz` in place of
`flicker_centroid_hz`. Fire and torch use the bright-pixel mask, not differences, so the 2x and noise faults above do not
apply to them in the same way; they keep `flicker_centroid_hz`.

### judge_looks.py (looks_verdict.json)

For each clip and look, on frame t (middle + 9 for clips longer than 30 frames, else the last; Echo is built at
t - 18 with ghosts from later frames), with values from `looks.gates` (the code defaults are the same):

| check | fails when |
|---|---|
| grounded | realness z of the looked frame < plain frame z - `real_drop` (1.0) |
| striking | CLIP distance < `clip_dist` (0.04) and mean pixel change < `pix` (0.03) |
| original | closeness to stock game-look prompts > plain frame's + `cliche_margin` (0.01) |
| legible | luma structure correlation with the plain frame < `legible` (0.55) |

A look gets PASS when the share of clips with no issue is >= `gates.pass_share` (default 0.8; not set in
effects.json).

## CPU, GPU and network

- Need torch: `fluid.py`, `vrender.py`, `bake_gas.py` (CUDA when available, else CPU), and `make_particles.py` and
  `make_lightning.py` (they import `vrender`). `judge.py` needs torch and open_clip for its CLIP check;
  `judge_looks.py` needs both to run at all.
- numpy, scipy and PIL only, CPU: `atlas.py`, `measure.py`, `backplate.py`, `timelook.py`, `make_ripples.py`,
  `make_footprint.py`, and `ref_footage.py` (plus ffmpeg and ffprobe; CLIP is optional there).
- Network: `ref_footage.py` (Commons API and video files), `backplate.py` plates, `make_footprint.py`
  `render.ground_scan` and `make_ripples.py` `render.env_hdri` (Poly Haven API, with a User-Agent header), and
  `run.sh` installs. Poly Haven files are cached in `~/.cache/tw_plates` and `~/.cache/tw_scans`. LESSONS.md notes
  that Commons video downloads return 429 from the dev container, so footage is fetched on the pod.

## Sources and licences (as the code states them)

- Real footage: Wikimedia Commons videos, used only to measure, never shipped; titles and page URLs are recorded in
  `footage.json` and `verdict.json`.
- Photo plates (`backplate.py`), the lakeside reflection (`make_ripples.py`) and ground scans (`make_footprint.py`):
  Poly Haven, CC0.
- The gas solver, renderer, particles, lightning, ripples and footprints are this pipeline's own code (`fx.json`
  source: "tools/pipes/effects (own solver, real-light render)").

## Tests

    python3 tools/pipes/effects/tests.py
    PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider tools/pipes/effects/tests.py

`tests.py` prints PASS, FAIL, SKIP or KNOWN-BUG for each case and a `TESTS` summary line, and exits 1 if any case
fails. It runs on CPU with no network and no model downloads, uses fixed seeds, writes only to a tempdir it removes,
and takes about 20 s. Scripts that run at import (atlas, judge, make_footprint, make_ripples, ...) run as
subprocesses on tiny synthetic inputs, with `HOME` in the tempdir so the Poly Haven caches can be pre-filled.

It covers `measure.py` stats and spread rule, `timelook.py` (align recovers a known pan and zoom, Rewind stays
neutral under a camera pan and splits colour on world motion, and under a zooming, drifting camera
(synthetic dry-stone wall + thrown ember: only the ember splits, a hand-cart over ~45% of the frame does not drag the
camera, six planted faults each fail for the right reason), Echo, Freeze reads every `looks.freeze` value, flash
falloff, Unmaking), every atlas gate with inputs that must fail, `judge.py` issues from fake measurements,
`backplate.py` geometry and compositing, footprint outline and soil rules, ripples (tiling, spreading rings,
determinism, env photo), `ref_footage.py` offline (search parsing, event window, a full `main()` run on a local
video), and `effects.json` against the code and the pod queue.

Cases for `vrender`, `fluid`, `bake_gas`, `make_particles` and `make_lightning` run only when torch is installed
(SKIP "needs torch" otherwise). The `judge_looks` case also needs open_clip and runs only with `FX_TESTS_CLIP=1`,
because it loads CLIP weights. A KNOWN-BUG case shows a real bug and counts as neither pass nor fail; it reports PASS
once the bug is fixed.

Known solver issue (no test case yet): the limited MacCormack scalar advection in `fluid.py` is not conservative. On
CPU (quick res) the explosion_small smoke total grows ~6x after the burn ends and dust_puff's dust ~11x; with
`sim.maccormack` false the totals stay within ~5% of what was made. So the clouds spread without thinning.

Known bugs the tests show (KNOWN-BUG cases):
- `make_footprint.py:51`: the sand relaxation (200 local blur passes where the slope is too steep) stalls, so sand walls
  stay near 69 deg instead of the 34 deg angle of repose.
- `atlas.py:69`: the fill gate judges against `fx_meta.fill_min` but always writes `"min": 0.12` in `atlas_gates.json`.
- `effects.json:554`: `dust_puff` `sim.burst_up` is never read by `fluid.py` or `bake_gas.py`.
- `run_decals.sh:12`: only `photo.query` reaches `qa/photo_ref.py`; the footprints' `photo.title_any` and
  `photo.subject` are unused.
- `timelook.py:45`: `align()` caches by `id(F)`, so a frame list changed in place (or a new list that reuses a freed
  id) gets a stale shift. `judge_looks.py` keeps its lists alive and unchanged, so it is not affected today.
