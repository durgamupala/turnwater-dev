#!/bin/bash
# gpu_boot.sh: tiny RunPod start script for a one-off private job. Clones the private agole branch with the pod's
# GitHub secret and runs JOB (path inside that clone). The job removes the pod itself; KILL is a hard stop here too.
W=/workspace; mkdir -p $W; cd $W; exec > $W/boot.log 2>&1
( sleep $(( ${KILL:-8400} + 600 )); runpodctl remove pod $RUNPOD_POD_ID ) &
h=$(printf 'x-access-token:%s' "$GH1" | base64 -w0)
git -c http.https://github.com/.extraHeader="Authorization: Basic $h" clone -q --depth 1 -b "$OUT_BRANCH" https://github.com/durgamupala/agole $W/a || { runpodctl remove pod $RUNPOD_POD_ID; exit 1; }
git -C $W/a config http.https://github.com/.extraHeader "Authorization: Basic $h"
export GIT_TERMINAL_PROMPT=0
bash $W/a/$JOB
