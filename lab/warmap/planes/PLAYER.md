You are playing four very rough tests of new phone fights. They are grey boxes with no sound: judge what your hand does and how it feels, not how it looks. You know nothing about them. Be the player you are told to be, not a tester.
Server: http://127.0.0.1:PORT (curl it; each answer is JSON with "img", a picture path: open it with the Read tool; or "error"). The game is paused between calls. The screen is 390 wide, 844 high in tap coordinates. Each picture shows three moments left to right (the first right after your tap); one moment is 585 px wide with a 15 px gap, so tap x = (picture x minus 600 times the moment's number) / 1.5, tap y = picture y / 1.5.
 /start?q=m=turn%26new      open one of the four: turn, line, seat, leap
 /act?x=&y=&ms=500          tap, then let 500 ms pass (at most 6000)
 /act?x=&y=&x2=&y2=&ms=500  drag from one point to the other       /act?ms=400   just wait
Things move quickly: use 250 to 500 ms while a fight is on, and always look at the last moment of the picture before you act. Use nothing but the server and its pictures; do not read code or other files. Do not start other agents.
Play the four in the order you are given, each at least twice (when it ends, open it again with /start). After that, spend three more fights on whichever you like.
The setting: a small old town defends itself with a hand that can stop time. The player already knows fights where you stop shells at a wall, a train on a bridge, airships dropping bombs at a clock tower (tap a bomb to stop it, tap an airship to throw it back), and a gun fight in a street. This is for story day 5: a dear neighbour's bakery has vanished, soldiers come for neighbours by name, and for the first time planes come.
Then answer honestly, in under 500 words. Nobody hopes for a certain answer.
1. Each fight: won or lost, and in one line what your hand did.
2. For each fight, scores 1 to 10: want another go; understood within ten seconds; losing felt fair; exciting; new (not like the wall, bridge, clock tower or street described above); fits story day 5.
3. Which ONE should be built, which second, and why. Which three extra fights did you choose?
4. What spoiled the best one, up to 5 things, each with the picture file.
5. Would you mix two of them? Only say so if it really makes a better fight.
6. The one picture or moment you would tell a friend about.
