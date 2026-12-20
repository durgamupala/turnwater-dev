#!/bin/bash
# Start script for a pipeline pod. Reads jobs from tools/pipes/pod/queue.txt on the public turnwater-dev branch
# (re-checked every minute, so new jobs can be added while the machine is up and the models stay loaded), runs
# each new line once, and pushes results + logs to the private agole branch OUT_BRANCH under pipes/$POD/ every
# 5 minutes. Env: GH1/GH2 (tokens to try), SRC_BRANCH, OUT_BRANCH, POD, KILL (seconds, hard stop).
[ -n "$ONLY_ALL_B64" ] && ONLY_ALL=$(echo "$ONLY_ALL_B64" | base64 -d)
[ -n "$ONLY_B64" ] && ONLY=$(echo "$ONLY_B64" | base64 -d)   # 20 Dec: ONLY='a|b' also arrived mangled (p102 ran branch queues)   # 16 Dec: regex chars (| [ *) passed raw in pod env; p69-p72 never started
export DEBIAN_FRONTEND=noninteractive TZ=Etc/UTC; W=/workspace; mkdir -p $W/results; cd $W
exec > $W/boot.log 2>&1
TOK=""
for t in "$GH1" "$GH2"; do
  [ -n "$t" ] || continue
  h=$(printf 'x-access-token:%s' "$t" | base64 -w0)
  if GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $h" git ls-remote https://github.com/durgamupala/agole HEAD > /dev/null 2>&1; then TOK=$h; RAWT=$t; break; fi
