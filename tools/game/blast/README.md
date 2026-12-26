# The blast, worked out by our own engine
1. `python3 blast.py run.npy 152`: hot gas, earth and smoke in a box of air, six seconds (about 3 minutes, no graphics card).
2. `python3 shot.py run.npy out 256 atlas .035`: 64 moments (8 x 8), each lit from six sides.
3. `python3 pack.py one.npy two.npy ../../../game/public/foot`: `blast_1.webp` = light from right, left, top + how thick; `blast_2.webp` = light from behind, front, heat, share of earth (alpha is 128 + half).

The game (`game/src/foot/blast.ts`) mixes the six lights by where the sun stands. Moment n is at 6 s x (n/63)^1.75 + 0.012; a bigger blast runs slower (square root of its size).
Look at it: `lab/blast/hill.cjs`, `street.cjs`, `fires.cjs`; speed: `speed.cjs`.
