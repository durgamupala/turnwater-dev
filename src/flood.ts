import * as THREE from 'three';
import { N, CELL } from './sim';
import { CAMP, RIVER, groundHeight } from './terrain';
import type { makeRiverMouth } from './rivermouth';

// "The First Flood": Year 0 at the river mouth. Surges run up the river from the sea towards the camp; the player
// breaks them by dragging the water against them, and the last, great one only by circling it into a whirl.
// The people watch, point, run and cheer; what they see goes back into the World Clock as their next need.

type RM = ReturnType<typeof makeRiverMouth>;
type Hooks = { audio?: { year0Update: (d: number, calm: boolean) => void }; say: (a: string, b?: string, hold?: number) => void; sfx: (k: 'thunder' | 'catch' | 'miss' | 'rescue' | 'stone' | 'reverse' | 'swish', p?: number) => void; end: (st: { waves: number; rewinds: number; secs: number }) => void };
type Surge = { z: number; H: number; H0: number; speed: number; width: number; great: boolean; broken: number; delay: number; hit: number };

const MOUTH_Z = 62;            // where surges enter, inside the simulated water
const CAMP_LINE = CAMP.z + 9;  // a surge taller than SAFE_H past this line floods the camp
const SAFE_H = 0.75;

type Beat = { id: string; surges: Omit<Surge, 'z' | 'H0' | 'broken' | 'hit'>[]; intro: [string, string]; win: [string, string] };
const BEATS: Beat[] = [
  { id: 'first', surges: [{ H: 1.6, speed: 5.5, width: 16, great: false, delay: 0 }],
    intro: ['The sea is coming up the river.', 'Drag against the wave, towards the sea, to break it.'], win: ['It broke.', 'They have never seen water turn back.'] },
  { id: 'pair', surges: [{ H: 1.8, speed: 6.5, width: 16, great: false, delay: 0 }, { H: 1.7, speed: 6.5, width: 16, great: false, delay: 3.2 }],
    intro: ['Two more, close together.', 'Break the first, then the second.'], win: ['Both gone.', 'Look at them.'] },
  { id: 'fisher', surges: [{ H: 2.0, speed: 7.5, width: 18, great: false, delay: 0 }],
    intro: ['Oru is still at the river.', 'Faster this time. Do not let it reach him.'], win: ['Oru runs for the camp.', 'Laughing, somehow.'] },
  { id: 'great', surges: [{ H: 3.4, speed: 5.0, width: 26, great: true, delay: 0 }],
    intro: ['The great wave.', 'Too big to push back. Circle the water to turn it.'], win: ['The river turned.', 'They saw it. They will remember.'] },
];

