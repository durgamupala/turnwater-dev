
## c2-c4 + comb rounds (22 Dec, realism gate r8/r9)
- hide_real.py: scanned CC0 leather grain + large-scale scan tone (HR_LOW), wandering seams, HR_NOBACK, HR_YOKE (c2 only), HR_RBLOT.
  HR_C4=1 (c4): scratches/scuffs/stains (HR_C4K), panel tone+hue+grain, sharp inner-elbow + armpit creases (HR_CREASE),
  lapped side/armhole/shoulder seams with sinew stitches (HR_LAP), rawhide belt kind (HR_BELT regex, HR_BELT_RGB).
- hide_skirt.py SKIRT_SLITS='90:20,270:20' = four-panel skirt (c3+). Coat c3: ease .015 convex .15 sleeve_ease .006.
- garment_folds.py GF_BIG/GF_BUCKLE; belt_shape.py BS_KNOT_CM 0 BS_SAG_CM 1; collar_inner.py (back/sides only).
- backcut.py: removes body/scan faces under the tunic at the upper back (torn scan skin poked through as a slit). Run it LAST,
  again after comb_h.py (the hair glb brings its own david_scan).
- comb_h.py BASE HAIR OUT: swap the hair thread's david_scan + hair_fuzz in, then the skin set's apply/david_hands/hand_shape.
- Never commit glbs/images here (scan textures of real people; repo is public).
