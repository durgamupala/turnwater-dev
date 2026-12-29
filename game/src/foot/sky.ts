import * as THREE from 'three';
/* Where a body stands, the sky does not reach: the ground under it, the wall beside it, the table in front of it and the body itself (between the arms and the trunk, between the legs, under a hem) are darker.
   Worked out for every point from some twenty balls along the bones of everybody near the eye, and only for the light that comes from all round; the sun has its own shadow. Without it people hang before the picture like a projection.
   It sits in the light of every built-in material that has the air on it (next/cine.ts hookAir): nothing to put into a scene. */
const BODIES = 10, BALLS = 132, FAR = 22;
/** from which bone to which, how far along, how thick (m, for somebody of 1.75 m), and 1 = also from far away */
type Ball = [string, string, number, number, number];
const ALONG: Ball[] = [...(['l', 'r'] as const).flatMap((s): Ball[] => [['foot_' + s, 'ball_' + s, 0.1, 0.045, 1], ['foot_' + s, 'ball_' + s, 1.15, 0.036, 1], ['calf_' + s, 'foot_' + s, 0.72, 0.05, 1], ['calf_' + s, 'foot_' + s, 0.25, 0.06, 0], ['thigh_' + s, 'calf_' + s, 0.75, 0.07, 1], ['thigh_' + s, 'calf_' + s, 0.3, 0.085, 0], ['upperarm_' + s, 'lowerarm_' + s, 0.6, 0.048, 0], ['lowerarm_' + s, 'hand_' + s, 0.45, 0.04, 0], ['hand_' + s, 'middle_01_' + s, 0.8, 0.04, 0]]), ['pelvis', 'spine_02', 0, 0.13, 1], ['spine_02', 'spine_03', 0, 0.125, 0], ['spine_03', 'neck_01', 0.4, 0.135, 1], ['neck_01', 'Head', 1.7, 0.092, 0]];
interface Stander { bones: Record<string, THREE.Object3D>; root: THREE.Object3D }
export const SKY: Record<'uBall' | 'uBody' | 'uSpan' | 'uBodies' | 'uSkyDeep', THREE.IUniform> = { uBall: { value: Array.from({ length: BALLS }, () => new THREE.Vector4(0, -99, 0, 0)) }, /** middle and reach of each body, m */ uBody: { value: Array.from({ length: BODIES }, () => new THREE.Vector4(0, -99, 0, 0)) }, /** which balls are its own */ uSpan: { value: Array.from({ length: BODIES }, () => new THREE.Vector2()) }, uBodies: { value: 0 }, /** 1 = as worked out */ uSkyDeep: { value: 1 } };
/** for comparing */ export const TRY = { off: false };
const all = new Map<THREE.Object3D, Stander>(), sizes = new WeakMap<Stander, number>(), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
/** from now on this body takes the sky away round it, as long as it is seen */ export const stands = (root: THREE.Object3D, bones: Stander['bones']) => { all.set(root, { root, bones }); };
export const gone = (root: THREE.Object3D) => { all.delete(root); };
const seen = (o: THREE.Object3D | null) => { for (let p = o; p; p = p.parent) { if (!p.visible) return false; if (!p.parent) return (p as THREE.Scene).isScene === true; } return false; };
/** once a picture, when everybody stands where he will be drawn */
export function skyTaken(eye: THREE.Vector3) {
  const near: [number, Stander][] = []; for (const s of all.values()) { const p = s.bones.pelvis; if (!p || !seen(s.root)) continue; const d = a.setFromMatrixPosition(p.matrixWorld).distanceTo(eye); if (d < FAR) near.push([d, s]); } near.sort((x, y) => x[0] - y[0]);
  let k = 0, n = 0; for (const [d, s] of near) { if (n >= BODIES) break; const B = s.bones, fine = d < 7, from = k; let size = sizes.get(s); if (!size) { const t = B.thigh_l, q = B.calf_l, f = B.foot_l; size = t && q && f ? (a.setFromMatrixPosition(t.matrixWorld).distanceTo(b.setFromMatrixPosition(q.matrixWorld)) + b.distanceTo(c.setFromMatrixPosition(f.matrixWorld))) / 0.86 : 1; sizes.set(s, size); }
    if (k + (fine ? ALONG.length : 12) > BALLS) break;
    for (const [f, t, u, r, rough] of ALONG) { if (!B[f] || !B[t] || (!fine && !rough)) continue; a.setFromMatrixPosition(B[f].matrixWorld); b.setFromMatrixPosition(B[t].matrixWorld); a.lerp(b, u); /* the ankle's joint is above the heel: a shoe is lower */ if (f.startsWith('foot') && u < 0.5) a.y -= 0.045 * size; SKY.uBall.value[k++].set(a.x, a.y, a.z, r * size); }
    if (k === from) continue; const m = SKY.uBody.value[n].set(0, 0, 0, 0); for (let i = from; i < k; i++) { const q = SKY.uBall.value[i]; m.x += q.x; m.y += q.y; m.z += q.z; } m.x /= k - from; m.y /= k - from; m.z /= k - from; for (let i = from; i < k; i++) { const q = SKY.uBall.value[i]; m.w = Math.max(m.w, Math.hypot(q.x - m.x, q.y - m.y, q.z - m.z)); } m.w += 0.42; SKY.uSpan.value[n++].set(from, k); }
  SKY.uBodies.value = TRY.off ? 0 : n;
}
const PARS = `uniform vec4 uBall[${BALLS}]; uniform vec4 uBody[${BODIES}]; uniform vec2 uSpan[${BODIES}]; uniform int uBodies; uniform float uSkyDeep;
float skyLeft(vec3 p, vec3 n) { float o = 1.0; for (int i = 0; i < ${BODIES}; i++) { if (i >= uBodies) break; vec4 m = uBody[i]; vec3 e = m.xyz - p; float g = dot(e, e); if (g > m.w * m.w) continue; float s = 1.0, fade = smoothstep(m.w, m.w - 0.3, sqrt(g)); int k = int(uSpan[i].x), z = int(uSpan[i].y);
    for (int j = k; j < z; j++) { vec4 b = uBall[j]; vec3 d = b.xyz - p; float r = b.w * b.w, l = dot(d, d) + 1e-6; s *= 1.0 - min(0.86, max(dot(n, d) / sqrt(l), 0.0) * r / max(l, r) * 1.25); }
    o *= mix(1.0, s, fade * uSkyDeep); } return o; }`;
/** before the first material is made (installAir) */
export function installSky() {
  const C = THREE.ShaderChunk as Record<string, string>; if (C.aomap_fragment.includes('skyLeft')) return;
  C.fog_pars_fragment += '\n#ifdef USE_FOG\n' + PARS + '\n#endif';
  C.aomap_fragment += '\n#ifdef USE_FOG\n{\n#if defined(STANDARD) || defined(LAMBERT) || defined(PHONG)\nvec3 skyN = inverseTransformDirection(normal, viewMatrix);\n#else\nvec3 skyN = normalize(cross(dFdx(vAirP), dFdy(vAirP)));\n#endif\nfloat skyO = skyLeft(vAirP, skyN); reflectedLight.indirectDiffuse *= skyO;\n#if defined(STANDARD)\nreflectedLight.indirectSpecular *= skyO;\n#endif\n}\n#endif';
}
