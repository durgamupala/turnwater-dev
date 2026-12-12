# sound: every sound cue the game plays

One pipeline for ambience loops, one-shots (footsteps, bells, horns, knapping) and in-world music (gramophone, radio).
`cues.json` lists every cue the game asks for. Each cue is made by up to three routes, every route is judged by the
same gates against real recordings it was not made from, and `pick.py` keeps the best route per cue. Only cues that pass
every gate ship (`export.py`).

## Routes

| Route | Script | What it is | Licence of the output |
|---|---|---|---|
| synth | `synth.py` | Our own sounds from physical models: bubbles (Minnaert resonance), fire crackle + roar, wind, rain, crickets, footsteps per surface, bells (inharmonic modal partials), horns and whistles (pulse source through resonances), fridge hum, kettle, pouring. Era I camp and tools: hot stones in water (film then nucleate boiling), adze into green wood, rawhide frame drum (Bessel membrane modes at the instrument's own f01), pebble rattle and shell beads (particle collisions through the shell's modes), bone flute phrases on the flute's own designed notes, spear-thrower cast (Aeolian tone, Doppler, air absorption), and friction (stick-slip) for the tally notch, awl through hide and the turning roast spit. Music: `compose.py` writes an original tune, `players.py` gives it the sound of the thing playing it. | Own work. Music uses FluidR3_GM samples (MIT). |
| real | `real_build.py` | Built from the "build" half of real recordings (CC0, public domain, CC-BY). Loops: clips over 9 s with a similar low background, steady part only, low end (< 400 Hz) matched, chained with correlation-aware 3 s crossfades, wrapped. One-shots: single events cut at onsets. | CC0 / PD / CC-BY, credited in `credits.json` |
| real1 | `real_build.py` with `LOOP_MODE=single` | Loops only: one whole recording looped on itself (keeps one place's character). | as real |

`real_build.py` skips music and cues with `source: synth_only` (Veyra's own inventions: no one has recorded them).
A cue with fewer than 2 build clips, or fewer than `max(2, n // 2)` clean events, stays synth.

## Flow (one round on the pod: `run_pod.sh ROUND`)

    refs_pod.py  cues.json -> $R/refs: bar refs (ogg, features, CLAP embeddings) + build clips in $SHIP (flac)
        |
        +-- synth.py                     -> ROUND/synth/<cue>/<cue>_<k>.wav
        +-- real_build.py                -> ROUND/real/<cue>/...      + credits.json
        +-- LOOP_MODE=single real_build  -> ROUND/real1/<cue>/...     (loop cues only)
        |
        |   for each route: gates.py -> gates.json, clap_score.py -> clap.json
        v
    pick.py      best route per cue -> ROUND/final (+ gates.json, clap.json, routes.json)
    sheet.py     spectrograms, ours beside real refs -> ROUND/sheet.jpg
    export.py    --all: ogg + manifest.json -> ROUND/final/export
    cue_check.py every cue an item asks for exists and passes
    listen.py    one HTML page: passing cues, ours beside two real recordings -> ROUND/listen.html

`run_pod.sh` deletes the round's wavs at the end (the oggs in `export/` stay; synth wavs rebuild from the same seeds).
Without `--all`, `export.py` exports only passing cues; the pod round uses `--all` so failing cues can be heard,
marked `pass: false`.

## Commands

    python3 synth.py cues.json OUT [cue ...]                      # source: synth cues only; CPU
    python3 real_build.py cues.json REFS OUT [cue ...]            # SHIP=<build clips>, LOOP_MODE=single for real1
    python3 gates.py cues.json OUT [ref_feats.json]               # -> OUT/gates.json
    python3 clap_score.py cues.json OUT REFS                      # pod: CLAP weights from Hugging Face -> OUT/clap.json
    python3 pick.py cues.json FINAL ROUTE_DIR [ROUTE_DIR ...]
    python3 sheet.py cues.json OURS REFS OUT.png [cue ...]
    python3 export.py cues.json FINAL OUT [--all]
    python3 cue_check.py MANIFEST.json [ITEM.glb ...]             # exit 1 if any asked-for cue is missing or failing
    python3 listen.py cues.json EXPORT REFS OUT.html
    python3 refs_pod.py cues.json OUT [KEEP=12] [CAND=90]         # pod only (FSD50K, Commons, CLAP)
    python3 compose.py waltz|swing SEED OUT.wav                   # needs the fluidsynth program and FluidR3_GM (SF2=...)

On the pod, `pod_worker.sh` (started once from the pod queue) pulls this branch every minute and runs each new line of
`pod_jobs.txt` once (`name: command`, `$R = /workspace/results/sound`), skipping names in `pod_jobs_done.txt`. It
installs fluidsynth, fluid-soundfont-gm, ffmpeg and the Python packages it needs, and exits after 40 idle minutes.
Reference downloads and CLAP weights stay cached on the pod disk.

## What runs where

- CPU anywhere: `synth.py`, `real_build.py`, `gates.py`, `pick.py`, `export.py`, `cue_check.py`, `listen.py`, `sheet.py`,
  `players.py`, and `compose.py` (rendering needs fluidsynth).
- Pod only: `refs_pod.py` and `clap_score.py` (Hugging Face dataset and CLAP weights; the cloud container cannot
  download them, LESSONS: Sound).

## cues.json

Per cue: `id` (the name items use), `kind` (`loop`, `shot` or `music`), `lufs` (integrated loudness target), `dur`
(loops, seconds), `n` (variations, default 1), `source` (`synth`, `real` or `synth_only`), `surface` (footsteps:
grass, dirt, gravel, stone, sand, leaves, snow, wood), `music` (`player` gramophone or radio, `style` waltz or swing),
`era`, `items`, `uses`, `impact` (true: judged by the impact decay rule like steps and knapping), `tuning` (instrument cues: the numbers from the instrument's design in devices/acoustics.py; tests.py checks synth.py uses the same), and for the real bar: `prompt`, `not`, `ref` (FSD50K classes), `ref_kw`, `not_title`,
`need_title`, `commons`, `only_commons`. `synth.py` writes only `source: synth` cues. A cue id in both `LOOPS` and
`SHOTS` is made as a loop (the siren is a held loop; its one-shot model in `SHOTS` is not used).

## Gates (numbers as in the code)

Technical, every file (`gates.technical`):

| Check | Fails when |
|---|---|
| loudness | loop: more than 1 LU from `lufs`; one-shot and music: outside `lufs` -6 / +1 |
| true peak | above -1 dBTP (4x oversampled) |
| DC | mean above 0.002 |
| clipping | any sample at or above 0.999 |
| sample rate | not 48000 |
| loop seam | sample jump at the wrap above the file's own p99.9; spectral flux at the wrap above p99.9 of 1000 random points; level step above max(1 dB, p95 of the file's own steps) |
| loop length | under 12 s |
| one-shot start / tail | first sample above 0.001; last 10 ms above -60 dBFS |
| impacts cut short | footsteps, knapping and cues with `impact: true`: under 60 ms from the last -15 dB moment to -60 dB |
| variations | loudness spread above 3 dB; kind `shot` only: two variations correlate above 0.9, or fewer files than `n` |

Real-recording bar (`gates.vs_real`, against the bar half of the refs, never the build half):
- fewer than 4 refs: no bar, the cue cannot pass real.
- features compared as robust z against the refs' spread (median; std with a floor per feature). Loops use centroid,
  centroid spread, flatness, rolloff, dynamics, three envelope-modulation bands and onset rate; one-shots centroid,
  flatness, rolloff, attack and 30 dB decay; music centroid, flatness, rolloff and dynamics.
- fails when the RMS of the z values is above max(1.0, p80 of each ref's own leave-one-out distance), when any single
  feature is beyond |z| 4, or when the third-octave spectrum shape is further from the refs' median than p80 of the
  refs' own leave-one-out spread.
- control: each ref judged against the others. Below 0.5 the bar is not valid and the cue fails real.
- footsteps are judged as walks: two 6 s walks of the variations at about 1.8 steps per second over a -58 dB floor.

CLAP (`clap_score.py`, laion/larger_clap_general, Apache-2.0): the sound must match `prompt` more than every `not`;
with 4 or more refs, prompt match not below the refs' p10, distance to the refs' centroid not above the refs' own
leave-one-out p90, and it must not read as synthetic more than the refs do (real-vs-synth margin within one std,
minimum 0.02). Fewer than 4 refs fails ("CLAP bar not set").

`pick.py` keeps, per cue, the route that passes every gate; between equals, fewer failures, then the smaller CLAP
distance. A cue passes only with technical, real and CLAP all passing.

## Licences

- Bar refs (judges only, never shipped): FSD50K clips with CC0 or CC-BY (NC, SA and Sampling+ dropped), Wikimedia
  Commons recordings whose licence name is CC0, public domain, PD-* or starts with "CC BY" (BY-SA included: the bar
  only measures them).
- Build clips (shipped inside real-route sounds): CC0, public domain or CC-BY; SA and NC are dropped. Every clip used is
  in `<cue>/credits.json` and in the manifest; CC-BY authors must be credited in the game.
- Synth sounds: own work. Music: own compositions, FluidR3_GM samples by Frank Wen (MIT).

## Tests

    python3 tools/pipes/sound/tests.py              # PASS / FAIL / SKIP / KNOWN-BUG per case, exit 1 on any FAIL
    python3 tools/pipes/sound/tests.py real_build   # only cases whose name contains the words
    python3 -m pytest tools/pipes/sound/tests.py    # same cases (SKIP -> skipped, KNOWN-BUG -> xfail)

CPU only, no network, no downloads, fixed seeds, about 20 s, writes only to a temp folder. Needs numpy, scipy,
soundfile, librosa, pyloudnorm, mido and matplotlib. Every gate gets sounds it must fail as well as ones it must pass.
Scripts that run at import (real_build, pick, export, cue_check, listen, sheet) run as subprocesses on small made-up
inputs. CLAP and refs_pod need torch, transformers and model weights: only their licence filter runs here.
`compose.render` is skipped without fluidsynth.

Known bugs the tests found are fixed (12 Dec): siren loop cycles fit the loop length, not loop + crossfade; a second
equal hit before or after the loudest drops the event; a CLAP distance of 0 counts as closest. A new KNOWN-BUG case
should be fixed, not left.
