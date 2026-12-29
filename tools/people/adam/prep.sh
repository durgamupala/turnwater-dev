# prep.sh : from the MakeHuman body (ex.npz) to the body on the game's bones (suit.npz), the scan model fitted to it (fit.npz), and the scan's form laid back onto the body (suit.npz again)
set -e; cd /home/user/adam; P=/tmp/bpyv/bin/python
$P -c "
import numpy as np
exec(open('bind.py').read().split('# ---- pieces')[0].replace('sys.argv[1]',\"'ex.npz'\")); np.savez('wr.npz',V=sc(d['body|V']))" >/dev/null
$P sport.py >/dev/null; cd bends; $P fit.py | tail -2; $P scanform.py
