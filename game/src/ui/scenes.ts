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
  // later eras' opening chapters (built 21 Dec). Each joins ORDER (chapter select) only once it passes the phone gate;
  // until then it is reachable by ?s=<id> for testing only.
  e6: { q: 'view=jetfall', kicker: 'Era VI \u00b7 Jetfall', name: 'The Flight Nobody Flew',
    line: 'Fly the jet your people invented. Its handling is their design.',
    tips: ['Left thumb steers the jet. HOLD stops time for everything but you.', 'Nobody on Earth ever flew this shape. Feel how it wants to fly.', 'Pushing past the limits may save the city. It may cost you the jet.'],
    hints: ['move', 'hold'] },
  e7: { q: 'view=signal', kicker: 'Era VII \u00b7 Signal', name: 'First Orbit',
    line: 'Your people\u2019s first crewed launch. Something will go wrong.',
    tips: ['HOLD stops the launch mid-moment. Look closely before you let go.', 'Every part of this rocket comes from your people\u2019s own physics.', 'Abort saves the crew. Flying on may reach orbit.'],
    hints: ['hold', 'tap'] },
  e8: { q: 'view=returns', kicker: 'Era VIII \u00b7 Highward Returns', name: 'The Remaking',
    line: 'The day Highward fell, again. This time every root is one your people planted.',
    tips: ['When the cut comes, HOLD, then tap the thing to remake it from its root.', 'Everything here was invented by the people you guided.', 'You can undo the fall. It will cost something your people made.'],
    hints: ['move', 'look', 'hold', 'tap'] },
  orbit: { q: 'view=orbit', kicker: 'Planet', name: 'Veyra',
    line: 'The whole world, from orbit.',
    tips: ['Veyra turns once a day. Its night side shows where people have learned to make light.'], hints: [] },
};
export const ORDER = ['highward', 'ch1', 'ch2', 'ch4', 'valley', 'orbit'];
