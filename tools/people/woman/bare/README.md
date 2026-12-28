# Bare arms and legs, tank top, denim shorts, trainers (28 Dec, evening)
`bare.sh` builds the body (45 s). It needs `gym/top.npz` and `gym/pants.npz` (../gym) and the scanned body of ../bends. `SKPX=4096` bakes finer skin but needs about 8 GB; 2048 is already finer than a 4K picture of the whole figure.
- `sculpt.inc.py`: collarbones, elbow point, fuller arms (`ARM=0` is the slim arm). `skintex.py`: skin baked per point, joined to head and hands.
- `folds()` in `bare.inc.py`: how cloth hangs and folds is taken from the garments that settled by cloth physics and laid on any tighter or shorter garment: only the cloth's own part, never into the body (inward at most 1/2.5 of the gap, because the shapes of several joints add up), and without the shapes of joints the garment does not reach (trouser folds of the knee tore the shorts).
- Skin that goes on under a hem is drawn in with depth (5 to 18 mm), or it comes through in a deep crouch.
- Ribbons (stitching, laces) keep their own true line; the cloth gives only the height. Snapped to points of the net they wobble.
- `trainer.py`: a shoe built round her real foot; drawn picture for cap, strips, eyelets; laces are bands.
- Film: `lab/woman/round.cjs` (soft lamps as light all round, film tone, about 2 s a picture in 4K on the processor). `game/src/foot/flesh.ts`: light that sinks into skin, two highlights. This light did more for "real" than any other single change.
- Open: closed eyelids have a hard line, neckline at the back with raised arms, dark ticks at the wide open mouth.
