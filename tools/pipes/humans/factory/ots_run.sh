#!/bin/bash
# ots_run.sh GLB OUT.jpg : player camera check (Season 0): 3.6 m, eye 1.75 m, 0.55 m right, ~60 deg vertical FOV (31 mm), full phone frame. VIEWS default 8 sides.
# 40 mm, aimed at the upper back/head (over-the-shoulder framing), full phone frame (no crop).
cd /home/user/rv; MOTION=/home/user/rv/mocap_fit.glb NOFINGERS=1 ROTONLY=1 SPP=${SPP:-32} FAR_DIST=${FAR_DIST:-3.6} CAM_H=1.75 TGT_H=1.3 CAM_SIDE=0.55 LENS=31 NOCROP=1 OTS_PITCH=0.13 /tmp/blw -b -P far.py -- $1 $2 ${CLIP:-Idle_Talk} ${FRAC:-0.3} 2>&1 | grep -E "FAR|rror" | tail -3
