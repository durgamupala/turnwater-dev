# 47, The night of the captains

Dala's fortress climbs a rock in steps: quay, lower ward, middle ward, upper ward. He carries the evidence up through three hundred guards, and nobody may be hurt. Nothing here is slow creeping: he is always doing something with his hands (crank, box, pot, rug, sheets, kegs, ice, bowl, seal, rope, bar, hose, lamp, ink, pens).

| part | what happens | what he does | what changes each time |
|---|---|---|---|
| p_47_hoist | the quay under the rock | loads turnips, cranks himself up in the basket, still when the light comes; or climbs the ledges | light, where the wheel jams |
| p_47_crate | the third way up (HIDE IN CRATE at the turnips) | lies among turnips, two kitchen hands carry him through the three hundred; four of six things happen: a hungry hand, a sneeze, somebody sits on the lid, a knock, the word, too heavy | which four, in which order |
| p_47_muster | three hundred in the yard, waiting for the armourer | collects the bolts of their rifles, squad by squad, into a box; tips them into the soup | which squad wants the word, a count, has frozen bolts; the word |
| p_47_drill | three companies want somebody to give orders | LEFT, RIGHT, AWAY, TO ME, HALT until each stands by its flag; each one right gives five seconds at the gate later | which flag is whose, which company mixes up left and right |
| p_47_snow | the drill ends in a snowball battle | throws, ducks behind walls of snow, a big one with the shovel; Sergeant Babur comes last | who rushes from where |
| p_47_soup | the great stair | carries a full pot, ladles out to the hungry | who pushes |
| p_47_chase | the horn blows | runs through bunk room or laundry, pulls, tips and drops things in their way, key, hatch | side, which tricks, where the key is |
| p_47_roofs | snow on the roofs | stops shots, kicks snow slabs, slides over the lane on the washing line, knocks the ice off and climbs | side; fewer shots when he took many bolts |
| p_47_five | the five at table | one test for each: push an arm, carry a full bowl, a ring under cups, stop her bullets, guess his plan | order is his, answers, cups, plan |
| p_47_order | papers under the door: ATTACK AT ONCE, signed by all five | takes a seal, slides down two ropes, shows it, shuts the gate | whose seal |
| p_47_hose | the yard runs for the gate | holds them off with water and ice while the bar goes on; upright tables are their shield | where they come from |
| p_47_lamp | the signal lamp | sends HOLD in long and short, pushes off pale men between the words | who comes when |
| p_47_pens | the writing house | ink at the pale men, holds five arms of the writing machine still, and there is a sixth with his own name; keeps the sheet, smashes it, or writes GO HOME | his choice |
| p_47_trays | three pale clerks flee on tea trays with the orders | rides the last tray down both stairs, bumps them off on the ice | their ways over the yard |
| p_47_word | first light at the gate | asks the five, decides who stands left, in the middle, right | his choice |

Saved: `S.tale.captains` { sure: names, left, middle, right, order: kept | smashed | home, bolts }. Mission 48 uses it.

Files: plan.ts the fortress as numbers; state.ts guards, tricks, doors, what he has in his hands, the three hundred; up, chase, five, out, word the parts; rules.ts joins them; look_place.ts walls, houses, light of lamps and fires (baked); glow.ts; crate.ts, more.ts the later parts; look_more.ts their pictures; look_props.ts things; look_live.ts all that moves, sounds.

Worth using elsewhere: `Keep.trick` (things that get in the way of pursuers without hurting them); `Keep.slide` (down a rope); the hose (arc of water, wet, ice they slip on); `crowd.plain` (beyond so many metres everybody is drawn in the plain shape: three hundred men for 200 thousand triangles less).

Tools (lab/first/m47): `build.sh play OUT`, `play.ts` (good, bad, none; SEED PART; ONE= MAX= SAY= POS=), `close.cjs` (free camera), `thumb47.cjs portrait|wide a|b [name]` (real touches), `order.cjs [parts]`, `tri.cjs` (triangles by name).
