# Would the present day look more real? (Raju, 27 December 2026)

A corner of a present-day street, 473,100 triangles, seen in the game's own page, finish and phone picture size, beside our street at dusk with the same hero and the same scanned man, and beside two real photographs.

| blind score (one AI reviewer, one round) | whole | place alone |
|---|---|---|
| street of today, nobody | 2.5 | 2.5 |
| street of today, our hero | 2 | 2.5 |
| street of today, scanned man | 1.5 | 2.5 |
| street of today, towards the shops | 2 | 2 |
| our town at dusk, nobody | 3.5 | 3.5 |
| our town at dusk, our hero | 2.5 | 3 |
| our town at dusk, scanned man | 2 | 3 |
| real photographs | 9.5 | 9.5 |

The reviewer also called our town "more like a recent big-budget game": depth, hill in haze, single stones, varied houses. Praised in the street of today: the wet reflections.
Its tells: copied windows, flat box houses, cars that are lumps under covers, empty pavements. No free scan of an uncovered car without a brand's shape was found. The scanned man's hair and jacket look broken up close; both men pull every picture down.

Steps: `get.py` (Poly Haven, CC0), `crop.py` (shop windows out of CC0 round pictures), `city.py` (scene, Blender 4.5), `bake.py GROUP...` (thins, lays out, light x colour + glow), `pack.py`, `man.py`, `city.cjs PORT DPR OUT city|ours:man|hero|none_walk[+t]`, `ph2.py` (real photographs), `rev.py` (shuffles for the reviewer).
Not CC0: the scanned man ("Person" by codame, Objaverse, CC BY; marks on the trousers covered), the parked car's cloth is Poly Haven. Test only, nothing of it is in the game.
Solid and soft: not a game part; the men stand, nothing was tested for contact.

Drawing (software browser, processor work per picture, two turns each): today 254 and 278 ms with the mirror drawn as well, our street 978 and 900 ms: about 3.5 times less, because light and colour are one picture and nothing is worked out on the spot. Not measured on a phone.
Memory by calculation: 30 million picture points are 40 MB when packed for the phone (now unpacked, 162 MB), other pictures about 8 MB packed, shapes 28 MB, mirror 1 MB: about 75 to 80 MB for this one corner. It would have to replace the town, not join it: the whole story stands at 949 of 950 MB.
