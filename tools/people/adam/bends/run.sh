# run.sh : all bend work for him, about 50 s
set -eo pipefail; cd /home/user/adam/bends; P=/tmp/bpyv/bin/python
(cd ..; $P sport.py >/dev/null); $P scanform.py | grep after; $P suit.py | tail -2; $P sym.py; $P xf.py; OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 $P shapes.py > /tmp/adam/sh.log 2>&1; tail -1 /tmp/adam/sh.log
