# Ama hands + nails (16 Dec, branch ama-hands, hybrid/hand_real.py)

Run on the people thread's current Ama W (ama_W_bl.glb, 16 Dec 08:30), rest pose, qa/hand_shots.py (85 mm, 4 sides).
Real refs on the sheet: Wikimedia Commons "DZ3 1205 A close-up of a hand adorned with gold rings and deep red nails..."
(CC BY-SA 4.0), "A woman's hands.JPG" (CC BY-SA 3.0), "Hand and power stone bracelets.jpg" (CC BY-SA 4.0).

Reads better: palm lines (heart/head/life), finger flexion creases, wrist creases, knuckle tone, polish colour + gloss.
Still wrong (own eye-check vs refs):
- nails sit too far onto the blunt fingertip and read short/round; real plates are longer than wide and stop at the
  free edge. A pale band near the cuticle persists in every finish (natural_nails_open_issue.jpg): suspect the old
  nails.py plate painted earlier in the chain plus the half-moon width; to check next.
- back of hand barely changes: the scan albedo dominates; tendons/veins/knuckle arcs need more depth or the
  normal strength (HAND_NSTR) raised.
- fingertip GEOMETRY is low-poly and blunt (facets visible at 20 cm): texture alone cannot fix "cm detail"; next step
  is a fingertip/nail-bed geometry pass (rounded pad, raised plate, nail folds) on the MH hand topology.
Opt-in in run.sh (HAND_REAL=1) until the people thread eye-checks it.

## Round 2 (16 Dec ~09:40 UTC): ama_hands_sheet_r2.jpg
- Nail plates are real geometry now (hand_real.py, HAND_PLATES=1 default): one 0.45 mm skinned shell per digit on
  the end bone, laid on the dorsal skin by ray casts from the finger's true centre line (the end bone runs off-centre
  and points into the pad), cuticle rim tucked under the fold, free edge past the tip (cast nails.length_mm; Ama 3).
  Own material nail_plate: natural (a pinker, lighter shade of her own skin, half-moon, free edge), lacquer (gloss,
  coat), dye (grown out). Lacquer is no longer painted on the skin texture: no smears or bare patches.
- The old nails.py footprint is refilled from the surrounding skin when HAND_REAL is on: the pale crescent is gone.
- Still open: blunt low-poly fingertip pads (shape pass next), faint ridge streaks on natural plates under strong sun,
  back of hand changes little (scan albedo dominates).

## Round 3 (16 Dec ~10:05 UTC): ama_hands_sheet_r3.jpg
- Glare streaks / torn plate edges: plate grids Laplacian-smoothed (HAND_PLATE_SMOOTH 6) so they no longer follow
  the low-poly facets, weighted normals, cuticle tuck 0.26 mm, no lengthwise ridges in the plate normal map (any ridge
  read as white streaks in sun). Natural plate roughness 0.40, colour = her skin x (1.65, 1.30, 1.40), faint half-moon.
- Fold skin no longer lightened (pale blotches beside the plate); old nails.py footprint refilled from a wider mask.
- Fingertip rounding (HAND_TIPS=1, Taubin on the end segment) is OFF: 8 passes made almond-pointed tips, 2 passes
  showed dark lines under the tips. The blunt MakeHuman tip needs a body-mesh fix (more loops at the tip), not smoothing.
