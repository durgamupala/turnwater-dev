import * as THREE from 'three';
import { loadModel, type Model } from '../assets';

// The Unmaking of Highward: when the Unturner cuts an invention's thread, a thing becomes what came before it, newest
// first (mission doc, prologue 0:22). Each step is a real frozen pipeline model; the change is a dissolve that runs
// up the old form while the older one grows in under it, with a thin hot edge where the two meet (the "unmaking front").
export const CHAINS: Record<string, string[]> = {
  phone: ['smartphone', 'desk_telephone'],
  flight: ['era7_lightjet', 'era6_biplane', 'era5_glider', 'paper_glider'],
  rail: ['era4_locomotive', 'era2_cart'],
  kitchen: ['coffee_machine', 'kettle', 'stove'],
};

// dissolve: world-height front, noise-broken, glowing edge; uCut 0 = whole, 1 = gone (dir +1 erases bottom-up, -1 grows)
// unmakeGlow: display-relative scale for the hot edge (views set it to 2^-exposureEv each frame, like every other glow:
// a fixed emission blew the edge out to a white noisy fringe under a bright sky)
export const unmakeGlow = { value: 1 };
export function dissolvable(root: THREE.Object3D, box: THREE.Box3, dir: 1 | -1) {
  const u = { uCut: { value: dir === 1 ? 0 : 1 }, uY0: { value: box.min.y }, uY1: { value: box.max.y }, uDir: { value: dir }, uGlow: unmakeGlow };
  root.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return;
    const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mt) => {
      const c = (mt as THREE.MeshStandardMaterial).clone(); const prev = c.onBeforeCompile;
      c.onBeforeCompile = (sh, r) => {
        prev?.call(c, sh, r); Object.assign(sh.uniforms, u);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vUnW;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvUnW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
          varying vec3 vUnW; uniform float uCut, uY0, uY1, uDir, uGlow;
          float unN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); float n = dot(i, vec3(1.0, 57.0, 113.0));
            vec4 a = fract(sin(vec4(n, n+1.0, n+57.0, n+58.0)) * 43758.5453), b = fract(sin(vec4(n+113.0, n+114.0, n+170.0, n+171.0)) * 43758.5453);
            vec4 m = mix(a, b, f.z); vec2 k = mix(m.xy, m.zw, f.y); return mix(k.x, k.y, f.x); }`)
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
          float unH = (vUnW.y - uY0) / max(uY1 - uY0, 1e-3);
          // unmaking eats the old form from the base up; the older form builds from the ground up
          float unF = unH + (unN(vUnW * 6.0 / max(uY1 - uY0, 0.05)) - 0.5) * 0.14 - ((uDir > 0.0 ? uCut : 1.0 - uCut) * 1.3 - 0.15);
          if (uDir > 0.0 ? unF < 0.0 : unF > 0.0) discard;
          float unEdge = 1.0 - smoothstep(0.0, 0.035, abs(unF));`)
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(2.2, 1.05, 0.38) * uGlow * unEdge * step(0.001, uCut) * step(uCut, 0.999);');
      };
      c.customProgramCacheKey = () => 'unmake' + dir; return c;
    });
    m.material = Array.isArray(m.material) ? mats : mats[0];
  });
  return u;
}

export class Unmaking {
  group = new THREE.Group(); step = 0; models: Model[] = []; chain: string[] = []; private anim: { t: number; out: any; inn: any } | null = null;
  static async load(chain: string[]) {
    const u = new Unmaking(); u.chain = chain; u.models = await Promise.all(chain.map((id) => loadModel(id)));
    for (const m of u.models) { m.root.position.y -= m.box.min.y; m.root.updateMatrixWorld(true); m.root.visible = false; u.group.add(m.root); }
    u.models[0].root.visible = true; if (new URLSearchParams(location.search).get('contact') !== '0') u.fitShadow(); return u;
  }
  // contact shadow: a soft dark footprint under whichever form stands now (sun shadows alone left big things looking
  // parked a hand above the deck, SSAO is too faint at this size)
  shadow: THREE.Mesh | null = null;
  private fitShadow() {
    const m = this.models[this.step]; if (!m) return;
    if (!this.shadow) {
      const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d')!; const gr = g.createRadialGradient(32, 32, 4, 32, 32, 32);
      gr.addColorStop(0, 'rgba(0,0,0,0.62)'); gr.addColorStop(0.6, 'rgba(0,0,0,0.38)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
      this.shadow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
      this.shadow.renderOrder = 1; this.group.add(this.shadow);
    }
    const ctr = m.box.getCenter(new THREE.Vector3()); this.shadow.position.set(ctr.x, 0.015, ctr.z); this.shadow.scale.set(m.size.x * 1.15, 1, m.size.z * 1.25);
  }
  get current() { return this.models[this.step]; }
  get done() { return this.step >= this.models.length - 1; }
  get busy() { return !!this.anim; }
  // cut the thread: the current thing unmakes into the one before it (2 s, as the beat sheet)
  unmake() {
    if (this.done || this.anim) return false;
    const a = this.models[this.step], b = this.models[this.step + 1];
    const ba = new THREE.Box3().setFromObject(a.root), bb = new THREE.Box3().setFromObject(b.root);
    { const p = ba.getCenter(new THREE.Vector3()); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: p.x, y: p.y, z: p.z } })); }   // sound (src/audio)
    b.root.visible = true; this.anim = { t: 0, out: dissolvable(a.root, ba, 1), inn: dissolvable(b.root, bb, -1) }; return true;
  }
  update(dt: number) {
    if (!this.anim) return; const A = this.anim; A.t += dt / 2;
    A.out.uCut.value = Math.min(1, A.t * 1.4); A.inn.uCut.value = Math.max(0, 1 - (A.t - 0.25) * 1.4);
    if (A.t > 0.5) this.models[this.step].root.traverse((o) => { o.castShadow = false; }); // shadow maps don't see the dissolve: hand the shadow over mid-way
    if (A.t >= 1) { this.models[this.step].root.visible = false; this.step++; this.anim = null; if (this.shadow) this.fitShadow(); }
  }
}

