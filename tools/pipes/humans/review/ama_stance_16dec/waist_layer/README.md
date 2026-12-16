# Ama waist: top hem over the shorts (16 Dec)

waist_before_after.jpg: left = Duet cloth set as merged (torn flap over the waistband, khaki band); right = fixed CLOTH_LAYER.
Fixes in hybrid/cloth_real.py: the top/shorts cut takes the NEARER of the two cloth colours (faded denim failed the old
0.4 x gap test and the cut ran down to the crotch at 0.82 m; now 0.99 m); the top is pushed away from the body axis
(the shell's winding faced in, so it was pushed inside its own underlap); texels near the hem that are not clearly their
layer's dye are refilled from that layer's clean cloth (CLOTH_LAYER_FILL; the colour shift left a khaki band); the
underlap is kept 3 mm inside the top after the fold passes (CLOTH_UNDERLAP_MM).
CLOTH_TORSO_FIELD and SKIRT_FLARE stay off for her. Photo check (ama_w, 3 views): -5.33 vs -4.80 without the layer
(within about twice the check's spread); eye check on close-ups and 8 sides is clean, so the layer is on.
