# Clothes that settle by cloth physics (28 Dec)
1. `g1.py` (Blender's Python) makes each garment as an even net, a few millimetres larger than the body. `PLAIN=1` makes straight wool trousers.
2. `g2.py` lets the nets fall on the body, standing and in all 88 bends, and writes `pants.npz`, `top.npz` (`plain_pants.npz`). About 10 minutes on 4 cores.
3. `tex.py` draws the knit as threads (colour and relief).
4. `gym.inc.py`, run inside the bind script, makes the parts: folds finer than cloth holds are evened, cuffs stay round, the waistband goes with the top, ribbing ends in one even line, seams ride on the cloth.
5. `gym.sh` gives the gym body, `plain.sh` her ordinary clothes.

Faults met: waistband through the top (it now takes its movement from the top), torn cuffs and a corner of cloth at the hip (movement evened there), painted look (needs seams, ribbing, folds).
Face: `../face/facemoves.py` (scanned expressions), `lids.py` (eyelid skin), teeth and lids in the bind script.
The scanned body and expressions are Meta's MHR (Apache 2.0): name it in the credits.

Second round: shapes of the left and right leg (arm) share the middle of the garment, or with both apart the cloth is moved twice and turns inside out (hole between the legs). Normals of a settled bend come from the posed cloth, never from the rest shape, or armpits go dark. The upper front teeth stand 12.5 mm behind the lip and 3 mm below its edge; the wall of the mouth before them is taken away.

Third round: a bend's shape holds what the body does and what the cloth adds. Even and limit only the cloth's own part (`net()`); evening the whole shape made a bat's wing from elbow to waist under raised arms. Close to armpit and sleeve the cloth's part is kept small. The sag of a sleeve in the standing pose stays on the same side when the arm turns and makes a square elbow, so most of it is taken in.

Fourth round: the shaft of a boot stays on the shin, the end of the trouser leg is cut wide enough for the boot and moves with it (weights and ankle shapes of the nearest boot points), and what the knee shapes do to the cloth fades out between 44 and 16 cm above the ground; faded over a short stretch the cloth slides together into a ledge. The gusset is two halves whose threads run on into the legs. Tops lose a third of their colour, because the street's sun and grade add some.

Fifth round: the net joins the legs a little below the crotch, and one row of threads there took the whole stretch of spread legs: it stood out as a strap. The weights are now shared over a hand's breadth (`Ws` in `net()`), the small pocket in the net is drawn out, and the weave there is laid out from the pose with the legs apart (`spread()`), where its true length shows. No second, turned-over copy of the cloth: trousers are already drawn from both sides and the two flicker.
Head: hair in front is combed by `flow()` in `headparts.py` (back from the brow, away from the parting), the scalp in the parting is shaded, pale flecks in the corners of the mouth are taken out, and no faces join the two rows of teeth.

Sixth round, the mouth: the teeth picture is filled round each tooth and warm white; the edge of the upper lip goes with the lip above it and rolls up as the mouth opens (else a beak in profile); the jaw bone goes on under the chin as one stiff thing and the throat gives way evenly down into the collar (else one sharp fold with a bright line). Look at every mouth shape in profile too, not only from the front.
