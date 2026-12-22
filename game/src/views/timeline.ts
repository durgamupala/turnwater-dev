import * as THREE from 'three';
import { makeOrbit } from '../planet/orbit';
import { mountRaids } from '../ui/raids';
import { mountTimeline, type TimelineInfo } from '../ui/timeline';
import { audio } from '../audio/audio';
import type { Look } from '../look';

// Your timeline: Veyra at night with your fires on it. One light at the start; every thing you hold in the Archive is
// one more fire, spreading out from the valley. The Unturner's raid is a violet ring that closes on your lights as the
// clock runs down, and sits on top of them while a raid is open.
const LL: [number, number][] = [[300, 205], [293, 202], [307, 208], [302, 194], [311, 201], [302, 217], [293, 219], [292, 191], [315, 213], [281, 199], [305, 185], [307, 226],
  [325, 211], [319, 222], [298, 230], [283, 225], [271, 194], [293, 176], [279, 181], [310, 175], [316, 233], [306, 238], [334, 217], [328, 228]];   // land, on the planet's 1024x512 map, nearest the valley first
const dirOf = ([px, py]: [number, number]) => { const a = (0.5 - px / 1024) * Math.PI * 2, la = (0.5 - py / 512) * Math.PI; return new THREE.Vector3(Math.sin(a) * Math.cos(la), Math.sin(la), -Math.cos(a) * Math.cos(la)); };

