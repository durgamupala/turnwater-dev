# test light and pack of the train and the bridge: tb.sh NAME factor atlas light spp
cd /tmp/w5; . ./env.sh; H=/home/user/turnwater-dev/tools/pipes/explore; n=$1; set -e
$BPY $H/$n.py b/$n.blend 2>&1 | grep -E "TRIS|Error" || true
$BPY $H/lighten.py b/$n.blend ph_$n $2 $3 > ph_$n.log 2>&1
TH=2 $BPY $H/light.py ph_$n/low.blend lt_$n all $4 $5 > lt_$n.log 2>&1
bash $H/pack.sh lt_$n ph_$n $n /tmp/w5/pk_$n /tmp/w5/out_$n > p_$n.txt 2>&1; echo PACKED_$n $(date +%T) >> all.txt
