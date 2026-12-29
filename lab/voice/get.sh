#!/bin/bash
# one language of FLEURS (CC BY 4.0): text lists, dev, test, train (first part only; the archive is cut when enough is there)
l=$1; d=/home/user/data/$l; mkdir -p $d/wav; B=https://huggingface.co/datasets/google/fleurs/resolve/main/data/$l
for s in dev test train; do curl -sL --retry 4 -o $d/$s.tsv $B/$s.tsv; done
for s in dev test train; do mkdir -p $d/wav/$s; curl -sL --retry 4 $B/audio/$s.tar.gz | tar xzf - -C $d/wav --no-same-owner; done
echo $l $(du -sh $d | cut -f1) $(ls $d/wav/train | wc -l)
