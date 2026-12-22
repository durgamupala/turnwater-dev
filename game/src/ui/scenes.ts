// Scenes the title screen offers. ?s=<id> expands to the view's own parameters before anything loads (main.ts).
// Order = chapter select order. art_<id>.webp (loading background) and th_<id>.webp (card) live in public/ui/.
import { nightOf, runDay } from '../fight/daily';
import { campName, target } from '../fight/raids';
const tonight = nightOf(runDay), raid = target();
export interface Scene { q: string; kicker: string; name: string; line: string; tips: string[]; tap?: string; drag?: string; hints: ('move' | 'look' | 'hold' | 'echo' | 'drag' | 'tap')[] }
export const SCENES: Record<string, Scene> = {
  highward: { q: 'view=highward', kicker: 'Prologue', name: 'The Unmaking of Highward',
    line: 'A sky-city two kilometres up is coming apart, and the people he unmade are coming for you.',
    tips: ['DODGE as an enemy turns orange, then STRIKE. FREEZE one and your next hit shatters it.', 'FREEZE stops more than the Hollow. Look up.', 'If you fall, time loops back and your last life fights beside you.'],
    hints: ['move', 'look'] },
  f1: { q: 'view=world&ch=f1&time=night&echo=0', kicker: 'Rift 1', name: 'The Hollow Night',
    line: 'The Unturner\u2019s Hollow are coming for the band\u2019s only fire. Fight them with time.',
    tips: ['STRIKE with the axe. FREEZE stops one Hollow for 3 seconds: hit it then and it shatters.', 'REWIND pulls you back 4 seconds, once per life. If you fall, time loops and your last life fights beside you.', 'Snatchers ignore you and run for the fire. Stop them before they reach the trees.'],
    hints: ['move', 'look'] },
  // the era I finale, the first battalion battle (fight/battleArena.ts). Not in ORDER until the lead ships it
  b1: { q: 'view=world&ch=b1&time=dusk&camp=0&tribe=0&echo=0', kicker: 'Rift 2', name: 'The Night of Torches',
    line: 'The Unturner has brought an army. So have you: every life you ever lost.',
    tips: ['They charge: HOLD. They throw: CHARGE. They slam: FALL BACK.', 'FREEZE a charge and the whole rank stops. Then CHARGE into the ice.', 'Every Echo you have saved stands in your army, and the two best lead the flanks.'],
    hints: ['move', 'look'] },
  // the day's raid (fight/daily.ts): the Hollow Night fight with waves, sides and sky from the date
  daily: { q: `view=world&ch=f1&time=${tonight.sky}&echo=0&daily=1`, kicker: 'Daily Rift', name: tonight.name, line: tonight.line,
    tips: ['Kills close together build a chain, up to 5 times the score. A blow breaks it.', 'FREEZE one, then hit it: a shattered Hollow scores more than twice as much.', 'Everyone on Veyra fights this same raid.'], hints: [] },
  // an Echo Raid (fight/raidArena.ts): the camp comes from the address (?p= one of ours, ?c= a friend's link)
  raid: { q: 'view=world&ch=f1&time=night&echo=0&raid=1', kicker: 'Echo Raid', name: raid ? campName(raid.camp.name) : 'Echo Raid', line: 'Take their fire and carry it into the dark.',
    tips: ['An Echo fights the way its player fought. Watch how it comes at you.', 'Hit an Echo right after its own blow, or freeze it first. Swing at the wrong moment and it parries.', 'A blow makes you drop the fire. Break the guards, or run and hope.'], hints: ['move', 'look'] },
  raids: { q: 'view=timeline&raids=1', kicker: 'Echo Raids', name: 'Your fire', line: 'Your Echoes, and the camps you can raid.', tips: ['Every fight you win leaves an Echo of you behind.'], hints: [] },
  timeline: { q: 'view=timeline', kicker: 'Your timeline', name: 'Veyra',
    line: 'Your light on the planet, your Archive, and the next raid.', tips: ['Every raid you hold lights another fire on Veyra.'], hints: [] },
  ch1: { q: 'view=world&ch=1', kicker: 'Chapter 1', name: 'Root',
    line: 'Find the two places fire can still begin.',
    tips: ['Two places can still give fire: the struck tree and the sparking stream.', 'Hold time to pass what stands in your way.', 'Every place you find is a root of something Highward will one day build.'],
    hints: ['move', 'look', 'hold'] },
  ch2: { q: 'view=world&ch=2&time=morning', kicker: 'Chapter 2', name: 'The Silent Lesson',
    line: 'Freeze a spark in mid-air. Choose what it falls on.',
    tips: ['When the long spark flies, HOLD. Drag moss, nest or shavings under where it will land, then let go.', 'Dry tinder glows. Damp tinder wastes the spark.', 'Nobody on Veyra has made fire on purpose yet. You are about to teach them.'],
    hints: ['hold', 'drag'] },
  // display order follows play order: the storm (id ch4) is Chapter 3, The Forgetting (ch5) Chapter 4, Ripple (id ch3, reads the storm's choice, jumps fifty years) Chapter 5
  ch4: { q: 'view=world&ch=4', kicker: 'Chapter 3', name: 'The Spark',
    line: 'A storm. Hold the bolt and choose where it lands.',
    tips: ['HOLD the bolt, tap where it should land, then let go.', 'The wood store, the clay pit or the old tree: each strike teaches the valley something different.', 'Storms on Veyra come in green before they break.'],
    tap: 'Hold, then tap where the bolt should land', hints: ['hold', 'tap'] },
  ch5: { q: 'view=world&ch=5&time=dusk', kicker: 'Chapter 4', name: 'The Forgetting',
    line: 'The band\u2019s things are fading from the camp. Hold time and keep what you can.',
    tips: ['When something fades, press HOLD. While time is held, tap it (or its name) to keep it.', 'Hold only slows the Unturner. Look around: he cuts more than one thing at once.', 'At the last cut you can keep only one: how to make blades, or the band\u2019s songs.'],
    tap: 'While time is held, tap what is fading', hints: ['hold', 'tap', 'look'] },
  ch6: { q: 'view=world&ch=6&time=partly_cloudy', kicker: 'Chapter 5', name: 'First Fires',
    line: 'See the band from above for the first time. Grow the camp before the first snow.',
    tips: ['Pick a need (warmth, shelter, food), then tap the ground where it is needed. The band works out what to build.', 'Drag to look around, pinch to zoom. Open ground gets tents, the wood edge gets windbreaks, the river gets fish racks.', 'Two groups work at once. Mark the most urgent needs first: the snow will not wait.'],
    tap: 'Pick a need, then tap the ground', drag: 'Drag to look around, pinch to zoom', hints: ['drag', 'tap'] },
  ch7: { q: 'view=world&ch=7&time=storm_green', kicker: 'Chapter 6', name: 'Weather of Ages',
    line: 'A storm tears the camp apart. Hold the rain in the air and catch what the wind throws.',
    tips: ['When the wind throws something, tap it (or its name) to pull it home. HOLD stops it in mid-air.', 'Held time stops the rain too. Look around: the drops hang in the air.', 'When the storm turns, choose: carry the camp up to the ridge, or stay and guard the stores.'],
    tap: 'Tap what the wind throws', hints: ['hold', 'tap', 'look'] },
  ch8: { q: 'view=world&ch=8&time=night', kicker: 'Chapter 7', name: 'Green Fire',
    line: 'Ama found a green stone in the torn riverbank. Help her make the first metal, without her ever seeing you.',
    tips: ['HOLD time, then tap a thing (or its name). It is set down beside Ama, and she works out what it is for.', 'Watch the heat. Copper runs at 1085 \u00b0C, and a wood fire never gets that hot.', 'Once she squeezes the water skin like a bellows, tap as the ring closes on the fire.'],
    tap: 'Hold, then tap a thing to give it to Ama', hints: ['hold', 'tap', 'look'] },
  ch3: { q: 'view=world&ch=3', kicker: 'Chapter 8', name: 'Ripple',
    line: 'Choose where the band carries its first fire. Watch fifty years happen.',
    tips: ['Tap a place to set the Ripple stone there. Fifty years pass in under a minute.', 'Keep the future you like, or rewind and try another place. You have three stones.', 'What the lightning taught them changes every future.'],
    tap: 'Tap a place to set the stone', hints: ['tap'] },
  // era IV opening chapter (not in ORDER yet: integration decides when it shows on the title)
  e4: { q: 'view=world&ch=e4&time=late_afternoon&camp=0&tribe=0&echo=0&at=575,-306&look=-107,-20', kicker: 'Era IV', name: 'The Hidden Idea',
    line: 'The first train is running. The Unturner is cutting the line. Hide the idea that made it.',
    tips: ['HOLD to stop the cut. With time held, tap HER IDEA by the line, then PAST or FUTURE, and let go.', 'Hidden in the past, an idea can change everything after it. Hidden in the future, it may be lost.', 'Thousands of years after Ama, the valley has kingdoms, clocks and its first steam.'],
    hints: ['hold', 'tap'] },
  e5: { q: 'view=world&ch=e5&camp=0&tribe=0&echo=0&time=late_afternoon&at=-601,-648', kicker: 'Era V', name: 'The Unbuilt Machine',
    line: 'Fly the inventor\u2019s glider off the ridge. Land it in the meadow before the cut unmakes it.',
    tips: ['Drag to steer: sideways banks, down lifts the nose. HOLD freezes her mid-air so you can fix a stall.', 'The daring wings soar on the ridge wind and stall if pulled hard. The safe wings only come down.', 'If she breaks, time turns back to the last good moment.'],
    hints: [] },
  valley: { q: 'view=world', kicker: 'Free roam', name: 'The Valley',
    line: 'Walk era I at any hour. Echo shows Highward\u2019s roots in the sky.',
    tips: ['Left thumb walks, right thumb looks. ECHO shows the roots of what this place becomes.', 'The day turns on its own. Come back at dusk.', 'The river is real water: wading slows you, deep water stops you.'],
    hints: ['move', 'look', 'echo'] },
  orbit: { q: 'view=orbit', kicker: 'Planet', name: 'Veyra',
    line: 'The whole world, from orbit.',
    tips: ['Veyra turns once a day. Its night side shows where people have learned to make light.'], hints: [] },
};
// Season 0 launch (22 Dec, Echo Raids rethink): the two fights, then the timeline and tonight's Daily Rift. The old walking
// chapters stay playable by ?s=<id> but leave the title's chapter list.
export const ORDER = ['highward', 'f1', 'timeline', 'daily', 'raids'];
