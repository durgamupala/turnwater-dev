. /tmp/lab/kitchen/env.sh
Q=$(python3 -c "print(','.join(['%.4f'%(1-(k/38)**2.1) for k in range(39)]+['%.4f'%(-.35*(1-(1-u/8)**2)) for u in range(1,9)]))")
I=$(python3 -c "print(','.join('%.4f'%(1+.03*(k/7)) for k in range(8)))")
python3 /tmp/lab/kitchen/rfilm.py o=idle pc=100 spp=48 thr=.02 q=1 max=9999
python3 /tmp/lab/kitchen/rfilm.py o=close noshell=1 crop=.38,.84,.58,1 pc=250 spp=48 thr=.02 q=-.35 max=9999
python3 /tmp/lab/kitchen/rfilm.py o=whole noshell=1 pc=100 spp=56 thr=.02 q=-.35 max=9999
[ -e /tmp/lab/out/c_models/r/night_000.exr ] || python3 /tmp/lab/kitchen/night.py o=night pc=100 spp=64 thr=.02
python3 /tmp/lab/kitchen/rfilm.py o=idle pc=100 spp=48 thr=.02 q=$I max=99999
python3 /tmp/lab/kitchen/rfilm.py o=rew pc=80 spp=20 thr=.04 blur=1 q=$Q max=99999
