cd /home/user/maia; PY=/tmp/bpyv/bin/python
(time timeout 170 $PY mhead_fit.py sc/maia_head_px.npz lmk/s3_head.npy /tmp/fit_h.npz) > /tmp/fh.txt 2>&1 & (time timeout 170 $PY mhead_fit.py sc/maia_close_px.npz lmk/s3_close.npy /tmp/fit_c.npz) >/tmp/fc.txt 2>&1 & wait; tail -n +10 /tmp/fh.txt|cut -c1-330; echo; tail -n +10 /tmp/fc.txt|cut -c1-330
