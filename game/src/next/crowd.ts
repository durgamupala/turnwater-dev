import { W as seenW, H as seenH } from './size';
import { DIR } from './dir';
import * as THREE from 'three';

// Armies on a phone: up to about 5,000 animated soldiers and civilians in one to six draw calls.
//   const crowd = await Crowd.load('army.bin', { max: 5000 }); scene.add(crowd.group);
//   const id = crowd.add('soldier', { coat: 0xe6dcc2, gear: 0x8a7650 });
//   crowd.set(id, x, y, z, yaw, 'March', time);      every frame, for whoever moved or whose time moved
//   crowd.update(camera, dt);                        once a frame, after the sets
// The caller owns every position, clip and time: slow motion, a freeze or time run backwards is just its own clock.
// All animation is one small texture of bone matrices (crowd_build/build_army.py); each body is 64 bytes a frame. The
// graphics chip blends between baked frames, so slow motion stays smooth. Needs WebGL2 and three only.

export type Folk = 'soldier' | 'civilian';
export type SoldierClip = 'Ready' | 'March' | 'Charge' | 'Aim' | 'Fire' | 'Climb' | 'Fall' | 'Tumble' | Pose | Move;
/** the people factory's poses, baked in by tools/game/soldier/clips.py. The three deaths end lying still and may be held */
type Four<T extends string> = `${T}${'A' | 'B' | 'C' | 'D'}`;
/** the film man's, each from a recording of a real person. The six falls end lying still */ export type Move = Four<'Aim'> | Four<'Fire'> | Four<'Rise'> | Four<'Raise'> | Four<'Run'> | 'LowA' | 'LowB' | 'LowLoad' | 'LowHit' | 'StandLoad' | 'DownBack' | 'DownFront' | 'DownTurn' | 'DownBackB' | 'DownFrontB' | 'DownTurnB' | 'DownRunL' | 'DownRunR' | 'DownKnee' | 'HitBack' | 'HitFold' | /* hand to hand (blows.py) */ 'Guard' | 'HeadL' | 'HeadR' | 'Folded' | 'Shoved' | 'Aside' | 'Pulled' | 'DownPull' | 'Throw' | 'Stab' | /* hands and boots on the rungs, and over the wall's head (ladder.py) */ 'Ladder' | 'Over' | /* what they carry and push (carry.py) */ 'CarryRun' | 'Carry' | 'Push' | 'HaulL' | 'HaulR' | /* with the butt of his rifle (strike.py) */ 'Butt' | /* the Late, who got lost in the storm (late.py) */ LateClip | 'IdleA' | 'IdleB' | 'IdleC' | /* his hat by itself */ 'Hat';
export type LateClip = `Late${'WalkA' | 'WalkB' | 'DragL' | 'DragR' | 'Sway' | 'RunA' | 'RunB' | 'RunC' | 'StandA' | 'StandB' | 'Reach' | 'Pull' | 'Beat' | 'Write' | 'Crawl' | 'Melt'}`;
export type Pose = 'Kneel' | 'KneelLoad' | 'Load' | 'Stagger' | 'Duck' | 'Peek' | 'Wave' | 'Advance' | 'Crawl' | 'DieBack' | 'DieFront' | 'DieSide' | /* recorded from real people (lab/gunfights/soldier_moves) */ 'Sprint' | 'Dash' | 'Jog' | 'Blown' | 'GetUp' | 'Roll' | 'Reel';
export type CivilianClip = 'Stand' | 'Walk' | 'Run' | 'Cower' | 'Fall' | 'Tumble';
export type Clip = SoldierClip | CivilianClip | /* with a pick (dig.py, mission 5) */ 'Dig';
export interface Dress { coat?: THREE.ColorRepresentation; gear?: THREE.ColorRepresentation; scale?: number; /** which of the detailed men: 0 greatcoat, 1 short tunic, 2 officer without a rifle. Left out, one of the first two */ man?: number; /** which of the detailed townspeople, by their place in `folk`. Left out, one by their share */ kin?: number; /** left out, a red coat goes with the slouch hat */ hat?: 'cap' | 'slouch'; /** the film man only: 1 a moustache, 2 a beard */ beard?: 0 | 1 | 2; /** the film man only: a shade of skin, hair and trousers, so that two of one mould are not twins */ tone?: 0 | 1 | 2 | 3; /** the film man only: you yourself, in a linen shirt */ mine?: boolean; /** nothing but his hat: it has come off */ only?: 'hat' }
/** the 1905 soldiers of both armies: near, light and far mesh each, one picture for all (tools/game/soldier/fit.py) */
const OFFICER: Near = { url: 'next/sol_c.bin', map: 'next/sol05.webp' };
export const MEN: Near[] = [{ url: 'next/sol_a.bin', map: 'next/sol05.webp' }, { url: 'next/sol_b.bin', map: 'next/sol05.webp' }, OFFICER];
/** the same men as at the Wall: folds, straps, packs and boots worked out in full and baked onto light bodies (tools/game/soldier/man.py). The officer is the old one */
export const MEN_FINE: Near[] = [{ url: 'next/man_a.bin', map: 'next/man_a.webp' }, { url: 'next/man_b.bin', map: 'next/man_b.webp' }, OFFICER]; /* names in full: the page is packed by them */
/** the animated-film look: three men (an older one with a broad jaw, a lean young one, a round-faced one), two hats, a rifle (tools/game/soldier/film) */ export const MEN_FILM: Near[] = ['a', 'b', 'c'].map((m) => ({ url: `next/film_${m}.bin`, map: `next/film_${m}.webp`, normal: `next/film_${m}_n.webp`, ...(m === 'a' ? { moves: 'next/film_moves.bin' } : {}) }));
export interface Near { url: string; map: string; /** the folds of his cloth, as a tangent-space normal picture. His colour picture then also says where hair is see-through */ normal?: string; /** movements of his own, laid under the crowd's (tools/game/soldier/film/moves.py) */ moves?: string }
/** the people of the town: a heavy man in an apron, a young man, a young woman */
export const NEIGHBOURS = ([['adam', 0.24, 0.97], ['victor', 0.2, 0.97], ['rosa', 0.22, 0.95], ['senior', 0.16, 0.92], ['tove', 0.18, 0.88]] as const).map(([n, share, size]) => ({ size,  url: `next/folk_${n}.bin`, map: `next/folk_${n}.webp`, normal: `next/folk_${n}_n.webp`, kit: 0, share, old: n === 'tove', real: true })); /* finished figures made light (tools/game/folk): a man in an apron, a man in a suit, a woman, an old man, an old woman; Dress.kin picks one */
/** the older three, plainer */ export const NEIGHBOURS_OLD = [{ url: 'next/m_heavy.bin', map: 'next/m_heavy.webp', kit: 2 + 32, share: 0.34 }, { url: 'next/m_young.bin', map: 'next/m_young.webp', kit: 2 + 16, share: 0.33, small: true }, { url: 'next/w_young.bin', map: 'next/w_young.webp', kit: 4, share: 0.33, small: true }];
/** share of the crowd, height against the others, and whether years have bent them: the old go slower and lean */
export interface Kin { kit: number; share: number; size?: number; old?: boolean; small?: boolean; /** made from a finished figure: adults only */ real?: boolean }
export interface Options {
  /** most bodies alive at once */ max: number;
  /** cast shadows (default true), and how far from the camera, in metres (default 120) */ shadows?: boolean; shadowFar?: number;
  /** the soldiers' trousers, leg cloths, cuffs and collar keep their own colours instead of the coat's */ suit?: boolean;
  /** triangles a frame to stay under; detail drops sooner when a view would pass it (default 900,000) */ budget?: number;
  /** the detailed soldier for whoever is close (tools/game/soldier/fit.py): his meshes and his picture, or several kinds of him */ near?: Near | Near[];
  /** detailed townspeople, made the same way. What each one carries, so the plain one further off carries it too (KIT bits: 2 cap, 4 scarf, 8 hair, 16 sack, 32 case, 64 shawl) */ folk?: (Near & Kin)[]; /** more movements, made like Near.moves, laid under the others */ more?: string[];
}
interface ClipInfo { at: number; n: number; dur: number; loop: boolean; stride: number }
interface LodInfo { verts: number; index: number; P: number; N: number; B: number; S: number; F: number }
interface Header { bones: number; rows: number; pose: number; clips: Record<string, ClipInfo>; kits: Record<string, number>; folk: Record<Folk, LodInfo[]> }
interface NearLod extends LodInfo { U: number; /** the hands' second way of holding the rifle (regrip.py) */ H?: number }
interface Draw { mesh: THREE.Mesh; geo: THREE.InstancedBufferGeometry; buf: THREE.InstancedInterleavedBuffer; n: number; tris: number }

const STRIDE = 28, FADE = 0.14, HIP = 0.95, KINDS: Folk[] = ['soldier', 'civilian'];
const COATS = [0x5b4a3a, 0x3f4650, 0x6b5a48, 0x4a5340, 0x70503f, 0x2f343c, 0x7a6d5a, 0x54424c, 0x8a7a63, 0x39443f], CLOTH = [0x8b7355, 0x5a5146, 0x9a8a6c, 0x4c4a55, 0x77604a, 0x6a6f5c, 0xa39478];

