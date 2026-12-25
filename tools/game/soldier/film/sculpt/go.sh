cd /home/user/sol; m=$1; w=$2; g=$3
v/bin/python k4/graft.py s2$m.blend sculpts/sol_${g}_pixal3d.glb $w s4$m.blend 2>&1 | grep -i "error\|line\|pieces\|lids\|neck\|cuff"
v/bin/python k4/see.py s4$m.blend /tmp/x$m.blend $4 >/dev/null 2>&1; SPP=10 RES=700,600 v/bin/python k3/shot.py /tmp/x$m.blend /tmp/s4$m "20,1.5,1.5,1.4,50;75,3.6,.8,.95,50;180,3.6,1,.95,50" >/dev/null 2>&1
