# Merged battle test (23 Dec): catch and throw plus our own weapons

- `arms_on_6dad9e24.patch`: Firefight `?arms` mode for turnwater-dev `claude/project-thread-siu9vk` (base 6dad9e24, also applies on 30ab0269). The target picks the weapon: their line gets rifles, a thick stretch gets the machine gun, their gun gets the cannon. A loaded cannon boosts a caught volley. Catches only count on a green ring, and the camera holds still.
- `bots.cjs`: five bot kinds play the real page. Run it with `node bots.cjs http://localhost:5194/ 10 idle,random,sloppy,new,expert` while vite serves game/.
- `harness.cjs`: paused play server for blind AI players (`/start?g=`, `/act?x=&y=&ms=`).
- `sim.cjs`: model of the wider loops (first week, back after a week). Run it with `node sim.cjs '' fixed` to try the proposed fixes.
- Results and the pass marks are in the doc "Turnwater: simulate before we build".
