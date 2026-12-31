import type { Level } from './ground';
/* The places of mission 5. x runs east, z runs south, in squares of 1.2 m; heights in metres. The water always wants to go where the third number is smallest. */
export interface Place extends Level { name?: string; /** where daylight falls in from a well, and the ladder up */ wells: { x: number; z: number; name: string }[]; ladder: [number, number]; /** boards and sacks lie here */ stock: [number, number]; /** you begin here, looking there */ start: [number, number, number]; /** where the Late come from */ mouths: { x: number; z: number; name: string }[]; springs: { x0: number; z0: number; x1: number; z1: number; head: number; q: number }[]; gates: { x: number; z: number; wheel: [number, number]; name: string }[]; sinks?: { x: number; z: number; q: number }[]; crew: [number, number] }
/** the way in: one passage, one lake, one mouth */
export const FIRST: Place = {
  w: 48, h: 24, halls: [{ x0: 2, z0: 8, x1: 6, z1: 12, y: 1.6 }, { x0: 15, z0: 7, x1: 21, z1: 13, y: 1.0 }, { x0: 16, z0: 1, x1: 29, z1: 3, y: 2.3, raw: true, dark: true }, { x0: 42, z0: 8, x1: 45, z1: 12, y: -1.9, dark: true }],
  ways: [{ p: [[7, 9, 1.6], [15, 9, 1.05]] }, { p: [[22, 9, 1.0], [42, 9, -1.8]] }], fall: [[10, 9, 12, 10]], rock: [[0, 0, 14, 6], [15, 4, 24, 6], [31, 0, 47, 7], [22, 12, 47, 23]], pillars: [[16, 9], [19, 9]],
  wells: [{ x: 4, z: 10, name: 'your own yard' }], ladder: [2, 10], stock: [16, 12], start: [4, 9, 1.57], mouths: [{ x: 44, z: 10, name: 'the deep' }], springs: [{ x0: 16, z0: 1, x1: 29, z1: 3, head: 3.9, q: 7 }], gates: [], crew: [17, 10],
};
/** three yards, three mouths, one lake */
export const YARDS: Place = {
  w: 64, h: 48, halls: [{ x0: 22, z0: 1, x1: 42, z1: 5, y: 2.9 }, { x0: 26, z0: 12, x1: 37, z1: 19, y: 1.7 }, { x0: 3, z0: 17, x1: 7, z1: 21, y: 1.3 }, { x0: 56, z0: 17, x1: 60, z1: 21, y: 1.3 }, { x0: 29, z0: 25, x1: 34, z1: 30, y: 0.35 }, { x0: 5, z0: 42, x1: 9, z1: 45, y: -2.6, dark: true }, { x0: 30, z0: 42, x1: 34, z1: 45, y: -2.6, dark: true }, { x0: 54, z0: 42, x1: 58, z1: 45, y: -2.6, dark: true }, { x0: 25, z0: 9, x1: 27, z1: 10, y: 3.3 }, { x0: 37, z0: 9, x1: 39, z1: 10, y: 3.3 }],
  ways: [{ p: [[23, 6, 2.8], [23, 9, 2.4], [11, 9, 2.0], [11, 26, 0.4], [7, 34, -0.9], [7, 42, -2.5]] }, { p: [[40, 6, 2.8], [40, 9, 2.4], [52, 9, 2.0], [52, 26, 0.4], [56, 34, -0.9], [56, 42, -2.5]] }, { p: [[31, 20, 1.6], [31, 25, 0.4]] }, { p: [[31, 31, 0.3], [31, 42, -2.5]] }, { p: [[12, 26, 0.4], [29, 27, 0.35]] }, { p: [[35, 27, 0.35], [52, 26, 0.4]] }, { p: [[8, 19, 1.3], [11, 19, 1.0]] }, { p: [[53, 19, 1.0], [56, 19, 1.3]] }, { p: [[38, 14, 1.7], [52, 14, 1.6]], raw: true }, { p: [[13, 16, 1.4], [25, 16, 1.7]], raw: true }],
  fall: [[14, 9, 17, 10], [11, 21, 12, 23], [18, 16, 20, 17]], rock: [[24, 7, 39, 11], [0, 0, 20, 7], [44, 0, 63, 7], [15, 32, 27, 47], [38, 32, 50, 47]], pillars: [[28, 14], [34, 14], [28, 17], [34, 17], [27, 2], [32, 2], [37, 2]],
  wells: [{ x: 5, z: 19, name: 'the west yard' }, { x: 31, z: 16, name: 'your own yard' }, { x: 58, z: 19, name: 'the school yard' }], ladder: [26, 13], stock: [36, 18], start: [30, 17, 0], mouths: [{ x: 7, z: 44, name: 'the west tunnel' }, { x: 32, z: 44, name: 'the middle tunnel' }, { x: 56, z: 44, name: 'the east tunnel' }],
  springs: [{ x0: 22, z0: 1, x1: 42, z1: 5, head: 4.6, q: 5 }], gates: [{ x: 23, z: 6, wheel: [27, 10], name: 'the west gate' }, { x: 40, z: 6, wheel: [37, 10], name: 'the east gate' }], sharp: [[22, 6], [22, 5], [25, 6], [39, 6], [39, 5], [42, 6], [27, 11], [27, 10], [26, 11], [28, 11], [28, 10], [37, 11], [37, 10], [38, 11], [36, 11], [36, 10]], crew: [30, 15],
};
/** the roof has come down: three hollows with people in them, water rising from below */
export const FALLEN: Place = { name: 'fallen',
  w: 50, h: 34, halls: [{ x0: 20, z0: 14, x1: 26, z1: 19, y: 0 }, { x0: 3, z0: 3, x1: 8, z1: 7, y: 3.0 }, { x0: 38, z0: 8, x1: 40, z1: 10, y: 0.7, raw: true, dark: true }, { x0: 12, z0: 25, x1: 14, z1: 27, y: -0.7, raw: true, dark: true }, { x0: 36, z0: 27, x1: 38, z1: 28, y: -1.3, raw: true, dark: true }],
  ways: [{ p: [[9, 5, 2.9], [14, 5, 2.5], [14, 16, 0.4], [20, 16, 0]] }, { p: [[27, 16, 0], [44, 16, -0.5]] }, { p: [[23, 20, 0], [23, 31, -2.4], [44, 31, -2.8]] }, { p: [[44, 16, -0.5], [44, 31, -2.8]], raw: true }],
  fall: [[14, 8, 15, 11], [31, 16, 33, 17], [23, 22, 24, 23]], rock: [[0, 9, 9, 33], [16, 0, 30, 9]], pillars: [[21, 15], [24, 15], [21, 17], [24, 17]],
  wells: [{ x: 5, z: 5, name: 'the priest’s garden' }], ladder: [3, 5], stock: [21, 18], start: [23, 16, 1.57], mouths: [{ x: 44, z: 31, name: 'the deep' }], springs: [], gates: [], crew: [22, 15],
};
/** the round hall where they all go */
export const ROUND: Place = {
  w: 66, h: 40, halls: [{ x0: 14, z0: 10, x1: 33, z1: 29, y: 0, round: true }, { x0: 2, z0: 17, x1: 7, z1: 22, y: 2.0 }, { x0: 15, z0: 1, x1: 32, z1: 5, y: 3.4 }, { x0: 58, z0: 16, x1: 63, z1: 23, y: -3.4 }],
  ways: [{ p: [[8, 19, 1.9], [14, 19, 0.1]] }, { p: [[34, 19, 0], [58, 19, -3.3]], w: 3 }, { p: [[23, 6, 3.3], [23, 9, 0.5]] }, { p: [[59, 24, -3.3], [59, 29, -2.4], [40, 33, 0.2], [5, 33, 1.6], [5, 23, 2.0]], w: 1, raw: true }, { p: [[5, 16, 2.1], [5, 7, 2.9], [21, 7, 3.4]], w: 1, raw: true }, { p: [[18, 8, 3.4], [21, 8, 3.4]], w: 1 }],
  fall: [[59, 26, 59, 28], [46, 31, 50, 33], [9, 7, 13, 7]], rock: [[34, 0, 65, 14], [0, 0, 13, 6], [0, 8, 13, 15], [61, 25, 65, 39], [14, 6, 22, 9]], pillars: [[17, 14], [28, 14], [17, 24], [28, 24]],
  wells: [{ x: 4, z: 19, name: 'the church yard' }, { x: 24, z: 19, name: 'the old well' }], ladder: [2, 18], stock: [6, 21], start: [6, 19, 1.57], mouths: [{ x: 60, z: 19, name: 'the river' }], springs: [{ x0: 15, z0: 1, x1: 32, z1: 5, head: 5.4, q: 9 }], gates: [{ x: 23, z: 6, wheel: [20, 8], name: 'the great gate' }], sharp: [[22, 6], [22, 5], [25, 6], [22, 7], [22, 8], [20, 9], [20, 8], [19, 9], [21, 9], [21, 8]], crew: [5, 19],
};
