cd /home/user/bk; BAKE=final bash pre.sh village > /tmp/vp.log 2>&1; echo done village
for p in village mill quay yard camp; do a=$(sed -n "s/^$p) a=\"\(.*\)\";;/\1/p" pre.sh)
v/bin/python st.py o=${p}_w p=$p ey=7 ez=-23 ly=2.4 $a fov=27 asp=2.35 h=896 spp=48 sky=1 > /tmp/st_${p}_w.log 2>&1; v/bin/python pack.py ${p}_w /home/user/turnwater-dev/game/public/next/plate ${p}_w; echo done ${p}_w; done
