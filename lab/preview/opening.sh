#!/usr/bin/env bash
# The moving opening out of the frames of opening_shots.cjs: bash opening.sh FRAMES_FOLDER OUT.webp FIRST.webp [QUALITY=48]
# An animated picture, not a film: an iPhone that saves its battery does not start films by itself, pictures it does. The shots melt into one another, the last into the first.
set -euo pipefail
F=$1; Q=${4:-48}; S=(street bram pia tove); X=5; T=$(mktemp -d); n=0
for s in "${S[@]}"; do ffmpeg -loglevel error -y -framerate 12 -i "$F/${s}_%03d.jpg" -vf "scale=360:640:flags=lanczos" "$T/${s}_%03d.png"; done
python3 - "$T" $X "${S[@]}" <<'P'
import sys, glob, os; from PIL import Image
T, X, S = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; shots = [[Image.open(f).convert('RGB') for f in sorted(glob.glob(f'{T}/{s}_*.png'))] for s in S]; out = []
for i, a in enumerate(shots):
    b = shots[(i + 1) % len(shots)]; out += a[X:len(a) - X]; out += [Image.blend(a[len(a) - X + k], b[k], (k + 1) / (X + 1)) for k in range(X)]
os.makedirs(T + '/o'); [im.save(f'{T}/o/{k:03d}.png') for k, im in enumerate(out)]; print(len(out), 'pictures')
P
python3 - "$T" "$2" "$Q" <<'P' # every picture whole: else squares of the shot before stay in the next
import sys, glob; from PIL import Image
a = [Image.open(f).convert('RGB') for f in sorted(glob.glob(sys.argv[1] + '/o/*.png'))]; a[0].save(sys.argv[2], save_all=True, append_images=a[1:], duration=[83, 83, 84] * (len(a) // 3) + [83] * (len(a) % 3), loop=0, quality=int(sys.argv[3]), method=6, kmin=0, kmax=1)
P
ffmpeg -loglevel error -y -i "$T/o/000.png" -c:v libwebp -q:v 60 "$3"; ls -la "$2" "$3"
