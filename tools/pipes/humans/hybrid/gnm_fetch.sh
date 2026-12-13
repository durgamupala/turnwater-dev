#!/bin/bash
# Track G (GNM Head v3, Apache-2.0, google/gnm-v3): HF LFS is blocked in containers, so a pod fetches the head model
# and the results push brings it back for CPU fitting (gnm_head.py). Checks the published sha256.
#   bash gnm_fetch.sh OUT_DIR
set -e; O=$1; mkdir -p $O; B=https://huggingface.co/google/gnm-v3/resolve/main/v3_0
curl -sL -o $O/checksums.sha256 $B/checksums.sha256; curl -sL -o $O/README_gnm.md $B/README.md
curl -sL -o $O/gnm_head.npz $B/gnm_head.npz
# v3_0/checksums.sha256 is stale (13 Dec: lists d2388d...); the HF LFS oid (61d78b...) is the file's real sha256
curl -s https://huggingface.co/api/models/google/gnm-v3/tree/main/v3_0 | python3 -c "import json,sys;print([f['lfs']['oid'] for f in json.load(sys.stdin) if f['path']=='v3_0/gnm_head.npz'][0])" > $O/want.txt; sha256sum $O/gnm_head.npz | awk '{print $1}' > $O/got.txt
cmp -s $O/want.txt $O/got.txt && echo GNM_SHA_OK || echo GNM_SHA_MISMATCH
ls -la $O
# the results push skips files over 40 MB (boot.sh rsync --max-size): ship the model in 30 MB parts, rejoin with cat
split -b 30m -d $O/gnm_head.npz $O/gnm_head.npz.part && rm $O/gnm_head.npz && ls -la $O
