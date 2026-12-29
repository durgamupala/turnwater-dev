# The living town of S2 (part F)
Twenty stand-in neighbours. Each group is rehearsed once with the full moving body (`rehearse.cjs roles/NAME.js`), recorded at 20 pictures a second into `game/public/inch/town/acts`, and played in the game by light figures of one mesh each (`game/src/inch/town`).
- `check.cjs NAME`: ground, slide, own clothes, things, grip, walls, one person in another. `LOUD=1` lists every moment, `GRIP=1` every hand near a thing.
- `figure.cjs` makes the light bodies, `cams.cjs` photographs from anywhere, `talks.cjs` plays every talk.
- `roles/carry.js` was recorded with the movement code of f06a61f5. With later movement code it has to be tuned again (feet and hands differ by centimetres).
- A real person takes a stand-in's place by a new body file in `cast.ts` and a new rehearsal of the role.
