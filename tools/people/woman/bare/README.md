# Bare arms and legs, tank top, denim shorts, trainers (28 Dec, evening)
`bare.sh` builds the body (45 s). It needs `gym/top.npz` and `gym/pants.npz` (../gym) and the scanned body of ../bends. `SKPX=4096` bakes finer skin but needs about 8 GB; 2048 is already finer than a 4K picture of the whole figure.
- `sculpt.inc.py`: collarbones, elbow point, fuller arms (`ARM=0` is the slim arm). `skintex.py`: skin baked per point, joined to head and hands.
- `folds()` in `bare.inc.py`: how cloth hangs and folds is taken from the garments that settled by cloth physics and laid on any tighter or shorter garment: only the cloth's own part, never into the body (inward at most 1/2.5 of the gap, because the shapes of several joints add up), and without the shapes of joints the garment does not reach (trouser folds of the knee tore the shorts).
- Skin that goes on under a hem is drawn in with depth (5 to 18 mm), or it comes through in a deep crouch.
- Ribbons (stitching, laces) keep their own true line; the cloth gives only the height. Snapped to points of the net they wobble.
- `trainer.py`: a shoe built round her real foot; drawn picture for cap, strips, eyelets; laces are bands.
- Film: `lab/woman/round.cjs` (soft lamps as light all round, film tone, about 2 s a picture in 4K on the processor). `game/src/foot/flesh.ts`: light that sinks into skin, two highlights. This light did more for "real" than any other single change.
- Open: closed eyelids have a hard line, neckline at the back with raised arms, dark ticks at the wide open mouth.

## Second round (28 Dec, evening)
Raju's marks on the first 4K film, their causes and the cure:
- **Elbow forward in the crouch**: nothing limited how far the upper arm turns in the shoulder (take.ts, checks/turn.js).
- **A man's build**: seat only 19 to 21 cm deep, square shoulder caps, shorts standing off. `sculpt.inc.py`: SEAT (seat, hips, waist, ordinary bust, shoulder blades) and CAPW (shoulder caps, fall from the neck, back under the arms). Change the waist alone and she looks the same from the front.
- **Hand set on**: wrist 12.6 cm round, now about 15; the palm comes to the colour of the arm slowly (`bare.inc.py`, "palm is a little lighter").
- **White specks behind the ear**: a clean-up that deletes dark faces ("stray lining") also took black hair at the nape: a hole. Limit such clean-ups to the front of the face.
- **Dent in the armpit**: `armpit.py` fills it in the raised pose itself (pose.js and pose.py write the pose, from a body built with PITFIX=0). The grey spot left over was light: the turn of the light there is so great that it can't be packed; the raised arm's light is now the normal state of that hidden skin.
- **Purple mouth**: the dark wall mirrored the room. flesh.ts takes the mirror away there, mouthShade() darkens teeth and tongue towards the back.
- **Chin squashed when the mouth opens**: the face's movement must fade by distance to the neck join, not by height.
- **Ponytail stood up in a bow**: tail.ts, limp when it points up, and the skull is solid.
- **Closed eyes like a set-in shell**: the crease was a dark painted line round a brown patch, and the fold stayed as a sharp ridge in the closed shape. `lidskin.py` gives the lid the colour of the skin beside it; barebind.py smooths the fold in the blink (LIDSM) and lays the upper lid over the lower one; 128 upper lashes an eye. Lashes, teeth and tongue get almost no mirror light, or they turn blue or silver.
- **Shoes like balloons**: the edge came from an old blown-up shoe (23 cm long, 10 cm wide). `trainer.py last()` builds it from her own foot: 4 mm round it, toe a finger longer, heel standing out behind the ankle, 18 mm sole wall, low toe. Check sole.js and handshoe.js after any change.
- **Jagged hair**: draw films with SS=1.5 or 2 (drawn larger, scaled down).

