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
  ch4: { q: 'view=world&ch=4', kicker: 'Chapter 4', name: 'The Spark',
    line: 'A storm. Hold the bolt and choose where it lands.',
    tips: ['HOLD the bolt, tap where it should land, then let go.', 'The wood store, the clay pit or the old tree: each strike teaches the valley something different.', 'Storms on Veyra come in green before they break.'],
    hints: ['hold', 'tap'] },
  valley: { q: 'view=world', kicker: 'Free roam', name: 'The Valley',
    line: 'Walk era I at any hour. Echo shows Highward\u2019s roots in the sky.',
    tips: ['Left thumb walks, right thumb looks. ECHO shows the roots of what this place becomes.', 'The day turns on its own. Come back at dusk.', 'The river is real water: wading slows you, deep water stops you.'],
    hints: ['move', 'look', 'echo'] },
  e3c1: { q: 'view=world&region=coast&ch=e3&camp=0&tribe=0&echo=0&time=late_afternoon&at=509,-136&look=-12,-4', kicker: 'Era III', name: 'The Coast That Isn\u2019t Yet',
    line: 'The tide has the boat. Hold it, and see the ship it could become.',
    tips: ['HOLD stops the tide. While it is held, tap ECHO to see the ship that isn\u2019t yet.', 'Three places on the shore give what the new ship needs. The tide bar shows how long the boat has.', 'If the boat reaches the rocks, time rewinds. Nothing is lost but a little tide.'],
    hints: ['move', 'look', 'hold', 'echo'] },
  orbit: { q: 'view=orbit', kicker: 'Planet', name: 'Veyra',
    line: 'The whole world, from orbit.',
    tips: ['Veyra turns once a day. Its night side shows where people have learned to make light.'], hints: [] },
};
export const ORDER = ['highward', 'ch1', 'ch2', 'ch4', 'valley', 'orbit'];