const HEAD = /* glsl */ `
  attribute vec4 aBone, aSlot, i0, i1, i2, i3, i4, i5, i6; uniform highp sampler2D uPose; uniform vec2 uSize; varying vec3 vCol, vGlow, vAt; varying float vCut, vSl, vShade, vIce;
#ifdef SKIN
varying float vIn;
#endif
#ifdef FOLD
  attribute float aSlack; attribute vec3 aHand; varying vec3 vTone, vDye; varying float vPart;
#endif
  vec3 crowdP, crowdN;
  /* a phone divides and raises to a power a hair too small: 2 / exp2(1) came out as 0.9999 on the iPhone, and every cap was gone with the top of the head under it. So always half a step away from the edge */
  vec3 un(float f) { float a = floor((f + 0.5) / 65536.0), b = floor((f - a * 65536.0 + 0.5) / 256.0); return vec3(a, b, f - a * 65536.0 - b * 256.0) / 255.0; }
  bool bit(float n) { return fract((floor(i2.w) + 0.5) / floor(exp2(n + 1.0) + 0.5)) >= 0.5; }
  float headOf() { return floor(fract((floor(i2.w) + 0.5) / 2048.0) * 4.0); }
  float h1(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
  vec3 qrot(vec4 q, vec3 p) { return p + 2.0 * cross(q.xyz, cross(q.xyz, p) + q.w * p); }
  void row(float bone, float y, float w, inout vec4 a, inout vec4 b, inout vec4 c) {
    float x = bone * 3.0 + 0.5, v = (y + 0.5) * uSize.y;
    a += w * textureLod(uPose, vec2(x * uSize.x, v), 0.0); b += w * textureLod(uPose, vec2((x + 1.0) * uSize.x, v), 0.0); c += w * textureLod(uPose, vec2((x + 2.0) * uSize.x, v), 0.0); }
  void crowdPose() {
    float kit = floor(aBone.w + 0.5), only = bit(11.0) ? 1.0 : 0.0; if (aBone.x > 22.5 && aBone.x < 23.5 && (bit(15.0) || position.x > 0.03 && bit(16.0)) || only > 0.5 && (kit < 0.5 || kit > 2.5) || kit > 0.5 && !bit(kit)) { crowdP = i0.xyz; crowdN = vec3(0.0, 1.0, 0.0); return; }   // not this person's hat or bundle: folded to a point
    vec4 a = vec4(0.0), b = a, c = a; float w = aBone.z / 255.0, k = i2.z;
    row(aBone.x, i2.x, w * k, a, b, c); if (w < 0.996) row(aBone.y, i2.x, (1.0 - w) * k, a, b, c);
    if (k < 0.999) { row(aBone.x, i2.y, w * (1.0 - k), a, b, c); if (w < 0.996) row(aBone.y, i2.y, (1.0 - w) * (1.0 - k), a, b, c); }
    vec4 q = vec4(position, 1.0); if (aSlot.x < 0.5 && q.y < 0.95) q.xz *= mix(0.72, 1.0, smoothstep(0.42, 0.95, q.y));   /* a coat hangs, it does not balloon */ 
#ifdef FOLD
    /* the same three heads, but no two jaws, noses and brows alike */ if (aBone.x > 13.5 && aBone.x < 14.5 && q.y < 1.72) { float t = headOf(), u = t < 0.5 ? 0.0 : t < 1.5 ? 1.0 : t < 2.5 ? -1.0 : 0.6, jaw = smoothstep(1.665, 1.60, q.y), nose = exp(-q.x * q.x / 0.0003) * smoothstep(0.125, 0.16, q.z); q.x *= 1.0 + 0.12 * u * jaw; q.y -= (t > 2.5 ? 0.010 : -0.005 * u) * jaw; q.z += nose * 0.009 * (t > 2.5 ? -1.0 : u); }
#endif
#ifdef FOLD
    /* the hands of a man who is down hold nothing any more: the last bytes of the normal and the slot say which way each point of a finger opens (fitfilm.py) */ { float slack = fract(i2.w) * 2.0, l = step(aBone.x, 10.0), other = 0.0, open = 0.0; if (dot(abs(aHand), vec3(1.0)) + abs(aSlack) > 0.0) { /* every movement says how each hand holds: the root bone's row carries the second way of holding and how far the hand is open (regrip.py) */ vec4 ra = vec4(0.0), rb = ra, rc = ra; row(0.0, i2.x, k, ra, rb, rc); if (k < 0.999) row(0.0, i2.y, 1.0 - k, ra, rb, rc); other = mix(ra.y, rb.x, l); open = mix(ra.w, rb.w, l); }
      open = max(open, slack); q.xyz += aHand * (0.16 * other * (1.0 - open)) + vec3(aSlack * 127.0, aSlot.z - 128.0, aSlot.w - 128.0) / 127.0 * 0.12 * open; }
#endif
    vec3 own = vec3(dot(a, q), dot(b, q), dot(c, q)), ownN = vec3(dot(a.xyz, normal), dot(b.xyz, normal), dot(c.xyz, normal));
    /* he turns and bends above his hips to where he aims (bend()) */ if (abs(i6.z) + abs(i6.w) > 0.0005 && (aBone.x < 14.5 || aBone.x > 22.5)) { float kn = step(2.0, i6.z), u = smoothstep(0.92 - 0.42 * kn, 1.2 - 0.45 * kn, own.y), pv = 1.02 - 0.40 * kn, pi = -(i6.z - 4.0 * kn) * u, tw = i6.w * u, sp = sin(pi), cp = cos(pi), st = sin(tw), ct = cos(tw); own.y -= pv; own = vec3(own.x, cp * own.y - sp * own.z, sp * own.y + cp * own.z); own = vec3(ct * own.x + st * own.z, own.y + pv, ct * own.z - st * own.x); ownN = vec3(ownN.x, cp * ownN.y - sp * ownN.z, sp * ownN.y + cp * ownN.z); ownN = vec3(ct * ownN.x + st * ownN.z, ownN.y, ct * ownN.z - st * ownN.x); }
    crowdP = qrot(i1, own * i0.w); crowdN = qrot(i1, ownN);
    /* a planted boot stays on its stone while he turns above it (plant()): the foot goes all the way, the leg less and less up to the hip */
    if (aBone.x > 14.5 && aBone.x < 22.5) { vec4 f = aBone.x < 18.5 ? i4 : i5; float up = aBone.x > 16.5 && aBone.x < 18.5 || aBone.x > 20.5 ? 1.0 : clamp((0.90 - position.y) / 0.78, 0.0, 1.0), s = sin(f.w * up), o = cos(f.w * up); crowdP = vec3(o * crowdP.x + s * crowdP.z, crowdP.y, o * crowdP.z - s * crowdP.x) + f.xyz * up; /* his heel comes up while he turns on the ball */ crowdP.y += (aBone.x < 18.5 ? i6.x : i6.y) * (up < 1.0 ? 1.2 * up : clamp((0.075 - position.z) / 0.125, 0.0, 1.6)); }
    crowdP += i0.xyz;
  }`;
const DRESS = /* glsl */ `
  { int s = int(aSlot.x + 0.5); vec3 coat = un(i3.x), gear = un(i3.y), fx = un(i3.w); coat *= coat; gear *= gear; float r = i3.z;
    vec3 c = s == 0 ? coat : s == 1 ? gear : s == 2 ? vec3(0.028, 0.022, 0.018) : s == 3 ? mix(vec3(0.46, 0.27, 0.18), vec3(0.10, 0.05, 0.03), h1(r + 3.1) * h1(r + 3.1)) : s == 4 ? mix(coat, gear, 0.55) * 0.8 : s == 5 ? vec3(0.035, 0.026, 0.02) : s == 8 ? coat : s == 9 ? gear : s == 10 ? mix(coat, vec3(0.17, 0.18, 0.19), 0.72) : s == 12 ? vec3(0.62, 0.57, 0.46) : s == 13 ? mix(coat, vec3(0.34, 0.32, 0.28), 0.8) : s == 11 || s == 15 ? vec3(0.13) : s == 14 ? coat : s == 16 ? gear * 0.8 : s == 7 ? mix(vec3(0.02, 0.014, 0.01), vec3(0.16, 0.13, 0.11), pow(max(h1(r + 7.7), 0.0), 3.0)) : vec3(0.0);
    vCol = mix(c * (0.88 + 0.24 * h1(r + 1.3)) * aSlot.y / 255.0, vec3(0.45, 0.62, 0.78), fx.b > 0.998 ? 0.0 : fx.b * 0.7); vGlow = (s == 6 ? vec3(9.0, 4.6, 1.5) : vec3(fx.g * 1.5)) ; vCut = fx.r; vAt = position; vSl = aSlot.x; vShade = aSlot.y / 255.0; vIce = fx.b > 0.998 ? -1.0 : bit(12.0) ? 0.0015 : fx.b * 0.7; /* 0.0015: you yourself, in your own shirt */ /* all of it: one of the Late */ }
#ifdef FOLD
  vPart = aBone.x; vDye = un(i3.x); vDye *= vDye; { float t = headOf(); vTone = t < 0.5 ? vec3(1.0) : t < 1.5 ? vec3(0.80, 0.75, 0.70) : t < 2.5 ? vec3(1.02, 0.91, 0.82) : vec3(0.90, 0.88, 0.88); }
#endif
`;

// what only shows close to: folds, belt, straps, buttons, a split at the back, a worn hem. Fades out before it can shimmer
const CLOSE = /* glsl */ `
  { float nr = smoothstep(0.022, 0.006, max(fwidth(vAt.x), max(fwidth(vAt.y), fwidth(vAt.z)))); vec3 p = vAt; float ang = atan(p.x, p.z), ax = abs(p.x); vec3 k = diffuseColor.rgb;
    if (nr > 0.0 && vSl < 0.5) {
      if (ax < 0.27) { float sk = smoothstep(0.92, 0.7, p.y), f = 0.5 + 0.5 * sin(ang * 11.0 + sin(p.y * 7.0) * 0.8 + vCol.r * 90.0), w = 0.5 + 0.5 * sin(p.y * 34.0 + p.x * 21.0 + sin(p.x * 30.0)); k *= mix(0.86 + 0.2 * w, 0.6 + 0.62 * f, sk);
        if (p.z < 0.0 && ax < 0.011 && p.y < 0.82) k *= 0.2; k *= 0.55 + 0.45 * smoothstep(0.38, 0.62, p.y); if (p.y < 0.455) k = mix(k, vec3(0.13, 0.10, 0.075), 0.6);
        if (abs(p.y - 0.945) < 0.026) k = p.z > 0.0 && ax < 0.03 ? vec3(0.55, 0.36, 0.12) : vec3(0.045, 0.028, 0.018); else if (p.y > 0.97 && abs(ax - 0.105 - (1.45 - p.y) * 0.06) < 0.019) k = vec3(0.22, 0.17, 0.11); else if (p.z > 0.0 && ax < 0.012 && fract(p.y * 9.0) < 0.17 && p.y > 0.97) k = vec3(0.6, 0.42, 0.16); }
      else if (ax > 0.52) k *= abs(ax - 0.53) < 0.012 ? 1.9 : 0.6; else k *= 0.8 + 0.3 * sin(ax * 60.0 + p.y * 40.0); }
    else if (nr > 0.0 && vSl < 1.5) { float st = abs(ax - 0.095) < 0.016 && p.y < 1.42 ? 1.0 : 0.0, lid = abs(p.y - 1.27) < 0.012 ? 1.0 : 0.0; k *= 0.75 + 0.35 * sin(p.x * 47.0 + 1.3) * sin(p.y * 39.0) + 0.15 * smoothstep(1.0, 1.4, p.y); k = mix(k, vec3(0.05, 0.03, 0.018), max(st, lid * 0.8)); if (st > 0.0 && abs(p.y - 1.17) < 0.02) k = vec3(0.6, 0.45, 0.2); }
    else if (nr > 0.0 && vSl > 2.5 && vSl < 3.5 && p.y > 1.45 && ax < 0.12) { /* a face: sockets, eyes, brows, lips, warm cheeks, shade under the jaw */ float fz = smoothstep(0.02, 0.07, p.z); vec2 e = vec2(ax - 0.033, p.y - 1.664); float eye = length(e * vec2(1.0, 1.9)), brow = length((e - vec2(0.004, 0.026)) * vec2(0.7, 3.4)), lip = length(vec2(p.x, (p.y - 1.592) * 3.6)); k *= 1.0 - 0.45 * fz * smoothstep(0.034, 0.012, eye); k = mix(k, vec3(0.42, 0.40, 0.37), fz * smoothstep(0.0165, 0.012, eye)); k = mix(k, vec3(0.012), fz * smoothstep(0.0085, 0.006, length(e))); k = mix(k, k * 0.22, fz * smoothstep(0.022, 0.014, brow)); k = mix(k, k * vec3(0.62, 0.36, 0.33), fz * smoothstep(0.027, 0.018, lip)); k *= 1.0 + vec3(0.18, 0.02, 0.0) * fz * smoothstep(0.03, 0.0, length(vec2(ax - 0.05, p.y - 1.625))); k *= 0.55 + 0.45 * smoothstep(1.5, 1.57, p.y); }
    else if (nr > 0.0 && vSl > 1.5 && vSl < 2.5) { float bt = smoothstep(0.30, 0.27, p.y); k = mix(k * 2.0 * (0.8 + 0.4 * sin(p.y * 50.0 + p.x * 30.0)), vec3(0.05, 0.03, 0.02), bt); k += bt * 0.05 * smoothstep(0.012, 0.0, abs(p.y - 0.275)) + bt * 0.06 * step(0.55, fract(p.y * 34.0)) * step(0.05, p.z) * step(ax, 0.13) * step(0.07, ax); }
    diffuseColor.rgb = mix(diffuseColor.rgb, k, nr); }`;

