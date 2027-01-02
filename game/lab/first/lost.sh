#!/bin/bash
# bash lab/first/lost.sh N "good 1" : where mission N leaves a player without a word (see lost.ts); ALL=1 shows the good lines too
N=$1; H=$(dirname "$0"); cd "$H/../.."; P=lab/first/m$N/play.ts; [ "$N" = 5 ] && P=lab/first/bot5.ts; B=$(ls lab/first/m*/build.sh | grep "/m$N/" || echo lab/first/m7/build.sh)
BAN=$(grep -oE -- '--banner:js="[^"]*"' "$B" | head -1 | sed 's/^--banner:js="//; s/"$//')
npx esbuild "$P" --bundle --platform=node --outfile=/tmp/lost$N.cjs --log-level=error --define:import.meta.url='"http://x/a/b"' --inject:lab/first/lost.ts --banner:js="$BAN" && node /tmp/lost$N.cjs $2
