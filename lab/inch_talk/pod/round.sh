# one round: everything that is not spoken yet, listened to, packed and sent. Runs from a fresh copy of the branch each time
export V=/tmp/vox; L=$H/lab/inch_talk; P=$V/cb/bin/python; Y=$V/my/bin/python; O=/workspace/out; cd $L; mkdir -p $V/ref $O/talk $O/logs $O/raw; cp voices/*.wav $V/ref/
CB="ar es fr pt zh"; MY="hi bn mr te ta gu"; export LD_LIBRARY_PATH=$(ls -d $V/cb/lib/python3.11/site-packages/nvidia/*/lib | tr '\n' ':')$LD_LIBRARY_PATH
send(){ cp /workspace/*.log $O/logs/ 2>/dev/null; cd $O; git add -A; git commit -qm "voices $(date -u +%T)"; GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $TOK" git push -qf origin HEAD:refs/heads/claude/project-thread-x2eoss; cd $L; }
cb(){ for i in 0 1 2 3; do $P pod/say_cb_gpu.py $1 $i 4 > /workspace/cb$i.log 2>&1 & done; wait; }
my(){ (unset LD_LIBRARY_PATH; $Y pod/say_maya_gpu.py $1 > /workspace/my.log 2>&1); }
mk(){ $P later/jobs.py "$@" >> /workspace/count.log 2>&1; }
pick(){ for l in $CB $MY; do (EAR=large-v3-turbo EAR_DEV=cuda TAG=$l N=2 $P pick_later.py $l > /workspace/pick_$l.log 2>&1) & while [ $(jobs -pr | wc -l) -gt 3 ]; do sleep 1; done; done; wait; }
# the people who have no voice yet, then all the English with the faster program
NEW="rosa doctor victor oldwoman woman3 man3 nurse guard3 nurse2"
if [ ! -f $V/ref/nurse2.wav ]; then [ -d $V/qw ] || (unset LD_LIBRARY_PATH; uv venv -q -p 3.11 $V/qw; uv pip install -q -p $V/qw/bin/python torch==2.6.0 torchaudio==2.6.0 qwen-tts==0.1.1; /tmp/hf/bin/python -c "
from huggingface_hub import snapshot_download as d
d('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', local_dir='/tmp/vox/qwen'); d('ResembleAI/chatterbox-turbo', local_dir='/tmp/vox/turbo')")
 mkdir -p $V/des $O/voices; (unset LD_LIBRARY_PATH; DEV=cuda BF=1 SEEDS=1 $V/qw/bin/python design.py $NEW > /workspace/design.log 2>&1); for v in $NEW; do cp $V/des/${v}_1.wav $V/ref/$v.wav; cp $V/ref/$v.wav $O/voices/; done; send; fi
tu(){ for i in 0 1 2; do DEV=cuda P=1 N=2 ME=$i OF=3 $P say_turbo.py $1 > /workspace/tu$i.log 2>&1 & done; wait; }
en(){ (EAR=large-v3-turbo EAR_DEV=cuda TAG=en N=4 $P pick_later.py en > /workspace/pick_en.log 2>&1); }
if [ -d $V/turbo ]; then mk later /tmp/jt.json en; tu /tmp/jt.json; en; mk again /tmp/jt.json en; tu /tmp/jt.json; en; mk again /tmp/jt.json en; tu /tmp/jt.json; en; cp $H/game/public/inch/talk/later/en.* $O/talk/; send; fi
mk main /tmp/jm.json $MY; my /tmp/jm.json; send; mk later /tmp/jm.json $MY; my /tmp/jm.json; send
mk main /tmp/jc.json $CB en; cb /tmp/jc.json; mk later /tmp/jc.json $CB; cb /tmp/jc.json
main(){ for l in $CB $MY en; do for k in S2.maia.1 S5.maia.1 R.nora; do for f in $V/raw/$l/$k*_[567].wav; do [ -f $f ] && [ ! -f $O/raw/$l/$(basename $f .wav).flac ] && mkdir -p $O/raw/$l && ffmpeg -v error -y -i $f $O/raw/$l/$(basename $f .wav).flac; done; done; done; }
main; send; pick; wait; cp $H/game/public/inch/talk/later/* $O/talk/; send
mk again /tmp/ja.json $MY; my /tmp/ja.json; mk again /tmp/jc.json $CB; cb /tmp/jc.json; pick; wait; cp $H/game/public/inch/talk/later/* $O/talk/; date > $O/round_done.txt; send
