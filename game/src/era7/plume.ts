import * as THREE from 'three';

// The launch's fire and smoke, all game-side:
//  - Smoke: up to N soft billboards (4 procedural puffs in one atlas), sorted back to front each frame and LIT: the puff's
//    own density gradient gives it a normal, so the exhaust light (a point at the nozzle) rakes across the billows and
//    the near side glows orange while the far side falls into the dusk-blue sky light. Fresh exhaust carries its own heat.
//  - Flame: nested additive cones (white-hot core, yellow body, orange sheath) with scrolling turbulence, and two glow
//    cards that stand in for the bloom a camera sees round something this bright.
// Radiance is set in scene units by the caller (emit = 2^-EV of the scene base exposure), so the meter really
// stops down when the engines light, the way a camera does.

function puffAtlas(): THREE.DataTexture {
  const S = 128, N = 256, data = new Uint8Array(N * N * 4);
  let seed = 11; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const G = 16, grads: number[][] = [];
  const vn = (gx: number[], x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j; const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
    const h = (a: number, b: number) => gx[((a & (G - 1)) * G + (b & (G - 1)))]; return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v; };
  for (let k = 0; k < 4; k++) { const g: number[] = []; for (let i = 0; i < G * G; i++) g.push(rnd()); grads.push(g); }
  for (let cell = 0; cell < 4; cell++) {
    const ox = (cell % 2) * S, oy = Math.floor(cell / 2) * S, g = grads[cell];
    // several overlapping blobs per puff: a cauliflower outline, not a disc
    const blobs: number[][] = [[0, 0, 0.62]]; for (let b = 0; b < 6; b++) { const a = rnd() * 6.283, r = 0.25 + rnd() * 0.18; blobs.push([Math.cos(a) * r, Math.sin(a) * r, 0.26 + rnd() * 0.16]); }
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const u = (x + 0.5) / S * 2 - 1, v = (y + 0.5) / S * 2 - 1; let d = 0;
      for (const [bx, by, br] of blobs) { const q = ((u - bx) ** 2 + (v - by) ** 2) / (br * br); d = Math.max(d, Math.max(0, 1 - q) ** 1.6); }
      let n = 0, a = 0.5, f = 3; for (let o = 0; o < 5; o++) { n += a * vn(g, u * f + 7 * cell, v * f + 3 * cell); a *= 0.5; f *= 2.03; }
      const edge = Math.max(0, 1 - Math.hypot(u, v) * 1.02);
      let dens = d * (0.35 + 1.1 * n) - 0.05; dens = Math.pow(Math.max(0, Math.min(1, dens * 1.25)), 1.35) * Math.min(1, edge * 3);
      const i = ((oy + y) * N + ox + x) * 4; data[i] = Math.round(dens * 255); data[i + 1] = Math.round(n * 255); data[i + 2] = 0; data[i + 3] = 255;
    }
  }
  const t = new THREE.DataTexture(data, N, N, THREE.RGBAFormat); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; t.colorSpace = THREE.NoColorSpace;
  return t;
}

export interface Puff { p: THREE.Vector3; v: THREE.Vector3; age: number; life: number; s0: number; s1: number; rot: number; spin: number; a: number; alb: number; heat: number; cool: number; cell: number; drag: number; rise: number; on: boolean }

