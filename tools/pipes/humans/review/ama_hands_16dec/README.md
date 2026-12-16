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