## Ordinary clothes the same way (LONG=1)
`LONG=1 bash bare.sh`: long-sleeved knit top, jeans, the shoes. The sleeve is the skin of her arm, one piece with the top, 2 to 4 mm off it; the garments settled by cloth physics give only the folds.
- Hose arms came from a sleeve with a shape of its own. Here the outer side stays tight, the slack goes to the crook (keepL), and folds for elbows bent under 70 degrees are cut to a third, or they stand as a ledge.
- Folds of a wider sleeve lie as lumps in a raised armpit: taken out there (pit).
- Jeans: 1.5 mm off the thigh, 12 mm at the ankle, plus creases that worn denim keeps (denim_folds). Without these they are leggings.
- gym/ribL and gym/bindL are the rib pictures in another colour.

## Phone version
`LIGHT=1 FAST= node node/build.mjs base.glb fig_b.glb OUT.glb nodes_b.json` after bare.sh: 194,000 to 50,000 triangles, 36 to 17 MB, looks the same at game distance.
- Equal pictures are shared before packing (one shoelace picture was stored for every lace). Repeating cloth needs 512 dots only.
- Picture sides must be multiples of four, or the part comes out black (her teeth did). ktx1.mjs stops on it now.
- The skin just under a neckline and all lid points keep their triangles, or skin shows through the cloth.
- Not measured yet: speed on a real phone. 57 separate parts are still drawn; joining laces and seams is the next saving.

## In the game's own street (28 Dec, night)
- `lab/woman/street.cjs` keeps the street open; run `checks/street_prep.js`, then `checks/clear.js` before any film: her first path went 6 cm into the sandbags, and pictures from most sides hid it.
- **The sun belongs on her face**: sun direction -112 degrees, so she faces -90. The same body with the sun behind her looked like a model; turned round it looked like a film. Turn the person or choose the place before touching the skin.
- **Colours of a grey studio are too light and too loud for the street**: skin times (.60 .66 .70), jeans (.50 .40 .33), knit (.74 .66 .68), white shoes .50, tail .55. Light going into the skin half as deep (`flesh(a, 0.5)`), or the edge of every shadow turns red.
- `skintone.py`: one tone for head, hands and body by place on the body, a fifth less colour, red on cheeks, nose, ears and knuckles, shine on forehead and nose.
- Full HD costs about 11 s a picture for each of two windows on the processor.
- **Eyes like grey glass from 2 m on**: the small blurred copies (mipmaps) of the eye picture mix the brown iris with the white. Eyes are drawn without them (woman.ts). Close-ups never show this: look at the eyes at film distance.
- **Glass band and black cracks under the eyes in a smile**: lower lid drawn up too far; face.ts stops it at 0.44.
- Full HD film of 24 s: 6 to 11 s a picture, about 50 minutes in two windows. Look at first and last picture of every shot before starting: head or feet left the frame three times.

## A face that is alive (29 Dec)
Raju: "almost GTA 6", but the face looks flat, like a shield. Measured causes, and what changed:
- The cheeks rose 3 mm in a smile; in a scanned smile they rise 10 to 12. `cheek_L`, `cheek_R` are shapes of their own (facemoves.py), and `face.ts` moves them with every smile.
- The forehead stood still under moving brows. The brow shapes are now at full scanned strength, and `creases.py` draws where skin folds (red: brows up, green: frown, blue: smile). `creases()` in `game/src/foot/flesh.ts` shows each fold only as far as that shape is there, left and right apart.
- One look was held for four seconds. In `face.ts` a feeling comes in full, sinks to `LOW` and swells again; both brows lift for a moment at a greeting; small brow moves are larger and come more often while talking.
- Sun straight on the face wipes out its shadows. A film shot in street.cjs takes a tenth number, where she faces: -0.8 gives light from the side.
- After adding a shape set `hd['mnames']` again, or the last shapes have no name in the file and silently never move.
Wide mouth (yawn): sideTeeth() in flesh.ts (movement thread) lets the side teeth give way inwards.
- Behind the ears (`earback.py`): where front and side photo met, the skin picture had flat patches with hard edges, seen as a light loop under the lobe. Painted with real grain and a soft line of hair. Locks across the ear are taken away in barebind.py. Look at both ears from the side and from behind on every new person.
- Eyes in daylight: a very dark brown iris shows more sky than brown and looks grey from two metres. `IRIS` in headparts.py (1.3 now; 2.5 is orange).