export class Smoke {
  mesh: THREE.Mesh; puffs: Puff[] = []; private geo: THREE.InstancedBufferGeometry; private aPos: THREE.InstancedBufferAttribute; private aA: THREE.InstancedBufferAttribute; private aB: THREE.InstancedBufferAttribute;
  u: Record<string, THREE.IUniform>; private next = 0; private order: number[] = []; private depth: Float32Array;
  constructor(public N = 640) {
    const g = new THREE.InstancedBufferGeometry(); const q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.getAttribute('position')); g.setAttribute('uv', q.getAttribute('uv'));
    this.aPos = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3); this.aA = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); this.aB = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4);
    for (const a of [this.aPos, this.aA, this.aB]) a.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('iPos', this.aPos); g.setAttribute('iA', this.aA); g.setAttribute('iB', this.aB); g.instanceCount = 0; this.geo = g; this.depth = new Float32Array(N);
    for (let i = 0; i < N; i++) this.puffs.push({ p: new THREE.Vector3(), v: new THREE.Vector3(), age: 0, life: 1, s0: 1, s1: 1, rot: 0, spin: 0, a: 1, alb: 0.5, heat: 0, cool: 1, cell: 0, drag: 0.5, rise: 0, on: false });
    this.u = { tPuff: { value: puffAtlas() }, uLP: { value: new THREE.Vector3() }, uLI: { value: 0 }, uLC: { value: new THREE.Color(1, 0.52, 0.22) }, uAmb: { value: new THREE.Color(0.5, 0.5, 0.6) },
      uPad: { value: new THREE.Vector3() }, uFlood: { value: 0 }, uEmit: { value: 1 }, uFogC: { value: new THREE.Color() }, uFogD: { value: 0 } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: /* glsl */ `attribute vec3 iPos; attribute vec4 iA; attribute vec4 iB; uniform vec3 uLP, uPad; uniform float uFlood;
        varying vec2 vUv; varying vec4 vA; varying vec4 vB; varying vec3 vL; varying float vD2, vFl, vDist;
        void main(){ vec4 mv = viewMatrix * vec4(iPos, 1.0); float c = cos(iA.y), s = sin(iA.y);
          vec2 p = position.xy; mv.xy += vec2(c * p.x - s * p.y, s * p.x + c * p.y) * iA.x; gl_Position = projectionMatrix * mv;
          float cell = iA.w; vUv = (uv + vec2(mod(cell, 2.0), floor(cell / 2.0))) * 0.5; vA = iA; vB = iB;
          vec3 lv = (viewMatrix * vec4(uLP, 1.0)).xyz - mv.xyz; vD2 = dot(lv, lv); lv /= sqrt(vD2);
          vL = vec3(c * lv.x + s * lv.y, -s * lv.x + c * lv.y, lv.z);   // into the card's own (rotated) frame
          float dp = distance(iPos, uPad); vFl = uFlood * (1.0 - smoothstep(40.0, 140.0, dp)) * (0.55 + 0.45 * smoothstep(0.0, 40.0, iPos.y - uPad.y)); vDist = -mv.z; }`,
      fragmentShader: /* glsl */ `uniform sampler2D tPuff; uniform vec3 uLC, uAmb, uFogC; uniform float uLI, uEmit, uFogD; varying vec2 vUv; varying vec4 vA; varying vec4 vB; varying vec3 vL; varying float vD2, vFl, vDist;
        void main(){ vec2 e = vec2(1.0 / 256.0, 0.0) * 2.0; vec4 t = texture2D(tPuff, vUv); float d = t.r; if (d < 0.004) discard;
          float gx = texture2D(tPuff, vUv + e.xy).r - texture2D(tPuff, vUv - e.xy).r, gy = texture2D(tPuff, vUv + e.yx).r - texture2D(tPuff, vUv - e.yx).r;
          vec3 n = normalize(vec3(-gx * 5.0, -gy * 5.0, 0.55));
          float wrap = max(0.0, dot(n, vL) * 0.5 + 0.5);
          float back = clamp(-vL.z, 0.0, 1.0); wrap = mix(wrap, wrap * exp(-d * 1.5) + 0.1 * exp(-d * 2.0), back);   // light from behind: only the thin rims glow
          float alb = vB.x, heat = vB.y;
          vec3 E = uAmb * (0.75 + 0.25 * n.y) + uLC * uLI / max(vD2, 25.0) * wrap * wrap + vec3(1.0, 0.95, 0.85) * vFl * (0.5 + 0.5 * n.z);
          vec3 col = alb / 3.14159 * E * (0.82 + 0.36 * t.g);
          col += vec3(1.0, 0.38, 0.08) * heat * heat * uEmit * (0.4 + 0.6 * d) * (0.6 + 0.8 * t.g);
          float f = 1.0 - exp(-uFogD * vDist); col = mix(col, uFogC, f);
          float a = clamp(d * vA.z, 0.0, 1.0); gl_FragColor = vec4(col * a, a); }` });
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 3;
  }
  emit(o: Partial<Puff> & { p: THREE.Vector3 }) {
    // reuse the next slot (oldest first when the pool is full)
    let k = -1; for (let n = 0; n < this.N; n++) { const i = (this.next + n) % this.N; if (!this.puffs[i].on) { k = i; break; } }
    if (k < 0) { let best = 0, ba = -1; for (let i = 0; i < this.N; i++) { const q = this.puffs[i]; const r = q.age / q.life; if (r > ba) { ba = r; best = i; } } k = best; }
    this.next = (k + 1) % this.N; const P = this.puffs[k];
    P.p.copy(o.p); P.v.copy(o.v ?? new THREE.Vector3()); P.age = 0; P.life = o.life ?? 8; P.s0 = o.s0 ?? 2; P.s1 = o.s1 ?? 12; P.rot = Math.random() * 6.283; P.spin = (Math.random() - 0.5) * 0.3;
    P.a = o.a ?? 0.9; P.alb = o.alb ?? 0.6; P.heat = o.heat ?? 0; P.cool = o.cool ?? 1.5; P.cell = Math.floor(Math.random() * 4); P.drag = o.drag ?? 0.6; P.rise = o.rise ?? 1.0; P.on = true;
    return P;
  }
  clear() { for (const p of this.puffs) p.on = false; }
  update(dt: number, cam: THREE.Camera, groundY: number) {
    const live: number[] = []; const vm = cam.matrixWorldInverse;
    for (let i = 0; i < this.N; i++) { const P = this.puffs[i]; if (!P.on) continue;
      if (dt > 0) { P.age += dt; if (P.age > P.life) { P.on = false; continue; }
        P.v.multiplyScalar(Math.exp(-P.drag * dt)); P.v.y += P.rise * dt; P.p.addScaledVector(P.v, dt); P.rot += P.spin * dt; P.heat *= Math.exp(-dt * P.cool);
        const s = this.size(P); if (P.p.y < groundY + s * 0.32) { P.p.y = groundY + s * 0.32; if (P.v.y < 0) P.v.y *= -0.1; } }
      const z = P.p.x * vm.elements[2] + P.p.y * vm.elements[6] + P.p.z * vm.elements[10] + vm.elements[14]; this.depth[i] = z; live.push(i); }
    live.sort((a, b) => this.depth[a] - this.depth[b]);   // most negative view z (farthest) first
    const pos = this.aPos.array as Float32Array, A = this.aA.array as Float32Array, B = this.aB.array as Float32Array;
    live.forEach((i, n) => { const P = this.puffs[i]; const r = P.age / P.life;
      const fade = Math.min(1, P.age / 0.35) * (1 - THREE.MathUtils.smoothstep(r, 0.55, 1));
      pos[n * 3] = P.p.x; pos[n * 3 + 1] = P.p.y; pos[n * 3 + 2] = P.p.z;
      A[n * 4] = this.size(P); A[n * 4 + 1] = P.rot; A[n * 4 + 2] = P.a * fade; A[n * 4 + 3] = P.cell;
      B[n * 4] = P.alb; B[n * 4 + 1] = P.heat; });
    this.geo.instanceCount = live.length; this.aPos.needsUpdate = this.aA.needsUpdate = this.aB.needsUpdate = true; this.order = live;
  }
  private size(P: Puff) { const r = Math.min(1, P.age / P.life); return P.s0 + (P.s1 - P.s0) * (1 - Math.pow(1 - r, 2.2)); }
  get count() { return this.order.length; }
}

