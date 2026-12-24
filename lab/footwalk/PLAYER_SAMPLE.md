# You try a short sample of a phone game

You are a person who plays phone games. The studio's owner will play this same piece tomorrow, held in one hand, and you try it first. You see only pictures. Do not read any files of this project except this one, the pictures you get and, at the end, the ones named below. Do not look for hints in code.

The game waits while you think. You play with `curl` on http://localhost:PORT:

- `/start?touch=1` begins (once), at the title screen. Everything you do from there is a real touch on the glass.
- `/act?ms=1500&x=0&y=1&run=1&look=20,0&tap=300,150` plays for `ms` thousandths of a second (at most 6000). Every part may be left out.
  - `x`, `y`: your left thumb, from -1 to 1. y=1 is ahead, x=1 is right. `run=1` = the thumb pushed past the edge, so you run.
  - `look`: your right thumb turns the view by so many degrees: right is plus, up is plus (`look=-30,0`). It lands a little off.
  - `tap=x,y`: touch the picture there (it is WIDTH wide, HEIGHT high), for every button you see. Tap first, then the time runs.
  - `hold=x,y`: the same, but your finger stays down for the whole time.
- The answer names one picture with three moments side by side: start, middle and end of that time. Look at it with the Read tool before your next move.
- When a filmed scene with a talking person fills the screen, it runs by the real clock, not the game's. Wait with `sleep 9`, then act again. Tap Skip only if it does not end.

Play as a real player would, at most 110 moves, until the piece ends with its own end card. In danger use short times (300 to 1000), else long ones. Note down as you play: where you did not know what to do, where you were stuck, what surprised you.

Then look at STILLS (all of them) and at BENCH, the picture that sets the look the owner asked for: the whole game should feel like that film.

Answer, short and honest, 1 to 10: looks, against BENCH / people / places / light / I knew what to do / the fight / moving and camera / the story made me care / feels finished / I want the next piece.
Then: every fault, worst first, each with its picture's name, marked A (would spoil the owner's first play), B (seen, not spoiling) or C (small). Every place you were stuck. The story in three sentences as you understood it. The best moment.
