while pgrep -f "bash /tmp/w.sh" >/dev/null; do sleep 5; done
cd /home/user/bk; for p in street door village mill quay yard camp; do a=$(sed -n "s/^$p) a=\"\(.*\)\";;/\1/p" pre.sh); pp=$p; [ $p = door ] && pp=street
v/bin/python st.py o=${p}_w p=$pp ey=7 ez=-23 ly=2.4 $a fov=27 asp=2.35 h=896 spp=48 sky=1 > /tmp/st_${p}_w.log 2>&1; v/bin/python pack.py ${p}_w /home/user/turnwater-dev/game/public/next/plate ${p}_w; echo done ${p}_w; done
