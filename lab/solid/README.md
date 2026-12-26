# Nothing goes through anything
`bash lab/solid/build.sh && NODE_PATH=$(npm root -g) node lab/solid/gate.cjs OUT/ [URL] [scenes]` ends with 1 while anything is worse than allowed.
- URL is any page of the game that has `window.__foot`: the dev server or a built folder. The check is put into the page from outside, the game itself does not change.
- `solid.ts` measures one moment: `__solid.look()` gives the faults now, `new __solid.Watch({every, near}).tick(when)` keeps the worst of a run.
- `scenes.cjs` holds what is played. `gate.cjs` plays it, takes a picture with a red ring at each new worst fault (PICS=0 without) and writes report.txt.
- `known.json` (if there is one): "what | who | part | into": centimetres still tolerated. Only for faults somebody is mending; it must get shorter.
- Allowed: 6 mm fingers against the gun they hold, 2 cm in his own clothes or a solid thing, 3 cm into the cobbles or another man, 1.2 cm between a hand and the gun it seems to hold.
- Soldiers only move when a picture is drawn: step with `F.step(dt, true)` and an empty `cine.render`.
- `gun in thing` for a dead man means his rifle lies in the ground or in a wall. `right through` means the middle line itself crosses it.

## One new thing (person, furniture, building)
The rule of the whole game: every solid thing has a hard edge, what touches it stops there. Check each new thing before you hand it over:
`bash lab/solid/build.sh; NODE_PATH=$(npm root -g) THING='name in the scene' node lab/solid/gate.cjs OUT/ URL thing` (about 100 seconds). THING may also be a place, `THING=18,-2` = metres along and across the street, for a house wall or a person. It prints which thing it took (the one nearest to the hero) and from how many sides he came.
- `hangs`: it stands in the air. `thing in thing`: it crosses another thing. `body in thing`: the hero, or somebody near, goes into it. `right through`: the middle of an arm or leg is inside.
- `hand in cloth`: more than half of a hand is covered. `hand size`: a hand is more than 4 % larger or smaller than the same person's body says.
- New moving people: name them in `look()` (solid.ts, where Bram and the neighbour are), otherwise nobody looks at them.
- The game gets its hard edges from `solids` (game/src/foot/solids.ts). Feet stand on `solids.floor(x, z, y)`, which is the drawn stones; `town.top` is 2 to 3 cm lower.

## Scenes
`men1..3` every movement of each soldier (ONLY=clip names, ONLY=clip for one line per movement), `fight<seed>` a street fight, `doors1..3` in and out at home, bakery, bakehouse, `rooms1..3` eight ways out of the middle of each room, `house1..3` everything he can use at home, `shop` Bram's shop with the loaf, `fronts1..2` along the houses, `walls18` a piece of street from that metre on, `thing`. Two scenes run at a time.