// the detailed soldier's picture is neutral grey wherever a dye goes; skin, leather and wood keep their own colour
/** folds, seams and wound leg cloths from the fine shape, and the diagonal weave of heavy wool when he is near */
const FOLDS = /* glsl */ `
#ifdef FOLD
  { vec3 mn = texture2D(uFold, vSkin).xyz * 2.0 - 1.0; mn.y = -mn.y; mn.xy *= 1.25 * (1.0 - realE); /* lids are smooth: a crease of one point flashes white */ vec3 a0 = dFdx(-vViewPosition), a1 = dFdy(-vViewPosition); vec2 s0 = dFdx(vSkin), s1 = dFdy(vSkin); vec3 p1 = cross(a1, normal), p0 = cross(normal, a0), T = p1 * s0.x + p0 * s1.x, B = p1 * s0.y + p0 * s1.y; float dt = max(dot(T, T), dot(B, B)), k = dt > 1e-20 && dt < 1e20 ? inversesqrt(dt) : 0.0; vec3 q = T * (mn.x * k) + B * (mn.y * k) + normal * mn.z; float l = dot(q, q); if (l > 1e-6 && l < 1e6) normal = q * inversesqrt(l); /* a point of no direction keeps the plain one: a phone shows it as a white dot */ }
#endif
`;
const WEAVE = /* glsl */ `
#ifdef FOLD
  if (texture2D(uSkin, vSkin).a < 0.42) discard; /* between the hairs */
  if (uSuit < -0.5) diffuseColor.rgb *= vSl > 14.5 ? 1.32 : 1.5; if (vSl > 14.5) diffuseColor.rgb *= uSuit < -0.5 ? mix(vec3(1.0), vTone, 0.4) : vTone; if (vSl > 14.5) diffuseColor.rgb *= 1.0 - 0.36 * smoothstep(0.12, 0.5, dot(diffuseColor.rgb, vec3(0.4, 0.5, 0.1))); /* skin and pale cloth keep their colour in the low sun */
  { float cloth = vSl > 7.5 && vSl < 8.5 ? 1.0 : 0.0, q = (vSkin.x + vSkin.y) * (uSuit < -0.5 ? 1250.0 : 460.0), near = cloth * (1.0 - smoothstep(0.18, 0.42, fwidth(q))); diffuseColor.rgb *= 1.0 + near * (0.20 * sin(q * 6.2832) + 0.22 * (cutN(vec3(floor(vSkin * 1900.0) / 28.0, 0.5) + 0.01) - 0.5)); }
#endif
`;
const WORN = /* glsl */ `{ vec3 k = texture2D(uSkin, vSkin).rgb; float mx = max(k.r, max(k.g, k.b)), mn = min(k.r, min(k.g, k.b)), grey = vSl > 15.5 ? 1.0 : vSl > 13.5 ? (vSl < 14.5 ? 1.0 - smoothstep(0.20, 0.28, mx) : 0.0) : vSl > 10.5 ? 0.0 : 1.0 - smoothstep(0.36, 0.50, (mx - mn) / max(mx, 0.02)), sh = vSl > 10.5 && vSl < 13.5 ? 1.0 : vShade; if (vSl > 11.5 && vSl < 12.5) { grey = 1.0; mx = 0.127; } if (vSl > 15.5) mx *= 0.7; /* faces and hands must read from thirty metres */ vec3 dye = vCol; if (uSuit > 0.5 && vSl < 10.5) { float sat = (mx - mn) / max(mx, 0.02); grey = min(grey, 1.0 - smoothstep(0.14, 0.26, sat)); /* a uniform, not one dyed suit: dark trousers, wound cloth below the knee, dark cuffs and collar, and folds that keep their shade */ float red = step(vCol.b * 1.6, vCol.r), ax = abs(vAt.x), top = uSuit > 1.5 ? 0.425 : 0.79 /* a greatcoat hangs over the knee */, leg = smoothstep(top + 0.01, top - 0.01, vAt.y) * step(ax, 0.42), shin = smoothstep(0.475, 0.455, vAt.y), cuff = max(smoothstep(0.585, 0.60, ax), step(1.47, vAt.y) * step(ax, 0.10)); vec3 tr = mix(vec3(0.030, 0.036, 0.055), vec3(0.075, 0.062, 0.050), red), pt = vec3(0.20, 0.155, 0.095); dye = mix(dye, tr, leg); dye = mix(dye, pt * (0.8 + 0.35 * step(0.45, fract(vAt.y * 26.0 + ax * 3.0))), shin * leg); dye = mix(dye, dye * 0.28, cuff); mx = 0.127 * pow(max(mx / 0.127, 0.0), 1.9); /* wool dyed with madder and indigo, worn, faded on the shoulders, muddy at the hem: never the clean bright colour of a toy */ vec3 q = vAt * 19.0, qf = fract(q), qi = floor(q); qf = qf * qf * (3.0 - 2.0 * qf); float n0 = mix(mix(mix(cutN((qi + 0.5) / 28.0), cutN((qi + vec3(1.5, 0.5, 0.5)) / 28.0), qf.x), mix(cutN((qi + vec3(0.5, 1.5, 0.5)) / 28.0), cutN((qi + vec3(1.5, 1.5, 0.5)) / 28.0), qf.x), qf.y), mix(mix(cutN((qi + vec3(0.5, 0.5, 1.5)) / 28.0), cutN((qi + vec3(1.5, 0.5, 1.5)) / 28.0), qf.x), mix(cutN((qi + vec3(0.5, 1.5, 1.5)) / 28.0), cutN((qi + 1.5) / 28.0), qf.x), qf.y), qf.z), coat = (1.0 - leg) * (1.0 - cuff), lum = max(vCol.r, max(vCol.g, vCol.b)); vec3 wool = mix(vec3(0.030, 0.046, 0.085), vec3(0.115, 0.0115, 0.011), red) * (0.72 + 0.5 * clamp(lum, 0.0, 1.0)); /* no two coats came out of the same vat: each man's own dye, washed grey or still dark */ wool = mix(wool, vCol * 0.30, 0.72 * (1.0 - red)); dye = mix(dye, wool, 0.82 * coat); dye *= (0.62 + 0.76 * n0) * mix(0.62, 1.0, smoothstep(0.1, 1.15, vAt.y)); dye = mix(dye, vec3(0.115, 0.085, 0.056), smoothstep(0.80, 0.05, vAt.y) * smoothstep(0.35, 0.75, n0) * 0.75); } if (uSuit < -0.5 && (vSl < 10.5 || vSl > 13.5 && vSl < 14.5)) { /* a neighbour's plain clothes: washed-out dye, uneven, dusty at the hem */ vec3 q = vAt * 15.0, qf = fract(q), qi = floor(q); qf = qf * qf * (3.0 - 2.0 * qf); float n1 = mix(mix(cutN((qi + 0.5) / 28.0), cutN((qi + vec3(1.5, 0.5, 0.5)) / 28.0), qf.x), mix(cutN((qi + vec3(0.5, 1.5, 0.5)) / 28.0), cutN((qi + vec3(1.5, 1.5, 0.5)) / 28.0), qf.x), qf.y); float dl = dot(dye, vec3(0.3, 0.6, 0.1)); dye = mix(vec3(dl) * vec3(1.06, 1.0, 0.9), dye, /* plant dyes, washed a hundred times: under a blue sky a clear blue looks like plastic */ mix(0.55, 0.16, smoothstep(1.05, 1.5, dye.b / max(dye.r, 0.004)))) * 0.40 * (0.72 + 0.5 * n1); dye = mix(dye, vec3(0.085, 0.066, 0.046), smoothstep(0.75, 0.1, vAt.y) * (0.35 + 0.4 * n1)); mx = 0.127 * pow(max(mx / 0.127, 0.0), 1.35); } float skin = (1.0 - grey) * step(0.22, k.r) * (vSl > 10.5 && vSl < 13.5 ? 0.0 : 1.0); diffuseColor.rgb = mix(mix(k * sh * (1.0 + (uSuit < -0.5 || uSuit > 0.1 && uSuit < 0.5 ? 0.0 : 0.55) * skin), dye * mx / 0.127, grey), vCol, max(vIce, 0.0)); }`;

/** a soldier within arm's reach (first fight): skin with pores, blotches, lines, stubble and soot; wool that has a nap; the rifle's wood has grain and its iron is grey, not blue; the collar closes round the neck */
const REAL = /* glsl */ `
#ifdef FOLD
  realR = 0.0; realE = 0.0; realN = vec3(0.0); if (uSuit > 0.5) { float far = length(vViewPosition), nr = smoothstep(9.0, 4.0, far); vec3 k = texture2D(uSkin, vSkin).rgb, c = diffuseColor.rgb; float mx = max(k.r, max(k.g, k.b)), mn = min(k.r, min(k.g, k.b)), ax = abs(vAt.x), sat = (mx - mn) / max(mx, 0.02), iron = step(c.r * 1.25, c.b) * step(c.g * 1.10, c.b) * (1.0 - step(14.5, vPart) * step(vPart, 22.5)) * step(0.30, ax), gun = max(max(step(22.5, vPart) * step(vPart, 23.5), iron), step(0.50, ax) * step(2.6 * k.b, k.r) * step(k.r, 0.17)), head = step(1.50, vAt.y) * step(ax, 0.13) * (1.0 - gun), lum = dot(c, vec3(0.3, 0.6, 0.1));
    /* the pink inside of the coat, which nobody has */ float pink = step(2.3 * k.g, k.r) * step(abs(k.g - k.b), 0.35 * k.g) * step(0.2, k.r) * (1.0 - gun);
    /* shirt collar: one even line round the neck */ float neck = step(1.40, vAt.y) * step(ax, 0.085) * step(vAt.y, 1.512 + 0.10 * (0.03 - vAt.z)) * (1.0 - gun) * step(vAt.z, 0.085), skin = max(head, step(0.62, ax) * (1.0 - gun)) * smoothstep(0.10, 0.2, sat) * step(k.b * 1.05, k.r) * smoothstep(1.06, 1.16, k.r / max(k.g, 0.001)) * (1.0 - neck) * smoothstep(0.045, 0.10, mx) * (1.0 - pink);
    /* and what of the neck shows through the coat's collar */ pink = max(pink, step(0.078, ax) * step(ax, 0.24) * step(1.33, vAt.y) * step(vAt.y, 1.565) * step(1.25 * k.g, k.r) * step(0.12, k.r)); skin *= 1.0 - pink;
    /* a pale end of shirt under the chin */ neck = max(neck, step(1.38, vAt.y) * step(vAt.y, 1.56) * step(ax, 0.06) * (1.0 - gun) * (1.0 - skin) * step(0.02, vAt.z));
    c = mix(c, vec3(0.030, 0.029, 0.026), max(pink, neck));
    /* the hair before the ear ends in single hairs, not in the corners of its few flat pieces: what stands over the line is cut, and hair grows out of the skin inside it */
    float side = 0.0; if (nr > 0.0 && gun < 0.5 && ax > 0.045 && ax < 0.13 && vAt.y > 1.615 && vAt.y < 1.702 && vAt.z > -0.006 && vAt.z < 0.045) { float hs = rn(vec3(vAt.z * 1100.0 + vAt.y * 260.0, vAt.y * 150.0, ax * 60.0)), e = min(0.019 + 0.10 * max(vAt.y - 1.685, 0.0) - vAt.z, (vAt.y - 1.640) * 0.8) + (hs - 0.5) * 0.007; if (skin > 0.5) side = smoothstep(-0.0035, 0.004, e) * mix(0.75, 1.0, hs); else if (e < 0.0 && vAt.y < 1.695 && ax < 0.088) discard; }
    if (gun > 0.5) { float wood = step(k.b * 1.5, k.r); float g = rn(vAt * vec3(9.0, 9.0, 9.0) + vec3(0.0, rn(vAt * 14.0), 0.0)), gg = rn(vec3(vAt.x * 210.0, vAt.y * 210.0, vAt.z * 210.0) * vec3(1.0, 0.12, 1.0)); c = mix(vec3(0.030, 0.031, 0.033) * (0.55 + 0.7 * g), vec3(0.060, 0.031, 0.016) * (0.45 + 0.8 * g + 0.5 * nr * (gg - 0.5)), wood); realR = mix(-0.42, -0.25, wood); }
    else if (skin > 0.01) { float blot = rn(vAt * 46.0), smud = rn(vAt * 17.0 + 4.0), nose = exp(-ax * ax / 0.0006) * smoothstep(0.115, 0.15, vAt.z) * smoothstep(1.71, 1.66, vAt.y), cheek = exp(-dot(vec2(ax - 0.048, vAt.y - 1.63), vec2(ax - 0.048, vAt.y - 1.63)) / 0.0005);
      c = mix(c, vec3(lum) * vec3(1.30, 0.95, 0.72), 0.45 * skin); c *= mix(vec3(1.0), mix(vec3(0.84, 0.76, 0.72), vec3(1.12, 1.06, 1.0), blot), skin); c *= mix(vec3(1.0), vec3(1.10, 0.80, 0.74), skin * clamp(0.55 * nose + 0.40 * cheek, 0.0, 1.0)); /* soot and dust of the fight, more under the cap and in the creases */ c = mix(c, c * vec3(0.46, 0.41, 0.37), skin * 0.7 * smoothstep(0.42, 0.95, smud + 0.10 * step(1.70, vAt.y)));
      c = mix(c, vec3(0.020, 0.016, 0.014), side);
      if (nr > 0.0) { /* finer than a dot of the screen it turns into an even shade, never into grit */ float fp = length(fwidth(vAt)), seen = smoothstep(0.0011, 0.0004, fp); float po = mix(0.5, rn(vAt * 620.0), seen), st = mix(0.60, rn(vAt * vec3(1500.0, 520.0, 1500.0)), smoothstep(0.0006, 0.0002, fp)); float jaw = head * smoothstep(1.645, 1.60, vAt.y); c *= 1.0 + nr * skin * (0.16 * (po - 0.5) - jaw * 0.30 * smoothstep(0.45, 0.8, st)); float ln = head * smoothstep(1.685, 1.70, vAt.y) * sin(vAt.y * 720.0 + 2.6 * rn(vec3(vAt.x * 26.0, vAt.y * 40.0, 1.0)) * 6.0) * 0.10; realN = skin * nr * seen * (vec3(rn(vAt * 520.0 + 3.0), rn(vAt * 520.0 + 31.0), 0.5) - 0.5) * 0.30 + vec3(0.0, ln * nr * skin, 0.0); }
      { float ed = length(vec2(ax - 0.0325, (vAt.y - 1.664) * 1.5)); realE = head * smoothstep(0.034, 0.022, ed) * step(0.03, vAt.z); }
      realR = -skin * (1.0 - realE) * (0.30 + 0.14 * blot - 0.2 * smoothstep(0.5, 0.8, smud)); }
    else if (nr > 0.0) { float nap = rn(vAt * 340.0), clump = rn(vAt * 70.0 + 9.0); c *= 1.0 + nr * (0.42 * (nap - 0.5) + 0.34 * (clump - 0.5)); realN = nr * (vec3(rn(vAt * 260.0), rn(vAt * 260.0 + 17.0), 0.5) - 0.5) * 0.34; }
    if (vIce > 0.0008 && vIce < 0.0022 && skin < 0.01 && gun < 0.5) { /* your own linen shirt and brown trousers, so that you find yourself among the coats */ float l = dot(c, vec3(0.3, 0.6, 0.1)), strap = step(c.g * 1.32, c.r); vec3 shirt = vec3(1.95, 1.62, 1.16) * l + vec3(0.022, 0.017, 0.010), legs = vec3(1.02, 0.80, 0.58) * l; c = mix(mix(legs, shirt, smoothstep(0.955, 0.965, vAt.y)), c, strap * (1.0 - 0.0)); }
    else /* wool in full sun is never a clean green */ if (skin < 0.01) c = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))) * vec3(1.05, 1.0, 0.9), c, 0.68);
    /* no two coats came out of the same vat: every man's own dye, still dark or washed out to grey */ if (skin < 0.01 && gun < 0.5 && (vAt.y < 1.56 || ax > 0.13) && !(vIce > 0.0008 && vIce < 0.0022)) { float wool = 1.0 - smoothstep(0.07, 0.24, (k.r - k.g) / max(k.r, 0.001)), l = dot(c, vec3(0.3, 0.6, 0.1)), w = dot(vDye, vec3(0.3, 0.6, 0.1)); /* on pale cloth the same grain would look like salt and pepper */ l = mix(l, 0.115 * pow(max(l, 0.002) / 0.115, 0.38), 0.9 * smoothstep(0.45, 0.75, w)); c = mix(c, mix(c, mix(vec3(1.0), vDye / max(w, 0.02), 0.7) * l, 0.8) * (mix(0.9, 2.5, smoothstep(0.17, 0.55, w)) + /* white cloth is white, not grey */ 2.6 * smoothstep(0.66, 0.78, w)), wool); c *= mix(1.0, 1.5, (1.0 - wool) * smoothstep(0.3, 0.55, w)); }
    /* only one thing in this world is red */ { float red = smoothstep(1.7, 2.6, c.r / max(c.g, 0.002)) * (1.0 - skin) * (1.0 - gun); c = mix(c, vec3(dot(c, vec3(0.4, 0.5, 0.1))) * vec3(1.15, 1.0, 0.86), red); }
    /* the end of the scabbard strap or shirt under the chin, whatever it is made of */ if (ax < 0.03 && vAt.y > 1.36 && vAt.y < 1.56 && vAt.z > 0.02 && skin < 0.3) { c = vec3(0.028, 0.027, 0.025); realR = 0.1; }
    diffuseColor.rgb = c; }
#endif
`;

