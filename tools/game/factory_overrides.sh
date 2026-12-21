#!/usr/bin/env bash
# Swap factory-fixed glbs (objects factory thread, same ids/node names) over the GAME_FREEZE fetch.
# freeze.py --fetch overwrites them: run this after every freeze run and before every build.
# The list below pins each file by sha256 so a build never picks up an unreviewed re-export.
set -euo pipefail
SRC=${FACTORY_DIR:-/mnt/project-files/turnwater/factory/objects/fixed}
DST=$(dirname "$0")/../../game/public/freeze
LIST=$(dirname "$0")/factory_overrides.txt
[ -d "$SRC" ] || { echo "factory_overrides: $SRC missing, keeping freeze glbs" >&2; exit 0; }
while read -r id sum; do
  [ -z "$id" ] || [ "${id:0:1}" = "#" ] && continue
  f="$SRC/$id.glb"; [ -f "$f" ] || { echo "skip $id (missing)" >&2; continue; }
  got=$(sha256sum "$f" | cut -c1-16)
  [ "$got" = "$sum" ] || { echo "skip $id (sha $got != pinned $sum)" >&2; continue; }
  cp "$f" "$DST/$id.glb"; echo "override $id"
done < "$LIST"