export function makeFlood(rm: RM, camera: THREE.PerspectiveCamera, hooks: Hooks) {
  const { sea, band, scene } = rm;
  let beat = -1, beatT = 0, phase: 'arrive' | 'wait' | 'play' | 'won' | 'flood' | 'rewind' | 'done' = 'arrive', phaseT = 0;
  let surges: Surge[] = [];
  let floodLevel = 0, fails = 0, playSecs = 0, waves = 0, whirl = 0; const whirlAt = new THREE.Vector3();
  const refuge = new THREE.Vector3(CAMP.x + 22, 0, CAMP.z - 20);
  const oru = new THREE.Vector3(RIVER(10) + 11, 0, 10);

  // spray where a surge breaks
  const SPR = 500; const sp = new Float32Array(SPR * 3), sv = new Float32Array(SPR * 3), sl = new Float32Array(SPR);
  const sprayGeo = new THREE.BufferGeometry(); sprayGeo.setAttribute('position', new THREE.BufferAttribute(sp, 3));
  const spray = new THREE.Points(sprayGeo, new THREE.PointsMaterial({ color: 0xdfe8ea, size: 0.35, transparent: true, opacity: 0.8, depthWrite: false, map: dotTex() }));
  spray.frustumCulled = false; scene.add(spray); let sprayN = 0;
  function burst(x: number, z: number, n: number, up: number) {
    for (let i = 0; i < n; i++) { const k = sprayN++ % SPR; sp.set([x + (Math.random() - 0.5) * 14, 0.5, z + (Math.random() - 0.5) * 3], k * 3);
      sv.set([(Math.random() - 0.5) * 3, up * (0.5 + Math.random()), (Math.random() - 0.2) * 3], k * 3); sl[k] = 1.2 + Math.random(); }
  }

  // a marker so the player can see the wave's face from far: foam line follows the front (drawn by the water shader
  // from the height; we add a faint ring under the great wave to show where to circle)
  const ringM = new THREE.MeshBasicMaterial({ color: 0xbfe9e4, transparent: true, opacity: 0, depthWrite: false });
  const ring = new THREE.Mesh(new THREE.RingGeometry(9, 10.2, 64).rotateX(-Math.PI / 2), ringM); scene.add(ring);

  // The bore: a visible wall of churning water riding on the simulated sea, one mesh per live surge.
  const AX = 44, AL = 14;
  const boreMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uTime: rm.shared.uTime },
    vertexShader: `attribute float aFoam; attribute float aEdge; varying float vFoam; varying float vEdge; varying vec3 vW; varying vec3 vN;
      void main(){ vFoam = aFoam; vEdge = aEdge; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform float uTime; varying float vFoam; varying float vEdge; varying vec3 vW; varying vec3 vN;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      void main(){
        vec2 q = vW.xz * 0.9 + vec2(0.0, uTime * 2.5);
        float tex = n(q) * 0.55 + n(q * 2.7 + 3.1) * 0.3 + n(q * 7.0 - uTime) * 0.15;
        float foam = smoothstep(0.35, 0.75, vFoam * (0.6 + tex * 0.8));
        vec3 N = normalize(vN); vec3 L = normalize(vec3(0.55, 0.35, 0.8));
        float lit = 0.35 + 0.65 * max(dot(N, L), 0.0);
        float streak = smoothstep(0.55, 0.9, n(vec2(vW.x * 1.6, vW.y * 0.25 + uTime * 0.6))) * smoothstep(0.2, 0.8, abs(N.z));
        vec3 water = mix(vec3(0.015, 0.06, 0.07), vec3(0.08, 0.26, 0.25), clamp(vW.y * 0.35, 0.0, 1.0)) * (0.7 + lit * 0.6);
        water += vec3(0.5, 0.6, 0.6) * streak * 0.25;
        vec3 col = mix(water, vec3(0.86, 0.9, 0.9) * (0.75 + lit * 0.35), foam);
        float a = vEdge * mix(0.8, 0.98, foam);
        gl_FragColor = vec4(col, a);
      }` });
  const bores: { mesh: THREE.Mesh; geo: THREE.BufferGeometry }[] = [];
  for (let k = 0; k < 2; k++) {
    const geo = new THREE.PlaneGeometry(1, 1, AX - 1, AL - 1);
    geo.setAttribute('aFoam', new THREE.BufferAttribute(new Float32Array(AX * AL), 1));
    geo.setAttribute('aEdge', new THREE.BufferAttribute(new Float32Array(AX * AL), 1));
    const mesh = new THREE.Mesh(geo, boreMat); mesh.frustumCulled = false; mesh.visible = false; mesh.renderOrder = 2; scene.add(mesh); bores.push({ mesh, geo });
  }
  function drawBore(b: { mesh: THREE.Mesh; geo: THREE.BufferGeometry }, sg: Surge, t: number) {
    const pos = b.geo.attributes.position as THREE.BufferAttribute, foam = b.geo.attributes.aFoam as THREE.BufferAttribute, edge = b.geo.attributes.aEdge as THREE.BufferAttribute;
    const L = 5 + sg.H;
    for (let j = 0; j < AL; j++) {
      const v = j / (AL - 1); const dz = -L * 0.9 + v * L * 3.2;        // from just ahead of the face to the long back
      const z = sg.z + dz;
      const along = dz < 0 ? Math.exp(-(dz * dz) / (L * L * 0.6)) : Math.exp(-dz / (L * 2.2));
      for (let i = 0; i < AX; i++) {
        const u = i / (AX - 1) * 2 - 1; const x = RIVER(z) + u * sg.width * 1.5;
        const across = Math.exp(-((x - RIVER(z)) ** 2) / (sg.width * sg.width));
        const wob = Math.sin(x * 0.7 + t * 3) * 0.12 + Math.sin(x * 1.9 - t * 5) * 0.06;
        const y = 0.1 + sg.H * 1.5 * across * along * (1 + wob) + sea.height(x, z) * 0.3;
        const k = j * AX + i; pos.setXYZ(k, x, Math.max(y, groundHeight(x, z) - 0.3), z);
        // foam lives on the crest and the toe of the face; the face itself is dark, steep water with streaks
        const crest = Math.exp(-((dz - L * 0.1) ** 2) / (L * L * 0.05)), toe = Math.exp(-((dz + L * 0.8) ** 2) / (L * L * 0.02)) * 0.7, back = Math.exp(-dz / (L * 0.6)) * 0.35 * (dz > 0 ? 1 : 0);
        foam.setX(k, Math.min(1, (crest + toe + back) * Math.min(1, sg.H / 1.1)));
        edge.setX(k, Math.min(1, (1 - Math.abs(u)) * 3) * Math.min(1, v * 6) * Math.min(1, (1 - v) * 3) * Math.min(1, across * 4));
      }
    }
    pos.needsUpdate = true; foam.needsUpdate = true; edge.needsUpdate = true; b.geo.computeVertexNormals();
  }

  function startBeat(i: number) {
    beat = i; beatT = 0; phase = 'wait'; phaseT = 0;
    const b = BEATS[i];
    surges = b.surges.map((s) => ({ ...s, z: MOUTH_Z, H0: s.H, broken: 0, hit: 0 }));
    hooks.say(b.intro[0], b.intro[1], 5);
    band.pin(0, b.id === 'fisher' ? oru.clone().setY(groundHeight(oru.x, oru.z)) : null);
    band.setMood('alarm', new THREE.Vector3(RIVER(MOUTH_Z), 0, MOUTH_Z));
    hooks.sfx('thunder');
  }

  // ---- ghost finger: shows the stroke when the player hesitates (straight up-river, or a circle for the great wave)
  const ghost = document.createElement('div');
  ghost.style.cssText = 'position:fixed;left:0;top:0;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:50%;pointer-events:none;opacity:0;transition:opacity .4s;background:radial-gradient(circle,rgba(244,241,234,.95) 0,rgba(63,184,175,.55) 45%,rgba(63,184,175,0) 70%);box-shadow:0 0 22px 6px rgba(63,184,175,.35);z-index:5';
  document.body.appendChild(ghost);
  let idle = 0;
  const proj = new THREE.Vector3();
  function ghostUpdate(dt: number) {
    idle += dt;
    const sg = surges.find((q) => !q.broken && beatT > 2.2 + q.delay);
    const show = phase === 'play' && sg && idle > (beat <= 0 && fails === 0 ? 1.2 : 2.6);
    ghost.style.opacity = show ? '1' : '0';
    if (!show || !sg) return;
    const k = (beatT * 0.8) % 1;
    if (sg.great) { const a = k * Math.PI * 2; proj.set(RIVER(sg.z + 2) + Math.cos(a) * 8, 0.5, sg.z + 2 + Math.sin(a) * 8); }
    else { const z = sg.z - 9 + k * 18; proj.set(RIVER(z), 0.5, z); }
    proj.project(camera);
    ghost.style.transform = `translate(${(proj.x + 1) / 2 * innerWidth}px, ${(1 - proj.y) / 2 * innerHeight}px) scale(${1 - k * 0.3})`;
  }

  // ---- input (from main.ts, in world metres on the water plane)
  let last: THREE.Vector3 | null = null; let lastMs = 0; let ang = 0, angT = 0; const pts: THREE.Vector3[] = [];
  function down(p: THREE.Vector3 | null) { last = p; lastMs = performance.now(); ang = 0; angT = 0; pts.length = 0; }
  function move(p: THREE.Vector3 | null) {
    if (!p || !last || phase === 'rewind' || phase === 'flood') { last = p; return; }
    const now = performance.now(), dt = Math.max(8, now - lastMs) / 1000; const d = p.distanceTo(last); if (d < 0.6) return;
    const power = Math.min(1, (d / dt) / 60) * 0.85 + 0.15;
    sea.bend(last.x, last.z, p.x, p.z, power); hooks.sfx('swish', power); idle = 0;
    // a stroke over a wave's face pushes it back: most when it runs towards the sea (+z), a little in any direction
    const mx = (p.x + last.x) / 2, mz = (p.z + last.z) / 2, dirz = (p.z - last.z) / d;
    for (const sg of surges) if (!sg.broken && mz > sg.z - 10 && mz < sg.z + 7 && Math.abs(mx - RIVER(mz)) < sg.width * 1.3) sg.hit += power * (0.25 + 0.75 * Math.max(0, dirz)) * Math.min(1, d / 3);
    // circling: sum the turning of the stroke; a full turn near the great wave makes a whirl
    pts.push(p.clone()); if (pts.length > 40) pts.shift();
    if (pts.length > 3) {
      const a = pts[pts.length - 3], b = pts[pts.length - 2], c = pts[pts.length - 1];
      const t1 = Math.atan2(b.z - a.z, b.x - a.x), t2 = Math.atan2(c.z - b.z, c.x - b.x);
      ang += Math.atan2(Math.sin(t2 - t1), Math.cos(t2 - t1)); angT = 1.6;
      if (Math.abs(ang) > Math.PI * 1.4) {
        const cx = pts.reduce((s, q) => s + q.x, 0) / pts.length, cz = pts.reduce((s, q) => s + q.z, 0) / pts.length;
        whirlAt.set(cx, 0, cz); whirl = 3.2 * Math.sign(ang); ang = 0; pts.length = 0; hooks.sfx('stone');
      }
    }
    last = p; lastMs = now;
  }
  function up() { last = null; }

  // ---- the surge in the water: a moving ridge across the river, written into the height field
  function writeSurge(s: Surge) {
    const xr = RIVER(s.z); const L = 5 + s.H;
    const i0 = Math.max(1, Math.floor((xr - s.width * 1.4) / CELL + N / 2)), i1 = Math.min(N - 2, Math.ceil((xr + s.width * 1.4) / CELL + N / 2));
    const j0 = Math.max(1, Math.floor((s.z - L * 2.5) / CELL + N / 2)), j1 = Math.min(N - 2, Math.ceil((s.z + L * 4) / CELL + N / 2));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = (i - N / 2) * CELL, z = (j - N / 2) * CELL;
      const dz = z - s.z; const across = Math.exp(-((x - RIVER(z)) ** 2) / (s.width * s.width));
      const along = dz < 0 ? Math.exp(-(dz * dz) / (L * L * 0.6)) : Math.exp(-dz / (L * 2.2)); // steep face, long back
      const target = s.H * across * along; const k = j * N + i;
      if (target > 0.05) { sea.h[k] += (target - sea.h[k]) * 0.35; sea.hp[k] = sea.h[k]; sea.v[k] += (-s.speed * 0.6 * across * along - sea.v[k]) * 0.1; }
    }
  }
  function update(dt: number) {
    phaseT += dt; beatT += dt; if (beat >= 0 && phase !== 'done') playSecs += dt;
    if (angT > 0 && (angT -= dt) <= 0) ang = 0;
    if (phase === 'arrive') {
      if (phaseT > 0.5 && phaseT - dt <= 0.5) hooks.say('Veyra. Year 0.', 'The first people. They have never seen the sea rise.', 3.4);
      if (phaseT > 4 && phaseT - dt <= 4) {
        // their own invention, straight from the World Clock: name and words are theirs
        const w = rm.works.find((x) => x.need === 'tower') || rm.works[0];
        if (w) hooks.say('They built this themselves.', `"${w.said.replace(/(\d+)\.0\b/g, '$1')}", in their own words. Nobody taught them.`, 3.8);
      }
      if (phaseT > 8.5) startBeat(Number(new URLSearchParams(location.search).get('beat') || 0));
    } else if (phase === 'wait' || phase === 'play') {
      if (phaseT > 2.2) phase = 'play';
      if (phase === 'play') {
        let alive = 0;
        for (const s of surges) {
          if (s.broken) continue;
          if (beatT < 2.2 + s.delay) continue; alive++;
          s.z -= s.speed * dt * (s.great ? 1 : Math.max(0.55, s.H / s.H0));
          let loss = s.hit * 0.075 / dt / Math.max(1, s.H0 / 1.6) * (s.great ? 0.12 : 1); s.hit = 0;
          if (whirl !== 0 && s.great && Math.hypot(whirlAt.x - RIVER(s.z), whirlAt.z - s.z) < 26) loss += 0.55;
          s.H = Math.max(0, s.H - loss * dt);
          writeSurge(s);
          if (s.H < 0.45) { s.broken = 1; waves++; navigator.vibrate?.(s.great ? [60, 40, 120] : 50); burst(RIVER(s.z), s.z, s.great ? 400 : 160, s.great ? 9 : 6); hooks.sfx('catch'); }
          else if (s.z < CAMP_LINE && s.H > SAFE_H) { flood(); return; }
          else if (s.z < CAMP_LINE - 30) s.broken = 1;  // spent itself upstream, harmlessly low
          if (BEATS[beat].id === 'fisher' && s.z < oru.z + 4 && s.H > SAFE_H * 1.4) { flood('Oru is swept off the bank.'); return; }
        }
        if (alive === 0 && surges.every((s) => s.broken)) {
          phase = 'won'; phaseT = 0; hooks.say(...BEATS[beat].win, 3.5); band.setMood('cheer'); hooks.sfx('rescue');
          if (BEATS[beat].id === 'fisher') { band.pin(0, null); }
        }
      }
    } else if (phase === 'won') {
      if (phaseT > 1.5 && band.mood === 'cheer' && beat < BEATS.length - 1) band.setMood('calm');
      if (phaseT > 4.2) { if (beat < BEATS.length - 1) startBeat(beat + 1); else { phase = 'done'; phaseT = 0; band.setMood('cheer'); hooks.end({ waves, rewinds: fails, secs: playSecs }); } }
    } else if (phase === 'flood') {
      floodLevel = Math.min(2.2, floodLevel + dt * 1.6);
      if (phaseT > 2.4) { phase = 'rewind'; phaseT = 0; hooks.sfx('reverse'); }
    } else if (phase === 'rewind') {
      floodLevel = Math.max(0, floodLevel - dt * 1.8); rm.shared.uRewind.value = Math.min(1, phaseT * 1.5) * (phaseT < 1.6 ? 1 : Math.max(0, 1 - (phaseT - 1.6) * 2));
      for (let k = 0; k < N * N; k++) { sea.h[k] *= 0.9; sea.hp[k] *= 0.9; sea.u[k] *= 0.9; sea.v[k] *= 0.9; }
      if (phaseT > 2.2) { rm.shared.uRewind.value = 0; band.setMood('calm'); startBeat(beat);
        hooks.say('Again.', fails > 1 ? (BEATS[beat].surges[0].great ? 'Draw circles right over the wave, again and again.' : 'Drag up the river, against it, many times. Fast strokes push harder.') : 'Break it before it reaches the camp.', 3.5); }
    }
    if (whirl !== 0) {   // the whirl: a spinning current that drinks the wave
      const s = Math.sign(whirl); whirl -= dt * s; if (Math.abs(whirl) < 0.05) whirl = 0;
      for (let a = 0; a < 6.28; a += 0.7) { const r = 7; const x0 = whirlAt.x + Math.cos(a) * r, z0 = whirlAt.z + Math.sin(a) * r, x1 = whirlAt.x + Math.cos(a + 0.7 * s) * r, z1 = whirlAt.z + Math.sin(a + 0.7 * s) * r; sea.bend(x0, z0, x1, z1, 0.25); }
    }
    let bi = 0;
    for (const sg of surges) {
      const live = !sg.broken && (phase === 'play' || phase === 'flood') && beatT > 2.2 + sg.delay && sg.H > 0.3;
      if (live && bi < bores.length) { drawBore(bores[bi], sg, rm.shared.uTime.value); bores[bi].mesh.visible = true; bi++;
        if (Math.random() < sg.H * dt * 18) burst(RIVER(sg.z) + (Math.random() - 0.5) * sg.width, sg.z - 1, 2, 1.5 + sg.H); }
    }
    for (; bi < bores.length; bi++) bores[bi].mesh.visible = false;
    const g = surges.find((s) => s.great && !s.broken && phase === 'play');
    ringM.opacity += ((g ? 0.35 + 0.2 * Math.sin(beatT * 5) : 0) - ringM.opacity) * Math.min(1, dt * 4);
    if (g) ring.position.set(RIVER(g.z), 0.6, g.z + 2);
    rm.setFlood(floodLevel); ghostUpdate(dt);
    const live = surges.filter((q) => !q.broken && beatT > 2.2 + q.delay && (phase === 'play' || phase === 'flood'));
    const danger = live.reduce((m, q) => Math.max(m, Math.min(1, q.H / 2.5) * (0.4 + 0.6 * THREE.MathUtils.clamp(1 - (q.z - CAMP_LINE) / 60, 0, 1))), 0) + (phase === 'flood' ? 0.8 : 0);
    hooks.audio?.year0Update(Math.min(1, danger), live.length === 0);
    // spray
    for (let k = 0; k < SPR; k++) { if (sl[k] <= 0) { sp[k * 3 + 1] = -50; continue; } sl[k] -= dt; sv[k * 3 + 1] -= 9.8 * dt; sp[k * 3] += sv[k * 3] * dt; sp[k * 3 + 1] += sv[k * 3 + 1] * dt; sp[k * 3 + 2] += sv[k * 3 + 2] * dt; }
    sprayGeo.attributes.position.needsUpdate = true;
  }

  function flood(why = 'The camp is lost.') {
    phase = 'flood'; phaseT = 0; fails++; navigator.vibrate?.([30, 50, 30, 50, 200]); waves -= surges.filter((q) => q.broken).length; hooks.say(why, '', 2.4); hooks.sfx('miss'); band.setMood('flee', undefined, refuge);
  }

  // ---- camera: high over the camp, looking down the river to the sea; leans towards the live surge
  const camPos = new THREE.Vector3(CAMP.x - 8, 32, CAMP.z - 32), look = new THREE.Vector3(4, 0, 22);
  function cameraUpdate(dt: number, time: number) {
    let want: THREE.Vector3, at: THREE.Vector3;
    if (phase === 'arrive') {
      // in from the sea, down past the people's own tower, then up to the river view
      const T = new THREE.Vector3(CAMP.x + 13, 7, CAMP.z + 9);
      const a = THREE.MathUtils.smoothstep(phaseT, 0, 4.2), b = THREE.MathUtils.smoothstep(phaseT, 4.6, 8.5);
      want = new THREE.Vector3().lerpVectors(new THREE.Vector3(30, 22, 70), new THREE.Vector3(CAMP.x + 2, 8, CAMP.z + 30), a).lerp(new THREE.Vector3(CAMP.x - 8, 32, CAMP.z - 32), b);
      at = new THREE.Vector3().lerpVectors(new THREE.Vector3(CAMP.x, 2, CAMP.z), T, a).lerp(new THREE.Vector3(4, 0, 20), b);
    }
    else if (phase === 'done') { want = new THREE.Vector3(CAMP.x - 14, 7, CAMP.z + 12); at = new THREE.Vector3(CAMP.x, 2.5, CAMP.z); }
    else {
      const s = surges.find((q) => !q.broken && beatT > 2.2 + q.delay);
      const fz = s ? s.z : 30;
      const lowK = THREE.MathUtils.clamp(fz / 62, 0, 1);
      want = new THREE.Vector3(CAMP.x - 10 + (RIVER(fz) - 4) * 0.3, 19 + lowK * 13 + (s ? s.H * 1.5 : 0), Math.min(CAMP.z - 26, fz - 44 + (1 - lowK) * 8));
      at = new THREE.Vector3(THREE.MathUtils.lerp(RIVER(fz), CAMP.x, 0.4), 0, Math.max(8, fz - 10));
    }
    camPos.lerp(want, Math.min(1, dt * 1.2)); look.lerp(at, Math.min(1, dt * 1.6));
    camera.position.copy(camPos).add(new THREE.Vector3(Math.sin(time * 0.5) * 0.2, Math.sin(time * 0.7) * 0.15, 0));
    if (phase === 'flood') camera.position.y += Math.sin(time * 30) * 0.15;
    camera.lookAt(look);
  }

  (window as any).__flood = () => ({ phase, beat, surges: surges.map((s) => ({ z: +s.z.toFixed(1), H: +s.H.toFixed(2), broken: s.broken })), fails, whirl: +whirl.toFixed(2), ang: +ang.toFixed(2), x: (z: number) => RIVER(z) });
  return { update, cameraUpdate, down, move, up, get phase() { return phase; }, get beat() { return beat; }, oru, groundHeight };
}

function dotTex() {
  const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d')!;
  const r = g.createRadialGradient(16, 16, 0, 16, 16, 16); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 32, 32); return new THREE.CanvasTexture(c);
}
