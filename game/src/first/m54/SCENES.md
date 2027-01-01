# Mission 54, Nine tunnels

Two armoured trains side by side on the high railway, through nine tunnels. In the light one shoots, in the dark they come across. Open with `first.html?m=54`; a single scene: start `p_54_…`.

| scene | tunnel | what one does | different each time |
|---|---|---|---|
| first | before 1 | shoot out the four lamps on their wagons | which shutter opens |
| plank | 1 | boarding planks fall onto the wall: lift them off | order, and who gets across |
| steam | light | more or less steam, until Bertok's pump is beside their engine and their rail freezes | their speed |
| many | 2 | five men in the warm wagon, four belong there: ask each, name the fifth (Ilko) | who it is, what one asks |
| snow | viaduct | shoot the pins out of the snow frames when they're over the other train | |
| coat | 3 | over the gangway in Ilko's coat: coal, the masked captain, the map, the bolt of the gun | three answers; being found out |
| ears | 4 | listen where they're drilling, bang the pan against that wall | where |
| smoke | 5 | shut hatches and doors, stay low, fetch Tavo | |
| plates | light | bolt three iron plates where one likes; talk to Ilko | the places come back on the third train |
| storm | 6 | over to the gun carriage and hold its door | |
| gun | light | their gun against railcars, then bring the snow down behind | |
| third | 7 | a third train comes towards you, and it's yours: look at four signs | what one tries first |
| roll | 8 | the gun carriage rolls off backwards: brake, catch the rope, winch | |
| brakes | light | their brakes are gone and the bridge is down: across, points, or brake for both | three ways, two answers to the captain |
| nine | 9 | name the gun carriage, read Tavo's timetable | three names |

Saved: `S.tale.tunnels54` { gun, plates, seen, rescue: over | points | brake, mask, captain, ilko }. The captain stays masked; who it is isn't said here. The shot that misses and hits the signal (third) is kept for mission 121.

Story rules kept: nobody climbs onto a roof or jumps between trains, one crosses only over a gangway with sides; a man on a lifted plank runs back; gun crews stand behind the gun.

Few enemies on purpose (Raju, 1 Jan): two at a time at most in the open, four shells in the whole mission at most and only if one falls back beside their gun, none into the warm wagon. Test players need 14 to 16 minutes.

Files: plan.ts (both trains as numbers, all bodies), state.ts (what scenes share), one.ts to four.ts (the scenes), chat.ts, rules.ts, light.ts (twelve lamps; a tunnel is a stretch of the line that's dark), look_land.ts (the mountain runs past, the trains stand), look_train.ts, look_live.ts, ears.ts. Sounds and rock from first/m50. Tests in lab/first/m54: play.cjs (WAYS good,bad,brawl,fire,idle; SEEDS; FROM), touch.cjs (ONLY, W=393 or 844).