export function makeTimeline(renderer: THREE.WebGLRenderer, look: Look) {
  const o = makeOrbit(), { scene, camera, u, planet, clouds } = o; look.ao = 0;
  const calm = () => document.documentElement.classList.contains('calm');
  u.uCiv.value = 0; u.uMoon.value = 0.42; u.uSeaEdge.value = 0.7;
  const dirs = LL.map(dirOf), home = dirs[0]; u.uOutAt.value.copy(home);
  const n = dirs.length, on = new Float32Array(n), seed = new Float32Array(n).map((_, i) => (i * 0.618) % 1), pos = new Float32Array(n * 3); dirs.forEach((d, i) => d.clone().multiplyScalar(1.009).toArray(pos, i * 3));
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aOn', new THREE.BufferAttribute(on, 1)); geo.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
  const lu = { uT: { value: 0 }, uPx: { value: 60 }, uFear: { value: 0 } };
  const fires = new THREE.Points(geo, new THREE.ShaderMaterial({ uniforms: lu, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aOn, aSeed; uniform float uT, uPx, uFear; varying float vA; varying float vH;
void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vec3 N = normalize(w.xyz), V = normalize(cameraPosition - w.xyz);
  float f = 0.9 + 0.1 * sin(uT * (5.0 + aSeed * 4.0) + aSeed * 40.0) * sin(uT * 3.1 + aSeed * 9.0); f *= mix(1.0, 0.72 + 0.28 * sin(uT * 11.0 + aSeed * 30.0), uFear);
  vH = aSeed == 0.0 ? 1.0 : 0.0; vA = aOn * f * smoothstep(0.02, 0.25, dot(N, V));
  gl_Position = projectionMatrix * viewMatrix * w; gl_PointSize = uPx * (vH > 0.5 ? 1.5 : 0.8) * (0.6 + 0.4 * min(aOn, 1.6)); }`,
    fragmentShader: `varying float vA; varying float vH; void main(){ float r = length(gl_PointCoord - 0.5) * 2.0; if (r > 1.0) discard; float k = (1.0 - r) * (1.0 - r);
  float core = exp(-r * r * 90.0), halo = exp(-r * r * 9.0) * k; gl_FragColor = vec4((vec3(5.0, 3.2, 1.5) * core + vec3(1.0, 0.42, 0.12) * halo * 0.75) * vA, 1.0); }` }));
  fires.frustumCulled = false; planet.add(fires);
  let info: TimelineInfo | null = null, t = 0, ring = 1.6, burst = -1, lit = -1, sfxDone = false, yaw = 0, pitch = 0, vYaw = 0, drag: { x: number; y: number; id: number } | null = null;
  (new URLSearchParams(location.search).has('raids') ? mountRaids : mountTimeline)((i) => { info = i; lit = -1; sfxDone = false;
    for (let k = 0; k < n; k++) on[k] = k < i.lights ? 1 : 0;
    if (i.news?.kind === 'won') { lit = i.lights - 1; if (lit > 0) on[lit] = 0; ring = 0.16; burst = -1; }   // the fire just won lights up after a breath, and the ring is thrown back
    if (i.news?.kind === 'taken' && i.lights < n) { lit = i.lights; on[lit] = 1; }                              // the stolen one gutters out
    t = 0; geo.attributes.aOn.needsUpdate = true; });
  const el = renderer.domElement;   // drag turns the planet; it swings back to your fires when let go
  el.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, id: e.pointerId }; });
  addEventListener('pointermove', (e) => { if (!drag || drag.id !== e.pointerId) return; vYaw = -(e.clientX - drag.x) * 0.005; yaw += vYaw; pitch = Math.max(-0.5, Math.min(0.7, pitch + (e.clientY - drag.y) * 0.003)); drag.x = e.clientX; drag.y = e.clientY; });
  const up = () => { drag = null; }; addEventListener('pointerup', up); addEventListener('pointercancel', up);
  void audio.music('theme', 0.55);
  const spin = -Math.atan2(home.x, home.z), sun = new THREE.Vector3(), prev = { w: 0, h: 0 };
  planet.rotation.y = u.uRotP.value = spin; planet.updateMatrixWorld();
  function update(dt: number) {
    t += dt; lu.uT.value += dt; u.uTime.value += dt; clouds.rotation.y = u.uRotC.value = spin + 0.35 + lu.uT.value * 0.004;
    if (!drag) { yaw += vYaw; vYaw *= Math.exp(-dt * 3); const back = Math.exp(-dt * 0.9); yaw *= back; pitch *= back; }
    const W = innerWidth, H = innerHeight, side = W > H;   // upright: planet above the panel; wide: planet left of it
    if (W !== prev.w || H !== prev.h) { prev.w = W; prev.h = H; camera.aspect = W / H; camera.setViewOffset(W, H, side ? W * (W >= 900 && H > 620 ? 0.16 : 0.22) : 0, side ? 0 : H * 0.235, W, H); camera.updateProjectionMatrix(); }
    const R = side ? Math.min(H * 0.43, W * 0.27) : Math.min(W * 0.47, H * 0.25), k = R / (H / 2) * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), dist = 1 / Math.sin(Math.atan(k));
    const sway = calm() ? 0 : Math.sin(lu.uT.value * 0.12) * 0.05, a = yaw + sway - 0.05, la = 0.2 + pitch;
    camera.position.set(Math.sin(a) * Math.cos(la), Math.sin(la), Math.cos(a) * Math.cos(la)).multiplyScalar(dist); camera.lookAt(0, 0, 0);
    sun.set(-0.86, 0.36, -0.42).normalize(); u.uSun.value.copy(sun);   // low behind the left limb: a bright crescent, and night where the fires are
    lu.uPx.value = R * 0.2 * renderer.getPixelRatio();
    if (!info) return;
    const here = info.state === 'here'; lu.uFear.value += ((here ? 1 : 0) - lu.uFear.value) * Math.min(1, dt * 2);
    // the ring's radius (radians from the valley): over a held day it closes from the far limb to the lights
    let want = info.state === 'none' ? 0.9 : here ? 0.23 + 0.03 * Math.sin(lu.uT.value * 1.7) : 0.3 + 1.0 * Math.max(0, info.left);
    if (info.news?.kind === 'won') { if (t < 1.2) want = 0.16; else { if (burst < 0) burst = 0; burst += dt; on[lit] = Math.min(1, burst * 2.5) * (1 + 1.6 * Math.exp(-burst * 2.2));
      if (!sfxDone) { sfxDone = true; void audio.sfx('fire_ignite', { bus: 'power', gain: 0.7 }); void audio.sfx('power_echo', { bus: 'power', gain: 0.5 }); } } }
    else if (info.news?.kind === 'taken' && lit >= 0) { on[lit] = t < 1.4 ? 1 : Math.max(0, 1 - (t - 1.4) / 0.9) * (0.5 + 0.5 * Math.sin(t * 38)); if (t > 1.4 && !sfxDone) { sfxDone = true; void audio.sfx('unmake', { gain: 0.6 }); } }
    if (lit >= 0) geo.attributes.aOn.needsUpdate = true;
    ring += (want - ring) * Math.min(1, dt * (burst >= 0 && burst < 2 ? 3.2 : 1.4)); u.uOut.value = Math.min(0.99, ring / 3.3);
  }
  (window as any).__tl = { get ring() { return ring; }, fires, u, on };
  return { scene, camera, update };
}
