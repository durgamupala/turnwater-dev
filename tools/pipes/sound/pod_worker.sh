#!/bin/bash
# Sound worker on the shared pod. Started once from the pod queue (in the background, so it never blocks other threads'
# jobs). Every minute it pulls this branch and runs new lines of tools/pipes/sound/pod_jobs.txt ("name: cmd", run once,
# cwd = this branch checkout, $R = /workspace/results/sound). Results are pushed by the pod's normal 5-minute report.
# Ends after 40 idle minutes. Reference downloads + CLAP weights stay cached on the pod disk between jobs.
B=claude/project-thread-3m375p; S=/workspace/sndsrc; export R=/workspace/results/sound; mkdir -p $R; touch $R/.done
[ -d $S/.git ] || git clone -q --depth 1 -b $B https://github.com/durgamupala/turnwater-dev $S
which fluidsynth > /dev/null || (apt-get update -qq && apt-get install -y -qq fluidsynth fluid-soundfont-gm ffmpeg) >> $R/apt.log 2>&1
python3 -c "import soundfile, librosa, pyloudnorm, transformers, mido, matplotlib" 2>/dev/null || pip install -q soundfile librosa pyloudnorm transformers huggingface_hub scipy mido matplotlib >> $R/pip.log 2>&1
exec 9> /workspace/.sndworker.lock; flock -n 9 || { echo "worker already running" >> $R/worker.log; exit 0; }
# refs_pod.py reuses every cue an earlier pod finished (ref_cache.py), so a refs job on a new pod only does what is left
idle=0
while [ $idle -lt 40 ]; do
  ( cd $S && git fetch -q --depth 1 origin $B && git reset -q --hard FETCH_HEAD )
  ran=0
  while IFS= read -r line; do
    n=${line%%:*}; c=${line#*: }
    [ -z "$n" ] || [ "${n:0:1}" = "#" ] && continue
    grep -qx "$n" $R/.done && continue
    grep -qx "$n" $S/tools/pipes/sound/pod_jobs_done.txt 2>/dev/null && continue  # finished on an earlier pod
    # disk guard (12 Dec p54 full: refs5 died in the FSD50K download): free our own caches when the disk is > 85% full
    if [ "$(df --output=pcent /workspace | tail -1 | tr -dc 0-9)" -gt 85 ]; then rm -rf /workspace/fsd50k/clips /workspace/commons_cache; echo "== disk clean $(df --output=pcent /workspace | tail -1)" >> $R/worker.log; fi
    echo "$n" >> $R/.done; echo "== $n $(date -u +%T)" >> $R/worker.log
    ( cd $S && bash -c "$c" ) < /dev/null > $R/job-$n.log 2>&1; rc=$?; echo "== $n rc=$rc $(date -u +%T)" >> $R/worker.log; ran=1
  done < $S/tools/pipes/sound/pod_jobs.txt
  [ $ran = 1 ] && idle=0 || idle=$((idle+1)); sleep 60
done
echo "worker idle, exit $(date -u +%T)" >> $R/worker.log
