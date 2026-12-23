# Train strike: the third throw becomes a choice (23 Dec)

Tested as a rough version (film frames + drawn rings, rough.js here; s3.html = three targets, s1.html = today's one target) on 4 fresh AI players, order balanced.

Result: 4 of 4 kept the three-target version. Another go: 6, 6, 6, 6 with the choice vs 2, 3, 3, 4 with the gate only. Ending excitement: gate alone 6-7; with the choice 5-6 on average, because the airship and line endings in the rough are only glows (gate scored 7 in both).

## The design

When the nose is stopped, "THROW IT BACK / Pick what it hits" and three rings, each with a two-word label and a one-line reward:

| Target | Ring | Result on screen | Reward | Stars |
| --- | --- | --- | --- | --- |
| GATE | big, on the gate | today's gate collapse, our line charges in | win now | 1 |
| THEIR AIRSHIP (the moored one, top left) | small, drifts with the ship | nose hits it, it breaks in two and falls onto their towers, which go down | no shells from the sky in tomorrow's dawn | 3 |
| THEIR LINE (red flags, right) | medium, on the flags | nose lands and rolls through their line, men scatter, white flags go up | prisoners build one site in your town tonight | 2 |

Rules:
- The airship must be really harder: it drifts, the ring is small, and a miss is shown (nose falls short in the field, "MISSED / their gate holds", no stars, tap to try again). All 4 players said "hard" wasn't hard.
- Each of the three endings must be as strong as today's gate collapse. Players only replay for a pick whose ending is worth seeing; glows read as weaker than the 1-star gate.
- End card: stars for this throw, Best, and three small target icons ticked when tried, so the untried ones pull the next go. Players stopped once they had seen all three, so the rewards must reach later play (tomorrow's dawn, the town) for the replay to last.
- No time limit on the choice (players liked having time), but the ring on the falling nose stays a timing test.

## Faults the players hit that are only the rough version's
- First ring was drawn in the wrong place (my bug: rough.js used the wrong spot); in the real scene the ring is on the train.
- Ghost doubled titles are the harness's 3-frame strip, not the game.