done
echo "token ok: $([ -n "$TOK" ] && echo yes || echo no)"
# 16 Dec: a first sign of life within seconds of boot (p69-p73 looked dead: image pull + clones take 10-20 min before
# 'report started'); one small file via the contents API, no clone needed. Not pushed again by report() (pipes/$POD is rebuilt)
[ -n "$RAWT" ] && curl -s -o /dev/null -w "marker %{http_code}\n" -X PUT -H "Authorization: token $RAWT" -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" \
  https://api.github.com/repos/durgamupala/agole/contents/pipes/$POD/boot_marker.txt \
  -d "{\"message\":\"pipeline pod $POD: booting\",\"branch\":\"$OUT_BRANCH\",\"content\":\"$(printf 'booting %s\n' "$(date -u)" | base64 -w0)\"}"
echo "$(date -u +%T) clones start"
GG() { GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $TOK" git "$@"; }
git config --global user.name Claude; git config --global user.email noreply@anthropic.com
# 16 Dec: the out clone is blobless, so EVERY git call that checks files out there (outslim's sparse-checkout set,
# report's reset --hard) fetches blobs from the PRIVATE agole repo. Those ran as plain git = no auth = git asked for a
# username on the pod's tty and waited forever (p72-p76 sat at 'booting' with ~5% CPU; a CPU dry run here has proxy
# auth, so it never showed). The out clone keeps the header in its own .git/config (all out-dir git calls are plain git); git never prompts.
export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never
GG clone -q --depth 1 --filter=blob:none --sparse -b $OUT_BRANCH https://github.com/durgamupala/agole $W/out; echo "out clone $?"   # 15 Dec: blobless sparse (outslim sets paths); full depth-1 tree took 20+ min, pods looked hung (p69)
# header kept in the out clone's OWN config (not exported: job scripts that add their own -c extraHeader sent two
# Authorization headers and GitHub answered 400, works5q/5r 16 Dec)
[ -n "$TOK" ] && git -C $W/out config http.https://github.com/.extraHeader "Authorization: Basic $TOK"
git -C $W/out config gc.auto 0   # sparse: status/refs/own dir only (src is cloned below; rerun after)
# shrink the out clone: every report fetches the shared branch tip, and old tips pile up as packs (12 Dec p54: 91 GB, disk full)
outgc() { bash $W/src/tools/pipes/pod/outslim.sh $POD $W/out > /dev/null 2>&1; }
git clone -q --depth 1 -b $SRC_BRANCH https://github.com/durgamupala/turnwater-dev $W/src; echo "$(date -u +%T) src clone $?"
bash $W/src/tools/pipes/pod/outslim.sh $POD $W/out 2>&1 | tail -3; echo "$(date -u +%T) outslim done"
# 19 Dec: a pod launched under a reused name (p89 x3) overwrote its old pipes/$POD/status.txt with an empty done list, so
# every fresh pod re-ran the old one's jobs. Carry the old done list forward first (per-pod setup/comfy excluded).
[ -s $W/.jobs-done ] || { tail -n +5 $W/out/pipes/$POD/status.txt 2>/dev/null | awk 'NF==1 && $1!="setup" && $1!="comfy"' > $W/.jobs-done.old; cat $W/.jobs-done.old >> $W/.jobs-done; echo "carried $(wc -l < $W/.jobs-done.old) done jobs from an earlier $POD"; }
report() {
  # each pod owns pipes/$POD only: start from the branch tip every time, copy our files, commit, push (no rebases)
  for i in 1 2 3 4 5; do
    ( cd $W/out && git fetch -q --depth 1 origin $OUT_BRANCH && git reset -q --hard FETCH_HEAD ) > /dev/null 2>&1
    D=$W/out/pipes/$POD; rm -rf $D; mkdir -p $D
    { date -u; echo "$1"; nvidia-smi --query-gpu=name,utilization.gpu,memory.used --format=csv,noheader; df -h $W | tail -1
      cat $W/.jobs-done $W/.norefs 2>/dev/null; } > $D/status.txt
    for f in $W/boot.log $W/comfy.log $W/job-*.log; do [ -f "$f" ] && tail -c 20000 "$f" | grep -iv -e token -e authoriz > "$D/$(basename "$f" | tr '@' '_')"; done
    rsync -a --exclude 'raw_*.glb' --exclude '*.blend' --exclude 'concept_*.png' --exclude 'view_*.png' --exclude '*.npy' --max-size=40m $W/results/ $D/results/ 2>/dev/null
    for p in $W/results/*/props/*/concept_*.png; do [ -f "$p" ] && { q=${p#$W/results/}; mkdir -p $D/results/$(dirname $q); python3 -c "import sys;from PIL import Image;Image.open(sys.argv[1]).convert('RGB').resize((512,512)).save(sys.argv[2],quality=85)" "$p" "$D/results/${q%.png}.jpg" 2>/dev/null; }; done
    ( cd $W/out && git add -A pipes/$POD && git commit -qm "pipeline pod $POD: $1" ) > /dev/null 2>&1
    ( cd $W/out && git push -q origin HEAD:$OUT_BRANCH ) > /dev/null 2>&1 && return 0
    sleep $((RANDOM % 20 + 5))
  done
}
which rsync > /dev/null || apt-get install -y -qq rsync > /dev/null 2>&1 || (apt-get update -qq && apt-get install -y -qq rsync > /dev/null 2>&1)
report started
( while sleep 300; do if [ -s $W/.current ]; then report "start $(cat $W/.current)"; else report running; fi; done ) &   # 12 Dec: 'running' overwrote the 'start NAME' claim after 5 min and two pods ran bld21 at once
# 13 Dec: p58-p60 outlived KILL (report hung on a slow push): cap the last report at 5 min, then remove
( sleep ${KILL:-10800}; ( report timeout ) & rp=$!; for i in $(seq 60); do kill -0 $rp 2>/dev/null || break; sleep 5; done; kill $rp 2>/dev/null; runpodctl remove pod $RUNPOD_POD_ID || runpodctl stop pod $RUNPOD_POD_ID ) &
touch $W/.jobs-done; idle=0
while true; do
  ( cd $W/src && git fetch -q --depth 1 origin $SRC_BRANCH && git reset -q --hard FETCH_HEAD )
  # other threads' queues: each branch listed in pod/branches.txt keeps its own lines in tools/pipes/pod/queue.d/<slug>.txt
  # on its OWN branch; its jobs run with SRC=/workspace/br/<slug> (a fresh checkout of that branch tip) as cwd
  cp $W/src/tools/pipes/pod/queue.txt $W/queue.all
  # job filter (20 Dec, pod/jobfilter.sh + test_jobfilter.sh): ONLY and ONLY_ALL are one rule now, a regex of job names
  # matched in EVERY queue (main + branch), setup always kept. A launch that asked for a filter (FILTERED=1) but whose
  # filter arrived empty stops here instead of running every thread's queue (p102/effects pods, 20 Dec).
  . $W/src/tools/pipes/pod/jobfilter.sh; pod_filter_norm
  if ! pod_filter_ok; then echo "FILTER EMPTY on a filtered launch: stopping"; report filter_empty; runpodctl remove pod $RUNPOD_POD_ID; sleep 600; fi
  echo "$(date -u +%H:%M) filter: ${ONLY_ALL:-<none: all queues>}"
  for b in $(grep -v '^#' $W/src/tools/pipes/pod/branches.txt 2>/dev/null); do
    sl=${b##*/}; d=$W/br/$sl; mkdir -p $W/br
    if [ -d $d/.git ]; then ( cd $d && git fetch -q --depth 1 origin $b && git reset -q --hard FETCH_HEAD ); else git clone -q --depth 1 -b $b https://github.com/durgamupala/turnwater-dev $d || rm -rf $d; fi   # missing branch: skip it this pass
    [ -f $d/tools/pipes/pod/queue.d/$sl.txt ] && sed "s#^\([^:#][^:]*\): #$sl.\1: cd $d \&\& export SRC=$d \&\& #" $d/tools/pipes/pod/queue.d/$sl.txt >> $W/queue.all
  done
  # ONLY_ALL (15 Dec ref audit: one cheap pod for every thread's photo-fetch jobs): a regex of job names matched in EVERY
  # queue (main and branch queues, 'slug.' prefix ignored); all other lines are skipped
  pod_filter $W/queue.all > $W/queue.only; mv $W/queue.only $W/queue.all
  # static lint of every checkout (warn only, logged with the results): swallowed code, unclosed heredocs, '| cut || FAIL'
  for d in $W/src $W/br/*; do [ -f $d/tools/pipes/qa/lint_pipes.py ] && (cd $d && python3 tools/pipes/qa/lint_pipes.py > $W/job-lint-$(basename $d).log 2>&1) || true; done   # pushed with the job logs
  # fair share (11 Dec: main-queue lines kept jumping ahead of every branch queue): drop done lines, then interleave
  # the main queue and each branch queue round-robin, so every thread's next job is near the front
  # the loop runs ONE job then re-reads, so the queue that starts the list must rotate (22:10: with main always first,
  # main-queue lines still ran before every branch): start from the queue after the one that ran last ($W/.rr-last)
  # two or more pods at once (12 Dec): untagged lines would run on every pod. Skip what any OTHER pod has done or is
  # running now (their pipes/<pod>/status.txt: line 2 'start NAME' while running, then the done list)
  ( cd $W/out && git fetch -q --depth 1 origin $OUT_BRANCH && git reset -q --hard FETCH_HEAD ) > /dev/null 2>&1
  python3 - $W/queue.all $W/.jobs-done $POD $W/.rr-last $W/out/pipes <<'PY' || true
import sys, os, collections, glob, time
qa, dn, pod, rl, outp = sys.argv[1:6]; done = set(open(dn).read().split()); src = collections.OrderedDict(); mine = set(done); busy = set()
for st in glob.glob(os.path.join(outp, '*', 'status.txt')):
  if os.path.basename(os.path.dirname(st)) == pod: continue
  L_ = open(st).read().split('\n')
  try: fresh = time.time() - time.mktime(time.strptime(L_[0].strip(), '%a %b %d %H:%M:%S UTC %Y')) + time.timezone < 900
  except Exception: fresh = False
  if fresh and len(L_) > 1 and L_[1].startswith('start '): done.add(L_[1][6:].strip())   # a dead pod's last 'start' is no claim
  if fresh and len(L_) > 1 and L_[1].startswith('start project-thread-'): busy.add(L_[1][6:].split('.', 1)[0])
  bl_ = os.path.join(os.path.dirname(st), 'boot.log')   # pods booted before 12 Dec 08:10 report 'running' over their claim: their boot.log's last open job is it
  if fresh and len(L_) > 1 and L_[1].strip() == 'running' and os.path.exists(bl_):
    import re as _re
    js_ = _re.findall(r'^== job (\S+) (?:(rc=\d+) )?\d\d:\d\d:\d\d', open(bl_).read(), _re.M)
    if js_ and not js_[-1][1]: done.add(js_[-1][0])
  done |= {x.strip() for x in L_[4:] if x.strip() and ' ' not in x.strip()}
import time as _t
NR = {}   # job -> latest NO_REFS attempt (any pod): wait NOREFS_RETRY_S before trying again
for st in glob.glob(os.path.join(outp, '*', 'status.txt')) + [os.path.join(os.path.dirname(dn), '.norefs')]:
  try:
    for x in open(st).read().split('\n'):
      f_ = x.split()
      if len(f_) == 3 and f_[0] == 'norefs': NR[f_[1]] = max(NR.get(f_[1], 0), float(f_[2]))
  except OSError: pass
for k_, t_ in NR.items():
  if _t.time() - t_ < float(os.environ.get('NOREFS_RETRY_S', '7200')): done.add(k_)
ONE_AT_A_TIME = set(os.environ.get('ONE_AT_A_TIME', 'u3aduz').split(','))
last = open(rl).read().strip() if os.path.exists(rl) else ''
for l in open(qa).read().split('\n'):
  n = l.split(':', 1)[0]
  # per-pod jobs (setup, lines tagged for this pod) run on every pod: 12 Dec p42 skipped setup because p41 had done it
  if n in ('setup', 'comfy') or '@' in n: skip = n in mine   # comfy too (12 Dec p48/p49: skipped as another pod's, no ComfyUI -> every image-to-3D job failed)
  else: skip = n in done
  if not l.strip() or l.startswith('#') or ': ' not in l or skip or ('@' in n and n.rsplit('@', 1)[1] != pod): continue
  k = n.split('.', 1)[0] if n.startswith('project-thread-') else 'jump' if n.startswith('jump.') else 'main'   # 13 Dec: 'jump.' = its own lane, never a thread's turn
  if k in busy and k.split('-')[-1] in ONE_AT_A_TIME: continue   # long CPU batches (buildings) on one pod at a time
  src.setdefault(k, []).append(l)
ks = list(src)   # all queues ever seen keep their order (main first, then branches.txt order)
order = open(rl + '.order').read().split() if os.path.exists(rl + '.order') else []
if not order and ks:   # 13 Dec: every fresh pod began at main/5p68ll, so the last branches waited ~4 h on all pods at once; start each pod at its own offset
  import zlib; o_ = zlib.crc32(pod.encode()) % len(ks); ks = ks[o_:] + ks[:o_]
for k in ks:
  if k not in order: order.append(k)
open(rl + '.order', 'w').write('\n'.join(order))
if last in order: i = order.index(last) + 1; order = order[i:] + order[:i]
src = collections.OrderedDict((k, src[k]) for k in order if k in src)
if 'jump' in src: src.move_to_end('jump', last=False)   # 13 Dec: the jump lane goes first while it has lines (as one key of ~13 it ran once per ~4 h)
out = []
while any(src.values()):
  for k in list(src):
    if src[k]: out.append(src[k].pop(0))
if 'setup' not in mine: out = [l for l in out if l.split(':', 1)[0] == 'setup']
elif 'comfy' not in mine: out = [l for l in out if l.split(':', 1)[0] == 'comfy'] + [l for l in out if l.split(':', 1)[0] != 'comfy']   # ComfyUI next, before any job   # nothing runs before this pod's own setup (12 Dec p42: jobs ran without Blender, some rc=0)
open(qa, 'w').write('\n'.join(out) + '\n')
PY
  ran=0
  while IFS= read -r line; do
    name=${line%%:*}; cmd=${line#*: }
    [ -z "$name" ] || [ "${name:0:1}" = "#" ] && continue
    case "$name" in *@*) [ "${name##*@}" = "$POD" ] || continue;; esac
    grep -qx "$name" $W/.jobs-done && continue
    # disk guard (12 Dec p54 at 97%): drop intermediates (raw glbs, .blend, .npy, old effect frames) before a job when > 85% full
    if [ "$(df --output=pcent $W | tail -1 | tr -dc 0-9)" -gt ${DISK_CLEAN_AT:-85} ]; then rm -rf /root/.cache/pip; find $W/results $W/br -xdev \( -name 'raw_*.glb' -o -name '*.blend' -o -name '*.blend1' -o -name '*.npy' -o -name '*.w.glb' \) -mmin +20 -delete 2>/dev/null; find $W/results -xdev -path '*/frames/*' -name '*.png' -mmin +60 -delete 2>/dev/null; outgc; echo "== disk clean $(df --output=pcent $W | tail -1) $(date -u +%T)"; fi
    echo "$name" > $W/.current; echo "== job $name $(date -u +%T)"; report "start $name"
    ( cd $W && timeout -k 60 ${JOB_TIMEOUT:-3600} bash -c "$cmd" ) < /dev/null > $W/job-$name.log 2>&1; rc=$?   # 12 Dec: CPU-only building batches held both GPUs 1-2 h; rc=124 = cut at the cap
    [ $rc = 124 ] && echo "JOB_TIMEOUT after ${JOB_TIMEOUT:-3600} s: split the job or run it on CPU (Duet)" >> $W/job-$name.log
    # NO_REFS never counts as a run (12 Dec: ~$30 of pods gave verdicts with no reference photos): the job stays queued and
    # is retried after NOREFS_RETRY_S (any pod), at most NOREFS_TRIES times, then marked done with the miss on record
    if grep -q -E 'REFS_MISSING|NO_REFS' $W/job-$name.log && [ "$(grep -c "^norefs $name " $W/.norefs 2>/dev/null)" -lt ${NOREFS_TRIES:-2} ]; then
      : > $W/.current; echo "norefs $name $(date +%s)" >> $W/.norefs; echo "== job $name rc=$rc NOREFS (not counted, retried later) $(date -u +%T)"; report "norefs $name"
    else
      : > $W/.current; echo "$name" >> $W/.jobs-done; echo "== job $name rc=$rc $(date -u +%T)"; report "done $name rc=$rc"
    fi
    case "$name" in setup|comfy) ;; project-thread-*) echo "${name%%.*}" > $W/.rr-last;; jump.*) ;; *) echo main > $W/.rr-last;; esac   # a jump job keeps the branch rotation where it was
    ran=1; idle=0
    break   # re-read every queue after each job: lines added meanwhile (any branch) run next, not after the whole old pass (11 Dec: p38 sat 40+ min on one branch's batch while new lines waited)
  done < $W/queue.all
  [ $ran = 0 ] && idle=$((idle+1))
  if grep -qx stop $W/src/tools/pipes/pod/queue.txt || [ $idle -gt ${IDLE:-15} ]; then report stopping; runpodctl remove pod $RUNPOD_POD_ID; sleep 600; fi
  [ $ran = 1 ] || sleep 60
done
