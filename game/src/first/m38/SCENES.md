# Mission 38, "The prison ship"
An old hulk in the reeds, two hundred prisoners from both towns. In by rowing boat, open the cells, steal the whole ship. Open with `first.html?m=38`.

1. **The reeds** (`p_38_reeds`): four in the morning, you push a boat through the reeds. Patrol boats with lamps, sleeping ducks that fly up. Three ways in: the anchor chain, hanging under the bread boat to the door in her side, the ladder at the stern.
2. **The keys** (`p_38_hull`): on the warden's desk, under the sergeant in his hammock, or with the cook. Quietly, or with the bell.
3. **The cells** (`p_38_cells`): nine gates; the two towns want to be let out in turn. Guards come from both ends, with a lantern you can put out. Number four last: Madina, and tea, if you have the time.
4. **The gun deck** (`p_38_rise`): three rows of overturned tables. All at once, or everybody behind tables and forward from row to row.
5. **The deck** (`p_38_deck`): the warden turns the handle of his gun on the quarterdeck. Mast, longboat and shed are your cover. Cell four for him, or the river.
6. **Out of the mud** (`p_38_sally`): two hundred people run from side to side and rock her free, while boats want to board.
7. **Without a light** (`p_38_fog`): every lantern out, four patrol boats in the fog. Oars up when one is near, steer where no light is, hush whoever has to sneeze, send the empty boat off with a lantern in it.
8. **Down the river** (`p_38_row`): you steer, a hundred row, a hundred lean her past cranes, trees and sandbanks.
9. **The chain** (`p_38_chain`): pull with the drum, everybody aft, onto the chain, everybody forward. Give the towers back what they fire.
10. **A hole in her side** (`p_38_leak`): the chain has torn her open. Straw sacks into five holes, a row of hands that bails, men from the towers on the stairs. Madina's carpet, if it has to be.
11. **Ilyas** (`p_38_guns`) and **Zarina** (`p_38_nets`), in either order: three guns on a raft; six ropes that hold her, and boats.
12. **Old Tamas** (`p_38_planks`): his ship lies alongside. Walk beside Madina with open hands (only if you drank tea with her), or over the plank.
13. **Morning** (`p_38_end`): she lies across the river and is a bridge. Whose is she?

Different each time: where the keys are, her way through the cells, patrols, the boats in the fog, the river's course, which boards break, who comes first, whether Madina is on your side. Saved: `S.tale.madina { friend, ship }`.

Code: `plan.ts` the ship as numbers (one list for solid and drawn), `flow.ts` ways over four decks, `folk.ts` the two hundred (look of mission 32), `ship.ts` what all parts share (she leans: the river, the sky and the banks are turned, never the ship), `light.ts` lantern light worked out once per corner, `look_*.ts` pictures: ship, what moves, boats, reeds and river, the hold full of water.

Tests: `node lab/first/m38/play.cjs SKILL SEED [PART]` (ONE=1 one part, SAY=1 the lines, TRACE=1 second by second).
