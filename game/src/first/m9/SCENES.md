# Mission 9, "Every noon"
Every day at noon a giant gun on a hill fires one shell into your town. Today it is half past eleven. Open with `first.html?m=9`.

1. **Ruins** (`p_9_ruins`): a marksman, Saltanat, somewhere in the windows. Long rifle, Zora on the rock, wires and a bell, patrols; storm the tall house. She goes free, or loses her rifle.
2. **Grass** (`p_9_grass`): run with two hundred people; lie down when the line of bullets comes; cut the wire, or find the cow's gap, or send a shell into the wire.
3. **Trench** (`p_9_trench`): close fighting round corners. **Telephone** (`p_9_phone`): three clues tell what name to say; the lie sends their men east.
4. **Three squads** (`p_9_squads`): one smokes, one shoots, one goes. **Hold the trench** (`p_9_down`). **A door in the hill** (`p_9_door`).
5. **Under the hill** (`p_9_belly`): no shooting between the shells. Wheel, lift, or ladder. Whoever takes the lift rides up the shaft (`p_9_shaft`).
6. **Noon** (`p_9_noon`): crew, wheel, lift, before the clock is up; if it fires, stop the giant shell with both hands.
7. **The column** (`p_9_column`): six shells of the great gun against fourteen lorries, or the bridge.
8. **Keep it** (`p_9_keep`, six waves) or **blow it up** (`p_9_blow`, get everybody off first). **Home** (`p_9_home`).

Different every time: her window, patrols, wires, the clues, who comes from where, the lift or the ladder, the ending.

Code: `state.ts` (Hill), `rules.ts` (limits, falling three times carries you on), `place.ts` (one list for solid and drawn), one file for each piece, `look_*.ts` pictures.
Tools in `lab/first/m9`: `play.cjs` (test players), `touch.cjs` (real touches, run it alone), `ask.cjs`, `heavy.cjs`, `wants.cjs`, `files.txt`.
