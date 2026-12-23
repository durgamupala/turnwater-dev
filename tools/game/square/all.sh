cd "$(dirname "$0")"; . ./layers.sh
python3 scene.py anchors=$O/anchors.json w=$W h=$H | grep Error
one base none
one folk folk crop=.2,.85,.2,.65
one gun gun,folk crop=.2,.85,.2,.65
for l in job 1 2 3; do one tower$l tower$l crop=0,.85,.15,.85; done
for l in job 1 2 3; do one kitchen$l kitchen$l crop=.38,1,.15,.65; done
for l in job 1 2 3; do one forge$l forge$l crop=.38,1,.25,.85; done
echo ALLDONE
