# Mission 28, The big drive

Two thousand cattle have to get through the war zone, or two towns go hungry. You ride, scout, shoot and keep them together. Nobody and no animal dies on screen: who is hit runs off, cattle that are lost turn up in somebody else's meadow.

| part | where (z) | what one does | different each time |
|---|---|---|---|
| p_28_pens | -60..75 | up the steps, along the fence walk, open gates in a good order, let the Judge (a bull) out on the General's men; three stalls | order and place of the squads |
| p_28_ride | 75..330 | keep behind them, chase off five gangs (cutters, noisemakers, a false bell), send Jonna, Ferro or Tekla | kinds, sides |
| p_28_scout | 420..560 | creep up the knoll, ZOOM at three ways, steal the gun sights, choose | patrols |
| p_28_way | 330..700 | gorge (stones, echo), under the guns (shells, sent back), bog (rope, pull) | your choice |
| p_28_river | 660..800 | find Duchess by her bell, rope her, lead her across, push back those who drift | where she stands |
| p_28_night | 860 | the cattle stare at strangers: look where they look; crackers, a lorry; SING | order of six visits |
| p_28_ring | 1035 | surrounded. GIVE 400, SLIP OUT through the fog, or WAKE THEM and ride in front | where the gap is |
| p_28_mill | 1100..1390 | bend the front until they run in a circle, before the town gate | |
| p_28_share | 1355 | share them out between home, Dala and the hungry soldiers; four endings | your choice |

Rules: plan (the vale in numbers), herd (two thousand bodies), state (Drive: horse, drovers, gates, rope), then one file a part. Pictures: look_vale, look_herd, look_stand, index.

Herd: 2000 bodies, 30 steps a second, about 3 to 5 ms on a desktop. Ground, river, bog are looked up in tables (herd.ts, `table`). `press` pushes round a point, `aside` opens a lane before a horse, `flow` is where they want to go, `shock` frightens, `nerve` is how fast fear goes round.

Tools (lab/first/m28): `bash build.sh play OUT; WAY=gorge|guns|bog RING=run|deal|slip ONE=1 SAY=1 POS=1 node OUT good|bad|none SEED [part]`, `thumb28.cjs portrait|wide a|b [name]` (real touches), `moo.py DIR` (the three voices). In the browser: `m28.D`, `m28.D.way`, `m28.D.herd`.