/** the engines' flame: nested additive cones hanging from the nozzle plane (local y = 0, pointing -y) plus glow cards */
export class Flame {
  group = new THREE.Group(); u = { uT: { value: 0 }, uK: { value: 0 }, uLen: { value: 1 }, uFlick: { value: 0 }, uSick: { value: 0 } };
  private cards: THREE.Mesh[] = []; private cardMat: THREE.ShaderMaterial[] = [];
  constructor(r0 = 1.6) {
    const layer = (rTop: number, rBot: number, len: number, col: THREE.Color, fall: number, core: number, noise: number, gain: number) => {
      const g = new THREE.CylinderGeometry(rTop, rBot, len, 32, 24, true); g.translate(0, -len / 2, 0);
      const m = new THREE.ShaderMaterial({ uniforms: { ...this.u, uC: { value: col.clone().multiplyScalar(gain) }, uFall: { value: fall }, uCore: { value: core }, uNoise: { value: noise }, uL: { value: len } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
        vertexShader: /* glsl */ `uniform float uLen, uT, uNoise; varying float vV; varying vec3 vN, vP; varying vec2 vQ;
          void main(){ vec3 p = position; float v = clamp(-p.y / ${len.toFixed(2)}, 0.0, 1.0); vV = v;
            float w = 1.0 + 0.08 * sin(v * 25.0 - uT * 40.0) * v + uNoise * 0.12 * sin(atan(p.x, p.z) * 3.0 + uT * 13.0 + v * 9.0) * v; p.xz *= w; p.y *= uLen;
            vec4 mv = modelViewMatrix * vec4(p, 1.0); vP = mv.xyz; vN = normalize(normalMatrix * normal); vQ = vec2(atan(p.x, p.z), v); gl_Position = projectionMatrix * mv; }`,
        fragmentShader: /* glsl */ `uniform vec3 uC; uniform float uK, uFall, uCore, uT, uNoise, uFlick, uSick; varying float vV; varying vec3 vN, vP; varying vec2 vQ;
          float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
          float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
          void main(){ float f = abs(dot(normalize(vN), normalize(-vP))); float body = pow(f, uCore);
            float tu = n2(vec2(vQ.x * 2.0, vQ.y * 9.0 - uT * 22.0)) * 0.6 + n2(vec2(vQ.x * 5.0, vQ.y * 23.0 - uT * 41.0)) * 0.4;
            float a = body * exp(-vV * uFall) * smoothstep(0.0, 0.04, vV) * mix(1.0, 0.15 + 1.9 * tu * tu, uNoise) * (1.0 - smoothstep(0.75, 1.0, vV));
            vec3 c = uC * mix(1.0, 0.7 + 0.6 * h(vec2(floor(uT * 30.0), 1.0)), uFlick); c = mix(c, c * vec3(0.55, 1.15, 0.7), uSick);
            gl_FragColor = vec4(c * a * uK, 1.0); }` });
      const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 4; this.group.add(mesh); return mesh; };
    layer(r0 * 1.15, r0 * 2.5, 50, new THREE.Color(1.0, 0.36, 0.08), 2.0, 0.8, 1.0, 0.075);   // orange sheath
    layer(r0 * 0.95, r0 * 1.5, 28, new THREE.Color(1.0, 0.6, 0.2), 2.2, 1.3, 0.85, 0.2);   // yellow body
    layer(r0 * 0.8, r0 * 0.55, 11, new THREE.Color(1.0, 0.9, 0.72), 1.8, 2.0, 0.3, 0.9);  // white-hot core
    // glow cards: a tight hot halo at the nozzle and a wide soft one (the camera's own flare)
    for (const [s, k, c] of [[16, 0.8, new THREE.Color(1, 0.85, 0.6)], [120, 0.045, new THREE.Color(1, 0.6, 0.3)]] as [number, number, THREE.Color][]) {
      const m = new THREE.ShaderMaterial({ uniforms: { uC: { value: c }, uK: { value: 0 }, uA: { value: k } }, transparent: true, depthWrite: false, depthTest: true, blending: THREE.AdditiveBlending, fog: false,
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv * 2.0 - 1.0; vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); mv.xy += position.xy * length(modelMatrix[0].xyz); mv.z += 6.0; gl_Position = projectionMatrix * mv; }',
        fragmentShader: 'uniform vec3 uC; uniform float uK, uA; varying vec2 vUv; void main(){ float r2 = dot(vUv, vUv); if (r2 > 1.0) discard; gl_FragColor = vec4(uC * uK * uA * (exp(-r2 * 9.0) + 0.12 * exp(-r2 * 3.0) * (1.0 - r2) * (1.0 - r2)), 1.0); }' });
      const card = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m); card.scale.setScalar(s); card.position.y = -6; card.frustumCulled = false; card.renderOrder = 5; this.group.add(card); this.cards.push(card); this.cardMat.push(m);
    }
  }
  /** k: radiance scale (scene units), len: plume length factor, t: time */
  set(k: number, len: number, t: number, flick = 0, sick = 0) {
    this.u.uK.value = k; this.u.uLen.value = len; this.u.uT.value = t; this.u.uFlick.value = flick; this.u.uSick.value = sick;
    const fl = 1 + 0.08 * Math.sin(t * 61) + 0.05 * Math.sin(t * 37) + flick * (Math.random() - 0.5) * 0.9;
    for (const m of this.cardMat) m.uniforms.uK.value = k * fl; this.group.visible = k > 0;
  }
}
