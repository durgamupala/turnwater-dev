Stopgap for maps made before surface.py v6 (19 Dec): removes the tile checker from an existing albedo without Blue Marble.
  python fillshift.py alb_8192.jpg height.png fill.jpg 64
  DG_R=128 DG_PS=2 DG_GMAX=1.8 DG_SIG=40 python degrid2.py fill.jpg height.png a.jpg 64
  DG_R=128 DG_PS=2 DG_GMAX=1.8 DG_SIG=3,12,40 python degrid2.py a.jpg height.png fixed.jpg 64
  python phasegate.py fixed.jpg height.png 64   (and at 61/67/69 as controls)
p75 space18: phase energy 2.03 -> 1.23 (controls 1.15-1.19). Faint diamonds stay in deserts; a v6 re-run is the real fix.