/** the Late: grey, soaked, water running down the cloth, eyes like milk glass */
const LATE = /* glsl */ `
  if (vIce < -0.5) { vec3 c = diffuseColor.rgb; float l = dot(c, vec3(0.32, 0.56, 0.12)), run = cutN(vec3(floor(vAt.x * 420.0), floor(vAt.y * 22.0), floor(vAt.z * 420.0)) / 28.0), ax = abs(vAt.x), head = step(1.50, vAt.y) * step(ax, 0.13);
    c = mix(vec3(l) * vec3(0.84, 0.98, 1.05), c, 0.16) * mix(0.50, 0.86, smoothstep(0.0, 1.5, vAt.y)) * (0.80 + 0.34 * run); c = mix(c, vec3(0.20, 0.235, 0.245) * (0.55 + 1.1 * l), max(head, step(0.62, ax)) * step(0.05, l) * 0.62);
    if (head > 0.5) { vec2 e = vec2(ax - 0.0325, (vAt.y - 1.664) * 1.35); float d = length(e), f = smoothstep(0.045, 0.062, vAt.z); c *= 1.0 - 0.55 * f * smoothstep(0.034, 0.012, d); c = mix(c, vec3(0.62, 0.70, 0.70), f * smoothstep(0.0145, 0.0105, d)); }
    diffuseColor.rgb = c; }
`;
interface Loaded { d: ArrayBuffer; map: THREE.Texture; normal?: THREE.Texture; kin: Kin }

/** one boot: how far it is held away from the pose (x, y, z, turned by a about his own spot), and where heel and ball were drawn last */
interface Boot { x: number; y: number; /** how high the drawn stone under it is above the plane he stands on */ under: number; z: number; a: number; /** the ball's own share of that */ x_: number; z_: number; /** how high the heel is raised */ lift: number; on: boolean; /** 0, or up to 1 while he steps, away from sx, sz, sa */ step: number; sx: number; sz: number; sa: number; way: number; px: number; pz: number; hx: number; hy: number; hz: number; bx: number; by: number; bz: number }
const boot = (): Boot => ({ x: 0, y: 0, under: 0, z: 0, a: 0, x_: 0, z_: 0, lift: 0, on: false, step: 0, sx: 0, sz: 0, sa: 0, way: 0, px: 1e9, pz: 0, hx: 0, hy: 0, hz: 0, bx: 0, by: 0, bz: 0 }), turn = (a: number, b: number) => { const d = (b - a) % (2 * Math.PI); return d > Math.PI ? d - 2 * Math.PI : d < -Math.PI ? d + 2 * Math.PI : d; };

export class Crowd {
  group = new THREE.Group();
  /** who is drawn how finely, and since when: nobody changes his body to and fro at the edge between two */ private fine_ = new Uint8Array(0); private fineT = new Float32Array(0); private best = new Uint8Array(0);
  /** the last update(): bodies in view, per detail level, triangles and draw calls (shadow passes not counted) */
  stats = { alive: 0, drawn: 0, lods: [0, 0, 0], tris: 0, calls: 0, shadows: 0 };
  /** metres a second each clip covers at time rate 1: advance time by speed / stride and the feet hold the ground */
  stride: Record<string, number> = {};
  /** body heights in screen pixels above which detail level 0 and 1 are used */
  px: [number, number] = [40, 24];
  /** brightness of the muzzle flash, in the scene's light units */
  glow = { value: 1 };
  /** a pale edge all round, so men far off stand out from the street */ edge = { value: 0 };
  /** towards the sun, for the lit edge */ rim = { value: new THREE.Vector3(0, 0.3, -1) };
  private max: number; shadowFar: number; /** can be raised for a moment when little else is drawn */ budget: number; /** share of that budget a slow phone gets (pace.ts) */ ease = 1; /** full detail inside this many metres, whatever the budget says */ close = 16; /** beyond so many metres even the detailed ones are drawn in the plain shape (hundreds at once) */ plain = 1e9; private bias = 1; private t = 0; private top = 0; private free: number[] = []; private alive = 0;
  private P: Float32Array; private Q: Float32Array; private look: Float32Array; private row: Float32Array; private from: Float32Array; private fade: Float32Array; private kit: Float32Array; private size: Float32Array; private fxv: Float32Array; private kind: Uint8Array; private clip: Uint8Array; private col: Float32Array;
  /** the painted street: a dark spot where each man stands */ private fine = false; private infos: ClipInfo[] = []; private ids: Record<string, number> = {}; private draws: Draw[] = []; private casts: Draw[] = []; /** the detailed soldier: closest, then close */ private hero: Draw[] = []; /** pixels tall at which he gets all his detail, and how many may have it at once */ heroPx = 170; heroes = 14; /** which detailed person each body is, -1 for none */ private who: Int8Array; /** how many kinds of detailed soldier there are; the townspeople come after them */ private army = 0; /** each kind's first mesh in hero, and how many it has */ private first: number[] = []; private levels: number[] = [];; private kin: Kin[] = []; readonly lean: Float32Array; private frustum = new THREE.Frustum(); private pv = new THREE.Matrix4(); private ball = new THREE.Sphere(); private screen = new THREE.Vector2(); private c = new THREE.Color();

  /** more movements, one small file for each mission that needs its own (written as film_moves.bin is), read together with the soldiers' */ static extra: string[] = [];
  static async load(url: string, opt: Options) {
    const get = async (u: string) => { const r = await fetch(u); if (!r.ok) throw new Error(`crowd: ${u} ${r.status}`); return r.arrayBuffer(); };
    // without the detailed soldier the plain ones still march
    const one = async (n: Near & Partial<Kin>) => { try { const tl = new THREE.TextureLoader(), [d, map, normal] = await Promise.all([get(n.url), tl.loadAsync(n.map), n.normal ? tl.loadAsync(n.normal) : undefined]); if (normal) { normal.flipY = false; normal.anisotropy = 4; } return { d, map, normal, kin: { kit: 0, share: 1, ...n } }; } catch (e) { console.warn('crowd: no detailed people', n.url, e); return null; } };
    const nears = opt.near ? [opt.near].flat() : []; const more = Promise.all(nears[0]?.moves ? [...new Set([...(opt.more ?? []), ...Crowd.extra])].map((u) => get(u).catch(() => null)) : []); const [a, moves, ...all] = await Promise.all([get(url), nears[0]?.moves ? get(nears[0].moves) : null, ...nears.map(one), ...(opt.folk ?? []).map(one)]); return new Crowd(a, opt, all.slice(0, nears.length).filter((f) => !!f), all.slice(nears.length).filter((f) => !!f), [moves, ...(await more)]);
  }

