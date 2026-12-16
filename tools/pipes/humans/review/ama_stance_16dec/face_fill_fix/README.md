# Ama face skin fill fix (16 Dec)

The square tone patches on her face came from the push-pull fill that fills unbaked texels: each coarser level was
upsampled by nearest repeat, so the fill showed as blocks (worst in the GNM head skin and the shorts waistband).
Now bilinear (`_up2`) in hybrid/gnm_head.py, hybrid/scan_wear.py and hybrid/cloth_fill.py.

face_before_after.jpg: left = before, right = after (same build, Duet Ama flag set, real stance).
Photo check (ama_w checked refs, 3-view median): -4.43 (views -4.81/-4.43/-4.30); before -4.42. The fix shows at
close range, not at field distance. Real scan control -1.24.

The Duet Ama flag set is now the default for ama in run.sh (NOFLAGS=1 for the old path); other people stay off until
A/B'd on them. Texture sheets are not committed (they hold scanned people's skin).
