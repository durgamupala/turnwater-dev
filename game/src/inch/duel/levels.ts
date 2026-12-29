import { EIGHT, type Level, type Skill } from './rules.ts';
export const SKILLS: Record<string, Skill> = {
  gentle: { react: 0.55, miss: 0.34, plan: 0.25, think: 0.9 },
  easy: { react: 0.5, miss: 0.29, plan: 0.4, think: 0.75 },
  fair: { react: 0.42, miss: 0.22, plan: 0.55, think: 0.6 },
  strong: { react: 0.3, miss: 0.13, plan: 0.8, think: 0.4 },
  best: { react: 0.2, miss: 0.05, plan: 1, think: 0.2 },
};
const you = { name: 'You' }, d = EIGHT;
const S = SKILLS;
export const LEVELS: Record<string, Level> = {
  B1: { id: 'B1', ground: 'plain', time: 60, sides: [{ bodies: [you], deck: d }, { bodies: [{ name: 'Adam', hi: 3, start: 1, ai: S.gentle }], deck: d }] },
  B1both: { id: 'B1both', ground: 'plain', time: 60, sides: [{ bodies: [you], deck: d }, { bodies: [{ name: 'Adam', hi: 2, start: 1, ai: S.gentle }, { name: 'Theo', lo: 2, start: 3, ai: S.gentle }], deck: d, refill: 9 }] },
  B2: { id: 'B2', ground: 'wheel', time: 60, sides: [{ bodies: [you], deck: d }, { bodies: [{ name: 'Sergeant', ai: S.easy }], deck: [...d, 'net'] }] },
  B3: { id: 'B3', ground: 'rails', time: 60, sides: [{ bodies: [you], deck: d }, { bodies: [{ name: 'Soldiers', ai: S.easy }], deck: d }] },
  B4: { id: 'B4', ground: 'lamp', time: 60, sides: [{ bodies: [you], deck: d }, { bodies: [{ name: 'Guards', ai: S.easy }], deck: d }] },
  B5: { id: 'B5', ground: 'plain', time: 60, sides: [{ bodies: [you], deck: ['snowball'], refill: 3.4 }, { bodies: [{ name: 'The boy', speed: 3.2, ai: S.gentle }], deck: ['snowball'], refill: 3.4 }] },
  B6: { id: 'B6', ground: 'sway', time: 60, sides: [{ bodies: [you], deck: d }, { bodies: [{ name: 'Captain', ai: S.easy }], deck: d }] },
  B7: { id: 'B7', ground: 'plain', time: 60, sides: [{ bodies: [{ name: 'You', hands: 1 }], deck: ['spoon', 'slipper', 'roll'] }, { bodies: [{ name: 'The General', hands: 1, ai: S.easy }], deck: ['spoon', 'slipper', 'roll'] }] },
  B8: { id: 'B8', ground: 'moon', time: 60, slow: 1.7, reach: 2.1, sides: [{ bodies: [you], deck: ['button', 'card'], refill: 7 }, { bodies: [{ name: 'Card players', ai: S.easy }], deck: ['button', 'card'], refill: 7 }] },
  B9: { id: 'B9', ground: 'plain', time: 60, stay: 0.4, sides: [{ bodies: [{ name: 'You', hi: 2, start: 1 }, { name: 'Maia', lo: 2, start: 3, ai: S.fair }], deck: ['bowl', 'spoon', 'roll'], refill: 6 }, { bodies: [{ name: 'Adam', hi: 2, start: 1, ai: S.fair }, { name: 'Jonas', lo: 2, start: 3, ai: S.gentle }], deck: ['bowl', 'spoon', 'roll'], refill: 6 }] },
};