  constructor(data: ArrayBuffer, opt: Options, soldiers: Loaded[] = [], folk: Loaded[] = [], moreMoves: (ArrayBuffer | null)[] = []) {
    this.max = opt.max; const m = opt.max + 1; /* the last place is for whoever is too many: he can be moved like anyone, and is never drawn */ this.shadowFar = opt.shadows === false ? 0 : opt.shadowFar ?? 120; this.budget = opt.budget ?? 9e5; this.group.name = 'crowd';
    const n = new DataView(data).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, n))) as Header, o = 4 + n, w = h.bones * 3;
    let poses = new Uint16Array(data.slice(o + h.pose, o + h.pose + w * h.rows * 8));
    for (const moves of moreMoves) if (moves) { const k = new DataView(moves).getUint32(0, true), x = JSON.parse(new TextDecoder().decode(new Uint8Array(moves, 4, k))) as { rows: number; clips: Record<string, ClipInfo> }, own = new Uint16Array(moves.slice(4 + k, 4 + k + w * x.rows * 8)), all = new Uint16Array(poses.length + own.length); all.set(poses); all.set(own, poses.length); poses = all; for (const [n, c] of Object.entries(x.clips)) h.clips[n] = { ...c, at: c.at + h.rows }; h.rows += x.rows; }
    this.poses = poses; this.width = h.bones * 12;
    const pose = new THREE.DataTexture(poses, w, h.rows, THREE.RGBAFormat, THREE.HalfFloatType); pose.minFilter = pose.magFilter = THREE.LinearFilter; pose.generateMipmaps = false; pose.needsUpdate = true;
    for (const [k, c] of Object.entries(h.clips)) { this.ids[k] = this.infos.length; this.infos.push(c); this.stride[k] = c.stride; }
    const f = (k: number) => new Float32Array(m * k); this.P = f(3); this.Q = f(4); this.look = f(1); this.row = f(1); this.from = f(1); this.fade = f(1); this.kit = f(1); this.size = f(1); this.fxv = f(1); this.slack = f(1); this.col = f(2); this.kind = new Uint8Array(m).fill(255); this.clip = new Uint8Array(m); this.wait = new Uint8Array(m); this.slow = f(1).fill(1); this.who = new Int8Array(m).fill(-1); this.lean = f(1);
    this.fine = opt.near === MEN_FINE; const u = { uPose: { value: pose }, uSize: { value: new THREE.Vector2(1 / w, 1 / h.rows) }, uGlow: this.glow, uRim: this.rim, uEdge: this.edge }, mat = this.material(u), depth = this.depth(u), none = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
    for (const k of KINDS) { const lods = h.folk[k].map((L) => { const g = new THREE.BufferGeometry(), at = (T: any, off: number, len: number) => new T(data.slice(o + off, o + off + len * T.BYTES_PER_ELEMENT));
        g.setIndex(new THREE.BufferAttribute(at(Uint16Array, L.F, L.index), 1)); g.setAttribute('position', new THREE.BufferAttribute(at(Float32Array, L.P, L.verts * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(at(Int8Array, L.N, L.verts * 4), 4, true));
        g.setAttribute('aBone', new THREE.BufferAttribute(at(Uint8Array, L.B, L.verts * 4), 4)); g.setAttribute('aSlot', new THREE.BufferAttribute(at(Uint8Array, L.S, L.verts * 4), 4)); return g; });
      for (const g of lods) this.draws.push(this.draw(g, mat)); if (this.shadowFar) this.casts.push(this.draw(lods[2], none, depth)); }
    this.army = soldiers.length; this.kin = folk.map((f) => f.kin); const skins = new Map<string, THREE.Material>(); for (const { d, map, kin, normal } of [...soldiers, ...folk]) { this.first.push(this.hero.length); const k = new DataView(d).getUint32(0, true), a = 4 + k, at = (T: any, off: number, len: number) => new T(d, a + off, len); map.colorSpace = THREE.SRGBColorSpace; map.flipY = false; map.anisotropy = 4; const suit = opt.suit && this.first.length <= this.army ? (this.first.length === 1 ? 2 : 1) : opt.folk === NEIGHBOURS ? -1 : normal ? 0.3 : 0, key = (kin as unknown as Near).map + suit, skin = skins.get(key) ?? this.material({ ...u, uSkin: { value: map }, uSuit: { value: suit }, ...(normal ? { uFold: { value: normal } } : {}) }, true, !!normal); skins.set(key, skin);
      for (const L of JSON.parse(new TextDecoder().decode(new Uint8Array(d, 4, k))) as NearLod[]) { const g = new THREE.BufferGeometry(); g.setIndex(new THREE.BufferAttribute(at(Uint16Array, L.F, L.index), 1)); g.setAttribute('position', new THREE.BufferAttribute(at(Float32Array, L.P, L.verts * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(at(Int8Array, L.N, L.verts * 4), 4, true));
        g.setAttribute('aBone', new THREE.BufferAttribute(at(Uint8Array, L.B, L.verts * 4), 4)); g.setAttribute('aSlot', new THREE.BufferAttribute(at(Uint8Array, L.S, L.verts * 4), 4)); g.setAttribute('aSlack', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(at(Int8Array, L.N, L.verts * 4), 4), 1, 3, true)); if (opt.suit && this.first.length <= this.army) { /* their caps sit down on the brow, not on top of the head like a bucket */ const P = g.getAttribute('position'), B = g.getAttribute('aBone'); let lo = 9; for (let i = 0; i < P.count; i++) if (B.getW(i) === 1) lo = Math.min(lo, P.getY(i)); for (let i = 0; i < P.count; i++) { const w = B.getW(i); if (w !== 1 && w !== 2 || P.getY(i) < 1.6) continue; const u = P.getY(i) - lo, k = w === 1 ? 0.96 - 0.5 * Math.max(0, u - 0.05) : 1; P.setXYZ(i, P.getX(i) * k, lo + 0.008 + u * (w === 1 ? 0.72 : 0.84), -0.01 + (P.getZ(i) + 0.01) * k); } } if (L.H !== undefined) g.setAttribute('aHand', new THREE.BufferAttribute(at(Int16Array, L.H, L.verts * 4), 4, true)); g.setAttribute('aUv', new THREE.BufferAttribute(at(Uint16Array, L.U, L.verts * 2), 2, true)); this.hero.push(this.draw(g, skin)); } this.levels.push(this.hero.length - this.first.at(-1)!); }
  }

  private draw(src: THREE.BufferGeometry, mat: THREE.Material, depth?: THREE.Material): Draw {
    const geo = new THREE.InstancedBufferGeometry(); geo.setIndex(src.index); for (const [n, a] of Object.entries(src.attributes)) geo.setAttribute(n, a);
    const buf = new THREE.InstancedInterleavedBuffer(new Float32Array(this.max * STRIDE), STRIDE, 1); buf.setUsage(THREE.DynamicDrawUsage); for (let i = 0; i < 7; i++) geo.setAttribute('i' + i, new THREE.InterleavedBufferAttribute(buf, 4, i * 4)); geo.instanceCount = 0;
    const mesh = new THREE.Mesh(geo, mat), d: Draw = { mesh, geo, buf, n: 0, tris: src.index!.count / 3 }; mesh.frustumCulled = false; mesh.receiveShadow = !depth; mesh.castShadow = !!depth;
    if (depth) { mesh.customDepthMaterial = depth; mesh.onBeforeShadow = () => { geo.instanceCount = d.n; }; mesh.onAfterShadow = () => { geo.instanceCount = 0; }; }   // in the shadow maps only
    this.group.add(mesh); return d;
  }
  private material(u: Record<string, THREE.IUniform>, skin = false, fold = false) {
    const m = new THREE.MeshStandardMaterial({ roughness: 0.9, metalness: 0, side: THREE.DoubleSide }); if (skin) m.defines = { ...m.defines, SKIN: 1, ...(fold ? { FOLD: 1 } : {}) };
    m.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, u);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n#ifdef SKIN\nattribute vec2 aUv; varying vec2 vSkin;\n#endif\n' + HEAD).replace('#include <beginnormal_vertex>', 'crowdPose(); vec3 objectNormal = crowdN;\n#ifdef SKIN\n/* behind the doors of the street a lamp burns: people in there stand in the light of their room */ vIn = step(7.4, abs(i0.z)) * step(abs(i0.z), 14.0) * step(-6.0, i0.x) * step(i0.x, 74.0);\n#endif\n').replace('#include <begin_vertex>', 'vec3 transformed = crowdP;' + DRESS + '\n#ifdef SKIN\nvSkin = aUv;\n#endif\n');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n#ifdef SKIN\nuniform sampler2D uSkin; uniform float uSuit; varying vec2 vSkin; varying float vIn;\n#endif\n#ifdef FOLD\nuniform sampler2D uFold; varying vec3 vTone, vDye; varying float vPart; float realR, realE; vec3 realN; float rh(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); } float rn(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(mix(mix(rh(i), rh(i + vec3(1.0, 0.0, 0.0)), f.x), mix(rh(i + vec3(0.0, 1.0, 0.0)), rh(i + vec3(1.0, 1.0, 0.0)), f.x), f.y), mix(mix(rh(i + vec3(0.0, 0.0, 1.0)), rh(i + vec3(1.0, 0.0, 1.0)), f.x), mix(rh(i + vec3(0.0, 1.0, 1.0)), rh(i + 1.0), f.x), f.y), f.z); }\n#endif\nvarying vec3 vCol, vGlow, vAt; varying float vCut, vSl, vShade, vIce; uniform float uGlow, uEdge; uniform vec3 uRim; float cutN(vec3 p){ p = fract(floor(p * 28.0) * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }')
        .replace('#include <map_fragment>', 'if (vCut > 0.004 && cutN(vAt) < vCut * 1.02) discard; \n#ifdef SKIN\n' + WORN + WEAVE + REAL + LATE + '\ndiffuseColor.rgb *= diffuse; /* the page may tint the whole crowd */\n#else\ndiffuseColor.rgb *= vCol;' + CLOSE + LATE + '\n#endif\n').replace('#include <normal_fragment_maps>', FOLDS + '\n#ifdef FOLD\nif (dot(realN, realN) > 0.0) normal = normalize(normal + realN);\n#endif\n').replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n#ifdef SKIN\n{ /* the light of sky and room on cloth and hair: a pure grey coat came out bright blue, like a hologram. Walls and ground around a man give back what they get, so most of the blue is gone */ vec3 al = max(material.diffuseColor, vec3(0.002)), li = reflectedLight.indirectDiffuse / al; float ll = dot(li, vec3(0.25, 0.60, 0.15)); reflectedLight.indirectDiffuse = al * mix(li, ll * vec3(1.03, 1.0, 0.95), 0.85); }\n#endif').replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n#ifdef FOLD\nroughnessFactor = clamp(roughnessFactor + realR, 0.3, 1.0);\n#endif\nif (vIce < -0.5) roughnessFactor = max(step(1.50, vAt.y) * step(abs(vAt.x), 0.13), step(0.62, abs(vAt.x))) > 0.5 ? 0.46 : 0.74 - 0.22 * cutN(vec3(floor(vAt.x * 150.0), floor(vAt.y * 14.0), floor(vAt.z * 150.0)) / 28.0);').replace('#include <emissivemap_fragment>', '#ifdef SKIN\ntotalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.86, 0.66) * vIn * 0.42;\n#endif\ntotalEmissiveRadiance += vGlow * uGlow; { vec3 rn = vNormal / max(length(vNormal), 1e-3), rv = normalize(vViewPosition), rs = normalize((viewMatrix * vec4(uRim, 0.0)).xyz); float rf = pow(max(1.0 - max(abs(dot(rn, rv)), ' + (skin ? '0.2' : '0.0') + ' /* at the very outline the normal is guessed past the edge: it glittered */), 0.0), ' + (skin ? '5.0' : '2.5') + ') * smoothstep(-0.1, 0.7, dot(rn, rs) + 0.35 * rn.y); totalEmissiveRadiance += ' + (DIR ? 'vec3(3.0, 1.15, 0.30) * rf' : 'vec3(1.5, 0.82, 0.4)') + ' * rf * (' + (skin ? '0.06' : '0.25') + ' + diffuseColor.rgb) * ' + (fold ? '0.45' : '1.6') + '; float ed = 1.0 - abs(dot(rn, rv)); totalEmissiveRadiance += vec3(1.0, 0.93, 0.8) * ed * ed * ed * uEdge * smoothstep(7.0, 18.0, length(vViewPosition)) * smoothstep(0.45, 0.9, dot(viewMatrix[1].xyz, -vViewPosition - viewMatrix[3].xyz)) /* only who stands or kneels: not the fallen */; }'); };
    /* a body keeps the sky off itself: what faces down, and what is near the ground, gets less of the light from everywhere. Without it people glowed evenly like projections */
    if (fold) { const was = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { was(sh, r); sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n{ float up = dot(normal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz)); float sky = mix(0.48, 1.42, smoothstep(-0.9, 0.8, up)) * mix(0.76, 1.0, smoothstep(0.0, 0.9, vAt.y)); float face = abs(dot(normal, normalize(vViewPosition))); /* where no sun falls on him, street and walls throw light back: in the shade people went nearly black and flat */ float lit = dot(reflectedLight.directDiffuse, vec3(0.33)) / max(dot(diffuseColor.rgb, vec3(0.33)), 0.02); reflectedLight.indirectDiffuse *= sky * mix(0.62, 1.0, smoothstep(0.0, 0.55, face)) * mix(1.7, 1.0, smoothstep(0.03, 0.35, lit)); }'); }; }
    m.customProgramCacheKey = () => 'army' + skin + fold; return m;
  }
  private depth(u: Record<string, THREE.IUniform>) {
    const m = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }); m.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, u); sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>' + HEAD.replace('varying vec3 vCol, vGlow, vAt; varying float vCut, vSl, vShade, vIce;', '')).replace('#include <begin_vertex>', 'crowdPose(); vec3 transformed = crowdP;'); };
    m.customProgramCacheKey = () => 'army-depth'; return m;
  }

  /** nobody this close to the camera is drawn: a face must not fill the picture */ clear = 0;
  /** how many came too many */ over = 0;
  add(kind: Folk, dress: Dress = {}): number {
    let i = this.free.pop() ?? this.top++; if (i >= this.max) { this.top = i = this.max; this.alive--; if (!this.over++) console.warn(`crowd: more than ${this.max}`); }
    const r = (n: number) => { const s = Math.sin(i * 12.9898 + n * 78.233) * 43758.5453; return s - Math.floor(s); }, pack = (c: THREE.ColorRepresentation) => { this.c.set(c); const b = (x: number) => Math.round(Math.sqrt(Math.min(1, Math.max(0, x))) * 255); return b(this.c.r) * 65536 + b(this.c.g) * 256 + b(this.c.b); };
    const civ = kind === 'civilian'; this.kind[i] = KINDS.indexOf(kind); this.look[i] = (i % 997) + r(1);
    this.col[i * 2] = pack(dress.coat ?? (civ ? COATS[Math.floor(r(2) * COATS.length)] : 0xd9cba6)); this.col[i * 2 + 1] = pack(dress.gear ?? (civ ? CLOTH[Math.floor(r(3) * CLOTH.length)] : 0x7d6a48));
    const head = r(4), load = r(5); this.kit[i] = civ ? (head < 0.36 ? 2 : head < 0.7 ? 4 : 8) + (load < 0.34 ? 16 : load < 0.62 ? 32 : load < 0.8 ? 64 : 0) : 0;
    this.size[i] = dress.scale ?? (civ ? (r(6) < 0.14 ? 0.62 + r(7) * 0.2 : 0.92 + r(7) * 0.12) : 0.97 + r(7) * 0.07);
    this.who[i] = civ || !this.army ? -1 : Math.min(this.army - 1, dress.man ?? (r(8) < 0.55 ? 0 : 1)); this.lean[i] = 0; if (!civ) { this.c.set(dress.coat ?? 0xd9cba6); this.kit[i] = (dress.hat ?? (this.c.r > this.c.b * 2.5 ? 'slouch' : 'cap')) === 'cap' ? 2 : 4; this.kit[i] += dress.beard === 2 ? 24 : dress.beard === 1 ? 8 : 0; this.kit[i] += (dress.tone ?? 0) * 512 + (dress.only ? 2048 : 0) + (dress.mine ? 4096 : 0); }
    if (civ && this.kin.length) { if (this.kin[0].real && dress.scale === undefined) this.size[i] = 0.95 + r(7) * 0.07; /* a child is one of the two that still look right small */ const child = this.size[i] < 0.9, kin = this.kin.map((k, n) => [k, n] as const), young = kin.filter(([k]) => k.small), K = child && young.length ? young : kin, all = K.reduce((a, [k]) => a + k.share, 0); let x = r(8) * all; const [k, n] = kin[dress.kin ?? -1] ?? K.find(([q]) => (x -= q.share) <= 0) ?? K[0];
      this.who[i] = n + this.army; this.kit[i] = k.kit + (k.real ? Math.floor(r(10) * 3.99) * 512 : 0); this.size[i] *= k.size ?? 1; if (k.old) this.col[i * 2] = pack([0x6b5e50, 0x5a5855, 0x544c43][Math.floor(r(11) * 3)]); /* an old woman's cloak: undyed wool */ this.lean[i] = k.old ? 0.15 + r(9) * 0.07 : (r(9) - 0.35) * 0.11; }
    if (this.fine_.length > i) this.fine_[i] = 255; this.fxv[i] = 0; this.clip[i] = 255; this.fade[i] = 1; this.P.fill(0, i * 3, i * 3 + 3); this.Q.set([0, 0, 0, 1], i * 4); this.alive++; this.set(i, 0, 0, 0, 0, civ ? 'Stand' : 'Ready', 0); return i;
  }
  private poses: Uint16Array; private width: number;
  /** where a point of one of his bones is now, in the group's own space. 23 is the rifle: +z to the muzzle */
  spot(id: number, bone: number, p: THREE.Vector3): THREE.Vector3 {
    const k = Math.round(this.row[id]) * this.width + bone * 12, F = THREE.DataUtils.fromHalfFloat, v = [0, 1, 2].map((r) => F(this.poses[k + r * 4]) * p.x + F(this.poses[k + r * 4 + 1]) * p.y + F(this.poses[k + r * 4 + 2]) * p.z + F(this.poses[k + r * 4 + 3])), q = id * 4; this.bow(id, bone, v);
    return new THREE.Vector3(v[0], v[1], v[2]).multiplyScalar(this.size[id]).applyQuaternion(new THREE.Quaternion(this.Q[q], this.Q[q + 1], this.Q[q + 2], this.Q[q + 3])).add(this.shift(id, bone, new THREE.Vector3(this.P[id * 3], this.P[id * 3 + 1], this.P[id * 3 + 2])));
  }
  /** points of his bones all through a movement, as recorded, in his own space (foot/feel.ts) */
  tips(clip: Clip, at: readonly (readonly [number, number, number, number])[]): number[][] { const c = this.infos[this.ids[clip]], o: number[][] = []; if (!c) return o; for (let r = 0; r < c.n; r += 2) for (const [b, x, y, z] of at) { const v = [0, 0, 0]; this.mix(c.at + r, b, x, y, z, 1, v); o.push(v); } return o; }
  /** he bends and turns above his hips: up by `pitch`, to the left (towards +x) by `twist`, radians. Kept until it's set again; 0, 0 ends it */
  bend(id: number, pitch: number, twist: number, /** he's on his knee: his hips are lower */ low = false) { if (Math.abs(pitch) + Math.abs(twist) < 0.0005) this.bent.delete(id); else this.bent.set(id, [pitch + (low ? 4 : 0), twist]); } private bent = new Map<number, [number, number]>();
  /** the same for a point of bone `b` in his own space, as the shader does it */ private bow(id: number, b: number, v: number[]) { const B = this.bent.get(id); if (!B || b > 14 && b < 23) return v; const kn = B[0] > 2 ? 1 : 0, pv = 1.02 - 0.40 * kn; let u = Math.min(1, Math.max(0, (v[1] - 0.92 + 0.42 * kn) / (0.28 - 0.03 * kn))); u = u * u * (3 - 2 * u); const p = -(B[0] - 4 * kn) * u, t = B[1] * u, sp = Math.sin(p), cp = Math.cos(p), st = Math.sin(t), ct = Math.cos(t), y = v[1] - pv, z = v[2], x = v[0], z1 = sp * y + cp * z; v[1] = cp * y - sp * z + pv; v[0] = ct * x + st * z1; v[2] = ct * z1 - st * x; return v; }
  /** the same at this moment, the blend from the last movement in it; metres in his own space before he is turned and sized */
  tipsNow(id: number, at: readonly (readonly [number, number, number, number])[]): number[][] { const f = this.fade[id], k = f * f * (3 - 2 * f); return at.map(([b, x, y, z]) => { const v = [0, 0, 0]; this.mix(this.row[id], b, x, y, z, k, v); if (k < 0.999) this.mix(this.from[id], b, x, y, z, 1 - k, v); return this.bow(id, b, v); }); }
  private shift(id: number, bone: number, o: THREE.Vector3) { const l = this.feet[id]?.[bone > 18 ? 1 : 0]; if (l && (bone === 17 || bone === 18 || bone === 21 || bone === 22)) { o.x += l.x; o.y += l.y + l.under; o.z += l.z; } return o; }

  /** boots hold the ground: only men this near, 0 = off */ planted = 0; /** how high the ground is at a place in the group's own space: each boot then stands on its own stone */ ground: ((x: number, z: number) => number) | null = null; /** time stands still: nothing moves, boots neither */ still = false;
  private feet: (Boot[] | undefined)[] = [];
  /** heel (0, 1) and ball (2, 3) of the left and right boot as they are drawn, in the group's own space, for the tests */
  boots(id: number) { return this.feet[id]?.map((l) => [l.hx, l.hy, l.hz, l.bx, l.by, l.bz, l.on ? 1 : 0]); }
  /** a point of a bone in one row of the moves (between two rows too), as recorded: added to v, m of it */
  private mix(row: number, bone: number, x: number, y: number, z: number, m: number, v: number[]) {
    const F = THREE.DataUtils.fromHalfFloat, D = this.poses, r = Math.floor(row), u = row - r; for (let s = 0; s < 2; s++) { const k = m * (s ? u : 1 - u); if (k < 1e-4) continue; const o = (r + s) * this.width + bone * 12; for (let i = 0; i < 3; i++) v[i] += k * (F(D[o + i * 4]) * x + F(D[o + i * 4 + 1]) * y + F(D[o + i * 4 + 2]) * z + F(D[o + i * 4 + 3])); }
  }
  private bone(id: number, bone: number, x: number, y: number, z: number, out: number[]) {
    const f = this.fade[id], k = f * f * (3 - 2 * f), n = this.size[id], v = [0, 0, 0]; this.mix(this.row[id], bone, x, y, z, k, v); if (k < 0.999) this.mix(this.from[id], bone, x, y, z, 1 - k, v); this.bow(id, bone, v);
    const q = id * 4, a = this.Q[q], b = this.Q[q + 1], c = this.Q[q + 2], d = this.Q[q + 3], X = v[0] * n, Y = v[1] * n, Z = v[2] * n, tx = b * Z - c * Y + d * X, ty = c * X - a * Z + d * Y, tz = a * Y - b * X + d * Z; out[0] = X + 2 * (b * tz - c * ty); out[1] = Y + 2 * (c * tx - a * tz); out[2] = Z + 2 * (a * ty - b * tx);
  }
  /** where in a run he should begin, so that the boots he stands on now are the ones that would bear him: seconds into the clip. He goes towards yaw, from v0 to v1 metres a second at acc */
  begin(id: number, clip: Clip, yaw: number, v0: number, v1: number, acc: number): number | null {
    const F = this.feet[id], c = this.infos[this.ids[clip]]; if (!F || !c || F[0].px > 1e8) return null; const n = c.n - 1, size = this.size[id], x0 = this.P[id * 3], z0 = this.P[id * 3 + 2], sy = Math.sin(yaw), cy = Math.cos(yaw), v = [0, 0, 0]; let best = 1e9, at = 0;
    for (let g = 0; g < 32; g++) { let cost = 0, d = 0, any = 0; const bore = [true, true];
      for (let i = 0; i < 8; i++) { const t = i * 0.04; d = v0 * t + 0.5 * acc * t * t; if (v0 + acc * t > v1) d = Math.min(d, v1 * t); const row = c.at + ((g / 32) * n + (d / (c.stride * size) / c.dur) * n) % n;
        for (let s = 0; s < 2; s++) { v[0] = v[1] = v[2] = 0; this.mix(row, s ? 22 : 18, s ? -0.1 : 0.1, 0, 0.13, 1, v); const y = v[1]; v[0] = v[1] = v[2] = 0; this.mix(row, s ? 21 : 17, s ? -0.1 : 0.1, 0, -0.05, 1, v); if (Math.min(y, v[1]) > 0.04) { bore[s] = false; continue; } if (!bore[s] || F[s].step > 0) continue; any++; v[0] = v[1] = v[2] = 0; this.mix(row, s ? 22 : 18, s ? -0.1 : 0.1, 0, 0.13, 1, v); cost += Math.hypot(x0 + sy * d + (cy * v[0] + sy * v[2]) * size - F[s].bx, z0 + cy * d + (cy * v[2] - sy * v[0]) * size - F[s].bz); } }
      cost = any ? cost / any + 0.25 / any : 9; if (cost < best) { best = cost; at = (g / 32) * c.dur; } }
    return at;
  }
  /** Each boot that bears him stays where it came down, however he turns or changes his movement above it. When it is left too far behind he steps: first the other boot must bear him, then the heel comes up, then the boot goes. All in metres from his own spot */
  private plant(id: number, dt: number) {
    const P = this.P, x0 = P[id * 3], z0 = P[id * 3 + 2]; let F = this.feet[id]; if (!F) F = this.feet[id] = [boot(), boot()];
    const jump = Math.hypot(x0 - F[0].px, z0 - F[0].pz) > 0.6, limp = this.slack[id] > 0, hat = this.clip[id] === this.ids.Hat, ease = (u: number) => { const k = Math.min(1, Math.max(0, u)); return k * k * (3 - 2 * k); };
    F.forEach((l, s) => { const m = s ? -1 : 1, b = s ? 21 : 17, H = this.h_, B = this.b_; this.bone(id, b, 0.1 * m, 0, -0.05, H); this.bone(id, b + 1, 0.1 * m, 0, 0.13, B); /* over the stones, not over his middle */ { const gx = this.tilt[id * 2] ?? 0, gz = this.tilt[id * 2 + 1] ?? 0; H[1] -= gx * H[0] + gz * H[2]; B[1] -= gx * B[0] + gz * B[2]; }
      /* a man who falls stands on his boots until his hips are down */ const S = this.a_; this.bone(id, b - 2, 0.111 * m, 0.944, -0.052, S); const down = hat || limp && S[1] < 0.62 * this.size[id], way = Math.atan2(B[0] - H[0], B[2] - H[2]), low = Math.min(H[1], B[1]), other = F![1 - s], rx = x0 + B[0], rz = z0 + B[2]; let X = rx, Z = rz, W = way, y = 0, lift = 0, gone = false;
      if (jump || down && !l.x && !l.z && !l.a) { l.on = !down && low < 0.078; /* a new man's boots hold from his first picture */ l.step = 0; }
      else { const bears = !down && low < (l.on ? 0.093 : 0.078);
        if (l.step > 0) { l.step += dt / 0.22; const e = ease((l.step - 0.28) / 0.72); X = l.sx + (rx - l.sx) * e; Z = l.sz + (rz - l.sz) * e; W = l.sa + turn(l.sa, way) * e; y = 0.075 * Math.sin(Math.PI * Math.min(1, Math.max(0, (l.step - 0.12) / 0.88))); lift = Math.max(l.lift * Math.exp(-dt * 9), 0.05 * Math.sin(Math.PI * Math.min(1, l.step * 0.9 + 0.1))); l.on = false; if (l.step >= 1 || l.step > 0.62 && bears && low + y < 0.078) { l.step = 0; l.on = bears; /* down: from here on it stays */ } }
        else if (bears) { if (l.on) { const heel = H[1] < B[1] - 0.004 && l.lift < 0.004; W = l.way; /* more than this his ankle does not give: he turns on the ball, heel up */ const d = turn(way, W), over = Math.abs(d) - 0.55; if (over > 0) W -= Math.sign(d) * over;
            if (heel) { const c = Math.cos(turn(way, W)), n = Math.sin(turn(way, W)), dx = B[0] - H[0], dz = B[2] - H[2]; X = l.hx + c * dx + n * dz; Z = l.hz + c * dz - n * dx; } else { X = l.bx; Z = l.bz; }
            let want = H[1] < 0.058 ? Math.min(0.045, Math.max(0, Math.abs(turn(way, W)) - 0.30) * 0.18) : 0; /* his leg is only so long: left behind, the heel comes up first, and then the boot must go */ { const A = this.k_, e = turn(way, W), c = Math.cos(e), n = Math.sin(e), L = 0.862 * this.size[id]; this.bone(id, b, 0.111 * m, 0.071, -0.077, A); const dx = A[0] - B[0], dz = A[2] - B[2], d = Math.hypot(X - x0 + c * dx + n * dz - S[0], Z - z0 + c * dz - n * dx - S[2]), up = d < L ? S[1] - Math.sqrt(L * L - d * d) - A[1] : 1; want = Math.max(want, up / 1.2); }
            if (want > 0.10) gone = true; lift = l.lift + (Math.min(0.10, want) - l.lift) * Math.min(1, dt * 26); }
          else { X = rx + l.x_; Z = rz + l.z_; W = way + l.a; } y = l.y * Math.exp(-dt * 18); l.on = true;
          const far = Math.max(Math.hypot(X - rx, Z - rz) / 0.17, Math.abs(turn(way, W)) / 0.54); if (gone || far > 1 && (other.on && other.step === 0 || far > 2.6)) { l.step = gone ? 0.24 : 1e-3; l.sx = X; l.sz = Z; l.sa = W; l.on = false; } }
        else { l.on = false; const k = Math.exp(-dt * (down ? 5 : 11)); X = rx + l.x_ * k; Z = rz + l.z_ * k; W = way + l.a * k; y = l.y * k; if (down) y = Math.max(y, 0.05 * Math.min(1, Math.max(0, Math.hypot(l.x_, l.z_) * 6 - 0.15))); lift = l.lift * k; } }
      l.a = turn(way, W); l.x_ = X - rx; l.z_ = Z - rz; l.y = y; l.lift = lift; const c = Math.cos(l.a), n = Math.sin(l.a); l.x = X - x0 - (c * B[0] + n * B[2]); l.z = Z - z0 - (c * B[2] - n * B[0]); l.way = W;
      if (this.ground) { const gx = this.tilt[id * 2] ?? 0, gz = this.tilt[id * 2 + 1] ?? 0, y0 = P[id * 3 + 1], over = (x: number, z: number) => { const d = this.ground!(x, z) - y0 - gx * (x - x0) - gz * (z - z0); return Math.abs(d) > 0.13 ? 0 : d; }, to = down ? 0 : Math.max(over(X, Z), over(x0 + c * H[0] + n * H[2] + l.x, z0 + c * H[2] - n * H[0] + l.z), -0.07); l.under = jump ? to : l.under + (to - l.under) * Math.min(1, dt * 30); }
      l.px = x0; l.pz = z0; l.hx = x0 + c * H[0] + n * H[2] + l.x; l.hy = H[1] + y + lift + l.under; l.hz = z0 + c * H[2] - n * H[0] + l.z; l.bx = X; l.by = B[1] + y + l.under; l.bz = Z; });
  }
  private h_ = [0, 0, 0]; private a_ = [0, 0, 0]; private k_ = [0, 0, 0]; private b_ = [0, 0, 0];
  /** a movement that covers ground: seconds of one round of it, and metres */ gait(k: string): { dur: number; stride: number } | null { const c = this.infos[this.ids[k]]; return c && c.stride > 0 ? c : null; }
  /** how tall he is, 1 = as recorded: a taller man covers more ground with a step */
  tall(id: number) { return this.size[id]; }
  /** his hat is on, or gone */
  /** his rifle is gone: somebody took it out of his hands */ unarm(id: number, off = true) { if (off) this.kit[id] |= 32768; else this.kit[id] &= ~32768; }
  /** his gun has no bolt at its side: two barrels do not need one */ boltless(id: number, on: boolean) { if (on) this.kit[id] |= 65536; else this.kit[id] &= ~65536; }
  /** what lies in the space of one of his bones, drawn exactly with it, in the group's own space (the root of a bone that moves as a whole) */
  frame(id: number, bone: number, m: THREE.Matrix4): THREE.Matrix4 { const [o, x, y, z] = this.tipsNow(id, [[bone, 0, 0, 0], [bone, 1, 0, 0], [bone, 0, 1, 0], [bone, 0, 0, 1]]), k = this.size[id], q = id * 4, i = id * 3; m.set(x[0] - o[0], y[0] - o[0], z[0] - o[0], o[0], x[1] - o[1], y[1] - o[1], z[1] - o[1], o[1], x[2] - o[2], y[2] - o[2], z[2] - o[2], o[2], 0, 0, 0, 1); return m.premultiply(this.frameM.compose(this.frameP.set(this.P[i], this.P[i + 1], this.P[i + 2]), this.frameQ.set(this.Q[q], this.Q[q + 1], this.Q[q + 2], this.Q[q + 3]), this.frameS.set(k, k, k))); }
  private frameM = new THREE.Matrix4(); private frameP = new THREE.Vector3(); private frameQ = new THREE.Quaternion(); private frameS = new THREE.Vector3();
  bare(id: number, off: boolean) { const k = this.kit[id] & ~((6 << 12) | 32), hat = (k & 6) | ((this.kit[id] >> 12) & 6); this.kit[id] = off ? (k & ~6) | (hat << 12) | 32 /* the hair that was under it */ : (k & ~6) | hat; }
  /** years have slowed this one */
  old(id: number) { return !!this.kin[this.who[id] - this.army]?.old; }
  /** the same body for somebody new: his first pose does not melt out of the last man's */
  fresh(id: number) { this.clip[id] = 255; this.fade[id] = 1; }
  remove(id: number) { if (this.kind[id] === 255 || id >= this.top) return; this.feet[id] = undefined; this.bent.delete(id); this.kind[id] = 255; this.free.push(id); this.alive--; }

  /** feet at x, y, z; facing +z at yaw 0. Loops wrap, the rest hold their ends, a change of clip melts over */
  /** the street under him falls or rises by gx, gz a metre: he stands and lies along it. Call it after set() */
  slope(id: number, gx: number, gz: number) { const q = id * 4, Q = this.Q, [x, y, z, w] = [Q[q], Q[q + 1], Q[q + 2], Q[q + 3]], a = -gz / 2, c = gx / 2, l = 1 / Math.hypot(a, c, 1); Q[q] = (x + a * w - c * y) * l; Q[q + 1] = (y + c * x - a * z) * l; Q[q + 2] = (z + c * w + a * y) * l; Q[q + 3] = (w - a * x - c * z) * l; this.tilt[id * 2] = gx; this.tilt[id * 2 + 1] = gz; }
  private tilt: number[] = [];
  set(id: number, x: number, y: number, z: number, yaw: number, clip: Clip, time: number) { /* under a hood, with both arms over it, nobody knows her for a person: she stands still instead */ if (clip === 'Cower' && this.who[id] >= this.army && this.old(id)) clip = 'IdleB';
    const p = id * 3, q = id * 4; this.P[p] = x; this.P[p + 1] = y; this.P[p + 2] = z; const l = this.lean[id] / 2, sy = Math.sin(yaw / 2), cy = Math.cos(yaw / 2), sl = Math.sin(l), cl = Math.cos(l); this.Q[q] = cy * sl; this.Q[q + 1] = sy * cl; this.Q[q + 2] = -sy * sl; this.Q[q + 3] = cy * cl; this.air[id] = clip === 'Ladder' || clip === 'Over'; this.play(id, clip, time);
  }
  /** a thrown body: x, y, z is its middle and the quaternion turns it about that point; time only drives the flail */
  setFree(id: number, x: number, y: number, z: number, qx: number, qy: number, qz: number, qw: number, clip: Clip = 'Tumble', time = this.t + ((id * 0.618) % 1) * 6) {
    const h = HIP * this.size[id], p = id * 3, q = id * 4; this.P[p] = x - 2 * (qx * qy - qw * qz) * h; this.P[p + 1] = y - (1 - 2 * (qx * qx + qz * qz)) * h; this.P[p + 2] = z - 2 * (qy * qz + qw * qx) * h;
    this.Q[q] = qx; this.Q[q + 1] = qy; this.Q[q + 2] = qz; this.Q[q + 3] = qw; this.air[id] = true; this.play(id, clip, time);
  }
  /** a thing laid at p, turned about p */
  lay(id: number, p: THREE.Vector3, x: number, y: number, z: number, w: number, clip: Clip) { this.P.set([p.x, p.y, p.z], id * 3); this.Q.set([x, y, z, w], id * 4); this.play(id, clip, 0); this.fade[id] = 1; }
  /** one change of clip ends before the next begins */ soft = false; /** the next movement is waiting: the change under way hurries */ private wait: Uint8Array; /** a man takes longer to sit down behind a wall than to flinch */ private slow: Float32Array; /** how far his hands have let go, 0 to 1 */ private slack: Float32Array;
  private play(id: number, clip: Clip, time: number) {
    const k = this.ids[clip === 'Fall' && this.kind[id] === 1 ? 'Drop' : clip]; if (k === undefined) throw new Error(`crowd: no clip ${clip}`); const c = this.infos[k], n = c.n - 1; let s = (time / c.dur) * n; if (c.loop) { s %= n; if (s < 0) s += n; } else s = s < 0 ? 0 : s > n ? n : s;
    if (this.clip[id] !== k && this.clip[id] !== 255 && this.fade[id] < 1 && this.soft) { this.wait[id] = 1; return; } /* first he ends the turn he is in: cut short, he would jump to a pose he had not reached */
    if (this.clip[id] !== k) { if (this.clip[id] !== 255) { this.from[id] = this.row[id]; this.fade[id] = 0; this.wait[id] = 0; this.slow[id] = this.soft && !/^(Fire|Hit|Down|Throw|Stab)/.test(clip) ? 0.5 : 1; } this.clip[id] = k; } this.row[id] = c.at + s; this.slack[id] = clip.startsWith('Down') ? Math.min(1, Math.max(0, (time - 0.12) / 0.6)) : 0;
  }
  /** 0 to 1: cut dissolves a body, flash whitens it, ice frosts it. Sticky */
  fx(id: number, o: { cut?: number; flash?: number; ice?: number }) {
    const f = this.fxv[id]; let a = Math.floor(f / 65536), b = Math.floor(f / 256) % 256, c = f % 256; const q = (x: number) => Math.round(Math.min(1, Math.max(0, x)) * 255);
    if (o.cut !== undefined) a = q(o.cut); if (o.flash !== undefined) b = q(o.flash); if (o.ice !== undefined) c = q(o.ice); this.fxv[id] = a * 65536 + b * 256 + c;
  }

  update(camera: THREE.PerspectiveCamera, dt: number, screenHeight = 0) {
    this.t += dt; camera.updateMatrixWorld(); this.frustum.setFromProjectionMatrix(this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); if (!screenHeight) screenHeight = seenH() * Math.min(devicePixelRatio, 2);
    const e = camera.matrixWorld.elements, cx = e[12], cy = e[13], cz = e[14], K = (1.8 * screenHeight * camera.projectionMatrix.elements[5]) / 2, d0 = Math.max(this.close, K * this.bias / this.px[0]), d1 = Math.max(this.close * 3, K * this.bias / this.px[1]), dh = K / this.heroPx, sf = this.shadowFar, S = this.stats, step = dt / FADE;
    for (const d of [...this.draws, ...this.hero]) d.n = 0; for (const d of this.casts) d.n = 0; S.lods[0] = S.lods[1] = S.lods[2] = S.drawn = S.shadows = S.tris = S.calls = 0; S.alive = this.alive;
    if (this.fine_.length !== this.max) { this.fine_ = new Uint8Array(this.max).fill(255); this.fineT = new Float32Array(this.max); this.best = new Uint8Array(this.max); } { /* the finest bodies go to those who are nearest, and whoever has one keeps it until somebody is clearly nearer */ const l: [number, number][] = []; for (let i = 0; i < this.top; i++) if (this.kind[i] === 0 && this.who[i] >= 0) { const d = Math.hypot(this.P[i * 3] - cx, this.P[i * 3 + 1] + 0.9 - cy, this.P[i * 3 + 2] - cz) / this.size[i]; if (d < dh * 1.15) l.push([d * (this.best[i] ? 0.8 : 1), i]); } l.sort((a, b) => a[0] - b[0]); this.best.fill(0); for (let n = 0; n < Math.min(this.heroes, l.length); n++) if (l[n][0] < dh) this.best[l[n][1]] = 1; }
    const { P, Q } = this; let men = 0; void men; if (this.spotsOn) this.stand();
    for (let i = 0; i < this.top; i++) {
      const k = this.kind[i]; if (k === 255 || this.fxv[i] >= 254 * 65536) continue; if (this.fade[i] < 1) this.fade[i] = Math.min(1, this.fade[i] + step * (this.wait[i] ? 1 : this.slow[i]));
      const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], z0 = this.size[i], dist = Math.hypot(x - cx, y + 0.9 - cy, z - cz) / z0; this.ball.center.set(x, y + 0.9 * z0, z); this.ball.radius = 1.5 * z0;
      if (this.planted && k === 0 && this.who[i] >= 0 && !this.still) { const q = this.pw[i] ??= [x, z, 0], v = Math.hypot(x - q[0], z - q[1]) / Math.max(dt, 1e-3); q[2] += ((v > 12 ? 0 : v) - q[2]) * Math.min(1, dt * 6); q[0] = x; q[1] = z; const c = this.infos[Math.min(this.clip[i], this.infos.length - 1)]; /* who is carried along (boat, cart, horse) or hangs on a ladder has no ground to hold */ if (dist < this.planted && !this.air[i] && !(q[2] > 0.35 && !(c?.stride > 0))) this.plant(i, dt); else this.feet[i] = undefined; }
      const seen = dist > this.clear && this.frustum.intersectsSphere(this.ball);
      if (seen) { const was = this.fine_[i], a0 = was === 0 ? 1.12 : 1, a1 = was < 2 ? 1.12 : 1; let L = dist < d0 * a0 ? 0 : dist < d1 * a1 ? 1 : 2; if (was !== 255 && L !== was && this.t - this.fineT[i] < 0.7) L = was; if (L !== was) { this.fine_[i] = L; this.fineT[i] = this.t; } const w = this.who[i], v = w < 0 ? -1 : this.first[w]; let d = this.draws[k * 3 + L]; if (v >= 0) { if (L === 0 || (k === 1 && dist < d0 * 1.7)) { const best = k ? dist < dh && this.hero[v].n < this.heroes >> 2 : !!this.best[i]; d = this.hero[best ? v : v + 1]; } else if (this.levels[w] > 2 && dist < this.plain) d = this.hero[v + 2]; } this.put(d, i); S.lods[L]++; S.drawn++; S.tris += d.tris; }
      if (dist < sf) { this.put(this.casts[k], i); S.shadows++; }
    }
    for (const d of [...this.draws, ...this.hero]) { d.mesh.visible = d.n > 0; d.geo.instanceCount = d.n; if (d.n) S.calls++; this.send(d); } for (const d of this.casts) { d.mesh.visible = d.n > 0; this.send(d); }
    const cap = this.budget * this.ease; /* down at once, up again only slowly and with room to spare: it must not swing to and fro */ if (S.tris > cap) this.bias = Math.max(0.12, this.bias * 0.94); else if (S.tris < cap * 0.6 && this.bias < 1) this.bias = Math.min(1, this.bias * 1.004);
  }
  private put(d: Draw, i: number) {
    const a = d.buf.array as Float32Array, P = this.P, Q = this.Q, p = i * 3, q = i * 4; let o = d.n++ * STRIDE; const f = this.fade[i];
    a[o++] = P[p]; a[o++] = P[p + 1]; a[o++] = P[p + 2]; a[o++] = this.size[i]; a[o++] = Q[q]; a[o++] = Q[q + 1]; a[o++] = Q[q + 2]; a[o++] = Q[q + 3];
    a[o++] = this.row[i]; a[o++] = this.from[i]; a[o++] = f * f * (3 - 2 * f); a[o++] = this.kit[i] + this.slack[i] * 0.499; a[o++] = this.col[i * 2]; a[o++] = this.col[i * 2 + 1]; a[o++] = this.look[i]; a[o++] = this.fxv[i]; const F = this.feet[i]; for (let s = 0; s < 2; s++) { const l = F?.[s]; a[o++] = l ? l.x : 0; a[o++] = l ? l.y + l.under : 0; a[o++] = l ? l.z : 0; a[o++] = l ? l.a : 0; } a[o++] = F?.[0].lift ?? 0; a[o++] = F?.[1].lift ?? 0; const B = this.bent.get(i); a[o++] = B ? B[0] : 0; a[o] = B ? B[1] : 0;
  }
  private send(d: Draw) { if (!d.n) return; d.buf.clearUpdateRanges(); d.buf.addUpdateRange(0, d.n * STRIDE); d.buf.needsUpdate = true; }
  /** where a man touches the ground it is dark, whatever the sun does: one soft spot under each */
  spotsOn = true; private spots: THREE.InstancedMesh | null = null; private spotM = new THREE.Matrix4();
  private stand() {
    const near = this.fine, o = this.spots ??= (() => { const g = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), m = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ /* drawn after the ground and before whatever is see-through; the painted street's depth is coarse, so there the spot is tested a metre nearer */ transparent: true, depthWrite: false, polygonOffset: !near, polygonOffsetFactor: -2, polygonOffsetUnits: -8, vertexShader: 'varying vec2 u; varying float far; void main(){ u = uv * 2.0 - 1.0; vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.0); far = length(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; ' + (near ? 'vec4 n = projectionMatrix * viewMatrix * vec4(w.xyz + normalize(cameraPosition - w.xyz) * 1.1, 1.0); gl_Position.z = n.z / n.w * gl_Position.w; ' : '') + '}', fragmentShader: near ? 'varying vec2 u; void main(){ float r = dot(u, u); gl_FragColor = vec4(.02, .017, .025, .80 * (1.0 - smoothstep(.05, 1.0, r))); }' : 'varying vec2 u; varying float far; void main(){ float r = dot(u, u), a = 0.42 * (1.0 - smoothstep(0.0, 1.0, r)) + 0.34 * (1.0 - smoothstep(0.0, 0.22, r)); if (a < 0.01) discard; gl_FragColor = vec4(0.012, 0.011, 0.014, a * smoothstep(90.0, 45.0, far)); }' }), this.max); m.frustumCulled = false; m.renderOrder = near ? -4 : 1; m.name = 'crowd_spots'; this.group.add(m); return m; })();
    let n = 0; const { P, Q } = this; for (let i = 0; i < this.top; i++) { if (this.kind[i] === 255 || this.fxv[i] >= 254 * 65536 || near && P[i * 3 + 1] > 0.6 || this.air[i]) continue; const s = this.size[i], F = this.feet[i], q = i * 4, a = Math.atan2(2 * (Q[q + 3] * Q[q + 1] + Q[q] * Q[q + 2]), 1 - 2 * (Q[q + 1] ** 2 + Q[q] ** 2)); void F; this.spotM.makeRotationY(a).scale(this.spotS.set(near ? 1.15 * s : 1.0 * s, 1, near ? 0.95 * s : 1.15 * s)).setPosition(P[i * 3], near ? 0.03 : P[i * 3 + 1] + 0.022, P[i * 3 + 2]); o.setMatrixAt(n++, this.spotM); } o.count = n; o.visible = n > 0; o.instanceMatrix.needsUpdate = true;
  } private spotS = new THREE.Vector3(); private pw: [number, number, number][] = []; /** who is off the ground: thrown, climbing, riding */ readonly air: Record<number, boolean> = {};
  dispose() { for (const d of [...this.draws, ...this.hero, ...this.casts]) { d.geo.dispose(); (d.mesh.material as THREE.Material).dispose(); d.mesh.customDepthMaterial?.dispose(); } this.group.removeFromParent(); }
}
