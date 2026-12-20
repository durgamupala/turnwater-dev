import * as THREE from 'three';

// Effects pipeline flipbooks (tools/pipes/effects/atlas.py -> <id>_atlas.webp + <id>.fx.json): grid, fps, size in
// metres, pivot, blend, loop. Played as camera-facing cards (upright media turn about y only), in world time so Hold
// freezes them. Frames are premultiplied RGBA. Scattering media (steam, smoke, dust, snow) are lit: the frame is an
// albedo-like value times the scene's sun+sky irradiance / pi; emitters (fire, sparks, embers, lightning) are radiance in
// display units, scaled by `emit` (the caller passes 2^-EV so they sit at the same exposure as the frame they came from).
export type FxMeta = { id: string; kind: string; atlas: string; cols: number; rows: number; frames: number; fps: number; size_m: number[]; pivot?: string; blend?: string; loop?: boolean };
const EMITTERS = new Set(['fire', 'sparks', 'embers', 'lightning', 'explosion']);
const cache = new Map<string, Promise<{ meta: FxMeta; tex: THREE.Texture }>>();

export class Flipbook {
  mesh: THREE.Mesh; t = 0; private u: Record<string, THREE.IUniform>;
  constructor(public meta: FxMeta, tex: THREE.Texture, light: THREE.Color, pivotX = 0) {
    const [w, h] = meta.size_m.length ? meta.size_m : [1, 1]; const g = new THREE.PlaneGeometry(w, h);
    if ((meta.pivot ?? 'bottom_centre') === 'bottom_centre') g.translate(-pivotX, h / 2, 0);   // pivotX: a point on the card's base (m from centre) to stand on the ground point
    this.u = { tAtlas: { value: tex }, uGrid: { value: new THREE.Vector2(meta.cols, meta.rows) }, uFrame: { value: 0 }, uNext: { value: 1 }, uMix: { value: 0 }, uLight: { value: light }, uOpacity: { value: 1 } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, premultipliedAlpha: true, fog: false,
      blending: meta.blend === 'additive' ? THREE.AdditiveBlending : THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform sampler2D tAtlas; uniform vec2 uGrid; uniform float uFrame, uNext, uMix, uOpacity; uniform vec3 uLight; varying vec2 vUv;
        vec4 cell(float f) { vec2 c = vec2(mod(f, uGrid.x), floor(f / uGrid.x)); return texture2D(tAtlas, (c + vec2(vUv.x, 1.0 - vUv.y)) / uGrid); }   // row 0 = top of the atlas (flipY off)
        void main() { vec4 a = cell(uFrame), b = cell(uNext); vec4 c = mix(a, b, uMix);
          c.rgb = pow(max(c.rgb, 0.0), vec3(2.2)) * uLight; gl_FragColor = c * uOpacity; }` });
    m.side = THREE.DoubleSide; tex.flipY = false; this.u = m.uniforms;   // the material may hold its own copy
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false;
    this.mesh.onBeforeRender = (_r, _s, cam) => { // face the camera about the vertical axis
      const p = new THREE.Vector3().setFromMatrixPosition(this.mesh.matrixWorld); this.mesh.rotation.set(0, Math.atan2(cam.position.x - p.x, cam.position.z - p.z), 0); this.mesh.updateMatrixWorld(); };
  }
  static async load(base: string, id: string, light: THREE.Color, pivotX = 0) {
    let p = cache.get(base + id);
    if (!p) { p = (async () => { const meta = (await (await fetch(base + id + '.fx.json')).json()) as FxMeta; const tex = await new THREE.TextureLoader().loadAsync(base + meta.atlas); tex.colorSpace = THREE.NoColorSpace; tex.generateMipmaps = true; return { meta, tex }; })(); cache.set(base + id, p); }
    const { meta, tex } = await p; const f = new Flipbook(meta, tex, light, pivotX); f.id = id; return f;
  }
  get done() { return this.meta.loop === false && this.t * this.meta.fps >= this.meta.frames; }
  id = '';
  play() { this.t = 0; const p = new THREE.Vector3().setFromMatrixPosition(this.mesh.matrixWorld); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: this.id, x: p.x, y: p.y, z: p.z } })); }   // sound (src/audio)
  get emitter() { return EMITTERS.has(this.meta.kind); }
  set opacity(v: number) { this.u.uOpacity.value = v; this.mesh.visible = v > 0.003; }
  update(dt: number) {
    this.t += dt; const f = this.t * this.meta.fps, n = this.meta.frames; const loop = this.meta.loop !== false;
    const i = loop ? Math.floor(f) % n : Math.min(n - 1, Math.floor(f)); this.u.uFrame.value = i; this.u.uNext.value = loop ? (i + 1) % n : Math.min(n - 1, i + 1); this.u.uMix.value = f - Math.floor(f);
  }
}

// The lightning bolt as the effects pipeline's own 3D channel (lightning_strike_bolt.json: segments a->b in metres,
// x across, y depth, z up, with each segment's share of the current): for close strikes, where the flipbook card
// (about 1.2 m per texel) blurs into a column. Core radius follows the current; drawn additive, as radiance.
export class BoltMesh {
  group = new THREE.Group(); private mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 1, 1), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });
  private glow = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.35, 0.45, 1), transparent: true, opacity: 0.12, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });
  constructor(path: { segments: { a: number[]; b: number[]; current: number; main: boolean }[] }) {
    const low = path.segments.filter((g) => g.main).reduce((m, g) => (g.b[2] < m.b[2] ? g : m)).b;
    const v = (p: number[]) => new THREE.Vector3(p[0] - low[0], p[2] - low[2], -(p[1] - low[1]));   // strike point at the origin
    const core = new THREE.CylinderGeometry(1, 1, 1, 6, 1, true); core.translate(0, 0.5, 0); core.rotateX(Math.PI / 2);
    // the solver's grid is 3.75 m: up close the channel would be straight struts, so each segment is broken into 8 by
    // midpoint displacement (a real channel kinks at every scale; the path and its branching stay the solver's)
    const segs: { a: THREE.Vector3; b: THREE.Vector3; current: number }[] = []; let seed = 1; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647 - 0.5);
    const split = (a: THREE.Vector3, b: THREE.Vector3, c: number, d: number) => { if (d === 0) { segs.push({ a, b, current: c }); return; }
      const L = a.distanceTo(b), m = a.clone().lerp(b, 0.5).add(new THREE.Vector3(rnd(), rnd() * 0.5, rnd()).multiplyScalar(L * 0.35)); split(a, m, c, d - 1); split(m, b, c, d - 1); };
    for (const g of path.segments) split(v(g.a), v(g.b), g.current, 3);
    const n = segs.length, im = new THREE.InstancedMesh(core, this.mat, n), ig = new THREE.InstancedMesh(core, this.glow, n);
    const m = new THREE.Matrix4(), up = new THREE.Vector3();
    segs.forEach((g, i) => { const a = g.a, b = g.b, L = a.distanceTo(b); const r = 0.04 + 0.16 * Math.sqrt(g.current);
      m.lookAt(a, b, up.set(0, 1, 0).applyAxisAngle(new THREE.Vector3(1, 0, 0), 0.3)); m.scale(new THREE.Vector3(r, r, L)); m.setPosition(a);
      // lookAt points -z at the target; the cylinder runs along +z, so flip it to run a->b
      m.multiply(new THREE.Matrix4().makeScale(1, 1, -1)); im.setMatrixAt(i, m); m.multiply(new THREE.Matrix4().makeScale(3, 3, 1)); ig.setMatrixAt(i, m); });
    im.frustumCulled = ig.frustumCulled = false; this.group.add(ig, im);
  }
  set radiance(k: number) { this.mat.color.setScalar(k); this.glow.color.setRGB(0.35 * k, 0.45 * k, 1 * k); }
  set visible(on: boolean) { this.group.visible = on; }
}
