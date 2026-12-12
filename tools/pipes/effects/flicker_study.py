# Prints what flicker_centroid_hz (old) and flicker_robust_hz (new) report on synthetic smoke with a known truth
# (synth_smoke.py): steady plumes under camera noise, frame-rate conversion and a lamp, and plumes puffing at set rates.
# CPU only, about 3 minutes, writes nothing.   python3 tools/pipes/effects/flicker_study.py [seeds, default 5]
import os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, measure, synth_smoke as S

CASES = [('steady, clean', 0, {}), ('steady, noise 8', 0, dict(noise=8)),
         ('steady faint, noise 2.5', 0, dict(thick=0.2, noise=2.5)), ('steady faint, noise 5', 0, dict(thick=0.2, noise=5)),
         ('steady faint, noise 8', 0, dict(thick=0.2, noise=8)),
         ('steady, shot 24 fps', 0, dict(src_fps=24, noise=2.5)), ('steady, shot 30 fps', 0, dict(src_fps=30, noise=2.5)),
         ('steady, shot 60 fps', 0, dict(src_fps=60, noise=2.5)), ('steady, 5 Hz lamp 2%', 0, dict(light_hz=5, light_depth=0.02, noise=2.5)),
         ('puff 1.5 Hz', 1.5, dict(noise=2.5)), ('puff 1.5 Hz faint, noise 8', 1.5, dict(thick=0.2, noise=8)),
         ('puff 3 Hz faint, noise 8', 3, dict(thick=0.2, noise=8)), ('puff 6 Hz', 6, dict(noise=2.5)),
         ('puff 2 Hz, shot 30 fps', 2, dict(src_fps=30, noise=2.5)), ('puff 2 Hz, 5 Hz lamp', 2, dict(light_hz=5, light_depth=0.02, noise=2.5)),
         ('puff 1.5 Hz weak (depth 0.1) faint, noise 5', 1.5, dict(thick=0.2, noise=5, depth=0.1))]

def main(seeds=5):
  print('%-44s %5s  %-11s  %-11s  %s' % ('clip (noise in 8-bit levels)', 'truth', 'old Hz', 'new Hz', 'new prominence / row coherence'))
  for name, hz, kw in CASES:
    kw = dict(kw); kw.setdefault('depth', 0.35 if hz else 0.0)
    r = [measure.measure(S.smoke_frames(seed=s, flicker_hz=hz, **kw), 25, 'smoke') for s in range(1, seeds + 1)]
    o = [m['flicker_centroid_hz'] for m in r]; n = [m['flicker_robust_hz'] for m in r]
    print('%-44s %5.1f  %4.1f - %-4.1f  %4.2f - %-4.2f  %4.1f-%4.1f / %.2f-%.2f' % (name, hz, min(o), max(o), min(n), max(n),
          min(m['flicker_prominence'] for m in r), max(m['flicker_prominence'] for m in r),
          min(m['flicker_hcoh'] for m in r), max(m['flicker_hcoh'] for m in r)), flush=True)

if __name__ == '__main__': main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
