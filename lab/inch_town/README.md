# The living town of S2 (part F)
Twenty stand-in neighbours. Each group is rehearsed once with the full moving body (`rehearse.cjs roles/NAME.js`), recorded at 20 pictures a second into `game/public/inch/town/acts`, and played in the game by light figures of one mesh each (`game/src/inch/town`).
- `check.cjs NAME`: ground, slide, own clothes, things, grip, walls, one person in another. `LOUD=1` lists every moment, `GRIP=1` every hand near a thing.
- `figure.cjs` makes the light bodies, `cams.cjs` photographs from anywhere, `talks.cjs` plays every talk.
- `roles/carry.js` was recorded with the movement code of f06a61f5. With later movement code it has to be tuned again (feet and hands differ by centimetres).
- A real person takes a stand-in's place by a new body file in `cast.ts` and a new rehearsal of the role.

## Halden's five (S5)
- Bodies: game/src/inch/town/soldier.ts makes five boys out of `young` when the scene loads. `node skirt.cjs soldiers` measures trouser legs that come through the coat.
- Piece: roles/soldiers.js, played by town/soldiers.ts. The log line CUE must be the same as CUE there; the scene (scenes/s5.ts) reads that clock through five().
- check.cjs also asks: `gun` (rifle in the coat), `sleeve` (rifle in a lower arm), `lies` (who lies: how far under the stones).
- The page's own touch check looks 16 m far. The five stand 20 m off: in a copy of the checks set both 16s in touch.js to 32, or it says nothing about them.
- For the rehearsal: scale.cjs makes the bodies of their heights; bodies and fits lie in the project files, handed_in/soldiers_s5/sources.
