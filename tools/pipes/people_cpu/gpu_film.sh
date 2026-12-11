#!/bin/sh
# One final high-quality film of every person doing every game action, on a rented NVIDIA GPU.
# Same scene and motion as the CPU previews; only resolution, samples, light bounces and
# hair/grass density go up. Run from this folder after the setup steps in README.md.
#
#   sh gpu_film.sh /path/to/mpfb2/src/mpfb/data /path/to/makehuman/data/eyes out_gpu
#
# Rough time on one RTX 4090 class card (a guess, not measured): 4 to 10 seconds a frame at
# these settings, about 2,300 frames a person, so 8 to 19 hours for all three people.
# Try one action first (--anim walk) to measure; --res 1280 roughly halves the time.
set -e
MH=${1:?MakeHuman data folder}
EYES=${2:?MakeHuman eyes folder}
OUT=${3:-out_gpu}
ALL=idle,walk,jog,run,brace,crouch,cheer,yes,talk,carry,work,fix,sit,power,cast,arms,no,lantern,hit,fall,getup,push,chop,pick,throw,roll,jump,slide
for who in walker ama elder; do
  python3 build.py --char "$who" --mh "$MH" --eyes "$EYES" --out "$OUT" \
    --gpu --samples 128 --res 1920 --detail 2.5 --shots none --anim "$ALL"
  sh reel.sh "$OUT" "$who"
done
