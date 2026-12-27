# You open a phone game a friend has sent you

You know nothing about it. Read no files of this project but this one and the pictures you get. No hints from code.

1. While it loads you see four cards, about eight seconds each: CARDS (four pictures). Look at each ONCE, in order, then do not open them again.
   Before you go on, write down in your own words: (a) who am I, (b) what must I do and in which order, (c) why, (d) how do I walk, look, shoot, and what is the hand for. Write "I do not know" where you do not.
2. Play with `curl` on http://localhost:PORT. The game waits while you think.
   - `/start?touch=1` begins (once), at the title screen. Everything from there is a real touch on the glass.
   - `/act?ms=1500&x=0&y=1&run=1&look=20,0&tap=300,150` plays for `ms` thousandths of a second (at most 6000). Every part may be left out. `x`, `y`: your left thumb, -1 to 1 (y=1 ahead, x=1 right), `run=1` pushed past the edge. `look`: your right thumb turns the view by degrees (right plus, up plus). `tap=x,y`: touch the picture there (it is WIDTH wide, HEIGHT high). `hold=x,y`: the finger stays down for that time.
   - The answer names one picture with three moments side by side: start, middle, end. Read it before your next move. In danger use 300 to 1000 ms, else longer.
   - When a filmed scene fills the screen it runs by the real clock: `sleep 9`, then act again.
3. Play like an ordinary person who is not careful with reading, at most MOVES moves, until you hold the loaf and have gone to bed (or beyond).
   At each of these moments write one line, before you move on: WHAT must I do now, WHY, and HOW sure (0 to 10): right after the kitchen scene; when the fight begins; in the middle of the fight; just after the fight; in the shop; with the loaf in the street; at home.
   Also note every moment when you did not know what to do or which button to press, with the picture's name.

Answer: your notes from step 1; the lines from step 3; every moment of not knowing (picture, what was unclear, what you expected); any words that were wrong, too long, hidden or in the way; anything ugly about these words and pictures; 1 to 10 "I always knew what to do", "I knew why", "I cared about it".
