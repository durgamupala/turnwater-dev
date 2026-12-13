#!/bin/bash
# Shrink a pod's agole output clone (/workspace/out). 12 Dec: it reached 91 GB (p54 disk full, hung) because every
# report fetches the whole shared branch tip (17 GB tree, all pods' results) and old tips piled up as packs.
# Keep checked out only what pods read: every status.txt, shared ref caches, LIVE.txt and this pod's own dir.
# Usage: outslim.sh POD [OUT_DIR]
POD=${1:?pod}; O=${2:-/workspace/out}
cd "$O" || exit 0
git config gc.auto 0; git config core.logAllRefUpdates false
git sparse-checkout set --no-cone '/pipes/*/status.txt' '/pipes/*/results/refcache/' '/pipes/*/results/sound/refs/' '/pipes/LIVE.txt' "/pipes/$POD/" 2>&1 | tail -2
git reflog expire --expire=now --all; git repack -adq; git prune --expire=now
du -sh "$O" 2>/dev/null
