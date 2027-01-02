# 58, The strike

Kardum, a steel town. Eight thousand workers stand still in front of one gate, a private guard stands on the other side, and nobody has seen the owner for a year. Up in the office there is only a machine that types orders on a strip of paper and answers every letter with a card. The fight is about the gate, the halls and that machine, and his own order on the strip decides how it ends. Nobody is shelled; no house is shot at.

| part | what happens | what he does | what changes each time |
|---|---|---|---|
| p_58_square | dawn on the square, nine hundred in rows | fetches soup, pushes the cart into the gap, can buy at the stall; chooses his place | - |
| p_58_hold | on the barricade | holds it with the strikers | which side the guard comes from |
| p_58_front | in front of it, without a gun | walks up to the guard, so nobody fires first | who steps out |
| p_58_mill | the rolling mill runs by itself | fights between tables with glowing slabs, fetches the rollers out | which way the slabs run, where the guards are |
| p_58_tap | the furnace has to be let out | opens and shuts three levers so that every ladle is full and none runs over | guards |
| p_58_hammer | three hammers as high as houses | fights between two blows, turns off the steam, frees the night shift; they come along or go home | places of the guards |
| p_58_crane | the yard from above | drives the crane; the magnet takes their rifles away | places of the guard |
| p_58_stairs | the iron stairs | goes up under fire | who waits on which landing |
| p_58_office | nobody at the desk | turns the chair, reads the strip, fights behind the desk; gives the machine new cards, takes the strip or pulls out the belt | - |
| p_58_beam | out over the yard | follows the man with the box of cards along the crane beam, decides about him, rides the post cable down | - |
| p_58_noon | twelve strikes, rifles are up | stops it: reads out loud, gives the strip to Lenz, or holds up his hand | what he did in the office |
| p_58_ready | a quarter of an hour | fetches three groups and gives each a place | who stands where |
| p_58_tram | an iron tram with pale coats | stops it with the magnet, the cart and the rails | its guards |
| p_58_rail | evening | rolls the first rail with the shift, chooses a stamp, asks for steel, people or both | what is left of works and people |

Saved: `Tale.strike58` { side, prize, order, caged, steel, folk }.

Length: the test player needs 12 to 19 minutes, a person perhaps 30 (a guess); planned 35.
Cost: 226 thousand triangles at most, 157 calls. Own pack 4.8 MB.

Worth using elsewhere: glowing light on every wall from a list, without point lamps (`hot()`); sheets of sun through big windows (`look_town.ts` shafts); halls with roofs, trusses and lanterns from a few numbers (`look_halls.ts`); nine hundred standing people (`mass.ts`); a crane he drives himself with a magnet that takes rifles (`state.ts`).

Tools in lab/first/m58: build.sh play OUT, play.ts (good|bad|none SEED [part]), order.cjs, thumb58.cjs portrait|wide parts, packed.cjs URL, edge.ts.
