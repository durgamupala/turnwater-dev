import * as THREE from 'three';
/* Recorded moves arrive with faults: single keys that leave their neighbours and come straight back (every fifth key of hero v4's and
   Bram's standing clip turned the hips by 28 degrees), and trembling from squeezing the file. On a phone both are seen as flicker.
   Here a clip is written anew: stray keys are replaced, then every joint is laid on an even beat and smoothed over a short time. */
const FPS = 30;
export function calmClip(src: THREE.AnimationClip, /** seconds of smoothing: 0.1 for somebody standing, 0.02 for steps */ soft = 0.02, loop = true): THREE.AnimationClip {
  const c = src.clone(), dur = c.duration, n = Math.max(2, Math.round(dur * FPS)), A = new THREE.Quaternion(), B = new THREE.Quaternion(), Q = new THREE.Quaternion();
  c.tracks = c.tracks.map((t) => {
    const quat = /quaternion$/.test(t.name), w = quat ? 4 : 3; if (!quat && !/position$/.test(t.name)) return t; const T = t.times, N = T.length; if (N < 3) return t;
    let V: number[][] = Array.from({ length: N }, (_, i) => Array.from(t.values.slice(i * w, i * w + w)));
    const gap = (a: number[], b: number[]) => (quat ? A.fromArray(a).angleTo(B.fromArray(b)) : Math.hypot(...a.map((x, i) => x - b[i])) * 4), mix = (a: number[], b: number[], k: number) => (quat ? A.fromArray(a).slerp(B.fromArray(b), k).toArray() as number[] : a.map((x, i) => x + (b[i] - x) * k));
    const good = new Array<boolean>(N).fill(true); for (let i = 0; i < N; i++) { /* a key is a stray when it lies far from the keys on both sides, which agree with each other */ const near = [i - 3, i - 2, i - 1, i + 1, i + 2, i + 3].filter((j) => j >= 0 && j < N && Math.abs(T[j] - T[i]) < 0.14); if (near.length < 2) continue; const own = near.map((j) => gap(V[i], V[j])).sort((a, b) => a - b), mid = own[own.length >> 1]; const among: number[] = []; near.forEach((j, a) => near.forEach((k, b) => { if (b > a) among.push(gap(V[j], V[k])); })); among.sort((a, b) => a - b); if (mid > 0.05 + 2.2 * among[among.length >> 1]) good[i] = false; }
    const keep = [...V.keys()].filter((i) => good[i]); if (keep.length < 2) return t; const KT = keep.map((i) => T[i]); V = keep.map((i) => V[i]);
    let j = 0; const even = Array.from({ length: n + 1 }, (_, i) => { const s = Math.min(dur, i * dur / n); while (j < KT.length - 2 && KT[j + 1] < s) j++; return mix(V[j], V[j + 1], Math.min(1, Math.max(0, (s - KT[j]) / Math.max(1e-5, KT[j + 1] - KT[j])))); });
    const sg = soft * n / dur, R = Math.ceil(sg * 2.5), closed = loop && gap(even[0], even[n]) < 0.25, out = new Float32Array((n + 1) * w), times = new Float32Array(n + 1);
    for (let i = 0; i <= n; i++) { times[i] = i * dur / n; const s = new Array<number>(w).fill(0); let W = 0; for (let k = -R; k <= R; k++) { let q = i + k; if (closed) q = ((q % n) + n) % n; else if (q < 0 || q > n) continue; const g = Math.exp(-0.5 * (k / Math.max(0.01, sg)) ** 2), e = even[q]; let sign = 1; if (quat) { let d = 0; for (let x = 0; x < 4; x++) d += e[x] * even[i][x]; sign = d < 0 ? -1 : 1; } for (let x = 0; x < w; x++) s[x] += e[x] * g * sign; W += g; } if (quat) Q.fromArray(s).normalize().toArray(out, i * w); else for (let x = 0; x < w; x++) out[i * w + x] = s[x] / W; }
    return quat ? new THREE.QuaternionKeyframeTrack(t.name, times as unknown as number[], out as unknown as number[]) : new THREE.VectorKeyframeTrack(t.name, times as unknown as number[], out as unknown as number[]);
  });
  c.resetDuration(); return c;
}
/** The body does not throw its own shadow on itself: outdoors one dot of the shadow picture is 4 cm wide, and at each move those dots crawled
    over coat and face. The light is asked a little nearer to the sun instead, so a wall's shadow still falls on him. */
export const SUNWARD = { value: new THREE.Vector3() }, /** 1 = there, 0 = gone: he melts away when the camera has no room behind him */ SEEN = { value: 1 };
export function stillShade(m: THREE.Material, melts = false, seen = SEEN) { if (m.userData.still) return; m.userData.still = true;
  const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); m.onBeforeCompile = (s, r) => { was(s, r); s.uniforms.uSunward = SUNWARD; s.vertexShader = 'uniform vec3 uSunward;\n' + s.vertexShader.replace('#include <shadowmap_vertex>', 'worldPosition.xyz += uSunward;\n#include <shadowmap_vertex>\nworldPosition.xyz -= uSunward;');
    if (melts) { s.uniforms.uSeen = seen; s.fragmentShader = 'uniform float uSeen;\n' + s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\nif (uSeen < 0.995 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) > uSeen) discard;'); } };
  m.customProgramCacheKey = () => key + 'still' + melts; }
