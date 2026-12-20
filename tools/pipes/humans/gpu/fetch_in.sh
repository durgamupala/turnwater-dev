#!/bin/bash
# Pod only: fetch the private Ama inputs (real scan + texture; never in this public repo) from the private agole repo,
# using the auth header boot.sh stored in the pod's out clone.   bash fetch_in.sh DEST
set -eu; D=$1; P=${AMA_IN_PATH:-people_private/ama_pod_20dec}; BR=${AMA_IN_BRANCH:-claude/project-thread-gg932d}
[ -f $D/.ok ] && exit 0
H=$(git -C /workspace/out config http.https://github.com/.extraHeader)
rm -rf /workspace/ama_src; git -c http.https://github.com/.extraHeader="$H" clone -q --depth 1 --filter=blob:none --sparse -b $BR https://github.com/durgamupala/agole /workspace/ama_src
git -C /workspace/ama_src config http.https://github.com/.extraHeader "$H"
git -C /workspace/ama_src sparse-checkout set $P
mkdir -p $D; cp -r /workspace/ama_src/$P/. $D/; ls -la $D; touch $D/.ok
