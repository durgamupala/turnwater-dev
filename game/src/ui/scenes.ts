// Scenes the title screen offers. ?s=<id> expands to the view's own parameters before anything loads (main.ts).
// Order = chapter select order. art_<id>.webp (loading background) and th_<id>.webp (card) live in public/ui/.
export interface Scene { q: string; kicker: string; name: string; line: string; tips: string[]; hints: ('move' | 'look' | 'hold' | 'echo' | 'drag' | 'tap')[] }
export const SCENES: Record<string, Scene> = {
  highward: { q: 'view=highward', kicker: 'Prologue', name: 'The Unmaking of Highward',
    line: 'A sky-city two kilometres up is coming apart, newest things first. Hold time to stop the cut.',
    tips: ['Walk the glass bridge. When things start to unmake, press and hold HOLD to stop the cut.', 'Highward was built on everything Veyra ever invented. Watch what goes first.', 'Holding time costs nothing. Letting go is the hard part.'],
    hints: ['move', 'look', 'hold'] },
  ch1: { q: 'view=world&ch=1', kicker: 'Chapter 1', name: 'Root',
    line: 'Find the three places fire can still begin.',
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
    hints: ['hold', 'tap'] },
  ch5: { q: 'view=world&ch=5&time=dusk', kicker: 'Chapter 4', name: 'The Forgetting',
    line: 'The band\u2019s things are fading from the camp. Hold time and keep what you can.',
    tips: ['When something fades, press HOLD. While time is held, tap it (or its name) to keep it.', 'Hold only slows the Unturner. Look around: he cuts more than one thing at once.', 'At the last cut you can keep only one: how to make blades, or the band\u2019s songs.'],
    hints: ['hold', 'tap', 'look'] },
  ch3: { q: 'view=world&ch=3', kicker: 'Chapter 5', name: 'Ripple',
    line: 'Choose where the band carries its first fire. Watch fifty years happen.',
    tips: ['Tap a place to set the Ripple stone there. Fifty years pass in under a minute.', 'Keep the future you like, or rewind and try another place. You have three stones.', 'What you did in the storm changes every future.'],
    hints: ['tap'] },
  valley: { q: 'view=world', kicker: 'Free roam', name: 'The Valley',
    line: 'Walk era I at any hour. Echo shows Highward\u2019s roots in the sky.',
    tips: ['Left thumb walks, right thumb looks. ECHO shows the roots of what this place becomes.', 'The day turns on its own. Come back at dusk.', 'The river is real water: wading slows you, deep water stops you.'],
    hints: ['move', 'look', 'echo'] },
  orbit: { q: 'view=orbit', kicker: 'Planet', name: 'Veyra',
    line: 'The whole world, from orbit.',
    tips: ['Veyra turns once a day. Its night side shows where people have learned to make light.'], hints: [] },
};
export const ORDER = ['highward', 'ch1', 'ch2', 'ch4', 'ch5', 'ch3', 'valley', 'orbit'];
