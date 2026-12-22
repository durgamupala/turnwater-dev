import * as THREE from 'three';
import type { FightChapter } from './fight';

// Hit feel for "The Hollow Night" (f1): what the axe does to the Hollow, what a kill and a shatter leave in the air, how a
// blow on you lands on the screen, and the fire tearing loose when a Snatcher takes it. Listens to fight.ts's 'tw:fx'
// events and reads the fight's state (who was hit is the unit whose hitT was just zeroed); owns no gameplay.
// The Hollow are unmade people, so nothing bleeds: an axe knocks soot and a few cold motes out of them; a kill comes apart
// into rising ash flakes with cold-burning edges; a frozen one breaks into ice shards that fall, bounce once and sublimate.
// Everything runs on the fight's clock (dtReal x fight.scale), so hit-stop holds the burst at its first frame and the
// last-kill slow motion slows the ash. Phone budget: 3 draw calls (one particle pool for soot, flakes, motes and flashes in
// premultiplied alpha, which lets dark soot and additive glow share a draw; one instanced shard mesh; one swing smear),
// one point light that lives all session at 0 when idle (adding a light later would recompile every lit shader),
// N = 2560 particles + 128 shards, no allocation per frame. Particles are integrated on the GPU from their spawn state
// (drag + gravity analytic), so the CPU only writes the slots it spawns.

const N = 2560, NS = 128;
const COLD = [0.55, 0.75, 1.2], WARM = [1.0, 0.42, 0.1];
enum K { Soot = 0, Flake = 1, Mote = 2, Flash = 3 }

/** spawn record, filled then pushed (one reused object: no allocation per particle) */
const S = { x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, life: 1, s0: 0.05, s1: 0.05, drag: 1, grav: 0, r: 1, g: 1, b: 1, kind: K.Mote, spin: 0, stretch: 0, a: 1, floor: -1e4, pre: 0 };
const rnd = (a: number, b: number) => a + Math.random() * (b - a);
/** fill S (positional, so spawning allocates nothing); floor and pre keep their last values when left out */
function put(x: number, y: number, z: number, vx: number, vy: number, vz: number, life: number, s0: number, s1: number, drag: number, grav: number, r: number, g: number, b: number, kind: K, spin: number, stretch: number, a: number, floor = S.floor, pre = S.pre) {
  S.x = x; S.y = y; S.z = z; S.vx = vx; S.vy = vy; S.vz = vz; S.life = life; S.s0 = s0; S.s1 = s1; S.drag = drag; S.grav = grav; S.r = r; S.g = g; S.b = b; S.kind = kind; S.spin = spin; S.stretch = stretch; S.a = a; S.floor = floor; S.pre = pre;
}

