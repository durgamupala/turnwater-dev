import * as THREE from 'three';

// ?dir=1 : the same game directed for the picture. Same models, same rules; only where the eye stands, what is light and what
// is dark, what is warm and what is cold, and what burns behind a thrown thing. Without the flag nothing here runs.
export const DIR = typeof location !== 'undefined' && new URLSearchParams(location.search).get('dir') === '1';
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);

/** One hot place in a cold world: the sun sits low behind their wall, everything towards us is in blue shade, red belongs to their army only. */
export const LOOK = {
  sun: new THREE.Vector3(-0.085, 0.155, -0.98).normalize(), key: new THREE.Vector3(-0.42, 0.46, -0.78).normalize(), keyCol: 0xffb074, keyPow: 6.0, fillCol: 0x6f9fd0, fillPow: 0.4, fillAt: [-30, 90, 40], env: 0.6,
  sky: { zenith: C(0.003, 0.030, 0.075), mid: C(0.012, 0.105, 0.175), low: C(0.15, 0.17, 0.17), glow: C(0.60, 0.24, 0.05), disc: C(60, 30, 11), cloudLit: C(0.72, 0.19, 0.055), cloudDark: C(0.008, 0.045, 0.080), cover: 0.62, seed: 9.1, scale: 1.6, ground: C(0.05, 0.055, 0.07) },
  cool: [0.018, 0.108, 0.175], warm: [0.32, 0.15, 0.045], air: [0.0022, 0.026, 0, 40],
  gain: [1, 1, 1], shadow: [0.80, 1.0, 1.16], light: [1.05, 1.0, 0.93], exposure: 1.35, sat: 1.16, contrast: 1.12, bloom: 0.5, threshold: 1.5, shafts: 0.3, vignette: 0.30, grain: 0.008,
};
/** where the eye goes when a whole train is thrown: down among our own line, so the men are the ruler, and the train climbs over their heads */
export const RANKS = { eye: new THREE.Vector3(-13, 2.4, -14.5), at: new THREE.Vector3(2.4, 28.5, -150), fov: 47, roll: 0 };
/** the thrown train and what follows it */
export const DIRECT = { heat: 0.12, halo: 0.10, trail: 1.3, noseLight: 750, smokeS: 2.6, smokeL: 1.5, iron: 0.42, ring: 0.12, bFire: 34, burn: 5200, flame: 0.75, bSmoke: 24, soot: C(0.022, 0.020, 0.022), wake: 76, wakeFire: 170, wakeSpark: 90, gunsmoke: C(0.10, 0.11, 0.13), smoke: C(0.040, 0.036, 0.036), smoke2: C(0.095, 0.075, 0.062), smokeA: 0.9, dust: 14, dustA: C(0.17, 0.11, 0.07), dustB: C(0.05, 0.04, 0.036), scrap: 40 };
