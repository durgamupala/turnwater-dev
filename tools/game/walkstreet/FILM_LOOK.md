# The animated-film look: recipe (24 Dec, version 1)
Target: project files turnwater/speaking_scenes/tove_full.jpg. It looks real, but calmer, softer and mistier than a photo. State: a fresh reviewer (still pictures) puts the street at about 5 of 10 against that picture, the old look at 2.5 to 3.5, 90% sure the new one is closer. Not measured on a phone.

1. TILED PHOTOS: `film.py` (colour + height in, colour + height + normal out; tiles stay seamless).
   `python3 film.py colour.jpg height.png <metres a tile> <kind> out_colour.jpg out_height.png [out_normal.png <depth in metres>]`; kinds: brick stone slab paint cobble plaster tiles wood metal earth. It evens out big stains (keeps 15 to 40%), takes 30 to 60% of the colour away, KEEPS most fine grain (grit .6 to .7), darkens joints, rounds the height. Roughness: use the height, 0.74 dry, 0.24 where wet.
   LEARNED: smoothing the grain away looked like plastic and pastel next to Tove's wool; the first reviewer preferred the old photos by day. Calm the stains, not the grain.
2. EDGES, radius: worn stone 3 to 5 cm, sills and kerbs 1.5 to 2.5 cm, bricks and boards 0.5 to 1 cm, iron 0.3 to 0.5 cm. Break long straight edges by 1 cm. A box with sharp edges is what still looks like a game most.
3. CLOSE UP (under 6 m): a second, finer photo of worn stone over everything (colour 55%, 3.5 mm relief); under 9 m the joints of cobbles, bricks and blocks are really deep (4 steps along the look). See baked.ts, `mic` and `way`.
4. SHADE HAS SHAPE: baked light knows no relief. Multiply it by 1 + 1.5 x (relief facing the sky minus wall facing the sky). Biggest step for the least work.
5. DAMP AND GREEN: paving wet in patches (slow noise), dark moss in joints, the lowest 0.75 m of a wall darker and greener. Small stones: 20 to 25 cm, not 35.
6. LAMPS LIGHT THE PLACE: `lamps.py` works out what every lit window and street lamp throws on walls and floor, no rays, 5 seconds a piece, one grey picture of 20 to 120 KB. In the evening add it as (1, .58, .28) x picture^2 x 1.2 x lamps x .5. Two thirds of the windows lit.
7. LIGHT AND COLOUR OF THE PAGE: `filmlook.ts`: FILM (sun, sky, mist, exposure for both hours), HOUR (sky light on walls and grass, lamps, hills), FINISH (last colour step: contrast 1.3, no extra colour, little grain). Cream sky, low warm sun, mist; the evening is grey-brown with amber, never purple.
8. THINGS FROM PHOTOS OR SCANS (crates, barrels, sandbags, car): `calm(root)`: colour x .68, brightness x .86.
9. GRASS AND HILLS: `grass.ts`: tufts of 7 to 20 cm in clumps at the feet of walls and along kerbs, thick in places, none where people walk; three rows of hills, each paler.
10. Small files show pink and green spots: spread colour (not brightness) over 6 dots before packing (`even` in pack.py).

11. GLASS: the room behind the pane is drawn, then old glass over it: each pane tilts a little, mirrors sky above and the roofs across below, dark thin rims.
12. DAYLIGHT like the film too: low golden sun (1, .70, .42) at 5.4, shade at half of what looks right by daylight, sky darker than the lit walls. Pale daylight scored 3 of 10 where the evening scored 6. Faded paint (a third of the colour out), canvas instead of white cloth, no lilac in plaster.
13. MIST: near things stay clear (`AIR.uAirFrom` 5 m), then haze .04 a metre. See FILM.mist, HOUR.mist.
14. HANGING CLOTH: two sheets, one for each side, that fold along the SAME diagonal, or they cut through each other and the baked light shows dark squares.
15. EVERY EDGE WORN costs light picture space: the worn slope borrows the light of its neighbour and takes no room of its own.
16. SLOW PHONES: `baked.fine.value = 0` leaves out the finest grain and the deep joints.

17. A FLOOR THAT NEVER REPEATS: draw the stones in rows, each row coming round by itself, and let the game slide every row along by its own amount (`setts` in layers.py, `floor(uvp.y * 20.)` in baked.ts). Read every picture there with textureGrad and the unshifted derivatives, or dotted lines run along the rows. Over it, from the place in the street: earth in joints and gutters, polished wheel tracks, puddles (only nearer than 20 m) that mirror houses, not a white sky.

OPEN: hills hardly show behind the church; plaster patches look painted on; crates and sandbags too yellow beside the walls. COST: about 1.5 times the old look in a software renderer; measure on a phone.
