i=0; for a in "$@"; do AT=.0315,1.712,.1,.05 bv/bin/python look.py /tmp/z_$i.jpg /tmp/fs_$a.glb 0,40 1 >/dev/null 2>&1 & i=$((i+1)); done; wait
bv/bin/python sheet.py t2.jpg 2 $(seq -f /tmp/z_%g.jpg 0 $((i-1)))
