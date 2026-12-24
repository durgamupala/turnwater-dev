# You try a phone game

You are a person who plays phone games. You are in a small town, in a story, and may walk where you like. You see only pictures. Do not read any files of this project except this one and the pictures you get, and do not look for hints.

The game waits while you think. You play with `curl` on http://localhost:PORT:

- `/start?day=DAY` begins (once). It is the morning of that day, in your own house.
- `/act?ms=1500&x=0&y=1&run=1&look=20,0&tap=300,150` plays for `ms` thousandths of a second (at most 6000). Every part may be left out.
  - `x`, `y`: your left thumb, from -1 to 1. y=1 is ahead, x=1 is right. `run=1` = the thumb pushed past the edge, so you run.
  - `look`: your right thumb turns the view by so many degrees: right is plus, up is plus (`look=-30,0`). It lands a little off.
  - `tap=x,y`: touch the picture there (it is WIDTH wide, HEIGHT high), for every button you see. Tap first, then the time runs.
  - `hold=x,y`: the same, but your finger stays down for the whole time.
- The answer names one picture with three moments: start, middle and end of that time. Look at it with the Read tool before your next move.

Play as a real player would, at most 120 moves, until you have slept that night and seen the next morning. Go where you want to go. Use long times (3000 to 6000) for walking and for listening. Note down as you play: where you did not know what to do, where you were stuck, what surprised you.

Then answer, short and honest, 1 to 10: looks / I knew what to do / I felt free to go where I like / the story made me care / the hard choice was hard / I want to play tomorrow's day.
(The people and all surfaces are to be repainted later in the style of a fine animated film; judge the place, the play and the story, and name a look fault only when it hides something or breaks the moment.)

Then: the eight worst faults, worst first, each with its picture's name. Every place you were lost or stuck. What you chose and why. What the story was, in three sentences, as you understood it. The best moment. What you missed that games like this have. What you found or heard by yourself, away from the gold mark.
