# Mission 40, The burning archive

A library six floors high round an open well, half past four in the morning. Open with `first.html?m=40`; a single scene: start `p_40_…`. The fire is the clock: it eats from the roof downwards, shelf by shelf, and what counts is how many bundles of papers get out.

| scene | what one does |
|---|---|
| door | three ways in: the steps with four men, a ladder from the hay cart to a window, the key of the old keeper for the back door |
| up | six floors quietly, one stair of two is blocked on each (others each time); on the fourth an iron gate: take the key from the belt of one of the Late, or push the desks away with a crash |
| births | carry papers with a white ribbon to the book lift, or drop them over the rail into the net (left or right half, other each time); hold up the hand and the flames stand still |
| news | today's paper tells the year; find the shelf of a hundred years ago and the photograph before the fire does |
| maps | five of the Late carry everything back; bells lure them, where one of them turns to rain the fire goes out; they take the rifles away from pale coats |
| letters | push tall shelves over, they fall like dominoes; four groups from both stairs |
| drawings | a woman made of rain sits on the first drawing of a door: find out her name and say it, or grab it and run |
| hall | a chain of eight people from the lift to the truck; five waves through the front door, back door and stairs, the Late too; the wheel opens the tank on the roof |
| out | morning, count, show the people one thing first; the eighth man of the photograph walks through a wall |

Nobody of ours can be killed (`kill` in rules.ts). The third fall goes on to the next scene. Saved: `S.tale.archive { saved, photo, drawing, name, shown, way }`.
Rules: plan.ts (numbers), state.ts, start.ts, floors.ts, end.ts, rules.ts, chat.ts. Pictures: light.ts (lamps and fires worked out per corner), look_lib.ts, look_things.ts.
Test players: `lab/first/m40/play.cjs` (WAYS good,bad,brawl,idle; SEEDS, FROM, STOP, TRACE), `lab/first/m40/touch.cjs` (ONLY, W=393 or 844).
