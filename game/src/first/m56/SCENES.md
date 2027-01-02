# 56, Forty thousand names

Viga, one week after the night that can't sleep. Livia's register lies open in the hall and forty thousand names are in it; outside stand the Late, and a queue of people who are looking for somebody. Who is held by both hands by somebody who knows the name comes back, if nobody tears the two apart. A minute later most of them stand beside him and help. Nobody is hurt but the pale coats, who want the register closed. No shell falls anywhere.

| part | what happens | what he does | what changes each time |
|---|---|---|---|
| p_56_line | the queue, the register, Livia | looks up a card, chooses whom to find first | four to choose from |
| p_56_first | the first one comes back | brings the two together, pushes the others off | who |
| p_56_clocks | Anselm's clock shop | takes alarm clocks: they draw the Late away | the waves |
| p_56_street | Long Street, five people, five cards | finds each by what's on his back, holds the ring, posts helpers | who, where from |
| p_56_yards | the yards behind Lamp Street | over walls, through sheds, finds the one who hides | - |
| p_56_coats | pale coats come for the drawers | shoots, stops the ones who carry drawers off; decides about one who gives up | order of the streets |
| p_56_sluice | the lower town fills | warns four houses, turns the wheel; lets in less or more | guards |
| p_56_boat | a boat by lantern light | rows from balcony to balcony, ten people | who sits in the water |
| p_56_music | a music room under water to the sill | shutters, a piano, people on chairs | - |
| p_56_fire | the registry burns | bucket line, hose, carries cards out | where it spreads |
| p_56_ring | two rings on the square | keeps twelve, then twelve more pairs together; cart across one street | which streets |
| p_56_chain | a lane of people holding scarves | closes gaps with his own hands, turns strays | gaps |
| p_56_none | one without a card | holds him himself, gives him a name | the name |
| p_56_city | morning | walks through the city; the big board | - |

Saved: `Tale.viga56` { coat, cards, back, named, first, water }. Reads `Tale.viga` { water, back } from mission 55 (without it: false, 1).

Length: the test player needs 24 to 32 minutes, a person perhaps 40 (a guess).
Cost: 418 thousand triangles at most, about 170 calls. Own pack 9.4 MB.

Worth using elsewhere: clips HoldA and HoldB (two people hold each other by both hands, `public/first/m56/hold.bin`, made by lab/first/m56/hold.py); pieces of town drawn twice, near and far (`look_town.ts` finishAll, sort); eight lamps and fires that fall on every wall without a point lamp (`lamplight()`); a boat he rows with both oars (`look_live.ts` sail).

Tools in lab/first/m56: build.sh play OUT, play.ts (good|bad|none SEED [part]; ONE, SAY, POS, MEN, IN), order.cjs, thumb56.cjs portrait|wide parts, packed.cjs URL, edge.ts.