class Pool {
  geo = new THREE.InstancedBufferGeometry(); mesh: THREE.Mesh; mat: THREE.ShaderMaterial; next = 0; death = new Float32Array(N).fill(-1); maxDeath = -1;
  private a: THREE.InstancedBufferAttribute[]; private lo = N; private hi = -1;
  constructor() {
    const q = new THREE.PlaneGeometry(1, 1); this.geo.index = q.index; this.geo.setAttribute('position', q.getAttribute('position'));
    const mk = (name: string, w: number) => { const at = new THREE.InstancedBufferAttribute(new Float32Array(N * w), w).setUsage(THREE.DynamicDrawUsage); this.geo.setAttribute(name, at); return at; };
    this.a = [mk('aP', 4), mk('aV', 4), mk('aS', 4), mk('aC', 4), mk('aX', 4)];
    for (let i = 0; i < N; i++) this.a[0].array[i * 4 + 3] = -1e6;   // never born
    this.geo.instanceCount = N;
    this.mat = new THREE.ShaderMaterial({
      uniforms: { uT: { value: 0 }, uE: { value: 1 } }, transparent: true, depthWrite: false, premultipliedAlpha: true, fog: false,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: /* glsl */ `attribute vec4 aP, aV, aS, aC, aX; uniform float uT;
        varying vec2 vUv; varying vec4 vC; varying float vX, vSeed, vTum;
        void main(){
          float age = uT - aP.w, life = aV.w;
          if (age < 0.0 || age > life) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
          float x = age / life, k = max(aS.z, 1e-3), ek = (1.0 - exp(-k * age)) / k;
          vec3 g = vec3(0.0, aS.w, 0.0), gk = g / k;
          vec3 p = aP.xyz + (aV.xyz - gk) * ek + gk * age, v = (aV.xyz - gk) * exp(-k * age) + gk;
          float s = aX.x * 6.2831853;
          // smoke and ash ride the air: a slow curl that grows with age, so nothing rises on rails
          if (aC.w < 1.5) p += vec3(sin(age * 1.7 + s), 0.5 * sin(age * 1.3 + s * 2.0), cos(age * 1.9 + s * 3.0)) * 0.14 * age;
          p.y = max(p.y, aX.y);   // ground under it (stored at spawn)
          float size = mix(aS.x, aS.y, sqrt(x));
          vec4 mv = viewMatrix * vec4(p, 1.0); vec2 c = position.xy;
          if (aX.z > 0.0) {   // streaks: stretched along their screen-space velocity, head at the particle
            vec2 vv = (viewMatrix * vec4(v, 0.0)).xy; float L = length(vv); vec2 ax = L > 1e-4 ? vv / L : vec2(1.0, 0.0), ay = vec2(-ax.y, ax.x);
            float len = size + L * aX.z; mv.xy += ax * (c.x - 0.5) * len + ay * c.y * size; vTum = 1.0;
          } else {
            float a = aX.w * age + s, cs = cos(a), sn = sin(a); vec2 r = mat2(cs, sn, -sn, cs) * c;
            vTum = aC.w > 0.5 && aC.w < 1.5 ? abs(cos(age * aX.w * 1.3 + s)) * 0.8 + 0.2 : 1.0;   // flakes tumble: they go edge-on and back
            r.x *= vTum; mv.xy += r * size;
          }
          gl_Position = projectionMatrix * mv;
          vUv = c * 2.0; vC = aC; vX = x; vSeed = aX.x;
        }`,
      fragmentShader: /* glsl */ `uniform float uE; varying vec2 vUv; varying vec4 vC; varying float vX, vSeed, vTum;
        float h2(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
        float n2(vec2 p){ vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
          return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), u.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), u.x), u.y); }
        void main(){
          vec2 q = vUv; float r2 = dot(q, q); float kind = vC.w + 0.0005; float a0 = fract(vC.w) * 10.0;
          float kd = floor(kind + 0.001);
          if (kd < 0.5) {   // soot puff: lumpy, soft, dark; fades as it thins
            float n = n2(q * 2.2 + vSeed * 31.0) * 0.65 + n2(q * 5.0 - vSeed * 17.0) * 0.35;
            float m = smoothstep(1.0, 0.15, r2 + (n - 0.5) * 0.9) * clamp(1.0 - r2, 0.0, 1.0);
            float o = a0 * m * (1.0 - vX) * (1.0 - vX) * smoothstep(0.0, 0.05, vX);
            gl_FragColor = vec4(vC.rgb * uE * o, o);
          } else if (kd < 1.5) {   // ash flake: a torn scrap, dark, its edge still burning cold and cooling
            float d = max(abs(q.x) * 0.9 + abs(q.y) * 0.35, abs(q.y)) + (n2(q * 3.5 + vSeed * 13.0) - 0.5) * 0.55;
            if (d > 0.75) discard;
            float edge = smoothstep(0.35, 0.75, d), o = 1.0 - smoothstep(0.55, 1.0, vX);
            vec3 glow = vec3(${COLD.join(', ')}) * a0 * exp(-vX * 3.2) * (0.25 + edge * 1.6) * (0.55 + 0.45 * vTum);
            gl_FragColor = vec4((vC.rgb + glow) * uE * o, o * 0.92);
          } else if (kd < 2.5) {   // mote / spark streak: emits, occludes nothing
            float m = exp(-r2 * 3.5) * clamp(1.0 - r2, 0.0, 1.0); float i = a0 * (1.0 - vX) * (1.0 - vX) * (0.7 + 0.3 * sin(vX * 40.0 + vSeed * 60.0));
            gl_FragColor = vec4(vC.rgb * uE * m * i, 0.0);
          } else {   // flash: the instant of contact
            float m = (exp(-r2 * 4.0) * 0.6 + exp(-r2 * 22.0)) * clamp(1.0 - r2, 0.0, 1.0); float i = a0 * (1.0 - vX) * (1.0 - vX) * (1.0 - vX);
            gl_FragColor = vec4(vC.rgb * uE * m * i, 0.0);
          } }`,
    });
    this.mesh = new THREE.Mesh(this.geo, this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 4;
  }
  /** push S at fight time T (the kind's strength rides in aC.w's fraction: kind + a/10, a < 10) */
  push(T: number) {
    const i = this.next; this.next = (this.next + 1) % N; const A = this.a, j = i * 4;
    const set = (at: THREE.InstancedBufferAttribute, a: number, b: number, c: number, d: number) => { const r = at.array as Float32Array; r[j] = a; r[j + 1] = b; r[j + 2] = c; r[j + 3] = d; };
    set(A[0], S.x, S.y, S.z, T - S.pre); set(A[1], S.vx, S.vy, S.vz, S.life); set(A[2], S.s0, S.s1, S.drag, S.grav);
    set(A[3], S.r, S.g, S.b, S.kind + Math.min(0.999, S.a / 10)); set(A[4], Math.random(), S.floor, S.stretch, S.spin);
    this.death[i] = T - S.pre + S.life; this.maxDeath = Math.max(this.maxDeath, this.death[i]); if (i < this.lo) this.lo = i; if (i > this.hi) this.hi = i;
  }
  flush() {
    if (this.hi < 0) return;
    for (const at of this.a) { at.clearUpdateRanges(); at.addUpdateRange(this.lo * 4, (this.hi - this.lo + 1) * 4); at.needsUpdate = true; }
    this.lo = N; this.hi = -1;
  }
  live(T: number) { let n = 0; for (let i = 0; i < N; i++) if (this.death[i] > T) n++; return n; }
}

/** one splinter of ice: an irregular double pyramid, flat-shaded so every facet catches light on its own */
function shardGeo() {
  const g = new THREE.BufferGeometry(); const top = [0.1, 1, -0.05], bot = [-0.05, -1, 0.08];
  const ring = [[0.55, 0.1, 0], [0.1, -0.15, 0.5], [-0.6, 0.05, 0.15], [-0.15, 0.2, -0.55]];
  const p: number[] = []; for (let i = 0; i < 4; i++) { const a = ring[i], b = ring[(i + 1) % 4]; p.push(...top, ...a, ...b, ...bot, ...b, ...a); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.computeVertexNormals(); return g;
}

type Tracker = { u: any; t: number; acc: number; acc2: number; bones: THREE.Object3D[][]; shatter: boolean };
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _n = new THREE.Vector3(), _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _c = new THREE.Vector3();
const bonesCache = new WeakMap<object, THREE.Object3D[][]>();
/** bone segments (parent, child) of a body: points on them sample its silhouette */
function bonesOf(root: THREE.Object3D) {
  let b = bonesCache.get(root); if (b) return b; b = [];
  root.traverse((o) => { if ((o as THREE.Bone).isBone && o.parent && (o.parent as THREE.Bone).isBone && !/finger|thumb|index|middle|ring|pinky|toe|ball|twist|ik|root/i.test(o.name)) b!.push([o.parent, o]); });
  bonesCache.set(root, b); return b;
}

export class FightFx {
  group = new THREE.Group(); T = 0; TR = 0; pool = new Pool(); manual = false;
  private shards: THREE.InstancedMesh; private sh = { p: new Float32Array(NS * 3), v: new Float32Array(NS * 3), ax: new Float32Array(NS * 3), ang: new Float32Array(NS * 2), sc: new Float32Array(NS * 3), t: new Float32Array(NS).fill(-1), life: new Float32Array(NS), bounce: new Uint8Array(NS) };
  private shNext = 0; private shLive = 0; private shU = { uE: { value: 1 }, uFlash: { value: 0 } };
  private smear: THREE.Mesh; private smU = { uT: { value: 0 }, uT0: { value: -9 }, uK: { value: 1 }, uE: { value: 1 } };
  private light = new THREE.PointLight(0xffffff, 0, 5, 2); private lightK = 0; private lightT = 0; private lightDur = 0.25; private lightCol = new THREE.Color();
  private dying: Tracker[] = []; private tear = -1; private tearAcc = 0; private trailAcc = 0;
  private edge: HTMLDivElement; private svg: SVGSVGElement; private caT = -1; private edgeT = -1; private caDir = 1; private caR!: SVGFEOffsetElement; private caB!: SVGFEOffsetElement; private canvas: HTMLCanvasElement | null = null;
  private e = 1;

  constructor(private f: FightChapter, scene: THREE.Scene) {
    this.group.add(this.pool.mesh);
    // shards: lit ice (the dusk and the flash light them), fresnel rim of cold light, a faint inner glow
    const sm = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.55, 0.7, 0.82), roughness: 0.1, metalness: 0, flatShading: true });
    sm.onBeforeCompile = (s) => { Object.assign(s.uniforms, this.shU);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uE, uFlash;').replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float fr = pow(1.0 - clamp(abs(dot(normal, normalize(vViewPosition))), 0.0, 1.0), 2.5);
        totalEmissiveRadiance += vec3(${COLD.join(', ')}) * uE * (fr * (1.1 + 2.5 * uFlash) + 0.06 + 0.5 * uFlash);`); };
    sm.customProgramCacheKey = () => 'ffx-shard';
    this.shards = new THREE.InstancedMesh(shardGeo(), sm, NS); this.shards.frustumCulled = false; this.shards.count = 0; this.shards.castShadow = false; this.shards.visible = false;
    this.group.add(this.shards);
    // swing smear: a crescent along the axe's arc (overhead to forward-low), the bright band where the head travels
    const sg = new THREE.BufferGeometry(); const P: number[] = [], I: number[] = []; const SEG = 28;
    for (let i = 0; i <= SEG; i++) { const u = i / SEG; for (const w of [-1, 1]) P.push(u, w, 0); }
    for (let i = 0; i < SEG; i++) { const a = i * 2; I.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    sg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); sg.setIndex(I);
    this.smear = new THREE.Mesh(sg, new THREE.ShaderMaterial({ uniforms: this.smU, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false, premultipliedAlpha: true,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      // the axe head's path (r 0.85 m about the shoulder, overhead to forward-low, in the body's swing plane), drawn as a
      // band that faces the camera: seen from behind, an overhead chop is a vertical blur, not a line
      vertexShader: /* glsl */ `varying vec2 vUv; void main(){ float u = position.x, w = position.y, th = radians(118.0 - 150.0 * u);
        vec3 lp = vec3(cos(th), sin(th), 0.0) * (0.85 + 0.1 * w), lt = vec3(-sin(th), cos(th), 0.0);
        vec3 wp = (modelMatrix * vec4(lp, 1.0)).xyz, wt = normalize(mat3(modelMatrix) * lt);
        vec3 side = normalize(cross(wt, normalize(cameraPosition - wp))); wp += side * w * 0.075;
        vUv = vec2(u, w); gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0); }`,
      fragmentShader: /* glsl */ `uniform float uT, uT0, uK, uE; varying vec2 vUv;
        void main(){ float L = 0.12, x = (uT - uT0) / L; if (x < 0.0 || x > 1.0) discard;
          float u = vUv.x, w = abs(vUv.y);
          float F = mix(0.3, 1.08, x), d = F - u;                                   // the head sweeps from overhead to forward-low
          if (d < 0.0 || d > 0.4) discard;
          float along = (1.0 - d / 0.4) * smoothstep(0.0, 0.06, d); along *= along;                              // dense at the head, thinning back along the path
          float band = 1.0 - smoothstep(0.15, 1.0, w);
          float o = uK * along * band * (1.0 - x * 0.6);
          // motion blur of a dark stone head and haft (occludes) with a thin cold sheen on its leading edge (emits)
          float sheen = smoothstep(0.75, 1.0, along) * (1.0 - smoothstep(0.0, 0.5, w));
          gl_FragColor = vec4(vec3(0.02, 0.02, 0.025) * uE * o * 0.45 + vec3(0.75, 0.82, 0.95) * uE * sheen * uK * 0.35, o * 0.45); }` }));
    this.smear.frustumCulled = false; this.smear.visible = false; this.smear.renderOrder = 5; this.group.add(this.smear);
    this.light.castShadow = false; this.group.add(this.light);
    scene.add(this.group);
    // the player's own pain: a thin edge pulse weighted to the side the blow came from, and a short chromatic smear
    this.edge = document.createElement('div');
    Object.assign(this.edge.style, { position: 'fixed', inset: '0', pointerEvents: 'none', zIndex: '4', opacity: '0',  });
    document.body.append(this.edge);
    this.svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); this.svg.setAttribute('width', '0'); this.svg.setAttribute('height', '0'); this.svg.style.position = 'absolute';
    this.svg.innerHTML = `<filter id="ffx-ca" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">
      <feColorMatrix in="SourceGraphic" type="matrix" values="1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0" result="r"/>
      <feOffset in="r" dx="0" dy="0" result="ro"/><feGaussianBlur in="ro" stdDeviation="2 0" result="rb"/>
      <feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0" result="g"/>
      <feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0" result="b"/>
      <feOffset in="b" dx="0" dy="0" result="bo"/><feGaussianBlur in="bo" stdDeviation="2 0" result="bb"/>
      <feComposite in="rb" in2="g" operator="arithmetic" k2="1" k3="1" result="rg"/><feComposite in="rg" in2="bb" operator="arithmetic" k2="1" k3="1"/></filter>`;
    document.body.append(this.svg);
    const offs = this.svg.querySelectorAll('feOffset'); this.caR = offs[0] as SVGFEOffsetElement; this.caB = offs[1] as SVGFEOffsetElement;
    addEventListener('tw:fx', this.onFx);
    const up = f.update.bind(f); f.update = (dt: number) => { if (this.manual && !this.stepping) return; up(dt); this.update(dt); };
  }

  private get terrain() { return (this.f as any).terrain as { heightAt(x: number, z: number): number; normalAt(x: number, z: number, out?: THREE.Vector3): THREE.Vector3 }; }
  private onFx = (ev: Event) => {
    const d = (ev as CustomEvent).detail as { id: string; x: number; y: number; z: number; n?: number; echo?: boolean };
    try {
      if (d.id === 'f_hit') this.onHit(d.n ?? 1, !!d.echo);
      else if (d.id === 'f_kill' || d.id === 'f_shatter') this.onKill(d.x, d.y, d.z, d.id === 'f_shatter');
      else if (d.id === 'f_hurt') this.onHurt();
      else if (d.id === 'f_snatch') this.onSnatch();
    } catch (e) { console.warn('fightfx', e); }
  };

  // ---------- 1. axe on a Hollow ----------
  private onHit(n: number, echo: boolean) {
    const f = this.f as any; const heavy = n > 1; let any = false;
    for (const u of f.units) { if (u.hitT !== 0) continue; any = true;
      // who swung: you, or the nearest Echo for an Echo's blow
      let hx = f.pos.x, hz = f.pos.z, hy = f.me?.root.position.y ?? u.root.position.y; let hitter = f.me?.root;
      if (echo) { let bd = 1e9; for (const ec of f.echoes) { const r = ec.unit?.root; if (!r) continue; const dd = r.position.distanceToSquared(u.root.position); if (dd < bd) { bd = dd; hx = r.position.x; hz = r.position.z; hy = r.position.y; hitter = r; } } }
      this.impact(u, hx, hy, hz, heavy, echo); if (!echo || hitter) this.swingSmear(hitter, u, heavy, echo); }
    if (!any && f.pos) { _v.set(-Math.sin(f.ctl.yaw), 0, -Math.cos(f.ctl.yaw)); this.burst(f.pos.x + _v.x * 1.5, (f.me?.root.position.y ?? 0) + 1.25, f.pos.z + _v.z * 1.5, -_v.x, -_v.z, heavy, false, 1); }
  }
  /** contact point on the body (chest, near side) and the burst */
  private impact(u: any, hx: number, hy: number, hz: number, heavy: boolean, echo: boolean) {
    const s = u.root.scale.y; const sp = u.spine as THREE.Object3D | undefined;
    if (sp) sp.getWorldPosition(_c); else _c.copy(u.root.position).setY(u.root.position.y + 1.25 * s);
    _c.y = Math.max(_c.y, u.root.position.y + 1.0 * s); void hy;
    let dx = hx - _c.x, dz = hz - _c.z; const L = Math.hypot(dx, dz) || 1; dx /= L; dz /= L;
    _c.x += dx * 0.2 * s; _c.z += dz * 0.2 * s;
    this.burst(_c.x, _c.y, _c.z, dx, dz, heavy, echo, s);
  }
  /** (dx,dz): unit vector from the struck body toward the striker */
  private burst(x: number, y: number, z: number, dx: number, dz: number, heavy: boolean, echo: boolean, s: number) {
    const T = this.T, k = heavy ? 1.45 : 1, g = this.ground(x, z);
    // blade travel at contact: away from the striker and down (an overhead chop)
    const bx = -dx * 0.5, by = -0.86, bz = -dz * 0.5;
    S.floor = g; S.pre = 0.025;
    // the instant: a small cold-white flash at the contact
    put(x, y, z, 0, 0, 0, 0.085, 0.42 * k * s, 0.6 * k * s, 1, 0, 0.85, 0.92, 1.05, K.Flash, 0, 0, heavy ? 3.2 : 2.4, S.floor, 0.0); this.pool.push(T);
    S.pre = 0.025;
    // a chop splits what it hits: soot splashes out to both sides of the cut (across the swing plane), a little back
    // toward the striker and up, the rest dragged through along the blade
    const nx = -dz, nz = dx;   // across the swing plane
    const ns = Math.round(36 * k);
    for (let i = 0; i < ns; i++) { const along = Math.random() < 0.25, sd = Math.random() < 0.5 ? -1 : 1; const sp = rnd(2.2, along ? 6 : 5.5) * (heavy ? 1.15 : 1);
      if (along) _v.set(bx, by, bz); else _v.set(nx * sd + dx * 0.35, rnd(-0.15, 0.7), nz * sd + dz * 0.35);
      _v.add(_w.set(rnd(-0.45, 0.45), rnd(-0.35, 0.45), rnd(-0.45, 0.45))).normalize().multiplyScalar(sp);
      put(x + rnd(-0.05, 0.05), y + rnd(-0.1, 0.1), z + rnd(-0.05, 0.05), _v.x, _v.y, _v.z, rnd(0.3, 0.6), rnd(0.04, 0.07) * s, rnd(0.22, 0.42) * s * k, rnd(3.2, 4.5), 0.35, 0.025, 0.027, 0.034, K.Soot, rnd(-2, 2), 0, rnd(0.4, 0.65));
      this.pool.push(T); }
    // grit: torn scraps of the body, thrown wide and falling
    for (let i = 0; i < Math.round(14 * k); i++) { const sd = Math.random() < 0.5 ? -1 : 1; _v.set(nx * sd + dx * 0.4 + bx * 0.3, rnd(0.2, 0.9), nz * sd + dz * 0.4 + bz * 0.3).add(_w.set(rnd(-0.5, 0.5), rnd(-0.3, 0.5), rnd(-0.5, 0.5))).normalize().multiplyScalar(rnd(2.5, 5.5));
      put(x, y, z, _v.x, _v.y, _v.z, rnd(0.4, 0.75), rnd(0.016, 0.032) * s, rnd(0.012, 0.025) * s, 2.2, -7, 0.02, 0.022, 0.028, K.Flake, rnd(8, 20), 0, 0.9);
      this.pool.push(T); }
    // cold motes: what light there is inside them, struck loose; fast, short streaks fanning out of the cut
    const col = echo ? WARM : COLD;
    for (let i = 0; i < Math.round(10 * k); i++) { const sd = Math.random() < 0.5 ? -1 : 1; _v.set(nx * sd + dx * 0.3 + bx * 0.4, rnd(-0.1, 0.8), nz * sd + dz * 0.3 + bz * 0.4).add(_w.set(rnd(-0.6, 0.6), rnd(-0.4, 0.5), rnd(-0.6, 0.6))).normalize().multiplyScalar(rnd(3.5, 8));
      put(x, y, z, _v.x, _v.y, _v.z, rnd(0.16, 0.34), rnd(0.014, 0.022), 0.008, 3.5, -3, col[0], col[1], col[2], K.Mote, 0, 0.03, rnd(2.4, 3.8));
      this.pool.push(T); }
    this.pulse(x, y, z, 0.8, 0.88, 1.0, heavy ? 2.8 : 1.8, 4, 0.2);
  }
  private swingSmear(hitter: THREE.Object3D | undefined, u: any, heavy: boolean, echo: boolean) {
    if (!hitter) return; const p = hitter.position; _v.set(u.root.position.x - p.x, 0, u.root.position.z - p.z); if (_v.lengthSq() < 1e-6) return; _v.normalize();
    _b.set(0, 1, 0); _a.crossVectors(_v, _b);   // x: forward, y: up, z: the arc's normal
    _m.makeBasis(_v, _b, _a); this.smear.quaternion.setFromRotationMatrix(_m);
    const right = _w.set(-_v.z, 0, _v.x);   // the axe hand's side
    this.smear.position.set(p.x, p.y + 1.42 * hitter.scale.y, p.z).addScaledVector(right, 0.2);
    this.smear.scale.setScalar(hitter.scale.y); this.smU.uT0.value = this.TR; this.smU.uK.value = (heavy ? 1.4 : 1) * (echo ? 0.6 : 1); this.smear.visible = true;
  }

  // ---------- 2/3. kill: ash; frozen kill: ice ----------
  private onKill(x: number, y: number, z: number, shatter: boolean) {
    const f = this.f as any; let u: any = null;
    for (const c of f.units) if (c.state === 'dying' && c.st === 0 && Math.abs(c.root.position.x - x) < 1e-3 && Math.abs(c.root.position.z - z) < 1e-3) { u = c; break; }
    const bones = u ? bonesOf(u.root) : [];
    if (shatter) this.shatter(u, bones, x, y, z);
    this.dying.push({ u: u ?? { root: { position: new THREE.Vector3(x, y, z), scale: new THREE.Vector3(1, 1, 1), visible: true }, st: 0, state: 'dying', fake: true }, t: 0, acc: 0, acc2: 0, bones, shatter });
    if (!shatter) { const T = this.T; // the body slumps into a puff of soot as it goes
      for (let i = 0; i < 14; i++) { this.bodyPoint(u, bones, x, y, z);
        put(_c.x, _c.y, _c.z, rnd(-0.3, 0.3), rnd(0.1, 0.5), rnd(-0.3, 0.3), rnd(0.8, 1.2), 0.12, rnd(0.35, 0.55), 2, 0.5, 0.03, 0.032, 0.038, K.Soot, rnd(-1, 1), 0, 0.32, this.ground(_c.x, _c.z), 0);
        this.pool.push(T); } }
  }
  /** a random point on the body: along a bone, a little off it */
  private bodyPoint(u: any, bones: THREE.Object3D[][], x: number, y: number, z: number) {
    if (bones.length) { const b = bones[(Math.random() * bones.length) | 0]; b[0].getWorldPosition(_a); b[1].getWorldPosition(_b); _c.lerpVectors(_a, _b, Math.random());
      const s = u.root.scale.y * 0.07; _c.x += rnd(-s, s); _c.y += rnd(-s, s); _c.z += rnd(-s, s); }
    else _c.set(x + rnd(-0.2, 0.2), y + rnd(0.1, 1.7), z + rnd(-0.2, 0.2));
    return _c;
  }
  private shatter(u: any, bones: THREE.Object3D[][], x: number, y: number, z: number) {
    const T = this.T, f = this.f as any, s = u?.root.scale.y ?? 1;
    // the blow's direction: from the striker through the body
    _n.set(x - f.pos.x, 0, z - f.pos.z); if (_n.lengthSq() < 1e-6) _n.set(1, 0, 0); _n.normalize();
    const cy = y + 1.1 * s;
    for (let i = 0; i < 44; i++) { const j = this.shNext; this.shNext = (this.shNext + 1) % NS; const sh = this.sh;
      this.bodyPoint(u, bones, x, y, z);
      _v.set(_c.x - x, (_c.y - cy) * 0.6, _c.z - z); if (_v.lengthSq() < 1e-4) _v.set(rnd(-1, 1), 0, rnd(-1, 1)); _v.normalize().multiplyScalar(rnd(1.2, 3.2)).addScaledVector(_n, rnd(1.0, 2.8)); _v.y += rnd(0.4, 1.9);
      sh.p.set([_c.x, _c.y, _c.z], j * 3); sh.v.set([_v.x, _v.y, _v.z], j * 3);
      _a.set(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).normalize(); sh.ax.set([_a.x, _a.y, _a.z], j * 3); sh.ang[j * 2] = rnd(0, 6.28); sh.ang[j * 2 + 1] = rnd(7, 20) * (Math.random() < 0.5 ? -1 : 1);
      const big = Math.random() < 0.25 ? 1.7 : 1; sh.sc.set([rnd(0.025, 0.05) * big * s, rnd(0.045, 0.11) * big * s, rnd(0.02, 0.04) * big * s], j * 3);
      sh.t[j] = 0; sh.life[j] = rnd(1.0, 1.35); sh.bounce[j] = 0; }
    // the cold flash, frost mist, glitter
    put(x, cy, z, 0, 0, 0, 0.12, 0.9 * s, 1.3 * s, 1, 0, 0.6, 0.82, 1.25, K.Flash, 0, 0, 2.6, -1e4, 0); this.pool.push(T);
    for (let i = 0; i < 70; i++) { this.bodyPoint(u, bones, x, y, z); _v.set(_c.x - x, rnd(0, 1), _c.z - z).normalize().multiplyScalar(rnd(0.8, 3.5)).addScaledVector(_n, rnd(0, 1.2));
      put(_c.x, _c.y, _c.z, _v.x, _v.y + rnd(0.3, 1.5), _v.z, rnd(0.5, 1.1), rnd(0.008, 0.016), 0.006, 2.6, -3.2, 0.75, 0.9, 1.2, K.Mote, 0, 0.012, rnd(1.4, 3), this.ground(_c.x, _c.z), 0.02); this.pool.push(T); }
    for (let i = 0; i < 16; i++) { this.bodyPoint(u, bones, x, y, z); _v.set(_c.x - x, 0.2, _c.z - z).normalize().multiplyScalar(rnd(0.5, 1.6));
      put(_c.x, _c.y, _c.z, _v.x, _v.y, _v.z, rnd(0.9, 1.3), 0.12, rnd(0.45, 0.75), 2.4, -0.15, 0.2, 0.25, 0.31, K.Soot, rnd(-1, 1), 0, 0.2, this.ground(_c.x, _c.z), 0); this.pool.push(T); }
    this.pulse(x, cy, z, 0.62, 0.8, 1.0, 9, 7, 0.32); this.shU.uFlash.value = 1;
  }

  // ---------- 4. you are hit ----------
  private onHurt() {
    const f = this.f as any; let side = 0, up = 0;
    let src: any = null; for (const u of f.units) if (u.state === 'recover' && u.st === 0) { src = u; break; }
    if (src && f.camera) { _v.copy(src.root.position).setY(src.root.position.y + 1.3).project(f.camera); side = THREE.MathUtils.clamp(_v.z > 1 ? -Math.sign(_v.x) : _v.x, -1, 1); up = _v.z > 1 ? 0 : THREE.MathUtils.clamp(_v.y, -1, 1) * 0.4; }
    // the edge: a thin, dark blood-cold rim, much heavier on the side the blow came from (no full-screen red)
    const cx = 50 + side * 55, cy = 50 - up * 50;
    this.edge.style.background = `radial-gradient(ellipse 85% 75% at ${100 - cx}% ${cy}%, rgba(0,0,0,0) 62%, rgba(70,6,4,.42) 88%, rgba(40,0,0,.7) 100%)`;
    this.edgeT = 0;
    if (!document.documentElement.classList.contains('calm')) { this.canvas ??= document.querySelector('canvas'); this.caT = 0; this.caDir = side >= 0 ? 1 : -1; if (this.canvas) this.canvas.style.filter = 'url(#ffx-ca)'; }
  }

  // ---------- 5. the fire torn away ----------
  private onSnatch() {
    this.tear = 0; this.tearAcc = 0; const f = this.f as any, p = f.ember.position;
    put(p.x, p.y + 0.05, p.z, 0, 0, 0, 0.14, 0.5, 0.8, 1, 0, WARM[0], WARM[1], WARM[2], K.Flash, 0, 0, 2.6, -1e4, 0); this.pool.push(this.T);
    this.pulse(p.x, p.y + 0.3, p.z, 1.0, 0.55, 0.22, 4, 6, 0.3);
  }

  private ground(x: number, z: number) { try { return this.terrain.heightAt(x, z) + 0.02; } catch { return -1e4; } }
  private pulse(x: number, y: number, z: number, r: number, g: number, b: number, k: number, dist: number, dur: number) {
    if (k * this.e < this.lightK * 0.5 && this.lightT < this.lightDur) return;   // a stronger pulse already running
    this.light.position.set(x, y, z); this.lightCol.setRGB(r, g, b); this.light.color.copy(this.lightCol); this.lightK = k; this.light.distance = dist; this.lightT = 0; this.lightDur = dur;
  }

  // ---------- frame ----------
  update(dtReal: number) {
    const f = this.f as any; const dt = dtReal * (f.scale ?? 1); this.T += dt; const T = this.T;
    this.e = Math.pow(2, -(f.ev?.() ?? 0)); const e = this.e;
    this.TR += dtReal; this.pool.mat.uniforms.uT.value = T; this.pool.mat.uniforms.uE.value = e; this.smU.uT.value = this.TR; this.smU.uE.value = e; this.shU.uE.value = e;
    if (this.smear.visible && this.TR - this.smU.uT0.value > 0.13) this.smear.visible = false;
    // light pulse: fast attack, quick fall
    this.lightT += dt; const lk = this.lightT < this.lightDur ? Math.pow(1 - this.lightT / this.lightDur, 2) : 0; this.light.intensity = this.hide ? 0 : this.lightK * lk * e;
    this.shU.uFlash.value = Math.max(0, this.shU.uFlash.value - dt * 5);
    // dying bodies shed ash while the fight's dissolve eats them (0.7 s; a shatter's 0.35 s sheds only a little frost)
    for (let i = this.dying.length - 1; i >= 0; i--) { const d = this.dying[i]; d.t += dt; const u = d.u, dur = d.shatter ? 0.35 : 0.7;
      if (d.t > dur || (!d.u.fake && u.state !== 'dying')) { this.dying.splice(i, 1); continue; }
      const p = u.root.position; const rate = d.shatter ? 0 : 280 * (1 - 0.5 * d.t / dur); d.acc += rate * dt; d.acc2 += (d.shatter ? 0 : 45) * dt;
      while (d.acc >= 1) { d.acc--; this.bodyPoint(u, d.bones, p.x, p.y, p.z);
        put(_c.x, _c.y, _c.z, rnd(-0.35, 0.35), rnd(0.25, 0.9), rnd(-0.35, 0.35), rnd(0.75, 1.3), rnd(0.05, 0.11), rnd(0.04, 0.08), 1.6, rnd(0.4, 1.1), 0.03, 0.03, 0.034, K.Flake, rnd(2, 7) * (Math.random() < 0.5 ? -1 : 1), 0, Math.random() < 0.7 ? rnd(0.1, 0.5) : rnd(0.8, 1.6), -1e4, 0);
        this.pool.push(T); }
      while (d.acc2 >= 1) { d.acc2--; this.bodyPoint(u, d.bones, p.x, p.y, p.z);
        put(_c.x, _c.y, _c.z, rnd(-0.25, 0.25), rnd(0.4, 1.2), rnd(-0.25, 0.25), rnd(0.6, 1.1), rnd(0.01, 0.018), 0.006, 1.4, 0.6, COLD[0], COLD[1], COLD[2], K.Mote, 0, 0, rnd(1.0, 2.2), -1e4, 0);
        this.pool.push(T); } }
    // the fire torn loose: for 0.9 s wisps stream from the pit to the ember in the Snatcher's hand; then a thin spark trail while it is carried
    const em = f.ember?.position as THREE.Vector3 | undefined;
    if (em && this.tear >= 0) { this.tear += dt; const home = f.emberHome as THREE.Vector3; this.tearAcc += 170 * (1 - this.tear / 0.9) * dt;
      while (this.tearAcc >= 1) { this.tearAcc--; const k = Math.pow(Math.random(), 0.7); _c.lerpVectors(home, em, k); _v.subVectors(em, home); const L = _v.length() || 1; _v.multiplyScalar(1 / L);
        const smoke = Math.random() < 0.3;
        if (smoke) put(home.x + rnd(-0.1, 0.1), home.y + 0.05, home.z + rnd(-0.1, 0.1), _v.x * 0.6 + rnd(-0.2, 0.2), rnd(0.3, 0.7), _v.z * 0.6 + rnd(-0.2, 0.2), rnd(1.0, 1.6), 0.08, rnd(0.3, 0.5), 1.5, 0.7, 0.05, 0.045, 0.04, K.Soot, rnd(-1, 1), 0, 0.3, -1e4, 0);
        else if (Math.random() < 0.35)   // a torn tongue of the fire: soft, dim, stretched toward the hand
          put(_c.x + rnd(-0.06, 0.06), _c.y + rnd(0, 0.1), _c.z + rnd(-0.06, 0.06), _v.x * rnd(2, 3.5), _v.y * 2 + rnd(0.2, 0.6), _v.z * rnd(2, 3.5), rnd(0.18, 0.32), rnd(0.09, 0.15), 0.04, 3, 1.2, WARM[0], WARM[1] * 0.9, WARM[2], K.Mote, 0, 0.09, rnd(1.2, 2.0), -1e4, 0);
        else put(_c.x + rnd(-0.08, 0.08), _c.y + rnd(-0.05, 0.12), _c.z + rnd(-0.08, 0.08), _v.x * rnd(1.5, 3.5) + rnd(-0.4, 0.4), _v.y * 2 + rnd(0.1, 0.9), _v.z * rnd(1.5, 3.5) + rnd(-0.4, 0.4), rnd(0.3, 0.6), rnd(0.03, 0.05), 0.01, 2.5, 0.6, WARM[0], WARM[1], WARM[2], K.Mote, 0, 0.06, rnd(3.5, 6), -1e4, 0);
        this.pool.push(T); }
      if (this.tear > 0.9) this.tear = -1; }
    if (em && f.emberBy) { this.trailAcc += 28 * dt; while (this.trailAcc >= 1) { this.trailAcc--;
      put(em.x + rnd(-0.04, 0.04), em.y, em.z + rnd(-0.04, 0.04), rnd(-0.3, 0.3), rnd(0.3, 1.0), rnd(-0.3, 0.3), rnd(0.35, 0.8), rnd(0.016, 0.026), 0.006, 2, 0.4, WARM[0], WARM[1], WARM[2], K.Mote, 0, 0.02, rnd(1.2, 2.2), -1e4, 0);
      this.pool.push(T); } }
    this.pool.flush(); this.pool.mesh.visible = !this.hide && this.pool.maxDeath > T;
    this.tickShards(dt);
    // edge pulse (real time): in over 40 ms, out over 0.5 s
    if (this.edgeT >= 0) { this.edgeT += dtReal; const t = this.edgeT, o = t < 0.04 ? t / 0.04 : Math.max(0, 1 - (t - 0.04) / 0.5); this.edge.style.opacity = (o * o).toFixed(3); if (o <= 0) this.edgeT = -1; }
    // chromatic smear (real time: it is your eyes, not the world): channels pulled apart toward the blow and back in 0.2 s
    if (this.caT >= 0) { this.caT += dtReal; const k = Math.max(0, 1 - this.caT / 0.16), px = (4 * k * k).toFixed(2);
      this.caR.setAttribute('dx', String(this.caDir * +px)); this.caB.setAttribute('dx', String(-this.caDir * +px));
      if (k <= 0) { this.caT = -1; if (this.canvas) this.canvas.style.filter = ''; } }
  }
  stepping = false;
  /** gates/captures: advance the fight and its effects by dt (real seconds) while the page's own loop is held */
  step(dt: number) { this.stepping = true; try { this.f.update(dt); } finally { this.stepping = false; } }
  liveParticles() { let n = 0; const d = this.pool.death, T = this.T; for (let i = 0; i < N; i++) if (d[i] > T) n++; return n; }
  liveShards() { return this.shLive; }

  private tickShards(dt: number) {
    const sh = this.sh; let live = 0, top = 0;
    for (let j = 0; j < NS; j++) { if (sh.t[j] < 0) continue; sh.t[j] += dt; const t = sh.t[j];
      if (t > sh.life[j]) { sh.t[j] = -1; _m.makeScale(0, 0, 0); this.shards.setMatrixAt(j, _m); continue; }
      live++; top = j + 1; const i3 = j * 3; const p = sh.p, v = sh.v;
      if (sh.bounce[j] < 2) { v[i3 + 1] -= 9.81 * dt; const air = Math.exp(-dt * 0.4); v[i3] *= air; v[i3 + 2] *= air; }
      p[i3] += v[i3] * dt; p[i3 + 1] += v[i3 + 1] * dt; p[i3 + 2] += v[i3 + 2] * dt;
      const g = this.ground(p[i3], p[i3 + 2]) + sh.sc[i3 + 1] * 0.35;
      if (p[i3 + 1] < g) { p[i3 + 1] = g;
        if (sh.bounce[j] === 0 && v[i3 + 1] < -0.6) {   // one bounce: off the ground's own slope, losing most of its speed
          try { this.terrain.normalAt(p[i3], p[i3 + 2], _n); } catch { _n.set(0, 1, 0); }
          _v.set(v[i3], v[i3 + 1], v[i3 + 2]); const vn = _v.dot(_n); _w.copy(_n).multiplyScalar(vn); _v.sub(_w).multiplyScalar(0.45).addScaledVector(_w, -0.32);
          v[i3] = _v.x; v[i3 + 1] = _v.y; v[i3 + 2] = _v.z; sh.ang[j * 2 + 1] *= -0.5; sh.bounce[j] = 1; }
        else { v[i3 + 1] = 0; const fr = Math.exp(-dt * 9); v[i3] *= fr; v[i3 + 2] *= fr; sh.ang[j * 2 + 1] *= fr; sh.bounce[j] = 2; } }
      sh.ang[j * 2] += sh.ang[j * 2 + 1] * dt;
      _a.set(sh.ax[i3], sh.ax[i3 + 1], sh.ax[i3 + 2]); _q.setFromAxisAngle(_a, sh.ang[j * 2]);
      // the last 0.3 s it sublimates: shrinks to nothing (no alpha sorting)
      const fade = Math.min(1, (sh.life[j] - t) / 0.3), k = fade * fade * (3 - 2 * fade);
      _s.set(sh.sc[i3] * k, sh.sc[i3 + 1] * k, sh.sc[i3 + 2] * k); _c.set(p[i3], p[i3 + 1], p[i3 + 2]); _m.compose(_c, _q, _s); this.shards.setMatrixAt(j, _m); }
    this.shLive = live; this.shards.count = top; this.shards.visible = !this.hide && live > 0; if (live || top) this.shards.instanceMatrix.needsUpdate = true;
  }
  /** gates: hide every effect (meshes and the light), to diff a frame with and without them */
  private hide = false;
  set hidden(h: boolean) { this.hide = h; this.pool.mesh.visible = !h && this.pool.maxDeath > this.T; this.shards.visible = !h && this.shLive > 0; this.smear.visible = !h && this.TR - this.smU.uT0.value < 0.13;
    if (h) this.light.intensity = 0; }
  dispose() { removeEventListener('tw:fx', this.onFx); this.edge.remove(); this.svg.remove(); this.group.removeFromParent(); }
}

export function attachFightFx(f: FightChapter, scene: THREE.Scene) { const fx = new FightFx(f, scene); (window as any).__ffx = fx; return fx; }
