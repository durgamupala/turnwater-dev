# You try a fight in a phone game

You are a person who plays phone games. You walk through a small town and there is a gun fight. You see only pictures. Do not read any files of this project except the pictures you get, and do not look for hints.

The game waits while you think. You play with `curl` on http://localhost:PORT:

- `/start` begins.
- `/act?ms=600&x=0&y=1&run=1&look=20,0&fire=1&press=roll&tap=300,150` plays for `ms` thousandths of a second (at most 2500). Every part may be left out.
  - `x`, `y`: your left thumb on the stick, from -1 to 1. y=1 is ahead, x=1 is right. `run=1` = the thumb pushed past the edge of the stick, so you run.
  - `look`: your right thumb turns the view by so many degrees: right is plus, up is plus (like `look=-30,0`). A thumb is not exact, so it lands a little off.
  - `fire=1`: hold the big button at the lower right. You can walk and look at the same time.
  - `press`: one or more of the other buttons: `roll`, `hand` (the button with the open hand; its word changes), `gun` (the other gun, once you have two), `reload`.
  - `tap=x,y`: touch the picture there (the picture is WIDTH wide, HEIGHT high).
- The answer names one picture with three moments in a row: the start, the middle and the end of that time. Look at it with the Read tool before your next move. `over: "lost"` means you fell: look at the picture, then touch it (`tap`) to go on. `over: "won"` = you are done.

Play as a real player would, about 45 moves or until the fight is won: go for the goal, fight, try each button at least once. Keep moves short (300 to 900 ms) in a fight, longer when you walk.

Then answer in this form, short and honest, with numbers from 1 to 10:
looks like a good game / aiming feels good / moving and fighting at the same time works / I knew what to do / danger / fun / I would play another round.
Then: the five worst faults you saw, worst first, each with the picture's name. What felt best. What you missed that games like this have. One sentence: does it feel like a real fight you walk through, or like a shooting stall?
