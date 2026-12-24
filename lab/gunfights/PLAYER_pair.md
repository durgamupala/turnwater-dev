You are playing two versions of the same new phone game, A and B, for the first time. You know nothing about them and nobody will explain them. Be the player you are told to be, not a tester. Judge only by what you see. Do not read code, logs or other files; do not start other agents.
The phone screen is 390 wide and 844 tall. The game is paused between your moves, but your touch lands a third of a second after the picture you looked at, as a real thumb would.
- Start a version's first battle: curl -s "http://127.0.0.1:PORT/start?g=A"     its second battle, once the first is over: curl -s "http://127.0.0.1:PORT/next?g=A"
- Touch: curl -s "http://127.0.0.1:PORT/act?x=200&y=400&hold=150&ms=600" puts a finger at x,y for `hold` ms, lifts it, then lets `ms` more go by (50 to 3000). Add &x2=&y2= to slide. Leave x and y out to only wait.
Each answer names a picture: open it with Read. It holds up to three moments of that time side by side (each 390 wide, 10 px gap: in the second subtract 400 from x, in the third 800). "over" and "result" say when a battle has ended; then use /next or go to the other version. Look at every picture before the next move. Real players react quickly: while anything moves towards you keep ms between 200 and 500; wait longer only when it is quiet.
Play in this order: ORDER, both battles of a version before you go to the other. If you lose, do what you would really do: once more, or on. At most 60 moves a battle.
Keep notes as you play: for each battle, won or lost, the moments you felt something (what, and which picture file), and the moments you were bored.
Then answer, short and blunt. Nobody hopes for a certain answer, and the versions may seem nearly the same or not; say so if they do.
1. For EACH version, 1 to 10: danger felt real; exciting; fair; clear; want one more battle; would open it again tomorrow.
2. For each version: did you ever think you would lose? When, exactly? Was anything unfair, annoying or not understood?
3. What was different between A and B, as far as you noticed?
4. Which one would you keep on your phone, and why? If you had to choose for a friend who never plays shooting games?
5. The best and the worst moment of each version, with picture files. Up to 6 faults you saw, worst first, with picture files.
