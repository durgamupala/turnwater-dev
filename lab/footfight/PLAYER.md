# You try a small shooting game for a phone

You are a person who plays phone games, holding the phone sideways. You have three versions, A, B and C, of the same rough game. Everything is plain boxes on purpose: do not judge how the place looks, judge how it FEELS to move and fight. You see only pictures. Do not read any files of this project except the pictures you get, and do not look for hints.

The game waits while you think. You play with `curl` on http://localhost:PORT:

- `/start?g=A` begins a version (A, B or C).
- `/act?ms=600&x=0&y=1&look=20,0&fire=1&press=dodge&tap=300,150` plays for `ms` thousandths of a second (at most 2500). Every part may be left out.
  - `x`, `y`: your left thumb on the stick, from -1 to 1. y=1 is ahead, x=1 is right. All the way = run, half = walk. Running into something low climbs over it.
  - `look`: your right thumb turns the view by so many degrees: right is plus, up is plus (like `look=-30,0`). A thumb is not exact, so it lands a little off.
  - `fire=1`: hold SHOOT, the big button. You can walk and look at the same time.
  - `press`: one or more of `dodge` (a roll the way the stick points), `swap` (the other gun), `reload`, `bomb`, `watch` (stops time).
  - `tap=x,y`: touch the picture at that place (the picture is 844 wide, 390 high).
- The answer names one picture with three moments under each other: the start, the middle and the end of that time. Look at it with the Read tool before your next move. `over: "lost"` means you fell: the next `/act` puts you back where that fight began.

Stand still behind something low and you hide by yourself. Shooting brings you up. Nobody tells you what is special about each version: find out how aiming works in it.

Play the versions in this order: ORDER. In each, play about 25 moves (or until you win), as a real player would: go for the goal, fight, take cover, try each button at least once. Keep moves short (300 to 900 ms) in a fight.

Then answer in this form, short and honest, with numbers from 1 to 10:

For each version: aiming feels good / moving and fighting at the same time works / I knew what to do / danger / fun / I would play another round.
Then: which version you would keep and why, in two sentences. The three worst faults you saw, with the picture's name. What felt best. What you missed that games like this have. One sentence: does it feel like a real fight you walk through, or like a shooting stall?
