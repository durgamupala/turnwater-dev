# Nothing goes through anything
`bash lab/solid/build.sh && NODE_PATH=$(npm root -g) node lab/solid/gate.cjs OUT/ [URL] [scenes]` ends with 1 while anything is worse than allowed.
- URL is any page of the game that has `window.__foot`: the dev server or a built folder. The check is put into the page from outside, the game itself does not change.
- `solid.ts` measures one moment: `__solid.look()` gives the faults now, `new __solid.Watch({every, near}).tick(when)` keeps the worst of a run.
- `scenes.cjs` holds what is played. `gate.cjs` plays it, takes a picture with a red ring at each new worst fault (PICS=0 without) and writes report.txt.
- `known.json` (if there is one): "what | who | part | into": centimetres still tolerated. Only for faults somebody is mending; it must get shorter.
- Allowed: 6 mm fingers against the gun they hold, 2 cm in his own clothes or a solid thing, 3 cm into the cobbles or another man, 1.2 cm between a hand and the gun it seems to hold.
- Soldiers only move when a picture is drawn: step with `F.step(dt, true)` and an empty `cine.render`.
- `gun in thing` for a dead man means his rifle lies in the ground or in a wall. `right through` means the middle line itself crosses it.
