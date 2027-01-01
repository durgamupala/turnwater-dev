# Mission 20, "The salt road"
Sixty carts have to get through a snowed-in gorge before the thaw. By day, in deep winter. Open with `first.html?m=20`.

1. **Under the ice** (`p_20_fall`): a frozen waterfall hangs over the road, men with iron bars help it along. You say when each cart drives; stop falling ice and send it back up.
2. **The wall** (`p_20_wall`): choose which four carts form the wall. Salt swallows bullets, wool burns, stoves hold, pots rattle, pickles burst and make ice, powder is for somebody brave. Snow on the fire.
3. **Not a sound** (`p_20_hush`): a whole winter of snow hangs over the road. Catch what falls off the carts, take the hen, hold Sami's nose, butter the wheel. At the end: shout, or let the snow be.
4. **Somebody is fishing** (`p_20_hooks`): three cranes lift carts away. Shoot the hooks, pull a cart down, then climb the steps cut into the rock. Nobody ever rides on a hook or stands under one. **The steps** (`p_20_steps`): sacks come down, snow slides off the edge (hold the iron), a gate is frozen shut (shake it). **The shelf** (`p_20_shelf`): clear it, let the cranes down by hand. **The wash tub** (`p_20_sled`): down the slope between firs.
5. **Which one isn't ours?** (`p_20_count`): sixty-one where sixty should be. Number, wheels, horse, driver. In the wrong cart are soldiers, or people who want to get away, or two of the pale coats; then the salt is stolen.
6. **Over the roofs** (`p_20_roofs`): nine roped sledges, they untie them behind you, arches of ice, sacks, up to the reins.
7. **The ring** (`p_20_ring`): ten carts in a circle, attacked from the front, behind and above; fill gaps from the carts in the middle, or roll the powder out.
8. **The thaw** (`p_20_thaw`): the river comes. Push stuck carts free, stop slabs of ice and build a dam with them. **Out on the plain** (`p_20_end`): Zora counts.

Different every time: order of the loads, what is in the wrong cart, what goes wrong in the quiet valley, who comes from where, how many carts are left.

Nobody goes on the ice. Somebody who falls three times in a part is carried on; somebody who does nothing gets through as well.

Code: `state.ts` (Trek: carts, people, rolling), `rules.ts` (order), `place.ts` (one list for solid and drawn), `west.ts`, `high.ts`, `east.ts` (pieces), `look_*.ts` pictures.
Tools in `lab/first/m20`: `play.cjs` (test players, `WAYS= SEEDS= FROM= STOP= TRACE=1`), `touch.cjs` (real touches, run it alone), `branch.py` (the fir branch), `horse_far.mjs`, `pack.mjs`, `files.txt`.
