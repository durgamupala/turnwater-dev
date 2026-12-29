# The living town of S2 (part F)
Twenty stand-in neighbours. Each group is rehearsed once with the full moving body (`rehearse.cjs roles/NAME.js`), recorded at 20 pictures a second into `game/public/inch/town/acts`, and played in the game by light figures of one mesh each (`game/src/inch/town`).
- `check.cjs NAME`: ground, slide, own clothes, things, grip, walls, one person in another. `LOUD=1` lists every moment, `GRIP=1` every hand near a thing.
- `figure.cjs` makes the light bodies, `cams.cjs` photographs from anywhere, `talks.cjs` plays every talk.
- `calm.cjs` takes the trembling out of a recording. Run it after every new rehearsal of a neighbour: `rehearse.cjs`, `check.cjs`, `calm.cjs NAME`. Who holds something hard keeps arms and hands as recorded (KEEP), or the hand slips 1 to 2 mm.
- `sweep.js` and `pump.js` were recorded again with the hand movement of 912e6636: fingers and thumb close by themselves.
- `roles/carry.js` was recorded with the movement code of f06a61f5. With later movement code it has to be tuned again (feet and hands differ by centimetres).
- A real person takes a stand-in's place by a new body file in `cast.ts` and a new rehearsal of the role.

## Halden's five (S5)
- Bodies: game/src/inch/town/soldier.ts makes five boys out of `young` when the scene loads. `node skirt.cjs soldiers` measures trouser legs that come through the coat.
- Piece: roles/soldiers.js, played by town/soldiers.ts. The log line CUE must be the same as CUE there; the scene (scenes/s5.ts) reads that clock through five().
- check.cjs also asks: `gun` (rifle in the coat), `sleeve` (rifle in a lower arm), `lies` (who lies: how far under the stones).
- The page's own touch check looks 16 m far. The five stand 20 m off: in a copy of the checks set both 16s in touch.js to 32, or it says nothing about them.
- For the rehearsal: scale.cjs makes the bodies of their heights; bodies and fits lie in the project files, handed_in/soldiers_s5/sources.

## Three shapes in every body (29 Dec)
`figure.cjs` (with figure.py) writes a fine shape (about 10,000 triangles), a far-off one (2,000 to 3,000, from 7.5 m) and a speck (820, from 12 m and for every shadow), one behind the other in the same file. Each has its own place in the picture; the far ones are painted from what lies outermost on the full figure. Hands are thinned by themselves (HANDS), or they become spikes. `FAR=1` and `FAR=2` in look.cjs show the other two. Which one is drawn is decided by the camera that draws, not by the player's.

## Jonas
town/jonas.ts sews the sixth boy (BOYS.jonas) onto the bones of foot/bram3.glb and gives him to moves/human.ts: a whole Human with his old movements. town/jonas_rifle.ts holds, aims, kicks and lays down his rifle; the holds are those of roles/soldiers.js.
town/hug.ts brings a hand onto the wood by asking its own skin; for Jonas it looks after the whole step (`feel`), because fingers move last. After laying the rifle down his hands stay out at his sides for 3 s.
