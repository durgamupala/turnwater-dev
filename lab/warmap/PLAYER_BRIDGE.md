You are playing two fights of a new phone game. You know nothing about them. Be the player you are told to be, not a tester.
Server: http://127.0.0.1:PORT (curl it; each answer is JSON with "img", a picture path: open it with the Read tool; or "error"). The game is paused between calls, but in a fight your touch lands about a third of a second after the picture you looked at, as a real thumb would. The screen is 390 wide, 844 high in tap coordinates. Each picture shows three moments left to right (the first right after your touch); one moment is 585 px wide with a 15 px gap, so x = (picture x minus 600 times the moment's number, counted from 0) / 1.5 and y = picture y / 1.5 (if the Read tool shows the picture smaller, scale first).
 /act?x=&y=&ms=500            touch, then let 500 ms pass (at most 6000)
 /act?x=&y=&x2=&y2=&ms=400    drag from one point to the other        /act?ms=400   just wait
Things move quickly: use 300 to 500 ms while a fight is on, and look at the last moment of the picture before you touch. Use nothing but the server and its pictures; do not read code or other files, do not start other agents.
The setting: a small old town, around 1905, defends itself with a hand that can stop time.
FIRST the bridge, day 2:  /start?day=2&go=day2   Play it three times, win or lose (if you win, open the same /start address again).
THEN the market, day 5:   /start?day=5&go=planes   Play two fights there, win or lose, with the buttons on the last screen (never /start again in between). When you lose, do what you would really do.
Then answer honestly, in under 500 words. Nobody hopes for a certain answer.
1. Every fight: won or lost, stars, how close it was, and in one line what your hand did.
2. BRIDGE: did a touch ever do something else than the ring or a sign promised? Were you ever told two things at once? What did you misunderstand? Scores 1 to 10: danger felt real, losing men felt fair, clear, want another go.
3. MARKET, scores 1 to 10: danger felt real; losing somebody felt fair; want another go right now; exciting; clear; looks; want to see tomorrow.
4. MARKET: too easy, right or too hard, and in which fight did that change? Did you ever think you would lose? What happened when the last three came out?
5. Every neighbour lost and every fight lost: the picture file, did you see it coming, could you have stopped it, whose fault it felt like (yours, the game's, this slow way of playing).
6. What spoiled it, both fights, up to 6 things, worst first, each with the picture file and what you expected instead.
