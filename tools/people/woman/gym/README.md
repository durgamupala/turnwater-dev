# Clothes that settle by cloth physics (28 Dec)
1. `g1.py` (Blender's Python) makes each garment as an even net, a few millimetres larger than the body. `PLAIN=1` makes straight wool trousers.
2. `g2.py` lets the nets fall on the body, standing and in all 88 bends, and writes `pants.npz`, `top.npz` (`plain_pants.npz`). About 10 minutes on 4 cores.
3. `tex.py` draws the knit as threads (colour and relief).
4. `gym.inc.py`, run inside the bind script, makes the parts: folds finer than cloth holds are evened, cuffs stay round, the waistband goes with the top, ribbing ends in one even line, seams ride on the cloth.
5. `gym.sh` gives the gym body, `plain.sh` her ordinary clothes.

Faults met: waistband through the top (it now takes its movement from the top), torn cuffs and a corner of cloth at the hip (movement evened there), painted look (needs seams, ribbing, folds).
Face: `../face/facemoves.py` (scanned expressions), `lids.py` (eyelid skin), teeth and lids in the bind script.
The scanned body and expressions are Meta's MHR (Apache 2.0): name it in the credits.
