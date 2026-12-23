cd "$(dirname "$0")"; . ./layers.sh
python3 scene.py anchors=$O/anchors.json w=$W h=$H | grep Error
P=crop=.2,.85,.2,.65
all(){ one base none; one folk folk $P; one gun gun,folk $P; one big big,folk $P
for i in 2 3; do one gun$i gun$i crop=.05,1,.2,.6; done
for i in 1 2 3 4; do one home$i home$i crop=.25,.75,.35,.65; done
one stall stall crop=.3,.7,.4,.75
for l in job 1 1up 2 2up 3; do one tower$l tower$l crop=0,.85,.15,.95; one kitchen$l kitchen$l crop=.38,1,.15,.65; one forge$l forge$l crop=.25,1,.25,.88; done; }
all; echo ALLDONE
