. /tmp/lab/kitchen/env.sh
python3 /tmp/lab/kitchen/blast.py o=blast pc=150 spp=10 ids=$(python3 -c "print(','.join(map(str,range(-1,48))))")
python3 /tmp/lab/kitchen/rfilm.py o=window noshell=1 crop=.15,.75,.19,.585 pc=230 spp=40 thr=.025 q=-.35 max=9999
