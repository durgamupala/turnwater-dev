# Kitchen as a photograph from every angle (27 Dec 2026): tried, NOT good enough, nothing in the game

Question: does the photo-like picture laid on the shapes (5 and 5.5 from one angle) hold while walking? **No.** The rule was: go on only at 5 or more.

| blind round, one fresh reviewer each | new kitchen | kitchen in the game | real photo |
|---|---|---|---|
| 1, five in-between places | 3, 3, 2.5, 2, 2 | 3, 2.5, 2.5 | 10 |
| 2, after mending what round 1 named; four in-between places, two photo places | 3, 3.5, 3.5, 2.5 / 3, 3 | 3, 3, 3.5 | 10 |

So worked-out light (sun, bounce, shade) plus nine photo-like pictures laid on 186 things changes nothing for a strict eye. The reviewers name the same things in old and new:
things on the table look placed on top (weak contact shade, hard rims), flowers as rods with discs, stiff even cloth, the window view like a backdrop, the flame like a sticker, surfaces without use.
These are shapes and grounding, not colour, light or surface pictures. Also the one-angle score of 5 was probably luck or the picture seen only from its own place: here the photo places got 3.

## How it works, if ever needed again
- `uv.py`, `pack.py`: every standing thing gets a second set of places in one 4096 x 2048 picture. `laid.ts` + change in `indoor.ts`: `laid_for_z0k7n3.patch`.
- `bake.py morning|evening`, `flip.py`, `lightpack.py`: light in Cycles, about 6 to 10 minutes; `chain.sh` runs all.
- `walk.py new v1 v2 ...`: shot from the game, picture edit (p-image-edit, 768 x 1376 or it refuses), laid on with a depth check; the next place is shot with the earlier ones laid.
- Evening = same `look` picture, other `light` picture. Seen working (light too bright, not tuned).
- Memory BY CALCULATION, not measured: look 5.6 MB at 4 bits a dot with mipmaps, light 8.4 MB, places 2.3 MB: about 16 MB. Download about 8 MB. No extra triangles.
- Solid and soft: nothing changed, only surfaces.

## Traps
- A light bake turns black where a hidden copy of the house lies on the same place: leave out `shade`, `home`, and the outer chimney.
- Some things have their faces turned inside out: `flip.py` finds them by baking both ways.
- An empty normal picture is (-1,-1,-1), not zero: test the length.
- Name an object in the prompt and the picture maker adds one; write "add no plates" and it takes the plates away.
- Each picture drifts yellow and dark: take the middle colour out, keep only wear and grain.