// Hold: the whole world stops (simulation time 0) while the player still moves; the view desaturates a little and
// cools, as the beat sheet's "the sound drops to a low hum". Release eases time back over a third of a second.
export class TimePowers {
  holding = false; scale = 1; echo = 0;
  update(dt: number) { const target = this.holding ? 0 : 1; this.scale += (target - this.scale) * Math.min(1, dt * (this.holding ? 14 : 3)); this.echo += ((this.echoOn ? 1 : 0) - this.echo) * Math.min(1, dt * 4); }
  echoOn = false;
}

// Echo (time power 2): every thing grows glowing roots back into the past. Here: the older forms of the current
// invention stand as light-ghosts receding behind it, joined by one glowing root that runs low over the ground into each
// ancestor (the beat sheet's "the city is a tree of inventions").
export class Echo {
  group = new THREE.Group(); private mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.1, 0.45), transparent: true, opacity: 0.0, depthWrite: false, blending: THREE.AdditiveBlending });
  private ghostMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.35, 0.55, 1.0), transparent: true, opacity: 0.0, depthWrite: false, blending: THREE.AdditiveBlending });
  ghosts: { root: THREE.Object3D; id: string; orig: Map<THREE.Mesh, THREE.Material | THREE.Material[]> }[] = [];
  private k = 0; private w = -1; private wt = 0;
  static async load(un: Unmaking, from: number) {
    const e = new Echo(); const ms = un.models; let z = 0; const pts: THREE.Vector3[] = [new THREE.Vector3(0, Math.max(0.03, ms[from].size.y * 0.12), 0)];
    for (let i = from + 1; i < ms.length; i++) {
      const src = ms[i]; z -= Math.max(ms[i - 1].size.z, ms[i - 1].size.x) * 0.9 + src.size.length() * 0.6;
      const g = src.root.clone(true); g.visible = true; g.position.set(0, -src.box.min.y, z);
      const orig = new Map<THREE.Mesh, THREE.Material | THREE.Material[]>();
      g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { orig.set(m, m.material); m.material = e.ghostMat; m.castShadow = false; m.receiveShadow = false; } });
      e.group.add(g); e.ghosts.push({ root: g, id: un.chain[i] ?? '', orig });
      const prev = pts[pts.length - 1]; const h = Math.max(0.03, src.size.y * 0.12); pts.push(new THREE.Vector3(0.04 * (i % 2 ? 1 : -1), h * 0.35, (prev.z + z) / 2), new THREE.Vector3(0, h, z));
    }
    if (pts.length > 2) {
      const curve = new THREE.CatmullRomCurve3(pts); const r = Math.max(0.006, ms[from].size.length() * 0.025);
      e.group.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 96, r, 8), e.mat));
    }
    return e;
  }
  set strength(k: number) { this.k = k; this.apply(); }
  /** Witness (time power 3): touch a ghost and its moment stands real for a few seconds, the root flaring. */
  witness(i: number) { if (i < 0 || i >= this.ghosts.length) return; this.w = i; this.wt = 0; }
  get witnessing() { return this.w >= 0 ? this.ghosts[this.w].id : ''; }
  pick(ray: THREE.Raycaster) {
    for (let i = 0; i < this.ghosts.length; i++) if (ray.intersectObject(this.ghosts[i].root, true).length) return i;
    return -1;
  }
  update(dt: number) {
    if (this.w < 0) return; this.wt += dt; if (this.wt > 4) { this.setSolid(this.w, false); this.w = -1; }
    else this.setSolid(this.w, this.wt > 0.35 && this.wt < 3.6);
    this.apply();
  }
  private setSolid(i: number, on: boolean) {
    const g = this.ghosts[i]; g.orig.forEach((m0, m) => { m.material = on ? m0 : this.ghostMat; m.castShadow = on; m.receiveShadow = on; });
  }
  private apply() {
    const f = this.w >= 0 ? Math.sin(Math.min(1, this.wt / 4) * Math.PI) : 0; // root flare while witnessing
    this.mat.opacity = Math.min(1, this.k * (0.9 + f)); this.mat.color.setRGB(1.6 + 2 * f, 1.1 + 1.4 * f, 0.45 + 0.5 * f);
    this.ghostMat.opacity = this.k * 0.35; this.group.visible = this.k > 0.01;
  }
}
