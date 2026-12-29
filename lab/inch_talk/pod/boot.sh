#!/bin/bash
# The voices of the later scenes on a rented graphics card. Env: GH1 GH2 (keys), KILL (seconds: then it switches itself off, whatever happens)
mkdir -p /workspace /tmp/vox; cd /workspace; exec > /workspace/boot.log 2>&1; export DEBIAN_FRONTEND=noninteractive GIT_TERMINAL_PROMPT=0
off(){ runpodctl remove pod $RUNPOD_POD_ID; sleep 20; curl -s "https://api.runpod.io/graphql" -H "Authorization: Bearer $RUNPOD_API_KEY" -H 'Content-Type: application/json' -d "{\"query\":\"mutation{podTerminate(input:{podId:\\\"$RUNPOD_POD_ID\\\"})}\"}"; }
(sleep ${KILL:-7200}; off) &
for t in "$GH1" "$GH2"; do h=$(printf 'x-access-token:%s' "$t" | base64 -w0); GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $h" git ls-remote https://github.com/durgamupala/agole HEAD >/dev/null 2>&1 && export TOK=$h && break; done; echo "key ${#TOK}"
git config --global user.name Claude; git config --global user.email noreply@anthropic.com; git config --global safe.directory '*'
mkdir -p out && cd out && git init -q && git remote add origin https://github.com/durgamupala/agole && cd ..
export H=/home/user/turnwater-dev; mkdir -p /home/user; B=claude/project-thread-x2eoss
git clone -q --depth 1 --filter=blob:none --sparse -b $B https://github.com/durgamupala/turnwater-dev $H; git -C $H sparse-checkout set lab/inch_talk game/public/inch/talk; git clone -q --depth 1 https://github.com/MayaResearch/maya2-native /tmp/vox/mayasrc; echo "$(date -u +%T) cloned"
(apt-get update -q; apt-get install -yq ffmpeg libsndfile1) > /workspace/apt.log 2>&1 &
pip install -q uv
(uv venv -q -p 3.11 /tmp/vox/cb; uv pip install -q -p /tmp/vox/cb/bin/python torch==2.6.0 torchaudio==2.6.0 setuptools==75.8.0; uv pip install -q -p /tmp/vox/cb/bin/python --no-deps -r $H/lab/inch_talk/pod/cb.txt; echo "$(date -u +%T) cb ready") &
(uv venv -q -p 3.11 /tmp/vox/my; uv pip install -q -p /tmp/vox/my/bin/python /tmp/vox/mayasrc; echo "$(date -u +%T) my ready") &
(uv venv -q /tmp/hf; uv pip install -q -p /tmp/hf/bin/python "huggingface_hub[hf_xet]"; /tmp/hf/bin/python -c "
from huggingface_hub import snapshot_download as d
d('ResembleAI/chatterbox', local_dir='/tmp/vox/m', allow_patterns=['*v3.safetensors','t3_mtl23ls_v2.safetensors','s3gen.pt','s3gen.safetensors','s3gen_v3.*','ve.*','*.json','conds.pt'])
d('maya-research/maya2-native', ignore_patterns=['*.mp4','samples/*'])"; echo "$(date -u +%T) models ready") &
sleep 2; wait $(jobs -p | tail -n +2); nvidia-smi | head -15
for r in 1 2 3 4 5 6 7 8; do git -C $H fetch -q --depth 1 origin $B && git -C $H reset -q --hard FETCH_HEAD; [ -f $H/lab/inch_talk/pod/stop ] && break
 a=$(git -C $H rev-parse HEAD); echo "$(date -u +%T) round $r $a"; bash $H/lab/inch_talk/pod/round.sh > /workspace/round.log 2>&1; echo "$(date -u +%T) round $r over"
 n=0; for i in $(seq 40); do [ "$(GIT_CONFIG_COUNT=0 git ls-remote https://github.com/durgamupala/turnwater-dev $B | cut -f1)" != "$a" ] && n=1 && break; sleep 15; done; [ $n = 0 ] && break; done
off
