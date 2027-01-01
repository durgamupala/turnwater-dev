# Mission 43, "Landships at the hill"
Rustem wants the hill and comes with twelve driving fortresses, in four waves in one day. Open with `first.html?m=43`.

1. **Fog** (`p_43_fog`): before sunrise you hear the first one and can't see it. Aisulu teaches the open hand: send its own shell back.
2. **Dig** (`p_43_dig`): nine soft places on three ways. A pit, powder or stones at each. A man with a field glass may be watching.
3. **The first wave** (`p_43_one`): three landships, each with men on its roof and behind it. A pit holds it, powder takes a track, stones show its belly, a shell sent back makes it stop. Up the steps at its back, sack into the chimney.
4. **The jammed door** (`p_43_stuck`): people knock inside the broken one. Pull on three, with theirs. Then: home, or prisoners. A book on how to drive.
5. **Digging again** (`p_43_again`), 6. **The second wave** (`p_43_two`): Rustem has learnt. Bundles of sticks against pits, pliers against powder, two shells at once, grates over chimneys: whatever you used most.
7. **The lowest trench** (`p_43_line`): bay by bay round the corners. The last one is the cook.
8. **Goran's gun** (`p_43_gun`): a field gun on a garden gate, three of them driving in the smoke 160 metres away.
9. **From the inside** (`p_43_hatch`): over the roof of READING, through the lid, the stoker has a shovel. If Nela went home this morning, she helps.
10. **Home with it** (`p_43_drive`): it rolls down into Rustem's camp. Drive it back up, through his column.
11. **The last wave** (`p_43_four`): everything that's left, at sunset. Rustem himself stands on the last one and takes notes.
12. **His plan** (`p_43_plan`): a boy brings the plan of attack with Rustem's corrections in blue pencil (red stays Aisulu's kite), and three questions. Truth, a story, or nothing.

Different each time: which way each one takes, where the spy lies, what he has learnt, who comes back in the evening. Saved: `S.tale.rustem43 { ships, told, lied, nela }`.

Code: `plan.ts` the hill as numbers (solid and drawn from one list; `pits` are holes in the ground; `bump` is how a track lifts over a trunk), `landship.ts` one landship: how it lies on its two tracks, what one bumps into, its steps, `hill.ts` what all parts share (digging, shells, roof men, field gun, people), `wave.ts` one wave, `flow.ts` ways over trenches and steps, `day1.ts` to `day3.ts` the scenes, `rules.ts`, `look_*.ts` the pictures, `chat.ts`.

Tests: `node lab/first/m43/play.cjs SKILL SEED [PART]` (ONE=1 one part, SAY=1 the lines, TRACE=1 second by second).
