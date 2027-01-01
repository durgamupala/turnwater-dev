# Mission 24, The drowned village

Eleven years ago Dala let a lake run over a village. Today you let it out again, because its church bell is two tons of bronze. Way to play: the water is the level. It sinks and the village comes up under you, roof by roof; in the evening it rises again and lifts you.

1. `p_24_dam` Three wheels on the wall, five kinds of attack (rush, bags, machine gun, both sides, slope). Each wheel lowers the lake.
2. `p_24_roofs` Down the stairs and over the wet roofs while the water falls between them. CLIMB OUT, rungs, the poplar.
3. `p_24_mud` The street of mud. The Late stand there as they stood when the water came. Dala's men come too; the two fight each other.
4. `p_24_square` Find key, grease and book in the houses (dealt anew). BEAT BUCKET calls the Late, the bell makes them walk to church.
5. `p_24_names` No shooting. They sit in church. The book says who sits where and in which coat; say the right name and somebody remembers. An officer finds his father (LET SPEAK or TAKE PISTOL).
6. `p_24_rise` The gates are shut, the lake comes back, a raft of benches lifts you to the belfry. Boats, roofs, swimmers; then pull the bell across.
7. `p_24_end` KEEP BELL (`S.tale.bell`, the Late stop when she rings) or four bronze guns.

Code: plan.ts the village as numbers, village.ts water, boats, raft, bell, Late against Dala, dam/mud/church.ts the parts, look_lake.ts and look_village.ts the pictures. Tools in `lab/first/m24`: `play.cjs good|bad|none SEED [PART]` (ONE=1, SAY=1), `btn.cjs PART` (every set of buttons on a phone screen, both ways up), `pics.sh`, `ask.cjs`. Test player 13 to 18 minutes.
