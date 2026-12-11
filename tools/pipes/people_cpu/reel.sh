#!/bin/sh
# Join one person's action films into a single reel, in the game's action order.
#   sh reel.sh <out folder> <person id>
set -e
OUT=$1; WHO=$2
LIST="$OUT/${WHO}_reel.txt"
: > "$LIST"
for a in idle walk jog run brace crouch cheer yes talk carry work fix sit power cast arms no lantern hit fall getup push chop pick throw roll jump slide; do
  [ -f "$OUT/${WHO}_$a.mp4" ] && echo "file '$(realpath "$OUT/${WHO}_$a.mp4")'" >> "$LIST"
done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$LIST" -c copy "$OUT/${WHO}_reel.mp4"
echo "wrote $OUT/${WHO}_reel.mp4"
