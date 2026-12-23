. /tmp/lab/kitchen/env.sh
python3 /tmp/lab/kitchen/rfilm.py o=window2 sharp=1 noshell=1 crop=.15,.75,.19,.585 pc=230 spp=32 thr=.03 q=-.35 max=9999
python3 /tmp/lab/kitchen/blast.py o=blast force=1 pc=150 spp=10 ids=$(seq -s, 4 24)
python3 /tmp/lab/kitchen/rfilm.py o=close2 sharp=1 noshell=1 crop=.38,.84,.58,1 pc=360 spp=36 thr=.03 q=-.35 max=9999
