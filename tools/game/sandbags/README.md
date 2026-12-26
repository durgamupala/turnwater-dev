# Sandbag walls
1. `sacks.py <seed> <half length> w.npz 1400`: every sack is filled, laid and pressed by calculation (about 6 min on 4 cores). Seeds and lengths of the five walls: 21 1.4, 22 1.1, 23 1.5, 24 1.4, 25 1.2.
2. `panels.py folds.webp <sack.glb:face> x8`: creases, hems and stains of sacks sculpted from a picture (`sculpt.json`: prompts and seeds; results in the private repo agole, branch claude/project-thread-jgerbs, pipes/sandbags).
   Used: tied:0 tied:1 tied:0 sewn:1 bent:0 bent:1 tied:1 bent:1.
3. `pack.py <folder> w1=w1.npz ...`: three versions a wall, light worked in, scaled so that its top lies at 1.02 m.
In the game: `src/foot/sandbags.ts`, files in `public/foot/bags` (`more/` = walls the sample does not use).
Cloth: Poly Haven "Hessian 230", CC0 (its broad pale stripes evened out).
Whoever changes the walls: `under()` for sacks must follow the stones, a flat dark sheet cuts through the lowest sacks.
